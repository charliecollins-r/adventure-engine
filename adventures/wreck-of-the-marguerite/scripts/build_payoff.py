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
       sprites/log_page_held.png (+ .json)  the bridge log's loose page as she holds it up (round 18)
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
WAX, WAX_L = (232, 214, 168), (250, 240, 212)   # round 19: the cylinder's own wax, cream (it read as a mauve square)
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


# Round 16 (the panel: the breastplate lamp vanished on every payoff frame): these are pose objects shown in her place,
# and a pose object draws no wearable, so the worn lamp is drawn into each frame here. She always wears it where they
# play: the boiler room is reached only down the hold, and the hold only with the lamp on.
LAMP = load('lamp_on.png')
LAMP_PIVOT = (3, 3)            # the lamp wearable's pivot (build_adventure.py)


def lamp(a, at):
    """The worn lamp, its pivot on `at` (frame pixels), drawn over the figure."""
    x0, y0 = at[0] - LAMP_PIVOT[0], at[1] - LAMP_PIVOT[1]
    for y in range(LAMP.shape[0]):
        for x in range(LAMP.shape[1]):
            if LAMP[y, x, 3]:
                px(a, x0 + x, y0 + y, tuple(int(v) for v in LAMP[y, x, :3]))


KNEEL = load('ida_kneel.png')
H, W = KNEEL.shape[:2]
HAND = (53 + PAD, 49)          # the reaching glove on the widened canvas


def kneel():
    a = np.zeros((H, W + 2 * PAD, 4), np.uint8)
    a[:, PAD:PAD + W] = KNEEL
    lamp(a, KNEEL_CHEST)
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
    """The wax cylinder in its cotton sleeve, upright, 5 wide and 8 tall. Round 19 (the polish lead: in the dim boiler
    room it read as a mauve square over her faceplate): its end is the wax's own cream with a lit glint, the cotton
    sleeve starts a row below in a shaded edge, and the sleeve's body is shaded down its right side."""
    rect(a, x, y_top, x + 4, y_top + 7, SLEEVE, OUT)
    for xx in range(x + 1, x + 4):                 # the wax end, cream, a glint at its left
        px(a, xx, y_top + 1, WAX)
    px(a, x + 1, y_top + 1, WAX_L)
    for xx in range(x + 1, x + 4):                 # the sleeve's rolled edge
        px(a, xx, y_top + 2, SLEEVE_D)
    for y in range(y_top + 3, y_top + 7):
        px(a, x + 3, y, SLEEVE_D)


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


