"""Reactions: every character answers on screen, not only in words (owner, Dec 21 2026: "any kind of character
interaction has full cute little animations ... that kind of stuff is what brings these things to life"; and "what
the words say, the screen shows").

Everything here is drawn from sheets that already exist (the finished game-pixel sheets in sprites/), in whole game
pixels: a creature turned to look at her (mirrored about its feet), lifted a row or three (a hop, a flutter), a head
dipped, wings flapped, a frame of its own sheet held; nothing resampled, no new pictures. Each reaction is a one-shot
sheet (`loop: false`) that `build_adventure.py` shows in the creature's place for a moment (`play_pose` with
`hide_player: false` and `instead_of` the creature: presentation only, nothing a move reads, so the soft-lock proof is
unchanged).

Nell's own gestures for the deeds she describes, played on her where she stands (`play_pose` `sprite_set` steps, so
she is not turned to the camera to tell what she does): `reach` (an arm up: the reach_high pose), `hand_out` (a hand
held out at shoulder height: the torch pose with the torch taken out of her fist), `kneel` (down to the ground), `eat`
(a hand to her mouth: the mirror pose with the mirror and the pointing arm taken off; side-on the far arm is behind
her), `flinch` (the capuchin's flash: a glint on her eye, then the same hand up to her face, leaning back a pixel), and
`clap` (`hand_out` and her side idle in turn, with the clap's sound on the step).

    python3 adventures/follow-the-water/scripts/build_reactions.py
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
from advkit import sprites as S  # noqa: E402

os.chdir(ROOT)
SCALE = 2.0
GLINT_W, GLINT_Y = (255, 255, 248, 255), (255, 236, 150, 255)


def frames(name):
    d = json.load(open(f'sprites/{name}.json'))
    a = np.array(Image.open(f'sprites/{name}.png').convert('RGBA'))
    W, H = d['frame_width'], d['frame_height']
    return [a[r * H:(r + 1) * H, c * W:(c + 1) * W].copy() for r in range(d.get('rows', 1)) for c in range(d['columns'])]


def save(cells, name, fps, **kw):
    S.save_sheet(cells, f'sprites/{name}.png', frame_rate=fps, scale=SCALE, loop=False, **kw)


def lift(cell, n, room):
    """The cell `n` rows higher on a canvas `room` rows taller (its feet stay on the frame's foot when n = 0)."""
    out = np.zeros((cell.shape[0] + room,) + cell.shape[1:], np.uint8)
    out[room - n:room - n + cell.shape[0]] = cell
    return out


def shift(cell, dy):
    """Moved `dy` rows on the same canvas (negative: up), the rows it leaves empty."""
    out = np.zeros_like(cell)
    if dy < 0:
        out[:dy] = cell[-dy:]
    elif dy > 0:
        out[dy:] = cell[:-dy]
    else:
        out[:] = cell
    return out


def turn(cell):
    """Mirrored about its feet (every sheet here is centred on its feet): turned to look the other way."""
    return S.mirror(cell)


def turn_in_place(cell):
    """A canvas sprite (the hummingbird's loop) turned where it is: only the figure's own box mirrored."""
    ys, xs = np.nonzero(cell[..., 3])
    out = cell.copy()
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    out[y0:y1, x0:x1] = cell[y0:y1, x0:x1][:, ::-1]
    return out


def star(cell, x, y, r):
    """A glint on the game grid: a plus `r` pixels long each way, white at the heart, pale gold at the tips."""
    out = cell.copy()
    h, w = out.shape[:2]
    for d in range(-r, r + 1):
        for (px, py) in ((x + d, y), (x, y + d)):
            if 0 <= px < w and 0 <= py < h:
                out[py, px] = GLINT_W if abs(d) < max(1, r) else GLINT_Y
    if r >= 2:
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            if 0 <= x + dx < w and 0 <= y + dy < h:
                out[y + dy, x + dx] = GLINT_Y
    return out


def pad_to(cells):
    """Equal cells, feet on the bottom centre (each cell is already centred on its feet)."""
    H = max(c.shape[0] for c in cells)
    W = max(c.shape[1] for c in cells)
    W += W % 2 != max(c.shape[1] for c in cells) % 2
    out = []
    for c in cells:
        o = np.zeros((H, W, 4), np.uint8)
        x0 = (W - c.shape[1]) // 2
        o[H - c.shape[0]:, x0:x0 + c.shape[1]] = c
        out.append(o)
    return out


# ── Nell's gestures (hero sets, drawn facing right; the engine mirrors them for left) ────────────────────────────────
idle = frames('nell_idle')
side = idle[2]                                   # the idle sheet's second row (right), first column
mirror_pose = frames('nell_mirror_r')[0]
hand_face = mirror_pose.copy()
hand_face[5:13, 43:53] = 0                       # the mirror out of her fist: the glass and its rim above it
low = hand_face[13:16, 43:53]
rgb = low[..., :3].astype(int)
low[(rgb[..., 1] > rgb[..., 0]) | ((rgb.max(2) < 70) & (np.arange(43, 53)[None, :] >= 49))] = 0   # its foot
hand_face[19:27, 53:] = 0                        # the pointing arm off (side-on, the far arm is behind her)
edge = hand_face[19:27, 52]
edge[edge[:, 3] > 0, :3] = (34, 30, 28)          # the cut sleeve's edge outlined like the rest of her
torch = frames('nell_torch_r')[0]
hand_out = torch.copy()
hand_out[:25, 62:] = 0                           # the flame and the stick out of her fist, above it
hand_out[31:40, 61:] = 0                         # ... and the stick's end below it
kneel = frames('nell_kneel_r')[0]
# her front fist on the kneel (polish round 5: measured, since the kneel is read at its own step; it was (61, 47) on
# the old 64x61 frame): the reaching fingertips' column less three, six rows above where they touch down
_kal = kneel[kneel.shape[0] // 2:, :, 3] > 0
_ktip = int(np.nonzero(_kal.any(0))[0].max())
KNEEL_FIST = (_ktip - 1, kneel.shape[0] // 2 + int(np.nonzero(_kal[:, _ktip])[0].max()) - 5)
reach = S.mirror(frames('nell_reach_high_l')[0])


def recoil(cell):
    """Leaning back a pixel from the waist up (away from what she faces)."""
    out = cell.copy()
    ys = np.nonzero(cell[..., 3].any(1))[0]
    waist = ys[0] + int((ys[-1] - ys[0]) * 0.45)
    out[:waist] = 0
    out[:waist, :-1] = cell[:waist, 1:]
    return out


def recoil_back(cell, lean, step):
    """Side-on, facing right: the body from the waist up `lean` pixels back (a pixel less at the chest's foot), the whole
    figure `step` pixels back: drawing away from what she faces, her hands down at her sides and nothing in them."""
    H, W = cell.shape[:2]
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, foot = ys[0], ys[-1]
    waist = top + int((foot - top) * 0.45)
    chest = top + int((foot - top) * 0.25)
    out = np.zeros_like(cell)
    for y in range(H):
        sh = lean if y < chest else (max(0, lean - 1) if y < waist else 0)
        sh += step
        if sh:
            out[y, :W - sh] = cell[y, sh:]
        else:
            out[y] = cell[y]
    return out


def eye_of(cell):
    """Her eye on the side idle: two columns in from the face's front edge, a fifth of the way down her head."""
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    y = ys[0] + 11
    return int(np.nonzero(al[y])[0].max()) - 2, y


ex, ey = eye_of(side)
flinch = recoil(hand_face)
for name, cells, fps in [
        ('nell_reach', [reach], 0),
        ('nell_hand_out', [hand_out], 0),
        ('nell_kneel', [kneel], 0),
        ('nell_eat', [hand_face], 0),
        # the flash: a glint on her eye, bigger, then her hand up to her face, leaning back, the glint fading by it
        ('nell_flinch', [star(side, ex, ey, 1), star(side, ex, ey, 2), star(flinch, ex + 13, ey - 2, 1),
                         *[flinch] * 9], 8),
        ('nell_clap', [hand_out, side, hand_out, side], 6),
        # round 24 (the panel: her flinch from the snake read as drinking, a hand to her face holding something): a
        # clean recoil: up off her knee leaning away from it, then a half step back, hands down and empty
        # (two frames, the lean and the step back; the pose step holds the last, build_adventure.py RECOIL_HOLD)
        ('nell_recoil', [recoil_back(side, 2, 0), recoil_back(side, 3, 2)], 6)]:
    save([c for c in pad_to(cells)], name, fps, directions=['right'])

# ── the torch held up at the cave's opening, its flame streaming into the dark (round 17: "the flame leans into the
# dark, hard" over a flame standing straight up; round 18: the lean still read like the crack's upright flame). The
# flame is bent over toward the cave, its root upright and its tip laid almost flat (about 70 degrees), and a tail of
# torn tongues and sparks streams off the tip, moving on each frame; the canvas widened on both sides by the same so
# her feet stay put. At the crack she holds the plain torch, its flame straight up.
TAIL = 22                                             # how far the tail streams past the bent flame, in pixels


def torch_lean(cell, phase, tilt=70.0):
    """The torch pose with its flame bent `tilt` degrees toward the right at the tip and a streaming tail (frame `phase`)."""
    H, W = cell.shape[:2]
    pad = TAIL + 14
    out = np.zeros((H, W + 2 * pad, 4), np.uint8)
    out[:, pad:pad + W] = cell
    rgb = cell[..., :3].astype(int)
    hot = (cell[..., 3] > 0) & (rgb[..., 0] > 170) & (rgb[..., 0] - rgb[..., 2] > 70)
    hot[:, :int(W * 0.78)] = False                    # the flame only, at the cell's right edge
    base = int(np.nonzero(hot.any(1))[0][-1])
    flame = cell[..., 3] > 0                          # the flame with its dark rim: the right fifth above the warm base
    flame[:, :int(W * 0.78)] = False
    flame[base + 1:] = False
    ys, xs = np.nonzero(flame)
    top = int(ys.min())
    rx, ry = float(np.nonzero(hot[base])[0].mean()), float(base)   # the root, on the stick
    R = ry - top + 1
    out[:, pad:pad + W][flame] = 0                    # lift the upright flame off
    th = np.radians(tilt)
    # every output pixel near the root reads back to the upright flame: polar about the root, the angle eased by the
    # distance (the root stays upright, the tip bends most), nearest cell, whole pixels
    for oy in range(max(0, int(ry - R - 2)), int(ry) + 1):
        for ox in range(int(rx - 4), int(rx + R + 4)):
            u, v = ox - rx, ry - oy                   # right and up from the root
            r = (u * u + v * v) ** 0.5
            if r > R + 1:
                continue
            bend = th * min(1.0, r / R) ** 1.3
            phi = np.arctan2(u, v) - bend             # the angle from straight up, unbent
            sx, sy = int(round(rx + r * np.sin(phi))), int(round(ry - r * np.cos(phi)))
            if 0 <= sx < W and 0 <= sy < H and flame[sy, sx]:
                out[oy, pad + ox] = cell[sy, sx]
    # the tail: tongues and sparks torn off the tip, streaming on along the bent flame's line and rising a little,
    # each moving 4 pixels a frame so the stream runs into the dark
    pal = [tuple(cell[y, x]) for y, x in zip(ys, xs)]
    pal.sort(key=lambda c: -(int(c[0]) + int(c[1])))
    yellow, orange, red = pal[0], pal[len(pal) // 3], pal[(2 * len(pal)) // 3]
    tipx, tipy = rx + R * np.sin(th), ry - R * np.cos(th)
    for i, (along, size, col) in enumerate([(3, 3, orange), (8, 2, orange), (13, 2, red), (18, 1, red), (22, 1, red)]):
        d = (along + 4 * phase) % (TAIL + 2)
        size = max(1, size - (1 if d > along + 6 else 0))
        cx = int(round(tipx + d))
        cy = int(round(tipy - d * 0.18 + (1 if (i + phase) % 2 else 0)))
        for dy in range(size):
            for dx in range(size + (1 if size > 1 else 0)):  # each tongue a little longer than tall: streaming
                y, x = cy - dy, pad + cx + dx
                if 0 <= y < H and 0 <= x < out.shape[1]:
                    out[y, x] = yellow if (size >= 3 and dy == 1 and dx == 1) else col
    return out


save([torch_lean(torch, k) for k in range(3)], 'nell_torch_lean_r', 8)
# the reaction sheets are one-shot; the held torch flickers for as long as it is held (an object sprite: no directions)
_d = json.load(open('sprites/nell_torch_lean_r.json')); _d.pop('loop', None); _d.pop('directions', None)
json.dump(_d, open('sprites/nell_torch_lean_r.json', 'w'), indent=2)

# ── kneeling at the signal fire with the thing in her hand (round 18: "the fire is already full on frame 0"): the
# torch held out at the heap (cut from her torch pose above the fist: the flame and the stick's top), and an armful of
# green cane leaves, before the frame that sets the fire or the smoke going; the kneel canvas widened on both sides
# by the same so her knees stay put
def kneel_with(cell, thing):
    pad = 6 if thing in ('torch', 'bamboo') or thing.startswith('lighter') else 20 if thing.startswith('ocote') else 16
    H, W = cell.shape[:2]
    out = np.zeros((H, W + 2 * pad, 4), np.uint8)
    out[:, pad:pad + W] = cell
    hx, hy = pad + KNEEL_FIST[0], KNEEL_FIST[1]     # her front fist, on the kneel's reaching hand
    if thing == 'torch':
        piece = torch[:25, 62:]                       # the flame and the stick above her fist on the torch pose
        ys, xs = np.nonzero(piece[..., 3])
        for y, x in zip(ys, xs):
            out[hy - 24 + y, hx - 3 + x] = piece[y, x]
    elif thing.startswith('ocote'):                   # polish round 4: the ocote at the fire ring, its fat end pushed
        # out level from her fist into the flames (fatwood, amber, outlined), and lit: the torch pose's own flame
        # stood on its end (the rows above the stick on `torch`, its root on the tip)
        ol, dark, amber, pale = (24, 20, 30, 255), (96, 52, 28, 255), (178, 108, 48, 255), (222, 156, 78, 255)
        for k in range(15):
            y, x = hy - 1 - k // 5, hx + 1 + k
            out[y - 1, x], out[y, x], out[y + 1, x], out[y + 2, x] = ol, (pale if k % 4 == 1 else amber), dark, ol
        tx, ty = hx + 15, hy - 3                      # the cut end
        out[ty - 1:ty + 2, tx] = ol
        if thing == 'ocote_lit':
            flame = torch[:16, 62:]                   # the flame alone, above the stick's top on the torch pose
            ys, xs = np.nonzero(flame[..., 3])
            fx = int(round(xs[ys == ys.max()].mean()))   # its root: the middle of its bottom row
            for y, x in zip(ys, xs):
                oy, ox = ty - 1 - (ys.max() - y), tx - 1 - fx + x
                if 0 <= oy < H and 0 <= ox < out.shape[1]:
                    out[oy, ox] = flame[y, x]
    elif thing == 'bamboo':                           # round 23: the green bamboo tube, dipped from her fist into the
        # water ahead (the panel: "I fill the bamboo" with an empty hand); open end down, a pale node band near the top
        greens = [(54, 92, 30), (84, 126, 46), (124, 160, 70), (30, 52, 18)]
        # polish round 5 (the Polish Lead: the tube stood beside her fingertips): the coarser kneel holds its hand off
        # the ground, so the tube is gripped in it, four pixels back and four down from the fist point the others use
        # (its fingers over the tube's near side)
        hx, hy = hx - 4, hy + 4
        for i in range(-5, 11):                       # down and forward from the fist, four pixels wide
            x, y = hx - 1 + (i + 5) // 4, hy + i
            for dx, c in ((-1, greens[3]), (0, greens[1]), (1, greens[2]), (2, greens[1]), (3, greens[3])):
                if 0 <= y < H and 0 <= x + dx < out.shape[1]:
                    out[y, x + dx] = (*((168, 190, 110) if i in (-2, 6) and 0 <= dx <= 2 else c), 255)
        for dx in (0, 1, 2):                          # the dark open mouth at the bottom
            y, x = hy + 11, hx - 1 + 16 // 4 + dx
            if 0 <= y < H:
                out[y, x] = (20, 30, 14, 255)
    elif thing.startswith('lighter'):                 # polish round 10 (the Polish Lead: "I spin the wheel over the
        # crumbs" with nothing in her hand): the survival tin's steel lighter upright in her fist, its wheel on top,
        # and on the deed frame three sparks and a thread of orange off the wheel, whole pixels
        ol, steel, shine, wheel = (24, 20, 30, 255), (150, 154, 162, 255), (214, 218, 224, 255), (70, 66, 70, 255)
        bx, by = hx - 2, hy + 3                       # its foot in her fingers (the kneel's hand hangs under the fist point)
        for y in range(by - 5, by):
            for x in range(bx - 1, bx + 3):
                edge = y == by - 5 or x in (bx - 1, bx + 2)
                out[y, x] = ol if edge else (shine if x == bx else steel)
        out[by - 6, bx:bx + 2] = wheel
        if thing == 'lighter_spark':
            for (dx, dy), c in (((1, -8), (255, 236, 140, 255)), ((3, -9), (250, 180, 70, 255)),
                                ((-1, -10), (250, 180, 70, 255)), ((2, -11), (255, 236, 140, 255)), ((1, -7), (240, 120, 40, 255))):
                if 0 <= by + dy < H:
                    out[by + dy, bx + dx] = c
    else:                                             # green cane leaves: long blades fanned out of her fist
        greens = [(34, 56, 22), (48, 74, 28), (66, 92, 36), (24, 40, 16)]
        for k, (ang, ln) in enumerate([(-15, 15), (-35, 17), (-55, 14), (-75, 11), (-25, 12), (-2, 13), (10, 9)]):
            a = np.radians(ang)
            for i in range(ln):
                x = int(round(hx + 1 + i * np.cos(a)))
                y = int(round(hy + i * np.sin(a)))
                c = greens[(k + i // 4) % 4]
                for dy in (0, 1) if i < ln - 3 else (0,):
                    if 0 <= y + dy < H and 0 <= x < out.shape[1]:
                        out[y + dy, x] = (*c, 255)
    return out


# polish round 4: the ocote at the fire ring, held into the flames unlit, before the kneel_torch frame that lights it
for thing in ('torch', 'leaves', 'ocote', 'ocote_lit', 'lighter', 'lighter_spark'):
    save([kneel_with(kneel, thing)], f'nell_kneel_{thing}_r', 0)
    _d = json.load(open(f'sprites/nell_kneel_{thing}_r.json')); _d.pop('loop', None); _d.pop('directions', None)
    json.dump(_d, open(f'sprites/nell_kneel_{thing}_r.json', 'w'), indent=2)

# polish round 10 (the Polish Lead: over the falls her upright, arms-up tumbling frame came just as she met the lip's
# fern, so for a frame she stood on it): the drop over the falls turns end over end, upside down, falling back, then
# upside down into the water, never upright (`nell_tumble_over`, the tumbling sheet's frames 0, 2, 0; the stair keeps
# the whole tumble)
_tu = np.array(Image.open('sprites/nell_tumbling.png').convert('RGBA'))
_tw = json.load(open('sprites/nell_tumbling.json'))['frame_width']
_tf = [_tu[:, i * _tw:(i + 1) * _tw] for i in range(_tu.shape[1] // _tw)]
save([_tf[0], _tf[2], _tf[0]], 'nell_tumble_over', 6, directions=['right'])

# polish round 4 (the Polish Lead: "a black curl of smoke" never seen): the curl off the ocote's resin as it catches,
# a few dark grey puffs climbing into a hook, whole pixels; build_adventure.py lifts it off the flame and fades it
def smoke_curl():
    out = np.zeros((16, 11, 4), np.uint8)
    greys = [(30, 28, 32), (52, 48, 50), (78, 72, 70)]
    for cx, cy, r, g in [(5, 13, 2.2, 0), (4, 9, 2.6, 1), (6, 5, 2.2, 1), (8, 2, 1.6, 2)]:
        for y in range(16):
            for x in range(11):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    lit = (x - cx) + (cy - y) > r * 0.6           # a lighter edge up and right, as the fire lights it
                    out[y, x] = (*greys[min(2, g + (1 if lit else 0))], 235)
    return out


save([smoke_curl()], 'ocote_smoke', 0)
_d = json.load(open('sprites/ocote_smoke.json')); _d.pop('loop', None); _d.pop('directions', None)
json.dump(_d, open('sprites/ocote_smoke.json', 'w'), indent=2)

# the bamboo tube alone (round 23): a small sprite shown with her plain kneel at the creek (build_adventure.py HELD_PROP),
# not a second kneel sheet, so the package keeps its budget. Its pixels are what kneel_with adds; `at` is its bottom
# centre's offset from the kneel's bottom centre, in game pixels
_with = kneel_with(kneel, 'bamboo')
_plain = np.zeros_like(_with)
_plain[:, 6:6 + kneel.shape[1]] = kneel
_add = np.any(_with != _plain, axis=2) & (_with[..., 3] > 0)
_ys, _xs = np.nonzero(_add)
_tube = np.zeros((_ys.max() - _ys.min() + 1, _xs.max() - _xs.min() + 1, 4), np.uint8)
_tube[_ys - _ys.min(), _xs - _xs.min()] = _with[_ys, _xs]
save([_tube], 'tube_in_hand', 0)
json.dump({'at': [float((_xs.min() + _xs.max() + 1) / 2 - _with.shape[1] / 2), int(_with.shape[0] - 1 - _ys.max())]},
          open('sprites/tube_in_hand_at.json', 'w'))

# ── the creatures ─────────────────────────────────────────────────────────────────────────────────────────────────
# Each: (sheet written, frames, fps). `look` mostly a glance at her, `talk` a bigger answer (a hop, a turn held), and a
# Hand that doesn't send it off its own startle.
REACT = {}

# butterflies (11 x 7: 0-3 wings open, 4 half, 5-6 shut, 7 open): open wide and flap; lift off a few rows and settle
for kind in ('morpho', 'sulphur'):
    f = frames(kind)
    REACT[f'react_{kind}_look'] = ([lift(f[i], 0, 3) for i in (0, 4, 0, 4, 0, 4, 0, 0)], 8)
    REACT[f'react_{kind}_talk'] = ([lift(f[i], n, 3) for i, n in ((0, 0), (4, 1), (0, 2), (4, 3), (0, 3), (4, 2),
                                                                  (0, 1), (4, 0), (0, 0))], 8)
    if kind == 'sulphur':   # the one that stays put when she reaches (the chicle grove's): its wings whir
        REACT[f'react_{kind}_hand'] = ([lift(f[i], n, 3) for i, n in ((0, 0), (4, 1), (0, 1), (4, 1), (0, 1), (4, 1),
                                                                      (0, 0), (5, 0))], 12)

# the tree frog (9 x 6, its red eyes on the top two rows): a hop in place; a slow blink (heard it all before); a shuffle
# round on its perch (a pixel either way, a peep)
f = frames('frog')
body = f[0][2, 1].copy() if f[0][2, 1, 3] else f[0][2, 2].copy()


def blink(cell):
    out = cell.copy()
    red = (out[..., 3] > 0) & (out[..., 0].astype(int) > 180) & (out[..., 1] < 90)
    red[2:] = False
    out[0][red[0]] = 0                               # the eyes' tops shut
    out[1][red[1]] = f[0][2, 2] if f[0][2, 2, 3] else body
    return out


def wide(cell, dx):
    out = np.zeros((cell.shape[0], cell.shape[1] + 2, 4), np.uint8)
    out[:, 1 + dx:1 + dx + cell.shape[1]] = cell
    return out


REACT['react_frog_look'] = ([lift(wide(f[0], 0), n, 3) for n in (0, 1, 3, 2, 0, 0)], 8)
REACT['react_frog_talk'] = ([lift(wide(c, 0), 0, 3) for c in [f[0], f[0], blink(f[0]), blink(f[0]), blink(f[0]),
                                                             f[0], f[0], blink(f[0]), f[0]]], 4)
REACT['react_frog_hand'] = ([lift(wide(f[0], dx), n, 3) for dx, n in ((0, 0), (-1, 1), (-1, 0), (1, 1), (1, 0),
                                                                     (0, 1), (0, 0))], 5)

# the hummingbird's canvas (frames 0-13 hover at the left flower, wings alternating): it turns to look at her, wings
# still a blur; it rises at her and hangs there, then drops back to the flower
f = frames('hummingbird')
REACT['react_hummingbird_look'] = ([turn_in_place(f[i % 2]) for i in range(8)] + [f[0], f[1]], 8)
up = [0, 1, 2, 3, 4, 5, 5, 5, 5, 5, 5, 5, 4, 3, 2, 1, 0]
REACT['react_hummingbird_talk'] = ([shift(turn_in_place(f[i % 2]) if 2 < i < 14 else f[i % 2], -n)
                                    for i, n in enumerate(up)], 8)

# the kingfisher (a tall canvas: frames 0-39 perched, 40-58 the dive, 59 back): the dive at once
f = frames('kingfisher_dive')
REACT['react_kingfisher'] = (f[40:60], 10)

# the capuchin (40 x 25: 0 with the mirror, 3-4 eating): the mirror tilted to the sun, a glint on it; a hop back
f = frames('capuchin')
cap = f[0]
al = cap[..., 3] > 0
rgb = cap[..., :3].astype(int)
glass = al & (rgb.min(2) > 120) & (np.arange(cap.shape[1])[None, :] < cap.shape[1] // 4)   # the steel, in his left hand
ys, xs = np.nonzero(glass)
gx, gy = int(xs.mean()), int(ys.mean())


def tilt(cell, k):
    out = cell.copy()
    m = glass.copy()
    out[m, :3] = np.minimum(255, out[m, :3].astype(int) + k).astype(np.uint8)
    return out


def cap_lift(cell, n, room, feet=25):
    """lift() for the capuchin (round 19): his body `n` rows up, the tail's hook round the branch under his feet
    (rows from `feet` down) left where it is, and the tail drawn on up from the hook to his rump."""
    body, hook = cell.copy(), cell.copy()
    body[feet:] = 0
    hook[:feet] = 0
    out = lift(body, n, room)
    k = lift(hook, 0, room)
    on = k[..., 3] > 0
    out[on] = k[on]
    if n:
        xs = np.nonzero(cell[feet, :, 3])[0]           # the tail where it meets the branch's top, carried up to him
        for x in xs[:1]:
            for y in range(room + feet - 2 - n, room + feet):
                out[y, x] = cell[feet, x]
    return out


bright, blaze = tilt(cap, 60), star(tilt(cap, 110), gx, gy, 2)
REACT['react_capuchin_flash'] = ([lift(c, 0, 4) for c in [cap, bright, blaze, blaze, bright, cap]], 8)
REACT['react_capuchin_hop'] = ([cap_lift(cap, n, 4) for n in (0, 2, 4, 3, 1, 0, 1, 0)], 10)
REACT['react_capuchin_laugh'] = ([cap_lift(cap, n, 4) for n in (0, 1, 0, 1, 0, 1, 0, 1, 0)], 8)
eat = frames('capuchin_eat')
REACT['react_capuchin_munch'] = ([lift(c, 0, 4) for c in [eat[0], eat[2], eat[0], eat[2], eat[0], eat[2], eat[0]]], 6)
REACT['react_capuchin_turn'] = ([lift(c, 0, 4) for c in [eat[0], turn(eat[0]), turn(eat[0]), turn(eat[2]),
                                                       turn(eat[0]), turn(eat[2]), eat[0]]], 4)

# the toucan (28 x 28, frame 9 a beak raised): a glance back east and west again; the beak pointed with a bob
f = frames('toucan')
REACT['react_toucan_look'] = ([f[0], turn(f[0]), turn(f[0]), turn(f[0]), f[0], f[0]], 3)
REACT['react_toucan_talk'] = ([lift(c, n, 2) for c, n in ((f[0], 0), (f[9], 1), (f[9], 2), (f[9], 1), (f[9], 0),
                                                          (f[9], 0), (f[0], 0))], 5)

# the howlers (19 x 23: 0 sitting, 1 roaring): a roar
f = frames('howler')
REACT['react_howler_roar'] = ([f[1], f[1], f[0], f[1], f[1], f[1], f[0]], 4)

# the cave bat's canvas (0 asleep, 1 a wing let out, 2 its head turned): it stirs and settles
f = frames('bat')
REACT['react_bat_stir'] = ([f[i] for i in (1, 1, 2, 2, 1, 0, 1, 0)], 5)
REACT['react_bat_squeak'] = ([f[i] for i in (2, 0, 2, 0, 2, 2, 0)], 6)

# the egrets (13 x 23): a head bob; the croak (the bird stretched up a row, then down); one foot lifted and put down
f = frames('egret')
REACT['react_egret_look'] = ([lift(c, n, 2) for c, n in ((f[0], 0), (f[7], 0), (f[7], 0), (f[0], 0), (f[0], 0))], 3)
REACT['react_egret_croak'] = ([lift(c, n, 2) for c, n in ((f[0], 1), (f[7], 2), (f[7], 2), (f[7], 1), (f[0], 0))], 4)


def foot_up(cell):
    """One foot lifted: a second leg drawn folded up under the body, a knee forward (the drawn leg stays planted)."""
    out = cell.copy()
    al = cell[..., 3] > 0
    leg = [x for x in range(cell.shape[1]) if al[-4:, x].all()]
    x = leg[0] if leg else cell.shape[1] // 2
    dark = cell[-3, x].copy()
    for dx, dy in ((1, -6), (2, -5), (2, -4), (1, -3), (2, -3)):
        if 0 <= x + dx < cell.shape[1]:
            out[cell.shape[0] + dy, x + dx] = dark
    return out


REACT['react_egret_foot'] = ([lift(c, 0, 2) for c in [f[0], foot_up(f[0]), foot_up(f[0]), foot_up(f[0]), f[0], f[0]]], 3)

# the peccaries (28 x 21: 1 snout down): rooting hard; the vulture (12 x 18: 1 hunched, 2 head turned)
f = frames('peccary')
REACT['react_peccary_root'] = ([f[i] for i in (1, 0, 1, 1, 0, 1, 0)], 5)
f = frames('vulture_perch')
REACT['react_vulture_look'] = ([f[i] for i in (2, 2, 2, 2, 0)], 2)
REACT['react_vulture_talk'] = ([f[i] for i in (2, 2, 1, 1, 1, 2, 0)], 3)

# the agouti (23 x 12: 1 nibbling): it sits up (a row higher) and nibbles; the coatis (19 x 20: 1 rooting, 2 tail flick)
f = frames('agouti')
REACT['react_agouti_look'] = ([lift(c, n, 2) for c, n in ((f[0], 0), (f[0], 1), (f[1], 1), (f[0], 1), (f[1], 1),
                                                          (f[0], 0))], 4)
REACT['react_agouti_talk'] = ([lift(c, 0, 2) for c in [f[0], turn(f[0]), turn(f[1]), turn(f[0]), f[0]]], 3)
f = frames('coati')
REACT['react_coati_look'] = ([lift(c, n, 2) for c, n in ((f[0], 0), (f[0], 1), (f[2], 1), (f[0], 0), (f[2], 0),
                                                         (f[0], 0))], 4)
REACT['react_coati_talk'] = ([lift(c, 0, 2) for c in [f[1], f[1], f[0], f[1], f[1], f[0]]], 4)

# the ants' canvas: the file stops dead for a beat, then goes on (its own frames)
f = frames('ants')
REACT['react_ants_stop'] = ([f[0]] * 6 + f[:6], 5)

# the anole's canvas (0 at rest, 1-2 the dewlap out): push-ups with the dewlap; a scuttle (a row up, back)
f = frames('anole')
REACT['react_anole_look'] = ([f[i] for i in (1, 2, 2, 1, 0, 1, 2, 2, 0)], 6)
# round 17: lifted on a canvas one row taller, so the push-up's dewlap and crest aren't cut at the top edge
# (check-pixel-art.py flagged frames 1 and 3 cut off; shift() on the same canvas dropped the top row)
REACT['react_anole_talk'] = ([lift(f[i], n, 1) for i, n in ((0, 0), (2, 1), (2, 0), (2, 1), (2, 0), (0, 0))], 5)

# the crocodile (22 x 6: eyes above the water): it sinks a row and rises again; the fer-de-lance's tongue (snake 11)
f = frames('croc')
REACT['react_croc_look'] = ([f[0], shift(f[0], 1), shift(f[0], 2), shift(f[0], 1), f[0]], 3)   # sinks, rises


# rounds 18-24: the croc's turn was a one-shot sheet gliding a few cells (react_croc_turn/_e); round 25 replaces it
# with the swimming croc below, moved along the water by the warning itself
# round 25 (the panel: the warning's glide was about five game pixels out and back, under a wake drawn the same on
# both sides of it): the croc swims in at her. This is the swimming croc, moved along the water by the warning itself
# (a move_object in build_adventure.py, 30-40 units toward her and back): drawn facing right (the engine's
# convention; "left" mirrors it), its snout leading, the eyes come round (yellow, a black slit), and a one-sided V
# of wake trailing behind the snout only, its arms reaching back past the tail and stepping forward frame by frame,
# so it reads as moving through the water. A loop; the canvas is centred on the croc, CROC_GLIDE_DOWN rows below it.
CROC_GLIDE_PAD, CROC_GLIDE_UP, CROC_GLIDE_DOWN = 24, 5, 5
OUTLINE_K = (24, 20, 30)


def croc_glide(cell, phase):
    h, w = cell.shape[:2]
    pad, up, down = CROC_GLIDE_PAD, CROC_GLIDE_UP, CROC_GLIDE_DOWN
    out = np.zeros((up + h + down, w + 2 * pad, 4), np.uint8)
    ripple, foam = (150, 184, 156), (196, 222, 204)
    knob, lit, eye, slit = (84, 100, 52), (118, 130, 70), (236, 214, 58), (24, 20, 30)
    body = cell.copy()
    # round 26 (the panel: the glide's eyes read as four yellow dashes, stripes): two clear eye knobs, each a lit
    # green dome with ONE yellow eye in it, two cells wide, a black slit at its front, so the pair reads as eyes
    body = S.mirror(body)                            # the snout (drawn at the left) leads to the right
    nx, wl = pad + w, up + 3                         # just past the snout, at the water line
    # round 26 (the panel: the dashed wake didn't read as a V): two unbroken arms from the snout, opening a row every
    # five cells back, foam at the apex fading to ripple, a brighter cell stepping back along each arm frame by frame
    for i in range(0, 5 * up + 2):                # the arms end as they reach the canvas's edge, never run flat
        x = nx - 1 - i
        if x < 0:
            break
        rise = min(up, i // 5)
        col = foam if i < 6 or (i + 2 * phase) % 6 == 0 else ripple
        for y in (wl - 1 - rise, wl + 2 + rise):
            if 0 <= y < out.shape[0]:
                out[y, x] = (*col, 255)
    for k in range(3):                               # the snout's bow wave, a pixel ahead of it
        y = wl + k - 1
        if 0 <= nx < out.shape[1]:
            out[y, nx] = (*foam, 255) if (k + phase) % 2 else out[y, nx]
    on = body[..., 3] > 0
    sub = out[up:up + h, pad:pad + w]
    sub[on] = body[on]
    # round 28 (the panel: at 1x the knobs still didn't read as eyes): a step bigger, four cells wide and four tall,
    # rising a row above the head into the canvas's headroom: a rounded dark top, two rows of yellow eye with a black
    # slit at its front (the snout's side), the green dome under it
    K, N = OUTLINE_K, None
    knob_rows = [(N, K, K, N), (K, eye, eye, K), (K, eye, slit, K), (knob, lit, lit, knob)]
    for ex in (10, 16):                              # the knobs' left cells as drawn (snout left), before the mirror
        x0 = pad + w - 1 - (ex + 3)
        for yy, row in enumerate(knob_rows):
            for k, col in enumerate(row):
                if col is not None:
                    out[up - 1 + yy, x0 + k] = (*col, 255)
    return out


S.save_sheet([croc_glide(frames('croc')[0], k) for k in range(3)], 'sprites/react_croc_glide.png', frame_rate=6,
             scale=SCALE)
f = frames('snake')
REACT['react_snake'] = ([f[i] for i in (9, 10, 9, 10, 0)], 6)

# Don Tito (57 x 61: 0-2 sitting, 3 his head turned): he looks up at her and nods (the head and hat dipped a row)
f = frames('tito')


def nod(cell, rows=1):
    """His head (the top third of the figure) dipped `rows` rows: a nod."""
    out = cell.copy()
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    neck = ys[0] + int((ys[-1] - ys[0]) * 0.34)
    out[ys[0]:neck + rows] = 0
    out[ys[0] + rows:neck + rows] = cell[ys[0]:neck]
    keep = out[neck:neck + rows, ..., 3] == 0
    out[neck:neck + rows][keep] = cell[neck:neck + rows][keep]
    return out


REACT['react_tito_nod'] = ([f[3], f[3], nod(f[3]), f[3], nod(f[3]), f[3], f[0]], 5)
REACT['react_tito_look'] = ([f[3], f[3], f[3], f[3], f[0]], 3)


# round 23 (the panel: "Tito's tortilla is told, not handed over"): he holds one out to her, his free arm (the right,
# on his knee) coming out from the shoulder with the tortilla in his hand, half out, then all the way, held while he
# speaks, and back to his knee; drawn on his sitting frame in whole pixels
TORT = {'o': (106, 74, 42), 'c': (234, 208, 140), 'd': (200, 160, 92), 'f': (168, 118, 60)}
SLEEVE = {'o': (58, 61, 77), 'c': (224, 215, 175), 's': (181, 165, 147)}
SKIN = ((179, 126, 95), (170, 105, 75), (121, 74, 61))
TORT_CELLS = ['..ooooo..', '.occcdco.', 'occfcccdo', 'ocdcccfco', 'occcdccco', '.ocfcccdo', '..ooooo..']
TITO_HAND_AT = {1: (40, 28), 2: (44, 25)}     # where his hand ends, by how far out the arm is (frame pixels)


def tito_offer(cell, out_by):
    """His right arm out toward her: 0 at rest, 1 half out, 2 at full stretch with the tortilla held up."""
    c = cell.copy()
    if not out_by:
        return c
    under = c[38, 33:38].copy()                         # the trousers under his hand, to paint over where it lay
    for y in range(33, 38):
        for x in range(33, 38):
            r, g, b, al = (int(v) for v in c[y, x])
            if al and r > g + 20 and r > 110:          # skin: the hand on his knee goes
                c[y, x] = under[x - 33]
    hx, hy = TITO_HAND_AT[out_by]
    x0, y0 = 35, 24 if out_by == 2 else 26              # the sleeve from his shoulder seam
    for x in range(x0, hx - 2):
        t = (x - x0) / max(1, hx - 3 - x0)
        yy = round(y0 + (hy - y0) * t)
        c[yy - 1, x] = (*SLEEVE['o'], 255)
        c[yy, x] = (*SLEEVE['c'], 255)
        c[yy + 1, x] = (*SLEEVE['c'], 255)
        c[yy + 2, x] = (*SLEEVE['s'], 255)
        c[yy + 3, x] = (*SLEEVE['o'], 255)
    for i, x in enumerate(range(hx - 2, hx + 1)):        # the hand
        for j in range(3):
            c[hy + j, x] = (*SKIN[min(2, j + (i == 2))], 255)
    tx, ty = hx - 1, hy - 6                             # the tortilla held up in it, its foot in his fingers
    for j, row in enumerate(TORT_CELLS):
        for i, ch in enumerate(row):
            if ch != '.' and 0 <= ty + j < c.shape[0] and 0 <= tx + i < c.shape[1]:
                c[ty + j, tx + i] = (*TORT[ch], 255)
    return c


def tito_empty(cell, out_by):
    """The arm out with nothing in the hand: the tortilla has gone to her."""
    c = tito_offer(cell, out_by)
    hx, hy = TITO_HAND_AT[out_by]
    ref = tito_offer(cell, 0)
    for j, row in enumerate(TORT_CELLS):
        for i, ch in enumerate(row):
            y, x = hy - 6 + j, hx - 1 + i
            if ch != '.' and 0 <= y < c.shape[0] and 0 <= x < c.shape[1] and not (hy <= y <= hy + 2 and x <= hx):
                c[y, x] = ref[y, x] if (x < 35 or y > hy + 3) else 0
    return c


# 13 frames at 4 fps: out (0-1), held up with the tortilla (2-4), handed over as frame 5 shows (the tortilla_toss
# sprite takes it to her hand), the empty hand a beat (5-10), back to his knee (11-12)
REACT['react_tito_offer'] = ([f[0], tito_offer(f[0], 1), *[tito_offer(f[0], 2)] * 3, *[tito_empty(f[0], 2)] * 6,
                              tito_empty(f[0], 1), f[0]], 4)
_t = np.zeros((len(TORT_CELLS), len(TORT_CELLS[0]), 4), np.uint8)
for _j, _row in enumerate(TORT_CELLS):
    for _i, _ch in enumerate(_row):
        if _ch != '.':
            _t[_j, _i] = (*TORT[_ch], 255)
save([_t], 'tortilla_toss', 0)

# polish round 6 (the Polish Lead: "I pitch a stone…" was told, not shown): the pebble she throws at the reservoir,
# a chip of the old wall's grey stone, lit on its top, that arcs from her hand to the far lilies
_PEB = {'d': (40, 38, 36), 'm': (150, 146, 132), 'l': (214, 208, 188)}
_peb = np.zeros((4, 5, 4), np.uint8)
for _j, _row in enumerate(['.lll.', 'dllmd', 'dmmmd', '.ddd.']):
    for _i, _ch in enumerate(_row):
        if _ch != '.':
            _peb[_j, _i] = (*_PEB[_ch], 255)
save([_peb], 'thrown_pebble', 0)

# the boatman on the launch (100 x 45): he leans out a row and back, a look along the bar
f = frames('launch_look')
REACT['react_boatman'] = ([lift(c, n, 1) for c, n in ((f[0], 0), (f[0], 1), (f[0], 1), (f[0], 0), (f[0], 1),
                                                      (f[0], 0))], 3)

for name, (cells, fps) in REACT.items():
    save(cells, name, fps)

# the people's mouths keep moving through a reaction (their lines are said over it): a mouth sheet per reaction, its
# points the sheets' own (build_sprites.py drew Tito's at (28, 17), (23, 17) turned, the boatman's at (55, 19))
from advkit.sprites import drawn_mouth_overlay  # noqa: E402


TITO_LIPS = ((64, 30, 32), (122, 66, 58))      # as build_sprites.py's (round 19: two cells, a lip, not a black box)


def mouth(*a, **kw):
    """drawn_mouth_overlay, its talk_overlay spec kept beside it (sprites/<name>.json) for build_adventure.py."""
    _, spec = drawn_mouth_overlay(*a, **kw)
    json.dump(spec, open(kw['out'][:-4] + '.json', 'w'), indent=2)


# round 18 (the owner: "tiny, a couple pixels too low"): Tito's mouth opens from the moustache's lower row (16, was
# 17, the row under it, so it read as on his chin), four pixels wide (was three); as build_sprites.py's tito_mouth
mouth('sprites/react_tito_nod.png', 57, 61, 7, [(23, 16), (23, 16), (23, 17), (23, 16), (23, 17),
                                                              (23, 16), (28, 16)],
                    width=2, shapes=3, colours=TITO_LIPS, lip_from=2, out='sprites/react_tito_nod_mouth.png')
mouth('sprites/react_tito_look.png', 57, 61, 5, [(23, 16)] * 4 + [(28, 16)],
                    width=2, shapes=3, colours=TITO_LIPS, lip_from=2, out='sprites/react_tito_look_mouth.png')
mouth('sprites/react_tito_offer.png', 57, 61, 13, [(28, 16)] * 13,
                    width=2, shapes=3, colours=TITO_LIPS, lip_from=2, out='sprites/react_tito_offer_mouth.png')
mouth('sprites/react_boatman.png', 100, 46, 6, [(55, 20 - n) for n in (0, 1, 1, 0, 1, 0)],
                    width=2, shapes=2, out='sprites/react_boatman_mouth.png')
print(f'{len(REACT)} creature reactions; Nell: reach, hand_out, kneel, eat, flinch, clap (eye at {ex},{ey})')
