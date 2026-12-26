#!/usr/bin/env python3
"""The Wreck of the Marguerite: the rooms' changed states, as sprites cut from Gemini edits of the rooms.

    backgrounds/edit_raw/<edit>.png    a room as Gemini repainted it inside a magenta mask (backgrounds/edit_masks/,
                                       prompts in scripts/prompts/edit_<edit>.txt): the net gone, the card gone, the
                                       store and the boiler-room hatch open, the safe open.

Each edit is read on its room's own pixel grid (the grid of backgrounds/raw/<room>.png, so edit and room line up cell
for cell), compared with the room's game pixels, and only the cells that changed inside a window are kept: a patch
sprite at the room's pixel size, standing exactly where it was cut (its sidecar's anchor, read by build_adventure.py
with sheet(at=True)). Nothing outside the changed cells is drawn, so the room's own painting stays as it is.

Writes sprites/net_cleared.png, net_hung.png and net_drift.png (the net itself, cut from the room, draped over the
porthole and drifting away when cut), card_gone.png,
store_open.png, store_empty.png, hatch_open.png, safe_open.png (emptied of what she takes: safe_pouch.png and
safe_envelope.png are their own sprites), sprites/prop_spanner.png (the spanner on its
hook, from the icon) and sprites/lashings_slack.png (the stern's two slack rope ends once the charge is lifted, drawn in
code) and sprites/chandelier_drops.png (the ballroom chandelier's hanging crystals, cut from the room to stand in front
of the grouper roosting in it).
"""
import json, os, sys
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
from PIL import Image, ImageDraw
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
GAME = (480, 270)


def low_of(raw_path, grid):
    return P.fit(P.sample(P.load(raw_path), *grid), GAME)


def patch(room, edit, name, window, threshold=36, keep=None, close=2, base=None, after=None):
    """Cut the cells of `edit` that differ from `room` inside window (x0, y0, x1, y1, in game pixels) into a sprite.
    keep(mask, low_edit, low_room) may narrow the mask further. close: how far the changed cells are joined before
    the holes are filled (a big redrawn thing, the store's open cage, wants a solid patch, not a sieve)."""
    grid = P.grid_of(P.load(f'backgrounds/raw/{room}.png'))
    a = np.asarray(Image.open(base or f'backgrounds/source/{room}_low.png').convert('RGB')).astype(int)
    b = low_of(f'backgrounds/edit_raw/{edit}.png', grid).astype(int)[..., :3]
    x0, y0, x1, y1 = window
    d = np.abs(a - b).sum(2)
    m = np.zeros(d.shape, bool)
    m[y0:y1, x0:x1] = d[y0:y1, x0:x1] > threshold
    m = ndimage.binary_closing(m, iterations=close)
    m = ndimage.binary_fill_holes(m)
    m = ndimage.binary_opening(m, iterations=1)
    m = ndimage.binary_dilation(m, iterations=1) & (np.arange(d.shape[1])[None, :] >= x0) & \
        (np.arange(d.shape[1])[None, :] < x1) & (np.arange(d.shape[0])[:, None] >= y0) & \
        (np.arange(d.shape[0])[:, None] < y1)
    if keep:
        m &= keep(m, b, a)
    ys, xs = np.nonzero(m)
    if not len(ys):
        sys.exit(f'{name}: nothing changed in {window}')
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cell = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
    cell[..., :3] = b[by0:by1, bx0:bx1]
    cell[..., 3] = m[by0:by1, bx0:bx1] * 255
    if after:
        after(cell)
    anchor = [float(bx0 + bx1), round(by1 * 720 / 270, 3)]          # bottom-centre in 960x720 units
    S.save_sheet([cell], f'sprites/{name}.png', scale=2.0, anchor=anchor)
    print(f'{name}: {bx1 - bx0}x{by1 - by0} game px at {anchor}')
    return m, a, b


