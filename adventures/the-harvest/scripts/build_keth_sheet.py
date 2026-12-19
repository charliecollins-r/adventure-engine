"""The Keth-Vari's sheet (the owner's picture, Dec 10 2026): tall, lean, lilac-grey, shackled, a head taller than the
pilot. Four frames: pacing side-on, facing left into the room (0-2: standing hunched, then a step on each leg), and turned to
face the viewer (3).

    cd adventures/the-harvest && python3 scripts/build_keth_sheet.py

Reads sprites/raw/keth_vari_raw.png (the picture as it came, on pure blue) and writes sprites/caged_prisoner.png:
keyed with advkit.keying (soft edge, despill), each figure cut out (its chain with it), halved and set in a common
cell with its feet on the cell's bottom row and its body centred. first_floor/feeding_station.py draws it at the
scale that makes it HEIGHT game units tall (the pilot is 97: a head taller), loops frames 0-2 (`sequence`) and shows
frame 3 while he talks to it (`frame_when`).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import keying  # noqa: E402

RAW, OUT = 'sprites/raw/keth_vari_raw.png', 'sprites/caged_prisoner.png'
HALF = 0.5          # the picture's figures are about 650 px tall: half that is plenty at about 116 game units
PAD = 4


def figures(path, count):
    rgb = np.array(Image.open(path).convert('RGB'))
    col, alpha = keying.screen_key(rgb)
    sheet = keying.drop_specks(keying.rgba(col, alpha), min_px=60)
    lab, n = ndimage.label(sheet[..., 3] > 40)
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    boxes = ndimage.find_objects(lab)
    keep = sorted((int(i) + 1 for i in np.argsort(sizes)[::-1][:count]), key=lambda i: boxes[i - 1][1].start)
    out = []
    for i in keep:
        ys, xs = boxes[i - 1]
        crop = sheet[ys, xs].copy()
        crop[..., 3] = np.where(lab[ys, xs] == i, crop[..., 3], 0)
        out.append(Image.fromarray(crop, 'RGBA'))
    return out


def main():
    figs = [f.resize((round(f.width * HALF), round(f.height * HALF)), Image.LANCZOS) for f in figures(RAW, 4)]
    mids = []
    for f in figs:
        a = np.array(f)[..., 3].astype(float)
        mids.append((a.sum(0) * np.arange(f.width)).sum() / a.sum())
    half_w = max(max(m, f.width - m) for f, m in zip(figs, mids))
    W, H = int(2 * half_w) + 2 * PAD, max(f.height for f in figs) + PAD
    sheet = Image.new('RGBA', (W * len(figs), H), (0, 0, 0, 0))
    for i, (f, m) in enumerate(zip(figs, mids)):
        sheet.alpha_composite(f, (i * W + round(W / 2 - m), H - f.height))
    sheet.save(OUT, optimize=True)
    print(f'{OUT}: 4 frames of {W}x{H}, figure {max(f.height for f in figs)} px tall')


if __name__ == '__main__':
    main()
