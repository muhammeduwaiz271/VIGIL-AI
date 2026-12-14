"""Offline YOLOX-Tiny vehicle detection and short-term tracking."""
import argparse
import hashlib
import os
from collections import Counter
from pathlib import Path
import time
from collections import deque

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
def local_model(name):
    path = ROOT/name
    return path if path.is_file() else Path(os.environ["LOCALAPPDATA"])/"VigilAI"/"Models"/name


LABELS = {0: "pedestrian", 1: "bicycle", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
TITLE = "VIGIL AI | Vehicles | Q quit"


class Detector:
    def __init__(self, backend="auto", device=0):
        import onnxruntime as ort
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        opts.enable_mem_pattern = False
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        model = str(local_model("vehicles.onnx"))
        if hashlib.sha256(Path(model).read_bytes()).hexdigest()!="427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7":
            raise ValueError("Unexpected vehicles.onnx")
        self.backend = "CPU"
        if backend != "cpu":
            try:
                self.net = ort.InferenceSession(model, opts, providers=[
                    ("DmlExecutionProvider", {"device_id": device}), "CPUExecutionProvider"])
                if self.net.get_providers()[0] != "DmlExecutionProvider":
                    raise RuntimeError("DirectML unavailable")
                self.backend = f"DirectML {device}"
            except Exception as exc:
                if backend == "gpu":
                    raise
                print("Using CPU:", exc)
        if self.backend == "CPU":
            self.net = ort.InferenceSession(model, opts, providers=["CPUExecutionProvider"])
        self.input = self.net.get_inputs()[0].name
        print("Inference:", self.backend, flush=True)
        grids = []
        for stride in (8, 16, 32):
            n = 416 // stride
            grids.extend((x, y, stride) for y in range(n) for x in range(n))
        self.grid = np.asarray(grids, np.float32)

    def __call__(self, frame):
        h, w = frame.shape[:2]
        scale = 416 / max(h, w)
        resized = cv2.resize(frame, (max(1,int(w*scale)), max(1,int(h*scale))))
        canvas = np.full((416,416,3), 114, np.uint8)
        canvas[:resized.shape[0], :resized.shape[1]] = resized
        blob = cv2.dnn.blobFromImage(canvas)
        pred = self.net.run(None, {self.input: blob})[0][0]
        return self.decode(pred, scale, w, h)

    def decode(self, pred, scale, w, h):
        # Objectness bounds class confidence. Avoid scanning 80 classes for empty anchors.
        candidates = np.flatnonzero(pred[:,4]>=.35)
        if not len(candidates):
            return []
        prob = pred[candidates,5:]
        cls = prob.argmax(axis=1)
        scores = pred[candidates,4] * prob.max(axis=1)
        boxes, conf, labels = [], [], []
        for j in np.flatnonzero(scores >= .35):
            i = candidates[j]
            if cls[j] not in LABELS or not np.isfinite(pred[i,:4]).all():
                continue
            gx, gy, stride = self.grid[i]
            center = (pred[i,:2] + [gx,gy]) * stride / scale
            half = np.exp(pred[i,2:4]) * stride / (2*scale)
            x, y = np.clip(center-half, 0, [w,h]).astype(int)
            r, b = np.clip(center+half, 0, [w,h]).astype(int)
            if r > x and b > y:
                boxes.append([int(x), int(y), int(r-x), int(b-y)])
                conf.append(float(scores[j]))
                labels.append(LABELS[cls[j]])
        keep = cv2.dnn.NMSBoxesBatched(boxes, conf, [list(LABELS.values()).index(s) for s in labels], .35, .45) if boxes else []
        return [(boxes[i], labels[i], conf[i]) for i in np.ravel(keep)]


def overlap(a,b):
    x,y,w,h = a
    u,v,s,t = b
    area = max(0,min(x+w,u+s)-max(x,u))*max(0,min(y+h,v+t)-max(y,v))
    return area / (w*h + s*t - area)


class Tracker:
    def __init__(self):
        self.live = {}
        self.serial = 0

    def update(self, detections):
        matches = {}
        used = set()
        pairs = [(overlap(box, old) - min(.1,age*.02), i, k)
                 for i,(box,label,_) in enumerate(detections)
                 for k,(old,kind,age) in self.live.items() if label == kind]
        for score,i,k in sorted(pairs, reverse=True):
            if score >= .25 and k not in used and i not in matches:
                matches[i] = k
                used.add(k)
        self.live = {k:(box,label,age+1) for k,(box,label,age) in self.live.items()
                     if age < 5}
        visible = []
        for i,(box,label,score) in enumerate(detections):
            if i not in matches:
                self.serial += 1
                matches[i] = self.serial
            k = matches[i]
            self.live[k] = box,label,0
            visible.append((k,box,label,score))
        return visible


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", nargs="?", default=str(ROOT/"highway.mp4"))
    parser.add_argument("--frames", type=int, default=0)
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--backend", choices=["auto","gpu","cpu"], default="auto")
    parser.add_argument("--device", type=int, default=0)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--realtime", action="store_true", help="pace video to source FPS")
    args = parser.parse_args()
    detector, tracker = Detector(args.backend, args.device), Tracker()
    if args.source.isdecimal():
        cap = cv2.VideoCapture(int(args.source), cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap.release()
            cap = cv2.VideoCapture(int(args.source))
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    else:
        if not Path(args.source).is_file():
            parser.error("Local video file not found")
        cap = cv2.VideoCapture(args.source)
        if args.start:
            cap.set(cv2.CAP_PROP_POS_FRAMES, args.start)
    rate = cap.get(cv2.CAP_PROP_FPS) if args.realtime and not args.source.isdecimal() else 0
    stamps = deque(maxlen=31)
    counts, hits = Counter(), Counter()
    n = seen = 0
    start = time.perf_counter()
    stamps.append(start)
    try:
        while not args.frames or n < args.frames:
            ok, frame = cap.read()
            if not ok:
                if not n or args.source.isdecimal():
                    raise SystemExit("No frames received. Check the camera or video path.")
                break
            tracks = tracker.update(detector(frame))
            n += 1
            seen += bool(tracks)
            for k,(x,y,w,h),label,score in tracks:
                hits[k] += 1
                counts[label] += 1
                cv2.rectangle(frame,(x,y),(x+w,y+h),(0,230,150),2)
                cv2.putText(frame,f"#{k} {label} {score:.0%}",(x,max(18,y-6)),
                            0,.55,(0,240,180),2)
            stamps.append(time.perf_counter())
            fps = (len(stamps)-1) / max(stamps[-1]-stamps[0], 1e-6)
            if not args.headless:
                cv2.rectangle(frame,(0,0),(490,36),(22,22,22),-1)
                cv2.putText(frame,f"Objects {len(tracks)} | {fps:.1f} FPS | {detector.backend}",(10,25),
                            0,.65,(255,255,255),2)
                cv2.imshow(TITLE,frame)
                delay = max(1, round(1000*(start+n/rate-time.perf_counter()))) if rate > 0 else 1
                if cv2.waitKey(delay) & 255 in (27,113) or cv2.getWindowProperty(
                        TITLE,cv2.WND_PROP_VISIBLE) < 1:
                    break
    finally:
        cap.release()
        cv2.destroyAllWindows()
    print(f"{n} frames, {seen} with objects, {n/(time.perf_counter()-start):.1f} fps")
    print("Box counts:", dict(counts), "IDs:",tracker.serial,
          "Most frames for one ID:",max(hits.values(),default=0))


if __name__ == "__main__":
    main()
