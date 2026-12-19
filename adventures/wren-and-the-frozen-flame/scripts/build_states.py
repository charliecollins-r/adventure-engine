#!/usr/bin/env python3
"""Wren and the Frozen Flame: the rooms' changed states, as sprites over the paintings.

    barn_open      backgrounds/raw/barn_open.png: the den with the big barn doors repainted standing open on the
                   sunny yard (prompts/barn_open_edit.txt, the den with the doors masked magenta attached)
    cabinet_open   backgrounds/raw/cabinet_open.png: the workshop with the herb cabinet's doors open
                   (prompts/cabinet_open_edit.txt; try 1 ignored the mask and was thrown away)
    hearth_fire    drawn by code: a small pixel fire on the den hearth's logs, eight frames

An edit re-renders the whole picture, so only its masked area is kept (scripts/layout.py EDITS, grown a little so a
door swung out past the mask still comes along): it is read on its own grid like the rooms (advkit.pixgrid, never
averaged), lined up on the room's game pixels by the integer shift that matches best, and cut out where it differs
from the room. Each is saved at scale 2.0 (one sheet pixel is one game pixel) with its sidecar, and
scripts/states.json gives the adventure its bottom-centre position in the 960x720 space.

    python3 adventures/wren-and-the-frozen-flame/scripts/build_states.py
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import pixgrid as P, sprites as S
from layout import EDITS, STATE_RAW

GAME = (480, 270)
UX, UY = 960 / 480, 720 / 270
RAW_W, RAW_H = 1376, 768
GROW = {'barn_open': 4, 'cabinet_open': 6}       # game pixels the mask grows by
out = {}


def low(room):
    return np.asarray(Image.open(os.path.join(SCN, f'backgrounds/source/{room}_low.png')).convert('RGB')).astype(int)


def shift(a, dy, dx):
    """a moved by (dy, dx) with nothing wrapping round the edges (np.roll would carry the right edge to the left)."""
    out = np.zeros_like(a)
    h, w = a.shape[:2]
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def place(key, rgba, x0, y0, **extra):
    """Save a cut-out whose top-left is at game pixel (x0, y0); record its bottom-centre position."""
    h, w = rgba.shape[:2]
    rel = f'sprites/{key}.png'
    spr = S.save_sheet([rgba], os.path.join(SCN, rel), frame_rate=extra.pop('frame_rate', 0), scale=2.0,
                       file=rel, **extra)
    out[key] = {'sprite': spr, 'position': {'x': round((x0 + w / 2) * UX, 1), 'y': round((y0 + h) * UY, 1)},
                'box': [int(x0), int(y0), int(x0 + w), int(y0 + h)]}
    print(f'  {key}: {w}x{h} at game ({x0}, {y0})')


for key, e in EDITS.items():
    room = low(e['room'])
    raw = P.load(os.path.join(SCN, STATE_RAW[key]))
    edit = P.fit(P.sample(raw, *P.grid_of(raw)), GAME).astype(int)[..., :3]
    # the mask, in game pixels, grown by GROW
    m = Image.new('L', GAME, 0)
    ImageDraw.Draw(m).polygon([(x * GAME[0] / RAW_W, y * GAME[1] / RAW_H) for x, y in e['poly']], fill=255)
    mask = np.asarray(m) > 0
    g = GROW[key]
    grown = mask.copy()
    for dy in range(-g, g + 1):
        for dx in range(-g, g + 1):
            grown |= shift(mask, dy, dx)
    # line the edit up on the room by the best integer shift, judged outside the mask
    best = None
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            sh = np.roll(np.roll(edit, dy, 0), dx, 1)
            err = np.abs(sh - room).sum(2)[~grown][::3].mean()
            if best is None or err < best[0]:
                best = (err, dx, dy)
    _, dx, dy = best
    edit = np.roll(np.roll(edit, dy, 0), dx, 1)
    changed = (np.abs(edit - room).max(2) > 36) & grown
    # fill pinholes inside the change and drop specks outside it (3x3 majority, twice)
    for _ in range(2):
        n = sum(shift(changed, a, b).astype(int) for a in (-1, 0, 1) for b in (-1, 0, 1))
        changed = ((n >= 5) | (changed & (n >= 3))) & grown
    ys, xs = np.nonzero(changed)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = edit[y0:y1, x0:x1]
    rgba[..., 3] = np.where(changed[y0:y1, x0:x1], 255, 0)
    print(f'{key}: shift ({dx}, {dy}), {int(changed.sum())} pixels changed')
    place(key, rgba, int(x0), int(y0), pass_through=True, filter='none',
          edge_ok=['left', 'right', 'top', 'bottom'])        # a cut-out of the room: its edges are the cut

# the hearth fire: flames on the den's logs (game pixels: the logs lie at about x 306-338, y 186-196)
FW, FH = 34, 30
FLAME = [(110, 24, 18), (196, 52, 20), (240, 112, 28), (255, 178, 52), (255, 232, 140)]
rng = np.random.default_rng(7)
frames = []
cols = np.arange(FW)
base = 6 + 10 * np.exp(-((cols - FW / 2) / (FW / 3.2)) ** 2)         # flame height per column, tallest mid-fire
for i in range(8):
    f = np.zeros((FH, FW, 4), np.uint8)
    tongue = base + 6 * np.sin(cols * 0.7 + i * 0.8) * np.exp(-((cols - FW / 2) / (FW / 2.4)) ** 2) \
        + rng.integers(-2, 3, FW)
    tongue = np.clip(tongue, 2, FH - 3)
    for x in range(2, FW - 2):
        hgt = int(tongue[x])
        for y in range(hgt):
            k = y / max(hgt, 1)                      # 0 at the logs, 1 at the tip
            shade = 3 if k < 0.25 else 2 if k < 0.6 else 1 if k < 0.85 else 0
            if abs(x - FW / 2) < FW / 6 and k < 0.45:
                shade = 4                            # the white-hot heart
            f[FH - 1 - y, x] = (*FLAME[shade], 255)
    for _ in range(2):                               # a spark or two above
        sx, sy = rng.integers(8, FW - 8), rng.integers(1, 8)
        f[sy, sx] = (*FLAME[3], 255)
    frames.append(f)
S.save_sheet(frames, os.path.join(SCN, 'sprites/hearth_fire.png'), frame_rate=8, scale=2.0,
             file='sprites/hearth_fire.png', pass_through=True, filter='none')
spr = json.load(open(os.path.join(SCN, 'sprites/hearth_fire.json')))
x0, y0 = 322 - FW // 2, 196 - FH
out['hearth_fire'] = {'sprite': spr, 'position': {'x': round((x0 + FW / 2) * UX, 1), 'y': round((y0 + FH) * UY, 1)},
                      'box': [x0, y0, x0 + FW, y0 + FH]}
print(f'  hearth_fire: {FW}x{FH}, 8 frames')

with open(os.path.join(HERE, 'states.json'), 'w', encoding='utf-8') as fh:
    json.dump(out, fh, indent=2)
    fh.write('\n')
print('wrote scripts/states.json')
