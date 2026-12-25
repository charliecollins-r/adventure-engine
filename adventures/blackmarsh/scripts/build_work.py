#!/usr/bin/env python3
"""Gus working something in his hands, facing us: the craft poses (`sprites/gus_work*.png`, sprite sets `work`,
`work_<prop>`).

The independent Polish Lead's round 2: every combination played his side-on tray reach with empty hands, then he said
the line in profile. Round 2's fix turned the idle frame's hanging forearms a quarter turn, so the spread fingers
pointed in across his belly: at 200% (the Polish Lead's round 3) the hands read as claws, every craft held the same
white cord "like handcuffs", and the three frames hardly moved. Now (polish round 3), in whole game pixels on his own
front standing frame (`gus_idle.png`, column 0; nothing resampled, no new picture):

- the hanging forearms are lifted off and drawn again by code, coming forward from the elbows (a band of his own skin
  tones read off the forearm, lit on top, shaded underneath, in his outline) to two closed fists at his belt, the
  size of the idle frame's hands;
- between the fists, the thing each craft makes (`PROPS`): the line (thread and the bread pawn), the hook (the line
  and the bent spork), the radio (scrubbed, then fitted with foil), the soap head (kneaded, then with its hair) and the
  blade (a sheet strip wrapped round one end);
- two frames that differ clearly: the hands two pixels apart in height and the thing worked (the knot pulled, the
  scrub across the contacts, the head squeezed, the wrap wound), played at 3 fps.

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

os.chdir(os.path.join(HERE, ".."))

FW, FH = 68, 129
ELBOW = 61           # the arm's first row below the elbow (the upper arm, rows 49-60, stays hanging from the sleeve)
WRIST = 71           # the forearm's last row above the hand (its colours are read from rows ELBOW..WRIST)
HAND_END = 84        # one past the fingertips
TORSO = (17, 51)     # the torso's columns at the forearm's rows: the arms hang outside them
HAND_Y = 64          # the fists' middle row, at his belt
FIST_X = (22, FW - 1 - 22)   # the fists' middle columns
ELBOW_X = (7, FW - 1 - 7)    # where each forearm starts, under the upper arm

FIST = [".#####..",
        "#LLLLL#.",
        "#S#S#S##",
        "#SSSSSL#",
        "#SSSSSS#",
        "#DSSSDD#",
        ".######."]

# the things worked, in the game's own inks (the pawn's bread white, the spork's plastic, the radio's case)
THREAD, THREAD_D = (214, 208, 196, 255), (150, 144, 134, 255)
WHITE, WHITE_D = (236, 234, 226, 255), (176, 174, 168, 255)
STEEL, STEEL_L, STEEL_D = (150, 156, 164, 255), (206, 212, 218, 255), (82, 88, 96, 255)
CASE, CASE_L, GREEN = (58, 60, 66, 255), (108, 110, 118, 255), (92, 138, 84, 255)
FOIL = (226, 230, 236, 255)
SOAP, SOAP_D = (226, 222, 208, 255), (182, 178, 164, 255)
HAIR, HAIR_L = (46, 36, 30, 255), (84, 68, 56, 255)


def front_frame():
    idle = np.array(Image.open("sprites/gus_idle.png").convert("RGBA"))
    assert idle.shape[1] // FW == 105 and idle.shape[0] // FH == 3, idle.shape
    return idle[:FH, :FW].copy()


def inks(base):
    """His outline (the darkest opaque pixel) and three skin tones read off the left forearm (no orange)."""
    px = base[base[..., 3] > 0][:, :4]
    outline = px[np.argsort(px[:, :3].astype(int).sum(1))[0]].copy()
    fa = base[ELBOW:WRIST, 2:TORSO[0] - 1]
    sk = fa[(fa[..., 3] > 0) & (fa[..., :3].astype(int).sum(-1) > 250)]
    order = np.argsort(sk[:, :3].astype(int).sum(1))
    return outline, sk[order[len(order) // 6]].copy(), sk[order[len(order) // 2]].copy(), sk[order[int(len(order) * 0.9)]].copy()


def put(f, x, y, c):
    if 0 <= y < FH and 0 <= x < FW:
        f[y, x] = c


def draw(f, rows, x0, y0, key):
    """Pixel rows ('.' is clear) at (x0, y0), each letter a colour of `key`."""
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch != ".":
                put(f, x0 + dx, y0 + dy, key[ch])


def forearm(f, x0, y0, x1, y1):
    """A forearm coming forward from the elbow (x0, y0) to the wrist (x1, y1): a band of skin 7 px thick at the elbow,
    5 at the wrist, lit on top and shaded underneath, outlined above and below."""
    step = 1 if x1 >= x0 else -1
    n = abs(x1 - x0)
    for i in range(n + 1):
        x, t = x0 + i * step, i / max(1, n)
        cy, h = round(y0 + (y1 - y0) * t), round(3.4 - 1.2 * t)
        top, bot = cy - h, cy + h
        for yy in range(top, bot + 1):
            put(f, x, yy, SK_L if yy <= top + 1 else SK_D if yy >= bot - 1 else SK)
        put(f, x, top - 1, OUT)
        put(f, x, bot + 1, OUT)


def fist(f, cx, cy, mirror=False):
    rows = [r[::-1] for r in FIST] if mirror else FIST
    draw(f, rows, cx - 3 - (1 if mirror else 0), cy - 3, {"#": OUT, "L": SK_L, "S": SK, "D": SK_D})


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


PROPS = {"": p_thread, "line": p_line, "hook": p_hook, "radio": p_radio, "foil": p_foil, "head": p_head,
         "hair": p_hair, "blade": p_blade}


def work_frame(base, prop, t):
    f = base.copy()
    f[ELBOW:HAND_END, :TORSO[0]] = 0          # the hanging forearms lifted off
    f[ELBOW:HAND_END, TORSO[1]:] = 0
    ly, ry = HAND_Y - 2 * t, HAND_Y           # frame 1: his left fist two pixels up
    lx, rx = FIST_X
    forearm(f, ELBOW_X[0], HAND_Y, lx - 3, ly)
    forearm(f, ELBOW_X[1], HAND_Y, rx + 3, ry)
    PROPS[prop](f, lx, ly, rx, ry, t)
    fist(f, lx, ly)
    fist(f, rx, ry, mirror=True)
    return f


def main():
    global OUT, SK_D, SK, SK_L
    base = front_frame()
    OUT, SK_D, SK, SK_L = inks(base)
    for prop in PROPS:
        name = f"sprites/gus_work{'_' + prop if prop else ''}.png"
        S.save_sheet([work_frame(base, prop, 0), work_frame(base, prop, 1)], name, frame_rate=3, scale=2.0)
        print(f"{name}: 2 frames of {FW} x {FH}")


if __name__ == "__main__":
    main()
