#!/usr/bin/env python3
"""Draw the Keth-Vari's scratched route: the pale gouges it leaves on its cage floor for the pilot (sprites/cage_scratches.png).

    python3 scripts/build_cage_scratches.py

A small VGA-style picture, drawn on its own pixel grid: a winding line through a grid of little squares with three of
them crossed out hard, the same marks as the ventilation map and the shaft walls, flattened as the cage floor is seen
(about 2:1, the floor's perspective). Each stroke is a dark gouge with a muted scraped edge, so it reads as cut into
the dark floor rather than drawn over it. scripts/first_floor/feeding_station.py places it
(prisoner_cage_scratches), shown when the override opens the cage.
"""
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'sprites', 'cage_scratches.png')
W, H = 64, 22
DEEP, PALE = (14, 10, 8, 210), (176, 158, 116, 220)


def stroke(d, pts, w=1):
    """A gouge: the dark cut, then its scraped edge one pixel up and left."""
    d.line([(x + 1, y + 1) for x, y in pts], fill=DEEP, width=w)
    d.line(pts, fill=PALE, width=w)


def main():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # the grid: three columns by two rows of little squares
    # the grid: three columns by two rows of little squares, flattened (the far row smaller and closer together)
    cells = [(10 + c * 16, 3, 8, 4) for c in range(3)] + [(6 + c * 19, 11, 10, 5) for c in range(3)]
    for x, y, w, h in cells:
        stroke(d, [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)])
    # three crossed out hard
    for i in (1, 3, 5):
        x, y, w, h = cells[i]
        stroke(d, [(x + 1, y + 1), (x + w - 1, y + h - 1)])
        stroke(d, [(x + w - 1, y + 1), (x + 1, y + h - 1)])
    # the route, winding between them from the near left to the far right
    stroke(d, [(1, 20), (4, 18), (17, 18), (19, 10), (29, 9), (33, 18), (47, 19), (49, 8), (58, 8), (62, 1)])
    # four hands' worth of frantic tally strokes at the near edge
    for k in range(4):
        stroke(d, [(54 + k * 2, 21), (55 + k * 2, 17)])
    im.save(OUT, optimize=True)
    print(f'{OUT}: {W}x{H}')


if __name__ == '__main__':
    main()
