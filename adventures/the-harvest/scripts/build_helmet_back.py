"""The emergency helmet seen from behind, for the player's walking-away and standing-away rows.

    cd adventures/the-harvest && python3 scripts/build_helmet_back.py

sprites/source/emergency_helmet.png is a front three-quarter view (visor, breathing mask, hoses). From behind none of that
shows: this draws the dome alone, in the same copper and teal patina with a dark outline, a centre ridge and a neck
ring, the same size as the front art so build_helmet_sheets.py can place it the same way. Writes
sprites/source/emergency_helmet_back.png.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

front = Image.open('sprites/source/emergency_helmet.png').convert('RGBA')
front = front.crop(front.getbbox())
W, H = front.size
rng = np.random.default_rng(5)

# the dome: an egg a little narrower than the front art, sitting where its shell does (the hoses hang below it)
x0, y0, x1, y1 = 70, 10, W - 50, int(H * 0.66)
dome = Image.new('L', (W, H), 0)
ImageDraw.Draw(dome).ellipse([x0, y0, x1, y1], fill=255)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
# a sphere lit from the top left, like the front art
u, v = (xx - cx) / rx, (yy - cy) / ry
z = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
light = np.clip(0.28 + 0.95 * (-0.5 * u - 0.55 * v + 0.67 * z), 0.22, 1.2)
copper = np.array([178, 108, 56], np.float32)
img = copper * light[..., None]
# teal patina in soft blotches
n = rng.random((H // 24 + 2, W // 24 + 2)).astype(np.float32)
blot = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) / 255
pat = np.clip((blot - 0.62) * 4, 0, 1)[..., None]
img = img * (1 - pat * 0.75) + np.array([82, 150, 128], np.float32) * light[..., None] * pat * 0.75
img = np.clip(img, 0, 255)
# posterise to a few tones, like the pixel art
img = (np.round(img / 12) * 12).clip(0, 255)
im = Image.fromarray(np.dstack([img, np.asarray(dome, np.float32)]).astype(np.uint8), 'RGBA')
d = ImageDraw.Draw(im)
dark = (34, 24, 18, 255)
d.line([(cx, y0 + 30), (cx, y1 - 95)], fill=dark, width=8)                       # the centre ridge
d.line([(cx - 7, y0 + 40), (cx - 7, y1 - 105)], fill=(226, 156, 96, 255), width=4)  # its lit edge
d.chord([x0 + 10, y1 - 150, x1 - 10, y1 + 10], 20, 160, fill=(58, 42, 30, 255))    # the neck ring
d.arc([x0 + 10, y1 - 150, x1 - 10, y1 + 10], 20, 160, fill=(150, 96, 52, 255), width=6)
d.ellipse([x0, y0, x1, y1], outline=dark, width=12)                               # the outline
im.putalpha(Image.fromarray(np.minimum(np.asarray(im.getchannel('A')), np.asarray(dome))))
im = im.crop(im.getbbox())
im.save('sprites/source/emergency_helmet_back.png', optimize=True)
print('sprites/source/emergency_helmet_back.png', im.size)
