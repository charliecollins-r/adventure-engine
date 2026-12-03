#!/usr/bin/env python3
"""The Community card's cover: the spacewalk above Earth, the Stasis Hold, and the Specimen Archive with the pilot
standing at the base of its pedestal (the owner's call: he was hard to see in the Hold), cut on a slant
(tools/advkit/cover.py). Writes covers/cover_collage.webp (1920x1080), used by
metadata.cover. Paintings are scaled to 1080 px tall: twice the game's 540-px picture, so the pilot is drawn at
twice his in-game size (frame 410 px x scale 0.35), a little smaller at the pedestal, which stands further back."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
from PIL import Image
from advkit.cover import collage, fit_height, hero

H = 1080
OUT = 'covers/cover_collage.webp'
PILOT_FEET = (622, 614)      # archive painting pixels (1376x768): on the grating, left of the pedestal's base
PILOT_DEPTH = 0.9            # the pedestal stands a little behind the floor where he walks (depth 1)

def main():
    orbit = fit_height(Image.open('intro/backgrounds/intro_orbit.webp').convert('RGB'), H)
    hold = fit_height(Image.open('backgrounds/act1_stasis_hold.webp').convert('RGB'), H)
    archive = fit_height(Image.open('backgrounds/act1_specimen_archive.webp').convert('RGB'), H)
    k = archive.height / 768                      # cover pixels per painting pixel
    height = 410 * 0.35 * (768 / 540) * k * PILOT_DEPTH   # his in-game height, in the painting's pixels, scaled up
    feet = (PILOT_FEET[0] * k, PILOT_FEET[1] * k)
    hero(archive, 'sprites/character_idle.png', 12, 2, height, feet, row=0)   # row 0 faces right, to the pedestal
    os.makedirs('covers', exist_ok=True)
    collage([(orbit, 0.62 * orbit.width), (hold, 0.5 * hold.width), (archive, feet[0] + 0.04 * archive.width)], OUT, quality=90)
    print(f'wrote {OUT}')

if __name__ == '__main__':
    main()
