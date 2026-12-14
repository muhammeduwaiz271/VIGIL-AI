"""Desktop-only emergency controls. Live communication defaults off."""
import math
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox
import winsound
from desktop_core import emergency_audio,sound_lock
from sos import Vault,Response,contacts

BG = "#181818"
FG = "#f5f5f5"
RED = "#E53935"


def action(parent,text,command,red=False):
    b = tk.Button(parent,text=text,command=command,bg=RED if red else "#303030",
                  fg=FG,font=("Segoe UI",10,"bold"),relief="flat",padx=12,pady=6)
    b.pack(side="left",padx=4)
    return b


def note(parent,text):
    w = tk.Label(parent,text=text,bg=BG,fg=FG,font=("Segoe UI",10),justify="left")
    w.pack(anchor="w",padx=14,pady=5)
    return w


def siren():
    with sound_lock:
        try:
            from signals_audio import pcm
            winsound.PlaySound(pcm("SOS",80,False),winsound.SND_MEMORY)
        except RuntimeError:
            winsound.MessageBeep()


class EmergencyPanel:
    def __init__(self,app,parent,bar):
        self.app = app
        self.root = app.root
        self.live = self.auto = False
        self.failure = ""
        self.window = None
        self.popup = None
        self.last_trigger = -math.inf
        self.last_tone = 0
        self.alarm_until = 0
        self.bound = None
        self.armed_link = None
        self.armed_generation = None
        self.vault = None
        try:
            if not app.bench:
                self.vault = Vault()
        except Exception:
            self.failure = "Protected records unavailable"
        self.config = self.vault.data if self.vault else dict(contacts=[],shortcut="F8",india=False,events=[])
        self.response = Response(self.record)
        self.button = action(parent,"SOS",self.manual,True)
        action(bar,"SOS setup",self.setup)
        self.readiness = tk.Label(bar,width=1,bg=BG,fg="#f7c68b",font=("Segoe UI",10),anchor="w")
        self.readiness.pack(fill="x",expand=True,padx=7)
        self.bind()
        self.root.bind_all("<Escape>",lambda _:self.cancel(),add="+")
        self.tick()

    def link(self):
        return self.app.bridge.sos if self.app.bridge else None

    def record(self,text):
        if self.vault:
            try:
                self.vault.log(text)
            except OSError:
                self.failure = "Record write failed"

    def bind(self):
        if self.bound:
            self.root.unbind_all(self.bound)
        self.bound = "<"+self.config["shortcut"]+">"
        self.root.bind_all(self.bound,lambda _:self.manual())
        self.button.config(text=" SOS   "+self.config["shortcut"]+" ")

    def simulated_source(self):
        playback = (self.app.session is not None and not self.app.session.stop.is_set()
                    and not self.app.active_road.isdecimal())
        return self.app.bench or self.app.demo or self.app.sim!="Off" or playback

    def demo(self):
        return (not self.live or self.simulated_source()
                or self.link() is not self.armed_link or not self.link()
                or self.link().generation!=self.armed_generation or not self.link().online(time.time()))

    def manual(self):
        if self.response.deadline is not None:
            self.popup.lift()
            return
        self.setup()

    def cancel(self):
        self.response.cancel(time.monotonic())
        if self.popup:
            self.popup.destroy()
            self.popup = None
        if self.window and self.window.winfo_exists():
            self.window.destroy()

    def disarm(self):
        self.live = self.auto = False
        self.armed_link = None
        if self.window and self.window.winfo_exists():
            self.window.destroy()
        self.response.tick(time.monotonic(),time.time(),self.link(),[],True)

    def setup(self):
        if self.response.deadline is not None:
            self.popup.lift()
            return
        if self.window and self.window.winfo_exists():
            self.window.lift()
            return
        win = self.window = tk.Toplevel(self.root,bg=BG)
        win.title("VIGIL AI | Emergency response")
        win.transient(self.root)
        note(win,"EMERGENCY RESPONSE    /    Esc closes or cancels a countdown")
        self.detail = note(win,"")
        self.detail.config(wraplength=530)
        row = tk.Frame(win,bg=BG)
        row.pack(padx=10,pady=5)
        action(row,"SOS now",lambda:self.dispatch("sms"),True)
        action(row,"Dial 112" if self.config["india"] else "Dial first contact",lambda:self.dispatch("dial"))
        action(row,"Call contact",lambda:self.dispatch("direct"))
        action(row,"Cancel",self.cancel)
        note(win,"Trusted SMS contacts, comma separated (up to 3, include country codes)")
        nums = tk.Entry(win,width=57,show="*")
        nums.insert(0,", ".join(self.config["contacts"]))
        nums.pack(padx=14,anchor="w")
        tk.Button(win,text="Show / hide numbers",command=lambda:nums.config(
            show="" if nums.cget("show") else "*")).pack(padx=14,anchor="w")
        note(win,"Dashboard shortcut (opens SOS controls)")
        shortcut = ttk.Combobox(win,state="readonly",values=["F6","F7","F8","F9","F10","F11","F12"])
        shortcut.set(self.config["shortcut"])
        shortcut.pack(padx=14,anchor="w")
        india = tk.BooleanVar(value=self.config["india"])
        live = tk.BooleanVar(value=self.live)
        auto = tk.BooleanVar(value=self.auto)
        for text,var in [("India 112 dialer instead of first contact (never automatically called)",india),
                         ("Arm phone requests for this USB session (real SMS may incur charges)",live),
                         ("Enable automatic suspected-crash countdown for this session",auto)]:
            tk.Checkbutton(win,text=text,variable=var,bg=BG,fg=FG,selectcolor="#181818").pack(anchor="w",padx=12)
        note(win,"Save before activating. Test countdown always simulates.\nLive SMS cannot be recalled. If disconnected, use a phone directly.")
        def save():
            try:
                numbers = contacts(nums.get())
                link = self.link()
                if live.get() and (not link or not link.online(time.time()) or self.app.bench
                                  or self.simulated_source()):
                    raise ValueError("Connect the companion and disable Demo and GPS simulation.")
                if live.get() and auto.get() and (not numbers or not link.enabled):
                    raise ValueError("Automatic live SOS requires contacts and SMS-enabled companion.")
                if not self.vault:
                    raise ValueError("Local protection unavailable. Live activation disabled.")
                old = self.config.copy()
                self.config.update(contacts=numbers,shortcut=shortcut.get(),india=india.get())
                try:
                    self.vault.save()
                except OSError:
                    self.config.update(old)
                    raise
                self.live,self.auto = live.get(),auto.get()
                self.armed_link = link
                self.armed_generation = link.generation if link else None
                self.last_trigger = time.time()
                self.bind()
                win.destroy()
            except (ValueError,OSError) as e:
                messagebox.showerror("SOS setup",str(e),parent=win)
        controls = tk.Frame(win,bg=BG)
        controls.pack(pady=12)
        action(controls,"Save",save)
        action(controls,"Test countdown",lambda:self.begin(True))
        action(controls,"Event history",self.history)

    def history(self):
        win = tk.Toplevel(self.root,bg=BG)
        win.title("Event history | UTC")
        records = tk.Listbox(win,width=83,height=14,bg=BG,fg=FG)
        records.pack(padx=12,pady=12)
        for when,text in reversed(self.config["events"]):
            records.insert("end",when+"   "+text)
        def clear():
            if self.vault and messagebox.askyesno("Delete events","Delete all local event records and the saved road clip?",parent=win):
                try:
                    self.vault.clear()
                    self.app.incidents.clear()
                except OSError:
                    messagebox.showerror("History","Deletion incomplete. Check the event list and road clip again.",parent=win)
                    return
                records.delete(0,"end")
        tk.Button(win,text="Delete all events",command=clear).pack(pady=8)
        tk.Button(win,text="Review latest road clip",command=lambda:self.app.incidents.review(win)).pack(pady=7)

    def begin(self,demo):
        r = self.response
        if r.deadline is not None or r.timeout is not None:
            return
        if demo:
            r.quiet = 0
        r.start(time.monotonic(),demo)
        if r.deadline is None:
            return
        if self.window and self.window.winfo_exists():
            self.window.destroy()
        win = self.popup = tk.Toplevel(self.root,bg=BG)
        win.title("Possible impact | Cancel with Esc")
        win.attributes("-topmost",True)
        win.protocol("WM_DELETE_WINDOW",self.cancel)
        note(win,"SIMULATION  /  No SMS or calls" if demo else "SUSPECTED CRASH  /  SMS countdown")
        self.timer = note(win,"15 seconds")
        self.timer.config(font=("Segoe UI",28,"bold"),fg="#ff727e")
        row = tk.Frame(win,bg=BG)
        row.pack(padx=14,pady=15)
        action(row,"Cancel  (Esc)",self.cancel)
        action(row,"SOS now",lambda:self.dispatch("sms"),True)
        win.update_idletasks()
        r.deadline = time.monotonic()+15

    def dispatch(self,kind):
        r = self.response
        now = time.monotonic()
        if r.timeout is not None:
            return
        demo = self.demo() or (r.deadline is not None and r.simulated)
        nums = self.config["contacts"]
        if kind=="direct":
            nums = nums[:1]
        if kind=="dial":
            nums = ["112"] if self.config["india"] else nums[:1]
        r.send(now,time.time(),self.link(),nums,"manual SOS" if kind=="sms" else "manual dialer",demo,kind)
        self.alarm_until = now+1
        if self.popup:
            self.popup.destroy()
            self.popup = None

    def tick(self):
        wall,now = time.time(),time.monotonic()
        link = self.link()
        online = link and link.online(wall)
        sensors = online and -.3<=wall-link.sensor<.6
        r = self.response
        if self.live and self.demo():
            self.live = False
            self.armed_link = None
            if r.deadline is None and r.timeout is None:
                r.set("Disarmed; reconnect and re-arm for live use")
        if self.auto and online and link.trigger>self.last_trigger and wall-link.trigger<1:
            self.last_trigger = link.trigger
            self.begin(self.demo())
        r.tick(now,wall,link,self.config["contacts"],self.demo())
        if online and link.confirmed:
            r.set(link.confirmed.popleft())
        if r.deadline is not None:
            self.timer.config(text=f"{max(0,math.ceil(r.deadline-now))} seconds")
        elif self.popup:
            self.popup.destroy()
            self.popup = None
        if r.deadline is not None or now<self.alarm_until:
            emergency_audio.set()
            if now-self.last_tone>=1 and not self.app.bench:
                self.last_tone = now
                threading.Thread(target=siren,daemon=True).start()
        else:
            emergency_audio.clear()
        mode = "SIM" if self.demo() else "LIVE"
        phone = ("Phone SMS on" if link.enabled else "SMS off") if online else "Phone offline"
        state = (f"{mode}  |  {phone}  |  IMU {'active' if sensors else 'missing'}  |  "
                 f"{len(self.config['contacts'])} contacts  |  Auto {'on' if self.auto else 'off'}")
        if link and link.fix and 0<=wall-link.fix["time"]<=120:
            gps = f"GPS age {max(0,int(wall-link.fix['time']))}s"
        else:
            gps = "No SOS fix"
        network = link.cell if online else "offline"
        if network in ("radio off","SIM absent"):
            state += " / "+network
        if online and gps=="No SOS fix":
            state += " / No GPS"
        self.readiness.config(text=state+"  |  "+r.status+("  /  "+self.failure if self.failure else ""))
        if self.window and self.window.winfo_exists():
            self.detail.config(text=state+"\n"+gps+" / Cellular "+network+" / "+("Dialer enabled" if online and link.call else "Dialer off")+"\n"+r.status)
        self.root.after(100,self.tick)
