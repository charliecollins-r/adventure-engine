#!/usr/bin/env python3
"""True-size references for the owner's Gemini edits of Gus getting up from (and, played backwards, down onto) his bunk.

For each light (day, night): the bunk crop of the raw painting (x 0-720, y 280-768: the crop build_lie_bunk.py uses, wider and taller),
four times in a 2x2 grid. Panel 1 (top left) has Gus lying as he does in the game (sprites/gus_lie_back.png); panel 4
(bottom right) has him standing at BUNKSIDE (the idle frame, facing left), both pasted at exactly their in-game size
on the room's pixel grid. Panels 2 and 3 are empty: Gemini paints him sitting up, then sitting on the edge with his feet
on the floor. Writes sprites/raw/ref_bunk_getup_day.png and ref_bunk_getup_night.png, and ref_bunk_situp_day.png
(panel 1 alone: the single-panel reference for the sat-up pose, which the 2x2 edit didn't deliver).
Run from adventures/blackmarsh.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of

CROP = (0, 280, 720, 768)          # build_lie_bunk.py's crop, widened to take him standing beside the bunk
GAP = 12                                  # a white gutter between the panels
LIE = ('sprites/gus_lie_back.png', 113, 70, (197, 570.7))
IDLE = ('sprites/gus_idle.png', 80, 124, 1, (395, 615))   # row 1 = right; mirrored, he faces left

def paste(panel, spr, anchor, grid):
    """Put a sprite (sprite px = game px) on a raw-crop panel, bottom-centre at a 960x720 anchor, at true size."""
    sx, sy, ox, oy = grid
    gx, gy = anchor[0] / 2, anchor[1] * 270 / 720
    w, h = spr.size
    big = spr.resize((round(w * sx), round(h * sy)), Image.NEAREST)
    x = round(ox + (gx - w / 2) * sx) - CROP[0]
    y = round(oy + (gy - h) * sy) - CROP[1]
    panel.alpha_composite(big, (x, y))

for light in ('day', 'night'):
    raw = Image.open(f'backgrounds/raw/cell_{light}_raw.webp').convert('RGBA')
    grid = grid_of(np.asarray(raw.convert('RGB')))
    crop = raw.crop(CROP)
    w, h = crop.size
    sheet = Image.new('RGBA', (2 * w + GAP, 2 * h + GAP), (255, 255, 255, 255))
    p1, p4 = crop.copy(), crop.copy()
    lie = Image.open(LIE[0]).convert('RGBA').crop((0, 0, LIE[1], LIE[2]))
    paste(p1, lie, LIE[3], grid)
    f, fw, fh, row, at = IDLE
    stand = Image.open(f).convert('RGBA').crop((0, row * fh, fw, (row + 1) * fh)).transpose(Image.FLIP_LEFT_RIGHT)
    stand = stand.crop(stand.getbbox())
    paste(p4, stand, at, grid)
    for i, p in enumerate((p1, crop, crop, p4)):
        sheet.alpha_composite(p, ((i % 2) * (w + GAP), (i // 2) * (h + GAP)))
    if light == 'day':   # the single-panel reference for the re-prompt of the missing pose (sat up, legs still along the bunk)
        p1.convert('RGB').save('sprites/raw/ref_bunk_situp_day.png')
        print('wrote sprites/raw/ref_bunk_situp_day.png', p1.size)
    out = f'sprites/raw/ref_bunk_getup_{light}.png'
    sheet.convert('RGB').save(out)
    print('wrote', out, sheet.size, 'grid', [round(g, 3) for g in grid])
