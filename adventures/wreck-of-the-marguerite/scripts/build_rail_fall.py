#!/usr/bin/env python3
"""The Gilt Edge death seen (round 10, the director: the rail and the ceiling only came down in the card's words).

Cut from the stair hall's own painting, in whole game pixels (backgrounds/source/staircase_low.png, 480x270):
    sprites/rail_fall.png   the gilt rail hanging off the broken landing by its bracket, keyed out of the painting
                            (its warm brass and the dark outline round it), to fall on her (move_object)
    sprites/rail_gap.png    the same box with the rail gone, filled from the ceiling round it (advkit.edits.patch_fill),
                            shown under everything the moment it lets go
Both at scale 2.0 like every sprite; their sidecars carry the anchor (bottom-centre, 960x720) the generator places
them by. Run from anywhere: python3 scripts/build_rail_fall.py (Pillow, NumPy, OpenCV).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
import numpy as np
import cv2
from PIL import Image
from advkit import edits, sprites

BOX = (300, 24, 346, 76)          # x0, y0, x1, y1 on the 480x270 grid: the hanging rail and its bracket


def main():
    low = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', 'source', 'staircase_low.png')).convert('RGB'))
    x0, y0, x1, y1 = BOX
    a = low.astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    warm = (r > b + 15) & (r >= g - 12) & (r + g + b > 90)
    inbox = np.zeros(warm.shape, bool)
    inbox[y0:y1, x0:x1] = True
    rail = warm & inbox
    # the dark outline drawn round the brass goes with it
    near = cv2.dilate(rail.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    dark = (r + g + b) < 70
    rail = rail | (near & dark & inbox)
    # the sprite: the rail alone
    rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    rgba[..., :3] = low[y0:y1, x0:x1]
    rgba[..., 3] = np.where(rail[y0:y1, x0:x1], 255, 0)
    anchor = [round((x0 + x1) / 2 * 2), round(y1 * 720 / 270)]
    sprites.save_sheet([rgba], os.path.join(SCN, 'sprites', 'rail_fall.png'), scale=2.0, anchor=anchor)
    # the gap: the box with the rail filled from the ceiling and wall round it (one pixel wider, so no rim is left)
    hole = cv2.dilate(rail.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & inbox
    src = np.zeros(hole.shape, bool)
    src[max(0, y0 - 20):y1 + 10, max(0, x0 - 30):x1 + 30] = True
    filled = edits.patch_fill(low, hole, src & ~hole, half=2, row_window=6)
    gap = np.zeros_like(rgba)
    gap[..., :3] = filled[y0:y1, x0:x1]
    gap[..., 3] = 255
    sprites.save_sheet([gap], os.path.join(SCN, 'sprites', 'rail_gap.png'), scale=2.0, anchor=anchor)
    print(f'wrote sprites/rail_fall.png and rail_gap.png ({x1 - x0}x{y1 - y0}, {int(rail.sum())} rail pixels), '
          f'anchor {anchor}')


if __name__ == '__main__':
    main()
