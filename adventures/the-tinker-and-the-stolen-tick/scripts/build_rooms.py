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
from advkit.edits import patch_fill

ROOMS = [
    'green',
    'tower',
    'loft',
    'church',
    'cross',
    'bridge',
    'garden',
    'parlour',
    'intro_kingdom',
    'win_card',
    'stopped_fair',
    'pan_face',
]  # the anchor room first
RAW = os.path.join(SCN, 'backgrounds', 'raw')
anchor = os.path.join(RAW, 'green.png')
INK = (62, 36, 44)  # the clock hands' own dark brown, as Gemini drew them from behind


def ray(low, centre, angle, r0, r1, width, colour, tip=0):
    """A clock hand in whole game pixels: from r0 to r1 at `angle` degrees clockwise from twelve; `tip` widens an
    arrowhead near its end."""
    import math

    cx, cy = centre
    a = math.radians(angle)
    dx, dy = math.sin(a), -math.cos(a)
    H, W = low.shape[:2]
    for y in range(H):
        for x in range(W):
            u = (x - cx) * dx + (y - cy) * dy
            v = abs((x - cx) * dy - (y - cy) * dx)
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
    low[37:40, 111:114, :3] = (214, 160, 58)
    low[38, 112, :3] = (250, 220, 130)
    return low


def loft_blank(low):
    """The face from behind with its hands taken off: every pixel inside the ticks takes the face's own colour at its
    distance from the middle (the glow is the same all the way round)."""
    c = (239.8, 101.2)
    yy, xx = np.mgrid[0 : low.shape[0], 0 : low.shape[1]]
    r = np.hypot(xx - c[0], yy - c[1])
    lum = low[..., :3].astype(int).sum(2)
    out = low.copy()
    clean = lum > 560
    for k in range(0, 55):
        ring = (r >= k) & (r < k + 1)
        near = (r >= k - 2) & (r < k + 3) & clean
        if near.any():
            fill = np.median(low[near][:, :3], axis=0)
            bad = ring & ~clean
            out[bad, :3] = fill
            soft = ring & (lum < 640)  # the hands' own soft edges
            out[soft, :3] = fill
    return out


def loft(low):
    low = loft_blank(low)
    c = (239.8, 101.2)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', 'loft_nohands.png'))
    ray(low, c, 150.5, -8, 34, 3.4, INK, tip=5)
    ray(low, c, 6, -12, 52, 3.0, INK, tip=3)
    ray(low, c, 6, -3, 3, 7, INK)
    return low


def garden(low):
    """The hand mirror thrown on the heap lies face down: its cracked glass becomes the plain wooden back with a
    batten and two nails (the concept's clue; Gemini drew it glass up)."""
    H, W = low.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    import math

    cx, cy, a = 448.4, 222.6, math.radians(17)
    u = (xx - cx) * math.cos(a) + (yy - cy) * math.sin(a)
    v = -(xx - cx) * math.sin(a) + (yy - cy) * math.cos(a)
    px = low[..., :3].astype(int)
    pale = ((u / 13) ** 2 + (v / 19) ** 2 <= 1) & (px[..., 1] >= px[..., 0] - 8) & (px.sum(2) > 250)  # its glass, to the frame
    glass = ndimage.binary_opening(ndimage.binary_closing(((u / 9.4) ** 2 + (v / 13.6) ** 2 <= 1) | pale, iterations=2), iterations=2)
    rim = glass & ~ndimage.binary_erosion(glass)
    wood = np.array([(122, 82, 58), (104, 68, 52), (138, 96, 66)])
    grain = (np.round(u * 0.9 + np.sin(v * 0.35) * 0.8).astype(int)) % 4
    for y, x in zip(*np.nonzero(glass)):
        low[y, x, :3] = wood[{0: 1, 1: 0, 2: 0, 3: 2}[grain[y, x]]]
        if abs(v[y, x]) < 1.6:
            low[y, x, :3] = (84, 54, 46)
        if abs(v[y, x] + 1.6) < 0.6:
            low[y, x, :3] = (156, 112, 76)
        if rim[y, x]:
            low[y, x, :3] = (74, 48, 46)
    for nu in (-5.5, 5.5):
        n = np.hypot(u - nu, v) < 0.75
        low[n, :3] = (196, 196, 206)
    # a crack right across the back
    cr = glass & (np.abs(u - (v * 0.45 + np.sin(v * 1.1) * 1.1)) < 0.55)
    low[cr, :3] = (44, 28, 38)
    return low


