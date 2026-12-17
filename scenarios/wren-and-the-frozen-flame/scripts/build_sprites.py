#!/usr/bin/env python3
"""Wren and the Frozen Flame: every sprite and icon, from Gemini's raw sheets to the game's 480x270 pixel grid.

Each raw sheet is keyed (pure #0000FF, advkit.sprites.keyed), cut into figures (connected pieces) and READ on a grid
whose step makes the figure the size it is in the game, one value per cell at the cell's centre (advkit.pixgrid; never
averaged, never resampled), so one sprite pixel is one room pixel at `scale: 2.0` (the Millpond's and Follow the
Water's method).

    sprites/raw/wren_side.png        Wren facing us + four side walk frames   (scripts/prompts/wren_side.txt)
    sprites/raw/wren_front_back.png  walking toward us (four) and away (four) (prompts/wren_front_back.txt)
    sprites/raw/wren_kneel.png       nine kneeling frames: the cure, the sneeze in the jar, the spring (prompts/wren_kneel.txt)
    sprites/raw/wren_stand.png       six standing frames: the smoke at the hive, the pepper in mitts (prompts/wren_stand.txt)
    sprites/raw/cinder.png           Cinder cold (eyes open, shut) and warm (smiling, grinning)   (prompts/cinder.txt)
    items/raw/items.png              the ten things she carries, on one sheet               (prompts/items.txt)

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which apply_art.py reads):
    sprites/hero_idle.png   2 columns (still, a breath) x 3 rows (down, right, up)
    sprites/hero_walk.png   4 columns (stride, pass, stride, pass) x 3 rows (right, down, up): steps on 0 and 2
    sprites/hero_talk.png   3 mouths (closed, half, open) on the front idle frame, drawn on the grid
    sprites/pose_<set>_<n>.png  the five poses, four steps each (feed, jar and spring kneel facing left; hive faces
                            left; pepper faces right), every step of a set in one cell size, feet on one spot
    sprites/cinder_cold.png, cinder_warm.png   Cinder's loops
    sprites/prop_mortar.png, prop_jar.png, prop_mitts.png   the mortar and jar on the workbench, the mitts in the cabinet
    items/<item>.png        inventory icons
    sprites/wren.json       frame size, stride, mouth, each pose set's hand offset from its feet (for apply_art.py)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
HERO_H = 112         # Wren standing, in game pixels (41% of the 270-pixel picture: an indoor hero, the Millpond's 120 less a little)
CINDER_W = 100       # Cinder lying down, nose to tail, in game pixels: she fills her nest
SCALE = 2.0          # one sprite pixel = one game pixel on the 960x540 stage (480x270)
UX, UY = 960 / 480, 720 / 270   # 960x720 units per game pixel, across and down
OUTLINE = (24, 20, 30)


def figures(path, min_px=4000, row_height=None, group=0):
    rgb, mask = S.keyed(path)
    return rgb, S.components(mask, min_px, row_height, group)


def fringe(cell):
    """Cell centres on the blue screen's blend at the figure's edge read as bright blue: paint them as the outline."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    blue = (c[..., 3] > 0) & (rgb[..., 2] - rgb[..., :2].max(2) > 55) & (rgb[..., 2] > 90)
    c[blue, :3] = OUTLINE
    return c


def read(rgb, piece, step, fill=True):
    """One figure read on a grid of `step` raw pixels per game pixel (phase fitted on the whole sheet). `fill` closes
    the figure's holes (the blue between an arm and the body stays blue: keyed off by fringe's outline rule is wrong
    there, so holes that are pure screen are cut out again)."""
    sl, own = piece
    if fill:
        filled = ndimage.binary_fill_holes(own)
        screen = ~S.key_blue(rgb[sl])
        own = filled & ~(screen & ~own)
    crop = S.rgba(rgb, sl, own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))


