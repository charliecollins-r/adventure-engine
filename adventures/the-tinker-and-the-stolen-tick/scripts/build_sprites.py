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
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S
from walk_legs import swap_legs, far_pass, mirror_legs, swing_hand, lift
os.chdir(SCN)
HERO_H, SCALE, OUT = 88, 2.0, (24, 20, 30)
os.makedirs('portraits', exist_ok=True)


# ── reading ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def key(path):
    """(rgb, mask): the figure is what is not the key's blue, nor the navy ground shadow Gemini sometimes lays on it."""
    rgb = S.load_rgb(path).astype(int); r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    blue = (b > 90) & (b - np.maximum(r, g) > 62) & (r < 90)
    navy = (b - np.maximum(r, g) > 26) & (r < 46) & (g < 60) & (b > 58)
    navy = ndimage.binary_opening(navy, iterations=3)                      # a shadow is a broad flat patch, an outline is not
    return rgb.astype(np.uint8), ~(blue | navy)


SHEETS = {}
def sheet_of(name):
    if name not in SHEETS:
        path = f'items/raw/{name}.png' if name == 'items' else f'sprites/raw/{name}.png'
        rgb, mask = key(path); SHEETS[name] = (rgb, ndimage.binary_opening(mask, iterations=1))
    return SHEETS[name]


def grab(name, box, step, fix=None, loose=True, fill=False):
    """The figure inside `box` (x0, y0, x1, y1 on the raw sheet) read at `step` raw pixels a cell. loose: everything in
    the box; else only its biggest piece. fix(rgb) mends the raw colours first."""
    rgb, mask = sheet_of(name); x0, y0, x1, y1 = box
    rgb = rgb.copy(); m = np.zeros(mask.shape, bool); m[y0:y1, x0:x1] = mask[y0:y1, x0:x1]
    lab, n = ndimage.label(m, np.ones((3, 3)))
    size = ndimage.sum(m, lab, range(1, n + 1))
    keep = [i + 1 for i in range(n) if size[i] >= (60 if loose else size.max())]
    m = np.isin(lab, keep)
    if fill:                                                               # True: every hole; a box: only the glass inside it
        h = ndimage.binary_fill_holes(m); fx = (0, 0, m.shape[1], m.shape[0]) if fill is True else fill; m[fx[1]:fx[3], fx[0]:fx[2]] = h[fx[1]:fx[3], fx[0]:fx[2]]
    if fix: rgb = fix(rgb)
    rgba = np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)])[y0:y1, x0:x1]
    g = P.grid_of(sheet_of(name)[0], step)
    return clean(S.crop_to_content(P.cells(rgba, g, off=(y0, x0))))


def clean(c):
    c = np.array(c, copy=True); rgb = c[..., :3].astype(int); a = c[..., 3] > 0
    edge = a & ndimage.binary_dilation(~a, np.ones((3, 3)))
    spill = a & (rgb[..., 2] - rgb[..., :2].max(2) > 72) & (rgb[..., 0] < 90)
    spill |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 20) & (rgb.sum(2) < 260)
    c[spill, :3] = OUT
    lab, n = ndimage.label(a, np.ones((3, 3)))                             # single stray cells
    if n > 1:
        s = ndimage.sum(a, lab, range(1, n + 1))
        c[np.isin(lab, [i + 1 for i in range(n) if s[i] < 3]), 3] = 0
    return c


def ramp(rgb, m, colours):
    """Recolour the pixels m by brightness rank into `colours` (dark to light)."""
    out = rgb.copy()
    if m.any():
        l = rgb[m].astype(int).sum(1); lo, hi = np.percentile(l, 4), np.percentile(l, 96)
        k = np.clip((l - lo) / max(1, hi - lo) * len(colours), 0, len(colours) - 1).astype(int)
        out[m] = np.array(colours, np.uint8)[k]
    return out


HAIR = [(58, 32, 30), (96, 50, 36), (128, 70, 44), (158, 92, 54)]
def brown_hair(*box):
    """Gemini kept the old man's grey hair on the frames after it: back to chestnut, inside the head's own box."""
    x0, y0, x1, y1 = box
    def f(rgb):
        r, g, b = (rgb[..., i].astype(int) for i in range(3)); m = np.zeros(r.shape, bool)
        m[y0:y1, x0:x1] = True
        return ramp(rgb, m & (abs(r - g) < 26) & (abs(g - b) < 30) & (r + g + b > 210), HAIR)
    return f


