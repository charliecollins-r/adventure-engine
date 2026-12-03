#!/usr/bin/env python3
"""Gus's sprite sheets from the owner's Gemini sheets (art Steps 11 to 18), on the rooms' pixel grid.

Keys out the blue, separates the frames, scales every sheet to Gus's size (Gemini draws each sheet at
its own size), and lines the frames up. Gemini's sheets are already pixel art (about 5.3 raw pixels a
cell), so each cell is read at its centre (advkit.pixgrid) with the sheet's own colours, never averaged:
averaging onto a grid that doesn't line up is what made him blurry. The rooms are 480x270 game pixels, so
every sheet is drawn at scale 2.0 and lands pixel-exact on the backgrounds.

Writes (run from the scenario folder):
  sprites/gus_idle.png   12 columns x 3 rows (down, right, up): a baked idle loop
  sprites/gus_walk.png    6 columns x 3 rows (right, down, up)
  sprites/gus_talk.png    4 columns x 1 row (down): mouth closed, oo, open, wide
  sprites/gus_kneel_bail.png, gus_kneel_talk.png   kneeling at the toilet (faces right)
  sprites/gus_lie_back.png, gus_lie_side.png       lying on the bunk (head to the right, on the pillow)
  sprites/gus_saw.png                              kneeling at the grille from behind, sawing (4 frames)
  sprites/gus_mirror.png, gus_hook.png             the mirror signal and fishing the sock off the yard roof (2 frames each)
  sprites/gus_slot.png, gus_crouch.png             at the door: passing something through the slot; crouched at the gap
  sprites/gus_crawl.png                            crawling into the hole (4 frames, the black square on the painted hole)
and prints the frame sizes and object fields.
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, sample

TARGET = 120          # standing body height in game pixels (about 240 screen pixels in the 960x540 picture)
KNEEL = 87.5          # kneeling height
LIE = 115             # lying length, head to toe
PAD = 2
IDLE_LOOP = [0, 0, 0, 1, 0, 0, 2, 0, 0, 0, 3, 3]
WALK_STEPS = 6        # the side walk's 6 frames; the front and back rows' 5 frames are spread over 6 steps
TALK_ORDER = [0, 3, 1, 2]   # closed, oo, slightly open, wide: from the sheet's closed, slight, wide, oo

def frames(path, count=None):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    if count:   # figures that touch (hands nearly meeting): cut at the emptiest column near each even split
        fg = (~blue).sum(0)
        xs = np.nonzero(fg)[0]; x0, x1 = xs.min(), xs.max()
        for k in range(1, count):
            c = int(x0 + (x1 - x0) * k / count); lo, hi = c - 60, c + 60
            cut = lo + int(np.argmin(fg[lo:hi]))
            blue[:, cut] = True
    lab, n = ndimage.label(~blue)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        if m.sum() < 3000:
            continue
        m = ndimage.binary_fill_holes(m)
        rgba = np.zeros(m.shape + (4,), np.uint8)
        rgba[..., :3] = a[sl]
        rgba[..., 3] = m * 255
        out.append(((sl[0].start // 200, sl[1].start), (rgba, (sl[0].start, sl[1].start))))   # reading order: rows, then left to right
    return [f for _, f in sorted(out, key=lambda t: t[0])]

def shrink(rgba, k, grid, off):
    """One game pixel per cell of the sheet's grid (step 1/k raw pixels), read at the cell's centre."""
    step = 1 / k; _, _, ox, oy = grid
    out = sample(rgba, step, step, ox - off[1], oy - off[0]).copy()
    out[..., 3] = (out[..., 3] >= 128) * 255
    al = out[..., 3] > 0
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)   # blue-screen fringe
    out[tint, :3] = (40, 34, 40)
    return out

def sized(path, target, measure='h', count=None):
    fs = frames(path, count)
    ref = (max(f.shape[0] for f, _ in fs) if measure == 'max' else
           np.median([f.shape[0] if measure == 'h' else f.shape[1] for f, _ in fs]))
    k = target / ref
    g = grid_of(np.asarray(Image.open(path).convert('RGB')), 1 / k)
    return [shrink(f, k, g, off) for f, off in fs]

def place(f, W, H, anchor='head'):
    """Into a W x H cell, feet on the bottom row; 'head' keeps the head still, 'left'/'right' an edge."""
    cell = np.zeros((H, W, 4), np.uint8)
    al = f[..., 3] > 0
    if anchor == 'head':
        top = al[: max(1, f.shape[0] // 3)]
        cx = np.nonzero(top.any(0))[0].mean() if top.any() else f.shape[1] / 2
        x0 = int(round(W / 2 - cx))
    elif anchor == 'left':
        foot = al[-max(1, f.shape[0] // 6):]
        x0 = PAD - np.nonzero(foot.any(0))[0].min()
    else:
        x0 = W - PAD - f.shape[1]
    x0 = min(max(x0, 0), W - f.shape[1])
    cell[H - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return cell

def grid(rows):
    return np.concatenate([np.concatenate(r, axis=1) for r in rows], axis=0)

def steps(fs, n):
    return [fs[min(len(fs) - 1, int(i * len(fs) / n))] for i in range(n)]

model = sized('sprites/raw/gus_model_raw.webp', TARGET)        # front, side (right), back
idle = sized('sprites/raw/gus_idle_raw.webp', TARGET)
def one(path, idx, target=TARGET):
    """One figure from a picture (in reading order), read on that picture's own grid at the standing height."""
    f, off = frames(path)[idx]
    k = target / f.shape[0]
    return shrink(f, k, grid_of(np.asarray(Image.open(path).convert('RGB')), 1 / k), off)

