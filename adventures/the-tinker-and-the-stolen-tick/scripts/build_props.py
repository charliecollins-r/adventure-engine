#!/usr/bin/env python3
"""The small things, drawn by code on the game grid from the rooms' own pixels (backgrounds/source/<room>_low.png) and the
item icons: what is taken, opened, cleaned, spilled or lit. Each is saved with its sidecar and its place in the room
(anchor, in 960x720), which build_adventure.py reads with sheet(..., at=True), so no position is copied by hand.
Also the close-ups (closeups/), their words in the pixel font."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S, pixfont
os.chdir(SCN)
OUT = (24, 20, 30); rng = np.random.default_rng(7)
low = lambda r: np.array(Image.open(f'backgrounds/source/{r}_low.png').convert('RGB'))
blank = lambda w, h: np.zeros((h, w, 4), np.uint8)
def dot(f, x, y, c, a=255):
    if 0 <= y < f.shape[0] and 0 <= x < f.shape[1]: f[y, x] = (*c[:3], a)
def put(name, frames, x, y, fps=0, **kw):
    """frames drawn with their top-left at game pixel (x, y) of the room."""
    frames = frames if isinstance(frames, list) else [frames]; h, w = frames[0].shape[:2]
    if w % 2: frames = [np.pad(f, ((0, 0), (0, 1), (0, 0))) for f in frames]; w += 1
    S.save_sheet(frames, f'sprites/{name}.png', frame_rate=fps, scale=2.0, anchor=[(x + w / 2) * 2, (y + h) * 8 / 3], **kw)
def disc(d, body, light, dark):
    f = blank(d, d); c = (d - 1) / 2
    for y in range(d):
        for x in range(d):
            r = math.hypot(x - c, y - c)
            if r <= d / 2 - .1: f[y, x] = (*(OUT if r > d / 2 - 1.0 else light if (x - c) + (y - c) < -d * .28 else dark if (x - c) + (y - c) > d * .3 else body), 255)
    return f
RED = ((196, 44, 48), (246, 150, 130), (128, 24, 44))
def patch(room, x0, y0, x1, y1): return np.dstack([low(room)[y0:y1, x0:x1], np.full((y1 - y0, x1 - x0), 255, np.uint8)])
def glint(f, x, y, big=True, c=(255, 250, 226)):
    for d in range(-2 if big else -1, 3 if big else 2): dot(f, x + d, y, c); dot(f, x, y + d, c)

# ── the green ────────────────────────────────────────────────────────────────────────────────────────────────────────
JX, JY = 237, 243                                                         # the juggler's feet (game pixels)
ball = disc(9, *RED); put('ball', [ball, *[(lambda f: (glint(f, 2, 2, False), f)[1])(ball.copy())]], JX + 19, JY - 86, 1.2, sequence=[0, 0, 0, 0, 0, 1])
ring = blank(80, 40)
for a in (-160, -128, -96, -64, -36):                                     # five of the six, stopped in their arc
    x, y = int(40 + 24 * math.cos(math.radians(a))), int(38 + 33 * math.sin(math.radians(a))); b = disc(8, *RED); m = b[..., 3] > 0; yy, xx = np.nonzero(m)
    for q, p in zip(yy, xx): dot(ring, x - 4 + p, y - 4 + q, b[q, p])
put('balls_ring', ring, JX - 40, JY - 126)
jar = np.array(Image.open('items/jar.png').convert('RGBA'))
def icon(k, d):
    """An icon's own art read again at d cells across, for the thing itself in the room."""
    im = np.array(Image.open(f'items/{k}.png').convert('RGBA')); ys, xs = np.nonzero(im[..., 3]); im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; n = max(im.shape[:2]) / d
    H, W = int(im.shape[0] / n), int(im.shape[1] / n); return im[(np.arange(H) * n + n / 2).astype(int)][:, (np.arange(W) * n + n / 2).astype(int)]
