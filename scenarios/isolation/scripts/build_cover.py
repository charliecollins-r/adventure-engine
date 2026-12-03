#!/usr/bin/env python3
"""The Community card's cover: three rooms side by side (the cell, the chow hall, the showers), so the card shows a whole
prison break rather than one cell. Writes covers/cover_collage.webp (1920x1080), used by metadata.cover.

Each panel is a straight crop of a room's painting at full size (never rescaled, so the game's hard pixels stay
crisp), cut on a slant and divided by a thin dark-gold line.
"""
import os
import numpy as np
from PIL import Image, ImageDraw

W, H = 1920, 1080
SLANT = 110                              # how far each divider leans, top to bottom
# (painting, the x in the painting that sits at the panel's centre)
PANELS = [('backgrounds/cell_day.webp', 760), ('backgrounds/chow_hall.webp', 960), ('backgrounds/showers.webp', 960)]
OUT = 'covers/cover_collage.webp'

def main():
    canvas = Image.new('RGB', (W, H), (10, 9, 7))
    n = len(PANELS)
    edges = [round(W * i / n) for i in range(n + 1)]            # the dividers' centres along the middle row
    for i, (path, cx) in enumerate(PANELS):
        room = Image.open(path).convert('RGB')
        mid = (edges[i] + edges[i + 1]) / 2
        dx = int(round(cx - mid))                                # shift the painting so cx lands on the panel's middle
        shifted = Image.new('RGB', (W, H), (10, 9, 7))
        shifted.paste(room, (-dx, 0))
        mask = Image.new('L', (W, H), 0)
        lx0 = edges[i] + (SLANT / 2 if i else -SLANT)           # the first and last panels reach the frame's edges
        lx1 = edges[i] - (SLANT / 2 if i else SLANT)
        rx0 = edges[i + 1] + (SLANT / 2 if i < n - 1 else SLANT)
        rx1 = edges[i + 1] - (SLANT / 2 if i < n - 1 else -SLANT)
        ImageDraw.Draw(mask).polygon([(lx0, 0), (rx0, 0), (rx1, H), (lx1, H)], fill=255)
        canvas.paste(shifted, (0, 0), mask)
    d = ImageDraw.Draw(canvas)
    for x in edges[1:-1]:
        top, bot = (x + SLANT / 2, 0), (x - SLANT / 2, H)
        d.line([top, bot], fill=(10, 9, 7), width=14)
        d.line([top, bot], fill=(196, 160, 72), width=4)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    canvas.save(OUT, quality=92)
    print(f'wrote {OUT} ({W}x{H})')

if __name__ == '__main__':
    main()
