"""The pilot's owner-drawn pose sheets (Dec 10 2026), keyed and cut to his walk sheet's cells and size.

    cd adventures/the-harvest && python3 scripts/build_pilot_poses.py

  sprites/raw/leap_fall_raw.png  → sprites/character_crouch.png (crouched at the edge), character_leap.png (the leap,
                                   his arms out) and character_fall.png (2 frames: falling with his arms up, tumbling
                                   back): the gap death's sprite sets `crouch`, `leap` and `fall` (first_floor/game.py),
                                   one traverse each
  sprites/raw/hook_climb_raw.png → sprites/character_hook_climb.png  (3 frames: crouched with his hands up, reaching
                                   high, standing with the carcass hook): the hook pickup's play_pose in the morgue

Each figure is keyed off the blue screen (advkit.keying: soft edge, despill), cut out, scaled to his true size and set
in a 300x410 cell like his walk sheet's (character.frame_width/height, drawn at the character's scale 0.35): feet on
the cell's bottom row (y 405, the walk sheet's), centred on the figure's middle. The size: the hook sheet's last frame
stands upright, so its height is matched to the walk sheet's standing figure (276 px); the leap sheet has no standing
frame, so its scale is the head's width against the walk sheet's (56 px), which puts the crouch at 89% of his height.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import keying  # noqa: E402

CELL_W, CELL_H, FEET_Y = 300, 410, 405
WALK_H, WALK_HEAD_W = 276, 56          # the walk sheet's standing figure (sprites/character_walk.png, right row)


def figures(path, count):
    """The keyed sheet's `count` biggest figures, left to right, as tight RGBA images."""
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
        crop[..., 3] = np.where(lab[ys, xs] == i, crop[..., 3], 0)    # only this figure (no neighbour's edge)
        out.append(Image.fromarray(crop, 'RGBA'))
    return out


def head_width(img, rows=60):
    """The widest of the figure's top `rows` rows (the head, above the shoulders)."""
    a = np.array(img)[..., 3] > 128
    top = np.nonzero(a.any(1))[0][0]
    return max(int(r.sum()) for r in a[top:top + rows])


def cells(figs, scale):
    out = Image.new('RGBA', (CELL_W * len(figs), CELL_H), (0, 0, 0, 0))
    for i, f in enumerate(figs):
        f = f.resize((round(f.width * scale), round(f.height * scale)), Image.LANCZOS)
        a = np.array(f)[..., 3].astype(float)
        cx = (a.sum(0) * np.arange(f.width)).sum() / a.sum()     # the figure's middle (alpha-weighted)
        x = round(CELL_W / 2 - cx)
        y = FEET_Y - f.height
        if y < 0 or x < 0 or x + f.width > CELL_W:
            raise ValueError(f'frame {i} ({f.size}) does not fit a {CELL_W}x{CELL_H} cell')
        out.alpha_composite(f, (i * CELL_W + x, y))
    return out


def main():
    leap = figures('sprites/raw/leap_fall_raw.png', 4)
    s = WALK_HEAD_W / head_width(leap[0], rows=52)    # the crouch's head, above its shoulders (they start at row 55)
    cells(leap[:1], s).save('sprites/character_crouch.png', optimize=True)
    cells(leap[1:2], s).save('sprites/character_leap.png', optimize=True)
    cells(leap[2:], s).save('sprites/character_fall.png', optimize=True)
    print(f'sprites/character_crouch.png, character_leap.png, character_fall.png: 1, 1 and 2 frames, scale {s:.3f} (head width), '
          f'crouch {leap[0].height * s:.0f} px of {WALK_H}')
    hook = figures('sprites/raw/hook_climb_raw.png', 3)
    s = WALK_H / hook[2].height
    cells(hook, s).save('sprites/character_hook_climb.png', optimize=True)
    print(f'sprites/character_hook_climb.png: 3 frames, scale {s:.3f} (standing frame to {WALK_H} px)')


if __name__ == '__main__':
    main()
