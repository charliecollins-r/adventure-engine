"""The Security Hub's painted override button, lit: a 4-frame pulsing sheet (sprites/hub_button_glow.png) cut from the
room's painting (backgrounds/act1_security_hub.webp, the button as the owner's Gemini edit painted it), with the red cap
brightened and a red halo that swells and fades. Re-run after the painting changes.
Two sheets: hub_button_glow.png from the painting with the safety cover open
(backgrounds/edit_raw/act1_security_hub_cover_open.webp) and hub_button_glow_closed.png from the room's painting,
where the cover is shut (scripts/build_hub_cover.py).

  cd scenarios/the-harvest && python3 scripts/build_hub_button_glow.py
"""
import json
import cv2
import numpy as np
from PIL import Image

def build(src, out_name):
    bg = cv2.cvtColor(cv2.imread(src), cv2.COLOR_BGR2RGB).astype(float)
    H, W = bg.shape[:2]
    X0, Y0, X1, Y1 = 590, 380, 730, 490                      # around the housing's top and the cap
    crop = bg[Y0:Y1, X0:X1]
    r, g, b = crop[..., 0], crop[..., 1], crop[..., 2]
    cap = (r > 70) & (r > g * 1.6) & (r > b * 1.6)           # the red cap (the hazard stripes are yellow: r and g both high)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cap.astype(np.uint8))
    k = 1 + np.argmax(st[1:, 4]); cap = lab == k
    capf = cv2.GaussianBlur(cap.astype(np.float32), (0, 0), 1.2)
    PAD = 40
    frames = []
    for amp in (0.55, 0.8, 1.0, 0.8):
        lit = crop.copy()
        lit[..., 0] = np.clip(r * (1.5 + 0.4 * amp) + 40 * amp, 0, 255)
        lit[..., 1] = np.clip(g * 1.1 + 18 * amp, 0, 255)
        lit[..., 2] = np.clip(b * 1.0 + 12 * amp, 0, 255)
        h, w = crop.shape[:2]
        out = np.zeros((h + 2 * PAD, w + 2 * PAD, 4))
        halo = np.zeros((h + 2 * PAD, w + 2 * PAD), np.float32)
        halo[PAD:PAD + h, PAD:PAD + w] = cap
        halo = cv2.GaussianBlur(halo, (0, 0), 14) * 2.2 * amp
        out[..., 0] = 255; out[..., 1] = 40; out[..., 2] = 30
        out[..., 3] = np.clip(halo, 0, 0.75) * 255
        a = capf[..., None]
        capped = lit * a
        inner = out[PAD:PAD + h, PAD:PAD + w]
        ia = inner[..., 3:4] / 255
        na = a + ia * (1 - a)
        inner[..., :3] = np.where(na > 0, (capped + inner[..., :3] * ia * (1 - a)) / np.maximum(na, 1e-6), 0)
        inner[..., 3:4] = na * 255
        frames.append(out)
    sheet = np.concatenate(frames, 1).clip(0, 255).astype(np.uint8)
    Image.fromarray(sheet, 'RGBA').save(f'sprites/{out_name}.png')
    fw, fh = w + 2 * PAD, h + 2 * PAD
    bx = (X0 + X1) / 2 * 960 / W; by = (Y1 + PAD) * 720 / H
    json.dump({'frame_width': fw, 'frame_height': fh, 'x': round(bx, 1), 'y': round(by, 1), 'scale': round(960 / W, 4)},
              open(f'scripts/{out_name}.json', 'w'))
    print(out_name, fw, 'x', fh, 'at', round(bx, 1), round(by, 1))

build('backgrounds/edit_raw/act1_security_hub_cover_open.webp', 'hub_button_glow')
build('backgrounds/act1_security_hub.webp', 'hub_button_glow_closed')
