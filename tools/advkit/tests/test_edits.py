"""advkit.edits: a generated edit merged back into its painting, only where it was meant to change."""
import unittest

import cv2
import numpy as np

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import edits


def painting(seed=1, H=400, W=700):
    rng = np.random.default_rng(seed)
    img = cv2.resize(rng.integers(0, 255, (H // 8, W // 8, 3), dtype=np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)
    for _ in range(120):   # corners for ORB to find
        x, y = int(rng.integers(0, W - 20)), int(rng.integers(0, H - 20))
        cv2.rectangle(img, (x, y), (x + int(rng.integers(5, 20)), y + int(rng.integers(5, 20))),
                      tuple(int(c) for c in rng.integers(0, 255, 3)), -1)
    return img


class Merge(unittest.TestCase):
    def test_crop_is_placed_back_and_only_the_mask_changes(self):
        orig = painting()
        ox, oy, w, h = 300, 150, 240, 160
        crop = orig[oy:oy + h, ox:ox + w].copy()
        crop[60:100, 80:160] = (0, 0, 255)                     # the "edit": a red block inside the hole
        region = np.zeros(orig.shape[:2], np.uint8)
        region[oy + 60:oy + 100, ox + 80:ox + 160] = 1
        out, info = edits.merge(orig, crop, region, crop_origin=(ox, oy), feather=1, grow=2)
        self.assertGreaterEqual(info['inliers'], 12)
        self.assertLess(abs(info['homography'][0, 2] - ox), 1.5)
        self.assertLess(abs(info['homography'][1, 2] - oy), 1.5)
        self.assertLess(np.abs(out[oy + 70:oy + 90, ox + 90:ox + 150].astype(int) - (0, 0, 255)).max(), 8)
        far = np.ones(orig.shape[:2], bool)
        far[oy + 50:oy + 110, ox + 70:ox + 170] = False
        self.assertTrue(np.array_equal(out[far], orig[far]))

    def test_rescaled_crop_aligns(self):
        orig = painting(2)
        ox, oy, w, h = 200, 100, 300, 200
        crop = cv2.resize(orig[oy:oy + h, ox:ox + w], (450, 300), interpolation=cv2.INTER_CUBIC)
        region = np.zeros(orig.shape[:2], np.uint8)
        region[oy + 80:oy + 120, ox + 100:ox + 200] = 1
        out, info = edits.merge(orig, crop, region, crop_origin=(ox, oy), feather=1, grow=2)
        self.assertLess(abs(info['homography'][0, 0] - 2 / 3), 0.02)
        self.assertLess(info['resid'], 6)
        diff = np.abs(out.astype(int) - orig.astype(int))[oy + 80:oy + 120, ox + 100:ox + 200].mean()
        self.assertLess(diff, 12)          # the same picture went back in the same place

    def test_full_size_edit_with_mask(self):
        orig = painting(3)
        edit = orig.copy()
        edit[200:260, 100:220] = (255, 0, 0)
        region = np.zeros(orig.shape[:2], np.uint8)
        region[200:260, 100:220] = 1
        out, _ = edits.merge(orig, edit, region, feather=1, grow=1)
        self.assertLess(np.abs(out[210:250, 110:210].astype(int) - (255, 0, 0)).max(), 8)
        self.assertTrue(np.array_equal(out[:150], orig[:150]))

    def test_unalignable_edit_raises(self):
        orig = painting(4)
        flat = np.full_like(orig, 128)
        region = np.zeros(orig.shape[:2], np.uint8)
        region[10:20, 10:20] = 1
        with self.assertRaises(ValueError):
            edits.merge(orig, flat, region)


class Steps(unittest.TestCase):
    def test_magenta_and_region_from_mask(self):
        mask = np.zeros((40, 60, 3), np.uint8)
        mask[10:20, 5:25] = (255, 0, 255)
        mask[30:35, 30:40] = (255, 0, 200)                    # not quite magenta: not part of the region
        self.assertEqual(int(edits.magenta(mask).sum()), 200)
        big = edits.region_from_mask(mask, (80, 120))          # a half-size mask is scaled up, nearest neighbour
        self.assertEqual(big.shape, (80, 120))
        self.assertEqual(int(big.sum()), 800)
        placed = edits.region_from_mask(mask, (100, 200), crop_origin=(50, 30))   # a crop's mask, placed
        self.assertEqual(int(placed[40:50, 55:75].sum()), 200)
        self.assertEqual(int(placed.sum()), 200)

    def test_keep_outside_leaves_a_margin(self):
        region = np.zeros((100, 100), np.uint8)
        region[40:60, 40:60] = 1
        keep = edits.keep_outside(region, margin=5)
        self.assertEqual(keep[50, 50], 0)
        self.assertEqual(keep[50, 36], 0)                      # within 5 px: not matched on
        self.assertEqual(keep[50, 34], 255)

    def test_changed_near_only_inside_the_box(self):
        orig = np.zeros((100, 100, 3), np.uint8)
        edit = orig.copy()
        edit[20:40, 20:40] = 200                               # changed inside the box
        edit[70:90, 70:90] = 200                               # changed outside it: ignored
        ch = edits.changed_near(orig, edit, (10, 10, 50, 50), grow_px=0, close_px=0)
        self.assertEqual(int(ch.sum()), 400)
        self.assertEqual(int(ch[70:90, 70:90].sum()), 0)

    def test_weight_and_blend(self):
        orig = np.zeros((60, 60, 3), np.uint8)
        edit = np.full((60, 60, 3), 200, np.uint8)
        region = np.zeros((60, 60), np.uint8)
        region[20:40, 20:40] = 1
        w = edits.weight(region, grow_px=3, feather=1)
        out = edits.blend(orig, edit, w)
        self.assertEqual(out[30, 30, 0], 200)                  # the middle of the region: the edit
        self.assertEqual(out[2, 2, 0], 0)                      # far away: the original
        self.assertTrue(0 < out[30, 19, 0] < 200)              # the edge: feathered


if __name__ == "__main__":
    unittest.main()


def test_recolour_dot_changes_only_the_dot():
    from advkit.edits import recolour_dot
    img = np.full((60, 60, 3), (190, 180, 160), np.uint8)               # a grey-beige panel
    cv2.circle(img, (30, 30), 8, (240, 200, 40), -1)                     # a yellow button (RGB)
    out, (x, y, n) = recolour_dot(img, (31, 29), (25, 50), 234)          # to pink
    assert abs(x - 30) < 1 and abs(y - 30) < 1 and n > 100
    r, g, b = out[30, 30].astype(int)
    assert r > g and b > g                                               # pink: red and blue over green
    assert (out[:, :15] == img[:, :15]).all() and (out[50:] == img[50:]).all()   # the panel is untouched
    import pytest
    with pytest.raises(ValueError):
        recolour_dot(img, (10, 10), (25, 50), 234)                       # no dot there


class MatchSharpness(unittest.TestCase):
    def test_a_soft_edit_is_sharpened_to_the_paint_around_the_box(self):
        orig = painting(3)
        soft = cv2.GaussianBlur(orig, (0, 0), 1.0)          # a generator's re-render: the same paint, softer
        box = (250, 120, 450, 280)
        e = lambda img, m: edits.edge_energy(img, m)
        ring = np.zeros(orig.shape[:2], bool)
        ring[80:320, 210:490] = True
        ring[120:280, 250:450] = False
        self.assertLess(e(soft, ring), 0.8 * e(orig, ring))
        sharp, amount = edits.match_sharpness(soft, orig, box)
        self.assertGreater(amount, 0)
        self.assertAlmostEqual(e(sharp, ring) / e(orig, ring), 1.0, delta=0.05)

    def test_an_edit_as_sharp_as_the_painting_is_left_alone(self):
        orig = painting(4)
        same, amount = edits.match_sharpness(orig, orig, (250, 120, 450, 280))
        self.assertEqual(amount, 0.0)
        self.assertTrue(np.array_equal(same, orig))


class PatchFill(unittest.TestCase):
    def stripes(self):
        """A pixel-art 'sky': horizontal bands of four palette colours with a dither row, repeating every 8 columns."""
        pal = np.array([[30, 40, 80], [60, 70, 120], [90, 90, 150], [200, 180, 120]], np.uint8)
        H, W = 40, 64
        idx = (np.arange(H)[:, None] // 5 + (np.arange(W)[None, :] % 8 == 0)) % 3
        return pal[idx], pal

    def test_a_hole_in_a_repeating_texture_comes_back_exactly(self):
        img, _ = self.stripes()
        hole = np.zeros(img.shape[:2], bool)
        hole[12:24, 20:36] = True
        broken = img.copy()
        broken[hole] = (250, 220, 150)                     # a beam across it
        out = edits.patch_fill(broken, hole, np.ones_like(hole))
        self.assertTrue(np.array_equal(out, img))
        self.assertTrue(np.array_equal(broken[hole], np.full((hole.sum(), 3), (250, 220, 150))))   # input untouched

    def test_only_colours_from_the_source_are_used(self):
        img, pal = self.stripes()
        img[:, 50:] = pal[3]                               # a warm block the source excludes
        hole = np.zeros(img.shape[:2], bool)
        hole[10:20, 10:30] = True
        source = np.ones_like(hole)
        source[:, 46:] = False
        out = edits.patch_fill(img, hole, source)
        filled = {tuple(c) for c in out[hole]}
        self.assertTrue(filled <= {tuple(c) for c in pal[:3]})

    def test_same_row_keeps_a_horizon_on_its_row(self):
        H, W = 30, 60
        img = np.zeros((H, W, 3), np.uint8)
        img[:15] = (40, 50, 90)
        img[15:] = (20, 80, 90)
        hole = np.zeros((H, W), bool)
        hole[10:20, 25:35] = True
        out = edits.patch_fill(img, hole, np.ones_like(hole), row_window=6, same_row=lambda y: 8 <= y <= 22)
        self.assertTrue(np.array_equal(out, img))

    def test_no_source_raises(self):
        img, _ = self.stripes()
        hole = np.zeros(img.shape[:2], bool)
        hole[5:10, 5:10] = True
        with self.assertRaises(ValueError):
            edits.patch_fill(img, hole, np.zeros_like(hole))
