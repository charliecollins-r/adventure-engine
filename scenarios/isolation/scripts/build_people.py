#!/usr/bin/env python3
"""The other people, from the owner's Gemini sheets (art Steps 23 and 24).

sprites/preacher.png      Preacher in the next yard cage, hands on the fence: a baked idle loop (still, nod, cough, smile)
sprites/face_shoes.png    the faces seen through the cell door's narrow wired-glass window, one sheet each:
sprites/face_dunleavy.png  a slice of the face the size of the window, blended with the painted glass
sprites/face_kroll.png
sprites/face_kroll_night.png  Kroll's night round: the same face in the dark, his flashlight blazing beside it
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
k = 92 / max(f.shape[0] for f in pf)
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

# ── Faces: each person keyed off Gemini's flat backdrop, set head and collar in a dark tier behind wired glass ──
# The window is narrow (34 x 119 screen px at scale 1), so it shows a slice: the head about 85% of the old
# edge-to-edge size, low in the glass with the neck and collar below and dark corridor above, under a dark blue-grey
# glass tint and the wire grid. Kroll also has a night sheet: the tier dark and his flashlight blazing beside his face.
a = np.asarray(Image.open('sprites/raw/faces_raw.webp').convert('RGB')).astype(int)
COLS = [(129, 397), (408, 683), (693, 968), (978, 1247)]
ROWS = {'shoes': (3, 250), 'dunleavy': (262, 509), 'kroll': (518, 768)}
WIN = (816, 141, 34, 159)                       # the door window in the 960x720 space (left, top, width, height)
win_w, win_h = WIN[2], round(WIN[3] * 0.75)     # in screen pixels: the sprite is drawn at scale 1
K = 0.41                                        # source px -> screen px (the old cut filled the glass at 0.48)
LOOPS = {'shoes': [0, 0, 0, 1, 0, 0, 2, 0, 0, 1], 'dunleavy': [0, 0, 0, 2, 0, 0, 3, 0], 'kroll': [0, 0, 3, 0, 0, 2, 0, 0]}

def glass_of(path):
    g = Image.open(path).convert('RGB').resize((960, 540), Image.BOX)
    return np.asarray(g.crop((WIN[0], round(WIN[1] * 0.75), WIN[0] + win_w, round(WIN[1] * 0.75) + win_h))).astype(float)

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

def corridor(night):
    """The dark tier behind the glass: a little light from above by day, nearly black at night."""
    yy = np.linspace(0, 1, win_h)[:, None, None]
    top, low = (np.array([62, 70, 80]), np.array([30, 35, 43])) if not night else (np.array([22, 25, 33]), np.array([12, 14, 20]))
    return np.broadcast_to(top * (1 - yy) + low * yy, (win_h, win_w, 3)).astype(float).copy()

def frame(tile, glass, night=False):
    p = person(tile)
    p = np.concatenate([p, np.repeat(p[-1:], 26, axis=0)])   # the shirt carries on below the tile: face lower, more collar
    h, w = p.shape[:2]
    size = (round(w * K), round(h * K))
    rgb = np.asarray(Image.fromarray(p[..., :3]).resize(size, Image.LANCZOS)).astype(float)
    al = np.asarray(Image.fromarray(p[..., 3]).resize(size, Image.BOX)).astype(float) / 255
    al = np.clip((al - 0.25) / 0.5, 0, 1)                  # hard-ish pixel edges
    rows = np.where(al.max(1) > 0.5)[0]
    head = al[rows[0]: rows[0] + round(0.45 * (rows[-1] - rows[0]))]
    cx = int(round((head * np.arange(size[0])).sum() / head.sum()))   # centre on the head, not the shoulders
    out = corridor(night)
    top = win_h - size[1] + 2                               # the tile's bottom edge (shirt) at the window's bottom
    x0 = win_w // 2 - cx
    ys, xs = slice(max(0, top), win_h), slice(max(0, x0), min(win_w, x0 + size[0]))
    sy, sx = slice(ys.start - top, ys.stop - top), slice(xs.start - x0, xs.stop - x0)
    A = al[sy, sx][..., None]
    lit = rgb[sy, sx]
    if night:                                               # the night: the face in the dark, lit hard from the torch side
        gx = np.arange(xs.start, xs.stop)[None, :, None]
        side = np.clip(1.25 - gx / win_w * 1.4, 0.25, 1.15)
        lit = lit * 0.62 * side + np.array([46, 38, 18]) * (side - 0.25)
    out[ys, xs] = out[ys, xs] * (1 - A) + lit * A
    out = out * np.array([0.74, 0.80, 0.88]) + np.array([6, 9, 14])   # behind glass: darker, a little blue-grey
    if night:                                               # the flashlight beside his face, bottom left, blazing into the glass
        yy, xx = np.mgrid[0:win_h, 0:win_w].astype(float)
        fy, fx = win_h - 26, 2.0
        r = np.hypot(xx - fx, (yy - fy) * 0.9)
        glow = np.exp(-(r / 6.5) ** 2)[..., None] * np.array([255, 250, 225]) + np.exp(-(r / 16.0) ** 2)[..., None] * np.array([120, 105, 65])
        out = out + glow
        out[r < 3.2] = (255, 255, 240)                      # the bulb's hot core
        out = 0.94 * out + 0.06 * glass
    else:
        out = 0.92 * out + 0.08 * glass                     # a touch of the painted glass's own sheen
    yy, xx = np.mgrid[0:win_h, 0:win_w]
    wire = (yy % 10 == 4) | (xx % 10 == 4)                  # the wire grid inside the glass, in front of the face
    out[wire] = out[wire] * 0.6 + np.array([62, 68, 72]) * 0.4
    return np.clip(out, 0, 255).astype(np.uint8)

for who, (y0, y1) in ROWS.items():
    for night in ((False, True) if who == 'kroll' else (False,)):
        glass = glass_of('backgrounds/cell_night.webp' if night else 'backgrounds/cell_day.webp')
        frames = [frame(a[y0:y1, x0:x1], glass, night) for x0, x1 in COLS]
        sheet = np.concatenate([frames[i] for i in LOOPS[who]], axis=1)
        name = f'face_{who}' + ('_night' if night else '')
        save_quantized(np.dstack([sheet, np.full(sheet.shape[:2], 255, np.uint8)]), f'sprites/{name}.png', 32)
        im = Image.open(f'sprites/{name}.png')
        print(f'{name}: frame {win_w}x{win_h}, {len(LOOPS[who])} columns, sheet {im.size[0]}x{im.size[1]}')
