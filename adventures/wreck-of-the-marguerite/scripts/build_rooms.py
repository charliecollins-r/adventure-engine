#!/usr/bin/env python3
"""The Wreck of the Marguerite: the nineteen rooms, the opening's sea and the win card, from Gemini's raw pictures to the
game's 480x270 grid.

    backgrounds/edit_raw/<edit>.png   the ballroom and the reef under the launch repainted inside magenta masks
                                 (backgrounds/edit_masks/, scripts/prompts/edit_<edit>.txt); only the masked cells (and
                                 the cells an edit changed inside a given box) are taken, cell for cell on the room's
                                 own grid. Every other room is one whole picture: the reef screens and ten interiors
                                 were drawn afresh on Dec 22 2026 with the room as it stood attached as the layout
                                 (backgrounds/edit_raw/refs/<room>_regen_layout.png, its copied corners grey), and the
                                 same day the stokehold and seven of those interiors again with their coral motifs
                                 greyed (<room>_regen2_layout.png), so no room shares another's corners or growth and
                                 no edit is merged onto them.
    backgrounds/raw/<room>.png   each room as Gemini drew it (scripts/prompts/<room>.txt). bow.png was drawn first, from
                                 text alone with Blackmarsh's cell (ref_grid_480_blackmarsh.png, a true 480x270 grid)
                                 attached for its pixel size only; every other picture was first drawn with bow.png
                                 attached (the win card with launch.png), and the redrawn rooms with their own layout
                                 (above; the first pictures are in raw/v1/, the first redraws of the second pass in raw/v2/). Gemini 3.1 Flash returns 1376x768: a 2.865-pixel grid.

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged, never resampled), fitted to
480x270 and drawn back 4x with hard pixels: backgrounds/<room>.webp, and backgrounds/source/<room>_low.png (the game
pixels) for the other art scripts to read. A room on another grid stops the build (a re-prompt, never a resample).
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

GAME = (480, 270)
ROOMS = ['launch', 'descent', 'bow', 'promenade', 'funnel', 'stern', 'staircase', 'ballroom', 'dining', 'galley', 'music',
         'purser', 'cabin14', 'wireless', 'bridge', 'hold', 'engine', 'boiler', 'stokehold', 'intro_sea', 'win', 'death_grouper']
# the distant launch in the launch and win pictures, in game pixels: its columns and the first row of hull to go under
SETTLE = {'launch': (394, 430, 82), 'win': (391, 425, 82)}
SINK = 2
# rooms changed by a masked edit, merged in game pixels: (edit picture, mask, extra ellipses in game pixels to take
# whole, x0, y0, x1, y1). The edit re-renders every pixel (the stair hall's shaft came back as a beam), so only the
# repainted area is kept.
EDITS = {
         # the stair hall (its porthole and its collapsed grand stair), the boiler room (its ladder and catwalk ledge,
         # its dead lamp), the engine room's dead lamp, the music salon's ceiling and the bridge's dry planks were masked
         # edits merged here; since Dec 22 2026 those five rooms, with the dining saloon, the galley, the purser's office,
         # cabin 14 and the hold, are whole new pictures (backgrounds/raw/<room>.png) drawn with the room as it stood
         # attached as the layout and its copied corner corals left grey, so each corner holds that room's own things
         # and no edit is merged onto them (the old pictures and edits are kept: raw/v1/, edit_raw/)
         # the stokehold's two edits (round 8's bulkhead doorway and coal chute, its dead lamp) are retired too: since
         # Dec 22 2026 it is a whole picture drawn with its edited room as the layout (edit_raw/v1/ keeps the edits)
         # the ballroom's dry edit (its ceiling was a sunlit water surface, the back of its floor a pool) is retired:
         # since Dec 22 2026 the ballroom too is a whole picture drawn with the room as it stood as the layout
         # the outside is ONE ship (owner, Dec 20 2026: "what ship is being shown behind there?"). The reef under the
         # launch, two edits: from the first only the whole liner lying small and hazy in the far water at the right,
         # bow toward us, where the way "along the reef" leads (its last field: take nothing outside that box); from
         # the second the wreckage, which read as a second, smaller boat and in the first edit as plates too big for
         # the frame: a few small scraps of her plating scattered on the sand (what its Look and its death always said)
         'descent': [('backgrounds/edit_raw/descent_debris.png', 'backgrounds/edit_masks/descent_debris.png',
                      [], (24, 82, 362, 244)),      # and the old wreck's ends that stuck out past the mask
                     ('backgrounds/edit_raw/descent_one_ship.png', 'backgrounds/edit_masks/descent_one_ship.png',
                      [], [(272, 84, 452, 134), (336, 134, 452, 160)], [(232, 80, 452, 134), (336, 134, 452, 160)]),
                     # and the far liner drawn again (the third edit): the second drew her pale, short and with one
                     # funnel standing, a small steamer, while her funnel lies fallen on the sand two screens on.
                     # Now she is long, low and dark with a row of ports, her bow at the left, a stump where the
                     # funnel stood (edit_descent_far_liner.txt; masked on the room as merged, coral left in front)
                     ('backgrounds/edit_raw/descent_far_liner.png', 'backgrounds/edit_masks/descent_far_liner.png', []),
                     # and once more (the upright pass, Dec 21 2026): low and dark with a stump, she read as a
                     # submarine. Now a tall liner sitting upright, sheer line sweeping up to the bow toward us, rows
                     # of ports, her decks stepped along her top and only a funnel's broken base
                     ('backgrounds/edit_raw/descent_liner.png', 'backgrounds/edit_masks/descent_liner.png', [])],
         # the promenade and the funnel had three and two masked edits here (her iron to every edge, her hull side
         # instead of the teak deck, the funnel's hull the bow's black); since Dec 22 2026 they, the bow and the stern
         # are whole new pictures (backgrounds/raw/<room>.png) drawn with the room as it stood attached as the layout,
         # so no edit is merged onto them (the old pictures and edits are kept: raw/v1/, edit_raw/)
         }
# an edit's light or reach can run past its mask, so inside a box given after the ellipses (game pixels) every cell the
# edit changed by more than CHANGED is taken too; cells it only re-rendered stay the room's.
CHANGED = 60


def merge_edit(low, grid, edit, mask, ellipses, changed_in=None, within=None):
    import numpy as np
    from PIL import Image
    b = P.fit(P.sample(P.load(os.path.join(SCN, edit)), *grid), GAME)
    m = np.asarray(Image.open(os.path.join(SCN, mask)).convert('RGB')).astype(int)
    mag = (m[..., 0] > 240) & (m[..., 1] < 20) & (m[..., 2] > 240)
    take = np.asarray(Image.fromarray(mag.astype(np.uint8) * 255).resize(GAME, Image.NEAREST)) > 127
    yy, xx = np.mgrid[:GAME[1], :GAME[0]]
    for x0, y0, x1, y1 in ellipses:
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        take |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    if changed_in:
        diff = np.abs(b[..., :3].astype(int) - low[..., :3].astype(int)).sum(2) > CHANGED
        for x0, y0, x1, y1 in [changed_in] if isinstance(changed_in[0], (int, float)) else changed_in:   # a box, or several
            take |= diff & (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    if within:                                   # an edit used for one part only: nothing outside these boxes
        keep = np.zeros_like(take)
        for x0, y0, x1, y1 in [within] if isinstance(within[0], (int, float)) else within:
            keep |= (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        take &= keep
    out = low.copy()
    out[take] = b[take][..., :low.shape[2]] if b.shape[2] >= low.shape[2] else b[take]
    return out


def reef_sand(before, low, top=197, rows=(226, 240)):
    """The descent's edits drew their sand a shade off the room's rippled blue-white, so a merged area ended in a pale
    box. Every sand cell an edit brought in below `top` is the room's own sand again, a whole game pixel, never a
    blend: the cell that was there if it was sand already, else (under the old wreck) the cell in the same column of
    the clear sand in rows `rows`, tiled down, stepping sideways past a pebble or a weed."""
    import numpy as np
    from scipy import ndimage
    is_sand = lambda a: (a.min(2) > 150) & (a.max(2) - a.min(2) < 80)
    out = low.copy()
    rgb, old = low[..., :3].astype(int), before[..., :3].astype(int)
    new = (rgb != old).any(2)
    sand, was = is_sand(rgb), is_sand(old)
    lab, n = ndimage.label(new & ~sand & (np.arange(low.shape[0])[:, None] >= top))
    if n:                                        # and the specks of its shading left alone in that sand
        size = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        sand = sand | np.isin(lab, [i + 1 for i, k in enumerate(size) if k <= 8])
    h = rows[1] - rows[0]
    for y, x in zip(*np.nonzero(new & sand)):
        if y < top:
            continue
        if was[y, x]:
            out[y, x] = before[y, x]
            continue
        sy = rows[0] + (y - top) % h
        sx = next((c for c in (x, x + 40, x - 40, x + 80, x - 80) if 0 <= c < low.shape[1] and was[sy, c]), x)
        out[y, x] = before[sy, sx]
    return out


DEBRIS_BOX = (24, 82, 362, 244)     # the debris edit's changed_in box (EDITS['descent'][0]), game pixels
LINE_EAST = 248                     # the first game column right of the painted shot line (244-247)


def debris_sand(before, low, mask='backgrounds/edit_masks/descent_debris.png'):
    """First-room panel round 7 (the polish lead): the debris edit's box (cells it changed past its mask, for the
    old wreck's ends) also took the edit's own sand, a shade lighter than the room's, with a faint dotted grid in it,
    so a straight-edged pale rectangle sat in the sand right where she lands. Inside that box and outside the mask,
    every cell the edits changed is the room's sand again, except the plating scraps (red-brown or dark blobs of 6+
    cells): the cell that was there if it was sand already, else (the old wreck's outline) the sand beside it on its
    own row, whole pixels. Returns the picture, the cells put back
    as the room had them, the small cells filled in code (specks, the outline's runs) and the old pipe's footprint
    filled patch by patch, which make.py check reads with advkit.edits.seam_report."""
    import numpy as np
    from PIL import Image
    from scipy import ndimage
    from advkit.edits import patch_fill
    m = np.asarray(Image.open(os.path.join(SCN, mask)).convert('RGB')).astype(int)
    mag = (m[..., 0] > 240) & (m[..., 1] < 20) & (m[..., 2] > 240)
    mk = np.asarray(Image.fromarray(mag.astype(np.uint8) * 255).resize(GAME, Image.NEAREST)) > 127
    x0, y0, x1, y1 = DEBRIS_BOX
    box = np.zeros(mk.shape, bool); box[y0:y1, x0:x1] = True
    # put back right of the shot line only (game column 248 on): left of it the edit's sand runs on under the light
    # shaft and the corals, where the room's own cells are the old wreck's dithered shadow
    east = box.copy(); east[:, :LINE_EAST] = False
    rgb, old = low[..., :3].astype(int), before[..., :3].astype(int)
    sandy = lambda a: (a[..., 2] > a[..., 0] + 30) & (a.mean(2) > 110)
    # inside the mask too, on the seabed: a cell the edit drew as its pale sand where the room had sand already (the
    # rock's shadow band right of the old pipe, clear of the old wreck) is the room's again; the
    # scraps and weeds it drew are left alone
    seabed = np.arange(GAME[1])[:, None] >= 195
    wreck_foot = ndimage.binary_dilation(mk & ~sandy(old), np.ones((3, 3)))   # the old wreck and its outline
    back_in = east & mk & seabed & sandy(rgb) & sandy(old) & ~wreck_foot & (rgb != old).any(2)
    low = low.copy(); low[back_in] = before[back_in]; rgb = low[..., :3].astype(int)
    region = east & ~mk & seabed & (rgb != old).any(2)
    scrap = region & ((rgb[..., 0] > rgb[..., 2]) | (rgb.mean(2) < 90))
    lab, n = ndimage.label(scrap)
    if n:
        size = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
        scrap = np.isin(lab, [i + 1 for i, k in enumerate(size) if k >= 6])
    scrap = ndimage.binary_dilation(scrap) & region       # a scrap's own edge cells stay with it
    hole = (region & ~scrap & (sandy(rgb) | sandy(old))) | back_in    # sand only: corals and weeds stay as drawn
    out = low.copy()
    back = hole & sandy(old)
    out[back] = before[back]
    fill = hole & ~back
    # the old wreck's outline cells past the mask (a few short runs along its foot) take the room's sand from their
    # own row: each run is the run of cells just left of it (whole pixels; ripples run along the rows)
    for y in np.nonzero(fill.any(1))[0]:
        xs = np.nonzero(fill[y])[0]
        for run in np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1):
            w = len(run)
            out[y, run] = out[y, run - w] if run[0] - w >= 0 and not fill[y, run - w].any() else out[y, run + w]
    # where the old pipe lay right of the line, the edit's paler sand (a band under the rock) is the room's sand,
    # matched patch by patch from the sand round it (advkit.edits.patch_fill, whole pixels)
    o = out[..., :3].astype(int)
    foot = east & (np.arange(GAME[1])[:, None] >= 189) & mk & ~sandy(old) & (o != old).any(2) & ~fill
    foot &= sandy(o) | ((o[..., 2] > o[..., 0] + 30) & (o.mean(2) > 70))    # its sand and the sand's shadow, no weed
    if foot.any():
        source = np.zeros(mk.shape, bool); source[189:262, LINE_EAST:] = True
        source &= sandy(o) & (o == old).all(2)              # the room's own sand only
        out = patch_fill(out, foot, source, half=2, row_window=6)
    # and the edit's sparkle specks left in its sand (white dots, an orange fleck: blobs of 1-4 cells lighter than the
    # sand round them; grey dots of 1-2 cells darker; every cell round them sand) are sand too, whole pixels from the
    # sand beside them
    a = out[..., :3].astype(int)
    lum = a.mean(2)
    med = ndimage.median_filter(lum, size=5)
    seabed = box & (np.arange(GAME[1])[:, None] >= 190)
    specks = np.zeros_like(seabed)
    for odd, most in ((lum - med > 11) | (a[..., 0] > a[..., 2]), 4), (med - lum > 11, 2):   # and grey dots, 1-2 cells
        lab, n = ndimage.label(seabed & odd, np.ones((3, 3)))
        for i in range(1, n + 1):
            blob = lab == i
            ring = ndimage.binary_dilation(blob, np.ones((3, 3))) & ~blob
            if blob.sum() <= most and sandy(a)[ring].all():
                specks |= blob
    if specks.any():
        source = np.zeros(mk.shape, bool); source[190:262, :] = True
        source &= sandy(a) & ~specks
        out = patch_fill(out, specks, source, half=1, row_window=4)
    return out, back, fill | specks, foot


def hull_to_ceiling(low, cols=(172, 320), keel=50, bottom=120, level=5, keep=0.3):
    """Teo's launch seen from below hung under the surface, its far end a dozen pixels down: a floating hull touches the
    ceiling of light. Each column from the surface down to well under the keel moves up (whole game pixels, nothing
    blended) by a smooth amount, read off a line fitted to the gunwale, until the gunwale is near the surface with a
    little of its tilt kept; under the keel the shift eases off row by row to nothing at `bottom` (each row picks one
    row of the old picture, never a blend), and it tapers off past both ends, so the water's shading runs on."""
    import numpy as np
    low = low.copy()
    lum = low[..., :3].astype(int).sum(2)
    cs, tops = [], []
    for c in range(*cols):
        dark = lum[3:40, c] < 250
        run = [i for i in range(len(dark) - 3) if dark[i:i + 4].all()]
        if run:
            cs.append(c); tops.append(3 + run[0])
    cs, tops = np.array(cs), np.array(tops)
    fit = np.polyfit(cs, tops, 1)
    good = np.abs(np.polyval(fit, cs) - tops) < 3      # the rope's stub and stray dark water left out
    fit = np.polyfit(cs[good], tops[good], 1)
    c0, c1 = cs[good].min(), cs[good].max()
    for c in range(c0 - 6, c1 + 10):
        k = 1.0 if c0 <= c <= c1 else (1 - (c0 - c) / 6 if c < c0 else 1 - (c - c1) / 10)
        d = int(round(max(0.0, np.polyval(fit, min(max(c, c0), c1)) - level) * (1 - keep) * k))
        if d:
            src = low[:, c].copy()
            for r in range(level, bottom):
                w = 1.0 if r < keel else (bottom - r) / (bottom - keel)
                low[r, c] = src[min(bottom - 1, int(round(r + d * w)))]
    return low


def dedither(low, rows, cols=None, min_step=14):
    """A two-colour checker dither in rows `rows` (a cell unlike its right neighbour but like the cell two along and
    the one diagonally below-right, so the pattern holds both ways) flattened to solid steps: every cell of the pattern
    takes the mean of its 2x2 block, which over a checker is one flat colour, in whole game pixels. Levels are summed
    over RGB; "unlike" is more than `min_step` apart (14; the funnel's faint checker on its pale band, 6)."""
    a = low.astype(np.int32)
    y0, y1 = rows
    x0, x1 = cols or (0, low.shape[1])
    hit = np.zeros(low.shape[:2], bool)
    for y in range(y0, min(y1, low.shape[0] - 1)):
        for x in range(x0, min(x1, low.shape[1] - 2)):
            p = a[y, x]
            # the picture's dither is noisy (its two colours drift), so near, not equal: a cell is "like" another
            # within 12 levels or 45% of the step between the two colours, whichever is more (the pale band's own
            # checker is only 20-30 levels apart, the white-and-grey one 150-250 apart with 30-40 of drift); the
            # pattern holds along four cells (when the row has them) and on the row below, which the band's plain grain
            # (a level or two) never does
            step = np.abs(p - a[y, x + 1]).sum()
            like = max(12, step * 0.45)
            if (step > min_step and np.abs(p - a[y, x + 2]).sum() < like
                    and (x + 3 >= low.shape[1] or np.abs(a[y, x + 1] - a[y, x + 3]).sum() < like)
                    and np.abs(p - a[y + 1, x + 1]).sum() < like):
                hit[y:y + 2, x:x + 2] = True
    out = low.copy()
    ys, xs = np.nonzero(hit)
    for y, x in zip(ys, xs):
        yb, xb = min(y, low.shape[0] - 2), min(x, low.shape[1] - 2)
        yb -= (yb - y0) % 2 if yb > y0 else 0        # blocks on an even grid from the band's top, so a cell and its
        xb -= xb % 2                                 # partner always share one block
        out[y, x] = a[yb:yb + 2, xb:xb + 2].reshape(-1, 3).mean(0).round().astype(np.uint8)
    # round 20 (the polish lead): a lone 2x2 checker cell left where the run is too short for the test above (a pair
    # of columns along a seam): its diagonals alike and unlike each other by more than 40 levels, flattened the same way
    b = out.astype(np.int32)
    for y in range(y0, min(y1, low.shape[0] - 1)):
        for x in range(x0, min(x1, low.shape[1] - 1)):
            p, q, r, t = b[y, x], b[y, x + 1], b[y + 1, x], b[y + 1, x + 1]
            if (np.abs(p - t).sum() < 24 and np.abs(q - r).sum() < 24 and np.abs(p - q).sum() > 40):
                out[y:y + 2, x:x + 2] = ((p + q + r + t) / 4).round().astype(np.uint8)
                b[y:y + 2, x:x + 2] = out[y:y + 2, x:x + 2]
    return out


def _ramp(x, lo, hi):
    import numpy as np
    return np.clip((x - lo) / (hi - lo), 0, 1)


def grade(low, room):
    """Small tone fixes on a room's game pixels, each a smooth function of the pixel's own colour (and a soft box),
    never a pixel from anywhere else (Follow the Water's grade()): the stokehold, drawn from text, came back blue-violet
    and brighter than the teal boiler room it opens off, with its two portholes glowing cyan in one of the four lowest
    rooms, where no daylight reaches (a reviewer, Dec 22 2026): its blues turned toward the boiler room's teal and a
    step darker, and the portholes' glass dimmed to a faint far glow."""
    import numpy as np, cv2
    if room == 'boiler':
        # round 12 (the designer): above the silver line the air is dry, and it read as more of the same sea. The
        # pocket (right of the first boiler's flank, x 118 on, where the surface line runs; above row 128) is warmed
        # and lifted toward the lamp-lit brown of dry iron, fading in over a few rows above the line and a few
        # columns from the boiler's flank, so the line stays the one hard edge. Below it the teal is untouched.
        rgb = low.astype(np.float32)
        yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]
        # round 13 (the director): the dry air runs the full width, over the near bulkhead too (its wall above the line
        # warmed like the rest), and the surface line runs on across the bulkhead to the frame's edge, a whole game
        # pixel's meniscus wobble along it (a row up or down in runs of a few cells, from a fixed pattern)
        k = _ramp(127 - yy, 0, 4)
        lum = rgb.mean(axis=2, keepdims=True)
        warm = (lum * 0.35 + rgb * 0.65) * np.array([1.22, 1.06, 0.8], np.float32) + np.array([10, 6, 0], np.float32)
        out = np.clip(rgb * (1 - k[..., None]) + warm * k[..., None], 0, 255).astype(np.uint8)
        wobble = [0] * 7 + [-1] * 5 + [0] * 9 + [1] * 4 + [0] * 6 + [-1] * 6 + [0] * 8 + [1] * 3
        # round 14 (the director: a dead-straight band laid over everything): the line catches the light unevenly,
        # bright where the lamp finds it and a step duller in runs between (a fixed pattern), dim where it crosses the
        # doorway's dark (the wall above it near black), with a dull cell here and there where a ripple turns away
        shine = [1.0] * 5 + [0.8] * 3 + [1.0] * 2 + [0.62] * 2 + [0.9] * 6 + [1.0] * 3 + [0.7] * 4 + [1.0] * 4 + [0.85] * 3
        for x in range(0, 118):
            r = 127 + wobble[x % len(wobble)]
            wall = float(low[r - 5:r - 1, x].mean())
            k = shine[x % len(shine)] * (0.55 if wall < 40 else 1.0)
            out[r - 1, x] = (54, 66, 66)                   # the meniscus's shadow on the wall
            out[r, x] = tuple(int(70 + (c - 70) * k) for c in (240, 252, 250))     # the silver line
            out[r + 1, x] = tuple(int(60 + (c - 60) * k) for c in (196, 220, 220))
        # the ladder's two rails go down through the surface: the painted line breaks at each (the rail's own iron
        # carried down through it), with a brighter cell either side where the water rides up the rail
        for c in (229, 254):
            iron = low[125, c].copy()
            for r in range(126, 134):
                if out[r, c].astype(int).mean() > 150:
                    out[r, c] = iron
                    for d in (-1, 1):
                        if out[r, c + d].astype(int).mean() > 150:
                            out[r, c + d] = (250, 255, 255)
        return out
    if room == 'funnel':
        # round 13 (the director): the fallen funnel read as new: clean buff paint, twenty-one years under. Its buff
        # (and only its buff: hue, saturation and value gate it, inside a box round the tube) is weathered in whole
        # game pixels from a fixed pattern: the whole a shade darker and duller, rust runs streaking down from the
        # top of the tube and its seams, and a few blotches, in the hull's own rust browns
        out = low.astype(np.float32)
        hsv = cv2.cvtColor(low, cv2.COLOR_RGB2HSV)
        yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]
        buff = ((hsv[..., 0] >= 10) & (hsv[..., 0] <= 28) & (hsv[..., 1] > 50) & (hsv[..., 2] > 110)
                & (xx >= 95) & (xx <= 300) & (yy >= 95) & (yy <= 215))
        rng = np.random.default_rng(1901)
        top = np.full(low.shape[1], 10 ** 6)
        cols = np.where(buff.any(0))[0]
        for x in cols:
            top[x] = np.where(buff[:, x])[0].min()
        streak = np.zeros(low.shape[:2], np.float32)
        for x in cols:
            if rng.random() < 0.4:                        # a run down from the tube's top edge
                n = int(rng.integers(6, 34))
                streak[top[x]:top[x] + n, x] = np.linspace(1.0, 0.2, n)[:max(0, min(n, low.shape[0] - top[x]))]
        for sx in (168, 236):                              # the seams bleed rust both sides
            for x in range(sx - 2, sx + 3):
                if 0 <= x < low.shape[1] and top[x] < 10 ** 6 and rng.random() < 0.8:
                    n = int(rng.integers(20, 60))
                    streak[top[x]:top[x] + n, x] = np.maximum(streak[top[x]:top[x] + n, x],
                                                              np.linspace(0.9, 0.1, n)[:max(0, min(n, low.shape[0] - top[x]))])
        blot = np.zeros(low.shape[:2], np.float32)
        for _ in range(26):
            cx, cy, r = rng.integers(100, 300), rng.integers(105, 210), rng.integers(2, 6)
            blot = np.maximum(blot, (((xx - cx) ** 2 + ((yy - cy) * 1.4) ** 2) <= r * r) * rng.uniform(0.5, 0.9))
        k = np.where(buff, np.maximum(streak, blot), 0)[..., None]
        rust = np.array([122, 64, 36], np.float32)
        base = np.where(buff[..., None], out * np.array([0.8, 0.74, 0.68], np.float32), out)
        out = base * (1 - 0.7 * k) + rust * 0.7 * k
        # round 18 (the polish lead: the deck band along the top read as a checkerboard at 200%): its two-colour
        # dither, as the picture came, flattened to solid steps
        # Round 19 (the polish lead: checker patches were left lower down, in the band where it slopes down to the left
        # edge and in the black hull under it): the same flattening over the band's left run and the hull beneath it
        # (round 20: and the faint checker, a step of 6-14 levels, the 200% look still found on the pale band)
        out = dedither(np.clip(out, 0, 255).astype(np.uint8), rows=(0, 30), min_step=6)
        # Round 20 (the polish lead: checker left on the band's upper edge and in a patch right of col 132, down to
        # row 100): the second pass widened to rows 30-100, columns 0-160
        return dedither(out, rows=(30, 100), cols=(0, 160), min_step=6)
    if room == 'ballroom':
        # round 13 (the director): the ballroom was the brightest and most cyan interior (Lab L 43, a -17), and the house
        # read as two ships. Graded toward the others (about L 30): darker overall, the pale cyan cells a step more,
        # the ceiling and the near floor into shadow, and its cyan pulled back toward the wall teal
        hsv = cv2.cvtColor(low, cv2.COLOR_RGB2HSV).astype(np.float32)
        h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
        yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]
        r = np.hypot((xx - 240) / 270.0, (yy - 140) / 150.0)
        k = 0.8 * (1 - 0.35 * _ramp(r, 0.5, 1.25)) * (1 - 0.32 * np.maximum(_ramp(70 - yy, 0, 70), _ramp(yy - 170, 0, 100)))
        pale = _ramp(v, 130, 210) * _ramp(170 - s, 0, 80)
        v = v * k * (1 - 0.2 * pale)
        s = s * 0.86
        hsv = np.dstack([h, np.clip(s, 0, 255), np.clip(v, 0, 255)]).astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    if room not in ('stokehold', 'purser', 'hold', 'dining', 'music'):
        return low
    hsv = cv2.cvtColor(low, cv2.COLOR_RGB2HSV).astype(np.float32)        # H 0-180, S and V 0-255
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    yy, xx = np.mgrid[0:low.shape[0], 0:low.shape[1]]
    if room in ('dining', 'music'):
        # round 12 (the critic and the director): the dining saloon and the music salon read brighter and flatter than
        # every other interior (Lab L 35.5 and 39.8 against the galley's 27 and the wireless room's 33), lit as if from
        # nowhere fifteen fathoms down. Each is graded into that range: a step darker overall, the pale flat cells
        # (the saloon's cloth-grey floor and ceiling, the salon's pale boards) a further step, and the ceiling and the
        # near floor falling into shadow toward the frame's top and foot, so the light gathers in the middle of the
        # room. The salon's back wall, glowing cyan behind the piano, is brought down too. Brass, wood and the
        # portholes' glass are saturated, so the pale term leaves them.
        base, edge, band = (1.0, 0.35, 0.38) if room == 'dining' else (0.97, 0.35, 0.30)
        r = np.hypot((xx - 240) / 270.0, (yy - 140) / 150.0)
        k = base * (1 - edge * _ramp(r, 0.5, 1.25)) * (1 - band * np.maximum(_ramp(70 - yy, 0, 70), _ramp(yy - 170, 0, 100)))
        pale = _ramp(v, 130, 200) * _ramp(150 - s, 0, 70)
        v = v * k * (1 - 0.22 * pale)
        if room == 'music':
            v = v * (1 - 0.18 * _ramp(v, 140, 200) * _ramp(h, 82, 88) * (1 - _ramp(h, 100, 106)))
        s = s * 1.08
        hsv = np.dstack([h, np.clip(s, 0, 255), np.clip(v, 0, 255)]).astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    if room == 'hold':
        # "My lamp makes a white room in the dark" (round 10: the hold was lit evenly, ceiling to corners): the hold
        # falls away into the dark round the lamp's reach, its ceiling and its far corners a step or two darker, the
        # middle where she stands untouched (the game's white lamp pool, lighting_variants, sits on it)
        r = np.hypot((xx - 225) / 250.0, (yy - 190) / 150.0)
        v = v * (1 - 0.5 * _ramp(r, 0.45, 1.25))
        # round 12 (the designer): still lit evenly enough that the lamp made no "white room". The whole hold goes
        # down to about 60%, so her lamp's pool (a light that follows her, screen-blended) is the light in it
        v = v * 0.6
        hsv = np.dstack([h, s, np.clip(v, 0, 255)]).astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    if room == 'purser':
        # the purser's office had a shaft of sunlight from its porthole across the panelling, fifteen fathoms down
        # (round 10, the director): along the shaft (from the porthole's centre, down and right) its pale yellow-green
        # cells go back to the wall's teal and a step darker, the moulding lines kept by scaling, not replacing; the
        # glass itself dimmed to a far glow. The safe and the brass rim are outside the hue gate and the box.
        d = np.array([1, 0.62]) / np.hypot(1, 0.62)
        px, py = xx - 125.0, yy - 30.0
        along, across = px * d[0] + py * d[1], -px * d[1] + py * d[0]
        band = _ramp(along, 12, 34) * _ramp(across, -26, -18) * (1 - _ramp(across, 30, 38)) * (1 - _ramp(xx, 262, 270))
        w = band * _ramp(h, 36, 48) * np.maximum(_ramp(86 - h, 0, 4), _ramp(205 - s, 0, 40))
        lit = _ramp(v, 140, 170)
        h = h + (87 - h) * w
        s = s + (212 - s) * w * lit + s * 0.25 * w * (1 - lit)
        v = v * (1 - 0.13 * w)
        v = v * (1 - 0.28 * (np.hypot(xx - 125, yy - 30) < 19) * _ramp(v, 160, 185))
        hsv = np.dstack([np.clip(h, 0, 179), np.clip(s, 0, 255), np.clip(v, 0, 255)]).astype(np.uint8)
        return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    def box(x0, y0, x1, y1, soft=4):
        dx = np.maximum(np.maximum(x0 - xx, xx - x1), 0); dy = np.maximum(np.maximum(y0 - yy, yy - y1), 0)
        return 1 - _ramp(np.hypot(dx, dy), 0, soft)
    w = _ramp(h, 95, 105) * (1 - _ramp(h, 135, 145))                    # the room's blues and violets
    h = h - 11 * w; v = v * (1 - 0.2 * w)
    near = (box(138, 66, 168, 98) + box(320, 66, 350, 98)).clip(0, 1)
    w = near * _ramp(v, 175, 195)
    v = v * (1 - 0.72 * w); s = s * (1 - 0.2 * w)                      # the portholes' glass: dark, dirty, deep
    w = near * _ramp(v, 150, 160)
    v = v * (1 - 0.3 * w)                                              # and their cyan rims no longer lit
    hsv = np.dstack([np.clip(h, 0, 179), np.clip(s, 0, 255), np.clip(v, 0, 255)]).astype(np.uint8)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)


