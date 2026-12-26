#!/usr/bin/env python3
"""Gus's hands at their deeds, from one drawn sheet (polish round 6), and Preacher's palm on the wire.

The independent Polish Lead's round 6: one chin-stroke frame stood in for three deeds (the oatmeal eaten with the
spork at his beard, "I read it twice" with nothing in his hand, "I tuck the pencil behind my ear" with his hand at his
chin), and at the fence his hand was a curled reach over Preacher's body while Preacher's fingers stayed hooked in the
wire. One Gemini sheet of Gus with the model sheet attached (`sprites/raw/gus_v2_deeds6_raw.png`,
`scripts/prompts/gus_v2_deeds6.txt`, $0.067, first try), read on its own grid at his standing height by `gus_v2.py`:

- `sprites/gus_eat.png` (set `eat`): facing us, the styrofoam bowl at his chest and the spork at his lips; the second
  frame his head dipped a pixel to it (a bite);
- `sprites/gus_read.png` (set `read`): facing us, a sheet of paper held in both hands, his head bowed to it;
- `sprites/gus_pencil.png` (set `pencil`): facing us, his hand tucking the pencil behind his ear;
- `sprites/gus_palm.png` (set `palm`): the take set's arm held out at the height of Preacher's hands, its curled hand
  swapped for the sheet's flat upright palm (the side-on figure's hand, same grid and inks), pressed to the wire;
- `sprites/preacher_palm.png`: Preacher's still frame with his near hand opened flat and lifted onto the wire to meet
  Gus's (drawn in his own inks), shown in his place for the beat (parts/reactions.py `also`/`instead_of`).

The sheet's two seated knock figures went unused: the knock is played lying on the bunk (build_bed_poses.py).

    python3 adventures/blackmarsh/scripts/build_hands.py      (after build_take.py and build_people.py, before build_gus_talk.py)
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

RAW = "sprites/raw/gus_v2_deeds6_raw.png"
FW, FH = 68, 129            # his facing-us cell (the idle frame's, build_work.py's)
EAT, READ, PENCIL, PALM = 0, 1, 2, 3     # the sheet's figures, left to right (4 and 5: the seated knock, unused)
BITE_ROWS = 30              # the bite: his head (the rows above this) a pixel lower on the second eat frame
# the palm: the side-on figure's hand (its columns HAND_COLS, rows from its top) laid on the take frame's arm, its wrist
# row HAND_WRIST on the take frame's forearm at TAKE_WRIST (column, row); the take frame's own hand (columns from
# TAKE_WRIST's) cleared first
HAND_COLS, HAND_WRIST = (44, 55), 24
TAKE_WRIST = (81, 80)
# Preacher's near hand (sprite px of his 41x108 frame): the hooked hand's box, cleared, and the flat palm drawn with
# its top-left at PALM_AT, fingers up
OLD_HAND = (1, 38, 10, 48)
SUIT_BELOW = 12             # rows down to his jumpsuit under the hand, copied up where the hand was
FACE = (14, 8, 27, 22)      # his face's box: the palm's skin inks
# Polish round 7 (the independent panel: "Preacher's hand reads small and dark, more fist than palm"): a bigger open
# hand, four fingers apart and the thumb out, in his lighter skin inks, a column further out onto the wire
PALM_AT = (0, 37)   # polish round 7: level with the middle of his palm on film (was 31, six game px high)
PREACHER_PALM = ["..o.o.o..",
                 ".oLoLoLo.",
                 ".oLoLoLo.",
                 "ooLoLoLo.",
                 "oLoLLLLo.",
                 "oLLLLLMo.",
                 ".oLLLMMo.",
                 "..oLMMDo.",
                 "..oMMDDoo",
                 "..oMDDDMo"]


def cell(f):
    """A figure stood in his facing-us cell: feet on the bottom row, centred."""
    c = np.zeros((FH, FW, 4), np.uint8)
    x0 = (FW - f.shape[1]) // 2
    c[FH - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return c


def bite(f):
    g = f.copy()
    top = int(np.nonzero((f[..., 3] > 0).any(1))[0].min())
    g[top:top + BITE_ROWS + 1] = 0
    g[top + 1:top + BITE_ROWS + 1] = f[top:top + BITE_ROWS]
    return g


def palm(side):
    take = np.array(Image.open("sprites/gus_take.png").convert("RGBA"))
    t = take[:, :take.shape[1] // 2].copy()
    wx, wy = TAKE_WRIST
    t[:, wx:] = 0
    hand = side[:, HAND_COLS[0]:HAND_COLS[1]]
    rows = np.nonzero((hand[..., 3] > 0).any(1))[0]
    top, bot = rows.min(), rows.max()
    dy = wy - HAND_WRIST
    for y in range(top, bot + 1):
        for x in range(hand.shape[1]):
            if hand[y, x, 3] and 0 <= y + dy < t.shape[0] and wx + x < t.shape[1]:
                t[y + dy, wx + x] = hand[y, x]
    return t


def preacher_palm():
    a = np.array(Image.open("sprites/preacher.png").convert("RGBA"))
    f = a[:, :41].copy()
    px = f[f[..., 3] > 0][:, :3].astype(int)
    lum = px.sum(1)
    face = f[FACE[1]:FACE[3], FACE[0]:FACE[2]]
    fp = face[face[..., 3] > 0][:, :3].astype(int)
    skin = fp[(fp[:, 0] > fp[:, 1]) & (fp[:, 1] > fp[:, 2]) & (fp[:, 0] < 175) & (fp.sum(1) > 110) & (fp.sum(1) < 330)]
    skin = skin[np.argsort(skin.sum(1))]
    # the palm's inside is lighter than the back of a hand (polish round 7: in his face's inks it read as a dark fist)
    lit = tuple(int(min(255, v * 1.35)) for v in skin[int(len(skin) * 0.9)])
    ink = {"o": tuple(px[np.argsort(lum)[0]]), "L": lit, "M": tuple(skin[int(len(skin) * 0.9)]),
           "D": tuple(skin[len(skin) // 2])}
    x0, y0, x1, y1 = OLD_HAND
    body = f[..., 3] > 0
    src = f.copy()
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not body[y, x]:
                continue
            # the hand off: nothing past his side; on him, his jumpsuit (and the wire over it) from below the hand
            below = src[y + SUIT_BELOW, x]
            f[y, x] = (0, 0, 0, 0) if x <= 3 or not below[3] else below
    px0, py0 = PALM_AT
    for dy, row in enumerate(PREACHER_PALM):
        for dx, ch in enumerate(row):
            if ch != ".":
                f[py0 + dy, px0 + dx] = (*ink[ch], 255)
    return f


# Polish round 7 (the independent panel: "Danny..." and "I fold it twice" were written standing idle, the read frame
# right after showing the sheet): writing it, the read frame with the pencil stub in his right hand (the viewer's
# right) on the sheet, its tip moving along a line of his writing, two frames; the lines grow as he writes
WRITE_INK = {"o": (58, 46, 40), "y": (214, 170, 64), "w": (226, 196, 150), "g": (70, 70, 74)}
WRITE_LINE = (96, 100, 112)
WRITE_ROWS = (38, 40, 42)          # the sheet's ruled lines of writing (read frame px), from x WRITE_X
WRITE_X = 25


def pencil(f, tip):
    """The stub from his right hand up and left to `tip` (x, y) on the sheet: graphite tip, bare wood, yellow, outlined."""
    x, y = tip
    for k, ch in enumerate("gwyyyyy"):
        px, py = x + k, y + k
        if k >= 2:                                      # two pixels thick, outlined above and below
            f[py - 1, px] = (*WRITE_INK["o"], 255)
            f[py + 1, px + 1] = (*WRITE_INK["o"], 255)
            f[py, px + 1] = (*WRITE_INK["y"], 255)
        f[py, px] = (*WRITE_INK[ch], 255)
    return f


def writing(read, end):
    """The read frame's sheet with his three lines on it, the last one written as far as column `end`."""
    f = read.copy()
    for r, row in enumerate(WRITE_ROWS):
        stop = end if r == len(WRITE_ROWS) - 1 else WRITE_X + 12
        for x in range(WRITE_X, stop):
            if (x + r) % 4 != 3:                      # word gaps
                f[row, x] = (*WRITE_LINE, 255)
    return f


