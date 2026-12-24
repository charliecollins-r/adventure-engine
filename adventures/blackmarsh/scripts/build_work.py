#!/usr/bin/env python3
"""Gus working something in his hands, facing us: the craft pose (`sprites/gus_work.png`, sprite set `work`).

The independent Polish Lead's round 2: every combination (the fishing line, the hook, the radio, the soap head, the
blade's handle) played his side-on tray reach with empty hands, then he said the line in profile, so the craft read as
a mime at the air and broke Ground Rule 27 (the hero talks to camera). This draws, in whole game pixels from his own
front standing frame (`gus_idle.png`, column 0; nothing resampled, no new picture), both forearms turned up from the
elbows and across his belly, the hands meeting in front of him, with a pale cord held taut between the hands
and a knot in its middle, in three frames: level, the left hand a pixel up and the right a pixel down, then the other
way round (a knot worked and pulled tight). He faces us throughout,
so the line he says over it is said to camera, and his drawn mouth (build_gus_talk.py `work`) moves on it.

How: the idle frame's forearms (rows ELBOW down, outside the torso's columns) are lifted off; each is turned a quarter
turn about its elbow (a quarter turn is exact on a pixel grid) so the hand points in toward his middle, and laid back
on in front of the torso; the right arm is the left one's mirror image, so the two read as a pair.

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
HAND_END = 84        # one past the fingertips
TORSO = (17, 51)     # the torso's columns at the forearm's rows: the arms hang outside them


def front_frame():
    idle = np.array(Image.open("sprites/gus_idle.png").convert("RGBA"))
    assert idle.shape[1] // FW == 105 and idle.shape[0] // FH == 3, idle.shape
    return idle[:FH, :FW].copy()


def forearm(frame):
    """The viewer's-left forearm and hand (rows ELBOW..HAND_END, columns 0..TORSO[0]) as a cut-out."""
    return frame[ELBOW:HAND_END, :TORSO[0]].copy()


def paste(dst, src, x, y):
    h, w = src.shape[:2]
    region = dst[y:y + h, x:x + w]
    solid = src[..., 3] > 0
    region[solid] = src[solid]


def work_frame(base, lift_l=0, lift_r=0):
    f = base.copy()
    f[ELBOW:HAND_END, :TORSO[0]] = 0          # the hanging forearms lifted off
    f[ELBOW:HAND_END, TORSO[1]:] = 0
    arm = forearm(base)
    turned = np.rot90(arm, k=1)               # down → toward his middle (counter-clockwise: the hand points right)
    turned = turned[::-1]                     # keep the arm's lit side on top, as it was on the outside
    # drop the cut-out's empty rows and columns so it sits from the elbow inward
    a = turned[..., 3] > 0
    ys, xs = np.where(a)
    turned = turned[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    th, tw = turned.shape[:2]
    y = ELBOW - 1                             # the forearm across the belly, from the elbow's foot
    x_l = 4                                   # the elbow end under the upper arm, so the arm reads unbroken
    paste(f, turned, x_l, y - lift_l)
    paste(f, turned[:, ::-1], FW - x_l - tw, y - lift_r)
    # the thing being worked: a pale cord held taut between the hands, a knot in its middle (the T-shirt's own
    # whites, outlined in his outline): tying, wrapping, fitting
    hy_l, hy_r = y - lift_l + th // 2, y - lift_r + th // 2
    x0, x1 = x_l + tw - 1, FW - x_l - tw
    for x in range(x0, x1 + 1):
        t = (x - x0) / max(1, x1 - x0)
        yy = round(hy_l + (hy_r - hy_l) * t)
        f[yy, x] = PALE
        f[yy + 1, x] = OUTLINE
    cx = FW // 2
    cy = round((hy_l + hy_r) / 2)
    for dx, dy, c in ((-1, -1, OUTLINE), (0, -1, OUTLINE), (1, -1, OUTLINE), (-2, 0, OUTLINE), (-1, 0, PALE),
                      (0, 0, PALE), (1, 0, MID), (2, 0, OUTLINE), (-1, 1, OUTLINE), (0, 1, MID), (1, 1, OUTLINE)):
        f[cy + dy, cx + dx] = c
    return f


def colours(base):
    """His own outline and the T-shirt's two whites, read off the frame (the darkest opaque pixel, the lightest two)."""
    px = base[base[..., 3] > 0][:, :4]
    lum = px[:, :3].astype(int).sum(1)
    order = np.argsort(lum)
    return px[order[0]].copy(), px[order[-1]].copy(), px[order[int(len(order) * 0.97)]].copy()


def main():
    base = front_frame()
    global OUTLINE, PALE, MID
    OUTLINE, PALE, MID = colours(base)
    cells = [work_frame(base), work_frame(base, 1, -1), work_frame(base, -1, 1)]
    S.save_sheet(cells, "sprites/gus_work.png", frame_rate=4, scale=2.0)
    print("sprites/gus_work.png: 3 frames of", FW, "x", FH)


if __name__ == "__main__":
    main()
