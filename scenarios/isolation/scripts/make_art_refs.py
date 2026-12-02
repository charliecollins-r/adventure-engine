#!/usr/bin/env python3
"""True-size reference pictures for the review panel's picture asks (the doc's "Pictures still needed").

Each one is a room painting with the people the new art must match pasted in at their exact game size
and spot, so Gemini sees how big to draw. Run from the scenario folder (after build_props.py and build_gus.py):

  art_refs/ref_p1_marsh_style.png        the yard and the pipe chase side by side: the style to match for the ending painting
  art_refs/ref_p2_gus_true_size.png      the yard with Gus at his standing size (until the ending painting exists)
  art_refs/ref_p3_caught_true_size.png   the cell at night with Gus at his size, standing by the bunk
  art_refs/ref_p4_guards_true_size.png   the showers with Gus in front and Dunleavy behind the bars at the guards' size
  art_refs/ref_p5_dunleavy_true_size.png the yard with Dunleavy just outside the gate (no mesh) and Gus, both at size
  art_refs/ref_p6_drone_true_size.png    the yard with the drone hovering over the cage at its size
"""
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import build_props as bp

OUT = 'art_refs'
GAME = 5                         # one game pixel is 5 pixels of a 1920x1080 painting

def room(name):
    return Image.open(f'backgrounds/{name}.webp').convert('RGBA')

def frame(sheet, fw, fh, col=0, row=0):
    s = Image.open(f'sprites/{sheet}.png').convert('RGBA')
    return s.crop((col * fw, row * fh, col * fw + fw, row * fh + fh))

def trim(img):
    box = img.getbbox()
    return img.crop(box) if box else img

def put(bg, sprite, feet_x, feet_y):
    """Paste a game-pixel sprite with its feet (bottom-centre) at feet_x, feet_y in game pixels."""
    s = trim(sprite)
    s = s.resize((s.width * GAME, s.height * GAME), Image.NEAREST)
    bg.alpha_composite(s, (int(feet_x * GAME - s.width / 2), int(feet_y * GAME - s.height)))

def gus():
    return frame('gus_idle', 55, 99)

def gus_at(bg, x960, y720):
    """Gus at a view's character spot (960x720 coordinates)."""
    put(bg, gus(), x960 / 2.5, y720 * 216 / 720)

def dunleavy_plain(height):
    """Dunleavy's standing frame from the Step 25 sheet, keyed and shrunk to `height` game px, no mesh."""
    f = bp.dunleavy_frames()[1]
    f = bp.shrink(f, height / f.shape[0])
    return Image.fromarray(bp.palette([f], 24)(f), 'RGBA')

def save(img, name):
    img.convert('RGB').save(f'{OUT}/{name}.png')
    print(f'{OUT}/{name}.png', img.size)

def main():
    os.makedirs(OUT, exist_ok=True)

    yard, chase = room('yard'), room('chase')
    both = Image.new('RGBA', (1920, 540))
    both.alpha_composite(yard.resize((960, 540), Image.NEAREST), (0, 0))
    both.alpha_composite(chase.resize((960, 540), Image.NEAREST), (960, 0))
    save(both, 'ref_p1_marsh_style')

    r = room('yard'); gus_at(r, 430, 640); save(r, 'ref_p2_gus_true_size')

    r = room('cell_night'); gus_at(r, 620, 660); save(r, 'ref_p3_caught_true_size')

    r = room('showers')
    put(r, dunleavy_plain(bp.GUARDS['dunleavy'][2]), 340, 207)
    gus_at(r, 560, 650)
    save(r, 'ref_p4_guards_true_size')

    r = room('yard')
    put(r, dunleavy_plain(bp.DUN_H), *bp.DUN_FEET)
    gus_at(r, 430, 640)
    save(r, 'ref_p5_dunleavy_true_size')

    r = room('yard')
    d = frame('drone', 34, 29)
    put(r, d, bp.SOCK_AT[0], 1 + 29)
    save(r, 'ref_p6_drone_true_size')

if __name__ == '__main__':
    main()
