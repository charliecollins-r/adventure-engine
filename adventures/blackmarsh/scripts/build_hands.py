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
PALM_AT = (1, 32)
PREACHER_PALM = [".oooo..",
        "oLoLo..",
        "oLoLoo.",
        "oLLLLo.",
        "oLMMLo.",
        "oMMMMo.",
        "oMMDMo.",
        ".oMMDo.",
        ".oMDDoo",
        "..oDDMo"]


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
    ink = {"o": tuple(px[np.argsort(lum)[0]]), "L": tuple(skin[int(len(skin) * 0.9)]), "M": tuple(skin[len(skin) // 2]),
           "D": tuple(skin[int(len(skin) * 0.15)])}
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


def main():
    figs = v2(RAW)
    assert len(figs) == 6, f"{RAW}: {len(figs)} figures, expected 6"
    eat = cell(figs[EAT])
    S.save_sheet([eat, bite(eat)], "sprites/gus_eat.png", frame_rate=2, scale=2.0)
    S.save_sheet([cell(figs[READ])], "sprites/gus_read.png", frame_rate=0, scale=2.0)
    S.save_sheet([cell(figs[PENCIL])], "sprites/gus_pencil.png", frame_rate=0, scale=2.0, loop=False)
    S.save_sheet([palm(figs[PALM])], "sprites/gus_palm.png", frame_rate=1, scale=2.0, loop=False)
    pp = preacher_palm()
    S.save_sheet([pp], "sprites/preacher_palm.png", frame_rate=0, scale=2.0)
    print("gus_eat 2, gus_read, gus_pencil, gus_palm, preacher_palm; heights",
          [int((f[..., 3] > 0).any(1).sum()) for f in figs[:4]])


if __name__ == "__main__":
    main()