# Rust drips under the cornice and the beams (round 10, the director: three interiors read as another painting from
# the rest of the wreck, which two redraws a room could not clean). Each drip is found in a small box, in game pixels,
# and filled with whole pixels copied from the same wall a few rows either way (advkit.edits.patch_fill: no pixel
# averaged or resampled). `wall`: a cell more than `n` (sum of |RGB|) from the wall just left and right of the box on
# its row (the salon's grey-green drips on its teal panels); `grey`: a cell whose green is not `n` over its red, and
# not a black line (the stokehold's red and brown rust); `navy`: a brown cell (blue not 30 over red) or a dark grey one
# (blue not 26 over green and dark) in the hold's lit bays, which keeps the navy arch frames.
DRIPS = {
    'music': ('wall', 30, [(117, 31, 131, 62), (238, 31, 258, 52), (316, 31, 332, 50)]),
    'hold': ('navy', 0, [(110, 36, 152, 80), (164, 37, 201, 80), (205, 38, 250, 70)]),
    'stokehold': ('grey', 12, [(2, 18, 50, 75), (268, 64, 302, 88), (2, 100, 24, 128)]),
}


def dedrip(low, room):
    import numpy as np, cv2
    from advkit.edits import patch_fill
    if room not in DRIPS:
        return low
    kind, n, boxes = DRIPS[room]
    f = low.astype(int); H, W = f.shape[:2]
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    inbox = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in boxes:
        inbox[y0:y1, x0:x1] = True
    if kind == 'wall':
        drip = np.zeros((H, W), bool)
        for x0, y0, x1, y1 in boxes:
            side = np.median(np.concatenate([f[y0:y1, max(0, x0 - 6):x0], f[y0:y1, x1:x1 + 6]], 1), axis=1)
            drip[y0:y1, x0:x1] = np.abs(f[y0:y1, x0:x1] - side[:, None, :]).sum(-1) > n
        grow = 3
    elif kind == 'grey':
        drip = (g - r < n) & (f.sum(-1) > 60); grow = 2
    else:
        drip = (b - r < 30) | ((b - g < 26) & (f.sum(-1) < 0x9a)); grow = 3
    k = np.ones((grow, grow), np.uint8)
    target = cv2.dilate((drip & inbox).astype(np.uint8), k).astype(bool) & inbox
    near = cv2.dilate(inbox.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) if kind != 'wall' else \
        cv2.dilate(inbox.astype(np.uint8), np.ones((9, 49), np.uint8)).astype(bool)
    source = near & ~cv2.dilate((drip & near).astype(np.uint8), np.ones((5, 5) if kind == 'wall' else (3, 3), np.uint8)).astype(bool)
    return patch_fill(low, target, source, half=2, row_window=3 if kind != 'navy' else 4)


