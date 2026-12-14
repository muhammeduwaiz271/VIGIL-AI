import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
from nightguard import measure, Monitor


class LandmarkTests(unittest.TestCase):
    def setUp(self):
        self.frame = np.indices((240, 320))[1].astype(np.uint8)
        self.frame = np.repeat(self.frame[:, :, None], 3, axis=2)
        self.points = [SimpleNamespace(x=.5, y=.5) for _ in range(468)]
        self.mesh = Mock()
        self.mesh.process.return_value.multi_face_landmarks = [
            SimpleNamespace(landmark=self.points)]
        for index, x in [(33,80),(133,120),(362,200),(263,240),
                         (61,130),(291,190)]:
            self.points[index].x = x/320
        for index in (160,158,385,387):
            self.points[index].y = .45

    def check_signal(self, expected):
        issue, signals = measure(self.frame, self.mesh)
        self.assertEqual(issue, '')
        self.assertEqual([k for k,v in signals.items() if v], expected)
        monitor = Monitor()
        for t in range(5):
            alerts, sound = monitor.update(t*.5, issue, signals)
            if sound:
                self.assertEqual(alerts, expected)
                break
        self.assertEqual(sound, bool(expected))

    def test_neutral(self):
        self.check_signal([])

    def test_closed(self):
        for index in (160,158,385,387):
            self.points[index].y = .49
        self.check_signal(['Eyes closed'])

    def test_yawn(self):
        self.points[14].y = .67
        self.check_signal(['Possible yawn'])

    def test_turn(self):
        for x in (.35, .65):
            self.points[1].x = x
            self.check_signal(['Possible distraction'])

    def test_missing(self):
        self.mesh.process.return_value.multi_face_landmarks = None
        self.assertEqual(measure(self.frame, self.mesh), ('Face missing', {}))

    def test_glare(self):
        self.assertEqual(measure(np.full_like(self.frame,255), self.mesh),
                         ('Poor visibility', {}))
