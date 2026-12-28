#!/usr/bin/env python3
"""Follow the Water: the nine paintings, the win card, the opening's valley (valley.png, drawn Dec 18 2026 for
the opening alone) and its first scene, the Flores airstrip at dawn (strip.png, Dec 19 2026) the five side views (pool, ruin, aguada, chicle, swath; Dec 18 2026) and the terrace across the reservoir (aguada_hill, Dec 19 2026: the optional crossing), from Gemini's raw pictures to the game's 480x270 grid.

    backgrounds/raw/<room>.png   each room as Gemini drew it (scripts/prompts/<room>.txt). crash.png was drawn first, from
                                 text alone with Blackmarsh's cell (ref_grid_480_blackmarsh.png, a true 480x270 grid)
                                 attached for its pixel size only; every other room was drawn with crash.png attached.
                                 Gemini 3.1 Flash returns 1376x768: a 2.865-pixel grid is 480 cells across.

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged, never resampled), fitted to
480x270 and drawn back 4x with hard pixels: backgrounds/<room>.webp, and backgrounds/source/<room>_low.png (the game
pixels) for the other art scripts to read.

One room carries an edit (advkit.edits, merged into Gemini's raw picture before the grid is read; only the masked area
and what clearly changed beside it are taken, every other pixel is the original's):

    canopy   backgrounds/edit_raw/canopy_smoke_mask.png (the camp smoke painted magenta) and canopy_smoke_edit.png
             (prompts/canopy_smoke_edit.txt): the first painting drew Tito's smoke as a thin blue zigzag (panel round 2,
             Art and Sound, AI Skeptic); the edit is a pale grey column widening as it climbs.

Twelve rooms (REDRAWN) were drawn again whole on Dec 22 2026, each with its old built picture attached as the example of
its layout: the frames they had copied from the crash (and the masked corner and left-edge repaints laid over them)
are gone, and no strip is merged onto any of them.
The falls, the creek and the fig were drawn whole once more the same day with that first redraw attached
(prompts/<room>_redraw2.txt; the owner: the falls' dead tree, the creek's cut-in left, the fig's blocked way west), and
the creek a third time (prompts/creek_redraw3.txt: its second left bank was a wall of blocks). grade() tones a few
colours in code afterwards.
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
from advkit import pixgrid as P
from advkit import edits as E
import cv2
import numpy as np

# room -> [(mask, edit, box (x0, y0, x1, y1) on the raw picture where the edit may reach past the mask), ...], merged in
# order: each later mask was painted on the picture as the earlier edits left it
EDITS = {'canopy': [('backgrounds/edit_raw/canopy_smoke_mask.png', 'backgrounds/edit_raw/canopy_smoke_edit.png',
                     (960, 0, 1240, 420))],
}
# Dec 22 2026 (owner: "make sure that the left and the right side are never copied like that ... it's going to
# scream AI created"; then "give it an example and then have it regenerate the entire background ... don't
# superimpose a bunch of weird shit on it"): every room drawn with crash.png attached had copied its frame (the
# path climbing left; the pale trunk, orange heliconia and big leaf at the right). The Dec 18 corner repaints and
# the Dec 21 left-edge strips were masked edits merged on; twelve rooms are now redrawn whole instead, each with its
# old built picture attached as the example of its layout (backgrounds/raw/source/<room>_example.webp; the old raw
# beside it as <room>.png) and its own two edges described (prompts/<room>_redraw.txt). No strip is merged on: the
# canopy's smoke is the one edit left. tools/check-edge-copies.py keeps it that way (make.py check).
REDRAWN = ['creek', 'falls', 'fig', 'trail', 'cave', 'river', 'pool', 'swath', 'chicle', 'ruin', 'aguada',
           'aguada_hill']


def merged_raw(room, upto=None):
    """Gemini's raw picture of a room with its edits merged in order (the first `upto` of them), as a BGR array."""
    out = cv2.imread(os.path.join(SCN, f'backgrounds/raw/{room}.png'), cv2.IMREAD_COLOR)
    for mask, edit, box in EDITS.get(room, [])[:upto]:
        if not os.path.exists(os.path.join(SCN, edit)):
            break                                                   # an edit not made yet (its mask is the ask)
        ed = cv2.imread(os.path.join(SCN, edit), cv2.IMREAD_COLOR)
        region = E.region_from_mask(cv2.imread(os.path.join(SCN, mask), cv2.IMREAD_COLOR), out.shape)
        for b in ([box] if box and isinstance(box[0], int) else box or []):
            region = np.maximum(region, E.changed_near(out, ed, b, threshold=60, close_px=9, grow_px=5))
        out, info = E.merge(out, ed, region, feather=1.5, grow=3)
        print(f'{room}: {os.path.basename(edit)} merged ({info["inliers"]} inliers, residual {info["resid"]:.1f})')
    return out


