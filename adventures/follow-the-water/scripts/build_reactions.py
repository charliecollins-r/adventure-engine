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
reach = S.mirror(frames('nell_reach_high_l')[0])


def recoil(cell):
    """Leaning back a pixel from the waist up (away from what she faces)."""
    out = cell.copy()
    ys = np.nonzero(cell[..., 3].any(1))[0]
    waist = ys[0] + int((ys[-1] - ys[0]) * 0.45)
    out[:waist] = 0
    out[:waist, :-1] = cell[:waist, 1:]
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
        ('nell_clap', [hand_out, side, hand_out, side], 6)]:
    save([c for c in pad_to(cells)], name, fps, directions=['right'])

# ── the torch held up at the cave's opening, its flame leaning into the dark (round 17: "the flame leans into the dark,
# hard" over a flame standing straight up). The flame's rows sheared toward the cave, the tip most, in whole pixels,
# two frames that differ at the tip (a flicker); the canvas widened by the same on both sides so her feet stay put
def torch_lean(cell, lean, tip_extra=0):
    """The torch pose with the flame (the warm pixels above her fist) sheared `lean` pixels right at its tip."""
    H, W = cell.shape[:2]
    pad = lean + 2                                    # room for the tip and its flicker
    out = np.zeros((H, W + 2 * pad, 4), np.uint8)
    out[:, pad:pad + W] = cell
    rgb = cell[..., :3].astype(int)
    warm = (cell[..., 3] > 0) & (rgb[..., 0] > 170) & (rgb[..., 0] - rgb[..., 2] > 70)
    warm[:, :int(W * 0.78)] = False                   # the flame only, at the cell's right edge
    ys = np.nonzero(warm.any(1))[0]
    top, base = int(ys[0]), int(ys[-1])
    # the flame with its dark rim and sparks: every pixel of the right fifth from the warm rows' top to their base
    warm = cell[..., 3] > 0
    warm[:, :int(W * 0.78)] = False
    warm[base + 1:] = False
    top = int(np.nonzero(warm.any(1))[0][0])
    flame = np.zeros_like(cell)
    flame[top:base + 1] = np.where(warm[top:base + 1, :, None], cell[top:base + 1], 0)
    for y in range(top, base + 1):                    # lift the flame off, then lay each row back shifted
        out[y, pad:pad + W][warm[y]] = 0
    for y in range(top, base + 1):
        k = (base - y) / max(1, base - top)            # 0 at the flame's root, 1 at its tip
        dx = int(round(k * k * lean)) + (tip_extra if k > 0.8 else 0)
        row = flame[y]
        xs = np.nonzero(row[:, 3])[0]
        for x in xs:
            out[y, pad + x + dx] = row[x]
    return out


save([torch_lean(torch, 8), torch_lean(torch, 8, 1)], 'nell_torch_lean_r', 6)
# the reaction sheets are one-shot; the held torch flickers for as long as it is held (an object sprite: no directions)
_d = json.load(open('sprites/nell_torch_lean_r.json')); _d.pop('loop', None); _d.pop('directions', None)
json.dump(_d, open('sprites/nell_torch_lean_r.json', 'w'), indent=2)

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


bright, blaze = tilt(cap, 60), star(tilt(cap, 110), gx, gy, 2)
REACT['react_capuchin_flash'] = ([lift(c, 0, 4) for c in [cap, bright, blaze, blaze, bright, cap]], 8)
REACT['react_capuchin_hop'] = ([lift(cap, n, 4) for n in (0, 2, 4, 3, 1, 0, 1, 0)], 10)
REACT['react_capuchin_laugh'] = ([lift(cap, n, 4) for n in (0, 1, 0, 1, 0, 1, 0, 1, 0)], 8)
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

# the boatman on the launch (100 x 45): he leans out a row and back, a look along the bar
f = frames('launch_look')
REACT['react_boatman'] = ([lift(c, n, 1) for c, n in ((f[0], 0), (f[0], 1), (f[0], 1), (f[0], 0), (f[0], 1),
                                                      (f[0], 0))], 3)

for name, (cells, fps) in REACT.items():
    save(cells, name, fps)

# the people's mouths keep moving through a reaction (their lines are said over it): a mouth sheet per reaction, its
# points the sheets' own (build_sprites.py drew Tito's at (28, 17), (23, 17) turned, the boatman's at (55, 19))
from advkit.sprites import drawn_mouth_overlay  # noqa: E402


def mouth(*a, **kw):
    """drawn_mouth_overlay, its talk_overlay spec kept beside it (sprites/<name>.json) for build_adventure.py."""
    _, spec = drawn_mouth_overlay(*a, **kw)
    json.dump(spec, open(kw['out'][:-4] + '.json', 'w'), indent=2)


mouth('sprites/react_tito_nod.png', 57, 61, 7, [(23, 17), (23, 17), (23, 18), (23, 17), (23, 18),
                                                              (23, 17), (28, 17)],
                    width=3, shapes=3, out='sprites/react_tito_nod_mouth.png')
mouth('sprites/react_tito_look.png', 57, 61, 5, [(23, 17)] * 4 + [(28, 17)],
                    width=3, shapes=3, out='sprites/react_tito_look_mouth.png')
mouth('sprites/react_boatman.png', 100, 46, 6, [(55, 20 - n) for n in (0, 1, 1, 0, 1, 0)],
                    width=2, shapes=2, out='sprites/react_boatman_mouth.png')
print(f'{len(REACT)} creature reactions; Nell: reach, hand_out, kneel, eat, flinch, clap (eye at {ex},{ey})')
