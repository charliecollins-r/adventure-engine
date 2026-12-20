#!/usr/bin/env python3
"""The Moon Fell in the Millpond: every sprite and icon, from Gemini's raw sheets to the game's 480x270 pixel grid.

Each raw sheet is keyed (pure #0000FF, advkit.sprites.key_blue; the item sheet came back steel blue, so it is keyed by
its distance from the corner colour), cut into figures (connected pieces) and READ on a grid whose step makes the
figure the size it is in the game, one value per cell at the cell's centre (advkit.pixgrid; never averaged, never
resampled), so one sprite pixel is one room pixel at `scale: 2.0`.

    sprites/raw/tamsin_model.png       her model sheet (front, side, back), the identity every sheet below attaches
    sprites/raw/tamsin_side.png        idle (front) + three side walk frames    (scripts/prompts/tamsin_side.txt)
    sprites/raw/tamsin_front_back.png  walking toward us (four) and away (four)  (scripts/prompts/tamsin_front_back.txt)
    sprites/raw/tamsin_poses.png       a low crouching reach, a standing reach (not used), singing (mouth open, shut)
    sprites/raw/tamsin_reach.png       the standing reach used: her arm out, the hand about as high as her chin (one figure)
    (Tamsin was redrawn Dec 17 2026 so she no longer reads as Wren, sheets in sprites/raw/source/v1/; then dressed again
    the same day for the owner, "she doesn't look like she belongs": a cream linen nightgown and a knitted plum shawl
    instead of a striped nightshirt and a mustard cardigan; the striped sheets are in sprites/raw/source/v2/)
    sprites/raw/moon_frog.png          the Moon's four faces, the frog sitting and croaking
    sprites/raw/heron_miller.png       Sir Gideon the heron (still, talking, preening), Hob asleep (two snores, the
                                       sneeze with his nightcap flying, asleep without it)
    sprites/raw/miller_roar.png        an edit of that sheet: Hob woken, eyes wide and fists up, capped and bare-headed
                                       (only the first and last millers are read)
    items/raw/items.png                fourteen objects in four rows: the icons, the props and the three buckets
                                       (scripts/prompts/items.txt)

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which build_adventure.py reads):
    sprites/tamsin_idle.png  2 columns (still, a breath) x 3 rows (down, right, up), with head anchors
    sprites/tamsin_walk.png  4 columns (stride, pass, stride, pass) x 3 rows (right, down, up): steps on 0 and 2
    sprites/tamsin_talk.png  3 mouths (closed, half, open) on the front idle frame, drawn on the grid
    sprites/tamsin_crouch_l.png, tamsin_reach_r.png/_l.png, tamsin_sing_cap.png   her poses (play_pose)
    sprites/moon.png (4 faces; + moon_mouth.png, moon_sunk_mouth.png: her talking mouth), frog.png, heron_preen.png (+ heron_talk.png: his talking beak), miller.png (+ miller_sneeze.png, miller_bare.png,
                             miller_roar.png, miller_roar_bare.png: woken, a death)
    sprites/prop_*.png       the loaf, the grater, the sieve, the honey jar and the ladle in the rooms
    sprites/held_*.png       the bucket, the minnow bucket, the feather and the honey ladle in her hands during a pose
    sprites/nightcap_worn.png the nightcap as she wears it (a wearable on her head anchor), stretched over her hair
    sprites/nightcap_hob.png  the nightcap at Mister Hob's size: flying off his head, in her hands as she catches it
    items/<item>.png         inventory icons
    sprites/tamsin.json      frame size, stride, mouth, each pose's hand offset (for spot() in the generator)
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S, anchors as A

os.chdir(SCN)
HERO_H = 120         # Tamsin standing, in game pixels (44% of the 270-pixel picture: the agent guide, Art Style)
MAN_H = 66           # Mister Hob, drawn as a bust (no legs: the armchair's seat hides his lap), cap to hands
SCALE = 2.0          # one sprite pixel = one game pixel on the 960x540 stage (480x270)
UX, UY = 960 / 480, 720 / 270   # 960x720 units per game pixel, across and down
OUTLINE = (24, 20, 30)


def figures(path, min_px=4000, row_height=None, touching=0):
    """(rgb, [(slice, own mask)]) of a keyed raw sheet in reading order; `touching`: that many figures in a row whose
    hands meet (advkit.sprites.split_touching cuts them apart at the emptiest column)."""
    rgb, mask = S.keyed(path)
    if touching:
        mask = S.split_touching(mask, touching)
    return rgb, S.components(mask, min_px, row_height)


def fringe(cell, edge_only=False):
    """Cell centres on the blue screen's blend at the figure's edge read as bright blue: paint them as the outline.
    `edge_only`: only cells next to a transparent one (Tamsin's nightshirt has blue stripes, which must stay)."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    blue = (c[..., 3] > 0) & (rgb[..., 2] - rgb[..., :2].max(2) > 55) & (rgb[..., 2] > 90)
    if edge_only:                                # at her edge even a dark navy blend reads as a blue halo on her hair
        lead = rgb[..., 2] - rgb[..., :2].max(2)
        blue = (c[..., 3] > 0) & (lead > 22) & (rgb[..., 2] > 45) & ndimage.binary_dilation(c[..., 3] == 0)
    c[blue, :3] = OUTLINE
    return c


def read(rgb, piece, step, keep_holes=False, edge_only=False):
    """One figure read on a grid of `step` raw pixels per game pixel (phase fitted on the whole sheet)."""
    sl, own = piece
    if not keep_holes:
        own = ndimage.binary_fill_holes(own)
        if edge_only:                            # a gap between her legs is the screen itself: keep it clear
            c = rgb[sl].astype(int)
            own &= ~((c[..., 2] > 170) & (c[..., 2] - c[..., 0] > 120) & (c[..., 2] - c[..., 1] > 120))
    crop = S.rgba(rgb, sl, own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))), edge_only)


