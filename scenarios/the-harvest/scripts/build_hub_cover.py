"""The Emergency Override's safety cover, closed and open.

The owner's Gemini edit (backgrounds/edit_raw/act1_security_hub_cover_closed_edit.webp, made from the magenta mask
backgrounds/edit_masks/act1_security_hub_cover_closed_masked.png) paints the cover shut. This merges only the masked
area, plus what clearly changed around the button, into the painting (the open-cover painting is kept as
backgrounds/edit_raw/act1_security_hub_cover_open.webp), so the room's painting has the cover CLOSED. The same area
cut from the open-cover painting becomes sprites/hub_cover_open.png, shown once he flips the cover up.

  cd scenarios/the-harvest && python3 scripts/build_hub_cover.py
"""
import cv2
import numpy as np

orig = cv2.imread('backgrounds/edit_raw/act1_security_hub_cover_open.webp')
edit = cv2.imread('backgrounds/edit_raw/act1_security_hub_cover_closed_edit.webp')
mask_img = cv2.imread('backgrounds/edit_masks/act1_security_hub_cover_closed_masked.png')
H, W = orig.shape[:2]
edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4) if edit.shape[:2] != (H, W) else edit
mask_img = cv2.resize(mask_img, (W, H), interpolation=cv2.INTER_NEAREST) if mask_img.shape[:2] != (H, W) else mask_img
magenta = ((mask_img[..., 2] > 230) & (mask_img[..., 0] > 230) & (mask_img[..., 1] < 30)).astype(np.uint8)

keep = (cv2.dilate(magenta, np.ones((61, 61), np.uint8)) == 0).astype(np.uint8) * 255
orb = cv2.ORB_create(6000)
ko, do = orb.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), keep)
ke, de = orb.detectAndCompute(cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY), None)
ms = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda m: m.distance)[:800]
Hm, inl = cv2.findHomography(np.float32([ke[m.queryIdx].pt for m in ms]).reshape(-1, 1, 2),
                             np.float32([ko[m.trainIdx].pt for m in ms]).reshape(-1, 1, 2), cv2.RANSAC, 3.0)
edit = cv2.warpPerspective(edit, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
print('aligned on', int(inl.sum()), 'matches; mask px', int(magenta.sum()))

ys, xs = np.where(magenta)
# around the button, but not above the mask: the monitor just above it (a live feed in the game) must stay untouched
bx0, by0, bx1, by1 = xs.min() - 40, ys.min() - 4, xs.max() + 40, ys.max() + 40
take = cv2.dilate(magenta, np.ones((9, 9), np.uint8)).astype(np.float32)
diff = np.abs(edit.astype(int) - orig.astype(int)).sum(2)
changed = np.zeros((H, W), np.uint8)
changed[by0:by1, bx0:bx1] = (diff[by0:by1, bx0:bx1] > 70).astype(np.uint8)
changed = cv2.morphologyEx(changed, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
changed = cv2.morphologyEx(changed, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
take = np.maximum(take, cv2.dilate(changed, np.ones((7, 7), np.uint8)).astype(np.float32))
take = cv2.GaussianBlur(take, (0, 0), 2.5)
take[:by0 - 3] = 0
out = (edit * take[..., None] + orig * (1 - take[..., None])).clip(0, 255).astype(np.uint8)
cv2.imwrite('backgrounds/act1_security_hub.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 96])

# the open cover: the original's pixels over the same area
ys, xs = np.where(take > 0.02)
x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
spr = np.dstack([orig[y0:y1, x0:x1], (take[y0:y1, x0:x1] * 255).astype(np.uint8)])
cv2.imwrite('sprites/hub_cover_open.png', spr)
s = 960 / W
print(f'hub_cover_open {x1 - x0}x{y1 - y0}, position x {(x0 + x1) / 2 * s:.1f} y {y1 * 720 / H:.1f}, scale {s:.4f}')
for name, im in (('closed', out), ('open', orig)):
    cv2.imwrite(f'/tmp/hub_{name}.png', im[by0:by1, bx0:bx1])
