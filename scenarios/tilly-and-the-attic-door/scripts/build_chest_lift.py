"""The toy chest opening, from art already in the room: sprites/chest_lift.png, 2 frames the size and place of
sprites/chest_open.png (bottom-centre at 150.7, 478.1):
  1    the open chest (sprites/chest_open.png) with a soft glow over the toys
  2    the open chest
The sprite fades in over the closed chest (sprite.fade_in), so the lid cross-fades open under the sparkle, then
sprites/chest_open.png takes over. (Round 3: frames that pasted the painted lid a few pixels higher read as a flat
brown bar across the chest, so they are gone. A real half-open frame needs a painting: the owner's ask is in the
review; when it arrives it goes between the closed painting and frame 1.)
Run from the scenario folder after build_paint_edits.py: python3 scripts/build_chest_lift.py (Pillow, NumPy)."""
import numpy as np
from PIL import Image

op = Image.open('sprites/chest_open.png').convert('RGBA')
W, H = op.size

def open_glow():
    f = op.copy()
    g = Image.new('RGBA', op.size, (0, 0, 0, 0)); ga = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.hypot((xx - W * 0.5) / (W * 0.45), (yy - H * 0.55) / (H * 0.35)), 0, 1) ** 1.5 * 0.35
    ga[..., 0], ga[..., 1], ga[..., 2] = 255, 225, 140
    ga[..., 3] = (a * 255 * (np.asarray(op)[..., 3] > 0)).astype(np.uint8)
    f.alpha_composite(Image.fromarray(ga, 'RGBA'))
    return f

frames = [open_glow(), op]
sheet = Image.new('RGBA', (W * len(frames), H), (0, 0, 0, 0))
for i, f in enumerate(frames): sheet.paste(f, (i * W, 0))
sheet.save('sprites/chest_lift.png'); print('chest_lift', len(frames), 'frames', W, 'x', H)
