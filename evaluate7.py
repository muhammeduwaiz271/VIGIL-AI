"""Paired held-out pothole evaluation. One model inference per image."""
from desktop_core import ROOT,Damage,cv2
import json
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
from vehicles import overlap

CACHE = ROOT/"holdout7"
REPO = "Ryukijano/Pothole-detection-Yolov8"
REV = "7191ceeb92bbf46359794d7ba23a884043da96e1"


def fetch():
    CACHE.mkdir(exist_ok=True)
    index = CACHE/"files.json"
    if not index.exists():
        index.write_bytes(urlopen("https://huggingface.co/api/datasets/"+REPO+"/revision/"+REV,timeout=25).read())
    paths = [f["rfilename"] for f in json.loads(index.read_bytes())["siblings"]]
    def get(name):
        dest = CACHE/Path(name).name
        for i in range(3):
            if dest.exists():
                return dest
            try:
                dest.write_bytes(urlopen("https://huggingface.co/datasets/"+REPO+"/resolve/"+REV+"/"+quote(name),timeout=18).read())
            except OSError:
                if i==2:
                    raise
        return dest
    print(get("data.yaml").read_text()[:500],flush=True)
    pics = sorted(n for n in paths if n.startswith("test/images/") and n.endswith(".jpg"))
    pairs = [(n,n.replace("/images/","/labels/")[:-4]+".txt") for n in pics]
    assert pairs and all(b in paths for a,b in pairs)
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(get,[name for pair in pairs for name in pair]))
    return [(get(a),get(b)) for a,b in pairs]


def evaluate(pairs,model):
    totals = [[0,0,0] for _ in range(2)]
    for image,labels in pairs:
        f = cv2.imread(str(image))
        h,w = f.shape[:2]
        gt = []
        for line in labels.read_text().splitlines():
            if not line.strip():
                continue
            cls,x,y,a,b = map(float,line.split())
            assert cls==0 and a>0 and b>0
            gt.append(((x-a/2)*w,(y-b/2)*h,a*w,b*h))
        detections = sorted(model(f),key=lambda d:-d[2])
        for total,threshold in zip(totals,[.25,.20]):
            truth = gt.copy()
            for box,name,score in detections:
                if name!="pothole" or score<threshold:
                    continue
                s,i = max(((overlap(box,g),i) for i,g in enumerate(truth)),default=(0,None))
                if s>=.5:
                    total[0]+=1
                    truth.pop(i)
                else:
                    total[1]+=1
            total[2]+=len(truth)
    print(len(pairs),totals,flush=True)


if __name__=="__main__":
    model = Damage()
    model.threshold = .20
    evaluate(fetch(),model)
    root = ROOT/"hazard-samples"/"Data"
    evaluate([(p,(root/"labels"/p.relative_to(root/"images")).with_suffix(".txt"))
              for p in (root/"images").rglob("*.jpg")],model)

