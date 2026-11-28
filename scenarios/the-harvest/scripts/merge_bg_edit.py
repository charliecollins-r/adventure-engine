"""Merge a Nano Banana edit into the original painting, taking ONLY the edited area.

The edit may be a screenshot of the game (with interface text baked in) or slightly rescaled, so it is first aligned to
the original (ORB features + RANSAC homography, from the parts outside the edited area), then blended in with a
feathered mask over the edited area only; every other pixel stays the original's.

  python3 scripts/merge_bg_edit.py ORIGINAL EDIT OUT x0 y0 x1 y1 [--feather 24]
  (x0..y1: the edited area as fractions of the original's width and height)
"""
import sys
import cv2
import numpy as np

orig_p, edit_p, out_p = sys.argv[1:4]
x0, y0, x1, y1 = map(float, sys.argv[4:8])
feather = int(sys.argv[sys.argv.index('--feather') + 1]) if '--feather' in sys.argv else 24
orig = cv2.imread(orig_p, cv2.IMREAD_COLOR)
edit = cv2.imread(edit_p, cv2.IMREAD_COLOR)
H, W = orig.shape[:2]
# align: features everywhere except the edited area (and the picture's outer 6%, where interface text sits)
mask_o = np.full((H, W), 255, np.uint8)
mask_o[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 0
mask_o[:, :int(0.06 * W)] = mask_o[:, int(0.94 * W):] = 0
orb = cv2.ORB_create(6000)
ko, do = orb.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), mask_o)
ke, de = orb.detectAndCompute(cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY), None)
matches = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda m: m.distance)[:800]
src = np.float32([ke[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
dst = np.float32([ko[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
Hm, inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
warped = cv2.warpPerspective(edit, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
# feathered mask over the edited area
m = np.zeros((H, W), np.float32)
m[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 1
m = cv2.GaussianBlur(m, (0, 0), feather)
m = np.clip(m * 1.6, 0, 1)[..., None]
out = (warped * m + orig * (1 - m)).astype(np.uint8)
ok = cv2.imwrite(out_p, out, [cv2.IMWRITE_WEBP_QUALITY, 92]) if out_p.endswith('.webp') else cv2.imwrite(out_p, out)
resid = np.abs(warped.astype(float) - orig.astype(float)).mean(axis=2)[mask_o > 0].mean()
print(f'{out_p}: {int(inl.sum())}/{len(matches)} inliers, mean difference outside the edit {resid:.1f}')
