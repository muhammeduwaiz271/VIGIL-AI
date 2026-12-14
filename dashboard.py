from desktop_core import ROOT, Session, Corridor
from night import LightConfig, MODES as LIGHTS, SENSORS
from guide import configure
from sos_ui import EmergencyPanel
from gps_bridge import Bridge, Selection, read_map, road_type, valid
import tkinter as tk
from tkinter import filedialog,ttk
from PIL import Image,ImageTk
import time
import sys
import threading
import subprocess
import psutil
import numpy as np

BG="#080808"
PANEL="#181818"
TEXT="#F5F5F5"
DIM="#b3b3b3"
MINT="#6ED79D"
GOLD="#FFB547"
RED="#E53935"


def panel(parent,**kw):
    return tk.Frame(parent,bg=PANEL,**kw)


def label(parent,text="",size=11,color=TEXT,bold=False,**kw):
    return tk.Label(parent,text=text,fg=color,bg=parent["bg"],
                    font=("Segoe UI",size,"bold" if bold else "normal"),**kw)


def button(parent,text,cmd,accent=False):
    b = tk.Button(parent,text=text,command=cmd,font=("Segoe UI",10,"bold"),
        bg=TEXT if accent else "#303030",bd=0,activebackground=GOLD,fg=BG if accent else TEXT,relief="flat",
        padx=10,pady=7,cursor="hand2")
    b.pack(side="left",padx=4)
    return b


