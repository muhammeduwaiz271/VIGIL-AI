import unittest
from vehicles import Tracker


class Tracking(unittest.TestCase):
    def setUp(self):
        self.t = Tracker()
        self.car = ([0,0,40,40], "car", .8)
        self.t.update([self.car])

    def test_recovery(self):
        self.assertEqual(self.t.update([]), [])
        self.assertEqual(self.t.update([([6,0,40,40],"car",.9)])[0][0], 1)

    def test_expiry(self):
        for _ in range(6):
            self.t.update([])
        self.assertEqual(self.t.update([self.car])[0][0], 2)

    def test_unique(self):
        ids = [row[0] for row in self.t.update([self.car,self.car])]
        self.assertEqual(set(ids), {1,2})

    def test_separate(self):
        self.assertEqual(self.t.update([([80,0,40,40],"car",.9)])[0][0], 2)
