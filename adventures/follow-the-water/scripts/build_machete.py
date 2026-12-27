#!/usr/bin/env python3
"""The machete in its scabbard on her left hip once she has buckled it on (polish round 1: "I pick up the machete,
scabbard and all, and buckle it on" showed nothing on any of her sets, and the blade came from nowhere in each chop).
Drawn by code in whole game pixels (no new pictures): a leather scabbard with the machete's own brown grip standing
out of it, worn as a wearable (`slot: "hip"`, `anchor: "hip"`) on her idle, walk and talk sets, the torch carry sets and the
three-quarter pose sets (POSES, read as facing us: `wear_facing`) and (polish round 9) her side-on kneel and half
crouch (a picture of their own, `wear_pose`); a chop has no hip point, so the blade in her hand there is the only
machete on screen.

sprites/machete_worn_kneel.png  kneeling or half crouched, side-on: at the back of her belt, angled down over her seat
sprites/<kneel prop>_worn.png   the pose props' kneel and crouch sheets with it baked in (KNEEL_PROPS; + .json)

sprites/machete_worn.png        facing us: on her left hip's edge (our right), angled out along the thigh, the grip above the belt
sprites/machete_worn_back.png   from behind: the same on our left
sprites/machete_worn_side.png   side-on: on the far hip, drawn under her (`behind`): the tip behind her seat
scripts/machete_worn.json       the pictures' pivots and each set's `hip` point per row and column, measured here on
                                every frame (the belt's foot over the trousers' near edge), read by build_adventure.py
Run from the adventure folder after build_sprites.py (make.py art does).
"""
import json

import numpy as np
from PIL import Image

INK, GRIP, GRIP_LIT = (24, 20, 30), (78, 40, 22), (126, 70, 38)
LEATHER, LEATHER_LIT, MOUTH = (74, 46, 28), (118, 78, 44), (44, 28, 18)


def scabbard(length=14, grip=5, slant=5):
    """Facing us: 4 px wide, the grip `grip` rows over a mouth row, then the sheath `length` rows to a point, its tip
    swung out a pixel every `slant` rows (polish round 2, the Polish Lead: the old one, 20 rows straight down from the
    buckle near her middle, read as a strap at the crotch; now it is shorter, hangs from the hip's edge and angles out
    along her thigh as a sheath on a belt does)."""
    h = grip + 1 + length
    w = 4 + (length - 1) // slant
    a = np.zeros((h, w, 4), np.uint8)

    def px(y, x, c):
        a[y, x, :3], a[y, x, 3] = c, 255
    px(0, 1, INK); px(0, 2, INK)
    for y in range(1, grip):
        px(y, 1, GRIP_LIT); px(y, 2, GRIP)
    for x in range(4):
        px(grip, x, MOUTH)
    for y in range(grip + 1, h):
        k = y - grip - 1
        d = k // slant
        if k < length - 3:
            px(y, d, INK); px(y, d + 1, LEATHER_LIT); px(y, d + 2, LEATHER); px(y, d + 3, INK)
        elif k < length - 1:
            px(y, d + 1, LEATHER_LIT); px(y, d, INK); px(y, d + 2, INK)
        else:
            px(y, d + 1, INK)
    return a, [2.0, grip + 0.5]


