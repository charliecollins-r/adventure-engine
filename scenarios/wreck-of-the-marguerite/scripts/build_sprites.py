#!/usr/bin/env python3
"""The Wreck of the Marguerite: every sprite, prop and icon, from Gemini's raw sheets to the game's 480x270 grid.

Each raw sheet is keyed, cut into figures (connected pieces) and READ on a grid whose step makes the figure the size it
is in the game, one value per cell at the cell's centre (advkit.pixgrid; never averaged, never resampled), so one
sprite pixel is one room pixel at `scale: 2.0` (the method of Follow the Water's build_sprites.py).

    sprites/raw/ida_model.png        front, side and back, standing in her boots (prompts/ida_model.txt): the idle frames
                                     and the identity reference for every other sheet of her
    sprites/raw/ida_side_walk.png    the heavy side walk, four frames (refs ida_model.png, ref_pose_guide.png)
    sprites/raw/ida_front_back.png   four toward us, two away
    sprites/raw/ida_poses.png        3x3: floating, swim A, swim B / kneel, pry, hammer / reach up afloat, on the
                                     line, spanner
    sprites/raw/launch_people.png    Teo at the pump (two), Teo talking, his portrait; Odile sitting, with Pomme,
                                     (an unused figure), her portrait
    sprites/raw/sea_life.png         Sully walking (two), at the charge, pointing up; the grouper (three); the lamp;
                                     a turtle (two), an eagle ray (two)
    sprites/raw/boats.png            the liner lit, the liner (darkened here), the Varga launch, the Corbett launch
    items/raw/items_a.png, items_b.png   the icons, twelve each

The sheets from gemini-2.5-flash-image come back on a blue gradient with lighter panels, not #0000FF: they are keyed
by their distance from the blue around each pixel, and blue-dominant pixels are dropped (key()).

Writes each sheet with its sidecar (advkit.sprites.save_sheet), read by build_scenario.py:
    sprites/ida_idle.png (2 cols: still, breath; rows down, right, up), ida_walk.png (4 cols; right, down, up),
    ida_float.png and ida_swim.png (2 cols; right, down, up), ida_<pose>.png, sprites/ida.json (stride, chest points)
    sprites/teo.png, odile.png, odile_doll.png, portraits/teo.png, portraits/odile.png
    sprites/sully.png (walk), sully_charge.png, sully_point.png, grouper.png, grouper_gape.png, turtle.png, ray.png,
    sprites/liner_lit.png, liner_dark.png, lamp_on.png (the worn lamp)
    sprites/prop_<name>.png   props read small from the icons' art (the basket, Pomme in the bunk, the tin, ...)
    sprites/bubbles.png, fish.png   small life drawn here pixel by pixel
    items/<item>.png          inventory icons
"""
import json, os, sys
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
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
HERO_H = 92          # Ida standing in her boots, helmet to soles, in game pixels (a third of the 270-pixel picture)
SCALE = 2.0
OUTLINE = (20, 22, 34)


def key(path, thresh=46, pure=False):
    """(rgb, mask): figure pixels on a blue screen. Pure #0000FF sheets key by blueness; the cheap model's gradient
    sheets by distance from the median background around each pixel, minus anything strongly blue-dominant."""
    rgb = S.load_rgb(path)
    r, g, b = [rgb[..., i].astype(int) for i in range(3)]
    bluish = (b > r + 55) & (b > g + 28)
    if pure:
        return rgb, ~bluish
    small = rgb[::8, ::8].astype(float)
    bg = np.stack([ndimage.median_filter(small[..., c], size=25, mode='nearest') for c in range(3)], -1)
    bg = np.repeat(np.repeat(bg, 8, 0), 8, 1)[:rgb.shape[0], :rgb.shape[1]]
    d = np.sqrt(((rgb - bg) ** 2).sum(2))
    mask = (d > thresh) & ~(bluish & (d < 140))
    mask = ndimage.binary_opening(mask, iterations=1)
    return rgb, mask