def write_frames(read):
    """gus_write: the letter written, two frames (the pencil a column along each time), the writing on the sheet."""
    return [pencil(writing(read, end), (end, WRITE_ROWS[-1] - 1)) for end in (33, 35)]


def main():
    figs = v2(RAW)
    assert len(figs) == 6, f"{RAW}: {len(figs)} figures, expected 6"
    eat = cell(figs[EAT])
    S.save_sheet([eat, bite(eat)], "sprites/gus_eat.png", frame_rate=2, scale=2.0)
    S.save_sheet([cell(figs[READ])], "sprites/gus_read.png", frame_rate=0, scale=2.0)
    S.save_sheet(write_frames(cell(figs[READ])), "sprites/gus_write.png", frame_rate=3, scale=2.0)
    S.save_sheet([writing(cell(figs[READ]), WRITE_X + 12)], "sprites/gus_read_letter.png", frame_rate=0, scale=2.0)   # read over, written
    S.save_sheet([cell(figs[PENCIL])], "sprites/gus_pencil.png", frame_rate=0, scale=2.0, loop=False)
    S.save_sheet([palm(figs[PALM])], "sprites/gus_palm.png", frame_rate=1, scale=2.0, loop=False)
    pp = preacher_palm()
    S.save_sheet([pp], "sprites/preacher_palm.png", frame_rate=0, scale=2.0)
    print("gus_eat 2, gus_read, gus_write 2, gus_read_letter, gus_pencil, gus_palm, preacher_palm; heights",
          [int((f[..., 3] > 0).any(1).sum()) for f in figs[:4]])


if __name__ == "__main__":
    main()
