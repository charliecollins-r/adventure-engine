#!/usr/bin/env python3
"""The Wreck of the Marguerite: the reef's second cast, read from one Gemini sheet and set swimming in code
(owner, Dec 19 2026: "some more NPC kind of fish things, or just a little more danger here and there").

    sprites/raw/sea_life2.png   one sheet (scripts/prompts/sea_life2.txt, gemini-2.5-flash-image, bow.png attached for
                                its pixel size): a moray eel (with and without the hole the model drew round it), a
                                scorpionfish (twice), a French angelfish (twice), a parrotfish, a barracuda, a jack,
                                a spiny lobster, a moon jellyfish, an octopus

Each figure is read on its own pixel grid at the size it stands in the game (one value per cell, never averaged; the
same `read` as build_sprites.py) and cut flat. A swimmer patrols in place: its sheet is a band as wide as its beat,
the fish drawn a few game pixels further along in each frame, turning (mirrored, never redrawn) at each end, so the
loop is seamless and the engine moves nothing (no state: the soft-lock search and saves never see a fish).

Writes (each with its sidecar, advkit.sprites.save_sheet):
    sprites/jacks.png        a school of five jacks crossing a 120-pixel beat and back
    sprites/angelfish.png    an angelfish on a 64-pixel beat
    sprites/angelfish_port.png  the same angelfish on a 14-pixel beat, inside the stair hall's porthole (round 17)
    sprites/parrotfish.png   a parrotfish on an 80-pixel beat
    sprites/barracuda.png    a barracuda hanging on a 40-pixel beat, slow
    sprites/jelly.png        a moon jellyfish rising and sinking a few pixels
    sprites/lobster.png      still, in its corner (the purser's tenant reads it too: build_tenants.py)
    sprites/source/octopus.png  the reef sheet's octopus (unused since round 8: build_tenants.py draws the galley's in code)
    sprites/source/scorpionfish.png the hold's crate-top scorpionfish (still)
    sprites/source/moray.png the moray in its hole at the stern's rudder heel, breathing in and out (2 frames)
    sprites/moray_lunge.png  the same moray at full stretch, jaws open (the warning and the death)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from scipy import ndimage
from advkit import sprites as S, pixgrid as P

os.chdir(SCN)
SCALE = 2.0
OUTLINE = (20, 22, 34)
RAW = 'sprites/raw/sea_life2.png'


def fringe(cell):
    """Blue left on an edge by the key goes to the outline colour (build_sprites.py's fringe)."""
    c = cell.copy()
    rgb = c[..., :3].astype(int)
    al = c[..., 3] > 0
    blue = al & (rgb[..., 2] - rgb[..., :2].max(2) > 60) & (rgb[..., 2] > 120)
    edge = al & ndimage.binary_dilation(~al, iterations=1)
    blue |= edge & (rgb[..., 2] - rgb[..., :2].max(2) > 30)
    c[blue, :3] = OUTLINE
    return c


rgb = S.load_rgb(RAW)
r, g, b = [rgb[..., i].astype(int) for i in range(3)]
mask = ndimage.binary_opening(~((b > r + 55) & (b > g + 28)), iterations=1)   # the sheet's flat light blue keyed off
pieces = S.components(mask, 800, row_height=250, group=6)
assert len(pieces) == 13, len(pieces)     # the jack came apart at its tail: pieces 8 (tail) and 9 (body)


def union(*ps):
    ys0 = min(p[0][0].start for p in ps); ys1 = max(p[0][0].stop for p in ps)
    xs0 = min(p[0][1].start for p in ps); xs1 = max(p[0][1].stop for p in ps)
    own = np.zeros((ys1 - ys0, xs1 - xs0), bool)
    for (sl, o) in ps:
        own[sl[0].start - ys0:sl[0].stop - ys0, sl[1].start - xs0:sl[1].stop - xs0] |= o
    return (slice(ys0, ys1), slice(xs0, xs1)), own


def read(piece, cells_wide):
    """The figure at `cells_wide` game pixels across, one value per cell of its own grid."""
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    step = own.shape[1] / cells_wide
    grid = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, grid, off=(sl[0].start, sl[1].start))))


EEL, _, SCORP, _, ANGEL, _, PARROT, BARRACUDA, JACK_TAIL, JACK, LOBSTER, JELLY, OCTO = range(13)
eel = read(pieces[1], 34)                  # the moray without the drawn box, head right, jaws open
scorp = read(pieces[2], 17)


