#!/usr/bin/env python3
"""The Purge Core's floors (CLAUDE.md rule 16): a floor mask per walking room, flood-filled from seeds inside the
outline where the floor meets the walls, written to backgrounds/floor_masks/<view>.png and traced into
scripts/maze/floors_purge_core.json, which _kit.MAZE_FLOOR() reads.

    cd adventures/the-harvest && python3 scripts/maze/floors_purge_core.py

The Exit Passage keeps the first floor's floor (scripts/floors.json, build_floor_masks.py: FLOOR('act1_vent_exit')).
The Siphon Root is traced from its new painting once package A lands it, from the stand-in (maze_seam) until then:
re-run this script when the painting changes.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE))
import build_floor_masks as B   # noqa: E402  (room_mask, trace: the first floor's method, same outline-and-seed recipe)

OUT = os.path.join(HERE, 'floors_purge_core.json')
ROOT_ART = 'backgrounds/maze/maze_siphon_root.webp'
ROOT_PAINTING = ROOT_ART if os.path.exists(os.path.join(SCN, ROOT_ART)) else 'backgrounds/maze/source/maze_seam.webp'

# outlines in 960x720 units, read off each painting where the floor meets the duct walls and the pipe elbows
ROOMS = {
    'act1_core_duct': dict(painting='backgrounds/maze/maze_z3_cross.webp',
        bounds=[[(250, 500), (710, 500), (740, 560), (680, 600), (650, 720), (310, 720), (290, 600), (220, 560)]],
        seeds=[(480, 540), (480, 640), (380, 600), (580, 600), (480, 700)], tolerance=120),
    'act1_core_cache': dict(painting='backgrounds/maze/maze_cache.webp',
        bounds=[[(250, 500), (710, 500), (740, 560), (680, 600), (650, 720), (310, 720), (290, 600), (220, 560)]],
        seeds=[(480, 540), (480, 640), (380, 600), (580, 600), (480, 700)], tolerance=120),
    'act1_core_heart': dict(painting='backgrounds/maze/maze_purge_heart.webp',
        bounds=[[(365, 555), (595, 555), (572, 720), (392, 720)]],
        seeds=[(480, 600), (480, 690)], tolerance=140),
    'act1_core_root': dict(painting=ROOT_PAINTING,
        bounds=[[(250, 520), (710, 520), (740, 560), (680, 600), (650, 720), (310, 720), (290, 600), (220, 560)]],
        exclude=[[425, 470, 150, 125]],      # the Root's trunk and the brood on it, top to base
        seeds=[(380, 600), (580, 600), (480, 700), (320, 660), (640, 660)], tolerance=120),
}


def main():
    out = {}
    for view, cfg in ROOMS.items():
        m = B.room_mask(view, cfg)
        out[view] = B.trace(m, cfg)
        print(f'{view}: {len(out[view]["floor"])} points, {len(out[view].get("blocked", []))} blocked  ({cfg["painting"]})')
    with open(OUT, 'w') as f:
        f.write(B.dump(out))
    print('wrote', os.path.relpath(OUT, SCN))


if __name__ == '__main__':
    main()
