"""Optional USB-loopback phone bridge and offline road classification."""
import hmac
import json
import math
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8765
HOST = f"127.0.0.1:{PORT}"
ROOT = Path(__file__).resolve().parent


def number(v):
    return type(v) in (int,float) and math.isfinite(v)


def valid(d, now):
    return (isinstance(d,dict) and
            all(number(d.get(k)) for k in ("lat","lon","time","accuracy")) and
            abs(d["lat"])<=90 and abs(d["lon"])<=180 and
            -1<=now-d["time"]<=5 and 0<d["accuracy"]<=20 and
            (d.get("speed") is None or number(d["speed"]) and 0<=d["speed"]<=100) and
            (d.get("heading") is None or number(d["heading"]) and 0<=d["heading"]<360))


class Bridge:
    def __init__(self, port=PORT):
        self.key = secrets.token_hex(16)
        self.fix_lock = threading.Lock()
        self.newest = -math.inf
        self.fix = None
        from sos import Link
        self.sos = Link()
        owner = self
        class Handler(BaseHTTPRequestHandler):
            timeout = 3

            def log_message(self,*args):
                pass

            def send(self, code, body=b""):
                self.send_response(code)
                self.send_header("Cache-Control","no-store")
                self.send_header("Content-Type","text/html; charset=utf-8")
                self.send_header("Content-Security-Policy",
                                 "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.headers.get("Host")!=owner.host or self.path!="/":
                    return self.send(403)
                self.send(200,(ROOT/"phone.html").read_bytes())

            def emergency(self):
                if self.headers.get("Host")!=owner.host or self.headers.get("Origin"):
                    return self.send(403)
                try:
                    size = int(self.headers["Content-Length"])
                    if not 0<size<=16384:
                        raise ValueError
                    raw = self.rfile.read(size)
                    sig = hmac.digest(owner.key.encode(),b"phone"+raw,"sha256").hex()
                    if not hmac.compare_digest(sig,self.headers.get("X-Signature","")):
                        return self.send(403)
                    p = json.loads(raw)
                    job = owner.sos.exchange(p,time.time())
                    if valid(p.get("fix"),time.time()):
                        owner.accept(p["fix"])
                    body = json.dumps(job).encode()
                    response = hmac.digest(owner.key.encode(),b"desktop"+p["nonce"].encode()+body,"sha256")
                except (ValueError,TypeError,OverflowError,RecursionError):
                    return self.send(422)
                self.send_response(200)
                self.send_header("Cache-Control","no-store")
                self.send_header("X-Signature",response.hex())
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                if self.path=="/sos":
                    return self.emergency()
                if (self.headers.get("Host")!=owner.host or self.path!="/fix"
                        or self.headers.get("Origin")!="http://"+owner.host
                        or not hmac.compare_digest(self.headers.get("X-Key","").encode(),owner.key.encode())):
                    return self.send(403)
                try:
                    size = int(self.headers["Content-Length"])
                    if not 0<size<=1024:
                        raise ValueError
                    fix = json.loads(self.rfile.read(size))
                    if fix is not None and not valid(fix,time.time()):
                        raise ValueError
                    if not owner.accept(fix):
                        return self.send(409)
                except (ValueError,TypeError,OverflowError):
                    owner.fix = None
                    return self.send(422)
                self.send(204)
        self.server = ThreadingHTTPServer(("127.0.0.1",port),Handler)
        self.host = "127.0.0.1:"+str(self.server.server_port)
        threading.Thread(target=self.server.serve_forever,daemon=True).start()

    def accept(self,fix):
        with self.fix_lock:
            if fix is not None:
                if fix["time"]<=self.newest:
                    return False
                self.newest = fix["time"]
            self.fix = fix
            return True

    def close(self):
        self.sos.abandon()
        self.server.shutdown()
        self.server.server_close()
        self.fix = None


def road_type(fix,roads):
    # Small local GeoJSON LineString extracts only. Distances in a local plane.
    candidates = set()
    for kind,points in roads:
        sx = 111320*math.cos(math.radians(fix["lat"]))
        def xy(p):
            return ((p[0]-fix["lon"])*sx,(p[1]-fix["lat"])*111320)
        for a,b in zip(points,points[1:]):
            x,y = xy(a)
            u,v = xy(b)
            dx,dy = u-x,v-y
            if not dx and not dy:
                continue
            f = max(0,min(1,-(x*dx+y*dy)/(dx*dx+dy*dy)))
            if math.hypot(x+dx*f,y+dy*f)>fix["accuracy"]+5:
                continue
            heading = fix.get("heading")
            if heading is not None and (fix.get("speed") or 0)>2:
                angle = math.degrees(math.atan2(dx,dy))
                if abs((angle-heading+90)%180-90)>35:
                    continue
            candidates.add(kind)
    return next(iter(candidates)) if len(candidates)==1 else None


def read_map(path):
    if not path.is_file():
        return []
    if isinstance(path,Path) and path.stat().st_size>2_000_000:
        raise ValueError("Use a smaller local road extract")
    raw = path.read_text(encoding="utf8")
    if len(raw)>2_000_000:
        raise ValueError("Use a smaller local road extract")
    roads = []
    for feature in json.loads(raw)["features"]:
        g = feature["geometry"]
        if g["type"]!="LineString":
            continue
        kind = feature["properties"].get("highway")
        if not kind:
            continue
        category = ("highway" if kind in ("motorway","trunk") else
                    "city" if kind in ("residential","living_street","tertiary","secondary","primary","unclassified") else "unknown")
        points = g["coordinates"]
        if not isinstance(points,list) or not all(isinstance(p,list) for p in points):
            raise ValueError("Invalid road geometry")
        if len(points)<2 or not all(len(p)>=2 and number(p[0]) and number(p[1])
                                    and abs(p[0])<=180 and abs(p[1])<=90 for p in points):
            raise ValueError("Bad map coordinates")
        roads.append((category,points))
    return roads


class Selection:
    def __init__(self):
        self.since = None
        self.mode = None
        self.last = None

    def choose(self,manual,fix,kind,now):
        if manual!="auto":
            self.__init__()
            return manual,"manual"
        if not valid(fix,now) or fix.get("speed") is None or fix["accuracy"]>12:
            self.__init__()
            return "city","fallback"
        speed = fix["speed"]
        candidate = ("stationary" if speed<=.45 else
                     kind if kind in ("city","highway") and speed>=1 else None)
        ts = fix["time"]
        if (not candidate or candidate!=self.mode or self.last is None
                or ts-self.last>5 or ts<self.last):
            self.since = ts
        self.mode,self.last = candidate,ts
        if candidate and ts-self.since >= (8 if candidate=="stationary" else 3):
            return candidate,"auto"
        return "city","fallback"