class Dashboard:
    def __init__(self,root,bench=False):
        self.root,self.bench = root,bench
        root.title("VIGIL AI   /   Desktop")
        root.configure(bg=BG)
        width,height = root.winfo_screenwidth(),root.winfo_screenheight()
        root.geometry(f"{min(width-35,1380)}x{min(height-90,850)}")
        root.minsize(min(900,width-40),min(560,height-90))
        root.tk.call("tk","scaling",min(1.52,max(1.1,min(height/600,width/1080))))
        root.option_add("*Font","{Segoe UI} 10")
        root.option_add("*Button.background","#303030")
        root.option_add("*Button.foreground",TEXT)
        root.option_add("*Button.relief","flat")
        self.session = self.bridge = None
        self.settings_window = None
        self.driver,self.road = "0","1"
        self.lighting = {k:LightConfig() for k in ("Driver","Road")}
        self.mode,self.sim = "city","Off"
        self.path = Corridor()
        self.use_lanes = True
        self.calibration = None
        self.notices = set()
        self.logtime = {}
        self.selector = Selection()
        self.mute = bench
        self.demo = False
        self.rendered = {}
        self.display = {"Driver":[],"Road":[]}
        self.rss = []
        self.vram = []
        self.proc = psutil.Process()
        self.loadroads()
        from identity import mark,icon
        icon(root)
        self.volume,self.voice = 80,False
        self.demo_clip = "kranj.webm"
        self.devices,self.calibrated = {},None
        self.page = "Overview"
        self.last_health = set()
        self.panel_window = None
        self.nav = {}
        self.sidebar = tk.Frame(root,bg="#101010",highlightthickness=1,highlightbackground="#232323")
        self.sidebar.pack(side="left",fill="y")
        identity = tk.Frame(self.sidebar,bg="#101010")
        identity.pack(fill="x",padx=14,pady=(18,20))
        mark(identity,38,"#101010").pack(side="left")
        label(identity,"VIGIL AI",16,TEXT,True).pack(side="left",padx=7)
        label(self.sidebar,"WORKSPACE",9,"#999999",True).pack(anchor="w",padx=19,pady=(3,7))
        for i,name in enumerate(("Overview","Live Monitoring","Driving Intelligence","Night Vision",
                                 "Emergency SOS","Event History","System Diagnostics","Settings","Demo Mode")):
            if i in (4,8):
                tk.Frame(self.sidebar,bg="#303030",height=1).pack(fill="x",padx=16,pady=9)
            b = tk.Button(self.sidebar,text=name,command=lambda n=name:self.navigate(n),anchor="w",
                          relief="flat",bd=0,padx=13,pady=8,cursor="hand2",width=20,
                          font=("Segoe UI",10),bg="#101010",fg=TEXT,activebackground="#333333",activeforeground=TEXT)
            b.pack(fill="x",padx=8,pady=1)
            self.nav[name] = b
        label(self.sidebar,"Perceive. Predict. Protect.",9,"#aaa",False).pack(side="bottom",padx=14,pady=15)
        main = tk.Frame(root,bg=BG)
        main.pack(fill="both",expand=True,padx=16,pady=12)
        head = tk.Frame(main,bg=BG)
        head.pack(fill="x",pady=(0,10))
        self.heading = label(head,"Overview",19,TEXT,True)
        self.heading.pack(side="left")
        actions = tk.Frame(head,bg=BG)
        actions.pack(side="right")
        button(actions,"Fullscreen",self.fullscreen)
        button(actions,"Stop",self.stop)
        button(actions,"Start",self.start,True)
        sosbar = panel(main)
        sosbar.pack(side="bottom",fill="x",pady=(6,0))
        self.emergency = EmergencyPanel(self,actions,sosbar)
        from incidents import Incidents
        self.incidents = Incidents(self.emergency.vault)
        self.status = label(main,"",10,DIM,anchor="w",width=1)
        self.status.pack(fill="x",pady=(0,9))
        self.gps = label(main,"",10,DIM,anchor="w",width=1)
        self.gps.pack(side="bottom",fill="x")
        self.alert = label(main,"",12,TEXT,True,anchor="w",width=1)
        self.alert.pack(side="bottom",fill="x",pady=(9,2))
        cards = tk.Frame(main,bg=BG)
        cards.pack(side="bottom",fill="x",pady=(10,0))
        self.metrics = {}
        for i,name in enumerate(["COLLISION RISK","TTC   /   EXPERIMENTAL","SURFACE HAZARDS","DRIVING MODE"]):
            cards.columnconfigure(i,weight=1,uniform="metric")
            box = panel(cards,highlightbackground="#292929",highlightthickness=1)
            box.grid(row=0,column=i,sticky="ew",padx=(0,6 if i<3 else 0))
            label(box,name,9,DIM,True,anchor="w",width=1).pack(fill="x",padx=11,pady=(9,1))
            value = label(box,"UNKNOWN",13,TEXT,True,anchor="w",width=1)
            value.pack(fill="x",padx=11,pady=(0,10))
            self.metrics[name] = value
        self.feeds = {}
        views = self.views = tk.Frame(main,bg=BG)
        views.pack(fill="both",expand=True)
        views.rowconfigure(0,weight=1)
        for i,name in enumerate(["Driver","Road"]):
            views.columnconfigure(1-i,weight=1 if not i else 2,uniform="view")
            box = panel(views,highlightbackground="#292929",highlightthickness=1)
            box.grid(row=0,column=1-i,sticky="nsew",padx=(8 if not i else 0,0))
            title = label(box,name,10,TEXT,True,anchor="w",width=1)
            title.pack(fill="x",padx=13,pady=10)
            line = label(box,"",10,DIM,anchor="w",width=1)
            line.pack(side="bottom",fill="x",padx=13,pady=(2,9))
            lighting = label(box,"",9,MINT,anchor="w",width=1)
            lighting.pack(side="bottom",fill="x",padx=13,pady=(7,0))
            if not i:
                self.state = label(box,"",12,TEXT,True,anchor="w",width=1)
                self.state.pack(side="bottom",fill="x",padx=13,pady=(9,0))
            canvas = tk.Canvas(box,bg="#101010",highlightthickness=0,width=1,height=1)
            canvas.pack(fill="both",expand=True,padx=6)
            self.feeds[name] = title,canvas,line,lighting
        from theater import open_center
        tk.Button(self.sidebar,text="Start Guided Demo",command=lambda:open_center(self,True),
                  bg=TEXT,fg=BG,pady=5).pack(fill="x",padx=10,pady=4)
        self.navigate("Overview")
        root.bind("<Control-Return>",lambda _:self.fullscreen())
        root.bind("<Escape>",lambda _:root.attributes("-fullscreen",False))
        root.bind("<Configure>",self.adapt,add="+")
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.message = "See beyond. React sooner."
        self.tick()
        if bench:
            threading.Thread(target=self.gpu,daemon=True).start()
            if "--night-bench" in sys.argv:
                self.road = str(ROOT/"night-road.mp4")
                self.lighting["Road"] = LightConfig("Enhanced low-light")
                root.after(300,self.start)
            else:
                root.after(300,lambda:self.start(True))

    def adapt(self,event):
        if event.widget is self.root:
            compact = event.width<1060 or event.height<705
            if compact!=getattr(self,"compact",None):
                self.compact = compact
                for b in self.nav.values():
                    b.configure(pady=3 if compact else 8,width=18 if compact else 20)
                for title,_,line,light in self.feeds.values():
                    title.pack_configure(pady=3 if compact else 10)
                    light.pack_configure(pady=(2,0) if compact else (7,0))
                    line.pack_configure(pady=(2,3) if compact else (2,9))
                self.state.pack_configure(pady=(2,0) if compact else (9,0))

    def fullscreen(self):
        self.root.attributes("-fullscreen",not self.root.attributes("-fullscreen"))

    def navigate(self,name):
        if name in ("Overview","Live Monitoring"):
            self.page = name
            self.heading.configure(text=name)
            self.views.columnconfigure(0,weight=3 if name=="Live Monitoring" else 2)
            for n,b in self.nav.items():
                b.configure(bg="#303030" if name==n else "#101010",fg=GOLD if n=="Demo Mode" else TEXT)
            return
        if name=="Emergency SOS":
            return self.emergency.setup()
        if name=="Event History":
            return self.emergency.history()
        if name in ("Settings","Night Vision"):
            self.settings()
            self.settings_window.title("VIGIL AI   /   "+name)
            return
        if self.panel_window and self.panel_window.winfo_exists():
            self.panel_window.destroy()
        win = self.panel_window = tk.Toplevel(self.root,bg=BG)
        win.title("VIGIL AI   /   "+name)
        win.transient(self.root)
        label(win,name,17,TEXT,True).pack(anchor="w",padx=22,pady=16)
        def note(value,color=DIM):
            w = label(win,value,11,color,justify="left",wraplength=500)
            w.pack(anchor="w",padx=22,pady=7)
            return w
        def row():
            bar = tk.Frame(win,bg=BG)
            bar.pack(anchor="w",padx=16,pady=10)
            return bar
        if name=="System Diagnostics":
            note("Monitoring health",TEXT)
            detail = note("")
            def refresh():
                lines = []
                for key,(title,_,info,lighting) in self.feeds.items():
                    lines.extend((title["text"],info["text"],lighting["text"],""))
                lines.extend((self.status["text"],self.emergency.readiness["text"]))
                detail.configure(text="\n".join(lines))
                win.after(750,refresh)
            refresh()
            note("Experimental. Pothole recall 23.4% on 100 holdout images. Speed breakers and debris disabled. UNKNOWN does not mean clear.",GOLD)
            return
        if name=="Driving Intelligence":
            note("Select a policy. Auto requires reliable speed and matching road data for moving modes. No speed is inferred from a manual selection.")
            def choose(mode):
                self.mode = mode
                from preferences import save as persist
                persist(self)
                self.selector = Selection()
                win.destroy()
            bar = row()
            for m in ("auto","city","highway","stationary"):
                button(bar,m.title(),lambda v=m:choose(v),m==self.mode)
            button(row(),"Advanced settings   /   Camera calibration and events",lambda:(win.destroy(),configure(self)))
            note("Path and closing time are experimental. Use Settings to adjust the fallback region. Pothole recall is low (23.4%).",GOLD)
            return
        if self.emergency.response.deadline or self.emergency.response.timeout:
            note("Resolve the pending emergency before entering Demo Mode.",GOLD)
            return
        self.emergency.disarm()
        from theater import open_center
        options=row()
        button(options,"Start Guided Demo",lambda:open_center(self,True),True)
        button(options,"Scenario library",lambda:open_center(self))
        note("Quick dashboard preview below. Use the library for interactive playback.")
        note("Recorded road   /   live driver if selected   /   simulated GPS and SOS",GOLD)
        note("Stop the current session first. The night clip is a fixed roadside view. Its path and TTC are unsuitable for driving interpretation.")
        msg = note("",GOLD)
        def play(clip):
            if self.session and any(t.is_alive() for t in self.session.threads):
                msg.config(text="Press Stop on the dashboard and retry after capture closes.")
                return
            if self.emergency.response.deadline or self.emergency.response.timeout:
                msg.config(text="Resolve the pending SOS first.")
                return
            if not (ROOT/clip).is_file():
                msg.config(text="Clip missing. Restore the licensed demo files.")
                return
            self.demo_clip = clip
            self.mode,self.sim = "auto","City"
            self.start(True)
            win.destroy()
        bar = row()
        button(bar,"Day   /   Kranj",lambda:play("kranj.webm"),True)
        button(bar,"Night   /   Highway",lambda:play("nightbend.webm"))
        note("Simulation controls   /   no real messages or calls")
        def simulate(kind):
            if not self.demo:
                msg.config(text="Launch a demo clip first.")
                return
            if kind=="crash":
                from sos import Fusion
                fusion = Fusion()
                now = time.time()
                for i in range(3):
                    fusion.add([now-.15+i*.05,0,0,44+i,4+i,0,0])
                if fusion.suspect(now,None):
                    self.emergency.begin(True)
                return
            self.mode,self.sim = "auto",kind
            msg.config(text="SIMULATED GPS    /    "+kind+" requested")
        bar = row()
        for k in ("Highway","City","Stationary","crash"):
            button(bar,"Impact" if k=="crash" else k,lambda v=k:simulate(v))
        from showcase import scenario,surface
        def examples(fn):
            if self.demo and self.session and not self.session.stop.is_set():
                fn()
            else:
                msg.config(text="Launch a demo clip first.")
        bar = row()
        button(bar,"Synthetic approach",lambda:examples(lambda:scenario(self,win)))
        button(bar,"Surface stills",lambda:examples(lambda:surface(win)))
        note("CC BY 3.0   /   Renato Lozinšek · YouTube Editor   /   See demo guide")

    def loadroads(self):
        self._last_map_fix = None
        try:
            self.roads = read_map(ROOT/"roads.geojson")
            self.mapstatus = f"{len(self.roads)} road segments" if self.roads else "No offline map"
        except Exception:
            self.roads,self.mapstatus = [],"Map invalid"

    def settings(self):
        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.lift()
            return
        win = self.settings_window = tk.Toplevel(self.root)
        win.configure(bg=PANEL)
        win.title("VIGIL AI   /   Settings")
        win.columnconfigure(1,weight=1)
        inputs = []
        for i,(name,value,choices) in enumerate([
            ("Driver camera",self.driver,["Off","0","1","2","3"]),
            ("Road camera or file",self.road,["0","1","2","3",str(ROOT/"bengaluru.webm"),str(ROOT/"kranj.webm"),str(ROOT/"nightbend.webm")]),
            ("Mode override",self.mode,["auto","highway","city","stationary"]),
            ("GPS simulation",self.sim,["Off","Highway","City","Stationary"])]):
            label(win,name).grid(row=i,column=0,sticky="w",padx=14,pady=6)
            entry = ttk.Combobox(win,values=choices,width=39,state="normal" if i<2 else "readonly")
            entry.set(value)
            entry.grid(row=i,column=1,padx=12)
            inputs.append(entry)
        from setup_panel import setup
        tk.Button(win,text="Camera & sound",command=lambda:setup(self,win,inputs)).grid(row=0,column=2)
        def test_alarm():
            from signals_audio import pcm,sound_lock,emergency_audio
            import winsound
            if sound_lock.acquire(False):
                try:
                    if not emergency_audio.is_set():
                        winsound.PlaySound(pcm("HIGH",40,False),winsound.SND_MEMORY)
                        msg.config(text="Preview played. If silent, check the Windows output device.")
                except RuntimeError:
                    msg.config(text="Windows playback failed. Check your output device.")
                finally:
                    sound_lock.release()
        tk.Button(win,text="Test Alarm",command=test_alarm).grid(row=2,column=2)
        def browse():
            path = filedialog.askopenfilename(parent=win,title="Choose a local road video",filetypes=[("Road videos","*.webm *.mp4 *.mov *.avi *.mkv *.m4v")])
            if path:
                inputs[1].set(path)
        tk.Button(win,text="Browse",command=browse).grid(row=1,column=2,padx=8)
        scales = []
        for i,(name,v,lo,hi) in enumerate([
            ("Center %",self.path.center,30,70),("Horizon %",self.path.horizon,32,68),
            ("Far half-width %",self.path.far,2,15),("Near half-width %",self.path.near,16,48)],4):
            label(win,name).grid(row=i,column=0,sticky="w",padx=14)
            s = tk.Scale(win,from_=lo,to=hi,resolution=.5,orient="horizontal",length=310,
                         bg=PANEL,fg=TEXT,highlightthickness=0,troughcolor=BG)
            s.set(v*100)
            s.grid(row=i,column=1)
            scales.append(s)
        mute = tk.BooleanVar(value=self.mute)
        tk.Checkbutton(win,text="Mute routine only",variable=mute,bg=PANEL,fg=TEXT,selectcolor=BG).grid(row=8,column=0)
        pairing = label(win,"",10,MINT)
        pairing.grid(row=9,column=0,columnspan=3,pady=5)
        def usb():
            try:
                if self.bridge:
                    self.bridge.close()
                    self.bridge = None
                else:
                    self.bridge = Bridge()
                pairtext()
            except OSError as e:
                pairing.config(text=str(e)[:65])
        def pairtext():
            pairing.config(text=("USB key    "+self.bridge.key if self.bridge else "USB receiver off"))
        pairtext()
        tk.Button(win,text="Toggle USB phone",command=usb).grid(row=8,column=1)
        msg = label(win,"Preview in Camera & sound → Use inputs → Apply settings → Start.",10,GOLD)
        msg.grid(row=10,column=0,columnspan=3,pady=7)
        night = panel(win)
        night.grid(row=0,column=3,rowspan=12,padx=16,sticky="n")
        label(night,"NIGHT VISION",12,MINT,True).pack(anchor="w",pady=8)
        choices = {}
        for stream,cfg in self.lighting.items():
            label(night,stream,11,TEXT,True).pack(anchor="w",pady=4)
            source = ttk.Combobox(night,values=SENSORS,state="readonly",width=26)
            source.set(SENSORS[int(cfg.infrared)])
            source.pack(pady=3)
            light = ttk.Combobox(night,values=LIGHTS,state="readonly",width=26)
            light.set(cfg.mode)
            light.pack(pady=3)
            compare = tk.BooleanVar(value=cfg.compare)
            tk.Checkbutton(night,text="Compare original",variable=compare,bg=PANEL,
                           fg=TEXT,selectcolor=BG).pack(anchor="w")
            choices[stream] = source,light,compare
        label(night,"IR input* requires an actual IR camera.\nSource type is user declared.\nSoftware cannot recover lost details.",
              9,GOLD,justify="left").pack(anchor="w",pady=12)
        label(night,"Alert volume   /   critical floor 65%",9,DIM).pack(anchor="w")
        volume = ttk.Combobox(night,state="readonly",width=20,values=["40","65","80","100"])
        volume.set(str(self.volume))
        volume.pack(anchor="w")
        voice = tk.BooleanVar(value=self.voice)
        tk.Checkbutton(night,text="Local voice when available",variable=voice,bg=PANEL,fg=TEXT,selectcolor=BG).pack(anchor="w")
        def save():
            d,r,m,sim = [v.get().strip() for v in inputs]
            from pathlib import Path
            if (len(d)>3 or r.isdecimal() and len(r)>3 or
                    not r.isdecimal() and (r.startswith(("\\\\","//")) or
                    Path(r).suffix.lower() not in (".webm",".mp4",".mov",".avi",".mkv",".m4v") or not Path(r).is_file())):
                msg.config(text="Choose an existing local video or a camera index.")
                return
            if (not d.isdecimal() and d!="Off") or not r or (d.isdecimal() and r.isdecimal() and int(d)==int(r)):
                msg.config(text="Use different camera indices or choose a local road video.")
                return
            try:
                lighting = {k:LightConfig(l.get(),s.get()==SENSORS[1],c.get())
                            for k,(s,l,c) in choices.items()}
            except ValueError as exc:
                msg.config(text=str(exc))
                return
            self.lighting = lighting
            self.driver,self.road,self.mode,self.sim = d,r,m,sim
            self.mute = mute.get()
            self.volume,self.voice = int(volume.get()),voice.get()
            if self.voice:
                from signals_audio import prepare_voice,VOICE
                if not VOICE:
                    threading.Thread(target=prepare_voice,daemon=True).start()
            if self.sim!="Off":
                self.emergency.disarm()
            self.path = Corridor(*(s.get()/100 for s in scales))
            from preferences import save as persist
            persist(self)
            self.selector = Selection()
            if self.session:
                self.session.audio.volume,self.session.audio.voice = self.volume,self.voice
                self.session.audio.mute = self.mute
                self.session.lighting = self.active_lighting()
            self.loadroads()
            win.destroy()
        from preferences import defaults
        tk.Button(win,text="Restore defaults",command=lambda:defaults(self,win)).grid(row=11,column=0)
        tk.Button(win,text="Apply settings",command=save,bg=TEXT,fg=BG,padx=15,pady=5).grid(row=11,column=1,pady=12)

    def active_lighting(self):
        choices = self.lighting.copy()
        if self.demo or getattr(self,"active_road","") in [str(ROOT/file) for file in
                ("hazard-road.mp4","traffic-demo.mp4","night-road.mp4","highway.mp4","kranj.webm","nightbend.webm")]:
            cfg = choices["Road"]
            choices["Road"] = LightConfig("Automatic" if cfg.mode=="Infrared" else cfg.mode,
                                          False,cfg.compare)
        return choices

    def start(self,demo=False):
        if self.session and any(t.is_alive() for t in self.session.threads):
            self.message = "Stop the active session before starting another"
            return
        if self.emergency.response.timeout or self.emergency.response.deadline:
            self.message = "Resolve the active SOS before changing sources"
            return
        self.demo = demo
        self.selector = Selection()
        self.rendered.clear()
        road = str(ROOT/self.demo_clip) if demo else self.road
        self.incidents.ring.clear()
        self.last_health.clear()
        if demo or not road.isdecimal() or self.sim!="Off":
            self.emergency.disarm()
        self.active_road = road
        self.active_driver = self.driver
        self.session = Session(self.driver,road,"city" if self.mode=="auto" else self.mode,self.path,self.mute,self.active_lighting(),self.bench,self.volume,self.voice,self.devices.copy(),
                               self.calibrated[2] if self.calibrated and self.calibrated[:2]==(self.driver,self.devices.get("Driver")) else .20)
        self.message = ("DEMO    /    Recorded road    /    SOS simulated" if demo else "Live inputs" if road.isdecimal() else "Recorded road   /   SOS simulated")

    def stop(self):
        if self.session:
            self.session.stop.set()
        self.message = "Cameras stopped  /  SOS controls remain available"

    def close(self):
        if self.emergency.response.deadline is not None:
            self.emergency.popup.lift()
            return
        self.stop()
        self.emergency.disarm()
        if self.bridge:
            self.bridge.close()
        self._finish(time.monotonic()+2)

    def _finish(self,until):
        if self.session and any(t.is_alive() for t in self.session.threads) and time.monotonic()<until:
            self.root.after(50,lambda:self._finish(until))
        else:
            self.incidents.close()
            self.root.destroy()

    def location(self):
        now = time.time()
        fix = self.bridge.fix if self.bridge else None
        kind = None
        if self.sim!="Off":
            kind = self.sim.lower()
            fix = dict(time=now,lat=0,lon=0,heading=90,accuracy=4,
                       speed={"city":8,"highway":24,"stationary":0}[kind])
            text = "SIMULATED GPS"
        elif valid(fix,now):
            if getattr(self,"_last_map_fix",None) is not fix:
                self._last_map_kind = road_type(fix,self.roads)
                self._last_map_fix = fix
            kind = self._last_map_kind
            text = "USB location"
        else:
            fix = None
            text = "GPS unavailable or stale" if self.bridge else "GPS off"
        if fix:
            text += f"   {fix['lat']:.5f}, {fix['lon']:.5f}"
            text += f"   {fix['speed']*3.6:.1f} km/h" if fix.get("speed") is not None else "   Speed unknown"
            text += f"   {fix['heading']:.0f} deg" if fix.get("heading") is not None else "   Heading unknown"
        self.gps.config(text=text+"   /   "+self.mapstatus,fg=GOLD if self.sim!="Off" else DIM)
        return self.selector.choose(self.mode,fix,kind,now)

    def tick(self):
        mode,how = self.location()
        s = self.session
        running = s and not s.stop.is_set()
        if running:
            s.mode,s.path = mode,self.path
            s.use_lanes = self.use_lanes
            s.camera = (self.calibration[2] if self.calibration and not self.demo and
                        self.active_road==self.calibration[0] else None)
            s.ego,s.turning = None,False
            if not self.demo and self.sim=="Off" and self.bridge:
                loc = self.bridge.fix
                if valid(loc,time.time()) and loc["accuracy"]<=12:
                    s.ego = loc.get("speed")
                link = self.bridge.sos
                s.turning = link.online(time.time()) and time.time()-link.sensor<.6 and link.rotating
        alerts = []
        events = set()
        now = time.monotonic()
        health = set()
        for name,(title,canvas,line,lighting) in self.feeds.items():
            d = s.latest.get(name,{}) if running else {}
            if now-d.get("begin",d.get("stamp",now))>.55:
                d = dict(info="Feed stalled")
            if (running and not d and not (name=="Driver" and self.active_driver=="Off")
                    and now-getattr(s,"started_at",now)>10):
                d = dict(info="Feed stalled")
            info = d.get("info","Connecting..." if running else "Idle")
            if running and name=="Driver" and self.active_driver=="Off" and not d:
                info = "Disabled"
            fps = f"{d['fps']:.1f} FPS" if d.get("fps") else info
            source = "REPLAY" if name=="Road" and running and not self.active_road.isdecimal() else "LIVE" if d.get("stamp") else "INPUT"
            title.config(text=f"{name.upper()}   /   {source}     {fps}")
            if name=="Driver":
                self.state.configure(text=d.get("driver_state","Alertness unknown"),fg=GOLD if d.get("alert") else TEXT)
            elif "objects" in d:
                title.config(text=title["text"]+f"    ·    {d['objects']} tracked    /    {d['people']} pedestrians")
            if name=="Road" and d.get("lane"):
                z = d.get("distance")
                info = d.get("reason","")+" | "+f"{d['lane']} | " + (f"~{z:.1f} m" if z else "Range UNKNOWN") + " | " + info
                if d.get("side"):
                    alerts.append("Side approach")
            description = d.get("lighting","")
            lighting.config(text=description,fg=MINT if "Signal OK" in description else GOLD)
            line.config(text=info,fg=GOLD if "frame" not in d or d.get("alert") else DIM)
            if running and (info=="Feed stalled" or "offline" in info or "failed" in info or "unavailable" in info.lower() or info.startswith("Error:")):
                health.add(name)
                alerts.append(name+" monitoring limited")
                events.add(name+" / monitoring limited")
            if d.get("alert"):
                if "frame" not in d or "poor" in d["alert"]:
                    health.add(name)
                alerts.append(d["alert"])
                events.add(name+" / "+d["alert"])
            if info=="Idle":
                title.config(text="ROAD    /    STANDBY" if name=="Road" else "DRIVER    /    STANDBY")
                line.config(text="Select a camera or replay in Settings" if name=="Road" else "No active camera",fg=DIM)
            w,h = canvas.winfo_width(),canvas.winfo_height()
            key = d.get("stamp"),w,h,info
            if self.rendered.get(name)!=key and min(w,h)>4:
                self.rendered[name] = key
                canvas.delete("all")
                if "frame" in d:
                    import cv2
                    frame = d["frame"]
                    a,b = frame.shape[:2]
                    ratio = min(w/b,h/a,1.5)
                    frame = cv2.resize(frame,(max(1,int(b*ratio)),max(1,int(a*ratio))))
                    im = Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
                    canvas.photo = ImageTk.PhotoImage(im)
                    canvas.create_image(w//2,h//2,image=canvas.photo)
                    if self.bench:
                        self.display[name].append(time.monotonic()-d["begin"])
                else:
                    canvas.photo = None
                    if info=="Idle":
                        from identity import standby
                        standby(canvas,name,w,h)
                    else:
                        canvas.create_text(w//2,h//2,text=info,fill=DIM,width=w-12,font=("Segoe UI",12))
        if running and self.bridge and self.sim=="Off" and not valid(self.bridge.fix,time.time()):
            health.add("GPS")
        if running and health-self.last_health:
            s.audio.push("failure")
        self.last_health = health
        if running and s.audio.failed is True:
            alerts.append("Sound unavailable")
        level = d.get("level","UNKNOWN")
        if level in ("HIGH","MODERATE"):
            alerts.insert(0,level+" "+d.get("threat","")+" approach risk")
            events.add("Collision risk "+level)
        for event in events-self.notices:
            if now-self.logtime.get(event,-100)>5:
                prefix = "Recorded / " if event.startswith(("Road","Collision")) and not self.active_road.isdecimal() else ""
                self.emergency.record(prefix+event)
                self.logtime[event] = now
        capture = running and self.active_road.isdecimal() and not self.demo and self.sim=="Off"
        event = level=="HIGH" or bool(d.get("alert") and d.get("lane"))
        self.incidents.update(d.get("frame") if capture else None,now,event)
        self.notices = events
        for metric,val in zip(self.metrics.values(),[level,f"~{d['ttc']:.1f} s" if d.get("ttc") else "UNKNOWN",
                          d.get("hazards","UNKNOWN"),mode.upper()+" / "+how]):
            metric.config(text=val,fg=RED if val=="HIGH" else GOLD if val=="MODERATE" else TEXT)
        self.alert.config(text="   |   ".join(alerts) or "Experimental    /    Low pothole recall    ·    Silence does not establish a clear road",fg="#ff7873" if alerts else DIM)
        mem = self.proc.memory_info().rss/1048576
        log = "Unavailable" if self.emergency.failure or not self.emergency.vault else "On" if self.emergency.config.get("record",True) else "Off"
        video = self.incidents.state
        if self.incidents.enabled and video=="Off":
            video = "Buffering" if capture and "frame" in d else "Paused"
        self.status.config(text=f"{self.message}    ·    {mem:.0f} MiB    ·    Event log {log}    ·    Road clip {video}"+("   /   Routine muted" if self.mute else ""))
        if running and self.bench:
            self.rss.append(mem)
            if "Road" in s.latest and "frame" not in s.latest["Road"]:
                self.report()
                return
        self.root.after(20,self.tick)

    def gpu(self):
        while True:
            try:
                output = subprocess.check_output(["nvidia-smi","--query-gpu=memory.used","--format=csv,noheader,nounits"],
                    creationflags=subprocess.CREATE_NO_WINDOW,timeout=3)
                self.vram.append(int(output.splitlines()[0]))
            except Exception:
                return
            time.sleep(1)

    def report(self):
        s = self.session
        self.stop()
        print("RSS peak",max(self.rss),"VRAM samples",self.vram)
        for name,stats in s.stats.items():
            sample = np.array(list(stats))
            print(name,s.latest.get(name,{}).get("info"),len(sample))
            if len(sample)>1:
                print("Tk frames",len(self.display[name]),"fps",(len(sample)-1)/(sample[-1,1]-sample[0,1]),
                      "processing ms p50,p95",np.percentile(np.diff(sample),[50,95])*1000,
                      "processing to Tk image ms",np.percentile(self.display[name] or [0],[50,95])*1000)
        self.root.after(800,self.close)


if __name__=="__main__":
    root = tk.Tk()
    app = Dashboard(root,"--bench" in sys.argv or "--night-bench" in sys.argv)
    root.mainloop()
