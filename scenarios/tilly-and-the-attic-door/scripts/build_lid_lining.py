"""The chest lid with Grandpa's drawing gone, for after Tilly unpins it and takes it with her (no new art):
  sprites/lid_lining.png   the lid's starry blue planks where the paper and its five pins were, cut to that area
The lid's planks run sideways, so the hole is refilled row by row, with no tiles (tiles showed as squares):
  1. each row's plank colour is the median of that row's blue paint on the lid beside the paper (this carries the
     dark seams between the planks across), with the light matched to the painting at the hole's left and right;
  2. the brushwork is long sideways streaks: noise smeared along the planks, as strong as the lid's own texture;
  3. the hole takes in every painted star that the paper's edge cut through, so no half star is left at its border
     (below the paper, where the lid meets its rim, those spots are inpainted from the painting around them);
  4. whole stars, each cut from the lid along its own outline, are scattered over it at their own size, spaced like
     the rest of the lid and never closer than a star's width to the hole's edge.
The patch fades into the painting over its outer FADE px. It prints where build_scenario.py anchors it (bottom centre,
960x720 space) and its scale, from how the close-up is drawn (object-fit: cover, 960x540).
Run from the scenario folder: python3 scripts/build_lid_lining.py [preview.png] (Pillow, NumPy, OpenCV)."""
import sys
import cv2, numpy as np
from PIL import Image

im = np.asarray(Image.open('backgrounds/chest_closeup.webp').convert('RGB')).astype(np.float32)
H, W = im.shape[:2]
PX0, PX1, PY0, PY1 = 480, 950, 126, 448        # the paper and its pins, in painting pixels (fully covered)
LID = (246, 1186, 96, 470)                      # the lid's inner planks (x0, x1, y0, y1)
FADE = 10                                       # the patch reaches this far past the hole, fading out
MARGIN = 60                                     # the box the patch is drawn in reaches this far past the paper
X0, X1, Y0, Y1 = PX0 - MARGIN, PX1 + MARGIN, PY0 - MARGIN // 2, PY1 + MARGIN // 2
rng = np.random.default_rng(7)


def blue(px):
    """The lid's blue paint (anything else is a star, its outline, the teddy or the boat)."""
    return px[..., 2] > px[..., 0] + 25


# the hole: the paper, plus every painted star its edge cut through
paper = np.zeros((H, W), np.uint8); paper[PY0:PY1, PX0:PX1] = 1
starry = (~blue(im)).astype(np.uint8)
lidm = np.zeros((H, W), np.uint8); lidm[LID[2]:LID[3], LID[0]:LID[1]] = 1
n, lab, stats, _ = cv2.connectedComponentsWithStats(starry * lidm * (1 - paper))
ring = cv2.dilate(paper, np.ones((5, 5), np.uint8)) - paper
hole = paper.copy()
for i in range(1, n):
    x, y, w, h, a = stats[i]
    if a < 6000 and w < 100 and h < 100 and (ring * (lab == i)).any():
        hole |= cv2.dilate((lab == i).astype(np.uint8), np.ones((7, 7), np.uint8))
hole = hole[Y0:Y1, X0:X1]

# 1. the plank colour per row (blue paint only, from the lid outside the hole), then the light at both sides
outside = blue(im) & (lidm > 0) & (cv2.dilate(paper, np.ones((61, 61), np.uint8)) == 0)
base = np.zeros((H, 3), np.float32)
for y in range(H):
    ok = outside[y]
    base[y] = np.median(im[y][ok], axis=0) if ok.sum() > 10 else np.median(im[y], axis=0)
base = cv2.GaussianBlur(base.reshape(H, 1, 3), (1, 0), sigmaX=0.1, sigmaY=1.2).reshape(H, 3)
fill = np.repeat(base[Y0:Y1, None, :], X1 - X0, axis=1)


def band_colour(a, b):
    """Each row's lid colour in columns a..b (blue paint only), smoothed down the rows."""
    out = np.zeros((Y1 - Y0, 3), np.float32)
    for i, y in enumerate(range(Y0, Y1)):
        px = im[y, a:b]; ok = blue(px)
        out[i] = np.median(px[ok], axis=0) if ok.sum() > 4 else base[y]
    return cv2.GaussianBlur(out.reshape(-1, 1, 3), (1, 0), sigmaX=0.1, sigmaY=10).reshape(-1, 3)


have = cv2.GaussianBlur(base[Y0:Y1].reshape(-1, 1, 3), (1, 0), sigmaX=0.1, sigmaY=10).reshape(-1, 3)
left, right = band_colour(X0 - 40, X0), band_colour(X1, X1 + 40)
t = np.linspace(0, 1, X1 - X0)[None, :, None]
t = t * t * (3 - 2 * t)
fill += (left - have)[:, None, :] * (1 - t) + (right - have)[:, None, :] * t

