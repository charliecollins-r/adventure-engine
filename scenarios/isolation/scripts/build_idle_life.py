#!/usr/bin/env python3
"""Small idle life for the rooms that were a still picture between actions: the cell by day and by night and the pipe
chase lit and dark (the panel's round 8: "the cell and tunnel are too still"). Everything is drawn by code from the
rooms' own colours, one sprite pixel per game pixel (the rooms are 480x270 game px; build_scenario.py draws these
at scale 2.0), so nothing is resampled and nothing new has to be painted.

  sprites/cell_dust.png    dust turning in the light under the slit window (cell and cell_night; the night filter
                           cools it): a few pale specks circling slowly, twinkling. 16 frames.
  sprites/cell_moth.png    a moth circling the caged ceiling light (day only: at night the bulb is off). 12 frames.
  sprites/door_gap.png     the yellow line under the door at night, read from cell_night.webp: steady, then a pair
                           of boots walks past outside and darkens it from left to right (the count). 24 frames.
  sprites/chase_steam.png  puffs of steam rising and thinning in the right-hand arch (chase; chase_dark dimmed). 12 frames.
  sprites/chase_drip.png   a drop swelling on the overhead pipe joint, falling, and splashing on the floor. 16 frames.
  sprites/chase_glow.png   the boiler's orange glow breathing on the arch floor, so the dark tunnel shows the way
                           it warns about. 8 frames.

Prints each sheet's frame size and its anchor (bottom centre, in the 960x720 space: x * 2.0, y * 720/270).
Run from the scenario folder (after build_backgrounds.py): python3 scripts/build_idle_life.py
"""
import math
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
UX, UY = 2.0, 720 / 270


def room(name):
    """A room at its game-pixel size: the files are drawn 4x, so read each 4x4 block's centre."""
    return np.asarray(Image.open(os.path.join(SCN, 'backgrounds', f'{name}.webp')).convert('RGB'))[2::4, 2::4].astype(int)


def save(frames, name, x0, y0):
    """frames: list of HxWx4 uint8 arrays drawn over the game-pixel box whose top-left is (x0, y0)."""
    h, w = frames[0].shape[:2]
    sheet = np.concatenate(frames, axis=1)
    Image.fromarray(sheet, 'RGBA').save(os.path.join(SCN, 'sprites', f'{name}.png'), optimize=True)
    print(f'{name}: frame {w}x{h}, {len(frames)} columns, position ({(x0 + w / 2) * UX:g}, {(y0 + h) * UY:.1f}), scale 2.0')


def blank(w, h):
    return np.zeros((h, w, 4), np.uint8)


def put(f, x, y, rgb, a=255):
    if 0 <= x < f.shape[1] and 0 <= y < f.shape[0]:
        f[y, x] = (*rgb, a)


# ── the cell ──
def dust():
    # the box under the slit window (game px): the window's bottom is at about (190, 92)
    X0, Y0, W, H = 168, 94, 44, 60
    n = 16
    specks = [  # (x, y) in the box, orbit radius x/y, phase, twinkle offset
        (22, 6, 2, 1, 0.0, 0), (14, 15, 3, 2, 1.3, 5), (27, 22, 2, 2, 2.1, 9), (9, 30, 3, 1, 3.7, 2),
        (20, 38, 2, 3, 0.8, 12), (31, 45, 3, 2, 4.4, 7), (13, 52, 2, 2, 5.2, 14)]
    frames = []
    for i in range(n):
        f = blank(W, H)
        t = 2 * math.pi * i / n
        for x, y, rx, ry, ph, tw in specks:
            if (i + tw) % 8 == 0:          # each speck winks out for one frame in eight
                continue
            px = int(round(x + rx * math.cos(t + ph)))
            py = int(round(y + ry * math.sin(t + ph)))
            put(f, px, py, (255, 244, 214), 150)
        frames.append(f)
    save(frames, 'cell_dust', X0, Y0)


def moth():
    # round the caged light (its cage spans about game x 224-258, y 4-30)
    X0, Y0, W, H = 216, 2, 50, 34
    cx, cy, rx, ry = 25, 17, 21, 13
    n = 12
    frames = []
    for i in range(n):
        f = blank(W, H)
        t = 2 * math.pi * i / n
        x = int(round(cx + rx * math.cos(t)))
        y = int(round(cy + ry * math.sin(t) * 0.8 + 2 * math.sin(3 * t)))
        body, wing = (70, 64, 52), (150, 140, 112)
        put(f, x, y, body)
        if i % 2:                          # wings up: one pixel each side, a row above
            put(f, x - 1, y - 1, wing); put(f, x + 1, y - 1, wing)
        else:                              # wings out
            put(f, x - 1, y, wing); put(f, x + 1, y, wing)
        frames.append(f)
    save(frames, 'cell_moth', X0, Y0)


