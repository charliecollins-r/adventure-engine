#!/usr/bin/env python3
"""The win card's picture: the game's own last shot, drawn as the player just saw it (advkit.cover.room_as_played).

Polish round 2 (the Polish Lead: "the win card picture leaves Nell out and reverses the staging"): the card used its
own painting, the fire on the left and a boat on the right with nobody on the bar. Now it is the river as the finale
ends: the driftwood fire burning on the bar with its white smoke going up, the launch run in to the shallows off the
bar's near end (LAUNCH_BEACH) with the boatman waving, and Nell at the water a step left of its bow (MEET_AT), facing it.
The smoke is the room's two puff emitters (view.particles, which room_as_played doesn't draw) drawn here once, round
pixel puffs on the game grid that grow as they rise, from a fixed seed, so a rerun gives the same picture.

Reads adventure.json (run after build_adventure.py: make.py's adventure step) and writes backgrounds/win.webp at
480x270, one pixel per game pixel (the card scales it up with hard pixels)."""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)


def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, '../../..'))


sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit.cover import room_as_played  # noqa: E402

# the finale's last positions (build_adventure.py LAUNCH_BEACH, MEET_AT)
LAUNCH_BEACH = (352, 440)
MEET_AT = (226, 508, 'right')
ZOOM = 2                          # 1920x1080; one game pixel is 4x4 picture pixels
GRID = 4


def smoke(img, rng):
    """The signal smoke: a column of round puffs from the fire up past the canopy, as the river's two emitters draw it
    (the near one 7-10 units across over the fire, the high one 13-17 and wider, both growing as they rise), in the
    smoke's off-white at their opacity, each puff a disc of whole game pixels."""
    a = np.asarray(img.convert('RGBA')).astype(np.float32)
    H, W = a.shape[:2]
    col = np.array([238, 238, 234], np.float32)

    def puff(cx, cy, d, op):
        r = d / 2 * ZOOM
        gx0, gx1 = int((cx * ZOOM - r) // GRID), int((cx * ZOOM + r) // GRID) + 1
        gy0, gy1 = int((cy * 0.75 * ZOOM - r) // GRID), int((cy * 0.75 * ZOOM + r) // GRID) + 1
        for gy in range(gy0, gy1):
            for gx in range(gx0, gx1):
                px, py = gx * GRID + GRID / 2, gy * GRID + GRID / 2
                if (px - cx * ZOOM) ** 2 + (py - cy * 0.75 * ZOOM) ** 2 <= r * r:
                    y0, x0 = gy * GRID, gx * GRID
                    if 0 <= y0 < H and 0 <= x0 < W:
                        blk = a[y0:y0 + GRID, x0:x0 + GRID, :3]
                        a[y0:y0 + GRID, x0:x0 + GRID, :3] = blk * (1 - op) + col * op

    # the high column first (behind), from the canopy down to the fire's plume, then the near one over the fire
    for _ in range(120):
        t = rng.random()
        y = 360 - t * 320
        x = 536 + (rng.random() - 0.5) * (40 + 50 * t) + 10 * np.sin(t * 9)
        puff(x, y, rng.uniform(13, 17) * (1 + 0.6 * t), 0.22)
    for _ in range(90):
        t = rng.random()
        y = 505 - t * 205
        x = 534 + (rng.random() - 0.5) * (20 + 20 * t) + 4 * np.sin(t * 7)
        puff(x, y, rng.uniform(7, 10) * (1 + 1.0 * t), 0.28)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB')


def main():
    adv = json.load(open(os.path.join(SCN, 'adventure.json'), encoding='utf-8'))
    objs = {o['id']: o for o in adv['objects']}
    objs['launch_wave']['position'] = {'x': LAUNCH_BEACH[0], 'y': LAUNCH_BEACH[1]}   # where its run ends
    state = {'flags': {'smoke': 'true', 'launch_here': 'true', 'snake_gone': 'true'},
             'states': {'driftwood': 'lit'},
             'visible': {'signal_fire': True, 'launch_wave': True, 'snake': False, 'anona': False,
                         'launch': False, 'launch_look': False, 'launch_foam': False,
                         'river_egret': False, 'river_egret2': False}}
    img = room_as_played(adv, 'river', state, hero={'at': MEET_AT[:2], 'facing': MEET_AT[2], 'sprite_set': 'idle'},
                         zoom=ZOOM, root=SCN)
    img = smoke(img, np.random.default_rng(1953))
    # polish round 5 (the Polish Lead: the card's picture came out soft): saved at one pixel per game pixel (the
    # centre of each GRID block; everything above is drawn in whole blocks), so the card draws it scaled UP with the
    # game's hard pixels (a browser keeps `image-rendering: pixelated` for upscaling only: the 1920 picture shrunk
    # to the card was smoothed)
    a = np.asarray(img.convert('RGB'))[GRID // 2::GRID, GRID // 2::GRID]
    img = Image.fromarray(np.ascontiguousarray(a))
    img.save(os.path.join(SCN, 'backgrounds', 'win.webp'), lossless=True)
    print('wrote backgrounds/win.webp (the finale\'s last shot)')


if __name__ == '__main__':
    main()
