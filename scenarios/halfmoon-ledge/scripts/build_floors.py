#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the room's floor mask, made from its painting with no human in the loop (CLAUDE.md rule 16).

advkit.floors.floor_mask_from_painting() flood-fills the open floor from SEEDS; EXCLUDE cuts the floor under and
behind furniture (he is always drawn over the painting, so he must never stand where the desk should hide him). The
mask is the painting with its floor pure magenta, backgrounds/floor_masks/room.png; build_scenario.py traces the
walk_area from it (advkit.floors.walk_area_from_mask) and this script proves that floor against it.

    python3 scenarios/halfmoon-ledge/scripts/build_floors.py

When the real painting lands (backgrounds/room.webp), refit SEEDS (a point on every differently lit patch of floor)
and EXCLUDE (furniture from its top down to its base) to it, run this, and LOOK at the mask once. Then:
    node tools/preview-hotspots.mjs scenarios/halfmoon-ledge/scenario.json room --check --mask scenarios/halfmoon-ledge/backgrounds/floor_masks/room.png --clean --ghosts
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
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

PAINTING = os.path.join(SCN, 'backgrounds', 'room.webp')
SEEDS = [(480, 690), (300, 640), (150, 700), (700, 690), (880, 705)]    # 960x720 units, on the open floor
# furniture from its top down to its base (he must never stand where it should hide him), in 960x720 units
EXCLUDE = [[0, 360, 250, 300],        # the stove, down to its feet
           [350, 440, 270, 192],      # the table, down to its legs' feet
           [600, 520, 90, 102],       # the wick box
           [665, 440, 165, 212],      # the barrel on its cradle
           [745, 0, 215, 664],        # the spiral stair, down to its foot
           [0, 0, 960, 560]]          # the wall
OUT = os.path.join(SCN, 'backgrounds', 'floor_masks', 'room.png')
os.makedirs(os.path.dirname(OUT), exist_ok=True)

mask = floors.floor_mask_from_painting(PAINTING, SEEDS, grid=6, exclude=EXCLUDE, out=OUT)
area = floors.walk_area_from_mask(OUT, inset=(22, 14))
bad = floors.check_floor(area['floor'], OUT, inset=10)
if bad:
    sys.exit(f'the floor leaves the mask: {bad[:5]}')
print(f'wrote backgrounds/floor_masks/room.png: {int(mask.sum())} square units of floor, {len(area["floor"])} points')