# `build_rooms.py descent bow` remakes only the rooms named (default: every room)
for room in [r for r in ROOMS if r in sys.argv[1:]] or ROOMS:
    if not os.path.exists(os.path.join(SCN, f'backgrounds/raw/{room}.png')):
        print(f'{room}: no picture yet'); continue
    raw = P.load(os.path.join(SCN, f'backgrounds/raw/{room}.png'))
    grid = P.grid_of(raw)
    if abs(raw.shape[1] / grid[0] - 480) > 3 and room not in ('intro_sea', 'win', 'death_grouper'):   # the opening's sea is drawn on its own grid (464 cells): a cinematic, cover-fitted
        sys.exit(f'{room}: drawn on a {grid[0]:.3f}-pixel grid, not 480 across: re-prompt it')
    low = P.sample(raw, *grid)
    if room in ('win', 'death_grouper') and low.shape[1] < GAME[0]:
        # the win card came back 1344 wide (469 cells): its edge cells mirrored, half each side, a rail and the sea, never a resample
        import numpy as np
        n = GAME[0] - low.shape[1]
        low = np.pad(low, ((0, 0), (n // 2, n - n // 2)) + ((0, 0),) * (low.ndim - 2), mode='reflect')
    if room != 'intro_sea' and low.shape[0] < GAME[1]:
        # 768 rows on a 2.865 grid read as 268 cells: the picture has no more rows, so it keeps its top and the two
        # rows under it are black, a letterbox (a mirror or an edge pad made rows the picture never drew: ghosts and smears)
        import numpy as np
        low = np.pad(low, ((0, GAME[1] - low.shape[0]), (0, 0)) + ((0, 0),) * (low.ndim - 2), mode='constant')
    low = P.fit(low, GAME) if room != 'intro_sea' else low
    if room == 'death_grouper':
        # the one death card on a full-brightness picture (round 7: the red title and cream words sat over the
        # chandelier and the bright bow): every game pixel at 55%, so the card reads; still whole cells, no blur
        low = (low.astype(float) * 0.55).round().astype(low.dtype)
    if room in SETTLE:
        # the Corbetts' launch on the horizon was drawn with its whole hull clear of the sea, keel stripe and all (the
        # owner, Dec 17 2026: boats float above the water). Its bottom rows go under: the game pixels below its
        # waterline, its wash and its reflection included, move up by SINK rows, and the sea fills in under them.
        x0, x1, wl = SETTLE[room]
        low = low.copy()
        low[wl:wl + 8, x0:x1] = low[wl + SINK:wl + 8 + SINK, x0:x1]
    if room == 'descent':
        low = hull_to_ceiling(low)
    if room in EDITS:
        before = low
        for e in EDITS[room] if isinstance(EDITS[room], list) else [EDITS[room]]:
            low = merge_edit(low, grid, *e)
        if room == 'descent':
            low = reef_sand(before, low)
            low, sand_back, sand_fill, sand_foot = debris_sand(before, low)
    if room == 'bridge':
        # the bridge's single-room redraw (Dec 22 2026) dropped the engine telegraph's brass lever above its dial (a
        # reviewer): the room's own lever is put back from its drawing before (raw/v7/), whole game pixels at its own
        # spot, the lever and its outline only (the old window's blue around it is left as the new glass)
        import numpy as np
        old = P.load(os.path.join(SCN, 'backgrounds/raw/v7/bridge.png'))
        old = P.sample(old, *P.grid_of(old)).astype(int)
        y0, y1, x0, x1 = 69, 82, 233, 242          # the lever, above the dial's rim (dial and rim the same in both)
        b = old[y0:y1, x0:x1]
        lever = ~((b[..., 2] > b[..., 0] + 60) & (b[..., 2] > 140) & (b[..., 1] > 100))
        low = low.copy()
        low[y0:y1, x0:x1][lever] = b[lever].astype(low.dtype)
    low = dedrip(low, room)
    if room == 'boiler':
        # the air pocket's surface was one white line across the whole frame, over the near bulkhead and its door too
        # (round 10, the director): a level surface meets the far wall at one height and a nearer wall elsewhere, so
        # it now stops where the first boiler starts and the bulkhead is whole there (its rows copied from its own
        # wall just above and below, advkit.edits.patch_fill, whole pixels)
        import numpy as np
        from advkit.edits import patch_fill
        target = np.zeros(low.shape[:2], bool); source = np.zeros(low.shape[:2], bool)
        target[121:135, 0:118] = True
        source[100:121, 0:118] = True; source[135:160, 0:118] = True
        low = patch_fill(low, target, source, half=3, row_window=16)
    if room == 'descent':
        # First-room panel round 6 (the director: the shot line ran down the face of the launch's hull, and coming down
        # it she was drawn across the planks as if through the keel): the line's run over the hull (game columns
        # 244-247, the gunwale's row 5 to the keel's row 42) is filled from the hull's own planks either side (whole
        # pixels, advkit.edits.patch_fill, each row from its own row), so the line hangs from under the keel; the hull
        # is drawn over her as she comes down (build_adventure.py DESCENT_HULL, a view.foreground), so she comes down
        # the far side of the launch and onto the line below it
        import numpy as np
        from advkit.edits import patch_fill
        target = np.zeros(low.shape[:2], bool); source = np.zeros(low.shape[:2], bool)
        target[5:43, 244:248] = True
        source[5:43, 200:244] = True; source[5:43, 248:300] = True
        low = patch_fill(low, target, source, half=2, row_window=1)
        # the holes filled in code, for make.py check's seam and residue pass (advkit.edits.seam_report): 0 the
        # debris box's sand put back as the room had it, 1 its specks and the old outline's runs filled from the sand
        # beside them, 2 the shot line's run over the hull, 3 the old pipe's footprint filled from the sand round it
        np.save(os.path.join(SCN, 'backgrounds/source/descent_holes.npy'),
                np.stack([sand_back, sand_fill, target, sand_foot]))
    low = grade(low, room)
    P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_low.png'))
    # the win picture itself is only a source now: the game shows sunset.webp and win_card.webp; and the opening's day
    # sea is only a source since first-room panel round 8: build_intro_night.py grades it into intro_night.webp
    if room not in ('win', 'intro_sea'):
        P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{room}.webp'))
    print(f'{room}: {grid[0]:.3f}-pixel grid -> backgrounds/{room}.webp')
    if room == 'win':
        # The finale's room (view `sunset`): the win picture without the Corbetts' launch on the horizon, so the
        # launch can come alongside as a sprite (sully_boat, move_object) instead of being said over a speck. Each row
        # of its box runs from the colour just left of it to the colour just right of it (the sky's glow falls off
        # from the sun), with the grain of the clear sky and sea just right of it on top, the sun's path untouched.
        import numpy as np
        x0, x1, _ = SETTLE['win']
        a, b = x0 - 4, x1 + 4
        sun = low.copy()
        f = low.astype(float)
        for r in range(56, 94):
            left, right = f[r, a - 4:a].mean(0), f[r, b:b + 4].mean(0)
            grain = f[r, a + 44:b + 44] - f[r, a + 44:b + 44].mean(0)
            t = np.linspace(0, 1, b - a)[:, None]
            sun[r, a:b] = np.clip(left * (1 - t) + right * t + grain, 0, 255).round().astype(low.dtype)
        P.save(sun, os.path.join(SCN, 'backgrounds/source/sunset_low.png'))
        P.save(P.upscale(sun, 4), os.path.join(SCN, 'backgrounds/sunset.webp'))
        print('sunset: the win picture without the far launch -> backgrounds/sunset.webp')
