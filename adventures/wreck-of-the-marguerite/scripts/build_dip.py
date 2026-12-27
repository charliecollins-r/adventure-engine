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
Writes: sprites/ida_dip_float.png (+ .json): the `dip_float` sprite set (build_adventure.py); the sleeve runs on to a
        cuff just short of the hand (polish round 9)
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


# polish round 9 (the glove ran from the elbow: the float frame's arm past the helmet is mostly pink glove, and
# angled down it read as a bare forearm): before the arm is angled, the sleeve is run on in the suit's tan over the
# glove's back part, the brass cuff moved down to just short of the hand, and only the last HAND columns stay glove
HAND = 4
TAN = [(0xc0, 0xaf, 0x8f), (0x9e, 0x8f, 0x72), (0x6c, 0x60, 0x4a)]    # the sleeve's light, mid and shade


def sleeve_on(cell):
    c = cell.copy()
    r, g, b, a = (c[..., i].astype(int) for i in range(4))
    pink = (a > 0) & (r > 110) & (r > g + 22) & (r > b + 10)
    pink[:, :HELMET_EDGE + 4] = False
    xs = np.nonzero(pink.any(0))[0]
    if not len(xs):
        return c
    last = xs.max()
    cuff_cols = [x for x in (HELMET_EDGE + 4, HELMET_EDGE + 5)]
    cuff = c[:, cuff_cols].copy()
    for y, x in zip(*np.nonzero(pink)):
        if x <= last - HAND:
            lum = (r[y, x] + g[y, x] + b[y, x]) / 3
            c[y, x, :3] = TAN[0] if lum > 170 else TAN[1] if lum > 120 else TAN[2]
    for x in cuff_cols:                       # the old cuff becomes sleeve
        col = c[:, x]
        on = col[:, 3] > 0
        bright = col[:, :3].astype(int).mean(1)
        for y in np.nonzero(on & (bright > 90))[0]:
            col[y, :3] = TAN[0] if bright[y] > 170 else TAN[1]
    for i, x in enumerate((last - HAND - 1, last - HAND)):
        m = cuff[:, i, 3] > 0
        c[m, x] = cuff[m, i]
    return c


def dip(cell):
    cell = sleeve_on(cell)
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
