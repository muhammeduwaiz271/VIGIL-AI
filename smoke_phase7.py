"""Use synthetic controls only. Never creates a network listener or phone command."""
import tkinter as tk
from unittest.mock import Mock,patch
from dashboard import Dashboard
from guide import configure
from sos import Link
from types import SimpleNamespace


def widgets(node):
    for w in node.winfo_children():
        yield w
        yield from widgets(w)


root = tk.Tk()
errors = []
root.report_callback_exception = lambda *args:errors.append(args)
try:
    with patch("sos_ui.Vault") as vault, patch("sos_ui.siren"):
        vault.return_value.data = dict(contacts=[],shortcut="F8",india=False,events=[])
        app = Dashboard(root)
        app.road = "7"
        configure(app)
        win = next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
        controls = list(widgets(win))
        next(w for w in controls if isinstance(w,tk.Checkbutton) and "measured" in w["text"]).invoke()
        for w,value in zip([w for w in controls if isinstance(w,tk.Entry)],
                           [1280,720,800,800,640,360,1.5,0,480,10]):
            w.insert(0,str(value))
        next(w for w in controls if isinstance(w,tk.Button) and "Apply" in w["text"]).invoke()
        assert app.calibration[0]=="7" and app.calibration[2].mount==1.5
        app.session = Mock()
        app.session.stop.is_set.return_value = False
        app.active_driver = "Off"
        app.active_road = "recording.mp4"
        app.session.latest = {"Road":dict(level="HIGH",alert="pothole",info="Test")}
        link = Link()
        app.bridge = SimpleNamespace(sos=link,fix=None)
        app.emergency.armed_link = link
        app.emergency.live = True
        app.tick()
        assert app.session.camera is None
        assert app.emergency.demo()
        for kind in ("dial","direct","sms"):
            app.emergency.dispatch(kind)
            assert "SIMULATION" in app.emergency.response.status and link.job is None
        logs = [c.args[0] for c in vault.return_value.log.call_args_list]
        assert any("pothole" in s for s in logs) and any("Collision" in s for s in logs)
        app.active_road = "7"
        app.tick()
        assert app.session.camera.mount==1.5
        assert not errors
        print("Calibration, source isolation, event logging and all simulated SOS interlocks passed")
finally:
    root.destroy()

