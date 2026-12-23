"""Gus's second drawing (Dec 22 2026, the owner: "spin it on Gus", 20% bigger): reading his sheets on their own grid.

Every sheet in this set was drawn on the rooms' own pixel size (about 2.86 raw pixels a cell, 1376 / 2.86 = 480 cells
across) with the model sheet attached, so one cell of the raw sheet is one game pixel: each sheet is read at its own
cell centres with nothing averaged or resampled, and he comes out about 146 game pixels tall standing (he was 119; the
height audit found him 60-80% of a grown man against the rooms' doors, bunk and fixtures). A sheet Gemini drew a
little large (the food slot's) is read at a coarser step so he keeps that height; never at a finer one, which would
repeat cells.

    from gus_v2 import figures, read, HEIGHT
    figs = figures("sprites/raw/gus_v2_idle_raw.png")      # [(rgba crop, (y, x) offset in the raw)], left to right
    frame = read("sprites/raw/gus_v2_idle_raw.png", figs[0])   # one game pixel per cell

The raw sheets and their prompts: scripts/prompts/pictures.json (the gus_v2_* entries).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, sample  # noqa: E402

RAW = 'sprites/raw'
HEIGHT = 146          # his standing height in game pixels, as the idle sheet's front figure reads on its own grid
MIN_AREA = 12000      # raw pixels: a figure, not a cell line, a glint or a scrap of a slot


def _blue(rgb):
    """The keyed ground: pure #0000FF or the light blue some sheets came back on (about 1, 160, 255)."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (b > 140) & (b - r > 90) & (b - g > 60)


def figures(path, min_area=MIN_AREA):
    """The sheet's figures left to right, each (rgba crop, (y, x) offset): keyed off the blue, holes filled (an eye's
    white is never keyed), cell lines and small scraps dropped."""
    a = np.asarray(Image.open(path).convert('RGB'))
    blue = _blue(a)
    lab, _ = ndimage.label(~blue)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        if m.sum() < min_area:
            continue
        h, w = m.shape
        if w < 40 or h < 40:          # a cell's dividing line
            continue
        m = ndimage.binary_fill_holes(m) | (m & ~blue[sl])
        rgba = np.zeros(m.shape + (4,), np.uint8)
        rgba[..., :3] = a[sl]
        rgba[..., 3] = m * 255
        out.append((rgba, (sl[0].start, sl[1].start)))
    return sorted(out, key=lambda f: f[1][1])


_grids = {}


def grid(path):
    """The sheet's own grid (step_x, step_y, ox, oy), measured once."""
    if path not in _grids:
        _grids[path] = grid_of(np.asarray(Image.open(path).convert('RGB')))
    return _grids[path]


def read(path, fig, scale=1.0):
    """One figure read at its sheet's cell centres (scale > 1: a coarser step, for a sheet drawn large); alpha cut
    hard, the blue screen's fringe darkened to his outline colour."""
    rgba, off = fig
    sx, sy, ox, oy = grid(path)
    out = sample(rgba, sx * scale, sy * scale, ox - off[1], oy - off[0]).copy()
    out[..., 3] = (out[..., 3] >= 128) * 255
    al = out[..., 3] > 0
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)
    out[tint, :3] = (40, 34, 40)
    out[~al] = 0
    ys, xs = np.nonzero(al)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def sheet(path, scale=1.0):
    """Every figure on a sheet, read: left to right."""
    return [read(path, f, scale) for f in figures(path)]


def height(f):
    return int((f[..., 3] > 0).any(1).sum())
