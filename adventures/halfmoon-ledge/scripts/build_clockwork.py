#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the clockwork puzzle's things, drawn in code on the house
grid (480x270 game pixels, one sheet pixel = one game pixel at scale 2), no new picture. Run from the adventure folder
(make.py art runs it after build_sprites.py).

Reads:  backgrounds/source/lamp_low.png, watch_room_low.png, room_low.png (each room's own game pixels, for colours
        and for the painted hook it copies), sprites/keeper_strike.png (his hands-forward frame)
Writes (each sheet with its sidecar, advkit.sprites.save_sheet; `anchor` is where it stands, bottom-centre, in units):
  sprites/prop_clockwork.png    the lens's clockwork under the lamp: frame 0 run down with a bare square shaft, frames
                                1-4 the winding crank on the shaft at four turns of its handle
  sprites/prop_weight_tube.png  the weight tube down the watch room's wall, ceiling to floor: frame 0 its little door
                                shut, frame 1 open on the dark and the weight's chain
  sprites/prop_lantern_hook.png the storm lantern's S-hook on the lamp room's window post (the painted scissors' hook
                                on the far post, copied pixel for pixel)
  sprites/prop_twine.png        a hank of tarred twine on a nail over the chimney crate
  sprites/prop_shelf_books.png  the keeper's room shelf's painted green book recoloured to the other spines' brown (the
                                green Instructions live upstairs now; drawn over the painting, pass-through)
  sprites/keeper_reach.png      his hands-forward frame with the match taken out (hands at work at chin height)
  sprites/keeper_wind.png       two frames of it, the hands two pixels apart: turning a crank
  sprites/clockwork.json        the stand spots and hand offsets build_adventure.py reads, and the boxes of the watch
                                room's painted bookcase and its green book (build_room.py paints them)
  items/iron_hook.png, twine.png, hook_line.png, winding_crank.png   the icons
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
d = HERE
while os.path.dirname(d) != d and not os.path.isdir(os.path.join(d, 'tools', 'advkit')):
    d = os.path.dirname(d)
sys.path.insert(0, os.path.join(d, 'tools'))
from advkit import sprites as S
os.chdir(SCN)

def low(name):
    return np.asarray(Image.open(f'backgrounds/source/{name}_low.png').convert('RGB')).astype(int)
LAMP, WATCH, ROOM = low('lamp'), low('watch_room'), low('room')

def U(x, y):
    """A game pixel in 960x720 units (2 across, 8/3 down)."""
    return [round(x * 2, 1), round(y * 8 / 3, 1)]

PIX = {
    'k': (8, 8, 16),                                                 # outline (the rooms' near-black)
    'i': (24, 26, 38), 'I': (44, 48, 66), 'j': (76, 82, 108), 'J': (112, 118, 148),   # iron, dark to lit
    'b': (103, 73, 37), 'B': (150, 124, 84), 'y': (200, 189, 148), 'Y': (232, 222, 180),  # brass (the lens's ring)
    'w': (238, 232, 214), 'n': (6, 6, 12), 'c': (70, 70, 84), 'C': (120, 122, 136),  # dial face, the dark, chain
    'h': (92, 58, 34), 'H': (134, 88, 52),                           # a wooden handle
    't': (84, 62, 40), 'T': (124, 96, 62), 'u': (158, 128, 86),   # tarred twine
    'p': (66, 49, 41), 'P': (128, 97, 79), 'Q': (150, 115, 89),      # shelf wood (the keeper's room shelf's)
    'r': (70, 38, 27), 'R': (114, 70, 43), 'o': (141, 92, 59),       # leather spines
    'g': (20, 49, 29), 'G': (42, 70, 48), 'E': (72, 100, 78),        # the green Instructions
    'l': (196, 186, 160), 'L': (150, 140, 116),                      # page edges, a pale cloth spine
}
def pix(rows):
    a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                a[y, x] = (*PIX[ch], 255)
    return a