j = icon('jar', 13); put('jar_stall', j, 322, 158 - j.shape[0])
w_ = low('green'); heap = blank(16, 5)                                     # cloves heaped in the cider-wife's bowl
for x in range(16):
    for y in range(5):
        if y >= 4 - int(3.4 * math.sin(math.pi * (x + .5) / 16)): dot(heap, x, y, [(58, 34, 30), (92, 56, 40), (40, 24, 28)][(x * 3 + y * 5) % 3])
bw = patch('green', 199, 143, 221, 158); q = bw.astype(int); keep = (q[..., 0] > q[..., 2] + 14) | ndimage.binary_dilation(q[..., 0] > q[..., 2] + 30); keep[:2] = False; bw[~keep, 3] = 0
bw[1:6, 3:19] = np.where(heap[..., 3:] > 0, heap, bw[1:6, 3:19]); put('cloves_bowl', bw, 199, 143)
wx = patch('green', 272, 145, 292, 158); q = wx.astype(int); keep = ndimage.binary_dilation((q[..., 0] > 150) & (q[..., 0] > q[..., 2] + 60)); keep[11:] = False; wx[~keep, 3] = 0; put('wax_slab', wx, 272, 145)
# a moth at the witch's lit window: two wingbeats, drawn in code
mo = []
for up in (0, 1):
    f = blank(9, 7)
    for x, y in ((4, 2), (4, 3), (4, 4)): dot(f, x, y, (84, 62, 58))
    for x, y in (((1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (5, 3), (5, 2), (6, 2), (6, 1), (7, 1)) if up else ((1, 4), (2, 4), (2, 3), (3, 3), (3, 2), (5, 2), (5, 3), (6, 3), (6, 4), (7, 4))): dot(f, x, y, (226, 208, 170) if (x + y) % 3 else (176, 150, 122))
    mo.append(f)
S.save_sheet([np.pad(f, ((0, 0), (0, 1), (0, 0))) for f in mo], 'sprites/moth.png', frame_rate=5, scale=2.0)
def seeds(w, h, n, seed, big=.35):
    r = np.random.default_rng(seed); f = blank(w, h)
    for _ in range(n):
        u, v = r.random(), r.normal(0, .23); x = int(u * (w - 6)) + 3; y = int(h * (.62 - .34 * u + v * (.35 + u))); y = min(max(2, y), h - 5)
        gold, pale = (250, 214, 128), (255, 248, 222)
        if r.random() < big:
            for dx, dy in ((0, 0), (-1, -1), (1, -1), (0, -1), (-2, 0), (2, 0)): dot(f, x + dx, y + dy, pale)
            dot(f, x, y + 1, gold); dot(f, x, y + 2, (150, 110, 60))
        else: dot(f, x, y, gold); dot(f, x, y - 1, pale)
    return f
sd = seeds(92, 62, 95, 3); s2 = sd.copy(); s3 = sd.copy(); ys, xs = np.nonzero(sd[..., 3]); pick = np.random.default_rng(5).permutation(len(ys))
for f, k in ((s2, pick[:4]), (s3, pick[4:8])):
    for i in k: glint(f, xs[i], ys[i], False)
put('seed_clock', [sd, s2, s3], 319, 172, 1.1, sequence=[0, 0, 1, 0, 0, 0, 2])
board = patch('green', 176, 160, 208, 182); im = Image.fromarray(board)       # the sign: painted blank, lettered here
im = np.array(im)
for y_, words in ((8, (5, 3)), (12, (6, 3, 3)), (16, (9,))):                # too small to letter: three painted lines, as the close-up reads
    x_ = 16 - (sum(words) + 2 * (len(words) - 1)) // 2
    for w_ in words:
        for k_ in range(w_): dot(im, x_ + k_, y_, (58, 30, 32)); (k_ % 2 == 0) and dot(im, x_ + k_, y_ - 1, (74, 42, 40))
        x_ += w_ + 2
put('sign_cloves', im, 176, 160)
# seven o'clock: the face struck, the little door open
face7 = patch('green', 86, 12, 139, 65)
g0 = np.array(Image.open('backgrounds/raw/green.png').convert('RGB')); bare = P.fit(P.read(g0)[0], (480, 270)); face7[..., :3] = bare[12:65, 86:139, :3]
def ray(f, cx, cy, ang, r0, r1, wd, tip=0):
    a = math.radians(ang); dx, dy = math.sin(a), -math.cos(a)
    for y in range(f.shape[0]):
        for x in range(f.shape[1]):
            u = (x - cx) * dx + (y - cy) * dy; v = abs((x - cx) * dy - (y - cy) * dx); w2 = wd / 2 if not (tip and u > r1 - tip * 1.6) else max(.5, tip * (r1 - u) / (tip * 1.6))
            if r0 <= u <= r1 and v <= w2: f[y, x, :3] = (40, 28, 40)
ray(face7, 26, 26, 210, -3, 12, 2.4, 2.6); ray(face7, 26, 26, 0, -4, 18, 1.8); face7[25:28, 25:28, :3] = (214, 160, 58); put('clock_seven', face7, 86, 12)
dr = patch('green', 104, 71, 124, 96); dr[2:24, 3:17, :3] = (26, 18, 30)
for y in range(3, 24): dr[y, 1:4, :3] = (120, 72, 44); dr[y, 16:19, :3] = (92, 54, 40)
put('clock_door_open', dr, 104, 71)

# ── the tower ────────────────────────────────────────────────────────────────────────────────────────────────────────
dust = blank(96, 120); r = np.random.default_rng(11)
for _ in range(46):
    t = r.random(); x, y = 6 + t * 74 + r.normal(0, 7), 4 + t * 108; dot(dust, int(x), int(y), (255, 236, 190), 230)
d2 = dust.copy(); ys, xs = np.nonzero(dust[..., 3])
for i in r.permutation(len(ys))[:5]: glint(d2, xs[i], ys[i], False, (255, 246, 214))
put('hanging_dust', [dust, d2], 118, 26, .8, sequence=[0, 0, 0, 1])
jt = icon('jar_tick', 20); jt2 = jt.copy(); m = (jt[..., 0] > 200) & (jt[..., 1] > 150) & (jt[..., 2] < 150); jt2[m, :3] = np.minimum(255, jt2[m, :3].astype(int) + 40); put('jar_on_works', [jt, jt2], 226, 150 - jt.shape[0], 4)
kf = icon('winding_key', 24); kf = np.rot90(kf, 1); put('key_in_works', kf, 284, 128)

# ── the loft: the beam before and after ──────────────────────────────────────────────────────────────────────────────
L = low('loft'); bx0, by0, bx1, by1 = 266, 196, 418, 226; reg = L[by0:by1, bx0:bx1].astype(int)
grey = (abs(reg[..., 0] - reg[..., 1]) < 34) & (abs(reg[..., 1] - reg[..., 2]) < 40) & (reg.sum(2) > 210); grey[:, 148:] = False
grey = ndimage.binary_closing(grey, iterations=2); lab, n = ndimage.label(grey); sz = ndimage.sum(grey, lab, range(1, n + 1)); beam = lab == int(np.argmax(sz)) + 1; beam = ndimage.binary_dilation(ndimage.binary_fill_holes(beam), iterations=1)
bm = blank(bx1 - bx0, by1 - by0); bm[beam, :3] = L[by0:by1, bx0:bx1][beam]; bm[beam, 3] = 255; put('beam_piece', bm, bx0, by0)
gone = blank(bx1 - bx0, by1 - by0)
deep = np.median(L[222:232, 330:370].reshape(-1, 3), 0)                    # the shaft's own dark
for y in range(by1 - by0):
    for x in range(bx1 - bx0):
        if beam[y, x]:
            col = np.nonzero(beam[:, x])[0]; b = min(by1 - by0 - 1, col.max() + 3)
            c = L[by0 + b, bx0 + x] if x < 38 else (deep * (.92 if (x + y) % 2 else 1.06)); gone[y, x] = (*np.clip(c, 0, 255).astype(int), 255)
put('beam_gone', gone, bx0, by0)

# ── the churchyard: a century of moss off ────────────────────────────────────────────────────────────────────────────
C = low('church'); x0, y0, x1, y1 = 214, 116, 278, 202; st = blank(x1 - x0, y1 - y0); cx = 31.5
for y in range(4, 80):
    half = 24 if y > 26 else int(24 * math.sqrt(max(0, 1 - ((26 - y) / 23) ** 2)))
    for x in range(int(cx - half), int(cx + half) + 1):
        e = x - (cx - half) < 1 or (cx + half) - x < 1 or (y <= 27 and math.hypot((x - cx) / 24, (26 - y) / 23) > .95)
        base = 168 - (x - cx) * 1.1 + (6 if (x * 7 + y * 13) % 11 == 0 else 0) - (10 if (x * 3 + y * 5) % 17 == 0 else 0); c = np.array([base * 1.02, base * .97, base * .90])
        if x > cx + half - 5: c = c * .74
        dot(st, x, y, OUT if e else tuple(int(np.clip(v, 0, 255)) for v in c))
for x in range(6, 58):                                                    # moss still at its foot
    for y in range(80 - int(3 + 3 * abs(math.sin(x * .7))), 82): dot(st, x, y, [(74, 120, 40), (112, 158, 44), (46, 84, 40)][(x + y * 2) % 3])
im = Image.fromarray(st)
for t, y in (('ABSALOM', 26), ('QUILL', 37), ('SEXTON', 50), ('HE RANG', 62), ('TRUE', 71)):
    pixfont.draw(im, (32, y + 1), t, fill=(196, 188, 174), anchor='mm'); pixfont.draw(im, (31, y), t, fill=(64, 54, 66), anchor='mm')
clean_ = np.array(im); src = np.dstack([C[y0:y1, x0:x1], np.full((y1 - y0, x1 - x0), 255, np.uint8)])
# what the moss covered beyond the stone's own edge: the wall and grass from beside it
side = np.concatenate([C[y0:y1, x0 - 30:x0 - 30 + 32], C[y0:y1, x1:x1 + 32]], 1); under = src.copy(); greeny = (src[..., 1].astype(int) > src[..., 0].astype(int) + 14)
greeny[74:] = False; under[greeny, :3] = side[greeny]; m = clean_[..., 3] > 0; under[m] = clean_[m]; put('stone_clean', under, x0, y0)
half_ = src.copy(); half_[20:46, 8:56] = under[20:46, 8:56]; put('stone_half', half_, x0, y0)

# ── the witch's garden ───────────────────────────────────────────────────────────────────────────────────────────────
G = low('garden')
def lettered(x, y, w, h, t):
    p = Image.fromarray(patch('garden', x, y, x + w, y + h)); d = np.array(p)
    for q in range(2, h - 2):
        if q % 3 != 1:
            for u in range(2, w - 3, 1):
                if (u * 5 + q * 3) % 7 not in (0, 3): d[q, u, :3] = (72, 40, 38)
    return d
dx0, dy0, dx1, dy1 = 354, 112, 395, 193; op = patch('garden', dx0, dy0, dx1, dy1); door = op.copy(); purple = (op[..., 0].astype(int) > op[..., 1].astype(int) + 26) & (op[..., 2].astype(int) > op[..., 1].astype(int) + 14)
purple = ndimage.binary_fill_holes(ndimage.binary_closing(purple, iterations=2)); lab, n = ndimage.label(purple); sz = ndimage.sum(purple, lab, range(1, n + 1)); purple = lab == int(np.argmax(sz)) + 1
R = low('parlour'); inside = R[84:84 + 2 * (dy1 - dy0):2, 330:330 + 2 * (dx1 - dx0):2].astype(float); inside = np.clip(inside * [.92, .72, .66] + np.array([26, 11, 0]) * np.linspace(.4, 1.4, dy1 - dy0)[:, None, None], 0, 255)   # her empty chair in the firelight
inside = inside.astype(np.uint8)
xs = np.nonzero(purple.any(0))[0]; a, b = xs.min(), xs.max(); lw = max(8, (b - a) // 4)
for y in range(op.shape[0]):
    for x in range(op.shape[1]):
        if purple[y, x]:
            door[y, x, :3] = inside[y, x] if x > a + lw else op[y, min(b, a + (x - a) * 4), :3] * .8
            if x == a + lw: door[y, x, :3] = OUT
put('door_open', door, dx0, dy0)
sp = blank(92, 20); r = np.random.default_rng(21)
for _ in range(230):
    x, y = int(np.clip(r.normal(46, 21), 2, 89)), int(np.clip(r.normal(10, 4.2), 1, 18)); dot(sp, x, y, (255, 246, 214) if r.random() < .6 else (238, 200, 118)); dot(sp, x, y + 1, (108, 78, 60), 255) if r.random() < .5 else None
put('seeds_spilled', sp, 140, 220)
bl = patch('garden', 120, 60, 146, 140); hw = bl.copy()
def bellmask():
    q = G[70:134, 121:145].astype(int); m = (q[..., 0] > 105) & (q[..., 0] > q[..., 2] + 45) & (q[..., 1] < q[..., 0] - 12) | (q.sum(2) < 130); lab, n = ndimage.label(ndimage.binary_closing(m, iterations=1)); s = ndimage.sum(m, lab, range(1, n + 1)); return lab == int(np.argmax(s)) + 1
bmk = bellmask(); f0 = blank(40, 74); f0[2:66, 8:32][bmk] = np.dstack([G[70:134, 121:145], np.full((64, 24), 255, np.uint8)])[bmk]
back = blank(40, 74); reg = np.dstack([G[68:142, 113:153], np.full((74, 40), 255, np.uint8)]); mm = np.zeros((74, 40), bool); mm[2:66, 8:32] = ndimage.binary_dilation(bmk, iterations=1)
for y in range(74):
    clear = np.nonzero(~mm[y])[0]
    for x in np.nonzero(mm[y])[0]: back[y, x] = reg[y, clear[np.argmin(abs(clear - x - 4))]]
def swing(k):
    f = back.copy()
    for y, x in zip(*np.nonzero(f0[..., 3])):
        x2 = x + int(round((y - 4) / 60 * k)); dot(f, min(39, max(0, x2)), y, f0[y, x])
    return f
put('bell_rest', swing(0), 113, 68); put('bell_swing', [swing(-7), swing(0), swing(7), swing(0)], 113, 68, 7)
root = icon('mandrake', 26); put('mandrake_up', root, 196, 162)

# ── the parlour ──────────────────────────────────────────────────────────────────────────────────────────────────────
def dome(lit, spark):
    f = blank(26, 34)
    for y in range(34):
        for x in range(26):
            cx, hh = 12.5, 10.5; top = 14
            inn = abs(x - cx) <= hh if y >= top else ((x - cx) / hh) ** 2 + ((y - top) / 11.5) ** 2 <= 1
            if y > 29: continue
            if inn:
                e = abs(x - cx) > hh - 1 if y >= top else ((x - cx) / hh) ** 2 + ((y - top) / 11.5) ** 2 > .82
                g = max(0, 1 - math.hypot(x - cx, y - spark[1]) / 13) if lit else 0; c = np.array([96, 92, 108]) * (1 - g) + np.array([255, 206, 96]) * g
                f[y, x] = (*(np.array([196, 220, 226]) if e else c).astype(int), 255 if e or (x + y) % 2 == 0 or g > .45 else 150)
    for y in range(6, 22): dot(f, 5, y, (244, 252, 255)); dot(f, 6, y, (214, 232, 238)) if y < 16 else None
    for y in range(29, 33):
        for x in range(1, 25): dot(f, x, y, (92, 54, 40) if y < 32 else (52, 30, 34))
    for x, y in ((12, 1), (13, 1), (11, 0), (12, 0), (13, 0), (14, 0)): dot(f, x, y, (196, 220, 226))
    if lit:
        for q in range(-4, 5):
            for p in range(-4, 5):
                if p * p + q * q <= 17: dot(f, spark[0] + p, spark[1] + q, (255, 226, 110) if p * p + q * q > 9 else (255, 246, 190))
        dot(f, spark[0] - 1, spark[1] - 1, (110, 62, 40)); dot(f, spark[0] + 2, spark[1] - 1, (110, 62, 40)); [dot(f, spark[0] + d, spark[1] + 2, (110, 62, 40)) for d in (0, 1)]
    return f
MT = 108                                                                   # the mantel's top row
def hard(f):
    """Glass in whole pixels: what was half see-through becomes a dither, never a soft edge."""
    f = f.copy(); a = f[..., 3]; yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[yy % 4, xx % 4] / 16; f[..., 3] = np.where((a == 255) | ((a > 0) & (a / 255 > b)), 255, 0); return f
_dome = dome
def dome(*a): return hard(_dome(*a))
put('bell_jar', [dome(True, (12, 22)), dome(True, (10, 15)), dome(True, (15, 19)), dome(True, (13, 12))], 176, MT - 33, 9)
put('bell_jar_empty', dome(False, (0, 0)), 176, MT - 33)
fire = low('parlour')[134:196, 146:200]; ff = []
def flames(k):
    """The painted fire breathes: its bright cells sway a pixel and lick up, row by row."""
    f = np.dstack([fire, np.zeros(fire.shape[:2], np.uint8)]); hot = (fire[..., 0].astype(int) > 225) & (fire[..., 1].astype(int) > 110); hot = ndimage.binary_dilation(hot); hot[:, 45:] = False; out = blank(54, 62)     # not the lit bricks at its side
    for y in range(62):
        s = int(round(math.sin(y * .55 + k * 1.57) * (1 - y / 62) * 2.4)); u = 1 if (y // 6 + k) % 3 == 0 else 0
        for x in range(54):
            if hot[y, x]: sx, sy = min(53, max(0, x - s)), min(61, y + u); out[y, x] = (*fire[sy, sx], 255)
    return out
put('fire', [flames(k) for k in range(4)], 146, 134, 7)
def bubble(k):
    f = blank(44, 12)
    for i, (x, y) in enumerate(((8, 6), (19, 4), (30, 7), (25, 8), (13, 8), (36, 5))):
        p = (k + i * 2) % 6
        if p < 3:
            c = (206, 255, 214) if p else (150, 232, 170)
            for a in range(8): dot(f, int(x + math.cos(a * .785) * (p * .8 + .6)), int(y + math.sin(a * .785) * (p * .5 + .4)), c)
    return f
put('cauldron_bubbles', [bubble(k) for k in range(6)], 271, 145, 4)

# ── curse light and feathers ─────────────────────────────────────────────────────────────────────────────────────────
def bolt(k):
    f = blank(34, 14); y = 7
    for x in range(34):
        y2 = 7 + int(round(math.sin(x * .9 + k * 2.1) * 2.6 * math.sin(math.pi * x / 34)))
        for d, c in ((0, (238, 255, 214)), (1, (120, 236, 92)), (-1, (120, 236, 92)), (2, (44, 150, 62)), (-2, (44, 150, 62))): dot(f, x, y2 + d, c)
    return f
put('curse_bolt', [bolt(k) for k in range(3)], 0, 0, 12)
def thread(k):
    f = blank(60, 22)
    for x in range(60): y = 11 + math.sin(x * .22 + k * 1.3) * 5 * x / 60; dot(f, x, int(y), (168, 255, 132)); dot(f, x, int(y) + 1, (58, 170, 74)) if x % 3 else None
    return f
put('green_thread', [thread(k) for k in range(4)], 0, 0, 9)
sh = blank(18, 10); bt = icon('mandrake', 6)
boot = S.crop_to_content(np.array(Image.open('sprites/jory_aging.png').convert('RGBA'))[-22:, -30:]); pale = boot[..., :3].astype(int).min(2) > 104; pale |= (boot[..., 2].astype(int) > boot[..., 0].astype(int) + 40); pale[:, 14:] = False; boot[pale, 3] = 0; boot = S.crop_to_content(boot[:, 7:]); put('boot_tossed', boot, 0, 0)

# ── close-ups, lettered on the grid ──────────────────────────────────────────────────────────────────────────────────
os.makedirs('closeups', exist_ok=True)
def plaque(name, lines_, wood=((150, 104, 66), (126, 84, 56), (92, 58, 46)), ink=(48, 26, 32), scale=2, post=True):
    W = max(pixfont.size(t, scale)[0] for t in lines_) + 44; H = len(lines_) * 11 * scale + 30; W += W % 2; f = blank(W, H); r = np.random.default_rng(len(name))
    for y in range(H):
        for x in range(W):
            e = x < 2 or y < 2 or x >= W - 2 or y >= H - 2; g = (y * 3 + int(2.2 * math.sin(x * .05 + y))) % 7
            f[y, x] = (*(OUT if e else wood[0] if g > 2 else wood[1] if g else wood[2]), 255)
    for x, y in ((7, 7), (W - 9, 7), (7, H - 9), (W - 9, H - 9)):
        for a in range(3):
            for b in range(3): dot(f, x + a, y + b, (196, 190, 196) if a + b < 2 else (92, 86, 100))
    im = Image.fromarray(f)
    for i, t in enumerate(lines_): pixfont.draw(im, (W // 2 + 1, 15 + i * 11 * scale + 8), t, fill=(196, 150, 100), scale=scale, anchor='mm'); pixfont.draw(im, (W // 2, 15 + i * 11 * scale + 7), t, fill=ink, scale=scale, anchor='mm')
    P.save(np.array(im), f'closeups/{name}.png')
plaque('sign_cloves', ['CIDER, HOT', 'CLOVES FOR THE', 'TOOTHACHE']); plaque('label_mandrake', ['MANDRAKE.', 'DO NOT PULL.', '(YOU KNOW WHY.)']); plaque('label_catmint', ['CATMINT', '(NOT FOR SOOTKIN)'])
PAPER = ((232, 214, 176), (220, 198, 158), (204, 180, 142)); plaque('label_stillwater', ['STILLWATER.', 'ONE SIP', 'STOPS A BODY.'], PAPER)
print('wrote the props and close-ups')
# ── the opening's theft: the face from behind with no minute hand, and the hand as its own shuddering sprite ─────────
nh = np.array(Image.open('backgrounds/source/loft_nohands.png').convert('RGB')); full = low('loft'); th = nh.copy()
sys.path.insert(0, HERE)
def handcell(deg):
    a = math.radians(deg); f = blank(40, 76); cx, cy = 20, 58
    for y in range(76):
        for x in range(40):
            dx, dy = math.sin(a), -math.cos(a); u = (x - cx) * dx + (y - cy) * dy; v = abs((x - cx) * dy - (y - cy) * dx)
            if -12 <= u <= 52 and v <= (1.5 if u < 47 else max(.5, 3 * (52 - u) / 5)) or (-3 <= u <= 3 and v <= 3.5): f[y, x] = (62, 36, 44, 255)
    return f
put('hand_minute', [handcell(6), handcell(9), handcell(4), handcell(6)], 220, 43)
a = math.radians(150.5)
for y in range(60, 150):
    for x in range(200, 290):
        u = (x - 239.8) * math.sin(a) - (y - 101.2) * math.cos(a); v = abs(-(x - 239.8) * math.cos(a) - (y - 101.2) * math.sin(a))
        if -8 <= u <= 34 and v <= (1.7 if u < 26 else max(.5, 5 * (34 - u) / 8)): th[y, x] = (62, 36, 44)
Image.fromarray(np.repeat(np.repeat(th, 4, 0), 4, 1)).save('backgrounds/loft_theft.webp', lossless=True)
