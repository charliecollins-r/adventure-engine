#!/usr/bin/env python3
"""The Wreck of the Marguerite: the eighteen rooms, the opening's sea and the win card, from Gemini's raw pictures to the
game's 480x270 grid.

    backgrounds/raw/<room>.png   each room as Gemini drew it (scripts/prompts/<room>.txt). bow.png was drawn first, from
                                 text alone with Blackmarsh's cell (ref_grid_480_blackmarsh.png, a true 480x270 grid)
                                 attached for its pixel size only; every other picture was drawn with bow.png attached
                                 (the win card with launch.png). Gemini 3.1 Flash returns 1376x768: a 2.865-pixel grid.

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged, never resampled), fitted to
480x270 and drawn back 4x with hard pixels: backgrounds/<room>.webp, and backgrounds/source/<room>_low.png (the game
pixels) for the other art scripts to read. A room on another grid stops the build (a re-prompt, never a resample).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit import pixgrid as P

GAME = (480, 270)
ROOMS = ['launch', 'descent', 'bow', 'promenade', 'funnel', 'stern', 'staircase', 'ballroom', 'dining', 'galley', 'music',
         'purser', 'cabin14', 'wireless', 'bridge', 'hold', 'engine', 'boiler', 'intro_sea', 'win', 'death_grouper']
for room in ROOMS:
    if not os.path.exists(os.path.join(SCN, f'backgrounds/raw/{room}.png')):
        print(f'{room}: no picture yet'); continue
    raw = P.load(os.path.join(SCN, f'backgrounds/raw/{room}.png'))
    grid = P.grid_of(raw)
    if abs(raw.shape[1] / grid[0] - 480) > 3 and room not in ('intro_sea', 'win', 'death_grouper'):   # the opening's sea is drawn on its own grid (464 cells): a cinematic, cover-fitted
        sys.exit(f'{room}: drawn on a {grid[0]:.3f}-pixel grid, not 480 across: re-prompt it')
    low = P.sample(raw, *grid)
    if room in ('win', 'death_grouper') and low.shape[1] < GAME[0]:
        # the win card came back 1344 wide (469 cells): its edge cells mirrored, half each side, a rail and the sea, never a resample
        import numpy as np
        n = GAME[0] - low.shape[1]
        low = np.pad(low, ((0, 0), (n // 2, n - n // 2)) + ((0, 0),) * (low.ndim - 2), mode='reflect')
    low = P.fit(low, GAME) if room != 'intro_sea' else low
    P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_low.png'))
    P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{room}.webp'))
    print(f'{room}: {grid[0]:.3f}-pixel grid -> backgrounds/{room}.webp')
