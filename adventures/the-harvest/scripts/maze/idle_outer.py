#!/usr/bin/env python3
"""The Outer Ducts' idle life: painted lights that breathe or stutter, cut from each room's own painting
(advkit.sprites.idle_loop, as scripts/build_idle_life.py does for the first floor), so every walking room of the zone
has at least two things moving (Ground Rule 13). Frame 0 of every loop is the painting exactly.

    cd adventures/the-harvest && python3 scripts/maze/idle_outer.py

Writes sprites/idle_od_<name>.png and scripts/maze/idle_outer.json (each loop's sprite block and position), read by
scripts/maze/outer_ducts.py. Re-run it when one of the zone's paintings changes.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(SCN, '..', '..', 'tools'))
import numpy as np                                     # noqa: E402
from PIL import Image                                  # noqa: E402
from advkit.sprites import idle_loop, idle_sheet       # noqa: E402

RED = (255, 60, 50)
# name: (painting under backgrounds/, kind, box in the painting's pixels (x0, y0, x1, y1), frame rate, idle_loop keywords)
LOOPS = {
    # the Junction: the tube over the scratch-sign breathes, the top-left one stutters
    'junction_tube':   ('act1_vent_junction.webp', 'pulse', (609, 147, 767, 183), 4, {'amount': 0.22, 'frames': 12, 'tint': RED}),
    'junction_corner': ('act1_vent_junction.webp', 'flicker', (79, 5, 222, 101), 8, {'pattern': 'mmmmmammmmmmmmmmmamammmmm', 'amount': 0.55}),
    # the Scald Duct and the Lever Room (one template): the centre tube breathes, the right-hand one stutters
    'scald_tube':      ('maze/maze_z1_t.webp', 'pulse', (609, 147, 767, 183), 5, {'amount': 0.25, 'frames': 12, 'tint': RED}),
    'scald_corner':    ('maze/maze_z1_t.webp', 'flicker', (1150, 10, 1290, 101), 8, {'pattern': 'mmmmmmmmammmmmmmamammmmmm', 'amount': 0.55}),
    'lever_tube':      ('maze/maze_z1_deadend.webp', 'pulse', (609, 147, 767, 183), 4, {'amount': 0.2, 'frames': 12, 'tint': RED}),
    'lever_corner':    ('maze/maze_z1_deadend.webp', 'flicker', (79, 5, 222, 101), 8, {'pattern': 'mmmmmmmmmmmammmmmmmmamammm', 'amount': 0.5}),
    # the Collapsed Duct: the engineer's slate glows on, softly; the red wall lamp on the left stutters
    'collapsed_slate': ('act1_vent_collapsed.webp', 'pulse', (874, 335, 980, 400), 3, {'amount': 0.2, 'frames': 12, 'tint': (120, 220, 255)}),
    'collapsed_lamp':  ('act1_vent_collapsed.webp', 'flicker', (105, 250, 145, 430), 8, {'pattern': 'mmmmmmammmmmmmmmmmamammmmm', 'amount': 0.5}),
    # the Gas Chamber: the upper-left tube stutters in the fumes, the right one breathes
    'gas_left':        ('maze/maze_gas_chamber.webp', 'flicker', (265, 53, 401, 160), 8, {'pattern': 'mmmmmammmmmmmmmamammmmmmm', 'amount': 0.5}),
    'gas_right':       ('maze/maze_gas_chamber.webp', 'pulse', (1032, 59, 1154, 165), 4, {'amount': 0.22, 'frames': 12, 'tint': (255, 110, 50)}),
}


def main():
    out, paintings = {}, {}
    for name, (room, kind, box, fps, kw) in LOOPS.items():
        if room not in paintings:
            paintings[room] = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', room)).convert('RGBA'))
        a = paintings[room]
        frames = idle_loop(kind, a, box, **kw)
        rel = f'sprites/idle_od_{name}.png'
        spr, (x, y) = idle_sheet(frames, os.path.join(SCN, rel), box, (a.shape[1], a.shape[0]), frame_rate=fps,
                                 file=rel, pass_through=True, filter='none')
        out[name] = {'room': room, 'sprite': spr, 'x': x, 'y': y}
        print(f'{rel}: {len(frames)} frames of {spr["frame_width"]}x{spr["frame_height"]}, at ({x}, {y})')
    with open(os.path.join(HERE, 'idle_outer.json'), 'w') as f:
        json.dump(out, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
