import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import audio


class Master(unittest.TestCase):
    def test_lands_on_target_long_and_short(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as d:
            sr = 44100
            t = np.arange(int(sr * 2.0)) / sr
            tone = 0.02 * np.sin(2 * np.pi * 440 * t)                       # quiet: needs a lot of gain
            out = os.path.join(d, "tone.mp3")
            got = audio.master_array(tone, sr, out, -18)
            self.assertAlmostEqual(got, -18, delta=0.5)
            self.assertAlmostEqual(audio.lufs(out), -18, delta=0.5)
            self.assertLess(audio.peak(out), -0.5)                          # the limiter holds the peaks
            click = np.sin(2 * np.pi * 900 * np.arange(int(sr * 0.2)) / sr) * np.exp(-np.arange(int(sr * 0.2)) / sr * 20)
            out2 = os.path.join(d, "step.mp3")
            got = audio.master_array(click, sr, out2, -24)                 # 0.2 s: measured looped
            self.assertAlmostEqual(got, -24, delta=0.6)
            self.assertGreater(audio.lufs(out2), -40)                       # a real figure, not -inf


if __name__ == "__main__":
    unittest.main()
