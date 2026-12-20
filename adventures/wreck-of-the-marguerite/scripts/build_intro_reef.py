#!/usr/bin/env python3
"""The Wreck of the Marguerite: the Lantern Reef breaking the surface in the opening (panel round 7: "the disaster the
whole game turns on is never seen": the liner sailed a dusk sea and sparkled out). Three low humps of black rock just
awash where she strikes, with moonlit surf breaking white over it, drawn in code one cell per game pixel (480x270
grid, shown at scale 2), three frames of surf that loop. No new picture.

    python3 scripts/build_intro_reef.py      # sprites/intro_reef.png (+ .json), read by build_adventure.py's INTRO
"""
import json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
W, H, FRAMES = 44, 9, 3
ROCK, ROCK_LIT, WET = (10, 16, 28), (34, 48, 66), (20, 30, 46)
FOAM, FOAM_DIM = (226, 236, 242), (140, 168, 186)


def frame(k):
    px = np.zeros((H, W, 4), np.uint8)
    rng = np.random.default_rng(7)
    # three humps of rock just awash, water between them: a hump's height falls off from its crest
    humps = [(8, 5, 4), (22, 7, 6), (36, 4, 3)]               # (centre, half width, height) in cells
    tops = np.full(W, H, int)
    for c, hw, h in humps:
        for x in range(max(0, c - hw), min(W, c + hw + 1)):
            t = H - 1 - round(h * (1 - (abs(x - c) / (hw + 1)) ** 1.6)) - int(rng.integers(0, 2))
            tops[x] = min(tops[x], max(1, t))
    for x in range(W):
        for y in range(tops[x], H):
            c = ROCK_LIT if y == tops[x] and x % 3 else (WET if y >= H - 2 else ROCK)
            px[y, x, :3] = c; px[y, x, 3] = 255
    # surf: a crest breaking left to right along the rock, a few cells ahead each frame, and spray above it
    rs = np.random.default_rng(11 + k)
    for x in range(W):
        if tops[x] < H and (x + 5 * k) % 9 < 5:
            y = max(0, tops[x] - 1)
            px[y, x, :3] = FOAM; px[y, x, 3] = 255
            if rs.random() < 0.45 and y > 0:
                px[y - 1, x, :3] = FOAM_DIM; px[y - 1, x, 3] = 255
        if tops[x] >= H - 2 and rs.random() < 0.35:
            px[H - 1, x, :3] = FOAM_DIM; px[H - 1, x, 3] = 255   # wash at the foot
    return px


sheet = np.concatenate([frame(k) for k in range(FRAMES)], axis=1)
Image.fromarray(sheet, 'RGBA').save(os.path.join(SCN, 'sprites', 'intro_reef.png'))
json.dump({'file': 'sprites/intro_reef.png', 'frame_width': W, 'frame_height': H, 'columns': FRAMES, 'rows': 1,
           'frame_rate': 3, 'scale': 2.0}, open(os.path.join(SCN, 'sprites', 'intro_reef.json'), 'w'), indent=2)
print(f'intro reef: {W}x{H}, {FRAMES} frames -> sprites/intro_reef.png')
