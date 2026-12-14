"""Isolated live Tk timer check. Fake vault, no phone or communications."""
from unittest.mock import patch
import tkinter as tk
import time
from dashboard import Dashboard
from desktop_core import emergency_audio

def pump(seconds):
    end = time.monotonic()+seconds
    while time.monotonic()<end:
        root.update()
        time.sleep(.015)

root = tk.Tk()
root.withdraw()
errors = []
root.report_callback_exception = lambda *args:errors.append(args)
try:
    with patch("sos_ui.Vault") as vault, patch("sos_ui.siren") as alarm:
        vault.return_value.data = dict(contacts=[],shortcut="F8",india=False,events=[])
        app = Dashboard(root)
        pump(.25)
        panel = app.emergency
        assert app.bridge is None and panel.demo()
        panel.button.invoke()
        pump(.2)
        assert panel.window.winfo_exists()
        panel.dispatch("sms")
        assert "SIMULATION" in panel.response.status
        panel.cancel()
        panel.begin(True)
        pump(.4)
        panel.cancel()
        assert "Cancelled" in panel.response.status
        panel.begin(True)
        panel.popup.withdraw()
        start = panel.response.deadline-15
        pump(1.0)
        assert panel.response.deadline and emergency_audio.is_set()
        while panel.response.deadline and time.monotonic()-start<20:
            pump(.03)
        elapsed = time.monotonic()-start
        print("Elapsed",elapsed,"status",panel.response.status,"callbacks",errors,flush=True)
        assert 15<=elapsed<16 and "SIMULATION" in panel.response.status
        assert alarm.called and not errors and app.bridge is None
        print("Simulated manual, cancel, countdown",round(elapsed,2),"s. Alarm calls",alarm.call_count)
finally:
    root.destroy()

