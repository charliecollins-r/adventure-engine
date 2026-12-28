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


def F(x0, x1, top):
    """Something painted in the foreground (a heliconia, a fern, a big leaf, a tuft) standing from the bottom of the
    frame up to `top`, between x0 and x1: she is always drawn over the painting, so her boots must stay above its top
    wherever her body is level with it (owner, Dec 20 2026: "nothing painted in the foreground is walkable"). The cut
    runs from its top to the frame's foot; the trace's inset (INSET) keeps her body clear of its sides."""
    return [x0, top, x1 - x0, 720 - top]


# the crash room's frame plants (read off the painting at 960x720; the other rooms were redrawn with their own edges on
# Dec 22 2026): the two red heliconias and the fern at the
# lower left, the orange heliconia and the big leaf at the lower right
HELICONIA_L, FERN_L = F(110, 185, 545), F(185, 262, 578)
ORANGE_R, LEAF_R = F(708, 790, 553), F(785, 960, 538)
# the open ground of each painting (960x720 units), and what stands on it
FLOORS = {
    # Dec 17 2026 (owner: "be more conservative"): pulled back from the wing tip and off the big tree's roots
    'crash': ([(120, 595), (170, 545), (300, 522), (420, 515), (470, 468), (515, 462), (575, 482), (600, 505),
               (700, 525), (740, 545), (712, 572), (690, 600), (668, 625), (668, 700), (532, 700), (548, 645),
               (430, 645), (300, 628), (150, 622)],   # round 18: down to the ferns' tops right of the tin (F below)   # (668..548): down the trodden lane to the swath (Dec 19 2026)
              [[598, 440, 95, 55],               # the fire ring of stones, top to base
               [250, 585, 172, 100],             # the open survival tin (round 20: to its painted right edge, 422, so she
                                                 # kneels close enough to put her hand on the machete inside it)
               HELICONIA_L, F(185, 262, 580), ORANGE_R, LEAF_R,
               F(440, 548, 634), F(668, 712, 606), [185, 500, 55, 85]]),   # the ferns along the foot, either side of the lane
               # (round 18: the left ferns' tops measured at 634, so she can kneel by the tin's right side)
               # first-room round 3 (a reviewer: a walk to the far left stopped her in the ferns under the wing):
               # the fronds spilling off the clump under the wing onto the ground at its foot, top to the floor's
               # edge ([185, 500, 55, 85]), so the floor's left tip ends on the bare earth right of them
    # round 11 (owner: "she's able to walk over some flowers"): off the fern at the left and the orange heliconia,
    # its mossy boulder and the ferns at the right
    # round 19 (the panel: her swipe at the bananas landed in the creek, 250 px short): a lobe east along the bank's
    # mud under the bunch, between the stream's edge and the ferns, to the tree's roots
    'creek': ([(265, 560), (300, 540), (420, 527), (600, 527), (690, 545), (718, 562), (790, 564), (806, 584),
               (796, 604), (735, 604), (680, 602), (625, 608),
               (600, 622), (560, 640), (320, 645), (270, 622)],
              [F(370, 470, 636), F(150, 310, 612), F(585, 735, 600)]),   # Dec 22 2026 redraw: the ferns either side
    # Dec 22 2026 redraw: the east end stops short of the black rock wall, and the mossy boulder replaces the heliconia
    'falls': ([(470, 475), (560, 455), (650, 445), (740, 445), (760, 495), (765, 520), (745, 548), (720, 568),
               (620, 560), (520, 548), (460, 520)],
              [F(470, 515, 518), F(665, 790, 565), F(785, 960, 535)]),   # the red flowers, the boulder, the rock wall
    # the second redraw (Dec 22 2026): the trodden path out of the left edge is open floor, up to where it turns
    # behind the trunk at the frame's edge; the ferns behind it (x 100-190, above 560) stay off it
    'fig': ([(30, 470), (110, 470), (125, 540), (190, 548), (200, 525), (400, 495), (640, 495), (720, 520),
             (800, 545), (790, 600), (740, 632), (500, 640), (250, 640), (40, 650)],
            [F(185, 300, 600), F(300, 350, 615), F(540, 712, 612),
             F(800, 960, 490), F(730, 960, 565)]),   # the front ferns, the bromeliads and the mossy log
    'trail': ([(215, 495), (262, 458), (300, 446), (350, 441), (430, 440), (465, 448), (455, 480), (445, 533), (420, 587),
               (330, 607), (230, 593), (205, 547)],
              [[290, 492, 102, 228],             # Tito's smudge fire, top to the frame's foot (round 17: she stood
                                                 # in front of it, her legs over the stones; rule 16)
               [0, 380, 332, 340],               # and nothing left of it: the old man's bench (she stood over him)
               F(175, 262, 580), F(262, 335, 594)]),  # the ferns in front (round 11: she stood in the ring)
    'ridge': ([(100, 467), (240, 447), (420, 460), (620, 507), (680, 528), (720, 560), (800, 600), (900, 640),
               (920, 687), (700, 693), (450, 687), (240, 667), (130, 600)],
              [[420, 250, 210, 285],             # the ocote stump, down to its roots, and a body's width either side
               F(100, 170, 520), F(170, 262, 585), F(255, 320, 646), F(880, 960, 640)]),   # the ferns
    'cave': ([(280, 513), (360, 493), (480, 487), (595, 500), (626, 527), (606, 568), (555, 600), (470, 618),
              (350, 612), (290, 583), (260, 547)], []),
    # round 24: the gravel past the heap's right end runs up to the cane (745, 482), where she kneels by the snake
    # round 25 (the panel: the walk round to the snake still read as walking through the heap): the open gravel under
    # the heap runs on down to 676 (above the dark band at the frame's foot), so the walk there passes well in front
    'river': ([(150, 487), (300, 467), (420, 460), (640, 467), (745, 482), (790, 520), (780, 600), (610, 676),
               (300, 676), (190, 600), (150, 533)],
              # the driftwood heap, to the foot of its lowest log and past its right-hand tips (round 24: the walk
              # round to the snake ran along the logs' feet and read as walking through the heap)
              # round 26: the right-hand logs' painted foot is 582 from x 577 (measured on a 10-unit grid), so the cut
              # steps up there and she can kneel flush to it with her hand under the tips (SNAKE_KNEEL, (600, 598))
              # round 28 (the panel: the snake's walk from the right went down to a waypoint under the heap and back, a V):
              # the cut under the heap's left and middle runs on down to 620, so the floor's own shortest path from the
              # left passes well in front of the logs' feet, and from the right it goes straight to the kneel (SNAKE_KNEEL)
              [[417, 400, 160, 220], [577, 400, 45, 182], [622, 400, 42, 150],   # the logs' feet to 620, then 582; the tips higher
               # the rock at the foot (round 24: the cut under the heap was the log's, 590 to 712 from 614, and left
               # no way round below the heap once its foot came down; the rock stands from 652, the log's tip from 632
               # sloping up to 620)
               HELICONIA_L, F(170, 282, 578), F(604, 650, 652), F(650, 690, 632), F(690, 712, 620), F(712, 790, 553), F(785, 960, 535)]),
    # the five side views (Dec 18 2026): the open sand, plaza, bank and lane each painting shows, kept off the water
    'pool': ([(350, 598), (420, 566), (560, 556), (660, 550), (695, 556), (700, 584), (680, 604),
              (600, 612), (470, 620), (430, 680), (340, 680), (338, 630)],
             [F(260, 352, 575), F(470, 700, 610), F(425, 470, 632)]),
    'swath': ([(220, 580), (340, 545), (430, 528), (540, 528), (700, 536), (785, 550), (770, 600), (700, 640),
               (520, 680), (330, 680), (220, 622)],       # not up the lane: she'd stand as big as life far off
              [F(700, 790, 550),                 # the splintered stump at the right
               F(240, 340, 615), F(420, 590, 632), F(590, 700, 610)]),   # the ferns along the foot
    'chicle': ([(140, 575), (300, 552), (400, 560), (560, 548), (600, 562), (740, 566), (860, 566), (885, 600),
                (780, 632), (600, 640), (400, 645), (220, 640), (140, 610)],
               [[590, 420, 150, 175],            # the cauldron on its stones, down past her waist (round 12: she arrived in the fire)
                [800, 560, 160, 160],            # the big foreground leaf at the right (round 7: she arrived on it)
                F(708, 800, 552),                # the spiky brown plant (round 11: she arrived in it)
                F(150, 250, 572), F(245, 330, 615), F(520, 708, 612)]),   # the ferns
    # the plaza, and (round 11) the path east going up behind the big mossy block, not over its top
    'ruin': ([(120, 580), (200, 530), (320, 510), (420, 494), (530, 500), (640, 520), (690, 505), (715, 488), (780, 474),
              (800, 462), (850, 445), (880, 448), (865, 480), (860, 512), (870, 540), (820, 582), (700, 602),
              (560, 612), (420, 640), (300, 650), (180, 622)],
             [[645, 495, 52, 47],                # a fallen block on the plaza
              [120, 460, 200, 62],               # the stela's foot and the carved blocks beside it
              [758, 520, 115, 200],              # the big mossy block at the right, top to base
              [695, 575, 95, 145],               # and the one in front of it
              [100, 515, 80, 85],                # the blocks at the left
              F(140, 245, 568), F(240, 300, 612), F(500, 700, 608)]),
    # the clay path and, above it, the grass bank up to the water's edge (owner, Dec 19 2026: the bank is the
    # crocodile's, a floor zone in build_adventure.py; she can walk onto it, and it kills)
    # (round 8: the east end stops short of the reeds the corner repaint put at the right)
    'aguada': ([(130, 596), (170, 566), (260, 550), (400, 548), (560, 552), (700, 546), (735, 556), (745, 590),
                (720, 626), (600, 636), (400, 640), (250, 640), (170, 622)],
               [F(150, 255, 575),                # the mossy log at the left
                F(230, 265, 588), F(712, 960, 555), F(580, 712, 608)]),   # the ferns and arrowhead leaves
    # the terrace at the top of the old steps across the reservoir (the optional crossing, Dec 19 2026): the paving in
    # front of the altar, short of the ferns and tumbled blocks in the near corners
    'aguada_hill': ([(240, 552), (480, 542), (720, 542), (760, 560), (740, 620), (580, 650), (400, 655), (280, 642),
                     (230, 600)],
                    [F(180, 290, 595), F(295, 380, 638), F(580, 725, 607), F(715, 760, 585)]),
}
# the crash room before the lane is cut open (owner, Dec 19 2026: the brush across the head of the lane, cut with the
# machete): the same floor stopping at the foot of the clearing; its walk_area_variant holds until `lane_cut`
FLOORS['crash_uncut'] = ([p for p in FLOORS['crash'][0] if p not in ((668, 625), (668, 700), (532, 700), (548, 645))],
                         FLOORS['crash'][1] + [(566, 575, 110, 145),   # round 20: the fallen tops (Gemini), top to foot:
                                               (676, 600, 24, 120),    # the big crowns, the stub at the right,
                                               (532, 620, 34, 100)])   # the palm's foot (its fronds behind her shins)
