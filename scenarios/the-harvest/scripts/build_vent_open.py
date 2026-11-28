"""Make sprites/vent_cover_open.png: the corridor's painted floor hatch with its grate lifted out and dropped to
the left, and the shaft glowing red below.

    cd scenarios/the-harvest && python3 scripts/build_vent_open.py

Built from the corridor painting itself (the hatch is painted into backgrounds/act1_containment_corridor.webp),
so the sprite is made in the painting's own pixels: drawn at scale 960/1376 it lines up exactly when its
bottom-centre anchor is at ANCHOR (printed). Only the hole, the lifted grate and its shadow are opaque.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BG = 'backgrounds/act1_containment_corridor.webp'
bg = Image.open(BG).convert('RGBA')
W, H = bg.size
fx, fy = W / 960, H / 720                       # json units -> painting px
# canvas: json x 340..545, y 505..585 (room on the left for the grate)
X0, Y0, X1, Y1 = int(340 * fx), int(505 * fy), int(545 * fx), int(585 * fy)
canvas = Image.new('RGBA', (X1 - X0, Y1 - Y0), (0, 0, 0, 0))

# the grate opening inside the hatch frame (json 438..518 x 523..562)
gx0, gy0, gx1, gy1 = int(438 * fx), int(523 * fy), int(518 * fx), int(562 * fy)
grate = bg.crop((gx0, gy0, gx1, gy1))
gw, gh = grate.size

# the hole: the opening filled with depth (dark rim, red glow deep in the shaft)
yy, xx = np.mgrid[0:gh, 0:gw]
r = np.sqrt(((xx - gw / 2) / (gw * 0.55)) ** 2 + ((yy - gh * 0.62) / (gh * 0.6)) ** 2)
glow = np.clip(1 - r, 0, 1) ** 1.5
rgb = np.stack([16 + 210 * glow, 5 + 38 * glow, 7 + 26 * glow], -1)
hole = Image.fromarray(rgb.astype(np.uint8), 'RGB').convert('RGBA')
lip = Image.new('L', (gw, gh), 0)
ImageDraw.Draw(lip).rectangle([0, 0, gw, int(gh * 0.3)], fill=210)
hole.alpha_composite(Image.merge('RGBA', [Image.new('L', (gw, gh), 6)] * 3 + [lip.filter(ImageFilter.GaussianBlur(6))]))
canvas.alpha_composite(hole, (gx0 - X0, gy0 - Y0))

# the grate, lifted out and dropped on the floor to the left, a little askew, with a soft shadow and a dark edge
lid = Image.new('RGBA', (gw + 6, gh + 6), (20, 18, 14, 255))
lid.alpha_composite(grate, (3, 3))
lid = lid.rotate(6, resample=Image.BICUBIC, expand=True)
shadow = Image.new('RGBA', lid.size, (0, 0, 0, 0))
shadow.putalpha(lid.getchannel('A').point(lambda v: int(v * 0.6)))
shadow = shadow.filter(ImageFilter.GaussianBlur(6))
lx, ly = 8, canvas.height - lid.height - 10
canvas.alpha_composite(shadow, (lx + 8, ly + 9))
canvas.alpha_composite(lid, (lx, ly))

canvas.save('sprites/vent_cover_open.png', optimize=True)
ax = (X0 + canvas.width / 2) / fx
ay = Y1 / fy
print('sprites/vent_cover_open.png', canvas.size, f'scale {960 / W:.4f}, ANCHOR json ({ax:.0f}, {ay:.0f})')
