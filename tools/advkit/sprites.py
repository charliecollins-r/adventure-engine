"""Turn raw generated pictures (figures on a pure #0000FF background) into game sprites, the same way every time.

The pipeline, in the order a build script uses it:

    1. key        keyed(path) / key_blue(rgb)        what is figure and what is blue screen (soft_key: soft alpha)
    2. clean      drop_ground_line, strip_thin, split_touching, fill holes
    3. split      components(mask) / frames(rgb, mask)  each figure as an RGBA frame, in reading order
    4. scale      shrink(frame, k) / scale_to(frames, target)   box filter over the figure's OWN pixels
                  (painterly sprites only: pixel art is read on its own grid with advkit.pixgrid, never averaged)
    5. align      anchors (head_x, feet_xy, pole_x, top_xy) + cells()/align() + place_at()
    6. sheet      loop(cells, order) (loops are columns), grid(rows)
    7. colours    palette(imgs, n) one palette per character (painterly sprites). Pixel-art pictures: advkit.pixgrid
    8. composite  paste(), behind() (a figure behind painted scenery), merge_edit()/changed_only() (mask edits;
                  align_edit() lines a re-rendered edit up with the original, state_sprite() cuts what it changed),
                  decal() (a flat thing laid on the floor in the room's perspective: scratches, a rug, a puddle)
    9. talking    blend_mouths(): generated talking frames' mouths lined up and blended onto the idle frame (only the
                  mouth moves); mouths_onto(): the same mouths on another pose sheet (sitting, riding);
                  talk_overlay(): a full talking sheet cut down to the mouth patches (sprite `talk_overlay`);
                  drawn_mouth_overlay(): a pixel-art person's mouth drawn by code from a mouth point per column
                  (no new pictures; pair it with the object sprite's `speaker`)
   10. light      room_colour(painting, box) + shade_to(frame, colour): grade a figure toward the shade it sits in
   11. idle life  pulse(), flicker() (a painted light breathing or stuttering, cut from the painting), drip(),
                  motes(), orbit() (a moth at a lamp), steam(), glow(), passing_shadow() (boots past a lit
                  door gap), all drawn a pixel at a time; idle_loop(kind, ...) picks one by name; idle_sheet():
                  sheet, sprite block and position in one call
   12. runs       run_sheet(): a generated run or gallop sheet → keyed, cut, sized to the still sprite of the same
                  creature (by head size or height), aligned on the nose (or feet), feet on one row, saved + sidecar
   13. stand-in   standin_hero(): a plain hero drawn by code (idle, walk on the standard cycle, talk with four
                  mouths) so a new adventure walks and talks before its art exists; replaced by the real sheets

Images are NumPy arrays: RGB as (h, w, 3) and RGBA as (h, w, 4) uint8. A frame's alpha is 0 or 255 unless you used
soft_key. Every function is pure (returns a new array) unless its docstring says otherwise.

    from advkit.sprites import *
    rgb, fg = keyed("sprites/raw/hero_walk_raw.webp")
    fg = drop_ground_line(fg)
    walk = scale_to(frames(rgb, fg), 96)                    # 96 game pixels tall
    cells_, W, H = cells(walk, anchor="head")               # head still, feet on the bottom row
    apply = palette(cells_, 32)
    save(loop([apply(c) for c in cells_], [0, 1, 2, 3, 4, 5]), "sprites/hero_walk.png")
"""
import math

import numpy as np
from PIL import Image
from scipy import ndimage

__all__ = [
    "load_rgb", "load_rgba", "save", "key_blue", "keyed", "soft_key", "despill", "warm_edges", "no_key_blue",
    "drop_ground_line", "strip_thin", "split_touching", "components", "rgba", "frames", "crop_to_content",
    "mirror", "outline", "shrink", "scale_to", "head_x", "feet_xy", "top_xy", "pole_x", "place", "cells",
    "align", "place_at", "paste", "grid", "loop", "save_sheet", "steps", "palette", "quantize", "pixelate", "snap_to_grid",
    "upscale", "behind", "lattice", "merge_edit", "changed_only", "align_edit", "feather_box", "state_sprite",
    "talk_overlay", "blend_mouths", "mouths_onto", "mouth_mask", "face_box", "room_colour", "shade_to",
    "pulse", "flicker", "FLICKER", "drip", "motes", "orbit", "steam", "glow", "passing_shadow", "idle_loop",
    "IDLE_KINDS", "idle_sheet", "nose_xy", "run_sheet", "standin_hero", "STANDIN_COLOURS",
]

# ── files ────────────────────────────────────────────────────────────────────────────────────────────────────────
def load_rgb(path):
    """Any image file as an (h, w, 3) int array (int, so differences like b - r don't wrap)."""
    return np.asarray(Image.open(path).convert("RGB")).astype(int)

def load_rgba(path):
    return np.asarray(Image.open(path).convert("RGBA")).copy()

def save(img, path):
    """Save an RGBA (or RGB) array as PNG/WebP by extension."""
    img = np.asarray(img).clip(0, 255).astype(np.uint8)
    Image.fromarray(img, "RGBA" if img.shape[-1] == 4 else "RGB").save(path)
    return path

# ── 1. keying ────────────────────────────────────────────────────────────────────────────────────────────────────
def key_blue(rgb, b_min=140, margin=90):
    """Figure mask (True = figure) for art on a pure #0000FF screen. A pixel is screen when
    b > b_min and b - r > margin and b - g > margin. Lower `margin` keys more of the blue fringe but starts to eat
    blue clothing; the default is what Blackmarsh and The Harvest use."""
    rgb = np.asarray(rgb).astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    screen = (b > b_min) & (b - r > margin) & (b - g > margin)
    return ~screen

def keyed(path, b_min=140, margin=90):
    """Load a raw sheet and key it: returns (rgb int array, figure mask)."""
    rgb = load_rgb(path)
    return rgb, key_blue(rgb, b_min, margin)

def soft_key(rgb, hard=120, soft=50, despill_to=12):
    """Soft alpha (0..1) for painterly art whose edges blend into the blue: alpha falls from 1 to 0 as blue's lead
    over red and green rises from hard - soft to hard. Edge pixels get their blue pulled down (despill). Use for
    smooth, high-resolution sprites (Tilly); use key_blue for pixel art, which wants hard edges.
    Returns (rgb float array, alpha float array)."""
    a = np.asarray(rgb).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lead = b - np.maximum(r, g)
    alpha = np.clip((hard - lead) / soft, 0, 1)
    alpha[alpha < 0.08] = 0
    return despill(a, alpha < 1, despill_to), alpha

def despill(rgb, where, allowance=12):
    """Pull blue down to at most max(r, g) + allowance at the pixels in `where` (edge fringe)."""
    a = np.asarray(rgb).astype(float).copy()
    cap = np.maximum(a[..., 0], a[..., 1]) + allowance
    a[..., 2] = np.where(where, np.minimum(a[..., 2], cap), a[..., 2])
    return a

def no_key_blue(cell, fallback=(24, 20, 30)):
    """Recolour the opaque pixels left in the key's own blue (R and G under 6, B over 45: a keyed edge read as figure,
    the validator's `key blue in the hero` lint) to the darkest opaque neighbour that isn't key blue (the figure's own
    outline there), else `fallback`. Alpha and every other pixel are untouched, so anchors and hand points read off the
    sheet stay put. Follow the Water's round 30 (`no_key_blue` in its build_sprites.py), shared since Halfmoon's polish
    round 5. Returns a new RGBA array."""
    c = np.array(cell, copy=True)
    a = c.astype(int)
    bad = (a[..., 3] > 0) & (a[..., 0] < 6) & (a[..., 1] < 6) & (a[..., 2] > 45)
    if not bad.any():
        return c
    h, w = bad.shape
    for y, x in zip(*np.nonzero(bad)):
        best = None
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if (dy or dx) and 0 <= yy < h and 0 <= xx < w and c[yy, xx, 3] > 0 and not bad[yy, xx]:
                    v = int(a[yy, xx, :3].sum())
                    if best is None or v < best[0]:
                        best = (v, c[yy, xx, :3].copy())
        c[y, x, :3] = best[1] if best is not None else fallback
    return c

def warm_edges(rgb, alpha, band=4):
    """Recolour blue-tinted pixels within `band` px of the transparent edge to a warm dark brown of the same
    brightness (the navy outline a blue screen leaves on painterly art). The inside is untouched."""
    a = np.asarray(rgb).astype(float)
    solid = np.asarray(alpha) > 0.5
    near = ndimage.binary_dilation(~solid, iterations=band) & solid
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    bluish = near & (b > r + 6) & (b > g)
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    out = a.copy()
    out[bluish] = np.stack([lum * 1.3, lum * 0.95, lum * 0.7], -1)[bluish].clip(0, 255)
    return out

# ── 2. cleaning masks ────────────────────────────────────────────────────────────────────────────────────────────
def drop_ground_line(mask, bottom_rows=30, fill=0.8):
    """Remove a ground line the generator drew under the feet: rows in the bottom `bottom_rows` that are more than
    `fill` covered. Only the bottom rows are checked: checking the whole height also catches a fence bar or a table
    edge behind the figure and cuts it in half. Works on a whole sheet or one frame's mask."""
    m = np.asarray(mask, bool).copy()
    wide = m.mean(1) > fill
    wide[:-bottom_rows] = False
    m[wide] = False
    return m

def strip_thin(mask, iterations=6, regrow=None):
    """Keep the solid figure and drop thin structures (a mesh square under an object, a fence wire behind a man):
    a morphological opening removes everything thinner than about 2 * iterations px, the largest piece left is the
    figure, and it is regrown by `regrow` px (default iterations + 1) inside the original mask, so its own edges
    and thin parts that touch it (fingers, a cigarette) come back."""
    m = np.asarray(mask, bool)
    core = ndimage.binary_opening(m, iterations=iterations)
    lab, n = ndimage.label(core)
    if n == 0:
        return np.zeros_like(m)
    big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    return m & ndimage.binary_dilation(big, iterations=iterations + 1 if regrow is None else regrow)

def split_touching(mask, count, search=60):
    """Separate `count` figures in a row that touch (hands nearly meeting): cut a one-pixel blank column at the
    emptiest column within `search` px of each even split. Use when components() returns fewer frames than drawn."""
    m = np.asarray(mask, bool).copy()
    cols = m.sum(0)
    xs = np.nonzero(cols)[0]
    if len(xs) == 0 or count < 2:
        return m
    x0, x1 = xs.min(), xs.max()
    for k in range(1, count):
        c = int(x0 + (x1 - x0) * k / count)
        lo, hi = max(0, c - search), min(m.shape[1], c + search)
        m[:, lo + int(np.argmin(cols[lo:hi]))] = False
    return m

