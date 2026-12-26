#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the clockwork puzzle's things, drawn in code on the house
grid (480x270 game pixels, one sheet pixel = one game pixel at scale 2), no new picture. Run from the adventure folder
(make.py art runs it after build_sprites.py).

Reads:  backgrounds/source/lamp_low.png, watch_room_low.png, room_low.png (each room's own game pixels, for colours
        and for the painted hook it copies), sprites/keeper_strike.png (his hands-forward frame)
Writes (each sheet with its sidecar, advkit.sprites.save_sheet; `anchor` is where it stands, bottom-centre, in units):
  sprites/prop_clockwork.png    the lens's clockwork under the lamp: frame 0 run down with a bare square shaft, frames
                                1-4 the winding crank on the shaft at four turns of its handle
  sprites/prop_clockwork_lit.png the same frames warmed in the lit lamp's light
  sprites/prop_weight_tube.png  the weight tube down the watch room's wall, ceiling to floor: frame 0 its little door
                                shut, frame 1 open on the dark and the weight's chain
  sprites/prop_lantern_hook.png the storm lantern's S-hook on the lamp room's window post (the painted scissors' hook
                                on the far post, copied pixel for pixel)
  sprites/prop_lantern_hook_lit.png the same hook caught in the lit lamp's light (warmed, its outline kept)
  sprites/prop_twine.png        a hank of tarred twine on a nail over the chimney crate
  sprites/prop_book_gap.png     the watch room shelf's dark back where the green Instructions stand, shown while
                                he holds them (polish round 6)
  sprites/prop_shelf_books.png  the keeper's room shelf's painted green book recoloured to the other spines' brown (the
                                green Instructions live upstairs now; drawn over the painting, pass-through)
  sprites/keeper_reach.png      his hands-forward frame with the match taken out (hands at work at chin height)
  sprites/keeper_reach_in*.png, keeper_reach_low*.png   the reach leant into the lens door or over the stove top, the
                                far forearm carried out in the far sleeve's own shading (polish round 4)
  sprites/keeper_reach_up.png   the reach raised to the keeper's-room window's sash (polish round 4)
  sprites/keeper_pour_in.png    the fill at the lamp: the full can on its side in his fists, its spout at the font's
                                filler from LAMP_SPOT (polish round 4)
  sprites/keeper_pour_lamp*.png, keeper_pour_stove*.png   the same tipped can over the keeper's room's reading lamp and
                                the stove top (polish round 8): `_held` tipped with no oil yet, else the oil running
  sprites/keeper_wind.png       two frames of it, the hands two pixels apart, the crank's handle in his fists and its
                                arm out to the shaft: turning a crank
  sprites/keeper_fish.png       his hands raised over the weight tube's open door, the twine from his grip into its
                                dark: paying out and drawing up hand over hand (four frames)
  sprites/keeper_crank.png      the crank fished up, hanging from his fist
  sprites/keeper_book.png       his reach frame with the green Instructions in his hands: shut, then open on its pages
  sprites/keeper_book_low.png, keeper_book_low_empty.png   his forearms lowered to his belt, the shut book in them over
                                the watch room case's slot, then empty as it is back on the shelf (polish round 8)
  sprites/keeper_in_gale.png    his idle with the gale in it (the gallery's own set): four frames a row, the coat's back
                                skirt flapping out and his beard blown back, in whole pixels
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
# polish round 5: every keeper sheet drawn here is saved free of the key's own blue (advkit.sprites.no_key_blue): a prop
# pasted into his hands (the kipper, the can) can bring a keyed edge of its own
_save_sheet = S.save_sheet
def _clean_keeper_sheet(cells, out, *a, **kw):
    if os.path.basename(out).startswith('keeper_'):
        nested = len(cells) and isinstance(cells[0], (list, tuple))
        cells = [[S.no_key_blue(c) for c in r] for r in cells] if nested else [S.no_key_blue(c) for c in cells]
    return _save_sheet(cells, out, *a, **kw)
S.save_sheet = _clean_keeper_sheet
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
    'v': (19, 48, 20), 'V': (31, 62, 31), 'W': (80, 114, 53), 'Z': (112, 138, 77),   # the shelf's Instructions, as painted
    'q': (124, 116, 102),                                            # a row of print on the book's cream page
    'F': (209, 147, 132), 'f': (184, 121, 104), 'e': (108, 49, 35),  # his hand: lit knuckles, skin, the shaded heel
    'z': (240, 206, 110), 'X': (204, 156, 58), 'x': (126, 88, 28),   # the brass key: lit, brass, dark brass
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
def put_cells(a, cells):
    """cells: {(x, y): PIX letter}; each outlined in one pass where it meets the clear, then drawn."""
    H_, W_ = a.shape[:2]
    for (x, y) in cells:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in cells and 0 <= q[0] < W_ and 0 <= q[1] < H_ and a[q[1], q[0], 3] == 0:
                    a[q[1], q[0]] = (*PIX['k'], 255)
    for (x, y), ch in cells.items():
        if 0 <= x < W_ and 0 <= y < H_:
            a[y, x] = (*PIX[ch], 255)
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
PIX['g!'] = (255, 250, 228)                          # a glint: the brightest pixel on the brass and the dial's glass
# the dial's face (round 23, the panel: its pure white was the brightest thing in the dark lamp room): an old
# enamel graded to about 60%, under the lit lens's glass and the flame, with its glints a step down to match
PIX['dial'] = (146, 140, 126)
def case_cells():
    """The clockwork's case, 26x18 game pixels (Dec 22 2026, round 19: the first was 24x15 with a 7-pixel dial and
    read as a sticker at 100%): iron between brass bands, a brass escapement wheel on its left, and a big white dial
    in a brass ring with two hands and a glint on its glass, centred on the pedestal's axis."""
    W, H = 26, 18
    a = np.zeros((H, W, 4), np.uint8)
    def put(x, y, ch):
        if 0 <= x < W and 0 <= y < H:
            a[y, x] = (*PIX[ch], 255)
    for y in range(H):
        for x in range(W):
            edge = x in (0, W - 1) or y in (0, H - 1)
            ch = 'k' if edge else 'Y' if y == 1 else 'B' if y in (2, H - 2) else 'b' if y == H - 3 else 'I'
            if not edge and x in (1, W - 2):
                ch = 'B' if y in (1, 2, H - 3, H - 2) else 'j'
            put(x, y, ch)
    # the escapement wheel, brass, half showing on the left panel
    for y in range(4, 14):
        for x in range(2, 9):
            r = ((x - 4.5) ** 2 + (y - 8.5) ** 2) ** 0.5
            if r < 1.2: put(x, y, 'k')
            elif r < 2.6: put(x, y, 'b')
            elif r < 3.3: put(x, y, 'B')
            elif r < 4.0 and (round((x + y) * 1.3) % 2 == 0): put(x, y, 'y')
    # the dial: outline, brass ring, white face
    cx, cy = 15.5, 8.5
    for y in range(H):
        for x in range(10, W - 1):
            r = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if r < 4.6: put(x, y, 'dial')
            elif r < 5.6: put(x, y, 'B' if y > cy else 'y')
            elif r < 6.4 and 0 < y < H - 1: put(x, y, 'k')
    for x, y in [(15, 8), (16, 8), (15, 7), (15, 6), (15, 5), (16, 9), (17, 10), (18, 10)]:   # the hands: twelve and twenty past four
        put(x, y, 'k')
    put(14, 2, 'y'); put(13, 3, 'y'); put(13, 5, 'C')                                # the glint on the ring and the glass
    for x, y in [(16, 13), (14, 13)]:
        put(x, y, 'c')                                                                 # a tick mark at the six's sides
    return a
CASE_X, CASE_Y = 227, 162                       # game pixels: its top-left, centred on the pedestal's axis (x 240: the
                                                # bell under the lens's ring, the collar and the column all centre there)
                                                # and on the bell's face, inside its outline (owner, Dec 22 2026: it sat
                                                # 10 pixels right of the axis, half off the bell)
SHAFT = (CASE_X + 26, CASE_Y + 7)               # the shaft's root on the case's right side
def clock_frame(turn=None):
    """turn None: the bare shaft; 0-3: the crank on it, its handle down, toward us, up, away."""
    W, H = CLOCK_W, 36
    a = np.zeros((H, W, 4), np.uint8)
    ox, oy = CLOCK_OX, CASE_Y - 12               # the sheet's top-left in game pixels
    paste(a, case_cells(), CASE_X - ox, CASE_Y - oy)
    sx, sy = SHAFT[0] - ox, SHAFT[1] - oy
    paste(a, pix(['kkkkk', 'kyYBk', 'kYBbk', 'kBbbk', 'kkkkk']), sx, sy - 2)   # the square shaft, brass, a glint on top
    a[sy - 1, sx + 2] = (*PIX['g!'], 255)
    # its bearing on the left side, the shaft's own brass cap, so the case reads balanced on the pedestal's axis
    # (the owner, Dec 22 2026: the shaft alone on the right made it look right-heavy)
    paste(a, pix(['kkkk', 'kBYy', 'kbbB', 'kkkk']), CASE_X - 4 - ox, sy - 1)
    if turn is None:
        return a
    hx, hy = sx + 5, sy                         # the crank's boss on the shaft's end
    # the crank (round 20, the Director: the 1-pixel arm read as a stub): a brass boss on the shaft, a flat iron arm two
    # pixels thick lit on its upper edge, and a wooden handle standing out of its end with a brass ferrule; drawn as
    # masks and outlined in one pass so the parts join without inner lines
    col = {}
    def disc(cx, cy, r, ch):
        for y in range(int(cy - r) - 1, int(cy + r) + 2):
            for x in range(int(cx - r) - 1, int(cx + r) + 2):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    col[(x, y)] = ch
    end = {0: (0, 9), 1: (6, 4), 2: (0, -9), 3: (-5, -3)}[turn]
    n = max(abs(end[0]), abs(end[1]))
    for t in range(n + 1):
        x, y = hx + round(end[0] * t / n), hy + round(end[1] * t / n)
        for dx, dy in ((0, 0), (1, 0) if abs(end[1]) >= abs(end[0]) else (0, 1)):
            lit = (dx == 0) if abs(end[1]) >= abs(end[0]) else (dy == 0)
            # polish round 4 (the reviewer: the blue iron arm stood out cold beside the lit lens): brass, lit on its
            # upper edge, as his winding sheet draws it
            col[(x + dx, y + dy)] = 'y' if lit else 'B'
    ex, ey = hx + end[0], hy + end[1]
    # the handle: a grip toward us (turn 1 nearer, longer; turn 3 away, short), a ferrule where it meets the arm
    grip = {0: [(1, 0), (2, 0), (3, 0), (4, 0)], 1: [(1, 1), (2, 1), (2, 2), (3, 2), (4, 3)],
            2: [(1, 0), (2, 0), (3, 0), (4, 0)], 3: [(1, 0), (2, 0)]}[turn]
    col[(ex, ey)] = 'B'; col[(ex + 1, ey)] = 'y'
    for k_, (dx, dy) in enumerate(grip):
        for w in (0, 1):
            col[(ex + dx + (0 if turn != 1 else 0), ey + dy + w)] = 'H' if w == 0 else 'h'
    disc(hx + 0.5, hy + 0.5, 1.6, 'B')
    col[(hx, hy)] = 'Y'
    H_, W_ = a.shape[:2]
    for (x, y), ch in col.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in col and 0 <= q[0] < W_ and 0 <= q[1] < H_:
                    a[q[1], q[0]] = (*PIX['k'], 255)
    for (x, y), ch in col.items():
        if 0 <= x < W_ and 0 <= y < H_:
            a[y, x] = (*PIX[ch], 255)
    a[hy - 1, hx] = (*PIX['g!'], 255)            # the boss's glint
    return a
CLOCK_OX, CLOCK_W = CASE_X - 6, 50             # the sheet's left edge and width: the bearing, the case, the crank
clock_cells = [clock_frame()] + [clock_frame(t) for t in range(4)]
CLOCK_AT = U(CLOCK_OX + CLOCK_W / 2, CASE_Y - 12 + 36)
save(clock_cells, 'prop_clockwork', CLOCK_AT)
# the same frames in the lit lamp's light (polish round 4, the reviewer: once the lamp caught the pedestal, the lens and
# Amos went gold and the clockwork kept the dark room's navy, pasted on): its iron and brass warmed and lifted as the
# lantern hook's are, the outline kept dark (build_adventure.py shows it once the flame is lit)
def lit_grade(cell):
    c = cell.copy()
    m = (c[..., 3] > 0) & (c[..., :3].astype(int).sum(2) > 3 * 30)
    rgb = c[..., :3].astype(float)
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    lit = np.clip(0.6 * rgb + 0.4 * lum[..., None] * np.array([1.25, 1.05, 0.75]) + 18, 0, 255)   # toward the room's tan
    c[..., :3] = np.where(m[..., None], np.minimum(np.round(lit / 4) * 4, 252), rgb).astype(np.uint8)
    return c
save([lit_grade(c) for c in clock_cells], 'prop_clockwork_lit', CLOCK_AT)

# ── the weight tube, watch room: down the wall between the window and the barometer, out of the ceiling and into
# the floor, iron like the spiral stair's column, with a little door at the height of his hands ─────────────────
TUBE_X, TUBE_TOP, TUBE_FOOT = 228, 36, 195      # its centre, where it leaves the ceiling boards, where it meets floor
DOOR_Y = 130                                    # the door's top row: his hands' height where he stands, a step clear
                                                # of the bookcase's plinth (the door was at 120 with the first case)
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
# one warm glint on the hook's top bend (round 22, the Director: unlit it was a black squiggle that didn't read as a
# thing to take): the topmost pixel inside its outline catches the lamp-room's dark a little
_hy, _hx = np.nonzero(hook[..., 3] > 0)
_inner = [(y, x) for y, x in zip(_hy, _hx) if hook[y, x, :3].astype(int).sum() > 3 * 30]
if _inner:
    _gy, _gx = min(_inner)
    hook[_gy, _gx, :3] = (176, 140, 92)
save([hook], 'prop_lantern_hook', [round(HOOK_X * 2 + even(hook).shape[1], 1), HOOK_AT[1]])
# the same hook in the lit room (round 21, the Director: a black squiggle beside the lit lens): its iron caught by the
# lamp a few feet away, warmed and lifted, the darkest pixels kept as its outline
hk = even(hook).copy()
m = hk[..., 3] > 0
rgb = hk[..., :3].astype(float)
lumh = rgb.mean(2)
lit_rgb = np.clip(rgb * np.array([2.1, 1.7, 1.1]) + np.array([46, 30, 6]), 0, 255)
rgb = np.where(m[..., None], np.round(lit_rgb / 4) * 4, rgb)
hk[..., :3] = rgb.astype(np.uint8)
save([hk], 'prop_lantern_hook_lit', [round(HOOK_X * 2 + hk.shape[1], 1), HOOK_AT[1]])

# ── the twine, watch room: a hank of tarred twine on a nail over the chimney crate (what the chimneys came tied in).
# Round 22 (the Director: it read as a pale tan loop with two tails, a strap more than twine): a coiled hank in dark
# tar browns, its turns marked across the coil and its two ends tucked under, so it reads as line wound for storing
# Round 23 (the panel: still a gold ring): three turns of tarred line in black-browns (TAR), hung from the nail and
# falling in loops of three lengths, each a strand one pixel wide with the dark between the turns, so it reads as a
# hank of coiled line on the wall
TAR = {'a': (56, 40, 27), 'A': (88, 64, 42), '^': (120, 92, 62)}   # tar black-brown, its lit side, a glint of wear
PIX.update(TAR)
def twine_hank():
    W, H = 13, 20
    cells = {(6, 0): 'k', (6, 1): 'J', (7, 1): 'I'}                 # the nail's head and shank
    def inside(x, y, bottom, half):
        cy, ry = (3 + bottom) / 2, (bottom - 3) / 2
        return y >= 3 and ((x - 6) / half) ** 2 + ((y - cy) / ry) ** 2 <= 1.0
    for i, (bottom, half) in enumerate(((11, 2.6), (14, 3.8), (18, 5.2))):   # three turns, the outer longest
        for y in range(3, bottom + 1):
            for x in range(W):
                if inside(x, y, bottom, half) and not all(inside(x + dx, y + dy, bottom, half)
                                                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    cells.setdefault((x, y), 'A' if x < 6 or (i == 2 and y > bottom - 2) else 'a')
    for x in range(5, 8):                                            # where they hang gathered on the nail
        cells[(x, 2)] = 'a'
    cells[(5, 3)] = '^'; cells[(3, 8)] = '^'                         # wear on the turns
    a = np.zeros((H + 1, W, 4), np.uint8)
    put_cells(a, cells)
    return a
TWINE_X, TWINE_Y = 302, 128 + 21               # the nail where it was (the hank 21 rows tall hangs below it)
tw = twine_hank()
save([tw], 'prop_twine', U(TWINE_X, TWINE_Y))

# ── the watch room's bookcase: painted (build_room.py merges a masked edit), so only its boxes are kept here ─────
CASE_BOX = [117, 150, 216, 220]                 # the low oak bookcase under the window: its top board to its plinth's foot
BOOK_BOX = [196, 158, 208, 177]                 # the green Instructions at the right end of its upper shelf
# the gap they leave on the shelf (polish round 6, the reviewer: the painted green spine stayed on the shelf beside the
# open book in his hands): the shelf's own dark back where the book stood, each row the back wall's pixels from the
# empty run of shelf left of the brown books (x 166-173, so its grain and shading carry on), the shadow under the top
# board, a darker inner corner against the case's side and the shelf's lit front edge under it. Shown only while he
# holds the book (build_adventure.py: the book poses' `also`), so it goes back on the shelf with the pose's end.
GAP_X0, GAP_X1, GAP_Y0, GAP_Y1 = 194, 210, 157, 178          # x 196-209, rows 157-177: the book and its outline
GAP_IN = 196                                                   # left of it only the book's green-tinted edge pixels
def book_gap():
    a = np.zeros((GAP_Y1 - GAP_Y0, GAP_X1 - GAP_X0, 4), np.uint8)
    for y in range(GAP_Y0, GAP_Y1):
        for x in range(GAP_X0, GAP_X1):
            if x < GAP_IN:                                    # the brown book's edge, kept but for the green's fringe
                r, g, b = (int(v) for v in WATCH[y, x])
                if g > r + 6 and g > b:
                    a[y - GAP_Y0, x - GAP_X0] = (8, 3, 0, 255)
                continue
            if y == GAP_Y0:
                c = (8, 3, 0)                                 # the shadow under the top board
            elif y == GAP_Y0 + 1:
                c = (26, 21, 19)
            elif y == GAP_Y1 - 2:
                c = (20, 12, 9)                               # the shadow at the back's foot
            elif y == GAP_Y1 - 1:
                c = (52, 43, 37)                              # the shelf board's top
            else:
                c = tuple(int(v) for v in WATCH[y, 166 + (x - GAP_IN) % 8])
                if x == GAP_IN:
                    c = tuple(int(v * 0.62) for v in c)       # the brown book's shadow on the back
                elif x >= GAP_X1 - 2:
                    c = tuple(int(v * 0.45) for v in c)       # the inner corner against the case's side
            a[y - GAP_Y0, x - GAP_X0] = (*c, 255)
    return a
save([book_gap()], 'prop_book_gap', U((GAP_X0 + GAP_X1) / 2, GAP_Y1))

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

def lift(src, dy, x0=47):
    """His forearms and hands raised `dy` game pixels: everything right of his coat's edge (x0) from the shoulder
    down to the elbow moved up whole, so the sleeve stays one piece."""
    a = src.copy()
    arm = src[20:54, x0:].copy()
    a[20:54, x0:] = 0
    m = arm[..., 3] > 0
    a[20 - dy:54 - dy, x0:][m] = arm[m]
    return a
def fist_bottom(a, x):
    """The lowest pixel of his hands in column x (rows 8-44), where a line hangs from his grip."""
    ys = np.nonzero(a[8:45, x, 3] > 0)[0]
    return 8 + int(ys.max())

# winding (round 23, the panel: his fists hovered 10-15 game pixels over the knob of a crank drawn twice, once by the
# clockwork and once by this sheet, at two places). One crank now, drawn here on the real shaft: the clockwork shows its
# bare shaft through the pose, and this sheet draws the boss on the shaft's end (KNOB_AXIS, measured from SHAFT and the
# stand spot below, the way the engine places a mirrored frame), the iron arm from it to the knob and the handle through
# his fists, which are carried on the knob: each frame's fists sit on the knob's row. Seen side on the crank turns in
# the plane across the shaft, so the knob rises and falls (since polish round 3 seen a little from the front, WIND_K);
# his hands are drawn WIND_DX pixels back toward him so the arm shows between his front fist and the boss.
def reach_offsets(a):
    """Units right of (facing right) and above his feet that his reaching hands are: clockwork.json's reach_dx/dy."""
    xs = np.nonzero((a[..., 3] > 0)[24:41].any(0))[0]
    return round((int(xs.max()) - 2 + 0.5 - a.shape[1] / 2) * 2), round((a.shape[0] - 32) * 8 / 3)
def half_up(v):
    return int(np.floor(v + 0.5))                      # JavaScript's Math.round
def wind_axis(fw, fh):
    """The shaft's axis in the wind sheet's own pixels (facing right; the game mirrors it), where build_adventure.py
    stands him (CLOCK_SPOT: reach_spot of the shaft, facing left) and the engine draws the frame: its left edge and
    feet rounded to the game grid (pixelArt.ts useGridSnap), the mirror about the frame's middle."""
    rdx, rdy = reach_offsets(reach)
    shaft_u = U(SHAFT[0] + 5, SHAFT[1])
    feet = (shaft_u[0] + 4 + rdx, round(shaft_u[1]) + rdy)
    left, foot = half_up((feet[0] - fw) / 2), half_up(feet[1] * 3 / 8)
    return left + fw - 1 - (SHAFT[0] + 6), SHAFT[1] - (foot - fh)
def shift_hands(src, dx, x0=47):
    """His forearms and hands moved `dx` game pixels sideways (the part right of his coat's edge, x0, from the
    shoulder to the elbow), the way lift() moves them up."""
    if dx == 0:
        return src.copy()
    a = src.copy()
    arm = src[20:54, x0:].copy()
    a[20:54, x0:] = 0
    m = arm[..., 3] > 0
    ys, xs = np.nonzero(m)
    xs2 = xs + dx
    ok = (xs2 >= 0) & (xs2 < arm.shape[1])
    a[20 + ys[ok], x0 + xs2[ok]] = arm[ys[ok], xs[ok]]
    return a
# polish round 2 (his fists circled 7-15 game pixels off the shaft, the crank barely seen in the dark room): his front
# fist on the handle by the boss (WIND_DX -2, was -4), the crank's arm in lit brass, not dark iron
# polish round 3 (the reviewer: the crank still not seen in his hands): the frame padded WIND_PAD pixels each side, so
# the boss and the arm's lit edge on the frame's last column are no longer cut off, the throw a pixel longer, and the
# arm three pixels wide (dark, lit, glint) outlined against the dark room
# polish round 8 (the reviewer: his fists sat 3-4 game pixels short of the turning handle, toward him): carried
# WIND_OUT pixels further out on every frame, so the handle is in his fists through the whole turn; out past his own
# reach the sleeve is carried out to them as lean_reach does (shift_hands would part it from the coat)
WIND_DX, WIND_PAD, WIND_OUT = -2, 2, 3
WIND_K = ((0, -5), (3, -3), (3, 3), (0, 5), (-3, 3), (-3, -3))   # the knob round the shaft, one turn (kx, ky)
def crank_turn(kx, ky, bx, by):
    """His fists on the knob, (kx, ky) game pixels from the shaft's axis at sheet (bx, by): right (+) or left (-) and
    below (+) or above (-). Polish round 3 (the reviewer: the crank still not seen in his hands, "Ninety turns" with
    nothing turning): the crank seen a little from the front, so the knob goes round an ellipse about the boss (the
    arm a slanting brass bar that sweeps round, not a stub sliding up and down behind his fists), his fists carried
    round with it, and the wooden handle run from the knob back into his front fist."""
    dx = WIND_DX + min(kx, 0) + WIND_OUT
    if dx < 0:
        a = shift_hands(lift(reach, -ky), dx)
        pad = np.zeros((a.shape[0], WIND_PAD, 4), np.uint8)
        a = np.concatenate([pad, a, pad], 1)
    else:                                             # out past his own reach: the sleeve carried out to the hands
        a = lean_reach(reach, 0, dx, -ky)[0][:, PAD - WIND_PAD:PAD + reach.shape[1] + WIND_PAD].copy()
    c = {}
    n = max(abs(kx), abs(ky), 1)
    for t in range(n + 1):                             # the arm, boss to knob, two pixels wide, lit on its near edge
        x, y = bx + round(kx * t / n), by + round(ky * t / n)
        c[(x, y)] = 'y'; c[(x + 1, y)] = 'B'
    kxx, kyy = bx + kx, by + ky
    x = kxx - 1                                        # the wooden handle, from the knob back into his front fist
    while x > 40 and a[kyy, x, 3] == 0 and a[kyy + 1, x, 3] == 0:
        c[(x, kyy)] = 'H'; c[(x, kyy + 1)] = 'h'
        x -= 1
    c[(kxx, kyy)] = 'Y'; c[(kxx + 1, kyy)] = 'B'      # the knob's brass ferrule
    keep = {q: ch for q, ch in c.items() if a[q[1], q[0], 3] == 0}   # behind his fists
    for (x, y) in [(bx, by - 1), (bx + 1, by - 1), (bx - 1, by), (bx, by), (bx + 1, by), (bx, by + 1), (bx + 1, by + 1)]:
        keep[(x, y)] = 'B'                             # the boss on the shaft's end, over the arm's root
    keep[(bx, by)] = 'Y'; keep[(bx, by - 1)] = 'g!'
    put_cells(a, keep)
    return a
KNOB_AXIS = wind_axis(reach.shape[1] + 2 * WIND_PAD, reach.shape[0])
# (the wind sheet is saved further down, once lean_reach is defined: crank_turn carries the sleeve out with it)

# his hands gripping the gallery rail for the warning (round 23, the panel: his fists rested on the rail's top): the
# reach frame with his forearms let down so the rail's top bar runs through the middle of both fists (it is painted
# behind him, so it goes into each fist and out the other side), the front fist a pixel lower where the rail falls
# away to the right. Measured on the gallery at RAIL_SPOT (build_adventure.py): the bar's top at about y 160-163.
def gripping(drop=3):
    a = lift(reach, -drop)
    front = a[20:60, 57:].copy()                        # the front fist and its wrist, one more pixel down
    a[20:60, 57:] = 0
    m = front[..., 3] > 0
    a[21:61, 57:][m] = front[m]
    return a
GRIP = gripping()
_fy, _fx = np.nonzero((GRIP[20:70, 57:, 3] > 0) & (GRIP[20:70, 57:, 0].astype(int) > 150)
                      & (GRIP[20:70, 57:, 0].astype(int) > GRIP[20:70, 57:, 2].astype(int) + 40))   # the front fist's skin
GRIP_HAND = [int(round((_fx.min() + _fx.max()) / 2)) + 57, int(round((_fy.min() + _fy.max()) / 2)) + 20]
S.save_sheet([GRIP], 'sprites/keeper_grip.png', scale=2.0, frame_rate=0, directions=['right'],
             anchors={'hands': [[GRIP_HAND]]})

# fishing the crank up the weight tube (round 21: the fishing was told with his hands idle): his hands raised over the
# tube's open door with the hook's twine running from his grip down into its dark (TWINE_COL: the door's middle column
# where he stands, measured), paying out and drawing up hand over hand; then the crank held up, hanging from his fist
TWINE_COL, DOOR_FOOT = 63, 35                   # sheet column of the door's mouth, sheet row of its sill, at TUBE_SPOT
def fishing(dy, kink=0):
    a = lift(reach, dy)
    c = {}
    for y in range(fist_bottom(a, TWINE_COL) + 1, DOOR_FOOT + 1):
        c[(TWINE_COL + (kink if y % 4 == 1 else 0), y)] = TWINE_LIT[y % 2]
    for (x, y), ch in c.items():
        a[y, x] = (*PIX[ch], 255)
    return a
# the twine he fishes with reads against the tube's dark (round 22, the Director: the tarred browns vanished in it): a
# pale hemp, its two shades alternating down the line
TWINE_LIT = ('u', 'l')
def fish_up():
    """The catch coming out of the tube door (round 22, the Director: the crank went from the dark to his fist with
    nothing seen between; round 23, the panel: still hard to read in the door's dark mouth): the line drawn up short,
    a pale iron hook curled at its foot, and the crank hanging on it out over the door's sill: a brass boss with a
    glint, its iron arm lit on one edge with brass catching the lamp, and the wooden handle across its foot."""
    P = 8                                              # the frame widened both sides (its feet stay mid-frame) for
    a = lift(reach, 12)                                # the handle hanging out past the tube
    a = np.concatenate([np.zeros((a.shape[0], P, 4), np.uint8), a, np.zeros((a.shape[0], P, 4), np.uint8)], 1)
    col = TWINE_COL + P
    y0 = fist_bottom(a, col) + 1
    h = y0 + 2                                         # the hook, two pixels of line under his grip
    c = {}
    for y in range(y0, h):
        c[(col, y)] = TWINE_LIT[y % 2]
    k = col + 2                                         # swung out of the door's mouth toward the room as it comes
    c[(col + 1, h)] = 'C'; c[(k, h + 1)] = 'C'; c[(k + 1, h + 2)] = 'C'; c[(k, h + 3)] = 'C'   # the hook's curl
    c[(k, h + 4)] = 'B'; c[(k + 1, h + 4)] = 'Y'; c[(k, h + 5)] = 'b'; c[(k + 1, h + 5)] = 'B'   # the boss
    for y in range(h + 6, h + 12):                     # the iron arm, lit on its right edge, brass catching the light
        c[(k, y)] = 'j'; c[(k + 1, y)] = 'J'
    c[(k + 1, h + 7)] = 'y'; c[(k + 1, h + 10)] = 'y'
    c[(k, h + 12)] = 'B'                                # the ferrule
    for x in range(k + 1, k + 6):                       # the wooden handle across its foot, out past the tube
        c[(x, h + 12)] = 'H'; c[(x, h + 13)] = 'h'
    put_cells(a, c)
    a[h + 4, k + 1] = (*PIX['g!'], 255)                 # the boss's glint
    return a
def crank_held():
    a = lift(reach, 8)
    x0, y0 = TWINE_COL - 1, fist_bottom(a, TWINE_COL) + 1
    c = {(x0 + 1, y0): 'B', (x0 + 2, y0): 'y', (x0 + 1, y0 + 1): 'b', (x0 + 2, y0 + 1): 'B'}   # the boss in his fist
    for y in range(y0 + 2, y0 + 10):                                     # the arm hanging, lit on its left edge
        c[(x0 + 1, y)] = 'J'; c[(x0 + 2, y)] = 'j'
    for x in range(x0 + 1, x0 + 4):                                      # the elbow out to the handle
        c[(x, y0 + 10)] = 'j'
    for y in range(y0 + 10, y0 + 14):                                    # the wooden handle, standing toward us
        c[(x0 + 4, y)] = 'H'; c[(x0 + 5, y)] = 'h'
    put_cells(a, c)
    return a
S.save_sheet([fishing(12), fishing(11, 1), fishing(12), fishing(10, -1)], 'sprites/keeper_fish.png', scale=2.0,
             frame_rate=3, directions=['right'])
S.save_sheet([fish_up()], 'sprites/keeper_fish_up.png', scale=2.0, frame_rate=0, directions=['right'])
S.save_sheet([crank_held()], 'sprites/keeper_crank.png', scale=2.0, frame_rate=0, directions=['right'])

# ── the green book in his hands (round 19, the Critic: "I take it down and thumb it" was said with empty hands): his
# reach frame with the Instructions held up in front of his hands, shut, then open on its pages as he thumbs it ─────
def book_pix(open_):
    rows = (['kkkkkkkkkkkkkk',
             'klLlLlLlLlLlLk',
             'kGEGGGGGGGGGgk',
             'kGEGGGGGGGGGgk',
             'kGEGGyyyyyGGgk',
             'kGEGGGGGGGGGgk',
             'kGEGGGGGGGGGgk',
             'kggggggggggggk',
             'kkkkkkkkkkkkkk'] if not open_ else
            # polish round 6 (the reviewer: grey pages with four dark dots each read as dominoes): cream leaves with
            # thin grey rows of print and a margin, shaded only at the gutter
            ['..kkkkkkkkkkkkkkk.',
             '.kwwwwwwkwwwwwwwk.',
             'kGwqqqqlklqqqqqwGk',
             'kGwwwwwlklwwwwwwGk',
             'kGwqqqwlklqqqqwwGk',
             'kGwwwwwlklwwwwwwGk',
             'kgggggggkggggggggk',
             '.kkkkkkkkkkkkkkkk.'])
    # the watch room shelf's own seasick green (round 20, the Director: the first was a grey-green of its own), read
    # from the painting: dark cover, its lit face, the pale lime spine and the title
    rows = [r.translate(str.maketrans({'G': 'V', 'E': 'W', 'g': 'v', 'y': 'Z'})) for r in rows]
    return pix(rows)
def book_frame(open_):
    a = reach.copy()
    b = book_pix(open_)
    x0 = 49 if not open_ else 46
    paste(a, b, x0, 24 if not open_ else 25)
    return a
S.save_sheet([book_frame(False), book_frame(True)], 'sprites/keeper_book.png', scale=2.0, frame_rate=1.5,
             directions=['right'])
# thumbing it (polish round 2: the shut book held still for the whole line): the book shut, open, and open with a leaf
# lifted under his thumb, each its own still sheet so the pose plays them in order (build_adventure.py THUMBING)
def book_flick():
    a = book_frame(True)
    for x in range(56, 61):                            # a leaf turning up off the right-hand page, lit edge, outline over
        a[24, x] = (*PIX['w'], 255)
        a[23, x] = (*PIX['k'], 255)
    a[24, 55] = a[24, 61] = (*PIX['k'], 255)
    return a
# the key found (polish round 3, the reviewer: 9.6 s of the book flapping and the key just arriving in Items): the
# scissors' points in the pasted fold of the open book, the slit, then the brass key lying across the right-hand page
# where the fold was, each its own still sheet (build_adventure.py KEY_STEPS times them to the line)
def book_snip():
    """Polish round 6 (the reviewer: the scissors floated over the book with both his hands under it): his far hand
    up at the book's top right corner, its fist round the scissors' bows, the closed blades laid across the right-hand
    page with their points in the gutter's fold."""
    a = book_frame(True)
    for x in range(55, 61):                             # the blades: the upper lit, the lower shaded, to a point
        a[26, x] = (*PIX['J'], 255)
        if x > 55:
            a[27, x] = (*PIX['j'], 255)
    a[26, 55] = (*PIX['j'], 255)
    a[26, 58] = (*PIX['w'], 255)                         # the steel's glint
    fist = ['.kkkk.',                                   # his fist round the bows, lit on its knuckles, its heel shaded
            'kFFfFk',
            'kFfffk',
            'Jffefk',
            'keeek.',
            '.kkk..']
    paste(a, pix(fist), 61, 23)
    return a
def book_key():
    a = book_frame(True)
    for x in range(55, 62):                             # the slit fold, opened: a dark line down the right page's top
        a[26, x] = (*PIX['L'], 255)
    # polish round 6 (the reviewer: a brown and grey blob): a saturated brass (gold lit, dark gold shaded) on the cream
    rows = ['.kk......',                                # Haskell's brass key across the page: its bow, the shank,
            'kXxkkkkk.',                                # two teeth, the glint on the bow
            'kxzXXXXxk',
            '.kk.kxkxk',
            '....k.k.k']
    paste(a, pix(rows), 54, 27)
    a[28, 55] = (*PIX['g!'], 255)
    return a
for _n, _f in (('shut', book_frame(False)), ('open', book_frame(True)), ('flick', book_flick()), ('snip', book_snip()),
               ('key', book_key())):
    S.save_sheet([_f], f'sprites/keeper_book_{_n}.png', scale=2.0, frame_rate=0, directions=['right'])

# ── his reach fitted to each deed (polish round 2, Dec 24 2026: one chest-high, empty-handed reach stood in for ten
# hand deeds, short of the thing and held for the whole line). Three reaches drawn from his own frame in whole game
# pixels, each with the thing he holds in his hands:
#   reach_in   leaning into the lens's open door (the trim, the fit): the body leant LEAN_IN pixels at the shoulders
#              (the head moved whole, so its mouth is the shared one), the forearms out EXT_IN further and up LIFT_IN,
#              so his hands are at the burner from LAMP_SPOT, the floor's edge (he can't stand nearer: the pedestal)
#   reach_low  leaning over the stove top (the matchbox, the kipper, the hot iron): out EXT_LOW, down DROP_LOW, his
#              hands on the top's right end from STOVE_SPOT, clear of the stove's leg
#   reach      as before, at chin height (the plate, the scissors, the hook, the twine, the tube's door, the sash)
# The frames are padded PAD pixels each side, so his feet stay mid-frame.
PAD = 12
WRIST_ROW = 13                                         # arm-band row where his back wrist starts (frame row 33)
SLEEVE, OUTLINE = (27, 36, 69), (24, 20, 30)          # his sleeve's navy and outline, read off the frame
def lean_reach(src, lean, ext, dy, x0=47, hip=78, head_rows=28):
    """`src` with the arms (right of the coat's edge x0, shoulder to elbow) out `ext` and up `dy` (− down), the
    sleeve carried out to them from its own edge column, and the body leant `lean` forward: the head's rows moved
    whole, the coat from the shoulders to the hip sheared back to nothing. Returns (frame, fingertip offset)."""
    h, w = src.shape[:2]
    a = np.zeros((h, w + 2 * PAD, 4), np.uint8)
    a[:, PAD:PAD + w] = src
    arm = a[20:54, PAD + x0:].copy()
    a[20:54, PAD + x0:] = 0
    m = arm[..., 3] > 0
    ys, xs = np.nonzero(m)
    ok = (xs + ext < arm.shape[1])
    a[20 - dy + ys[ok], PAD + x0 + ext + xs[ok]] = arm[ys[ok], xs[ok]]
    # the sleeve carried out across the gap (polish round 4, the reviewer: the old fill copied the coat's edge column,
    # his near hand's skin turned flat navy over the sleeve's outline, a hard dark slab with a darker block at the
    # elbow): each gap column is a copy of the first column of the far sleeve under his hands (its own top outline,
    # lit rows and shadow, no skin), so the forearm runs on from the coat to the hands shaded like the sleeve; above it,
    # where his near hand was, the gap stays open: the hand sits on the end of a reaching forearm
    skin = lambda c: int(c[0]) > int(c[2]) + 30
    def sleeve_run(c):                                 # the sleeve's rows at the column's foot, up to the hand
        rows = []
        for r in range(arm.shape[0] - 1, WRIST_ROW - 1, -1):
            if not m[r, c]:
                if rows:
                    break
                continue
            if int(arm[r, c, 2]) <= int(arm[r, c, 0]) + 15:     # skin, or the hand's warm shadow under it
                break
            rows.append(r)
        return rows
    src_col = max(range(1, arm.shape[1] // 2), key=lambda c: len(sleeve_run(c)))
    run = sleeve_run(src_col)
    for k in range(ext):
        for r in run:
            if a[20 - dy + r, PAD + x0 + k, 3] == 0:
                a[20 - dy + r, PAD + x0 + k] = arm[r, src_col]
        top = 20 - dy + min(run) - 1                   # the sleeve's top edge outlined, as the coat's is
        if a[top, PAD + x0 + k, 3] == 0:
            a[top, PAD + x0 + k] = (*OUTLINE, 255)
    # his near hand's heel, left of the coat's edge and not carried out with the hand: the coat's colour beside it
    for y in range(20, 54):
        for x in range(PAD + x0 - 3, PAD + x0):
            if a[y, x, 3] and skin(a[y, x]):
                a[y, x] = a[y, x - 1] if not skin(a[y, x - 1]) else (*SLEEVE, 255)
    out = np.zeros_like(a)
    for y in range(h):
        s = lean if y < head_rows else int(round(lean * max(0, hip - y) / (hip - head_rows)))
        out[y, s:] = a[y, :a.shape[1] - s] if s else a[y]
    tip = (hand_x0 + PAD + ext + lean, 32 - dy)
    return out, tip
_al = reach[..., 3] > 0
hand_x0 = int(np.nonzero(_al[24:41].any(0))[0].max()) - 2        # his fingertips' inside edge (as reach_dx reads)

HELD = {   # what he holds, facing right, its left end in his fingers (rows from its top; anchored at its row `grip`)
    'scissors': (['.kk....',
                  'kCkJJJk',
                  '.kkJjjk',
                  'kCkjk..',
                  '.kk....'], 2),                      # the bows in his fist, the blades out past his fingers
    'wick': (['kwk',
              'kwk',
              'klk',
              'kwk',
              'klk',
              'kwk',
              '.k.'], 0),                              # a flat white cotton wick hanging from his fingers
    'hook': (['.kkk.',
              'kjIik',
              '.k.ik',
              '..kik',
              '.kjik',
              'kjIk.',
              'kik..',
              '.k...'], 1),                            # the iron S-hook
    'twine': (['.kkkk.',
               'kuTTuk',
               'kTkkTk',
               'kuTTuk',
               '.kkTk.',
               '...kTk',
               '....k.'], 2),                          # a hank of tarred twine, its end hanging
}
def sprite_cell(name):
    return np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA'))[..., :]
def holding(frame, tip, thing, dx=0, dy=0):
    """`thing` (a HELD key or a prop sheet's name) pasted in his fingers at `tip`; drawn in front of his hands except
    where it would cover his fingertips' outline (it sits in his grip)."""
    a = frame.copy()
    if thing in HELD:
        rows, grip = HELD[thing]
        b = pix(rows)
    else:
        b = sprite_cell(thing)
        grip = b.shape[0] // 2
    x, y = tip[0] - 2 + dx, tip[1] - grip + dy
    if x + b.shape[1] > a.shape[1]:
        x = a.shape[1] - b.shape[1]
    paste(a, b, x, y)
    return a
PIX['C'] = (120, 122, 136)
LEAN_IN, EXT_IN, LIFT_IN = 5, 6, 8
LEAN_LOW, EXT_LOW, DROP_LOW = 5, 7, 3
REACH_UP = 6
REACH_IN, TIP_IN = lean_reach(reach, LEAN_IN, EXT_IN, LIFT_IN)
REACH_LOW, TIP_LOW = lean_reach(reach, LEAN_LOW, EXT_LOW, -DROP_LOW)
TIP = (hand_x0, 32)
# the lit match in his fingers at the burner (polish round 3, the reviewer: the lamp lit from a match held at his chest
# two feet short of the wick): leant into the lens's open door, the match out of his front fingertips (TIP_IN) slanting
# up and forward to the wick, its flame (a white-hot core, yellow, an orange tip) at
# the wick as the lamp catches
FLAME_HOT, FLAME_MID, FLAME_TIP = (255, 246, 206), (255, 204, 84), (236, 132, 44)   # the match's flame, core out
PIX['m'] = (176, 140, 92); PIX['M'] = (214, 182, 132)                        # the match stick, shadow and lit
MATCH_PAD = 4                                          # the frame widened both sides for the match (feet mid-frame)
def match_in(frame, tip):
    pad = np.zeros((frame.shape[0], MATCH_PAD, 4), np.uint8)
    a = np.concatenate([pad, frame, pad], 1)
    tx, ty = tip[0] + MATCH_PAD, tip[1]
    cells = {(tx + 1, ty - 1): 'M', (tx + 2, ty - 2): 'M', (tx + 3, ty - 3): 'm'}
    put_cells(a, cells)
    flame = {(tx + 4, ty - 4): FLAME_HOT, (tx + 4, ty - 5): FLAME_HOT, (tx + 5, ty - 4): FLAME_MID,
             (tx + 3, ty - 4): FLAME_MID, (tx + 3, ty - 5): FLAME_MID, (tx + 5, ty - 5): FLAME_MID,
             (tx + 4, ty - 6): FLAME_MID, (tx + 4, ty - 7): FLAME_TIP, (tx + 5, ty - 6): FLAME_TIP}
    for (x, y), c in flame.items():
        a[y, x] = (*c, 255)
    return a
# the fill (polish round 4, the reviewer: the pour set held the can at his belt with its spout up at his chin, about
# 40 units from the font): his arms forward from his reach (out POUR_EXT, leant POUR_LEAN), the full can turned on its
# side under his fists, its handle in them, and the can's own spout run out to the font's filler where he stands to pour
# (POUR_SPOT, FONT_FILL: build_sprites.py's, the lamp room's grid), two drops of oil at its lip
POUR_SPOT = tuple(json.load(open('sprites/keeper.json', encoding='utf-8'))['pour_spot'])
FONT_FILL = (248, 136)
POUR_LEAN, POUR_EXT, POUR_DROP = 2, 3, 0      # his fists down on the can's handle
# polish round 6 (the reviewer: the can held dead level for 4.7 s with no oil running): the can tipped spout-down
# (POUR_TILT: each column of it dropped in whole pixels as it runs toward the spout, a shear that keeps its pixels), its
# lip POUR_FALL pixels over the filler and a thin amber stream from the lip down into it
POUR_TILT, POUR_PIVOT, POUR_FALL = 0.3, 8, 4
def tipped(can):
    h, w = can.shape[:2]
    drop = [round((x - POUR_PIVOT) * POUR_TILT) for x in range(w)]
    lo, hi = min(drop), max(drop)
    out = np.zeros((h + hi - lo, w, 4), np.uint8)
    for x in range(w):
        out[drop[x] - lo:drop[x] - lo + h, x] = can[:, x]
    return out
def pour_in(spot=POUR_SPOT, fill=FONT_FILL, lean=POUR_LEAN, ext=POUR_EXT, dy=-POUR_DROP, stream=True):
    """The can tipped in his fists from `spot` (units, facing left), its lip over `fill` (game pixels) with the oil
    running into it (`stream`), or held tipped with none yet. `lean`, `ext`, `dy`: his arms (lean_reach), set so his
    fists land on the can's handle wherever the can goes."""
    frame, tip = lean_reach(reach, lean, ext, dy)
    fw, fh = frame.shape[1], frame.shape[0]
    left = int(np.floor((spot[0] - fw) / 2 + 0.5))
    foot = int(np.floor(spot[1] * 3 / 8 + 0.5))
    tx, ty = left + fw - 1 - fill[0], fill[1] - (foot - fh)             # mirrored: he faces left at the lamp
    can = tipped(sprite_cell('prop_oil_can')[::-1].copy())               # on its side, the handle up into his fists
    al = can[..., 3] > 0
    sy, sx = max(((y, x) for y, x in zip(*np.nonzero(al)) if x == al.shape[1] - 1 or not al[y, x + 1:].any()),
                 key=lambda q: q[1])                                     # the spout's lip: the can's rightmost pixel
    x0, y0 = tx - 1 - sx, ty - POUR_FALL - sy                             # the lip up and left of the filler
    hands = frame.copy()
    paste(frame, can, x0, y0)
    hy0, hy1 = tip[1] - 9, y0 + 4                                        # his fists drawn over the handle
    for y in range(max(0, hy0), hy1):
        for x in range(tip[0] - 14, min(fw, tip[0] + 4)):
            c = hands[y, x]
            if c[3] and int(c[0]) > int(c[2]) + 30:
                frame[y, x] = c
    if not stream:
        return frame
    stream = {(tx - 1, ty - POUR_FALL + 1 + i): ((226, 172, 72) if i % 2 == 0 else (190, 130, 46))
              for i in range(POUR_FALL - 1)}                             # the oil running from the lip into the filler
    for (x, y), c in {**stream, (tx, ty): (214, 160, 64), (tx, ty + 1): (180, 120, 40)}.items():
        frame[y, x] = (*c, 255)
    return frame
# the two deadly pours in the keeper's room (polish round 8, the reviewer: Topped Up held the empty-handed reach at the
# reading lamp, no can in sight, and Flash Point's `pour` held the can level at the stove's front corner, its spout
# below the top's edge while the line said it "finds the iron"): the same tipped can, its lip over the reading lamp's
# font (LAMP_FILL, from LAMP_POUR_SPOT) and over the stove top's right end (STOVE_FILL, from STOVE_POUR_SPOT, where he
# stands at the stove: build_adventure.py's MATCHES_SPOT, asserted there), held tipped for the warning and with the oil
# running for the death. The arms raised to the lamp's font (it stands at his chin on the table) and a little to the
# stove's top, each fit so his fists hold the handle; spots and fills measured on backgrounds/source/room_low.png.
LAMP_POUR_SPOT, LAMP_FILL = (524, 614), (219, 145)
STOVE_POUR_SPOT, STOVE_FILL = (304, 669), (110, 167)
POURS = {'keeper_pour_lamp': dict(spot=LAMP_POUR_SPOT, fill=LAMP_FILL, lean=2, ext=6, dy=5),
         'keeper_pour_stove': dict(spot=STOVE_POUR_SPOT, fill=STOVE_FILL, lean=2, ext=6, dy=4)}
VARIANTS = {
    'keeper_reach_in': REACH_IN,
    'keeper_pour_in': pour_in(),
    **{n: pour_in(**kw) for n, kw in POURS.items()},
    **{f'{n}_held': pour_in(**kw, stream=False) for n, kw in POURS.items()},
    'keeper_reach_in_scissors': holding(REACH_IN, TIP_IN, 'scissors'),
    'keeper_reach_in_wick': holding(REACH_IN, TIP_IN, 'wick', dx=1),
    'keeper_reach_in_match': match_in(REACH_IN, TIP_IN),
    'keeper_reach_low': REACH_LOW,
    # up at the sash (polish round 4, the reviewer: "I get the sash up an inch" with his hands at his chin a window-width
    # from it): his arms out and raised REACH_UP pixels, so from WINDOW_SPOT his fingertips are on the sash's foot
    'keeper_reach_up': lean_reach(reach, 2, 2, REACH_UP)[0],
    'keeper_reach_low_kipper': holding(REACH_LOW, TIP_LOW, 'prop_kipper', dx=-6, dy=2),
    'keeper_reach_low_matches': holding(REACH_LOW, TIP_LOW, 'prop_wet_matches', dx=-5, dy=2),
    'keeper_reach_low_dry': holding(REACH_LOW, TIP_LOW, 'prop_matches', dx=-5, dy=2),
    'keeper_reach_kipper': holding(reach, TIP, 'prop_kipper', dx=-4, dy=2),
    'keeper_reach_scissors': holding(reach, TIP, 'scissors'),
    'keeper_reach_hook': holding(reach, TIP, 'hook'),
    'keeper_reach_twine': holding(reach, TIP, 'twine'),
}
for _name, _f in VARIANTS.items():
    S.save_sheet([_f], f'sprites/{_name}.png', scale=2.0, frame_rate=0, directions=['right'])

# his fists' point on every frame (the handle's middle), for the validator's pose-hands lint: played from CLOCK_SPOT
# the knob circles the shaft's axis (clockwork.json shaft_axis) within the crank's throw
S.save_sheet([crank_turn(kx, ky, *KNOB_AXIS) for kx, ky in WIND_K], 'sprites/keeper_wind.png', scale=2.0,
             frame_rate=8, directions=['right'],
             anchors={'hands': [[[KNOB_AXIS[0] + kx, KNOB_AXIS[1] + ky] for kx, ky in WIND_K]]})   # on the knob itself

# the green book put back on the waist-high case (polish round 8, the reviewer: every book pose ended on the chest-high
# `reach`, his empty hands up at his chin as the book popped onto the shelf at his hip): his forearms lowered BOOK_DROP
# game pixels to his belt with the shut book in them over the shelf's slot (`keeper_book_low`), then the same frame
# empty as the book is back on the shelf (`keeper_book_low_empty`: build_adventure.py RESHELVE hides book_gap on it).
# The near hand's heel lowered with the arms leaves a dark speck at the collar: filled from the coat beside it.
BOOK_DROP, BOOK_LEAN = 22, 3
def book_low(held):
    a, tip = lean_reach(reach, BOOK_LEAN, 0, -BOOK_DROP)
    for y in range(28, 40):                            # the heel's dark cells past the coat's edge at his chest:
        row = a[y, PAD + 44:PAD + 54]                  # the coat (navy: blue over red) closed with its outline
        navy = [i for i in range(len(row)) if row[i, 3] and int(row[i, 2]) > int(row[i, 0]) + 15]
        if not navy:
            continue
        end = max(navy) + 1
        if end < len(row) and row[end, 3]:
            row[end] = (*OUTLINE, 255)
            row[end + 1:] = 0
    if held:
        shear = int(round(BOOK_LEAN * (78 - (24 + BOOK_DROP + 4)) / 50))
        paste(a, book_pix(False), 49 + PAD + shear, 24 + BOOK_DROP)
    return a
for _name, _f in (('keeper_book_low', book_low(True)), ('keeper_book_low_empty', book_low(False))):
    S.save_sheet([_f], f'sprites/{_name}.png', scale=2.0, frame_rate=0, directions=['right'])

# ── on the gallery in the gale (round 19, the Director: he stood outside as still as by the stove): his idle, a frame
# a row, with the wind in it, in whole pixels: his coat's back skirt flapping out behind him (side on) or its hem
# flaring (facing us or away; round 20), the knitted cap's loose end blown out behind (round 20) and his beard blown
# back, four frames (calm, a gust, its height, easing) a row ───────────────────────────────────────────────────────────────
IDLE_SHEET = np.asarray(Image.open('sprites/keeper_idle.png').convert('RGBA'))
IW, IH = 64, 118
def gusted(cell, hem, beard, row, tail=0):
    a = cell.copy()
    al = a[..., 3] > 0
    blue = al & (a[..., 2].astype(int) > a[..., 0].astype(int) + 20) & (a[..., 2] > 60)   # the coat (not the boots)
    blue[90:] = False
    if row != 1 and hem:                              # facing us or away: the coat's hem lifts and drops on the wind's side
        ys = np.nonzero(blue.sum(1) > 3)[0]
        bot = int(ys.max())
        xs = np.nonzero(blue[bot])[0]
        x0, x1 = int(xs.min()), int(xs.max())
        half = max(1, (x1 - x0) // 2)
        for x in range(x0, x0 + half):
            d = round(hem / 2 * (1 - (x - x0) / half) + (0.5 if (x // 3) % 2 else 0))
            if d <= 0 or not blue[bot, x]:
                continue
            for k in range(1, d + 1):
                a[bot + k, x] = cell[bot, x]
            a[bot + d + 1, x] = cell[bot + 1, x] if cell[bot + 1, x, 3] else (*PIX['k'], 255)
    if tail:                                          # the knitted cap's loose end, blown out behind him
        y0 = int(np.nonzero(al.any(1))[0][0])
        for k, y in enumerate(range(y0 + 4, y0 + 7)):
            xs = np.nonzero(al[y])[0]
            if not len(xs):
                continue
            xl, cap = int(xs[0]), a[y, int(xs[0]) + 1].copy()
            n = tail - (1 if k == 2 else 0) + (1 if k == 1 else 0)
            for d in range(1, n + 1):
                if xl - d - 1 < 0:
                    break
                a[y, xl - d] = cap
            if xl - n - 1 >= 0 and n > 0:
                a[y, xl - n - 1] = a[y, xl]
        for x in range(IW):                           # outline its top and bottom where it sticks out
            for y in (y0 + 3, y0 + 7):
                if a[y, x, 3] == 0 and a[y + (1 if y == y0 + 3 else -1), x, 3] and not cell[y + (1 if y == y0 + 3 else -1), x, 3]:
                    a[y, x] = cell[np.nonzero(cell[..., 3].any(1))[0][0], np.nonzero(cell[np.nonzero(cell[..., 3].any(1))[0][0], :, 3])[0][0]]
    if row == 1 and hem:                              # side on: the coat's back edge (his left) trails in the wind
        for y in range(48, 79):
            xs = np.nonzero(al[y])[0]
            if not len(xs):
                continue
            n = round(hem * ((y - 47) / 31) ** 1.5)
            xl = int(xs[0])
            if n and xl - n >= 0:
                a[y, xl - n + 1:xl + 1] = a[y, xl + 1]   # the coat's own blue out to the new edge
                a[y, xl - n] = a[y, xl]                  # and its outline
    if beard:                                         # the beard's light hairs blown one pixel toward his back
        def light(px):
            r, g, b = int(px[0]), int(px[1]), int(px[2])
            return px[3] > 0 and min(r, g, b) > 140 and max(r, g, b) - min(r, g, b) < 50
        src = a.copy()
        for y in range(14, 32):
            xs = [x for x in range(1, IW) if light(src[y, x])]
            for x in xs:
                a[y, x - 1] = src[y, x]
            for x in xs:
                if x + 1 >= IW or src[y, x + 1][3] == 0:
                    a[y, x] = 0                           # the tip blown back off the silhouette's edge
    return a
GUSTS = [(0, 0, 0), (2, 1, 2), (4, 1, 3), (2, 0, 1)]   # hem, beard, cap tail: calm, a gust, its height, easing
gale_rows = []
for r in range(3):
    cell = IDLE_SHEET[r * IH:(r + 1) * IH, 0:IW]
    gale_rows.append([gusted(cell, h, b if r != 2 else 0, r, t) for h, b, t in GUSTS])
S.save_sheet(gale_rows, 'sprites/keeper_in_gale.png', scale=2.0, frame_rate=3, directions=['down', 'right', 'up'])
# ── watching the lamp take (polish round 5, the reviewer: in the lit hold he was graded one flat cream, sat on top of
# the glow rather than in it): his side-on idle with the lens's light on the side he faces, the front of the figure
# (the right edge of the right-facing frame; played facing left, mirrored, it is the side toward the lens): the outline
# kept, the four pixels inside it pulled toward the flame's amber, strongest at the edge. Whole pixels; the
# room's lit sprite_filter goes on top as on every set ─────────────────────────────────────────────────────────────────
LAMP_AMBER = np.array([255, 178, 92])
def lens_lit(cell, depth=(0.62, 0.44, 0.26, 0.12)):
    a = cell.copy()
    al = a[..., 3] > 0
    for y in range(a.shape[0]):
        xs = np.nonzero(al[y])[0]
        if not len(xs):
            continue
        x = int(xs.max())                                  # the outline at the front edge, left as drawn
        for k, w in enumerate(depth, 1):
            if x - k < 0 or not al[y, x - k]:
                break
            px = a[y, x - k, :3].astype(float)
            a[y, x - k, :3] = np.round(px + (LAMP_AMBER - px) * w).clip(0, 255).astype(np.uint8)
    return a
S.save_sheet([lens_lit(IDLE_SHEET[IH:2 * IH, 0:IW])], 'sprites/keeper_watch_lit.png', scale=2.0, frame_rate=0,
             directions=['right'])
al = reach[..., 3] > 0
hand_rows = slice(24, 41)
xs_h = np.nonzero(al[hand_rows].any(0))[0]
hand_x = int(xs_h.max()) - 2                    # his fingertips' inside edge
hand_y = 32
FW, FH = reach.shape[1], reach.shape[0]
meta = {
    'reach_dx': round((hand_x + 0.5 - FW / 2) * 2),         # units right of his feet (facing right) his hands are
    'reach_dy': round((FH - hand_y) * 8 / 3),               # units above his feet
    'clock_shaft': U(SHAFT[0] + 5, SHAFT[1]), 'shaft_axis': [(SHAFT[0] + 6) * 2 + 1, round((SHAFT[1] + 0.5) * 8 / 3, 1)], 'tube_door': U(TUBE_X, DOOR_Y + 6), 'hook': U(HOOK_X + 4, HOOK_Y - 6),
    'twine': U(TWINE_X, 138), 'book_box': BOOK_BOX, 'shelf_box': CASE_BOX,
    # the leant-low reach's fingertips (keeper_reach_low, polish round 2): units ahead of and above his feet
    'reach_low_dx': round((TIP_LOW[0] + 0.5 - REACH_LOW.shape[1] / 2) * 2), 'reach_low_dy': round((FH - TIP_LOW[1]) * 8 / 3),
    # where the deadly pours are drawn from (polish round 8): build_adventure.py stands him there
    'lamp_pour_spot': list(LAMP_POUR_SPOT), 'stove_pour_spot': list(STOVE_POUR_SPOT),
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
