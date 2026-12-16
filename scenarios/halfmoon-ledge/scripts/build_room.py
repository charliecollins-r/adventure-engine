#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the room's painting, from Gemini's raw picture to the game's 320x180 grid.

    backgrounds/raw/room_b.png              the room as Gemini drew it (scripts/prompts/room_320.txt; room_a.png was
                                             the first try, on a finer 480x270 grid, kept as the reference it redrew)
    backgrounds/edits/window_sky_edit.png   a mask edit of it (scripts/prompts/window_sky_edit.txt): the window's sky
                                             without the frozen lightning bolt (the storm flashes are view.particles)
    backgrounds/edits/window_sky_mask.png   the magenta mask that edit was asked for

Writes backgrounds/room.webp: the raw room with ONLY the masked sky merged in (advkit.edits.merge), read on its own
pixel grid one value per cell (advkit.pixgrid; never averaged), fitted to 320x180 and drawn back 6x with hard pixels.
Haskell's notice is printed onto the sheet in code (no letters). Also backgrounds/source/room_low.png (the 320x180 game pixels) for the other art scripts to read.

    backgrounds/raw/ending_b.png            the win card's picture (scripts/prompts/ending_b.txt, the room attached as
                                             its style reference): a tall granite tower lit and the beam on the
                                             schooner's sails; the ship alone is turned in code to sail away (ending.png was the first try:
                                             a short white pier light, the ship heading for the rocks)

Writes backgrounds/ending.webp the same way, on its own grid.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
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
from advkit import pixgrid as P, edits

GAME = (320, 180)
raw = P.load(os.path.join(SCN, 'backgrounds/raw/room_b.png'))
edit = P.load(os.path.join(SCN, 'backgrounds/edits/window_sky_edit.png'))
mask = P.load(os.path.join(SCN, 'backgrounds/edits/window_sky_mask.png'))
region = edits.region_from_mask(mask, raw.shape)
merged, info = edits.merge(raw, edit, region, grow=2, feather=0.0)
print(f"window sky merged: {info['inliers']} inliers, residual {info['resid']:.1f}")
grid = P.grid_of(raw)                                  # the room's own grid, measured on the unedited picture
low = P.fit(P.sample(merged, *grid), GAME)

# Haskell's notice: the room prompt asked for a blank sheet, and a blank sheet read as a missing picture. It is printed
# here on the room's own grid, game pixel by game pixel, with no letters (nothing to read as nonsense text): a heavy
# heading bar, broken lines of grey print, a scrawled signature and the Board's red seal. The sheet is x 185-198,
# y 77-95, its two nails at the top.
INK, PRINT, SEAL, SEAL_DARK = (44, 36, 48), (104, 100, 110), (164, 34, 34), (104, 20, 24)
def notice(img):
    img = img.copy()
    img[80:82, 187:197] = INK                                           # NOTICE, as a bar
    for y, runs in ((84, [(186, 191), (192, 197)]), (86, [(186, 189), (190, 196)]), (88, [(186, 193), (194, 197)]),
                    (90, [(186, 188), (189, 195)])):
        for x0, x1 in runs:
            img[y, x0:x1] = PRINT                                       # lines of print, broken into words
    img[93, 187:191:2] = INK; img[92, 188:192:2] = INK                  # the signature: E. Haskell
    img[92:94, 195:197] = SEAL; img[93, 196] = SEAL_DARK                # the seal
    return img
low = notice(low)

# Regulation Fifteen, stenciled on the oil butt's head above the tap (the lines say it is): REG over 15, in a worn
# cream paint laid pixel by pixel on the room's grid (no letters for Gemini to garble; at five pixels a flame symbol
# reads as a blot, so it is the number alone), a little broken like a real stencil: three pixels worn to the wood.
PAINT, WORN = (150, 134, 104), (108, 94, 74)
STENCIL = ['##..###..##',
           '#.#.#...#..',
           '##..##..#.#',
           '#.#.#...#.#',
           '#.#.###..##',
           '...........',
           '...#..###..',
           '..##..#....',
           '...#..##...',
           '...#....#..',
           '..###.##...']
WORN_AT = {(4, 0), (0, 4), (7, 6)}
def stencil(img, x0=232, y0=123):
    img = img.copy()
    for dy, row in enumerate(STENCIL):
        for dx, ch in enumerate(row):
            if ch == '#':
                img[y0 + dy, x0 + dx] = WORN if (dx, dy) in WORN_AT else PAINT
    return img
low = stencil(low)
P.save(low, os.path.join(SCN, 'backgrounds/source/room_low.png'))
P.save(P.upscale(low, 6), os.path.join(SCN, 'backgrounds/room.webp'))
print(f'wrote backgrounds/room.webp ({GAME[0] * 6}x{GAME[1] * 6}) from a {grid[0]:.3f}-pixel grid')

# ending_b.png (scripts/prompts/ending_b.txt): asked for a schooner sailing away to the right, Gemini drew a tall granite
# tower and the beam on her sails, but her bow points left, at the tower, and her wake trails behind. Only the ship
# is turned, on the game grid: her pixels (dark outline and rigging, gold sails, brown hull) are cut from the sky and
# beam around them, the hole is filled from its edges (cv2.inpaint, one value per game pixel, so the fill stays on the
# grid), and she is drawn back mirrored on her own centre, with the strip of wake under her; now she sails out to the
# right, stern to the rocks. No resampling: every pixel moved is a whole game pixel.
import cv2
from scipy import ndimage
SHIP = [(242, 40), (264, 39), (266, 42), (262, 66), (276, 68), (281, 110), (276, 116), (276, 122), (272, 131),
        (258, 134), (230, 131), (222, 124), (212, 111), (220, 102), (225, 90), (230, 75), (238, 68)]   # x, y game px
WAKE = (210, 128, 300, 148)        # x0, y0, x1, y1: the foam under her and trailing off

def turn_ship(low):
    low = low.astype(np.uint8).copy()
    poly = np.zeros(low.shape[:2], np.uint8)
    cv2.fillPoly(poly, [np.array(SHIP, np.int32)], 1)
    rgb = low.astype(int)
    lum = rgb.mean(2)
    ship = poly.astype(bool) & ((lum < 50) | (rgb[..., 0] - rgb[..., 2] > 55))
    ship = ndimage.binary_fill_holes(ndimage.binary_closing(ship, iterations=1)) & poly.astype(bool)
    ys, xs = np.nonzero(ship)
    cx2 = xs.min() + xs.max()                                     # mirror x -> cx2 - x
    hole = ndimage.binary_dilation(ship, iterations=1)
    out = cv2.inpaint(low, hole.astype(np.uint8), 3, cv2.INPAINT_TELEA)
    x0, y0, x1, y1 = WAKE
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1][:, ::-1]                # the wake trails the other way
    out[ys, cx2 - xs] = low[ys, xs]
    return out

end_raw = P.load(os.path.join(SCN, 'backgrounds/raw/ending_b.png'))
eg = P.grid_of(end_raw)
end_low = turn_ship(P.fit(P.sample(end_raw, *eg), GAME))
P.save(P.upscale(end_low, 6), os.path.join(SCN, 'backgrounds/ending.webp'))
print(f'wrote backgrounds/ending.webp from a {eg[0]:.3f}-pixel grid, the schooner turned to sail away')
