"""advkit.anchors: the head's top-centre per frame, on a synthetic two-frame sheet."""
import unittest
import numpy as np
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import anchors as A


class HeadPoints(unittest.TestCase):
    def test_follows_the_head_per_frame(self):
        sheet = np.zeros((40, 60, 4), np.uint8)                 # one row, two 30x40 frames
        sheet[5:15, 10:20, 3] = 255                              # frame 0: head 10 wide at x 10..19, top row 5
        sheet[15:40, 5:25, 3] = 255                              # its body, wider
        sheet[8:18, 42:50, 3] = 255                              # frame 1: head 8 wide at x 12..19, top row 8
        pts, widths = A.head_points(sheet, 30, 40, head_rows=6)
        self.assertEqual(pts, [[[14.5, 5], [15.5, 8]]])
        self.assertEqual(widths, [[10.0, 8.0]])

    def test_an_empty_frame_keeps_the_last_point(self):
        sheet = np.zeros((20, 40, 4), np.uint8)
        sheet[2:6, 4:8, 3] = 255
        pts, _ = A.head_points(sheet, 20, 20, head_rows=4)
        self.assertEqual(pts[0][1], pts[0][0])


if __name__ == "__main__":
    unittest.main()
