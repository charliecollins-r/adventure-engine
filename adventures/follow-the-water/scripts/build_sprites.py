#!/usr/bin/env python3
"""Follow the Water: every sprite and icon, from Gemini's raw sheets to the game's 480x270 pixel grid.

Each raw sheet is keyed, cut into figures (connected pieces) and READ on a grid whose step makes the figure the size it
is in the game, one value per cell at the cell's centre (advkit.pixgrid; never averaged, never resampled), so one
sprite pixel is one room pixel at `scale: 2.0`.

The sheets were drawn finer than the game reads them (Nell is 125-170 drawn blocks tall; the game reads 87), so when
the game moved from 320x180 to 480x270 (Dec 16 2026) the same sheets were read again at the finer step: no new
pictures.

    sprites/raw/nell_model.png       front, side and back, standing (scripts/prompts/nell_model.txt): the idle frames
                                     and the identity reference for every other sheet of her
    sprites/raw/nell_side_walk.png   near-leg stride, pass, the same stride, pass (prompts/nell_side_walk.txt; refs
                                     nell_model.png and ref_pose_guide.png, which scripts/pose_guide.py draws; Gemini
                                     drew the far arm forward on both strides). Frames 3 and 4 become the far-leg
                                     frames here (walk_legs: swap_legs with the hip split from the front, swap_arms,
                                     far_pass; the cycle is the Marguerite's, see "the cycle" below)
    sprites/raw/nell_front_back.png  four toward us (standing, right foot, left foot, right foot), three away (standing,
                                     left foot, standing) (prompts/nell_front_back.txt)
    sprites/raw/nell_poses.png       kneel-reach, machete up, machete down, reach high, rope grip, mirror aimed,
                                     drinking, sitting, torch held (prompts/nell_poses.txt)
    sprites/raw/tito.png             Don Tito sitting (still, still, talking, pointing) + his portrait (prompts/tito.txt)
    sprites/raw/capuchin.png         the capuchin: with the mirror, begging twice, eating, sitting twice
    sprites/raw/launch.png           the launch: under way, the boatman looking, waving (prompts/launch.txt)
    sprites/raw/plane.png            the Cub in flight, propeller blurred and stopped (prompts/plane.txt): the intro
    items/raw/items.png              twelve objects in three rows of four (prompts/items.txt)
    sprites/raw/nell_collapse.png    a faint in four: swaying, on her knees, toppling, lying (prompts/nell_collapse.txt;
                                     refs nell_model.png and nell_poses.png)
    sprites/raw/nell_sick.png        sickening: hand to mouth, clutching her throat, doubled over, on her knees, curled
                                     (prompts/nell_sick.txt): the poison and raw-water deaths
    sprites/raw/nell_slip.png        boots going out from under her, falling back, tumbling upside down
                                     (prompts/nell_slip.txt): the falls lip, the gully slide and the ruin stair
    sprites/raw/nell_flounder.png    floundering waist-deep, arms up (prompts/nell_flounder.txt): sunk in code into the
                                     river and the mud
    sprites/raw/nell_inbetween.png   her side stand, a half crouch, an arm half raised (prompts/nell_inbetween.txt):
                                     the in-betweens into and out of the kneel and the reach
    sprites/raw/snake_strike.png     the barba amarilla coiled, striking, drawing back, rearing, sliding off
                                     (prompts/snake_strike.txt)
    sprites/raw/vulture.png          a black vulture gliding and perching (prompts/vulture.txt): the second dry-out

The sheets from gemini-2.5-flash-image came back on a steel-blue gradient instead of #0000FF: they are keyed by
their distance from the background as it is near each pixel (a coarse median of the sheet), `key_gradient`.

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which build_adventure.py reads):
    sprites/nell_idle.png   2 columns (still, a breath) x 3 rows (down, right, up)
    sprites/nell_walk.png   4 columns (stride, pass, stride, pass) x 3 rows (right, down, up): steps on 0 and 2
    sprites/nell_talk.png   3 mouths (closed, half, open) on the front idle frame, drawn on the grid
    sprites/nell_<pose>_r.png (+ _l for the chops)   one-frame poses (play_pose)
    sprites/nell_crouch_r.png, nell_reach_half_r.png   the in-betweens: a half crouch and an arm half up, played
                               before and after every kneel and reach (sprites/raw/nell_inbetween.png)
    sprites/nell_shadow.png   her shadow, a soft oval for the intro's last scene
    sprites/nell_<death>.png   one set per death, each played where she stands before its card (play_pose sprite_set
                               steps, loop false): poisoned, sicken, slip, tumbling, slide, landed, swept, mired,
                               bitten (the snake drawn in the frames), dead_air (the flame shrinks to a bead), dry_out
                               (a vulture glides in and perches)
    sprites/nell_sit.png, nell_getup.png  sitting by the wreck, then getting up (the poses sheet's sit + the faint's first
                                two frames backwards; hero sprite sets for the opening)
    sprites/nell_collapse.png   the faint, four frames facing right (a hero sprite set: play_pose `sprite_set` where
                                she stands)
    sprites/fire.png        a small camp fire, six frames, drawn here one cell per game pixel; fire_big.png the signal fire
    sprites/morpho.png, sulphur.png, frog.png   butterflies resting on flowers and a blinking tree frog, drawn here
    sprites/bird.png                           an egret's two flap frames, flushed out of the trees in the opening's crash shot
    sprites/croc.png                           the reservoir crocodile at rest: eyes and snout above the water, drawn here
    sprites/nell_croc_attack.png               the crocodile bursting out beside her, a hero sprite set (Gemini's
                                               sprites/raw/croc_attack.png composed with her own frames)
    sprites/snake.png, snake_slide.png         the fer-de-lance under the driftwood, coiled and sliding off, drawn here
    sprites/stone_block.png                    a carved slab tumbling down the ruin's stair in the treads' own colours (four quarter turns, then flat and askew at rest, and a smaller one at rest both ways), drawn here
    sprites/stair_dust.png                     the dust thrown up at the stair's foot as she and the blocks land (four frames, wider and thinner), drawn here
    sprites/machete_tin.png                    the machete lying across the crash room's open tin, a glint down its blade, drawn here
    sprites/pit_tinder.png                     the termite crumbs and splinters laid in the fire ring (not lit), drawn here
    sprites/boil_pot.png                       the green bamboo standing in the coals, steaming (the boil), drawn here
    sprites/food_*.png, poison_*.png           the jungle's food (figs, yellow plums, ramón, cacao pods, anona) and two
                                               look-alikes (jumbie beads, white mushrooms), drawn here
    sprites/tito.png (sitting, now and then a look), portraits/tito.png
    sprites/capuchin.png (with the mirror), capuchin_eat.png
    sprites/launch.png, launch_look.png, launch_wave.png
    sprites/plane.png       the Cub in flight, two frames (the intro cinematic)
    sprites/mirror_ground.png the mirror falling (its first frame) and glinting in the leaves, read from its icon's art
    items/<item>.png        inventory icons, on their own grid, drawn 5x
    sprites/nell.json       frame size, stride, mouth point and the poses' hand points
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
import math
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
HERO_H = 87          # Nell standing, in game pixels (a third of the 270-pixel picture: outdoor rooms with deep floors)
SCALE = 2.0
OUTLINE = (24, 20, 30)


def key_gradient(path, thresh=48):
    """(rgb, mask) for a sheet on an uneven blue screen: the background near each pixel is the median of the sheet in
    a coarse window (the figures are small next to it); a pixel is figure when it is far from that colour."""
    rgb = S.load_rgb(path)
    small = rgb[::8, ::8].astype(float)
    bg = np.stack([ndimage.median_filter(small[..., c], size=25, mode='nearest') for c in range(3)], -1)
    bg = np.repeat(np.repeat(bg, 8, 0), 8, 1)[:rgb.shape[0], :rgb.shape[1]]
    d = np.sqrt(((rgb - bg) ** 2).sum(2))
    mask = d > thresh
    mask = ndimage.binary_opening(mask, iterations=1)
    return rgb, mask


def figures(path, min_px=4000, row_height=None, gradient=False, group=0):
    rgb, mask = key_gradient(path) if gradient else S.keyed(path)
    return rgb, S.components(mask, min_px, row_height, group)


def fringe(cell):
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    blue = al & (rgb[..., 2] - rgb[..., :2].max(2) > 45) & (rgb[..., 2] > 90)
    edge = al & ndimage.binary_dilation(~al, iterations=1)
    blue |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 22)          # the blue screen's blend on the outline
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


def breath(cell):
    cell = np.concatenate([np.zeros((1,) + cell.shape[1:], np.uint8), cell])
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, cut = ys[0], ys[0] + int((ys[-1] - ys[0]) * 0.55)
    out = cell.copy()
    out[top - 1:cut] = cell[top:cut + 1]
    return out


# ── a side walk's far-leg half (walk_legs.py: Halfmoon Ledge's method, made general) ───────────────────────────────
# Gemini draws the near-leg half of a side walk and will not draw the far-leg half: the leg in front always comes back
# on top and lit. Side-on, the far-leg half has the SAME silhouette; only the legs' colours differ. So frame 3 (the
# stride with the near arm forward) trades its legs' colours, and frame 4 (a pass) its shins and boots. Her trousers
# are two colour families, olive where lit and a dark teal-green in shade: the front leg's olive and the back leg's
# teal trade by brightness rank, and the boots trade by the gap between the feet (Dec 18 2026: the copy here used to
# count the teal shade and a hanging hand as boot leather, so the far-leg stride had green boots and an olive hand).
from walk_legs import swap_legs, swap_arms, far_pass, mirror_legs, lum, lift, bob, swing_hand


def trousers(rgb, a):
    """Olive (green over blue, red near green) or its teal shade (green over red, blue at least red); not skin or the
    brown boots."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    olive = (g > b + 20) & (abs(r - g) < 22) & (r + g + b > 120)
    teal = (g > r + 12) & (b >= r) & (r + g + b > 60)
    return olive | teal


LEGS = dict(cloth=trousers, near=lambda rgb: rgb[..., 0] > rgb[..., 1] - 22, legs_from=0.55, boots_from=0.86)


HAIR_OUTLINE = (24, 20, 30)


def key_blue(rgba):
    """Opaque pixels left in the key's own blue (R and G near 0, B up from black): a keyed edge read as figure."""
    a = np.asarray(rgba)
    return (a[..., 3] > 0) & (a[..., 0] < 6) & (a[..., 1] < 6) & (a[..., 2] > 45)


def no_key_blue(cell):
    """Round 30 (the panel: a 5-cell row of #000047, the key's blue, capped her hair on every torch walk frame, and
    the same blue sat in the outlines of a dozen of her sheets): each key-blue pixel takes the darkest opaque
    neighbour that isn't key blue (her own outline there), else the hair's outline. Alpha is untouched, so every
    anchor and hand point read off the sheets is the same."""
    c = np.array(cell, copy=True)
    bad = key_blue(c)
    if not bad.any():
        return c
    h, w = bad.shape
    for y, x in zip(*np.nonzero(bad)):
        best = None
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if (dy or dx) and 0 <= yy < h and 0 <= xx < w and c[yy, xx, 3] > 0 and not bad[yy, xx]:
                    v = int(c[yy, xx, :3].astype(int).sum())
                    if best is None or v < best[0]:
                        best = (v, c[yy, xx, :3].copy())
        c[y, x, :3] = best[1] if best is not None else HAIR_OUTLINE
    return c


def navy(rgba):
    """First-room round 4 (the Polish Lead: "a few dark navy edge pixels on Nell's kneel frames at the ring, looks like
    keying fringe"): the key's blue blended into her dark outline, darker and less pure than `key_blue` catches, such
    as (0, 0, 44), (0, 7, 72), (20, 0, 80), on her fingertips, the boots' soles and the spine of the kneel. Blue well
    over both red and green with both low; her trousers' dark teal shadows (green near blue) stay."""
    a = np.asarray(rgba).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (a[..., 3] > 0) & (b - np.maximum(r, g) > 28) & (np.maximum(r, g) < 45) & (b < 120)
    # and below her shoulders (her hair's dark plum stays), the key's violet blend on her skin at the fingertips:
    # blue at least as strong as red, well over green, dark, e.g. (74, 38, 86), (24, 0, 43), (73, 32, 66)
    low = np.zeros_like(m)
    low[int(a.shape[0] * 0.45):] = True
    return m | (low & (a[..., 3] > 0) & (b > g + 20) & (b >= r - 8) & (r + g + b < 260))


def no_navy(cell):
    """Each `navy` pixel takes the darkest opaque neighbour that isn't navy (her own outline there), else the
    outline, as `no_key_blue` does; repeated so a run of them fills from its ends. Alpha untouched (every hand point
    read off the kneel stays)."""
    c = np.array(cell, copy=True)
    for _ in range(4):
        bad = navy(c)
        if not bad.any():
            break
        h, w = bad.shape
        for y, x in zip(*np.nonzero(bad)):
            best = None
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if (dy or dx) and 0 <= yy < h and 0 <= xx < w and c[yy, xx, 3] > 0 and not bad[yy, xx]:
                        v = int(c[yy, xx, :3].astype(int).sum())
                        if best is None or v < best[0]:
                            best = (v, c[yy, xx, :3].copy())
            c[y, x, :3] = best[1] if best is not None else OUTLINE
    return c


def no_spill(cell):
    """Polish round 1 (the panel: saturated teal cells on the khaki shirt's sides and sleeves, 37 on the walk sheet, read
    as key spill under the jungle's warm light): a teal pixel (green over red, blue near red) with two or more khaki
    shirt neighbours takes their khaki a shade down (the shadowed side it sat in), repeated so a cluster fills in from
    its rim. The trousers' own teal shade has olive neighbours, not khaki, and stays. Alpha is untouched."""
    c = np.array(cell, copy=True)
    k8 = np.ones((3, 3)); k8[1, 1] = 0
    for _ in range(6):
        rgb = c[..., :3].astype(int); a = c[..., 3] > 0
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        kh = a & (r > 120) & (g > 100) & (r >= g - 4) & (g > b + 15) & (r - b < 110)
        te = a & (g > r + 10) & (b >= r - 6) & (g + b > 90)
        m = te & (ndimage.convolve(kh.astype(int), k8, mode='constant') >= 2)
        if not m.any():
            break
        for y, x in zip(*np.nonzero(m)):
            ys, xs = slice(max(0, y - 1), y + 2), slice(max(0, x - 1), x + 2)
            c[y, x, :3] = np.clip(rgb[ys, xs][kh[ys, xs]].mean(0) * 0.82, 0, 255).astype(np.uint8)
    return c


def no_key_holes(cell):
    """Polish round 1 (the panel: on the kneel, dark #18141e fills between thigh and forearm read as holes): `read`
    fills the figure's holes so its dark details stay, and `fringe` turns the key blue left in them to OUTLINE, so a
    gap between an arm and the body came out a solid dark patch. A patch of exactly OUTLINE (6+ cells, touching no
    transparent pixel) is such a gap: its inside is cleared, its rim kept as the arm's and body's outline there."""
    c = np.array(cell, copy=True)
    a = c[..., 3] > 0
    plus = [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    ol = a & np.all(c[..., :3] == OUTLINE, axis=-1)
    outside = ndimage.binary_dilation(~a, structure=plus)
    lab, n = ndimage.label(ol)
    for i in range(1, n + 1):
        blob = lab == i
        if blob.sum() >= 6 and not (blob & outside).any():
            c[ndimage.binary_erosion(blob, structure=plus), 3] = 0
    return c


def clean(c):
    return no_key_holes(no_spill(no_key_blue(c)))


def save(cells, name, **kw):
    if name.startswith('nell_'):
        cells = ([[clean(c) for c in r] for r in cells] if len(cells) and isinstance(cells[0], (list, tuple))
                 else [clean(c) for c in cells])
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE, **kw)


