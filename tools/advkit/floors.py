"""advkit.floors: walkable floors from a floor mask, the mask itself made by an agent or painted by the owner, and a
numeric check of a floor against it.

Eyeballing a floor is the step agents get wrong (Blackmarsh's first floors were too generous and the owner drew the
cell's himself). A mask is something a script can read exactly, and there are two ways to get one; both give the same
file, the room painting with its open floor pure magenta (#FF00FF), kept in backgrounds/floor_masks/<view>.png:

  1a. The agent, no human needed: floor_mask_from_painting(painting, seeds, exclude=..., out=mask_png) flood-fills
      the open floor from a few seed points (pixel art: on the picture's own grid, `grid=`), then you LOOK at the
      mask once and add `exclude` boxes for furniture of the floor's colour and the floor behind furniture.
  1b. The owner: a runbook step with the room painting attached: "Paint every bit of open floor where a person could
      stand pure magenta (#FF00FF). Change nothing else: same size, same framing, no other edits."
  2. walk_area_from_mask() turns it into walk_area {floor, blocked} in 960x720 units, at least `inset` units in from
     the painted edge (rule 16: 14 front and back; sideways about half the hero's stance), a few dozen points.
  3. `node tools/preview-hotspots.mjs <adventure> <view> --check --mask <png> --clean --ghosts` (or check_floor())
     proves it: exit 1 and the failing spots listed when the floor leaves the mask or loses a stand point; then
     look once at the ghosts picture.

    from advkit import floors
    m = floors.floor_mask_from_painting("backgrounds/cell.webp", [(480, 640), (400, 690)], grid=4,
                                        exclude=[[0, 400, 348, 320]], out="backgrounds/floor_masks/cell.png")
    view["walk_area"] = floors.walk_area_from_mask(m, inset=(40, 14))        # floor + blocked islands
    assert not floors.check_floor(view["walk_area"]["floor"], "backgrounds/floor_masks/cell.png", inset=10)

A mask may be the whole painting with the floor in magenta (anything near #FF00FF counts) or a black-and-white
mask (white = floor), at any size. It is scaled to the 960x720 space the way the engine draws a background (json_x =
img_x * 960 / W, json_y = img_y * 720 / H). Needs OpenCV (cv2), SciPy, NumPy and Pillow. Blackmarsh's
scripts/build_floors.py is the worked example (every room, a sidecar floors.json the generator reads).
"""
import numpy as np
from PIL import Image

__all__ = ["floor_mask", "floor_mask_from_painting", "save_floor_mask", "floor_from_mask", "walk_area_from_mask",
           "check_floor", "point_in"]


def floor_mask(path_or_array, tolerance=60):
    """The floor as a boolean (720, 960) array in 960x720 units: magenta pixels (r and b high, g low) of a painted
    mask, or white pixels of a black-and-white one."""
    if isinstance(path_or_array, np.ndarray):
        a = path_or_array
    else:
        a = np.asarray(Image.open(path_or_array).convert("RGB"))
    a = a.astype(int)
    if a.ndim == 2:
        m = a > 127
    else:
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        magenta = (r > 255 - tolerance) & (b > 255 - tolerance) & (g < tolerance + 40)
        if magenta.sum() > 0.005 * magenta.size:
            m = magenta
        else:
            m = (r > 200) & (g > 200) & (b > 200)
    im = Image.fromarray((m * 255).astype(np.uint8)).resize((960, 720), Image.NEAREST)
    return np.asarray(im) > 127


# ── The agent's mask: flood-fill the open floor from seed points ───────────────────────────────────────────────────
def _load_rgb(img):
    if isinstance(img, np.ndarray):
        return np.asarray(img)[..., :3].astype(np.uint8)
    return np.asarray(Image.open(img).convert("RGB"))


def _cell_index(n_px, step, origin, n_cells):
    """For each painting pixel along an axis, the grid cell it belongs to (cell k is centred on origin + k*step)."""
    k = np.round((np.arange(n_px) - origin) / step).astype(int)
    return np.clip(k, 0, n_cells - 1)