# ── 3. splitting into frames ─────────────────────────────────────────────────────────────────────────────────────
def components(mask, min_px=3000, row_height=None, group=0):
    """The figures in a mask as [(slice, own_mask)], in reading order: rows (by top edge // row_height) then left to
    right; with row_height None, simply left to right. Pieces under min_px are dropped (specks, stray marks).
    group=N first joins pieces within N px of each other (a smoke puff, a thread or a loose blade stays with its
    frame); the returned own_mask is still only the real figure pixels."""
    m = np.asarray(mask, bool)
    lab, _ = ndimage.label(ndimage.binary_dilation(m, iterations=group) if group else m)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl is None:
            continue
        own = (lab[sl] == i) & m[sl]
        if own.sum() >= min_px:
            out.append((sl, own))
    key = (lambda t: (t[0][0].start // row_height, t[0][1].start)) if row_height else (lambda t: t[0][1].start)
    return sorted(out, key=key)

def rgba(rgb, sl, own):
    """Cut one component out as an RGBA frame (alpha 255 on its own pixels)."""
    out = np.zeros(own.shape + (4,), np.uint8)
    out[..., :3] = np.asarray(rgb)[sl].clip(0, 255)
    out[..., 3] = own * 255
    return out

def frames(rgb, mask, min_px=3000, row_height=None, count=None, fill_holes=False, group=0):
    """Every figure on a keyed sheet as an RGBA frame, in reading order.
    count=N cuts touching figures apart first (split_touching). fill_holes=True closes holes inside a figure (a
    gap between arm and body showing blue would otherwise be see-through); leave it off for things you see through
    (chain-link, a ladder)."""
    m = np.asarray(mask, bool)
    if count:
        m = split_touching(m, count)
    out = []
    for sl, own in components(m, min_px, row_height, group):
        if fill_holes:
            own = ndimage.binary_fill_holes(own)
        out.append(rgba(rgb, sl, own))
    return out

def crop_to_content(img):
    """Trim fully transparent rows and columns."""
    al = img[..., 3] > 0
    if not al.any():
        return img[:0, :0]
    ys, xs = np.nonzero(al)
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def room_colour(painting, box, size=(960, 720)):
    """The mean RGB of a painting inside `box` (x0, y0, x1, y1 in 960x720 units): the light a figure sits in."""
    p = load_rgb(painting) if isinstance(painting, str) else np.asarray(painting)[..., :3]
    kx, ky = p.shape[1] / size[0], p.shape[0] / size[1]
    x0, y0, x1, y1 = box
    return tuple(float(v) for v in p[round(y0 * ky):round(y1 * ky), round(x0 * kx):round(x1 * kx)]
                 .reshape(-1, 3).mean(0))

def shade_to(img, colour, amount=0.18, darken=0.0):
    """Grade an RGBA figure toward the light of the spot it sits in, so a generated sprite lit like the hero does not
    glow in a shady corner: its colours are multiplied by `colour` (normalised to its brightest channel, so only the
    hue moves), mixed in by `amount` (0.15-0.2 is a light grade), then dimmed by `darken` (0.05-0.1). Alpha is kept.
    Sample `colour` with room_colour() beside the figure (not under it). Grade every sheet of one creature the same,
    easing `amount` to 0 where it walks into the light."""
    a = np.asarray(img).astype(float)
    tint = np.array(colour[:3], float)
    tint = tint / max(tint.max(), 1.0)
    a[..., :3] *= (1 - amount + amount * tint) * (1 - darken)
    return a.clip(0, 255).astype(np.uint8)

def mirror(img):
    """Flip left to right (a figure drawn facing the wrong way)."""
    return np.ascontiguousarray(img[:, ::-1])

def outline(img, color=(28, 28, 32)):
    """A one-pixel dark outline round the figure (pads by 1 px), so a small sprite reads on a busy background."""
    f = np.pad(img, ((1, 1), (1, 1), (0, 0)))
    al = f[..., 3] > 0
    ring = ndimage.binary_dilation(al) & ~al
    f[ring] = (*color, 255)
    return f

# ── 4. scaling ───────────────────────────────────────────────────────────────────────────────────────────────────
def shrink(img, k, coverage=0.5, fringe=(60, 60, 66), fringe_margin=30):
    """Box-filter an RGBA frame down by factor k (0 < k <= 1), averaging colour over the figure's OWN pixels only.
    For painterly sprites. A sprite that is already pixel art is read on its own grid instead (advkit.pixgrid).

    A plain resize averages the transparent (blue-screen) pixels into the colour, which turns thin or dithered art
    (steam, drops, chain-link, a checkerboard of light pixels) dark and blue. Here each output pixel's colour is the
    mean of only the opaque input pixels under it, and it is opaque when at least `coverage` of it was covered.
    Output pixels still blue-tinted by more than `fringe_margin` are repainted `fringe` (set fringe=None to keep)."""
    h, w = img.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    a = (img[..., 3] > 0).astype(np.float32)

    def box(ch):
        return np.asarray(Image.fromarray(np.asarray(ch, np.float32), "F").resize(size, Image.BOX))

    cov = box(a)
    rgb = np.dstack([box(img[..., c].astype(np.float32) * a) for c in range(3)]) / np.maximum(cov, 1e-6)[..., None]
    al = cov >= coverage
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = np.clip(np.round(rgb), 0, 255)
    out[..., 3] = al * 255
    if fringe is not None:
        tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]).astype(int) > fringe_margin)
        out[tint, :3] = fringe
    return out

def scale_to(frame_list, target, measure="h", **kw):
    """Scale a sheet's frames together so they come out `target` pixels in the game. Generated sheets are each drawn
    at their own size, so measure every sheet: measure "h" maps the median frame height to target, "w" the median
    width, "max" the tallest frame (use when frames include a crouch that would skew the median). kw go to shrink."""
    if measure == "max":
        ref = max(f.shape[0] for f in frame_list)
    elif measure == "w":
        ref = float(np.median([f.shape[1] for f in frame_list]))
    else:
        ref = float(np.median([f.shape[0] for f in frame_list]))
    return [shrink(f, target / ref, **kw) for f in frame_list]

# ── 5. anchors and alignment ─────────────────────────────────────────────────────────────────────────────────────
def head_facing(cell, min_margin=1.0):
    """Which way a side-on figure's head faces: "left", "right", or None when it can't tell (a head bowed straight
    down, no hair or face found, or the two too close). The hair is the biggest dark warm patch in the figure's upper
    half; the face is the skin inside the hair's box (grown a few pixels); the face lies on the side the figure looks.
    Built for a dark-haired hero drawn side-on (Follow the Water round 23: a pose sheet named for one side whose head
    looked the other way, so she popped round as the pose began). min_margin: pixels between the face's and the
    hair's centres below which it answers None."""
    a = np.asarray(cell).astype(int)
    al = a[..., 3] > 0
    if not al.any():
        return None
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    ys = np.nonzero(al.any(1))[0]
    top, bot = int(ys[0]), int(ys[-1])
    upper = np.zeros_like(al)
    upper[top: top + max(1, int((bot - top) * 0.5))] = True
    hair = al & upper & (r + g + b < 260) & (r > b + 8) & (r >= g)
    lab, n = ndimage.label(hair)
    if not n:
        return None
    hm = lab == 1 + int(np.argmax(ndimage.sum(hair, lab, range(1, n + 1))))
    hy, hx = np.nonzero(hm)
    box = np.zeros_like(al)
    box[max(0, hy.min() - 2): hy.max() + 3, max(0, hx.min() - 3): hx.max() + 4] = True
    skin = al & box & (r > 150) & (r > g + 15) & (g > b + 5)
    sx = np.nonzero(skin)[1]
    if len(sx) < 4:
        return None
    d = float(sx.mean() - hx.mean())
    if abs(d) < min_margin:
        return None
    return "right" if d > 0 else "left"


def check_sheet_facing(cells, facing, min_margin=1.0):
    """The cells whose head faces away from `facing` ("left"/"right"): [(index, found)]. A pose sheet named for one
    side (`_l`/`_r`) whose first frame looks the other way makes the hero pop round as the pose begins; a cell it
    can't read (head_facing None) passes."""
    bad = []
    for i, c in enumerate(cells):
        f = head_facing(c, min_margin)
        if f and f != facing:
            bad.append((i, f))
    return bad