def cut(room, mask, name, shift=(0, 0), base=None):
    """The room's own pixels under `mask`, as a sprite standing where they were cut, moved by `shift` game pixels."""
    a = np.asarray(Image.open(base or f'backgrounds/source/{room}_low.png').convert('RGB'))
    ys, xs = np.nonzero(mask)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cell = np.zeros((by1 - by0, bx1 - bx0, 4), np.uint8)
    cell[..., :3] = a[by0:by1, bx0:bx1]
    cell[..., 3] = mask[by0:by1, bx0:bx1] * 255
    dx, dy = shift
    S.save_sheet([cell], f'sprites/{name}.png', scale=2.0,
                 anchor=[float(bx0 + bx1 + 2 * dx), round((by1 + dy) * 720 / 270, 3)])
    print(f'{name}: {bx1 - bx0}x{by1 - by0} game px, moved {shift}')


# the promenade: the painting has the ghost net hanging to the RIGHT of the open porthole, so the black opening read
# as wide open (the owner, Dec 17 2026: "the net doesn't even look like it's in the way"). net_cleared (the edit, net
# gone) always covers the painted net; the net itself, cut out cord by cord (every cell the edit changed, right of
# the brass ring and below the deck beam's shadow), is drawn draped across the opening as net_hung, and the same
# picture is net_drift, which floats off along the hull when it is cut.
# Since the upright pass (Dec 21 2026) the room is her hull side and its own edit already repainted the painted net as
# plating, so the net is found and cut on the room as it was before that edit (source/promenade_net_low.png, written by
# build_rooms.py), and net_cleared is the hull side's own cells in that window: it shows nothing new, kept so the
# game's objects and their states are unchanged
NET_BASE = 'backgrounds/source/promenade_net_low.png'
m, a, b = patch('promenade', 'promenade_net', 'net_cleared', (226, 12, 330, 84), base=NET_BASE)
cut('promenade', m, 'net_cleared')
lab, _ = ndimage.label(a.mean(2) < 40)
opening = lab == lab[62, 243]                                       # the porthole's black opening
net = (np.abs(a - b).sum(2) > 40) & ~ndimage.binary_dilation(opening, iterations=8)
net[:29] = False                                                    # the beam and its shadow stay on the wall
net[86:] = False
net[:, :246] = False
net[:, 330:] = False
NET_SHIFT = (-36, 6)                                                # over the opening, hanging off its rim
cut('promenade', net, 'net_hung', NET_SHIFT, base=NET_BASE)
cut('promenade', net, 'net_drift', NET_SHIFT, base=NET_BASE)
# the wireless room: the Morse card gone from the wall. Since the room's single-room redraw (Dec 22 2026) the card hangs
# lower and smaller; the edit of the new room drew the card's pin a little above where it hung, so the cut takes the
# card's own cells and that pin with them ("Just the pin, now."), and pin_down moves the pin onto the card's top edge
# Polish round 4 (the pin hung on bare wall 25 game pixels above the patch the card leaves): the pin (the cells of the
# piece above the card that differ from its wall) is moved down onto the patch's top edge, where the card hung from it
def pin_down(cell):
    al = cell[..., 3] > 0
    rows = np.nonzero(al.any(1))[0]
    gap = np.nonzero(~al.any(1)[rows[0]:])[0]
    top_end = rows[0] + int(gap[0])                       # the piece above the card ends at the first empty row
    card_top = top_end + int(np.nonzero(al.any(1)[top_end:])[0][0])
    piece = cell[:top_end].astype(int)
    on = piece[..., 3] > 0
    wall = np.median(piece[on, :3], axis=0)
    pin = on & (np.abs(piece[..., :3] - wall).sum(2) > 40)
    lab, n = ndimage.label(pin, structure=np.ones((3, 3)))
    pin = lab == 1 + int(np.argmax(ndimage.sum(pin, lab, range(1, n + 1))))   # the pin alone, no stray specks
    ys, xs = np.nonzero(pin)
    dy = card_top + 2 - ys.max()                         # its foot two pixels inside the patch's top edge
    keep = cell[:top_end].copy()
    cell[:top_end] = 0
    cell[ys + dy, xs] = keep[ys, xs]
    print(f'card_gone: the pin moved down {dy} game px onto the patch')


