#!/usr/bin/env python3
"""Wren and the Frozen Flame: the three rooms and the win picture, from Gemini's raw pictures to the game's 480x270 grid.

    backgrounds/raw/den.png        the den, the anchor (scripts/prompts/den.txt: drawn first, from text with only a
                                   true 480x270 room attached for its pixel size, backgrounds/raw/refs/grid_480.png,
                                   and the code-drawn layout backgrounds/raw/refs/den_blockout.png)
    backgrounds/raw/workshop.png   Oda's workshop (prompts/workshop.txt: the den attached, then its blockout)
    backgrounds/raw/warmhouse.png  the warm house (prompts/warmhouse.txt, the same way)
    backgrounds/raw/ending.png     the win card: Cinder bounding out of the barn, Wren after her (prompts/ending.txt)
    backgrounds/raw/yard_dusk.png  the opening's first scene: the same barn the evening before, doors shut, nobody
                                   in the yard (prompts/yard_dusk.txt, the ending attached; Dec 19 2026)

Since Dec 17 2026 the three rooms are read from backgrounds/raw/v2/ (scripts/layout.py ROOM_RAW): an edit of each
picture above with the partner's painted room attached for its richness (prompts/<room>_rich.txt): the same layout,
more little things and warmer light.

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged), fitted to 480x270 and drawn
back 4x with hard pixels: backgrounds/<room>.webp, and the game pixels in backgrounds/source/<room>_low.png for the
other art scripts. All five came back on the den's 2.865-pixel grid (advkit.pixgrid.same_grid).

    python3 adventures/wren-and-the-frozen-flame/scripts/build_rooms.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import pixgrid as P
sys.path.insert(0, HERE)
from layout import ROOM_RAW, FIXES
import numpy as np
from PIL import Image, ImageDraw

GAME = (480, 270)
anchor = P.load(os.path.join(SCN, 'backgrounds/raw/den.png'))
os.makedirs(os.path.join(SCN, 'backgrounds/source'), exist_ok=True)
for name in ('den', 'workshop', 'warmhouse', 'ending', 'yard_dusk'):
    raw = P.load(os.path.join(SCN, ROOM_RAW[name]))
    same, *_ = P.same_grid(raw, anchor)
    assert same, f'{name} is not on the den\'s grid: re-prompt it, never resample'
    grid = P.grid_of(raw)
    low = P.fit(P.sample(raw, *grid), GAME)
    for key, fx in FIXES.items():                    # a repainted area merged back, in game pixels
        if fx['room'] != name:
            continue
        fraw = P.load(os.path.join(SCN, fx['raw']))
        assert P.same_grid(fraw, anchor)[0], f'{key} is not on the den\'s grid: re-prompt it'
        fix = P.fit(P.sample(fraw, *P.grid_of(fraw)), GAME)
        m = Image.new('L', GAME, 0)
        ImageDraw.Draw(m).polygon([(x * GAME[0] / raw.shape[1], y * GAME[1] / raw.shape[0]) for x, y in fx['poly']],
                                  fill=255)
        mask = np.asarray(m) > 0
        a, b = low.astype(int)[..., :3], fix.astype(int)[..., :3]
        best = min(((np.abs(np.roll(np.roll(b, dy, 0), dx, 1) - a).sum(2)[~mask][::3].mean(), dx, dy)
                    for dy in range(-3, 4) for dx in range(-3, 4)))
        fix = np.roll(np.roll(fix, best[2], 0), best[1], 1)
        low = low.copy()
        low[mask] = fix[mask]
        print(f'  merged {key}: shift ({best[1]}, {best[2]}), {int(mask.sum())} game pixels')
    if name not in ('ending', 'yard_dusk'):
        P.save(low, os.path.join(SCN, f'backgrounds/source/{name}_low.png'))
    P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{name}.webp'))
    print(f'wrote backgrounds/{name}.webp ({GAME[0] * 4}x{GAME[1] * 4}) from a {grid[0]:.3f}-pixel grid')
