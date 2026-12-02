#!/usr/bin/env python3
"""State sprites from the owner's mask edits (art Steps 6 to 10): the 'after' look of one spot.

Each edit is pixelated with its room's own palette, then only the changed area is cut out as a sprite
that the game shows when it happens (show_object), so the room keeps its original paint.
Prints each sprite's object fields (position = bottom centre in the 960x720 space, scale 0.5).
Run from the scenario folder after scripts/build_backgrounds.py.
"""
import numpy as np
from PIL import Image

LOW, OUT = (384, 216), (1920, 1080)
RAW = (1376, 768)
# name: (room's raw picture, edit, box in raw 1376x768 pixels: everything Gemini changed there)
EDITS = {
    'grille_open': ('cell_night', 'grille_open_edit', (590, 440, 905, 640)),
    'dummy_in_bunk': ('cell_night', 'dummy_edit', (75, 400, 525, 625)),
    'mirror_gone': ('showers', 'mirror_gone_edit', (990, 150, 1110, 400)),
}

def palette_of(room):
    img = Image.open(f'backgrounds/raw/{room}_raw.webp').convert('RGB').resize(LOW, Image.BOX)
    return img.quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

for name, (room, edit, (x0, y0, x1, y1)) in EDITS.items():
    pal = palette_of(room)
    e = Image.open(f'backgrounds/edits/{edit}.webp').convert('RGB').resize(RAW, Image.LANCZOS).resize(LOW, Image.BOX)
    e = e.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB').resize(OUT, Image.NEAREST)
    # raw box to the 1920x1080 picture, snapped to whole game pixels (5 px)
    sx, sy = OUT[0] / RAW[0], OUT[1] / RAW[1]
    X0, Y0 = int(x0 * sx) // 5 * 5, int(y0 * sy) // 5 * 5
    X1, Y1 = -(-int(x1 * sx) // 5) * 5, -(-int(y1 * sy) // 5) * 5
    e.crop((X0, Y0, X1, Y1)).save(f'sprites/{name}.png')
    print(f'{name}: frame {X1 - X0}x{Y1 - Y0}, scale 0.5, position ({(X0 + X1) / 4:.1f}, {Y1 / 1.5:.1f})')
