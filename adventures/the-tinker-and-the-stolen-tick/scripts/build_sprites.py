#!/usr/bin/env python3
"""Every sprite, portrait and icon, from the raw sheets (sprites/raw/, items/raw/) to the game's 480x270 pixel grid.

Each sheet is keyed (#0000FF), cut into figures (connected pieces) and READ at the step that makes the figure its size in
the game, one value per cell at the cell's centre (advkit.pixgrid: never averaged, never resampled), so one sprite pixel is
one room pixel at `scale: 2.0`. Jory is HERO_H = 88 game pixels.

Writes sprites/<name>.png with its sidecar JSON (advkit.sprites.save_sheet; build_adventure.py reads it), sprites/jory.json
(each of his sets, with the hand's offset from his feet), portraits/<who>.png and items/<item>.png.

The far-leg half of the side walk is made in code (walk_legs.py, Follow the Water's method): the legs' tones traded, the
upper body of the passing frame laid over it so the near arm is not thrown back on both strides. The front and back rows
take their legs from sprites/raw/jory_front_back.png and everything above the hem from the model sheet.
"""

import json
import math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S
from walk_legs import swap_arms, swap_legs, far_pass, mirror_legs, swing_hand, lift, bob

os.chdir(SCN)
HERO_H, SCALE, OUT = 88, 2.0, (24, 20, 30)
os.makedirs('portraits', exist_ok=True)


# ── reading ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def key(path):
    """(rgb, mask): the figure is what is not the key's blue, nor the navy ground shadow Gemini sometimes lays on it."""
    rgb = S.load_rgb(path).astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    blue = (b > 90) & (b - np.maximum(r, g) > 62) & (r < 90)
    navy = (b - np.maximum(r, g) > 26) & (r < 46) & (g < 60) & (b > 58)
    navy = ndimage.binary_opening(navy, iterations=3)  # a shadow is a broad flat patch, an outline is not
    return rgb.astype(np.uint8), ~(blue | navy)


SHEETS = {}


def sheet_of(name):
    if name not in SHEETS:
        path = f'items/raw/{name}.png' if name == 'items' else f'sprites/raw/{name}.png'
        rgb, mask = key(path)
        SHEETS[name] = (rgb, ndimage.binary_opening(mask, iterations=1))
    return SHEETS[name]


def grab(name, box, step, fix=None, loose=True, fill=False):
    """The figure inside `box` (x0, y0, x1, y1 on the raw sheet) read at `step` raw pixels a cell. loose: everything in
    the box; else only its biggest piece. fix(rgb) mends the raw colours first."""
    rgb, mask = sheet_of(name)
    x0, y0, x1, y1 = box
    rgb = rgb.copy()
    m = np.zeros(mask.shape, bool)
    m[y0:y1, x0:x1] = mask[y0:y1, x0:x1]
    lab, n = ndimage.label(m, np.ones((3, 3)))
    size = ndimage.sum(m, lab, range(1, n + 1))
    keep = [i + 1 for i in range(n) if size[i] >= (60 if loose else size.max())]
    m = np.isin(lab, keep)
    if fill:  # True: every hole; a box: only the glass inside it
        h = ndimage.binary_fill_holes(m)
        fx = (0, 0, m.shape[1], m.shape[0]) if fill is True else fill
        m[fx[1] : fx[3], fx[0] : fx[2]] = h[fx[1] : fx[3], fx[0] : fx[2]]
    if fix:
        rgb = fix(rgb)
    rgba = np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)])[y0:y1, x0:x1]
    g = P.grid_of(sheet_of(name)[0], step)
    return clean(S.crop_to_content(P.cells(rgba, g, off=(y0, x0))))


def clean(c):
    c = np.array(c, copy=True)
    rgb = c[..., :3].astype(int)
    a = c[..., 3] > 0
    edge = a & ndimage.binary_dilation(~a, np.ones((3, 3)))
    spill = a & (rgb[..., 2] - rgb[..., :2].max(2) > 72) & (rgb[..., 0] < 90)
    spill |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 20) & (rgb.sum(2) < 260)
    c[spill, :3] = OUT
    lab, n = ndimage.label(a, np.ones((3, 3)))  # single stray cells
    if n > 1:
        s = ndimage.sum(a, lab, range(1, n + 1))
        c[np.isin(lab, [i + 1 for i in range(n) if s[i] < 3]), 3] = 0
    return c


def ramp(rgb, m, colours):
    """Recolour the pixels m by brightness rank into `colours` (dark to light)."""
    out = rgb.copy()
    if m.any():
        l = rgb[m].astype(int).sum(1)
        lo, hi = np.percentile(l, 4), np.percentile(l, 96)
        k = np.clip((l - lo) / max(1, hi - lo) * len(colours), 0, len(colours) - 1).astype(int)
        out[m] = np.array(colours, np.uint8)[k]
    return out


HAIR = [(58, 32, 30), (96, 50, 36), (128, 70, 44), (158, 92, 54)]


def brown_hair(*box):
    """Gemini kept the old man's grey hair on the frames after it: back to chestnut, inside the head's own box."""
    x0, y0, x1, y1 = box

    def f(rgb):
        r, g, b = (rgb[..., i].astype(int) for i in range(3))
        m = np.zeros(r.shape, bool)
        m[y0:y1, x0:x1] = True
        return ramp(rgb, m & (abs(r - g) < 26) & (abs(g - b) < 30) & (r + g + b > 210), HAIR)

    return f


