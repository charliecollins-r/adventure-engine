"""Grandpa's drawing on the open chest's lid in the room, while it is still pinned there:
  sprites/lid_drawing_room.png   chest_open's frame (310x197, the same place and scale), clear but for a small copy of
                                 the paper cut from the close-up (backgrounds/chest_closeup.webp), laid on the lid's
                                 dark lining left of the boat's sail, shaded to the lining's light
Tilly's independent panel, round 8 (Dec 28 2026): "In the attic the open chest shows a bare lid lining; the close-up
shows Grandpa's drawing pinned inside the lid. A child looking back from the room sees no drawing where it was."
The copy is shown only over the lining's own pixels (dark, not the sail, the mast or the teddy's ear), so nothing in
chest_open is covered; build_adventure.py shows it while the chest is open and the drawing is still on the lid.
Run from the adventure folder: python3 scripts/build_lid_drawing.py [preview.png] (Pillow, NumPy, SciPy)."""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

PAPER = (480, 126, 950, 448)        # the paper in the close-up painting (build_lid_lining.py's box)
AT = (139, 74, 199, 104)            # where it lies on chest_open's lid lining (x0, y0, x1, y1, chest_open pixels)
SHADE = (0.76, 0.74, 0.80)          # the lining's light (a lid's inside is in shade, a little cool)
DESAT, SOFT = 0.15, 0.7             # a little less colour and a slight blur: chest_open is a soft cut of the painting

chest = np.asarray(Image.open('sprites/chest_open.png').convert('RGBA')).astype(np.float32)
paper = Image.open('backgrounds/chest_closeup.webp').convert('RGB').crop(PAPER)
w, h = AT[2] - AT[0], AT[3] - AT[1]
# the lid's blue round the paper's edges (the box is a rectangle, the paper a little crooked) is left out: the lining
# shows there instead
pa = np.asarray(paper).astype(np.float32)
lid_blue = pa[..., 2] > pa[..., 0] + 25
lab, _ = ndimage.label(lid_blue)                    # only the blue that reaches the box's edge (not the blue balloon)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
paper_a = Image.fromarray((~np.isin(lab, list(edge)) * 255).astype(np.uint8))
small = np.asarray(paper.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(SOFT))).astype(np.float32)
small_a = np.asarray(paper_a.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255
lum_s = small @ np.array([0.3, 0.59, 0.11])
small = (small + (lum_s[..., None] - small) * DESAT) * np.array(SHADE)

out = np.zeros_like(chest)
region = chest[AT[1]:AT[3], AT[0]:AT[2]]
rgb = region[..., :3]
lum = rgb @ np.array([0.3, 0.59, 0.11])
# the lining: dark and not saturated red/white (the sail), opaque (inside the sprite)
lining = (lum < 120) & (region[..., 3] > 250) & (rgb[..., 0] - rgb[..., 2] < 40)
alpha = lining.astype(np.float32) * small_a * 255
out[AT[1]:AT[3], AT[0]:AT[2], :3] = small
out[AT[1]:AT[3], AT[0]:AT[2], 3] = alpha
Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA').save('sprites/lid_drawing_room.png', optimize=True)
print('lid_drawing_room', chest.shape[1], 'x', chest.shape[0], 'paper', w, 'x', h, 'at', AT[:2],
      'lining px', int(lining.sum()), 'of', w * h)
if len(sys.argv) > 1:
    base = Image.open('sprites/chest_open.png').convert('RGBA')
    base.alpha_composite(Image.open('sprites/lid_drawing_room.png'))
    base.resize((base.width * 4, base.height * 4), Image.NEAREST).save(sys.argv[1])
