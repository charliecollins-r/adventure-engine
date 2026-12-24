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
# push-in showed a vertical slit): he bends to the food slot and his face fills its opening, cap brim, mirrored
# lenses and moustache, read from his own whole-figure sheet (build_props.kroll_frames, his standing frame, on the
# sheet's own grid: 5.375 raw px a game px) and lit by the night (the corridor's blue, his torch warm from below).
NIGHT_SLOT = (406, 133, 424, 152)       # the night door's food slot, game px of cell_night.webp (x0, y0, x1, y1)
KROLL_FACE_ROWS = (5, 21)               # his figure's rows from above the lenses to the chin (18, the moustache, until round 29)
# Round 27 (the independent panel: warm daylight skin in the blue night, the cap cut off): the face is graded by the
# night cell's own sprite_filter (the CSS chain Gus walks the night cell under, worked in code: brightness, saturate,
# sepia, hue-rotate), then only the bottom rows warmed a little by his torch from below; his duty cap (the showers'
# Kroll wears it) is drawn over the top two rows: its crown, then the brim's dark peak across his brow. Half the
# filter, half his own colours cooled, so the skin stays skin in the dark rather than turning the room's grey.
NIGHT_FILTER = (0.62, 0.7, 0.2, 185)    # cell_night's sprite_filter (parts/setting.py): brightness, saturate, sepia, hue
KROLL_CAP, KROLL_BRIM = (74, 92, 88), (30, 38, 40)   # shower_kroll's cap green-grey, and the brim's shadow
KROLL_NIGHT = np.array([0.62, 0.68, 0.9])   # the other half: his own colours in the corridor's blue
# Round 29 (the independent panel's round 28: crisp at the 2x push-in but still a smudge, 18x19 game px): read at
# twice the game's density, like the day faces at the door window (metadata.lint.fine_sprites), so the slot holds a
# 36x38 face at scale 1.0: brim, lenses and moustache each get their own pixels.
SLOT_DENSITY = 2


def css_filter(rgb, brightness, saturate, sepia, hue):
    """The CSS filter chain brightness() saturate() sepia() hue-rotate() on RGB pixels (0-255), as browsers apply it
    (the Filter Effects spec's matrices), so a sprite drawn with filter "none" can carry a room's grade in its pixels."""
    x = rgb.astype(float) / 255 * brightness
    s = saturate
    sat = np.array([[0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s],
                    [0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s]])
    a = 1 - sepia
    sep = np.array([[0.393 + 0.607 * a, 0.769 - 0.769 * a, 0.189 - 0.189 * a],
                    [0.349 - 0.349 * a, 0.686 + 0.314 * a, 0.168 - 0.168 * a],
                    [0.272 - 0.272 * a, 0.534 - 0.534 * a, 0.131 + 0.869 * a]])
    c, sn = np.cos(np.radians(hue)), np.sin(np.radians(hue))
    rot = np.array([[0.213 + c * 0.787 - sn * 0.213, 0.715 - c * 0.715 - sn * 0.715, 0.072 - c * 0.072 + sn * 0.928],
                    [0.213 - c * 0.213 + sn * 0.143, 0.715 + c * 0.285 + sn * 0.140, 0.072 - c * 0.072 - sn * 0.283],
                    [0.213 - c * 0.213 - sn * 0.787, 0.715 - c * 0.715 + sn * 0.715, 0.072 + c * 0.928 + sn * 0.072]])
    for m in (sat, sep, rot):
        x = np.clip(x @ m.T, 0, 1)
    return x * 255


