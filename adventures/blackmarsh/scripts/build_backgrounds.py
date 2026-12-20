#!/usr/bin/env python3
"""Blackmarsh Supermax's rooms (and its ending painting) on their own pixel grid.

Reads backgrounds/raw/<room>_raw.webp (the owner's Gemini pictures, kept as they arrived) and writes
backgrounds/<room>.webp: 480x270 game pixels, hard 4x pixels at 1920x1080. The pictures are already pixel
art (about 2.87 raw pixels a cell), so each cell is read at its centre (advkit.pixgrid) with the
painting's own colours. An earlier version averaged them onto a 384x216 grid that didn't line up with the
painting's and cut them to 48 colours: everything came out blurry.
Run from the adventure folder: python3 scripts/build_backgrounds.py
"""
import numpy as np
from PIL import Image
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, period, same_grid, sample

LOW = (480, 270)      # one game pixel = 4 screen pixels at 1920x1080
OUT = (1920, 1080)

# Painted things that a sprite replaces, painted out on the game-pixel grid: (x0, y0, x1, y1) game px, each row
# refilled with the colour just left of the box (flat sky). The yard's camera head is the yard_camera sprite.
DARK = 0.115         # chase_dark.webp: how much light is left in the unlit tunnel
ERASE = {'yard': [(272, 37, 317, 65)],
         'cell_day': [(412, 136, 419, 147)]}   # a keyhole the Dec 19 2026 redraw put on the closed food slot (it has none)
# Every picture must be painted at the rooms' pixel size (advkit.pixgrid.same_grid against REFERENCE, 3%): one that
# isn't is refused with a re-prompt, never given a grid override. A picture installed before this gate could be listed
# as a known re-prompt (a warning, so the build doesn't break) with its own grid: none is left (the marsh ending, once
# on a coarser 384x216 grid, was redrawn at the rooms' pixel size on Dec 19 2026, scripts/prompts/ending_marsh.txt).
REFERENCE = 'backgrounds/raw/cell_day_raw.webp'
KNOWN_REPROMPT = {}
GRID = dict(KNOWN_REPROMPT)
# Close-ups painted a little finer than the rooms (2.69 against 2.87 raw pixels a cell): they have more cells than
# the game grid, so the middle 480x270 is read (only plain wall is lost at the edges); no override, nothing drawn bigger.
FINER_CLOSEUPS = {'window_day', 'window_night', 'door_window_day', 'door_window_night'}
# Pictures whose period the detector would read at twice its size: the slit window's close-up is a big flat wall with
# fine detail in the slot (2.69 raw pixels a cell, 512x286 cells; 5.37 fits the wall too, and across the night one 4.0 does).
# The door window's close-ups are the same family (2.69; across, the riveted panels read 3.47). Its cells are cut to the
# middle 480x270, losing only wall at the edges.
PERIOD = {'window_day': (2.0, 4.0), 'window_night': (2.0, 4.0), 'door_window_day': (2.0, 4.0), 'door_window_night': (2.0, 4.0)}

def check_grid(rgb, room, ref):
    """advkit.pixgrid.same_grid against the reference room: True, or a warning for a known re-prompt or a finer
    close-up; anything else stops the build with the re-prompt to send."""
    kw = {'lo': PERIOD[room][0], 'hi': PERIOD[room][1], 'axes': (0,)} if room in PERIOD else {}
    ok, p, rp = same_grid(rgb, ref, **kw)
    if ok:
        return True
    if room in KNOWN_REPROMPT:
        print(f'warning: {room} is painted on {p:.2f} raw pixels a cell, the rooms on {rp:.2f}: a known re-prompt '
              f'(kept on its {KNOWN_REPROMPT[room][0]}x{KNOWN_REPROMPT[room][1]} grid until it is repainted)')
        return False
    if room in FINER_CLOSEUPS and p < rp:
        return True
    raise SystemExit(
        f'{room}: painted on {p:.2f} raw pixels a cell, the rooms on {rp:.2f} (more than 3% apart), so it would not '
        f'match the rooms\' pixels. Re-prompt it with the room attached: "{LOW[0]} x {LOW[1]} game pixels, each a clean '
        f'square block; match the attached room\'s pixel size exactly". Never resample it or add a grid override.')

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
# from the edit; the rest stays the original painting. None today: the chow hall's (the owner's painting with the spoon
# edited out) went when the room was redrawn in the house style with a bare table (Dec 19 2026,
# scripts/prompts/chow_hall.txt); its spoon is a sprite (build_state_sprites.py), and the owner's painting
# (chow_hall_original.webp) is kept as the room's layout (build_props.py reads its floor) and the spoon's source.
MERGES = {}

def merge(original, edit, box):
    o = Image.open(original).convert('RGB')
    e = Image.open(edit).convert('RGB').crop((0, 0) + o.size)   # Gemini returns 1377 wide: crop the extra column, never resample pixel art
    o.paste(e.crop(box), box[:2])
    return o

if __name__ == '__main__':
    import glob, os
    for room, (orig, edit, box) in MERGES.items():
        merge(orig, edit, box).save(f'backgrounds/raw/{room}_raw.webp', lossless=True)
    ref = np.asarray(Image.open(REFERENCE).convert('RGB'))
    for raw in sorted(glob.glob('backgrounds/raw/*_raw.webp')):
        name = os.path.basename(raw)[:-len('_raw.webp')]
        check_grid(np.asarray(Image.open(raw).convert('RGB')), name, ref)
        pixelate(np.asarray(Image.open(raw).convert('RGB')), name).save(f'backgrounds/{name}.webp', lossless=True)
        print('wrote', f'backgrounds/{name}.webp')
    # the pipe chase before the penlight: the lit tunnel at about a ninth of its light (same grid, same pixels)
    lit = np.asarray(Image.open('backgrounds/chase.webp').convert('RGB')).astype(float)
    Image.fromarray(np.round(lit * DARK).astype(np.uint8)).save('backgrounds/chase_dark.webp', lossless=True)
    print('wrote backgrounds/chase_dark.webp')
