import unittest
import numpy as np
from vehicles import Detector, Tracker


class RoadTests(unittest.TestCase):
    def test_overlap_and_labels(self):
        detector = Detector.__new__(Detector)
        detector.grid = np.tile([10,10,8], (6,1))
        pred = np.zeros((6,85),np.float32)
        for i, category in enumerate([0,2,3,5,7,2]):
            pred[i,4] = pred[i,5+category] = .9
        boxes = detector.decode(pred,1,416,416)
        self.assertCountEqual([b[1] for b in boxes],
                              ['pedestrian','car','motorcycle','bus','truck'])
        self.assertEqual(detector.decode(pred*0,1,416,416), [])

    def test_cross_class(self):
        t = Tracker()
        detections = [([1,1,20,20],name,.8) for name in ('car','pedestrian')]
        t.update(detections)
        self.assertEqual([item[0] for item in t.update(detections[::-1])],[2,1])
