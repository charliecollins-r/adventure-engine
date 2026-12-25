"""The gully crossing's art (owner, Dec 20 2026: "Crossing the gully … needs to be dramatically improved").

Reads  sprites/raw/nell_gully.png   one Gemini sheet (prompts/nell_gully.txt): standing (the size reference), two
                                    frames backing down a bank on a line, wading on stones, two frames climbing roots,
                                    hauling over a lip on one knee, wiping her brow; all facing right
Writes sprites/nell_descend.png     backing down the near bank, fists on the line (anchor `hands` for the tether)
       sprites/nell_ford.png        wading the stream (two frames: the second a game pixel up, a step), its
                                    trailing hand `hands` (the line kept in it)
       sprites/nell_climb.png       up (or down) the far bank's roots, no line
       sprites/nell_climb_line.png  the same frames with `hands`: hauling up the near bank on the line (the way back)
       sprites/nell_haul.png        over the lip on one knee
       sprites/nell_kneel_line.png  the same frame with `hands`: kneeling on the near lip, fists on the line, before
                                    she backs down it
       sprites/nell_brow.png        standing, the back of a wrist to her brow
       sprites/liana_laid.png       the hand line on the ground: two turns round the ceiba, a knot, down the near bank,
                                    across the stream and up the far bank to a stake at its lip (drawn on the game grid)
       sprites/gully.json           the line's knot (the tether's fixed end) and the sprite's anchor, in 960x720

Every figure is read on its own pixel grid at Nell's size (HERO_H game pixels standing), never resampled; each frame
has her planted foot at its bottom centre. The grey stones Gemini drew under the wading boots are dropped (the
painting's own stream is under her, and a view.foreground band of it covers her boots).
"""
import json, os, sys


def _engine_root():
    d = os.path.dirname(os.path.abspath(__file__))
    while d != '/' and not os.path.isdir(os.path.join(d, 'tools', 'advkit')):
        d = os.path.dirname(d)
    return d


sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
HERO_H = 87
SCALE = 2.0
OUTLINE = (24, 20, 30)


def fringe(cell):
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    blue = al & (rgb[..., 2] - rgb[..., :2].max(2) > 45) & (rgb[..., 2] > 90)
    edge = al & ndimage.binary_dilation(~al, iterations=1)
    blue |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 22)
    blue |= al & (rgb[..., 2] > rgb[..., :2].max(2) + 15)          # the screen's blue in the outline (she wears none)
    c[blue, :3] = OUTLINE
    return c


def read(rgb, piece, step):
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))


rgb, mask = S.keyed('sprites/raw/nell_gully.png')
r, g, b = [rgb[..., i].astype(int) for i in range(3)]
grey = (np.max(rgb, 2).astype(int) - np.min(rgb, 2).astype(int) < 28) & (r > 70)    # the stones
pcs = S.components(mask & ~grey, 4000, 384, 0)
assert len(pcs) == 8, len(pcs)
k = (pcs[0][0][0].stop - pcs[0][0][0].start) / HERO_H
STAND, DESC_A, DESC_B, FORD, CLIMB_A, CLIMB_B, HAUL, BROW = [read(rgb, p, k) for p in pcs]


def no_stones(c, rows=14):
    """The stones under the wading boots: in the bottom rows keep only the boots (brown: red well over blue) and the
    outline pixels touching them."""
    c = c.copy()
    q = c[..., :3].astype(int)
    al = c[..., 3] > 0
    boot = al & (q[..., 0] > q[..., 2] + 18)
    dark = al & (q.max(2) < 60)
    keep = boot | (dark & ndimage.binary_dilation(boot, iterations=1))
    cut = c.shape[0] - rows
    c[cut:][~keep[cut:]] = 0
    lab, n = ndimage.label(c[..., 3] > 0)                       # and any crumb left apart from her
    if n > 1:
        big = 1 + int(np.argmax(ndimage.sum(np.ones(lab.shape), lab, range(1, n + 1))))
        c[(lab != big) & (lab > 0)] = 0
    return S.crop_to_content(c)


FORD = no_stones(FORD)


def skin(c):
    q = c[..., :3].astype(int)
    return (c[..., 3] > 0) & (q[..., 0] > 150) & (q[..., 0] > q[..., 1] + 25) & (q[..., 1] > q[..., 2] + 5) & \
        (q[..., 1] > 90)


def hands(c, pick):
    """The fists: the skin blob furthest right ('right'), furthest left ('left') or highest ('up'), its centre in cell
    pixels."""
    lab, n = ndimage.label(skin(c))
    best = None
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 4:
            continue
        key = xs.max() if pick == 'right' else -xs.min() if pick == 'left' else -ys.min()
        if best is None or key > best[0]:
            best = (key, float(xs.mean()), float(ys.mean()))
    return best[1], best[2]


