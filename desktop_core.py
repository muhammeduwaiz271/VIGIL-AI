"""Shared frame pipeline for VIGIL AI desktop."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/".dashboard"))
import time
import threading
from dataclasses import dataclass
from collections import deque
import cv2
import numpy as np
from vehicles import Detector, Tracker
from risk import Risk, Motion, Alarm, RANK
from modes import MODES
from night import Lighting, LightConfig, Blink, CheckedMesh, bgr
from hazards import Damage, Context, Warnings
from lanes import Lanes, Ranges, Freeze

cv2.setNumThreads(2)


@dataclass(frozen=True)
class Corridor:
    center: float = .5
    horizon: float = .52
    far: float = .065
    near: float = .34

    def span(self,y,mode):
        depth = max(0,min(1,(y-self.horizon)/(1-self.horizon)))
        return (self.far+(self.near-self.far)*depth)*MODES[mode].width

    def contains(self,box,w,h,mode,person=False):
        x,y,a,b = box
        depth = (y+b)/h
        margin = min(.085,a/w*.55) if person else 0
        return (self.horizon<=depth<=1 and
                abs((x+a/2)/w-self.center)<=self.span(depth,mode)+margin)

    def draw(self,f,mode):
        h,w = f.shape[:2]
        pts = [(int(w*(self.center+side*self.span(y,mode))),int(y*(h-1)))
               for side,y in [(-1,1),(-1,self.horizon),(1,self.horizon),(1,1)]]
        overlay = f.copy()
        cv2.fillConvexPoly(overlay,np.int32(pts),(165,175,22))
        cv2.addWeighted(overlay,.12,f,.88,0,f)
        for i,j in [(0,1),(2,3)]:
            cv2.line(f,pts[i],pts[j],(215,214,66),2)


from signals_audio import Audio, emergency_audio, sound_lock


def annotate(f,box,label,color):
    x,y,w,h = box
    cv2.rectangle(f,(x,y),(x+w,y+h),color,2)
    pos = max(0,min(f.shape[1]-260,x)),max(20,y-5)
    for ink,size in [((0,0,0),4),(color,2)]:
        cv2.putText(f,label,pos,0,.63,ink,size)


class Road:
    def __init__(self):
        self.errors = []
        self.retry = {}
        self.camera = self.ego = None
        self.turning = False
        self.use_lanes = True
        self.detector = self.load(Detector)
        self.damage = self.load(Damage)
        self.retry = {k:time.monotonic()+10 for k in ("damage","detector") if getattr(self,k) is None}
        self.reset_tracking()

    def reset_tracking(self):
        self.lanes,self.ranges = Lanes(),Ranges()
        self.tracker,self.surface = Tracker(),Tracker()
        self.motion,self.alarm = Motion(),Alarm()
        self.config = None
        self.n = 0
        self.next_surface = 0
        self.last_surface = None
        self.last_time = None
        self.boxes = []
        self.event = ""
        self.until = -1

    def load(self,cls):
        try:
            model = cls()
            if cls is Damage:
                model.threshold = .20
            return model
        except (Exception,SystemExit) as e:
            self.errors.append(cls.__name__+" offline")
            print(cls.__name__,e,flush=True)

    def infer(self,attr,f):
        model = getattr(self,attr)
        if model is None:
            if time.monotonic()<self.retry.get(attr,0):
                return []
            self.retry[attr] = time.monotonic()+15
            cls = Detector if attr=="detector" else Damage
            self.errors = [e for e in self.errors if not e.startswith((attr,cls.__name__))]
            model = self.load(cls)
            setattr(self,attr,model)
            if model is None:
                return []
        try:
            return model(f)
        except Exception as e:
            print(e,flush=True)
            self.errors.append(attr+" failed")
            setattr(self,attr,None)
            if hasattr(self,"retry"):
                self.retry[attr] = time.monotonic()+10
            return []

    def step(self,f,t,mode,path,audio):
        h,w = f.shape[:2]
        if self.last_time is not None and not 0<t-self.last_time<=.5:
            self.reset_tracking()
        self.last_time = t
        if (mode,path,self.camera,self.use_lanes)!=self.config:
            self.lanes,self.ranges = Lanes(),Ranges()
            self.risk,self.warn = Risk(mode,bridge_gap=True),Warnings()
            self.config = mode,path,self.camera,self.use_lanes
            self.until = -1
        tracks = self.tracker.update(self.infer("detector",f))
        try:
            self.lanes.update(f,path,self.use_lanes)
        except (cv2.error,ValueError,np.linalg.LinAlgError):
            self.lanes = Lanes()
        try:
            stable = self.motion.stable(f,tracks) and not self.turning
        except cv2.error:
            self.motion = Motion()
            stable = False
        # Measure side tracks too. Only promote current or entering threats.
        raw = self.risk.update(t,tracks,w,h,stable,gate=lambda *_:True)
        metric = self.ranges.update(t,tracks,self.camera,w,h,stable,self.ego)
        values = {}
        side = 0
        people = set()
        distances = []
        for k,box,label,score in tracks:
            level,seconds = raw[k]
            hist = self.risk.histories.get(k)
            entering = False
            if hist and len(hist.samples)>=5:
                old,x,y,a,b = hist.samples[0]
                dt = t-old
                u = (box[0]+box[2]*.5)/w
                before = (x+a*.5)/w
                entering = (dt>.25 and abs(before-path.center)-abs(u-path.center)>.025)
            inside = self.lanes.inside(box,w,h,path,mode,label=="pedestrian",entering)
            if not inside:
                side += int(level in ("MODERATE","HIGH") or entering)
                continue
            if k in metric:
                z,closing,ground = metric[k]
                distances.append(z)
                if seconds and ground:
                    if abs(seconds-ground)>.4*seconds:
                        level,seconds = "UNKNOWN",None
                    else:
                        seconds = .5*(seconds+ground)
            values[k] = level,seconds
            if label=="pedestrian" and level in ("HIGH","MODERATE"):
                people.add(level)
        level,ttc = max(values.values(),default=("UNKNOWN",None),
                        key=lambda item:(RANK[item[0]],-(item[1] or 999)))
        if self.alarm.due(level,time.monotonic(),mode):
            audio.push("person" if level in people else "HIGH" if level=="HIGH" else "rapid")
        self.scanned = self.n>=self.next_surface or self.last_surface is None or t-self.last_surface>=.16
        if self.scanned:
            self.last_surface = t
            self.next_surface = self.n+(3 if level=="HIGH" else 2)
            self.boxes = self.surface.update(self.infer("damage",f))
            event = self.warn.update(Context(t),self.boxes,w,h,
                gate=lambda b:self.lanes.inside(b,w,h,path,mode))
            if event:
                self.event,self.until = event,t+1.2
                audio.push(event)
        elif t-self.last_surface>.12:
            self.boxes = []
        self.n += 1
        self.lanes.draw(f,path,mode)
        for k,box,label,score in tracks:
            state,seconds = values.get(k,raw[k])
            text = f"#{k} {label} {score:.0%}" + (f" ~{seconds:.1f}s" if seconds else "")
            if k in metric:
                z,closing,_ = metric[k]
                text += f" ~{z:.1f}m" + (f" closing {closing:.1f}m/s" if closing else "")
            annotate(f,box,text,{"HIGH":(50,60,255),"MODERATE":(0,180,255)}.get(state,(225,225,150)))
        for k,box,label,score in self.boxes:
            annotate(f,box,("Tentative " if score<.25 else "")+f"{label} {score:.0%}",(30,160,255) if self.lanes.inside(box,w,h,path,mode) else (145,145,145))
        labels = sorted(set(v[2] for v in self.boxes))
        backend = " / ".join(m.backend for m in [self.detector,self.damage] if m)
        reason = ("Detector offline" if not self.detector else "No detections" if not tracks else
                  "Outside path" if not values else "Camera motion / weak features" if not stable else
                  "Track quality / insufficient history" if level=="UNKNOWN" else "Estimate")
        return dict(reason=reason,level=level,ttc=ttc,objects=len(tracks),people=sum(label=="pedestrian" for _,_,label,_ in tracks),
                    threat="Pedestrian" if level in people else "",stable=stable,lane="Tracked" if self.lanes.active else "Fallback",
                    distance=min(distances,default=None),side=side,hazards=", ".join(labels) or ("Unavailable" if not self.damage else "None flagged"),
                    alert=self.event if t<self.until else "",info=" ".join(self.errors) or backend)


class Session:
    def __init__(self,driver,road,mode,path,mute,lighting=None,silent=False,volume=80,voice=False,devices=None,threshold=.20):
        self.threshold = threshold
        self.devices = devices
        self.camera = self.ego = None
        self.use_lanes = True
        self.turning = False
        self.lighting = lighting or {}
        self.stop = threading.Event()
        self.mode,self.path = mode,path
        self.audio = Audio(self.stop,mute)
        self.audio.silent,self.audio.volume,self.audio.voice = silent,volume,voice
        self.started_at = time.monotonic()
        self.latest = {}
        self.stats = {k:deque(maxlen=3000) for k in ("Driver","Road")}
        self.threads = []
        for name,src in [("Driver",driver),("Road",road)]:
            if src!="Off":
                th = threading.Thread(target=self.work,args=(name,src),daemon=True)
                self.threads.append(th)
                th.start()

    def work(self,name,src):
        cap = mesh = None
        try:
            if not src.isdecimal() and not Path(src).is_file():
                raise ValueError("Local video missing")
            driver = name=="Driver"
            if driver:
                from nightguard import mp,measure,Monitor
                mesh = mp.solutions.face_mesh.FaceMesh(max_num_faces=1)
                monitor = Monitor()
                checked = CheckedMesh(mesh)
                checked.threshold = getattr(self,"threshold",.20)
                blink = Blink()
            else:
                engine = Road()
            camera = src.isdecimal()

            guard = Freeze()
            failures = 0
            recovery_start = time.monotonic()
            if not camera:
                cap = cv2.VideoCapture(src)
                if not cap.isOpened():
                    raise ValueError("Source unavailable")
            light,previous = Lighting(driver=driver),None
            times = deque(maxlen=30)
            start = time.monotonic()
            while not self.stop.is_set():
                if cap is None:
                    if getattr(self,"devices",None) is not None:
                        from capture_link import Camera,DEFAULT
                        cap = Camera(src,self.devices.get(name,DEFAULT),failures,self.stop)
                    else:
                        cap = cv2.VideoCapture(int(src),cv2.CAP_DSHOW)
                        if not cap.isOpened():
                            cap.release()
                            cap = cv2.VideoCapture(int(src))
                        cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
                ok,f = cap.read()
                ok = ok and f is not None and f.size>0
                captured = time.monotonic()
                previous_view = guard.last
                frozen = camera and ok and guard.frozen(f,captured)
                # A repeated USB frame is not new evidence of a closed eye or hazard.
                if camera and ok and not frozen and guard.last is previous_view:
                    if captured-guard.since>.25:
                        self.latest[name] = dict(info="Frame unchanged / checking camera",alert="Feed stale")
                        if driver:
                            monitor,blink = Monitor(),Blink()
                        elif times:
                            engine.reset_tracking()
                        times.clear()
                    self.stop.wait(.005)
                    continue
                if not ok or frozen:
                    if not camera:
                        self.latest[name] = dict(info="Video ended" if times else "Video unavailable / no frames")
                        break
                    failures += 1
                    detail = f"{cap.api} {cap.error}" if hasattr(cap,"api") else "Camera disconnected"
                    cap.release()
                    cap = None
                    reason = "Frozen feed" if frozen else detail
                    self.latest[name] = dict(info=reason+" / retrying",alert=reason)
                    if failures>=5:
                        self.latest[name] = dict(info=reason+" / restart required",alert=reason)
                        break
                    if driver:
                        monitor,blink = Monitor(),Blink()
                    else:
                        engine.reset_tracking()
                    guard = Freeze()
                    recovery_start = time.monotonic()
                    times.clear()
                    self.stop.wait(min(5,failures))
                    continue
                if camera and len(times)>=20 and time.monotonic()-recovery_start>8 and time.monotonic()-guard.since<.2:
                    failures = 0
                t = time.monotonic() if camera else cap.get(0)/1000
                if not camera and self.stop.wait(max(0,min(.3,start+t-time.monotonic()))):
                    break
                begin = time.monotonic()
                cfg = self.lighting.get(name,LightConfig())
                if previous and (cfg.mode,cfg.infrared)!=previous:
                    light = Lighting(driver=driver)
                    if driver:
                        monitor,blink = Monitor(),Blink()
                    else:
                        engine.reset_tracking()
                previous = cfg.mode,cfg.infrared
                raw = bgr(f)
                f = light.apply(raw,cfg)
                original = raw.copy() if cfg.compare else None
                if driver:
                    checked.issue = ""
                    issue,signals = ("Poor visibility",{}) if light.bad else measure(f,checked)
                    issue = checked.issue or issue
                    if issue:
                        signals = {}
                    blink.update(t,issue,signals)
                    alerts,sound = monitor.update(t,issue,signals)
                    if sound:
                        self.audio.push("sleep" if "Eyes closed" in alerts or "Possible yawn" in alerts
                                        else "attention" if "Possible distraction" in alerts else "failure")
                    data = dict(info=", ".join(monitor.starts) or "Monitoring",alert=", ".join(alerts),
                                driver_state=("Unavailable" if issue else "Potentially drowsy" if "Eyes closed" in alerts or "Possible yawn" in alerts else "Potentially distracted" if alerts else "Face tracked"))
                    data["info"] += f"  /  Blinks {blink.count}"
                    if issue:
                        light.quality = "Tracking uncertain"
                        if checked.issue:
                            data["info"] = checked.issue + " / " + ("Reduce glare or improve light" if checked.issue=="Eyes unclear" else "Center face closer to camera")
                    f = cv2.flip(f,1)
                elif light.bad:
                    engine.reset_tracking()
                    data = dict(info="Road visibility unreliable",level="UNKNOWN",
                                ttc=None,hazards="Unknown",alert="Road signal too poor")
                else:
                    engine.camera,engine.use_lanes = self.camera,self.use_lanes
                    engine.ego,engine.turning = (self.ego,self.turning) if camera else (None,False)
                    data = engine.step(f,t,self.mode,self.path,self.audio)
                    if engine.errors:
                        light.quality = "Model limited"
                data["lighting"] = f"{light.light}   |   {light.tag}   |   {light.quality}"
                if original is not None:
                    if driver:
                        original = cv2.flip(original,1)
                    # Full matched views, not an artificial before/after splice.
                    a,b = f.shape[:2]
                    size = (440,max(1,round(a*440/b)))
                    f = np.hstack((cv2.resize(original,size),cv2.resize(f,size)))
                    for x,title in [(0,"Original"),(440,"Detection view")]:
                        cv2.rectangle(f,(x,0),(x+155,25),(12,18,28),-1)
                        cv2.putText(f,title,(x+6,18),0,.52,(255,255,255),1)
                if f.shape[1]>880:
                    f = cv2.resize(f,(880,round(880*f.shape[0]/f.shape[1])))
                now = time.monotonic()
                times.append(now)
                fps = (len(times)-1)/max(.001,now-times[0]) if len(times)>1 else None
                self.stats[name].append((begin,now))
                self.latest[name] = dict(data,frame=f,stamp=now,begin=begin,fps=fps)
        except (Exception,SystemExit) as e:
            self.latest[name] = dict(info="Error: "+("Local video missing" if str(e)=="Local video missing" else "input or model unavailable / "+type(e).__name__))
            print(name,e,flush=True)
        finally:
            if cap is not None:
                cap.release()
            if mesh is not None:
                mesh.close()
