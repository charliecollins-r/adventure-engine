#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the four rooms' paintings and the win card, from Gemini's raw pictures to the game's
480x270 grid (the house style, docs/ART_GUIDE.md → The House Style).

    backgrounds/raw/room_480.png     the keeper's room, the game's anchor room, drawn from text with only a pixel-size
                                     reference (scripts/prompts/room_480.txt; Blackmarsh's 480x270 cell attached)
    backgrounds/raw/lamp_room.png    the lantern room at the top of the tower (scripts/prompts/lamp_room.txt, the anchor
                                     attached, so it lands on the same 2.865-pixel grid)
    backgrounds/raw/watch_room.png   the watch room, the landing halfway up the tower (scripts/prompts/watch_room.txt,
                                     the anchor attached)
    backgrounds/raw/gallery.png      the gallery, the iron walkway round the lantern outside (scripts/prompts/gallery.txt,
                                     the anchor and the ending's raw attached)
    backgrounds/raw/ending_480.png   the win card: the tower lit, its beam on the schooner (scripts/prompts/ending_480.txt)

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged or resampled), fitted to
480x270 and drawn back 4x with hard pixels (1920x1080). In code, on the game grid:
  - Haskell's notice gets its print (no letters: a heading bar, broken lines of print, a signature, a red seal);
  - the oil butt's head gets its Regulation Fifteen stencil (REG over 15, worn cream paint);
  - the lamp room's burner: Gemini lit a little flame on it though the lamp is out; it becomes the charred stub of
    wick the lines describe (the flame's pixels take the glass behind them from the same row);
  - the win card's schooner is turned to sail away from the tower (her pixels mirrored on her own centre; the hole she
    leaves filled with advkit.edits.patch_fill from the sky and sea at the same height, the beam carried on in its own
    pixels to her turned sails, her foam mirrored pixel by pixel), checked with advkit.edits.seam_report.
Writes backgrounds/room.webp, lamp_room.webp, watch_room.webp, gallery.webp, ending.webp and the game pixels the other
art scripts read: backgrounds/source/{room,lamp,watch_room,gallery,ending}_low.png, and backgrounds/source/ending_holes.npy
(the card's filled pixels, for make.py check's seam check).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit."""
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
import cv2
from scipy import ndimage
from advkit import pixgrid as P, edits

GAME = (480, 270)
UP = 4
ANCHOR = os.path.join(SCN, 'backgrounds/raw/room_480.png')

def read(name):
    raw = P.load(os.path.join(SCN, f'backgrounds/raw/{name}.png'))
    same = P.same_grid(raw, P.load(ANCHOR))
    assert same[0], f'{name} is not on the anchor room\'s grid: re-prompt it, never resample ({same})'
    return P.fit(P.sample(raw, *P.grid_of(raw)), GAME).astype(np.uint8)

def save(low, name):
    P.save(low, os.path.join(SCN, f'backgrounds/source/{name}_low.png'))
    P.save(P.upscale(low, UP), os.path.join(SCN, f'backgrounds/{"lamp_room" if name == "lamp" else name}.webp'))

def stamp(img, rows, x0, y0, colours):
    for dy, row in enumerate(rows):
        for dx, ch in enumerate(row):
            if ch in colours:
                img[y0 + dy, x0 + dx] = colours[ch]

# ── the keeper's room ───────────────────────────────────────────────────────────────────────────────────────────
room = read('room_480')
# Haskell's notice (the sheet is x 278-303, y 102-133): print laid game pixel by game pixel, no letters
INK, PRINT, SEAL, SEAL_DARK = (44, 36, 48), (112, 104, 110), (164, 34, 34), (104, 20, 24)
room[106:108, 283:299] = INK                                            # NOTICE, as a bar
for y, runs in ((111, [(282, 290), (291, 299)]), (114, [(282, 286), (287, 296), (297, 300)]),
                (117, [(282, 293), (294, 299)]), (120, [(282, 285), (286, 297)]),
                (123, [(282, 291), (292, 300)]), (126, [(282, 288)])):
    for a, b in runs:
        room[y, a:b] = PRINT                                            # lines of print, broken into words
room[129, 283:290:2] = INK; room[128, 284:291:2] = INK                  # the signature: E. Haskell
room[127:131, 296:300] = SEAL; room[128:130, 297:299] = SEAL_DARK       # the Board's seal
# Regulation Fifteen on the butt's head, stencilled in its widest part, clear of the inner rim (owner, Dec 21 2026:
# it was "bleeding over the lip outline": the head's rim runs along y 173-175 and the oval is narrow there). The head
# is x 350-366 inside its rim from y 181 down; REG on rows 181-185, 15 on 187-191, a G with a spur and a flat-topped
# 5 so neither reads as O or S
STENCIL = ['###.###..###',
           '#.#.#...#...',
           '##..##..#.##',
           '#.#.#...#..#',
           '#.#.###..###',
           '............',
           '...#..###...',
           '..##..#.....',
           '...#..###...',
           '...#....#...',
           '..###.##....']
stamp(room, STENCIL, 351, 181, {'#': (164, 146, 110)})
save(room, 'room')
print('wrote backgrounds/room.webp (1920x1080, 480x270 game pixels)')

# ── the lantern room ────────────────────────────────────────────────────────────────────────────────────────────
lamp = read('lamp_room')
BURNER = (230, 110, 250, 128)                                           # x0, y0, x1, y1 round the painted flame
x0, y0, x1, y1 = BURNER
c = lamp[y0:y1, x0:x1].astype(int)
warm = ((c[..., 0] > c[..., 2] + 8) & (c[..., 0] > 80)) | (c.mean(2) > 150)
warm[14:] = False                                                         # the brass below the burner's mouth stays
for y, x in zip(*np.nonzero(warm)):
    lamp[y0 + y, x0 + x] = lamp[y0 + y, x0 - 6]                         # the glass behind it, from the same row
# the burnt stub: a black crust of wick standing a pixel or two out of the burner's mouth
stamp(lamp, ['.kk.', 'kckk', 'kkck'], 237, 119, {'k': (22, 18, 24), 'c': (58, 48, 44)})
save(lamp, 'lamp')
print('wrote backgrounds/lamp_room.webp')

# ── the watch room: a low bookcase under the window ──────────────────────────────────────────────────────────────
# The owner, Dec 21 2026: a plank shelf drawn in code floated flat on the curved wall at knee height ("doesn't make
# any sense"). One masked edit (scripts/prompts/watch_bookcase_edit.txt, backgrounds/edits/watch_bookcase_mask.png)
# drew a waist-high oak bookcase standing on the boards under the window, lit like the room, with the Board's green
# Instructions at the right end of its upper shelf. Gemini drew it wider than the mask, out across the weight tube, so
# it is merged in whole game pixels from three runs of its columns, end to end: the left side and the first books,
# the flat stack on the lower shelf, and the right end with the green book and the right side board. The case ends at
# x 213, clear of the tube (x 218-238, build_clockwork.py); the desk's back leg (x 108-116) stays in front of it.
watch = read('watch_room')
edit = P.load(os.path.join(SCN, 'backgrounds/edits/watch_bookcase_edit.png'))
assert P.same_grid(edit, P.load(ANCHOR))[0], 'the bookcase edit is off the anchor grid'
edit = P.fit(P.sample(edit, *P.grid_of(edit)), GAME).astype(np.uint8)
CASE_RUNS, CASE_X, CASE_ROWS = ((117, 166), (177, 198), (212, 238)), 117, (150, 209)
case = np.concatenate([edit[:, a:b] for a, b in CASE_RUNS], 1)
watch[CASE_ROWS[0]:CASE_ROWS[1], CASE_X:CASE_X + case.shape[1]] = case[CASE_ROWS[0]:CASE_ROWS[1]]
save(watch, 'watch_room')

# ── the gallery: as drawn ─────────────────────────────────────────────────────────────────────────────────────────
for name in ('gallery',):
    save(read(name), name)
print('wrote backgrounds/watch_room.webp, backgrounds/gallery.webp')

# ── the win card: the schooner turned to sail away ──────────────────────────────────────────────────────────────
end = read('ending_480')
SHIP = [(300, 176), (330, 104), (356, 72), (364, 60), (402, 54), (424, 54), (438, 60), (438, 172), (432, 176),
        (424, 186), (420, 200), (410, 212), (330, 212), (310, 196)]       # x, y game px round her, sails and hull
WAKE = (290, 196, 440, 222)                                              # the foam under her
DROP = 5                                                                 # she sits this many rows lower, in the sea
WATERLINE = 202 + DROP                                                   # a third of the way up her hull

def ship_mask(img):
    poly = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(poly, [np.array(SHIP, np.int32)], 1)
    rgb = img.astype(int)
    lum = rgb.mean(2)
    m = poly.astype(bool) & ((lum < 60) | (rgb[..., 0] - rgb[..., 2] > 40))
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=1)) & poly.astype(bool)
    m &= ~((rgb[..., 2] - rgb[..., 0] > 25) & (lum > 45) & (lum < 120))   # the sky between her sails stays sky
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))                 # only her: the dark cloud strokes the outline
    return lab == 1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1))))   # caught would turn with her (as build_intro.py)

BEAM = ((150, 45, 0.31), (150, 66, 0.521))                               # the raw's beam edges, measured: x, y, slope

def turn_ship(img):
    """The card's schooner mirrored on her own centre and set DROP rows lower. Where she was and is no longer is
    filled with advkit.edits.patch_fill (whole pixels from clear sky and sea at the same height, border first) except
    inside the beam, which runs on to her sails in its own pixels from the same row; her old foam is filled as sea and
    the mirrored foam laid back in, pixel by pixel (round 11: a ±40-pixel row copy left blocks in the sky, the beam
    stopped on a vertical line where her jib had been, and the wake mirrored as a block showed its rectangle).
    Returns the picture and the filled pixels, for advkit.edits.seam_report."""
    m = ship_mask(img)
    ys, xs = np.nonzero(m)
    cx2 = xs.min() + xs.max()
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    rgb = img.astype(int)
    lum = rgb.mean(2)
    warm = rgb[..., 0] - rgb[..., 2] > 20                                # the beam and her gold sails are not sky
    placed = np.zeros_like(m)
    placed[ys + DROP, cx2 - xs] = True
    hole = ndimage.binary_dilation(m, iterations=2)
    # a stray pixel of her old rigging the mask let go (a diagonal step off her largest piece) is hole too, else it
    # stays in the sky as a dark speck beside her turned topmast (round 12)
    poly = np.zeros_like(m, np.uint8)
    cv2.fillPoly(poly, [np.array(SHIP, np.int32)], 1)
    for _ in range(3):
        hole |= ndimage.binary_dilation(hole) & (lum < 45) & poly.astype(bool) & (yy < 170)
    a, b, c_, d = WAKE
    wake = np.zeros_like(m)
    wake[b:d, a:c_] = True
    foam = wake & (lum > 140)                                            # her old foam, filled as open sea
    foam_new = np.zeros_like(m)
    foam_new[b:d, a:c_] = foam[b:d, a:c_][:, ::-1]                       # and laid back in, mirrored with her
    filled = (hole | ndimage.binary_dilation(foam, iterations=1)) & ~placed
    cone = (yy >= BEAM[0][1] + (xx - BEAM[0][0]) * BEAM[0][2]) & (yy <= BEAM[1][1] + (xx - BEAM[1][0]) * BEAM[1][2])
    out = img.copy()
    # the beam: each of its hole pixels short of her turned sails takes the beam's own pixel from the same row, the
    # nearest one left of the hole with the same dither phase, so it runs on to her sails with no seam
    first = np.where(placed.any(1), np.argmax(placed, 1), -1)            # her first pixel on each row, turned
    beam_fill = filled & cone & (xx > 200) & (yy < 190) & (xx < first[:, None])   # it stops on her sails
    for y, x in zip(*np.nonzero(beam_fill)):
        for sx in range(x - 2, 150, -2):
            if not hole[y, sx] and warm[y, sx] and cone[y, sx]:
                out[y, x] = img[y, sx]
                break
    rest = filled & ~beam_fill
    source = np.zeros_like(m)
    source[:, 200:] = True
    source &= ~warm & ~hole & ~placed & ~wake & ~cone
    source &= ~ndimage.binary_dilation(cone, iterations=3)
    # the lavender cloud rims of the sky left of her: the sky round her is navy with dark strokes, and a lit rim copied
    # in floats there as a purple speck (round 12)
    source &= ~((lum > 100) & (yy < 170))
    # where she is laid back in is filled too, then drawn over: those pixels still hold the old picture (her old
    # rigging, where the two overlap), and a patch matched against them carries the old ship on into the sky as a
    # dark scrap (round 12: by the turned main topmast)
    out = edits.patch_fill(out, rest | placed, source | (wake & ~foam & ~hole & ~placed), half=3, row_window=6,
                           same_row=lambda y: 176 <= y <= 206)
    out[ys + DROP, cx2 - xs] = img[ys, xs]
    fy, fx = np.nonzero(foam_new & ~placed)
    out[fy, fx] = img[fy, a + c_ - 1 - fx]                               # the foam pixel mirrored in the wake box
    # her hull in the water (owner, Dec 17 2026: the raw drew her sitting on it, her waterline on the sea's very edge):
    # she is set DROP rows lower, so the sea shows behind her hull, and below her waterline, a third of the way up her
    # hull, with a row of swell either way, every pixel of her is the sea beside her, whole pixels from the same row
    wave = np.round(np.sin(np.arange(img.shape[1]) * 0.55) * 0.75).astype(int)
    for y, x in zip(*np.nonzero(placed)):
        if y < WATERLINE + wave[x]:
            continue
        for dx in (40, -40, 56, -56, 72, -72, 90, -90, 110, -110):
            sx = x + dx
            if 0 <= sx < img.shape[1] and not hole[y, sx] and not placed[y, sx] and not warm[y, sx]:
                out[y, x] = img[y, sx]
                break
    return out, rest & ~placed, beam_fill | placed

ending, ending_filled, ending_kept = turn_ship(end)
# the sky and sea filled where she was, read against the picture round it (her and the beam carried on in its own
# pixels left out: her rigging is no sky, and the beam is meant to be smooth)
ending_ignore = ndimage.binary_dilation(ending_kept, iterations=2)
_bad = edits.seam_report(ending, ending_filled, ignore=ending_ignore)
if _bad:
    sys.exit(f'build_room.py: the win card\'s fill shows a seam, a box or residue: {_bad}')
save(ending, 'ending')
# the filled pixels and the ones the check leaves out, for make.py check to run it again on the shipped card
np.save(os.path.join(SCN, 'backgrounds/source/ending_holes.npy'), np.stack([ending_filled, ending_ignore]))
print('wrote backgrounds/ending.webp, the schooner turned to sail away')
