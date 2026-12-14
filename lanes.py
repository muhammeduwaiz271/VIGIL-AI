"""Conservative two-boundary tracking, projection and frame health."""
from dataclasses import dataclass
from collections import deque
import math
import cv2
import numpy as np


class Lanes:
    def __init__(self):
        self.fit = None
        self.good = self.gaps = 0
        self.tick = 0
        self.paint = deque(maxlen=5)

    def estimate(self,frame,path):
        small = cv2.resize(frame,(400,224),interpolation=cv2.INTER_AREA)
        y0 = max(94,int(path.horizon*224))
        roi = small[y0:215]
        gray = cv2.cvtColor(roi,cv2.COLOR_BGR2GRAY)
        if gray.mean()<32 or gray.std()<12:
            self.paint.clear()
            self.good=0
            return None
        bright = cv2.morphologyEx(gray,cv2.MORPH_TOPHAT,np.ones((1,25),np.uint8))
        h,s,v = cv2.split(cv2.cvtColor(roi,cv2.COLOR_BGR2HSV))
        paint = ((bright>28)&(v>135)&((s<95)|((h>=12)&(h<=38)&(s>85))))
        # Reject broad puddles and horizontal edges. Require a directional
        # segment on each side, pooling short dashes across recent frames.
        paint = paint.astype(np.uint8)
        paint[cv2.morphologyEx(paint,cv2.MORPH_OPEN,np.ones((1,15),np.uint8))>0]=0
        self.paint.append(paint)
        mask = np.maximum.reduce(self.paint)
        segments = cv2.HoughLinesP(mask,1,np.pi/180,12,minLineLength=15,maxLineGap=7)
        if segments is None:
            return None
        lines = np.zeros_like(mask)
        for x1,y1,x2,y2 in segments[:,0]:
            if not 0.55*abs(y2-y1)<abs(x2-x1)<2.8*abs(y2-y1):
                continue
            if (x1+x2-800*path.center)*(x2-x1)*(y2-y1)<=0:
                continue
            cv2.line(lines,(x1,y1),(x2,y2),1,6)
        yy,xx = np.nonzero(mask & lines)
        if len(xx)<50 or len(xx)>len(roi)*400*.22:
            return None
        y = (yy+y0)/224
        x = xx/400
        expected = path.far+(path.near-path.far)*(y-path.horizon)/(1-path.horizon)
        sides = []
        for sign in (-1,1):
            offset = sign*(x-path.center)
            mask = (offset>expected*.39)&(offset<expected*1.63)
            if mask.sum()<20:
                return None
            # Fit the dominant paint stripe by votes in perspective-normalized space.
            ratios = offset[mask]/expected[mask]
            hist,edges = np.histogram(ratios,bins=20,range=(.38,1.64))
            peak = edges[np.convolve(hist,[1,2,1],"same").argmax()]+.0315
            match = mask & (abs(offset-peak*expected)<.055)
            ys,xs = y[match],x[match]
            if len(xs)<20 or np.ptp(ys)<.085:
                return None
            bins = (ys*30).astype(int)
            levels = np.unique(bins)
            if len(levels)<3:
                return None
            u = np.array([np.median(ys[bins==i]) for i in levels])
            z = np.array([np.median(xs[bins==i]) for i in levels])
            degree = 2 if len(levels)>=8 and np.ptp(u)>.26 else 1
            coeff = np.polyfit(u,z,degree)
            if np.median(abs(np.polyval(coeff,ys)-xs))>.021:
                return None
            if degree==1:
                coeff = np.r_[0.,coeff]
            if abs(coeff[0])>1.25:
                return None
            sides.append(coeff)
        grid = np.linspace(max(.61,path.horizon),.95,8)
        left,right = [np.polyval(c,grid) for c in sides]
        width = right-left
        if (min(width)<.028 or width[-1]<.28 or width[-1]>.97 or
            width[0]>.44 or np.any(np.diff(width)<-.01) or
            np.max(abs((left+right)*.5-path.center))>.17 or
            abs((left[-1]+right[-1])*.5-path.center)>.12):
            return None
        return np.array(sides)

    def update(self,f,path,enabled=True):
        if not enabled:
            self.paint.clear()
            self.fit = None
            self.good = 0
            return
        self.tick += 1
        if self.tick%2==0:
            return
        fit = self.estimate(f,path)
        if fit is None:
            self.gaps += 1
            if self.gaps>=2:
                self.paint.clear()
            if self.gaps>=3:
                self.fit = None
                self.good = 0
            return
        self.gaps = 0
        if self.fit is not None:
            change = max(abs(np.polyval(c,[path.horizon,.75,.95])).max()
                         for c in fit-self.fit)
            if change>.065:
                self.good = 0
            else:
                fit = .68*self.fit+.32*fit
        if not any(np.count_nonzero(p) for p in self.paint):
            return
        self.fit = fit
        self.good += 1

    @property
    def active(self):
        return self.good>=6 and self.gaps<2 and self.fit is not None

    def limits(self,y,path,mode):
        if not self.active or y<.61:
            return path.center-path.span(y,mode),path.center+path.span(y,mode)
        a,b = (float(c[0]*y*y+c[1]*y+c[2]) for c in self.fit)
        if b-a<.05:
            return path.center-path.span(y,mode),path.center+path.span(y,mode)
        return a,b

    def inside(self,box,w,h,path,mode,person=False,entering=False):
        x,y,a,b = box
        depth = (y+b)/h
        if not path.horizon<=depth<=1:
            return False
        l,r = self.limits(depth,path,mode)
        margin = min(.095,a/w*.6) if person else 0
        if entering:
            margin += .075
        return l-margin<=(x+a/2)/w<=r+margin

    def draw(self,f,path,mode):
        if not self.active:
            return path.draw(f,mode)
        h,w = f.shape[:2]
        ys = np.linspace(max(.61,path.horizon),.96,24)
        sides = [np.int32(np.column_stack((w*np.polyval(c,ys),h*ys))) for c in self.fit]
        layer = f.copy()
        cv2.fillPoly(layer,[np.vstack((sides[0],sides[1][::-1]))],(65,190,65))
        cv2.addWeighted(layer,.12,f,.88,0,f)
        cv2.polylines(f,sides,False,(88,230,145),2)


