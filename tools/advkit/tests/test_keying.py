"""advkit.keying: soft chroma keys with despill, for painterly sprites on a flat blue or green screen."""
import os
import tempfile
import unittest

import numpy as np
from PIL import Image

try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import keying


def board(screen=(0, 0, 255)):
    """A 20x20 screen with a grey-brown figure in the middle and a bluish edge pixel."""
    a = np.zeros((20, 20, 3), np.uint8)
    a[:] = screen
    a[5:15, 5:15] = (120, 90, 70)
    a[5, 5] = (60, 60, 170)            # lead 110: half way through the soft edge
    return a


class ScreenKey(unittest.TestCase):
    def test_soft_alpha_and_despill(self):
        rgb, alpha = keying.screen_key(board())
        self.assertEqual(alpha[0, 0], 0)                       # the screen
        self.assertEqual(alpha[10, 10], 1)                     # the figure
        self.assertAlmostEqual(float(alpha[5, 5]), 40 / 70, places=5)
        self.assertEqual(rgb[5, 5, 2], 72)                     # blue pulled down to max(r, g) + 12
        self.assertEqual(rgb[10, 10, 2], 70)                   # the figure's own blue untouched

    def test_hard_key_and_edge_only_despill(self):
        rgb, alpha = keying.screen_key(board(), hard=85, despill=10, despill_where='edge')
        self.assertEqual(alpha[5, 5], 0)                       # lead 110 >= 85: screen
        self.assertEqual(alpha[10, 10], 1)
        self.assertEqual(rgb[10, 10, 2], 70)
        self.assertEqual(rgb[0, 0, 2], 10)                     # the clear screen is an edge (alpha < 1): capped

    def test_despill_by_share_of_the_lead(self):
        rgb, _ = keying.screen_key(board(), despill_lead=0.15)
        self.assertAlmostEqual(float(rgb[5, 5, 2]), 60 + 110 * 0.15, places=4)
        self.assertEqual(rgb[10, 10, 2], 70)                   # blue does not lead on the figure: untouched

    def test_green_screen(self):
        rgb, alpha = keying.screen_key(board((0, 255, 0)), screen='green')
        self.assertEqual(alpha[0, 0], 0)
        self.assertEqual(alpha[10, 10], 1)
        with self.assertRaises(ValueError):
            keying.screen_key(board(), screen='red')

    def test_rgba_and_key_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'raw.png')
            Image.fromarray(board()).save(p)
            out = keying.key_file(p)
        self.assertEqual(out.dtype, np.uint8)
        self.assertEqual(out.shape, (20, 20, 4))
        self.assertEqual(out[0, 0, 3], 0)
        self.assertEqual(out[10, 10, 3], 255)
        self.assertEqual(tuple(out[10, 10, :3]), (120, 90, 70))

    def test_drop_specks(self):
        img = np.zeros((30, 30, 4), np.uint8)
        img[2:12, 2:12, 3] = 255                               # a body of 100 px: kept
        img[20, 20, 3] = 255                                   # a speck: dropped
        out = keying.drop_specks(img, min_px=60)
        self.assertEqual(out[20, 20, 3], 0)
        self.assertEqual(out[5, 5, 3], 255)
        self.assertEqual(img[20, 20, 3], 255)                  # the input is not changed


if __name__ == "__main__":
    unittest.main()


class FillHolesKeepScreen(unittest.TestCase):
    def test_screen_gap_stays_open_small_holes_fill(self):
        fig = np.zeros((20, 20), bool)
        fig[2:18, 2:18] = True
        fig[5:10, 5:10] = False            # a gap showing the screen (between an arm and the body)
        fig[13, 13] = False                # a one-pixel speck of key noise in the outline
        fig[14:16, 5:7] = False            # an eye's white: a hole that is not the screen
        screen = ~fig.copy()
        screen[14:16, 5:7] = False
        out = keying.fill_holes_keep_screen(fig, screen)
        self.assertFalse(out[5:10, 5:10].any())
        self.assertTrue(out[13, 13])
        self.assertTrue(out[14:16, 5:7].all())
        self.assertFalse(out[0, 0])        # outside stays outside
