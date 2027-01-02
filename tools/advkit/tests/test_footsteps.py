import json
import os
import tempfile
import unittest

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
import numpy as np
from advkit import footsteps


def _take(period=0.55, n=9, sr=footsteps.SR, seed=3):
    """A stand-in walking take: n decaying noise bursts `period` apart over a faint floor."""
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 0.002, int(sr * (period * n + 0.6)))
    for k in range(n):
        i = int(sr * (0.2 + k * period))
        m = int(sr * 0.18)
        x[i:i + m] += rng.normal(0, 0.3, m) * np.exp(-np.linspace(0, 6, m)) * (0.8 + 0.2 * (k % 2))
    return x


class Cutting(unittest.TestCase):
    def test_period_found(self):
        self.assertAlmostEqual(footsteps.step_period(_take(0.55)), 0.55, delta=0.03)
        self.assertAlmostEqual(footsteps.step_period(_take(0.7)), 0.7, delta=0.03)

    def test_alternating_feet_give_one_step_not_two(self):
        # loud and soft feet (0.8 vs 1.0) still read as one step per period
        self.assertLess(footsteps.step_period(_take(0.45, n=10)), 0.6)

    def test_cuts_are_single_faded_steps(self):
        cuts = footsteps.cut_steps(_take(0.55, n=9), n=8)
        self.assertEqual(len(cuts), 8)
        for c in cuts:
            self.assertLessEqual(len(c), int(0.515 * footsteps.SR) + 1)      # secs + lead
            self.assertLess(abs(c[0]), 0.01)                 # faded in
            self.assertLess(abs(c[-1]), 0.01)                # faded out
            self.assertLess(np.argmax(np.abs(c)), int(0.06 * footsteps.SR))   # the onset is at the start

    def test_a_cut_stops_before_the_next_step(self):
        cuts = footsteps.cut_steps(_take(0.3, n=10), n=10, period=0.3, secs=0.5)
        self.assertGreaterEqual(len(cuts), 8)
        for c in cuts[:-1]:                                  # the last has no next step to stop before
            self.assertLessEqual(len(c), int(0.31 * footsteps.SR))


class Library(unittest.TestCase):
    def test_every_surface_has_steps_on_target(self):
        data = json.load(open(footsteps.INDEX))
        self.assertGreaterEqual(len(data["surfaces"]), 12)
        for s in data["surfaces"]:
            self.assertGreaterEqual(len(s["files"]), 6, s["name"])
            self.assertEqual(len(s["files"]), len(s["lufs"]), s["name"])
            for f, v in zip(s["files"], s["lufs"]):
                self.assertTrue(os.path.isfile(os.path.join(footsteps.LIBRARY, s["name"], f)), f"{s['name']}/{f}")
                self.assertLess(abs(v - footsteps.TARGET), 1.0, f"{s['name']}/{f}")
            self.assertTrue(os.path.isfile(os.path.join(footsteps.LIBRARY, s["source"])), s["name"])
            self.assertTrue(s["prompt"], s["name"])

    def test_unknown_surface(self):
        with self.assertRaises(KeyError):
            footsteps.steps("lava")


class UseSurface(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        lib = os.path.join(self.tmp.name, "lib")
        os.makedirs(os.path.join(lib, "tile"))
        for i in (1, 2, 3):
            with open(os.path.join(lib, "tile", f"step_0{i}.mp3"), "wb") as f:
                f.write(b"step%d" % i)
        self.index = os.path.join(lib, "index.json")
        with open(self.index, "w") as f:
            json.dump({"surfaces": [{"name": "tile", "files": ["step_01.mp3", "step_02.mp3", "step_03.mp3"]}]}, f)
        self.lib = lib
        self.adv = os.path.join(self.tmp.name, "adv")

    def tearDown(self):
        self.tmp.cleanup()

    def test_copies_and_returns_the_schema_block(self):
        block = footsteps.use_surface(self.adv, "tile", index=self.index, library=self.lib)
        self.assertEqual(block, {"sounds": ["audio/steps/tile_step_1.mp3", "audio/steps/tile_step_2.mp3",
                                            "audio/steps/tile_step_3.mp3"], "volume": 0.4})
        with open(os.path.join(self.adv, "audio", "steps", "tile_step_2.mp3"), "rb") as f:
            self.assertEqual(f.read(), b"step2")

    def test_count_prefix_dest_and_volume(self):
        block = footsteps.use_surface(self.adv, "tile", dest="audio/floor", volume=0.3, count=2, prefix="kitchen",
                                      index=self.index, library=self.lib)
        self.assertEqual(block["sounds"], ["audio/floor/kitchen_step_1.mp3", "audio/floor/kitchen_step_2.mp3"])
        self.assertEqual(block["volume"], 0.3)
        self.assertFalse(os.path.exists(os.path.join(self.adv, "audio", "floor", "kitchen_step_3.mp3")))

    def test_count_of_one_refused(self):
        with self.assertRaises(ValueError):
            footsteps.use_surface(self.adv, "tile", count=1, index=self.index, library=self.lib)

    def test_rerun_leaves_same_files_alone(self):
        footsteps.use_surface(self.adv, "tile", index=self.index, library=self.lib)
        p = os.path.join(self.adv, "audio", "steps", "tile_step_1.mp3")
        t = os.path.getmtime(p)
        os.utime(p, (t - 100, t - 100))
        footsteps.use_surface(self.adv, "tile", index=self.index, library=self.lib)
        self.assertEqual(os.path.getmtime(p), t - 100)


if __name__ == "__main__":
    unittest.main()