def _shapes(mask, shapes, W, H, value):
    """Draw boxes [x, y, w, h] and polygons [[x, y], ...] (960x720 units) into a work-resolution mask."""
    import cv2
    sx, sy = W / 960.0, H / 720.0
    for sh in shapes or ():
        if len(sh) == 4 and all(isinstance(v, (int, float, np.integer, np.floating)) for v in sh):
            x, y, w, h = sh
            x0, y0 = int(np.floor(x * sx)), int(np.floor(y * sy))
            x1, y1 = int(np.ceil((x + w) * sx)), int(np.ceil((y + h) * sy))
            mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = value
        else:
            pts = np.array([[round(px * sx), round(py * sy)] for px, py in sh], np.int32)
            tmp = np.zeros(mask.shape, np.uint8)
            cv2.fillPoly(tmp, [pts], 1)
            mask[tmp > 0] = value
    return mask


def _near(img, colours, tol):
    """Pixels of img (h, w, 3 float) within `tol` (RGB distance) of any of `colours`."""
    ref = np.unique(np.round(np.asarray(colours, np.float32)), axis=0)
    flat = img.reshape(-1, 3)
    best = np.full(flat.shape[0], np.inf, np.float32)
    for c in ref:
        best = np.minimum(best, ((flat - c) ** 2).sum(1))
    return (best <= tol * tol).reshape(img.shape[:2])


def floor_mask_from_painting(img, seeds, tolerance=28, grid=None, exclude=(), include=(), palette=(), smooth=3,
                             raw_tolerance=40, max_hole=2500, open_cells=1, out=None):
    """The open floor of a room painting as a boolean (720, 960) mask in 960x720 units, found without a human: a flood
    fill from `seeds` ([(x, y), ...] in 960x720 units, one in every differently lit patch of floor) over everything
    whose colour stays within `tolerance` of the floor's colours. Pass it to floor_from_mask()/walk_area_from_mask().

    - Pixel art: `grid` reads the painting on its own pixel grid first (pixgrid): "auto" finds it, a number is the cell
      size of a clean whole-number upscale (4 for a 480x270 room installed at 1920x1080), a tuple is pixgrid's
      (step_x, step_y, ox, oy). The fill then runs on game pixels, so it never follows smoothing between cells.
    - Dithering: colours are compared after a `smooth` x `smooth` box blur (in grid cells, or painting pixels with
      no grid), so a Bayer or checkerboard floor reads as one colour while a dark outline still stops the fill.
      `palette` adds colours that count as floor besides those sampled round the seeds (a puddle, a painted stripe).
    - `exclude`: boxes [x, y, w, h] or polygons [[x, y], ...] (960x720 units) that are never floor: furniture whose
      colour matches the floor (a steel bunk on grey concrete), and the floor BEHIND a piece of furniture (cover the
      furniture from its top down to its base: he must not stand where it should hide him). `include`: shapes that
      are always floor if the fill reaches them (a drain grate, a puddle, a rug he may stand on).
    - Holes smaller than `max_hole` square units (stains, cracks, a grate's shadow) are filled; leaks through a
      bridge `open_cells` wide are cut (the fill keeps only what is joined to a seed).
    - `out`: also write the mask as the painting with its floor pure magenta (#FF00FF), at the painting's size, the
      same file an owner would paint, so floor_mask(out) gives back exactly this mask and
      `preview-hotspots --check --mask out` can prove a floor against it.
    """
    import cv2
    from scipy import ndimage
    rgb = _load_rgb(img)
    H, W = rgb.shape[:2]
    if grid is not None and grid is not False:
        from . import pixgrid as P
        if isinstance(grid, str):
            g = P.grid_of(rgb)
        elif isinstance(grid, (int, float)):
            g = (float(grid), float(grid), (grid - 1) / 2.0, (grid - 1) / 2.0)
        else:
            g = tuple(float(v) for v in grid)
        work = P.sample(rgb, *g)
        kx = _cell_index(W, g[0], g[2], work.shape[1])
        ky = _cell_index(H, g[1], g[3], work.shape[0])
    else:
        work, kx, ky = rgb, np.arange(W), np.arange(H)
    h, w = work.shape[:2]
    lab = work.astype(np.float32)
    if smooth and smooth > 1:
        lab = cv2.blur(lab, (int(smooth), int(smooth)), borderType=cv2.BORDER_REFLECT)
    # the floor's colours: blurred colours round every seed, plus the palette
    refs, raws = [], []
    for sx_, sy_ in seeds:
        px, py = sx_ * W / 960.0, sy_ * H / 720.0
        cx, cy = int(kx[min(W - 1, max(0, int(px)))]), int(ky[min(H - 1, max(0, int(py)))])
        refs.append(lab[max(0, cy - 1):cy + 2, max(0, cx - 1):cx + 2].reshape(-1, 3))
        r = max(2, int(smooth or 1))
        raws.append(work[max(0, cy - r):cy + r + 1, max(0, cx - r):cx + r + 1].reshape(-1, 3).astype(np.float32))
    for c in palette or ():
        refs.append(np.array([c], np.float32))
    if not refs:
        raise ValueError("floor_mask_from_painting needs at least one seed on the floor")
    ok = _near(lab, np.concatenate(refs), tolerance)
    if raw_tolerance:
        # every game pixel itself must be a floor colour too: a dark outline, a wire or a rail stops the fill even
        # where the blur has smeared it into the floor (a chain-link fence over grey concrete)
        ok &= _near(work.astype(np.float32), np.concatenate(raws + [np.asarray(palette, np.float32).reshape(-1, 3)]),
                    raw_tolerance)
    _shapes(ok, include, w, h, True)
    _shapes(ok, exclude, w, h, False)
    if open_cells:
        k = 2 * int(open_cells) + 1
        ok = cv2.morphologyEx(ok.astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8)) > 0
    labels, _ = ndimage.label(ok)
    keep = set()
    for sx_, sy_ in seeds:
        px, py = sx_ * W / 960.0, sy_ * H / 720.0
        lab_id = labels[int(ky[min(H - 1, max(0, int(py)))]), int(kx[min(W - 1, max(0, int(px)))])]
        if lab_id:
            keep.add(int(lab_id))
    if not keep:
        raise ValueError("no seed lies on floor-coloured pixels (move the seeds, or raise the tolerance)")
    m = np.isin(labels, list(keep))
    # fill small holes (stains, specks) but not furniture the caller excluded
    holes = ndimage.binary_fill_holes(m) & ~m
    hl, n = ndimage.label(holes)
    if n:
        cell_area = (960.0 / w) * (720.0 / h)
        sizes = ndimage.sum(holes, hl, index=np.arange(1, n + 1)) * cell_area
        small = np.isin(hl, 1 + np.nonzero(sizes < max_hole)[0])
        excl = _shapes(np.zeros_like(m), exclude, w, h, True)
        m = m | (small & ~excl)
    full = m[ky][:, kx]                                    # back to the painting's pixels (whole cells for pixel art)
    if out:
        save_floor_mask(full, rgb, out)
    return np.asarray(Image.fromarray((full * 255).astype(np.uint8)).resize((960, 720), Image.NEAREST)) > 127


