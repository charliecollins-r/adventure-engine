#!/usr/bin/env python3
"""The Community card's cover: the cell, the chow hall with Gus standing in it, and the showers, cut on a slant
(tools/advkit/cover.py), so the card shows a whole prison break rather than one cell. Writes covers/cover_collage.webp
(1920x1080), used by metadata.cover. The rooms are 1920x1080 already (twice the game's 960x540 picture) and are
never rescaled, so the pixels stay hard; Gus is drawn nearest-neighbour at twice his in-game size."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from PIL import Image
from advkit.cover import collage, hero

OUT = 'covers/cover_collage.webp'
GUS_AT = (540, 640)          # the chow hall's start spot (960x720 units)

def main():
    cell, chow, showers = (Image.open(f'backgrounds/{n}.webp').convert('RGB') for n in ('cell_day', 'chow_hall', 'showers'))
    feet = (GUS_AT[0] * 2, GUS_AT[1] * 0.75 * 2)
    hero(chow, 'sprites/gus_idle.png', 12, 3, 124 * 2.0 * 2, feet, row=0, nearest=True, shadow=(0.55, 0.18, 0.5))
    os.makedirs('covers', exist_ok=True)
    collage([(cell, 760), (chow, feet[0] - 40), (showers, 960)], OUT)
    print(f'wrote {OUT}')

if __name__ == '__main__':
    main()
