"""Bengkulu Nighttime Pothole Dataset, Bumbii12, CC BY 4.0."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.parse import quote
import json
from desktop_core import ROOT, Damage
from vehicles import overlap
from night import Lighting,LightConfig
import cv2

REPO = "Bumbii12/Bengkulu-Nighttime-Pothole-Dataset"
CACHE = ROOT/"night-potholes"


def fetch():
    CACHE.mkdir(exist_ok=True)
    index = CACHE/"index.json"
    if not index.exists():
        index.write_bytes(urlopen("https://api.github.com/repos/"+REPO+"/git/trees/800cc335276bfe4ba6dc939d96ab01dad32ace24?recursive=1").read())
    tree = json.loads(index.read_bytes())
    files = {f["path"]:f.get("size") for f in tree["tree"]}
    pairs = []
    for name in sorted(files):
        label = "labels/"+Path(name).stem+".txt"
        if name.startswith("images/") and name.lower().endswith((".jpg",".png",".jpeg")) and label in files:
            pairs.append((name,label))
    print(tree["sha"],len(pairs),"pairs",flush=True)
    assert pairs
    pairs = pairs[:40]
    for folder in ("images","labels"):
        (CACHE/folder).mkdir(exist_ok=True)
    def save(name):
        dest = CACHE/name
        if len(Path(name).parts)!=2 or dest.resolve().parent.parent!=CACHE.resolve():
            raise ValueError(str(dest.resolve()))
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.exists() or dest.stat().st_size!=files[name]:
            url = "https://raw.githubusercontent.com/"+REPO+"/"+tree["sha"]+"/"+quote(name)
            with urlopen(url,timeout=30) as response:
                dest.write_bytes(response.read())
        assert dest.stat().st_size==files[name]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(save,[p for pair in pairs for p in pair]))
    return pairs


if __name__=="__main__":
    pairs = fetch()
    model = Damage()
    for mode in ["Normal","Enhanced low-light","Automatic"]:
        tp = fp = fn = 0
        for image,label in pairs:
            f = cv2.imread(str(CACHE/image))
            h,w = f.shape[:2]
            truth = []
            for line in (CACHE/label).read_text(encoding="utf-8-sig").splitlines():
                if not line.strip():
                    continue
                cls,x,y,a,b = map(float,line.split())
                assert cls==0 and a>0 and b>0
                truth.append(((x-a/2)*w,(y-b/2)*h,a*w,b*h))
            for box,name,score in sorted(model(Lighting().apply(f,LightConfig(mode))),key=lambda d:-d[2]):
                if name!="pothole":
                    continue
                iou,k = max(((overlap(box,g),i) for i,g in enumerate(truth)),default=(0,None))
                if iou>=.5:
                    tp += 1
                    truth.pop(k)
                else:
                    fp += 1
            fn += len(truth)
        print(mode,len(pairs),tp,fp,fn,"P",tp/(tp+fp) if tp+fp else None,"R",tp/(tp+fn))

