import unittest
from unittest.mock import patch
import threading
import io
import wave
import numpy as np
from capture_link import Camera,DEFAULT
from compare_modes import synthetic
from risk import Risk
from signals_audio import pcm, PATTERNS


class Recovery(unittest.TestCase):
    def test_timeout(self):
        with patch("capture_link.subprocess.Popen") as start, patch("capture_link.threading.Thread"), patch("capture_link.time.monotonic",side_effect=[1,10]):
            start.return_value.poll.return_value=None
            c=Camera(0,DEFAULT,1,threading.Event())
            self.assertEqual(c.api,"MSMF")
            self.assertEqual(c.read(),(False,None))
            self.assertIn("timeout",c.error)
            c.release()
            start.return_value.terminate.assert_called_once()

    def test_gap(self):
        for mode in ("city","highway","stationary"):
            risk=Risk(mode,bridge_gap=True)
            states=[]
            for args in synthetic("loss"):
                values=risk.update(*args)
                if not args[1]:
                    self.assertFalse(values)
                states.extend(level for level,_ in values.values())
            self.assertIn("HIGH",states)

    def test_negative(self):
        for case in ("static","stops","adjacent","receding"):
            for mode in ("city","highway","stationary"):
                risk=Risk(mode,bridge_gap=True)
                for args in synthetic(case):
                    for level,_ in risk.update(*args).values():
                        self.assertIn(level,("UNKNOWN","LOW"))

    def test_sounds(self):
        sounds=set()
        for key in [*PATTERNS,"SOS"]:
            raw=pcm(key,100,False)
            with wave.open(io.BytesIO(raw)) as wav:
                peak=np.abs(np.frombuffer(wav.readframes(wav.getnframes()),"<i2")).max()
                self.assertTrue(1000<peak<=30000)
            sounds.add(raw)
        self.assertEqual(len(sounds),8)

