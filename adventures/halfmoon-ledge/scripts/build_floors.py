#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the four rooms' floor masks, made from their paintings with no human in the loop
(CLAUDE.md rule 16, brief: conservative floors).

advkit.floors.floor_mask_from_painting() flood-fills the open floor from each room's SEEDS on the painting's own
480x270 grid; EXCLUDE cuts the floor under and behind furniture, from its top down to its base (he is always drawn
over the painting, so he must never stand where the table, the barrel, the stair or the lamp's pedestal should hide
him, and never on the hatch or out on the gallery). The masks are the paintings with their floors pure magenta,
backgrounds/floor_masks/<view>.png; build_adventure.py traces each walk_area from its mask (walk_area_from_mask) and
this script proves those floors against them.

    python3 adventures/halfmoon-ledge/scripts/build_floors.py
    node tools/preview-hotspots.mjs adventures/halfmoon-ledge/adventure.json room --check --mask adventures/halfmoon-ledge/backgrounds/floor_masks/room.png --clean --ghosts
    node tools/preview-hotspots.mjs adventures/halfmoon-ledge/adventure.json lamp_room --check --mask adventures/halfmoon-ledge/backgrounds/floor_masks/lamp_room.png --clean --ghosts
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

# (x, y, w, h) boxes in 960x720 units: one game pixel is 2 units across and 8/3 down
ROOMS = {
    'room': {
        'painting': 'backgrounds/room.webp',
        'seeds': [(480, 690), (560, 640), (190, 712), (720, 680), (860, 708)],
        'inset': (22, 16),
        'exclude': [[0, 0, 960, 530],           # the wall, down to where the boards start
                    [30, 410, 220, 290],        # the stove, its pipe and its feet
                    [276, 528, 62, 48],         # the cat's dish on the floor
                    [362, 370, 242, 222],       # the table, down to its legs' feet
                    [584, 450, 100, 130],       # the wick box
                    [662, 420, 132, 196],       # the oil butt on its cradle
                    [756, 0, 204, 662],         # the spiral stair, down to its foot
                    [0, 704, 960, 16]],         # the frame's bottom edge (his boots stay in the picture)
        # the dark crack in the boards at the stair's foot is floor, not a hole
        'include': [[700, 660, 120, 44]],
    },
    'lamp_room': {
        'painting': 'backgrounds/lamp_room.webp',
        # the floor is painted in rings of red-brown round the pedestal: a seed on each ring, and a wider tolerance
        'seeds': [(600, 690), (780, 660), (330, 700), (860, 640), (560, 600), (700, 580), (60, 650), (250, 704), (100, 700)],
        'tolerance': 44,
        'inset': (24, 12),
        'exclude': [[0, 0, 960, 545],           # the glazing, the wall below it and the rim of the floor
                    [120, 440, 300, 244],       # the hatch, its rail and the stair coming up through it, to its front lip
                    [416, 420, 128, 252],       # the lamp's pedestal, down to its foot
                    [790, 0, 170, 610],         # the gallery door and the gallery beyond it
                    [0, 520, 30, 200],          # the curve of the wall at the far left
                    [930, 0, 30, 720],          # the curve of the wall at the far right
                    [0, 718, 960, 2]],          # the frame's bottom edge
    },
    'watch_room': {
        'painting': 'backgrounds/watch_room.webp',
        # the boards are painted in light and dark planks: a seed on several, and a wider tolerance
        'seeds': [(400, 650), (300, 690), (560, 620), (150, 700), (480, 580), (250, 700), (400, 702), (560, 700),
                  (340, 600), (600, 660), (200, 680), (100, 700)],
        'tolerance': 44,
        # the open boards between the desk, the crate and the stairwell: the dark seams between planks count as floor
        'include': [[250, 540, 390, 144]],
        'exclude': [[0, 0, 960, 540],           # the wall, down to where the boards start
                    [40, 330, 214, 340],        # the standing desk, down to its feet
                    [[230, 0], [440, 0], [440, 562], [230, 596]],   # the bookcase, down to its plinth's foot and shadow
                    [490, 400, 180, 170],       # the crate of lamp chimneys and the floor just in front of it
                    [636, 0, 324, 704],         # the spiral stair and the stairwell it goes down through
                    [0, 684, 960, 36]],         # the bottom row of boards, broken by dark seams
    },
    'gallery': {
        'painting': 'backgrounds/gallery.webp',
        # the iron grating outside the lantern, inside its rail: open floor, but nowhere near the rail
        'seeds': [(500, 650), (560, 620), (440, 690), (600, 680)],
        'tolerance': 40,
        'exclude': [[0, 0, 960, 560],           # the sky, the sea and the rail along the far side
                    [0, 0, 360, 720],           # the lantern's glazing and the iron wall under it
                    [690, 0, 270, 720],         # the near rail coming round to the right
                    [[620, 560], [700, 560], [700, 660]],   # its lower bar crossing the grating's far corner
                    [0, 704, 960, 16]],         # the frame's bottom edge
    },
}
os.makedirs(os.path.join(SCN, 'backgrounds', 'floor_masks'), exist_ok=True)
for view, r in ROOMS.items():
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{view}.png')
    mask = floors.floor_mask_from_painting(os.path.join(SCN, r['painting']), r['seeds'], grid=4, tolerance=r.get('tolerance', 28),
                                           exclude=r['exclude'], include=r.get('include', ()), out=out)
    area = floors.walk_area_from_mask(out, inset=r.get('inset', (22, 14)))
    bad = floors.check_floor(area["floor"], out, inset=10)   # preview-hotspots --check's own margin
    if bad:
        sys.exit(f'{view}: the floor leaves the mask: {bad[:5]}')
    print(f'wrote backgrounds/floor_masks/{view}.png: {int(mask.sum())} square units of floor, {len(area["floor"])} points')
