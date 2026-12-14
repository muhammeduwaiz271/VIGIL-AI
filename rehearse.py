import time
from dashboard import tk,Dashboard
from audit_isolation import isolated
from theater import open_center
from unittest.mock import patch
from scenes import GUIDE
import sys

def run():
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a)
    with isolated(),patch("sos_ui.siren"),patch("socket.socket",side_effect=AssertionError("blocked")):
        app=Dashboard(root)
        app.driver="Off" if "--off" in sys.argv else "0"
        open_center(app,True)
        p=app.theater
        p.audio.silent=True
        if "--fast" in sys.argv:p.speed=2
        seen=[]
        start=time.monotonic()
        while time.monotonic()-start<320:
            root.update()
            if errors:raise errors[0][1]
            if p.camera:p.camera.audio.silent=True
            if not seen or p.key!=seen[-1]:
                print(round(time.monotonic()-start,1),p.key,flush=True)
                seen.append(p.key)
            assert not p.failed,p.status["text"]
            if p.key=="summary" and p.paused:break
            time.sleep(.01)
        print(seen,p.counts,p.logs,round(time.monotonic()-start,1),flush=True)
        assert seen==GUIDE and p.paused and any("SMS request simulated" in s for s in p.logs)
        assert app.bridge is None
        p.close()
        app.close()
if __name__=="__main__":run()
