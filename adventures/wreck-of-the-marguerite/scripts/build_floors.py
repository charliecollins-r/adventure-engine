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
build_adventure.py (advkit.floors.walk_area_from_mask) and proved here (advkit.floors.check_floor) and by
    node tools/preview-hotspots.mjs adventures/wreck-of-the-marguerite/adventure.json <room> --check \
        --mask adventures/wreck-of-the-marguerite/backgrounds/floor_masks/<room>.png --clean --ghosts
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
    # Conservative (owner, Dec 17 2026): the top edge sits below the base of everything painted at the back (chairs,
    # desks, the funnel's mouth, the deckhouse wall), so no frame of her stands behind a thing and is drawn over it.
    # First-room panel round 4 (Dec 27 2026: a Move on her own helmet walked her to the back strip's left lobe, behind
    # Teo with the pump's wheel across her, and a click at the strip's tip stood her inside Odile): the back strip is
    # trimmed on both sides, its left edge right of Teo (his figure ends at x 370, hers is ~30 units either side of her
    # feet) and its right edge left of Odile's knees (her figure from x 566) until well in front of her (y 600)
    # First-room panel round 5: in front of Odile and the phonograph's crate the edge drops to y 642 (her walk from the
    # ladder to the phonograph ran along the old edge with her helmet over Odile's shoulder and the crate), right of it
    # only as far as x 830 (the ladder's gap, LADDER_SILL in build_adventure.py, is drawn over her from x 840), and
    # the front strip runs to the frame's foot (a click there under Look answered from where she stood)
    # First-room panel round 6 (the player: the open deck between the strip and the bench was not floor, so a click on it
    # walked her to the frame's foot): the middle deck is open in front of Odile from y 600 (she stands more than 100
    # units nearer than Odile's feet, at 500, so she passes in front of her, never beside her), the strip's right edge
    # still left of Odile's knees above that
    # First-room panel round 8 (the player: the clear planks in front of the bench and below Odile's knees answered
    # "Sun on the planks" instead of walking): the right lobe's top comes up to the bench's front legs (their feet at
    # y 567), and in front of Odile to y 588 (her feet at 500: still more than 85 units in front of her)
    'launch': ([(392, 485), (548, 452), (540, 575), (558, 588), (640, 588), (655, 572), (805, 572), (830, 640),
                (826, 730), (392, 730)],
               [[250, 560, 140, 140]]),                     # the coiled air hose
    'descent': ([(476, 600), (700, 592), (720, 552), (850, 545), (865, 640), (780, 690), (476, 690)],
                []),                                        # right of the scraps of plating, from the line's foot
    # the four reef screens were drawn afresh on Dec 22 2026, each with its own corners: the floors stop short of
    # what now stands at each edge (cut top to foot, rule 16)
    'bow': ([(430, 612), (560, 565), (720, 580), (736, 600), (700, 604), (690, 700), (400, 700), (345, 680)],
            [[738, 520, 66, 60], [690, 600, 270, 120]]),    # the basket line's sinker; the staghorn and the barrel
    'promenade': ([(270, 602), (785, 602), (785, 690), (270, 690)], []),   # below the wall, between the rope coil and the clam
    'funnel': ([(215, 575), (560, 575), (620, 612), (755, 605), (755, 690), (310, 690), (215, 640)],
               [[200, 650, 110, 70]]),                      # below the funnel's side and its mouth; the coal
    'stern': ([(265, 520), (380, 520), (400, 550), (720, 550), (800, 560), (805, 610), (780, 690), (270, 690)],
              [[322, 450, 86, 85],                          # the Corbetts' sinker
               [720, 440, 140, 170]]),                      # the rudder's heel
    # the ten interiors with a copied corner (the bow's coral and kelp) were drawn afresh on Dec 22 2026, each corner
    # holding the room's own things: the floors stop short of what now lies or stands in each corner, cut top to foot
    'staircase': ([(180, 612), (785, 612), (805, 706), (165, 706)],
                  [[120, 590, 115, 130], [680, 555, 280, 165]]),   # the tipped jardiniere; the chandelier's arms, the frame
    'ballroom': ([(250, 570), (920, 570), (940, 706), (240, 706)], [[725, 560, 235, 145]]),   # in front of the mirrors; the toppled palm stand
    'cabin14': ([(150, 535), (700, 535), (705, 600), (740, 706), (170, 706), (140, 600)],   # clear of the washstand
                [[120, 580, 115, 140]]),                   # the hatbox and the buttoned boots
    'dining': ([(250, 615), (720, 615), (740, 640), (720, 706), (250, 706)],    # in front of the cloche and candlestick
               [[0, 480, 250, 240], [715, 545, 245, 175]]),   # the plate rack and tablecloth; the wine bottles
    'galley': ([(330, 572), (610, 572), (610, 600), (670, 640), (670, 706), (330, 706)],   # below the crock and range
               [[540, 560, 100, 95]]),                      # the provisions hatch, open in the boards
    'music': ([(445, 530), (515, 530), (515, 556), (645, 556), (645, 706), (265, 706), (265, 655), (445, 618)],   # by the palm, below the table's feet
              []),                                        # (the stool on its side and the cello right of x 645)
    'purser': ([(440, 590), (860, 590), (880, 706), (160, 706), (160, 672), (440, 672)],   # in front of desk, safe
               [[100, 640, 115, 80], [185, 600, 75, 80], [770, 580, 190, 140]]),   # the tickets, the inkstand; the lamp
    'wireless': ([(370, 600), (880, 600), (915, 706), (370, 706)], [[715, 555, 140, 115]]),   # in front of the desk, off the shaft; the stool
    'bridge': ([(245, 515), (690, 515), (690, 706), (110, 706), (110, 630), (245, 630)],
               [[0, 480, 140, 240], [125, 520, 120, 110], [685, 540, 275, 180]]),   # bell, lantern; charts, sextant
    'hold': ([(220, 580), (785, 565), (800, 600), (800, 706), (200, 706), (200, 600)],
             [[0, 510, 280, 210],                           # the mail sacks
              [278, 635, 50, 85],                           # a stone on the plates
              [585, 622, 375, 98], [800, 470, 160, 250]]),  # the cargo net and the crates
    'engine': ([(175, 625), (770, 625), (790, 640), (770, 706), (205, 706), (175, 640)],   # in front of desk, cage
               [[150, 560, 75, 160], [765, 600, 195, 120]]),   # the oil can; the spare pipes
    # the plating in front of the boilers' feet (Dec 19 2026: no longer up their faces), the ladder's foot on it
    'boiler': ([(205, 578), (900, 578), (920, 706), (232, 706), (205, 640)],
               [[195, 645, 40, 75], [580, 642, 108, 78],    # stones on the plates, top to foot
                [770, 590, 190, 130]]),                     # the fallen gauge and its pipe
    # the plating below the spilled coal, the shovel rack and the furnace fronts, between the wheelbarrow and the
    # fire rake (Dec 22 2026: a whole new picture); the coal lumps and the stone on the plates cut out top to foot
    'stokehold': ([(345, 570), (860, 570), (860, 605), (625, 640), (625, 706), (345, 706)], []),
}
# up out of the water: the catwalk ledge in the boiler room's trapped air (the painting's flat strip of plate between
# the ladder's head and the handrail's far end), traced with a small inset of its own (LEDGES), being a narrow strip
LEDGES = {'boiler_ledge': ('boiler', [(372, 310), (906, 310), (906, 340), (372, 340)], (22, 10))}
# The furniture no figure of hers is ever drawn over, afloat or on foot (round 13, the builder: she swam out of the
# purser's office across his desk): cut out of the floors below, and written into metadata.lint.solid by
# build_adventure.py, so the validator's `path through solid` lint (tools/lint/path-solid.mjs) checks every scripted
# path and every floor variant against it
SOLID = {
    'purser': [[115, 330, 330, 305]],            # the purser's desk, its ledger and pigeonholes' foot
    'music': [[645, 500, 315, 220]],             # the gramophone's table, the stool and the cello
    'bridge': [[685, 380, 275, 340]],            # the chart table, the charts and the sextant
}
# where her feet may be while she floats: the floor and the water over it
FLOATS = {
    'promenade': ([(275, 250), (785, 250), (785, 690), (275, 690)], []),   # between the lifebuoy's coil and the clam
    'staircase': ([(150, 250), (800, 250), (805, 706), (165, 706)], [[110, 590, 105, 130], [690, 555, 270, 165]]),
    'ballroom': ([(250, 330), (920, 330), (940, 706), (240, 706)], []),
    'cabin14': ([(150, 330), (720, 330), (760, 560), (740, 706), (170, 706), (140, 600)], [[120, 580, 115, 140]]),
    # polish round 5: the bottles' cut starts 30 lower, so afloat she can hang off the right table's end (the
    # teacup's reach from its right, build_adventure.py TEACUP_RIM): her body is 120 units and more above her feet
    'dining': ([(180, 300), (770, 300), (800, 560), (760, 706), (200, 706), (180, 600)],
               [[0, 480, 250, 240], [715, 575, 245, 145]]),
    'galley': ([(160, 300), (900, 300), (920, 560), (880, 706), (170, 706), (150, 560)],
               [[540, 500, 220, 145], [150, 520, 230, 200], [780, 520, 180, 200], [700, 640, 260, 80]]),   # the hatch and its lid; pot, plates, mugs; the crate; the rolling pin
    # polish round 7: the water in front of the keyboard's treble end opened (was (400, 562)), so afloat she can float
    # up level with the keys to the cuttlefish on them (build_adventure.py CUTTLE_GLOVE), in front of the piano's case
    # polish round 8: and the water in front of the keyboard's bass end, so she reaches the cuttlefish from his left,
    # her body along the keys' front edge (was over the open case from his right)
    'music': ([(470, 330), (900, 330), (920, 706), (262, 706), (250, 600), (176, 600), (176, 528), (340, 528)],
              [[645, 500, 315, 220]]),
    # round 13 (the builder): the desk cut out top to foot, so afloat she swims round it (below its front), never
    # across its top and the ledger
    'purser': ([(150, 330), (860, 330), (880, 706), (160, 706)],
               [[100, 660, 115, 60], [770, 580, 190, 140], *SOLID['purser']]),   # the tickets, the lamp; the desk
    'wireless': ([(45, 330), (880, 330), (915, 706), (45, 706)], []),      # afloat, up to the Morse card too
    'bridge': ([(120, 330), (800, 330), (880, 700), (80, 700)], [[0, 480, 140, 240], [125, 520, 120, 110], [685, 380, 275, 340]]),
    'hold': ([(225, 330), (800, 330), (860, 600), (800, 706), (200, 706), (150, 600)],
             [[0, 510, 280, 210], [585, 595, 375, 125], [790, 470, 170, 250]]),   # the sacks, the net, the crates
    'engine': ([(170, 330), (780, 330), (810, 560), (780, 706), (200, 706), (170, 600)], [[150, 560, 75, 160], [765, 560, 195, 160]]),
}   # (the boiler room has no float: she climbs its ladder up out of the water)
# Afloat she comes to rest mid-room, never at knee height through the tables, the piano and the wheel stand (round
# 10, the director): an arrival afloat comes in at this height (her feet's y; build_adventure.py FLOAT_CAP), and as
# the boots come off she rises to it (<room>_float_rest.png, the water column above it, in force while she rises).
# She can still swim down to anything on the floor she reaches for. The deep rooms, the stair hall and her side
# outside are left as they were: their reaches are low (the spanner, the hold's car) or their floor is clear.
FLOAT_CAP = {'dining': 400, 'music': 430, 'bridge': 420, 'galley': 420, 'purser': 430, 'cabin14': 430,
             'ballroom': 470, 'wireless': 430}
