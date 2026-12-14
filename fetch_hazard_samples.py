import json,urllib.request as u
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
repo = "BhagyaSreeV29/Pot-Hole-Detection"
files = json.load(u.urlopen("https://api.github.com/repos/"+repo+"/git/trees/b4fcbf29d8725ccf4f7c2662d1e9051719c64a4f?recursive=1"))
print(files["sha"])
def download(item):
    name=item["path"]
    if not name.startswith(("Data/images/","Data/labels/")) or not name.endswith((".jpg",".txt")):
        return
    dest=Path("hazard-samples")/name
    dest.parent.mkdir(exist_ok=True,parents=True)
    for attempt in range(3):
        try:
            data=u.urlopen("https://raw.githubusercontent.com/"+repo+"/"+files["sha"]+"/"+name,timeout=20).read()
            if len(data)==item["size"]:
                dest.write_bytes(data)
                return
        except OSError:
            pass
    print("failed",name)
with ThreadPoolExecutor(6) as pool:
    list(pool.map(download,files["tree"]))
print([x["path"] for x in files["tree"] if x["path"].endswith((".yaml",".md"))])
print([p.read_text()[:80] for p in list(Path("hazard-samples").rglob("*.txt"))[:5]])
