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


if __name__ == "__main__":
    unittest.main()
