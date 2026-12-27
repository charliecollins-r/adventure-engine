#!/usr/bin/env python3
"""Ida's glide with her arm reaching down (polish round 8), drawn by code from her own float sheet (no new picture).

Afloat over cabin 14's lower bunk, the seahorse on the mattress's edge sits at her outstretched glove's height, and
with the plain glide there her prone body lay across the bunk's blanket, its ragged hem hanging under her chest as if
she were tucked into bed. With the forearm angled down past the helmet she floats a forearm higher, clear of the
blanket, and her glove still comes down to the seahorse.

The arm beyond the helmet's front edge (every column right of HELMET_EDGE, from the shoulder's rows down) is moved
down 1.4 pixels per column (rounded to whole pixels), so the forearm runs down at about 55 degrees from under the helmet; the
helmet, body and legs are untouched, so the float sheet's hose anchors, hitbox and shadow hold as they are.

Reads:  sprites/ida_float.png (+ .json)
Writes: sprites/ida_dip_float.png (+ .json): the `dip_float` sprite set (build_adventure.py)
Run after build_sprites.py and before build_talk.py, which draws its bubbles (make.py art does).
"""
import json
import os

import numpy as np
from PIL import Image

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELMET_EDGE = 90      # the last column of the helmet's front (frame pixels; the copper ends at 92, its rim at 90)
SHOULDER_ROW = 26     # the arm's top row under the helmet's chin
SLOPE = 1.4           # pixels down per column past the edge: about 55 degrees


def dip(cell):
    out = cell.copy()
    h, w = cell.shape[:2]
    out[SHOULDER_ROW:, HELMET_EDGE + 1:] = 0
    for c in range(HELMET_EDGE + 1, w):
        s = int(round(SLOPE * (c - HELMET_EDGE)))
        if SHOULDER_ROW + s >= h:
            break
        src = cell[SHOULDER_ROW:h - s, c]
        out[SHOULDER_ROW + s:, c] = np.where(src[..., 3:4] > 0, src, out[SHOULDER_ROW + s:, c])
    return out


if __name__ == '__main__':
    side = json.load(open(os.path.join(SCN, 'sprites', 'ida_float.json')))
    sheet = np.asarray(Image.open(os.path.join(SCN, 'sprites', 'ida_float.png')).convert('RGBA'))
    fw = side['frame_width']
    cells = [dip(sheet[:, k * fw:(k + 1) * fw]) for k in range(side['columns'])]
    Image.fromarray(np.concatenate(cells, axis=1)).save(os.path.join(SCN, 'sprites', 'ida_dip_float.png'), optimize=True)
    side['file'] = 'sprites/ida_dip_float.png'
    with open(os.path.join(SCN, 'sprites', 'ida_dip_float.json'), 'w') as f:
        json.dump(side, f, indent=2)
        f.write('\n')
    print('wrote sprites/ida_dip_float.png: the glide, its forearm reaching down')
