#!/usr/bin/env python3
"""As Big as It Looks: every sprite and icon, from Gemini's raw sheets to the game's 480x270 pixel grid.

Each raw sheet is keyed, cut into figures (connected pieces) and READ on a grid whose step makes the figure the size
it is in the game, one value per cell at the cell's centre (advkit.pixgrid; never averaged, never resampled), so one
sprite pixel is one room pixel at `scale: 2.0` (Follow the Water's method).

The size play (ADVENTURE_SCHEMA → Size and perspective) needs Dot and Mr. Little at several sizes. Each smaller size
is read from the SAME raw sheet at a coarser step (2x, 4x, 8x the step), so every size is real pixel art on the
room's grid, never a resampled copy; the sizes' sheets have the same columns, rows and frame order.

    sprites/raw/dot_model.png       front, side and back standing (prompts/dot_model.txt): idle frames
    sprites/raw/dot_side_walk.png   stride, pass, stride with the near arm forward, pass (refs dot_model.png and
                                    ref_pose_guide.png, which scripts/pose_guide.py draws)
    sprites/raw/dot_front_back.png  four toward us, four away (no longer read: Gemini drew them as three-quarter
                                    views that turned frame to frame; the toward and away rows are made from her
                                    standing frames, walk_legs.straight_walk, Dec 20 2026)
    sprites/raw/dot_poses.png       pinch, kneel-reach, whistle, knock (side, facing right), wave, the letter (front)
    sprites/raw/dot_poses2.png      the crawl (two frames), rowing the walnut boat, tumbling, flat on her back,
                                    running with her arms up (side, facing right)
    sprites/raw/little.png          Mr. Little: walking toward us (two), hat to chest, reaching up, holding the kite
    sprites/raw/cast.png            Mrs. Quill (still, coughing, talking), the sheep (asleep, startled, eating),
                                    the kite (flying, crumpled)
    items/raw/items.png             eight icons in two rows of four (prompts/items.txt)

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which build_adventure.py reads):
    sprites/dot_idle[_h192|...|_h12].png      2 columns (still, a breath) x 3 rows (down, right, up); the suffix is
                                               her height in game pixels (96 is size 1): about 3% apart, at least a
                                               pixel, from 192 down to 12 (the fine ladder: she grows smoothly)
    sprites/dot_walk[_h...].png                4 columns (stride, pass, stride, pass) x 3 rows (right, down, up);
                                               down and up are her front and back standing frames walked in code
    sprites/dot_<pose>[_200|_183|...|_12].png  one-frame poses at each size, eighth-octave steps (the suffix is the
                                               size in percent; character sets: set_character)
    sprites/little_walk[...].png               2 columns toward us; little_reach/kite.png at size 1
    sprites/quill*.png, sheep_*.png, kite.png, apple.png, boat.png
    items/<item>.png                           icons on their own grid, drawn 4x
    sprites/dot.json                           frame sizes per size, the pinch hand and Mr. Little's reaching hand
"""
import json, os, sys
import numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(SCN, '..', '..', 'tools')))
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
DOT_H = 96            # Dot standing at size 1, in game pixels (36% of the 270-pixel picture: the front of the lane)
LITTLE_H = 220        # Mr. Little at size 1 (the front of the lane: a giant whose hand reaches the elm's branches)
SCALE = 2.0
OUTLINE = (30, 24, 40)
# file suffix -> size: quarter-octave steps from 1 down to 1/8 (each a fresh read of the raw at that step), so she
# grows and shrinks in small, crisp steps as she walks the deep lane
SIZES = {'': 1.0, **{f'_{round(100 * 2 ** (-i / 4))}': round(2 ** (-i / 4), 4) for i in range(1, 13)}}
# Dot also comes closer than size 1: 1.19, 1.41 and 2 (the mouse village, the giant's path), read finer from the same
# raw sheets. Her model, walk and pose sheets are drawn 190-240 blocks tall, so even size 2 (192 game pixels) is the
# drawing's own pixels. Size 2 used to be her size-1 sheet with every pixel doubled, which three panelists caught
# (round 6: "size 2 is size 1 doubled"). The second pose sheet (the crawl, the boat, the mishaps) is drawn smaller, so
# at size 2 a few of its rows are read twice (not visible at 100%).
# Her poses come in eighth-octave steps (about 9%: 2 down to 1/8), so a pose she strikes where she stands is drawn
# within about 4% of her standing size.
POSE_SIZES = {('' if i == 0 else f'_{round(100 * 2 ** (-i / 8))}'): round(2 ** (-i / 8), 4) for i in range(-8, 25)}


