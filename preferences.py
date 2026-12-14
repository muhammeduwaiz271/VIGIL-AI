"""UI defaults live in the existing encrypted, per-user vault."""
import tkinter as tk
from tkinter import messagebox
from dataclasses import asdict
from desktop_core import Corridor
from night import LightConfig


def save(app):
    panel=app.emergency
    if not panel.vault:return False
    data=panel.config
    old=data.get("display")
    data["display"]=dict(driver=app.driver,road=app.road if app.road.isdecimal() else "1",
                         policy=app.mode,volume=app.volume,voice=app.voice,
                         lights={k:asdict(v) for k,v in app.lighting.items()},
                         devices=app.devices,path=asdict(app.path),lanes=app.use_lanes)
    try:
        panel.vault.save()
        return True
    except OSError:
        data["display"]=old
        panel.failure="Preferences unavailable"
        return False


def restore(app):
    p=app.emergency.config.get("display")
    if not isinstance(p,dict):return False
    try:
        d,r=p["driver"],p["road"]
        if not r.isdecimal() or len(r)>3 or not (d=="Off" or d.isdecimal() and len(d)<=3):return False
        if d.isdecimal() and int(d)==int(r):
            r="0" if int(d) else "1"
        if p["policy"] not in ("city","stationary","auto","highway") or p["volume"] not in (40,65,80,100):return False
        devices={}
        for k,(api,w,h,fps) in p["devices"].items():
            if api not in ("Auto","DSHOW","MSMF") or (w,h) not in ((0,0),(640,480),(1280,720),(1920,1080)) or fps not in (0,15,24,25,30,60):
                return False
            devices[k]=(api,w,h,fps)
        path=Corridor(**p["path"])
        if not (.3<=path.center<=.7 and .32<=path.horizon<=.68 and .02<=path.far<=.15 and .16<=path.near<=.48):return False
        app.lighting={k:LightConfig(**p["lights"][k]) for k in ("Driver","Road")}
        app.driver,app.road,app.mode=d,r,p["policy"]
        app.devices,app.path=devices,path
        app.volume,app.voice,app.use_lanes=p["volume"],bool(p["voice"]),bool(p["lanes"])
        return True
    except (KeyError,ValueError,AttributeError,TypeError):
        return False


def defaults(app,win):
    if app.session and not app.session.stop.is_set():
        return messagebox.showinfo("Defaults","Stop monitoring first.",parent=win)
    if not messagebox.askyesno("Restore defaults","Reset monitoring preferences? Contacts and history will stay.",parent=win):return
    app.driver,app.road,app.mode,app.sim="0","1","city","Off"
    app.volume,app.voice,app.mute,app.use_lanes=80,False,False,True
    app.lighting={k:LightConfig() for k in ("Driver","Road")}
    app.path,app.devices,app.calibrated,app.calibration=Corridor(),{},None,None
    save(app)
    win.destroy()
    app.settings()


def welcome(app):
    if restore(app):
        if app.voice:
            import threading
            from signals_audio import prepare_voice
            threading.Thread(target=prepare_voice,daemon=True).start()
        return
    from theater import bar,label,button,open_center
    box=tk.Toplevel(app.root,bg="#080808")
    box.title("Welcome to VIGIL AI")
    box.transient(app.root)
    box.grab_set()
    label(box,"VIGIL AI    /    Welcome",18)
    label(box,"See beyond. React sooner.",12,"#ffb547")
    label(box,"Choose a guided tour or open Settings → Camera & sound to preview inputs.\nThe tour uses your webcam for one chapter unless Driver is Off.\nThe road is recorded or simulated. No messages or calls are sent.\nStationary research prototype. Never rely on alerts while driving.")
    def go(fn):
        save(app)
        box.destroy()
        fn()
    b=bar(box)
    button(b,"Start Guided Demo",lambda:go(lambda:open_center(app,True)),True)
    button(b,"Camera settings",lambda:go(app.settings))
    button(b,"Dashboard",lambda:go(lambda:None))
