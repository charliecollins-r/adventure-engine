#!/usr/bin/env python3
"""The Wreck of the Marguerite: the floor mask of every walking room (CLAUDE.md rule 16), and the water she can
float in with her boots off.

Two masks a room:
  backgrounds/floor_masks/<room>.png        the open floor she stands on in her weighted boots: the sand, the deck,
                                            the carpet, never the foot of a piano or a safe (she is drawn over the
                                            painting, so she must not stand where they should hide her).
  backgrounds/floor_masks/<room>_float.png  where her feet can be while she floats (boots off): the floor and the
                                            open water above it, up to the high things she floats to (the porthole,
                                            the top bunk, the shaft, the ledge in the air pocket). Only the rooms
                                            where she may take her boots off have one.
Both are drawn here as polygons round what each painting shows (read off a 960x720 grid over the picture), minus
EXCLUDE boxes, saved as the painting with the area pure magenta (advkit.floors.save_floor_mask), traced by
build_scenario.py (advkit.floors.walk_area_from_mask) and proved here (advkit.floors.check_floor) and by
    node tools/preview-hotspots.mjs scenarios/wreck-of-the-marguerite/scenario.json <room> --check \
        --mask scenarios/wreck-of-the-marguerite/backgrounds/floor_masks/<room>.png --clean --ghosts
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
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
import cv2
from advkit import floors

INSET = (24, 14)
# the open floor of each painting (960x720 units), and what stands on it, top to base
FLOORS = {
    'launch': ([(330, 485), (560, 452), (625, 480), (640, 590), (805, 598), (835, 640), (830, 712), (330, 712),
                (300, 640)],
               [[250, 560, 140, 140]]),                     # the coiled air hose
    'descent': ([(300, 565), (450, 515), (700, 505), (850, 525), (865, 640), (780, 690), (300, 690), (262, 640)], []),
    'bow': ([(430, 612), (560, 565), (720, 582), (860, 600), (880, 690), (600, 700), (400, 700), (345, 680)],
            [[738, 520, 66, 60]]),                          # the basket line's sinker
    'promenade': ([(170, 478), (800, 478), (825, 560), (785, 690), (205, 690), (165, 600)], []),
    'funnel': ([(140, 478), (470, 488), (630, 492), (820, 482), (840, 560), (780, 690), (205, 690), (145, 600)], []),
    'stern': ([(150, 482), (600, 470), (830, 482), (850, 560), (780, 690), (205, 690), (150, 600)],
              [[322, 450, 86, 85],                          # the Corbetts' sinker
               [735, 440, 120, 135]]),                      # the rudder's heel
    'staircase': ([(180, 612), (785, 612), (805, 706), (165, 706)], []),
    'ballroom': ([(250, 520), (920, 520), (940, 706), (240, 706)], []),
    'cabin14': ([(150, 482), (700, 482), (760, 560), (740, 706), (170, 706), (140, 600)], []),
    'dining': ([(180, 452), (770, 452), (800, 560), (760, 706), (200, 706), (180, 600)], []),
    'galley': ([(160, 422), (900, 422), (920, 560), (880, 706), (170, 706), (150, 560)],
               [[615, 408, 280, 165]]),                     # the provisions hatch, open to the hold
    'music': ([(470, 512), (900, 502), (920, 706), (262, 706), (250, 600), (400, 562)], []),
    'purser': ([(150, 482), (860, 482), (880, 706), (160, 706)], []),
    'wireless': ([(325, 422), (880, 422), (915, 706), (45, 706), (45, 592), (325, 592)], []),
    'bridge': ([(120, 542), (800, 542), (880, 700), (80, 700)], []),
    'hold': ([(225, 492), (800, 492), (860, 600), (800, 706), (200, 706), (150, 600)],
             [[790, 588, 170, 132],                         # the crate in the corner
              [262, 440, 116, 104]]),                       # the crate in front of the motor car
    'engine': ([(170, 442), (780, 442), (810, 560), (780, 706), (200, 706), (170, 600)], []),
    'boiler': ([(205, 502), (900, 482), (920, 706), (232, 706), (205, 600)], []),
}
# where her feet may be while she floats: the floor and the water over it
FLOATS = {
    'promenade': ([(170, 250), (800, 250), (825, 560), (785, 690), (205, 690), (165, 600)], []),
    'staircase': ([(150, 250), (800, 250), (805, 706), (165, 706)], []),
    'ballroom': ([(250, 330), (920, 330), (940, 706), (240, 706)], []),
    'cabin14': ([(150, 330), (720, 330), (760, 560), (740, 706), (170, 706), (140, 600)], []),
    'dining': ([(180, 300), (770, 300), (800, 560), (760, 706), (200, 706), (180, 600)], []),
    'galley': ([(160, 300), (900, 300), (920, 560), (880, 706), (170, 706), (150, 560)], [[615, 408, 280, 165]]),
    'music': ([(470, 330), (900, 330), (920, 706), (262, 706), (250, 600), (400, 562)], []),
    'purser': ([(150, 330), (860, 330), (880, 706), (160, 706)], []),
    'wireless': ([(325, 330), (880, 330), (915, 706), (45, 706), (45, 592), (325, 592)], []),
    'bridge': ([(120, 330), (800, 330), (880, 700), (80, 700)], []),
    'hold': ([(225, 330), (800, 330), (860, 600), (800, 706), (200, 706), (150, 600)], [[790, 588, 170, 132]]),
    'engine': ([(170, 330), (780, 330), (810, 560), (780, 706), (200, 706), (170, 600)], []),
    'boiler': ([(205, 290), (900, 290), (920, 706), (232, 706), (205, 600)], []),
}


def mask_of(poly, exclude):
    m = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    for x, y, w, h in exclude:
        m[y:y + h, x:x + w] = 0
    return m.astype(bool)


def build(name, room, spec, also=None):
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{name}.png')
    m = mask_of(*spec)
    if also:    # the water column holds the floor too: afloat she can sink to anywhere she could stand
        m |= mask_of(*also)
    floors.save_floor_mask(m, os.path.join(SCN, 'backgrounds', f'{room}.webp'), out)
    area = floors.walk_area_from_mask(out, inset=INSET)
    bad = floors.check_floor(area['floor'], out, inset=10)
    if bad:
        sys.exit(f'{name}: the floor leaves the mask: {bad[:5]}')
    print(f'{name}: {len(area["floor"])} points' + (f', {len(area["blocked"])} blocked' if 'blocked' in area else ''))


if __name__ == '__main__':
    os.makedirs(os.path.join(SCN, 'backgrounds', 'floor_masks'), exist_ok=True)
    for room, spec in FLOORS.items():
        build(room, room, spec)
    for room, spec in FLOATS.items():
        build(f'{room}_float', room, spec, also=FLOORS[room])
