"""Single-worker interactive presentation. No phone operations."""
import tkinter as tk
from tkinter import ttk
from concurrent.futures import ThreadPoolExecutor
import threading
import time
import cv2
import numpy as np
from PIL import Image,ImageTk
from scenes import SCENES,GUIDE,FILES,Reader,drawing,kind,duration
from desktop_core import Session,Corridor,ROOT
from signals_audio import Audio
from sos import Fusion,stamp
BG="#080808"
PANEL="#181818"
GOLD="#ffb547"


def bar(parent):
    b=tk.Frame(parent,bg=BG)
    b.pack(fill="x",padx=15,pady=5)
    return b


def button(b,text,cmd,accent=False):
    w=tk.Button(b,text=text,command=cmd,padx=9,pady=5,cursor="hand2",
        bg="#f5f5f5" if accent else "#272727",fg=BG if accent else "white",relief="flat")
    w.pack(side="left",padx=3)
    return w


def label(b,text="",size=10,color="#eee"):
    w=tk.Label(b,text=text,font=("Segoe UI",size),bg=b["bg"],fg=color,anchor="w",justify="left")
    w.pack(fill="x",padx=16,pady=3)
    return w


def thumb(k):
    if k in FILES:
        cap=cv2.VideoCapture(str(ROOT/FILES[k]))
        try:
            cap.set(cv2.CAP_PROP_POS_MSEC,6500)
            ok,f=cap.read()
            if not ok:return None
        finally:cap.release()
    elif k=="photos":
        pp=sorted((ROOT/"night-potholes/images").glob("*.jpg"))
        f=cv2.imread(str(pp[0])) if pp else None
    elif k in ("driver","intro","summary"):
        f=np.zeros((150,320,3),np.uint8)
        cv2.putText(f,{"driver":"LIVE CAM","intro":"VIGIL AI","summary":"REVIEW"}[k],(40,89),0,1.5,(210,210,210),3)
    else:f=drawing(k,6)[0]
    return None if f is None else cv2.resize(f,(264,148),interpolation=cv2.INTER_AREA)


def open_center(app,guided=False):
    panel=app.emergency
    if panel.response.deadline or panel.response.timeout:
        app.message="Finish the current SOS first"
        return
    if getattr(app,"theater",None) and app.theater.win.winfo_exists():
        app.theater.win.lift()
        return
    panel.disarm()
    app.stop()
    if app.panel_window and app.panel_window.winfo_exists():app.panel_window.destroy()
    app.theater=Player(app)
    if guided:app.theater.start("intro",True)


CUES=dict(intro="Welcome to Vigil",driver="Live driver check",city="Recorded traffic",
          highway="Simulated cruise",approach="Simulated approach",person="Crossing example",
          photos="Road damage photos",compare="Night comparison",impact="Simulated emergency",summary="Review the results")


