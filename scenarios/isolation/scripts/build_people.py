#!/usr/bin/env python3
"""The other people, from the owner's Gemini sheets (art Steps 23 and 24).

sprites/preacher.png      Preacher in the next yard cage, hands on the fence: a baked idle loop (still, nod, cough, smile)
sprites/face_shoes.png    the faces seen through the cell door's slit window, Sierra style: only what the painted slit
sprites/face_dunleavy.png  shows (4 x 37 game pixels): a sliver of face, an eye and the bridge of the nose, drawn on the
sprites/face_kroll.png     room's game-pixel grid in the room's own colours and masked exactly to the painted glass
sprites/face_kroll_night.png  Kroll's night round: his sliver in the dark, the flashlight flaring in the slit
portraits/<who>.png       the talking heads shown beside their lines (message.portrait, show_dialogue.portrait):
                           cut from the same sheet, 60 game pixels tall, set in the dark tier, 24 colours
Run from the scenario folder, after scripts/build_backgrounds.py.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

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
        out.append((sl[1].start, rgba))
    return [f for _, f in sorted(out, key=lambda t: t[0])]

def shrink(rgba, k):
    h, w = rgba.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    rgb = np.asarray(Image.fromarray(rgba[..., :3]).resize(size, Image.BOX))
    al = np.asarray(Image.fromarray(rgba[..., 3]).resize(size, Image.BOX)) >= 160
    tint = rgb[..., 2].astype(int) - np.maximum(rgb[..., 0], rgb[..., 1]) > 25        # blue-screen fringe
    al = al & ~tint
    return np.dstack([rgb, al * 255]).astype(np.uint8)

def save_quantized(img, path, colours=32):
    q = np.asarray(Image.fromarray(img[..., :3]).quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB'))
    Image.fromarray(np.dstack([q, img[..., 3]]).astype(np.uint8), 'RGBA').save(path)

# ── Preacher: 92 game pixels tall, feet on one line ──
pf = keyed_frames('sprites/raw/preacher_raw.webp')
k = 74 / max(f.shape[0] for f in pf)     # 74 game px, drawn at 2.5 like everyone (it was 92 px at 2.0: finer pixels than the room's)
pf = [shrink(f, k) for f in pf]
W, H = max(f.shape[1] for f in pf) + 4, max(f.shape[0] for f in pf) + 2
def cell(f):
    c = np.zeros((H, W, 4), np.uint8)
    x0 = (W - f.shape[1]) // 2
    c[H - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return c
LOOP = [0, 0, 0, 1, 0, 0, 0, 2, 2, 0, 0, 3, 3]
save_quantized(np.concatenate([cell(pf[i]) for i in LOOP], axis=1), 'sprites/preacher.png')
print(f'preacher: frame {W}x{H}, {len(LOOP)} columns')

# ── Faces at the door: a sliver in the painted slit, and a talking head for the conversation ──
a = np.asarray(Image.open('sprites/raw/faces_raw.webp').convert('RGB')).astype(int)
COLS = [(129, 397), (408, 683), (693, 968), (978, 1247)]       # neutral, talking, glance, frown
ROWS = {'shoes': (3, 250), 'dunleavy': (262, 509), 'kroll': (518, 768)}
LOOPS = {'shoes': [0, 0, 0, 1, 0, 0, 2, 0, 0, 1], 'dunleavy': [0, 0, 0, 2, 0, 0, 3, 0], 'kroll': [0, 0, 3, 0, 0, 2, 0, 0]}
# The painted slit in game pixels (found in the paintings: the pale glass between the dark frame lines)
SLIT = {'day': ('backgrounds/cell_day.webp', 332, 49, 4, 37, 135), 'night': ('backgrounds/cell_night.webp', 335, 49, 4, 37, 88)}
HEAD = 15                                                      # game px from the top of the hair to the chin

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

def native(path):
    """A room painting at its game-pixel size (the files are drawn 5x)."""
    return np.asarray(Image.open(path).convert('RGB').resize((384, 216), Image.NEAREST)).astype(int)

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

def sliver(tile, when, who):
    """What the slit shows of a face: the head scaled to HEAD game px, the 4 columns from the near eye to the bridge
    of the nose, eyes a third of the way down the glass, in the room's own colours, a little greener behind the glass."""
    path, gx, gy, gw, gh, bright = SLIT[when]
    room = native(path)
    glass = room[gy:gy + gh, gx:gx + gw]
    mask = glass.sum(-1) / 3 >= bright                     # only the painted glass, never its frame
    p = person(tile)
    top, chin, cx = head_box(p)
    k = HEAD / (chin - top)
    size = (max(1, round(p.shape[1] * k)), max(1, round(p.shape[0] * k)))
    rgb = np.asarray(Image.fromarray(p[..., :3].astype(np.uint8)).resize(size, Image.BOX)).astype(float)
    al = np.asarray(Image.fromarray(p[..., 3]).resize(size, Image.BOX)) >= 128
    cx_s, top_s = cx * k, top * k
    eye_y = top_s + 0.42 * HEAD                            # the eyes, about 40% down the head
    x0 = int(round(cx_s - 3))                              # near eye ... bridge of the nose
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
    yb = ys[-1] - [9, 7, 8, 9, 10, 8, 7, 9][i % 8]
    for dy, dx, c in ((0, 1, 0), (0, 2, 0), (-1, 1, 1), (1, 2, 1), (1, 1, 1), (-1, 2, 2), (2, 1, 2), (0, 0, 2), (0, 3, 1)):
        y = yb + dy
        if 0 <= y < f.shape[0] and m[y, dx]:
            f[y, dx, :3] = flare[c]
    if i % 3 == 1:                                         # a glint off his glasses higher up
        y = ys[0] + 8
        if m[y, 1]: f[y, 1, :3] = (240, 240, 220)
    return f