patch('wireless', 'wireless_card', 'card_gone', (38, 56, 80, 138), after=pin_down)
# the engine room: the store open (its left door swung out to the left, the shelves inside; the spanner hangs on the
# hook as its own prop), and the hatch open (the whole ring, its leaf swung toward us over the cage's right end). Each
# window takes the whole redrawn thing; the store's ends where the hatch leaf starts (the cage's narrow right-hand
# door stays shut in the edit, as in the room), so an open store beside a shut hatch has no stray leaf, and the hatch
# opens only after the store (its spanner), so the leaf is always drawn over an open store.
m, a, b = patch('engine', 'engine_open', 'store_open', (236, 98, 350, 216), close=4)


def dark_hole(cell):
    """The hatch's opening is black all the way down (Dec 22 2026: the edit drew a pale water surface in its foot, and
    the boiler room is flooded to the ceiling there): the hole's dark ellipse, fitted to its upper rim, is carried down
    over the bottom rows in its own darkest colour, whole pixels, up to the rim's dark outline on the right."""
    s = cell[..., :3].astype(int).sum(2)
    dark = (s < 40) & (cell[..., 3] > 0)
    cx, cy, ax, ay = 88.98, 54.0, 23.0, 51.0            # the hole's ellipse in the sprite, fitted to rows 6-81
    blk = cell[60, 85].copy()
    for y in range(82, min(cell.shape[0], int(cy + ay) + 1)):
        t = 1 - ((y - cy) / ay) ** 2
        if t <= 0:
            continue
        x0 = int(round(cx - ax * t ** 0.5))
        dk = [x for x in range(88, cell.shape[1]) if dark[y, x]]
        op = [x for x in range(x0, cell.shape[1]) if cell[y, x, 3] > 0]
        cell[y, x0:(max(dk) if dk else (max(op) if op else x0))] = blk


patch('engine', 'engine_open', 'hatch_open', (348, 86, 480, 212), close=4, after=dark_hole)
# the purser's office: the safe open. Only the safe's own outline (round 7: a window took the edit's redrawn coral and
# cut the open door's foot off): the box and its door swung open to the right, down past the feet, in game pixels;
# the mail sack beside it stays the room's (redrawn Dec 22 2026 from an edit of the new painting)
SAFE_OUTLINE = [(268, 64), (350, 64), (372, 72), (430, 86), (430, 206), (412, 215), (360, 217), (268, 211)]

def in_outline(points):
    def keep(m, b, a):
        im = Image.new('1', (m.shape[1], m.shape[0]), 0)
        ImageDraw.Draw(im).polygon(points, fill=1)
        return np.asarray(im, bool)
    return keep


patch('purser', 'purser_safe', 'safe_open', (264, 55, 440, 222), keep=in_outline(SAFE_OUTLINE))
# polish round 2 (the oilskin pouch and the Cabin 14 envelope stayed on their shelf after she took them, and the edit
# drew a second pouch and envelope on the middle shelf, so the safe showed two of each against one of each in the
# words): the middle shelf is emptied for good, and the bottom shelf's pouch with its clasp and its envelope (where her
# glove lands, standing or afloat: the floors hold her below SAFE_REACH) are cut out as their own sprites (safe_pouch, safe_envelope, standing where they were cut; the generator hides each once
# it is taken). The emptied cells are filled along the shelves' own slant (about 1 in 15, down to the right) from the
# nearest clean cell to their right, so the back wall and the shelf's edge lines run on through.
SAFE_ITEMS = {   # in the safe_open sprite's own pixels
    'pouch': [(22, 101), (30, 97), (38, 97), (57, 99), (60, 104), (52, 111), (46, 118), (30, 118), (20, 115),
              (15, 110), (16, 106)],
    'envelope': [(56, 108), (66, 108), (79, 111), (79, 118), (70, 121), (56, 120), (52, 116), (52, 112)],
    'middle_pouch': [(19, 74), (28, 69), (36, 66), (43, 67), (55, 73), (55, 82), (46, 88), (28, 89), (20, 87),
                     (17, 80)],
    'middle_envelope': [(56, 77), (66, 77), (79, 79), (79, 86), (73, 90), (62, 90), (52, 87), (52, 80)],
}
SAFE_WALL_X = 80          # the safe's right inner wall: never filled, never sampled past (SAFE_SAMPLE_MAX)
SAFE_SAMPLE_MAX = 77