def silver_pan(rgb):
    """The skillet he raises is the scoured one: its dark inside becomes a mirror with a band of light across it."""
    out = rgb.copy()
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    m = np.zeros(r.shape, bool)
    m[722:792, 896:950] = True
    m &= (abs(r - g) < 22) & (r + g + b > 70) & (r + g + b < 330) & (b - r < 40)
    yy, xx = np.mgrid[0 : r.shape[0], 0 : r.shape[1]]
    band = (xx + yy) % 1000
    d = (xx - 896) + (yy - 722)
    pal = np.array([(120, 134, 160), (164, 180, 200), (206, 220, 232), (250, 252, 255), (190, 206, 222), (146, 160, 184)], np.uint8)
    out[m] = pal[np.clip(d[m] // 21, 0, 5)]
    return out


def seeds_not_jam(rgb):
    out = rgb.copy()
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    m = np.zeros(r.shape, bool)
    m[826:876, 248:300] = True
    return ramp(out, m & (r > g + 35) & (r > b + 5), [(176, 150, 106), (222, 202, 150), (250, 240, 214)])


def feet_mid(c, rows=5):
    """The middle of what stands on the ground."""
    a = c[..., 3] > 0
    b = np.nonzero(a.any(1))[0].max()
    xs = np.nonzero(a[max(0, b - rows + 1) : b + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2


def boxed(cells, at=None, pad=1):
    """Equal frames, each figure's ground point (at[i], default its feet) on the frame's bottom centre."""
    at = [feet_mid(c) if at is None or at[i] is None else at[i] for i, c in enumerate(cells)]
    half = int(np.ceil(max(max(p, c.shape[1] - p) for p, c in zip(at, cells)))) + pad
    H = max(c.shape[0] for c in cells) + pad
    out = []
    for p, c in zip(at, cells):
        f = np.zeros((H, half * 2, 4), np.uint8)
        x = int(round(half - p))
        x = min(max(0, x), half * 2 - c.shape[1])
        f[H - c.shape[0] :, x : x + c.shape[1]] = c
        out.append(f)
    return out


def hand(c):
    """The reaching hand, in game pixels from the feet: (ahead, up)."""
    a = c[..., 3] > 0
    r, g, b = (c[..., i].astype(int) for i in range(3))
    skin = a & (r > 150) & (r > g + 35) & (g > b)
    H, W = a.shape
    xs = np.nonzero(skin.any(0))[0]
    if not len(xs):
        return None
    x = xs.max()
    y = int(np.median(np.nonzero(skin[:, max(0, x - 2) : x + 1].any(1))[0]))
    return [int(x - W // 2), int(H - y)]


def defringe(f):
    """The key's blue left on an outline goes to the outline's own dark violet."""
    f = f.copy()
    a = f[..., 3] > 0
    edge = a & ndimage.binary_dilation(~a, np.ones((3, 3)))
    q = f[..., :3].astype(int)
    f[edge & (q[..., 2] - q[..., :2].max(2) > 34), :3] = (58, 46, 76)
    return f


JORY = {}


def hero(name, cells, fps=0, directions=('right',), loop=None, at=None, rows=1, **kw):
    """One of Jory's own sprite sets."""
    fr = [defringe(f) for f in boxed(cells, at)]
    n = len(fr) // rows
    grid = [fr[i * n : (i + 1) * n] for i in range(rows)]
    extra = {} if loop is None else {'loop': loop}
    S.save_sheet(grid if rows > 1 else grid[0], f'sprites/jory_{name}.png', frame_rate=fps, scale=SCALE, **extra)
    JORY[name] = {
        'file': f'sprites/jory_{name}.png',
        'columns': n,
        'rows': rows,
        'frame_rate': fps,
        'frame_width': fr[0].shape[1],
        'frame_height': fr[0].shape[0],
        'directions': list(directions),
        **extra,
        **kw,
        'hand': [hand(f) for f in fr],
    }
    return fr


def other(name, cells, fps=0, at=None, box=True, **kw):
    fr = boxed(cells, at) if box else cells
    S.save_sheet(fr, f'sprites/{name}.png', frame_rate=fps, scale=SCALE, **kw)
    return fr


def shift(c, rows, dx=0, dy=0):
    """The rows [a, b) of a cell moved in whole pixels (a tug, a rub, a nod)."""
    out = np.array(c, copy=True)
    a, b = rows
    band = np.zeros_like(c)
    band[a:b] = c[a:b]
    moved = np.zeros_like(c)
    H, W = c.shape[:2]
    ys, xs = np.nonzero(band[..., 3])
    y2, x2 = ys + dy, xs + dx
    ok = (y2 >= 0) & (y2 < H) & (x2 >= 0) & (x2 < W)
    moved[y2[ok], x2[ok]] = band[ys[ok], xs[ok]]  # never wraps round
    out[a:b] = 0
    m = moved[..., 3] > 0
    out[m] = moved[m]
    if dy > 0:
        out[a : a + dy] = np.where(out[a : a + dy, :, 3:] > 0, out[a : a + dy], c[a : a + dy])
    if dy < 0:
        out[b + dy : b] = np.where(out[b + dy : b, :, 3:] > 0, out[b + dy : b], c[b + dy : b])  # no gap left at the seam
    return out


def reach_out(c, x_from, dx=0, dy=0):
    """The arm ahead of column x_from moved in whole pixels, the sleeve stretched by the column beside it."""
    out = np.array(c, copy=True)
    arm = out[:, x_from:].copy()
    out[:, x_from:] = 0
    pad = np.pad(arm, ((max(0, dy), max(0, -dy)), (0, 0), (0, 0)))
    pad = pad[: c.shape[0]] if dy >= 0 else pad[-dy:]
    out[:, x_from:] = pad
    return out


def swung(c, x0, x1, y0, y1, dy):
    """An arm swung about its shoulder: the cells ahead of column x0 in the rows [y0, y1) go down by dy at column x1, less
    nearer the shoulder, a whole column at a time."""
    out = np.array(c, copy=True)
    out[y0:y1, x0:] = 0
    for x in range(x0, c.shape[1]):
        d = int(round(dy * min(1, (x - x0) / (x1 - x0))))
        for y in np.nonzero(c[y0:y1, x, 3])[0] + y0:
            if 0 <= y + d < c.shape[0]:
                out[y + d, x] = c[y, x]
    return out


def breath(c):
    """A breath: everything above the belt a pixel up, the belt row doubled."""
    c = np.concatenate([np.zeros((1,) + c.shape[1:], np.uint8), c])
    a = c[..., 3] > 0
    ys = np.nonzero(a.any(1))[0]
    cut = ys[0] + int((ys[-1] - ys[0]) * 0.5)
    out = c.copy()
    out[ys[0] - 1 : cut] = c[ys[0] : cut + 1]
    return out


# ── Jory ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
K = 680 / HERO_H
front = grab('jory_model', (60, 50, 350, 760), K)
side = grab('jory_model', (520, 50, 800, 760), K)
back = grab('jory_model', (1020, 50, 1320, 760), K)


def face(c):
    """The face players see most: at one cell in eight the sheet's pupil and mouth fell between the cells. Both eyes, the
    brows and the mouth set by hand, one pixel each, measured from the whites Gemini drew."""
    c = c.copy()
    w = np.argwhere(c[8:18, :, :3].min(2) > 235)
    y = int(w[0][0]) + 8
    x = int(w[:, 1].min())
    dark, lash, white, lip = (38, 24, 40), (92, 46, 36), (250, 246, 240), (168, 84, 74)
    for i, col in ((0, white), (1, dark), (5, white), (6, dark)):
        c[y, x + i, :3] = col
    for i in (0, 1, 5, 6):
        c[y - 1, x + i, :3] = lash
    skin = c[y + 2, x + 3, :3].copy()
    for i in range(1, 6):
        c[y + 5, x + i, :3] = skin
    for i in (2, 3, 4):
        c[y + 5, x + i, :3] = lip
    for i in (0, 6):
        c[y + 2, x + i, :3] = (222, 140, 104)  # freckles
    face.at = (x + 3, y + 5)
    return c


front = face(front)
hero('idle', [front, breath(front), side, breath(side), back, breath(back)], fps=1.6, directions=('down', 'right', 'up'), rows=3)

KW = 588 / HERO_H
A, B, C, D = [grab('jory_walk', b, KW) for b in ((40, 40, 360, 665), (445, 40, 690, 665), (835, 40, 1150, 665), (1240, 40, 1480, 665))]


def cloth(rgb, a):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]  # brown breeches, lit and in shade; not the boots' olive, not skin
    return (r > g + 12) & (r > b) & (r < 172) & (r + g + b > 90) & (r + g + b < 380)


LEGS = dict(cloth=cloth, near='auto', legs_from=0.64, boots_from=0.87)


def torso_over(legs, body, frac=0.555):
    """`legs`' lower part under `body`'s upper part, the two lined up on the head."""
    H = max(legs.shape[0], body.shape[0])
    W = max(legs.shape[1], body.shape[1]) + 30

    def put(c, x):
        f = np.zeros((H, W, 4), np.uint8)
        f[H - c.shape[0] :, x : x + c.shape[1]] = c
        return f

    def nose(c):
        a = c[: int(c.shape[0] * 0.2), :, 3] > 0
        return np.nonzero(a.any(0))[0].max()

    xl = 15
    f = put(legs, xl)
    g = put(body, xl + nose(legs) - nose(body))
    cut = int(H * frac)
    out = f.copy()
    out[:cut] = g[:cut]
    r, gg, b = (g[..., i].astype(int) for i in range(3))
    low = np.zeros((H, W), bool)
    low[cut : int(H * 0.68)] = True
    sk = low & (g[..., 3] > 0) & (r > 140) & (r > gg + 35) & (gg > b)  # the hanging hand comes down over the hip
    sk = ndimage.binary_dilation(sk, np.ones((3, 3))) & low & (g[..., 3] > 0)
    out[sk] = g[sk]
    return S.crop_to_content(out)


def biggest(c):
    lab, n = ndimage.label(c[..., 3] > 0, np.ones((3, 3)))
    s = ndimage.sum(c[..., 3] > 0, lab, range(1, n + 1))
    c = c.copy()
    c[lab != int(np.argmax(s)) + 1, 3] = 0
    return S.crop_to_content(c)


def far_stride(c):
    """The other foot's stride: the drawn one with its legs' colours and its hands' colours traded, so his arms swing on
    both steps; and the thigh now in the light rounded again, darker along its underside."""
    hands = lambda p: (p[..., 0] > 130) & (p[..., 0] > p[..., 1] + 25) & (p[..., 2] > 80)
    was = c[..., :3].astype(int)
    c = swap_arms(swap_legs(c, 'contact', **{**LEGS, 'levels': 8}), hands)
    lit = (np.abs(c[..., :3].astype(int) - was).sum(2) > 0) & (c[..., 0] > 105) & (c[..., 2] < 80)
    lit &= np.arange(c.shape[0])[:, None] > int(c.shape[0] * 0.6)
    lit[:, c.shape[1] // 2 + 4 :] = False
    lit = ndimage.binary_opening(ndimage.binary_closing(lit), np.ones((2, 2)))
    below = lit & ~np.pad(lit, ((0, 2), (0, 0)))[2:]
    c[below, :3] = (92, 54, 44)
    c[below & ~np.pad(lit, ((0, 1), (0, 0)))[1:], :3] = (72, 40, 42)
    return c


def boots_clean(c):
    """No speck of stocking or skin left on a boot."""
    low = np.arange(c.shape[0])[:, None] > int(c.shape[0] * 0.9)
    c[low & (c[..., 3] > 0) & (c[..., 0] > 100), :3] = (70, 48, 52)
    return c


C2 = far_stride(A)
D2 = boots_clean(far_pass(B, A, cloth))


def legs_under(body, box, hem=455, flip=False):
    """The front and back walk: the model sheet's body, the walk sheet's legs from the hem down."""
    x0, x1 = box
    leg = grab('jory_front_back', (x0, hem, x1, 645), 575 / HERO_H, loose=True)
    if flip:
        leg = S.mirror(leg)
    out = body.copy()
    h0 = leg.shape[0]
    H = body.shape[0]
    out[H - h0 :] = 0
    mid = lambda c: np.nonzero((c[..., 3] > 0).any(0))[0]
    bx = mid(body[H - h0 : H - h0 + 3])
    lx = mid(leg[:3])
    x = int(round((bx.min() + bx.max()) / 2 - (lx.min() + lx.max()) / 2))
    x = max(0, min(x, body.shape[1] - leg.shape[1]))
    m = leg[..., 3] > 0
    out[H - h0 :, x : x + leg.shape[1]][m] = leg[m]
    return out


f1 = legs_under(front, (55, 200))
f3 = legs_under(front, (445, 590))
b1 = legs_under(back, (1010, 1140), hem=398)
b3 = legs_under(back, (1010, 1140), hem=398, flip=True)


def tread(c, fore, d, lean):
    """A stride to or from us: one hand swung toward us, the other away, the hips a row low, the shoulders over the standing leg."""
    c = swing_hand(swing_hand(c, fore, d), 'left' if fore == 'right' else 'right', -d)
    c = bob(c, -1)
    return shift(np.pad(c, ((0, 0), (1, 1), (0, 0))), (0, int(c.shape[0] * 0.5)), dx=lean)


down = [tread(f1, 'right', 2, -1), front, tread(f3, 'left', 2, 1), front]
up = [tread(b1, 'right', 2, -1), back, tread(b3, 'left', 2, 1), back]
mid = lambda c: feet_mid(c, rows=3)


def hip(c):
    a = c[int(c.shape[0] * 0.5) : int(c.shape[0] * 0.6), :, 3] > 0
    xs = np.nonzero(a.any(0))[0]
    return (xs.min() + xs.max()) / 2


def nose_at(c, ref=side):
    a = lambda q: np.nonzero((q[: int(q.shape[0] * 0.2), :, 3] > 0).any(0))[0].max()
    return a(c) - (a(ref) - feet_mid(ref))


walk_at = [nose_at(c) for c in (A, B, C2, D2)] + [c.shape[1] / 2 for c in down] + [c.shape[1] / 2 for c in up]
w = hero('walk', [A, B, C2, D2, *down, *up], fps=5.6, directions=('right', 'down', 'up'), rows=3, at=walk_at)
foot = lambda c: np.nonzero((c[-4:, :, 3] > 0).any(0))[0]
JORY['walk']['stride_px'] = int(np.ptp(foot(A)))

KA, KB, KD, KE = 313 / HERO_H, 309 / HERO_H, 318 / HERO_H, 357 / HERO_H
pa = lambda box, **k: grab('jory_poses_a', box, KA, **k)
pb = lambda box, **k: grab('jory_poses_b', box, KB, **k)
pluck = pa((80, 10, 280, 345))
kneel = pa((395, 90, 630, 345))
wind = pa((730, 25, 965, 345))
thrown = pa((45, 350, 300, 685))
pull = pa((410, 355, 645, 685))
scrub = pa((750, 365, 975, 690))
scatter = pa((65, 695, 305, 1024), fix=seeds_not_jam)
hide = pa((420, 760, 590, 1024))
raise_ = pa((760, 698, 960, 1024), fix=silver_pan)


def no_ball(c):
    c = c.copy()
    r, g, b = (c[..., i].astype(int) for i in range(3))
    left = np.zeros(r.shape, bool)
    left[: int(c.shape[0] * 0.24), : int(c.shape[1] * 0.16)] = True
    red = left & (r > g + 60) & (r > 90) & (g < 95)
    red = ndimage.binary_dilation(red, np.ones((3, 3))) & left & (red | (r + g + b < 150))
    c[red, 3] = 0
    return clean(c)


thrown = no_ball(thrown)
hero('pluck', [pluck])
hero('kneel', [kneel])
hero('throw', [wind, thrown], fps=2.2, loop=False)
hero('hide', [hide])


def below(c, y):
    """Only what shows over the logs: everything from row y down is gone, the box and the ground point unchanged."""
    c = c.copy()
    c[y:] = 0
    return c


low_ = np.zeros_like(hide)
low_[15:] = hide[:-15]
low_ = below(low_, 26)
hero('hide_low', [np.concatenate([low_[:-1], hide[-1:]])])
_h = np.array(Image.open('sprites/jory_hide_low.png'))
_h[-1] = 0
S.save(_h, 'sprites/jory_hide_low.png')
# the second and third sheets of poses: real arms at work, the pan, the key, the jar, the mantel
KP, KQ, KR = 521 / HERO_H, 460 / HERO_H, 319 / HERO_H
pd_ = lambda *b, **k: grab('jory_poses_d', b, KP, **k)
pe = lambda *b, **k: grab('jory_poses_e', b, KQ, **k)
pf = lambda *b, **k: grab('jory_poses_f', b, KR, **k)
mid1, up_, rec = pd_(42, 57, 372, 580), pd_(385, 57, 636, 587), pd_(660, 70, 988, 588)
hero('raise_mid', [mid1])
hero('raise', [up_])
hero('recoil', [rec])
sc = [pf(66, 16, 305, 341), pf(418, 16, 616, 343), pf(720, 40, 950, 340)]
_a, _b = swung(sc[0], 38, 58, 0, 40, 5), swung(sc[2], 42, 58, 26, 64, -5)
hero('scrub', [sc[0], _a, sc[2], _b], fps=5)  # high and high again, low and low again: never the upright frame between
pl = [pf(70, 355, 298, 684), pf(390, 357, 642, 683)]
hero('pull', [pl[0], pl[1], shift(pl[1], (0, 56), dx=-2), pl[1]], fps=3)
hero('gather', [pe(40, 545, 362, 1012)])
hero('pour', [np.pad(pe(388, 568, 712, 1012), ((0, 0), (0, 16), (0, 0)))], at=[feet_mid(pe(388, 568, 712, 1012))])
STOOL = ((52, 30, 32), (112, 72, 48), (158, 106, 66), (198, 146, 92))
c1, c2 = pb((85, 30, 250, 345)), pb((430, 20, 590, 345))
turn = pb((755, 25, 955, 345))
lift_ = pb((65, 360, 255, 680))
rub = pb((355, 445, 655, 672))
sat = pb((720, 455, 972, 680))
ears = pb((70, 690, 266, 1022))
snip = pb((440, 690, 606, 1022))
scour = [grab('jory_poses_g', b, 495 / HERO_H) for b in ((15, 55, 325, 446), (360, 55, 657, 446), (680, 55, 1022, 446))]
hero('climb', [c1, c2], fps=3, directions=('up',), at=[c1.shape[1] / 2, c2.shape[1] / 2])


def leaning(c, lean):
    """The same climb on a ladder that leans: every row over by as much as the rails are at its height."""
    h, w = c.shape[:2]
    f = np.zeros((h, w + 20, 4), np.uint8)
    for y in range(h):
        dx = round((h - 1 - y) * lean)
        f[y, dx : dx + w] = c[y]
    return f


hero('climb_lean', [leaning(c1, 0.19), leaning(c2, 0.19)], fps=3, directions=('up',), at=[c1.shape[1] / 2, c2.shape[1] / 2])
hero('turn_key', [pe(717, 45, 1000, 503)])
hero('lift', [lift_])
hero('sit_up', [sat], at=[sat.shape[1] / 2])
hero('ears', [ears], directions=('down',))
hero('snip', [snip])
cap_ = lambda c: float(np.nonzero(c[1:6, :, 3].any(0))[0].mean())
hero('scour', [scour[k] for k in (0, 1, 2, 1)], fps=6, at=[cap_(scour[k]) + 8 for k in (0, 1, 2, 1)])
da = lambda box, **k: grab('jory_deaths_a', box, KD, **k)
de = lambda box, k=KE, **kw: grab('jory_deaths_b', box, k, **kw)
grey = da((80, 15, 260, 345))
old = da((425, 45, 618, 345))
dust = da((735, 215, 990, 330))
tip = da((45, 375, 305, 690), fix=brown_hair(84, 400, 150, 462))
fall = da((330, 385, 665, 625), fix=brown_hair(392, 440, 456, 520))
flat = da((655, 515, 1020, 668), fix=brown_hair(876, 556, 946, 626))
stiff = da((20, 885, 392, 988))
stone = da((435, 668, 595, 1016))
thorn = da((728, 715, 995, 1016), fix=brown_hair(866, 748, 936, 786))
KC = 309 / HERO_H
pc = lambda box, **k: grab('jory_poses_c', box, KC, **k)


def glass(*box):
    """The jar's glass came out the key's own blue: pale green glass with a light edge, by brightness, inside the jar's box."""
    x0, y0, x1, y1 = box

    def f(rgb):
        r, g, b = (rgb[..., i].astype(int) for i in range(3))
        m = np.zeros(r.shape, bool)
        m[y0:y1, x0:x1] = True
        return ramp(rgb, m & (b > r + 14) & (b >= g), [(112, 150, 150), (150, 188, 182), (188, 218, 206), (232, 246, 238)])

    return f


asleep = pc((15, 85, 465, 240), loose=False)
jar_up = pc((540, 20, 725, 345), fix=glass(664, 20, 722, 96), fill=(664, 20, 722, 96))
jar_on = pc((795, 20, 966, 345), fix=glass(918, 100, 966, 178), fill=(918, 100, 966, 178))
heave = pc((80, 380, 285, 680))
sip = pc((435, 350, 585, 682))
offer = pc((70, 685, 275, 1020))
dangle = pc((440, 694, 585, 1005))
startle = pc((780, 685, 935, 1012))
asleep = pd_(30, 705, 566, 975)
wake_ = pd_(570, 626, 992, 1002)
hero('rub_eyes', [wake_], at=[wake_.shape[1] / 2])
hero('asleep', [asleep, breath(asleep)], fps=0.8, at=[asleep.shape[1] / 2] * 2)
hero('jar_up', [jar_up])
hero('jar_on', [jar_on])
hv = grab('jory_poses_f', (80, 722, 298, 1010), KR * 1.08)
hv = np.pad(hv, ((3, 0), (0, 0), (0, 0)))
hero('heave', [hv, shift(hv, (0, 43), dy=-1), shift(hv, (0, 43), dx=-1, dy=-2), shift(hv, (0, 43), dy=-1)], fps=5)
hero('heave_up', [pe(714, 586, 998, 1012)])
hero('sip', [sip], directions=('down',))
hero('offer', [offer])
hero(
    'dangle',
    [dangle, shift(dangle, (44, dangle.shape[0]), dx=1), dangle, shift(dangle, (44, dangle.shape[0]), dx=-1)],
    fps=3,
    at=[dangle.shape[1] / 2] * 4,
)
hero('startle', [startle])
hero('grey', [grey])
hero('aging', [grey, old, dust], fps=0.8, loop=False)
hero('tip', [tip])
hero('fall', [fall], at=[fall.shape[1] / 2])
hero('flat', [flat], at=[flat.shape[1] / 2])
hero('stiff', [stiff], at=[stiff.shape[1] / 2])
hero('stone', [stone], directions=('down',))
hero('thorns', [thorn], directions=('up',), at=[thorn.shape[1] / 2])
fright = de((75, 12, 306, 378))
glaze = de((468, 42, 608, 378), KE)
gn = [de((800, 134, 926, 376), KE * f) for f in (1.25, 1.9)]
gside = de((1138, 148, 1244, 376), KE * 1.9)
hero('gnomed', [fright, glaze, gn[0], gn[1]], fps=2.2, directions=('down',), loop=False, at=[c.shape[1] / 2 for c in (fright, glaze, *gn)])
hero('fright', [fright], directions=('down',))
burst = de((44, 385, 336, 757))
clothes = de((398, 396, 676, 757))
boots = de((722, 512, 1020, 752))
boots2 = de((1046, 512, 1344, 752))
body_mid = lambda c, f: c.shape[1] * f
hero(
    'cuckooed',
    [burst, clothes, boots, boots2, boots, boots2],
    fps=2,
    loop=False,
    at=[body_mid(burst, 0.55), None, body_mid(boots, 0.48), body_mid(boots2, 0.48), body_mid(boots, 0.48), body_mid(boots2, 0.48)],
)
# ── things in his hands, drawn over the frames in whole cells ─────────────────────────────────────────────────────────
GLASS = {'out': (52, 74, 90), 'g': (160, 196, 198), 'sh': (118, 154, 166), 'hi': (244, 253, 250)}


def jar_at(f, cx, cy, deg=0, inside=None, lid=False, k=1.0):
    """The jam jar at (cx, cy), its mouth `deg` clockwise from straight up. inside: 'seeds' or 'tick'."""
    a = np.radians(deg)
    H, W = f.shape[:2]
    for y in range(H):
        for x in range(W):
            u = ((x - cx) * np.cos(a) + (y - cy) * np.sin(a)) / k
            v = (-(x - cx) * np.sin(a) + (y - cy) * np.cos(a)) / k
            half = 4.6 if -2.6 <= v <= 5.6 else 3.6 if -4.4 <= v < -2.6 else 4.2 if -6.4 <= v < -4.4 else 0
            if 4.6 < v <= 5.6:
                half = 3.8
            if not half or abs(u) > half:
                continue
            if lid and v < -4.4:
                c = (176, 124, 78) if u < 1 else (128, 82, 58)
            elif abs(u) > half - 1 or v > 4.8:
                c = GLASS['out']
            elif v < -4.4:
                c = GLASS['hi']
            elif u < -1.6:
                c = GLASS['hi'] if v < 2 else GLASS['g']
            elif inside == 'seeds' and v > -1.5:
                c = (255, 248, 222) if (x * 3 + y * 5) % 4 else (244, 204, 116)
            elif inside == 'tick':
                c = (255, 240, 178) if (x + y) % 2 and u * u + v * v < 14 else GLASS['g']
            else:
                c = GLASS['sh'] if u > 1.6 else GLASS['g']
            f[y, x] = (*c, 255)


def redraw(name, fn):
    j = JORY[name]
    im = np.array(Image.open(j['file']).convert('RGBA'))
    W, H = j['frame_width'], j['frame_height']
    for i in range(j['columns'] * j['rows']):
        r_, c_ = divmod(i, j['columns'])
        fn(im[r_ * H : (r_ + 1) * H, c_ * W : (c_ + 1) * W], i)
    S.save(im, j['file'])


def bluish(f, x0, y0, x1, y1, d=6):
    q = f[y0:y1, x0:x1].astype(int)
    m = (q[..., 3] > 0) & ((q[..., 2] > q[..., 0] + d) | (q[..., :3].min(2) > 205))
    f[y0:y1, x0:x1][m] = 0


SKIN, SKIN_D = (250, 168, 122), (178, 100, 88)


def fingers(f, pts):
    for x, y in pts:
        f[y, x] = (*SKIN, 255)
        f[y + 1, x] = (*SKIN_D, 255)


def e_up(f, i):
    f[:16, 36:] = 0
    jar_at(f, 45, 10, 14)
    fingers(f, ((42, 13), (43, 13), (47, 14), (46, 14)))


redraw('jar_up', e_up)


def small_tick(f, x, y):
    for dy, row in enumerate(('.bbb.', 'biiib', 'bkikb', 'biiib', '.bbb.')):
        for dx, c in enumerate(row):
            if c != '.':
                f[y + dy - 2, x + dx - 2] = (*{'b': (196, 132, 44), 'i': (255, 248, 226), 'k': (56, 30, 34)}[c], 255)


def e_on(f, i):
    q = f[..., :3].astype(int)
    m = np.zeros(f.shape[:2], bool)
    m[27:40, 25:35] = True
    m &= (q[..., 0] > 190) & (q[..., 1] > 130) & (q[..., 2] < 150)
    for y, x in zip(*np.nonzero(m)):
        f[y, x, :3] = (214, 146, 74) if x > 30 and (x > 32 or (x + y) % 2) else (190, 116, 58)
    keep = f.copy()
    f[28:40, 36:48] = 0
    jar_at(f, 42, 33.4, 0, 'tick', lid=True)
    small_tick(f, 42, 34)
    h = keep[38:42, 34:46]
    w_ = (h[..., 3] > 0) & (h[..., 0] > h[..., 2].astype(int) + 30)
    f[38:42, 34:46][w_] = h[w_]


redraw('jar_on', e_on)


def e_gather(f, i):
    bluish(f, 66, 12, f.shape[1], 36)


redraw('gather', e_gather)


def e_tuck(f, i):
    """The arm he isn't reaching with, in against his apron: slid in by whole pixels, further the lower it hangs."""
    H = f.shape[0]
    arm = f[34:60, 17:27].copy()
    f[36:60, 17:26] = 0
    for y in range(2, 26):
        dx = min(7, 1 + y // 3)
        for x in range(10):
            if arm[y, x, 3] and (x < 9 or y < 8):
                f[34 + y, 17 + x + dx] = arm[y, x]


redraw('pluck', e_tuck)
# and the same reach with the juggler's ball in it
JORY['pluck_ball'] = {**json.loads(json.dumps(JORY['pluck'])), 'file': 'sprites/jory_pluck_ball.png'}
_pb = np.array(Image.open(JORY['pluck']['file']).convert('RGBA'))
for _y in range(9):
    for _x in range(9):
        _q = float(np.hypot(_x - 4, _y - 4))
        if _q <= 4.4 and not (_x < 3 and _y > 6):
            _pb[_y, 56 + _x] = (
                *(OUT if _q > 3.5 else (246, 150, 130) if _x + _y < 6 else (128, 24, 44) if _x + _y > 10 else (196, 44, 48)),
                255,
            )
for _x, _y in ((57, 6), (57, 7), (58, 7), (59, 7), (59, 8), (60, 8), (61, 8), (56, 5), (57, 5), (56, 6)):
    _pb[_y, _x] = (*SKIN, 255)
S.save(_pb, JORY['pluck_ball']['file'])


def e_pour(f, i):
    bluish(f, 59, 34, f.shape[1], 52)
    f[34:52, 66:] = 0
    r_ = np.random.default_rng(4)
    for _ in range(64):
        t = r_.random() ** 0.8
        x = int(70 + t * 14 + r_.normal(0, 1 + t * 5))
        y = int(50 + t * 33)
        if 0 < x < f.shape[1] - 1 and y < f.shape[0] - 1:
            f[y, x] = (255, 248, 222, 255)
            (r_.random() < 0.5) and f.__setitem__((y + 1, x), (226, 184, 104, 255))


redraw('pour', e_pour)
KEYC = ((92, 56, 34), (196, 140, 46), (250, 214, 110))


def key_turns():
    """The brass key turned about its own shaft: its clover wide, half-turned, edge on, half-turned."""
    j = JORY['turn_key']
    base = np.array(Image.open(j['file']).convert('RGBA'))
    out = []
    for t in (1.0, 0.55, 0.16, 0.55):
        f = base.copy()
        f[0:13, 41:51] = 0
        for y in range(0, 14):
            for x in range(41, 51):
                v = (y - 6) / t
                sy = int(round(6 + v))
                if 0 <= sy < 13 and base[sy, x, 3]:
                    f[y, x] = base[sy, x]
        if t < 0.3:
            f[0:13, 41:51] = 0
            f[6, 43:51] = (*KEYC[2], 255)
            f[7, 43:51] = (*KEYC[0], 255)
            f[5, 45:49] = (*KEYC[1], 255)
        out.append(f)
    S.save_sheet(out, j['file'], frame_rate=4, scale=SCALE)
    j.update(columns=4, frame_rate=4, hand=[[32, 81]] * 4)


key_turns()


def line(f, x0, y0, x1, y1, c):
    n_ = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n_ + 1):
        f[round(y0 + (y1 - y0) * i / n_), round(x0 + (x1 - x0) * i / n_)] = (*c, 255)


def e_ladle(iron):
    def g(f, i):
        f[:14, : 6 if iron[0] < 90 else 7] = 0
        q = f[:24, :17]
        m = (q[..., 3] > 0) & (q[..., 2].astype(int) > q[..., 0].astype(int) + 14)
        q[m] = 0
        line(f, 4, 8, 9, 12, iron)
        line(f, 12, 15, 19, 18, iron)
        q = f[..., :3].astype(int)
        m = (f[..., 3] > 0) & (q[..., 2] > q[..., 0] + 16) & (q[..., 2] > q[..., 1] + 5)
        f[m, :3] = iron

    return g


redraw('sip', e_ladle((74, 72, 88)))
redraw('stone', e_ladle((92, 116, 110)))


def e_pan(f, i):
    """The pan he slept in, still under his hand as he sits up."""
    p = np.array(Image.open('sprites/jory_rub_eyes.png').convert('RGBA'))
    q = p[..., :3].astype(int)
    m = (p[..., 3] > 0) & (abs(q[..., 0] - q[..., 1]) < 26) & (q[..., 2] >= q[..., 0] - 6)
    m[: p.shape[0] - 14] = False
    m[:, 38:] = False
    H, h = f.shape[0], p.shape[0]
    for y, x in zip(*np.nonzero(m)):
        X, Y = x - (p.shape[1] - f.shape[1]) // 2 - 1, H - h + y
        if 0 <= X < f.shape[1] and (f[Y, X, 3] == 0):
            f[Y, X] = p[y, x]


redraw('sit_up', e_pan)
# >>r2
BR = {
    'o': (46, 24, 26),
    'd': (128, 74, 42),
    'm': (166, 104, 46),
    'b': (212, 150, 58),
    'l': (246, 198, 92),
    'h': (255, 234, 160),
    'i': (250, 232, 198),
    'I': (255, 246, 224),
    's': (230, 202, 170),
    'S': (200, 164, 148),
    'k': (44, 26, 36),
    'n': (232, 128, 58),
    'w': (110, 64, 42),
    'W': (158, 98, 54),
}


def tick_draw(pose, dy=0, W=30, H=27):
    """The Tick, Tock's small quick brother (sprites/raw/tick_c.png is the drawing of him): a bell-shaped brass case lit from
    the low left as she is, a shaded ivory dial, dot eyes, an orange nose and a sly line of a mouth pushed up to one side,
    a curl of wire on top. At this size every cell is set by hand, in that drawing's own colours."""
    f = np.zeros((H, W, 4), np.uint8)
    cx, top = W // 2, 5 + dy
    run = pose.startswith('run')
    lean = {'squash': 1, 'hook': -1}.get(pose, 0)

    def p(x, y, c, over=True):
        x, y = cx + x, top + y
        if 0 <= x < W and 0 <= y < H and (over or f[y, x, 3] == 0):
            f[y, x] = (*BR[c], 255)

    def limb(pts, light='l', dark='m'):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = max(abs(x1 - x0), abs(y1 - y0), 1)
            for i in range(n + 1):
                x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
                p(x, y, light if x <= 0 else 'b')
                p(x + (abs(y1 - y0) > abs(x1 - x0)), y + (abs(y1 - y0) <= abs(x1 - x0)), 'o', False)

    legs = {
        'run1': ([(-3, 12), (-5, 14), (-8, 15)], [(3, 12), (6, 14), (9, 13)]),
        'run2': ([(-1, 12), (-3, 15), (-3, 16)], [(2, 12), (4, 14), (2, 16)]),
        'press': ([(-3, 12), (-3, 16)], [(3, 12), (3, 16)]),
        'leap': ([(-3, 12), (-6, 14)], [(3, 12), (6, 14)]),
        'squash': ([(-3, 12), (-3, 16)], [(3, 12), (6, 14)]),
        'hook': ([(-3, 12), (-5, 15)], [(3, 12), (4, 14), (7, 14)]),
        'hook2': ([(-3, 12), (-3, 14), (-6, 14)], [(3, 12), (5, 15)]),
    }[pose]
    arms = {
        'run1': ([(-6, 6), (-9, 8), (-10, 5)], [(7, 7), (9, 9), (10, 7)]),
        'run2': ([(-6, 7), (-8, 9), (-10, 8)], [(7, 7), (9, 8), (10, 10)]),
        'press': ([(-6, 7), (-8, 6), (-8, 4)], [(6, 7), (8, 6), (8, 4)]),
        'leap': ([(-6, 5), (-9, 1)], [(6, 5), (9, 1)]),
        'squash': ([(-6, 6), (-7, 9), (-5, 10)], [(7, 6), (9, 3)]),
        'hook': ([(-6, 5), (-9, 2)], [(6, 6), (9, 8)]),
        'hook2': ([(-6, 6), (-9, 8)], [(6, 5), (9, 2)]),
    }[pose]
    for a in legs:
        limb(a)
        x, y = a[-1]
        s = -1 if (run or x < 0) else 1
        for i in range(3):
            p(x + s * i, y + 1, 'o')
            p(x + s * i, y, 'W' if i else 'w')
    HALF = (2, 4, 5, 5, 5, 5, 5, 5, 5, 6, 6, 7)
    for y, hw in enumerate(HALF):  # the case, dark all round, bright down its lit side
        for x in range(-hw - 1, hw + 2):
            x_ = x + (lean if y < 4 else 0)
            e = abs(x) > hw
            p(
                x_,
                y,
                (
                    'o'
                    if e
                    else (
                        ('h' if x == -hw + 1 and 2 < y < 11 else 'l' if x < -hw + 3 else 'b' if x < hw - 2 else 'm' if x < hw else 'd')
                        if y < 10
                        else 'h' if x in (-5, -4) else 'l' if x < -1 else 'b' if x < 4 else 'm'
                    )
                ),
            )
    for x in range(-2, 3):
        p(x + lean, -1, 'o')
    for x in range(-7, 8):
        p(x, 12, 'o', False)
    dc = (-1 if run else 0) + lean
    for y in range(-5, 6):
        for x in range(-5, 6):
            q = (x / 4.5) ** 2 + (y / 4.6) ** 2
            if q <= 1.25 and q > 0.92:
                p(dc + x, 5 + y, 'd' if x + y > 0 else 'm')
            elif q <= 0.92:
                t = x + y * 0.8
                p(dc + x, 5 + y, 'I' if t < -3 else 'i' if t < 1.6 else 's' if t < 4 or (x + y) % 2 else 'S')
    ex = (-2, 2) if not run else (-3, 1)
    for i, x in enumerate(ex):
        if pose == 'squash':
            p(dc + x, 4, 'k')
            p(dc + x + (1 if i == 0 else -1), 4, 'k')
            p(dc + x + (0 if i == 0 else 0), 3, 'k')
        else:
            p(dc + x, 4, 'k')
            p(dc + x, 3, 'k')
            (i == 1 and not pose.startswith('hook')) and (p(dc + x, 1, 'w'), p(dc + x + 1, 2, 'w'))
    m = -1 if run else 0
    p(dc + m, 5, 'n')
    for x, y in {
        'hook': ((0, 7), (1, 7), (0, 8), (1, 8)),
        'hook2': ((0, 7), (1, 7), (0, 8), (1, 8)),
        'squash': ((-1, 7), (0, 7), (1, 7)),
    }.get(pose, ((-1, 7), (0, 7), (1, 7), (2, 6))):
        p(dc + m + x, y, 'k')
    for a in arms:
        limb(a)
        x, y = a[-1]
        for u, v, c in ((0, 0, 'l'), (0, -1, 'l'), (1 if x < 0 else -1, -1, 'b')):
            p(x + u, y + v, c)
    for x, y, c in (
        ((0, -2, 'b'), (0, -3, 'l'), (1, -4, 'l'), (2, -4, 'b'), (3, -3, 'm'))
        if not pose.startswith('hook')
        else ((0, -2, 'b'), (0, -3, 'l'), (0, -4, 'l'))
    ):
        p(x + lean, y, c)
    if run:
        [
            p(4 + a, 8 + b, c) for a, b, c in ((1, -1, 'd'), (0, 0, 'd'), (1, 0, 'l'), (2, 0, 'd'), (1, 1, 'd'))
        ]  # one small wheel showing on his side
    return f


# ── round 2: hands where the deed is (the sheets jory_poses_h and _i) ────────────────────────────────────────────────
KH, KI = 449 / HERO_H, 455 / HERO_H
ph = lambda *b, **k: grab('jory_poses_h', b, KH, **k)
pi_ = lambda *b, **k: grab('jory_poses_i', b, KI, **k)


def px(f, pts, c):
    for x, y in pts:
        f[y, x] = (*c, 255)


def rgb_(f):
    return tuple(f[..., i].astype(int) for i in range(3))


def skin_of(f, x0, y0, x1, y1, grow=True):
    """A hand's own cells inside a box (its skin and the dark line round it), to lay back over what it holds."""
    r, g, b = rgb_(f)
    z = np.zeros(f.shape[:2], bool)
    z[y0:y1, x0:x1] = True
    m = z & (f[..., 3] > 0) & (r > 150) & (r > g + 22) & (r > b + 40)
    return (ndimage.binary_dilation(m) & z & (f[..., 3] > 0) & ((r + g + b < 300) | m)) if grow else m


def lay(f, g, m, dx=0, dy=0):
    for y, x in zip(*np.nonzero(m)):
        if 0 <= y + dy < f.shape[0] and 0 <= x + dx < f.shape[1]:
            f[y + dy, x + dx] = g[y, x]


def room_(c, up=0, right=0, left=0, down=0):
    return np.pad(c, ((up, down), (left, right), (0, 0)))


EYE, LASH, WHITE_, LIPS = (38, 24, 40), (92, 46, 36), (250, 246, 240), (168, 84, 74)


def eyes(f, x, y, gap=5, brow=1):
    """Both eyes from the outer corner of the left one, looking at us, and the lashes over them."""
    px(f, ((x, y), (x + gap, y)), WHITE_)
    px(f, ((x + 1, y), (x + gap + 1, y)), EYE)
    px(f, [(x + i, y - brow) for i in (0, 1, gap, gap + 1)], LASH)


def tall_stool(f, x0, y0, foot):
    """Her high three-legged stool, the seat's top row y0, its feet on row `foot`: the same one he sets down and stands on."""

    def leg(xa, xb, y1=0):
        for y in range(y0 + 4, foot - y1):
            x = round(xa + (xb - xa) * (y - y0 - 4) / max(1, foot - y0 - 5))
            for d, k in ((0, 0), (1, 2), (2, 1), (3, 0)):
                px(f, ((min(f.shape[1] - 1, max(0, x + d)), y),), STOOL[k])

    leg(x0 + 12, x0 + 12, 2)
    q = y0 + 4 + int((foot - y0) * 0.56)
    if foot - y0 > 26:
        for x in range(x0 + 3, x0 + 26):
            px(f, ((x, q), (x, q + 3)), STOOL[0])
            px(f, ((x, q + 1),), STOOL[2])
            px(f, ((x, q + 2),), STOOL[1])
    leg(x0 + 4, x0 + 1)
    leg(x0 + 21, x0 + 24)
    for y in range(y0, y0 + 5):
        for x in range(28):
            if y in (y0, y0 + 4) and x in (0, 1, 26, 27):
                continue
            px(f, ((x0 + x, y),), STOOL[0 if y in (y0, y0 + 4) or x in (0, 27) else 3 if y == y0 + 1 else 2 if y == y0 + 2 else 1])


HIGH = 44  # its seat above the hearth: his hand comes to the knob


def up_high(c, m_):
    """Him on the high stool: the frame's foot is the stool's own, on the hearth."""
    f = room_(c, right=max(0, int(m_) + 16 - c.shape[1]), down=HIGH - 1)
    g = f.copy()
    tall_stool(f, int(round(m_)) - 14, c.shape[0] - 3, f.shape[0])
    lay(f, g, (g[..., 3] > 0) & (np.arange(f.shape[0])[:, None] < c.shape[0] - 1))
    return f


def no_blue(c, x0, y0, x1, y1, d=6):
    """The glass knob Gemini drew in the key's own blue, and its thin lines: out."""
    c = c.copy()
    r, g, b = rgb_(c)
    z = np.zeros(r.shape, bool)
    z[y0:y1, x0:x1] = True
    c[z & (b > r + d) & (r < 190), 3] = 0
    return clean(c)


# the mantel: both hands up over the cat, off the same stool
_mt = [pe(58, 36, 297, 503), pe(405, 20, 614, 503)]
hero('mantel', [up_high(c, feet_mid(c)) for c in _mt], at=[feet_mid(c) for c in _mt])
l1 = no_blue(ph(20, 40, 340, 510), 41, 2, 49, 9)
l2 = no_blue(ph(370, 40, 650, 510), 40, 2, 49, 9)
LIFT_AT = (feet_mid(l1), feet_mid(l2))
lf = [up_high(l1, LIFT_AT[0]), up_high(l2, LIFT_AT[1]), up_high(l1, LIFT_AT[0])]
hero('lift_dome', lf, at=[LIFT_AT[0], LIFT_AT[1] - 1, LIFT_AT[0]])
st_ = ph(20, 560, 310, 1020)
r_, g_, b_ = rgb_(st_)
sk_ = skin_of(st_, 31, 41, 40, 50)
bare_ = st_.copy()
wood_ = np.zeros(r_.shape, bool)
wood_[40:64, 33:] = True
wood_[40:50, 33:36] = False
wood_ |= (np.arange(r_.shape[0])[:, None] >= 50) & (np.arange(r_.shape[0])[:, None] < 64) & (np.arange(r_.shape[1])[None] >= 31)
bare_[wood_ & ~sk_, 3] = 0


def carries(foot_up, seat):
    f = room_(bare_, right=14)
    tall_stool(f, 35, seat, f.shape[0] - foot_up)
    lay(f, st_, sk_)
    return f


hero('place_stool', [carries(4, 38), carries(0, 40)], at=[feet_mid(st_)] * 2, fps=0)
hero('place_stool_low', [carries(4, 38), carries(0, 40)], at=[feet_mid(st_)] * 2, fps=0)
for n_, h_ in (('stool_high', HIGH), ('stool_low', HIGH)):  # one stool: the second name is the parts' own, for its two other places
    _s = np.zeros((h_ + 2, 30, 4), np.uint8)
    tall_stool(_s, 1, 0, h_ + 2)
    other(n_, [_s], box=False)


# the key in the lock: his fist on the painted hole, the clover turning in it (the shaft goes away from us, into the works)
def clover(t, W=17):
    """The key's bow seen from behind it, `t` degrees round: build_props.py's key_in_works is the same at 0."""
    f = np.zeros((W, W, 4), np.uint8)
    c = W // 2
    for y in range(W):
        for x in range(W):
            d = [np.hypot(x - c - 4.6 * np.sin(np.radians(t + a)), y - c + 4.6 * np.cos(np.radians(t + a))) for a in (0, 120, 240)]
            m_ = min(d)
            if m_ <= 4.3:
                f[y, x] = (
                    *(
                        (54, 30, 28)
                        if m_ > 3.5 or m_ < 1.1
                        else (255, 222, 122) if x + y < W - 5 else (206, 146, 50) if x + y < W + 3 else (150, 94, 36)
                    ),
                    255,
                )
    for y in range(c - 2, c + 3):
        for x in range(c - 2, c + 3):
            f[y, x] = (*((255, 222, 122) if x + y < 2 * c - 2 else (206, 146, 50)), 255)
    return f


wk = ph(740, 40, 1010, 510)
r_, g_, b_ = rgb_(wk)
hd = skin_of(wk, 36, 7, 43, 15)
wb_ = wk.copy()
z_ = np.zeros(hd.shape, bool)
z_[4:15, 29:] = True
wb_[z_ & ~hd & ~((np.arange(hd.shape[1])[None] < 31) & (b_ < 0)), 3] = 0
WAT = feet_mid(wk)
wf_ = []
for t, dx, dy in ((0, 0, 0), (30, 1, 0), (60, 1, 1), (90, 0, 1)):
    f = room_(wb_, up=4, right=6)
    g = room_(wk, up=4, right=6)
    m = np.pad(hd, ((4, 0), (0, 6)))
    f[m] = 0
    k = clover(t)
    for y, x in zip(*np.nonzero(k[..., 3])):
        f[2 + y, 32 + x] = k[y, x]
    lay(f, g, m, dx, dy)
    wf_.append(f)
hero('wind_key', wf_, fps=4, at=[WAT] * 4)
# ── the jam jar with him in it, one size in his hands, on the shelf and on the works ─────────────────────────────────
JG = {
    'o': (48, 62, 58),
    'e': (112, 136, 116),
    'g': (158, 178, 152),
    'c': (206, 206, 176),
    'h': (246, 248, 224),
    'w': (240, 192, 100),
    'r': (190, 206, 182),
    'k': (164, 112, 72),
    'K': (212, 160, 104),
    'q': (92, 56, 44),
}


def big_jar(tick=None, cork=True, W=22, H=28):
    """The jam jar (sprites/raw/tick_c.png draws it): thick pale green glass, a light down its left, the low sun in it at the
    right, a rolled rim, a cork; the Tick inside at his own size."""
    f = np.zeros((H, W, 4), np.uint8)
    cx = (W - 1) / 2
    top = 0 if cork else 3
    for y in range(top, H):
        half = 6 if y < 3 else 8 if y < 6 else 7 if y == 6 else 9 if y == 7 else 10.5 if y < H - 2 else 9.5 if y == H - 2 else 8
        for x in range(W):
            d = abs(x - cx)
            if d > half:
                continue
            e = d > half - 1
            l = x - cx
            if y < 3:
                c = 'q' if e or y == 0 else 'K' if l < 1 else 'k'
            elif y < 6:
                c = 'o' if e or (y == 3 and not cork) else 'h' if y == 4 and l < 3 else 'r' if y == 4 else 'e'
            elif e or y == H - 1:
                c = 'o'
            elif d > half - 2:
                c = 'e' if l > 0 else 'g'
            else:
                c = 'c' if (l + y * 0.3) < 6 else 'g'
            f[y, x] = (*JG[c], 255)
    if tick:
        yy, xx = np.mgrid[0:H, 0:W]
        q = np.hypot(xx - cx, yy - 16)
        m = (f[..., 3] > 0) & (yy > 7) & (yy < H - 1) & (np.abs(xx - cx) < 9)
        f[m & (q < 12), :3] = np.where(((xx + yy) % 2 == 0)[..., None], (150, 160, 118), (132, 150, 120))[m & (q < 12)]
        f[m & (q < 8), :3] = (184, 180, 124)
        T = tick_draw(tick)
        y0 = H - 24 - (tick == 'leap')
        x0 = W // 2 - 15
        for y, x in zip(*np.nonzero(T[..., 3])):
            Y, X = y0 + y, x0 + x
            if 7 < Y < H - 1 and 0 <= X < W and abs(X - cx) < 9.6:
                f[Y, X] = T[y, x]
    for y in range(10, 20):
        f[y, 2] = (*JG['h'], 255)
    for y in range(11, 16):
        f[y, 3] = (*JG['h'], 255)
    if not tick:
        for y in range(9, H - 3):
            f[y, 3] = f[y, 4] = (*JG['h'], 255)
    for x, y in ((W - 4, H - 10), (W - 4, H - 9), (W - 4, H - 8), (W - 4, H - 7), (W - 5, H - 6), (W - 5, H - 5), (W - 6, H - 4)):
        f[y, x] = (*JG['w'], 255)
    return f


other('source/jam_jar', [big_jar(None, False), big_jar(None), big_jar('press'), big_jar('leap')], box=False)


def over(f, g, x, y):
    for q, p in zip(*np.nonzero(g[..., 3])):
        if 0 <= y + q < f.shape[0] and 0 <= x + p < f.shape[1]:
            f[y + q, x + p] = g[q, p]


sj = ph(360, 540, 670, 1020)
hs = skin_of(sj, 42, 16, 55, 26)
sb = sj.copy()
r_, g_, b_ = rgb_(sj)
sb[10:25, 45:][~hs[10:25, 45:]] = 0
UP = 6


def sets(tick, jar=True):
    f = room_(sb, up=UP, right=14)
    if jar:
        over(f, big_jar(tick), 46, UP + 25 - 28)
    lay(f, room_(sj, up=UP, right=14), np.pad(hs, ((UP, 0), (0, 14))))
    return f


hero('set_jar', [sets('press'), sets(None, False)], at=[feet_mid(sj)] * 2)
# ── what he has, held up to us ──────────────────────────────────────────────────────────────────────────────────────
pan_ = pi_(90, 30, 335, 510)
eyes(pan_, 13, 10)
px(pan_, ((15, 15), (16, 15), (17, 15), (15, 16), (16, 16), (17, 16)), (238, 160, 122))
px(pan_, ((16, 15), (17, 15), (16, 16), (17, 16)), (92, 36, 40))
r_, g_, b_ = rgb_(pan_)
yy, xx = np.mgrid[0 : pan_.shape[0], 0 : pan_.shape[1]]
q_ = np.hypot(xx - 34.5, yy - 14.5)
sil = (q_ < 7) & (b_ > r_ - 4) & (r_ + g_ + b_ > 420)
t_ = (xx + yy).astype(int)
pan_[sil, :3] = np.where(((t_ % 9) < 3)[..., None], (248, 252, 255), (196, 212, 228))[sil]
px(pan_, ((33, 15), (37, 15)), EYE)
px(pan_, ((35, 19), (36, 19)), (120, 48, 48))
px(pan_, ((35, 17),), (214, 132, 100))
pan2 = breath(pan_)
glint_ = [(30, 9), (30, 10), (30, 11), (30, 12), (30, 13), (28, 11), (29, 11), (31, 11), (32, 11)]
px(pan2, glint_, (255, 255, 255))
hero('show_pan', [pan_, pan2], fps=1.2, directions=('down',), at=[16.5, 16.5])
tk_ = pi_(390, 30, 620, 510)
r_, g_, b_ = rgb_(tk_)
near_, far_ = skin_of(tk_, 26, 20, 34, 29), skin_of(tk_, 33, 15, 38, 27)


def holds_jar(tick, dy=0):
    f = room_(tk_, right=14)
    wipe = np.zeros(f.shape[:2], bool)
    wipe[12:22, 27:36] = True
    q = f[..., :3].astype(int)
    f[wipe & (q[..., 1] >= q[..., 0] - 14) & (f[..., 3] > 0)] = 0
    over(f, big_jar(tick), 27, 11 + dy)
    g = room_(tk_, right=14)
    lay(f, g, np.pad(near_, ((0, 0), (0, 14))), 0, 10 + dy)
    lay(f, g, np.pad(far_, ((0, 0), (0, 14))), 11, 11 + dy)
    return f


hero('show_tick', [holds_jar('press'), holds_jar('leap')], fps=2.4, directions=('down',), at=[feet_mid(tk_)] * 2)
hero('show_jar', [holds_jar(None)], directions=('down',), at=[feet_mid(tk_)])
sm = pi_(730, 30, 1000, 510)
eyes(sm, 13, 10)
px(sm, ((14, 16), (15, 17), (16, 17), (17, 17), (18, 16)), LIPS)


def item_of(k, d):
    b = {
        'jar_seeds': (516, 25, 684, 276),
        'wax': (977, 64, 1180, 240),
        'cloves': (16, 328, 224, 570),
        'catmint': (980, 307, 1180, 582),
        'key': (275, 607, 444, 884),
        'ball': (40, 70, 200, 226),
        'root': (999, 600, 1158, 890),
        'sand': (249, 333, 470, 562),
    }[k]
    c = grab('items', b, max(b[2] - b[0], b[3] - b[1]) / d)
    if k.startswith('jar'):
        a = c[..., 3] > 0
        h = ndimage.binary_fill_holes(a) & ~a
        c[h] = (*JG['c'], 255)
    a = c[..., 3] > 0
    e = ndimage.binary_dilation(np.pad(a, 1)) & ~np.pad(a, 1)
    c = np.pad(c, ((1, 1), (1, 1), (0, 0)))
    c[e] = (*OUT, 255)
    return c


SMALL_JAR = (
    '..qqqqqqqq..',
    '..qKKKKkkq..',
    '..qKKKKkkq..',
    '.oohhhhhroo.',
    '.oeeeeeeeeo.',
    '..ohrrrreo..',
    '.ohhcccggeo.',
    'oghcccccggeo',
    'oghcccccggeo',
    'oghcccccggeo',
    'oghcccccgwgo',
    'oghcccccgwgo',
    'oghccccggwgo',
    'oghcccgggwgo',
    'ogcccgggggeo',
    'oeeggggggeeo',
    '.oooooooooo.',
)


SMALL_JAR = [''.join(r[i] for i in (0, 1, 2, 3, 3, 4, 4, 5, 6, 7, 7, 8, 8, 9, 10, 11)) for r in SMALL_JAR]  # as wide as in his hands
SMALL_JAR = [SMALL_JAR[i] for i in (0, 1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 9, 10, 11, 11, 12, 13, 13, 14, 15, 16)]


def small_jar():
    """The jam-seller's empty jar as it stands on the counter: the big one's glass and cork, at arm's length."""
    f = np.zeros((len(SMALL_JAR), 16, 4), np.uint8)
    for y, r in enumerate(SMALL_JAR):
        for x, c in enumerate(r):
            if c != '.':
                f[y, x] = (*JG[c], 255)
    return f


other('source/small_jar', [small_jar()], box=False)


def with_seeds(j):
    """The same jar with a fistful of o'clock in it."""
    j, r = j.copy(), np.random.default_rng(12)
    for y in range(9, j.shape[0] - 2):
        for x in range(3, 13):
            j[y, x, :3] = ((255, 248, 222), (244, 204, 116), (226, 216, 188))[int(r.choice(3, p=(0.62, 0.2, 0.18)))]
    return j


def tipped(f, jar, cx, cy, deg):
    """That jar, open, its mouth `deg` clockwise from straight up, about (cx, cy): read cell by cell, never blurred."""
    j = jar[3:]  # the cork is in his other hand
    a, (h, w) = np.radians(deg), j.shape[:2]
    for y in range(f.shape[0]):
        for x in range(f.shape[1]):
            u = (x - cx) * np.cos(a) + (y - cy) * np.sin(a) + w / 2 - 0.5
            v = -(x - cx) * np.sin(a) + (y - cy) * np.cos(a) + h / 2 - 0.5
            u, v = int(round(u)), int(round(v))
            if 0 <= u < w and 0 <= v < h and j[v, u, 3]:
                f[y, x] = j[v, u]


def e_scoop(f, i):
    hand_ = f[16:34, 60:70].copy()
    tipped(f, small_jar(), 71, 24, 62)
    m = (hand_[..., 3] > 0) & (hand_[..., 0] > 150) & (hand_[..., 0] > hand_[..., 2].astype(int) + 30)
    f[16:34, 60:70][m] = hand_[m]


def e_tip(f, i):
    hand_ = f[36:52, 54:64].copy()
    tipped(f, with_seeds(small_jar()), 66, 46, 128)
    m = (hand_[..., 3] > 0) & (hand_[..., 0] > 150) & (hand_[..., 0] > hand_[..., 2].astype(int) + 30)
    f[36:52, 54:64][m] = hand_[m]


redraw('gather', e_scoop)
redraw('pour', e_tip)
TOOTH = ('.ooooo.', 'ohlllbo', 'ohllbbo', 'olllbdo', 'ollbbdo', '.obbdo.', '.obodo.', '.odobo.', '..o.o..')


def tooth(rows=TOOTH):
    f = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    C_ = {'o': (84, 44, 24), 'h': (255, 252, 214), 'l': (255, 220, 108), 'b': (228, 164, 46), 'd': (170, 106, 36)}
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c != '.':
                f[y, x] = (*C_[c], 255)
    return f


STEEL = ((40, 38, 54), (120, 124, 146), (214, 218, 232))


def pliers_tooth():
    """The gold tooth in the pliers' jaws, point down, handles in the palm."""
    f = np.zeros((20, 9, 4), np.uint8)
    over(f, tooth(), 1, 0)
    for y in range(7, 20):
        o = (2, 2, 1, 1, 1, 2, 2, 3, 3, 3, 3, 2, 2)[y - 7]
        for s in (-1, 1):
            x = 4 + s * o
            px(f, ((x, y),), STEEL[2] if s < 0 else STEEL[1])
            (0 <= x + s < 9) and px(f, ((x + s, y),), STEEL[0])
    px(f, ((4, 9), (4, 10), (4, 11)), STEEL[1])
    return f


def pinch():
    """A thumb's worth of wax, pressed flat where the thumb was."""
    t = {'o': (92, 58, 40), 'h': (255, 236, 150), 'y': (244, 196, 74), 'a': (204, 138, 48)}
    rows = ('..ooooo..', '.ohhhyyo.', 'ohhyyyyao', 'oyyyayaao', '.oaaaaao.', '..ooooo..')
    f = np.zeros((6, 9, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                f[y, x] = (*t[c], 255)
    return f


PROPS = {
    'glass': small_jar(),
    'seeds': with_seeds(small_jar()),
    'cloves': item_of('cloves', 14),
    'wax': pinch(),
    'catmint': item_of('catmint', 17),
    'tooth': pliers_tooth(),
    'key': item_of('key', 18),
    'sand': item_of('sand', 14),
}


def palm(base, g, x, y, up=10, right=10):
    """A thing standing on his open palm at (x, y), the fingers' ends in front of it."""
    f = room_(base, up=up, right=right)
    over(f, g, x - g.shape[1] // 2, up + y - g.shape[0] + 1)
    r, gg, b = rgb_(base)
    m = np.zeros(r.shape, bool)
    m[y - 1 : y + 4, x - 7 : x + 8] = True
    lay(f, room_(base, up=up, right=right), np.pad(m & (base[..., 3] > 0), ((up, 0), (0, right))))
    return f


FIST = ('.dssssd.', 'dshhhssd', 'dmmmmmmd', 'dshhhssd', 'dmmmmmmd', 'dshhsssd', '.dsssdd.')


def fist(f, cx, row):
    """His fingers shut round whatever stands at column cx, the palm that was open under it at `row` gone."""
    f = f.copy()
    r, g, b = rgb_(f)
    skin = (f[..., 3] > 0) & (r > 150) & (r > g + 28) & (r > b + 34)
    skin = ndimage.binary_dilation(skin) & (f[..., 3] > 0) & (skin | (r + g + b < 260))
    yy, xx = np.mgrid[0 : f.shape[0], 0 : f.shape[1]]
    f[skin & (xx > cx + 3) & (yy > row - 5) & (yy < row + 6)] = 0
    f[(xx > cx + 4) & (yy > row - 3) & (yy < row + 6)] = 0  # the open fingers' last cells
    tone = {'d': (92, 46, 58), 's': (232, 150, 112), 'h': (252, 190, 150), 'm': (176, 98, 84)}
    for y, line_ in enumerate(FIST):
        for x, c in enumerate(line_):
            if c != '.' and 0 <= row - 4 + y < f.shape[0] and 0 <= cx - 4 + x < f.shape[1]:
                f[row - 4 + y, cx - 4 + x] = (*tone[c], 255)
    return f


def fisted(base, g, x, y):
    f = palm(base, g, x, y)
    return fist(f, x + 1, f.shape[0] - base.shape[0] + y)


for n_, g in PROPS.items():
    a_ = (fisted if n_ in ('key', 'tooth') else palm)(sm, g, 40, 24)
    hero(f'show_{n_}', [a_, breath(a_)], fps=1.2, directions=('down',), at=[feet_mid(sm)] * 2)
of_ = pi_(390, 530, 700, 1018)
for n_, g in (('cloves', PROPS['cloves']), ('tooth', tooth()), ('key', PROPS['key'])):
    hero(f'offer_{n_}', [(fisted if n_ == 'key' else palm)(of_, g, 51, 28)], at=[feet_mid(of_)])
hero('offer_open', [of_], at=[feet_mid(of_)])
hero(
    'scrub_low',
    [pi_(700, 560, 1010, 1018), shift(pi_(700, 560, 1010, 1018), (38, 58), dx=-3, dy=-2)],
    fps=5,
    at=[feet_mid(pi_(700, 560, 1010, 1018))] * 2,
)


def smile(f, x, y):
    """Glad, not gritted: the corners up in the cheeks, a warm sliver of teeth, and the eyes gone narrow over it."""
    skin, lip, tooth, blush = (250, 176, 130), (122, 52, 50), (252, 236, 210), (238, 140, 112)
    px(
        f,
        [(x + q, y + r) for q in range(-5, 6) for r in (-1, 0, 1) if f[y + r, x + q, 3] and f[y + r, x + q, :3].astype(int).sum() > 300],
        skin,
    )
    px(f, ((x - 4, y - 1), (x + 4, y - 1), (x - 3, y), (x + 3, y)), lip)
    px(f, [(x + q, y) for q in range(-2, 3)], tooth)
    px(f, [(x + q, y + 1) for q in range(-2, 3)], lip)
    px(f, ((x - 5, y - 2), (x + 5, y - 2)), blush)


ch_ = ph(715, 515, 1000, 1020)
eyes(ch_, 25, 17)
smile(ch_, 28, 22)
hero('cheer', [ch_, shift(ch_, (0, 14), dx=1, dy=1)], fps=2.4, directions=('down',), at=[feet_mid(ch_)] * 2)
# the brambles with his pack still on, the stems joined up and light enough to see
th_ = pi_(20, 530, 365, 1018)
r_, g_, b_ = rgb_(th_)
a_ = th_[..., 3] > 0
stem = a_ & ~ndimage.binary_opening(a_, np.ones((4, 4))) & (g_ > r_ + 6) & (r_ + g_ + b_ < 330) & (g_ >= b_ - 6)
free = ndimage.binary_closing(stem | (a_ & (g_ > r_ + 2) & (r_ + g_ + b_ < 260)), np.ones((3, 3))) & ~a_
yy, xx = np.mgrid[0 : a_.shape[0], 0 : a_.shape[1]]
th_[free] = (44, 66, 52, 255)
lit_ = stem & ~np.roll(stem, 1, 0)
th_[stem, :3] = (66, 96, 62)
th_[lit_, :3] = (104, 134, 78)
hero('thorns', [th_], directions=('up',), at=[th_.shape[1] / 2 - 6])
# the root still in his fist as he tips over; his own red hair as he lies there
_t = np.array(Image.open('sprites/jory_tip.png').convert('RGBA'))
_r = item_of('root', 26)
_t = room_(_t, up=6)
g = _t.copy()
m = skin_of(_t, 44, 13, 53, 20)
over(_t, _r, 49 - _r.shape[1] // 2, 6 + 6)
lay(_t, g, m)
hero('tip_root', [_t], at=[_t.shape[1] / 2])  # the garden's; off the beam his hands are empty (tip)
_s = np.array(Image.open('sprites/jory_stiff.png').convert('RGBA'))
r_, g_, b_ = rgb_(_s)
m = np.zeros(r_.shape, bool)
m[:, :24] = True
m[5:15, 9:24] = False
m[14:18, 15:24] = False
m &= (_s[..., 3] > 0) & (r_ + g_ + b_ > 130)
_s[..., :3] = ramp(_s[..., :3], m, HAIR)
hero('stiff', [_s], at=[_s.shape[1] / 2])


def e_pull(f, i):
    """Mossback's gold tooth in the jaws, plain to see."""
    if i == 0:
        return
    x = {1: 64, 2: 61, 3: 64}[i]
    for d in range(7):
        px(f, ((x - 3 + d, 29), (x - 3 + d, 31)), STEEL[2] if d % 3 else STEEL[1])
        px(f, ((x - 3 + d, 28), (x - 3 + d, 32)), STEEL[0])
        px(f, ((x - 3 + d, 30),), STEEL[0] if d < 3 else STEEL[1])
    over(f, tooth(), x + 2, 26)


redraw('pull', e_pull)


# the catch: the same jar, held up open under him, then corked in both hands
def e_big_up():
    f = np.array(Image.open('sprites/jory_jar_up.png').convert('RGBA'))
    g = f.copy()
    hm = skin_of(f, 38, 9, 52, 22)
    f[:15, 36:][~hm[:15, 36:]] = 0
    f = room_(f, up=14, left=8, right=8)
    g = room_(g, up=14, left=8, right=8)
    over(f, big_jar(None, False), 8 + 45 - 11, 14 + 14 - 28)
    lay(f, g, np.pad(hm, ((14, 0), (8, 8))))
    hero('jar_up', [f], at=[f.shape[1] / 2])


e_big_up()
hero('jar_on', [holds_jar('press')], at=[feet_mid(tk_)])


def walks_with(top):
    """The walk with something in both arms: his held-jar drawing down to the apron's hem, on the walk's own legs."""
    w = np.array(Image.open('sprites/jory_walk.png').convert('RGBA'))[:89]
    n = w.shape[1] // 4
    fr = []
    for i in range(4):
        g = w[:, i * n : (i + 1) * n]
        f = np.zeros((89, 64, 4), np.uint8)
        hem = 58
        cols = np.nonzero(g[hem, :, 3])[0]
        mine = np.nonzero(top[hem - (89 - top.shape[0]), :, 3])[0]
        dx = 8 + int(round((mine.min() + mine.max()) / 2 - (cols.min() + cols.max()) / 2)) - 8
        X = 4
        for y in range(hem, 89):
            for x in range(n):
                if g[y, x, 3] and 0 <= x + dx + X < 64:
                    f[y, x + dx + X] = g[y, x]
        dy = 1 if i % 2 == 0 else 0  # down a cell on the stride
        for y in range(0, hem + 5):
            ty = y + 89 - top.shape[0] + dy
            row = top[y]
            for x in np.nonzero(row[:, 3])[0]:
                if 0 <= ty < 89 and x + X < 64 and ty < hem + 5:
                    f[ty, x + X] = row[x]
        fr.append(f)
    return fr


_wj = walks_with(np.array(Image.open('sprites/jory_jar_on.png').convert('RGBA')))
hero('walk_jar', _wj, fps=5.6, directions=('right',), at=[4 + feet_mid(tk_)] * 4)

# up on a stool, down off it, over the woodpile; and the stool carried across the room
KJ = 7.68
pj = lambda *b: grab('jory_poses_j', b, KJ)
low_foot = lambda c: float(np.nonzero(c[-5:, :, 3].any(0))[0].mean())
_cu, _so, _op = pj(40, 60, 420, 760), pj(530, 60, 870, 760), pj(925, 60, 1300, 760)
hero('climb_up', [_cu], at=[low_foot(_cu)])
hero('step_off', [_so], at=[low_foot(_so)])
hero('over_pile', [_op], at=[low_foot(_op)], directions=('down',))


def walks_stool():
    """The walk with the stool held out in front by its seat: his bending drawing to the hem, the walk's own legs, and the
    stool a hand's breadth off the floor."""
    w = np.array(Image.open('sprites/jory_walk.png').convert('RGBA'))[:89]
    top = carries(6, 36)
    n, H = w.shape[1] // 4, 89
    off = H - top.shape[0]
    hem = 58
    wood = 34  # the stool's first column
    mine = np.nonzero(top[hem - off, :wood, 3])[0]
    fr = []
    for i in range(4):
        g = w[:, i * n : (i + 1) * n]
        f = np.zeros((H, 76, 4), np.uint8)
        cols = np.nonzero(g[hem, :, 3])[0]
        dx = int(round((mine.min() + mine.max()) / 2 - (cols.min() + cols.max()) / 2)) + 4
        for y, x in zip(*np.nonzero(g[..., 3])):
            if y >= hem and 0 <= x + dx < 76:
                f[y, x + dx] = g[y, x]
        dy = 1 if i % 2 == 0 else 0
        for y, x in zip(*np.nonzero(top[..., 3])):
            ty = y + off + dy
            if (x >= wood or ty < hem + 4) and ty < H and x + 4 < 76:
                f[ty, x + 4] = top[y, x]
        fr.append(f)
    return fr


hero('walk_stool', walks_stool(), fps=5.6, at=[4 + feet_mid(st_)] * 4)
# where each hand is, measured on the drawing: the knob, the keyhole, the jar's foot, the palm, the cloth, the stool's feet
MEASURED = {
    'lift_dome': [
        [round(44 - LIFT_AT[0]), 88 + HIGH - 1 - 6],
        [round(44 - LIFT_AT[1] + 1), 88 + HIGH - 1 - 6],
        [round(44 - LIFT_AT[0]), 88 + HIGH - 1 - 6],
    ],
    'wind_key': [[round(40 - WAT), wk.shape[0] - 6]] * 4,
    'set_jar': [[round(56.5 - feet_mid(sj)), sj.shape[0] - 25]] * 2,
    'scrub_low': [[round(50 - feet_mid(pi_(700, 560, 1010, 1018))), 36], [round(47 - feet_mid(pi_(700, 560, 1010, 1018))), 38]],
    'place_stool': [[round(49 - feet_mid(st_)), 0]] * 2,
    'place_stool_low': [[round(49 - feet_mid(st_)), 0]] * 2,
    **{f'offer_{k}': [[round(51 - feet_mid(of_)), of_.shape[0] - 28]] for k in ('cloves', 'tooth', 'key', 'open')},
}
for n_, g in (('cloves_twist', PROPS['cloves']),):
    other(n_, [np.pad(g, ((0, 0), (0, g.shape[1] % 2), (0, 0)))], box=False)  # the same things on their own, to pass from hand to hand
# <<r2
for _n in ('jar_up', 'jar_on'):  # the same two up on the stool, for the top of the mantel clock
    _f = S.crop_to_content(np.array(Image.open(f'sprites/jory_{_n}.png').convert('RGBA')))
    hero(_n + '_stool', [up_high(_f, feet_mid(_f))], at=[feet_mid(_f)])
# and him in it, on his way down, before the lid goes on
_f = np.array(Image.open('sprites/jory_jar_up_stool.png').convert('RGBA'))
_jar = (slice(5, 25), slice(35, 54))
_tk = tick_draw('press')
_t0 = _f.copy()
over(_f, _tk, 45 - _tk.shape[1] // 2, 2)
_out = np.ones(_f.shape[:2], bool)
_out[_jar] = False
_f[_out] = _t0[_out]  # inside the glass only
hero('jar_in_stool', [_f], at=[_f.shape[1] / 2])
# his mouth, drawn by code in the sheet's own colours (Ground Rule 27): the front of idle and walk, and each pose he may speak from
ox = (JORY['idle']['frame_width'] // 2) - int(round(feet_mid(front)))
IDLE_M = (face.at[0] + ox, JORY['idle']['frame_height'] - front.shape[0] + face.at[1])


def mouth(name, pts, width=3, row=None):
    j = JORY[name]
    row = row or ('down' if 'down' in j['directions'] else j['directions'][0])
    sh = np.asarray(Image.open(j['file']).convert('RGBA'))
    r = j['directions'].index(row)
    band = sh[r * j['frame_height'] : (r + 1) * j['frame_height']]
    _, spec = S.drawn_mouth_overlay(
        band,
        j['frame_width'],
        j['frame_height'],
        j['columns'],
        pts,
        width=width,
        shapes=3,  # two rows at the most from the front: a third runs into his chin and reads as a beard
        lip_from=3,
        colours=((70, 26, 34), (168, 84, 74)),
        out=f'sprites/jory_{name}_mouth.png',
    )
    if j['rows'] > 1:
        spec['directions'] = [row]
    j['talk_overlay'] = spec


mouth('idle', [IDLE_M, (IDLE_M[0], IDLE_M[1] - 1)])
wo_ = JORY['walk']
mouth(
    'walk',
    [
        (
            wo_['frame_width'] // 2 + IDLE_M[0] - JORY['idle']['frame_width'] // 2,
            wo_['frame_height'] - JORY['idle']['frame_height'] + IDLE_M[1],
        )
    ]
    * 4,
)
mouth('ears', [(28, 17)])


def side_mouth(c):
    """The lips of a face in profile: the darkest warm pixel near the front of the jaw."""
    r, g, b = (c[..., i].astype(int) for i in range(3))
    a = c[..., 3] > 0
    skin = a & (r > 200) & (r > g + 40) & (g > b)
    lab, n = ndimage.label(skin[: int(c.shape[0] * 0.5)])
    s = ndimage.sum(skin[: int(c.shape[0] * 0.5)], lab, range(1, n + 1))
    f = lab == int(np.argmax(s)) + 1
    ys, xs = np.nonzero(f)
    y1 = ys.max()
    best = None
    for y in range(y1 - 6, y1 - 1):
        for x in range(xs.max() - 6, xs.max()):
            if a[y, x] and r[y, x] < 190 and r[y, x] > b[y, x] and (best is None or r[y, x] - 25 * y < best[0]):
                best = (r[y, x] - 25 * y, x, y)
    return (best[1], best[2]) if best else (int(xs.max()) - 2, int(y1) - 3)


for nm in (
    'lift',
    'pull',
    'scrub',
    'hide',
    'raise',
    'raise_mid',
    'gather',
    'pour',
    'mantel',
    'heave_up',
    'jar_up_stool',
    'jar_on_stool',
    'turn_key',
    'sit_up',
    'scour',
    'snip',
    'kneel',
    'grey',
    'pluck',
    'pluck_ball',
    'throw',
    'jar_up',
    'jar_on',
    'offer',
    'startle',
):
    j = JORY[nm]
    sh = np.asarray(Image.open(j['file']).convert('RGBA'))
    W = j['frame_width']
    mouth(nm, [side_mouth(sh[:, i * W : (i + 1) * W]) for i in range(j['columns'])], width=2, row=j['directions'][0])
# >>r2m
for nm in (
    'lift_dome',
    'place_stool',
    'place_stool_low',
    'set_jar',
    'offer_cloves',
    'offer_tooth',
    'offer_key',
    'offer_open',
    'scrub_low',
    'show_tick',
    'show_jar',
):
    j = JORY[nm]
    sh = np.asarray(Image.open(j['file']).convert('RGBA'))
    W = j['frame_width']
    mouth(nm, [side_mouth(sh[:88, i * W : (i + 1) * W]) for i in range(j['columns'])], width=2, row=j['directions'][0])


def front_mouth(name, x, y, at, tall, moves):
    """A face to camera: its lips at (x, y) of the drawing `tall` rows high, `moves` the frames' own shift down."""
    j = JORY[name]
    mouth(name, [(int(round(j['frame_width'] // 2 - at)) + x, j['frame_height'] - tall + y + d) for d in moves])


front_mouth('show_pan', 16, 16, 16.5, pan_.shape[0], (0, -1))
front_mouth('cheer', 28, 22, feet_mid(ch_), ch_.shape[0], (0, 0))
for n_ in PROPS:
    front_mouth(f'show_{n_}', 16, 16, feet_mid(sm), sm.shape[0], (0, -1))
# <<r2m
for n_ in ('wax', 'glass'):  # held up on his other side, where somebody else's hand would be under it
    d = JORY[f'show_{n_}_m'] = {**json.loads(json.dumps(JORY[f'show_{n_}'])), 'file': f'sprites/jory_show_{n_}_m.png'}
    im, w = np.array(Image.open(JORY[f'show_{n_}']['file']).convert('RGBA')), d['frame_width']
    S.save(np.concatenate([im[:, i * w : (i + 1) * w][:, ::-1] for i in range(d['columns'])], 1), d['file'])
    front_mouth(f'show_{n_}_m', w - 1 - (w // 2 - int(round(feet_mid(sm))) + 16) - 2 - w // 2, 16, 0, sm.shape[0], (0, -1))
_d = JORY['show_tick_m'] = {
    **json.loads(json.dumps(JORY['show_tick'])),
    'file': 'sprites/jory_show_tick_m.png',
}  # the arm he carried him in
_im, _w = np.array(Image.open(JORY['show_tick']['file']).convert('RGBA')), _d['frame_width']
S.save(np.concatenate([_im[:, i * _w : (i + 1) * _w][:, ::-1] for i in range(_d['columns'])], 1), _d['file'])
_mo = JORY['show_tick']['talk_overlay']
mouth('show_tick_m', [(_w - _mo['frame_width'] - x + _mo['frame_width'] // 2, y) for x, y in _mo['anchor']])
# a wave: his arm up as it is to pluck, and only the forearm going over and back
_pl = np.array(Image.open(JORY['pluck']['file']).convert('RGBA'))[:, : JORY['pluck']['frame_width']]
_wv = _pl.copy()
_wv[:24, 46:] = 0
for y in range(24):  # over by a cell more the higher up the arm
    dx = -round((24 - y) * 0.36)
    for x in np.nonzero(_pl[y, 46:, 3])[0] + 46:
        if _wv[y, x + dx, 3] == 0:
            _wv[y, x + dx] = _pl[y, x]
hero('wave', [_pl, _wv], fps=6, at=[_pl.shape[1] / 2] * 2)
JORY['wave']['hand'] = [list(JORY['pluck']['hand'][0])] * 2
# where the hand is when the face is the furthest skin ahead: read off the frames (fists low on the leaves, the root's neck, the pan's face, the jar's mouth)
for _n, _h in {
    'heave': [[17, 15]] * 4,
    'heave_up': [[27, 42]],
    'pour': [[23, 40]],
    'raise': [[15, 66]],
    'raise_mid': [[27, 70]],
    'recoil': [[7, 66]],
    'jar_up': [[17, 104]],
    'jar_up_stool': [[17, 145]],
    'jar_on': [[21, 50]],
    'jar_on_stool': [[21, 92]],
}.items():
    JORY[_n]['hand'] = _h
for _n, _h in MEASURED.items():
    JORY[_n]['hand'] = _h
# the same bend and tug, at the catmint: its leaves are greyer
JORY['heave_catmint'] = {**json.loads(json.dumps(JORY['heave'])), 'file': 'sprites/jory_heave_catmint.png'}
_hc = np.array(Image.open(JORY['heave']['file']).convert('RGBA'))
_r, _gr, _bl = rgb_(_hc)
_leaf = (
    (_hc[..., 3] > 0)
    & (_gr >= _r - 2)
    & (np.arange(_hc.shape[0])[:, None] >= 51)
    & (np.arange(_hc.shape[1])[None] % JORY['heave']['frame_width'] >= 44)
)
_lum = (_r + _gr + _bl) / 3
_hc[_leaf, :3] = np.stack([_lum * 0.92, _lum * 1.18 + 8, _lum * 1.2 + 14], -1)[_leaf].clip(0, 255)
S.save(_hc, JORY['heave_catmint']['file'])
mouth('heave_catmint', [(61 + dx, 23 + dy) for dx, dy in ((0, 0), (0, -1), (-1, -2), (0, -1))], width=2, row='right')


def sooty(name, x1, y0, y1):
    """His pan as it is till he scours it: the bright steel of a drawing taken down to soot, a thin worn rim left on it."""
    d = JORY[name]
    f = np.array(Image.open(d['file']).convert('RGBA'))
    r, g, b = rgb_(f)
    steel = (f[..., 3] > 0) & (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 46) & (r + g + b > 150)
    xx = np.arange(f.shape[1])[None] % d['frame_width']
    yy = np.arange(f.shape[0])[:, None]
    steel &= (xx < x1) & (yy >= y0) & (yy < y1) & ~((name == 'asleep') & (xx > 31) & (yy > 23))  # not his collar
    lum = (r + g + b) / 3
    f[steel, :3] = np.where((lum > 215)[..., None], (112, 116, 128), np.stack([lum * 0.26 + 4, lum * 0.27 + 5, lum * 0.30 + 10], -1))[steel]
    Image.fromarray(f).save(d['file'])
    return f, steel


sooty('asleep', 43, 0, 36)
sooty('rub_eyes', 36, 46, 64)
_f, _pan = sooty('sit_up', 36, 46, 64)
# the same sit with no pan by him, for when it is somebody else who has put him on the ground
JORY['sit_down'] = {**json.loads(json.dumps(JORY['sit_up'])), 'file': 'sprites/jory_sit_down.png'}
_b = _f.copy()
_r, _gr, _bl = rgb_(_b)
_grey = ndimage.binary_dilation(_pan, iterations=2) & (np.maximum(np.maximum(_r, _gr), _bl) - np.minimum(np.minimum(_r, _gr), _bl) < 46)
_grey[:49] = False
_grey[:54, 6:15] = False  # his cuff
_b[_grey] = 0
_quilt = np.array(Image.open('sprites/jory_asleep.png').convert('RGBA'))[17:46, 56:92]  # his blanket's foot


def blanketed(name, x0, y0):
    """Sat up in it: the blanket he slept under is down round his shins, its thrown-back edge in a fold."""
    f = np.array(Image.open(JORY[name]['file']).convert('RGBA'))
    for y in range(_quilt.shape[0]):
        edge = 3 + abs(y - 12) // 3 + (y % 5 == 0)
        for x in range(edge, _quilt.shape[1]):
            if _quilt[y, x, 3] and y0 + y < f.shape[0] and x0 + x < f.shape[1]:
                d = x - edge
                f[y0 + y, x0 + x] = (
                    (*OUT, 255) if d == 0 else (196, 148, 104, 255) if d < 3 else (92, 56, 56, 255) if d == 3 else _quilt[y, x]
                )
    S.save(f, JORY[name]['file'])


# the seat of his breeches, on the ground: nothing left of the pan's rim, its bowl or the blanket's edge
for y, x0, x1 in ((45, 18, 24), (46, 18, 37), (47, 18, 38), (48, 19, 38), (49, 20, 38), (50, 21, 37), (51, 23, 35)):
    for x in range(x0, x1):
        if y < 49 and _b[y, x, 3] and _b[y, x, :3].astype(int).sum() > 200:
            continue  # his apron and his thigh, as drawn
        fold = x in (25, 31) and 46 < y < 50
        rim = y == 51 or x == x0 or (y == 50 and x in (x0 + 1, x1 - 1))
        _b[y, x] = (*((62, 36, 46) if rim else (92, 56, 48) if fold or y > 48 else (122, 74, 44)), 255)
_b[48:56, 13:16] = 0  # behind his wrist
_b[51:54, 11:13] = 0
_b[53, 10] = 0
_b[49:56, 34:40][_b[49:56, 34:40, :3].sum(axis=2) < 150] = 0
for x in range(35, 38):
    _b[49, x] = (62, 36, 46, 255)
Image.fromarray(_b).save('sprites/jory_sit_down.png')
for y in range(41, 54):  # and his seat in brown over the pan, not one black shape with it
    for x in range(17, 38):
        if _f[y, x, 3] and _f[y, x, :3].astype(int).sum() < 150 and (y < 50 or (y < 54 and x > 22)):
            top = y == 41 or _f[y - 1, x, :3].astype(int).sum() > 260
            _f[y, x, :3] = (54, 30, 32) if y == 53 or (y == 49 and x < 23) else (122, 74, 44) if y < 46 and not top else (92, 54, 38)
Image.fromarray(_f).save('sprites/jory_sit_up.png')


def held(name):
    """Each frame of a set as a set of its own (<name>_0, _1 ...), for a pose whose steps say which frame is up."""
    d = JORY[name]
    for i in range(d['columns']):
        e = json.loads(json.dumps(d))
        w, file = d['frame_width'], f'sprites/jory_{name}_{i}'
        Image.open(d['file']).crop((i * w, 0, (i + 1) * w, d['frame_height'])).save(file + '.png')
        e.update(file=file + '.png', columns=1, frame_rate=0, hand=[d['hand'][i]])
        t = e.get('talk_overlay')
        if t:
            t['anchor'] = [t['anchor'][i]]
            if t.get('columns', 1) > 1:
                m = t['frame_width']
                Image.open(t['file']).crop((i * m, 0, (i + 1) * m, t['frame_height'] * t['shapes'])).save(file + '_mouth.png')
                t.update(file=file + '_mouth.png', columns=1)
        JORY[f'{name}_{i}'] = e


# the same scouring once it has begun to shine
_d = JORY['scour']
_f = np.array(Image.open(_d['file']).convert('RGBA'))
_r, _gr, _bl = rgb_(_f)
_l = _r + _gr + _bl
_xx, _yy = np.arange(_f.shape[1])[None] % _d['frame_width'], np.arange(_f.shape[0])[:, None]
_m = (
    (_f[..., 3] > 0)
    & (np.maximum(np.maximum(_r, _gr), _bl) - np.minimum(np.minimum(_r, _gr), _bl) < 26)
    & (_l > 75)
    & (_l < 330)
    & (_xx >= 25)
    & (_yy > 34)
    & (_yy < 54)
)
_f[_m, :3] = np.stack([_l * 0.42 + 104, _l * 0.42 + 116, _l * 0.42 + 132], -1).clip(0, 255)[_m]
Image.fromarray(_f).save('sprites/jory_scour_bright.png')
JORY['scour_bright'] = {**json.loads(json.dumps(_d)), 'file': 'sprites/jory_scour_bright.png'}
for k_ in ('pull', 'lift_dome', 'set_jar', 'place_stool', 'place_stool_low'):
    held(k_)


# ── round 3: the tug, the knot, the plank, the tumble ────────────────────────────────────────────────────────────────
def lean(c, dx, hinge=None):
    """The figure tipped about its feet in whole cells: the top row dx to the side, each row below a little less."""
    hinge = hinge or c.shape[0] - 6
    pad = abs(dx) + 1
    f = room_(c, left=pad, right=pad)
    out = np.zeros_like(f)
    for y in range(c.shape[0]):
        out[y] = np.roll(f[y], int(round(dx * max(0, hinge - y) / hinge)), 0)
    return out


def raw_turn(name, box, step, deg, fix=None, flip=False):
    """A drawing turned `deg` anticlockwise on its raw sheet, whole raw pixels, and only then read at `step`."""
    rgb, mask = sheet_of(name)
    x0, y0, x1, y1 = box
    rgb = (fix(rgb) if fix else rgb)[y0:y1, x0:x1]
    m = mask[y0:y1, x0:x1]
    lab, n = ndimage.label(m, np.ones((3, 3)))
    size = ndimage.sum(m, lab, range(1, n + 1))
    m = np.isin(lab, [i + 1 for i in range(n) if size[i] >= 60])
    if flip:
        rgb, m = rgb[:, ::-1], m[:, ::-1]
    H, W = m.shape
    a = np.radians(deg)
    w = int(abs(W * np.cos(a)) + abs(H * np.sin(a))) + 12
    h = int(abs(W * np.sin(a)) + abs(H * np.cos(a))) + 12
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - w / 2, yy - h / 2
    sx = np.round(W / 2 + dx * np.cos(a) - dy * np.sin(a)).astype(int)
    sy = np.round(H / 2 + dx * np.sin(a) + dy * np.cos(a)).astype(int)
    ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    out = np.zeros((h, w, 4), np.uint8)
    hit = np.zeros((h, w), bool)
    hit[ok] = m[sy[ok], sx[ok]]
    out[hit, :3] = rgb[sy[hit], sx[hit]]
    out[hit, 3] = 255
    return clean(S.crop_to_content(P.cells(out, P.grid_of(sheet_of(name)[0], step))))


def canvas(w, h, *parts):
    """Drawings laid on one empty frame, the first at the back: (drawing, x, y)."""
    f = np.zeros((h, w, 4), np.uint8)
    for g, x, y in parts:
        over(f, g, x, y)
    return f


# the tooth: both hands on the pliers, the jaws shut on it where it stands in Mossback's gum, and his whole weight going
# back and forward behind them. The jaws' tips are the hand point: they stay put while he heaves.
JAW = 39  # how far ahead of his feet the jaws close


def pliers_on(f, x0, x1, y, shut=3):
    """Long pliers from the fist at x0 to their tips at x1: two handles, the pivot, two curved jaws round `y`."""
    p = x1 - 8
    for x in range(x0, x1 + 1):
        o = 1 if x < p else (shut if x < x1 - 1 else shut - 1) if x > p + 1 else 2 if x > p else 1
        for s in (-1, 1):
            px(f, ((x, y + s * (o + 1)),), STEEL[0])
            px(f, ((x, y + s * o),), STEEL[2] if s < 0 else STEEL[1])
        if x < p:
            px(f, ((x, y),), STEEL[0])
    px(f, ((p - 1, y), (p, y), (p, y - 1), (p, y + 1)), STEEL[1])
    px(f, ((p, y - 1),), STEEL[2])


def tugging(dx, fists=21):
    c = lean(pl[1], dx)
    at = feet_mid(pl[1]) + abs(dx) + 1
    f = room_(c, right=max(0, int(at) + JAW + 4 - c.shape[1]))
    r, g, b = rgb_(f)
    arm = np.zeros(r.shape, bool)
    arm[23:36, int(at) + 2 :] = True
    fist = arm & (f[..., 3] > 0) & (r > 200) & (r > b + 60)
    x0, x1 = np.nonzero(fist.any(0))[0][[0, -1]]
    cuff = x0 - 3
    want = int(round(at)) + fists  # where the fists' front stays, whatever his back does
    move = want - min(x1, x0 + 7)
    hold = f.copy()
    f[23:36, cuff:] = 0
    lay(f, hold, arm & (np.arange(f.shape[1])[None] >= cuff), move)
    for x in range(cuff, cuff + move):  # the sleeve drawn out straight
        m = hold[23:36, cuff - 1, 3] > 0
        f[23:36, x][m] = hold[23:36, cuff - 1][m]
    f[23:36, want + 2 :] = 0  # the drawing's own stub of a tool
    lab, n = ndimage.label(f[..., 3] > 0, np.ones((3, 3)))
    keep = lab == np.argmax(ndimage.sum(f[..., 3] > 0, lab, range(1, n + 1))) + 1
    f[~keep] = 0
    return f, at, int(want), int(np.median(np.nonzero(fist)[0]))


_t = [tugging(4), tugging(-3)]
for f, at, x, y in _t:
    pliers_on(f, x + 1, int(round(at)) + JAW, y)
hero('tug', [t[0] for t in _t], fps=3, at=[t[1] for t in _t])
_o, _at, _x, _y = tugging(-11, 15)
pliers_on(_o, _x + 1, int(round(_at)) + 33, _y)
_o = room_(_o, right=8)
over(_o, tooth(), int(round(_at)) + 31, _y - 4)
hero('tooth_out', [_o], at=[_at + 7])  # a pace back from the gum: the feet too


# the snips: his pack on, the blades level and low, so they shut on the knot at the goose's breast and not on her neck
def snipping(gap):
    f = np.array(Image.open('sprites/jory_snip.png').convert('RGBA'))[:92, :64]
    f[:41, 52:] = 0
    f[41:44, 54:] = 0
    g = np.zeros_like(f)
    over(g, sc[1][16:46, :14], 10, 17)
    over(g, f, 0, 0)
    r = np.zeros_like(g)
    for y0, tip, c in ((44, 46 + gap, STEEL[1]), (43, 46 - gap, STEEL[2])):
        line(r, 54, y0, 63, tip, c)
    e = ndimage.binary_dilation(r[..., 3] > 0, np.ones((3, 3))) & (r[..., 3] == 0)
    e[:, :54] = False
    r[e] = (*STEEL[0], 255)
    over(g, r, 0, 0)
    px(g, ((53, 43), (53, 44)), STEEL[1])
    return g


hero('snip', [snipping(3), snipping(0)], fps=3.4, at=[32, 32])
MEASURED3 = {'tug': [[JAW, t[0].shape[0] - t[3]] for t in _t], 'snip': [[31, 46]] * 2, 'tooth_out': [[27, _o.shape[0] - _y]]}
for k, v in MEASURED3.items():
    JORY[k]['hand'] = v

# over like a plank: tipping with the root still held up, half way down with his cap gone from his head, and flat on his
# pack, the root in his fist and the cap on the grass beyond him
TIP_AT, PLANK, ROOT_RAW, PACK_RAW = (45, 375, 305, 690), (20, 885, 392, 988), (999, 600, 1158, 890), (535, 185, 652, 408)


def RED(rgb):
    """The plank's hair came out grey: all of his head but the face back to chestnut."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    m = np.zeros(r.shape, bool)
    m[885:988, 20:112] = True
    m[885 + 16 : 885 + 58, 54:112] = m[885 + 56 : 885 + 70, 74:112] = False
    return ramp(rgb, m & (r + g + b > 150) & (b < 200) & (r - b < 70), HAIR)


tip0 = raw_turn('jory_deaths_a', TIP_AT, KD, 24, brown_hair(84, 400, 150, 462))
tip1, tip2 = raw_turn('jory_deaths_a', PLANK, KD, -46, RED), raw_turn('jory_deaths_a', PLANK, KD, -7, RED)
pack1, pack2 = raw_turn('jory_model', PACK_RAW, K, 45), raw_turn('jory_model', PACK_RAW, K, 83)
root0, root1, root2 = raw_turn('items', ROOT_RAW, 290 / 26, 24), raw_turn('items', ROOT_RAW, 290 / 26, 50), np.rot90(item_of('root', 26))
cap_off = S.crop_to_content(np.array(Image.open('sprites/jory_fall.png').convert('RGBA'))[7:25, :15])
cap_down = S.crop_to_content(np.array(Image.open('sprites/jory_cheer.png').convert('RGBA'))[:15, :20])


def gripped(f, body, x, y, box):
    """The fist of `body` (laid at x, y) back over what has been put in it."""
    for q, p in zip(*np.nonzero(skin_of(body, *box))):
        f[y + q, x + p] = body[q, p]
    return f


def flat_out(cap):
    x, y = (22, 82) if cap else (0, 0)  # with his cap: still up in the air, where the card has it
    parts = [(pack2, x + 14, y + 14), (tip2, x, y), (root2, x + 50, y + 17)] + ([(cap_down, 23, 0)] if cap else [])
    return gripped(canvas(x + 97, y + 31, *parts), tip2, x, y, (46, 20, 58, 28))


go0 = gripped(canvas(82, 78, (tip0, 0, 4), (root0, 32, 2)), tip0, 0, 4, (34, 0, 44, 10))
go1 = gripped(canvas(82, 92, (pack1, 11, 44), (tip1, 0, 14), (root1, 31, 60), (cap_off, 24, 0)), tip1, 0, 14, (28, 44, 42, 56))
hero('topple', [go0, go1], fps=6, loop=False, at=[52, 40])
hero('stiff', [flat_out(True)], at=[22 + 49])
other('source/stiff_bare', [flat_out(False)], at=[49])

# off his feet: half way round, his ankles where the fist has them (the frame's top, as in `dangle`)
half = raw_turn('jory_poses_c', (440, 694, 585, 1005), KC, -58, flip=True)
line(half, 30, 46, 24, 51, (40, 36, 48))
hero('dangle_in', [room_(half, down=87 - half.shape[0])], at=[72])

# into the thorns: the other leg up, the stems dragged with it
_g = S.crop_to_content(np.array(Image.open('sprites/jory_thorns.png').convert('RGBA')))
_h = _g.copy()
CUT = 52  # the hem of his coat
_xs = np.nonzero(_g[CUT, 25:, 3])[0] + 25
_h[CUT:] = 0
for y, x in zip(*np.nonzero(_g[CUT:, :, 3])):
    q = int(_xs.min() + _xs.max()) - x
    if 0 <= q < _h.shape[1]:
        _h[CUT + y, q] = _g[CUT + y, x]
_h = shift(_h, (0, CUT), dy=1)
hero('thorns', [_g, _h], fps=4, directions=('up',), at=[(_xs.min() + _xs.max()) / 2] * 2)

# the root with its arms folded, stood on his palm
SULK = (  # its face and its arms, set by hand: brows down, mouth down, elbows out
    '..llllmmmd.',
    '..klllmmkd.',
    '..lkllmkmd.',
    '..lekllekd.',
    '..llllmmmd.',
    '..llkkkmmd.',
    '..lkllmkmd.',
    '.kllllmmmdk',
    'kllkkkkkkmk',
    'kllllllmmmk',
    'kmkkkkkllmk',
    '.kkmllmmkk.',
    '..kllmmmdk.',
)
_root = item_of('root', 32)
for y, row in enumerate(SULK):
    for x, c in enumerate(row):
        if c != '.':
            _root[11 + y, 4 + x] = (
                *{'l': (232, 190, 124), 'm': (206, 156, 98), 'd': (150, 100, 80), 'k': (58, 34, 36), 'e': (250, 240, 214)}[c],
                255,
            )
_a = palm(sm, _root, 40, 24, up=14)
hero('show_mandrake', [_a, breath(_a)], fps=1.2, directions=('down',), at=[feet_mid(sm)] * 2)
front_mouth('show_mandrake', 16, 16, feet_mid(sm), sm.shape[0], (0, -1))

# for the film: him glad to our face, and him turned to look
_g = front.copy()
x, y = face.at
y -= 1
smile(_g, x, y)
hero('idle_grin', [_g], directions=('down',))
hero('idle_side', [side])

for nm in ('tug', 'tooth_out', 'snip', 'idle_side'):
    j = JORY[nm]
    sh = np.asarray(Image.open(j['file']).convert('RGBA'))
    W = j['frame_width']
    mouth(nm, [side_mouth(sh[:, i * W : (i + 1) * W]) for i in range(j['columns'])], width=2, row='right')
front_mouth('idle_grin', face.at[0], face.at[1] - 1, feet_mid(front), front.shape[0], (0,))

# the key's own navy, read as outline here and there: the outline's colour
for k in list(JORY):
    _f = np.array(Image.open(JORY[k]['file']).convert('RGBA'))
    _m = (_f[..., 3] > 0) & (_f[..., 0] < 12) & (_f[..., 1] < 12) & (_f[..., 2] > 40)
    if _m.any():
        _f[_m, :3] = OUT
        S.save(_f, JORY[k]['file'])

# ── put down hard: his pack still on his back; and the tooth in the pliers from the pull to the end of the line ─────
_idle = np.array(Image.open(JORY['idle']['file']).convert('RGBA'))
_pack = _idle[90:180, :46].copy()
_pack[:16] = _pack[46:] = 0
_pack[:, 16:] = 0
r_, g_, b_ = rgb_(_pack)
_pack[(g_ > r_ + 8) & (g_ > b_ + 8)] = 0  # not his sleeve
_sit = np.array(Image.open('sprites/jory_sit_down.png').convert('RGBA'))
_full = np.zeros_like(_sit)
over(_full, _pack[: _sit.shape[0], :], 0, 1)
over(_full, _sit, 0, 0)
_on_pan = _full.copy()  # as he sat on the skillet, that much off the ground


def sat_down(f, by=5):
    """The same sit with nothing under him: his boots and the hand he leans on come up to where his seat is."""
    yy, xx = np.mgrid[0 : f.shape[0], 0 : f.shape[1]]
    shins = np.where(xx < 49, yy > 50 - (xx - 38) * 7 / 9, yy > 43.5 - (xx - 49) * 1.1) & (xx > 37)
    hand = (yy > 50) & (xx < 14)
    up = np.zeros_like(f)
    up[:-by][(shins | hand)[by:]] = f[by:][(shins | hand)[by:]]
    body = f.copy()
    body[shins | hand] = 0
    body[46:, :14] = 0
    over(up, body, 0, 0)
    return up[:-by]


_full = sat_down(_full)
Image.fromarray(_full).save('sprites/jory_sit_down.png')
JORY['sit_down']['frame_height'] = _full.shape[0]
_show = np.array(Image.open(JORY['show_tooth']['file']).convert('RGBA'))[:, : JORY['show_tooth']['frame_width']]
_gold = _show[16:32, 61:71].copy()  # the pliers stood up, the tooth in their jaws
r_, g_, b_ = rgb_(_gold)
_gold[(r_ > 200) & (g_ > 110) & (g_ < 200) & (b_ > 90) & (np.arange(16)[:, None] > 13)] = 0  # not his palm
_of = np.array(Image.open(JORY['offer_tooth']['file']).convert('RGBA'))
_of[30:39, 69:78] = 0
over(_of, _gold, 69, 21)
_of = fist(_of, 74, 39)
hero('offer_toll', [_of], at=[_of.shape[1] / 2])
mouth('offer_toll', [side_mouth(_of[:88])], width=2, row='right')
_st = room_(_full, up=4)
_arm = _of[:46].copy()
_arm[:, :44] = 0
_arm[:, 44:66][:29] = 0  # his sleeve and hand, and what is in it; not his face or his coat
r_, g_, b_ = rgb_(_arm)
_arm[36:, 44:52][(r_ > g_)[36:, 44:52]] = 0
over(_st, _arm, -20, 0)
hero('sit_tooth', [_st], at=[_full.shape[1] / 2])
# ── into the brambles: he goes into the dark by steps, never see-through ──────────────────────────────────────────────
_th = np.array(Image.open(JORY['thorns']['file']).convert('RGBA'))
_w = JORY['thorns']['frame_width']
_steps = []
for k in (1.0, 0.62, 0.34):  # two struggles in each light, one drawing after another in one set: no walk between shows him in the sun
    d = _th.copy()
    d[..., :3] = (_th[..., :3] * k + np.array((12, 14, 24)) * (1 - k)).astype(np.uint8)
    _steps += [d[:, i * _w : (i + 1) * _w] for i in range(2)]
hero('thorns', _steps, fps=4, loop=False, directions=('up',), at=[_w / 2] * 6)


# ── on the ground: one dark row under him where he touches the grass, instead of a round shadow under a tilted sack ───
def contact(name, up=12, dark=(66, 74, 44)):
    d = JORY[name]
    im = np.array(Image.open(d['file']).convert('RGBA'))
    w, h, n = d['frame_width'], im.shape[0], d['columns']
    im = np.pad(im, ((0, 1), (0, 0), (0, 0)))
    for i in range(n):
        a = im[:, i * w : (i + 1) * w, 3] > 0
        foot = h - 1 - np.argmax(a[:h][::-1], 0)
        for x in range(w):
            if a[:, x].any() and foot[x] >= h - 1 - up:
                im[foot[x] + 1, i * w + x] = (*dark, 255)
    Image.fromarray(im).save(d['file'])
    d['frame_height'] = h + 1
    m = json.load(open(f'sprites/jory_{name}.json'))
    m['frame_height'] = h + 1
    json.dump(m, open(f'sprites/jory_{name}.json', 'w'), indent=1)


blanketed('rub_eyes', 37, 33)
blanketed('sit_up', 35, 31)
# and up: one knee, his pack back on, the pan off the grass in his hand
JORY['rise'] = {**json.loads(json.dumps(JORY['kneel'])), 'file': 'sprites/jory_rise.png'}
_k = np.array(Image.open(JORY['kneel']['file']).convert('RGBA'))
_p = np.array(Image.open('sprites/jory_rub_eyes.png').convert('RGBA'))[50:63, :36][:, ::-1]
_h = _k[48:58, 42:53].copy()
for _y, _x in zip(*np.nonzero(_p[..., 3])):
    _q = _p[_y, _x, :3].astype(int)
    _rx = 35 - _x  # as it lay by him: inside the pan's own oval, or along its handle
    _in = ((_rx - 23.5) / 13) ** 2 + ((_y + 50 - 56.5) / 6.8) ** 2 <= 1 or (_rx < 13 and _y < 5)
    if _in and _q.max() - _q.min() < 34 and 53 + _y < _k.shape[0]:
        _k[53 + _y, 13 + _x] = _p[_y, _x]
for _x in range(33, 49):  # the handle: from the rim to his fingers, its top edge lit, or it is lost on his knee
    for _y, _c in ((54, OUT), (55, (112, 114, 130)), (56, (52, 54, 66)), (57, OUT)):
        _k[_y, _x] = (*_c, 255)
_m = (_h[..., 3] > 0) & (_h[..., 0] > 140)
_k[48:58, 42:53][_m] = _h[_m]  # his fingers over the handle
S.save(_k, JORY['rise']['file'])

# his pack stands on the grass behind him until he is up and it is on his back
_pk = np.array(Image.open(JORY['climb']['file']).convert('RGBA'))[21:48, 13:35].copy()  # as it is from behind, the pan not hung on it yet
_pr, _pg, _pb = rgb_(_pk)
_pk[(_pg > _pr - 4) & (_pg > _pb + 4) | (_pg > _pr + 8)] = 0  # not his sleeves
for _y in range(3, 25):
    for _x in range(7, 21):
        _v = _pk[_y, _x, :3].astype(int)
        if (_x - 14.5) ** 2 + (_y - 17.5) ** 2 < 56 or (12 <= _x <= 15 and 5 < _y < 12):
            _pk[_y, _x] = (
                *(
                    (58, 34, 36)
                    if _y == 15 or _x == 8
                    else (188, 172, 140) if _y in (16, 17) and _x == 14 else (128, 76, 44) if _x < 15 else (98, 58, 44)
                ),
                255,
            )
_solid = np.pad(_pk[..., 3] > 0, 1)
for _y in range(_pk.shape[0]):
    for _x in range(_pk.shape[1]):
        if _pk[_y, _x, 3] and not (_solid[_y, _x + 1] and _solid[_y + 2, _x + 1] and _solid[_y + 1, _x] and _solid[_y + 1, _x + 2]):
            _pk[_y, _x] = (*OUT, 255)
for n in ('asleep', 'rub_eyes', 'sit_up'):
    d = JORY[n]
    im = np.array(Image.open(d['file']).convert('RGBA'))
    w, h, ph = d['frame_width'], im.shape[0], _pk.shape[0]
    up = max(0, ph - (h - 24))  # its foot 24 rows behind his
    im = np.pad(im, ((up, 0), (0, 0), (0, 0)))
    for i in range(d['columns']):
        spot = im[h + up - 24 - ph : h + up - 24, i * w + w // 2 + 4 : i * w + w // 2 + 4 + _pk.shape[1]]
        free = (spot[..., 3] == 0) & (_pk[..., 3] > 0)
        spot[free] = _pk[free]
    Image.fromarray(im).save(d['file'])
    d['frame_height'] = h + up
    m = json.load(open(f'sprites/jory_{n}.json'))
    m['frame_height'] = h + up
    json.dump(m, open(f'sprites/jory_{n}.json', 'w'), indent=1)
# then his pack is on, the blanket and the pan still by him; then a knee and the bedding in a bundle; then up, with the pan
_su = np.array(Image.open(JORY['sit_up']['file']).convert('RGBA'))
_sd = _on_pan
_su = _su[-_sd.shape[0] :]
_pan_only = _su.copy()
_pan_only[:44] = 0
_pan_only[:, 38:] = 0
_sk = np.where(_sd[..., 3:] > 0, _sd, _pan_only)
JORY['sit_packed'] = {**json.loads(json.dumps(JORY['sit_down'])), 'file': 'sprites/jory_sit_packed.png', 'frame_height': _sd.shape[0]}
S.save(_sk, JORY['sit_packed']['file'])
blanketed('sit_packed', 35, 31)
_b = _hv0 = np.array(Image.open(JORY['heave']['file']).convert('RGBA'))[:, : JORY['heave']['frame_width']].copy()
_r, _gr, _bl = rgb_(_b)
_leaf = (_gr >= _r - 4) & (np.mgrid[0 : _b.shape[0], 0 : _b.shape[1]][0] >= 50) & (np.mgrid[0 : _b.shape[0], 0 : _b.shape[1]][1] >= 38)
_b[_leaf] = 0
_hy, _hx = np.nonzero((_b[..., 3] > 0) & (_r > 190) & (np.mgrid[0 : _b.shape[0], 0 : _b.shape[1]][0] > 44))
_px, _py = int(_hx.mean()) - 6, int(_hy.max()) - 3
_keep = _b.copy()
_kpan = np.array(Image.open(JORY['rise']['file']).convert('RGBA'))
_kw = _kpan[52:66, 11:36].copy()
_kr, _kg, _kb = rgb_(_kw)
_kw[(np.maximum(np.maximum(_kr, _kg), _kb) - np.minimum(np.minimum(_kr, _kg), _kb)) > 30] = 0
_b = np.pad(_b, ((0, 6), (0, 12), (0, 0)))[: _b.shape[0]]
for y, x in zip(*np.nonzero(_kw[..., 3])):
    y, x_ = y + 4, x + 9  # clear of his fist, on its handle
    if 0 <= _py + y < _b.shape[0] and 0 <= _px + x_ < _b.shape[1] and (_b[_py + y, _px + x_, 0] < 190):
        _b[_py + y, _px + x_] = _kw[y - 4, x]
for q in range(11):  # the handle, out of his fist and down to the rim
    for d, c_ in ((-1, OUT), (0, (112, 114, 130)), (1, (52, 54, 66)), (2, OUT)):
        yy, xx = _py + 1 + q // 2 + d, _px + 2 + q
        if yy < _b.shape[0] and xx < _b.shape[1] and _b[yy, xx, 0] < 190:
            _b[yy, xx] = (*c_, 255)
_b = np.pad(_b, ((0, 0), (12, 0), (0, 0)))
hero('stoop', [_b], at=[_b.shape[1] / 2])
_id = np.array(Image.open(JORY['idle_side']['file']).convert('RGBA'))[:, : JORY['idle_side']['frame_width']]
_id = np.pad(_id, ((0, 0), (10, 10), (0, 0)))
_xs = np.nonzero(_id[..., 3].any(0))[0]
for y in range(24):  # hung edge-on behind his pack, on its way to its hook
    for x in range(7):
        if ((x - 3) / 3.4) ** 2 + ((y - 12) / 12) ** 2 <= 1:
            yy, xx = _id.shape[0] - 66 + y, _xs.min() - 4 + x
            if _id[yy, xx, 3] == 0:
                _id[yy, xx] = (*(OUT if x in (0, 6) or y in (0, 23) else (88, 90, 104) if x == 1 else (44, 46, 58)), 255)
hero('stow', [_id], at=[_id.shape[1] / 2])
_k = np.pad(np.array(Image.open(JORY['rise']['file']).convert('RGBA')), ((0, 0), (14, 14), (0, 0)))
for _y, (_x0, _x1) in enumerate(((84, 95), (81, 98), (79, 100), (78, 101), (78, 101), (79, 100), (80, 99))):
    for _x in range(_x0, _x1):
        _yy = _k.shape[0] - 7 + _y
        if _k[_yy, _x, 3] == 0:
            _edge = _y in (0, 6) or _x in (_x0, _x1 - 1)
            _k[_yy, _x] = (
                *(OUT if _edge else (196, 148, 104) if _y == 1 else (92, 56, 56) if _y == 4 or _x % 9 == 0 else (142, 94, 60)),
                255,
            )
S.save(_k, JORY['rise']['file'])
JORY['rise']['frame_width'] = _k.shape[1]
JORY['gather_in'] = {**json.loads(json.dumps(JORY['gather'])), 'file': 'sprites/jory_gather_in.png'}  # the scoop, full
_gi = np.array(Image.open(JORY['gather']['file']).convert('RGBA'))
_gh = _gi[16:34, 60:70].copy()
tipped(_gi, with_seeds(small_jar()), 71, 24, 62)
_gm = (_gh[..., 3] > 0) & (_gh[..., 0] > 150) & (_gh[..., 0] > _gh[..., 2].astype(int) + 30)
_gi[16:34, 60:70][_gm] = _gh[_gm]
S.save(_gi, JORY['gather_in']['file'])
JORY['gather_mid'] = {
    **json.loads(json.dumps(JORY['gather'])),
    'file': 'sprites/jory_gather_mid.png',
}  # and on its way: a third full, more at its mouth
_gi = np.array(Image.open(JORY['gather']['file']).convert('RGBA'))
_j3, _jf = small_jar(), with_seeds(small_jar())
_j3[14:] = _jf[14:]
tipped(_gi, _j3, 71, 24, 62)
_gi[16:34, 60:70][_gm] = _gh[_gm]
_gi = np.pad(_gi, ((0, 0), (0, 0), (0, 0)))
for x, y in ((80, 14), (78, 17), (81, 19), (76, 13), (79, 22)):
    if y < _gi.shape[0] and x < _gi.shape[1]:
        _gi[y, x] = (255, 248, 222, 255)
S.save(_gi, JORY['gather_mid']['file'])
contact('asleep')
contact('rub_eyes')

# ── every mouth where the face is, measured by eye on each drawing: the guess above took an ear, a cheek or his collar
#    for lips. (left, top) of the opening in each frame, and how wide it is. Last of all, so no copy of a pose keeps an old one
for n, eyes in (('show_pan', [(18, 0), (17, 1)]),):  # painted with his mouth open: shut, so that it can open and close
    im = np.array(Image.open(JORY[n]['file']).convert('RGBA'))
    for y, i in eyes:
        x = i * JORY[n]['frame_width'] + 27
        im[y - 1 : y + 1, x : x + 3] = im[y - 2, x : x + 1]
        im[y - 1, x : x + 3] = (168, 84, 74, 255)
    S.save(im, JORY[n]['file'])
im = np.array(Image.open(JORY['cheer']['file']).convert('RGBA'))
for i in range(2):  # his grin a row higher, and a chin under it
    x = i * JORY['cheer']['frame_width']
    im[22:24, x + 26 : x + 33] = im[24, x + 27 : x + 32] = im[20, x + 27]
    im[22, x + 27 : x + 32] = (255, 238, 206, 255)
    im[23, x + 28 : x + 31] = (112, 40, 44, 255)
S.save(im, JORY['cheer']['file'])
im = np.array(Image.open(JORY['idle_grin']['file']).convert('RGBA'))
im[15:17, 16] = im[15:17, 21] = im[13, 17]  # and the grin he stands with, inside his face
S.save(im, JORY['idle_grin']['file'])
SHOWN = [(41, 27), (41, 26)]  # facing us with a thing held up
MOUTH_AT = {
    'kneel': ([(59, 21)], 2),
    'pour': ([(57, 19)], 2),
    'heave_up': ([(53, 19)], 2),
    **{n: ([(57, 18)] * 2, 2) for n in ('place_stool', 'place_stool_low')},
    **{f'{n}_{k}': ([(57, 18)], 2) for n in ('place_stool', 'place_stool_low') for k in (0, 1)},
    **{n: ([(30, 18), (30, 19), (30, 19), (30, 19)], 3) for n in ('scour', 'scour_bright')},
    'walk': ([(21, 17), (22, 16), (23, 17), (22, 16)], 3),
    **{n: ([(40, 18)], 2) for n in ('pluck', 'pluck_ball')},
    'wave': ([(40 + (JORY['wave']['frame_width'] - JORY['pluck']['frame_width']) // 2, 18)] * 2, 2),
    'throw': ([(41, 19), (40, 17)], 2),
    'raise': ([(26, 18)], 2),
    'pull': ([(38, 17), (25, 17), (23, 17), (25, 17)], 3),
    **{f'pull_{k}': ([p], 3) for k, p in enumerate([(38, 17), (25, 17), (23, 17), (25, 17)])},
    'snip': ([(38, 18)] * 2, 2),
    'jar_up': ([(37, 31)], 2),
    'jar_up_stool': ([(28, 28)], 2),
    'jar_on': ([(32, 17)], 2),
    'jar_on_stool': ([(30, 17)], 2),
    'grey': ([(27, 17)], 2),
    'mantel': ([(35, 19), (29, 20)], 2),
    'lift_dome': ([(31, 16), (21, 16), (31, 16)], 3),
    **{f'lift_dome_{k}': ([p], 3) for k, p in enumerate([(31, 16), (21, 16), (31, 16)])},
    'set_jar': ([(51, 22)] * 2, 2),
    **{f'set_jar_{k}': ([(51, 22)], 2) for k in (0, 1)},
    'show_pan': ([(27, 17), (27, 16)], 3),
    'show_tick': ([(32, 17)] * 2, 2),
    'show_jar': ([(32, 17)], 2),
    **{f'show_{n}': (SHOWN, 3) for n in PROPS},
    'show_mandrake': ([(41, 31), (41, 30)], 3),
    **{f'offer_{n}': ([(48, 25)], 2) for n in ('cloves', 'tooth', 'key')},
    'offer_toll': ([(49, 26)], 2),
    'offer_open': ([(38, 15)], 2),
    'scrub_low': ([(58, 18)] * 2, 2),
    'cheer': ([(27, 22)] * 2, 5),
    'idle_grin': ([(17, 15)], 4),
    'idle_side': ([(27, 15)], 2),
    'tug': ([(35, 15), (31, 15)], 3),
    'tooth_out': ([(28, 15)], 3),
    'rise': ([(73, 21)], 2),
    'hide': ([(36, 18)], 2),
    'startle': ([(37, 18)], 2),
}
for n in ('show_wax', 'show_glass', 'show_tick'):  # and the same drawn the other way about
    pts, wd_ = MOUTH_AT[n]
    MOUTH_AT[n + '_m'] = ([(JORY[n + '_m']['frame_width'] - wd_ - x, y) for x, y in pts], wd_)
for n, (pts, wd_) in MOUTH_AT.items():
    if n in [f'show_{p}' for p in PROPS] + ['show_mandrake', 'show_wax_m', 'show_glass_m']:  # their faces were drawn without lips
        im = np.array(Image.open(JORY[n]['file']).convert('RGBA'))
        for i, (x, y) in enumerate(pts):
            im[y, i * JORY[n]['frame_width'] + x : i * JORY[n]['frame_width'] + x + 3] = (168, 84, 74, 255)
        S.save(im, JORY[n]['file'])
    mouth(n, [(x + wd_ // 2, y) for x, y in pts], width=wd_)
json.dump(JORY, open('sprites/jory.json', 'w'), indent=1)

# ── the witch, the troll, the wolf ───────────────────────────────────────────────────────────────────────────────────
KW2 = 352 / 94
wi = lambda *b: grab('witch', b, KW2)
peer = wi(540, 18, 726, 380)
cnt1, cnt2 = wi(815, 116, 1035, 358), wi(1110, 104, 1302, 358)
glare, horror, puff = wi(66, 440, 262, 752), wi(930, 396, 1066, 764), wi(1112, 484, 1342, 720)
M = S.mirror
KW3 = 330 / 94
wc = lambda *b: grab('witch_c', b, KW3)
wb = lambda *b, k=700 / 96: grab('witch_b', b, k, loose=False)
gait = [wc(50, 20, 290, 378), wc(470, 10, 620, 380), wc(780, 18, 1000, 378), wc(1120, 12, 1320, 378)]
hold = wb(35, 40, 424, 750)
wind_ = wb(460, 38, 912, 725)
cast = wb(842, 150, 1350, 720)
wal = [M(c) for c in gait]
bun = lambda c: float(np.nonzero(c[2:8, :, 3].any(0))[0].mean())
other('witch_walk_l', wal, fps=5, at=[bun(c) + 8 for c in wal])
other('witch_peer_l', [M(peer)])
a1 = [cnt1.shape[1] - feet_mid(cnt1, 12), cnt2.shape[1] - feet_mid(cnt2, 12)]
other(
    'witch_count_l',
    [M(cnt1), shift(M(cnt1), (0, 40), dx=1), M(cnt2), shift(M(cnt2), (0, 40), dx=1)],
    fps=1.2,
    at=[a1[0], a1[0], a1[1], a1[1]],
)
other('witch_glare', [glare])
tip2 = hold.copy()
q_ = tip2.astype(int)
lit_ = (q_[..., 3] > 0) & (q_[..., 1] > q_[..., 0] + 40) & (np.arange(tip2.shape[1])[None] > tip2.shape[1] * 0.6)
tip2[lit_, :3] = np.minimum(255, tip2[lit_, :3].astype(int) + 60)
other('witch_hold', [hold, tip2], fps=3)
other('witch_wind', [wind_, shift(wind_, (0, 30), dx=-1)], fps=8)
q_ = cast[..., :3].astype(int)
arm_ = (cast[..., 3] > 0) & (q_[..., 0] > 190) & (q_[..., 0] > q_[..., 2] + 40) & (np.arange(cast.shape[0])[:, None] < 28)
hx = int(np.nonzero(arm_.any(0))[0].max())
hy = int(np.median(np.nonzero(arm_[:, hx - 3 : hx + 1])[0]))
spent = cast.copy()
spent[:, hx + 1 :][(np.arange(cast.shape[0])[:, None] < 42) & (cast[:, hx + 1 :, 3] > 0)] = 0  # the burst has left: the bare needle
for x in range(hx + 1, min(cast.shape[1], hx + 15)):
    for d, c_ in ((-1, OUT), (0, (236, 240, 246)), (1, (150, 156, 176)), (2, OUT)):
        spent[hy + d, x] = (*c_, 255)
_l, _n = ndimage.label(spent[..., 3] > 0, np.ones((3, 3)))
spent[_l != np.argmax(ndimage.sum(spent[..., 3] > 0, _l, range(1, _n + 1))) + 1] = 0
other('witch_cast', [cast, spent], at=[feet_mid(cast)] * 2)
other('witch_wind_l', [M(wind_), shift(M(wind_), (0, 30), dx=1)], fps=8)
other('witch_cast_l', [M(cast), M(spent)], at=[cast.shape[1] - feet_mid(cast)] * 2)
other('witch_horror', [horror, shift(horror, (0, 30), dx=1)], fps=4)
KT = 341 / 76
tr = [
    grab('troll', b, KT)
    for b in (
        (4, 28, 340, 382),
        (348, 28, 684, 382),
        (690, 28, 1026, 382),
        (1033, 28, 1370, 382),
        (6, 415, 340, 768),
        (350, 415, 682, 768),
        (693, 415, 1030, 768),
    )
]
mid_t = [c.shape[1] - 38 for c in tr]
TA = [c.shape[1] - 38 for c in tr]


def tr_(i, dy=None):
    return shift(tr[i], (14, 30), dy=dy) if dy else tr[i]


order, opened = [0, 1, 3, 3, 4, 6, 5], [2, 1, 3, 3, 4, 5, 5]  # ache, wince, chew, chew, numb, calm, bliss
tf = boxed([tr_(i, 1 if k == 3 else None) for k, i in enumerate(order)] + [tr_(i) for i in opened], [TA[i] for i in order + opened])
n = len(order)
TUSK = (
    'hhl.',
    'hllb',
    'hllb',
    'hlbd',
    '.lbd',
)  # one big gold tooth, on the side Jory comes from, as in his portrait
GOLD = {'h': (255, 246, 190), 'l': (255, 214, 92), 'b': (232, 160, 44), 'd': (150, 88, 34)}


def tusk(f, x0, y0, rows=TUSK):
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            if c != '.':
                px(f, ((x0 + x, y0 + y),), GOLD[c])


def own_tooth(f, x0, x1, y0, y1, at):
    """Mouth shut: the gold the sheet drew at the far corner goes, and the one tooth stands over his lip on the near side."""
    r, g, b = rgb_(f)
    z = np.zeros(r.shape, bool)
    z[y0:y1, x0:x1] = True
    z &= (r > 150) & (g > 100) & (r > b + 70)
    z = ndimage.binary_dilation(z, iterations=1) & (np.arange(r.shape[1])[None] >= x0 - 1)
    keep = f.copy()
    for y, x in zip(*np.nonzero(z)):  # the lip carried on across it
        f[y, x] = keep[y, x0 - 3]
    tusk(f, *at, rows=('.h.', 'hlb', 'hlb', 'lbd'))


for f in (tf[4], tf[n + 4]):
    r, g, b = rgb_(f)
    old = np.zeros(r.shape, bool)
    old[20:30, 41:48] = True
    old &= (r > 105) & (g > 85)  # the two small ones the sheet drew further in
    f[old, :3] = np.where(np.arange(f.shape[0])[:, None, None] < 25, (30, 16, 34), (176, 84, 88))[np.nonzero(old)[0], 0]
    tusk(f, 33, 20)
own_tooth(tf[0], 39, 44, 18, 26, (30, 19))
# down to the pliers with his mouth open, his seat where it always is; and up again without it
_ln = grab('troll_lean', (348, 28, 684, 382), KT)
_am = grab('troll_lean', (1033, 28, 1370, 382), KT)
LEAN = boxed([_ln, _am], [c.shape[1] - 38 for c in (_ln, _am)])
px(LEAN[0], [(x, y) for x in range(33, 38) for y in range(22, 27)], (30, 16, 34))  # not there
tusk(LEAN[0], 26, 27)  # but where it has always been
other('troll_lean', LEAN, box=False)
S.save_sheet(tf[:n], 'sprites/troll.png', frame_rate=0, scale=SCALE)
S.save(np.vstack([np.hstack(tf[:n]), np.hstack(tf[n:]), np.hstack(tf[n:])]), 'sprites/troll_talk.png')


def troll_reach(deg, sheet='troll_c'):
    """Mossback sitting as ever with one enormous arm out: the drawn arm turned `deg` further up about his shoulder on the
    raw sheet (whole raw pixels), his own body over its root. Drawn facing the other way, read back mirrored."""
    rgb, mask = sheet_of(sheet)
    x0, y0, x1, y1 = 690, 150, 1376, 768
    rgb = rgb[y0:y1, x0:x1].copy()
    m = mask[y0:y1, x0:x1].copy()
    lab, n_ = ndimage.label(m, np.ones((3, 3)))
    z = ndimage.sum(m, lab, range(1, n_ + 1))
    keep = lab[620 - y0, 800 - x0]
    m = lab == keep
    if sheet == 'troll_c':
        m[502 - y0 :, 1283 - x0 : 1353 - x0] = False  # what he pinches is Jory, not a string
    yy, xx = np.mgrid[y0:y1, x0:x1]
    arm = m & (xx > 938) & (yy < 575)
    body = m & ~((xx > 962) & (yy < 575))
    px, py = 940, 532
    a = np.radians(deg)
    H, W = m.shape
    dx, dy = xx - px, yy - py
    sx = np.round(px + dx * np.cos(a) - dy * np.sin(a)).astype(int) - x0
    sy = np.round(py + dx * np.sin(a) + dy * np.cos(a)).astype(int) - y0
    ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    out = np.zeros((H, W, 4), np.uint8)
    hit = np.zeros((H, W), bool)
    hit[ok] = arm[sy[ok], sx[ok]]
    out[hit, :3] = rgb[sy[hit], sx[hit]]
    out[hit, 3] = 255
    out[body, :3] = rgb[body]
    out[body, 3] = 255
    return M(clean(S.crop_to_content(P.cells(out, P.grid_of(sheet_of(sheet)[0], KT), off=(y0, x0)))))


tc = [troll_reach(32), troll_reach(13), troll_reach(13, 'troll_d')]
other(
    'troll_take', [M(grab('troll_d', (4, 28, 660, 382), KT))], at=[M(grab('troll_d', (4, 28, 660, 382), KT)).shape[1] - 38]
)  # his palm out for the twist
FIST = (  # the ring of finger and thumb shut on what is in it
    '..kkkkkkkkkk',
    '.klllllmmmmm',
    'kllmmmmmmmmm',
    'kmmmmmmmmmss',
    '.kkssssssskk',
    '.kkkkkkkkkkm',
    'klllllmmmmmm',
    'kmmmmmmmmmmm',
    'ksmmmmmmmmss',
    '.kkkssssskkk',
)
tc = boxed(tc, [c.shape[1] - 38 for c in tc])
for f, x0, y0 in ((tc[0], 21, 13), (tc[1], 8, 34)):
    for y, row in enumerate(FIST):
        for x, c in enumerate(row):
            if c != '.':
                px(f, ((x0 + x, y0 + y),), {'k': (20, 28, 44), 'l': (178, 178, 124), 'm': (140, 148, 112), 's': (86, 112, 106)}[c])
other('troll_reach', tc, box=False)  # 0 snatching, 1 holding him by the ankles
# his palm out: 0 for the twist, with the gold tooth over his lip still (from the snatch, the same head), 1 to shake on it, without
_tk = np.array(Image.open('sprites/troll_take.png').convert('RGBA'))
_w = json.load(open('sprites/troll_reach.json'))['frame_width']
_gold = np.array(Image.open('sprites/troll_reach.png').convert('RGBA'))[66:71, 106:110]
_tt = _tk.copy()
_tt[19:24, 104:108] = _gold
_m = json.load(open('sprites/troll_take.json'))
Image.fromarray(np.concatenate([_tt, _tk], 1)).save('sprites/troll_take.png')
json.dump({**_m, 'columns': 2}, open('sprites/troll_take.json', 'w'), indent=2)
KG = 380 / 84
wo = lambda *b, fix=None: M(grab('wolf', b, KG, fix=fix))
sit, talk, prick = wo(22, 40, 246, 338), wo(258, 40, 508, 338), wo(510, 34, 712, 338)
r1, r2 = grab('wolf', (728, 112, 1050, 334), KG), grab('wolf', (1050, 82, 1366, 334), KG)
trot, shame, sulk, nap1, nap2 = (
    wo(22, 484, 344, 738),
    wo(352, 418, 570, 752),
    wo(596, 478, 840, 756),
    wo(845, 358, 1070, 752),
    wo(1092, 366, 1338, 752),
)
wmid = lambda c: c.shape[1] * 0.42
wf = boxed([sit, breath(sit), prick, talk], [wmid(sit), wmid(sit), wmid(prick), wmid(talk)])
S.save_sheet(wf[:3], 'sprites/wolf.png', frame_rate=0, scale=SCALE)
S.save(np.vstack([np.hstack(wf[:3]), np.hstack([wf[3], wf[3], wf[2]]), np.hstack([wf[3], wf[3], wf[2]])]), 'sprites/wolf_talk.png')
other('wolf_run', [r1, r2], fps=7, at=[r1.shape[1] / 2, r2.shape[1] / 2])
other('wolf_trot', [trot, shift(trot, (0, 34), dy=-1)], fps=6, at=[trot.shape[1] / 2] * 2)
_t0 = trot.copy()
r_, g_, b_ = rgb_(_t0)
_ball = np.zeros(r_.shape, bool)
_ball[15:23, :10] = True
_ball &= (_t0[..., 3] > 0) & (r_ > g_ + 70)
_yb, _xb = np.nonzero(_ball)
_t0[_yb.min() :, : _xb.max() + 1] = 0
for y, x0, x1, c in (
    (0, 1, 6, (44, 30, 48)),
    (1, 2, 6, (44, 30, 48)),
    (2, 2, 6, (186, 158, 130)),
    (3, 3, 6, (28, 24, 40)),
):  # his jaw, under where it was
    for x in range(x0, x1):
        _t0[_yb.min() + y, _xb.min() + x] = (*c, 255)
other('wolf_trot_empty', [_t0, shift(_t0, (0, 34), dy=-1)], fps=6, at=[trot.shape[1] / 2] * 2)
_mid = feet_mid(shame)
r_, g_, b_ = rgb_(shame)
_lab, _n = ndimage.label(shame[..., 3] > 0, np.ones((3, 3)))
_low = [i for i in range(1, _n + 1) if (_lab == i).sum() < 60 and r_[_lab == i].mean() > g_[_lab == i].mean() + 60]
assert len(_low) == 1, _low
_xb = np.nonzero(_lab == _low[0])[1].mean()
shame = shame.copy()
shame[_lab == _low[0]] = 0
other('wolf_shame', [shame], at=[_mid])
print(f'the ball he drops: {_xb - _mid:+.1f} from his feet')
other('wolf_sulk', [sulk, breath(sulk)], fps=0.9)
other('wolf_napkin', [nap1])
_ww = [M(grab('wolf_walk', (x0_, 180, x1_, 580), 4.5926)) for x0_, x1_ in ((40, 300), (385, 632), (705, 960), (1045, 1290))]
STROLL = boxed(_ww, [c.shape[1] - float(np.nonzero(M(c)[2:12, :, 3].any(0))[0].mean()) for c in _ww])
other('wolf_stroll', STROLL, box=False, fps=3.4)
for n_, k in (('wolf_stroll_dim', 0.6), ('wolf_stroll_dark', 0.3)):  # into the tunnel after him, in the same steps
    d = [c.copy() for c in STROLL]
    for c in d:
        c[..., :3] = (c[..., :3] * k + np.array((12, 14, 24)) * (1 - k)).astype(np.uint8)
    other(n_, d, box=False, fps=3.4)

# ── the frozen fair ──────────────────────────────────────────────────────────────────────────────────────────────────
KF = 330 / 86
fo = lambda b, k=KF: grab('folk_a', b, k)
fc = lambda b, k=640 / 86: grab('folk_c', b, k, loose=False)
fd = lambda b, k=7.36: grab('folk_d', b, k, loose=False)  # folk_d: alive again after seven
other(
    'juggler',
    [
        fo((20, 28, 272, 374)),
        fc((50, 40, 372, 712)),
        fc((350, 104, 712, 702)),
        fd((60, 0, 370, 722)),
        shift(fd((60, 0, 370, 722)), (0, 26), dx=-1),
    ],
)
_my = fo((1080, 30, 1364, 372))
_nod = shift(_my, (0, 26), dy=1)
_nod[0] = 0
other('mayor', [fo((852, 30, 1050, 372)), _my, _nod])  # stopped; and in full flow, with a nod in it
g1, g2 = fo((34, 438, 274, 744), 5.1), fo((303, 438, 476, 744), 5.1)
g3 = M(fd((1130, 440, 1330, 744), 4.9))
for g in (g1, g2, g3):  # the key's blue, left on her crown and round the clock in her hand
    for y, x in zip(*np.nonzero((g[..., 3] > 0) & (g[..., 2].astype(int) > g[..., 0].astype(int) + 20))):
        v = g[y, x, :3].astype(int)
        g[y, x, :3] = (74, 44, 34) if v.max() < 80 else (int(v.mean()),) * 2 + (int(v.mean() * 0.94),)
other('dandelion_girl', [g1, g2, g3, shift(g3, (0, 16), dy=1)], at=[feet_mid(g) for g in (g1, g2, g3, g3)])
other('farmer', [fo((527, 410, 712, 744)), fo((958, 400, 1180, 744))])
other('farmwife', [fo((728, 428, 910, 744)), fo((1178, 422, 1354, 744))])
KS = 335 / 50


def stall(b, sheet='folk_b', k_=None):
    """Cut at the counter: the thin line Gemini drew under them goes."""
    c = grab(sheet, b, k_ or KS)
    a = c[..., 3] > 0
    wide = a.sum(1)
    k = c.shape[0]
    while k > 5 and wide[k - 1] > wide[k - 4] + 4:
        k -= 1
    return S.crop_to_content(c[:k])


def pat(c):
    """The open hand lifted a finger's width off the board and down again."""
    out = c.copy()
    w = 16
    arm = c[:, :w].copy()
    out[:, :w] = 0
    out[:-2, :w] = arm[2:]
    return out


KC2 = 342 / 58
cw = [grab('folk_c', (710, 36, 1056, 378), KC2), grab('folk_c', (1060, 82, 1356, 378), KC2)]
cw[0][37:42, 44:51] = 0
cw[0][37, 46] = cw[0][38, 46] = (250, 206, 110, 255)  # her pour hangs a hand short of the mug: stopped
cw = [S.crop_to_content(M(c)) for c in cw]
for _y in range(32, cw[0].shape[0]):  # and the pour ends in a drip, a clear hand's breadth of air over the mug
    for _x in range(1, 8):
        _q = cw[0][_y, _x].astype(int)
        if _y < 45 and _q[3] and _q[0] > 180 and _q[0] > _q[2] + 60:
            cw[0][_y, _x] = 0
cw[0][32:35, 3:6] = (250, 206, 110, 255)
cw[0][35, 4] = (226, 150, 52, 255)
cw[0][-3:, 19:34] = 0  # the end of her apron, that lay over the counter like a dropped cloth
sip_, mug_, wipe = [stall(b, 'folk_d', KC2 * 1.02)[:-5] for b in ((440, 40, 760, 386), (762, 40, 1016, 386), (1040, 40, 1332, 386))]
cw += [sip_, shift(sip_, (0, 30), dy=1), mug_, wipe, shift(wipe, (0, 26), dx=1)]
other('ciderwife', cw, at=[c.shape[1] * f for c, f in zip(cw, (0.34, 0.30, 0.42, 0.42, 0.44, 0.56, 0.56))])
other(
    'chandler',
    [
        stall((590, 62, 815, 380)),
        stall((580, 442, 822, 758)),
        *(lambda c: [c, shift(c, (0, 20), dy=1)])(stall((400, 425, 690, 750), 'folk_d')),
    ],
)
other(
    'jamseller',
    [stall((915, 46, 1332, 380)), stall((964, 424, 1332, 758)), *(lambda c: [c, pat(c)])(stall((705, 415, 1070, 750), 'folk_d'))],
)


def red_ball(f, cx, cy, d=7):
    """One of the juggler's balls, as the ring has them, so an armful can be counted."""
    for y in range(d):
        for x in range(d):
            q = np.hypot(x - (d - 1) / 2, y - (d - 1) / 2)
            t = x + y - (d - 1)
            if q <= d / 2:
                f[cy - d // 2 + y, cx - d // 2 + x] = (
                    *((58, 20, 34) if q > d / 2 - 0.9 else (246, 150, 130) if t < -1.6 else (128, 24, 44) if t > 2 else (204, 44, 50)),
                    255,
                )


_m = json.load(open('sprites/juggler.json'))
_j = np.array(Image.open('sprites/juggler.png').convert('RGBA'))
_w = _m['frame_width']
_d = _m['frame_height'] - 89
for cx, cy in ((87, 31), (94, 30), (101, 30), (114, 23), (120, 20)):
    red_ball(_j, cx - 64 + _w, cy + _d)  # five
for cx, cy in ((143, 36), (149, 36), (146, 30), (179, 36), (185, 36), (182, 30)):
    red_ball(_j, cx - 128 + 2 * _w, cy + _d)  # six
for k_ in (3, 4):  # five again, piled on his arm, and he looks under the other one
    for cx, cy in ((27, 28), (34, 28), (23, 34), (30, 34), (37, 34)):
        red_ball(_j, cx + k_ * _w, cy + _m['frame_height'] - 97)
S.save(_j, 'sprites/juggler.png')

# ── animals and wonders ──────────────────────────────────────────────────────────────────────────────────────────────
an = lambda b, h, tall: grab('animals', b, tall / h)
goose, honk = an((20, 24, 284, 376), 42, 342), an((304, 22, 570, 376), 42, 342)


goose_m = M(goose)


def no_rosette(c):
    """Free of the ribbon: the red goes and her own white breast comes back under it."""
    c = c.copy()
    r, g, b = (c[..., i].astype(int) for i in range(3))
    m = (c[..., 3] > 0) & (r > g + 50) & (b > g - 30)
    m[:12] = False
    m = ndimage.binary_closing(ndimage.binary_dilation(m, np.ones((3, 3))), iterations=1) & ndimage.binary_erosion(
        c[..., 3] > 0, iterations=1
    )
    m[:12] = m[int(c.shape[0] * 0.78) :] = False  # nor her feet
    white = (c[..., 3] > 0) & ~m & (r + g + b > 520) & (abs(r - g) < 26)
    near = ndimage.distance_transform_edt(~white, sampling=(1, 0.5), return_distances=False, return_indices=True)
    c[m, :3] = c[near[0][m], near[1][m], :3]  # her own white and its shade, from the nearest feathers in the row
    r, g, b = (c[..., i].astype(int) for i in range(3))
    left = (c[..., 3] > 0) & (r > g + 34) & (b > g - 20)
    left[:12] = False
    left[int(c.shape[0] * 0.78) :] = False
    c[left, :3] = (62, 54, 84)  # the ribbon's last cells, on her outline
    return c


def talking(name, columns, opens, fps=0, at=None, **kw):
    """A sheet and its talking twin (sprite.talk: rows closed, open, open), so a person's own drawn open mouth moves
    with their voice."""
    n = len(columns)
    fr = boxed(columns + opens, None if at is None else at + at)
    base, op = fr[:n], fr[n:]
    S.save_sheet(base, f'sprites/{name}.png', frame_rate=fps, scale=SCALE, **kw)
    S.save(np.vstack([np.hstack(base), np.hstack(op), np.hstack(op)]), f'sprites/{name}_talk.png')


SPOKEN = ('.....h', '...hho', '.hhooo', 'hooood', '.ddkkk', '..kkkk', '..okkk', '..oooo', '...ddo')


def speaks(c):
    """The same goose with her bill open: two tapering halves on one hinge, the rest of her as she stands."""
    c = c.copy()
    r, g, b = rgb_(c)
    head = np.zeros(r.shape, bool)
    head[1:10, :6] = True
    c[head & (r + g + b < 560)] = 0
    for y, row in enumerate(SPOKEN):
        for x, q in enumerate(row):
            if q != '.':
                c[y + 1, x] = (*{'h': (255, 190, 110), 'o': (236, 128, 52), 'd': (176, 78, 40), 'k': (74, 26, 34)}[q], 255)
    return c


mg = lambda c: c.shape[1] * 0.5
talking('goose', [goose_m, shift(goose_m, (0, 14), dx=-1)], [speaks(goose_m), shift(speaks(goose_m), (0, 14), dx=-1)], at=[mg(goose_m)] * 2)
free = no_rosette(goose_m)
# her waddle: one foot up and forward, then the other, her body a cell higher over each
_ft = np.zeros(free.shape[:2], bool)
_top = free.shape[0] - 7
_ft[_top:, :16] = True
_ft[free.shape[0] - 3 :, 14:16] = False
_bodyw, _fa, _fb = free.copy(), np.zeros_like(free), np.zeros_like(free)
_bodyw[_top:] = 0
_fa[_ft], _fb[_top:] = free[_ft], np.where(_ft[_top:, :, None], 0, free[_top:])
_walk = []
for (ax, ay), (bx_, by_), up in (((0, 0), (0, 0), 0), ((-2, -2), (1, 0), 1), ((-3, 0), (3, 0), 0), ((0, 0), (0, -2), 1)):
    f = np.zeros((free.shape[0] + 1, free.shape[1] + 8, 4), np.uint8)
    for part, dx, dy in ((_fb, bx_, by_), (_fa, ax, ay), (_bodyw, 0, -up)):
        ys_, xs_ = np.nonzero(part[..., 3])
        f[ys_ + 1 + dy, xs_ + 4 + dx] = part[ys_, xs_]
        if part is _bodyw and up:  # no gap over the legs
            ys_, xs_ = np.nonzero(part[_top - 1 : _top, :, 3])
            f[_top, xs_ + 4] = part[_top - 1, xs_]
    _walk.append(f)
other('goose_walk', _walk, fps=8, at=[mg(goose_m) + 4] * 4)
talking('goose_free', [free, shift(free, (0, 14), dx=-1)], [speaks(free), shift(speaks(free), (0, 14), dx=-1)], at=[mg(goose_m)] * 2)
plain = honk.copy()
don1, don2 = an((590, 22, 890, 378), 62, 345), an((905, 130, 1190, 378), 62, 345)
other('donkey', [M(don1), M(don2), shift(M(don2), (0, 26), dy=1)], at=[c.shape[1] * 0.5 for c in (don1, don2, don2)])


def donkeys():
    """Two more of her evening, drawn on her own head-up frame: a yard of bunting in her mouth, and the bent ear up."""
    d = np.array(Image.open('sprites/donkey.png').convert('RGBA'))[:, :54]
    ink = (44, 26, 44, 255)
    out = []
    for chew in (0, 1):
        f = np.pad(d, ((0, 0), (6, 6), (0, 0)))
        pts = [(9, 27 + chew), (8, 31), (9, 36), (7, 41), (8, 46), (11, 50), (16, 52)]
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            for t in np.linspace(0, 1, 8):
                f[int(round(y0 + (y1 - y0) * t)), int(round(x0 + (x1 - x0) * t))] = ink
        for (x, y), c in zip(((8, 31), (8, 38), (8, 46)), ((206, 58, 56), (240, 224, 196), (206, 58, 56))):
            for i in range(6):  # a pennant, on its side with the hang of the string
                h = max(1, 6 - i)
                for j in range(-(h // 2), h - h // 2):
                    f[y + j + 1, x - 1 - i] = (*(int(v * (0.8 if j > 0 else 1)) for v in c), 255)
                f[y + h - h // 2 + 1, x - 1 - i] = ink
                f[y - h // 2, x - 1 - i] = ink
            f[y + 1, x - 7] = ink
        out.append(f)
    other('donkey_bunting', out, at=[33, 33])
    e = d.copy()
    ear = d[0:10, 4:10].copy()
    e[0:9, 12:] = 0
    e = np.pad(e, ((2, 0), (0, 0), (0, 0)))
    for y, x in zip(*np.nonzero(ear[..., 3])):
        e[y + 2, 12 + (5 - x)] = ear[y, x]
    flick = e.copy()  # one of them turns to the jar
    top = e[0:7, 12:19].copy()
    flick[0:7, 12:19] = 0
    for y, x in zip(*np.nonzero(top[..., 3])):
        flick[y, 12 + x - (1 if y < 4 else 0)] = top[y, x]
    other('donkey_ears', [e, flick], at=[27, 27])


donkeys()
mag = [an(b, 26, 165) for b in ((6, 445, 199, 620), (198, 414, 384, 608), (346, 450, 546, 626))]
mag = [biggest(c) for c in mag]
talking(
    'magpie',
    [M(mag[0]), shift(M(mag[0]), (0, 10), dx=-1), M(mag[2])],
    [M(mag[1]), M(mag[1]), M(mag[2])],
    at=[mag[0].shape[1] * 0.42, mag[0].shape[1] * 0.42, mag[2].shape[1] * 0.46],
)
# on the wing: three places of one beat, held by the tip of her beak, the key hanging from it or the tooth in it
_key = S.mirror(biggest(grab('animals', (503, 476, 548, 572), 165 / 26)))
_tooth = np.zeros((5, 5, 4), np.uint8)
for y, row in enumerate(('oooo.', 'ohllo', 'olbbo', '.obo.', '..o..')):
    for x, c in enumerate(row):
        if c != '.':
            _tooth[y, x] = (*{'o': (84, 44, 24), 'h': (255, 252, 214), 'l': (255, 220, 108), 'b': (228, 164, 46)}[c], 255)
WING = [M(grab('birds_b', b, 11.0)) for b in ((10, 10, 404, 384), (404, 80, 784, 384), (780, 130, 1180, 410))]
UP_, DOWN_ = 26, 24  # rows of the frame over and under her beak
for n_, g in (('fly_key', _key), ('fly_tooth', _tooth)):
    fr = []
    for w in WING:
        y0 = int(np.nonzero(w[:, 0, 3])[0].mean())
        f = np.zeros((UP_ + DOWN_, 2 * 34, 4), np.uint8)
        over(f, w, 34 - 13, UP_ - y0)
        over(f, g, 34 - 13 - g.shape[1] // 2, UP_ - 1)
        fr.append(f)
    S.save_sheet([fr[i] for i in (0, 1, 2, 1)], f'sprites/magpie_{n_}.png', frame_rate=9, scale=SCALE)
gb = lambda b: M(grab('birds_b', b, 342 / 42))
nib, proud, nap = gb((466, 436, 720, 876)), gb((790, 468, 1144, 880)), gb((50, 656, 366, 876))
other('goose_nap', [nap, breath(nap)], fps=0.7, at=[nap.shape[1] / 2] * 2)
other('goose_nibble', [nib, shift(nib, (0, 14), dy=1)], fps=1.4, at=[feet_mid(nib)] * 2)


def beak_open(c):
    """The same head with its lower beak dropped a row, dark between."""
    c = c.copy()
    r, g, b = rgb_(c)
    m = (c[..., 3] > 0) & (r > g + 40) & (g > b + 20)
    m[:, 14:] = m[16:] = False
    ys, xs = np.nonzero(m)
    y = int(round(ys.mean())) + 1
    low = c[y : ys.max() + 2, : xs.max() + 1].copy()
    c[y + 1 : ys.max() + 3, : xs.max() + 1][low[..., 3] > 0] = low[low[..., 3] > 0]
    for x in range(xs.min() + 1, xs.max() + 1):
        c[y, x] = (74, 26, 34, 255)
    return c


talking(
    'goose_proud',
    [proud, shift(proud, (0, 14), dx=-1)],
    [beak_open(proud), shift(beak_open(proud), (0, 14), dx=-1)],
    at=[feet_mid(proud)] * 2,
)
r_, g_, b_ = rgb_(goose_m)
_m = (goose_m[..., 3] > 0) & (r_ > g_ + 50) & (b_ > g_ - 30)
_m[:12] = _m[33:] = False
# her ribbon, cut, where it came down: a loose S of it flat on the grass, one end snipped square
_RIBBON = (
    '...oooooo.............',
    '.oorllllroo.....ooo...',
    'orrdddddrrroo.oorlroo.',
    'odo.....odrrrorrrdorro',
    '.s.......oddrrrddo.odo',
    '..........ssooosss..s.',
)
_f = np.zeros((6, 22, 4), np.uint8)
for y, row in enumerate(_RIBBON):
    for x, c in enumerate(row):
        if c != '.':
            _f[y, x] = (*{'o': (92, 18, 38), 'r': (184, 34, 48), 'l': (226, 72, 70), 'd': (138, 24, 44), 's': (58, 78, 46)}[c], 255)
# and the rosette itself on the end of it, lying on its side as it fell, its tails to the left
_ROSETTE = (  # as on her chest: a red button, pleats round it, two tails
    '......ooooo........',
    '....oolrdrloo......',
    '...olrdrrrdrlo.....',
    '..ordrrdddrrdro....',
    '..olrrdhhrdrrlo....',
    '..ordrdhrrdrdro....',
    '..olrrdrrddrrlo....',
    '...ordrdddrdro.....',
    '..oroolrdrloo......',
    '.orlo.ooooo........',
    'orro.orlo..........',
    '.oo...orro.........',
)
_ro = np.zeros((12, 19, 4), np.uint8)
for y, row in enumerate(_ROSETTE):
    for x, c in enumerate(row):
        if c != '.':
            _ro[y, x] = (*{'o': (74, 16, 36), 'r': (196, 38, 52), 'l': (238, 92, 84), 'd': (128, 22, 42), 'h': (255, 170, 150)}[c], 255)
_g = np.zeros((12, 34, 4), np.uint8)
_g[-6:, -22:][_f[..., 3] > 0] = _f[_f[..., 3] > 0]
_g[:, :19][_ro[..., 3] > 0] = _ro[_ro[..., 3] > 0]
_f = _g
other('rosette', [_f])
other('pigeon', [an((556, 472, 704, 620), 17, 138)])
crow_ = M(an((702, 472, 858, 620), 18, 138))
_a = crow_[..., 3] > 0
_a = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(_a, 2), iterations=2))[2:-2, 2:-2]
_l = crow_[..., :3].astype(int).sum(2)
_hole = _a & (crow_[..., 3] == 0)
crow_[_hole] = (34, 36, 58, 255)
_l[_hole] = 100
_b = _a & ~ndimage.binary_erosion(_a)
crow_[_a & ~_b & (_l > 150), :3] = (86, 98, 138)
crow_[_a & ~_b & (_l <= 150), :3] = (40, 42, 66)
crow_[_b, :3] = (16, 14, 26)
other('crow', [crow_])
_fly = []  # going: laid flat along the air, wings up and wings down
for up in (True, False):
    f = np.zeros((26, 34, 4), np.uint8)
    for x in range(5, 30):  # beak, head, back and tail
        t = 1 if x < 8 else 5 if x < 13 else 6 if x < 20 else 4 if x < 25 else 3
        for y in range(13 - t // 2, 13 - t // 2 + t):
            f[y, x] = (*((16, 14, 26) if y in (13 - t // 2, 12 - t // 2 + t) or x < 8 else (40, 42, 66)), 255)
    f[12, 10] = (150, 160, 190, 255)
    for k in range(11):
        a, z = 13 + k, 23 + k // 2  # swept back
        for x in range(a, z):
            y = 11 - k if up else 13 + k
            edge = x in (a, z - 1) or k == 10 or (k > 6 and x % 3 == 0)
            f[y, x] = (*((16, 14, 26) if edge else (86, 98, 138) if (x + k) % 5 == 0 else (40, 42, 66)), 255)
    _fly.append(f[:, ::-1])
other('crow_fly', _fly, fps=6, box=False)
cu = [
    grab('cuckoo_flight', b, 9.0, loose=False)
    for b in ((30, 34, 376, 372), (386, 156, 730, 492), (706, 410, 992, 738), (1026, 410, 1326, 738))
]


def needled(c, bx, by):
    """Her bun's two needles, too thin to be read off the raw: crossed through it, a knob on the end of each."""
    p = 5
    c = np.pad(c, ((p, 0), (0, 4), (0, 0)))
    bx, by = int(round(bx)), int(round(by)) + p
    r, g, b = rgb_(c)
    for y in range(0, by + 3):  # what was left of them
        for x in range(c.shape[1]):
            if (
                c[y, x, 3]
                and (abs(x - bx) > 3 or y < by - 3)
                and b[y, x] >= r[y, x]
                and r[y, x] + g[y, x] + b[y, x] > 330
                and abs(x - bx) < 12
            ):
                c[y, x, 3] = 0
    for s in (-1, 1):
        line = [(bx + s * q, by - q // 2) for q in range(-3, 6)]
        px(c, [(x, y + 1) for x, y in line[5:]], (86, 84, 104))
        px(c, line, (222, 216, 206))
        X, Y = line[-1]
        px(c, ((X, Y), (X + s, Y)), (255, 250, 236))
        px(c, ((X + 2 * s, Y), (X + s, Y - 1), (X + s, Y + 1)), (58, 54, 74))
    return c


cu = [needled(c, x, y) for c, (x, y) in zip(cu, ((27.5, 16.5), (27.0, 2.5), (20.5, 2.5), (21.0, 2.5)))]
_low = cu[0].shape[0]  # with her wings up she ended on the frame's edge: round her off, feet tucked
for y, trim_ in ((_low - 1, 5), (_low - 2, 2)):
    _on = np.nonzero(cu[0][y, :, 3])[0]
    cu[0][y, _on.min() : _on.min() + trim_, 3] = cu[0][y, _on.max() - trim_ + 1 : _on.max() + 1, 3] = 0
    _on = np.nonzero(cu[0][y, :, 3])[0]
    cu[0][y, _on[[0, -1]], :3] = OUT
cu[0][_low - 1, cu[0][_low - 1, :, 3] > 0, :3] = OUT
other('cuckoo', cu[:2], fps=7, at=[c.shape[1] * 0.55 for c in cu[:2]])  # drawn flying to the right, as move_object wants
talking('cuckoo_perched', [M(cu[2]), shift(M(cu[2]), (0, 22), dy=1)], [M(cu[3])] * 2, at=[c.shape[1] * 0.52 for c in (cu[2], cu[2])])
other('sparrow', [an((10, 766, 160, 868), 10, 93)])
other('rabbit', [M(an((165, 668, 288, 868), 20, 192))])
other('rabbit_run', [M(an((296, 712, 478, 868), 20, 192))])
other('squirrel', [an((484, 712, 628, 868), 17, 147)])
other('hedgehog', [an((632, 760, 775, 868), 12, 99)])
mouse_ = an((778, 770, 906, 868), 12, 90)
_q = mouse_[..., :3].astype(int).sum(2)
_i = (mouse_[..., 3] > 0) & (_q > 200)
_y = np.arange(mouse_.shape[0])[:, None] / mouse_.shape[0]
mouse_[_i, :3] = np.where((_y > 0.62)[..., None] & np.ones(mouse_.shape[:2], bool)[..., None], (250, 232, 204), (206, 176, 146))[_i]
other('mouse', [mouse_])
fr1, fr2 = an((918, 778, 1022, 868), 11, 81), an((1028, 752, 1184, 872), 11, 81)
other('frog', [fr1])
other('frog_leap', [fr2])
wd = lambda b, h, tall, **k: grab('wonders', b, tall / h, **k)
tk = [wd(b, 34, 226) for b in ((26, 20, 200, 256), (255, 20, 484, 256), (502, 18, 702, 256), (728, 16, 984, 246))]


def seat(c):
    r = c[int(c.shape[0] * 0.25) : int(c.shape[0] * 0.6), :, 3] > 0
    return None


def bright(c):
    """Tock read against the wheels: her brass a step lighter, the dial near white, her outline whole and dark."""
    c = c.copy()
    q = c[..., :3].astype(int)
    a = c[..., 3] > 0
    iv = a & (q.min(2) > 150)
    e = a & ndimage.binary_dilation(~a)
    c[a, :3] = np.clip(q[a] * 1.22 + 10, 0, 255)
    c[iv, :3] = np.clip(q[iv] + 12, 0, 255)
    c[e & (q.sum(2) < 330), :3] = (34, 20, 28)
    return c


tk = [bright(c) for c in tk]
body = [87, 87, 87, 142]
tk_at = [(b - 4) * 34 / 226 for b in (94, 93, 95, 128)]
tfr = boxed(tk, tk_at)


def kick(f, leg):
    """Her heels against the case: one leg swung out a cell and up, the other as it hangs."""
    g = f.copy()
    box = (slice(24, 35), slice(13, 21)) if leg == 0 else (slice(24, 35), slice(21, 30))
    part = f[box].copy()
    g[box] = 0
    for y in range(part.shape[0]):
        dx = (-1 if leg == 0 else 1) * min(2, y // 3)
        for x in np.nonzero(part[y, :, 3])[0]:
            yy, xx = 24 + y - (1 if y > 4 else 0), box[1].start + x + dx
            g[yy, xx] = part[y, x]
    return g


legs = lambda f: [f, tfr[3], kick(f, 0), kick(f, 1)]
S.save_sheet(legs(tfr[0]), 'sprites/tock.png', frame_rate=0, scale=SCALE)
S.save(np.vstack([np.hstack(legs(f)) for f in (tfr[0], tfr[1], tfr[2])]), 'sprites/tock_talk.png')
other('tick', [tick_draw('run1', 1), tick_draw('run2')], fps=8, box=False)
other('source/tick_poses', [tick_draw('press'), tick_draw('leap', -1), tick_draw('squash'), tick_draw('leap', 0)], box=False)
other(
    'source/tick_hook', [tick_draw('hook'), tick_draw('hook2'), tick_draw('hook', 0), tick_draw('hook2', 1)], fps=7, box=False
)  # build_props.py puts these under glass


def ghost(c):
    """The old sexton thins away below the knee: his cloth sinks step by step into the evening's own violet and ends in
    ragged tails, no feet. Whole, opaque pixels: a fade told in colour, not in holes."""
    c = np.array(c, copy=True)
    H, W = c.shape[:2]
    dusk = np.array((92, 98, 124))
    for x in range(W):
        w = 3.4 * np.sin(x * 0.5 + 0.6) + 2.2 * np.sin(x * 1.25 + 1)
        for y in range(H):
            k = (H - y) / H + w * 0.35 / H
            if not c[y, x, 3] or k > 0.40:
                continue
            s = (0.40 - k) / 0.075
            n = int(s) + ((x + y) % 2 == 0 and s % 1 > 0.6)
            f = (0, 0.2, 0.4, 0.6, 0.76, 0.86)[min(5, n)]
            c[y, x, :3] = c[y, x, :3] * (1 - f) + dusk * f
            if H - y < 9 + w * 1.7:
                c[y, x, 3] = 0
    return c


gh = [ghost(wd(b, 80, 261)) for b in ((72, 270, 206, 540), (338, 270, 508, 540), (700, 266, 898, 540), (964, 264, 1342, 540))]


def tufted(c, sides):
    """The hair he has in his portrait: wild over the ears, and nowhere else."""
    c = np.pad(c, ((0, 0), (5, 5), (0, 0)))
    H = c.shape[0]
    for s in sides:
        for y, up in ((9, (0, -1, -1)), (11, (0, 0, -1, -2)), (13, (0, 0, 1)), (15, (0, 1, 1, 0))):  # single hairs, each its own way
            row = np.nonzero(c[y, :, 3])[0]
            row = row[abs(row - np.nonzero(c[3, :, 3])[0].mean()) < 15]  # his head, not his hands
            e = int(row.min()) if s < 0 else int(row.max())
            px(c, ((e, y),), (214, 206, 250))
            for q, d in enumerate(up):
                px(c, ((e + s * (q + 1), y + d),), (240, 238, 255) if q < len(up) - 1 else (186, 176, 236))
    return c


gh = [tufted(c, s) for c, s in zip(gh, ((-1,), (-1, 1), (-1, 1), (-1, 1)))]
gf = boxed(gh, [c.shape[1] * f for c, f in zip(gh, (0.5, 0.5, 0.42, 0.5))])
S.save_sheet([gf[0], gf[1], gf[3]], 'sprites/ghost.png', frame_rate=0, scale=SCALE)
S.save(
    np.vstack([np.hstack([gf[0], gf[1], gf[3]]), np.hstack([gf[0], gf[2], gf[3]]), np.hstack([gf[0], gf[2], gf[3]])]),
    'sprites/ghost_talk.png',
)
cats = [M(wd(b, 27, 148)) for b in ((36, 600, 272, 758), (300, 576, 594, 760), (618, 600, 918, 750))]
other(
    'sootkin',
    [cats[0], shift(cats[0], (0, 9), dx=-1), cats[1], cats[2], shift(cats[2], (0, 10), dy=1)],
    at=[c.shape[1] / 2 for c in (cats[0], cats[0], cats[1], cats[2], cats[2])],
)
other(
    'gnomes',
    [
        np.hstack(
            [
                np.pad(c, ((27 - c.shape[0], 0), (1, 2), (0, 0)))
                for c in (wd((976, 548, 1086, 760), 26, 203), wd((1104, 548, 1212, 760), 26, 203), wd((1232, 548, 1342, 760), 26, 203))
            ]
        )
    ],
)

# ── the creatures never stopped: a head dips or turns a pixel now and then (played as a slow sprite.sequence) ────────
for n_, head, dx, dy in (
    ('crow', 8, 1, 0),
    ('pigeon', 7, 0, 1),
    ('sparrow', 5, 0, 1),
    ('rabbit', 9, 1, 0),
    ('squirrel', 8, 0, 1),
    ('frog', 6, 0, 1),
    ('hedgehog', 13, 1, 0),
    ('mouse', 6, 1, 0),
):
    m = json.load(open(f'sprites/{n_}.json'))
    c = np.array(Image.open(f'sprites/{n_}.png').convert('RGBA'))[:, : m['frame_width']]
    S.save_sheet([c, shift(c, (0, head), dx=dx, dy=dy)], f'sprites/{n_}.png', frame_rate=3, scale=SCALE)


def ball_of():
    """The hedgehog rolled up: a ball of quills, lit from the low left, no face at all."""
    f = np.zeros((13, 18, 4), np.uint8)
    r = np.random.default_rng(3)
    for y in range(13):
        for x in range(18):
            q = np.hypot(x - 8.5, (y - 7) * 1.12)
            a = np.arctan2(y - 7, x - 8.5)
            R_ = 5.9 + 0.9 * (int((a + 9) * 5) % 2)
            if q <= R_ and y < 13:
                t = (x - 8.5) - (y - 7)
                f[y, x] = (
                    *(
                        (38, 24, 34)
                        if q > R_ - 1
                        else (
                            [(196, 158, 116), (112, 76, 62)][(x + 2 * y) % 3 == 0]
                            if t < -3
                            else (
                                [(138, 98, 76), (76, 50, 52)][(x + 2 * y) % 3 == 0]
                                if t < 3
                                else [(92, 62, 60), (54, 36, 44)][(x + 2 * y) % 3 == 0]
                            )
                        )
                    ),
                    255,
                )
    return f


_m = json.load(open('sprites/hedgehog.json'))
_i = np.array(Image.open('sprites/hedgehog.png').convert('RGBA'))
_fw, _fh = _m['frame_width'], _m['frame_height']
_b = np.zeros((_fh, _fw, 4), np.uint8)
_q = ball_of()
over(_b, _q, (_fw - 18) // 2, _fh - 13)
S.save_sheet([_i[:, :_fw], _i[:, _fw : 2 * _fw], _b], 'sprites/hedgehog.png', frame_rate=3, scale=SCALE)


# ── one frame alone, for whoever is stopped or caught in one pose: its box is the figure, not the widest frame ───────
def alone(name, sheet_, frame, talk=False):
    m = json.load(open(f'sprites/{sheet_}.json'))
    w, h = m['frame_width'], m['frame_height']
    im = np.array(Image.open(f'sprites/{sheet_}.png').convert('RGBA'))
    f = im[:h, frame * w : (frame + 1) * w]
    a = f[..., 3] > 0
    ys, xs = np.nonzero(a)
    half = max(w // 2 - xs.min(), xs.max() + 1 - w // 2)
    box = (slice(ys.min(), h), slice(w // 2 - half, w // 2 + half))
    S.save_sheet([f[box]], f'sprites/{name}.png', frame_rate=0, scale=SCALE)
    if talk:  # only his head talks: `talk` rows of the open-mouthed drawing over the still body, whose arms would jump on every word
        t = np.array(Image.open(f'sprites/{sheet_}_talk.png').convert('RGBA'))
        rows = [f[box].copy() for _ in range(3)]
        for r in (1, 2):
            rows[r][:talk] = t[r * h : (r + 1) * h, frame * w : (frame + 1) * w][box][:talk]
            rows[r][:talk, :8] = rows[r][:talk, -8:] = 0
        S.save(np.vstack(rows), f'sprites/{name}_talk.png')


def retouch(name, cells):
    im = np.array(Image.open(f'sprites/{name}.png').convert('RGBA'))
    for (x, y), c in cells.items():
        im[y, x] = (*c, 255)
    Image.fromarray(im).save(f'sprites/{name}.png')


_dk, _tooth, _lip = (62, 22, 30), (255, 246, 232), (150, 62, 58)
retouch(  # stopped with the grin he had on him in the film
    'juggler',
    {
        **{(x, 24): _dk for x in (30, 35)},
        **{(x, 25): _tooth for x in range(31, 35)},
        **{(30, 25): _dk, (35, 25): _dk, (31, 26): _dk, (32, 26): _lip, (33, 26): _lip, (34, 26): _dk, (32, 27): _dk, (33, 27): _dk},
    },
)
_cw = np.array(Image.open('sprites/ciderwife.png').convert('RGBA'))
_cw[31:43, 17:24][_cw[31:43, 17:24, 0] > 180] = 0  # the drip it ended in, up against the barrel
for y in range(30, 39):  # the cider stops just short of the mug
    _cw[y, 20], _cw[y, 21] = _cw[28, 20], _cw[28, 21]
for y, row in enumerate(('.ll.', 'lllm', 'lhlm', '.mm.')):
    for x, c in enumerate(row):
        if c != '.':
            _cw[38 + y, 19 + x] = (*{'l': (255, 200, 98), 'h': (255, 238, 180), 'm': (226, 148, 50)}[c], 255)
for y in range(46, 55):  # her sleeve rolled to the elbow, over the end of her forearm and on into the rest of it
    for x in range(46, 60):
        v = _cw[y, x].astype(int)
        gold = v[3] and v[0] > 120 and v[0] > v[2] + 70
        if x < 53 or (y < 52 and not gold):
            _cw[y, x] = (*(OUT if x == 46 else (232, 176, 54) if y < 48 or x == 47 else (150, 96, 34) if y > 52 else (206, 150, 42)), 255)
for x in range(47, 53):
    _cw[55, x] = (*OUT, 255)
Image.fromarray(_cw).save('sprites/ciderwife.png')
# the jam-seller stands lower behind his counter, his head under the awning and the hand he holds out just over the wood
_js = np.array(Image.open('sprites/jamseller.png').convert('RGBA'))[:-10]
Image.fromarray(_js).save('sprites/jamseller.png')
_m = json.load(open('sprites/jamseller.json'))
_m['frame_height'] -= 10
json.dump(_m, open('sprites/jamseller.json', 'w'), indent=2)
# a sparrow going: wings up, wings down
_sp = np.array(Image.open('sprites/sparrow.png').convert('RGBA'))[:, : json.load(open('sprites/sparrow.json'))['frame_width']]
_ys, _xs = np.nonzero(_sp[..., 3])
_body = _sp[_ys.min() : _ys.max() - 1, _xs.min() : _xs.max() + 1]  # its feet tucked up
_fl = []
for up in (True, False):
    f = np.zeros((_body.shape[0] + 14, 24, 4), np.uint8)
    f[7 : 7 + _body.shape[0], 2 : 2 + _body.shape[1]] = _body
    for k in range(7):
        for x in range(8 - k // 2 - (2 if up else 1), 13 - k):
            y = 10 - k if up else 10 + k
            f[y, x] = (*((46, 30, 30) if k == 6 or x == 12 - k else (150, 104, 70) if (x + k) % 3 == 0 else (104, 70, 52)), 255)
    _fl.append(f)
S.save_sheet(_fl, 'sprites/sparrow_fly.png', frame_rate=12, scale=SCALE)
for n_ in ('juggler', 'mayor', 'dandelion_girl', 'farmer', 'farmwife', 'ciderwife', 'chandler', 'jamseller'):
    alone(f'{n_}_still', n_, 0)
alone('ghost_sulk', 'ghost', 0)
alone('ghost_kind', 'ghost', 1, 27)
alone('ghost_joy', 'ghost', 2)


def hung(name, talk=False):
    """He hangs in the air rather than stands: up a cell and up another, his rags a breath behind him."""

    def three(c):
        h, w = c.shape[:2]
        out = []
        for d in range(3):
            f = np.zeros((h + 2, w, 4), np.uint8)
            f[2 - d : 2 - d + h] = c
            if d:  # from the belt down the rags swing, the ends most
                g = f.copy()
                for y in range(2 - d + 58, h + 2):
                    dx = (1 if d == 1 else -1) * (1 if y < h - 10 else 2 if d == 2 else 1)
                    g[y] = np.roll(f[y], dx, 0)
                    g[y, :2] = g[y, -2:] = 0
                f = g
            out.append(f)
        return out

    c = np.array(Image.open(f'sprites/{name}.png').convert('RGBA'))
    S.save_sheet(three(c), f'sprites/{name}.png', frame_rate=0, scale=SCALE)
    if talk:
        t = np.array(Image.open(f'sprites/{name}_talk.png').convert('RGBA'))
        h = c.shape[0]
        S.save(np.vstack([np.hstack(three(t[r * h : (r + 1) * h])) for r in range(t.shape[0] // h)]), f'sprites/{name}_talk.png')


_jy = np.array(Image.open('sprites/ghost_joy.png').convert('RGBA'))
_jw, _jh = _jy.shape[1], _jy.shape[0]
_jy[70:, :38] = 0  # a scrap of nothing by his rags
_jy[19, 53:60] = (246, 244, 255, 255)  # his teeth: the key had taken them for background
_gap = _jy[18:23, 50:63]
_gap[_gap[..., 3] == 0] = (142, 132, 200, 255)  # and the dark under them
_jo = [_jy.copy(), _jy.copy()]
for k, f in enumerate(_jo):
    for y in range(19, 21 + k):
        f[y, 53 + (y > 19) : 60 - (y > 19)] = (246, 244, 255, 255) if y == 19 and k else (74, 66, 128, 255)
S.save(_jy, 'sprites/ghost_joy.png')
S.save(np.vstack([_jy, *_jo]), 'sprites/ghost_joy_talk.png')
hung('ghost_sulk')
hung('ghost_kind', True)
hung('ghost_joy', True)
alone('wolf_prick', 'wolf', 2)
alone('magpie_tooth', 'magpie', 0)
_m = json.load(open('sprites/magpie_tooth.json'))
_t = np.array(Image.open('sprites/magpie_tooth.png').convert('RGBA'))
_y, _x = [int(v[0]) for v in np.nonzero(_t[..., 3] * (np.arange(_t.shape[1])[None] == np.nonzero(_t[..., 3])[1].min()))]  # her beak's tip
_g = np.pad(_t, ((0, 0), (3, 3), (0, 0)))
for y, row in enumerate(('oooo.', 'ohllo', 'olbbo', '.obo.', '..o..')):
    for x, c in enumerate(row):
        if c != '.' and 0 <= _x + x < _g.shape[1]:
            _g[_y + y, _x + x] = (*{'o': (84, 44, 24), 'h': (255, 252, 214), 'l': (255, 220, 108), 'b': (228, 164, 46)}[c], 255)
_g2 = shift(_g, (0, 10), dx=-1)
S.save_sheet([_g, _g2], 'sprites/magpie_tooth.png', frame_rate=0, scale=SCALE)

# ── mouths drawn by code on the poses whose sheet had none: a frame's lips, in cells from its top left ───────────────
MOUTHS = {
    'witch_walk_l': [(22, 20), (23, 17), (23, 20), (23, 20)],
    'witch_peer_l': [(16, 21)],
    'witch_count_l': [(22, 25), (23, 25), (21, 22), (22, 22)],
    'witch_glare': [(34, 23)],
    'witch_hold': [(38, 17)] * 2,
    'witch_wind': [(47, 28), (46, 28)],
    'witch_cast': [(59, 17)] * 2,
    'witch_cast_l': [(34, 17)] * 2,
    'witch_wind_l': [(30, 28), (31, 28)],
    'witch_horror': [(25, 21)] * 2,
    'ghost_sulk': [(26, 22), (26, 21), (26, 20)],
    'wolf_sulk': [(8, 16)] * 2,
    'wolf_napkin': [(25, 18)],
}
SPECS = {}
for n_, pts in MOUTHS.items():
    m = json.load(open(f'sprites/{n_}.json'))
    sh = np.asarray(Image.open(f'sprites/{n_}.png').convert('RGBA'))
    cols_ = ((74, 66, 128), (130, 122, 190)) if n_ == 'ghost_sulk' else ((34, 18, 26), (92, 44, 48))
    SPECS[n_] = S.drawn_mouth_overlay(
        sh, m['frame_width'], m['frame_height'], m['columns'], pts, width=3, lip_from=3, colours=cols_, out=f'sprites/{n_}_mouth.png'
    )[1]


def jaw(name, x, y, w):
    """A muzzle opens downward: the dark between, and the lower jaw let down under it."""
    m = json.load(open(f'sprites/{name}.json'))
    sh, fw = np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA')), m['frame_width']
    rows = []
    for k in range(3):
        cols = []
        for c in range(m['columns']):
            p = sh[y : y + 5, c * fw + x : c * fw + x + w].copy()
            q = p.copy()
            for d in range(k):
                q[d] = np.where(p[0:1, :, 3:] > 0, (58, 22, 30, 255), 0)
            for d in range(k, 5):
                src = p[d - k]
                q[d] = np.where(src[:, 3:] > 0, src, q[d] if d >= 2 else 0)
            cols.append(q)
        rows.append(np.hstack(cols))
    S.save(np.vstack(rows), f'sprites/{name}_mouth.png')
    SPECS[name] = {
        'file': f'sprites/{name}_mouth.png',
        'frame_width': w,
        'frame_height': 5,
        'shapes': 3,
        'columns': m['columns'],
        'anchor': [[x, y]] * m['columns'],
    }


jaw('wolf_sulk', 3, 15, 7)
jaw('wolf_prick', 11, 19, 5)
jaw('troll_reach', 96, 70, 9)


# ── one body to a line: the drawn talking sheets changed the whole figure between a shut mouth and an open one, so a paw or
#    an arm went up and down on every syllable. The pose is the speaking one for the whole line now, and only the mouth moves
def talk_rows(name, fix):
    m = json.load(open(f'sprites/{name}.json'))
    w, h, n = m['frame_width'], m['frame_height'], m['columns']
    t = np.array(Image.open(f'sprites/{name}_talk.png').convert('RGBA'))
    get = lambda c, r: t[r * h : (r + 1) * h, c * w : (c + 1) * w].copy()
    cols = [fix(c, get) for c in range(n)]
    S.save(np.vstack([np.hstack([col[r] for col in cols]) for r in range(3)]), f'sprites/{name}_talk.png')


def shut(f, x0, x1, top, bottom, keep, chin):
    """An open mouth (rows top..bottom) drawn nearer shut: `keep` rows of it left, the lower jaw brought up, the chin stretched."""
    g, n = f.copy(), bottom + 1 - top - keep
    for y in range(top + keep, chin):
        k = y - (top + keep)
        g[y, x0:x1] = f[min(chin, bottom + 1 + round(k * (chin - bottom - 1) / max(1, chin - top - keep))), x0:x1]
    return g


def _troll(c, get):
    if c in (0, 1):  # his tongue out is for between lines
        f = get(0, 1)
        return [shut(f, 27, 45, 22, 27, 2, 33), shut(f, 27, 45, 22, 27, 4, 33), f]
    if c == 4:
        f = get(4, 0)
        return [shut(f, 31, 49, 20, 28, 3, 34), shut(f, 31, 49, 20, 28, 6, 34), f]
    if c in (5, 6):
        f = get(5, 1)
        return [shut(f, 32, 50, 21, 27, 3, 33), shut(f, 32, 50, 21, 27, 5, 33), f]
    return [get(c, r) for r in range(3)]


def _wolf(c, get):
    if c == 2:
        return [get(2, r) for r in range(3)]
    f, was = get(c, 1), get(c, 0)
    head = np.zeros_like(was)
    head[:, 4:] = was[:, :-4]  # the shut muzzle, where the talking head's is
    g = f.copy()  # his head as he talks, whole, and only the jaw brought up to it
    g[18:23, 19:28] = head[18:23, 20:29]
    h = g.copy()
    h[18, 19:22] = 0
    h[18, 22:27] = f[18, 22:27]
    h[19:21, 19:25] = f[21:23, 19:25]
    return [g, h, f]


def _magpie(c, get):
    f = get(c, 0)
    if c == 2:  # the key is in it
        return [f, f, f]
    g, x = f.copy(), 10 - c
    g[8, x - 3 : x - 1], g[7, :x] = (20, 20, 34, 255), 0
    g[7, x - 1] = (20, 20, 34, 255)
    return [f, g, g]


def _tock(c, get):
    f = get(c, 0)
    x, y = (19, 16) if c == 1 else (18, 14)
    half, wide = f.copy(), f.copy()
    half[y, x : x + 4] = (104, 48, 70, 255)
    wide[y - 1, x + 1 : x + 3] = wide[y, x : x + 4] = wide[y + 1, x + 1 : x + 3] = (84, 36, 54, 255)
    return [f, half, wide]


def _ghost(c, get):
    f = get(c, 1)
    y, shut_, half = 22 - c, f.copy(), f.copy()
    skin = f[y + 2, 24:30].copy()
    shut_[y - 1 : y + 2, 24:30] = skin
    shut_[y, 24:30] = (132, 122, 190, 255)
    half[y + 1, 24:30] = skin
    return [shut_, half, f]


def _cuckoo(c, get):
    f = get(c, 1)
    g, bill = f.copy(), f[19, 9].copy()
    g[15:21, 7:10] = 0
    g[15, 8:10] = bill
    g[16:20, 10:12] = f[16:20, 12:14]
    return [g, f, f]


for n_, fix_ in (
    ('ghost_kind', _ghost),
    ('cuckoo_perched', _cuckoo),
    ('troll', _troll),
    ('wolf', _wolf),
    ('magpie', _magpie),
    ('tock', _tock),
):
    talk_rows(n_, fix_)
json.dump(SPECS, open('sprites/mouths.json', 'w'), indent=1)

for f_ in ('ghost.png', 'ghost.json', 'ghost_talk.png'):
    os.remove(f'sprites/{f_}')  # only their single frames are used

# ── portraits ────────────────────────────────────────────────────────────────────────────────────────────────────────
BACK = {
    'nettlebone': (58, 34, 66),
    'mossback': (30, 52, 52),
    'grisle': (44, 52, 44),
    'absalom': (52, 48, 86),
    'glint': (120, 92, 62),
    'honoria': (86, 116, 76),
    'tock': (52, 44, 62),
}


def shoulders(c, W, sides=(0, 1), who_=''):
    """A bust Gemini cut straight down the side carries on to the frame's edge: its own last columns turned back over, each
    a little lower than the last, as a shoulder falls."""
    for side_ in sides:
        if side_:
            c = c[:, ::-1]
        c = c[:, 2:]
        a = c[..., 3] > 0
        H = c.shape[0]
        run = 0  # its last column carries the key's fringe
        while run < H and a[H - 1 - run, 0]:
            run += 1
        pad = (W - c.shape[1]) // 2 + 8
        if run > 8 and pad > 0:
            e = np.zeros((H, pad, 4), np.uint8)
            for k in range(1, pad + 1):
                src = c[:, min(k + 1, c.shape[1] - 1)]
                d = int(k * k / 22 + k * 0.35)
                top = H - run + d
                if top >= H:
                    break
                src = src.copy()
                q = src[:, :3].astype(int)
                src[(q[:, 0] > q[:, 1] + 34) & (q[:, 0] > q[:, 2] + 26) & (q[:, 2] > q[:, 1] - 24) & (who_ == 'honoria'), :3] = (
                    250,
                    246,
                    236,
                )  # not a second rosette
                e[top:, pad - k] = src[H - run : H - run + (H - top)]
                e[top:, pad - k, 3] = 255
                e[top, pad - k, :3] = OUT
                z = e[top:, pad - k]
                z[src[H - run : H - run + (H - top), 3] == 0] = (*OUT, 255)
            c = np.concatenate([e, c], 1)
        if side_:
            c = c[:, ::-1]
    return c


def portrait(who, cell, sides=(0, 1)):
    """A head and shoulders on its own two-tone, dithered backdrop, 96x90 game pixels."""
    W, H = 96, 90
    top = np.array(BACK[who.split('_')[0]])
    f = np.zeros((H, W, 4), np.uint8)
    f[..., 3] = 255
    for y in range(H):
        for x in range(W):
            t = y / H * 3
            k = int(t) + ((x + y) % 2 == 0 and t % 1 > 0.5)
            f[y, x, :3] = np.clip(top * (1.18 - 0.16 * k), 0, 255)
    c = shoulders(cell, W, sides, who)[: H - 3]
    c = c[:, max(0, (c.shape[1] - W) // 2) :][:, :W]
    y0, x0 = H - c.shape[0], (W - c.shape[1]) // 2
    m = c[..., 3] > 0
    f[y0:, x0 : x0 + c.shape[1]][m] = c[m]
    P.save(f, f'portraits/{who}.png')


po = lambda b, tall, h=84: grab('portraits', b, tall / h)
portrait('nettlebone', po((360, 8, 656, 364), 350))
portrait('mossback', po((692, 38, 1026, 364), 320))
portrait('grisle', po((1044, 18, 1346, 364), 339))
portrait('absalom', po((104, 410, 370, 714), 298))
portrait('glint', po((534, 455, 832, 714), 253, 78))
portrait('honoria', po((1028, 421, 1238, 714), 287))
pb2 = lambda b, tall, h=84: grab('portraits_b', b, tall / h)
trim = lambda c: c[:-2]  # the sheet's own bottom edge carries the key's blue
portrait('mossback_numb', trim(pb2((8, 36, 340, 360), 320)))
portrait('mossback_gap', trim(pb2((348, 36, 684, 360), 320)))
portrait('honoria_free', M(pb2((746, 38, 972, 360), 315)))
portrait('nettlebone_fury', pb2((100, 398, 405, 716), 350))
portrait('nettlebone_appalled', pb2((536, 398, 822, 716), 350))
portrait('absalom_sulk', pb2((998, 410, 1268, 716), 298))
BACK['cuckoo'] = (58, 34, 66)
pb3 = lambda b, tall, h=84: grab('portraits_c', b, tall / h, loose=False)
portrait('cuckoo', pb3((30, 64, 488, 662), 592), (0,))
portrait('grisle_shamed', pb3((450, 112, 975, 662), 545, 78))
portrait('honoria', M(pb3((1010, 104, 1345, 662), 555)))
t = grab('wonders', (26, 20, 200, 186), 160 / 80)
portrait('tock', t[: int(t.shape[0])])
# Tock with her brother home: the same dial, her eyes a cell wider with a light in them, a small mouth turned up, warm cheeks
f = np.array(Image.open('portraits/tock.png').convert('RGBA'))
DIAL, SHADE, INK = (246, 228, 200), (206, 178, 164), (32, 18, 34)
f[50:56, 48:65, :3] = DIAL
f[38:46, 44:52, :3] = f[37:45, 61:69, :3] = DIAL
for x0, y0 in ((45, 39), (62, 38)):
    for y in range(6):
        for x in range(6):
            if (x in (0, 5)) + (y in (0, 5)) < 2:
                px(f, ((x0 + x, y0 + y),), INK)
    px(f, ((x0 + 1, y0 + 1), (x0 + 2, y0 + 1), (x0 + 1, y0 + 2)), (255, 252, 244))
    px(f, ((x0 + 4, y0 + 4),), (112, 78, 96))
SMILE = [(51, 51), (52, 52), (53, 53), *((x, 54) for x in range(54, 60)), (60, 53), (61, 52), (62, 51)]
px(f, SMILE, INK)
px(f, [(x, y + 1) for x, y in SMILE[2:-2]] + [(50, 50), (63, 50)], SHADE)
for x0 in (39, 66):
    for y in range(4):
        for x in range(7):
            if (x + y) % 2 == 0 and not (y in (0, 3) and x in (0, 6)):
                px(f, ((x0 + x, 47 + y),), (244, 176, 150))
P.save(f, 'portraits/tock_glad.png')
f = np.array(Image.open('portraits/honoria.png').convert('RGBA'))  # stray dark cells on her white wing
f[82:89, 22:28][(f[82:89, 22:28, :3].astype(int).sum(2) < 640) & (np.arange(22, 28)[None] + np.arange(82, 89)[:, None] > 107)] = (
    252,
    248,
    240,
    255,
)
P.save(f, 'portraits/honoria.png')

# ── icons ────────────────────────────────────────────────────────────────────────────────────────────────────────────
ICON = {
    'ball': (40, 70, 200, 226),
    'jar': (260, 40, 470, 276),
    'jar_seeds': (516, 25, 684, 276),
    'jar_tick': (755, 25, 924, 276),
    'wax': (977, 64, 1180, 240),
    'cloves': (16, 328, 224, 570),
    'sand': (249, 333, 470, 562),
    'skillet': (485, 322, 726, 582),
    'skillet_bright': (725, 322, 966, 582),
    'catmint': (980, 307, 1180, 582),
    'gold_tooth': (43, 623, 204, 862),
    'winding_key': (275, 607, 444, 884),
    'pliers': (515, 611, 685, 884),
    'snips': (762, 607, 917, 884),
    'mandrake': (999, 600, 1158, 890),
}
for k, b in ICON.items():
    n = max(b[2] - b[0], b[3] - b[1])
    c = grab('items', b, n / 40)
    if k.startswith('jar'):  # glass: what the key took out of the jar is pale glass again
        a = c[..., 3] > 0
        hole = ndimage.binary_fill_holes(a) & ~a
        c[hole] = (150, 178, 190, 255)
        s = hole & ndimage.binary_dilation(a, iterations=1)
        c[s] = (178, 204, 210, 255)
    if k == 'jar_tick':  # who is in it: the Tick himself, over the old glow
        yy, xx = np.nonzero(c[..., 3])
        cx, cy = int(round((xx.min() + xx.max()) / 2)), int(yy.min() + (yy.max() - yy.min()) * 0.60)
        T = tick_draw('press')
        zone = np.hypot(np.arange(c.shape[1])[None] - cx, np.arange(c.shape[0])[:, None] - cy)
        g_ = zone < 11
        c[g_ & (c[..., 3] > 0), :3] = np.where(
            ((np.arange(c.shape[1])[None] + np.arange(c.shape[0])[:, None]) % 2 == 0)[..., None], (190, 214, 206), (214, 222, 186)
        )[g_ & (c[..., 3] > 0)]
        for y_, x_ in zip(*np.nonzero(T[..., 3])):
            Y, X = cy - 12 + y_, cx - 15 + x_
            if xx.min() + 2 < X < xx.max() - 2 and Y < yy.max() - 1:
                c[Y, X] = T[y_, x_]
    if k == 'skillet':  # soot on a dark tray: the worn rim catches a light along its top
        a = c[..., 3] > 0
        c[a & ~ndimage.binary_erosion(a) & ~np.roll(a, 1, 0), :3] = (158, 164, 180)
    q = int(200 // max(c.shape[:2]))
    big = np.repeat(np.repeat(c, q, 0), q, 1)
    f = np.zeros((224, 224, 4), np.uint8)
    y, x = (224 - big.shape[0]) // 2 // q * q, (224 - big.shape[1]) // 2 // q * q
    f[y : y + big.shape[0], x : x + big.shape[1]] = big
    P.save(f, f'items/{k}.png')
print(f'wrote {len(JORY)} sets of Jory (walk stride {JORY["walk"]["stride_px"]} px), the cast, 7 portraits, {len(ICON)} icons')

# ── no figure is ever torn: an empty row with the figure above and below it is a slip in a shift, not a drawing ───────
import glob

for f_ in sorted(glob.glob('sprites/*.json')):
    m = json.load(open(f_))
    if not isinstance(m, dict) or 'frame_width' not in m or 'ghost' in f_:
        continue  # the ghost fades out in rows
    im = np.array(Image.open(m['file']).convert('RGBA'))
    w_, h_ = m['frame_width'], m['frame_height']
    for r_ in range(im.shape[0] // h_):
        for c_ in range(im.shape[1] // w_):
            full = (im[r_ * h_ : (r_ + 1) * h_, c_ * w_ : (c_ + 1) * w_, 3] > 0).sum(1)
            ys = np.nonzero(full)[0]
            torn = [y for y in range(ys.min() + 1, ys.max()) if full[y] == 0 and full[y - 1] > 6 and full[y + 1] > 6] if len(ys) else []
            assert not torn, f'{f_} frame {c_}: rows {torn} are empty across the figure'


def goes_cuckoo():
    """The curse come home: green from the hem up, her whole height gone to feathers, the feathers blown out and thinning
    with a bird already beating in the middle of them; and what comes down afterwards, and stays."""
    W, H, cx = 116, 118, 58
    green = np.array([(18, 52, 44), (30, 96, 60), (58, 142, 66), (102, 186, 82), (176, 226, 122)])
    lab, n_ = ndimage.label(puff[..., 3] > 0, np.ones((3, 3)))
    z = ndimage.sum(puff[..., 3] > 0, lab, range(1, n_ + 1))
    big = int(np.argmax(z)) + 1
    core = puff.copy()
    core[lab != big, 3] = 0
    core = clean(S.crop_to_content(core))
    bits = []
    for k in range(1, n_ + 1):
        if k != big and z[k - 1] >= 9:
            b_ = puff.copy()
            b_[lab != k, 3] = 0
            bits.append(S.crop_to_content(b_))
    bird = [np.array(Image.open('sprites/cuckoo.png').convert('RGBA'))]
    m = json.load(open('sprites/cuckoo.json'))
    bird = [bird[0][:, q * m['frame_width'] : (q + 1) * m['frame_width']] for q in range(m['columns'])]
    r_ = np.random.default_rng(21)

    def stand(f, c, x, y):  # its middle on x, its foot on y
        over(f, c, int(round(x - c.shape[1] / 2)), int(round(y - c.shape[0])))

    def dyed(c, upto):
        d = c.copy()
        lum = d[..., :3].astype(int).sum(2) / 765
        ys = np.arange(d.shape[0])[:, None] + 2 * np.sin(np.arange(d.shape[1])[None] * 0.8)
        hit = (d[..., 3] > 0) & (ys > d.shape[0] * (1 - upto))
        d[hit, :3] = green[np.clip((lum * 6).astype(int), 0, 4)][hit]
        return d

    her = lambda f, c: over(f, c, cx - c.shape[1] // 2, H - c.shape[0])
    r1, g1, b1 = rgb_(core)
    plain = core.copy()  # the same clump with no nose in it
    nose = ndimage.binary_dilation((core[..., 3] > 0) & (r1 > g1 + 12), iterations=1) & (core[..., 3] > 0)
    plain[nose, :3] = (74, 166, 72)
    ring = [
        (a + r_.uniform(-0.2, 0.2), r_.uniform(0.75, 1.15), int(r_.integers(0, len(bits))), bool(r_.integers(0, 2)))
        for a in np.linspace(0, 2 * np.pi, 17)[:-1]
    ]

    def blown(f, rad, drop=0):
        for a, q, k, fl in ring:
            b_ = bits[k][:, ::-1] if fl else bits[k]
            over(f, b_, int(cx + np.cos(a) * rad * q - b_.shape[1] / 2), int(H - 48 + np.sin(a) * rad * 0.9 * q + drop - b_.shape[0] / 2))

    noise = ndimage.zoom(r_.random((H // 3 + 1, W // 3 + 1)), 3, order=0)[:H, :W]
    fr = []
    for k in range(9):
        f = np.zeros((H, W, 4), np.uint8)
        if k < 2:
            her(f, dyed(horror, (0.45, 1.0)[k]))
        elif k < 4:
            for y, x in ((H - 2, -2 if k == 2 else -5), (H - 30, 3), (H - 56, -1 if k == 2 else 4)):
                stand(f, (core if y == H - 56 else plain)[:, :: -1 if y == H - 30 else 1], cx + x, y)
            blown(f, 26 if k == 2 else 38)
        else:
            thin = (0.0, 0.42, 0.7, 0.88, 1.0)[k - 4]
            g = np.zeros_like(f)
            stand(g, core, cx, H - 24)
            g[noise < thin, 3] = 0
            stand(f, bird[k % len(bird)], cx + 6, H - 32)
            q = g[..., 3] > 0
            f[q] = g[q]
            blown(f, 40 + (k - 4) * 4, (k - 4) * 3)
        fr.append(f)
    other('witch_puff', fr, box=False, fps=10, loop=False)
    # the feathers down: each on its own slow swing, and a hairpin
    fall = []
    N = 22
    down = [(np.cos(a) * 54 * q, np.sin(a) * 48 * q + 12, k, fl, r_.uniform(0, 6), r_.uniform(0.75, 1.25)) for a, q, k, fl in ring]
    for t in range(N):
        f = np.zeros((H, W, 4), np.uint8)
        for n2, (x0, y0, k, fl, ph, sp) in enumerate(down):
            b_ = bits[k][:, ::-1] if fl else bits[k]
            land = H - 2 - (n2 * 5) % 12
            y = H - 48 + y0 + t * 5.2 * sp
            if y >= land and n2 % 3:
                continue  # blown off along the grass
            y = min(y, land)
            sway = 5 * np.sin(t * 0.55 + ph) if y < land else 5 * np.sin(ph + n2)
            over(f, b_, int(np.clip(cx + x0 + sway - b_.shape[1] / 2, 0, W - b_.shape[1])), int(max(0, y - b_.shape[0])))
        if t > 3:
            px(f, [(cx + 8 + q, H - 7 - q // 3) for q in range(9)], (196, 200, 214))
            px(f, [(cx + 16, H - 10), (cx + 17, H - 10)], (240, 244, 250))
        fall.append(f)
    other('feathers', fall, box=False, fps=9, loop=False)


goes_cuckoo()


def brass(name):
    """The winding key held up: the dark inside its bow and shaft goes to the clock fittings' own brass, its outline stays."""
    p = f'sprites/jory_{name}.png'
    f = np.array(Image.open(p).convert('RGBA'))
    r, g, b = (f[..., i].astype(int) for i in range(3))
    gold = (f[..., 3] > 0) & (r > 130) & (r > b + 50) & (g > 90)
    lab, n_ = ndimage.label(ndimage.binary_dilation(gold, iterations=2))
    hx, hy = json.load(open('sprites/jory.json'))[name]['hand'][0]
    W = f.shape[1]
    zone = np.zeros(gold.shape, bool)
    zone[:, int(W * 0.72) :] = True
    solid = ndimage.binary_erosion(f[..., 3] > 0)
    skin = (r > 180) & (g > 110) & (b > 80)
    dark = zone & solid & (r + g + b < 240) & ndimage.binary_dilation(gold & zone, iterations=2) & ~ndimage.binary_dilation(skin & zone)
    f[dark, :3] = (198, 142, 58)
    S.save(f, p)


brass('offer_key')