def held_up(a):
    """Frame 3 (round 16, the panel: the cylinder was held at her knee while the line said she looked at it): the
    wax cylinder up in her glove in front of the faceplate. Round 18 (the panel: the raised arm was still a rod from
    the waist, and the near glove stayed at her knee): both forearms and gloves come off the knee (the thigh and the
    belly painted back under them), and the arm is drawn whole from the shoulder: the upper arm leaves it forward and
    down to an elbow out in front of her, a crease at the bend, and the forearm comes up from there to the glove
    holding the cylinder before the glass."""
    # (frame pixels on the widened canvas: her knee is at x 55-60 below row 50, the old elbow at about (48, 40))
    a[37:52, 47:] = 0                          # both forearms and gloves, and what they covered, from the old elbow on
    a[33:37, 57:] = 0
    for x in range(47, 61):                    # the thigh painted back: its top edge sloping down to the knee
        top = round(44 + (x - 47) * 5 / 13)    # 44 at the hip, 49 at the knee
        for y in range(top, 52):
            px(a, x, y, OUT if y == top or x == 60 else SUIT_L if y == top + 1 else SUIT if y < 50 else SUIT_D)
    for y in range(37, 46):                    # the belly above it, in the suit's shadow, its front edge outlined
        x_end = min(47 + (y - 37) // 2, 50)
        for x in range(47, x_end + 1):
            if y < round(44 + (x - 47) * 5 / 13):
                px(a, x, y, OUT if x == x_end else SUIT_T)
    # the upper arm from the shoulder forward and down to the elbow, over her side
    band(a, (44, 27), (53, 35), depth=4)
    for k in range(5):                         # the seam where it leaves the shoulder
        px(a, 43, 27 + k, OUT)
    a[52:54, 61:] = 0                          # the last of the far glove at the tin
    elbow = ["..OOO.",                         # the elbow out in front of her, rounded, its crease shaded teal
             ".OLSSO",
             "OLSSDO",
             "OSDDTO",
             "ODTTO.",
             ".OOO.."]
    pal = {'O': OUT, 'L': SUIT_L, 'S': SUIT, 'D': SUIT_D, 'T': SUIT_T}
    for dy, row in enumerate(elbow):
        for dx, ch in enumerate(row):
            if ch != '.':
                px(a, 51 + dx, 35 + dy, pal[ch])
    # round 19 (the polish lead: the cylinder and glove sat over the faceplate as one mauve block): held lower and
    # a little forward, below the glass, so the faceplate shows above it; the glove a small fist round the sleeve's foot
    # round 20 (the polish lead): the forearm shaded in the suit's three tones (lit, mid, shadow; no teal), the
    # cylinder two cells lower so it is plainly under the faceplate, and the glove a small fist under its foot, so the
    # sleeve shows its whole length in off-white (the glove over its lower half read as a mauve sleeve)
    upright(a, (54, 36), (62, 29), width=4, ramp=[SUIT_L, SUIT, SUIT_D, SUIT_D],
            crease_dark=SUIT_D)
    cylinder(a, 66, 19)
    rect(a, 65, 26, 69, 29, GLOVE, OUT)      # the fist round the sleeve's foot
    px(a, 66, 28, GLOVE_D); px(a, 67, 28, GLOVE_D)


def tin_frames():
    hx, hy = HAND
    f = []
    a = kneel(); knife(a, (hx + 4, hy + 10)); f.append(a)            # 0 the blade down to the near rim
    a = kneel(); knife(a, (hx + 1, hy + 11)); f.append(a)            # 1 round the far side
    a = kneel(); glove(a, hx, hy + 1); f.append(a)                   # 2 hands over the open tin
    a = kneel(); held_up(a); f.append(a)                              # 3 raised to her faceplate ("He spoke it here")
    a = kneel(); pouch(a, hx - 6, hy - 1, 10, 4); glove(a, hx - 6, hy); glove(a, hx + 3, hy); f.append(a)   # 4 open flat
    a = kneel(); pouch(a, hx - 3, hy - 2, 7, 4); glove(a, hx - 3, hy); glove(a, hx + 3, hy); f.append(a)    # 5 folded
    a = kneel(); pouch(a, hx - 3, hy - 3, 7, 5, tied=True); glove(a, hx + 3, hy); f.append(a)                # 6 tied
    a = kneel(); cylinder(a, hx - 1, hy - 7); glove(a, hx, hy); f.append(a)   # 7 up in her glove, read at her knee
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


CHEST = (28, 35)               # the front standing frame's chest point (sprites/ida.json chest idle[0][0])
KNEEL_CHEST = (44 + PAD, 30)   # the kneel's breastplate, side-on, read off the frame at 6x


def press_frame():
    """Her front standing frame with the forearms bent up across her, the tied pouch held there between her gloves
    under the lamp on her breastplate (round 16: held just below it, so the lamp shows)."""
    a = load('ida_idle.png')[:95, :58].copy()
    a[44:64, :16] = 0          # the hanging forearms and gloves (a gap to the torso there: nothing else is cut)
    a[43:64, 42:] = 0
    for y in range(41, 45):    # close the sleeves at the elbow
        px(a, 7, y, OUT); px(a, 50, y, OUT)
    px(a, 8, 45, OUT); px(a, 49, 45, OUT)
    lamp(a, CHEST)
    band(a, (9, 42), (23, 38))
    band(a, (48, 42), (35, 38))
    pouch(a, 24, 40, 11, 7, tied=True)
    for gx, gy in ((24, 43), (34, 43)):
        rect(a, gx - 2, gy - 1, gx + 1, gy + 2, GLOVE, OUT)
        px(a, gx - 1, gy + 1, GLOVE_D); px(a, gx, gy + 1, GLOVE_D)
    return a


def upright(a, p0, p1, width=4, ramp=None, crease_dark=None):
    """A forearm raised steeply: a span `width` pixels wide on every row from p0 (the elbow) up to p1 (the wrist),
    outlined left and right, lit down its left edge and shaded round to the teal of the suit's shadow on its right,
    with a crease every few rows (round 16, the panel: it read as a flat pale plank)."""
    (x0, y0), (x1, y1) = p0, p1
    n = max(abs(y1 - y0), 1)
    ramp = ramp or [SUIT_L, SUIT, SUIT, SUIT_D, SUIT_T, SUIT_T]
    for i in range(n + 1):
        y = y0 - i if y1 < y0 else y0 + i
        left = round(x0 + (x1 - x0) * i / n)
        crease = i % 6 == 3 and 1 < i < n - 2
        for k in range(width + 2):
            if k in (0, width + 1):
                c = OUT
            elif i >= n - 1:
                c = CUFF if k < width else CUFF_D        # the brass cuff at the wrist
            else:
                c = ramp[min(k - 1, len(ramp) - 1)]
                if crease and k > 1:
                    c = SUIT_D if c == SUIT else (crease_dark or SUIT_T)
            px(a, left + k, y, c)


def glove_up(a, x, y):
    """A glove raised to the faceplate, palm toward the glass: four fingers up (their tips at y), a thumb out to the
    left, the knuckles lit and the palm shaded, 6 wide and 7 tall from (x, y)."""
    rows = ["O.O.O.",
            "GOgOgO",
            "GgGgGO",
            "OGGGGO",
            "OgGGgO",
            "OggggO",
            ".OOOO."]
    pal = {'O': OUT, 'G': GLOVE, 'g': GLOVE_D}
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != '.':
                px(a, x + dx, y + dy, pal[ch])
    for dx in range(1, 5, 2):                 # the finger tips, lit
        px(a, x + dx, y, GLOVE)
    px(a, x - 1, y + 3, OUT); px(a, x - 1, y + 4, GLOVE); px(a, x - 2, y + 4, OUT); px(a, x - 1, y + 5, OUT)   # thumb


def faceplate_frame():
    """Her front standing frame with her right glove up at the faceplate's rim: cracking the glass open in the
    boiler room's trapped air (and closing it again). The lamp stays on her breastplate."""
    a = load('ida_idle.png')[:95, :58].copy()
    a[43:64, 42:] = 0
    for y in range(40, 44):
        px(a, 50, y, OUT)
    lamp(a, CHEST)
    upright(a, (42, 43), (36, 22), width=5)
    glove_up(a, 35, 15)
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


PAGE, PAGE_L, PAGE_D, PAGE_EDGE, PAGE_RULE = (238, 218, 167), (246, 234, 198), (204, 182, 134), (128, 104, 70), (150, 130, 150)


def log_page_held():
    """Round 18 (the panel: the loose page wasn't seen coming away in her glove): the log's loose page as she holds
    it up, shown at her glove on the grab's deed frame (layer front) and gone as the pose ends. Round 19 (the polish
    lead: with a black outline and dark ink dots, 7 by 7, it read as a die): a wider sheet, 9 by 6 game pixels, in its
    tray icon's cream (items/log_page.png) with a lit top and a shaded foot, one faint ruled line across it, a brown
    paper edge instead of her black outline, and a corner turned down."""
    rows = [".EEEEEEE.",
            "ELLLLLLDE",
            "EPPPPPPPE",
            "ERRRRRRPE",
            "EPPPPPPPE",
            ".EEEEEEE."]
    pal = {'E': PAGE_EDGE, 'L': PAGE_L, 'P': PAGE, 'D': PAGE_D, 'R': PAGE_RULE}
    a = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                px(a, x, y, pal[ch])
    return a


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
    sprites.save_sheet([log_page_held()], os.path.join(SCN, 'sprites', 'log_page_held.png'), scale=2.0)
    print('wrote sprites/ida_tin.png (8 frames), ida_press.png, ida_faceplate.png, odile_untie.png and log_page_held.png')


if __name__ == '__main__':
    main()
