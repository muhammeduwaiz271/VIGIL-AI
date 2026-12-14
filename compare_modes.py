"""Compare policies on identical tracks. No sound or file writes."""
from collections import Counter
import cv2
from modes import MODES
from risk import Alarm, Motion, Risk, RANK
from vehicles import ROOT, Detector, Tracker


def evaluate(stream):
    policies = {m:(Risk(m), Alarm(), Counter(), []) for m in MODES}
    for t,tracks,w,h,stable in stream:
        for m,(risk,alarm,counts,events) in policies.items():
            results = risk.update(t,tracks,w,h,stable)
            level = max((v[0] for v in results.values()),key=RANK.get,default="UNKNOWN")
            counts[level] += 1
            if alarm.due(level,t,m):
                events.append((t,level))
    return {m:(counts,events) for m,(_,_,counts,events) in policies.items()}


def synthetic(case):
    tracker = Tracker()
    for i in range(126):
        t = i/25
        growth = 6/(6-t)
        cx = 640
        label = "car"
        if case=="static":
            growth = 1
        elif case=="stops":
            growth = 1+.03*min(t,1)+.03*max(0,min(1,t-3))
        elif case=="adjacent":
            cx = 1050
        elif case in ("person","crossing"):
            if case=="crossing":
                cx = round(960-80*min(t,4))
            label = "pedestrian"
        elif case=="receding":
            growth = 1.5-.1*t
        elif case=="edge":
            cx = 827
        w,h = (round(32*growth),round(64*growth)) if label=="pedestrian" else (
            round(80*growth),round(48*growth))
        detections = [((cx-w//2,380,w,h),label,.95)]
        if case=="loss" and i%10==0:
            detections = []
        yield t,tracker.update(detections),1280,720,True


def footage(name, detector):
    tracker, motion = Tracker(), Motion()
    cap = cv2.VideoCapture(str(ROOT/name))
    try:
        if not cap.isOpened():
            raise RuntimeError(name)
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            tracks = tracker.update(detector(frame))
            yield cap.get(0)/1000,tracks,*frame.shape[1::-1],motion.stable(frame,tracks)
    finally:
        cap.release()


if __name__=="__main__":
    for case in ["car","person","crossing","loss","static","stops","adjacent","receding","edge"]:
        print(case,{m:events for m,(_,events) in evaluate(synthetic(case)).items()})
    detector = Detector()
    for name in ["traffic-demo.mp4","highway.mp4"]:
        print(name,evaluate(footage(name,detector)))

