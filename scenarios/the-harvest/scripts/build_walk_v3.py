"""The pilot's six-frame walk on the standard method (the agent guide, "Walking: the standard method (Gus, Isolation)").

    cd scenarios/the-harvest && python3 scripts/build_walk_v3.py
    python3 scripts/clean_player_sprites.py && python3 scripts/build_talk_sheet.py && python3 scripts/build_helmet_anchors.py

Reads the owner's Gemini sheets in sprites/raw/walk_v3/ (runbook https://claude.ai/artifact/NPyztc3jJ9auecQ44Q2ufp;
references from build_walk_refs_v3.py): each two rows of three figures on pure blue, read left to right, top row first.
  side_try2.png    walking right: stride with the near (lighter, knee-patched) leg in front, pass, far leg reaching,
                   stride with the far leg in front, pass, near leg reaching. The legs alternate, so frame 0 (near-leg
                   stride) and frame 3 (far-leg stride) are the two foot plants the engine's footsteps land on.
  front_try2.png   walking toward the camera ("down"); frames 2 and 5 came back with darker trousers: tone_like().
  back_try1.png    walking away ("up").
Writes sprites/source/character_walk.png: 6 columns x 3 rows (right, down, up; left is the mirrored right) of 300x410
cells, which clean_player_sprites.py turns into sprites/character_walk.png.

Per sheet (like Gus's build_gus.py): key the blue (advkit.keying), cut the six figures, scale every frame to ONE
height, the idle figure he stops on (276 px side, 281 px front and back), so idle, talk, standup and the helmet line
up, and place each with its head and shoulders where the idle's are (he doesn't jump sideways when he sets off or
stops) and its lowest pixel, the planted foot, on the ground row: feet on the floor, head still. Each frame is scaled
on its own (by 0.80 to 0.84) because Gemini drew each sheet's bottom row with legs about 4% longer than the top row's
(the head and torso are the same size in all six): one factor per sheet made his head sink over frames 0-2 and rise
over 3-5, a once-a-cycle limp of 14 px. The difference in head size this leaves is under 1 px on screen.
"""
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import keying  # noqa: E402
from advkit.sprites import steps  # noqa: E402

RAW = 'sprites/raw/walk_v3/'
FW, FH, GROUND = 300, 410, 405
UPPER_X = 159          # the idle frames' head-and-shoulders centre, in cell px
COLUMNS = 6
SHEETS = [             # (raw sheet, the idle figure height it matches in cell px, frame order, frames to tone-match)
    ('side_try2', 276, [0, 1, 2, 3, 4, 5], []),
    ('front_try2', 281, [0, 1, 2, 3, 4, 5], [2, 5]),
    ('back_try1', 281, [0, 1, 2, 3, 4, 5], []),
]


def key(path):
    """Alpha from how far blue rises above the other channels, then pull the blue out of the edge pixels."""
    rgb = np.asarray(Image.open(path).convert('RGB'))
    return keying.drop_specks(keying.rgba(*keying.screen_key(rgb, soft=(150, 70), despill_lead=0.15)), min_px=60)


def figures(rgba):
    """The six figures in reading order: the sheet is a 3 x 2 grid, so each cell holds one figure (its biggest piece
    plus any sizeable piece of it the key split off, such as a hand), cut out on its own."""
    H, W = rgba.shape[:2]
    out = []
    for i in range(6):
        r, c = divmod(i, 3)
        sub = rgba[r * H // 2:(r + 1) * H // 2, c * W // 3:(c + 1) * W // 3]
        a = sub[..., 3] > 128
        lab, n = ndimage.label(ndimage.binary_closing(a, np.ones((5, 5), bool)), np.ones((3, 3), bool))
        sizes = ndimage.sum(a, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes >= max(400, 0.02 * sizes.max())
        own = keep[lab]
        ys, xs = np.nonzero(own)
        part = sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
        part[..., 3] = np.where(own[ys.min():ys.max() + 1, xs.min():xs.max() + 1], part[..., 3], 0)
        out.append(part)
    return out


def trousers(f):
    """The trouser pixels: below the tunic's hem and above the boots, not skin (a hand that hangs past the hem)."""
    al = f[..., 3] > 200
    ys = np.nonzero(al.any(1))[0]
    top, h = ys.min(), ys.max() - ys.min() + 1
    band = np.zeros(al.shape, bool)
    band[top + int(0.66 * h):top + int(0.90 * h)] = True
    r, g, b = (f[..., i].astype(int) for i in range(3))
    return al & band & ~(r > g + 25)


def tone_like(f, refs):
    """Bring a stray frame's trousers to the other frames' colour: each channel scaled by the ratio of the reference
    frames' trouser mean to this frame's, across the whole lower body (boots too), keeping the shading."""
    src = f[trousers(f)][:, :3].astype(float).mean(0)
    tgt = np.mean([g[trousers(g)][:, :3].astype(float).mean(0) for g in refs], axis=0)
    out = f.copy()
    al = f[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    lower = np.zeros(al.shape, bool)
    lower[ys.min() + int(0.64 * (ys.max() - ys.min())):] = True
    r, g, b = (f[..., i].astype(int) for i in range(3))
    m = al & lower & ~(r > g + 25)
    out[m, :3] = np.clip(f[m, :3].astype(float) * (tgt / np.maximum(src, 1)), 0, 255).astype(np.uint8)
    return out


def place(fig, scale):
    """Scale, then into a 300x410 cell: head and shoulders at the idle's centre, the lowest pixel on the ground row."""
    im = Image.fromarray(fig, 'RGBA')
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    a = np.asarray(im)[..., 3] > 128
    ys, xs = np.nonzero(a)
    top, bot = ys.min(), ys.max()
    ux = np.nonzero(a[top:top + int((bot - top) * 0.45)])[1].mean()
    cell = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    cell.paste(im, (round(UPPER_X - ux), GROUND - bot), im)
    return cell


def main():
    sheet = Image.new('RGBA', (FW * COLUMNS, FH * len(SHEETS)), (0, 0, 0, 0))
    for row, (name, height, order, stray) in enumerate(SHEETS):
        figs = figures(key(RAW + name + '.png'))
        good = [f for i, f in enumerate(figs) if i not in stray]
        figs = [tone_like(f, good) if i in stray else f for i, f in enumerate(figs)]
        scales = [height / f.shape[0] for f in figs]
        for col, i in enumerate(steps(order, COLUMNS)):
            sheet.alpha_composite(place(figs[i], scales[i]), (col * FW, row * FH))
        print(f'{name}: frames {order}, scale {min(scales):.3f} to {max(scales):.3f}' + (f', toned {stray}' if stray else ''))
    os.makedirs('sprites/source', exist_ok=True)
    sheet.save('sprites/source/character_walk.png', optimize=True)
    print('sprites/source/character_walk.png', sheet.size)


if __name__ == '__main__':
    main()
