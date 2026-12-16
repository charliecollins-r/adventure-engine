#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: every sprite and icon, from Gemini's raw sheets to the game's 320x180 pixel grid.

Each raw sheet is keyed (pure #0000FF, advkit.sprites.key_blue), cut into figures (connected pieces) and READ on a
grid whose step makes the figure the size it is in the game, one value per cell at the cell's centre
(advkit.pixgrid; never averaged, never resampled), so one sprite pixel is one room pixel at `scale: 3.0`.

    sprites/raw/keeper_side.png        idle (front) + four side walk frames   (scripts/prompts/keeper_side.txt)
    sprites/raw/keeper_front_back.png  four walking toward us, four away      (scripts/prompts/keeper_front_back.txt)
    sprites/raw/keeper_reach.png       stoop, kneel reaching low, kneel reaching at the waist (prompts/keeper_reach.txt)
    sprites/raw/cat_b.png              Commodore: two loaves, a leap, two crouches at a dish   (prompts/cat_b.txt)
    items/raw/items.png                ten objects in two rows of five         (scripts/prompts/items.txt)

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which build_scenario.py reads):
    sprites/keeper_idle.png   2 columns (still, a breath) x 3 rows (down, right, up)
    sprites/keeper_walk.png   4 columns (stride, pass, stride, pass) x 3 rows (right, down, up): steps on 0 and 2
    sprites/keeper_talk.png   3 mouths (closed, half, open) on the front idle frame, drawn on the grid
    sprites/keeper_reach_low_r.png / _l.png, keeper_reach_high_r.png / _l.png   stoop, then kneel with his hands a
                              forearm ahead (low: the dish; high: the tap, the box), played once (play_pose)
    sprites/cat_loaf.png, sprites/cat_eat.png, sprites/cat_leap.png
    sprites/prop_*.png        the scissors on their nail, the kipper on its plate, the oil can, the padlock (shut,
                              open), the matchbox drying on the stove: small world sprites read from the icons' art
    items/<item>.png          inventory icons, on their own grid, drawn 5x
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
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
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
HERO_H = 80          # the keeper standing, in game pixels (44% of the 180-pixel picture: the agent guide, Art Style)
SCALE = 3.0          # one sprite pixel = one game pixel on the 960x540 stage


def figures(path, min_px=4000, row_height=None):
    """(rgb, [(slice, own mask)]) of a keyed raw sheet, in reading order."""
    rgb, mask = S.keyed(path)
    return rgb, S.components(mask, min_px, row_height)


def read(rgb, piece, step, grid=None):
    """One figure read on a grid of `step` raw pixels per game pixel (phase fitted on the whole sheet)."""
    sl, own = piece
    own = __import__('scipy.ndimage', fromlist=['x']).binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    g = grid or P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))


OUTLINE = (24, 20, 30)

