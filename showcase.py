"""Isolated demonstration views. Never inject data into live monitors or SOS."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk

import cv2
from PIL import Image,ImageTk
from compare_modes import synthetic
from risk import Risk,Alarm
from hazards import Damage
from night import Lighting,LightConfig
from desktop_core import annotate,ROOT


def scenario(app,parent):
    if not app.demo:
        return
    win = tk.Toplevel(parent,bg="#181818")
    win.title("VIGIL AI   /   Synthetic expansion")
    tk.Label(win,text="SIMULATION    /    Generated car track    /    No camera input",
             bg="#181818",fg="#ffb547",font=("Segoe UI",11)).pack(pady=12)
    canvas = tk.Canvas(win,width=480,height=190,bg="#101010",highlightthickness=0)
    canvas.pack(padx=16)
    state = tk.Label(win,bg="#181818",fg="white",font=("Segoe UI",14,"bold"))
    state.pack(pady=12)
    risk = Risk(app.session.mode)
    alarm = Alarm()
    stream = synthetic("car")
    session = app.session
    def advance():
        if not app.demo or session is not app.session or session.stop.is_set():
            win.destroy()
            return
        row = next(stream,None)
        if row is None:
            state.configure(text="Simulation ended")
            return
        t,tracks,w,h,stable = row
        level,ttc = next(iter(risk.update(t,tracks,w,h,stable).values()))
        _,(_,_,width,height),_,_ = tracks[0]
        canvas.delete("all")
        color = {"HIGH":"#E53935","MODERATE":"#ffb547"}.get(level,"#b3b3b3")
        canvas.create_rectangle(240-width*.42,95-height*.29,240+width*.42,95+height*.29,outline=color,width=3)
        state.configure(text=level+("   /   ~%.1f s"%ttc if ttc else "   /   TTC unknown"))
        if alarm.due(level,t,risk.mode):
            session.audio.push("HIGH" if level=="HIGH" else "rapid")
            app.emergency.record("SIMULATION / Synthetic approach "+level)
        win.after(40,advance)
    advance()


def surface(parent):
    """Use the first three attributed stills, unselected by score. One CPU session."""
    win = tk.Toplevel(parent,bg="#181818")
    win.title("VIGIL AI   /   Surface examples")
    note = tk.Label(win,text="Processing three licensed images on CPU...",bg="#181818",fg="white")
    note.pack(padx=15,pady=12)
    view = tk.Label(win,bg="#181818")
    view.pack()
    folder = ROOT/"night-potholes"/"images"
    def evaluate():
        model = Damage(cpu=True)
        model.threshold = .2
        frames = []
        for path in sorted(folder.iterdir())[:3]:
            f = cv2.imread(str(path))
            if f is None:
                raise ValueError("Unreadable image")
            f = Lighting().apply(f,LightConfig())
            detections = model(f)
            for box,label,score in detections:
                annotate(f,box,f"{label} {score:.0%}",(60,175,255))
            im = Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB))
            im.thumbnail((660,370))
            frames.append((im,len(detections)))
        return frames
    pool = ThreadPoolExecutor(max_workers=1)
    job = pool.submit(evaluate)
    pool.shutdown(wait=False)
    def show(i=0):
        if not job.done():
            win.after(100,show)
            return
        if job.exception() or not job.result():
            note.configure(text="Example images or surface model unavailable")
            return
        frames = job.result()
        im,count = frames[i]
        view.image = ImageTk.PhotoImage(im)
        view.configure(image=view.image)
        note.configure(text=f"Still {i+1} / {len(frames)}   •   {count} candidates   •   Bumbii12, CC BY 4.0   •   Low recall")
        win.after(3000,show,(i+1)%len(frames))
    show()
