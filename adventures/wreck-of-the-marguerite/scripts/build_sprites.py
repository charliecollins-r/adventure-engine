#!/usr/bin/env python3
"""The Wreck of the Marguerite: every sprite, prop and icon, from Gemini's raw sheets to the game's 480x270 grid.

Each raw sheet is keyed, cut into figures (connected pieces) and READ on a grid whose step makes the figure the size it
is in the game, one value per cell at the cell's centre (advkit.pixgrid; never averaged, never resampled), so one
sprite pixel is one room pixel at `scale: 2.0` (the method of Follow the Water's build_sprites.py).

    sprites/raw/ida_sheet3.png       Ida, 19 figures on three rows (prompts/ida_sheet3.txt, refs the cabin painting and
                                     ref_layout_ida.png, the mannequin guide from layout_guide.py that sets every
                                     figure's place and height): idle front, side, back; four toward us; four side
                                     steps; three away; four swim strokes (glide, pull, kick, recover); lying down
    sprites/raw/poses_people3.png    21 figures (prompts/poses_people3.txt, refs ref_layout_poses.png): kneel, pry,
                                     hammer, spanner, reach, on the line, floating front and 3/4, slumped; Sully
                                     walking (two), at the charge, pointing up; Teo at the pump (two), talking; Odile
                                     sitting, with Pomme; Teo's and Odile's portraits
    sprites/raw/ida_strike.png       Ida side-on with the hammer: raised, half-way, the blow (prompts/ida_strike.txt,
                                     refs ref_layout_strike.png from layout_guide.py strike; round 9)
    sprites/raw/sea_life.png         the grouper (three), the lamp, a turtle (two), an eagle ray (two) (its Sully
                                     figures are no longer read)
    sprites/raw/boats.png            the liner lit, the liner (darkened here), the Varga launch, the Corbett launch
    items/raw/items_a.png, items_b.png   the icons, twelve each

Each group of figures is read at the drawing's own grid (GRID, 2.865 picture pixels a block: Gemini copies the block
size of the room attached), or coarser only where it was drawn taller than it stands in the game (step_for()).
Older sheets come back on a blue gradient with lighter panels, not #0000FF: they are keyed
by their distance from the blue around each pixel, and blue-dominant pixels are dropped (key()).

Writes each sheet with its sidecar (advkit.sprites.save_sheet), read by build_adventure.py:
    sprites/ida_idle.png (2 cols: still, breath; rows down, right, up), ida_walk.png (4 cols; right, down, up),
    ida_float.png (2 cols) and ida_swim.png (6 cols: one stroke), each with per-frame hose anchors; ida_collapse,
    ida_sink, ida_lift, ida_settle, ida_<pose>.png, ida_strike_up/mid/hit.png (round 9, from ida_strike.png: her
    side-on hammer blow, the climax's answer struck on the plating), sprites/ida.json (stride, chest points)
    sprites/teo.png, odile.png, odile_doll.png, portraits/teo.png, portraits/odile.png
    sprites/sully.png (walk), sully_charge.png, sully_turn.png (his helmet turned to her hammer), sully_tap.png (his
        hammer lifted, then down: the climax's W-H-O), sully_point.png, grouper.png, grouper_gape.png, turtle.png, ray.png,
    sprites/liner_lit.png, liner_dark.png, lamp_on.png (the worn lamp)
    sprites/prop_<name>.png   props read small from the icons' art (the basket, Pomme in the bunk, the tin, ...)
    sprites/bubbles.png, fish.png, edison_cylinder.png   small life drawn here pixel by pixel (the last: Anton's
        cylinder turning on the Edison in the finale)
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
HERO_H = 93          # Ida standing in her boots, helmet to soles, in game pixels (a third of the 270-pixel picture)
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


def unpurple(cell, whole=True):
    """The last keying pass on a figure: the blue screen leaves a violet and navy cast where it soaked into dark
    shadows (behind Ida's helmet, side-on, a patch of indigo) and pale lavender specks on the outline. Nothing of hers
    is violet or blue (her suit's shadows are teal, green as much as blue), so on her (`whole`) every violet or navy
    pixel turns a neutral of its own brightness (dark ones the hose's rubber black) and a pale one on the edge goes;
    on the others (Teo's stripes, Odile's skirt are blue) only the outline is cleaned."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    al = c[..., 3] > 0
    edge = al & ndimage.binary_dilation(~al, iterations=1)
    cast = al & (((b > g + 15) & (r >= g - 4)) | ((b > r + 30) & (b > g + 30)))
    if not whole:
        cast &= edge
    lum = (0.3 * r + 0.59 * g + 0.11 * b).astype(int)
    halo = cast & edge & (lum > 120)
    dark = cast & ~halo & (lum < 70)
    mid = cast & ~halo & ~dark
    c[halo, 3] = 0
    c[dark, :3] = (28, 27, 28)
    c[mid, 0], c[mid, 1], c[mid, 2] = lum[mid], np.maximum(lum[mid] - 3, 0), np.maximum(lum[mid] - 8, 0)
    return c


SOURCE_ONLY = {'odile_doll', 'sully_charge', 'sully_point'}   # sully_point: build_reactions.py's sully_point_react (round 20)


def save(cells, name, **kw):
    if name.startswith(('ida_', 'teo', 'odile', 'sully')):
        clean = lambda c: [clean(x) for x in c] if isinstance(c, (list, tuple)) else \
            unpurple(c, whole=name.startswith('ida_'))
        cells = clean(cells)
    # build inputs only (build_reactions.py, build_win.py, build_closeups.py read them; the game shows the sheets made
    # from them) live in sprites/source/, where the pack and the unused-files check leave them (round 11)
    folder = 'sprites/source' if name in SOURCE_ONLY else 'sprites'
    return S.save_sheet(cells, f'{folder}/{name}.png', scale=SCALE, **kw)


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


def hoses(rows, at=None):
    """One hose point per frame, rows of them (the anchors shape: one list per row); `at` picks the point."""
    rows = [list(r) for r in rows] if isinstance(rows[0], (list, tuple)) else [list(rows)]
    return {'hose': [[(at or hose)(c) for c in r] for r in rows]}


def hose_back(cell):
    """Where the hose clips on a prone frame (side-on facing right): the back of the helmet, its top toward her
    shoulders. A prone diver's fitting points up and back; at the helmet's middle the line, coming in from in front
    of her when she faces it, looked tied to her outstretched glove (Dec 20 2026, the stair hall facing left)."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    copper = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(copper)
    keep = np.isin(lab, 1 + np.nonzero(ndimage.sum(copper, lab, range(1, n + 1)) >= 30)[0])
    ys, xs = np.nonzero(keep)
    band = ys < ys.min() + HELMET_PX
    hx, w = xs[band].mean(), xs[band].max() - xs[band].min()
    return [int(round(hx - 0.25 * w)), int(ys.min() + 2)]


def hose_drop(cell):
    """Where the hose clips on a prone frame drawn with the line in front of her (the float, the swim and their reaches;
    sprite set `tether_trail` since polish round 5, drawn behind her): the back edge of the helmet at its middle, on the fitting's collar. Polish round 4: from
    the top of the helmet (hose_back) a line drawn in front, hanging to the floor, ran down across the helmet's side
    port; from its back edge it hangs over her shoulder, a hose dropping off the back of the helmet."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    copper = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(copper)
    keep = np.isin(lab, 1 + np.nonzero(ndimage.sum(copper, lab, range(1, n + 1)) >= 30)[0])
    ys, xs = np.nonzero(keep)
    y = int(ys.min() + HELMET_PX * 0.55)
    return [int(xs[ys == y].min()) - 1, y]      # on the fitting's dark collar, just off the copper


def hose_front(cell):
    """Where the hose meets a prone frame (side-on facing right) while she swims toward where it comes from: her
    underside at the waist, 42% of the figure's length in from her boots, two pixels up from its lowest drawn pixel
    there. From the back of the helmet (hose_back) the line, coming in from in front of her, ran behind her
    outstretched arm and seemed to end at her glove (round 12, swimming left); the engine uses this point then
    (tether `front_anchor`), and hose_back while the line trails behind her."""
    a = cell[..., 3] > 0
    ys, xs = np.nonzero(a)
    col = int(round(xs.min() + 0.42 * (xs.max() - xs.min())))
    rows = np.nonzero(a[:, col])[0]
    return [col, int(rows.max()) - 2]


def hoses_prone(rows, upright=0, front=False, drop=False):
    """hoses() for prone rows: the back of the helmet (hose_back; `drop`: its back edge, hose_drop, for a line drawn
    in front of her), the first `upright` frames of each row by hose()."""
    rows = [list(r) for r in rows] if isinstance(rows[0], (list, tuple)) else [list(rows)]
    back = hose_drop if drop else hose_back
    d = {'hose': [[hose(c) if i < upright else back(c) for i, c in enumerate(r)] for r in rows]}
    if front:       # the swim and the float: the underside point for a line in front of her (hose_front)
        d['hose_front'] = [[hose_front(c) for c in r] for r in rows]
    return d


def chest(cell):
    """The middle of her brass breastplate in a frame: the figure's centre column at 36% of the way down it."""
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    y = int(ys[0] + (ys[-1] - ys[0]) * 0.36)
    xs = np.nonzero(al[y])[0]
    return [int((xs[0] + xs[-1]) // 2), y]


# ── Ida ─────────────────────────────────────────────────────────────────────────────────────────────────────────
# Redrawn Dec 18 2026 (the owner: the first Ida was "too blurry"): drawn simple and bold AT the game's pixel size, on
# the rooms' own grid, so each sheet is read one cell per room pixel (GRID) and nothing is read down. Two sheets, each
# laid out by a mannequin guide (scripts/layout_guide.py) that fixes every figure's place, pose and size:
#   ida_sheet3.png     row 1 idle front, side, back, the walk toward us (4); row 2 the side walk (4), the walk away (3);
#                      row 3 four breaststrokes and lying face down
#   poses_people3.png  row 1 kneel, pry, hammer, spanner, reach up afloat, on the line, float toward us, float side-on;
#                      row 2 slumped on her knees, Sully (walk 2, charge, point), Teo (pump down, up, talking);
#                      row 3 Odile sitting, with the doll, the portraits of Teo, Odile in her hat (and one unused)
GRID = 2.865         # the rooms' pixel size in Gemini's 1376x768 pictures (build_rooms.py checks every room is on it)


def step_for(pieces, tall):
    """The read step for a group of figures: the grid's own, unless Gemini drew them taller than they stand in the
    game, then the step that makes their median height `tall` (never finer than the grid: no cell is read twice)."""
    return max(GRID, float(np.median([h(p) for p in pieces])) / tall)


I_RGB, IS = figures('sprites/raw/ida_sheet3.png', 1200, row_height=280, pure=True)
P_RGB, PS = figures('sprites/raw/poses_people3.png', 1200, row_height=290, pure=True, group=4)
assert len(IS) == 19 and len(PS) == 21, (len(IS), len(PS))
k_i1 = step_for(IS[0:7], HERO_H)                  # row 1 came out 99 cells tall: read at 94
k_i2 = step_for(IS[7:14], HERO_H)                 # row 2 at 93: its own grid
k_sw = k_i2
k_p = step_for([PS[i] for i in (2, 3)], HERO_H - 2)    # the hammer and the spanner stand a little braced
idle_front, idle_side, idle_back = [read(I_RGB, IS[i], k_i1) for i in (0, 1, 2)]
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


# The side walk's far-leg half (walk_legs.swap_legs): Gemini drew the near (tan) leg in front on both strides, so
# frame 3 (the stride with the near arm forward) trades the legs' colours: the far, teal leg leads. The second pass
# stays as drawn: in the new art the passing leg is hidden behind the standing one from hip to boot (one leg's
# silhouette), and trading colours there only broke the leg into tan and teal patches.
A, B, C, D = [read(I_RGB, IS[i], k_i2) for i in (7, 8, 9, 10)]
walk_r = [A, B, swap_legs(C, 'contact', cloth=suit, near=lit, legs_from=0.5, wedge=0.1, boots=False), D]
walk_d = [read(I_RGB, IS[i], k_i1) for i in (3, 4, 5, 6)]
walk_u = [read(I_RGB, IS[i], k_i2) for i in (11, 12, 13, 12)]
k_swim = k_i2
# the breaststroke in order: glide (arms ahead), pull (arms swept back), the kick drawn up (knees bent), recover
# (hands coming forward past the helmet, the legs kicking straight), back to the glide
swims = [read(I_RGB, IS[i], k_swim) for i in (14, 16, 15, 17)]
lying = read(I_RGB, IS[18], k_swim)


def unpole(cell):
    """Take out a line Gemini drew through a pose although the prompt said not to (the shot line in the rope frame):
    the column of flat grey running the cell's height and its dark outline either side. Where the line crossed her
    body the gap takes the colour beside it; where it ran in the open it goes."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    grey = al & (np.ptp(rgb, axis=2) < 16) & (rgb.mean(2) > 95) & (rgb.mean(2) < 150)
    x = int(np.argmax(grey.sum(0)))
    dark = al & (rgb.sum(2) < 110)
    for y in range(c.shape[0]):
        for xx, from_x in ((x - 1, x - 2), (x, x - 2), (x + 1, x + 2)):
            if not (grey[y, xx] if xx == x else dark[y, xx]):
                continue
            inside = al[y, x - 2] and al[y, x + 2] and not grey[y, x - 2] and not grey[y, x + 2]
            c[y, xx] = c[y, from_x] if inside else 0
    al = c[..., 3] > 0
    for y in range(c.shape[0]):           # what is left of the line above her fists: rows a pixel or three wide
        if al[y].sum() > 3:
            break
        c[y] = 0
    return S.crop_to_content(c)


pose = {n: read(P_RGB, PS[i], k_p) for n, i in (('kneel', 0), ('pry', 1), ('hammer', 2), ('spanner', 3),
                                                 ('reach', 4), ('rope', 5), ('slump', 8))}
pose['rope'] = unpole(pose['rope'])
# afloat toward us: frame 8 (her face in the window, socks dangling; frame 7's window came out empty)
pose['float'] = read(P_RGB, PS[7], step_for([PS[7]], HERO_H))

all_cells, W, H = S.cells([idle_front, breath(idle_front), idle_side, breath(idle_side), idle_back, breath(idle_back),
                           *walk_r, *walk_d, *walk_u], anchor='feet', pad=1)
if W % 2:      # an even cell, so a hose point mirrored for the left-facing frames (FW - x) lands on its own pixel
    all_cells = [np.pad(c, ((0, 0), (0, 1), (0, 0))) for c in all_cells]
    W += 1
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]
save(idle, 'ida_idle', frame_rate=1.5, directions=['down', 'right', 'up'], anchors=hoses(idle))
save(walk, 'ida_walk', frame_rate=0, directions=['right', 'down', 'up'], anchors=hoses(walk))
from advkit import walk as walkkit
stride_px = round(walkkit.footfall(walkkit.measure(walk[0]), plants=(0, 2), scale=1.0), 1)

# Floating: the float frame (toward us, socks dangling) and the four breaststrokes, one cell size for both sets.
# Anchored at the feet, so the figure's bottom sits on the floor point the engine walks.
fl = pose['float']
fcells, FW, FH = S.cells([fl, breath(fl), *swims], anchor='feet', pad=1)
# Her air hose (the view's character.tether, `anchor: "hose"`) clips onto her helmet on every frame: each stroke is
# moved inside its cell so its hose point lands exactly on the upright float's, on the cell's middle column, so a
# stroke, a turn (the frame mirrored) or a stop never moves the line's end. The cell grows so the strokes fit.
PADX = 40
fcells = [np.pad(c, ((24, 0), (PADX, PADX), (0, 0))) for c in fcells]
FW += 2 * PADX
FH += 24
HOSE_AT = (FW // 2, hose(fcells[0])[1])


def helmet_on_hose(cell, by=None):
    hx, hy = hose(by if by is not None else cell)
    dx, dy = int(round(HOSE_AT[0] - hx)), int(round(HOSE_AT[1] - hy))
    ys, xs = np.nonzero(cell[..., 3] > 0)
    assert xs.min() + dx >= 0 and xs.max() + dx < FW and ys.min() + dy >= 0 and ys.max() + dy < FH, (dx, dy)
    out = np.zeros_like(cell)
    out[ys + dy, xs + dx] = cell[ys, xs]
    return out


fcells = [helmet_on_hose(fcells[0]), helmet_on_hose(fcells[1], by=fcells[0])] + [helmet_on_hose(c) for c in fcells[2:]]
# crop the cell to what the frames use (the shared padding was generous), keeping the hose on the middle column
used = np.nonzero(np.any([c[..., 3] > 0 for c in fcells], axis=0))
top = int(used[0].min()) - 1
half = int(max(HOSE_AT[0] - used[1].min(), used[1].max() - HOSE_AT[0])) + 2
fcells = [c[top:, HOSE_AT[0] - half:HOSE_AT[0] + half] for c in fcells]   # even: the hose x is its own mirror (FW - x)
FH, FW = fcells[0].shape[:2]
HOSE_AT = (half, HOSE_AT[1] - top)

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


S1, S2, S3, S4 = fcells[2:6]


def copper_w(cell):
    """How wide her helmet is in a frame: the biggest piece of copper (the helmet, or helmet and breastplate)."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    cop = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(cop)
    big = lab == 1 + int(np.argmax(ndimage.sum(cop, lab, range(1, n + 1))))
    xs = np.nonzero(big)[1]
    return int(xs.max() - xs.min() + 1)


# Afloat she is always the prone swim, side-on (owner, Dec 20 2026: no floating upright). ida_float.png (laid out by
# layout_guide.py float) draws the tip forward from upright to the glide, a copy of the glide, and three prone
# moments: both hands up at the hose coupling (the leak clamp), fouled in the net, yanked ahead by the near hand. It
# was drawn bigger than its guide: read so its glide's helmet is as wide as the glide's own (S1).
FL_RGB, FLP = figures('sprites/raw/ida_float.png', 1200, row_height=380, pure=True, group=4)
assert len(FLP) == 6, len(FLP)
k_fl = GRID * copper_w(read(FL_RGB, FLP[2], GRID)) / copper_w(S1)
TIP1, TIP2, _, REACH_F, NET_F, YANK_F = [read(FL_RGB, p, k_fl) for p in FLP]


def on_hose(cell, w=None, hgt=None):
    """A frame in a float-shaped cell (w x hgt, padded round the float cell so its feet point, the bottom centre,
    is the float's), its helmet on the float's hose point: the tether's end never moves between frames."""
    w, hgt = w or FW, hgt or FH
    tx, ty = HOSE_AT[0] + (w - FW) // 2, HOSE_AT[1] + (hgt - FH)
    hx, hy = hose(cell)
    ys, xs = np.nonzero(cell[..., 3] > 0)
    dx, dy = tx - hx, ty - hy
    assert xs.min() + dx >= 0 and xs.max() + dx < w and ys.min() + dy >= 0 and ys.max() + dy < hgt, (dx, dy, w, hgt)
    out = np.zeros((hgt, w, 4), cell.dtype)
    out[ys + dy, xs + dx] = cell[ys, xs]
    return out


# the lift (boots off): her side idle rises until its helmet meets the float's hose point, tips forward through the
# two drawn frames and lies out in the glide the float holds; the settle (boots on) is the same frames backwards.
# One row, side-on (left mirrored), so it starts and ends the way she faces.
stand = all_cells[2]                                           # her idle frame side-on
rise = max(hose(in_float_cell(stand))[1] - HOSE_AT[1], 0)      # how far her helmet climbs to the hose point
steps = sorted({round(rise * k / 4) for k in range(5)})
LIFT = [[in_float_cell(stand, raise_px=r, toward=k / max(1, len(steps) - 1)) for k, r in enumerate(steps)]
        + [on_hose(TIP1), on_hose(TIP2), S1]]
save(LIFT, 'ida_lift', frame_rate=6, directions=['right'], loop=False, anchors=hoses_prone(LIFT, len(steps)))
SETTLE = [row[::-1] for row in LIFT]
save(SETTLE, 'ida_settle', frame_rate=6, directions=['right'], loop=False,
     anchors={'hose': [hoses_prone(LIFT, len(steps))['hose'][0][::-1]]})


def body_box(row):
    """The opaque union over a row's frames, in frame pixels: the set's click box (sprite set `hitbox`)."""
    ys, xs = np.nonzero(np.any([c[..., 3] > 0 for c in row], axis=0))
    return {'x': int(xs.min()), 'y': int(ys.min()), 'width': int(xs.max() - xs.min() + 1),
            'height': int(ys.max() - ys.min() + 1)}


def body_shadow(box):
    """A faint shadow on the floor a little under the prone body (screen pixels from the feet point, the set's
    scale): afloat there is no floor point under her body, and the old shadow sat a body length below it. It lies
    FLOAT_GAP under her belly, not against it (round 14: tucked right under her, the glide read as crawling on the
    boards in the galley, bridge, dining saloon and music salon); the gap is what says she is off the floor."""
    return {'width': 132, 'height': 12, 'offset_x': round((box['x'] + box['width'] / 2 - FW / 2) * SCALE),
            'offset_y': -round((FH - (box['y'] + box['height'])) * SCALE) + FLOAT_GAP,
            'color': 'rgba(10,30,50,0.6)', 'opacity': 0.62}


FLOAT_GAP = 30          # screen pixels from the bottom of her body to the shadow's middle: about 25 of clear water


# afloat and still she holds the glide (the stroke the swim starts from, so a start or stop never pops); six frames,
# 1.2 s a stroke: the glide holds half of it, then the pull, the kick drawn up and the recovery are quick (an even
# count, as every walk cycle here). Swimming toward or away from us is side-on too (the engine picks left or right).
FLOAT = [[S1, S1]]
SWIM = [[S1, S1, S1, S2, S3, S4]]
SWIM_FPS = 5
fb, sb = body_box(FLOAT[0]), body_box(SWIM[0])
save(FLOAT, 'ida_float', frame_rate=1, directions=['right'], anchors=hoses_prone(FLOAT, front=True, drop=True), hitbox=fb,
     shadow=body_shadow(fb))
save(SWIM, 'ida_swim', frame_rate=SWIM_FPS, directions=['right'], anchors=hoses_prone(SWIM, front=True, drop=True), hitbox=sb,
     shadow=body_shadow(sb))
# the prone moments afloat, each from the glide: the leak clamp (hands to the coupling, held) and her two deaths
# afloat (fouled in the net, yanked ahead), in one cell padded round the float's so the net's cords fit
PW_F, PH_F = FW + 60, FH + 20
GLIDE_P = on_hose(S1, PW_F, PH_F)
save([[GLIDE_P, on_hose(REACH_F, PW_F, PH_F)]], 'ida_reach_float', frame_rate=0, directions=['right'], loop=False,
     anchors=hoses_prone([[GLIDE_P, on_hose(REACH_F, PW_F, PH_F)]], drop=True))
for name, f in (('net', NET_F), ('yank', YANK_F)):
    row = [GLIDE_P, on_hose(f, PW_F, PH_F), on_hose(f, PW_F, PH_F)]
    save([row], f'ida_die_{name}_float', frame_rate=2, directions=['right'], loop=False, anchors=hoses_prone([row]))

# collapsing where she stands (the deaths, play_pose sprite_set): standing, slumped on her knees, face down on the
# bottom; afloat, she sinks from the float to her knees and down. One cell size for all, feet at the bottom centre,
# so the lying body spreads both ways from where she stood. Each starts on the frame she was showing, row by row as
# her idle and float sets do (right, down, up), so the pose never pops at its start.
ccells, CW, CH = S.cells([idle_side, pose['slump'], lying, idle_front, idle_back], anchor='feet', pad=1)
if CW % 2:
    ccells = [np.pad(c, ((0, 0), (0, 1), (0, 0))) for c in ccells]
    CW += 1
kneel_c, lying_c = ccells[1], ccells[2]
COLLAPSE = [[ccells[0], kneel_c, lying_c], [ccells[3], kneel_c, lying_c], [ccells[4], kneel_c, lying_c]]
save(COLLAPSE, 'ida_collapse', frame_rate=3, directions=['right', 'down', 'up'], loop=False, anchors=hoses(COLLAPSE))
# the sink in the float sheet's own cell (feet at the same bottom centre), so its first frame is the float's own
GW, GH = max(FW, CW), max(FH, CH)


def into(c, w, hgt):
    return np.pad(c, ((hgt - c.shape[0], 0), ((w - c.shape[1]) // 2, (w - c.shape[1] + 1) // 2), (0, 0)))


SINK = [[into(S1, GW, GH), into(kneel_c, GW, GH), into(lying_c, GW, GH)]]   # from the glide she was in
save(SINK, 'ida_sink', frame_rate=2.5, directions=['right'], loop=False,
     anchors={'hose': [[hose_back(SINK[0][0])] + [hose(c) for c in SINK[0][1:]]]})

def booted(cell):
    """Polish round 2 (the standing reach drew her in her socks on tiptoe, from the float sheet: she seemed to
    levitate at the bow's clamp and the engine store): her weighted boots from her idle back frame laid under the
    reach's trouser cuffs, soles on the cell's bottom row. The grey socks (the rows under the last row of trouser
    canvas) are cleared first; the boots are centred under the legs."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    sock = a & (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 45) & ((r + g + b) > 330)
    frac = sock.sum(1) / np.maximum(a.sum(1), 1)
    top = cell.shape[0] - 1
    while top > cell.shape[0] * 0.75 and (frac[top - 1] > 0.3 or not a[top - 1].any()):
        top -= 1                                    # up through the sock rows from the soles
    print(f'  ida_reach: socks from row {top} of {cell.shape[0]} replaced by her boots')
    out = cell.copy()
    out[top:] = 0
    legs = np.nonzero(a[top - 4:top].any(0))[0]
    back = all_cells[4]
    bh = back.shape[0]
    boots = back[bh - (cell.shape[0] - top):]       # as many rows of her idle's feet as the socks took
    bx = np.nonzero((boots[..., 3] > 0).any(0))[0]
    dx = int(round((legs.min() + legs.max()) / 2 - (bx.min() + bx.max()) / 2))
    ys, xs = np.nonzero(boots[..., 3] > 0)
    keep = (xs + dx >= 0) & (xs + dx < cell.shape[1])
    out[top + ys[keep], xs[keep] + dx] = boots[ys[keep], xs[keep]]
    return out


POSES = {}
for name in ('kneel', 'pry', 'reach', 'rope', 'spanner'):   # polish round 2: the stern's taps are strike_back
    (cr,), PW, PH = S.cells([pose[name]], anchor='feet', pad=1)
    if name == 'reach':
        cr = booted(cr)
    save([cr], f'ida_{name}', frame_rate=0, anchors=hoses([cr]))   # the hose's point (a pose prop's tether)
    POSES[name] = {'frame_width': PW, 'frame_height': PH}
# the hammer on the hull, side-on (round 9: the round 8 answer was the kneeling hammer pose mirrored, tapping away
# from the plates). ida_strike.png (prompts/ida_strike.txt, laid out by layout_guide.py strike) draws her standing
# side-on facing right: the hammer raised behind her helmet, half-way down, the blow straight out at chest height. It
# was drawn bigger than her sheet: read so its helmet is as wide as her side idle's. Each frame sits in one cell with
# her idle side frame's helmet column and feet, so a pose that starts from her standing frame never jumps.
ST_RGB, STP = figures('sprites/raw/ida_strike.png', 1200, row_height=None, pure=True, group=4)
assert len(STP) == 3, len(STP)
STP = sorted(STP, key=lambda p: p[0][1].start)
k_st = GRID * float(np.median([copper_w(read(ST_RGB, p, GRID)) for p in STP])) / copper_w(stand)
STRIKE = [S.crop_to_content(read(ST_RGB, p, k_st)) for p in STP]        # raised, half-way, the blow
HX_OFF = hose(stand)[0] - W / 2                 # her helmet's column off the cell's middle, side-on (the feet point)


def by_helmet(frames):
    """Frames in one even-width cell, feet on its bottom row, each helmet at HX_OFF from the middle column."""
    feet = [int(np.nonzero(f[..., 3].any(1))[0].max()) for f in frames]
    xs = [hose(f)[0] for f in frames]
    half = int(np.ceil(max(max(x - HX_OFF, f.shape[1] - (x - HX_OFF)) for f, x in zip(frames, xs)))) + 1
    hgt = max(feet) + 2
    out = []
    for f, x, fy in zip(frames, xs, feet):
        c = np.zeros((hgt, 2 * half, 4), np.uint8)
        S.paste(c, f, int(round(half + HX_OFF - x)), hgt - 1 - fy)
        out.append(c)
    return out


def tan_suit(frames, ref, belt=0.48):
    """Polish round 1 (the strike's sleeves and chest came out all teal against her tan idle): the teal cloth above
    the belt (green and blue both well over red) is matched by brightness rank to the cloth above her standing
    frame's belt, tan and its teal shadows both, so the lit folds come out tan and the shadowed ones keep the idle's
    teal, in her own palette. The legs already match and are left alone."""
    def cloth(a):
        r, g, b = (a[..., i].astype(int) for i in range(3))
        tealish = (g > r + 18) & (b > r + 14)
        tan = (r > g) & (g > b) & (r - b > 25) & (r - b < 75) & (r > 90) & (g * 100 > r * 82)   # not copper
        return (a[..., 3] > 0) & (r + g + b > 120), tealish, tan

    def upper(a):
        ys = np.nonzero((a[..., 3] > 0).any(1))[0]
        m = np.zeros(a.shape[:2], bool)
        m[:int(ys[0] + (ys[-1] - ys[0]) * belt)] = True
        return m
    lit, tealish, tan = cloth(ref)
    pool = ref[lit & (tealish | tan) & upper(ref)][:, :3]
    pool = pool[np.argsort(pool.astype(int).sum(1), kind='stable')]
    lum = lambda px: px[:, :3].astype(int).sum(1)
    masks = []
    for f in frames:
        lit, tealish, _ = cloth(f)
        masks.append(lit & tealish & upper(f))
    every = np.sort(np.concatenate([lum(f[m]) for f, m in zip(frames, masks)]))
    out = []
    for f, m in zip(frames, masks):
        f = f.copy()
        rank = np.searchsorted(every, lum(f[m])) / max(1, len(every) - 1)
        f[m, :3] = pool[np.clip((rank * (len(pool) - 1)).astype(int), 0, len(pool) - 1)]
        out.append(f)
    return out


STRIKE = tan_suit(STRIKE, idle_side)
STRIKE_C = by_helmet(STRIKE)
print(f'  ida_strike: read at {k_st:.2f}, {[h_.shape[0] for h_ in STRIKE]} tall (idle side {idle_side.shape[0]})')
for name, c in zip(('up', 'mid', 'hit'), STRIKE_C):
    save([[c]], f'ida_strike_{name}', frame_rate=0, directions=['right'], anchors=hoses([c]))


# polish round 4 (Sully at the stern: "I lift my glove" played her reach, both arms over the helmet, read as a
# surrender): one glove raised toward him, the half-way strike with its hammer taken out of her hand. Everything above
# the fist's top row, ahead of the helmet, is the hammer; the haft's stub left in the fist's top row is outlined.
def glove_up(cell):
    c = cell.copy()
    a = c[..., 3] > 0
    r, g, b = (c[..., i].astype(int) for i in range(3))
    skin = a & (r > 190) & (g > 130) & (b > 110) & (r - b > 40)
    cop = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(cop)
    helm = lab == 1 + int(np.argmax(ndimage.sum(cop, lab, range(1, n + 1))))     # the helmet: the biggest copper
    front = int(np.nonzero(helm.any(0))[0].max()) + 2          # ahead of the helmet's front
    ys, xs = np.nonzero(skin[:, front:])
    top = int(ys.min())
    fx0, fx1 = front + int(xs.min()), front + int(xs.max())
    c[:top, front:] = 0
    row = c[top, fx0 - 1:fx1 + 2]
    row[(row[..., 3] > 0) & ~skin[top, fx0 - 1:fx1 + 2]] = (*OUTLINE, 255)
    assert top > 8, top
    return c



# polish round 2 (the MARCHAND strikes swung side-on at the water in front of the hull: the floor stops a sponge bed
# short of her plating, so a side-on blow never meets iron): the same blow seen from behind, her face to the hull and
# the hammer up against the plating over her helmet. ida_strike_back.png (prompts/ida_strike_back.txt, no layout
# guide: her back idle and the side-on strike attached) draws the hammer cocked behind her helmet, swung forward and
# down onto the wall (tilted, its head ahead), and held out between blows; read so its helmet is as wide as her back
# idle's, each frame on her back idle's helmet column and feet.
SB_RGB, SBP = figures('sprites/raw/ida_strike_back.png', 1200, row_height=None, pure=True, group=4)
assert len(SBP) == 3, len(SBP)
SBP = sorted(SBP, key=lambda p: p[0][1].start)
k_sb = GRID * float(np.median([copper_w(read(SB_RGB, p, GRID)) for p in SBP])) / copper_w(idle_back)
STRIKE_B = tan_suit([S.crop_to_content(read(SB_RGB, p, k_sb)) for p in SBP], idle_back)
HXB_OFF = hose(all_cells[4])[0] - W / 2          # her helmet's column off the cell's middle, seen from behind
_hx = HX_OFF
HX_OFF = HXB_OFF
STRIKE_BC = by_helmet(STRIKE_B)
HX_OFF = _hx
print(f'  ida_strike_back: read at {k_sb:.2f}, {[h_.shape[0] for h_ in STRIKE_B]} tall (idle back {idle_back.shape[0]})')
# drawn: cocked, swung onto the plating, held out; played: up (cocked), hit (swung onto it), mid (held out)
for name, c in zip(('up', 'hit', 'mid'), STRIKE_BC):
    save([[c]], f'ida_strike_back_{name}', frame_rate=0, directions=['up'], anchors=hoses([c]))

# taking a thing in her hand (Dec 22 2026: a pickup is seen taken; her reach has both arms overhead and her kneel is
# too low for a bench or a hook): ida_grab.png (prompts/ida_grab.txt, laid out by layout_guide.py grab) draws her
# side-on facing right, the near arm forward to belt height (the launch's bench), straight out at shoulder height (a
# hook) and, afloat and prone, forward and up past her helmet (a high bunk). The two standing ones are read as tall as
# her side idle (its helmet came out big), in cells with her standing frame's helmet column and feet as the strike's; the prone one as the
# float's moments are (its helmet on the float's hose point, in a cell padded above for the raised hand).
GR_RGB, GRP = figures('sprites/raw/ida_grab.png', 1200, row_height=None, pure=True, group=4)
assert len(GRP) == 3, len(GRP)
GRP = sorted(GRP, key=lambda p: p[0][1].start)
k_gr = GRID * float(np.median([S.crop_to_content(read(GR_RGB, p, GRID)).shape[0] for p in GRP[:2]])) / idle_side.shape[0]
# polish round 4: read as tall as the side idle, the shoulder-height reach came out with its helmet a quarter wider than
# the idle's (the drawing's head is bigger for its body), so she swelled for the second her glove was out at the bow's
# basket; read with its helmet as wide as the idle's, she came out 12% shorter (her helmet dropped 11 game pixels as
# the glove went out). It is read at the step between the two that leaves helmet width and height least off the
# idle's (each a few pixels, neither a jump at a glance; the grid read quantizes, so the steps are tried in turn).
def _grab_fit(k):
    c = S.crop_to_content(read(GR_RGB, GRP[1], k))
    return max(abs(copper_w(c) / copper_w(idle_side) - 1), abs(c.shape[0] / idle_side.shape[0] - 1))


_k_helm = GRID * copper_w(read(GR_RGB, GRP[1], GRID)) / copper_w(idle_side)
k_gh = min(np.arange(k_gr, _k_helm + 0.001, 0.05), key=_grab_fit)
GRAB_LOW, GRAB_HIGH = by_helmet([S.crop_to_content(read(GR_RGB, p, k)) for p, k in zip(GRP[:2], (k_gr, k_gh))])
k_grf = GRID * copper_w(read(GR_RGB, GRP[2], GRID)) / copper_w(S1)
GRAB_F = read(GR_RGB, GRP[2], k_grf)
print(f'  ida_grab: read at {k_gr:.2f} standing ({k_gh:.2f} the shoulder reach, helmet {copper_w(GRAB_HIGH)} wide, idle {copper_w(idle_side)}), {k_grf:.2f} afloat; {GRAB_LOW.shape[0]}, {GRAB_HIGH.shape[0]} tall')
# the belt-height reach is not used yet (every standing pickup is at her shoulder): it stays on the sheet, unsaved


def side_reach(side, grab, rows=(31, 41), cut=47, join=None):
    """Polish round 5 (the panel: at the bow's basket she cut from her side-on idle to the drawing's three-quarter
    body with the arm out, and back): her own side idle, feet and helmet unmoved, with the drawing's outstretched arm
    laid on at the shoulder. The arm is the shoulder-height reach's pixels from column `cut` on, rows `rows` (on its
    saved cell); it goes on the idle as far below her helmet's top as it sits below the reach's (scaled by the two
    figures' heights), its cut two pixels inside her chest's front edge at row `join` of the arm (where it meets the
    chest; its first row by default); the frame is widened on both sides alike so her feet stay on its middle
    column."""
    on_s, on_g = np.nonzero(side[..., 3] > 40), np.nonzero(grab[..., 3] > 40)
    ts, tg = on_s[0].min(), on_g[0].min()
    k = (on_s[0].max() - ts) / (on_g[0].max() - tg)
    y = int(ts + round((rows[0] - tg) * k))
    yj = y + (join if join is not None else rows[0]) - rows[0]
    x = int(np.nonzero(side[yj + 2, :, 3] > 40)[0].max()) - 2
    arm = grab[rows[0]:rows[1], cut:]
    arm = arm[:, :int(np.nonzero(arm[..., 3].any(0))[0].max()) + 1]
    pad = max(0, x + arm.shape[1] - side.shape[1]) + 2
    out = np.zeros((side.shape[0], side.shape[1] + 2 * pad, 4), np.uint8)
    out[:, pad:pad + side.shape[1]] = side
    S.paste(out, arm, pad + x, y)
    return out


GRAB_SIDE = side_reach(by_helmet([idle_side])[0], GRAB_HIGH)
# polish round 5 (the raised glove stood on the strike's stride, legs wide apart, beside her side idle): the raised
# arm (glove_up above: the half-way strike, its hammer taken out) laid on her own side idle the same way, from the
# fist down to where it meets her chest
GLOVE_UP = side_reach(by_helmet([idle_side])[0], glove_up(STRIKE_C[1]), rows=(17, 35), cut=44, join=30)
save([[GLOVE_UP]], 'ida_glove_up', frame_rate=0, directions=['right'], anchors=hoses([GLOVE_UP]))
save([[GRAB_SIDE]], 'ida_grab_high', frame_rate=0, directions=['right'], loop=False, anchors=hoses([GRAB_SIDE]))
# afloat: from the glide she was in to the reach, once (2.5 fps: the hand is out 0.4 s in), held
GRF = [[on_hose(S1, PW_F, PH_F + 40), on_hose(GRAB_F, PW_F, PH_F + 40)]]
save(GRF, 'ida_grab_float', frame_rate=2.5, directions=['right'], loop=False, anchors=hoses_prone(GRF, drop=True))

# polish round 2 (the net cut: "an open palm beside the net, no knife, nothing sawn"): the reach frame with the
# knife in her glove, two strokes (the blade tipped up, then down) for a saw at 4 fps. The glove is the reach's
# farthest-forward pixel above the boots, as the game's grab_at measures it, so the blade runs on past it into the net.
def with_knife(cell, tip):
    pad = np.zeros((cell.shape[0], 10, 4), cell.dtype)      # both sides, so her feet keep the cell's middle
    c = np.concatenate([pad, cell, pad], axis=1)
    on = c[:int(c.shape[0] * 0.85), :, 3] > 40
    ys, xs = np.nonzero(on)
    hx = int(xs.max()); hy = int(np.median(ys[xs == hx]))
    OUT, HAFT, BLADE, EDGE = (22, 20, 24, 255), (92, 58, 34, 255), (176, 184, 190, 255), (228, 232, 236, 255)
    pts = [(hx - 1, hy), (hx, hy)]                          # the haft in her glove
    blade = [(hx + 1 + i, hy + round(tip * i / 6)) for i in range(7)]
    for x, y in pts + blade:                                 # outline first, one cell round every cell
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if 0 <= y + dy < c.shape[0] and c[y + dy, x + dx, 3] < 40:
                    c[y + dy, x + dx] = OUT
    for x, y in pts:
        c[y, x] = HAFT
    for i, (x, y) in enumerate(blade):
        c[y, x] = EDGE if i in (2, 3) else BLADE
    return c
_reach = GRF[0][1]
SAWF = [[with_knife(_reach, -3), with_knife(_reach, 2)]]
save(SAWF, 'ida_saw_float', frame_rate=4, directions=['right'], anchors=hoses_prone(SAWF, drop=True))

# ── her deaths (ida_deaths.png, Dec 19 2026): a one-off reaction before each death card, laid out by
# layout_guide.py's deaths_sheet. Drawn a little big (her front frame 114 cells): read so it stands as tall as her idle.
D_RGB, DP = figures('sprites/raw/ida_deaths.png', 1200, row_height=None, pure=True, group=4)
assert len(DP) == 12, len(DP)
DP = sorted(DP, key=lambda p: (p[0][0].stop > 500, p[0][1].start))   # two rows (frame 11 hangs high in row 2)
k_d = step_for([DP[9]], HERO_H)
dd = [read(D_RGB, p, k_d) for p in DP]
dd[10] = unpole(dd[10])                    # the stub of line Gemini drew above her fists, hauled up
D_NAMES = ['clutch', 'cork', 'net', 'net_sag', 'blast', 'recoil', 'shield', 'yank', 'doubled', 'gasp', 'hauled',
           'on_back']
# every death set in one cell (feet at the bottom centre, as the collapse's), each starting on the frame she was
# showing (her idle, row by row: right, down, up) so the pose never pops, and ending where it leaves her
dcells, DW, DH = S.cells([idle_side, idle_front, idle_back, pose['slump'], lying, *dd], anchor='feet', pad=1)
if DW % 2:
    dcells = [np.pad(c, ((0, 0), (0, 1), (0, 0))) for c in dcells]
    DW += 1
D_IDLE, D_KNEEL, D_LYING = dcells[0:3], dcells[3], dcells[4]
D = dict(zip(D_NAMES, dcells[5:]))
DEATH_SETS = {      # name: the frames after her idle one
    'cut': [D['clutch'], D['clutch'], D_KNEEL, D_LYING],         # the hose opened: hands to it, down
    'net': [D['net'], D['net'], D['net_sag']],                   # caught in the ghost net, and sagging in it
    'blast': [D['blast'], D['on_back']],                         # thrown back by the charge
    'recoil': [D['recoil'], D_KNEEL, D_LYING],                   # the moray's lunge
    'shield': [D['shield'], D['shield'], D['on_back']],          # the gilt rail coming down
    'yank': [D['yank'], D['yank']],                              # the grouper has her arm
    'sting': [D['doubled'], D['doubled'], D_KNEEL, D_LYING],     # the scorpionfish's spines
    'gasp': [D['gasp'], D['gasp'], D_KNEEL, D_LYING],            # out of air
}


def d_hose(c, last=None):
    """The hose point; where the net hides the helmet's copper, the point of the frame before (she sags in place)."""
    try:
        return hose(c)
    except ValueError:
        return last


for name, frames in DEATH_SETS.items():
    rows = [[D_IDLE[i]] + frames for i in range(3)]
    pts = []
    for r in rows:
        row = []
        for c in r:
            row.append(d_hose(c, row[-1] if row else None))
        pts.append(row)
    save(rows, f'ida_die_{name}', frame_rate=2, directions=['right', 'down', 'up'], loop=False, anchors={'hose': pts})
# polish round 2 (the charge's warning said Sully's knock spins her round, over her standing idle): knocked back off
# his arm (the recoil), then round once on the spot, her own idle rows in turn (her back, her left side mirrored, her
# front) and back to face him; not a death: one row, played once
# polish round 8 (the warning still read as a reach and a plain turn): the recoil alone is its own set, `knocked`,
# drawn as she is carried back a stride off his swat (a traverse), and the turn plays at 8 fps, round in 0.6 s
SPIN = [[D['recoil'], D_IDLE[2], np.ascontiguousarray(D_IDLE[0][:, ::-1]), D_IDLE[1], D_IDLE[0]]]
save(SPIN, 'ida_spin', frame_rate=8, directions=['right'], loop=False, anchors=hoses(SPIN))
KNOCKED = [[D['recoil']]]
save(KNOCKED, 'ida_knocked', frame_rate=1, directions=['right'], loop=False, anchors=hoses(KNOCKED))
# carried off: one frame each, for a traverse (up like a cork, boots off; hauled up the hose by Sully's line)
for name in ('cork', 'hauled'):
    (cr,), _, _ = S.cells([D[name]], anchor='feet', pad=1)
    save([cr], f'ida_{name}', frame_rate=0, anchors=hoses([cr]))

def chest_prone(cell):
    """The breastplate on a prone frame (round 7: the upright rule, the figure's middle column 36% down, put the worn
    lamp on her faceplate on every swim frame): she lies side-on with the helmet at the front, and the breastplate is
    the bottom of the helmet's copper, under the faceplate toward the ground."""
    big = helmet(cell)
    ys, xs = np.nonzero(big)
    low = ys >= ys.max() - 3
    return [int(round(xs[low].mean())), int(ys.max()) - 1]


def helmet_middle(cell):
    """The middle of the helmet (the box round its copper, one helmet tall from the top of her copper): the `head`
    point the wearable-anchor lint keeps the chest lamp clear of."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    ys, xs = np.nonzero(a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20))      # all her copper: the
    band = ys < ys.min() + HELMET_PX              # helmet is the highest (toward us, the breastplate is the bigger piece)
    return [int(round((xs[band].min() + xs[band].max()) / 2)), int(round((ys[band].min() + ys[band].max()) / 2))]


def chest_facing(cell, facing):
    """chest() for a row facing `facing`. Polish round 1 (the lamp sat on her back on every walk away, and side-on
    mid-torso on her shoulder blade): facing away there is no point (the engine draws no lamp on that row: it is on
    her front, out of sight), and side-on (drawn facing right, mirrored for left) the point is on the breastplate's
    front edge at that height, three pixels in so the lamp's six-pixel disc sits on it."""
    if facing == 'up':
        return None
    x, y = chest(cell)
    if facing == 'right':
        xs = np.nonzero(cell[y, :, 3] > 0)[0]
        x = int(xs[-1]) - 3
    return [x, y]


def chest_rows(rows, dirs):
    return [[] if d == 'up' else [chest_facing(c, d) for c in row] for row, d in zip(rows, dirs)]


anchors = {
    'idle': chest_rows(idle, ['down', 'right', 'up']),
    'walk': chest_rows(walk, ['right', 'down', 'up']),
    'float': [[chest_prone(c) for c in row] for row in FLOAT],
    'swim': [[chest_prone(c) for c in row] for row in SWIM],
}
heads = {k: [[helmet_middle(c) for c in row] for row in rows]
         for k, rows in (('idle', idle), ('walk', walk), ('float', FLOAT), ('swim', SWIM))}
# a worn lamp on the face is the mistake this guards: every chest point is measured again from the frames above, each
# time the sheets are drawn, and refused if it lands within 6 pixels of the helmet's middle
for k in anchors:
    for r, row in enumerate(anchors[k]):
        for c, (x, y) in enumerate(row):
            hx, hy = heads[k][r][c]
            assert abs(x - hx) > 6 or abs(y - hy) > 6, f'ida_{k} frame {r}:{c}: the chest point {x, y} is on the helmet'
json.dump({'stride_px': stride_px, 'frame_width': W, 'frame_height': H, 'float_size': [FW, FH], 'poses': POSES,
           'chest': anchors, 'head': heads}, open('sprites/ida.json', 'w'), indent=1)

# ── the people on the launch, and Sully (poses_people3.png, the same simple, bold drawing as Ida) ─────────────
TEO_H, ODILE_H = 80, 60                       # Teo standing; Odile sitting, hat to heel


def uncrank(cell):
    """Take out the pump's crank Gemini drew in Teo's fists although the prompt said not to: everything right of his
    fists in the rows of his hands (his feet, below, stay)."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    skin = (c[..., 3] > 0) & (rgb[..., 0] > rgb[..., 1] + 25) & (rgb[..., 1] > rgb[..., 2] + 8) & (rgb[..., 0] > 150)
    rows = np.nonzero(skin[int(c.shape[0] * 0.4):int(c.shape[0] * 0.75)].any(1))[0] + int(c.shape[0] * 0.4)
    band = slice(rows.min() - 2, rows.max() + 14)
    x0 = int(np.nonzero(skin[band].any(0))[0].max()) + 2
    c[band, x0:] = 0
    return S.crop_to_content(c)


def lean_in(cell, drop=2, at=0.56):
    """The pump stroke's other half: everything above his belt (head, arms and fists) down `drop` pixels onto the
    handle, his legs where they were. The sheet's second Teo threw both arms over his head instead of pumping."""
    c = cell.copy()
    wy = int(c.shape[0] * at)
    upper = cell[:wy].copy()
    c[:drop] = 0
    m = upper[..., 3] > 0
    c[drop:wy + drop][m] = upper[m]
    return c


teo0 = S.mirror(uncrank(read(P_RGB, PS[13], step_for([PS[13], PS[15]], TEO_H))))   # he faces LEFT, to the pump
teo = [teo0, lean_in(teo0)]
tc, _, _ = S.cells(teo, anchor='feet', pad=1)
save([tc[0], tc[1]], 'teo', frame_rate=1.4)
k_od = step_for([PS[16], PS[17]], ODILE_H)
oc, _, _ = S.cells([read(P_RGB, PS[i], k_od) for i in (16, 17)], anchor='feet', pad=1)
save([oc[0]], 'odile', frame_rate=0)
save([oc[1]], 'odile_doll', frame_rate=0)
os.makedirs('portraits', exist_ok=True)
for i, who in ((18, 'teo'), (19, 'odile')):
    pc = read(P_RGB, PS[i], GRID)
    Image.fromarray(np.repeat(np.repeat(pc, 3, 0), 3, 1), 'RGBA').save(f'portraits/{who}.png')

def uncoil(cell):
    """Sully's first walking frame carries a coil of rope over his coat that the second hasn't (it would blink on and
    off as he walks): below his hand, the coat's near side is filled with the coat's own brown up to its outline,
    and the strands hanging past its edge go."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    skin = al & (rgb[..., 0] > 150) & (rgb[..., 0] - rgb[..., 2] > 50)
    H_, W_ = al.shape
    hand = np.nonzero(skin[:int(H_ * 0.7), :W_ // 2])
    y0, y1 = int(hand[0].max()) + 1, int(H_ * 0.78)
    edge = int(np.nonzero(al[int(hand[0].min()) - 2])[0].min())   # the coat's near edge just above the hand
    x2 = int(hand[1].max()) + 3
    patch = rgb[y0:y1, x2:x2 + 6].reshape(-1, 3)[al[y0:y1, x2:x2 + 6].reshape(-1)]
    fill = np.median(patch, axis=0).astype(np.uint8)    # the coat's own brown beside the coil
    for y in range(y0, y1):
        for x in range(0, x2):
            if x < edge:
                c[y, x] = 0
            elif x == edge:
                c[y, x] = (24, 16, 12, 255)              # the coat's outline
            else:
                c[y, x, :3], c[y, x, 3] = fill, 255
    return S.crop_to_content(c)


k_sully = step_for([PS[9], PS[10], PS[12]], HERO_H)
sully = [read(P_RGB, PS[i], k_sully) for i in (9, 10, 11, 12)]
sully[0] = uncoil(sully[0])


def unnavy(cell):
    """Round 20 (the polish lead: a navy strip at his right hip on every sheet read as a key fringe): the key's blue
    left on the coat's edge, a cell far bluer than it is red or green and dark, turned to the coat's own dark brown at
    its own brightness. The faceplate's glass (blue-grey, lighter) is never that saturated, so it stays."""
    c = cell.copy()
    r, g, b = (c[..., i].astype(int) for i in range(3))
    navy = (c[..., 3] > 0) & (r < 45) & (g < 45) & (b > 40) & (b > 2 * np.maximum(r, g) + 10)
    c[navy, 0] = (b[navy] * 0.42).astype(np.uint8)
    c[navy, 1] = (b[navy] * 0.36).astype(np.uint8)
    c[navy, 2] = (b[navy] * 0.40).astype(np.uint8)
    return c


sully = [unnavy(f) for f in sully]
sc, _, _ = S.cells(sully, anchor='feet', pad=1)
save([sc[0], sc[1]], 'sully', frame_rate=2)
save([sc[2]], 'sully_charge', frame_rate=0)
save([sc[3]], 'sully_point', frame_rate=0)


def turn_helmet(cell, shift=6, lift=1):
    """Sully kneeling at the charge with his helmet turned toward the sound of her hammer (Ida is on his left). The
    helmet's band (its green copper, one helmet tall from its top, a pixel round it) is mirrored where it sits, so the
    hose swings behind; then the faceplate (round 9: mirroring alone moved almost nothing, the helmet is nearly
    symmetric) is lifted off, the hole filled with the helmet's own lit green, and set back `shift` pixels toward her
    and `lift` up: his window looks left and a little up from the crate. The body, hands and crate stay as drawn."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    green = a & (g > r + 15) & (g > b - 10)
    ys, _ = np.nonzero(green)
    y0 = int(ys.min()) - 1
    y1 = y0 + 22
    band = green[y0:y1]
    xs = np.nonzero(band.any(axis=0))[0]
    x0, x1 = int(xs.min()) - 1, int(xs.max()) + 2
    out = cell.copy()
    out[y0:y1, x0:x1] = cell[y0:y1, x0:x1][:, ::-1]
    # the faceplate: the round window in the middle of the helmet's front (the band's middle column, a little below
    # its middle row; measured by eye on the charge frame: 5.6 pixels round in a 34-pixel helmet)
    cx, cy = (x0 + x1) / 2, y0 + 0.52 * (y1 - y0)
    rad = 0.17 * (x1 - x0)
    print(f"  sully_turn: faceplate at {cx:.1f},{cy:.1f} r {rad:.1f}, helmet x {x0}..{x1} y {y0}..{y1}")
    H_, W_ = a.shape
    yy, xx = np.mgrid[0:H_, 0:W_]
    disc = ((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2) <= rad * rad
    hel = green.copy()
    hel[:y0] = hel[y1:] = False
    tones = out[hel & ~disc][..., :3]
    tones = tones[tones[:, 1].astype(int) > tones[:, 2].astype(int) + 8]     # the copper's greens (no port glass)
    tones = tones[np.argsort(tones.astype(int).sum(1))]
    res = out.copy()
    on = disc & (out[..., 3] > 0)
    oy = np.nonzero(on)[0]
    for y, x in zip(*np.nonzero(on)):      # the dome lit from above: a lighter green at the top, darker below
        k = (y - oy.min()) / max(1, oy.max() - oy.min())
        res[y, x, :3] = tones[int(len(tones) * (0.85 - 0.4 * k))]
    for y, x in zip(*np.nonzero(on)):
        if 0 <= y - lift < H_ and 0 <= x - shift < W_:
            res[y - lift, x - shift] = out[y, x]
    return res


SULLY_TURN = turn_helmet(sc[2])
save([SULLY_TURN], 'sully_turn', frame_rate=0)

# His answer on the plates (round 9: it was only a sound): two frames, the hammer lifted in his free hand and the hammer
# down on the plate beside the crate, from the turned frame (he taps looking at her). The cell grows the same on both
# sides and at the top, so his feet point stays put. The climax plays it as a `sprite.sequence` timed from the Morse
# for W-H-O (scripts/morse.py), frame 1 a dot's tap and frame 2 (the same picture) a dash's, each with its sound.
OUTL, WOOD, WOOD_D = (20, 22, 34), (114, 80, 81), (74, 48, 46)
STEEL, STEEL_L = (110, 120, 119), (144, 148, 149)


def sully_tap(cell, pad=8):
    """[lifted, down, down] from the turned frame. His free hand (the right one, over the crate's far corner, at
    HAND in the charge frame) rises four pixels with the hammer's handle standing up out of the fist and its head
    across the top; then the fist is back where it was drawn and the hammer points down past the crate's corner
    onto the plate."""
    c = np.pad(cell, ((pad, 0), (pad, pad), (0, 0)))
    x0, x1, y0, y1 = (v + pad for v in HAND)

    def put(img, pts, x, y):
        for dx, dy, col in pts:
            if 0 <= y + dy < img.shape[0] and 0 <= x + dx < img.shape[1]:
                img[y + dy, x + dx] = (*col, 255)

    up = c.copy()
    hand = c[y0:y1, x0:x1].copy()
    m = hand[..., 3] > 0
    up[y0:y1, x0:x1][m] = 0
    up[y0 - 4:y1 - 4, x0:x1][m] = hand[m]
    fx, fy = x0 + 5, y0 - 4                          # the top of the lifted fist: the handle stands up out of it
    lifted = [(dx, -dy, WOOD if dx == 0 else WOOD_D) for dy in range(1, 6) for dx in (0, 1)]
    lifted += [(dx, dy, OUTL) for dx in range(-3, 6) for dy in (-9, -6)] + [(dx, dy, OUTL) for dx in (-3, 5) for dy in (-8, -7)]
    lifted += [(dx, -8, STEEL_L) for dx in range(-2, 5)] + [(dx, -7, STEEL) for dx in range(-2, 5)]
    put(up, lifted, fx, fy)
    hit = c.copy()
    fx, fy = x1 - 1, y1 - 3                          # the fist's lower front: the handle runs down and out from it
    down = [(1, 1, WOOD), (2, 2, WOOD), (3, 3, WOOD), (2, 1, WOOD_D), (3, 2, WOOD_D), (4, 3, WOOD_D)]
    head = [(x, y) for x in range(3, 8) for y in range(4, 7)]
    down += [(x, y, OUTL) for x in range(2, 9) for y in range(3, 8) if (x, y) not in head and (x, y) not in
             ((2, 3), (3, 3), (4, 3), (8, 3), (2, 7), (8, 7))]
    down += [(x, 4, STEEL_L) for x in range(5, 8)] + [(x, y, STEEL) for x in range(3, 8) for y in (5, 6)] + [(3, 4, STEEL), (4, 4, STEEL)]
    put(hit, down, fx, fy)
    return [up, hit, hit]


HAND = (40, 49, 66, 73)       # his free hand's box in the charge frame (x0, x1, y0, y1), measured on the sheet
save(sully_tap(SULLY_TURN), 'sully_tap', frame_rate=0)

# ── the sea's creatures ─────────────────────────────────────────────────────────────────────────────────────────
sl_rgb, sl = figures('sprites/raw/sea_life.png', 1500, row_height=260, group=3)
assert len(sl) == 12, len(sl)
GROUPER_W = 104
gr = [read(sl_rgb, sl[i], w(sl[i]) / GROUPER_W) for i in (4, 5, 6)]
gc, _, _ = S.cells(gr, anchor='feet', pad=1)
save([gc[0], gc[1]], 'grouper', frame_rate=1.2)
save([gc[2]], 'grouper_gape', frame_rate=0)
# round 13 (the director): the lamp read off the sea-life sheet at 6x10 came out a muddy checker of brass and shadow
# on her chest. Drawn here instead, pixel by pixel: a brass bull's-eye lamp, its lens lit, a dark rim round it
LAMP_ROWS = [".OOOO.", ".O..O.", "OBBBBO", "OlLLlO", "OLHLLO", "OLLLlO", "OlLLlO", "OBbbBO", ".ObbO.", "..OO.."]
LAMP_PAL = {'O': (40, 26, 14), 'B': (196, 150, 64), 'b': (132, 92, 38), 'L': (255, 236, 160), 'l': (240, 196, 96),
            'H': (255, 252, 230)}
lamp = np.zeros((len(LAMP_ROWS), len(LAMP_ROWS[0]), 4), np.uint8)
for y, row in enumerate(LAMP_ROWS):
    for x, ch in enumerate(row):
        if ch != '.':
            lamp[y, x] = (*LAMP_PAL[ch], 255)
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

# ── the finale on the launch (finale_people.png, Dec 20 2026, one Gemini call: prompts/finale_people.txt, refs the
# launch painting and poses_people3.png): Ida with her helmet off (standing, and her hand on her breastplate), Odile
# with her hands to her mouth, and Sully bareheaded in his boat (cap on, cap in hand). Gemini drew them twice the
# game's size on a coarser grid, so each is read at the step that makes it its height here (step_for()).
F_RGB, FS = figures('sprites/raw/finale_people.png', 1200, row_height=300, pure=True, group=4)
assert len(FS) == 5, len(FS)
BARE_H = HERO_H - 9                               # her bare head stands lower than the helmet's dome
k_bare = step_for(FS[0:2], BARE_H)
bare = [read(F_RGB, FS[i], k_bare) for i in (0, 1)]


def auburn(cell):
    """Polish round 4 (her bare hair read black on the win card, auburn through the faceplate): the hair's near-black
    fill and its dim purple lights, in the head's rows only (the outline kept), turned the faceplate face's auburn."""
    head = cell[:BARE_H // 3]
    rgb = head[..., :3].astype(int)
    on = head[..., 3] > 0
    fill = on & (np.abs(rgb - (28, 27, 28)).sum(-1) <= 6)
    light = on & (rgb.max(-1) < 80) & (rgb.max(-1) >= 44) & (rgb[..., 0] >= rgb[..., 1]) & (rgb[..., 2] >= rgb[..., 1])
    head[fill, :3] = (92, 46, 32)
    head[light, :3] = (138, 72, 44)
    return cell


bare = [auburn(c) for c in bare]
bc, _, _ = S.cells(bare, anchor='feet', pad=1)
save([bc[0]], 'ida_bare', frame_rate=0)
save([bc[1]], 'ida_bare_hand', frame_rate=0)
# Odile's hands to her mouth: read at the sitting Odile's height (both sheets cut her skirt at their bottom edge,
# which rests flat on the deck), so the swap keeps her size
k_ol = step_for([FS[2]], ODILE_H)
save([S.crop_to_content(read(F_RGB, FS[2], k_ol))], 'odile_listen', frame_rate=0)
SULLY_BOAT_H = 34                                 # Sully standing in his launch, cap to soles, a boat's length off
k_sb = step_for(FS[3:5], SULLY_BOAT_H)
sb = [read(F_RGB, FS[i], k_sb) for i in (3, 4)]
# The Corbetts' launch (boats.png, the black one), turned to face left (it comes in from the right, to her), its smoke
# gone (the engine is off: it drifts in), cut at its waterline like the liner so it sits IN the sea, and Sully standing
# at its stern, his legs below the gunwale hidden by the hull.
BOAT_W = 120
boat = S.mirror(read(bt_rgb, bt[3], w(bt[3]) / BOAT_W))
al = boat[..., 3] > 0
al &= ~(boat[..., :3].astype(int).min(2) > 150)   # the white puffs over the funnel, then every speck off the boat
boat[~al] = 0
lab_b, n_b = ndimage.label(al)
boat[lab_b != 1 + int(np.argmax(ndimage.sum(al, lab_b, range(1, n_b + 1))))] = 0
boat = S.crop_to_content(boat)
bys = np.nonzero((boat[..., 3] > 0).any(1))[0]
hull_top = int(np.nonzero((boat[..., 3] > 0).sum(1) > boat.shape[1] * 0.8)[0][0])    # the gunwale: the first full row
BOAT_WL = bys[-1] - max(2, (bys[-1] - hull_top) // 3)


def in_boat(fig):
    """The boat with Sully standing aft (on its right, the stern), his feet a few rows under the gunwale."""
    sink = 9                                      # rows of him hidden behind the hull
    fh, fw = fig.shape[:2]
    pad = max(0, fh - (hull_top + sink))
    out = np.zeros((boat.shape[0] + pad, boat.shape[1], 4), np.uint8)
    x = boat.shape[1] - fw - 6
    feet = pad + hull_top + sink                  # his soles' row, under the gunwale
    out[feet - fh:feet, x:x + fw][fig[..., 3] > 0] = fig[fig[..., 3] > 0]
    hull = boat.copy()
    hull[:hull_top] = 0                           # the hull (gunwale and below) in front of his legs
    cabin = boat.copy()
    cabin[hull_top:] = 0                          # the funnel and cabin behind him
    under = out[pad:pad + boat.shape[0]]
    m = (cabin[..., 3] > 0) & (under[..., 3] == 0)
    under[m] = cabin[m]
    m = hull[..., 3] > 0
    under[m] = hull[m]
    cell = out[:pad + BOAT_WL + 1].copy()
    sunset_lit(cell)
    bow_warmth(cell, pad + hull_top)
    hull_planks(cell, pad + hull_top)
    waterline(cell)
    return cell


def hull_planks(cell, hull_row):
    """Round 18 (the panel: the hull was still one flat grey): a shade band under the gunwale's lip, where its
    overhang keeps the light off, two rows down, and one lit plank seam lower on the hull catching the low sun, warm
    toward the bow and fading aft. Whole pixels, only on the hull's own cells, never its sun-lit rim."""
    a = cell[..., 3] > 0
    h, w = a.shape
    rgb = cell[..., :3].astype(float)
    cols = np.nonzero(a[hull_row:].any(0))[0]
    if not len(cols):
        return
    x0, x1 = cols.min(), cols.max()
    for r in (hull_row + 1, hull_row + 2):            # the shade under the lip
        if r < h:
            k = 0.62 if r == hull_row + 1 else 0.78
            rgb[r, a[r]] *= k
    seam = hull_row + 5                               # the lit plank seam
    if seam < h - 2:
        for x in range(w):
            if not a[seam, x] or not a[seam - 1, x]:
                continue
            sun = 1 - (x - x0) / max(1, x1 - x0)      # 1 at the bow, toward the sun
            k = 0.38 + 0.34 * sun
            rgb[seam, x] = rgb[seam, x] * (1 - k) + np.array([232.0, 150.0, 108.0]) * k
            rgb[seam + 1, x] *= 0.86                  # the seam's shadow under it
    cell[..., :3] = np.where(a[..., None], np.clip(rgb, 0, 255), cell[..., :3]).astype(np.uint8)


def waterline(cell):
    """The sea lapping along the hull's last two rows. Round 17 (the panel: a gold dot every six pixels read as a
    dotted stitch): broken runs of sea colour of uneven length along the bottom row, a few climbing a row onto the hull
    where the swell slaps it, and only now and then a short gold glint, more of them toward the sun (the left)."""
    rng = np.random.default_rng(1922)
    h, w = cell.shape[:2]
    xs = np.nonzero(cell[-1, :, 3] > 0)[0]
    x, n = int(xs.min()), int(xs.max()) + 1
    while x < n:
        run = int(rng.integers(2, 7))
        kind = rng.random()
        sun = 1 - (x - xs.min()) / max(1, n - xs.min())          # 1 at the bow (toward the sun), 0 at the stern
        for xx in range(x, min(n, x + run)):
            if not cell[-1, xx, 3]:
                continue
            if kind < 0.12 + 0.18 * sun and run <= 3:
                cell[-1, xx, :3] = (250, 178, 112)              # a short glint
            elif kind < 0.62:
                cell[-1, xx, :3] = (150, 96, 128)               # the sea's plum
            else:
                cell[-1, xx, :3] = (196, 118, 118)              # its lit rose
            if kind > 0.86 and h > 1 and cell[-2, xx, 3]:      # a slap up onto the hull's foot
                cell[-2, xx, :3] = (150, 96, 128)
        x += run + int(rng.integers(0, 3))


def bow_warmth(cell, hull_row):
    """Round 17 (the panel: the hull at sunset read as a flat cut-out): the low sun is up and to the left, on her bow,
    so the hull warms toward it: a glow on its left third that fades out toward the stern, strongest just under the
    gunwale, never past the hull's own shading."""
    a = cell[..., 3] > 0
    h, w = a.shape
    cols = np.nonzero(a[hull_row:].any(0))[0]
    if not len(cols):
        return
    x0, x1 = cols.min(), cols.max()
    xs = np.arange(w)
    fx = np.clip(1 - (xs - x0) / max(1, (x1 - x0) * 0.4), 0, 1)[None, :]
    ys = np.arange(h)
    fy = np.clip(1 - (ys - hull_row) / max(1, (h - hull_row) * 1.2), 0, 1)[:, None] * (ys >= hull_row)[:, None]
    k = (0.34 * fx * fy)[..., None]
    rgb = cell[..., :3].astype(float)
    rgb = rgb * (1 - k) + np.array([226.0, 132.0, 88.0]) * k
    cell[..., :3] = np.where(a[..., None], np.clip(rgb, 0, 255), cell[..., :3]).astype(np.uint8)


def sunset_lit(cell):
    """Round 16 (the panel: the launch and Sully read flat black against the gold sky): the low sun is behind them,
    up and to the left (the painting's sun), so every edge facing it gets a one-pixel warm rim, the cells just inside
    it a warmer shade, and the near-black hull and coat lifted a little toward the sky's plum, never to a new hue."""
    a = cell[..., 3] > 0
    rgb = cell[..., :3].astype(float)
    lum = rgb.mean(2, keepdims=True) / 255.0
    rgb = rgb + (1 - lum) ** 2 * np.array([46.0, 22.0, 30.0])           # lift the blacks toward plum
    left = np.zeros_like(a); left[:, 1:] = a[:, 1:] & ~a[:, :-1]; left[:, 0] = a[:, 0]
    up = np.zeros_like(a); up[1:] = a[1:] & ~a[:-1]; up[0] = a[0]
    rim = left | up
    inner = np.zeros_like(a); inner[:, 1:] = rim[:, :-1] & a[:, 1:] & ~rim[:, 1:]
    rgb[rim] = rgb[rim] * 0.35 + np.array([255.0, 168.0, 96.0]) * 0.65
    rgb[inner] = rgb[inner] * 0.75 + np.array([214.0, 110.0, 70.0]) * 0.25
    cell[..., :3] = np.where(a[..., None], np.clip(rgb, 0, 255), cell[..., :3]).astype(np.uint8)


boats_s = [in_boat(f) for f in sb]
bh = max(c.shape[0] for c in boats_s)
boats_s = [np.concatenate([np.zeros((bh - c.shape[0],) + c.shape[1:], np.uint8), c]) for c in boats_s]
# Round 19 (the director: a faint pale glyph, like a power sign, on the moored launch's hull under the Edison's horn):
# the picture's stray mark, cells 8-15 across and 36-44 down on both sheets, painted out with the plain hull a few
# cells aft on the same rows (the plank bands and the waterline run straight along, so each row keeps its own shade)
for c in boats_s:
    c[36:45, 8:16] = c[36:45, 18:26]
save([boats_s[0]], 'sully_boat', frame_rate=0)
save([boats_s[1]], 'sully_boat_cap', frame_rate=0)
# ── talking mouths for the people who speak on screen (the owner, Dec 20 2026): drawn by code on each sheet's own
# grid from one mouth point per column (the row under the moustache or the lip line, measured at 8-24x), no new
# pictures. Teo's second column bobs down 2 px; odile_doll is odile one pixel left; Sully's face is about 5 px.
S.drawn_mouth_overlay('sprites/teo.png', 40, 77, 2, [(11, 20), (11, 22)], width=3, shapes=3, out='sprites/teo_mouth.png')
S.drawn_mouth_overlay('sprites/odile.png', 34, 59, 1, [(15, 18)], width=3, shapes=3, out='sprites/odile_mouth.png')
S.drawn_mouth_overlay('sprites/source/odile_doll.png', 34, 59, 1, [(14, 18)], width=3, shapes=3,
                      out='sprites/odile_doll_mouth.png')
S.drawn_mouth_overlay('sprites/odile_listen.png', 30, 59, 1, [(14, 18)], width=3, shapes=3,
                      out='sprites/odile_listen_mouth.png')
S.drawn_mouth_overlay('sprites/sully_boat_cap.png', 113, 51, 1, [(103, 23)], width=2, shapes=2,
                      out='sprites/sully_boat_cap_mouth.png')
S.drawn_mouth_overlay('sprites/sully_boat.png', 113, 51, 1, [(103, 22)], width=2, shapes=2,
                      out='sprites/sully_boat_mouth.png')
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
PROPS = {'basket': 14, 'pomme': 10, 'tin': 10, 'tin_open': 12, 'pocket_watch': 6}
for name, cw in PROPS.items():
    save([small(name, cw)], f'prop_{name}', frame_rate=0)

# her boots standing empty where she unclipped them (polish round 2: she floated up and her boots were nowhere; read
# small from the icon they were mush): her own front idle frame's boots, the bottom 12 rows (the leather band down),
# each shaft's cut top closed with a dark row so it reads as an opening
_feet = all_cells[0][-12:].copy()
_feet = S.crop_to_content(_feet)
_top = _feet[0, :, 3] > 0
_feet[0, _top] = (24, 26, 34, 255)
_cols = np.nonzero(_feet[..., 3].any(0))[0]
_gap = [c for c in range(_cols.min(), _cols.max()) if not _feet[:, c, 3].any()]
if _gap:                                   # set down side by side, two columns apart, not in her stance
    _l, _r = _feet[:, :_gap[0]], _feet[:, _gap[-1] + 1:]
    _feet = np.concatenate([_l, np.zeros((_feet.shape[0], 2, 4), _feet.dtype), _r], axis=1)
save([_feet], 'prop_boots', frame_rate=0)



# ── small life drawn here pixel by pixel ────────────────────────────────────────────────────────────────────────
def pix(rows, pal):
    a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                a[y, x] = (*pal[ch], 255)
    return a


# the Corbetts' charge, drawn in code (polish round 2: read small from its icon, the crate came out an orange-speckled
# blob with two dark "eyes" that players took for a creature): the crate of gelignite the Look names, a small open box
# of pale boards with five sticks standing in it (red-brown, paper-capped), a rope lashing round it, and the firing
# wire leaving the cap on the middle stick and climbing out of the top of the sprite toward the Corbetts' line
CH_PAL = {'o': (34, 20, 16), 'r': (150, 50, 38), 'R': (196, 84, 60), 'p': (220, 196, 146), 'w': (14, 14, 18),
          'W': (74, 76, 84), 'b': (200, 166, 72), 'k': (170, 126, 74), 'K': (128, 90, 52), 'L': (206, 164, 104),
          'n': (96, 78, 56)}
CHARGE = pix([
    '..............w',
    '..............W',
    '.............w.',
    '.............w.',
    '.............W.',
    '............w..',
    '............w..',
    '............W..',
    '...........w...',
    '..........w....',
    '.........w.....',
    '.oppoppobboppo.',
    '.oRRoRRoRRoRRo.',
    '.orroRrorroRro.',
    'ooooooooooooooo',
    'oLLLLLLLLLLLLLo',
    'okkkkkkkkkkkkko',
    'onnnnnnnnnnnnno',
    'okkkkkkkkkkkkko',
    'oKKKKKKKKKKKKKo',
    'oLLLLLLLLLLLLLo',
    'okkkkkkkkkkkkko',
    'oKKKKKKKKKKKKKo',
    '.ooooooooooooo.',
], CH_PAL)
save([CHARGE], 'prop_charge', frame_rate=0)


FISH_PAL = {'y': (250, 214, 64), 'o': (236, 140, 40), 'k': (30, 30, 46), 'w': (255, 250, 220)}
FISH = [['..yy...', '.yyyyk.', 'oyywyyy', '.yyyyk.', '..yy...'],
        ['.yy....', 'oyyyyk.', '.yywyyy', 'oyyyyk.', '.yy....']]
save([pix(f, FISH_PAL) for f in FISH], 'fish', frame_rate=4)

# Anton's cylinder turning on the Edison in the finale (round 7): a brown wax cylinder on the machine's mandrel, its
# highlight shifting one way and back as it turns and the reproducer's needle glinting, laid over the painting's
# phonograph (low pixels 305-316, rows 124-129; `finale_spots.CYLINDER`). Shown from "This is Anton Marchand" to the
# end of his last words (`cylinder_playing`).
CYL_PAL = {'k': (44, 26, 22), 'b': (112, 64, 38), 't': (150, 92, 52), 'h': (236, 180, 112), 'g': (255, 236, 176)}
CYL = [['.........g..', 'kkkkkkkkkkkk', 'kttthtttttkk', 'kbbbhhbbbbbk', 'kbbbbhbbbbbk', 'kkkkkkkkkkkk'],
       ['............', 'kkkkkkkkkkkk', 'ktttttttthtk', 'kbbbbbbbhhbk', 'kbbbbbbbbhbk', 'kkkkkkkkkkkk']]
save([pix(f, CYL_PAL) for f in CYL], 'edison_cylinder', frame_rate=3)
print(f'sprites: Ida {W}x{H} (stride {stride_px}), float {FW}x{FH}, poses {POSES}')
