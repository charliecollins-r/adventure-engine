#!/usr/bin/env python3
"""Gus doing what his lines say (the independent panel's round 24: a deed told over him standing idle, facing us).
Each sheet is cut, in whole game pixels, from frames he already has (the saw from its own edit of the room).

- sprites/gus_kneel_reach.png  kneeling at the bowl (gus_kneel_bail's spot), three frames: hands at his knees, an arm
  out behind the bowl (the bail frame with its cup taken out of his hand), back. The mirror goes in, or comes out, on
  the middle frame.
- sprites/gus_saw.png          kneeling at the grille from behind, sawing (Gus's second drawing, Dec 22 2026: one
  Gemini edit of the cell, sprites/raw/gus_v2_saw_grille_raw.png, cut out on the room's grid by build_bed_poses.py),
  four frames: the blade (drawn in code, saw_stroke) pushed into the grille's lower-left bolt, drawn back, on, back.
- sprites/gus_lift.png         kneeling at the grille (gus_saw's spot), two frames: hands on it (the saw's frame
  without the blade), then the same a pixel higher as it comes out of its hole.
- sprites/gus_crouch_down.json a sprite set on the crouch (gus_crouch.png as drawn, two frames: the second a pixel
  lower, as his hands close): the hair out of the shower drain, wherever he crouches.
- sprites/gus_saw_up.png       the padlock in the pipe chase, sawn from in front of the gate with his back to us:
  take_up's closed fist with the wrapped blade across it, and the stroke (the raised arm two pixels left). The lock
  hangs above the floor's far edge, out of a standing reach side-on.
- sprites/grille_hole_only.png, grille_held.png  the open grille (build_state_sprites.py grille_open.png: the hole and
  the grille leaning beside it) split at GRILLE_SPLIT, so the lift is seen (polish round 4: the kneel cut to idle with
  the grille already at the wall): the hole alone, and the grille alone, trimmed, which the generator shows raised in
  his hands behind him for a beat before it is leant on the wall.
- sprites/gus_take_spork.png  the side-on take (gus_take.png) with the white spork in his hand (polish round 4: the
  spork bent on the bunk's lip, a door frame or a rim with nothing in his hand): across his open palm, its handle out
  past his fingers onto the edge (frame 0), then sticking up out of his closed fist, its head folded back over (frame 1).
- sprites/valve_chain.png      a chain hanging from the left-hand valve wheel to hand height (a chain-wheel operator,
  as boiler rooms have for a wheel out of reach): the painted wheel sits high on the wall, past the floor's edge, so
  no reach of his could touch it. He hauls the chain on his take frames (reach, pull back), twice.
- sprites/valve_turn.png      the painted wheel itself turning while he hauls (panel polish round 1: "the wheel never
  turns"): three frames of the room's own wheel, its spokes turned 0, 30 and 60 degrees inside the rim (the side-on
  ellipse unsquashed, turned and squashed back, nearest cell, never resampled), transparent outside the rim's inside.

    python3 adventures/blackmarsh/scripts/build_deeds.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tools"))
sys.path.insert(0, HERE)
from advkit import sprites as S  # noqa: E402

os.chdir(os.path.join(HERE, ".."))


def frames(name, n):
    a = np.array(Image.open(f"sprites/{name}.png").convert("RGBA"))
    w = a.shape[1] // n
    return [a[:, i * w:(i + 1) * w].copy() for i in range(n)]


def take_out(c, box):
    """What he holds inside `box` (x0, y0, x1, y1) taken out of his hand: its pale and grey pixels, and the dark outline
    round them; his skin, his jumpsuit and his own outline next to skin stay."""
    from scipy import ndimage
    x0, y0, x1, y1 = box
    sub = c[y0:y1, x0:x1]
    rgb = sub[..., :3].astype(int)
    al = sub[..., 3] > 0
    held = al & (((rgb.min(axis=2) > 120) & (rgb.max(axis=2) - rgb.min(axis=2) < 50)) |
                 ((rgb.max(axis=2) - rgb.min(axis=2) < 22) & (rgb.max(axis=2) > 70)))
    skin = al & (rgb[..., 0] > rgb[..., 2] + 35) & (rgb[..., 0] > 90)
    ring = ndimage.binary_dilation(held, iterations=1) & al & ~skin & (rgb.max(axis=2) < 70)
    ring &= ~ndimage.binary_dilation(skin, iterations=1)
    sub[held | ring] = 0
    lab, n = ndimage.label(c[..., 3] > 0)                  # specks the cut left loose
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if (lab[sl] == i).sum() < 12:
            c[lab == i] = 0
    return c


def shift(c, dy):
    """The cell moved `dy` rows (negative: up), the vacated rows clear."""
    out = np.zeros_like(c)
    if dy < 0:
        out[:dy] = c[-dy:]
    else:
        out[dy:] = c[:c.shape[0] - dy]
    return out


CUP = (74, 58, 93, 75)           # gus_kneel_bail frame 1: the cup in his hand (x0, y0, x1, y1)


GRILLE_RAW = "backgrounds/raw/cell_day_raw.webp"            # the cell as drawn (Dec 19 2026), the grille in it
GRILLE_EDIT = "sprites/raw/gus_v2_saw_grille_raw.png"       # Gus kneeling at it, sawing (a Gemini edit of the room)
GRILLE_KEEP = (520, 360, 880, 720)                          # where in raw px he can be
BLADE_CELLS = (186, 176, 226, 206)                          # game px (x0, y0, x1, y1): the blade out of his fist
STROKE = (3, -2)                                            # the blade drawn back along itself, game px


def grille_saw():
    """Gus sawing at the grille, from behind (Gus's second drawing, Dec 22 2026): one Gemini edit of the room, lined
    up on it and cut out on its grid by build_bed_poses.py (the way the bunk poses are), so his hands are on the grille
    where it is painted. The cut drops grey low down (the bunk, a shadow), so the blade's steel is put back: the cells
    in BLADE_CELLS the edit changed, joined to him, with their outline. The stroke: the fist and blade drawn three
    pixels back along the blade (up and to the right), then forward again. Returns the frames and the anchor."""
    import build_bed_poses as BP
    from scipy import ndimage
    raw = np.asarray(Image.open(GRILLE_RAW).convert("RGB"))
    full = BP.line_up(raw, np.asarray(Image.open(GRILLE_EDIT).convert("RGB")))
    spr, (ax, ay) = BP.cut(raw, full, GRILLE_KEEP)
    sx, sy, ox, oy = BP.grid_of(raw)
    room, new = (BP.sample(x, sx, sy, ox, oy).astype(int) for x in (raw, full))
    diff = np.abs(room - new).sum(2)
    h, w = spr.shape[:2]
    l, b = int(round(ax / 2 - w / 2)), int(round(ay * 270 / 720))
    t = b - h
    x0, y0, x1, y1 = BLADE_CELLS
    blade = np.zeros(diff.shape, bool)
    blade[y0:y1, x0:x1] = diff[y0:y1, x0:x1] > 70
    lab, _ = ndimage.label(blade)
    sizes = ndimage.sum(blade, lab, range(1, lab.max() + 1))
    blade = np.isin(lab, 1 + np.flatnonzero(sizes >= 4))     # the strip (it breaks where the steel meets grey wall)
    blade |= ndimage.binary_dilation(blade) & (diff > 40) & (new.mean(2) < 80)   # its dark edge
    # the sprite grown to take the blade in
    L, T = min(l, x0), min(t, y0)
    R, B_ = max(l + w, x1), b
    out = np.zeros((B_ - T, R - L, 4), np.uint8)
    out[t - T:t - T + h, l - L:l - L + w] = spr
    body = out.copy()
    bl = blade[T:B_, L:R] & (out[..., 3] == 0)               # the blade where it shows past his fist
    ys, xs = np.nonzero(bl)
    out[ys, xs, :3] = new[T:B_, L:R][ys, xs]
    out[ys, xs, 3] = 255
    # the stroke: the blade drawn back STROKE cells into his fist (under him), its tip off the bars
    back = body.copy()
    dx, dy = STROKE
    for y, x in zip(ys, xs):
        if 0 <= y + dy < back.shape[0] and 0 <= x + dx < back.shape[1] and back[y + dy, x + dx, 3] == 0:
            back[y + dy, x + dx] = out[y, x]
    frames = [out, back, body]
    al = np.any([f[..., 3] > 0 for f in frames], axis=0)
    xs = np.nonzero(al.any(0))[0]
    frames = [f[:, xs.min():xs.max() + 1] for f in frames]
    L += xs.min()
    # his size (gus_v2.HEIGHT): the cut read again SHRINK cells a game pixel, his knees on the floor kept in place
    from gus_v2 import coarser
    h, w = frames[0].shape[:2]
    fix = (w // 2, h - 1)
    frames, (fx, fy) = coarser(frames, fix)
    L, B_ = L + fix[0] - fx, B_ - 1 - fy + frames[0].shape[0]
    anchor = (round((L + L + frames[0].shape[1]) / 2 * 2, 1), round(B_ * 720 / 270, 1))
    return frames, anchor


GRILLE_SPLIT = 262   # grille_open.png's column where the leaning grille starts (the hole and its crumbs are left of it)


def grille_parts():
    a = np.array(Image.open("sprites/grille_open.png").convert("RGBA"))
    hole, held = a.copy(), a.copy()
    hole[:, GRILLE_SPLIT:] = 0
    held[:, :GRILLE_SPLIT] = 0
    ys, xs = np.nonzero(held[..., 3])
    y0, x0 = ys.min() // 4 * 4, xs.min() // 4 * 4          # on the painting's 4-pixel game grid, a game pixel of air round it
    y1, x1 = -(-(ys.max() + 1) // 4) * 4, -(-(xs.max() + 1) // 4) * 4
    held = np.pad(held[y0:y1, x0:x1], ((4, 4), (4, 4), (0, 0)))
    Image.fromarray(hole).save("sprites/grille_hole_only.png")
    Image.fromarray(held).save("sprites/grille_held.png")
    print(f"grille_hole_only {hole.shape[1]}x{hole.shape[0]}, grille_held {held.shape[1]}x{held.shape[0]}")


SPORK_W, SPORK_D = (236, 234, 226, 255), (170, 168, 160, 255)
SPORK_OPEN = [   # (x, y, ink) on frame 0: lying across the open palm, the handle out past the fingertips, down-right
    *[(87 + i, 85 + i // 2, "w") for i in range(13)], *[(87 + i, 86 + i // 2, "d") for i in range(13)],
    (85, 84, "w"), (86, 84, "w"), (85, 85, "d"), (86, 85, "w"), (84, 83, "w"), (84, 85, "w")]   # the bowl and tines
SPORK_FOLDED = [   # frame 1: up out of the fist, the head folded back over it toward him, the handle's stub below
    *[(86, y, "w") for y in range(70, 77)], *[(87, y, "d") for y in range(70, 77)],
    (85, 70, "w"), (84, 71, "w"), (83, 72, "w"), (84, 72, "d"), (85, 71, "d"),
    *[(90, y, "w") for y in range(85, 89)], *[(91, y, "d") for y in range(85, 89)]]


def take_spork():
    """gus_take with the spork in his hand, each white pixel outlined in his own outline where it meets the air."""
    out = []
    for f, pts in zip(frames("gus_take", 2), (SPORK_OPEN, SPORK_FOLDED)):
        al = f[..., 3] > 0
        ink = f[al][np.argsort(f[al][:, :3].astype(int).sum(1))[0]].copy()
        m = np.zeros(al.shape, bool)
        for x, y, c in pts:
            f[y, x] = SPORK_W if c == "w" else SPORK_D
            m[y, x] = True
        ring = np.zeros_like(m)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ring |= np.roll(np.roll(m, dy, 0), dx, 1)
        ring &= ~m & ~al
        f[ring] = ink
        out.append(f)
    S.save_sheet(out, "sprites/gus_take_spork.png", frame_rate=2, scale=2.0, loop=False)


def kneel_reach():
    back, bail = frames("gus_kneel_bail", 2)
    reach = take_out(bail.copy(), CUP)        # the arm out behind the bowl, the cup taken out of his hand
    S.save_sheet([back, reach, back], "sprites/gus_kneel_reach.png", frame_rate=2, scale=2.0)


def lift(f0):
    """His hands on the grille with no blade (the saw's frame without it), then a pixel higher as it comes out."""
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
    fist = frames("gus_take_up", 2)[1]
    al = fist[..., 3] > 40
    top = next(y for y in range(al.shape[0]) if al[y].any())
    head = max(np.nonzero(al[y])[0].max() for y in range(top, top + 3))   # the crown, above where his fist comes up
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


def _chain(length, t=0):
    """The chain's links moved `t` pixels down its length (two strands; the near one t, the far one -t: hauled down
    one side of the wheel, it runs up the other)."""
    c = np.zeros((length, 5, 4), np.uint8)
    dark, mid, hi = (14, 12, 16, 255), (40, 36, 38, 255), (70, 62, 58, 255)   # in the tunnel's dark (the lint: the room reads 24 of 255)
    for x0 in (0, 3):
        for y in range(length):
            k = (y + (2 if x0 else 0) + (t if x0 else -t)) % 4
            if k in (0, 1):            # a face-on link: a ring
                c[y, x0] = dark
                c[y, x0 + 1] = hi if k == 0 else mid
            else:                      # an edge-on link: one pixel
                c[y, x0] = mid if k == 2 else dark
                c[y, x0 + 1] = dark
    return c


def valve_chain(length=111):   # polish round 5: 8 links longer, down through his open hand and fist (was 103)
    """A hanging loop of chain, two strands, links alternating face-on and edge-on, 5 x `length` game pixels; and
    valve_chain_pull.png, the same chain hauled (polish round 5: "the chain never moves"): its links running a pixel a
    frame, the near strand down and the far strand up, shown in its place while he hauls."""
    S.save_sheet([_chain(length)], "sprites/valve_chain.png", scale=2.0)
    S.save_sheet([_chain(length, -t) for t in range(1, 5)], "sprites/valve_chain_pull.png", frame_rate=8, scale=2.0)


# the wheel on the chase's painting, game pixels: the crop box and the side-on rim's centre and half-axes
WHEEL_BOX = (44, 64, 64, 88)
WHEEL_RIM = (53.7, 75.8, 5.6, 8.8)


def valve_turn(frames=8):
    """The painted valve wheel turning (WHEEL_BOX/WHEEL_RIM): a full turn in `frames` frames. Polish round 2: the
    painting's own cells rotated read as a dark smudge flickering, so the spokes are drawn: four spokes in the rim's
    own grey, and a handle knob on the rim in its highlight that goes round, the part an eye follows."""
    room = np.asarray(Image.open("backgrounds/chase.webp").convert("RGBA"))[2::4, 2::4]   # its game pixels
    x0, y0, x1, y1 = WHEEL_BOX
    p = room[y0:y1, x0:x1].copy()
    cx, cy, rx, ry = WHEEL_RIM[0] - x0, WHEEL_RIM[1] - y0, WHEEL_RIM[2], WHEEL_RIM[3]
    yy, xx = np.mgrid[0:p.shape[0], 0:p.shape[1]]
    inside = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 0.62
    lum = p[..., :3].astype(int).sum(2)
    ring = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 >= 0.62) & (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1.1)
    order = np.argsort(lum[ring])
    hub = tuple(int(v) for v in p[inside][np.argsort(lum[inside])[0]][:3]) + (255,)        # the darkest inside
    spoke = tuple(int(v) for v in p[ring][order[len(order) * 3 // 4]][:3]) + (255,)        # the rim's grey
    knob = tuple(min(255, int(v * 1.35)) for v in p[ring][order[-1]][:3]) + (255,)         # its highlight, lifted
    out = []
    for i in range(frames):
        t = 2 * np.pi * i / frames
        f = np.zeros_like(p)
        f[inside] = hub
        for k in range(4):
            a = t + k * np.pi / 2
            for r in np.linspace(0.0, 0.78, 12):
                x, y = int(round(cx + r * rx * np.cos(a))), int(round(cy + r * ry * np.sin(a)))
                if 0 <= y < f.shape[0] and 0 <= x < f.shape[1]:
                    f[y, x] = spoke
        kx, ky = int(round(cx + 0.9 * rx * np.cos(t))), int(round(cy + 0.9 * ry * np.sin(t)))
        for dy in (0, 1):
            for dx in (0, 1):
                if 0 <= ky + dy < f.shape[0] and 0 <= kx + dx < f.shape[1]:
                    f[ky + dy, kx + dx] = knob
        out.append(f)
    S.save_sheet(out, "sprites/valve_turn.png", frame_rate=8, scale=2.0)


HOOK_FIST = (52, 34)     # gus_hook.png frame 0: his raised fist's top (parts/yard.py _THREAD), game px
SOCK_KNOT = (4, 3)       # sock_on_roof.png: the knot, top-left of the lying sock


def _feet(f):
    """(the middle of his feet, his lowest row) in a frame."""
    al = f[..., 3] > 0
    ys = np.nonzero(al.any(axis=1))[0]
    xs = np.nonzero(al[ys.max() - 5:ys.max() + 1].any(axis=0))[0]
    return (xs.min() + xs.max()) // 2, ys.max()


def _up_fist(f):
    """take_up's lowered closed fist (frame 1), as parts/shared.py _fist_up finds it: right of his crown."""
    a = f[..., 3] > 40
    top = next(y for y in range(a.shape[0]) if a[y].any())
    head = max(np.nonzero(a[y])[0].max() for y in range(top, top + 3))
    fist = [y for y in range(top, top + 30) if np.nonzero(a[y])[0].max() > head + 8][:8]
    return int(np.median([np.nonzero(a[y])[0].max() for y in fist])) - 3, int(round(sum(fist) / len(fist)))


def hook_sock():
    """gus_hook_sock.png (polish round 5: "the sock vanishes instead of dropping into his hands"): the sock caught in
    his raised fist (gus_hook's frame 0, its loose line taken off right of the forearm, the roof's sock sprite hung by
    its knot from the fist), then his arm brought down with it (take_up's lowered fist, from behind, the sock in it),
    feet where gus_hook's stand, one frame size."""
    hook = frames("gus_hook", 2)[0]
    up = frames("gus_take_up", 2)[1]
    sock = np.array(Image.open("sprites/sock_on_roof.png").convert("RGBA"))
    # the loose line Gemini drew from the fist down his right side: one or two dark pixels a row, right of the forearm
    for y in range(HOOK_FIST[1] + 6, hook.shape[0]):
        row = np.nonzero(hook[y, :, 3])[0]
        if len(row):
            runs = np.split(row, np.nonzero(np.diff(row) > 1)[0] + 1)
            if len(runs) > 1 and len(runs[-1]) <= 2 and runs[-1][0] > HOOK_FIST[0] - 4:
                hook[y, runs[-1]] = 0
    from scipy import ndimage
    lab, _ = ndimage.label(hook[..., 3] > 0)              # what is left of the line: specks off the figure
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if (lab[sl] == i).sum() < 40:
            hook[lab == i] = 0
    fx, fy = _feet(hook)
    ux, uy = _feet(up)
    W = 2 * (max(fx, hook.shape[1] - fx, ux, up.shape[1] - ux) + sock.shape[1])
    H = max(hook.shape[0], up.shape[0])
    out = []
    for f, (px, py), (hx, hy) in ((hook, (fx, fy), (HOOK_FIST[0], HOOK_FIST[1] + 3)), (up, (ux, uy), _up_fist(up))):
        cell = np.zeros((H, W, 4), np.uint8)
        x0, y0 = W // 2 - px, H - 1 - py
        cell[y0:y0 + f.shape[0], x0:x0 + f.shape[1]] = f
        sx, sy = x0 + hx - SOCK_KNOT[0], y0 + hy - SOCK_KNOT[1]
        m = sock[..., 3] > 0
        reg = cell[sy:sy + sock.shape[0], sx:sx + sock.shape[1]]
        reg[m] = sock[m]
        # the fist over the knot: his own pixels within 3 of the fist's point drawn again on top
        k = f[max(0, hy - 3):hy + 3, max(0, hx - 3):hx + 4]
        km = k[..., 3] > 0
        cell[y0 + max(0, hy - 3):y0 + hy + 3, x0 + max(0, hx - 3):x0 + hx + 4][km] = k[km]
        out.append(cell)
    S.save_sheet(out, "sprites/gus_hook_sock.png", frame_rate=1, scale=2.0, loop=False)
    return W, H


# Polish round 7 (the independent panel: the shower mirror vanished from the wall while his fist was still up, never
# seen in his hand): take_up's two frames, the open hand at the mirror and then the fist brought down with the steel
# mirror in it, a paperback-sized plate of polished steel drawn in code, seen edge-on to us at a slant, gripped at its
# foot. The generator hides the wall's mirror on frame 1, as it shows in his fist.
HELD_MIRROR = ["oooooooo.",
               "oWHHMMMoo",
               "oHHMMMMDo",
               "oHMMMMDDo",
               "oMMMMDDDo",
               "oMMMDDDMo",
               "oMMDDDMMo",
               "oMDDDMMMo",
               "oDDDMMMMo",
               "oDDMMMMHo",
               "oDMMMMHHo",
               "ooMMMHHWo",
               ".oooooooo"]          # 9 x 13: a steel plate, a highlight running across it, the outline dark
HELD_MIRROR_INK = {"o": (46, 50, 58), "W": (238, 242, 244), "H": (196, 204, 210), "M": (150, 158, 166), "D": (112, 118, 128)}
HELD_GRIP = 3            # its bottom rows inside his fist


def take_mirror():
    """gus_take_mirror.png: take_up's two frames with the steel mirror in the lowered fist on frame 1 (the fist drawn
    again over its foot), the same frame size as take_up, so the step plays it where take_up stood."""
    up, down = frames("gus_take_up", 2)
    fx, fy = _up_fist(down)
    a = down[..., 3] > 40
    top = next(y for y in range(a.shape[0]) if a[y, fx - 4:fx + 5].any())    # the fist's top row, over its point
    h, w = len(HELD_MIRROR), len(HELD_MIRROR[0])
    x0, y0 = fx - w // 2 - 2, top - h + HELD_GRIP        # _up_fist gives its point near the knuckles' right end
    out = down.copy()
    for y, row in enumerate(HELD_MIRROR):
        for x, ch in enumerate(row):
            if ch in HELD_MIRROR_INK and 0 <= y0 + y and 0 <= x0 + x < out.shape[1]:
                out[y0 + y, x0 + x] = (*HELD_MIRROR_INK[ch], 255)
    fist = down[top:top + HELD_GRIP + 1]                  # his knuckles over the plate's foot
    m = fist[..., 3] > 0
    out[top:top + HELD_GRIP + 1][m] = fist[m]
    assert y0 >= 0, "gus_take_mirror: no room over the fist"
    S.save_sheet([up, out], "sprites/gus_take_mirror.png", frame_rate=2, scale=2.0, loop=False)


# Polish round 11 (Dec 27 2026): the blade cut from the edit floated apart from his fist, pointed down-left at the
# floor and barely moved. It is drawn in code instead, on the bare frame (sprite px, the frame's top-left at game
# (196, 145) for SAW_AT): rooted in the wrapped fist, pointing up into the grille's lower-left bolt (game (219, 186)),
# sliding SAW_STROKE px along itself each frame, the forearm a pixel higher on the push.
SAW_ROOT = (28, 55)           # inside the wrapped fist's top
SAW_BOLT = (23, 41)           # the grille's lower-left bolt
SAW_FOREARM = (18, 50, 48, 67)  # the lower forearm and fist (x0, y0, x1, y1), raised on the push
SAW_STROKE = 4


def saw_stroke(bare, back, lift):
    """The bare kneel with the blade drawn from the fist toward SAW_BOLT, its tip `back` px short of 1.5 px past the
    bolt, the forearm raised `lift` rows. Steel one pixel wide with a glint every fourth, outlined where it meets air."""
    f = bare.copy()
    if lift:
        x0, y0, x1, y1 = SAW_FOREARM
        part = bare[y0:y1, x0:x1].copy()
        f[y0:y1, x0:x1] = 0
        sub = f[y0 - lift:y1 - lift, x0:x1]
        m = part[..., 3] > 0
        sub[m] = part[m]
        rows = np.arange(y0, y1)[:, None] >= y1 - lift           # the arm's old foot: the body behind it back
        hole = (f[y0:y1, x0:x1, 3] == 0) & (bare[y0:y1, x0:x1, 3] > 0) & rows
        f[y0:y1, x0:x1][hole] = bare[y0:y1, x0:x1][hole]
    rx, ry = SAW_ROOT[0], SAW_ROOT[1] - lift
    ux, uy = SAW_BOLT[0] - SAW_ROOT[0], SAW_BOLT[1] - SAW_ROOT[1]
    n = (ux * ux + uy * uy) ** .5
    ux, uy = ux / n, uy / n
    tip = n + 1.5 - back
    pts = []
    for i in range(int(round(tip * 3)) + 1):
        p = (int(round(rx + ux * i / 3)), int(round(ry + uy * i / 3)))
        if p not in pts:
            pts.append(p)
    steel = [(x, y) for x, y in pts if f[y, x, 3] == 0]          # inside the fist the fist covers it
    for x, y in steel:
        d = ((x - rx) ** 2 + (y - ry) ** 2) ** .5
        f[y, x] = (*BLADE[2 if int(d) % 4 == 2 else 1], 255)
    for x, y in steel:
        for dx, dy in ((-1, 0), (1, 0), (0, -1)):
            if (x + dx, y + dy) not in steel and f[y + dy, x + dx, 3] == 0:
                f[y + dy, x + dx] = (*BLADE[0], 255)
    return f


def main():
    print("gus_hook_sock %d x %d" % hook_sock())
    (_, _, bare), anchor = grille_saw()
    push, pull = saw_stroke(bare, 0, 1), saw_stroke(bare, SAW_STROKE, 0)
    S.save_sheet([push, pull, push, pull], "sprites/gus_saw.png", frame_rate=4, scale=2.0)
    print(f"gus_saw 4 x {push.shape[1]}x{push.shape[0]} at ({anchor[0]}, {anchor[1]})")
    kneel_reach()
    lift(bare)
    crouch_down()
    saw_up()
    valve_chain()
    valve_turn()
    take_spork()
    grille_parts()
    take_mirror()
    print("gus_take_mirror, gus_take_spork, gus_kneel_reach, gus_lift, gus_crouch_down, gus_saw_up, valve_chain, valve_turn")


if __name__ == "__main__":
    main()