def tone_like(f, ref):
    """Gemini painted the reaching frame's near leg a flat, hotter orange (about 248,100,0) than the trousers in the
    other frames: bring those pixels to the reference frame's near-leg orange, keeping their shading."""
    def hot(x):
        r, g, b = (x[..., i].astype(int) for i in range(3))
        return (x[..., 3] > 0) & (r > 232) & (g > 70) & (g < 140) & (b < 40)
    def leg_orange(x):   # the reference's lighter trouser shade
        r, g, b = (x[..., i].astype(int) for i in range(3))
        m = (x[..., 3] > 0) & (r > 190) & (r - b > 150) & (g > 80) & (g < 130)
        return np.median(x[m][:, :3].astype(float), axis=0)
    f = f.copy(); m = hot(f)
    src = np.median(f[m][:, :3].astype(float), axis=0)
    tgt = leg_orange(ref); out = f[m, :3].astype(float)
    out[:, :2] *= tgt[:2] / np.maximum(src[:2], 1)        # red and green by ratio, keeping the shading
    out[:, 2] += tgt[2] - src[2]                            # blue is near 0 in both: shift it, never multiply
    f[m, :3] = np.clip(out, 0, 255).astype(np.uint8)
    return f

# The side walk, a full cycle. Gemini will only ever lead with the near leg when it draws a whole sheet, so the
# frames come from four pictures: the stride, settle and passing pose with the near leg leading (try 3), the reach
# and the stride with the FAR leg leading (try 4: an edit with stick legs in empty slots, then its feet fixed),
# and the near leg swinging through (an edit with one stick slot).
_v3 = sized('sprites/raw/gus_walk_v3_raw.webp', TARGET)
walk_r = [_v3[0], _v3[1], _v3[2],                                                   # stride (near leg front), settle, pass
          tone_like(one('sprites/raw/gus_walk_reach_raw.webp', 1), _v3[0]),        # far leg reaching forward
          one('sprites/raw/gus_walk_v5_raw.webp', 6),                              # stride, far leg front, near leg behind
          one('sprites/raw/gus_walk_pass2_raw.png', 1)]                            # near leg swinging through
walk_d = sized('sprites/raw/gus_walk_down_raw.webp', TARGET)
walk_u = sized('sprites/raw/gus_walk_up_raw.webp', TARGET)
talk = sized('sprites/raw/gus_talk_raw.webp', TARGET, count=4)
kneel = sized('sprites/raw/gus_kneel_raw.webp', KNEEL)
lie = sized('sprites/raw/gus_lie_raw.webp', LIE, measure='w')
saw = sized('sprites/raw/gus_saw_raw.webp', KNEEL)                 # kneeling from behind, sawing
# mirror up, tilt, reach up with the line, pull down (arm above the head). Each pose is built at the size it is shown
# (scale 2.0, one sprite pixel per game pixel), so its pixels are the room's pixels.
arm_m = sized('sprites/raw/gus_mirror_hook_raw.webp', TARGET * 1.08 * 2.3 / 2.5)
arm_h = sized('sprites/raw/gus_mirror_hook_raw.webp', TARGET * 1.08 * 2.17 / 2.5)
slot = sized('sprites/raw/gus_slot_raw.webp', TARGET, measure='max')   # push through the slot, crouch and listen, stand