for who, (y0, y1) in ROWS.items():
    for when in (('day', 'night') if who == 'kroll' else ('day',)):
        frames = [sliver(a[y0:y1, x0:x1], when, who) for x0, x1 in COLS]
        seq = [frames[i] for i in LOOPS[who]]
        if when == 'night':
            seq = [torch(f, i) for i, f in enumerate(seq)]
        name = f'face_{who}' + ('_night' if when == 'night' else '')
        sheet = np.concatenate(seq, axis=1)
        Image.fromarray(sheet, 'RGBA').save(f'sprites/{name}.png')
        print(f'{name}: frame {sheet.shape[1] // len(seq)}x{sheet.shape[0]}, {len(seq)} columns')

# ── Talking heads: 60 game px tall, set against the dark tier, 24 colours ──
import os
os.makedirs('portraits', exist_ok=True)
PH = 60
def portrait(tile, night=False):
    p = person(tile)
    h, w = p.shape[:2]
    k = PH / h
    size = (round(w * k), PH)
    rgb = np.asarray(Image.fromarray(p[..., :3].astype(np.uint8)).resize(size, Image.BOX)).astype(float)
    al = (np.asarray(Image.fromarray(p[..., 3]).resize(size, Image.BOX)) >= 128)[..., None]
    yy = np.linspace(0, 1, PH)[:, None, None]
    back = (np.array([70, 84, 72]) * (1 - yy) + np.array([34, 40, 36]) * yy) if not night else (np.array([22, 28, 44]) * (1 - yy) + np.array([10, 13, 22]) * yy)
    back = np.broadcast_to(back, rgb.shape).astype(float)
    bars = (np.arange(size[0]) % 14 == 6)[None, :, None]              # the tier's bars behind them
    back = np.where(bars, back * 0.55, back)
    if night:                                                          # lit from below by the torch, one side hot
        gx = np.linspace(1.15, 0.45, size[0])[None, :, None]
        gy = np.linspace(0.55, 1.05, PH)[:, None, None]
        rgb = rgb * gx * gy * np.array([1.0, 0.95, 0.82])
    out = np.where(al, rgb, back)
    q = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).quantize(colors=24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    return q

PORTRAIT_COL = {'shoes': 0, 'dunleavy': 0, 'kroll': 3}             # Kroll never smiles
for who, (y0, y1) in ROWS.items():
    x0, x1 = COLS[PORTRAIT_COL[who]]
    for night in ((False, True) if who == 'kroll' else (False,)):
        name = who + ('_night' if night else '')
        portrait(a[y0:y1, x0:x1], night).save(f'portraits/{name}.png')
        print(f'portraits/{name}.png: {Image.open(f"portraits/{name}.png").size}')