def save_floor_mask(mask, painting, path):
    """Write a floor mask the way an owner paints one: the painting with every floor pixel pure magenta (#FF00FF).
    `mask` is boolean at the painting's size or at 960x720 (then scaled to the painting with hard edges)."""
    rgb = _load_rgb(painting).copy()
    H, W = rgb.shape[:2]
    m = np.asarray(mask, bool)
    if m.shape != (H, W):
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.NEAREST)) > 127
    rgb[m] = (255, 0, 255)
    Image.fromarray(rgb).save(path)
    return path


def _kernel(inset):
    """A round (or, for an (x, y) pair, oval) brush `inset` units out from its centre."""
    import cv2
    ix, iy = (inset, inset) if np.isscalar(inset) else inset
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(ix)) + 1, 2 * int(round(iy)) + 1))


def _prepared(mask, inset, simplify):
    """The mask closed (pinholes), smoothed (pixel-art stair steps) and pulled in by `inset` plus half of `simplify`,
    so a polygon simplified by simplify/2 still stays at least `inset` inside the painted floor everywhere."""
    import cv2
    m = mask if isinstance(mask, np.ndarray) and mask.dtype == bool and mask.shape == (720, 960) else floor_mask(mask)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0) > 0.5).astype(np.uint8)
    ix, iy = (inset, inset) if np.isscalar(inset) else inset
    pad = simplify / 2.0
    if ix > 0 or iy > 0:
        m = cv2.erode(m, _kernel((max(0, ix) + pad, max(0, iy) + pad)))
    return m