def kroll_slot():
    import build_props as bp
    sys.argv = sys.argv[:1]
    D = SLOT_DENSITY
    ka, frames = bp.kroll_frames()
    img, at = frames[0]
    fig = bp.shrink(img, ka, D / 5.375, at)
    bg = np.asarray(Image.open("backgrounds/cell_night.webp").convert("RGB"))[4 // D // 2::4 // D, 4 // D // 2::4 // D].astype(int)
    x0, y0, x1, y1 = (v * D for v in NIGHT_SLOT)
    region = bg[y0:y1, x0:x1]
    # the slot's opening: the light panel inside its dark frame (the painting's flat hatch, flood-filled from its middle)
    from scipy import ndimage
    light = region.sum(2) >= 190
    lab, _ = ndimage.label(light)
    hole = lab == lab[(y1 - y0) // 2, (x1 - x0) // 2]
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    out[hole] = (12, 14, 26, 255)                                    # the dark corridor behind the open slot
    r0, r1 = (v * D for v in KROLL_FACE_ROWS)
    head = fig[r0:r1 + D]
    cols = np.nonzero(head[..., 3].any(0))[0]
    head = head[:, cols.min():cols.max() + 1].copy()
    # the night's grade (round 29: mostly the room's filter, the blue corridor on the rest), dark at the brow and lit
    # warm from below by his own torch: the classic under-lit face
    t = np.linspace(0, 1, head.shape[0])[:, None, None]
    lit = (0.7 * css_filter(head[..., :3], *NIGHT_FILTER) + 0.3 * head[..., :3] * KROLL_NIGHT) * (0.62 + 0.5 * t)
    warm = np.clip(t * 1.4 - 0.35, 0, 1) ** 1.3 * np.array([70, 40, 6])
    head[..., :3] = np.clip(lit + warm, 0, 255).astype(np.uint8)
    solid = head[..., 3] > 0
    cap, brim = css_filter(np.array([KROLL_CAP]), *NIGHT_FILTER)[0], css_filter(np.array([KROLL_BRIM]), *NIGHT_FILTER)[0]
    for r in range(D):
        head[r][solid[r]] = (*cap.astype(np.uint8), 255)
        head[D + r][solid[D + r]] = (*brim.astype(np.uint8), 255)
    hy, hx = np.nonzero(hole)
    oy = hy.min()                                                   # the cap at the opening's top
    ox = (hx.min() + hx.max() + 1) // 2 - head.shape[1] // 2
    face = np.zeros_like(out)
    _over(face, head[: out.shape[0] - oy], ox, oy)
    keep = hole & (face[..., 3] > 0)
    out[keep] = face[keep]
    S.save_sheet([out], "sprites/kroll_slot_night.png", frame_rate=0, scale=2.0 / D)
    return out.shape, ((x0 + x1) / 2 * 2 / D, y1 * 720 / 270 / D)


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
TRAY_INK = {"o": (44, 52, 58), "W": (214, 222, 222), "l": (176, 186, 188), "m": (128, 138, 142),
            "y": (178, 118, 40), "Y": (236, 188, 84), "c": (150, 98, 34), "s": (140, 148, 150)}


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


def cornbread_tray():
    f = _ink(TRAY)
    S.save_sheet([f], "sprites/cornbread_tray.png", frame_rate=0, scale=2.0)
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


def gus_reach_up():
    """gus_reach_up.png: his back to us, his right arm up straight with the hand open (take_up's first frame), then up
    on his toes: everything above his sandals two pixels higher, the sandals where they were, and the raised arm
    stretched (the forearm REACH_STRETCH rows longer, its own row repeated, the hand above it moved up whole), the
    reach to the cage over his head (the Lights Out warning, the independent panel's rounds 26-27)."""
    a = np.array(Image.open("sprites/gus_take_up.png").convert("RGBA"))
    fw = json.load(open("sprites/gus_take_up.json"))["frame_width"]
    f0 = np.zeros((a.shape[0] + REACH_HEADROOM, fw, 4), np.uint8)
    f0[REACH_HEADROOM:] = a[:, :fw]
    h = f0.shape[0]
    feet = h - 8
    f1 = np.zeros_like(f0)
    f1[: feet - 2] = f0[2:feet]
    f1[feet - 2:feet] = f0[feet - 1:feet]                   # his ankles stretched a pixel each
    f1[feet:] = f0[feet:]
    # the arm: right of his head (take_up's raised arm is drawn at x 58 and on, over his shoulders)
    cut = REACH_HEADROOM + REACH_CUT - 2                   # the same forearm row on the toes frame
    arm = f1[:cut + 1, 58:].copy()
    f1[:cut + 1, 58:] = 0
    f1[: cut + 1 - REACH_STRETCH, 58:] = arm[REACH_STRETCH:]
    f1[cut + 1 - REACH_STRETCH: cut + 1, 58:] = arm[cut]   # the forearm's row, repeated
    assert not f1[0].any(), "gus_reach_up: the stretched hand leaves the frame"
    S.save_sheet([f0, f1], "sprites/gus_reach_up.png", frame_rate=3, scale=2.0)
    return f0.shape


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
    json.dump(meta, open(os.path.join(HERE, "reactions.json"), "w"), indent=2)
    print("scripts/reactions.json")


if __name__ == "__main__":
    main()
