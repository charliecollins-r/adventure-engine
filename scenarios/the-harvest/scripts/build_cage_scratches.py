#!/usr/bin/env python3
"""Draw the Keth-Vari's scratched route: the pale gouges it leaves on its cage floor for the pilot (sprites/cage_scratches.png).

    python3 scripts/build_cage_scratches.py

A small VGA-style picture, drawn on its own pixel grid: a winding line through a grid of little squares with three of
them crossed out hard, the same marks as the ventilation map and the shaft walls. Each stroke is a dark gouge with a
pale scraped edge, so it reads on the cage's dark floor. scripts/first_floor/feeding_station.py places it
(prisoner_cage_scratches), shown when the override opens the cage.
"""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sprites', 'cage_scratches.png')
W, H = 64, 40
DEEP, PALE = (24, 16, 12, 230), (226, 206, 150, 255)


def stroke(d, pts, w=1):
    """A gouge: the dark cut, then its scraped edge one pixel up and left."""
    d.line([(x + 1, y + 1) for x, y in pts], fill=DEEP, width=w)
    d.line(pts, fill=PALE, width=w)


def main():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # the grid: three columns by two rows of little squares
    cells = [(6 + c * 18, 5 + r * 16) for r in range(2) for c in range(3)]
    for x, y in cells:
        stroke(d, [(x, y), (x + 9, y), (x + 9, y + 9), (x, y + 9), (x, y)])
    # three crossed out hard
    for i in (1, 3, 5):
        x, y = cells[i]
        stroke(d, [(x + 1, y + 1), (x + 8, y + 8)])
        stroke(d, [(x + 8, y + 1), (x + 1, y + 8)])
    # the route, winding between them from the bottom left to the top right
    stroke(d, [(2, 37), (4, 31), (15, 30), (17, 20), (27, 18), (31, 31), (44, 33), (46, 16), (58, 14), (61, 3)])
    # four hands' worth of frantic tally strokes at the edge
    for k in range(4):
        stroke(d, [(1 + k * 2, 2), (3 + k * 2, 9)])
    im.save(OUT, optimize=True)
    print(f'{OUT}: {W}x{H}')


if __name__ == '__main__':
    main()
