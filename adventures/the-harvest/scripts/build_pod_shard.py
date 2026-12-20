"""Make sprites/pod_shard.png: the shard of pod glass still hanging from his broken pod's rim, a four-frame glint.

    cd adventures/the-harvest && python3 scripts/build_pod_shard.py

The first thing worth taking in the Stasis Hold used to be a Hand on the pod itself, with nothing on screen to say a
shard was there (owner, Dec 19 2026: the first must-have item is a visible sprite that plainly reads as a pickup).
The sprite is the item's own icon (items/pod_glass_shard.png, so the thing on the rim is the thing in his items),
turned point-down so it hangs from the upper lip of the pod's opening like a fang, over the pod's black interior where
teal glass reads at a glance. Frame 0 is the shard; frames 1-3 sweep a soft glint down it (the specimen tag beside it
glints the same way). The Stasis Hold's `pod_shard` draws it (scripts/first_floor/stasis_hold.py).
"""
import os

import numpy as np
from PIL import Image, ImageFilter

SCN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ICON = os.path.join(SCN, 'items/pod_glass_shard.png')
OUT = os.path.join(SCN, 'sprites/pod_shard.png')

icon = Image.open(ICON).convert('RGBA')
shard = icon.crop(icon.getbbox()).rotate(180, expand=True)   # point down and to the left, the broken base up top
w, h = shard.size
a = np.asarray(shard).astype(np.float32)
alpha = a[..., 3:4] / 255.0

frames = []
for k in range(4):
    f = a.copy()
    if k:   # a diagonal band of light sweeping from the base to the point
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        centre = k / 4.0 * (w + h)
        band = np.exp(-(((xx + (h - yy)) - centre) / (0.09 * (w + h))) ** 2)[..., None]
        band = np.asarray(Image.fromarray((band[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)),
                          dtype=np.float32)[..., None] / 255.0
        f[..., :3] = f[..., :3] + (255 - f[..., :3]) * band * 0.75 * alpha
    frames.append(Image.fromarray(np.clip(f, 0, 255).astype(np.uint8), 'RGBA'))

sheet = Image.new('RGBA', (w * 4, h), (0, 0, 0, 0))
for k, fr in enumerate(frames):
    sheet.paste(fr, (k * w, 0))
sheet.save(OUT, optimize=True)
print(f'wrote {os.path.relpath(OUT, SCN)}: 4 frames of {w}x{h}')
