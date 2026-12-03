#!/usr/bin/env python3
"""Gus sitting on the edge of his bunk, feet on the floor: the step between lying down and standing up.

The owner's Gemini edit (sprites/raw/gus_bunk_getup_raw.webp, 1376x768) was asked to fill the 2x2 reference
sprites/raw/ref_bunk_getup_day.png (build_bunk_refs.py) but came back 16:9: each panel is the left part of the bunk
crop, enlarged about 1.26x, and two panels turned to night. Its bottom-left panel is a good day "sitting on the edge"
(a second, standing Gus painted beside it is ignored). That panel is lined up on the raw day painting by its unchanged
scenery (SIFT matches on the bunk, shelf and wall, fitted as scale + shift: no rotation, no resampling), read on the
room's own pixel grid at the cell centres like the room itself, and only the cells that changed (Gus) are kept.
At night the view's sprite_filter tints it, as it does gus_lie_back.
Writes sprites/gus_sit_edge.png (one frame, scale 2.0) and prints its anchor. Run from scenarios/isolation.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, sample

CROP = (0, 280, 720, 768)          # the reference panels' crop of the raw painting (build_bunk_refs.py)
RAW = 'backgrounds/raw/cell_day_raw.webp'
EDIT = 'sprites/raw/gus_bunk_getup_raw.webp'
PANEL = (0, 388, 685, 768)         # the edit's bottom-left panel (white gutters at x 685-691, y 380-387)
KEEP_X = 640                       # crop px: the sitting Gus is left of this; the extra standing Gus is right of it
OUT = 'sprites/gus_sit_edge.png'

def fit(ref, pic):
    """Scale + shift that puts `pic` onto `ref` (SIFT matches, RANSAC, then least squares on the inliers)."""
    g1, g2 = (cv2.cvtColor(np.ascontiguousarray(x), cv2.COLOR_RGB2GRAY) for x in (ref, pic))
    sift = cv2.SIFT_create(4000)
    k1, d1 = sift.detectAndCompute(g1, None)
    k2, d2 = sift.detectAndCompute(g2, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < 0.75 * b.distance]
    src = np.float32([k2[m.queryIdx].pt for m in good]); dst = np.float32([k1[m.trainIdx].pt for m in good])
    _, inl = cv2.estimateAffinePartial2D(src, dst, ransacReprojThreshold=3)
    s_, d_ = src[inl.ravel() == 1], dst[inl.ravel() == 1]
    n = len(s_)
    A = np.concatenate([np.stack([s_[:, 0], np.ones(n), np.zeros(n)], 1), np.stack([s_[:, 1], np.zeros(n), np.ones(n)], 1)])
    s, tx, ty = np.linalg.lstsq(A, np.concatenate([d_[:, 0], d_[:, 1]]), rcond=None)[0]
    err = float(np.median(np.hypot(s * s_[:, 0] + tx - d_[:, 0], s * s_[:, 1] + ty - d_[:, 1])))
    return s, tx, ty, err, n

raw = np.asarray(Image.open(RAW).convert('RGB'))
x0, y0, x1, y1 = CROP
ref = raw[y0:y1, x0:x1]
px0, py0, px1, py1 = PANEL
panel = np.asarray(Image.open(EDIT).convert('RGB'))[py0:py1, px0:px1]
s, tx, ty, err, n = fit(ref, panel)
print(f'panel → crop: scale {s:.4f}, shift ({tx:.1f}, {ty:.1f}), median error {err:.2f} px over {n} matches')
assert err < 3, 'the edit does not line up with the painting'
# nearest neighbour onto the crop's pixels; outside the panel stays the painting
warped = cv2.warpAffine(np.ascontiguousarray(panel), np.float32([[s, 0, tx], [0, s, ty]]), (x1 - x0, y1 - y0),
                        flags=cv2.INTER_NEAREST, borderValue=(255, 0, 255))
covered = (warped != [255, 0, 255]).any(2)
full = raw.copy()
full[y0:y1, x0:x1][covered] = warped[covered]

sx, sy, ox, oy = grid_of(raw)
room = sample(raw, sx, sy, ox, oy).astype(int)       # the room's cells, as build_backgrounds.py reads them
new = sample(full, sx, sy, ox, oy).astype(int)
diff = np.abs(room - new).sum(2)

# Gus: the cells that changed a lot inside the panel, left of KEEP_X, joined up, holes filled, the biggest piece
gx0, gy0 = int((x0 - ox) / sx) + 1, int((y0 - oy) / sy) + 1
gx1 = int((x0 + KEEP_X - ox) / sx)
gy1 = int((y0 + ty + s * (py1 - py0) - oy) / sy) - 1
# Gemini re-tones the bunk and mattress around him a little, so the core is what changed a lot (his jumpsuit, skin,
# hair and sandals against grey steel), grown back out only over cells that changed somewhat
box = np.zeros(diff.shape, bool)
box[gy0:gy1, gx0:gx1] = True
core = box & (diff > 160)
core = ndimage.binary_opening(ndimage.binary_closing(core, iterations=1), iterations=1)
lab, k = ndimage.label(core)
big = 1 + int(np.argmax(ndimage.sum(core, lab, range(1, k + 1))))
m = ndimage.binary_fill_holes(ndimage.binary_closing(lab == big, iterations=2))
# his head (grey hair, skin) differs less from the green wall: grow up and sideways inside the body's box, over cells
# that changed clearly, never down into the re-toned floor light
ys, xs = np.nonzero(m)
near = np.zeros(diff.shape, bool)
near[max(ys.min() - 14, 0):ys.max() + 1, xs.min() - 3:xs.max() + 4] = True
for _ in range(14):
    m = ndimage.binary_fill_holes(m | (ndimage.binary_dilation(m) & box & near & (diff > 55)))
m = ndimage.binary_opening(m, iterations=1)          # no one-cell lines along re-toned edges
# the top of his head: grey hair against the green wall sits above what the 14 steps reach, so grow on up, only over
# the columns his head already fills (a mortar line that changed must not pull in a stripe of wall)
ys, xs = np.nonzero(m)
top = ys.min()
hx = xs[ys <= top + 3]
head = np.zeros(diff.shape, bool)
head[max(top - 16, 0):top + 4, hx.min() - 3:hx.max() + 4] = True
for _ in range(16):
    m = ndimage.binary_fill_holes(m | (ndimage.binary_dilation(m) & head & (diff > 55)))
# his dark outline closes the head: add the outline cells that touch it, then fill what they enclose
lum = new.mean(2)
for _ in range(16):
    m = m | (ndimage.binary_dilation(m) & head & (lum < 75) & (diff > 40))
m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))
m = ndimage.binary_opening(m, iterations=1)
ys, xs = np.nonzero(m)
t, b, l, r = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
spr = np.zeros((b - t, r - l, 4), np.uint8)
spr[..., :3] = new[t:b, l:r]
spr[..., 3] = m[t:b, l:r] * 255
Image.fromarray(spr).save(OUT)
h, w = spr.shape[:2]
print(f'wrote {OUT} {w}x{h}; anchor (bottom centre, 960x720): {((l + r) / 2) * 2:.1f}, {b * 720 / 270:.1f}')
