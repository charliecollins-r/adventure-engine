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
from advkit import sprites as S

LOW = (480, 270)      # one game pixel = 4 screen pixels at 1920x1080
OUT = (1920, 1080)

# Painted things that a sprite replaces, painted out on the game-pixel grid: (x0, y0, x1, y1) game px, each row
# refilled with the colour just left of the box (flat sky). The yard's camera head is the yard_camera sprite.
DARK = 0.115         # chase_dark.webp: how much light is left in the unlit tunnel
ERASE = {'yard': [(272, 37, 317, 65)],
         'cell_day': [(412, 136, 419, 147)]}   # a keyhole the Dec 19 2026 redraw put on the closed food slot (it has none)
# Painted things moved down the wall: (x0, y0, x1, y1) game px round the thing, dy game px. Polish round 6 (Dec 26
# 2026): the showers' mirror hung so high that his raised spork only met its screw when the whole figure was lifted off
# the floor (a hop held for two seconds: he floated up the tiles). It hangs MIRROR_DROP lower, where the spork in his
# fist meets the screw with him up on his toes (gus_reach_up's second frame from MIRROR_SPOT, parts/showers.py). The
# box is re-tiled first from the same column's tiles below it (each column's own tile period, found by matching), then
# only the mirror's own pixels (its frame, glass, nail, ring and shadow: what differs from the clean tiles) are drawn
# MIRROR_DROP lower; mirror_gone (build_state_sprites.py) and the mirror's hotspot move with it.
MIRROR_DROP = 14
MOVES = {'showers': [((350, 54, 383, 123), MIRROR_DROP)]}
MOVED_AFTER = {'showers': 'mirror_gone'}   # the sprite of the wall once the moved thing is taken (move_down)


def _tile_periods(a, box, foot=228):
    """The wall's tile period in each column of the box, as a fraction (the side wall is in perspective: about 18 to
    23.6 game pixels across the mirror's box): each column's own repeat below the box (the lag that best maps its
    brightness onto itself), then one straight line fitted through them, leaving out the vertical joints (all grout,
    whose repeat reads short)."""
    x0, y0, x1, y1 = box
    xs, ps = [], []
    for x in range(x0, x1):
        c = a[y1:foot, x].astype(float).sum(1)
        c -= c.mean()
        t = np.arange(len(c))
        n = len(c) - 30
        lag = min(np.arange(14, 28, 0.1), key=lambda L: np.mean((c[:n] - np.interp(t[:n] + L, t, c)) ** 2))
        xs.append(x); ps.append(lag)
    xs, ps = np.array(xs), np.array(ps)
    keep = ps > np.median(ps) - 2.5
    k, m = np.polyfit(xs[keep], ps[keep], 1)
    return {x: k * x + m for x in range(x0, x1)}


def move_down(a, box, dy):
    """a (game pixels) with the painted thing in box redrawn dy rows lower on a re-tiled wall (MOVES)."""
    x0, y0, x1, y1 = box
    orig = a.copy()
    clean = orig.copy()
    period = _tile_periods(orig, box)
    for x in range(x0, x1):
        p = period[x]
        for y in range(y0, y1):
            k = int(np.ceil((y1 - y) / p))             # whole periods down to below the box: the same tile's row
            clean[y, x] = orig[y + int(round(k * p)), x]
    diff = np.abs(orig[y0:y1, x0:x1].astype(int) - clean[y0:y1, x0:x1].astype(int)).sum(2) > 60
    from scipy import ndimage
    thing = ndimage.binary_dilation(diff, iterations=1)
    a[y0:y1, x0:x1] = clean[y0:y1, x0:x1]
    ys, xs = np.nonzero(thing)
    a[ys + y0 + dy, xs + x0] = orig[ys + y0, xs + x0]
    # the wall once the thing is taken (mirror_gone): the moved box re-tiled the same way, the thing's footprint a
    # shade paler (the tile it kept clean of grime: "a pale square of tile") with a dark hole at each corner of the
    # glass ("four screw holes"), drawn only over the thing's own pixels
    moved = (x0, y0 + dy, x1, y1 + dy)
    after = a.copy()
    period = _tile_periods(after, moved)
    for x in range(x0, x1):
        for y in range(y0 + dy, y1 + dy):
            k = int(np.ceil((y1 + dy - y) / period[x]))
            after[y, x] = a[y + int(round(k * period[x])), x]
    patch = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    patch[..., :3] = after[y0 + dy:y1 + dy, x0:x1]
    glass = ndimage.binary_fill_holes(diff) & ~_shadow(orig[y0:y1, x0:x1])
    patch[glass, :3] = np.minimum(255, patch[glass, :3].astype(int) * 1.08 + 6).astype(np.uint8)
    gy, gx = np.nonzero(glass)
    for cy, cx in ((gy.min() + 3, gx.min() + 2), (gy.min() + 3, gx.max() - 2), (gy.max() - 3, gx.min() + 2), (gy.max() - 3, gx.max() - 2)):
        while not glass[cy, cx]:                       # the glass is hung crooked: the nearest corner pixel on it
            cy += 1 if cy < glass.shape[0] // 2 else -1
        patch[cy, cx, :3] = (48, 60, 58)
    patch[thing, 3] = 255
    AFTER[id(a)] = (patch, moved)
    return a


def _shadow(rgb):
    """The thing's cast shadow: the bluish shade on the tiles beside it (blue over red), not the thing itself."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (b > r + 25) & (b > 90)


AFTER = {}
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

def pixelate(rgb, room=None, moves=False):
    """moves: apply the room's MOVES and write their after sprite (the room's own painting only: build_floors.py and
    build_props.py read layout pictures through this, which must not move or overwrite anything)."""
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
    for box, dy in (MOVES.get(room, []) if moves else []):
        a = move_down(a, box, dy)
        img = Image.fromarray(a)
        patch, moved = AFTER.pop(id(a))
        S.save_sheet([patch], f'sprites/{MOVED_AFTER[room]}.png', frame_rate=0, scale=2.0)
        print(f'sprites/{MOVED_AFTER[room]}.png: {patch.shape[1]}x{patch.shape[0]}, bottom centre game px '
              f'({(moved[0] + moved[2]) / 2}, {moved[3]})')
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
        pixelate(np.asarray(Image.open(raw).convert('RGB')), name, moves=True).save(f'backgrounds/{name}.webp', lossless=True)
        print('wrote', f'backgrounds/{name}.webp')
    # the pipe chase before the penlight: the lit tunnel at about a ninth of its light (same grid, same pixels)
    lit = np.asarray(Image.open('backgrounds/chase.webp').convert('RGB')).astype(float)
    Image.fromarray(np.round(lit * DARK).astype(np.uint8)).save('backgrounds/chase_dark.webp', lossless=True)
    print('wrote backgrounds/chase_dark.webp')
