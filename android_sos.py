"""Optional Android Termux companion. Read SOS.md. No remote command execution."""
import argparse
from collections import deque
import getpass
import hashlib
import hmac
import json
import math
import re
import secrets
import shutil
import subprocess
import threading
import time
import urllib.request

URL = "http://127.0.0.1:8765/sos"
samples = deque(maxlen=50)
fix = None


def vectors(payload,accel,gyro):
    def match(name):
        keys = [k for k in payload if name.lower() in k.lower() and "uncalibrated" not in k.lower()]
        if not keys:
            return None
        return payload[min(keys,key=len)]["values"][:3]
    a,g = match(accel),match(gyro)
    if not a or not g or len(a)!=3 or len(g)!=3:
        return None
    return a+g


def sensors(args):
    try:
        proc = subprocess.Popen(["termux-sensor","-s",args.accel+","+args.gyro,"-d","40"],
                                 stdout=subprocess.PIPE,text=True)
        buf = ""
        previous = None
        for line in proc.stdout:
            buf += line
            if len(buf)>65536:
                break
            try:
                data = json.loads(buf)
            except ValueError:
                continue
            buf = ""
            row = vectors(data,args.accel,args.gyro)
            if row and row!=previous:
                samples.append([time.time(),*row])
                previous = row
    except (OSError,KeyError,TypeError,ValueError):
        pass
    print("Motion unavailable. Check termux-sensor -l and permissions.")


def location():
    global fix
    while True:
        try:
            data = json.loads(subprocess.check_output(
                ["termux-location","-p","gps","-r","once"],timeout=12))
            if data["provider"]=="gps" and 0<=data["elapsedMs"]<=5000:
                fix = dict(time=time.time()-data["elapsedMs"]/1000,
                           lat=data["latitude"],lon=data["longitude"],accuracy=data["accuracy"],
                           speed=data.get("speed"),heading=data.get("bearing") if data.get("speed",0)>1 else None)
        except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
            pass
        time.sleep(.5)


service,checked = "unknown",0
confirmations = deque()


def network():
    global service,checked
    while True:
        state = "unknown"
        try:
            if subprocess.check_output(["settings","get","global","airplane_mode_on"],
                    timeout=2,stderr=subprocess.DEVNULL,text=True).strip()=="1":
                state = "radio off"
        except (OSError,subprocess.SubprocessError):
            pass
        if state=="unknown":
            try:
                info = json.loads(subprocess.check_output(["termux-telephony-deviceinfo"],
                                                           timeout=3,stderr=subprocess.DEVNULL))
                if str(info.get("sim_state","")).upper() in ("ABSENT","SIM_STATE_ABSENT"):
                    state = "SIM absent"
                elif info.get("network_operator"):
                    state = "operator seen"
            except (OSError,ValueError,AttributeError,subprocess.SubprocessError):
                pass
        service,checked = state,time.monotonic()
        time.sleep(4)


def cell():
    return service if time.monotonic()-checked<10 else "unknown"


def receipts():
    while True:
        try:
            tokens = input().split()
        except EOFError:
            return
        if len(tokens)==2 and tokens[1] in ("sent","delivered","failed"):
            confirmations.append(dict(id=tokens[0],state=tokens[1]))


