from evaluate_vigil import *
import numpy as np
class Crop:
 def __init__(self):
  self.model=Damage()
  self.model.threshold=.20
 def __call__(self,f):
  hits=self.model(f)
  h,w=f.shape[:2]
  y=h//3
  x=w//8
  for (a,b,c,d),label,p in self.model(f[y:,x:w-x]):
   box=[x+a,y+b,c,d]
   if label=="pothole" and p>=.35 and all(overlap(box,q)<.4 for q,n,_ in hits if n==label):
    hits.append((box,label,p))
  return hits
model=Crop()
d=ROOT/"hazard-samples"/"Data"
score("tune",[(p,(d/"labels"/p.relative_to(d/"images")).with_suffix(".txt")) for p in (d/"images").rglob("*.jpg")],model)
score("test",[(p,p.with_suffix(".txt")) for p in (ROOT/"holdout7").glob("*.jpg")],model)
images(Detector())
