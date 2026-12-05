import unittest

import numpy as np

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import walk


def frame(feet, w=120, h=100, body=(40, 80)):
    """A keyed RGBA cell: a body block, and feet as (x0, x1, lift) blocks ending `lift` px above the floor row."""
    a = np.zeros((h, w, 4), np.uint8)
    a[10:70, body[0]:body[1]] = 255
    floor = h - 5
    for x0, x1, lift in feet:
        a[70:floor + 1 - lift, x0:x1 + 1] = 255
    return a


class Numbers(unittest.TestCase):
    def test_the_pilot(self):
        n = walk.numbers(19.8)
        self.assertEqual(n["walk_speed"], 107)
        self.assertEqual(n["frame_rate"], 6.7)          # capped at 3.35 steps a second
        self.assertEqual(n["seconds_across"], 9.0)
        self.assertEqual(n["slide_pct"], 61)

    def test_gus_is_planted(self):
        n = walk.numbers(60, columns=6, seconds_across=960 / 130)
        self.assertEqual(n["walk_speed"], 130)
        self.assertEqual(n["frame_rate"], 6.5)
        self.assertEqual(n["slide_pct"], 0)
        self.assertAlmostEqual(n["steps_per_second"], 2.17, places=2)

    def test_ten_percent_faster(self):
        a, b = walk.numbers(30), walk.numbers(30, seconds_across=9.0 / 1.1)
        self.assertAlmostEqual(b["walk_speed"] / a["walk_speed"], 1.1, delta=0.02)

    def test_refuses_odd_columns_and_zero(self):
        with self.assertRaises(ValueError):
            walk.numbers(20, columns=5)
        with self.assertRaises(ValueError):
            walk.numbers(0)


class Measure(unittest.TestCase):
    def test_planted_and_swing(self):
        frames = [
            frame([(30, 45, 0), (80, 95, 0)]),      # stride: both down
            frame([(50, 65, 0), (70, 80, 12)]),     # pass: one foot lifted
            frame([(20, 35, 0), (70, 85, 0)]),      # stride again, everything moved back
        ]
        m = walk.measure(frames)
        self.assertEqual(m[0]["swing_lift"], 0)
        self.assertEqual(m[1]["swing_lift"], 12)
        self.assertEqual(m[1]["planted_x"], 57.5)
        self.assertEqual(m[1]["planted_lift"], 0)
        self.assertIsNone(m[0]["planted_dx"])
        self.assertEqual(len(m[0]["feet"]), 2)
        # the front foot at frame 0 (x 87.5) is the back foot at frame 2 (x 27.5): 60 px, at scale 0.5 = 30 units
        self.assertEqual(walk.footfall(m, plants=(0, 2), scale=0.5), 30.0)

    def test_empty_sheet(self):
        with self.assertRaises(ValueError):
            walk.measure([np.zeros((10, 10, 4), np.uint8)])


if __name__ == "__main__":
    unittest.main()
