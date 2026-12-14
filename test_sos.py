import hmac
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock
from android_sos import perform,vectors
from gps_bridge import Bridge
from sos import Fusion,Response,Link,Vault,contacts,message


def fix(t,speed):
    return dict(time=t,lat=10.12345,lon=70.124,accuracy=7,speed=speed)


def pulse(t,nonce,**kw):
    return dict(time=t,nonce=str(nonce).zfill(14),**kw)


class Signals(unittest.TestCase):
    def case(self,readings,speed=14):
        f = Fusion()
        f.add([50,0,0,9.81,0,0,0])
        f.suspect(50,fix(50,16))
        for i,(impact,spin) in enumerate(readings):
            f.add([50.2+i*.05,0,0,impact,0,0,spin])
        return f.suspect(50.55,fix(50.55,speed))

    def test_crash_speed(self):
        self.assertTrue(self.case([(27,2.3),(32,2.5),(12,1)],4))

    def test_severe_multiple(self):
        self.assertTrue(self.case([(41,4),(45,4.5),(50,5)]))

    def test_braking(self):
        self.assertFalse(self.case([(13,.2),(14,.1),(14,.3)],0))

    def test_pothole(self):
        self.assertFalse(self.case([(35,.3),(29,.2),(9,.4)]))

    def test_breaker(self):
        self.assertFalse(self.case([(12,.1),(21,.2),(18,.3),(11,.1)],5))

    def test_single_or_repeated(self):
        self.assertFalse(self.case([(63,8)],0))
        self.assertFalse(self.case([(63,8)]*4,0))

    def test_failure(self):
        f = Fusion()
        f.add([2,0,0,60,0,5,0])
        f.add([2.1,0,0,float("nan"),0,0,0])
        self.assertFalse(f.suspect(2.1,None))
        self.assertIsNone(f.last)
        self.assertIsNone(vectors({"accelerometer":{"values":[0,0,9]}},"accel","gyro"))

    def test_gps_expiry(self):
        text = message(100,fix(80,15),"test")
        self.assertIn("maps.google.com/?q=10.123450,70.124000",text)
        self.assertIn("+/-7 m",text)
        for d in (None,fix(1,15),dict(fix(100,9),accuracy=30)):
            self.assertIn("unavailable",message(130,d,"test"))


class Responses(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.r = Response(self.events.append)
        self.link = Link()
        self.nums = ["+12025550100"]

    def test_cancel(self):
        self.r.start(0,False)
        self.r.tick(14.99,20,self.link,self.nums,False)
        self.assertIsNone(self.link.job)
        self.r.cancel(14.99)
        self.r.tick(16,22,self.link,self.nums,False)
        self.assertIn("Cancelled",self.r.status)
        self.assertIsNone(self.link.job)

    def test_demo(self):
        self.r.start(0,True)
        transport = Mock()
        self.r.tick(15,20,transport,self.nums,False)
        transport.queue.assert_not_called()
        self.assertIn("SIMULATION",self.r.status)

    def test_automatic(self):
        self.link.exchange(pulse(100,1,sms=True,fix=fix(100,2)),100)
        self.r.start(3,False)
        self.r.tick(17.99,100,self.link,self.nums,False)
        self.assertIsNone(self.link.job)
        self.r.tick(18,100,self.link,self.nums,False)
        j = self.link.exchange(pulse(100.1,2,sms=True),100.1)
        self.assertIn("possible crash",j["body"])
        self.assertIn("maps.google",j["body"])
        self.assertIsNone(self.link.exchange(pulse(100.2,3),100.2))

    def test_disconnect(self):
        self.link.exchange(pulse(1,1,sms=True),1)
        self.r.start(0,False)
        self.r.tick(15,16,self.link,self.nums,False)
        self.assertIn("disconnected",self.r.status)
        self.assertIsNone(self.link.exchange(pulse(18,2,sms=True),18))

    def test_failure_report(self):
        self.link.exchange(pulse(100,1,sms=True),100)
        self.r.send(2,100,self.link,self.nums,"manual",False)
        j = self.link.exchange(pulse(100.2,2,sms=True),100.2)
        self.link.exchange(pulse(100.3,3,ack=dict(id=j["id"],result="SMS failed or unavailable")),100.3)
        self.r.tick(3,101,self.link,self.nums,False)
        self.assertIn("failed",self.r.status)

    def test_timeout_and_no_late_send(self):
        self.link.exchange(pulse(100,1,sms=True),100)
        self.r.send(2,100,self.link,self.nums,"manual",False)
        self.assertIsNone(self.link.exchange(pulse(107,2),107))
        self.r.tick(23,121,self.link,self.nums,False)
        self.assertIn("unknown",self.r.status)

    def test_permission_and_modem(self):
        job = dict(kind="sms",numbers=self.nums,body="test")
        runner = Mock()
        self.assertIn("failed",perform(job,False,False,runner))
        runner.assert_not_called()
        runner.return_value = Mock(returncode=1,stderr="no service",stdout="")
        self.assertIn("failed",perform(job,True,False,runner))
        runner.return_value = Mock(returncode=0,stderr="",stdout="")
        self.assertIn("unknown",perform(job,True,False,runner))
        self.assertIn("unknown",perform(dict(kind="dial",numbers=self.nums),False,True,runner))
        self.assertIn("android.intent.action.DIAL",runner.call_args.args[0])

    def test_contacts(self):
        self.assertEqual(contacts("+12025550100, +12025550100"),self.nums)
        with self.assertRaises(ValueError):
            contacts("112")

    def test_encrypted(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"vault"
            v = Vault(p)
            v.data["contacts"] = self.nums
            v.log("Simulated event")
            self.assertNotIn(b"12025550100",p.read_bytes())
            self.assertNotIn(b"Simulated event",p.read_bytes())
            self.assertEqual(Vault(p).data["contacts"],self.nums)
            v.clear()
            self.assertFalse(Vault(p).data["events"])

    def test_usb_signed(self):
        b = Bridge(0)
        self.addCleanup(b.close)
        now = time.time()
        p = pulse(now,100,samples=[[now-.12,0,0,44,4,0,0],[now-.08,0,0,48,5,0,0],
                                   [now-.03,0,0,52,6,0,0]])
        raw = json.dumps(p).encode()
        def send(key):
            conn = HTTPConnection(b.host,timeout=3)
            conn.request("POST","/sos",raw,{"X-Signature":hmac.digest(key,b"phone"+raw,"sha256").hex()})
            res = conn.getresponse()
            status = res.status
            if status==200:
                sig = hmac.digest(key,b"desktop"+p["nonce"].encode()+res.read(),"sha256").hex()
                self.assertEqual(res.getheader("X-Signature"),sig)
            conn.close()
            return status
        self.assertEqual(send(b"wrong"),403)
        self.assertEqual(send(b.key.encode()),200)
        self.assertGreaterEqual(b.sos.trigger,now)
        self.assertEqual(send(b.key.encode()),422)

    def test_duplicate(self):
        self.link.exchange(pulse(100,1,sms=True),100)
        self.link.queue("sms",self.nums,"test",100)
        self.link.abandon()
        self.assertIn("Duplicate",self.link.queue("sms",self.nums,"test",101))

    def test_disarm_during_timer(self):
        self.r.start(1,False)
        self.r.tick(16,100,self.link,self.nums,True)
        self.assertIn("disarmed",self.r.status)
        self.assertIsNone(self.link.job)

