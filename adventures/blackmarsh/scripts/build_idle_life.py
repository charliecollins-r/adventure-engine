#!/usr/bin/env python3
"""Small idle life for the rooms that were a still picture between actions: the cell by day and by night and the pipe
chase lit and dark (the panel's round 8: "the cell and tunnel are too still"). Everything is drawn by code from the
rooms' own colours, one sprite pixel per game pixel (the rooms are 480x270 game px; build_adventure.py draws these
at scale 2.0), so nothing is resampled and nothing new has to be painted.

  sprites/cell_dust.png    dust turning in the light under the slit window (cell and cell_night; the night filter
                           cools it): a few pale specks circling slowly, twinkling. 16 frames.
  sprites/cell_moth.png    a moth circling the caged ceiling light (day only: at night the bulb is off). 12 frames.
  sprites/door_gap.png     the yellow line under the door at night, read from cell_night.webp: steady, then a pair
                           of boots walks past outside and darkens it from left to right (the count). 24 frames.
  sprites/door_waiting.png the same line lit by day with a guard's boots standing in it, shown only while a knock
                           on the door gets an answer (the owner's ask, Dec 5 2026: "some kind of indication of when the
                           door is knockable"): still, then one boot shifts its weight. 8 frames.
  sprites/chase_steam.png  puffs of steam rising and thinning in the right-hand arch (chase; chase_dark dimmed). 12 frames.
  sprites/chase_drip.png   a drop swelling on the overhead pipe joint, falling, and splashing on the floor. 16 frames.
  sprites/shower_drip.png  a drop swelling on the shower head's face, falling past the pipe and the push button and
                           splashing at the foot of the wall (showers). 16 frames. It replaces a keyed sheet of
                           four unrelated puffs that flickered halfway down the pipe (the panel's round 13).
  sprites/chase_glow.png   the boiler's orange glow breathing on the arch floor, so the dark tunnel shows the way
                           it warns about. 8 frames.
  sprites/torch_spot.png   the pool of Kroll's torch in the night near miss (the panel's round 10): a pale yellow
                           oval, see-through, two steps of light dithered on the game grid. One frame; the generator
                           walks it from the door across the bunk to the dummy's hair with move_object.

The loops are drawn by tools/advkit (advkit.sprites.idle_loop: motes, orbit, passing_shadow, steam, drip, glow);
this script only says where each goes and with what colours. Prints each sheet's frame size and its anchor (bottom centre, in the 960x720 space: x * 2.0, y * 720/270).
Run from the adventure folder (after build_backgrounds.py): python3 scripts/build_idle_life.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit.sprites import idle_loop  # noqa: E402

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


# ── the cell ──
def dust():
    # the box under the slit window (game px): the window's bottom is at about (190, 92)
    X0, Y0, W, H = 168, 94, 44, 60
    specks = [  # (x, y) in the box, orbit radius x/y, phase, twinkle offset
        (22, 6, 2, 1, 0.0, 0), (14, 15, 3, 2, 1.3, 5), (27, 22, 2, 2, 2.1, 9), (9, 30, 3, 1, 3.7, 2),
        (20, 38, 2, 3, 0.8, 12), (31, 45, 3, 2, 4.4, 7), (13, 52, 2, 2, 5.2, 14)]
    save(idle_loop('dust', (W, H), frames=16, specks=specks), 'cell_dust', X0, Y0)


def moth():
    # round the caged light (its cage spans about game x 224-258, y 4-30)
    X0, Y0, W, H = 216, 2, 50, 34
    save(idle_loop('moth', (W, H), centre=(25, 17), radius=(21, 13), frames=12), 'cell_moth', X0, Y0)


def door_gap():
    a = room('cell_night')
    lit = (a[..., 0] > 120) & (a[..., 0] - a[..., 2] > 40)
    ys, xs = np.nonzero(lit)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    # steady, then the last six frames: the shadow of two boots going past, left to right
    frames = idle_loop('footsteps_past', a[y0:y1, x0:x1], lit[y0:y1, x0:x1], frames=24, walk=6)
    save(frames, 'door_gap', int(x0), int(y0))


def door_waiting():
    """By day: the corridor's light under the door (the night picture's own lit line, its colours) with two boots
    standing in it, someone waiting outside for a knock. Still, then the right boot shifts a pixel and back."""
    a = room('cell_night')
    lit = (a[..., 0] > 120) & (a[..., 0] - a[..., 2] > 40)
    ys, xs = np.nonzero(lit)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    base = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    m = lit[y0:y1, x0:x1]
    base[m, :3] = a[y0:y1, x0:x1][m]
    base[m, 3] = 255
    boot = np.array([34, 32, 26], np.uint8)            # the boots' shadow: the line's darkest outline colour, warmed
    w = x1 - x0
    def frame(shift):
        f = base.copy()
        for bx in (int(w * 0.38), int(w * 0.56) + shift):
            cols = slice(bx, bx + 5)
            f[:, cols][m[:, cols], :3] = boot
        return f
    save([frame(0)] * 6 + [frame(1)] * 2, 'door_waiting', int(x0), int(y0))


# ── the showers ──
def shower_drip():
    # from the shower head's face (game about x 238, y 52; the pipe runs straight down under it to the push button
    # at y 118-134) to the foot of the wall, where it splashes (the wall meets the floor at about y 214)
    X0, Y0, W, H = 234, 50, 9, 164
    save(idle_loop('drip', H, frames=16, width=W, colour=(64, 112, 118), highlight=(236, 250, 250)), 'shower_drip', X0, Y0)


# ── the pipe chase ──
def steam():
    # inside the right-hand arch (game x about 262-388, floor at about y 228)
    X0, Y0, W, H = 272, 96, 104, 130
    puffs = [(28, 0.0), (62, 0.33), (84, 0.66)]   # (x, phase in the cycle)
    save(idle_loop('steam', (W, H), puffs, frames=12), 'chase_steam', X0, Y0)


def drip():
    # from the overhead pipe joint (game about x 256, y 74) to the floor (y 216)
    X0, Y0, W, H = 252, 72, 9, 146
    save(idle_loop('drip', H, frames=16, width=W), 'chase_drip', X0, Y0)


def glow():
    # the boiler's light on the arch floor
    X0, Y0, W, H = 276, 150, 100, 80
    save(idle_loop('glow', (W, H), frames=8), 'chase_glow', X0, Y0)


def torch_spot():
    """Kroll's torch on the floor and the bunk: an oval of warm light, a brighter core inside a dimmer rim, the rim's
    edge checkered on the game grid (no soft resampled edge). Its own colour: drawn with filter "none" in the night
    cell, so the room's blue night filter leaves it yellow."""
    W, H = 36, 14                                        # a clear pixel all round the 34 x 12 oval
    yy, xx = np.mgrid[0:H, 0:W]
    d = ((xx + 0.5 - W / 2) / 17) ** 2 + ((yy + 0.5 - H / 2) / 6) ** 2
    a = np.zeros((H, W), np.uint8)
    a[d <= 1.0] = 70                                     # the rim
    a[(d > 0.78) & (d <= 1.0) & ((xx + yy) % 2 == 1)] = 0   # its edge checkered
    a[d <= 0.45] = 120                                   # the core
    img = np.zeros((H, W, 4), np.uint8)
    img[..., 0], img[..., 1], img[..., 2], img[..., 3] = 255, 236, 175, a
    save([img], 'torch_spot', 0, 0)


if __name__ == '__main__':
    torch_spot()
    dust()
    moth()
    door_gap()
    door_waiting()
    shower_drip()
    steam()
    drip()
    glow()
