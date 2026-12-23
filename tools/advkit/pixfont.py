"""A hard pixel font for words drawn into pixel-art pictures (close-ups, notes, plates, tags).

Words a player reads in a pixel-art game are set on the game's own grid, one glyph cell per game pixel, never a
vector font: a TrueType face rendered small (even with smoothing off) draws strokes of uneven width that read as
type pasted onto the art (the Marguerite's round 13 panel). This is a proportional 5x7 face with lowercase
descenders, drawn here as data so a build never depends on the fonts a machine has.

    from advkit import pixfont
    pixfont.draw(img, (x, y), "S.S. MARGUERITE", fill=(40, 30, 24), scale=2, anchor="mm")
    w, h = pixfont.size("No. 7", scale=3)

`scale` is a whole number of game pixels per font pixel (2 for a heading, 3-6 for a door number). `anchor` takes
PIL's two-letter anchors for the horizontal (l, m, r) and vertical (a = top, m = middle of the capitals, s = baseline,
d = the bottom of the descenders) placement. Letters are one font pixel apart, a space is three, and a line is ten
font pixels tall (`LINE`). Unknown characters draw as a hollow box, so a missing glyph is seen, never skipped.
"""
from __future__ import annotations

from PIL import Image, ImageDraw

CAP = 7        # capital height in font pixels (rows 0-6 above the baseline)
DESC = 2       # descender rows under the baseline
LINE = CAP + DESC + 1
GAP = 1
SPACE = 3

