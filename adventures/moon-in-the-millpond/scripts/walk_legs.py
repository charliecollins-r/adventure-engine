"""A side walk's far-leg half, made in code (Halfmoon Ledge's swap_legs, Dec 16 2026, made general, Dec 18 2026).

In a side view Gemini draws the leg in front as the near, lit leg, whatever the prompt says, so a drawn walk has only
its near-leg half: the near leg leads on both strides and the far leg only trails (a limp). Side-on, the far-leg half
has the SAME silhouette; only which leg is lit differs. So the second stride and the second pass are the drawn ones
with the legs' colours traded: each pixel of one leg takes the colour the other leg has at the same rank of
brightness, in a few flat bands (so a leg keeps its own light and shade, and only colours already in a frame are
used: a pixel-art frame stays on its grid). Cloth and footwear are traded separately.

    swap_legs(cell, kind='contact' | 'pass', cloth=<fn>, near=None | <fn> | 'auto', donor=None, ...) -> cell
    paint_leg(cell, 'front' | 'back', donor, 'front' | 'back', cloth=<fn>, ...) -> cell

`cell` is an RGBA uint8 array of one figure facing right; `cloth(rgb, alpha)` marks the legs' cloth (trousers,
stockings or bare skin). The legs are told apart by where they are (the gap between the feet, followed up from the
soles, then a straight line to the middle of the figure at `legs_from`, the crotch); with `near` (a colour test for
the lit leg's cloth, or 'auto' for the frame's own split of its legs' brightness) only the front leg's lit cloth and
the back leg's shaded cloth trade, or, where the legs overlap (a pass, or `by_colour='above_gap'` above the gap's
apex), they are told apart by colour alone (`smooth` takes a majority vote over a few pixels so they trade as shapes).
A contact frame trades the legs from `legs_from` down; a pass only below the knee unless `whole=True`. Footwear (the
band from `boots_from` down that is not cloth or outline-dark) trades where the feet stand apart; `feet_cloth=True`
lets cloth reach into that band (stockings to the shoe). `donor`: a frame of the same pose from the drawn half (the
near-leg stride for a stride) whose legs' colours are used, for a frame drawn lighter or darker than its row.
`paint_leg` recolours one leg as a donor frame's leg: for a sheet drawn with both legs lit alike (the Millpond's
strides), the far leg's colours from the one frame that shows them.
"""
import numpy as np

OUTLINE = (24, 20, 30)


def lum(px):
    px = px.astype(float)
    return px[..., 0] * 0.3 + px[..., 1] * 0.59 + px[..., 2] * 0.11


def _rows(a):
    ys = np.nonzero(a.any(1))[0]
    return int(ys[0]), int(ys[-1])


