#!/usr/bin/env python3
"""Nell small and far off, walking: the Old Steps crossing seen from the reservoir's near path.

Polish round 2 (the Polish Lead: "out onto the old wall, block to block", and she walked into the reeds and the room
faded): once she is in the reeds, a far-off Nell crosses the old wall's blocks on the far bank to the foot of the
steps, and only then does the room dip to black (build_adventure.py CROSS). This is her side walk's stride and pass
read afresh from the raw sheet at a far size (FAR of her standing height; a fresh read of the drawn figure, never a
resample of the game sheet), facing right like the sheet; the run flips it to walk left.

Reads sprites/raw/nell_model.png, sprites/raw/nell_side_walk.png; writes sprites/far_walk.png (+ .json)."""
import os
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)


def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, '../../..'))


sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit import pixgrid as P, sprites as S  # noqa: E402

os.chdir(SCN)
HERO_H = 87            # build_sprites.py: Nell standing, in game pixels
FAR = 0.36             # on the far bank's blocks, about a third of her height on the near path
OUTLINE = (24, 20, 30)


def figures(path):
    rgb, mask = S.keyed(path)
    return rgb, S.components(mask, 4000)


def read(rgb, piece, step):
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    c = S.crop_to_content(P.cells(S.rgba(rgb, sl, own), g, off=(sl[0].start, sl[1].start)))
    # the blue screen's blend on the outline (build_sprites.py fringe), and any key navy, to the outline colour
    px = c[..., :3].astype(int)
    al = c[..., 3] > 0
    blue = al & (px[..., 2] - px[..., :2].max(2) > 22)
    c[blue, :3] = OUTLINE
    return c


def h(piece):
    return piece[0][0].stop - piece[0][0].start


md_rgb, md = figures('sprites/raw/nell_model.png')
sw_rgb, sw = figures('sprites/raw/nell_side_walk.png')
k_md = h(md[0]) / HERO_H
k_sw = k_md * float(np.median([h(p) for p in sw])) / h(md[1])
frames = [read(sw_rgb, sw[i], k_sw / FAR) for i in (0, 1)]          # the near-leg stride and the pass
fh = max(f.shape[0] for f in frames)
fw = max(f.shape[1] for f in frames) + 2
cells = []
for f in frames:
    c = np.zeros((fh, fw, 4), np.uint8)
    y0, x0 = fh - f.shape[0], (fw - f.shape[1]) // 2
    c[y0:, x0:x0 + f.shape[1]] = f
    cells.append(c)
S.save_sheet(cells, 'sprites/far_walk.png', frame_rate=5, scale=2.0)
print(f'far walk: {fw}x{fh} game pixels, two frames')
