#!/usr/bin/env python3
"""Gus's sprite sheets from the owner's Gemini sheets (art Steps 11 to 18), on the rooms' pixel grid.

Keys out the blue, separates the frames, scales every sheet to Gus's size (Gemini draws each sheet at
its own size), lines the frames up, and reduces everything to one 32-colour palette. The rooms are
384x216 game pixels, so every sheet is drawn at scale 2.5 and lands pixel-exact on the backgrounds.

Writes (run from the scenario folder):
  sprites/gus_idle.png   12 columns x 3 rows (down, right, up): a baked idle loop
  sprites/gus_walk.png    6 columns x 3 rows (right, down, up)
  sprites/gus_talk.png    4 columns x 1 row (down): mouth closed, oo, open, wide
  sprites/gus_kneel_bail.png, gus_kneel_talk.png   kneeling at the toilet (faces right)
  sprites/gus_lie_back.png, gus_lie_side.png       lying on the bunk (head to the right, on the pillow)
  sprites/gus_saw.png                              kneeling at the grille from behind, sawing (4 frames)
and prints the frame sizes and object fields.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

TARGET = 96           # standing body height in game pixels (about 240 screen pixels in the 960x540 picture)
KNEEL = 70            # kneeling height
LIE = 92              # lying length, head to toe
PAD = 2
IDLE_LOOP = [0, 0, 0, 1, 0, 0, 2, 0, 0, 0, 3, 3]
WALK_STEPS = 6        # rows with 5 frames are spread over 6 steps
TALK_ORDER = [0, 3, 1, 2]   # closed, oo, slightly open, wide: from the sheet's closed, slight, wide, oo

def frames(path, count=None):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    if count:   # figures that touch (hands nearly meeting): cut at the emptiest column near each even split
        fg = (~blue).sum(0)
        xs = np.nonzero(fg)[0]; x0, x1 = xs.min(), xs.max()
        for k in range(1, count):
            c = int(x0 + (x1 - x0) * k / count); lo, hi = c - 60, c + 60
            cut = lo + int(np.argmin(fg[lo:hi]))
            blue[:, cut] = True
    lab, n = ndimage.label(~blue)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        if m.sum() < 3000:
            continue
        m = ndimage.binary_fill_holes(m)
        rgba = np.zeros(m.shape + (4,), np.uint8)
        rgba[..., :3] = a[sl]
        rgba[..., 3] = m * 255
        out.append(((sl[0].start // 200, sl[1].start), rgba))     # reading order: rows, then left to right
    return [f for _, f in sorted(out, key=lambda t: t[0])]

def shrink(rgba, k):
    h, w = rgba.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    rgb = Image.fromarray(rgba[..., :3]).resize(size, Image.BOX)
    al = np.asarray(Image.fromarray(rgba[..., 3]).resize(size, Image.BOX)) >= 128
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = np.asarray(rgb)
    out[..., 3] = al * 255
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)   # blue-screen fringe
    out[tint, :3] = (40, 34, 40)
    return out

def sized(path, target, measure='h', count=None):
    fs = frames(path, count)
    ref = np.median([f.shape[0] if measure == 'h' else f.shape[1] for f in fs])
    return [shrink(f, target / ref) for f in fs]

def place(f, W, H, anchor='head'):
    """Into a W x H cell, feet on the bottom row; 'head' keeps the head still, 'left'/'right' an edge."""
    cell = np.zeros((H, W, 4), np.uint8)
    al = f[..., 3] > 0
    if anchor == 'head':
        top = al[: max(1, f.shape[0] // 3)]
        cx = np.nonzero(top.any(0))[0].mean() if top.any() else f.shape[1] / 2
        x0 = int(round(W / 2 - cx))
    elif anchor == 'left':
        foot = al[-max(1, f.shape[0] // 6):]
        x0 = PAD - np.nonzero(foot.any(0))[0].min()
    else:
        x0 = W - PAD - f.shape[1]
    x0 = min(max(x0, 0), W - f.shape[1])
    cell[H - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return cell

def grid(rows):
    return np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)

def steps(fs, n):
    return [fs[min(len(fs) - 1, int(i * len(fs) / n))] for i in range(n)]

model = sized('sprites/raw/gus_model_raw.webp', TARGET)        # front, side (right), back
idle = sized('sprites/raw/gus_idle_raw.webp', TARGET)
walk_r = sized('sprites/raw/gus_walk_raw.webp', TARGET)
walk_d = sized('sprites/raw/gus_walk_down_raw.webp', TARGET)
walk_u = sized('sprites/raw/gus_walk_up_raw.webp', TARGET)
talk = sized('sprites/raw/gus_talk_raw.webp', TARGET, count=4)
kneel = sized('sprites/raw/gus_kneel_raw.webp', KNEEL)
lie = sized('sprites/raw/gus_lie_raw.webp', LIE, measure='w')
saw = sized('sprites/raw/gus_saw_raw.webp', KNEEL)                 # kneeling from behind, sawing
lie = [np.ascontiguousarray(f[:, ::-1]) for f in lie[:3]] + lie[3:]   # Gemini drew him head-left: the pillow is on the right

stand = model + idle + walk_r + walk_d + walk_u + talk
W = max(f.shape[1] for f in stand) + 2 * PAD
H = max(f.shape[0] for f in stand) + PAD
sheets = {
    'gus_idle': grid([[place(idle[i], W, H) for i in IDLE_LOOP], [place(model[1], W, H)] * 12, [place(model[2], W, H)] * 12]),
    'gus_walk': grid([[place(f, W, H) for f in steps(walk_r, WALK_STEPS)],
                      [place(f, W, H) for f in steps(walk_d, WALK_STEPS)],
                      [place(f, W, H) for f in steps(walk_u, WALK_STEPS)]]),
    'gus_talk': grid([[place(talk[i], W, H) for i in TALK_ORDER]]),
}
KW, KH = max(f.shape[1] for f in kneel) + 2 * PAD, max(f.shape[0] for f in kneel) + PAD
sheets['gus_kneel_bail'] = grid([[place(kneel[i], KW, KH, 'left') for i in (0, 1)]])     # lean in, scoop
sheets['gus_kneel_talk'] = grid([[place(kneel[2], KW, KH, 'left')]])                       # head down to the bowl
SW, SH = max(f.shape[1] for f in saw) + 2 * PAD, max(f.shape[0] for f in saw) + PAD
sheets['gus_saw'] = grid([[place(f, SW, SH) for f in saw]])
LW, LH = max(f.shape[1] for f in lie) + 2 * PAD, max(f.shape[0] for f in lie) + PAD
sheets['gus_lie_back'] = grid([[place(lie[i], LW, LH, 'right') for i in (0, 0, 0, 1, 2, 2)]])   # eyes open, then closing
sheets['gus_lie_side'] = grid([[place(lie[3], LW, LH, 'right')]])                                # asleep on his side

# one 32-colour palette for all of Gus
flat = np.concatenate([s[..., :3].reshape(-1, 3)[s[..., 3].reshape(-1) > 0] for s in sheets.values()])
side = int(np.ceil(np.sqrt(len(flat))))
sample = np.zeros((side * side, 3), np.uint8); sample[:len(flat)] = flat
pal = Image.fromarray(sample.reshape(side, side, 3)).quantize(colors=32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
for name, img in sheets.items():
    q = np.asarray(Image.fromarray(img[..., :3]).quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB'))
    Image.fromarray(np.dstack([q, img[..., 3]]).astype(np.uint8), 'RGBA').save(f'sprites/{name}.png')
print(f'standing frame {W}x{H}; kneel frame {KW}x{KH}; saw frame {SW}x{SH}; lie frame {LW}x{LH} (all drawn at scale 2.5)')
