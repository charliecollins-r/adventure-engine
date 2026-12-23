"""The boiler room's payoff on her own body, drawn in code (round 15, the critic: "told, not shown"). No new picture.

Reads  sprites/ida_kneel.png (the kneel, facing right, her hands forward at her knee)
       sprites/ida_idle.png  (her standing frames; the front one is frame 0)
Writes sprites/ida_tin.png (+ .json)    the kneel at the tin, one frame a beat, on a canvas 12 game pixels wider each
                                        side so a hand-held thing has room:
                                          0 knife   the knife in her glove, its blade down to the lid's rim
                                          1 knife2  the blade the other way round the rim
                                          2 open    hands over the open tin (the lid lifted)
                                          3 hold    the wax cylinder in its cotton sleeve up in her glove
                                          4 pouch   the oilskin pouch open flat in her hands
                                          5 fold    folded over
                                          6 tied    folded small and tied with its cord
       sprites/ida_press.png (+ .json)  standing, facing us, the tied pouch held to her chest with both gloves
       sprites/ida_faceplate.png (+ .json)  standing, facing us, her glove up at the faceplate's rim (the air pocket)
       sprites/odile_untie.png (+ .json)  the finale: Odile with the oilskin in her lap, tied, then open (from
                                        sprites/odile.png)
Each frame of Ida's keeps the kneel's (and the idle's) `hose` anchor, so the pose carries her hose. The generator plays these as
`play_pose` steps (one prop a frame, `sprite.sequence`), each on a mark in the voiced line.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit import sprites  # noqa: E402

PAD = 12
OUT = (20, 22, 34)            # her own outline
SUIT, SUIT_D, SUIT_L = (190, 172, 140), (150, 140, 118), (206, 195, 175)
SUIT_T = (80, 108, 104)        # the suit's teal shadow
CUFF, CUFF_D = (186, 138, 72), (120, 84, 40)
GLOVE, GLOVE_D = (211, 148, 131), (150, 100, 96)
BLADE, BLADE_L = (150, 160, 168), (215, 222, 228)
HANDLE = (70, 45, 25)
SLEEVE, SLEEVE_D = (226, 214, 184), (170, 156, 128)
WAX = (52, 40, 30)
SILK, SILK_D, SILK_L = (120, 84, 44), (78, 52, 28), (158, 116, 64)
CORD = (214, 196, 150)


def load(name):
    return np.array(Image.open(os.path.join(SCN, 'sprites', name)).convert('RGBA'))


def px(a, x, y, c):
    if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
        a[y, x] = (*c, 255)


def rect(a, x0, y0, x1, y1, fill, edge=OUT):
    """A filled box with a one-pixel outline, inclusive corners."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px(a, x, y, edge if edge and (x in (x0, x1) or y in (y0, y1)) else fill)


def glove(a, x, y):
    """A small closed glove, 3x3, its knuckle lit."""
    rect(a, x - 1, y - 1, x + 1, y + 1, GLOVE, OUT)
    px(a, x, y, GLOVE)
    px(a, x - 1, y, GLOVE_D)


KNEEL = load('ida_kneel.png')
H, W = KNEEL.shape[:2]
HAND = (53 + PAD, 49)          # the reaching glove on the widened canvas


def kneel():
    a = np.zeros((H, W + 2 * PAD, 4), np.uint8)
    a[:, PAD:PAD + W] = KNEEL
    return a


