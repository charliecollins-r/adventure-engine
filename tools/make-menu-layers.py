#!/usr/bin/env python3
"""The splash's parallax layers and the menu's pre-blurred backdrops (the Lantern Glass look, Dec 22 2026).

Reads the owner's gallery painting (client/public/menu/splash.webp), the clean plate Gemini painted with the telescope
and books removed (client/public/menu/source/pitches/splash_plate_raw.png) and the mask polygons logged with it
(source/pitches/prompts.json → mask_polygons_in_splash_px). Writes, into client/public/menu/:

  splash_plate.webp   the back layer: the painting itself everywhere, the plate only inside the telescope and books'
                      area (grown so a 40 px drift never shows the original's telescope behind the front layer),
                      feathered into the painting
  splash_front.webp   the front layer: the telescope and books cut from the original painting (alpha from where the
                      painting differs from the plate, inside the polygons), the rest transparent; same size and
                      framing as the plate, so both take the same cover crop
  splash_blur.webp    the menu's backdrop, blurred once here instead of by a live CSS filter (the cheap path)
  community_blur.webp the Play page's backdrop, likewise

Run: python3 tools/make-menu-layers.py [--preview out.png]
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
MENU = ROOT / 'client/public/menu'
SRC = MENU / 'source/pitches'

GROW_PLATE = 30    # plate area beyond the polygons (picture px): the front layer drifts up to ~20 px over it
FEATHER_PLATE = 14
FRONT_DIFF = 46    # summed RGB difference above which a pixel belongs to the telescope or books


def main():
    orig = np.asarray(Image.open(MENU / 'splash.webp').convert('RGB')).astype(np.float32)
    plate = np.asarray(Image.open(SRC / 'splash_plate_raw.png').convert('RGB')).astype(np.float32)
    h, w = orig.shape[:2]
    assert plate.shape == orig.shape, 'the plate must be the painting\'s size'
    polys = json.loads((SRC / 'prompts.json').read_text())['mask_polygons_in_splash_px']
    poly = np.zeros((h, w), np.uint8)
    for k, pts in polys.items():
        if isinstance(pts, list):
            cv2.fillPoly(poly, [np.array(pts, np.int32)], 255)
    poly = cv2.dilate(poly, np.ones((9, 9), np.uint8))

    # the front: where the painting differs from the plate, inside the polygons, cleaned into one solid silhouette
    diff = np.abs(orig - plate).sum(2)
    diff = cv2.GaussianBlur(diff, (5, 5), 0)
    fg = ((diff > FRONT_DIFF) & (poly > 0)).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # fill holes (the gaps between the tripod's legs stay open: only enclosed holes under 400 px are filled)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(255 - fg, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 400:
            fg[lab == i] = 255
    # drop specks: keep pieces of 300 px or more
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, 8)
    keep = np.zeros_like(fg)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= 300:
            keep[lab == i] = 255
    # GrabCut refines it on the painting's own colours: the difference's solid core is sure front, outside the
    # polygons is sure back, the rest of the polygons is for GrabCut to decide
    gc = np.full((h, w), cv2.GC_BGD, np.uint8)
    gc[poly > 0] = cv2.GC_PR_BGD
    gc[keep > 0] = cv2.GC_PR_FGD
    gc[cv2.erode(keep, np.ones((7, 7), np.uint8)) > 0] = cv2.GC_FGD
    bgr = cv2.cvtColor(orig.astype(np.uint8), cv2.COLOR_RGB2BGR)
    cv2.grabCut(bgr, gc, None, np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64), 6, cv2.GC_INIT_WITH_MASK)
    fg = np.where((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    # never far from where the painting really changed (GrabCut alone took the floor between the tripod's legs)
    fg &= cv2.dilate(keep, np.ones((9, 9), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, 8)
    big_i = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 300]
    fg = np.isin(lab, big_i).astype(np.uint8) * 255
    # above the tube's top edge is the wall and the factory painting (which the plate repainted, so it differs):
    # nothing there is front (the edge measured on the painting: (815, 434) to (920, 492))
    yy, xx = np.mgrid[0:h, 0:w]
    fg[(xx > 780) & (xx < 980) & (yy < 520) & (yy < 434 + 0.552 * (xx - 815) - 3)] = 0
    # and under it, left of the mount, the wall again (its lower edge (815, 455) to (907, 515))
    fg[(xx > 780) & (xx < 871) & (yy < 520) & (yy > 455 + 0.62 * (xx - 815) + 3)] = 0
    n, lab, stats, _ = cv2.connectedComponentsWithStats(255 - fg, 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 250:
            fg[lab == i] = 255
    alpha = cv2.GaussianBlur(fg.astype(np.float32), (0, 0), 1.1) / 255.0
    alpha = np.where(poly > 0, alpha, 0)

    # the back: the plate inside the grown polygons, the painting outside, feathered
    big = cv2.dilate(poly, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (GROW_PLATE * 2 + 1, GROW_PLATE * 2 + 1)))
    k = cv2.GaussianBlur(big.astype(np.float32) / 255.0, (0, 0), FEATHER_PLATE)
    k = np.maximum(k, poly.astype(np.float32) / 255.0)[..., None]
    # match the plate's tone to the painting's around the area (Gemini re-renders a touch lighter or darker)
    ring = (big > 0) & (poly == 0)
    gain = orig[ring].mean(0) / np.maximum(plate[ring].mean(0), 1)
    back = orig * (1 - k) + np.clip(plate * gain, 0, 255) * k

    front = np.dstack([orig, alpha * 255]).clip(0, 255).astype(np.uint8)
    back8 = back.clip(0, 255).astype(np.uint8)
    Image.fromarray(back8).save(MENU / 'splash_plate.webp', quality=90, method=6)
    Image.fromarray(front, 'RGBA').save(MENU / 'splash_front.webp', quality=92, method=6, exact=False)

    # the pre-blurred backdrops: small, blurred once, saturated and darkened as the CSS filter did (blur 22px at
    # 1920 wide → about 8 px at 688; brightness and saturation stay in CSS, which is cheap)
    for name, src in (('splash_blur.webp', MENU / 'splash.webp'), ('community_blur.webp', MENU / 'community.webp')):
        im = Image.open(src).convert('RGB')
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(9))
        im.save(MENU / name, quality=80, method=6)

    if '--preview' in sys.argv:
        out = sys.argv[sys.argv.index('--preview') + 1]
        # the front shifted 20 px right and 6 up over the back: any edge of the cut shows here
        sh = np.zeros_like(front)
        sh[:-6 or None, 20:] = front[6:, :-20]
        a = sh[..., 3:4].astype(np.float32) / 255
        comp = back * (1 - a) + sh[..., :3] * a
        Image.fromarray(comp.clip(0, 255).astype(np.uint8)).save(out)
    for f in ('splash_plate.webp', 'splash_front.webp', 'splash_blur.webp', 'community_blur.webp'):
        print(f, (MENU / f).stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
