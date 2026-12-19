"""Merge the owner's Gemini edit of the Security Hub (three blank screens, the override button on a pedestal) into the
painting, taking only what was meant to change: the four magenta areas of
backgrounds/edit_masks/act1_security_hub_screens_button_masked.png, plus whatever changed around the button (Gemini drew
its pedestal and raised lid past the patch). Everything else keeps the original's pixels and sharpness.
Also writes the screens' glass boxes (for the live feeds) to scripts/hub_screens.json.

  cd adventures/the-harvest && python3 scripts/build_hub_screens.py
"""
import json
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import edits  # noqa: E402

orig = cv2.imread('backgrounds/edit_raw/act1_security_hub_before_screens.webp')
edit = cv2.imread('backgrounds/edit_raw/act1_security_hub_screens_button.webp')
mask_img = cv2.imread('backgrounds/edit_masks/act1_security_hub_screens_button_masked.png')
H, W = orig.shape[:2]
edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4) if edit.shape[:2] != (H, W) else edit
magenta = edits.magenta(mask_img)

# align the edit to the original on everything outside the edited areas
Hm, inliers, _ = edits.align(orig, edit, edits.keep_outside(magenta))
edit = edits.warp(edit, Hm, orig)
print('aligned on', inliers, 'matches')

# what to take: the magenta areas (grown a little), and around the button anything that clearly changed
changed = edits.changed_near(orig, edit, (540, 300, 760, 660))   # the button, its lid and its pedestal
cv2.imwrite('backgrounds/act1_security_hub.webp', edits.blend(orig, edit, edits.weight(magenta, also=changed, feather=3)),
            [cv2.IMWRITE_WEBP_QUALITY, 96])

# the screens' glass: each magenta screen box, in the game's 960x720 space
n, lab, st, _ = cv2.connectedComponentsWithStats(magenta)
screens = sorted([st[i] for i in range(1, n) if st[i, 4] > 20000 and st[i, 1] < 300], key=lambda s: s[0])
boxes = [{'x': round(x * 960 / W, 1), 'y': round(y * 720 / H, 1), 'width': round(w * 960 / W, 1), 'height': round(h * 720 / H, 1)}
         for x, y, w, h, _ in screens]
json.dump(boxes, open('scripts/hub_screens.json', 'w'), indent=1)
print('screens', boxes)
