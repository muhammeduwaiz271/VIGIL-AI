import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
from scenes import Reader,SCENES,FILES,GUIDE,duration,kind
from theater import thumb
from preferences import restore,save
from types import SimpleNamespace
from desktop_core import Corridor
from night import LightConfig
from sos import Vault


class Scenarios(unittest.TestCase):
    def test_missing(self):
        with TemporaryDirectory() as d,patch("scenes.ROOT",Path(d)):
            with self.assertRaises(ValueError):
                Reader().read("city",0,1)

    def test_corrupt(self):
        with TemporaryDirectory() as d,patch("scenes.ROOT",Path(d)):
            (Path(d)/FILES["city"]).write_bytes(b"bad")
            r=Reader()
            self.addCleanup(r.close)
            with self.assertRaises(ValueError):
                r.read("city",0,1)

    def test_persistence(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"private.dat"
            v=Vault(path)
            p=SimpleNamespace(config=v.data,vault=v)
            a=SimpleNamespace(emergency=p,driver="Off",road="1",mode="stationary",volume=65,
                              lighting=dict(Driver=LightConfig(),Road=LightConfig()),devices={},path=Corridor(),
                              voice=False,use_lanes=True)
            self.assertTrue(save(a))
            a.volume=100
            p.config=Vault(path).data
            self.assertTrue(restore(a))
            self.assertEqual(a.volume,65)
            p.config["display"]["volume"]=999
            self.assertFalse(restore(a))

    def test_reset(self):
        r=Reader()
        r.read("approach",2,11)
        old=r.risk
        r.read("approach",0,12)
        self.assertIsNot(old,r.risk)

    def test_duration(self):
        self.assertEqual(len(set(GUIDE)),10)
        self.assertTrue(180<=sum(map(duration,GUIDE))+15<=300)


def check(k):
    def run(self):
        self.assertIsNotNone(thumb(k))
        self.assertTrue(kind(k))
        if k in ("intro","summary","driver"):return
        r=Reader()
        self.addCleanup(r.close)
        alarms=[]
        for i in ([0,4,9] if k in FILES or k=="photos" else range(101)):
            data=r.read(k,i*.095,0)
            self.assertIsNotNone(data)
            a,b,status,sounds,n=data
            self.assertEqual(a.shape,b.shape)
            alarms.extend(sounds)
        if k in ("queue","signal","side","highway","outside","night","compare"):
            self.assertFalse(alarms)
        if k in ("impact","approach","person","hole","many","crack"):
            self.assertTrue(alarms)
    return run

for key in SCENES:
    setattr(Scenarios,"test_scene_"+key,check(key))
