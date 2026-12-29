#!/usr/bin/env python3
"""Talking mouths for everyone Gus talks to (Ground Rule 26, owner Dec 20 2026: "Any character that is speaking needs
to have their mouth animated"), drawn by code on each person's own pixel grid: no new pictures.

sprites/<sheet>_mouth.png   a talk_overlay sheet per person sheet (advkit.sprites.drawn_mouth_overlay): closed, then a
                            mouth one and two game pixels open under the closed mouth's line
scripts/mouths.json         each overlay's talk_overlay block, read by the generator (parts/_kit.py mouth())

Each point is the middle of the closed mouth in frame pixels, measured on the sheets at 8-20x; None where the face is
turned away or a hand, a cigarette or the cornbread covers the mouth, and on frames already drawn wide open (Tank's
shout). The sheets are idle loops of a few distinct drawings, so the points are given per drawing, in the order the
loop first shows them, and checked against the sheet. Not here: the food-slot bodies (no head in the slot) and Kroll's
night face at the door window (a three-pixel sliver whose mouth falls outside the glass, under his flashlight's flare);
his day face at the same window moves.
Run from the adventure folder, after build_people.py and build_props.py (they make the sheets).
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.sprites import drawn_mouth_overlay  # noqa: E402

# sheet: (frame width, frame height, [mouth point per distinct drawing, in first-shown order])
MOUTHS = {
    # the door window's slit, read at two sheet pixels a game pixel (build_people.py FACE_DENSITY, round 21)
    'face_dunleavy': (10, 94, [(6, 66)] * 3),      # under the moustache, by the slit's right edge
    'face_kroll': (10, 94, [(6, 68)] * 3),
    'face_shoes': (10, 94, [(6, 60)] * 3),
    'shower_kroll': (34, 133, [(29, 24), (30, 24), (29, 24), (28, 24)]),        # under the moustache
    'shower_dunleavy': (56, 125, [(25, 21), (27, 22)]),                        # in profile by the bar; then to us
    'dunleavy_smoke': (64, 201, [None, (22, 71), (22, 71), (22, 71)]),         # hand at his lips; the cigarette in them; the watch, smoking, then on duty (one head for the loop since polish round 9: the watch wears the profile's)
    'chow_guard': (86, 116, [(45, 21), (34, 21), None, (45, 21)]),            # the CO at the detector (read 10% larger, polish round 6); the wand raised turns his head; the yawn covers it
    'chow_shoes': (56, 46, [(29, 19), (20, 19), None, (29, 20)]),              # the sneeze; the grin opens wider
    'preacher': (41, 108, [(20, 18), None, (23, 19), (21, 18)]),               # the cough
    'chow_tank_r': (60, 58, [(30, 19), None, (30, 19), None, (30, 20), (30, 21)]),   # build_reactions.py: + the nod's two dips                   # the cornbread; the shout
    'chow_tank_stand': (67, 79, [(33, 21)]),   # two rows of crown on top (build_props.py crown, round 21)
    'chow_ruiz_r': (64, 65, [(41, 33), (41, 33), (35, 29), (41, 33)]),          # build_reactions.py: 7 rows of headroom; head lifted 2 (only his crown to his brows, rows 7-27: the mouth stays, Dec 29 2026 the mouth audit), then looking up at Gus (under his moustache), writing (Dec 24 2026, the owner: off his mouth; the look-up point sat on his cheek, re-measured at 20x)
}


def drawings(sheet, fw):
    """The index of each column's distinct drawing, numbered in the order the loop first shows them."""
    seen, out = {}, []
    for c in range(sheet.shape[1] // fw):
        out.append(seen.setdefault(hashlib.md5(sheet[:, c * fw:(c + 1) * fw].tobytes()).hexdigest(), len(seen)))
    return out


specs = {}
for name, (fw, fh, points) in MOUTHS.items():
    path = f'sprites/{name}.png'
    sheet = np.asarray(Image.open(path).convert('RGBA'))
    assert sheet.shape[0] == fh and sheet.shape[1] % fw == 0, (name, sheet.shape)
    cols = drawings(sheet, fw)
    assert max(cols) + 1 == len(points), f'{name}: {max(cols) + 1} drawings in the sheet, {len(points)} mouth points'
    out = f'sprites/{name}_mouth.png'
    _, spec = drawn_mouth_overlay(sheet, fw, fh, len(cols), [points[d] for d in cols], width=3, shapes=3, out=out)
    specs[name] = spec
    print(f'{out}: {spec["columns"]} column(s), {spec["shapes"]} shapes of {spec["frame_width"]}x{spec["frame_height"]}')
json.dump(specs, open('scripts/mouths.json', 'w'), indent=2)
