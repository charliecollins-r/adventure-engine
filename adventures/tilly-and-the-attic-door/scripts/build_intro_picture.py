#!/usr/bin/env python3
"""The opening's second scene (Dec 28 2026, the owner's go): Grandpa setting the colour lock on the round door, a mug
of cocoa in his hand. One Gemini picture made by the agent (scripts/prompts/pictures.json: the prompt, the attic
painting and the win card's painting attached), kept as it came in backgrounds/raw/intro_grandpa_lock.png and written
here to backgrounds/intro_grandpa_lock.webp, which setting.intro_scenes shows.

Dec 28 2026 (the independent panel's critic: "a different hand from the attic", brighter, crisper and more rendered
than the gouache room it dissolves into): graded toward the attic painting in code, no new picture. Each LAB channel's
mean and spread are moved most of the way to the attic's (Reinhard), then a light blur brings its edge energy down to
the attic's (the Laplacian variance), so the two pictures read as one painter's across the dissolve."""
import os
import sys
import cv2
import numpy as np
from PIL import Image

SCN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(SCN, 'backgrounds', 'raw', 'intro_grandpa_lock.png')
out = os.path.join(SCN, 'backgrounds', 'intro_grandpa_lock.webp')
GRADE = 0.85                      # how far toward the attic's colour (1 = all the way)
src_bgr = cv2.imread(src)
# The lock panel (Dec 28 2026, the independent panel's round 4). The picture came in with the attic's own layout
# (red, orange / yellow, pink / green, blue / teal, purple: build_adventure.py color_lock) but his finger on the PINK
# button, a colour the code doesn't have; round 3 swapped two dots, which broke the layout instead. Now the layout stays
# the room's and the plate moves under his finger: the whole plate and its shadow slide one column right and one row
# down (DX, DY: button centres are 40 and 42 apart), so his fingertip rests on the top-left button, red, the code's
# first colour. The button his finger hid is rebuilt from the cell below (the purple, recoloured to the pink's own hue,
# saturation and value), the plate's old place is filled with wall (a smooth fill from its rim plus the grain of the
# plain wall above), and his hand is laid back on top from the raw picture (HAND, traced on it).
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit.edits import recolour_dot
DX, DY = 40, 42
HAND = [(757, 401), (762, 394), (770, 388), (780, 382), (790, 378), (800, 376), (810, 375), (820, 374), (826, 373),
        (830, 368), (846, 364), (851, 364), (851, 409), (840, 408), (830, 405), (822, 410), (817, 415), (810, 420),
        (800, 422), (792, 420), (785, 418), (781, 412), (779, 406), (766, 405), (759, 405)]


