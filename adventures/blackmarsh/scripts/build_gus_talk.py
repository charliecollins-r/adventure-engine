#!/usr/bin/env python3
"""Gus's own talking mouth, drawn by code on his sheets (no new pictures; the owner, Dec 21 2026: "whenever Gus is
thinking out loud, especially in the cell, ... he's using his mouth"; this reverses the Dec 8 2026 call that his
mouth never moves).

sprites/gus_idle_mouth.png, gus_walk_mouth.png   the standing and walking sets' row that faces us: a mouth one and
                                                 two game pixels open under the moustache
                                                 (advkit.sprites.drawn_mouth_overlay, one point per column)
sprites/gus_<pose>_mouth.png                     the poses he speaks from, face visible: kneeling at the bowl's pipe
                                                 (the Preacher talks), lying on the bunk (its in-place lines), sitting
                                                 on its edge, bent at the food slot
scripts/gus_talk.json                            each overlay's talk_overlay block, read by the generator
                                                 (parts/setting.py for the two sets, parts/art.py for the poses)

Only the row that faces us is drawn: `character.talk_facing: "camera"` turns him to us for his own lines from his
side or his back, so his mouth is always where the overlay is (the Marguerite's Ida, Follow the Water's Nell).
Each point is the middle of the closed mouth in frame pixels, measured on the sheets at 14-24x; the standing row's
are given per distinct drawing (the idle loop's seven: the rest with its blink and two glances, the weight shifted
and its blink, the hand on the chin),
the walking row's are found by matching the standing head into each walking frame (the head bobs and turns a pixel
or two), so a redrawn walk keeps its mouth. Not here: his back (the king in the marsh, the saw, the mirror), the
bunk's in-between frames (under a second each, no line), the bail's grimace (drawn with the teeth showing) and the
night's sleeping side.
Run from the adventure folder, after build_gus.py and build_bed_poses.py (make.py art does).
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.sprites import drawn_mouth_overlay  # noqa: E402

_idle = Image.open('sprites/gus_idle.png')
FW, FH = _idle.width // 105, _idle.height // 3   # character.frame_width/height (build_gus.py: 105 columns, 3 rows)
# the idle row that faces us (row 0): a mouth point per distinct drawing, in the order the loop first shows them
# (Gus's second drawing, Dec 22 2026: the eyes are drawn by code, build_gus.py, so a blink or a glance keeps the mouth)
IDLE_DOWN = [(33, 22), (33, 22), (33, 22), (33, 22),    # rest, blink, glance left, glance right
             (34, 22), (34, 22),                        # weight shifted, its blink
             (39, 22)]                                  # three-quarter, a hand to his chin (below the mouth)
IDLE_HEAD = (24, 8, 44, 24)      # the head the walk's frames are matched against: brow to mouth (frame 0)
# poses: (sheet, frame w, frame h, [point per column], mouth width): profiles and the tilted head take two pixels
# (Gus at his size, 126 game px standing: gus_v2.HEIGHT, Dec 23 2026)
POSES = {
    'gus_kneel_talk': (98, 123, [(82, 54)], 2),          # profile to the right, head bowed to the pipe
    'gus_lie_back': (109, 54, [(87, 7), (87, 7)], 2),    # on his back along the bunk, head tilted back; frame 1 eyes shut
    'gus_sit_edge': (67, 112, [(32, 22)], 3),            # on the bunk's edge, facing us
    'gus_slot': (91, 128, [(54, 36)], 2),                # bent to the food slot, profile to the right
    # the mirror pushed behind the bowl: three frames, profile to the right; the middle one leans in (the independent
    # panel's round 27: 22 lines were said over poses with his mouth shut, Ground Rule 27)
    'gus_kneel_reach': (98, 123, [(67, 25), (69, 25), (67, 25)], 2),
    # crouched low at the door's gap, and pressed into the dark beside the bowl as Kroll's torch goes by (round 29: the
    # near miss's line was said over a lit kneel; art.py gus_crouch_dark wears this overlay under its darker filter)
    'gus_crouch': (91, 128, [(67, 55)], 2),
    # knee-deep in the marsh: three frames from behind (no mouth), then facing us for his last spoken lines, arms down
    # or the king in his raised fist (build_marsh.py FRONT: his standing frame, so the standing point moved by its cut;
    # the raised twin's head is the same), and the three-quarter turn each way (no line is said on it)
    'gus_king': (82, 125, [None, None, None, (40, 56), (40, 56), None, None], 3),
}
# his own sprite sets that face us or side-on, said over (the take, the reach, the chin scratch, the crouch at a drain:
# parts/reactions.py wires each set's talk_overlay); the sets drawn from behind (take_up, saw_up, the grille's lift)
# have no face to draw on, so their lines are said after the pose, turned to us (shared.py TAKE/KNOCK/POSE_AT `then`)
SETS = {
    'take': (102, 151, [(68, 49), (68, 49)], 2),         # side-on to a door, a bunk or a table (one head, two arms)
    'take_spork': (102, 151, [(68, 49), (68, 49)], 2),   # the same with the spork in his hand (build_deeds.py)
    'reach': (91, 128, [(58, 34)], 2),
    'eat': (68, 129, [(33, 24), (33, 25)], 3),           # the oatmeal: the spork at his lips, then the bite (build_hands.py)
    'read': (68, 129, [(35, 26)], 3),                    # a sheet of paper in both hands, his head bowed (build_hands.py)
    'write': (68, 129, [(35, 26), (35, 26)], 3),         # the same with the pencil on it, writing (build_hands.py, polish round 7)
    'read_letter': (68, 129, [(35, 26)], 3),             # the letter he has just written, read over (build_hands.py, polish round 7)
    'pencil': (68, 129, [(31, 24)], 3),                  # the pencil tucked behind his ear (build_hands.py)
    'scratch': (68, 129, [(33, 22), (39, 22)], 3),       # facing us, then three-quarter with a hand to his chin (as idle's)
    'crouch_down': (91, 128, [(67, 55), (67, 56)], 2),   # crouched over a drain, side-on; the second frame a pixel lower
    # at floor level (build_floor.py, polish round 5): the hand down at the floor, then up with the drain's hair (his
    # teeth bared); the form slid along the floor, then the empty hand; halfway up from a squat or a kneel
    'crouch_reach': (100, 108, [(80, 35), (72, 32)], 2),
    'crouch_slide': (100, 108, [(60, 40), (80, 35)], 2),
    'rise': (100, 108, [(75, 19)], 2),
    'palm': (102, 151, [(68, 49)], 2),                     # the take set's arm with a flat palm on the wire (build_hands.py)
    'work': (68, 129, [(33, 25)] * 2, 3),                # facing us, a craft in his hands (build_work.py): his head bent to them
    # the same pose with the thing each craft makes between his hands (build_work.py PROPS; drawn, polish round 4)
    **{f'work_{p}': (68, 129, [(33, 25)] * 2, 3) for p in ('line', 'hook', 'radio', 'foil', 'head', 'hair', 'blade', 'mirror')},
}


def sheet(name):
    return np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA'))


def drawings(row, fw):
    seen, out = {}, []
    for c in range(row.shape[1] // fw):
        out.append(seen.setdefault(hashlib.md5(row[:, c * fw:(c + 1) * fw].tobytes()).hexdigest(), len(seen)))
    return out


def match_head(head, frame, search=8):
    """Where the standing head sits in a walking frame: the offset (dx, dy) with the smallest colour difference over
    the head's opaque pixels, and that difference (mean per channel, 0-255)."""
    x0, y0, x1, y1 = IDLE_HEAD
    h = head.astype(int)
    solid = h[..., 3] > 0
    best = None
    for dy in range(-search, search + 1):
        for dx in range(-search, search + 1):
            if y0 + dy < 0 or x0 + dx < 0 or y1 + dy > FH or x1 + dx > FW:
                continue
            f = frame[y0 + dy:y1 + dy, x0 + dx:x1 + dx].astype(int)
            miss = solid & (f[..., 3] == 0)
            err = np.abs(f[..., :3] - h[..., :3])[solid].mean() + 255 * miss.mean()
            if best is None or err < best[2]:
                best = (dx, dy, err)
    return best


