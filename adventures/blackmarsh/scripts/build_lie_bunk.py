#!/usr/bin/env python3
"""Gus lying on his bunk the way the bunk runs: head on the pillow at the top right, feet by the blanket.

The owner's Gemini edit (sprites/raw/gus_lie_bunk_raw.webp) is the bunk crop sprites/raw/ref_bunk_true_size.png
(raw cell_day pixels x 0-560, y 380-768) with Gus painted in, sent back about 2.23x larger. It is scaled back onto
the crop (it lines up to a tenth of a pixel), read on the room's own pixel grid like the room itself, and only the
pixels that changed (Gus) are kept. Writes sprites/gus_lie_back.png (two frames: eyes open, eyes shut; scale 2.0) and prints its anchor.
Run after build_gus.py (which writes the older, flat gus_lie_back.png; make.py runs this after it).
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, sample

CROP = (0, 380, 560, 768)          # where the reference was cut from the raw day painting
RAW = 'backgrounds/raw/cell_day_original.webp'   # the painting the pose edits were made on (the room was redrawn on Dec 19 2026, aligned to a fifth of a cell)
EDIT = 'sprites/raw/gus_lie_bunk_raw.webp'
CLOSED = 'sprites/raw/gus_lie_bunk_closed_raw.webp'
OUT = 'sprites/gus_lie_back.png'

raw = np.asarray(Image.open(RAW).convert('RGB'))
x0, y0, x1, y1 = CROP
edit = np.asarray(Image.open(EDIT).convert('RGB').resize((x1 - x0, y1 - y0), Image.LANCZOS))
full = raw.copy()
full[y0:y1, x0:x1] = edit

sx, sy, ox, oy = grid_of(raw)
room = sample(raw, sx, sy, ox, oy).astype(int)       # the room's cells, as build_backgrounds.py reads them
new = sample(full, sx, sy, ox, oy).astype(int)
diff = np.abs(room - new).sum(2)

# Gus: what changed a lot, joined up, holes filled; the biggest piece (Gemini also re-tones the floor a shade)
gx0, gy0 = int((x0 - ox) / sx) + 1, int((y0 - oy) / sy) + 1
gx1, gy1 = int((x1 - ox) / sx) - 1, int((y1 - oy) / sy) - 1
m = np.zeros(diff.shape, bool)
m[gy0:gy1, gx0:gx1] = diff[gy0:gy1, gx0:gx1] > 60
m = ndimage.binary_closing(m, iterations=2)
lab, n = ndimage.label(m)
big = 1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
m = ndimage.binary_fill_holes(lab == big)
m = ndimage.binary_opening(m, iterations=1)          # no one-pixel whiskers of re-toned mattress
ys, xs = np.nonzero(m)
t, b, l, r = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
spr = np.zeros((b - t, r - l, 4), np.uint8)
spr[..., :3] = new[t:b, l:r]
spr[..., 3] = m[t:b, l:r] * 255

# Frame 1: his eyes shut (the owner's second edit, sprites/raw/gus_lie_bunk_closed_raw.webp, the same picture with only
# the eyes changed). Read it the same way and take only what changed in his face (top right of the figure): Gemini
# re-tones a few stray pixels elsewhere, which would flicker between the frames.
edit2 = np.asarray(Image.open(CLOSED).convert('RGB').resize((x1 - x0, y1 - y0), Image.LANCZOS))
full2 = raw.copy()
full2[y0:y1, x0:x1] = edit2
new2 = sample(full2, sx, sy, ox, oy).astype(int)[t:b, l:r]
face = np.zeros(m[t:b, l:r].shape, bool)
hh, ww = face.shape
face[: hh // 2, int(ww * 0.72):] = True
eyes = face & m[t:b, l:r] & (np.abs(new2 - new[t:b, l:r]).sum(2) > 40)
shut = spr.copy()
shut[eyes, :3] = new2[eyes]
print(f'eyes shut: {int(eyes.sum())} game pixels changed')
Image.fromarray(np.concatenate([spr, shut], axis=1)).save(OUT)      # 2 columns: eyes open, eyes shut
h, w = spr.shape[:2]
print(f'wrote {OUT} {w}x{h}; anchor (bottom centre, 960x720): {((l + r) / 2) * 2:.1f}, {b * 720 / 270:.1f}')
