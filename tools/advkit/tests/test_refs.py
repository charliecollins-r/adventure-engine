"""advkit.refs: the hero pasted at his in-game size, read from a synthetic adventure."""
import os
import tempfile
import unittest
import numpy as np
from PIL import Image
try:
    from . import _path  # noqa: F401
except ImportError:
    import _path  # noqa: F401
from advkit import refs


def adventure(d, depth=True):
    Image.new("RGB", (1920, 1080), (40, 40, 40)).save(os.path.join(d, "room.png"))
    sheet = Image.new("RGBA", (200, 100), (0, 0, 0, 0))
    sheet.paste((255, 0, 0, 255), (10, 0, 90, 100))            # frame 0: a red figure 100 px tall
    sheet.paste((0, 255, 0, 255), (110, 0, 190, 100))          # frame 1: green
    sheet.save(os.path.join(d, "hero.png"))
    s = {"character": {"scale": 1.5, "frame_width": 100, "frame_height": 100,
                       "sprite_sets": {"idle": {"file": "hero.png", "columns": 2}}},
         "views": [{"id": "room", "background_file": "room.png",
                    "walk_area": {"floor": [[0, 400], [960, 400], [960, 720], [0, 720]],
                                  **({"depth_scale": {"far": 0.5, "near": 1.0, "far_y": 400, "near_y": 700}} if depth else {})}}],
         "objects": []}
    return s


class TrueSize(unittest.TestCase):
    def test_depth_formula(self):
        wa = {"depth_scale": {"far": 0.5, "near": 1.0, "far_y": 400, "near_y": 700}}
        self.assertAlmostEqual(refs.depth_at(wa, 0, 550), 0.75)
        self.assertEqual(refs.depth_at(wa, 0, 100), 0.5)
        self.assertEqual(refs.depth_at({}, 0, 100), 1)
        pts = {"depth_scale": {"far": 0.5, "near": 1.0, "far_at": [0, 400], "near_at": [0, 700]}}
        self.assertAlmostEqual(refs.depth_at(pts, 300, 550), 0.75)

    def test_hero_at_in_game_size(self):
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d)
            # at y = 550: 100 px x 1.5 x 0.75 = 112.5 viewport px = 225 painting px (1920 wide)
            self.assertAlmostEqual(refs.hero_height(s, "room", (480, 550)), 112.5)
            img = np.asarray(refs.true_size(s, "room", at=(480, 550), zoom=1, root=d))
            red = np.argwhere((img[..., 0] > 200) & (img[..., 1] < 50))
            self.assertAlmostEqual(red[:, 0].max() - red[:, 0].min() + 1, 225, delta=2)
            self.assertAlmostEqual(red[:, 0].max() + 1, 550 * 1.5, delta=2)          # feet on y = 550 units
            # a crop, enlarged, and frame 1
            img = refs.true_size(s, "room", at=(480, 550), col=1, crop=(400, 400, 560, 600), zoom=2, root=d)
            self.assertEqual(img.size, (640, 600))
            self.assertTrue((np.asarray(img)[..., 1] > 200).any())

    def test_scale_at_keeps_the_floor_size_on_furniture(self):
        with tempfile.TemporaryDirectory() as d:
            s = adventure(d)
            # feet on a table top at y = 400 (depth 0.5) but sized by the floor at y = 550 (depth 0.75): 225 px tall
            img = np.asarray(refs.true_size(s, "room", at=(480, 400), scale_at=(480, 550), zoom=1, root=d))
            red = np.argwhere((img[..., 0] > 200) & (img[..., 1] < 50))
            self.assertAlmostEqual(red[:, 0].max() - red[:, 0].min() + 1, 225, delta=2)
            self.assertAlmostEqual(red[:, 0].max() + 1, 400 * 1.5, delta=2)


if __name__ == "__main__":
    unittest.main()
