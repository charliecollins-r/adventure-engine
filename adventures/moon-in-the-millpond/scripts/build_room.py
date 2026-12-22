#!/usr/bin/env python3
"""The Moon Fell in the Millpond: the four rooms, from Gemini's raw pictures to the game's 480x270 grid.

    backgrounds/raw/pond.png   the millpond at midnight (scripts/prompts/pond.txt: drawn first, from text with
                               only a true 480x270 room attached for its pixel size, backgrounds/raw/refs/grid_480.png,
                               and the code-drawn blockout backgrounds/raw/refs/pond_blockout.png for the layout)
    backgrounds/raw/mill.png   inside the mill (scripts/prompts/mill.txt, the pond attached for its grid, then
                               refs/mill_blockout.png)
    backgrounds/raw/garden.png Mister Hob's bee garden, left of the pond, and
    backgrounds/raw/race.png   the mill race round the back of the mill, right of it (Dec 17 2026, the owner: two
                               screens felt too small): scripts/prompts/garden.txt and race.txt, each with the pond
                               attached for its grid and palette, then its blockout (refs/garden_blockout.png,
                               refs/race_blockout.png)

Each is read on its own pixel grid, one value per cell (advkit.pixgrid; never averaged), fitted to 480x270 and drawn
back 4x with hard pixels: backgrounds/pond.webp, backgrounds/mill.webp, and the 480x270 game pixels in
backgrounds/source/<room>_low.png for the other art scripts. The heron's signpost gets its notice printed in code,
game pixel by game pixel, with no letters: a heading bar, lines of print and the heron's own footprint as a seal.

The ending picture (backgrounds/raw/ending.png, scripts/prompts/ending.txt) is read the same way into
backgrounds/ending.webp once it exists. Its girl was repainted in Tamsin's new look (Dec 17 2026): a magenta-mask edit,
backgrounds/raw/edits/ending_tamsin.png (scripts/prompts/ending_tamsin.txt, the mask and her model sheet attached), and
again in her Nell-style look on Dec 22 2026 (backgrounds/raw/edits/nell_style/ending_tamsin.png), of which only the box round the girl is taken (advkit.edits.merge, aligned on the unchanged picture), so every other pixel
is the first picture's.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
from advkit import pixgrid as P

GAME = (480, 270)


GIRL_BOX = (492, 310, 662, 640)          # the waving girl in the ending's edit (raw pixels: x0, y0, x1, y1); her cap and hand reach 315


def ending_raw():
    """The ending with the edit's girl merged in (the box round her only; nothing else from the edit)."""
    import numpy as np
    from advkit import edits as E
    orig = P.load(os.path.join(SCN, 'backgrounds/raw/ending.png'))
    # repainted Dec 22 2026 in her Nell-style look (scripts/prompts/nell_style/ending_tamsin.txt, the mask and her
    # walk sheet attached); the Dec 17 edit is kept beside it
    edit_path = os.path.join(SCN, 'backgrounds/raw/edits/nell_style/ending_tamsin.png')
    if not os.path.exists(edit_path):
        return orig
    region = np.zeros(orig.shape[:2], np.uint8)
    x0, y0, x1, y1 = GIRL_BOX
    region[y0:y1, x0:x1] = 1
    out, info = E.merge(orig[..., :3].copy(), P.load(edit_path)[..., :3].copy(), region, feather=0, grow=0)
    assert info['resid'] < 12, info
    print(f"ending: the girl merged from the edit ({info['inliers']} inliers, residual {info['resid']:.1f})")
    return out


def low_of(name):
    raw = ending_raw() if name == 'ending' else P.load(os.path.join(SCN, f'backgrounds/raw/{name}.png'))
    grid = P.grid_of(raw)
    return P.fit(P.sample(raw, *grid), GAME), grid


INK, PRINT, FOOT = (40, 30, 28), (96, 70, 48), (30, 26, 40)

def signpost(img):
    """The heron's notice on the signpost's blank board (game pixels x 88-120, y 193-203): a heading bar, two lines of
    print broken into words, and a three-toed heron footprint for a seal."""
    img = img.copy()
    img[195, 92:106] = INK
    for y, runs in ((198, [(92, 96), (97, 102), (103, 106)]), (200, [(92, 98), (99, 104)])):
        for x0, x1 in runs:
            img[y, x0:x1] = PRINT
    for x, y in ((113, 197), (115, 197), (112, 198), (114, 198), (116, 198), (113, 199), (114, 199), (115, 199),
                 (114, 200), (114, 201)):
        img[y, x] = FOOT
    return img


os.makedirs(os.path.join(SCN, 'backgrounds/source'), exist_ok=True)
for name in ('pond', 'mill', 'garden', 'race'):
    low, grid = low_of(name)
    if name == 'pond':
        low = signpost(low)
    P.save(low, os.path.join(SCN, f'backgrounds/source/{name}_low.png'))
    P.save(P.upscale(low, 4), os.path.join(SCN, f'backgrounds/{name}.webp'))
    print(f'wrote backgrounds/{name}.webp ({GAME[0] * 4}x{GAME[1] * 4}) from a {grid[0]:.3f}-pixel grid')

if os.path.exists(os.path.join(SCN, 'backgrounds/raw/ending.png')):
    low, grid = low_of('ending')
    P.save(P.upscale(low, 4), os.path.join(SCN, 'backgrounds/ending.webp'))
    print(f'wrote backgrounds/ending.webp from a {grid[0]:.3f}-pixel grid')
