"""One-time optional download for the paired evaluation, not used at runtime."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import urllib.request as web
import cv2

BASE = "https://huggingface.co/datasets/fuhao7i/ExDark/resolve/46f35580f51258bb1e766d428495836a3fd7c09d/JPEGImages/"
ROOT = Path(__file__).resolve().parent
CACHE = ROOT/"night-sample"


def sample():
    data = json.loads((ROOT/"night-labels.json").read_text())
    rng = random.Random(501)
    selected = set()
    for category in (4,10):
        ids = sorted({a["image_id"] for a in data["annotations"] if a["category_id"]==category})
        selected.update(rng.sample(ids,40))
    return [(im,[a for a in data["annotations"] if a["image_id"]==im["id"]])
            for im in data["images"] if im["id"] in selected]


def download(item):
    im,_ = item
    name = Path(im["file_name"]).name
    path = CACHE/name
    for _ in range(3):
        try:
            if not path.exists():
                with web.urlopen(BASE+"IMGS/"+name,timeout=25) as response:
                    path.write_bytes(response.read())
            img = cv2.imread(str(path))
            if img is not None and img.shape[:2]==(im["height"],im["width"]):
                return True
        except OSError:
            continue
    print("Unavailable",name)
    return False


if __name__=="__main__":
    CACHE.mkdir(exist_ok=True)
    if not (ROOT/"night-labels.json").exists():
        (ROOT/"night-labels.json").write_bytes(web.urlopen(BASE+"test.json").read())
    items = sample()
    with ThreadPoolExecutor(5) as pool:
        print(sum(pool.map(download,items)),"of",len(items))

