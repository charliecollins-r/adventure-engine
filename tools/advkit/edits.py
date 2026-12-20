"""advkit.edits: merge a generated edit of a painting back into the original, taking ONLY the area meant to change.

Image editors (Nano Banana and the like) hand back the whole picture re-rendered: softer everywhere, often shifted or
rescaled by a few pixels, sometimes as a game screenshot with interface text, sometimes only a crop. Installing that as
it is costs the painting its sharpness (The Harvest's Stasis Hold once lost ~70% of it). The method:

    1. the builder paints the area to change #FF00FF on a copy of the painting (a "magenta mask") and asks for the edit
    2. magenta(mask)                       the area, as a 0/1 uint8 array
    3. align(orig, edit, keep_outside(area))   a homography from the parts that did NOT change (ORB + RANSAC)
       warp(edit, H, orig)                 the edit on the original's pixel grid
    4. weight(area, also=changed_near(...))    what to take: the area grown a little, plus whatever clearly changed
                                           near it (a pedestal the model drew past the patch), feathered
    5. blend(orig, edit, weight)           every other pixel keeps the original's paint

merge(orig, edit, region, ...) does 3-5 in one call, with crop placement (`crop_origin`), a light sharpen of the
edited area and a residual check. Images are OpenCV-style uint8 arrays (BGR or RGB, as long as both match).
Needs OpenCV and NumPy. For a plain box instead of a mask, advkit.sprites.merge_edit does the simple case.

match_sharpness(edit, orig, box) sharpens an aligned edit until its detail matches the painting's where both show the
same paint (a ring around `box`; an unsharp mask, its amount searched on the edge energy): a state sprite cut from a soft edit (an open
chest, an open door) no longer reads as a pasted patch.

recolour_dot(img, centre, hue_range, hue) is the one edit made without a model: a small round painted button or gem
given another colour (its shading, rim and highlight kept), masked to the dot itself. Use it for a fact the painting
must match exactly (Tilly's lock panel: one button per colour, as the keypad shows); anything bigger is a re-prompt.

patch_fill(img, target, source) takes something out of a picture in code (a light beam, a sprite drawn into the
painting) on a pixel-art game's own grid: each hole pixel gets a whole pixel copied from a known patch of the same
picture (exemplar inpainting, the border first, each patch matched on the pixels already known around it), so the
clouds, waves and dither carry on with no ghost and no seam. Never rank-fill or blend a hole: the old shape's dither
survives as a ghost, and a copy shifted by a fixed offset leaves a box (Halfmoon Ledge's opening, round 10).

seam_report(img, hole) checks a hole filled in code (by patch_fill or anything else) the way a reviewer finds one at
200%: long straight seams (a vertical or horizontal run of the hole's rim, at least `min_run` pixels, where the
brightness steps across the rim and not, or far less, across the lines a few pixels either side of it), and
a box (the fill, row by row, lighter or darker than the ring of picture around it, or smoother: less pixel-to-pixel
contrast). It returns a list of findings, empty when the fill is clean. Check every filled hole's rim, not only its
inside: Halfmoon Ledge's ship hole was filled from a source that left out the dark cloud bands, so it came back a
lighter, smoother box with a straight seam on its right edge, and two fix passes that looked only inside it missed it.
It also looks inside the hole for residue: a dark or light scrap floating in flat paint (Halfmoon's win card kept one
by the turned schooner's mast after the rim check passed, round 12). Fill with the old sprite out of the picture the
fill reads: anything left where the sprite was is matched against and copied on.
"""
import cv2
import numpy as np

__all__ = ["match_sharpness", "magenta", "keep_outside", "align", "warp", "changed_near", "weight", "blend", "merge", "region_from_mask",
           "recolour_dot", "patch_fill", "seam_report"]


def magenta(img):
    """1 where a mask picture is solid #FF00FF, as uint8 (works for BGR and RGB: red and blue are both high)."""
    return ((img[..., 2] > 230) & (img[..., 0] > 230) & (img[..., 1] < 30)).astype(np.uint8)


def keep_outside(region, margin=30):
    """255 where a pixel is more than `margin` px from the edited region (what alignment may match on), as uint8."""
    k = 2 * margin + 1
    return (cv2.dilate((region > 0).astype(np.uint8), np.ones((k, k), np.uint8)) == 0).astype(np.uint8) * 255


