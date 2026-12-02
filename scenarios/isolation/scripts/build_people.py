#!/usr/bin/env python3
"""The other people, from the owner's Gemini sheets (art Steps 23 and 24).

sprites/preacher.png      Preacher in the next yard cage, hands on the fence: a baked idle loop (still, nod, cough, smile)
sprites/face_shoes.png    the faces seen through the cell door's narrow wired-glass window, one sheet each:
sprites/face_dunleavy.png  a slice of the face the size of the window, blended with the painted glass
sprites/face_kroll.png
Run from the scenario folder, after scripts/build_backgrounds.py.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

def keyed_frames(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    lab, n = ndimage.label(~blue)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        m = lab[sl] == i
        if m.sum() < 3000:
            continue
        rgba = np.zeros(m.shape + (4,), np.uint8)
        rgba[..., :3] = a[sl]; rgba[..., 3] = m * 255          # no hole filling: the chain-link's holes stay see-through
        out.append((sl[1].start, rgba))
    return [f for _, f in sorted(out, key=lambda t: t[0])]

def shrink(rgba, k):
    h, w = rgba.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    rgb = np.asarray(Image.fromarray(rgba[..., :3]).resize(size, Image.BOX))
    al = np.asarray(Image.fromarray(rgba[..., 3]).resize(size, Image.BOX)) >= 160
    tint = rgb[..., 2].astype(int) - np.maximum(rgb[..., 0], rgb[..., 1]) > 25        # blue-screen fringe
    al = al & ~tint
    return np.dstack([rgb, al * 255]).astype(np.uint8)

def save_quantized(img, path, colours=32):
    q = np.asarray(Image.fromarray(img[..., :3]).quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB'))
    Image.fromarray(np.dstack([q, img[..., 3]]).astype(np.uint8), 'RGBA').save(path)

# ── Preacher: 92 game pixels tall, feet on one line ──
pf = keyed_frames('sprites/raw/preacher_raw.webp')
k = 92 / max(f.shape[0] for f in pf)
pf = [shrink(f, k) for f in pf]
W, H = max(f.shape[1] for f in pf) + 4, max(f.shape[0] for f in pf) + 2
def cell(f):
    c = np.zeros((H, W, 4), np.uint8)
    x0 = (W - f.shape[1]) // 2
    c[H - f.shape[0]:, x0:x0 + f.shape[1]] = f
    return c
LOOP = [0, 0, 0, 1, 0, 0, 0, 2, 2, 0, 0, 3, 3]
save_quantized(np.concatenate([cell(pf[i]) for i in LOOP], axis=1), 'sprites/preacher.png')
print(f'preacher: frame {W}x{H}, {len(LOOP)} columns')

# ── Faces: each tile cut as a rectangle (its backdrop reads as the corridor behind the glass) ──
a = np.asarray(Image.open('sprites/raw/faces_raw.webp').convert('RGB'))
COLS = [(129, 397), (408, 683), (693, 968), (978, 1247)]
ROWS = {'shoes': (3, 250), 'dunleavy': (262, 509), 'kroll': (518, 768)}
WIN = (816, 141, 34, 159)                       # the door window in the 960x720 space (left, top, width, height)
win_w, win_h = WIN[2], round(WIN[3] * 0.75)     # in screen pixels: the sprite is drawn at scale 1
glass = Image.open('backgrounds/cell_day.webp').convert('RGB').resize((960, 540), Image.BOX)
glass = np.asarray(glass.crop((WIN[0], round(WIN[1] * 0.75), WIN[0] + win_w, round(WIN[1] * 0.75) + win_h))).astype(float)
LOOPS = {'shoes': [0, 0, 0, 1, 0, 0, 2, 0, 0, 1], 'dunleavy': [0, 0, 0, 2, 0, 0, 3, 0], 'kroll': [0, 0, 3, 0, 0, 2, 0, 0]}
for who, (y0, y1) in ROWS.items():
    frames = []
    for x0, x1 in COLS:
        tile = a[y0:y1, x0:x1]
        th = tile.shape[0]
        slice_w = round(th * win_w / win_h)                 # a vertical slice of the face, the window's shape
        cx = (x1 - x0) // 2
        s = tile[:, cx - slice_w // 2: cx - slice_w // 2 + slice_w]
        s = s.astype(int).copy()
        blue = (s[..., 2] > 140) & (s[..., 2] - s[..., 0] > 90) & (s[..., 2] - s[..., 1] > 90)
        s[blue] = (34, 44, 42)                                # Gemini's blue backdrop left a band: the dark tier behind
        s = np.asarray(Image.fromarray(s.astype(np.uint8)).resize((win_w, win_h), Image.BOX)).astype(float)
        s = s * np.array([0.70, 0.76, 0.84])                  # behind wired glass: darker and a little blue-grey
        f = 0.66 * s + 0.34 * glass
        yy, xx = np.mgrid[0:win_h, 0:win_w]
        wire = (yy % 10 == 4) | (xx % 10 == 4)               # the wire grid inside the glass, in front of the face
        f[wire] = f[wire] * 0.55 + np.array([70, 78, 80]) * 0.45
        frames.append(f.astype(np.uint8))
    sheet = np.concatenate([frames[i] for i in LOOPS[who]], axis=1)
    save_quantized(np.dstack([sheet, np.full(sheet.shape[:2], 255, np.uint8)]), f'sprites/face_{who}.png', 24)
    print(f'face_{who}: frame {win_w}x{win_h}, {len(LOOPS[who])} columns')
