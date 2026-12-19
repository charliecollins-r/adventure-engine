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
mask to the edited area only (an edit comes back softer than the painting). The method lives in tools/advkit/edits.py
(tests: tools/advkit/tests/test_edits.py); this is its command line.
"""
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.edits import magenta as magenta_of, align, merge, region_from_mask  # noqa: E402,F401


def main(argv):
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    orig_p, edit_p, out_p = argv[:3]
    orig = cv2.imread(orig_p, cv2.IMREAD_COLOR)
    edit = cv2.imread(edit_p, cv2.IMREAD_COLOR)
    H, W = orig.shape[:2]
    crop = tuple(int(v) for v in opt('--crop-origin').split(',')) if '--crop-origin' in argv else None
    if '--mask' in argv:
        region = region_from_mask(cv2.imread(opt('--mask'), cv2.IMREAD_COLOR), orig.shape, crop)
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
