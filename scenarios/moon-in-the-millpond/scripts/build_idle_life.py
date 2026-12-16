#!/usr/bin/env python3
"""The Moon Fell in the Millpond: things that move in the mill, drawn by code (Ground Rule 13: never a still room).
Run from anywhere (make.py art runs it after build_room.py):

    python3 scenarios/moon-in-the-millpond/scripts/build_idle_life.py

  the hearth's fire   advkit.sprites.flicker: the banked flames under the kettle stutter in the draught
  the embers          advkit.sprites.pulse: the bed of coals breathing

Both are read off backgrounds/source/mill_low.png (the painting on its own 320x180 grid, build_room.py), so one sheet
pixel is one game pixel and nothing leaves the grid. Writes sprites/idle/*.png and scripts/idle_life.json
({id: {name, view, sprite, position}}), which build_scenario.py lays over the room as pass-through props.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit import sprites

LOW = os.path.join(SCN, 'backgrounds', 'source', 'mill_low.png')     # the mill at game resolution (320x180)
SIZE = (320, 180)
FLAMES = (17, 112, 40, 130)          # the flames under the kettle, x0, y0, x1, y1 in game pixels
COALS = (13, 128, 47, 137)           # the coals along the hearth's floor
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)
out = {}


def save(key, name, frames, box, rate):
    rel = f'sprites/idle/{key}.png'
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel,
                                  pass_through=True)
    out[key] = {'name': name, 'view': 'mill', 'sprite': spr, 'position': pos}


save('hearth_flames', 'Hearth fire', sprites.flicker(LOW, FLAMES, pattern='mmnmmommnmmomnmmmpmlm', amount=0.3,
                                                     threshold=120, tint=(255, 190, 110)), FLAMES, 7)
save('hearth_coals', 'Embers', sprites.pulse(LOW, COALS, frames=8, amount=0.3, tint=(255, 150, 80), threshold=90),
     COALS, 3)
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
