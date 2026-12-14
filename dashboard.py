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

BG="#090f1b"
PANEL="#131e30"
TEXT="#edf4ff"
DIM="#9fb1c9"
MINT="#54e2bf"
GOLD="#ffbc62"
RED="#ff7078"


def panel(parent,**kw):
    return tk.Frame(parent,bg=PANEL,**kw)


def label(parent,text="",size=11,color=TEXT,bold=False,**kw):
    return tk.Label(parent,text=text,fg=color,bg=parent["bg"],
                    font=("Segoe UI",size,"bold" if bold else "normal"),**kw)


def button(parent,text,cmd,accent=False):
    b = tk.Button(parent,text=text,command=cmd,font=("Segoe UI",10,"bold"),
        bg=MINT if accent else "#253650",fg=BG if accent else TEXT,relief="flat",
        padx=14,pady=7,cursor="hand2")
    b.pack(side="left",padx=4)
    return b


class Dashboard:
    def __init__(self,root,bench=False):
        self.root,self.bench = root,bench
        root.title("NightGuard AI   /   Desktop")
        root.configure(bg=BG)
        root.geometry("1180x740")
        root.minsize(950,650)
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
        head = tk.Frame(root,bg=BG)
        head.pack(fill="x",padx=22,pady=16)
        label(head,"NightGuard AI",21,MINT,True).pack(side="left")
        actions = tk.Frame(head,bg=BG)
        actions.pack(side="right")
        button(actions,"Calibrate",lambda:configure(self))
        button(actions,"Settings",self.settings)
        button(actions,"Demo Mode",lambda:self.start(True))
        button(actions,"Stop",self.stop)
        button(actions,"Start",self.start,True)
        sosbar = panel(root)
        sosbar.pack(fill="x",padx=20,pady=(0,5))
        self.emergency = EmergencyPanel(self,actions,sosbar)
        self.status = label(root,"",11,DIM,anchor="w")
        self.status.pack(fill="x",padx=24)
        cards = tk.Frame(root,bg=BG)
        cards.pack(fill="x",padx=16,pady=12)
        self.metrics = {}
        for i,name in enumerate(["COLLISION RISK","APPROX. TTC","SURFACE HAZARDS","DRIVING MODE"]):
            cards.columnconfigure(i,weight=1,uniform="metric")
            box = panel(cards)
            box.grid(row=0,column=i,sticky="ew",padx=5)
            label(box,name,9,DIM,True).pack(anchor="w",padx=15,pady=(11,1))
            value = label(box,"?",15,TEXT,True,anchor="w",width=1)
            value.pack(fill="x",padx=15,pady=(0,12))
            self.metrics[name] = value
        self.feeds = {}
        views = tk.Frame(root,bg=BG)
        views.pack(fill="both",expand=True,padx=16)
        views.rowconfigure(0,weight=1)
        for i,name in enumerate(["Driver","Road"]):
            views.columnconfigure(i,weight=1,uniform="view")
            box = panel(views)
            box.grid(row=0,column=i,sticky="nsew",padx=5)
            title = label(box,name,12,TEXT,True,anchor="w")
            title.pack(fill="x",padx=14,pady=9)
            line = label(box,"",11,DIM,anchor="w",width=1)
            line.pack(side="bottom",fill="x",padx=14,pady=10)
            canvas = tk.Canvas(box,bg="#070c14",highlightthickness=0,width=1,height=1)
            canvas.pack(fill="both",expand=True,padx=7)
            lighting = label(box,"Light sensor idle",10,MINT,anchor="w",width=1)
            lighting.pack(before=canvas,side="bottom",fill="x",padx=14)
            self.feeds[name] = title,canvas,line,lighting
        self.alert = label(root,"",14,MINT,True,anchor="w")
        self.alert.pack(fill="x",padx=23,pady=(12,5))
        self.gps = label(root,"",10,DIM,anchor="w")
        self.gps.pack(fill="x",padx=23)
        label(root,"STATIONARY PROTOTYPE   /   Pothole recall 33.7% on 40 images   ?   Speed breakers and debris unsupported   ?   Silence does not indicate a clear road.",
              10,GOLD,anchor="w").pack(fill="x",padx=23,pady=(6,15))
        root.protocol("WM_DELETE_WINDOW",self.close)
        self.message = "Ready   /   Select inputs in Settings or use Demo Mode"
        self.tick()
        if bench:
            threading.Thread(target=self.gpu,daemon=True).start()
            if "--night-bench" in sys.argv:
                self.road = str(ROOT/"night-road.mp4")
                self.lighting["Road"] = LightConfig("Enhanced low-light")
                root.after(300,self.start)
            else:
                root.after(300,lambda:self.start(True))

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
        win.title("NightGuard   /   Settings")
        win.columnconfigure(1,weight=1)
        inputs = []
        for i,(name,value,choices) in enumerate([
            ("Driver camera",self.driver,["Off","0","1","2","3"]),
            ("Road camera or file",self.road,["0","1","2","3",str(ROOT/"traffic-demo.mp4"),str(ROOT/"hazard-road.mp4"),str(ROOT/"night-road.mp4")]),
            ("Mode override",self.mode,["auto","highway","city","stationary"]),
            ("GPS simulation",self.sim,["Off","Highway","City","Stationary"])]):
            label(win,name).grid(row=i,column=0,sticky="w",padx=14,pady=6)
            entry = ttk.Combobox(win,values=choices,width=39,state="normal" if i<2 else "readonly")
            entry.set(value)
            entry.grid(row=i,column=1,padx=12)
            inputs.append(entry)
        def browse():
            path = filedialog.askopenfilename(parent=win)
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
        tk.Checkbutton(win,text="Mute alerts",variable=mute,bg=PANEL,fg=TEXT,selectcolor=BG).grid(row=8,column=0)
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
        msg = label(win,"Input changes apply on next Start. Demo uses hazard-road.mp4.",10,GOLD)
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
        def save():
            d,r,m,sim = [v.get().strip() for v in inputs]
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
            self.path = Corridor(*(s.get()/100 for s in scales))
            self.selector = Selection()
            if self.session:
                self.session.audio.mute = self.mute
                self.session.lighting = self.active_lighting()
            self.loadroads()
            win.destroy()
        tk.Button(win,text="Apply settings",command=save,bg=MINT,padx=15,pady=5).grid(row=11,column=1,pady=12)

    def active_lighting(self):
        choices = self.lighting.copy()
        if self.demo or getattr(self,"active_road","") in [str(ROOT/file) for file in
                ("hazard-road.mp4","traffic-demo.mp4","night-road.mp4","highway.mp4")]:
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
        road = str(ROOT/"hazard-road.mp4") if demo else self.road
        self.active_road = road
        self.active_driver = self.driver
        self.session = Session(self.driver,road,"city" if self.mode=="auto" else self.mode,self.path,self.mute,self.active_lighting())
        self.message = ("DEMO   /   hazard-road.mp4" if demo else "Session   /   "+str(road)[-42:])

    def stop(self):
        if self.session:
            self.session.stop.set()
        self.message = "Cameras stopped  /  SOS controls remain available"

    def close(self):
        if self.emergency.response.deadline is not None:
            self.emergency.popup.lift()
            return
        self.stop()
        if self.bridge:
            self.bridge.close()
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
        for name,(title,canvas,line,lighting) in self.feeds.items():
            d = s.latest.get(name,{}) if running else {}
            if now-d.get("stamp",now)>1.5:
                d = dict(info="Feed stalled")
            if (running and not d and not (name=="Driver" and self.active_driver=="Off")
                    and now-getattr(s,"started_at",now)>10):
                d = dict(info="Feed stalled")
            info = d.get("info","Connecting..." if running else "Idle")
            if running and name=="Driver" and self.active_driver=="Off" and not d:
                info = "Disabled"
            title.config(text=name.upper()+"    /    "+(f"{d['fps']:.1f} FPS" if "fps" in d else info))
            if name=="Road" and d.get("lane"):
                z = d.get("distance")
                info = f"{d['lane']} | " + (f"~{z:.1f} m" if z else "Range UNKNOWN") + " | " + info
                if d.get("side"):
                    alerts.append("Side approach")
            description = d.get("lighting","")
            lighting.config(text=description,fg=MINT if "Signal OK" in description else GOLD)
            line.config(text=info,fg=GOLD if "frame" not in d or d.get("alert") else DIM)
            if running and (info=="Feed stalled" or "offline" in info or "failed" in info or "unavailable" in info.lower() or info.startswith("Error:")):
                alerts.append(name+" monitoring limited")
                events.add(name+" / monitoring limited")
            if d.get("alert"):
                alerts.append(d["alert"])
                events.add(name+" / "+d["alert"])
            w,h = canvas.winfo_width(),canvas.winfo_height()
            key = d.get("stamp"),w,h,info
            if self.rendered.get(name)!=key and min(w,h)>4:
                self.rendered[name] = key
                canvas.delete("all")
                if "frame" in d:
                    im = Image.fromarray(d["frame"][:,:,::-1])
                    im.thumbnail((w,h),Image.Resampling.BILINEAR)
                    canvas.photo = ImageTk.PhotoImage(im)
                    canvas.create_image(w//2,h//2,image=canvas.photo)
                    if self.bench:
                        self.display[name].append(time.monotonic()-d["begin"])
                else:
                    canvas.create_text(w//2,h//2,text=info,fill=DIM,font=("Segoe UI",14))
        level = d.get("level","UNKNOWN")
        if level in ("HIGH","MODERATE"):
            alerts.insert(0,level+" approach risk")
            events.add("Collision risk "+level)
        for event in events-self.notices:
            if now-self.logtime.get(event,-100)>5:
                prefix = "Recorded / " if event.startswith(("Road","Collision")) and not self.active_road.isdecimal() else ""
                self.emergency.record(prefix+event)
                self.logtime[event] = now
        self.notices = events
        for metric,val in zip(self.metrics.values(),[level,f"~{d['ttc']:.1f} s" if d.get("ttc") else "UNKNOWN",
                          d.get("hazards","UNKNOWN"),mode.upper()+" / "+how]):
            metric.config(text=val,fg=RED if val=="HIGH" else GOLD if val=="MODERATE" else TEXT)
        self.alert.config(text="   |   ".join(alerts) or "No active warning",fg=RED if alerts else DIM)
        mem = self.proc.memory_info().rss/1048576
        self.status.config(text=f"{self.message}   /   {mem:.0f} MiB RAM"+("   /   MUTED" if self.mute else ""))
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