def align(orig, edit, keep, crop_origin=None, features=6000, matches=800, reproj=3.0, min_inliers=12):
    """The homography taking edit pixels to original pixels, matched only on the original's `keep` pixels (uint8 0/255).
    Returns (H, inliers, matches). With `crop_origin` (x, y) the edit is a crop placed there at about the same scale:
    matching looks only near it, and if it fails that placement is used as it is. Without one, a failed match raises
    ValueError (never install an edit that could not be lined up)."""
    H, W = orig.shape[:2]
    fallback = None
    if crop_origin is not None:
        ox, oy = crop_origin
        fallback = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1]], np.float64)
        win = np.zeros((H, W), np.uint8)
        h, w = edit.shape[:2]
        m = 40
        win[max(0, oy - m):min(H, oy + h + m), max(0, ox - m):min(W, ox + w + m)] = 255
        keep = cv2.bitwise_and(keep, win)
    orb = cv2.ORB_create(features)
    ko, do = orb.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), keep)
    ke, de = orb.detectAndCompute(cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY), None)
    if do is None or de is None or len(ko) < 8 or len(ke) < 8:
        if fallback is None:
            raise ValueError('not enough features to align the edit')
        return fallback, 0, 0
    ms = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda mm: mm.distance)[:matches]
    if len(ms) < 8:
        if fallback is None:
            raise ValueError('not enough matches to align the edit')
        return fallback, 0, len(ms)
    src = np.float32([ke[mm.queryIdx].pt for mm in ms]).reshape(-1, 1, 2)
    dst = np.float32([ko[mm.trainIdx].pt for mm in ms]).reshape(-1, 1, 2)
    Hm, inl = cv2.findHomography(src, dst, cv2.RANSAC, reproj)
    if Hm is None or int(inl.sum()) < min_inliers:
        if fallback is None:
            raise ValueError(f'could not align the edit ({0 if inl is None else int(inl.sum())} inliers)')
        return fallback, 0 if inl is None else int(inl.sum()), len(ms)
    return Hm, int(inl.sum()), len(ms)


