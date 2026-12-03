#!/usr/bin/env python3
"""Blackmarsh Supermax's rooms (and its ending painting) on their own pixel grid.

Reads backgrounds/raw/<room>_raw.webp (the owner's Gemini pictures, kept as they arrived) and writes
backgrounds/<room>.webp: 480x270 game pixels, hard 4x pixels at 1920x1080. The pictures are already pixel
art (about 2.87 raw pixels a cell), so each cell is read at its centre (advkit.pixgrid) with the
painting's own colours. An earlier version averaged them onto a 384x216 grid that didn't line up with the
painting's and cut them to 48 colours: everything came out blurry.
Run from the scenario folder: python3 scripts/build_backgrounds.py
"""
import numpy as np
from PIL import Image
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, period, sample

LOW = (480, 270)      # one game pixel = 4 screen pixels at 1920x1080
OUT = (1920, 1080)

# Painted things that a sprite replaces, painted out on the game-pixel grid: (x0, y0, x1, y1) game px, each row
# refilled with the colour just left of the box (flat sky). The yard's camera head is the yard_camera sprite.
DARK = 0.115         # chase_dark.webp: how much light is left in the unlit tunnel
ERASE = {'yard': [(272, 37, 317, 65)]}
# Pictures painted on a coarser grid than the rooms keep it: the marsh ending is about 3.58 raw pixels a cell, 384x214
# cells, so it goes on a 384x216 grid drawn 5x (still exactly 1920x1080), never resampled onto the rooms' 480x270.
GRID = {'ending_marsh': (384, 216)}
# Pictures whose period the detector would read at twice its size: the slit window's close-up is a big flat wall with
# fine detail in the slot (2.69 raw pixels a cell, 512x286 cells; 5.37 fits the wall too, and across the night one 4.0 does).
# The door window's close-ups are the same family (2.69; across, the riveted panels read 3.47). Its cells are cut to the
# middle 480x270, losing only wall at the edges.
PERIOD = {'window_day': (2.0, 4.0), 'window_night': (2.0, 4.0), 'door_window_day': (2.0, 4.0), 'door_window_night': (2.0, 4.0)}

def pixelate(rgb, room=None):
    if room in PERIOD:   # square cells: the period read down the picture (across, the wide flat wall misleads it)
        step = period(rgb.astype(float).mean(2), 0, *PERIOD[room])
        sx, sy, ox, oy = grid_of(rgb, step=step)
    else:
        sx, sy, ox, oy = grid_of(rgb)
    cells = sample(rgb, sx, sy, ox, oy)
    low = GRID.get(room, LOW)
    cy, cx = max(0, (cells.shape[0] - low[1]) // 2), max(0, (cells.shape[1] - low[0]) // 2)   # bigger than the grid: the middle
    cells = cells[cy:cy + low[1], cx:cx + low[0]]
    a = np.zeros((low[1], low[0], 3), np.uint8)              # centre the cells on the game-pixel grid, edges repeated
    h, w = min(cells.shape[0], low[1]), min(cells.shape[1], low[0])
    y0, x0 = (low[1] - h) // 2, (low[0] - w) // 2
    a[y0:y0 + h, x0:x0 + w] = cells[:h, :w]
    a[:y0] = a[y0]; a[y0 + h:] = a[y0 + h - 1]; a[:, :x0] = a[:, x0:x0 + 1]; a[:, x0 + w:] = a[:, x0 + w - 1:x0 + w]
    img = Image.fromarray(a)
    if room in ERASE:
        for x0, y0, x1, y1 in ERASE[room]:
            a[y0:y1, x0:x1] = a[y0:y1, x0 - 1:x0]
        img = Image.fromarray(a)
    return img.resize(OUT, Image.NEAREST)

# Mask edits that change a room for good: (original, edit, box in raw 1376x768 pixels). Only the box is taken
# from the edit; the rest stays the original painting. The chow hall's spoon is a sprite (build_state_sprites.py).
MERGES = {'chow_hall': ('backgrounds/raw/chow_hall_original.webp', 'backgrounds/edits/spoon_gone_edit.webp', (300, 548, 390, 592))}

def merge(original, edit, box):
    o = Image.open(original).convert('RGB')
    e = Image.open(edit).convert('RGB').crop((0, 0) + o.size)   # Gemini returns 1377 wide: crop the extra column, never resample pixel art
    o.paste(e.crop(box), box[:2])
    return o

if __name__ == '__main__':
    import glob, os
    for room, (orig, edit, box) in MERGES.items():
        merge(orig, edit, box).save(f'backgrounds/raw/{room}_raw.webp', lossless=True)
    for raw in sorted(glob.glob('backgrounds/raw/*_raw.webp')):
        name = os.path.basename(raw)[:-len('_raw.webp')]
        pixelate(np.asarray(Image.open(raw).convert('RGB')), name).save(f'backgrounds/{name}.webp', lossless=True)
        print('wrote', f'backgrounds/{name}.webp')
    # the pipe chase before the penlight: the lit tunnel at about a ninth of its light (same grid, same pixels)
    lit = np.asarray(Image.open('backgrounds/chase.webp').convert('RGB')).astype(float)
    Image.fromarray(np.round(lit * DARK).astype(np.uint8)).save('backgrounds/chase_dark.webp', lossless=True)
    print('wrote backgrounds/chase_dark.webp')
