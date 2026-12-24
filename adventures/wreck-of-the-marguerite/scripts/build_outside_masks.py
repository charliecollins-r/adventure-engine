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

The upright pass (Dec 21 2026: she sank upright, so no room lies on its side or is half full of water) is the UPRIGHT
table, masked the same way on the room as merged (refs/<name>_room.png): promenade_side (her hull side in place of
the teak deck and its chairs, keeping the davit, the tear, the coral and the open porthole; promenade_upright, an
upright deck, was superseded and is kept as a record), staircase_stair (the stair to the landing, its upper flight
collapsed), ballroom_dry, music_dry and bridge_dry (the water surface, pool and puddle painted out), descent_liner
(the far liner as a liner) and engine_lamp, boiler_lamp, stokehold_lamp (the wall lamps dead).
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


# ── the upright pass (Dec 21 2026, the owner: "she is UPRIGHT throughout"): each masked on the room as merged ──────
def box(x0, y0, x1, y1):
    m = np.zeros((GAME[1], GAME[0]), bool)
    m[y0:y1, x0:x1] = True
    return m


def cyan(a, thr=30):
    # sunlit water: blue and green well over red (never the grey crystal, the gilt, the coral or the cream)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b - r > thr) & (g - r > thr - 10) & (b > 110)


def ellipse(x0, y0, x1, y1):
    yy, xx = np.mgrid[:GAME[1], :GAME[0]]
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


def promenade_upright():
    # the teak planks (and the two chairs hanging on them, and the painted net beside the open porthole) between the
    # hull's two ends, under the overhang and above the girder at their foot; the two portholes, the davit and the
    # dark tear, and the coral and weed in front, all left as they are. The net is drawn over the opening as a sprite
    # (build_overlays.py cuts it from the room as it was before this edit)
    a = low('promenade')
    plank = (a.mean(2) > 105) & (a.max(2) - a.min(2) < 60)           # weathered teak, grey and pale
    plank = ndimage.binary_opening(plank, iterations=1)
    m = box(76, 27, 397, 192)
    for b in [(312, 44, 402, 200), (200, 160, 314, 200), (68, 146, 100, 200)]:
        m &= ~box(*b) | plank                                         # round the davit and coral, the planks alone
    dark = ndimage.binary_opening(a.mean(2) < 70, iterations=2)       # the davit's arm and the tear, not the seams
    m = ndimage.binary_closing(m, iterations=3) & box(76, 27, 397, 192) & ~ndimage.binary_dilation(dark, iterations=1)
    m &= ~(box(312, 44, 402, 200) & ~ndimage.binary_closing(plank, iterations=3))
    return m & ~ellipse(189, 40, 223, 90) & ~ellipse(217, 38, 262, 90)


def promenade_side():
    # the owner, on the upright pass: this screen is her side, walked along between the bow and the funnel, so the
    # teak planks, the chairs hanging on them and the painted net beside the open porthole become her hull plating,
    # and the rusty overhang along the top her white rail band, the whole width. The open porthole (the way in), the
    # davit and the dark tear (both hiding places), and the coral and weed in front are left as they are
    a = low('promenade')
    plank = ndimage.binary_opening((a.mean(2) > 105) & (a.max(2) - a.min(2) < 60), iterations=1)
    m = box(66, 0, 408, 193) | box(0, 0, 480, 28)
    for b in [(312, 44, 410, 200), (200, 160, 314, 200), (60, 146, 100, 200)]:
        m &= ~box(*b) | plank
    dark = ndimage.binary_opening(a.mean(2) < 70, iterations=2) & box(300, 30, 410, 200)
    m = ndimage.binary_closing(m, iterations=3) & (box(66, 0, 408, 193) | box(0, 0, 480, 28)) | box(0, 0, 480, 28)
    m &= ~ndimage.binary_dilation(dark, iterations=1)
    m &= ~(box(312, 44, 410, 200) & ~ndimage.binary_closing(plank, iterations=3))
    return m & ~ellipse(217, 38, 262, 90)


def staircase_stair():
    # the owner: a red-carpeted gallery up by the ceiling with a snapped rail and no stairs to it read as a staircase
    # stuck on the ceiling. The upper right (the gallery and the wall over the music salon's door), a strip between
    # that door and the dining doorway for the lower flight, and the pale fallen-rail lines in the light beam; the
    # ceiling shaft, the porthole, the deck plan and the three doors are left as they are
    m = box(262, 0, 442, 120) | box(383, 100, 416, 222) | box(204, 92, 264, 172)
    m &= ~box(190, 0, 288, 52) & ~box(266, 118, 336, 170) & ~box(338, 120, 383, 216) & ~box(416, 96, 462, 230)
    return m & ~ellipse(130, 88, 210, 172)


