"""Grandpa's drawing as something Tilly carries, cut from the chest close-up painting (no new art):
  items/grandpas_drawing.png      the inventory icon: the paper with its four balloons, tilted a touch, 256 px wide
  closeups/grandpas_drawing.webp  the drawing big, for looking at it from the Items strip (show_closeup)
The paper is cut by its own outline (it sits a touch tilted on the lid, so a rectangle caught slivers of the blue lid
and its stars): the biggest non-blue region in the crop, holes filled, eased in by a pixel.
Run from the scenario folder: python3 scripts/build_drawing_item.py (Pillow, NumPy, OpenCV)."""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

im = Image.open('backgrounds/chest_closeup.webp').convert('RGB')
W, H = im.size
X0, Y0 = int(326 * W / 960), int(122 * H / 720)            # the balloon_drawing hotspot's corner, in painting pixels
paper = im.crop((X0 + 24, Y0 + 14, X0 + 458, Y0 + 294))      # the paper and its pins, with a little lid at the edges

def paper_mask(rgb):
    """The paper's outline: the non-blue region at the crop's centre, its holes (the blue balloon) filled."""
    px = np.asarray(rgb).astype(int)
    nonblue = (px[..., 0] > px[..., 2] + 8).astype(np.uint8)   # cream paper and brass pins are warm; the lid is not
    nonblue = cv2.morphologyEx(nonblue, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))   # cuts off a star tip touching it
    n, lab = cv2.connectedComponents(nonblue, connectivity=4)
    h, w = nonblue.shape
    keep = (lab == lab[h // 2, w // 2]).astype(np.uint8)
    holes = np.pad(keep, 1)                                   # a zero border, so the outside is one region
    cv2.floodFill(holes, np.zeros((h + 4, w + 4), np.uint8), (0, 0), 2)
    holes = holes[1:-1, 1:-1]
    m = (holes != 2).astype(np.uint8) * 255
    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    return Image.fromarray(cv2.GaussianBlur(m, (0, 0), 0.8))

PAPER = paper_mask(paper)

big = paper.convert('RGBA'); big.putalpha(PAPER)
big = big.resize((paper.width * 2, paper.height * 2), Image.LANCZOS)
big.save('closeups/grandpas_drawing.webp', quality=94)

# the icon: the paper with soft rounded corners, a slight tilt, on transparency
pw, ph = paper.size
mask = Image.new('L', (pw, ph), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), 14, fill=255)
mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(PAPER)))
icon = paper.convert('RGBA'); icon.putalpha(mask)
icon = icon.rotate(-4, resample=Image.BICUBIC, expand=True)
s = 248 / icon.width
icon = icon.resize((248, round(icon.height * s)), Image.LANCZOS)
out = Image.new('RGBA', (256, icon.height + 8), (0, 0, 0, 0))
sh = Image.new('RGBA', out.size, (0, 0, 0, 0)); sh.paste((40, 20, 10, 110), (6, 7), icon.split()[3])
out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)))
out.alpha_composite(icon, (4, 2))
out.save('items/grandpas_drawing.png'); print('items/grandpas_drawing.png', out.size, 'closeups/grandpas_drawing.webp', big.size)
