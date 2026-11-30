"""The morgue's carcass hook, hung on the painted rail: the rail passes in front of the hook's ring.

    cd scenarios/the-harvest && python3 scripts/build_hook_on_rail.py

Reads sprites/source/carcass_hook.png (the hook as drawn, never written), the morgue painting and the hook's sprite
placement in scenario.json (object morgue_carcass_hook), finds the rail's painted pixels around the ring (the rail is
warm grey-brown, everything behind it is teal) and cuts those pixels out of the ring, so the rail is in front of the
ring's middle and its top arc shows above the rail: hooked over it, not a sprite pasted on top. Writes
sprites/carcass_hook.png. If the hook is moved, re-run this (the ring's centre should sit on the rail's centre line).
"""
import json
import numpy as np
from PIL import Image
from scipy import ndimage

s = json.load(open('scenario.json'))
o = next(x for x in s['objects'] if x['id'] == 'morgue_carcass_hook')
sp, pos = o['sprite'], o['position']
src = Image.open('sprites/source/carcass_hook.png').convert('RGBA')
bg = np.asarray(Image.open('backgrounds/act1_morgue.webp').convert('RGB')).astype(np.int32)
k = bg.shape[1] / 960                                  # painting px per screen px (960x540 picture)
sc = sp['scale'] * k                                   # source px -> painting px
left = pos['x'] * k - src.width * sc / 2               # bottom-centre anchor; y is in 960x720 space
top = pos['y'] * 0.75 * k - src.height * sc

# the rail: warm pixels (red close to blue) in the band around the ring, the largest connected piece
a = np.asarray(src)[..., 3] > 0
ys, xs = np.nonzero(a[:int(src.height * 0.25)])        # the ring is the top quarter of the hook
x0, x1 = int(left + xs.min() * sc) - 4, int(left + xs.max() * sc) + 5
y0, y1 = int(top + ys.min() * sc) - 4, int(top + ys.max() * sc) + 5
region = bg[y0:y1, x0:x1]
warm = (region[..., 0] - region[..., 2]) >= -30
lab, n = ndimage.label(warm)
rail = lab == (1 + int(np.argmax(ndimage.sum(warm, lab, range(1, n + 1))))) if n else warm
rail = ndimage.binary_closing(rail, np.ones((3, 3), bool))
rows = np.nonzero(rail.any(1))[0]
ring_c = top + (ys.min() + ys.max()) / 2 * sc
print(f'rail rows {y0 + rows.min()}-{y0 + rows.max()} (centre {y0 + rows.mean():.1f}), ring centre {ring_c:.1f} (painting px)')

# cut the rail out of the ring, with a soft 1-painting-pixel edge
soft = ndimage.gaussian_filter(rail.astype(np.float32), 0.6)
H, W = src.height, src.width
gy, gx = np.mgrid[0:H, 0:W]
bx = (left + (gx + 0.5) * sc - x0).astype(np.int32)
by = (top + (gy + 0.5) * sc - y0).astype(np.int32)
inside = (bx >= 0) & (bx < soft.shape[1]) & (by >= 0) & (by < soft.shape[0]) & (gy < H * 0.25)
cover = np.zeros((H, W), np.float32)
cover[inside] = soft[by[inside], bx[inside]]
out = np.asarray(src).copy()
out[..., 3] = (out[..., 3] * (1 - np.clip(cover * 1.4, 0, 1))).astype(np.uint8)
Image.fromarray(out).save('sprites/carcass_hook.png', optimize=True)
print('sprites/carcass_hook.png')
