#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the things a deed shows, drawn in code on the room's own 480x270 grid (whole game
pixels in the painting's own colours, nothing resampled, no new picture). Run from anywhere (make.py art runs it after
build_room.py).

Polish round 1 (Dec 24 2026, the reviewer: "he pulls the wick out of nothing, and the lid never opens"): the wick box's
lid stands open while he kneels at it, so the new wick comes out of the box.

Reads:  backgrounds/source/room_low.png (build_room.py: the keeper's room in game pixels)
Writes: sprites/prop_box_open.png and its sidecar (anchor: where it stands, its bottom-centre in 960x720 units): the
        wick box's top as a dark well with a coil of white wicks in it, and its lid stood up on its back hinge
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
d = HERE
while os.path.dirname(d) != d and not os.path.isdir(os.path.join(d, 'tools', 'advkit')):
    d = os.path.dirname(d)
sys.path.insert(0, os.path.join(d, 'tools'))
from advkit import sprites as S
os.chdir(SCN)

room = np.asarray(Image.open('backgrounds/source/room_low.png').convert('RGB'))
# the lid's top face, read off the painting (game pixels): its back edge on the wall, its left corner, its front edge
BL, BR, FR, FL = (312, 171), (338, 173), (327, 185), (295, 182)
X0, Y0, X1, Y1 = 292, 156, 342, 188                # the prop's cell: the lid's face and the lid stood up above it

def shade(rank):
    """A colour of the lid's own wood by brightness rank (0 darkest outline .. 1 lightest grain)."""
    face = room[171:186, 296:339].reshape(-1, 3).astype(int)
    face = face[face[:, 0] > face[:, 2] + 8]       # the wood only (the wall's blue shows round the lid's corners)
    lum = face.sum(1)
    order = np.argsort(lum)
    return tuple(int(v) for v in face[order[min(len(order) - 1, int(rank * (len(order) - 1)))]])

OUT, DARK, MID, LIGHT, HI = shade(0.0), shade(0.25), shade(0.55), shade(0.8), shade(0.97)
WELL, WELL_BACK = (34, 20, 12), (66, 40, 24)        # inside the box: the far wall's inner face catches a little light
WICK, WICK_LO = (232, 224, 204), (170, 160, 140)    # the new wicks, white cotton, a shade under the coil

img = Image.new('RGBA', (X1 - X0, Y1 - Y0), (0, 0, 0, 0))
dr = ImageDraw.Draw(img)
L = lambda p, dy=0: (p[0] - X0, p[1] - Y0 + dy)
# the well: the lid's face, its rim kept (one pixel in), dark inside, the far wall's inner face a band along the back
dr.polygon([L(BL), L(BR), L(FR), L(FL)], fill=OUT)
dr.polygon([L((BL[0], BL[1] + 1)), L((BR[0] - 1, BR[1] + 1)), L((FR[0], FR[1] - 1)), L((FL[0] + 2, FL[1] - 1))], fill=WELL)
dr.polygon([L((BL[0], BL[1] + 1)), L((BR[0] - 1, BR[1] + 1)), L((BR[0] - 3, BR[1] + 4)), L((BL[0] - 4, BL[1] + 4))],
           fill=WELL_BACK)
# the wicks: three flat coils, side by side in the well's near half
for cx, cy in ((305, 180), (313, 181), (321, 182)):
    dr.ellipse([cx - 3 - X0, cy - 2 - Y0, cx + 3 - X0, cy + 1 - Y0], outline=WICK, fill=WICK_LO)
    dr.point((cx - X0, cy - 1 - Y0), fill=WICK)
# the lid stood up on its back hinge, leaning back a little: its underside in the wood's darker shades, its edge lit
H = 13
top_l, top_r = (BL[0] + 2, BL[1] - H), (BR[0] + 2, BR[1] - H)
dr.polygon([L(BL), L(BR), L(top_r), L(top_l)], fill=MID, outline=OUT)
for k in range(2, H, 3):                             # the planks' joins across the lid
    dr.line([L((BL[0] + 1 + (k * 2) // H, BL[1] - k)), L((BR[0] - 1 + (k * 2) // H, BR[1] - k))], fill=DARK)
dr.line([L((top_l[0] + 1, top_l[1] + 1)), L((top_r[0] - 1, top_r[1] + 1))], fill=LIGHT)   # the lit top edge
dr.line([L((BL[0] + 1, BL[1] - 1)), L((BR[0] - 1, BR[1] - 1))], fill=DARK)               # the hinge line
dr.point(L(((BL[0] + BR[0]) // 2, (BL[1] + BR[1]) // 2 - H // 2)), fill=HI)              # the lid's finger hole, lit

cell = np.asarray(img)
anchor = [round((X0 + X1) / 2 * 2, 1), round(Y1 * 8 / 3, 1)]
S.save_sheet([cell], 'sprites/prop_box_open.png', scale=2.0, anchor=anchor)
print('wrote sprites/prop_box_open.png', cell.shape[1], 'x', cell.shape[0], 'at', anchor)

# The keeper's-room window's sashes, for the window warning (ajar) and the Nor'easter death (thrown up). The painting
# draws the arched opening with no frame and no glazing bars (the glass reads as clear), so the sashes are drawn the way
# the painting would show them: only the lower sash's bottom rail, a bar of the room's own wood (the wick box's shades,
# read off the painting) across the opening, every other pixel the painting's own. First-room confirmation panel (Dec
# 27 2026, the Director and the Polish Lead: the four-pane square sash with its straight top rail read as a box pasted
# into the arch). Polish round 7 drew the death's sash; first-room panel round 2 drew the warning's.
WX0, WX1 = 126, 169                                  # the opening's columns (game pixels), inclusive
AY0, AY1 = 64, 142                                   # the arch's crown down to the sill's top (the stone starts at 143)
LIFT = 3                                             # the warning's inch, in game pixels
RAIL_OUT, RAIL_MID, RAIL_LIT = OUT, MID, LIGHT
GLINT = (236, 244, 240)
opening = np.zeros((AY1 - AY0 + 1, WX1 - WX0 + 1), bool)   # the arch's glass as painted: green, not the stone's blue
for y in range(AY0, AY1 + 1):
    row = room[y, WX0:WX1 + 1].astype(int)
    if y >= 88:                                      # below the spring line the opening is its full width
        opening[y - AY0] = True
        continue
    xs = np.nonzero(row[:, 1] - row[:, 0] > 15)[0]
    if len(xs):
        opening[y - AY0, xs.min():xs.max() + 1] = True

def rail(cell, y):
    """The lower sash's bottom rail with its foot on row `y` (sheet rows): outline, lit top edge, wood, outline, across
    the opening's width, and a glint on the glass just above it at each third, so the glass reads as there."""
    for dy, c in ((-3, RAIL_OUT), (-2, RAIL_LIT), (-1, RAIL_MID), (0, RAIL_OUT)):
        cell[y + dy, opening[y + dy]] = (*c, 255)
    w = WX1 - WX0 + 1
    for gx in (w // 3, 2 * w // 3):
        cell[y - 5, gx] = (*GLINT, 255)
        cell[y - 6, gx + 1] = (*GLINT, 255)

def save_window(cell, name):
    S.save_sheet([cell], f'sprites/{name}.png', scale=2.0,
                 anchor=[round((WX0 + WX1 + 1) / 2 * 2, 1), round((AY1 + 1) * 8 / 3, 1)])
    print(f'wrote sprites/{name}.png', cell.shape[1], 'x', cell.shape[0])

# thrown up (the Nor'easter death, shown from "tears it out"): the rail up at the opening's middle, the glass above it
# a value step lighter (both sashes stacked there, the painting's own pixels lifted), the opening under it bare
up = np.zeros((AY1 - AY0 + 1, WX1 - WX0 + 1, 4), np.uint8)
RAIL_UP = 101 - AY0
glass = room[AY0:AY1 + 1, WX0:WX1 + 1].astype(int)
lifted = np.clip(glass + (np.array([214, 232, 226]) - glass) * 0.16, 0, 255).astype(np.uint8)
above = opening.copy()
above[RAIL_UP - 3:] = False
up[above, :3] = lifted[above]
up[above, 3] = 255
rail(up, RAIL_UP)
save_window(up, 'prop_sash_up')

# ajar (the window warning): the rail an inch off the sill, the gale's white water and spray through the gap under it
ajar = np.zeros_like(up)
RAIL_AJAR = AY1 - AY0 - LIFT - 1
rail(ajar, RAIL_AJAR)
FOAM, FOAM_LO = (226, 242, 238), (150, 196, 190)
for gy in range(RAIL_AJAR + 1, AY1 - AY0 + 1):
    for gx in range(WX1 - WX0 + 1):
        if opening[gy, gx] and room[AY0 + gy, WX0 + gx].astype(int).sum() > 60:   # the painted outline kept
            ajar[gy, gx] = (*(FOAM if (gx * 3 + gy * 5) % 4 else FOAM_LO), 255)
save_window(ajar, 'prop_sash_ajar')
