#!/usr/bin/env python3
"""Ida's talk cues, drawn by code on her own sheets (no new pictures; the owner, Dec 20 2026: "Ida's mouth doesn't
move when she talks").

She wears the brass helmet in every room, so what moves depends on what her sheet shows:

  standing or walking toward us   her face is drawn in the open faceplate: a mouth that opens with her voice
                                  (advkit.sprites.drawn_mouth_overlay, one mouth point per frame, measured at 14x)
  afloat, prone and side-on       the faceplate is turned away and the side port is a grille: her voice shows as
                                  exhaust bubbles breaking from the back of the helmet, more of them the louder she
                                  speaks (a `talk_overlay` whose shapes are 0 to 3 bubbles, placed from the helmet's
                                  copper in each frame)

Side-on or with her back to us on her feet she has no face to move; `character.talk_facing: "camera"` turns her to
us for her own lines, where the mouth is. Each overlay's sidecar (sprites/<name>.json) is its whole `talk_overlay`
block, read by build_adventure.py.

Reads:  sprites/ida_idle.png, ida_walk.png, ida_float.png, ida_swim.png, and the pose sheets in POSE_MOUTHS and
        POSE_VOICES (and their sidecars)
Writes: sprites/ida_idle_mouth.png, ida_walk_mouth.png, ida_float_voice.png, ida_swim_voice.png, <pose>_mouth.png
        and <pose>_voice.png (+ .json each)
Run after build_sprites.py (make.py art does).
"""
import json
import os
import sys

import numpy as np
from scipy import ndimage
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit import sprites as S   # noqa: E402

# the middle of her closed mouth in each frame of the row that faces us (frame pixels)
MOUTHS = {'ida_idle': [(28, 19), (28, 18)],
          'ida_walk': [(33, 19), (31, 19), (36, 19), (33, 19)]}
# polish round 1 (Ground Rule 27: she said 25 lines over poses with a still face): her one-frame pose sheets.
# Toward us, or three-quarters with the faceplate showing, a mouth in the faceplate (frame pixels, measured at 16x);
# underwater with the side port or the back of the helmet toward us, the bubbles as afloat. The poses in the boiler
# room's dry air pocket (the pry, the tin kneels) and the reach on the launch's deck show no face and no water: the
# generator lists them in metadata.lint.pose_mouth.allow
POSE_MOUTHS = {'ida_faceplate': ([(28, 19)], 3), 'ida_press': ([(28, 19)], 3),
               'ida_spanner': ([(32, 18)], 2)}
FROM_BEHIND = {'ida_reach', 'ida_strike_back_up', 'ida_strike_back_mid', 'ida_strike_back_hit'}                 # seen from behind: the bubbles rise off the crown
POSE_VOICES = ['ida_grab_float', 'ida_saw_float', 'ida_dip_float', 'ida_strike_up', 'ida_strike_mid', 'ida_strike_hit', 'ida_kneel', 'ida_reach',
               'ida_strike_back_up', 'ida_strike_back_mid', 'ida_strike_back_hit']   # polish round 2: the blow from behind
BUBBLE, RIM = (226, 246, 255, 255), (150, 200, 226, 255)   # the rooms' bubble particles' pale blue, and its shade
PATCH_W, PATCH_H = 14, 16


def sidecar(name):
    return json.load(open(os.path.join(SCN, 'sprites', f'{name}.json')))


def write(name, sheet, spec):
    Image.fromarray(sheet).save(os.path.join(SCN, 'sprites', f'{name}.png'))
    spec = {'file': f'sprites/{name}.png', **{k: v for k, v in spec.items() if k != 'file'}}
    with open(os.path.join(SCN, 'sprites', f'{name}.json'), 'w') as f:
        json.dump(spec, f, indent=2)
        f.write('\n')
    print(f'  sprites/{name}.png: {sheet.shape[1]}x{sheet.shape[0]}, {spec["shapes"]} shapes, anchors {spec["anchor"]}')


def mouth(name):
    """The mouth in the faceplate on the row that faces us."""
    car = sidecar(name)
    fw, fh, cols = car['frame_width'], car['frame_height'], car['columns']
    row = car['directions'].index('down')
    base = np.asarray(Image.open(os.path.join(SCN, 'sprites', f'{name}.png')).convert('RGBA'))
    sheet, spec = S.drawn_mouth_overlay(base[row * fh:(row + 1) * fh], fw, fh, cols, MOUTHS[name], width=3, shapes=3)
    write(f'{name}_mouth', np.asarray(sheet), {**spec, 'directions': ['down']})


