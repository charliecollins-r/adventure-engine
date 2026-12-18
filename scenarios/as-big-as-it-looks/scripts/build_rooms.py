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

The village's left edge is the hedge's tunnel mouth, where Dot crawls in from the lane (the owner: she looked like she
was crawling over a house). It comes from one masked edit (backgrounds/raw/village_hedge_door.png: the left edge
painted magenta in backgrounds/edit_masks/village_hedge_door_masked.png, "repaint ONLY the magenta area"), read on its
own grid like a room. Gemini redrew the whole frame, so only its tunnel is taken, in game pixels: moved HEDGE_DX to the
left so the mouth sits against the frame's edge just short of the teapot house, and cut into the village row by row
where the two pictures are most alike (the seam hides in matching colours; no pixel is averaged or resampled).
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
        low = hedge_door(low)
    return low


HEDGE_DX = -50          # the edit's tunnel moved left: its far roots end at the teapot house's spout
HEDGE_TOP = 88          # game rows from here down take the tunnel (the canopy above stays the village's own)
HEDGE_CUT = ((44, 56), (66, 104))   # where the seam may fall: beside the spout above row 178, under it below


def hedge_door(low):
    raw = P.load(os.path.join(SCN, 'backgrounds/raw/village_hedge_door.png'))
    edit = P.fit(P.sample(raw, *P.grid_of(raw)), GAME)
    moved = np.zeros_like(edit)
    moved[:, :GAME[0] + HEDGE_DX] = edit[:, -HEDGE_DX:]
    diff = np.abs(moved.astype(int) - low.astype(int)).sum(2)
    cut = np.zeros(GAME[1], int)
    for y in range(HEDGE_TOP, GAME[1]):
        lo, hi = HEDGE_CUT[0] if y < 178 else HEDGE_CUT[1]
        cost = [diff[max(y - 1, HEDGE_TOP):y + 2, x - 1:x + 2].sum() for x in range(lo, hi)]
        cut[y] = lo + int(np.argmin(cost))
    for a, b, k in ((HEDGE_TOP, 178, 2), (178, GAME[1], 3)):      # a running median: no single-row jags
        cut[a:b] = [int(np.median(cut[max(a, y - k):min(b, y + k + 1)])) for y in range(a, b)]
    out = low.copy()
    for y in range(HEDGE_TOP, GAME[1]):
        out[y, :cut[y]] = moved[y, :cut[y]]
    return out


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
