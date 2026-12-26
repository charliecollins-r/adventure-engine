#!/usr/bin/env python3
"""State sprites from the owner's mask edits (art Steps 6 to 10): the 'after' look of one spot.

Each edit is read on its room's own pixel grid (advkit.pixgrid: one cell's centre per game pixel, never averaged,
never resampled), then only the changed area is cut out as a sprite
that the game shows when it happens (show_object), so the room keeps its original paint.
Prints each sprite's object fields (position = bottom centre in the 960x720 space, scale 0.5).
Run from the adventure folder after scripts/build_backgrounds.py.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, phase, sample

LOW, OUT = (480, 270), (1920, 1080)          # game pixels; the files are drawn 4x (scale 0.5 in the 960-wide stage)
RAW = (1376, 768)
# name: (room's raw picture, edit, box in raw 1376x768 pixels: everything Gemini changed there)
# food_slot_open_empty is the slot without the tray: build_props.py puts the tray on it as food_slot_open.png
EDITS = {
    'grille_open': ('cell_night', 'grille_open_edit', (590, 440, 905, 640)),
    'dummy_in_bunk': ('cell_night', 'dummy_edit', (75, 400, 525, 625)),
    # mirror_gone: since polish round 6 the mirror hangs lower (build_backgrounds.py MOVES), and the wall it leaves is
    # drawn there by build_backgrounds.py move_down (backgrounds/edits/mirror_gone_edit.webp is kept for the record)
    'food_slot_open_empty': ('cell_day', 'slot_open_edit', (1035, 335, 1250, 495)),
    'gate_open': ('chase', 'gate_open_edit', (300, 120, 680, 700)),
    'spoon_on_table': ('chow_hall', 'chow_spoon_before', (300, 548, 390, 592)),   # the room with the spoon on the table (spoon_before())
}
# Keep only the pixels that changed (transparent elsewhere), and ignore anything Gemini painted in
# these raw boxes outside the mask (the gate edit added a floor drain at the bottom left).
CHANGED_ONLY = {'gate_open': [(180, 640, 440, 740)], 'grille_open': [],
                # the dummy: only the blanket, lump and hair, so the room's own light shows round it (round 17: the
                # opaque patch showed as a box under Kroll's torch)
                'dummy_in_bunk': [],
                # the spoon alone, not its patch of table: it lies further along the table, where Gus's hand reaches
                # from the floor's end (parts/take.py), so only its own pixels move there
                'spoon_on_table': []}
DILATE = {'dummy_in_bunk': 1}
ONE_PIECE = {'dummy_in_bunk', 'spoon_on_table'}   # one game pixel round the changed area: the edit's own outline
# ...but whole above this game-pixel row: the grille's hole and its frame are kept as painted (only the floor in front,
# which Gemini re-toned a shade lighter and showed as a box at night, is cut down to the rubble)
WHOLE_ABOVE = {'grille_open': 197}
# ...and without the specks: Gemini re-tones single cells all around an edit, and each one that crosses the threshold
# would show as a dark dot over the room. Pieces of the change smaller than this many cells are dropped.
MIN_PIECE = {'gate_open': 12, 'dummy_in_bunk': 6}

_grids = {}
def on_room_grid(room, rgb):
    """rgb (a raw 1376x768 picture of the room) read on the room's own grid, exactly as build_backgrounds.py places
    the room's cells on the 480x270 game grid: so a state sprite's pixels land on the room's pixels."""
    if room not in _grids:
        raw = np.asarray(Image.open(f'backgrounds/raw/{room}_raw.webp').convert('RGB'))
        _grids[room] = grid_of(raw)
    sx, sy, ox, oy = _grids[room]
    # Gemini re-renders an edit, so its cells can sit a fraction of a cell off the room's: read the edit at its own
    # cell centres (the phase nearest the room's), keeping the room's cell numbering
    gray = rgb.astype(float).mean(2)
    ex, ey = phase(gray, 1, sx), phase(gray, 0, sy)
    ex -= round((ex - ox) / sx) * sx; ey -= round((ey - oy) / sy) * sy
    c = sample(rgb, sx, sy, max(ex, 0), max(ey, 0))          # a cell centre just left of/above the edge: read at the edge
    h, w = min(c.shape[0], LOW[1]), min(c.shape[1], LOW[0])
    y0, x0 = (LOW[1] - h) // 2, (LOW[0] - w) // 2
    out = np.zeros((LOW[1], LOW[0], 3), np.uint8)
    out[y0:y0 + h, x0:x0 + w] = c[:h, :w]
    to_game = lambda x, y: ((x - ox) / sx + x0, (y - oy) / sy + y0)   # raw pixel -> game pixel
    return out, to_game

def raw_of(path):
    if path.endswith('/chow_spoon_before.webp'):
        return spoon_before()
    if path.endswith('/gate_open_edit.webp'):
        return gate_open_fixed()
    return np.asarray(Image.open(path).convert('RGB').crop((0, 0) + RAW))   # Gemini's edits are 1377 wide: crop, never resample

