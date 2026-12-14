"""Playback matrix in an isolated desktop session, no transport or alarms."""
import time
from unittest.mock import patch
from dashboard import Dashboard,tk
from theater import open_center
from scenes import SCENES, duration
from audit_isolation import isolated
from smoke_vigil import find

def run():
    root=tk.Tk()
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    def wait(condition,limit=25):
        end=time.monotonic()+limit
        while time.monotonic()<end:
            root.update()
            if errors:raise errors[0][1]
            if condition():return
            time.sleep(.008)
        raise TimeoutError((p.key,p.status["text"]))
    with isolated(),patch("socket.socket",side_effect=AssertionError("Offline")):
        app=Dashboard(root)
        app.driver="Off"
        open_center(app)
        p=app.theater
        p.audio.silent=True
        p.start("intro")
        def rate(value):
            p.rate.set(str(value))
            p.rate.event_generate("<<ComboboxSelected>>")
            assert p.speed==value
        def click(name):
            find(p.win,name).invoke()
            if errors:raise errors[0][1]
        for speed in (.5,1,1.5,2):
            rate(speed)
            for key in SCENES:
                p.select(key)
                wait(lambda:p.ready and p.t>0)
                assert not p.failed and p.speed==speed,key
                click("Pause")
                frozen=p.t
                root.update()
                assert p.paused and frozen==p.t
                click("Captions")
                assert not p.explain["text"]
                click("Captions")
                click("Play")
                if key!="driver":
                    p.seek(4)
                    wait(lambda:p.ready)
                    assert not p.failed
                if p.frames:
                    before=p.compare
                    click("Compare")
                    assert p.compare!=before
                    click("Compare")
                click("Restart")
                assert p.t==0 and not p.paused
                if key=="impact":
                    p.seek(7.92)
                    r=app.emergency.response
                    wait(lambda:r.deadline is not None)
                    deadline=r.deadline
                    click("Pause")
                    p.seek(0)
                    for name in ("Restart","Reset demo","Next","Previous","Library","Dashboard"):
                        click(name)
                    p.select("city")
                    rate(2 if speed==.5 else .5)
                    assert r.deadline==deadline and p.key==key and p.paused
                    rate(speed)
                    click("Play")
                    wait(lambda:p.completed)
                    elapsed=time.monotonic()-deadline+15
                    print(speed,"timer",round(elapsed,3),r.status,flush=True)
                    assert 15<=elapsed<17 and "SIMULATION complete" in r.status
                    assert not app.bridge
                else:
                    if key!="driver":
                        p.seek(duration(key)-.05)
                        wait(lambda:p.paused)
                        assert not p.failed
                        click("Replay")
                        assert p.t==0
            click("Previous")
            assert p.key=="impact"
            click("Next")
            assert p.key=="summary"
            click("Fullscreen")
            root.update()
            click("Fullscreen")
            click("Reset demo")
            assert p.speed==1
            print(speed,len(SCENES),"chapters passed",flush=True)
        p.close()
        app.close()
        assert not errors,errors

if __name__=="__main__":run()
