#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: every sprite and icon, from Gemini's raw sheets to the game's 320x180 pixel grid.

Each raw sheet is keyed (pure #0000FF, advkit.sprites.keyed), cut into figures and READ on a grid whose step makes the
figure the size it is in the game, one value per cell at the cell's centre (advkit.pixgrid; never averaged, never
resampled), so one sprite pixel is one room pixel at `scale: 2.0` (the house style, docs/ART_GUIDE.md).

    sprites/raw/keeper_model.png          Amos from the front, side-on and from behind (prompts/keeper_model.txt, the
                                          keeper's room attached): the idle frames, and the identity every other sheet
                                          of him was drawn from
    sprites/raw/keeper_side_walk_480.png  the side walk, near-leg half (prompts/keeper_side_walk_480.txt; refs
                                          keeper_model.png and refs/ref_walk_pose_guide.png)
    sprites/raw/keeper_front_back_480.png four walking toward us, two away (prompts/keeper_front_back_480.txt)
    sprites/raw/keeper_poses.png          3x3: a stoop, kneels reaching low and at the waist; a match held up, the can
                                          tipped to pour, thrown back by a blast; falling, knocked out on the floor,
                                          braced against a gale (prompts/keeper_poses.txt)
    sprites/raw/keeper_doze.png           asleep at the table on a ladder-back chair, sitting up rubbing an eye, the
                                          chair alone (prompts/keeper_doze.txt)
    sprites/raw/cat_480.png               Commodore: three loaves, a leap, two crouches eating (prompts/cat_480.txt)
    items/raw/items_480.png               ten objects in two rows of five (prompts/items_480.txt)

Writes (each sheet with its sidecar JSON, advkit.sprites.save_sheet, which build_adventure.py reads):
    sprites/keeper_idle.png   2 columns (still, a breath) x 3 rows (down, right, up), from the model sheet
    sprites/keeper_walk.png   4 columns x 3 rows (right, down, up): steps on 0 and 2; the side row's second half is the
                              first with the legs' depth swapped (swap_legs); away: the two drawn steps and their mirrors
    sprites/keeper_talk.png   3 mouths (closed, half, open) on the front idle frame, drawn on the grid
    sprites/keeper_kneel_*    a stoop, a kneel, then his hands down on the thing (frame 2: the deed lands on it), holding the kipper, can or wick
    sprites/keeper_strike.png, keeper_pour.png, keeper_gale.png, keeper_blast.png   his own sprite sets, played where
                              he stands (play_pose sprite_set): the match held to the burner, the can tipped into the
                              font, braced against the gale, and thrown back, falling, knocked out (held under the card)
    sprites/keeper_doze.png   3 columns on one cell, lined up on the chair: asleep at the table, sitting up, the chair
                              alone; its sidecar's anchor is where it stands (his hands on the tabletop), the painted
                              dish cut out of every frame so it stays in front of the chair's back leg
    sprites/cat_loaf.png, cat_leap.png, raw/cat_eat.png (the eating frames build_reactions.py plays once)
    items/warm_kipper.png     the kipper's icon a shade browner under three wisps of steam, drawn in code
    sprites/prop_*.png        the scissors lying on the keeper's table, a kipper for the dish, the oil can on its side, the padlock shut and open (from the
                              icons' art), the matchbox drying (pixel by pixel), the empty plate (the room's own plate
                              with the kipper painted out)
    items/<item>.png          inventory icons, on their own grid, drawn whole-number times to about 200 px
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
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
HERO_H = 116         # the keeper standing, in game pixels (43% of the 270-pixel picture: an indoor hero)
SCALE = 2.0          # one sprite pixel = one game pixel on the 960x540 stage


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


# ── a side walk's far-leg half ───────────────────────────────────────────────────────────────────────────────────
# Gemini draws the near-leg half of a side walk (the near, lit leg forward; a pass standing on it) and will not draw
# the far-leg half, whatever the prompt: the leg in front always comes back on top and lit (five tries, Dec 16 2026,
# and Blackmarsh's four). Side-on, the far-leg half has the SAME silhouette; only the legs' depth differs. So frame
# 2 is a stride whose arms Gemini did swap, with its legs' shading swapped here (the leg behind takes the lit tones and
# a dark outline over the other; the leg in front the shaded ones), and frame 3 a pass with the shins and boots swapped
# (the thigh on top is the swinging near leg's in both passes). Only colours already in the frame are used.
def lum(px):
    return px[..., 0] * 0.3 + px[..., 1] * 0.59 + px[..., 2] * 0.11

def classes(cell):
    rgb = cell[..., :3].astype(int); a = cell[..., 3] > 0
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    brown = a & (r > b + 12) & (r >= g) & (r + g + b > 95) & (r < 150) & (r - b < 90)   # trouser cloth, not skin
    navy = a & (b > r + 10)                                        # coat
    return a, brown, navy

