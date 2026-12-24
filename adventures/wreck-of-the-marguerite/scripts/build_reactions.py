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
_empty = sully[2][_box][..., 3] == 0
sully[2][_box][_empty] = sully[0][_box][_empty]
save('sully_stern', sully, [0], 0, {
    'turn': [1] * 10,                       # a Talk, an item: his faceplate turned her way for a few seconds, then back
    'shove': [2] * 12,                      # the warning: up off the charge, jabbing a finger (at it, then at her)
}, anchor_from='sully_charge')

# ── Sully after the climax: pointing up the line, a re-point and a firmer jab ───────────────────────────────────
# Round 20 (the director and the designer: "he points up the line again" and "points up the line, firmer" played over
# one still picture). The raised hand and forearm (columns 2-12, left of his helmet, which starts at column 14) moved
# in whole pixels: down three rows with the finger still up (the hand drawn back, frame 1), then up four rows with the
# sleeve run on under it (the arm thrust straight up the line, frame 2)
ARM_X = slice(2, 13)
HAND_ROWS = (10, 20)          # the hand and the cuff under it
point = load('sully_point')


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


def turned_mouth(f, frac, at):
    """Where a mouth point lands once turn_head has mirrored the head."""
    y0, y1 = head_rows(f, frac)
    xs = np.where(f[y0:y1, :, 3].any(0))[0]
    return [int(xs[0] + xs[-1] - at[0]), at[1]]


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

json.dump(REACTIONS, open('sprites/reactions.json', 'w'), indent=2)
print(f'sprites/reactions.json: {len(REACTIONS)} sheets')
