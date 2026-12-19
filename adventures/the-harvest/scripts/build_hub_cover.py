"""The Emergency Override's safety cover, closed and open.

The owner's Gemini edit (backgrounds/edit_raw/act1_security_hub_cover_closed_edit.webp, made from the magenta mask
backgrounds/edit_masks/act1_security_hub_cover_closed_masked.png) paints the cover shut. This merges only the masked
area, plus what clearly changed around the button, into the painting (the open-cover painting is kept as
backgrounds/edit_raw/act1_security_hub_cover_open.webp), so the room's painting has the cover CLOSED. The same area
cut from the open-cover painting becomes sprites/hub_cover_open.png, shown once he flips the cover up.

  cd adventures/the-harvest && python3 scripts/build_hub_cover.py
"""
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import edits  # noqa: E402

orig = cv2.imread('backgrounds/edit_raw/act1_security_hub_cover_open.webp')
edit = cv2.imread('backgrounds/edit_raw/act1_security_hub_cover_closed_edit.webp')
mask_img = cv2.imread('backgrounds/edit_masks/act1_security_hub_cover_closed_masked.png')
H, W = orig.shape[:2]
edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4) if edit.shape[:2] != (H, W) else edit
mask_img = cv2.resize(mask_img, (W, H), interpolation=cv2.INTER_NEAREST) if mask_img.shape[:2] != (H, W) else mask_img
magenta = edits.magenta(mask_img)

Hm, inliers, _ = edits.align(orig, edit, edits.keep_outside(magenta))
edit = edits.warp(edit, Hm, orig)
print('aligned on', inliers, 'matches; mask px', int(magenta.sum()))

ys, xs = np.where(magenta)
# around the button, but not above the mask: the monitor just above it (a live feed in the game) must stay untouched
bx0, by0, bx1, by1 = xs.min() - 40, ys.min() - 4, xs.max() + 40, ys.max() + 40
changed = edits.changed_near(orig, edit, (bx0, by0, bx1, by1), open_px=3)
take = edits.weight(magenta, also=changed, feather=2.5)
take[:by0 - 3] = 0
out = edits.blend(orig, edit, take)
cv2.imwrite('backgrounds/act1_security_hub.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 96])

# the open cover: the original's pixels over the same area, but only where they differ from the closed painting (the
# lifted lid, the open box): the wall behind the lid is the painting's own, so it takes the room's light (the alarm's
# red) instead of a teal rectangle drawn on top (round 13). Feathered 2 px at the edge.
ys, xs = np.where(take > 0.02)
x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
diff = np.abs(orig.astype(np.int16) - out.astype(np.int16)).max(axis=2) > 14
diff = cv2.morphologyEx(diff.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
diff = cv2.dilate(diff, np.ones((3, 3), np.uint8))
diff = cv2.GaussianBlur(diff.astype(np.float32), (0, 0), 1.2)
alpha = np.clip(take * np.clip(diff * 1.5, 0, 1), 0, 1)
spr = np.dstack([orig[y0:y1, x0:x1], (alpha[y0:y1, x0:x1] * 255).astype(np.uint8)])
cv2.imwrite('sprites/hub_cover_open.png', spr)
s = 960 / W
print(f'hub_cover_open {x1 - x0}x{y1 - y0}, position x {(x0 + x1) / 2 * s:.1f} y {y1 * 720 / H:.1f}, scale {s:.4f}')
# where it sits, for scripts/first_floor/security_hub.py (read at build time, never copied by hand)
import json  # noqa: E402
with open('scripts/hub_cover_open.json', 'w') as f:
    json.dump({"x": round((x0 + x1) / 2 * s, 1), "y": round(y1 * 720 / H, 1), "scale": round(s, 4)}, f, indent=2)
    f.write('\n')
for name, im in (('closed', out), ('open', orig)):
    cv2.imwrite(f'/tmp/hub_{name}.png', im[by0:by1, bx0:bx1])
