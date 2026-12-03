"""advkit.floors: walkable floors from a painted mask, and a numeric check of a floor against it.

Eyeballing a floor is the step agents get wrong (Isolation's first floors were too generous and the owner drew the
cell's himself). A mask is something a picture tool does well and a script can read exactly:

  1. Runbook step (one per room): attach the room painting and ask "Paint every bit of open floor where a person
     could stand pure magenta (#FF00FF). Change nothing else: same size, same framing, no other edits." Save it as
     backgrounds/edit_masks/<room>_floor.png (a working file: never shipped).
  2. floor_from_mask() turns it into walk_area.floor in 960x720 units, pulled `inset` units in from the painted edge
     (docs/WALKABLE_AREAS.md: about 14 screen px, more along walls), simplified to a few dozen points.
  3. check_floor() (or `node tools/preview-hotspots.mjs <scenario> <view> --check --mask <png>`) proves a floor
     stays on the painted floor; then look once at the --ghosts picture.

    from advkit import floors
    floor = floors.floor_from_mask("backgrounds/edit_masks/cell_floor.png", inset=14)
    view["walk_area"] = {"floor": floor}                   # or floors.walk_area_from_mask(...): floor + blocked islands
    assert not floors.check_floor(floor, "backgrounds/edit_masks/cell_floor.png", inset=10)

The mask may be the whole painting with the floor in magenta (anything near #FF00FF counts) or a black-and-white
mask (white = floor). It is scaled to the 960x720 space the way the engine draws a background (json_x = img_x *
960 / W, json_y = img_y * 720 / H). Needs OpenCV (cv2), NumPy and Pillow.
"""
import numpy as np
from PIL import Image

__all__ = ["floor_mask", "floor_from_mask", "walk_area_from_mask", "check_floor", "point_in"]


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


def floor_from_mask(mask, inset=14, simplify=4.0, min_area=2000):
    """walk_area.floor ([[x, y], ...] in 960x720 units) traced round the largest painted floor area, `inset` units in
    from its edge, simplified so no point is more than `simplify` units off the traced edge. Small specks (under
    `min_area` square units) are ignored. Raises ValueError when nothing is left."""
    import cv2
    m = mask if isinstance(mask, np.ndarray) and mask.dtype == bool and mask.shape == (720, 960) else floor_mask(mask)
    m = m.astype(np.uint8)
    # close pinholes the painter left, then pull the edge in by `inset` (a round brush: same distance every way)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    if inset > 0:
        k = 2 * int(round(inset)) + 1
        m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    contours = [c for c in contours if cv2.contourArea(c) >= min_area]
    if not contours:
        raise ValueError("no floor left in the mask (painted too thin, or the inset is too big)")
    c = max(contours, key=cv2.contourArea)
    poly = cv2.approxPolyDP(c, simplify, True)[:, 0, :]
    return [[int(x), int(y)] for x, y in poly]


def walk_area_from_mask(mask, inset=14, simplify=4.0, min_area=2000, min_hole=600):
    """{"floor": [...], "blocked": [[...], ...]}: the floor as floor_from_mask() traces it, plus every unpainted island
    inside it (a table standing in the middle of the room) as a `blocked` outline, grown by the same inset."""
    import cv2
    m = mask if isinstance(mask, np.ndarray) and mask.dtype == bool and mask.shape == (720, 960) else floor_mask(mask)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    if inset > 0:
        k = 2 * int(round(inset)) + 1
        m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    contours, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError("no floor left in the mask (painted too thin, or the inset is too big)")
    outer = [i for i in range(len(contours)) if hier[0][i][3] < 0 and cv2.contourArea(contours[i]) >= min_area]
    if not outer:
        raise ValueError("no floor left in the mask (painted too thin, or the inset is too big)")
    best = max(outer, key=lambda i: cv2.contourArea(contours[i]))
    floor = [[int(x), int(y)] for x, y in cv2.approxPolyDP(contours[best], simplify, True)[:, 0, :]]
    blocked = []
    for i in range(len(contours)):
        if hier[0][i][3] == best and cv2.contourArea(contours[i]) >= min_hole:
            # simplify outward (a hole traced a little big is safe), and keep it strictly inside the floor
            hole = cv2.approxPolyDP(contours[i], simplify, True)[:, 0, :]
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
    m = floor_mask(mask).astype(np.uint8)
    if inset > 0:
        k = 2 * int(round(inset)) + 1
        m = cv2.erode(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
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