def draw_angel():
    """Polish round 1 (round 14's fins drawn round the read disc still read as a beetle at 200%: a spotted blob and
    a detached yellow bar): the whole fish drawn in code. A French angelfish facing right, whole game pixels: a tall black disc scaled in yellow crescents, the dorsal
    and anal fins swept back into long trailing filaments, a rounded tail edged yellow, a yellow ring round the eye
    and a pale chin."""
    W, H = 24, 27
    c = np.zeros((H, W, 4), np.uint8)
    dark, mid, yel, pale, eye = (22, 22, 34), (44, 46, 66), (226, 196, 60), (196, 190, 160), (10, 10, 16)
    def dot(x, y, col):
        if 0 <= x < W and 0 <= y < H:
            c[y, x, :3] = col
            c[y, x, 3] = 255
    cx, cy, rx, ry = 14.0, 13.0, 5.6, 6.2         # the body: a disc a little taller than long
    for y in range(H):
        for x in range(W):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                dot(x, y, dark)
    # the fins: from the body's top and bottom, swept back and out to filaments past the tail
    for k in range(9):
        x = 14 - k
        top = int(round(cy - ry - 0.4 - k * 0.55))
        bot = int(round(cy + ry + 0.4 + k * 0.55))
        for y in range(top, int(cy - 2)):
            if c[y, x, 3] == 0 or k < 6:
                dot(x, y, dark)
        for y in range(int(cy + 3), bot + 1):
            if c[y, x, 3] == 0 or k < 6:
                dot(x, y, dark)
        if k >= 6:                                 # the filaments thin to a yellow tip
            for y in range(top + 2, int(cy - 2)):
                c[y, x, 3] = 0
            for y in range(int(cy + 3), bot - 1):
                c[y, x, 3] = 0
        if k == 8:
            dot(x, top, yel)
            dot(x, bot, yel)
    # the tail: a rounded fan behind the body, its trailing edge yellow
    for dx in range(1, 5):
        half = 1 + dx // 2
        for dy in range(-half, half + 1):
            dot(int(cx - rx) + 1 - dx, int(cy) + dy, yel if dx == 4 else dark)
    # yellow crescents on the scales, in staggered rows over the body
    for y in range(int(cy - ry) + 2, int(cy + ry) - 1, 2):
        off = (y // 2) % 2
        for x in range(int(cx - rx) + 2 + off, int(cx + rx) - 2, 3):
            if ((x - cx) / (rx - 1)) ** 2 + ((y - cy) / (ry - 1)) ** 2 <= 1.0:
                dot(x, y, yel)
                dot(x - 1, y, mid)
    # the face: a pale chin and mouth at the front, the eye ringed in yellow
    for y in (int(cy) + 1, int(cy) + 2):
        dot(int(cx + rx), y, pale)
        dot(int(cx + rx) - 1, y + 1, pale)
    ex, ey = int(cx + rx) - 2, int(cy) - 2
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        dot(ex + dx, ey + dy, yel)
    dot(ex, ey, eye)
    ys, xs = np.nonzero(c[..., 3])
    return c[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


angel = draw_angel()
parrot = read(pieces[6], 15)
barracuda = read(pieces[7], 34)
jack = read(union(pieces[8], pieces[9]), 7)
lobster = read(pieces[10], 22)
jelly = read(pieces[11], 9)
octo = read(pieces[12], 14)


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def put(c, f, x, y):
    S.paste(c, f, int(x), int(y))
    return c


def swim(fish, beat, step=2, school=((0, 0),), name=None, fps=6):
    """Frames of `fish` (drawn facing right) crossing a `beat`-pixel band and back: right in `step`-pixel strides,
    a mirrored turn, left again. `school`: (dx, dy) offsets of each fish (a shoal moves as one)."""
    fw, fh = fish.shape[1], fish.shape[0]
    sx = max(dx for dx, _ in school) - min(dx for dx, _ in school)
    sy = max(dy for _, dy in school) - min(dy for _, dy in school)
    W, H = beat + fw + sx, fh + sy + 2
    ox, oy = -min(dx for dx, _ in school), -min(dy for _, dy in school) + 1
    xs = list(range(0, beat + 1, step))
    frames = []
    for facing, path in ((1, xs), (-1, xs[::-1])):
        f = fish if facing > 0 else S.mirror(fish)
        for k, x in enumerate(path):
            c = canvas(W, H)
            for i, (dx, dy) in enumerate(school):
                bob = 1 if (k + i) % 4 in (1, 2) else 0          # each fish of a school bobs on its own beat
                put(c, f, x + ox + dx, oy + dy - bob + (1 if facing < 0 and i % 2 else 0))
            frames.append(c)
    S.save_sheet(frames, f'sprites/{name}.png', frame_rate=fps, scale=SCALE)
    print(f'{name}: {len(frames)} frames, {W}x{H} game px')


swim(jack, 120, 3, school=((0, 0), (9, -4), (10, 5), (19, 0), (4, 9)), name='jacks', fps=6)
swim(angel, 64, 2, name='angelfish', fps=5)
# round 17 (the polish lead: across the stair hall's porthole it swam out over the brass rim): a short swim that stays
# inside the glass, about 50 game units across
swim(angel, 14, 1, name='angelfish_port', fps=4)
swim(parrot, 80, 2, name='parrotfish', fps=5)
swim(barracuda, 40, 1, name='barracuda', fps=3)

# the jellyfish: rising and sinking a few pixels, slow
jf = []
for dy in [0, 0, 1, 2, 3, 4, 5, 5, 6, 6, 5, 5, 4, 3, 2, 1]:
    jf.append(put(canvas(jelly.shape[1], jelly.shape[0] + 7), jelly, 0, 6 - dy))
S.save_sheet(jf, 'sprites/jelly.png', frame_rate=3, scale=SCALE)
for name, f in (('lobster', S.mirror(lobster)), ('scorpionfish', scorp)):
    # the scorpionfish is build_reactions.py's input only (the game shows scorpionfish_react): sprites/source/
    S.save_sheet([f], f"sprites/{'source/' if name == 'scorpionfish' else ''}{name}.png", frame_rate=0, scale=SCALE)
    print(f'{name}: {f.shape[1]}x{f.shape[0]} game px')
# the octopus is the galley's tenant now (build_tenants.py draws its ink cloud round this)
os.makedirs('sprites/source', exist_ok=True)
S.save_sheet([octo], 'sprites/source/octopus.png', frame_rate=0, scale=SCALE)

# ── the moray in its hole ────────────────────────────────────────────────────────────────────────────────────────
# A dark crevice drawn here (the painting's rudder heel is weed and coral, no hole of its own), the eel's flat-cut
# end sunk in it. Breathing: just its head out, then half its length; the lunge: the body lengthened by repeating a
# run of its own middle columns (whole game pixels, nothing resampled), jaws at full gape.
HOLE_W, HOLE_H = 12, 16
EH = eel.shape[0]


def hole():
    h = canvas(HOLE_W, HOLE_H)
    yy, xx = np.mgrid[:HOLE_H, :HOLE_W]
    d = ((xx - (HOLE_W - 1) / 2) / (HOLE_W / 2)) ** 2 + ((yy - (HOLE_H - 1) / 2) / (HOLE_H / 2)) ** 2
    h[d <= 1.0] = (58, 54, 48, 255)                  # the rim: weedy rock
    h[d <= 0.78] = (26, 30, 34, 255)
    h[d <= 0.55] = (10, 14, 18, 255)                 # the black inside
    return h


def eel_out(n, extra=0):
    """The eel's last `n` columns (its head end), with `extra` copies of its middle columns spliced in."""
    e = eel
    if extra:
        mid = e.shape[1] // 3
        run = e[:, mid:mid + 4]
        reps = np.concatenate([run] * (extra // 4 + 1), 1)[:, :extra]
        e = np.concatenate([e[:, :mid], reps, e[:, mid:]], 1)
    return e[:, e.shape[1] - n:]


LUNGE = 16
W = HOLE_W // 2 + eel.shape[1] + LUNGE + 1
H = max(HOLE_H, EH) + 2
hy = H - HOLE_H - 1
ey = hy + (HOLE_H - EH) // 2 + 1


def moray_frame(n, extra=0):
    c = canvas(W, H)
    put(c, hole(), 0, hy)
    put(c, eel_out(n, extra), HOLE_W // 2, ey)
    return c


S.save_sheet([moray_frame(13), moray_frame(13), moray_frame(22), moray_frame(22)], 'sprites/source/moray.png',
             frame_rate=1.2, scale=SCALE)
S.save_sheet([moray_frame(eel.shape[1] + LUNGE, LUNGE)], 'sprites/moray_lunge.png', frame_rate=0, scale=SCALE)
print(f'moray: {W}x{H} game px, the eel {eel.shape[1]}x{EH}')


# ── the leak: bubbles streaming from her hose coupling (the Leaking hose item's wearable, on her "hose" anchor) and
# the item's icon, drawn in code on the game grid: rings of pale water, a white glint, a dark rim
BUB_RIM, BUB_IN, BUB_HI = (30, 70, 96, 255), (150, 220, 236, 255), (250, 255, 255, 255)


def bubble(c, cx, cy, r):
    for y in range(c.shape[0]):
        for x in range(c.shape[1]):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if d <= r + 0.3:
                c[y, x] = BUB_RIM if d > r - 0.8 else BUB_IN
    if r >= 1.5:
        c[int(round(cy - r / 2)), int(round(cx - r / 2))] = BUB_HI


lb = canvas(9, 18)
for cx, cy, r in ((4, 15, 1.6), (6, 10, 1.2), (3, 6, 2.1), (6, 1.5, 1.0)):
    bubble(lb, cx, cy, r)
S.save_sheet([lb], 'sprites/leak_bubbles.png', frame_rate=0, scale=SCALE)
icon = canvas(30, 30)
icon[22:27, 2:20] = (34, 33, 34, 255)                 # the black rubber hose
icon[23, 3:19] = (70, 68, 70, 255)
icon[21:28, 18:23] = (150, 110, 50, 255)              # its brass coupling
icon[22, 19:22] = (230, 190, 110, 255)
for cx, cy, r in ((22, 17, 2.6), (19, 10, 2.0), (24, 5, 3.2), (14, 4, 1.4)):
    bubble(icon, cx, cy, r)
from PIL import Image
Image.fromarray(np.repeat(np.repeat(icon, 6, 0), 6, 1), 'RGBA').save('items/leak.png')
print('leak: bubbles 9x18, icon 30x30 (x6)')
