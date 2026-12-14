import unittest
import numpy as np
from risk import Risk, Motion, Alarm, UNKNOWN


def vehicle(t, impact=3, center=640):
    w = round(100*impact/(impact-t)) if impact else 100
    return (1,(center-w//2,440-w//4,w,w//2),"car",.92)


class CollisionTests(unittest.TestCase):
    def run_case(self, impact, fps=25, center=640):
        risk = Risk()
        for i in range(fps+1):
            t = i/fps
            result = risk.update(t,[vehicle(t,impact,center)],1280,720,True)[1]
        return result

    def test_high(self):
        for fps in [12,25,60]:
            level,ttc = self.run_case(2.6,fps)
            self.assertEqual(level,"HIGH")
            self.assertAlmostEqual(ttc,1.6,delta=.09)

    def test_moderate(self):
        level,ttc = self.run_case(4)
        self.assertEqual(level,"MODERATE")
        self.assertAlmostEqual(ttc,3,delta=.14)

    def test_static(self):
        self.assertEqual(self.run_case(0),("LOW",None))

    def test_receding(self):
        self.assertEqual(self.run_case(-4),("LOW",None))

    def test_side(self):
        self.assertEqual(self.run_case(2.6,25,240),UNKNOWN)

    def test_reset(self):
        for tracks,stable,t in [([],True,1.04),([vehicle(1)],False,1.04),
                                ([vehicle(1)],True,.8),([vehicle(1)],True,1.5)]:
            r = Risk()
            for i in range(26):
                r.update(i/25,[vehicle(i/25,4)],1280,720,True)
            self.assertNotIn("HIGH",[v[0] for v in r.update(t,tracks,1280,720,stable).values()])
            self.assertEqual(r.update(t+.04,[vehicle(1)],1280,720,True)[1],UNKNOWN)

    def test_motion(self):
        frame = np.random.default_rng(4).integers(0,255,(180,320,3),dtype=np.uint8)
        m = Motion()
        self.assertFalse(m.stable(frame,[]))
        self.assertTrue(m.stable(frame,[]))
        self.assertFalse(m.stable(np.roll(frame,14,1),[]))

    def test_cooldown(self):
        alarm = Alarm()
        self.assertEqual([alarm.due(level,i/2) for i,level in enumerate(
            ["LOW","MODERATE","MODERATE","HIGH","HIGH","UNKNOWN"])],
            [False,True,False,True,False,False])