def safe_items():
    side = json.load(open('sprites/safe_open.json'))
    cell = np.asarray(Image.open('sprites/safe_open.png').convert('RGBA')).copy()
    h, w = cell.shape[:2]
    ox, by1 = side['anchor'][0] / 2 - w / 2, side['anchor'][1] * 270 / 720       # the sprite's left and foot, game px
    oy = by1 - h

    def poly(pts):
        im = Image.new('1', (w, h), 0)
        ImageDraw.Draw(im).polygon(pts, fill=1, outline=1)
        return ndimage.binary_dilation(np.asarray(im, bool), iterations=2)   # the items' dark outlines too

    masks = {k: poly(v) for k, v in SAFE_ITEMS.items()}
    for k in masks:
        masks[k][:, SAFE_WALL_X:] = False
    gone = masks['pouch'] | masks['envelope'] | masks['middle_pouch'] | masks['middle_envelope']
    empty = cell.copy()
    for y, x in zip(*np.nonzero(gone)):
        got = None
        for dx in range(1, w):
            xx, yy = x + dx, int(round(y + dx / 15))
            if xx > SAFE_SAMPLE_MAX:
                break
            if not gone[yy, xx] and cell[yy, xx, 3]:
                got = cell[yy, xx]
                break
        if got is None:
            for dx in range(1, w):
                xx, yy = x - dx, int(round(y - dx / 15))
                if xx < 0:
                    break
                if not gone[yy, xx] and cell[yy, xx, 3]:
                    got = cell[yy, xx]
                    break
        empty[y, x] = got if got is not None else (0x18, 0x2b, 0x32, 255)
    S.save_sheet([empty], 'sprites/safe_open.png', scale=2.0, anchor=side['anchor'])
    # the envelope lies over the pouch's corner: it keeps its own cells, the pouch the rest of its own
    changed = np.abs(cell.astype(int) - empty.astype(int)).sum(2) > 0
    for name, m in (('safe_envelope', masks['envelope'] & changed),
                    ('safe_pouch', masks['pouch'] & changed & ~masks['envelope'])):
        ys, xs = np.nonzero(m)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        part = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        part[m[y0:y1, x0:x1]] = cell[y0:y1, x0:x1][m[y0:y1, x0:x1]]
        anchor = [float(2 * ox + x0 + x1), round((oy + y1) * 720 / 270, 3)]
        S.save_sheet([part], f'sprites/{name}.png', scale=2.0, anchor=anchor)
        print(f'{name}: {x1 - x0}x{y1 - y0} game px at {anchor}')


safe_items()
# the spanner on its hook inside the store: the icon read small
icon = np.asarray(Image.open('items/spanner.png').convert('RGBA'))
k = max(icon.shape[:2]) / 18                       # a big spanner: as long as the two gauges beside the hook are wide
sp = np.asarray(Image.fromarray(icon).resize((max(1, round(icon.shape[1] / k)), max(1, round(icon.shape[0] / k))),
                                              Image.NEAREST))
sp = S.crop_to_content(sp)
S.save_sheet([sp], 'sprites/prop_spanner.png', scale=2.0)
print('prop_spanner:', sp.shape[1], 'x', sp.shape[0])
# the launch: Teo's signal hammer and the knife lying ready on the bench (owner, Dec 19 2026: the first thing she needs
# is a thing on deck that reads as "pick me up", not only a line in Teo's talk), read small from their icons
tools = []
for name, cells in (('hammer', 15), ('knife', 12)):
    icon = np.asarray(Image.open(f'items/{name}.png').convert('RGBA'))
    k = max(icon.shape[:2]) / cells
    t = np.asarray(Image.fromarray(icon).resize((max(1, round(icon.shape[1] / k)), max(1, round(icon.shape[0] / k))),
                                                Image.NEAREST))
    tools.append(S.crop_to_content(t))
