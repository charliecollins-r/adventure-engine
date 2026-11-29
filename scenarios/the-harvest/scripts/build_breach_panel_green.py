"""The corridor's status panel before the breach: green "CONTAINMENT SECURE" over the painted red
"CONTAINMENT BREACH - LEVEL RED" screen, until the patrol starts (the Curator glimpse) or the override is pressed.

    cd scenarios/the-harvest && python3 scripts/build_breach_panel_green.py

Cuts the screen out of backgrounds/act1_containment_corridor.webp, paints the red text out (inpainting the bright
red strokes, keeping the cracked glass), turns the screen green and letters the new text in a condensed bold face
with a soft glow. Writes sprites/breach_panel_green.png, drawn 1:1 with the painting: scale 960/1376, bottom-centre
anchor printed below.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

bg = cv2.imread('backgrounds/act1_containment_corridor.webp')
H, W = bg.shape[:2]
SX0, SY0, SX1, SY1 = 1219, 354, 1329, 460      # the screen inside its frame, painting px
M = 12                                          # plus the frame around it, whose red glow turns green too
X0, Y0, X1, Y1 = SX0 - M, SY0 - M, SX1 + M, SY1 + M
scr = bg[Y0:Y1, X0:X1].copy()
b, g, r = [scr[..., i].astype(int) for i in range(3)]
text = ((r > 175) & (g < 150) & (r - g > 70)).astype(np.uint8) * 255   # the glowing red letters (the cracks are paler)
inner = np.zeros_like(text); inner[M:-M, M:-M] = 255
text &= inner
text = cv2.dilate(text, np.ones((3, 3), np.uint8), iterations=2)
clean = cv2.inpaint(scr, text, 5, cv2.INPAINT_TELEA)
# red screen -> green screen: the red channel's light goes to green, a little to blue, the rest stays dark
f = clean.astype(float)
R, G, B = f[..., 2], f[..., 1], f[..., 0]
green = np.stack([B * 0.5 + R * 0.18, R * 0.85 + G * 0.15, G * 0.35 + R * 0.12], -1)   # BGR
green = np.clip(green * 0.8, 0, 255)
redness = np.clip((R - G - 8) / 35, 0, 1)[..., None]          # only red-lit pixels change (the frame's metal stays)
redness[M:-M, M:-M] = 1
green = (green * redness + f * (1 - redness)).astype(np.uint8)
im = Image.fromarray(cv2.cvtColor(green, cv2.COLOR_BGR2RGB)).convert('RGBA')

# the lettering: three centred lines in a condensed bold face, with glow
font = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 60)
lines = ['CONTAINMENT', 'SECURE']                # (owner: no "LEVEL GREEN", it crowded the border)
S = 4                                               # draw big, then shrink: smooth strokes
layer = Image.new('L', (im.width * S, im.height * S), 0)
d = ImageDraw.Draw(layer)
ih = SY1 - SY0
rows = [int((M + ih * k) * S) for k in (0.24, 0.52)]
for txt, y in zip(lines, rows):
    w, h = d.textbbox((0, 0), txt, font=font)[2:]
    tmp = Image.new('L', (w, h + 14), 0); ImageDraw.Draw(tmp).text((0, 0), txt, font=font, fill=255)
    tw = min(int(w * 0.78), int((SX1 - SX0) * S * 0.86))          # condensed, and never wider than the screen
    tmp = tmp.resize((tw, int((h + 14) * 1.25)))
    layer.paste(tmp, ((layer.width - tw) // 2, y), tmp)
layer = layer.resize(im.size, Image.LANCZOS)
glow = layer.filter(ImageFilter.GaussianBlur(3))
def tint(mask, rgb, a):
    t = Image.new('RGBA', im.size, rgb + (0,)); t.putalpha(mask.point(lambda v: int(v * a))); return t
im.alpha_composite(tint(glow, (90, 255, 140), 0.55))
im.alpha_composite(tint(layer, (190, 255, 200), 1.0))
# feather the outer edge into the painting
m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([3, 3, im.width - 4, im.height - 4], 8, fill=255)
im.putalpha(m.filter(ImageFilter.GaussianBlur(3)))
im.save('sprites/breach_panel_green.png', optimize=True)
print('sprites/breach_panel_green.png', im.size, f'scale {960 / W:.4f}, anchor json ({(X0 + X1) / 2 * 960 / W:.0f}, {Y1 * 720 / H:.0f})')
