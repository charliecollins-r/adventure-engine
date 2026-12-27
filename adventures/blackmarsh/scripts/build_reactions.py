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
sys.path.insert(0, HERE)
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


GLARE_HEAD = (16, 0, 46, 27)    # x0, y0, x1, y1: his crown to the beard's foot, shoulder to shoulder
EYE_DARK = (40, 24, 20)


def tank():
    """Tank's 13 frames, then his head (rows 1-25, the beard's foot) dipped 1 and 2 pixels into his collar: a nod."""
    fr = cells("chow_tank", 60)
    head = (17, 0, 44, 26)
    # polish round 4: the sheet's third sitting drawing (the glare's fist on his chest, frames 7-8) has another man's
    # face (jowly, squinting, nearly beardless), so the glare flickered between two people. Its head is his first
    # drawing's (the same box the nod moves), its eyes narrowed by code: the whites inked over in the eyes' own dark.
    glare = fr[7].copy()
    x0, y0, x1, y1 = GLARE_HEAD
    glare[y0:y1, x0:x1] = fr[0][y0:y1, x0:x1]
    eyes = glare[9:15, 20:40]
    white = (eyes[..., 3] > 0) & (eyes[..., :3].min(-1) > 170)
    eyes[white] = (*EYE_DARK, 255)
    fr[7], fr[8] = glare, glare.copy()
    d1 = move(fr[0], head, dy=1, keep=False)
    d2 = move(fr[0], head, dy=2, keep=False)
    for d, n in ((d1, 1), (d2, 2)):   # the collar the beard came off stays the shirt's
        hole = (d[..., 3] == 0) & (fr[0][..., 3] > 0)
        hole[:22] = False     # only the collar and shoulders under the beard, never the old head's outline
        d[hole] = fr[0][hole]
    return fr + [d1, d2], {"pad": 0, "base_columns": 13, "added": [{"from": 0, "dx": 0, "dy": 1}, {"from": 0, "dx": 0, "dy": 2}]}

# Tank's blow before Food Fight's card, in two frames from his standing frame (no new picture): the independent panel's
# round 26 found the round-25 swing a pasted block of forearm with no hand or upper arm, thrown from a table-width
# away. Now his right arm is his own: the hanging sleeve turned out from the shoulder as the upper arm, his forearm
# (its own pixels, the standing bust's rows 44 down) bent up from the elbow with a fist by his head (cocked), then
# straight out at shoulder height with the fist leading (the punch); the fists are drawn in his forearm's own three
# skin tones. The generator walks him (the cocked frame) along the table to Gus before the punch lands.
SWING_EXT = 58                    # px of frame added on his right for the arm
SWING_FOREARM = 24                # forearm px kept (elbow to wrist)


def _tank_arm():
    """His standing frame split into body and right forearm, plus the sleeve and forearm turned to point right and
    his skin's three tones (dark, mid, light)."""
    a = np.array(Image.open("sprites/chow_tank_stand.png").convert("RGBA"))
    h, w = a.shape[:2]
    body, arm = a.copy(), np.zeros_like(a)
    for y in range(44, h):
        gap = [x for x in range(50, w) if a[y, x, 3] == 0]      # the gap between his side and his hanging arm
        e = gap[0] if gap and y >= 52 else 55
        arm[y, e:] = a[y, e:]
        body[y, e:] = 0
        if body[y, e - 1, 3]:
            body[y, e - 1, :3] = OUTLINE
    fore = arm[44:h, 50:w]
    cols = np.nonzero(fore[..., 3].any(0))[0]
    fore = fore[:, cols.min():cols.max() + 1]
    sleeve = a[26:47, 52:w].copy()
    sleeve[..., 3] = np.where(sleeve[..., 3] > 0, 255, 0)
    skin = fore[fore[..., 3] > 0][:, :3].astype(int)
    lum = skin @ np.array([0.3, 0.59, 0.11])
    order = np.argsort(lum)
    tones = [tuple(int(c) for c in skin[order[int(len(order) * q)]]) for q in (0.15, 0.5, 0.85)]
    return a, body, fore, np.rot90(sleeve, 1)[::-1], np.rot90(fore, 1)[::-1], tones


def _fist(wd, ht, tones, side):
    """A closed fist in `tones`: knuckles lit toward the blow (side: pointing right) or up (from the front), the
    fingers' creases across it, outlined."""
    f = np.zeros((ht, wd, 4), np.uint8)
    yy, xx = np.mgrid[0:ht, 0:wd]
    m = ((xx - (wd - 1) / 2) / (wd / 2)) ** 4 + ((yy - (ht - 1) / 2) / (ht / 2)) ** 4 <= 1.0
    dark, mid, light = ((*t, 255) for t in tones)
    f[m] = mid
    if side:
        f[m & (xx > wd * 0.62)] = light
        f[m & (yy > ht * 0.78)] = dark
        for y in (int(ht * 0.32), int(ht * 0.52), int(ht * 0.72)):
            f[y, int(wd * 0.35):wd - 2] = dark
        f[2:int(ht * 0.6), int(wd * 0.22)] = dark            # the thumb's edge over the fingers
    else:
        f[m & (yy < ht * 0.4)] = light
        f[m & (xx > wd * 0.78)] = dark
        for x in (int(wd * 0.32), int(wd * 0.52), int(wd * 0.72)):
            f[1:int(ht * 0.45), x] = dark
    edge = np.zeros_like(m)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        edge |= m & ~np.roll(np.roll(m, dy, 0), dx, 1)
    f[edge] = (*OUTLINE, 255)
    return f


