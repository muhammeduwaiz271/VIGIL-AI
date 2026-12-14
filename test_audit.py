"""Phase 8A safety and resilience regressions. No external hardware or services."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
import numpy as np
from desktop_core import Session, Corridor, Road
from gps_bridge import Selection
from sos import Link, Response, Vault
from nightguard import Monitor


def pulse(t, **extra):
    return dict(nonce=f"nonce-{t:012.4f}", time=t, sms=True, **extra)


class Dispatch(unittest.TestCase):
    def test_reconnect_cannot_collect_pre_disconnect_job(self):
        link = Link()
        link.exchange(pulse(20),20)
        self.assertEqual(link.queue("sms",["+12025550100"],"mock",20.2),"Waiting for phone")
        self.assertIsNone(link.exchange(pulse(23.5),23.5))
        self.assertIsNone(link.job)

    def test_pending_job_aborted_on_simulation(self):
        r,link = Response(Mock()),Link()
        link.exchange(pulse(5),5)
        r.send(1,5,link,["+12025550100"],"test",False)
        r.tick(1.1,5.1,link,[],True)
        self.assertIsNone(link.exchange(pulse(5.2),5.2))
        self.assertIn("no request",r.status)

    def test_no_optimistic_confirmation_after_handoff(self):
        r,link = Response(Mock()),Link()
        link.exchange(pulse(5),5)
        r.send(1,5,link,["+12025550100"],"test",False)
        self.assertIsNotNone(link.exchange(pulse(5.2),5.2))
        r.tick(1.3,5.3,link,[],True)
        self.assertIsNone(r.timeout)
        self.assertIn("unknown",r.status)

    def test_worsening_cell_status(self):
        link = Link()
        link.exchange(pulse(10),10)
        link.queue("sms",["+12025550100"],"mock",10)
        self.assertIsNone(link.exchange(pulse(10.2,cell="radio off"),10.2))

    def test_failed_delete_keeps_history(self):
        with TemporaryDirectory() as d:
            vault=Vault(Path(d)/"audit.dat")
            vault.log("test")
            with patch.object(vault,"save",side_effect=OSError("mock disk")):
                with self.assertRaises(OSError):
                    vault.clear()
            self.assertEqual(len(vault.data["events"]),1)
            self.assertEqual(Vault(vault.path).data,vault.data)


class Frames(unittest.TestCase):
    def test_unchanged_camera_cannot_confirm_drowsiness(self):
        # Five camera reads of a single frame held for 1.6 seconds.
        session = Session.__new__(Session)
        session.latest,session.stats,session.lighting = {},{"Driver":[]},{}
        session.stop,session.audio = Mock(),Mock()
        session.stop.is_set.side_effect = [False]*5+[True]
        session.stop.wait.return_value = False
        clock = [10.]
        cap = Mock()
        frame = np.random.default_rng(1).integers(0,200,(96,160,3),dtype=np.uint8)
        def read():
            clock[0]+=.4
            return True,frame
        cap.read.side_effect=read
        with patch("desktop_core.cv2.VideoCapture",return_value=cap), \
                patch("desktop_core.time.monotonic",side_effect=lambda:clock[0]), \
                patch("nightguard.mp.solutions.face_mesh.FaceMesh"), \
                patch("nightguard.measure",return_value=("",{"Eyes closed":True})):
            session.work("Driver","0")
        session.audio.push.assert_not_called()
        self.assertIn("unchanged",session.latest["Driver"]["info"].lower())

    def test_low_fps_gap_and_visibility_reset(self):
        m=Monitor()
        for t in (0,.6,1.2):
            m.update(t,"",{"Eyes closed":True})
        self.assertFalse(m.update(1.3,"Face missing",{})[0])
        self.assertFalse(m.update(2.4,"",{"Eyes closed":True})[0])

    def test_invalid_first_frame_reports_unavailable(self):
        s = Session.__new__(Session)
        s.latest,s.stats,s.lighting = {},{"Road":[]},{}
        s.stop = Mock()
        s.stop.is_set.return_value = False
        cap=Mock()
        cap.read.return_value=False,None
        with patch("desktop_core.cv2.VideoCapture",return_value=cap),patch("desktop_core.Road"):
            s.work("Road",__file__)
        self.assertIn("unavailable",s.latest["Road"]["info"].lower())

    def test_model_loss_does_not_silence_other_model(self):
        engine = Road.__new__(Road)
        engine.errors,engine.retry = [],{}
        engine.camera,engine.ego,engine.turning,engine.use_lanes = None,None,False,True
        engine.detector = Mock(side_effect=RuntimeError("injected failure"))
        engine.damage = Mock(return_value=[([260,300,100,60],"pothole",.85)])
        engine.damage.backend="stub"
        engine.reset_tracking()
        f = np.zeros((480,640,3),np.uint8)
        with patch("builtins.print"):
            result=engine.step(f,1,"city",Corridor(),Mock())
        self.assertEqual(result["level"],"UNKNOWN")
        self.assertIn("pothole",result["hazards"])
        self.assertIn("failed",result["info"])

    def test_missing_speed_and_stale_sensor(self):
        sel = Selection()
        d = dict(time=40,accuracy=5,lat=0,lon=0,heading=90)
        self.assertEqual(sel.choose("auto",d,"highway",40),("city","fallback"))
        d["speed"]=20
        self.assertEqual(sel.choose("auto",d,"highway",49),("city","fallback"))
        link=Link()
        link.exchange(pulse(40,samples=[[39.9,0,0,9.8,0,2,0]]),40)
        self.assertTrue(link.rotating)
        link.exchange(pulse(41),41)
        self.assertFalse(link.rotating)
        self.assertFalse(link.online(45))
