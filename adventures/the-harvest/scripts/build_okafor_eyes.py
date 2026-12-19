"""Make sprites/okafor_eyes_closed.png: Okafor's eyes closed, cut from the owner's painted edit (Dec 11 2026).

    cd adventures/the-harvest && python3 scripts/build_okafor_eyes.py

The edit (backgrounds/edit_raw/act1_morgue_eyes_edit.webp, the whole morgue repainted with his eyes shut, slightly
rescaled) is aligned to the morgue painting on everything outside the eyes, sharpened to the painting's own detail,
and only the eyes' magenta area (backgrounds/edit_masks/act1_morgue_eyes_masked.png) is kept as the sprite's alpha.
The painting itself keeps his eyes open: the sprite shows once the pilot has closed them (`body_seen`). It is cut in
the painting's own pixels, so drawn at scale 960/1376 it lines up when its bottom-centre anchor is at ANCHOR
(written to scripts/okafor_eyes_closed.json, which the morgue's `okafor_eyes_closed` reads).
"""
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import edits  # noqa: E402

BG = 'backgrounds/act1_morgue.webp'
EDIT = 'backgrounds/edit_raw/act1_morgue_eyes_edit.webp'
MASK = 'backgrounds/edit_masks/act1_morgue_eyes_masked.png'

orig = cv2.imread(BG, cv2.IMREAD_COLOR)
H, W = orig.shape[:2]
fx, fy = W / 960, H / 720                       # json units -> painting px
edit = cv2.imread(EDIT, cv2.IMREAD_COLOR)
edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4) if edit.shape[:2] != (H, W) else edit
region = edits.region_from_mask(cv2.imread(MASK, cv2.IMREAD_COLOR), orig.shape)

Hm, inliers, n = edits.align(orig, edit, edits.keep_outside(region))
edit = edits.warp(edit, Hm, orig)
ys, xs = np.nonzero(region)
X0, Y0, X1, Y1 = xs.min() - 12, ys.min() - 12, xs.max() + 13, ys.max() + 13
edit, amount = edits.match_sharpness(edit, orig, (X0, Y0, X1, Y1))
alpha = edits.weight(region, grow_px=4, feather=2.0)
alpha[:Y0], alpha[Y1:], alpha[:, :X0], alpha[:, X1:] = 0, 0, 0, 0

rgba = cv2.cvtColor(edit, cv2.COLOR_BGR2BGRA)
rgba[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
cv2.imwrite('sprites/okafor_eyes_closed.png', rgba[Y0:Y1, X0:X1])
# where it sits, for scripts/first_floor/morgue.py (read at build time, never copied by hand)
import json  # noqa: E402
with open('scripts/okafor_eyes_closed.json', 'w') as f:
    json.dump({"x": round((X0 + (X1 - X0) / 2) / fx, 1), "y": round(Y1 / fy, 1), "scale": round(960 / W, 4)}, f, indent=2)
    f.write('\n')
print(f'sprites/okafor_eyes_closed.png {X1 - X0}x{Y1 - Y0}: aligned on {inliers}/{n}, sharpened {amount}; '
      f'scale {960 / W:.4f}, ANCHOR json ({(X0 + (X1 - X0) / 2) / fx:.1f}, {Y1 / fy:.1f})')