# Polish round 5 (Dec 25 2026): the open gate's edit kept the closed gate's bars in the arch above the swung leaf (it
# read as still barred) and painted the arch's right inner side as a pale streaked panel. One masked Gemini edit of it
# (backgrounds/edits/gate_open_fix.webp, scripts/prompts/gate_open_fix.txt, $0.067, first try; the masked input
# sprites/raw/ref_gate_fix_masked.png) repainted those two areas: the empty arch under its stone ring, and the inner
# side's stone blocks. Only those areas are taken from it (raw 1376x768 polygons, aligned by advkit.edits.merge, no
# feather), and the result is read on the room's grid below like every edit: whole game pixels.
GATE_FIX_AREAS = [
    [(322, 262), (322, 245), (345, 205), (370, 185), (400, 166), (440, 153), (480, 148), (520, 149), (560, 156),
     (598, 170), (612, 178), (603, 182)],                                              # the arch above the leaf's top rail
    [(614, 180), (638, 198), (652, 232), (660, 290), (662, 640), (614, 640)],          # the arch's right inner side
]


def gate_open_fixed():
    from PIL import ImageDraw
    from advkit import edits
    orig = np.asarray(Image.open('backgrounds/edits/gate_open_edit.webp').convert('RGB').crop((0, 0) + RAW))
    fix = np.asarray(Image.open('backgrounds/edits/gate_open_fix.webp').convert('RGB').crop((0, 0) + RAW))
    m = Image.new('L', RAW, 0)
    for area in GATE_FIX_AREAS:
        ImageDraw.Draw(m).polygon(area, fill=255)
    out, info = edits.merge(orig, fix, np.asarray(m) > 0, feather=0, grow=1)
    assert info['resid'] < 40, f"gate_open_fix: aligned badly (resid {info['resid']:.1f})"
    return out

SPOON_BOX = (300, 548, 390, 592)
def spoon_before():
    """The chow hall with the spoon on the table. The room was redrawn on Dec 19 2026 with a bare table, on exactly the old
    layout (aligned to a fraction of a cell), so the spoon is the owner's: every raw pixel in its box where the owner's
    painting (chow_hall_original.webp, the spoon on it) differs from his spoon-gone edit, set onto the new room."""
    new = np.asarray(Image.open('backgrounds/raw/chow_hall_raw.webp').convert('RGB')).copy()
    with_spoon = raw_of('backgrounds/raw/chow_hall_original.webp')
    without = raw_of('backgrounds/edits/spoon_gone_edit.webp')
    x0, y0, x1, y1 = SPOON_BOX
    d = np.abs(with_spoon[y0:y1, x0:x1].astype(int) - without[y0:y1, x0:x1].astype(int)).sum(2) > 60
    d = ndimage.binary_closing(d, iterations=2)
    new[y0:y1, x0:x1][d] = with_spoon[y0:y1, x0:x1][d]
    return new

# The padlock comes off when the gate opens (panel round 20: "the lock swings open", and the closed padlock stayed on
# the open leaf). Gemini's edit hung it on the leaf's hasp, so the open-gate sprite is redrawn in code, in game pixels:
# the padlock's body (LOCK_BODY, game pixels on the 480x270 grid, as shown over the room) is lifted off the bars and
# set down on the floor at the leaf's free end (LOCK_FLOOR: its top-left), with a one-pixel shadow under it; the bars
# and the far tunnel behind it are carried up from the same columns just under it (FILL_ROWS, shifted up by FILL_SHIFT:
# the bars are vertical there, so the texture carries on), and the hasp's empty staple stays on the leaf.
LOCK_BODY = (186, 166, 202, 178)     # x0, y0, x1, y1 (exclusive), game pixels
FILL_COLS, FILL_ROWS, FILL_SHIFT = (185, 206), (163, 178), 16
LOCK_FLOOR = (215, 232)

def lock_off_the_hasp(img, X0, Y0):
    """img: the open-gate sprite (4x game pixels, its top-left at (X0, Y0) in the 1920x1080 room)."""
    room = Image.open('backgrounds/chase.webp').convert('RGBA')
    shown = room.crop((X0, Y0, X0 + img.width, Y0 + img.height))
    shown.alpha_composite(img)                                # what the player sees with the leaf open
    s = np.asarray(shown)[2::4, 2::4].copy()                  # game pixels, the sprite's own grid
    a = np.asarray(img)[2::4, 2::4, 3].copy()
    gx, gy = X0 // 4, Y0 // 4
    bx0, by0, bx1, by1 = (v - o for v, o in zip(LOCK_BODY, (gx, gy, gx, gy)))
    body = s[by0:by1, bx0:bx1].copy()
    rgb = body[..., :3].astype(int)
    pale = (rgb[..., 2] > rgb[..., 0] + 15) & (rgb.mean(2) > 110)    # the far tunnel's light between the bars
    fx0, fx1 = FILL_COLS[0] - gx, FILL_COLS[1] - gx
    fy0, fy1 = FILL_ROWS[0] - gy, FILL_ROWS[1] - gy
    s[fy0:fy1, fx0:fx1] = s[fy0 + FILL_SHIFT:fy1 + FILL_SHIFT, fx0:fx1]   # the bars and the light behind, carried up
    a[fy0:fy1, fx0:fx1] = 255
    lx, ly = LOCK_FLOOR[0] - gx, LOCK_FLOOR[1] - gy
    h, w = body.shape[:2]
    for yy in range(h):
        for xx in range(w):
            if not pale[yy, xx]:
                s[ly + yy, lx + xx] = body[yy, xx]; a[ly + yy, lx + xx] = 255
    shadow = np.asarray(room)[2::4, 2::4][gy + ly + h, gx + lx + 1:gx + lx + w - 1, :3].astype(float) * 0.55
    s[ly + h, lx + 1:lx + w - 1, :3] = shadow.astype(np.uint8); a[ly + h, lx + 1:lx + w - 1] = 255
    out = np.dstack([s[..., :3], a]).astype(np.uint8)
    return Image.fromarray(np.repeat(np.repeat(out, 4, 0), 4, 1), 'RGBA')

