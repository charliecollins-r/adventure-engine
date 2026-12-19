"""Build the opening's sprites cut from the owner's paintings (idempotent).

    cd adventures/the-harvest && python3 scripts/build_intro_v2_sprites.py

Inputs: intro/sprites/raw/harvester_edge.webp (the leading edge of the harvester, painted, on #0000FF, for the
stars-out scene) and two paintings (intro/backgrounds/): intro_panel.webp (door open) and intro_panel_empty.webp
(the same, door removed).

Outputs (intro/sprites/):
  panel_door.png  the service door swinging open on its hinge, 8 frames: shut over the opening, turning edge-on, then
      open as painted. Cut from intro_panel.webp by its difference from intro_panel_empty.webp.
  harvester_edge.png  keyed, painted alpha.
Prints the frame sizes and placements for first_floor/opening.py. (The pilot's sheets this script used to cut, the
panel poses and a swim cycle, are retired: the pilot is build_eva_v3.py's and build_eva_tune.py's.)
"""
import json
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import keying  # noqa: E402

RAW = 'intro/sprites/raw'
OUT = 'intro/sprites'


def key_blue(path, soft=False):
    """Hard edges (blue's lead under 85) for the pilot, a soft edge for the painted harvester; no blue fringe on the edges."""
    return keying.key_file(path, soft=(150, 70), hard=None if soft else 85, despill=10, despill_where='edge')


info = {}

# ── the harvester's edge: soft painted alpha, trimmed ──
h = Image.fromarray(key_blue(f'{RAW}/harvester_edge.webp', soft=True))
h = h.crop(h.getbbox())
h.save(f'{OUT}/harvester_edge.png')
info['harvester_edge'] = {'frame_width': h.width, 'frame_height': h.height}

# ── the panel door: cut from the painting, swung on its hinge ──
A = np.asarray(Image.open('intro/backgrounds/source/intro_panel.webp').convert('RGB')).astype(np.float32)
Bimg = Image.open('intro/backgrounds/source/intro_panel_empty.webp').convert('RGB').resize((A.shape[1], A.shape[0]), Image.LANCZOS)
B = np.asarray(Bimg).astype(np.float32)
diff = np.abs(A - B).sum(axis=2)
roi = np.zeros_like(diff, bool)
roi[100:720, 1080:1340] = True                     # the open door's neighbourhood (1376x768 pixels)
m = (diff > 70) & roi
m = ndimage.binary_closing(m, iterations=4)
m = ndimage.binary_fill_holes(m)
lab, n = ndimage.label(m)
m = lab == (np.argmax(ndimage.sum(m, lab, range(1, n + 1))) + 1)
m = ndimage.binary_opening(m, iterations=2)
m = ndimage.binary_erosion(m, iterations=3)          # shed the sliver of gold foil the difference picks up at the edges
ys, xs = np.where(m)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
door = np.dstack([A, m * 255]).astype(np.uint8)[y0:y1 + 1, x0:x1 + 1]
door_img = Image.fromarray(door)
hinge = x0                                          # the door hangs from the opening's right edge
open_w = x1 - x0 + 1
# the opening it covers when shut: the dark frame in the empty painting, left of the hinge
gray = B.mean(axis=2)
row = gray[(y0 + y1) // 2, :hinge]
dark = np.where(row < 70)[0]
opening_left = int(dark[dark > hinge - 420].min()) if len(dark) else hinge - 300
shut_w = hinge - opening_left
H = y1 - y0 + 1
W = x1 - opening_left + 1                           # every frame spans from the opening's left edge to the open door's edge
frames = []
widths = [(-1, 1.0), (-1, 0.62), (-1, 0.3), (0, 0.04), (1, 0.3), (1, 0.6), (1, 0.85), (1, 1.0)]
inside = door_img.transpose(Image.FLIP_LEFT_RIGHT)   # the door's other face, seen while it is shut
for side, k in widths:
    f = Image.new('RGBA', (W, H))
    if side < 0:
        w = max(2, int(shut_w * k))
        part = inside.resize((w, H), Image.LANCZOS)
        shade = Image.new('RGBA', part.size, (0, 0, 0, int(90 * (1 - k))))
        part = Image.alpha_composite(part, Image.composite(shade, Image.new('RGBA', part.size), part.split()[3]))
        f.alpha_composite(part, (hinge - opening_left - w, 0))
    elif side == 0:
        part = door_img.resize((max(3, int(open_w * k)), H), Image.LANCZOS)
        f.alpha_composite(part, (hinge - opening_left - part.width // 2, 0))
    else:
        w = max(2, int(open_w * k))
        part = door_img.resize((w, H), Image.LANCZOS)
        f.alpha_composite(part, (hinge - opening_left, 0))
    frames.append(f)
door_sheet = Image.new('RGBA', (W * len(frames), H))
for i, f in enumerate(frames): door_sheet.alpha_composite(f, (i * W, 0))
door_sheet.save(f'{OUT}/panel_door.png')
# placement in the 960x720 authoring space (the painting is drawn cover-fitted into 960x540: 1376 px -> 960)
k = 960 / A.shape[1]
info['panel_door'] = {'frame_width': W, 'frame_height': H, 'frames': len(frames), 'scale': round(k, 4),
                      'anchor_x': round((opening_left + W / 2) * k), 'anchor_y': round((y1 + 1) * 720 / A.shape[0]),
                      'hinge_x': round(hinge * k), 'opening_left_x': round(opening_left * k)}
print(json.dumps(info, indent=1, default=int))
