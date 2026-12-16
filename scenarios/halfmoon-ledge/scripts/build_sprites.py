#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: every sprite and icon, from Gemini's raw sheets to the game's 320x180 pixel grid.

Each raw sheet is keyed (pure #0000FF, advkit.sprites.key_blue), cut into figures (connected pieces) and READ on a
grid whose step makes the figure the size it is in the game, one value per cell at the cell's centre
(advkit.pixgrid; never averaged, never resampled), so one sprite pixel is one room pixel at `scale: 3.0`.

    sprites/raw/keeper_side.png        idle (front) + four side walk frames   (scripts/prompts/keeper_side.txt)
    sprites/raw/keeper_front_back.png  four walking toward us, four away      (scripts/prompts/keeper_front_back.txt)
    sprites/raw/keeper_kneel.png       stoop, kneel and reach, kneel           (scripts/prompts/keeper_kneel.txt)
    sprites/raw/cat.png                Commodore: five loaves, two eating      (scripts/prompts/cat.txt)
    items/raw/items.png                ten objects in two rows of five         (scripts/prompts/items.txt)

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which build_scenario.py reads):
    sprites/keeper_idle.png   2 columns (still, a breath) x 3 rows (down, right, up)
    sprites/keeper_walk.png   4 columns (stride, pass, stride, pass) x 3 rows (right, down, up): steps on 0 and 2
    sprites/keeper_talk.png   3 mouths (closed, half, open) on the front idle frame, drawn on the grid
    sprites/keeper_kneel_r.png / _l.png   stoop then kneel, played once (play_pose), facing right / left
    sprites/cat_loaf.png, sprites/cat_eat.png
    sprites/prop_*.png        the scissors on their nail, the kipper on its plate, the oil can, the padlock (shut,
                              open), the matchbox drying on the stove: small world sprites read from the icons' art
    items/<item>.png          inventory icons, on their own grid, drawn 5x
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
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

# kneeling: the stoop and the kneel, played once; the kneel two thirds of his standing height
kn_rgb, kn = figures('sprites/raw/keeper_kneel.png')
assert len(kn) == 3, len(kn)
k_kn = h(kn[1]) / round(HERO_H * 0.68)                            # kneeling, he is about two thirds of his height
kneel = [read(kn_rgb, kn[i], k_kn) for i in (0, 1)]
kc, KW, KH = S.cells(kneel, anchor='left', pad=1)                  # the back boot stays put as he goes down
save(kc, 'keeper_kneel_r', frame_rate=3, loop=False)
save([S.mirror(c) for c in kc], 'keeper_kneel_l', frame_rate=3, loop=False)

# ── Commodore ───────────────────────────────────────────────────────────────────────────────────────────────────
cat_rgb, cat = figures('sprites/raw/cat.png', min_px=6000, row_height=300)
assert len(cat) == 7, len(cat)
k_cat = (cat[0][0][1].stop - cat[0][0][1].start) / 26             # a big tom: 26 game pixels nose to tail
loaf = [read(cat_rgb, cat[i], k_cat) for i in (0, 1, 2, 3)]
eat = [read(cat_rgb, cat[i], k_cat) for i in (5, 6)]
lc, _, _ = S.cells(loaf, anchor='feet', pad=0)
ec, _, _ = S.cells(eat, anchor='feet', pad=0)
# a slow loop: calm, eyes shut, an ear flick, the tail lifting, held long
save(lc, 'cat_loaf', frame_rate=2, sequence=[0, 0, 0, 1, 1, 1, 1, 2, 1, 1, 1, 3, 3, 1, 1, 0])
save([S.mirror(c) for c in ec], 'cat_eat', frame_rate=3, sequence=[0, 0, 1, 0, 1, 1])   # faces left, at the dish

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

PROPS = {'prop_scissors': small('wick_scissors', cells_wide=10, rotate=1), 'prop_kipper': small('kipper', cells_wide=9, rotate=1),
         'prop_oil_can': small('oil_can', cells_high=10), 'prop_padlock': small('padlock', cells_high=5),
         'prop_padlock_open': small('padlock_open', cells_high=6), 'prop_matches': small('dry_matches', cells_high=6),
         'prop_wet_matches': small('wet_matches', cells_high=6)}
for name, img in PROPS.items():
    save([img], name, frame_rate=0)

meta = {'frame_width': W, 'frame_height': H, 'stride_px': stride_px, 'mouth': list(MOUTH),
        'kneel': {'frame_width': KW, 'frame_height': KH}}
json.dump(meta, open('sprites/keeper.json', 'w'), indent=2)
print(f'keeper {W}x{H} (k {k_side:.2f}/{k_fb:.2f}), stride {stride_px} px, mouth {MOUTH}; kneel {KW}x{KH} (k {k_kn:.2f}); '
      f'cat k {k_cat:.2f}; {len(art)} icons; props {", ".join(PROPS)}')
