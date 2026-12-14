"""Regression cases for VIGIL. No modem, real contacts, camera, audio or cloud."""
from pathlib import Path
import json
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock,patch
from http.client import HTTPConnection
import numpy as np
from desktop_core import Corridor, Session, Road
from vehicles import Detector,Tracker
from nightguard import Monitor
from night import LightConfig, Lighting, bgr
from gps_bridge import Bridge,read_map,Selection
from signals_audio import Audio,pcm,PATTERNS,emergency_audio
from incidents import Incidents,decode
from risk import Risk,UNKNOWN
from compare_modes import evaluate,synthetic
from lanes import Lanes
from sos import Link,Vault,Response,message
from hazards import Damage
from android_sos import perform


class Monitoring(unittest.TestCase):
    def test_invalid_driver_time(self):
        monitor = Monitor()
        for stamp in (0,.4,.8,1.2,float("nan"),1.4):
            self.assertFalse(monitor.update(stamp,"",{"Eyes closed":True})[0])

    def test_escalation(self):
        monitor = Monitor()
        for i in range(23):
            a,b = monitor.update(i*.1,"",{"Eyes closed":i>=9,"Possible distraction":True})
        self.assertIn("Eyes closed",a)
        self.assertTrue(b)

    def test_sparse_decode(self):
        model = Detector.__new__(Detector)
        model.grid = np.tile([10,10,8],(50,1))
        rows = np.zeros((50,85),np.float32)
        rows[48,4] = rows[48,5] = .9
        self.assertEqual(model.decode(rows,1,416,416)[0][1],"pedestrian")

    def test_stale_track_penalty(self):
        tr = Tracker()
        a = ([1,1,20,20],"car",.8)
        tr.update([a,a])
        recent = tr.update([a])[0][0]
        self.assertEqual(tr.update([a])[0][0],recent)
        for _ in range(1000):
            tr.update([])
        self.assertFalse(tr.live)

    def test_bad_box(self):
        for score in (float("nan"),1.5):
            r = Risk()
            self.assertEqual(r.update(1,[(2,[100,130,40,40],"car",score)],240,200,True)[2],UNKNOWN)
            self.assertFalse(r.histories)

    def test_crossing(self):
        for _,events in evaluate(synthetic("crossing")).values():
            self.assertTrue(events)

    def test_lane_gap(self):
        lanes = Lanes()
        lanes.fit,lanes.good = np.zeros((2,3)),8
        for i in range(4):
            lanes.update(np.zeros((240,320,3),np.uint8),Corridor())
        self.assertFalse(lanes.active)

    def test_driver_ir(self):
        m = Lighting(True)
        for v in (0,2,4,16,18,60,75,90,120,230):
            raw = np.arange(256,dtype=np.uint16).reshape(16,16)*v
            self.assertEqual(m.apply(raw,LightConfig("Infrared",True)).shape,(16,16,3))
        self.assertLessEqual(len(m.luts),21)
        with self.assertRaises(ValueError):
            bgr(np.zeros((10,10),np.float32))

    def test_cpu_fallback(self):
        model = Mock()
        model.get_inputs.return_value = [Mock()]
        model.get_providers.return_value = ["CPUExecutionProvider"]
        with patch("onnxruntime.get_available_providers",return_value=["DmlExecutionProvider"]), \
             patch("onnxruntime.InferenceSession",side_effect=[RuntimeError("lost device"),model]):
            self.assertEqual(Damage().backend,"CPU")

    def test_missing_detector(self):
        def unavailable():
            raise RuntimeError("test")
        with patch("desktop_core.Detector",unavailable),patch("desktop_core.Damage"):
            engine = Road()
        self.assertTrue(engine.errors)
        self.assertIsNone(engine.detector)
        self.assertIsNotNone(engine.damage)

    def test_dormant_shutdown(self):
        s = Session("Off","Off","city",Corridor(),True,silent=True)
        self.assertFalse(s.threads)
        s.stop.set()
        self.assertEqual(s.stats["Driver"].maxlen,3000)


