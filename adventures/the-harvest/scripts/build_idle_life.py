#!/usr/bin/env python3
"""The first floor's idle life: painted lights that breathe or stutter, cut from each room's own painting
(advkit.sprites.idle_loop "pulse" / "flicker"), so every first-floor walking room has at least two things moving
(Ground Rule 13). Frame 0 of every loop is the painting exactly, so a loop sits on it seamlessly.

    cd adventures/the-harvest && python3 scripts/build_idle_life.py      # or: python3 scripts/make.py art

Reads backgrounds/act1_processing_lab.webp, act1_morgue.webp, act1_ventilation_shaft.webp,
act1_containment_corridor.webp, act1_feeding_station.webp and act1_security_hub.webp; writes
sprites/idle_<name>.png and scripts/idle_life.json (each loop's sprite block and position, read by
scripts/first_floor/ through sidecar()). Re-run it whenever one of those paintings changes (a merged edit), so the
loops keep matching the picture under them. Only ceiling lights are cut, never a screen or anything the owner's
glyph edits repaint.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(SCN, '..', '..', 'tools'))
import numpy as np                                     # noqa: E402
from PIL import Image                                  # noqa: E402
from advkit.sprites import idle_loop, idle_sheet       # noqa: E402

# name: (room painting, kind, box in the painting's pixels (x0, y0, x1, y1), frame rate, idle_loop keywords)
LOOPS = {
    # the lab: the tube over the middle tables stutters like a tired fluorescent; the green eye over the left screen breathes
    'lab_tube':   ('act1_processing_lab', 'flicker', (540, 180, 636, 218), 9, {'amount': 0.55}),
    'lab_eye':    ('act1_processing_lab', 'pulse', (418, 58, 532, 152), 5, {'amount': 0.22, 'frames': 12, 'tint': (90, 255, 170)}),
    # the morgue: the left ceiling tube flickers, the right one breathes
    'morgue_tube_left':  ('act1_morgue', 'flicker', (646, 0, 772, 98), 9, {'pattern': 'mmmmmmammmmmmmmmmamammmmmmmmm', 'amount': 0.5}),
    'morgue_tube_right': ('act1_morgue', 'pulse', (1012, 0, 1074, 84), 4, {'amount': 0.18, 'frames': 10}),
    # the corridor: the warm tube at the upper left breathes (the room's other mover is the vent's haze)
    'corridor_tube':     ('act1_containment_corridor', 'pulse', (286, 28, 420, 134), 4, {'amount': 0.2, 'frames': 12, 'tint': (255, 190, 110)}),
    # the feeding station: the second ceiling tube stutters (never the barriers: the Keth-Vari stands behind one)
    'feeding_tube':      ('act1_feeding_station', 'flicker', (500, 76, 594, 134), 9, {'pattern': 'mmmmmmmmammmmmmmmmmmmamammmm', 'amount': 0.55}),
    # the shaft: the big red tube at the upper left breathes slowly; the small one on the right stutters
    'shaft_tube_left':   ('act1_ventilation_shaft', 'pulse', (346, 0, 512, 132), 4, {'amount': 0.22, 'frames': 12, 'tint': (255, 60, 50)}),
    'shaft_tube_right':  ('act1_ventilation_shaft', 'flicker', (916, 146, 980, 204), 8, {'pattern': 'mmmmammmmmmmmmamammmmmmmm', 'amount': 0.6}),
    # the security hub: the green lamp left of the seat breathes; the small capsule light up by the ceiling stutters
    'hub_lamp':          ('act1_security_hub', 'pulse', (212, 380, 314, 440), 4, {'amount': 0.24, 'frames': 12, 'tint': (110, 255, 210)}),
    'hub_capsule':       ('act1_security_hub', 'flicker', (976, 80, 1048, 124), 8, {'pattern': 'mmmmmmmmmmammmmmmmmmmmmamam', 'amount': 0.55}),
}


def main():
    out, paintings = {}, {}
    for name, (room, kind, box, fps, kw) in LOOPS.items():
        if room not in paintings:
            paintings[room] = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', f'{room}.webp')).convert('RGBA'))
        a = paintings[room]
        frames = idle_loop(kind, a, box, **kw)
        rel = f'sprites/idle_{name}.png'
        spr, (x, y) = idle_sheet(frames, os.path.join(SCN, rel), box, (a.shape[1], a.shape[0]), frame_rate=fps,
                                 file=rel, pass_through=True, filter='none')
        out[name] = {'room': room, 'sprite': spr, 'x': x, 'y': y}
        print(f'{rel}: {len(frames)} frames of {spr["frame_width"]}x{spr["frame_height"]}, at ({x}, {y})')
    with open(os.path.join(HERE, 'idle_life.json'), 'w') as f:
        json.dump(out, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
