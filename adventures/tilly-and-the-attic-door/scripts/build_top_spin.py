"""The spinning top on the toy shelf, spun: sprites/top_spin.png (one row of frames, a piece of the attic painting).
Her Hand on the shelf says "I spin the top. Wheee!", so the top must be seen to spin (round 22, the Polish Lead).
Nothing moves out of the painted outline, so no wall shows behind it: inside the top's outline (a polygon traced on
the painting) its painted rings are smeared sideways, hard at first and less each frame, with a bright glint running
round its widest ring and a one-pixel wobble; the last frame is the painting itself, so the sprite can hold it.
Anchor (bottom centre, 960x720 space) and scale are printed for build_adventure.py (painting px x 0.6977, y 0.9375).
Run from the adventure folder: python3 scripts/build_top_spin.py [preview.png] (Pillow, NumPy, OpenCV)."""
import sys
import cv2, numpy as np
from PIL import Image

BOX = (228, 200, 294, 262)            # x0, y0, x1, y1 in the 1376x768 painting
TOP = [(257, 206), (267, 206), (270, 214), (276, 220), (284, 228), (287, 236), (284, 243), (275, 249), (266, 256),
       (259, 256), (250, 249), (238, 243), (234, 236), (238, 228), (247, 220), (254, 214)]
RING_Y, RING_X = 237, (236, 285)       # the widest ring, where the glint runs
FRAMES = 12

im = np.asarray(Image.open('backgrounds/attic.webp').convert('RGB')).astype(np.float32)
x0, y0, x1, y1 = BOX
patch = im[y0:y1, x0:x1].copy()
h, w = patch.shape[:2]
mask = np.zeros((h, w), np.uint8)
cv2.fillPoly(mask, [np.array([(x - x0, y - y0) for x, y in TOP], np.int32)], 1)
m = cv2.GaussianBlur(mask.astype(np.float32), (3, 3), 0)[..., None]       # a soft edge, so no hard cut-out line
hard = mask.astype(np.float32)[..., None]

frames = []
for i in range(FRAMES):
    k = 1 - i / (FRAMES - 1)                               # 1 at the first frame, 0 at the last
    if k == 0:
        frames.append(patch.copy()); continue
    n = max(1, int(round(1 + 14 * k)))                     # the smear, in px
    kernel = np.ones((1, n), np.float32)
    num = cv2.filter2D(patch * hard, -1, kernel, borderType=cv2.BORDER_CONSTANT)
    den = cv2.filter2D(hard, -1, kernel, borderType=cv2.BORDER_CONSTANT)[..., None]
    smear = np.where(den > 0, num / np.maximum(den, 1e-6), patch)
    f = patch * (1 - m) + smear * m
    # the glint: a soft bright dash travelling round the ring (left to right, then it wraps), fainter as it slows
    gx = RING_X[0] + ((i * 7) % (RING_X[1] - RING_X[0])) - x0
    gy = RING_Y - y0
    yy, xx = np.mgrid[0:h, 0:w]
    g = np.exp(-(((xx - gx) / (2 + 3 * k)) ** 2 + ((yy - gy) / 1.6) ** 2))[..., None] * hard * (0.75 * k)
    f = f * (1 - g) + np.array([255, 248, 225], np.float32) * g
    if i % 2:                                             # the wobble: the top body leans a pixel, alternately
        sh = np.roll(f, 1 if (i // 2) % 2 else -1, axis=1)
        f = f * (1 - m) + sh * m
    frames.append(f)

sheet = np.concatenate([np.clip(f, 0, 255).astype(np.uint8) for f in frames], axis=1)
rgba = np.dstack([sheet, np.full(sheet.shape[:2], 255, np.uint8)])
Image.fromarray(rgba, 'RGBA').save('sprites/top_spin.png')
print('sprites/top_spin.png', w, 'x', h, 'frames', FRAMES,
      f'anchor ({(x0 + x1) / 2 * 0.6977:.1f}, {y1 * 0.9375:.1f}) scale 0.6977')
if len(sys.argv) > 1:
    big = Image.fromarray(sheet).resize((sheet.shape[1] * 4, h * 4), Image.NEAREST)
    big.save(sys.argv[1])
