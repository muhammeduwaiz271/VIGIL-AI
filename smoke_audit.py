"""UI audit using only temporary records and injected signals. No transport."""
import tkinter as tk
import time
from unittest.mock import Mock,patch
from types import SimpleNamespace
from audit_isolation import isolated
from dashboard import Dashboard
from sos import Vault,Link


def run():
    root = tk.Tk()
    errors = []
    root.report_callback_exception = lambda *args:errors.append(args)
    try:
        with isolated(),patch("sos_ui.messagebox.askyesno",return_value=True):
            app = Dashboard(root)
            panel = app.emergency
            app.driver = app.active_driver = "0"
            app.active_road = "1"
            app.session = s = Mock()
            s.started_at = time.monotonic()
            s.stop.is_set.return_value = False
            s.latest = {"Driver":dict(alert="Eyes closed",info="Injected"),
                        "Road":dict(alert="pothole",info="Injected",level="HIGH")}
            app.tick()
            app.tick()
            data = Vault(panel.vault.path).data
            assert len(data["events"])==3 and all(t.endswith("+00:00") for t,_ in data["events"])
            panel.history()
            win = next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
            box = next(w for w in win.winfo_children() if isinstance(w,tk.Listbox))
            assert box.size()==3
            next(w for w in win.winfo_children() if isinstance(w,tk.Button)).invoke()
            assert not box.size() and not Vault(panel.vault.path).data["events"]
            win.destroy()
            s.latest = {}
            s.started_at -= 15
            app.tick()
            assert "monitoring limited" in app.alert["text"]
            print("Encrypted event persistence, deduplication, history display, deletion and initial stall passed")

            now = time.time()
            app.mode = "auto"
            link = Link()
            app.bridge = SimpleNamespace(sos=link,fix=None)
            app.roads = [("highway",[(76,9.99),(76,10.01)])]
            for name,seconds in [("highway",3),("city",3),("stationary",8)]:
                app.selector.__init__()
                app.roads = [(name,[(76,9.99),(76,10.01)])]
                for i in range(seconds+1):
                    app.bridge.fix = dict(lat=10,lon=76,accuracy=5,speed=0 if name=="stationary" else 17,
                                          time=now+i,heading=0)
                    with patch("dashboard.time.time",return_value=now+i):
                        decision = app.location()
                assert decision==(name,"auto"),decision
            app.bridge.fix["time"] = now-60
            assert app.location()==("city","fallback")
            assert "unavailable" in app.gps["text"]
            print("Three time-stepped GPS modes and stale-fix fallback passed")

            # Never enable the companion. Actual command queue is blocked even on test failure.
            app.bridge.fix = None
            link.queue = Mock(side_effect=AssertionError("Live request forbidden"))
            panel.auto = True
            now = time.time()
            link.exchange(dict(time=now,nonce="test-samples-only",samples=[
                [now-.15,0,0,44,4,0,0],[now-.1,0,0,48,5,0,0],[now-.05,0,0,52,6,0,0]]),now)
            panel.tick()
            assert panel.response.simulated and panel.response.deadline is not None
            panel.cancel()
            assert "Cancelled" in panel.response.status
            panel.dispatch("sms")
            link.queue.assert_not_called()
            assert "SIMULATION" in panel.response.status
            assert not errors,errors
            print("Simulated motion through dashboard, cancellation and immediate manual demo passed")
    finally:
        root.destroy()


if __name__=="__main__":
    run()
