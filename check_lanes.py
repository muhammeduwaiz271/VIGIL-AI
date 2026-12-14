from desktop_core import Corridor,ROOT
from lanes import Lanes
from night import Lighting,LightConfig
import cv2

for file in ("highway.mp4","night-road.mp4","hazard-road.mp4"):
    c = cv2.VideoCapture(str(ROOT/file))
    tracker = Lanes()
    lighting = Lighting()
    total = active = candidates = 0
    while True:
        ok,f = c.read()
        if not ok:
            break
        frame = lighting.apply(f,LightConfig())
        tracker.update(frame,Corridor())
        total += 1
        active += tracker.active
        candidates += tracker.fit is not None
    print(file,total,active,candidates,flush=True)
    c.release()
