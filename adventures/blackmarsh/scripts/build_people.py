#!/usr/bin/env python3
"""The other people, from the owner's Gemini sheets (art Steps 23 and 24).

sprites/preacher.png      Preacher in the next yard cage, hands on the fence: a baked idle loop (still, nod, cough, smile)
sprites/face_shoes.png    the faces seen through the cell door's slit window, Sierra style: only what the painted slit
sprites/face_dunleavy.png  shows (5 x 47 game pixels): a sliver of face, an eye and the bridge of the nose, in the
sprites/face_kroll.png     room's own colours and masked exactly to the painted glass; read at two sheet pixels a game
                           pixel since round 21 (10 x 94, drawn at scale 1.0), so a face reads in the slit
sprites/face_kroll_night.png  Kroll's night round: his sliver in the dark, the flashlight flaring in the slit
portraits/<who>.png       the talking heads shown beside their lines (message.portrait, show_dialogue.portrait):
                           cut from the same sheet at its own resolution (one cell per pixel), set in the dark tier
Gemini's sheets are already pixel art: every picture is read on its own grid (advkit.pixgrid), one cell's centre
per pixel, in its own colours. Never averaged onto a grid that doesn't line up (that made everything blurry).
Run from the adventure folder, after scripts/build_backgrounds.py.
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, cells, sample

def keyed_frames(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    lab, n = ndimage.label(~blue)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        if m.sum() < 3000:
            continue
        rgba = np.zeros(m.shape + (4,), np.uint8)
        rgba[..., :3] = a[sl]; rgba[..., 3] = m * 255          # no hole filling: the chain-link's holes stay see-through
        out.append((sl[1].start, (rgba, (sl[0].start, sl[1].start))))
    return a, [f for _, f in sorted(out, key=lambda t: t[0])]

def shrink(rgba, a, k, at):
    """rgba (cut from sheet a at at=(y, x)) read on the sheet's grid at k pixels per raw px: one cell's centre each."""
    out = cells(rgba, grid_of(a.astype(np.uint8), 1 / k), at)
    tint = out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 25        # blue-screen fringe
    out[tint] = 0
    return out

# ── Preacher: 106 game pixels tall (Gus is 120), feet on one line, drawn at 2.0 like everyone ──
PREACHER_H = 106
sheet, pf = keyed_frames('sprites/raw/preacher_raw.webp')
k = PREACHER_H / max(f.shape[0] for f, _ in pf)
pf = [shrink(f, sheet, k, at) for f, at in pf]
W, H = max(f.shape[1] for f in pf) + 4, max(f.shape[0] for f in pf) + 2
def cell(f):
    c = np.zeros((H, W, 4), np.uint8)
    x0 = (W - f.shape[1]) // 2
    c[H - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return c
LOOP = [0, 0, 0, 1, 0, 0, 0, 2, 2, 0, 0, 3, 3]
# He stands in the NEXT cage, behind the yard's right-hand fence: the painted chain-link is copied back over him (like
# Dunleavy behind the gate, build_props.py), so the mesh's wires cross his whole body, not only his hands. His feet sit
# a few pixels above the fence's base line (the dark diagonal, about y = 218 + 0.8 (x - 418) in game px), which is what
# puts him on the far side of it. The adventure places the sprite's bottom-centre at PREACHER_FEET (x 2, y 8/3: units).
PREACHER_FEET = (440, 220)                     # game px
# His head stays readable (the bright wires once made his face, beard and glasses a lattice): the top HEAD_BOX game px
# of each frame (hair to chin) are left clear, like Dunleavy's face behind the gate. Drawing the wires there at the
# fence's darker value was tried (Dec 8 2026) and still hid his eyes and glasses at 22 px a head.
HEAD_BOX = 22
def fence_over(frames):
    yard = np.asarray(Image.open('backgrounds/yard.webp').convert('RGB'))[2::4, 2::4]
    x0, y0 = PREACHER_FEET[0] - W // 2, PREACHER_FEET[1] - H
    bg = yard[y0:y0 + H, x0:x0 + W].astype(int)
    lum = bg.sum(2)
    smooth = ndimage.median_filter(lum, size=5)
    side = np.broadcast_to(np.arange(W)[None, :] + x0 > 401, lum.shape)   # right of the corner post: the side fence only
    wire = ((lum - smooth) > 70) & side                # the wires' bright highlights only (their dark outlines would bury him)
    out = []
    for f in frames:
        c = f.copy()
        him = c[..., 3] > 0
        top = int(np.nonzero(him.any(1))[0].min())
        head = np.zeros_like(him); head[top:top + HEAD_BOX] = True
        c[him & wire & ~head, :3] = bg[him & wire & ~head]
        out.append(c)
    return out
cells_ = fence_over([cell(pf[i]) for i in range(len(pf))])
Image.fromarray(np.concatenate([cells_[i] for i in LOOP], axis=1), 'RGBA').save('sprites/preacher.png')
print(f'preacher: frame {W}x{H}, {len(LOOP)} columns, feet at game px {PREACHER_FEET} '
      f'(units {(PREACHER_FEET[0] - W // 2) * 2 + W}, {PREACHER_FEET[1] * 720 / 270:.1f})')

# ── Faces at the door: a sliver in the painted slit, and a talking head for the conversation ──
COLS = [(129, 397), (408, 683), (693, 968), (978, 1247)]       # neutral, talking, glance, frown
ROWS = {'shoes': (3, 250), 'dunleavy': (262, 509), 'kroll': (518, 768)}
LOOPS = {'shoes': [0, 0, 0, 1, 0, 0, 2, 0, 0, 1], 'dunleavy': [0, 0, 0, 2, 0, 0, 3, 0], 'kroll': [0, 0, 3, 0, 0, 2, 0, 0]}
# The painted slit in game pixels (found in the paintings: the pale glass between the dark frame lines)
SLIT = {'day': ('backgrounds/cell_day.webp', 415, 61, 5, 47, 135), 'night': ('backgrounds/cell_night.webp', 417, 61, 5, 47, 88)}
HEAD = 19                                                      # game px from the top of the hair to the chin

def person(tile):
    """The person's RGBA: everything not connected to the tile's edge through backdrop-coloured pixels."""
    t = tile[4:-3, 4:-4]                                  # off the blue separators
    hh = int(t.shape[0] * 0.55)                           # backdrop samples: the top and the upper sides only
    edge = np.concatenate([t[:8].reshape(-1, 3), t[:hh, :8].reshape(-1, 3), t[:hh, -8:].reshape(-1, 3)])
    q, cnt = np.unique((edge // 16) * 16 + 8, axis=0, return_counts=True)
    seeds = q[cnt >= 25]                                  # the flat wall colours, not stray outline pixels
    d = np.min([np.abs(t - c).sum(-1) for c in seeds], axis=0)
    blue = (t[..., 2] > 140) & (t[..., 2] - t[..., 0] > 90) & (t[..., 2] - t[..., 1] > 90)
    back = (d < 40) | blue
    lab, _ = ndimage.label(back)
    border = np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    fg = ndimage.binary_opening(~bg, iterations=1)
    fg = ndimage.binary_fill_holes(fg)
    big, n = ndimage.label(fg)
    if n > 1:                                             # drop specks, keep the head and the shirt pieces
        sizes = ndimage.sum(fg, big, range(1, n + 1)); fg = np.isin(big, 1 + np.where(sizes >= 300)[0])
    for y in range(int(t.shape[0] * 0.72), t.shape[0]):   # the shoulders: solid from side to side (no backdrop bites)
        xs_ = np.where(fg[y])[0]
        if len(xs_): fg[y, xs_[0]:xs_[-1] + 1] = True
    return np.dstack([t, fg * 255]).astype(np.uint8)

def native(path, d=1):
    """A room painting at its game-pixel size (480x270: the files are drawn 4x, so each 4x4 block's centre), or at d
    sheet pixels a game pixel (d=2: each game pixel as d x d of its own colour, so the glass stays on the room's grid)."""
    g = np.asarray(Image.open(path).convert('RGB'))[2::4, 2::4].astype(int)
    return np.repeat(np.repeat(g, d, 0), d, 1)

FACES = 'sprites/raw/faces_raw.webp'
a = np.asarray(Image.open(FACES).convert('RGB')).astype(int)

def nearest(rgb, pal):
    d = ((rgb[..., None, :] - pal[None, None]) ** 2).sum(-1)
    return pal[d.argmin(-1)]

def head_box(p):
    """Rows and centre column of the head (the top 60% of the figure)."""
    al = p[..., 3] > 0
    rows = np.where(al.any(1))[0]
    top = rows[0]
    chin = top + int(0.62 * (rows[-1] - top))
    band = al[top:chin]
    cx = (band * np.arange(al.shape[1])).sum() / band.sum()
    return top, chin, cx

def sliver(tile, at, when, who, d=1):
    """What the slit shows of a face: the head scaled to HEAD game px, the 4 columns from the near eye to the bridge
    of the nose, eyes a third of the way down the glass, in the room's own colours, a little greener behind the glass.
    d: sheet pixels a game pixel. The day faces are read at d=2 (the panel's round 21: at one pixel a game pixel the
    slit held an eye and a smear; at twice the density a face reads, like As Big's Mrs. Quill: metadata.lint.fine_sprites)."""
    path, gx, gy, gw, gh, bright = SLIT[when]
    gx, gy, gw, gh = gx * d, gy * d, gw * d, gh * d
    room = native(path, d)
    glass = room[gy:gy + gh, gx:gx + gw]
    mask = glass.sum(-1) / 3 >= bright                     # only the painted glass, never its frame
    p = person(tile)
    top, chin, cx = head_box(p)
    k = HEAD * d / (chin - top)
    small = cells(p, grid_of(a.astype(np.uint8), 1 / k), (at[0] + 4, at[1] + 4))   # person() trims 4 px off the tile
    rgb, al = small[..., :3].astype(float), small[..., 3] > 0
    size = (small.shape[1], small.shape[0])
    cx_s, top_s = cx * k, top * k
    eye_y = top_s + 0.42 * HEAD * d                        # the eyes, about 40% down the head
    x0 = int(round(cx_s - 4 * d))                          # near eye ... bridge of the nose
    y0 = int(round(eye_y - gh * 0.30))                     # eyes about 30% down the glass
    out = glass.astype(float).copy()
    face = np.zeros((gh, gw), bool)
    pal = np.unique(room.reshape(-1, 3), axis=0)
    for yy in range(gh):
        for xx in range(gw):
            sy, sx = y0 + yy, x0 + xx
            inside = 0 <= sy < size[1] and 0 <= sx < size[0]
            shirt = sy >= size[1] and 0 <= sx < size[0]      # below the tile: the shirt carries on (its colour at the shoulder)
            if inside or shirt:
                c = rgb[-1, int(size[0] * 0.2)] if shirt else rgb[sy, sx]
            if shirt or (inside and al[sy, sx]):
                if when == 'night':                        # in the dark, lit hard from below by his own torch
                    c = c * (0.35 + 0.45 * yy / gh)
                out[yy, xx] = 0.85 * c + 0.15 * glass[yy, xx]
                face[yy, xx] = True
    # the room's colours for the glass, plus a few of the face's own (skin, eye, hair): the room has no skin tones
    own = Image.fromarray(np.clip(out[face], 0, 255).astype(np.uint8)[None]).quantize(colors=6, method=Image.Quantize.MEDIANCUT,
                                                                                         dither=Image.Dither.NONE)
    own = np.asarray(own.getpalette()[:18], int).reshape(-1, 3) if face.any() else np.zeros((0, 3), int)
    q = out.copy()
    q[~face] = glass[~face]
    q[face] = nearest(out[face][None], own)[0] if len(own) else q[face]
    rgba = np.zeros((gh, gw, 4), np.uint8)
    rgba[..., :3] = q
    rgba[..., 3] = mask * 255
    return rgba

def torch(fr, i):
    """Kroll's flashlight flaring in the bottom of the slit (it wavers from frame to frame)."""
    f = fr.copy()
    m = f[..., 3] > 0
    ys = np.where(m.any(1))[0]
    flare = [(255, 247, 214), (255, 226, 150), (210, 180, 110)]
    yb = ys[-1] - [11, 9, 10, 11, 12, 10, 9, 11][i % 8]
    for dy, dx, c in ((0, 2, 0), (0, 3, 0), (-1, 2, 1), (1, 3, 1), (1, 2, 1), (-1, 3, 2), (2, 2, 2), (0, 1, 2), (0, 4, 1), (1, 1, 2)):
        y = yb + dy
        if 0 <= y < f.shape[0] and m[y, dx]:
            f[y, dx, :3] = flare[c]
    if i % 3 == 1:                                         # a glint off his glasses higher up
        y = ys[0] + 10
        if m[y, 2]: f[y, 2, :3] = (240, 240, 220)
    return f

FACE_DENSITY = {'day': 2, 'night': 1}   # Kroll's night sliver stays at the grid: its torch flare is drawn on it
for who, (y0, y1) in ROWS.items():
    for when in (('day', 'night') if who == 'kroll' else ('day',)):
        frames = [sliver(a[y0:y1, x0:x1], (y0, x0), when, who, FACE_DENSITY[when]) for x0, x1 in COLS]
        seq = [frames[i] for i in LOOPS[who]]
        if when == 'night':
            seq = [torch(f, i) for i, f in enumerate(seq)]
        name = f'face_{who}' + ('_night' if when == 'night' else '')
        sheet = np.concatenate(seq, axis=1)
        Image.fromarray(sheet, 'RGBA').save(f'sprites/{name}.png')
        print(f'{name}: frame {sheet.shape[1] // len(seq)}x{sheet.shape[0]}, {len(seq)} columns')

# ── Talking heads: the sheet's own pixels (one cell each, read at its centre), set against the dark tier ──
import os
os.makedirs('portraits', exist_ok=True)
FACE_GRID = grid_of(a.astype(np.uint8))                        # the sheet's own cell size (about 2.69 raw px)
def portrait(tile, at, night=False):
    p = person(tile)
    small = cells(p, FACE_GRID, (at[0] + 4, at[1] + 4))
    blue = small[..., 2].astype(int) - np.maximum(small[..., 0], small[..., 1]) > 40       # the sheet's blue separators
    rgb, al = small[..., :3].astype(float), ((small[..., 3] > 0) & ~blue)[..., None]
    PH, size = small.shape[0], (small.shape[1], small.shape[0])
    yy = np.linspace(0, 1, PH)[:, None, None]
    back = (np.array([70, 84, 72]) * (1 - yy) + np.array([34, 40, 36]) * yy) if not night else (np.array([22, 28, 44]) * (1 - yy) + np.array([10, 13, 22]) * yy)
    back = np.broadcast_to(back, rgb.shape).astype(float)
    bars = (np.arange(size[0]) % 20 == 8)[None, :, None]              # the tier's bars behind them
    back = np.where(bars, back * 0.55, back)
    if night:                                                          # lit from below by the torch, one side hot
        gx = np.linspace(1.15, 0.45, size[0])[None, :, None]
        gy = np.linspace(0.55, 1.05, PH)[:, None, None]
        rgb = rgb * gx * gy * np.array([1.0, 0.95, 0.82])
    out = np.where(al, rgb, back)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

PORTRAIT_COL = {'shoes': 0, 'dunleavy': 0, 'kroll': 3}             # Kroll never smiles
for who, (y0, y1) in ROWS.items():
    x0, x1 = COLS[PORTRAIT_COL[who]]
    for night in ((False, True) if who == 'kroll' else (False,)):
        name = who + ('_night' if night else '')
        portrait(a[y0:y1, x0:x1], (y0, x0), night).save(f'portraits/{name}.png')
        print(f'portraits/{name}.png: {Image.open(f"portraits/{name}.png").size}')

# ── Preacher's talking head: his own portrait sheet (six takes; the second is whole and smiling), read on its own grid ──
pr = np.asarray(Image.open('sprites/raw/preacher_portraits_raw.webp').convert('RGB'))
PX0, PY0, PX1, PY1 = 155, 0, 511, 330          # the second take, head and collar (the first is cut off, the fifth's hair warps)
psx, psy, pox, poy = grid_of(pr)
pcrop = pr[PY0:PY1, PX0:PX1]
Image.fromarray(sample(pcrop, psx, psy, (pox - PX0) % psx, (poy - PY0) % psy)).save('portraits/preacher.png')
print(f'portraits/preacher.png: {Image.open("portraits/preacher.png").size}')

# ── Ruiz's talking head: the owner's portrait (portraits/raw/ruiz_raw.webp), painted on its own dark tier with bars, read
# on its own grid. Its cells are about 11.2 raw px (the detector's 5.59 is the half-cell harmonic), so it is read one cell
# per pixel at 2 x 5.59: 96 x 89, the size of Shoes's and Dunleavy's. Its background is kept as painted.
rz = np.asarray(Image.open('portraits/raw/ruiz_raw.webp').convert('RGB'))
rsx, rsy, rox, roy = grid_of(rz, 2 * grid_of(rz)[0])
Image.fromarray(sample(rz, rsx, rsy, rox, roy)).save('portraits/ruiz.png')
print(f'portraits/ruiz.png: {Image.open("portraits/ruiz.png").size}')