def perform(job,sms,dial,runner,allow=None):
    if job["kind"]=="direct":
        if (not allow or not re.fullmatch(r"\+?[1-9][0-9]{7,14}",allow)
                or job["numbers"]!=[allow] or cell() in ("radio off","SIM absent")):
            return "Contact call unavailable"
        try:
            r = runner(["termux-telephony-call",allow],timeout=6,capture_output=True,text=True)
            if r.returncode==0 and not r.stderr.strip() and "error" not in r.stdout.lower():
                return "Contact call requested; connection unknown"
        except (OSError,subprocess.SubprocessError):
            pass
        return "Contact call unavailable"
    nums = job["numbers"]
    if job["kind"]=="dial":
        if dial and len(nums)==1 and (nums[0]=="112" or re.fullmatch(r"\+?[1-9]\d{7,14}",nums[0])):
            try:
                r = runner(["am","start","-a","android.intent.action.DIAL","-d","tel:"+nums[0]],
                           timeout=6,capture_output=True,text=True)
                if r.returncode==0 and "Error" not in r.stderr+r.stdout:
                    return "Dialer requested; call unknown"
            except (OSError,subprocess.SubprocessError):
                pass
        return "Dialer unavailable"
    if (cell() in ("radio off","SIM absent") or not sms or job["kind"]!="sms" or not 1<=len(nums)<=3 or
            not all(re.fullmatch(r"\+?[1-9][0-9]{7,14}",n) for n in nums)):
        return "SMS failed or unavailable"
    requests = 0
    for num in nums:
        try:
            r = runner(["termux-sms-send","-n",num],input=job["body"],
                       text=True,capture_output=True,timeout=5)
            if r.returncode==0 and not r.stderr.strip() and "error" not in r.stdout.lower():
                requests += 1
        except (OSError,subprocess.SubprocessError):
            pass
    if requests==len(nums):
        return "SMS requested; delivery unknown"
    return "Partial failure; delivery unknown" if requests else "SMS failed or unavailable"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--enable-sms",action="store_true")
    p.add_argument("--enable-dialer",action="store_true")
    p.add_argument("--allow-contact-call",action="store_true")
    p.add_argument("--confirm-reports",action="store_true")
    p.add_argument("--accel",default="accelerometer")
    p.add_argument("--gyro",default="gyroscope")
    args = p.parse_args()
    key = getpass.getpass("VIGIL AI USB session key: ").strip().encode()
    if not re.fullmatch(b"[0-9a-f]{32}",key):
        raise SystemExit("Invalid key format")
    sms = args.enable_sms and bool(shutil.which("termux-sms-send"))
    dial = args.enable_dialer and bool(shutil.which("am"))
    allow = None
    if args.allow_contact_call and shutil.which("termux-telephony-call"):
        allow = getpass.getpass("Exact trusted private contact for direct calling: ").strip()
        if not re.fullmatch(r"\+?[1-9][0-9]{7,14}",allow):
            raise SystemExit("Invalid private contact")
    if args.confirm_reports:
        threading.Thread(target=receipts,daemon=True).start()
    threading.Thread(target=network,daemon=True).start()
    print("SMS requests enabled:",sms,"Dialer enabled:",dial)
    threading.Thread(target=sensors,args=(args,),daemon=True).start()
    threading.Thread(target=location,daemon=True).start()
    class LoopbackOnly(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args):
            raise ValueError("Unexpected redirect")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),LoopbackOnly())
    ack = None
    handled = set()
    receipt = None
    connected = False
    while True:
        batch = [samples.popleft() for _ in range(min(40,len(samples)))]
        nonce = secrets.token_hex(12)
        if receipt is None and confirmations:
            receipt = confirmations.popleft()
        raw = json.dumps(dict(cell=cell(),direct=bool(allow),receipt=receipt,time=time.time(),nonce=nonce,samples=batch,fix=fix,
                              sms=sms,dial=dial,ack=ack)).encode()
        sign = hmac.digest(key,b"phone"+raw,"sha256").hex()
        try:
            req = urllib.request.Request(URL,data=raw,headers={"X-Signature":sign})
            with opener.open(req,timeout=2) as res:
                body = res.read(8192)
                expected = hmac.digest(key,b"desktop"+nonce.encode()+body,"sha256").hex()
                if not hmac.compare_digest(expected,res.headers.get("X-Signature","")):
                    raise ValueError
            if not connected:
                print("USB connected")
            connected = True
            ack = receipt = None
            job = json.loads(body)
            if job and job["id"] not in handled and time.time()<=job["expires"]:
                handled.add(job["id"])
                ack = dict(id=job["id"],result=perform(job,sms,dial,subprocess.run,allow))
                print(ack["result"])
                if args.confirm_reports and job["kind"]=="sms":
                    print("Only if independently confirmed for all contacts, enter",
                          job["id"],"followed by sent, delivered or failed")
        except (OSError,ValueError,KeyError):
            if connected:
                print("USB lost. Check key, clock and forwarding.")
            connected = False
            time.sleep(.7)
        time.sleep(.2)


if __name__=="__main__":
    main()
