"""advkit.pixgrid: read a picture that is already pixel art on its OWN grid, one value per cell, never averaged.

This is THE method for pixel-art games (`setting.pixel_art`; docs/ART_GUIDE.md -> Pixel-Art Games). Gemini's
pixel-art pictures are drawn on a grid of big pixels (about 2.87 raw pixels a cell for Blackmarsh's rooms, about
5.3 for its people sheets) with soft edges between cells. Shrinking them with an averaging filter onto a grid
that doesn't line up mixes neighbouring cells together and the game looks blurry (Blackmarsh's first version did
exactly that, and the owner had to find it). Instead: find the grid (the period and where the cells start) and
read each cell at its centre. No palette cut either: the picture already has its colours.

    from advkit import pixgrid as P
    rgb = P.load("backgrounds/raw/cell.webp")              # (h, w, 3) uint8
    grid = P.grid_of(rgb)                                  # (step_x, step_y, ox, oy): its own cell size and phase
    low = P.sample(rgb, *grid)                             # one pixel per cell: the room at game resolution
    room = P.fit(low, (480, 270))                          # crop/pad to the game size (never resample)
    P.save(P.upscale(room, 4), "backgrounds/cell.png")     # hard square pixels, 4x = 1920x1080

    sheet = P.load_rgba("sprites/raw/gus_walk.png")        # a keyed sheet
    frame = P.cells(sheet, P.grid_of(sheet[..., :3]))      # read on the sheet's grid, alpha cut hard

    P.flat_share(P.load("backgrounds/cell.png"), 4)        # crispness: share of 4x4 blocks that are one colour

`same_grid(raw, reference_raw)` is the install gate: a new picture must be painted at the same pixel size as the room it
joins (an attached reference picture), or it gets a re-prompt, never a grid override (a coarser picture can't fill the
game grid, and drawn bigger it no longer matches the rooms' pixels).

`grid_of(rgb, step=)` takes a known cell size when the picture is too flat to measure (a plain wall); the phase is
still fitted. Blackmarsh's adventures/blackmarsh/scripts/pixgrid.py is the original; the functions here have the same
names and signatures, so `from pixgrid import ...` becomes `from advkit.pixgrid import ...`.
"""
import numpy as np
from PIL import Image

__all__ = ["period", "phase", "sample", "grid_of", "same_grid", "cells", "read", "fit", "upscale", "flat_share", "soft_alpha",
           "load", "load_rgba", "save"]


def load(path):
    """Any image file as an (h, w, 3) uint8 array."""
    return np.asarray(Image.open(path).convert("RGB"))


def load_rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"))


def save(img, path):
    """Save a uint8 RGB/RGBA array losslessly (PNG, or lossless WebP by extension)."""
    im = Image.fromarray(np.asarray(img).astype(np.uint8))
    if str(path).lower().endswith(".webp"):
        im.save(path, lossless=True)
    else:
        im.save(path)


def period(gray, axis, lo=2.0, hi=8.0):
    """The grid's cell size along an axis (1 = x, 0 = y), from where the colour changes: the strongest period of
    the edge signal between `lo` and `hi` raw pixels."""
    e = np.abs(np.diff(gray, axis=axis)).mean(1 - axis)
    i = np.arange(len(e))
    best = (0, lo)
    for p in np.arange(lo, hi, 0.005):
        z = abs((e * np.exp(2j * np.pi * i / p)).sum())
        if z > best[0]:
            best = (z, p)
    return float(best[1])


def phase(gray, axis, step):
    """Where to start sampling so samples land on cell centres: the offset whose samples sit on the flattest spots."""
    g = np.abs(np.gradient(gray, axis=axis))
    n = gray.shape[axis]
    best = (np.inf, 0.0)
    for o in np.arange(0, step, 0.05):
        idx = np.floor(o + np.arange(int((n - o) / step)) * step).astype(int)
        idx = idx[idx < n]
        v = (g[:, idx] if axis == 1 else g[idx, :]).mean()
        if v < best[0]:
            best = (v, o)
    return float(best[1])


def sample(img, step_x, step_y, ox, oy, x0=0, y0=0, w=None, h=None):
    """Read img (H x W x C) at cell centres: cell k along x is at ox + k*step_x. Returns the cells whose centres
    fall in [x0, x0+w) x [y0, y0+h) of img (all of it by default)."""
    H, W = img.shape[:2]
    w = W - x0 if w is None else w
    h = H - y0 if h is None else h
    kx0 = int(np.ceil((x0 - ox) / step_x))
    ky0 = int(np.ceil((y0 - oy) / step_y))
    xs = np.floor(ox + np.arange(kx0, kx0 + int(w / step_x) + 2) * step_x).astype(int)
    ys = np.floor(oy + np.arange(ky0, ky0 + int(h / step_y) + 2) * step_y).astype(int)
    xs = xs[(xs >= x0) & (xs < min(W, x0 + w))]
    ys = ys[(ys >= y0) & (ys < min(H, y0 + h))]
    return img[ys][:, xs]


