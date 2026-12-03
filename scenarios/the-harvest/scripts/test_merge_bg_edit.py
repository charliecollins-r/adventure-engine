"""Tests for merge_bg_edit.py:  cd scenarios/the-harvest && python3 -m pytest scripts/test_merge_bg_edit.py"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from merge_bg_edit import merge  # noqa: E402


def painting(seed=1, H=400, W=700):
    rng = np.random.default_rng(seed)
    img = cv2.resize(rng.integers(0, 255, (H // 8, W // 8, 3), dtype=np.uint8), (W, H), interpolation=cv2.INTER_CUBIC)
    for _ in range(120):   # corners for ORB to find
        x, y = int(rng.integers(0, W - 20)), int(rng.integers(0, H - 20))
        cv2.rectangle(img, (x, y), (x + int(rng.integers(5, 20)), y + int(rng.integers(5, 20))),
                      tuple(int(c) for c in rng.integers(0, 255, 3)), -1)
    return img


def test_crop_is_placed_back_and_only_the_mask_changes():
    orig = painting()
    ox, oy, w, h = 300, 150, 240, 160
    crop = orig[oy:oy + h, ox:ox + w].copy()
    crop[60:100, 80:160] = (0, 0, 255)                     # the "edit": a red block inside the hole
    region = np.zeros(orig.shape[:2], np.uint8)
    region[oy + 60:oy + 100, ox + 80:ox + 160] = 1
    out, info = merge(orig, crop, region, crop_origin=(ox, oy), feather=1, grow=2)
    assert info['inliers'] >= 12
    assert abs(info['homography'][0, 2] - ox) < 1.5 and abs(info['homography'][1, 2] - oy) < 1.5
    assert np.abs(out[oy + 70:oy + 90, ox + 90:ox + 150].astype(int) - (0, 0, 255)).max() < 8
    far = np.ones(orig.shape[:2], bool)
    far[oy + 50:oy + 110, ox + 70:ox + 170] = False
    assert np.array_equal(out[far], orig[far])


def test_rescaled_crop_aligns():
    orig = painting(2)
    ox, oy, w, h = 200, 100, 300, 200
    crop = cv2.resize(orig[oy:oy + h, ox:ox + w], (450, 300), interpolation=cv2.INTER_CUBIC)
    region = np.zeros(orig.shape[:2], np.uint8)
    region[oy + 80:oy + 120, ox + 100:ox + 200] = 1
    out, info = merge(orig, crop, region, crop_origin=(ox, oy), feather=1, grow=2)
    assert abs(info['homography'][0, 0] - 2 / 3) < 0.02
    assert info['resid'] < 6
    diff = np.abs(out.astype(int) - orig.astype(int))[oy + 80:oy + 120, ox + 100:ox + 200].mean()
    assert diff < 12          # the same picture went back in the same place


def test_full_size_edit_with_mask():
    orig = painting(3)
    edit = orig.copy()
    edit[200:260, 100:220] = (255, 0, 0)
    region = np.zeros(orig.shape[:2], np.uint8)
    region[200:260, 100:220] = 1
    out, _ = merge(orig, edit, region, feather=1, grow=1)
    assert np.abs(out[210:250, 110:210].astype(int) - (255, 0, 0)).max() < 8
    assert np.array_equal(out[:150], orig[:150])
