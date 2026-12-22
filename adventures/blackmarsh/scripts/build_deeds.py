#!/usr/bin/env python3
"""Gus doing what his lines say (the independent panel's round 24: a deed told over him standing idle, facing us).
No new pictures: each sheet is cut, in whole game pixels, from frames he already has.

- sprites/gus_kneel_reach.png  kneeling at the bowl (gus_kneel_bail's spot), three frames: hands at his knees, an arm
  out behind the bowl (the bail frame with its cup taken out of his hand), back. The mirror goes in, or comes out, on
  the middle frame.
- sprites/gus_lift.png         kneeling at the grille (gus_saw's spot), two frames: hands on it (the saw's first frame
  with the blade's glints taken out), then the same a pixel higher as it comes out of its hole.
- sprites/gus_crouch_down.json a sprite set on the crouch (gus_crouch.png as drawn, two frames: the second a pixel
  lower, as his hands close): the hair out of the shower drain, wherever he crouches.
- sprites/gus_saw_up.png       the padlock in the pipe chase, sawn from in front of the gate with his back to us:
  take_up's closed fist with the wrapped blade across it, and the stroke (the raised arm two pixels left). The lock
  hangs above the floor's far edge, out of a standing reach side-on.
- sprites/valve_chain.png      a chain hanging from the left-hand valve wheel to hand height (a chain-wheel operator,
  as boiler rooms have for a wheel out of reach): the painted wheel sits high on the wall, past the floor's edge, so
  no reach of his could touch it. He hauls the chain on his take frames (reach, pull back), twice.

    python3 adventures/blackmarsh/scripts/build_deeds.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402

os.chdir(os.path.join(HERE, ".."))


def frames(name, w, n):
    a = np.array(Image.open(f"sprites/{name}.png").convert("RGBA"))
    return [a[:, i * w:(i + 1) * w].copy() for i in range(n)]


def light(c):
    """Pale, grey pixels: the cup's styrofoam, the blade's glints."""
    rgb = c[..., :3].astype(int)
    return (c[..., 3] > 0) & (rgb.min(axis=2) > 150) & (rgb.max(axis=2) - rgb.min(axis=2) < 40)


def shift(c, dy):
    """The cell moved `dy` rows (negative: up), the vacated rows clear."""
    out = np.zeros_like(c)
    if dy < 0:
        out[:dy] = c[-dy:]
    else:
        out[dy:] = c[:c.shape[0] - dy]
    return out


def kneel_reach():
    back, bail = frames("gus_kneel_bail", 65, 2)
    reach = bail.copy()
    reach[41:44, 54:64] = 0        # the cup's rim and walls above his fingers
    reach[44:46, 56:64] = 0        # its lower half, right of the thumb
    S.save_sheet([back, reach, back], "sprites/gus_kneel_reach.png", frame_rate=2, scale=2.0)


def lift():
    f0 = frames("gus_saw", 70, 4)[0]
    box = f0[54:64, 44:66]
    box[light(box)] = [40, 30, 30, 255]   # the blade's glints read as his knuckles' shadow
    S.save_sheet([f0, shift(f0, -1)], "sprites/gus_lift.png", frame_rate=2, scale=2.0)


def crouch_down():
    c = np.array(Image.open("sprites/gus_crouch.png").convert("RGBA"))
    low = c.copy()
    low[:-6] = shift(c, 1)[:-6]    # head and arms a pixel lower, his shoes where they stand
    S.save_sheet([c, low], "sprites/gus_crouch_down.png", frame_rate=2, scale=2.0, loop=False)


BLADE = [(40, 40, 46), (150, 156, 164), (205, 210, 216)]   # its outline, its steel, a glint


def blade(c, hx, hy, length):
    """The wrapped hacksaw blade held in his fist at (hx, hy), pointing ahead (right): a strip of sheet round the
    grip, then steel."""
    for i in range(length):
        x = hx + i
        if x >= c.shape[1]:
            break
        cloth = i < 3
        c[hy - 1, x] = (*BLADE[0], 255)
        c[hy, x] = ((222, 220, 210) if cloth else BLADE[2 if i % 5 == 2 else 1]) + (255,)
        c[hy + 1, x] = (*BLADE[0], 255)


def saw_up():
    """The padlock sawn from in front of the gate, his back to us: take_up's closed fist with the wrapped blade
    across it, and the stroke (the arm above his shoulder four pixels left, then back: two read as a twitch at play size)."""
    fist = frames("gus_take_up", 80, 2)[1]
    al = fist[..., 3] > 40
    top = next(y for y in range(al.shape[0]) if al[y].any())
    head = max(np.nonzero(al[y])[0].max() for y in range(top, top + 8))
    rows = [y for y in range(top, top + 30) if np.nonzero(al[y])[0].max() > head + 8][:8]
    fx = int(np.median([np.nonzero(al[y])[0].max() for y in rows])) - 3
    fy = int(round(sum(rows) / len(rows)))
    stroke = fist.copy()
    arm = rows[-1] + 4                        # the raised arm, above where it meets his shoulder
    part = fist[:arm, head + 2:].copy()
    stroke[:arm, head + 2:] = 0
    stroke[:arm, head - 2:head - 2 + part.shape[1]] = np.where(part[..., 3:] > 0, part, stroke[:arm, head - 2:head - 2 + part.shape[1]])
    out = []
    for c, x in ((fist.copy(), fx), (stroke, fx - 4)):
        for i in range(-9, 7):
            xx = x + i
            if not 0 <= xx < c.shape[1]:
                continue
            if abs(i) <= 2:
                c[fy, xx] = (222, 220, 210, 255)          # the strip of sheet round the grip
                continue
            for dy in (-1, 1):
                if c[fy + dy, xx, 3] == 0:
                    c[fy + dy, xx] = (*BLADE[0], 255)
            c[fy, xx] = (*BLADE[2 if i % 5 == 2 else 1], 255)
        out.append(c)
    S.save_sheet([out[0], out[1], out[0], out[1]], "sprites/gus_saw_up.png", frame_rate=4, scale=2.0, loop=False)


def valve_chain(length=103):
    """A hanging loop of chain, two strands, links alternating face-on and edge-on, 5 x `length` game pixels."""
    c = np.zeros((length, 5, 4), np.uint8)
    dark, mid, hi = (14, 12, 16, 255), (40, 36, 38, 255), (70, 62, 58, 255)   # in the tunnel's dark (the lint: the room reads 24 of 255)
    for x0 in (0, 3):
        for y in range(length):
            k = (y + (2 if x0 else 0)) % 4
            if k in (0, 1):            # a face-on link: a ring
                c[y, x0] = dark
                c[y, x0 + 1] = hi if k == 0 else mid
            else:                      # an edge-on link: one pixel
                c[y, x0] = mid if k == 2 else dark
                c[y, x0 + 1] = dark
    S.save_sheet([c], "sprites/valve_chain.png", scale=2.0)


def main():
    kneel_reach()
    lift()
    crouch_down()
    saw_up()
    valve_chain()
    print("gus_kneel_reach, gus_lift, gus_crouch_down, gus_saw_up, valve_chain")


if __name__ == "__main__":
    main()
