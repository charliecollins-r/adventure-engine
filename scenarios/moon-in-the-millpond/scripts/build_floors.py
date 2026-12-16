#!/usr/bin/env python3
"""The Moon Fell in the Millpond: the floor masks of both rooms, made from their paintings with no human in the loop
(CLAUDE.md rule 16).

Each floor is a polygon painted over the painting, kept clear of the space behind
furniture (she is always drawn over the painting, so she must never stand where the armchair should hide her) and the
water (the pond's bank is the floor: she never walks the jetty). Each mask is the painting with its floor pure
magenta, backgrounds/floor_masks/<view>.png; build_scenario.py traces the walk_area from it and this script proves
that floor against it.

    python3 scenarios/moon-in-the-millpond/scripts/build_floors.py

Then LOOK at each mask once, and:
    node tools/preview-hotspots.mjs scenarios/moon-in-the-millpond/scenario.json pond --check --mask scenarios/moon-in-the-millpond/backgrounds/floor_masks/pond.png --clean --ghosts
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit."""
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

from PIL import Image, ImageDraw

# Both floors are flat colour fields split by dark plank and path outlines, which a colour flood stops at, so each
# floor is painted as one polygon over the painting (960x720 units), the way an owner would paint a mask.
ROOMS = {
    # the bank: the grass and the path to the mill door, below the water's edge; the signpost's foot and the jetty's
    # foot cut out (she stands in front of them, never on them)
    'pond': [(0, 606), (168, 606), (168, 634), (218, 634), (218, 606), (362, 606), (362, 628), (440, 628),
             (440, 606), (960, 606), (960, 720), (0, 720)],
    # the planks, in front of the hearth's slab, the armchair's feet, the millstones' box, the sacks and the table
    'mill': [(0, 642), (100, 614), (196, 596), (366, 596), (372, 548), (532, 548), (532, 562), (640, 562),
             (644, 548), (960, 548), (960, 720), (0, 720)],
}
for view, poly in ROOMS.items():
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{view}.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = Image.open(os.path.join(SCN, 'backgrounds', f'{view}.webp')).convert('RGB')
    sx, sy = im.width / 960, im.height / 720
    ImageDraw.Draw(im).polygon([(x * sx, y * sy) for x, y in poly], fill=(255, 0, 255))
    im.save(out)
    mask = floors.floor_mask(out)
    area = floors.walk_area_from_mask(out, inset=(20, 10))
    bad = floors.check_floor(area['floor'], out, inset=8)
    if bad:
        sys.exit(f'{view}: the floor leaves the mask: {bad[:5]}')
    print(f'wrote backgrounds/floor_masks/{view}.png: {int(mask.sum())} square units of floor, {len(area["floor"])} points')