def door_gap():
    a = room('cell_night')
    lit = (a[..., 0] > 120) & (a[..., 0] - a[..., 2] > 40)
    ys, xs = np.nonzero(lit)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    box, on = a[y0:y1, x0:x1], lit[y0:y1, x0:x1]
    W, H = x1 - x0, y1 - y0
    n, walk = 24, 6                        # the last six frames: boots going past, left to right
    frames = []
    for i in range(n):
        f = blank(W, H)
        f[on, :3] = box[on]
        f[on, 3] = 255
        if i >= n - walk:
            k = i - (n - walk)
            mid = int((k + 0.5) / walk * W)
            for dx in range(-5, 6):        # the shadow of two boots on the line, a little ahead of each other
                c = mid + dx
                if 0 <= c < W and abs(dx) != 1:
                    col = on[:, c]
                    f[col, c, :3] = (box[col, c] * 0.35).astype(np.uint8)
        frames.append(f)
    save(frames, 'door_gap', int(x0), int(y0))


# ── the pipe chase ──
def steam():
    # inside the right-hand arch (game x about 262-388, floor at about y 228)
    X0, Y0, W, H = 272, 96, 104, 130
    n = 12
    puffs = [(28, 0.0), (62, 0.33), (84, 0.66)]   # (x, phase in the cycle)
    frames = []
    for i in range(n):
        f = blank(W, H)
        for px, ph in puffs:
            t = (i / n + ph) % 1.0                 # 0 at the floor, 1 gone at the top
            cy = int(H - 8 - t * (H - 24))
            cx = int(px + 6 * math.sin(2 * math.pi * (t + ph)))
            r = 3 + int(t * 7)
            alpha = int(150 * (1 - t))
            if alpha < 20:
                continue
            for dy in range(-r, r + 1):
                for dx in range(-r - 2, r + 3):
                    if (dx / (r + 2)) ** 2 + (dy / r) ** 2 <= 1 and (dx + dy + i) % 2 == 0:   # dithered, so it stays pixel art
                        put(f, cx + dx, cy + dy, (255, 214, 168), alpha)
        frames.append(f)
    save(frames, 'chase_steam', X0, Y0)


def drip():
    # from the overhead pipe joint (game about x 256, y 74) to the floor (y 216)
    X0, Y0, W, H = 252, 72, 9, 146
    n = 16
    frames = []
    water, hi = (150, 170, 182), (215, 228, 235)
    for i in range(n):
        f = blank(W, H)
        cx = 4
        if i < 9:                                  # the drop swells under the joint
            put(f, cx, 2, water)
            if i >= 3: put(f, cx, 3, water)
            if i >= 6: put(f, cx, 4, hi)
        elif i < 14:                               # it falls, faster and faster
            k = i - 9
            y = 4 + int((k + 1) ** 2 * (H - 8) / 25)
            put(f, cx, min(y, H - 3), hi); put(f, cx, min(y, H - 3) - 1, water)
        else:                                      # the splash
            k = i - 14
            put(f, cx - 1 - k, H - 2 - k, hi); put(f, cx + 1 + k, H - 2 - k, hi); put(f, cx, H - 1, water)
        frames.append(f)
    save(frames, 'chase_drip', X0, Y0)


def glow():
    X0, Y0, W, H = 276, 150, 100, 80
    n = 8
    frames = []
    for i in range(n):
        f = blank(W, H)
        k = 0.5 + 0.5 * math.sin(2 * math.pi * i / n)
        for y in range(H):
            for x in range(W):
                d = ((x - W / 2) / (W / 2)) ** 2 + ((y - H * 0.75) / (H * 0.6)) ** 2
                if d > 1 or (x + y) % 2:
                    continue
                a = int((1 - d) * (40 + 60 * k))
                if a > 8:
                    f[y, x] = (255, 120, 40, a)
        frames.append(f)
    save(frames, 'chase_glow', X0, Y0)


if __name__ == '__main__':
    dust()
    moth()
    door_gap()
    steam()
    drip()
    glow()
