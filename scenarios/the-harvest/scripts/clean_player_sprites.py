"""Clean up the player's sprite sheets: hard edges, no halo, no stray specks, a consistent front walk.

    cd scenarios/the-harvest && python3 scripts/clean_player_sprites.py
    python3 scripts/build_helmet_sheets.py && python3 scripts/build_talk_sheet.py   # they are built from these

Reads the sheets as they were made (sprites/source/character_{walk,idle,standup,rope}.png, never written) and writes
sprites/character_*.png. Per frame:
  1. hard alpha: every pixel is either solid or gone (the walk frames had ~2,800 half-transparent edge pixels each,
     which drew as a soft light or dark rim over the paintings);
  2. halo: edge pixels much lighter than the figure just inside them (keying leftovers) are removed, twice;
  3. specks: 1-pixel-wide whiskers are opened away and any piece not joined to the body is dropped (the keyed
     outline left loose dark fragments and dots around his legs, arms and hair);
  4. pixels that were half see-through (the trousers were keyed pale) are repainted from the solid cloth around them;
  5. every standing frame's lowest pixel goes on one ground row (one walk frame had both feet 10 px up, so he
     hopped once a stride, and the walk stood 4 px lower than the idle, so he dipped when he set off);
  6. the walk frames are sharpened a little, so they are as crisp as the idle frames he stops on.
The front walk row (walking toward or away from the camera) used two side-on frames and two front frames, so he
turned sideways every other step. It is now the two front frames and the same two with the legs mirrored
(below the tunic's hem), so his feet alternate while the rest of him stays put.
"""
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

FW, FH = 300, 410
GROUND = 405           # every standing frame's lowest pixel (the sole of the planted foot) sits on this row
HEM = 280              # below his tunic's hem: the trousers and boots
SRC, OUT = 'sprites/source/', 'sprites/'
MIRROR_BELOW = 305     # front walk: rows below this (below his hands and the tunic's hem) are mirrored for the other foot


def clean(frame, sharpen=False):
    a = np.asarray(frame.convert('RGBA')).copy()
    alpha = a[..., 3]
    body = (alpha >= 24) | (ndimage.binary_fill_holes(alpha >= 24) & (alpha > 0))   # half see-through trousers go solid
    # the keying also punched small see-through holes in the trousers: close gaps up to ~5 px on the legs
    yy, xx = np.mgrid[-3:4, -3:4]
    legs = ndimage.binary_closing(body, (xx * xx + yy * yy) <= 9)
    legs[:HEM] = False
    patched = legs & ~body
    body |= legs
    rim = body & ~ndimage.binary_erosion(body, np.ones((3, 3), bool))
    body &= ~(rim & (alpha < 128))                       # the soft outer rim goes
    rgb = a[..., :3].astype(np.float32)
    lum = rgb @ np.array([0.3, 0.59, 0.11], np.float32)
    k = np.ones((3, 3), bool)
    for _ in range(2):                                   # light rim left by the keying
        inner = ndimage.binary_erosion(body, k)
        edge = body & ~inner
        n = ndimage.convolve(inner.astype(np.float32), np.ones((5, 5), np.float32), mode='constant')
        s = ndimage.convolve(np.where(inner, lum, 0), np.ones((5, 5), np.float32), mode='constant')
        inside = np.divide(s, n, out=np.full_like(s, 255), where=n > 0)
        body &= ~(edge & (lum > inside + 45) & (lum > 110))
    body = ndimage.binary_opening(body, np.ones((2, 2), bool))
    lab, n = ndimage.label(body, np.ones((3, 3), bool))
    if n:
        sizes = ndimage.sum(body, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1 + int(np.argmax(sizes))] = True
        keep[1:][sizes >= 400] = True                    # a big separate piece (an arm off the body) is real
        body = keep[lab]
    # pixels that were half see-through carry the washed-out keyed colour: repaint them from the solid pixels
    # around them (a normalised blur), so the trousers are one cloth, not pale patches
    solid = (alpha >= 200) & body
    weak = (body & ~solid) | patched
    mx, mn = a[..., :3].max(-1).astype(np.float32), a[..., :3].min(-1).astype(np.float32)
    pale = ((mx - mn) < 0.14 * np.maximum(mx, 1)) & (lum > 112)
    pale[:HEM] = False                                   # pale grey on the legs is keyed-out cloth, not a highlight
    weak |= body & pale
    solid &= ~weak
    if weak.any():
        w = ndimage.gaussian_filter(solid.astype(np.float32), 2.5)
        for ch in range(3):
            v = ndimage.gaussian_filter(np.where(solid, a[..., ch], 0).astype(np.float32), 2.5)
            fill = np.divide(v, w, out=a[..., ch].astype(np.float32), where=w > 0.02)
            a[..., ch] = np.where(weak, np.clip(fill, 0, 255), a[..., ch]).astype(np.uint8)
    a[..., 3] = np.where(body, 255, 0)
    a[~body, :3] = 0
    out = Image.fromarray(a)
    if sharpen:
        rgb = out.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=2))
        out = Image.merge('RGBA', (*rgb.split(), out.getchannel('A')))
    return out


