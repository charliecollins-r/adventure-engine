"""The chest lid with Grandpa's drawing gone, for after Tilly unpins it and takes it with her (no new art):
  sprites/lid_lining.png   the lid's starry blue planks where the paper and its five pins were, cut to that area
The lid's planks run sideways, so the hole is refilled row by row:
  1. each row's plank colour is the median of that row on the plain lid beside the paper (stars are a minority);
  2. the brush texture is the plain lid beside the paper with its stars taken out, tiled across (every other tile
     mirrored, so it doesn't repeat visibly);
  3. painted stars, cut from the lid itself, are stamped on in a loose scatter like the rest of the lid.
The patch covers the paper fully and fades into the painting over its outer 12 px. It prints where build_scenario.py
anchors it (bottom centre, 960x720 space) and its scale, from how the close-up is drawn (object-fit: cover, 960x540).
Run from the scenario folder: python3 scripts/build_lid_lining.py [preview.png] (Pillow, NumPy, OpenCV)."""
import sys
import cv2, numpy as np
from PIL import Image

im = np.asarray(Image.open('backgrounds/chest_closeup.webp').convert('RGB')).astype(np.float32)
H, W = im.shape[:2]
PX0, PX1, PY0, PY1 = 480, 950, 126, 448        # the paper and its pins, in painting pixels (fully covered)
FADE = 12                                       # the patch reaches this far past the paper, fading out
X0, X1, Y0, Y1 = PX0 - FADE, PX1 + FADE, PY0 - FADE, PY1 + FADE
CLEAN = [(385, 476), (954, 1024)]               # columns of plain lid beside the paper, clear of the teddy and boat
WIDE = [(246, 476), (954, 1186)]                # the whole lid beside the paper (the teddy and boat aren't blue)

def blue(px):
    """The lid's blue paint (anything else is a star, its outline, the teddy or the boat)."""
    return px[..., 2] > px[..., 0] + 25

def starry(px):
    return ~blue(px)

strip = np.concatenate([im[:, a:b] for a, b in CLEAN], axis=1)          # H x 161
star = starry(strip)
# 1. the plank colour per row: the median of the non-star pixels, smoothed a little down the rows
wide = np.concatenate([im[:, a:b] for a, b in WIDE], axis=1)
okw = blue(wide)
base = np.zeros((H, 3), np.float32)
for y in range(H):
    ok = okw[y]
    base[y] = np.median(wide[y][ok], axis=0) if ok.sum() > 10 else np.median(wide[y], axis=0)
base = cv2.GaussianBlur(base.reshape(H, 1, 3), (1, 0), sigmaX=0.1, sigmaY=1.5).reshape(H, 3)
# 2. texture: the strip minus its row colour, stars replaced by nothing, tiled with every other tile mirrored
tex = strip - base[:, None, :]
tex[star] = 0
hole = cv2.dilate(star.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
keep = (~hole).astype(np.float32)[..., None]
tex = np.clip(tex, -40, 40) * keep
# fill the holes the stars leave with the brushwork around them (normalised blur), so no flat star shapes show
soft = cv2.GaussianBlur(tex, (0, 0), 5) / np.maximum(cv2.GaussianBlur(keep[..., 0], (0, 0), 5)[..., None], 1e-3)
tex = tex * keep + soft * (1 - keep)
tiles, w = [], 0
while w < X1 - X0:
    t = tex if len(tiles) % 2 == 0 else tex[:, ::-1]
    tiles.append(t); w += t.shape[1]
tex = np.concatenate(tiles, axis=1)[:, :X1 - X0]
fill = base[Y0:Y1, None, :] + tex[Y0:Y1]

# the light: the lid is a little brighter toward the lamp in the middle; match the painting's left and right edges
def band_colour(a, b):
    """Each row's lid colour in columns a..b (blue paint only), smoothed down the rows."""
    out = np.zeros((Y1 - Y0, 3), np.float32)
    for i, y in enumerate(range(Y0, Y1)):
        px = im[y, a:b]; ok = blue(px)
        out[i] = np.median(px[ok], axis=0) if ok.sum() > 4 else base[y]
    return cv2.GaussianBlur(out.reshape(-1, 1, 3), (1, 0), sigmaX=0.1, sigmaY=8).reshape(-1, 3)
left, right = band_colour(X0 - 30, X0), band_colour(X1, X1 + 30)
have = cv2.GaussianBlur(base[Y0:Y1].reshape(-1, 1, 3), (1, 0), sigmaX=0.1, sigmaY=8).reshape(-1, 3)
t = np.linspace(0, 1, X1 - X0)[None, :, None]
corr = (left - have)[:, None, :] * (1 - t) + (right - have)[:, None, :] * t
fill = fill + corr

# 3. stars cut from the lid itself (box around one star each), stamped where the paper was
STARS = [(255, 108, 322, 172), (410, 130, 462, 178), (382, 198, 448, 252), (1088, 228, 1140, 282), (965, 132, 1012, 178)]
cut = []
for x0, y0, x1, y1 in STARS:
    p = im[y0:y1, x0:x1]
    a = starry(p).astype(np.float32)
    a = cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3), np.uint8)), (0, 0), 0.8)
    cut.append((p, a))
PLACE = [(0, 548, 186, 0.8), (1, 662, 150, 1.0), (3, 800, 210, 0.9), (4, 908, 160, 0.85), (2, 590, 300, 1.0),
         (1, 730, 280, 0.8), (0, 870, 318, 0.95), (4, 640, 410, 0.9), (3, 790, 398, 0.8), (1, 520, 400, 0.85)]
for i, cx, cy, sc in PLACE:
    p, a = cut[i]
    p = cv2.resize(p, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)[..., None]
    h, w = a.shape[:2]; x, y = cx - w // 2 - X0, cy - h // 2 - Y0
    fill[y:y + h, x:x + w] = p * a + fill[y:y + h, x:x + w] * (1 - a)
fill = np.clip(fill, 0, 255)

# alpha: solid over the paper, fading over FADE px outside it
m = np.zeros((Y1 - Y0, X1 - X0), np.float32)
m[FADE:-FADE, FADE:-FADE] = 1
d = cv2.distanceTransform((m == 0).astype(np.uint8), cv2.DIST_L2, 5)
a = np.clip(1 - d / FADE, 0, 1) ** 1.5
rgba = np.dstack([fill, a * 255]).astype(np.uint8)
Image.fromarray(rgba, 'RGBA').save('sprites/lid_lining.png')

# where it goes: the close-up is drawn with object-fit: cover on 960x540, centred
s = max(960 / W, 540 / H); ox = (960 - W * s) / 2; oy = (540 - H * s) / 2
cx = (X0 + X1) / 2 * s + ox
by = (Y1 * s + oy) / 0.75
print('sprites/lid_lining.png', rgba.shape[1], 'x', rgba.shape[0], f'anchor ({cx:.1f}, {by:.1f}) scale {s:.4f}')
if len(sys.argv) > 1:                            # the close-up with it in place, to look at
    prev = im.copy(); al = a[..., None]
    prev[Y0:Y1, X0:X1] = fill * al + prev[Y0:Y1, X0:X1] * (1 - al)
    Image.fromarray(prev.astype(np.uint8)).save(sys.argv[1])
