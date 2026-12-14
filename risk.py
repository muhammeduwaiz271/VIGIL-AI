"""Phase 3. All times in seconds. No metric range or velocity estimates."""
from collections import deque
import math
from modes import MODES
import cv2
import numpy as np

UNKNOWN = ("UNKNOWN", None)
RANK = {"UNKNOWN": 0, "LOW": 1, "MODERATE": 2, "HIGH": 3}


def half_path(y, mode="city"):
    return MODES[mode].width * (.065 + .30 * (y - .52) / .48)


def in_path(box, width, height, mode="city"):
    x, y, w, h = box
    foot = (y+h)/height
    return (.52 <= foot <= 1 and
            abs((x+w/2)/width-.5) <= half_path(foot, mode) + (.05 if mode=="highway" else .2)*w/width)


class Motion:
    """Reject abrupt background translation, rotation, scale changes or poor fits."""
    def __init__(self):
        self.previous = None

    def stable(self, frame, tracks):
        gray = cv2.cvtColor(cv2.resize(frame, (320,180)), cv2.COLOR_BGR2GRAY)
        mask = np.full_like(gray, 255)
        mask[125:] = 0
        h,w = frame.shape[:2]
        for _,(x,y,a,b),_,_ in tracks:
            cv2.rectangle(mask, (int(x*320/w),int(y*180/h)),
                          (int((x+a)*320/w),int((y+b)*180/h)),0,-1)
        old = self.previous
        self.previous = gray, mask
        if old is None:
            return False
        prev, valid = old
        p = cv2.goodFeaturesToTrack(prev, 100, .012, 7, mask=valid)
        if p is None or len(p)<12:
            return False
        q, status, err = cv2.calcOpticalFlowPyrLK(prev,gray,p,None,
                                                  winSize=(15,15),maxLevel=2)
        if q is None:
            return False
        good = (status.ravel()>0) & (err.ravel()<22)
        if good.sum()<12:
            return False
        affine, support = cv2.estimateAffinePartial2D(p[good],q[good],
                                                      ransacReprojThreshold=2)
        if affine is None or support.sum()<10 or support.mean()<.48:
            return False
        a,b,dx = affine[0]
        dy = affine[1,2]
        return (abs(math.hypot(a,b)-1)<.014 and abs(b)<.025
                and math.hypot(dx,dy)<9)


class History:
    def __init__(self):
        self.samples = deque(maxlen=128)
        self.pending = None
        self.level = "UNKNOWN"

    def observe(self,t,box,policy):
        x,y,w,h = box
        if self.samples:
            last, a,b,c,d = self.samples[-1]
            if (not 0 < t-last <= .25 or abs(math.log(w/c))>.22
                    or abs(math.log(h/d))>.22 or abs(x+w/2-a-c/2)>.32*c
                    or abs(y+h/2-b-d/2)>.32*d):
                self.__init__()
        self.samples.append((t,x,y,w,h))
        while t-self.samples[0][0] > .85:
            self.samples.popleft()
        if len(self.samples)<6 or t-self.samples[0][0]<.48:
            return UNKNOWN
        data = np.asarray(self.samples)
        times = data[:,0]-t
        sizes = data[:,3:]
        # With constant closing speed, inverse projected length is linear.
        inv = 1/sizes
        inv /= np.median(inv,axis=0)
        centered = times-times.mean()
        slope = centered @ inv / (centered @ centered)
        now = inv.mean(axis=0)-slope*times.mean()
        residual = inv - now - times[:,None]*slope
        if np.min(now)<=.1 or not np.isfinite(now).all():
            self.__init__()
            return UNKNOWN
        rates = -slope/now
        rate = rates.mean()
        if (np.max(np.abs(residual))>.115 or np.std(residual)>.045
                or abs(rates[0]-rates[1])>max(.12,abs(rate)*.48)):
            self.pending = None
            self.level = "UNKNOWN"
            return UNKNOWN
        ttc = 1/rate if min(rates)>.055 and rate>.09 else None
        target = ("HIGH" if ttc and ttc<=policy.high else
                  "MODERATE" if ttc and ttc<=policy.moderate else "LOW")
        if self.pending is None or self.pending[0]!=target:
            self.pending = target,t
        delay = policy.persistence if target=="MODERATE" and self.level!="HIGH" else .16
        if t-self.pending[1]>=delay:
            self.level = target
        return self.level, ttc if self.level!="UNKNOWN" else None


class Risk:
    def __init__(self, mode="city",bridge_gap=False):
        self.bridge_gap = bridge_gap
        self.mode = mode
        self.histories = {}

    def update(self, t, tracks, width, height, stable, gate=None):
        results, current = {}, {}
        for k,box,label,score in tracks:
            x,y,w,h = box
            results[k] = UNKNOWN
            if (not stable or not math.isfinite(t)
                    or not all(map(math.isfinite,(x,y,w,h,score))) or not .45<=score<=1 or min(w,h)<22 or min(x,y)<2
                    or x+w>=width-2 or y+h>=height-2
                    or not (gate(box,label) if gate else in_path(box,width,height,self.mode))):
                continue
            history = self.histories.get(k) or History()
            current[k] = history
            results[k] = history.observe(t,box,MODES[self.mode])
        # Carry evidence only for briefly absent IDs. Never publish a missing box.
        if self.bridge_gap and stable:
            for key,hist in self.histories.items():
                if key not in results and hist.samples and 0<t-hist.samples[-1][0]<=.12:
                    current[key] = hist
        self.histories = current
        return results


class Alarm:
    def __init__(self):
        self.next = 0
        self.last = "UNKNOWN"

    def due(self, level, wall, mode="city"):
        play = level in ("MODERATE","HIGH") and (
            wall>=self.next or (level=="HIGH" and self.last=="MODERATE"))
        if play:
            self.next = wall + (1.5 if level=="HIGH" else MODES[mode].repeat)
            self.last = level
        return play
