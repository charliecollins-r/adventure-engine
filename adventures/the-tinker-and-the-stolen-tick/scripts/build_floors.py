#!/usr/bin/env python3
"""Every walking room's floor mask, drawn as a polygon round its open ground (CLAUDE.md rule 16): nothing painted in the
foreground, no furniture and no ledge is inside it. Points are game pixels (480x270). Each mask is the picture with its
floor pure magenta, backgrounds/floor_masks/<view>.png; build_adventure.py traces the walk_area from it and this script
proves that floor against it.

    python3 scripts/build_floors.py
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
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from advkit import floors

ROOMS = {
    # the grass, short of the cart's shafts and wheel, the tall grass in both corners, and the feet of tower and stalls
    'green': [
        (24, 192),
        (80, 192),
        (98, 189),
        (134, 190),
        (150, 194),
        (312, 194),
        (318, 214),
        (336, 228),
        (404, 224),
        (420, 218),
        (448, 217),
        (446, 226),
        (420, 236),
        (408, 262),
        (70, 262),
        (66, 224),
        (24, 210),
    ],
    'tower': [(34, 208), (76, 206), (420, 205), (424, 220), (446, 236), (450, 262), (26, 262), (26, 224)],
    # the boards: round the hatch, short of the broken edge and the beam's root
    'loft': [(166, 194), (252, 194), (254, 230), (300, 231), (318, 262), (16, 262), (16, 243), (150, 242), (166, 206)],
    'church': [(104, 216), (196, 208), (286, 206), (396, 200), (412, 190), (446, 190), (456, 212), (458, 262), (196, 262), (176, 236)],
    # the sandy road, short of the corner grass and the hollow stump
    'cross': [
        (0, 176),
        (24, 186),
        (84, 203),
        (168, 204),
        (230, 204),
        (376, 202),
        (430, 194),
        (480, 180),
        (480, 194),
        (424, 202),
        (404, 224),
        (388, 262),
        (92, 262),
        (72, 230),
        (30, 206),
        (0, 200),
    ],
    # the road up to the bridge's near wall, over the heads of the bulrushes, then the bank and the beach
    'bridge': [
        (0, 148),
        (40, 144),
        (84, 134),
        (94, 130),
        (90, 150),
        (96, 172),
        (112, 190),
        (146, 198),
        (184, 198),
        (222, 192),
        (262, 208),
        (296, 214),
        (238, 240),
        (206, 262),
        (134, 262),
        (112, 238),
        (100, 204),
        (70, 190),
        (50, 172),
        (40, 158),
        (0, 158),
    ],
    'garden': [
        (20, 204),
        (76, 205),
        (86, 228),
        (124, 230),
        (134, 208),
        (188, 208),
        (342, 210),
        (398, 206),
        (402, 212),
        (372, 226),
        (356, 262),
        (46, 262),
        (40, 228),
        (20, 222),
    ],
    'parlour': [
        (22, 202),
        (78, 202),
        (84, 216),
        (104, 219),
        (262, 219),
        (264, 225),
        (328, 225),
        (334, 238),
        (396, 240),
        (402, 252),
        (450, 252),
        (450, 262),
        (22, 262),
    ],
}
for v, poly in ROOMS.items():
    pic = os.path.join(SCN, 'backgrounds', f'{v}.webp')
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{v}.png')
    m = Image.new('L', (480, 270))
    ImageDraw.Draw(m).polygon(poly, fill=255)
    m = ndimage.binary_dilation(
        np.asarray(m) > 0, np.hypot(*np.mgrid[-5:6, -6:7] / np.array([5, 6])[:, None, None]) <= 1
    )  # the ground goes on a little past where his feet may: half a boot
    m = np.repeat(np.repeat(m, 4, 0), 4, 1)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    floors.save_floor_mask(m, pic, out)
    area = floors.walk_area_from_mask(out, inset=(10, 10))
    bad = floors.check_floor(area['floor'], out, inset=8)
    if bad:
        sys.exit(f'{v}: the floor leaves the mask: {bad[:5]}')
    print(f'{v}: {len(area["floor"])} points')
