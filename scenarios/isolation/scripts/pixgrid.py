"""Sample a picture that is already pixel art on its own grid, one value per cell, with no averaging.

Gemini's pixel-art pictures are drawn on a grid of big pixels (about 2.87 raw pixels a cell for the rooms,
about 5.3 for Gus's sheets) with soft edges between cells. Shrinking them with an averaging filter onto
a grid that doesn't line up mixes neighbouring cells together: the result looks blurry. Instead, find the
grid (the period and where the cells start) and read each cell at its centre.
"""
import numpy as np

def period(gray, axis, lo=2.0, hi=8.0):
    """The grid's cell size along an axis (1 = x, 0 = y), from where the colour changes."""
    e = np.abs(np.diff(gray, axis=axis)).mean(1 - axis)
    i = np.arange(len(e)); best = (0, lo)
    for p in np.arange(lo, hi, 0.005):
        z = abs((e * np.exp(2j * np.pi * i / p)).sum())
        if z > best[0]:
            best = (z, p)
    return best[1]

def phase(gray, axis, step):
    """Where to start sampling so samples land on cell centres: the offset whose samples sit on the flattest spots."""
    g = np.abs(np.gradient(gray, axis=axis))
    n = gray.shape[axis]; best = (np.inf, 0.0)
    for o in np.arange(0, step, 0.05):
        idx = np.floor(o + np.arange(int((n - o) / step)) * step).astype(int)
        idx = idx[idx < n]
        v = (g[:, idx] if axis == 1 else g[idx, :]).mean()
        if v < best[0]:
            best = (v, o)
    return best[1]

def sample(img, step_x, step_y, ox, oy, x0=0, y0=0, w=None, h=None):
    """Read img (H x W x C) at cell centres: cell k along x is at ox + k*step_x. Returns the cells whose centres
    fall in [x0, x0+w) x [y0, y0+h) of img (all of it by default)."""
    H, W = img.shape[:2]
    w = W - x0 if w is None else w; h = H - y0 if h is None else h
    kx0 = int(np.ceil((x0 - ox) / step_x)); ky0 = int(np.ceil((y0 - oy) / step_y))
    xs = np.floor(ox + np.arange(kx0, kx0 + int(w / step_x) + 2) * step_x).astype(int)
    ys = np.floor(oy + np.arange(ky0, ky0 + int(h / step_y) + 2) * step_y).astype(int)
    xs = xs[(xs >= x0) & (xs < min(W, x0 + w))]; ys = ys[(ys >= y0) & (ys < min(H, y0 + h))]
    return img[ys][:, xs]

def grid_of(rgb, step=None):
    """(step_x, step_y, ox, oy) for a picture: its own period unless a step is given, phases fitted to it."""
    gray = rgb[..., :3].astype(float).mean(2)
    sx = step or period(gray, 1); sy = step or period(gray, 0)
    return sx, sy, phase(gray, 1, sx), phase(gray, 0, sy)

def cells(rgba, grid, off=(0, 0)):
    """An RGBA crop cut from a sheet at off = (y, x), read on the sheet's grid (step_x, step_y, ox, oy from grid_of):
    one pixel per cell, read at the cell's centre; alpha is cut hard at 128 and see-through pixels are cleared."""
    sx, sy, ox, oy = grid
    out = sample(rgba, sx, sy, ox - off[1], oy - off[0]).copy()
    on = out[..., 3] >= 128
    out[..., 3] = on * 255
    out[~on] = 0
    return out