def frames(cells, lift=None):
    """Equal frames, each cell's planted foot at the bottom centre; lift: game pixels up per frame."""
    lift = lift or [0] * len(cells)
    feet = [S.feet_xy(c) for c in cells]
    reach = max(max(fx, c.shape[1] - fx) for c, (fx, _) in zip(cells, feet))
    w = 2 * int(np.ceil(reach)) + 2
    hgt = max(int(fy) + up for (_, fy), up in zip(feet, lift)) + 1
    out, offs = [], []
    for c, (fx, fy), up in zip(cells, feet, lift):
        cell = np.zeros((hgt, w, 4), np.uint8)
        x0, y0 = int(round(w / 2 - fx)), hgt - int(fy) - up
        S.paste(cell, c, x0, y0)
        out.append(cell)
        offs.append((x0, y0))
    return out, offs


def save(cells, name, fps, anchors=None):
    S.save_sheet([cells], f'sprites/{name}.png', scale=SCALE, frame_rate=fps, directions=['right'],
                 **({'anchors': anchors} if anchors else {}))


desc, o = frames([DESC_A, DESC_B])
desc_hands = [[[round(hx + x0, 1), round(hy + y0, 1)] for (hx, hy), (x0, y0)
               in zip([hands(DESC_A, 'right'), hands(DESC_B, 'right')], o)]]
save(desc, 'nell_descend', 3, {'hands': desc_hands})
# round 28 (the panel: wading, her arms were spread with the line lying behind her, all during "Hand over hand down
# the mud"): her trailing hand keeps the line, so the ford has `hands` too (the hand at the back, furthest left as
# drawn facing right) and the tether runs on from the knot to it across the stream
ford, o = frames([FORD, FORD], lift=[0, 1])
save(ford, 'nell_ford', 3, {'hands': [[[round(hx + x0, 1), round(hy + y0, 1)] for (hx, hy), (x0, y0)
                                       in zip([hands(FORD, 'left')] * 2, o)]]})
climb, o = frames([CLIMB_A, CLIMB_B])
climb_hands = [[[round(hx + x0, 1), round(hy + y0, 1)] for (hx, hy), (x0, y0)
                in zip([hands(CLIMB_A, 'up'), hands(CLIMB_B, 'up')], o)]]
# polish round 3 (the Polish Lead: up the far bank her raised hand reached for a trunk deep in the background, high
# over the lip): the climb without the line is her first climbing frame only, both fists forward at the bank's face,
# the second a game pixel up (a step, as the ford's); on the line (the way back) she keeps the overhead reach
climb_far, _ = frames([CLIMB_A, CLIMB_A], lift=[0, 1])
save(climb_far, 'nell_climb', 3)
save(climb, 'nell_climb_line', 3, {'hands': climb_hands})
haul, o = frames([HAUL])
save(haul, 'nell_haul', 0)
# round 12 (Polish Lead): before she backs down the near bank she kneels on its lip, fists on the line (the haul
# frame with `hands`, so the line runs from the knot to them); her seat no longer hangs in the air on the first step
save(haul, 'nell_kneel_line', 0, {'hands': [[[round(hx + x0, 1), round(hy + y0, 1)] for (hx, hy), (x0, y0)
                                              in zip([hands(HAUL, 'right')], o)]]})
brow, _ = frames([BROW])
save(brow, 'nell_brow', 0)


# ── the hand line on the ground, on the game grid (one game pixel = 2 x 2.667 units) ─────────────────────────────
# Measured on the painting (960x720): the ceiba's trunk at the lip spans x 430-482 near y 392-404; the near lip is at
# (505, 428); the left wall runs down to the stream at (588, 538); the stream is x 600-628 at y 546; the far bank's
# foot at (632, 543).
# round 23 (the panel: the line stopped at the stream; nothing showed what she climbs by on the far side): the line runs
# on across the stream and up the far bank's lit face to a stake at its lip, where the far floor starts (680, 424)
LEFT, BOTTOM, GW, GH = 420, 560, 136, 96           # the canvas: units x 420..692, its foot at y 560
TOP = BOTTOM - GH * 720 / 270


def gp(u, v):
    return (u - LEFT) / 2, (v - TOP) * 270 / 720


# polish round 2 (the Polish Lead: "two flat bands pasted across the ceiba's roots"): the turns sit on the trunk
# itself, above the root flare, at her chest, and the knot on the trunk's right edge; the line drops from it over the
# right buttress to the lip. The trunk's outline measured on the painting at the two turns (TURNS: v, left, right).
TURNS = [(304, 426, 500), (318, 424, 507)]
KNOT = (504, 322)
RUN = [KNOT, (507, 346), (508, 372), (507, 400), (505, 428), (518, 446), (532, 466), (548, 486), (562, 504), (576, 522), (588, 538),
       (600, 545), (614, 547), (626, 545), (632, 542), (641, 526), (649, 502), (656, 478), (661, 456), (667, 438),
       (676, 426), (682, 424)]