def pose_mouth(name):
    """A mouth in the faceplate of a one-frame pose sheet (its first row)."""
    car = sidecar(name)
    fw, fh, cols = car['frame_width'], car['frame_height'], car['columns']
    base = np.asarray(Image.open(os.path.join(SCN, 'sprites', f'{name}.png')).convert('RGBA'))
    points, width = POSE_MOUTHS[name]
    kw = {'width': 3, 'shapes': 3} if width == 3 else {'width': 2, 'shapes': 3, 'lip_from': 2}
    sheet, spec = S.drawn_mouth_overlay(base[:fh], fw, fh, cols, points * cols, **kw)
    write(f'{name}_mouth', np.asarray(sheet), spec)


def helmet_box(cell):
    """The helmet's copper in a prone frame: the biggest copper piece (left, top, right, bottom)."""
    a = cell[..., 3] > 0
    r, g, b = (cell[..., i].astype(int) for i in range(3))
    copper = a & (r > 140) & (r - b > 70) & (g > 60) & (g < r - 20)
    lab, n = ndimage.label(copper)
    big = lab == (1 + int(np.argmax(ndimage.sum(copper, lab, range(1, n + 1)))))
    ys, xs = np.nonzero(big)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def bubbles(patch, level):
    """`level` exhaust bubbles on a patch whose bottom-right corner is the back of the helmet: one small at the
    valve, then a bigger one above and behind it, then a third higher still. Whole game pixels."""
    out = patch.copy()

    def dot(x, y, size):
        if size == 1:
            out[y, x] = BUBBLE
        elif size == 2:
            out[y:y + 2, x:x + 2] = BUBBLE
            out[y + 1, x + 1] = RIM
        else:                       # a 3x3 ring with a highlight
            out[y:y + 3, x:x + 3] = RIM
            out[y + 1, x + 1] = (0, 0, 0, 0)
            out[y, x] = out[y, x + 2] = out[y + 2, x] = out[y + 2, x + 2] = (0, 0, 0, 0)
            out[y, x + 1] = out[y + 1, x] = BUBBLE
    if level >= 1:
        dot(PATCH_W - 4, PATCH_H - 5, 2)
    if level >= 2:
        dot(PATCH_W - 9, PATCH_H - 10, 3)
        dot(PATCH_W - 3, PATCH_H - 9, 1)
    if level >= 3:
        dot(PATCH_W - 13, PATCH_H - 16, 3)
        dot(PATCH_W - 6, PATCH_H - 14, 2)
    return out


def voice(name, shapes=4):
    """Bubbles from the back of the helmet on a prone sheet: a patch per column, a row per loudness."""
    car = sidecar(name)
    fw, fh, cols = car['frame_width'], car['frame_height'], car['columns']
    base = np.asarray(Image.open(os.path.join(SCN, 'sprites', f'{name}.png')).convert('RGBA'))
    sheet = np.zeros((shapes * PATCH_H, cols * PATCH_W, 4), np.uint8)
    anchors = []
    for c in range(cols):
        cell = base[:fh, c * fw:(c + 1) * fw]
        left, top, right, _ = helmet_box(cell)
        # the patch sits up and behind the helmet's back edge, its foot four pixels into the copper's height; on a
        # sheet seen from behind (her arms up either side of it) straight up off the helmet's crown
        x, y = max(0, left - PATCH_W + 3), max(0, top + 6 - PATCH_H + 8)
        if name in FROM_BEHIND:   # the crown: the highest opaque pixel over the copper's middle
            mid = (left + right) // 2
            crown = int(np.nonzero(cell[:, mid, 3] > 0)[0].min())
            x, y = max(0, mid - PATCH_W // 2), max(0, crown - PATCH_H + 3)
        anchors.append([x, y])
        patch = cell[y:y + PATCH_H, x:x + PATCH_W]
        for k in range(shapes):
            drawn = bubbles(patch, k)
            solid = patch[..., 3] > 0           # never over her own pixels: the bubbles are behind the helmet
            drawn[solid] = patch[solid]
            sheet[k * PATCH_H:(k + 1) * PATCH_H, c * PATCH_W:(c + 1) * PATCH_W] = drawn
    write(f'{name}_voice', sheet, {'frame_width': PATCH_W, 'frame_height': PATCH_H, 'shapes': shapes,
                                   'columns': cols, 'anchor': anchors})


if __name__ == '__main__':
    print("Ida's talk cues:")
    for n in MOUTHS:
        mouth(n)
    for n in ('ida_float', 'ida_swim', *POSE_VOICES):
        voice(n)
    for n in POSE_MOUTHS:
        pose_mouth(n)
