#!/usr/bin/env python3
"""The Wreck of the Marguerite: reaction sheets for the people and creatures outside the tenants (Dec 21 2026, the
owner: "any kind of character interaction has full cute little animations ... what the words say, the screen
shows"). Each sheet is the character's own idle frames with its reactions after them, drawn in code from the frames
already made, in whole game pixels (nothing resampled); the idle loop (`sequence`) never plays a reaction, and the
generator plays one with play_animation `frames` (listed in sprites/reactions.json), so nothing is shown or hidden.

Reads (written earlier in `make.py art`): sprites/source/sully_charge.png and sully_point.png (with moray, scorpionfish, odile_doll: build inputs only), sully_turn.png (build_sprites.py),
grouper.png, grouper_gape.png (build_sprites.py), moray.png, moray_lunge.png, scorpionfish.png (build_sea_life.py),
teo.png, odile.png, odile_doll.png (build_sprites.py).

Writes (each with its sidecar, advkit.sprites.save_sheet):
    sprites/sully_stern.png      Sully at the charge: kneeling (idle), his faceplate turned to her, standing and
                                 jabbing a finger (the warning shove)
    sprites/sully_point_react.png  Sully after the climax, pointing up the line: at rest, the hand drawn back (a
                                 re-point, on Talk) and the arm thrust straight up (a firmer jab, on Hand)
    sprites/grouper_react.png    Bartholomew: his two idle frames, the snap (jaws wide, gills flared red, a jolt
                                 forward and back) and his back turned (the sheet mirrored, for the roost's gulp)
    sprites/moray_react.png      the moray: its four breathing frames, the lunge (a harmless snap) and ducked into its
                                 hole (only the hole and a sliver of snout)
    sprites/scorpionfish_react.png  the "rock": at rest, then flared (dorsal spines up and webbed, a pectoral fan,
                                 the mouth open), on a canvas with headroom (same bottom-centre)
    sprites/teo_react.png        Teo at the pump: his two idle frames, a nod (head and cap a pixel down), and his
                                 head turned toward Odile (the head mirrored over its own column)
    sprites/odile_react.png      Odile: at rest, a nod (head a pixel down), and her head turned (a shake)
    sprites/odile_doll_react.png the same with Pomme in her arms
    sprites/prop_basket_pomme.png  Teo's basket with Pomme sat in it (prop_basket and prop_pomme, build_sprites.py)
    sprites/reactions.json       sprite -> {reaction: frames}, and `mouth`: the talk_overlay anchor per frame
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)


def _engine_root():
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
from advkit import sprites as S

os.chdir(SCN)
SCALE = 2.0
REACTIONS = {}


SOURCE = {'moray', 'scorpionfish', 'sully_charge', 'sully_point', 'odile_doll'}   # build inputs kept in sprites/source/ (round 11)


def where(name, ext):
    return f"sprites/{'source/' if name in SOURCE else ''}{name}.{ext}"


def load(name):
    return np.asarray(Image.open(where(name, 'png')).convert('RGBA')).copy()


def frames_of(name):
    meta = json.load(open(where(name, 'json')))
    sheet = load(name)
    fw = meta['frame_width']
    return [sheet[:, i * fw:(i + 1) * fw].copy() for i in range(meta.get('columns', 1))], meta


def shift(f, dx=0, dy=0):
    """The frame moved by whole pixels on its own canvas (what leaves the canvas is cut)."""
    out = np.zeros_like(f)
    h, w = f.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = f[ys, xs]
    return out


def save(name, frames, sequence, fps, reactions, anchor_from=None):
    S.save_sheet(frames, f'sprites/{name}.png', frame_rate=fps, scale=SCALE)
    side = f'sprites/{name}.json'
    meta = json.load(open(side))
    meta['sequence'] = sequence
    if anchor_from:
        src = json.load(open(where(anchor_from, 'json')))
        if src.get('anchor'):
            meta['anchor'] = src['anchor']
    json.dump(meta, open(side, 'w'), indent=2)
    REACTIONS[name] = reactions
    print(f'{name}: {len(frames)} frames, {frames[0].shape[1]}x{frames[0].shape[0]} game px; reactions {sorted(reactions)}')


# ── Sully at the charge: kneeling, turned to her, standing and pointing (one canvas, one place: all three 53x92) ──
sully = [load('sully_charge'), load('sully_turn'), load('sully_point')]
assert len({f.shape for f in sully}) == 1, [f.shape for f in sully]
# the crate he kneels by stays on the sand when he stands: the kneeling frame's crate (its lower right, clear of his
# own figure) laid under the standing frame wherever that frame is empty
_h, _w = sully[0].shape[:2]
_box = (slice(int(_h * 0.84), _h), slice(int(_w * 0.55), _w))
# polish round 3 (a pale bent shin and boot right of his leg on every standing frame after the lift): the box is read
# from the kneeling frame as loaded, on its own 53-pixel canvas; `sully` is re-bound to the widened frames below, and
# reading `sully[0]` there took the box from 26 pixels further left, his kneeling shin instead of the firing box
KNEEL = sully[0]


def lay_crate(f):
    f = f.copy()
    e = f[_box][..., 3] == 0
    f[_box][e] = KNEEL[_box][e]
    return f


# Polish round 2 (the warning's words said a knock, a jab at the charge and one at her over one standing picture, and
# the lift was a cut to him pointing while the charge flew off on its own): more of him standing, all from his own
# pointing frame in whole pixels. The raised arm (left of his helmet, rows 0-35) lifted off; the hanging right arm
# mirrored onto the left (arms down); that raised arm turned a quarter (pointing left, at her: the knock and the jab);
# the whole frame mirrored (his other arm up and over to the charge on her plates); and arms down with the charge's
# crate (prop_charge without its wire) in front of his belt, a hand either side (holding it). The canvas is widened
# 26 pixels each side for the arm held out, bottom centre kept.
P = sully[2]
_arm = np.zeros((_h, _w), bool)
_arm[0:36, 0:14] = True
_arm[21:36, 14] = True
_arm &= P[..., 3] > 0
body = P.copy()
body[_arm] = 0
_ra = np.zeros((_h, _w), bool)
_ra[22:61, 37:46] = True
_ra &= P[..., 3] > 0
down = body.copy()
for y, x in zip(*np.nonzero(_ra)):
    tx = (_w - 1) - x
    if down[y, tx, 3] == 0 or tx < 14:
        down[y, tx] = P[y, x]
SIDE = 26


def wide(f):
    return np.pad(f, ((0, 0), (SIDE, SIDE), (0, 0)))


knock = wide(lay_crate(body))
_rot = np.rot90(np.where(_arm[..., None], P, 0)[0:36, 0:15], 1)        # up -> pointing left, the shoulder on the right
_m = _rot[..., 3] > 0
knock[27:27 + _rot.shape[0], SIDE + 16 - _rot.shape[1]:SIDE + 16][_m] = _rot[_m]
over = lay_crate(np.ascontiguousarray(P[:, ::-1]))
hold = down.copy()
_r, _g, _b, _a = (hold[..., i].astype(int) for i in range(4))
_sk = np.zeros((_h, _w), bool)
_sk[49:62, :16] = True
_sk[49:62, 37:] = True
hold[(_a > 0) & (_r > 120) & (_r > _b + 25) & _sk] = 0
hold[49:62, :14] = 0
hold[49:62, 38:] = 0
crate = load('prop_charge')
crate = crate[np.nonzero((crate[..., 3] > 0).sum(1) >= 10)[0][0] - 3:]    # the sticks and the box, not the wire
_ch, _cw = crate.shape[:2]
_y0, _x0 = 45, (_w - 1) // 2 - _cw // 2
_m = crate[..., 3] > 0
hold[_y0:_y0 + _ch, _x0:_x0 + _cw][_m] = crate[_m]
_hand = P[51:59, 38:46]
for hx, hh in ((_x0 - 6, _hand[:, ::-1]), (_x0 + _cw - 2, _hand)):
    _m = hh[..., 3] > 0
    hold[_y0 + 2:_y0 + 10, hx:hx + 8][_m] = hh[_m]
# polish round 3 (the charge left his hands in one cut, already halfway up the line): the charge raised to the line in
# his lifted hand before it goes: his pointing frame with the crate's sticks and box (no wire) over the raised fist,
# the fist's lower rows drawn back over the crate's foot so the glove grips it from below. The generator shows the
# charge prop rising from here (CHARGE_RAISED), and the next frame is his pointing frame, the same arm, empty
raise_ = wide(lay_crate(P))
_cr = load('prop_charge')
_cr = _cr[np.nonzero((_cr[..., 3] > 0).sum(1) >= 10)[0][0]:]           # the sticks and the box
_rch, _rcw = _cr.shape[:2]
RAISE_X0, RAISE_Y0 = SIDE + 7 - _rcw // 2, 1                          # over the fist (columns 3-10 of his frame)
_m = _cr[..., 3] > 0
raise_[RAISE_Y0:RAISE_Y0 + _rch, RAISE_X0:RAISE_X0 + _rcw][_m] = _cr[_m]
_fist = wide(P)[RAISE_Y0 + _rch - 1:RAISE_Y0 + _rch + 4, SIDE + 3:SIDE + 11]
_m = _fist[..., 3] > 0
raise_[RAISE_Y0 + _rch - 1:RAISE_Y0 + _rch + 4, SIDE + 3:SIDE + 11][_m] = _fist[_m]
# polish round 9 (he popped from his kneel to full height in one frame, and dropped back the same way): a half-rise
# between them, from his standing frame in whole pixels: the coat and everything above it lowered half the rise
# (HALF rows), the legs under it squeezed into the rows left by keeping every other row from the hem down, so the
# knees read bent, and the firing box laid back in front
HEM, HALF = 70, 11
half = np.zeros_like(down)
half[HALF:HEM + HALF] = down[:HEM]
_legs = down[HEM:][::2]                       # 11 of the 22 leg rows: shins shorter, the boots kept at the bottom
_legs = np.concatenate([_legs[:-1], down[-1:]])
half[_h - len(_legs):] = np.where(_legs[..., 3:4] > 0, _legs, half[_h - len(_legs):])
sully = [wide(sully[0]), wide(sully[1]), wide(lay_crate(P)), wide(lay_crate(down)), knock, wide(over), wide(lay_crate(hold)),
         raise_, wide(lay_crate(half))]
# frames: 0 kneeling, 1 turned to her, 2 pointing up the line, 3 standing, 4 arm out at her, 5 arm over to the
# charge, 6 holding the charge, 7 the charge raised to the line, 8 halfway up off his knee. At REACT_FPS 4, from 0.5 s into the line (the shove
# pose's second step):
# polish round 8 (he stood before her glove got there, so it landed on his chest and no knock showed): he stays
# kneeling at the charge while her glove goes out past his shoulder to the wire, then swats it away standing (frame 4)
# polish round 9: through the half-rise (frame 8) both ways, a frame each, the knock still landing at 2.1 s
SULLY_KNOCK = [0] * 5 + [8] + [4] * 5 + [3] * 8 + [5] * 8 + [4] * 8 + [3] + [8]   # "knocks my glove" 2.1 s, "jabs a finger
#                                                     at the charge" ~5.4 s, "then at me" ~7.5 s (ida_14e63cff)
SULLY_HAND_UP = [0] * 6 + [8] + [3] * 4 + [5] * 6 + [3] * 2 + [4] * 5 + [3] + [8]   # "comes up off the charge" 2.2 s,
#                                                     "at it" ~3.5 s, "then at me" ~5.3 s (ida_79358f95)
save('sully_stern', sully, [0], 0, {
    'turn': [1] * 10,                       # a Talk, an item: his faceplate turned her way for a few seconds, then back
    'shove': SULLY_HAND_UP,                 # a Hand on him: up off the charge, a finger at it, then at her
    'knock': SULLY_KNOCK,                   # the warning: her glove knocked away, the charge, then her
    # the climax: he stands, reaches up to the charge, holds it (from 1.5 s), raises it to the line (from 2.75 s); the
    # generator swaps him to pointing as the charge goes up the line at 4.0 s (polish round 3)
    'lift': [8] + [3] + [5] * 4 + [6] * 5 + [7] * 5,
}, anchor_from='sully_charge')

# ── Sully after the climax: pointing up the line, a re-point and a firmer jab ───────────────────────────────────
# Round 20 (the director and the designer: "he points up the line again" and "points up the line, firmer" played over
# one still picture). The raised hand and forearm (columns 2-12, left of his helmet, which starts at column 14) moved
# in whole pixels: down three rows with the finger still up (the hand drawn back, frame 1), then up four rows with the
# sleeve run on under it (the arm thrust straight up the line, frame 2)
ARM_X = slice(2, 13)
HAND_ROWS = (10, 20)          # the hand and the cuff under it
point = lay_crate(load('sully_point'))      # polish round 2: his box stays on the sand as he stands to point (it popped)


def arm_moved(f, dy):
    c = f.copy()
    y0, y1 = HAND_ROWS
    if dy > 0:                                   # drawn back: the hand lower, over the top of the sleeve
        hand = f[y0:y1, ARM_X].copy()
        c[y0:y0 + dy, ARM_X] = 0
        m = hand[..., 3] > 0
        c[y0 + dy:y1 + dy, ARM_X][m] = hand[m]
    else:                                        # thrust up: the hand, cuff and the sleeve's top four rows lifted,
        up = -dy                                 # the sleeve below it stays, so the forearm reads longer
        block = f[y0:y1 + 4, ARM_X].copy()
        c[y0 - up:y1 + 4 - up, ARM_X] = block
        c[y1 + 4 - up:y1 + 4, ARM_X] = f[y1 + 4 - up:y1 + 4, ARM_X]
    return c


assert point.shape[0] > HAND_ROWS[1] and not point[:HAND_ROWS[0] - 4, ARM_X, 3].any(), 'room above the hand'
save('sully_point_react', [point, arm_moved(point, 3), arm_moved(point, -4)], [0], 0, {
    'again': [1, 1, 0, 0, 1, 1, 0],              # a Talk: he draws the hand back and points up the line again
    'jab': [2, 2, 0, 2, 2, 2, 0],                # a Hand: firmer, twice, straight up the line
}, anchor_from='sully_point')

# ── Bartholomew: idle, the snap (gape, gills flared, a jolt), and his back turned ──────────────────────────────────
gr, gmeta = frames_of('grouper')
gape = load('grouper_gape')
GILL_RED, GILL_DARK = (196, 48, 56), (120, 22, 34)


def flared(f):
    """The gill cover lifted: a red crescent of gill showing behind the cover's dark curve (the curve found row by row
    as the darkest pixel between the cheek and the body, columns 54-70 of the 119-wide frame)."""
    c = f.copy()
    lum = c[..., :3].astype(int) @ [3, 6, 1]
    for y in range(20, 46):
        row = [x for x in range(54, 70) if c[y, x, 3] > 0]
        if not row:
            continue
        x = min(row, key=lambda x: lum[y, x])
        if lum[y, x] > 900:                 # no dark curve on this row
            continue
        for dx, col in ((1, GILL_DARK), (2, GILL_RED), (3, GILL_RED)):
            if c[y, x - dx, 3] > 0:
                c[y, x - dx, :3] = col
    return c


snap = flared(gape)
grouper = gr + [shift(snap, 3, 0), shift(snap, 5, -1), snap, S.mirror(gr[0])]
save('grouper_react', grouper, [0, 1], gmeta['frame_rate'], {
    'snap': [2, 3, 3, 2, 4, 4, 0],          # jaws wide and gills out, a jolt forward and back
    'gulp': [4, 0, 4, 0],                   # a gulp, mouth wide and shut
    'turn': [4, 5, 5, 5, 5, 5, 5, 5, 0],    # gulps, turns his back, turns round again
}, anchor_from='grouper')

# ── the moray: breathing, the lunge, and ducked into its hole ───────────────────────────────────────────────────
mo, mmeta = frames_of('moray')
lunge = load('moray_lunge')
duck = mo[0].copy()
duck[:, 9:] = 0                             # only the hole's dark mouth and a sliver of snout left in the doorway
save('moray_react', mo + [lunge, duck], list(range(len(mo))), mmeta['frame_rate'], {
    'snap': [4, 4, 4, 2, 0],                # a lunge short of her glove, and back in
    'gape': [2, 3, 2, 3, 2, 3],             # a slow gape, twice
    'duck': [0, 5, 5, 5, 5, 5, 5, 0],       # back into its house
}, anchor_from='moray')

# ── the scorpionfish: at rest, and flared ────────────────────────────────────────────────────────────────────────
rock = load('scorpionfish')
h, w = rock.shape[:2]
# round 13 (the director): the flare drawn bigger so it reads from across the hold: seven spines up to eight game
# pixels, webbed red between, and two pectoral fans spread out of its flank
PAD_T, PAD_X = 11, 5
W, H = w + 2 * PAD_X, h + PAD_T
rest = np.zeros((H, W, 4), np.uint8)
rest[PAD_T:, PAD_X:PAD_X + w] = rock
flare = rest.copy()
SPINE, TIP, WEB, OUT = (232, 214, 184, 255), (60, 22, 26, 255), (170, 64, 60, 255), (46, 18, 22, 255)
top = PAD_T + 1                              # its back's top row on the new canvas
xs = list(range(PAD_X + 1, PAD_X + w - 1, 2))
mid = (len(xs) - 1) / 2
def back(x):                                 # the back's top row in column x (the spines grow out of it)
    on = np.where(rest[:, x, 3] > 0)[0]
    return int(on[0]) if len(on) else top
for k, x in enumerate(xs):                   # spines, tallest in the middle, webbed between
    tall, b0 = int(round(7 - 1.6 * abs(k - mid))), back(x)
    for t in range(tall + 1):
        flare[b0 - 1 - t, x] = SPINE
    flare[b0 - 2 - tall, x] = TIP
    if k + 1 < len(xs):
        nxt, b1 = int(round(7 - 1.6 * abs(k + 1 - mid))), back(x + 1)
        for t in range(max(0, min(tall, nxt) - 1 + b1 - b0)):
            if b1 - 1 - t >= 0:
                flare[b1 - 1 - t, x + 1] = WEB
for cx, cy, rays in ((PAD_X + 4, PAD_T + 7, ((-1, 1), (-2, 2), (-3, 2), (-4, 3), (-3, 3), (-2, 3))),
                     (PAD_X + 10, PAD_T + 8, ((0, 1), (-1, 2), (1, 2), (0, 3), (-1, 3), (1, 3)))):
    for t, (dx, dy) in enumerate(rays):      # pectoral fans out of its flank, low, rays and web
        y, x = cy + dy - 1, cx + dx
        if 0 <= y < H and 0 <= x < W:
            flare[y, x] = SPINE if t % 2 == 0 else WEB
mx = PAD_X + w - 1                           # the mouth, open at the front (it faces right)
flare[PAD_T + 5, mx] = (0, 0, 0, 0)
flare[PAD_T + 6, mx] = (0, 0, 0, 0)
flare[PAD_T + 5, mx - 1] = OUT
flare[PAD_T + 6, mx - 1] = (214, 120, 128, 255)
flare[PAD_T + 7, mx] = OUT
save('scorpionfish_react', [rest, flare], [0], 0, {
    'flare': [1] * 10 + [0],                # spines up and fins out for the line, then folded back to a rock
})

# ── Teo and Odile: a nod, and a look ────────────────────────────────────────────────────────────────────────────


def head_rows(f, frac):
    """The rows of the head (the top `frac` of the figure)."""
    ys = np.where(f[..., 3].any(1))[0]
    return ys[0], ys[0] + int((ys[-1] - ys[0]) * frac)


def nod(f, frac, dy=1):
    """The head (top `frac` of the figure) a pixel lower, over the shoulders: a nod."""
    c = f.copy()
    y0, y1 = head_rows(f, frac)
    head = f[y0:y1].copy()
    c[y0:y0 + dy] = 0
    m = head[..., 3] > 0
    c[y0 + dy:y1 + dy][m] = head[m]
    return c


def turn_head(f, frac):
    """The head mirrored over its own middle column: he looks the other way."""
    c = f.copy()
    y0, y1 = head_rows(f, frac)
    xs = np.where(f[y0:y1, :, 3].any(0))[0]
    x0, x1 = xs[0], xs[-1] + 1
    head = f[y0:y1, x0:x1][:, ::-1]
    c[y0:y1, x0:x1] = 0
    m = head[..., 3] > 0
    c[y0:y1, x0:x1][m] = head[m]
    return c


def turned_mouth(f, frac, at, width=3):
    """Where a mouth patch's top-left lands once turn_head has mirrored the head. The patch (`width` wide) is
    mirrored whole: its right edge becomes its left (Dec 29 2026, the mouth audit: mirroring the top-left corner
    alone put Teo's and Odile's turned mouths two pixels out on the cheek)."""
    y0, y1 = head_rows(f, frac)
    xs = np.where(f[y0:y1, :, 3].any(0))[0]
    x = int(xs[0] + xs[-1] - at[0] - (width - 1))
    # the opening hangs a row or two below the mouth's line, where the jaw may sit under the mirrored block unmirrored
    # (Odile's hair meets her cheek there): nudge it, a pixel at a time, until it opens on the face, not the outline
    turned = turn_head(f, frac)

    def on_face(x):
        cells = turned[at[1]:at[1] + 2, x:x + width]
        return int(((cells[..., 3] > 0) & (cells[..., :3].astype(int).sum(-1) > 180)).sum())
    return [max((x, x + 1, x - 1, x + 2, x - 2), key=lambda v: (on_face(v), -abs(v - x))), at[1]]


# each sheet's talk_overlay anchors, one per frame (the mouth moves with a nodded head)
TEO_MOUTH = [[10, 20], [10, 22]]
MOUTHS = {'odile': [14, 18], 'odile_doll': [13, 18]}      # build_adventure.py's MOUTH anchors
teo, tmeta = frames_of('teo')
save('teo_react', teo + [nod(teo[0], 0.27), turn_head(teo[0], 0.27)], list(range(len(teo))), tmeta['frame_rate'], {
    'nod': [2, 0, 2, 0],
    'look': [3] * 6 + [0],                  # his head turned to Odile across the deck (the doll is hers)
    'mouth': [*TEO_MOUTH, [TEO_MOUTH[0][0], TEO_MOUTH[0][1] + 1], turned_mouth(teo[0], 0.27, TEO_MOUTH[0])],
}, anchor_from='teo')
for name in ('odile', 'odile_doll'):
    od = load(name)
    m = MOUTHS[name]
    save(f'{name}_react', [od, nod(od, 0.3), turn_head(od, 0.3)], [0], 0, {
        'nod': [1, 0, 1, 0],
        'shake': [2, 0, 2, 0],             # "Not yet": a shake of the head
        'mouth': [m, [m[0], m[1] + 1], turned_mouth(od, 0.3, m)],
    }, anchor_from=name)

# ── Pomme riding up in Teo's basket (polish round 3: the basket went up looking empty) ───────────────────────────
# the basket's dark open top is its first eight rows; the doll sits in it with her head and shoulders over the rim:
# drawn over the dark mouth, and the basket's front (row 8 down) drawn back over her lower half. Same width as the
# basket, five rows taller, bottom kept, so it stands in the basket's place at the same feet
bk, pm = load('prop_basket'), load('prop_pomme')
RISE = 5
bp = np.zeros((bk.shape[0] + RISE, bk.shape[1], 4), np.uint8)
bp[RISE:] = bk
_px = (bk.shape[1] - pm.shape[1]) // 2
_rim = RISE + 8
_d = pm[:_rim]
_m = _d[..., 3] > 0
bp[:_d.shape[0], _px:_px + pm.shape[1]][_m] = _d[_m]
S.save_sheet([bp], 'sprites/prop_basket_pomme.png', frame_rate=0, scale=SCALE)
print(f'prop_basket_pomme: {bp.shape[1]}x{bp.shape[0]} game px')

json.dump(REACTIONS, open('sprites/reactions.json', 'w'), indent=2)
print(f'sprites/reactions.json: {len(REACTIONS)} sheets')
