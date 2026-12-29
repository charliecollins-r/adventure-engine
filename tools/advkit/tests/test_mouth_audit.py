"""advkit.mouth_audit: the engine's patch placement, and the off-figure and drift checks, on synthetic sheets."""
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
from advkit import mouth_audit as M


def face_sheet(cols, heads):
    """A sheet of 20x30 frames, each a skin-coloured head (8x8) with a nose pixel, at the given top-left per column."""
    s = np.zeros((30, 20 * cols, 4), np.uint8)
    for c, (x, y) in enumerate(heads):
        s[y:y + 8, 20 * c + x:20 * c + x + 8] = (220, 170, 140, 255)
        s[y + 2, 20 * c + x + 2] = s[y + 2, 20 * c + x + 5] = (30, 20, 20, 255)     # eyes
        s[y + 4, 20 * c + x + 3] = (150, 90, 80, 255)                               # nose
        s[y + 8:30, 20 * c + x - 2:20 * c + x + 10] = (60, 90, 160, 255)            # body
    return s


class Placement(unittest.TestCase):
    def test_anchor_picks_like_the_engine(self):
        ov = {"anchor": [[1, 2], [3, 4], [5, 6]], "columns": 3}
        self.assertEqual(M.overlay_pick(ov, 3, 1, 1, 0), (3, 4, 1))
        self.assertEqual(M.overlay_pick({"anchor": [[1, 2]]}, 3, 2, 2, 1), (1, 2, 0))
        # one per frame, row-major, on a two-row sheet
        ov = {"anchor": [[0, 0], [1, 1], [2, 2], [3, 3]], "columns": 4}
        self.assertEqual(M.overlay_pick(ov, 2, 2, 1, 1), (3, 3, 3))

    def test_facings(self):
        self.assertFalse(M.overlay_faces({}, "up"))
        self.assertTrue(M.overlay_faces({"directions": ["right"]}, "left"))
        self.assertFalse(M.overlay_faces({"directions": ["down"]}, "right"))


class Checks(unittest.TestCase):
    def run_on(self, heads, anchors):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "sprites"))
        Image.fromarray(face_sheet(len(heads), heads)).save(os.path.join(d, "sprites", "hero.png"))
        patch = np.zeros((4, 2, 4), np.uint8)
        patch[2:] = (40, 10, 10, 255)                     # row 0 nothing, row 1 open
        Image.fromarray(patch).save(os.path.join(d, "sprites", "hero_mouth.png"))
        adv = {"character": {"sprite_sets": {"idle": {
            "file": "sprites/hero.png", "frame_width": 20, "frame_height": 30, "columns": len(heads), "rows": 1,
            "directions": ["down"], "talk_overlay": {"file": "sprites/hero_mouth.png", "frame_width": 2,
                                                     "frame_height": 2, "shapes": 2, "anchor": anchors}}}}}
        p = os.path.join(d, "adventure.json")
        json.dump(adv, open(p, "w"))
        _, report, _ = M.run(p)
        return report

    def test_a_mouth_on_the_face_passes(self):
        heads = [(6, 4), (7, 4), (6, 5)]
        self.assertEqual(self.run_on(heads, [[9, 10], [10, 10], [9, 11]]), [])

    def test_a_mouth_in_the_air_is_off_figure(self):
        rep = self.run_on([(6, 4)], [[16, 10]])
        self.assertTrue(any("beside the head" in r[3] or "off figure" in r[3] for r in rep))

    def test_a_mouth_that_stays_while_the_head_moves_drifts(self):
        heads = [(6, 4), (6, 4), (6, 9)]                 # the head drops five pixels on the last frame
        rep = self.run_on(heads, [[9, 10], [9, 10], [9, 10]])
        self.assertTrue(any(r[3].startswith("drift") or r[3].startswith("far") for r in rep), rep)


if __name__ == "__main__":
    unittest.main()