def merge(pieces):
    """Several pieces of one figure (a puff of smoke above a jar) as one piece."""
    y0 = min(p[0][0].start for p in pieces); y1 = max(p[0][0].stop for p in pieces)
    x0 = min(p[0][1].start for p in pieces); x1 = max(p[0][1].stop for p in pieces)
    own = np.zeros((y1 - y0, x1 - x0), bool)
    for sl, o in pieces:
        own[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] |= o
    return (slice(y0, y1), slice(x0, x1)), own


def grid_figures(path, cols, rows, min_px=300):
    """A sheet laid out as a cols x rows grid: the biggest piece in each grid cell is that frame's figure, and every
    smaller piece (smoke and steam drawn apart from a jar) joins the figure nearest to it. In reading order."""
    rgb, mask = S.keyed(path)
    Hs, Ws = mask.shape
    pieces = S.components(mask, min_px)
    bins = {}
    for sl, own in pieces:
        cy = (sl[0].start + sl[0].stop) / 2; cx = (sl[1].start + sl[1].stop) / 2
        bins.setdefault((int(cy * rows / Hs), int(cx * cols / Ws)), []).append((sl, own))
    mains = {k: max(v, key=lambda p: p[1].sum()) for k, v in bins.items()}
    groups = {k: [m] for k, m in mains.items()}

    def gap(a, b):
        dy = max(0, a[0].start - b[0].stop, b[0].start - a[0].stop)
        dx = max(0, a[1].start - b[1].stop, b[1].start - a[1].stop)
        return dx * dx + dy * dy
    for sl, own in pieces:
        if any(sl is m[0] for m in mains.values()):
            continue
        k = min(mains, key=lambda k: gap(sl, mains[k][0]))
        groups[k].append((sl, own))
    return rgb, [merge(groups[k]) for k in sorted(groups)]


def h(piece):
    return piece[0][0].stop - piece[0][0].start


def w(piece):
    return piece[0][1].stop - piece[0][1].start


def breath(cell):
    """A breath: everything above the waist (the top 55% of the figure) one pixel higher."""
    cell = np.concatenate([np.zeros((1,) + cell.shape[1:], np.uint8), cell])
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, cut = ys[0], ys[0] + int((ys[-1] - ys[0]) * 0.55)
    out = cell.copy()
    out[top - 1:cut] = cell[top:cut + 1]
    return out


def save(cells, name, folder='sprites', **kw):
    return S.save_sheet(cells, f'{folder}/{name}.png', scale=SCALE, file=f'{folder}/{name}.png', **kw)