@dataclass(frozen=True)
class Camera:
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float
    mount: float
    pitch: float

    def __post_init__(self):
        if not (0<self.width<=16384 and 0<self.height<=16384 and
                0<self.cx<self.width and 0<self.cy<self.height and
                .2*self.width<self.fx<8*self.width and .2*self.height<self.fy<8*self.height
                and .3<=self.mount<=4 and -10<=self.pitch<=35):
            raise ValueError("Check dimensions, focal lengths, optical center, height and pitch")

    def project(self,box,w,h):
        x,y,a,b = box
        if (w,h)!=(self.width,self.height) or y+b>=h-3 or min(x,y)<3 or x+a>=w-3:
            return None
        angle = math.radians(self.pitch)
        ray = (y+b-self.cy)/self.fy
        down = math.sin(angle)+ray*math.cos(angle)
        if down<.055:
            return None
        z = self.mount*(math.cos(angle)-ray*math.sin(angle))/down
        lateral = self.mount*((x+a/2)-self.cx)/self.fx/down
        if 1<z<=55 and abs(lateral)<12:
            return z


class Ranges:
    def __init__(self):
        self.data = {}

    def update(self,stamp,tracks,cam,w,h,stable,ego=None):
        result,current = {},{}
        if cam and stable:
            for k,box,label,score in tracks:
                z = cam.project(box,w,h)
                if z is None or score<.55 or min(box[2:])<22:
                    continue
                hist = self.data.get(k,deque(maxlen=100))
                if hist and (not 0<stamp-hist[-1][0]<=.25 or abs(z/hist[-1][1]-1)>.22):
                    hist.clear()
                hist.append((stamp,z))
                current[k] = hist
                while stamp-hist[0][0]>1.1:
                    hist.popleft()
                if len(hist)<7 or stamp-hist[0][0]<.55:
                    continue
                t,d = np.array(hist).T
                rate,now = np.polyfit(t-stamp,d,1)
                noise = np.std(d-now-rate*(t-stamp))
                if noise>max(.25,now*.045) or now<=0:
                    continue
                closing = -rate
                reliable = closing>.8 and closing*np.ptp(t)>max(.4,noise*4)
                # Range rate already includes ego motion. Never add GPS speed twice.
                if ego is not None and closing>ego+55:
                    continue
                result[k] = now,closing if reliable else None,now/closing if reliable else None
        self.data = current
        return result


class Freeze:
    def __init__(self):
        self.last = None
        self.since = None

    def frozen(self,f,now):
        view = cv2.resize(f,(64,40))
        if not np.array_equal(view,self.last):
            self.last,self.since = view,now
        return now-self.since>=2