def raw_picture(room):
    path = os.path.join(SCN, f'backgrounds/raw/{room}.png')
    if room not in EDITS:
        return P.load(path)
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        merged = os.path.join(tmp, f'{room}_merged.png')
        cv2.imwrite(merged, merged_raw(room))
        return P.load(merged)


def _ramp(x, lo, hi):
    return np.clip((x - lo) / (hi - lo), 0, 1)

def grade(low, room):
    """Small tone fixes on a room's game pixels, each a smooth function of the pixel's own colour inside a box
    (no mask edge, no pixel from anywhere else): the falls' lime moss calmed to the room's moss greens, the fig's
    gap light warmed from mint and its trodden trail brought down toward the forest floor (a reviewer, Dec 22 2026)."""
    hsv = cv2.cvtColor(low, cv2.COLOR_RGB2HSV).astype(np.float32)        # H 0-180, S and V 0-255
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    def box(x0, y0, x1, y1, soft=10):
        yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]
        dx = np.maximum(np.maximum(x0 - xx, xx - x1), 0); dy = np.maximum(np.maximum(y0 - yy, yy - y1), 0)
        return 1 - _ramp(np.hypot(dx, dy), 0, soft)
    if room == 'falls':
        w = box(0, 110, 150, 270) * _ramp(h, 26, 32) * (1 - _ramp(h, 48, 54)) * _ramp(s, 120, 200)
        s = s * (1 - 0.35 * w); v = v * (1 - 0.14 * w); h = h + 4 * w     # lime toward moss green, a step darker
    elif room == 'fig':
        w = box(18, 60, 62, 170) * _ramp(h, 40, 50) * (1 - _ramp(h, 85, 95)) * _ramp(v, 120, 190)
        h = h - 12 * w; s = s * (1 - 0.1 * w)                              # mint toward the sunlit yellow-green
        w = box(10, 160, 70, 240) * _ramp(h, 5, 10) * (1 - _ramp(h, 22, 28)) * _ramp(v, 100, 170)
        v = v * (1 - 0.2 * w); s = s * (1 - 0.1 * w)                       # the tan trail toward the dark floor
    else:
        return low
    hsv = np.dstack([np.clip(h, 0, 179), np.clip(s, 0, 255), np.clip(v, 0, 255)]).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)


# round 18 (the panel: "the bottom 12 px at x 300-720 is a band of vertical smears"): the cave's raw picture runs out a
# few rows short, so its last game rows repeat. Those rows of the pale floor are filled from the floor above them, a
# whole pixel at a time (advkit.edits.patch_fill: no colour the picture doesn't have), between the fern and the rock
BOTTOM_FILL = {'cave': (266, 182, 372)}


# round 23 (the panel: "a grey ghost spiral behind Tito"): the end of the rolled mat on his platform was drawn as a pale
# grey spiral that read as a ghost over his shoulder; the end is filled from the mat's own olive body, whole pixels
# (advkit.edits.patch_fill), so it reads as a plain bedroll. (y0, y1, x0, x1) of the end and the body it is read from
PATCHES = {'trail': [((129, 137, 130, 137), (127, 139, 116, 130))]}


def fill_bottom(low, room):
    for (ty0, ty1, tx0, tx1), (sy0, sy1, sx0, sx1) in PATCHES.get(room, []):
        t = np.zeros(low.shape[:2], bool)
        t[ty0:ty1, tx0:tx1] = True
        src = np.zeros_like(t)
        src[sy0:sy1, sx0:sx1] = True
        low = E.patch_fill(low, t, src, half=1, row_window=4)
    if room not in BOTTOM_FILL:
        return low
    y0, x0, x1 = BOTTOM_FILL[room]
    t = np.zeros(low.shape[:2], bool)
    t[y0:, x0:x1] = True
    src = np.zeros_like(t)
    src[y0 - 30:y0, x0:x1] = True
    return E.patch_fill(low, t, src, half=2, row_window=30)


# first-room round 3 (the Director and Polish Lead: "the burnt pines on the far ridge are pure-black, one-game-pixel
# strokes with no shading, unlike every other tree in the shot; at 200% it reads as a scratch"): the valley's snags are
# re-toned in whole game pixels from the shot's own light. Every near-black pixel in the ridge's box becomes a hazed
# charcoal (the ridge is miles off: no pure black there), and a trunk (a vertical run of three or more) gains a second,
# sunlit column of warm ash on its right, the sun's side in this shot, below its two-pixel tip, so each pine reads as a
# charred trunk with a lit flank, as the canopy's trees are shaded. The landmark stays where it is (Don Tito: "Over the
# ridge, where the old pines burned"). (x0, y0, x1, y1) of the box in game pixels, then the two tones.
SNAGS = {'valley': ((70, 64, 210, 100), (46, 45, 50), (118, 113, 108))}