def leg_split(cell):
    """(hem_y, split_x per row): the line between the back leg (left) and the front leg (right): the middle of the gap
    between the boots, and above the gap's top a straight line to the middle of the hem (the crotch)."""
    a, brown, navy = classes(cell)
    H, W = a.shape
    rows_brown = [y for y in range(int(H * 0.55), H) if brown[y].sum() >= 4]
    hem = rows_brown[0]                              # the first row of trousers under the coat
    # the gap: background pixels enclosed left and right by figure pixels, below the hem; its topmost row
    gap_y, gap_x = None, None
    for y in range(hem + 2, H):
        xs = np.nonzero(a[y])[0]
        if len(xs) < 2: continue
        inside = np.nonzero(~a[y, xs[0]:xs[-1] + 1])[0]
        if len(inside):
            gap_y, gap_x = y, xs[0] + int(np.median(inside)); break
    split = {}
    x = gap_x
    for y in range(gap_y, H):                       # below the apex: the middle of the gap
        xs = np.nonzero(a[y])[0]
        if len(xs) < 2: split[y] = x; continue
        inside = np.nonzero(~a[y, xs[0]:xs[-1] + 1])[0]
        if len(inside): x = xs[0] + int(np.median(inside))
        split[y] = x
    xs = np.nonzero(a[hem])[0]
    top_x = (xs[0] + xs[-1]) / 2                   # above it: a straight line up to the middle of the hem (the crotch)
    for y in range(hem, gap_y):
        t = (y - hem) / max(1, gap_y - hem)
        split[y] = int(round(top_x + (gap_x - top_x) * t))
    return hem, split

def tone_swap(rgb, part, front, back, levels=4, min_gap=1):
    """The two legs trade lighting: every pixel of `part` (trousers or boots) gets a tone level (luminance quantiles
    over both legs); the back leg's pixels move up by the gap between the legs' median levels and the front leg's
    move down by it, each level painted in that level's median colour from the frame. Shapes and shading
    stay coherent (no speckle) and only colours already in the frame are used."""
    out = rgb.copy()
    m = part & (front | back)
    if m.sum() < 8 or (part & front).sum() < 3 or (part & back).sum() < 3: return out
    L = lum(rgb.astype(float))
    edges = np.quantile(L[m], np.linspace(0, 1, levels + 1)[1:-1])
    lev = np.digitize(L, edges)
    colour = [np.median(rgb[m & (lev == k)], 0) if (m & (lev == k)).any() else None for k in range(levels)]
    gap = int(round(np.median(lev[part & front]) - np.median(lev[part & back])))
    gap = max(gap, min_gap)
    for sel, d in ((part & back, gap), (part & front, -gap)):
        for y, x in zip(*np.nonzero(sel)):
            k = int(np.clip(lev[y, x] + d, 0, levels - 1))
            if colour[k] is not None: out[y, x] = colour[k]
    return out

def swap_legs(cell, kind='contact'):
    """The same pose with the other leg nearer: the leg on the right (in front) takes the back leg's shading and the
    leg on the left (behind) the front leg's lit shading; trousers and boots separately, outlines kept."""
    out = cell.copy()
    a, brown, navy = classes(cell)
    hem, split = leg_split(cell)
    H, W = a.shape
    yy, xx = np.mgrid[0:H, 0:W]
    sx = np.array([split.get(y, 10**6 if y < hem else 0) for y in range(H)])[:, None]
    gap_top = min([y for y in split if y >= hem and not a[y, split[y]]] or [H])
    top = hem if kind == 'contact' else gap_top - (gap_top - hem) // 3
    # contact: the whole legs trade places. pass: the thigh on top belongs to the swinging leg, which is the near
    # leg in both passes, so only the shins and boots trade (the planted one darker, the lifted one lit)
    legs = a & (yy >= top)
    front, back = legs & (xx > sx), legs & (xx < sx)
    rgb = cell[..., :3]
    rgbi = rgb.astype(int)
    grey = (rgbi.max(2) - rgbi.min(2)) < 28                     # boot leather is near-neutral; coat navy and skin are not
    boot = legs & ~brown & ~navy & grey & (lum(rgb.astype(float)) > 30) & (yy > hem + (H - hem) * 0.6)
    res = tone_swap(rgb, brown, front, back, levels=5, min_gap=2)
    res = tone_swap(res, boot, front, back, levels=3)
    # the near leg is now the one behind: its front edge is drawn over the far leg, as a dark outline from the
    # crotch down to the gap between the boots (where there is trouser on both sides of the line)
    for y in range(hem + 1, gap_top if kind == 'contact' else hem):
        x = split[y]
        if brown[y, x] or brown[y, x - 1]:
            res[y, x] = OUTLINE
    out[..., :3] = res
    return out, (hem, split)


def save(cells, name, **kw):
    # polish round 5 (the reviewer: a cold rim of the key's own blue on his edges, 361 px on the idle sheet, 820 on the
    # walk): every one of Amos's sheets is saved with its key-blue pixels recoloured to the neighbouring outline
    # (advkit.sprites.no_key_blue); the sheets drawn from these (build_clockwork.py, build_pose_talk.py) inherit it
    if name.startswith('keeper'):
        clean = lambda c: S.no_key_blue(c)
        cells = [[clean(c) for c in r] for r in cells] if len(cells) and isinstance(cells[0], (list, tuple)) \
            else [clean(c) for c in cells]
    return S.save_sheet(cells, f'sprites/{name}.png', scale=SCALE, **kw)