def kingdom(low):
    # the same minute to seven on the far-off tower: Gemini drew twelve
    c = (111.3, 98.8)
    yy, xx = np.mgrid[0 : low.shape[0], 0 : low.shape[1]]
    r = np.hypot(xx - c[0], yy - c[1])
    low[r < 6.6, :3] = (246, 236, 214)
    ray(low, c, 209.5, 0, 4, 1.3, (52, 34, 44))
    ray(low, c, 354, 0, 6, 1.0, (52, 34, 44))
    return low


def ground(low, room, keep=None):
    """A room's own ground: the lower part of its ground edit (backgrounds/raw/<room>_ground.png, the same grid and the
    same place to the pixel). keep: a mask of what stays as it was first painted."""
    ed = np.array(pixgrid.fit(pixgrid.read(pixgrid.load(os.path.join(RAW, f'{room}_ground.png')))[0], (480, 270)))
    out = low.copy()
    y0 = {'garden': 150, 'cross': 150, 'bridge': 120}[room]
    out[y0:, :, :3] = ed[y0:, :, :3]
    if keep is not None:
        out[keep] = low[keep]
    return out


def cross(low):
    return ground(low, 'cross')


def bridge(low):
    # the driftwood and the sedge stand where he walks and where the troll is: out, whole pixels of the bank round them in
    yy, xx = np.mgrid[0:270, 0:480]
    bank = 186 + (xx - 226) * 0.32  # the bank's upper edge there
    sedge = (xx >= 246) & (xx < 290) & (yy >= 150) & (yy < 214)
    out = ground(low, 'bridge', keep=sedge & (yy < bank)).copy()
    rgb = out[..., :3].copy()
    sand = (rgb[..., 0] > 205) & (rgb[..., 1] > 165) & (rgb[..., 2] < 190)
    log = (xx >= 208) & (xx < 276) & (yy >= 206) & (yy < 236)
    edge = (
        214 - np.abs(xx - 240) * 0.10 + 2.2 * np.sin(xx * 0.31) + 1.4 * np.sin(xx * 0.83 + 1) + ((xx + yy) % 2) * 1.6
    )  # where the turf frays out over the sand
    both = log | (sedge & (yy >= bank))
    log = both & (yy > edge)
    grass = both & ~log
    rgb = patch_fill(
        rgb,
        log,
        (xx > 196)
        & (xx < 262)
        & (yy > 234)
        & (yy < 256)
        & ndimage.binary_opening(ndimage.binary_closing(sand, iterations=2), iterations=2),
    )
    turf = (xx > 166) & (xx < 246) & (yy > 176) & (yy < 206) & (yy > 178 + (xx - 200) * 0.32)
    out[..., :3] = patch_fill(rgb, grass, turf & ~grass)
    return out


_garden = garden


def garden(low):
    yy, xx = np.mgrid[0:270, 0:480]
    a = np.radians(17)
    u = (xx - 448.4) * np.cos(a) + (yy - 222.6) * np.sin(a)
    v = -(xx - 448.4) * np.sin(a) + (yy - 222.6) * np.cos(a)
    return _garden(ground(low, 'garden', keep=(u / 14) ** 2 + (v / 20) ** 2 <= 1))


def parlour(low):
    """The cauldron's light on the wall: a third smaller, and it dies away in dithered steps instead of a hard round edge."""
    low = low.copy()
    c = (292, 152)
    yy, xx = np.mgrid[0 : low.shape[0], 0 : low.shape[1]]
    r = np.hypot(xx - c[0], yy - c[1])
    q = low[..., :3].astype(int)
    wall = np.median(q[100:118, 330:400].reshape(-1, 3), 0)
    box = (xx >= 245) & (xx < 400) & (yy > 93) & (yy < 187)
    bay = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[yy % 4, xx % 4] / 16
    # what each ring adds to the wall is read half a pixel at a time from the clear wall over the pot, then taken off again
    clear = box & (yy < 132) & (np.abs(q - q[100:118, 252:330].reshape(-1, 3).mean(0)).sum(2) < 170) & (q.sum(2) > 130)
    for k in np.arange(30, 66, 0.5):
        ring = box & (r >= k) & (r < k + 0.5)
        up = ring & clear
        if up.sum() < 3:
            continue
        near = clear & (np.abs(r - k) < 1.2)
        m = np.median(q[near], 0)
        like = ring & (np.abs(q - m).sum(2) < 84)
        hit = like & (bay < np.clip((k - 32) / 14, 0, 1) * 1.05)
        low[hit, :3] = np.clip(wall + (q[hit] - m), 0, 255)
    # her mantel clock keeps the hour too: about seven, not four
    yy, xx = np.mgrid[0:270, 0:480]
    r = np.hypot(xx - 226, yy - 94)
    low[r < 3.6, :3] = (236, 226, 198)
    low[(r < 3.6) & (xx + yy > 322), :3] = (216, 202, 176)
    for x, y in ((226, 94), (226, 93), (226, 92), (226, 91), (225, 95), (225, 96)):
        low[y, x, :3] = (52, 24, 30)
    return low


