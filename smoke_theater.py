"""Offline real Tk playback controls. No camera and no real vault."""
import time
import tkinter as tk
from unittest.mock import patch
from dashboard import Dashboard
from theater import open_center
from audit_isolation import isolated
from smoke_vigil import find
from preferences import welcome

def check():
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    def pump(seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            root.update()
            time.sleep(.01)
        assert not errors,errors
    with isolated(),patch("socket.socket",side_effect=AssertionError("Offline")):
        app=Dashboard(root)
        welcome(app)
        pump(.2)
        welcome_box=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
        find(welcome_box,"Dashboard").invoke()
        app.driver="Off"
        open_center(app)
        p=app.theater
        p.audio.silent=True
        pump(.25)
        find(p.win,"Start Demo").invoke()
        pump(.55)
        assert p.key=="approach" and p.frames
        find(p.win,"Pause").invoke()
        old=p.t
        pump(.2)
        assert old==p.t
        find(p.win,"Play").invoke()
        p.seek(3)
        pump(.35)
        assert 3<p.t<4
        find(p.win,"Compare").invoke()
        assert p.compare
        find(p.win,"Restart").invoke()
        assert p.t==0
        for _ in range(8):
            find(p.win,"Next").invoke()
            pump(.08)
            find(p.win,"Previous").invoke()
            assert p.key=="approach"
        find(p.win,"Fullscreen").invoke()
        pump(.2)
        assert p.win.attributes("-fullscreen")
        find(p.win,"Fullscreen").invoke()
        find(p.win,"Reset demo").invoke()
        p.start("impact")
        p.seek(8.1)
        pump(.6)
        assert app.emergency.response.deadline
        app.emergency.cancel()
        pump(.2)
        assert any("Cancelled" in item for item in p.logs)
        assert not app.bridge
        find(p.win,"Library").invoke()
        pump(.2)
        find(p.win,"Dashboard").invoke()
        pump(.2)
        app.close()
        print("Welcome, gallery, play, pause, seek, compare, restart, switch, fullscreen, reset, impact and cancel passed")
if __name__=="__main__":check()
