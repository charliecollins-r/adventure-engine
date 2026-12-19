#!/usr/bin/env python3
"""The corridor cat running off: sprites/raw/black_cat_run_raw.png → sprites/black_cat_run.png + scripts/black_cat_run.json.

The owner's Gemini sheet is six right-facing gallop frames on pure blue, 2 columns x 3 rows. In reading order:
    0 gathered, front paws reaching down     1 stretched flat out
    2 gathered, front paws landing           3 stretched, tail up
    4 bunched, all four paws under           5 bunched, all four paws under
The loop alternates the gallop's three shapes, so no two neighbouring frames are alike:
    stretch (1) → land (0) → bunch (4) → stretch (3) → land (2) → bunch (5)

Scale: the sitting cat (sprites/black-cat.png, 184 px tall frames, drawn at sprite scale 0.19 in the corridor) has a
head 68 px from ear tip to chin; the running cat's is 112 px on the raw sheet. A running cat is lower and longer than a
sitting one, so the sheets are matched on the head (the same cat, the same size), not on overall height, and the run
is drawn at the same sprite scale (0.19) as the sitting cat.

advkit.sprites.run_sheet does the work: each frame keyed (advkit.keying), cut out, shrunk over its own pixels by the
head ratio, placed in one shared cell with its lowest pixel on one row (the feet on one ground line) and its nose at
the same x (nose_xy), so the body doesn't lurch forward and back as it loops; the columns no frame uses are trimmed, so
the sprite's bottom-centre is the middle of the cat. This script only declares the cat.
The sidecar json gives the generator (first_floor/containment_corridor.py) the frame size and count.

    python3 scripts/build_cat_run.py            # from adventures/the-harvest/ (make.py art runs it)
    python3 scripts/build_cat_run.py --gif out.gif   # also a looping preview on the corridor's floor colour
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))

from PIL import Image                   # noqa: E402
from advkit import sprites              # noqa: E402

RAW = os.path.join(SCN, 'sprites/raw/black_cat_run_raw.png')
OUT = os.path.join(SCN, 'sprites/black_cat_run.png')
SIDECAR = os.path.join(HERE, 'black_cat_run.json')

SIT_HEAD_PX = 68      # black-cat.png: ear tip to chin
RUN_HEAD_PX = 112     # black_cat_run_raw.png: ear tip to chin (frame 0)
ORDER = [1, 0, 4, 3, 2, 5]   # stretch, land, bunch, stretch, land, bunch
FRAME_RATE = 12       # a lively gallop: the six-frame stride in half a second


def build():
    raw = Image.open(RAW).convert('RGB')
    try:
        run = sprites.run_sheet(raw, (SIT_HEAD_PX, RUN_HEAD_PX), measure='head', order=ORDER, anchor='nose',
                                out=OUT, sidecar=SIDECAR, file='sprites/black_cat_run.png', count=6,
                                row_height=raw.height // 4, frame_rate=FRAME_RATE)
    except ValueError as e:
        raise SystemExit(str(e))
    W, H = run['frame_width'], run['frame_height']
    print(f'{os.path.relpath(OUT, SCN)}: {run["columns"]} frames of {W}x{H} (order {ORDER})')
    return run['cells'], W, H


def gif(placed, W, H, path, backdrop=(46, 40, 34)):
    """A looping preview at 3x on a flat backdrop, at the sprite's frame rate."""
    frames = []
    for c in placed:
        im = Image.new('RGBA', (W, H), (*backdrop, 255))
        im.alpha_composite(Image.fromarray(c))
        frames.append(im.convert('RGB').resize((W * 3, H * 3), Image.NEAREST))
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=round(1000 / FRAME_RATE), loop=0)
    print(f'preview: {path}')


if __name__ == '__main__':
    placed, W, H = build()
    if '--gif' in sys.argv:
        gif(placed, W, H, sys.argv[sys.argv.index('--gif') + 1])
