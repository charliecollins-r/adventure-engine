#!/usr/bin/env python3
"""The Community card's cover: three paintings side by side (the spacewalk above Earth, the Stasis Hold, the
Specimen Archive), cut on a slant and divided by a thin dark-gold line. Writes covers/cover_collage.webp
(1920x1080), used by metadata.cover. Each painting is scaled to 1080 px tall (they are painterly, so smooth
scaling is right) and shifted so the chosen x sits at its panel's centre.
"""
import os
from PIL import Image, ImageDraw

W, H = 1920, 1080
SLANT = 110
# (painting, the x in the painting (as a fraction of its width) that sits at the panel's centre)
PANELS = [('intro/backgrounds/intro_orbit.webp', 0.62),
          ('backgrounds/act1_stasis_hold.webp', 0.42),
          ('backgrounds/act1_specimen_archive.webp', 0.5)]
OUT = 'covers/cover_collage.webp'
BG = (8, 10, 14)

def main():
    canvas = Image.new('RGB', (W, H), BG)
    n = len(PANELS)
    edges = [round(W * i / n) for i in range(n + 1)]
    for i, (path, fx) in enumerate(PANELS):
        room = Image.open(path).convert('RGB')
        room = room.resize((round(room.width * H / room.height), H), Image.LANCZOS)
        mid = (edges[i] + edges[i + 1]) / 2
        dx = int(round(fx * room.width - mid))
        shifted = Image.new('RGB', (W, H), BG)
        shifted.paste(room, (-dx, 0))
        mask = Image.new('L', (W, H), 0)
        lx0 = edges[i] + (SLANT / 2 if i else -SLANT)
        lx1 = edges[i] - (SLANT / 2 if i else SLANT)
        rx0 = edges[i + 1] + (SLANT / 2 if i < n - 1 else SLANT)
        rx1 = edges[i + 1] - (SLANT / 2 if i < n - 1 else -SLANT)
        ImageDraw.Draw(mask).polygon([(lx0, 0), (rx0, 0), (rx1, H), (lx1, H)], fill=255)
        canvas.paste(shifted, (0, 0), mask)
    d = ImageDraw.Draw(canvas)
    for x in edges[1:-1]:
        top, bot = (x + SLANT / 2, 0), (x - SLANT / 2, H)
        d.line([top, bot], fill=BG, width=14)
        d.line([top, bot], fill=(196, 160, 72), width=4)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    canvas.save(OUT, quality=90)
    print(f'wrote {OUT} ({W}x{H})')

if __name__ == '__main__':
    main()
