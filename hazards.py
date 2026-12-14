"""Standalone Phase 3B. No external services at runtime."""
import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import hashlib
import threading
import time
import winsound
import cv2
import numpy as np

from vehicles import Tracker, ROOT, local_model
from risk import in_path, half_path

LABELS = ("longitudinal crack","transverse crack","alligator crack","pothole")
SHA = "6d081436432f93aafebeb990f053cd181131898b5655ee8bb44ad039e67e7061"
TITLE = "VIGIL AI | Road hazards | Q quit | B sound"


class Damage:
    threshold = .25
    def __init__(self, cpu=False, device=0):
        import onnxruntime as ort
        path = local_model("hazard.onnx")
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=SHA:
            raise SystemExit("Missing or unexpected hazard.onnx. See HAZARDS.md.")
        opts = ort.SessionOptions()
        opts.enable_mem_pattern = False
        opts.intra_op_num_threads = 4
        providers = ["CPUExecutionProvider"]
        if not cpu and "DmlExecutionProvider" in ort.get_available_providers():
            providers.insert(0,("DmlExecutionProvider",{"device_id":device}))
        try:
            self.net = ort.InferenceSession(str(path),opts,providers=providers)
        except Exception:
            if len(providers)==1:
                raise
            self.net = ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])
        self.key = self.net.get_inputs()[0].name
        self.backend = self.net.get_providers()[0].replace("ExecutionProvider","")
        print(self.backend, flush=True)

    def __call__(self,frame):
        h,w = frame.shape[:2]
        scale = 640/max(h,w)
        a,b = max(1,round(w*scale)),max(1,round(h*scale))
        x,y = (640-a)//2,(640-b)//2
        canvas = np.full((640,640,3),114,np.uint8)
        canvas[y:y+b,x:x+a] = cv2.resize(frame,(a,b))
        blob = cv2.dnn.blobFromImage(canvas,1/255,swapRB=True)
        pred = self.net.run(None,{self.key:blob})[0][0].T
        scores = pred[:,4:].max(1)
        idx = np.flatnonzero(scores>=self.threshold)
        if not len(idx):
            return []
        rows = pred[idx]
        cls = rows[:,4:].argmax(1).tolist()
        conf = scores[idx].tolist()
        xy = rows[:,:2]-[x,y]
        half = rows[:,2:4]/2
        lo = np.clip((xy-half)/scale,0,[w,h]).round().astype(int)
        hi = np.clip((xy+half)/scale,0,[w,h]).round().astype(int)
        boxes = np.column_stack((lo,hi-lo)).tolist()
        keep = cv2.dnn.NMSBoxesBatched(boxes,conf,cls,self.threshold,.55)
        return [(boxes[i],LABELS[cls[i]],conf[i]) for i in np.ravel(keep)
                if min(boxes[i][2:])>1 and (cls[i]==3 or conf[i]>=.25)]


@dataclass(frozen=True)
class Context:
    seconds: float
    gps_lat_lon: tuple | None = None
    acceleration_xyz: tuple | None = None


class Warnings:
    def __init__(self):
        self.live = {}
        self.last = -1
        self.next = -1

    def update(self,ctx,tracks,w,h,gate=None):
        t = ctx.seconds
        if not 0<t-self.last<=.35:
            self.live.clear()
        self.last = t
        new, ready = {}, []
        for k,box,name,score in tracks:
            if score<.45 or not (gate(box) if gate else in_path(box,w,h,"stationary")):
                continue
            start,count,played = self.live.get(k,(t,0,False))
            new[k] = start,count+1,played
            if not played and count>=2 and t-start>=.08 and t>=self.next:
                ready.append((name=="pothole",score,k,name))
        self.live = new
        if ready:
            _,_,k,name = max(ready)
            self.live[k] = (*new[k][:2],True)
            self.next = t+4
            return name


def chime(name):
    try:
        for hz in ((550,850,1200) if name=="pothole" else (1150,750,450)):
            winsound.Beep(hz,115)
    except RuntimeError:
        winsound.MessageBeep()


def show(frame,tracks,alert,fps,backend):
    h,w = frame.shape[:2]
    for sign in (-1,1):
        pts = [(int(w*(.5+sign*half_path(y,"stationary"))),int(h*y)-1)
               for y in (.52,1)]
        cv2.line(frame,*pts,(230,160,70),2)
    for k,box,name,score in tracks:
        x,y,a,b = box
        color = (40,150,255) if in_path(box,w,h,"stationary") else (180,180,180)
        cv2.rectangle(frame,(x,y),(x+a,y+b),color,2)
        pos = max(0,min(x,w-235)),max(48,y-5)
        for ink,size in [((0,0,0),3),(color,1)]:
            cv2.putText(frame,f"{name} {score:.0%}",pos,0,.51,ink,size)
    cv2.rectangle(frame,(0,0),(w,30),(25,25,25),-1)
    cv2.putText(frame,f"{backend} {fps:.1f} FPS | {alert or 'Road surface'}",
                (8,22),0,.6,(70,190,255),2)
    cv2.imshow(TITLE,frame)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source",nargs="?",default=str(ROOT/"hazard-road.mp4"))
    p.add_argument("--cpu",action="store_true")
    p.add_argument("--device",type=int,default=0)
    p.add_argument("--mute",action="store_true")
    p.add_argument("--headless",action="store_true")
    args = p.parse_args()
    camera = args.source.isdecimal()
    if not camera and not Path(args.source).is_file():
        p.error("Choose a camera index or existing local file")
    image = Path(args.source).suffix.lower() in (".jpg",".png",".jpeg",".webp")
    model = Damage(args.cpu,args.device)
    tracker, warnings = Tracker(),Warnings()
    cap = None if image else cv2.VideoCapture(int(args.source) if camera else args.source)
    counts,events = Counter(),[]
    n = hits = 0
    alert,until = "",-1
    start = time.monotonic()
    try:
        while True:
            frame = cv2.imread(args.source) if image else cap.read()[1]
            if frame is None:
                if not n or camera:
                    raise SystemExit("No frames received")
                break
            t = time.monotonic()-start if camera or image else cap.get(0)/1000
            tracks = tracker.update(model(frame))
            counts.update(row[2] for row in tracks)
            n += 1
            hits += bool(tracks)
            event = warnings.update(Context(t),tracks,*frame.shape[1::-1])
            if event:
                events.append((round(t,2),event))
                alert,until = event,t+1
                if not args.mute and not args.headless:
                    threading.Thread(target=chime,args=(event,),daemon=True).start()
            if not args.headless:
                show(frame,tracks,alert if t<until else "",n/(time.monotonic()-start),model.backend)
                delay = 1 if camera else max(1,min(200,int(1000*(t-time.monotonic()+start))))
                key = cv2.waitKey(0 if image else delay) & 255
                if key==98 and not args.mute:
                    chime("pothole")
                if key in (27,113) or cv2.getWindowProperty(TITLE,cv2.WND_PROP_VISIBLE)<1:
                    break
            if image:
                break
    finally:
        if cap:
            cap.release()
        cv2.destroyAllWindows()
    print(n,"frames",hits,"positive frames",dict(counts),"events",events,
          round(n/(time.monotonic()-start),1),"FPS")


if __name__=="__main__":
    main()
