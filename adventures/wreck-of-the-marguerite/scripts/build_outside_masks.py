#!/usr/bin/env python3
"""The magenta masks for the outside rooms' continuity edits (Dec 20 2026: the outside must read as ONE ship).

Reads:  backgrounds/raw/descent.png, promenade.png, funnel.png (as Gemini drew them), backgrounds/source/<room>_low.png
Writes: backgrounds/edit_masks/<mask>.png for the masks named on the command line (descent_one_ship, promenade_one_ship,
        funnel_one_ship; the second pass's descent_debris and promenade_hull): each raw picture
        with the area to repaint in pure magenta (the second picture of its edit prompt; build_rooms.py merges only
        that area of the edit back, in game pixels).

descent: the wreckage that read as another, smaller boat (her torn plates), and a patch of far water for the liner.
promenade: the water beside the deck wall's two ends and over the hull's edge, so the wall runs off both sides.
funnel: the hull behind the funnel: all of it above the funnel, and lower down the plating picked by colour (the
        funnel and the coral stay).

The third pass (Dec 20 2026: the promenade's top corners still showed open water) is masked on each room AS MERGED,
not on its raw picture: promenade_frame (every water cell above the sand joined to the frame's edge, and five cells
of the hull's old rounded rim round it, never into the teak), funnel_frame (the water past the hull's rounded left
end, and its rim) and descent_far_liner (the far liner and the water round her in her box, the coral in front left
out). For these the room's game pixels are painted back onto its raw grid, cell for cell (refs/<room>_current.png,
the first picture of the edit prompt), and the magenta goes on that. They read source/<room>_low.png before their
edit is merged, so like funnel_one_ship they are not rebuilt once it is in.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = (480, 270)


def low(room):
    return np.asarray(Image.open(os.path.join(SCN, f'backgrounds/source/{room}_low.png')).convert('RGB')).astype(int)


def polys(*shapes):
    im = Image.new('L', GAME, 0)
    d = ImageDraw.Draw(im)
    for s in shapes:
        d.polygon(s, fill=255)
    return np.asarray(im) > 0


def descent():
    # the wreckage from its coral-topped rib to the pipe, down to where it meets the sand; and far water at the right
    return polys([(38, 92), (110, 88), (200, 138), (300, 140), (345, 168), (352, 205), (300, 212), (90, 228), (60, 200)],
                 [(238, 84), (446, 84), (446, 128), (372, 128), (372, 118), (322, 118), (322, 104), (238, 104)])


def promenade():
    # the water past the wall's two rounded ends, the ends themselves and the ends of the hull's edge above them;
    # the frame's own coral at the left and right foot stays
    return polys([(0, 0), (66, 0), (66, 200), (40, 200), (40, 150), (26, 150), (26, 80), (0, 80)],
                 [(402, 0), (480, 0), (480, 86), (430, 86), (430, 150), (420, 195), (402, 195)])


def funnel():
    a = low('funnel')
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(2), a.min(2)
    water = (b > r + 40) & (b > 110) & (g > r)
    top = polys([(58, 0), (480, 0), (480, 88), (84, 88), (66, 40)])        # the hull over the funnel, ports and all
    plating = ((mx - mn < 70) | (mx < 90)) & ~water                         # lower down only the plating between
    under = plating & polys([(60, 86), (150, 86), (110, 150), (88, 150)], [(392, 86), (480, 86), (480, 168), (392, 168)])
    under = ndimage.binary_opening(under, iterations=1)
    return top | ndimage.binary_dilation(under, iterations=1)


def descent_debris():
    # the second pass (the first edit's plates were too big and crowded the left): the wreckage's area alone
    return polys([(38, 92), (110, 88), (200, 138), (300, 140), (345, 168), (352, 205), (300, 212), (90, 228), (60, 200)])


def promenade_hull():
    # the second pass (the hull's framing was too quiet): both ends from top to sand, and the strip along the wall's
    # foot either side of the coral at its middle, for the deck's edge
    return polys([(0, 0), (70, 0), (70, 206), (40, 206), (40, 150), (26, 150), (26, 80), (0, 80)],
                 [(398, 0), (480, 0), (480, 86), (430, 86), (430, 150), (420, 198), (398, 198)],
                 [(70, 196), (206, 196), (206, 208), (70, 208)], [(300, 196), (372, 196), (372, 206), (300, 206)])


def water(a, rows, cols, thr=45):
    # blue water above `rows`, in the column ranges, joined to the top or a side of the frame; holes closed
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    w = (b - r > thr) & (b > 90) & (g > r)
    keep = np.zeros_like(w)
    for x0, x1 in cols:
        keep[:rows, x0:x1] = True
    lab, _ = ndimage.label(w & keep)
    edge = set(lab[0][lab[0] > 0]) | set(lab[:, 0][lab[:, 0] > 0]) | set(lab[:, -1][lab[:, -1] > 0])
    return ndimage.binary_fill_holes(ndimage.binary_closing(np.isin(lab, list(edge)), iterations=2))


def promenade_frame():
    m = water(low('promenade'), 200, [(0, 90), (380, 480), (0, 480)])
    d = ndimage.binary_dilation(m, iterations=5)                           # the hull's old rounded rim too
    d[:, 70:410] &= m[:, 70:410] | (np.arange(GAME[1])[:, None] < 22)       # never into the teak
    d[196:] = m[196:]
    return d


def funnel_frame():
    m = water(low('funnel'), 175, [(0, 150)])
    d = ndimage.binary_dilation(m, iterations=5)
    d[:, 140:] = False
    d[176:] = m[176:]
    return d


def descent_far_liner():
    a = low('descent')
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    k = (r <= g + 5) & (b >= g - 20)                                        # water and ship, not coral or weed
    box = np.zeros_like(k)
    box[84:142, 270:452] = True
    lab, n = ndimage.label(k & box)
    k = lab == max(range(1, n + 1), key=lambda i: (lab == i).sum())
    return ndimage.binary_fill_holes(ndimage.binary_closing(k, iterations=1))


def on_room(room):
    # the room as merged on its raw grid: each raw pixel takes the game pixel whose cell centre is nearest
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(SCN)), 'tools'))
    from advkit import pixgrid as P
    raw = P.load(os.path.join(SCN, f'backgrounds/raw/{room}.png'))
    H, W = raw.shape[:2]
    cen = P.fit(P.sample(np.stack(np.mgrid[:H, :W], -1), *P.grid_of(raw)), GAME)
    ys = np.abs(np.arange(H)[:, None] - cen[:, 0, 0][None]).argmin(1)
    xs = np.abs(np.arange(W)[:, None] - cen[0, :, 1][None]).argmin(1)
    return ys, xs


CURRENT = {'promenade_frame': ('promenade', promenade_frame), 'funnel_frame': ('funnel', funnel_frame),
           'descent_far_liner': ('descent', descent_far_liner)}
MASKS = {'descent_one_ship': ('descent', descent), 'promenade_one_ship': ('promenade', promenade),
         'funnel_one_ship': ('funnel', funnel), 'descent_debris': ('descent', descent_debris),
         'promenade_hull': ('promenade', promenade_hull)}
if len(sys.argv) < 2:
    sys.exit('usage: build_outside_masks.py <mask> [...]   one of: ' + ', '.join(MASKS)
             + ', ' + ', '.join(CURRENT)
             + '\n(funnel_one_ship and the third pass read the room as it was before their edit: not rebuilt once it is in)')
for name in sys.argv[1:]:
    if name in CURRENT:
        room, fn = CURRENT[name]
        ys, xs = on_room(room)
        base = low(room).astype(np.uint8)[ys][:, xs]
        Image.fromarray(base).save(os.path.join(SCN, f'backgrounds/edit_raw/refs/{room}_current.png'))
        m = fn()[ys][:, xs]
        base = base.copy()
        base[m] = (255, 0, 255)
        Image.fromarray(base).save(os.path.join(SCN, f'backgrounds/edit_masks/{name}.png'))
        print(f'{name}: {m.mean():.0%} masked -> backgrounds/edit_masks/{name}.png')
        continue
    room, fn = MASKS[name]
    raw = Image.open(os.path.join(SCN, f'backgrounds/raw/{room}.png')).convert('RGB')
    m = Image.fromarray(fn().astype(np.uint8) * 255).resize(raw.size, Image.NEAREST)
    out = Image.composite(Image.new('RGB', raw.size, (255, 0, 255)), raw, m)
    out.save(os.path.join(SCN, f'backgrounds/edit_masks/{name}.png'))
    print(f'{name}: {np.asarray(m).mean() / 255:.0%} masked -> backgrounds/edit_masks/{name}.png')