def paste(dst, src, x, y):
    m = src[..., 3] > 0
    dst[y:y + src.shape[0], x:x + src.shape[1]][m] = src[m]
def even(a):
    """Pad a sheet to an even width (so its bottom-centre anchor lands on a whole game pixel)."""
    if a.shape[1] % 2:
        a = np.concatenate([a, np.zeros((a.shape[0], 1, 4), np.uint8)], 1)
    return a
def save(cells, name, at, **kw):
    cells = [even(c) for c in cells]
    return S.save_sheet(cells, f'sprites/{name}.png', scale=2.0, anchor=at, frame_rate=0, **kw)

# ── the clockwork, lamp room: on the pedestal's collar just under the lens (where the real thing sits), its square
# winding shaft out to the right where his hands come from the floor's right side ──────────────────────────────────
CASE = ['kkkkkkkkkkkkkkkkkkkkkkkk',
        'kyYYYYYYYYYYYYYYYYYYYyBk',
        'kBbbbbbbbbbbbbbbbbbbbbbk',
        'kIjJjIIIIIkkkkkIIIIjJjIk',
        'kIjJjIIIIkwwwwwkIIIjJjIk',
        'kIjjjIIIkwwwwwwwkIIjjjIk',
        'kIiiiIIIkwwwkwwwkIIiiiIk',
        'kIiiiIIIkwwwkwwwkIIiiiIk',
        'kIjjjIIIkwwkwwwwkIIjjjIk',
        'kIjJjIIIIkwwwwwkIIIjJjIk',
        'kIjJjIIIIIkkkkkIIIIjJjIk',
        'kIiiiIIIIIIIIIIIIIIiiiIk',
        'kBbbbbbbbbbbbbbbbbbbbbbk',
        'kyYYYYYYYYYYYYYYYYYYYyBk',
        'kkkkkkkkkkkkkkkkkkkkkkkk']
CASE_X, CASE_Y = 228, 164                       # game pixels: its top-left, centred on the pedestal's axis (x 240: the
                                                # bell under the lens's ring, the collar and the column all centre there)
                                                # and on the bell's face, inside its outline (owner, Dec 22 2026: it sat
                                                # 10 pixels right of the axis, half off the bell)
