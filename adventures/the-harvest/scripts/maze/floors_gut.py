#!/usr/bin/env python3
"""The Gut's walking floors (REVAMP.md section 3, scripts/maze/gut.py), made from each room's painting.

The same method as scripts/build_floor_masks.py (CLAUDE.md rule 16): `bounds` outline where the floor can be at all
(read off the painting where the floor meets wall, pipe, pit or the sinew bridge's edge), a flood fill from `seeds`
decides inside them, `exclude` cuts what stands on the floor from its top down to its base. Each mask is written as
backgrounds/floor_masks/<view>.png (the painting with its floor magenta), and the walk_area is traced 14-18 units inside
it into scripts/maze/floors_gut.json, which _kit.MAZE_FLOOR(view) reads.

    cd adventures/the-harvest && python3 scripts/maze/floors_gut.py           # masks + floors_gut.json
    python3 scripts/maze/floors_gut.py --check                               # exit 1 if a mask or the json is stale

Proof per room (on a build of the adventure with the Gut in it):
    node tools/preview-hotspots.mjs adventures/the-harvest/adventure.json <view> \\
         --check --mask adventures/the-harvest/backgrounds/floor_masks/<view>.png --clean --ghosts
"""
import json
import os
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build_floor_masks as B   # noqa: E402  (room_mask, trace: the first floor's floor method)
from advkit import floors       # noqa: E402

OUT = os.path.join(HERE, 'floors_gut.json')

# The four rooms painted on the same frame (Vera's alcove, the camp, the Archivist's hollow, the Heart Valve): a round
# green floor between two pipe elbows at the front corners. The outline stops at the far wall's foot and inside the pipes.
FRAME = [(195, 500), (765, 500), (800, 540), (672, 578), (648, 640), (668, 720), (296, 720), (306, 640), (290, 590), (165, 545)]

ROOMS = {
    # the ribbed ledge the membrane spits him onto; the green pool beyond its lip is a drop, never floor (the back
    # edge kept a step short of the lip, Dec 17 2026)
    'act1_gut_ledge': dict(painting='backgrounds/maze/maze_warren_1.webp',
        bounds=[[(70, 588), (200, 598), (420, 622), (600, 628), (760, 620), (930, 604), (940, 720), (100, 720), (66, 650)]],
        seeds=[(160, 660), (120, 620), (250, 630), (300, 670), (400, 625), (480, 640), (480, 690), (600, 640), (700, 640), (800, 625), (880, 650)], tolerance=150),
    'act1_gut_vera': dict(painting='backgrounds/maze/maze_vera.webp', bounds=[FRAME],
        seeds=[(480, 560), (480, 680), (330, 540), (640, 540)], tolerance=110),
    # the sinew bridge: its top, end to end; the pillars stand in front of it (view.foreground in gut.py)
    'act1_gut_bridge': dict(painting='backgrounds/maze/maze_warren_2.webp',
        bounds=[[(20, 394), (160, 410), (300, 432), (480, 448), (700, 436), (840, 412), (940, 394), (940, 440), (720, 470),
                 (480, 486), (300, 474), (20, 440)]],
        seeds=[(80, 418), (230, 438), (480, 466), (620, 460), (860, 420)], tolerance=120, inset=(14, 11), min_area=800),
    'act1_gut_camp': dict(painting='backgrounds/maze/maze_camp.webp', bounds=[FRAME],
        exclude=[[245, 462, 200, 128], [684, 470, 72, 96]],      # her bedroll and the lantern, top to base
        seeds=[(480, 560), (480, 680), (560, 520), (620, 620)], tolerance=110),
    'act1_gut_hollow': dict(painting='backgrounds/maze/maze_archivist_1.webp', bounds=[FRAME],
        seeds=[(480, 560), (480, 680), (330, 540), (640, 540)], tolerance=110),
    # the egg tunnel's floor, between the roots that run in from the corners
    'act1_gut_eggs': dict(painting='backgrounds/maze/maze_nursery.webp',
        bounds=[[(370, 545), (590, 545), (625, 600), (660, 720), (300, 720), (335, 600)]],
        seeds=[(480, 580), (480, 680), (400, 650), (560, 650)], tolerance=120),
    # the brood chamber: the floor before the basket; the drop-hole is cut out, and the left edge stays off the
    # egg-hung wall and the back edge in front of the two guards' feet, never behind them (Dec 17 2026)
    'act1_gut_brood': dict(painting='backgrounds/maze/maze_court_2.webp',
        bounds=[[(110, 500), (300, 498), (560, 498), (566, 600), (660, 650), (790, 662), (820, 720), (150, 720), (95, 600)]],
        exclude=[[[566, 478], [905, 478], [905, 652], [566, 652]]],
        seeds=[(200, 560), (400, 520), (300, 660), (520, 680), (700, 690)], tolerance=120),
    # the Queen's court: the sinew ledge in front of her
    'act1_gut_queen': dict(painting='backgrounds/maze/maze_court_3.webp',
        bounds=[[(150, 596), (820, 596), (835, 654), (140, 656)]],
        seeds=[(300, 625), (480, 625), (700, 625)], tolerance=130, inset=(14, 11), min_area=800),
    'act1_gut_valve': dict(painting='backgrounds/maze/maze_valve_closed.webp', bounds=[FRAME],
        seeds=[(480, 560), (480, 680), (330, 540), (640, 540)], tolerance=110),
}
INSET = (18, 14)


def build(mask_dir=B.MASKS):
    os.makedirs(mask_dir, exist_ok=True)
    out = {}
    for view, cfg in ROOMS.items():
        m = B.room_mask(view, cfg, mask_dir)
        out[view] = floors.walk_area_from_mask(m, inset=tuple(cfg.get('inset', INSET)), min_area=cfg.get('min_area', 2000))
    return out


def main(argv):
    bad = []
    if '--check' in argv:
        with tempfile.TemporaryDirectory() as tmp:
            result = build(tmp)
            if not os.path.exists(OUT) or open(OUT).read() != B.dump(result):
                bad.append('scripts/maze/floors_gut.json is stale: run scripts/maze/floors_gut.py')
            for view in ROOMS:
                kept = os.path.join(B.MASKS, f'{view}.png')
                if not os.path.exists(kept) or not np.array_equal(floors.floor_mask(kept),
                                                                  floors.floor_mask(os.path.join(tmp, f'{view}.png'))):
                    bad.append(f'backgrounds/floor_masks/{view}.png is stale: run scripts/maze/floors_gut.py')
    else:
        result = build()
        with open(OUT, 'w') as f:
            f.write(B.dump(result))
        print(f'wrote scripts/maze/floors_gut.json and {len(ROOMS)} masks in backgrounds/floor_masks/')
    for view, wa in result.items():
        off = floors.check_floor(wa['floor'], os.path.join(B.MASKS if '--check' not in argv else B.MASKS, f'{view}.png'), inset=8)
        if off:
            bad.append(f'{view}: {len(off)} floor spot(s) off the painted floor, e.g. {off[:4]}')
    for b in bad:
        print('FLOOR', b)
    print(f'{len(bad)} problem(s)' if bad else 'every Gut floor ok')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
