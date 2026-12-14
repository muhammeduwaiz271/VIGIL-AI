"""Paired measurements on the same images and recorded source timestamps."""
from collections import Counter
from desktop_core import Road, Corridor, ROOT
from vehicles import overlap
from night import LightConfig, Lighting
from fetch_night import sample,CACHE
import time
import cv2
import numpy as np


class Silent:
    def __init__(self):
        self.events = Counter()

    def push(self,name):
        self.events[name] += 1


def images(model):
    cases = sample()
    for mode in ("Normal","Enhanced low-light","Automatic"):
        scores = {4:Counter(),10:Counter()}
        for im,annotations in cases:
            frame = cv2.imread(str(CACHE/im["file_name"]))
            assert frame is not None and frame.shape[:2]==(im["height"],im["width"])
            detections = model(Lighting().apply(frame,LightConfig(mode)))
            for cls,name in [(4,"car"),(10,"pedestrian")]:
                boxes = [a["bbox"] for a in annotations if a["category_id"]==cls]
                for box,label,score in sorted(detections,key=lambda x:-x[2]):
                    if label!=name:
                        continue
                    best,i = max(((overlap(box,b),j) for j,b in enumerate(boxes)),default=(0,None))
                    if best>=.5:
                        scores[cls]["tp"] += 1
                        boxes.pop(i)
                    else:
                        scores[cls]["fp"] += 1
                scores[cls]["fn"] += len(boxes)
        for cls,d in scores.items():
            print(mode,cls,len(cases),dict(d),"P",round(d["tp"]/max(1,d["tp"]+d["fp"]),4),
                  "R",round(d["tp"]/max(1,d["tp"]+d["fn"]),4),flush=True)


def road(mode):
    engine = Road()
    assert engine.detector and engine.damage
    cap = cv2.VideoCapture(str(ROOT/"night-road.mp4"))
    light,config,path,silent = Lighting(),LightConfig(mode),Corridor(),Silent()
    counts,boxes,damage = Counter(),Counter(),Counter()
    costs = []
    start = time.perf_counter()
    while True:
        ok,frame = cap.read()
        if not ok:
            break
        then = time.perf_counter()
        f = light.apply(frame,config)
        if light.bad:
            engine.reset_tracking()
            counts["UNKNOWN"] += 1
        else:
            row = engine.step(f,cap.get(0)/1000,"city",path,silent)
            counts[row["level"]] += 1
            boxes.update(label for _,label,age in engine.tracker.live.values() if age==0)
            if engine.n%2==1:
                damage.update(x[2] for x in engine.boxes)
        costs.append(1000*(time.perf_counter()-then))
    cap.release()
    assert not engine.errors and len(costs)==1283
    print(mode,len(costs),dict(counts),dict(boxes),dict(damage),dict(silent.events),
          "fps",round(len(costs)/(time.perf_counter()-start),1),
          "ms",np.percentile(costs,[50,95]),flush=True)


if __name__=="__main__":
    from vehicles import Detector
    images(Detector())
    for mode in ("Normal","Enhanced low-light"):
        road(mode)

