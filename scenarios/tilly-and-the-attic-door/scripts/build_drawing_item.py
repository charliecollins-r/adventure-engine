"""Grandpa's drawing as something Tilly carries, cut from the chest close-up painting (no new art):
  items/grandpas_drawing.png      the inventory icon: the paper with its four balloons, tilted a touch, 256 px wide
  closeups/grandpas_drawing.webp  the drawing big, for looking at it from the Items strip (show_closeup)
Run from the scenario folder: python3 scripts/build_drawing_item.py (Pillow, NumPy)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

im = Image.open('backgrounds/chest_closeup.webp').convert('RGB')
W, H = im.size
X0, Y0 = int(326 * W / 960), int(122 * H / 720)            # the balloon_drawing hotspot's corner, in painting pixels
paper = im.crop((X0 + 24, Y0 + 14, X0 + 458, Y0 + 294))      # just the paper, inside the painted edges and pins

big = paper.resize((paper.width * 2, paper.height * 2), Image.LANCZOS)
big.save('closeups/grandpas_drawing.webp', quality=94)

# the icon: the paper with soft rounded corners, a slight tilt, on transparency
pw, ph = paper.size
mask = Image.new('L', (pw, ph), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), 14, fill=255)
icon = paper.convert('RGBA'); icon.putalpha(mask)
icon = icon.rotate(-4, resample=Image.BICUBIC, expand=True)
s = 248 / icon.width
icon = icon.resize((248, round(icon.height * s)), Image.LANCZOS)
out = Image.new('RGBA', (256, icon.height + 8), (0, 0, 0, 0))
sh = Image.new('RGBA', out.size, (0, 0, 0, 0)); sh.paste((40, 20, 10, 110), (6, 7), icon.split()[3])
out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
out.alpha_composite(icon, (4, 2))
out.save('items/grandpas_drawing.png'); print('items/grandpas_drawing.png', out.size, 'closeups/grandpas_drawing.webp', big.size)