def ballroom_dry():
    # the sunlit water surface that is its ceiling, and the pool across the back of its floor: every water cell there,
    # the chandelier's crystal and its chain left out by colour
    a = low('ballroom')
    m = cyan(a) & (box(88, 0, 480, 50) | box(100, 178, 480, 226))
    m = ndimage.binary_closing(m, iterations=2) & (box(88, 0, 480, 50) | box(100, 178, 480, 226))
    crystal = (a.min(2) > 150) | ((a.max(2) - a.min(2) < 40) & (a.max(2) > 120))
    return m & ~ndimage.binary_dilation(crystal & box(320, 0, 480, 50), iterations=1)


def music_dry():
    # the ripples of a water surface along its top, between the pillar and the doorway; the coral left out by colour
    a = low('music')
    m = cyan(a, 20) & box(100, 0, 392, 34)
    return ndimage.binary_closing(m, iterations=2) & box(100, 0, 392, 34)


def bridge_dry():
    # the puddle across its floor between the wheel and the binnacle; the coral and weed standing in it left out
    a = low('bridge')
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = (b - r > 40) & (b > 100) & box(56, 172, 440, 218)
    return ndimage.binary_closing(m, iterations=2) & box(56, 172, 440, 218) & ~(
        ndimage.binary_dilation((r > b + 20) | ((g > b + 10) & (g > r)), iterations=1))


def descent_liner():
    # the far liner (read as a submarine: a low hull and a conning tower) and the water round her, taller this time
    # so her decks can stand on her hull; the coral in front left out
    a = low('descent')
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    k = (r <= g + 5) & (b >= g - 20)
    lab, n = ndimage.label(k & box(270, 66, 452, 142))
    k = lab == max(range(1, n + 1), key=lambda i: (lab == i).sum())
    return ndimage.binary_fill_holes(ndimage.binary_closing(k, iterations=1))


def lamp(room, lamp_box, cone_box):
    # a lit electric lamp on the wall of a wreck 21 years down, and the warm light it paints round it
    a = low(room)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    warm = (r - b > 25) & (g - b > 18) & (r > 90)            # lamplight, never the pink coral
    m = box(*lamp_box) | (warm & box(*cone_box))
    return ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2))


def engine_lamp():
    return lamp('engine', (96, 0, 122, 32), (90, 0, 134, 100))


def boiler_lamp():
    return lamp('boiler', (90, 76, 106, 112), (90, 60, 180, 140)) & ~box(0, 132, 480, 270) & ~box(128, 40, 162, 76)


def stokehold_lamp():
    return lamp('stokehold', (90, 76, 106, 104), (90, 60, 190, 140)) & ~box(112, 92, 124, 160) & ~box(128, 40, 162, 80)


UPRIGHT = {'staircase_stair': ('staircase', staircase_stair), 'promenade_upright': ('promenade', promenade_upright), 'promenade_side': ('promenade', promenade_side), 'ballroom_dry': ('ballroom', ballroom_dry),
           'music_dry': ('music', music_dry), 'bridge_dry': ('bridge', bridge_dry),
           'descent_liner': ('descent', descent_liner), 'engine_lamp': ('engine', engine_lamp),
           'boiler_lamp': ('boiler', boiler_lamp), 'stokehold_lamp': ('stokehold', stokehold_lamp)}


CURRENT = {'promenade_frame': ('promenade', promenade_frame), 'funnel_frame': ('funnel', funnel_frame),
           'descent_far_liner': ('descent', descent_far_liner)}
MASKS = {'descent_one_ship': ('descent', descent), 'promenade_one_ship': ('promenade', promenade),
         'funnel_one_ship': ('funnel', funnel), 'descent_debris': ('descent', descent_debris),
         'promenade_hull': ('promenade', promenade_hull)}
if len(sys.argv) < 2:
    sys.exit('usage: build_outside_masks.py <mask> [...]   one of: ' + ', '.join(MASKS)
             + ', ' + ', '.join(CURRENT) + ', ' + ', '.join(UPRIGHT)
             + '\n(funnel_one_ship and the third pass read the room as it was before their edit: not rebuilt once it is in)')
for name in sys.argv[1:]:
    if name in CURRENT or name in UPRIGHT:
        room, fn = CURRENT.get(name) or UPRIGHT[name]
        ys, xs = on_room(room)
        base = low(room).astype(np.uint8)[ys][:, xs]
        ref = f'{room}_current' if name in CURRENT else f'{name}_room'      # the upright pass keeps the old refs
        Image.fromarray(base).save(os.path.join(SCN, f'backgrounds/edit_raw/refs/{ref}.png'))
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