def grid_of(rgb, step=None, lo=2.0, hi=8.0):
    """(step_x, step_y, ox, oy) for a picture: its own period unless a step is given, phases fitted to it."""
    gray = np.asarray(rgb)[..., :3].astype(float).mean(2)
    sx = step or period(gray, 1, lo, hi)
    sy = step or period(gray, 0, lo, hi)
    return sx, sy, phase(gray, 1, sx), phase(gray, 0, sy)


def same_grid(raw, reference_raw, tol=0.03, lo=2.0, hi=8.0, axes=(0, 1)):
    """Is `raw` painted on the same pixel size as `reference_raw` (a room of the game, read raw)? Each is a path or an
    (h, w, 3) array; their cell sizes are measured with period() (between lo and hi raw pixels, on each of `axes`:
    0 = down, 1 = across, averaged) and must agree within `tol` (a fraction: 0.03 = 3%).
    Returns (ok, period, ref_period). Pass axes=(0,) for a picture whose rows mislead the detector across (a wide
    flat wall), and lo/hi when it reads twice the true size (period() takes the strongest, which can be a harmonic).
    When ok is False, re-prompt: "the attached room's pixel size exactly", never resample or override the grid."""
    def cell(img):
        a = load(img) if isinstance(img, (str, bytes)) or hasattr(img, "__fspath__") else np.asarray(img)
        gray = a[..., :3].astype(float).mean(2) if a.ndim == 3 else a.astype(float)
        return float(np.mean([period(gray, ax, lo, hi) for ax in axes]))
    p, ref = cell(raw), cell(reference_raw)
    return abs(p - ref) <= tol * ref, p, ref


def cells(rgba, grid, off=(0, 0)):
    """An RGBA crop cut from a sheet at off = (y, x), read on the sheet's grid (step_x, step_y, ox, oy from grid_of):
    one pixel per cell, read at the cell's centre; alpha is cut hard at 128 and see-through pixels are cleared."""
    sx, sy, ox, oy = grid
    out = sample(np.asarray(rgba), sx, sy, ox - off[1], oy - off[0]).copy()
    on = out[..., 3] >= 128
    out[..., 3] = on * 255
    out[~on] = 0
    return out


def read(img, step=None):
    """One call: find the picture's grid and read it, one pixel per cell. Returns (low, grid)."""
    grid = grid_of(img, step)
    return sample(np.asarray(img), *grid), grid


def fit(low, size):
    """Crop (centred) or pad (edge colour) a grid-read picture to exactly size = (w, h) game pixels. Never resamples:
    a picture read on its own grid comes out a few cells off the game size, and those cells are cut or repeated."""
    w, h = size
    H, W = low.shape[:2]
    if W > w:
        x = (W - w) // 2
        low = low[:, x:x + w]
    if H > h:
        y = (H - h) // 2
        low = low[y:y + h]
    H, W = low.shape[:2]
    if W < w or H < h:
        low = np.pad(low, ((0, h - H), (0, w - W)) + ((0, 0),) * (low.ndim - 2), mode="edge")
    return low


def upscale(img, k):
    """Nearest-neighbour blow-up by a whole number k: hard square pixels."""
    if int(k) != k or k < 1:
        raise ValueError(f"upscale needs a whole factor, not {k}: non-integer scaling blurs pixel art")
    k = int(k)
    return np.repeat(np.repeat(np.asarray(img), k, 0), k, 1)


def flat_share(img, k, tolerance=6, ignore_transparent=True):
    """Crispness of a picture meant to be drawn with hard k x k pixels: the share of its k x k blocks (on the grid
    from the top-left) whose colours are all within `tolerance` of the block's first pixel. A clean upscale is 1.0;
    a resampled, blurred or soft-edited picture falls well below 0.95. Fully transparent blocks are skipped."""
    a = np.asarray(img).astype(int)
    k = int(k)
    if k <= 1:
        return 1.0
    H, W = a.shape[:2]
    H, W = H // k * k, W // k * k
    if not H or not W:
        return 1.0
    a = a[:H, :W]
    C = a.shape[2] if a.ndim == 3 else 1
    blocks = a.reshape(H // k, k, W // k, k, C).transpose(0, 2, 1, 3, 4).reshape(H // k, W // k, k * k, C)
    keep = np.ones(blocks.shape[:2], bool)
    if C == 4 and ignore_transparent:
        keep = blocks[..., 3].max(-1) > 0
    if not keep.any():
        return 1.0
    diff = np.abs(blocks - blocks[:, :, :1, :]).max(axis=(2, 3))
    return float((diff[keep] <= tolerance).mean())


def soft_alpha(img):
    """How many pixels of an RGBA sprite are neither fully clear nor fully opaque (pixel art has none: a soft edge
    means it was resampled or keyed softly)."""
    a = np.asarray(img)
    if a.ndim != 3 or a.shape[2] != 4:
        return 0
    al = a[..., 3]
    return int(((al > 0) & (al < 255)).sum())
