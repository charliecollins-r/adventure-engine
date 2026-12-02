#!/usr/bin/env python3
"""Isolation's rooms: force the 1990 VGA look on Gemini's pictures.

Reads backgrounds/raw/<room>_raw.webp (the owner's Gemini pictures, kept as they arrived) and writes
backgrounds/<room>.webp, pixelated: 384x216 game pixels, a 48-colour palette, hard 5x pixels at 1920x1080.
Run from the scenario folder: python3 scripts/build_backgrounds.py
"""
import cv2, numpy as np
from PIL import Image

LOW = (384, 216)      # one game pixel = 5 screen pixels at 1920x1080
OUT = (1920, 1080)
COLOURS = 48

# Painted things that a sprite replaces, painted out on the game-pixel grid: (x0, y0, x1, y1) game px, each row
# refilled with the colour just left of the box (flat sky). The yard's camera head is the yard_camera sprite.
ERASE = {'yard': [(218, 30, 253, 52)]}

def pixelate(rgb, room=None):
    img = Image.fromarray(rgb).resize(LOW, Image.BOX)
    img = img.quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    if room in ERASE:
        a = np.asarray(img).copy()
        for x0, y0, x1, y1 in ERASE[room]:
            a[y0:y1, x0:x1] = a[y0:y1, x0 - 1:x0]
        img = Image.fromarray(a)
    return img.resize(OUT, Image.NEAREST)

# Mask edits that change a room for good: (original, edit, box in raw 1376x768 pixels). Only the box is taken
# from the edit; the rest stays the original painting. The chow hall's spoon is a sprite (build_state_sprites.py).
MERGES = {'chow_hall': ('backgrounds/raw/chow_hall_original.webp', 'backgrounds/edits/spoon_gone_edit.webp', (300, 548, 390, 592))}

def merge(original, edit, box):
    o = Image.open(original).convert('RGB')
    e = Image.open(edit).convert('RGB').resize(o.size, Image.LANCZOS)
    o.paste(e.crop(box), box[:2])
    return o

if __name__ == '__main__':
    import glob, os
    for room, (orig, edit, box) in MERGES.items():
        merge(orig, edit, box).save(f'backgrounds/raw/{room}_raw.webp', lossless=True)
    for raw in sorted(glob.glob('backgrounds/raw/*_raw.webp')):
        name = os.path.basename(raw)[:-len('_raw.webp')]
        pixelate(np.asarray(Image.open(raw).convert('RGB')), name).save(f'backgrounds/{name}.webp', lossless=True)
        print('wrote', f'backgrounds/{name}.webp')