# Polish round 5 (afloat she arrived under the wireless desk over its leg, belly-down on the bridge's boards under the
# chart table, on the stair hall's bottom steps between the newels, and at floor height in the music salon): where she
# comes to rest afloat in mid-water as she comes into these rooms (her feet's point, 960x720; the prone body is drawn
# from about 250 to 120 units above it and from 160 behind it to 50 in front), clear of every piece of furniture.
# build_adventure.py's arrivals and the tour's afloat stops (make.py) both read it.
FLOAT_AT = {
    # polish round 6 (at 490 her body lay across the top of both sets): high in the water above them, her lowest
    # pixel about 15 units over the receiver cabinet's top (y 277)
    'wireless': (440, 385, 'right'),     # up out of the shaft's hole by the left wall, over to above the sets
    'bridge': (190, 475, 'right'),       # in from the wireless room: the open water left of the wheel, at the sills
    'staircase': (500, 500, 'right'),    # down the ceiling shaft: in front of the stair's head, above the newels
    # polish round 6 (at 600 her helmet was just under the table's top, her body between its legs): low over the open
    # boards in front of the table's feet (y 510), between the fallen horn and the stool, inside the float floor (x < 619)
    'music': (610, 686, 'right'),
    'galley': (368, 414, 'right'),       # by the arch, at the pans' height
    'dining': (288, 394, 'right'),
    # polish round 13 (at (272, 424) she floated in front of the photograph: her helmet over the frame's left half, her
    # glove on his chest while a Look read his face): lower and a little left, her helmet under the frame's foot
    'cabin14': (236, 540, 'right'),
    'purser': (483, 424, 'right'),
    'ballroom': (300, 464, 'right'),
}


