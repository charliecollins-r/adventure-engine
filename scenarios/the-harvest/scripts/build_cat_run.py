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

Each frame is keyed (advkit.keying), cut out (advkit.sprites.frames), shrunk over its own pixels (advkit.sprites.shrink),
and placed in one shared cell with its lowest pixel on one row (the feet on one ground line) and its nose at the same
x (advkit.sprites.align on nose()), so the body doesn't lurch forward and back as it loops; the columns
no frame uses are trimmed, so the sprite's bottom-centre is the middle of the cat.
The sidecar json gives the generator (first_floor/containment_corridor.py) the frame size and count.

    python3 scripts/build_cat_run.py            # from scenarios/the-harvest/ (make.py art runs it)
    python3 scripts/build_cat_run.py --gif out.gif   # also a looping preview on the corridor's floor colour
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))

import numpy as np                      # noqa: E402
from PIL import Image                   # noqa: E402
from advkit import keying, sprites      # noqa: E402

RAW = os.path.join(SCN, 'sprites/raw/black_cat_run_raw.png')
OUT = os.path.join(SCN, 'sprites/black_cat_run.png')
SIDECAR = os.path.join(HERE, 'black_cat_run.json')

SIT_HEAD_PX = 68      # black-cat.png: ear tip to chin
RUN_HEAD_PX = 112     # black_cat_run_raw.png: ear tip to chin (frame 0)
ORDER = [1, 0, 4, 3, 2, 5]   # stretch, land, bunch, stretch, land, bunch
FRAME_RATE = 12       # a lively gallop: the six-frame stride in half a second


def nose(f, top=0.4):
    """The frame's anchor: (x, y) = the frontmost opaque column in the top `top` of the figure (the nose: the
    stretched frames' paws reach further, but lower down) and the row under its lowest pixel (the ground). The heads
    line up at one x and the feet on one row. advkit.sprites.head_x is no use here: a running cat's tail tip is as high
    as its ears in the stretched frames, so the top rows' centre falls between tail and head."""
    al = f[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    band = al[ys[0]: ys[0] + max(1, int((ys[-1] - ys[0] + 1) * top))]
    return float(np.nonzero(band.any(0))[0].max() + 1), float(ys[-1] + 1)


def build():
    raw = np.asarray(Image.open(RAW).convert('RGB'))
    rgb, alpha = keying.screen_key(raw)                      # blue screen, +12 despill
    figs = sprites.frames(rgb, alpha > 0.5, min_px=3000, row_height=raw.shape[0] // 4)
    if len(figs) != 6:
        raise SystemExit(f'expected 6 running cats on the sheet, found {len(figs)}')
    small = [sprites.shrink(f, SIT_HEAD_PX / RUN_HEAD_PX) for f in figs]
    ordered = [sprites.crop_to_content(small[i]) for i in ORDER]
    placed, W, H, _ = sprites.align(ordered, [nose(f) for f in ordered], pad=2)
    # align() sizes the cell for the farthest reach either side of the nose: trim the columns no frame uses (the same
    # for every frame), so the sprite's bottom-centre is the middle of the running cat
    used = np.nonzero(np.any([c[..., 3].any(0) for c in placed], axis=0))[0]
    x0, x1 = max(0, int(used.min()) - 2), min(W, int(used.max()) + 3)
    placed, W = [c[:, x0:x1] for c in placed], x1 - x0
    sheet = sprites.loop(placed, list(range(len(placed))))
    sprites.save(sheet, OUT)
    with open(SIDECAR, 'w') as f:
        json.dump({'file': 'sprites/black_cat_run.png', 'frame_width': W, 'frame_height': H,
                   'columns': len(placed), 'frame_rate': FRAME_RATE, 'order': ORDER}, f, indent=2)
        f.write('\n')
    print(f'{os.path.relpath(OUT, SCN)}: {len(placed)} frames of {W}x{H} (order {ORDER})')
    return placed, W, H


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
