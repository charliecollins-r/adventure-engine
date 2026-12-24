#!/usr/bin/env python3
"""The number patch on the back of Gus's jumpsuit, stencilled (panel polish round 1: on every back-facing frame it was one
flat dark-brown box, which at 200% read as a missing texture).

On each frame of his back-facing sheets the patch is found by its colour (PATCH, the largest piece of it) and given a
lighter top edge where the light catches it, a darker bottom edge where it folds, and his cell number, D-14, stencilled
in faded paint in a 3x5 pixel font, centred. Whole sprite pixels, never resampled. Idempotent: a stencilled patch is
found again by its own colours, and drawn the same.

Reads and writes, in place (after build_gus.py, build_take.py and build_deeds.py, which make them):
  sprites/gus_idle.png and gus_walk.png (their 'up' row), gus_take_up, gus_reach_up, gus_reach_jab, gus_saw_up.

    python3 adventures/blackmarsh/scripts/build_back_patch.py
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

PATCH = (86, 41, 22)
TOP, FOLD, PAINT = (112, 58, 32), (62, 29, 15), (176, 134, 90)
OURS = (PATCH, TOP, FOLD, PAINT)
GLYPHS = {"D": ["110", "101", "101", "101", "110"], "-": ["00", "00", "11", "00", "00"],
          "1": ["010", "110", "010", "010", "111"], "4": ["101", "101", "111", "001", "001"]}
TEXT = "D-14"
# sheet: (columns, rows, the row of his back)
SHEETS = {"gus_idle": (105, 3, 2), "gus_walk": (6, 3, 2), "gus_take_up": (2, 1, 0), "gus_reach_up": (2, 1, 0),
          "gus_reach_jab": (3, 1, 0), "gus_saw_up": (4, 1, 0)}


def stencil(f):
    """f: one frame (RGBA), changed in place."""
    rgb = f[..., :3].astype(int)
    near = np.zeros(f.shape[:2], bool)
    for c in OURS:
        near |= np.abs(rgb - np.array(c)).max(2) <= 8
    near &= f[..., 3] > 0
    lab, k = ndimage.label(near)
    if not k:
        return False
    size = ndimage.sum(near, lab, range(1, k + 1))
    if size.max() < 120:                        # no patch on this frame (an arm across it, a frame side-on)
        return False
    m = ndimage.binary_fill_holes(lab == 1 + int(np.argmax(size)))
    ys, xs = np.nonzero(m)
    y0, y1 = ys.min(), ys.max()
    f[m, :3] = PATCH
    for x in range(xs.min(), xs.max() + 1):
        col = np.nonzero(m[:, x])[0]
        if len(col):
            f[col.min(), x, :3] = TOP
            f[col.max(), x, :3] = FOLD
    w = sum(len(GLYPHS[ch][0]) for ch in TEXT) + len(TEXT) - 1
    gx = (xs.min() + xs.max() + 1 - w) // 2
    gy = (y0 + y1 + 1 - 5) // 2
    for ch in TEXT:
        g = GLYPHS[ch]
        for yy, row in enumerate(g):
            for xx, bit in enumerate(row):
                if bit == "1" and m[gy + yy, gx + xx]:
                    f[gy + yy, gx + xx, :3] = PAINT
        gx += len(g[0]) + 1
    return True


def main():
    for name, (cols, rows, row) in SHEETS.items():
        path = f"sprites/{name}.png"
        im = np.array(Image.open(path).convert("RGBA"))
        h, w = im.shape[0] // rows, im.shape[1] // cols
        n = sum(stencil(im[row * h:(row + 1) * h, c * w:(c + 1) * w]) for c in range(cols))
        Image.fromarray(im).save(path)
        print(f"{name}: {n} of {cols} frames stencilled")


if __name__ == "__main__":
    main()
