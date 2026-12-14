"""Repeatable, silent offline road test. Does not create a phone connection."""
import sys
import time
import threading
import subprocess
from collections import Counter
from desktop_core import Road,Corridor,ROOT,cv2,np
import psutil
from night import Lighting,LightConfig


def sample(done,ram,gpu):
    process = psutil.Process()
    while not done.is_set():
        ram.append(process.memory_info().rss/1048576)
        try:
            gpu.append(int(subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],
                        creationflags=subprocess.CREATE_NO_WINDOW,timeout=3).splitlines()[0]))
        except Exception:
            pass
        done.wait(1)


class Mute:
    def push(self,name):
        pass


if __name__=="__main__":
    ram,gpu = [],[]
    done = threading.Event()
    threading.Thread(target=sample,args=(done,ram,gpu),daemon=True).start()
    engine = Road()
    assert engine.damage and engine.detector
    corridor = Corridor()
    audio = Mute()
    start = time.perf_counter()
    for file in ["highway.mp4","night-road.mp4","hazard-road.mp4"]*(2 if "--repeat" in sys.argv else 1):
        cap = cv2.VideoCapture(str(ROOT/file))
        engine.reset_tracking()
        light = Lighting()
        times = []
        states,lanes = Counter(),Counter()
        begin = time.perf_counter()
        while True:
            ok,f = cap.read()
            if not ok:
                break
            t = time.perf_counter()
            frame = light.apply(f,LightConfig())
            if light.bad:
                engine.reset_tracking()
                states["UNKNOWN"]+=1
            else:
                result = engine.step(frame,cap.get(0)/1000,"city",corridor,audio)
                states[result["level"]]+=1
                lanes[result.get("lane","fixed")]+=1
            times.append((time.perf_counter()-t)*1000)
        cap.release()
        assert times and not engine.errors
        print("RAM",round(ram[-1]),file,len(times),round(len(times)/(time.perf_counter()-begin),2),
              np.percentile(times,[50,95]),states,lanes,flush=True)
    done.set()
    print("seconds",time.perf_counter()-start,"RSS",max(ram),"GPU",gpu[:1],max(gpu,default=None))
