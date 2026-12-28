#!/usr/bin/env python3
"""Biscuit's yawn (Dec 28 2026, the independent panel's round 4: "She yawns a big pink yawn" was said over a cat who
only opened her eyes).

No new picture: her own eyes-shut loaf frame (the first cell of sprites/biscuit_peek.png, already graded to the pouf by
build_sprites.py) with her mouth opened by code under the nose, in the sheet's own colours: the dark inside of the
mouth from her lip line, a pink tongue from her nose, two small white fangs, the chin pushed down a little. Three
cells: shut, half open, wide open; the yawn's sprite plays them in order (`sprite.sequence` in build_adventure.py).
Drawn 4x and averaged so the edges are soft like the painting.

Run from the adventure folder (make.py art runs it after build_walkout_poses.py):  python3 scripts/build_yawn.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw

os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CW = 318
peek = Image.open("sprites/biscuit_peek.png").convert("RGBA")
H = peek.height
shut = np.asarray(peek.crop((0, 0, CW, H))).astype(float)

NOSE = (125, 191)          # her nose in the cell (by eye on a 2.7x crop)
LINE = np.array([88, 52, 44], float)     # her lip line, the darkest warm brown near the mouth
INNER = np.array([96, 30, 34], float)    # the inside of the mouth
TONGUE = np.array([226, 128, 136], float)
FANG = np.array([246, 238, 226], float)


def soft(draw_fn, ss=4):
    big = Image.new("L", (CW * ss, H * ss), 0)
    draw_fn(ImageDraw.Draw(big), ss)
    return np.asarray(big.resize((CW, H), Image.LANCZOS)).astype(float) / 255


def yawn(open_k):
    """open_k 0..1: how wide. The mouth hangs from just under her nose."""
    a = shut.copy()
    cx, top = NOSE[0], NOSE[1] + 8
    hw, hh = 12 + 11 * open_k, 6 + 25 * open_k
    box = [cx - hw, top, cx + hw, top + hh]
    rim = soft(lambda d, s: d.ellipse([v * s for v in (box[0] - 2, box[1] - 2, box[2] + 2, box[3] + 2)], fill=255))
    hole = soft(lambda d, s: d.ellipse([v * s for v in box], fill=255))
    tongue = soft(lambda d, s: d.ellipse([v * s for v in (cx - hw * 0.62, top + hh * 0.55, cx + hw * 0.62, top + hh * 1.05)],
                                         fill=255)) * hole
    fangs = soft(lambda d, s: [d.polygon([(x * s, top * s), ((x + 2.4 * sg) * s, top * s), ((x + 1.2 * sg) * s, (top + 3 + 3 * open_k) * s)],
                                         fill=255) for x, sg in ((cx - hw * 0.55, 1), (cx + hw * 0.55, -1))]) * hole
    alpha = a[..., 3:4] / 255
    for m, col in ((rim, LINE), (hole, INNER), (tongue, TONGUE), (fangs, FANG)):
        k = m[..., None] * alpha
        a[..., :3] = a[..., :3] * (1 - k) + col * k
    return a


cells = [shut, yawn(0.45), yawn(1.0)]
sheet = np.concatenate(cells, 1).clip(0, 255).astype(np.uint8)
Image.fromarray(sheet, "RGBA").save("sprites/biscuit_yawn.png")
print("sprites/biscuit_yawn.png", sheet.shape[1], "x", sheet.shape[0], "3 cells")
