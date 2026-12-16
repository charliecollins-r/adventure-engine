#!/usr/bin/env python3
"""The Moon Fell in the Millpond: the reference pictures the Gemini prompts attach, drawn in code (no picture costs).

    backgrounds/raw/refs/pond_blockout.png   the millpond's layout as flat blocks on the 480x270 grid, drawn 4x
    backgrounds/raw/refs/mill_blockout.png   the mill's inside, the same way
    sprites/raw/refs/walk_guide.png          the walk ask's guide: a two-tone stick figure in four frames, the NEAR
                                             leg light and the FAR leg dark, so each frame says which leg is in front

A blockout gives the room prompt two things words can't: where every feature is, and how big one game pixel is (each
block is 4x4 raw pixels, so the painting comes back on the game's own 480x270 grid). The stick
figure is the hero's walk at her true height (120 game pixels), so the strides come back the size the game plays them.

    python3 scenarios/moon-in-the-millpond/scripts/build_refs.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
W, H, K = 480, 270, 4


def canvas(colour):
    img = Image.new('RGB', (W, H), colour)
    return img, ImageDraw.Draw(img)


def save(img, rel):
    out = os.path.join(SCN, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.resize((W * K, H * K), Image.NEAREST).save(out)
    print('wrote', rel)


def F(x0, y0, x1, y1):
    """A box given as fractions of the frame."""
    return [round(x0 * W), round(y0 * H), round(x1 * W) - 1, round(y1 * H) - 1]


# ── the millpond at night ───────────────────────────────────────────────────────────────────────────────────────
img, d = canvas((22, 20, 58))                                  # the night sky
d.rectangle(F(0, 0.30, 1, 0.42), fill=(30, 34, 70))            # paler sky near the hills
d.polygon([(0, 0.44 * H), (0.19 * W, 0.36 * H), (0.41 * W, 0.41 * H), (0.62 * W, 0.35 * H), (W, 0.42 * H), (W, 0.5 * H),
           (0, 0.5 * H)],
          fill=(26, 44, 52))                                   # the far hills and woods
d.rectangle(F(0, 0.48, 0.66, 0.84), fill=(18, 36, 66))         # the pond
d.ellipse(F(0.16, 0.54, 0.44, 0.80), fill=(34, 60, 96))       # where the moonlight lies on the water
d.rectangle(F(0, 0.82, 1, 1.0), fill=(50, 70, 40))             # the near bank, grass and a path
d.rectangle(F(0.62, 0.46, 1, 0.84), fill=(46, 58, 44))         # the bank under the mill
d.rectangle(F(0.70, 0.10, 1.0, 0.80), fill=(92, 86, 96))       # the mill's stone wall
d.polygon([(0.66 * W, 0.18 * H), (0.86 * W, 0.02 * H), (W, 0.12 * H), (W, 0.20 * H)], fill=(120, 96, 52))  # thatch
d.rectangle(F(0.82, 0.50, 0.90, 0.80), fill=(84, 52, 30))      # the mill door
d.ellipse(F(0.55, 0.34, 0.73, 0.86), outline=(110, 74, 40), width=6)   # the waterwheel, dipping in the pond
d.line([(0.64 * W, 0.36 * H), (0.64 * W, 0.84 * H)], fill=(110, 74, 40), width=3)
d.line([(0.56 * W, 0.60 * H), (0.72 * W, 0.60 * H)], fill=(110, 74, 40), width=3)
d.polygon([(0.38 * W, H), (0.46 * W, H), (0.44 * W, 0.62 * H), (0.40 * W, 0.62 * H)], fill=(120, 88, 56))  # the jetty
d.rectangle(F(0.505, 0.58, 0.52, 0.74), fill=(96, 70, 44))     # the post in the water
d.rectangle(F(0.00, 0.02, 0.17, 0.62), fill=(30, 56, 40))      # the willow
d.rectangle(F(0.00, 0.62, 0.15, 0.94), fill=(40, 80, 42))      # reeds and bulrushes
d.ellipse(F(0.15, 0.74, 0.22, 0.79), fill=(60, 110, 60))       # the lily pad
d.rectangle(F(0.20, 0.72, 0.21, 0.88), fill=(96, 70, 44))      # the signpost
d.rectangle(F(0.18, 0.72, 0.25, 0.76), fill=(120, 90, 56))
save(img, 'backgrounds/raw/refs/pond_blockout.png')

# ── inside the mill ─────────────────────────────────────────────────────────────────────────────────────────────
img, d = canvas((58, 48, 60))                                  # the stone back wall
d.rectangle(F(0, 0, 1, 0.08), fill=(70, 46, 30))               # the beams
d.rectangle(F(0, 0.70, 1, 1.0), fill=(96, 66, 42))             # the plank floor
d.rectangle(F(0.0, 0.32, 0.20, 0.80), fill=(80, 72, 76))       # the hearth's stone
d.rectangle(F(0.04, 0.52, 0.16, 0.76), fill=(30, 16, 14))      # its mouth
d.rectangle(F(0.06, 0.68, 0.14, 0.75), fill=(200, 80, 30))     # the embers
d.rectangle(F(0.22, 0.14, 0.32, 0.30), fill=(24, 26, 64))      # the window, night outside
d.rectangle(F(0.20, 0.44, 0.34, 0.86), fill=(110, 44, 40))     # the armchair, empty
d.rectangle(F(0.38, 0.12, 0.62, 0.20), fill=(110, 80, 46))     # the hopper
d.ellipse(F(0.38, 0.40, 0.62, 0.62), fill=(140, 138, 140))     # the millstones on their platform
d.rectangle(F(0.37, 0.56, 0.63, 0.70), fill=(104, 72, 44))
d.rectangle(F(0.56, 0.58, 0.66, 0.74), fill=(200, 188, 150))   # flour sacks
d.rectangle(F(0.64, 0.20, 0.80, 0.29), fill=(104, 72, 44))     # the shelf of jars
d.ellipse(F(0.67, 0.33, 0.77, 0.48), fill=(150, 170, 190))     # the round mirror
d.rectangle(F(0.65, 0.54, 0.80, 0.70), fill=(120, 84, 52))     # the little table
d.rectangle(F(0.84, 0.24, 0.98, 0.76), fill=(84, 52, 30))      # the door
save(img, 'backgrounds/raw/refs/mill_blockout.png')

# ── the walk guide: a stick figure 120 game pixels tall, four frames, near leg light, far leg dark ─────────────
G = 1.5                                      # drawn on the 480x270 grid: 1.5 times the old 320x180 guide
GW, GH = 4 * 90, 150
img = Image.new('RGB', (GW, GH), (0, 0, 255))
d = ImageDraw.Draw(img)
NEAR, FAR, BODY = (250, 250, 250), (90, 90, 90), (200, 200, 200)
FOOT = 138                                   # the sole line; the head's top at 18: 120 game pixels tall
# each frame: (near foot x offset, far foot x offset, near knee lift, far knee lift) from the hip, facing right
FRAMES = [(+18, -18, 0, 0),                  # contact: the NEAR leg in front, heels apart
          (0, +3, 0, 12),                    # pass: standing on the near leg, the far knee coming through
          (-18, +18, 0, 0),                  # contact: the FAR leg in front, heels apart
          (+3, 0, 12, 0)]                    # pass: standing on the far leg, the near knee coming through
for i, (nx, fx, nl, fl) in enumerate(FRAMES):
    cx, hip = 45 + 90 * i, 87
    d.ellipse([cx - 9, 18, cx + 9, 36], fill=BODY)                                 # head
    d.line([(cx, 36), (cx, hip)], fill=BODY, width=6)                              # body
    for x, lift, col in ((fx, fl, FAR), (nx, nl, NEAR)):                           # far leg first, near leg on top
        knee = (cx + x // 2 + (6 if lift else 0), (hip + FOOT) // 2 - lift)
        d.line([(cx, hip), knee, (cx + x, FOOT - lift // 2)], fill=col, width=6)
        d.line([(cx + x, FOOT - lift // 2), (cx + x + 8, FOOT - lift // 2)], fill=col, width=4)   # the boot, toe forward
    d.line([(cx, 45), (cx - nx // 2, 75)], fill=FAR, width=4)                      # the arms swing against the legs
    d.line([(cx, 45), (cx - fx // 2, 75)], fill=NEAR, width=4)
out = os.path.join(SCN, 'sprites/raw/refs/walk_guide.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
img.resize((GW * 4, GH * 4), Image.NEAREST).save(out)
print('wrote sprites/raw/refs/walk_guide.png')
