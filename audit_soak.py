"""Timed dashboard soak. Webcam in RAM, public clips, no phone, no alerts or frame storage."""
import argparse
from collections import Counter
import hashlib
import json
import time
from unittest.mock import patch
from pathlib import Path

from dashboard import Dashboard,tk,ROOT,np
import desktop_core as core

REAL = core.cv2.VideoCapture
CLIPS = ["night-road.mp4","highway.mp4","hazard-road.mp4"]
version = hashlib.sha256(b''.join((ROOT/n).read_bytes() for n in
    ["dashboard.py","desktop_core.py","night.py","lanes.py","risk.py","vehicles.py","hazards.py"])).hexdigest()


class Playlist:
    def __init__(self):
        self.index = -1
        self.offset = 0
        self.next()

    def next(self):
        self.index += 1
        self.name = CLIPS[self.index%len(CLIPS)]
        self.cap = REAL(str(ROOT/self.name))
        if not self.cap.isOpened():
            raise RuntimeError("Cannot open "+self.name)

    def isOpened(self):
        return self.cap.isOpened()

    def get(self,k):
        return self.offset+self.cap.get(k) if k==0 else self.cap.get(k)

    def read(self):
        ok,f = self.cap.read()
        if ok:
            return ok,f
        self.offset += 1000*self.cap.get(7)/self.cap.get(5)
        self.release()
        self.next()
        return self.cap.read()

    def release(self):
        self.cap.release()


def capture(src,*args):
    if isinstance(src,int):
        return REAL(src,*args)
    return Playlist()


class MeasuredLight(core.Lighting):
    def __init__(self,driver=False):
        super().__init__(driver=driver)
        self.stream = "Driver" if driver else "Road"

    def apply(self,raw,cfg):
        result = super().apply(raw,cfg)
        if "software" in self.tag:
            counts[self.stream+" enhanced"] += 1
        return result


class MeasuredRoad(core.Road):
    def step(self,f,t,*args):
        shape = f.shape
        if getattr(self,"last_shape",None)!=shape:
            self.reset_tracking()
            self.last_shape = shape
        row = super().step(f,t,*args)
        for name in ("detector","damage"):
            model = getattr(self,name)
            if model is not None:
                counts[name+" "+model.net.get_providers()[0]] += 1
        counts[row["lane"]] += 1
        counts[row["level"]] += 1
        counts["traffic frames"] += int(bool(self.tracker.live))
        counts["hazard passes"] += int(self.n%2==1)
        counts["hazard frames"] += int(bool(self.boxes))
        counts["model errors"] += int(bool(self.errors))
        return row


class Audit(Dashboard):
    def start(self,demo=False):
        self.road = str(ROOT/CLIPS[0])
        super().start(False)
        self.message = "Offline audit / emergency transport disabled"
        for key in self.display:
            self.session.stats[key] = []
        self.waiting = time.perf_counter()
        self.begin = None
        self.samples = []
        self.root.after(250,self.watch)

    def watch(self):
        s = self.session
        now = time.perf_counter()
        if self.begin is None:
            if not all(s.stats.values()):
                if now-self.waiting>35:
                    self.stop()
                    raise RuntimeError("Missing feed during warm-up")
                self.root.after(250,self.watch)
                return
            self.begin = now
            counts.clear()
            self.base = {k:(len(s.stats[k]),len(self.display[k])) for k in self.display}
            self.next_sample = 0
        elapsed = now-self.begin
        if elapsed>=self.next_sample or elapsed>=duration:
            sample = [round(elapsed,2),*(len(s.stats[k])-self.base[k][0] for k in self.display),
                      round(self.rss[-1],1),self.vram[-1] if self.vram else None]
            self.samples.append(sample)
            print("seconds,driver,road,RSS MiB,device GPU MiB",sample,flush=True)
            self.next_sample += 60
        if elapsed>=duration:
            result = dict(seconds=elapsed,code_hash=version,counts=dict(counts),samples=self.samples,
                          peak_rss=max(self.rss),gpu_start=self.vram[:1],peak_gpu=max(self.vram,default=None),
                          gpu_samples=len(self.vram),callback_errors=errors)
            for k,(i,j) in self.base.items():
                rows = s.stats[k][i:]
                latency = self.display[k][j:]
                result[k] = dict(frames=len(rows),fps=len(rows)/elapsed,rendered=len(latency),
                    rendered_fps=len(latency)/elapsed,
                    process_ms=(1000*np.percentile([b-a for a,b in rows],[50,95,99])).tolist() if rows else None,
                    to_tk_ms=(1000*np.percentile(latency,[50,95,99])).tolist() if latency else None,
                    max_gap=max((b[1]-a[1] for a,b in zip(rows,rows[1:])),default=0))
            self.stop()
            dest = ROOT/("audit_900.json" if duration==900 else "audit_short.json")
            dest.write_text(json.dumps(result,indent=2),encoding="utf8")
            print(json.dumps(result),flush=True)
            self.root.after(500,self.close)
            return
        self.root.after(250,self.watch)

    def report(self):
        raise RuntimeError("Unexpected road termination")


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds",type=int,default=900)
    duration = parser.parse_args().seconds
    counts = Counter()
    errors = []
    root = tk.Tk()
    def fail(t,e,tb):
        errors.append(t.__name__)
        print("Tk error",t,e,flush=True)
        root.destroy()
    root.report_callback_exception = fail
    with patch.object(core.cv2,"VideoCapture",capture), patch.object(core,"Lighting",MeasuredLight), patch.object(core,"Road",MeasuredRoad), \
            patch("dashboard.Bridge",side_effect=RuntimeError("Disabled during audit")):
        app = Audit(root,True)
        root.after(1500,root.iconify)
        root.mainloop()
    if errors:
        raise SystemExit(1)
