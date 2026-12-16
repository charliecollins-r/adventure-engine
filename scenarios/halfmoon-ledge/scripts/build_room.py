#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the room's painting, from Gemini's raw picture to the game's 320x180 grid.

    backgrounds/raw/room_b.png              the room as Gemini drew it (scripts/prompts/room_320.txt; room_a.png was
                                             the first try, on a finer 480x270 grid, kept as the reference it redrew)
    backgrounds/edits/window_sky_edit.png   a mask edit of it (scripts/prompts/window_sky_edit.txt): the window's sky
                                             without the frozen lightning bolt (the storm flashes are view.particles)
    backgrounds/edits/window_sky_mask.png   the magenta mask that edit was asked for

Writes backgrounds/room.webp: the raw room with ONLY the masked sky merged in (advkit.edits.merge), read on its own
pixel grid one value per cell (advkit.pixgrid; never averaged), fitted to 320x180 and drawn back 6x with hard pixels.
Also backgrounds/source/room_low.png (the 320x180 game pixels) for the other art scripts to read.

    backgrounds/raw/ending.png              the win card's picture (scripts/prompts/ending.txt, the room attached as
                                             its style reference): the light lit, the schooner turning off the ledge

Writes backgrounds/ending.webp the same way, on its own grid.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
import numpy as np
from advkit import pixgrid as P, edits

GAME = (320, 180)
raw = P.load(os.path.join(SCN, 'backgrounds/raw/room_b.png'))
edit = P.load(os.path.join(SCN, 'backgrounds/edits/window_sky_edit.png'))
mask = P.load(os.path.join(SCN, 'backgrounds/edits/window_sky_mask.png'))
region = edits.region_from_mask(mask, raw.shape)
merged, info = edits.merge(raw, edit, region, grow=2, feather=0.0)
print(f"window sky merged: {info['inliers']} inliers, residual {info['resid']:.1f}")
grid = P.grid_of(raw)                                  # the room's own grid, measured on the unedited picture
low = P.fit(P.sample(merged, *grid), GAME)
P.save(low, os.path.join(SCN, 'backgrounds/source/room_low.png'))
P.save(P.upscale(low, 6), os.path.join(SCN, 'backgrounds/room.webp'))
print(f'wrote backgrounds/room.webp ({GAME[0] * 6}x{GAME[1] * 6}) from a {grid[0]:.3f}-pixel grid')

end_raw = P.load(os.path.join(SCN, 'backgrounds/raw/ending.png'))
eg = P.grid_of(end_raw)
P.save(P.upscale(P.fit(P.sample(end_raw, *eg), GAME), 6), os.path.join(SCN, 'backgrounds/ending.webp'))
print(f'wrote backgrounds/ending.webp from a {eg[0]:.3f}-pixel grid')
