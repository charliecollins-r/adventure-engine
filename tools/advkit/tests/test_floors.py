"""advkit.floors: a painted magenta floor turned into walk_area.floor, and checked."""
import os
import tempfile
import unittest
import numpy as np
from PIL import Image, ImageDraw
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import floors


def painted_room(size=(1920, 1080)):
    """A grey room with a magenta floor trapezoid and a 'table' (grey hole) standing on it."""
    im = Image.new("RGB", size, (90, 80, 70))
    d = ImageDraw.Draw(im)
    W, H = size
    d.polygon([(W * 0.2, H * 0.6), (W * 0.8, H * 0.6), (W * 0.95, H * 0.98), (W * 0.05, H * 0.98)], fill=(255, 0, 255))
    d.rectangle([W * 0.45, H * 0.62, W * 0.6, H * 0.75], fill=(120, 100, 80))      # a table's base on the floor
    return im


class FromMask(unittest.TestCase):
    def test_trace_is_inside_and_inset(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "floor.png")
            painted_room().save(p)
            floor = floors.floor_from_mask(p, inset=14)
            self.assertGreaterEqual(len(floor), 4)
            self.assertLess(len(floor), 60)
            ys = [y for _, y in floor]
            # the painted floor runs from y = 0.6 * 720 = 432 to 0.98 * 720 = 705.6 in 960x720 units
            self.assertGreaterEqual(min(ys), 432 + 10)
            self.assertLessEqual(max(ys), 706 - 10)
            # the table's base (x 432..576, y 446..540) is not floor
            self.assertFalse(floors.point_in(500, 500, floor))
            self.assertEqual(floors.check_floor(floor, p, inset=8), [])

    def test_check_finds_a_floor_under_the_table(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "floor.png")
            painted_room().save(p)
            generous = [[200, 440], [760, 440], [900, 700], [60, 700]]     # straight across the table
            bad = floors.check_floor(generous, p, inset=8)
            self.assertTrue(bad)
            self.assertTrue(any(430 <= x <= 580 and 440 <= y <= 545 for x, y in bad))

    def test_islands_become_blocked(self):
        a = np.zeros((720, 960), np.uint8)
        a[300:700, 100:860] = 255
        a[450:550, 400:560] = 0                           # a table in the middle of the room
        wa = floors.walk_area_from_mask(floors.floor_mask(a), inset=14)
        self.assertEqual(len(wa["blocked"]), 1)
        self.assertFalse(floors.point_in(480, 500, wa["floor"]) and not floors.point_in(480, 500, wa["blocked"][0]))
        self.assertTrue(floors.point_in(480, 500, wa["blocked"][0]))
        self.assertTrue(all(floors.point_in(x, y, wa["floor"]) for x, y in wa["blocked"][0]))

    def test_black_and_white_mask(self):
        a = np.zeros((360, 480), np.uint8)
        a[200:340, 40:440] = 255
        floor = floors.floor_from_mask(floors.floor_mask(a), inset=14)
        xs = [x for x, _ in floor]
        self.assertGreaterEqual(min(xs), 80 + 10)       # 40 px of 480 = 80 units of 960

    def test_nothing_left_raises(self):
        a = np.zeros((72, 96), np.uint8)
        a[30:32, 10:80] = 255                             # a sliver thinner than the inset
        with self.assertRaises(ValueError):
            floors.floor_from_mask(floors.floor_mask(a), inset=14)