def char_snags(low, room):
    if room not in SNAGS:
        return low
    (x0, y0, x1, y1), core, lit = SNAGS[room]
    out = low.copy()
    dark = low[..., :3].astype(int).sum(axis=2) < 120
    box = np.zeros_like(dark)
    box[y0:y1, x0:x1] = True
    snag = dark & box
    out[snag] = core
    for x in range(x0, x1):
        y = y0
        while y < y1:
            if not snag[y, x]:
                y += 1
                continue
            top = y
            while y < y1 and snag[y, x]:
                y += 1
            if y - top >= 3 and x + 1 < low.shape[1]:
                for yy in range(top + 2, y):                    # the tip stays one pixel wide
                    if not snag[yy, x + 1]:
                        out[yy, x + 1] = lit
    return out


# first-room round 4 (the Director and Polish Lead: "the block still sits on a flat grey band, a little pasted in among
# the greens, with a few sky-blue pixels fringing the trunk tops"): two passes after char_snags(), whole game pixels,
# every colour read from the shot itself. (1) The fringe: each small blob of blended pixels against the sky at a trunk
# (the picture's light-blue and teal mixes of trunk and sky, a few pixels each, within two of a trunk) is settled: a
# dark one standing upright (a trunk piece) becomes the trunk's charcoal, the rest that row's own sky colour, and a
# charcoal pixel left floating goes to sky, so each tip ends clean. (2) The band's edge: the burnt ground's grey met the canopy and the far ridge on a ruled
# line; its border is broken up in clumps two pixels across, up to three pixels in, thinning inward: grey beside the
# canopy takes the canopy's own shadow greens (the darker half of the mid-greens just under the burn, never the
# foreground's outlines), grey beside the ridge takes that ridge pixel's colour. A fixed hash, not a random draw, so a
# rebuild is byte-identical. (x0, y0, x1, y1) of the box, then the row the sky zone ends at (the ridge's top).
BURN = {'valley': ((64, 64, 236, 106), 84)}
# first-room round 5 (the Director and Polish Lead: "a short flat grey tail still runs right of the trunks along the
# ridge line, a little like a strip"): (3) past the last tall trunk the burnt ground's muddy grey-browns, too thin
# for the edge breaking to reach through, go back to the hill: the far ridge's own blue-green from just above, or the
# canopy's shadow greens where the canopy already stands over the pixel. The first columns thin out in clumps (the
# same fixed hash), so the burn fades out instead of stopping on a line. (x0, x_full, y0, x1, y1): fading from x0,
# all gone from x_full.
BURN_TAIL = {'valley': (190, 202, 82, 236, 98)}