class Player:
    def __init__(self,app):
        self.app=app
        self.win=w=tk.Toplevel(app.root,bg=BG)
        self.previous=app.demo
        app.demo=True
        app.root.withdraw()
        w.geometry(f"{min(1260,w.winfo_screenwidth()-40)}x{min(820,w.winfo_screenheight()-85)}")
        w.title("VIGIL AI   /   Demonstration center")
        w.protocol("WM_DELETE_WINDOW",self.close)
        def escape(_):
            if w.attributes("-fullscreen"):
                w.attributes("-fullscreen",False)
                return "break"
        w.bind("<Escape>",escape)
        w.bind("<MouseWheel>",self.scroll_gallery)
        self.pool=ThreadPoolExecutor(max_workers=1)
        self.reader=Reader()
        self.stop=threading.Event()
        self.audio=Audio(self.stop,app.mute)
        self.audio.volume=app.volume
        self.audio.silent=app.bench
        self.future=self.camera=None
        self.serial=0
        self.key=None
        self.speed=1
        self.compare=False
        self.caption=True
        self.logs=[]
        self.counts={}
        self.images={}
        self.voice=0
        self.cues_started=False
        self.library()
        w.after(30,self.tick)

    def scroll_gallery(self,event):
        if self.key is None and hasattr(self,"gallery") and not isinstance(event.widget,ttk.Combobox):
            self.gallery.yview_scroll(-event.delta//120,"units")

    def locked(self):
        if getattr(self,"impact",False) and self.app.emergency.response.deadline is not None:
            self.pick.current(self.order.index(self.key))
            self.drag=False
            self.slider.set(self.t)
            self.detail.config(text="SOS timer active • Cancel in the alarm window before navigating.")
            if self.app.emergency.popup:self.app.emergency.popup.lift()
            return True
        return False

    def cancel(self):
        if self.camera:
            self.camera.stop.set()
            self.camera=None
        self.serial+=1
        with self.audio.lock:self.audio.pending.clear()

    def clear(self):
        self.cancel()
        for c in self.win.winfo_children():c.destroy()

    def close(self):
        if self.locked():return
        self.cancel()
        self.stop.set()
        self.pool.submit(self.reader.close)
        self.pool.shutdown(wait=False)
        self.win.destroy()
        self.app.demo=self.previous
        self.app.root.deiconify()

    def library(self):
        if self.locked():return
        self.clear()
        self.key=None
        self.pool.submit(self.reader.close)
        top=bar(self.win)
        button(top,"Dashboard",self.close)
        button(top,"Start Guided Demo",lambda:self.start("intro",True),True)
        label(self.win,"Scenario library",20)
        categories=list(dict.fromkeys(v[1] for v in SCENES.values()))
        choose=ttk.Combobox(top,values=categories,state="readonly",width=25)
        choose.set("Collision prevention")
        choose.pack(side="left",padx=12)
        label(self.win,"Choose a category   /   Choose a chapter   /   No calls or messages",10,GOLD)
        canvas=tk.Canvas(self.win,bg=BG,highlightthickness=0)
        scroll=ttk.Scrollbar(self.win,command=canvas.yview)
        scroll.pack(side="right",fill="y")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(fill="both",expand=True)
        grid=tk.Frame(canvas,bg=BG)
        canvas.create_window(0,0,window=grid,anchor="nw")
        grid.bind("<Configure>",lambda _:canvas.configure(scrollregion=canvas.bbox("all")))
        self.gallery=canvas
        def populate(*_):
            for c in grid.winfo_children():c.destroy()
            canvas.yview_moveto(0)
            cols=max(1,min(4,(self.win.winfo_width()-30)//305))
            for i,k in enumerate(k for k,v in SCENES.items() if v[1]==choose.get()):
                title,cat,desc=SCENES[k]
                card=tk.Frame(grid,bg=PANEL)
                card.grid(row=i//cols,column=i%cols,padx=6,pady=7,sticky="nsew")
                if k not in self.images:
                    f=thumb(k)
                    if f is not None:self.images[k]=ImageTk.PhotoImage(Image.fromarray(f[:,:,::-1]))
                if k in self.images:tk.Label(card,image=self.images[k],bg=PANEL).pack(pady=9)
                label(card,title,13)
                lighting="Night" if k in ("night","compare","photos","walk","dim","glare") else "Day / neutral"
                label(card,f"{lighting} · {duration(k)}s · {kind(k)}",9,GOLD)
                label(card,desc,10).config(wraplength=258)
                tk.Button(card,text="Start Demo" if k in self.images else "Media unavailable",
                    state="normal" if k in self.images else "disabled",command=lambda key=k:self.start(key)).pack(fill="x",padx=14,pady=10)
        choose.bind("<<ComboboxSelected>>",populate)
        self.win.update_idletasks()
        populate()
        def reposition(ev):
            cols=max(1,min(4,ev.width//305))
            for i,c in enumerate(grid.winfo_children()):
                c.grid_configure(row=i//cols,column=i%cols)
        canvas.bind("<Configure>",reposition)

    def start(self,k,guided=False):
        if self.locked():return
        self.logs=[]
        self.counts={}
        self.speed=1
        self.order=GUIDE if guided else list(SCENES)
        self.guided=guided
        self.clear()
        top=bar(self.win)
        button(top,"Library",self.library)
        button(top,"Reset demo",lambda:self.start(self.order[0] if self.guided else self.key,self.guided))
        button(top,"Fullscreen",lambda:self.win.attributes("-fullscreen",not self.win.attributes("-fullscreen")))
        button(top,"Dashboard",self.close)
        self.pick=ttk.Combobox(top,state="readonly",width=27,values=[SCENES[j][0] for j in self.order])
        self.pick.pack(side="right")
        self.pick.bind("<<ComboboxSelected>>",lambda _:self.select(self.order[self.pick.current()]))
        self.header=label(self.win,"",14,GOLD)
        self.explain=label(self.win)
        self.explain.config(wraplength=max(550,self.win.winfo_width()-90))
        bottom=tk.Frame(self.win,bg=BG)
        bottom.pack(side="bottom",fill="x")
        self.status=label(bottom,"",11)
        self.detail=label(bottom,"",10,GOLD)
        self.slider=ttk.Scale(bottom,from_=0)
        self.slider.pack(fill="x",padx=20,pady=6)
        self.slider.bind("<ButtonPress-1>",lambda _:setattr(self,"drag",True))
        self.slider.bind("<ButtonRelease-1>",lambda _:self.seek(self.slider.get()))
        row=bar(bottom)
        button(row,"Previous",lambda:self.next(-1))
        self.play=button(row,"Pause",self.pause,True)
        button(row,"Restart",lambda:self.seek(0))
        button(row,"Next",lambda:self.next(1))
        self.split=button(row,"Compare",self.toggle)
        button(row,"Captions",self.captions)
        self.rate=rate=ttk.Combobox(row,values=["0.5","1","1.5","2"],state="readonly",width=4)
        rate.set(str(self.speed))
        rate.pack(side="left",padx=6)
        rate.bind("<<ComboboxSelected>>",lambda _:setattr(self,"speed",float(rate.get())))
        options=bar(bottom)
        tk.Label(options,text="Narration volume",bg=BG,fg="white").pack(side="left")
        narration=ttk.Scale(options,from_=0,to=100,value=self.voice,command=self.narrate,length=100)
        narration.pack(side="left",padx=6)
        tk.Label(options,text="Warnings",bg=BG,fg="white").pack(side="left")
        ttk.Scale(options,from_=40,to=100,value=self.audio.volume,command=self.volume,length=100).pack(side="left")
        self.elapsed=tk.Label(options,bg=BG,fg=GOLD)
        self.elapsed.pack(side="right")
        self.view=tk.Label(self.win,bg=PANEL,fg="white",font=("Segoe UI",15),justify="left",width=1,height=1)
        self.view.pack(fill="both",expand=True,padx=16)
        self.select(k)

    def volume(self,v):
        self.audio.volume=int(float(v))
        if self.camera:self.camera.audio.volume=self.audio.volume

    def narrate(self,v):
        self.voice=int(float(v))
        if self.voice and not self.cues_started:
            from signals_audio import prepare_voice
            self.cues_started=True
            threading.Thread(target=prepare_voice,args=({f"tour_{k}":s for k,s in CUES.items()},),daemon=True).start()

    def select(self,k):
        if self.locked():return
        self.cancel()
        self.key=k
        self.pick.current(self.order.index(k))
        self.header.config(text=f"{self.order.index(k)+1:02} / {len(self.order):02}    {SCENES[k][0]}    /    {kind(k)}")
        self.compare=k=="compare"
        self.split.config(state="disabled" if k in ("intro","driver","summary") else "normal")
        self.seek(0)
        self.cued=False

    def seek(self,t):
        if self.locked():return
        self.cancel()
        self.cued=t>0
        self.t=min(max(0,float(t)),duration(self.key)-.05)
        self.drag=self.paused=self.impact=False
        self.clock=time.monotonic()
        self.play.config(text="Pause")
        self.slider.configure(to=duration(self.key))
        self.slider.set(self.t)
        self.split.config(state="disabled" if self.key in ("intro","driver","summary") else "normal")
        self.caption_text=SCENES[self.key][2]
        self.explain.config(text=self.caption_text if self.caption else "")
        self.detail.config(text="No communication   /   "+kind(self.key))
        self.status.config(text="Preparing…")
        self.view.config(image="",text="Loading…")
        self.frames=None
        self.ready=self.failed=self.completed=False
        if self.key=="driver":
            if self.app.driver!="Off":
                self.camera=Session(self.app.driver,"Off","city",Corridor(),self.app.mute,None,self.app.bench,
                                    self.app.volume,self.app.voice,self.app.devices)
            self.slider.state(["disabled"])
        else:self.slider.state(["!disabled"])

    def next(self,d):
        i=self.order.index(self.key)+d
        if 0<=i<len(self.order):self.select(self.order[i])
        else:self.library()

    def pause(self):
        if self.paused and self.t>=duration(self.key):return self.seek(0)
        self.paused=not self.paused
        self.play.config(text="Play" if self.paused else "Pause")
        if self.paused:
            with self.audio.lock:self.audio.pending.clear()
        if self.camera:
            self.camera.audio.silent=self.paused or self.app.bench
            if self.paused:self.view.config(image="",text="Preview paused • live capture continues")

    def captions(self):
        self.caption=not self.caption
        self.explain.config(text=self.caption_text if self.caption else "")

    def toggle(self):
        self.compare=not self.compare
        if self.frames:self.render(*self.frames)

    def render(self,a,b):
        self.frames=a,b
        w,h=max(16,self.view.winfo_width()),max(16,self.view.winfo_height())
        ratio=min(w/(a.shape[1]*(2 if self.compare else 1)),h/a.shape[0])
        size=(max(1,int(a.shape[1]*ratio)),max(1,int(a.shape[0]*ratio)))
        f=cv2.resize(b,size)
        if self.compare:
            f=np.hstack([cv2.resize(a,size),f])
            for x,title in [(6,"Original"),(size[0]+6,"Processed")]:
                cv2.putText(f,title,(x,22),0,.6,(255,255,255),2)
        self.view.photo=ImageTk.PhotoImage(Image.fromarray(f[:,:,::-1]))
        self.view.config(image=self.view.photo,text="")

    def crash(self):
        now=time.time()
        sim=Fusion()
        for i in range(3):sim.add([now-.15+i*.05,0,0,44+i,4+i,0,0])
        if not sim.suspect(now,None):
            self.status.config(text="Impact not confirmed by simulation")
            return
        self.impact=True
        self.split.config(state="disabled")
        self.incident=stamp(now)
        self.app.emergency.begin(True)
        self.t=8
        self.slider.set(8)
        self.slider.state(["disabled"])
        self.elapsed.config(text="Playback held  /  15 real seconds")
        popup=self.app.emergency.popup
        if popup:
            popup.geometry("+40+60")
        self.view.config(image="",text="SIMULATED IMPACT\n\n44–46 m/s²   •   4–6 rad/s\nGPS  12.9716 N  77.5946 E   •   ±8 m\n"+self.incident+"\nDemo contact   /   Alex (fictional)")
        self.status.config(text="SIMULATION   /   Motion + rotation threshold met • Cancel in alarm window")
        self.detail.config(text="The 15-second emergency timer runs in real time, independent of playback.")

    def tick(self):
        if not self.win.winfo_exists():return
        self.win.after(33,self.tick)
        now=time.monotonic()
        if self.future and self.future.done():
            job,self.future=self.future,None
            if job.serial==self.serial:
                try:
                    data=job.result()
                    if data and not self.paused and not self.impact:
                        a,b,status,sounds,n=data
                        self.render(a,b)
                        self.status.config(text=status)
                        self.ready=True
                        c=self.counts.setdefault(self.key,[0,0,0])
                        c[0]+=1
                        c[1]+=int(n>0)
                        c[2]+=len(sounds)
                        for sound in sounds:
                            self.audio.push(sound)
                            entry=f"{self.key} +{job.source_time:.1f}s   /   {sound}"
                            self.logs.append(entry)
                            self.detail.config(text=entry)
                except Exception as exc:
                    self.view.config(image="",text="Media or inference unavailable")
                    self.status.config(text=type(exc).__name__+"   /   Retry with Restart or choose Next")
                    self.ready=True
                    self.failed=True
        k=self.key
        dt=min(.25,now-getattr(self,"clock",now))
        self.clock=now
        if not k:return
        if self.impact:
            if self.app.emergency.response.deadline is not None:return
            self.impact=False
            self.slider.state(["!disabled"])
            state=self.app.emergency.response.status
            result="Cancelled" if "Cancelled" in state else ("SMS request simulated • Dialer simulated • Delivery unconfirmed" if state.startswith("SIMULATION complete") else "Outcome unknown")
            self.logs.append("SIMULATION   /   "+result)
            self.app.emergency.record("SIMULATION / "+result)
            self.status.config(text=self.logs[-1])
            self.view.config(text="SIMULATION   /   Incident review\n\n"+self.incident+"\n"+result+"\nNo location shared. No communication sent.")
            self.detail.config(text="No real call or message   /   "+self.incident)
            self.t=8
            self.completed=True
        if self.paused or self.drag:return
        if k=="impact" and self.caption:
            self.caption_text=("SIMULATION • Normal travel" if self.t<2 else
                "SIMULATION • Brake lights on. Watch the closing gap and calculated risk." if self.t<6 else
                "SIMULATION • Closing rapidly. Motion and rotation samples will trigger the alarm." if self.t<8 else
                "SIMULATION • No real calls or messages. Review the incident in Event History.")
            self.explain.config(text=self.caption_text)
        if self.ready:self.t+=dt*self.speed
        self.slider.set(self.t)
        from signals_audio import VOICE,sound_lock,pcm,emergency_audio
        cue="tour_"+k
        audio="Off" if not self.voice else "Ready" if "tour_intro" in VOICE else "Loading or unavailable"
        self.elapsed.config(text=f"{self.t:04.1f} / {duration(k)} s    •    Voice {audio}")
        if self.voice and not self.cued and cue in VOICE and self.t<5 and not self.audio.silent:
            self.cued=True
            def speak():
                import winsound
                if sound_lock.acquire(False):
                    try:
                        if not emergency_audio.is_set() and not self.audio.pending:
                            winsound.PlaySound(pcm(cue,self.voice,True),winsound.SND_MEMORY)
                    except RuntimeError:pass
                    finally:sound_lock.release()
            threading.Thread(target=speak,daemon=True).start()
        if self.t>=duration(k) and not (k=="impact" and not self.completed):
            if self.guided and k!="summary":self.next(1)
            else:
                self.pause()
                self.play.config(text="Replay")
            return
        if k in ("intro","summary"):
            self.ready=True
            self.view.config(text="VIGIL AI\nSee beyond. React sooner.\n\nPerceive. Predict. Protect." if k=="intro" else
                             "Run summary\n\n"+"\n".join(self.logs[-6:] or ["No warning events recorded"]))
            self.status.config(text="Guided presentation" if k=="intro" else "No messages or calls sent")
        elif k=="driver":
            self.ready=True
            d=self.camera.latest.get("Driver",{}) if self.camera else {}
            if "frame" in d and now-d["stamp"]<.45:
                self.render(d["frame"],d["frame"])
            else:self.view.config(image="",text="No fresh camera image")
            self.status.config(text=d.get("info","Waiting for camera" if self.camera else "Driver camera disabled"))
        elif k=="impact" and self.t>=8:
            if not self.completed:self.crash()
        elif not self.future and not self.failed:
            self.future=self.pool.submit(self.reader.read,k,self.t,self.serial)
            self.future.serial=self.serial
            self.future.source_time=self.t
