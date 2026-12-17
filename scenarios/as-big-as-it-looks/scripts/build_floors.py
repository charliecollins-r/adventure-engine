#!/usr/bin/env python3
"""As Big as It Looks: the floor mask of every walking room (CLAUDE.md rule 16).

The masks are drawn here as polygons round the open ground each painting shows (960x720 units, read off the
painting), minus EXCLUDE: things standing on the ground from their top down to their base. Each mask is the painting
with its floor pure magenta, backgrounds/floor_masks/<room>.png (advkit.floors.save_floor_mask), the same file an
owner would paint; build_scenario.py traces each walk_area from it and this script proves that floor against it.

    python3 scenarios/as-big-as-it-looks/scripts/build_floors.py
    node tools/preview-hotspots.mjs scenarios/as-big-as-it-looks/scenario.json <room> --check \\
        --mask scenarios/as-big-as-it-looks/backgrounds/floor_masks/<room>.png --clean --ghosts
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(SCN, '..', '..', 'tools')))
import numpy as np
import cv2
from advkit import floors

INSET = (16, 10)
# the far side's paths are narrow because Dot is tiny on them: a smaller inset keeps both paths and their join
INSETS = {'valley': (5, 3), 'valley_sheep': (5, 3)}


def inset(room):
    return INSETS.get(room, INSET)
FLOORS = {
    # the lane and both verges, from the brook's near bank (y 387) to the front; the hedge's foot on the left, the
    # elm's roots on the right
    'lane': ([(150, 720), (160, 667), (185, 613), (250, 533), (330, 450), (385, 390), (860, 390), (845, 500),
              (770, 580), (730, 625), (900, 655), (955, 720)],
             [[632, 330, 34, 80]]),                  # the apple tree's trunk, down to its foot
    # the strip of packed earth at the front of the mouse village
    'village': ([(150, 560), (260, 522), (600, 517), (820, 527), (940, 542), (950, 700), (800, 712), (300, 712),
                 (200, 690), (150, 640)], []),
    # the two hillside paths: the left one up from the brook bank, over the narrow top of the bluff (where the sheep
    # sleeps) and down the right one to the gate
    'valley': ([(200, 700), (215, 650), (300, 610), (380, 550), (440, 480), (490, 410), (520, 360), (560, 335),
                (600, 345), (650, 385), (720, 440), (800, 500), (870, 560), (930, 620), (950, 705), (800, 708),
                (740, 620), (690, 560), (630, 490), (585, 430), (555, 398), (530, 402), (505, 440), (470, 500),
                (420, 570), (340, 640), (280, 690), (240, 710)], []),
    # the same with the sheep asleep across the top of the bluff: the left path stops short of it
    'valley_sheep': ([(200, 700), (215, 650), (300, 610), (380, 550), (440, 480), (490, 410), (506, 390), (530, 398), (505, 440), (470, 500),
                      (420, 570), (340, 640), (280, 690), (240, 710)], []),
    # the flagstone path and the two steps up to the door
    'doorstep': ([(20, 715), (30, 600), (230, 590), (240, 560), (290, 545), (300, 510), (670, 510), (690, 550),
                  (735, 560), (740, 595), (930, 600), (945, 715)], []),
}


def mask_for(room):
    poly, exclude = FLOORS[room]
    m = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    for x, y, w, h in exclude:
        m[y:y + h, x:x + w] = 0
    return m.astype(bool)


if __name__ == '__main__':
    os.makedirs(os.path.join(SCN, 'backgrounds', 'floor_masks'), exist_ok=True)
    for room in FLOORS:
        out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{room}.png')
        floors.save_floor_mask(mask_for(room), os.path.join(SCN, 'backgrounds', f'{room.split("_")[0]}.webp'), out)
        area = floors.walk_area_from_mask(out, inset=inset(room))
        bad = floors.check_floor(area['floor'], out, inset=min(8, inset(room)[0] - 2))
        if bad:
            sys.exit(f'{room}: the floor leaves the mask: {bad[:5]}')
        print(f'{room}: {len(area["floor"])} points' + (f', {len(area["blocked"])} blocked' if 'blocked' in area else ''))