def head_width(rgba):
    al = rgba[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = al[ys[0]:ys[0] + max(2, int((ys[-1] - ys[0]) * 0.12))]
    return max(int(np.ptp(np.nonzero(r)[0])) + 1 for r in top if r.any())


# ── a side walk's far-leg half (Follow the Water's swap_legs, for Wren's olive-tan trousers) ─────────────────────
# Gemini drew the near leg in front on both strides; side-on the far-leg half has the same silhouette, so frame 3's
# legs get their light and dark tones swapped, and frame 4's shins and boots.
def lum(px):
    return px[..., 0] * 0.3 + px[..., 1] * 0.59 + px[..., 2] * 0.11


def classes(cell):
    """Her trousers are olive to tan: red and green close together, both well above blue (not the brown apron or boots,
    where red leads green)."""
    rgb = cell[..., :3].astype(int); a = cell[..., 3] > 0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    cloth = a & (abs(r - g) < 28) & (g > b + 14) & (r + g + b > 90)
    return a, cloth


def leg_split(cell):
    a, cloth = classes(cell)
    H, W = a.shape
    rows = [y for y in range(int(H * 0.45), H) if cloth[y].sum() >= 4]
    hem = rows[0]
    gap_y, gap_x = None, None
    for y in range(hem + 2, H):
        xs = np.nonzero(a[y])[0]
        if len(xs) < 2: continue
        inside = np.nonzero(~a[y, xs[0]:xs[-1] + 1])[0]
        if len(inside):
            gap_y, gap_x = y, xs[0] + int(np.median(inside)); break
    split = {}
    x = gap_x
    for y in range(gap_y, H):
        xs = np.nonzero(a[y])[0]
        if len(xs) < 2: split[y] = x; continue
        inside = np.nonzero(~a[y, xs[0]:xs[-1] + 1])[0]
        if len(inside): x = xs[0] + int(np.median(inside))
        split[y] = x
    xs = np.nonzero(a[hem])[0]
    top_x = (xs[0] + xs[-1]) / 2
    for y in range(hem, gap_y):
        t = (y - hem) / max(1, gap_y - hem)
        split[y] = int(round(top_x + (gap_x - top_x) * t))
    return hem, split


def tone_swap(rgb, part, front, back, levels=4, min_gap=1):
    out = rgb.copy()
    m = part & (front | back)
    if m.sum() < 8 or (part & front).sum() < 3 or (part & back).sum() < 3: return out
    L = lum(rgb.astype(float))
    edges = np.quantile(L[m], np.linspace(0, 1, levels + 1)[1:-1])
    lev = np.digitize(L, edges)
    colour = [np.median(rgb[m & (lev == k)], 0) if (m & (lev == k)).any() else None for k in range(levels)]
    gap = max(int(round(np.median(lev[part & front]) - np.median(lev[part & back]))), min_gap)
    for sel, d in ((part & back, gap), (part & front, -gap)):
        for y, x in zip(*np.nonzero(sel)):
            k = int(np.clip(lev[y, x] + d, 0, levels - 1))
            if colour[k] is not None: out[y, x] = colour[k]
    return out


def swap_legs(cell, kind='contact'):
    out = cell.copy()
    a, cloth = classes(cell)
    hem, split = leg_split(cell)
    H, W = a.shape
    yy, xx = np.mgrid[0:H, 0:W]
    sx = np.array([split.get(y, 10**6 if y < hem else 0) for y in range(H)])[:, None]
    gap_top = min([y for y in split if y >= hem and not a[y, split[y]]] or [H])
    top = hem if kind == 'contact' else gap_top - (gap_top - hem) // 3
    legs = a & (yy >= top)
    front, back = legs & (xx > sx), legs & (xx < sx)
    rgb = cell[..., :3]
    boot = legs & ~cloth & (lum(rgb.astype(float)) > 30)
    res = tone_swap(rgb, cloth, front, back, levels=5, min_gap=2)
    res = tone_swap(res, boot, front, back, levels=3)
    out[..., :3] = res
    return out


# ── Wren ────────────────────────────────────────────────────────────────────────────────────────────────────────
side_rgb, side = figures('sprites/raw/wren_side.png')
fb_rgb, fb = figures('sprites/raw/wren_front_back.png', row_height=300)
assert len(side) == 5 and len(fb) == 8, (len(side), len(fb))
k_side = h(side[0]) / HERO_H
k_fb = float(np.median([h(p) for p in fb])) / HERO_H
idle_front = read(side_rgb, side[0], k_side)
A, B, C, D = [read(side_rgb, side[i], k_side) for i in (1, 2, 3, 4)]
walk_r = [A, B, swap_legs(C), swap_legs(D, 'pass')]
walk_d = [read(fb_rgb, fb[i], k_fb) for i in (0, 1, 2, 3)]
walk_u = [read(fb_rgb, fb[i], k_fb) for i in (4, 5, 6, 7)]
stand_r, stand_u = walk_r[1], walk_u[1]

all_cells, W, H = S.cells([idle_front, breath(idle_front), stand_r, breath(stand_r), stand_u, breath(stand_u),
                           *walk_r, *walk_d, *walk_u], anchor='head', pad=1)
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]


def mouth_at(cell):
    """The middle of her mouth on the front idle frame: skin pixels of the face, about 80% of the way down it."""
    rgb = cell[..., :3].astype(int); a = cell[..., 3] > 0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = a & (r > 150) & (r > g + 25) & (g > b + 5)
    Hh = cell.shape[0]
    rows = [y for y in range(int(Hh * 0.25)) if skin[y].sum() >= 3]
    face_top, face_bot = rows[0], rows[-1]
    y = face_top + int(round((face_bot - face_top) * 0.78))
    xs = np.nonzero(skin[y])[0]
    return int(round(xs.mean())), y


