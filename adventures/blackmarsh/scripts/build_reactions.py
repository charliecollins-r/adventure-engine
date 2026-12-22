#!/usr/bin/env python3
"""Reactions: every person answers on screen, not only in words (the owner, Dec 21 2026: "what the words say, the
screen shows"; the reaction audit: 25 of 153 answers showed the character's own reaction).

Most of what the people need is already drawn on their idle sheets (Tank's glare and laugh, Shoes's ladle and his hand
to his mouth, the CO's wand, Preacher's hand to his beard, Kroll's folded arms, Dunleavy's phone): the generator plays
those frames once on the click (`play_animation` `frames`) and keeps them out of the idle loop (`sprite.sequence`), in
`parts/reactions.py`. This script draws, in whole game pixels from the sheets that exist (no new pictures, nothing
resampled), only what no sheet has:

- `sprites/chow_ruiz_r.png`: Ruiz (one frame, writing) with headroom, his head lifted one and two pixels (he looks up
  over his glasses) and his pen hand moved a pixel (a writing loop, so he isn't a statue);
- `sprites/chow_tank_r.png`: Tank's sheet with his head dipped one and two pixels (a nod), after his own 13 frames;
- `sprites/gus_scratch.png`: Gus's own chin scratch (the idle sheet's front frames 10-11) as a sprite set, for a beat of
  hesitation ("I am not touching Tank");
- `sprites/gus_reach.png`: Gus side-on with a hand out (the food-slot pose's frame), a sprite set for a hand to the
  yard fence or held out to someone.

Each new sheet gets a sidecar (`advkit.sprites.save_sheet`); build_mouths.py draws the talking mouths on the `_r`
sheets (a point for each new drawing), and the bases build_props.py wrote are kept in `sprites/source/`.
`scripts/reactions.json` lists what each extended sheet added.

    python3 adventures/blackmarsh/scripts/build_reactions.py      (after build_props.py and build_gus.py, before build_mouths.py)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
from advkit import sprites as S  # noqa: E402

os.chdir(ROOT)


def cells(name, fw):
    """The base sheet's frames: fresh from build_props.py at sprites/<name>.png (moved to sprites/source/ once read, so
    the game folder holds only the sheets it shows), else the copy kept there by the last run."""
    here, kept = f"sprites/{name}.png", f"sprites/source/{name}.png"
    if os.path.exists(here):
        os.makedirs("sprites/source", exist_ok=True)
        os.replace(here, kept)
    a = np.array(Image.open(kept).convert("RGBA"))
    return [a[:, i * fw:(i + 1) * fw].copy() for i in range(a.shape[1] // fw)]


def pad_top(cell, n):
    out = np.zeros((cell.shape[0] + n,) + cell.shape[1:], np.uint8)
    out[n:] = cell
    return out


def move(cell, box, dx=0, dy=0, keep=True):
    """`cell` with the pixels in box (x0, y0, x1, y1) moved by (dx, dy): drawn over what is there; with keep the old
    place keeps its pixels (a stretched neck under a lifted head), else it is cleared first."""
    x0, y0, x1, y1 = box
    out = cell.copy()
    part = cell[y0:y1, x0:x1].copy()
    if not keep:
        out[y0:y1, x0:x1] = 0
    m = part[..., 3] > 0
    ty, tx = y0 + dy, x0 + dx
    region = out[ty:ty + part.shape[0], tx:tx + part.shape[1]]
    region[m] = part[m]
    return out


def ruiz():
    """Ruiz with 3 rows of headroom; frames 1-2 his head lifted 1 and 2 pixels (the head block, rows 0-19 of his
    frame, the neck stretched under it); frame 3 the pen hand a pixel up and right."""
    pad = 3
    base = pad_top(cells("chow_ruiz", 64)[0], pad)
    head = (26, pad + 0, 58, pad + 20)
    up1 = move(base, head, dy=-1)
    up2 = move(base, head, dy=-2)
    pen = (34, pad + 36, 54, pad + 56)
    write = move(base, pen, dx=1, dy=-1, keep=False)
    # the pen hand moved off its place: the cleared pixels fall back to the bust's own under it
    hole = (write[..., 3] == 0) & (base[..., 3] > 0)
    write[hole] = base[hole]
    out = [base, up1, up2, write]
    return out, {"pad": pad, "base_columns": 1, "added": [{"from": 0, "dx": 0, "dy": -1}, {"from": 0, "dx": 0, "dy": -2},
                                                            {"from": 0, "dx": 0, "dy": 0}]}


def tank():
    """Tank's 13 frames, then his head (rows 1-25, the beard's foot) dipped 1 and 2 pixels into his collar: a nod."""
    fr = cells("chow_tank", 60)
    head = (17, 0, 44, 26)
    d1 = move(fr[0], head, dy=1, keep=False)
    d2 = move(fr[0], head, dy=2, keep=False)
    for d, n in ((d1, 1), (d2, 2)):   # the collar the beard came off stays the shirt's
        hole = (d[..., 3] == 0) & (fr[0][..., 3] > 0)
        hole[:22] = False     # only the collar and shoulders under the beard, never the old head's outline
        d[hole] = fr[0][hole]
    return fr + [d1, d2], {"pad": 0, "base_columns": 13, "added": [{"from": 0, "dx": 0, "dy": 1}, {"from": 0, "dx": 0, "dy": 2}]}


def gus_sets():
    idle = np.array(Image.open("sprites/gus_idle.png").convert("RGBA"))
    fw, fh = 80, 124
    front = [idle[0:fh, c * fw:(c + 1) * fw] for c in (10, 11)]
    S.save_sheet(front, "sprites/gus_scratch.png", frame_rate=2, scale=2.0, loop=False)
    slot = np.array(Image.open("sprites/gus_slot.png").convert("RGBA"))
    S.save_sheet([slot], "sprites/gus_reach.png", frame_rate=0, scale=2.0)


def main():
    meta = {}
    for name, fn, fw in (("chow_ruiz", ruiz, 64), ("chow_tank", tank, 60)):
        out, info = fn()
        S.save_sheet(out, f"sprites/{name}_r.png", frame_rate=1.5, scale=2.0)   # as the generator draws them (sp(): 2.0)
        meta[name] = {"file": f"sprites/{name}_r.png", "frame_width": fw, "frame_height": int(out[0].shape[0]),
                      "columns": len(out), **info}
        print(name, "->", meta[name]["file"], len(out), "frames")
    gus_sets()
    json.dump(meta, open(os.path.join(HERE, "reactions.json"), "w"), indent=2)
    print("scripts/reactions.json")


if __name__ == "__main__":
    main()
