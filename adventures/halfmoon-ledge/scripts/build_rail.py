#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: Over the Rail, staged (polish round 7, Dec 26 2026). The reviewer: "I lean out over the
rail to wave her off. The wind takes my cap, then my footing." played over him standing upright with his hands clasped
at his chest, the cap on to the card; and the rail warning's "both hands on the rail" read as praying hands. One
Gemini sheet (sprites/raw/keeper_rail.png, prompts/keeper_rail.txt, $0.067, first try) read on its own pixel grid at
the step that makes his cap the width of his cap on the game's own sheets, never resampled. Run from anywhere (make.py
art runs it after build_sprites.py).

Reads:  sprites/raw/keeper_rail.png   3x3: his fists on the rail; leaning out waving (two swings, the cap on); the
                                      cap gone (his arm up, waving, clutching at the air); toppling head first; the
                                      cap alone
        sprites/keeper_idle.png       his cap's width on the game's sheets (the scale the sheet is read at)
Writes (each with its sidecar, advkit.sprites.save_sheet):
  sprites/keeper_rail_grip.png        his fists on the rail at his belt, leaning into the wind (the warning)
  sprites/keeper_rail_wave.png        two frames: leaning out over the rail, the front arm up waving her off
  sprites/keeper_rail_capless.png     two frames: the cap gone, his hand up clutching after it
  sprites/keeper_rail_topple.png      toppling head first over the rail (held under the card)
  sprites/prop_cap_blown.png          his knitted cap alone, blown off on "takes my cap" (move_object)
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
d = HERE
while os.path.dirname(d) != d and not os.path.isdir(os.path.join(d, 'tools', 'advkit')):
    d = os.path.dirname(d)
sys.path.insert(0, os.path.join(d, 'tools'))
from advkit import pixgrid as P, sprites as S
from scipy import ndimage
os.chdir(SCN)

OUTLINE = (24, 20, 30)

def grid_figures(path, rows, cols, min_px=150):
    """Each piece of a keyed sheet given to the grid cell its centre falls in (build_sprites.py's reading)."""
    rgb, mask = S.keyed(path)
    lab, _ = ndimage.label(mask)
    H, W = mask.shape
    cellmask = {}
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        own = lab[sl] == i
        if own.sum() < min_px:
            continue
        cy = (sl[0].start + sl[0].stop) / 2; cx = (sl[1].start + sl[1].stop) / 2
        m = cellmask.setdefault((int(cy * rows // H), int(cx * cols // W)), np.zeros_like(mask))
        m[sl] |= own
    out = {}
    for key, m in cellmask.items():
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        out[key] = (sl, m[sl])
    return rgb, out

def head_width(rgba):
    """The widest run of the figure in its top 12% (the cap)."""
    al = rgba[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    top = al[ys[0]:ys[0] + max(2, int((ys[-1] - ys[0]) * 0.12))]
    return max(int(np.ptp(np.nonzero(r)[0])) + 1 for r in top if r.any())

def fringe(cell):
    """Blue-screen blend read at the figure's edge: repainted as the dark outline (build_sprites.py's fringe)."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    blue = (c[..., 3] > 0) & (rgb[..., 2] - rgb[..., :2].max(2) > 55) & (rgb[..., 2] > 90)
    c[blue, :3] = OUTLINE
    return S.no_key_blue(c)

rgb, figs = grid_figures('sprites/raw/keeper_rail.png', 3, 3)
GRIP, WAVE_A, CAPLESS_UP, WAVE_B, CAPLESS_WAVE, CLUTCH, TOPPLE, CAP = (
    figs[k] for k in ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 2)))
idle = np.asarray(Image.open('sprites/keeper_idle.png').convert('RGBA'))
fw = idle.shape[1] // 2
side = idle[idle.shape[0] // 3:2 * idle.shape[0] // 3, :fw]        # the side-on row (directions down, right, up)
CAP_W = head_width(S.crop_to_content(side))                        # his cap's width side-on, in game pixels
raw_cap = head_width(S.rgba(rgb, *GRIP))
step = raw_cap / CAP_W
grid = P.grid_of(rgb.astype(np.uint8), step)

def read(piece):
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    return fringe(S.crop_to_content(P.cells(crop, grid, off=(sl[0].start, sl[1].start))))

grip, wave_a, wave_b = read(GRIP), read(WAVE_A), read(WAVE_B)
capless, clutch, topple, cap = read(CAPLESS_WAVE), read(CLUTCH), read(TOPPLE), read(CAP)
# the hands point of the grip (its front fist: the right-most skin, for the pose-hands lint)
sk = (grip[..., 3] > 0) & (grip[..., 0].astype(int) > 150) & (grip[..., 0].astype(int) > grip[..., 2].astype(int) + 40)
ys, xs = np.nonzero(sk)
front = xs >= xs.max() - 6
hand = [int(round(xs[front].mean())), int(round(ys[front].mean()))]
S.save_sheet([grip], 'sprites/keeper_rail_grip.png', scale=2.0, frame_rate=0, directions=['right'],
             anchors={'hands': [[hand]]})
cells, _, _ = S.cells([wave_a, wave_b], anchor='feet', pad=1)
S.save_sheet(cells, 'sprites/keeper_rail_wave.png', scale=2.0, frame_rate=4, directions=['right'])
cells, _, _ = S.cells([capless, clutch], anchor='feet', pad=1)
S.save_sheet(cells, 'sprites/keeper_rail_capless.png', scale=2.0, frame_rate=4, directions=['right'])
S.save_sheet([topple], 'sprites/keeper_rail_topple.png', scale=2.0, frame_rate=0, directions=['right'], loop=False)
S.save_sheet([cap], 'sprites/prop_cap_blown.png', scale=2.0)
print('step', round(step, 3), 'cap', CAP_W, 'grip', grip.shape[:2], 'wave', wave_a.shape[:2], 'topple', topple.shape[:2],
      'cap', cap.shape[:2], 'hand', hand)
