#!/usr/bin/env python3
"""The small things, drawn by code on the game grid from the rooms' own pixels (backgrounds/source/<room>_low.png) and the
item icons: what is taken, opened, cleaned, spilled or lit. Each is saved with its sidecar and its place in the room
(anchor, in 960x720), which build_adventure.py reads with sheet(..., at=True), so no position is copied by hand.
Also the close-ups (closeups/), their words in the pixel font."""

import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
ROOT = os.environ.get('ADVENTURE_ENGINE') or os.path.normpath(os.path.join(HERE, '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from advkit import pixgrid as P, sprites as S, pixfont

os.chdir(SCN)
OUT = (24, 20, 30)
rng = np.random.default_rng(7)
low = lambda r: np.array(Image.open(f'backgrounds/source/{r}_low.png').convert('RGB'))
blank = lambda w, h: np.zeros((h, w, 4), np.uint8)


def dot(f, x, y, c, a=255):
    if 0 <= y < f.shape[0] and 0 <= x < f.shape[1]:
        f[y, x] = (*c[:3], a)


def put(name, frames, x, y, fps=0, **kw):
    """frames drawn with their top-left at game pixel (x, y) of the room."""
    frames = frames if isinstance(frames, list) else [frames]
    h, w = frames[0].shape[:2]
    if w % 2:
        frames = [np.pad(f, ((0, 0), (0, 1), (0, 0))) for f in frames]
        w += 1
    S.save_sheet(frames, f'sprites/{name}.png', frame_rate=fps, scale=2.0, anchor=[(x + w / 2) * 2, (y + h) * 8 / 3], **kw)


def disc(d, body, light, dark):
    f = blank(d, d)
    c = (d - 1) / 2
    for y in range(d):
        for x in range(d):
            r = math.hypot(x - c, y - c)
            if r <= d / 2 - 0.1:
                f[y, x] = (
                    *(
                        OUT
                        if r > d / 2 - 1.0
                        else light if (x - c) + (y - c) < -d * 0.28 else dark if (x - c) + (y - c) > d * 0.3 else body
                    ),
                    255,
                )
    return f


RED = ((196, 44, 48), (246, 150, 130), (128, 24, 44))


def patch(room, x0, y0, x1, y1):
    return np.dstack([low(room)[y0:y1, x0:x1], np.full((y1 - y0, x1 - x0), 255, np.uint8)])


def behind_stool(f, x0, y0, at=(151, 222)):
    """The low stool stands on the hearth, nearer us than the fire: what pours into the grate goes behind it (its spot: parlour.CAT_UP)."""
    s = np.array(Image.open('sprites/stool_low.png').convert('RGBA'))
    w = json.load(open('sprites/stool_low.json'))['frame_width']
    for y, x in zip(*np.nonzero(s[:, :w, 3])):
        yy, xx = at[1] - s.shape[0] + y - y0, at[0] - w // 2 + x - x0
        if 0 <= yy < f.shape[0] and 0 <= xx < f.shape[1]:
            f[yy, xx] = 0


def glint(f, x, y, big=True, c=(255, 250, 226)):
    for d in range(-2 if big else -1, 3 if big else 2):
        dot(f, x + d, y, c)
        dot(f, x, y + d, c)


# ── the green ────────────────────────────────────────────────────────────────────────────────────────────────────────
JX, JY = 237, 243  # the juggler's feet (game pixels)
ball = disc(9, *RED)
put('ball', [ball, *[(lambda f: (glint(f, 2, 2, False), f)[1])(ball.copy())]], JX + 19, JY - 86, 1.2, sequence=[0, 0, 0, 0, 0, 1])
ring = blank(80, 40)
for a in (-144, -118, -92, -66, -40):  # five of the six, stopped in their arc
    x, y = int(40 + 24 * math.cos(math.radians(a))), int(38 + 33 * math.sin(math.radians(a)))
    b = disc(8, *RED)
    m = b[..., 3] > 0
    yy, xx = np.nonzero(m)
    for q, p in zip(yy, xx):
        dot(ring, x - 4 + p, y - 4 + q, b[q, p])
put('balls_ring', ring, JX - 40, JY - 126)
jar = np.array(Image.open('items/jar.png').convert('RGBA'))


def icon(k, d):
    """An icon's own art read again at d cells across, for the thing itself in the room."""
    im = np.array(Image.open(f'items/{k}.png').convert('RGBA'))
    ys, xs = np.nonzero(im[..., 3])
    im = im[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    n = max(im.shape[:2]) / d
    H, W = int(im.shape[0] / n), int(im.shape[1] / n)
    return im[(np.arange(H) * n + n / 2).astype(int)][:, (np.arange(W) * n + n / 2).astype(int)]


j = np.array(Image.open('sprites/source/small_jar.png').convert('RGBA'))
for y, x in zip(*np.nonzero(j[..., 3])):  # stood in the dark of the stall: the painting's own outline, and the dark through its glass
    edge = any(
        not (0 <= y + q < j.shape[0] and 0 <= x + p < j.shape[1]) or j[y + q, x + p, 3] == 0 for q, p in ((0, 1), (0, -1), (1, 0), (-1, 0))
    )
    v = j[y, x, :3].astype(float)
    if edge:
        j[y, x, :3] = (26, 24, 36)
    elif y > 5 and 3 < x < 13 and v.min() > 120:
        j[y, x, :3] = v * 0.66 + np.array((24, 18, 40)) * 0.34
put('jar_stall', j, 320, 159 - j.shape[0])
w_ = low('green')
heap = blank(16, 7)  # cloves heaped in the cider-wife's bowl
for x in range(16):
    for y in range(7):
        if y >= 6 - int(5.6 * math.sin(math.pi * (x + 0.5) / 16)):
            dot(heap, x, y, [(112, 68, 42), (166, 108, 62), (58, 32, 32), (84, 48, 38)][(x * 7 + y * 5 + x * y) % 4])
bw = patch('green', 199, 143, 221, 158)
q = bw.astype(int)
keep = (q[..., 0] > q[..., 2] + 14) | ndimage.binary_dilation(q[..., 0] > q[..., 2] + 30)
keep[:2] = False
bw[~keep, 3] = 0
bw = np.pad(bw, ((3, 0), (0, 0), (0, 0)))
bw[1:8, 3:19] = np.where(heap[..., 3:] > 0, heap, bw[1:8, 3:19])
put('cloves_bowl', bw, 199, 140)
# the prize goose's lead: red satin from under her rosette, over her back, to a double bow on a nail in the stall's boards
RED_ = {'o': (74, 16, 36), 'r': (190, 34, 50), 'l': (240, 92, 84), 'd': (138, 24, 44)}
BOW = (
    '.ooo...ooo.',
    'olrro.orrlo',
    'orrrdodrrro',
    '.orrdrdrro.',
    '..oodrdoo..',
    '..ordodro..',
    '.orro.orro.',
    '.oro...oro.',
    '..o.....o..',
)


def bow(f, x0, y0):
    for y, row in enumerate(BOW):
        for x, c in enumerate(row):
            c != '.' and dot(f, x0 + x, y0 + y, RED_[c])


LX, LY = 160, 172
lead = blank(54, 18)
for x in range(0, 39):
    y = 11 + round(1.8 * math.sin(math.pi * x / 38)) - round(6 * x / 38)
    for d_, c in ((-1, 'o'), (0, 'l' if x % 7 < 3 else 'r'), (1, 'd'), (2, 'o')):
        dot(lead, x, y + d_, RED_[c])
bow(lead, 35, 1)
put('ribbon_lead', lead, LX, LY)
cut = blank(54, 18)  # and after the snips: the bow still on its nail, a hand's length hanging off it
for y in range(5, 16):
    x = 37 - (y > 8) - (y > 12)
    for d_, c in ((-1, 'o'), (0, 'r'), (1, 'd'), (2, 'o')):
        dot(cut, x + d_, y, RED_[c])
for d_ in range(-1, 3):
    dot(cut, 35 + d_, 16 - (d_ > 0), RED_['o'])
bow(cut, 35, 1)
put('ribbon_cut', cut, LX, LY)
wx = patch('green', 272, 145, 292, 158)
q = wx.astype(int)
keep = ndimage.binary_dilation((q[..., 0] > 150) & (q[..., 0] > q[..., 2] + 60))
keep[11:] = False
wx[~keep, 3] = 0
bit = wx.copy()  # and with a thumb's worth pinched off its end
_c = np.nonzero(bit[..., 3].any(0))[0]
for y, n_ in enumerate((7, 6, 5, 4, 4, 3, 3, 2)):
    row = np.nonzero(bit[..., 3].any(1))[0].min() + y
    if row < bit.shape[0] - 3:
        bit[row, _c.max() - 1 - n_ :, 3] = 0
        bit[row, _c.max() - 2 - n_, :3] = (150, 92, 40)
put('wax_slab', [wx, bit], 272, 145)
# a moth at the witch's lit window: two wingbeats, drawn in code
mo = []
for up in (0, 1):
    f = blank(9, 7)
    for x, y in ((4, 2), (4, 3), (4, 4)):
        dot(f, x, y, (84, 62, 58))
    for x, y in (
        ((1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (5, 3), (5, 2), (6, 2), (6, 1), (7, 1))
        if up
        else ((1, 4), (2, 4), (2, 3), (3, 3), (3, 2), (5, 2), (5, 3), (6, 3), (6, 4), (7, 4))
    ):
        dot(f, x, y, (226, 208, 170) if (x + y) % 3 else (176, 150, 122))
    mo.append(f)
S.save_sheet([np.pad(f, ((0, 0), (0, 1), (0, 0))) for f in mo], 'sprites/moth.png', frame_rate=5, scale=2.0)


def seeds(w, h, n, seed, big=0.35):
    r = np.random.default_rng(seed)
    f = blank(w, h)
    for _ in range(n):
        u, v = r.random(), r.normal(0, 0.23)
        x = int(u * (w - 6)) + 3
        y = int(h * (0.62 - 0.34 * u + v * (0.35 + u)))
        y = min(max(2, y), h - 5)
        gold, pale = (250, 214, 128), (255, 248, 222)
        if r.random() < big:
            for dx, dy in ((0, 0), (-1, -1), (1, -1), (0, -1), (-2, 0), (2, 0)):
                dot(f, x + dx, y + dy, pale)
            dot(f, x, y + 1, gold)
            dot(f, x, y + 2, (150, 110, 60))
        else:
            dot(f, x, y, gold)
            dot(f, x, y - 1, pale)
    return f


sd = seeds(92, 62, 95, 3)
s2 = sd.copy()
s3 = sd.copy()
ys, xs = np.nonzero(sd[..., 3])
pick = np.random.default_rng(5).permutation(len(ys))
for f, k in ((s2, pick[:4]), (s3, pick[4:8])):
    for i in k:
        glint(f, xs[i], ys[i], False)
s4, s5 = sd.copy(), sd.copy()  # and under his hand: the ones round his fingers part, and slide off them
for f, d in ((s4, 2), (s5, 4)):
    m = np.zeros(sd.shape[:2], bool)
    m[8:34, 36:64] = True
    was = np.where((m & (sd[..., 3] > 0))[..., None], sd, 0)
    f[m] = 0
    for y, x in zip(*np.nonzero(was[..., 3])):
        yy, xx = y + d, x + (d // 2 if x > 50 else -(d // 2))
        if 0 <= yy < f.shape[0] and 0 <= xx < f.shape[1]:
            f[yy, xx] = was[y, x]
put('seed_clock', [sd, s2, s3, s4, s5], 319, 172, 1.1, sequence=[0, 0, 1, 0, 0, 0, 2])
board = patch('green', 176, 160, 208, 182)
im = Image.fromarray(board)  # the sign: painted blank, lettered here
im = np.array(im)
for y_, words in ((8, (3, 5)), (12, (6,)), (16, (3, 3, 9))):  # too small to letter: three painted lines, as the close-up reads
    x_ = 16 - (sum(words) + 2 * (len(words) - 1)) // 2
    for w_ in words:
        for k_ in range(w_):
            dot(im, x_ + k_, y_, (58, 30, 32))
            (k_ % 2 == 0) and dot(im, x_ + k_, y_ - 1, (74, 42, 40))
        x_ += w_ + 2
put('sign_cloves', im, 176, 160)
# seven o'clock: the face struck, the little door open
face7 = patch('green', 86, 12, 139, 65)
g0 = np.array(Image.open('backgrounds/raw/green.png').convert('RGB'))
bare = P.fit(P.read(g0)[0], (480, 270))
face7[..., :3] = bare[12:65, 86:139, :3]


def ray(f, cx, cy, ang, r0, r1, wd, tip=0):
    a = math.radians(ang)
    dx, dy = math.sin(a), -math.cos(a)
    for y in range(f.shape[0]):
        for x in range(f.shape[1]):
            u = (x - cx) * dx + (y - cy) * dy
            v = abs((x - cx) * dy - (y - cy) * dx)
            w2 = wd / 2 if not (tip and u > r1 - tip * 1.6) else max(0.5, tip * (r1 - u) / (tip * 1.6))
            if r0 <= u <= r1 and v <= w2:
                f[y, x, :3] = (40, 28, 40)


ray(face7, 26, 26, 210, -3, 12, 2.4, 2.6)
ray(face7, 26, 26, 0, -4, 18, 1.8)
face7[25:28, 25:28, :3] = (214, 160, 58)
put('clock_seven', face7, 86, 12)
dr = patch('green', 104, 71, 124, 96)
dr[2:24, 3:17, :3] = (26, 18, 30)
for y in range(3, 24):
    dr[y, 1:4, :3] = (120, 72, 44)
    dr[y, 16:19, :3] = (92, 54, 40)
put('clock_door_open', dr, 104, 71)
dk = np.dstack([low('green_dusk')[71:96, 104:124], np.full((25, 20), 255, np.uint8)])
dk[2:24, 3:17, :3] = (92, 48, 34)
dk[4:24, 5:15, :3] = (214, 132, 52)  # the works lit behind him
for y in range(3, 24):
    dk[y, 1:4, :3] = (96, 56, 44)
    dk[y, 16:19, :3] = (70, 42, 40)
put('clock_door_open_dusk', dk, 104, 71)

# ── the tower ────────────────────────────────────────────────────────────────────────────────────────────────────────
dust = blank(96, 120)
r = np.random.default_rng(11)
for _ in range(46):
    t = r.random()
    x, y = 6 + t * 74 + r.normal(0, 7), 4 + t * 108
    dot(dust, int(x), int(y), (255, 236, 190), 230)
d2 = dust.copy()
ys, xs = np.nonzero(dust[..., 3])
for i in r.permutation(len(ys))[:5]:
    glint(d2, xs[i], ys[i], False, (255, 246, 214))
put('hanging_dust', [dust, d2], 118, 26, 0.8, sequence=[0, 0, 0, 1])
TP = np.array(Image.open('sprites/source/tick_poses.png').convert('RGBA'))
TPJ = json.load(open('sprites/source/tick_poses.json'))
TW, TH = TPJ['frame_width'], TPJ['frame_height']
tick_at = lambda k: TP[:TH, k * TW : (k + 1) * TW]


def stamp(f, g, x, y, only=None):
    """g's cells laid on f with g's top left at (x, y)."""
    for q, p in zip(*np.nonzero(g[..., 3])):
        if only is None or only(x + p, y + q):
            dot(f, x + p, y + q, g[q, p])


JAR = np.array(Image.open('sprites/source/jam_jar.png').convert('RGBA'))
jar_with = lambda k: JAR[:, k * 22 : (k + 1) * 22]  # build_sprites.py draws it once, for his hands and the shelf alike
put('jar_on_works', [jar_with(2), jar_with(3)], 207, 150 - 28, 4)
# the winding key as it stands in its hole, seen end on: the clover bow, dark through its three rings, the lock still round it
kf = blank(17, 17)
for y in range(17):
    for x in range(17):
        d = [math.hypot(x - 8 - 4.6 * math.sin(math.radians(a)), y - 8 + 4.6 * math.cos(math.radians(a))) for a in (0, 120, 240)]
        m_ = min(d)
        if m_ <= 4.3:
            dot(
                kf,
                x,
                y,
                (
                    (54, 30, 28)
                    if m_ > 3.5 or m_ < 1.1
                    else (255, 222, 122) if (x + y) < 12 else (206, 146, 50) if (x + y) < 20 else (150, 94, 36)
                ),
            )
for y in range(6, 11):
    for x in range(6, 11):
        dot(kf, x, y, (255, 222, 122) if x + y < 14 else (206, 146, 50))
put('key_in_works', kf, 295 - 8, 134 - 8)
# the clock going: the four front wheels turned about their own axles, eight steps to a spoke, behind all that stands before them
TL = low('tower').astype(int)
X0, Y0, X1, Y1 = 183, 84, 306, 190
yy, xx = np.mgrid[0:270, 0:480]
warm = (TL[..., 0] > TL[..., 2] + 18) & (TL.sum(2) > 170)
dark = TL.sum(2) < 78
bell_l = 246 - np.interp(yy, [103, 110, 116, 122, 130, 138, 148], [4, 6, 14, 19, 22, 23.5, 27])
bell_r = 246 + np.interp(yy, [103, 110, 116, 122, 130, 138, 148], [6, 7, 15, 20, 23, 24.5, 30])
WHEELS = [
    (
        (205.5, 131),
        20.6,
        4,
        36,
        1,
        ((104, 66, 38), (196, 138, 58), (238, 184, 84)),
        (xx >= 184)
        & (yy < 150)
        & (xx < bell_l - 1)
        & (np.hypot(xx - 204, yy - 134) > 9)
        & ~((xx >= 202) & (xx <= 204) & (yy < 128))
        & ~((xx >= 195) & (xx <= 197) & (yy > 134))
        & ~((xx >= 211) & (xx <= 213) & (yy > 130)),
    ),
    ((275.5, 103), 15.4, 4, 28, -1, ((78, 52, 40), (128, 90, 58), (164, 120, 74)), (xx > bell_r + 1) & (xx < 294)),
    ((242, 166), 20.4, 4, 36, -1, ((74, 48, 38), (116, 78, 52), (148, 104, 66)), yy > 161),
    (
        (280, 151),
        26.4,
        6,
        42,
        1,
        ((70, 46, 38), (108, 74, 50), (138, 98, 62)),
        (yy > 161) & ~((xx >= 290) & (xx <= 292)) & ~((yy > 175) & (xx > 284)) & (np.hypot(xx - 242, yy - 166) > 23) & (xx < 304),
    ),
]


def spokes(cx, cy, s_, turn, wide):
    d, a = np.hypot(xx - cx, yy - cy), np.arctan2(yy - cy, xx - cx) - turn
    a = (a + np.pi / s_) % (2 * np.pi / s_) - np.pi / s_
    return (np.abs(d * np.sin(a)) < wide) & (d * np.cos(a) > 0)


def stands(cx, cy, R, s_, see):
    """The angle the painting's own spokes stand at: where drawn ones cover the most of its brass and the least of its gaps."""
    ring = see & (np.hypot(xx - cx, yy - cy) < R - 4.5) & (np.hypot(xx - cx, yy - cy) > 5)
    turns = np.arange(0, 2 * np.pi / s_, 0.02)
    return max(turns, key=lambda t: (warm[ring & spokes(cx, cy, s_, t, 1.6)].mean() if (ring & spokes(cx, cy, s_, t, 1.6)).any() else 0))


def wheels(k):
    """The painting's four front wheels drawn again: its spoke angles, its widths, its browns. The first frame stands in the room
    from the start, so nothing about them changes when they turn but that they turn."""
    f = np.zeros((270, 480, 4), np.uint8)
    for (cx, cy), R, s_, n_, way, _, see in WHEELS:
        d = np.hypot(xx - cx, yy - cy)
        zone = see & (d <= R + 2.2)
        own = TL[zone & warm & (d > R - 4)]
        own = own[np.argsort(own.sum(1))]
        sh, md, hi = (own[int(len(own) * q)] for q in (0.2, 0.55, 0.88))
        wall = zone & (TL[..., 2] > TL[..., 0] - 4) & ~dark & ~ndimage.binary_dilation(warm | dark, np.ones((3, 3)))
        idx = ndimage.distance_transform_edt(~wall, return_distances=False, return_indices=True)
        f[zone, :3] = TL[idx[0][zone], idx[1][zone]]  # through the spokes: the wall, and none of the wheel that stood there
        f[zone, 3] = 255
        turn = stands(cx, cy, R, s_, see) + way * k * 2 * np.pi / s_ / 8
        a = np.arctan2(yy - cy, xx - cx) - turn
        rim = (d > R - 2.6) & (d <= R + 0.2)
        teeth = (d > R) & (d <= R + 1.6) & (np.cos(a * n_) > 0.1)
        g = (spokes(cx, cy, s_, turn, 1.45) & (d < R - 1)) | rim | teeth | (d < 3.4)
        out = zone & ~g & ndimage.binary_dilation(g, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        f[out, :3] = (18, 12, 24)
        lit = ((xx - cx) + (yy - cy)) / R  # the light comes from up and to the left, whatever has turned under it
        edge = spokes(cx, cy, s_, turn, 1.45) & ~spokes(cx + 1, cy + 1, s_, turn, 1.45)
        col = np.where((lit < -0.55)[..., None] | (edge & (d < R - 3))[..., None], hi, np.where((lit < 1.0)[..., None], md, sh))
        col = np.where((rim & (d < R - 1.5))[..., None], np.minimum(col, md), col)
        f[zone & g, :3] = col[zone & g]
        f[zone & (d < 4.2), :3] = TL[zone & (d < 4.2)]  # its own axle
    return f[Y0:Y1, X0:X1]


put('works_wheels', [wheels(k) for k in range(8)], X0, Y0, 9)

# ── the loft: the beam before and after ──────────────────────────────────────────────────────────────────────────────
L = low('loft')
bx0, by0, bx1, by1 = 266, 196, 418, 226
reg = L[by0:by1, bx0:bx1].astype(int)
grey = (abs(reg[..., 0] - reg[..., 1]) < 34) & (abs(reg[..., 1] - reg[..., 2]) < 40) & (reg.sum(2) > 210)
grey[:, 148:] = False
grey = ndimage.binary_closing(grey, iterations=2)
lab, n = ndimage.label(grey)
sz = ndimage.sum(grey, lab, range(1, n + 1))
beam = lab == int(np.argmax(sz)) + 1
beam = ndimage.binary_dilation(ndimage.binary_fill_holes(beam), iterations=1)
bm = blank(bx1 - bx0, by1 - by0)
bm[beam, :3] = L[by0:by1, bx0:bx1][beam]
bm[beam, 3] = 255
# what drops is only what is missing: the middle of it, torn at both ends
mid_b = bm[:, 62:120].copy()
_r = np.random.default_rng(4)
for y in range(mid_b.shape[0]):
    a_, b_ = 6 + int(abs((y * 5) % 9 - 4)), 6 + int(abs((y * 7 + 3) % 9 - 4))
    for x in range(58):
        if x < a_ or x >= 58 - b_:
            mid_b[y, x, 3] = 0
        elif (x < a_ + 5 or x >= 58 - b_ - 5) and mid_b[y, x, 3]:
            mid_b[y, x, :3] = ((232, 196, 150), (196, 150, 108))[int(_r.integers(0, 2))]
put('beam_piece', mid_b, bx0 + 62, by0)
LB = np.array(P.fit(P.read(P.load('backgrounds/raw/loft_beam.png'))[0], (480, 270)))[
    ..., :3
]  # the loft once it has snapped: only where the beam was
gx0, gy0, gx1, gy1 = 260, 186, 440, 232
A_, B_ = L[gy0:gy1, gx0:gx1].astype(int), LB[gy0:gy1, gx0:gx1].astype(int)
ch = np.abs(A_ - B_).sum(2) > 46
full = np.zeros(ch.shape, bool)
full[by0 - gy0 : by1 - gy0, bx0 - gx0 : bx1 - gx0] = beam
full = ndimage.binary_dilation(full, iterations=3) | ndimage.binary_opening(ch, iterations=1)
full[:, 156:] &= ch[:, 156:]
full = ndimage.binary_closing(full, iterations=2)
gone = np.dstack([B_.astype(np.uint8), np.where(full, 255, 0).astype(np.uint8)])
put('beam_gone', gone, gx0, gy0)

# ── the churchyard: a century of moss off ────────────────────────────────────────────────────────────────────────────
C = low('church')
CC = np.array(P.fit(P.read(P.load('backgrounds/raw/church_clean.png'))[0], (480, 270)))[..., :3]
x0, y0, x1, y1 = 204, 112, 288, 206  # the same stone drawn clean, blank: lettered here
A_, B_ = C[y0:y1, x0:x1].astype(int), CC[y0:y1, x0:x1].astype(int)
ch = np.abs(A_ - B_).sum(2) > 40
ch = ndimage.binary_closing(ndimage.binary_opening(ch), iterations=3)
lab, n = ndimage.label(ch)
z = ndimage.sum(ch, lab, range(1, n + 1))
ch = ndimage.binary_dilation(ndimage.binary_fill_holes(lab == int(np.argmax(z)) + 1), iterations=1)
im = Image.fromarray(CC[y0:y1, x0:x1].copy())
mid_ = 247 - x0
for t, y in (('ABSALOM', 30), ('QUILL', 40), ('SEXTON', 53), ('HE RANG', 65), ('TRUE', 74)):
    pixfont.draw(im, (mid_ + 1, y + 1), t, fill=(188, 180, 166), anchor='mm')
    pixfont.draw(im, (mid_, y), t, fill=(66, 58, 70), anchor='mm')
face = np.array(im)
r = np.random.default_rng(5)
ink = np.argwhere(np.abs(face.astype(int) - (66, 58, 70)).sum(2) == 0)
for q, p in ink[r.permutation(len(ink))[:9]]:
    face[q, p] = [(74, 100, 52), (58, 82, 48)][(q + p) % 2]  # a century of it, still in the letters
put('stone_clean', np.dstack([face, np.where(ch, 255, 0).astype(np.uint8)]), x0, y0)
# half done: a ragged patch scrubbed through the moss, wetter and darker at its edge, runs of wet sand below it
yy_, xx_ = np.mgrid[0 : y1 - y0, 0 : x1 - x0]
wob = 3.2 * np.sin(xx_ * 0.55 + yy_ * 0.3) + 2.4 * np.sin(yy_ * 0.8 - xx_ * 0.23) + r.normal(0, 0.9, xx_.shape)
dist = np.hypot((xx_ - mid_ + 2) / 1.0, (yy_ - 42) / 1.45) + wob * 0.8
rub = (dist < 19) & ch
edge_ = rub & (dist > 16.5)
hf = np.dstack([np.where(rub[..., None], face, C[y0:y1, x0:x1]), np.where(rub, 255, 0).astype(np.uint8)])
hf[edge_, :3] = (hf[edge_, :3] * 0.74).astype(np.uint8)
for p in (mid_ - 12, mid_ - 3, mid_ + 5, mid_ + 11):
    q0 = int(np.nonzero(rub[:, p])[0].max())
    [dot(hf, p, q, (214, 192, 146) if q % 3 else (170, 146, 104)) for q in range(q0, min(q0 + 5 + p % 5, y1 - y0 - 8))]
put('stone_half', hf, x0, y0)

# ── the witch's garden ───────────────────────────────────────────────────────────────────────────────────────────────
G = low('garden')


def lettered(x, y, w, h, t):
    p = Image.fromarray(patch('garden', x, y, x + w, y + h))
    d = np.array(p)
    for q in range(2, h - 2):
        if q % 3 != 1:
            for u in range(2, w - 3, 1):
                if (u * 5 + q * 3) % 7 not in (0, 3):
                    d[q, u, :3] = (72, 40, 38)
    return d


dx0, dy0, dx1, dy1 = 354, 112, 395, 193
op = patch('garden', dx0, dy0, dx1, dy1)
door = op.copy()
purple = (op[..., 0].astype(int) > op[..., 1].astype(int) + 26) & (op[..., 2].astype(int) > op[..., 1].astype(int) + 14)
purple = ndimage.binary_fill_holes(ndimage.binary_closing(purple, iterations=2))
lab, n = ndimage.label(purple)
sz = ndimage.sum(purple, lab, range(1, n + 1))
purple = lab == int(np.argmax(sz)) + 1
R = np.array(Image.open('backgrounds/source/parlour_bare.png').convert('RGB'))[:270, :480].copy()  # the chair with nothing thrown on it
inside = R[84 : 84 + 2 * (dy1 - dy0) : 2, 330 : 330 + 2 * (dx1 - dx0) : 2].astype(float)
inside = np.clip(
    inside * [0.92, 0.72, 0.66] + np.array([26, 11, 0]) * np.linspace(0.4, 1.4, dy1 - dy0)[:, None, None], 0, 255
)  # her empty chair in the firelight
inside = inside.astype(np.uint8)
xs = np.nonzero(purple.any(0))[0]
a, b = xs.min(), xs.max()
lw = max(8, (b - a) // 4)
for y in range(op.shape[0]):
    for x in range(op.shape[1]):
        if purple[y, x]:
            door[y, x, :3] = inside[y, x] if x > a + lw else op[y, min(b, a + (x - a) * 4), :3] * 0.8
            if x == a + lw:
                door[y, x, :3] = OUT
put('door_open', door, dx0, dy0)
sp = blank(92, 20)
r = np.random.default_rng(21)
for _ in range(230):
    x, y = int(np.clip(r.normal(46, 21), 2, 89)), int(np.clip(r.normal(10, 4.2), 1, 18))
    dot(sp, x, y, (255, 246, 214) if r.random() < 0.6 else (238, 200, 118))
    dot(sp, x, y + 1, (108, 78, 60), 255) if r.random() < 0.5 else None
put('seeds_spilled', sp, 140, 220)
bl = patch('garden', 120, 60, 146, 140)
hw = bl.copy()


def bellmask():
    q = G[70:134, 121:145].astype(int)
    m = (q[..., 0] > 105) & (q[..., 0] > q[..., 2] + 45) & (q[..., 1] < q[..., 0] - 12) | (q.sum(2) < 130)
    lab, n = ndimage.label(ndimage.binary_closing(m, iterations=1))
    s = ndimage.sum(m, lab, range(1, n + 1))
    return lab == int(np.argmax(s)) + 1


bmk = bellmask()
f0 = blank(40, 74)
f0[2:66, 8:32][bmk] = np.dstack([G[70:134, 121:145], np.full((64, 24), 255, np.uint8)])[bmk]
back = blank(40, 74)
reg = np.dstack([G[68:142, 113:153], np.full((74, 40), 255, np.uint8)])
mm = np.zeros((74, 40), bool)
mm[2:66, 8:32] = ndimage.binary_dilation(bmk, iterations=1)
for y in range(74):
    clear = np.nonzero(~mm[y])[0]
    for x in np.nonzero(mm[y])[0]:
        back[y, x] = reg[y, clear[np.argmin(abs(clear - x - 4))]]


def swing(k):
    f = back.copy()
    for y, x in zip(*np.nonzero(f0[..., 3])):
        x2 = x + int(round((y - 4) / 60 * k))
        dot(f, min(39, max(0, x2)), y, f0[y, x])
    return f


f0 = np.concatenate([f0[:44], f0[38:44], f0[44:68]])  # six cells more rope, so its knot is in his fist and not over it


def pulled(k):
    """The bell thrown over by the rope he has hold of: the knot stays where his hand is."""
    f = back.copy()
    for y, x in zip(*np.nonzero(f0[..., 3])):
        lean = (y - 4) / 60 * k if y < 36 else (32 / 60 * k) * max(0, 70 - y) / 34
        dot(f, min(39, max(0, x + int(round(lean)))), y, f0[y, x])
    return f


put('bell_rest', swing(0), 113, 68)
put('bell_swing', [swing(-7), swing(0), swing(7), swing(0)], 113, 68, 7)
put('bell_pull', [pulled(-7), pulled(0), pulled(7), pulled(0)], 113, 68, 7)
root = icon('mandrake', 26)
put('source/mandrake_up', root, 196, 162)

# ── the parlour ──────────────────────────────────────────────────────────────────────────────────────────────────────
DG = {
    'o': (52, 70, 64),
    'e': (150, 176, 152),
    'g': (122, 144, 128),
    'd': (98, 118, 110),
    'h': (242, 248, 222),
    'w': (240, 192, 100),
    'c': (188, 204, 178),
}


def dome(lit, spark):
    """The bell jar, in the drawing's own glass (sprites/raw/tick_c.png): sage with a dark edge, a broad light down its left
    shoulder, the fire's gold low on its right, a round knob, a walnut foot."""
    f = blank(26, 34)
    cx, top = 12.5, 14
    for y in range(3, 30):
        for x in range(26):
            q = abs(x - cx) / 10.8 if y >= top else math.hypot((x - cx) / 10.8, (y - top) / 11.2)
            if q > 1:
                continue
            q2 = abs(x - cx) / 9.8 if y >= top else math.hypot((x - cx) / 9.8, (y - top) / 10.2)
            q3 = abs(x - cx) / 8.6 if y >= top else math.hypot((x - cx) / 8.6, (y - top) / 9)
            c = np.array(DG['o'] if q2 > 1 else DG['e'] if q3 > 1 and x < cx else DG['d'] if q3 > 1 else DG['g'], float)
            if lit and q3 <= 1:
                r_ = math.hypot(x - cx, y - spark[1])
                c = np.array((232, 206, 122) if r_ < 7 else (190, 184, 122) if r_ < 10 or (r_ < 12 and (x + y) % 2) else DG['g'], float)
            f[y, x] = (*c.astype(int), 255)
    shine(f)
    for x in range(3, 23):
        dot(f, x, 29, DG['o'])
    for y in range(29, 34):
        for x in range(1, 25):
            dot(
                f, x, y, (150, 96, 62) if y == 29 and 2 < x < 14 else (112, 66, 46) if y < 32 else (76, 44, 40) if y == 32 else (46, 26, 32)
            )
    for y, row in enumerate(('.oooo.', 'ohhceo', 'ohceeo', '.oeeo.')):
        for x, c in enumerate(row):
            if c != '.':
                dot(f, 10 + x, y, DG[c])
    return f


def shine(f):
    for y in range(8, 25):
        dot(f, 4 if y > 10 else 5 if y > 8 else 6, y, DG['h'])
        dot(f, 5 if y > 10 else 6 if y > 8 else 7, y, DG['h']) if y < 21 else None
    for x, y in ((8, 6), (7, 7)):
        dot(f, x, y, DG['h'])
    for y in range(20, 28):
        dot(f, 21, y, DG['w'])


MT = 108  # the mantel's top row


def hard(f):
    """Glass in whole pixels: what was half see-through becomes a dither, never a soft edge."""
    f = f.copy()
    a = f[..., 3]
    yy, xx = np.mgrid[0 : a.shape[0], 0 : a.shape[1]]
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])[yy % 4, xx % 4] / 16
    f[..., 3] = np.where((a == 255) | ((a > 0) & (a / 255 > b)), 255, 0)
    return f


_dome = dome


def dome(*a):
    return hard(_dome(*a))


def jarful(k, dx, dy):
    """The Tick under glass: the lit dome, then him, clipped to the inside of it, the light down the glass over him."""
    f = dome(True, (12 + dx, 17 + dy))
    stamp(f, tick_at(k), 13 - TW // 2 + dx, 5 + dy, lambda x, y: 4 < y < 29 and abs(x - 12.5) < 9.6)
    shine(f)
    return f


BASE_ROWS = 5


def tilted(k):
    """The dome tipped up off its base by the near edge, him already half out of the gap, the roar coming out round him in
    stepped rays of the evening's own gold."""
    d = _dome(True, (12, 22))
    body = d.copy()
    body[29:] = 0
    W, H = 50, 46
    f = blank(W, H)
    a = math.radians(18)
    px, py = 23, 29
    ox, oy = 38, 41  # hinged on its right foot
    for y in range(6, oy):
        for x in range(0, 40):
            t = math.atan2(oy - y, 38 - x)
            q = math.hypot(oy - y, 38 - x)
            far = 34 + 4 * math.sin(t * 19 + k * 2.1)
            if 0.02 < t < 0.62 and q < far:
                ray_ = math.sin(t * 26 + k * 2.1)
                c = (255, 252, 214) if q < 15 or ray_ > 0.55 else (255, 226, 126) if ray_ > -0.3 else (244, 178, 76)
                if q < far - 6 - 3 * math.sin(t * 40 + k):
                    f[y, x] = (*c, 255)
    dm = blank(W, H)
    for y in range(H):
        for x in range(W):
            u, v = x - ox, y - oy
            sx = round(px + u * math.cos(a) + v * math.sin(a))
            sy = round(py - u * math.sin(a) + v * math.cos(a))
            if 0 <= sx < 26 and 0 <= sy < 29 and body[sy, sx, 3]:
                dm[y, x] = body[sy, sx]
    stamp(f, hard(dm), 0, 0)
    stamp(f, tick_at((1, 2, 3)[k]), 14 - TW // 2, 41 - 25, lambda x, y: y < 41)
    f[41:46, 15:41] = 0
    f[41:45, 15:41] = d[29:33]
    return f


put('bell_jar', [jarful(0, 0, 1), jarful(1, -1, 0), jarful(2, 1, 1), jarful(3, 0, 0)], 176, MT - 33, 9)
put('bell_jar_tilt', [tilted(k) for k in range(3)], 176 - 15, MT - 33 - 12, 10)
em = dome(False, (0, 0))
aside = blank(66, 134)
aside[29:33, 0:26] = em[29:33]
gl = em.copy()
gl[29:] = 0
stamp(aside, gl, 37, 134 - 30)  # its base bare on the mantel, the glass set down on the hearth's end
clear = dome(False, (0, 0))  # with nobody in it you can see through it: the boards behind, tinted
_room = low('parlour')[MT - 33 : MT - 33 + clear.shape[0], 176 : 176 + clear.shape[1], :3].astype(float)
_g = (np.abs(clear[..., :3].astype(int) - np.array(DG['g'])).sum(2) < 20) & (clear[..., 3] > 0)
clear[_g, :3] = (_room[_g] * 0.62 + np.array(DG['g']) * 0.38).astype(np.uint8)
put('bell_jar_empty', clear, 176, MT - 33)
fire = low('parlour')[134:196, 146:200]
ff = []


def flames(k):
    """The painted fire breathes: its bright cells sway a pixel and lick up, row by row."""
    f = np.dstack([fire, np.zeros(fire.shape[:2], np.uint8)])
    hot = (fire[..., 0].astype(int) > 225) & (fire[..., 1].astype(int) > 110)
    hot = ndimage.binary_dilation(hot)
    hot[:, 45:] = False
    out = blank(54, 62)  # not the lit bricks at its side
    for y in range(62):
        s = int(round(math.sin(y * 0.55 + k * 1.57) * (1 - y / 62) * 2.4))
        u = 1 if (y // 6 + k) % 3 == 0 else 0
        for x in range(54):
            if hot[y, x]:
                sx, sy = min(53, max(0, x - s)), min(61, y + u)
                out[y, x] = (*fire[sy, sx], 255)
    return out


put('fire', [flames(k) for k in range(4)], 146, 134, 7)
SPRIG = ('..m..m....', '.mgm.gm.m.', 'gggggggggm', '.gsssssg..', '..g.g.g...')


def sprig(f, x, y):
    for q, row in enumerate(SPRIG):
        for p, c in enumerate(row):
            if c != '.':
                dot(f, x + p, y + q, {'m': (190, 160, 226), 'g': (122, 172, 128), 's': (62, 104, 84)}[c])


_c = json.load(open('sprites/sootkin.json'))
_s = np.array(Image.open('sprites/sootkin.png').convert('RGBA'))
_w, _h = _c['frame_width'], _c['frame_height']
for k in range(3, _c['columns']):  # over he goes, with the sprig by his paws
    g_ = _s[:_h, k * _w : (k + 1) * _w]
    sprig(g_, 1, _h - 6)
S.save(_s, 'sprites/sootkin.png')


def bubble(k):
    f = blank(44, 12)
    for i, (x, y) in enumerate(((8, 6), (19, 4), (30, 7), (25, 8), (13, 8), (36, 5))):
        p = (k + i * 2) % 6
        if p < 3:
            c = (206, 255, 214) if p else (150, 232, 170)
            for a in range(8):
                dot(f, int(x + math.cos(a * 0.785) * (p * 0.8 + 0.6)), int(y + math.sin(a * 0.785) * (p * 0.5 + 0.4)), c)
    return f


put('cauldron_bubbles', [bubble(k) for k in range(6)], 271, 145, 4)


# ── curse light and feathers ─────────────────────────────────────────────────────────────────────────────────────────
def bolt(k):
    f = blank(34, 14)
    y = 7
    for x in range(34):
        y2 = 7 + int(round(math.sin(x * 0.9 + k * 2.1) * 2.6 * math.sin(math.pi * x / 34)))
        for d, c in ((0, (238, 255, 214)), (1, (120, 236, 92)), (-1, (120, 236, 92)), (2, (44, 150, 62)), (-2, (44, 150, 62))):
            dot(f, x, y2 + d, c)
    return f


CORE, GLOW, EDGE = (244, 255, 226), (132, 240, 100), (40, 142, 62)


def arc(f, a, b, k, thick=1, part=1.0):
    """The curse from point a to point b, one crooked line of light, `part` of the way there; both its ends stay put."""
    n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1])))
    r = np.random.default_rng(40 + k)
    kn = [0] + [int(r.integers(-6, 7)) for _ in range(6)] + [0]
    pts = []
    for i in range(int(n * part) + 1):
        t = i / n
        u = t * 7
        j = min(6, int(u))
        pts.append((round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t + kn[j] + (kn[j + 1] - kn[j]) * (u - j))))
    for w_, c in ((thick + 1, EDGE), (thick, GLOW), (max(0, thick - 1), CORE)):
        for (x0_, y0_), (x1_, y1_) in zip(pts, pts[1:] + pts[-1:]):
            for y in range(min(y0_, y1_), max(y0_, y1_) + 1):
                for d in range(-w_, w_ + 1):
                    dot(f, x0_, y + d, c)
    return pts[-1]


def splash(f, x, y, R_, k):
    """Where it strikes: a star of light with ragged rays and drops thrown off it."""
    for q in range(y - R_, y + R_ + 1):
        for p in range(x - R_, x + R_ + 1):
            d = math.hypot(p - x, q - y)
            a_ = math.atan2(q - y, p - x)
            ray_ = R_ * (0.42 + 0.55 * abs(math.sin(a_ * 3.5 + k * 0.9)) ** 2)
            if d <= ray_:
                dot(f, p, q, CORE if d < ray_ * 0.5 else GLOW if d < ray_ * 0.82 else EDGE)
    r = np.random.default_rng(9 + k)
    for _ in range(9):
        a_ = r.random() * 6.28
        d = R_ * (0.9 + r.random() * 0.5)
        dot(f, int(x + d * math.cos(a_)), int(y + d * math.sin(a_)), GLOW)
        dot(f, int(x + d * math.cos(a_)), int(y + d * math.sin(a_)) + 1, EDGE)


def joined(name, a, b, thick=1, hit=9, fps=10):
    """In the room's own place: out of a, all the way to b, and twice more striking it."""
    pad = 18
    x0_, y0_ = min(a[0], b[0]) - pad, min(a[1], b[1]) - pad
    W, H = abs(a[0] - b[0]) + 2 * pad, abs(a[1] - b[1]) + 2 * pad
    A, B = (a[0] - x0_, a[1] - y0_), (b[0] - x0_, b[1] - y0_)
    fr = []
    for k, part in enumerate((0.5, 1, 1, 1)):
        f = blank(W, H)
        arc(f, A, B, k, thick, part)
        (k > 0) and splash(f, *B, hit + (k == 2) * 3 - (k == 3) * 2, k)
        (k == 0) and splash(f, *A, 6, k)
        fr.append(f)
    put(name, fr, x0_, y0_, fps)


_w = json.load(open('sprites/witch_cast.json'))
_i = np.array(Image.open('sprites/witch_cast.png').convert('RGBA'))[:, _w['frame_width'] : 2 * _w['frame_width']]
_y, _x = np.nonzero(_i[..., 3])
_k = np.argmax(_x)
NEEDLE = (
    196 - _w['frame_width'] // 2 + int(_x.max()),
    232 - _w['frame_height'] + int(np.median(_y[_x == _x.max()])),
)  # her needle's point as she casts from (196, 232)
PAN_AT, HER_NOSE = (327, 154), (196 - _w['frame_width'] // 2 + 62, 232 - _w['frame_height'] + 17)
joined('curse_join', NEEDLE, PAN_AT)
joined('curse_back', PAN_AT, HER_NOSE, 2, 12)
joined('curse_hit', NEEDLE, (334, 176), 1, 11)
# the same for Garden Variety, thrown the other way: from her at (258, 232) to his chest as he starts up at (152, 222)
_v = json.load(open('sprites/witch_cast_l.json'))
_i = np.array(Image.open('sprites/witch_cast_l.png').convert('RGBA'))[:, _v['frame_width'] :]
_y, _x = np.nonzero(_i[..., 3])
NEEDLE_L = (258 - _v['frame_width'] // 2 + int(_x.min()), 232 - _v['frame_height'] + int(np.median(_y[_x == _x.min()])))
joined('curse_hit_l', NEEDLE_L, (157, 170), 1, 11)
print('the curse, leftward:', NEEDLE_L)
print('the curse:', NEEDLE, '->', PAN_AT, '->', HER_NOSE)


# where it meets the rim of a sleeping tinker's pan: a white-hot point, a star, and a ring going out
_rs = []
for k in range(4):
    f = blank(34, 34)
    yy, xx = np.mgrid[0:34, 0:34]
    d_ = np.hypot(xx - 16.5, yy - 16.5)
    if k:
        f[(abs(d_ - (3 + k * 4)) < 0.9) & ((xx + yy) % (1 if k == 1 else 2) == 0)] = (*GLOW, 255)
    for q in range((9, 11, 6, 0)[k]):
        for x, y in (
            (q, 0),
            (-q, 0),
            (0, q),
            (0, -q),
            (q * 2 // 3, q * 2 // 3),
            (-q * 2 // 3, -q * 2 // 3),
            (q * 2 // 3, -q * 2 // 3),
            (-q * 2 // 3, q * 2 // 3),
        ):
            dot(f, 16 + x, 16 + y, (255, 255, 236) if q < 5 else (196, 255, 150))
    if k < 2:
        f[d_ < 3.6 - k] = (255, 255, 244, 255)
    _rs.append(f)
put('rim_spark', _rs, 108 - 17, 203 - 17, 9)


def thread(k, core=CORE):
    """The spell's green thread: three pixels thick, its middle lit, its hooked end at the left."""
    f = blank(60, 22)
    for w_, c in ((2, EDGE), (1, GLOW), (0, core)):
        for x in range(60):
            y = 11 + math.sin(x * 0.22 + k * 1.3) * 5 * x / 60
            y2 = 11 + math.sin((x + 1) * 0.22 + k * 1.3) * 5 * (x + 1) / 60
            for q in range(int(min(y, y2)), int(max(y, y2)) + 1):
                for d in range(-w_, w_ + 1):
                    dot(f, x, q + d, c) if w_ < 2 or (x + k) % 5 else None
    for x, y in ((0, 12), (0, 13), (0, 14), (1, 15), (2, 16), (3, 16), (4, 15), (4, 14)):
        dot(f, x, y + 1, EDGE)
        dot(f, x, y, core)
    return f


put('green_thread', [thread(k) for k in range(4)], 0, 0, 9)
MID = (84, 196, 78)  # over the cream dial a pale middle is lost
put('theft_thread', [thread(k, MID) for k in range(4)], 0, 0, 9)
put('thread_up', [np.transpose(thread(k), (1, 0, 2)) for k in range(4)], 0, 0, 9)


def stolen(k):
    """The Tick on the end of it: hooked by the curl of his head, kicking all the way."""
    T = np.array(Image.open('sprites/source/tick_hook.png').convert('RGBA'))[:, k * 30 : (k + 1) * 30]
    f = blank(96, 40)
    s = (0, 1, 0, -1)[k]
    g = thread(k, MID)
    stamp(f, g, 26, 1 + s)
    stamp(f, T, 11, 12 + s)
    for y in range(9, 15):
        dot(f, 26, y + s, MID)
        dot(f, 25, y + s, GLOW)
        dot(f, 27, y + s, GLOW)
    return f


put('tick_stolen', [stolen(k) for k in range(4)], 0, 0, 8)


def boot(kind, flip=False, slump=0):
    """One lost boot, side on, cut from Jory's own standing drawing and dyed: brown and cracked, a lady's black one, a
    child's red one (cut down), a green one gone to moss. slump: its empty top leans over by that many cells."""
    m = json.load(open('sprites/jory.json'))['idle']
    w, h = m['frame_width'], m['frame_height']
    f = np.array(Image.open(m['file']).convert('RGBA'))[h + 73 : h + 90, 14:33].copy()
    if kind == 'red':
        f = f[5:]
    a = f[..., 3] > 0
    r = f[..., :3].astype(float).sum(2) / 3
    dark, mid, lit = {
        'brown': ((44, 26, 34), (112, 70, 50), (170, 118, 78)),
        'black': ((24, 20, 34), (62, 58, 82), (128, 124, 150)),
        'red': ((58, 16, 30), (150, 44, 46), (214, 100, 80)),
        'moss': ((28, 36, 34), (76, 98, 58), (132, 152, 82)),
    }[kind]
    lo, hi = np.percentile(r[a], (8, 94))
    t = np.clip((r - lo) / (hi - lo), 0, 1)
    step = np.digitize(t, (0.22, 0.42, 0.62, 0.84))
    ramp = [
        dark,
        tuple(int(p * 0.5 + q * 0.5) for p, q in zip(dark, mid)),
        mid,
        tuple(int(p * 0.55 + q * 0.45) for p, q in zip(mid, lit)),
        lit,
    ]
    for n_, c in enumerate(ramp):
        f[a & (step == n_), :3] = c
    f = np.pad(f, ((1, 0), (3, 3), (0, 0)))
    top = np.nonzero(f[1, :, 3])[0]
    f[0, top.min() + 1 : top.max()] = (*lit, 255)  # the worn edge of the opening, and the dark in it
    f[1, top.min() + 1 : top.max()] = (18, 14, 26, 255)
    for y in range(0, 5):
        f[y] = np.roll(f[y], -((5 - y) * slump) // 4, axis=0)
    ys, xs = np.nonzero(f[..., 3])
    f = f[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    return f[:, ::-1] if flip else f


put('boot_tossed', boot('brown', slump=1), 0, 0)
bt = blank(60, 22)
for kind, x, y, fl, sl in (('moss', 15, 0, True, 1), ('black', 0, 3, False, 0), ('brown', 42, 2, True, 2), ('red', 29, 9, False, 0)):
    stamp(bt, boot(kind, fl, sl), x, y)
bt[bt[..., 3] > 0, :3] = (bt[bt[..., 3] > 0, :3] * 0.86).astype(np.uint8)  # in the tunnel's shade
put('boots_tunnel', bt, 125, 148)

# ── the window: her knitting by the fire, and the chair empty ─────────────────────────────────────────────────────────
os.makedirs('closeups', exist_ok=True)


def glass(raw_):
    w_ = np.array(P.fit(P.read(P.load(f'closeups/raw/{raw_}.png'))[0], (480, 270)))[..., :3]
    return np.dstack([w_, np.full((270, 480), 255, np.uint8)])[0:268, 72:408].copy()


for n_, raw_ in (
    ('window_knitting', 'window_clean_her'),
    ('window_empty', 'window_clean'),
    ('window_cat', 'window_clean'),
    ('window_after', 'window_clean'),
):
    w_ = glass(raw_)
    if n_ in ('window_cat', 'window_after'):  # the cat over on his back, and the dome beside him with nobody in it
        o_ = glass('window_after')
        w_[84:128, 42:162] = o_[84:128, 42:162]
        w_[66:84, 96:162] = o_[66:84, 96:162]
    if n_ != 'window_after':
        stamp(w_, tick_at(1)[:19], 134 - TW // 2, 79, lambda x, y: 124 < x < 146)  # the glow in her jar is the Tick
    P.save(w_, f'closeups/{n_}.png')
P.save(glass('church_glass'), 'closeups/church_glass.png')  # Saint Somebody, and the donkey
# ── close-ups, lettered on the grid ──────────────────────────────────────────────────────────────────────────────────
os.makedirs('closeups', exist_ok=True)


def plaque(name, lines_, wood=((150, 104, 66), (126, 84, 56), (92, 58, 46)), ink=(48, 26, 32), scale=2, post=True):
    W = max(pixfont.size(t, scale)[0] for t in lines_) + 44
    H = len(lines_) * 11 * scale + 30
    W += W % 2
    f = blank(W, H)
    r = np.random.default_rng(len(name))
    for y in range(H):
        for x in range(W):
            e = x < 2 or y < 2 or x >= W - 2 or y >= H - 2
            g = (y * 3 + int(2.2 * math.sin(x * 0.05 + y))) % 7
            f[y, x] = (*(OUT if e else wood[0] if g > 2 else wood[1] if g else wood[2]), 255)
    for x, y in ((7, 7), (W - 9, 7), (7, H - 9), (W - 9, H - 9)):
        for a in range(3):
            for b in range(3):
                dot(f, x + a, y + b, (196, 190, 196) if a + b < 2 else (92, 86, 100))
    im = Image.fromarray(f)
    for i, t in enumerate(lines_):
        pixfont.draw(im, (W // 2 + 1, 15 + i * 11 * scale + 8), t, fill=(196, 150, 100), scale=scale, anchor='mm')
        pixfont.draw(im, (W // 2, 15 + i * 11 * scale + 7), t, fill=ink, scale=scale, anchor='mm')
    P.save(np.array(im), f'closeups/{name}.png')


def hung_board(name, lines_):
    """The cider stall's own sign, close to: two planks on a rope, honey going to moss at the foot, chipped where the cart
    has caught it, lettered with a brush, and her mug and a twist of cloves painted either side of the last word."""
    W, H, T = 226, 112, 24
    f = blank(W, H)
    r = np.random.default_rng(11)
    chip = lambda n, amp: np.repeat(r.integers(0, amp + 1, n // 9 + 2), 9)[:n]
    top, bot = T + chip(W, 2) + (np.arange(W) < 60), H - 4 - chip(W, 2) - (np.arange(W) > 120) * 2
    lft, rgt = 4 + chip(H, 1) + (np.arange(H) > 70), W - 5 - chip(H, 1) - (np.arange(H) < 60) * 2
    HONEY, MOSS = np.array((158, 108, 68)), np.array((122, 112, 82))
    streaks = [(int(r.integers(8, W - 40)), int(r.integers(T + 6, H - 8)), int(r.integers(10, 38))) for _ in range(46)]
    seam = T + 42
    for y in range(T, H):
        for x in range(4, W - 4):
            if not (top[x] <= y <= bot[x] and lft[y] <= x <= rgt[y]):
                continue
            t = (y - T) / (H - T) + 0.05 * math.sin(x * 0.045)
            step = 0 if t < 0.36 else 0.34 if t < 0.55 else 0.67 if t < 0.78 else 1  # in four flat steps, as the room's is
            c = HONEY * (1 - step) + MOSS * step
            if y in (top[x], bot[x]) or x in (lft[y], rgt[y]):
                c = np.array(OUT)
            elif y <= top[x] + 2 or x <= lft[y] + 2:
                c = np.array((214, 164, 122)) if y < 70 else np.array((172, 146, 112))
            elif y >= bot[x] - 2 or x >= rgt[y] - 1:
                c = c * 0.72
            elif abs(y - seam) < 1:
                c = np.array((70, 42, 40))
            elif y == seam + 1:
                c = c * 1.14
            f[y, x] = (*np.clip(c, 0, 255).astype(np.uint8), 255)
    for x0, y, n in streaks:
        for x in range(x0, min(x0 + n, W - 9)):
            if f[y, x, 3] and abs(y - seam) > 2 and x > 9:
                f[y, x, :3] = (f[y, x, :3] * 0.84).astype(np.uint8)
    for kx, ky in ((20, T + 38), (W - 17, T + 16)):  # two knots
        for y in range(-3, 4):
            for x in range(-5, 6):
                q = math.hypot(x / 1.5, y)
                q < 3.4 and dot(f, kx + x, ky + y, (92, 58, 44) if q < 1.4 or q > 2.5 else (134, 88, 58))
    for side in (-1, 1):  # the rope, twisted, over its nail and through a hole at each end
        for k in range(47):
            x, y = W // 2 + side * k, 3 + round(k * 26 / 46)
            for d in range(3):
                dot(f, x, y + d, ((232, 210, 170), (186, 156, 116), (96, 68, 60))[d] if k % 4 else (128, 96, 74))
        for y in range(-2, 4):
            for x in range(-2, 3):
                abs(x) + abs(y) < 4 and dot(f, W // 2 + side * 47 + x, 30 + y, (58, 34, 36))
    for y in range(5):
        for x in range(5):
            abs(x - 2) + abs(y - 2) < 4 and dot(f, W // 2 - 2 + x, 1 + y, (206, 206, 214) if x + y < 3 else (104, 98, 112))
    im = Image.fromarray(f)
    y = T + 20
    for i, (t, sc) in enumerate(lines_):
        for dx, dy, c in ((1, 1, (196, 146, 96)), (0, 0, (62, 26, 34)), (0, -1, (92, 40, 42))) if sc > 1 else ((0, 0, (62, 26, 34)),):
            pixfont.draw(im, (W // 2 + dx, y + dy), t, fill=c, scale=sc, anchor='mm')
        y += 24
    f = np.array(im)
    MUG = (
        '...w..w...',
        '..w..w....',
        '...w..w...',
        '.oooooo...',
        'ocffffco..',
        'obbbbbbooo',
        'obrbbrbo.o',
        'obrbbrbo.o',
        'obrbbrbooo',
        'obbbbbbo..',
        '.oooooo...',
    )
    CLOVE = (  # one, lying at a slant: a nail, and four prongs round its bud
        '.......o.o.',
        '......obobo',
        '.....oobrbo',
        '....obbbbo.',
        '...obbooobo',
        '..obbo...o.',
        '.obbo......',
        'obbo.......',
        '.oo........',
    )
    tone = {'o': (62, 26, 34), 'w': (222, 206, 178), 'c': (210, 160, 96), 'f': (242, 214, 150), 'b': (150, 78, 44), 'r': (196, 112, 60)}
    for art, x0, y0 in ((MUG, W - 58, T + 8), (CLOVE, W - 78, T + 33)):
        for y_, row in enumerate(art):
            for x_, c in enumerate(row):
                if c != '.':
                    for q in range(4):
                        dot(f, x0 + x_ * 2 + q % 2, y0 + y_ * 2 + q // 2, tone[c])
    P.save(f, f'closeups/{name}.png')


hung_board('sign_cloves', [('HOT CIDER', 2), ('CLOVES', 2), ('FOR THE TOOTHACHE', 2)])
plaque('label_mandrake', ['MANDRAKE.', 'DO NOT PULL.', '(YOU KNOW WHY.)'])
plaque('label_catmint', ['CATMINT', '(NOT FOR SOOTKIN)'])
PAPER = ((232, 214, 176), (220, 198, 158), (204, 180, 142))


def tag(name, lines_, scale=2):
    """A luggage tag: clipped corners, an eyelet with its string, brown ink."""
    W = max(pixfont.size(t, scale)[0] for t in lines_) + 64
    W += W % 2
    H, cut = len(lines_) * 11 * scale + 34, 14
    f = blank(W + 26, H + 8)
    r = np.random.default_rng(3)
    for y in range(H):
        for x in range(W):
            if min(x + y, x + H - 1 - y) < cut:
                continue
            e = min(x + y, x + H - 1 - y) < cut + 2 or y < 2 or x >= W - 2 or y >= H - 2 or x < 2
            c = OUT if e else PAPER[2] if y > H - 6 or x > W - 5 else PAPER[1] if r.random() < 0.05 else PAPER[0]
            dot(f, x + 26, y + 6, c)
    cx, cy = 26 + 17, 6 + H // 2
    for y in range(-7, 8):
        for x in range(-7, 8):
            d = math.hypot(x, y)
            if d <= 6.6:
                dot(f, cx + x, cy + y, (150, 60, 46) if d > 4.4 else (112, 40, 38) if d > 3.4 else (30, 20, 30))
    for k in range(44):  # the string, through and away
        x, y = cx - k, cy - int(7 * math.sin(k / 9)) - k // 5
        for q in (0, 1):
            if 0 <= x and 0 <= y + q < f.shape[0]:
                dot(f, x, y + q, (206, 182, 134) if (k + q) % 4 else (140, 108, 74))
    im = Image.fromarray(f)
    for i, t in enumerate(lines_):
        pixfont.draw(im, (26 + W // 2 + 10, 6 + 17 + i * 11 * scale + 7), t, fill=(74, 40, 44), scale=scale, anchor='mm')
    P.save(np.array(im), f'closeups/{name}.png')


tag('label_stillwater', ['STILLWATER.', 'ONE SIP', 'STOPS A BODY.'])
print('wrote the props and close-ups')


# ── the great bell off its nail: cut out of the loft's own painting to swing for the first stroke of seven ─────────────
def great_bell():
    """backgrounds/loft_nobell.webp, the loft with only the wall where it hung, and sprites/great_bell.png, ten places of
    its swing about the pins under the yoke, every cell read straight from the painting."""
    from PIL import ImageDraw

    lo = low('loft')
    edge = [(369, 54), (361, 56), (356, 60), (354, 65), (352, 78), (349, 92), (345, 108), (338, 120), (333, 127), (333, 137), (345, 142)]
    edge += [
        (360, 144),
        (401, 144),
        (415, 142),
        (427, 137),
        (427, 127),
        (421, 118),
        (413, 107),
        (410, 92),
        (408, 74),
        (407, 65),
        (402, 58),
        (394, 54),
    ]
    im = Image.new('1', (480, 270))
    ImageDraw.Draw(im).polygon(edge, fill=1, outline=1)
    m = np.array(im)
    bare = lo.copy()
    r = np.random.default_rng(4)
    for y, x in np.argwhere(ndimage.binary_dilation(m, iterations=1) & (np.mgrid[0:270, 0:480][0] > 53)):
        if 384 <= x <= 402:
            bare[y, x] = lo[147 + y % 9, x]  # the post that runs up behind it
        else:
            bare[y, x] = (61, 57, 95) if x < 384 or r.random() > 0.02 else (50, 46, 84)
    sh = np.zeros((270, 480), bool)
    sh[54:60, 350:410] = True  # the yoke's own shadow on the wall
    dark = sh & ndimage.binary_dilation(m, iterations=1) & ((np.add(*np.mgrid[0:270, 0:480])) % 2 == 0)
    bare[dark] = (38, 34, 66)
    P.save(np.repeat(np.repeat(bare, 4, 0), 4, 1), 'backgrounds/loft_nobell.webp')
    X0, Y0, W, H = 306, 44, 152, 112
    yy, xx = np.mgrid[Y0 : Y0 + H, X0 : X0 + W]
    fr = []
    for deg in (0, 6, 12, 14, 9, -2, -11, -14, -10, 1):
        t = math.radians(deg)
        dx, dy = xx - 381, yy - 50
        sx = np.round(381 + dx * math.cos(t) + dy * math.sin(t)).astype(int).clip(0, 479)
        sy = np.round(50 - dx * math.sin(t) + dy * math.cos(t)).astype(int).clip(0, 269)
        hit = m[sy, sx] & (yy > 53)
        fr.append(np.dstack([lo[sy, sx], np.where(hit, 255, 0).astype(np.uint8)]))
    put('great_bell', fr, X0, Y0, 9)


great_bell()


# ── the balls going round, a second before they stopped ───────────────────────────────────────────────────────────────
def in_the_air():
    """Each ball from its own place to the next, up out of one hand and down into the other; the last frame is the picture."""
    from fair_balls import BALLS

    up = [(152, 188), BALLS[4], BALLS[3], BALLS[0], BALLS[1], BALLS[2], BALLS[5], (330, 188)]
    one = np.array(Image.open('sprites/fair_ball.png').convert('RGBA'))
    X0, Y0, W, H = 140, 70, 204, 124
    fr = []
    for k in range(4):
        t = (k + 1) / 4
        f = blank(W, H)
        for (x0, y0), (x1, y1) in zip(up[:-1], up[1:]):
            if (x1, y1) == up[-1] and t > 0.6:
                continue  # caught
            bow = 5 * math.sin(math.pi * t) if y0 < 125 and y1 < 125 else 0
            stamp(f, one, int(round(x0 + (x1 - x0) * t)) - 9 - X0, int(round(y0 + (y1 - y0) * t - bow)) - 9 - Y0)
        fr.append(f)
    put('fair_balls', fr, X0, Y0, 11)


in_the_air()


# ── a kingdom's evening let out: one stream of it off the shelf, down the breast and into the fire ────────────────────
def evening():
    """Six frames of a gold ribbon in stepped colours: out of the tipped dome's mouth, over the shelf's edge, down into the
    fire, which jumps to meet it. Drawn over the room while `roaring` holds."""
    X0, Y0, W, H = 118, 84, 124, 120
    fr = []
    r = np.random.default_rng(9)
    motes = [(int(r.integers(0, 100)), int(r.integers(-13, 14))) for _ in range(46)]
    for k in range(6):
        f = blank(W, H)
        g = np.zeros((H, W), int)
        yy, xx = np.mgrid[Y0 : Y0 + H, X0 : X0 + W]
        for s in range(0, 101):  # along it: from (183, 100), out over the edge at (174, 112), down to (176, 184)
            t = s / 100
            x = 183 - 11 * math.sin(min(1, t * 3.2) * math.pi / 2) + 3.2 * math.sin(t * 11 - k * 1.05) * t + 4 * t
            y = 99 + 80 * t**1.25  # its foot is in the fire, not on the hearthstone
            w = 4 + 6.5 * min(1, t * 1.6) + 1.2 * math.sin(s * 0.55 - k * 2.1) - 4 * max(0, t - 0.8) / 0.2
            d = np.hypot(xx - x, (yy - y) * 0.9)
            for lvl, part in ((1, 1.0), (2, 0.68), (3, 0.36)):
                g = np.where((d < w * part) & (g < lvl), lvl, g)
        for tone, c in ((1, (232, 148, 44)), (2, (255, 208, 92)), (3, (255, 248, 206))):
            f[g == tone] = (*c, 255)
        for s, off in motes:  # all its ticks, going by
            t = ((s + k * 100 / 6) % 100) / 100
            x, y = int(173 + 4 * t + off * (0.5 + t)) - X0, int(99 + 80 * t**1.25) - Y0
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)) if off % 3 else ((0, 0), (0, 1)):
                if 0 <= x + dx < W and 0 <= y + dy < H:
                    f[y + dy, x + dx] = (*((255, 252, 224) if (s + k) % 2 else (255, 214, 110)), 255)
        foot = lambda x: 187 + int(
            2.4 * math.sin(x * 0.74 + k * 0.6) + 1.8 * math.sin(x * 0.31 + 1.7)
        )  # it burns off the logs, not off a line
        tongues = [(143 + i * 7.4, 20 + 15 * abs(math.sin(i * 1.9 + k * 1.05)) + (13 if i in (3, 4, 5) else 0)) for i in range(1, 8)]
        for x in range(147, 198):  # the fire jumping up round the foot of it
            sway = lambda h: 1.6 * math.sin(h * 0.22 + k * 1.05)
            for h in range(0, 50):
                e = max(((top - h) - abs(x + sway(h) - bx) * (top / 7.5)) / top for bx, top in tongues)
                y = foot(x) - h - Y0
                if e > 0 and 0 <= y < H and 0 <= x - X0 < W and g[y, x - X0] < 2:
                    f[y, x - X0] = (*((255, 250, 214) if e > 0.52 else (255, 214, 96) if e > 0.2 else (242, 146, 50)), 255)
        for n_, hour in enumerate(('7', '3', '12', '9')):  # and the hours themselves, going by in it
            t = ((n_ * 25 + k * 100 / 6 / 2) % 100) / 100
            if 0.12 < t < 0.84:
                im = Image.fromarray(f)
                at = (int(173 + 4 * t + (6 if n_ % 2 else -6)) - X0, int(99 + 80 * t**1.25) - Y0)
                pixfont.draw(im, at, hour, fill=(120, 58, 26), scale=1, anchor='mm')
                f = np.array(im)
        fr.append(f)
    for f in fr:
        behind_stool(f, X0, Y0)
    put('evening_stream', fr, X0, Y0, 11)
    # the last of it: no more comes down, and all that went in goes up. The fire leaps to the lintel and is drawn away
    # up the flue, thinner each time
    up = []
    for k in range(7):
        f = blank(W, H)
        gone = max(0, k - 3) / 3.5
        for x in range(147, 198):
            foot = (
                188
                + int(2.4 * math.sin(x * 0.74 + k * 0.6) + 1.8 * math.sin(x * 0.31 + 1.7))
                - int(26 * gone + 9 * gone * abs(math.sin(x * 0.52 + k * 1.3)))
            )
            for y in range(135, foot + 1):
                u = (194 - y) / 59  # 0 at the logs, 1 at the underside of the arch
                wide = 27 * (1 - 0.4 * u) * (1 - 0.7 * gone)
                e = 1 - abs(x - 177 - 3 * math.sin(y * 0.16 + k * 1.7)) / max(1, wide)
                e -= 0.28 * abs(math.sin(x * 0.45 + y * 0.09 + k * 2.1)) + 0.5 * gone * abs(math.sin(y * 0.33 + x * 0.2 + k))
                if e > 0.04:
                    f[y - Y0, x - X0] = (*((255, 250, 214) if e > 0.52 else (255, 214, 96) if e > 0.24 else (242, 146, 50)), 255)
        for n_ in range(16):  # sparks with it
            x = 152 + (n_ * 23) % 50
            y = 192 - (n_ * 17 + k * 13) % 52
            dot(f, x - X0, y - Y0, (255, 252, 224))
            dot(f, x - X0, y + 1 - Y0, (255, 214, 110))
        up.append(f)
    for f in up:
        behind_stool(f, X0, Y0)
    put('evening_up', up, X0, Y0, 8)


evening()


# ── the opening's kingdom, alive: her green smoke standing over the fen, her windows, and suppers cooking in the village ──
def smoke(w, h, n, tones, lean, wide, seed, grows=False):
    """n frames of a column of round puffs in stepped tones, rising from the frame's foot at its middle."""
    N = 17
    fr = []
    for k in range(n):
        f = blank(w, h)
        yy, xx = np.mgrid[0:h, 0:w]
        for t in sorted(((i + k / n) / N for i in range(N)), reverse=True):
            if grows and t > (k + 1) / n:
                continue  # still on its way up
            y = h - 2 - (h - wide - 3) * t**0.9
            side = math.sin(t * 13 + seed) + 0.6 * math.sin(t * 29 + seed * 2)
            x = w / 2 + lean * t**1.5 + side * wide * 0.34 * t
            rad = 1.4 + wide * 0.6 * t * (0.8 + 0.3 * math.sin(t * 41 + seed))
            if t > 0.86:
                rad *= (1 - t) / 0.14
            d = np.hypot((xx - x) * 0.9, yy - y)
            f[d < rad] = (*tones[0], 255)
            f[np.hypot((xx - x + rad * 0.3) * 0.9, yy - y + rad * 0.3) < rad * 0.62] = (*tones[1], 255)
            if rad > 4:
                f[(np.hypot((xx - x + rad * 0.45) * 0.9, yy - y + rad * 0.45) < rad * 0.34) & ((xx + yy) % 2 == 0)] = (*tones[2], 255)
        fr.append(f)
    return fr


put('witch_smoke', smoke(76, 88, 8, ((52, 112, 78), (96, 168, 96), (164, 220, 124)), -24, 13, 3), 425 - 38, 133 - 88, 6)
put(
    'witch_smoke_up', smoke(76, 88, 8, ((52, 112, 78), (96, 168, 96), (164, 220, 124)), -24, 13, 3, grows=True), 425 - 38, 133 - 88, 6
)  # once, out of her chimney
_glow = []
for k in range(2):
    f = blank(64, 44)
    yy, xx = np.mgrid[0:44, 0:64]
    for x, y in ((38, 27), (24, 20)):
        d = np.hypot(xx - x, yy - y)
        ring = (abs(d - 4.2 - k) < 0.8) & ((xx + yy) % 2 == 0) & (yy >= y - 1)  # on the wall under the thatch, not a ball round it
        f[ring] = (60, 128, 78, 255)
        pane = (abs(xx - x) <= 1) & (abs(yy - y) <= 1)
        f[pane] = (150, 232, 118, 255) if k else (132, 214, 108, 255)
        f[(xx == x) & (abs(yy - y) <= 1)] = (56, 92, 62, 255)  # its bar
    _glow.append(f)
put('hut_glow', _glow, 400, 125, 3)
_gl = []  # her thread gone in at the far-off dial: one green glint on the glass, and out
for r_ in (2, 5, 3, 1):
    f = blank(22, 22)
    for q in range(-r_, r_ + 1):
        for x, y in ((11 + q, 11), (11, 11 + q)):
            f[y, x] = (*((236, 255, 214) if abs(q) < 2 else (120, 226, 110)), 255)
    _gl.append(f)
put('dial_glint', _gl, 100, 88, 7)
put('cottage_smoke', smoke(26, 40, 6, ((196, 132, 112), (236, 176, 138), (252, 214, 170)), 7, 5.5, 8), 0, 0, 4)


# ── the pan from her side: her door stands open behind him, and the picture runs on past its own edges ───────────────
def pan_shot():
    """The room's open doorway laid over the shut door Gemini drew, cell for cell, and a dark margin round the whole
    picture: a camera still easing in never shows the garden round it."""
    p = np.array(Image.open('backgrounds/source/pan_face_low.png').convert('RGB'))
    g = np.dstack([low('garden'), np.full((270, 480), 255, np.uint8)])
    m = json.load(open('sprites/door_open.json'))
    stamp(
        g,
        np.array(Image.open('sprites/door_open.png').convert('RGBA')),
        int(m['anchor'][0] / 2 - m['frame_width'] / 2),
        int(round(m['anchor'][1] * 3 / 8 - m['frame_height'])),
    )
    q = p.astype(int)
    door = np.zeros((270, 480), bool)
    door[118:199, 427:467] = ((q[..., 0] > q[..., 1] + 14) & (q[..., 0] > 40) & (q[..., 2] > q[..., 1]))[118:199, 427:467]
    door = ndimage.binary_fill_holes(ndimage.binary_closing(door, np.ones((3, 3)), iterations=2))
    lab, n = ndimage.label(door)
    door = lab == 1 + int(np.argmax(ndimage.sum(door, lab, range(1, n + 1))))
    ys, xs = np.nonzero(door)
    x0, y0 = xs.min(), ys.min()
    for y, x in zip(ys, xs):
        p[y, x] = g[min(188, 119 + y - y0), min(390, 359 + x - x0), :3]
    big = np.pad(p, ((68, 0), (120, 120), (0, 0)), mode='edge')
    ring = np.ones(big.shape[:2], bool)
    ring[68:, 120:-120] = False
    big[ring] = (big[ring] * 0.22 + np.array((6, 18, 14))).astype(np.uint8)
    P.save(np.repeat(np.repeat(big, 4, 0), 4, 1), 'backgrounds/pan_face.webp')


pan_shot()
# ── the opening's theft: the face from behind with no minute hand, and the hand as its own shuddering sprite ─────────
nh = np.array(Image.open('backgrounds/source/loft_nohands.png').convert('RGB'))
full = low('loft')
th = nh.copy()
sys.path.insert(0, HERE)


def handcell(deg):
    a = math.radians(deg)
    f = blank(40, 76)
    cx, cy = 20, 58
    for y in range(76):
        for x in range(40):
            dx, dy = math.sin(a), -math.cos(a)
            u = (x - cx) * dx + (y - cy) * dy
            v = abs((x - cx) * dy - (y - cy) * dx)
            if -12 <= u <= 52 and v <= (1.5 if u < 47 else max(0.5, 3 * (52 - u) / 5)) or (-3 <= u <= 3 and v <= 3.5):
                f[y, x] = (62, 36, 44, 255)
    return f


put('hand_minute', [handcell(6), handcell(9), handcell(4), handcell(6)], 220, 43)
a = math.radians(150.5)
for y in range(60, 150):
    for x in range(200, 290):
        u = (x - 239.8) * math.sin(a) - (y - 101.2) * math.cos(a)
        v = abs(-(x - 239.8) * math.cos(a) - (y - 101.2) * math.sin(a))
        if -8 <= u <= 34 and v <= (1.7 if u < 26 else max(0.5, 5 * (34 - u) / 8)):
            th[y, x] = (62, 36, 44)
Image.fromarray(np.repeat(np.repeat(th, 4, 0), 4, 1)).save('backgrounds/loft_theft.webp', lossless=True)


# ── two wingbeats of a pigeon, cut from the stopped fair's own painting: the one moving thing in a stopped picture ─────
def flying():
    sf = np.array(P.fit(P.read(P.load('backgrounds/raw/source/stopped_fair_v2.png'))[0], (480, 270)))[107:152, 62:102, :3]
    q = sf.astype(int)
    sky = (q[..., 0] > 215) & (q[..., 1] > 150) & (q[..., 0] > q[..., 2] + 40) | (q.min(2) > 200) & (q[..., 0] > q[..., 2] + 14)
    lab, n = ndimage.label(~sky, np.ones((3, 3)))
    z = ndimage.sum(~sky, lab, range(1, n + 1))
    m = ndimage.binary_fill_holes(lab == int(np.argmax(z)) + 1)
    up = np.zeros((60, 40, 4), np.uint8)
    up[:45][m] = np.dstack([sf, np.full(m.shape, 255, np.uint8)])[m]
    up = up[:, ::-1]
    yy, xx = np.mgrid[0:60, 0:40]
    x_ = 39 - xx
    wing = (up[..., 3] > 0) & (x_ > 15) & (yy < 29 - (22 - x_).clip(0) * 1.0) & ~((x_ < 21) & (yy > 21))
    dn = up.copy()
    dn[wing] = 0
    low_ = np.zeros_like(up)
    for y, x in zip(*np.nonzero(wing)):
        Y = 24 + int((27 - y) * 0.8)
        if 0 <= Y < 60:
            low_[Y, x] = up[y, x]
            low_[Y, x, :3] = np.clip(low_[Y, x, :3] * 0.86, 0, 255)
    hole = ndimage.binary_closing(low_[..., 3] > 0) & (low_[..., 3] == 0)
    low_[hole] = (74, 72, 104, 255)
    stamp(dn, low_, 0, 0)
    e = (dn[..., 3] > 0) & ndimage.binary_dilation(dn[..., 3] == 0)
    dn[e, :3] = (24, 18, 32)
    return [up, dn]


put('pigeon_fly', flying(), 0, 0, 7)
_sf = np.array(P.fit(P.read(P.load('backgrounds/raw/source/stopped_fair_v2.png'))[0], (480, 270)))[87:106, 196:215, :3]
_yy, _xx = np.mgrid[0:19, 0:19]
put(
    'fair_ball', [np.dstack([_sf, np.where(np.hypot(_xx - 9, _yy - 9) <= 8.7, 255, 0).astype(np.uint8)])], 0, 0
)  # one of the six, for the last film


# ── the death cards: each one's joke, lit and close, two screen cells to a game pixel ─────────────────────────────────
def scene(name, room, x0, y0, figures, light=1.0, extra=None, k_=8):
    """1920/k_ by 1080/k_ game pixels of a room from (x0, y0) with (sheet, frame, x, y, flip) figures at their feet (None: its own
    anchor), kept to flat cells and saved at 8x: backgrounds/death_<name>.webp."""
    J_ = json.load(open('sprites/jory.json'))
    f = np.dstack([low(room), np.full((270, 480), 255, np.uint8)])
    for k, fr, x, y, flip in figures:
        m = J_[k[5:]] if k.startswith('jory_') else json.load(open(f'sprites/{k}.json'))
        w, h = m['frame_width'], m['frame_height']
        g = np.array(Image.open(m['file'] if k.startswith('jory_') else f'sprites/{k}.png').convert('RGBA'))[:h, fr * w : (fr + 1) * w]
        if flip:
            g = g[:, ::-1]
        if x is None:
            x, y = round(m['anchor'][0] / 2), round(m['anchor'][1] * 3 / 8)
        if k.startswith('jory_') or k in ('boot_tossed',):  # what stands on the ground has a shadow
            wd = int((g[-6:, :, 3] > 0).any(0).sum() * 0.6)
            for q in range(-2, 2):
                for p in range(-wd, wd + 1):
                    if (p / max(1, wd)) ** 2 + (q / 2.2) ** 2 <= 1 and (p + q) % 2 == 0 and 0 <= y + q < 270 and 0 <= x + p < 480:
                        f[y + q, x + p, :3] = f[y + q, x + p, :3] * 0.5
        stamp(f, g, x - w // 2, y - h)
    if extra:
        extra(f)
    c = np.clip(f[y0 : y0 + 1080 // k_, x0 : x0 + 1920 // k_, :3] * light, 0, 255).astype(np.uint8)
    Image.fromarray(np.repeat(np.repeat(c, k_, 0), k_, 1)).save(f'backgrounds/death_{name}.webp', lossless=True)


# the words and buttons stand over x 25-75%, y 34-66% of the frame (more on a phone): every joke is at a side, the head or the foot
scene('hard_water', 'bridge', 262, 101, [('troll', 0, 306, 190, False), ('jory_flat', 0, 392, 227, False)])
scene(
    'a_shortcut_he_said',
    'cross',
    142,
    86,
    [('boots_tunnel', 0, None, None, False), ('wolf_napkin', 0, 334, 205, False), ('boot_tossed', 0, 262, 206, False)],
)


def rod(f):
    for i in range(17):
        dot(f, 401 - i, 194 - int(i * 0.9), (150, 104, 62) if i < 13 else (204, 160, 104))
    for y in range(180, 201):
        dot(f, 384, y, (226, 226, 236)) if y % 2 else None
    dot(f, 384, 201, (214, 60, 52))
    dot(f, 384, 202, (250, 240, 226))


scene('garden_variety', 'garden', 240, 78, [('gnomes', 0, 436, 203, False), ('jory_gnomed', 3, 405, 204, False)], 1.08, rod)


def cap(f):
    """His cap, still in the air above him."""
    g = np.array(Image.open('sprites/jory_cheer.png').convert('RGBA'))[:15, :20]
    stamp(f, g, 264, 114)


scene('root_cause', 'garden', 120, 102, [('source/stiff_bare', 0, 236, 227, True)], 1.05, cap)


def hopped(f):
    """His boots where he stood, and what hopped out of them on the ground beside them, clear of the card's buttons."""
    m = json.load(open('sprites/jory.json'))['cuckooed']
    w, h = m['frame_width'], m['frame_height']
    g = np.array(Image.open(m['file']).convert('RGBA'))[:h, 2 * w : 3 * w]
    bird = g[:65, 31:66].copy()
    boots = g.copy()
    boots[:65, 36:] = 0
    boots[63:67, 38:52] = g[63:67, 22:36]  # the other boot's own top, where he was standing on it
    stamp(f, boots, 268 - w // 2, 244 - h)
    stamp(f, bird, 291, 247 - bird.shape[0])


scene(
    'cuckoo',
    'garden',
    128,
    112,
    [
        ('door_open', 0, None, None, False),
        ('seeds_spilled', 0, None, None, False),
        ('witch_cast', 0, 196, 232, False),
    ],
    1.05,
    hopped,
)


def shaft(f):
    """Through the floor: the hole under the beam gone darker the deeper it is, the air rushing up past him, and him in it."""
    q = f[..., :3].astype(int)
    yy, xx = np.mgrid[0:270, 0:480]
    pit = (yy > 196) & (xx > 318) & (q[..., 2] >= q[..., 0] - 4)
    deep = np.clip((yy - 196) // 12, 0, 6)
    f[pit, :3] = (q * (0.80 - deep[..., None] * 0.085))[pit]
    r = np.random.default_rng(12)
    for x in range(336, 474, 7):
        y = int(r.integers(206, 236))
        for d in range(int(r.integers(9, 22))):
            if y + d < 270 and pit[y + d, x]:
                f[y + d, x, :3] = (96, 98, 140) if d % 5 else (132, 134, 172)
    m = json.load(open('sprites/jory.json'))['fall']
    g = np.array(Image.open(m['file']).convert('RGBA'))
    him = g.copy()
    him[:25, :16] = 0
    stamp(f, him, 388 - m['frame_width'] // 2, 267 - m['frame_height'])
    stamp(f, g[:25, :16], 352, 196)


scene('ding_dong_down', 'loft', 160, 90, [('beam_gone', 0, None, None, False), ('magpie', 0, 452, 186, False)], 1.1, shaft, 6)
scene(
    'old_before_his_time',
    'parlour',
    60,
    60,
    [
        ('fire', 0, None, None, False),
        ('sootkin', 3, 140, 109, False),
        ('bell_jar_tilt', 0, None, None, False),
        ('stool_high', 0, 215, 201, False),
        ('jory_aging', 2, 241, 210, True),  # where he stepped down from it
    ],
    1.04,
    None,
    6,
)
scene(
    'a_moments_refreshment',
    'parlour',
    184,
    106,
    [('cauldron_bubbles', 2, None, None, False), ('jory_stone', 0, 250, 226, False)],
    1.04,
    lambda f: stamp(
        f,
        np.array(Image.open('sprites/pigeon.png').convert('RGBA'))[:, : json.load(open('sprites/pigeon.json'))['frame_width']],
        241,
        226 - 93 - 13,
    ),
)
# ── the mayor's last word, in a balloon beside him, for the film ─────────────────────────────────────────────────────
_w, _h = pixfont.size('...CLUSION!')
_im = Image.new('RGBA', (_w + 12 + (_w % 2), _h + 16), (0, 0, 0, 0))
_d = ImageDraw.Draw(_im)
_d.rectangle((1, 0, _im.width - 2, _h + 9), fill=(44, 28, 40, 255))
_d.rectangle((0, 1, _im.width - 1, _h + 8), fill=(44, 28, 40, 255))
_d.rectangle((1, 1, _im.width - 2, _h + 8), fill=(255, 246, 220, 255))
for _i in range(5):  # its tail, down to his mouth
    _d.line((6, _h + 8 + _i, 11 - _i, _h + 8 + _i), fill=(255, 246, 220, 255))
    _im.putpixel((5, _h + 9 + _i), (44, 28, 40, 255))
    _im.putpixel((12 - _i, _h + 9 + _i), (44, 28, 40, 255))
pixfont.draw(_im, (6, 5), '...CLUSION!', fill=(60, 26, 40, 255))
S.save_sheet([np.array(_im)], 'sprites/clusion.png', frame_rate=0, scale=2.0)

# ── the crossroads' lowest board, wagging on its nail: nothing, a cell round, two cells round ─────────────────────────
_c = low('cross')
_x0, _y0, _x1, _y1 = 212, 108, 254, 138
_yy, _xx = np.mgrid[_y0:_y1, _x0:_x1]
_t = (_xx - 216) / 33
_board = (_t >= 0) & (_t <= 1.03) & (_yy >= 118.5 - 7 * _t) & (_yy <= 134.5 - 5 * _t)
_wag = [blank(_x1 - _x0, _y1 - _y0)]
for _k in (1, 2):
    _p = np.dstack([_c[_y0:_y1, _x0:_x1], np.zeros((_y1 - _y0, _x1 - _x0), np.uint8)])
    _f = _p.copy()
    for _y in range(_board.shape[0]):
        _on = np.nonzero(_board[_y])[0]
        if len(_on):
            _f[_y, _on.min() : _on.min() + _k] = (*_p[_y, max(0, _on.min() - 2), :3], 255)
    for _y, _x in zip(*np.nonzero(_board)):
        _f[_y, _x + _k] = (*_p[_y, _x, :3], 255)
    _wag.append(_f)
put('sign_wag', _wag, _x0, _y0)

# ── the loft ladder's rails, carried up to where his hands take hold as he comes off it ──────────────────────────────
_c = low('loft')
_r = blank(56, 45)
for _up, _over, _from in ((32, 7, 184), (21, 5, 189), (11, 2, 189)):  # a length, and two below it with no cap of their own
    for _y in range(_from, 206):
        for _foot, _cx in ((92.5, 101), (123.5, 131)):
            _m = _cx - (_y - 185) * (_cx - _foot) / 44
            for _x in range(round(_m) - 4, round(_m) + 4):
                _v = _c[_y, _x].astype(int)
                if (_v.sum() < 90 or _v[0] > _v[2] + 34 and _v[0] > 90) and 0 <= _y - _up - 152 < 45:
                    _r[_y - _up - 152, _x + _over - 94] = (*_c[_y, _x], 255)
put('rail_tops', _r, 94, 152)
