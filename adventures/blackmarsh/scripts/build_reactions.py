#!/usr/bin/env python3
"""Reactions: every person answers on screen, not only in words (the owner, Dec 21 2026: "what the words say, the
screen shows"; the reaction audit: 25 of 153 answers showed the character's own reaction).

Most of what the people need is already drawn on their idle sheets (Tank's glare and laugh, Shoes's ladle and his hand
to his mouth, the CO's wand, Preacher's hand to his beard, Kroll's folded arms, Dunleavy's phone): the generator plays
those frames once on the click (`play_animation` `frames`) and keeps them out of the idle loop (`sprite.sequence`), in
`parts/reactions.py`. This script draws, in whole game pixels from the sheets that exist (no new pictures, nothing
resampled), only what no sheet has (and Ruiz's look up, from one picture):

- `sprites/chow_ruiz_r.png`: Ruiz (one frame, writing) with headroom, his head lifted two pixels, then raised to look at
  Gus over his glasses (the one Gemini sheet here, `sprites/raw/ruiz_look_raw.png`, read on its own grid), and his pen
  hand moved a pixel (a writing loop, so he isn't a statue);
- `sprites/chow_tank_r.png`: Tank's sheet with his head dipped one and two pixels (a nod), after his own 13 frames;
- `sprites/chow_tank_swing.png`: Tank standing with his right forearm (his own pixels, the standing bust's rows 50 down,
  columns 55 on) turned up from the elbow into a cocked fist by his head and his body leaning two pixels toward Gus: the blow before
  Food Fight's card (the independent panel's round 25: the card came with no blow shown), drawn on a frame PAD_R wider;
- `sprites/gus_scratch.png`: Gus's own chin scratch (the idle sheet's front frames 10-11) as a sprite set, for a beat of
  hesitation ("I am not touching Tank");
- `sprites/gus_reach.png`: Gus side-on with a hand out (the food-slot pose's frame, the slot's latch taken out of his
  hand), a sprite set for a hand to the yard fence or held out to someone,.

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


RUIZ_LOOK_RAW = "sprites/raw/ruiz_look_raw.png"   # one Gemini sheet (scripts/prompts/ruiz_look.txt, Dec 22 2026)
RUIZ_LOOK_AT = (219, 209, 6.0)   # where his frame's top-left cell sits on the raw sheet's first figure, and its cell size
RUIZ_LOOK_ROWS = 31              # the rows taken from it: his head and collar (the body below is his own frame's)


OUTLINE = (22, 18, 20)


def ruiz_look(pad):
    """His head raised to look at Gus over his glasses, read on the raw sheet's own grid (6 px a game pixel, its first
    figure laid exactly over his frame: the body below matches his to a few levels), keyed off the blue; the rows from
    `pad` above his head to the collar replace his own, the rest is his frame."""
    raw = np.asarray(Image.open(RUIZ_LOOK_RAW).convert("RGB")).astype(int)
    ox, oy, k = RUIZ_LOOK_AT
    rows = np.arange(-pad, RUIZ_LOOK_ROWS)
    ys = (oy + (rows + 0.5) * k).astype(int)
    xs = (ox + (np.arange(64) + 0.5) * k).astype(int)
    rgb = raw[ys][:, xs]
    blue = (rgb[..., 2] > 150) & (rgb[..., 0] < 90) & (rgb[..., 1] < 90)
    out = np.zeros((len(rows), 64, 4), np.uint8)
    out[..., :3] = rgb
    out[..., 3] = np.where(blue, 0, 255)
    # the outline cells the blue bled into (dark, blue-tinted) take his outline's own near-black
    tint = ~blue & (rgb[..., 2] > rgb[..., 0] + 40) & (rgb[..., 2] > rgb[..., 1] + 40)
    out[tint, :3] = OUTLINE
    return out


def ruiz():
    """Ruiz with 7 rows of headroom; frame 1 his head lifted 2 pixels (the head block, rows 0-19 of his frame, the neck
    stretched under it), frame 2 his head raised to look at Gus over his glasses (ruiz_look); frame 3 the pen hand a
    pixel up and right."""
    pad = 7
    base = pad_top(cells("chow_ruiz", 64)[0], pad)
    head = (26, pad + 0, 58, pad + 20)
    up2 = move(base, head, dy=-2)
    look = base.copy()
    look[:pad + RUIZ_LOOK_ROWS] = ruiz_look(pad)
    pen = (34, pad + 36, 54, pad + 56)
    write = move(base, pen, dx=1, dy=-1, keep=False)
    # the pen hand moved off its place: the cleared pixels fall back to the bust's own under it
    hole = (write[..., 3] == 0) & (base[..., 3] > 0)
    write[hole] = base[hole]
    out = [base, up2, look, write]
    return out, {"pad": pad, "base_columns": 1, "added": [{"from": 0, "dx": 0, "dy": -2}, {"from": RUIZ_LOOK_RAW},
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

SWING_ARM = (55, 50, 67, 79)      # Tank standing: his right forearm and fist (x0, y0, x1, y1 on chow_tank_stand.png)
SWING_LIFT, SWING_OUT, SWING_LEAN, PAD_R = 27, 3, 2, 6


def tank_swing():
    """Tank's cocked fist (above): the standing bust leaned SWING_LEAN px to his right, the forearm turned up from the
    elbow (flipped, lifted SWING_LIFT) and moved SWING_OUT out, on a frame PAD_R px wider (same height, same bottom-left, so it stands where he stands)."""
    a = np.array(Image.open("sprites/chow_tank_stand.png").convert("RGBA"))
    h, w = a.shape[:2]
    out = np.zeros((h, w + PAD_R, 4), np.uint8)
    x0, y0, x1, y1 = SWING_ARM
    arm = a[y0:y1, x0:x1][::-1].copy()     # turned up: the elbow stays at the sleeve, the fist goes up past it
    body = a.copy()
    body[y0:y1, x0:x1] = 0
    out[:, SWING_LEAN:SWING_LEAN + w] = body
    # the fist's top was the table edge's cut: rounded off (its corners cleared) and closed with his outline
    cols = np.nonzero(arm[0, :, 3])[0]
    if len(cols):
        arm[0, cols[:2]] = 0
        arm[0, cols[-2:]] = 0
        arm[1, [cols[0], cols[-1]]] = 0
        top = np.nonzero(arm[0, :, 3])[0]
        arm[0, top, :3] = OUTLINE
        for x in (cols[0], cols[-1]):
            arm[1, x] = (*OUTLINE, 255) if arm[2, x, 3] else arm[1, x]
    m = arm[..., 3] > 0
    ty, tx = y0 - SWING_LIFT, x0 + SWING_LEAN + SWING_OUT
    region = out[ty:ty + arm.shape[0], tx:tx + arm.shape[1]]
    region[m] = arm[m]
    S.save_sheet([out], "sprites/chow_tank_swing.png", frame_rate=0, scale=2.0)
    return out.shape


def gus_sets():
    idle = np.array(Image.open("sprites/gus_idle.png").convert("RGBA"))
    meta = json.load(open("sprites/gus_idle.json")) if os.path.exists("sprites/gus_idle.json") else {}
    fh = idle.shape[0] // 3                                   # three rows: down, right, up (build_gus.py)
    fw = meta.get("frame_width") or idle.shape[1] // 105   # 105 columns (build_gus.py)
    row = idle[0:fh]
    cols = [row[:, c * fw:(c + 1) * fw] for c in range(row.shape[1] // fw)]
    chin = max(cols, key=lambda c: int(((c[..., 3] > 0) != (cols[0][..., 3] > 0)).sum()))   # the hand at his chin
    front = [cols[0], chin]
    S.save_sheet(front, "sprites/gus_scratch.png", frame_rate=2, scale=2.0, loop=False)
    slot = np.array(Image.open("sprites/gus_slot.png").convert("RGBA"))
    S.save_sheet([open_hand(slot)], "sprites/gus_reach.png", frame_rate=0, scale=2.0)


def open_hand(frame):
    """The food-slot frame's hand without the slot's latch in it: past the fingertips (x 76 on, rows 62-73 of Gus's
    second drawing at his size), only skin stays, and each row of fingers gets its outline back."""
    f = frame.copy()
    box = f[62:73, 76:]
    rgb = box[..., :3].astype(int)
    skin = (box[..., 3] > 0) & (rgb[..., 0] > 150) & (rgb[..., 0] > rgb[..., 2] + 40)
    box[~skin] = 0
    from scipy import ndimage
    lab, _ = ndimage.label(f[..., 3] > 0)                 # skin specks of the latch left loose past the fingers
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if (lab[sl] == i).sum() < 12:
            f[lab == i] = 0
    for y in range(62, 73):
        xs = np.nonzero(f[y, :, 3])[0]
        if len(xs) and xs.max() + 1 < f.shape[1] and xs.max() >= 73:
            f[y, xs.max() + 1] = (*OUTLINE, 255)
    return f



def main():
    meta = {}
    for name, fn, fw in (("chow_ruiz", ruiz, 64), ("chow_tank", tank, 60)):
        out, info = fn()
        S.save_sheet(out, f"sprites/{name}_r.png", frame_rate=1.5, scale=2.0)   # as the generator draws them (sp(): 2.0)
        meta[name] = {"file": f"sprites/{name}_r.png", "frame_width": fw, "frame_height": int(out[0].shape[0]),
                      "columns": len(out), **info}
        print(name, "->", meta[name]["file"], len(out), "frames")
    gus_sets()
    print('chow_tank_swing', tank_swing())
    json.dump(meta, open(os.path.join(HERE, "reactions.json"), "w"), indent=2)
    print("scripts/reactions.json")


if __name__ == "__main__":
    main()
