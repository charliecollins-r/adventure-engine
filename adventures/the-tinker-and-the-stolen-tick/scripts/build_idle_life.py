#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: small things that move, drawn by code on the game grid (Ground Rule 13: never a still room; ART_GUIDE →
The House Style: Gemini draws everything big, code draws the tiny moving details). Run from anywhere (make.py art
runs it after the stand-ins):

    python3 adventures/<id>/scripts/build_idle_life.py

  dust in the study's window light   advkit.sprites.motes, one speck per game pixel
  pollen over the garden            the same, warmer

Writes sprites/idle/*.png and scripts/idle_life.json ({id: {name, view, sprite, position}}), which build_adventure.py
lays over each room as pass-through props. When a real room lands, refit each box to it (480x270 game pixels).
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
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

# Two things that move in every walking room (Ground Rule 13). Motes are the cheapest stand-in: replace them with life
# that has a job (a creature with advkit.adventure.creature, a flame, a drip, smoke: Follow the Water's rooms) as the
# real rooms land.
LIFE = {   # id: (name, view, box x, y, w, h in game pixels, colour, seed)
    'study_dust': ('Dust', 'room', (34, 40, 50, 60), (255, 244, 214), 3),
    'study_dust_desk': ('Dust', 'room', (80, 120, 70, 50), (255, 236, 200), 4),
    'hall_dust': ('Dust', 'hall', (190, 60, 100, 70), (240, 230, 210), 6),
    'hall_draught': ('Dust', 'hall', (195, 150, 90, 50), (200, 200, 220), 7),
    'garden_pollen': ('Pollen', 'garden', (160, 120, 200, 60), (255, 236, 150), 5),
    'gate_leaves': ('Pollen', 'gate', (200, 70, 80, 80), (255, 236, 150), 8),
    'gate_midges': ('Midges', 'gate', (60, 150, 90, 50), (60, 60, 50), 9),
}
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)
out = {}
for k, (name, view, (x, y, w, h), colour, seed) in LIFE.items():
    frames = sprites.motes((w, h), count=9, frames=16, colour=colour, seed=seed)
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, 'sprites', 'idle', f'{k}.png'), (x, y), (480, 270),
                                  frame_rate=4, file=f'sprites/idle/{k}.png', pass_through=True)
    out[k] = {'name': name, 'view': view, 'sprite': spr, 'position': pos}
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
