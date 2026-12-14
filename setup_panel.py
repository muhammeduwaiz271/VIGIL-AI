"""Stationary setup. Only the current preview is retained."""
import time
import threading
import tkinter as tk
from tkinter import ttk
import winsound
from PIL import Image, ImageTk
import numpy as np
import cv2
from capture_link import Camera,DEFAULT
from signals_audio import pcm,WORDS,sound_lock,emergency_audio
from lanes import Freeze


def setup(app,win,inputs):
    if getattr(app,"wizard",None) and app.wizard.winfo_exists():
        app.wizard.lift()
        return
    box = app.wizard = tk.Toplevel(win,bg="#181818")
    box.title("VIGIL AI   /   Camera & sound")
    box.grab_set()
    def note(s):
        w=tk.Label(box,text=s,bg="#181818",fg="#eee",justify="left")
        w.pack(padx=15,pady=4)
        return w
    note("1    Stop monitoring. For a phone, start its Windows camera app first.\n2    Choose two different indices. Preview motion before applying.\n3    For calibration, face forward with relaxed open eyes in diffuse light.")
    rows = {}
    for name,input_box in zip(("Driver","Road"),inputs):
        line=tk.Frame(box,bg="#181818")
        line.pack(pady=3)
        tk.Label(line,text=name,width=8,bg="#181818",fg="white").pack(side="left")
        api,w,h,fps=app.devices.get(name,DEFAULT)
        fields=[]
        for values,value in [(list(range(10))+["Off"] if name=="Driver" else list(range(10))+["File"],
                              input_box.get() if input_box.get().isdecimal() or name=="Driver" else "File"),
                             (["Auto","DSHOW","MSMF"],api),
                             (["Native","640x480","1280x720","1920x1080"],f"{w}x{h}" if w else "Native"),
                             ([0,15,24,25,30,60],fps)]:
            field=ttk.Combobox(line,state="readonly",width=10,values=values)
            field.set(value)
            field.pack(side="left",padx=2)
            fields.append(field)
        rows[name]=fields
    note("Index    /    Backend    /    Resolution    /    FPS (0 = native)")
    view=tk.Label(box,bg="#080808")
    view.pack()
    status=note("Driver and Road preview cameras. Use Browse in Settings for files.")
    state=[None,None]
    cancel=threading.Event()
    worker=None
    def stop():
        cancel.set()
        view.config(image="")
        view.photo=None
    box.bind("<Destroy>",lambda ev:cancel.set() if ev.widget==box else None)
    def options(name):
        i,a,r,f=[x.get() for x in rows[name]]
        w,h=(0,0) if r=="Native" else map(int,r.split("x"))
        return i,(a,w,h,int(f))
    def preview(name,scan=False,calibrate=False):
        nonlocal worker
        if (worker and worker.is_alive()) or (app.session and any(t.is_alive() for t in app.session.threads)):
            status.config(text="Stop the active stream and wait for release.")
            return
        index,config=options(name)
        if not scan and not index.isdecimal():
            status.config(text="Select a camera index.")
            return
        cancel.clear()
        state[:]=[None,"Opening camera…"]
        def run():
            found=[]
            mesh=None
            try:
                if calibrate:
                    from nightguard import mp,measure
                    from night import CheckedMesh
                    mesh=mp.solutions.face_mesh.FaceMesh(max_num_faces=1)
                    checked=CheckedMesh(mesh)
                for i in range(6) if scan else [int(index)]:
                    if cancel.is_set():
                        return
                    state[:]=[None,f"Checking {i}"]
                    cap=Camera(i,config,0,cancel)
                    guard=Freeze()
                    samples=[]
                    try:
                        while not cancel.is_set():
                            ok,f=cap.read()
                            if not ok:
                                state[:]=[None,cap.api+" "+cap.error]
                                break
                            if scan:
                                found.append(i)
                                break
                            old=guard.last
                            now=time.monotonic()
                            if guard.frozen(f,now) or guard.last is old:
                                state[:]=[None,"Frame repeated / check phone video"]
                                continue
                            h,w=f.shape[:2]
                            msg=f"{cap.api}   {w} × {h}"
                            if calibrate:
                                checked.issue=""
                                issue,signals=measure(f,checked)
                                if issue or any(signals.values()):
                                    samples.clear()
                                    msg=checked.issue or issue or "Face forward with eyes open"
                                else:
                                    samples.append(checked.ratio)
                                    msg=f"Open eyes   {len(samples)}/30"
                                    if len(samples)==30:
                                        threshold=float(np.clip(np.median(samples)*.72,.16,.22))
                                        app.calibrated=(str(i),config,threshold)
                                        state[:]=[None,f"Session threshold {threshold:.3f}   /   apply settings"]
                                        return
                            state[:]=[(now,cv2.resize(f,(310,max(1,min(180,int(310*h/w)))))),msg]
                    finally:
                        cap.release()
                if scan:
                    state[:]=[None,"Responding indices "+str(found)]
            except Exception as exc:
                state[:]=[None,"Camera setup failed / "+type(exc).__name__]
            finally:
                if mesh:
                    mesh.close()
        worker=threading.Thread(target=run,daemon=True)
        worker.start()
        def refresh():
            if cancel.is_set():
                return
            item,msg=state
            if item and time.monotonic()-item[0]<.35:
                view.photo=ImageTk.PhotoImage(Image.fromarray(item[1][:,:,::-1]))
                view.config(image=view.photo)
            else:
                view.config(image="")
                if item:
                    msg="No fresh preview"
            status.config(text=msg)
            if worker.is_alive():
                box.after(75,refresh)
        refresh()

    def apply():
        stop()
        d,r=options("Driver")[0],options("Road")[0]
        if d==r:
            status.config(text="Choose different cameras or turn Driver off.")
            return
        if r=="File" and inputs[1].get().isdecimal():
            status.config(text="Close this panel and choose Browse in Settings first.")
            return
        for name,entry in zip(rows,inputs):
            i,config=options(name)
            if i!="File":
                entry.set(i)
            app.devices[name]=config
        box.destroy()
    bar=tk.Frame(box,bg="#181818")
    bar.pack(pady=5)
    for name,fn in [("Scan 0–5",lambda:preview("Road",True)),("Driver",lambda:preview("Driver")),
                    ("Road",lambda:preview("Road")),("Calibrate",lambda:preview("Driver",calibrate=True)),
                    ("Stop",stop),("Use inputs",apply)]:
        tk.Button(bar,text=name,command=fn).pack(side="left",padx=3)
    note("Tone preview   /   Windows default output   /   no phone action")
    bar=tk.Frame(box,bg="#181818")
    bar.pack(pady=6)
    def play(k):
        if not sound_lock.acquire(False):
            return
        try:
            if not emergency_audio.is_set():
                winsound.PlaySound(pcm(k,40,False),winsound.SND_MEMORY)
        except RuntimeError:
            status.config(text="Windows playback failed")
        finally:
            sound_lock.release()
    for j,(k,title) in enumerate(list(WORDS.items())+[("SOS","SOS")]):
        tk.Button(bar,text=title,command=lambda key=k:play(key)).grid(row=j//4,column=j%4,padx=3,pady=2)
