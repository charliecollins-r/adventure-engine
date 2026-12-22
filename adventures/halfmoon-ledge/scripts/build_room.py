#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: the four rooms' paintings and the win card, from Gemini's raw pictures to the game's
480x270 grid (the house style, docs/ART_GUIDE.md → The House Style).

    backgrounds/raw/room_480.png     the keeper's room, the game's anchor room, drawn from text with only a pixel-size
                                     reference (scripts/prompts/room_480.txt; Blackmarsh's 480x270 cell attached)
    backgrounds/raw/lamp_room.png    the lantern room at the top of the tower (scripts/prompts/lamp_room.txt, the anchor
                                     attached, so it lands on the same 2.865-pixel grid)
    backgrounds/raw/watch_room.png   the watch room, the landing halfway up the tower: the first one (watch_room.txt,
                                     the anchor attached) redrawn whole with its bookcase rebuilt
                                     (scripts/prompts/watch_room_bookcase.txt, the built room and the anchor attached)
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
# The owner, Dec 21 2026: a plank shelf drawn in code floated flat on the curved wall ("doesn't make any sense"); a
# masked edit then drew a bookcase, spliced from three runs of its columns, whose foot stepped and floated (the owner,
# Dec 22 2026: "the bottom of it, it just doesn't look good"). The whole room was redrawn in one call with the built
# room attached (scripts/prompts/watch_room_bookcase.txt): everything else kept, read as drawn. Gemini's case was
# whole but drawn askew, and a harsh review at 300% still found it wrong: a pale blue top that read as the window
# running into it, plinth corners proud of one side and short of the other, shelves rising a pixel, a hairline
# shadow, a stack of books floating. A re-prompt couldn't be made (the picture budget's credits ran out), so the case
# is drawn here on the game grid, into the painting itself, in the room's own colours (its oak and spines read from
# Gemini's case, the outline the room's near-black): straight on, an oak top with a lit lip and a back edge on the
# wall, two sides to the floor, one level shelf, one kick board flush with both sides on one straight foot, the books
# standing on their boards with a flat stack in a gap and the green Instructions at the upper shelf's right end, and
# a two-row dithered contact shadow with a short wedge off its right end (the light from the upper left). It covers
# all of Gemini's case; the standing desk's top stays in front of its left end.
watch = read('watch_room')
watch = np.concatenate([watch[:1], watch[:-1]])        # drawn one cell higher than the first watch room: moved back
K = (10, 2, 2)                                                  # outline: the room's near-black
OAK = {'d2': (42, 26, 18), 'd': (54, 38, 28), 'm': (80, 54, 36), 'M': (96, 64, 42), 'l': (118, 82, 54),
       'h': (140, 100, 66)}
BACK, BACK_D = (34, 24, 22), (20, 12, 10)                       # the case's inside, and under each board
BOOKS = {'brown': ((51, 34, 27), (72, 50, 36), (38, 24, 18)), 'red': ((88, 34, 32), (118, 50, 44), (60, 22, 22)),
         'tan': ((104, 80, 54), (136, 108, 72), (78, 58, 40)), 'navy': ((38, 42, 64), (58, 64, 92), (26, 28, 44)),
         'green': ((46, 90, 44), (110, 138, 77), (26, 58, 28))}
GILT = (150, 120, 70)
CX0, CX1 = 114, 216                                             # its outer side outlines
TOP, FOOT = 149, 222                                            # the top board's back edge, the kick board's foot
SHELF, KICK = 183, 213                                          # the shelf board's top row, the kick board's top row
DESK_X = 119                                                    # left of this, down to row 166, the desk stays in front

def bookcase(img):
    a = img.copy()
    def put(x, y, c):
        if y <= 166 and x <= DESK_X:                            # the standing desk's top stays in front of the case
            return
        a[y, x] = c
    def hline(y, x0, x1, c):
        for x in range(x0, x1 + 1):
            put(x, y, c)
    # the top board: its back edge on the wall, the surface seen from a little above, a lit lip, its underside
    hline(TOP, CX0 - 1, CX1 + 1, K)
    for y, c in ((150, 'd'), (151, 'd'), (152, 'm'), (153, 'h'), (154, 'M')):
        hline(y, CX0 - 1, CX1 + 1, OAK[c])
        put(CX0 - 1, y, K); put(CX1 + 1, y, K)
    rng = np.random.default_rng(1891)                           # the grain, the same every build
    def grain(y0, y1, x0, x1, n, c, run=(2, 5)):
        for _ in range(n):
            y, x = int(rng.integers(y0, y1 + 1)), int(rng.integers(x0, x1))
            for xx in range(x, min(x1, x + int(rng.integers(*run)))):
                put(xx, y, c)
    grain(150, 152, CX0 + 1, CX1, 14, OAK['d2'])                # along the top
    grain(152, 152, CX0 + 1, CX1, 6, OAK['d'])
    for x in range(CX0 + 8, CX1 - 4, 17):                       # the faintest cool light from the window, its back edge
        put(x, 150, (74, 62, 64))
    hline(155, CX0 - 1, CX1 + 1, K)
    # the sides, top board to floor
    for y in range(156, FOOT):
        for x, c in ((CX0, K), (CX0 + 1, OAK['l']), (CX0 + 2, OAK['m']), (CX0 + 3, OAK['m']), (CX0 + 4, OAK['d']),
                     (CX0 + 5, K), (CX1 - 4, K), (CX1 - 3, OAK['M']), (CX1 - 2, OAK['m']), (CX1 - 1, OAK['d']),
                     (CX1, K)):
            put(x, y, c)
    for _ in range(9):                                          # their grain, down the boards
        for xx in (CX0 + 2, CX1 - 2):
            y = int(rng.integers(157, FOOT - 12))
            for yy in range(y, y + int(rng.integers(2, 6))):
                put(xx, yy, OAK['d'])
    IX0, IX1 = CX0 + 6, CX1 - 5                                 # the inside
    def compartment(y0, y1):
        for y in range(y0, y1 + 1):
            hline(y, IX0, IX1, BACK_D if y < y0 + 3 else BACK)
        for xx in (IX0 + 30, IX0 + 61):                         # the back's plank seams
            for y in range(y0 + 3, y1 + 1):
                put(xx, y, BACK_D)
    compartment(156, SHELF - 1)
    compartment(SHELF + 5, KICK - 1)
    # the shelf board, level end to end
    for i, c in enumerate((K, OAK['h'], OAK['m'], OAK['d'], K)):
        hline(SHELF + i, IX0, IX1, c)
    # the kick board: one board from side to side, flush with both, on one straight foot
    rows = [K, OAK['l']] + [OAK['m']] * 5 + [OAK['d'], OAK['d2'], K]
    for i, c in enumerate(rows):
        hline(KICK + i, CX0, CX1, c)
    grain(KICK + 2, KICK + 6, CX0 + 1, CX1, 16, OAK['d'], (2, 7))     # its grain
    put(CX0, KICK + 1, K); put(CX1, KICK + 1, K)

    def book(x, w, h, base, colour, bands=True):
        """A book standing on row `base`, x its left outline, w its width with both outlines."""
        mid, lit, dark = BOOKS[colour]
        top = base - h + 1
        for y in range(top, base + 1):
            put(x, y, K); put(x + w - 1, y, K)
            for xx in range(x + 1, x + w - 1):
                put(xx, y, lit if xx == x + 1 else dark if xx == x + w - 2 and w > 4 else mid)
        hline(top, x, x + w - 1, K)
        hline(top + 1, x + 1, x + w - 2, lit)
        if bands and h > 12:
            kind = int(rng.integers(0, 4))                      # no band, one, two, or a dark label
            gilt = GILT if colour != 'green' else (150, 150, 90)
            if kind in (1, 2):
                hline(top + 3 + int(rng.integers(0, 2)), x + 1, x + w - 2, gilt)
            if kind == 2:
                hline(base - 3 - int(rng.integers(0, 2)), x + 1, x + w - 2, gilt)
            if kind == 3 and w > 4:
                for yy in range(top + 4, top + 7):
                    hline(yy, x + 2, x + w - 3, dark)
    # the upper shelf: a run of books, a gap where a few were taken, three more, and the green Instructions at its end
    x = IX0
    for w, h, c in ((5, 22, 'brown'), (4, 20, 'navy'), (6, 24, 'red'), (4, 21, 'brown'), (5, 23, 'tan'),
                    (4, 19, 'brown'), (5, 22, 'red'), (4, 20, 'navy'), (5, 24, 'brown'), (4, 21, 'tan'),
                    (5, 22, 'brown'), (4, 20, 'red')):
        book(x, w, h, SHELF - 1, c); x += w - 1
    gap_end = x + 12
    # a small stack lying flat in the gap, on the shelf
    for i, (w, c) in enumerate(((12, 'brown'), (11, 'red'), (10, 'tan'))):
        y1 = SHELF - 1 - i * 3
        for y in range(y1 - 3, y1 + 1):
            hline(y, x + 1, x + w, K if y in (y1 - 3, y1) else BOOKS[c][0])
        put(x + 1, y1 - 1, K); put(x + 1, y1 - 2, K); put(x + w, y1 - 1, K); put(x + w, y1 - 2, K)
        hline(y1 - 2, x + 2, x + w - 1, BOOKS[c][1])
    x = gap_end
    run = [(4, 21, 'tan'), (5, 23, 'brown'), (4, 22, 'navy'), (5, 20, 'red'), (4, 23, 'brown'), (5, 21, 'tan'),
           (4, 22, 'brown'), (5, 24, 'navy')]
    while x < IX1 - 8 and run:
        w, h, c = run.pop(0)
        book(x, w, h, SHELF - 1, c); x += w - 1
    green = (x, IX1 + 1 - x)
    book(x, IX1 + 2 - x, 25, SHELF - 1, 'green')
    # the lower shelf: books on the kick board's top, a flat stack on its right with a dark line under it
    x = IX0
    for w, h, c in ((5, 22, 'tan'), (4, 21, 'brown'), (5, 23, 'brown'), (4, 20, 'red'), (5, 22, 'navy'),
                    (4, 21, 'brown'), (5, 23, 'tan'), (4, 19, 'brown')):
        book(x, w, h, KICK - 1, c); x += w - 1
    sx = x + 2
    for i, (w, c) in enumerate(((22, 'brown'), (20, 'navy'), (21, 'red'), (18, 'tan'))):
        y1 = KICK - 1 - i * 4
        for y in range(y1 - 4, y1 + 1):
            hline(y, sx + i % 2, sx + i % 2 + w, K if y in (y1 - 4, y1) else BOOKS[c][0])
        for y in range(y1 - 3, y1):
            put(sx + i % 2, y, K); put(sx + i % 2 + w, y, K)
        hline(y1 - 3, sx + i % 2 + 1, sx + i % 2 + w - 1, BOOKS[c][1])
        hline(y1 - 2, sx + i % 2 + w - 3, sx + i % 2 + w - 1, (196, 186, 160))   # the pages' edge at its end
    x = sx + 24
    run = [(5, 21, 'brown'), (4, 19, 'red'), (5, 22, 'tan'), (4, 20, 'brown'), (6, 23, 'navy'), (4, 18, 'brown'),
           (5, 22, 'red'), (4, 21, 'tan'), (5, 20, 'brown')]
    while run:
        w, h, c = run.pop(0)
        w = min(w, IX1 + 2 - x)
        if w < 3:
            break
        book(x, w, h, KICK - 1, c); x += w - 1
    # the contact shadow on the boards, light from the upper left: two dithered rows along its foot and a short
    # wedge off its right end
    f = a.astype(float)
    for xx in range(CX0, CX1 + 1):
        f[FOOT + 1, xx] *= 0.55
        f[FOOT + 2, xx] *= 0.7 if (xx + FOOT) % 2 else 0.85
    for i, xx in enumerate(range(CX1 + 1, CX1 + 5)):
        for yy in range(KICK + 4 + i * 2, FOOT + 3):
            f[yy, xx] *= 0.62 if (xx + yy) % 2 or i < 2 else 0.8
    return f.round().astype(np.uint8), green

watch, _ = bookcase(watch)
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