# 2. sideways brush streaks, as strong as the lid's own (measured on its blue paint, minus the row colour)
ref = im[LID[2]:LID[3], 385:476]; refb = blue(ref)
dev = (ref - base[LID[2]:LID[3], None, :])[refb]
amp = float(np.clip(np.std(dev.mean(axis=1)), 3, 14))
noise = rng.normal(0, 1, (Y1 - Y0, X1 - X0)).astype(np.float32)
streak = cv2.GaussianBlur(noise, (0, 0), sigmaX=30, sigmaY=2.2)
streak *= 0.6 * amp / max(float(streak.std()), 1e-3)
blotch = cv2.GaussianBlur(rng.normal(0, 1, (Y1 - Y0, X1 - X0)).astype(np.float32), (0, 0), sigmaX=40, sigmaY=14)
streak += blotch * (0.5 * amp / max(float(blotch.std()), 1e-3))          # soft painterly patches
tint = np.array([0.8, 0.9, 1.0], np.float32)                 # brighter strokes are a little bluer, like the paint
fill += streak[..., None] * tint

# 3. whole stars from the lid, each with its own outline (big and small ones; none the paper's edge had cut)
# (the two in the lamp's shadow, top left and top right, are left out: they would read as dull brown stars)
SOURCES = [(954, 124, 61, 58), (387, 193, 59, 60), (1070, 229, 59, 59), (404, 364, 57, 59),
           (421, 135, 34, 33), (1044, 174, 34, 32), (268, 246, 33, 34)]
GOLD = np.array([192, 161, 80], np.float32)    # the lit stars' mean paint: every stamped star is evened to it
cut = []
for x, y, w, h in SOURCES:
    x0, y0, x1, y1 = x - 3, y - 3, x + w + 3, y + h + 3
    p = im[y0:y1, x0:x1]
    m = (~blue(p)).astype(np.uint8)
    k, lb, st, _ = cv2.connectedComponentsWithStats(m)
    big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    a = (lb == big).astype(np.uint8)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 0.6)[..., None]
    mean = p[a[..., 0] > 0.5].mean(axis=0)
    p = np.clip(p * (0.5 + 0.5 * GOLD / np.maximum(mean, 1)), 0, 255)
    cut.append((p, a, max(w, h)))

# a loose scatter like the lid's: about one star per 130x110 painting px, big and small mixed, kept off the edge
inside = cv2.erode(hole, np.ones((3, 3), np.uint8))
dist = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
placed = []
order = [0, 4, 1, 5, 2, 6, 3, 4, 0, 5, 1, 6, 2, 3]
for idx in order:
    p, a, size = cut[idx]
    h, w = a.shape[:2]
    for _ in range(400):
        cx = int(rng.integers(w // 2, X1 - X0 - w // 2)); cy = int(rng.integers(h // 2, Y1 - Y0 - h // 2))
        if dist[cy, cx] < size * 0.75:
            continue
        if any((cx - qx) ** 2 + (cy - qy) ** 2 < ((size + qs) * 1.25) ** 2 for qx, qy, qs in placed):
            continue
        placed.append((cx, cy, size))
        x, y = cx - w // 2, cy - h // 2
        fill[y:y + h, x:x + w] = p * a + fill[y:y + h, x:x + w] * (1 - a)
        break
fill = np.clip(fill, 0, 255)
# where the hole reaches past the paper (the cut stars), the painting's own neighbours fill it (inpainted), so the
# planks and the rim around them carry on unchanged
ext = (hole > 0) & (paper[Y0:Y1, X0:X1] == 0)
low = ext & (np.arange(Y1 - Y0)[:, None] + Y0 > PY1 - 6)
src = im[Y0:Y1, X0:X1].copy()
src[paper[Y0:Y1, X0:X1] > 0] = fill[paper[Y0:Y1, X0:X1] > 0]      # the new planks above, the painting's rim below
grow = cv2.dilate(low.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
gone = grow & (starry[Y0:Y1, X0:X1] > 0) | low                    # every gold pixel of those stars, outline included
inp = cv2.inpaint(np.clip(src, 0, 255).astype(np.uint8), gone.astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA)
fill[gone] = inp[gone]
hole[gone & ~(hole > 0)] = 1                                       # and the patch covers them all

# alpha: solid over the hole, fading over FADE px outside it; cut to the box the hole needs
d = cv2.distanceTransform((hole == 0).astype(np.uint8), cv2.DIST_L2, 5)
al = np.clip(1 - d / FADE, 0, 1) ** 1.5
ys, xs = np.nonzero(al > 0)
bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
rgba = np.dstack([fill, al * 255]).astype(np.uint8)[by0:by1, bx0:bx1]
Image.fromarray(rgba, 'RGBA').save('sprites/lid_lining.png')

# where it goes: the close-up is drawn with object-fit: cover on 960x540, centred
s = max(960 / W, 540 / H); ox = (960 - W * s) / 2; oy = (540 - H * s) / 2
cx = (X0 + (bx0 + bx1) / 2) * s + ox
bottom = (Y0 + by1) * s + oy
print('sprites/lid_lining.png', rgba.shape[1], 'x', rgba.shape[0], f'anchor ({cx:.1f}, {bottom / 0.75:.1f}) scale {s:.4f}',
      f'stars {len(placed)}')
if len(sys.argv) > 1:                            # the close-up with it in place, to look at
    prev = im.copy(); a3 = al[..., None]
    prev[Y0:Y1, X0:X1] = fill * a3 + prev[Y0:Y1, X0:X1] * (1 - a3)
    Image.fromarray(prev.astype(np.uint8)).save(sys.argv[1])
