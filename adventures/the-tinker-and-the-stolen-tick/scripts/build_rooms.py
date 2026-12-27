#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: each room Gemini drew (backgrounds/raw/<view>.png, made by make.py pictures) read on its own pixel grid
and drawn back on the game grid: backgrounds/source/<view>_low.png (480x270, the game pixels other scripts read) and
backgrounds/<view>.webp (1920x1080, 4x nearest-neighbour), which build_adventure.py then uses instead of the stand-in.
Follow the Water's build_rooms.py is the full-size example (ART_GUIDE → How the build scripts read the pictures).

    python3 adventures/<id>/scripts/build_rooms.py

A room whose grid isn't the anchor room's (advkit.pixgrid.same_grid) is refused: re-prompt it, never resample it.
"""
import os, sys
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
from PIL import Image
from advkit import pixgrid

ROOMS = ['room', 'hall', 'garden', 'gate']     # the anchor room first
RAW = os.path.join(SCN, 'backgrounds', 'raw')
anchor = os.path.join(RAW, 'room.png')
done = []
for v in ROOMS:
    raw = os.path.join(RAW, f'{v}.png')
    if not os.path.exists(raw):
        continue
    if v != 'room' and os.path.exists(anchor):
        ok, cell, ref = pixgrid.same_grid(raw, anchor)
        if not ok:
            sys.exit(f'backgrounds/raw/{v}.png is on a {cell:.2f}-pixel grid, the anchor room on {ref:.2f}: re-prompt it '
                     f'(runbook step {v}_painting), never resample it')
    low, _ = pixgrid.read(pixgrid.load(raw))
    low = pixgrid.fit(low, (480, 270))
    os.makedirs(os.path.join(SCN, 'backgrounds', 'source'), exist_ok=True)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', f'{v}_low.png'))
    Image.fromarray(pixgrid.upscale(low, 4)).save(os.path.join(SCN, 'backgrounds', f'{v}.webp'), lossless=True)
    done.append(v)
print(f'rooms on the game grid: {", ".join(done) or "none yet (stand-ins in use)"}')
