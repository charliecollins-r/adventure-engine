#!/usr/bin/env python3
"""Gus caught: his own frames for the deaths (round 21's ask, the owner's go in the round-22 brief). Redrawn with Gus's
second drawing (Dec 22 2026, 20% bigger): sprites/raw/gus_v2_caught_raw.png (scripts/prompts/gus_v2_caught.txt,
$0.067), read one cell to a game pixel on its own grid (gus_v2.py), never resampled:

- sprites/gus_caught.png  two frames: hands up, startled; then cuffed, turned three-quarters, head down (facing down;
  the generator's CAUGHT() plays it where he stands before the card, held under it);
- sprites/gus_collapse.png two frames: knees buckling, then flat on his back (the shocks, the steam and the beating);
- sprites/gus_surrender.png the hands-up frame alone, held under a card where he is caught standing (polish round 4: the
  cuffed frame, turned three-quarters with his head down, read as dropping back to his side idle before the card);
- sprites/gus_flat.png    the last of those alone, a beat to hold him down through a fade.

Each with a sidecar (advkit.sprites.save_sheet), feet on the bottom row, the head centred like his idle frames.

    python3 adventures/blackmarsh/scripts/build_caught.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402
from advkit.pixgrid import grid_of, sample  # noqa: E402

os.chdir(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from gus_v2 import sheet as v2  # noqa: E402
RAW = "sprites/raw/gus_v2_caught_raw.png"
USE = [0, 2, 3, 4]   # hands up, cuffed (head down), knees buckling, flat on his back (figure 1 is him standing, unused)
_idle = Image.open("sprites/gus_idle.png")
W, H = _idle.width // 105, _idle.height // 3   # his idle frame (build_gus.py: 105 columns, 3 rows)


def figures(a):
    """The four figures, left to right, as (rgba crop, (y, x) offset); keyed off the pure blue."""
    rgb = a[..., :3].astype(int)
    blue = (rgb[..., 2] > 140) & (rgb[..., 2] - rgb[..., 0] > 90) & (rgb[..., 2] - rgb[..., 1] > 90)
    alpha = np.where(blue, 0, 255).astype(np.uint8)
    rgba = np.dstack([a[..., :3], alpha])
    from scipy import ndimage
    lab, n = ndimage.label(~blue)
    boxes = [b for b in ndimage.find_objects(lab) if (b[0].stop - b[0].start) * (b[1].stop - b[1].start) > 20000]
    out = []
    for b in boxes:
        crop = rgba[b].copy()
        crop[lab[b] == 0, 3] = 0
        out.append((crop, (b[0].start, b[1].start), b))
    out.sort(key=lambda f: (f[2][0].start > a.shape[0] * 0.75, f[2][1].start))   # the lying figure last
    return out


def shrink(rgba, k, grid, off):
    step = 1 / k
    _, _, ox, oy = grid
    out = sample(rgba, step, step, ox - off[1], oy - off[0]).copy()
    out[..., 3] = (out[..., 3] >= 128) * 255
    al = out[..., 3] > 0
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)   # blue-screen fringe
    out[tint, :3] = (40, 34, 40)
    out[~al] = 0
    return out


def place(f, w, h):
    """Feet on the bottom row, centred on the figure's own middle."""
    al = f[..., 3] > 0
    ys, xs = np.nonzero(al)
    f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    cell = np.zeros((h, w, 4), np.uint8)
    x0 = max(0, (w - f.shape[1]) // 2)
    fh, fw = min(f.shape[0], h), min(f.shape[1], w)
    cell[h - fh:, x0:x0 + fw] = f[f.shape[0] - fh:, :fw]
    return cell


def main():
    figs = v2(RAW)
    assert len(figs) == 5, f"{RAW}: {len(figs)} figures, expected 5"
    read = [figs[i] for i in USE]
    lie_w = max(W, read[3].shape[1] + 4)
    S.save_sheet([place(read[0], W, H), place(read[1], W, H)], "sprites/gus_caught.png", frame_rate=2, scale=2.0, loop=False)
    S.save_sheet([place(read[2], lie_w, H), place(read[3], lie_w, H)], "sprites/gus_collapse.png", frame_rate=2, scale=2.0,
                 loop=False)
    S.save_sheet([place(read[0], W, H)], "sprites/gus_surrender.png", frame_rate=0, scale=2.0, loop=False)
    S.save_sheet([place(read[3], lie_w, H)], "sprites/gus_flat.png", frame_rate=0, scale=2.0)
    print(f"gus_caught.png 2 x {W}x{H}; gus_collapse.png 2 x {lie_w}x{H} (one cell a game pixel)")


if __name__ == "__main__":
    main()
