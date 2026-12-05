"""advkit.refs.gait / walk_guide and advkit.sprites.standin_hero: the stand-in hero and the walk guide that asks for
the real one walk the same standard cycle (strides on 0 and columns / 2, a planted foot that never slides)."""
import json
import os
import tempfile
import unittest

import numpy as np
from PIL import Image
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import refs, sprites


class Gait(unittest.TestCase):
    def test_strides_on_zero_and_half(self):
        g = refs.gait(6, stride=60, lift=12)
        for k, front in ((0, "near"), (3, "far")):
            (nx, nl), (fx, fl), standing = g[k]
            self.assertEqual((nl, fl), (0.0, 0.0))                     # both feet down
            self.assertAlmostEqual(abs(nx - fx), 60)                    # a whole stride apart
            self.assertEqual(standing, front)
            self.assertGreater(nx if front == "near" else fx, 0)       # that leg in front
        self.assertEqual([f[2] for f in g], ["near", "near", "near", "far", "far", "far"])

    def test_planted_foot_moves_back_evenly(self):
        for columns in (4, 6, 8):
            g = refs.gait(columns, stride=60, lift=12)
            half = columns // 2
            near = [f[0] for f in g]
            for k in range(half):                                       # the near foot is planted 0 .. half
                self.assertEqual(near[k][1], 0.0)
                self.assertAlmostEqual(near[k][0] - near[k + 1][0] if k + 1 < columns else 0, 60 / half)
            swing = [near[k][1] for k in range(half + 1, columns)]
            self.assertTrue(all(0 < s <= 12 for s in swing))            # off the ground, never above `lift`
            self.assertLess(swing[0], swing[-1] + 1e-9)                 # heel first: lowest on the settle

    def test_bad_columns(self):
        for c in (3, 5, 2):
            with self.assertRaises(ValueError):
                refs.gait(c)


class WalkGuide(unittest.TestCase):
    def test_cells_and_lines(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "g", "walk_guide.png")
            img = refs.walk_guide(400, head_frac=0.2, out=out)
            self.assertTrue(os.path.exists(out))
            a = np.asarray(img).astype(int)
            self.assertEqual(img.width, round(400 * 0.62) * 6)
            rows = lambda col: [y for y in range(a.shape[0]) if (np.abs(a[y, :, :] - col).sum(1) < 40).mean() > 0.5]
            head, chin, sole = rows((220, 50, 50)), rows((240, 150, 30)), rows((40, 110, 230))
            self.assertTrue(head and chin and sole)
            self.assertAlmostEqual(chin[0] - head[0], 0.2 * 400, delta=3)
            self.assertAlmostEqual(sole[0] - head[0], 400, delta=3)
            # every cell has a foot (dark or pale) on the sole line
            for k in range(6):
                cell = a[sole[0] - 8:sole[0] - 1, k * 248:(k + 1) * 248]
                self.assertTrue((cell.sum(2) < 600).any(), f"cell {k} has no foot on the ground")

    def test_too_small(self):
        with self.assertRaises(ValueError):
            refs.walk_guide(20)


class StandinHero(unittest.TestCase):
    def test_sheets_and_sidecar(self):
        with tempfile.TemporaryDirectory() as d:
            m = sprites.standin_hero(240, out_dir=d, columns=6)
            self.assertEqual(m["columns"], {"idle": 4, "walk": 6, "talk": 4})
            self.assertEqual(m["plants"], [0, 3])
            self.assertEqual(m["stride_px"], 60)
            W, H = m["frame_width"], m["frame_height"]
            self.assertEqual(H, 240)
            side = json.load(open(os.path.join(d, "hero.json")))
            self.assertEqual(side["files"]["walk"], "hero_walk.png")
            for k, n in m["columns"].items():
                im = Image.open(os.path.join(d, f"hero_{k}.png"))
                self.assertEqual(im.size, (W * n, H))
                a = np.asarray(im)[..., 3]
                for c in range(n):
                    f = a[:, c * W:(c + 1) * W]
                    self.assertTrue((f[-1] > 0).any(), f"{k} {c}: soles not on the bottom row")
                    self.assertFalse((f[0] > 0).any(), f"{k} {c}: head cut off at the top")
                    self.assertFalse((f[:, 0] > 0).any() or (f[:, -1] > 0).any(), f"{k} {c}: touches the side")

    def test_walk_strides_span_the_stride(self):
        m = sprites.standin_hero(240)
        W = m["frame_width"]
        a = m["sheets"]["walk"][..., 3]
        spans = []
        for c in range(6):
            xs = np.nonzero(a[-3, c * W:(c + 1) * W])[0]
            spans.append(xs.max() - xs.min())
        self.assertGreater(spans[0], 60)              # both boots on the ground, a stride apart
        self.assertGreater(spans[3], 60)
        self.assertLess(spans[2], spans[0])           # the pass: one boot on the ground

    def test_talk_mouths_differ(self):
        t = sprites.standin_hero(120)["sheets"]["talk"].astype(int)
        W = t.shape[1] // 4
        frames = [t[:, i * W:(i + 1) * W] for i in range(4)]
        for i in range(1, 4):
            self.assertGreater(np.abs(frames[i] - frames[0]).sum(), 0)


if __name__ == "__main__":
    unittest.main()