# the river while the fer-de-lance lies coiled behind the heap's right end (owner, Dec 27 2026: "shouldnt be able to
# walk so close to the snake"): no gravel right of the heap's middle, top to the frame's foot. With the trace's
# sideways inset the floor ends at x 543, so she stops at the heap's middle, her figure 1.5-2 of its own widths left
# of the coil's left edge (659), never beside the right-hand end it lies behind (the first cut at x 630 still stood her
# at the tips, a body width off; the coordinator, Dec 27 2026). The warning's kneel (SNAKE_KNEEL) and the recoil
# spot sit on this floor; its walk_area_variant holds until `snake_gone`
SNAKE_CLEAR = (565, 400, 395, 320)
FLOORS['river_snake'] = (FLOORS['river'][0], FLOORS['river'][1] + [SNAKE_CLEAR])
PAINTING = {'crash_uncut': 'crash', 'river_snake': 'river'}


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
        n, lab, st, _ = cv2.connectedComponentsWithStats(floors._prepared(mask_for(room), INSET, 4.0))
        parts = sorted((a for a in st[1:, cv2.CC_STAT_AREA] if a > 200), reverse=True)
        if len(parts) > 1:
            print(f'  WARNING {room}: the floor falls apart into {len(parts)} pieces {parts}; only the largest is walkable: '
                  + str([tuple(int(v) for v in r[:4]) for r in st[1:] if r[4] > 200]))
        bad = floors.check_floor(area['floor'], out, inset=10)
        if bad:
            sys.exit(f'{room}: the floor leaves the mask: {bad[:5]}')
        print(f'{room}: {len(area["floor"])} points' + (f', {len(area["blocked"])} blocked' if 'blocked' in area else ''))