def fine_ladder(base=DOT_H, lo=12, hi=2 * DOT_H, ratio=1.03):
    """The heights (game pixels) she is drawn at while she walks and stands: about 3% apart, never less than one
    pixel (the owner, Dec 17 2026: "a smooth progression of big and small", not jumps of a fifth). Every one is its
    own read of the raw drawing, so walking toward the camera she grows a pixel or a few at a time."""
    up, h = [], base
    while h < hi:
        h = min(hi, max(h + 1, round(h * ratio)))
        up.append(h)
    down, h = [], base
    while h > lo:
        h = max(lo, min(h - 1, round(h / ratio)))
        down.append(h)
    return sorted(up + [base] + down, reverse=True)


# file suffix -> size for the walk and idle sheets: '_h<height>' (the size-1 sheet has none)
FINE_SIZES = {('' if h == DOT_H else f'_h{h}'): round(h / DOT_H, 4) for h in fine_ladder()}


def figures(path, min_px=3000, row_height=None, group=0):
    rgb, mask = S.keyed(path)
    return rgb, S.components(mask, min_px, row_height, group)


def fringe(cell):
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    blue = al & (rgb[..., 2] - rgb[..., :2].max(2) > 70) & (rgb[..., 2] > 150)
    edge = al & ndimage.binary_dilation(~al, iterations=1)
    blue |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 50) & (rgb[..., 2] > 120)
    c[blue, :3] = OUTLINE
    for _ in range(3):                      # a thin navy run comes away a pixel at a time
        c = lone_blue(c)
    return c


def lone_blue(c):
    """The key's last trace: dark-navy pixels the cell read picked up off the blue screen, along an outline or one
    pixel inside a red jacket (the Polish Lead's 200% pass, round 5). A navy pixel with fewer than three navy
    neighbours is not part of her cap, skirt or stockings (those are solid patches): it takes the outline on the
    figure's edge, and the colour of its most common opaque neighbour inside."""
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    navy = al & (rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]) > 28) & (rgb[..., 2] > 50)
    near = ndimage.convolve(navy.astype(int), np.ones((3, 3), int), mode='constant') - navy
    edge = al & ndimage.binary_dilation(~al, iterations=1, border_value=1)
    lone = navy & ((near < 3) | (edge & (near < 4)))
    if not lone.any():
        return c
    out = c.copy()
    H, W = al.shape
    for y, x in zip(*np.nonzero(lone)):
        if edge[y, x]:
            out[y, x, :3] = OUTLINE
            continue
        seen = {}
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if (dy or dx) and 0 <= yy < H and 0 <= xx < W and al[yy, xx] and not navy[yy, xx]:
                    k = tuple(c[yy, xx, :3])
                    seen[k] = seen.get(k, 0) + 1
        if seen:
            out[y, x, :3] = max(seen, key=seen.get)
    return out


_GRIDS = {}


def read(rgb, piece, step):
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    key = (id(rgb), round(step, 6))
    if key not in _GRIDS:                    # the phase fit reads the whole sheet: once per sheet and step
        _GRIDS[key] = P.grid_of(rgb.astype(np.uint8), step)
    g = _GRIDS[key]
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))


