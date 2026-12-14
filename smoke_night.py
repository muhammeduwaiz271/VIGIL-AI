"""Interactive desktop smoke check with simulated GPS and a file. No camera."""
from audit_isolation import isolated
import time
from dashboard import Dashboard,tk,ttk,ROOT


def pump(sec):
    end = time.monotonic()+sec
    while time.monotonic()<end:
        root.update()
        time.sleep(.012)


def apply(dash):
    win = dash.settings_window
    next(w for w in win.winfo_children()
         if isinstance(w,tk.Button) and w["text"]=="Apply settings").invoke()


root = tk.Tk()
from contextlib import ExitStack
hooks = ExitStack()
try:
    hooks.enter_context(isolated())
    dash = Dashboard(root)
    dash.settings()
    widgets = dash.settings_window.winfo_children()
    combos = [w for w in widgets if isinstance(w,ttk.Combobox)]
    for w,value in zip(combos,["Off",str(ROOT/"night-road.mp4"),"auto","Highway"]):
        w.set(value)
    next(w for w in widgets if isinstance(w,tk.Scale)).set(56)
    next(w for w in widgets if isinstance(w,tk.Checkbutton)).invoke()
    extras = next(w for w in widgets if isinstance(w,tk.Frame))
    options = [w for w in extras.winfo_children() if isinstance(w,ttk.Combobox)]
    options[3].set("Enhanced low-light")
    [w for w in extras.winfo_children() if isinstance(w,tk.Checkbutton)][1].invoke()
    apply(dash)
    assert dash.mute and dash.path.center==.56 and dash.driver=="Off"
    dash.start()
    pump(5)
    assert "SIMULATED" in dash.gps["text"]
    assert dash.session.mode=="highway"
    assert "frame" in dash.session.latest["Road"]
    assert "software" in dash.session.latest["Road"]["lighting"]
    assert dash.session.latest["Road"]["frame"].shape[1]==880
    print("File preview",dash.session.latest["Road"]["info"],"simulation",dash.session.mode)
    dash.settings()
    combos = [w for w in dash.settings_window.winfo_children() if isinstance(w,ttk.Combobox)]
    combos[2].set("stationary")
    combos[3].set("Off")
    apply(dash)
    pump(.25)
    assert dash.session.mode=="stationary" and "GPS off" in dash.gps["text"]
    dash.stop()
    pump(.6)
    assert not any(t.is_alive() for t in dash.session.threads)
    print("Manual override and Stop passed")
finally:
    root.destroy()
    hooks.close()
