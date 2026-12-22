#!/usr/bin/env python3
"""Gus taking things: his own frames for every pickup (the pickup audit, Dec 22 2026: fourteen things left the room
with nothing on him taking them). One Gemini sheet (sprites/raw/gus_take_raw.png, scripts/prompts/gus_take.txt,
$0.067, first try) read on its own pixel grid at his standing height (120 game pixels, build_gus.py TARGET), never
resampled, the way build_caught.py reads his caught sheet:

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
from build_caught import figures, shrink, TARGET  # noqa: E402

os.chdir(os.path.join(HERE, ".."))
RAW = "sprites/raw/gus_take_raw.png"
H = 136   # his idle frame is 124; the raised hand needs rows more (it reaches 133 up)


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
    a = np.asarray(Image.open(RAW).convert("RGB"))
    figs = sorted(figures(a), key=lambda f: f[2][1].start)
    assert len(figs) == 4, f"{RAW}: {len(figs)} figures, expected 4"
    ref = figs[1]   # from behind, the arm lowered: his head is the top
    k = TARGET / (ref[2][0].stop - ref[2][0].start)
    grid = grid_of(a, 1 / k)
    read = [shrink(c, k, grid, off) for c, off, _ in figs]
    S.save_sheet([place(read[0], 80, H), place(read[1], 80, H)], "sprites/gus_take_up.png", frame_rate=2, scale=2.0,
                 loop=False)
    S.save_sheet([place(read[2], 112, H), place(read[3], 112, H)], "sprites/gus_take.png", frame_rate=2, scale=2.0,
                 loop=False)
    print(f"gus_take_up.png 2 x 80x{H}; gus_take.png 2 x 112x{H} (read at {1 / k:.2f} raw px a game pixel)")


if __name__ == "__main__":
    main()
