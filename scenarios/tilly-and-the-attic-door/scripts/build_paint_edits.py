"""Merge the owner's Gemini edits (backgrounds/edit_raw/) into the original attic painting, taking ONLY the edited areas:
  backgrounds/attic.webp     the original with Pepper's yo-yo painted out (the room's background)
  sprites/yoyo_on_horse.png  the yo-yo and its string, cut from the original: shown until Tilly takes it
  sprites/door_open.png      the open round door and its swung-out leaf, from the door edit: shown once the code is in
Gemini re-renders the whole picture, so each edit is first aligned to the original (ORB + RANSAC homography on the
unchanged parts), then only the edited rectangle is used, with a feathered edge. The original stays in
backgrounds/source/attic_original.webp. Run from the scenario folder: python3 scripts/build_paint_edits.py"""
import cv2, numpy as np
ORIG = 'backgrounds/source/attic_original.webp'
YOYO = (0.565, 0.455, 0.605, 0.625)       # x0 y0 x1 y1 as fractions: the yo-yo and its string
DOOR = (0.322, 0.365, 0.552, 0.665)       # the doorway and the open leaf (which covers the keypad)

orig = cv2.imread(ORIG); H, W = orig.shape[:2]
def rect(r): x0, y0, x1, y1 = r; return int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H)
def align(path, r):
    edit = cv2.imread(path)
    m = np.full((H, W), 255, np.uint8); x0, y0, x1, y1 = rect(r); m[y0 - 20:y1 + 20, x0 - 20:x1 + 20] = 0
    orb = cv2.ORB_create(6000)
    ko, do = orb.detectAndCompute(cv2.cvtColor(orig, cv2.COLOR_BGR2GRAY), m)
    ke, de = orb.detectAndCompute(cv2.cvtColor(edit, cv2.COLOR_BGR2GRAY), None)
    mt = sorted(cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(de, do), key=lambda q: q.distance)[:800]
    Hm, inl = cv2.findHomography(np.float32([ke[q.queryIdx].pt for q in mt]), np.float32([ko[q.trainIdx].pt for q in mt]), cv2.RANSAC, 3.0)
    w = cv2.warpPerspective(edit, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    print(path, int(inl.sum()), 'inliers')
    return w
def feather(r, f=6):
    x0, y0, x1, y1 = rect(r); m = np.zeros((H, W), np.float32); m[y0 + f:y1 - f, x0 + f:x1 - f] = 1
    return cv2.GaussianBlur(m, (0, 0), f)

no_yoyo = align('backgrounds/edit_raw/attic_no_yoyo.webp', YOYO)
my = feather(YOYO)[..., None]
bg = (no_yoyo * my + orig * (1 - my)).astype(np.uint8)
# (the background is written after Pass 2 below)

def sprite(src, base, r, out, thresh=18):
    """The pixels of src that differ from base inside r, as a trimmed RGBA sprite; returns its box."""
    x0, y0, x1, y1 = rect(r)
    d = np.abs(src.astype(float) - base.astype(float)).max(2)[y0:y1, x0:x1]
    a = np.clip((d - thresh) / 20, 0, 1).astype(np.float32)
    a = cv2.dilate(a, np.ones((5, 5), np.uint8)); a = cv2.GaussianBlur(a, (0, 0), 1.2)
    a *= feather(r, 3)[y0:y1, x0:x1]
    ys, xs = np.where(a > 0.05); a0, a1, b0, b1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgb = cv2.cvtColor(src[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)
    rgba = np.dstack([rgb, (a * 255).astype(np.uint8)])[a0:a1, b0:b1]
    from PIL import Image; Image.fromarray(rgba, 'RGBA').save(out)
    box = (x0 + b0, y0 + a0, x0 + b1, y0 + a1); print(out, 'box', box, 'size', rgba.shape[1], 'x', rgba.shape[0]); return box

sprite(orig, bg, YOYO, 'sprites/yoyo_on_horse.png')
door = align('backgrounds/edit_raw/attic_door_open.webp', DOOR)
door = (door * feather(DOOR, 8)[..., None] + bg * (1 - feather(DOOR, 8)[..., None])).astype(np.uint8)
sprite(door, bg, DOOR, 'sprites/door_open.png', thresh=14)

# ── Pass 2 (Dec 2026): the magnet and the key's sparkle painted out of the room, the chest open, Pepper gone ──
MAGNET = (0.200, 0.300, 0.250, 0.385)     # the magnet on the shelf
GLINT = (0.385, 0.862, 0.420, 0.930)      # the key glinting in the floor crack
CHEST = (0.045, 0.405, 0.270, 0.665)      # the chest's lid and the wall above it
PEPPER = (0.530, 0.370, 0.785, 0.760)     # Pepper and her rockers
mg = align('backgrounds/edit_raw/attic_no_magnet_glint.webp', MAGNET)
bg2 = bg.copy()
for r in (MAGNET, GLINT):
    f = feather(r, 4)[..., None]
    bg2 = (mg * f + bg2 * (1 - f)).astype(np.uint8)
cv2.imwrite('backgrounds/attic.webp', bg2, [cv2.IMWRITE_WEBP_QUALITY, 96])
sprite(bg, bg2, MAGNET, 'sprites/magnet_on_shelf.png')           # shown until Tilly takes the magnet
sprite(bg, bg2, GLINT, 'sprites/key_glint.png', thresh=12)       # shown until the key is fished out
ch = align('backgrounds/edit_raw/attic_chest_open.webp', CHEST)
f = feather(CHEST, 6)[..., None]; ch = (ch * f + bg2 * (1 - f)).astype(np.uint8)
sprite(ch, bg2, CHEST, 'sprites/chest_open.png', thresh=14)      # shown once the chest is unlocked
pp = align('backgrounds/edit_raw/attic_no_pepper.webp', PEPPER)
f = feather(PEPPER, 6)[..., None]; pp = (pp * f + bg2 * (1 - f)).astype(np.uint8)
sprite(pp, bg2, PEPPER, 'sprites/pepper_gone.png', thresh=14)    # covers the painted Pepper while Tilly rides her
