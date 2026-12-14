"""Camera-only subprocess with a single latest frame mailbox."""
import sys
import time
import subprocess
import threading
from pathlib import Path
import struct
import numpy as np
import cv2

HEADER = struct.Struct("<IId")
DEFAULT = ("Auto",0,0,0)


def stream():
    index,api,w,h,fps = sys.argv[1:]
    cap = cv2.VideoCapture(int(index),getattr(cv2,"CAP_"+api))
    try:
        if not cap.isOpened():
            return 2
        for prop,value in ((3,w),(4,h),(5,fps)):
            if int(value):
                cap.set(prop,int(value))
        while True:
            ok,f = cap.read()
            stamp = time.monotonic()
            if not ok or f is None:
                return 3
            if f.dtype==np.uint16:
                f=cv2.convertScaleAbs(f,alpha=255/65535)
            if f.ndim==2 or f.shape[2]==1:
                f=cv2.cvtColor(f,cv2.COLOR_GRAY2BGR)
            if f.shape[2]==4:
                f=cv2.cvtColor(f,cv2.COLOR_BGRA2BGR)
            rows,cols,channels=f.shape
            if channels!=3 or f.dtype!=np.uint8 or rows*cols>4096*2160:
                return 4
            sys.stdout.buffer.write(HEADER.pack(rows,cols,stamp))
            sys.stdout.buffer.write(f.tobytes())
            sys.stdout.buffer.flush()
    finally:
        cap.release()


class Camera:
    def __init__(self,index,settings,attempt,stop):
        api,w,h,fps=settings
        self.api = ("DSHOW","MSMF")[attempt%2] if api=="Auto" else api
        self.stop = stop
        self.ready = threading.Event()
        self.item = None
        self.first = True
        self.error = ""
        exe = Path(sys.executable).with_name("python.exe")
        self.proc = subprocess.Popen([str(exe),"-I","-B",str(Path(__file__).resolve()),str(index),
                                     self.api,str(w),str(h),str(fps)],stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        threading.Thread(target=self.pump,daemon=True).start()

    def pump(self):
        pipe = self.proc.stdout
        try:
            while header:=pipe.read(HEADER.size):
                h,w,t = HEADER.unpack(header)
                data = pipe.read(h*w*3)
                if len(data)!=h*w*3:
                    break
                self.item = t,np.frombuffer(data,np.uint8).reshape(h,w,3).copy()
                self.ready.set()
        except (OSError,ValueError,struct.error):
            pass
        finally:
            pipe.close()
            code = self.proc.wait()
            self.error = {2:"open failed",3:"read failed",4:"unsupported pixel format"}.get(code,f"worker exit {code}")
            self.ready.set()

    def read(self):
        deadline = time.monotonic()+(8 if self.first else 2)
        while not self.stop.is_set() and time.monotonic()<deadline:
            if not self.ready.wait(.05):
                continue
            self.ready.clear()
            if self.error:
                return False,None
            t,frame = self.item
            if time.monotonic()-t<.4:
                self.first = False
                return True,frame
        self.error = "startup timeout" if self.first else "no fresh frames"
        return False,None

    def release(self):
        if self.proc.poll() is None:
            self.proc.terminate()
        self.proc.wait(timeout=2)


if __name__=="__main__":
    raise SystemExit(stream())

