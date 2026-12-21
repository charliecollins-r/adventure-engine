#!/usr/bin/env python3
"""The Wreck of the Marguerite: the nineteen rooms, the opening's sea and the win card, from Gemini's raw pictures to the
game's 480x270 grid.

    backgrounds/edit_raw/staircase_porthole.png   the stair hall repainted inside a magenta mask
                                 (backgrounds/edit_masks/, scripts/prompts/edit_staircase_porthole.txt): the glass dome
                                 gone, one open porthole in the back wall onto the lit sea she came in from (the owner,
                                 Dec 19 2026). Only the masked cells, the porthole's whole rim and the cells its light
                                 changed are taken from it, cell for cell on the room's own grid; the rest is the room's.
    backgrounds/edit_raw/stokehold_own.png   the stokehold repainted inside a magenta mask
                                 (backgrounds/edit_masks/stokehold_own.png, scripts/prompts/edit_stokehold_own.txt,
                                 round 8): a bulkhead doorway for the porthole, a coal chute for the grating
    backgrounds/raw/<room>.png   each room as Gemini drew it (the stokehold, Dec 20 2026, with boiler.png attached instead) (scripts/prompts/<room>.txt). bow.png was drawn first, from
                                 text alone with Blackmarsh's cell (ref_grid_480_blackmarsh.png, a true 480x270 grid)
                                 attached for its pixel size only; every other picture was drawn with bow.png attached
                                 (the win card with launch.png). Gemini 3.1 Flash returns 1376x768: a 2.865-pixel grid.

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
EDITS = {'staircase': [('backgrounds/edit_raw/staircase_porthole.png', 'backgrounds/edit_masks/staircase_porthole.png',
                        [(130, 87, 206, 175)], (0, 0, 380, 240)),
                       # the grand stair (the owner, Dec 21 2026: a carpeted gallery up by the ceiling with no stairs to
                       # it read as stairs stuck on the ceiling): the lower flight rises from the middle of the hall to
                       # a landing at the right, and the upper flight above the landing has come down in the sinking,
                       # a broken end, loose treads and the gilt rail hanging by a bracket, so the shaft is the way up.
                       # Gemini drew the lower flight in the middle rather than in the masked strip at the right; it
                       # reads plainly, so every cell the edit changed in the middle box is taken too
                       ('backgrounds/edit_raw/staircase_stair.png', 'backgrounds/edit_masks/staircase_stair.png',
                        [], (190, 92, 292, 232))],
         # the boiler room (owner, Dec 19 2026: "I can barely figure out how to get up there"): an iron rung ladder
         # between the boilers, up through the silver surface to a flat catwalk ledge in the trapped air; the ledge
         # runs on past the mask's right edge and the ladder's foot below it, so every cell the edit changed inside
         # the last box is taken too
         'boiler': [('backgrounds/edit_raw/boiler_ledge.png', 'backgrounds/edit_masks/boiler_ledge.png',
                     [], (176, 84, 462, 228)),
                    # the upright pass (Dec 21 2026): a wreck 21 years down has no electric light, so the wall lamp
                    # is dead, dark glass, and the warm cone it threw across the boiler is gone
                    ('backgrounds/edit_raw/boiler_lamp.png', 'backgrounds/edit_masks/boiler_lamp.png', [])],
         # the stokehold (round 8: it kept the boiler room's porthole and grating, and read as that room re-dressed):
         # the porthole is a square bulkhead doorway back to the boiler room, its door swung open against the wall,
         # and the grating a coal chute down from the deck above to the bunkers. The open door and the chute's top
         # run past the mask, so every cell the edit changed inside those two boxes is taken too
         'stokehold': [('backgrounds/edit_raw/stokehold_own.png', 'backgrounds/edit_masks/stokehold_own.png',
                        [], [(10, 60, 116, 230), (215, 8, 300, 130)]),
                       ('backgrounds/edit_raw/stokehold_lamp.png', 'backgrounds/edit_masks/stokehold_lamp.png', [])],
         'engine': ('backgrounds/edit_raw/engine_lamp.png', 'backgrounds/edit_masks/engine_lamp.png', []),
         # the interiors are wholly under the sea (only the boiler room's air pocket is dry): the ballroom's ceiling
         # was a sunlit water surface and the back of its floor a pool, the music salon had ripples along its top and
         # the bridge a puddle; now a coffered ceiling and the marble floor, a panelled ceiling, and deck planks
         'ballroom': ('backgrounds/edit_raw/ballroom_dry.png', 'backgrounds/edit_masks/ballroom_dry.png', [],
                      [(88, 0, 480, 50), (100, 178, 480, 226)]),
         'music': ('backgrounds/edit_raw/music_dry.png', 'backgrounds/edit_masks/music_dry.png', []),
         'bridge': ('backgrounds/edit_raw/bridge_dry.png', 'backgrounds/edit_masks/bridge_dry.png', [],
                    (56, 172, 440, 218)),       # and the puddle's last glints round the coral the mask left out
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
         # the promenade: the teak deck stopped at both sides with open water past it, like a shed on the sand. It
         # sits in her iron now: black riveted plating with a brass port either side, a white frame edge where iron
         # meets teak, and the deck's white girder along the foot of the planks (the second edit; the first only ran
         # the planks off both edges, and the hull's framing was too quiet)
         'promenade': [('backgrounds/edit_raw/promenade_hull.png', 'backgrounds/edit_masks/promenade_hull.png',
                        [], [(0, 0, 76, 212), (392, 0, 480, 206), (60, 190, 392, 212)]),
                       # and (the third edit) her iron to every edge: the hull drawn in the second still had rounded
                       # top corners with a sliver of open water above and beside them, so it read as a box on the
                       # sand. Every water cell above the sand, and the old rim round it, is her plating now, running
                       # out of the top and both sides of the picture (edit_promenade_frame.txt; the mask was drawn on
                       # the room as merged, refs/promenade_current.png)
                       ('backgrounds/edit_raw/promenade_frame.png', 'backgrounds/edit_masks/promenade_frame.png', []),
                       # and (the upright pass, Dec 21 2026, the owner: "isn't this the side of the ship?") the teak
                       # deck standing up like a wall, the chairs hanging on it and the overhang are her hull side: the
                       # funnel screen's plating, white rail band and row of ports; the open porthole, the davit and
                       # the tear kept. The room before this edit is saved (source/promenade_net_low.png): the net is
                       # cut from it (build_overlays.py)
                       ('backgrounds/edit_raw/promenade_side.png', 'backgrounds/edit_masks/promenade_side.png', [])],
         # the funnel: the hull behind it was blue-grey, another ship's; it is the bow's black riveted plating with
         # rust streaks, a white rail band and brass ports
         'funnel': [('backgrounds/edit_raw/funnel_one_ship.png', 'backgrounds/edit_masks/funnel_one_ship.png',
                     [], None),
                    # and her hull no longer ends: it had a rounded end at the left with open water past it, a small
                    # ship's stern in the middle of the liner (the promenade is that way). Rail, ports and seams run
                    # on to the left edge (edit_funnel_frame.txt); every cell the edit changed in the top-left box is
                    # taken too, so the old end's outline and its rail stub go
                    ('backgrounds/edit_raw/funnel_frame.png', 'backgrounds/edit_masks/funnel_frame.png',
                     [], (0, 0, 132, 172))]}
# the stair hall (owner, Dec 19 2026: two portholes where neither made sense): one open porthole set in the back wall, the
# dome gone. Its light falls across the panelling and the carpet outside the mask, so inside the last box (game pixels)
# every cell the edit changed by more than CHANGED is taken too; cells it only re-rendered stay the room's.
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


for room in ROOMS:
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
            if e[0].endswith('promenade_side.png'):
                P.save(low, os.path.join(SCN, 'backgrounds/source/promenade_net_low.png'))
            low = merge_edit(low, grid, *e)
        if room == 'descent':
            low = reef_sand(before, low)
    P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_low.png'))
    if room != 'win':       # the win picture itself is only a source now: the game shows sunset.webp and win_card.webp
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