def knife(a, tip):
    hx, hy = HAND
    for d in range(3):                        # the grip in her glove
        px(a, hx + d - 1, hy - 1, HANDLE)
    x0, y0 = hx + 1, hy + 1
    n = max(abs(tip[0] - x0), abs(tip[1] - y0))
    for i in range(n + 1):
        x = round(x0 + (tip[0] - x0) * i / n)
        y = round(y0 + (tip[1] - y0) * i / n)
        px(a, x, y, BLADE_L if i < n // 2 else BLADE)
        px(a, x + 1, y, OUT)
    glove(a, hx, hy)


def cylinder(a, x, y_top):
    """The wax cylinder in its cotton sleeve, upright, 4 wide and 7 tall, the black wax showing at the top."""
    rect(a, x, y_top, x + 3, y_top + 6, SLEEVE, OUT)
    px(a, x + 1, y_top + 1, WAX)
    px(a, x + 2, y_top + 1, WAX)
    for y in range(y_top + 2, y_top + 6):
        px(a, x + 2, y, SLEEVE_D)


def pouch(a, x0, y0, w, h, tied=False):
    rect(a, x0, y0, x0 + w - 1, y0 + h - 1, SILK, OUT)
    for x in range(x0 + 1, x0 + w - 1):
        px(a, x, y0 + 1, SILK_L)
    for x in range(x0 + 1, x0 + w - 1):
        px(a, x, y0 + h - 2, SILK_D)
    if tied:
        mid = x0 + w // 2
        for y in range(y0, y0 + h):
            px(a, mid, y, CORD)
        px(a, mid + 1, y0 - 1, CORD)
        px(a, mid - 1, y0 - 1, CORD)


def tin_frames():
    hx, hy = HAND
    f = []
    a = kneel(); knife(a, (hx + 4, hy + 10)); f.append(a)            # 0 the blade down to the near rim
    a = kneel(); knife(a, (hx + 1, hy + 11)); f.append(a)            # 1 round the far side
    a = kneel(); glove(a, hx, hy + 1); f.append(a)                   # 2 hands over the open tin
    a = kneel(); cylinder(a, hx - 1, hy - 7); glove(a, hx, hy); f.append(a)                 # 3 up in her glove
    a = kneel(); pouch(a, hx - 6, hy - 1, 10, 4); glove(a, hx - 6, hy); glove(a, hx + 3, hy); f.append(a)   # 4 open flat
    a = kneel(); pouch(a, hx - 3, hy - 2, 7, 4); glove(a, hx - 3, hy); glove(a, hx + 3, hy); f.append(a)    # 5 folded
    a = kneel(); pouch(a, hx - 3, hy - 3, 7, 5, tied=True); glove(a, hx + 3, hy); f.append(a)                # 6 tied
    return f


def band(a, p0, p1, depth=4):
    """A forearm: a band `depth` pixels deep from p0 to p1, outlined top and bottom, lit along its top."""
    (x0, y0), (x1, y1) = p0, p1
    n = max(abs(x1 - x0), 1)
    for i in range(n + 1):
        x = x0 + (i if x1 > x0 else -i)
        top = round(y0 + (y1 - y0) * i / n)
        for k in range(depth + 2):
            c = OUT if k in (0, depth + 1) else (SUIT_L if k == 1 else SUIT if k < depth else SUIT_D)
            px(a, x, top + k, c)


def press_frame():
    """Her front standing frame with the forearms bent up across her to her chest, the tied pouch held there between
    her gloves, just under the breastplate."""
    a = load('ida_idle.png')[:95, :58].copy()
    a[44:64, :16] = 0          # the hanging forearms and gloves (a gap to the torso there: nothing else is cut)
    a[43:64, 42:] = 0
    for y in range(41, 45):    # close the sleeves at the elbow
        px(a, 7, y, OUT); px(a, 50, y, OUT)
    px(a, 8, 45, OUT); px(a, 49, 45, OUT)
    band(a, (9, 40), (23, 34))
    band(a, (48, 40), (35, 34))
    pouch(a, 24, 32, 11, 7, tied=True)
    for gx, gy in ((24, 36), (34, 36)):
        rect(a, gx - 2, gy - 1, gx + 1, gy + 2, GLOVE, OUT)
        px(a, gx - 1, gy + 1, GLOVE_D); px(a, gx, gy + 1, GLOVE_D)
    return a


def upright(a, p0, p1, width=4):
    """A forearm raised steeply: a span `width` pixels wide on every row from p0 (the elbow) up to p1 (the wrist),
    outlined left and right, lit on its left."""
    (x0, y0), (x1, y1) = p0, p1
    n = max(abs(y1 - y0), 1)
    for i in range(n + 1):
        y = y0 - i if y1 < y0 else y0 + i
        left = round(x0 + (x1 - x0) * i / n)
        for k in range(width + 2):
            c = OUT if k in (0, width + 1) else (SUIT_L if k == 1 else SUIT if k < width - 1 else SUIT_D if k < width else SUIT_T)
            if i >= n - 1 and 0 < k <= width:
                c = CUFF if k < width else CUFF_D        # the brass cuff at the wrist
            px(a, left + k, y, c)


def faceplate_frame():
    """Her front standing frame with her right glove up at the faceplate's rim: cracking the glass open in the
    boiler room's trapped air (and closing it again)."""
    a = load('ida_idle.png')[:95, :58].copy()
    a[43:64, 42:] = 0
    for y in range(40, 44):
        px(a, 50, y, OUT)
    upright(a, (42, 43), (36, 21), width=5)
    rect(a, 35, 15, 40, 20, GLOVE, OUT)
    px(a, 36, 19, GLOVE_D); px(a, 37, 19, GLOVE_D); px(a, 38, 19, GLOVE_D)
    px(a, 39, 16, OUT)          # a finger's line on the glass's rim
    return a


def odile_untie():
    """Odile on the launch at sunset with the oilskin in her lap: 0 tied, her hands on the cord; 1 untied and open,
    the cotton sleeve showing, the cord hanging. Her own hands are pasted back over it."""
    base = load('odile.png')
    skin = (base[..., 3] > 128) & (base[..., 0] > 170) & (base[..., 1] > 110) & (base[..., 1] < 175) & (base[..., 2] < 160)
    skin[:40] = False          # only the hands in her lap
    out = []
    a = base.copy(); pouch(a, 12, 41, 9, 6, tied=True); a[skin] = base[skin]; out.append(a)
    a = base.copy(); pouch(a, 11, 42, 11, 5)
    for x in range(14, 19):
        px(a, x, 43, SLEEVE)
    px(a, 11, 47, CORD); px(a, 10, 48, CORD); px(a, 21, 47, CORD); px(a, 22, 48, CORD)
    a[skin] = base[skin]; out.append(a)
    return out


def main():
    idle = json.load(open(os.path.join(SCN, 'sprites', 'ida_idle.json')))
    kneel_meta = json.load(open(os.path.join(SCN, 'sprites', 'ida_kneel.json')))
    hx, hy = kneel_meta['anchors']['hose'][0][0]
    frames = tin_frames()
    sprites.save_sheet(frames, os.path.join(SCN, 'sprites', 'ida_tin.png'), scale=2.0,
                       anchors={'hose': [[[hx + PAD, hy]] * len(frames)]})
    ix, iy = idle['anchors']['hose'][0][0]
    sprites.save_sheet([press_frame()], os.path.join(SCN, 'sprites', 'ida_press.png'), scale=2.0,
                       anchors={'hose': [[[ix, iy]]]})
    sprites.save_sheet([faceplate_frame()], os.path.join(SCN, 'sprites', 'ida_faceplate.png'), scale=2.0,
                       anchors={'hose': [[[ix, iy]]]})
    sprites.save_sheet(odile_untie(), os.path.join(SCN, 'sprites', 'odile_untie.png'), scale=2.0)
    print('wrote sprites/ida_tin.png (7 frames), ida_press.png, ida_faceplate.png and odile_untie.png')


if __name__ == '__main__':
    main()