def figures(path, min_px=3000, row_height=None, group=0, pure=False, **kw):
    rgb, mask = key(path, pure=pure, **kw)
    return rgb, S.components(mask, min_px, row_height, group)


def fringe(cell):
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    blue = al & (rgb[..., 2] - rgb[..., :2].max(2) > 60) & (rgb[..., 2] > 120)
    edge = al & ndimage.binary_dilation(~al, iterations=1)
    blue |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 30)
    c[blue, :3] = OUTLINE
    return c


def read(rgb, piece, step):
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))


def h(piece):
    return piece[0][0].stop - piece[0][0].start


def w(piece):
    return piece[0][1].stop - piece[0][1].start


def breath(cell):
    cell = np.concatenate([np.zeros((1,) + cell.shape[1:], np.uint8), cell])
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, cut = ys[0], ys[0] + int((ys[-1] - ys[0]) * 0.5)
    out = cell.copy()
    out[top - 1:cut] = cell[top:cut + 1]
    return out


def save(cells, name, **kw):
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE, **kw)


def helmet(cell):
    """The helmet's copper in a frame: the biggest copper piece (not the boots' brass)."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    copper = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(copper)
    return lab == (1 + int(np.argmax(ndimage.sum(copper, lab, range(1, n + 1)))))


def hose(cell):
    """Where her air hose (the view's character.tether, `anchor: "hose"`) clips on in a frame: the middle of the
    helmet's copper, wherever the frame has it (upright, on a stroke, on her knees, face down on the bottom, on the
    line). The line is drawn behind her, so it leaves the helmet's rim toward the launch on every frame."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    copper = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(copper)
    sizes = ndimage.sum(copper, lab, range(1, n + 1))
    keep = np.isin(lab, 1 + np.nonzero(sizes >= 30)[0])
    ys, xs = np.nonzero(keep)
    top = ys.min()
    # the helmet is the highest copper in every frame (the breastplate joins it below on the frames toward us, and
    # is the bigger piece on the float): the copper in a band one helmet tall from its top
    band = ys < top + HELMET_PX
    return [int(round(xs[band].mean())), int(round(ys[band].mean()))]


HELMET_PX = 20      # the helmet's height in frame pixels, measured on the idle frames


def hoses(rows):
    """One hose point per frame, rows of them (the anchors shape: one list per row)."""
    rows = [list(r) for r in rows] if isinstance(rows[0], (list, tuple)) else [list(rows)]
    return {'hose': [[hose(c) for c in r] for r in rows]}


