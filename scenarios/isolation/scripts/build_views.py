#!/usr/bin/env python3
"""What Gus can see out of his cell: the tier through the door's wired-glass window.  Run from scenarios/isolation.

    python3 scripts/build_views.py refs    # the owner's masks: backgrounds/edit_masks/door_window_{day,night}_masked.png
    python3 scripts/build_views.py         # builds sprites/door_view_{day,night}.png from the owner's edits, if they exist

The door's window is 5 x 47 game pixels (day x 415-419, night x 417-421, y 61-107 on the 480x270 grid). The mask is a
crop of the raw painting around the door with exactly those cells filled magenta, blown up 3x (hard pixels) so Gemini
has room to paint. The owner's edit (backgrounds/edits/door_window_<light>_edit.webp, any size: it is scaled back onto
the crop) is read on the room's own pixel grid, only the window's cells are kept, and the glass's wire mesh is laid
back over them, so the view reads as seen through wired glass. build_scenario.py shows the sprite in the window
whenever no face is in it (the faces are drawn over it).
(The window close-ups and the marsh ending need no code here: their raw pictures go in backgrounds/raw/ and
build_backgrounds.py reads them on their own grid like the rooms.)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from pixgrid import grid_of, sample

GLASS = {'day': (415, 61, 420, 108), 'night': (417, 61, 422, 108)}   # game px, x0 y0 x1 y1 (exclusive)
AROUND = (60, 45)        # game px of the painting kept around the window in the mask
UP = 3

def setup(light):
    raw = np.asarray(Image.open(f'backgrounds/raw/cell_{light}_raw.webp').convert('RGB'))
    sx, sy, ox, oy = grid_of(raw)
    # build_backgrounds.py centres the raw cells on the 480x270 grid: game pixel g is raw cell g - off
    h, w = sample(raw, sx, sy, ox, oy).shape[:2]
    ox, oy = ox - (480 - w) // 2 * sx, oy - (270 - h) // 2 * sy
    gx0, gy0, gx1, gy1 = GLASS[light]
    cx0, cy0 = gx0 - AROUND[0], max(0, gy0 - AROUND[1])
    cx1, cy1 = gx1 + AROUND[0], min(270, gy1 + AROUND[1])
    box = tuple(int(round(v)) for v in (ox + cx0 * sx, oy + cy0 * sy, ox + cx1 * sx, oy + cy1 * sy))
    centre = lambda gx, gy: (int(ox + (gx + 0.5) * sx) - box[0], int(oy + (gy + 0.5) * sy) - box[1])
    return raw, (sx, sy, ox, oy), box, centre

def refs():
    for light in GLASS:
        raw, (sx, sy, ox, oy), box, _ = setup(light)
        crop = raw[box[1]:box[3], box[0]:box[2]].copy()
        gx0, gy0, gx1, gy1 = GLASS[light]
        x0, y0 = int(round(ox + gx0 * sx)) - box[0], int(round(oy + gy0 * sy)) - box[1]
        x1, y1 = int(round(ox + gx1 * sx)) - box[0], int(round(oy + gy1 * sy)) - box[1]
        crop[y0:y1, x0:x1] = (255, 0, 255)
        img = Image.fromarray(crop)
        out = f'backgrounds/edit_masks/door_window_{light}_masked.png'
        img.resize((img.width * UP, img.height * UP), Image.NEAREST).save(out)
        print('wrote', out, img.width * UP, 'x', img.height * UP)

def build():
    for light in GLASS:
        edit_path = f'backgrounds/edits/door_window_{light}_edit.webp'
        if not os.path.exists(edit_path):
            print(f'{edit_path}: not there yet, skipped'); continue
        raw, grid, box, centre = setup(light)
        w, h = box[2] - box[0], box[3] - box[1]
        edit = np.asarray(Image.open(edit_path).convert('RGB').resize((w, h), Image.LANCZOS)).astype(float)
        crop = raw[box[1]:box[3], box[0]:box[2]].astype(float)
        gx0, gy0, gx1, gy1 = GLASS[light]
        out = np.zeros((gy1 - gy0, gx1 - gx0, 4), np.uint8)
        glass = np.array([[crop[centre(x, y)[1], centre(x, y)[0]] for x in range(gx0, gx1)] for y in range(gy0, gy1)])
        mesh = glass.mean(2, keepdims=True); mesh = (mesh - mesh.mean()) / (mesh.std() + 1e-6)
        for j, y in enumerate(range(gy0, gy1)):
            for i, x in enumerate(range(gx0, gx1)):
                cx, cy = centre(x, y)
                out[j, i, :3] = np.clip(edit[cy, cx] * (1 + 0.12 * mesh[j, i]), 0, 255)   # the wire mesh, faintly over the view
                out[j, i, 3] = 255
        dst = f'sprites/door_view_{light}.png'
        Image.fromarray(out).save(dst)
        print('wrote', dst, out.shape[1], 'x', out.shape[0])

if __name__ == '__main__':
    refs() if sys.argv[1:] == ['refs'] else build()
