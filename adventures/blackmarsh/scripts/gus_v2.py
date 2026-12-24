"""Gus's second drawing (Dec 22 2026, the owner: "spin it on Gus", 20% bigger): reading his sheets on their own grid.

Every sheet in this set was drawn on the rooms' own pixel size (about 2.86 raw pixels a cell, 1376 / 2.86 = 480 cells
across) with the model sheet attached, so one cell of the raw sheet is one game pixel: each sheet is read at its own
cell centres with nothing averaged or resampled, and he came out 146 game pixels tall standing (he was 119; the
height audit found him 60-80% of a grown man against the rooms' doors, bunk and fixtures). A sheet Gemini drew a
little large (the food slot's) is read at a coarser step so he keeps that height; never at a finer one, which would
repeat cells.

At 146 he stood over the whole cast (the owner, Dec 23 2026: "Gus is way too big now ... the other characters like
tank/etc are smaller than him"): Tank stands 139, Kroll 133, Dunleavy 125, Preacher and the CO 105. So every sheet is
read at a coarser step, DRAWN / HEIGHT raw cells to a game pixel (SHRINK): each game pixel is still one cell of the
drawing, read at its centre, some cells skipped, nothing averaged. He stands HEIGHT (126) game pixels: Tank a head
taller and broader at the shoulders, Kroll a little taller, Dunleavy about his height, the old men shorter.

    from gus_v2 import figures, read, HEIGHT
    figs = figures("sprites/raw/gus_v2_idle_raw.png")      # [(rgba crop, (y, x) offset in the raw)], left to right
    frame = read("sprites/raw/gus_v2_idle_raw.png", figs[0])   # one game pixel per SHRINK cells

The raw sheets and their prompts: scripts/prompts/pictures.json (the gus_v2_* entries).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, sample  # noqa: E402
from advkit.keying import fill_holes_keep_screen  # noqa: E402

RAW = 'sprites/raw'
DRAWN = 146           # his standing height as drawn: the idle sheet's front figure, one cell a game pixel
HEIGHT = 126          # his standing height in game pixels (Dec 23 2026: below Tank's 139 and Kroll's 133)
SHRINK = DRAWN / HEIGHT   # raw cells per game pixel: every read below steps this many cells
MIN_AREA = 12000      # raw pixels: a figure, not a cell line, a glint or a scrap of a slot


def _blue(rgb):
    """The keyed ground: pure #0000FF or the light blue some sheets came back on (about 1, 160, 255)."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    return (b > 140) & (b - r > 90) & (b - g > 60)


def figures(path, min_area=MIN_AREA):
    """The sheet's figures left to right, each (rgba crop, (y, x) offset): keyed off the blue, holes filled (an eye's
    white is never keyed) but not the holes that show the blue (between an arm and his side, between legs that touch
    below: filled, read() darkened their blue to his outline colour, a dark slab behind him; Dec 24 2026), cell lines
    and small scraps dropped."""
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
        m = fill_holes_keep_screen(m, blue[sl])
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
    """One figure read at its sheet's cell centres, SHRINK cells a game pixel (scale > 1: coarser still, for a sheet
    drawn large); alpha cut hard, the blue screen's fringe darkened to his outline colour."""
    rgba, off = fig
    sx, sy, ox, oy = grid(path)
    out = sample(rgba, sx * scale * SHRINK, sy * scale * SHRINK, ox - off[1], oy - off[0]).copy()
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


def _keep(n, fix, lo=0, hi=None):
    """The cells kept along an axis of n cells read SHRINK cells a game pixel, `fix` kept where it is: fix, fix ± one
    step, ... (each rounded to a whole cell), inside 0..n-1, in order. lo/hi: his first and last cells on the axis;
    a step that would skip one of them (his outline) lands on it instead, so no edge comes out cut."""
    hi = n - 1 if hi is None else hi
    up = [fix - int(round(j * SHRINK)) for j in range(1, int(n / SHRINK) + 2)]
    down = [fix + int(round(j * SHRINK)) for j in range(1, int(n / SHRINK) + 2)]
    keep = sorted(i for i in [fix] + up + down if lo <= i <= hi)
    if keep[0] != lo and keep[0] - lo < SHRINK and keep[0] != fix:
        keep[0] = lo
    elif keep[0] != lo:
        keep.insert(0, lo)
    if keep[-1] != hi and hi - keep[-1] < SHRINK and keep[-1] != fix:
        keep[-1] = hi
    elif keep[-1] != hi:
        keep.append(hi)
    return keep


def coarser(frames, fix):
    """Frames already on the room's grid (the bunk and grille poses, cut out of Gemini edits of the cell painting at the
    drawn size) read again SHRINK cells a game pixel: whole cells kept, the rest skipped, the same cells in every frame,
    with the cell `fix` (x, y) kept in place. Returns (frames, where `fix` is in them), trimmed to what shows."""
    h, w = frames[0].shape[:2]
    al = np.any([f[..., 3] > 0 for f in frames], axis=0)
    ys, xs = np.nonzero(al)
    rows, cols = _keep(h, fix[1], ys.min(), ys.max()), _keep(w, fix[0], xs.min(), xs.max())
    out = [f[rows][:, cols] for f in frames]
    al = np.any([f[..., 3] > 0 for f in out], axis=0)
    ys, xs = np.nonzero(al)
    out = [np.ascontiguousarray(f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]) for f in out]
    return out, (cols.index(fix[0]) - xs.min(), rows.index(fix[1]) - ys.min())
