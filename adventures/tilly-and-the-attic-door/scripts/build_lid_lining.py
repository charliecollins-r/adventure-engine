"""The chest lid with Grandpa's drawing gone, for after Tilly unpins it and takes it with her:
  sprites/lid_lining.png   the owner's repainted lid (backgrounds/edit_raw/chest_closeup_empty_lid.webp, a Nano Banana
                           edit of the close-up with the paper masked) cut to the paper's area, laid over the painting
Gemini re-renders the whole picture a little softer, shifted and darker, so only the edited area is used:
  1. the edit is lined up with the close-up on its unchanged parts (advkit.sprites.align_edit, the masked box left out);
  2. the area taken is the masked box, plus every star (in the painting or in the edit) that its edge cuts through,
     so no half star is left at the seam: the seam runs over plain blue planks only;
  3. the edit's light is matched to the painting's: the colour difference, measured on the blue planks just outside
     the area and smoothed (a normalized Gaussian), is added to the edit, so the planks carry on at the same brightness;
  4. the patch fades into the painting over its outer FADE px.
It prints where build_adventure.py anchors it (bottom centre, 960x720 space) and its scale, from how the close-up is
drawn (object-fit: cover, 960x540).
Run from the adventure folder: python3 scripts/build_lid_lining.py [preview.png] (Pillow, NumPy, OpenCV)."""
import os, sys
import cv2, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.sprites import load_rgb, align_edit

im = load_rgb('backgrounds/chest_closeup.webp').astype(np.float32)
H, W = im.shape[:2]
MASK = (474, 120, 956, 454)                     # the runbook's magenta box: the paper (480, 126, 950, 448) grown by 6
LID = (246, 1186, 96, 470)                      # the lid's inner planks (x0, x1, y0, y1)
FADE = 8                                        # the patch reaches this far past the area, fading out

ed = align_edit(im.astype(np.uint8), 'backgrounds/edit_raw/chest_closeup_empty_lid.webp', keep_out=MASK).astype(np.float32)


def blue(px):
    """The lid's blue paint (anything else is a star, its outline, the teddy or the boat)."""
    return px[..., 2] > px[..., 0] + 25


# 2. the area: the box, grown over every star its edge cuts (in either picture), until no star crosses its edge
lidm = np.zeros((H, W), np.uint8); lidm[LID[2]:LID[3], LID[0]:LID[1]] = 1
area = np.zeros((H, W), np.uint8); area[MASK[1]:MASK[3], MASK[0]:MASK[2]] = 1
for pic in (im, ed, im, ed):
    starry = (~blue(pic)).astype(np.uint8) * lidm
    n, lab, stats, _ = cv2.connectedComponentsWithStats(starry)
    ring = cv2.dilate(area, np.ones((5, 5), np.uint8)) - area
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        comp = lab == i
        if a < 6000 and w < 110 and h < 110 and (ring.astype(bool) & comp).any():
            area |= cv2.dilate(comp.astype(np.uint8), np.ones((9, 9), np.uint8))
area &= lidm                                    # never past the lid's planks (the rim, the teddy, the boat stay)

# 3. the light: the painting minus the edit on blue planks just outside the area, smoothed and spread over it
near = cv2.dilate(area, np.ones((61, 61), np.uint8)).astype(bool) & ~cv2.dilate(area, np.ones((7, 7), np.uint8)).astype(bool)
w8 = (near & blue(im) & blue(ed) & (lidm > 0)).astype(np.float32)
SIG = 40
den = cv2.GaussianBlur(w8, (0, 0), SIG)
fix = np.dstack([cv2.GaussianBlur((im - ed)[..., c] * w8, (0, 0), SIG) for c in range(3)]) / np.maximum(den, 1e-4)[..., None]
# far inside the area the measurement thins out: blend toward the ring's mean difference there
mean = (im - ed)[w8 > 0].mean(axis=0)
conf = np.clip(den / 0.08, 0, 1)[..., None]
fix = fix * conf + mean * (1 - conf)
fill = np.clip(ed + fix, 0, 255)

# 4. alpha: solid over the area, fading over FADE px outside it; cut to the box the area needs
d = cv2.distanceTransform((area == 0).astype(np.uint8), cv2.DIST_L2, 5)
al = np.clip(1 - d / FADE, 0, 1) ** 1.5
ys, xs = np.nonzero(al > 0)
bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
rgba = np.dstack([fill, al * 255]).astype(np.uint8)[by0:by1, bx0:bx1]
Image.fromarray(rgba, 'RGBA').save('sprites/lid_lining.png')

# where it goes: the close-up is drawn with object-fit: cover on 960x540, centred
s = max(960 / W, 540 / H); ox = (960 - W * s) / 2; oy = (540 - H * s) / 2
cx = (bx0 + bx1) / 2 * s + ox
bottom = by1 * s + oy
print('sprites/lid_lining.png', rgba.shape[1], 'x', rgba.shape[0], f'anchor ({cx:.1f}, {bottom / 0.75:.1f}) scale {s:.4f}',
      f'light fix {np.round(mean, 1).tolist()}')
if len(sys.argv) > 1:                            # the close-up with it in place, to look at
    prev = im.copy(); a3 = al[..., None]
    prev = fill * a3 + prev * (1 - a3)
    Image.fromarray(prev.astype(np.uint8)).save(sys.argv[1])