def chest(cell):
    """The middle of her brass breastplate in a frame: the figure's centre column at 36% of the way down it."""
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    y = int(ys[0] + (ys[-1] - ys[0]) * 0.36)
    xs = np.nonzero(al[y])[0]
    return [int((xs[0] + xs[-1]) // 2), y]


# ── Ida ─────────────────────────────────────────────────────────────────────────────────────────────────────────
md_rgb, md = figures('sprites/raw/ida_model.png', pure=True)
sw_rgb, sw = figures('sprites/raw/ida_side_walk.png', pure=True)
fb_rgb, fb = figures('sprites/raw/ida_front_back.png', pure=True)
assert len(md) == 3 and len(sw) == 4 and len(fb) == 6, (len(md), len(sw), len(fb))
k_md = h(md[0]) / HERO_H
k_sw = k_md * float(np.median([h(p) for p in sw])) / h(md[1])
k_fb = k_md * float(np.median([h(p) for p in fb])) / h(md[0])
idle_front, idle_side, idle_back = [read(md_rgb, p, k_md) for p in md]
# The side walk's far-leg half (walk_legs.swap_legs, Halfmoon Ledge's method): Gemini drew the near (tan) leg in front
# on both strides, so frame 2 (the stride drawn with the near arm forward) and frame 3 (the second pass) trade the
# legs' colours: on the stride the tan leg behind and the teal leg in front, on the pass the standing shin teal.
from walk_legs import swap_legs


def suit(rgb, a):
    """Her diving dress: tan canvas (red and green close, both over blue; not skin, where red leads) or its teal
    shading."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    tan = (r > g - 5) & (r - g < 30) & (g > b + 8) & (r + g + b > 200)
    teal = (g > r + 5) & (b > r) & (r + g + b > 90)
    return tan | teal


def lit(rgb):
    return rgb[..., 0] > rgb[..., 1] - 5          # the tan, lit side (the teal shade has green over red)


A, B, C, D = [read(sw_rgb, p, k_sw) for p in sw]
walk_r = [A, B,
          swap_legs(C, 'contact', cloth=suit, near=lit, legs_from=0.5, wedge=0.1, boots=False),
          swap_legs(D, 'pass', cloth=suit, near=lit, legs_from=0.5, smooth=5, boots=False)]
walk_d = [read(fb_rgb, fb[i], k_fb) for i in (0, 1, 2, 3)]
walk_u = [read(fb_rgb, fb[i], k_fb) for i in (4, 5, 4, 5)]
ps_rgb, ps = figures('sprites/raw/ida_poses.png', 2500, row_height=300, pure=True)
assert len(ps) == 9, len(ps)
POSE_NAMES = ['float', 'swim_a', 'swim_b', 'kneel', 'pry', 'hammer', 'reach', 'rope', 'spanner']
k_ps = float(np.median([h(ps[i]) for i in (4, 5, 8)])) / HERO_H
pose = {n: read(ps_rgb, p, k_ps) for n, p in zip(POSE_NAMES, ps)}
# the floating figures face left on the sheet where they reach up: every side frame faces right in the game
if np.nonzero(pose['reach'][..., 3].any(0))[0].mean() > pose['reach'].shape[1] / 2:
    pass

all_cells, W, H = S.cells([idle_front, breath(idle_front), idle_side, breath(idle_side), idle_back, breath(idle_back),
                           *walk_r, *walk_d, *walk_u], anchor='feet', pad=1)
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]
save(idle, 'ida_idle', frame_rate=1.5, directions=['down', 'right', 'up'], anchors=hoses(idle))
save(walk, 'ida_walk', frame_rate=0, directions=['right', 'down', 'up'], anchors=hoses(walk))
from advkit import walk as walkkit
stride_px = round(walkkit.footfall(walkkit.measure(walk[0]), plants=(0, 2), scale=1.0), 1)

# floating: the float frame (toward us, socks dangling) and the two swim strokes, one sheet size for both sets.
# Anchored at the feet, so the figure's bottom sits on the floor point the engine walks.
fl = pose['float']
fcells, FW, FH = S.cells([fl, breath(fl), pose['swim_a'], pose['swim_b']], anchor='feet', pad=1)
# Her air hose (the view's character.tether, `anchor: "hose"`) clips onto her helmet on every frame. The swim strokes
# lie across the frame, feet-anchored, so their helmets sat lower than the upright float's: when she turned from a
# stroke to the float (swimming up or down the screen) the helmet, and the hose's end with it, jumped. Each stroke is
# moved inside its cell so its hose point lands exactly on the upright float's: one point of the frame for every
# float and swim frame, so turning never moves the line's end.
# the cell grows 6 px a side (the upright frames stay centred), so the stroke's legs still fit once its helmet is
# in the middle
fcells = [np.pad(c, ((0, 0), (6, 6), (0, 0))) for c in fcells]
FW += 12
# The point is on the frame's middle column, so a turn (the frame mirrored) never moves it either; the upright frames
# move sideways onto it (their breath frame by the same step, so the breath still shows), the strokes onto it whole.
HOSE_AT = (FW // 2, hose(fcells[0])[1])


def helmet_on_hose(cell, by=None):
    hx, hy = hose(by if by is not None else cell)
    dx, dy = int(round(HOSE_AT[0] - hx)), int(round(HOSE_AT[1] - hy))
    ys, xs = np.nonzero(cell[..., 3] > 0)
    assert xs.min() + dx >= 0 and xs.max() + dx < FW and ys.min() + dy >= 0 and ys.max() + dy < FH, (dx, dy)
    out = np.zeros_like(cell)
    out[ys + dy, xs + dx] = cell[ys, xs]
    return out


fcells = [helmet_on_hose(fcells[0]), helmet_on_hose(fcells[1], by=fcells[0]), helmet_on_hose(fcells[2]), helmet_on_hose(fcells[3])]

# Afloat she hovers HOVER pixels off the floor point (her shadow stays on the floor under her), and she gets there
# slowly: the lift (boots off) rises from her standing frame, boots and all, until its helmet meets the float's, then
# the float's own figure rises the last few pixels; the settle (boots on) is the same frames backwards. The hose's
# end rides the helmet the whole way, so taking the boots off or putting them on never makes the line jump.
HOVER = 5
fcells = [np.pad(c, ((0, HOVER), (0, 0), (0, 0))) for c in fcells]
FH += HOVER


def in_float_cell(cell, raise_px=0, toward=1.0):
    """A frame in the float cell, its feet raise_px above the floor point; sideways, `toward` of the way from where
    the frame stands in its own cell (centred on the same point) to its hose point on the float's column."""
    hx, _ = hose(cell)
    ys, xs = np.nonzero(cell[..., 3] > 0)
    own = (FW - cell.shape[1]) / 2
    dx = int(round(own + toward * (HOSE_AT[0] - hx - own)))
    dy = (FH - 1 - raise_px) - ys.max()
    assert xs.min() + dx >= 0 and xs.max() + dx < FW and ys.min() + dy >= 0, (dx, dy)
    out = np.zeros((FH, FW, 4), cell.dtype)
    out[ys + dy, xs + dx] = cell[ys, xs]
    return out


stand = all_cells[0]                                           # her idle frame toward us
rise = (FH - 1 - HOVER - int(np.nonzero(fcells[0][..., 3].any(1))[0][0])) \
    - (H - 1 - int(np.nonzero(stand[..., 3].any(1))[0][0]))    # how far her helmet climbs before the float takes over
assert rise >= 0, rise
steps = sorted({round(rise * k / 4) for k in range(5)})
LIFT = [in_float_cell(stand, raise_px=r, toward=k / (len(steps) - 1)) for k, r in enumerate(steps)] \
    + [in_float_cell(fcells[0], raise_px=h) for h in (1, 3)] + [fcells[0]]
LIFT = [LIFT] * 3                                              # toward us whatever way she faced (play_pose facing)
save(LIFT, 'ida_lift', frame_rate=6, directions=['right', 'down', 'up'], loop=False, anchors=hoses(LIFT))
SETTLE = [row[::-1] for row in LIFT]
save(SETTLE, 'ida_settle', frame_rate=6, directions=['right', 'down', 'up'], loop=False, anchors=hoses(SETTLE))
FLOAT = [[fcells[2], fcells[2]], [fcells[0], fcells[1]], [fcells[0], fcells[1]]]
SWIM = [[fcells[2], fcells[3]], [fcells[0], fcells[1]], [fcells[0], fcells[1]]]
save(FLOAT, 'ida_float', frame_rate=1, directions=['right', 'down', 'up'], anchors=hoses(FLOAT))
save(SWIM, 'ida_swim', frame_rate=2.5, directions=['right', 'down', 'up'], anchors=hoses(SWIM))

# collapsing where she stands (the deaths, play_pose sprite_set): standing, to her knees, face down on the bottom;
# afloat, she sinks from the float straight to lying. Read from frames already drawn (no new picture); one cell
# size for all, feet at the bottom centre, so the lying body spreads both ways from where she stood.
# Each starts on the frame she was showing, row by row as her idle and float sets do (right, down, up), so the pose
# never pops at its start: booted, her idle side, front or back; afloat, the float's stroke where the float set puts
# it (its helmet on the same spot) or its upright frame.
ccells, CW, CH = S.cells([idle_side, pose['kneel'], pose['swim_a'], idle_front, idle_back], anchor='feet', pad=1)
kneel_c, lying_c = ccells[1], ccells[2]
COLLAPSE = [[ccells[0], kneel_c, lying_c], [ccells[3], kneel_c, lying_c], [ccells[4], kneel_c, lying_c]]
# the body stays where it falls; the hose follows the helmet down (anchors: the tether's `anchor: "hose"`)
save(COLLAPSE, 'ida_collapse', frame_rate=3, directions=['right', 'down', 'up'], loop=False, anchors=hoses(COLLAPSE))
# the sink in the float sheet's own cell (feet at the same bottom centre), so its first frame is the float's own
assert FW >= CW and FH >= CH and (FW - CW) % 2 == 0, (FW, FH, CW, CH)
kneel_f, lying_f = (np.pad(c, ((FH - CH, 0), ((FW - CW) // 2,) * 2, (0, 0))) for c in (kneel_c, lying_c))
SINK = [[fcells[2], kneel_f, lying_f], [fcells[0], kneel_f, lying_f], [fcells[0], kneel_f, lying_f]]
save(SINK, 'ida_sink', frame_rate=2.5, directions=['right', 'down', 'up'], loop=False, anchors=hoses(SINK))

POSES = {}
for name in ('kneel', 'pry', 'hammer', 'reach', 'rope', 'spanner'):
    (cr,), PW, PH = S.cells([pose[name]], anchor='feet', pad=1)
    save([cr], f'ida_{name}', frame_rate=0, anchors=hoses([cr]))   # the hose's point (a pose prop's tether)
    POSES[name] = {'frame_width': PW, 'frame_height': PH}

anchors = {
    'idle': [[chest(c) for c in row] for row in idle],
    'walk': [[chest(c) for c in row] for row in walk],
    'float': [[chest(fcells[2])] * 2, [chest(fcells[0]), chest(fcells[1])], [chest(fcells[0]), chest(fcells[1])]],
    'swim': [[chest(fcells[2]), chest(fcells[3])], [chest(fcells[0]), chest(fcells[1])],
             [chest(fcells[0]), chest(fcells[1])]],
}
json.dump({'stride_px': stride_px, 'frame_width': W, 'frame_height': H, 'float_size': [FW, FH], 'poses': POSES,
           'chest': anchors}, open('sprites/ida.json', 'w'), indent=1)

# ── the people on the launch ───────────────────────────────────────────────────────────────────────────────────
lp_rgb, lp = figures('sprites/raw/launch_people.png', 2500, row_height=330, group=14)
assert len(lp) == 8, len(lp)
TEO_H = 80
k_teo = h(lp[2]) / TEO_H
teo = [read(lp_rgb, lp[i], k_teo) for i in (0, 1, 2)]
tc, _, _ = S.cells(teo, anchor='feet', pad=1)
save([tc[0], tc[1]], 'teo', frame_rate=1.4)
ODILE_H = 60                                  # sitting, hat to heel
k_od = h(lp[4]) / ODILE_H
oc, _, _ = S.cells([read(lp_rgb, lp[i], k_od) for i in (4, 5)], anchor='feet', pad=1)
save([oc[0]], 'odile', frame_rate=0)
save([oc[1]], 'odile_doll', frame_rate=0)
os.makedirs('portraits', exist_ok=True)
for i, who in ((3, 'teo'), (7, 'odile')):
    pc = read(lp_rgb, lp[i], h(lp[i]) / 64)
    Image.fromarray(np.repeat(np.repeat(pc, 3, 0), 3, 1), 'RGBA').save(f'portraits/{who}.png')

# ── the sea's people and creatures ──────────────────────────────────────────────────────────────────────────────
sl_rgb, sl = figures('sprites/raw/sea_life.png', 1500, row_height=260, group=3)
assert len(sl) == 12, len(sl)
k_sully = float(np.median([h(sl[i]) for i in (0, 1, 3)])) / HERO_H
sully = [read(sl_rgb, sl[i], k_sully) for i in (0, 1, 2, 3)]
sc, _, _ = S.cells(sully, anchor='feet', pad=1)
save([sc[0], sc[1]], 'sully', frame_rate=2)
save([sc[2]], 'sully_charge', frame_rate=0)
save([sc[3]], 'sully_point', frame_rate=0)
GROUPER_W = 104
gr = [read(sl_rgb, sl[i], w(sl[i]) / GROUPER_W) for i in (4, 5, 6)]
gc, _, _ = S.cells(gr, anchor='feet', pad=1)
save([gc[0], gc[1]], 'grouper', frame_rate=1.2)
save([gc[2]], 'grouper_gape', frame_rate=0)
lamp = read(sl_rgb, sl[7], h(sl[7]) / 11)
save([lamp], 'lamp_on', frame_rate=0)
tt = [read(sl_rgb, sl[i], w(sl[i]) / 30) for i in (8, 9)]
tcs, _, _ = S.cells(tt, anchor='feet', pad=1)
save(tcs, 'turtle', frame_rate=2)
rr = [read(sl_rgb, sl[i], w(sl[i]) / 34) for i in (10, 11)]
rcs, _, _ = S.cells(rr, anchor='feet', pad=1)
save(rcs, 'ray', frame_rate=2)

# ── boats, for the opening and the ending ───────────────────────────────────────────────────────────────────────
bt_rgb, bt = figures('sprites/raw/boats.png', 1500, row_height=300, group=10)
assert len(bt) == 4, len(bt)
liner = read(bt_rgb, bt[0], w(bt[0]) / 120)
dark = read(bt_rgb, bt[1], w(bt[1]) / 120)
rgb = dark[..., :3].astype(int)
lit = (dark[..., 3] > 0) & (rgb[..., 0] > 170) & (rgb[..., 1] > 130) & (rgb[..., 2] < 140)
dark[lit, :3] = (34, 38, 52)                   # every window put out: the same ship after the strike
lc, _, _ = S.cells([liner, dark], anchor='feet', pad=1)
# A ship sits IN the sea, never on top of it (the owner, Dec 17 2026): the hull is cut at its waterline, a third of the
# way up from the keel, so the sea painted behind it shows where the bottom of the hull would be.
lit_cell = lc[0]
ys = np.nonzero((lit_cell[..., 3] > 0).any(1))[0]
deck = 48                                        # the main deck's rail, in the sheet's rows (the hull runs 48..keel)
WATERLINE = ys[-1] - (ys[-1] - deck + 1) // 3    # the last row above the sea: the keel, the red boot-top and the bottom
afloat = lit_cell[:WATERLINE + 1].copy()         # third of the hull go under


def wash(cell, row, colour=(150, 172, 204)):
    """The sea lapping at the hull along the waterline: every other hull pixel on the last row goes pale."""
    c = cell.copy()
    xs = np.nonzero(c[row, :, 3] > 0)[0]
    for x in xs[::2]:
        c[row, x, :3] = colour
    if len(xs):
        c[row, xs[-1], :3] = colour              # the bow's own little wave
    return c


save([wash(afloat, WATERLINE)], 'liner_lit', frame_rate=0)
# the same ship struck: every window put out, the smoke gone, sinking bow first THROUGH the surface. Each frame is
# tilted and lowered in code (nearest pixels) and cut at the same waterline, so the sea swallows the hull instead of the
# hull sliding down in front of the sea; the intro plays the frames in place.
struck = lit_cell.copy()
rgb = struck[..., :3].astype(int)
windows = (struck[..., 3] > 0) & (rgb[..., 0] > 170) & (rgb[..., 1] > 130) & (rgb[..., 2] < 180)
struck[windows, :3] = (34, 38, 52)
struck[:27, :90] = 0                              # the smoke trail (the mast, right of it, stays)
struck[:32, :58] = 0
SINK_FRAMES, TILT, M = 18, 14.0, 24
tall = np.zeros((struck.shape[0] + 2 * M, struck.shape[1] + 2 * M, 4), np.uint8)
tall[M:M + struck.shape[0], M:M + struck.shape[1]] = struck
wl = M + WATERLINE                                # the waterline row in the padded frame
top = M + int(np.nonzero((struck[..., 3] > 0).any(1))[0][0])
frames = []
for k in range(SINK_FRAMES):
    t = k / (SINK_FRAMES - 1)
    ang = TILT * min(1.0, t / 0.55)
    down = int(round((wl - top + 14) * t * t))    # slow at first, then gone (the mast's tip under by the last frame)
    turned = np.stack([ndimage.rotate(tall[..., c], -ang, reshape=False, order=0, mode='constant', cval=0)
                       for c in range(4)], -1)
    sunk = np.zeros_like(turned)
    sunk[down:] = turned[:turned.shape[0] - down]
    cell = sunk[:wl + 1].copy()
    cell[..., 3] = np.where(cell[..., 3] > 0, 255, 0)
    if (cell[wl, :, 3] > 0).any():                # foam where the hull breaks the surface
        xs = np.nonzero(cell[wl, :, 3] > 0)[0]
        for x in range(max(0, xs[0] - 2), min(cell.shape[1], xs[-1] + 3)):
            if (x + k) % 3:
                cell[wl, x] = (186, 204, 226, 255)
        cell[wl - 1, xs[::3], :3] = (150, 172, 204)
    frames.append(cell)
save(frames, 'liner_dark', frame_rate=6)
# ── icons ───────────────────────────────────────────────────────────────────────────────────────────────────────
NAMES_A = ['hammer', 'knife', 'photograph', 'clamp', 'lamp', 'pomme', 'store_key', 'crowbar',
           'spanner', 'lard', 'ledger_page', 'oilskin']
NAMES_B = ['sealed_cylinder', 'morse_card', 'spoon', 'locket', 'pocket_watch', 'log_page', 'boots', 'tin',
           'tin_open', 'basket', 'charge']
ICON_CELLS = 30
SHEET_ONLY = {'boots', 'tin', 'tin_open', 'basket', 'charge'}
art = {}
for path, names, rh in (('items/raw/items_a.png', NAMES_A, 280), ('items/raw/items_b.png', NAMES_B, 250)):
    rgb, its = figures(path, 1000, row_height=rh, group=6)
    its = [p for p in its if max(h(p), w(p)) > 40]
    assert len(its) == len(names), (path, len(its))
    for (sl_, own), name in zip(its, names):
        art[name] = S.rgba(rgb, sl_, ndimage.binary_fill_holes(own))
        step = max(own.shape) / ICON_CELLS
        g = P.grid_of(rgb.astype(np.uint8), step)
        cell = fringe(S.crop_to_content(P.cells(art[name], g, off=(sl_[0].start, sl_[1].start))))
        side_ = max(cell.shape[:2]) + 2
        sq = np.zeros((side_, side_, 4), np.uint8)
        S.paste(sq, cell, (side_ - cell.shape[1]) // 2, (side_ - cell.shape[0]) // 2)
        k = max(1, 200 // side_)
        if name not in SHEET_ONLY:    # drawn on the sheets for the props only: no item of that name
            Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')


def small(name, cells_wide):
    crop = art[name]
    al = crop[..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    g = P.grid_of(crop[..., :3], (np.ptp(xs) + 1) / cells_wide)
    return fringe(S.crop_to_content(P.cells(crop, g)))


# props: things lying in the rooms, read small from their icons' art (one picture, two sizes)
PROPS = {'basket': 14, 'pomme': 10, 'tin': 10, 'tin_open': 12, 'charge': 14, 'pocket_watch': 6}
for name, cw in PROPS.items():
    save([small(name, cw)], f'prop_{name}', frame_rate=0)


# ── small life drawn here pixel by pixel ────────────────────────────────────────────────────────────────────────
def pix(rows, pal):
    a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                a[y, x] = (*pal[ch], 255)
    return a


FISH_PAL = {'y': (250, 214, 64), 'o': (236, 140, 40), 'k': (30, 30, 46), 'w': (255, 250, 220)}
FISH = [['..yy...', '.yyyyk.', 'oyywyyy', '.yyyyk.', '..yy...'],
        ['.yy....', 'oyyyyk.', '.yywyyy', 'oyyyyk.', '.yy....']]
save([pix(f, FISH_PAL) for f in FISH], 'fish', frame_rate=4)
print(f'sprites: Ida {W}x{H} (stride {stride_px}), float {FW}x{FH}, poses {POSES}')
