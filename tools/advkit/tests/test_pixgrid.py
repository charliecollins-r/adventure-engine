"""advkit.pixgrid: a synthetic 'Gemini pixel art' picture (big cells of 2.87 raw pixels, soft edges) read back
exactly on its own grid."""
import unittest
import numpy as np
from scipy import ndimage
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import pixgrid as P


def gemini_like(low, step, offset=0.0, blur=0.35):
    """Draw a low-res picture with cells of `step` raw pixels (non-integer), starting at `offset`, then soften the
    edges between cells as a generator does."""
    h, w = low.shape[:2]
    H, W = int((h * step) + offset), int((w * step) + offset)
    ys = np.clip(((np.arange(H) - offset) / step).astype(int), 0, h - 1)
    xs = np.clip(((np.arange(W) - offset) / step).astype(int), 0, w - 1)
    raw = low[ys][:, xs].astype(float)
    return ndimage.gaussian_filter(raw, sigma=(blur, blur, 0)).round().clip(0, 255).astype(np.uint8)


class GridReading(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(7)
        self.low = rng.choice(np.array([[20, 30, 40], [200, 60, 50], [240, 220, 90], [60, 160, 80], [90, 90, 200]]),
                              size=(40, 60)).astype(np.uint8)

    def test_period_and_exact_readback(self):
        raw = gemini_like(self.low, 2.87, offset=1.3)
        sx, sy, ox, oy = P.grid_of(raw)
        self.assertAlmostEqual(sx, 2.87, delta=0.02)
        self.assertAlmostEqual(sy, 2.87, delta=0.02)
        out = P.sample(raw, sx, sy, ox, oy)
        # the read picture matches the low-res original cell for cell (allowing one cell lost at an edge)
        best = 0.0
        for dy in (0, 1):
            for dx in (0, 1):
                a = out[dy:dy + 38, dx:dx + 58].astype(int)
                for ey in (0, 1):
                    for ex in (0, 1):
                        b = self.low[ey:ey + 38, ex:ex + 58].astype(int)
                        best = max(best, float((np.abs(a - b).max(2) <= 12).mean()))
        self.assertGreater(best, 0.97)

    def test_averaging_is_worse(self):
        """The reason this module exists: an averaging resize onto the game size mixes cells."""
        raw = gemini_like(self.low, 2.87, offset=1.3)
        from PIL import Image
        avg = np.asarray(Image.fromarray(raw).resize((60, 40), Image.BOX))
        colours_avg = len(np.unique(avg.reshape(-1, 3), axis=0))
        low, _ = P.read(raw)
        colours_grid = len(np.unique(low.reshape(-1, 3), axis=0))
        self.assertGreater(colours_avg, colours_grid * 3)

    def test_given_step_and_cells(self):
        rgba = np.dstack([gemini_like(self.low, 4.0), np.full((160, 240), 255, np.uint8)])
        rgba[:8, :8, 3] = 0
        grid = P.grid_of(rgba[..., :3], step=4.0)
        self.assertEqual(grid[:2], (4.0, 4.0))
        out = P.cells(rgba, grid)
        self.assertEqual(out.shape[:2], (40, 60))
        self.assertTrue(set(np.unique(out[..., 3])) <= {0, 255})
        self.assertTrue((out[0, 0] == 0).all())


class Crispness(unittest.TestCase):
    def test_flat_share(self):
        low = np.random.default_rng(3).integers(0, 255, (27, 48, 3)).astype(np.uint8)
        crisp = P.upscale(low, 4)
        self.assertEqual(P.flat_share(crisp, 4), 1.0)
        from PIL import Image
        blurred = np.asarray(Image.fromarray(low).resize((48 * 4 + 3, 27 * 4 + 2), Image.BILINEAR))
        self.assertLess(P.flat_share(blurred, 4), 0.5)

    def test_upscale_refuses_fractions_and_fit(self):
        with self.assertRaises(ValueError):
            P.upscale(np.zeros((2, 2, 3)), 2.5)
        low = np.zeros((272, 483, 3), np.uint8)
        self.assertEqual(P.fit(low, (480, 270)).shape, (270, 480, 3))
        self.assertEqual(P.fit(np.zeros((268, 478, 3), np.uint8), (480, 270)).shape, (270, 480, 3))

    def test_soft_alpha(self):
        a = np.zeros((4, 4, 4), np.uint8)
        a[0, 0, 3] = 255
        a[1, 1, 3] = 128
        self.assertEqual(P.soft_alpha(a), 1)


if __name__ == "__main__":
    unittest.main()


class SameGrid(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(11)
        self.low = rng.choice(np.array([[20, 30, 40], [200, 60, 50], [240, 220, 90], [60, 160, 80], [90, 90, 200]]),
                              size=(40, 60)).astype(np.uint8)

    def test_same_pixel_size_passes_a_coarser_one_is_refused(self):
        room = gemini_like(self.low, 2.87, offset=0.6)
        twin = gemini_like(self.low[::-1], 2.90, offset=1.1)     # another room, 1% off: the same grid
        ok, p, ref = P.same_grid(twin, room)
        self.assertTrue(ok)
        self.assertAlmostEqual(ref, 2.87, delta=0.03)
        marsh = gemini_like(self.low, 3.58, offset=0.2)          # Blackmarsh's marsh: painted on a coarser grid
        ok, p, ref = P.same_grid(marsh, room)
        self.assertFalse(ok)
        self.assertAlmostEqual(p, 3.58, delta=0.03)
        ok, _, _ = P.same_grid(marsh, room, tol=0.3)             # a looser tolerance lets it through
        self.assertTrue(ok)

    def test_one_axis(self):
        room = gemini_like(self.low, 2.87)
        ok, p, _ = P.same_grid(room, room, axes=(0,))
        self.assertTrue(ok)
        self.assertAlmostEqual(p, 2.87, delta=0.03)
