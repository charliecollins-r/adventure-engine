#!/usr/bin/env python3
"""Gus sitting on the edge of his bunk, feet on the floor: the step between lying down and standing up.

The owner's Gemini edit (sprites/raw/gus_bunk_getup_raw.webp, 1376x768) was asked to fill the 2x2 reference
sprites/raw/ref_bunk_getup_day.png (build_bunk_refs.py) but came back 16:9: each panel is the left part of the bunk
crop, enlarged about 1.26x, and two panels turned to night. Its bottom-left panel is a good day "sitting on the edge"
(a second, standing Gus painted beside it is ignored). That panel is lined up on the raw day painting by its unchanged
scenery (SIFT matches on the bunk, shelf and wall, fitted as scale + shift: no rotation, no resampling), read on the
room's own pixel grid at the cell centres like the room itself, and only the cells that changed (Gus) are kept.
At night the view's sprite_filter tints it, as it does gus_lie_back.
Writes sprites/gus_sit_edge.png (one frame, scale 2.0) and prints its anchor. Run from adventures/blackmarsh.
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
from build_bed_poses import cut

CROP = (0, 280, 720, 768)          # the reference panels' crop of the raw painting (build_bunk_refs.py)
RAW = 'backgrounds/raw/cell_day_original.webp'   # the painting the pose edits were made on (the room was redrawn on Dec 19 2026, aligned to a fifth of a cell)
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

# Gus: the cells that changed inside the panel, left of KEEP_X (build_bed_poses.cut: the same cut as the other bunk
# poses, so his head, outline and edges are read the same way in every pose of the get-up)
spr, (ax, ay) = cut(raw, full, (x0, y0, x0 + KEEP_X, int(y0 + ty + s * (py1 - py0)) - 3))
Image.fromarray(spr).save(OUT)
h, w = spr.shape[:2]
print(f'wrote {OUT} {w}x{h}; anchor (bottom centre, 960x720): {ax:.1f}, {ay:.1f}')