def warp(edit, Hm, like):
    """The edit warped onto the pixel grid of `like` (the original), edges replicated."""
    H, W = like.shape[:2]
    return cv2.warpPerspective(edit, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def changed_near(orig, edit, box, threshold=70, open_px=0, close_px=15, grow_px=7):
    """What clearly changed inside `box` (x0, y0, x1, y1, original's pixels): summed |edit - orig| over `threshold`,
    specks opened away (`open_px`), gaps closed (`close_px`), grown by `grow_px`. A 0/1 uint8 mask the original's size.
    Use it for the part a model drew past the patch (a pedestal, a raised lid) without taking the whole box."""
    H, W = orig.shape[:2]
    x0, y0, x1, y1 = box
    diff = np.abs(edit.astype(int) - orig.astype(int)).sum(2)
    ch = np.zeros((H, W), np.uint8)
    ch[y0:y1, x0:x1] = (diff[y0:y1, x0:x1] > threshold).astype(np.uint8)
    if open_px:
        ch = cv2.morphologyEx(ch, cv2.MORPH_OPEN, np.ones((open_px, open_px), np.uint8))
    if close_px:
        ch = cv2.morphologyEx(ch, cv2.MORPH_CLOSE, np.ones((close_px, close_px), np.uint8))
    if grow_px:
        ch = cv2.dilate(ch, np.ones((grow_px, grow_px), np.uint8))
    return ch


def weight(region, also=None, grow_px=9, feather=3.0):
    """A float32 (h, w) blend weight: the region grown by `grow_px` (the model repaints a little past the edge), joined
    with `also` (e.g. changed_near()), feathered by a Gaussian of `feather` px."""
    take = cv2.dilate(region, np.ones((grow_px, grow_px), np.uint8)).astype(np.float32)
    if also is not None:
        take = np.maximum(take, also.astype(np.float32))
    return cv2.GaussianBlur(take, (0, 0), feather)


def blend(orig, edit, w):
    """edit where `w` is 1, the original where it is 0 (w: (h, w) or (h, w, 1) float), as uint8."""
    if w.ndim == 2:
        w = w[..., None]
    return (edit * w + orig * (1 - w)).clip(0, 255).astype(np.uint8)


def region_from_mask(mask_img, shape, crop_origin=None):
    """The edited region (0/1 uint8, the original's size) from a magenta mask picture: a full-size mask (resized with
    nearest neighbour if needed), or a crop's mask placed at `crop_origin`."""
    H, W = shape[:2]
    mg = magenta(mask_img)
    if crop_origin is not None and mg.shape != (H, W):
        region = np.zeros((H, W), np.uint8)
        ox, oy = crop_origin
        h, w = mg.shape
        region[oy:oy + h, ox:ox + w] = mg[:H - oy, :W - ox]
        return region
    return cv2.resize(mg, (W, H), interpolation=cv2.INTER_NEAREST) if mg.shape != (H, W) else mg


def merge(orig, edit, region, crop_origin=None, feather=3.0, grow=6, sharpen=0.0, rect=False):
    """Align the edit and blend it into orig over `region` ((h, w), 1 = edited). Returns (out, info) with info's
    inliers, matches, resid (mean difference just outside the region: small when the alignment is right) and
    homography. `grow` widens the region (px), `feather` softens its edge, `sharpen` (0.3-0.5) applies a light unsharp
    mask to the edited area only (an edit comes back softer than the painting), `rect` is for a box region (a soft
    box edge instead of a grown one). A full-size edit that is a game screenshot: interface text at the sides is never
    matched on. A crop (`crop_origin`): nothing outside the crop's own footprint comes from it."""
    H, W = orig.shape[:2]
    region = (region > 0).astype(np.uint8)
    keep = keep_outside(region)
    if crop_origin is None:
        keep[:, :int(0.06 * W)] = keep[:, int(0.94 * W):] = 0    # interface text in game screenshots
    Hm, inliers, n = align(orig, edit, keep, crop_origin)
    warped = warp(edit, Hm, orig)
    if sharpen > 0:
        blur = cv2.GaussianBlur(warped, (0, 0), 1.2)
        warped = cv2.addWeighted(warped, 1 + sharpen, blur, -sharpen, 0)
    if rect:
        m = cv2.GaussianBlur(region.astype(np.float32), (0, 0), feather)
        m = np.clip(m * 1.6, 0, 1)
    else:
        m = cv2.dilate(region, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)) if grow > 0 else region
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather) if feather > 0 else m.astype(np.float32)
    if crop_origin is not None:
        foot = cv2.warpPerspective(np.ones(edit.shape[:2], np.float32), Hm, (W, H), flags=cv2.INTER_NEAREST)
        m = m * cv2.erode(foot, np.ones((5, 5), np.uint8))
    out = blend(orig, warped, m)
    ring = (keep > 0) & (cv2.dilate(region, np.ones((121, 121), np.uint8)) > 0)
    if crop_origin is not None:
        ring &= foot > 0
    resid = float(np.abs(warped.astype(float) - orig.astype(float)).mean(axis=2)[ring].mean()) if ring.any() else -1.0
    return out, {'inliers': inliers, 'matches': n, 'resid': resid, 'homography': Hm}


