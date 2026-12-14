import argparse
from collections import Counter
from pathlib import Path
import threading
import time
import winsound

import cv2
import numpy as np
from risk import Alarm, Motion, Risk, RANK, half_path
from modes import ManualMode, MODES, ModeSource
from vehicles import ROOT, Detector, Tracker

TITLE = "NightGuard | Phase 3 | Q exit | B tone"
COLORS = {"UNKNOWN":(195,195,195),"LOW":(100,220,120),
          "MODERATE":(0,190,255),"HIGH":(60,60,255)}


def tone(level):
    try:
        winsound.Beep(1350 if level=="HIGH" else 820, 240)
    except RuntimeError:
        winsound.MessageBeep()


def draw(frame, tracks, results, level, status, backend, mode):
    h,w = frame.shape[:2]
    for sign in (-1,1):
        def point(y):
            return int(w*(.5+sign*half_path(y,mode))), int(y*h)
        cv2.line(frame,point(.52),point(1),(210,160,70),2)
    for k,(x,y,a,b),kind,score in tracks:
        risk,ttc = results[k]
        color = COLORS[risk]
        cv2.rectangle(frame,(x,y),(x+a,y+b),color,2)
        label = f"#{k} {kind} {score:.0%} {risk}"
        if ttc:
            label += f" TTC~{ttc:.1f}s"
        pos = max(0,min(x,w-310)),max(72,y-6)
        for ink,size in [((0,0,0),3),(color,1)]:
            cv2.putText(frame,label,pos,0,.5,ink,size)
    cv2.rectangle(frame,(0,0),(w,52),(18,18,18),-1)
    cv2.putText(frame,f"{mode.upper()} | {level} | {backend} | 1/2/3",(9,23),
                0,.65,COLORS[level],2)
    cv2.putText(frame,status,(9,45),0,.48,(220,220,220),1)
    cv2.imshow(TITLE,frame)


class ApproachDemo:
    """Deterministic 25 Hz detector fixture, impact extrapolated at 6 s."""
    def __init__(self):
        self.index = 0
        self.background = np.random.default_rng(7).integers(
            32,85,(720,1280,3),dtype=np.uint8)

    def read(self):
        self.t = self.index/25
        self.index += 1
        frame = self.background.copy()
        w = round(480/(6-self.t))
        h = round(w*.6)
        self.box = (640-w//2,400,w,h)
        x,y,_,_ = self.box
        cv2.rectangle(frame,(x,y),(x+w,y+h),(150,100,40),-1)
        cv2.putText(frame,"SYNTHETIC BOX | detector bypassed",(30,125),
                    0,.8,(255,255,255),2)
        return self.t<=5,frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source",nargs="?",default=str(ROOT/"traffic-demo.mp4"))
    parser.add_argument("--backend",choices=["auto","gpu","cpu"],default="auto")
    parser.add_argument("--device",type=int,default=0)
    parser.add_argument("--headless",action="store_true")
    parser.add_argument("--mute",action="store_true")
    parser.add_argument("--frames",type=int,default=0)
    parser.add_argument("--synthetic",action="store_true")
    parser.add_argument("--mode",choices=MODES,default="city")
    args = parser.parse_args()
    demo = ApproachDemo() if args.synthetic else None
    camera = not demo and args.source.isdecimal()
    if not demo and not camera and not Path(args.source).is_file():
        parser.error("Choose a local video or camera index")
    detector = None if demo else Detector(args.backend,args.device)
    manual = ManualMode(args.mode)
    source: ModeSource = manual
    tracker, motion = Tracker(), Motion()
    risk, alarm = Risk(source.current()), Alarm()
    cap = demo or cv2.VideoCapture(int(args.source) if camera else args.source)
    counts = Counter()
    n = unstable = alerts = 0
    start = time.monotonic()
    origin = None
    try:
        while not args.frames or n<args.frames:
            ok,frame = cap.read()
            if not ok:
                if camera or n==0:
                    raise SystemExit("No frames. Check camera access or file.")
                break
            t = demo.t if demo else time.monotonic() if camera else cap.get(cv2.CAP_PROP_POS_MSEC)/1000
            if origin is None:
                origin = t
            detections = [(demo.box,"car",1.0)] if demo else detector(frame)
            tracks = tracker.update(detections)
            h,w = frame.shape[:2]
            stable = motion.stable(frame,tracks)
            unstable += int(not stable)
            mode = source.current()
            if mode != risk.mode:
                risk, alarm = Risk(mode), Alarm()
            results = risk.update(t,tracks,w,h,stable)
            level = max((s for s,_ in results.values()),key=RANK.get,default="UNKNOWN")
            counts[level] += 1
            n += 1
            if not args.mute and alarm.due(level,time.monotonic(),mode):
                threading.Thread(target=tone,args=(level,),daemon=True).start()
                alerts += 1
            if not args.headless:
                status = ("Motion uncertain" if not stable else
                          "No reliable path estimate" if level=="UNKNOWN" else
                          "Estimated from box growth | evaluated tracks only")
                draw(frame,tracks,results,level,status,"Simulation" if demo else detector.backend,mode)
                delay = 0 if camera else t-origin-(time.monotonic()-start)
                key = cv2.waitKey(1+int(1000*min(.25,max(0,delay)))) & 255
                if key in (27,113) or cv2.getWindowProperty(TITLE,cv2.WND_PROP_VISIBLE)<1:
                    break
                manual.key(key)
                if key==98 and not args.mute:
                    tone("HIGH")
    finally:
        if not demo:
            cap.release()
        cv2.destroyAllWindows()
    print(n,"frames",dict(counts),"motion gated",unstable,"alerts",alerts,
          "fps",round(n/(time.monotonic()-start),1))


if __name__=="__main__":
    main()

