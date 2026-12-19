"""The open round door's lower brass rim, as an occluder drawn in front of Tilly while she steps through the doorway:
  sprites/door_rim_front.png   the rim's lower arc only, cut from sprites/raw/door_open.png (same size and anchor as it,
                               so it lines up exactly: bottom centre 355.8, 478.1)
The doorway's rim is an ellipse ring: outside the opening, inside the rim's outer edge (both measured on
door_open.png). Only the arc below the doorway's floor (sprite y >= 150) is kept, so her head and body stay in front
of the rest of the door while her feet go behind the rim and the doorway's floor (she steps down onto the stairs).
Run from the adventure folder after build_paint_edits.py: python3 scripts/build_door_rim.py (Pillow, NumPy)."""
import numpy as np
from PIL import Image

im = np.asarray(Image.open('sprites/raw/door_open.png').convert('RGBA')).copy()
H, W = im.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]
# the doorway (stairs): centre x, y and radii, in door_open.png pixels. Since round 21 the open door is mirrored
# (build_paint_edits.py: the leaf hangs from the ring's left edge), so the doorway is right of the leaf
OPENING = (201, 103, 86, 77)
inside_opening = ((xx - OPENING[0]) / OPENING[2]) ** 2 + ((yy - OPENING[1]) / OPENING[3]) ** 2 < 1
ring = (im[..., 3] > 0) & ~inside_opening & (xx > 103) & (yy >= 150)
out = im.copy()
out[..., 3] = np.where(ring, im[..., 3], 0)
Image.fromarray(out, 'RGBA').save('sprites/door_rim_front.png')
print('sprites/door_rim_front.png', W, 'x', H, 'pixels kept', int(ring.sum()))