def edge_energy(img, mask):
    """Mean absolute Laplacian of the picture's grey under `mask` (bool (h, w)): how much fine detail it has."""
    g = cv2.cvtColor(np.ascontiguousarray(img[..., :3]).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    return float(np.abs(cv2.Laplacian(g, cv2.CV_32F))[mask].mean())


def match_sharpness(edit, orig, box, ring=40, sigma=1.2, max_amount=4.0):
    """An edit sharpened to the painting's own detail. Image generators hand an edit back softer than the painting
    (Tilly's open chest and door read as pasted patches). The softness is measured where the two show the same paint:
    the `ring` px around `box` (x0, y0, x1, y1), which the edit left alone. An unsharp mask (Gaussian `sigma`) is
    searched whose amount makes the edit's edge energy there equal the original's (never more than `max_amount`; 0 when
    the edit is already as sharp), and applied to the whole edit, so the box gets the same correction. Both are
    same-size RGB arrays, the edit already aligned (align_edit, merge). Returns (sharpened edit, amount)."""
    H, W = orig.shape[:2]
    x0, y0, x1, y1 = box
    around = np.zeros((H, W), bool)
    around[max(0, y0 - ring):y1 + ring, max(0, x0 - ring):x1 + ring] = True
    around[y0:y1, x0:x1] = False
    want = edge_energy(orig, around)
    e = np.ascontiguousarray(edit[..., :3]).astype(np.float32)
    blur = cv2.GaussianBlur(e, (0, 0), sigma)
    sharp = lambda a: np.clip(e * (1 + a) - blur * a, 0, 255).astype(np.uint8)
    if edge_energy(e, around) >= want:
        return e.astype(np.uint8), 0.0
    lo, hi = 0.0, max_amount
    for _ in range(20):
        mid = (lo + hi) / 2
        if edge_energy(sharp(mid), around) < want:
            lo = mid
        else:
            hi = mid
    return sharp(hi), round(hi, 3)


def recolour_dot(img, centre, hue_range, hue, radius=10, sat=1.0, val=1.0, min_sat=110):
    """A round painted dot near `centre` (x, y) recoloured to `hue`, RGB uint8 in and out (OpenCV full-range hue,
    0-255: red 0, yellow ~42, green ~85, teal ~124, blue ~149, purple ~198, pink ~234). The dot is found as the
    pixels within `radius` whose hue is in `hue_range` (lo, hi) and saturation over `min_sat`; its centre is their
    mean. The weight is a soft disc of `radius` around that centre: its inside entirely (the highlight goes with it),
    its rim only where the paint is saturated and of the dot's hue, so the panel around it keeps every pixel.
    `sat` and `val` scale the dot's saturation and brightness. Returns (out, (x, y, n)): the centre found and how
    many pixels matched (0 raises: the dot is not where it was said to be)."""
    lo, hi = hue_range
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV_FULL).astype(np.float32)
    H, W = img.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    in_hue = (hsv[..., 0] >= lo) & (hsv[..., 0] <= hi)
    found = (np.hypot(xx - centre[0], yy - centre[1]) <= radius) & in_hue & (hsv[..., 1] > min_sat)
    n = int(found.sum())
    if n == 0:
        raise ValueError(f"no dot of hue {lo}-{hi} near {centre}")
    ys, xs = np.nonzero(found)
    x, y = float(xs.mean()), float(ys.mean())
    d = np.hypot(xx - x, yy - y)
    near_hue = (hsv[..., 0] >= lo - 10) & (hsv[..., 0] <= hi + 10)
    rim = np.clip((hsv[..., 1] - (min_sat - 25)) / 30, 0, 1) * near_hue
    w = np.clip((radius - d) / 2.0, 0, 1) * np.maximum(np.clip((radius - 3.5 - d) / 1.5, 0, 1), rim)
    out = hsv.copy()
    out[..., 0] = hue
    out[..., 1] = np.clip(hsv[..., 1] * sat, 0, 255)
    out[..., 2] = np.clip(hsv[..., 2] * val, 0, 255)
    new = cv2.cvtColor(out.astype(np.uint8), cv2.COLOR_HSV2RGB_FULL)
    return blend(img, new, w.astype(np.float32)), (round(x, 1), round(y, 1), n)


