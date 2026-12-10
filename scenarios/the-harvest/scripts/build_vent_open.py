"""Make sprites/vent_cover_open.png: the corridor's floor hatch open, cut from the owner's painted edit (Dec 10 2026):
the grate wrenched off and tilted against the left lip, the shaft dropping away into red emergency light.

    cd scenarios/the-harvest && python3 scripts/build_vent_open.py

The edit (backgrounds/edit_raw/act1_corridor_vent_open.webp, a screenshot-sized whole picture of the corridor) is
aligned to the corridor painting on everything outside the hatch (advkit.edits), sharpened to the painting's own
detail, and only what it changed is kept: the hatch's magenta area (backgrounds/edit_masks/
act1_containment_corridor_vent_masked.png) plus whatever clearly changed around it (the lifted grate lies past the
patch, over the floor grating). That is the sprite's alpha; everything else is transparent. The corridor painting
itself stays closed: the sprite shows only once the vent is open (`vent_cover_open`). It is cut in the painting's own
pixels, so drawn at scale 960/1376 it lines up exactly when its bottom-centre anchor is at ANCHOR (printed; the
first floor's `vent_cover_open` position).
"""
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import edits  # noqa: E402

BG = 'backgrounds/act1_containment_corridor.webp'
EDIT = 'backgrounds/edit_raw/act1_corridor_vent_open.webp'
MASK = 'backgrounds/edit_masks/act1_containment_corridor_vent_masked.png'

orig = cv2.imread(BG, cv2.IMREAD_COLOR)
H, W = orig.shape[:2]
fx, fy = W / 960, H / 720                       # json units -> painting px
edit = cv2.imread(EDIT, cv2.IMREAD_COLOR)
edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4) if edit.shape[:2] != (H, W) else edit
region = edits.region_from_mask(cv2.imread(MASK, cv2.IMREAD_COLOR), orig.shape)

Hm, inliers, n = edits.align(orig, edit, edits.keep_outside(region))
edit = edits.warp(edit, Hm, orig)
# canvas: json x 340..545, y 495..585 (room on the left for the lifted grate); its centre stays at x 442.5
X0, Y0, X1, Y1 = int(340 * fx), int(495 * fy), int(545 * fx), int(585 * fy)
edit, amount = edits.match_sharpness(edit, orig, (X0, Y0, X1, Y1))
changed = edits.changed_near(orig, edit, (X0, Y0, X1, Y1), threshold=60, open_px=3, close_px=11, grow_px=5)
alpha = edits.weight(region, also=changed, grow_px=7, feather=2.0)
alpha[:Y0], alpha[Y1:], alpha[:, :X0], alpha[:, X1:] = 0, 0, 0, 0

rgba = cv2.cvtColor(edit, cv2.COLOR_BGR2BGRA)
rgba[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
cv2.imwrite('sprites/vent_cover_open.png', rgba[Y0:Y1, X0:X1])
print(f'sprites/vent_cover_open.png {X1 - X0}x{Y1 - Y0}: aligned on {inliers}/{n}, sharpened {amount}; '
      f'scale {960 / W:.4f}, ANCHOR json ({(X0 + (X1 - X0) / 2) / fx:.0f}, {Y1 / fy:.0f})')