def _hash(x, y, k=0):
    h = (x * 374761393 + y * 668265263 + k * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 0xFFFFFFFF


def blend_burn(low, room):
    if room not in BURN:
        return low
    (x0, y0, x1, y1), sky_end = BURN[room]
    core, lit = SNAGS[room][1], SNAGS[room][2]
    rgb = low[..., :3].astype(int)
    out = low.copy()
    snag = np.all(rgb == core, axis=2) | np.all(rgb == lit, axis=2)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lum = (rgb @ np.array([299, 587, 114])) // 1000
    sky = (b > 235) & (g > 210)
    four = ((-1, 0), (1, 0), (0, -1), (0, 1))

    # (1) the sky fringe: small blobs of neither sky nor trunk in the sky zone, touching a trunk
    zone = np.zeros_like(sky)
    zone[y0:sky_end, x0:x1] = True
    blend = zone & ~sky & ~snag
    n, lab = cv2.connectedComponents(blend.astype(np.uint8), connectivity=4)
    sizes = np.bincount(lab.ravel(), minlength=n)
    trunk = snag.copy()
    for y in range(y0, sky_end):
        rowsky = [tuple(rgb[y, x]) for x in range(x0, x1) if sky[y, x]]
        fill = max(set(rowsky), key=rowsky.count) if rowsky else None
        for x in range(x0, x1):
            k = lab[y, x]
            if not k or sizes[k] > 6 or fill is None:
                continue
            if not snag[y - 2:y + 3, x - 2:x + 3].any():
                continue
            upright = any(snag[y + d, x] or lab[y + d, x] == k for d in (-1, 1))
            if lum[y, x] < 120 and upright:
                out[y, x, :3] = core
                trunk[y, x] = True
            else:
                out[y, x, :3] = fill
    for y in range(y0, sky_end):                          # a charcoal pixel left floating in the sky goes
        for x in range(x0, x1):
            if trunk[y, x] and not any(trunk[y + dy, x + dx] for dy, dx in four):
                rowsky = [tuple(rgb[y, xx]) for xx in range(x0, x1) if sky[y, xx]]
                if rowsky:
                    out[y, x, :3] = max(set(rowsky), key=rowsky.count)

    # (2) the band's ruled edge, broken in clumps
    hi, lo = rgb.max(axis=2), rgb.min(axis=2)
    band = (hi - lo < 22) & (lum > 50) & (lum < 112) & ~snag
    green = (g > r + 25) & (g > b) & ~snag
    teal = (g > r + 20) & (b > g - 5) & ~sky
    mid = green[y1 - 12:y1 + 6, x0:x1] & (lum[y1 - 12:y1 + 6, x0:x1] > 70)
    greens = rgb[y1 - 12:y1 + 6, x0:x1][mid]
    greens = greens[np.argsort(greens @ np.array([299, 587, 114]))][: len(greens) // 2]
    shades = [tuple(int(v) for v in greens[int(len(greens) * f)]) for f in (0.2, 0.5, 0.8)]
    src = {}
    frontier = []
    for y in range(y0, y1):
        for x in range(x0, x1):
            if not band[y, x]:
                continue
            for dy, dx in four:
                yy, xx = y + dy, x + dx
                if green[yy, xx]:
                    src[(y, x)] = 'canopy'
                elif teal[yy, xx] and yy < sky_end + 2:
                    src[(y, x)] = tuple(rgb[yy, xx])
                else:
                    continue
                frontier.append((y, x))
                break
    dist = {}
    for d in (1, 2, 3):
        nxt = []
        for y, x in frontier:
            if (y, x) in dist:
                continue
            dist[(y, x)] = d
            for dy, dx in four:
                yy, xx = y + dy, x + dx
                if y0 <= yy < y1 and x0 <= xx < x1 and band[yy, xx] and (yy, xx) not in dist:
                    src.setdefault((yy, xx), src[(y, x)])
                    nxt.append((yy, xx))
        frontier = nxt
    keep = {1: 0.6, 2: 0.32, 3: 0.12}
    for (y, x), d in dist.items():
        if 0.65 * _hash(x // 2, y // 2, 1) + 0.35 * _hash(x, y, 2) < keep[d]:
            c = src[(y, x)]
            out[y, x, :3] = shades[int(_hash(x, y, 3) * 3) % 3] if c == 'canopy' else c

    # (3) the tail right of the trunks, into the ridge
    tx0, full, ty0, tx1, ty1 = BURN_TAIL[room]
    muddy = (g - r <= 24) & (lum > 50) & (lum < 125) & ~snag
    seen = [tuple(rgb[y, x]) for y in range(ty0, ty0 + 6) for x in range(tx0, tx1) if teal[y, x] and not muddy[y, x]]
    ridge = max(set(seen), key=seen.count)                # the far ridge's one flat blue-green
    lit_green = tuple(rgb[y1 - 12:y1 + 6, x0:x1][mid][np.argsort(rgb[y1 - 12:y1 + 6, x0:x1][mid] @
                      np.array([299, 587, 114]))][int(mid.sum() * 0.75)])     # the canopy's lit clumps
    for x in range(tx0, tx1):
        for y in range(ty0, ty1):
            if not muddy[y, x] or _hash(x // 2, y // 2, 4) >= (x - tx0 + 1) / (full - tx0):
                continue
            # the ridge down to where the canopy begins, the canopy's greens (in clumps) from there
            out[y, x, :3] = ridge if y <= ty0 + 4 and not green[y - 3:y, x].any() else \
                (lit_green if _hash((x + y) // 3, y // 2, 5) < 0.3 else shades[int(_hash(x // 2, y, 3) * 3) % 3])
    return out

GAME = (480, 270)
ROOMS = ['crash', 'creek', 'falls', 'fig', 'canopy', 'trail', 'ridge', 'cave', 'river', 'win', 'valley',
         'pool', 'ruin', 'aguada', 'chicle', 'swath',          # the five side views (Dec 18 2026)
         'strip',                                                # the opening's first scene: Flores at dawn (Dec 19 2026)
         'mountains',                                            # the opening's second: over the Maya Mountains (Dec 19 2026)
         'aguada_hill']                                          # the terrace across the reservoir (the optional crossing)
if __name__ == '__main__':
    for room in (sys.argv[1:] or ROOMS):   # a room's name: that room alone
        raw = raw_picture(room)
        grid = P.grid_of(raw)
        low = P.fit(P.sample(raw, *grid), GAME)
        low = blend_burn(char_snags(fill_bottom(grade(low, room), room), room), room)
        P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_low.png'))
        P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{room}.webp'))
        print(f'{room}: {grid[0]:.3f}-pixel grid -> backgrounds/{room}.webp')