def talk_frame(cell, wd, hg):
    out = cell.copy()
    if wd:
        x, y = MOUTH
        out[y:y + hg, x - wd // 2:x - wd // 2 + wd, :3] = (110, 40, 44)
    return out


MOUTH = mouth_at(idle[0][0])
talk = [[talk_frame(idle[0][0], 0, 0), talk_frame(idle[0][0], 3, 1), talk_frame(idle[0][0], 4, 2)]]
save(idle, 'hero_idle', frame_rate=2, directions=['down', 'right', 'up'])
save(walk, 'hero_walk', frame_rate=0, directions=['right', 'down', 'up'])
save(talk, 'hero_talk', frame_rate=0, directions=['down'])

from advkit import walk as walkkit
stride_px = round(walkkit.footfall(walkkit.measure(walk[0]), plants=(0, 2), scale=1.0), 1)

# ── her poses: read at the step that makes her head as wide as on the walk sheet, so she poses at her own size ──
side_head = head_width(S.rgba(side_rgb, *side[1])) / k_side
kn_rgb, kn = grid_figures('sprites/raw/wren_kneel.png', 3, 3)
st_rgb, st = grid_figures('sprites/raw/wren_stand.png', 3, 2)
assert len(kn) == 9 and len(st) == 6, (len(kn), len(st))
k_kn = float(np.median([head_width(S.rgba(kn_rgb, *p)) for p in kn])) / side_head
# the standing poses hold jars, smoke and mitts at head height, so they are sized by height instead: the body (the
# biggest piece) of the second frame, its wisp of smoke apart, stands as tall as she does
_m = S.key_blue(st_rgb)
_cell = _m[:st_rgb.shape[0] // 2, st_rgb.shape[1] // 3:st_rgb.shape[1] * 2 // 3]
k_st = h(max(S.components(_cell, 4000), key=lambda p: p[1].sum())) / HERO_H
kneel = [read(kn_rgb, p, k_kn) for p in kn]
stand = [read(st_rgb, p, k_st) for p in st]
# which way each raw frame faces: the kneeling sheet came back facing right except its last frame; the standing
# sheet faces left. Every set is turned to face its thing: Cinder and the spring are left of her, the hive left,
# the pepper plant right.
LEFT = lambda c, faces_right: S.mirror(c) if faces_right else c
POSES = {   # set: (frames for steps 1-4, facing in the game)
    'feed': ([LEFT(kneel[i], True) for i in (0, 1, 1, 2)], 'left'),
    'jar': ([LEFT(kneel[i], True) for i in (3, 4, 5, 5)], 'left'),
    'spring': ([LEFT(kneel[6], True), LEFT(kneel[7], True), LEFT(kneel[7], True), kneel[8]], 'left'),
    'hive': ([stand[i] for i in (0, 0, 1, 2)], 'left'),
    'pepper': ([S.mirror(stand[i]) for i in (3, 4, 5, 5)], 'right'),
}
HANDS = {}
for name, (frames, facing) in POSES.items():
    pc, PW, PH = S.cells(frames, anchor='feet', pad=1)
    for i, c in enumerate(pc, 1):
        save([c], f'pose_{name}_{i}', frame_rate=0)
    # the reach: the furthest pixel toward the thing (left or right) on the first step, as an offset from the feet
    al = pc[0][..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    hx = int(xs[0]) + 1 if facing == 'left' else int(xs[-1]) - 1
    hy = float(np.nonzero(al[:, max(0, hx - 1):hx + 2].any(1))[0].mean())
    HANDS[name] = {'frame_width': PW, 'frame_height': PH, 'facing': facing,
                   'hand_dx': round((hx + 0.5 - PW / 2) * UX), 'hand_dy': round((PH - hy) * UY)}

# ── Cinder ───────────────────────────────────────────────────────────────────────────────────────────────────────
cd_rgb, cd = grid_figures('sprites/raw/cinder.png', 2, 2)
assert len(cd) == 4, len(cd)
k_cd = float(np.median([w(p) for p in cd[:2]])) / CINDER_W
cold_a, cold_b, warm_a, warm_b = [read(cd_rgb, p, k_cd) for p in cd]
cc, _, _ = S.cells([cold_a, breath(cold_a), cold_b, breath(cold_b), warm_a, breath(warm_a), warm_b], anchor='feet', pad=1)
# cold: a slow shivering breath, her eyes closing now and then; warm: breathing, a grin with a flicker of flame
save([cc[i] for i in (0, 1, 0, 1, 0, 1, 2, 3, 2, 3, 0, 1)], 'cinder_cold', frame_rate=2)
save([cc[i] for i in (4, 5, 4, 5, 6, 6, 4, 5)], 'cinder_warm', frame_rate=2)
CINDER = {'frame_width': cc[0].shape[1], 'frame_height': cc[0].shape[0]}

# ── icons and the props laid in the rooms ───────────────────────────────────────────────────────────────────────
it_rgb, it_mask = S.keyed('items/raw/items.png')
_, its = grid_figures('items/raw/items.png', 4, 3)
NAMES = ['oven_mitts', 'mortar', 'empty_jar', 'smoke_jar', 'fire_pepper', 'honeycomb', 'pepper_mortar', 'cold_tonic',
         'warm_tonic', 'frost_stone_plain', 'frost_stone']
assert len(its) == len(NAMES), len(its)
it_grid = P.grid_of(it_rgb.astype(np.uint8))
ICON_CELLS = 40
art = {}
for (sl, own), name in zip(its, NAMES):
    big = slice(max(0, sl[0].start - 8), sl[0].stop + 8), slice(max(0, sl[1].start - 8), sl[1].stop + 8)
    m = it_mask[big]
    crop = S.rgba(it_rgb, big, m)
    art[name] = crop
    n = max(1, round(max(own.shape) / it_grid[0] / ICON_CELLS))
    step = it_grid[0] * n
    cell = fringe(S.crop_to_content(P.cells(crop, (step, step, it_grid[2], it_grid[3]), off=(big[0].start, big[1].start))))
    side_ = max(cell.shape[:2]) + 2
    sq = np.zeros((side_, side_, 4), np.uint8)
    S.paste(sq, cell, (side_ - cell.shape[1]) // 2, (side_ - cell.shape[0]) // 2)
    k = max(1, 200 // side_)
    if name != 'frost_stone_plain':              # two eggs came back: the one with frost on it is the frost-stone
        Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')


def small(name, cells_wide):
    """A world sprite from an icon's art: read at a step that makes it `cells_wide` game pixels across."""
    crop = art[name]
    al = crop[..., 3] > 0
    ys, xs = np.nonzero(al)
    step = (np.ptp(xs) + 1) / cells_wide
    g = P.grid_of(crop[..., :3], step)
    return fringe(S.crop_to_content(P.cells(crop, g)))


PROPS = {'prop_mortar': small('mortar', 22), 'prop_jar': small('empty_jar', 11), 'prop_mitts': small('oven_mitts', 16)}
for name, img in PROPS.items():                       # a clear pixel round the top and sides: the frame edge is never
    save([np.pad(img, ((1, 0), (1, 1), (0, 0)))], name, frame_rate=0)   # the jar's glass (check-pixel-art)

meta = {'frame_width': W, 'frame_height': H, 'stride_px': stride_px, 'mouth': list(MOUTH), 'poses': HANDS,
        'cinder': CINDER}
json.dump(meta, open('sprites/wren.json', 'w'), indent=2)
print(f'wren {W}x{H} (k {k_side:.2f}/{k_fb:.2f}; poses {k_kn:.2f}/{k_st:.2f}), stride {stride_px} px, mouth {MOUTH}; '
      f'cinder k {k_cd:.2f} {CINDER}; poses {HANDS}')