def h(piece):
    return piece[0][0].stop - piece[0][0].start


def w(piece):
    return piece[0][1].stop - piece[0][1].start


def breath(cell):
    """A breath: the top half of the figure one pixel lower (the idle's second frame)."""
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, cut = ys[0], ys[0] + int((ys[-1] - ys[0]) * 0.5)
    out = cell.copy()
    out[top + 1:cut + 1] = cell[top:cut]
    out[top] = 0
    return out


def save(cells, name, **kw):
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE, **kw)


meta = {'sizes': {}}

# ── Dot ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
m_rgb, m_p = figures('sprites/raw/dot_model.png', 8000)
assert len(m_p) == 3, f'dot_model: {len(m_p)} figures'
sw_rgb, sw_p = figures('sprites/raw/dot_side_walk.png', 8000)
assert len(sw_p) == 4, f'dot_side_walk: {len(sw_p)} figures'
po_rgb, po_p = figures('sprites/raw/dot_poses.png', 8000, row_height=330)
assert len(po_p) == 6, f'dot_poses: {len(po_p)} figures'
POSES = ['pinch', 'kneel', 'whistle', 'knock', 'wave', 'letter']

step_m = np.median([h(p) for p in m_p]) / DOT_H
step_sw = np.median([h(p) for p in sw_p]) / (DOT_H - 1)      # a stride is a pixel lower than standing
step_po = np.median([h(po_p[4]), h(po_p[5])]) / DOT_H         # the two standing front poses set the size
# the second pose sheet: the crawl through the hedge door (two frames), rowing the walnut boat, and her mishaps
p2_rgb, p2_p = figures('sprites/raw/dot_poses2.png', 2000, row_height=330, group=12)   # group: a flying cap stays hers
assert len(p2_p) == 6, f'dot_poses2: {len(p2_p)} figures'
POSES2 = ['crawl_a', 'crawl_b', 'row', 'fall', 'flat', 'panic']
step_p2 = (h(p2_p[5]) - 25) / DOT_H                            # the runner, cap to shoes (her raised hands are ~25 above)

# The side walk's far-leg half (walk_legs.swap_legs, Halfmoon Ledge's method): Gemini drew the near (lighter navy)
# leg in front on both strides, so at every size the second stride (drawn with the near arm forward) trades the legs'
# colours, the lit leg behind and the shaded one in front, and the second pass its shins (the standing one shaded).
# Each size is a fresh read of the raw sheet, so the swap runs on each read; a size too small to part the legs keeps
# its frames as drawn.
from walk_legs import swap_legs, lum, straight_walk


def stockings(rgb, a):
    """Her navy skirt and stockings (blue well over red and green); the legs start under the skirt (legs_from)."""
    return (rgb[..., 2] > rgb[..., 0] + 15) & (rgb[..., 2] > rgb[..., 1] + 5)


def far_leg_half(stride, pas):
    kw = dict(cloth=stockings, near=lambda rgb: lum(rgb) > 52, legs_from=0.75, boots_from=0.9, feet_cloth=True)
    try:
        return [swap_legs(stride, 'contact', **kw), swap_legs(pas, 'pass', **kw)]
    except ValueError:
        return [stride, pas]


