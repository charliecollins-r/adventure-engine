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

# Polish round 7 (the reviewer: "I throw the sash up to hail her. The gale tears it out of my hands" played over a
# window that never opened): the keeper's-room window's lower sash thrown up, shown from "tears it out" in the Nor'easter
# death. The painting shows the opening with no frame drawn (the glass reads as clear), so only the opened state is
# drawn: the lower sash run up over the upper one (two frames of wood one over the other across the arch's foot, their
# glass the sea behind a value step lighter with a glint), and under them the opening bare, the sea coming in.
WX0, WX1 = 126, 169                                  # the opening's columns (game pixels), inclusive
WY0, WY1 = 88, 116                                   # the sashes' band: from the arch's spring line down past the horizon
SASH_OUT, SASH_WOOD, SASH_LIT = (36, 24, 18), (88, 58, 38), (128, 90, 58)
sash = np.zeros((WY1 - WY0 + 1, WX1 - WX0 + 1, 4), np.uint8)
glass = room[WY0:WY1 + 1, WX0:WX1 + 1].astype(int)
glass = np.clip(glass + (np.array([214, 232, 226]) - glass) * 0.22, 0, 255)
sash[..., :3] = glass.astype(np.uint8)
sash[..., 3] = 255
def wood(x0, y0, x1, y1):
    """A sash's frame round the box (inclusive, sheet pixels): outlined, its stiles and rails two pixels of wood."""
    sash[y0:y1 + 1, x0:x1 + 1][[0, -1]] = (*SASH_OUT, 255)
    sash[y0:y1 + 1, x0:x1 + 1][:, [0, -1]] = (*SASH_OUT, 255)
    sash[y0 + 1, x0 + 1:x1] = (*SASH_LIT, 255)       # the top rail's lit edge
    sash[y0 + 2, x0 + 1:x1] = (*SASH_WOOD, 255)
    sash[y1 - 1, x0 + 1:x1] = (*SASH_WOOD, 255)
    sash[y0 + 1:y1, x0 + 1] = (*SASH_WOOD, 255)
    sash[y0 + 1:y1, x1 - 1] = (*SASH_WOOD, 255)
    mx = (x0 + x1) // 2                              # the glazing bar down the middle
    sash[y0 + 1:y1, mx] = (*SASH_WOOD, 255)
    for x, y in ((x0 + 4, y1 - 3), (x0 + 5, y1 - 4), (mx + 4, y1 - 3), (mx + 5, y1 - 4)):   # a glint on each pane
        sash[y, x] = (236, 244, 240, 255)
H2 = (WY1 - WY0) // 2
wood(0, 0, WX1 - WX0, H2 + 1)                        # the upper sash behind
wood(0, H2 - 1, WX1 - WX0, WY1 - WY0)                # the lower sash thrown up in front of it, overlapping its rail
S.save_sheet([sash], 'sprites/prop_sash_up.png', scale=2.0,
             anchor=[round((WX0 + WX1 + 1) / 2 * 2, 1), round((WY1 + 1) * 8 / 3, 1)])
print('wrote sprites/prop_sash_up.png', sash.shape[1], 'x', sash.shape[0])

# First-room panel round 2 (the Director: "I get the sash up an inch ... Spray comes across the floor like thrown
# gravel. I slam it shut" played over a reach with no sash and no spray): the window's two sashes in their closed place,
# the lower one lifted an inch off the sill, with the gale's white water showing through the gap. Shown from the
# warning's start; the spray comes on "Spray comes" and the sash drops back on "shut" (build_adventure.py WINDOW_GALE).
AY0, AY1 = 88, 142                                   # the spring line down to the sill's top (the stone starts at 143)
LIFT = 3                                             # an inch, in game pixels
ajar = np.zeros((AY1 - AY0 + 1, WX1 - WX0 + 1, 4), np.uint8)
glass = room[AY0:AY1 + 1, WX0:WX1 + 1].astype(int)
glass = np.clip(glass + (np.array([214, 232, 226]) - glass) * 0.22, 0, 255)
ajar[..., :3] = glass.astype(np.uint8)
ajar[..., 3] = 255
sash = ajar                                          # wood() draws into `sash`
half = (AY1 - AY0 - LIFT) // 2
wood(0, 0, WX1 - WX0, half + 1)                      # the upper sash, in its place under the arch
wood(0, half - 1, WX1 - WX0, AY1 - AY0 - LIFT)       # the lower sash, lifted LIFT pixels
# the panes clear (the schooner in the window shows through them; only the frames and their glints are drawn)
pane = (ajar[..., :3].astype(int) == glass.astype(np.uint8).astype(int)).all(-1)
ajar[pane, 3] = 0
# the gap under it: the gale's white water and spray, dithered over the dark sea
FOAM, FOAM_LO = (226, 242, 238), (150, 196, 190)
for gy in range(AY1 - AY0 - LIFT + 1, AY1 - AY0 + 1):
    for gx in range(WX1 - WX0 + 1):
        ajar[gy, gx] = (*(FOAM if (gx * 3 + gy * 5) % 4 else FOAM_LO), 255)
S.save_sheet([ajar], 'sprites/prop_sash_ajar.png', scale=2.0,
             anchor=[round((WX0 + WX1 + 1) / 2 * 2, 1), round((AY1 + 1) * 8 / 3, 1)])
print('wrote sprites/prop_sash_ajar.png', ajar.shape[1], 'x', ajar.shape[0])
