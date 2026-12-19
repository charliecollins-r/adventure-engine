"""The Security Hub's override cap, cut from the painting so the engine can make it glow (sprite.glow).

Two frames in sprites/hub_override_cap.png: frame 0 from the room's painting (backgrounds/act1_security_hub.webp, the
clear cover shut) and frame 1 from the painting with the cover open (backgrounds/edit_raw/act1_security_hub_cover_open.webp).
Each is the red cap only, as painted (no brightening, no halo: the engine's glow adds both and makes them pulse).
Writes scripts/hub_override_cap.json (frame size, bottom-centre position in 960x720, scale), which
scripts/first_floor/security_hub.py reads. Re-run after the painting changes.

  cd adventures/the-harvest && python3 scripts/build_hub_override_cap.py
"""
import json
import cv2
import numpy as np
from PIL import Image

X0, Y0, X1, Y1 = 590, 380, 730, 490                          # around the housing's top and the cap (painting px)


def cap(src):
    bg = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB)
    crop = bg[Y0:Y1, X0:X1].astype(float)
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    m = (r > 70) & (r > g * 1.6) & (r > b * 1.6)              # the red cap (the hazard stripes are yellow: r and g both high)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    m = lab == (1 + np.argmax(st[1:, 4]))
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
    out = np.dstack([crop, np.clip(a * 255, 0, 255)]).astype(np.uint8)
    return out, bg.shape[:2]


closed, (H, W) = cap('backgrounds/act1_security_hub.webp')
opened, _ = cap('backgrounds/edit_raw/act1_security_hub_cover_open.webp')
Image.fromarray(np.concatenate([closed, opened], 1), 'RGBA').save('sprites/hub_override_cap.png', optimize=True)
fw, fh = X1 - X0, Y1 - Y0
place = {'frame_width': fw, 'frame_height': fh, 'x': round((X0 + X1) / 2 * 960 / W, 1), 'y': round(Y1 * 720 / H, 1),
         'scale': round(960 / W, 4)}
json.dump(place, open('scripts/hub_override_cap.json', 'w'))
print('sprites/hub_override_cap.png', place)
