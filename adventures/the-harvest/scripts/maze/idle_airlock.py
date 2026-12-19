#!/usr/bin/env python3
"""The Airlock Bay's idle life: painted lights that breathe or stutter, cut from each room's own painting
(advkit.sprites.idle_loop, as scripts/build_idle_life.py does for the first floor), so the bay has two things moving (Ground Rule 13). Frame 0 of every loop is the painting exactly.

    cd adventures/the-harvest && python3 scripts/maze/idle_airlock.py

Writes sprites/idle_air_<name>.png and scripts/maze/idle_airlock.json (each loop's sprite block and position), read by
scripts/maze/airlock.py. Re-run it when one of the bay's painting changes.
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
    # the blast doors' orange frame breathes; the override panel's top lamps stutter
    'door_frame': ('act1_airlock_bay.webp', 'pulse', (548, 128, 732, 156), 4, {'amount': 0.25, 'frames': 12, 'tint': (255, 160, 60)}),
    'panel_lamps': ('act1_airlock_bay.webp', 'flicker', (392, 190, 504, 240), 8, {'pattern': 'mmmmmmmammmmmmmmmamammmmmm', 'amount': 0.45}),
}


def main():
    out, paintings = {}, {}
    for name, (room, kind, box, fps, kw) in LOOPS.items():
        if room not in paintings:
            paintings[room] = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', room)).convert('RGBA'))
        a = paintings[room]
        frames = idle_loop(kind, a, box, **kw)
        rel = f'sprites/idle_air_{name}.png'
        spr, (x, y) = idle_sheet(frames, os.path.join(SCN, rel), box, (a.shape[1], a.shape[0]), frame_rate=fps,
                                 file=rel, pass_through=True, filter='none')
        out[name] = {'room': room, 'sprite': spr, 'x': x, 'y': y}
        print(f'{rel}: {len(frames)} frames of {spr["frame_width"]}x{spr["frame_height"]}, at ({x}, {y})')
    with open(os.path.join(HERE, 'idle_airlock.json'), 'w') as f:
        json.dump(out, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
