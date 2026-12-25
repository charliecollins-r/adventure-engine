#!/usr/bin/env python3
"""Gus's sprite sheets from the owner's Gemini sheets (art Steps 11 to 18), on the rooms' pixel grid.

Keys out the blue, separates the frames, scales every sheet to Gus's size (Gemini draws each sheet at
its own size), and lines the frames up. Gemini's sheets are already pixel art (about 5.3 raw pixels a
cell), so each cell is read at its centre (advkit.pixgrid) with the sheet's own colours, never averaged:
averaging onto a grid that doesn't line up is what made him blurry. The rooms are 480x270 game pixels, so
every sheet is drawn at scale 2.0 and lands pixel-exact on the backgrounds.

Writes (run from the adventure folder):
  sprites/gus_idle.png   12 columns x 3 rows (down, right, up): a baked idle loop
  sprites/gus_walk.png    6 columns x 3 rows (right, down, up)
  sprites/gus_kneel_bail.png, gus_kneel_talk.png   kneeling at the toilet (faces right)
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

PAD = 2
WALK_STEPS = 6        # six frames a row, the strides on columns 0 and 3 (footsteps.cjs)
WALK_SIDE = [1, 3, 2, 4, 0, 5]   # gus_v2_walk_side: far leg back (contact), its settle, pass, near leg forward, pass, pass
SLOT_SCALE = 175 / 146           # the food-slot sheet came back drawn large (175 cells standing): read at his height
EYES_REST = (12, [27, 34])       # the eye row and each eye's three cells (white, pupil, white) on idle[0], as read
EYES_SHIFT = (12, [26, 33])      # on idle[1], his weight shifted
EYES_PROFILE = (12, [23])        # the profile's one eye (blinks only)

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

# Gus's second drawing (Dec 22 2026): every standing, walking, kneeling and reaching frame from the gus_v2 sheets, read
# on their own grid, SHRINK cells to a game pixel (gus_v2.py): he is HEIGHT (126) game pixels tall. His eyes are drawn by
# code on the game grid (eyes() below): whites and pupils that read at 1x, blinks at uneven times, a glance aside.
from gus_v2 import sheet as v2, HEIGHT  # noqa: E402
V2 = 'sprites/raw/gus_v2_{}_raw.png'
model = v2(V2.format('model'))               # front, front, three-quarter, three-quarter, back, back
idle = v2(V2.format('idle'))                 # front, weight shifted, three-quarter, hand on the chin, front, right profile
side_walk = v2(V2.format('walk_side'))       # strict right profile, six frames (WALK_SIDE picks the cycle)
walk_d = v2('sprites/raw/gus_walk_down_raw.webp')   # drawn on the rooms' grid already (147 cells): the seed of this set
walk_u = v2(V2.format('walk_up'))
kneel = v2(V2.format('kneel'))               # reach into the bowl, the cup, head down to the pipe, upright
mirror_hook = v2(V2.format('mirror_hook'))   # the mirror up (three), the line: reach, pull, pull
slot = v2(V2.format('slot'), scale=SLOT_SCALE)      # push through the slot, crouch and listen, stand

# His eyes, drawn by code on the front-facing drawings (the owner, Dec 22 2026: "make sure his eyes are well animated").
# Each eye is three cells on its row: white, pupil, white. EYES: the eye row and the three cells' left x of each eye in
# each front drawing, read off the drawings at 1x; a blink paints the row his upper lid's skin with a dark lash cell,
# a glance moves the pupil one cell aside.
WHITE, PUPIL, LASH = (226, 216, 200, 255), (28, 22, 24, 255), (70, 44, 36, 255)

def eye_frame(f, row, lefts, mode):
    f = f.copy()
    lid = f[row + 1, lefts[0] + 1].copy()                     # his skin just under the eye
    lid[:3] = (lid[:3].astype(int) * 0.82).astype(np.uint8)   # an eyelid a shade darker than the cheek
    for x in lefts:
        if mode == 'blink':
            f[row, x:x + 3] = lid
            f[row, x + 1] = LASH
        else:
            f[row, x:x + 3] = WHITE
            p = {'open': 1, 'left': 0, 'right': 2}[mode]
            f[row, x + p] = PUPIL
    return f

FRONT = {}      # name -> (frame, eye row, [left x of each eye]) on the drawing as read (before placing)
# Crawling into the hole (gus_v2_crawl): Gemini drew the hole as a black square, bigger than the painted one (the vent's
# hole is 52 x 30 game pixels, at the height of his hips as he kneels). Each frame is cut the same size, centred on its
# square and read on the sheet's own grid; the square's black outside the painted hole's rectangle (and the square's
# own outline) is cleared, so only the real hole is black and he goes into it.
CRAWL_CX = [201.5, 528.5, 857, 1181.5]    # raw x of each frame's square centre
CRAWL_SQ = (180, 405)                     # the squares' raw top and bottom
CRAWL_W, CRAWL_Y0, CRAWL_Y1 = 330, 170, 600
HOLE = (52, 30)                           # the painted hole (vent_grille's box, 103 x 79 units), game px
def crawl_frames():
    from gus_v2 import grid as g2, _blue, SHRINK
    path = V2.format('crawl')
    a = np.asarray(Image.open(path).convert('RGB'))
    sx, sy, ox, oy = g2(path)
    sx, sy = sx * SHRINK, sy * SHRINK          # his size (gus_v2.HEIGHT): SHRINK cells a game pixel
    blue = _blue(a)
    out = []
    for cx in CRAWL_CX:
        x0 = int(cx - CRAWL_W / 2)
        rgba = np.zeros((CRAWL_Y1 - CRAWL_Y0, CRAWL_W, 4), np.uint8)
        rgba[..., :3] = a[CRAWL_Y0:CRAWL_Y1, x0:x0 + CRAWL_W]
        rgba[..., 3] = (~blue[CRAWL_Y0:CRAWL_Y1, x0:x0 + CRAWL_W]) * 255
        f = sample(rgba, sx, sy, ox - x0, oy - CRAWL_Y0).copy()
        f[..., 3] = (f[..., 3] >= 128) * 255
        f[f[..., 3] == 0] = 0
        out.append(f)
    h, w = min(f.shape[0] for f in out), min(f.shape[1] for f in out)
    out = [np.ascontiguousarray(f[:h, :w]) for f in out]
    top, bot, mid = int(round((CRAWL_SQ[0] - CRAWL_Y0) / sy)), int(round((CRAWL_SQ[1] - CRAWL_Y0) / sy)), w // 2
    half = int(round((CRAWL_SQ[1] - CRAWL_SQ[0]) / sx / 2))
    sq = np.zeros((h, w), bool); sq[top - 2:bot + 2, mid - half - 2:mid + half + 2] = True
    inner = np.zeros((h, w), bool); inner[top + 2:bot - 2, mid - half + 2:mid + half - 2] = True
    hole = np.zeros((h, w), bool); hole[bot - HOLE[1]:bot, mid - HOLE[0] // 2:mid + HOLE[0] // 2] = True
    for f in out:
        dark = (f[..., 3] > 0) & (f[..., :3].max(2) < 25)
        line = (f[..., 3] > 0) & ((f[..., :3].max(2) < 90) | (f[..., 2].astype(int) > f[..., 0] + 40)) & (f[..., 2].astype(int) >= f[..., 0])   # the square's bluish outline
        f[(dark & sq & ~hole) | (line & sq & ~inner & ~hole)] = 0
        lab, n = ndimage.label(f[..., 3] > 0)          # what is left of the square's outline: thin specks, cleared
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            if (lab[sl] == i).sum() < 40:
                f[lab == i] = 0
        # the key leaves the outline blue-violet on this sheet (it was drawn against a lighter blue): the outline's
        # own dark brown, as on every other sheet of his
        f[(f[..., 3] > 0) & (f[..., 2].astype(int) > f[..., 0] + 30) & (f[..., 2].astype(int) > f[..., 1] + 30)] = (52, 34, 30, 255)
    return out, bot
crawl, CRAWL_HOLE_ROW = crawl_frames()     # the hole's bottom row in the frame: art.py anchors it on the painted hole

FRONT['rest'] = (idle[0], *EYES_REST)
FRONT['shift'] = (idle[1], *EYES_SHIFT)
rest, shift, chin, profile, back = idle[0], idle[1], idle[3], idle[5], model[4]
def E(name, mode):
    f, row, lefts = FRONT[name]
    return eye_frame(f, row, lefts, mode)
R, B, L, Rt, S_, SB = E('rest', 'open'), E('rest', 'blink'), E('rest', 'left'), E('rest', 'right'), E('shift', 'open'), E('shift', 'blink')
# the idle loop at IDLE_FPS: long rests, a blink at uneven gaps (one double), a glance each way, the weight shifted
# for a while, a hand to his chin
IDLE_SEQ = ([R] * 9 + [B] + [R] * 13 + [B] + [R] + [B] + [R] * 6 + [L] * 7 + [R] * 4 + [B] + [R] * 7 + [S_] * 11 + [SB] +
            [S_] * 7 + [R] * 3 + [Rt] * 5 + [R] * 6 + [B] + [R] * 3 + [chin] * 12 + [R] * 5)
IDLE_FPS = 6
# the profile blinks too (its one eye), less often
P_OPEN, P_BLINK = profile, eye_frame(profile, *EYES_PROFILE, 'blink') if EYES_PROFILE else profile
PROFILE_SEQ = [P_OPEN] * 20 + [P_BLINK] + [P_OPEN] * 26 + [P_BLINK] + [P_OPEN] * (len(IDLE_SEQ) - 48)
walk_r = [side_walk[i] for i in WALK_SIDE]

stand = [R, back, profile, chin, S_] + walk_r + walk_d + walk_u
W = max(f.shape[1] for f in stand) + 2 * PAD
H = max(f.shape[0] for f in stand) + PAD
sheets = {
    'gus_idle': grid([[place(f, W, H) for f in IDLE_SEQ], [place(f, W, H) for f in PROFILE_SEQ], [place(back, W, H)] * len(IDLE_SEQ)]),
    'gus_walk': grid([[place(f, W, H) for f in steps(walk_r, WALK_STEPS)],
                      [place(f, W, H) for f in steps(walk_d, WALK_STEPS)],
                      [place(f, W, H) for f in steps(walk_u, WALK_STEPS)]]),
}
KW, KH = max(f.shape[1] for f in kneel[:3]) + 2 * PAD, max(f.shape[0] for f in kneel[:3]) + PAD
sheets['gus_kneel_bail'] = grid([[place(kneel[i], KW, KH, 'left') for i in (0, 1)]])     # reach in, scoop
sheets['gus_kneel_talk'] = grid([[place(kneel[2], KW, KH, 'left')]])                       # head down to the bowl
AW, AH = max(f.shape[1] for f in mirror_hook[:3]) + 2 * PAD, max(f.shape[0] for f in mirror_hook[:3]) + PAD
sheets['gus_mirror'] = grid([[place(mirror_hook[i], AW, AH) for i in (0, 2)]])          # held up, then the flash
HW, HH = max(f.shape[1] for f in mirror_hook[3:]) + 2 * PAD, max(f.shape[0] for f in mirror_hook[3:]) + PAD
def unrod(cell):
    """The line Gemini drew up from his raised fist (a dark rod two pixels wide, set off from the knot) taken off: every
    top row two pixels or narrower, down to the fist. The generator draws the line itself, one game pixel from his
    fist to the sock's knot (parts/yard.py hook_thread; polish round 4)."""
    out = cell.copy()
    for y in range(out.shape[0]):
        n = int((out[y, :, 3] > 0).sum())
        if n > 2:
            break
        out[y] = 0
    return out