# Crawling into the hole: Gemini drew the hole as a black square behind him. Cut every frame the same size,
# centred on the square (the first, kneeling, frame on him), so the square lands on the painted hole.
def crawl_frames():
    a = np.asarray(Image.open('sprites/raw/gus_crawl_raw.webp').convert('RGB')).astype(int)
    g = grid_of(a.astype(np.uint8), 1 / CRAWL_K)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    out = []
    for cx in CRAWL_CX:
        x0, x1 = cx - CRAWL_W // 2, cx + CRAWL_W // 2
        rgba = np.zeros((CRAWL_Y1 - CRAWL_Y0, CRAWL_W, 4), np.uint8)
        rgba[..., :3] = a[CRAWL_Y0:CRAWL_Y1, x0:x1]
        rgba[..., 3] = (~blue[CRAWL_Y0:CRAWL_Y1, x0:x1]) * 255
        out.append(shrink(rgba, CRAWL_K, g, (CRAWL_Y0, x0)))
    return out
CRAWL_CX = [201, 541, 874, 1203]          # the kneeling figure, then the square's centre in each frame
CRAWL_W, CRAWL_Y0, CRAWL_Y1 = 330, 150, 600
CRAWL_K = 50.5 / 208                      # the square (208 raw pixels) = the painted hole (101 units = 50.5 game pixels)
crawl = crawl_frames()
lie = [np.ascontiguousarray(f[:, ::-1]) for f in lie[:3]] + lie[3:]   # Gemini drew him head-left: the pillow is on the right

stand = model + idle + walk_r + walk_d + walk_u + talk
W = max(f.shape[1] for f in stand) + 2 * PAD
H = max(f.shape[0] for f in stand) + PAD
sheets = {
    'gus_idle': grid([[place(idle[i], W, H) for i in IDLE_LOOP], [place(model[1], W, H)] * 12, [place(model[2], W, H)] * 12]),
    'gus_walk': grid([[place(f, W, H) for f in steps(walk_r, WALK_STEPS)],
                      [place(f, W, H) for f in steps(walk_d, WALK_STEPS)],
                      [place(f, W, H) for f in steps(walk_u, WALK_STEPS)]]),
    'gus_talk': grid([[place(talk[i], W, H) for i in TALK_ORDER]]),
}
KW, KH = max(f.shape[1] for f in kneel) + 2 * PAD, max(f.shape[0] for f in kneel) + PAD
sheets['gus_kneel_bail'] = grid([[place(kneel[i], KW, KH, 'left') for i in (0, 1)]])     # lean in, scoop
sheets['gus_kneel_talk'] = grid([[place(kneel[2], KW, KH, 'left')]])                       # head down to the bowl
AW, AH = max(f.shape[1] for f in arm_m) + 2 * PAD, max(f.shape[0] for f in arm_m) + PAD
sheets['gus_mirror'] = grid([[place(arm_m[i], AW, AH) for i in (0, 1)]])
HW, HH = max(f.shape[1] for f in arm_h) + 2 * PAD, max(f.shape[0] for f in arm_h) + PAD
sheets['gus_hook'] = grid([[place(arm_h[i], HW, HH) for i in (2, 3)]])
OW, OH = max(f.shape[1] for f in slot) + 2 * PAD, max(f.shape[0] for f in slot) + PAD
sheets['gus_slot'] = grid([[place(slot[0], OW, OH)]])
sheets['gus_crouch'] = grid([[place(slot[1], OW, OH)]])
sheets['gus_crawl'] = grid([crawl])
SW, SH = max(f.shape[1] for f in saw) + 2 * PAD, max(f.shape[0] for f in saw) + PAD
sheets['gus_saw'] = grid([[place(f, SW, SH) for f in saw]])
LW, LH = max(f.shape[1] for f in lie) + 2 * PAD, max(f.shape[0] for f in lie) + PAD
sheets['gus_lie_back'] = grid([[place(lie[i], LW, LH, 'right') for i in (0, 0, 0, 1, 2, 2)]])   # eyes open, then closing
sheets['gus_lie_side'] = grid([[place(lie[3], LW, LH, 'right')]])                                # asleep on his side

# the sheets' own colours (no palette cut: the cells already hold Gemini's flat pixel-art colours)
for name, img in sheets.items():
    Image.fromarray(img.astype(np.uint8), 'RGBA').save(f'sprites/{name}.png')
print(f'standing frame {W}x{H}; kneel {KW}x{KH}; saw {SW}x{SH}; lie {LW}x{LH}; mirror {AW}x{AH}; hook {HW}x{HH}; slot {OW}x{OH}; crawl {crawl[0].shape[1]}x{crawl[0].shape[0]} (all drawn at scale 2.0)')
