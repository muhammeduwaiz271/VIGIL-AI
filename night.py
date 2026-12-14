"""Conservative luminance processing and signal-quality checks for Phase 5."""
from dataclasses import dataclass
import cv2
import numpy as np

MODES = ("Automatic","Normal","Enhanced low-light","Infrared")
SENSORS = ("Visible / RGB","IR / NIR hardware")


@dataclass(frozen=True)
class LightConfig:
    mode: str = MODES[0]
    infrared: bool = False
    compare: bool = False

    def __post_init__(self):
        if self.mode not in MODES or (self.mode=="Infrared" and not self.infrared):
            raise ValueError("Infrared requires a user-confirmed IR / NIR source")


class Illuminator:
    """Optional vendor adapter contract. No hardware command is sent by default."""
    def status(self):
        return "External illumination unmanaged"

    def close(self):
        pass


def bgr(frame):
    if frame.dtype==np.uint16:
        frame = cv2.convertScaleAbs(frame,alpha=255/65535)
    if frame.dtype!=np.uint8:
        raise ValueError("Expected 8-bit or full-range 16-bit camera data")
    if frame.ndim==2 or frame.shape[2]==1:
        return cv2.cvtColor(frame,cv2.COLOR_GRAY2BGR)
    if frame.shape[2]==4:
        return cv2.cvtColor(frame,cv2.COLOR_BGRA2BGR)
    if frame.shape[2]!=3:
        raise ValueError("Unsupported camera pixel format")
    return frame


class Lighting:
    def __init__(self,driver=False):
        self.driver = driver
        self.clahe = cv2.createCLAHE(clipLimit=1.7,tileGridSize=(8,6))
        self.mean = None
        self.dark = False
        self.luts = {}

    def apply(self,frame,config):
        frame = bgr(frame)
        tiny = cv2.cvtColor(cv2.resize(frame,(160,96),interpolation=cv2.INTER_AREA),
                            cv2.COLOR_BGR2GRAY)
        zone = tiny[12:90,10:150]
        mean = float(np.minimum(zone,175).mean())
        self.mean = mean if self.mean is None else .8*self.mean+.2*mean
        self.dark = self.mean < (86 if self.dark else 71)
        glare = float((zone>=242).mean())
        contrast_std = zone.std()
        self.bad = mean<5 or contrast_std<5 or glare>.48
        self.quality = ("Insufficient signal" if self.bad else
                        "Limited contrast" if mean<23 or contrast_std<14 or glare>.07 else "Signal OK")
        self.light = "Low light" if self.dark else "Normal light"
        if glare>.015:
            self.light += " + glare"
        active = config.mode=="Enhanced low-light" or (
            config.mode in ("Automatic","Infrared") and self.dark)
        self.tag = "IR input*" if config.infrared else "Visible"
        if config.mode=="Infrared":
            frame = cv2.cvtColor(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),cv2.COLOR_GRAY2BGR)
        if self.bad or not active:
            self.tag += " / raw" if config.mode!="Infrared" else " / mono"
            return frame
        self.tag += " / software"
        # Feather the luminance lift to zero near white. Retain dark areas with
        # no measurable data. A small shoulder compresses bright light sources.
        key = round(float(np.clip((106-self.mean)/85,.12,1))*20)
        if key not in self.luts:
            x = np.arange(256,dtype=np.float32)
            strength = key/20
            lift = (255*(x/255)**(1-.40*strength)-x)+5*strength
            curve = x + np.minimum(49,lift)*np.clip((220-x)/90,0,1)*np.clip(x/12,0,1)
            curve -= np.maximum(x-208,0)*.20
            self.luts[key] = np.clip(curve,0,255).astype(np.uint8)
        ycc = cv2.cvtColor(frame,cv2.COLOR_BGR2YCrCb)
        y,cr,cb = cv2.split(ycc)
        smooth = cv2.GaussianBlur(y,(3,3),.75)
        base = cv2.addWeighted(y,.62,smooth,.38,0)
        gamma = cv2.LUT(base,self.luts[key])
        contrast = self.clahe.apply(gamma)
        enhanced = cv2.addWeighted(gamma,.80,contrast,.20,0)
        if self.driver and contrast_std>7:
            # More local contrast for shadowed eyes. Keep the same lift cap.
            detail = cv2.subtract(gamma,cv2.GaussianBlur(gamma,(0,0),3),dtype=cv2.CV_16S)
            boost = np.clip(detail,-9,9).astype(np.int16)
            enhanced = cv2.addWeighted(gamma,.58,contrast,.42,0)
            enhanced = cv2.add(enhanced,boost,None,dtype=cv2.CV_8U)
        enhanced = np.minimum(enhanced,cv2.add(y,55))
        enhanced = np.maximum(enhanced,cv2.subtract(y,15))
        cv2.copyTo(y,cv2.compare(y,4,cv2.CMP_LT),enhanced)
        return cv2.cvtColor(cv2.merge((enhanced,cr,cb)),cv2.COLOR_YCrCb2BGR)


class CheckedMesh:
    """Guard against incomplete, off-frame and poorly supported landmarks."""
    def __init__(self,mesh):
        self.mesh = mesh
        self.issue = ""

    def process(self,rgb):
        from types import SimpleNamespace
        self.issue = ""
        result = self.mesh.process(rgb)
        if not result.multi_face_landmarks:
            return result
        pts = np.array([(v.x,v.y) for v in result.multi_face_landmarks[0].landmark])
        if len(pts)<468 or not np.isfinite(pts).all():
            self.issue = "Unreliable landmarks"
        else:
            key = pts[[33,133,362,263,160,158,153,144,385,387,373,380,61,291,13,14,1]]
            w = rgb.shape[1]
            if ((key<0).any() or (key>1).any() or
                min(np.linalg.norm(pts[a]-pts[b]) for a,b in [(33,133),(362,263)])*w<9):
                self.issue = "Face partly obscured"
            else:
                height = rgb.shape[0]
                for a,b in [(33,133),(362,263)]:
                    center = ((pts[a]+pts[b])*.5*[w,height]).astype(int)
                    x,y = center
                    r = max(6,int(np.linalg.norm(pts[a]-pts[b])*w*.62))
                    roi = rgb[max(0,y-r):y+r,max(0,x-r):x+r]
                    patch = cv2.cvtColor(roi,cv2.COLOR_RGB2GRAY) if roi.size else roi
                    if not patch.size or patch.std()<5 or (patch>248).mean()>.45:
                        self.issue = "Eyes unclear"
        return SimpleNamespace(multi_face_landmarks=None) if self.issue else result


class Blink:
    def __init__(self):
        self.start = self.last = None
        self.count = 0

    def update(self,t,issue,signals):
        if issue or self.last is None or not 0<t-self.last<=.25:
            self.start = None
        elif signals.get("Eyes closed"):
            if self.start is None:
                self.start = t
        elif self.start is not None:
            if .05<=t-self.start<=.45:
                self.count += 1
            self.start = None
        self.last = t
