#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: each room Gemini drew (backgrounds/raw/<view>.png, made by make.py pictures) read on its own pixel grid
and drawn back on the game grid: backgrounds/source/<view>_low.png (480x270, the game pixels other scripts read) and
backgrounds/<view>.webp (1920x1080, 4x nearest-neighbour), which build_adventure.py then uses instead of the stand-in.
Follow the Water's build_rooms.py is the full-size example (ART_GUIDE → How the build scripts read the pictures).

    python3 adventures/<id>/scripts/build_rooms.py

A room whose grid isn't the anchor room's (advkit.pixgrid.same_grid) is refused: re-prompt it, never resample it.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid

ROOMS = ['green', 'tower', 'loft', 'church', 'cross', 'bridge', 'garden', 'parlour', 'intro_kingdom', 'win_card']   # the anchor room first
RAW = os.path.join(SCN, 'backgrounds', 'raw')
anchor = os.path.join(RAW, 'green.png')
INK = (62, 36, 44)          # the clock hands' own dark brown, as Gemini drew them from behind


def ray(low, centre, angle, r0, r1, width, colour, tip=0):
    """A clock hand in whole game pixels: from r0 to r1 at `angle` degrees clockwise from twelve; `tip` widens an
    arrowhead near its end."""
    import math
    cx, cy = centre; a = math.radians(angle); dx, dy = math.sin(a), -math.cos(a)
    H, W = low.shape[:2]
    for y in range(H):
        for x in range(W):
            u = (x - cx) * dx + (y - cy) * dy; v = abs((x - cx) * dy - (y - cy) * dx)
            if r0 <= u <= r1:
                w = width / 2
                if tip and u > r1 - tip * 1.6:
                    w = max(0.5, tip * (r1 - u) / (tip * 1.6))
                if v <= w:
                    low[y, x, :3] = colour


def green(low):
    # one minute to seven: Gemini cannot be trusted to tell the time, so the face was drawn with no hands
    c = (112.0, 38.0)
    ray(low, c, 209.5, -3, 12, 2.4, (40, 28, 40), tip=2.6)
    ray(low, c, 354, -4, 18, 1.8, (40, 28, 40))
    low[37:40, 111:114, :3] = (214, 160, 58); low[38, 112, :3] = (250, 220, 130)
    return low


def loft_blank(low):
    """The face from behind with its hands taken off: every pixel inside the ticks takes the face's own colour at its
    distance from the middle (the glow is the same all the way round)."""
    c = (239.8, 101.2); yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]
    r = np.hypot(xx - c[0], yy - c[1]); lum = low[..., :3].astype(int).sum(2)
    out = low.copy(); clean = lum > 560
    for k in range(0, 55):
        ring = (r >= k) & (r < k + 1)
        near = (r >= k - 2) & (r < k + 3) & clean
        if near.any():
            fill = np.median(low[near][:, :3], axis=0)
            bad = ring & ~clean
            out[bad, :3] = fill
            soft = ring & (lum < 640)            # the hands' own soft edges
            out[soft, :3] = fill
    return out


def loft(low):
    low = loft_blank(low); c = (239.8, 101.2)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', 'loft_nohands.png'))
    ray(low, c, 150.5, -8, 34, 3.4, INK, tip=5)
    ray(low, c, 6, -12, 52, 3.0, INK, tip=3)
    ray(low, c, 6, -3, 3, 7, INK)
    return low


def garden(low):
    """The hand mirror thrown on the heap lies face down: its cracked glass becomes the plain wooden back with a
    batten and two nails (the concept's clue; Gemini drew it glass up)."""
    H, W = low.shape[:2]; yy, xx = np.mgrid[0:H, 0:W]
    import math
    cx, cy, a = 448.4, 222.6, math.radians(17)
    u = (xx - cx) * math.cos(a) + (yy - cy) * math.sin(a); v = -(xx - cx) * math.sin(a) + (yy - cy) * math.cos(a)
    px = low[..., :3].astype(int)
    pale = ((u / 13) ** 2 + (v / 19) ** 2 <= 1) & (px[..., 1] >= px[..., 0] - 8) & (px.sum(2) > 250)     # its glass, to the frame
    glass = ndimage.binary_opening(ndimage.binary_closing(((u / 9.4) ** 2 + (v / 13.6) ** 2 <= 1) | pale, iterations=2), iterations=2)
    rim = glass & ~ndimage.binary_erosion(glass)
    wood = np.array([(122, 82, 58), (104, 68, 52), (138, 96, 66)])
    grain = (np.round(u * 0.9 + np.sin(v * 0.35) * 0.8).astype(int)) % 4
    for y, x in zip(*np.nonzero(glass)):
        low[y, x, :3] = wood[{0: 1, 1: 0, 2: 0, 3: 2}[grain[y, x]]]
        if abs(v[y, x]) < 1.6: low[y, x, :3] = (84, 54, 46)
        if abs(v[y, x] + 1.6) < 0.6: low[y, x, :3] = (156, 112, 76)
        if rim[y, x]: low[y, x, :3] = (74, 48, 46)
    for nu in (-5.5, 5.5):
        n = np.hypot(u - nu, v) < 0.75
        low[n, :3] = (196, 196, 206)
    # a crack right across the back
    cr = glass & (np.abs(u - (v * 0.45 + np.sin(v * 1.1) * 1.1)) < 0.55); low[cr, :3] = (44, 28, 38)
    return low


def kingdom(low):
    # the same minute to seven on the far-off tower: Gemini drew twelve
    c = (111.3, 98.8); yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]; r = np.hypot(xx - c[0], yy - c[1])
    low[r < 6.6, :3] = (246, 236, 214)
    ray(low, c, 209.5, 0, 4, 1.3, (52, 34, 44)); ray(low, c, 354, 0, 6, 1.0, (52, 34, 44))
    return low


FIX = {'intro_kingdom': kingdom, 'green': green, 'loft': loft, 'garden': garden}
done = []
for v in ROOMS:
    raw = os.path.join(RAW, f'{v}.png')
    if not os.path.exists(raw):
        continue
    if v != 'green':
        ok, cell, ref = pixgrid.same_grid(raw, anchor)
        if not ok:
            sys.exit(f'backgrounds/raw/{v}.png is on a {cell:.2f}-pixel grid, the anchor room on {ref:.2f}: re-prompt it, never resample it')
    low, _ = pixgrid.read(pixgrid.load(raw))
    low = np.array(pixgrid.fit(low, (480, 270)))
    os.makedirs(os.path.join(SCN, 'backgrounds', 'source'), exist_ok=True)
    if v in FIX:
        low = FIX[v](low)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', f'{v}_low.png'))
    Image.fromarray(pixgrid.upscale(low, 4)).save(os.path.join(SCN, 'backgrounds', f'{v}.webp'), lossless=True)
    done.append(v)
print(f'rooms on the game grid: {", ".join(done) or "none yet"}')