def ground(frame):
    """Put the planted foot on the ground row, so he doesn't hop when a frame's feet were drawn higher."""
    rows = np.nonzero(np.asarray(frame)[..., 3].any(axis=1))[0]
    dy = GROUND - int(rows.max())
    if not dy:
        return frame
    out = Image.new('RGBA', frame.size, (0, 0, 0, 0))
    out.paste(frame, (0, dy))
    return out


def cells(sheet, cols, rows):
    return [[sheet.crop((c * FW, r * FH, c * FW + FW, r * FH + FH)) for c in range(cols)] for r in range(rows)]


def mirror_legs(frame):
    """The same front pose with the other foot forward: mirror the legs (below his hands and the tunic's hem)
    about the body's centre line, keep everything above as it is."""
    a = np.asarray(frame)
    hips = a[MIRROR_BELOW - 45:MIRROR_BELOW - 15, :, 3] > 0
    xs = np.nonzero(hips.any(axis=0))[0]
    cx = (xs.min() + xs.max()) / 2
    low = frame.crop((0, MIRROR_BELOW, FW, FH)).transpose(Image.FLIP_LEFT_RIGHT)
    shift = int(round(2 * cx - (FW - 1)))                # mirror about cx, not the cell centre
    out = frame.copy()
    out.paste((0, 0, 0, 0), (0, MIRROR_BELOW, FW, FH))
    canvas = Image.new('RGBA', (FW, FH - MIRROR_BELOW), (0, 0, 0, 0))
    canvas.paste(low, (shift, 0))
    out.alpha_composite(canvas, (0, MIRROR_BELOW))
    return out


def save(grid, name):
    sheet = Image.new('RGBA', (FW * len(grid[0]), FH * len(grid)), (0, 0, 0, 0))
    for r, row in enumerate(grid):
        for c, f in enumerate(row):
            sheet.alpha_composite(f, (c * FW, r * FH))
    sheet.save(OUT + name, optimize=True)
    print(OUT + name, sheet.size)


walk = [[ground(clean(f, sharpen=True)) for f in row] for row in cells(Image.open(SRC + 'character_walk.png'), 4, 2)]
front_a, front_b = walk[1][2], walk[1][3]
walk[1] = [front_a, front_b, mirror_legs(front_a), mirror_legs(front_b)]
save(walk, 'character_walk.png')

idle = cells(Image.open(SRC + 'character_idle.png'), 12, 2)
save([[ground(clean(f)) for f in row] for row in idle], 'character_idle.png')
save([[ground(clean(f)) for f in row] for row in cells(Image.open(SRC + 'character_standup.png'), 4, 1)], 'character_standup.png')
save([[clean(f) for f in row] for row in cells(Image.open(SRC + 'character_rope.png'), 4, 1)], 'character_rope.png')
