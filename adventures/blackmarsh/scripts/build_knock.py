#!/usr/bin/env python3
"""Gus knocking on the wall to his left, seen from behind: `sprites/gus_knock_left.png` (sprite set `knock_left`).

The independent Polish Lead (rounds 2 and 3): the left-wall knock played his side-on hip-height reach (`take`) from
beside the bunk's head, so his knuckles landed on the pillow and it read as patting it. The bricks of the wall he
shares with D-13 show only above the pillow, so the knock has to be high. His raised-fist frames (`gus_take_up.png`,
the back view, right fist up) are mirrored so the raised fist is his left one, on the left wall's side of him, and the
D-14 patch on his back is copied back unmirrored (a mirrored stencil would read "41-D"). Whole game pixels, nothing
resampled, no new picture. `parts/cell.py` plays it from a spot at the corner of the left and back walls.

    python3 adventures/blackmarsh/scripts/build_knock.py      (after build_take.py, before build_gus_talk.py)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402

os.chdir(os.path.join(HERE, ".."))

PATCH = (86, 41, 22)     # the stencilled patch's brown


def patch_box(cell):
    """The D-14 patch's box in a cell: the rows and columns where its brown is the commonest colour."""
    m = np.all(cell[:, :, :3] == PATCH, axis=2) & (cell[:, :, 3] > 0)
    ys, xs = np.nonzero(m)
    if len(ys) < 20:
        raise SystemExit("build_knock: no D-14 patch found in gus_take_up.png")
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def knock_frame(cell):
    out = cell[:, ::-1].copy()
    y0, y1, x0, x1 = patch_box(cell)
    w = cell.shape[1]
    # the patch's place on the mirrored back, filled with the patch as stencilled
    out[y0:y1, w - x1:w - x0] = cell[y0:y1, x0:x1]
    return out


def main():
    side = json.load(open("sprites/gus_take_up.json"))
    sheet = np.asarray(Image.open(side["file"]).convert("RGBA"))
    fw = side["frame_width"]
    cells = [knock_frame(sheet[:, i * fw:(i + 1) * fw]) for i in range(side["columns"])]
    S.save_sheet(cells, "sprites/gus_knock_left.png", frame_rate=side.get("frame_rate", 2), scale=side.get("scale"), loop=False)
    print("wrote sprites/gus_knock_left.png")


if __name__ == "__main__":
    main()
