"""Merge the owner's four glyph-screen edits (Dec 10 2026) into their paintings, taking only the magenta areas: the
ship's screens and labels painted in its own curling glyph script (the green breach panel's) instead of warped Latin
letters, and the cataloguer's PC keyboard grown into a bank of organic glyph keys.

  cd adventures/the-harvest && python3 scripts/build_glyph_screens.py

Each edit came back as a 1319x736 screenshot-sized picture, softer than the painting: it is aligned to the original
on everything outside the mask (advkit.edits.align, ORB + RANSAC), sharpened to the painting's own detail
(advkit.edits.match_sharpness, measured on a ring the edit left alone) and blended in over the mask only. Every
other pixel keeps the original's paint. The originals are kept as backgrounds/edit_raw/*_before_glyphs.webp, so a
re-run always starts from them and changes nothing.
"""
import os
import sys
import cv2
import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import edits  # noqa: E402

RAW, MASKS = 'backgrounds/edit_raw', 'backgrounds/edit_masks'
SCREENS = [
    # (original, owner's edit, mask, painting written)
    ('lab_terminal_before_glyphs.webp', 'lab_terminal_glyphs.webp', 'act1_lab_terminal_text_masked.png', 'closeups/lab_terminal.webp'),
    ('act1_processing_lab_before_glyphs.webp', 'act1_processing_lab_glyphs.webp', 'act1_processing_lab_text_masked.png', 'backgrounds/act1_processing_lab.webp'),
    ('act1_specimen_archive_before_glyphs.webp', 'act1_specimen_archive_glyphs.webp', 'act1_specimen_archive_labels_masked.png', 'backgrounds/act1_specimen_archive.webp'),
    ('cataloguer_before_glyphs.webp', 'cataloguer_glyphs.webp', 'cataloguer_specimens_keyboard_masked.png', 'closeups/cataloguer_specimens.webp'),
]


def merge_screen(orig, edit, region):
    """The edit aligned, sharpened to the painting and blended over `region` only. Returns (out, info)."""
    H, W = orig.shape[:2]
    if edit.shape[:2] != (H, W):        # a screenshot-sized edit: bring it near the painting's size first
        edit = cv2.resize(edit, (W, H), interpolation=cv2.INTER_LANCZOS4)
    keep = edits.keep_outside(region)
    Hm, inliers, n = edits.align(orig, edit, keep)
    warped = edits.warp(edit, Hm, orig)
    ys, xs = np.nonzero(region)
    warped, amount = edits.match_sharpness(warped, orig, (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    out = edits.blend(orig, warped, edits.weight(region, grow_px=9, feather=3))
    ring = (keep > 0) & (cv2.dilate(region, np.ones((121, 121), np.uint8)) > 0)
    resid = float(np.abs(warped.astype(float) - orig.astype(float)).mean(axis=2)[ring].mean())
    return out, {'inliers': inliers, 'matches': n, 'resid': resid, 'sharpen': amount}


def main():
    for before, edit_p, mask_p, out_p in SCREENS:
        orig = cv2.imread(os.path.join(RAW, before), cv2.IMREAD_COLOR)
        edit = cv2.imread(os.path.join(RAW, edit_p), cv2.IMREAD_COLOR)
        region = edits.region_from_mask(cv2.imread(os.path.join(MASKS, mask_p), cv2.IMREAD_COLOR), orig.shape)
        out, info = merge_screen(orig, edit, region)
        cv2.imwrite(out_p, out, [cv2.IMWRITE_WEBP_QUALITY, 96])
        print(f"{out_p}: aligned on {info['inliers']}/{info['matches']}, mean difference around the edit "
              f"{info['resid']:.1f}, sharpened {info['sharpen']}")


if __name__ == '__main__':
    main()