def head_x(img, frac=0.2):
    """Centre x of the top `frac` of the figure: line standing figures up on the head, so nothing wobbles
    sideways while arms and legs swing."""
    al = img[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    if len(ys) == 0:
        return img.shape[1] / 2
    top = al[ys[0]: ys[0] + max(1, int(round((ys[-1] - ys[0] + 1) * frac)))]
    xs = np.nonzero(top.any(0))[0]
    return (xs.min() + xs.max() + 1) / 2

def feet_xy(img, rows=None):
    """(x, y) of the feet: the centre of the lowest `rows` rows of the figure (default a sixth of its height) and
    the row just below the lowest opaque pixel."""
    al = img[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    if len(ys) == 0:
        return img.shape[1] / 2, img.shape[0]
    n = rows or max(1, (ys[-1] - ys[0] + 1) // 6)
    xs = np.nonzero(al[ys[-1] - n + 1: ys[-1] + 1].any(0))[0]
    return (xs.min() + xs.max() + 1) / 2, ys[-1] + 1

def top_xy(img, rows=None):
    """(x, y) of the top of the head: the centre of the top `rows` rows (default a tenth of the height)."""
    al = img[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    if len(ys) == 0:
        return img.shape[1] / 2, 0
    n = rows or max(1, (ys[-1] - ys[0] + 1) // 10)
    xs = np.nonzero(al[ys[0]: ys[0] + n].any(0))[0]
    return (xs.min() + xs.max() + 1) / 2, ys[0]

def pole_x(img, rows=None):
    """Centre x of the bottom `rows` rows of the figure (default a third of its height): for something on a pole or
    stalk (a camera that turns), line the pole up."""
    al = img[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    if len(ys) == 0:
        return img.shape[1] / 2
    n = rows or max(1, (ys[-1] - ys[0] + 1) // 3)
    xs = np.nonzero(al[max(0, ys[-1] - n + 1): ys[-1] + 1].any(0))[0]
    return (xs.min() + xs.max() + 1) / 2 if len(xs) else img.shape[1] / 2

_ANCHORS = {"head": head_x, "pole": pole_x, "feet": lambda f: feet_xy(f)[0]}

def place(img, W, H, anchor="head", pad=2):
    """Put a frame into a W x H cell with its lowest row on the cell's bottom row. anchor: "head" (head centred),
    "feet", "pole" (that point centred), "center" (box centred), "left"/"right" (feet against that edge, `pad` in:
    a kneeling or lying figure that must stay against the toilet or the pillow)."""
    cell = np.zeros((H, W, 4), np.uint8)
    f = crop_to_content(img)
    h, w = f.shape[:2]
    if anchor in _ANCHORS:
        x0 = int(round(W / 2 - _ANCHORS[anchor](f)))
    elif anchor == "left":
        al = f[..., 3] > 0
        foot = al[-max(1, h // 6):]
        x0 = pad - int(np.nonzero(foot.any(0))[0].min())
    elif anchor == "right":
        x0 = W - pad - w
    else:
        x0 = (W - w) // 2
    x0 = min(max(x0, 0), max(0, W - w))      # never push the figure out of the cell
    paste(cell, f, x0, H - h)
    return cell

def cells(frame_list, anchor="head", pad=2):
    """Place every frame in one shared cell size (just big enough for all, plus `pad` at the sides and top) with the
    same anchor. Returns (cells, W, H). Because each frame is centred on its anchor, the cell is sized to fit the
    widest reach on either side of it."""
    fs = [crop_to_content(f) for f in frame_list]
    if anchor in _ANCHORS:
        ax = [_ANCHORS[anchor](f) for f in fs]
        half = max(max(a, f.shape[1] - a) for a, f in zip(ax, fs))
        W = int(np.ceil(2 * half)) + 2 * pad
    else:
        W = max(f.shape[1] for f in fs) + 2 * pad
    H = max(f.shape[0] for f in fs) + pad
    return [place(f, W, H, anchor, pad) for f in fs], W, H

def align(frame_list, anchors, pad=2):
    """Line frames up on arbitrary points: anchors[i] = (x, y) in frame i that must land on the same spot in every
    cell (a hand on a grab bar, a head that must not move, a pole's foot). Returns (cells, W, H, (ax, ay)) where
    (ax, ay) is where the anchor sits in each cell."""
    left = max(x for x, _ in anchors)
    top = max(y for _, y in anchors)
    right = max(f.shape[1] - x for f, (x, _) in zip(frame_list, anchors))
    bottom = max(f.shape[0] - y for f, (_, y) in zip(frame_list, anchors))
    W, H = int(np.ceil(left + right)) + 2 * pad, int(np.ceil(top + bottom)) + 2 * pad
    out = []
    for f, (x, y) in zip(frame_list, anchors):
        c = np.zeros((H, W, 4), np.uint8)
        paste(c, f, int(round(pad + left - x)), int(round(pad + top - y)))
        out.append(c)
    return out, W, H, (pad + left, pad + top)

def place_at(frame_list, anchors, targets, scale, screen_h_ratio=0.75):
    """Draw each frame where it happens in the room inside one shared box, so the sprite object never moves
    (a climb: feet on the floor, then knees on the seat, then sitting). targets[i] is where anchors[i] must land in
    the game's 960x540 picture; the sprite is drawn at `scale`. Returns (sheet, W, H, position) with position the
    sprite's bottom-centre in the 960x720 adventure space (y / screen_h_ratio)."""
    tl = [(tx / scale - ax, ty / scale - ay) for (ax, ay), (tx, ty) in zip(anchors, targets)]
    x0 = min(x for x, _ in tl)
    y0 = min(y for _, y in tl)
    x1 = max(x + f.shape[1] for (x, _), f in zip(tl, frame_list))
    y1 = max(y + f.shape[0] for (_, y), f in zip(tl, frame_list))
    W, H = int(np.ceil(x1 - x0)) + 2, int(np.ceil(y1 - y0)) + 2
    sheet = np.zeros((H, W * len(frame_list), 4), np.uint8)
    for i, ((x, y), f) in enumerate(zip(tl, frame_list)):
        cell = sheet[:, i * W:(i + 1) * W]
        paste(cell, f, int(round(x - x0)), int(round(y - y0)))
    pos = ((x0 + W / 2) * scale, (y0 + H) * scale / screen_h_ratio)
    return sheet, W, H, pos

def paste(cell, f, x0, y0):
    """Alpha-paste f into cell IN PLACE with its top-left at (x0, y0), clipped to the cell (opaque pixels win)."""
    h, w = f.shape[:2]
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(cell.shape[1], x0 + w), min(cell.shape[0], y0 + h)
    if cx1 <= cx0 or cy1 <= cy0:
        return cell
    sub = f[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    on = sub[..., 3] > 0
    cell[cy0:cy1, cx0:cx1][on] = sub[on]
    return cell

# ── 6. sheets ────────────────────────────────────────────────────────────────────────────────────────────────────
def grid(rows):
    """Rows of equal-size cells into one sheet (rows = directions, columns = frames)."""
    return np.concatenate([np.concatenate(list(r), axis=1) for r in rows], axis=0)

def loop(cell_list, order):
    """Loops are columns: bake an idle or smoking loop as a sequence of columns ([0, 0, 0, 1, 0, 2, 2, 0]) played at
    1.5 to 2 fps, so held frames cost nothing and the engine just plays the row."""
    return np.concatenate([cell_list[i] for i in order], axis=1)

def save_sheet(cells, out, frame_rate=0, scale=None, anchor=None, file=None, **extra):
    """Save a sheet and its sidecar, so the generator never holds a number an art script measured.

    cells    equal-size RGBA cells: one row (a list of arrays) or rows of them (a list of lists: one row per
             direction or mouth shape).
    out      the sheet's path ("sprites/tilly_tug.png"); the sidecar is the same path with .json.
    frame_rate, scale, anchor (where the sprite stands in game units: [x, y], its bottom-centre) and extra keys
             (loop=False, order=[...]) are written as given; None is left out.
    file     the sheet's path inside the adventure (default "sprites/<out's name>").

    The sidecar is {file, frame_width, frame_height, columns, rows, frame_rate, scale?, anchor?, ...}; read it back
    with advkit.adventure.sheet(). The validator warns when a sprite block disagrees with its sidecar. Returns it."""
    import json, os
    rows = [list(r) for r in cells] if len(cells) and isinstance(cells[0], (list, tuple)) else [list(cells)]
    if not rows[0]:
        raise ValueError("save_sheet: no cells")
    h, w = np.asarray(rows[0][0]).shape[:2]
    for r in rows:
        if len(r) != len(rows[0]):
            raise ValueError(f"save_sheet: every row needs {len(rows[0])} cells, one has {len(r)}")
        for c in r:
            if np.asarray(c).shape[:2] != (h, w):
                sh = np.asarray(c).shape
                raise ValueError(f"save_sheet: every cell must be {w}x{h}, one is {sh[1]}x{sh[0]}")
    save(grid(rows), out)
    meta = {"file": file or f"sprites/{os.path.basename(out)}", "frame_width": int(w), "frame_height": int(h),
            "columns": len(rows[0]), "rows": len(rows), "frame_rate": frame_rate}
    if scale is not None:
        meta["scale"] = scale
    if anchor is not None:
        meta["anchor"] = [round(float(v), 1) for v in anchor]
    meta.update({k: v for k, v in extra.items() if v is not None})
    with open(os.path.splitext(out)[0] + ".json", "w") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")
    return meta

def steps(frame_list, n):
    """Spread frames over n steps (5 walk frames into a 6-step row, keeping the sheet's columns equal)."""
    return [frame_list[min(len(frame_list) - 1, int(i * len(frame_list) / n))] for i in range(n)]

# ── 7. colours ───────────────────────────────────────────────────────────────────────────────────────────────────
def palette(imgs, colours):
    """One palette for a whole character or prop (12 to 32 colours; median cut, no dither) built from every opaque
    pixel of `imgs`. Returns apply(img) that maps an RGBA image onto it, keeping alpha. Use one palette per
    character so his sheets never disagree on a colour."""
    flat = np.concatenate([np.asarray(i)[..., :3].reshape(-1, 3)[np.asarray(i)[..., 3].reshape(-1) > 0] for i in imgs])
    if len(flat) == 0:
        raise ValueError("palette(): no opaque pixels")
    side = int(np.ceil(np.sqrt(len(flat))))
    sample = np.zeros((side * side, 3), np.uint8)
    sample[:len(flat)] = flat
    sample[len(flat):] = flat[0]
    pal = Image.fromarray(sample.reshape(side, side, 3)).quantize(colors=colours, method=Image.Quantize.MEDIANCUT,
                                                                   dither=Image.Dither.NONE)

    def apply(img):
        img = np.asarray(img)
        q = np.asarray(Image.fromarray(img[..., :3].astype(np.uint8)).quantize(palette=pal, dither=Image.Dither.NONE)
                       .convert("RGB"))
        return np.dstack([q, img[..., 3]]).astype(np.uint8)
    apply.palette = pal
    return apply

def quantize(img, colours):
    """Quantize one RGBA image to its own `colours`-colour palette."""
    return palette([img], colours)(img)

def pixelate(rgb, low=(480, 270), out=(1920, 1080), colours=48, pal=None, allow_average=False):
    """Force a blocky look on a SMOOTH painting: box-filter down to `low` game pixels, reduce to `colours` (or onto an
    existing PIL palette `pal`), then blow up with hard square pixels to `out`. Returns an RGB array.

    NOT for pictures that are already pixel art (every Gemini "VGA pixel art" picture is): averaging mixes their
    cells and the game looks blurry (Blackmarsh's first version). Read those on their own grid with advkit.pixgrid.
    Refuses to run unless allow_average=True, so nobody reaches for it by mistake."""
    if not allow_average:
        raise ValueError("pixelate() averages; pixel-art pictures are read on their own grid with advkit.pixgrid "
                         "(grid_of + sample). Pass allow_average=True only for a smooth painting you want blocky.")
    img = Image.fromarray(np.asarray(rgb).clip(0, 255).astype(np.uint8)).convert("RGB").resize(low, Image.BOX)
    if pal is not None:
        img = img.quantize(palette=pal, dither=Image.Dither.NONE)
    else:
        img = img.quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    return np.asarray(img.convert("RGB").resize(out, Image.NEAREST))

def snap_to_grid(box, cell=5):
    """Snap a box (x0, y0, x1, y1) outward to whole game pixels of `cell` screen pixels, so a sprite cut from a
    pixelated room lines up with the room's pixel grid."""
    x0, y0, x1, y1 = box
    return (int(x0) // cell * cell, int(y0) // cell * cell, -(-int(np.ceil(x1)) // cell) * cell,
            -(-int(np.ceil(y1)) // cell) * cell)

def upscale(img, k):
    """Nearest-neighbour blow-up by an integer k (a prop in game pixels pasted onto a sprite cut in screen pixels)."""
    return np.repeat(np.repeat(np.asarray(img), k, 0), k, 1)

# ── 8. compositing ───────────────────────────────────────────────────────────────────────────────────────────────
def lattice(shape, spacing=7, offset=(0, 0)):
    """A diagonal chain-link mask of the given (h, w), for drawing a fence across a figure behind it."""
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    yy, xx = yy + offset[1], xx + offset[0]
    return ((xx + yy) % spacing == 0) | ((xx - yy) % spacing == 0)

def behind(cell, background, structure, mesh=None, mesh_color=(122, 131, 136)):
    """Put a figure BEHIND painted scenery without a mask edit: wherever the figure is opaque and `structure` is True
    (the gate's frame and rails, the bars, a table top), copy the painting's own pixels back over him; where `mesh`
    is True (lattice()), draw the mesh colour across him. cell (RGBA), background (RGB) and the masks are the same
    region of the room, in the same pixels. Returns a new RGBA cell holding only his visible pixels and the
    scenery that covers him."""
    out = np.asarray(cell).copy()
    him = out[..., 3] > 0
    bg = np.asarray(background)[..., :3]
    if mesh is not None:
        m = him & mesh & ~structure
        out[m, :3] = mesh_color
    s = him & structure
    out[s, :3] = bg[s]
    return out

def _rgb(src):
    """An RGB uint8 array from a path or an array."""
    if isinstance(src, str):
        return np.asarray(Image.open(src).convert("RGB"))
    return np.asarray(src)[..., :3].astype(np.uint8)


def align_edit(original, edit, keep_out=None, margin=20, features=6000, matches=800, reproj=3.0):
    """Line a generated edit up with the original painting. Image generators hand back the whole picture re-rendered:
    a little bigger or smaller, shifted by a few pixels, sometimes as a screenshot. This finds the homography from the
    parts that did NOT change (ORB features + RANSAC; `keep_out` = the edited box (x0, y0, x1, y1) in the original's
    pixels, grown by `margin`, is left out of the matching) and warps the edit onto the original's pixel grid.
    Both are RGB arrays or paths; returns the aligned edit as an RGB array the original's size. Needs OpenCV."""
    import cv2
    o, e = _rgb(original), _rgb(edit)
    H, W = o.shape[:2]
    m = np.full((H, W), 255, np.uint8)
    if keep_out:
        x0, y0, x1, y1 = keep_out
        m[max(0, y0 - margin):y1 + margin, max(0, x0 - margin):x1 + margin] = 0
    orb = cv2.ORB_create(features)
    ko, do = orb.detectAndCompute(cv2.cvtColor(np.ascontiguousarray(o), cv2.COLOR_RGB2GRAY), m)
    ke, de = orb.detectAndCompute(cv2.cvtColor(np.ascontiguousarray(e), cv2.COLOR_RGB2GRAY), None)
    mt = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda q: q.distance)[:matches]
    if len(mt) < 8:
        raise ValueError(f"align_edit: only {len(mt)} matching features; is this an edit of that painting?")
    hm, _ = cv2.findHomography(np.float32([ke[q.queryIdx].pt for q in mt]), np.float32([ko[q.trainIdx].pt for q in mt]),
                               cv2.RANSAC, reproj)
    return cv2.warpPerspective(np.ascontiguousarray(e), hm, (W, H), flags=cv2.INTER_LANCZOS4,
                               borderMode=cv2.BORDER_REPLICATE)


def feather_box(shape, box, px=6):
    """A float32 (h, w) weight: 1 inside `box` shrunk by `px`, falling off smoothly (a Gaussian of `px`) to 0 outside.
    `shape` is the picture's (h, w[, c]). Needs OpenCV."""
    import cv2
    x0, y0, x1, y1 = box
    m = np.zeros(shape[:2], np.float32)
    m[y0 + px:y1 - px, x0 + px:x1 - px] = 1
    return cv2.GaussianBlur(m, (0, 0), px) if px else m


def merge_edit(original, edit, box, align=False, feather=0, margin=20):
    """Take only `box` (x0, y0, x1, y1, in the original's pixels) from a mask edit and paste it into the original
    painting. Everything outside the box stays the original's paint, so the edit's soft re-rendering never spreads
    over the room. The edit is first lined up with the original: `align=True` matches the unchanged parts
    (align_edit: right for an edit that came back shifted, rescaled or as a screenshot), else it is just resized to
    the original's size (an edit already lined up, e.g. by align_edit() against another base, is used as it is).
    `feather` (px) blends the box's edge in softly instead of a hard seam.
    Both are RGB arrays or paths; returns an RGB array."""
    o = _rgb(original)
    if align:
        e = align_edit(o, edit, keep_out=box, margin=margin)
    else:
        e = _rgb(edit)
        if e.shape[:2] != o.shape[:2]:
            e = np.asarray(Image.fromarray(e).resize((o.shape[1], o.shape[0]), Image.LANCZOS))
    if feather:
        f = feather_box(o.shape, box, feather)[..., None]
        return (e * f + o * (1 - f)).astype(np.uint8)
    out = o.copy()
    x0, y0, x1, y1 = box
    out[y0:y1, x0:x1] = e[y0:y1, x0:x1]
    return out


def state_sprite(src, base, box, threshold=18, ramp=20, feather=3):
    """The thing an edit painted in or out, as a state sprite: the pixels of `src` that differ from `base` inside
    `box` (largest channel difference over `threshold`, soft over `ramp`), grown a little and softened, faded out
    toward the box's edge (`feather` px), trimmed. src/base: same-size RGB arrays (src is what the sprite shows: the
    original for a thing painted out, the merged edit for a thing painted in). Returns (rgba, (x0, y0, x1, y1)): the
    sprite and its box in the painting's pixels (its bottom centre is the sprite's anchor). Needs OpenCV."""
    import cv2
    x0, y0, x1, y1 = box
    s_, b_ = np.asarray(src)[..., :3], np.asarray(base)[..., :3]
    d = np.abs(s_.astype(float) - b_.astype(float)).max(2)[y0:y1, x0:x1]
    a = np.clip((d - threshold) / ramp, 0, 1).astype(np.float32)
    a = cv2.dilate(a, np.ones((5, 5), np.uint8))
    a = cv2.GaussianBlur(a, (0, 0), 1.2)
    a *= feather_box(s_.shape, box, feather)[y0:y1, x0:x1]
    ys, xs = np.where(a > 0.05)
    if not len(ys):
        raise ValueError("state_sprite: nothing changed inside the box")
    a0, a1, b0, b1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba_ = np.dstack([s_[y0:y1, x0:x1].astype(np.uint8), (a * 255).astype(np.uint8)])[a0:a1, b0:b1]
    return rgba_, (int(x0 + b0), int(y0 + a0), int(x0 + b1), int(y0 + a1))

def changed_only(base, edit, threshold=60, ignore=()):
    """An RGBA sprite of only what an edit changed: alpha 255 where |edit - base| summed over RGB exceeds
    `threshold`. `ignore` lists boxes (x0, y0, x1, y1) to leave out (something the generator added outside the
    mask). base and edit are same-size RGB arrays."""
    b = np.asarray(base).astype(int)[..., :3]
    e = np.asarray(edit).astype(int)[..., :3]
    changed = np.abs(e - b).sum(2) > threshold
    for x0, y0, x1, y1 in ignore:
        changed[y0:y1, x0:x1] = False
    return np.dstack([e, changed * 255]).astype(np.uint8)


# ── talking ──────────────────────────────────────────────────────────────────────────────────────────────────────

def talk_overlay(base_sheet, talk_sheet, frame_w, frame_h, columns, shapes, threshold=24, pad=2, out=None,
                 keep_nose=False):
    """Cut a full talking sheet (the base sheet repeated once per mouth shape: `shapes` rows of `columns` frames,
    row 0 closed to the last row wide open) down to the mouth patches, for a sprite's `talk_overlay`.

    For each column, every pixel whose RGBA differs from the base frame by more than `threshold` (largest channel)
    in any shape row is part of the mouth; the patch is the box around them, grown by `pad`. All patches share one
    size (the largest box, clamped to the frame), so the overlay sheet is `columns` x `shapes` patches. When every
    column's patch is the same picture, the sheet is a single column and the anchors are still one per base column.

    keep_nose: a talk sheet whose mouths were blended in from other drawings can repaint the nose above them (Tilly's:
    a slimmer nose on every open row, so the nose jumped with each syllable; the mouth audit, Dec 29 2026). Give the
    nose's height in rows: the first open row's changes in that many rows from the top of the changed area, their
    widest run of columns, is the nose box, and in it every open row keeps the base frame down to the first dark pixel
    of its own mouth (a lip's outline) in each column, blended over two rows.

    base_sheet, talk_sheet: RGBA arrays or paths (base is columns x 1 frames; talk is columns x shapes).
    Returns (overlay_rgba, spec): spec is the JSON for `talk_overlay` minus `file`:
    {frame_width, frame_height, shapes, columns, anchor: [[x, y] per base column]} (top-left of the patch in the
    base frame). With `out=path` it also saves the sheet there and puts the path in spec["file"].
    """
    def rgba_of(src):
        if isinstance(src, str):
            return np.asarray(Image.open(src).convert("RGBA"))
        a = np.asarray(src)
        return a if a.shape[2] == 4 else np.dstack([a, np.full(a.shape[:2], 255, a.dtype)])
    base = rgba_of(base_sheet).astype(np.int16)
    talk = rgba_of(talk_sheet).astype(np.int16)
    if base.shape[0] < frame_h or base.shape[1] < columns * frame_w:
        raise ValueError(f"base sheet {base.shape[1]}x{base.shape[0]} is smaller than {columns} frames of {frame_w}x{frame_h}")
    if talk.shape[0] < shapes * frame_h or talk.shape[1] < columns * frame_w:
        raise ValueError(f"talk sheet {talk.shape[1]}x{talk.shape[0]} is smaller than {columns}x{shapes} frames of {frame_w}x{frame_h}")

    def frame(sheet, c, r):
        return sheet[r * frame_h:(r + 1) * frame_h, c * frame_w:(c + 1) * frame_w]

    boxes = []
    for c in range(columns):
        b = frame(base, c, 0)
        diff = np.zeros((frame_h, frame_w), bool)
        for r in range(shapes):
            diff |= np.abs(frame(talk, c, r) - b).max(2) > threshold
        ys, xs = np.nonzero(diff)
        if len(xs) == 0:
            boxes.append(None)
            continue
        boxes.append((max(0, xs.min() - pad), max(0, ys.min() - pad),
                      min(frame_w, xs.max() + 1 + pad), min(frame_h, ys.max() + 1 + pad)))
    found = [b for b in boxes if b]
    if not found:
        raise ValueError("the talking sheet is the same as the base: no mouth found")
    pw = min(frame_w, max(b[2] - b[0] for b in found))
    ph = min(frame_h, max(b[3] - b[1] for b in found))
    anchors, patches = [], []
    for c, b in enumerate(boxes):
        if b is None:                                   # no change in this column: borrow a neighbour's spot
            b = next(x for x in boxes[c:] + boxes[:c][::-1] if x)
        cx, cy = (b[0] + b[2]) // 2, (b[1] + b[3]) // 2  # centre the shared size on this column's box, keep it inside
        x0 = int(min(max(0, cx - pw // 2), frame_w - pw))
        y0 = int(min(max(0, cy - ph // 2), frame_h - ph))
        anchors.append([x0, y0])
        rows = [frame(talk, c, r)[y0:y0 + ph, x0:x0 + pw].copy() for r in range(shapes)]
        if keep_nose and shapes > 1:
            _keep_nose(rows, frame(base, c, 0)[y0:y0 + ph, x0:x0 + pw], int(keep_nose), threshold)
        patches.append(rows)
    same = all(np.array_equal(np.stack(p), np.stack(patches[0])) for p in patches[1:])
    cols_out = 1 if same else columns
    sheet = np.zeros((shapes * ph, cols_out * pw, 4), np.uint8)
    for c in range(cols_out):
        for r in range(shapes):
            sheet[r * ph:(r + 1) * ph, c * pw:(c + 1) * pw] = patches[c][r]
    spec = {"frame_width": int(pw), "frame_height": int(ph), "shapes": int(shapes), "columns": int(cols_out),
            "anchor": anchors}
    if out:
        save(sheet, out)
        spec = {"file": out, **spec}
    return sheet, spec


def _keep_nose(rows, b0, nose_h, threshold):
    """talk_overlay(keep_nose=): the base frame's nose kept in each open row's patch, down to that row's lip."""
    d1 = np.abs(rows[1] - b0).max(2) > threshold
    ys = np.nonzero(d1.any(1))[0]
    if not len(ys):
        return
    top = int(ys[0])
    band = d1[top:top + nose_h].any(0)
    xs = np.nonzero(band)[0]
    runs, start = [], xs[0]                       # the widest run of columns, gaps of two or less closed
    for a, b in zip(xs, list(xs[1:]) + [None]):
        if b is None or b - a > 3:
            runs.append((start, a))
            start = b
    x0, x1 = max(runs, key=lambda r: r[1] - r[0])
    x0, x1 = max(0, x0 - 2), min(b0.shape[1], x1 + 3)
    y0, y1 = max(0, top - 2), min(b0.shape[0], top + nose_h + 2)
    import cv2
    n, lab, stats, _ = cv2.connectedComponentsWithStats((b0[..., :3].sum(2) < 330).astype(np.uint8), connectivity=8)
    smile = lab == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_WIDTH])) if n > 1 else np.zeros(b0.shape[:2], bool)
    smile = cv2.dilate(smile.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0          # with its soft edge
    for r in range(1, len(rows)):
        px = rows[r][..., :3]
        n, lab, stats, _ = cv2.connectedComponentsWithStats((px.sum(2) < 330).astype(np.uint8), connectivity=8)
        if n < 2:
            continue
        dark = lab == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))    # the mouth: its biggest dark shape, not a nostril
        dark |= px.min(2) > 215                                           # and its teeth, where the lip line breaks
        stops = []
        for x in range(x0, x1):
            col = np.nonzero(dark[y0:y1, x])[0]
            stops.append(y0 + int(col[0]) if len(col) else y1)
        for i, x in enumerate(range(x0, x1)):
            stop = min(stops[max(0, i - 1):i + 2])     # a thin spot in the lip line never lets the nose run into it
            for y in range(y0, stop):
                if smile[y, x]:                       # the base's own closed mouth is never kept over an open one
                    continue
                w = 1.0 if y < stop - 2 else (stop - y) / 3.0       # blend the last two rows into the lip
                rows[r][y, x] = np.round(w * b0[y, x] + (1 - w) * rows[r][y, x]).astype(rows[r].dtype)


def drawn_mouth_overlay(base_sheet, frame_w, frame_h, columns, mouths, width=3, shapes=4, colours=None, out=None,
                        lip_from=3):
    """Give a pixel-art person a talking mouth with no new pictures: a `talk_overlay` sheet drawn by code from one
    mouth point per column of their sheet, on the sheet's own pixel grid (never resampled).

    base_sheet  RGBA array or path: the person's sheet, `columns` frames of frame_w x frame_h in one row, in the
                game's pixels (a pixel-art game's sheets are: one sheet pixel is one game pixel).
    mouths      one (x, y) per column, in frame pixels: the middle of the closed mouth's line (the pixel row the
                mouth opens down from), or None for a column with no visible mouth (the face turned away: its
                patch is the base, so nothing changes).
    width       the open mouth's width in pixels (odd reads best: 3 on a face about 10 pixels wide).
    shapes      overlay rows: row 0 closed (the base pixels), then an opening 1, 2, ... pixels tall (default 4:
                closed, one, two, then three pixels).
    colours     (dark, shade): the open mouth's colour and its lower lip/tongue tone, as RGB. Default: picked from
                the sprite's own pixels around the mouth, the darkest opaque one and the next darker skin shadow,
                so it never brings a colour the sheet doesn't have.

    lip_from    the opening's height from which its bottom row is the shade, a lip (default 3). From three pixels
                wide its bottom corners are left as the face (rounded) and only its middle is the lip; a narrower
                mouth gets the whole bottom row: `width=2, lip_from=2` is a small mouth, dark over a lip.

    The open shapes are a `width`-wide block `k` pixels tall below the mouth line; from `lip_from` pixels tall its
    bottom row is the shade (a lip; a mouth three or more pixels wide keeps its bottom corners as the face). Every pixel is a
    whole sheet pixel. Returns (overlay_rgba, spec): spec is the JSON for `talk_overlay` minus `file` (one column
    when every column's patch is the same picture, else one per column; `anchor` one per column). With `out=path`
    it saves the sheet and puts the path in spec["file"]. Pair it with the object sprite's `speaker` (the names
    whose lines move it): `{**block, "talk_overlay": spec, "speaker": "tito"}`.
    """
    base = np.asarray(Image.open(base_sheet).convert("RGBA")) if isinstance(base_sheet, str) else np.asarray(base_sheet)
    if base.ndim != 3 or base.shape[2] != 4:
        raise ValueError("drawn_mouth_overlay: base_sheet must be RGBA")
    if base.shape[0] < frame_h or base.shape[1] < columns * frame_w:
        raise ValueError(f"base sheet {base.shape[1]}x{base.shape[0]} is smaller than {columns} frames of {frame_w}x{frame_h}")
    if len(mouths) != columns:
        raise ValueError(f"drawn_mouth_overlay: {len(mouths)} mouth points for {columns} columns")
    if shapes < 2:
        raise ValueError("drawn_mouth_overlay: shapes must be 2 or more (closed and one open)")
    width = max(1, int(width))
    pw, ph = width, shapes - 1          # the patch: the mouth's width, as tall as the widest opening

    def frame(c):
        return base[:frame_h, c * frame_w:(c + 1) * frame_w]

    def pick(c, x, y):
        """The darkest opaque colour near the mouth, and the darkest that is lighter than it by a clear step."""
        f = frame(c).astype(int)
        y0, y1, x0, x1 = max(0, y - 4), min(frame_h, y + 5), max(0, x - 5), min(frame_w, x + 6)
        near = f[y0:y1, x0:x1].reshape(-1, 4)
        near = near[near[:, 3] > 0][:, :3]
        if not len(near):
            raise ValueError(f"drawn_mouth_overlay: no opaque pixels near the mouth point {x, y} in column {c}")
        lum = near @ np.array([299, 587, 114])
        order = np.argsort(lum, kind="stable")
        dark = near[order[0]]
        lighter = [near[i] for i in order if lum[i] - lum[order[0]] > 30000]
        shade = lighter[0] if lighter else dark
        return tuple(int(v) for v in dark), tuple(int(v) for v in shade)

    anchors, patches = [], []
    for c, m in enumerate(mouths):
        if m is None:
            anchors.append(None)
            patches.append(None)
            continue
        x, y = int(m[0]), int(m[1])
        x0 = int(min(max(0, x - width // 2), frame_w - pw))
        y0 = int(min(max(0, y), frame_h - ph))
        anchors.append([x0, y0])
        dark, shade = colours if colours else pick(c, x, y)
        under = frame(c)[y0:y0 + ph, x0:x0 + pw].copy()
        rows = [under.copy()]
        for k in range(1, shapes):
            p = under.copy()
            p[:k, :, :3] = dark
            p[:k, :, 3] = 255
            if k >= lip_from and pw >= 3:
                p[k - 1, 0] = under[k - 1, 0]
                p[k - 1, pw - 1] = under[k - 1, pw - 1]
                p[k - 1, 1:pw - 1, :3] = shade
            elif k >= lip_from and k >= 2:
                p[k - 1, :, :3] = shade
            rows.append(p)
        patches.append(rows)
    shown = [i for i, p in enumerate(patches) if p is not None]
    if not shown:
        raise ValueError("drawn_mouth_overlay: no mouth point in any column")
    for c in range(columns):                            # a turned-away column: the base under a neighbour's spot
        if patches[c] is None:
            a = anchors[next(i for i in shown[::-1] if i < c)] if any(i < c for i in shown) else anchors[shown[0]]
            anchors[c] = list(a)
            under = frame(c)[a[1]:a[1] + ph, a[0]:a[0] + pw].copy()
            patches[c] = [under.copy() for _ in range(shapes)]
    same = all(np.array_equal(np.stack(p), np.stack(patches[0])) for p in patches[1:])
    cols_out = 1 if same else columns
    sheet = np.zeros((shapes * ph, cols_out * pw, 4), np.uint8)
    for c in range(cols_out):
        for r in range(shapes):
            sheet[r * ph:(r + 1) * ph, c * pw:(c + 1) * pw] = patches[c][r]
    spec = {"frame_width": int(pw), "frame_height": int(ph), "shapes": int(shapes), "columns": int(cols_out),
            "anchor": anchors}
    if out:
        save(sheet, out)
        spec = {"file": out, **spec}
    return sheet, spec


def _float_rgba(src):
    if isinstance(src, str):
        return np.asarray(Image.open(src).convert("RGBA")).astype(float)
    a = np.asarray(src)
    if a.ndim == 3 and a.shape[2] == 3:
        a = np.dstack([a, np.full(a.shape[:2], 255, a.dtype)])
    return a.astype(float)


def mouth_mask(shape, centre, radius, feather=0.35):
    """A soft ellipse (h, w, 1) of weights 0..1: 1 well inside the ellipse of `radius` (rx, ry) around `centre`
    (x, y), falling to 0 at its edge over the outer `feather` of it. The blend weight blend_mouths() uses."""
    h, w = shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = ((xx - centre[0]) / radius[0]) ** 2 + ((yy - centre[1]) / radius[1]) ** 2
    return np.clip((1.0 - d) / feather, 0, 1)[..., None]


def face_box(mouth, radius=(42, 24)):
    """The default face template for blend_mouths(): the eyes and nose band above the mouth, without the mouth
    (x0, y0, x1, y1): 5 mouth-heights wide, from 3.1 to 0.6 mouth-heights above it."""
    mx, my = mouth
    ry = radius[1]
    return (int(round(mx - 2.5 * ry)), int(round(my - 3.125 * ry)), int(round(mx + 2.5 * ry)),
            int(round(my - 0.625 * ry)))


def _gray(a):
    import cv2
    return cv2.cvtColor(np.asarray(a)[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)


def _paste_shifted(A, shape, dx, dy):
    """A (h, w, c) on a zero canvas of `shape`, its top-left at (dx, dy) (clipped)."""
    H, W = shape[:2]
    canvas = np.zeros((H, W, A.shape[2]))
    h, w = A.shape[:2]
    x0, y0 = max(0, dx), max(0, dy)
    x1, y1 = min(W, dx + w), min(H, dy + h)
    if x1 > x0 and y1 > y0:
        canvas[y0:y1, x0:x1] = A[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    return canvas


def blend_mouths(base, talk_frames, mouth, radius=(42, 24), offset=(2, 3), feather=0.35, box=None,
                 face_frac=0.45, scales=None, order=None):
    """A talking sheet's frames from one still frame: each talk frame's mouth, blended onto `base`.

    Generated talking frames never line up with the hero's idle frame (the head moves, the size drifts), and a
    talking sheet made of them makes the whole face swim while the hero speaks. This lines every talk frame's face
    up with the base face and copies only the mouth across, so only the mouth moves:

      1. the face template is the base's eyes and nose (`box`, x0, y0, x1, y1 in the base; default face_box(mouth,
         radius): the band above the mouth, the mouth left out so the open mouths still match);
      2. each talk frame is resized over `scales` (default 0.8 to 1.25 in 46 steps) and the template is searched for
         in its top `face_frac` (cv2.matchTemplate, normalised correlation); the best scale and place win;
      3. the frame, so scaled and shifted, is blended into the base inside a soft ellipse of `radius` (rx, ry)
         around `mouth` + `offset` (mouth_mask, `feather`).

    base: the idle frame (RGBA array or path; RGB gets alpha 255); talk_frames: the talking frames (arrays, PIL
    images or paths), any size and scale. `mouth` is the mouth's centre (x, y) in the base.
    order: the output columns, as indices into talk_frames with None for the base itself (e.g. [None, 3, 1, 2]:
    closed, oo, oh, ah, by how open the mouth is). Default: [None, 0, 1, ...].
    Returns (frames, matches): float RGBA arrays the size of base, one per `order` entry, and the (score, scale)
    of every talk frame's face match (a score under about 0.6 means the face wasn't found: check that frame)."""
    import cv2
    base = _float_rgba(base)
    talk = [_float_rgba(f) for f in talk_frames]
    x0, y0, x1, y1 = box or face_box(mouth, radius)
    tpl = _gray(base)[y0:y1, x0:x1]
    scales = np.linspace(0.8, 1.25, 46) if scales is None else scales
    weights = mouth_mask(base.shape, (mouth[0] + offset[0], mouth[1] + offset[1]), radius, feather)
    blended, matches = [], []
    for A in talk:
        best = None
        for s in scales:
            g = _gray(cv2.resize(A, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
            if g.shape[0] < tpl.shape[0] or g.shape[1] < tpl.shape[1]:
                continue
            m = cv2.matchTemplate(g[:int(g.shape[0] * face_frac)], tpl, cv2.TM_CCOEFF_NORMED)
            _, v, _, loc = cv2.minMaxLoc(m)
            if best is None or v > best[0]:
                best = (v, s, loc)
        if best is None:
            raise ValueError("blend_mouths: a talk frame is smaller than the face template at every scale")
        v, s, loc = best
        Ar = cv2.resize(A, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        canvas = _paste_shifted(Ar, base.shape, x0 - loc[0], y0 - loc[1])
        o = base.copy()
        o[..., :3] = canvas[..., :3] * weights + base[..., :3] * (1 - weights)
        blended.append(o)
        matches.append((float(v), float(s)))
    order = [None] + list(range(len(talk))) if order is None else order
    return [base if k is None else blended[k] for k in order], matches


def mouths_onto(sheet, columns, base, mouth_frames, mouth, radius=(42, 24), offset=(2, 3), feather=0.35, box=None,
                face_frac=0.45, scales=None):
    """Talking rows for another sheet of the same hero (sitting, kneeling, riding), from the mouths blend_mouths()
    lined up on `base`: the base face is found on the sheet's first frame (the base resized over `scales`, default
    0.75 to 1.3 in 56 steps, its face template searched for in the frame's top `face_frac`), then each mouth frame,
    resized and placed the same way, is blended into EVERY column inside the scaled ellipse. The sheet's frames must
    be lined up on the head (one placement fits all columns).

    sheet: the pose sheet (RGBA array or path), `columns` frames in one row. base, mouth, radius, offset, feather,
    box: as passed to blend_mouths(); mouth_frames: its non-base outputs (e.g. oo, oh, ah).
    Returns (rows, score, scale): float RGBA rows [the sheet itself, one row per mouth frame], ready to stack
    with np.concatenate(rows, 0) for a `sprite.talk` sheet (or to cut down with talk_overlay)."""
    import cv2
    sh = _float_rgba(sheet)
    SH, SW = sh.shape[0], sh.shape[1] // columns
    g0 = _gray(sh[:, :SW])
    gi = _gray(_float_rgba(base))
    x0, y0, x1, y1 = box or face_box(mouth, radius)
    scales = np.linspace(0.75, 1.3, 56) if scales is None else scales
    best = None
    for s in scales:
        I = cv2.resize(gi, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        tpl = I[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)]
        m = cv2.matchTemplate(g0[:int(SH * face_frac)], tpl, cv2.TM_CCOEFF_NORMED)
        _, v, _, loc = cv2.minMaxLoc(m)
        if best is None or v > best[0]:
            best = (v, s, loc)
    v, s, loc = best
    dx, dy = loc[0] - int(x0 * s), loc[1] - int(y0 * s)
    mx, my = mouth[0] * s + dx, mouth[1] * s + dy
    weights = mouth_mask((SH, SW), (mx + offset[0] * s, my + offset[1] * s), (radius[0] * s, radius[1] * s), feather)
    rows = [sh]
    for f in mouth_frames:
        canvas = _paste_shifted(cv2.resize(_float_rgba(f), None, fx=s, fy=s, interpolation=cv2.INTER_AREA),
                                (SH, SW), dx, dy)
        row = sh.copy()
        for c in range(columns):
            cell = row[:, c * SW:(c + 1) * SW]
            cell[..., :3] = canvas[..., :3] * weights + cell[..., :3] * (1 - weights)
        rows.append(row)
    return rows, float(v), float(s)


# ── idle life: small loops that keep a still room alive ─────────────────────────────────────────────────────────
#
# A room with nothing moving between actions reads as a picture (the validator warns under 2 moving things). These
# make the usual fixes in one call each, from the painting itself (pulse, flicker) or drawn one pixel at a time
# (drip, motes), so nothing new has to be painted. Work in the PAINTING's own pixels: a painterly 1920x1080 file as
# is, a pixel-art room on its game grid (advkit.pixgrid, or arr[k//2::k, k//2::k] for a clean k-times upscale).
# Each returns a list of RGBA frames; idle_sheet() saves them as one row and gives the sprite block and position.
# Flat colours stay flat (every pixel of one colour is scaled by the same factor), so pixel art stays pixel art.

def _box_crop(painting, box):
    p = load_rgb(painting) if isinstance(painting, str) else np.asarray(painting)[..., :3]
    x0, y0, x1, y1 = [int(v) for v in box]
    return p[y0:y1, x0:x1].astype(float)


def _light_mask(crop, mask, threshold):
    if mask is not None:
        return np.asarray(mask, bool)
    lum = crop @ np.array([0.299, 0.587, 0.114])
    if threshold is None:                                    # the brighter half of the box's range of light
        lo, hi = np.percentile(lum, 5), np.percentile(lum, 99.5)
        threshold = (lo + hi) / 2 if hi > lo else -1
    return lum >= threshold


def _relit(crop, on, factor, tint):
    f = np.zeros(crop.shape[:2] + (4,), np.uint8)
    rgb = crop * factor
    if tint is not None and factor > 1:                     # brightening leans toward the light's colour
        t = np.array(tint[:3], float)
        rgb = rgb + (factor - 1) * (t - crop) * 0.5
    f[on, :3] = np.clip(np.round(rgb[on]), 0, 255).astype(np.uint8)
    f[on, 3] = 255
    return f


def pulse(painting, box, frames=8, amount=0.25, mask=None, threshold=None, tint=None):
    """A painted light breathing: the lit pixels inside `box` (x0, y0, x1, y1 in the painting's pixels) brighten and
    dim on a sine, `amount` either way (0.15-0.3 reads as alive, not as a fault). Frame 0 is the painting exactly,
    so the loop starts seamless. `mask` (bool, the box's size) picks the pixels; default: those brighter than halfway
    between the box's dark and its light (or luminance >= `threshold`). `tint` (RGB) pulls the bright beats toward the light's colour. A glowing panel,
    a furnace mouth, a monitor, embers."""
    crop = _box_crop(painting, box)
    on = _light_mask(crop, mask, threshold)
    return [_relit(crop, on, 1 + amount * np.sin(2 * np.pi * i / frames), tint) for i in range(frames)]


FLICKER = "mmnmmommommnonmmonqnmmo"      # the classic fluorescent-tube pattern: a = dark, m = as painted, z = double

def flicker(painting, box, pattern=FLICKER, amount=0.6, mask=None, threshold=None, tint=None):
    """A painted light that stutters: one frame per letter of `pattern` ('a' dark, 'm' as painted, 'z' twice as
    bright; FLICKER is a tired tube, "mmamammmmammamamaaamammma" a dying one), each step's deviation from 'm'
    scaled by `amount`. Same box, mask and tint as pulse(). Run it at frame_rate 8-10."""
    crop = _box_crop(painting, box)
    on = _light_mask(crop, mask, threshold)
    out = []
    for c in pattern.lower():
        raw = (ord(c) - ord("a")) / 12.0
        out.append(_relit(crop, on, 1 + amount * (raw - 1), tint))
    return out


def drip(height, frames=16, colour=(150, 170, 182), highlight=(215, 228, 235), width=9, swell=9, splash=2):
    """A drop swelling under a pipe joint, falling (faster and faster) and splashing: one-pixel art in a box
    `width` x `height` whose top-centre is the joint and bottom row the floor. `swell` frames of swelling,
    `splash` of splash, the rest falling. Sample `colour` from the wet floor or the pipe (room_colour) so it belongs."""
    def put(f, x, y, rgb):
        if 0 <= x < width and 0 <= y < height:
            f[y, x] = (*[int(v) for v in rgb[:3]], 255)
    fall = max(1, frames - swell - splash)
    cx = width // 2
    out = []
    for i in range(frames):
        f = np.zeros((height, width, 4), np.uint8)
        if i < swell:
            put(f, cx, 2, colour)
            if i >= swell // 3: put(f, cx, 3, colour)
            if i >= 2 * swell // 3: put(f, cx, 4, highlight)
        elif i < swell + fall:
            k = i - swell
            y = min(4 + int((k + 1) ** 2 * (height - 8) / fall ** 2), height - 3)
            put(f, cx, y, highlight); put(f, cx, y - 1, colour)
        else:
            k = i - swell - fall
            put(f, cx - 1 - k, height - 2 - k, highlight); put(f, cx + 1 + k, height - 2 - k, highlight)
            put(f, cx, height - 1, colour)
        out.append(f)
    return out


def motes(size, count=7, frames=16, colour=(255, 244, 214), alpha=150, seed=0, orbit=(3, 3), specks=None):
    """Dust turning in a shaft of light (or snow at a window, spores, embers: pick `colour`): `count` single-pixel
    specks in a box of `size` (w, h), each circling slowly on its own small orbit (up to `orbit` px) and winking out
    one frame in eight. Seeded, so a rebuild makes the same sheet. `specks` places them by hand instead: a list of
    (x, y, orbit_x, orbit_y, phase, twinkle offset 0-7) (Blackmarsh's cell dust)."""
    w, h = size
    if specks is None:
        rng = np.random.default_rng(seed)
        specks = [(rng.uniform(orbit[0], w - orbit[0]), rng.uniform(orbit[1], h - orbit[1]),
                   rng.integers(1, orbit[0] + 1), rng.integers(1, orbit[1] + 1), rng.uniform(0, 2 * np.pi),
                   rng.integers(0, 8)) for _ in range(count)]
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        t = 2 * math.pi * i / frames
        for x, y, rx, ry, ph, tw in specks:
            if (i + tw) % 8 == 0:
                continue
            px, py = int(round(x + rx * math.cos(t + ph))), int(round(y + ry * math.sin(t + ph)))
            if 0 <= px < w and 0 <= py < h:
                f[py, px] = (*colour[:3], alpha)
        out.append(f)
    return out


def _put(f, x, y, rgb, a=255):
    if 0 <= x < f.shape[1] and 0 <= y < f.shape[0]:
        f[y, x] = (*[int(v) for v in rgb[:3]], a)


def orbit(size, centre, radius, frames=12, body=(70, 64, 52), wing=(150, 140, 112), squash=0.8, wobble=2.0,
          wobble_turns=3):
    """A moth circling a lamp (or a fly, a spark): one body pixel on an ellipse of `radius` (rx, ry) round `centre`
    in a box of `size` (w, h), the vertical squashed by `squash` and wobbling `wobble` px `wobble_turns` times a lap;
    its two wing pixels beat up and out on alternate frames. Run it at frame_rate 8-10."""
    w, h = size
    cx, cy = centre
    rx, ry = radius
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        t = 2 * math.pi * i / frames
        x = int(round(cx + rx * math.cos(t)))
        y = int(round(cy + ry * math.sin(t) * squash + wobble * math.sin(wobble_turns * t)))
        _put(f, x, y, body)
        if i % 2:                                  # wings up: one pixel each side, a row above
            _put(f, x - 1, y - 1, wing); _put(f, x + 1, y - 1, wing)
        else:                                      # wings out
            _put(f, x - 1, y, wing); _put(f, x + 1, y, wing)
        out.append(f)
    return out


def steam(size, puffs, frames=12, colour=(255, 214, 168), alpha=150, bottom=8, top=24, radius=(3, 7), sway=6,
          min_alpha=20):
    """Puffs of steam (or smoke) rising from the floor of a box of `size` (w, h) and thinning out: `puffs` is a list
    of (x, phase 0-1); each rises from `bottom` px above the box's foot to `top` px below its head over one loop,
    growing from radius[0] to radius[0] + radius[1], swaying `sway` px and fading from `alpha`. Drawn dithered
    (every other pixel), so it stays pixel art over any background."""
    w, h = size
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        for px, ph in puffs:
            t = (i / frames + ph) % 1.0            # 0 at the floor, 1 gone at the top
            cy = int(h - bottom - t * (h - top))
            cx = int(px + sway * math.sin(2 * math.pi * (t + ph)))
            r = radius[0] + int(t * radius[1])
            a = int(alpha * (1 - t))
            if a < min_alpha:
                continue
            for dy in range(-r, r + 1):
                for dx in range(-r - 2, r + 3):
                    if (dx / (r + 2)) ** 2 + (dy / r) ** 2 <= 1 and (dx + dy + i) % 2 == 0:
                        _put(f, cx + dx, cy + dy, colour, a)
        out.append(f)
    return out


def glow(size, frames=8, colour=(255, 120, 40), centre=(0.5, 0.75), spread=(0.5, 0.6), base=40, swing=60, floor=8,
         dither=True):
    """A light breathing on the floor or a wall (a boiler's mouth, a fire, a screen): an ellipse in a box of `size`
    (w, h) centred at `centre` (fractions of the box) with half-axes `spread` (fractions of the box), its alpha
    (1 - distance) x (base + swing x a sine 0..1), pixels under `floor` alpha left out; `dither` draws every other
    pixel (pixel art)."""
    w, h = size
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        k = 0.5 + 0.5 * math.sin(2 * math.pi * i / frames)
        for y in range(h):
            for x in range(w):
                d = ((x - w * centre[0]) / (w * spread[0])) ** 2 + ((y - h * centre[1]) / (h * spread[1])) ** 2
                if d > 1 or (dither and (x + y) % 2):
                    continue
                a = int((1 - d) * (base + swing * k))
                if a > floor:
                    f[y, x] = (*colour[:3], a)
        out.append(f)
    return out


def passing_shadow(crop, lit, frames=24, walk=6, half_width=5, gaps=(1,), darken=0.35):
    """A lit strip from the painting (the line of light under a door, a window's edge) held steady, then something
    passing outside darkens it from left to right over the last `walk` frames: boots in a corridor. `crop` is the
    painting's pixels in the strip's box (h, w, 3), `lit` the bool mask of the lit pixels in it (only those are
    drawn). The shadow is 2 x `half_width` + 1 px wide, with the columns `gaps` px from its middle left lit (two
    boots, a little apart), and darkens to `darken` of the painted colour."""
    crop = np.asarray(crop)
    lit = np.asarray(lit, bool)
    h, w = lit.shape
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        f[lit, :3] = crop[lit]
        f[lit, 3] = 255
        if i >= frames - walk:
            k = i - (frames - walk)
            mid = int((k + 0.5) / walk * w)
            for dx in range(-half_width, half_width + 1):
                c = mid + dx
                if 0 <= c < w and abs(dx) not in gaps:
                    col = lit[:, c]
                    f[col, c, :3] = (crop[col, c] * darken).astype(np.uint8)
        out.append(f)
    return out


IDLE_KINDS = {"pulse": pulse, "flicker": flicker, "drip": drip, "motes": motes, "dust": motes, "orbit": orbit,
              "moth": orbit, "steam": steam, "smoke": steam, "glow": glow, "passing_shadow": passing_shadow,
              "footsteps_past": passing_shadow}


def idle_loop(kind, *args, **kw):
    """One idle-life loop by name, the frames of the function it names (same arguments): "pulse" or "flicker"
    (a painted light, from the painting), "drip", "motes"/"dust", "orbit"/"moth", "steam"/"smoke", "glow",
    "passing_shadow"/"footsteps_past". Save it with idle_sheet().

        frames = idle_loop("drip", 146)                                  # 9 x 146 px, 16 frames
        frames = idle_loop("moth", (50, 34), centre=(25, 17), radius=(21, 13))
    """
    try:
        fn = IDLE_KINDS[kind]
    except KeyError:
        raise ValueError(f"idle_loop: unknown kind {kind!r}; one of {sorted(IDLE_KINDS)}") from None
    return fn(*args, **kw)


def idle_sheet(frames, out, box, image_size, frame_rate=6, file=None, **kw):
    """Save idle-life frames as one row at `out` and return (sprite, (x, y)): the object `sprite` block (advkit.adventure
    .sprite fields: file, frame size, columns, frame_rate, scale = 960 / painting width, so one sheet pixel is one
    painting pixel) and the object position, the box's bottom-centre in the 960x720 space. `box` is where frame 0
    goes in the painting (x0, y0 [, x1, y1]); `image_size` the painting's (w, h) in the same pixels. kw goes into
    the block (e.g. pass_through=True, which an idle loop almost always wants)."""
    h, w = frames[0].shape[:2]
    save(np.concatenate(frames, 1), out)
    W, H = image_size
    x0, y0 = box[0], box[1]
    spr = {"file": file or out, "frame_width": int(w), "frame_height": int(h), "columns": len(frames), "rows": 1,
           "frame_rate": frame_rate, "scale": round(960 / W, 4)}
    spr.update(kw)
    return spr, (round((x0 + w / 2) * 960 / W, 1), round((y0 + h) * 720 / H, 1))


def decal(flat, quad, nearest=True):
    """Lay a flat, top-down picture on the floor: warp the RGBA array `flat` so its corners land on `quad`, the four
    floor points [far_left, far_right, near_right, near_left] in the painting's (or the stage's) pixels. Read the
    quad off the painting where the thing should lie (e.g. the tiles of a cage floor): the far edge is shorter and
    higher than the near edge, so the decal shrinks with distance exactly like the floor under it.

    Returns (rgba, (left, top)): the warped picture cropped to the quad's bounding box, and where its top-left corner
    goes. Place the object sprite with its bottom-centre at (left + w / 2, top + h), at scale 1 in the same pixels.
    nearest=True keeps pixel art hard-edged (no averaging); False smooths painterly decals."""
    from PIL import Image
    src = np.asarray(flat)
    h0, w0 = src.shape[:2]
    q = np.array(quad, float)
    left, top = np.floor(q.min(0)).astype(int)
    right, bottom = np.ceil(q.max(0)).astype(int)
    dst = q - [left, top]
    corners = np.array([[0, 0], [w0, 0], [w0, h0], [0, h0]], float)
    # PIL's PERSPECTIVE maps each output pixel (x, y) to the input: x' = (ax + by + c) / (gx + hy + 1), y' likewise
    A, b = [], []
    for (x, y), (u, v) in zip(dst, corners):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    coeffs = np.linalg.solve(np.array(A), np.array(b))
    img = Image.fromarray(src.astype(np.uint8), 'RGBA' if src.shape[2] == 4 else 'RGB').convert('RGBA')
    out = img.transform((int(right - left), int(bottom - top)), Image.PERSPECTIVE, tuple(coeffs),
                        Image.NEAREST if nearest else Image.BICUBIC)
    return np.asarray(out), (int(left), int(top))


# ── 12. run sheets ───────────────────────────────────────────────────────────────────────────────────────────────
def nose_xy(img, top=0.4, facing="right"):
    """(x, y) of a running animal's nose: the frontmost opaque column in the top `top` of the figure (the stretched
    frames' paws reach further, but lower down) and the row under its lowest pixel (the ground). head_x() is no use
    for a run: in the stretched frames the tail tip is as high as the ears, so the top rows' centre falls between."""
    al = img[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    band = al[ys[0]: ys[0] + max(1, int((ys[-1] - ys[0] + 1) * top))]
    xs = np.nonzero(band.any(0))[0]
    x = xs.max() + 1 if facing == "right" else xs.min()
    return float(x), float(ys[-1] + 1)


def run_sheet(raw, like, measure="head", order=None, anchor="nose", out=None, sidecar=None, file=None, count=None,
              min_px=3000, row_height=None, frame_rate=12, pad=2, trim=True, facing="right", key=None):
    """A creature running, from one generated sheet (figures on pure blue) to a game sheet that matches its still sprite.

    raw      the raw sheet: a path or an (h, w, 3) array. Figures are keyed (advkit.keying.screen_key, or key(rgb) ->
             (rgb, alpha 0..1)), cut out in reading order (frames(); count= checks how many, row_height= groups rows).
    like     how big: the still sprite of the same creature, so the run is drawn at the same sprite scale.
               measure="head": like = (still_px, raw_px), the head (ear tip to chin) measured on the still sheet and on
                 the raw run. A runner is lower and longer than a sitter, so match the head, not the height.
               measure="h": like = the still's height in pixels, or the still sprite's path (its content height); the
                 raw side is the median figure height.
               measure="k": like = the shrink factor itself.
    order    the loop: indices into the raw frames in reading order (default: as drawn). Alternate the gallop's shapes
             so no two neighbouring frames are alike.
    anchor   "nose" (nose_xy: the head at one x, the feet on one row, so the body doesn't lurch as it loops), "feet"
             (feet_xy), or a function frame -> (x, y).
    trim     drop the columns no frame uses (align() sizes the cell for the farthest reach either side of the anchor),
             so the sprite's bottom-centre is the middle of the runner.
    out, sidecar  where to write the sheet (one row, a column per frame) and its JSON: {file, frame_width,
             frame_height, columns, frame_rate, order}; file= is the sheet's path in the adventure ("sprites/x.png",
             default "sprites/<out's name>"). A generator reads the sidecar instead of copying the size by hand.

    Returns {"cells": [...], "frame_width", "frame_height", "columns", "frame_rate", "order", "scale", "sheet"}."""
    from . import keying
    rgb = np.asarray(Image.open(raw).convert("RGB")) if isinstance(raw, (str, bytes)) or hasattr(raw, "__fspath__") \
        else np.asarray(raw)
    rgb, alpha = (key or keying.screen_key)(rgb)
    figs = frames(rgb, alpha > 0.5, min_px=min_px, row_height=row_height)
    if count is not None and len(figs) != count:
        raise ValueError(f"run_sheet: expected {count} figures on the sheet, found {len(figs)}")
    if measure == "head":
        still_px, raw_px = like
        k = still_px / raw_px
    elif measure == "h":
        if isinstance(like, (int, float)):
            target = float(like)
        else:
            target = float(crop_to_content(load_rgba(like)).shape[0])
        k = target / float(np.median([crop_to_content(f).shape[0] for f in figs]))
    elif measure == "k":
        k = float(like)
    else:
        raise ValueError(f"run_sheet: measure must be 'head', 'h' or 'k', not {measure!r}")
    small = [shrink(f, k) for f in figs]
    order = list(range(len(small))) if order is None else list(order)
    ordered = [crop_to_content(small[i]) for i in order]
    pick = {"nose": lambda f: nose_xy(f, facing=facing), "feet": feet_xy}.get(anchor, anchor)
    if not callable(pick):
        raise ValueError(f"run_sheet: anchor must be 'nose', 'feet' or a function, not {anchor!r}")
    placed, W, H, _ = align(ordered, [pick(f) for f in ordered], pad=pad)
    if trim:
        used = np.nonzero(np.any([c[..., 3].any(0) for c in placed], axis=0))[0]
        x0, x1 = max(0, int(used.min()) - pad), min(W, int(used.max()) + 1 + pad)
        placed, W = [c[:, x0:x1] for c in placed], x1 - x0
    sheet = loop(placed, list(range(len(placed))))
    meta = {"frame_width": W, "frame_height": H, "columns": len(placed), "frame_rate": frame_rate, "order": order}
    if out:
        save(sheet, out)
        if sidecar:
            import json, os
            with open(sidecar, "w") as fh:
                json.dump({"file": file or f"sprites/{os.path.basename(out)}", **meta}, fh, indent=2)
                fh.write("\n")
    return {"cells": placed, **meta, "scale": k, "sheet": sheet}


# ── 13. a stand-in hero ──────────────────────────────────────────────────────────────────────────────────────────
STANDIN_COLOURS = {"skin": (226, 182, 142), "hair": (92, 62, 40), "tunic": (156, 74, 52), "tunic_far": (118, 54, 38),
                   "legs": (92, 80, 66), "legs_far": (64, 56, 46), "boots": (54, 38, 28), "outline": (28, 28, 32),
                   "eye": (30, 26, 30), "mouth": (110, 40, 44)}


def standin_hero(height=240, out_dir=None, columns=6, head_frac=0.2, stride_frac=0.25, lift_frac=0.05,
                 colours=None, prefix="hero"):
    """A plain hero drawn by code, so a new adventure walks, idles and talks before any art exists (the scaffold's
    tools/new-adventure.mjs --template showcase uses it). Three sheets on a transparent background, every frame
    `height` px tall with the soles on the bottom row and the body centred (the engine's bottom-centre anchor):

      idle  4 frames, facing the player: a slow breath, a blink on the last frame (frame_rate about 2)
      walk  `columns` frames in profile walking right, the standard cycle (advkit.refs.gait: strides on 0 and
            columns / 2, the near leg in front on 0; settle, pass between), so the engine's footsteps land on the
            planted frames; the planted foot moves back exactly stride_frac x height per half cycle
      talk  4 frames facing the player, the idle frame with four mouths: closed, oo, oh, ah (frame_rate 0: the
            voice drives them)

    With `out_dir`, writes <prefix>_idle.png, <prefix>_walk.png, <prefix>_talk.png and <prefix>.json (the sidecar a
    generator reads: frame size, columns, `stride_px`, `plants`). Returns that sidecar dict plus "sheets" (name ->
    RGBA array). Size it in the game with scale = desired_units / height; set frame_rate so the footfall
    walk_speed x (columns / 2) / frame_rate equals stride_px x scale. Needs Pillow."""
    from PIL import ImageDraw
    from .refs import gait, body_rise, _leg_points
    if columns < 4 or columns % 2:
        raise ValueError("standin_hero: columns must be even and at least 4")
    C = {**STANDIN_COLOURS, **(colours or {})}
    H = int(height)
    if H < 48:
        raise ValueError("standin_hero: height must be at least 48 px")
    W = int(round(H * 0.62)) // 2 * 2
    SS = 3                                              # drawn 3x and box-filtered down: soft, clean edges
    H0, w = H * SS, W * SS
    cx = w / 2
    stride = stride_frac * H0
    frames_ = gait(columns, stride, lift_frac * H0)
    # headroom for the body riding up over the standing leg: the figure is `h` tall, `T` below the frame's top
    T = math.ceil(max(body_rise(nx, nl, fx, fl, stride, H0, foot_frac=0.04)[0] for (nx, nl), (fx, fl), _ in frames_)) + SS
    h = H0 - T
    head_h = head_frac * h
    head_w = head_h * 0.78
    hip = T + 0.53 * h
    sole = H0 - 1
    ol = max(1, round(h / 160))

    def canvas():
        im = Image.new("RGBA", (w, H0), (0, 0, 0, 0))
        return im, ImageDraw.Draw(im)

    def shrink_(im):
        return np.asarray(im.resize((W, H), Image.BOX))

    def box(d, xy, fill, r=None):
        x0, y0, x1, y1 = xy
        if r:
            d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill, outline=C["outline"], width=ol)
        else:
            d.rectangle([x0, y0, x1, y1], fill=fill, outline=C["outline"], width=ol)

    def front(breath=0, eyes="open", mouth="closed"):
        im, d = canvas()
        top = T + breath * 0.004 * h                    # the body drops a hair on the out-breath
        lw, lgap = 0.075 * h, 0.012 * h
        for sx in (-1, 1):                              # legs and boots
            x0 = cx + (lgap if sx > 0 else -lgap - lw)
            box(d, (x0, hip, x0 + lw, sole - 0.05 * h), C["legs"])
            bx = x0 - 0.01 * h if sx < 0 else x0
            box(d, (bx, sole - 0.055 * h, bx + lw + 0.01 * h, sole), C["boots"], r=0.012 * h)
        sh = head_h + 0.02 * h + top                    # shoulders
        for sx in (-1, 1):                              # arms
            ax = cx + sx * 0.125 * h
            box(d, (min(ax, ax + sx * 0.05 * h), sh + 0.01 * h, max(ax, ax + sx * 0.05 * h), 0.56 * h + top),
                C["tunic_far"], r=0.02 * h)
            d.ellipse([ax + sx * 0.025 * h - 0.028 * h, 0.55 * h + top, ax + sx * 0.025 * h + 0.028 * h,
                       0.6 * h + top], fill=C["skin"], outline=C["outline"], width=ol)
        box(d, (cx - 0.12 * h, sh, cx + 0.12 * h, hip + 0.05 * h), C["tunic"], r=0.04 * h)
        d.line([(cx - 0.12 * h, hip), (cx + 0.12 * h, hip)], fill=C["legs_far"], width=max(1, round(0.012 * h)))
        hx0, hy0 = cx - head_w / 2, top + 0.005 * h
        d.rectangle([cx - 0.03 * h, hy0 + head_h * 0.9, cx + 0.03 * h, sh + 0.005 * h], fill=C["skin"])
        d.ellipse([hx0, hy0, hx0 + head_w, hy0 + head_h], fill=C["skin"], outline=C["outline"], width=ol)
        d.chord([hx0, hy0, hx0 + head_w, hy0 + head_h * 0.75], 180, 360, fill=C["hair"])
        ey = hy0 + head_h * 0.52
        for sx in (-1, 1):
            ex = cx + sx * head_w * 0.2
            if eyes == "open":
                d.ellipse([ex - 0.012 * h, ey - 0.016 * h, ex + 0.012 * h, ey + 0.016 * h], fill=C["eye"])
            else:
                d.line([(ex - 0.014 * h, ey), (ex + 0.014 * h, ey)], fill=C["eye"], width=max(1, round(0.008 * h)))
        my = hy0 + head_h * 0.78
        mw = {"closed": 0.04, "oo": 0.018, "oh": 0.026, "ah": 0.036}[mouth] * h
        mh = {"closed": 0.0, "oo": 0.02, "oh": 0.03, "ah": 0.042}[mouth] * h
        if mouth == "closed":
            d.line([(cx - mw / 2, my), (cx + mw / 2, my)], fill=C["mouth"], width=max(1, round(0.008 * h)))
        else:
            d.ellipse([cx - mw / 2, my - mh / 2, cx + mw / 2, my + mh / 2], fill=C["mouth"])
        return shrink_(im)

    def side(frame):
        (nx, nl), (fx, fl), _ = frame
        im, d = canvas()
        rise, hip_y, seg = body_rise(nx, nl, fx, fl, stride, h, foot_frac=0.04)
        hip_y += T                                      # the figure's top is T below the frame's
        bx = cx - 0.01 * h
        leg_w = max(2, round(0.07 * h))
        foot_l, foot_h = 0.1 * h, 0.04 * h

        def leg(x, lift, col, boot):
            ax, ay = bx + x, sole - foot_h - lift
            p = _leg_points((bx, hip_y), (ax, ay), seg)
            d.line(list(p), fill=C["outline"], width=leg_w + 2 * ol, joint="curve")
            d.line(list(p), fill=col, width=leg_w, joint="curve")
            d.rounded_rectangle([ax - foot_l * 0.35, ay - 0.01 * h, ax + foot_l * 0.75, ay + foot_h], radius=0.012 * h,
                                fill=boot, outline=C["outline"], width=ol)

        def arm(swing, col):
            sx, sy = bx, T + head_h + 0.06 * h - rise
            ang = math.radians(swing)
            ex, ey = sx + math.sin(ang) * 0.27 * h, sy + math.cos(ang) * 0.27 * h
            d.line([(sx, sy), (ex, ey)], fill=C["outline"], width=round(0.05 * h) + 2 * ol)
            d.line([(sx, sy), (ex, ey)], fill=col, width=round(0.05 * h))
            d.ellipse([ex - 0.026 * h, ey - 0.026 * h, ex + 0.026 * h, ey + 0.026 * h], fill=C["skin"],
                      outline=C["outline"], width=ol)

        swing = 24 * (nx / (stride / 2))                # the arms swing against the legs
        arm(swing, C["tunic_far"])                      # far arm (forward when the near leg is forward)
        leg(fx, fl, C["legs_far"], C["boots"])
        sh = T + head_h + 0.02 * h - rise
        box(d, (bx - 0.075 * h, sh, bx + 0.075 * h, hip_y + 0.05 * h), C["tunic"], r=0.035 * h)
        leg(nx, nl, C["legs"], C["boots"])
        hx0, hy0 = bx - head_w * 0.45, T + 0.005 * h - rise
        d.rectangle([bx - 0.025 * h, hy0 + head_h * 0.9, bx + 0.025 * h, sh + 0.005 * h], fill=C["skin"])
        d.ellipse([hx0, hy0, hx0 + head_w, hy0 + head_h], fill=C["skin"], outline=C["outline"], width=ol)
        d.chord([hx0 - 0.01 * h, hy0, hx0 + head_w, hy0 + head_h * 0.75], 160, 330, fill=C["hair"])
        ex, ey = hx0 + head_w * 0.75, hy0 + head_h * 0.52
        d.ellipse([ex - 0.011 * h, ey - 0.015 * h, ex + 0.011 * h, ey + 0.015 * h], fill=C["eye"])
        arm(-swing, C["tunic"])                         # near arm, in front of the body
        return shrink_(im)

    idle = [front(b, "closed" if i == 3 else "open") for i, b in enumerate((0, 1, 2, 1))]
    walk = [side(f) for f in frames_]
    talk = [front(0, "open", m) for m in ("closed", "oo", "oh", "ah")]
    sheets = {"idle": np.concatenate(idle, axis=1), "walk": np.concatenate(walk, axis=1),
              "talk": np.concatenate(talk, axis=1)}
    meta = {"frame_width": W, "frame_height": H, "columns": {"idle": len(idle), "walk": columns, "talk": len(talk)},
            "stride_px": round(stride_frac * H, 2), "plants": [0, columns // 2], "head_frac": head_frac,
            "files": {k: f"{prefix}_{k}.png" for k in sheets}, "standin": True}
    if out_dir:
        import json
        import os
        os.makedirs(out_dir, exist_ok=True)
        for k, sh in sheets.items():
            save(sh, os.path.join(out_dir, meta["files"][k]))
        with open(os.path.join(out_dir, f"{prefix}.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)
            f.write("\n")
    return {**meta, "sheets": sheets}
