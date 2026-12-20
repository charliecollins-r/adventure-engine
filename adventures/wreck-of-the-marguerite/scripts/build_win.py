#!/usr/bin/env python3
"""The Wreck of the Marguerite: the win card's picture, drawn from the finale's last moment (round 6: "the win painting
is the launch at sunset with nobody on it"). No new picture: the sunset room without its far launch
(backgrounds/source/sunset_low.png, build_rooms.py) with the finale's sprites laid on it in game pixels where the finale
leaves them (scripts/finale_spots.py): Odile on the coiled hose holding Pomme, Ida bareheaded beside her, Teo bent over
the Edison, and the Corbetts' launch alongside with Sully cap in hand. Each sprite gets the sunset view's warm
`sprite_filter` (sepia 0.25, saturate 1.1, brightness 0.92), as the game draws them.

    python3 scripts/build_win.py      # backgrounds/win_card.webp (1920x1080), read by build_adventure.py

Reads: backgrounds/source/sunset_low.png, sprites/odile_doll.png, ida_bare.png, teo.png, sully_boat_cap.png.
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import finale_spots as FS


def sunset_filter(rgb):
    """CSS sepia(0.25) saturate(1.1) brightness(0.92), per pixel (the W3C filter matrices)."""
    a = 0.25
    sep = np.array([[0.393 + 0.607 * (1 - a), 0.769 - 0.769 * (1 - a), 0.189 - 0.189 * (1 - a)],
                    [0.349 - 0.349 * (1 - a), 0.686 + 0.314 * (1 - a), 0.168 - 0.168 * (1 - a)],
                    [0.272 - 0.272 * (1 - a), 0.534 - 0.534 * (1 - a), 0.131 + 0.869 * (1 - a)]])
    s = 1.1
    sat = np.array([[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]])
    out = rgb.astype(float) @ sep.T @ sat.T * 0.92
    return np.clip(out, 0, 255).round().astype(np.uint8)


def frame(name, col=0, flip=False):
    im = np.asarray(Image.open(os.path.join(SCN, 'sprites', f'{name}.png')).convert('RGBA'))
    import json
    meta = json.load(open(os.path.join(SCN, 'sprites', f'{name}.json')))
    fw = meta['frame_width']
    cell = im[:meta['frame_height'], col * fw:(col + 1) * fw]
    return cell[:, ::-1] if flip else cell


def lay(room, cell, at):
    """A sprite with its bottom-centre at `at` (960x720 units) onto the 480x270 room."""
    x, y = round(at[0] / 2), round(at[1] * 0.375)
    h, w = cell.shape[:2]
    x0, y0 = x - w // 2, y - h
    for r in range(h):
        for c in range(w):
            yy, xx = y0 + r, x0 + c
            if 0 <= yy < room.shape[0] and 0 <= xx < room.shape[1] and cell[r, c, 3] > 0:
                room[yy, xx] = sunset_filter(cell[r, c, :3][None, None])[0, 0]
    return room


room = np.asarray(Image.open(os.path.join(SCN, 'backgrounds', 'source', 'sunset_low.png')).convert('RGB')).copy()
for name, at, kw in (('sully_boat_cap', FS.BOAT_AT, {}), ('teo', FS.TEO, {'flip': True}),
                     ('odile_doll', FS.ODILE, {}), ('ida_bare', FS.IDA, {})):
    room = lay(room, frame(name, **kw), at)
big = np.repeat(np.repeat(room, 4, 0), 4, 1)
Image.fromarray(big).save(os.path.join(SCN, 'backgrounds', 'win_card.webp'), lossless=True)
print('win card: the finale\'s last moment -> backgrounds/win_card.webp')
