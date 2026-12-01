"""Merge the owner's Gemini edit of the Security Hub (three blank screens, the override button on a pedestal) into the
painting, taking only what was meant to change: the four magenta areas of
backgrounds/edit_masks/act1_security_hub_screens_button_masked.png, plus whatever changed around the button (Gemini drew
its pedestal and raised lid past the patch). Everything else keeps the original's pixels and sharpness.
Also writes the screens' glass boxes (for the live feeds) to scripts/hub_screens.json.

  cd scenarios/the-harvest && python3 scripts/build_hub_screens.py
"""
import json
import cv2
import numpy as np

orig = cv2.imread('backgrounds/edit_raw/act1_security_hub_before_screens.webp')
edit = cv2.imread('backgrounds/edit_raw/act1_security_hub_screens_button.webp')
mask_img = cv2.imread('backgrounds/edit_masks/act1_security_hub_screens_button_masked.png')
H, W = orig.shape[:2]
edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4) if edit.shape[:2] != (H, W) else edit
magenta = ((mask_img[..., 2] > 230) & (mask_img[..., 0] > 230) & (mask_img[..., 1] < 30)).astype(np.uint8)

# align the edit to the original on everything outside the edited areas
keep = (cv2.dilate(magenta, np.ones((61, 61), np.uint8)) == 0).astype(np.uint8) * 255
orb = cv2.ORB_create(6000)
ko, do = orb.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), keep)
ke, de = orb.detectAndCompute(cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY), None)
ms = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda m: m.distance)[:800]
Hm, inl = cv2.findHomography(np.float32([ke[m.queryIdx].pt for m in ms]).reshape(-1, 1, 2),
                             np.float32([ko[m.trainIdx].pt for m in ms]).reshape(-1, 1, 2), cv2.RANSAC, 3.0)
edit = cv2.warpPerspective(edit, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
print('aligned on', int(inl.sum()), 'matches')

# what to take: the magenta areas (grown a little), and around the button anything that clearly changed
take = cv2.dilate(magenta, np.ones((9, 9), np.uint8)).astype(np.float32)
bx0, by0, bx1, by1 = 540, 300, 760, 660                      # the button, its lid and its pedestal
diff = np.abs(edit.astype(int) - orig.astype(int)).sum(2)
changed = np.zeros((H, W), np.uint8)
changed[by0:by1, bx0:bx1] = (diff[by0:by1, bx0:bx1] > 70).astype(np.uint8)
changed = cv2.morphologyEx(changed, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
changed = cv2.dilate(changed, np.ones((7, 7), np.uint8))
take = np.maximum(take, changed.astype(np.float32))
take = cv2.GaussianBlur(take, (0, 0), 3)[..., None]
out = (edit * take + orig * (1 - take)).astype(np.uint8)
cv2.imwrite('backgrounds/act1_security_hub.webp', out, [cv2.IMWRITE_WEBP_QUALITY, 96])

# the screens' glass: each magenta screen box, in the game's 960x720 space
n, lab, st, _ = cv2.connectedComponentsWithStats(magenta)
screens = sorted([st[i] for i in range(1, n) if st[i, 4] > 20000 and st[i, 1] < 300], key=lambda s: s[0])
boxes = [{'x': round(x * 960 / W, 1), 'y': round(y * 720 / H, 1), 'width': round(w * 960 / W, 1), 'height': round(h * 720 / H, 1)}
         for x, y, w, h, _ in screens]
json.dump(boxes, open('scripts/hub_screens.json', 'w'), indent=1)
print('screens', boxes)
