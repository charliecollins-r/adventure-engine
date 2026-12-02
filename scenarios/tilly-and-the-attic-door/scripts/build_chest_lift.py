"""The toy chest's lid lifting, from art already in the room: sprites/chest_lift.png, 4 frames the size and place of
sprites/chest_open.png (bottom-centre at 150.7, 478.1):
  1-2  the painted closed lid (cut from backgrounds/attic.webp) popping up 5 px, then 14 px and tipping back a
       little, with a warm glow from inside showing in the gap
  3    the open chest (sprites/chest_open.png) with a soft glow over the toys
  4    the open chest
Played once (loop: false) when the star key opens the chest, then sprites/chest_open.png takes over.
Run from the scenario folder after build_paint_edits.py: python3 scripts/build_chest_lift.py (Pillow, NumPy, OpenCV)."""
import cv2
import numpy as np
from PIL import Image

bg = Image.open('backgrounds/attic.webp').convert('RGBA')
op = Image.open('sprites/chest_open.png').convert('RGBA')
W, H = op.size
X0, Y0 = 61, 314                         # chest_open.png's top-left in the painting (bottom-centre 216, 510)
room = bg.crop((X0, Y0, X0 + W, Y0 + H))
LID = (4, 92, 302, 166)                  # the closed lid in that crop: from its dome down to the seam
SEAM = LID[3]

def glow(h, w, strength):
    """The inside of the chest: dark wood, lit warm from the toys."""
    yy, xx = np.mgrid[0:h, 0:w]
    g = np.clip(1 - np.abs(xx - w * 0.55) / (w * 0.55), 0, 1) ** 1.5 * strength * (0.45 + 0.55 * yy / max(1, h - 1))
    g = np.clip(g, 0, 1); rgb = np.stack([60 + 190 * g, 38 + 150 * g, 30 + 70 * g], -1)
    return Image.fromarray(np.dstack([rgb, np.full((h, w), 255)]).astype(np.uint8), 'RGBA')

def lifted(dy, squash):
    f = room.copy()
    lid = room.crop(LID)
    lh = int(lid.height * squash)
    lid = lid.resize((lid.width, lh), Image.LANCZOS)
    gap_top = SEAM - dy - 4
    f.paste(glow(SEAM - gap_top + 2, LID[2] - LID[0] - 44, 0.6 + dy / 25), (LID[0] + 22, gap_top))
    f.alpha_composite(lid, (LID[0], SEAM - dy - lh))
    # only the pixels that changed from the room are drawn (the rest is the painting itself)
    a = np.asarray(f).astype(int); r = np.asarray(room).astype(int)
    diff = np.abs(a[..., :3] - r[..., :3]).max(2) > 3
    # keep only the lid and the gap: close small holes, then drop the specks where the shifted wall barely differs
    # from the wall (separate little islands around the dome)
    m = cv2.morphologyEx(diff.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    big = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 400]
    m = np.isin(lab, big)
    out = np.asarray(f).copy(); out[..., 3] = cv2.GaussianBlur(np.where(m, 255, 0).astype(np.float32), (0, 0), 1.2).astype(np.uint8)
    # anything the lid used to cover above its new top is wall again: the room already shows the closed lid there,
    # so cover the old dome with the wall colour from just above it
    top_old, top_new = LID[1], SEAM - dy - lh
    if top_new > top_old:
        wall = np.asarray(room)[max(0, top_old - 6):top_old - 1].mean(0)
        out[top_old:top_new, LID[0]:LID[2], :3] = wall[LID[0]:LID[2], :3]
        out[top_old:top_new, LID[0]:LID[2], 3] = 255
    return Image.fromarray(out, 'RGBA')

def open_glow():
    f = op.copy()
    g = Image.new('RGBA', op.size, (0, 0, 0, 0)); ga = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    a = np.clip(1 - np.hypot((xx - W * 0.5) / (W * 0.45), (yy - H * 0.55) / (H * 0.35)), 0, 1) ** 1.5 * 0.35
    ga[..., 0], ga[..., 1], ga[..., 2] = 255, 225, 140
    ga[..., 3] = (a * 255 * (np.asarray(op)[..., 3] > 0)).astype(np.uint8)
    f.alpha_composite(Image.fromarray(ga, 'RGBA'))
    return f

frames = [lifted(5, 1.0), lifted(14, 0.86), open_glow(), op]
sheet = Image.new('RGBA', (W * len(frames), H), (0, 0, 0, 0))
for i, f in enumerate(frames): sheet.paste(f, (i * W, 0))
sheet.save('sprites/chest_lift.png'); print('chest_lift', len(frames), 'frames', W, 'x', H)
