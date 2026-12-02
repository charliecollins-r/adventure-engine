#!/usr/bin/env python3
"""The yard's living things and the breakfast tray, from the owner's Gemini sheets (art Steps 25 to 29).

Keys out the blue, scales each sheet onto the rooms' 384x216 game-pixel grid and gives it its own small palette.
Run from the scenario folder (after build_backgrounds.py and build_state_sprites.py):

  sprites/dunleavy_smoke.png  Dunleavy smoking just outside the cage gate (Step 25). He is mirrored to face away
                              from the yard, and drawn BEHIND the gate: the painting's gate frame and rails are
                              copied back over him and a chain-link lattice is drawn across him, so the sheet is
                              the gate's panel area (x 18-68, y 50-210 game px) with only his visible pixels.
  sprites/yard_camera.png     the camera head turning, 14 columns, one per second of the 14 s `camera_sweep`
                              cycle (away 8 s, watching 6 s): the sprite follows it with `sync_cycle` (Step 27).
                              build_backgrounds.py paints the camera head out of the yard so only this one shows.
  sprites/drone.png           the drone hovering with the sock, 2 frames that flicker (Step 28)
  sprites/sock_on_roof.png    the sock lying on the cage roof, without Gemini's square of mesh (Step 29)
  sprites/food_slot_open.png  the open food slot WITH the tray on its shelf (Step 26), from food_slot_open_empty.png
and prints each sprite's fields.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

def keyed(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    return a, ~blue

def components(mask, min_px=3000):
    lab, _ = ndimage.label(mask)
    out = [(sl, lab[sl] == i) for i, sl in enumerate(ndimage.find_objects(lab), 1) if (lab[sl] == i).sum() >= min_px]
    return sorted(out, key=lambda t: t[0][1].start)

def rgba(a, sl, m):
    out = np.zeros(m.shape + (4,), np.uint8)
    out[..., :3] = a[sl]
    out[..., 3] = m * 255
    return out

def shrink(img, k):
    h, w = img.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    rgb = np.asarray(Image.fromarray(img[..., :3]).resize(size, Image.BOX))
    al = np.asarray(Image.fromarray(img[..., 3]).resize(size, Image.BOX)) >= 128
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = rgb
    out[..., 3] = al * 255
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)   # blue-screen fringe
    out[tint, :3] = (60, 60, 66)
    return out

def palette(imgs, colours):
    flat = np.concatenate([i[..., :3].reshape(-1, 3)[i[..., 3].reshape(-1) > 0] for i in imgs])
    side = int(np.ceil(np.sqrt(len(flat))))
    sample = np.zeros((side * side, 3), np.uint8); sample[:len(flat)] = flat
    pal = Image.fromarray(sample.reshape(side, side, 3)).quantize(colors=colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    def apply(img):
        q = np.asarray(Image.fromarray(img[..., :3]).quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB'))
        return np.dstack([q, img[..., 3]]).astype(np.uint8)
    return apply

def save(img, name):
    Image.fromarray(img, 'RGBA').save(f'sprites/{name}.png')

def paste(cell, f, x0, y0):
    """Alpha-paste f into cell with its top-left at (x0, y0), clipped."""
    h, w = f.shape[:2]
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(cell.shape[1], x0 + w), min(cell.shape[0], y0 + h)
    sub = f[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    on = sub[..., 3] > 0
    cell[cy0:cy1, cx0:cx1][on] = sub[on]

# ── Step 25: Dunleavy smoking behind the gate ──
DUN_H = 92                                    # game px, feet to crown: he stands just outside the gate
DUN_LOOP = [0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2, 1, 1, 1, 0, 0, 3, 3, 3, 3]   # lift, puff, breathe out, the watch
GATE = (18, 50, 68, 210)                      # the gate panel area in game px (x0, y0, x1, y1)
DUN_FEET = (43, 190)                          # bottom-centre of his feet, game px (hidden behind the bottom rail)

def gate_structure(x, y):
    """True where the painted gate (frame, middle rail, lock, bottom rail) is in front of him."""
    left = x <= 28
    right = x >= 59
    top = y <= 56
    rail = (y >= 114 - (x - 26) * 5 / 35) & (y <= 121 - (x - 26) * 8 / 35)
    bottom = y >= 206 - 0.6 * x
    return left | right | top | rail | bottom

def dunleavy():
    a, mask = keyed('sprites/raw/dunleavy_smoke_raw.webp')
    frames = []
    lab_all, _ = ndimage.label(mask)
    for sl, m in components(mask, 50000):
        m = m.copy()
        own = lab_all[sl][m][0]
        wide = m.mean(1) > 0.8                                # the ground line under his feet: drop it
        wide[:-30] = False
        m[wide] = False
        legs = m[-120:-20].sum(0)                                # the fence post is the first run of columns
        runs = np.flatnonzero(np.diff(np.r_[0, (legs > 0).astype(int), 0]))
        m[:, :runs[1] + 3] = False
        core = ndimage.binary_opening(m, iterations=6)        # drop the thin fence bar behind him
        lab, _ = ndimage.label(core)
        big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
        m &= ndimage.binary_dilation(big, iterations=7)
        m |= (lab_all[sl] != own) & (lab_all[sl] > 0)          # the smoke puff Gemini drew apart from him
        f = rgba(a, sl, m)
        ys, xs = np.nonzero(m)
        f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        frames.append(np.ascontiguousarray(f[:, ::-1]))       # face away from the yard
    k = DUN_H / np.median([f.shape[0] for f in frames])
    frames = [shrink(f, k) for f in frames]
    apply = palette(frames, 24)
    frames = [apply(f) for f in frames]
    gx0, gy0, gx1, gy1 = GATE
    W, H = gx1 - gx0, gy1 - gy0
    bg = np.asarray(Image.open('backgrounds/yard.webp').convert('RGB'))[2::5, 2::5]
    yy, xx = np.mgrid[gy0:gy1, gx0:gx1]
    front = gate_structure(xx, yy)
    lattice = ((xx + yy) % 7 == 0) | ((xx - yy) % 7 == 0)
    mesh = np.array([122, 131, 136], np.uint8)
    cells = []
    for f in frames:
        cell = np.zeros((H, W, 4), np.uint8)
        # head anchored (the arm swings, the body stays put)
        top = f[: f.shape[0] // 4, :, 3] > 0
        cx = np.nonzero(top.any(0))[0].mean()
        paste(cell, f, int(round(DUN_FEET[0] - gx0 - cx)), DUN_FEET[1] - gy0 - f.shape[0])
        him = cell[..., 3] > 0
        cell[him & lattice & ~front, :3] = mesh                # the chain-link in front of him
        cell[him & front, :3] = bg[gy0:gy1, gx0:gx1][him & front]   # the gate's frame and rails in front of him
        cells.append(cell)
    sheet = np.concatenate([cells[i] for i in DUN_LOOP], axis=1)
    save(sheet, 'dunleavy_smoke')
    print(f'dunleavy_smoke: frame {W}x{H}, {len(DUN_LOOP)} columns, position ({(gx0 + gx1) / 2 * 2.5}, {gy1 * 720 / 216:.1f}), scale 2.5')

# ── Step 27: the yard camera ──
CAM_POLE_W = 5                                # the painted pole is 5 game px wide
CAM_AT = (242.5, 66)                          # where the sprite's pole ends on the painted pole, game px
CAM_LOOP = [1, 2, 3, 3, 3, 3, 3, 2, 1, 0, 0, 0, 0, 0]   # one column per second: away 8 s, then watching 6 s

def camera():
    a, mask = keyed('sprites/raw/camera_raw.webp')
    raw = []
    for sl, m in components(mask, 20000):
        f = rgba(a, sl, m)
        foot = m[-30:]
        cols = np.nonzero(foot.any(0))[0]
        raw.append((f, (cols.min() + cols.max() + 1) / 2, cols.max() + 1 - cols.min()))
    k = CAM_POLE_W / np.median([w for _, _, w in raw])
    frames = [(shrink(f, k), c * k) for f, c, _ in raw]
    apply = palette([f for f, _ in frames], 16)
    frames = [(apply(f), c) for f, c in frames]
    left = max(c for _, c in frames)
    right = max(f.shape[1] - c for f, c in frames)
    half = int(np.ceil(max(left, right))) + 1
    H = max(f.shape[0] for f, _ in frames)
    cells = []
    for f, c in frames:
        cell = np.zeros((H, 2 * half, 4), np.uint8)
        paste(cell, f, int(round(half - c)), H - f.shape[0])
        cells.append(cell)
    save(np.concatenate([cells[i] for i in CAM_LOOP], axis=1), 'yard_camera')
    print(f'yard_camera: frame {2 * half}x{H}, {len(CAM_LOOP)} columns, position ({CAM_AT[0] * 2.5}, {CAM_AT[1] * 720 / 216:.1f}), scale 2.5')

# ── Step 28: the drone ──
DRONE_W = 34
def drone():
    a, mask = keyed('sprites/raw/drone_raw.webp')
    raw = [rgba(a, sl, m) for sl, m in components(mask, 20000)]
    k = DRONE_W / np.median([f.shape[1] for f in raw])
    fs = [shrink(f, k) for f in raw]
    apply = palette(fs, 16)
    fs = [apply(f) for f in fs]
    W, H = max(f.shape[1] for f in fs), max(f.shape[0] for f in fs)
    cells = []
    for f in fs:
        cell = np.zeros((H, W, 4), np.uint8)
        paste(cell, f, (W - f.shape[1]) // 2, H - f.shape[0])
        cells.append(cell)
    save(np.concatenate(cells, axis=1), 'drone')
    print(f'drone: frame {W}x{H}, 2 columns, scale 2.5')

# ── Step 29: the sock on the roof (the painting already has the roof's mesh) ──
SOCK_W = 22
def sock():
    a, mask = keyed('sprites/raw/sock_roof_raw.webp')
    core = ndimage.binary_opening(mask, iterations=9)          # the mesh wires are thin: only the sock survives
    lab, _ = ndimage.label(core)
    big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    m = mask & ndimage.binary_dilation(big, iterations=9)
    lab, _ = ndimage.label(m)
    m = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    ys, xs = np.nonzero(m)
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    f = rgba(a, sl, m[sl])
    f = shrink(f, SOCK_W / f.shape[1])
    f = palette([f], 12)(f)
    save(f, 'sock_on_roof')
    print(f'sock_on_roof: frame {f.shape[1]}x{f.shape[0]}, scale 2.5')

# ── Step 26: the tray on the open slot ──
TRAY_W = 30                                   # game px
TRAY_AT = (150, 198)                          # bottom-centre on the slot's shelf, in food_slot_open's own pixels
def tray():
    a, mask = keyed('sprites/raw/tray_raw.webp')
    (sl, m), = components(mask, 100000)
    f = shrink(rgba(a, sl, m), TRAY_W / m.shape[1])
    f = palette([f], 16)(f)
    f = np.repeat(np.repeat(f, 5, 0), 5, 1)                    # the slot sprite is in screen pixels, 5 per game px
    slot = np.asarray(Image.open('sprites/food_slot_open_empty.png').convert('RGBA')).copy()
    # build_state_sprites.py snaps the slot's crop to whole game pixels, so its grid starts at 0
    x0 = TRAY_AT[0] - f.shape[1] // 2; x0 -= x0 % 5
    y0 = TRAY_AT[1] - f.shape[0];      y0 -= y0 % 5
    paste(slot, f, x0, y0)
    save(slot, 'food_slot_open')
    print(f'food_slot_open: tray pasted at ({x0}, {y0}), {f.shape[1]}x{f.shape[0]}')

if __name__ == '__main__':
    camera()
    dunleavy()
    drone()
    sock()
    tray()