# Each glyph: rows top to bottom, '#' ink. Seven rows sit on the baseline; a glyph with nine rows has its last two
# under it (g j p q y , ;). Lowercase letters are five rows tall (x-height), padded to the cap height here.
_RAW = {
    'A': ['.##.', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'B': ['###.', '#..#', '#..#', '###.', '#..#', '#..#', '###.'],
    'C': ['.###', '#...', '#...', '#...', '#...', '#...', '.###'],
    'D': ['###.', '#..#', '#..#', '#..#', '#..#', '#..#', '###.'],
    'E': ['####', '#...', '#...', '###.', '#...', '#...', '####'],
    'F': ['####', '#...', '#...', '###.', '#...', '#...', '#...'],
    'G': ['.###', '#...', '#...', '#.##', '#..#', '#..#', '.###'],
    'H': ['#..#', '#..#', '#..#', '####', '#..#', '#..#', '#..#'],
    'I': ['###', '.#.', '.#.', '.#.', '.#.', '.#.', '###'],
    'J': ['..##', '...#', '...#', '...#', '...#', '#..#', '.##.'],
    'K': ['#..#', '#..#', '#.#.', '##..', '#.#.', '#..#', '#..#'],
    'L': ['#...', '#...', '#...', '#...', '#...', '#...', '####'],
    'M': ['#...#', '##.##', '#.#.#', '#.#.#', '#...#', '#...#', '#...#'],
    'N': ['#..#', '##.#', '##.#', '#.##', '#.##', '#..#', '#..#'],
    'O': ['.##.', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'P': ['###.', '#..#', '#..#', '###.', '#...', '#...', '#...'],
    'Q': ['.##.', '#..#', '#..#', '#..#', '#.#.', '#..#', '.##.', '...#'],
    'R': ['###.', '#..#', '#..#', '###.', '#.#.', '#..#', '#..#'],
    'S': ['.###', '#...', '#...', '.##.', '...#', '...#', '###.'],
    'T': ['#####', '..#..', '..#..', '..#..', '..#..', '..#..', '..#..'],
    'U': ['#..#', '#..#', '#..#', '#..#', '#..#', '#..#', '.##.'],
    'V': ['#...#', '#...#', '#...#', '#...#', '.#.#.', '.#.#.', '..#..'],
    'W': ['#...#', '#...#', '#...#', '#.#.#', '#.#.#', '##.##', '#...#'],
    'X': ['#...#', '#...#', '.#.#.', '..#..', '.#.#.', '#...#', '#...#'],
    'Y': ['#...#', '#...#', '.#.#.', '..#..', '..#..', '..#..', '..#..'],
    'Z': ['####', '...#', '..#.', '.##.', '.#..', '#...', '####'],
    'a': ['.##.', '...#', '.###', '#..#', '.###'],
    'b': ['#...', '#...', '###.', '#..#', '#..#', '#..#', '###.'],
    'c': ['.###', '#...', '#...', '#...', '.###'],
    'd': ['...#', '...#', '.###', '#..#', '#..#', '#..#', '.###'],
    'e': ['.##.', '#..#', '####', '#...', '.###'],
    'f': ['..#', '.#.', '###', '.#.', '.#.', '.#.', '.#.'],
    'g': ['.###', '#..#', '#..#', '#..#', '.###', '...#', '.##.'],
    'h': ['#...', '#...', '###.', '#..#', '#..#', '#..#', '#..#'],
    'i': ['#', '.', '#', '#', '#', '#', '#'],
    'j': ['..#', '...', '..#', '..#', '..#', '..#', '..#', '#.#', '.#.'],
    'k': ['#...', '#...', '#..#', '#.#.', '##..', '#.#.', '#..#'],
    'l': ['##', '.#', '.#', '.#', '.#', '.#', '.#'],
    'm': ['##.#.', '#.#.#', '#.#.#', '#.#.#', '#.#.#'],
    'n': ['###.', '#..#', '#..#', '#..#', '#..#'],
    'o': ['.##.', '#..#', '#..#', '#..#', '.##.'],
    'p': ['###.', '#..#', '#..#', '#..#', '###.', '#...', '#...'],
    'q': ['.###', '#..#', '#..#', '#..#', '.###', '...#', '...#'],
    'r': ['#.##', '##..', '#...', '#...', '#...'],
    's': ['.###', '#...', '.##.', '...#', '###.'],
    't': ['.#.', '.#.', '###', '.#.', '.#.', '.#.', '..#'],
    'u': ['#..#', '#..#', '#..#', '#..#', '.###'],
    'v': ['#...#', '#...#', '.#.#.', '.#.#.', '..#..'],
    'w': ['#...#', '#.#.#', '#.#.#', '#.#.#', '.#.#.'],
    'x': ['#..#', '#..#', '.##.', '#..#', '#..#'],
    'y': ['#..#', '#..#', '#..#', '#..#', '.###', '...#', '.##.'],
    'z': ['####', '..#.', '.#..', '#...', '####'],
    '0': ['.##.', '#..#', '#.##', '##.#', '#..#', '#..#', '.##.'],
    '1': ['.#.', '##.', '.#.', '.#.', '.#.', '.#.', '###'],
    '2': ['.##.', '#..#', '...#', '..#.', '.#..', '#...', '####'],
    '3': ['###.', '...#', '...#', '.##.', '...#', '...#', '###.'],
    '4': ['..##', '.#.#', '#..#', '####', '...#', '...#', '...#'],
    '5': ['####', '#...', '###.', '...#', '...#', '#..#', '.##.'],
    '6': ['.##.', '#...', '#...', '###.', '#..#', '#..#', '.##.'],
    '7': ['####', '...#', '...#', '..#.', '.#..', '.#..', '.#..'],
    '8': ['.##.', '#..#', '#..#', '.##.', '#..#', '#..#', '.##.'],
    '9': ['.##.', '#..#', '#..#', '.###', '...#', '...#', '.##.'],
    '.': ['#'],
    ',': ['.#', '.#', '#.'],
    ':': ['#', '.', '.', '#'],
    ';': ['.#', '..', '..', '.#', '.#', '#.'],
    "'": ['#', '#'],
    '"': ['#.#', '#.#'],
    '!': ['#', '#', '#', '#', '#', '.', '#'],
    '?': ['.##.', '#..#', '...#', '..#.', '.#..', '....', '.#..'],
    '-': ['###'],
    '(': ['.#', '#.', '#.', '#.', '#.', '#.', '.#'],
    ')': ['#.', '.#', '.#', '.#', '.#', '.#', '#.'],
    '&': ['.#..', '#.#.', '#.#.', '.#..', '#.##', '#..#', '.##.'],
    '/': ['...#', '...#', '..#.', '.#..', '.#..', '#...', '#...'],
    '·': ['#'],
    '#': ['.#.#.', '#####', '.#.#.', '.#.#.', '#####', '.#.#.'],
    '£': ['..##.', '.#...', '.#...', '####.', '.#...', '.#...', '#####'],
}
# where a short glyph sits: rows from the top of the 7-row cell (the baseline is under row 6)
_TOP = {'.': 6, ',': 6, ':': 2, ';': 2, "'": 0, '"': 0, '-': 3, '·': 3, '#': 1}
_LOWER_DESC = set('gjpqy')


def _rows(ch: str) -> list[str]:
    """The glyph as nine rows (seven to the baseline, two under it)."""
    g = _RAW.get(ch)
    if g is None:
        g = ['###', '#.#', '#.#', '#.#', '#.#', '#.#', '###']          # a missing glyph shows as a hollow box
    w = max(len(r) for r in g)
    g = [r.ljust(w, '.') for r in g]
    blank = '.' * w
    if ch in _TOP:
        top = _TOP[ch]
        rows = [blank] * top + g
    elif ch.islower() and ch in _LOWER_DESC:
        rows = [blank] * (CAP - (len(g) - DESC)) + g
    elif ch.islower() and len(g) == 5:
        rows = [blank] * 2 + g
    else:
        rows = g
    rows = rows + [blank] * (CAP + DESC - len(rows))
    return rows[:CAP + DESC]


def glyph_width(ch: str) -> int:
    return SPACE if ch == ' ' else len(_rows(ch)[0])


def size(s: str, scale: int = 1) -> tuple[int, int]:
    """(width, height) of one line in game pixels; height is the capitals' (descenders hang under it)."""
    if not s:
        return 0, CAP * scale
    w = sum(glyph_width(c) for c in s) + GAP * (len(s) - 1)
    return w * scale, CAP * scale


def draw(img, xy: tuple[int, int], s: str, fill=(0, 0, 0), scale: int = 1, anchor: str = 'la') -> tuple[int, int, int, int]:
    """Draw one line of text into img (an Image or an ImageDraw, drawn on in place) at whole game pixels; returns
    its box (x0, y0, x1, y1) over the capitals."""
    if not isinstance(scale, int) or scale < 1:
        raise ValueError('scale is a whole number of game pixels per font pixel')
    w, h = size(s, scale)
    x, y = int(round(xy[0])), int(round(xy[1]))
    ax, ay = (anchor + 'la')[0], (anchor + 'la')[1]
    x -= {'l': 0, 'm': w // 2, 'r': w}[ax]
    y -= {'a': 0, 't': 0, 'm': h // 2, 's': h, 'b': h, 'd': h + DESC * scale}[ay]
    d = img if isinstance(img, ImageDraw.ImageDraw) else ImageDraw.Draw(img)
    cx = x
    for ch in s:
        if ch == ' ':
            cx += (SPACE + GAP) * scale
            continue
        rows = _rows(ch)
        for ry, row in enumerate(rows):
            for rx, v in enumerate(row):
                if v == '#':
                    px, py = cx + rx * scale, y + ry * scale
                    d.rectangle((px, py, px + scale - 1, py + scale - 1), fill=fill)
        cx += (len(rows[0]) + GAP) * scale
    return x, y, x + w, y + h


def lines(img, xy: tuple[int, int], text_lines: list[str], fill=(0, 0, 0), scale: int = 1,
          leading: int = LINE, anchor: str = 'la') -> None:
    """Several lines, `leading` font pixels apart (default LINE)."""
    for i, s in enumerate(text_lines):
        draw(img, (xy[0], xy[1] + i * leading * scale), s, fill, scale, anchor)