def trousers(f):
    rgb = f[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (f[..., 3] > 0) & (g >= r) & (g > b) & (g > 40) & (g < 120)


def hip(f, way):
    """Her left hip on one frame: the first row under the belt with trousers across it, at the trousers' edge on her
    left (our right facing us, our left from behind, the back edge side-on)."""
    H = f.shape[0]
    a = f[..., 3] > 0
    if way == 'right':
        # side-on (the empty picture): the belt's row on the trousers' back edge, for the lint and the point's sake
        top = int(np.nonzero(a.any(1))[0][0])
        y = SIDE_BELT + top - SIDE_TOP
        xs = np.nonzero(trousers(f)[y + 2:y + 6].any(0))[0]
        return [float(xs.min()) + 0.5, float(y)]
    tr = trousers(f)
    full = tr[int(H * 0.45):int(H * 0.7)].sum(1).max()
    for y in range(int(H * 0.38), int(H * 0.6)):
        xs = np.nonzero(tr[y])[0]
        # the trousers' first full row: over half their widest row (the shirt's few teal-green cells don't count)
        if len(xs) >= 0.55 * full:
            # on the hip's outer edge (polish round 2: 1.5 px inside it, the sheath read as hanging at her middle)
            if way == 'down':
                return [float(xs.max()) - 0.5, float(y)]
            if way == 'up':
                return [float(xs.min()) + 0.5, float(y)]
            return [float(xs.min()) + 0.5, float(y)]
    raise AssertionError('no belt found')


def points(name, fw, fh, directions):
    im = np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA'))
    cols = im.shape[1] // fw
    return [[hip(im[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw], d) for c in range(cols)] for r, d in enumerate(directions)]


_side = np.asarray(Image.open('sprites/nell_idle.png').convert('RGBA'))[89:178, 0:45]
SIDE_TOP, SIDE_BELT = int(np.nonzero((_side[..., 3] > 0).any(1))[0][0]), 36
front, front_p = scabbard()


def far_sheath(length=20, back=13, forward=2):
    """Side-on, drawn facing right: the sheath on her far hip, its mouth at the belt `forward` pixels in front of the
    hip point and its tip `back` pixels behind, `length` rows down. Drawn under her (the side picture's `behind`), so
    only the tip that pokes out behind her seat and between her arm and thigh shows, frame by frame (the first-room
    panel: "the buckled machete pops off when she faces left"; the empty side picture had it vanish side-on both ways,
    and a slung scabbard drawn over her read as a stick across her, polish round 1)."""
    w = back + 4
    a = np.zeros((length, w, 4), np.uint8)

    def px(y, x, c):
        a[y, x, :3], a[y, x, 3] = c, 255
    for y in range(length):
        d = w - 4 - round(y * back / (length - 1))
        if y < length - 3:
            px(y, d, INK); px(y, d + 1, LEATHER); px(y, d + 2, LEATHER_LIT); px(y, d + 3, INK)
        elif y < length - 1:
            px(y, d, INK); px(y, d + 1, LEATHER); px(y, d + 2, INK)
        else:
            px(y, d + 1, INK)
    return a, [w - 2.0 - forward, 0.5]


# side-on her left hip is the far one: the sheath drawn behind her (`behind`), only its tip showing past her body
side, side_p = far_sheath()
back = front[:, ::-1].copy()
back_p = [front.shape[1] - front_p[0], front_p[1]]
Image.fromarray(front).save('sprites/machete_worn.png')
Image.fromarray(back).save('sprites/machete_worn_back.png')
Image.fromarray(side).save('sprites/machete_worn_side.png')
SETS = {'idle': ('nell_idle', ['down', 'right', 'up']), 'walk': ('nell_walk', ['right', 'down', 'up']),
        'talk': ('nell_talk', ['down']), 'idle_torch': ('nell_idle_torch', ['right']),
        'walk_torch': ('nell_walk_torch', ['right'])}
# polish round 8 (the Polish Lead: the scabbard blinked out for every gesture): her pose sets drawn three-quarter on to
# us (a side-on set's one row, but her left hip shows at the trousers' far edge as it does facing us) get a hip point
# too, read as facing us (sprite set `wear_facing: "down"`, so the front picture is drawn). The side-on poses (kneel,
# crouch, the half reach, flinch, recoil, the clap) keep none, as side-on idle draws none; the chops have the blade in her hand.
POSES = {'drink': ('nell_drink_r', 37, 88), 'eat': ('nell_eat', 73, 84), 'hand_out': ('nell_hand_out', 74, 87),
         'reach': ('nell_reach', 45, 92), 'mirror': ('nell_mirror_r', 73, 84), 'torch': ('nell_torch_r', 74, 87),
         'wave': ('nell_wave', 51, 92)}
# polish round 9 (the Polish Lead: "the side-on kneels drop the scabbard she was just wearing"): side-on her left hip
# is the far one, but kneeling or half crouched her seat is turned to us and the sheath shows at the back of her belt,
# its grip up over the belt and the sheath angled down and back over her seat. A picture of its own (the wearable's
# `poses.kneel`, drawn facing right and mirrored for left) on a `hip` point at the belt's back edge, for her kneel and
# half crouch sets (`wear_pose: "kneel"`), and baked into the pose props' sheets that stand in for her kneeling
# (KNEEL_PROPS: `<sheet>_worn.png`; every one of them is played only after she has the machete)
kneel_pic, kneel_p = scabbard(length=11, grip=4, slant=2)
kneel_pic = kneel_pic[:, ::-1].copy()
kneel_p = [kneel_pic.shape[1] - kneel_p[0], kneel_p[1]]
Image.fromarray(kneel_pic).save('sprites/machete_worn_kneel.png')


def kneel_hip(f):
    """The back of her belt on a side-on kneel or crouch facing right: the first row with trousers across it, three
    pixels in from her back edge."""
    tr, a = trousers(f), f[..., 3] > 0
    y = next(y for y in range(f.shape[0]) if tr[y].sum() >= 4)
    return [float(np.nonzero(a[y])[0].min()) + 2.5, float(y)]


KNEEL_SETS = {'kneel': ('nell_kneel', 64), 'crouch': ('nell_crouch_r', 35)}
KNEEL_PROPS = ('nell_kneel_r', 'nell_kneel_torch_r', 'nell_kneel_leaves_r', 'nell_kneel_ocote_r', 'nell_kneel_ocote_lit_r',
               'nell_kneel_lighter_r', 'nell_kneel_lighter_spark_r', 'nell_crouch_r')
for name in KNEEL_PROPS:
    meta = json.load(open(f'sprites/{name}.json'))
    sheet = np.asarray(Image.open(f'sprites/{name}.png').convert('RGBA'))
    fw = meta['frame_width']
    im = Image.fromarray(sheet)
    for c in range(sheet.shape[1] // fw):
        x, y = kneel_hip(sheet[:, c * fw:(c + 1) * fw])
        im.alpha_composite(Image.fromarray(kneel_pic), (int(round(c * fw + x - kneel_p[0])), int(round(y - kneel_p[1]))))
    im.save(f'sprites/{name}_worn.png')
    with open(f'sprites/{name}_worn.json', 'w') as f:
        json.dump({**meta, 'file': f'sprites/{name}_worn.png'}, f, indent=2)
        f.write('\n')
out = {'wearable': {'slot': 'hip', 'sprite_file': 'sprites/machete_worn.png', 'frame_width': front.shape[1],
                    'frame_height': front.shape[0], 'anchor': 'hip', 'pivot': front_p,
                    'side': {'sprite_file': 'sprites/machete_worn_side.png', 'frame_width': side.shape[1],
                             'frame_height': side.shape[0], 'pivot': side_p, 'behind': True},
                    'back': {'sprite_file': 'sprites/machete_worn_back.png', 'frame_width': back.shape[1],
                             'frame_height': back.shape[0], 'pivot': back_p},
                    'poses': {'kneel': {'sprite_file': 'sprites/machete_worn_kneel.png', 'frame_width': kneel_pic.shape[1],
                                        'frame_height': kneel_pic.shape[0], 'pivot': kneel_p}},
                    'auto_equip': True},
       'hip': {**{k: points(n, 45, 89, d) for k, (n, d) in SETS.items()},
               **{k: points(n, fw, fh, ['down']) for k, (n, fw, fh) in POSES.items()},
               **{k: [[kneel_hip(np.asarray(Image.open(f'sprites/{n}.png').convert('RGBA'))[:, :fw])]]
                  for k, (n, fw) in KNEEL_SETS.items()}}}
with open('scripts/machete_worn.json', 'w') as f:
    json.dump(out, f, indent=1)
    f.write('\n')
print('machete_worn: front', front.shape[:2], 'side', side.shape[:2])