# walking and standing: the fine ladder (the two read together, so a size's idle and walk frames are one size)
meta['fine_sizes'] = {}
for suffix, size in FINE_SIZES.items():
    k = 1 / size
    idle = [read(m_rgb, p, step_m * k) for p in m_p]                     # front, side, back
    idle_cells = [idle[0], breath(idle[0]), idle[1], breath(idle[1]), idle[2], breath(idle[2])]
    walk = [read(sw_rgb, p, step_sw * k) for p in sw_p]
    walk[2:4] = far_leg_half(walk[2], walk[3])
    # toward and away: her own front and back standing frames, walked in code (the back shoe up as the other plants,
    # the swing shoe up as it passes, the hips a row low on each stride, the hands swinging against the legs), so she
    # faces us square and looks exactly as she stands; the drawn three-quarter frames turned and scissored
    walk += straight_walk(idle[0], toward=True) + straight_walk(idle[2], toward=False)
    allc, W, H = S.cells(idle_cells + walk, anchor='feet', pad=1)
    idle_c, walk_c = allc[:6], allc[6:]
    save([idle_c[0:2], idle_c[2:4], idle_c[4:6]], f'dot_idle{suffix}', frame_rate=1.2)
    # walk rows: right (side), down (toward us), up (away); steps land on columns 0 and 2
    save([walk_c[0:4], walk_c[4:8], walk_c[8:12]], f'dot_walk{suffix}', frame_rate=7)
    meta['fine_sizes'][suffix or '_h96'] = {'size': size, 'frame_width': W, 'frame_height': H}

