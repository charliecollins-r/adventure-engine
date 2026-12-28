#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: Amos's fingertips without the key's violet. Run from anywhere (make.py art runs it after
build_deeds.py, once every sheet of his is drawn).

First-room panel round 3 (Dec 27 2026, the Polish Lead): at 200% the idle frame showed blue-violet pixels at the tips
of both hands, the blue screen's blend read into the cells at the knuckles' edge. `advkit.sprites.no_key_blue` (in
build_sprites.py's save) takes the bright key blue off his outline; these are darker, a violet (blue ahead of red,
red ahead of green) that the navy coat never is (its green is above its red). Each such pixel touching his skin, in
the lower 60% of a frame (his hands; never the face, where the beard's blue-grey shading is drawn on purpose), and not
beside the beard's light grey, takes the darkest of its own non-blue neighbours: the hand's shadow or its outline.
Whole game pixels, colours already in the frame, nothing resampled; a second run changes nothing.

Reads and writes: sprites/keeper_*.png (frames from each sheet's sidecar, sprites/keeper_*.json)
"""
import glob, json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
os.chdir(SCN)


def near(mask, r):
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            sh = np.zeros_like(mask)
            ys = slice(max(dy, 0), mask.shape[0] + min(dy, 0)); yd = slice(max(-dy, 0), mask.shape[0] + min(-dy, 0))
            xs = slice(max(dx, 0), mask.shape[1] + min(dx, 0)); xd = slice(max(-dx, 0), mask.shape[1] + min(-dx, 0))
            sh[ys, xs] = mask[yd, xd]
            out |= sh
    return out


def clean_frame(f):
    """f: one frame, RGBA uint8 (changed in place). Returns how many pixels were recoloured."""
    rgb = f[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    op = f[..., 3] > 0
    if not op.any():
        return 0
    ys = np.nonzero(op.any(1))[0]
    low = np.zeros_like(op)
    low[ys[0] + int((ys[-1] - ys[0]) * 0.4):] = True
    skin = op & (r > g + 15) & (g > b) & (r > 120)
    beard = op & (r > 150) & (g > 150) & (b > 150)
    violet = op & (b > r + 8) & (b > g + 8) & (r > g)
    bad = violet & near(skin, 1) & ~near(beard, 2) & low
    keep = op & ~(b > r + 8)                      # neighbours to take a colour from: nothing blue
    n = 0
    for y, x in zip(*np.nonzero(bad)):
        best = None
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if (dy or dx) and 0 <= yy < f.shape[0] and 0 <= xx < f.shape[1] and keep[yy, xx]:
                    c = rgb[yy, xx]
                    if best is None or c.sum() < best.sum():
                        best = c
        if best is not None:
            f[y, x, :3] = best
            n += 1
    return n


def main():
    total = 0
    for path in sorted(glob.glob('sprites/keeper_*.png')):
        side = path[:-4] + '.json'
        if not os.path.exists(side):
            continue
        meta = json.load(open(side, encoding='utf-8'))
        img = np.array(Image.open(path).convert('RGBA'))
        fw, fh = meta['frame_width'], meta['frame_height']
        n = 0
        for row in range(img.shape[0] // fh):
            for col in range(img.shape[1] // fw):
                cell = img[row * fh:(row + 1) * fh, col * fw:(col + 1) * fw]
                while True:              # a recoloured tip can bring the next violet pixel up against skin
                    k = clean_frame(cell)
                    n += k
                    if not k:
                        break
        if n:
            Image.fromarray(img).save(path, optimize=True)
            print(f'{path}: {n} fingertip pixels')
        total += n
    print(f'{total} pixels recoloured')


if __name__ == '__main__':
    main()
