#!/usr/bin/env python3
"""Gus working something in his hands, facing us: the craft poses (`sprites/gus_work*.png`, sprite sets `work`,
`work_<prop>`).

The independent Polish Lead's round 2: every combination played his side-on tray reach with empty hands. Round 2's
fix turned the idle frame's hanging forearms a quarter turn (claws at 200%); round 3 drew forearms and fists by code
(flat tan blocks stuck out level from his hips while his drawn upper arms still hung, the polish round 4 find). Now
(polish round 4) the pose is drawn: one Gemini sheet of Gus facing us with his forearms brought forward and his hands
together at his belt (`sprites/raw/gus_v2_work_raw.png`, `scripts/prompts/gus_v2_work.txt`, $0.067, first try), its
two front-facing working figures (`USE`: fists a hand-width apart; hands closer, thumbs pressing in) read on the
sheet's own grid at his standing height by `gus_v2.py` and stood in his idle frame's cell, feet on its bottom row.
Code only adds the thing each craft makes (`PROPS`), between his hands, and lays the outer halves of his hands back
over it so his fingers hold its ends:

- the line (thread and the bread pawn), the hook (the line and the bent spork), the radio (scrubbed, then fitted with
  foil), the soap head (kneaded, then with its hair), the blade (a sheet strip wrapped round one end) and the shower
  block's steel mirror (polish round 12: held up to us while he says how it came off the wall);
- two frames that differ clearly (the hands closer and the thing worked: the knot pulled, the scrub across the
  contacts, the head squeezed, the wrap wound), played at 3 fps.

`gus_work.png` (the `work` set) is the same pose with a plain thread, for anything else worked in his hands. He faces
us throughout, so the craft's line is said to camera, and his drawn mouth (build_gus_talk.py `SETS`) moves on it.
`parts/items.py` `craft(..., prop=)` picks the set.

    python3 adventures/blackmarsh/scripts/build_work.py      (after build_gus.py, before build_gus_talk.py)
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402
sys.path.insert(0, HERE)
from gus_v2 import sheet as v2  # noqa: E402

os.chdir(os.path.join(HERE, ".."))

FW, FH = 68, 129
RAW = "sprites/raw/gus_v2_work_raw.png"
USE = [4, 5]         # the sheet's six figures, left to right: the two facing us with their hands at work
HANDS = (48, 66)     # the rows his hands and forearms can be in (cell rows), laid back over the thing held
FISTS = (55, 65)     # the rows of the fists in front of his belt
GRIP = 5             # a fist's middle, in from its inner edge

# the things worked, in the game's own inks (the pawn's bread white, the spork's plastic, the radio's case)
THREAD, THREAD_D = (214, 208, 196, 255), (150, 144, 134, 255)
WHITE, WHITE_D = (236, 234, 226, 255), (176, 174, 168, 255)
STEEL, STEEL_L, STEEL_D = (150, 156, 164, 255), (206, 212, 218, 255), (82, 88, 96, 255)
CASE, CASE_L, GREEN = (58, 60, 66, 255), (108, 110, 118, 255), (92, 138, 84, 255)
FOIL = (226, 230, 236, 255)
SOAP, SOAP_D = (226, 222, 208, 255), (182, 178, 164, 255)
HAIR, HAIR_L = (46, 36, 30, 255), (84, 68, 56, 255)


def cell(f):
    """A read figure stood in his idle frame's cell: feet on the bottom row, centred."""
    c = np.zeros((FH, FW, 4), np.uint8)
    x0 = (FW - f.shape[1]) // 2
    c[FH - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return c


def inks(f):
    """His outline: the darkest opaque pixel."""
    px = f[f[..., 3] > 0][:, :4]
    return px[np.argsort(px[:, :3].astype(int).sum(1))[0]].copy()


def hand_mask(f):
    """His hands and forearms: the skin and the outline round it, in the rows the hands are in."""
    rgb, al = f[..., :3].astype(int), f[..., 3] > 0
    skin = al & (rgb[..., 0] > 150) & (rgb[..., 1] > 100) & (rgb[..., 1] < 200) & (rgb[..., 0] - rgb[..., 1] < 70)
    m = np.zeros_like(skin)
    m[HANDS[0]:HANDS[1]] = skin[HANDS[0]:HANDS[1]]
    grown = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        grown |= np.roll(np.roll(m, dy, 0), dx, 1)
    dark = al & (rgb.sum(-1) < 200)
    return m | (grown & dark), skin


def hand_points(f):
    """The middle of each hand's grip (x, y): a hand-width (GRIP) in from the hand's inner edge (the skin nearest the
    centre in the rows of the fists, inside the torso's columns), at the fists' middle row."""
    _, skin = hand_mask(f)
    rows = slice(*FISTS)
    ys, xs = np.nonzero(skin[rows])
    ys = ys + FISTS[0]
    mid = FW // 2
    lft, rgt = (xs > 14) & (xs < mid), (xs >= mid) & (xs < FW - 14)
    y = int(round(ys[lft | rgt].mean()))
    return (int(xs[lft].max()) - GRIP, y), (int(xs[rgt].min()) + GRIP, y)


def put(f, x, y, c):
    if 0 <= y < FH and 0 <= x < FW:
        f[y, x] = c


def draw(f, rows, x0, y0, key):
    """Pixel rows ('.' is clear) at (x0, y0), each letter a colour of `key`."""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                put(f, x0 + dx, y0 + dy, key[ch])


def thread(f, xa, ya, xb, yb):
    for x in range(xa, xb + 1):
        t = (x - xa) / max(1, xb - xa)
        put(f, x, round(ya + (yb - ya) * t), THREAD)
        put(f, x, round(ya + (yb - ya) * t) + 1, THREAD_D)


# ── the props: each draws between the fists (lx, ly) and (rx, ry), frame t (0 or 1) ──
def p_thread(f, lx, ly, rx, ry, t):
    thread(f, lx, ly, rx, ry)


def p_line(f, lx, ly, rx, ry, t):
    """The thread, and the bread pawn hung from its middle on a short drop (frame 1: the knot pulled, the pawn up)."""
    thread(f, lx, ly, rx, ry)
    mx, my = (lx + rx) // 2, (ly + ry) // 2
    drop = 4 - 2 * t
    for d in range(1, drop + 1):
        put(f, mx, my + d, THREAD)
    draw(f, [".#.", "#W#", ".#.", "#WW#"[:3], "#WD#", "#WWD#", "#####"], mx - 2, my + drop + 1,
         {"#": OUT, "W": WHITE, "D": WHITE_D})


def p_hook(f, lx, ly, rx, ry, t):
    """The line, and the bent spork tied on at his right fist: a white folded V hanging below it."""
    thread(f, lx, ly, rx, ry)
    x, y = rx - 3 - t, ry + 2
    draw(f, ["#W#....", "#W#....", "#WW#...", ".#WW#.#", "..#WW#W#", "...#WWW#", "....###."], x - 4, y,
         {"#": OUT, "W": WHITE})


def radio(f, lx, ly, rx, ry, t, foil=False):
    """Shoes's little transistor radio held between the fists: its case, the speaker's dots, the dial; the contacts
    green (scrubbed with the toothpaste's white dab), or with the foil's bright strip wedged in at the top."""
    x0, y0 = (lx + rx) // 2 - 8, (ly + ry) // 2 - 6
    rows = ["#################",
            "#CCCCCCCCCCCCCCC#",
            "#CkckckckCCCLLLC#",
            "#CckckckcCCCLlLC#",
            "#CkckckckCCCLLLC#",
            "#CckckckcCCCCCCC#",
            "#CCCCCCCCCCCCCCC#",
            "#################"]
    draw(f, rows, x0, y0, {"#": OUT, "C": CASE, "c": CASE_L, "k": OUT, "L": CASE_L, "l": STEEL_L})
    if foil:
        draw(f, ["FFFF", "#FF#"], x0 + 12 - 2 * t, y0 - 2, {"F": FOIL, "#": OUT})
    else:
        draw(f, ["GG", "GW"], x0 + 13, y0 - 2, {"G": GREEN, "W": WHITE})
        put(f, rx - 4 - 2 * t, ry - 4, WHITE)          # the toothpaste dab on his scrubbing knuckle


def p_radio(f, lx, ly, rx, ry, t):
    radio(f, lx, ly, rx, ry, t)


def p_foil(f, lx, ly, rx, ry, t):
    radio(f, lx, ly, rx, ry, t, foil=True)


def head(f, lx, ly, rx, ry, t, hair=False):
    """The soap-and-paper head between the fists: a pale lump with a thumb's dent for a nose (frame 1 squeezed a
    pixel narrower and taller); with its hair, dark drain hair over the top."""
    cx, cy = (lx + rx) // 2, (ly + ry) // 2 - 1
    w, h = (6, 5) if t == 0 else (5, 6)
    for y in range(-h - 1, h + 2):
        for x in range(-w - 1, w + 2):
            r = (x / (w + 0.5)) ** 2 + (y / (h + 0.5)) ** 2
            if r <= 1.0:
                put(f, cx + x, cy + y, SOAP_D if (x > w // 2 or y > h // 2) else SOAP)
            elif r <= 1.45:
                put(f, cx + x, cy + y, OUT)
    put(f, cx, cy + 1, SOAP_D)
    if hair:
        for x in range(-w, w + 1):
            for y in range(-h - 1, -h + 3 - (abs(x) > w - 2)):
                put(f, cx + x, cy + y, HAIR if (x + y) % 3 else HAIR_L)
        put(f, cx - w - 1, cy - 1, HAIR)
        put(f, cx + w + 1, cy, HAIR)


def p_head(f, lx, ly, rx, ry, t):
    head(f, lx, ly, rx, ry, t)


def p_hair(f, lx, ly, rx, ry, t, ):
    head(f, lx, ly, rx, ry, t, hair=True)


def p_blade(f, lx, ly, rx, ry, t):
    """The hacksaw blade across his fists, teeth down, the sheet strip wound round its left end (frame 1: one more
    turn of the wrap)."""
    y = (ly + ry) // 2 - 4
    x0, x1 = lx - 1, rx + 4
    for x in range(x0, x1 + 1):
        put(f, x, y - 1, OUT)
        put(f, x, y, STEEL_L)
        put(f, x, y + 1, STEEL)
        put(f, x, y + 2, STEEL_D if x % 2 else OUT)
    put(f, x1 + 1, y, OUT)
    put(f, x1 + 1, y + 1, OUT)
    wrap = 7 + t
    for x in range(x0 - 2, x0 + wrap):
        for yy in range(y - 2, y + 4):
            put(f, x, yy, WHITE_D if (x - x0) % 3 == 0 else WHITE)
        put(f, x, y - 3, OUT)
        put(f, x, y + 4, OUT)


def p_mirror(f, lx, ly, rx, ry, t):
    """The shower block's steel mirror (polish round 12: its two lines were said over his back), held up between his
    fists like a paperback, its polished face to us: a steel plate with a light top edge, a dark lower edge, a
    screw hole in each corner and a diagonal glint that slides a pixel between the frames."""
    w, h = rx - lx + 4, 15
    x0, y0 = lx - 2, (ly + ry) // 2 - h + 3
    for y in range(h):
        for x in range(w):
            edge = x in (0, w - 1) or y in (0, h - 1)
            c = OUT if edge else STEEL_L if y == 1 else STEEL_D if y == h - 2 else STEEL
            put(f, x0 + x, y0 + y, c)
    for cx, cy in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)):
        put(f, x0 + cx, y0 + cy, STEEL_D)
    for d in range(6):                                  # the glint, a light diagonal across the polish
        put(f, x0 + 4 + t + d, y0 + 9 - d, WHITE)
        put(f, x0 + 5 + t + d, y0 + 9 - d, STEEL_L)


PROPS = {"": p_thread, "line": p_line, "hook": p_hook, "radio": p_radio, "foil": p_foil, "head": p_head,
         "hair": p_hair, "blade": p_blade, "mirror": p_mirror}


def work_frame(base, prop, t):
    """`base` (a read working figure in its cell) with the craft's thing between his hands, the outer halves of his
    hands laid back over it."""
    f = base.copy()
    (lx, ly), (rx, ry) = hand_points(base)
    PROPS[prop](f, lx, ly, rx, ry, t)
    hands, _ = hand_mask(base)
    cols = np.arange(FW)[None, :]
    back = hands & ((cols <= lx) | (cols >= rx))
    f[back] = base[back]
    return f


def main():
    global OUT
    figs = v2(RAW)
    assert len(figs) == 6, f"{RAW}: {len(figs)} figures, expected 6"
    bases = [cell(figs[i]) for i in USE]
    OUT = inks(bases[0])
    for prop in PROPS:
        name = f"sprites/gus_work{'_' + prop if prop else ''}.png"
        S.save_sheet([work_frame(bases[t], prop, t) for t in (0, 1)], name, frame_rate=3, scale=2.0)
        print(f"{name}: 2 frames of {FW} x {FH}; hands {[hand_points(b) for b in bases]}")


if __name__ == "__main__":
    main()
