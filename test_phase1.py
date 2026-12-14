import unittest
from nightguard import Monitor, measure, np


class Tests(unittest.TestCase):
    def test_thresholds(self):
        for name, duration in [('Eyes closed',1.3), ('Possible yawn',1.8),
                               ('Possible distraction',2), ('Face missing',1.5),
                               ('Poor visibility',1.5)]:
            m = Monitor()
            issue = name if duration == 1.5 else ''
            for i in range(22):
                alerts, sound = m.update(i/10, issue, {name: True})
                self.assertEqual(bool(alerts), i/10 >= duration)
                self.assertEqual(sound, i/10 == duration)
            self.assertEqual(m.update(2.2, '', {}), ([], False))

    def test_gap(self):
        m = Monitor()
        m.update(0, 'Face missing', {})
        self.assertEqual(m.update(2, 'Face missing', {}), ([], False))

    def test_dark(self):
        self.assertEqual(measure(np.zeros((100,100,3), np.uint8), None)[0],
                         'Poor visibility')

