import json
import time
import unittest
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import Mock
from gps_bridge import Bridge,Selection,valid,road_type,read_map
from desktop_core import Corridor,Risk,Warnings,Context,Road,Session,ROOT


def fix(t,speed=12):
    return dict(lat=10,lon=76,speed=speed,heading=0,accuracy=6,time=t)


class GPS(unittest.TestCase):
    def test_receiver(self):
        bridge = Bridge(0)
        self.addCleanup(bridge.close)
        def send(data,key,origin):
            c = HTTPConnection(bridge.host,timeout=2)
            c.request("POST","/fix",json.dumps(data),{"X-Key":key,"Origin":origin})
            status = c.getresponse().status
            c.close()
            return status
        origin = "http://"+bridge.host
        now = time.time()
        self.assertEqual(send(fix(now),"bad",origin),403)
        self.assertEqual(send(fix(now),bridge.key,"http://example.org"),403)
        self.assertIsNone(bridge.fix)
        self.assertEqual(send(fix(now),bridge.key,origin),204)
        self.assertEqual(bridge.fix["speed"],12)
        self.assertEqual(send(fix(now-12),bridge.key,origin),422)
        self.assertIsNone(bridge.fix)

    def test_quality(self):
        for value in [None,{},fix(1),fix(10,-1),dict(fix(10),accuracy=55),
                      dict(fix(10),heading=360),dict(fix(10),lat=float("nan"))]:
            self.assertFalse(valid(value,10))
        self.assertTrue(valid(dict(fix(10),speed=None,heading=None),10))

    def test_selection(self):
        for kind,speed,name,delay in [("highway",20,"highway",3),
                                      ("city",8,"city",3),(None,0,"stationary",8)]:
            choice = Selection()
            for i in range(delay+1):
                selected = choice.choose("auto",fix(i,speed),kind,i)
            self.assertEqual(selected,(name,"auto"))
            self.assertEqual(choice.choose("auto",None,kind,20),("city","fallback"))
            self.assertEqual(choice.choose("highway",None,None,21),("highway","manual"))

    def test_no_map_or_repeated_fix(self):
        selection = Selection()
        for t in range(10):
            self.assertEqual(selection.choose("auto",fix(t),None,t),("city","fallback"))
            self.assertEqual(selection.choose("auto",fix(0),"highway",t),("city","fallback"))

    def test_offline_map(self):
        path = Mock()
        path.read_text.return_value = json.dumps({"features":[{"properties":{"highway":"motorway"},
            "geometry":{"type":"LineString","coordinates":[[76,9.99],[76,10.01]]}}]})
        roads = read_map(path)
        self.assertEqual(road_type(fix(0),roads),"highway")
        self.assertIsNone(road_type(dict(fix(0),heading=90),roads))
        self.assertIsNone(road_type(fix(0),roads+[("city",roads[0][1])]))


class Integration(unittest.TestCase):
    def test_adjustment(self):
        p = Corridor()
        self.assertGreater(p.span(.9,"city"),p.span(.6,"city"))
        self.assertFalse(p.contains((680,520,40,50),1000,1000,"city"))
        self.assertTrue(Corridor(center=.7).contains((680,520,40,50),1000,1000,"city"))
        self.assertFalse(p.contains((450,100,50,50),1000,1000,"city"))

    def test_hazard_gate(self):
        for allowed in [False,True]:
            gate = Warnings()
            for i in range(5):
                event = gate.update(Context(i*.08),[(1,(480,550,40,40),"pothole",.9)],
                                    1000,1000,gate=lambda b:allowed)
                if event:
                    break
            self.assertEqual(bool(event),allowed)

    def test_crossing_margin(self):
        p = Corridor()
        box = (560,460,100,100)
        self.assertFalse(p.contains(box,1000,1000,"city"))
        self.assertTrue(p.contains(box,1000,1000,"city",True))
        r = Risk("city")
        tracks = [(1,box,"pedestrian",.9)]
        r.update(1,tracks,1000,1000,True,gate=lambda b,l:True)
        self.assertIn(1,r.histories)
        r.update(2,tracks,1000,1000,True,gate=lambda b,l:False)
        self.assertFalse(r.histories)

    def test_failure_isolation(self):
        obj = Road.__new__(Road)
        obj.errors = []
        obj.damage = Mock(side_effect=RuntimeError("test failure"))
        obj.detector = Mock(return_value=[1])
        self.assertEqual(obj.infer("damage",None),[])
        self.assertIsNone(obj.damage)
        self.assertEqual(obj.infer("detector",None),[1])

    def test_missing_source(self):
        s = Session("Off",str(ROOT/"no-such-file.mov"),"city",Corridor(),True)
        s.threads[0].join(5)
        s.stop.set()
        self.assertIn("missing",s.latest["Road"]["info"])