def _over(dst, src, x, y):
    """`src` drawn over `dst` with its top-left at (x, y), clipped to `dst`."""
    sy0, sx0 = max(0, -y), max(0, -x)
    sy1, sx1 = min(src.shape[0], dst.shape[0] - y), min(src.shape[1], dst.shape[1] - x)
    if sy1 <= sy0 or sx1 <= sx0:
        return
    part = src[sy0:sy1, sx0:sx1]
    m = part[..., 3] > 0
    dst[y + sy0:y + sy1, x + sx0:x + sx1][m] = part[m]


def tank_swing():
    """chow_tank_swing.png (the fist cocked by his head, his upper arm out from the shoulder, leaning back a pixel) and
    chow_tank_punch.png (the arm straight out at shoulder height, leaning in four): both on a frame SWING_EXT wider on
    his right, his body at the same place in it as in his standing frame plus the lean (so the generator can place
    them by his standing anchor)."""
    a, body, fore, sleeve_h, fore_h, tones = _tank_arm()
    h, w = a.shape[:2]
    out = {}
    for kind, lean in (("swing", 1), ("punch", 5)):
        f = np.zeros((h, w + SWING_EXT, 4), np.uint8)
        b = body.copy()
        if kind == "punch":                       # the hanging sleeve goes up with the arm: his side closed with outline
            b[26:47, 55:w] = 0
            for y in range(26, 47):
                xs = np.nonzero(b[y, :, 3])[0]
                if len(xs):
                    b[y, xs.max(), :3] = OUTLINE
            _over(f, b, lean, 0)
            sy = 27
            _over(f, sleeve_h, lean + 50, sy)
            fx = lean + 50 + sleeve_h.shape[1] - 2
            fa = fore_h[:, :SWING_FOREARM]
            _over(f, fa, fx, sy + (sleeve_h.shape[0] - fa.shape[0]) // 2)
            _over(f, _fist(12, 12, tones, True), fx + fa.shape[1] - 2, sy + (sleeve_h.shape[0] - 12) // 2)
        else:
            _over(f, b, lean, 0)
            sy = 24
            _over(f, sleeve_h, lean + 50, sy)
            ex = lean + 50 + sleeve_h.shape[1] - fore.shape[1] + 1
            _over(f, fore[:SWING_FOREARM][::-1], ex, sy + sleeve_h.shape[0] - SWING_FOREARM + 2)
            _over(f, _fist(12, 11, tones, False), ex, sy + sleeve_h.shape[0] - SWING_FOREARM - 9)
        S.save_sheet([f], f"sprites/chow_tank_{kind}.png", frame_rate=0, scale=2.0)
        out[kind] = f.shape
    return out


# Kroll seen at night (the independent panel's round 26: the night face is a 5-pixel sliver in the door window, so the
# push-in showed a vertical slit): he bends to the food slot and his face fills its opening: his duty cap and its dark
# brim, his mirrored lenses, nose and moustache, lit by the night (the corridor's blue above, his torch warm from below).
NIGHT_SLOT = (406, 133, 424, 152)       # the night door's food slot, game px of cell_night.webp (x0, y0, x1, y1)
# Round 30 (the independent panel's round 29: read at twice the density, its pixels were half the door's at the 3x push,
# "pasted from another game"; round 28 had found the face read off his sheet at the game's density a smudge): drawn by
# hand on the game's own grid, one pixel per game pixel, inside the slot's opening (the rows and columns of NIGHT_SLOT;
# the opening's slant cuts the chin), in the colours the twice-density face had (the night cell's grade, the torch's
# warm chin), so at the 3x push its pixels are the door's and it still reads: cap, brim, two lenses with a glint each,
# the nose's light, the moustache.
# Round 31 (the independent panel's round 30: "flat grey skin, two black goggle eyes and a brown mouth patch, unlit by the
# torch, reads more raccoon than man"): his own face as his portrait has it, warm skin and his mirrored aviators (teal
# lenses with the torch's streak and a glint in each, not black holes), the moustache, and the torch he holds low
# lighting his chin and the right side of his face warmer than the left.
KROLL_SLOT_FACE = ["..................",
                   "..................",
                   "..CCCCC...........",
                   "..CCCCCCCCC.......",
                   "..CCCCCCCCCCCCC...",
                   "..BBBBBBBBBBBBBBB.",
                   "..dsssssssssssssd.",
                   "..dkkkkksSskkkkkd.",
                   "..dkrrLksNskgrLkd.",
                   "..dkrLLkSNSkrLLkd.",
                   "..dskLkSSNSSkLkSd.",
                   "..dsSkSSSNNSSkShd.",
                   "..dsSSSSNNNSSSShd.",
                   "..dSSSmMMMMmSShhd.",
                   "..dsSWWmMMmWWhhhd.",
                   "..dsWWWWWWWWWhhhd.",
                   "...dsWWWWWWWWhhd..",
                   "....dsWWWWWWhhd...",
                   ".................."]
# Round 32 (the independent panel's round 31: warm, but "a flat bright icon at 3x", the brightest thing in the night
# cell, "a pasted emoji"): graded into the night: the forehead in the brim's shadow, the skin a step down, the lenses
# near-black with one glint (on the torch's side), the torch's warm light only on the chin and moustache, and its rim
# on the slot's lower lip (SLOT_LIP_INK, the lip's painted light pixels below the opening).
KROLL_SLOT_INK = {"C": (34, 38, 52), "B": (14, 14, 18), "d": (30, 22, 24), "s": (66, 50, 48), "S": (98, 72, 60),
                  "N": (122, 90, 70), "k": (10, 10, 12), "L": (16, 20, 24), "r": (26, 32, 36), "g": (196, 214, 210),
                  "m": (84, 54, 32), "M": (50, 30, 18), "W": (146, 102, 68), "h": (182, 130, 84), ".": (12, 14, 26)}
SLOT_LIP_INK = (150, 108, 72)   # the torch's rim on the slot's lip, mixed half with the lip's own grey
assert all(len(r) == 18 for r in KROLL_SLOT_FACE)


def kroll_slot():
    bg = np.asarray(Image.open("backgrounds/cell_night.webp").convert("RGB"))[2::4, 2::4].astype(int)
    x0, y0, x1, y1 = NIGHT_SLOT
    region = bg[y0:y1, x0:x1]
    # the slot's opening: the light panel inside its dark frame (the painting's flat hatch, flood-filled from its middle)
    from scipy import ndimage
    light = region.sum(2) >= 190
    lab, _ = ndimage.label(light)
    hole = lab == lab[(y1 - y0) // 2, (x1 - x0) // 2]
    assert hole.shape == (len(KROLL_SLOT_FACE), len(KROLL_SLOT_FACE[0])), "kroll_slot: the face is drawn for the slot's size"
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    for y, row in enumerate(KROLL_SLOT_FACE):
        for x, ch in enumerate(row):
            if hole[y, x]:
                out[y, x] = (*KROLL_SLOT_INK[ch], 255)
    # the lip under the opening: the painting's light pixels below the hole, warmed by the torch held under it
    below = np.zeros_like(hole)
    for x in range(hole.shape[1]):
        ys = np.nonzero(hole[:, x])[0]
        below[(ys.max() + 1 if len(ys) else 0):, x] = True
    lip = below & (region.mean(2) >= 95)
    out[lip, :3] = np.round((region[lip] + np.array(SLOT_LIP_INK)) / 2).astype(np.uint8)
    out[lip, 3] = 255
    S.save_sheet([out], "sprites/kroll_slot_night.png", frame_rate=0, scale=2.0)
    return out.shape, ((x0 + x1) / 2 * 2, y1 * 720 / 270)


# The cornbread's tray slid across Tank's table (the independent panel's round 26: the deal was told over a reach at
# the dish cart): a steel tray in the table's light, a square of cornbread on it, drawn in code (game px). Round 27:
# a real tray, 30x9 (it was 16x6, narrower than his hand), its cornbread the size of the piece Tank is eating (a top
# face, a darker side, a crumb), seen a little from above like the table: a rim, the tray's well, a front lip.
TRAY = ["..oooooooooooooooooooooooooo..",
        ".oWWWWWWWWWWWWWWWWWWWWWWWWWWo.",
        "oWllllllcYYYYYYYYYYcllllllllmo",
        "oWlllllcYYYYYYYYYYcyllllllllmo",
        "oWllllcYYYYYYYYYYcyyllllllllmo",
        "oWlllllyyyyyyyyyyyylllYlllllmo",
        "oWlllllsssssssssssslllllllllmo",
        "ommmmmmmmmmmmmmmmmmmmmmmmmmmmo",
        ".oooooooooooooooooooooooooooo."]
# Round 31 (the independent panel's round 30: the bare tray "a flat light-grey slab brighter than the table, it reads as
# a UI bar"): the steel in the table's own light, its hue and a step under its value (the chow table's top reads about
# (155, 205, 193)): the rim's highlight just over the table, the well under it, the front lip darker again, and the bare
# well shaded inside its far rim and left wall ("i"), with a dull sheen toward the light ("h").
TRAY_INK = {"o": (28, 42, 46), "W": (196, 228, 220), "l": (128, 172, 164), "m": (88, 120, 116),
            "y": (178, 118, 40), "Y": (236, 188, 84), "c": (150, 98, 34), "s": (104, 142, 136),
            "i": (104, 142, 136), "h": (146, 190, 182)}


# Tank's stack (the independent panel's round 28: "a stack of cornbread in front of him donated by everyone with sense",
# and his table was bare): three squares of the tray's cornbread piled a pixel off true, a top face and each square's
# side with a darker seam between them, in the same inks. Stateless, always on his table (parts/chow_hall.py).
STACK = ["...cYYYYYYYc...",
         "..cYYYYYYYcy...",
         ".cYYYYYYYcyy...",
         ".yyyyyyyyyyyc..",
         ".cccccccccccc..",
         "..yyyyyyyyyyyy.",
         "..cccccccccccc.",
         ".yyyyyyyyyyyy..",
         ".cccccccccccc.."]


def _ink(rows):
    f = np.zeros((len(rows), len(rows[0]), 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in TRAY_INK:
                f[y, x] = (*TRAY_INK[ch], 255)
    return f


# The tray once Tank has had its square (the independent panel's round 29: "Tank eats a square while the tray keeps
# its own"): the same tray with its well bare, a crumb and a smear of the cornbread's grease left where it sat.
TRAY_EMPTY = [r.replace("Y", "l").replace("c", "l").replace("s", "l").replace("y", "l") for r in TRAY]
TRAY_EMPTY[4] = TRAY_EMPTY[4][:9] + "y" + TRAY_EMPTY[4][10:]
TRAY_EMPTY[5] = TRAY_EMPTY[5][:14] + "cy" + TRAY_EMPTY[5][16:]
TRAY_EMPTY[2] = TRAY_EMPTY[2][:2] + "i" * 26 + TRAY_EMPTY[2][28:]           # the far rim's shadow in the well
for _r in range(3, 7):
    TRAY_EMPTY[_r] = TRAY_EMPTY[_r][:2] + "i" + TRAY_EMPTY[_r][3:]           # the left wall's
TRAY_EMPTY[5] = TRAY_EMPTY[5][:20] + "hhhh" + TRAY_EMPTY[5][24:]             # a dull sheen toward the light
TRAY_EMPTY[6] = TRAY_EMPTY[6][:18] + "hhhhhhh" + TRAY_EMPTY[6][25:]


def cornbread_tray():
    f = _ink(TRAY)
    S.save_sheet([f], "sprites/cornbread_tray.png", frame_rate=0, scale=2.0)
    S.save_sheet([_ink(TRAY_EMPTY)], "sprites/cornbread_tray_empty.png", frame_rate=0, scale=2.0)
    stack = _ink(STACK)
    S.save_sheet([stack], "sprites/cornbread_stack.png", frame_rate=0, scale=2.0)
    return f.shape, stack.shape


# The flat basketball, dribbled (the independent panel's round 26: the crouch over it played and the ball never moved):
# the painting's own ball lifted off the floor in whole game pixels and dropped again, twice ("It goes 'fwump'"), on a
# patch of the yard; what the lift uncovers takes the nearest yard pixel outside the ball on its row.
BALL = (392.5, 202.0, 13.2)             # the painted ball's centre and radius, game px of yard.webp
BALL_PATCH = (374, 184, 412, 218)       # the patch the frames cover (x0, y0, x1, y1), wide enough for the squash
# Round 27: it is flat ("flat as a pancake", "fwump and stays on the floor"), so it never leaves the floor: frame 0 is the
# ball as it lies (the painting's ball squashed to a flat dome on its own floor line, drawn always over the painted
# round one), and his two pushes squash it flatter and let it sag back, no lift (each pixel a whole pixel of the
# painted ball, read from where the squash moves it: never averaged).
BALL_SQUASH = [(1.16, 0.62),                         # frame 0: as it lies, flat (width, height of the round ball)
               (1.22, 0.54), (1.28, 0.46), (1.24, 0.52), (1.18, 0.60),   # a push: fwump, and it sags back
               (1.24, 0.52), (1.27, 0.47), (1.21, 0.56), (1.16, 0.62)]   # the second push, and it lies as it was


def _shift_fill(img, hole, x0, y0, reach=16, half=3):
    """The patch at (x0, y0) of `img` with `hole` filled pixel by pixel from the rim inward: each pixel takes the
    painting's pixel at the offset (within `reach`) whose (2*half+1)^2 window agrees best with the pixels already known
    round it. Returns the patch (h, w, 3), uint8."""
    h, w = hole.shape
    m = reach + half
    big = img[y0 - m:y0 + h + m, x0 - m:x0 + w + m].astype(int).copy()
    known = np.ones(big.shape[:2], bool)
    known[m:m + h, m:m + w] = ~hole
    offs = [(dy, dx) for dy in range(-reach, reach + 1) for dx in range(-reach, reach + 1) if (dy or dx)]
    todo = {(y + m, x + m) for y, x in zip(*np.nonzero(hole))}
    while todo:
        ring = [(y, x) for y, x in todo if known[y - 1:y + 2, x - 1:x + 2].any()]
        ring.sort()
        for y, x in ring:
            win = known[y - half:y + half + 1, x - half:x + half + 1]
            ref = big[y - half:y + half + 1, x - half:x + half + 1]
            best, pick = None, None
            for dy, dx in offs:
                sy, sx = y + dy, x + dx
                if sy - half < 0 or sx - half < 0 or sy + half >= big.shape[0] or sx + half >= big.shape[1] or not known[sy, sx]:
                    continue
                sw = known[sy - half:sy + half + 1, sx - half:sx + half + 1] & win
                if sw.sum() < 6:
                    continue
                err = np.abs(big[sy - half:sy + half + 1, sx - half:sx + half + 1] - ref)[sw].mean() + 0.5 * (abs(dy) + abs(dx)) ** 0.5
                if best is None or err < best:
                    best, pick = err, (sy, sx)
            big[y, x] = big[pick]
            known[y, x] = True
            todo.discard((y, x))
    return big[m:m + h, m:m + w].astype(np.uint8)


def ball_bounce():
    bg = np.asarray(Image.open("backgrounds/yard.webp").convert("RGB"))[2::4, 2::4].astype(np.uint8)
    x0, y0, x1, y1 = BALL_PATCH
    patch = bg[y0:y1, x0:x1]
    cx, cy, r = BALL
    yy, xx = np.mgrid[y0:y1, x0:x1]
    ball = (xx + 0.5 - cx - 0.5) ** 2 + (yy + 0.5 - cy - 0.5) ** 2 <= r * r
    # the yard with the round ball taken out (round 27: shown always now, so the gap must read as the painting): every
    # pixel under the ball and a pixel past its painted edge is filled, from the rim inward, with a whole pixel of the
    # painting copied from the offset whose 7x7 surroundings match its own known ones best (the fence's diamonds, the
    # pole, the wall's foot and the yard each carry on from beside them; never averaged)
    from scipy import ndimage
    ball = ndimage.binary_dilation(ball, iterations=2)
    under = _shift_fill(bg, ball, x0, y0)
    # two sprites, both always shown: the yard with the round ball taken out, and the flat ball on it, frame by frame
    # (drawn behind his crouch by depth: his hands rest on top of it, his knees in front of it)
    floor = np.zeros(patch.shape[:2] + (4,), np.uint8)
    floor[ball, :3] = under[ball]
    floor[ball, 3] = 255
    S.save_sheet([floor], "sprites/yard_ball_floor.png", frame_rate=0, scale=2.0)
    ground = cy + 0.5 + r                                  # the ball's foot on the floor, in game px
    frames = []
    for sx, sy in BALL_SQUASH:
        f = np.zeros(patch.shape[:2] + (4,), np.uint8)
        ccy = ground - r * sy                              # the squashed ball's middle, its foot on the same floor
        u = (xx + 0.5 - cx - 0.5) / (r * sx)
        v = (yy + 0.5 - ccy) / (r * sy)
        inside = u * u + v * v <= 1.0
        srcx = np.clip(np.floor(cx + 0.5 + u * r).astype(int) - x0, 0, patch.shape[1] - 1)
        srcy = np.clip(np.floor(cy + 0.5 + v * r).astype(int) - y0, 0, patch.shape[0] - 1)
        f[inside, :3] = patch[srcy[inside], srcx[inside]]
        f[inside, 3] = 255
        frames.append(f)
    S.save_sheet(frames, "sprites/yard_ball.png", frame_rate=8, scale=2.0, loop=False)
    return len(frames), ((x0 + x1) / 2 * 2, y1 * 720 / 270)


REACH_HEADROOM = 8     # rows added over take_up's frame for the stretched arm
REACH_STRETCH = 7      # how much longer the forearm is on his toes (round 27: the hand stopped far below the cage)
REACH_CUT = 20         # take_up's forearm row (frame pixels) where the arm is stretched: rows above it move up
# Round 30 (the independent panel's round 29: "a wave at the wall well under the cage, with no spork in hand"): the
# spork he is using is in his raised fist (SPORK, its handle in the fist), rows added over the frames for it; and the
# death's own sheet, gus_reach_jab.png, ends on a hop (REACH_HOP rows off the floor) that puts the spork's tines into
# the cage's foot: from UNDER_CAGE (shared.py) the tip is at the cage. The warning keeps reach_up (no touch: "my wet
# fingers tingle before I even touch it").
SPORK_ROOM = 14        # rows over the reach for the spork
REACH_HOP = 24         # the jab: how far his sandals leave the floor (round 31: 20 before the fist closed)
JAB_DIP = 5            # polish round 6: the spring before the hop, rows his body drops with the knees bent
JAB_KNEE = 38          # rows from the frame's foot to his knees (gus_reach_jab's frame)
JAB_CALF = 4           # polish round 8: rows of calf below his knees in the air, folded back toward us, the soles over
                       # them and the backs of his thighs (heels up toward his seat), so his lowest pixel is well clear of the vent
JAB_FPS = 6            # the jab's seven frames (polish round 12): toes, crouch, half way up, the hit held two (1/3 s),
                       # half way down, the landing crouch
# Round 31 (the independent panel's round 30: "the spork stands on the fingertips of a spread hand, ~70 px under the
# cage"): take_up's open hand (its rows above the wrist, FIST_WRIST) is drawn again as a fist seen from behind, the
# knuckles to us and the spork's handle going down into it, in the arm's own skin inks; the hop is 4 rows higher, so
# the tines still reach the cage's lower bars from the lower fist.
FIST_WRIST = 20        # take_up's wrist row (its forearm 9 px wide there, x 65-73)
FIST_X = 62            # the fist's left column in take_up's frame (its foot's outline on the forearm's, x 65 and 73)
FIST = ["..ooooooooo.",       # the knuckles, the finger creases, the thumb wrapped on the left, wider than the wrist
        ".oLLoLLoLLMo",
        ".oLLoLLoLLDo",
        "ooMLLMLLMLDo",
        "oLLooLLLLLDo",
        "oLLLoLLLLDDo",
        "oMLLoMLLLDDo",
        ".ooooMLLLDDo",
        "...oMLLLLLDo"]
FIST_INK = {"o": (40, 34, 40), "L": (203, 140, 108), "M": (176, 125, 104), "D": (130, 90, 82)}
SPORK = ["ow.w.wo",
         "owwwwwo",
         ".owwwo.",
         ".owwwo.",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo..",
         "..owo.."]
SPORK_INK = {"w": (222, 226, 222), "o": (70, 74, 80)}
SPORK_GRIP = 2         # rows of the handle down in his fist (round 31: 4 among open fingers)


def _reach_fist(f):
    """take_up's open hand (every pixel right of x 58 above FIST_WRIST) cleared and FIST drawn on the wrist."""
    f[:FIST_WRIST, 58:] = 0
    top = FIST_WRIST - len(FIST)
    for y, row in enumerate(FIST):
        for x, ch in enumerate(row):
            if ch in FIST_INK:
                f[top + y, FIST_X + x] = (*FIST_INK[ch], 255)
    return f


def _spork(f):
    """The spork in the raised fist: over the hand's top pixel (the frame's highest), its handle SPORK_GRIP rows in."""
    ys, xs = np.nonzero(f[..., 3])
    top = ys.min()
    cx = int(round(xs[ys == top].mean()))
    y0 = top + SPORK_GRIP - len(SPORK)
    assert y0 >= 0, "gus_reach_up: no room for the spork"
    for y, row in enumerate(SPORK):
        for x, ch in enumerate(row):
            if ch in SPORK_INK and (y < len(SPORK) - SPORK_GRIP or f[y0 + y, cx - 3 + x, 3] == 0):   # the fist over the grip
                f[y0 + y, cx - 3 + x] = (*SPORK_INK[ch], 255)
    return f


def gus_reach_up():
    """gus_reach_up.png: his back to us, his right arm up straight with the hand open (take_up's first frame), then up
    on his toes: everything above his sandals two pixels higher, the sandals where they were, and the raised arm
    stretched (the forearm REACH_STRETCH rows longer, its own row repeated, the hand above it moved up whole), the
    reach to the cage over his head (the Lights Out warning, the independent panel's rounds 26-27), the spork in his
    hand (round 30), the hand a closed fist round it (round 31). gus_reach_jab.png: the same two frames and a hop, the Lights Out death's reach (round 30)."""
    a = np.array(Image.open("sprites/gus_take_up.png").convert("RGBA"))
    fw = json.load(open("sprites/gus_take_up.json"))["frame_width"]
    a = _reach_fist(a[:, :fw].copy())
    head = REACH_HEADROOM + SPORK_ROOM
    f0 = np.zeros((a.shape[0] + head, fw, 4), np.uint8)
    f0[head:] = a[:, :fw]
    h = f0.shape[0]
    feet = h - 8
    f1 = np.zeros_like(f0)
    f1[: feet - 2] = f0[2:feet]
    f1[feet - 2:feet] = f0[feet - 1:feet]                   # his ankles stretched a pixel each
    f1[feet:] = f0[feet:]
    # the arm: right of his head (take_up's raised arm is drawn at x 58 and on, over his shoulders)
    cut = head + REACH_CUT - 2                             # the same forearm row on the toes frame
    arm = f1[:cut + 1, 58:].copy()
    f1[:cut + 1, 58:] = 0
    f1[: cut + 1 - REACH_STRETCH, 58:] = arm[REACH_STRETCH:]
    f1[cut + 1 - REACH_STRETCH: cut + 1, 58:] = arm[cut]   # the forearm's row, repeated
    f0, f1 = _spork(f0), _spork(f1)
    S.save_sheet([f0, f1], "sprites/gus_reach_up.png", frame_rate=3, scale=2.0)
    # the jab: REACH_HOP more rows on top, and a third frame lifted whole off the floor
    j0, j1 = (np.concatenate([np.zeros((REACH_HOP, fw, 4), np.uint8), f]) for f in (f0, f1))
    j2 = np.zeros_like(j1)
    j2[:-REACH_HOP] = j1[REACH_HOP:]
    assert not j2[0].any(), "gus_reach_jab: the spork leaves the frame"
    # Polish round 6 (the independent panel: the hop read as floating up the wall): the toes frame before the hop is a
    # dip, knees bent to spring (everything above his knees JAB_DIP rows lower, the shins as they were), so the hop
    # reads as a jump: arm up, dip, in the air with the tines in the cage, then down
    jh = j0.shape[0]
    knee = jh - JAB_KNEE
    dip = np.zeros_like(j0)
    dip[JAB_DIP:knee] = j0[:knee - JAB_DIP]
    dip[knee:] = j0[knee:]
    # Polish round 7 (the independent panel: the hop was a straight-legged float, his sandals pressed to the wall over
    # the vent): in the air his knees bend, the shins tucked up behind him (shins moved up over the
    # backs of his thighs; round 8 draws calves and soles instead, below), held two frames for the hit; then he lands back in the dip's crouch before the
    # collapse. Arm up, crouch, in the air tucked (twice), the crouch again: JAB_FPS frames a second
    # Polish round 8 (the independent panel: from behind the tucked shins read as short legs standing on the vent, with
    # no gap or shadow under him): in the air his lower legs are folded back toward us, so all that shows below each
    # knee is a sandal's sole, heel up, toes down (SOLE, centred on where each sandal was, over the backs of his
    # thighs), with clear wall between him and the vent;
    # and his shadow is drawn into the sheet (the set's own engine shadow is off): full under the standing frames,
    # small and faint under the air frames, on the floor row
    air = j2.copy()
    aknee, afoot = jh - JAB_KNEE - REACH_HOP, jh - REACH_HOP   # the knees' and feet's rows on the lifted frame
    feet_cols = np.nonzero(j2[afoot - 3, :, 3] > 0)[0]
    runs = np.split(feet_cols, np.flatnonzero(np.diff(feet_cols) > 1) + 1)
    lo, hi = feet_cols.min() - 2, feet_cols.max() + 3
    cut = aknee + JAB_CALF                                 # the backs of the calves, foreshortened, then the soles
    air[cut:, lo:hi] = 0                                   # the rest of the lower legs (the hanging arm is left of them)
    for x in range(lo, hi):                                # the calves' ends outlined
        if air[cut - 1, x, 3]:
            air[cut - 1, x] = SOLE_INK["k"] + (255,)
    for r in runs:
        _draw(air, SOLE, SOLE_INK, int(round(r.mean())) - len(SOLE[0]) // 2, aknee + JAB_CALF - len(SOLE) + 2)
    # Polish round 12 (the first-room panel, round 3: "one frame he's standing, the next he's hanging in the air", a
    # metre up the wall): the leap gets its arc, a frame half way up on the push-off (straight legs, the toes pointed,
    # the whole toes frame lifted REACH_HOP // 2) and the same on the way down, at JAB_FPS 6, so the hit is a third of a
    # second at the top of a jump; the shadow under him darker (JAB_SHADOW_AIR), on the floor he left
    rise = np.zeros_like(j1)
    rise[:-(REACH_HOP // 2)] = j1[REACH_HOP // 2:]
    frames = [_shadow(f, *(JAB_SHADOW_AIR if f is air else JAB_SHADOW_RISE if f is rise else JAB_SHADOW))
              for f in (j0, dip, rise, air, air, rise, dip)]
    S.save_sheet(frames, "sprites/gus_reach_jab.png", frame_rate=JAB_FPS, scale=2.0)
    jab_turn(jh)
    cage_spark()
    return f0.shape, j2.shape


SOLE = ["...kkkkk...",               # a sandal's sole seen from behind with the knee bent: the heel up, the toes down
        "..kdddddk..",
        ".kddtttddk.",
        ".kdddddddk.",
        ".kdtdtdtdk.",
        ".kdddddddk.",
        "..kdddddk..",
        ".kdddddddk.",
        "kdddddddddk",
        "kdtdtdtdtdk",
        "kdddddddddk",
        "wddtttttddw",               # his white socks at the toes' sides
        ".kdddddddk.",
        "..kkkkkkk.."]
SOLE_INK = {"k": (30, 24, 32), "d": (62, 54, 60), "t": (96, 88, 92), "w": (222, 222, 228)}
JAB_SHADOW = (27, 5, 2)        # standing: as wide as the character's own shadow (54 x 11 units), every other pixel
JAB_SHADOW_AIR = (19, 4, 2)    # in the air: smaller, every other pixel (polish round 12: one in three was lost on the floor)
JAB_SHADOW_RISE = (23, 4, 2)   # half way up or down


def _draw(cell, pattern, ink, x0, y0):
    for y, row in enumerate(pattern):
        for x, ch in enumerate(row):
            if ch != "." and 0 <= y0 + y < cell.shape[0] and 0 <= x0 + x < cell.shape[1]:
                cell[y0 + y, x0 + x] = (*ink[ch], 255)


def _shadow(f, w, h, every):
    """A copy of a frame with a flat ellipse of shadow on its bottom rows (the floor under the frame's bottom centre,
    where the engine draws his own), only where the frame is empty: dithered, one solid dark pixel in `every` along a
    diagonal pattern (a pixel-art game has no see-through pixels: check-pixel-art.py)."""
    c = f.copy()
    cx, fh = (c.shape[1] - 1) / 2, c.shape[0]
    for y in range(fh - h, fh):
        for x in range(c.shape[1]):
            if ((x - cx) / (w / 2)) ** 2 + ((y - (fh - h / 2 - 0.5)) / (h / 2)) ** 2 <= 1 and not c[y, x, 3] \
                    and (x + y) % every == 0:
                c[y, x] = (16, 14, 24, 255)
    return c


JAB_TURN_DIP = 4       # the turn frame's knees, bent like the landing crouch


def jab_turn(fh):
    """gus_jab_turn.png (polish round 8: he went from his back in the air straight to the front-facing collapse): one
    frame between the landing crouch and the collapse, his model sheet's three-quarter figure turning toward us, knees
    bent (everything above them JAB_TURN_DIP rows lower), on a frame as tall as the jab's so it stands on the same row."""
    from gus_v2 import sheet as v2
    fig = v2(os.path.join(HERE, "..", "sprites", "raw", "gus_v2_model_raw.png"))[2]
    h, w = fig.shape[:2]
    knee = h - JAB_KNEE
    bent = np.zeros_like(fig)
    bent[JAB_TURN_DIP:knee] = fig[:knee - JAB_TURN_DIP]
    bent[knee:] = fig[knee:]
    fw = w + 6
    cell = np.zeros((fh, fw, 4), np.uint8)
    cell[fh - h:, 3:3 + w] = bent
    _held_spork(cell, *TURN_HAND)
    S.save_sheet([cell], "sprites/gus_jab_turn.png", frame_rate=1, scale=2.0)
    collapse_spork()
    dropped_spork()


# Polish round 9 (the independent panel: the bent spork blinked out of his fist on the turn frame and never landed):
# he keeps it in his right fist (our left as he faces us) through the turn and the collapse's first frame, tines down
# below the hand, the handle in the fist (drawn only on empty pixels, so the hand and his leg stay in front of it);
# then it lies on the floor beside him (dropped_spork, shown with a tink on the collapse's second frame, parts/cell.py)
TURN_HAND = (12, 155)        # gus_jab_turn.png: his right hand's bottom centre (measured at 14x: fingers x 8-17, rows 141-154)
COLLAPSE_HAND = (42, 86)     # gus_collapse.png frame 0: the same hand buckling (x 38-48, rows 72-86); left of centre, clear of his knee
SPORK_HELD_GRIP = 5          # rows of the handle inside the fist


def _held_spork(cell, cx, bottom):
    """SPORK upside down (tines at the bottom) hanging from the fist whose bottom centre is (cx, bottom)."""
    pat = SPORK[::-1]
    y0 = bottom - SPORK_HELD_GRIP
    for y, row in enumerate(pat):
        for x, ch in enumerate(row):
            yy, xx = y0 + y, cx - 3 + x
            if ch in SPORK_INK and 0 <= yy < cell.shape[0] and not cell[yy, xx, 3]:
                cell[yy, xx] = (*SPORK_INK[ch], 255)
    return cell


# Polish round 10 (the independent panel: lying flat under the cage his boots lay over the bunk's front leg and frame
# edge, so his feet looked propped on the bed): in the Lights Out death he falls this many game pixels to our right of
# where he stood, his soles on open floor short of the bunk's leg (its right edge about x 357 in 960 units; his soles
# reached 303) and his head still a couple of pixels short of the toilet's foot, his body under the cage he jabbed
# at. The other deaths keep gus_flat.png where they are.
LIGHTS_OUT_FALL = 28


def _pad(cell, left, right):
    """The cell widened by transparent columns. A sprite stands on its bottom centre, so the drawing moves right by
    (left - right) / 2 game pixels."""
    h = cell.shape[0]
    return np.concatenate([np.zeros((h, left, 4), np.uint8), cell, np.zeros((h, right, 4), np.uint8)], axis=1)


def collapse_spork():
    """gus_collapse_spork.png: gus_collapse.png (build_caught.py) with the spork still in his fist on its first frame;
    the Lights Out death's collapse (the other deaths' collapse has nothing in his hand). The second frame (lying
    flat) is moved LIGHTS_OUT_FALL game pixels right, the first stays where he stood; and gus_flat_spork.png, the same
    flat frame alone, held under the card."""
    a = np.array(Image.open("sprites/gus_collapse.png").convert("RGBA"))
    side = json.load(open("sprites/gus_collapse.json"))
    fw = side["frame_width"]
    f0, f1 = a[:, :fw].copy(), a[:, fw:2 * fw].copy()
    d = LIGHTS_OUT_FALL
    S.save_sheet([_pad(_held_spork(f0, *COLLAPSE_HAND), d, d), _pad(f1, 2 * d, 0)], "sprites/gus_collapse_spork.png",
                 frame_rate=side["frame_rate"], scale=2.0, loop=False)
    flat = np.array(Image.open("sprites/gus_flat.png").convert("RGBA"))
    S.save_sheet([_pad(flat, 2 * d, 0)], "sprites/gus_flat_spork.png", frame_rate=0, scale=2.0)


# the spork on the floor, seen from above: the held SPORK turned on its side, handle left, bowl and its three tines
# right (polish round 10: the 16 x 5 drawing had no tines and read as a little key), in SPORK's inks
DROPPED = ["".join(SPORK[len(SPORK) - 1 - x][y] for x in range(len(SPORK))) for y in range(len(SPORK[0]))]
DROPPED[3] = "o" + DROPPED[3][1:]    # the handle's end capped in the outline ink (the held one's end is in his fist)


def dropped_spork():
    """sprites/dropped_spork.png: the spork lying where it fell (one frame, drawn on the game grid)."""
    cell = np.zeros((len(DROPPED), len(DROPPED[0]), 4), np.uint8)
    _draw(cell, DROPPED, SPORK_INK, 0, 0)
    S.save_sheet([cell], "sprites/dropped_spork.png", frame_rate=0, scale=2.0)


# the spark at the cage as the tines go in (polish round 6: the flash lit the room, but nothing landed on the fitting):
# three frames of a starburst drawn on the game grid, white core, yellow and blue-white arms, one shorter each frame
SPARK = (11, 11)


def cage_spark():
    w, h = SPARK
    cx, cy = w // 2, h // 2
    inks = {"c": (255, 255, 255), "y": (255, 236, 120), "b": (180, 220, 255)}
    frames = []
    for reach in (5, 3, 2):
        f = np.zeros((h, w, 4), np.uint8)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            arm = reach if dx == 0 or dy == 0 else reach - 2
            for t in range(1, arm + 1):
                f[cy + dy * t, cx + dx * t] = (*(inks["y"] if t < arm else inks["b"]), 255)
        f[cy - 1:cy + 2, cx - 1:cx + 2] = (*inks["y"], 255)
        f[cy, cx] = (*inks["c"], 255)
        frames.append(f)
    S.save_sheet(frames, "sprites/cage_spark.png", frame_rate=8, scale=2.0, loop=False)


# Round 31 (the independent panel's round 30: in the near miss's dark grade his grey hair read near black): the crouch
# drawn again for the dark (gus_crouch_dark.png), his hair's grey pixels (little colour, above HAIR_ROWS' foot) lifted
# toward white, so under cell_night's shadow grade (art.py NEAR_MISS_DARK, brightness 0.5) they still read as grey hair
# Round 32 (the independent panel's round 31: the whole head lifted read white-haired, "who is that old man?"): only
# the grey temples and sides are lifted (the hair pixels already lighter than TEMPLE_MIN); the crown, darker, keeps
# its own value, so the frame has the dark crown and grey sides every other frame of him has.
HAIR_ROWS = (34, 53)   # gus_crouch.png's hair, rows
HAIR_LIFT = 0.6        # each temple pixel's distance from white kept (0.6: a value of 110 becomes 168)
TEMPLE_MIN = 78        # a hair pixel at or over this value is a temple's grey; under it, the crown's dark


def gus_crouch_dark():
    a = np.array(Image.open("sprites/gus_crouch.png").convert("RGBA"))
    rgb = a[..., :3].astype(int)
    grey = (rgb.max(-1) - rgb.min(-1) < 22) & (rgb.max(-1) > 45) & (a[..., 3] > 0)
    grey[:HAIR_ROWS[0]] = False
    grey[HAIR_ROWS[1]:] = False
    grey &= rgb.max(-1) >= TEMPLE_MIN                     # the temples only: the crown stays dark
    lifted = 255 - (255 - rgb) * HAIR_LIFT
    a[..., :3] = np.where(grey[..., None], np.round(lifted), rgb).astype(np.uint8)
    S.save_sheet([a], "sprites/gus_crouch_dark.png", frame_rate=0, scale=2.0)
    return int(grey.sum())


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
    print('chow_tank_swing / chow_tank_punch', tank_swing())
    print('kroll_slot_night', kroll_slot())
    print('cornbread_tray', cornbread_tray())
    print('yard_ball', ball_bounce())
    print('gus_reach_up', gus_reach_up())
    print('gus_crouch_dark', gus_crouch_dark(), 'hair pixels lifted')
    json.dump(meta, open(os.path.join(HERE, "reactions.json"), "w"), indent=2)
    print("scripts/reactions.json")


if __name__ == "__main__":
    main()