def head_width(rgba):
    al = rgba[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = al[ys[0]:ys[0] + max(2, int((ys[-1] - ys[0]) * 0.12))]
    return max(int(np.ptp(np.nonzero(r)[0])) + 1 for r in top if r.any())


# ── Nell ────────────────────────────────────────────────────────────────────────────────────────────────────────
md_rgb, md = figures('sprites/raw/nell_model.png')
sw_rgb, sw = figures('sprites/raw/nell_side_walk.png')
fb_rgb, fb = figures('sprites/raw/nell_front_back.png')
assert len(md) == 3 and len(sw) == 4 and len(fb) == 7, (len(md), len(sw), len(fb))
k_md = h(md[0]) / HERO_H
k_sw = k_md * float(np.median([h(p) for p in sw])) / h(md[1])     # walking as tall as she stands side-on
k_fb = k_md * float(np.median([h(p) for p in fb])) / h(md[0])
idle_front, idle_side, idle_back = [read(md_rgb, p, k) for p, k in zip(md, (k_md, k_md, k_md))]
A, B, C, D = [read(sw_rgb, p, k_sw) for p in sw]
# The cycle, Ida's (the Marguerite) on every row (Dec 20 2026, the owner: "her legs are still not correct ... I think you
# did Marguerite correctly"): stride, pass, stride, pass, each leg leading in turn, the footsteps on 0 and 2.
#   right: A near leg in front (far arm forward); B the pass on the near leg as drawn; C the far leg in front: the legs'
#          colours traded with the split run from the FRONT of the hip (`wedge`, as Ida's), so the near leg, now
#          behind, overlaps the far thigh as it does in life (from the middle of the hip the far thigh took half her
#          hips and read as the lit leg turned dark), and the arms' skin traded so the NEAR arm swings forward
#          opposite the leading leg (Gemini drew both strides with the far arm forward: traded legs alone ambled);
#          D the pass on the FAR leg: the standing shin's front and boot shaded, the lifted boot lit (`far_pass`; the
#          old trade by colour left lit and shaded patches on the shins and the far boot lifted on both passes)
#   down:  her right foot forward, the stance, her left foot forward, the stance (the sheet's 2nd, 1st, 3rd, 1st: the
#          old order (stand, right, left, right) stepped the right foot twice and planted the first step on the stance)
#   up:    her left foot forward, the stance, the same step with the right foot (`mirror_legs`: the sheet draws one
#          step away from us), the stance (the old order stepped the left foot on both)
SKIN = lambda rgb: (rgb[..., 0] - rgb[..., 1] > 48) & (rgb[..., 1] >= rgb[..., 2] - 12)    # not the khaki sleeves
walk_r = [A, B, swap_arms(swap_legs(C, 'contact', wedge=0.1, **LEGS), SKIN), far_pass(D, A, trousers)]
walk_d = [read(fb_rgb, fb[i], k_fb) for i in (1, 0, 2, 0)]
walk_u = [read(fb_rgb, fb[5], k_fb), read(fb_rgb, fb[4], k_fb), mirror_legs(read(fb_rgb, fb[5], k_fb)),
          read(fb_rgb, fb[6], k_fb)]


def gait(row, toward):
    """Round 12 (Polish Lead): the front and back rows walked stiff, the stance drawn taller than the strides and both
    boots planted on it. Made in code from the drawn frames, whole pixels only (walk_legs): on each stride the arm
    opposite the leading leg swings (its hand a row toward us, the other a row away); on each pass the swing leg's boot
    lifts two rows off the ground; and the hips ride a row higher on the passes than on the strides. `toward`: the
    row faces us (her right is screen left; away from us it is screen right)."""
    s0, p1, s2, p3 = row
    # each stride's arm pair: screen right, then screen left (the down row's first stride leads with her right foot,
    # screen left, so her left arm, screen right, swings toward us; the up row's with her left, screen left, so her
    # right arm, screen right, swings away)
    first, second = 'right', 'left'
    s0 = swing_hand(swing_hand(s0, first, 1 if toward else -1), second, -1 if toward else 1)
    s2 = swing_hand(swing_hand(s2, second, 1 if toward else -1), first, -1 if toward else 1)
    p1, p3 = S.crop_to_content(lift(p1, 'right', 2)), S.crop_to_content(lift(p3, 'left', 2))   # the planted boot is the foot line
    tall = max(p1.shape[0], p3.shape[0])
    p1, p3 = bob(p1, tall - p1.shape[0]), bob(p3, tall - p3.shape[0])
    s0, s2 = bob(s0, tall - 1 - s0.shape[0]), bob(s2, tall - 1 - s2.shape[0])
    return [s0, p1, s2, p3]


walk_d, walk_u = gait(walk_d, True), gait(walk_u, False)


def mouth_at(cell):
    """The middle of her mouth on the front idle frame: skin pixels of the face, about 80% of the way down it."""
    rgb = cell[..., :3].astype(int); a = cell[..., 3] > 0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = a & (r > 150) & (r > g + 25) & (g > b + 5)
    H = cell.shape[0]
    rows = [y for y in range(int(H * 0.25)) if skin[y].sum() >= 3]
    face_top, face_bot = rows[0], rows[-1]
    # the face's skin runs on down her neck, so a fixed fraction lands on the chin (Dec 19 2026: the owner saw her
    # mouth open in her neck). The lips are the darkest reddish run across the face's middle, below the eyes.
    x = int(round(np.nonzero(skin[face_top + (face_bot - face_top) // 2])[0].mean()))
    def lip_dark(y):
        px = rgb[y, x - 1:x + 2]
        return px.sum() if a[y, x - 1:x + 2].all() and (px[:, 0] > px[:, 1]).all() else 10 ** 9
    span = face_bot - face_top   # the skin rows run from the brow down the neck: the lips sit in the middle of that
    y = min(range(face_top + int(span * 0.45), face_top + int(span * 0.75) + 1), key=lip_dark)
    return x, y


all_cells, W, H = S.cells([idle_front, breath(idle_front), idle_side, breath(idle_side), idle_back, breath(idle_back),
                           *walk_r, *walk_d, *walk_u], anchor='head', pad=1)
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]
MOUTH = mouth_at(idle[0][0])


def talk_frame(cell, w, hgt):
    out = cell.copy()
    if w:
        x, y = MOUTH
        out[y:y + hgt, x - w // 2:x - w // 2 + w, :3] = (92, 34, 34)
    return out


talk = [[talk_frame(idle[0][0], 0, 0), talk_frame(idle[0][0], 3, 1), talk_frame(idle[0][0], 3, 2)]]
save(idle, 'nell_idle', frame_rate=2, directions=['down', 'right', 'up'])
save(walk, 'nell_walk', frame_rate=0, directions=['right', 'down', 'up'])
save(talk, 'nell_talk', frame_rate=0, directions=['down'])
from advkit import walk as walkkit
stride_px = round(walkkit.footfall(walkkit.measure(walk[0]), plants=(0, 2), scale=1.0), 1)

# poses: read at the step that makes her head the width it is on the model sheet's side frame
def with_banana(cell):
    """The reach_high pose with a banana in the raised fist: a small curved fruit drawn upward out of the hand (the
    sheet's own hand, read at the game's step; 9 rows of headroom added above it)."""
    out = np.pad(cell, ((9, 0), (0, 4), (0, 0)))
    al = out[..., 3] > 0
    top = int(np.nonzero(al.any(1))[0][0])
    hx = int(round(np.nonzero(al[top])[0].mean()))
    lit, mid, dark, stem = (238, 210, 72), (206, 168, 46), (150, 112, 30), (72, 54, 26)
    # bottom-up: the fruit leans away from her, curving back at the tip (x offset, colour per row)
    for i, (dx, cols) in enumerate([(-1, (dark, mid, mid)), (-1, (mid, lit, lit)), (0, (mid, lit, lit)),
                                    (0, (mid, lit, lit)), (1, (mid, lit)), (1, (dark, mid)), (1, (stem,))]):
        y = top - 1 - i
        for j, c in enumerate(cols):
            out[y, hx + dx + j] = (*c, 255)
    return out


def with_machete(cell):
    """The reach_high pose with the machete in the raised fist, its blade struck up and out ahead of her (round 19,
    the panel: her swipe at the creek's bananas landed at knee height, a long way under the bunch): a blade three
    pixels wide drawn up out of the hand, leaning one pixel forward every two rows and curving back at the tip, in the
    blade's own colours off chop_down (outline, steel, a lit edge), the grip in the fist. Whole game pixels."""
    out = np.pad(cell, ((20, 0), (0, 10), (0, 0)))
    al = out[..., 3] > 0
    top = int(np.nonzero(al.any(1))[0][0])
    xs = np.nonzero(al[top + 1])[0]
    # Dec 27 2026 (after the lane's "hinge"): the blade stood on the fist's forward corner, its middle four pixels
    # right of the fist's; it now rises out of the fist's middle (the skin's mean column in the rows under the top),
    # the grip and every blade row centred on one line leaning half a pixel a row
    rgb = out[..., :3].astype(int)
    skin = al & (rgb[..., 0] > rgb[..., 1] + 30)
    cx = int(round(np.nonzero(skin[top + 1:top + 4, max(0, int(xs.max()) - 6):].any(0))[0].mean()
                   + max(0, int(xs.max()) - 6)))
    ink, steel, edge, grip = (24, 20, 30), (94, 104, 106), (181, 189, 200), (92, 58, 36)
    out[top + 1, cx] = (*grip, 255)            # the grip's end showing in the fist
    for i in range(18):                         # bottom-up: the blade's back (ink), steel, its lit edge, ink
        y = top - i
        if i == 0:
            row, x = [ink, grip, ink], cx - 1
        else:
            row = [ink, steel, steel, edge, ink] if i < 15 else [ink, steel, edge, ink] if i < 17 else [ink, edge, ink]
            x = cx - 2 + (i + 1) // 2 - (1 if i >= 16 else 0) + (5 - len(row)) // 2
        for j, c in enumerate(row):
            out[y, x + j] = (*c, 255)
    out[top - 18, cx + 6] = (*ink, 255)        # the tip
    return out


def defringe(cell, x0=0):
    """The flame's magenta and violet fringe (round 19, the panel: keyed edge pixels of Gemini's pink glow, at 200%
    a purple halo round every torch flame): each bright pixel that is redder and bluer than it is green becomes an
    ember of the flame's own (lit orange, or dark red for a dim one). Dark purples (her hair's outline) stay;
    `x0`: the first column it looks at."""
    out = cell.copy()
    rgb = out[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (out[..., 3] > 0) & (r > 80) & (b > g + 15) & (r > g + 15)
    m[:, :x0] = False                                   # only the torch's own columns (her cheeks and knuckles stay)
    lit = m & (r + g + b > 330)
    out[lit, :3] = (226, 122, 50)
    out[m & ~lit, :3] = (150, 54, 32)
    return out


def vine_cup(cell):
    """Polish round 5 (the Polish Lead: "I hold the cut end over my mouth and drink" over a green bamboo cup, and the
    game has her save the tube for the creek): the only drink she makes standing is at the water vine, so the sheet's
    green cup becomes the cut length of vine: the cup's greens (the top-left corner of the frame, raised to her mouth)
    take the liana's bark browns by brightness, its far end the pale cut face, and two drops of water run off the
    end at her lips. Whole game pixels, the cup's own outline kept."""
    out = np.array(cell, copy=True)
    H, W = out.shape[:2]
    rgb = out[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    box = np.zeros((H, W), bool)
    box[:int(H * 0.2), :int(W * 0.6)] = True
    cup = box & (out[..., 3] > 0) & (g >= r - 2) & (g > b + 8) & (r + g + b > 90)   # greens and their pale lights
    ys, xs = np.nonzero(cup)
    lum = r + g + b
    bark = [(60, 40, 22), (94, 66, 34), (132, 98, 50), (176, 140, 80)]
    lo, hi = np.percentile(lum[cup], 20), np.percentile(lum[cup], 85)
    for y, x in zip(ys, xs):
        k = int(np.clip((lum[y, x] - lo) / max(1, hi - lo) * 3.0 + 0.5, 0, 3))
        out[y, x, :3] = bark[k]
    x0 = xs.min()                                  # the far end: the pale cut face, ringed dark
    for y in np.nonzero(cup[:, x0] | cup[:, x0 + 1])[0]:
        out[y, x0, :3] = (196, 164, 104)
        out[y, x0 + 1, :3] = (150, 116, 66)
    near = xs.max()                                # the end at her lips: water running off it
    yb = int(ys[xs >= near - 1].max())
    for dy, c in ((1, (150, 200, 230)), (3, (110, 170, 214))):
        if out[yb + dy, near, 3] > 0:
            out[yb + dy, near, :3] = c
    return out


ps_rgb, ps = figures('sprites/raw/nell_poses.png', row_height=330)
assert len(ps) == 9, len(ps)
POSE_NAMES = ['kneel', 'chop_up', 'chop_down', 'reach_high', 'rope', 'mirror', 'drink', 'sit', 'torch']
# one step for the whole sheet (Gemini drew the nine at one scale): her standing height in the three upright poses
k_ps = float(np.median([h(ps[i]) for i in (5, 6, 8)])) / HERO_H
USED_POSES = {'kneel', 'chop_up', 'chop_down', 'mirror', 'torch', 'drink'}   # the gully: build_gully.py's sets
POSES = {}
POSE_CELLS = {}
POSE_CROPS = {}
# polish round 5 (the Polish Lead: every kneel drew her head about 21 game pixels wide against 15 on her idle and 13-14
# on the half crouch that leads into it, a bigger woman kneeling down each time): Gemini drew the kneel larger than the
# sheet's standing poses, so it is read at a coarser step of its own (whole cells of the raw sheet, never resampled),
# which puts its head, boots and hands at her idle frames' size. Its frame is then widened on the left so the reaching
# hand keeps the old frame's offset from her spot (KNEEL_HAND_DX game pixels ahead of the frame's bottom centre): every
# deed placed from that hand (the tin, the crumbs, the tube, the snake's coil) still lands under it, and her back boot
# sits nearer her spot, closer to the half crouch's boots than before
KNEEL_STEP = 1.3
KNEEL_HAND_DX = 30


def hand_x(cell):
    """The kneel's reaching fingertips: the rightmost opaque column in the frame's lower half."""
    al = cell[cell.shape[0] // 2:, :, 3] > 0
    return int(np.nonzero(al.any(0))[0].max())


for name, piece in zip(POSE_NAMES, ps):
    cell = read(ps_rgb, piece, k_ps * (KNEEL_STEP if name == 'kneel' else 1.0))
    if name == 'kneel':                       # first-room round 4: the key's navy left on its outline (no_navy)
        cell = no_navy(cell)
    if name == 'torch':
        cell = defringe(cell, int(cell.shape[1] * 0.78))
    POSE_CELLS[name] = cell
    (cr,), PW, PH = S.cells([cell], anchor='feet', pad=1)
    if name == 'kneel':
        hx = hand_x(cr)                       # fingertips' column: on the old 64x61 frame, column 62 (centre + 30)
        left = cr.shape[1] + 2 * KNEEL_HAND_DX - 2 * hx
        assert left >= 0, left
        cr = np.pad(cr, ((0, 0), (left, 0), (0, 0)))
        if cr.shape[1] % 2:
            cr = np.pad(cr, ((0, 0), (1, 1), (0, 0)))
        PW = cr.shape[1]
    POSE_CROPS[name] = cr                     # as saved: the kneel set's own frame (the snake's bite starts on it)
    if name in USED_POSES:                    # the sheet has nine; the game plays these (build_adventure.py POSED)
        if name != 'drink':                   # she drinks from the vine facing left only
            save([cr], f'nell_{name}_r', frame_rate=0)
        if name in ('chop_up', 'chop_down'):
            save([S.mirror(cr)], f'nell_{name}_l', frame_rate=0)
        if name == 'drink':
            save([vine_cup(S.mirror(cr))], 'nell_drink_l', frame_rate=0)
            # polish round 7 (the Polish Lead: the first boiled drink, the water milestone, was told standing at
            # idle): the sheet's own green cup is the bamboo tube, so the unchanged cell is her drinking the boiled
            # water from it, played on her where she stands (build_adventure.py DRINK_POSE)
            save([cr], 'nell_drink_r', frame_rate=0)
    if name == 'reach_high':                  # the capuchin trade (round 10): a banana held up to him, then empty-handed
        for c, nm in ((cell, 'reach_high'), (with_banana(cell), 'offer')):
            (cc,), _, _ = S.cells([c], anchor='feet', pad=1)
            save([S.mirror(cc)], f'nell_{nm}_l', frame_rate=0)
        # round 19: the blade struck up into the creek's banana bunch (build_adventure.py CHOP_HIT)
        (cc,), CW, CH = S.cells([with_machete(cell)], anchor='feet', pad=1)
        save([cc], 'nell_chop_high_r', frame_rate=0)
        POSES['chop_high'] = {'frame_width': CW, 'frame_height': CH}
    POSES[name] = {'frame_width': PW, 'frame_height': PH}


# Dec 24 2026 (the owner: her kneel and reach popped straight from standing): the in-betweens, one Gemini sheet
# (`sprites/raw/nell_inbetween.png`, prompts/nell_inbetween.txt): her side stand (the sheet's scale: read at her
# standing height, as the poses are), a half crouch (feet flat, knees bent, hands at her knees: on the way down to the
# kneel and back up) and the near arm half raised (on the way up to the reach). Each is read on the sheet's own grid,
# anchored at the feet like the poses; build_adventure.py `ease_poses` plays them as the first and last step of every
# kneel and reach.
ib_rgb, ib = figures('sprites/raw/nell_inbetween.png')
assert len(ib) == 3, len(ib)
k_ib = h(ib[0]) / HERO_H


def warm_hair(cell):
    """The blue screen's spill in her dark hair (this sheet's browns came back plum, (32, 16, 29) where her other
    sheets have (46, 26, 27)): a dark warm pixel (red over green, not the outline) has its blue held 9 under its red,
    the hair's brown in every other sheet. The outline and every lighter colour stay."""
    c = np.array(cell, copy=True)
    rgb = c[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    m = (c[..., 3] > 0) & (r + g + b < 200) & (r > g) & (b > r - 9) & ~np.all(rgb == OUTLINE, axis=-1)
    c[m, 2] = np.clip(r[m] - 9, 0, 255).astype(np.uint8)
    return c


for name, piece in (('crouch', ib[1]), ('reach_half', ib[2])):
    (cr,), PW, PH = S.cells([warm_hair(read(ib_rgb, piece, k_ib))], anchor='feet', pad=1)
    save([cr], f'nell_{name}_r', frame_rate=0)
    POSES[name] = {'frame_width': PW, 'frame_height': PH}

# round 22 (the panel: at the fig she swung level at air while her line says "I cut one as high as I can reach and
# pull ... comes down in loops. I coil it over my shoulder"): the cut is the high stroke (chop_high), then the sheet's
# rope pose hauling the cut vine down (`nell_rope_r`, unused until now), then her standing side frame with the coil
# over her shoulder (`nell_coil_r`): an open oval of liana two pixels thick from the shoulder to the hip, a dark line
# between its turns, the lay lit on the top, drawn on the frame pixel by pixel; and the vine itself falling
# (`liana_fall`, build_adventure.py moves it down beside her)
LIANA_C = {'hi': (184, 150, 86), 'li': (132, 98, 50), 'mi': (94, 66, 34), 'dk': (60, 40, 22), 'ink': OUTLINE}


def coil_on(cell, pad=5):
    out = np.pad(cell, ((0, 0), (pad, pad), (0, 0)))   # both sides: her feet stay at the frame's middle
    al = out[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, bot = int(ys[0]), int(ys[-1])
    hgt = bot - top
    y0, y1 = top + int(hgt * 0.22), top + int(hgt * 0.52)          # shoulder to hip
    torso = [np.nonzero(al[y])[0] for y in range(y0, y1)]
    cx = float(np.median([(r.min() + r.max()) / 2 for r in torso if len(r)])) - 3.0   # hung toward her back
    cy, rx, ry = (y0 + y1) / 2, max(6.5, hgt * 0.085), (y1 - y0) / 2
    h, w = out.shape[:2]
    # three turns of the coil, each a loop a pixel off the last, so it reads as rope wound round, not one ring
    for k, (ox, oy, grow) in enumerate(((-1.5, -1.0, 0.0), (0.0, 0.5, 0.6), (1.5, 1.5, 0.0))):
        lx, ly, lrx, lry = cx + ox, cy + oy, rx + grow, ry + grow
        for y in range(h):
            for x in range(w):
                r = ((x + 0.5 - lx) / lrx) ** 2 + ((y + 0.5 - ly) / lry) ** 2
                ang = math.atan2(y + 0.5 - ly, x + 0.5 - lx)
                if 0.74 <= r <= 1.0:
                    c = LIANA_C['li'] if ang < -0.5 else LIANA_C['dk'] if ang > 0.9 else LIANA_C['mi']
                    if (x + 2 * y + k) % 4 == 0:          # the lay of the rope: a lit twist on top, dark below
                        c = LIANA_C['hi'] if c == LIANA_C['li'] else LIANA_C['dk']
                    out[y, x] = (*c, 255)
                elif 1.0 < r <= 1.22 or 0.6 <= r < 0.74:
                    out[y, x] = (*LIANA_C['ink'], 255)
    return out


def liana_fall(n=64):
    """The cut liana falling: a woody vine two to three pixels wide, kinked as it drops, lit on its left."""
    w = 12
    a = np.zeros((n + 2, w + 2, 4), np.uint8)
    for y in range(n):
        x = int(round(w / 2 + 3.2 * math.sin(y / 7.0) + (1 if y > n * 0.7 else 0) * (y - n * 0.7) * 0.3))
        for dx, c in ((-1, LIANA_C['li']), (0, LIANA_C['mi']), (1, LIANA_C['dk'])):
            if 0 <= x + dx < w:
                a[y + 1, x + dx + 1] = (*c, 255)
        if y % 9 == 4 and 0 <= x + 2 < w:                    # a leaf left on it
            a[y + 1, x + 3] = (*LIANA_LEAF, 255)
    filled = a[..., 3] > 0
    ring = ndimage.binary_dilation(filled) & ~filled
    a[ring] = (*OUTLINE, 255)
    return a


LIANA_LEAF = (72, 110, 44)
# (round 23: the rope pose is no longer played: she gathers the fallen vine on her kneel)
(_coil,), _, _ = S.cells([coil_on(idle[1][0])], anchor='feet', pad=1)
save([_coil], 'nell_coil_r', frame_rate=0)
save([liana_fall()], 'liana_fall')


def liana_coil(rx=6.5, ry=4.5):
    """Polish round 4 (the Polish Lead: "I throw the coil down the bank" with no throw): the coil in the air, three
    turns of the liana a pixel off each other, as coil_on hangs them on her shoulder, on its own canvas."""
    w, h = int(2 * rx) + 6, int(2 * ry) + 6
    out = np.zeros((h, w, 4), np.uint8)
    cx, cy = w / 2, h / 2
    for k, (ox, oy, grow) in enumerate(((-1.5, -1.0, 0.0), (0.0, 0.5, 0.6), (1.5, 1.0, 0.0))):
        lx, ly, lrx, lry = cx + ox, cy + oy, rx + grow, ry + grow
        for y in range(h):
            for x in range(w):
                r = ((x + 0.5 - lx) / lrx) ** 2 + ((y + 0.5 - ly) / lry) ** 2
                ang = math.atan2(y + 0.5 - ly, x + 0.5 - lx)
                if 0.62 <= r <= 1.0:
                    c = LIANA_C['li'] if ang < -0.5 else LIANA_C['dk'] if ang > 0.9 else LIANA_C['mi']
                    if (x + 2 * y + k) % 4 == 0:
                        c = LIANA_C['hi'] if c == LIANA_C['li'] else LIANA_C['dk']
                    out[y, x] = (*c, 255)
                elif (1.0 < r <= 1.3 or 0.42 <= r < 0.62) and out[y, x, 3] == 0:
                    out[y, x] = (*LIANA_C['ink'], 255)
    return out


save([liana_coil()], 'liana_coil')

# round 23 (the panel: she gathered the cut liana on a rope pose whose head faced away from the vine): the vine is
# gathered off the ground on her right-facing kneel instead; and the termite nest is struck from under its right side
# facing left (build_adventure.py POSED): the high stroke and the kneel she scoops the crumbs up on are her right-facing
# sheets drawn mirrored (`sprite.flip`, build_adventure.py pose_props), no second file in the package
for _nm in ('chop_high', 'kneel'):
    _c = np.array(Image.open(os.path.join(SCN, 'sprites', f'nell_{_nm}_r.png')).convert('RGBA'))
    POSES.setdefault(_nm, {'frame_width': _c.shape[1], 'frame_height': _c.shape[0]})

# round 23 (the panel: the chop at the termite nest swung into the roots and the nest was whole afterwards): the
# corner the blade takes off the nest, shown once she has cut it (`nest_cut`), and the crumbs that fall from it to the
# ground at her feet (`nest_crumbs`, moved by build_adventure.py NEST_CRUMBS). The nest's own pixels are read from the
# fig's 480x270 painting; the hollow is drawn in whole pixels: an ink rim, the pale cork-dry inside lit on its far
# edge, a dark heart with crumbs in it.
NEST_BOX = (262, 55, 302, 100)          # grid box round the nest on fig_low.png
NEST_BITE = (297, 90, 7.0)              # centre x, y and radius of the cut, on the grid: the nest's lower right edge
NEST_C = {'pale': [(176, 134, 84), (158, 116, 70)], 'mid': [(118, 82, 48), (104, 72, 42)],
          'dark': [(66, 44, 26), (56, 36, 22)], 'fleck': (190, 150, 96)}


def nest_cut():
    a = np.array(Image.open(os.path.join(SCN, 'backgrounds', 'source', 'fig_low.png')).convert('RGB')).astype(int)
    x0, y0, x1, y1 = NEST_BOX
    c = a[y0:y1, x0:x1]
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    nest = (r > g + 6) & (g >= b - 4) & (r - b > 20)
    nest = ndimage.binary_fill_holes(ndimage.binary_closing(nest, iterations=1))
    # polish round 6 (the Polish Lead: the bite's rim ran past the nest onto the pale fig roots): the nest is its one
    # big blob, and only the painted ink outline round it (near-black) counts as its edge, never the roots beside it
    lab, n = ndimage.label(nest)
    if n > 1:
        nest = lab == (1 + int(np.argmax(ndimage.sum(nest, lab, range(1, n + 1)))))
    ink = c.sum(axis=2) < 60
    ring = ndimage.binary_dilation(nest) & ~nest & ink  # the painted outline counts as the nest's own edge
    body = nest | ring
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rng = np.random.default_rng(23)
    bx, by, br = NEST_BITE
    yy, xx = np.mgrid[0:out.shape[0], 0:out.shape[1]]
    bite = np.hypot(xx + x0 + 0.5 - bx, (yy + y0 + 0.5 - by) * 1.1) <= br
    gone = bite & body                                  # the corner taken off: the trunk behind shows through
    _, (iy, ix) = ndimage.distance_transform_edt(ndimage.binary_dilation(body, iterations=2), return_indices=True)
    out[gone, :3] = c[iy[gone], ix[gone]]
    out[gone, 3] = 255
    near = ndimage.distance_transform_edt(~bite)        # how far each nest pixel is from the cut
    for y, x in zip(*np.nonzero(body & ~bite & (near <= 3.2))):
        d = near[y, x]
        if d <= 1.0:
            col = OUTLINE
        elif d <= 2.2:                                  # the fresh cut face: pale, cork-dry
            col = NEST_C['pale'][int(rng.integers(2))]
        else:
            col = NEST_C['mid'][int(rng.integers(2))] if rng.random() < 0.7 else NEST_C['dark'][0]
        if rng.random() < 0.1 and d > 1.0:
            col = NEST_C['dark'][1]
        out[y, x] = (*col, 255)
    ys, xs = np.nonzero(out[..., 3])
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (x0 + xs.min(), y0 + ys.min())


def nest_crumbs(w=12, h=9, seed=5):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w, 4), np.uint8)
    for _ in range(30):
        x, y = int(rng.integers(w)), int(rng.integers(h))
        out[y, x] = (*(NEST_C['pale'] + NEST_C['mid'] + NEST_C['dark'])[int(rng.integers(6))], 255)
    return out


_cut, NEST_CUT_AT = nest_cut()
save([_cut], 'nest_cut')
save([nest_crumbs()], 'nest_crumbs')
json.dump({'nest_cut': {'x': int(NEST_CUT_AT[0]), 'y': int(NEST_CUT_AT[1]), 'w': int(_cut.shape[1]),
                        'h': int(_cut.shape[0])}},
          open(os.path.join(SCN, 'sprites', 'nest_cut_at.json'), 'w'), indent=1)


# The lane's chop at the fallen tops (Dec 27 2026, the owner: "the machete on the brush blocking the swath - animation
# looks weird"). Rounds 20-21 sheared and then turned chop_down's own blade about her fist while nothing of her moved:
# the blade flapped between a stretched stick and a ragged hook hanging from her hip, and it popped between the two.
# Now the stroke is a swing: the wind-up is her drawn chop (the blade back over her shoulder, `nell_chop_up_r`), then
# one frame of the blade coming through level with a smear behind it (`nell_chop_low_smear_r`), then the strike, the
# blade down into the tops (`nell_chop_low_r`), and at the end chop_down's level blade as she lifts it out. Her body on
# the two new frames is chop_down's with the blade taken off (every column past her fist) and dropped one and two
# game pixels from the knees up (`drop_body`), so she settles into the stroke; the blade is drawn pixel by pixel in
# chop_down's own steel (`draw_machete`: spine, steel, a pale edge, the ink outline), never a resampled copy, so it
# reads as one machete at every angle (build_adventure.py CHOP_SMEAR / CHOP_HIT / CHOP_RECOVER).
BLADE_C = {'ink': OUTLINE, 'steel': (0x5e, 0x68, 0x69), 'spine': (0x7d, 0x8a, 0x90), 'edge': (0xbd, 0xcd, 0xc2),
           'smear': (0x8e, 0x9a, 0x98), 'smear_in': (0x6c, 0x78, 0x77),   # in the shade's own value
           'grip': (0x55, 0x30, 0x27), 'grip_lit': (0x7a, 0x4a, 0x34)}   # chop_down's own grip browns
# Dec 27 2026 (the owner: "the machete still looks like it has a hinge almost at the handle"): the blade used to be
# drawn from her fist's rightmost skin column at its new angle while chop_down's own grip end (the pommel poking out
# under her fist, down and back at the old -18 degrees) stayed on the body, so grip and blade met at a bend in her hand.
# Now the whole tool is one rigid piece on one axis through the middle of her fist: the old grip is taken off the body
# (`bare_grip`), and the pommel, the grip and the blade are drawn along that axis, the fist drawn over the grip.


def fist_of(cell):
    """Her fist on a chop frame: its rightmost skin column and the middle row of the skin there."""
    rgb = cell[..., :3].astype(int)
    skin = (cell[..., 3] > 0) & (rgb[..., 0] > rgb[..., 1] + 30)
    xf = int(np.nonzero(skin.any(0))[0].max())
    return xf, float(np.nonzero(skin[:, xf - 2:xf + 1].any(1))[0].mean())


def fist_centre(cell):
    """The middle of her fist (the skin in its last six columns), in pixel coordinates (a pixel's centre is +0.5):
    the point the machete's axis passes through."""
    rgb = cell[..., :3].astype(int)
    skin = (cell[..., 3] > 0) & (rgb[..., 0] > rgb[..., 1] + 30)
    xf = int(np.nonzero(skin.any(0))[0].max())
    ys, xs = np.nonzero(skin[:, xf - 5:xf + 1])
    return xs.mean() + xf - 5 + 0.5, ys.mean() + 0.5


def bare_grip(cell):
    """chop_down with its drawn machete off: every column past the fist, and the grip's brown end showing under and
    behind the fist (its pommel) with the ink round it; the fist's own dark-red outline kept."""
    out = np.array(cell, copy=True)
    xf, fy = fist_of(out)
    out[:, xf + 1:] = 0
    rgb = out[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    op = out[..., 3] > 0
    ink = op & (np.abs(rgb - np.array(OUTLINE)).sum(-1) < 12)
    box = np.zeros(op.shape, bool)
    box[int(fy) - 3:int(fy) + 6, xf - 9:xf + 1] = True
    grip = box & op & ~ink & (r > 35) & (r < 110) & (g >= 0.45 * r) & (b < r + 5) & ~(r > g + 30)
    out[grip] = 0
    for _ in range(2):                         # the ink that ringed the pommel, now touching nothing of hers
        op = out[..., 3] > 0
        solid = op & ~(np.abs(out[..., :3].astype(int) - np.array(OUTLINE)).sum(-1) < 12)
        near = np.zeros_like(solid)
        near[1:] |= solid[:-1]
        near[:-1] |= solid[1:]
        near[:, 1:] |= solid[:, :-1]
        near[:, :-1] |= solid[:, 1:]
        lone = box & op & ~solid & ~near
        lone[:, xf - 4:] = False
        out[lone] = 0
    return out


def drop_body(cell, k, knee):
    """Every row above `knee` moved down `k` whole pixels (her knees give a little into the stroke); below it unchanged."""
    out = np.array(cell, copy=True)
    out[k:knee + k] = cell[:knee]
    out[:k] = 0
    return out


BLADE_PAD = 10
GRIP = (-5.0, 4.0)   # the grip along the axis from the fist's middle (pommel end, blade end), game pixels


def draw_machete(cell, deg, length=27, smear=None, pad=BLADE_PAD):
    """`cell` (her body, its own machete taken off by `bare_grip`) with a machete in her fist at `deg` degrees (0 level
    forward, + down), one rigid piece on one axis through the fist's middle: a pommel knob and a two-pixel grip (lit
    along its top) that pass under her fingers, then the blade from the grip's end, its spine running on from the
    grip's top line with a slight droop, widening to the belly and sweeping up to the tip, a pale edge row on the
    cutting side, an ink ring round it all where nothing of her is. The tip is `length` + 3 from the fist's middle
    (the reach the blade had when it started at the fist's front). `smear` (a0, a1): an arc of pale whole pixels
    behind her, the blade's path from a0 to a1 degrees at the outer third of its length, solid at the leading end and
    dithered out behind."""
    fx, fy = fist_centre(cell)
    h, w = cell.shape[:2]
    out = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.uint8)
    out[pad:pad + h, pad:pad + w] = cell
    px, py = fx + pad, fy + pad
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    H, W = out.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    X, Y = xx + 0.5 - px, yy + 0.5 - py
    u, v = c * X + s * Y, -s * X + c * Y
    g0, g1 = GRIP
    tip = length + 3.0
    bl = tip - g1                                       # the blade's own length, from the grip's end
    ub = u - g1
    belly = 0.78 * bl
    wd = np.where(ub < belly, 2.2 + 2.0 * ub / belly, np.maximum(0.0, 4.2 * (bl - ub) / (bl - belly)))
    sp = -1.0 + 0.0008 * ub * ub
    blade = (ub >= 0) & (ub <= bl) & (v >= sp) & (v <= sp + wd)
    grip = (u >= g0 + 1.2) & (u < g1) & (v >= -1.0) & (v <= 1.0)
    knob = (u >= g0) & (u < g0 + 1.2) & (v >= -1.4) & (v <= 1.4)
    handle = grip | knob
    mine = out[..., 3] > 0
    if smear:
        # three thin streaks along the blade's path, one pixel each (round the outer half of the blade), stopping a
        # clear gap short of the blade and short of its tip's radius, solid near the blade and dotted out behind:
        # a solid smear joined to the tip curled up off it and read as a bent blade (Dec 27 2026)
        a0, a1 = smear
        r, a = np.hypot(X, Y), np.degrees(np.arctan2(Y, X))
        t = (a - a0) / (a1 - a0)
        arc = np.zeros_like(mine)
        for k, f in enumerate((0.58, 0.74, 0.9)):
            on = (np.abs(r - f * tip) < 0.5) & (t >= 0.15 + 0.12 * (2 - k)) & (t <= 1)
            arc |= on & ((t > 0.62) | ((xx + yy) % 2 == 0))
        arc &= ~mine
        out[arc] = (*BLADE_C['smear_in'], 255)
    tool = blade | handle
    edge = blade & (v > sp + wd - 1.0)
    spine = blade & ~edge & (v < sp + 0.9) & (ub > 3)
    lit = handle & (v < 0.0)
    for m, col in ((blade, 'steel'), (spine, 'spine'), (edge, 'edge'), (handle, 'grip'), (lit, 'grip_lit')):
        out[m & ~mine] = (*BLADE_C[col], 255)
    ring = np.zeros_like(tool)
    ring[1:] |= tool[:-1]
    ring[:-1] |= tool[1:]
    ring[:, 1:] |= tool[:, :-1]
    ring[:, :-1] |= tool[:, 1:]
    out[ring & ~tool & ~mine] = (*BLADE_C['ink'], 255)
    return out


def lean_body(cell, dx, dy, waist=38, arm=(62, 52)):
    """Her upper body bent into the stroke: every pixel above `waist`, and her arms and fist (right of arm[0], above
    arm[1]), moved `dx` right and `dy` down as one whole-pixel block over her hips; the hips stay, so the seat of her
    trousers stands back of the shirt as a bent figure's does."""
    h, w = cell.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    sel = ((yy < waist) | ((yy < arm[1]) & (xx >= arm[0]))) & (cell[..., 3] > 0)
    out = np.array(cell, copy=True)
    out[sel] = 0
    ys, xs = np.nonzero(sel)
    out[ys + dy, xs + dx] = cell[ys, xs]
    return out


# the strike first drew the blade from her upright fist, and its tip stopped seven game pixels over the tops' leaves:
# her stand spot is the floor's edge there (rule 16: the tops are cut out of the floor), so she reaches instead: on
# the smear she is a pixel lower and leaning one, on the strike two lower and leaning three right and four down, the
# blade at 66 degrees, its tip in the leaves' top row (build_adventure.py LANE_TIP). Dec 27 2026: she ends on her own
# drawn machete too (`nell_chop_low_recover_r`, the smear's body, the blade lifted out of the tops at 24 degrees), not
# chop_down's painted blade, whose shape and grip differ from the drawn one: 8, 66, 24, every frame the same tool.
CHOP_KNEE = 56   # chop_down's knees (rows above give; its 84 rows from the crown)
_bare = bare_grip(POSE_CROPS['chop_down'])             # her own drawn machete off, grip and all, before she moves
for nm, cell in (('chop_low_smear', draw_machete(lean_body(drop_body(_bare, 1, CHOP_KNEE), 1, 2), 8,
                                                 smear=(-100, -10))),
                 ('chop_low', draw_machete(lean_body(drop_body(_bare, 2, CHOP_KNEE), 3, 4), 66,
                                           length=29)),
                 ('chop_low_recover', draw_machete(lean_body(drop_body(_bare, 1, CHOP_KNEE), 1, 2), 24))):
    # cut back to chop_down's own frame (106x84), so her boots stand on the same pixels on every frame of the swing
    # (S.cells re-centres on the content and moved her two pixels on the strike)
    ph, pw = POSE_CROPS['chop_down'].shape[:2]
    cc = cell[BLADE_PAD:BLADE_PAD + ph, BLADE_PAD:BLADE_PAD + pw]
    save([cc], f'nell_{nm}_r', frame_rate=0)
    POSES[nm] = {'frame_width': pw, 'frame_height': ph}


def wave_arm(cell, d):
    """The reach_high cell with its raised forearm swung `d` whole pixels at the hand (round 13, the Director: the
    old shear leaned only the rows above her hair, a pixel or two). The arm is the rightmost run in each row that
    stands apart from the head; every row of it from the hand down to the shoulder (the last row it stands apart)
    shifts round(d * share), the share 1 at the hand and 0 at the shoulder, so it swings from the shoulder in whole
    pixels, nothing resampled. Rows where it meets the body don't move."""
    al = cell[..., 3] > 0
    arm = []                                       # (y, x0, x1): the arm's own run in each row, top down
    for y, r in enumerate(al):
        xs = np.nonzero(r)[0]
        if not len(xs):
            if arm:
                break
            continue
        gaps = np.nonzero(np.diff(xs) > 1)[0]
        if not len(gaps) and xs[-1] - xs[0] > 10:
            break                                  # the arm has joined the shoulder (a run wider than an arm)
        x0 = xs[gaps[-1] + 1] if len(gaps) else xs[0]
        arm.append((y, x0, xs[-1] + 1))
    pad = abs(d) + 1
    out = np.pad(cell, ((0, 0), (pad, pad), (0, 0)))
    top, bot = arm[0][0], arm[-1][0]
    for y, x0, x1 in arm:
        k = round(d * (bot - y) / max(1, bot - top))
        run = out[y, x0 + pad:x1 + pad].copy()
        out[y, x0 + pad:x1 + pad] = 0
        out[y, x0 + pad + k:x1 + pad + k] = run
    return out


# the finale's wave (round 12, Film Director; round 13: a real wave): a hero set played where she stands as the
# boatman calls, her arm up (reach_high) swinging four pixels either side at the hand, at 6 fps, twice over and
# back to the middle, feet on one point, facing the river (right)
wave, WW, WH = S.cells([wave_arm(POSE_CELLS['reach_high'], d) for d in (-4, 0, 4)], anchor='feet', pad=1)
WAVE_ORDER = [1, 2, 1, 0, 1, 2, 1, 0, 1]           # middle, right, middle, left ... twice, ending in the middle
save([[wave[i] for i in WAVE_ORDER]], 'nell_wave', frame_rate=6, loop=False, directions=['right'])
POSES['wave'] = {'frame_width': WW, 'frame_height': WH}


# ── the faint: a hero sprite set played where she stands (play_pose sprite_set; the collapses and the deaths that drop
# her). Read at the step that makes the swaying first frame her standing height less a little (her knees give). Every
# frame stands on one point: her boots in the first, where her knees land in the kneeling ones (a little ahead of the
# boots' heels), and her hips lying down (the body spreads both ways from the spot she stood on).
cl_rgb, cl = figures('sprites/raw/nell_collapse.png')
cl = sorted(cl, key=lambda p: p[0][1].start)
assert len(cl) == 4, len(cl)
k_cl = h(cl[0]) / (HERO_H - 2)
fall = [read(cl_rgb, p, k_cl) for p in cl]


def ground_x(cell, frac):
    """x at `frac` of the way along the figure's lowest sixth (its contact with the ground)."""
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    xs = np.nonzero(al[ys[-1] - max(1, (ys[-1] - ys[0]) // 6) + 1:].any(0))[0]
    return xs[0] + frac * (xs[-1] - xs[0]), ys[-1] + 1


fall_cells, FW, FH, (fax, _) = S.align(fall, [ground_x(fall[0], 0.5), ground_x(fall[1], 0.62),
                                               ground_x(fall[2], 0.55), ground_x(fall[3], 0.42)], pad=1)
half = int(np.ceil(max(fax, FW - fax)))                 # the engine draws a set's frame with her spot at its bottom centre
fall_cells = [np.pad(c, ((0, 0), (half - int(round(fax)), half - (FW - int(round(fax)))), (0, 0))) for c in fall_cells]
FW = fall_cells[0].shape[1]
# align() pads below as well as above: drop that row, so her boots, knees and hips touch the frame's bottom (her spot)
# as her idle and walk frames do (a pixel's hop up as the faint began, and a body lying a pixel above the ground)
assert not any(c[-1, :, 3].any() for c in fall_cells)
fall_cells = [c[:-1] for c in fall_cells]
FH -= 1
save([fall_cells], 'nell_collapse', frame_rate=3, loop=False, directions=['right'])
POSES['collapse'] = {'frame_width': FW, 'frame_height': FH}


# ── waking by the wreck (owner, Dec 17 2026: she used to pop in standing mid-frame): the game opens on her sitting
# against the Cub, propped on one arm (the poses sheet's unused `sit`), and when her opening lines are done she gets up
# onto her knees and stands swaying, a hand to her head (the faint's first two frames, played backwards). Two hero sprite
# sets on the same aligned frames, so the seated still and the get-up's first frame are the same picture: `nell_sit`
# (held while she talks) and `nell_getup` (sit, kneel, sway). Every frame stands on her spot: the seat of her trousers
# sitting, her knees kneeling, her boots standing.
def seat_x(cell):
    """Where she sits: the middle of her lowest rows between the hand that props her (left) and her knees (right)."""
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    band = al[ys[-1] - max(1, (ys[-1] - ys[0]) // 5) + 1:]
    xs = np.nonzero(band.any(0))[0]
    return xs[0] + SEAT_FRAC * (xs[-1] - xs[0]), ys[-1] + 1


SEAT_FRAC = 0.36
up = [POSE_CELLS['sit'], fall[1], fall[0]]
up_cells, UW, UH, (uax, _) = S.align(up, [seat_x(up[0]), ground_x(up[1], 0.62), ground_x(up[2], 0.5)], pad=1)
half = int(np.ceil(max(uax, UW - uax)))
up_cells = [np.pad(c, ((0, 0), (half - int(round(uax)), half - (UW - int(round(uax)))), (0, 0))) for c in up_cells]
UW = up_cells[0].shape[1]
assert not any(c[-1, :, 3].any() for c in up_cells)
up_cells = [c[:-1] for c in up_cells]               # on the ground, as the faint above
UH -= 1
save([[up_cells[0]]], 'nell_sit', frame_rate=0, directions=['right'])
save([up_cells], 'nell_getup', frame_rate=2.5, loop=False, directions=['right'])
POSES['sit'] = POSES['getup'] = {'frame_width': UW, 'frame_height': UH}
# round 18 (the owner: her first lines, sitting propped under the wing, are the first impression and her mouth didn't
# move): a mouth drawn by code on the seated face, three-quarter to the right, measured at 24x on the sheet: the closed
# line is the cheek row under the nose (y 45), two pixels wide under the eye (x 47-48), opening one or two pixels into
# the chin; the lips' own browns from the face (the darkest near it is the hair's outline, too black for a mouth). The
# get-up's first frame is the same picture, so it talks there too (its other frames turn the face away: no patch).
SIT_MOUTH = (48, 45)
from advkit.sprites import drawn_mouth_overlay as _dmo
_dmo('sprites/nell_sit.png', UW, UH, 1, [SIT_MOUTH], width=2, shapes=3, colours=((96, 30, 18), (176, 92, 66)),
     out='sprites/nell_sit_mouth.png')
_dmo('sprites/nell_getup.png', UW, UH, 3, [SIT_MOUTH, None, None], width=2, shapes=3,
     colours=((96, 30, 18), (176, 92, 66)), out='sprites/nell_getup_mouth.png')
# her shadow as a picture for the intro's last scene (intro sprites draw no shadow; the game draws hers from
# character.shadow: 50 x 9 units, rgba(18,24,14,0.7) at 0.7), so it doesn't appear under her at the cut
yy, xx = np.mgrid[0:9, 0:50]
d = ((xx - 24.5) / 25.0) ** 2 + ((yy - 4.0) / 4.5) ** 2
sh = np.zeros((9, 50, 4), np.uint8)
sh[..., :3] = (18, 24, 14)
sh[..., 3] = (np.clip(1.0 - d, 0, 1) ** 0.6 * 0.49 * 255).astype(np.uint8)
Image.fromarray(sh).save('sprites/nell_shadow.png')


# ── the torch in her hand: one picture cut from the torch pose, worn on the idle, walk and talk sets' `hand` points ───
# (a wearable, ADVENTURE_SCHEMA → Wearables; build_adventure.py gives the torch item `wearable` with `auto_equip`). Round
# 2's panel: she talked about the flame in the cave and at the river with nothing in her hands.
def skin(cell):
    rgb = cell[..., :3].astype(int); a = cell[..., 3] > 0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return a & (r > 120) & (r - g >= 45) & (r - g <= 110) & (g - b > 5) & (g > 60)


def hand_point(cell, pick):
    """The grip of one hand: the skin blobs between the belt and the thighs; `pick` chooses one (her right hand).
    Round 18 (the owner: "the torch needs to be in her hand ... superimposed onto her wrist"): the point is the fist,
    the middle of the blob's lowest four rows, not the blob's middle (which, with the forearm in it, was the wrist)."""
    H = cell.shape[0]
    sk = skin(cell)
    sk[: int(H * 0.40)] = False
    sk[int(H * 0.66):] = False
    lab, n = ndimage.label(sk)
    blobs = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) >= 3:
            low = ys >= ys.max() - 3
            blobs.append((float(xs.mean()), float(ys.mean()), float(lum(cell[ys, xs, :3].astype(float)).mean()), len(xs),
                          float(xs[low].mean()), float(ys[low].mean())))
    assert blobs, 'no hand found'
    *_, x, y = pick([b for b in blobs])
    return [round(x, 1), round(y + 0.5, 1)]


RIGHT_HAND = {'down': lambda bs: min(bs, key=lambda b: b[0]),           # her right hand is on our left
              'up': lambda bs: max(bs, key=lambda b: b[0]),             # from behind, on our right
              'right': lambda bs: max(bs, key=lambda b: b[2] * b[3])}   # side-on: the near (lit) hand


def hand_points(rows, directions):
    return [[hand_point(c, RIGHT_HAND[d]) for c in row] for row, d in zip(rows, directions)]


torch_pose = np.asarray(Image.open('sprites/nell_torch_r.png').convert('RGBA')).copy()
tw = torch_pose.shape[1]
x_cut = int(tw * 0.78)                                     # the torch and her fist: the cell's right fifth
part = torch_pose[:, x_cut:].copy()
prgb = part[..., :3].astype(int)
warm = (part[..., 3] > 0) & (prgb[..., 0] > 180) & (prgb[..., 0] - prgb[..., 2] > 80)
lab, n = ndimage.label(ndimage.binary_closing(warm, iterations=1))
flame_id = min(range(1, n + 1), key=lambda i: np.nonzero(lab == i)[0].min())    # the topmost warm blob
flame_bottom = int(np.nonzero(lab == flame_id)[0].max())
fist = skin(part)
fist[: flame_bottom + 2] = False                           # her fist on the stick, under the flame: the grip
gy, gx = np.nonzero(fist)
part[fist] = 0
below = part[flame_bottom + 1: flame_bottom + 6, :, 3] > 0
stick_x = float(np.median(np.nonzero(below)[1]))           # the stick's column under the flame
xs_ = np.arange(part.shape[1])
part[flame_bottom + 1:, np.abs(xs_ - stick_x) > 1.5] = 0   # under the flame: the stick alone (no sleeve, no fingers)
part[int(gy.max()) + 3:] = 0                               # and nothing below her fist
rows_ = np.nonzero((part[..., 3] > 0).any(1))[0]
cols_ = np.nonzero((part[..., 3] > 0).any(0))[0]
torch = defringe(part[rows_[0]:rows_[-1] + 1, cols_[0]:cols_[-1] + 1])
TORCH_PIVOT = [round(stick_x - float(cols_[0]) + 0.5, 1), round(float(gy.mean()) - float(rows_[0]) + 0.5, 1)]


def held_torch(lean_deg, length=15, tail=3, gap=2):
    """The torch as she holds it with her arm down (round 18, the owner: "the torch needs to be in her hand"; it stood
    straight up from her fist over her forearm): the shaft runs out of the fist at `lean_deg` from upright (negative
    leans to our left), whole pixels, in the stick's own two colours, `tail` pixels showing below the fist; the shaft is
    cut `gap` pixels either side of the grip so her own fist is drawn round it (the fingers closed on it); the flame is
    the pose's own, upright, its foot on the shaft's tip. Returns (picture, pivot): the pivot is the grip."""
    fl = torch[: flame_bottom - rows_[0] + 1].copy()              # the flame rows of the upright cut
    fa = fl[..., 3] > 0
    fcols = np.nonzero(fa.any(0))[0]
    # the shaft in two browns of resinous pine (the pose's own stick is near-black with a pink glint, which read as
    # skin once it left her fist)
    c_dark, c_lit = (52, 30, 20), (118, 76, 44)
    a = np.radians(lean_deg)
    ux, uy = np.sin(a), -np.cos(a)                            # up the shaft
    W = H = 2 * (length + tail + fl.shape[0] + fl.shape[1]) + 8
    can = np.zeros((H, W, 4), np.uint8)
    gx0, gy0 = W // 2, H // 2
    for t in np.arange(-tail, length + 0.01, 0.25):
        if abs(t) <= gap:
            continue
        x, y = int(round(gx0 + ux * t)), int(round(gy0 + uy * t))
        can[y, x, :3], can[y, x, 3] = c_dark, 255
        xs2 = x + (1 if ux <= 0 else -1) if abs(ux) < 0.7 else x
        ys2 = y if abs(ux) < 0.7 else y + 1
        if not can[ys2, xs2, 3]:
            can[ys2, xs2, :3], can[ys2, xs2, 3] = c_lit, 255
    tx, ty = int(round(gx0 + ux * length)), int(round(gy0 + uy * length))
    fx = tx - int(round((fcols[0] + fcols[-1]) / 2))
    fy = ty - fl.shape[0] + 2                                   # its foot over the shaft's tip
    sub = can[fy:fy + fl.shape[0], fx:fx + fl.shape[1]]
    sub[fa] = fl[fa]
    rr = np.nonzero((can[..., 3] > 0).any(1))[0]
    cc = np.nonzero((can[..., 3] > 0).any(0))[0]
    pic = can[rr[0]:rr[-1] + 1, cc[0]:cc[-1] + 1]
    return pic, [round(gx0 - float(cc[0]) + 0.5, 1), round(gy0 - float(rr[0]) + 0.5, 1)]


# facing us her right hand is on our left: the torch leans out to our left, clear of her arm; side-on it leans forward
# (drawn facing right; the engine mirrors it for left); from behind her right hand is on our right (the front one
# mirrored)
front_t, front_p = held_torch(-32)
side_t, side_p = held_torch(18)     # round 19: held up ahead of her in the near fist (the carry sets below)
back_t = front_t[:, ::-1].copy()
back_p = [round(front_t.shape[1] - front_p[0], 1), front_p[1]]
Image.fromarray(front_t).save('sprites/torch_held.png')        # in frame pixels: the engine scales it with her
Image.fromarray(side_t).save('sprites/torch_held_side.png')
Image.fromarray(back_t).save('sprites/torch_held_back.png')
# polish round 3 (the Polish Lead: the lit torch blinked out of her hand as she knelt at the snake and never came
# back): the torch stuck upright in the gravel beside her for the bite, the same stick and flame, its whole shaft
# (no grip gap, no tail), leaning a little back; its foot is the picture's bottom row (a prop's bottom-centre)
planted_t, _ = held_torch(-12, length=17, tail=0, gap=-1)
S.save_sheet([planted_t], 'sprites/torch_planted.png', scale=SCALE)
TORCH = {'frame_width': int(front_t.shape[1]), 'frame_height': int(front_t.shape[0]), 'pivot': front_p,
         'side': {'sprite_file': 'sprites/torch_held_side.png', 'frame_width': int(side_t.shape[1]),
                  'frame_height': int(side_t.shape[0]), 'pivot': side_p},
         'back': {'sprite_file': 'sprites/torch_held_back.png', 'frame_width': int(back_t.shape[1]),
                  'frame_height': int(back_t.shape[0]), 'pivot': back_p}}
HANDS = {'nell_idle': hand_points(idle, ['down', 'right', 'up']), 'nell_walk': hand_points(walk, ['right', 'down', 'up']),
         'nell_talk': hand_points(talk, ['down'])}


# round 19 (the panel: side-on the flame sat over her torso, the stick across her hips to the far hand, because the
# grip followed whichever fist swung): while she carries the torch she is drawn from her own carry sets
# (`nell_idle_torch`, `nell_walk_torch`; the torch's wearable `sprite_sets`). They hold the side row only (facing us or
# away she is drawn from her idle and walk); side-on, her upper body is the side idle frame's with the near forearm brought up level
# and forward, the fist ahead of her belt (the torch stands out of it, held up ahead), over each walk frame's own legs,
# moved with the frame's bob and lean. The near forearm is cleared off her hip first: each cleared pixel is the
# trousers or shirt mirrored about the arm's front edge, the back outline drawn again. Whole game pixels.
INK = np.array([24, 20, 30, 255], np.uint8)


def clear_near_hand(f, rows, xmax):
    sk = skin(f)
    keep = np.zeros_like(sk); keep[rows[0]:rows[1], 5:xmax] = True
    arm = ndimage.binary_dilation(sk & keep, structure=np.ones((3, 3))) & keep
    for y in range(*rows):
        xs = np.nonzero(arm[y])[0]
        if not len(xs):
            continue
        x0, x1 = int(xs.min()), int(xs.max())
        for x in range(x0, x1 + 1):
            src = min(x1 + 1 + (x1 - x), f.shape[1] - 1)
            f[y, x] = f[y, src] if f[y, src, 3] and not arm[y, src] else 0
        xs = np.nonzero(f[y, :, 3])[0]
        if len(xs) and xs.min() >= x0 - 1:
            f[y, xs.min()] = INK
    return f


def carry_upper(f):
    """The side idle frame with the near forearm level and forward: (picture, fist point)."""
    f = clear_near_hand(f.copy(), (37, 56), 27)
    lit, mid, dk = (np.array(c + (255,), np.uint8) for c in ((232, 150, 110), (206, 120, 88), (150, 78, 60)))
    ex, fy, fx = 20, 38, 31                       # the elbow under the rolled cuff, the forearm's row, the fist
    for x in range(ex, fx):
        f[fy - 1, x], f[fy, x], f[fy + 1, x], f[fy + 2, x] = INK, lit, mid, INK
    for y in range(fy - 2, fy + 4):
        for x in range(fx, fx + 4):
            f[y, x] = INK if (y in (fy - 2, fy + 3) or x == fx + 3) else (lit if y <= fy else mid)
    f[fy + 2, fx] = dk
    return f, (fx + 1.5, fy + 0.5)


def first_row(f):
    return int(np.nonzero((f[..., 3] > 0).any(1))[0][0])


def mid_x(f, y):
    xs = np.nonzero(f[y, :, 3])[0]
    return (xs.min() + xs.max()) / 2


CARRY_CUT = 55                                    # the idle's carry torso down to here, the walk's legs below


def shift(a, dy, dx):
    """`a` moved dy rows down and dx columns right, emptied where it came from. Round 29 (the panel: a dark bar
    floated over her head on every torch walk): np.roll wrapped the idle's boot soles round to the top of the frames
    that bob down (frames 0 and 2), a 13-pixel line above her hair."""
    o = np.zeros_like(a)
    h, w = a.shape[:2]
    o[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h - max(dy, 0), max(-dx, 0):w - max(dx, 0)]
    return o


def carry_frame(f, upper, fist, ref):
    dy = first_row(f) - first_row(ref)
    dx = int(round(mid_x(f, 30) - mid_x(ref, 30)))
    up = shift(upper, dy, dx)
    o = clear_near_hand(f.copy(), (CARRY_CUT + dy, f.shape[0]), 27 + dx)
    o[:CARRY_CUT + dy] = up[:CARRY_CUT + dy]
    return o, [round(fist[0] + dx, 1), round(fist[1] + dy, 1)]


carry_idle, carry_walk = [], []
for c in idle[1]:
    up_, fist_ = carry_upper(c)
    carry_idle.append((up_, [round(fist_[0], 1), round(fist_[1], 1)]))
up_, fist_ = carry_upper(idle[1][0])
carry_walk = [carry_frame(c, up_, fist_, idle[1][0]) for c in walk[0]]
# only the side row: facing us or away the engine draws her plain idle and walk (a carry set covers just the
# `directions` it has), so the package carries no copy of those rows
save([[p for p, _ in carry_idle]], 'nell_idle_torch', frame_rate=2, directions=['right'])
save([[p for p, _ in carry_walk]], 'nell_walk_torch', frame_rate=0, directions=['right'])
HANDS['nell_idle_torch'] = [[pt for _, pt in carry_idle]]
HANDS['nell_walk_torch'] = [[pt for _, pt in carry_walk]]

# ── Don Tito ────────────────────────────────────────────────────────────────────────────────────────────────────
tt_rgb, tt_mask = key_gradient('sprites/raw/tito.png')
# the four seated frames share a plank: cut the sheet at the gaps between his feet (columns with little figure)
tt = sorted(S.components(tt_mask, 3000), key=lambda p: p[0][1].start)
assert len(tt) == 2, len(tt)                 # the four seated frames joined by the plank, and the portrait
(sl_s, own_s), portrait = tt
# the plank: rows where the figure runs nearly the whole joined width. Without them the four figures fall apart at
# the columns between them; each keeps the plank only under its own body (it reads as the platform's edge)
rows = own_s.sum(1) > 0.8 * own_s.shape[1]
body = own_s.copy(); body[rows] = False
pieces = S.components(body, 1500)              # torsos above the plank, legs below it
plank_top = int(np.nonzero(rows)[0][0])
torsos = [p for p in pieces if p[0][0].start < plank_top]
while len(torsos) < 4:                        # two that touch (an elbow on the next man's rope coil): grow each
    wide = max(torsos, key=lambda p: p[0][1].stop - p[0][1].start)   # from its own hat, pixel by pixel inside
    torsos.remove(wide)                                               # the shape, so a pixel joins the nearer man
    m = np.zeros_like(own_s); m[wide[0]] = wide[1]
    hats, _ = ndimage.label(m & (np.arange(m.shape[0])[:, None] < wide[0][0].start + 40))
    sizes = ndimage.sum(hats > 0, hats, range(1, hats.max() + 1))
    keep = np.argsort(sizes)[-2:] + 1                                 # the two hats (not a pointing finger)
    lab = np.where(np.isin(hats, keep), np.searchsorted(np.sort(keep), hats) + 1, 0)
    while True:
        grown = ndimage.grey_dilation(lab, size=3) * (m & (lab == 0))
        if not grown.any(): break
        lab = np.where(lab == 0, grown, lab)
    for i in range(1, lab.max() + 1):
        torsos += S.components(lab == i, 1500)
legs = [p for p in pieces if p[0][0].start >= plank_top]
assert len(torsos) == 4, (len(torsos), len(legs))
cx = lambda p: (p[0][1].start + p[0][1].stop) / 2
plank = np.zeros_like(own_s); plank[rows] = own_s[rows]
seated = []
for t in sorted(torsos, key=cx):
    sub = np.zeros_like(own_s)
    sub[t[0]] |= t[1]
    for l in legs:                            # each pair of legs goes with the torso above it
        if min(torsos, key=lambda q: abs(cx(q) - cx(l))) is t:
            sub[l[0]] |= l[1]
    xs = np.nonzero(sub.any(0))[0]
    sub[:, xs[0]:xs[-1] + 1] |= plank[:, xs[0]:xs[-1] + 1]
    filled = ndimage.binary_fill_holes(sub)
    holes, nh = ndimage.label(filled & ~sub)
    for j in range(1, nh + 1):               # only small holes are filled (a big one is blue between arm and plank)
        if (holes == j).sum() > 150: filled[holes == j] = False
    seated.append((sl_s, filled))
TITO_H = 60                                  # sitting, hat to heel: a seated man about 2/3 of standing height
tito_cells = []
for sl, own in seated[:4]:
    crop = S.rgba(tt_rgb, sl, own)
    hh = np.nonzero((own).any(1))[0]
    k = (hh[-1] - hh[0] + 1) / TITO_H
    g = P.grid_of(tt_rgb.astype(np.uint8), k)
    tito_cells.append(fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start)))))


# round 20 (the panel: blank white eyes, "googly" on the look frame): each eye white in his face gets a pupil, one dark
# pixel, on the side toward his nose (the whites are the small pale blobs in the band under the hat's brim)
def pupils(cell):
    out = cell.copy()
    rgb = out[..., :3].astype(int)
    al = out[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    band = np.zeros_like(al)
    band[ys[0] + int((ys[-1] - ys[0]) * 0.12): ys[0] + int((ys[-1] - ys[0]) * 0.28)] = True
    white = al & band & (rgb.sum(2) > 520) & (rgb[..., 2] > 150)
    lab, n = ndimage.label(white)
    blobs = [np.argwhere(lab == i) for i in range(1, n + 1)]
    blobs = [b for b in blobs if 1 <= len(b) <= 6]
    if len(blobs) >= 2:
        nose = np.mean([b[:, 1].mean() for b in blobs])
        for b in blobs:
            y, x = min(map(tuple, b), key=lambda p: abs(p[1] - nose))
            out[y, x, :3] = (38, 26, 22)
    return out


tito_cells = [pupils(c) for c in tito_cells]
tc, TW, TH = S.cells(tito_cells, anchor='feet', pad=1)
# his third frame (talking) came out touching the next man's rope coil, so his mouth is drawn on the first, under the
# grey moustache, like Nell's


def rope_coil(cell, cx=15.5, cy=31.0, rx=5.4, ry=7.2):
    """round 21 (the panel: his Look says "a coil of rope over his shoulder", voiced, and none was drawn): a coil of
    rope hung from the strap on his right shoulder at his side, drawn on his frame pixel by pixel. Round 22 (the
    panel: it read as a disc): an open ring with his shirt showing through the middle, two turns (a thin dark line
    between them), the lay of the rope as lit twists along its top, a gap low on the far side where the loose end
    hangs out and down."""
    out = cell.copy()
    h, w = out.shape[:2]
    hi, light, mid, dark, ink = (226, 200, 146), (190, 158, 100), (150, 118, 70), (108, 80, 46), (52, 36, 22)
    gap = (0.55, 1.15)                                   # radians: the open stretch, low on his far side
    for y in range(h):
        for x in range(w):
            r = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
            ang = math.atan2(y + 0.5 - cy, x + 0.5 - cx)
            if gap[0] < ang < gap[1] and r <= 1.38:
                continue
            if 0.58 <= r <= 1.0:
                c = light if -2.4 < ang < -0.6 else dark if 0.6 < ang < 2.4 else mid
                if 0.76 <= r < 0.84:
                    c = ink                              # between the two turns
                elif (x + y) % 3 == 0:                   # the lay of the rope: a lit twist on the top, dark below
                    c = hi if c == light else dark
                out[y, x] = (*c, 255)
            elif 1.0 < r <= 1.38 or 0.42 <= r < 0.58:
                out[y, x] = (*ink, 255)
    # the loose end out of the gap, hanging two pixels wide down his side
    ex = int(round(cx + rx * math.cos(0.85)))
    ey = int(round(cy + ry * math.sin(0.85)))
    for k in range(5):
        for dx, c in ((-1, ink), (0, mid if k % 2 else light), (1, dark), (2, ink)):
            if 0 <= ey + k < h and 0 <= ex + dx < w:
                out[ey + k, ex + dx] = (*c, 255)
    if 0 <= ey + 5 < h:
        out[ey + 5, ex - 1:ex + 3] = (*ink, 255)
    return out


tc = [rope_coil(c) for c in tc]
save([tc[0], tc[0], tc[0], tc[1]], 'tito', frame_rate=1)
sl, own = portrait
pk = (sl[0].stop - sl[0].start) / 66
pc = read(tt_rgb, portrait, pk)
os.makedirs('portraits', exist_ok=True)
Image.fromarray(np.repeat(np.repeat(pc, 3, 0), 3, 1), 'RGBA').save('portraits/tito.png')

# ── the capuchin ────────────────────────────────────────────────────────────────────────────────────────────────
cp_rgb, cp = figures('sprites/raw/capuchin.png', 2500, gradient=True, group=4)
assert len(cp) == 6, len(cp)
CAP_H = 24
cap = []
for p in cp:
    al = p[1]
    hh = np.nonzero(al.any(1))[0]
    cap.append(read(cp_rgb, p, (hh[-1] - hh[0] + 1) / CAP_H))
cc, CW, CH = S.cells(cap, anchor='feet', pad=1)


# round 19 (the panel: his tail still curled up in the air and never touched the log): Gemini's tail (a question mark
# standing up behind him) is cleared, and a tail drawn in whole pixels from his rump down over the branch's near face
# and round under it, its tip hooked back beneath: TAIL_PAD rows under his feet (the branch is about ten game pixels
# thick where he sits; build_adventure.py moves his foot down by the same, CAP_TAIL_DY). Every capuchin sheet and
# reaction is drawn from these cells; the swing (capuchin_hang) from the bare ones, its tail drawn from the same hook.
TAIL_PAD = 6
TAIL_INK, TAIL_LIT = (16, 15, 28), (58, 50, 66)
# (x, y) on the 40-wide cell, rows past 24 under his feet: out of the rump, down the branch's face, the tip under it
TAIL_PATH = [(24, 21), (25, 22), (26, 23), (27, 24), (27, 25), (27, 26), (27, 27), (26, 28), (25, 29), (24, 29)]
TAIL_HOOK = TAIL_PATH[3:]                              # the part that lies on the branch: it never moves


def bare(cell):
    out = cell.copy()
    out[:23, 25:] = 0                                   # the old tail: everything right of his back
    return out


def with_tail(cell, path=TAIL_PATH):
    out = np.zeros((cell.shape[0] + TAIL_PAD,) + cell.shape[1:], np.uint8)
    out[:cell.shape[0]] = bare(cell)
    for i, (x, y) in enumerate(path):
        out[y, x] = (*TAIL_INK, 255)
        if 0 < i < len(path) - 1 and y >= 23:          # two pixels thick where it lies on the bark, lit on its edge
            out[y, x + 1] = (*(TAIL_LIT if y < 28 else TAIL_INK), 255)
    return out


cc_bare = [bare(c) for c in cc]
cc = [with_tail(c) for c in cc]
CH += TAIL_PAD
save([cc[0], cc[0], cc[0], cc[0], cc[0], cc[5]], 'capuchin', frame_rate=2)       # with the mirror, now and then a look
save([cc[3], cc[3], cc[4], cc[3]], 'capuchin_eat', frame_rate=2)
# the snatch's begging frames (cc[1], cc[2]) are drawn into capuchin_hang below (round 18; capuchin_beg retired)


# round 18 (the owner: "have his little tail stay hooked to the log. Otherwise it looks like we're just dragging him
# over"): the snatch drawn as one sheet: he swings down off the branch to her fist on his tail, its tip hooked where
# it rests on the branch on every frame, the tail drawn from there to his own curl (a sagging line, whole pixels), the
# body only as far down as the tail reaches, a beat at her hand (the open-mouthed frame: the grab), then he springs
# back up along it and sits; mirrored to reach right (she stands right of him). The canvas's foot is his lowest reach
HANG_DX, HANG_DY = 8, 31   # the reach in sheet pixels: (16, 62) on the stage, about (17, 82) in 960x720 (y at 0.75)
HANG_KS = [0.25, 0.5, 0.75, 1, 1, 1, 1, 0.8, 0.55, 0.3, 0.1, 0, 0, 0, 0, 0]
HANG_GRAB = (4, 5, 6)                                 # the frames on the open-mouthed cell, at her fist


def capuchin_hang(cells, ks, grab):
    a, b = cells[0][:, ::-1], cells[1][:, ::-1]
    h, w = a.shape[:2]
    tip_col = np.array((*TAIL_INK, 255), np.uint8)
    # round 19: the tail hooked round the branch under his seat (TAIL_HOOK, mirrored with him), on every frame; from
    # the hook's top it runs to his rump on the moved body
    hook = [(w - 1 - x, y) for x, y in TAIL_HOOK]
    (tx, ty), (rx, ry) = hook[0], (w - 1 - TAIL_PATH[0][0], TAIL_PATH[0][1])
    out = []
    for i, k in enumerate(ks):
        cv = np.zeros((h + HANG_DY, w + HANG_DX, 4), np.uint8)
        ox, oy = round(HANG_DX * k), round(HANG_DY * k)
        cell = b if i in grab else a
        for x, y in hook:
            cv[y, x] = tip_col
            cv[y, x - 1] = (*TAIL_LIT, 255) if 23 <= y < 28 else tip_col
        ex, ey = rx + ox, ry + oy                      # his rump, where the tail leaves him
        n = max(abs(ex - tx), abs(ey - ty), 1)
        for j in range(n + 1):
            t = j / n
            x = tx + (ex - tx) * t - (round(2 * np.sin(np.pi * t)) if oy > 6 else 0)
            cv[int(round(ty + (ey - ty) * t)), int(round(x))] = tip_col
        body = np.zeros_like(cv)
        body[oy:oy + h, ox:ox + w] = cell
        on = body[..., 3] > 0
        cv[on] = body[on]
        out.append(cv)
    return out


save(capuchin_hang([cc_bare[1], cc_bare[2]], HANG_KS, HANG_GRAB), 'capuchin_hang', frame_rate=10, loop=False)

# ── the launch ──────────────────────────────────────────────────────────────────────────────────────────────────
ln_rgb, ln = figures('sprites/raw/launch.png', 6000, gradient=True, group=6)
assert len(ln) == 3, len(ln)
LAUNCH_W = 96
lc = [read(ln_rgb, p, (p[0][1].stop - p[0][1].start) / LAUNCH_W) for p in ln]
lcc, LW, LH = S.cells(lc, anchor='feet', pad=1)
# polish round 7 (the Polish Lead: the hull ended in a flat dark edge on the brown river, pasted on as it idled): the
# hull sits IN the water, its two lowest rows the river's own browns (sampled from river.webp beside the hull) under a
# broken pale ripple, on one level line across the hull (the bow and stern curve up out of it). Whole game pixels.
RIVER_WATER = ((139, 110, 65), (120, 94, 55))
RIVER_RIPPLE = (184, 154, 104)


def waterline(cell, rows=3, reach=3):
    """The hull's lowest `rows` rows in the river's browns, the top one a broken pale ripple that runs `reach` pixels
    past the hull at either end (into the frame's clear margin)."""
    out = np.array(cell, copy=True)
    op = out[..., 3] > 0
    bottom = int(np.nonzero(op.any(1))[0].max())
    y0 = bottom - rows + 1
    for y in range(y0, bottom + 1):
        xs = np.nonzero(op[y])[0]
        if y == y0:
            xs = np.arange(max(0, xs.min() - reach), min(out.shape[1], xs.max() + reach + 1))
        for x in xs:
            if y == y0:
                if (x // 2) % 3 == 0 or not op[y, x]:
                    out[y, x] = (*RIVER_RIPPLE, 255) if (x // 2) % 3 == 0 else out[y, x]
                    continue
                out[y, x, :3] = RIVER_WATER[0]
            else:
                out[y, x, :3] = RIVER_WATER[(x + y) % 2]
    return out


lcc = [waterline(c) for c in lcc]
save([lcc[0]], 'launch', frame_rate=0)
# round 18 (the owner: "come in from the middle where the river goes into the back, snake through and get larger as he
# approaches us"): the launch under way at smaller drawn sizes, each a fresh read of the raw sheet at its own step
# (never resampled), about 9% apart from a fifth of its width up; build_adventure.py lists them as the sprite's `sizes`
# (sprites/launch_sizes.json) and its run in grows through them (move_object `size`)
LAUNCH_SIZES = []
for w in (20, 22, 24, 26, 28, 31, 34, 37, 40, 44, 48, 52, 57, 62, 68, 74, 81, 88):
    c, fw, fh = S.cells([read(ln_rgb, ln[0], (ln[0][0][1].stop - ln[0][0][1].start) / w)], anchor='feet', pad=1)
    save([c[0]], f'launch_w{w}', frame_rate=0)
    LAUNCH_SIZES.append({'size': round(w / LAUNCH_W, 4), 'file': f'sprites/launch_w{w}.png', 'frame_width': fw,
                         'frame_height': fh})
json.dump(LAUNCH_SIZES, open('sprites/launch_sizes.json', 'w'), indent=1)
save([lcc[1]], 'launch_look', frame_rate=0)


# the win card's picture: build_win_card.py draws the finale's last shot (polish round 2; it was a painting of its own
# with the launch set into it here, win_card_launch(), and no Nell)
# their mouths move on their own lines (object sprite.speaker + talk_overlay): mouth points measured on the sheets at
# 8x (the row just under the moustache; Tito's 4th column turns his head); the boatman's face is about 6 px wide
from advkit.sprites import drawn_mouth_overlay
# round 18 (the owner: Tito's mouth "tiny, a couple pixels too low"): it opens from the moustache's lower row (16; 17
# was the row under it, so the open mouth sat on his chin), four pixels wide (was three)
# round 19 (the panel: a heavy four-cell black box): two cells wide under the moustache, a dark mouth over a lip in
# his own skin's shadow, opening a pixel then two (TITO_LIPS; build_reactions.py draws his reactions' mouths the same)
TITO_LIPS = ((64, 30, 32), (122, 66, 58))
drawn_mouth_overlay('sprites/tito.png', 57, 61, 4, [(28, 16), (28, 16), (28, 16), (23, 16)],
                    width=2, shapes=3, colours=TITO_LIPS, lip_from=2, out='sprites/tito_mouth.png')
drawn_mouth_overlay('sprites/launch_look.png', 100, 45, 1, [(55, 19)], width=2, shapes=2,
                    out='sprites/launch_look_mouth.png')
save([lcc[2]], 'launch_wave', frame_rate=0)


# round 21 (the panel: the launch's run-in barely read, and its hull left no wake): the foam it throws while it runs in,
# drawn on the game grid and run under the hull on the floor layer (build_adventure.py `launch_foam`): a bow wave
# curling off the stem, broken white along the waterline, and two wake lines spreading astern, the dots stepping back
# a pixel a frame. FOAM_SIDE columns either side of the 100-wide hull; the sheet's foot is FOAM_DROP rows under the
# hull's (the bow's stem at column 2, its keel 17..87 on the hull's last row, the stern at 93).
FOAM_SIDE, FOAM_DROP = 30, 3


def launch_foam(frames=4):
    w, h = 100 + 2 * FOAM_SIDE, 12
    white, pale, dim = (232, 228, 210), (196, 186, 158), (156, 142, 110)
    cells = []
    foot = h - 1 - FOAM_DROP                            # the hull's last row on this sheet
    for f in range(frames):
        a = np.zeros((h, w, 4), np.uint8)

        def put(x, y, c):
            if 0 <= x < w and 0 <= y < h:
                a[y, x] = (*c, 255)
        keel = FOAM_SIDE + 17                           # where the hull's foot starts, under the bow
        for k in range(26):                             # the bow wave: a white roll pushed ahead of the stem
            x = keel - k
            top = foot - 5 + abs(k - 12) // 3
            for y in range(top, foot + 2):
                c = white if y < foot + 1 and (x + y + f) % 4 else pale
                put(x, y, c)
        for k in range(6):                              # spray thrown off it, stepping forward a frame at a time
            put(keel - 27 - k - (f % 2), foot - 2 + (k + f) % 3, pale if k < 3 else dim)
        for x in range(keel, FOAM_SIDE + 93):           # broken white along the waterline, two rows
            if (x + f) % 4:
                put(x, foot + 1, white if (x + f) % 7 else pale)
            if (x + 2 * f) % 3 == 0:
                put(x, foot + 2, pale)
        stern = FOAM_SIDE + 92
        for k in range(w - stern):                      # the churn at the stern, then two wake lines spreading astern
            c = white if k < 10 else pale if k < 20 else dim
            if k < 6:
                for y in range(foot - 2, foot + 2):
                    if (k + y + f) % 3:
                        put(stern + k, y, white)
            elif (k + f) % 4 != 3:
                for d in (0, 1):                        # each line two rows thick
                    put(stern + k, foot - 2 - k // 7 + d, c)
                    put(stern + k, foot + 1 + k // 8 + d, c)
        cells.append(a)
    return cells


save(launch_foam(), 'launch_foam', frame_rate=8)


# round 23 (the panel: the climax's flash was a faint warm lift of the whole frame): the sun caught in her mirror, a
# four-point star that opens and closes over the glass (`mirror_glint`), and the patch of light it throws on the
# boatman's face (`flash_spot`), both in whole pixels, shown for the flash (build_adventure.py FLASH_GLINTS)
GLINT_C = {'W': (255, 254, 236), 'Y': (255, 236, 150), 'O': (246, 196, 92)}
# one frame (a run draws its object's first frame): a long four-point star with a hot middle, 15 x 15
GLINT = ['.......O.......', '.......Y.......', '.......Y.......', '.......W.......', '......YWY......',
         '.....YWWWY.....', '...O.YWWWY.O...', 'OYYWWWWWWWWWYYO', '...O.YWWWY.O...', '.....YWWWY.....',
         '......YWY......', '.......W.......', '.......Y.......', '.......Y.......', '.......O.......']


def glint_frames():
    a = np.zeros((len(GLINT), len(GLINT[0]), 4), np.uint8)
    for y, row in enumerate(GLINT):
        for x, ch in enumerate(row):
            if ch in GLINT_C:
                a[y, x] = (*GLINT_C[ch], 255)
    return [a]


def flash_spot():
    """A soft-edged patch of reflected sun, 11 x 8: a hot core, a warm ring half see-through."""
    rows = ['...yyyyy...', '.yyYYYYYyy.', 'yyYYWWWYYyy', 'yYYWWWWWYYy', 'yYYWWWWWYYy', 'yyYYWWWYYyy',
            '.yyYYYYYyy.', '...yyyyy...']
    pal = {'W': (255, 254, 236, 255), 'Y': (255, 240, 170, 235), 'y': (255, 226, 140, 140)}
    a = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                a[y, x] = pal[ch]
    return a


save(glint_frames(), 'mirror_glint', frame_rate=0)
save([flash_spot()], 'flash_spot', frame_rate=0)

# ── the Cub in flight, for the intro: propeller blurred, then stopped with smoke at the tail ─────────────────────────
# Frame 1's piece also holds the first smoke puffs ahead of its propeller disc (they sit between the two planes on the
# sheet): the columns past its disc are cut off.
pl_rgb, pl = figures('sprites/raw/plane.png', 3000, gradient=True)
assert len(pl) == 2, len(pl)
(sl1, own1), p2 = pl
own1 = own1.copy()
own1[:, 600 - sl1[1].start:] = False
PLANE_W = 80                                    # sheet pixels from tail to spinner, twice the game's grid (owner, Dec 19 2026:
                                                # a little higher density); the intro draws it at half scale
pc = [read(pl_rgb, p, (p[0][1].stop - p[0][1].start) / PLANE_W) for p in ((sl1, own1), p2)]
pcc, PW, PH = S.cells(pc, anchor='feet', pad=1)
save(pcc, 'plane', frame_rate=0)

# ── icons ───────────────────────────────────────────────────────────────────────────────────────────────────────
it_rgb, its = figures('items/raw/items.png', 1500, row_height=280, gradient=True, group=10)
# Reading order by each object's centre, three rows of four (owner, Dec 19 2026: the mirror icon was the torch). Rows by
# top edge // 280 put the tall ones (the steaming tube, the burning torch) a row early and shifted eight names.
_cy = lambda p: (p[0][0].start + p[0][0].stop) / 2
_cx = lambda p: (p[0][1].start + p[0][1].stop) / 2
_by_y = sorted(its, key=_cy)
its = [q for r in range(0, len(_by_y), 4) for q in sorted(_by_y[r:r + 4], key=_cx)]
NAMES = ['lighter', 'machete', 'tinder', 'bamboo_tube', 'tube_creek', 'tube_boiled', 'bananas', 'mirror',
         'liana', 'ocote', 'torch', 'green_leaves']
assert len(its) == len(NAMES), len(its)
ICON_CELLS = 30
art = {}
for (sl, own), name in zip(its, NAMES):
    crop = S.rgba(it_rgb, sl, own)
    art[name] = crop
    step = max(own.shape) / ICON_CELLS
    g = P.grid_of(it_rgb.astype(np.uint8), step)
    cell = fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))
    side_ = max(cell.shape[:2]) + 2
    sq = np.zeros((side_, side_, 4), np.uint8)
    S.paste(sq, cell, (side_ - cell.shape[1]) // 2, (side_ - cell.shape[0]) // 2)
    k = max(1, 200 // side_)
    Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')


def small(name, cells_wide):
    crop = art[name]
    al = crop[..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    g = P.grid_of(crop[..., :3], (np.ptp(xs) + 1) / cells_wide)
    return fringe(S.crop_to_content(P.cells(crop, g)))




# round 24 (the panel: the mirror the capuchin drops read as a white speck in the leaves): on the ground it catches the
# sun, a little four-point star opening over its glass and closing again now and then (build_adventure.py plays it as
# a slow `sprite.sequence`: mostly still, then the glint), on a canvas tall and wide enough for the star, the mirror at
# its foot so it lies where it did
def mirror_ground():
    m = small('mirror', 9)
    mh, mw = m.shape[:2]
    W, H = 19, mh + 7
    x0 = (W - mw) // 2
    base = np.zeros((H, W, 4), np.uint8)
    al = m[..., 3] > 0
    for y in range(mh):                                  # a pixel of shadow under its lower edge, on the leaves
        for x in range(mw):
            if al[y, x] and (y + 1 == mh or not al[y + 1, x]):
                base[H - mh + y + 1 if H - mh + y + 1 < H else H - 1, x0 + x] = (28, 22, 14, 255)
    base[H - mh:, x0:x0 + mw][al] = m[al]
    lum = np.where(al, m[..., :3].astype(int).sum(2), -1)
    gy, gx = np.unravel_index(np.argmax(lum), lum.shape)          # the brightest pixel of the glass
    cy, cx = H - mh + gy, x0 + gx
    out = [base]
    # the star opens (arms 2, then 5 with a diagonal spark) and closes: the sun caught once
    for arm in (2, 5):
        f = base.copy()
        f[cy, cx] = (*GLINT_C['W'], 255)
        for d in range(1, arm + 1):
            c = GLINT_C['W' if d <= arm // 2 else ('Y' if d < arm else 'O')]
            for yy, xx in ((cy - d, cx), (cy + d, cx), (cy, cx - d), (cy, cx + d)):
                if 0 <= yy < H and 0 <= xx < W:
                    f[yy, xx] = (*c, 255)
        if arm == 5:
            for sy, sx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                f[cy + sy, cx + sx] = (*GLINT_C['Y'], 255)
        out.append(f)
    return out


save(mirror_ground(), 'mirror_ground', frame_rate=6)

# ── fire, drawn here one cell per game pixel (round 12: the old 9x8 drawing was scaled up 2x and 3x, a blob at three
# times the game's pixel size beside the rooms' own pixels) ────────────────────────────────────────────────────────
FIRE_PIX = {'y': (255, 236, 120), 'o': (255, 160, 40), 'r': (214, 70, 30), 'd': (120, 40, 26), 'w': (255, 252, 214),
            'l': (88, 58, 36), 'L': (56, 36, 24), 'e': (255, 120, 40), 'E': (170, 52, 28)}


def pix(rows, pal, k=1):
    a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                a[y, x] = (*pal[ch], 255)
    return np.repeat(np.repeat(a, k, 0), k, 1) if k > 1 else a


def fire_frames(w, h, tongues, log_rows, frames=6, sparks=3, seed=1):
    """A fire `w` x `h` game pixels (k=1), `frames` frames that loop seamlessly (each frame is a phase of one turn).
    `tongues` are flame tongues (centre x, half width at the foot, height in pixels, phase): each licks up and down,
    its tip sways more than its foot, and on part of the cycle a tip splits off and rises a pixel or two. The heat
    of a cell (how central and how low in its tongue) picks white-yellow core, yellow, orange or red tips. A few
    one-pixel sparks rise and go out. Under the flames, `log_rows` (L/l bark, '*' an ember) are the crossed logs,
    their embers brightening and fading through the cycle."""
    rng = np.random.default_rng(seed)
    base = h - len(log_rows)
    top = max(t[2] for t in tongues)
    spk = [(rng.uniform(0.25, 0.75) * w, rng.uniform(0, 1), rng.uniform(0.7, 1.0)) for _ in range(sparks)]
    embers = [(x, y, rng.uniform(0, 2 * np.pi)) for y, r in enumerate(log_rows) for x, ch in enumerate(r) if ch == '*']
    off = (w - max(len(r) for r in log_rows)) // 2
    out = []
    for t in range(frames):
        ph = 2 * np.pi * t / frames
        heat = np.zeros((h, w))
        for i, (cx, hw, ht, p0) in enumerate(tongues):
            hh = ht * (0.78 + 0.22 * np.sin(ph * (1 + i % 2) + p0))
            sway = 2.0 * np.sin(ph + p0 * 1.7)
            for y in range(base):
                f = (base - 1 - y) / max(hh, 1)            # 0 at the flame's foot, 1 at its tip
                if f >= 1:
                    continue
                c, half = cx + sway * f * f, hw * (1 - f) ** 0.85 + 0.4
                d = np.abs(np.arange(w) + 0.5 - c) / half
                v = np.where(d < 1, np.clip(1 - d, 0, 1) ** 0.8 * (0.45 + 0.65 * (1 - f) ** 1.5), 0)
                heat[y] = np.maximum(heat[y], v)
            k = (np.sin(ph * 2 + p0) + 1) / 2
            if k > 0.55 and hh > 4:                           # the tip splitting off
                ty, tx = int(round(base - 2 - hh - 2 * (k - 0.55) / 0.45)), int(round(cx + sway * 1.3))
                if 0 <= ty < h and 0 <= tx < w:
                    heat[ty, tx] = max(heat[ty, tx], 0.3)
        a = np.zeros((h, w, 4), np.uint8)
        for lo, ch in ((0.16, 'r'), (0.4, 'o'), (0.68, 'y'), (0.9, 'w')):
            a[heat > lo] = (*FIRE_PIX[ch], 255)
        for sx, s0, sp in spk:
            u = (s0 + t / frames * sp) % 1
            yy, xx = int(round(base - 1 - top * (0.5 + 0.9 * u))), int(round(sx + np.sin(ph + s0 * 6) * 1.5))
            if u <= 0.8 and 0 <= yy < h and 0 <= xx < w and a[yy, xx, 3] == 0:
                a[yy, xx] = (*FIRE_PIX['y' if u < 0.4 else 'o' if u < 0.65 else 'r'], 255)
        for y, r in enumerate(log_rows):
            for x, ch in enumerate(r):
                if ch in 'lL':
                    a[base + y, off + x] = (*FIRE_PIX[ch], 255)
        for x, y, p in embers:
            v = np.sin(ph + p)
            a[base + y, off + x] = (*FIRE_PIX['e' if v > 0.3 else 'E' if v > -0.5 else 'l'], 255)
        out.append(a)
    return out


# the crash fire, 16x16 (three tongues on two crossed sticks), and the signal fire on the driftwood, 30x34 (five
# tongues, four sparks, the driftwood's embers)
save(fire_frames(16, 16, [(5.5, 2, 8, 0.0), (8.5, 2.8, 12, 1.3), (11.5, 2, 9, 2.6)],
                 ['.LLl*lLLl*lL..', 'LLll*LLLll*lLL', '.LLLllLLLlLL..'], sparks=2, seed=5), 'fire', frame_rate=8)
save(fire_frames(30, 34, [(9, 3.2, 16, 0.0), (15, 4.8, 27, 1.3), (21, 3.4, 19, 2.6), (12, 2.2, 21, 4.0),
                          (18.5, 2.4, 23, 5.1)],
                 ['....LLll*lLLLlll*lLL....', '..LLl*lllLLLLlll*lllLL..', 'LLlll*llLLl*LLllll*lllLL',
                  '.LLLlllLLL..LLLlll*LLL..'], sparks=4), 'fire_big', frame_rate=8)
# the ring laid but not lit (owner, Dec 19 2026: "distinct from empty and distinct from being on fire"): a heap of pale
# termite-nest crumbs with spruce splinters off the wing spar leaned over it, on the fire's footprint, so it sits where
# the fire will (crash_fire's anchor); no flame, no glow
TINDER_PIX = {'s': (222, 200, 150), 'S': (168, 140, 98), 'c': (164, 126, 86), 'C': (118, 86, 58), 'k': (70, 50, 34)}
# polish round 5 (the Polish Lead: "splinters from the broken wing spar" over a pile that showed crumbs only): three
# long pale splinters stood over the crumbs like a little tepee, each a lit edge and a shaded one with a dark line
# down its back, so they read as split spruce, not more crumbs
TINDER = ['........k.........', '..k....ks.....k...', '..ksS..ksS...ksS..', '...ksS.ksS..ksS...',
          '....ksSksS.ksS....', '.....ksSsSksS.....', '...ccCksSksSCc....', '..cCcCcksSkCcCc...',
          '.cCkcCcCsSCkcCcC..', 'kcCcCkcCcCcCkcCcck', '.kkCkkCkkCkkCkkk..']   # one cell per game pixel
save([pix(TINDER, TINDER_PIX)], 'pit_tinder')
# the green bamboo standing in the coals while the creek water boils (round 17: "I stand the green bamboo in the coals"
# with nothing in the fire): a cane section a node at its foot and one up its side, leaning a little, steam curling off
# its open top; two frames, the steam's wisps swapped; drawn over the fire, on its anchor; one cell per game pixel
POT_PIX = {'g': (92, 140, 52), 'G': (58, 96, 34), 'n': (150, 170, 80), 'k': (30, 44, 20), 'w': (238, 240, 232),
           'v': (196, 204, 200), 'e': (40, 30, 22)}
POT_STEAM = [['..w....', '.v..w..', '..w.v..', '.w..w..', '..vw...'],
             ['...w...', '..w..v.', '.v..w..', '..w..w.', '...wv..']]
POT_CANE = ['...kkk.', '..kgGk.', '..kgGk.', '..knnk.', '..kgGk.', '..kgGk.', '.kgGk..', '.kgGk..', '.knnk..',
            '.kgGk..', '.kgGk..', 'ekkkke.']
# round 18 (the panel: the steam was a hard checker of single pixels): round puffs instead, like the signal smoke,
# a light core in a greyer rim, each rising and swelling as it goes, half see-through at the top; three frames, a
# puff born at the cane's mouth on each
def pot_steam(phase, rows=9, w=9):
    a = np.zeros((rows, w, 4), np.uint8)
    for k in range(3):
        u = ((k + phase / 3) / 3) % 1                 # 0 at the mouth, 1 at the top
        cy, cx = rows - 1.5 - u * (rows - 2.5), 3.5 + np.sin(u * 5 + k) * 1.2
        r = 0.9 + u * 1.3
        for y in range(rows):                         # whole, opaque game pixels (pixel art: no soft alpha);
            for x in range(w):                        # a puff thins by going to its grey rim as it rises
                d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2) ** 0.5
                if d <= r and not a[y, x, 3]:
                    a[y, x] = (*(POT_PIX['w'] if d <= r - 0.8 and u < 0.6 else POT_PIX['v']), 255)
    return a


def with_steam(st):
    cane = pix(POT_CANE, POT_PIX)
    out = np.zeros((st.shape[0] + cane.shape[0], max(st.shape[1], cane.shape[1]), 4), np.uint8)
    out[:st.shape[0], :st.shape[1]] = st
    out[st.shape[0]:, 1:1 + cane.shape[1]] = cane          # the cane on the same centre as before (7 wide in 9)
    return out


save([with_steam(pot_steam(f)) for f in range(3)], 'boil_pot', frame_rate=4)


# the lane south (owner, Dec 19 2026: going to the swath must read as a direction): a strip of torn earth the Cub's
# tail dragged through the ferns at the bottom of the crash room, its edges flattened fronds, a few pale spruce
# splinters; one cell per game pixel, the floor's own browns, faded into the painted floor along its top rows
def trodden_path(w=74, h=46, top=40, seed=7):
    rng = np.random.default_rng(seed)
    earth = [(54, 42, 28), (48, 37, 24), (62, 48, 32), (40, 30, 20)]
    litter, splinter = (92, 84, 48), (196, 170, 120)
    fern = [(34, 58, 24), (46, 74, 30), (66, 98, 38)]
    a = np.zeros((h, w, 4), np.uint8)
    # round 23 (the panel: "a checker-dithered gradient with a straight edge"): each edge wanders on its own, a pixel
    # or two in or out every few rows (a random walk, whole pixels), and the top meets the painted floor on a ragged
    # line, each column starting a row or three down, instead of a speckled dither
    def walk(n, step=0.45, lim=3):
        v, out = 0, []
        for _ in range(n):
            if rng.random() < step:
                v = int(np.clip(v + rng.choice([-1, 1]), -lim, lim))
            out.append(v)
        return out
    left, right = walk(h), walk(h)
    # round 24 (the panel: the top a speckled noise band, the sides comb-toothed): a hand-placed rim. The top line
    # steps at most a pixel from column to column and is drawn as a solid row of dark earth with a mid row under it;
    # each side is an unbroken band of pressed fronds two pixels wide (its shade changing every few rows, not every
    # pixel) with a dark earth line inside it; the earth between is laid in short runs of one colour, not speckle
    start, v = [], 1
    for _ in range(w):
        if rng.random() < 0.35:
            v = int(np.clip(v + rng.choice([-1, 1]), 0, 3))
        start.append(v)
    run_c, run_n = earth[0], 0
    for y in range(h):
        half = (top + (w - top) * y / (h - 1)) / 2
        wob = int(round(np.sin(y * 0.45) * 1.5))
        cx = w / 2 + wob
        band = fern[(y // 3) % 3] if (y // 3) % 3 != 2 else fern[0]
        for x in range(w):
            d = x + 0.5 - cx
            edge = half + (left[y] if d < 0 else right[y])
            d = abs(d)
            if d > edge + 1:
                run_n = 0
                continue
            if y < start[x]:                              # the painted floor above the strip's top line
                continue
            if d > edge - 1:                              # the pressed fronds along the edge, unbroken
                a[y, x] = (*band, 255)
                continue
            if d > edge - 2:                              # a dark line of earth inside them
                a[y, x] = (*earth[3], 255)
                continue
            if y == start[x]:                             # the top line: dark earth, then a mid row
                a[y, x] = (*earth[3], 255)
                continue
            if y == start[x] + 1:
                a[y, x] = (*earth[1], 255)
                continue
            if run_n <= 0:
                run_c = earth[0] if rng.random() < 0.6 else earth[int(rng.integers(1, 3))]
                if rng.random() < 0.04:
                    run_c = litter
                run_n = int(rng.integers(2, 5))
            run_n -= 1
            a[y, x] = (*run_c, 255)
    for _ in range(9):                                      # splinters off the spar, lying along the drag
        y, x = int(rng.integers(6, h - 3)), int(w / 2 + rng.integers(-14, 14))
        for k in range(int(rng.integers(2, 5))):
            if 0 <= y + k // 2 < h and a[y + k // 2, x + k, 3]:
                a[y + k // 2, x + k] = (*splinter, 255)
    for _ in range(14):                                     # broken frond tips lying across the edges
        y = int(rng.integers(4, h)); side = rng.choice([-1, 1])
        half = (top + (w - top) * y / (h - 1)) / 2
        x0 = int(w / 2 + side * (half - 1))
        for k in range(int(rng.integers(3, 7))):
            x = x0 - side * k
            if 0 <= x < w:
                a[y, x] = (*fern[1 + (k % 2)], 255)
    return a


save([trodden_path()], 'crash_path')


# round 22 (the panel: once cut, the lane showed no payoff for "going on down into daylight"): the same drag with the
# open sky over the swath falling on it, shown once the tops are cut: from about a third of the way down the earth
# warms and lightens row by row in whole pixels to sunlit clay at the frame's foot, the edge fronds lit yellow-green
def sunlit_path():
    a = trodden_path()
    h = a.shape[0]
    suns = [(70, 56, 36), (90, 72, 46), (112, 92, 58), (134, 112, 72)]
    ferns = [(62, 92, 36), (82, 116, 44), (106, 140, 54)]
    # round 23 (the panel: the checker between bands read as code): each column's bands start a little higher or
    # lower (a slow random walk across the strip), so the light comes on in ragged whole-pixel steps
    # round 24 (the panel: the band edges read as a comb): the offset holds for a run of 4-8 columns before it steps,
    # so each band's edge is a few long flat steps, not a tooth every column
    # round 25 (the panel: hard stair-steps on the sunlit bands): seven shades instead of four, each band one or two
    # rows, its edge rising and falling slowly with the column (a long wave, one row at most), so the light warms
    # down the lane in fine steps instead of four hard ones
    suns = [(70, 56, 36), (80, 64, 41), (90, 72, 46), (101, 82, 52), (112, 92, 58), (123, 102, 65), (134, 112, 72)]
    off = [0.5 * np.sin(x / 7.0) + 0.3 * np.sin(x / 3.1 + 1.0) for x in range(a.shape[1])]
    for y in range(h):
        k = (y - h * 0.3) / (h * 0.7) * len(suns)
        for x in range(a.shape[1]):
            if not a[y, x, 3]:
                continue
            band = int(np.floor(k + off[x]))
            if band < 0:
                continue
            c = tuple(int(v) for v in a[y, x, :3])
            if c[1] > c[0] + 8:                            # a frond
                a[y, x, :3] = ferns[min(band * 3 // len(suns), 2)]
            elif sum(c) > 400:                             # a splinter stays pale
                continue
            else:
                a[y, x, :3] = suns[min(band, len(suns) - 1)]
    return a


save([sunlit_path()], 'crash_path_open')


# the lane blocked (owner, Dec 19 2026: "make the lane macheteable"): the tops the Cub brought down coming in, lying
# across the lane's head until she cuts it open.
# round 18 (the owner: the code-drawn tangle "looks a little too messy ... generate something proper that sticks out
# just subtly from the other shrubbery"): one Gemini sprite (prompts/fallen_tops.txt, the crash room and her model
# sheet attached): two snapped tops crossed over a third, pale splintered ends, fresher torn green than the
# undergrowth, a few loops of wait-a-bit vine; read on its own grid at 92 game pixels wide, a little up the lane so her low stroke lands in it. Cut, it
# is hidden and the lane shows (crash_path, drawn in code).
# round 20 (the panel, and the owner several times: still "one clean symmetric X of two logs"): Gemini drew the tops
# again (prompts/fallen_tops_v2.txt, the same two references, first try): four uneven crowns at their own angles, a
# big leafy one, a smaller one across its trunk, a broken stub with a tuft and a palm frond, mostly leaves. Read on
# its own grid at 84 game pixels wide (53 tall: it lies up the lane's head, so most of its height is depth).
ft_rgb, ft = figures('sprites/raw/fallen_tops.png', 3000)
FALLEN_W = 84
_ft = read(ft_rgb, ft[0], (ft[0][0][1].stop - ft[0][0][1].start) / FALLEN_W)
# seated in the lane's shade, in whole pixels: the wood and leaves graded down (0.74), the cream splintered ends a
# muted ochre by their own light, and a pixel of shadow round its lower half, dithered on the outer row.
OCHRE = [(128, 96, 54), (108, 80, 44), (88, 64, 36)]
CUT_FACE = (176, 138, 78)                               # a fresh cut, after the chop: brighter than the old ends


def seat_tops(a):
    a = a.copy()
    rgb = a[..., :3].astype(int)
    on = a[..., 3] > 0
    leaf = on & (rgb[..., 1] > rgb[..., 0] + 8) & (rgb[..., 1] > rgb[..., 2] + 8)
    lum = rgb.sum(2)
    pale = on & ~leaf & (lum > 420) & (rgb[..., 0] > rgb[..., 2] + 30)     # the cream ends, not the grey bark
    a[pale, :3] = np.array([OCHRE[0] if v > 560 else OCHRE[1] if v > 480 else OCHRE[2] for v in lum[pale]],
                           np.uint8).reshape(-1, 3)
    out = a.copy()
    out[..., :3] = (a[..., :3] * 0.74).round().astype(np.uint8)
    out[pale, :3] = a[pale, :3]                         # the ochre keeps its value: the one warm note, muted already
    from scipy import ndimage as nd
    al = out[..., 3] > 0
    ring1 = nd.binary_dilation(al) & ~al
    ring2 = nd.binary_dilation(al, iterations=2) & ~al & ~ring1
    rows = np.arange(al.shape[0])[:, None]
    low = rows >= al.shape[0] * 0.45
    out[ring1 & low] = (30, 24, 16, 255)
    chk = ((np.arange(al.shape[0])[:, None] + np.arange(al.shape[1])[None, :]) % 2 == 0)
    out[ring2 & low & chk] = (36, 28, 19, 255)
    return out


_ft = seat_tops(_ft)


# Dec 27 2026 (the owner: the lane's chop looked weird; nothing answered the blade): the tops shake where each stroke
# lands. Frames 1 and 2 are frame 0 with its crowns swayed a whole pixel or two one way, then the other: each row above
# its lower third shifted right (or left) by its height share, the foot and its shadow still; padded two pixels each
# side so the foot keeps its place (build_adventure.py LANE_HIT plays 1, 2, 1, 0 as the blade bites). And the leaf
# scraps the blade throws up (`lane_scraps`): torn bits in the tops' own greens and one ochre chip, a tight burst that
# opens out and thins over three frames, run up off the strike and faded (presentation only).
def sway(a, d, pad=2):
    h, w = a.shape[:2]
    out = np.zeros((h, w + 2 * pad, 4), np.uint8)
    still = int(h * 0.66)
    for y in range(h):
        dx = int(round(d * max(0.0, (still - y) / still))) if y < still else 0
        out[y, pad + dx:pad + dx + w] = a[y]
    return out


def leaf_scraps(src, seed=27):
    rgb = src[..., :3].reshape(-1, 3).astype(int)
    on = src[..., 3].reshape(-1) > 0
    leaf = on & (rgb[:, 1] > rgb[:, 0] + 8) & (rgb[:, 1] > rgb[:, 2] + 8)
    greens = sorted({tuple(c) for c in rgb[leaf]}, key=sum)
    greens = [greens[int(len(greens) * q)] for q in (0.35, 0.6, 0.85, 0.97)]
    rng = np.random.default_rng(seed)
    W, H = 36, 24
    sheet = np.zeros((H, W * 3, 4), np.uint8)
    # each scrap a torn leaf two pixels wide, lit on top (the tops' two lightest greens) over a darker one, the first a
    # fresh ochre chip of the cut wood; the burst opens out and thins: tight, wide, wider and fewer
    for k, (n, rx, ry) in enumerate(((9, 6, 4), (10, 12, 7), (7, 16, 9))):
        for i in range(n):
            x = W * k + W // 2 + int(rng.integers(-rx, rx))
            y = H // 2 + int(rng.integers(-ry, ry))
            top, under = ((CUT_FACE, OCHRE[1]) if i == 0 else
                          (greens[3], greens[1]) if i % 2 else (greens[2], greens[0]))
            sheet[y, x:x + 2] = (*top, 255)
            if (i + k) % 3:                                  # most a little leaf, some a sliver
                sheet[y + 1, x:x + 2] = (*under, 255)
    return [sheet[:, W * k:W * (k + 1)] for k in range(3)]


save([sway(_ft, 0), sway(_ft, 2), sway(_ft, -2)], 'lane_brush', frame_rate=0)
save(leaf_scraps(_ft), 'lane_scraps', frame_rate=10, loop=False)


# what the chop leaves (round 20, the panel: round 19's chips and flecks read as nothing): two short cut sections of
# the tops' trunks pushed to the lane's sides, each a grey-brown log three pixels thick with its bark lit along the top,
# a dark underside and contact shadow, and a fresh ochre cut face at each end; a few torn leaves by them. Drawn in code
# on the grid; shown when the lane is cut (build_adventure.py lane_debris)
# round 21 (the panel: the cut tops read as two clean dowels): the leafy crowns the strokes cut off lie in two brush
# piles at the lane's sides, each a clump cut whole from the fallen tops' own sheet (_ft: its left crown and its right
# one), a step darker, set beside the log ends; the logs are drawn over them. BRUSH: (x0, y0, x1, y1) on _ft.
BRUSH = ((0, 14, 34, 50), (50, 10, 84, 42))
SIDE = 14                                               # columns added each side of the old 96 for the piles


def brush_clump(box, dark=0.96, seed=21):
    """The clump inside a ragged dome (a half ellipse on its foot, its rim nibbled a pixel or two), so no straight
    crop edge shows."""
    x0, y0, x1, y1 = box
    c = _ft[y0:y1, x0:x1].copy()
    c[..., :3] = (c[..., :3].astype(float) * dark).round().astype(np.uint8)
    hh, ww = c.shape[:2]
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:hh, 0:ww]
    r = ((xx + 0.5 - ww / 2) / (ww / 2)) ** 2 + ((yy + 0.5 - hh) / hh) ** 2
    c[r > 1 - rng.uniform(0, 0.12, (hh, ww)), 3] = 0
    ys = np.nonzero(c[..., 3].any(1))[0]
    return c[ys.min():ys.max() + 1]


def lane_debris(w=96, h=22, seed=20):
    rng = np.random.default_rng(seed)
    clumps = [brush_clump(b) for b in BRUSH]
    top = max(c.shape[0] for c in clumps) - 6           # the piles stand taller than the logs' strip
    full = np.zeros((h + top, w + 2 * SIDE, 4), np.uint8)
    # round 23 (the panel: "a stray green clump" at the lane's head): only the right-hand pile stands; the left log lies
    # on bare dirt; round 25 (the panel: the pile behind the right log read as a dithered dark patch): no pile either
    # side, the torn leaves alone
    for c, x in ():
        ch, cw = c.shape[:2]
        y = h + top - ch
        on = c[..., 3] > 0
        full[y:y + ch, x:x + cw][on] = c[on]
    a = np.zeros((h, w, 4), np.uint8)
    leaves = [(58, 96, 34), (80, 122, 42), (104, 146, 52), (46, 76, 28)]
    lit, bark, dark, ink, shade = (150, 134, 104), (112, 98, 76), (76, 64, 50), (26, 20, 14), (34, 27, 18)
    LIT, BARK, DARK = lit, bark, dark
    # round 26 (the panel: the lane's two logs were near twins): the right one is an older top, sun-bleached to a
    # silver grey and shorter
    BLEACHED = ((198, 192, 174), (160, 154, 138), (112, 106, 94))
    def log(x, y, n, rise, phase=0, stub=None, thick=0, pale=False):
        """A log n pixels long from (x, y), its top row rising one pixel every `rise` columns (0: level; negative:
        falling). Round 24 (the panel: the two cut logs were one sprite): `phase` moves its furrows and plates along
        it, `thick` adds rows of bark, `stub` puts a snapped branch stub on its top at that column."""
        tops = [y - (k // rise if rise > 0 else -(k // -rise) if rise < 0 else 0) for k in range(n)]
        lit, bark, dark = BLEACHED if pale else (LIT, BARK, DARK)
        for k, t in enumerate(tops):
            xx = x + k
            kk = k + phase
            # round 22 (the panel: smooth bands with ringed ends read as pipes): furrowed bark, its top edge broken
            # by a raised plate now and then, dark cracks running across it
            furrow = kk % 4 == 1 or kk % 7 == 4
            for extra in range(thick):                  # a thicker trunk: more bark below the lit top
                a[t + 3 + extra, xx] = (*(dark if furrow else bark), 255)
            t2 = t + thick
            if kk % 6 == 3:
                a[t - 2, xx] = (*ink, 255)              # a bark plate standing proud of the line
                a[t - 1, xx] = (*bark, 255)
            else:
                a[t - 1, xx] = (*ink, 255)              # outline over the bark
            a[t, xx] = (*(bark if furrow else lit), 255)
            a[t + 1, xx] = (*(dark if furrow else lit if kk % 5 == 2 else bark), 255)
            a[t + 2, xx] = (*(dark if furrow else bark), 255)
            a[t2 + 3, xx] = (*dark, 255)
            a[t2 + 4, xx] = (*ink, 255)
            a[t2 + 5, xx] = (*shade, 255)               # its shadow on the dirt
        if stub is not None:                            # a snapped branch stub standing off its top, an ochre break
            t = tops[stub]
            for dy, dx, c in ((-1, 0, bark), (-2, 0, bark), (-2, 1, ink), (-3, 1, OCHRE[1]), (-3, 0, ink),
                              (-1, 1, ink), (-1, -1, ink), (-2, -1, ink), (-4, 1, ink)):
                a[t + dy, x + stub + dx] = (*c, 255)
        for e, side in ((0, -1), (n - 1, 1)):           # the cut ends: a ragged bark rim round a hacked ochre face
            t = tops[e]
            for i, dx in enumerate((0, side)):
                xx = x + e + dx
                face = ((-1, ink), (0, dark), (1, OCHRE[1]), (2, OCHRE[0]), (3, dark), (4, ink)) if i == 0 else \
                       ((0, ink), (1, OCHRE[1]), (2, CUT_FACE if side < 0 else OCHRE[1]), (3, ink))
                for dy, c in face:
                    a[t + dy, xx] = (*c, 255)
            a[t + 1: t + 3, x + e + 2 * side] = (*ink, 255)   # the hacked end, narrower than the log
    # first-room round 3 (the Director and Polish Lead: after the chop she stands at the tops' back-left edge and this
    # log lay right at her boots, so she seemed to stand on it): shorter, two columns further left and five rows
    # further down the lane, its top about 18 units in front of her feet at the chop's stand spot
    log(2, 16, 18, 6)                                   # down the lane's left side, rising toward the clearing
    # round 25 (the panel: the second cut log read as the first): the right one lies at a slant (about 18 degrees,
    # a pixel every three columns), thicker, and forked: a branch splitting off its top and ending in an ochre break
    # round 28 (the panel: it lay half under the fern at the lane's right, so "shorter" didn't read): drawn 5 game
    # pixels further right, which the turn end for end below puts 5 pixels (10 units) left, clear of the fern
    RX = 75
    log(RX, 14, 18, 3, phase=3, thick=1, pale=True)     # a thicker one along its right, slanting, bleached, shorter,
    for i in range(7):                                  # its fork: a limb off the top, climbing two for one
        bx, by = RX + 9 + i, 14 - 9 // 3 - 2 - (3 * i) // 2
        for dy, c in ((-1, ink), (0, BLEACHED[0] if i % 3 else BLEACHED[1]), (1, BLEACHED[2]), (2, ink)):
            if 0 <= by + dy < h:
                a[by + dy, bx] = (*c, 255)
    tip = (14 - 3 - 2 - 9, RX + 9 + 7)
    for dy, c in ((-1, ink), (0, OCHRE[1]), (1, OCHRE[0]), (2, ink)):
        if 0 <= tip[0] + dy < h:
            a[tip[0] + dy, tip[1]] = (*c, 255)
    a[:, 64:] = a[:, 64:][:, ::-1].copy()               # turned end for end, its hacked end toward the lane
    for _ in range(26):                                 # torn leaves beside the logs, off the lane's middle
        x = int(rng.integers(1, w - 6)); y = int(rng.integers(3, h - 2))
        if 24 < x < 70:
            continue
        if (a[y, x:x + 5, 3] > 0).any():
            continue
        c = int(rng.integers(4))
        for k in range(int(rng.integers(3, 5))):
            a[y - (k % 2), x + k] = (*leaves[(c + k) % 4], 255)
        a[y + 1, x:x + 2] = (*ink, 255)
    on = a[..., 3] > 0                                  # the logs and leaves over the piles
    full[top:, SIDE:SIDE + w][on] = a[on]
    return full


save([lane_debris()], 'lane_debris')


# round 19 (the panel: "drops into my arm" and the bunch stayed whole): the creek's painted bunch with its lowest hand
# cut away, shown once she has cut one (build_adventure.py `bananas_cut`). The hand's pixels are filled from the
# painting either side of it, mirrored about the bunch's edge (the mossy boulder on the left, dark leaves on the
# right), and the bare stalk carried up through the gap; one cell per game pixel. BUNCH_CUT is the crop's box in
# game pixels, its foot on a whole 720-unit row (138 * 8 / 3 = 368).
BUNCH_CUT = (378, 123, 404, 138)
def bunch_cut():
    a = np.array(Image.open('backgrounds/source/creek_low.png').convert('RGB'))
    b = a.copy()
    for y in range(125, 136):
        for x in range(380, 390):
            b[y, x] = a[y, 379 - (x - 380)]
        for x in range(393, 402):
            b[y, x] = a[y, 402 + (401 - x)]
        b[y, 390:393] = a[137, 390:393]
    x0, y0, x1, y1 = BUNCH_CUT
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    out[..., :3] = b[y0:y1, x0:x1]
    out[..., 3] = 255
    return out


save([bunch_cut()], 'banana_bunch_cut')


# round 21 (the panel: "a split stick of heartwood comes away" and the ridge's stump stayed pixel for pixel the same):
# each amber-hearted stump once split, cut from the painting and drawn over it (build_adventure.py `stump_split`,
# `stump_east_split`): the glowing orange heart darkened to amber pitch where the air has got at it, and the split-out
# notch down its middle, a dark wedge with one column of fresh pale wood on its lit side. STUMP_SPLIT: (x0, y0, x1, y1)
# in game pixels round the heart, its foot on a whole 720-unit row (y1 a multiple of 3), and the notch's top centre,
# width and depth.
STUMP_SPLIT = {'stump_split': ((246, 93, 292, 156), (268, 99), 7, 30),
               'stump_east_split': ((450, 180, 480, 207), (466, 186), 5, 15)}


def stump_split(box, notch, nw, depth, split=True):
    """round 22 (the panel: the unsplit stumps' glowing orange hearts read as embers): the heart drawn as weathered
    grey-brown pine (each pixel's brightness rank kept, its colour from four greys) with one thin resin streak down it,
    amber with a glint; split, the notch shows the fresh resin wood the only bright amber on the stump."""
    a = np.array(Image.open('backgrounds/source/ridge_low.png').convert('RGB')).astype(int)
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].copy()
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    heart = (r > 120) & (r > g + 30) & (g >= b)        # the glowing resin
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    lum = r + g + b
    lo, hi = np.percentile(lum[heart], 10), np.percentile(lum[heart], 90)
    t = np.clip((lum - lo) / max(1, hi - lo), 0, 1)
    woods = np.array([(52, 44, 38), (78, 68, 58), (108, 96, 82), (142, 128, 108)])
    k = np.minimum((t * 4).astype(int), 3)
    out[heart, :3] = woods[k[heart]]
    out[heart, 3] = 255
    nx, _ = notch
    ny = y0 + int(np.nonzero(heart[:, nx - x0])[0].min()) + 1   # the notch starts inside the heart's top
    # the resin streak: a thin amber vein down the heart beside the notch's line, a glint at its top
    sx = nx + max(2, nw // 2 + 2) - x0
    rows = [y for y in range(out.shape[0]) if 0 <= sx < out.shape[1] and heart[y, sx]]
    for i, y in enumerate(rows[1:-2]):
        out[y, sx, :3] = (236, 196, 120) if i == 0 else (172, 104, 32) if i % 3 else (206, 138, 48)
    if not split:
        return out.astype(np.uint8)
    for d in range(depth):                              # the wedge narrows to a point
        half = max(0, round((nw / 2) * (1 - d / depth)))
        y = ny + d - y0
        for x in range(nx - half, nx + half + 1):
            xx = x - x0
            if not (0 <= y < out.shape[0] and 0 <= xx < out.shape[1]) or not heart[y, xx]:
                continue
            col = (250, 196, 92) if x == nx - half else (64, 32, 10) if x == nx + half \
                else (214, 140, 44) if (x + d) % 2 else (188, 112, 30)
            out[y, xx] = (*col, 255)
    return out.astype(np.uint8)


for _nm, (_box, _notch, _w, _d) in STUMP_SPLIT.items():
    save([stump_split(_box, _notch, _w, _d)], _nm)
    save([stump_split(_box, _notch, _w, _d, split=False)], _nm.replace('_split', '_whole'))


# the swath's find: a canvas mail sack thrown out of the Cub when she hit the first trees, lying on its side with the
# neck tied and padlocked (the opening's mail cart; "The mail went out on Friday. All of it." on the win card)
def mail_sack(w=26, h=12):
    canvas = [(196, 180, 128), (168, 150, 102), (134, 118, 78), (100, 86, 56)]
    stencil, rope, brass = (64, 58, 82), (206, 186, 136), (222, 182, 72)
    a = np.zeros((h + 2, w + 2, 4), np.uint8)
    cx, cy, rx, ry = 10.5, 6.5, 10.5, 5.2
    for y in range(h):
        for x in range(w):
            if x <= 21:
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if dx * dx + dy * dy > 1:
                    continue
                s = dx * 0.6 + dy * 0.9                       # lit from the upper left
                c = canvas[0 if s < -0.4 else 1 if s < 0.2 else 2 if s < 0.7 else 3]
                if y == 5 and 4 <= x <= 15 and x % 2 == 0:
                    c = stencil                               # the stencilled band
                a[y + 1, x + 1] = (*c, 255)
            elif 5 <= y <= 8 and x <= 23:                     # the gathered neck
                a[y + 1, x + 1] = (*canvas[2 if y > 6 else 1], 255)
    for y in (4, 9):                                          # the rope tie round the neck
        a[y + 1, 23] = (*rope, 255)
    a[6:8, 23] = (*rope, 255)
    a[9:11, 25:27] = (*brass, 255)                            # the padlock hanging off the tie
    a[8, 25] = (*brass, 255)
    al = a[..., 3] > 0                                        # one game pixel of outline
    ring = ndimage.binary_dilation(al) & ~al
    a[ring] = (*OUTLINE, 255)
    return a


SACK = mail_sack()
save([SACK], 'mail_sack')
_sq = np.zeros((30, 30, 4), np.uint8)
S.paste(_sq, SACK, (30 - SACK.shape[1]) // 2, (30 - SACK.shape[0]) // 2)
Image.fromarray(np.repeat(np.repeat(_sq, 6, 0), 6, 1), 'RGBA').save('items/mail_sack.png')

# ── the jungle's small life, drawn here pixel by pixel: two butterflies resting on flowers, a tree frog that blinks ──
WINGS = [  # open, half raised, closed (the underside), half
    ['kk.......kk', 'kBBk...kBBk', 'kBBBk.kBBBk', 'kbBBBkBBBbk', '.kbBBkBBbk.', '..kbbkbbk..', '...kk.kk...'],
    ['...........', '..kk...kk..', '..kBk.kBk..', '..kBBkBBk..', '..kbBkBbk..', '...kbkbk...', '....k.k....'],
    ['...........', '.....kk....', '....knNk...', '....knnk...', '....kNnk...', '.....kk....', '.....k.....'],
]
FLAP = [0, 0, 0, 0, 1, 2, 2, 1]
for name, blue, dark in (('morpho', (70, 150, 255), (28, 60, 160)), ('sulphur', (250, 222, 70), (196, 150, 30))):
    pal = {'k': OUTLINE, 'B': blue, 'b': dark, 'n': (128, 86, 52), 'N': (84, 56, 36)}
    save([pix(WINGS[i], pal) for i in FLAP], name, frame_rate=5)
FROG = [['.kR...Rk.', 'kRRkkkRRk', 'kGGGGGGGk', 'kgGGyGGgk', 'okgGGGgko', 'oo.kkk.oo'],
        ['.kg...gk.', 'kggkkkggk', 'kGGGGGGGk', 'kgGGyGGgk', 'okgGGGgko', 'oo.kkk.oo']]
FROG_PIX = {'k': OUTLINE, 'R': (226, 44, 30), 'G': (92, 192, 64), 'g': (44, 122, 44), 'y': (232, 212, 92),
            'o': (236, 132, 40)}
save([pix(FROG[0], FROG_PIX)] * 7 + [pix(FROG[1], FROG_PIX)], 'frog', frame_rate=3)

# birds flushed out of the trees in the opening's crash shot (round 11: sixteen dark 6-unit squares read as dead pixels):
# a white egret in two flap frames, wings up and down, 7x4 game pixels, flown on intro `move` paths (white reads over
# the canopy; a green parrot vanished into it)
BIRD = [['k.....k', 'GG...GG', '.GGYGG.', '..kGk..'],
        ['.......', '..kYk..', 'GGGGGGG', 'k.....k']]
BIRD_PIX = {'k': OUTLINE, 'G': (240, 240, 232), 'Y': (232, 170, 60)}
save([pix(f, BIRD_PIX) for f in BIRD], 'bird', frame_rate=8)

# ── the fer-de-lance (barba amarilla) under the river driftwood, drawn here pixel by pixel: coiled with its tongue
# flicking, and stretched out sliding off to the river (move_object) when Nell raps the heap with the machete ─────────
SNAKE_PIX = {'k': OUTLINE, 'b': (118, 92, 58), 'd': (58, 42, 28), 'T': (172, 142, 96), 'y': (222, 198, 86),
             'r': (200, 40, 40)}
COIL = ['...kkk........................',
        '..kTTTk.......................',
        '.kTyyTTk......................',
        '.kbbbbkk......kkkkkkkkk.......',
        '..kbbk......kkTbdbTbdbTkk.....',
        '..kbdk....kkbdbTbdbTbdbTbkk...',
        '...kbk...kbdbTkkkkkkkkkTbdbk..',
        '...kbdkkkTbdbk.........kbdbTk.',
        '....kTbdbTbdbTkkkkkkkkkTbdbTk.',
        '...kbdbTbdbTbdbTbdbTbdbTbdbTbk',
        '...kkkkkkkkkkkkkkkkkkkkkkkkkkk']
COIL_TONGUE = ['r' + COIL[0][1:], COIL[1], 'r' + COIL[2][1:], *COIL[3:]]      # the forked tongue out, two frames in 11
# (round 23: the resting sheet is the strike sheet's own coil now, saved with it below)
SLITHER = [['..........kkkk..........kkkk......', '.kk.....kkbdTbkk......kkTbdbkk.kk.',
            'kbdkkkkbdbk..kbdkkkkkkbdk..kbdkTTk', '.kTbdbTbk......kTbdbTbk.....kbTyyk',
            '..kkkkkk........kkkkkk.......kkkk.'],
           ['.......kkkk..........kkkk.....kk..', '....kkTbdbkk......kkbdTbkk..kTTk.',
            '.kkkbdk..kbdkkkkkkbdbk..kbdkkTyyk', 'kTbdbk......kTbdbTbk......kbdbkk.',
            '.kkkk........kkkkkk........kkk...']]

# ── the crocodile in the old reservoir at rest, drawn here pixel by pixel (a Morelet's crocodile, real in these
# lowlands; aguada view): its eyes and the snout's knobs above the water, blinking now and then. The rings it leaves
# (SPLASH's last frame) end its attack below.
CROC_PIX = {'k': OUTLINE, 'g': (52, 66, 34), 'G': (84, 100, 52), 'h': (118, 130, 70), 'L': (176, 168, 104),
            'y': (236, 214, 72), 't': (230, 226, 200), 'w': (236, 244, 236), 'W': (186, 214, 196),
            'r': (150, 184, 156), 's': (16, 36, 24)}
CROC_REST = ['...........kkk..kkk..............................',
             '..kk......khyGkkhyGk.............................',
             '.kGGk....kgGGGgkgGGgk....k..k..k..k..k..k.........',
             'kgGGGkkkkgggggggggggkkkkkhkkhkkhkkhkkhkkhkkk......',
             'rkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkr...',
             '.rrsssssssssssssssssssssssssssssssssssssssssrrrrr.',
             '...sssssssssssssssssssssssssssssssssssssssssssss..',
             '.....sss...sssssssssssssssssssssssssss...sssssssss',
             '....sss.....sss..............sss..........ssssss..',
             '...ss........ss...............ss...........ssss...',
             '..............................................ss..']
CROC_BLINK = [CROC_REST[0], CROC_REST[1].replace('y', 'g'), *CROC_REST[2:]]
# owner, Dec 19 2026: at rest it is mostly hidden, eyes and the snout's knobs above the water and a ripple, so the
# burst beside her (nell_croc_attack below) is a surprise; the lunge and splash sheets went with the old warning
def croc_head(rows):
    return [r[:22] for r in rows[:6]]


save([pix(croc_head(f), CROC_PIX) for f in [CROC_REST] * 11 + [CROC_BLINK]], 'croc', frame_rate=3)
SPLASH = [['....................',
           '....................',
           '....................',
           '.........w..........',
           '......w..W..w.......',
           '.....wW.wWw.Ww......',
           '......WwwWwwW.......',
           '...rrwwWWwWWwwrr....',
           '..rr..wwwwwww..rr...',
           '...rrr.......rrr....'],
          ['........w..w........',
           '......w.WwwW.w......',
           '.....wW.wWWw.Ww.....',
           '....w.WwwWWwwW.w....',
           '.....wWwWwwWwWw.....',
           '......wWWwwWWw......',
           '...w..WwwWwwwW..w...',
           '..rwwwwWWwWWwwwwr...',
           '.rr..wwwwwwwwww..rr.',
           '..rrrr........rrrr..'],
          ['....................',
           '....................',
           '....................',
           '....................',
           '....................',
           '.....rrrrrrrrrr.....',
           '..rrr..........rrr..',
           '.r....rrrrrrrr....r.',
           '..rrr..........rrr..',
           '.....rrrrrrrrrr.....']]

# ── the machete lying across the open survival tin in the crash room (owner, Dec 19 2026: the first thing a player
# needs, in plain sight and drawn to be picked up): a broad bush blade in Collins grey with a light edge, a dark wooden
# grip with a brass rivet, one game pixel of outline round it, lying a little uphill; a glint runs down the blade once
# every two seconds (frames 9-11), so it reads as something to take ─────────────────────────────────────────────────
MACHETE_PIX = {'k': OUTLINE, 'l': (226, 228, 230), 'b': (160, 162, 166), 'd': (104, 106, 112), 'g': (52, 50, 48),
               'H': (92, 50, 32), 'h': (140, 88, 56), 'r': (230, 224, 106), 'w': (255, 255, 250)}
MACHETE = ['......................................kkkkkk..',
           '..........................kkkkkkkkkkkklllllk..',
           '.................kkkkkkkkklllllllllllbbbbbbdk.',
           '.............kkkkllllllllbbbbbbbbbbbbbbbbbbbdk.',
           'kkkkkkkkkkkkkgbbbbbbbbbbbbbbbbbbbbbbbbbbbbbdk..',
           'khHhHHrHHhHhkgbbbbbbbbbbbbbbbbbbbbbbbbbbbdddk..',
           'kHHHHHHHHHHHkgddddddddddddddddddddddddddkkkk...',
           '.kkkkkkkkkkk.kkkkkkkkkkkkkkkkkkkkkkkkkkk.......']
def machete_glint(x, big):
    rows = [list(r) for r in MACHETE]
    for dx, dy in ([(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)] if big else [(0, 0)]):
        if 0 <= dy + 3 < len(rows) and rows[dy + 3][x + dx] != '.':
            rows[dy + 3][x + dx] = 'w'
    return [''.join(r) for r in rows]
# round 18 (the owner: "the machete's not even in that box"): it lay level along the tin's far rim, outside the box.
# Now it lies IN it: tilted down into the open tin by a whole-pixel shear (each column dropped 0.42 of a pixel per
# column from the grip, so no pixel is resampled), the blade inside the opening's walls and its tip down by the
# near-left corner, the grip up over the far-right rim on the dirt beside the corner where her kneeling hand lands
# (build_adventure.py MACHETE_SPOT). The sheet is drawn grip-left and laid flipped.
# round 19 (the panel: it still floated over the opening, lit like a sticker): steeper (0.62 of a pixel a column), so
# the tip goes down to the tin's floor by its near wall, and laid against the painting: whatever falls below the near
# rim is cut off (the wall hides it) and the blade inside the opening is in the tin's shade. TIN_AT is the sheet's
# top-left on the painting as build_adventure.py lays it (MACHETE_AT asserts it); TIN_RIM the near rim's left, near
# and right corners and TIN_BACK the back rim's ends, in painting pixels. The grip, which drops nothing, stays put.
# round 20 (the panel: the grip still stood out over the rim on the dirt with no shadow under it): now ALL of it lies
# inside the tin. The grip rests in the opening's back-right, just inside the far rim, and the blade runs down to the
# left, its tip under the near-left wall; every pixel outside the opening (past a wall, near or far) is cut away, and
# what shows is in the tin's shade, the grip a step lighter so the hand reads. MACHETE_SHEAR: a pixel a column less
# steep than round 19's, so the blade lies along the opening instead of diving under its near wall. TIN_AT is the laid
# sheet's top-left on the painting (build_adventure.py TIN_AT asserts it); TIN_RIM the near rim's left, near and right
# corners and TIN_BACK the far rim's (left, back and right corners), in painting pixels, read off the painting.
MACHETE_SHEAR = 0.15
TIN_AT = (156, 220)
TIN_RIM = [(158, 231), (165, 238), (178, 244), (185, 240), (205, 233), (209, 227)]   # measured on crash_low.png
TIN_BACK = [(158, 231), (176, 224), (185, 220), (209, 227)]


def rim_y(x, pts):
    """The y of the polyline `pts` at x (painting pixels)."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x <= x1 or (x1, y1) == pts[-1]:
            return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def machete_in_tin(cell):
    h, w = cell.shape[:2]
    laid = cell[:, ::-1]                                # as the game lays it (flip): the grip on the right
    drop = [int(round((w - 1 - x) * MACHETE_SHEAR)) for x in range(w)]
    out = np.zeros((h + max(drop), w, 4), np.uint8)
    for x in range(w):
        out[drop[x]:drop[x] + h, x] = laid[:, x]
    grip = w - 13                                       # the grip's columns (MACHETE: its first thirteen, flipped)
    for y, x in zip(*np.nonzero(out[..., 3])):
        px, py = TIN_AT[0] + x, TIN_AT[1] + y
        inside = (TIN_RIM[0][0] < px < TIN_RIM[-1][0] and rim_y(px, TIN_BACK) + 0.5 < py < rim_y(px, TIN_RIM) - 0.5)
        if not inside:
            out[y, x] = 0
        else:                                           # down in the tin, in its shade; the grip a step lighter
            out[y, x, :3] = (out[y, x, :3] * (0.86 if x >= grip else 0.72)).astype(np.uint8)
    return out[:, ::-1].copy()


save([machete_in_tin(pix(MACHETE, MACHETE_PIX))] * 9 + [machete_in_tin(pix(machete_glint(x, big), MACHETE_PIX))
                                                         for x, big in ((18, False), (27, True), (36, False))],
     'machete_tin', frame_rate=6)

# ── the jungle's food and its two look-alikes (owner, Dec 19 2026: food on most screens, a few poisonous ones), drawn
# here as small piles on the ground: each fruit an ellipse lit from the upper left with a dark rim, one game pixel of
# outline round the pile; colours kept to the rooms' shade so nothing glows ──────────────────────────────────────────
def pile(w, h, parts):
    """parts: (kind, cx, cy, rx, ry, (light, base, dark)) drawn back to front; kind 'e' ellipse, 'r' a ribbed pod,
    's' a scaly fruit, 'c' a mushroom cap (top half), 'stem' a stem rectangle, 'dot' one pixel."""
    a = np.zeros((h + 2, w + 2, 4), np.uint8)
    for kind, cx, cy, rx, ry, (li, ba, da) in parts:
        cx, cy = cx + 1, cy + 1
        for y in range(h + 2):
            for x in range(w + 2):
                if kind == 'dot':
                    if (x, y) == (cx, cy): a[y, x] = (*ba, 255)
                    continue
                if kind == 'stem':
                    if abs(x - cx) <= rx and cy - ry <= y <= cy: a[y, x] = (*(li if x < cx else ba), 255)
                    continue
                dx, dy = (x - cx) / rx, (y - cy) / ry
                d = dx * dx + dy * dy
                if d > 1 or (kind == 'c' and y > cy):
                    continue
                c = ba
                if d > 0.7 or dx + dy > 0.9: c = da
                elif dx + dy < -0.7: c = li
                if kind == 'r' and (x - cx) % 3 == 0 and d <= 0.7: c = da
                if kind == 's' and (x + y) % 3 == 0 and d <= 0.7: c = da
                if kind == 'c' and y == cy: c = da
                a[y, x] = (*c, 255)
    filled = a[..., 3] > 0
    edge = np.zeros_like(filled)
    edge[1:] |= filled[:-1]; edge[:-1] |= filled[1:]; edge[:, 1:] |= filled[:, :-1]; edge[:, :-1] |= filled[:, 1:]
    a[edge & ~filled] = (*OUTLINE, 255)
    return a

FIG_C = ((150, 96, 124), (112, 62, 92), (70, 36, 58))
YEL_C = ((232, 206, 92), (198, 160, 48), (138, 104, 28))
RAMON_C = ((226, 150, 70), (184, 108, 40), (122, 66, 26))
CACAO_C = ((228, 190, 70), (204, 144, 40), (140, 88, 26))
ANONA_C = ((150, 176, 92), (106, 136, 62), (66, 92, 40))
POD_C = ((150, 118, 76), (112, 84, 52), (72, 52, 32))
RED_C = ((214, 40, 32), (178, 28, 24), (110, 16, 16))
CAP_C = ((246, 244, 232), (220, 216, 200), (160, 154, 140))
STEM_C = ((226, 222, 206), (196, 190, 172), (150, 144, 128))
BLACK = ((20, 16, 20),) * 3
save([pile(15, 7, [('e', 3, 4, 3, 3, FIG_C), ('e', 11, 4, 3, 3, FIG_C), ('e', 7, 3, 3.4, 3.4, FIG_C),
                   ('e', 5, 6, 2.5, 2, FIG_C), ('e', 10, 6, 2.5, 2, FIG_C)])], 'food_figs')
save([pile(13, 6, [('e', 3, 3, 2.6, 2.6, YEL_C), ('e', 9, 3, 2.6, 2.6, YEL_C), ('e', 6, 4, 2.8, 2.6, YEL_C),
                   ('e', 11, 5, 2, 1.8, YEL_C)])], 'food_plums')
save([pile(14, 6, [('e', 2, 4, 2.2, 2, RAMON_C), ('e', 6, 3, 2.4, 2.4, RAMON_C), ('e', 10, 4, 2.4, 2.2, RAMON_C),
                   ('e', 8, 5, 2, 1.6, RAMON_C), ('e', 12, 5, 1.8, 1.5, RAMON_C)])], 'food_ramon')
save([pile(18, 7, [('r', 5, 3, 5.4, 3.2, CACAO_C), ('r', 12, 4, 5.4, 3.2, CACAO_C)])], 'food_cacao')
# round 22 (the panel: the anona's diagonal hatching read as a cut gem): a round fruit covered in rounded scales, each
# scale a lit cap over a dark crescent, in offset rows; a short brown stalk on top
def anona():
    w, h = 11, 10
    a = np.zeros((h + 2, w + 2, 4), np.uint8)
    li, ba, da = ANONA_C
    cx, cy, r = 6, 6.2, 4.6
    for y in range(h + 2):
        for x in range(w + 2):
            dx, dy = (x - cx) / r, (y - cy) / (r * 0.92)
            if dx * dx + dy * dy > 1:
                continue
            row = int(y - 2) // 2                      # scale rows two pixels tall, every other row offset by 1
            col = (x + (row % 2)) % 3
            c = ba
            if (y - 2) % 2 == 1 or col == 0: c = da    # the crescent under each scale and the seam between
            elif col == 1 and (y - 2) % 2 == 0: c = li # each scale's lit cap
            if dx + dy > 0.95: c = da                  # the shadow side
            a[y, x] = (*c, 255)
    for y, x in ((1, 6), (0, 7)):                      # the stalk
        a[y, x] = (*STALK_C, 255)
    filled = a[..., 3] > 0
    edge = np.zeros_like(filled)
    edge[1:] |= filled[:-1]; edge[:-1] |= filled[1:]; edge[:, 1:] |= filled[:, :-1]; edge[:, :-1] |= filled[:, 1:]
    a[edge & ~filled] = (*OUTLINE, 255)
    return a


STALK_C = (96, 70, 40)
save([anona()], 'food_anona')


# round 22 (the panel: the ridge's nance read as a yellow smudge, so the food beside the berries she mustn't eat went
# unseen and Energy ran out on the main route): a cluster of six round yellow cherries, each with a bright highlight
# up-left and an amber underside, thin stalks to a green leaf, drawn pixel by pixel on the game grid
NANCE_C = {'h': (255, 246, 196), 'l': (246, 214, 84), 'b': (224, 178, 40), 'd': (164, 112, 24),
           's': (110, 84, 44), 'g': (92, 128, 52), 'G': (60, 92, 36)}
def nance():
    w, h = 21, 12
    a = np.zeros((h + 2, w + 2, 4), np.uint8)
    def put(x, y, k):
        if 0 <= x < w and 0 <= y < h:
            a[y + 1, x + 1] = (*(OUTLINE if k == 'o' else NANCE_C[k]), 255)
    # the leaf at the back, then the stalks down to the back row
    for x, y in ((8, 0), (9, 0), (10, 0), (11, 0), (7, 1), (8, 1), (9, 1), (10, 1), (11, 1), (12, 1)):
        put(x, y, 'g' if x < 10 else 'G')
    for x, y in ((5, 1), (4, 2), (13, 1), (14, 2), (10, 2), (9, 3), (8, 3)):
        put(x, y, 's')
    # back row, then front: each cherry ringed in the outline first, so the one in front shows its edge
    for cx, cy in [(3, 5), (9, 5), (15, 5), (6, 9), (12, 9), (18, 9)]:
        for y in range(cy - 3, cy + 4):
            for x in range(cx - 3, cx + 4):
                d = (x - cx) ** 2 + (y - cy) ** 2
                if d > 8:
                    continue
                if d > 5:
                    put(x, y, 'o'); continue
                k = 'b'
                if (x - cx) + (y - cy) >= 2 or y - cy == 2: k = 'd'
                elif (x - cx) + (y - cy) <= -2: k = 'l'
                put(x, y, k)
        put(cx - 1, cy - 1, 'h')
    filled = a[..., 3] > 0
    edge = np.zeros_like(filled)
    edge[1:] |= filled[:-1]; edge[:-1] |= filled[1:]; edge[:, 1:] |= filled[:, :-1]; edge[:, :-1] |= filled[:, 1:]
    # round 23 (the panel: "the nance a sticker"): the outer edge is a dark olive brown, the shade of the grass and rock
    # it lies on gone dark, not the figures' near-black outline; build_adventure.py gives it a contact shadow
    a[edge & ~filled] = (*NANCE_EDGE, 255)
    return a


NANCE_EDGE = (58, 46, 22)
save([nance()], 'food_nance')
# Don Tito's tortillas on the shelter's table (round 17: the main route ran Energy down to one square at the gully with
# no food in sight): a stack wrapped in a cloth, the top tortilla's pale edge showing; one cell per game pixel
TORT_PIX = {'w': (232, 226, 206), 'W': (196, 188, 166), 'r': (172, 56, 44), 't': (226, 196, 128), 'T': (186, 150, 84),
            'k': (40, 30, 24)}
TORTILLAS = ['...kkkkkkkk...', '..kttttttttk..', '.kTtttttttTTk.', 'kwWrwWrwWrwWrk', 'kWrwWrwWrwWrwk',
             'kwWrwWrwWrwWrk', '.kkkkkkkkkkkk.']
save([pix(TORTILLAS, TORT_PIX)], 'food_tortillas')
beads = [('e', 7, 4, 7, 3.2, POD_C), ('e', 7, 3.6, 5.2, 1.8, ((84, 62, 40),) * 3)]
for i, (bx, by) in enumerate(((3, 3), (6, 4), (9, 3), (12, 4), (5, 2), (10, 2))):
    beads += [('e', bx, by, 1.2, 1.1, RED_C), ('dot', bx + (1 if i % 2 else 0), by, 1, 1, BLACK)]
save([pile(15, 7, beads)], 'poison_beads')
save([pile(15, 9, [('stem', 4, 8, 1, 4, STEM_C), ('stem', 10, 8, 1, 3, STEM_C), ('c', 4, 4, 4, 3.4, CAP_C),
                   ('c', 10, 5, 3.6, 3, CAP_C), ('stem', 13, 8, 0.5, 2, STEM_C), ('c', 13, 6, 2, 2, CAP_C)])],
     'poison_mushrooms')

# ── a carved block off the ruin's stair, tumbling (round 7, Dec 19 2026: the stair's warning was told, not shown) ─────
# polish round 8 (the Polish Lead: the old 12-pixel cool grey cube with four dark pits read as dice beside the painted
# tan-green treads): a slab the treads' own shape and colours, read off backgrounds/ruin.webp's stair (STAIR_C: the
# lit top face, the front face, its shade, the moss), 18x9 game pixels (a tread is about 20 wide), no holes in its
# face, just a crack. Frames 0-3: a quarter turn at a time, centred, for the tumble (sequence [0, 1, 2, 3]); frame 4
# lies flat and frame 5 lies askew (tipped about 15 degrees on a corner), both on the frame's foot, for the blocks left
# at rest at the stair's foot in the death.
STAIR_C = {'top': (173, 171, 138), 'face': (127, 127, 92), 'shade': (102, 101, 72), 'dark': (76, 78, 61),
           'moss': (79, 96, 52), 'moss_lit': (112, 132, 58)}


def stair_slab(angle=0.0, n=22, w=18, h=9, foot=False):
    """The slab turned `angle` degrees in an n x n frame (centred, or `foot`: resting on the frame's bottom row),
    sampled pixel by pixel from its face pattern and outlined after, so every edge is one whole pixel of ink."""
    import math
    t = math.radians(angle)
    ct, st = math.cos(t), math.sin(t)
    # the slab's corners turned, to find how low it reaches (for `foot`)
    cs = [((x - w / 2) * ct - (y - h / 2) * st, (x - w / 2) * st + (y - h / 2) * ct) for x in (0, w) for y in (0, h)]
    cy = n - 1.5 - max(c[1] for c in cs) if foot else n / 2
    cx = n / 2
    out = np.zeros((n + 2, n + 2, 4), np.uint8)
    for py in range(n):
        for px in range(n):
            dx, dy = px + 0.5 - cx, py + 0.5 - cy
            u, v = dx * ct + dy * st + w / 2, -dx * st + dy * ct + h / 2     # back into the slab's own pixels
            if not (0 <= u < w and 0 <= v < h):
                continue
            x, y = int(u), int(v)
            c = (STAIR_C['top'] if y < 2 else STAIR_C['dark'] if y == h - 1 else
                 STAIR_C['shade'] if x >= w - 3 or y == h - 2 else STAIR_C['face'])
            if y >= 2 and x in (6, 7) and 3 <= y <= 5 and (x == 6) == (y < 5):
                c = STAIR_C['dark']                                           # one crack down the face
            if (x + y < 6 and y < 3) or (x < 2 and y < 4):
                c = STAIR_C['moss_lit'] if (x + y) % 3 else STAIR_C['moss']  # moss on the top's back corner
            if x > w - 5 and y == 0:
                c = STAIR_C['moss']
            out[py + 1, px + 1] = (*c, 255)
    solid = out[..., 3] > 0
    # a turned edge leaves lone corner pixels (one solid neighbour or none): dropped, so the ink runs clean
    nb = np.zeros(solid.shape, int)
    nb[1:-1, 1:-1] = (solid[:-2, 1:-1].astype(int) + solid[2:, 1:-1] + solid[1:-1, :-2] + solid[1:-1, 2:])
    out[solid & (nb <= 1)] = 0
    solid = out[..., 3] > 0
    ring = np.zeros_like(solid)
    ring[1:-1, 1:-1] = ~solid[1:-1, 1:-1] & (solid[:-2, 1:-1] | solid[2:, 1:-1] | solid[1:-1, :-2] | solid[1:-1, 2:])
    out[ring] = (*OUTLINE, 255)
    return out[1:-1, 1:-1].copy()


# polish round 9 (the Polish Lead: "the next ten come down with me", and two blocks lay by her): frames 6 and 7 are a
# smaller block at rest (12x6), flat and tipped the other way, so the stair's foot reads as a spill of blocks
save([stair_slab(a) for a in (0, 90, 180, 270)] + [stair_slab(0, foot=True), stair_slab(-15, foot=True),
                                                  stair_slab(0, w=12, h=6, foot=True), stair_slab(12, w=12, h=6, foot=True)],
     'stone_block', frame_rate=10)


def stair_dust(k, n=4):
    """A low cloud of the stair's own dust, frame k of n: wider and thinner each frame, its pixels dropped in a
    fixed scatter from the edge in (whole pixels, the treads' top and face colours, outlined in nothing: dust)."""
    W, H = 44, 16
    out = np.zeros((H, W, 4), np.uint8)
    rx, ry = 9 + 11 * k / (n - 1), 4 + 3 * k / (n - 1)
    keep = 1.1 - 0.5 * k / (n - 1)
    rnd = np.random.default_rng(7)
    noise = rnd.random((H, W))
    for y in range(H):
        for x in range(W):
            d = ((x + 0.5 - W / 2) / rx) ** 2 + ((y + 0.5 - (H - 1 - ry)) / ry) ** 2
            if d < 1 and noise[y, x] < keep * (1.15 - d):
                out[y, x] = (*(STAIR_C['top'] if y < H - 1 - ry else STAIR_C['face']), 255)
    return out


save([stair_dust(k) for k in range(4)], 'stair_dust', frame_rate=6, loop=False)

# ── the crocodile's attack (owner, Dec 19 2026: "as soon as they get anywhere close to it, have a crocodile actually
# pop out as a sprite. And death."): a hero sprite set (`croc_attack`) played where she stands on the reservoir's bank
# (play_pose sprite_set), so it lands beside her wherever she stops. The croc is Gemini's (sprites/raw/croc_attack.png,
# prompts/croc_attack.txt, one call): a bow wave, the burst with its jaws open, the snap, the crash back in a fountain
# of spray, the spray falling. Drawn facing right, mirrored here so it comes from the water at her right and lunges
# left at her; read at a step that makes the burst about 80 game pixels tall (she is 87), its waterline set 14 pixels
# above her feet (the pond's edge behind her on the bank). Frames: she stands as the wave comes (twice, nearer), the
# burst, the snap with her toppling into its jaws (the faint's third frame), the crash and the spray with her gone,
# then the rings on the water, held under the card.
CA_RAW = 'sprites/raw/croc_attack.png'
ca_rgb, ca_mask = S.keyed(CA_RAW)
ca_mask[405:411] = False                     # the two waterlines Gemini drew right across the sheet
ca_mask[706:] = False
CA_CUT = (405, 706)                          # each row's waterline: the figures end on it
ca = S.components(ca_mask, 800, None, 6)
assert len(ca) == 5, len(ca)
# in reading order by each figure's waterline (row), then left to right: the low bow wave starts lower than the burst
ca = sorted(ca, key=lambda p: (p[0][0].stop > 450, p[0][1].start))
CA_STEP = (CA_CUT[0] - ca[1][0][0].start) / 80          # the burst, 80 game pixels tall


def read_open(rgb, piece, step, cut):
    """read() for spray: no holes filled (the gaps between drops stay open), cut at the row's waterline."""
    sl, own = piece
    own = own.copy()
    own[max(0, cut - sl[0].start):] = False
    crop = S.rgba(rgb, sl, own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))))


ca_cells = [S.mirror(read_open(ca_rgb, p, CA_STEP, CA_CUT[1] if p[0][0].stop > 450 else CA_CUT[0])) for p in ca]
WATERLINE = 14
nell_side = idle[1][0]
nfx, nfy = S.feet_xy(nell_side)
topple = fall[2]
tfx, tfy = ground_x(topple, 0.55)
# (cell, left edge x from her feet, bottom y above her feet): the croc's pieces sit on the waterline
# polish round 4 (the Polish Lead: the croc reared over a Nell standing idle, arms at her sides): from the burst she
# recoils from it, leaning back from the water (the sick sheet's recoil, read as the bite's is below), drawn in front
# of it: the jaws rise behind her near shoulder, not over her face
_sk_rgb, _sk = figures('sprites/raw/nell_sick.png')
CROC_FLINCH = read(_sk_rgb, _sk[5], h(_sk[0]) / (HERO_H - 2))
ffx, ffy = S.feet_xy(CROC_FLINCH)
CA_FRAMES = [
    [(nell_side, -nfx, 0), (ca_cells[0], 44, WATERLINE)],
    [(nell_side, -nfx, 0), (ca_cells[0], 24, WATERLINE)],
    [(nell_side, -nfx, 0), (ca_cells[0], 8, WATERLINE)],
    [(ca_cells[1], 0, WATERLINE), (CROC_FLINCH, -ffx, 0)],      # she is on the bank in front of the water it leaves
    [(topple, -tfx, 0), (ca_cells[2], -26, WATERLINE)],
    [(ca_cells[3], -24, WATERLINE)],
    [(ca_cells[4], -14, WATERLINE)],
]
RINGS = pix(SPLASH[2], CROC_PIX)
CA_FRAMES.append([(RINGS, -RINGS.shape[1] // 2 + 4, WATERLINE - 4)])


def foot_row(c):
    """The row below the lowest opaque pixel: where a piece stands."""
    return int(np.nonzero((c[..., 3] > 0).any(1))[0][-1]) + 1


reach = max(max(abs(x), abs(x + c.shape[1])) for f in CA_FRAMES for c, x, _ in f)
top = max(foot_row(c) + y for f in CA_FRAMES for c, _, y in f)
CAW, CAH = 2 * int(np.ceil(reach)) + 2, int(top) + 1
attack = []
for f in CA_FRAMES:
    cell = np.zeros((CAH, CAW, 4), np.uint8)
    for c, x, y in f:
        S.paste(cell, c, int(round(CAW / 2 + x)), CAH - y - foot_row(c))
    attack.append(cell)
order = [0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 7]   # polish round 4: her recoil held half a second
save([[attack[i] for i in order]], 'nell_croc_attack', frame_rate=8, loop=False, directions=['right'])
POSES['croc_attack'] = {'frame_width': CAW, 'frame_height': CAH, 'frames': len(order), 'snap_frame': order.index(4)}

# ── every death its own moment (owner, Dec 19 2026: "those little one-off animations are what give these games their
# charm"): hero sprite sets played where she stands (play_pose sprite_set), each frame with her spot at its bottom
# centre, the hazard composed beside her where it acts on her. Five Gemini sheets (prompts/nell_sick.txt,
# nell_slip.txt, nell_flounder.txt, snake_strike.txt, vulture.txt), read on their own grids at her size; the water
# and mud she goes into, the blue bead of a dying flame and the dropped torch are drawn here.
def stage(frames, name, fps, sizes_from=None):
    """frames: [[(cell, x_left, y_bottom), ...], ...] (x from her spot, y above it, game pixels); one sheet."""
    reach = max(max(abs(x), abs(x + c.shape[1])) for f in frames for c, x, _ in f)
    top = max(foot_row(c) + y for f in frames for c, _, y in f)
    w, hgt = 2 * int(np.ceil(reach)) + 2, int(top) + 1
    out = []
    for f in frames:
        cell = np.zeros((hgt, w, 4), np.uint8)
        for c, x, y in f:
            S.paste(cell, c, int(round(w / 2 + x)), hgt - int(round(y)) - foot_row(c))
        out.append(cell)
    save([out], name, frame_rate=fps, loop=False, directions=['right'])
    POSES[name.replace('nell_', '')] = {'frame_width': w, 'frame_height': hgt, 'frames': len(out)}
    return out


def on_feet(c):
    return (c, -S.feet_xy(c)[0], 0)


def on_ground(c, frac):
    return (c, -ground_x(c, frac)[0], 0)


def centre_x(c):
    """x of the middle of the figure's central column band: a raised arm doesn't pull it sideways."""
    al = c[..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    return (xs[0] + xs[-1]) / 2


def head_top(piece):
    """The top of her head in a raw figure: the first row of the figure's middle fifth of columns (arms are at the sides)."""
    sl, own = piece
    cols = own.any(0).nonzero()[0]
    mid = own[:, int(cols[0] + 0.4 * (cols[-1] - cols[0])):int(cols[0] + 0.6 * (cols[-1] - cols[0])) + 1]
    return sl[0].start + int(mid.any(1).nonzero()[0][0])


def recolour(c, pal):
    """Each opaque pixel to the palette colour nearest its brightness (dark → light)."""
    out = c.copy()
    al = out[..., 3] > 0
    lum_ = out[..., :3].astype(int).sum(2)
    idx = np.clip((lum_ - lum_[al].min()) * len(pal) // max(1, np.ptp(lum_[al]) + 1), 0, len(pal) - 1)
    for i, col in enumerate(pal):
        out[al & (idx == i), :3] = col
    return out


# the sick sheet: eating, hands at her throat, doubled over, on her knees, curled on her side, recoiling from a bite
sk_rgb, sk = figures('sprites/raw/nell_sick.png')
assert len(sk) == 6, len(sk)
k_sk = h(sk[0]) / (HERO_H - 2)
sick = [read(sk_rgb, p, k_sk) for p in sk]
EAT, THROAT, DOUBLED, KNEES, CURLED, RECOIL = sick
SICK_TAIL = [[on_feet(DOUBLED)], [on_feet(DOUBLED)], [on_ground(KNEES, 0.6)], [on_ground(KNEES, 0.6)],
             [on_ground(CURLED, 0.5)]]
stage([[on_feet(EAT)], [on_feet(EAT)], [on_feet(EAT)], [on_feet(THROAT)], [on_feet(THROAT)], *SICK_TAIL],
      'nell_poisoned', 3)
stage([[on_feet(THROAT)], [on_feet(THROAT)], *SICK_TAIL], 'nell_sicken', 3)

# the slip: boots skidding, falling back, upside down, dropping feet first with her arms up (read at her height from
# the top of her head to her boots in the last, standing straight)
sl_rgb, sl_p = figures('sprites/raw/nell_slip.png')
assert len(sl_p) == 4, len(sl_p)
k_sl = (sl_p[3][0][0].stop - head_top(sl_p[3])) / (HERO_H - 2)
SKID, BACK, UPSIDE, DROP = [read(sl_rgb, p, k_sl) for p in sl_p]
stage([[on_feet(SKID)], [on_feet(SKID)], [(BACK, -centre_x(BACK), 6)]], 'nell_slip', 6)
stage([[(UPSIDE, -centre_x(UPSIDE), 0)], [(DROP, -centre_x(DROP), 0)], [(BACK, -centre_x(BACK), 0)]],
      'nell_tumbling', 6)
stage([[(BACK, -centre_x(BACK), 0)]], 'nell_slide', 0)
LYING = fall[3]
stage([[on_ground(LYING, 0.42)]], 'nell_landed', 0)


def landed_dazed():
    """Polish round 9 (the Polish Lead: at the foot of the ruin's stair her face read calm, almost smiling, under a
    death card): her eyes shut and her mouth a flat line, in whole pixels on her own frame. The open eyes are the two
    dark two-pixel marks at columns 92 and 94, rows 9-10 (checked dark before they are changed); each becomes skin over
    a dark lid line, and the dotted curve of the mouth on row 14 one straight dark line."""
    a = np.asarray(Image.open('sprites/nell_landed.png').convert('RGBA')).copy()
    for x in (92, 94):
        assert a[9, x, :3].sum() < 120 and a[10, x, :3].sum() < 120, ('the eyes moved', x)
        a[9, x, :3], a[10, x, :3] = (0xe1, 0x91, 0x5c), (0x4a, 0x1e, 0x18)
    for x in (93, 94, 95):
        a[14, x, :3] = (0x5a, 0x22, 0x1c)
    a[14, 97, :3] = a[15, 93, :3] = a[15, 95, :3] = (0xa2, 0x59, 0x46)
    Image.fromarray(a).save('sprites/nell_landed.png')


landed_dazed()

# caught and pulled under (the brown river, the gully's mud): her front-on struggle cut at a waterline that rises up
# her, a ragged band of foam or mud along it, then only a hand, then the rings
fl_rgb, fl = figures('sprites/raw/nell_flounder.png')
assert len(fl) == 3, len(fl)
k_fl = h(fl[0]) / (HERO_H - 2)
BALANCE, ARMS_UP, ONE_ARM = [read(fl_rgb, p, k_fl) for p in fl]
FOAM = [(214, 204, 170), (176, 160, 118), (132, 112, 76)]
MUD = [(124, 92, 58), (96, 70, 42), (70, 50, 30)]


def under(c, frac, band, rng):
    """The part of figure c above a waterline `frac` of its height up (how deep she is in), a ragged band along it."""
    al = c[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    cut = ys[-1] + 1 - int(round(frac * (ys[-1] + 1 - ys[0])))
    top = c[:cut].copy()
    xs = np.nonzero(al[max(ys[0], cut - 3):cut].any(0))[0]
    x0, x1 = (xs[0] - 4, xs[-1] + 5) if len(xs) else (c.shape[1] // 2 - 4, c.shape[1] // 2 + 4)
    out = np.zeros((cut + 3, c.shape[1] + 8, 4), np.uint8)
    out[:cut, 4:4 + c.shape[1]] = top
    for x in range(x0 + 4, x1 + 4):
        for y in range(cut - int(rng.integers(0, 2)), cut + 2 + int(rng.integers(0, 2))):
            if 0 <= x < out.shape[1] and 0 <= y < out.shape[0]:
                out[y, x] = (*band[int(rng.integers(0, 3))], 255)
    return S.crop_to_content(out)


def rings(band, w=24):
    a = np.zeros((4, w, 4), np.uint8)
    for x in range(w):
        if (x % 5) != 2:
            a[1 + (x // 6) % 2, x] = (*band[(x // 3) % 2], 255)
    return a


def pulled_under(band, name, seed):
    rng = np.random.default_rng(seed)
    fr = [under(BALANCE, 0.25, band, rng), under(ARMS_UP, 0.45, band, rng), under(ARMS_UP, 0.6, band, rng),
          under(ONE_ARM, 0.72, band, rng), under(ONE_ARM, 0.88, band, rng)]
    # polish round 5 (the Polish Lead: she was under in 2 s and the empty bank or bar held 4-5 s to the card): no rings
    # after her: the set ends on her hand going under, which the death holds under the card
    frames = [[(f, -f.shape[1] / 2, -2)] for f in fr]
    return stage(frames, name, 3)


pulled_under(FOAM, 'nell_swept', 3)
pulled_under(MUD, 'nell_mired', 5)

# the barba amarilla's strike, beside her at the driftwood: it rears, strikes at her, she recoils clutching her arm
# and goes down; the snake slides off behind her. Gemini drew it facing right: mirrored, so it strikes left at her
# from her right (the set is mirrored again when she faces left)
sn_rgb, sn_mask = S.keyed('sprites/raw/snake_strike.png')
sn = sorted(S.components(sn_mask, 3000, None, 6), key=lambda p: (p[0][0].start > 360, p[0][1].start))
assert len(sn) == 5, len(sn)
k_sn = h(sn[0]) / 22                                   # coiled and reared: 22 game pixels, about her knee
COIL, STRIKE, DRAWBACK, REAR, SLIDE = [S.mirror(read(sn_rgb, p, k_sn)) for p in sn]
SNX = 14                                                # the coil's near edge, from her spot
SNY = 8                                                 # the snake lies a little up the gravel behind her spot
# polish round 4 (the Polish Lead: "I reach past it" over a Nell who stood up off her kneel to be bitten): the bite
# starts on her kneel, reaching (the kneel set's own frame, placed as the set draws it: bottom centre on her spot), so
# the play_pose's kneel step runs straight into it; struck there, she clutches her arm on her knees and curls up
KNEEL_AT = (POSE_CROPS['kneel'], -POSE_CROPS['kneel'].shape[1] / 2, 0)
BITE = [
    [KNEEL_AT, (COIL, SNX, SNY)],
    [KNEEL_AT, (STRIKE, SNX + COIL.shape[1] - STRIKE.shape[1] + 2, SNY)],
    [KNEEL_AT, (DRAWBACK, SNX + 6, SNY)],
    [on_ground(KNEES, 0.6), (DRAWBACK, SNX + 6, SNY)],
    [on_ground(KNEES, 0.6), (SLIDE, SNX + 14, SNY)],
    [on_ground(KNEES, 0.6), (SLIDE, SNX + 24, SNY)],
    [on_ground(KNEES, 0.6)],
    [on_ground(CURLED, 0.5)],
]
stage(BITE, 'nell_bitten', 4)
POSES['bitten']['snake'] = [SNX + COIL.shape[1] / 2, SNY]     # the coil's middle and its ground, from her spot


# round 23 (the panel: the snake under the driftwood read as a slug, 11 game pixels of hand-drawn coil): the resting
# snake is the strike sheet's own coil (22 pixels tall, head up, the yellow chin out), its forked tongue flicking in
# two frames of eleven; the sheet carries four more columns, the snake drawn back into its S with the tongue going,
# played once (play_animation `frames`) as it shows itself to her first reach (build_adventure.py SNAKE_REARS); the
# idle loop is the first eleven (`sprite.sequence`)
def with_tongue(c, out=2):
    """The forked tongue out of the head: the leftmost pixel of the head's rows (the top half), two red pixels
    beyond it and a fork."""
    a = np.pad(c, ((1, 1), (3, 0), (0, 0)))
    al = a[..., 3] > 0
    top = int(a.shape[0] * 0.55)
    ys, xs = np.nonzero(al[:top])
    i = int(np.argmin(xs))
    y, x = int(ys[i]) + 1, int(xs[i])
    red, dark = (204, 40, 36), (120, 20, 24)
    if out:
        for k in range(1, out + 1):
            a[y, x - k] = (*red, 255)
        a[y - 1, x - out - 1] = (*dark, 255)
        a[y + 1, x - out - 1] = (*dark, 255)
    return a


(*_sn_cells,), SNW, SNH = S.cells([with_tongue(COIL, 0), with_tongue(COIL), with_tongue(DRAWBACK, 1),
                                   with_tongue(DRAWBACK)], anchor='feet', pad=1)
_rest, _flick, _back, _back_flick = _sn_cells
save([_rest] * 9 + [_flick] * 2 + [_back, _back_flick, _back, _back_flick], 'snake', frame_rate=4)
SNAKE_SLIDE = S.cells([read(sn_rgb, sn[4], k_sn)], anchor='feet', pad=1)[0][0]   # stretched out, head to the right
save([SNAKE_SLIDE], 'snake_slide', frame_rate=0)

# bad air: the torch's flame shrinks to a blue bead, she sways and goes down, the torch on the ground beside her
def FLAME(c):
    """The torch's flame: bright orange and yellow at the top of the frame, right of her hand (not her face or arm)."""
    m = (c[..., 3] > 0) & (c[..., 0] > 190) & (c[..., 1] > 90) & (c[..., 2] < 140)
    m[int(c.shape[0] * 0.4):] = False
    m[:, :int(c.shape[1] * 0.7)] = False
    return m


tp = torch_pose.copy()
fl_m = FLAME(tp)
_lab, _n = ndimage.label(ndimage.binary_dilation(fl_m, iterations=1))
fl_m &= _lab == 1 + int(np.argmax(ndimage.sum(fl_m, _lab, range(1, _n + 1))))   # the flame itself, not the lit stick
fy = np.nonzero(fl_m.any(1))[0]
blue = tp.copy()
fx = np.nonzero(fl_m.any(0))[0]
x0, x1, base = fx[0] - 2, fx[-1] + 3, fy[-1]
blue[:base - 1, x0:x1] = 0                          # the flame and its sparks gone, down to the top of the stick
bx = int(round((fx[0] + fx[-1]) / 2))
blue[base - 3:base, bx - 1:bx + 2] = (110, 160, 255, 255)    # a blue bead where the flame stood
blue[base - 1, bx - 1:bx + 2, :3] = (60, 96, 220)
DROPPED = pix(['......BB', 'cccccCbB', 'kcccccc.'], {'c': (120, 82, 46), 'C': (86, 58, 32), 'k': (60, 40, 24),
                                                    'B': (110, 160, 255), 'b': (60, 96, 220)})
torch_frames = [[on_feet(tp)], [on_feet(tp)], [on_feet(blue)], [on_feet(blue)]]
fall_frames = [[on_ground(fall[0], 0.5), (DROPPED, 12, 0)], [on_ground(fall[1], 0.62), (DROPPED, 12, 0)],
               [on_ground(fall[2], 0.55), (DROPPED, 14, 0)], [on_ground(fall[3], 0.42), (DROPPED, 16, 0)]]
stage(torch_frames + fall_frames, 'nell_dead_air', 3)

# the second dry-out: she goes down, and a black vulture glides in and lands by her head, patient
vu_rgb, vu = figures('sprites/raw/vulture.png', 3000)
assert len(vu) == 4, len(vu)
k_vu = h(vu[3]) / 30                                    # standing: 30 game pixels
GLIDE, FLAP, LAND, PERCH = [read(vu_rgb, p, k_vu) for p in vu]
DRY = [[on_ground(fall[i], f)] for i, f in enumerate((0.5, 0.62, 0.55, 0.42))]
lie = on_ground(fall[3], 0.42)
DRY += [[lie], [lie, (GLIDE, 64, 70)], [lie, (GLIDE, 52, 52)], [lie, (FLAP, 44, 30)], [lie, (FLAP, 40, 14)],
        [lie, (LAND, 38, 3)], [lie, (PERCH, 36, 0)], [lie, (PERCH, 36, 0)]]
stage(DRY, 'nell_dry_out', 3)

# ── the forest's creatures with a job (round 12, the World Builder: "one creature with a job in each quiet room"):
# one Gemini sheet (prompts/creatures.txt, $0.067, first try), fourteen figures in two rows, every one facing RIGHT
# (the engine's own way: move_object's "left" mirrors it), each read on the sheet's own grid at its size in the game
# (game pixels tall, a set read at one step so its frames match): a toucan on the canopy branch, a kingfisher at the
# falls, egrets on the river, a hummingbird at the crash's heliconia, a vulture on the swath's snapped tops, howlers on
# the ridge, an agouti in the chicle grove, coatis in the ruin, peccaries at the spring pool
cr_rgb, cr = figures('sprites/raw/creatures.png', 800)
assert len(cr) == 15, len(cr)
_cy = lambda p: (p[0][0].start + p[0][0].stop) / 2
_top = sorted((p for p in cr if _cy(p) < 330), key=lambda p: p[0][1].start)
_bot = sorted((p for p in cr if _cy(p) >= 330), key=lambda p: p[0][1].start)
CR = dict(zip(['toucan', 'toucan_hop', 'kingfisher', 'kingfisher_dive', 'egret', 'hummingbird', 'vulture_perch'], _top))
CR.update(zip(['howler', 'howler_roar', 'agouti', 'coati_b', 'agouti_run', 'coati_c', 'coati_a', 'peccary'], _bot))
assert len(CR) == 15


def creature(names, tall, of=None):
    """Read `names` at one step: `of` (default the first) comes out `tall` game pixels high."""
    step = h(CR[of or names[0]]) / tall
    return [read(cr_rgb, CR[n], step) for n in names]


def feet_pad(cells, w=None, hgt=None):
    """Cells on one canvas, bottom-centre aligned (their feet on the frame's foot, centred)."""
    w = w or max(c.shape[1] for c in cells)
    hgt = hgt or max(c.shape[0] for c in cells)
    out = []
    for c in cells:
        a = np.zeros((hgt, w, 4), np.uint8)
        S.paste(a, c, (w - c.shape[1]) // 2, hgt - c.shape[0])
        out.append(a)
    return out


def bob(cell, up=1):
    """The same cell lifted `up` pixels (a hover, a trot's bounce): one row of air below it. The cell needs `up` empty
    rows on top (headroom()): round 13's Polish Lead found the toucan's and the peccary's lifted frames cut at the top."""
    assert not cell[:up, :, 3].any(), 'bob() would cut the top off: give the cell headroom() first'
    a = np.zeros_like(cell)
    a[:-up] = cell[up:]
    return a


def headroom(cells, n=1):
    """Cells with `n` empty rows on top, so a bob() keeps every pixel (the feet stay on the frame's foot)."""
    return [np.pad(c, ((n, 0), (0, 0), (0, 0))) for c in cells]


def nudge(cell, box, dx=0, dy=0, keep=False):
    """An idle frame from the resting one (round 13, the World Builder: "the creatures are statues"): the pixels in
    `box` (x0, y0, x1, y1) moved dx, dy whole pixels, pasted over what's around them, nothing resampled. A head
    dipped a row to root or nibble, a tail tip flicked, a head turned. keep=True leaves the old pixels under the moved
    ones (a wing lifted a row stretches rather than leaving a gap at its foot)."""
    x0, y0, x1, y1 = box
    a = cell.copy()
    part = cell[y0:y1, x0:x1].copy()
    if not keep:
        a[y0:y1, x0:x1] = 0
    S.paste(a, part, x0 + dx, y0 + dy)
    return a


WING_BLUR = (198, 226, 208)                      # the wings a pale smear above the back (round 14)


def wing_blur(bird):
    """The hovering bird with its wings a blur (round 14, the Polish Lead: "a speck over dark earth"): the cell one row
    taller, a pale pixel above the back's top in the middle third of the bird, so the hover flickers like wings.
    Returns (still, blurred), both on the taller cell, so the two frames stand on the same feet."""
    still = np.pad(bird, ((1, 0), (0, 0), (0, 0)))
    blur = still.copy()
    al = still[..., 3] > 0
    w = bird.shape[1]
    for x in range(w // 3, w - w // 3):
        ys = np.nonzero(al[:, x])[0]
        if len(ys) and ys[0] > 0:
            blur[ys[0] - 1, x] = (*WING_BLUR, 255)
    return still, blur


def hummer_loop(bird, w=45, h=22, a=(11, 13), b=(21, 5)):
    """The crash room's hummingbird (round 13, the Director: "a hummingbird on the ferns, nowhere near a flower"):
    one loop on a canvas laid over the right-hand pair of red heliconias at the foot of the crash room (its top-left
    at painting pixel (52, 204), build_adventure.py places it there): hovering over the small flower's bracts facing
    right (a), darting up to hover over the tall flower's top bracts facing left (b), and back. Round 14 (the Polish
    Lead: "a speck over dark earth"): both hovers sit IN FRONT of the red bracts (the red is the read: painting pixels
    (63, 218) and (73, 210)), and the wings blur on every other frame (wing_blur). A hover is the bird bobbing a pixel;
    the dart arcs between the bracts. Stateless: no move_object, so it adds nothing to the proof."""
    still, blur = wing_blur(bird)
    fstill, fblur = S.mirror(still), S.mirror(blur)

    def at(cell, x, y):
        c = np.zeros((h, w, 4), np.uint8)
        S.paste(c, cell, x, y)
        return c

    hover = lambda s, bl, x, y: [at(bl if i % 2 else s, x, y - (i % 2)) for i in range(14)]
    dart = [(14, 10), (17, 6), (19, 4)]
    return (hover(still, blur, *a) + [at(blur, x, y) for x, y in dart] + hover(fstill, fblur, *b)
            + [at(fblur, x, y) for x, y in dart[::-1]])


# the resting sheets are idle sheets (round 13): frame 0 the rest, the others a head or a tail moved a pixel
# (nudge()); build_adventure.py plays them as a slow sprite.sequence, mostly the rest frame, so each one breathes
TOUCAN, TOUCAN_HOP = headroom(feet_pad(creature(['toucan', 'toucan_hop'], 26)), 2)
save([TOUCAN] * 9 + [bob(TOUCAN)], 'toucan', frame_rate=4)                 # it shifts its weight now and then
save([TOUCAN_HOP, bob(TOUCAN_HOP, 2)], 'toucan_fly', frame_rate=6)
HOWL, ROAR = feet_pad(creature(['howler', 'howler_roar'], 20))
save([HOWL, ROAR], 'howler', frame_rate=4)                                  # sprite.sequence picks when it roars
AGOUTI, AGOUTI_RUN = headroom(feet_pad(creature(['agouti', 'agouti_run'], 11)))
save([AGOUTI, nudge(AGOUTI, (13, 1, 19, 8), dy=1)], 'agouti', frame_rate=4)  # it nibbles: the head down a row
save([AGOUTI_RUN, bob(AGOUTI_RUN)], 'agouti_run', frame_rate=10)
COATI = feet_pad(creature(['coati_a', 'coati_b', 'coati_c'], 20))
save([COATI[0], nudge(COATI[0], (13, 9, 19, 15), dy=1), nudge(COATI[0], (0, 0, 4, 6), dx=1)], 'coati',
     frame_rate=4)                                                           # the snout down to root; the tail tip
save([COATI[1], COATI[0], COATI[2], COATI[0]], 'coati_walk', frame_rate=6)
# round 15 (the Designer: "piglets or big rats"): read at a coarser step, 20 game pixels tall (was 12), so each stands
# about 30% of Nell's height at its depth, as a collared peccary stands to a grown woman; still whole pixels, no picture
PECCARY_TALL = 20
PECCARY, = headroom(creature(['peccary'], PECCARY_TALL))
_pw = PECCARY.shape[1]
save([PECCARY, nudge(PECCARY, (_pw * 13 // 18, 1, _pw * 17 // 18 + 1, PECCARY_TALL * 3 // 4), dy=1)], 'peccary',
     frame_rate=4)                                                           # rooting: the snout (its front) down a row
save([PECCARY, bob(PECCARY)], 'peccary_trot', frame_rate=8)
EGRET, = headroom(creature(['egret'], 22))
save([EGRET] * 7 + [bob(EGRET)], 'egret', frame_rate=2)
HUMMER, = creature(['hummingbird'], 8)
save(hummer_loop(HUMMER), 'hummingbird', frame_rate=8)                       # feeding at two heliconia bracts
VULTURE, = creature(['vulture_perch'], 18)
save([VULTURE, nudge(VULTURE, (6, 0, 12, 3), dx=-1), nudge(VULTURE, (0, 3, 7, 12), dy=-1, keep=True)], 'vulture_perch',
     frame_rate=4)                                                           # it turns its head; it hunches a wing
save(feet_pad([read(vu_rgb, vu[0], h(vu[3]) / 14), read(vu_rgb, vu[1], h(vu[3]) / 14)]), 'vulture_fly', frame_rate=4)  # the dry-out's vulture, at the perched one's size

# the egrets lifting off the bar when the fire catches: a white egret in flight, wings up and down, neck folded and
# legs trailing, drawn here one cell per game pixel (the sheet has none in flight)
EGRET_FLY = [['......GG........', '.......GGG......', '........GgG.....', '.........GGG....',
              'kk..GGGGGGGGGYY.', '..kkgGGGGGGg....', '................', '................'],
             ['................', '................', '................', 'kk..GGGGGGGGGYY.',
              '..kkgGGGGGGGg...', '........GgG.....', '.......GGG......', '......GG........']]


def outlined(rows, pal):
    a = pix(rows, pal)
    a = np.pad(a, ((1, 1), (1, 1), (0, 0)))
    al = a[..., 3] > 0
    ring = ndimage.binary_dilation(al) & ~al
    a[ring] = (*OUTLINE, 255)
    return a


save([outlined(f, {'k': OUTLINE, 'G': (240, 240, 232), 'g': (190, 200, 206), 'Y': (232, 190, 60)}) for f in EGRET_FLY],
     'egret_fly', frame_rate=8)

# the kingfisher at the falls: perched on the lip for four seconds, then straight down the falls head first and out
# of sight, then back up, the whole loop on one tall sheet (pass_through: a plain hotspot at the perch takes clicks)
KF, KF_DIVE = creature(['kingfisher', 'kingfisher_dive'], 9)
KF_RISE = KF_DIVE[::-1].copy()                                               # the dive the other way: shooting back up
KF_W, KF_H = max(KF.shape[1], KF_DIVE.shape[1]) + 2, 108


def kf_at(cell, down):
    a = np.zeros((KF_H, KF_W, 4), np.uint8)
    if down is not None:
        S.paste(a, cell, (KF_W - cell.shape[1]) // 2, min(KF_H - cell.shape[0], KF.shape[0] - cell.shape[0] + down))
    return a


KF_LOOP = ([kf_at(KF, 0)] * 40 + [kf_at(KF_DIVE, d) for d in (2, 14, 34, 62, 96)] + [kf_at(KF, None)] * 12
           + [kf_at(KF_RISE, d) for d in (54, 18)] + [kf_at(KF, 0)])
save(KF_LOOP, 'kingfisher_dive', frame_rate=10)

# ── a second living thing in the rooms that had one (round 13, the World Builder: Ground Rule 13's two moving things
# in every walking room), drawn here one cell per game pixel, each stateless (it answers where it is and never
# leaves, so it adds nothing to the proof). Round 14 (the Critic, Designer and Polish Lead: "specks nobody will
# see"): each one now does something that reads at 100%, still in whole game pixels: the bat drops off the arch and
# flutters a figure-eight in the dark mouth, the ants carry leaf scraps big enough to see along a longer lit stretch
# of the log, and the anole sits on the altar's rim against the dark trees and pumps a big red dewlap. Each sheet's
# sidecar carries its `anchor` (bottom-centre, game units), so build_adventure.py places it where it was drawn.
def anchor_of(x0, y0, w, h):
    """A canvas whose top-left is painting pixel (x0, y0), w x h: its bottom-centre in 960x720 game units."""
    return (2 * x0 + w, round((y0 + h) * 720 / 270, 1))


BAT_PIX = {'k': (40, 32, 30), 'B': (74, 58, 52), 'b': (132, 100, 76), 'e': (226, 206, 150)}
BAT = [['...k.k...', '...BBB...', '..BbbbB..', '..BbbbB..', '..BbbbB..', '..BbbbB..', '...BbB...', '...beb...',
        '...b.b...'],
       ['...k.k...', '...BBBB..', '..BbbbBBB', '..BbbbBBB', '..BbbbBB.', '..BbbbB..', '...BbB...', '...beb...',
        '...b.b...'],
       ['...k.k...', '...BBB...', '..BbbbB..', '..BbbbB..', '..BbbbB..', '..BbbbB..', '...BbB...', '...bbe...',
        '...b.b...']]
# in flight, 14 wide (round 15, the Critic and Polish Lead: "a tan boomerang"): a dark brown-black membrane with a
# scalloped trailing edge, the torch lighting only the wings' leading edges, two ear pixels and a 2x3 body; wings up,
# spread, down
# Round 16 (the Polish Lead: "the dark body sinks into the cave's dark; at 100% it is still two tan strokes"): the
# membrane lifted one value step toward the cave's own cool rim light (a blue-grey, about L 62 against the mouth's 26),
# the body kept the darkest thing in it, and a one-pixel near-black outline only where the bat crosses the lit arch
# (bat_loop reads the painting under each frame), so the shape reads against both the dark mouth and the lit stone
BAT_FLY_PIX = {'k': (20, 16, 18), 'B': (40, 32, 34), 'M': (62, 62, 80), 'L': (156, 116, 82)}
BAT_EDGE, BAT_EDGE_LIT = (14, 12, 16), 58     # the outline's colour; painting luminance above which stone counts as lit (the floor's dither dots are 45-55)
BAT_FLY = [['L............L', 'ML..........LM', '.ML..k..k..LM.', '..MLLkBBkLLM..', '...MMMBBMMM...',
            '....M.BB.M....', '..............'],
           ['..............', '.....k..k.....', 'LLLLLkBBkLLLLL', '.MMMMMBBMMMMM.', '..M.MMBBMM.M..',
            '..............', '..............'],
           ['.....k..k.....', '....LkBBkL....', '...LMMBBMML...', '..LMM.BB.MML..', '.LMM......MML.',
            '.M.M......M.M.', '..............']]
BAT_AT, BAT_W, BAT_H, BAT_ROOST = (200, 80), 80, 40, (34, 0)   # the canvas over the arch; the roost: painting (234, 80)


def bat_loop():
    """The cave bat's loop on one canvas over the arch's mouth: three hanging frames (asleep, a wing let out, its head
    turned) at the roost, then a flight: it drops off the lip, flaps a figure-eight in the dark mouth below (wings up,
    spread, down, spread) and hangs itself up again. Frames 0-2 hang, 3 on fly; build_adventure.py's sequence picks
    when (a pass-through prop: a plain hotspot at the roost takes the clicks)."""
    hang = [pix(f, BAT_PIX) for f in BAT]
    fly = [pix(f, BAT_FLY_PIX) for f in BAT_FLY]
    flap = [fly[0], fly[1], fly[2], fly[1]]
    room = np.asarray(Image.open('backgrounds/cave.webp').convert('RGB')).astype(int)
    k = room.shape[1] // 480                                        # painting pixels per game pixel (exact: 4)
    x0, y0 = BAT_AT
    under = room[y0 * k:(y0 + BAT_H) * k:k, x0 * k:(x0 + BAT_W) * k:k]   # the painting under the canvas, game pixels
    lit = (under @ np.array([0.3, 0.59, 0.11])) > BAT_EDGE_LIT

    def at(cell, x, y, edge=False):
        c = np.zeros((BAT_H, BAT_W, 4), np.uint8)
        S.paste(c, cell, x, y)
        if edge:                                                    # the outline, only over lit stone
            body = c[..., 3] > 0
            ring = ndimage.binary_dilation(body) & ~body & lit
            c[ring] = (*BAT_EDGE, 255)
        return c

    rx, ry = BAT_ROOST
    frames = [at(h, rx, ry) for h in hang]
    path = [(38, 7), (38, 12)]                                      # off the lip, wings opening
    path += [(round(40 + 28 * np.sin(2 * np.pi * k / 24)), round(22 + 9 * np.sin(4 * np.pi * k / 24)))
             for k in range(24)]                                    # the figure-eight
    path += [(39, 13), (38, 6)]                                     # back up to the lip
    for i, (cx, cy) in enumerate(path):
        cell = fly[2] if i < 2 else flap[i % 4]
        frames.append(at(cell, cx - 7, cy - 3, edge=True))   # 14 wide: the body's two columns on cx - 1, cx
    return frames


BAT_FRAMES = bat_loop()
save(BAT_FRAMES, 'bat', frame_rate=10, anchor=anchor_of(*BAT_AT, BAT_W, BAT_H))
print('bat loop at painting pixel', BAT_AT, 'canvas', BAT_W, 'x', BAT_H, len(BAT_FRAMES), 'frames')


ANT, ANT_HEAD = (20, 14, 12, 255), (44, 30, 24, 255)
# a leaf scrap held up like a sail over an ant at (0, 0) (its left pixel): (dx, dy, shade), dy up from the ant; the
# shades are the swath painting's own leaf greens (leaf_greens(), round 15: the old hot lime was brighter than any
# green in the room)
SCRAP = [(1, 4, 'lit'), (2, 4, 'lit'), (0, 3, 'lit'), (1, 3, 'mid'), (2, 3, 'mid'), (3, 3, 'mid'),
         (0, 2, 'mid'), (1, 2, 'mid'), (2, 2, 'mid'), (1, 1, 'stem')]


def leaf_greens(rgb):
    """The painting's own leaf greens: its green pixels (g well over r and b) by brightness, the lit one at the 97th
    percentile, the mid at the 80th and the stalk at the 35th (each an actual pixel colour of the room: the sunlit
    fern tops, so a scrap reads against the log's brown)."""
    px = rgb.reshape(-1, 3)
    g = px[(px[:, 1] > px[:, 0] + 20) & (px[:, 1] > px[:, 2] + 20)]
    order = g[np.argsort(g.sum(1), kind='stable')]
    pick = lambda q: (*(int(v) for v in order[min(len(order) - 1, int(q * len(order)))]), 255)
    return {'lit': pick(0.97), 'mid': pick(0.8), 'stem': pick(0.35)}


def ant_file(painting, x0, x1, gap=7, smooth=6):
    """Leafcutter ants walking left along the top edge of a log in `painting` (480x270), from x1 to x0: the edge is
    the first log-brown pixel down each column, smoothed (the median over `smooth` columns each side, round 15: a
    splinter at the broken end lifted the first scrap onto the fern behind), the ants walk five rows below it (the
    scrap's top a row under the edge, so every leaf is against wood), every `gap` pixels, one step a frame. Every ant
    is a dark three-pixel body (head lighter); every other one carries a scrap of leaf 4 x 3 pixels with a lit top and a stalk in the
    painting's own greens (SCRAP, leaf_greens()), so the loop is 2 * `gap` frames (each ant keeps its leaf). Returns
    the frames and the canvas's top-left in painting pixels."""
    rgb = np.asarray(Image.open(painting).convert('RGB')).astype(int)
    greens = leaf_greens(rgb)
    raw = {}
    for x in range(x0 - smooth, x1 + smooth + 1):
        col = rgb[145:180, x]                    # below the snapped tops behind it
        raw[x] = 145 + next(y for y, (r, g, b) in enumerate(col) if r > g + 15 and r > 110)
    top = {x: int(np.median([raw[i] for i in range(x - smooth, x + smooth + 1)])) for x in range(x0, x1 + 1)}
    y0 = min(top.values())
    hgt = max(top.values()) + 6 - y0
    out = []
    for f in range(2 * gap):
        c = np.zeros((hgt, x1 - x0 + 4, 4), np.uint8)
        for k in range(0, (x1 - x0) // gap + 3):
            x = x0 + k * gap - f                             # ant k, one pixel left a frame
            if not x0 <= x < x1:
                continue
            y = top[x] + 5 - y0                              # on the log's lit side, the scrap's top a row under the edge
            c[y, x - x0] = ANT_HEAD                          # walking left: the head first
            c[y, x - x0 + 1] = c[y, x - x0 + 2] = ANT
            if k % 2 == 0:
                for dx, dy, shade in SCRAP:
                    if 0 <= y - dy:
                        c[y - dy, x - x0 + dx] = greens[shade]
        out.append(c)
    return out, (x0, y0)


# round 14: the file runs 2.6 times as far along the log's lit top left of the trunk behind it; round 15 (the Polish
# Lead: "the first scrap sits on the fern"): painting x 308-352, clear of the broken end's splinters and the trunk's
# foot, where the fern shows above the edge
ANTS, ANTS_AT = ant_file('backgrounds/source/swath_low.png', 308, 352)
save(ANTS, 'ants', frame_rate=5, anchor=anchor_of(*ANTS_AT, ANTS[0].shape[1], ANTS[0].shape[0]))
print('ants at painting pixel', ANTS_AT, 'canvas', ANTS[0].shape[1], 'x', ANTS[0].shape[0])

# the anole, 16 wide, lime green with a lit back (the old one was mostly its dark outline and read as a crack in the
# stone), standing on the altar's rim so its body and dewlap are against the dark trees behind
ANOLE_PIX = {'L': (182, 222, 98), 'G': (124, 182, 56), 'g': (66, 108, 34), 'e': (16, 18, 12), 'r': (232, 62, 40),
             'o': (250, 160, 64)}
ANOLE, = headroom([pix(['.............LG..',
                        '..........LLGGGeG',
                        'LLGGGGLLLGGGGGGG.',
                        '...ggGGGGGGgg....',
                        '....g...g..g.....'], ANOLE_PIX)])
ANOLE_UP = nudge(ANOLE, (9, 0, 17, 5), dy=-1, keep=True)          # the push-up: chest and head lifted a row
ANOLE_FAN = ANOLE_UP.copy()
for x, y, c in ((12, 4, 'r'), (13, 4, 'r'), (14, 4, 'r'), (15, 4, 'r'), (12, 5, 'r'), (13, 5, 'r'), (14, 5, 'o'),
                (13, 3, 'r'), (14, 3, 'r')):                         # the dewlap fanned out under its chin, red
    ANOLE_FAN[y, x] = (*ANOLE_PIX[c], 255)


def rim_top(painting, x, y_from=128, y_to=152):
    """The altar rim's top row at column x: the first dark outline pixel down from y_from."""
    rgb = np.asarray(Image.open(painting).convert('RGB')).astype(int)
    col = rgb[y_from:y_to, x]
    return y_from + next(y for y, p in enumerate(col) if p.sum() < 90)


ANOLE_X = 292                                                        # its tail at painting x 292, head at 308
ANOLE_Y = rim_top('backgrounds/source/aguada_hill_low.png', ANOLE_X + 8) - ANOLE.shape[0] + 2   # feet on the rim's 2nd row
save([ANOLE, ANOLE_UP, ANOLE_FAN], 'anole', frame_rate=4, anchor=anchor_of(ANOLE_X, ANOLE_Y, *ANOLE.shape[1::-1]))
print('anole at painting pixel', (ANOLE_X, ANOLE_Y), 'canvas', ANOLE.shape[1], 'x', ANOLE.shape[0])

meta = {'frame_width': W, 'frame_height': H, 'stride_px': stride_px, 'mouth': list(MOUTH), 'poses': POSES,
        'hands': HANDS, 'torch': TORCH,
        'tito': [TW, TH], 'capuchin': [CW, CH], 'launch': [LW, LH]}
json.dump(meta, open('sprites/nell.json', 'w'), indent=2)
print(f'nell {W}x{H} (k {k_md:.2f}/{k_sw:.2f}/{k_fb:.2f}), stride {stride_px}, mouth {MOUTH}; tito {TW}x{TH}; '
      f'capuchin {CW}x{CH}; launch {LW}x{LH}; {len(art)} icons')

# round 23 (the panel, Builder: the liana's rope pose was read as facing away inside a right-facing pose): every pose
# sheet named for a side (`nell_*_l`/`nell_*_r`) must have its head facing that side on its first frame
# (advkit.sprites.head_facing; a bowed head it can't read passes)
# polish round 5: the kneel read at its own coarser step (KNEEL_STEP) breaks her bowed hair into pieces too small for
# the hair test, which then takes her cheek for the back of her head; checked by eye at 8x (she faces right, her face
# over her reaching hand), so the kneel and the sheets built on it are left out
FACING_BY_EYE = ('nell_kneel_r.png', 'nell_kneel_torch_r.png', 'nell_kneel_leaves_r.png', 'nell_kneel_ocote_r.png',
                 'nell_kneel_ocote_lit_r.png', 'nell_kneel_lighter_r.png', 'nell_kneel_lighter_spark_r.png')
for _f in sorted(os.listdir(os.path.join(SCN, 'sprites'))):
    if _f.startswith('nell_') and _f[-6:] in ('_l.png', '_r.png') and _f not in FACING_BY_EYE:
        _j = json.load(open(os.path.join(SCN, 'sprites', _f[:-4] + '.json')))
        _first = np.array(Image.open(os.path.join(SCN, 'sprites', _f)).convert('RGBA'))[:_j['frame_height'], :_j['frame_width']]
        _bad = S.check_sheet_facing([_first], 'left' if _f.endswith('_l.png') else 'right')
        assert not _bad, f'{_f}: its first frame faces {_bad[0][1]} (a pose sheet faces the side it is named for)'
