"""Live in-memory exposure stress test. Only aggregate status is printed."""
import cv2
from collections import Counter
from nightguard import mp,measure
from night import Lighting,LightConfig,CheckedMesh
from contextlib import ExitStack

if __name__=="__main__":
    cap = cv2.VideoCapture(0,cv2.CAP_DSHOW)
    try:
        with ExitStack() as stack:
            tests = [(1,"Normal"),(.30,"Normal"),(.30,"Automatic"),(.30,"Enhanced low-light")]
            meshes = [CheckedMesh(stack.enter_context(mp.solutions.face_mesh.FaceMesh(
                max_num_faces=1))) for _ in tests]
            lights = [Lighting(driver=True) for _ in tests]
            counts = [Counter() for _ in tests]
            for i in range(120):
                ok,frame = cap.read()
                if not ok:
                    raise SystemExit("No camera")
                if i<30:
                    continue
                dim = cv2.convertScaleAbs(frame,alpha=.30)
                for j,(scale,mode) in enumerate(tests):
                    f = lights[j].apply(frame if scale==1 else dim,LightConfig(mode))
                    meshes[j].issue = ""
                    issue,signals = ("Insufficient signal",{}) if lights[j].bad else measure(f,meshes[j])
                    counts[j][meshes[j].issue or issue or "Usable"] += 1
            for i,t in enumerate(tests):
                print(t,counts[i],"mean",round(lights[i].mean,1))
    finally:
        cap.release()