class Privacy(unittest.TestCase):
    def test_older_fix(self):
        b = Bridge(0)
        self.addCleanup(b.close)
        self.assertEqual(len(b.key),32)
        def submit(t):
            c = HTTPConnection(b.host,timeout=3)
            c.request("POST","/fix",json.dumps(dict(lat=5,lon=4,time=t,accuracy=1)),
                      {"X-Key":b.key,"Origin":"http://"+b.host})
            res = c.getresponse()
            self.assertEqual(res.getheader("Cache-Control"),"no-store")
            status = res.status
            c.close()
            return status
        now = time.time()
        self.assertEqual(submit(now),204)
        self.assertEqual(submit(now-.2),409)
        self.assertEqual(b.fix["time"],now)

    def test_map(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"map.geojson"
            p.write_text(" "*2000001)
            with self.assertRaises(ValueError):
                read_map(p)

    def test_bad_location(self):
        self.assertIn("unavailable",message(100,{"accuracy":1},"test"))

    def test_invalid_recipient(self):
        l = Link()
        l.exchange(dict(time=10,nonce="simulated0001",sms=True),10)
        self.assertIn("Invalid",l.queue("sms",["112"],"test",10))
        self.assertIsNone(l.job)

    def test_cancel_late(self):
        link = Mock()
        response = Response(Mock())
        response.start(1,False)
        response.cancel(15.99)
        response.tick(17,17,link,[],False)
        link.queue.assert_not_called()

    def test_simulated_methods(self):
        link = Mock()
        response = Response(Mock())
        for method in ("sms","direct","dial"):
            response.send(10,10,link,[],"test",True,method)
            self.assertIn("SIMULATION",response.status)
        link.queue.assert_not_called()

    def test_failed_sms(self):
        runner = Mock(side_effect=OSError("offline"))
        with patch("android_sos.cell",return_value="operator seen"):
            result = perform(dict(kind="sms",numbers=["+12025550100"],body="test"),True,False,runner)
        self.assertIn("failed",result.lower())

    def test_invalid_protected_config(self):
        with tempfile.TemporaryDirectory() as d:
            v = Vault(Path(d)/"settings.dat")
            v.data["shortcut"] = "Escape"
            v.save()
            with self.assertRaises(ValueError):
                Vault(v.path)

    def test_failed_record_rollback(self):
        v = Vault(Path("unused-test-only.dat"))
        with patch.object(v,"save",side_effect=OSError()):
            with self.assertRaises(OSError):
                v.log("simulated")
        self.assertFalse(v.data["events"])

    def test_private_video(self):
        with tempfile.TemporaryDirectory() as d:
            v = Vault(Path(d)/"sim.dat")
            clips = Incidents(v)
            frame = np.full((128,160,3),123,np.uint8)
            clips.update(frame,0,True)
            self.assertFalse(clips.ring)
            clips.enabled = True
            for i in range(90):
                clips.update(frame,i/4,i==89)
            self.assertEqual(len(clips.ring),16)
            clips.close()
            raw = clips.path.read_bytes()
            self.assertNotIn(b"JFIF",raw)
            self.assertEqual(len(decode(raw)),16)
            clips.clear()
            self.assertFalse(clips.path.exists())

    def test_pending_clip_deletion(self):
        with tempfile.TemporaryDirectory() as d:
            clips = Incidents(Vault(Path(d)/"sim.dat"))
            clips.enabled = True
            clips.update(np.ones((30,40,3),np.uint8),5,True)
            clips.clear()
            clips.close()
            self.assertFalse(clips.path.exists())

    def test_audio_policy(self):
        stop = threading.Event()
        stop.set()
        audio = Audio(stop,True)
        self.assertFalse(audio.allowed("surface"))
        self.assertTrue(audio.allowed("HIGH"))
        self.assertEqual(len({pcm(k,65,False) for k in PATTERNS}),7)
        emergency_audio.set()
        try:
            self.assertFalse(audio.allowed("HIGH"))
        finally:
            emergency_audio.clear()
        audio.silent = True
        self.assertFalse(audio.allowed("person"))

    def test_no_network_at_import(self):
        with patch("socket.socket",side_effect=AssertionError("network")):
            s = Session("Off","Off","city",Corridor(),True,silent=True)
            s.stop.set()

if __name__=="__main__":
    unittest.main()
