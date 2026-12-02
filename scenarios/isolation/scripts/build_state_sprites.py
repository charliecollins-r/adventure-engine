#!/usr/bin/env python3
"""State sprites from the owner's mask edits (art Steps 6 to 10): the 'after' look of one spot.

Each edit is pixelated with its room's own palette, then only the changed area is cut out as a sprite
that the game shows when it happens (show_object), so the room keeps its original paint.
Prints each sprite's object fields (position = bottom centre in the 960x720 space, scale 0.5).
Run from the scenario folder after scripts/build_backgrounds.py.
"""
import os

import numpy as np
from PIL import Image

LOW, OUT = (384, 216), (1920, 1080)
RAW = (1376, 768)
# name: (room's raw picture, edit, box in raw 1376x768 pixels: everything Gemini changed there)
# food_slot_open_empty is the slot without the tray: build_props.py puts the tray on it as food_slot_open.png
EDITS = {
    'grille_open': ('cell_night', 'grille_open_edit', (590, 440, 905, 640)),
    'dummy_in_bunk': ('cell_night', 'dummy_edit', (75, 400, 525, 625)),
    'mirror_gone': ('showers', 'mirror_gone_edit', (990, 150, 1110, 400)),
    'food_slot_open_empty': ('cell_day', 'slot_open_edit', (1035, 335, 1250, 495)),
    'gate_open': ('chase', 'gate_open_edit', (300, 120, 680, 700)),
    'spoon_on_table': ('chow_hall', 'chow_spoon_before', (300, 548, 390, 592)),   # the painting before the spoon came out
}
# Keep only the pixels that changed (transparent elsewhere), and ignore anything Gemini painted in
# these raw boxes outside the mask (the gate edit added a floor drain at the bottom left).
CHANGED_ONLY = {'gate_open': [(180, 640, 440, 740)]}

def palette_of(room):
    img = Image.open(f'backgrounds/raw/{room}_raw.webp').convert('RGB').resize(LOW, Image.BOX)
    return img.quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)

for name, (room, edit, (x0, y0, x1, y1)) in EDITS.items():
    pal = palette_of(room)
    e = Image.open(f'backgrounds/edits/{edit}.webp').convert('RGB').resize(RAW, Image.LANCZOS).resize(LOW, Image.BOX)
    e = e.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB').resize(OUT, Image.NEAREST)
    if name in CHANGED_ONLY:
        base = np.asarray(pal.convert('RGB').resize(OUT, Image.NEAREST)).astype(int)
        ea = np.asarray(e).astype(int)
        changed = np.abs(ea - base).sum(2) > 60
        for bx0, by0, bx1, by1 in CHANGED_ONLY[name]:
            changed[int(by0 * OUT[1] / RAW[1]):int(by1 * OUT[1] / RAW[1]), int(bx0 * OUT[0] / RAW[0]):int(bx1 * OUT[0] / RAW[0])] = False
        e = Image.fromarray(np.dstack([ea, changed * 255]).astype(np.uint8), 'RGBA')
    # raw box to the 1920x1080 picture, snapped to whole game pixels (5 px)
    sx, sy = OUT[0] / RAW[0], OUT[1] / RAW[1]
    X0, Y0 = int(x0 * sx) // 5 * 5, int(y0 * sy) // 5 * 5
    X1, Y1 = -(-int(x1 * sx) // 5) * 5, -(-int(y1 * sy) // 5) * 5
    # food_slot_open_empty is only an input to build_props.py, so it lives with the other build inputs
    out = f'sprites/source/{name}.png' if name == 'food_slot_open_empty' else f'sprites/{name}.png'
    os.makedirs(os.path.dirname(out), exist_ok=True)
    e.crop((X0, Y0, X1, Y1)).save(out)
    print(f'{name}: frame {X1 - X0}x{Y1 - Y0}, scale 0.5, position ({(X0 + X1) / 4:.1f}, {Y1 / 1.5:.1f})')