def h(piece):
    return piece[0][0].stop - piece[0][0].start


def w(piece):
    return piece[0][1].stop - piece[0][1].start


def merge(pieces):
    """Several pieces of one figure (a cap flying off a head) as one piece."""
    y0 = min(p[0][0].start for p in pieces); y1 = max(p[0][0].stop for p in pieces)
    x0 = min(p[0][1].start for p in pieces); x1 = max(p[0][1].stop for p in pieces)
    own = np.zeros((y1 - y0, x1 - x0), bool)
    for sl, o in pieces:
        own[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] |= o
    return (slice(y0, y1), slice(x0, x1)), own


def breath(cell):
    """A breath: everything above her waist (the top 55% of the figure) one pixel higher."""
    cell = np.concatenate([np.zeros((1,) + cell.shape[1:], np.uint8), cell])
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top, cut = ys[0], ys[0] + int((ys[-1] - ys[0]) * 0.55)
    out = cell.copy()
    out[top - 1:cut] = cell[top:cut + 1]
    return out


def save(cells, name, **kw):
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE, **kw)


def head_anchors(name):
    """Her head's top-centre in every frame of a saved sheet, as the sheet's `anchors` (its sidecar), so the
    nightcap she wears follows the walk's bob and the breath (advkit.anchors)."""
    side = json.load(open(f'sprites/{name}.json', encoding='utf-8'))
    pts, _ = A.head_points(f'sprites/{name}.png', side['frame_width'], side['frame_height'], head_rows=12, alpha=0)
    side['anchors'] = {'head': pts}
    json.dump(side, open(f'sprites/{name}.json', 'w'), indent=2)


# ── Tamsin ──────────────────────────────────────────────────────────────────────────────────────────────────────
side_rgb, side = figures('sprites/raw/tamsin_side.png')
fb_rgb, fb = figures('sprites/raw/tamsin_front_back.png', row_height=300)
assert len(side) == 4 and len(fb) == 8, (len(side), len(fb))
k_side = h(side[0]) / HERO_H
k_fb = float(np.median([h(p) for p in fb])) / HERO_H


