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
from fair_balls import BALLS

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


KNIT = (145, 1)  # from the window's chair to this one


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
    # and past the last of those steps the old edge still showed as a thin arc: that band is papered over from the clean wall by the chair
    for y in range(94, 187):
        for x in range(245, 353):
            v = low[y, x, :3].astype(int)
            if x >= 330 and y >= 138:  # her chair's arm
                continue
            if r[y, x] > 45.5 and np.abs(v - wall).sum() < 95 and v.sum() > 150:
                u, w = (x - 245) % 76, (y - 94) % 100
                low[y, x, :3] = low[63 + (w if w < 50 else 99 - w), 357 + (u if u < 38 else 75 - u), :3]
    # her mantel clock keeps the hour too: about seven, not four
    yy, xx = np.mgrid[0:270, 0:480]
    r = np.hypot(xx - 226, yy - 94)
    low[r < 3.6, :3] = (236, 226, 198)
    low[(r < 3.6) & (xx + yy > 322), :3] = (216, 202, 176)
    for x, y in ((226, 94), (226, 93), (226, 92), (226, 91), (225, 95), (225, 96)):
        low[y, x, :3] = (52, 24, 30)
    # her three mirrors are nailed to the wall, twelve nails to a mirror, not hung from a hook on a wire
    low[62 - 26 : 42, 262:350, :3] = low[62 - 34 : 34, 262:350, :3]
    low[47:87, 297:315, :3] = low[47:87, 263:281, :3]  # plain backs all three, as they are through her window
    for x0, x1 in ((258, 286), (292, 319), (325, 353)):
        spots = [(x, y) for y in (44, 88) for x in np.linspace(x0 + 2, x1 - 2, 4).round().astype(int)]
        spots += [(x, y) for x in (x0 + 2, x1 - 2) for y in (59, 74)]
        for x, y in spots:
            low[y, x, :3] = (222, 214, 206)
            low[y + 1, x, :3] = (44, 26, 36)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', 'parlour_bare.png'))  # the chair bare: what shows of it through her door
    # her knitting is where she threw it down: over the chair, cut from the view through her window
    w = np.array(pixgrid.fit(pixgrid.read(pixgrid.load(os.path.join(SCN, 'closeups/raw/window_clean.png')))[0], (480, 270)))[
        0:268, 72:408, :3
    ].astype(int)
    box = np.zeros(w.shape[:2], bool)
    box[150:240, 203:274] = True
    green = box & (w[..., 1] > w[..., 0] + 8) & (w[..., 1] > w[..., 2] + 4)
    lab, n = ndimage.label(ndimage.binary_closing(green, iterations=1))
    sizes = ndimage.sum(green, lab, range(1, n + 1))
    knit = np.isin(lab, [i + 1 for i in range(n) if sizes[i] > 150])
    knit = ndimage.binary_fill_holes(knit)
    knit |= ndimage.binary_dilation(knit) & box & (w.sum(2) < 150)  # with its own outline
    for y, x in zip(*np.nonzero(knit)):
        low[y + KNIT[1], x + KNIT[0], :3] = np.clip(w[y, x] * (0.92, 0.94, 1.0), 0, 255)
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


def fair_wall(low):
    """The green under the clock with nothing in the air: a bush out of its own trees over the seam between the cottage
    and the tower's foot, and the hands set at one minute to seven."""
    out = low.copy()
    yy, xx = np.mgrid[0:270, 0:480]
    r = np.random.default_rng(5)
    bush = np.zeros((270, 480), bool)
    domes = ((147, 224, 12), (158, 219, 11), (168, 232, 12), (176, 246, 11), (140, 242, 13), (156, 246, 24), (180, 262, 12), (138, 262, 14))
    for x, y, k in domes:
        bush |= np.hypot(xx - x, (yy - y) * 1.08) <= k
        for a in np.arange(0, 6.28, 5.2 / k):  # leaf by leaf round its edge
            bush |= np.hypot(xx - x - (k - 0.5) * np.cos(a), yy - y - (k - 0.5) * np.sin(a)) <= 1.2 + r.random() * 1.3
    was = low[..., :3].astype(int)
    bush &= ~(
        (was[..., 0] > 120) & (was[..., 0] > was[..., 2] + 60) & (xx > 160) & (yy < 238) & (yy - 205 < (xx - 158) * 1.1)
    )  # his sleeve goes in front
    leaf, shade, deep, lit = (50, 70, 66), (38, 46, 58), (28, 28, 46), (74, 98, 78)
    out[bush, :3] = leaf
    for x, y, k in domes:  # each clump lit from the low sun behind it, dark at its foot
        d = np.hypot(xx - x, yy - y)
        out[bush & (d <= k) & (yy > y + k * 0.35 + ((xx * 7 + yy * 3) % 5) * 0.8), :3] = shade
    out[bush & (yy > 254 + ((xx * 5) % 7) * 0.7), :3] = deep
    for _ in range(70):  # leaves
        x, y = int(r.integers(132, 188)), int(r.integers(210, 266))
        c = lit if y < 236 else leaf if y < 252 else shade
        for dx, dy in ((0, 0), (1, 0), (2, 1), (-1, 1)):
            if bush[y + dy, x + dx]:
                out[y + dy, x + dx, :3] = c
    rim = bush & ~ndimage.binary_erosion(bush)
    out[rim & (yy < 262), :3] = (30, 40, 48)
    ray(out, (240.1, 41.9), 209.5, -5, 20, 3.4, (52, 34, 44), tip=4)
    ray(out, (240.1, 41.9), 354, -7, 28, 2.6, (52, 34, 44), tip=2.6)
    return out


def stopped_fair(low):
    """One minute to seven over the juggler, all six in the air. The balls are cut from the first drawing of it; the
    picture without them (stopped_fair_air) and the ball by itself (build_props.py, fair_ball) are what the last film uses, where
    one of the six may be missing."""
    out = fair_wall(low)
    was = np.array(pixgrid.fit(pixgrid.read(pixgrid.load(os.path.join(RAW, 'source', 'stopped_fair_v2.png')))[0], (480, 270)))
    yy, xx = np.mgrid[0:270, 0:480]
    air.append(out.copy())
    disc = np.hypot(xx - 205, yy - 96) <= 8.7
    ball = was[87:106, 196:215].copy()
    m = disc[87:106, 196:215]
    for x, y in BALLS:
        for dy, dx in np.argwhere(m):
            out[y - 9 + dy, x - 9 + dx, :3] = ball[dy, dx, :3]
    return out


air = []
FIX = {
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
for low in air:
    low[268], low[269] = np.roll(low[266], 3, axis=0), np.roll(low[265], -4, axis=0)
    Image.fromarray(pixgrid.upscale(low, 4)).save(os.path.join(SCN, 'backgrounds', 'stopped_fair_air.webp'), lossless=True)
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
