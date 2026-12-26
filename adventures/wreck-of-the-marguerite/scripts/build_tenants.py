#!/usr/bin/env python3
"""The Wreck of the Marguerite: a tenant for each interior, and the two new keepsakes, read from one Gemini sheet
(panel round 7, Dec 20 2026: "every interior room's life is the same pair of generic fish, and every creature answers
nothing").

    sprites/raw/tenants.png   one sheet (scripts/prompts/tenants.txt, gemini-3.1-flash-image, bow.png attached for
                              its pixel size and sea_life2.png for the cast's way of drawing): a hermit crab in a
                              teacup (out, and tucked in), a cuttlefish (calm, and flashing its stripes), a red crab
                              (claws down, and raised), a conger eel's head and neck, a seahorse, a pufferfish (calm,
                              and puffed), Anton's brass uniform button and Sully's cap badge

Each figure is read on its own pixel grid (one value per cell, never averaged; build_sea_life.py's `read`), a pair at
one step so its two frames line up. A tenant's reactions are frames of its sheet that its idle loop (`sequence`)
never plays: a Hand (or an item) and a gentler Talk each play their own frames once (play_animation `frames`, listed
in sprites/tenant_reactions.json), then the rest loop again (Dec 21 2026: one reaction for every verb, replayed on its
own every loop, before). Nothing is shown or hidden: no state for the soft-lock search or the saves.

Writes (each with its sidecar, advkit.sprites.save_sheet; `sequence` gives the loop's order):
    sprites/tenant_teacup.png      dining saloon: tucked in, then out (2 frames)
    sprites/tenant_cuttlefish.png  music salon: stripes, then calm with a slow hover (3 frames)
    sprites/tenant_crab.png        bridge: claws up, then down (2 frames)
    sprites/tenant_eel.png         engine room: an old pipe stub, the eel down in it, half out, out (3 frames)
    sprites/tenant_seahorse.png    cabin 14: turned away, then back, hovering (3 frames)
    sprites/tenant_puffer.png      boiler room: puffed, then calm (2 frames)
    sprites/tenant_octopus.png     galley: an ink cloud thinning to the octopus (4 frames; the octopus drawn here
                                   cell by cell, OCTO_ROWS)
    sprites/tenant_lobster.png     purser's office: backed off, then out again (2 frames; sprites/lobster.png)
    sprites/tenant_turtle.png      the funnel: the hawksbill drifting off when nudged and settling back (sprites/turtle.png on a tortoiseshell ramp)
    sprites/tenant_reactions.json  each tenant's reactions: frame lists for a Hand, a Talk and an item
    sprites/prop_brass_button.png, prop_cap_badge.png   the keepsakes where they lie
    items/brass_button.png, items/cap_badge.png         their icons (30x30, drawn x6 like every icon)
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
from PIL import Image
from scipy import ndimage
from advkit import sprites as S, pixgrid as P

os.chdir(SCN)
SCALE = 2.0
OUTLINE = (20, 22, 34)
RAW = 'sprites/raw/tenants.png'
FPS = 4
REST = 40          # frames of rest after a reaction: ten seconds at 4 fps


def fringe(cell):
    """Blue left on an edge by the key goes to the outline colour (build_sea_life.py's fringe)."""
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
mask = ndimage.binary_opening(~((b > r + 55) & (b > g + 28)), iterations=1)   # the sheet's flat blue keyed off
pieces = S.components(mask, 800, row_height=250, group=6)
assert len(pieces) == 12, len(pieces)
CUP_OUT, CUP_IN, CUTTLE, CUTTLE_STRIPE, CRAB, CRAB_UP, EEL, SEAHORSE, PUFFER, PUFFED, BUTTON, BADGE = range(12)


def step_for(piece, cells_wide):
    return piece[1].shape[1] / cells_wide


def read(piece, step):
    """The figure at one game pixel per `step` sheet pixels, one value per cell of its own grid."""
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    grid = P.grid_of(rgb.astype(np.uint8), step)
    return fringe(S.crop_to_content(P.cells(crop, grid, off=(sl[0].start, sl[1].start))))


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def put(c, f, x, y):
    S.paste(c, f, int(x), int(y))
    return c


def frames_on(figs, align='bottom', pad=0):
    """Each figure on one canvas size, lined up by its bottom centre (or its centre), `pad` spare rows on top."""
    W = max(f.shape[1] for f in figs)
    H = max(f.shape[0] for f in figs) + pad
    out = []
    for f in figs:
        x = (W - f.shape[1]) // 2
        y = H - f.shape[0] if align == 'bottom' else (H - f.shape[0]) // 2
        out.append(put(canvas(W, H), f, x, y))
    return out


def save(name, frames, sequence, fps=FPS):
    S.save_sheet(frames, f'sprites/{name}.png', frame_rate=fps, scale=SCALE)
    side = f'sprites/{name}.json'
    import json
    meta = json.load(open(side))
    meta['sequence'] = sequence
    json.dump(meta, open(side, 'w'), indent=2)
    print(f'{name}: {len(frames)} frames, {frames[0].shape[1]}x{frames[0].shape[0]} game px, a {len(sequence)}-step loop')


REACTIONS = {}      # sprite -> {'hand': frames, 'talk': frames, 'item': frames}: sprites/tenant_reactions.json


def rest_loop(rest):
    """The idle loop's order: `rest` (frame indices) repeated to fill REST. The reaction is not in it (Dec 21 2026:
    the reaction used to head the loop, so it replayed on its own every ten seconds and played the same for every
    verb): play_animation `frames` plays a reaction once and goes back to this loop."""
    return (rest * (REST // len(rest) + 1))[:REST]


def react(name, hand, talk, item=None):
    """A tenant's reactions as frame lists of its own sheet: `hand` (a Hand, and the items, unless `item`), and a
    gentler `talk`, played by the generator's play_animation `frames`."""
    REACTIONS[name] = {'hand': list(hand), 'talk': list(talk), 'item': list(item if item is not None else hand)}


# the hermit crab in its teacup: tucked in, then out (the cup in the same place in both)
st = step_for(pieces[CUP_OUT], 17)
cup = frames_on([read(pieces[CUP_IN], st), read(pieces[CUP_OUT], st)])
save('tenant_teacup', cup, rest_loop([1]))
react('tenant_teacup', [0] * 10 + [1], [0, 0, 0, 0, 1, 0, 1])   # Talk: in, then one peek out

# the cuttlefish: the stripes and raised arms, then calm, hovering a pixel up and down
st = step_for(pieces[CUTTLE], 20)
calm, stripe = read(pieces[CUTTLE], st), read(pieces[CUTTLE_STRIPE], st)
H = max(calm.shape[0], stripe.shape[0]) + 2
W = max(calm.shape[1], stripe.shape[1])
fr = [put(canvas(W, H), stripe, 0, H - 1 - stripe.shape[0]),
      put(canvas(W, H), calm, 0, H - 1 - calm.shape[0]),
      put(canvas(W, H), calm, 0, H - 2 - calm.shape[0])]
save('tenant_cuttlefish', fr, rest_loop([1, 1, 1, 2, 2, 2]))
react('tenant_cuttlefish', [0] * 8, [0, 1, 0, 1, 0, 1])   # Talk: the stripes flashed on and off

# the red crab on the wheel: claws up, then down
st = step_for(pieces[CRAB], 17)
crab_up = read(pieces[CRAB_UP], st)
# round 19 (the polish lead: claws up read as barely up): the raised claws two cells higher, the arm's row under each
# pincer drawn twice more, so the claws stand clear of the shell
_r = int(np.where(crab_up[..., 3].any(1))[0][0]) + 3
crab_up = np.concatenate([crab_up[:_r], crab_up[_r:_r + 1], crab_up[_r:_r + 1], crab_up[_r:]], axis=0)
crab = frames_on([crab_up, read(pieces[CRAB], st)])
# a third frame for a Talk: one claw up (the claws-up frame's left half on the claws-down frame's right half)
one = crab[1].copy()
one[:, :one.shape[1] // 2] = crab[0][:, :one.shape[1] // 2]
save('tenant_crab', crab + [one], rest_loop([1]))
react('tenant_crab', [0] * 6, [2, 2, 1, 2, 2, 1])

# the conger eel in an old pipe stub (drawn here, iron gone to rust): down in it, half out, out
eel = read(pieces[EEL], step_for(pieces[EEL], 13))
EW, EH = eel.shape[1], eel.shape[0]
PW, PH = 10, 9
W, H = max(EW, PW) + 1, EH + PH - 3


def stub():
    """An old iron pipe end standing up out of the floor, gone green like the engine's pipes: a flanged lip round a
    black mouth, lit from the left."""
    p = canvas(PW, PH)
    body = [(28, 52, 50), (58, 96, 84), (44, 78, 70), (36, 64, 58), (30, 54, 50), (24, 44, 42)]
    for x in range(1, PW - 1):
        k = min(len(body) - 1, max(0, (x - 1) * len(body) // (PW - 2)))
        p[3:PH - 1, x] = (*body[k], 255)
    p[3:PH - 1, 0] = p[3:PH - 1, PW - 1] = (*OUTLINE, 255)
    p[0:3, 0:PW] = (*OUTLINE, 255)                 # the flange: a ring round the mouth
    p[1, 1:PW - 1] = (70, 112, 98, 255)
    p[2, 1:PW - 1] = (40, 70, 62, 255)
    p[1, 3:PW - 3] = (10, 12, 14, 255)             # the black mouth
    p[PH - 1, :] = (*OUTLINE, 255)
    p[4, 2] = p[6, 2] = (110, 70, 40, 255)         # a little rust
    return p


px = 1
ex = px + PW // 2 - EW // 3        # the eel's neck over the pipe's mouth (its head reaches out to the right)


def eel_frame(up):
    c = canvas(W, H)
    shown = eel[:up] if up else None
    if up:
        put(c, shown, ex, H - PH + 1 - up)
    put(c, stub(), px, H - PH)
    return c


eel_fr = [eel_frame(0), eel_frame(EH // 2), eel_frame(EH)]
save('tenant_eel', eel_fr, [2])
react('tenant_eel', [1, 0, 0, 0, 0, 0, 0, 1], [1, 1, 1, 1])   # Talk: down halfway, and up again

# the seahorse in cabin 14: turned away, then back, hovering
sh = read(pieces[SEAHORSE], step_for(pieces[SEAHORSE], 8))
H = sh.shape[0] + 2
fr = [put(canvas(sh.shape[1], H), S.mirror(sh), 0, 1), put(canvas(sh.shape[1], H), sh, 0, 1),
      put(canvas(sh.shape[1], H), sh, 0, 2)]
save('tenant_seahorse', fr, rest_loop([1, 1, 1, 1, 2, 2, 2, 2]))
react('tenant_seahorse', [0] * 12, [0, 0, 0, 0, 1, 0, 0])   # Hand: a long, slow back; Talk: a turn and a glance

# the pufferfish under the boiler room's silver: puffed, then calm. Polish round 5 (the lines say "a prickly ball
# twice its size", and the sheet's puffed frame was the calm fish's own 13x9 box, a rounder blob with no spines): the
# puffed frame is drawn here cell by cell, a ball about twice the calm fish's size with spines all round its rim, in
# the calm fish's own colours; both frames on one canvas, lined up on the calm fish's centre
PUFF_INK = {'O': (33, 25, 14), 'B': (176, 137, 82), 'H': (201, 165, 107), 'D': (109, 94, 53), 'P': (226, 212, 168),
            'p': (190, 186, 150), 'E': (12, 20, 31), 'W': (236, 232, 214), 'S': (99, 85, 50), 'F': (144, 123, 80)}


def puffed_ball(w=22, h=18):
    """A puffed pufferfish facing right: an outlined ball (tan back with dark spots, a pale belly, an eye, a tail fin
    behind it) ringed with spines, one cell out from the outline every few cells round the rim."""
    grid = [['.'] * w for _ in range(h)]
    cx, cy, rx, ry = w / 2 + 0.5, h / 2, w / 2 - 3.5, h / 2 - 2.5
    for y in range(h):
        for x in range(w):
            d = ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2
            if d <= 1:
                grid[y][x] = 'P' if y + 0.5 > cy + ry * 0.15 else ('H' if y + 0.5 < cy - ry * 0.55 else 'B')
                if 'P' == grid[y][x] and y + 0.5 > cy + ry * 0.7:
                    grid[y][x] = 'p'
    for y in range(h):          # the outline: every ball cell next to an empty one
        for x in range(w):
            if grid[y][x] != '.' and any(not (0 <= x + dx < w and 0 <= y + dy < h) or grid[y + dy][x + dx] == '.'
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                grid[y][x] = 'O'
    import math
    for k in range(20):         # the spines round the rim, every 18 degrees, every other one two cells long
        a = 2 * math.pi * (k + 0.5) / 20
        if abs(math.cos(a)) > 0.9 and math.cos(a) < 0:
            continue            # not through the tail
        n = 2 if k % 2 else 1
        for t in np.arange(1.0, 1.8, 0.04):
            x, y = int(cx + math.cos(a) * rx * t), int(cy + math.sin(a) * ry * t)
            if 0 <= x < w and 0 <= y < h and grid[y][x] == '.':
                grid[y][x] = 'S' if n == 2 else 'O'
                n -= 1
                if not n:
                    break
    for x, y in ((8, 6), (11, 5), (6, 8), (10, 8), (13, 7)):     # dark spots on the back
        if grid[y][x] in 'BH':
            grid[y][x] = 'D'
    ex, ey = int(cx + rx * 0.55), int(cy - ry * 0.3)              # the eye, near the front
    grid[ey][ex], grid[ey][ex - 1] = 'E', 'W'
    ty = int(cy)                                                  # the tail fin against the back of the ball
    back = min(x for x in range(w) if grid[ty][x] != '.')
    for dy in (-1, 0, 1):
        for x, c in ((back - 1, 'F'), (back - 2, 'O')):
            if x >= 0 and grid[ty + dy][x] == '.':
                grid[ty + dy][x] = c
    out = canvas(w, h)
    for y in range(h):
        for x in range(w):
            if grid[y][x] != '.':
                out[y, x] = (*PUFF_INK[grid[y][x]], 255)
    return out


st = step_for(pieces[PUFFER], 14)
save('tenant_puffer', frames_on([puffed_ball(), read(pieces[PUFFER], st)], align='centre'), rest_loop([1]))
react('tenant_puffer', [0] * 12, [0, 0, 0, 0, 1, 0, 1])   # Talk: a puff, let out, a hiccup of one more

# the galley's octopus, drawn here cell by cell (the old 13x9 blob read as a red smear on the range): a mantle with
# a pale highlight, two eyes, eight arms draped over the range's front with paler suckers; a cloud of ink, thinning
# to show it again
OCTO_ROWS = [
    ".......OOOOOO.........", ".....OOLLLLLMOO.......", "....OLLHLLLMMMMO......", "...OLLHLLLMMMMMDO.....",
    "...OLLLLMMMMMMMDO.....", "...OLLMMMMMMMMDDO.....", "...OMMEPMMMMEPDDO.....", "....OMMMMMMMMMDO......",
    "..OOOMMMDMMDMMDOOO....", ".OMMDOMMDOMDOMDDMMO...", "OMDOOOMDOOMDOOMDOOMO..", "OMO..OMDO.OMDO.OMDOMO.",
    "OMO..OMO..OMO..OMO.OMO", "OSO..OSO..OSO..OSO.OSO", "OMO..OMO...OMO.OMO..OO", ".OMO.OSO...OSO..OO....",
    "..OO..OMO...OO........", "......OO..............",
]
OCTO_PAL = {'O': (46, 18, 26), 'M': (206, 112, 100), 'L': (238, 176, 152), 'H': (252, 222, 200),
            'D': (142, 58, 60), 'E': (250, 236, 190), 'P': (18, 10, 12), 'S': (246, 206, 188)}
octo = np.zeros((len(OCTO_ROWS), len(OCTO_ROWS[0]), 4), np.uint8)
for y, row in enumerate(OCTO_ROWS):
    assert len(row) == octo.shape[1], (y, len(row))
    for x, ch in enumerate(row):
        if ch != '.':
            octo[y, x] = (*OCTO_PAL[ch], 255)
OW, OH = octo.shape[1], octo.shape[0]
# round 13 (the critic): the ink read as a smudge the octopus's own size on the dark range. The cloud is twice as
# wide and billows up over the pans, with a pale grey-violet rim so it shows against the dark galley
PX, PY = 13, 10
W, H = OW + 2 * PX, OH + PY
yy, xx = np.mgrid[:H, :W]


def ink(radius, density, seed=7):
    c = put(canvas(W, H), octo, PX, H - OH)
    rng = np.random.default_rng(seed)
    cx, cy = W / 2, H - OH * 0.75
    # a billow of five puffs, not one ellipse (one read as a dark hole in the wall)
    puffs = ((0, 0, 0.78), (-0.5, 0.12, 0.55), (0.52, 0.08, 0.58), (-0.22, -0.4, 0.5), (0.3, -0.34, 0.46))
    d = np.min([((xx - cx - ox * radius) / (r * radius)) ** 2 + ((yy - cy - oy * radius) / (r * radius * 0.8)) ** 2
                for ox, oy, r in puffs], axis=0)
    # round 14 (the polish lead: the cloud's edge read as soft alpha): no random speckle; the cloud is whole game
    # pixels in an ordered pattern (solid, then a checker, then one cell in four as it thins), its edge a clean
    # stepped ring of the lamp-lit rim colour one cell wide, so it reads as pixel art at every frame
    bayer = np.array([[0, 2], [3, 1]])[yy % 2, xx % 2] / 4
    inside = d <= 1
    blot = inside & (bayer < density)
    c[blot] = (40, 30, 54, 255)
    c[(d <= 0.5) & blot] = (14, 10, 22, 255)
    pad = np.pad(inside, 1)
    edge = inside & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    c[edge & ((bayer < density + 0.25) | (density > 0.8))] = (96, 84, 112, 255)        # the rim, lit by her lamp
    return c


ink_fr = [ink(20, 1.0), ink(22, 0.5), ink(24, 0.25, 11), put(canvas(W, H), octo, PX, H - OH)]
save('tenant_octopus', ink_fr, rest_loop([3]))
react('tenant_octopus', [0, 0, 0, 1, 1, 2, 2], [1, 1, 2, 2, 3, 2])   # Talk: a puff, thinning, not the whole cloud

# the purser's lobster: backed off into the pigeonholes, then out again
lob = np.asarray(Image.open('sprites/lobster.png').convert('RGBA'))
W = lob.shape[1] + 4
# a third frame for a Talk: backed off half the way, so the feelers wave as he rocks back and forth
save('tenant_lobster', [put(canvas(W, lob.shape[0]), lob, 4, 0), put(canvas(W, lob.shape[0]), lob, 0, 0),
                        put(canvas(W, lob.shape[0]), lob, 2, 0)], rest_loop([1]))
react('tenant_lobster', [0] * 8, [2, 1, 2, 1, 2, 1])

# the keepsakes: where they lie, and their icons (30x30 cells drawn x6, like build_sea_life.py's leak icon)
for name, piece, cells in (('brass_button', BUTTON, 6), ('cap_badge', BADGE, 8)):
    st = step_for(pieces[piece], cells)
    small = read(pieces[piece], st)
    S.save_sheet([small], f'sprites/prop_{name}.png', frame_rate=0, scale=SCALE)
    big = read(pieces[piece], step_for(pieces[piece], 24))
    icon = put(canvas(30, 30), big, (30 - big.shape[1]) // 2, (30 - big.shape[0]) // 2)
    Image.fromarray(np.repeat(np.repeat(icon, 6, 0), 6, 1), 'RGBA').save(f'items/{name}.png')
    print(f'{name}: prop {small.shape[1]}x{small.shape[0]}, icon 30x30 (x6)')

# the funnel's old hawksbill (build_sea_life.py's turtle, two swimming frames): nudged, she drifts up and off a little
# with a lazy stroke, then settles back onto the funnel and paddles in place
tur = np.asarray(Image.open('sprites/turtle.png').convert('RGBA')).copy()
# her olive scales read as a sea turtle on the olive hull, not a hawksbill: graded by brightness onto a tortoiseshell
# ramp (dark blotches, amber, gold), with a dark outline so she stands off the funnel (the intro's turtle is unchanged)
_al = tur[..., 3] > 0
_lum = tur[..., :3].astype(float) @ [0.3, 0.59, 0.11]
_idx = np.digitize(_lum, np.percentile(_lum[_al], [18, 40, 65, 88]))
for _i, _c in enumerate([(48, 24, 14), (96, 46, 18), (150, 82, 28), (196, 124, 44), (232, 178, 86)]):
    tur[_al & (_idx == _i), :3] = _c
tur[_al & ndimage.binary_dilation(~_al), :3] = (30, 16, 12)
tur[_al, 3] = 255
TW = tur.shape[1] // 2
tf = [tur[:, :TW], tur[:, TW:]]
DX, DY = 14, 8
W, H = TW + DX, tur.shape[0] + DY
drift = [(2, 1), (5, 3), (9, 5), (12, 7), (14, 8), (14, 8), (12, 7), (9, 5), (5, 3), (2, 1)]
fr = [put(canvas(W, H), tf[k % 2], dx, H - tur.shape[0] - dy) for k, (dx, dy) in enumerate(drift)]
fr += [put(canvas(W, H), tf[0], 0, H - tur.shape[0]), put(canvas(W, H), tf[1], 0, H - tur.shape[0])]
save('tenant_turtle', fr, [len(drift), len(drift) + 1], fps=3)
# Hand: the whole drift off and back; Talk: half of it, offended, and back; an item: nosing at it (paddles in place)
react('tenant_turtle', list(range(len(drift))), [0, 1, 2, 2, 1, 0], [10, 11, 10, 11, 10, 11])
import json
json.dump(REACTIONS, open('sprites/tenant_reactions.json', 'w'), indent=2)
print(f'sprites/tenant_reactions.json: {len(REACTIONS)} tenants')