def harmonic(img, hole, iters):
    """`hole` filled smoothly from the pixels round it (Jacobi steps of the Laplace equation)."""
    f = img.astype(np.float32).copy()
    ring = cv2.dilate(hole.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~hole
    f[hole] = f[ring].mean(0)
    ys, xs = np.nonzero(hole)
    y0, y1, x0, x1 = ys.min() - 1, ys.max() + 2, xs.min() - 1, xs.max() + 2
    sub, hm = f[y0:y1, x0:x1], hole[y0:y1, x0:x1]
    for _ in range(iters):
        avg = (np.roll(sub, 1, 0) + np.roll(sub, -1, 0) + np.roll(sub, 1, 1) + np.roll(sub, -1, 1)) / 4
        sub[hm] = avg[hm]
    return f


def move_panel(raw):
    H, W = raw.shape[:2]
    plate = np.zeros((H, W), np.uint8)                          # the plate and its shadow, a few wall pixels round
    cv2.rectangle(plate, (682, 324), (789, 540), 1, -1)
    cv2.rectangle(plate, (674, 332), (797, 532), 1, -1)
    for c in [(682, 332), (789, 332), (682, 532), (789, 532)]:
        cv2.circle(plate, c, 8, 1, -1)
    plate = cv2.dilate(plate, np.ones((9, 9), np.uint8)).astype(bool)
    img = raw.copy()                                            # the pink button his finger hid, rebuilt
    cw = np.ones((56, 1, 1), np.float32)
    for i in range(3):
        cw[i] = cw[-1 - i] = (i + 0.5) / 3
    img[372:428, 736:776] = (raw[372:428, 736:776] * (1 - cw) + raw[456:512, 736:776] * cw).astype(np.uint8)
    img[372:428, 776:808] = (raw[372:428, 776:808] * (1 - cw) + raw[435:491, 776:808] * cw).astype(np.uint8)
    img, found = recolour_dot(img, (759, 406), (180, 220), 241, radius=19, min_sat=80, sat=1.1, val=1.34)
    new = np.zeros_like(plate)
    new[DY:, DX:] = plate[:-DY, :-DX]
    both = plate | new
    base = harmonic(raw, both, 6000)                             # the wall, smooth, plus the plain wall's grain
    wall = raw[205:312, 664:812].astype(np.float32)
    hp = wall - cv2.GaussianBlur(wall, (0, 0), 5)
    tile = np.concatenate([hp, hp[::-1]], 0)
    tile = np.concatenate([tile, tile[:, ::-1]], 1)
    ys, xs = np.nonzero(both)
    y0, x0, th, tw = ys.min(), xs.min(), ys.max() - ys.min() + 1, xs.max() - xs.min() + 1
    tex = np.zeros_like(base)
    tex[y0:y0 + th, x0:x0 + tw] = np.tile(tile, (th // tile.shape[0] + 1, tw // tile.shape[1] + 1, 1))[:th, :tw]
    fill = np.clip(base + 0.7 * tex, 0, 255)
    w = cv2.GaussianBlur(both.astype(np.float32), (0, 0), 2.0)
    w[both] = 1
    out = raw.astype(np.float32) * (1 - w[..., None]) + fill * w[..., None]
    pw = cv2.GaussianBlur(cv2.erode(new.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.5)
    moved = np.zeros_like(out)
    moved[DY:, DX:] = img[:-DY, :-DX]
    out = out * (1 - pw[..., None]) + moved * pw[..., None]
    hand = np.zeros((H, W), np.uint8)                           # his hand back on top (not the pink under its tip)
    cv2.fillPoly(hand, [np.array(HAND, np.int32)], 1)
    hsv = cv2.cvtColor(raw, cv2.COLOR_RGB2HSV_FULL)
    pink = (hsv[..., 0] >= 200) & (hsv[..., 1] > 70)
    pink[:, 772:] = False
    hand = hand.astype(bool) & ~pink
    out[hand] = raw[hand]
    print('panel moved', (DX, DY), '; rebuilt pink at', found[:2], '; red now under his finger at', (719 + DX, 364 + DY))
    return np.clip(out, 0, 255).astype(np.uint8)


src_bgr = cv2.cvtColor(move_panel(cv2.cvtColor(src_bgr, cv2.COLOR_BGR2RGB)), cv2.COLOR_RGB2BGR)
ref_bgr = cv2.imread(os.path.join(SCN, 'backgrounds', 'attic.webp'))
lab = cv2.cvtColor(src_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
ref = cv2.cvtColor(ref_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
for c in range(3):
    m, sd = lab[..., c].mean(), lab[..., c].std()
    rm, rsd = ref[..., c].mean(), ref[..., c].std()
    moved = (lab[..., c] - m) * (rsd / sd) + rm
    lab[..., c] = lab[..., c] + GRADE * (moved - lab[..., c])
graded = cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
def sharp(im):
    return cv2.Laplacian(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
target = sharp(ref_bgr)
soft, sigma = graded, 0.0
while sharp(soft) > target and sigma < 1.6:                   # the least blur that meets the attic's edge energy
    sigma += 0.05
    soft = cv2.GaussianBlur(graded, (0, 0), sigma)
Image.fromarray(cv2.cvtColor(soft, cv2.COLOR_BGR2RGB)).save(out, 'WEBP', quality=90, method=6)
print('graded', GRADE, 'blur sigma', round(float(sigma), 2), 'sharpness', round(sharp(graded)), '->',
      round(sharp(soft)), 'attic', round(target))
print(os.path.relpath(out, SCN), Image.open(out).size)
