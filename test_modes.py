import unittest
from modes import ManualMode, MODES
from compare_modes import evaluate, synthetic
from risk import Alarm


class Modes(unittest.TestCase):
    def test_selection(self):
        selection = ManualMode("city")
        for i, mode in enumerate(MODES):
            selection.key(49+i)
            self.assertEqual(selection.current(),mode)

    def test_approach(self):
        for case in ("car","person"):
            runs = evaluate(synthetic(case))
            for counts,events in runs.values():
                self.assertTrue(counts["HIGH"])
                self.assertTrue(events)
            self.assertLess(runs["highway"][1][0][0],runs["city"][1][0][0])

    def test_nonhazards(self):
        for case in ("static","stops","adjacent","receding"):
            for counts,events in evaluate(synthetic(case)).values():
                self.assertFalse(events)

    def test_loss(self):
        for counts,events in evaluate(synthetic("loss")).values():
            self.assertEqual(counts["UNKNOWN"],126)
            self.assertFalse(events)

    def test_congestion(self):
        alarm = Alarm()
        self.assertTrue(alarm.due("MODERATE",0,"city"))
        self.assertFalse(alarm.due("MODERATE",5,"city"))
        self.assertTrue(alarm.due("HIGH",5.1,"city"))

