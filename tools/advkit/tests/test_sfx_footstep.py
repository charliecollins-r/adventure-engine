import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
import numpy as np
import sfx
from advkit import audio


class Footstep(unittest.TestCase):
    def test_every_surface_is_a_short_mono_step(self):
        for surface in sfx.SURFACES:
            x = sfx.footstep(surface, 1)
            self.assertEqual(x.ndim, 1, surface)
            self.assertTrue(0.15 * sfx.SR < len(x) < 0.5 * sfx.SR, surface)
            self.assertTrue(np.isfinite(x).all(), surface)
            self.assertAlmostEqual(float(np.abs(x).max()), 0.9, places=6, msg=surface)   # norm()ed

    def test_variants_differ_and_repeat(self):
        for surface in sfx.BOOT_SURFACES:
            sfx.rng = np.random.default_rng(7)
            a = sfx.footstep(surface, 1)
            sfx.rng = np.random.default_rng(7)
            b = sfx.footstep(surface, 1)
            sfx.rng = np.random.default_rng(7)
            c = sfx.footstep(surface, 2)
            np.testing.assert_array_equal(a, b)                 # same draws: the same step
            self.assertFalse(len(a) == len(c) and np.allclose(a, c), surface)

    def test_sand_has_no_clicks_gravel_does(self):
        """Sand is a hush (its loudest moment comes after a soft start); gravel and stone open on a hard heel."""
        def rise(x):                                            # samples to reach half the peak
            return int(np.argmax(np.abs(x) > 0.45))
        self.assertGreater(rise(sfx.footstep('sand', 1)), rise(sfx.footstep('stone', 1)))
        g = sfx.footstep('gravel', 1)
        hf = np.abs(np.fft.rfft(g))[np.fft.rfftfreq(len(g), 1 / sfx.SR) > 3000].sum()
        s = sfx.footstep('sand', 1)
        hs = np.abs(np.fft.rfft(s))[np.fft.rfftfreq(len(s), 1 / sfx.SR) > 3000].sum()
        self.assertGreater(hf / np.abs(np.fft.rfft(g)).sum(), hs / np.abs(np.fft.rfft(s)).sum())

    def test_unknown_surface_raises(self):
        with self.assertRaises(ValueError):
            sfx.footstep('lava', 1)

    def test_recorded_steps_cut_each_onset(self):
        with tempfile.TemporaryDirectory() as d:
            sr = sfx.SR
            x = np.zeros(int(sr * 4.0))
            for k in range(8):                                  # eight steps, 0.5 s apart
                s = sfx.footstep('stone', k)
                i = int((0.2 + 0.5 * k) * sr)
                x[i:i + len(s)] += s * (0.8 + 0.02 * k)
            src = os.path.join(d, 'walk.wav')
            sfx.save(x, src, lufs=-20)
            cuts = sfx.recorded_steps(src, n=6)
            self.assertEqual(len(cuts), 6)
            for c in cuts:
                self.assertTrue(0.3 * sr < len(c) <= 0.48 * sr)
            silent = os.path.join(d, 'silent.wav')
            sfx.save(np.zeros(sr) + 1e-6, silent, lufs=-60)
            self.assertLessEqual(len(sfx.recorded_steps(silent)), 6)


class Relevel(unittest.TestCase):
    def test_leaves_a_clip_on_target_and_fixes_one_off_it(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'step.mp3')
            sfx.save_short(sfx.footstep('gravel', 3), p, lufs=-24)
            before = open(p, 'rb').read()
            got = audio.relevel(p, -24)
            self.assertAlmostEqual(got, -24, delta=1.0)
            self.assertEqual(open(p, 'rb').read(), before)      # within 1 dB: untouched
            sfx.save_short(sfx.footstep('gravel', 3), p, lufs=-31)   # 7 dB under, as leaf_step_6 was
            got = audio.relevel(p, -24)
            self.assertAlmostEqual(got, -24, delta=0.6)
            self.assertAlmostEqual(audio.lufs(p), -24, delta=0.6)

    def test_refuses_a_target_that_is_not_a_number(self):
        with self.assertRaises(ValueError):
            audio.relevel('x.mp3', float('nan'))


if __name__ == '__main__':
    unittest.main()
