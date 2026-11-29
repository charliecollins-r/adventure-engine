"""The player's 8-frame walk cycles, from the owner's Gemini sheets (prompts: https://claude.ai/artifact/Kef2CWvJ1L8t5NwdNqTrfe).

    cd scenarios/the-harvest && python3 scripts/build_walk_v2.py
    python3 scripts/clean_player_sprites.py && python3 scripts/build_helmet_sheets.py && python3 scripts/build_talk_sheet.py

Reads sprites/raw/walk_v2/{side,front,back}.webp: each a 4 x 2 grid of 8 walk frames on flat blue, in cycle order
(reading order). Writes sprites/source/character_walk.png: 8 columns x 3 rows of 300x410 cells, rows facing right,
toward the camera ("down") and away ("up"), which clean_player_sprites.py turns into sprites/character_walk.png.

Per sheet: key the blue, find the 8 figures, scale them all by ONE factor so the figure is as tall as the idle frame
he stops on (the walk's bob survives), place each so its upper body (head and shoulders) sits where the idle's does
(he doesn't jump when he sets off or stops), and put its lowest pixel, the planted foot, on the ground row.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

FW, FH, GROUND = 300, 410, 405
UPPER_X = 159          # the idle frames' head-and-shoulders centre, in cell px
SHEETS = [             # (raw sheet, the idle figure height it should match, in cell px)
    ('side', 276),
    ('front', 282),
    ('back', 282),
]


def key(rgb):
    """Alpha from how far blue rises above the other channels, then pull the blue out of the edge pixels."""
    r, g, b = [rgb[..., i].astype(np.float32) for i in range(3)]
    lead = b - np.maximum(r, g)
    alpha = np.clip((150 - lead) / 70, 0, 1)                 # flat #0000FF (lead ~250) -> 0, the figure (lead < 80) -> 1
    b2 = np.where(lead > 0, np.maximum(r, g) + lead * 0.15, b)   # despill: edge pixels lose the blue cast
    out = np.dstack([r, g, b2, alpha * 255]).clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def figures(im):
    """The 8 biggest figures, in reading order, each cut out on its own (nothing of a neighbour)."""
    rgba = np.asarray(im)
    a = rgba[..., 3] > 128
    lab, n = ndimage.label(ndimage.binary_closing(a, np.ones((5, 5), bool)), np.ones((3, 3), bool))
    sizes = ndimage.sum(a, lab, range(1, n + 1))
    keep = list(np.argsort(sizes)[::-1][:8] + 1)
    slices = ndimage.find_objects(lab)
    mid = im.height / 2
    keep.sort(key=lambda k: (slices[k - 1][0].start > mid, slices[k - 1][1].start))
    out = []
    for k in keep:
        sl = slices[k - 1]
        part = rgba[sl].copy()
        part[..., 3] = np.where(lab[sl] == k, part[..., 3], 0)
        out.append(Image.fromarray(part, 'RGBA'))
    return out


def place(fig, scale):
    w, h = round(fig.width * scale), round(fig.height * scale)
    fig = fig.resize((w, h), Image.LANCZOS)
    a = np.asarray(fig)[..., 3] > 128
    ys, xs = np.nonzero(a)
    top, bot = ys.min(), ys.max()
    ux = np.nonzero(a[top:top + int((bot - top) * 0.45)])[1].mean()
    cell = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    cell.paste(fig, (round(UPPER_X - ux), GROUND - bot), fig)
    return cell


sheet = Image.new('RGBA', (FW * 8, FH * len(SHEETS)), (0, 0, 0, 0))
for row, (name, height) in enumerate(SHEETS):
    im = key(np.asarray(Image.open(f'sprites/raw/walk_v2/{name}.webp').convert('RGB')))
    figs = figures(im)
    assert len(figs) == 8, f'{name}: found {len(figs)} figures'
    scale = height / float(np.median([f.height for f in figs]))
    for col, fig in enumerate(figs):
        sheet.alpha_composite(place(fig, scale), (col * FW, row * FH))
    print(f'{name}: 8 frames, scale {scale:.3f}')
sheet.save('sprites/source/character_walk.png', optimize=True)
print('sprites/source/character_walk.png', sheet.size)
