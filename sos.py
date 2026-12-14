"""Local-only incident logic. No modem or network access from this module."""
from collections import deque
import ctypes as ct
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import secrets
import threading
import time
from gps_bridge import valid,number


class Blob(ct.Structure):
    _fields_ = [("size",ct.c_uint32),("ptr",ct.c_void_p)]


def protect(data,decode=False):
    buf = ct.create_string_buffer(data)
    src,out = Blob(len(data),ct.addressof(buf)),Blob()
    lib = ct.windll.crypt32
    fn = lib.CryptUnprotectData if decode else lib.CryptProtectData
    if not fn(ct.byref(src),None,None,None,None,1,ct.byref(out)):
        raise ct.WinError()
    try:
        return ct.string_at(out.ptr,out.size)
    finally:
        ct.windll.kernel32.LocalFree(ct.c_void_p(out.ptr))


def stamp(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec="seconds")


class Vault:
    def __init__(self,path=None):
        self.path = path or Path(os.environ["LOCALAPPDATA"])/"NightGuardAI"/"sos.dat"
        self.data = dict(contacts=[],shortcut="F8",india=False,events=[])
        if self.path.exists():
            data = json.loads(protect(self.path.read_bytes(),True))
            if (not isinstance(data,dict) or data.get("shortcut") not in {f"F{i}" for i in range(6,13)}
                    or type(data.get("limit",200)) is not int or not 1<=data.get("limit",200)<=1000
                    or type(data.get("india")) is not bool or type(data.get("record",True)) is not bool
                    or not isinstance(data.get("contacts"),list)
                    or contacts(",".join(data["contacts"]))!=data["contacts"]
                    or not isinstance(data.get("events"),list) or len(data["events"])>1000
                    or not all(isinstance(row,list) and len(row)==2 and
                               all(isinstance(item,str) for item in row) for row in data["events"])):
                raise ValueError("Invalid protected settings")
            self.data = data

    def save(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_bytes(protect(json.dumps(self.data).encode()))
        tmp.replace(self.path)

    def log(self,detail):
        if not self.data.get("record",True):
            return
        previous = self.data["events"]
        self.data["events"] = (self.data["events"]+[[stamp(time.time()),detail]])[-self.data.get("limit",200):]
        try:
            self.save()
        except OSError:
            self.data["events"] = previous
            raise

    def clear(self):
        previous = self.data["events"]
        self.data["events"] = []
        try:
            self.save()
        except OSError:
            self.data["events"] = previous
            raise


def contacts(raw):
    values = list(dict.fromkeys(s.strip() for s in raw.split(",") if s.strip()))
    if len(values)>3 or any(not re.fullmatch(r"\+?[1-9][0-9]{7,14}",s) for s in values):
        raise ValueError("Enter up to 3 phone numbers, 8-15 digits, optional leading +")
    return values


def message(now,fix,reason):
    text = f"VIGIL AI SOS: {reason}. Please check on me. {stamp(now)}."
    if not isinstance(fix,dict) or not number(fix.get("time")) or not valid(fix,fix["time"]) or not 0<=now-fix["time"]<=120:
        return text+" Location unavailable."
    return (text+f" Last location {stamp(fix['time'])}, accuracy +/-{math.ceil(fix['accuracy'])} m."
            +f" https://maps.google.com/?q={fix['lat']:.6f},{fix['lon']:.6f}")


class Fusion:
    """Heuristic, not a crash determination. Times in seconds, SI units."""
    def __init__(self):
        self.window = deque(maxlen=100)
        self.speeds = deque(maxlen=16)
        self.last = None
        self.last_impact = -math.inf
        self.last_spin = -math.inf
        self.last_severe = -math.inf

    def add(self,row):
        if not isinstance(row,list) or len(row)!=7 or not all(number(v) for v in row):
            self.__init__()
            return
        t,*axes = row
        if self.last is not None and not 0<t-self.last<=.4:
            self.__init__()
        if max(map(abs,axes))>500:
            self.__init__()
            return
        self.last = t
        self.window.append((t,tuple(axes[:3]),tuple(axes[3:])))
        while self.window and t-self.window[0][0]>.55:
            self.window.popleft()
        impacts = {a for _,a,g in self.window if math.hypot(*a)>=25}
        turns = {g for _,a,g in self.window if math.hypot(*g)>=2.1}
        if len(impacts)>=2:
            self.last_impact = t
        if len(turns)>=2:
            self.last_spin = t
        if sum(math.hypot(*a)>=38 for a in impacts)>=3 and sum(
                math.hypot(*g)>=3.8 for g in turns)>=3:
            self.last_severe = t

    def suspect(self,now,fix):
        if self.last is None or not -.3<=now-self.last<.6:
            return False
        if valid(fix,now) and fix["accuracy"]<=12 and fix.get("speed") is not None:
            if not self.speeds or fix["time"]>self.speeds[-1][0]:
                self.speeds.append((fix["time"],fix["speed"]))
        if now-self.last_severe<.65:
            return True
        if not self.speeds or now-self.last_impact>3:
            return False
        t,v = self.speeds[-1]
        falling = any(.25<=t-u<=3 and old-v>=7 and (old-v)/(t-u)>4
                      for u,old in self.speeds)
        return (falling and abs(self.last_impact-t)<2.5 and now-t<3
                and (abs(self.last_spin-self.last_impact)<1 or v<2))


class Link:
    """One signed, single-use job. Never replay after a lost response."""
    def __init__(self):
        self.lock = threading.Lock()
        self.last = self.sensor = -math.inf
        self.generation = 0
        self.seen = deque(maxlen=300)
        self.fusion = Fusion()
        self.fix = None
        self.enabled = False
        self.call = False
        self.trigger = -math.inf
        self.last_sms = self.last_call = -math.inf
        self.direct = self.rotating = False
        self.cell = "unknown"
        self.messages = {}
        self.confirmed = deque(maxlen=64)
        self.job = None
        self.report = None
        self.assigned = None

    def online(self,now):
        return 0<=now-self.last<3

    def exchange(self,p,now):
        with self.lock:
            if (not isinstance(p,dict) or not number(p.get("time")) or abs(now-p["time"])>2
                    or not isinstance(p.get("nonce"),str) or not 12<=len(p["nonce"])<=64
                    or p["nonce"] in self.seen):
                raise ValueError
            samples = p.get("samples",[])
            if not isinstance(samples,list) or len(samples)>60:
                raise ValueError
            self.seen.append(p["nonce"])
            if not self.online(now):
                self.generation += 1
                self.fusion = Fusion()
                self.trigger = -math.inf
                self.fix = None
                if self.job:
                    self.job = None
                    self.report = "Phone disconnected; no request sent; delivery unknown"
            self.last = now
            self.enabled = p.get("sms") is True
            self.call = p.get("dial") is True
            self.direct = p.get("direct") is True
            self.cell = p.get("cell") if p.get("cell") in ("radio off","SIM absent","operator seen") else "unknown"
            self.messages = {k:v for k,v in self.messages.items() if now-v[0]<3600}
            receipt = p.get("receipt")
            if isinstance(receipt,dict) and isinstance(receipt.get("id"),str) and receipt["id"] in self.messages:
                key,state = receipt["id"],receipt.get("state")
                ts,prior = self.messages[key]
                if prior not in ("failed","delivered") and state in ("sent","delivered","failed") and state!=prior:
                    self.messages[key] = ts,state
                    self.confirmed.append("SMS "+key[-6:]+" / phone owner reports "+state)
            fix = p.get("fix")
            if valid(fix,now) and (not self.fix or fix["time"]>=self.fix["time"]):
                self.fix = fix
            for row in samples:
                if isinstance(row,list) and row and number(row[0]) and -.3<=now-row[0]<=1:
                    self.fusion.add(row)
            self.rotating = any(now-t<.4 and math.hypot(*g)>.45 for t,a,g in self.fusion.window)
            self.sensor = self.fusion.last if self.fusion.last is not None else -math.inf
            if self.fusion.suspect(now,self.fix):
                self.trigger = now
            ack = p.get("ack")
            if (self.assigned and isinstance(ack,dict) and ack.get("id")==self.assigned
                    and ack.get("result") in ("SMS requested; delivery unknown",
                    "SMS failed or unavailable","Dialer requested; call unknown",
                    "Dialer unavailable","Contact call unavailable","Contact call requested; connection unknown","Partial failure; delivery unknown")):
                self.report = ack["result"]
                self.assigned = None
            job,self.job = self.job,None
            if job:
                kind = job["kind"]
                permitted = {"sms":self.enabled, "dial":self.call, "direct":self.direct}
                if not permitted.get(kind) or (kind!="dial" and self.cell in ("radio off","SIM absent")):
                    self.report = "Phone capability unavailable; no request sent"
                    return None
            if job and now<=job["expires"]:
                self.assigned = job["id"]
                if job["kind"]=="sms":
                    self.messages[self.assigned] = now,"requested"
                return job
            return None

    def queue(self,kind,numbers,body,now):
        with self.lock:
            if not self.online(now):
                return "Phone disconnected; no request sent"
            if not numbers:
                return "No contacts; no request sent"
            if kind=="sms" and (len(numbers)>3 or len(set(numbers))!=len(numbers)
                    or any(not re.fullmatch(r"\+?[1-9][0-9]{7,14}",n) for n in numbers)):
                return "Invalid SMS contacts; no request sent"
            if kind=="direct" and (len(numbers)!=1 or not re.fullmatch(r"\+?[1-9][0-9]{7,14}",numbers[0])):
                return "Emergency calls require the dialer"
            if kind!="dial" and self.cell in ("radio off","SIM absent"):
                return "Cellular unavailable; use a working phone"
            if not {"sms":self.enabled,"dial":self.call,"direct":self.direct}.get(kind,False):
                return "Phone permission or capability unavailable"
            if kind=="sms" and now-self.last_sms<10:
                return "Duplicate SMS request suppressed"
            if kind!="sms" and now-self.last_call<15:
                return "Duplicate call suppressed"
            if self.job or self.assigned:
                return "Phone busy; no additional request"
            if kind=="sms":
                self.last_sms = now
            else:
                self.last_call = now
            self.report = None
            self.job = dict(id=secrets.token_hex(12),kind=kind,numbers=numbers,
                            body=body,expires=now+4)
            self.last_id = self.job["id"]
            return "Waiting for phone"

    def outcome(self):
        with self.lock:
            value,self.report = self.report,None
            return value

    def abandon(self):
        with self.lock:
            unsent = self.job is not None
            self.job = self.assigned = None
            return unsent


class Response:
    def __init__(self,log):
        self.log = log
        self.deadline = self.timeout = None
        self.quiet = 0
        self.status = "Standby"
        self.reference = ""
        self.simulated = True
        self.pending = None

    def set(self,status):
        self.status = status
        self.log(status)

    def start(self,clock,demo):
        if self.deadline is None and self.timeout is None and clock>=self.quiet:
            self.simulated = demo
            self.deadline = clock+15
            self.set(("SIMULATION " if demo else "")+"Suspected crash")

    def cancel(self,clock):
        if self.deadline is not None:
            self.deadline = None
            self.quiet = clock+30
            self.set(("SIMULATION " if self.simulated else "")+"Cancelled before dispatch")

    def send(self,clock,now,link,numbers,reason,demo,kind="sms"):
        if self.timeout is not None:
            return
        self.deadline = None
        self.quiet = clock+45
        if demo:
            self.set("SIMULATION complete; no communication")
            return
        if not link:
            self.set("Phone disconnected; no request sent")
            return
        text = message(now,link.fix,reason) if kind=="sms" else ""
        outcome = link.queue(kind,numbers,text,now)
        if outcome=="Waiting for phone":
            self.timeout = clock+20
            self.pending = link
            self.reference = "SMS "+link.last_id[-6:]+" / " if kind=="sms" else ""
        self.set(reason+" / "+outcome+(" / GPS unavailable" if "Location unavailable" in text else ""))

    def tick(self,clock,now,link,numbers,demo):
        if self.deadline is not None and clock>=self.deadline:
            if demo and not self.simulated:
                self.deadline = None
                self.set("Live response disarmed; no request sent")
            else:
                self.send(clock,now,link,numbers,"possible crash",self.simulated)
        if self.timeout is not None:
            result = self.pending.outcome()
            if result or demo or clock>=self.timeout or link is not self.pending or not self.pending.online(now):
                unsent = self.pending.abandon()
                if not result and unsent:
                    result = "Cancelled locally; no request sent"
                self.pending = self.timeout = None
                self.set(self.reference+(result or "No phone confirmation; delivery unknown"))
