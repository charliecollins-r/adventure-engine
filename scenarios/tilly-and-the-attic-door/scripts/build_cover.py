#!/usr/bin/env python3
"""The Community card's cover: the attic with Tilly standing where the game starts her. Writes covers/cover.webp
(1920x1080), used by metadata.cover. The attic is scaled to 1080 px tall (twice the game's 540-px picture) and Tilly is
drawn from her idle sheet at twice her in-game size: frame 545 px x scale 0.293 x the floor's depth scale at her feet
(tools/advkit/cover.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from PIL import Image
from advkit.cover import fit_height, hero

W, H = 1920, 1080
OUT = 'covers/cover.webp'
START = (488, 640)                       # the attic's character placement (960x720 units)
FAR_Y, FAR, NEAR_Y, NEAR = 440, 0.64, 712, 1.0   # the attic's walk_area.depth_scale

def main():
    attic = fit_height(Image.open('backgrounds/attic.webp').convert('RGB'), H)
    k = H / 540
    off = (attic.width / k - 960) / 2
    depth = FAR + (NEAR - FAR) * (START[1] - FAR_Y) / (NEAR_Y - FAR_Y)
    hero(attic, 'sprites/tilly_idle.png', 16, 1, 545 * 0.293 * depth * k, ((START[0] + off) * k, START[1] * 0.75 * k),
         shadow=(0.5, 0.2, 0.45))
    x0 = (attic.width - W) // 2
    os.makedirs('covers', exist_ok=True)
    attic.crop((x0, 0, x0 + W, H)).save(OUT, quality=90)
    print(f'wrote {OUT}')

if __name__ == '__main__':
    main()
