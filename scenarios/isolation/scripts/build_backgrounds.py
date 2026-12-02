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

def pixelate(rgb):
    img = Image.fromarray(rgb).resize(LOW, Image.BOX)
    img = img.quantize(colors=COLOURS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    return img.resize(OUT, Image.NEAREST)

if __name__ == '__main__':
    import glob, os
    for raw in sorted(glob.glob('backgrounds/raw/*_raw.webp')):
        name = os.path.basename(raw)[:-len('_raw.webp')]
        pixelate(np.asarray(Image.open(raw).convert('RGB'))).save(f'backgrounds/{name}.webp', lossless=True)
        print('wrote', f'backgrounds/{name}.webp')
