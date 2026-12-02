#!/usr/bin/env python3
"""Gus's sprite sheets from the owner's Gemini sheets (art Steps 11 to 13), on the rooms' pixel grid.

Keys out the blue, separates the frames, scales every sheet to the same body height (TARGET game
pixels: the rooms are 384x216 game pixels, so the engine draws Gus at scale 2.5, pixel-exact),
lines the frames up on the feet and the head, and reduces them to one 32-colour palette.
Writes sprites/gus_idle.png (rows: down, right, up; a baked 12-step idle loop) and sprites/gus_walk.png.
Run from the scenario folder.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

TARGET = 96           # body height in game pixels (about 240 screen pixels in the 960x540 picture)
PAD = 2
IDLE_LOOP = [0, 0, 0, 1, 0, 0, 2, 0, 0, 0, 3, 3]

def frames(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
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
        out.append((sl[1].start, rgba))
    return [f for _, f in sorted(out, key=lambda t: t[0])]

def shrink(rgba, k):
    h, w = rgba.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    rgb = Image.fromarray(rgba[..., :3]).resize(size, Image.BOX)
    al = np.asarray(Image.fromarray(rgba[..., 3]).resize(size, Image.BOX)) >= 128
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = np.asarray(rgb)
    out[..., 3] = al * 255
    # edge pixels still tinted by the blue screen: darken them into an outline
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)
    out[tint, :3] = (40, 34, 40)
    return out

def sheet_frames(path):
    fs = frames(path)
    h = np.median([f.shape[0] for f in fs])
    return [shrink(f, TARGET / h) for f in fs]

model = sheet_frames('sprites/raw/gus_model_raw.webp')     # front, side (facing right), back
idle = sheet_frames('sprites/raw/gus_idle_raw.webp')       # stand, breath, glance, scratch
walk = sheet_frames('sprites/raw/gus_walk_raw.webp')       # a stride, facing right

allf = model + idle + walk
W = max(f.shape[1] for f in allf) + 2 * PAD
H = max(f.shape[0] for f in allf) + PAD

def place(f):
    cell = np.zeros((H, W, 4), np.uint8)
    al = f[..., 3] > 0
    top = al[: f.shape[0] // 3]                              # head and shoulders: keep them in one place
    cx = np.nonzero(top.any(0))[0].mean() if top.any() else f.shape[1] / 2
    x0 = int(round(W / 2 - cx)); y0 = H - f.shape[0]
    x0 = min(max(x0, 0), W - f.shape[1])
    cell[y0:y0 + f.shape[0], x0:x0 + f.shape[1]] = f
    return cell

rows_idle = [[place(idle[i]) for i in IDLE_LOOP], [place(model[1])] * len(IDLE_LOOP), [place(model[2])] * len(IDLE_LOOP)]
row_walk = [place(f) for f in walk]

def assemble(rows):
    return np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)

idle_img, walk_img = assemble(rows_idle), assemble([row_walk])
# one 32-colour palette for both sheets
both = np.concatenate([idle_img[:H], walk_img[:, : idle_img.shape[1]] if walk_img.shape[1] >= idle_img.shape[1] else np.pad(walk_img, ((0, 0), (0, idle_img.shape[1] - walk_img.shape[1]), (0, 0)))], axis=0)
pal = Image.fromarray(both[..., :3]).quantize(colors=32, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
for img, name in ((idle_img, 'gus_idle'), (walk_img, 'gus_walk')):
    q = np.asarray(Image.fromarray(img[..., :3]).quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB'))
    out = np.dstack([q, img[..., 3]])
    Image.fromarray(out.astype(np.uint8), 'RGBA').save(f'sprites/{name}.png')
print(f'frame {W}x{H}; idle {len(IDLE_LOOP)} columns x 3 rows (down, right, up); walk {len(walk)} columns x 1 row (right)')
