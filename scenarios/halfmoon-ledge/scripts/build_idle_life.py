#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: things that move in the room, drawn by code (Ground Rule 13: never a still room). Run from anywhere
(make.py art runs it after the stand-ins):

    python3 scenarios/halfmoon-ledge/scripts/build_idle_life.py

  the stove's fire        advkit.sprites.pulse: the painted grate's embers breathing
  the reading lamp        advkit.sprites.flicker: the little flame on the table stutters in the draught
  the schooner's lantern  one warm game pixel riding the swell out past the ledge, drawn here

All three are read off backgrounds/source/room_low.png (the painting on its own 320x180 grid, build_room.py), so one sheet
pixel is one game pixel (scale 3.0) and nothing leaves the grid. Writes sprites/idle/*.png and scripts/idle_life.json
({id: {name, sprite, position}}), which build_scenario.py lays over the room as pass-through props.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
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
from advkit import sprites

LOW = os.path.join(SCN, 'backgrounds', 'source', 'room_low.png')     # the room at game resolution (320x180)
SIZE = (320, 180)
STOVE_BOX = (51, 129, 76, 148)       # the grate's bars, x0, y0, x1, y1 in game pixels
LAMP_BOX = (137, 92, 148, 107)       # the reading lamp's chimney and flame
LANTERN_AT = (110, 81)               # the schooner's lantern box (5x5), its top-left: on the horizon in the window
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)

def save(key, name, frames, box, rate):
    rel = f'sprites/idle/{key}.png'
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel,
                                  pass_through=True)
    out[key] = {'name': name, 'sprite': spr, 'position': pos}

def lantern(frames=12):
    """A ship's lantern far off in the rain: one warm pixel and a fainter one under it (its glow on the water),
    lifting a pixel on the swell and dipping again, and lost behind a wave for a frame now and then."""
    out = []
    for i in range(frames):
        f = np.zeros((5, 5, 4), np.uint8)
        y = 2 - (1 if 3 <= i < 8 else 0)
        if i not in (10,):
            f[y, 2] = (255, 214, 120, 255)
            f[y + 1, 2] = (120, 92, 58, 255)
        out.append(f)
    return out

out = {}
save('stove_fire', 'Stove fire', sprites.pulse(LOW, STOVE_BOX, frames=8, amount=0.3, tint=(255, 170, 90),
                                               threshold=110), STOVE_BOX, 4)
save('lamp_flame', 'Lamp flame', sprites.flicker(LOW, LAMP_BOX, pattern='mmnmmommnmmomnmmmpmm', amount=0.25,
                                                 threshold=150, tint=(255, 220, 150)), LAMP_BOX, 7)
save('schooner_light', 'Schooner lantern', lantern(), LANTERN_AT, 3)
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