def mask_of(poly, exclude):
    m = np.zeros((720, 960), np.uint8)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    for x, y, w, h in exclude:
        m[y:y + h, x:x + w] = 0
    return m.astype(bool)


def build(name, room, spec, also=None, inset=None):
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{name}.png')
    m = mask_of(*spec)
    if also:    # the water column holds the floor too: afloat she can sink to anywhere she could stand
        m |= mask_of(*also)
    floors.save_floor_mask(m, os.path.join(SCN, 'backgrounds', f'{room}.webp'), out)
    area = floors.walk_area_from_mask(out, inset=inset or INSET)
    bad = floors.check_floor(area['floor'], out, inset=min(10, (inset or INSET)[1]))
    if bad:
        sys.exit(f'{name}: the floor leaves the mask: {bad[:5]}')
    print(f'{name}: {len(area["floor"])} points' + (f', {len(area["blocked"])} blocked' if 'blocked' in area else ''))


if __name__ == '__main__':
    os.makedirs(os.path.join(SCN, 'backgrounds', 'floor_masks'), exist_ok=True)
    for room, spec in FLOORS.items():
        build(room, room, spec)
    for room, (poly, excl) in FLOATS.items():
        build(f'{room}_float', room, (poly, excl), also=FLOORS[room])
        if room in FLOAT_CAP:
            cap = FLOAT_CAP[room] + INSET[1]
            build(f'{room}_float_rest', room, ([(x, min(y, cap)) for x, y in poly], excl))
    for name, (room, poly, inset) in LEDGES.items():
        build(name, room, (poly, []), inset=inset)
