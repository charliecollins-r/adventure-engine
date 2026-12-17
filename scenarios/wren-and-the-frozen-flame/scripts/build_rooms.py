#!/usr/bin/env python3
"""Wren and the Frozen Flame: the three rooms and the win picture, from Gemini's raw pictures to the game's 480x270 grid.

    backgrounds/raw/den.png        the den, the anchor (scripts/prompts/den.txt: drawn first, from text with only a
                                   true 480x270 room attached for its pixel size, backgrounds/raw/refs/grid_480.png,
                                   and the code-drawn layout backgrounds/raw/refs/den_blockout.png)
    backgrounds/raw/workshop.png   Oda's workshop (prompts/workshop.txt: the den attached, then its blockout)
    backgrounds/raw/warmhouse.png  the warm house (prompts/warmhouse.txt, the same way)
    backgrounds/raw/ending.png     the win card: Cinder bounding out of the barn, Wren after her (prompts/ending.txt)

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged), fitted to 480x270 and drawn
back 4x with hard pixels: backgrounds/<room>.webp, and the game pixels in backgrounds/source/<room>_low.png for the
other art scripts. All four came back on the den's 2.865-pixel grid (advkit.pixgrid.same_grid).

    python3 scenarios/wren-and-the-frozen-flame/scripts/build_rooms.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import pixgrid as P

GAME = (480, 270)
anchor = P.load(os.path.join(SCN, 'backgrounds/raw/den.png'))
os.makedirs(os.path.join(SCN, 'backgrounds/source'), exist_ok=True)
for name in ('den', 'workshop', 'warmhouse', 'ending'):
    raw = P.load(os.path.join(SCN, f'backgrounds/raw/{name}.png'))
    same, *_ = P.same_grid(raw, anchor)
    assert same, f'{name} is not on the den\'s grid: re-prompt it, never resample'
    grid = P.grid_of(raw)
    low = P.fit(P.sample(raw, *grid), GAME)
    if name != 'ending':
        P.save(low, os.path.join(SCN, f'backgrounds/source/{name}_low.png'))
    P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{name}.webp'))
    print(f'wrote backgrounds/{name}.webp ({GAME[0] * 4}x{GAME[1] * 4}) from a {grid[0]:.3f}-pixel grid')