def win_card(low):
    """The same evening as the lit green: the sky and the stone down to dusk, the dial lit warm from inside."""
    yy, xx = np.mgrid[0:270, 0:480]
    q = low[..., :3].astype(int)
    r = np.hypot(xx - 239.5, yy - 103)
    lum = q.sum(2)
    dial = (r < 85) & (q.min(2) > 206)
    lab, n = ndimage.label(dial)
    z = ndimage.sum(dial, lab, range(1, n + 1))
    dial = np.isin(lab, [i + 1 for i in range(n) if z[i] > 120])
    dial |= (
        ndimage.binary_dilation(dial, iterations=2)
        & (r < 84)
        & (q.min(2) > 150)
        & (q[..., 2] >= q[..., 0])
        & ~((xx > 262) & (yy > 80) & (yy < 175))
    )  # the hands' soft edges
    bird = (xx > 231) & (xx < 334) & (yy > 78) & (yy < 194) & ~dial & (r < 100)
    k = np.full(q.shape, (0.70, 0.60, 0.80))
    k[bird] = (0.90, 0.86, 0.92)
    out = low.copy()
    out[..., :3] = np.clip(q * k, 0, 255)
    ring = np.digitize(r + ((xx + yy) % 2) * 1.5, (34, 58, 74))
    lit = np.array([(255, 246, 206), (255, 236, 176), (252, 220, 146), (240, 196, 118)])
    out[dial, :3] = lit[ring][dial]
    gold = (r > 82) & (r < 98) & (q[..., 0] > 190) & (q[..., 0] > q[..., 2] + 60) & ~bird
    out[gold, :3] = np.clip(q[gold] * (0.98, 0.9, 0.8), 0, 255)
    return out


def stopped_fair(low):
    """One minute to seven over the juggler: the hands set, and
    his sixth ball hung over his other hand."""
    low = low.copy()
    ray(low, (240.1, 41.9), 209.5, -5, 20, 3.4, (52, 34, 44), tip=4)
    ray(low, (240.1, 41.9), 354, -7, 28, 2.6, (52, 34, 44), tip=2.6)
    yy, xx = np.mgrid[0:270, 0:480]
    m = np.hypot(xx - 180.2, yy - 129.8) <= 9
    q = low[..., :3].copy()
    src = np.argwhere(m)
    for y, x in src:
        low[y + 28, x - 14, :3] = q[y, x]
    return no_birds(low)


def no_birds(low):
    """Nothing alive hangs still in a stopped picture: animals never kept the hours. The three painted pigeons go (they fly
    across as sprites/pigeon_fly.png, cut from this drawing), whole pixels of the same rows of sky in their place, and the
    bunting one of them hid is hung again from its own next flags."""
    out = low.copy()
    H = lambda x0, x1, y0, y1, dx: out.__setitem__((slice(y0, y1), slice(x0, x1)), low[y0:y1, x0 + dx : x1 + dx])
    H(12, 54, 69, 88, 42)
    H(12, 54, 107, 118, 94)
    for y in range(86, 108):
        out[y, 12:54] = out[108 + (y * 3) % 7, 12:54]
    H(62, 102, 107, 152, 43)
    for y in range(131, 174):
        for x in range(11, 56):
            if y < 160 + x * 0.48:
                out[y, x] = low[y, x + 94]
    for y in range(86, 107):  # the string, then white, red, white
        for x in range(12, 54):
            if y == round(91 + (x - 12) * 0.085):
                out[y, x, :3] = (42, 8, 14)
    for x0, dx, dy in ((68, -54, -2), (79, -52, 1), (68, -26, 1)):
        for y in range(92, 108):
            for x in range(x0, x0 + 12):
                q = low[y, x, :3].astype(int)
                sky = q[0] > 225 and 120 < q[1] < 224 and q[2] < 178
                if not sky:
                    out[y + dy, x + dx] = low[y, x]
    return out


