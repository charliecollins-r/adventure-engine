"""Raindrops sliding down the attic's round window: an 8-frame looping sprite sheet drawn procedurally
(sprites/window_rain.png). Run from the adventure folder: python3 scripts/draw_window_rain.py (needs Pillow)."""
from PIL import Image, ImageDraw
import random
S = 140; R = 60; F = 8; random.seed(3)
drops = [(random.uniform(-R, R), random.uniform(0, S), random.uniform(1.0, 2.2), random.choice([1, 2])) for _ in range(26)]
sheet = Image.new('RGBA', (S * F, S), (0, 0, 0, 0))
for f in range(F):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x0, y0, speed, w in drops:
        y = (y0 + f * (S / F) * round(speed)) % S # whole multiples, so frame 8 = frame 0
        x = S / 2 + x0
        tail = 10 + 6 * round(speed)
        for k in range(tail):
            a = int(85 * (1 - k / tail))
            d.point((x, y - k), fill=(225, 238, 255, a))
            if w == 2: d.point((x + 1, y - k), fill=(225, 238, 255, a // 2))
        d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(215, 232, 255, 120))
    mask = Image.new('L', (S, S), 0); ImageDraw.Draw(mask).ellipse((S/2 - R, S/2 - R, S/2 + R, S/2 + R), fill=255)
    clear = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    sheet.paste(Image.composite(im, clear, mask), (f * S, 0))
sheet.save('sprites/window_rain.png'); print('wrote sprites/window_rain.png')
