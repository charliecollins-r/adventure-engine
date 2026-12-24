#!/usr/bin/env python3
"""The Wreck of the Marguerite: the close-ups, drawn here pixel by pixel (words a player must read are drawn in code,
never left to a picture model).

Each is a 480x270 picture on the game's grid: the room behind it (a crop of backgrounds/source/<room>_low.png, doubled
with hard pixels and dimmed), with the thing itself in front, its words set in advkit's pixel font (`advkit.pixfont`, whole game pixels),
then drawn 4x as closeups/<id>.webp. closeups/morse_ref.png is the Morse card alone (the hull's tapping puzzle's
reference); closeups/ledger_ref.png is the purser's note alone, shown above the safe's dials
once the page is in Ida's bag.

    closeup_bow_plate   the builder's plate: the Line, established 1888
    closeup_deck_plan   the deck plan in the stair hall: where everything is
    closeup_tag         the tag on the dictating machine: lent to Mr Marchand at 11.40 p.m.
    closeup_ledger      the purser's ledger: the safe's riddle
    closeup_morse       the wireless operator's Morse card
    closeup_spike       the message spike: the captain chasing the record
    closeup_log         the bridge log, with its page in another ink
    closeup_door_plate  the Master's door: No. 7
    closeup_photo       Odile at seven, in the door of cabin 14, with Pomme
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit import pixfont

os.chdir(SCN)
W, H = 480, 270
INK = (40, 30, 24)
PAPER = (226, 212, 178)
PAPER_D = (196, 178, 140)
BRASS = (196, 150, 60)
BRASS_L = (238, 200, 110)
BRASS_D = (110, 76, 30)
OUTLINE = (20, 22, 34)


def backdrop(room, box):
    """A crop (x0, y0 in game pixels, 240x135) of the room, doubled and dimmed: where the thing is."""
    src = Image.open(f'backgrounds/source/{room}_low.png').convert('RGB')
    x0, y0 = min(box[0], src.width - 240), min(box[1], src.height - 135)     # never past the room's edge (black)
    im = src.crop((x0, y0, x0 + 240, y0 + 135))
    im = im.resize((W, H), Image.NEAREST)
    return ImageEnhance.Brightness(im).enhance(0.45)


def text(d, xy, s, size=10, fill=INK, anchor='la'):
    """Words in advkit's pixel font, one font pixel per game pixel (two for a heading, six for the door's number):
    the round 13 panel read the old TrueType words as smooth type pasted on the pixel art."""
    scale = 1 if size <= 13 else 2 if size <= 24 else 6
    pixfont.draw(d, xy, s, fill=fill, scale=scale, anchor=anchor)


FLECKS = []          # (x, y, paper colour) of every foxing fleck, for save() to clear any that touch the words


def paper(d, box, colour=PAPER, edge=PAPER_D):
    x0, y0, x1, y1 = box
    d.rectangle((x0 + 3, y0 + 3, x1 + 3, y1 + 3), fill=(10, 14, 20))           # its shadow
    d.rectangle(box, fill=colour, outline=OUTLINE)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), outline=edge)
    # foxing: a few brown flecks, fixed so the picture never changes between builds
    rng = np.random.default_rng(x0 * 7 + y0)
    for _ in range((x1 - x0) * (y1 - y0) // 400):
        fx, fy = rng.integers(x0 + 3, x1 - 3), rng.integers(y0 + 3, y1 - 3)
        d.point((int(fx), int(fy)), fill=edge)
        FLECKS.append((int(fx), int(fy), colour))


def save(im, name):
    os.makedirs('closeups', exist_ok=True)
    im = im.convert('RGB')
    # round 14 (the polish lead: a stray light cell in BRIDGE's "R" and over its "I"): a foxing fleck beside a letter
    # reads as a letter's anti-aliased edge, so a fleck with ink in the 8 cells round it goes back to its paper
    px = im.load()
    for x, y, colour in FLECKS:
        # round 15 (the polish lead: CODE's "C" lost its left stroke): a fleck a letter was drawn over is ink now, and
        # stays ink
        if sum(px[x, y]) < 200:
            continue
        near = [px[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)
                and 0 <= x + dx < im.width and 0 <= y + dy < im.height]
        if any(sum(c) < 200 for c in near):
            px[x, y] = colour
    FLECKS.clear()
    im.resize((W * 4, H * 4), Image.NEAREST).save(f'closeups/{name}.webp', lossless=True)
    print(f'closeups/{name}.webp')


# ── the builder's plate on the bow ──────────────────────────────────────────────────────────────────────────────
im = backdrop('bow', (100, 90))
d = ImageDraw.Draw(im)
d.ellipse((92, 52, 392, 222), fill=(10, 14, 20))
d.ellipse((88, 48, 388, 218), fill=BRASS_D, outline=OUTLINE)
d.ellipse((94, 54, 382, 212), fill=BRASS, outline=BRASS_L)
d.ellipse((104, 64, 372, 202), outline=BRASS_D)
for cx, cy in ((112, 133), (364, 133), (238, 58), (238, 208)):
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=BRASS_L, outline=BRASS_D)
text(d, (238, 90), "THE BELLWEATHER LINE", 12, BRASS_D, 'mm')
text(d, (238, 110), "S.S. MARGUERITE", 18, OUTLINE, 'mm')
text(d, (238, 134), "BUILT BY HARLAND & SONS, BELFAST, 1897", 9, BRASS_D, 'mm')
text(d, (238, 156), "THE LINE ESTABLISHED 1888", 13, OUTLINE, 'mm')
text(d, (238, 176), "SAINT ILSE · PORT ROYAL · BARBADOS", 9, BRASS_D, 'mm')
save(im, 'closeup_bow_plate')

# ── the deck plan in the stair hall ─────────────────────────────────────────────────────────────────────────────
im = backdrop('staircase', (250, 95))
d = ImageDraw.Draw(im)
d.rectangle((38, 22, 448, 252), fill=(10, 14, 20))
d.rectangle((34, 18, 444, 248), fill=BRASS_D, outline=OUTLINE)                 # the gilt frame
paper(d, (42, 26, 436, 240), (214, 204, 176), (178, 166, 136))
text(d, (239, 40), "S.S. MARGUERITE  ·  PLAN OF DECKS", 12, INK, 'mm')
# the hull in elevation: bow to the left
hull = [(70, 120), (420, 120), (412, 212), (96, 212), (62, 150)]
d.polygon(hull, outline=INK)
d.line((66, 150, 416, 150), fill=INK)
d.line((80, 180, 414, 180), fill=INK)
d.rectangle((150, 84, 360, 120), outline=INK)
d.rectangle((300, 60, 340, 84), outline=INK)
d.rectangle((230, 66, 246, 84), fill=INK)                                       # the funnel
ROOMS = [((152, 86, 220, 118), "BRIDGE"), ((222, 86, 298, 118), "WIRELESS"), ((302, 86, 358, 118), "BOAT DK"),
         ((70, 122, 140, 148), "CABINS"), ((142, 122, 214, 148), "BALLROOM"), ((216, 122, 270, 148), "STAIRS"),
         ((272, 122, 336, 148), "DINING"), ((338, 122, 412, 148), "GALLEY"),
         ((150, 152, 212, 178), "MUSIC"), ((214, 152, 270, 178), "PURSER"),
         ((96, 182, 210, 210), "HOLD"), ((212, 182, 300, 210), "ENGINES"), ((302, 182, 408, 210), "BOILERS")]
for (x0, y0, x1, y1), name in ROOMS:
    d.rectangle((x0, y0, x1, y1), outline=(120, 104, 80))
    text(d, ((x0 + x1) // 2, (y0 + y1) // 2), name, 9, INK, 'mm')
d.line((226, 120, 226, 88), fill=(150, 40, 30))    # the shaft, in red: STAIRS up to WIRELESS, clear of the words
text(d, (250, 228), "Ventilator from STAIRS to WIRELESS.  Provisions hatch, GALLEY to HOLD.", 9, (120, 40, 30), 'mm')
save(im, 'closeup_deck_plan')

# ── the tag on the dictating machine ────────────────────────────────────────────────────────────────────────────
im = backdrop('music', (170, 70))
d = ImageDraw.Draw(im)
d.polygon([(130, 80), (370, 80), (390, 135), (370, 190), (130, 190)], fill=(10, 14, 20))
d.polygon([(126, 76), (366, 76), (386, 131), (366, 186), (126, 186)], fill=PAPER, outline=OUTLINE)
d.ellipse((350, 124, 362, 136), fill=(40, 50, 60), outline=OUTLINE)            # the eyelet
d.line((362, 130, 470, 60), fill=(140, 130, 110), width=1)                       # its string
text(d, (150, 96), "Cylinder No. 12.", 12, INK)
text(d, (150, 120), "Lent Mr Marchand (Chief Eng.)", 12, INK)
text(d, (150, 144), "11.40 p.m., the 9th.", 12, INK)
text(d, (150, 166), "R. Pell, Purser", 11, (70, 60, 90))
save(im, 'closeup_tag')

# ── the purser's ledger, and its note alone for the safe ────────────────────────────────────────────────────────
im = backdrop('purser', (60, 100))
d = ImageDraw.Draw(im)
d.rectangle((40, 30, 446, 246), fill=(10, 14, 20))
d.rectangle((36, 26, 442, 242), fill=(60, 40, 34), outline=OUTLINE)
paper(d, (44, 32, 238, 236))
paper(d, (240, 32, 434, 236))
for i, (what, amt) in enumerate([("Corkage, saloon", "2 . 4 . 0"), ("Laundry, 2nd class", "1 . 1 . 6"),
                                 ("Gent's hat, lost (Mr Ward)", "0 . 12 . 0"), ("Ice, Port Royal", "3 . 0 . 0"),
                                 ("Cigars, smoke room", "4 . 6 . 0"), ("Deposit, Cabin 14", "envelope")]):
    text(d, (52, 46 + i * 22), what, 10, INK)
    text(d, (230, 46 + i * 22), amt, 10, INK, 'ra')
    d.line((52, 60 + i * 22, 230, 60 + i * 22), fill=(190, 176, 150))
NOTE = ["Memorandum.", "Safe combination changed,", "on the Captain's orders.", "",
        "The Master's own door,", "then the year the Line", "was born.", "", "R. Pell, Purser."]
for i, line in enumerate(NOTE):
    text(d, (252, 44 + i * 19), line, 12, (40, 40, 90))
save(im, 'closeup_ledger')
ref = Image.new('RGB', (200, 196), PAPER)
dr = ImageDraw.Draw(ref)
paper(dr, (2, 2, 194, 190))
for i, line in enumerate(NOTE):
    text(dr, (12, 12 + i * 19), line, 12, (40, 40, 90))
ref.resize((400, 392), Image.NEAREST).save('closeups/ledger_ref.png')

# ── the Morse card ──────────────────────────────────────────────────────────────────────────────────────────────
MORSE = {'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....', 'I': '..',
         'J': '.---', 'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.', 'Q': '--.-',
         'R': '.-.', 'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-', 'Y': '-.--',
         'Z': '--..'}
im = backdrop('wireless', (10, 40))
d = ImageDraw.Draw(im)
paper(d, (60, 14, 420, 256), (232, 226, 206), (200, 190, 160))
text(d, (240, 28), "MARCONI INTERNATIONAL CODE", 12, INK, 'mm')
for i, (ch, code) in enumerate(MORSE.items()):
    col, row = divmod(i, 9)
    x, y = 78 + col * 118, 48 + row * 22
    text(d, (x, y), ch, 13, INK)
    cx = x + 20
    for s in code:
        if s == '.':
            d.rectangle((cx, y + 6, cx + 2, y + 8), fill=INK); cx += 6
        else:
            d.rectangle((cx, y + 6, cx + 10, y + 8), fill=INK); cx += 14
text(d, (240, 248), "A dash is three dots long.  CQD: all stations, distress.", 9, (110, 40, 30), 'mm')
save(im, 'closeup_morse')
# the card alone, held up to her glass beside the hull's tapping puzzle when she taps with it in hand (the morse
# widget's `reference`, round 6): the card cut from the close-up, drawn back 2x
im.convert('RGB').crop((58, 12, 422, 258)).resize((728, 492), Image.NEAREST).save('closeups/morse_ref.png')

# ── the message spike ───────────────────────────────────────────────────────────────────────────────────────────
im = backdrop('wireless', (330, 50))
d = ImageDraw.Draw(im)
d.rectangle((236, 10, 240, 260), fill=(120, 120, 130))                           # the spike
for i, (x, y, lines) in enumerate([
        (40, 30, ["MARCONI WIRELESS · SENT", "11.32 p.m.  MGE to BELLWEATHER,", "PORT ROYAL.  Through Lantern",
                  "passage now. Expect record time.", "Hale, Master."]),
        (190, 128, ["MARCONI WIRELESS · SENT", "11.41 p.m.  CQD CQD CQD.  MGE", "struck reef Lantern passage.",
                    "Sinking by the head.  Boats away.", "Come at once."])]):
    paper(d, (x, y, x + 250, y + 108), (236, 232, 214), (204, 196, 170))
    for j, line in enumerate(lines):
        text(d, (x + 10, y + 10 + j * 19), line, 11 if j else 9, INK if j else (150, 40, 40))
save(im, 'closeup_spike')

# ── the bridge log ──────────────────────────────────────────────────────────────────────────────────────────────
im = backdrop('bridge', (250, 90))
d = ImageDraw.Draw(im)
d.rectangle((40, 30, 446, 246), fill=(10, 14, 20))
d.rectangle((36, 26, 442, 242), fill=(40, 46, 70), outline=OUTLINE)
paper(d, (44, 32, 238, 236))
paper(d, (240, 32, 434, 236), (222, 214, 190), (190, 180, 150))
LEFT = ["9th. Fine, light airs.", "10.00 Saint Ilse abeam.", "11.00 Speed 16 kn.", "11.20 Eng. Rm. asks to",
        "  reduce for passage.", "  Not granted."]
RIGHT = ["11.30 Entering Lantern", "  passage. HALF AHEAD.", "11.38 Set by a sudden", "  current onto the reef.",
         "  Engines too late to", "  answer.  J. Hale"]
for i, line in enumerate(LEFT):
    text(d, (52, 46 + i * 22), line, 11, (40, 40, 70))
for i, line in enumerate(RIGHT):
    text(d, (250, 46 + i * 22), line, 11, (110, 30, 30))                       # another ink
text(d, (339, 222), "(a loose page, in another ink)", 9, (110, 90, 70), 'mm')
save(im, 'closeup_log')

# ── the Master's door ───────────────────────────────────────────────────────────────────────────────────────────
im = backdrop('bridge', (360, 20))
d = ImageDraw.Draw(im)
d.rectangle((150, 60, 338, 214), fill=(10, 14, 20))
d.rectangle((146, 56, 334, 210), fill=BRASS_D, outline=OUTLINE)
d.rectangle((152, 62, 328, 204), fill=BRASS, outline=BRASS_L)
for cx, cy in ((160, 70), (320, 70), (160, 196), (320, 196)):
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=BRASS_L, outline=BRASS_D)
text(d, (240, 96), "No.", 16, BRASS_D, 'mm')
text(d, (240, 136), "7", 44, OUTLINE, 'mm')
text(d, (240, 182), "THE MASTER", 16, BRASS_D, 'mm')
save(im, 'closeup_door_plate')

# ── Odile's photograph: the door of cabin 14, a girl and her doll ───────────────────────────────────────────────
im = Image.new('RGB', (W, H), (30, 34, 44))
d = ImageDraw.Draw(im)
d.rectangle((134, 14, 350, 262), fill=(10, 12, 16))
d.rectangle((130, 10, 346, 258), fill=(238, 232, 214), outline=OUTLINE)       # the card mount
cab = Image.open('backgrounds/source/cabin14_low.png').convert('RGB').crop((8, 18, 98, 178))
girl = Image.open('sprites/source/odile_doll.png').convert('RGBA')
cab = cab.resize((180, 200), Image.NEAREST).convert('RGBA')
cab.alpha_composite(girl, (64, 196 - girl.height))
g = np.asarray(cab.convert('L')).astype(float) / 255
sep = np.stack([g * 236 + 10, g * 206 + 12, g * 160 + 10], -1).clip(0, 255).astype(np.uint8)
photo = Image.fromarray(sep)
im.paste(photo, (148, 24))
dd = ImageDraw.Draw(im)
dd.rectangle((112 + 36, 24 + 36, 136 + 36, 40 + 36), fill=(214, 190, 140), outline=(90, 70, 50))
text(dd, (160, 68), "14", 12, (60, 44, 30), 'mm')
text(dd, (238, 240), "Odile, Cabin 14, 1901", 11, (90, 80, 70), 'mm')
save(im, 'closeup_photo')