for name, (room, edit, (x0, y0, x1, y1)) in EDITS.items():
    e, to_game = on_room_grid(room, raw_of(f'backgrounds/edits/{edit}.webp'))
    gx0, gy0 = to_game(x0, y0); gx1, gy1 = to_game(x1, y1)
    gx0, gy0, gx1, gy1 = int(np.floor(gx0)), int(np.floor(gy0)), int(np.ceil(gx1)), int(np.ceil(gy1))
    alpha = np.full(e.shape[:2], 255, np.uint8)
    if name in CHANGED_ONLY:
        base, _ = on_room_grid(room, raw_of(f'backgrounds/raw/{room}_raw.webp'))
        changed = np.abs(e.astype(int) - base.astype(int)).sum(2) > 60
        for bx0, by0, bx1, by1 in CHANGED_ONLY[name]:
            (cx0, cy0), (cx1, cy1) = to_game(bx0, by0), to_game(bx1, by1)
            changed[int(cy0):int(np.ceil(cy1)), int(cx0):int(np.ceil(cx1))] = False
        if name in WHOLE_ABOVE:
            changed = ndimage.binary_dilation(changed, iterations=1)      # the rubble's dark outlines
            # above it, the hole and its broken frame only (panel polish round 1: the whole painted box of wall over
            # the hole sorted in front of Gus at the shelf, and its top edge read as a band): every cell that changed
            # even a little, grown two cells and filled, so the frame's crumbled rim stays whole and the wall is the room's
            top = np.abs(e.astype(int) - base.astype(int)).sum(2) > 90
            top = ndimage.binary_fill_holes(ndimage.binary_dilation(top, iterations=2))
            changed[:WHOLE_ABOVE[name]] = top[:WHOLE_ABOVE[name]]
        if name == 'gate_open':                  # the repainted arch whole: where its shadowed air is near the bars' dark,
            from PIL import ImageDraw             # the closed bars showed through faintly (polish round 5)
            m = Image.new('L', (LOW[0], LOW[1]), 0)
            for area in GATE_FIX_AREAS:
                ImageDraw.Draw(m).polygon([to_game(x, y) for x, y in area], fill=255)
            changed |= ndimage.binary_erosion(np.asarray(m) > 0, iterations=1)
        if name in DILATE:
            changed = ndimage.binary_dilation(changed, iterations=DILATE[name])
        if name in MIN_PIECE:
            lab, k = ndimage.label(changed, np.ones((3, 3)))
            size = ndimage.sum(changed, lab, range(1, k + 1))
            changed = np.isin(lab, 1 + np.flatnonzero(size >= MIN_PIECE[name]))
        if name in ONE_PIECE:                    # the largest piece in the crop, holes filled: no specks of lit room inside it
            inside = np.zeros_like(changed); inside[gy0:gy1, gx0:gx1] = True; changed = changed & inside
            lab, k = ndimage.label(changed, np.ones((3, 3)))
            if k:
                size = ndimage.sum(changed, lab, range(1, k + 1))
                changed = ndimage.binary_fill_holes(lab == 1 + int(np.argmax(size)))
        alpha = changed * 255
    crop = np.dstack([e, alpha])[gy0:gy1, gx0:gx1].astype(np.uint8)
    img = Image.fromarray(np.repeat(np.repeat(crop, 4, 0), 4, 1), 'RGBA')
    X0, Y0, X1, Y1 = gx0 * 4, gy0 * 4, gx1 * 4, gy1 * 4
    # food_slot_open_empty is only an input to build_props.py, so it lives with the other build inputs
    out = f'sprites/source/{name}.png' if name == 'food_slot_open_empty' else f'sprites/{name}.png'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if name == 'gate_open':
        img = lock_off_the_hasp(img, X0, Y0)
    img.save(out)
    print(f'{name}: frame {X1 - X0}x{Y1 - Y0}, scale 0.5, position ({(X0 + X1) / 4:.1f}, {Y1 / 1.5:.1f}), crop at ({X0}, {Y0})')