def floor_from_mask(mask, inset=14, simplify=4.0, min_area=2000):
    """walk_area.floor ([[x, y], ...] in 960x720 units) traced round the largest painted floor area, at least `inset`
    units in from its edge everywhere, simplified to a few dozen points (no edge strays more than simplify/2 from the
    traced line). `inset` is a number, or (sideways, front-and-back) for a hero whose stance is wide: about half the
    width of his feet at his scale sideways, 14 front and back. Small specks (under `min_area` square units) are
    ignored. Raises ValueError when nothing is left."""
    return walk_area_from_mask(mask, inset, simplify, min_area, min_hole=float("inf"))["floor"]


def walk_area_from_mask(mask, inset=14, simplify=4.0, min_area=2000, min_hole=600):
    """{"floor": [...], "blocked": [[...], ...]}: the floor as floor_from_mask() traces it, plus every unpainted island
    inside it (a table standing in the middle of the room) as a `blocked` outline, grown by the same inset."""
    import cv2
    m = _prepared(mask, inset, simplify)
    contours, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError("no floor left in the mask (painted too thin, or the inset is too big)")
    outer = [i for i in range(len(contours)) if hier[0][i][3] < 0 and cv2.contourArea(contours[i]) >= min_area]
    if not outer:
        raise ValueError("no floor left in the mask (painted too thin, or the inset is too big)")
    best = max(outer, key=lambda i: cv2.contourArea(contours[i]))
    floor = [[int(x), int(y)] for x, y in cv2.approxPolyDP(contours[best], simplify / 2.0, True)[:, 0, :]]
    blocked = []
    for i in range(len(contours)):
        if hier[0][i][3] == best and cv2.contourArea(contours[i]) >= min_hole:
            # simplify outward (a hole traced a little big is safe), and keep it strictly inside the floor
            hole = cv2.approxPolyDP(contours[i], simplify / 2.0, True)[:, 0, :]
            cx, cy = hole.mean(0)
            grown = [[int(round(cx + (x - cx) * 1.04 + np.sign(x - cx))), int(round(cy + (y - cy) * 1.04 + np.sign(y - cy)))]
                     for x, y in hole]
            if all(point_in(x, y, floor) for x, y in grown):
                blocked.append(grown)
    return {"floor": floor, "blocked": blocked} if blocked else {"floor": floor}


def point_in(x, y, pts):
    """Even-odd point-in-polygon test (the floor outline)."""
    inside = False
    j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def check_floor(floor, mask, inset=10, step=6):
    """Where a floor leaves the painted floor: sample the outline every `step` units and the inside on a grid, and
    return the [x, y] points that are not at least `inset` units inside the mask's floor (empty = the floor is good).
    Use a slightly smaller inset than the one you traced with (simplification moves corners a few units)."""
    import cv2
    m = (mask if isinstance(mask, np.ndarray) and mask.dtype == bool and mask.shape == (720, 960)
         else floor_mask(mask)).astype(np.uint8)
    if (inset if np.isscalar(inset) else max(inset)) > 0:
        m = cv2.erode(m, _kernel(inset))
    bad = []
    n = len(floor)
    for i in range(n):
        (x0, y0), (x1, y1) = floor[i], floor[(i + 1) % n]
        steps = max(1, int(np.hypot(x1 - x0, y1 - y0) / step))
        for t in range(steps):
            x = x0 + (x1 - x0) * t / steps
            y = y0 + (y1 - y0) * t / steps
            xi, yi = min(959, max(0, int(round(x)))), min(719, max(0, int(round(y))))
            if not m[yi, xi]:
                bad.append([int(round(x)), int(round(y))])
    xs = [p[0] for p in floor]
    ys = [p[1] for p in floor]
    for y in range(int(min(ys)), int(max(ys)) + 1, step * 3):
        for x in range(int(min(xs)), int(max(xs)) + 1, step * 3):
            if point_in(x, y, floor) and not m[min(719, y), min(959, x)]:
                bad.append([x, y])
    return bad
