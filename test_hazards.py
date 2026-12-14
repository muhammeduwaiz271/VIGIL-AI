import unittest
from hazards import Warnings,Context


class WarningTests(unittest.TestCase):
    def events(self,positions):
        gate = Warnings()
        return [gate.update(Context(i*.05),tracks,1280,720)
                for i,tracks in enumerate(positions)]

    def setUp(self):
        self.good = [(1,(580,500,100,50),"pothole",.8)]

    def test_repeat(self):
        self.assertEqual(self.events([self.good]*100).count("pothole"),1)

    def test_filter(self):
        for x,score in [(10,.9),(580,.35)]:
            tracks = [(1,(x,500,100,50),"pothole",score)]
            self.assertFalse(any(self.events([tracks]*5)))

    def test_dropout(self):
        self.assertFalse(any(self.events([self.good,[],self.good,self.good])))

    def test_cooldown(self):
        second = [(2,(580,500,100,50),"transverse crack",.6)]
        result = self.events([self.good]*3+[second]*90)
        self.assertEqual([r for r in result if r],["pothole","transverse crack"])
        self.assertGreaterEqual(result.index("transverse crack"),82)

