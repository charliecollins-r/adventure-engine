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

Six rooms carry an edit (advkit.edits, merged into Gemini's raw picture before the grid is read; only the masked area
and what clearly changed beside it are taken, every other pixel is the original's):

    canopy   backgrounds/edit_raw/canopy_smoke_mask.png (the camp smoke painted magenta) and canopy_smoke_edit.png
             (prompts/canopy_smoke_edit.txt): the first painting drew Tito's smoke as a thin blue zigzag (panel round 2,
             Art and Sound, AI Skeptic); the edit is a pale grey column widening as it climbs.
    pool, ruin, aguada, chicle, swath   backgrounds/edit_raw/<room>_corners_mask.png and <room>_corners_edit.png
             (prompts/<room>_corners_edit.txt): panel round 8 found every room framed by the crash room's heliconia,
             orange flowers and glossy leaves; each side view's bottom corners get their own foreground (mossy
             boulders and ferns, ruin blocks and roots, reeds and a log, philodendron and bromeliads, crash debris).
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

# room -> (mask, edit, box (x0, y0, x1, y1) on the raw picture where the edit may reach past the mask)
EDITS = {'canopy': ('backgrounds/edit_raw/canopy_smoke_mask.png', 'backgrounds/edit_raw/canopy_smoke_edit.png',
                    (960, 0, 1240, 420)),
         # panel round 8: every room wore the crash room's frame (red heliconia low left, orange flowers and glossy
         # leaves low right); each side view's two bottom corners are repainted with its own foreground, the mask
         # alone taken (Gemini also redrew things outside it)
         **{room: (f'backgrounds/edit_raw/{room}_corners_mask.png', f'backgrounds/edit_raw/{room}_corners_edit.png', None)
            for room in ('pool', 'ruin', 'aguada', 'chicle', 'swath')}}


def raw_picture(room):
    path = os.path.join(SCN, f'backgrounds/raw/{room}.png')
    if room not in EDITS:
        return P.load(path)
    mask, edit, box = (os.path.join(SCN, x) if isinstance(x, str) else x for x in EDITS[room])
    orig = cv2.imread(path, cv2.IMREAD_COLOR)
    ed = cv2.imread(edit, cv2.IMREAD_COLOR)
    region = E.region_from_mask(cv2.imread(mask, cv2.IMREAD_COLOR), orig.shape)
    if box:
        region = np.maximum(region, E.changed_near(orig, ed, box, threshold=60, close_px=9, grow_px=5))
    out, info = E.merge(orig, ed, region, feather=1.5, grow=3)
    print(f'{room}: edit merged ({info["inliers"]} inliers, residual {info["resid"]:.1f})')
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        merged = os.path.join(tmp, f'{room}_merged.png')
        cv2.imwrite(merged, out)
        return P.load(merged)


GAME = (480, 270)
ROOMS = ['crash', 'creek', 'falls', 'fig', 'canopy', 'trail', 'ridge', 'cave', 'river', 'win', 'valley',
         'pool', 'ruin', 'aguada', 'chicle', 'swath',          # the five side views (Dec 18 2026)
         'strip',                                                # the opening's first scene: Flores at dawn (Dec 19 2026)
         'mountains',                                            # the opening's second: over the Maya Mountains (Dec 19 2026)
         'aguada_hill']                                          # the terrace across the reservoir (the optional crossing)
for room in ROOMS:
    raw = raw_picture(room)
    grid = P.grid_of(raw)
    low = P.fit(P.sample(raw, *grid), GAME)
    P.save(low, os.path.join(SCN, f'backgrounds/source/{room}_low.png'))
    P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{room}.webp'))
    print(f'{room}: {grid[0]:.3f}-pixel grid -> backgrounds/{room}.webp')
