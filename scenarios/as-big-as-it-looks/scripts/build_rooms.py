#!/usr/bin/env python3
"""As Big as It Looks: the four paintings, from Gemini's raw pictures to the game's 480x270 grid.

    backgrounds/raw/lane.png       the anchor: drawn from text alone with Blackmarsh's cell (ref_grid_480_blackmarsh.png,
                                   a true 480x270 grid) attached for its pixel size only (Follow the Water's recipe)
    backgrounds/raw/<room>.png     village, valley, doorstep: each drawn with lane.png attached
                                   Gemini 3.1 Flash returns 1376x768: a 2.865-pixel grid is 480 cells across.

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged, never resampled), fitted to
480x270 and drawn back 4x with hard pixels: backgrounds/<room>.webp, and backgrounds/source/<room>_low.png (the game
pixels) for the other art scripts. Two small flaws are mended here, in game pixels, from the picture's own colours:
a stray white streak in the lane's sky and another in the valley's, and the word Gemini lettered on the post office's plaque (no words in a
painting: the plaque is filled with its own brass).
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(SCN, '..', '..', 'tools')))
from advkit import pixgrid as P

GAME = (480, 270)
ROOMS = ['lane', 'village', 'valley', 'doorstep']


def mend(room, low):
    if room in ('lane', 'valley'):
        # the streak: a thin pale line across the sky (the lane: right of the elm's branches; the valley: left of the
        # cloud over the Very Far House); each pale pixel takes the flat sky's colour
        y0, y1, x0, x1 = MEND[f'{room}_streak']
        box = low[y0:y1, x0:x1]
        lum = box.astype(int).sum(2)
        skyish = (box[..., 2].astype(int) > box[..., 1] + 10) & (box[..., 1].astype(int) > box[..., 0] + 10)
        # the valley's box is mostly streak, so its sky is read from the clear row three above it
        sky = np.median(box[skyish], 0) if room == 'lane' else np.median(low[y0 - 3, x0:x1].reshape(-1, 3), 0)
        pale = (lum > sky.sum() - 40) & (box[..., 2].astype(int) >= box[..., 1].astype(int) - 12)   # the streak and its pale-blue edges
        box[pale] = sky.astype(np.uint8)
    if room == 'village':
        y0, y1, x0, x1 = MEND['post_plaque']
        box = low[y0:y1, x0:x1].astype(int)
        lum = box.sum(2)
        cream = np.median(box[lum > np.percentile(lum, 60)], 0)
        dark = lum < cream.sum() - 60
        low[y0:y1, x0:x1][dark] = cream.astype(np.uint8)
    return low


MEND = {'lane_streak': (46, 58, 334, 397), 'valley_streak': (54, 58, 330, 388), 'post_plaque': (115, 120, 290, 306)}

if __name__ == '__main__':
    os.makedirs(os.path.join(SCN, 'backgrounds/source'), exist_ok=True)
    for room in ROOMS:
        raw = P.load(os.path.join(SCN, f'backgrounds/raw/{room}.png'))
        grid = P.grid_of(raw)
        low = P.fit(P.sample(raw, *grid), GAME)
        P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_unmended.png'))
        low = mend(room, low.copy())
        P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_low.png'))
        P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{room}.webp'))
        print(f'{room}: {grid[0]:.3f}-pixel grid -> backgrounds/{room}.webp')
