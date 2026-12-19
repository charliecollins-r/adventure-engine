#!/usr/bin/env python3
"""The deaths' little pictures, drawn in code on the game's 480x270 grid (no new pictures, no spend):

  tamsin_tumble   Tamsin going over: standing, pitched flat in the air, flat a little lower, gone (under the water).
                  Her own idle frame (facing right) turned a quarter, so every pixel is one of hers, never resampled.
                  A hero sprite set, played with play_pose sprite_set where she stands (the heron's wing, the wheel);
                  loop false: a death holds the last frame, an empty one, under the card.
  splash          the pond closing over her: a column of spray, then a ring spreading on the black water. One-shot
                  (loop false), shown with play_animation where she went in. The colours are the pond's own
                  moonlit blues.

Writes sprites/tamsin_tumble.png/.json and sprites/splash.png/.json (advkit.sprites.save_sheet sidecars).
Run from anywhere; make.py art runs it after build_sprites.py.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(SCN, '..', '..', 'tools')))
from advkit import sprites  # noqa: E402

SP = os.path.join(SCN, 'sprites')


def tumble():
    meta = json.load(open(os.path.join(SP, 'tamsin_idle.json'), encoding='utf-8'))
    fw, fh = meta['frame_width'], meta['frame_height']
    row = meta['directions'].index('right')
    sheet = np.array(Image.open(os.path.join(SP, 'tamsin_idle.png')).convert('RGBA'))
    stand = sheet[row * fh:(row + 1) * fh, 0:fw]
    ys, xs = np.nonzero(stand[..., 3])
    stand = stand[ys.min():ys.max() + 1, xs.min():xs.max() + 1]      # tight: her feet on the bottom row
    flat = np.rot90(stand, k=-1)                                       # a quarter turn clockwise: head forward (right)
    H = stand.shape[0] + 2
    W = max(stand.shape) + 24                      # room for her lying full length, nudged forward
    frames = []

    def frame(img, bottom, dx=0):
        f = np.zeros((H, W, 4), np.uint8)
        h, w = img.shape[:2]
        x0 = (W - w) // 2 + dx
        y0 = H - bottom - h
        f[y0:y0 + h, x0:x0 + w] = img
        return f
    frames.append(frame(stand, 0))
    frames.append(frame(flat, 50, dx=6))      # thrown up and over, in the air
    frames.append(frame(flat, 32, dx=10))     # coming down at the water's edge, where the splash comes up
    frames.append(np.zeros((H, W, 4), np.uint8))   # gone under
    sprites.save_sheet(frames, os.path.join(SP, 'tamsin_tumble.png'), frame_rate=5, scale=meta.get('scale', 2.0),
                       directions=['right'], loop=False)
    return W, H


def splash():
    DEEP, MID = (60, 92, 156, 255), (138, 180, 230, 255)   # moonlit water: the pond's own blues, brightened as spray
    FOAM = (226, 236, 246, 255)
    W, H = 48, 40
    cx, base = W // 2, H - 6
    frames = []
    rng = np.random.default_rng(7)
    drops = [(rng.uniform(-1, 1), rng.uniform(0.6, 1.0)) for _ in range(14)]
    for t in range(8):
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # the ring on the water: an ellipse growing outwards, foam on its near edge
        r = 3 + t * 2.6
        if t >= 1:
            d.ellipse([cx - r, base - r * 0.32, cx + r, base + r * 0.32], outline=MID if t < 6 else DEEP)
            if t < 5:
                d.arc([cx - r, base - r * 0.32, cx + r, base + r * 0.32], 10, 170, fill=FOAM)
        # the column of spray: up for three frames, then falling back as drops
        if t < 4:
            hgt = [10, 22, 26, 18][t]
            wid = [5, 7, 9, 10][t]
            for dx in range(-wid, wid + 1):          # ragged spray: each column its own height, foam on top
                h = max(2, round(hgt * (1 - abs(dx) / (wid + 1) * 0.7) * rng.uniform(0.7, 1.0)))
                d.line([(cx + dx, base), (cx + dx, base - h)], fill=MID)
                d.point((cx + dx, base - h), fill=FOAM)
        if 1 <= t < 7:
            for sx, sp in drops:
                k = t / 6
                x = cx + sx * 16 * k
                y = base - 26 * sp * (4 * k * (1 - k)) - 2
                d.point((round(x), round(y)), fill=FOAM if t < 4 else MID)
        frames.append(np.array(im))
    sprites.save_sheet(frames, os.path.join(SP, 'splash.png'), frame_rate=9, scale=2.0, loop=False)


if __name__ == '__main__':
    print('tamsin_tumble', tumble())
    splash()
    print('splash: 8 frames')