def grid_figures(path, rows, cols, min_px=150):
    """(rgb, [(slice, own mask)]) of a keyed sheet laid out on a rows x cols grid: every piece is given to the grid cell
    its centre falls in, so a figure's loose bits (a match flame, a fallen cap, the can in his hands) stay with it."""
    rgb, mask = S.keyed(path)
    from scipy import ndimage
    lab, n = ndimage.label(mask)
    H, W = mask.shape
    cellmask = {}
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        own = lab[sl] == i
        if own.sum() < min_px:
            continue
        cy = (sl[0].start + sl[0].stop) / 2; cx = (sl[1].start + sl[1].stop) / 2
        key = (int(cy * rows // H), int(cx * cols // W))
        m = cellmask.setdefault(key, np.zeros_like(mask))
        m[sl] |= own
    out = []
    for key in sorted(cellmask):
        m = cellmask[key]
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        out.append((sl, m[sl]))
    return rgb, out


def row_figures(path, count, min_px=4000):
    rgb, mask = S.keyed(path)
    figs = S.components(mask, min_px)
    if len(figs) < count:                                                # figures drawn touching: cut them apart
        figs = S.components(S.split_touching(mask, count), min_px)
    assert len(figs) == count, (path, len(figs))
    return rgb, figs


# ── the keeper ──────────────────────────────────────────────────────────────────────────────────────────────────
md_rgb, md = row_figures('sprites/raw/keeper_model.png', 3)             # front, side, back
sw_rgb, sw = row_figures('sprites/raw/keeper_side_walk_480.png', 4)     # near stride, pass, stride (arms swapped), pass
fb_rgb, fb = row_figures('sprites/raw/keeper_front_back_480.png', 6)    # four toward us, two away
k_md = h(md[0]) / HERO_H                                                 # raw pixels per game pixel on each sheet
k_sw = k_md * float(np.median([h(p) for p in sw])) / h(md[1])            # as tall as he stands side-on
k_fb = k_md * float(np.median([h(p) for p in fb[:4]])) / h(md[0])
front, side_, back = [read(md_rgb, p, k_md) for p in md]
A, B, C, D = [read(sw_rgb, p, k_sw) for p in sw]
try:
    walk_r = [A, B, swap_legs(C)[0], swap_legs(D, 'pass')[0]]            # near stride, pass on near, far stride, pass on far
except Exception as e:                                                   # the legs could not be told apart: keep as drawn
    print(f'swap_legs: {e!r}; the side walk keeps its frames as drawn')
    walk_r = [A, B, C, D]
toward = [read(fb_rgb, fb[i], k_fb) for i in range(4)]
away = [read(fb_rgb, fb[i], k_fb) for i in (4, 5)]
walk_d = toward                                                          # left foot, pass, right foot, pass
walk_u = [away[0], away[1], S.mirror(away[0]), S.mirror(away[1])]        # two drawn steps and their mirror images

# talking: a dark mouth drawn on the front idle frame's grid, under the moustache
def mouth_at(cell):
    """The middle of his mouth: the beard's light rows, a third of the way down the beard."""
    rgb = cell[..., :3].astype(int)
    white = (rgb.min(2) > 140) & (cell[..., 3] > 0)
    rows = np.nonzero(white.sum(1) >= 4)[0]
    y = int(rows[len(rows) // 3])
    xs = np.nonzero(white[y])[0]
    return int(round(xs.mean())), y

def talk_frame(cell, w, hgt):
    out = cell.copy()
    if w:
        x, y = MOUTH
        out[y:y + hgt, x - w // 2:x - w // 2 + w, :3] = (52, 22, 24)
        out[y:y + hgt, x - w // 2:x - w // 2 + w, 3] = 255
    return out

all_cells, W, H = S.cells([front, breath(front), side_, breath(side_), back, breath(back),
                           *walk_r, *walk_d, *walk_u], anchor='head', pad=1)
idle = [all_cells[0:2], all_cells[2:4], all_cells[4:6]]
walk = [all_cells[6:10], all_cells[10:14], all_cells[14:18]]
MOUTH = mouth_at(idle[0][0])
talk = [[talk_frame(idle[0][0], 0, 0), talk_frame(idle[0][0], 3, 1), talk_frame(idle[0][0], 4, 2)]]
save(idle, 'keeper_idle', frame_rate=2, directions=['down', 'right', 'up'])
save(walk, 'keeper_walk', frame_rate=0, directions=['right', 'down', 'up'])    # frame rate: advkit.walk, in the generator
save(talk, 'keeper_talk', frame_rate=0, directions=['down'])

from advkit import walk as walkkit
stride_px = round(walkkit.footfall(walkkit.measure(walk[0]), plants=(0, 2), scale=1.0), 1)

# the poses (sprites/raw/keeper_poses.png), read at the step that makes the two standing poses his standing height
def head_width(rgba):
    """The widest run of the figure in its top 12% (the cap): his head's size on any sheet, in its own pixels."""
    al = rgba[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = al[ys[0]:ys[0] + max(2, int((ys[-1] - ys[0]) * 0.12))]
    return max(int(np.ptp(np.nonzero(r)[0])) + 1 for r in top if r.any())

ps_rgb, ps = grid_figures('sprites/raw/keeper_poses.png', 3, 3)
assert len(ps) == 9, len(ps)
side_head = head_width(S.rgba(md_rgb, *md[1])) / k_md                  # the cap's width in game pixels (side-on)
k_ps = float(np.median([h(ps[i]) for i in (3, 4)])) / HERO_H              # the two standing poses at his height
stoop, low, high, strike, pour, recoil, fall, lying, gale = [read(ps_rgb, p, k_ps) for p in ps]
REACH = {}
HAND_DROP = 3                                                          # game pixels his hands come down as the deed lands
def hand_point(cell):
    """His hands on a kneel frame facing right: a pixel in from the fingertips, and the middle of the hand there."""
    al = cell[..., 3] > 0
    xs = np.nonzero(al.any(0))[0]
    hx = int(xs[-1]) - 1
    return hx, float(np.nonzero(al[:, hx - 2:hx + 1].any(1))[0].mean())

def hands_down(cell, drop=HAND_DROP, reach=30, band=(12, 8)):
    """The kneel frame with his forearms lowered `drop` game pixels onto what he touches (round 10: the kneels touched
    nothing): in each column from `reach` pixels behind the fingertips to the fingertips, the forearm's band of rows
    (`band` above and below the hands) is stretched down by up to `drop` (none at the elbow, all of it at the hands),
    rows repeated whole, never resampled, so the sleeve stays joined to the shoulder."""
    hx, hy = hand_point(cell)
    out = cell.copy()
    top, bot = int(hy) - band[0], int(hy) + band[1]
    x0 = max(0, hx - reach)
    for x in range(x0, min(cell.shape[1], hx + 3)):
        d = int(round(drop * (x - x0) / max(1, hx - x0)))
        if d <= 0:
            continue
        col = cell[top:bot + 1, x]
        n = bot + 1 - top
        src = np.clip(np.floor(np.arange(n + d) * n / (n + d)).astype(int), 0, n - 1)   # each row repeated in turn
        seg = col[src]
        lo = min(cell.shape[0], top + n + d)
        below = cell[bot + 1:lo, x]
        if below.size and (below[..., 3] > 0).any():                  # never paint over the knee or the boot
            keep = below[..., 3] > 0
            seg_tail = seg[n:n + len(below)]
            seg_tail[keep] = below[keep]
            seg[n:n + len(below)] = seg_tail
        out[top:lo, x] = seg[:lo - top]
    return out

def held(cell, item, at, anchor='centre'):
    """`cell` with a prop drawn in his hands (over them): `at` is the hand point, the prop centred on it, or with
    anchor='top' its handle in his fist and the can below it, behind the fingertips (inside the frame)."""
    out = cell.copy()
    ih, iw = item.shape[:2]
    x = min(int(round(at[0])) - iw // 2, cell.shape[1] - iw - 1)
    y = int(round(at[1])) - (ih // 2 if anchor == 'centre' else 1)
    S.paste(out, item, x, y)
    return out

def kneel_sheet(name, kneel_cell, items=(None, None), anchor='centre', mirror=False):
    """sprites/<name>.png: the stoop, the kneel reaching out, and the deed frame with his hands lowered onto the thing
    (frame 2, where play_pose's at_frame lands the deed); `items` are what he holds on frames 1 and 2."""
    down_cell = hands_down(kneel_cell)
    cells = [stoop, kneel_cell, down_cell]
    kc, KW, KH = S.cells(cells, anchor='left', pad=1)                  # the back boot stays put as he goes down
    hp1, hp2 = hand_point(kc[1]), hand_point(kc[2])
    if items[0] is not None:
        kc[1] = held(kc[1], items[0], (hp1[0] - 2, hp1[1]), anchor)
    if items[1] is not None:
        kc[2] = held(kc[2], items[1], (hp2[0] - 2, hp2[1]), anchor)
    save([S.mirror(c) for c in kc] if mirror else kc, name, frame_rate=3, loop=False)
    return kc, KW, KH, hp2

# the pour (round 23, the panel: the spout ended on the brass ring under the lens door, outside the glass): the can's
# drawn spout, which ran out level and down past the burner, is taken off and a goose-neck spout drawn from the can's
# shoulder up into the open lens door to the font's filler (FONT_FILL, game pixels on the lamp room's grid) where he
# stands to pour (POUR_SPOT, units: build_adventure.py's LAMP_SPOT reads it back from keeper.json), oil at its lip.
POUR_SPOT = (574, 575)
FONT_FILL = (248, 136)
SPOUT_ROOT = (85, 46)                     # sheet pixels: the can's upper shoulder, on the side toward the lamp
OLD_SPOUT = (85, 49, 99, 60)              # the drawn spout's box (x0, y0, x1, y1) right of the can's body
def spout_to_font(cell):
    fw, fh = cell.shape[1], cell.shape[0]
    left = int(np.floor((POUR_SPOT[0] - fw) / 2 + 0.5))           # the engine's frame edge, rounded to the grid
    foot = int(np.floor(POUR_SPOT[1] * 3 / 8 + 0.5))
    tx, ty = left + fw - 1 - FONT_FILL[0], FONT_FILL[1] - (foot - fh)   # mirrored: he faces left at the lamp
    out = cell.copy()
    x0, y0, x1, y1 = OLD_SPOUT
    out[y0:y1, x0:x1] = 0
    rx, ry = SPOUT_ROOT
    n = max(abs(tx - rx), abs(ty - ry))
    tin = {}
    for i in range(n + 1):
        x, y = rx + round((tx - rx) * i / n), ry + round((ty - ry) * i / n)
        tin[(x, y)] = (176, 180, 170); tin[(x + 1, y)] = (92, 96, 94)   # lit on the side toward us
    tin[(tx - 1, ty)] = (176, 180, 170)                                  # the lip turned down toward the font
    oil = {(tx - 1, ty + 1): (214, 160, 64), (tx - 1, ty + 2): (180, 120, 40)}
    for (x, y) in list(tin) + list(oil):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = (x + dx, y + dy)
                if q not in tin and q not in oil and 0 <= q[0] < fw and 0 <= q[1] < fh and out[q[1], q[0], 3] == 0:
                    out[q[1], q[0]] = (8, 8, 16, 255)
    for (x, y), c in {**tin, **oil}.items():
        out[y, x] = (*c, 255)
    return out

# his own sprite sets, played where he stands (play_pose sprite_set): one row, facing right (mirrored for left)
for name, frames_, kw in (('keeper_strike', [strike], {}), ('keeper_pour', [pour], {}), ('keeper_gale', [gale], {}),
                          ('keeper_blast', [recoil, fall, lying], {'frame_rate': 3, 'loop': False})):
    cs, _, _ = S.cells(frames_, anchor='feet', pad=1)
    if name == 'keeper_pour':
        cs = [spout_to_font(cs[0])]
    save(cs, name, **({'frame_rate': 0} | kw), directions=['right'])

# ── the doze at the table (round 14: "Dozed off over my letter" was said standing beside a table with no chair) ──
# sprites/raw/keeper_doze.png: one row, facing right: asleep on a ladder-back chair, his head on his folded arms on an
# undrawn tabletop; sitting up rubbing an eye; the chair alone (prompts/keeper_doze.txt). Read at the step that makes
# him sitting about three quarters of his standing height, so his forearms rest at the table's height; the three are
# lined up on the chair (each frame's chair found where the chair alone fits its pixels), and placed so his hands on
# frame 1 lie on the tabletop by his letter. The chair stands at the table's end, its back legs behind Commodore's
# painted dish: the dish's own pixels are cut out of every frame, so the dish stays in front with no foreground mask
# (the opening's last shot shows the same frame).
SEATED = 0.76                                                         # seated, cap to boots, of his standing height
DOZE_HANDS = (216, 157)                                               # his fingertips on the tabletop, game pixels
def chair_offset(frame, chair):
    """Where the chair alone sits in `frame` (top-left, game pixels): the offset where most of the chair's pixels are
    on the frame's and the fewest fall outside it (the chair is behind him, so it is never wholly visible)."""
    fa, ca = frame[..., 3] > 0, chair[..., 3] > 0
    best = None
    for dy in range(0, fa.shape[0] - ca.shape[0] + 1):
        for dx in range(0, max(1, fa.shape[1] // 2) - 0):
            if dx + ca.shape[1] > fa.shape[1]:
                break
            win = fa[dy:dy + ca.shape[0], dx:dx + ca.shape[1]]
            score = int((win & ca).sum()) - 2 * int((~win & ca).sum())
            if best is None or score > best[0]:
                best = (score, dx, dy)
    return best[1], best[2]

dz_rgb, dz = grid_figures('sprites/raw/keeper_doze.png', 1, 3)
assert len(dz) == 3, len(dz)
k_dz = h(dz[1]) / (HERO_H * SEATED)
doze, woke, chair = [read(dz_rgb, p, k_dz) for p in dz]
offs = [chair_offset(doze, chair), chair_offset(woke, chair), (0, 0)]
dzc, DW, DH, _ = S.align([doze, woke, chair], offs, pad=1)
al = dzc[0][..., 3] > 0                                               # frame 1's fingertips: its right-most pixels
tip_x = int(np.nonzero(al.any(0))[0][-1])
tip_y = float(np.nonzero(al[:, tip_x])[0].mean())
DZ_X, DZ_Y = int(round(DOZE_HANDS[0] - tip_x)), int(round(DOZE_HANDS[1] - tip_y))   # the cells' top-left on the room
room_low = np.asarray(Image.open('backgrounds/source/room_low.png').convert('RGB')).astype(int)
from scipy import ndimage as _nd
DISH_BOX = (136, 201, 172, 216)                                       # x0, y0, x1, y1: the dish on the floor
bx = np.zeros(room_low.shape[:2], bool)
bx[DISH_BOX[1]:DISH_BOX[3], DISH_BOX[0]:DISH_BOX[2]] = True
dish = bx & ((room_low[..., 2] >= room_low[..., 0] - 2) | (room_low.sum(2) < 45))   # tin and rim: no wood's red
dish = _nd.binary_fill_holes(dish)
lab, n = _nd.label(dish)
dish = lab == 1 + int(np.argmax(_nd.sum(dish, lab, range(1, n + 1))))
# the chair's open spaces (between the ladder-back's slats, under the seat, between the legs) came back filled with a
# flat grey-black (owner, Dec 21 2026: "black in its background in between the chair arms"): in each frame, a fill
# pixel two or more pixels from anything else is a gap, and the gap is opened up to a one-pixel outline left round
# the wood and the keeper (his coat's darks are navy, not the fill, and its few black pixels sit beside navy)
def _dark(c):                                                         # the fill: near-black and grey, never his navy
    rgb = c[..., :3].astype(int)
    return (c[..., 3] > 0) & (rgb.sum(2) < 100) & (rgb[..., 2] - rgb[..., 0] < 18)
_cross = _nd.generate_binary_structure(2, 1)
for c in dzc:
    dk, solid = _dark(c), (c[..., 3] > 0) & ~_dark(c)
    gap = dk & ~_nd.binary_dilation(solid, structure=np.ones((3, 3), bool))
    gap = _nd.binary_dilation(gap, structure=_cross) & dk & ~_nd.binary_dilation(solid, structure=_cross)
    c[..., 3][gap] = 0
cover = dish[DZ_Y:DZ_Y + DH, DZ_X:DZ_X + DW]
for c in dzc:
    c[:cover.shape[0], :cover.shape[1], 3][cover] = 0
save(dzc, 'keeper_doze', frame_rate=0,
     anchor=[(DZ_X + DW / 2) * 2, (DZ_Y + DH) * 8 / 3])                # 960x720 units, the cells' bottom-centre

# ── Commodore ───────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/raw/cat_480.png: two rows of three, every frame facing right: loaf (eyes half open), loaf (shut), loaf (an
# ear back), the leap, eating nose down, chewing. Each is turned to face left, the way he lies on the box, leaps down
# to the dish and eats.
cat_rgb, cat = grid_figures('sprites/raw/cat_480.png', 2, 3, min_px=400)
assert len(cat) == 6, len(cat)
CAT_LOAF = 40                                                      # the loaf, tail and all, in game pixels across
k_cat = (cat[0][0][1].stop - cat[0][0][1].start) / CAT_LOAF
loaf_open, loaf_shut, loaf_ear = [S.mirror(read(cat_rgb, p, k_cat)) for p in cat[:3]]
# stretched out he is longer than the loaf: the leap and the crouches are read at the step that makes each CAT_LONG
# from nose to tail tip, so the cat on the floor is the cat on the box
CAT_LONG = 52
def long_cat(p):
    return S.mirror(read(cat_rgb, p, (p[0][1].stop - p[0][1].start) / CAT_LONG))
leap, nose, chew = [long_cat(p) for p in cat[3:]]
lc, _, _ = S.cells([loaf_open, loaf_shut, loaf_ear], anchor='feet', pad=0)
ec, _, _ = S.cells([nose, chew], anchor='feet', pad=0)
save(lc, 'cat_loaf', frame_rate=2, sequence=[0, 0, 0, 1, 1, 1, 1, 2, 1, 1, 1, 0])   # eyes open, then shut, an ear flicks
save(ec, 'raw/cat_eat', frame_rate=3, sequence=[0, 0, 1, 0, 0, 1])   # read by build_reactions.py (cat_after)
save([leap], 'cat_leap', frame_rate=0)

# ── icons and the small things in the rooms ─────────────────────────────────────────────────────────────────────
it_rgb, its = grid_figures('items/raw/items_480.png', 2, 5, min_px=300)
NAMES = ['wet_matches', 'dry_matches', 'wick_scissors', 'oil_key', 'oil_can', 'kipper', 'lamp_wick', None,
         'padlock', 'padlock_open']
assert len(its) == len(NAMES), len(its)
it_grid = P.grid_of(it_rgb.astype(np.uint8))
ICON_CELLS = 40
WORLD_ONLY = {'padlock', 'padlock_open'}     # drawn in the room only (prop_padlock*), never carried: no icon
os.makedirs('items', exist_ok=True)
art = {}
for (sl, own), name in zip(its, NAMES):
    if name is None:
        continue
    crop = S.rgba(it_rgb, sl, own)
    art[name] = crop
    n = max(1, round(max(own.shape) / it_grid[0] / ICON_CELLS))
    step = it_grid[0] * n
    cell = fringe(S.crop_to_content(P.cells(crop, (step, step, it_grid[2], it_grid[3]), off=(sl[0].start, sl[1].start))))
    side_ = max(cell.shape[:2]) + 2
    sq = np.zeros((side_, side_, 4), np.uint8)
    S.paste(sq, cell, (side_ - cell.shape[1]) // 2, (side_ - cell.shape[0]) // 2)
    k = max(1, 200 // side_)
    if name in WORLD_ONLY:
        continue
    Image.fromarray(np.repeat(np.repeat(sq, k, 0), k, 1), 'RGBA').save(f'items/{name}.png')
    if name == 'kipper':
        # the warm kipper (what `transform_item` turns it into on the stove): the same fish a shade browner, with three
        # wisps of steam over it, drawn cell by cell on the icon's own grid (no new picture)
        warm = sq.copy()
        on = warm[..., 3] > 0
        rgb = warm[..., :3].astype(float)
        rgb[on] = np.clip(rgb[on] * (0.96, 0.80, 0.62) + (12, 2, 0), 0, 255)
        warm[..., :3] = rgb.astype(np.uint8)
        cols = np.nonzero(on.any(0))[0]
        for n, fx in enumerate((0.28, 0.52, 0.76)):
            x = int(cols[0] + fx * (cols[-1] - cols[0]))
            top = int(np.nonzero(on[:, x - 1:x + 2].any(1))[0][0])
            for up in range(2, min(14, top + 1)):                # a wisp: two cells wide, leaning left then right
                wx = x + (((up + 2 * n) // 3) % 2) * 2
                warm[top - up, wx:wx + 2] = (240, 240, 232, 255 if up < 9 else 160)
        Image.fromarray(np.repeat(np.repeat(warm, k, 0), k, 1), 'RGBA').save('items/warm_kipper.png')
Image.open('items/oil_can.png').save('items/oil_can_full.png')        # the same can (an icon of its own would match)

def small(name, cells_wide=None, cells_high=None, rotate=0):
    """A world sprite from an icon's art: read at a step that makes it `cells_wide` (or `cells_high`) game pixels."""
    crop = art[name]
    if rotate:
        crop = np.rot90(crop, rotate).copy()
    al = crop[..., 3] > 0
    ys, xs = np.nonzero(al)
    step = (np.ptp(xs) + 1) / cells_wide if cells_wide else (np.ptp(ys) + 1) / cells_high
    g = P.grid_of(crop[..., :3], step)
    return fringe(S.crop_to_content(P.cells(crop, g)))

# Drawn here pixel by pixel: the matchbox drying on the stove top (an 1890s Lucifer box lying flat on the iron, seen
# from a little above: its yellow label with the red mark on top, the white match heads showing at the open end of the
# tray, and a thin red side under it; wet: darker and bluer). Read off the icons it came out a smudge. Round 22 (the
# Director): it was drawn standing on its side, five pixels tall, and read as a block propped on the stove; now flat.
PIX = {'r': (178, 46, 38), 'R': (120, 28, 26), 'y': (226, 186, 70), 'w': (238, 232, 214), 'k': (24, 20, 30),
       's': (196, 202, 210), 'S': (112, 118, 132), 'b': (176, 130, 44), 'B': (110, 74, 26), 'h': (250, 238, 176),
       'K': (208, 156, 96), 'Q': (172, 114, 52), 'q': (118, 70, 24)}   # the kipper: lit back, gold, shaded belly
def pix(rows, wet=False):
    a = np.zeros((len(rows), max(len(r) for r in rows), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                c = np.array(PIX[ch], float)
                if wet:
                    c = c * 0.72 + np.array([0, 6, 26])
                a[y, x] = (*np.clip(c, 0, 255).astype(np.uint8), 255)
    return a
MATCHBOX = ['.kkkkkkkkkk.',
            'kyyRyyyrwhwk',
            'kyyyyyyrwwwk',
            'kRRRRRRRRRRk',
            '.kkkkkkkkkk.']
# the wick scissors lying flat on the tabletop, seen from above at the table's slant: two black finger loops, the
# steel blades closed to a point (a light upper blade, a shaded lower one). Read off the icons they stood upright.
# Haskell's padlock on the oil butt's tap, shut and open: a steel shackle (it stands out against the butt's brown
# staves, where brass alone did not) over an outlined brass body with a keyhole. Read off the icons it was 7x10 and
# came out a smudge (owner, Dec 21 2026: "make that more legible").
PADLOCK = ['...kkkkk...',
           '..ksssssk..',
           '.ksSkkkSsk.',
           '.ksk...ksk.',
           '.ksk...ksk.',
           '.ksk...ksk.',
           'kkkkkkkkkkk',
           'khyyyyyyybk',
           'kyyyykyyybk',
           'kyyykkkyybk',
           'kyyyykyyybk',
           'kbbbbkbbbBk',
           'kBBBBBBBBBk',
           '.kkkkkkkkk.']
PADLOCK_OPEN = ['...kkkkk...',              # the shackle up out of the body, its short leg free
                '..ksssssk..',
                '.ksSkkkSsk.',
                '.ksk...ksk.',
                '.ksk...ksk.',
                '.ksk...kSk.',
                '.ksk....k..',
                '.ksk.......',
                '.ksk.......',
                'kkkkkkkkkkk',
                'khyyyyyyybk',
                'kyyyykyyybk',
                'kyyykkkyybk',
                'kyyyykyyybk',
                'kbbbbkbbbBk',
                'kBBBBBBBBBk',
                '.kkkkkkkkk.']
# the kipper laid flat on the stove's hot plate (polish round 6, the reviewer: the dish's kipper, drawn at a slant,
# stood on its tail at the stove top's back edge with half of it over the wall): a smoked herring lying on its side,
# seen from a little above, its head to the left with an eye, its golden back lit, its belly shaded, the tail forked
KIPPER_FLAT = ['..kkkkkkkkk.kk',
               '.kQKKKKKKKQkQk',
               'kQkKKKKKKQQQQk',
               '.kqqqqqqqqqkqk',
               '..kkkkkkkkk.kk']
SCISSORS = ['.kk........',
            'k..kS......',
            '.kkkSsssss.',
            'k..kSSSSSSs',
            '.kk........']

# the empty plate, once he takes the kipper: the plate's own pixels with the fish painted out in the plate's tin
# colours (from the room as painted: backgrounds/source/room_low.png), a few brown crumbs left
ROOM = np.asarray(Image.open('backgrounds/source/room_low.png').convert('RGB')).astype(int)
PLATE_BOX = (254, 140, 292, 158)                                        # x0, y0, x1, y1 in game pixels
def empty_plate():
    """The plate without the fish: the plate's own ellipse redrawn where the fish lay (its tin, its dark rim), the
    wall behind where the fish rose above the rim (each pixel the nearest wall pixel above it in its column), and
    three brown crumbs. Only the fish's pixels change."""
    from scipy import ndimage
    x0, y0, x1, y1 = PLATE_BOX
    c = ROOM[y0:y1, x0:x1]
    fish = (c[..., 0] > c[..., 2] + 40) & (c[..., 0] > 100) & (c[..., 1] > 70)
    fish = ndimage.binary_dilation(fish, iterations=2) & (c.mean(2) < 235)
    lab, n = ndimage.label(fish)
    keep = np.argmax(ndimage.sum(fish, lab, range(1, n + 1))) + 1 if n else 0
    fish = lab == keep
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    cx, cy, rx, ry = 273 - x0, 153.5 - y0, 17.5, 4.2                  # the plate, seen from above at a slant
    tin_light, tin, rim = (204, 212, 216), (156, 166, 176), (26, 22, 30)
    for y, x in zip(*np.nonzero(fish)):
        d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        if d <= 0.55:
            col = tin_light if y < cy else tin
        elif d <= 1.0:
            col = rim if y < cy else tin
        else:
            yy = y
            while yy > 0 and fish[yy, x]:
                yy -= 1
            col = tuple(c[yy, x])
        out[y, x] = (*col, 255)
    for dx, dy in ((-4, 0), (2, 1), (6, 0)):                           # crumbs
        out[int(cy) + dy, int(cx) + dx] = (120, 84, 40, 255)
    return out

can = small('oil_can', cells_high=24)     # a gallon can at his shin's height, not a toy

# the kneels (the poses' stoop and kneel frames, above, with the props he holds from the icons' art)
kipper_held = small('kipper', cells_wide=10)
can_held = small('oil_can', cells_high=22)          # a little smaller than the can on the boards: nearer the eye there
wick_held = small('lamp_wick', cells_wide=8)
for name, kneel_cell, items, anchor, mirror in (
        ('keeper_kneel_dish_l', low, (kipper_held, None), 'centre', True),      # the kipper, then set in the dish
        ('keeper_kneel_dish_hold_l', low, (kipper_held, kipper_held), 'centre', True),   # the cold kipper held over the dish (round 20)
        ('keeper_kneel_tap_r', low, (None, None), 'centre', False),             # the key to the padlock
        ('keeper_kneel_fill_r', low, (can_held, can_held), 'top', False),       # the can held under the tap
        ('keeper_kneel_box_r', high, (None, wick_held), 'centre', False),       # a wick out of the box
        ('keeper_kneel_can_r', low, (None, can_held), 'top', False)):           # the can off the boards, in his fist
    kc, KW, KH, (hx, hy) = kneel_sheet(name, kneel_cell, items, anchor, mirror)
    kind = 'high' if kneel_cell is high else 'low'
    # where his hands are on the deed frame, from the sprite's bottom-centre facing right, in 960x720 units (2 across
    # and 8/3 down a game pixel): build_adventure.py's spot() kneels him so they land on the thing
    REACH[kind] = {'frame_width': KW, 'frame_height': KH,
                   'hand_dx': round((hx + 0.5 - KW / 2) * 2), 'hand_dy': round((KH - hy) * 720 / 270)}
PROPS = {'prop_scissors': pix(SCISSORS),                                # lying on the table in the keeper's room
         'prop_oil_can': np.rot90(can, -1).copy(),                         # lying on its side where it rolled
         'prop_padlock': pix(PADLOCK), 'prop_padlock_open': pix(PADLOCK_OPEN),
         'prop_kipper': small('kipper', cells_wide=12),                     # in the cat's dish by the stove
         'prop_kipper_flat': pix(KIPPER_FLAT),                              # laid flat on the stove's hot plate
         'prop_matches': pix(MATCHBOX), 'prop_wet_matches': pix(MATCHBOX, wet=True),
         'prop_plate_empty': empty_plate()}
for name, img in PROPS.items():
    save([img], name, frame_rate=0)

meta = {'frame_width': W, 'frame_height': H, 'stride_px': stride_px, 'mouth': list(MOUTH), 'reach': REACH,
        'plate_box': list(PLATE_BOX), 'pour_spot': list(POUR_SPOT)}
json.dump(meta, open('sprites/keeper.json', 'w'), indent=2)
print(f'keeper {W}x{H} (k {k_md:.2f}/{k_sw:.2f}/{k_fb:.2f}), stride {stride_px} px, mouth {MOUTH}; reach {REACH} '
      f'(k {k_ps:.2f}); cat k {k_cat:.2f}; {len(art)} icons; props {", ".join(PROPS)}')