def overlay(name, base, fw, fh, points, width, extra=None):
    out = f'sprites/{name}_mouth.png'
    _, spec = drawn_mouth_overlay(base, fw, fh, len(points), points, width=width, shapes=3, out=out)
    spec.update(extra or {})
    print(f'  {out}: {spec["columns"]} column(s), {spec["shapes"]} shapes of {spec["frame_width"]}x{spec["frame_height"]}')
    return spec


specs = {}
print("Gus's talking mouth:")
idle = sheet('gus_idle')
down = idle[:FH]                                       # idle directions: down, right, up
cols = drawings(down, FW)
assert max(cols) + 1 == len(IDLE_DOWN), f'gus_idle: {max(cols) + 1} drawings facing us, {len(IDLE_DOWN)} mouth points'
specs['idle'] = overlay('gus_idle', down, FW, FH, [IDLE_DOWN[d] for d in cols], 3, {'directions': ['down']})

walk = sheet('gus_walk')
row = ['right', 'down', 'up'].index('down')           # walk directions: right, down, up
wdown = walk[row * FH:(row + 1) * FH]
x0, y0, x1, y1 = IDLE_HEAD
head = down[y0:y1, x0:x1]
points = []
for c in range(wdown.shape[1] // FW):
    dx, dy, err = match_head(head, wdown[:, c * FW:(c + 1) * FW])
    assert err < 40, f'gus_walk column {c}: no head like the standing one (best difference {err:.0f})'
    points.append((IDLE_DOWN[0][0] + dx, IDLE_DOWN[0][1] + dy))
print(f'  walk mouths (matched): {points}')
specs['walk'] = overlay('gus_walk', wdown, FW, FH, points, 3, {'directions': ['down']})

for name, (fw, fh, pts, width) in POSES.items():
    base = sheet(name)
    assert base.shape[0] == fh and base.shape[1] == fw * len(pts), (name, base.shape)
    specs[name] = overlay(name, base, fw, fh, pts, width)

for name, (fw, fh, pts, width) in SETS.items():
    base = sheet(f'gus_{name}')
    assert base.shape[0] == fh and base.shape[1] == fw * len(pts), (name, base.shape)
    specs[name] = overlay(f'gus_{name}', base, fw, fh, pts, width)

with open('scripts/gus_talk.json', 'w') as f:
    json.dump(specs, f, indent=2)
    f.write('\n')
