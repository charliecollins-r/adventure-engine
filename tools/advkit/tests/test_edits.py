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


class SeamReport(unittest.TestCase):
    def sky(self, H=90, W=160, seed=3):
        """A pixel-art 'sky': ragged cloud blobs of three palette colours over a darkening gradient, one value a pixel."""
        rng = np.random.default_rng(seed)
        pal = np.array([[34, 40, 70], [60, 66, 110], [96, 98, 150]], np.float64)
        noise = cv2.resize(rng.random((H // 6, W // 6)), (W, H), interpolation=cv2.INTER_CUBIC)
        idx = np.clip((noise * 3).astype(int), 0, 2)
        img = pal[idx] - np.arange(H)[:, None, None] * 0.15
        return np.clip(img, 0, 255).astype(np.uint8)

    def box(self):
        hole = np.zeros((90, 160), bool)
        hole[20:70, 100:140] = True
        return hole

    def test_a_clean_picture_reports_nothing(self):
        img = self.sky()
        self.assertEqual(edits.seam_report(img, self.box()), [])

    def test_a_lighter_block_is_a_box_with_seams_on_its_straight_rim(self):
        img = self.sky()
        hole = self.box()
        broken = img.copy()
        broken[hole] = np.clip(img[hole].astype(int) + 30, 0, 255)
        found = edits.seam_report(broken, hole)
        kinds = {f["kind"] for f in found}
        self.assertIn("box", kinds)
        seams = {(f["axis"], f["at"]) for f in found if f["kind"] == "seam"}
        self.assertIn(("v", 140), seams)                   # the right edge, as Halfmoon's ship hole had
        self.assertIn(("h", 20), seams)                    # the flat top
        self.assertTrue(np.array_equal(broken[~hole], img[~hole]))   # untouched

    def test_a_flat_fill_is_smooth(self):
        img = self.sky()
        hole = self.box()
        flat = img.copy()
        flat[hole] = np.round(img[hole].reshape(-1, 3).mean(0)).astype(np.uint8)
        self.assertIn("smooth", {f["kind"] for f in edits.seam_report(flat, hole)})

    def test_a_patch_filled_hole_is_clean(self):
        img = self.sky()
        hole = self.box()
        broken = img.copy()
        broken[hole] = (250, 220, 150)
        out = edits.patch_fill(broken, hole, np.ones_like(hole), half=4)
        self.assertEqual([f for f in edits.seam_report(out, hole) if f["kind"] != "smooth"], [])

    def test_a_real_edge_that_carries_on_is_left_alone_when_ignored(self):
        img = self.sky()
        img[:, :60] = (10, 10, 12)                          # a tower
        hole = np.zeros((90, 160), bool)
        hole[20:70, 60:90] = True                           # a hole right against it
        out = img.copy()
        out[hole] = img[20:70, 90:120].reshape(-1, 3)       # its own sky, shifted
        tower = np.zeros_like(hole)
        tower[:, :60] = True
        self.assertFalse(any(f["kind"] == "seam" and f["axis"] == "v" and f["at"] == 60
                             for f in edits.seam_report(out, hole, ignore=tower)))

    def plain(self, H=90, W=160):
        """A plain night sky (Halfmoon's win card round the schooner): one navy, a pixel of dither every few columns."""
        img = np.zeros((H, W, 3), np.uint8)
        img[:] = (57, 70, 114)
        img[::3, ::5] = (55, 69, 112)
        return img

    def test_a_dark_scrap_left_in_a_plain_fill_is_residue(self):
        img = self.plain()
        hole = self.box()
        broken = img.copy()
        broken[40:46, 110:126] = (37, 46, 77)               # a dark stroke of the old ship's rigging, 96 px
        found = [f for f in edits.seam_report(broken, hole) if f["kind"] == "residue"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["tone"], "dark")
        self.assertEqual(found[0]["box"], [110, 40, 126, 46])
        self.assertEqual(found[0]["px"], 96)
        self.assertLess(found[0]["step"], -12)
        self.assertEqual([f for f in edits.seam_report(img, hole) if f["kind"] == "residue"], [])

    def test_a_light_speck_is_residue_and_a_tiny_one_is_not(self):
        img = self.plain()
        hole = self.box()
        broken = img.copy()
        broken[30:34, 105:110] = (100, 104, 158)            # a lavender cloud rim copied in, 20 px
        broken[60:62, 130:132] = (100, 104, 158)            # a 4-px fleck: under residue_px
        found = [f for f in edits.seam_report(broken, hole) if f["kind"] == "residue"]
        self.assertEqual([(f["tone"], f["box"]) for f in found], [("light", [105, 30, 110, 34])])

    def test_a_scrap_outside_the_hole_or_ignored_is_not_residue(self):
        img = self.plain()
        hole = self.box()
        broken = img.copy()
        broken[40:46, 30:46] = (37, 46, 77)                 # the picture's own stroke, outside the fill
        broken[40:46, 110:126] = (37, 46, 77)               # her rigging, drawn over the fill and ignored
        ign = np.zeros_like(hole)
        ign[40:46, 110:126] = True
        self.assertEqual([f for f in edits.seam_report(broken, hole, ignore=ign) if f["kind"] == "residue"], [])

    def test_cloud_texture_carried_into_a_fill_is_not_residue(self):
        img = self.sky()
        hole = self.box()
        broken = img.copy()
        broken[hole] = (250, 220, 150)
        out = edits.patch_fill(broken, hole, np.ones_like(hole), half=4)
        self.assertEqual([f for f in edits.seam_report(out, hole) if f["kind"] == "residue"], [])

    def test_shapes_are_checked(self):
        with self.assertRaises(ValueError):
            edits.seam_report(np.zeros((4, 4), np.uint8), np.zeros((4, 4), bool))