def patch_fill(img, target, source, half=3, row_window=8, same_row=None):
    """`img` (H, W, 3 uint8, one value per game pixel) with every `target` pixel (bool H x W) filled with a whole pixel
    copied from the picture itself: the hole pixel on its border with the most known neighbours first, its
    (2*half+1)-square patch matched (sum of squared differences on the known pixels) against every patch that lies
    wholly on known pixels inside `source` (bool H x W) within `row_window` rows of it (a sky's light changes with
    height; `same_row(y)` True holds a row to its own, for a horizon), and the hole pixels of the patch copied from
    the best. No pixel is averaged or resampled, so every colour is one the picture already has. Returns the new
    picture; `img` and `target` are left untouched. Deterministic. Raises when no source patch fits."""
    if img.ndim != 3 or target.shape != img.shape[:2] or source.shape != img.shape[:2]:
        raise ValueError("img must be H x W x 3 and target, source H x W")
    target = target.astype(bool).copy()
    H, W = target.shape
    p = 2 * half + 1
    kernel = np.ones((p, p), np.uint8)
    ok = cv2.erode((source & ~target).astype(np.uint8), kernel, borderType=cv2.BORDER_CONSTANT, borderValue=0)
    ok[:half] = ok[H - half:] = 0
    ok[:, :half] = ok[:, W - half:] = 0
    cy, cx = np.nonzero(ok)
    if not len(cy):
        raise ValueError("no source patch lies wholly on known source pixels")
    f = img.astype(np.float32)
    offs = np.arange(-half, half + 1)
    cand = f[cy[:, None, None] + offs[None, :, None], cx[:, None, None] + offs[None, None, :]]   # N x p x p x 3
    ones = np.ones((p, p), np.float32)
    while target.any():
        conf = cv2.filter2D((~target).astype(np.float32), -1, ones, borderType=cv2.BORDER_CONSTANT)
        border = target & cv2.dilate((~target).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        if not border.any():                                   # a hole with no known pixel at all around it
            border = target
        ys, xs = np.nonzero(border)
        i = int(np.argmax(conf[ys, xs]))                        # ties: the first in reading order
        ty = min(max(int(ys[i]), half), H - 1 - half)
        tx = min(max(int(xs[i]), half), W - 1 - half)
        sl = (slice(ty - half, ty + half + 1), slice(tx - half, tx + half + 1))
        known = (~target[sl]).astype(np.float32)[..., None]
        win = 0 if same_row is not None and same_row(ty) else row_window
        sel = np.nonzero(np.abs(cy - ty) <= win)[0]
        if not len(sel):
            sel = np.nonzero(np.abs(cy - ty) <= max(win, row_window) * 4)[0]
        if not len(sel):
            sel = np.arange(len(cy))
        d = (((cand[sel] - f[sl]) ** 2) * known).sum((1, 2, 3))
        best = cand[sel[int(np.argmin(d))]]
        hole = target[sl].copy()
        f[sl][hole] = best[hole]
        target[sl] = target[sl] & ~hole
    return f.astype(np.uint8)


def _band_steps(lum, band, axis):
    """d[y, x] = mean of the `band` pixels from x on minus the mean of the `band` pixels before x (axis 1: across a
    vertical line between columns x-1 and x); axis 0 the same across a horizontal line between rows. NaN where a band
    would leave the picture."""
    a = lum if axis == 1 else lum.T
    H, W = a.shape
    c = np.concatenate([np.zeros((H, 1)), np.cumsum(a, 1)], 1)
    d = np.full((H, W), np.nan)
    x = np.arange(band, W - band + 1)
    d[:, x] = ((c[:, x + band] - c[:, x]) - (c[:, x] - c[:, x - band])) / band
    return d if axis == 1 else d.T


def seam_report(img, hole, min_run=10, band=4, step=9.0, box_step=7.0, smooth_ratio=0.6, ring=8, ignore=None,
                residue_px=10, residue_flat=0.88, residue_step=12.0, residue_rows=6):
    """Findings for a hole filled in code. `img` is the filled picture (H x W x 3, one value per game pixel), `hole`
    the filled pixels (bool H x W), `ignore` pixels never read (a tower, a sprite drawn over it). Each finding is a dict:

      {"kind": "seam", "axis": "v"|"h", "at": x or y of the line, "from": .., "to": .. (the run along it),
       "step": inside minus outside}             a straight run of the hole's rim, `min_run`+ pixels long, where the
                                                 brightness steps across the rim by `step`+ and by twice what it
                                                 steps across the lines `2*band` pixels either side of it
      {"kind": "box", "step": ..}                the fill, row by row, `box_step`+ lighter or darker than the `ring`
                                                 pixels of picture around it on the same rows
      {"kind": "smooth", "ratio": ..}            the fill's pixel-to-pixel contrast under `smooth_ratio` of the ring's
      {"kind": "residue", "tone": "dark"|"light", "box": [x0, y0, x1, y1], "px": n, "step": blob minus round it}
                                                 a scrap left inside the fill: a connected blob of `residue_px`+ fill
                                                 pixels darker (lighter) than the ring's 2nd (98th) percentile on its
                                                 rows (`residue_rows` either way), floating in flat paint: at least
                                                 `residue_flat` of the pixels just round it within 4 of their median,
                                                 and the blob `residue_step`+ off that median. Cloud texture carried
                                                 on into a fill sits among more texture and is left alone; a dark
                                                 stroke alone in plain sky (Halfmoon's win card, round 12: the fill
                                                 matched patches against the old ship's rigging) is reported.

    Pure NumPy and deterministic; `img` and `hole` are left untouched."""
    if img.ndim != 3 or hole.shape != img.shape[:2]:
        raise ValueError("img must be H x W x 3 and hole H x W")
    hole = hole.astype(bool)
    H, W = hole.shape
    ign = np.zeros_like(hole) if ignore is None else ignore.astype(bool)
    lum = img.astype(np.float64).mean(2)
    found = []
    if not hole.any():
        return found
    for axis, name in ((1, "v"), (0, "h")):
        d = _band_steps(lum, band, axis)
        hl, dd, ig = (hole.T, d.T, ign.T) if axis == 1 else (hole, d, ign)   # [line, pos]: lines across the rim
        L, n = hl.shape
        # the rim: a line between two picture lines where the hole starts (+1: the hole after it) or ends (-1)
        edge = np.zeros((L, n), np.int8)
        edge[1:] = hl[1:].astype(np.int8) - hl[:-1].astype(np.int8)
        for line in range(band, L - band):
            for sgn in (1, -1):
                e = edge[line] == sgn
                pos = 0
                while pos < n:
                    if not e[pos]:
                        pos += 1
                        continue
                    end = pos
                    while end + 1 < n and e[end + 1]:
                        end += 1
                    if end - pos + 1 >= min_run:
                        rows = np.arange(pos, end + 1)
                        rows = rows[~ig[line, rows] & ~ig[line - 1, rows]]
                        if len(rows) >= min_run:
                            # inside minus outside across the rim, and the same across lines 2*band out and 2*band
                            # in: the picture's own texture steps about as much there; a seam steps only on the rim
                            at = lambda ln: np.nanmean(dd[ln, rows]) * sgn if 0 <= ln < L else 0.0
                            rim = at(line)
                            others = [abs(at(line - 2 * band * sgn)), abs(at(line + 2 * band * sgn))]
                            others = [o for o in others if not np.isnan(o)] or [0.0]
                            if not np.isnan(rim) and abs(rim) >= step and abs(rim) >= 2 * max(others):
                                found.append({"kind": "seam", "axis": name, "at": int(line), "from": int(rows[0]),
                                              "to": int(rows[-1]), "step": round(float(rim), 1)})
                    pos = end + 1
    # the box: the fill against the picture round it, row by row (a sky darkens with height, so rows are compared
    # with their own rows only)
    ringm = cv2.dilate(hole.astype(np.uint8), np.ones((2 * ring + 1,) * 2, np.uint8)).astype(bool) & ~hole & ~ign
    fillm = hole & ~ign
    diffs, weights = [], []
    for y in range(H):
        a, b = fillm[y], ringm[y]
        if a.sum() >= 4 and b.sum() >= 4:
            diffs.append(lum[y, a].mean() - lum[y, b].mean())
            weights.append(a.sum())
    if diffs:
        m = float(np.average(diffs, weights=weights))
        if abs(m) >= box_step:
            found.append({"kind": "box", "step": round(m, 1)})
    gx = np.abs(np.diff(lum, axis=1))
    pair_in = fillm[:, 1:] & fillm[:, :-1]
    pair_ring = ringm[:, 1:] & ringm[:, :-1]
    if pair_in.sum() >= 16 and pair_ring.sum() >= 16:
        ci, cr = gx[pair_in].mean(), gx[pair_ring].mean()
        if cr > 0 and ci / cr < smooth_ratio:
            found.append({"kind": "smooth", "ratio": round(float(ci / cr), 2)})
    found.extend(_residue(lum, fillm, ringm, ign, residue_px, residue_flat, residue_step, residue_rows))
    return found


def _residue(lum, fillm, ringm, ign, min_px, flat_share, min_step, rows):
    """seam_report's interior pass: blobs inside the fill beyond the ring's 2nd/98th percentile on their rows, kept
    when the paint just round them (3 pixels out, outside every candidate blob and the ignored pixels) is flat."""
    H = lum.shape[0]
    lo = np.full(H, -np.inf)
    hi = np.full(H, np.inf)
    for y in np.nonzero(fillm.any(1))[0]:
        a, b = max(0, y - rows), y + rows + 1
        v = lum[a:b][ringm[a:b]]
        if len(v) >= 16:
            lo[y], hi[y] = np.percentile(v, 2), np.percentile(v, 98)
    near = np.ones((7, 7), np.uint8)
    found = []
    for tone, beyond in (("dark", lum < lo[:, None]), ("light", lum > hi[:, None])):
        cand = (fillm & beyond).astype(np.uint8)
        n, lab, stats, _ = cv2.connectedComponentsWithStats(cand, connectivity=8)
        for i in range(1, n):
            x0, y0, w, h, px = (int(v) for v in stats[i])
            if px < min_px:
                continue
            blob = lab == i
            round_it = cv2.dilate(blob.astype(np.uint8), near).astype(bool) & ~cand.astype(bool) & ~ign
            v = lum[round_it]
            if len(v) < 8:
                continue
            med = float(np.median(v))
            flat = float((np.abs(v - med) <= 4).mean())
            stepv = float(np.median(lum[blob])) - med
            if flat >= flat_share and abs(stepv) >= min_step:
                found.append({"kind": "residue", "tone": tone, "box": [x0, y0, x0 + w, y0 + h], "px": px,
                              "step": round(stepv, 1)})
    return found