def fringe(cell):
    """Cell centres that landed on the blue screen's blend at the figure's edge read as bright blue: repaint them
    as the dark outline (the agent guide, What every sheet goes through, step 6). Navy cloth (blue only a little ahead
    of red and green) is left alone."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    blue = (c[..., 3] > 0) & (rgb[..., 2] - rgb[..., :2].max(2) > 55) & (rgb[..., 2] > 90)
    c[blue, :3] = OUTLINE
    return c


def h(piece):
    return piece[0][0].stop - piece[0][0].start


def breath(cell):
    """A breath: everything above his belt (the top 55% of the figure) one pixel higher, the belt row doubled."""
    cell = np.concatenate([np.zeros((1,) + cell.shape[1:], np.uint8), cell])   # room for the rise
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, cut = ys[0], ys[0] + int((ys[-1] - ys[0]) * 0.55)
    out = cell.copy()
    out[top - 1:cut] = cell[top:cut + 1]
    return out


def save(cells, name, **kw):
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE, **kw)


# ── the keeper ──────────────────────────────────────────────────────────────────────────────────────────────────
side_rgb, side = figures('sprites/raw/keeper_side.png')            # idle front, then strides and passes facing right
fb_rgb, fb = figures('sprites/raw/keeper_front_back.png')          # 4 toward us (the third is turned: skipped), 4 away
assert len(side) == 5 and len(fb) == 8, (len(side), len(fb))
k_side = h(side[0]) / HERO_H                                       # raw pixels per game pixel on each sheet
k_fb = float(np.median([h(p) for p in fb])) / HERO_H
idle_front = read(side_rgb, side[0], k_side)
walk_r = [read(side_rgb, side[i], k_side) for i in (1, 2, 3, 2)]  # stride, pass, stride, pass (the legs look alike)
walk_d = [read(fb_rgb, fb[i], k_fb) for i in (0, 1, 3, 1)]         # toward us
walk_u = [read(fb_rgb, fb[i], k_fb) for i in (4, 5, 6, 7)]         # away
stand_r, stand_u = walk_r[1], walk_u[1]                            # standing side-on and from behind: the passes

# talking: a dark mouth drawn on the front idle frame's grid, under the moustache (the beard's top middle)
def mouth_at(cell):
    """The middle of his mouth: the widest run of beard-white pixels' top row, below the eyes."""
    rgb = cell[..., :3].astype(int)
    white = (rgb.min(2) > 150) & (cell[..., 3] > 0)
    rows = np.nonzero(white.sum(1) >= 3)[0]
    y = int(rows[len(rows) // 3])                                  # a third of the way down the beard
    xs = np.nonzero(white[y])[0]
    return int(round(xs.mean())), y

def talk_frame(cell, w, hgt):
    out = cell.copy()
    if w:
        x, y = MOUTH
        out[y:y + hgt, x - w // 2:x - w // 2 + w, :3] = (52, 22, 24)
    return out

all_cells, W, H = S.cells([idle_front, breath(idle_front), stand_r, breath(stand_r), stand_u, breath(stand_u),
                           *walk_r, *walk_d, *walk_u], anchor='head', pad=1)
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]
MOUTH = mouth_at(idle[0][0])
talk = [[talk_frame(idle[0][0], 0, 0), talk_frame(idle[0][0], 2, 1), talk_frame(idle[0][0], 3, 2)]]
save(idle, 'keeper_idle', frame_rate=2, directions=['down', 'right', 'up'])
save(walk, 'keeper_walk', frame_rate=0, directions=['right', 'down', 'up'])    # frame rate: advkit.walk, in the generator
save(talk, 'keeper_talk', frame_rate=0, directions=['down'])

# the stride the art draws: how far the planted boot travels back from one stride to the other (advkit.walk)
from advkit import walk as walkkit
stride_px = round(walkkit.footfall(walkkit.measure(walk[0]), plants=(0, 2), scale=1.0), 1)

# kneeling and reaching (sprites/raw/keeper_reach.png, scripts/prompts/keeper_reach.txt): a stoop, then a kneel
# with both hands a forearm ahead of the front boot, low (the cat's dish) or at his waist (the oil tap, the wick box).
# The sheet is read at the step that makes his cap the width it is on the walk sheet, so he kneels at his own size.
def head_width(rgba):
    """The widest run of the figure in its top 12% (the cap): his head's size on any sheet, in its own pixels."""
    al = rgba[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = al[ys[0]:ys[0] + max(2, int((ys[-1] - ys[0]) * 0.12))]
    return max(int(np.ptp(np.nonzero(r)[0])) + 1 for r in top if r.any())

rc_rgb, rc = figures('sprites/raw/keeper_reach.png')
assert len(rc) == 3, len(rc)
side_head = head_width(S.rgba(side_rgb, *side[0])) / k_side           # the cap's width in game pixels (idle frame)
k_rc = head_width(S.rgba(rc_rgb, *rc[0])) / side_head                  # raw pixels per game pixel on the reach sheet
stoop, low, high = [read(rc_rgb, p, k_rc) for p in rc]
REACH = {}
for name, kneel_cell in (('low', low), ('high', high)):
    kc, KW, KH = S.cells([stoop, kneel_cell], anchor='left', pad=1)   # the back boot stays put as he goes down
    if name == 'high':                                                 # the low reach is only used facing left
        save(kc, f'keeper_reach_{name}_r', frame_rate=3, loop=False)
    save([S.mirror(c) for c in kc], f'keeper_reach_{name}_l', frame_rate=3, loop=False)
    # where his hands are on the kneel frame: the rightmost columns of the figure (prompted as its furthest-right
    # part), from the sprite's bottom-centre, in 960x720 units (3 across and 4 down a game pixel)
    al = kc[1][..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    hx = int(xs[-1]) - 1                                               # a pixel in from the fingertips
    hy = float(np.nonzero(al[:, hx - 2:hx + 1].any(1))[0].mean())
    REACH[name] = {'frame_width': KW, 'frame_height': KH,
                   'hand_dx': round((hx + 0.5 - KW / 2) * 3), 'hand_dy': round((KH - hy) * 4)}

# ── Commodore ───────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/raw/cat_b.png (scripts/prompts/cat_b.txt; cat.png, the first try, read as a grey smudge in the room): a brown
# tabby with a dark outline, on a screen that came back steel blue rather than #0000FF, so it is keyed by its distance
# from the corner colour. Gemini turned some frames: read left to right, top row then bottom, they are a loaf facing
# left (eyes open), a loaf facing right (eyes shut), a leap facing left, a crouch facing right (head up), and a crouch
# facing left with his nose down. Each is turned to face left, the way he faces on the box, in the air and at the dish.
cat_rgb = S.load_rgb('sprites/raw/cat_b.png')
corner = np.median(np.concatenate([cat_rgb[:20, :20].reshape(-1, 3), cat_rgb[-20:, -20:].reshape(-1, 3)]), 0)
cat_mask = np.sqrt(((cat_rgb - corner) ** 2).sum(2)) > 70
cat = S.components(cat_mask, 3000, row_height=300)
assert len(cat) == 5, len(cat)
k_cat = (cat[0][0][1].stop - cat[0][0][1].start) / 26              # the loaf, tail and all: 26 game pixels across
loaf_open, loaf_shut = [read(cat_rgb, p, k_cat) for p in cat[:2]]
# stretched out (leaping, crouched at the dish) he is longer than the loaf, tail and all: read on the same grid he came
# out 46-48 pixels long, a bigger cat than the one on the box. These are read at the step that makes each 34 pixels from
# nose to tail tip (still one value per cell, never resampled), so the cat on the floor is the cat on the box.
CAT_LONG = 34
def long_cat(p):
    return read(cat_rgb, p, (p[0][1].stop - p[0][1].start) / CAT_LONG)
leap, chew, nose = [long_cat(p) for p in cat[2:]]
lc, _, _ = S.cells([loaf_open, S.mirror(loaf_shut)], anchor='feet', pad=0)
ec, _, _ = S.cells([nose, S.mirror(chew)], anchor='feet', pad=0)
# a slow loop on the box: eyes open, then shut a long while
save(lc, 'cat_loaf', frame_rate=2, sequence=[0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0])
save(ec, 'cat_eat', frame_rate=3, sequence=[0, 0, 1, 0, 0, 1])
save([leap], 'cat_leap', frame_rate=0)                             # the jump down to the dish (move_object)

# ── icons and the small things in the room ──────────────────────────────────────────────────────────────────────
it_rgb, its = figures('items/raw/items.png', min_px=1500, row_height=380)
NAMES = ['wet_matches', 'dry_matches', 'wick_scissors', 'oil_key', 'oil_can', 'kipper', 'lamp_wick', None,
         'padlock', 'padlock_open']
# loose bits (water drops) join their object: group pieces that sit inside an object's box
boxes = []
for sl, own in its:
    if own.sum() < 6000:
        continue
    boxes.append((sl, own))
assert len(boxes) == len(NAMES), len(boxes)
it_grid = P.grid_of(it_rgb.astype(np.uint8))
ICON_CELLS = 34
WORLD_ONLY = {'padlock', 'padlock_open'}     # drawn in the room only (prop_padlock*), never carried: no icon
os.makedirs('items', exist_ok=True)
art = {}
for (sl, own), name in zip(boxes, NAMES):
    if name is None:
        continue
    _, mask = S.keyed('items/raw/items.png')
    big = slice(max(0, sl[0].start - 12), sl[0].stop + 12), slice(max(0, sl[1].start - 12), sl[1].stop + 12)
    crop = S.rgba(it_rgb, big, mask[big])
    art[name] = (crop, big)
    n = max(1, round(max(own.shape) / it_grid[0] / ICON_CELLS))
    step = it_grid[0] * n
    cell = fringe(S.crop_to_content(P.cells(crop, (step, step, it_grid[2], it_grid[3]), off=(big[0].start, big[1].start))))
    side_ = max(cell.shape[:2]) + 2
    sq = np.zeros((side_, side_, 4), np.uint8)
    S.paste(sq, cell, (side_ - cell.shape[1]) // 2, (side_ - cell.shape[0]) // 2)
    k = max(1, 200 // side_)
    if name in WORLD_ONLY:
        continue
    Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')
# the full oil can shows the same can (an icon of its own would be the same picture)
Image.open('items/oil_can.png').save('items/oil_can_full.png')

def small(name, cells_wide=None, cells_high=None, rotate=0):
    """A world sprite from an icon's art: read at a step that makes it `cells_wide` (or `cells_high`) game pixels."""
    crop, big = art[name]
    al = crop[..., 3] > 0
    ys, xs = np.nonzero(al)
    if rotate:
        crop = np.rot90(crop, rotate).copy()
        al = crop[..., 3] > 0
        ys, xs = np.nonzero(al)
    step = (np.ptp(xs) + 1) / cells_wide if cells_wide else (np.ptp(ys) + 1) / cells_high
    g = P.grid_of(crop[..., :3], step)
    return fringe(S.crop_to_content(P.cells(crop, g)))

# Drawn here in code, pixel by pixel (read off the icons they came out 3-4 pixels wide and the panel couldn't tell a
# padlock or a matchbox from a smudge): the matchbox, an 1890s Lucifer box on its side, red and yellow, the white
# match heads showing at its open end (wet: a shade darker and bluer); and Haskell's brass padlock, shut through the
# tap's handle, then hanging open with its shackle up and out.
PIX = {'r': (178, 46, 38), 'R': (120, 28, 26), 'y': (226, 186, 70), 'w': (238, 232, 214), 'k': (24, 20, 30),
       'b': (196, 152, 64), 'B': (138, 98, 40), 'h': (226, 202, 120), 'g': (110, 112, 120)}
def pix(rows, wet=False):
    a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                c = np.array(PIX[ch], float)
                if wet:
                    c = c * 0.72 + np.array([0, 6, 26])                # soaked: darker, cooler
                a[y, x] = (*np.clip(c, 0, 255).astype(np.uint8), 255)
    return a
MATCHBOX = ['kkkkkkkk',
            'kryyyrww',
            'kryRyrww',
            'kRRRRRkk']
PADLOCK = ['.ggg.',
           'g...g',
           'kbbbk',
           'bhbbB',
           'bbkbB',
           'kBBBk']
PADLOCK_OPEN = ['.ggg..',
                'g...g.',
                'g.....',
                'kbbbk.',
                'bhbbB.',
                'bbkbB.',
                'kBBBk.']
# the oil can, lying on its side under the table where it rolled (the lines say so): the icon's can turned on its side
# a quarter turn (exact for pixels), spout up
can = small('oil_can', cells_high=13)
PROPS = {'prop_scissors': small('wick_scissors', cells_wide=10, rotate=1), 'prop_kipper': small('kipper', cells_wide=9, rotate=1),
         'prop_oil_can': np.rot90(can, -1).copy(), 'prop_padlock': pix(PADLOCK),
         'prop_padlock_open': pix(PADLOCK_OPEN), 'prop_matches': pix(MATCHBOX),
         'prop_wet_matches': pix(MATCHBOX, wet=True)}
for name, img in PROPS.items():
    save([img], name, frame_rate=0)

meta = {'frame_width': W, 'frame_height': H, 'stride_px': stride_px, 'mouth': list(MOUTH), 'reach': REACH}
json.dump(meta, open('sprites/keeper.json', 'w'), indent=2)
print(f'keeper {W}x{H} (k {k_side:.2f}/{k_fb:.2f}), stride {stride_px} px, mouth {MOUTH}; reach {REACH} (k {k_rc:.2f}); '
      f'cat k {k_cat:.2f}; {len(art)} icons; props {", ".join(PROPS)}')
