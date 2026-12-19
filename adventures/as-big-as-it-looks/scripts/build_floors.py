#!/usr/bin/env python3
"""As Big as It Looks: the floor mask of every walking room (CLAUDE.md rule 16).

The masks are drawn here as polygons round the open ground each painting shows (960x720 units, read off the
painting), minus EXCLUDE: things standing on the ground from their top down to their base. Each mask is the painting
with its floor pure magenta, backgrounds/floor_masks/<room>.png (advkit.floors.save_floor_mask), the same file an
owner would paint; build_adventure.py traces each walk_area from it and this script proves that floor against it.

    python3 adventures/as-big-as-it-looks/scripts/build_floors.py
    node tools/preview-hotspots.mjs adventures/as-big-as-it-looks/adventure.json <room> --check \\
        --mask adventures/as-big-as-it-looks/backgrounds/floor_masks/<room>.png --clean --ghosts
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


# The far side's paths are drawn sand on grass, and the polygons above reach onto the verges: Dot is tiny there, so
# her ghost stood on the grass beside the path (the owner's floor pass, Dec 17 2026: conservative beats generous).
# These rooms keep only the polygon's painted sand (grown a few game pixels, for her feet's width), plus the grassy
# top of the bluff, where the path runs over the crest unpainted, and the landing by the boat.
ON_SAND = {'valley': [(440, 325, 180, 185), (190, 640, 110, 75)],
           'valley_sheep': [(440, 325, 180, 185), (190, 640, 110, 75)]}


def sand(room):
    from PIL import Image
    from scipy import ndimage
    low = np.array(Image.open(os.path.join(SCN, 'backgrounds', 'source', f'{room.split("_")[0]}_low.png'))
                   .convert('RGB')).astype(int)
    r, g, b = low[..., 0], low[..., 1], low[..., 2]
    s = (r > 200) & (g > 180) & (b > 110) & (b < 190) & (r - b > 45)
    s = ndimage.binary_dilation(s, iterations=3)
    return cv2.resize(s.astype(np.uint8), (960, 720), interpolation=cv2.INTER_NEAREST).astype(bool)


def water(room):
    """The river's light-blue pixels, grown two game pixels: the landing box by the boat used to reach into it, and Dot
    stood up to her ankles in the river when she got out of the boat (the transitions audit, Dec 18 2026)."""
    from PIL import Image
    from scipy import ndimage
    low = np.array(Image.open(os.path.join(SCN, 'backgrounds', 'source', f'{room.split("_")[0]}_low.png'))
                   .convert('RGB')).astype(int)
    r, g, b = low[..., 0], low[..., 1], low[..., 2]
    w = ndimage.binary_dilation((b > 200) & (b > r + 40) & (g > 150), iterations=2)
    return cv2.resize(w.astype(np.uint8), (960, 720), interpolation=cv2.INTER_NEAREST).astype(bool)


# Mrs. Quill stands on the village path: the floor goes round her, never through her (the checker's LOOK, round 5)
QUILL_BOX = [(418, 528, 74, 44)]


def mask_for(room):
    poly, exclude = FLOORS[room]
    m = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    m = m.astype(bool)
    if room in ON_SAND:
        keep = sand(room)
        for x, y, w, h in ON_SAND[room]:
            keep[y:y + h, x:x + w] = True
        m &= keep & ~water(room)            # the landing stops at the river's edge: she never stands in the water
        from scipy import ndimage           # the sand's ragged pixel edge smoothed, so the traced floor follows it
        m = ndimage.binary_opening(ndimage.binary_closing(m, iterations=6), iterations=5)
    for x, y, w, h in exclude + (QUILL_BOX if room == 'village' else []):
        m[y:y + h, x:x + w] = False
    return m


if __name__ == '__main__':
    os.makedirs(os.path.join(SCN, 'backgrounds', 'floor_masks'), exist_ok=True)
    for room in FLOORS:
        out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{room}.png')
        floors.save_floor_mask(mask_for(room), os.path.join(SCN, 'backgrounds', f'{room.split("_")[0]}.webp'), out)
        area = floors.walk_area_from_mask(out, inset=inset(room))
        bad = floors.check_floor(area['floor'], out, inset=tuple(max(1, min(8, i - 2)) for i in inset(room)))
        if bad:
            sys.exit(f'{room}: the floor leaves the mask: {bad[:5]}')
        print(f'{room}: {len(area["floor"])} points' + (f', {len(area["blocked"])} blocked' if 'blocked' in area else ''))
