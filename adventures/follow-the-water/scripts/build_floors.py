#!/usr/bin/env python3
"""Follow the Water: the floor mask of every walking room (CLAUDE.md rule 16).

A jungle floor is leaf litter, ferns and roots in a dozen colours, so a colour flood fill leaks up every trunk. The
masks are drawn here instead, by the agent, as polygons round the open ground each painting shows (read off a
960x720 grid over the painting), minus EXCLUDE: things standing on the ground, from their top down to their base
(she is always drawn over the painting, so she must never stand where the fire ring, the tin or the stump should
hide her). Each mask is the painting with its floor pure magenta, backgrounds/floor_masks/<room>.png
(advkit.floors.save_floor_mask): the same file an owner would paint. build_adventure.py traces each walk_area from
it (advkit.floors.walk_area_from_mask) and this script proves that floor against it.

    python3 adventures/follow-the-water/scripts/build_floors.py
    node tools/preview-hotspots.mjs adventures/follow-the-water/adventure.json <room> --check \
        --mask adventures/follow-the-water/backgrounds/floor_masks/<room>.png --clean --ghosts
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

INSET = (22, 14)
# the open ground of each painting (960x720 units), and what stands on it
FLOORS = {
    # Dec 17 2026 (owner: "be more conservative"): pulled back from the wing tip and off the big tree's roots
    'crash': ([(120, 595), (170, 545), (300, 522), (420, 515), (470, 468), (515, 462), (575, 482), (600, 505),
               (700, 525), (770, 545), (790, 575), (720, 615), (650, 628), (668, 700), (532, 700), (548, 632),
               (430, 632), (300, 628), (150, 622)],   # (650..548): down the trodden lane to the swath (Dec 19 2026)
              [[598, 440, 95, 55],               # the fire ring of stones, top to base
               [250, 585, 180, 100]]),           # the open survival tin
    'creek': ([(150, 580), (260, 535), (420, 527), (600, 527), (700, 545), (790, 580), (760, 632), (600, 642),
               (320, 642), (160, 632)], []),
    'falls': ([(470, 475), (560, 455), (650, 445), (750, 445), (800, 505), (860, 545), (840, 585), (720, 575),
               (620, 560), (520, 548), (460, 520)], []),
    'fig': ([(100, 575), (250, 545), (400, 495), (640, 495), (720, 520), (800, 545), (790, 600), (740, 632),
             (500, 640), (250, 640), (120, 620)], []),
    'trail': ([(215, 495), (270, 467), (350, 451), (430, 443), (480, 448), (470, 480), (445, 533), (420, 587),
               (330, 607), (230, 593), (205, 547)],
              [[295, 470, 95, 70]]),             # Tito's smudge fire
    'ridge': ([(100, 467), (240, 447), (420, 460), (620, 507), (680, 528), (720, 560), (800, 600), (900, 640),
               (920, 687), (700, 693), (450, 687), (240, 667), (130, 600)],
              [[420, 250, 210, 285]]),           # the ocote stump, down to its roots, and a body's width either side
    'cave': ([(280, 513), (360, 493), (480, 487), (600, 500), (640, 527), (620, 573), (560, 607), (470, 627),
              (350, 620), (290, 587), (260, 547)], []),
    'river': ([(150, 487), (300, 467), (420, 460), (640, 467), (740, 493), (790, 533), (780, 600), (600, 640),
               (300, 640), (190, 600), (150, 533)],
              [[425, 400, 215, 190]]),           # the driftwood heap
    # the five side views (Dec 18 2026): the open sand, plaza, bank and lane each painting shows, kept off the water
    'pool': ([(330, 598), (420, 566), (560, 556), (660, 550), (695, 556), (700, 584), (680, 604),
              (600, 612), (470, 620), (430, 680), (330, 680), (318, 630)], []),
    'swath': ([(220, 580), (340, 545), (430, 528), (540, 528), (700, 536), (800, 550), (790, 600), (700, 640),
               (520, 680), (330, 680), (220, 622)], []),       # not up the lane: she'd stand as big as life far off
    'chicle': ([(140, 575), (300, 552), (400, 560), (560, 548), (600, 562), (740, 566), (860, 566), (885, 600),
                (780, 632), (600, 640), (400, 645), (220, 640), (140, 610)],
               [[600, 420, 130, 152],            # the cauldron on its stones
                [800, 560, 160, 160]]),          # the big foreground leaf at the right (round 7: she arrived on it)
    'ruin': ([(120, 580), (200, 530), (320, 510), (420, 494), (530, 500), (640, 520), (760, 526), (860, 520),
              (900, 545), (820, 582), (700, 602), (560, 612), (420, 640), (300, 650), (180, 622)],
             [[630, 488, 85, 62],                # a fallen block on the plaza
              [120, 460, 200, 62]]),             # the stela's foot and the carved blocks beside it
    # the clay path and, above it, the grass bank up to the water's edge (owner, Dec 19 2026: the bank is the
    # crocodile's, a floor zone in build_adventure.py; she can walk onto it, and it kills)
    # (round 8: the east end stops short of the reeds the corner repaint put at the right)
    'aguada': ([(130, 596), (170, 566), (260, 550), (400, 548), (560, 552), (700, 546), (735, 556), (745, 590),
                (720, 626), (600, 636), (400, 640), (250, 640), (170, 622)], []),
    # the terrace at the top of the old steps across the reservoir (the optional crossing, Dec 19 2026): the paving in
    # front of the altar, short of the ferns and tumbled blocks in the near corners
    'aguada_hill': ([(240, 552), (480, 542), (720, 542), (760, 560), (740, 620), (580, 650), (400, 655), (280, 642),
                     (230, 600)], []),
}
# the crash room before the lane is cut open (owner, Dec 19 2026: the brush across the head of the lane, cut with the
# machete): the same floor stopping at the foot of the clearing; its walk_area_variant holds until `lane_cut`
FLOORS['crash_uncut'] = ([p for p in FLOORS['crash'][0] if p not in ((650, 628), (668, 700), (532, 700), (548, 632))],
                         FLOORS['crash'][1] + [(516, 552, 170, 168)])   # round 10: the fallen tops sit higher
PAINTING = {'crash_uncut': 'crash'}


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
        floors.save_floor_mask(mask_for(room), os.path.join(SCN, 'backgrounds', f'{PAINTING.get(room, room)}.webp'), out)
        area = floors.walk_area_from_mask(out, inset=INSET)
        bad = floors.check_floor(area['floor'], out, inset=10)
        if bad:
            sys.exit(f'{room}: the floor leaves the mask: {bad[:5]}')
        print(f'{room}: {len(area["floor"])} points' + (f', {len(area["blocked"])} blocked' if 'blocked' in area else ''))
