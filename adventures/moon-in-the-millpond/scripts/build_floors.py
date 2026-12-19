#!/usr/bin/env python3
"""The Moon Fell in the Millpond: the floor masks of the four rooms, made from their paintings with no human in the loop
(CLAUDE.md rule 16).

Each floor is a polygon painted over the painting, kept clear of the space behind
furniture (she is always drawn over the painting, so she must never stand where the armchair should hide her) and the
water (the pond's bank is the floor: she never walks the jetty). Each mask is the painting with its floor pure
magenta, backgrounds/floor_masks/<view>.png; build_adventure.py traces the walk_area from it and this script proves
that floor against it.

    python3 adventures/moon-in-the-millpond/scripts/build_floors.py

Then LOOK at each mask once, and:
    node tools/preview-hotspots.mjs adventures/moon-in-the-millpond/adventure.json pond --check --mask adventures/moon-in-the-millpond/backgrounds/floor_masks/pond.png --clean --ghosts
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
    'pond': [(0, 614), (176, 614), (176, 652), (228, 652), (228, 614), (318, 614), (318, 636), (496, 636),
             (496, 614), (960, 614), (960, 720), (0, 720)],
    # the planks, in front of the hearth's slab, the armchair's feet, the millstones' platform, the sacks and the table
    'mill': [(0, 660), (196, 614), (362, 614), (368, 550), (960, 550), (960, 720), (0, 720)],
    # the bee garden's lawn, in front of the bee bench's feet and the hedge's wall, clear of the foxgloves and the
    # lavender in the near left corner (they are in front of her: she never walks among them)
    'garden': [(280, 540), (540, 540), (580, 512), (960, 506), (960, 720), (290, 720), (280, 660)],
    # the near bank of the race: in front of the mill's wall and the race's stone lip, clear of the ferns in the near
    # right corner; the footbridge's end is off the floor (she steps onto it only on purpose)
    'race': [(0, 622), (340, 618), (640, 616), (700, 592), (760, 566), (838, 556), (852, 568), (796, 610),
             (742, 646), (722, 720), (0, 720)],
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
