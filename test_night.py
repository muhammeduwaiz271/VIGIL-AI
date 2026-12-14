import unittest
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
from night import bgr, Lighting, LightConfig, CheckedMesh, Blink
from nightguard import Monitor, measure


class LightTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.repeat(np.tile(np.arange(10,90,dtype=np.uint8),(80,1))[:,:,None],3,2)

    def test_ir_declaration(self):
        with self.assertRaises(ValueError):
            LightConfig("Infrared")
        light = Lighting()
        out = light.apply(self.frame[:,:,0],LightConfig("Infrared",True))
        self.assertEqual(out.shape,self.frame.shape)
        self.assertTrue(np.array_equal(out[:,:,0],out[:,:,2]))
        self.assertIn("IR input",light.tag)

    def test_monochrome(self):
        gray = np.array([[0,65535]],dtype=np.uint16)
        self.assertEqual(bgr(gray)[0,:,0].tolist(),[0,255])
        self.assertEqual(bgr(self.frame[:,:,:1]).shape,self.frame.shape)

    def test_normal(self):
        self.assertTrue(np.array_equal(self.frame,Lighting().apply(self.frame,LightConfig("Normal"))))

    def test_auto(self):
        light = Lighting()
        out = light.apply(self.frame,LightConfig())
        self.assertGreater(out.mean(),self.frame.mean())
        self.assertLessEqual(np.max(out.astype(float)-self.frame),55)
        for _ in range(15):
            out = light.apply(self.frame+100,LightConfig())
        self.assertFalse(light.dark)
        self.assertTrue(np.array_equal(out,self.frame+100))

    def test_glare(self):
        self.frame[20:40,20:40] = 255
        out = Lighting().apply(self.frame,LightConfig())
        self.assertLess(int(out[30,30,0]),255)
        self.assertGreaterEqual(int(out[30,30,0]),240)

    def test_blackout(self):
        light = Lighting()
        f = np.zeros_like(self.frame)
        self.assertFalse(light.apply(f,LightConfig("Enhanced low-light")).any())
        self.assertTrue(light.bad)

    def test_incomplete(self):
        m = Mock()
        m.process.return_value.multi_face_landmarks = [SimpleNamespace(landmark=[])]
        checked = CheckedMesh(m)
        _,signals = measure(self.frame,checked)
        self.assertFalse(signals)
        self.assertEqual(checked.issue,"Unreliable landmarks")
        monitor = Monitor()
        for i in range(24):
            alerts,_ = monitor.update(i/10,checked.issue,signals)
        self.assertEqual(alerts,["Unreliable landmarks"])

    def test_loss_clears_closure(self):
        m = Monitor()
        for i in range(13):
            m.update(i/10,"",{"Eyes closed":True})
        m.update(1.3,"Face missing",{})
        self.assertFalse(m.update(1.5,"",{"Eyes closed":True})[0])

    def test_blinks(self):
        b = Blink()
        for i,closed in enumerate([False,True,True,False,True,False]):
            b.update(i/10,"Face missing" if i==5 else "",{"Eyes closed":closed})
        self.assertEqual(b.count,1)

