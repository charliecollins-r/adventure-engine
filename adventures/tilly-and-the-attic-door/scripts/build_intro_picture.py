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
# Dec 28 2026 (the independent panel's round 3): he pressed the PINK button, a colour the code doesn't have, and a sharp
# child copies what Grandpa presses. The two dots swap colours in whole painted regions (advkit.edits.recolour_dot):
# the one under his finger is red, the code's first colour, and the top-left one pink, so the panel keeps one button
# per colour (in the attic's painting the two sit the other way round; they swap within the 1.8 s dissolve)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
from advkit.edits import recolour_dot
_rgb = cv2.cvtColor(src_bgr, cv2.COLOR_BGR2RGB)
_rgb, _f = recolour_dot(_rgb, (758, 404), (225, 252), 1, radius=14, min_sat=90, sat=1.45, val=1.15)    # pink -> red
_rgb, _g = recolour_dot(_rgb, (718, 362), (0, 10), 238, radius=14, sat=0.7, val=0.97)                 # red -> pink
print('pressed dot', _f, '-> red; top-left dot', _g, '-> pink')
src_bgr = cv2.cvtColor(_rgb, cv2.COLOR_RGB2BGR)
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
