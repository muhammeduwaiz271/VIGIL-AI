"""Opt-in live-road evidence. A bounded RAM ring and one DPAPI-protected clip."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import io
from pathlib import Path
import time
import struct
from PIL import Image,ImageTk
import tkinter as tk
import cv2
from sos import protect,stamp


def encode(frames):
    output = io.BytesIO()
    for frame in frames:
        h,w = frame.shape[:2]
        if w>512:
            frame = cv2.resize(frame,(512,max(1,round(h*512/w))))
        ok,jpg = cv2.imencode(".jpg",frame,[cv2.IMWRITE_JPEG_QUALITY,76])
        if not ok:
            raise ValueError("Frame encoding failed")
        output.write(struct.pack("<I",jpg.size))
        output.write(jpg.tobytes())
    return protect(output.getvalue())


def decode(raw):
    if len(raw)>12_000_000:
        raise ValueError("Clip size")
    stream = io.BytesIO(protect(raw,True))
    images = []
    while header:=stream.read(4):
        if len(images)>=16 or len(header)!=4:
            raise ValueError("Clip header")
        size, = struct.unpack("<I",header)
        if size>1_000_000:
            raise ValueError("Image size")
        img = Image.open(io.BytesIO(stream.read(size)),formats=["JPEG"])
        if img.width*img.height>1_000_000:
            raise ValueError("Image dimensions")
        images.append(img.copy())
    if not images:
        raise ValueError("No images")
    return images


class Incidents:
    def __init__(self,vault):
        self.path = vault.path.with_name("road-incident.dat") if vault else None
        self.ring = deque(maxlen=16)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.enabled = False
        self.state = "Off"
        self.last = self.saved = -float("inf")

    def flush(self,wait=False):
        if self.job and (wait or self.job.done()):
            job,self.job = self.job,None
            tmp = self.path.with_suffix(".tmp")
            try:
                tmp.write_bytes(job.result())
                tmp.replace(self.path)
                self.state = "Saved"
            except Exception:
                self.state = "Write failed"
                tmp.unlink(missing_ok=True)

    def update(self,frame,now,event):
        self.flush()
        if not self.enabled or not self.path or frame is None:
            self.ring.clear()
            return
        if now-self.last>=.24:
            self.ring.append(frame)
            self.last = now
        if event and self.ring and now-self.saved>=10 and self.job is None:
            self.job = self.pool.submit(encode,tuple(self.ring))
            self.saved = now
            self.state = "Saving"

    def clear(self):
        self.ring.clear()
        if self.job:
            self.job.cancel()
            self.job = None
        if self.path:
            self.path.unlink(missing_ok=True)
            self.path.with_suffix(".tmp").unlink(missing_ok=True)
        self.state = "Off"
        self.enabled = False

    def close(self):
        self.ring.clear()
        self.flush(True)
        self.pool.shutdown(wait=True)

    def review(self,root):
        from tkinter import messagebox
        try:
            if not self.path or not self.path.exists():
                return messagebox.showinfo("VIGIL AI","No saved road incident.",parent=root)
            images = decode(self.path.read_bytes())
        except (OSError,ValueError):
            return messagebox.showerror("VIGIL AI","Cannot open protected road incident.",parent=root)
        win = tk.Toplevel(root,bg="#181818")
        win.title("Road incident    /    "+stamp(self.path.stat().st_mtime))
        view = tk.Label(win,bg="#181818")
        view.pack(padx=10,pady=10)
        def show(i):
            view.photo = ImageTk.PhotoImage(images[i])
            view.configure(image=view.photo)
            win.after(250,show,(i+1)%len(images))
        show(0)