def silver_pan(rgb):
    """The skillet he raises is the scoured one: its dark inside becomes a mirror with a band of light across it."""
    out = rgb.copy(); r, g, b = (rgb[..., i].astype(int) for i in range(3))
    m = np.zeros(r.shape, bool); m[722:792, 896:950] = True
    m &= (abs(r - g) < 22) & (r + g + b > 70) & (r + g + b < 330) & (b - r < 40)
    yy, xx = np.mgrid[0:r.shape[0], 0:r.shape[1]]; band = (xx + yy) % 1000
    d = (xx - 896) + (yy - 722)
    pal = np.array([(120, 134, 160), (164, 180, 200), (206, 220, 232), (250, 252, 255), (190, 206, 222), (146, 160, 184)], np.uint8)
    out[m] = pal[np.clip(d[m] // 21, 0, 5)]
    return out


def seeds_not_jam(rgb):
    out = rgb.copy(); r, g, b = (rgb[..., i].astype(int) for i in range(3))
    m = np.zeros(r.shape, bool); m[826:876, 248:300] = True
    return ramp(out, m & (r > g + 35) & (r > b + 5), [(176, 150, 106), (222, 202, 150), (250, 240, 214)])


def feet_mid(c, rows=5):
    """The middle of what stands on the ground."""
    a = c[..., 3] > 0; b = np.nonzero(a.any(1))[0].max(); xs = np.nonzero(a[max(0, b - rows + 1):b + 1].any(0))[0]
    return (xs.min() + xs.max()) / 2


def boxed(cells, at=None, pad=1):
    """Equal frames, each figure's ground point (at[i], default its feet) on the frame's bottom centre."""
    at = [feet_mid(c) if at is None or at[i] is None else at[i] for i, c in enumerate(cells)]
    half = int(np.ceil(max(max(p, c.shape[1] - p) for p, c in zip(at, cells)))) + pad; H = max(c.shape[0] for c in cells) + pad
    out = []
    for p, c in zip(at, cells):
        f = np.zeros((H, half * 2, 4), np.uint8); x = int(round(half - p)); x = min(max(0, x), half * 2 - c.shape[1])
        f[H - c.shape[0]:, x:x + c.shape[1]] = c; out.append(f)
    return out


def hand(c):
    """The reaching hand, in game pixels from the feet: (ahead, up)."""
    a = c[..., 3] > 0; r, g, b = (c[..., i].astype(int) for i in range(3))
    skin = a & (r > 150) & (r > g + 35) & (g > b) ; H, W = a.shape
    xs = np.nonzero(skin.any(0))[0]
    if not len(xs): return None
    x = xs.max(); y = int(np.median(np.nonzero(skin[:, max(0, x - 2):x + 1].any(1))[0]))
    return [int(x - W // 2), int(H - y)]


JORY = {}
def hero(name, cells, fps=0, directions=('right',), loop=None, at=None, rows=1, **kw):
    """One of Jory's own sprite sets."""
    fr = boxed(cells, at); n = len(fr) // rows
    grid = [fr[i * n:(i + 1) * n] for i in range(rows)]
    extra = {} if loop is None else {'loop': loop}
    S.save_sheet(grid if rows > 1 else grid[0], f'sprites/jory_{name}.png', frame_rate=fps, scale=SCALE, **extra)
    JORY[name] = {'file': f'sprites/jory_{name}.png', 'columns': n, 'rows': rows, 'frame_rate': fps, 'frame_width': fr[0].shape[1],
                  'frame_height': fr[0].shape[0], 'directions': list(directions), **extra, **kw, 'hand': [hand(f) for f in fr]}
    return fr


def other(name, cells, fps=0, at=None, box=True, **kw):
    fr = boxed(cells, at) if box else cells
    S.save_sheet(fr, f'sprites/{name}.png', frame_rate=fps, scale=SCALE, **kw)
    return fr


def shift(c, rows, dx=0, dy=0):
    """The rows [a, b) of a cell moved in whole pixels (a tug, a rub, a nod)."""
    out = np.array(c, copy=True); a, b = rows; band = np.zeros_like(c); band[a:b] = c[a:b]
    moved = np.zeros_like(c); H, W = c.shape[:2]; ys, xs = np.nonzero(band[..., 3]); y2, x2 = ys + dy, xs + dx
    ok = (y2 >= 0) & (y2 < H) & (x2 >= 0) & (x2 < W); moved[y2[ok], x2[ok]] = band[ys[ok], xs[ok]]    # never wraps round
    out[a:b] = 0; m = moved[..., 3] > 0; out[m] = moved[m]
    if dy < 0: out[b + dy:b] = np.where(out[b + dy:b, :, 3:] > 0, out[b + dy:b], c[b + dy:b])         # no gap left at the seam
    return out


def reach_out(c, x_from, dx=0, dy=0):
    """The arm ahead of column x_from moved in whole pixels, the sleeve stretched by the column beside it."""
    out = np.array(c, copy=True); arm = out[:, x_from:].copy(); out[:, x_from:] = 0
    pad = np.pad(arm, ((max(0, dy), max(0, -dy)), (0, 0), (0, 0)))
    pad = pad[:c.shape[0]] if dy >= 0 else pad[-dy:]
    out[:, x_from:] = pad
    return out


def breath(c):
    """A breath: everything above the belt a pixel up, the belt row doubled."""
    c = np.concatenate([np.zeros((1,) + c.shape[1:], np.uint8), c]); a = c[..., 3] > 0; ys = np.nonzero(a.any(1))[0]
    cut = ys[0] + int((ys[-1] - ys[0]) * 0.5); out = c.copy(); out[ys[0] - 1:cut] = c[ys[0]:cut + 1]
    return out


# ── Jory ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
K = 680 / HERO_H
front = grab('jory_model', (60, 50, 350, 760), K); side = grab('jory_model', (520, 50, 800, 760), K); back = grab('jory_model', (1020, 50, 1320, 760), K)
def face(c):
    """The face players see most: at one cell in eight the sheet's pupil and mouth fell between the cells. Both eyes, the
    brows and the mouth set by hand, one pixel each, measured from the whites Gemini drew."""
    c = c.copy(); w = np.argwhere(c[8:18, :, :3].min(2) > 235); y = int(w[0][0]) + 8; x = int(w[:, 1].min())
    dark, lash, white, lip = (38, 24, 40), (92, 46, 36), (250, 246, 240), (168, 84, 74)
    for i, col in ((0, white), (1, dark), (5, white), (6, dark)): c[y, x + i, :3] = col
    for i in (0, 1, 5, 6): c[y - 1, x + i, :3] = lash
    skin = c[y + 2, x + 3, :3].copy()
    for i in range(1, 6): c[y + 5, x + i, :3] = skin
    for i in (2, 3, 4): c[y + 5, x + i, :3] = lip
    for i in (0, 6): c[y + 2, x + i, :3] = (222, 140, 104)                 # freckles
    face.at = (x + 3, y + 5)
    return c
front = face(front)
hero('idle', [front, breath(front), side, breath(side), back, breath(back)], fps=1.6, directions=('down', 'right', 'up'), rows=3)

KW = 588 / HERO_H
A, B, C, D = [grab('jory_walk', b, KW) for b in ((40, 40, 360, 665), (445, 40, 690, 665), (835, 40, 1150, 665), (1240, 40, 1480, 665))]
def cloth(rgb, a):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]                        # brown breeches, lit and in shade; not the boots' olive, not skin
    return (r > g + 12) & (r > b) & (r < 172) & (r + g + b > 90) & (r + g + b < 380)
LEGS = dict(cloth=cloth, near='auto', legs_from=0.64, boots_from=0.87)
def torso_over(legs, body, frac=0.555):
    """`legs`' lower part under `body`'s upper part, the two lined up on the head."""
    H = max(legs.shape[0], body.shape[0]); W = max(legs.shape[1], body.shape[1]) + 30
    def put(c, x): f = np.zeros((H, W, 4), np.uint8); f[H - c.shape[0]:, x:x + c.shape[1]] = c; return f
    def nose(c): a = c[:int(c.shape[0] * 0.2), :, 3] > 0; return np.nonzero(a.any(0))[0].max()
    xl = 15; f = put(legs, xl); g = put(body, xl + nose(legs) - nose(body)); cut = int(H * frac); out = f.copy(); out[:cut] = g[:cut]
    r, gg, b = (g[..., i].astype(int) for i in range(3)); low = np.zeros((H, W), bool); low[cut:int(H * 0.68)] = True
    sk = low & (g[..., 3] > 0) & (r > 140) & (r > gg + 35) & (gg > b)      # the hanging hand comes down over the hip
    sk = ndimage.binary_dilation(sk, np.ones((3, 3))) & low & (g[..., 3] > 0); out[sk] = g[sk]
    return S.crop_to_content(out)
def biggest(c):
    lab, n = ndimage.label(c[..., 3] > 0, np.ones((3, 3))); s = ndimage.sum(c[..., 3] > 0, lab, range(1, n + 1)); c = c.copy(); c[lab != int(np.argmax(s)) + 1, 3] = 0
    return S.crop_to_content(c)
C2 = biggest(torso_over(swap_legs(C, 'contact', **LEGS), B))
D2 = far_pass(B, A, cloth)
def legs_under(body, box, hem=455, flip=False):
    """The front and back walk: the model sheet's body, the walk sheet's legs from the hem down."""
    x0, x1 = box; leg = grab('jory_front_back', (x0, hem, x1, 645), 575 / HERO_H, loose=True)
    if flip: leg = S.mirror(leg)
    out = body.copy(); h0 = leg.shape[0]; H = body.shape[0]; out[H - h0:] = 0; mid = lambda c: np.nonzero((c[..., 3] > 0).any(0))[0]
    bx = mid(body[H - h0:H - h0 + 3]); lx = mid(leg[:3]); x = int(round((bx.min() + bx.max()) / 2 - (lx.min() + lx.max()) / 2)); x = max(0, min(x, body.shape[1] - leg.shape[1]))
    m = leg[..., 3] > 0; out[H - h0:, x:x + leg.shape[1]][m] = leg[m]
    return out
f1 = legs_under(front, (55, 200)); f3 = legs_under(front, (445, 590)); b1 = legs_under(back, (1010, 1140), hem=398); b3 = legs_under(back, (1010, 1140), hem=398, flip=True)
down = [swing_hand(f1, 'right', 1), front, swing_hand(f3, 'left', 1), front]
up = [swing_hand(b1, 'left', -1), back, swing_hand(b3, 'right', -1), back]
mid = lambda c: feet_mid(c, rows=3)
def hip(c): a = c[int(c.shape[0] * 0.5):int(c.shape[0] * 0.6), :, 3] > 0; xs = np.nonzero(a.any(0))[0]; return (xs.min() + xs.max()) / 2
def nose_at(c, ref=side): a = lambda q: np.nonzero((q[:int(q.shape[0] * 0.2), :, 3] > 0).any(0))[0].max(); return a(c) - (a(ref) - feet_mid(ref))
walk_at = [nose_at(c) for c in (A, B, C2, D2)] + [c.shape[1] / 2 for c in down] + [c.shape[1] / 2 for c in up]
w = hero('walk', [A, B, C2, D2, *down, *up], fps=5.6, directions=('right', 'down', 'up'), rows=3, at=walk_at)
foot = lambda c: np.nonzero((c[-4:, :, 3] > 0).any(0))[0]
JORY['walk']['stride_px'] = int(np.ptp(foot(A)))

KA, KB, KD, KE = 313 / HERO_H, 309 / HERO_H, 318 / HERO_H, 357 / HERO_H
pa = lambda box, **k: grab('jory_poses_a', box, KA, **k); pb = lambda box, **k: grab('jory_poses_b', box, KB, **k)
pluck = pa((80, 10, 280, 345)); kneel = pa((395, 90, 630, 345)); wind = pa((730, 25, 965, 345)); thrown = pa((45, 350, 300, 685)); pull = pa((410, 355, 645, 685))
scrub = pa((750, 365, 975, 690)); scatter = pa((65, 695, 305, 1024), fix=seeds_not_jam); hide = pa((420, 760, 590, 1024)); raise_ = pa((760, 698, 960, 1024), fix=silver_pan)
def no_ball(c):
    c = c.copy(); r, g, b = (c[..., i].astype(int) for i in range(3)); left = np.zeros(r.shape, bool); left[:int(c.shape[0] * 0.24), :int(c.shape[1] * 0.16)] = True
    red = left & (r > g + 60) & (r > 90) & (g < 95); red = ndimage.binary_dilation(red, np.ones((3, 3))) & left & (red | (r + g + b < 150)); c[red, 3] = 0
    return clean(c)
thrown = no_ball(thrown)
hero('pluck', [pluck]); hero('kneel', [kneel]); hero('throw', [wind, thrown], fps=2.2, loop=False)
hero('pull', [pull, shift(pull, (0, 52), dx=-1), shift(pull, (0, 52), dx=-2), shift(pull, (0, 52), dx=-1)], fps=5)
hero('scrub', [scrub, reach_out(scrub, 44, dy=-2), scrub, reach_out(scrub, 44, dy=2)], fps=6)
hero('scatter', [scatter]); hero('hide', [hide]); hero('raise', [raise_])
c1, c2 = pb((85, 30, 250, 345)), pb((430, 20, 590, 345)); turn = pb((755, 25, 955, 345)); lift_ = pb((65, 360, 255, 680)); rub = pb((355, 445, 655, 672)); sat = pb((720, 455, 972, 680))
ears = pb((70, 690, 266, 1022)); snip = pb((440, 690, 606, 1022)); scour = pb((752, 776, 950, 1014))
hero('climb', [c1, c2], fps=3, directions=('up',), at=[c1.shape[1] / 2, c2.shape[1] / 2]); hero('turn_key', [turn, reach_out(turn, 40, dy=1)], fps=3); hero('lift', [lift_])
hero('rub_eyes', [rub], at=[rub.shape[1] / 2]); hero('sit_up', [sat], at=[sat.shape[1] / 2]); hero('ears', [ears], directions=('down',)); hero('snip', [snip])
hero('scour', [scour, reach_out(scour, 30, dy=-1), scour, reach_out(scour, 30, dy=1)], fps=6, at=[scour.shape[1] / 2] * 4)
da = lambda box, **k: grab('jory_deaths_a', box, KD, **k); de = lambda box, k=KE, **kw: grab('jory_deaths_b', box, k, **kw)
grey = da((80, 15, 260, 345)); old = da((425, 45, 618, 345)); dust = da((735, 215, 990, 330))
tip = da((45, 375, 305, 690), fix=brown_hair(84, 400, 150, 462)); fall = da((330, 385, 665, 625), fix=brown_hair(392, 440, 456, 520)); flat = da((655, 515, 1020, 668), fix=brown_hair(876, 556, 946, 626))
stiff = da((20, 885, 392, 988)); stone = da((435, 668, 595, 1016)); thorn = da((728, 715, 995, 1016), fix=brown_hair(866, 748, 936, 786))
KC = 309 / HERO_H
pc = lambda box, **k: grab('jory_poses_c', box, KC, **k)
def glass(*box):
    """The jar's glass came out the key's own blue: pale green glass with a light edge, by brightness, inside the jar's box."""
    x0, y0, x1, y1 = box
    def f(rgb):
        r, g, b = (rgb[..., i].astype(int) for i in range(3)); m = np.zeros(r.shape, bool); m[y0:y1, x0:x1] = True
        return ramp(rgb, m & (b > r + 14) & (b >= g), [(112, 150, 150), (150, 188, 182), (188, 218, 206), (232, 246, 238)])
    return f
asleep = pc((15, 85, 465, 240), loose=False); jar_up = pc((540, 20, 725, 345), fix=glass(664, 20, 722, 96), fill=(664, 20, 722, 96)); jar_on = pc((795, 20, 966, 345), fix=glass(918, 100, 966, 178), fill=(918, 100, 966, 178))
heave = pc((80, 380, 285, 680)); sip = pc((435, 350, 585, 682)); offer = pc((70, 685, 275, 1020)); dangle = pc((440, 694, 585, 1005)); startle = pc((780, 685, 935, 1012))
hero('asleep', [asleep, breath(asleep)], fps=0.8, at=[asleep.shape[1] / 2] * 2); hero('jar_up', [jar_up]); hero('jar_on', [jar_on]); hero('heave', [heave, shift(heave, (0, 50), dx=-1), shift(heave, (0, 50), dx=-2), shift(heave, (0, 50), dx=-1)], fps=5)
hero('sip', [sip], directions=('down',)); hero('offer', [offer]); hero('dangle', [dangle, shift(dangle, (44, dangle.shape[0]), dx=1), dangle, shift(dangle, (44, dangle.shape[0]), dx=-1)], fps=3, at=[dangle.shape[1] / 2] * 4); hero('startle', [startle])
hero('grey', [grey]); hero('aging', [grey, old, dust], fps=0.8, loop=False); hero('tip', [tip]); hero('fall', [fall], at=[fall.shape[1] / 2]); hero('flat', [flat], at=[flat.shape[1] / 2])
hero('stiff', [stiff], at=[stiff.shape[1] / 2]); hero('stone', [stone], directions=('down',)); hero('thorns', [thorn], directions=('up',), at=[thorn.shape[1] / 2])
fright = de((75, 12, 306, 378)); glaze = de((468, 42, 608, 378), KE); gn = [de((800, 134, 926, 376), KE * f) for f in (1.25, 1.9)]; gside = de((1138, 148, 1244, 376), KE * 1.9)
hero('gnomed', [fright, glaze, gn[0], gn[1]], fps=2.2, directions=('down',), loop=False, at=[c.shape[1] / 2 for c in (fright, glaze, *gn)]); hero('fright', [fright], directions=('down',))
burst = de((44, 385, 336, 757)); clothes = de((398, 396, 676, 757)); boots = de((722, 512, 1020, 752)); boots2 = de((1046, 512, 1344, 752))
body_mid = lambda c, f: c.shape[1] * f
hero('cuckooed', [burst, clothes, boots, boots2, boots, boots2], fps=2, loop=False, at=[body_mid(burst, .55), None, body_mid(boots, .48), body_mid(boots2, .48), body_mid(boots, .48), body_mid(boots2, .48)])
# his mouth, drawn by code in the sheet's own colours (Ground Rule 27): the front of idle and walk, and each pose he may speak from
ox = (JORY['idle']['frame_width'] // 2) - int(round(feet_mid(front))); IDLE_M = (face.at[0] + ox, JORY['idle']['frame_height'] - front.shape[0] + face.at[1])
def mouth(name, pts, width=3, row='down'):
    j = JORY[name]; sh = np.asarray(Image.open(j['file']).convert('RGBA')); r = j['directions'].index(row); band = sh[r * j['frame_height']:(r + 1) * j['frame_height']]
    _, spec = S.drawn_mouth_overlay(band, j['frame_width'], j['frame_height'], j['columns'], pts, width=width, lip_from=3 if width > 2 else 2, colours=((70, 26, 34), (168, 84, 74)), out=f'sprites/jory_{name}_mouth.png')
    if j['rows'] > 1: spec['directions'] = [row]
    j['talk_overlay'] = spec
mouth('idle', [IDLE_M, (IDLE_M[0], IDLE_M[1] - 1)])
wo_ = JORY['walk']; mouth('walk', [(wo_['frame_width'] // 2 + IDLE_M[0] - JORY['idle']['frame_width'] // 2, wo_['frame_height'] - JORY['idle']['frame_height'] + IDLE_M[1])] * 4)
mouth('ears', [(28, 17)])
def side_mouth(c):
    """The lips of a face in profile: the darkest warm pixel near the front of the jaw."""
    r, g, b = (c[..., i].astype(int) for i in range(3)); a = c[..., 3] > 0; skin = a & (r > 200) & (r > g + 40) & (g > b)
    lab, n = ndimage.label(skin[:int(c.shape[0] * .5)]); s = ndimage.sum(skin[:int(c.shape[0] * .5)], lab, range(1, n + 1)); f = lab == int(np.argmax(s)) + 1
    ys, xs = np.nonzero(f); y1 = ys.max(); best = None
    for y in range(y1 - 6, y1 - 1):
        for x in range(xs.max() - 6, xs.max()):
            if a[y, x] and r[y, x] < 190 and r[y, x] > b[y, x] and (best is None or r[y, x] - 25 * y < best[0]): best = (r[y, x] - 25 * y, x, y)
    return (best[1], best[2]) if best else (int(xs.max()) - 2, int(y1) - 3)
for nm in ('lift', 'pull', 'scrub', 'hide', 'raise', 'turn_key', 'sit_up', 'scour', 'snip', 'kneel', 'grey', 'pluck', 'throw', 'scatter', 'jar_up', 'jar_on', 'offer', 'startle'):
    j = JORY[nm]; sh = np.asarray(Image.open(j['file']).convert('RGBA')); W = j['frame_width']; mouth(nm, [side_mouth(sh[:, i * W:(i + 1) * W]) for i in range(j['columns'])], width=2, row=j['directions'][0])
json.dump(JORY, open('sprites/jory.json', 'w'), indent=1)

# ── the witch, the troll, the wolf ───────────────────────────────────────────────────────────────────────────────────
KW2 = 352 / 94
wi = lambda *b: grab('witch', b, KW2)
w1, w2, peer = wi(40, 10, 230, 374), wi(284, 10, 470, 374), wi(540, 18, 726, 380); cnt1, cnt2 = wi(815, 116, 1035, 358), wi(1110, 104, 1302, 358)
glare, hold, cast, horror, puff = wi(66, 440, 262, 752), wi(338, 380, 518, 764), wi(536, 416, 916, 758), wi(930, 396, 1066, 764), wi(1112, 484, 1342, 720)
M = S.mirror
other('witch_walk_l', [M(w1), M(w2)], fps=3); other('witch_peer_l', [M(peer)])
a1 = [cnt1.shape[1] - feet_mid(cnt1, 12), cnt2.shape[1] - feet_mid(cnt2, 12)]
other('witch_count_l', [M(cnt1), shift(M(cnt1), (0, 40), dx=1), M(cnt2), shift(M(cnt2), (0, 40), dx=1)], fps=1.2, at=[a1[0], a1[0], a1[1], a1[1]])
other('witch_glare', [glare]); other('witch_hold', [hold, breath(hold)], fps=1.4); other('witch_cast', [cast]); other('witch_horror', [horror, shift(horror, (0, 30), dx=1)], fps=4); other('witch_puff', [puff], at=[puff.shape[1] / 2])
KT = 341 / 76
tr = [grab('troll', b, KT) for b in ((4, 28, 340, 382), (348, 28, 684, 382), (690, 28, 1026, 382), (1033, 28, 1370, 382), (6, 415, 340, 768), (350, 415, 682, 768), (693, 415, 1030, 768))]
mid_t = [c.shape[1] - 38 for c in tr]
TA = [c.shape[1] - 38 for c in tr]
def tr_(i, dy=None): return shift(tr[i], (14, 30), dy=dy) if dy else tr[i]
order, opened = [0, 1, 3, 3, 4, 6, 5], [2, 1, 3, 3, 4, 5, 5]      # ache, wince, chew, chew, numb, calm, bliss
tf = boxed([tr_(i, 1 if k == 3 else None) for k, i in enumerate(order)] + [tr_(i) for i in opened], [TA[i] for i in order + opened]); n = len(order)
S.save_sheet(tf[:n], 'sprites/troll.png', frame_rate=0, scale=SCALE); S.save(np.vstack([np.hstack(tf[:n]), np.hstack(tf[n:]), np.hstack(tf[n:])]), 'sprites/troll_talk.png')
arm = grab('troll_arm', (70, 30, 950, 896), 7.7)
for k_ in range(34):                                                        # its foot sinks into the arch's dark, in dithered steps
    y_ = arm.shape[0] - 1 - k_; t_ = 1 - k_ / 34
    for x_ in range(arm.shape[1]):
        if arm[y_, x_, 3] and [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]][y_ % 4][x_ % 4] / 16 < t_ * 1.25: arm[y_, x_, :3] = (16, 14, 42)
other('troll_hand', [arm], at=[arm.shape[1] / 2])   # cut above the drawn end: it comes out of the arch's dark
KG = 380 / 84
wo = lambda *b, fix=None: M(grab('wolf', b, KG, fix=fix))
sit, talk, prick = wo(22, 40, 246, 338), wo(258, 40, 508, 338), wo(510, 34, 712, 338); r1, r2 = grab('wolf', (728, 112, 1050, 334), KG), grab('wolf', (1050, 82, 1366, 334), KG)
trot, shame, sulk, nap1, nap2 = wo(22, 484, 344, 738), wo(352, 418, 530, 752), wo(596, 478, 840, 756), wo(845, 358, 1070, 752), wo(1092, 366, 1338, 752)
wmid = lambda c: c.shape[1] * 0.42
wf = boxed([sit, breath(sit), prick, talk], [wmid(sit), wmid(sit), wmid(prick), wmid(talk)]); S.save_sheet(wf[:3], 'sprites/wolf.png', frame_rate=0, scale=SCALE); S.save(np.vstack([np.hstack(wf[:3]), np.hstack([wf[3], wf[3], wf[2]]), np.hstack([wf[3], wf[3], wf[2]])]), 'sprites/wolf_talk.png'); other('wolf_run', [r1, r2], fps=7, at=[r1.shape[1] / 2, r2.shape[1] / 2]); other('wolf_trot', [trot, shift(trot, (0, 34), dy=-1)], fps=6, at=[trot.shape[1] / 2] * 2)
other('wolf_shame', [shame]); other('wolf_sulk', [sulk, breath(sulk)], fps=0.9); other('wolf_napkin', [nap1]); other('wolf_stroll', [nap2, shift(nap2, (0, 60), dy=-1)], fps=4)

# ── the frozen fair ──────────────────────────────────────────────────────────────────────────────────────────────────
KF = 330 / 86
fo = lambda b, k=KF: grab('folk_a', b, k)
other('juggler', [fo((20, 28, 272, 374)), fo((334, 42, 460, 374)), fo((520, 70, 782, 374))]); other('mayor', [fo((852, 30, 1050, 372)), fo((1080, 30, 1364, 372))])
g1, g2 = fo((34, 438, 274, 744), 5.1), fo((303, 438, 476, 744), 5.1); other('dandelion_girl', [g1, g2], at=[feet_mid(g1), feet_mid(g2)])
other('farmer', [M(fo((527, 410, 712, 744))), fo((958, 400, 1180, 744))]); other('farmwife', [M(fo((728, 428, 910, 744))), fo((1178, 422, 1354, 744))])
KS = 335 / 50
def stall(b):
    """Cut at the counter: the thin line Gemini drew under them goes."""
    c = grab('folk_b', b, KS); a = c[..., 3] > 0; wide = a.sum(1); k = c.shape[0]
    while k > 5 and wide[k - 1] > wide[k - 4] + 4: k -= 1
    return S.crop_to_content(c[:k])
other('ciderwife', [stall((85, 8, 470, 380)), stall((70, 424, 440, 758))]); other('chandler', [stall((590, 62, 815, 380)), stall((580, 442, 822, 758))]); other('jamseller', [stall((915, 46, 1332, 380)), stall((964, 424, 1332, 758))])

# ── animals and wonders ──────────────────────────────────────────────────────────────────────────────────────────────
an = lambda b, h, tall: grab('animals', b, tall / h)
goose, honk = an((20, 24, 284, 376), 42, 342), an((304, 22, 570, 376), 42, 342)
def rosette(c, src=goose):
    """The rosette from the first goose, pinned on the honking one."""
    r, g, b = (src[..., i].astype(int) for i in range(3)); m = (src[..., 3] > 0) & (r > g + 55) & (b > g - 25) & (r > 80); m[:12] = False
    ys, xs = np.nonzero(m); out = c.copy(); dx = -2
    for y, x in zip(ys, xs):
        if 0 <= x + dx < c.shape[1]: out[y, x + dx] = src[y, x]
    return out
goose_m, honk_m = M(goose), M(honk); honk_r = M(rosette(honk))
def no_rosette(c):
    """Free of the ribbon: the red goes and her own white breast comes back under it."""
    c = c.copy(); r, g, b = (c[..., i].astype(int) for i in range(3)); m = (c[..., 3] > 0) & (r > g + 50) & (b > g - 30); m[:12] = False
    m = ndimage.binary_closing(ndimage.binary_dilation(m, np.ones((3, 3))), iterations=1) & ndimage.binary_erosion(c[..., 3] > 0, iterations=1); m[:12] = False
    yy, xx = np.nonzero(m)
    for y, x in zip(yy, xx): c[y, x, :3] = (232, 226, 226) if (x + y) % 2 and x > c.shape[1] * .42 else (250, 246, 236)
    r, g, b = (c[..., i].astype(int) for i in range(3)); left = (c[..., 3] > 0) & (r > g + 34) & (b > g - 20); left[:12] = False; left[int(c.shape[0] * .78):] = False
    c[left, :3] = (62, 54, 84)                                             # the ribbon's last cells, on her outline
    return c
def talking(name, columns, opens, fps=0, at=None, **kw):
    """A sheet and its talking twin (sprite.talk: rows closed, open, open), so a person's own drawn open mouth moves
    with their voice."""
    n = len(columns); fr = boxed(columns + opens, None if at is None else at + at); base, op = fr[:n], fr[n:]
    S.save_sheet(base, f'sprites/{name}.png', frame_rate=fps, scale=SCALE, **kw); S.save(np.vstack([np.hstack(base), np.hstack(op), np.hstack(op)]), f'sprites/{name}_talk.png')
mg = lambda c: c.shape[1] * .5
talking('goose', [goose_m, shift(goose_m, (0, 14), dx=-1)], [honk_r, honk_r], at=[mg(goose_m)] * 2)
free = no_rosette(goose_m); talking('goose_free', [free, shift(free, (0, 14), dx=-1)], [honk_m, honk_m], at=[mg(goose_m)] * 2)
plain = honk.copy()
don1, don2 = an((590, 22, 890, 378), 62, 345), an((905, 130, 1190, 378), 62, 345); other('donkey', [M(don1), M(don2), shift(M(don2), (0, 26), dy=1)], at=[c.shape[1] * .5 for c in (don1, don2, don2)])
mag = [an(b, 26, 165) for b in ((6, 445, 199, 620), (198, 414, 384, 608), (346, 450, 546, 626))]; mag = [biggest(c) for c in mag]; talking('magpie', [M(mag[0]), shift(M(mag[0]), (0, 10), dx=-1), M(mag[2])], [M(mag[1]), M(mag[1]), M(mag[2])], at=[mag[0].shape[1] * .42, mag[0].shape[1] * .42, mag[2].shape[1] * .46])
other('pigeon', [an((556, 472, 704, 620), 17, 138)]); other('crow', [M(an((702, 472, 858, 620), 18, 138))]); cu = [an(b, 27, 189) for b in ((858, 410, 1022, 608), (1008, 496, 1188, 624))]; other('cuckoo', [M(c) for c in cu], fps=7, at=[c.shape[1] / 2 for c in cu])
other('sparrow', [an((10, 766, 160, 868), 10, 93)]); other('rabbit', [M(an((165, 668, 288, 868), 20, 192))]); other('rabbit_run', [M(an((296, 712, 478, 868), 20, 192))]); other('squirrel', [an((484, 712, 628, 868), 17, 147)])
other('hedgehog', [an((632, 760, 775, 868), 12, 99)]); other('mouse', [an((778, 770, 906, 868), 10, 90)]); fr1, fr2 = an((918, 778, 1022, 868), 11, 81), an((1028, 752, 1184, 872), 11, 81); other('frog', [fr1]); other('frog_leap', [fr2])
wd = lambda b, h, tall, **k: grab('wonders', b, tall / h, **k)
tk = [wd(b, 34, 226) for b in ((26, 20, 200, 256), (255, 20, 484, 256), (502, 18, 702, 256), (728, 16, 984, 246))]
def seat(c): r = c[int(c.shape[0] * .25):int(c.shape[0] * .6), :, 3] > 0; return None
body = [87, 87, 87, 142]; tk_at = [(b - 4) * 34 / 226 for b in (94, 93, 95, 128)]; tfr = boxed(tk, tk_at); S.save_sheet([tfr[0], tfr[3]], 'sprites/tock.png', frame_rate=0, scale=SCALE); S.save(np.vstack([np.hstack([tfr[0], tfr[3]]), np.hstack([tfr[1], tfr[3]]), np.hstack([tfr[2], tfr[3]])]), 'sprites/tock_talk.png')
tick = wd((1080, 50, 1284, 220), 16, 164)
def tick_frame(k):
    """Sixteen cells is too few for his drawn face and legs: the brass ball is Gemini's, the rest set by hand. Two strides."""
    f = np.zeros((17, 18, 4), np.uint8); ball = tick[:11].copy(); xs = np.nonzero((ball[5, :, 3] > 0))[0]; ball = ball[:, xs.min() - 0:xs.max() + 1]; w = ball.shape[1]; x0 = 9 - w // 2; f[1 + k:12 + k, x0:x0 + w] = ball
    yel, dk, leg = (255, 214, 92), (56, 30, 30), (92, 56, 34); cy = 6 + k
    for y in range(cy - 3, cy + 5):
        for x in range(9 - 3, 9 + 4):
            if f[y, x, 3]: f[y, x, :3] = yel
    for x in (7, 11): f[cy - 1:cy + 1, x, :3] = dk
    for x, y in ((8, cy + 2), (9, cy + 3), (10, cy + 2)): f[y, x, :3] = dk
    for pts in ((((7, 12), (6, 13), (5, 14), (4, 15), (3, 15)), ((11, 12), (12, 13), (12, 14), (13, 15), (14, 15))) if k == 0 else (((8, 13), (8, 14), (7, 15), (6, 15)), ((10, 13), (11, 14), (12, 14), (13, 13)))):
        for i, (x, y) in enumerate(pts): f[y, x] = (*(leg if i < len(pts) - 1 else dk), 255)
    return f
other('tick', [tick_frame(0), tick_frame(1)], fps=8, at=[9, 9])
def ghost(c):
    """The old sexton fades out below the knee in dithered steps, with no feet, and is lilac all through."""
    c = np.array(c, copy=True); H, W = c.shape[:2]
    for y in range(H):
        k = (H - y) / H
        for x in range(W):
            if c[y, x, 3] and k < .30 and ((x + y) % 2 == 0 if k > .2 else (x % 2 == 0 and y % 2 == 0) if k > .1 else (x % 4 == 0 and y % 2 == 0)): pass
            elif c[y, x, 3] and k < .30: c[y, x, 3] = 0
    return c
gh = [ghost(wd(b, 80, 261)) for b in ((72, 270, 206, 540), (338, 270, 508, 540), (700, 266, 898, 540), (964, 264, 1342, 540))]; gf = boxed(gh, [c.shape[1] * f for c, f in zip(gh, (.5, .5, .42, .5))]); S.save_sheet([gf[0], gf[1], gf[3]], 'sprites/ghost.png', frame_rate=0, scale=SCALE); S.save(np.vstack([np.hstack([gf[0], gf[1], gf[3]]), np.hstack([gf[0], gf[2], gf[3]]), np.hstack([gf[0], gf[2], gf[3]])]), 'sprites/ghost_talk.png')
cats = [M(wd(b, 27, 148)) for b in ((36, 600, 272, 758), (300, 576, 594, 760), (618, 600, 918, 750))]; other('sootkin', [cats[0], shift(cats[0], (0, 9), dx=-1), cats[1], cats[2], shift(cats[2], (0, 10), dy=1)], at=[c.shape[1] / 2 for c in (cats[0], cats[0], cats[1], cats[2], cats[2])])
other('gnomes', [np.hstack([np.pad(c, ((27 - c.shape[0], 0), (1, 2), (0, 0))) for c in (wd((976, 548, 1086, 760), 26, 203), wd((1104, 548, 1212, 760), 26, 203), wd((1232, 548, 1342, 760), 26, 203))])])

# ── the creatures never stopped: a head dips or turns a pixel now and then (played as a slow sprite.sequence) ────────
for n_, head, dx, dy in (('crow', 8, 1, 0), ('pigeon', 7, 0, 1), ('sparrow', 5, 0, 1), ('rabbit', 9, 1, 0), ('squirrel', 8, 0, 1), ('frog', 6, 0, 1), ('hedgehog', 13, 1, 0), ('mouse', 6, 1, 0)):
    m = json.load(open(f'sprites/{n_}.json')); c = np.array(Image.open(f'sprites/{n_}.png').convert('RGBA'))[:, :m['frame_width']]
    S.save_sheet([c, shift(c, (0, head), dx=dx, dy=dy)], f'sprites/{n_}.png', frame_rate=3, scale=SCALE)

# ── one frame alone, for whoever is stopped or caught in one pose: its box is the figure, not the widest frame ───────
def alone(name, sheet_, frame, talk=False):
    m = json.load(open(f'sprites/{sheet_}.json')); w, h = m['frame_width'], m['frame_height']; im = np.array(Image.open(f'sprites/{sheet_}.png').convert('RGBA')); f = im[:h, frame * w:(frame + 1) * w]
    a = f[..., 3] > 0; ys, xs = np.nonzero(a); half = max(w // 2 - xs.min(), xs.max() + 1 - w // 2); box = (slice(ys.min(), h), slice(w // 2 - half, w // 2 + half))
    S.save_sheet([f[box]], f'sprites/{name}.png', frame_rate=0, scale=SCALE)
    if talk: t = np.array(Image.open(f'sprites/{sheet_}_talk.png').convert('RGBA')); S.save(np.vstack([t[r * h:(r + 1) * h, frame * w:(frame + 1) * w][box] for r in range(3)]), f'sprites/{name}_talk.png')
for n_ in ('juggler', 'mayor', 'dandelion_girl', 'farmer', 'farmwife', 'ciderwife', 'chandler', 'jamseller'): alone(f'{n_}_still', n_, 0)
alone('ghost_sulk', 'ghost', 0); alone('ghost_kind', 'ghost', 1, True); alone('ghost_joy', 'ghost', 2); alone('wolf_prick', 'wolf', 2); alone('magpie_key', 'magpie', 2)

# ── mouths drawn by code on the poses whose sheet had none: a frame's lips, in cells from its top left ───────────────
MOUTHS = {'witch_walk_l': [(15, 20), (14, 22)], 'witch_peer_l': [(14, 23)], 'witch_count_l': [(19, 26), (20, 26), (20, 22), (21, 22)], 'witch_glare': [(34, 23)], 'witch_hold': [(32, 20), (33, 20)], 'witch_cast': [(82, 20)], 'witch_horror': [(25, 21)] * 2,
          'ghost_sulk': [(26, 20)], 'wolf_sulk': [(8, 16)] * 2, 'wolf_napkin': [(25, 18)]}
SPECS = {}
for n_, pts in MOUTHS.items():
    m = json.load(open(f'sprites/{n_}.json')); sh = np.asarray(Image.open(f'sprites/{n_}.png').convert('RGBA'))
    cols_ = ((74, 66, 128), (130, 122, 190)) if n_ == 'ghost_sulk' else ((34, 18, 26), (92, 44, 48))
    SPECS[n_] = S.drawn_mouth_overlay(sh, m['frame_width'], m['frame_height'], m['columns'], pts, width=3, lip_from=3, colours=cols_, out=f'sprites/{n_}_mouth.png')[1]
json.dump(SPECS, open('sprites/mouths.json', 'w'), indent=1)

for f_ in ('ghost.png', 'ghost.json', 'ghost_talk.png'): os.remove(f'sprites/{f_}')                 # only their single frames are used

# ── portraits ────────────────────────────────────────────────────────────────────────────────────────────────────────
BACK = {'nettlebone': (58, 34, 66), 'mossback': (30, 52, 52), 'grisle': (44, 52, 44), 'absalom': (52, 48, 86), 'glint': (120, 92, 62), 'honoria': (86, 116, 76), 'tock': (52, 44, 62)}
def portrait(who, cell):
    """A head and shoulders on its own two-tone, dithered backdrop, 96x90 game pixels."""
    W, H = 96, 90; top = np.array(BACK[who]); f = np.zeros((H, W, 4), np.uint8); f[..., 3] = 255
    for y in range(H):
        for x in range(W):
            t = y / H * 3; k = int(t) + ((x + y) % 2 == 0 and t % 1 > .5); f[y, x, :3] = np.clip(top * (1.18 - .16 * k), 0, 255)
    c = cell[-min(cell.shape[0], H - 3):] if cell.shape[0] > H - 3 else cell; c = c[:, max(0, (c.shape[1] - W) // 2):][:, :W]
    y0, x0 = H - c.shape[0], (W - c.shape[1]) // 2; m = c[..., 3] > 0; f[y0:, x0:x0 + c.shape[1]][m] = c[m]
    P.save(f, f'portraits/{who}.png')
po = lambda b, tall, h=84: grab('portraits', b, tall / h)
portrait('nettlebone', po((360, 8, 656, 364), 350)); portrait('mossback', po((692, 38, 1026, 364), 320)); portrait('grisle', po((1044, 18, 1346, 364), 339)); portrait('absalom', po((104, 410, 370, 714), 298)); portrait('glint', po((534, 455, 832, 714), 253, 78)); portrait('honoria', po((1028, 421, 1238, 714), 287))
t = grab('wonders', (26, 20, 200, 186), 160 / 80); portrait('tock', t[:int(t.shape[0])])

# ── icons ────────────────────────────────────────────────────────────────────────────────────────────────────────────
ICON = {'ball': (40, 70, 200, 226), 'jar': (260, 40, 470, 276), 'jar_seeds': (516, 25, 684, 276), 'jar_tick': (755, 25, 924, 276), 'wax': (977, 64, 1180, 240), 'cloves': (16, 328, 224, 570), 'sand': (249, 333, 470, 562),
        'skillet': (485, 322, 726, 582), 'skillet_bright': (725, 322, 966, 582), 'catmint': (980, 307, 1180, 582), 'gold_tooth': (43, 623, 204, 862), 'winding_key': (275, 607, 444, 884), 'pliers': (515, 611, 685, 884), 'snips': (762, 607, 917, 884), 'mandrake': (999, 600, 1158, 890)}
for k, b in ICON.items():
    n = max(b[2] - b[0], b[3] - b[1]); c = grab('items', b, n / 40)
    if k.startswith('jar'):                                                # glass: what the key took out of the jar is pale glass again
        a = c[..., 3] > 0; hole = ndimage.binary_fill_holes(a) & ~a; c[hole] = (150, 178, 190, 255); s = hole & ndimage.binary_dilation(a, iterations=1); c[s] = (178, 204, 210, 255)
    q = int(200 // max(c.shape[:2])); big = np.repeat(np.repeat(c, q, 0), q, 1); f = np.zeros((224, 224, 4), np.uint8); y, x = (224 - big.shape[0]) // 2 // q * q, (224 - big.shape[1]) // 2 // q * q; f[y:y + big.shape[0], x:x + big.shape[1]] = big
    P.save(f, f'items/{k}.png')
print(f'wrote {len(JORY)} sets of Jory (walk stride {JORY["walk"]["stride_px"]} px), the cast, 7 portraits, {len(ICON)} icons')
