#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: every walking room's floor mask, made from its picture with no human in the loop (CLAUDE.md rule 16).

advkit.floors.floor_mask_from_painting() flood-fills the open floor from each room's SEEDS; EXCLUDE cuts the floor
under and behind furniture and everything painted in the foreground, from its top to the frame's foot (he is
always drawn over the picture, so he must never stand where the desk should hide him). Each mask is the picture with
its floor pure magenta, backgrounds/floor_masks/<view>.png; build_adventure.py traces the walk_area from it and this
script proves that floor against it.

    python3 adventures/<id>/scripts/build_floors.py

When a real room lands (make.py pictures, then build_rooms.py), refit its SEEDS (a point on every differently lit
patch of floor) and EXCLUDE ([x, y, w, h] in 960x720 units) to it, run this, LOOK at the mask, then prove the
whole figure along every walk:
    node tools/preview-hotspots.mjs <adventure.json> <view> --check --mask <its mask> --clean --ghosts --walks
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit import floors

ROOMS = {   # view: (seeds, exclude)
    'room': ([(480, 650), (200, 690), (800, 650)], [[150, 530, 280, 66]]),        # the desk, down to its legs' feet
    'hall': ([(480, 650), (200, 660), (800, 660)], [[380, 490, 200, 70]]),        # the cellar hatch and its rim
    'garden': ([(300, 660), (520, 690), (800, 660)], [[410, 470, 450, 90]]),      # the flowerpots
    'gate': ([(480, 650), (200, 660), (800, 660)], []),
}
for v, (seeds, exclude) in ROOMS.items():
    pic = os.path.join(SCN, 'backgrounds', f'{v}.webp')
    if not os.path.exists(pic):
        pic = os.path.join(SCN, 'backgrounds', 'standin', f'{v}.png')
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{v}.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    mask = floors.floor_mask_from_painting(pic, seeds, exclude=exclude, grid=4, out=out)
    area = floors.walk_area_from_mask(out, inset=(22, 14))
    bad = floors.check_floor(area['floor'], out, inset=10)
    if bad:
        sys.exit(f'{v}: the floor leaves the mask: {bad[:5]}')
    print(f'wrote backgrounds/floor_masks/{v}.png: {int(mask.sum())} square units of floor, {len(area["floor"])} points')