def dithered_room():
    """A 240x135 pixel-art room shown at 4x (960x540 painting pixels, like a 480x270 game at 2x): a back wall in a
    black-and-white checker (its average is the floor's grey), a floor in a two-grey Bayer checker below a 1-cell dark
    outline, a floor-grey crate standing on the floor and a dark drain lying in it, and a few stain specks."""
    w, h = 240, 135
    yy, xx = np.mgrid[0:h, 0:w]
    checker = (xx + yy) % 2 == 0
    low = np.zeros((h, w, 3), np.uint8)
    low[:] = np.where(checker[..., None], (20, 20, 20), (235, 235, 235))          # the wall: averages to grey
    floor = yy >= 80
    low[floor] = np.where(checker[floor][:, None], (120, 120, 128), (140, 140, 148))  # the dithered floor
    low[79, :] = (30, 25, 25)                                                      # outline at the wall's foot
    low[95:110, 30:60] = (130, 130, 138)                                          # a crate the floor's colour
    low[94, 30:60] = low[110, 30:60] = (30, 25, 25)
    low[115:120, 150:170] = (40, 40, 45)                                          # a drain grate in the floor
    low[100, 200] = low[125, 120] = (90, 60, 40)                                  # stain specks
    return np.repeat(np.repeat(low, 4, 0), 4, 1)


class FromPainting(unittest.TestCase):
    """floor_mask_from_painting: the agent's mask, flood-filled from seeds."""

    def test_dithered_floor_fills_and_the_wall_does_not(self):
        img = dithered_room()
        m = floors.floor_mask_from_painting(img, [(480, 650)], grid=4)
        self.assertEqual(m.shape, (720, 960))
        # floor rows start at cell 81 of 135 -> 81/135*720 = 432 units; the wall above stays out
        self.assertFalse(m[:420].any())
        self.assertTrue(m[450:700, 400:900].mean() > 0.97)
        # the specks are filled (smaller than max_hole); the crate's outline keeps it out unless it is excluded
        self.assertTrue(m[int(100 / 135 * 720), int(200 / 240 * 960)])

    def test_exclude_cuts_floor_coloured_furniture_and_include_lets_a_drain_in(self):
        img = dithered_room()
        crate = [120, 500, 125, 90]                                    # 960x720 units round cells x 30..60, y 94..110
        drain = [600, 610, 82, 32]
        m = floors.floor_mask_from_painting(img, [(480, 650)], grid=4, exclude=[crate], include=[drain])
        self.assertFalse(m[540, 180])                                  # inside the crate
        self.assertTrue(m[625, 640])                                   # on the drain
        m2 = floors.floor_mask_from_painting(img, [(480, 650)], grid=4)
        self.assertFalse(m2[625, 640])                                 # without include the drain is a hole
        wa = floors.walk_area_from_mask(m2, inset=14)
        self.assertEqual(len(wa["blocked"]), 1)                       # ... which the trace turns into `blocked`

    def test_grid_auto_finds_the_cells(self):
        img = dithered_room()
        a = floors.floor_mask_from_painting(img, [(480, 650)], grid="auto")
        b = floors.floor_mask_from_painting(img, [(480, 650)], grid=4)
        self.assertGreater((a == b).mean(), 0.99)

    def test_out_is_a_magenta_mask_that_reads_back_the_same(self):
        img = dithered_room()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "room.png")
            m = floors.floor_mask_from_painting(img, [(480, 650)], grid=4, include=[[600, 610, 82, 32]], out=p)
            self.assertEqual(Image.open(p).size, (960, 540))           # the painting's own size
            self.assertTrue(np.array_equal(floors.floor_mask(p), m))
            wa = floors.walk_area_from_mask(p, inset=(30, 14))
            self.assertEqual(floors.check_floor(wa["floor"], p, inset=(30, 14)), [])
            self.assertGreaterEqual(min(y for _, y in wa["floor"]), 432 + 14)

    def test_painterly_picture_without_a_grid(self):
        im = painted_room((960, 540))
        a = np.asarray(im).copy()
        a[a[..., 1] == 0] = (150, 140, 120)                            # the magenta floor becomes a painted floor
        m = floors.floor_mask_from_painting(a, [(300, 650)], smooth=5)
        self.assertTrue(m[650, 300] and not m[200, 300])
        self.assertFalse(m[490, 500])                                  # the table's base (another colour) is out

    def test_seed_off_the_floor_raises(self):
        img = dithered_room()
        with self.assertRaises(ValueError):
            floors.floor_mask_from_painting(img, [(480, 2000 / 3)], grid=4, exclude=[[0, 0, 960, 720]])


if __name__ == "__main__":
    unittest.main()
