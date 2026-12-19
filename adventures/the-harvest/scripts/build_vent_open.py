"""Make sprites/vent_cover_open.png: the corridor's floor hatch open, cut from the owner's painted edit (Dec 10 2026):
the grate wrenched off and tilted against the left lip, the shaft dropping away into red emergency light.

    cd adventures/the-harvest && python3 scripts/build_vent_open.py

The edit (backgrounds/edit_raw/act1_corridor_vent_open.webp, a screenshot-sized whole picture of the corridor) is
aligned to the corridor painting on everything outside the hatch (advkit.edits), sharpened to the painting's own
detail, and only what it changed is kept: the hatch's magenta area (backgrounds/edit_masks/
act1_containment_corridor_vent_masked.png) plus whatever clearly changed around it (the lifted grate lies past the
patch, over the floor grating). That is the sprite's alpha; everything else is transparent. The corridor painting
itself stays closed: the sprite shows only once the vent is open (`vent_cover_open`). It is cut in the painting's own
pixels, so drawn at scale 960/1376 it lines up exactly when its bottom-centre anchor is at ANCHOR (written to
scripts/vent_cover_open.json, which the first floor's `vent_cover_open` reads).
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
# round 13: only what the edit really changed, a 1.5 px feather (a wider grow and feather laid a soft dark band of the
# edit over the crisp floor along the patch's top edge)
changed = edits.changed_near(orig, edit, (X0, Y0, X1, Y1), threshold=60, open_px=3, close_px=11, grow_px=2)
alpha = edits.weight(region, also=changed, grow_px=2, feather=1.5)
alpha[:Y0], alpha[Y1:], alpha[:, :X0], alpha[:, X1:] = 0, 0, 0, 0
# round 12: the edit came back warmer than the painting, and alpha clipped at the canvas edge left a hard seam. Shift
# the edit's colour to the painting's, measured on the canvas's unchanged pixels, then fade alpha out over the last
# TAPER px inside the canvas so no edge is hard.
keep = np.zeros((H, W), bool); keep[Y0:Y1, X0:X1] = True
keep &= alpha < 0.02
shift = (orig[keep].astype(np.float32) - edit[keep].astype(np.float32)).mean(0)
edit = np.clip(edit.astype(np.float32) + shift, 0, 255).astype(np.uint8)
TAPER = 6
yy, xx = np.mgrid[0:H, 0:W]
ramp = np.clip(np.minimum.reduce([xx - X0, X1 - 1 - xx, yy - Y0, Y1 - 1 - yy]) / TAPER, 0, 1)
alpha = alpha * ramp

rgba = cv2.cvtColor(edit, cv2.COLOR_BGR2BGRA)
rgba[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
cv2.imwrite('sprites/vent_cover_open.png', rgba[Y0:Y1, X0:X1])
# where it sits, for scripts/first_floor/containment_corridor.py (read at build time: a re-done edit never means
# copying numbers by hand)
import json  # noqa: E402
with open('scripts/vent_cover_open.json', 'w') as f:
    json.dump({"x": round((X0 + (X1 - X0) / 2) / fx, 1), "y": round(Y1 / fy, 1), "scale": round(960 / W, 4),
               "colour_shift_bgr": [round(float(v), 1) for v in shift]}, f, indent=2)
    f.write('\n')
print(f'sprites/vent_cover_open.png {X1 - X0}x{Y1 - Y0}: aligned on {inliers}/{n}, sharpened {amount}; '
      f'scale {960 / W:.4f}, ANCHOR json ({(X0 + (X1 - X0) / 2) / fx:.0f}, {Y1 / fy:.0f})')