def leg_split(a, top, wedge=None):
    """{y: split_x} from `top` down: the middle of the gap between the feet, and above the gap's apex a straight line
    to the middle of the figure at `top` (or, with `wedge`, to that fraction of its width in from the front edge: for a
    one-piece suit, where the near thigh's front edge runs from the front of the hip down to the crotch); None when
    the legs never part."""
    H, W = a.shape
    y_end = _rows(a)[1]

    def gap_at(y, near_x=None):
        """The middle of the run of background between two runs of figure in row y: the widest (or,
        given near_x, the one whose span comes within 2 px of it; None: none)."""
        xs = np.nonzero(a[y])[0]
        if len(xs) < 2: return None
        row = a[y, xs[0]:xs[-1] + 1]
        holes, x = [], 0
        while x < len(row):
            if not row[x]:
                s0 = x
                while x < len(row) and not row[x]: x += 1
                holes.append((xs[0] + s0, xs[0] + x - 1))
            else:
                x += 1
        if not holes: return None
        if near_x is None:                          # the widest (a notch in a clog is narrow)
            h0, h1 = max(holes, key=lambda h: h[1] - h[0])
            return int(round((h0 + h1) / 2))
        near = [h for h in holes if h[0] - 2 <= near_x <= h[1] + 2]
        if not near: return None
        h0, h1 = min(near, key=lambda h: abs((h[0] + h[1]) / 2 - near_x))
        return int(round((h0 + h1) / 2))

    # the gap between the feet, followed up from the soles until the legs meet (an arm's gap higher up is never it)
    gx = None
    for y in range(y_end, y_end - max(3, (y_end - top) // 4), -1):
        gx = gap_at(y)
        if gx is not None: break
    if gx is None:
        return None, None
    split, gap_y = {}, y
    for yy in range(y, top, -1):
        g = gap_at(yy, gx)
        if g is None: break
        gx, gap_y = g, yy
        split[yy] = g
    gap_x = split[gap_y]
    for yy in range(y + 1, H):
        split[yy] = split[y]
    xs = np.nonzero(a[top])[0]
    top_x = (xs[0] + xs[-1]) / 2 if wedge is None else xs[-1] - wedge * (xs[-1] - xs[0])
    for y in range(top, gap_y):
        t = (y - top) / max(1, gap_y - top)
        split[y] = int(round(top_x + (gap_x - top_x) * t))
    return split, gap_y


def colour_map(rgb, src, dst, levels=5, drgb=None):
    """A palette map from `src`'s colours to `dst`'s: both are cut into `levels` bands of brightness (quantiles of their
    own pixels) and every pixel of src's band k takes one colour, the one in dst's band k nearest that band's median.
    A leg keeps its light and shade as a few flat bands (no speckle from near-identical colours), in colours the frame
    already has."""
    drgb = rgb if drgb is None else drgb
    L, Ld = lum(rgb), lum(drgb)
    se = np.quantile(L[src], np.linspace(0, 1, levels + 1)[1:-1])
    de = np.quantile(Ld[dst], np.linspace(0, 1, levels + 1)[1:-1])
    sl, dl = np.digitize(L, se), np.digitize(Ld, de)
    cols = []
    for k in range(levels):
        band = dst & (dl == k)
        if not band.any():
            cols.append(None); continue
        bc = drgb[band].astype(int)
        med = np.median(bc, 0)
        cols.append(bc[np.argmin(((bc - med) ** 2).sum(1))])
    return sl, cols


def calm(band, region):
    """Each pixel's band, the median of the bands around it in its region (3x3): a lone pixel a band off its
    neighbours (Gemini's noise) joins them, so a recoloured leg is a few clean patches."""
    out = band.copy()
    H, W = band.shape
    for y, x in zip(*np.nonzero(region)):
        y0, y1, x0, x1 = max(0, y - 1), min(H, y + 2), max(0, x - 1), min(W, x + 2)
        v = band[y0:y1, x0:x1][region[y0:y1, x0:x1]]
        out[y, x] = int(np.median(v))
    return out


def quantile_swap(rgb, f, b, levels=5, donor=None):
    """Pixels of `f` take `b`'s colours at the same brightness rank, and the other way round (palette maps). With
    `donor` (rgb, its f, its b), the colours come from that frame's legs instead (a frame drawn lighter or darker than
    the rest of its row takes the row's colours)."""
    out = rgb.copy()
    drgb, df, db = donor if donor is not None else (rgb, f, b)
    if f.sum() < 3 or b.sum() < 3 or df.sum() < 3 or db.sum() < 3:
        return out
    for src, dst in ((f, db), (b, df)):
        band, cols = colour_map(rgb, src, dst, levels, drgb)
        band = calm(band, src)
        ys, xs = np.nonzero(src)
        for y, x in zip(ys, xs):
            c = cols[band[y, x]]
            if c is not None: out[y, x] = c
    return out


def masks(cell, kind, cloth, near=None, legs_from=0.55, boots_from=0.88, whole=False, wedge=None, smooth=0,
          by_colour=False, feet_cloth=False):
    rgb = cell[..., :3].astype(int)
    a = cell[..., 3] > 0
    H, W = a.shape
    y0, y1 = _rows(a)
    top = int(y0 + (y1 - y0) * legs_from)
    boot_top = int(y0 + (y1 - y0) * boots_from)
    if kind == 'pass' and not whole:
        top = (top + boot_top) // 2                 # below the knee: the thighs overlap in a pass
    yy, xx = np.mgrid[0:H, 0:W]
    cl = cloth(rgb, a) & a & (yy >= top) & ((yy < boot_top) | feet_cloth)
    split, gap_y = leg_split(a, int(y0 + (y1 - y0) * legs_from), wedge)
    bt = a & (yy >= boot_top) & (lum(rgb) > 30) & ~cloth(rgb, a)
    if split is not None:
        sx = np.array([split.get(y, 0) for y in range(H)])[:, None]
        front, back = xx > sx, xx < sx
        feet_apart = gap_y is not None and gap_y < boot_top
    else:
        front = back = None
        feet_apart = False
    if near == 'auto':                              # lit vs shaded: the frame's own split of its legs' brightness (Otsu)
        L = lum(rgb)
        v = np.sort(L[cl])
        best, t = -1, v.mean() if len(v) else 0
        for c in np.unique(np.round(v)):
            lo, hi = v[v <= c], v[v > c]
            if len(lo) < 3 or len(hi) < 3: continue
            s = len(lo) * len(hi) * (lo.mean() - hi.mean()) ** 2
            if s > best: best, t = s, c
        near = lambda px, t=t: lum(px) > t
    nr = near(rgb) if near is not None else np.ones_like(a)
    if near is not None and smooth:
        # a leg's own shading runs into the other leg's colours (a lit leg's shaded edge, a shaded leg's highlight):
        # a majority vote over a few pixels keeps whole regions, so the legs trade as shapes, not as speckle
        from scipy import ndimage
        frac = ndimage.uniform_filter((nr & cl).astype(float), smooth) / np.maximum(1e-6, ndimage.uniform_filter(cl.astype(float), smooth))
        nr = frac > 0.5
    if split is not None:
        sx = np.array([split.get(y, 0) for y in range(H)])[:, None]
        front = front & (yy >= top) if kind == 'contact' else front
    if by_colour == 'above_gap' and split is not None and near is not None:
        # below the gap's apex the legs stand apart (told apart by where they are); above it they overlap, and there
        # the lit cloth is the near leg's (told apart by colour)
        below = yy >= gap_y
        cf = cl & ((below & front) | (~below & nr))
        cb = cl & ((below & back) | (~below & ~nr))
    elif split is None or (near is not None and (kind == 'pass' or by_colour)):
        if near is None:
            raise ValueError('the legs never part and no near= colour test was given')
        cf, cb = cl & nr, cl & ~nr                  # overlapping legs: told apart by colour alone
    elif near is not None:
        cf, cb = cl & front & nr, cl & back & ~nr   # the front leg's lit cloth and the back leg's shaded cloth trade;
                                                    # the front leg's own shadows and the back leg's own highlights stay
    else:
        cf, cb = cl & front, cl & back
    if feet_apart:
        bf, bb = bt & front, bt & back
    else:
        bf = bb = np.zeros_like(a)
    return dict(rgb=rgb, a=a, cf=cf, cb=cb, bf=bf, bb=bb, split=split, gap_y=gap_y, top=top)


def swap_legs(cell, kind='contact', cloth=None, near=None, legs_from=0.55, boots_from=0.88, whole=False,
              boots=True, seam=True, outline=OUTLINE, wedge=None, levels=5, smooth=0, donor=None, by_colour=False,
              feet_cloth=False):
    """`donor`: a frame of the same pose family (the near-leg stride for a stride, the near-leg pass for a pass) whose
    legs' colours are used, so the made frame matches the drawn half of the row."""
    m = masks(cell, kind, cloth, near, legs_from, boots_from, whole, wedge, smooth, by_colour, feet_cloth)
    rgb = m['rgb']
    d = masks(donor, kind, cloth, near, legs_from, boots_from, whole, wedge, smooth, by_colour, feet_cloth) if donor is not None else m
    res = quantile_swap(rgb, m['cf'], m['cb'], levels, (d['rgb'], d['cf'], d['cb']))
    if boots:
        res = quantile_swap(res, m['bf'], m['bb'], 3, (d['rgb'], d['bf'], d['bb']))
    if seam and kind == 'contact' and m['split'] is not None and by_colour is False:
        # the near leg is now the one behind: its front edge is drawn over the far leg, crotch to the gap's apex
        a = m['a']; cl = cloth(rgb, a) & a
        for y in range(m['top'] + 1, m['gap_y']):
            x = m['split'][y]
            if 0 < x < a.shape[1] and cl[y, x] and cl[y, x - 1]:
                res[y, x] = outline
    out = cell.copy()
    out[..., :3] = res.astype(np.uint8)
    return out


def leg_report(cell, cloth, legs_from=0.55, boots_from=0.88):
    """(front leg's mean cloth brightness, back leg's) in a frame whose feet stand apart: the lit one is the near leg."""
    m = masks(cell, 'contact', cloth, None, legs_from, boots_from)
    L = lum(m['rgb'])
    return round(float(L[m['cf']].mean()), 1), round(float(L[m['cb']].mean()), 1)


def paint_leg(cell, side, donor, donor_side, cloth, legs_from=0.55, boots_from=0.88, levels=4, boots=True):
    """One leg of `cell` ('front' or 'back') recoloured as `donor`'s leg on `donor_side` (cloth and footwear by
    brightness rank): for a sheet drawn with both legs lit alike, the far leg's colours from a frame where it is
    drawn shaded."""
    m = masks(cell, 'contact', cloth, None, legs_from, boots_from)
    d = masks(donor, 'contact', cloth, None, legs_from, boots_from)
    rgb = m['rgb'].copy()
    pairs = [('cf' if side == 'front' else 'cb', 'cf' if donor_side == 'front' else 'cb')]
    if boots:
        pairs.append(('bf' if side == 'front' else 'bb', 'bf' if donor_side == 'front' else 'bb'))
    for mine, theirs in pairs:
        src, dst = m[mine], d[theirs]
        if src.sum() < 2 or dst.sum() < 2:
            continue
        L, Ld = lum(m['rgb']), lum(d['rgb'])
        k = min(levels, int(src.sum()), int(dst.sum()))
        se = np.quantile(L[src], np.linspace(0, 1, k + 1)[1:-1])
        de = np.quantile(Ld[dst], np.linspace(0, 1, k + 1)[1:-1])
        sl, dl = np.digitize(L, se), np.digitize(Ld, de)
        sl = calm(sl, src)
        for b in range(k):
            band = dst & (dl == b)
            if not band.any(): continue
            bc = d['rgb'][band].astype(int); med = np.median(bc, 0)
            rgb[src & (sl == b)] = bc[np.argmin(((bc - med) ** 2).sum(1))]
    out = cell.copy()
    out[..., :3] = rgb.astype(np.uint8)
    return out


# ── toward and away rows made from her standing frame (Dec 20 2026, the owner: "redraw the walking on the postwoman") ─
# Gemini drew her front and back walk as three-quarter views that turn left and right from frame to frame, with the
# legs scissoring across the middle (a catwalk) and one away frame turned nearly side-on. A walk toward or away from
# us is the standing frame with whole-pixel edits (Follow the Water's round 12 method, made for a skirt): the back foot
# a little up as the other plants, the swing foot well up as it passes, the hips a row lower on each stride, and the
# hands swinging against the legs. Every pixel is one of the standing frame's own, so she looks exactly as she stands.

def leg_top(cell, frac=0.74):
    """The first row under the skirt: the top of the run of rows, followed up from the soles, where the figure is two
    pieces (the legs apart); `frac` of the height if they never part (the smallest sizes)."""
    a = cell[..., 3] > 0
    y0, y1 = _rows(a)
    top = None
    for y in range(y1, y0, -1):
        xs = np.nonzero(a[y])[0]
        if len(xs) and (np.diff(xs) > 1).any():
            top = y
        elif top is not None and y < y1 - 2:
            break
    lo = int(y0 + (y1 - y0) * 0.6)
    return top if top is not None and top > lo else int(y0 + (y1 - y0) * frac)


def raise_foot(cell, side, px, top):
    """The leg on screen `side` ('left' or 'right') `px` rows shorter from `top` (the hem) down: its shin and shoe move
    up, foreshortened as the knee comes forward, while the other shoe keeps the ground."""
    if px <= 0:
        return cell
    a = cell[..., 3] > 0
    H, W = a.shape
    xs = np.nonzero(a[top:].any(0))[0]
    mid = (xs[0] + xs[-1] + 1) / 2
    cols = np.arange(W) < mid if side == 'left' else np.arange(W) >= mid
    out = cell.copy()
    piece = cell[top + px:, cols]
    out[top:, cols] = 0
    out[top:H - px, cols] = piece
    return out


def hips(cell, dy, top):
    """The figure `dy` rows shorter (a skirt row above the hem removed, so head, jacket and skirt come down while the
    legs keep the ground): the low hips of a stride."""
    if dy <= 0:
        return cell
    y = max(1, top - 3)
    return np.concatenate([np.zeros_like(cell[:dy]), np.delete(cell, range(y - dy, y), axis=0)])


def swing(cell, side, dy, top):
    """The hand (and anything hanging beside the skirt: the bag) on screen `side` moved `dy` rows (down: swung toward
    the camera, up: away): the pixels outside the skirt's width, from the elbows to the hem."""
    if dy == 0:
        return cell
    a = cell[..., 3] > 0
    H, W = a.shape
    y0, _ = _rows(a)
    ys = int(top - (top - y0) * 0.12)                 # mid-skirt: its width is the body's
    xs = np.nonzero(a[ys])[0]
    t0, t1 = xs[0], xs[-1]
    cols = np.arange(W) < t0 if side == 'left' else np.arange(W) > t1
    band0, band1 = int(y0 + (top - y0) * 0.45), top
    out = cell.copy()
    band = cell[band0:band1, cols].copy()
    out[band0:band1, cols] = 0
    lo, hi = max(0, band0 + dy), min(H, band1 + dy)
    dst = out[lo:hi, cols]
    src = band[lo - (band0 + dy):hi - (band0 + dy)]
    keep = src[..., 3] > 0
    dst[keep] = src[keep]
    out[lo:hi, cols] = dst
    return out


def straight_walk(stand, toward=True):
    """Four frames (stride, pass, stride, pass; the strides on columns 0 and 2) walking toward (`toward`) or away from
    us, from one standing frame. The amounts follow her drawn height, so a small Dot steps a pixel and a big one a
    few."""
    a = stand[..., 3] > 0
    y0, y1 = _rows(a)
    H = y1 - y0 + 1
    top = leg_top(stand)
    back = max(1 if H >= 30 else 0, round(H * 0.022))   # the back shoe's heel up as the other plants
    up = max(1, round(H * 0.05))                       # the swing shoe passing
    low = 1 if H >= 20 else 0                          # the hips on a stride
    hand = max(1 if H >= 24 else 0, round(H * 0.022))
    sgn = 1 if toward else -1
    pad = np.zeros((up + 2, stand.shape[1], 4), np.uint8)
    s = np.concatenate([pad, stand])                   # headroom: nothing is cut when a piece moves
    top += up + 2

    def stride(lead):                                  # `lead`: the screen side of the planted (forward) leg
        other = 'right' if lead == 'left' else 'left'
        f = raise_foot(s, other, back, top)
        f = swing(swing(f, other, sgn * hand, top), lead, -sgn * hand, top)
        return hips(f, low, top)

    def passing(swinger):
        return raise_foot(s, swinger, up, top)

    return [stride('left'), passing('right'), stride('right'), passing('left')]
