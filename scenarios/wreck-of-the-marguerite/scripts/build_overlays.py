#!/usr/bin/env python3
"""The Wreck of the Marguerite: the rooms' changed states, as sprites cut from Gemini edits of the rooms.

    backgrounds/edit_raw/<edit>.png    a room as Gemini repainted it inside a magenta mask (backgrounds/edit_masks/,
                                       prompts in scripts/prompts/edit_<edit>.txt): the net gone, the card gone, the
                                       store and the boiler-room hatch open, the safe open.

Each edit is read on its room's own pixel grid (the grid of backgrounds/raw/<room>.png, so edit and room line up cell
for cell), compared with the room's game pixels, and only the cells that changed inside a window are kept: a patch
sprite at the room's pixel size, standing exactly where it was cut (its sidecar's anchor, read by build_scenario.py
with sheet(at=True)). Nothing outside the changed cells is drawn, so the room's own painting stays as it is.

Writes sprites/net_cleared.png, net_drift.png (the net itself, cut from the room, to drift away), card_gone.png,
store_open.png, store_empty.png, hatch_open.png, safe_open.png, and sprites/prop_spanner.png (the spanner on its
hook, from the icon).
"""
import os, sys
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
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from PIL import Image
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
GAME = (480, 270)


def low_of(raw_path, grid):
    return P.fit(P.sample(P.load(raw_path), *grid), GAME)


def patch(room, edit, name, window, threshold=36, keep=None):
    """Cut the cells of `edit` that differ from `room` inside window (x0, y0, x1, y1, in game pixels) into a sprite.
    keep(mask, low_edit, low_room) may narrow the mask further."""
    grid = P.grid_of(P.load(f'backgrounds/raw/{room}.png'))
    a = np.asarray(Image.open(f'backgrounds/source/{room}_low.png').convert('RGB')).astype(int)
    b = low_of(f'backgrounds/edit_raw/{edit}.png', grid).astype(int)[..., :3]
    x0, y0, x1, y1 = window
    d = np.abs(a - b).sum(2)
    m = np.zeros(d.shape, bool)
    m[y0:y1, x0:x1] = d[y0:y1, x0:x1] > threshold
    m = ndimage.binary_closing(m, iterations=2)
    m = ndimage.binary_fill_holes(m)
    m = ndimage.binary_opening(m, iterations=1)
    m = ndimage.binary_dilation(m, iterations=1) & (np.arange(d.shape[1])[None, :] >= x0) & \
        (np.arange(d.shape[1])[None, :] < x1) & (np.arange(d.shape[0])[:, None] >= y0) & \
        (np.arange(d.shape[0])[:, None] < y1)
    if keep:
        m &= keep(m, b, a)
    ys, xs = np.nonzero(m)
    if not len(ys):
        sys.exit(f'{name}: nothing changed in {window}')
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cell = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
    cell[..., :3] = b[by0:by1, bx0:bx1]
    cell[..., 3] = m[by0:by1, bx0:bx1] * 255
    anchor = [float(bx0 + bx1), round(by1 * 720 / 270, 3)]          # bottom-centre in 960x720 units
    S.save_sheet([cell], f'sprites/{name}.png', scale=2.0, anchor=anchor)
    print(f'{name}: {bx1 - bx0}x{by1 - by0} game px at {anchor}')
    return m, a, b


def cut(room, mask, name):
    """The room's own pixels under `mask`, as a sprite (the net, to drift away when cut)."""
    a = np.asarray(Image.open(f'backgrounds/source/{room}_low.png').convert('RGB'))
    ys, xs = np.nonzero(mask)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cell = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
    cell[..., :3] = a[by0:by1, bx0:bx1]
    cell[..., 3] = mask[by0:by1, bx0:bx1] * 255
    S.save_sheet([cell], f'sprites/{name}.png', scale=2.0, anchor=[float(bx0 + bx1), round(by1 * 720 / 270, 3)])


# the promenade: the ghost net gone, and the net itself (its pale cords) cut out to drift away
m, a, b = patch('promenade', 'promenade_net', 'net_cleared', (226, 12, 330, 84))
L = a.mean(2)
cords = m & (L > ndimage.median_filter(L, size=5) + 12)
cut('promenade', cords, 'net_drift')
# the wireless room: the Morse card gone from the wall
patch('wireless', 'wireless_card', 'card_gone', (35, 60, 110, 140))
# the engine room: the store open (its shelves; the spanner hangs on the hook as its own prop), the hatch open
m, a, b = patch('engine', 'engine_open', 'store_open', (236, 70, 390, 172))
patch('engine', 'engine_open', 'hatch_open', (390, 60, 480, 172))
# the purser's office: the safe open
patch('purser', 'purser_safe', 'safe_open', (290, 55, 462, 184))
# the spanner on its hook inside the store: the icon read small
icon = np.asarray(Image.open('items/spanner.png').convert('RGBA'))
k = max(icon.shape[:2]) / 16
sp = np.asarray(Image.fromarray(icon).resize((max(1, round(icon.shape[1] / k)), max(1, round(icon.shape[0] / k))),
                                              Image.NEAREST))
sp = S.crop_to_content(sp)
S.save_sheet([sp], 'sprites/prop_spanner.png', scale=2.0)
print('prop_spanner:', sp.shape[1], 'x', sp.shape[0])
