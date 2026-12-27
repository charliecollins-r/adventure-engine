#!/usr/bin/env python3
"""The Wreck of the Marguerite: her leg over the launch's rail, drawn in code from her climbing frame.

First-room panel round 4 (Dec 27 2026, the designer, the director and the polish lead: the climb onto the ladder was
two frames, the glove to the rail and a step up, then the cut): a third frame between the step and the dip, her near
leg swung high over the gunwale, held a beat (build_adventure.py OVER_THE_SIDE).

Reads:  sprites/ida_rope.png (build_sprites.py: her one climbing frame, facing right, the near knee already raised)
Writes: sprites/ida_over_rail.png and its sidecar (one frame, the same canvas and feet, the `hose` anchor kept)

The near leg (everything of hers right of the hip from the belt's foot to the raised boot) is lifted LIFT pixels and
moved FORWARD pixels toward the ladder, in whole game pixels (never resampled): her knee comes up to the belt, the
boot over the rail. The seam it leaves at the hip, and any pinhole inside the moved leg, is closed with the nearest
pixel of the same row. The upper of the raised arm's two fists (hand over hand up a rope) is taken off, so the hand
left is the one on the ladder's hoop (round 8). Run from anywhere: python3 scripts/build_climb.py (Pillow, NumPy).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
import numpy as np
from PIL import Image
from advkit import sprites

LEG = (22, 51, 81)          # the near leg: x from 22, rows 51 to 80 (the belt's foot to the raised boot)
LIFT, FORWARD = 7, 2
# First-room panel round 8 (the polish lead: on this frame her raised glove was a pink blob poking above the ladder's
# hoop). The climbing frame has two fists stacked on the raised arm, hand over hand up a rope; over the sill there is no
# rope, and the top fist grips air above the hoop. It goes: everything of hers above TOP_FIST's foot in the arm's
# columns, and the lower fist (now the hand on the hoop) gets the outline row its own frame draws round a hand.
TOP_FIST = (20, 8)          # x from 20, rows above 8: the upper fist and its cuff
OUTLINE = (28, 27, 28)      # the sheet's own outline colour (#1c1b1c)


def leg_over(src):
    h, w = src.shape[:2]
    x0, y0, y1 = LEG
    leg = np.zeros((h, w), bool)
    leg[y0:y1, x0:] = True
    leg &= src[..., 3] > 0
    out = src.copy()
    out[leg] = 0
    ys, xs = np.nonzero(leg)
    if (ys - LIFT).min() < 0 or (xs + FORWARD).max() >= w:
        sys.exit('build_climb: the lifted leg leaves the canvas')
    out[ys - LIFT, xs + FORWARD] = src[ys, xs]
    # close gaps of up to 3 pixels on each row from the hip down (the seam, and pinholes inside the moved leg)
    a = out[..., 3] > 0
    for y in range(y0 - LIFT, y1 - LIFT):
        row = a[y].copy()
        on = np.nonzero(row)[0]
        if len(on) < 2:
            continue
        for x in range(on[0], on[-1]):
            if row[x]:
                continue
            l = x - 1
            while not row[l]:
                l -= 1
            r = x + 1
            while not row[r]:
                r += 1
            if r - l <= 4:
                out[y, x] = out[y, l]
    return out


# the fist round the hoop, redrawn in her own skin tones (round 8: the rope frame's hand cut at the hoop read as a
# pink square): a rounded top, two finger creases and a shaded right side, rows 8-11 of cells 23-28
FIST_AT = (23, 8)
FIST = ['OHHHHO',
        'SSdSdD',
        'SSdSdD',
        'SSdSdD']
FIST_PAL = {'O': OUTLINE, 'H': (216, 168, 150), 'S': (205, 154, 137), 'd': (160, 110, 94), 'D': (176, 126, 108)}


def drop_top_fist(src):
    out = src.copy()
    x0, y0 = TOP_FIST
    out[:y0, x0:] = 0
    skin = out[y0, :, 3] > 0
    xs = np.nonzero(skin)[0]
    xs = xs[xs >= x0]
    out[y0 - 1, xs[0]:xs[-1] + 1] = (*OUTLINE, 255)   # the new top of the hand
    fx, fy = FIST_AT
    out[fy - 1, fx] = 0                                 # rounded: the corners step in
    out[fy - 1, fx + len(FIST[0]) - 1] = 0
    for dy, row in enumerate(FIST):
        for dx, c in enumerate(row):
            out[fy + dy, fx + dx] = (*FIST_PAL[c], 255)
    return out


def main():
    src_path = os.path.join(SCN, 'sprites', 'ida_rope.png')
    meta = json.load(open(src_path[:-4] + '.json'))
    src = np.asarray(Image.open(src_path).convert('RGBA'))
    cell = drop_top_fist(leg_over(src))
    sprites.save_sheet([cell], os.path.join(SCN, 'sprites', 'ida_over_rail.png'), scale=meta.get('scale'),
                       anchors=meta.get('anchors'))
    print('wrote sprites/ida_over_rail.png')


if __name__ == '__main__':
    main()
