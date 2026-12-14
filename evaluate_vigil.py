"""Local-only score comparisons. No downloads or saved images."""
from pathlib import Path
from desktop_core import ROOT
from hazards import Damage
from vehicles import Detector,overlap
from compare_modes import evaluate,synthetic
from night import LightConfig,Lighting
from evaluate_night import images
import cv2


def score(folder,pairs,model,mode="Automatic"):
    totals = {t:[0,0,0] for t in (.25,.20,.15)}
    for path,ref in pairs:
        f = cv2.imread(str(path))
        h,w = f.shape[:2]
        truth = []
        for line in ref.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                cls,x,y,a,b = map(float,line.split())
                assert cls==0 and min(a,b)>0
                truth.append(((x-a/2)*w,(y-b/2)*h,a*w,b*h))
        detections = sorted(model(Lighting().apply(f,LightConfig(mode))),key=lambda d:-d[2])
        for threshold,count in totals.items():
            boxes = truth.copy()
            for box,name,conf in detections:
                if name!="pothole" or conf<threshold:
                    continue
                iou,i = max(((overlap(box,g),i) for i,g in enumerate(boxes)),default=(0,None))
                if iou>=.5:
                    count[0]+=1
                    boxes.pop(i)
                else:
                    count[1]+=1
            count[2]+=len(boxes)
    for threshold,(tp,fp,fn) in totals.items():
        print(folder,mode,len(pairs),threshold,tp,fp,fn,round(tp/max(tp+fp,1),4),round(tp/max(tp+fn,1),4),flush=True)


if __name__=="__main__":
    for case in ("car","person","crossing","static","stops","receding","adjacent","loss"):
        print(case,{m:([round(6-t,2) for t,_ in es] if case in ("car","person","crossing") else len(es))
                    for m,(_,es) in evaluate(synthetic(case)).items()})
    model = Damage()
    model.threshold = .15
    daytime = [(p,p.with_suffix(".txt")) for p in sorted((ROOT/"holdout7").glob("*.jpg"))]
    night = [(p,p.parent.parent/"labels"/(p.stem+".txt")) for p in sorted((ROOT/"night-potholes/images").iterdir())]
    assert len(daytime)==100 and len(night)==40
    score("holdout7",daytime,model,"Normal")
    score("holdout7",daytime,model)
    score("Bengkulu",night,model)
    images(Detector())
