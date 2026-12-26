#!/usr/bin/env python3
"""Gus at floor level (Blackmarsh polish round 5, Dec 25 2026: the drain's hair and the form under the door were a
generic hands-on-knees crouch with nothing seen, and every kneel and crouch cut to standing with no rise frame):
sprites/raw/gus_v2_floor_raw.png (scripts/prompts/gus_v2_floor.txt, one Gemini sheet against his own model sheet,
$0.067, first try), read on its own grid like the food-slot sheet (drawn a fifth large, read at his height: gus_v2,
build_gus.py SLOT_SCALE), never resampled:

- sprites/gus_crouch_reach.png  side-on facing right: squatting, the open hand down at the floor; then the hand up at
  his knees with the dripping clump of hair in it (the shower drain);
- sprites/gus_crouch_slide.png  the palm flat on the white form, sliding it along the floor; then the open hand where
  it was, the form gone (under the cell door);
- sprites/gus_rise.png          halfway up from a squat or a kneel, hands pushing on the front knee (the in-between
  played after every kneel and crouch, so he never pops from the floor to standing: Follow the Water's ease poses);
- sprites/gus_palm.png          gus_take.png's first frame alone, the open hand held out at chest height (his palm on
  the yard fence to Preacher's: the take set closes the hand into a fist half a second in).

Each with a sidecar (advkit.sprites.save_sheet), feet on the bottom row, the middle of his feet on the frame's centre
(where his idle frames stand), one frame size for the three sheets. The generator places the reach from each frame's
hand point (parts/shared.py TAKE_OFFSET) and the mouth is drawn by build_gus_talk.py.

    python3 adventures/blackmarsh/scripts/build_floor.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402
from gus_v2 import sheet as v2  # noqa: E402
SLOT_SCALE = 175 / 146   # drawn a fifth large like the food-slot sheet (build_gus.py SLOT_SCALE): read at his height

os.chdir(os.path.join(HERE, ".."))
RAW = "sprites/raw/gus_v2_floor_raw.png"


def feet_mid(f):
    al = f[..., 3] > 0
    xs = np.nonzero(al[-6:].any(axis=0))[0]
    return (xs.min() + xs.max()) // 2


def place(f, w, h):
    """Feet on the bottom row, the middle of his feet on the frame's centre."""
    cell = np.zeros((h, w, 4), np.uint8)
    x0 = w // 2 - feet_mid(f)
    for x in range(f.shape[1]):
        if 0 <= x0 + x < w:
            cell[h - f.shape[0]:, x0 + x] = f[:, x]
    return cell


def main():
    read = v2(RAW, scale=SLOT_SCALE)
    assert len(read) == 4, f"{RAW}: {len(read)} figures, expected 4"
    H = max(f.shape[0] for f in read)
    half = max(max(feet_mid(f), f.shape[1] - feet_mid(f)) for f in read) + 2
    W = 2 * half
    reach, hair, slide, rise = (place(f, W, H) for f in read)
    S.save_sheet([reach, hair], "sprites/gus_crouch_reach.png", frame_rate=2, scale=2.0, loop=False)
    S.save_sheet([slide, reach], "sprites/gus_crouch_slide.png", frame_rate=1, scale=2.0, loop=False)
    S.save_sheet([rise], "sprites/gus_rise.png", frame_rate=1, scale=2.0, loop=False)
    from PIL import Image
    take = np.asarray(Image.open("sprites/gus_take.png").convert("RGBA"))
    S.save_sheet([take[:, :take.shape[1] // 2]], "sprites/gus_palm.png", frame_rate=1, scale=2.0, loop=False)
    print(f"gus_crouch_reach/slide 2 x {W}x{H}, gus_rise 1 x {W}x{H}; heights {[f.shape[0] for f in read]}")


if __name__ == "__main__":
    main()