def skin_of(cell):
    """Her brown skin: warm, mid-dark, neither the black hair, the red bow, the cream nightgown nor the plum shawl."""
    rgb = cell[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (cell[..., 3] > 0) & (r > 55) & (r < 190) & (r > g + 12) & (g > b - 5) & (g > 0.38 * r) & (r - b < 110)


def mend_left_eye(cell):
    """Her front face with the eye on the viewer's left made the mirror of the other one.

    Dec 18 2026 (the owner: "the eye on the gal in Mill Pond is still black"): on the raw sheet both eyes are drawn
    alike, white at each corner and a catchlight on the iris, but the 480x270 read takes one value per cell at the
    cell's centre, and on her left eye every centre fell on the dark iris and missed the whites, so the front idle
    frame (and the breath and the talk frames made from it) read as a black eye. The right eye read well. Copied in
    mirror image, cell for cell, over the left eye's box; the skin and outline round it are kept. The eyes are found
    on the face, not by coordinates: the two biggest dark blobs inside the face below the brows."""
    out = cell.copy()
    al = cell[..., 3] > 0
    rgb = cell[..., :3].astype(int)
    lum = rgb.sum(2) / 3
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    skin = al & (r > 80) & (r < 170) & (r > g + 25) & (r > b + 20) & (g > 0.45 * r)   # her face's mauve-brown, not the bow (skin_of wants g > b)
    ys = np.nonzero(al.any(1))[0]
    top = ys[0]
    head = range(top, top + int((ys[-1] - top) * 0.35))
    widest = max(int(skin[y].sum()) for y in head)
    wide = [y for y in head if skin[y].sum() >= widest // 2]
    face_rows = [y for y in range(wide[0], wide[-1] + 1) if skin[y].sum() >= 2]   # the open face, under the fringe
    skin_lum = float(np.median(lum[skin]))
    dark = np.zeros_like(al)
    for y in face_rows:
        xs = np.nonzero(skin[y])[0]                       # between the face's own edges, not the hair beside it
        dark[y, xs[0] + 1:xs[-1]] = al[y, xs[0] + 1:xs[-1]] & (lum[y, xs[0] + 1:xs[-1]] < 0.6 * skin_lum)
    lab, n = ndimage.label(dark)
    sizes = ndimage.sum(dark, lab, range(1, n + 1))
    blobs = [ndimage.find_objects(lab)[i] for i in np.argsort(sizes)[::-1][:2]]
    assert len(blobs) == 2, 'mend_left_eye: two eyes not found'
    left, right = sorted(blobs, key=lambda s: s[1].start)
    assert abs(left[0].start - right[0].start) <= 1, ('mend_left_eye: the eyes are not level', left, right)
    # the right eye's box, one cell wider each side to take the whites at its corners
    ry0, ry1 = right[0].start, right[0].stop
    rx0, rx1 = right[1].start - 1, right[1].stop + 1
    lcx = (left[1].start + left[1].stop - 1) / 2
    wd = rx1 - rx0
    lx0 = int(round(lcx - (wd - 1) / 2))
    out[ry0:ry1, lx0:lx0 + wd] = cell[ry0:ry1, rx0:rx1][:, ::-1]
    return out


idle_front = mend_left_eye(read(side_rgb, side[0], k_side, edge_only=True))
# the side sheet came back with three walking frames, not four: two strides and a step with the back clog lifted
# (the long nightgown hides the knees, so the cycle reads by the shins and clogs): stride, lift, the other stride, lift.
# Only the lift tells the legs apart (the far shin plum-dark, its clog mauve; the near shin brown, its clog pale): both
# strides came back with two pale clogs, so the far leg's colours were the one leg that ever lifted, every step (a
# limp). walk_legs (Halfmoon Ledge's method) paints the far leg's colours, taken from the lift, onto the leg behind in
# the first stride and the leg in front in the second, and the second lift is the first with the legs' colours
# traded: the dark leg lifts, steps through, and then the pale one does.
from walk_legs import swap_legs, paint_leg, lum


def shins(rgb, a):
    """Her bare shins below the nightgown: warm and dark (not the pale clogs or the cream linen)."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (r > 40) & (r < 190) & (r > g + 12) & (r - b < 110) & (lum(rgb) < 120)


S1, S2, LIFT = [read(side_rgb, side[i], k_side, edge_only=True) for i in (1, 2, 3)]
LEGS = dict(cloth=shins, legs_from=0.86, boots_from=0.93)
walk_r = [paint_leg(S1, 'back', LIFT, 'back', **LEGS), LIFT,
          paint_leg(S2, 'front', LIFT, 'back', **LEGS), swap_legs(LIFT, 'contact', seam=False, **LEGS)]
# the sheet came back with four walking toward us (a step, the pass, the other step, the pass) and four walking away
walk_d = [read(fb_rgb, fb[i], k_fb, edge_only=True) for i in (0, 1, 2, 3)]          # toward us
walk_u = [read(fb_rgb, fb[i], k_fb, edge_only=True) for i in (4, 5, 6, 7)]          # away
stand_r, stand_u = walk_r[1], walk_u[1]

all_cells, W, H = S.cells([idle_front, breath(idle_front), stand_r, breath(stand_r), stand_u, breath(stand_u),
                           *walk_r, *walk_d, *walk_u], anchor='head', pad=1)
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]


def mouth_at(cell):
    """The middle of her drawn mouth on the front idle frame: in the lower part of the face (below the eyes, above
    the chin; the skin test misses the mouth's own rows), the row with the most dark, warm pixels with skin on both
    sides; its middle. (Dec 18 2026: the old guess,
    80% down the face's skin rows at their median, put the open mouth on her cheek under her left eye.)"""
    skin = skin_of(cell)
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = ys[0]
    rows = [y for y in range(top, top + int((ys[-1] - top) * 0.45)) if skin[y].sum() >= 6]
    rgb = cell[..., :3].astype(int)
    lum = rgb.sum(2)
    skin_lum = np.median(lum[skin])
    x0 = int(np.median(np.nonzero(skin[rows[len(rows) // 2]])[0]))
    best = None
    for y in range(rows[len(rows) // 2], rows[-1] + 8):
        xs = [x for x in range(x0 - 6, x0 + 7) if al[y, x] and lum[y, x] < 0.85 * skin_lum and rgb[y, x, 0] > rgb[y, x, 2]]
        runs, run = [], []
        for x in xs:
            run = run + [x] if run and x == run[-1] + 1 else [x]
            runs.append(run)
        xs = max(runs, key=len) if runs else []   # the longest unbroken dark stroke: a mouth, not the face's edge
        face_tone = lambda x: al[y, x] and 0.85 * skin_lum <= lum[y, x] <= 1.25 * skin_lum and rgb[y, x, 0] > rgb[y, x, 2]
        flanked = xs and face_tone(min(xs) - 1) and face_tone(max(xs) + 1)   # in the face, not at the dark neckline
        if len(xs) >= 4 and flanked and (best is None or len(xs) > best[0]):
            best = (len(xs), int(round(np.median(xs))), y)
    if best is None:
        raise SystemExit('mouth_at: no drawn mouth found on the front idle frame')
    return best[1], best[2]


def talk_frame(cell, wd, hg):
    out = cell.copy()
    if wd:
        x, y = MOUTH
        out[y:y + hg, x - wd // 2:x - wd // 2 + wd, :3] = (62, 22, 30)
    return out


MOUTH = mouth_at(idle[0][0])
talk = [[talk_frame(idle[0][0], 0, 0), talk_frame(idle[0][0], 3, 1), talk_frame(idle[0][0], 4, 2)]]
save(idle, 'tamsin_idle', frame_rate=2, directions=['down', 'right', 'up'])
save(walk, 'tamsin_walk', frame_rate=0, directions=['right', 'down', 'up'])
save(talk, 'tamsin_talk', frame_rate=0, directions=['down'])
for n in ('tamsin_idle', 'tamsin_walk', 'tamsin_talk'):
    head_anchors(n)

from advkit import walk as walkkit
# the clogs only (the bottom 6%): above them the nightgown's hem joins the two legs into one blob
stride_px = round(walkkit.footfall(walkkit.measure(walk[0], foot_band=0.06), plants=(0, 2), scale=1.0), 1)


# poses (sprites/raw/tamsin_poses.png): a low crouching reach (the pond's edge), a standing reach (a hand held out),
# and singing. Read at the step that makes her hair as wide as on the walk sheet, so she poses at her own size.
def head_width(rgba):
    al = rgba[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = al[ys[0]:ys[0] + max(2, int((ys[-1] - ys[0]) * 0.12))]
    return max(int(np.ptp(np.nonzero(r)[0])) + 1 for r in top if r.any())


ps_rgb, ps = figures('sprites/raw/tamsin_poses.png')
assert len(ps) == 4, len(ps)
side_head = head_width(S.rgba(side_rgb, *side[1])) / k_side
k_ps = head_width(S.rgba(ps_rgb, *ps[1])) / side_head
crouch, _, sing_open, sing_shut = [read(ps_rgb, p, k_ps, edge_only=True) for p in ps]
# the reach: the poses sheet's arm reached out at her shoulder, too low for a girl this size to touch the Moon's lip
# or the heron's beak from the bank, so it came again reaching up (sprites/raw/tamsin_reach.png: the model sheet with
# its side figure's arm raised, one figure), read at the step that makes her hair its walking width
rc_rgb, rc = figures('sprites/raw/tamsin_reach.png')
assert len(rc) == 1, len(rc)
k_rc = head_width(S.rgba(rc_rgb, *rc[0])) / side_head
reach = read(rc_rgb, rc[0], k_rc, edge_only=True)
HANDS, POSE_CELLS = {}, {}
for name, cell in (('crouch', crouch), ('reach', reach)):
    kc, KW, KH = S.cells([cell], anchor='feet', pad=1)
    POSE_CELLS[name] = kc
    if name == 'reach':                          # she crouches only facing left (the pond's edge, the hearth)
        save(kc, f'tamsin_{name}_r', frame_rate=0)
    save([S.mirror(c) for c in kc], f'tamsin_{name}_l', frame_rate=0)
    al = kc[0][..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    hx = int(xs[-1]) - 1                                            # a pixel in from the fingertips
    hy = float(np.nonzero(al[:, hx - 2:hx + 1].any(1))[0].mean())
    HANDS[name] = {'frame_width': KW, 'frame_height': KH,
                   'hand_dx': round((hx + 0.5 - KW / 2) * UX), 'hand_dy': round((KH - hy) * UY)}
sc, _, _ = S.cells([sing_shut, sing_open], anchor='feet', pad=1)
# (she sings only with the nightcap on: tamsin_sing_cap, below)

# ── the Moon and the frog ───────────────────────────────────────────────────────────────────────────────────────
mf_rgb, mf = figures('sprites/raw/moon_frog.png', min_px=3000)
moons = [p for p in mf if h(p) > 200]
frogs = [p for p in mf if h(p) <= 200]
assert len(moons) == 4 and len(frogs) == 2, (len(moons), len(frogs))
k_moon = float(np.median([w(p) for p in moons])) / 81          # the Moon 81 game pixels across
moon_cells, _, _ = S.cells([read(mf_rgb, p, k_moon) for p in moons], anchor='feet', pad=1)
save(moon_cells, 'moon', frame_rate=0)                          # the face is picked by frame_when in the generator


def sunk(cell, frac=0.74):
    """The Moon sitting in the pond: her disc cut at the waterline (`frac` of her height) with a broken line of
    ripples where the water meets her, so she reads as half under the water without a foreground over the hero."""
    out = cell.copy()
    al = out[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    cut = ys[0] + int((ys[-1] - ys[0]) * frac)
    out[cut + 1:] = 0
    xs = np.nonzero(al[cut])[0]
    for x in range(xs[0] - 3, xs[-1] + 4):
        if 0 <= x < out.shape[1] and (x // 3) % 3 != 2:
            out[cut, x] = (196, 214, 236, 255)
    for x in range(xs[0] - 6, xs[-1] + 7, 5):
        if 0 <= x + 2 < out.shape[1] and cut + 1 < out.shape[0]:
            out[cut + 1, x:x + 3] = (120, 150, 196, 255)
    return out


save([[sunk(c) for c in moon_cells]], 'moon_sunk', frame_rate=0)
# her talking mouth (Ground Rule 26), drawn on her own grid: the middle of the closed mouth per face, measured at 8x
# (face 0 the flat line on row 56, so it opens below it; face 1 is never shown; face 2 the hiccup's "o"; face 3 the
# grin, which drops open below its dark band); the same points on the risen moon (no waterline)
MOON_MOUTHS = [(43, 57), None, (44, 56), (43, 59)]
S.drawn_mouth_overlay('sprites/moon_sunk.png', 84, 82, 4, MOON_MOUTHS, width=5, shapes=3, out='sprites/moon_sunk_mouth.png')
S.drawn_mouth_overlay('sprites/moon.png', 84, 82, 4, MOON_MOUTHS, width=5, shapes=3, out='sprites/moon_mouth.png')
k_frog = float(np.median([h(p) for p in frogs])) / 16          # the frog 16 game pixels tall
fc, _, _ = S.cells([read(mf_rgb, p, k_frog) for p in frogs], anchor='feet', pad=0)   # facing right, toward the bank
save(fc, 'frog', frame_rate=2, sequence=[0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0])

# ── the heron and the miller ────────────────────────────────────────────────────────────────────────────────────
hm_rgb, hm_mask = S.keyed('sprites/raw/heron_miller.png')
pieces = S.components(hm_mask, 400)
top = [p for p in pieces if p[0][0].stop < hm_rgb.shape[0] * 0.55 and h(p) > 150]     # the three herons
bottom = [p for p in pieces if p[0][0].start > hm_rgb.shape[0] * 0.45]
assert len(top) == 3, len(top)
k_heron = float(np.median([h(p) for p in top[:2]])) / 60        # standing, he is 60 game pixels tall
herons = [S.mirror(read(hm_rgb, p, k_heron)) for p in sorted(top, key=lambda p: p[0][1].start)]   # drawn facing right: he faces left, his beak over the bank (HERON_HANDS)
hc, _, _ = S.cells(herons, anchor='feet', pad=0)
# the preening frame (head in a dark wing) read as a black blob at game size (panel round 1): a rare beak clack instead
# the clack: only his head and beak change (round 3: the talking drawing's body stood differently, so his leg jumped);
# frame 0 below the neck, the talking frame's head above it
clack = hc[0].copy()
NECK = int(clack.shape[0] * 0.3)
clack[:NECK] = hc[1][:NECK]
save([[hc[0], hc[0], hc[0], hc[0], clack, hc[0]]], 'heron_preen', frame_rate=2)
# his talking beak (Ground Rule 26): a `talk` sheet, the same six columns with a second and third row where every
# column wears the clack's open-beak head (rows: closed, open, open, so it opens on a quarter of the voice), never a
# patch: the open beak has gaps where the closed one had pixels, and a patch can't erase them
_hp = np.asarray(Image.open('sprites/heron_preen.png').convert('RGBA'))
_hw = _hp.shape[1] // 6
_open = np.concatenate([_hp[:, 4 * _hw:5 * _hw]] * 6, axis=1)
Image.fromarray(np.concatenate([_hp, _open, _open], axis=0), 'RGBA').save('sprites/heron_talk.png')
# the miller's four frames: the pieces in each quarter of the bottom row (the sneeze's cap is a piece of its own)
quarter = hm_rgb.shape[1] / 4
men = []
for q in range(4):
    mine = [p for p in bottom if q * quarter <= (p[0][1].start + p[0][1].stop) / 2 < (q + 1) * quarter and p[1].sum() > 400]
    men.append(merge(mine))
k_man = float(np.median([h(men[i]) for i in (0, 1)])) / MAN_H   # from his cap's tip to his folded hands
mc = [read(hm_rgb, p, k_man) for p in men]
mcells, _, _ = S.cells(mc, anchor='feet', pad=0)
save([[mcells[0], mcells[0], mcells[1], mcells[1]]], 'miller', frame_rate=1)       # snoring
save([[mcells[2]]], 'miller_sneeze', frame_rate=0)
save([[mcells[3]]], 'miller_bare', frame_rate=0)
# woken (a death, panel round 8: "he came up out of his chair roaring" was only told): an edit of the same sheet with
# the first and last millers wide awake, fists up; read at the old sheet's scale, measured on its unchanged herons
# (the edit came back 1344 wide, not 1376), the biggest piece in each quarter (a stub of chair arm is left out)
rr_rgb, rr_mask = S.keyed('sprites/raw/miller_roar.png')
rpieces = S.components(rr_mask, 400)
rtop = sorted([p for p in rpieces if p[0][0].stop < rr_rgb.shape[0] * 0.55 and h(p) > 150], key=lambda p: p[0][1].start)
k_roar = float(np.median([h(p) for p in rtop[:2]])) / 60 * (k_man / k_heron)
rquarter = rr_rgb.shape[1] / 4
roars = []
for q in (0, 3):
    mine = [p for p in rpieces if p[0][0].start > rr_rgb.shape[0] * 0.45
            and q * rquarter <= (p[0][1].start + p[0][1].stop) / 2 < (q + 1) * rquarter]
    sl, own = max(mine, key=lambda p: p[1].sum())
    own = own.copy()                             # the chair-arm stub, joined to his waistcoat's foot: in the bottom third
    low = own.shape[0] * 2 // 3                  # nothing of him there is under 6 game pixels wide, so an opening that wide
    own[low:] = ndimage.binary_opening(own[low:], structure=np.ones((1, int(k_roar * 6))))   # takes the stub alone
    roars.append(read(rr_rgb, (sl, own), k_roar))
rcells, _, _ = S.cells(roars, anchor='feet', pad=0)
save([[rcells[0]]], 'miller_roar', frame_rate=0)
save([[rcells[1]]], 'miller_roar_bare', frame_rate=0)

# ── icons and the small things in the rooms ─────────────────────────────────────────────────────────────────────
it_rgb = S.load_rgb('items/raw/items.png')
corner = np.median(np.concatenate([it_rgb[:20, -20:].reshape(-1, 3), it_rgb[-20:, -20:].reshape(-1, 3)]), 0)
screen = ((it_rgb[..., 2] > 140) & (it_rgb[..., 2] > it_rgb[..., 0] + 70)
          & (it_rgb[..., 2] > it_rgb[..., 1] + 70))             # the blue screen, also seen through a handle's loop
it_mask = np.sqrt(((it_rgb - corner) ** 2).sum(2)) > 60
its = S.components(it_mask, 1500, row_height=180)
NAMES = ['stale_loaf', 'grater', 'breadcrumbs', 'sieve', 'minnow', 'heron_feather', 'nightcap', 'honey_hard',
         'honey_runny', 'ladle', 'honey_ladle', 'bucket', 'water_bucket', 'minnow_bucket']
assert len(its) == len(NAMES), len(its)
it_grid = P.grid_of(it_rgb.astype(np.uint8))
ICON_CELLS = 51
art = {}
for (sl, own), name in zip(its, NAMES):
    big = slice(max(0, sl[0].start - 8), sl[0].stop + 8), slice(max(0, sl[1].start - 8), sl[1].stop + 8)
    crop = S.rgba(it_rgb, big, ndimage.binary_fill_holes(it_mask[big]) & ~screen[big])
    art[name] = crop
    n = max(1, round(max(own.shape) / it_grid[0] / ICON_CELLS))
    step = it_grid[0] * n
    cell = fringe(S.crop_to_content(P.cells(crop, (step, step, it_grid[2], it_grid[3]), off=(big[0].start, big[1].start))))
    side_ = max(cell.shape[:2]) + 2
    sq = np.zeros((side_, side_, 4), np.uint8)
    S.paste(sq, cell, (side_ - cell.shape[1]) // 2, (side_ - cell.shape[0]) // 2)
    k = max(1, 200 // side_)
    if name != 'minnow':                         # the minnow is only ever seen in the bucket (minnow_bucket)
        Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')


def small(name, cells_wide=None, cells_high=None):
    """A world sprite from an icon's art: read at a step that makes it `cells_wide` (or `cells_high`) game pixels."""
    crop = art[name]
    al = crop[..., 3] > 0
    ys, xs = np.nonzero(al)
    step = (np.ptp(xs) + 1) / cells_wide if cells_wide else (np.ptp(ys) + 1) / cells_high
    g = P.grid_of(crop[..., :3], step)
    return fringe(S.crop_to_content(P.cells(crop, g)))


PROPS = {'prop_loaf': small('stale_loaf', cells_wide=16), 'prop_grater': small('grater', cells_high=12),
         'prop_sieve': small('sieve', cells_wide=20), 'prop_honey': small('honey_hard', cells_high=12),
         'prop_ladle': small('ladle', cells_wide=21),
         # what she holds while a pose plays (play_pose `also`): the thing the line says she uses, in her hands
         'held_bucket': small('bucket', cells_wide=18), 'held_minnow_bucket': small('minnow_bucket', cells_wide=18),
         'held_feather': small('heron_feather', cells_wide=22), 'held_ladle': small('honey_ladle', cells_wide=21)}
for name, img in PROPS.items():
    save([img], name, frame_rate=0)
# the nightcap as she wears it: the icon's cap, 40 game pixels across so it stretches over the cloud of her hair (her
# hair is 40-48 pixels wide ten rows down), pom-pom to the back of her head; and as it sits on Mister Hob (27 across),
# for its flight off his head and in her hands as she catches it
cap = S.mirror(small('nightcap', cells_wide=40))      # the icon's pom-pom flops right: on her, it hangs at the back
save([cap], 'nightcap_worn', frame_rate=0)
save([S.mirror(small('nightcap', cells_wide=27))], 'nightcap_hob', frame_rate=0)
CAP_PIVOT = [round(cap.shape[1] / 2, 1), float(cap.shape[0] - 13)]   # the point on her head's top-centre: the brim sits 13 pixels down her hair


def with_cap(cell, back=False):
    """A pose frame with the nightcap on (a pose stands in for her sprite sets, so the wearable isn't drawn over it):
    the cap's pivot on the head's top-centre, as the wearable is drawn on her walking frames."""
    c = cap[:, ::-1] if back else cap
    lift = int(np.ceil(CAP_PIVOT[1])) + 2
    out = np.concatenate([np.zeros((lift,) + cell.shape[1:], np.uint8), cell])
    (pts,), _ = A.head_points(out, out.shape[1], out.shape[0], head_rows=12, alpha=0)
    x, y = pts[0]
    x0, y0 = int(round(x - CAP_PIVOT[0])), int(round(y - CAP_PIVOT[1]))
    S.paste(out, c, x0, y0)
    return out


for name, kc in POSE_CELLS.items():
    capped = [with_cap(c) for c in kc]
    if name == 'reach':
        save(capped, f'tamsin_{name}_cap_r', frame_rate=0)
    save([S.mirror(c) for c in capped], f'tamsin_{name}_cap_l', frame_rate=0)
save([with_cap(c) for c in sc], 'tamsin_sing_cap', frame_rate=3, sequence=[0, 1, 1, 0, 1, 1, 1, 0])

# portraits for the people who speak (setting.speakers): head and shoulders at game resolution on a dark backdrop
os.makedirs('portraits', exist_ok=True)
def portrait(cell, rows, name, backdrop=(28, 24, 52)):
    al = cell[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    part = cell[ys[0]:ys[0] + rows]
    xs = np.nonzero((part[..., 3] > 0).any(0))[0]
    part = part[:, max(0, xs[0]):xs[-1] + 1]
    side_ = max(part.shape[:2]) + 4
    out = np.zeros((side_, side_, 4), np.uint8)
    out[...] = (*backdrop, 255)
    S.paste(out, part, (side_ - part.shape[1]) // 2, side_ - part.shape[0])
    Image.fromarray(out, 'RGBA').save(f'portraits/{name}.png')
portrait(moon_cells[1], 90, 'moon')
portrait(moon_cells[3], 90, 'moon_smile')                       # her goodnight, once she is up (setting.speakers variants)
portrait(hc[1], 36, 'heron')
portrait(mcells[0], 39, 'miller')
portrait(mcells[2], 39, 'miller_sneeze')                        # the sneeze line's face
portrait(mcells[3], 39, 'miller_bare')                          # bare-headed, once the cap is off
portrait(fc[1], 21, 'frog')

meta = {'frame_width': W, 'frame_height': H, 'stride_px': stride_px, 'mouth': list(MOUTH), 'hands': HANDS,
        'cap': [int(cap.shape[1]), int(cap.shape[0])], 'cap_pivot': CAP_PIVOT}
json.dump(meta, open('sprites/tamsin.json', 'w'), indent=2)
print(f'tamsin {W}x{H} (k {k_side:.2f}/{k_fb:.2f}/{k_ps:.2f}), stride {stride_px} px, mouth {MOUTH}; hands {HANDS}; '
      f'moon k {k_moon:.2f}; heron k {k_heron:.2f}; miller k {k_man:.2f}; {len(art)} icons; props {", ".join(PROPS)}')
