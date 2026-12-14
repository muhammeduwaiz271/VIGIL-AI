"""Offline smoke checks in the deployed interpreter. Temporary DPAPI vault."""
from pathlib import Path
import sys
import time
from unittest.mock import patch
from desktop_core import ROOT
import cv2
import numpy as np
import psutil
import onnxruntime
from nightguard import mp
from vehicles import Detector
from hazards import Damage
from signals_audio import VOICE
from compare_modes import evaluate,synthetic


def run(root,app,start):
    print("Dashboard ready after splash",round(time.perf_counter()-start,3))
    base = ROOT.parent
    for module in (mp,cv2,np,psutil,onnxruntime):
        assert Path(module.__file__).resolve().is_relative_to(base),module.__name__
    assert Path(sys.executable).is_relative_to(base) and sys.flags.isolated
    assert not any(not Path(p).resolve().is_relative_to(base) for p in sys.path if p)
    print("Isolated imports OK",sys.version.split()[0])
    errors = []
    root.report_callback_exception = lambda *args:errors.append(args)
    with patch("socket.socket",side_effect=AssertionError("Network unavailable")),patch("sos_ui.siren"):
        with mp.solutions.face_mesh.FaceMesh(max_num_faces=1) as mesh:
            assert not mesh.process(np.zeros((240,320,3),np.uint8)).multi_face_landmarks
        print("FaceMesh blank signal check OK")
        assert all(events for _,events in evaluate(synthetic("car")).values())
        app.driver = "Off"
        app.sim = "City"
        app.bench = False
        def until(test,seconds=32):
            end = time.monotonic()+seconds
            while time.monotonic()<end:
                root.update()
                if test():
                    return
                time.sleep(.01)
            raise TimeoutError("Expected dashboard state did not arrive")
        for clip in ("kranj.webm","nightbend.webm"):
            app.demo_clip = clip
            with patch("dashboard.Session",side_effect=muted):
                app.start(True)
            s = app.session
            until(lambda:len(s.stats["Road"])>=35)
            d = s.latest["Road"]
            assert "objects" in d and "failed" not in d["info"] and "offline" not in d["info"],d["info"]
            print("Demo",clip,d["info"],d["lighting"],"frames",len(s.stats["Road"]))
            assert "SIMULATED" in app.gps["text"] and app.emergency.demo()
            app.emergency.begin(True)
            app.emergency.cancel()
            app.emergency.dispatch("sms")
            assert "SIMULATION" in app.emergency.response.status and app.bridge is None
            app.stop()
            until(lambda:all(not t.is_alive() for t in s.threads))
        frame = np.zeros((480,640,3),np.uint8)
        for model in (Detector("cpu"),Damage(cpu=True)):
            assert isinstance(model(frame),list)
        print("CPU inference OK")
        assert not errors and app.emergency.vault.data["events"],errors
        from theater import open_center
        open_center(app,True)
        p=app.theater
        p.audio.silent=True
        until(lambda:p.key=="intro" and p.ready)
        for k in ("city","compare","photos","approach"):
            p.select(k)
            until(lambda:p.frames is not None or p.failed)
            assert not p.failed and p.frames
            p.pause()
            assert p.paused
            p.seek(3)
            until(lambda:p.frames is not None or p.failed)
            assert not p.failed
        p.select("impact")
        p.seek(8.1)
        until(lambda:app.emergency.response.deadline is not None)
        app.emergency.cancel()
        until(lambda:p.completed)
        assert not app.bridge
        p.close()
        print("Packaged guided controls and simulated cancellation OK")
        app.close()
        print("PASS")


def muted(*args):
    from desktop_core import Session
    args = list(args)
    args[6] = True
    return Session(*args)
