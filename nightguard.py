import math
import time
import threading
import winsound

import cv2
import mediapipe as mp
import numpy as np


def eye(p, ids):
    a, b, c, d, e, f = p[ids]
    norm = np.linalg.norm
    return (norm(b-f) + norm(c-e)) / max(2 * norm(a-d), 1)


def measure(frame, mesh):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    if gray.mean() < 32 or gray.mean() > 230 or gray.std() < 10:
        return "Poor visibility", {}
    faces = mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).multi_face_landmarks
    if not faces:
        return "Face missing", {}
    h, w = gray.shape
    p = np.array([(v.x*w, v.y*h) for v in faces[0].landmark])
    if len(p)<468 or not np.isfinite(p).all():
        return "Unreliable landmarks", {}
    left, right = p[33], p[263]
    width = np.linalg.norm(right-left)
    if width < 65:
        return "Face too small", {}
    eyes = (eye(p, [33,160,158,133,153,144]) +
            eye(p, [362,385,387,263,373,380])) / 2
    mouth = np.linalg.norm(p[13]-p[14]) / max(np.linalg.norm(p[61]-p[291]), 1)
    turn = abs(np.dot(p[1] - (left+right)/2, right-left)) / width**2
    if hasattr(mesh,"issue"):
        mesh.ratio = eyes
    threshold = getattr(mesh,"threshold",.20)
    return "", {"Eyes closed": eyes < (threshold if isinstance(threshold,float) else .20), "Possible yawn": mouth > .55,
                "Possible distraction": turn > .20}


class Monitor:
    def __init__(self):
        self.starts = {}
        self.last = -math.inf
        self.next_sound = -math.inf
        self.prior_alerts = set()

    def update(self, now, issue, signals):
        if not math.isfinite(now):
            self.__init__()
            return [],False
        if not 0 < now - self.last <= .5:
            self.starts.clear()
        self.last = now
        active = [issue] if issue else [k for k, v in signals.items() if v]
        self.starts = {k: self.starts.get(k, now) for k in active}
        limits = {"Eyes closed": 1.3, "Possible yawn": 1.8,
                  "Possible distraction": 2.0}
        alerts = [k for k in active if now-self.starts[k] >= limits.get(k, 1.5)]
        sound = bool(alerts) and (now >= self.next_sound or "Eyes closed" in set(alerts)-self.prior_alerts)
        self.prior_alerts = set(alerts)
        if sound:
            self.next_sound = now + 3
        return alerts, sound


def beep():
    try:
        winsound.Beep(950, 240)
        winsound.Beep(1250, 300)
    except RuntimeError:
        winsound.MessageBeep()


def main():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        cap.release()
        cap = cv2.VideoCapture(0)
    try:
        if not cap.isOpened():
            raise SystemExit("Cannot open camera 0. Check permissions and close other camera apps.")
        monitor = Monitor()
        failed = None
        with mp.solutions.face_mesh.FaceMesh(max_num_faces=1) as mesh:
            while True:
                ok, frame = cap.read()
                if ok and frame is not None:
                    failed = None
                    issue, signals = measure(frame, mesh)
                else:
                    failed = failed or time.monotonic()
                    if time.monotonic() - failed > 6:
                        raise SystemExit("Camera stopped sending frames. Reconnect and relaunch.")
                    frame = np.zeros((480,640,3), np.uint8)
                    issue, signals = "Camera unavailable", {}
                    time.sleep(.04)
                alerts, sound = monitor.update(time.monotonic(), issue, signals)
                if sound:
                    threading.Thread(target=beep, daemon=True).start()
                frame = cv2.flip(frame, 1)
                for i, name in enumerate(list(monitor.starts) or ["Monitoring"]):
                    color = (50,60,255) if name in alerts else (
                        (0,200,255) if monitor.starts else (110,240,130))
                    y = 32 + i*35
                    cv2.rectangle(frame, (0,y-30), (310,y+5), (20,20,20), -1)
                    cv2.putText(frame, name, (10,y-6), 0, .7, color, 2)
                cv2.imshow("VIGIL AI | Q quit | B test sound", frame)
                key = cv2.waitKey(1) & 255
                if key in (27, ord("q")) or cv2.getWindowProperty(
                        "VIGIL AI | Q quit | B test sound", cv2.WND_PROP_VISIBLE) < 1:
                    break
                if key == ord("b"):
                    threading.Thread(target=beep, daemon=True).start()
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
