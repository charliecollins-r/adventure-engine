#!/usr/bin/env python3
"""The Community card's cover: the spacewalk above Earth, the Stasis Hold with the pilot standing in it, and the
Specimen Archive, cut on a slant (tools/advkit/cover.py). Writes covers/cover_collage.webp (1920x1080), used by
metadata.cover. Paintings are scaled to 1080 px tall: twice the game's 540-px picture, so the pilot is drawn at
twice his in-game size (frame 410 px x scale 0.35), on open floor in the Stasis Hold."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from PIL import Image
from advkit.cover import collage, fit_height, hero

H = 1080
OUT = 'covers/cover_collage.webp'
PILOT_AT = (420, 690)        # on the Stasis Hold's floor (960x720 units), depth scale 1 there

def main():
    orbit = fit_height(Image.open('intro/backgrounds/intro_orbit.webp').convert('RGB'), H)
    hold = fit_height(Image.open('backgrounds/act1_stasis_hold.webp').convert('RGB'), H)
    archive = fit_height(Image.open('backgrounds/act1_specimen_archive.webp').convert('RGB'), H)
    k = H / 540                                   # cover pixels per game-screen pixel
    off = (hold.width / k - 960) / 2              # the game crops the painting's sides a little (object-fit: cover)
    feet = ((PILOT_AT[0] + off) * k, PILOT_AT[1] * 0.75 * k)
    hero(hold, 'sprites/character_idle.png', 12, 2, 410 * 0.35 * k, feet, row=1)
    os.makedirs('covers', exist_ok=True)
    collage([(orbit, 0.62 * orbit.width), (hold, feet[0]), (archive, 0.5 * archive.width)], OUT, quality=90)
    print(f'wrote {OUT}')

if __name__ == '__main__':
    main()
