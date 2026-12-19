"""The toy chest opening, from art already in the room: sprites/chest_lift.png, 3 frames the size and place of
sprites/chest_open.png (bottom-centre at 150.7, 478.1), played once at 6 fps:
  1    the open chest under a bright puff of golden light (nearly opaque over the lid: it hides the cut)
  2    the same puff, half gone
  3    the open chest
The sprite appears at once over the closed chest (no fade: round 6 found the cross-fade read as a double exposure,
the closed lid showing through the toys), so the lid "pops" open in a puff of light, the storybook way, under the
sparkle sound; then sprites/chest_open.png takes over. (Round 3: frames that pasted the painted lid a few pixels higher read as a flat
brown bar across the chest, so they are gone. A real half-open frame needs a painting: the owner's ask is in the
review; when it arrives it goes between the closed painting and frame 1.)
Run from the adventure folder after build_paint_edits.py: python3 scripts/build_chest_lift.py (Pillow, NumPy)."""
import numpy as np
from PIL import Image

op = Image.open('sprites/chest_open.png').convert('RGBA')
W, H = op.size

def open_glow(strength, spread=0.62):
    """The open chest with a warm puff of light centred on the lid opening (white-gold core, soft edge)."""
    f = op.copy()
    ga = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot((xx - W * 0.5) / (W * spread), (yy - H * 0.45) / (H * spread * 0.9))
    a = np.clip(1 - d, 0, 1) ** 0.6 * strength
    core = np.clip(1 - d / 0.45, 0, 1)
    ga[..., 0] = 255
    ga[..., 1] = (226 + 29 * core).astype(np.uint8)
    ga[..., 2] = (150 + 95 * core).astype(np.uint8)
    ga[..., 3] = (a * 255 * (np.asarray(op)[..., 3] > 0)).astype(np.uint8)
    f.alpha_composite(Image.fromarray(ga, 'RGBA'))
    return f

frames = [open_glow(0.95, 0.85), open_glow(0.5, 0.8), op]
sheet = Image.new('RGBA', (W * len(frames), H), (0, 0, 0, 0))
for i, f in enumerate(frames): sheet.paste(f, (i * W, 0))
sheet.save('sprites/chest_lift.png'); print('chest_lift', len(frames), 'frames', W, 'x', H)
