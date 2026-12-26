#!/usr/bin/env python3
"""Amos's mouth on the poses he speaks from, drawn by code on his own sheets (no new pictures; Ground Rule 27, the hero
always talks on screen; round 24, the panel: only `idle` and `in_gale` had mouth art, so every line said kneeling,
reaching, pouring, winding, fishing, holding the book or waking at the table was said with a shut mouth).

sprites/keeper_<pose>_mouth.png   a talk_overlay per pose sheet: closed, then one and two game pixels open, under the
                                  moustache (advkit.sprites.drawn_mouth_overlay, one point per column)
scripts/pose_talk.json            each overlay's talk_overlay block, read by build_adventure.py (his sprite sets, and
                                  the kneel and doze props that stand in for him)

The standing poses (reach, wind, fish, fish_up, crank, book, strike, grip) are drawn from one head (build_clockwork.py
copies the strike frame's), so they share its mouth point; this script finds that head in each frame (an exact
match) so a redrawn pose keeps its mouth, and fails if a frame has lost it. The pour, the kneels and the doze have
heads of their own, measured on the sheets at 16x. Not here: the gale and the blast (deaths, no line said in them),
the doze's sleeping and empty-chair frames (no face, no line).
Run from the adventure folder, after build_sprites.py and build_clockwork.py (make.py art does).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.sprites import drawn_mouth_overlay  # noqa: E402

def sheet(name):
    return np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA'))

# the standing poses' shared head: brow to beard in keeper_reach.png, and its mouth (frame pixels, facing right)
REF, HEAD, REF_MOUTH = 'keeper_reach', (26, 6, 44, 26), (38, 22)
SHARED = {'keeper_reach': 67, 'keeper_wind': 71, 'keeper_fish': 67, 'keeper_fish_up': 83, 'keeper_crank': 67,
          'keeper_book': 67, 'keeper_strike': 67, 'keeper_grip': 67,
          # the reach fitted to each deed (polish round 2): leant in, leant low, and the thing in his hands
          **{f'keeper_reach_{v}': 91 for v in ('in', 'in_scissors', 'in_wick', 'low', 'low_kipper', 'low_matches',
                                               'low_dry')},
          'keeper_pour_in': 91,
          'keeper_reach_up': 91,             # the hands up at the sash (polish round 4)
          'keeper_reach_in_match': 99,       # the lean in with the lit match (polish round 3), 4 wider each side
          **{f'keeper_reach_{v}': 67 for v in ('kipper', 'scissors', 'hook', 'twine')},
          **{f'keeper_book_{v}': 67 for v in ('shut', 'open', 'flick', 'snip', 'key')},
          # the book lowered back onto the watch room's case (polish round 8), the lean's 12 each side
          'keeper_book_low': 91, 'keeper_book_low_empty': 91,
          # the deadly pours in the keeper's room (polish round 8)
          **{f'keeper_pour_{w}{h}': 91 for w in ('lamp', 'stove') for h in ('', '_held')}}
# heads of their own (frame w, [point per column or None]); profile and three-quarter heads take a mouth 2 wide
OWN = {
    'keeper_pour': (99, [(55, 23)]),                                  # the can tipped, head turned to the font
    'keeper_kneel_tap_r': (102, [(57, 23), (72, 36), (72, 36)]),     # the stoop, then the head bowed over his hands
    'keeper_kneel_can_r': (102, [(57, 23), (72, 36), (72, 36)]),
    'keeper_kneel_fill_r': (102, [(57, 23), (72, 36), (72, 36)]),
    'keeper_kneel_box_r': (89, [(57, 23), (52, 25), (52, 25)]),      # the high reach: head up to the box's lid
    'keeper_kneel_dish_l': (102, [(44, 23), (29, 36), (29, 36)]),    # the tap's kneel mirrored
    'keeper_kneel_dish_hold_l': (102, [(44, 23), (29, 36), (29, 36)]),
    'keeper_doze': (75, [None, (27, 20), None]),                      # asleep (no face), waking, the chair alone
    'keeper_rail_grip': (75, [(51, 22)]),                             # his fists on the rail (build_rail.py, polish round 7)
}

def find_head(frame):
    """Where the shared head sits in `frame` (dx, dy from the reference), exact or not at all."""
    x0, y0, x1, y1 = HEAD
    head = sheet(REF)[y0:y1, x0:x1]
    h, w = head.shape[:2]
    for y in range(frame.shape[0] - h + 1):
        for x in range(frame.shape[1] - w + 1):
            if np.array_equal(frame[y:y + h, x:x + w], head):
                return x - x0, y - y0
    return None

specs = {}
print("Amos's mouth on his poses:")
for name, fw in SHARED.items():
    base = sheet(name)
    pts = []
    for c in range(base.shape[1] // fw):
        off = find_head(base[:, c * fw:(c + 1) * fw])
        assert off is not None, f'{name} column {c}: the standing head is not in it (redrawn? measure its mouth)'
        pts.append((REF_MOUTH[0] + off[0], REF_MOUTH[1] + off[1]))
    out = f'sprites/{name}_mouth.png'
    _, spec = drawn_mouth_overlay(base, fw, base.shape[0], len(pts), pts, width=2, shapes=3, out=out)
    specs[name] = spec
    print(f'  {out}: {pts}')
for name, (fw, pts) in OWN.items():
    base = sheet(name)
    assert base.shape[1] == fw * len(pts), (name, base.shape)
    out = f'sprites/{name}_mouth.png'
    _, spec = drawn_mouth_overlay(base, fw, base.shape[0], len(pts), pts, width=2, shapes=3, out=out)
    specs[name] = spec
    print(f'  {out}: {pts}')
with open('scripts/pose_talk.json', 'w') as f:
    json.dump(specs, f, indent=2)
    f.write('\n')