def pan_face(low):
    """What she sees in his pan: her own skin again under the green light (Gemini dyed it leaf green), so it is her at once."""
    out = low.copy()
    q = low[..., :3].astype(int)
    r, g, b = q[..., 0], q[..., 1], q[..., 2]
    yy, xx = np.mgrid[0:270, 0:480]
    head = (np.hypot(xx - 240, yy - 134) < 99) & (xx > 184) & (xx < 294) & (yy > 80) & (yy < 234) & ~((xx < 206) & (yy > 150))
    skin = head & (g > b + 26) & (r > b + 8) & (r > g * 0.55)
    skin = ndimage.binary_opening(skin, np.ones((2, 2))) | (skin & ndimage.binary_dilation(ndimage.binary_opening(skin, np.ones((2, 2)))))
    lum = (r + g + b) / 3
    warm = np.stack([lum * 1.42 + 10, lum * 1.06, lum * 0.84], -1)
    out[skin, :3] = np.clip(warm * 0.72 + q * 0.28, 0, 255)[skin]
    return out


FIX = {
    'pan_face': pan_face,
    'win_card': win_card,
    'stopped_fair': stopped_fair,
    'cross': cross,
    'bridge': bridge,
    'parlour': parlour,
    'intro_kingdom': kingdom,
    'green': green,
    'loft': loft,
    'garden': garden,
}
done = []
for v in ROOMS:
    raw = os.path.join(RAW, f'{v}.png')
    if not os.path.exists(raw):
        continue
    if v != 'green':
        ok, cell, ref = pixgrid.same_grid(raw, anchor)
        if not ok:
            sys.exit(
                f'backgrounds/raw/{v}.png is on a {cell:.2f}-pixel grid, the anchor room on {ref:.2f}: re-prompt it, never resample it'
            )
    low, _ = pixgrid.read(pixgrid.load(raw))
    low = np.array(pixgrid.fit(low, (480, 270)))
    os.makedirs(os.path.join(SCN, 'backgrounds', 'source'), exist_ok=True)
    if v in FIX:
        low = FIX[v](low)
    # 768 rows hold 268 game rows: the last two are the two above, turned and moved along, never one row three times
    low[268] = np.roll(low[266], 3, axis=0)
    low[269] = np.roll(low[265], -4, axis=0)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', f'{v}_low.png'))
    Image.fromarray(pixgrid.upscale(low, 4)).save(os.path.join(SCN, 'backgrounds', f'{v}.webp'), lossless=True)
    done.append(v)
# the green an hour on, for the end: the same place to the pixel, its clock striking seven
dusk = np.array(pixgrid.fit(pixgrid.read(pixgrid.load(os.path.join(RAW, 'green_dusk.png')))[0], (480, 270)))
yy, xx = np.mgrid[0:270, 0:480]
face = np.hypot(xx - 112, yy - 38)
q = dusk[..., :3].astype(int)
inner = face < 20
pale = np.median(q[(face > 12) & (face < 17) & (q.sum(2) > 400)], 0)
dusk[inner & (q.sum(2) < pale.sum() - 40), :3] = pale
dusk[inner & (q[..., 0] > q[..., 2] + 6), :3] = pale
# somebody has lit the works: the dial glows from inside, brightest at its middle, and warms its own rim
stp = np.digitize(face + ((xx + yy) % 2) * 1.2, (8, 13, 17.5))
lit = np.array([(255, 244, 196), (255, 232, 160), (250, 212, 130), (232, 180, 98)])
q = dusk[..., :3].astype(int)
glass_ = (face < 21.5) & (q[..., 2] > q[..., 0] - 4) & (q.sum(2) > 330)
glass_ = ndimage.binary_closing(glass_, iterations=1) | (face < 19)
mark = (face > 15) & (face < 21) & (q.sum(2) < 260)
dusk[glass_ & ~mark, :3] = lit[stp][glass_ & ~mark]
dusk[mark, :3] = (70, 42, 44)
rimg = (face >= 20.5) & (face < 26.5) & (q.sum(2) > 330) & ~glass_
dusk[rimg, :3] = np.clip(q[rimg] * (1.22, 1.08, 0.8), 0, 255)
ray(dusk, (112.0, 38.0), 210, -3, 12, 2.4, (40, 28, 40), tip=2.6)
ray(dusk, (112.0, 38.0), 0, -4, 18, 1.8, (40, 28, 40))
dusk[37:40, 111:114, :3] = (214, 160, 58)
dusk[268] = np.roll(dusk[266], 3, axis=0)
dusk[269] = np.roll(dusk[265], -4, axis=0)
pixgrid.save(dusk, os.path.join(SCN, 'backgrounds', 'source', 'green_dusk_low.png'))
Image.fromarray(pixgrid.upscale(dusk, 4)).save(os.path.join(SCN, 'backgrounds', 'green_dusk.webp'), lossless=True)
done.append('green_dusk')
print(f'rooms on the game grid: {", ".join(done) or "none yet"}')
