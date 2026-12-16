#!/usr/bin/env python3
"""The Moon Fell in the Millpond: the two rooms, from Gemini's raw pictures to the game's 320x180 grid.

    backgrounds/raw/pond.png   the millpond at midnight (scripts/prompts/pond.txt, the code-drawn blockout
                               backgrounds/raw/refs/pond_blockout.png attached for the layout and the pixel size)
    backgrounds/raw/mill.png   inside the mill (scripts/prompts/mill.txt, refs/mill_blockout.png)

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged), fitted to 320x180 and drawn
back 6x with hard pixels: backgrounds/pond.webp, backgrounds/mill.webp, and the 320x180 game pixels in
backgrounds/source/<room>_low.png for the other art scripts. The heron's signpost gets its notice printed in code,
game pixel by game pixel, with no letters: a heading bar, lines of print and the heron's own footprint as a seal.

The ending picture (backgrounds/raw/ending.png, scripts/prompts/ending.txt) is read the same way into
backgrounds/ending.webp once it exists.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import pixgrid as P

GAME = (320, 180)


def low_of(name):
    raw = P.load(os.path.join(SCN, f'backgrounds/raw/{name}.png'))
    grid = P.grid_of(raw)
    return P.fit(P.sample(raw, *grid), GAME), grid


INK, PRINT, FOOT = (40, 30, 28), (96, 70, 48), (30, 26, 40)

def signpost(img):
    """The heron's notice on the signpost's blank board (game pixels x 59-77, y 128-136): a heading bar, two lines of
    print broken into words, and a three-toed heron footprint for a seal."""
    img = img.copy()
    img[130, 61:71] = INK
    for y, runs in ((132, [(61, 64), (65, 69), (70, 72)]), (134, [(61, 66), (67, 70)])):
        for x0, x1 in runs:
            img[y, x0:x1] = PRINT
    for x, y in ((74, 132), (73, 133), (74, 133), (75, 133), (74, 134)):
        img[y, x] = FOOT
    return img


os.makedirs(os.path.join(SCN, 'backgrounds/source'), exist_ok=True)
for name in ('pond', 'mill'):
    low, grid = low_of(name)
    if name == 'pond':
        low = signpost(low)
    P.save(low, os.path.join(SCN, f'backgrounds/source/{name}_low.png'))
    P.save(P.upscale(low, 6), os.path.join(SCN, f'backgrounds/{name}.webp'))
    print(f'wrote backgrounds/{name}.webp ({GAME[0] * 6}x{GAME[1] * 6}) from a {grid[0]:.3f}-pixel grid')

if os.path.exists(os.path.join(SCN, 'backgrounds/raw/ending.png')):
    low, grid = low_of('ending')
    P.save(P.upscale(low, 6), os.path.join(SCN, 'backgrounds/ending.webp'))
    print(f'wrote backgrounds/ending.webp from a {grid[0]:.3f}-pixel grid')