h_, k_ = tools
W_ = h_.shape[1] + k_.shape[1] + 1
H_ = max(h_.shape[0], k_.shape[0])
both = np.zeros((H_, W_, 4), np.uint8)
S.paste(both, h_, 0, H_ - h_.shape[0])
S.paste(both, k_, h_.shape[1] + 1, H_ - k_.shape[0])
S.save_sheet([both], 'sprites/prop_tools.png', scale=2.0)
print('prop_tools:', W_, 'x', H_)
# Round 20 (the designer and the polish lead: the stern's "two loose lashings" were bare plating once the charge went
# up): two rusted eyebolts on her counter where the crate sat, the slack lashing sagging between them and the cut end
# hanging from the right one to a frayed tip, drawn in code in a weathered rope's browns (a first try in pale tans
# with a hard outline read as gold numerals at full size)
LW, LH = 26, 17
LASH_OUT, LASH_L, LASH_M, LASH_D = (44, 30, 24), (138, 110, 78), (102, 78, 52), (70, 52, 36)
BOLT, BOLT_L = (58, 44, 40), (104, 82, 66)
lash = np.zeros((LH, LW, 4), np.uint8)


def lpx(x, y, c):
    if 0 <= x < LW and 0 <= y < LH:
        lash[y, x] = (*c, 255)


def rope_at(x, y):
    """A rope two cells deep at column x, top row y: lit on top, twisted (a darker cell every third column)."""
    lpx(x, y - 1, LASH_OUT)
    lpx(x, y, LASH_D if x % 3 == 0 else LASH_L)
    lpx(x, y + 1, LASH_M if x % 3 else LASH_D)
    lpx(x, y + 2, LASH_OUT)


for bx in (2, 20):                                   # the eyebolts, a ring of rusted iron each
    for dx, dy, c in ((0, 0, BOLT), (1, 0, BOLT), (-1, 1, BOLT), (2, 1, BOLT), (-1, 2, BOLT), (2, 2, BOLT),
                      (0, 3, BOLT), (1, 3, BOLT), (0, 1, BOLT_L)):
        lpx(bx + dx, dy, c)
for x in range(3, 21):                                # the slack lashing sagging between them
    t = (x - 11.5) / 8.5
    rope_at(x, int(round(3 + 7 * (1 - t * t))))
for k, y in enumerate(range(4, 15)):                  # the cut end hanging from the right bolt, drifting a little
    x = 21 + (1 if y > 9 else 0)
    lpx(x - 1, y, LASH_OUT); lpx(x, y, LASH_L if k % 3 else LASH_D); lpx(x + 1, y, LASH_M); lpx(x + 2, y, LASH_OUT)
for x, y in ((21, 15), (23, 15), (22, 16)):           # its frayed tip
    lpx(x, y, LASH_M)
S.save_sheet([lash], 'sprites/lashings_slack.png', scale=2.0)

# the ballroom (polish round 3): Bartholomew roosts in the chandelier, but drawn over the painting he sat in front of
# every crystal. The hanging drops below the arms are cut from the room's own pixels (each drop's box, keeping only the
# crystal's grey-green and its black outline, never the teal wall between them) and drawn in front of him
# (layer "front"); with nothing behind them changed they are invisible until something passes behind the chandelier.
def chandelier_drops():
    a = np.asarray(Image.open('backgrounds/source/ballroom_low.png').convert('RGB')).astype(int)
    crystal = ((a[..., 1] - a[..., 0]) < 50) & (a[..., 0] > 35)      # grey-green glass, not the teal wall
    outline = a.mean(2) < 30
    m = np.zeros(crystal.shape, bool)
    for x, y in [(339, 86), (351, 97), (384, 106), (393, 107), (401, 107), (409, 106), (397, 114), (443, 94),
                 (455, 86)]:                                         # each drop's middle, in game pixels
        box = np.zeros_like(m); box[y - 4:y + 4, x - 2:x + 3] = True
        m |= box & (crystal | outline)
    return m


cut('ballroom', chandelier_drops(), 'chandelier_drops')

print('lashings_slack:', lash.shape[1], 'x', lash.shape[0])
