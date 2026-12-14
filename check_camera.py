from collections import Counter
from nightguard import cv2, mp, measure, beep, time

beep()
print("Tone call completed")
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
if not cap.isOpened():
    cap.release()
    cap = cv2.VideoCapture(0)
try:
    counts = Counter()
    with mp.solutions.face_mesh.FaceMesh(max_num_faces=1) as mesh:
        start = time.monotonic()
        for _ in range(90):
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("Camera read failed")
            issue, signals = measure(frame, mesh)
            counts[issue or 'Face tracked'] += 1
            counts.update(k for k,v in signals.items() if v)
        print(frame.shape, counts, round(90/(time.monotonic()-start),1), 'fps')
finally:
    cap.release()