# reaching up the line (the line drawn by the generator), pulling it down; the pose holds the first (polish round 4:
# the two frames flipped between his back and his front every cycle)
sheets['gus_hook'] = grid([[unrod(place(mirror_hook[3], HW, HH)), place(mirror_hook[4], HW, HH)]])
OW, OH = max(f.shape[1] for f in slot) + 2 * PAD, max(f.shape[0] for f in slot) + PAD
sheets['gus_slot'] = grid([[place(slot[0], OW, OH)]])
sheets['gus_crouch'] = grid([[place(slot[1], OW, OH)]])
sheets['gus_crawl'] = grid([crawl])
CRAWL_ANCHOR = (round((431 + 534) / 2, 1), round(506 + (crawl[0].shape[0] - CRAWL_HOLE_ROW) * 720 / 270, 1))

# the sheets' own colours (no palette cut: the cells already hold Gemini's flat pixel-art colours)
for name, img in sheets.items():
    Image.fromarray(img.astype(np.uint8), 'RGBA').save(f'sprites/{name}.png')
print(f'idle {len(IDLE_SEQ)} columns at {IDLE_FPS} fps; standing frame {W}x{H}; kneel {KW}x{KH}; mirror {AW}x{AH}; hook {HW}x{HH}; slot {OW}x{OH}; crawl {crawl[0].shape[1]}x{crawl[0].shape[0]} at {CRAWL_ANCHOR} (all drawn at scale 2.0)')