DARK, MID, LIGHT, EDGE = (58, 44, 24), (96, 76, 40), (128, 104, 58), (34, 26, 16)
img = np.zeros((GH, GW, 4), np.uint8)


def put(x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < GW and 0 <= y < GH:
        img[y, x] = (*c, 255)


def polyline(pts, step=0.25):
    out = []
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        (x0, y0), (x1, y1) = gp(u0, v0), gp(u1, v1)
        n = max(1, int(np.hypot(x1 - x0, y1 - y0) / step))
        out += [(x0 + (x1 - x0) * t / n, y0 + (y1 - y0) * t / n) for t in range(n)]
    return out


# the contact edge first (a dark pixel under the twisted rope, where it lies on the mud), then the rope two pixels
# thick, its twist a light pixel every third along it
line = polyline(RUN)
for x, y in line:
    put(x, y + 1.6, EDGE)
for i, (x, y) in enumerate(line):
    put(x, y, MID)
    put(x, y + 0.9, DARK)


def drop(alone=False):
    """The drop from the knot down the buttress: two pixels wide, its shadow side dark (alone: with its rope and
    contact edge, which the whole line draws first otherwise)."""
    for x, y in polyline(RUN[:5]):
        if alone:
            put(x, y + 1.6, EDGE)
            put(x, y, MID)
            put(x, y + 0.9, DARK)
        put(x + 1, y, DARK)


drop()
for i, (x, y) in enumerate(line[::4]):
    if i % 3 == 0:
        put(x, y, LIGHT)


def turns_knot():
    """The two turns round the trunk and the knot."""
# two turns round the trunk, each the front half of a ring seen from a little above: it bows down toward us across
# the trunk's face (13 units, about five game pixels at its middle) and goes round out of sight at the outline, its
# ends in the trunk's shadow; a twisted rope two pixels thick with a dark outline above and below and its twist a light
# pixel every fourth column (round 17: the bands three pixels apart merged into a board; polish round 2: they were
# flat and lay on the roots)
    BOW = 13
    for band_v, l, r in TURNS:
        c, rr = (l + r) / 2, (r - l) / 2
        for u in np.arange(l + 1, r - 0.5, 0.5):
            t = (u - c) / rr
            x, y = gp(u, band_v + BOW * np.sqrt(max(0.0, 1 - t * t)))
            side = abs(t) > 0.7
            put(x, y - 1.6, EDGE)
            put(x, y - 0.6, DARK if side else MID)
            put(x, y + 0.4, DARK if abs(t) > 0.45 else MID)
            put(x, y + 1.4, EDGE)
        for u in np.arange(l + 6, r - 5, 4):              # the twist: light on the upper strand, dark on the lower
            t = (u - c) / rr
            x, y = gp(u, band_v + BOW * np.sqrt(max(0.0, 1 - t * t)))
            if abs(t) <= 0.7:
                put(x, y - 0.6, LIGHT)
                put(x + 1, y + 0.4, DARK)
    kx, ky = gp(*KNOT)
    for dx, dy, c in [(0, 0, MID), (1, 0, LIGHT), (0, 1, DARK), (1, 1, MID), (-1, 0, DARK), (0, -1, MID), (1, 2, EDGE),
                      (0, 2, EDGE)]:
        put(kx + dx, ky + dy, c)
# the stake at the far bank's lip: a cut sapling peg, the line's end wrapped on it
sx, sy = gp(684, 425)
for dy in range(-5, 2):
    put(sx, sy + dy, (112, 86, 52) if dy > -5 else (168, 140, 96))
    put(sx + 1, sy + dy, (70, 52, 30))
put(sx - 1, sy - 1, DARK)
put(sx + 2, sy + 2, EDGE)
turns_knot()
S.save_sheet([[img]], 'sprites/liana_laid.png', scale=SCALE)
# polish round 4 (the Polish Lead: "I throw the coil down the bank" with no throw): the turns, the knot and the drop
# to the lip alone, on the same canvas, shown as she ties them; the rest of the line lies down the bank once the
# thrown coil lands (liana_laid; build_adventure.py COIL_THROW)
img[:] = 0
drop(alone=True)
turns_knot()
S.save_sheet([[img]], 'sprites/liana_turns.png', scale=SCALE)
json.dump({'knot': list(KNOT), 'anchor': [LEFT + GW, BOTTOM], 'note': 'liana_laid: its bottom centre is '
           f'({LEFT + GW}, {BOTTOM}) in 960x720 (the canvas is {GW * 2} units wide from x {LEFT})'},
          open('sprites/gully.json', 'w'), indent=2)
print(f'gully: k {k:.2f}; descend {desc[0].shape[1]}x{desc[0].shape[0]}, ford {ford[0].shape[1]}x{ford[0].shape[0]}, '
      f'climb {climb[0].shape[1]}x{climb[0].shape[0]}, haul, brow; liana {GW}x{GH}')
