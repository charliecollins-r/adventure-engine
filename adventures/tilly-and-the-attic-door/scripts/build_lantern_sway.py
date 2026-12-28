#!/usr/bin/env python3
"""The hanging lantern sways when Tilly reaches under it or thanks it (Dec 28 2026, the independent panel's designer:
"one creature in the room, and she sleeps": one more thing that answers a click with its own reaction). No new picture
and no new line: the lantern is cut out of the attic painting itself (backgrounds/attic.webp) and swung about its
ceiling hook in code, the wall behind it filled from the painting round it (cv2.inpaint), and each frame keeps only
what differs from the painting, so frame 0 (at rest) draws nothing and the sprite can't show as a box.

Writes sprites/lantern_sway.png (one row of frames) and scripts/lantern_sway.json (frame size, columns, scale and the
bottom-centre position in 960x720), which build_adventure.py reads (the `lantern_sway` prop; play_animation frames on
the lantern's Hand and Talk)."""
import json
import os

import cv2
import numpy as np
from PIL import Image

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(SCN)
paint = cv2.cvtColor(cv2.imread('backgrounds/attic.webp'), cv2.COLOR_BGR2RGB)
H, W = paint.shape[:2]                                          # 1376 x 768
BOX = (540, 0, 648, 190)                                        # the lantern, its bail and the hook, painting px
HOOK = (589.0, 14.0)                                            # the ceiling hook it swings from
ANGLES = [0, 2.2, 4.0, 4.8, 4.0, 2.2, 0, -2.0, -3.4, -3.8, -3.0, -1.6, 0, 1.4, 2.2, 1.6, 0, -1.0, -1.2, -0.6, 0]
PAD = 12                                                        # room for the swing past the box
x0, y0, x1, y1 = BOX[0] - PAD, BOX[1], BOX[2] + PAD, BOX[3] + PAD // 2
crop = paint[y0:y1, x0:x1].astype(np.int16)
# the lantern's shape: its dark brass and outline against the cream wall (far from the wall's own colour), filled to
# its convex hull so the lit glass inside goes with it; the hook's top rows are kept still
wall = np.median(paint[30:180, 640:670].reshape(-1, 3), 0)
far = np.abs(crop - wall).max(2) > 46
far[:int(HOOK[1]) - y0 + 4] = False
far[:, :BOX[0] - x0] = False
far[:, BOX[2] - x0:] = False
# the rafters meet over the hook: only a wedge under it, widening down the bail to the lantern's body, is lantern
yy, xx = np.mgrid[0:far.shape[0], 0:far.shape[1]]
half = np.clip(10 + (yy + y0 - HOOK[1]) * 0.7, 10, 60)
far &= np.abs(xx + x0 - HOOK[0]) <= half
ys, xs = np.nonzero(far)
hull = cv2.convexHull(np.stack([xs, ys], 1).astype(np.int32))
mask = np.zeros(far.shape, np.uint8)
cv2.fillConvexPoly(mask, hull, 255)
lamp_a = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), 0.8)
# the wall behind it, from the painting round it
holes = cv2.dilate(mask, np.ones((7, 7), np.uint8))
back = cv2.inpaint(paint[y0:y1, x0:x1], holes, 9, cv2.INPAINT_TELEA).astype(np.float32)
lamp = crop.astype(np.float32)
hx, hy = HOOK[0] - x0, HOOK[1] - y0
frames = []
for ang in ANGLES:
    M = cv2.getRotationMatrix2D((hx, hy), ang, 1.0)
    rot = cv2.warpAffine(lamp, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    ra = cv2.warpAffine(lamp_a, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR)[..., None]
    comp = rot * ra + back * (1 - ra)
    diff = np.abs(comp - crop).max(2)
    alpha = np.clip((diff - 6) / 14, 0, 1)                      # only what moved: frame 0 draws nothing
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), 0.6)
    frames.append(np.dstack([np.clip(comp, 0, 255), alpha * 255]).astype(np.uint8))
fw, fh = x1 - x0, y1 - y0
sheet = np.concatenate(frames, 1)
Image.fromarray(sheet, 'RGBA').save('sprites/lantern_sway.png', optimize=True)
PS = 540 / H                                                   # the painting as drawn: height-fitted, 0.703125
spec = {'frame_width': fw, 'frame_height': fh, 'columns': len(frames), 'scale': PS,
        'position': [round((x0 + fw / 2) * PS - (W * PS - 960) / 2, 2), round(y1 * 720 / H, 2)]}
json.dump(spec, open('scripts/lantern_sway.json', 'w'), indent=1)
print('sprites/lantern_sway.png', len(frames), 'frames', fw, 'x', fh, spec['position'])