SHAFT = (CASE_X + 24, CASE_Y + 6)               # the shaft's root on the case's right side
def clock_frame(turn=None):
    """turn None: the bare shaft; 0-3: the crank on it, its handle down, toward us, up, away."""
    W, H = CLOCK_W, 36
    a = np.zeros((H, W, 4), np.uint8)
    ox, oy = CLOCK_OX, CASE_Y - 12               # the sheet's top-left in game pixels
    paste(a, pix(CASE), CASE_X - ox, CASE_Y - oy)
    sx, sy = SHAFT[0] - ox, SHAFT[1] - oy
    paste(a, pix(['kkkk', 'yYBk', 'Bbbk', 'kkkk']), sx, sy - 1)          # the square shaft, brass
    # its bearing on the left side, the shaft's own brass cap, so the case reads balanced on the pedestal's axis
    # (the owner, Dec 22 2026: the shaft alone on the right made it look right-heavy)
    paste(a, pix(['kkkk', 'kBYy', 'kbbB', 'kkkk']), CASE_X - 4 - ox, sy - 1)
    if turn is None:
        return a
    hx, hy = sx + 4, sy + 1                     # the crank's boss on the shaft's end
    paste(a, pix(['kkk', 'kJk', 'kkk']), hx - 1, hy - 1)
    arm = {0: [(0, d) for d in range(1, 9)], 2: [(0, -d) for d in range(1, 9)],
           1: [(d // 2, d // 3) for d in range(1, 7)], 3: [(-(d // 2), -(d // 3)) for d in range(1, 5)]}[turn]
    for dx, dy in arm:
        paste(a, pix(['kjk']), hx + dx - 1, hy + dy)
    ex, ey = hx + arm[-1][0], hy + arm[-1][1]
    knob = {0: ['kkkk', 'kHhk', 'khHk', 'kHhk', 'kkkk'], 2: ['kkkk', 'kHhk', 'khHk', 'kHhk', 'kkkk'],
            1: ['kkkkk', 'kHHhk', 'khHhk', 'kHhhk', 'kkkkk'], 3: ['kkk', 'khk', 'kkk']}[turn]   # the handle: nearer, it reads bigger
    kn = pix(knob)
    paste(a, kn, ex - kn.shape[1] // 2 + (1 if turn == 1 else 0), ey + (1 if turn == 0 else (-4 if turn == 2 else 0)))
    return a
CLOCK_OX, CLOCK_W = CASE_X - 6, 48             # the sheet's left edge and width: the bearing, the case, the crank
clock_cells = [clock_frame()] + [clock_frame(t) for t in range(4)]
CLOCK_AT = U(CLOCK_OX + CLOCK_W / 2, CASE_Y - 12 + 36)
save(clock_cells, 'prop_clockwork', CLOCK_AT)

# ── the weight tube, watch room: down the wall between the window and the barometer, out of the ceiling and into
# the floor, iron like the spiral stair's column, with a little door at the height of his hands ─────────────────
TUBE_X, TUBE_TOP, TUBE_FOOT = 228, 36, 195      # its centre, where it leaves the ceiling boards, where it meets floor
DOOR_Y = 141                                    # the door's top row: his hands' height where he stands, a step clear
                                                # of the bookcase's kick board (the door was at 120 with the first case)
def tube_frame(open_):
    H = TUBE_FOOT - TUBE_TOP
    a = np.zeros((H, 20, 4), np.uint8)
    cx = 10                                      # sheet x of the centre (the sheet starts 10 left of it)
    body = 'kiIjjJJjIik'
    for y in range(H):
        for i, ch in enumerate(body):
            a[y, cx - 5 + i] = (*PIX[ch], 255)
    def flange(y):
        paste(a, pix(['kkkkkkkkkkkkk', 'kiIjJJJJjIiik', 'kkkkkkkkkkkkk']), cx - 6, y)
    flange(0)
    flange(56 - TUBE_TOP)                        # a joint, a band of the brickwork's height
    flange(H - 4)
    paste(a, pix(['kkkkkkkkkkkkkkk']), cx - 7, H - 1)              # the floor collar
    dy = DOOR_Y - TUBE_TOP
    if not open_:
        paste(a, pix(['kkkkkkkkk',
                      'kBYYYYYbk',
                      'kYjJJjIbk',
                      'kYJjjIibk',
                      'kYjIIIibk',
                      'kYjIIIiBk',
                      'kYjIIIiyk',
                      'kYjIIIiBk',
                      'kYjIIIibk',
                      'kYjIIIibk',
                      'kYiiiiibk',
                      'kbbbbbbbk',
                      'kkkkkkkkk']), cx - 4, dy)
    else:
        paste(a, pix(['kkkkkkkkk',
                      'kBnnnnnbk',
                      'kYnnncnbk',
                      'kYnnnCnbk',
                      'kYnnncnbk',
                      'kYnnnCnbk',
                      'kYnnncnbk',
                      'kYnnnCnbk',
                      'kYnnncnbk',
                      'kYnnnCnbk',
                      'kYnnncnbk',
                      'kbbbbbbbk',
                      'kkkkkkkkk']), cx - 4, dy)
        paste(a, pix(['kk', 'kY', 'YJ', 'Yj', 'Yj', 'YI', 'Yy', 'YI', 'YI', 'YI', 'Yi', 'bi', 'bb', 'kk']),
              cx - 7, dy - 1)                    # the door swung open on its left hinge, seen edge-on
    return a
TUBE_AT = U(TUBE_X, TUBE_FOOT)
save([tube_frame(False), tube_frame(True)], 'prop_weight_tube', TUBE_AT)

# ── the storm lantern's hook, lamp room: the painted scissors' hook on the far-left post, copied pixel for pixel
# onto the post right of the lens (the same iron, the same bend) ────────────────────────────────────────────────
src = LAMP[70:86, 25:43]
glass = (src[..., 1] > src[..., 0] + 8) & (src[..., 2] > src[..., 0] + 6) & (src.max(2) > 40)
hook = np.zeros((src.shape[0], src.shape[1], 4), np.uint8)
hook[~glass] = np.concatenate([src[~glass], np.full((int((~glass).sum()), 1), 255)], 1)
hook = S.crop_to_content(hook)
HOOK_X, HOOK_Y = 338, 136                       # its left on the post's right edge; its bottom at his hands' height
HOOK_AT = U(HOOK_X + hook.shape[1] / 2, HOOK_Y)
save([hook], 'prop_lantern_hook', [round(HOOK_X * 2 + even(hook).shape[1], 1), HOOK_AT[1]])

# ── the twine, watch room: a hank of tarred twine on a nail over the chimney crate (what the chimneys came tied in)
TWINE = ['....kk....',
         '...kJIk...',
         '...kkkk...',
         '..kuTTuk..',
         '.kuTkkTuk.',
         'kuTk..kTuk',
         'kTtk..ktTk',
         'kuTk..kTuk',
         'kTtk..ktTk',
         'kuTk..kTuk',
         'kTtk..ktTk',
         'kuTk..kTuk',
         'kTtkkkktTk',
         '.kTuTTuTk.',
         '.kktTtTkk.',
         '..kTkkTk..',
         '..kuk.kuk.',
         '..kk...kk.']
TWINE_X, TWINE_Y = 302, 144
tw = pix(TWINE)
save([tw], 'prop_twine', U(TWINE_X, TWINE_Y))

# ── the watch room's bookcase: painted (build_room.py merges a masked edit), so only its boxes are kept here ─────
CASE_BOX = [114, 149, 217, 223]                 # the low oak bookcase under the window: its top board to its plinth's foot
BOOK_BOX = [203, 158, 212, 183]                 # the green Instructions at the right end of its upper shelf

# ── the keeper's room shelf's green book, recoloured to the brown of the spines beside it ──────────────────────
bx0, by0, bx1, by1 = 300, 40, 340, 95
reg = ROOM[by0:by1, bx0:bx1]
green = (reg[..., 1] > reg[..., 0] + 4) & (reg[..., 1] > reg[..., 2])
lumi = reg.mean(2)
ramp = np.array([PIX['r'], PIX['R'], PIX['o'], (176, 120, 78)], float)
idx = np.clip(np.digitize(lumi, [40, 62, 84]), 0, 3)
patch = np.zeros((reg.shape[0], reg.shape[1], 4), np.uint8)
patch[green, :3] = ramp[idx[green]].astype(np.uint8)
patch[green, 3] = 255
ys, xs = np.nonzero(green)
patch = patch[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
px0, py1 = bx0 + xs.min(), by0 + ys.max() + 1
patch = even(patch)
save([patch], 'prop_shelf_books', U(px0 + patch.shape[1] / 2, py1))

# ── his hands forward at work: the strike frame without its match ────────────────────────────────────────────
strike = np.asarray(Image.open('sprites/keeper_strike.png').convert('RGBA')).copy()
strike[19:27, 50:57] = 0                        # the match and its flame above his fingers
reach = strike
wind = strike.copy()
band = strike[24:43, 44:].copy()                # forearms and hands, up two pixels: a turn of the crank
wind[22:41, 44:][band[..., 3] > 0] = band[band[..., 3] > 0]
S.save_sheet([reach], 'sprites/keeper_reach.png', scale=2.0, frame_rate=0, directions=['right'])
S.save_sheet([reach, wind], 'sprites/keeper_wind.png', scale=2.0, frame_rate=5, directions=['right'])
al = reach[..., 3] > 0
hand_rows = slice(24, 41)
xs_h = np.nonzero(al[hand_rows].any(0))[0]
hand_x = int(xs_h.max()) - 2                    # his fingertips' inside edge
hand_y = 32
FW, FH = reach.shape[1], reach.shape[0]
meta = {
    'reach_dx': round((hand_x + 0.5 - FW / 2) * 2),         # units right of his feet (facing right) his hands are
    'reach_dy': round((FH - hand_y) * 8 / 3),               # units above his feet
    'clock_shaft': U(SHAFT[0] + 4, SHAFT[1] + 1), 'tube_door': U(TUBE_X, DOOR_Y + 6), 'hook': U(HOOK_X + 4, HOOK_Y - 6),
    'twine': U(TWINE_X, TWINE_Y - 6), 'book_box': BOOK_BOX, 'shelf_box': CASE_BOX,
}
json.dump(meta, open('sprites/clockwork.json', 'w'), indent=2)

# ── the icons: drawn cell by cell and blown up eight times, like the others (about 200 pixels square) ───────────
ICONS = {
    'iron_hook': ['.....kkkk...',
                     '....kJjIik..',
                     '....kjk.kik.',
                     '.....k..kik.',
                     '........kik.',
                     '.......kiik.',
                     '......kjIk..',
                     '.....kjIk...',
                     '....kjIk....',
                     '...kjIk.....',
                     '..kjIk......',
                     '.kjik..kk...',
                     '.kjik.kik...',
                     '.kjiikjik...',
                     '..kiiiik....',
                     '...kkkk.....'],
    'twine': ['..kkkkkkk...',
              '.kuTTtTTuk..',
              'kuTtkkktTuk.',
              'kTtk...ktTk.',
              'kTk.....kTk.',
              'kTtk...ktTk.',
              'kuTtkkktTuk.',
              '.kuTTtTTuk..',
              '..kkkkkkkk..',
              '.......kTk..',
              '........kTk.',
              '.........kk.'],
    'hook_line': ['..kkkkkkk.......',
                  '.kuTTtTTuk......',
                  'kuTtkkktTuk.....',
                  'kTtk...ktTk.....',
                  'kTk.....kTk.....',
                  'kTtk...ktTk.....',
                  'kuTtkkktTuk.....',
                  '.kuTTtTTuk......',
                  '..kkkkkkkTk.....',
                  '.........kTk....',
                  '..........kTk...',
                  '...........kTkk.',
                  '...........kjIik',
                  '...........kjkik',
                  '..........kjk.k.',
                  '.........kjk....',
                  '..kk....kjk.....',
                  '.kik...kjk......',
                  '.kjiikkjk.......',
                  '..kiiiik........',
                  '...kkkk.........'],
    'winding_crank': ['kkkkk.........',
                      'kBYBk.........',
                      'kbkbk.........',
                      'kBYBk.........',
                      'kkjkk.........',
                      '..kjk.........',
                      '..kjk.........',
                      '..kjk.........',
                      '..kjk.........',
                      '..kjk.........',
                      '..kjk.........',
                      '..kjkkkkkkk...',
                      '..kjJJJJJjjk..',
                      '...kkkkkkkjkk.',
                      '.........khHk.',
                      '.........kHhk.',
                      '.........khHk.',
                      '.........kHhk.',
                      '..........kk..'],
}
for name, rows in ICONS.items():
    a = pix(rows)
    side = max(a.shape[:2]) + 2
    sq = np.zeros((side, side, 4), np.uint8)
    paste(sq, a, (side - a.shape[1]) // 2, (side - a.shape[0]) // 2)
    k = max(1, 200 // side)
    Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')
print('clockwork', CLOCK_AT, 'tube', TUBE_AT, 'hook', HOOK_AT, 'books patch', px0, py1, meta)
