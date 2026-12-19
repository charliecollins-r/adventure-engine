#!/usr/bin/env python3
"""The Outer Ducts' new walking floors (CLAUDE.md rule 16): the Scald Duct and the Lever Room, two rooms painted on one
template (maze_z1_t, maze_z1_deadend). Their floor masks are flood-filled from the painting inside `bounds` (where the
round floor meets the ribs and the two floor pipes) by the first floor's own builder (scripts/build_floor_masks.py's
room_mask and trace, read-only), written to backgrounds/floor_masks/<view>.png and traced into
scripts/maze/floors_outer.json, which MAZE_FLOOR(view) reads.

The Junction, the Collapsed Duct and the Gas Chamber (on maze_gas_chamber.webp) already have floors in
scripts/floors.json (build_floor_masks.py); outer_ducts.py reads those with FLOOR(view).

    python3 scripts/maze/floors_outer.py            # masks + floors_outer.json
    python3 scripts/maze/floors_outer.py --check    # exit 1 if floors_outer.json is stale

Prove each floor (dev server not needed):
    node tools/preview-hotspots.mjs adventures/the-harvest/adventure.<zone>.json act1_vent_scald --check \\
         --mask adventures/the-harvest/backgrounds/floor_masks/act1_vent_scald.png --clean --ghosts
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import build_floor_masks as B  # noqa: E402

OUT = os.path.join(HERE, 'floors_outer.json')

# the template's round floor: its back edge at y ~505, the ribs at the sides, the two floor pipes in the near corners
_TEMPLATE = dict(
    bounds=[[(205, 562), (300, 507), (660, 507), (765, 562), (700, 584), (655, 612), (645, 720), (318, 720),
             (306, 612), (262, 584)]],
    seeds=[(480, 540), (480, 650), (330, 560), (630, 560), (480, 700)], tolerance=90)

ROOMS = {
    'act1_vent_scald': dict(painting='backgrounds/maze/maze_z1_t.webp', **_TEMPLATE),
    'act1_vent_lever': dict(painting='backgrounds/maze/maze_z1_deadend.webp', **_TEMPLATE),
}


def build(mask_dir=B.MASKS):
    os.makedirs(mask_dir, exist_ok=True)
    return {view: B.trace(B.room_mask(view, cfg, mask_dir), cfg) for view, cfg in ROOMS.items()}


def main(argv):
    if '--check' in argv:
        with tempfile.TemporaryDirectory() as tmp:
            stale = not os.path.exists(OUT) or open(OUT).read() != B.dump(build(tmp))
        print('scripts/maze/floors_outer.json is stale: run scripts/maze/floors_outer.py' if stale else 'floors_outer ok')
        return 1 if stale else 0
    with open(OUT, 'w') as f:
        f.write(B.dump(build()))
    print(f'wrote scripts/maze/floors_outer.json and {len(ROOMS)} masks')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
