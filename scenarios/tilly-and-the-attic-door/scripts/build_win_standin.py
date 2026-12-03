"""RETIRED: the stand-in for the win screen's picture, used until the owner's cocoa painting arrived
(closeups/win_cocoa.webp, build_win_cocoa.py). Kept for reference; its output is no longer used, so it writes to
source/:
  closeups/source/win_standin.webp   the attic's round door standing open on the twisty stairs, cropped close and graded warm
                              (a golden glow from the stairwell), 1600x900
Built from art already in the room: backgrounds/attic.webp with sprites/door_open.png and chest_open.png laid on it
where the game draws them (painting boxes from build_paint_edits.py). Replace it with the real picture at the same path, or point the win's `image`
at the new file in build_scenario.py.
Run from the scenario folder: python3 scripts/build_win_standin.py (Pillow, NumPy)."""
import numpy as np
from PIL import Image, ImageFilter

room = Image.open('backgrounds/attic.webp').convert('RGBA')
door = Image.open('sprites/door_open.png').convert('RGBA')
room.alpha_composite(door, (451, 285))
room.alpha_composite(Image.open('sprites/chest_open.png').convert('RGBA'), (61, 314))   # the chest is open by now
W, H = room.size
cx, cy = 560, 400                                  # the open doorway, between the door and its swung leaf
w = 640; h = w * 9 // 16
crop = room.crop((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)).convert('RGB').resize((1600, 900), Image.LANCZOS)
a = np.asarray(crop).astype(np.float32) / 255
yy, xx = np.mgrid[0:900, 0:1600]
# a warm glow centred on the stairwell, and a soft dark edge
glow = np.exp(-(((xx - 640) / 520) ** 2 + ((yy - 430) / 380) ** 2))[..., None]
warm = np.array([1.12, 0.98, 0.78])
a = a * (0.78 + 0.32 * glow) * warm + glow * np.array([0.10, 0.06, 0.0])
vign = 1 - 0.38 * np.clip(np.hypot((xx - 800) / 800, (yy - 450) / 450) - 0.55, 0, 1)[..., None]
a = np.clip(a * vign, 0, 1)
out = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
import os
os.makedirs('closeups/source', exist_ok=True)
out.save('closeups/source/win_standin.webp', quality=92)
print('closeups/source/win_standin.webp', out.size)
