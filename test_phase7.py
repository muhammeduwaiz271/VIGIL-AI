import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, Mock, patch
import cv2
import numpy as np
from guide import checked
from lanes import Camera,Freeze,Lanes,Ranges
from desktop_core import Corridor,Road,Session
from sos import Link,Response,Vault
from android_sos import perform


class Phone(unittest.TestCase):
    def setUp(self):
        self.nums = ["+12025550100"]
        self.link = Link()
        self.ping(1)

    def ping(self,i,**kwargs):
        return self.link.exchange(dict(time=i,nonce=str(i).zfill(15),sms=True,
                                       direct=True,dial=True,**kwargs),i)

    def test_calls(self):
        runner = Mock(return_value=Mock(returncode=0,stdout="",stderr=""))
        job = dict(kind="direct",numbers=["112"])
        self.assertIn("unavailable",perform(job,True,True,runner,"112"))
        runner.assert_not_called()
        self.assertIn("dialer",self.link.queue("direct",["112"],"",1))
        job["numbers"] = self.nums
        self.assertIn("unavailable",perform(job,True,True,runner))
        runner.assert_not_called()
        self.assertIn("unknown",perform(job,True,True,runner,self.nums[0]))
        self.assertEqual(runner.call_args.args[0][0],"termux-telephony-call")
        self.assertEqual(self.link.queue("direct",self.nums,"",1),"Waiting for phone")
        self.link.abandon()
        self.assertIn("Duplicate",self.link.queue("dial",self.nums,"",2))

    def test_failed_call(self):
        runner = Mock(return_value=Mock(returncode=1,stderr="permission denied",stdout=""))
        self.assertIn("unavailable",perform(dict(kind="direct",numbers=self.nums),False,
                                              True,runner,self.nums[0]))

    def test_network(self):
        self.ping(2,cell="radio off")
        self.assertIn("unavailable",self.link.queue("sms",self.nums,"",2))
        self.assertIn("unavailable",self.link.queue("direct",self.nums,"",2))
        self.assertFalse(self.link.online(6))

    def test_manual_and_receipts(self):
        r = Response(Mock())
        r.send(1,1,self.link,self.nums,"manual SOS",False)
        self.assertIsNone(r.deadline)
        job = self.ping(2)
        self.assertIn("unavailable",job["body"])
        self.ping(3,ack={"id":job["id"],"result":"SMS requested; delivery unknown"})
        r.tick(3,3,self.link,self.nums,False)
        self.assertIn("unknown",r.status)
        self.ping(4,receipt=dict(id="wrong",state="delivered"))
        self.assertFalse(self.link.confirmed)
        for t,state in [(5,"sent"),(6,"delivered"),(7,"delivered")]:
            self.ping(t,receipt=dict(id=job["id"],state=state))
        self.assertEqual(len(self.link.confirmed),2)
        self.assertIn("owner reports sent",self.link.confirmed[0])
        self.assertIn("owner reports delivered",self.link.confirmed[1])

    def test_no_demo_routes(self):
        for kind in ["sms","direct","dial"]:
            r = Response(Mock())
            transport = Mock()
            r.send(0,0,transport,self.nums,"test",True,kind)
            transport.queue.assert_not_called()

    def test_retention(self):
        with TemporaryDirectory() as folder:
            v = Vault(Path(folder)/"data")
            v.data.update(limit=2,record=True)
            for s in ["Driver","Road","SOS"]:
                v.log(s)
            v.data["record"] = False
            v.log("Ignored")
            self.assertEqual([event for stamp,event in v.data["events"]],["Road","SOS"])
            v.clear()
            self.assertFalse(Vault(v.path).data["events"])


class Geometry(unittest.TestCase):
    def setUp(self):
        self.params = [1280.,720.,800.,800.,640.,360.,1.5,0.,480.,10.]
        self.camera = checked(self.params)

    def test_reference(self):
        self.assertAlmostEqual(self.camera.project((600,400,80,80),1280,720),10)
        with self.assertRaises(ValueError):
            checked(self.params[:-1]+[20])
        self.assertIsNone(self.camera.project((600,400,80,80),640,480))
        self.assertIsNone(self.camera.project((600,300,80,60),1280,720))

    def test_closing(self):
        r = Ranges()
        for i in range(21):
            t = i/20
            row = 360+1200/(15-5*t)
            tracks = [(1,(600,row-80,80,80),"car",.8)]
            result = r.update(t,tracks,self.camera,1280,720,True,12)
        z,s,ttc = result[1]
        self.assertAlmostEqual(z,10)
        self.assertAlmostEqual(s,5)
        self.assertAlmostEqual(ttc,2)
        self.assertEqual(r.update(2,tracks,self.camera,1280,720,False),{})

    def test_curve_and_loss(self):
        f = np.full((224,400,3),65,np.uint8)
        for side in (-1,1):
            ys = np.arange(124,209)
            x = 200+side*1.34*(ys-116)+.003*(ys-201)**2
            cv2.polylines(f,[np.int32(np.c_[x,ys])],False,(245,245,245),4)
        path,lanes = Corridor(),Lanes()
        for _ in range(16):
            lanes.update(f,path)
        self.assertTrue(lanes.active)
        a,b = lanes.limits(.64,path,"city")
        self.assertTrue(a<.54<b)
        self.assertFalse(lanes.inside((15,150,20,30),400,224,path,"city"))
        for _ in range(12):
            lanes.update(f*0,path)
        self.assertFalse(lanes.active)

    def test_freeze(self):
        f = Freeze()
        img = np.ones((80,120,3),np.uint8)
        self.assertFalse(f.frozen(img,0))
        self.assertTrue(f.frozen(img,2.1))
        self.assertFalse(f.frozen(img*2,2.2))

    def test_retry(self):
        engine = Road.__new__(Road)
        engine.errors = ["detector failed"]
        engine.detector = None
        engine.retry = {"detector":math.inf}
        engine.load = Mock(return_value=Mock(return_value=["recovered"]))
        self.assertEqual(engine.infer("detector",None),[])
        engine.load.assert_not_called()
        engine.retry.clear()
        self.assertEqual(engine.infer("detector",None),["recovered"])

    def test_camera_reopen(self):
        session = Session.__new__(Session)
        session.latest = {}
        session.stop = MagicMock()
        session.stop.is_set.side_effect = [False,False,True]
        session.stop.wait.return_value = False
        cap = MagicMock()
        cap.read.return_value = False,None
        with patch("desktop_core.Road"),patch("desktop_core.cv2.VideoCapture",return_value=cap) as op:
            session.work("Road","1")
        self.assertEqual(op.call_count,2)
        self.assertIn("retrying",session.latest["Road"]["info"])

