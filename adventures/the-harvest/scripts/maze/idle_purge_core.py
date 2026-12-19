#!/usr/bin/env python3
"""The Purge Core's idle life: painted lights that breathe or stutter, cut from each room's own painting
(advkit.sprites.idle_loop "pulse" / "flicker", as scripts/build_idle_life.py does upstairs), so every walking room in
the zone has at least two things moving (Ground Rule 13). Frame 0 of every loop is the painting exactly.

    cd adventures/the-harvest && python3 scripts/maze/idle_purge_core.py

Writes sprites/idle_core_<name>.png and scripts/maze/idle_purge_core.json (each loop's sprite block and position,
read by purge_core.py). Re-run it when one of the paintings changes (the Siphon Root's especially).
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(SCN, '..', '..', 'tools'))
import numpy as np                                     # noqa: E402
from PIL import Image                                  # noqa: E402
from advkit.sprites import idle_loop, idle_sheet       # noqa: E402

ROOT_PAINTING = 'maze/maze_siphon_root' if os.path.exists(os.path.join(SCN, 'backgrounds/maze/maze_siphon_root.webp')) else 'maze/source/maze_seam'
STUTTER = 'mmmmmmmmammmmmmmmmmmmamammmm'

# name: (painting under backgrounds/, kind, box in 960x720 stage units (x0, y0, x1, y1), frame rate, idle_loop keywords)
LOOPS = {
    'duct_lamp':    ('maze/maze_z3_cross', 'flicker', (424, 138, 540, 170), 9, {'pattern': STUTTER, 'amount': 0.55}),
    'duct_lamp_r':  ('maze/maze_z3_cross', 'pulse', (648, 92, 762, 152), 4, {'amount': 0.2, 'frames': 12, 'tint': (255, 170, 90)}),
    'cache_lamp':   ('maze/maze_cache', 'flicker', (424, 138, 540, 170), 9, {'pattern': 'mmmmammmmmmmmmamammmmmmmm', 'amount': 0.6}),
    'cache_lamp_l': ('maze/maze_cache', 'pulse', (196, 92, 308, 152), 4, {'amount': 0.2, 'frames': 12, 'tint': (255, 170, 90)}),
    'heart_red_l':  ('maze/maze_purge_heart', 'pulse', (150, 8, 306, 196), 8, {'amount': 0.35, 'frames': 8, 'tint': (255, 60, 50)}),
    'heart_red_r':  ('maze/maze_purge_heart', 'pulse', (650, 8, 816, 192), 8, {'amount': 0.35, 'frames': 8, 'tint': (255, 60, 50)}),
    'root_pulse':   (ROOT_PAINTING, 'pulse', (430, 176, 566, 560), 6, {'amount': 0.3, 'frames': 10, 'tint': (170, 230, 255)}),
    'root_stutter': (ROOT_PAINTING, 'flicker', (430, 176, 566, 560), 9, {'pattern': 'mammmmmammammmmmmmammmamm', 'amount': 0.6}),
    'root_lamp':    (ROOT_PAINTING, 'flicker', (424, 138, 540, 170), 9, {'pattern': STUTTER, 'amount': 0.5}),
    'exit_strip':   ('act1_vent_exit', 'pulse', (478, 78, 602, 142), 4, {'amount': 0.22, 'frames': 12, 'tint': (255, 60, 50)}),
    'exit_strip_l': ('act1_vent_exit', 'flicker', (392, 180, 452, 216), 8, {'pattern': 'mmmmmmmmmmammmmmmmmmmmmamam', 'amount': 0.55}),
}


def main():
    out, paintings = {}, {}
    for name, (room, kind, box, fps, kw) in LOOPS.items():
        if room not in paintings:
            paintings[room] = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', f'{room}.webp')).convert('RGBA'))
        a = paintings[room]
        H, W = a.shape[:2]
        px = tuple(round(v * (W / 960 if i % 2 == 0 else H / 720)) for i, v in enumerate(box))
        frames = idle_loop(kind, a, px, **kw)
        rel = f'sprites/idle_core_{name}.png'
        spr, (x, y) = idle_sheet(frames, os.path.join(SCN, rel), px, (W, H), frame_rate=fps,
                                 file=rel, pass_through=True, filter='none')
        out[name] = {'room': room, 'sprite': spr, 'x': x, 'y': y}
        print(f'{rel}: {len(frames)} frames of {spr["frame_width"]}x{spr["frame_height"]}, at ({x}, {y})')
    with open(os.path.join(HERE, 'idle_purge_core.json'), 'w') as f:
        json.dump(out, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