# her poses: the eighth-octave ladder
for suffix, size in POSE_SIZES.items():
    k = 1 / size
    meta['sizes'][suffix or '_100'] = {'size': size}
    for name, p in zip(POSES, po_p):
        cell = read(po_rgb, p, step_po * k)
        (c,), PW, PH = S.cells([cell], anchor='feet', pad=1)
        save([c], f'dot_{name}{suffix}', frame_rate=0)
        if name == 'pinch' and size in (1, 2):
            al = c[..., 3] > 0
            ys, xs = np.nonzero(al[:PH // 2])
            i = np.argmax(xs)
            meta['pinch_hand' + ('_200' if size == 2 else '')] = [int(xs[i]), int(ys[i]), PW, PH]

    p2 = [read(p2_rgb, p, step_p2 * k) for p in p2_p]
    crawl, _, _ = S.cells(p2[:2], anchor='feet', pad=1)
    save([crawl], f'dot_crawl{suffix}', frame_rate=4)               # one row, facing right (left is mirrored)
    for name, cell in zip(POSES2[2:], p2[2:]):
        (c,), _, _ = S.cells([cell], anchor='feet', pad=1)
        save([c], f'dot_{name}{suffix}', frame_rate=0)

# ── Mr. Little ──────────────────────────────────────────────────────────────────────────────────────────────────────
l_rgb, l_p = figures('sprites/raw/little.png', 8000, group=6)
assert len(l_p) == 5, f'little: {len(l_p)} figures'
step_l = np.median([h(l_p[0]), h(l_p[1]), h(l_p[2])]) / LITTLE_H
for suffix, size in SIZES.items():
    fr = [read(l_rgb, p, step_l / size) for p in l_p]
    walk, _, _ = S.cells(fr[:2], anchor='feet', pad=1)
    save(walk, f'little_walk{suffix}', frame_rate=3)
    if size == 1:
        for name, f in zip(['hat', 'reach', 'kite'], fr[2:]):
            (c,), _, _ = S.cells([f], anchor='feet', pad=1)
            if name != 'hat':                                  # drawn, not used: he finds his hat off screen
                save([c], f'little_{name}', frame_rate=0)
            if name == 'reach':
                al = c[..., 3] > 0
                ys, xs = np.nonzero(al)
                meta['little_reach_hand'] = [int(xs[ys == ys.min()].mean()), int(ys.min()), c.shape[1], c.shape[0]]

# ── the cast: Mrs. Quill, the sheep, the kite ───────────────────────────────────────────────────────────────────────
c_rgb, c_p = figures('sprites/raw/cast.png', 2500, row_height=330, group=14)
assert len(c_p) == 8, f'cast: {len(c_p)} figures'
QUILL_H, SHEEP_H, KITE_W = 40, 26, 34
# Mrs. Quill is 40 game pixels tall (a mouse a little taller than her own front door), and at one sheet pixel a game
# pixel her face, glasses, ears and striped apron read as mush (the owner: "way too crunched, not readable as a little
# mouse"). So she alone is read at twice the density: two sheet pixels a game pixel (`scale: 1.0`), still the raw
# drawing's own blocks (it is drawn about 124 blocks tall, read at 80), never averaged or resampled. Her Home Guard
# cousin (the Pinned death) is cut from the same frame, so it shares the density.
QUILL_FINE = 2
step_q = np.median([h(p) for p in c_p[:3]]) / (QUILL_H * QUILL_FINE)
quill = [read(c_rgb, p, step_q) for p in c_p[:3]]
qc, _, _ = S.cells(quill, anchor='feet', pad=2)


def save_fine(cells, name, **kw):
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE / QUILL_FINE, **kw)


save_fine([qc[0], qc[0], qc[0], qc[2], qc[0], qc[0]], 'quill', frame_rate=1.5)
save_fine([qc[1], qc[0], qc[1], qc[1], qc[0]], 'quill_cough', frame_rate=2.5)
step_s = h(c_p[4]) / SHEEP_H                                   # the sheep standing sets its size
for name, p in zip(['sheep_asleep', 'sheep_awake', 'sheep_eat'], (c_p[3], c_p[4], c_p[5])):
    (c,), _, _ = S.cells([read(c_rgb, p, step_s)], anchor='feet', pad=1)
    if name == 'sheep_asleep':                                 # she breathes in her sleep
        save([c, c, breath(c), breath(c)], name, frame_rate=1.6)
    else:
        save([c], name, frame_rate=0)
(kc,), _, _ = S.cells([read(c_rgb, c_p[6], w(c_p[6]) / KITE_W)], anchor='center', pad=1)


def kite_frames(kc):
    """The kite's tail, drawn here: Gemini drew it pale blue with blue bows, so the key took most of it and the read
    left a scribble (the Polish Lead, round 5). The diamond is kept and outlined; below it a string curls down with
    three red and yellow bows; the second frame swings the tail a pixel (the snagged kite stirs in the wind)."""
    k = kc.copy()
    r, g, b, a = [k[..., i].astype(int) for i in range(4)]
    warm = (a > 0) & (r > 150) & (b < 120)                      # the red and yellow sail
    rows = np.nonzero(warm.any(1))[0]
    top, bottom = rows[0], rows[-1]
    k[bottom + 1:] = 0                                           # the old tail goes
    k[(a > 0) & ~warm & (np.arange(k.shape[0])[:, None] > bottom)] = 0
    sail = k[..., 3] > 0
    ring = ndimage.binary_dilation(sail) & ~sail                 # a dark outline round the whole sail
    k[ring] = (*OUTLINE, 255)
    tip_x = int(np.nonzero(warm[bottom])[0].mean())
    STRING, RED, YEL = (70, 52, 40, 255), (210, 50, 40, 255), (240, 200, 50, 255)

    def tail(sway):
        t = k.copy()
        pts, bows = [], []
        for i in range(t.shape[0] - bottom - 2):
            y = bottom + 2 + i
            x = tip_x + int(round(i * 0.55 + 2.2 * np.sin(i / 3.2) + sway * i / 12))
            if 0 <= x < t.shape[1]:
                pts.append((y, x))
        for y, x in pts:
            t[y, x] = STRING
        for j, (y, x) in enumerate(pts[3::5][:3]):
            for dy, dx in ((0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < t.shape[0] and 0 <= xx < t.shape[1]:
                    t[yy, xx] = RED if j % 2 == 0 else YEL
        return t
    return tail(0), tail(1)


ka, kb = kite_frames(kc)
save([ka, ka, kb, ka, kb, kb], 'kite', frame_rate=2.5)

# ── small life drawn in code: a cabbage white butterfly and a bumble bee, two frames each, a few game pixels ──────
def critter(rows, colours):
    out = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                out[y, x] = (*colours[ch], 255)
    return out


WHITE = {'w': (246, 244, 228), 'k': (40, 36, 40), 'g': (196, 200, 170)}
fly_open = critter(['w.w', 'wkw', '.k.'], WHITE)
fly_shut = critter(['.w.', '.k.', '.k.'], {**WHITE, 'w': (220, 220, 200)})
save([fly_open, fly_shut, fly_open, fly_shut, fly_open, fly_open], 'butterfly', frame_rate=6)
BEE = {'y': (236, 190, 40), 'k': (36, 30, 26), 'w': (230, 236, 250)}
bee_a = critter(['.w.', 'yky', '.k.'], BEE)
bee_b = critter(['w.w', 'yky', '.k.'], BEE)
save([bee_a, bee_b], 'bee', frame_rate=8)
# the mice's posting mark on the giant's path: a chalk cross, flattened by the path's perspective, and an arrow up at
# the letterbox (the mice post here: from this one spot the letterbox looks mouse-sized)
CHALK = {'w': (252, 252, 244), 'g': (214, 214, 204)}
chalk = critter([
    '.............w.............',
    '............www............',
    '...........wwwww...........',
    '..........ww.w.ww..........',
    '.............w.............',
    '.............w.............',
    '.............g.............',
    '...........................',
    'wwww...................wwww',
    '...wwww.............wwww...',
    '......wwww.......wwww......',
    '.........wwww.wwww.........',
    '............wwww...........',
    '.........wwww.wwww.........',
    '......wwww.......wwww......',
    '...wwww.............wwww...',
    'wwww...................wwww',
], CHALK)
save([chalk], 'chalk_mark', frame_rate=0)
# the letter, a few game pixels, sliding from her fingers into the slot
LETTER = {'c': (240, 232, 206), 'o': (120, 100, 80), 'r': (200, 40, 40)}
save([critter(['ooooooo', 'occccco', 'occrcco', 'ooooooo'], LETTER)], 'letter_slip', frame_rate=0)

# the Under-Hedge Home Guard (the Pinned death): Mrs. Quill's still frame recoloured into a guard mouse, a thimble
# for a helmet, a khaki tunic and a sewing pin carried upright; two frames, the pin bobbing as they march
def home_guard():
    q = qc[0].copy()
    r, g, b, a = [q[..., i].astype(int) for i in range(4)]
    on = a > 0
    purple = on & (b > g + 25) & (r > g + 10)
    pale = on & (r > 170) & (g > 170) & (b > 170)
    blue = on & (b > r + 30) & (b > 120) & ~purple
    F = QUILL_FINE                                          # her sheet pixels per game pixel
    top = np.zeros_like(on); top[:9 * F] = True
    q[purple] = (*[118, 128, 72], 255)
    q[blue & ~top] = (*[150, 150, 96], 255)
    q[pale & ~top] = (*[188, 180, 132], 255)
    q[(pale | blue) & top] = (*[176, 180, 188], 255)       # the thimble
    x = int(np.nonzero(on.any(0))[0].max()) - F + 1           # the pin, one game pixel wide, held at her right side
    frames = []
    for lift in (0, 2 * F):
        f = q.copy()
        f[4 * F - lift:33 * F - lift, x:x + F] = (200, 204, 212, 255)
        f[2 * F - lift:4 * F - lift, x:x + F] = (200, 40, 40, 255)       # the pin's head
        frames.append(f)
    return frames
save_fine(home_guard(), 'home_guard', frame_rate=4)

# ── items ───────────────────────────────────────────────────────────────────────────────────────────────────────────
ITEMS = ['letter', 'pencil', 'apple', 'acorn', 'acorn_cap', 'walnut_shell', 'walnut_boat', 'badge']
i_rgb, i_mask = S.keyed('items/raw/items.png')
i_p = S.components(i_mask, 2500, row_height=360, group=6)
assert len(i_p) == 8, f'items: {len(i_p)} figures'
ICON = 30
for name, p in zip(ITEMS, i_p):
    if name == 'badge':                                        # drawn, not used
        continue
    big = max(h(p), w(p))
    cell = read(i_rgb, p, big / ICON)
    sq = np.zeros((ICON + 2, ICON + 2, 4), np.uint8)
    S.paste(sq, cell, (ICON + 2 - cell.shape[1]) // 2, (ICON + 2 - cell.shape[0]) // 2)
    S.save(P.upscale(sq, 4), f'items/{name}.png')
    if name in ('apple', 'walnut_boat'):
        # the world's own: the apple in the far tree (a few pixels) and the boat at the brook
        px = {'apple': 6, 'walnut_boat': 16}[name]
        (c,), _, _ = S.cells([read(i_rgb, p, big / px)], anchor='feet', pad=0)
        save([c], {'apple': 'apple', 'walnut_boat': 'boat'}[name], frame_rate=0)

# ── the chimney with its acorn gone: a patch of the village's own pixels, the acorn painted out by its neighbours ──
from PIL import Image as _Im
low = np.array(_Im.open('backgrounds/source/village_low.png').convert('RGBA'))
X0, Y0, X1, Y1 = 328, 64, 349, 84                              # the chimney top in the 480x270 room (rim row 84 kept)
patch = low[Y0:Y1, X0:X1].copy()
rgb = patch[..., :3].astype(int)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
leaf = g > r + 15
rim = (abs(r - b) < 25) & (r > 90)
acorn = ~leaf & ~rim
acorn[:, :331 - X0] = False                                    # left of the acorn: the branch, kept
acorn[:, 347 - X0:] = False
acorn[:69 - Y0 - 3] = False
for y in range(patch.shape[0]):
    xs = [x for x in range(patch.shape[1]) if not acorn[y, x]]
    for x in range(patch.shape[1]):
        if acorn[y, x] and xs:
            nx = min(xs, key=lambda q: abs(q - x))
            patch[y, x] = patch[y, nx]
patch[82 - Y0, 333 - X0:344 - X0, :3] = (10, 4, 6)             # the chimney's open mouth
patch[83 - Y0, 335 - X0:343 - X0, :3] = (4, 0, 2)
save([patch], 'chimney_clear', frame_rate=0)

# the smoke the painting puts over the chimney is the chimney DRAWING, so while the acorn still stops it a patch of
# the canopy covers it (the Polish Lead, round 5: smoke rising over a corked chimney); with the acorn out the painted
# plume shows again, and the particles rise with it
PX0, PY0, PX1, PY1 = 336, 27, 390, 72
plume = low[PY0:PY1, PX0:PX1].copy()
prgb = plume[..., :3].astype(int)
grey = (abs(prgb[..., 0] - prgb[..., 1]) < 26) & (abs(prgb[..., 1] - prgb[..., 2]) < 26) & (prgb.sum(2) > 300)
grey = ndimage.binary_dilation(grey, iterations=1) & (prgb[..., 1] <= prgb[..., 0] + 40) | grey
for y in range(plume.shape[0]):
    xs = [x for x in range(plume.shape[1]) if not grey[y, x]]
    for x in range(plume.shape[1]):
        if grey[y, x] and xs:
            plume[y, x] = plume[y, min(xs, key=lambda q: abs(q - x))]
plume[~grey] = 0                                               # only the puffs are covered; the rest shows the room
save([plume], 'plume_cover', frame_rate=0)
assert PX0 + PX1 == 726 and PY1 == 72, 'build_adventure.py anchors plume_cover at (726, 192)'
assert (X0 + X1) == 677 and Y1 == 84, 'build_adventure.py anchors chimney_clear at (677, 224)'

json.dump(meta, open('sprites/dot.json', 'w'), indent=2)
open('sprites/dot.json', 'a').write('\n')
print(json.dumps(meta))
