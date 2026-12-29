#!/usr/bin/env python3
"""Nell's mouth on the poses she speaks from, drawn by code on her own sheets (no new pictures; Ground Rule 27, the
hero always talks on screen; polish round 1: only her idle, walk, talk, sit and get-up sets had mouth art, so every
line said kneeling, chopping, reaching, waving, holding the torch or the mirror, wading or sickening was said with a
shut mouth).

sprites/<sheet>_mouth.png   a talk_overlay per pose sheet: closed, then one and two game pixels open
                            (advkit.sprites.drawn_mouth_overlay, one point per column)
scripts/pose_talk.json      each overlay's talk_overlay block by sheet name, read by build_adventure.py (her sprite
                            sets and the pose props that stand in for her)

The points were measured on the sheets at 6-12x: the closed mouth's row is the darkest red-brown in the lower half of
the face (or the teeth on the sick frames), two pixels wide toward the face's front. A column whose face is turned away,
bowed into her knees or covered (a vial, the water vine, her hands over her face, face down on the ground) has None:
its patch is the frame itself. Not here: the deaths she says nothing in, and sheets no line is said over.
Run from the adventure folder, after build_sprites.py and build_reactions.py (make.py art does).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.sprites import drawn_mouth_overlay  # noqa: E402

# the kneel's closed mouth (polish round 5: the kneel is read at its own coarser step, build_sprites.py KNEEL_STEP; it
# was (47, 17) on the old read): the dark red-brown pixel under the nose at the face's front, row 14; the sheets built
# on the kneel (build_reactions.py kneel_with) widen it by the same on both sides, so their mouths move with the pad
KX, KY = 50, 14

# sheet -> (frame width, one closed-mouth point per column or None), frame pixels
MOUTHS = {
    'nell_sicken': (52, [(30, 15), (30, 15), None, None, (30, 45), (30, 45), None]),   # hands to her mouth, curled up
    'nell_poisoned': (52, [None, None, None, (30, 18), (30, 18), None, None, (30, 48), (30, 48), None]),  # the bite
    'nell_eat': (73, [(34, 15)]),
    'nell_kneel': (64, [(KX, KY)]),
    'nell_kneel_r': (64, [(KX, KY)]),
    'nell_crouch_r': (35, [(28, 13)]),                # the in-betweens (Dec 24 2026): the half crouch (a pixel in from the profile's edge, Dec 29 2026: the mouth audit)
    'nell_reach_half_r': (29, [(15, 14)]),            # ... and the arm half up
    'nell_kneel_torch_r': (76, [(KX + 6, KY)]),      # the kneel's own head, six pixels right (an exact match)
    'nell_kneel_ocote_r': (104, [(KX + 20, KY)]),    # polish round 4: the ocote held into the fire (20 pixels right)
    'nell_kneel_ocote_lit_r': (104, [(KX + 20, KY)]),  # ... and lit
    'nell_kneel_leaves_r': (96, [(KX + 16, KY)]),
    'nell_kneel_lighter_r': (76, [(KX + 6, KY)]),    # polish round 10: the lighter in her fist (six pixels right)
    'nell_kneel_lighter_spark_r': (76, [(KX + 6, KY)]),  # ... and its sparks    # ... and the armful of leaves (16 pixels right)
    'nell_chop_low_smear_r': (106, [(62, 20)]),   # the lane's swing (Dec 27 2026): chop_down's head lowered and leant
    'nell_chop_low_r': (106, [(64, 23)]),         # ... (1, 2) on the smear, (3, 6) on the strike (build_sprites.py)
    'nell_chop_low_recover_r': (106, [(62, 20)]),  # ... and the smear's body as she lifts the blade out
    'nell_chop_up_r': (73, [(43, 21)]),
    'nell_chop_up_l': (73, [(29, 21)]),
    'nell_chop_down_r': (106, [(61, 17)]),
    'nell_chop_down_l': (106, [(44, 17)]),
    'nell_chop_high_r': (57, [(32, 40)]),        # Dec 27 2026: 57 wide, the blade over the fist's middle (her body 3 left)
    'nell_hand_out': (74, [(37, 18)]),
    'nell_reach': (45, [(26, 22)]),
    'nell_reach_high_l': (45, [(20, 22)]),
    'nell_offer_l': (45, [(20, 29)]),
    'nell_coil_r': (29, [(19, 13)]),
    'nell_slip': (96, [(27, 19), (27, 19), (31, 36)]),
    'nell_wave': (51, [(29, 22)] * 9),
    'nell_torch_r': (74, [(37, 18)]),
    'nell_torch_lean_r': (146, [(73, 18)] * 3),
    'nell_dead_air': (106, [(53, 19)] * 4 + [(60, 20), None, None, None]),
    'nell_recoil': (45, [(26, 14), (23, 14)]),
    'nell_mirror_r': (73, [(34, 15)]),
    'nell_ford': (68, [(41, 19), (41, 18)]),
    'nell_clap': (74, [(37, 20), None, (37, 20), None]),   # her hands meet in front of her face on 1 and 3
}

# The open mouth's colours, from her own lips (polish round 4): the default picks the darkest pixel near the point,
# which on her dotted outline is near-black, and a 2x2 black block read as a hole in her cheek. A dark red-brown
# over a lip tone (her kneel sheet's own mouth pair, a shade darker) reads as a mouth on every sheet.
MOUTH_COLOURS = ((0x4f, 0x1a, 0x18), (0xa1, 0x53, 0x3c))

specs = {}
print("Nell's mouth on her poses:")
for name, (fw, pts) in MOUTHS.items():
    base = np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA'))
    assert base.shape[1] == fw * len(pts), (name, base.shape, fw, len(pts))
    out = f'sprites/{name}_mouth.png'
    _, spec = drawn_mouth_overlay(base, fw, base.shape[0], len(pts), pts, width=2, shapes=3, out=out,
                                  colours=MOUTH_COLOURS, lip_from=2)
    specs[name] = spec
    print(f'  {out}')
with open('scripts/pose_talk.json', 'w') as f:
    json.dump(specs, f, indent=2)
    f.write('\n')
