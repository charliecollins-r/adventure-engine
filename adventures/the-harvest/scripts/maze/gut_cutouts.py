#!/usr/bin/env python3
"""The Gut's one cut-out: the Heart Valve standing open, cut pixel for pixel from backgrounds/maze/source/maze_valve_open.webp
(the same painting as maze_valve_closed.webp with the leaflets folded back) into sprites/maze_gut_valve_open.png.
gut.py shows it over the shut painting once the colony pries the valve open (`gut_valve_open`), fading in.

    cd adventures/the-harvest && python3 scripts/maze/gut_cutouts.py

No generated picture: an oval round the valve ring, feathered at its edge so it melts into the shut painting.
Where it sits on the 960x720 stage is VALVE below (gut.py imports it), so the numbers live in one place.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(SCN, 'backgrounds/maze/source/maze_valve_open.webp')
OUT = os.path.join(SCN, 'sprites/maze_gut_valve_open.png')

# the valve ring on the 960x720 stage: left, top, right, bottom
BOX = (306, 132, 654, 592)


def valve():
    """{"x", "y", "scale"}: the cut-out's bottom-centre on the stage and its scale (stage units per painting pixel)."""
    w = Image.open(SRC).size[0]
    return {"x": (BOX[0] + BOX[2]) / 2, "y": BOX[3], "scale": round(960 / w, 4)}


def main():
    im = Image.open(SRC).convert('RGBA')
    W, H = im.size
    sx, sy = W / 960, H / 720
    box = (round(BOX[0] * sx), round(BOX[1] * sy), round(BOX[2] * sx), round(BOX[3] * sy))
    crop = im.crop(box)
    cw, ch = crop.size
    mask = Image.new('L', (cw, ch), 0)
    pad = 10
    ImageDraw.Draw(mask).ellipse((pad, pad, cw - pad, ch - pad), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(5))
    crop.putalpha(Image.fromarray(np.minimum(np.asarray(mask), np.asarray(crop.split()[3]))))
    crop.save(OUT, optimize=True)
    print(f'wrote {os.path.relpath(OUT, SCN)} ({cw}x{ch}), stage {valve()}')


if __name__ == '__main__':
    main()
