"""Merge a Nano Banana edit into the original painting, taking ONLY the edited area.

The edit may be a screenshot of the game (with interface text baked in), slightly rescaled, or only a CROP of the
painting, so it is first aligned to the original (ORB features + RANSAC homography, from the parts outside the edited
area), then blended in with a feathered mask over the edited area only; every other pixel stays the original's.

  # the edited area as a rectangle (fractions of the original's width and height)
  python3 scripts/merge_bg_edit.py ORIGINAL EDIT OUT x0 y0 x1 y1 [--feather 24]
  # the edited area as a magenta mask (a copy of the painting, or of the crop, with the area filled #FF00FF)
  python3 scripts/merge_bg_edit.py ORIGINAL EDIT OUT --mask MASK.png [--grow 6] [--feather 3] [--sharpen 0.4]
  # the edit is a crop of the painting whose top-left corner sits at (x, y) in the original's pixels
  python3 scripts/merge_bg_edit.py ORIGINAL EDIT OUT --mask CROP_MASK.png --crop-origin x,y

--grow widens the mask a few pixels (the model repaints a little past the edge); --sharpen applies a light unsharp
mask to the edited area only (an edit comes back softer than the painting). Tests: scripts/test_merge_bg_edit.py.
"""
import sys
import cv2
import numpy as np


def magenta_of(img):
    """1 where a mask picture is solid #FF00FF (as uint8)."""
    return ((img[..., 2] > 230) & (img[..., 0] > 230) & (img[..., 1] < 30)).astype(np.uint8)


def align(orig, edit, keep, crop_origin=None):
    """Homography taking edit pixels to original pixels, matched only on the original's `keep` pixels.
    With crop_origin the edit is a crop placed there (at about the same scale); if matching fails, that placement
    is used as it is."""
    H, W = orig.shape[:2]
    fallback = None
    if crop_origin is not None:
        ox, oy = crop_origin
        fallback = np.array([[1, 0, ox], [0, 1, oy], [0, 0, 1]], np.float64)
        # only look for matches near where the crop goes
        win = np.zeros((H, W), np.uint8)
        h, w = edit.shape[:2]
        m = 40
        win[max(0, oy - m):min(H, oy + h + m), max(0, ox - m):min(W, ox + w + m)] = 255
        keep = cv2.bitwise_and(keep, win)
    orb = cv2.ORB_create(6000)
    ko, do = orb.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), keep)
    ke, de = orb.detectAndCompute(cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY), None)
    if do is None or de is None or len(ko) < 8 or len(ke) < 8:
        if fallback is None:
            raise SystemExit('not enough features to align the edit')
        return fallback, 0, 0
    matches = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda mm: mm.distance)[:800]
    if len(matches) < 8:
        if fallback is None:
            raise SystemExit('not enough matches to align the edit')
        return fallback, 0, len(matches)
    src = np.float32([ke[mm.queryIdx].pt for mm in matches]).reshape(-1, 1, 2)
    dst = np.float32([ko[mm.trainIdx].pt for mm in matches]).reshape(-1, 1, 2)
    Hm, inl = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
    if Hm is None or int(inl.sum()) < 12:
        if fallback is None:
            raise SystemExit('could not align the edit')
        return fallback, 0 if inl is None else int(inl.sum()), len(matches)
    return Hm, int(inl.sum()), len(matches)


def merge(orig, edit, region, crop_origin=None, feather=3.0, grow=6, sharpen=0.0, rect=False):
    """Blend the aligned edit into orig over `region` (HxW, 1 = edited). Returns (out, info)."""
    H, W = orig.shape[:2]
    region = (region > 0).astype(np.uint8)
    keep = (cv2.dilate(region, np.ones((61, 61), np.uint8)) == 0).astype(np.uint8) * 255
    if crop_origin is None:
        keep[:, :int(0.06 * W)] = keep[:, int(0.94 * W):] = 0    # interface text in game screenshots
    Hm, inliers, n = align(orig, edit, keep, crop_origin)
    warped = cv2.warpPerspective(edit, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    if sharpen > 0:
        blur = cv2.GaussianBlur(warped, (0, 0), 1.2)
        warped = cv2.addWeighted(warped, 1 + sharpen, blur, -sharpen, 0)
    if rect:
        m = cv2.GaussianBlur(region.astype(np.float32), (0, 0), feather)
        m = np.clip(m * 1.6, 0, 1)
    else:
        m = cv2.dilate(region, np.ones((2 * grow + 1, 2 * grow + 1), np.uint8)) if grow > 0 else region
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather) if feather > 0 else m.astype(np.float32)
    if crop_origin is not None:
        # nothing outside the crop's own footprint can come from the edit
        foot = cv2.warpPerspective(np.ones(edit.shape[:2], np.float32), Hm, (W, H), flags=cv2.INTER_NEAREST)
        m = m * cv2.erode(foot, np.ones((5, 5), np.uint8))
    m = m[..., None]
    out = (warped * m + orig * (1 - m)).clip(0, 255).astype(np.uint8)
    ring = (keep > 0) & (cv2.dilate(region, np.ones((121, 121), np.uint8)) > 0)
    if crop_origin is not None:
        ring &= foot > 0
    resid = float(np.abs(warped.astype(float) - orig.astype(float)).mean(axis=2)[ring].mean()) if ring.any() else -1.0
    return out, {'inliers': inliers, 'matches': n, 'resid': resid, 'homography': Hm}


def main(argv):
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    orig_p, edit_p, out_p = argv[:3]
    orig = cv2.imread(orig_p, cv2.IMREAD_COLOR)
    edit = cv2.imread(edit_p, cv2.IMREAD_COLOR)
    H, W = orig.shape[:2]
    crop = tuple(int(v) for v in opt('--crop-origin').split(',')) if '--crop-origin' in argv else None
    if '--mask' in argv:
        mimg = cv2.imread(opt('--mask'), cv2.IMREAD_COLOR)
        mg = magenta_of(mimg)
        if crop is not None and mg.shape != (H, W):
            region = np.zeros((H, W), np.uint8)
            ox, oy = crop
            h, w = mg.shape
            region[oy:oy + h, ox:ox + w] = mg[:H - oy, :W - ox]
        else:
            region = cv2.resize(mg, (W, H), interpolation=cv2.INTER_NEAREST) if mg.shape != (H, W) else mg
        out, info = merge(orig, edit, region, crop, float(opt('--feather', 3)), int(opt('--grow', 6)),
                          float(opt('--sharpen', 0)))
    else:
        x0, y0, x1, y1 = map(float, argv[3:7])
        region = np.zeros((H, W), np.uint8)
        region[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 1
        out, info = merge(orig, edit, region, crop, float(opt('--feather', 24)), 0, float(opt('--sharpen', 0)), rect=True)
    if out_p.endswith('.webp'):
        cv2.imwrite(out_p, out, [cv2.IMWRITE_WEBP_QUALITY, 96])
    else:
        cv2.imwrite(out_p, out)
    print(f"{out_p}: {info['inliers']}/{info['matches']} inliers, mean difference around the edit {info['resid']:.1f}")


if __name__ == '__main__':
    main(sys.argv[1:])
