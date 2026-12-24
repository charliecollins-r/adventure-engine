#!/usr/bin/env python3
"""Gus taking things: his own frames for every pickup (the pickup audit, Dec 22 2026: fourteen things left the room
with nothing on him taking them). Redrawn with Gus's second drawing (Dec 22 2026, 20%
bigger): sprites/raw/gus_v2_take_raw.png (scripts/prompts/gus_v2_take.txt, $0.067), read one cell to a game pixel on
its own grid (gus_v2.py), never resampled, the way build_caught.py reads his caught sheet:

- sprites/gus_take_up.png  two frames from behind: an arm up to the shelf, hand open; then the hand closed, lowered to
  his ear (the shelf's pawn and toilet paper, the toothpaste on the sink, the soap in the shower's dish);
- sprites/gus_take.png     two frames side-on (facing right; left mirrors): leaning in, a hand open at his belt; then
  closed, drawn back (the blanket's thread, the dummy, the spoon on the table).

Each with a sidecar (advkit.sprites.save_sheet), feet on the bottom row and centred where his idle frames stand, so
the pose doesn't step. The generator places him from each frame's hand point (advkit.anchors.hand_point,
grab_offset, reach_spot: parts/take.py), and the item comes on the second frame, as the hand closes.

    python3 adventures/blackmarsh/scripts/build_take.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402
from advkit.pixgrid import grid_of  # noqa: E402
from gus_v2 import sheet as v2  # noqa: E402

os.chdir(os.path.join(HERE, ".."))
RAW = "sprites/raw/gus_v2_take_raw.png"


def place(f, w, h):
    """Feet on the bottom row, the middle of his feet (the lowest rows) on the frame's centre."""
    al = f[..., 3] > 0
    ys, xs = np.nonzero(al)
    f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    al = f[..., 3] > 0
    feet = np.nonzero(al[-6:].any(axis=0))[0]
    mid = (feet.min() + feet.max()) // 2
    cell = np.zeros((h, w, 4), np.uint8)
    x0 = w // 2 - mid
    fh = min(f.shape[0], h)
    for x in range(f.shape[1]):
        if 0 <= x0 + x < w:
            cell[h - fh:, x0 + x] = f[f.shape[0] - fh:, x]
    return cell


def main():
    read = v2(RAW)
    assert len(read) == 4, f"{RAW}: {len(read)} figures, expected 4"
    H = max(f.shape[0] for f in read) + 2          # the raised hand reaches above his head
    UW = max(78, max(f.shape[1] for f in read[:2]) + 12)   # feet centred, the raised fist off to one side: none of it cut
    SW = max(f.shape[1] for f in read[2:]) * 2 // 2 + 34   # room for the hand out in front, feet centred
    S.save_sheet([place(read[0], UW, H), place(read[1], UW, H)], "sprites/gus_take_up.png", frame_rate=2, scale=2.0,
                 loop=False)
    S.save_sheet([place(read[2], SW, H), place(read[3], SW, H)], "sprites/gus_take.png", frame_rate=2, scale=2.0,
                 loop=False)
    print(f"gus_take_up.png 2 x {UW}x{H}; gus_take.png 2 x {SW}x{H} (one cell a game pixel)")


if __name__ == "__main__":
    main()
