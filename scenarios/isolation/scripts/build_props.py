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
  sprites/shower_fan.png      the fan's blades turning inside the painted housing (Step 30)
  sprites/shower_drips.png    drips and steam under the shower head (Step 31)
  sprites/shelf_*.png, dish_soap.png  the shelf items and the soap in the shower dish (Step 32)
  items/<item>.png            inventory icons (Steps 33 to 36 and 38), 28 icon pixels drawn 8x
  sprites/chow_ruiz.png, chow_tank.png  Ruiz and Tank sitting behind the chow hall tables (Step 37, rows 1 and 2)
  sprites/chow_shoes.png, chow_guard.png  Shoes behind the serving counter and the guard by the detector (Step 37b)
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
    """Box-filter down by k, averaging colour over the figure's own pixels only (never the blue screen)."""
    h, w = img.shape[:2]
    size = (max(1, round(w * k)), max(1, round(h * k)))
    a = (img[..., 3] > 0).astype(np.float32)
    def box(ch):
        return np.asarray(Image.fromarray(ch.astype(np.float32), 'F').resize(size, Image.BOX))
    cov = box(a)
    rgb = np.dstack([box(img[..., c] * a) for c in range(3)]) / np.maximum(cov, 1e-6)[..., None]
    al = cov >= 0.5
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[..., :3] = np.clip(rgb, 0, 255)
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

def dunleavy_frames():
    """Dunleavy's four frames from the Step 25 sheet, cut out (no post, bar or ground line), facing left."""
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
    return frames

def dunleavy():
    frames = dunleavy_frames()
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
    save(np.concatenate(cells, axis=1), 'source/drone')   # only an input to the fly-in below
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
    f = np.pad(f, ((1, 1), (1, 1), (0, 0)))                    # a dark outline, so it reads against the roof mesh
    al = f[..., 3] > 0
    ring = ndimage.binary_dilation(al) & ~al
    f[ring] = (28, 28, 32, 255)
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
    slot = np.asarray(Image.open('sprites/source/food_slot_open_empty.png').convert('RGBA')).copy()
    # build_state_sprites.py snaps the slot's crop to whole game pixels, so its grid starts at 0
    x0 = TRAY_AT[0] - f.shape[1] // 2; x0 -= x0 % 5
    y0 = TRAY_AT[1] - f.shape[0];      y0 -= y0 % 5
    paste(slot, f, x0, y0)
    save(slot, 'food_slot_open')
    print(f'food_slot_open: tray pasted at ({x0}, {y0}), {f.shape[1]}x{f.shape[0]}')

# ── Step 30: the shower fan, its blades turning inside the painted housing (on the side wall, so squashed) ──
FAN_BOX = (34, 20, 49, 46)                    # the painted fan's round opening, game px (x0, y0, x1, y1)
def fan():
    a, mask = keyed('sprites/raw/shower_fan_raw.webp')
    x0, y0, x1, y1 = FAN_BOX
    W, H = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:H, 0:W]
    ell = ((xx + 0.5 - W / 2) / (W / 2)) ** 2 + ((yy + 0.5 - H / 2) / (H / 2)) ** 2 <= 1
    cells = []
    for sl, m in components(mask, 20000):
        f = rgba(a, sl, m)
        h, w = m.shape
        r = int(min(h, w) * 0.36)                             # the round opening inside the square frame
        cy, cx = h // 2, w // 2
        f = f[cy - r:cy + r, cx - r:cx + r].copy()
        f[f[..., 3] == 0] = (28, 40, 42, 255)                 # the dark duct behind the blades
        small = np.asarray(Image.fromarray(f[..., :3]).resize((W, H), Image.BOX))
        cell = np.zeros((H, W, 4), np.uint8)
        cell[..., :3] = small
        cell[..., 3] = ell * 255
        cells.append(cell)
    apply = palette(cells, 10)
    save(np.concatenate([apply(c) for c in cells], axis=1), 'shower_fan')
    print(f'shower_fan: frame {W}x{H}, {len(cells)} columns, position ({(x0 + x1) / 2 * 2.5}, {y1 * 720 / 216:.1f}), scale 2.5')

# ── Step 31: drips falling from the shower head and steam rising ──
DRIP_K = 0.09
DRIP_TOP = (191.5, 40)                        # the shower head's face, game px: the frames hang from here
def drips():
    a, mask = keyed('sprites/raw/shower_drips_raw.webp')
    lab, _ = ndimage.label(mask)
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if sl[0].start < 5:                                   # Gemini drew the shower head anyway: drop it
            mask[lab == i] = False
    q = a.shape[1] // 4
    cells = []
    for i in range(4):
        sl = (slice(60, a.shape[0]), slice(i * q, (i + 1) * q))
        c = shrink(rgba(a, sl, mask[sl]), DRIP_K)
        dark = (c[..., 3] > 0) & (c[..., :3].astype(int).sum(2) < 330)   # at this size the drops' outlines read as dirt
        c[dark, :3] = (150, 196, 196)
        cells.append(c)
    apply = palette(cells, 10)
    H, W = cells[0].shape[:2]
    save(np.concatenate([apply(c) for c in cells], axis=1), 'shower_drips')
    print(f'shower_drips: frame {W}x{H}, 4 columns, position ({DRIP_TOP[0] * 2.5}, {(DRIP_TOP[1] + H) * 720 / 216:.1f}), scale 2.5')

# ── Step 32: the cell shelf's toilet paper, toothpaste and request form, and the soap in the shower dish ──
SHELF = {   # name: (frame in the sheet, size in game px along its longest side)
    'shelf_toilet_paper': (0, 7), 'shelf_toothpaste': (1, 8), 'dish_soap': (2, 10), 'shelf_form': (3, 9)}
def shelf():
    a, mask = keyed('sprites/raw/shelf_items_raw.webp')
    comps = components(mask, 5000)
    for name, (i, size) in SHELF.items():
        sl, m = comps[i]
        f = rgba(a, sl, m)
        f = shrink(f, size / max(f.shape[:2]))
        f = palette([f], 8)(f)
        save(f, name)
        print(f'{name}: frame {f.shape[1]}x{f.shape[0]}, scale 2.5')

# ── Steps 33 and 34: inventory icons, big square pixels ──
ICON_PX = 28                                  # the longest side in icon pixels; drawn 8x (224 px files)
ICONS = {
    'icons_1': ['styrofoam_cup', 'butter_foil', 'spork', None,       # its 'bent spork' was a plain spoon: Step 39 redid it
                'blanket_thread', 'bread_pawn', 'fishing_line'],
    'icons_2': ['hook_line', 'kite', 'pencil_stub', 'order_kite', 'broken_radio', 'cleaned_radio', 'toothpaste', 'fixed_radio'],
    'icons_3': ['stamp_book', 'steel_mirror', 'soap_bar', 'hair_clump', 'toilet_paper', 'wet_paper', 'blank_head'],
    'icons_4': ['dummy_head', 'sheet_strip', 'hacksaw_blade', 'wrapped_blade', 'penlight', 'tunnel_map', None],   # the sock is no item
    'icons_5': ['steel_spoon', 'pie_tin', 'ruiz_marker'],
    'icons_6': ['bent_spork'],                     # Step 39: the spork bent into a hook (sheet 1's was a plain spoon)
}
def icons():
    import os
    os.makedirs('items', exist_ok=True)
    for sheet, names in ICONS.items():
        a, mask = keyed(f'sprites/raw/{sheet}_raw.webp')
        lab, _ = ndimage.label(mask)                                              # drop the thin frames Gemini drew round the icons
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if h > 120 and w > 120 and (lab[sl] == i).sum() < 0.2 * h * w:
                mask[lab == i] = False
        groups, _ = ndimage.label(ndimage.binary_dilation(mask, iterations=18))   # an object's loose bits stay with it
        boxes = [sl for sl in ndimage.find_objects(groups) if (mask[sl] & (groups[sl] > 0)).sum() > 3000]
        boxes.sort(key=lambda sl: ((sl[0].start + sl[0].stop) // 600, sl[1].start))   # rows, then left to right
        assert len(boxes) == len(names), (sheet, len(boxes))
        for sl, name in zip(boxes, names):
            if name is None:
                continue
            m = mask[sl]
            f = rgba(a, sl, m)
            ys, xs = np.nonzero(m)
            f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            f = shrink(f, ICON_PX / max(f.shape[:2]))
            f = palette([f], 12)(f)
            side = ICON_PX + 2
            cell = np.zeros((side, side, 4), np.uint8)
            paste(cell, f, (side - f.shape[1]) // 2, (side - f.shape[0]) // 2)
            Image.fromarray(np.repeat(np.repeat(cell, 8, 0), 8, 1), 'RGBA').save(f'items/{name}.png')
        print(f'{sheet}: {len([n for n in names if n])} icons')

# ── Step 37: Ruiz and Tank sitting at the chow hall tables (rows 1 and 2 of the sheet) ──
PEOPLE = {   # name: (row, game px from the crown to the table edge, loop of frames)
    'ruiz': (0, 32, [0, 0, 0, 1, 1, 0, 0, 2, 2, 0, 0, 3, 3]),
    'tank': (1, 34, [0, 0, 1, 1, 1, 0, 0, 2, 2, 0, 3, 3, 3]),
}
def people():
    a, mask = keyed('sprites/raw/chow_people_raw.webp')
    rh, cw = a.shape[0] // 4, a.shape[1] // 4
    for name, (row, size, loop) in PEOPLE.items():
        band = mask[row * rh:(row + 1) * rh]
        # the table edge: the first row from the top where the drawing spans most of every frame
        wide = np.array([min(band[y, c * cw:(c + 1) * cw].mean() for c in range(4)) for y in range(rh)])
        edge = int(np.argmax(wide > 0.6))
        sl = (slice(row * rh, row * rh + edge), slice(0, a.shape[1]))
        m = mask[sl].copy()
        ys = np.nonzero(m.any(1))[0]
        top = ys.min()
        k = size / (edge - top)
        frames = [shrink(rgba(a, (slice(row * rh + top, row * rh + edge), slice(c * cw, (c + 1) * cw)),
                              m[top:, c * cw:(c + 1) * cw]), k) for c in range(4)]
        xs = [np.nonzero(f[..., 3].any(0))[0] for f in frames]
        x0, x1 = min(x.min() for x in xs), max(x.max() for x in xs) + 1
        frames = [f[:, x0:x1] for f in frames]
        apply = palette(frames, 24)
        sheet = np.concatenate([apply(frames[i]) for i in loop], axis=1)
        save(sheet, f'chow_{name}')
        print(f'chow_{name}: frame {x1 - x0}x{frames[0].shape[0]}, {len(loop)} columns, scale 2.5')

# ── Step 37b: Shoes behind the serving counter, the guard beside the metal detector ──
STAFF = {   # name: (row, full height in game px, feet bottom-centre in game px, keep rows above this game y, loop)
    'shoes': (0, 80, (240, 150), 118, [0, 0, 0, 1, 1, 0, 0, 2, 2, 0, 0, 3, 3]),        # the counter top hides his legs
    'guard': (1, 84, (306, 154), None, [0, 0, 0, 0, 1, 1, 0, 0, 0, 2, 2, 0, 0, 3, 3]),
}
def staff():
    a, mask = keyed('sprites/raw/chow_staff_raw.webp')
    comps = components(mask, 20000)
    comps.sort(key=lambda t: ((t[0][0].start + t[0][0].stop) // 768, t[0][1].start))
    for name, (row, size, (fx, fy), cut, loop) in STAFF.items():
        fs = [rgba(a, sl, m) for sl, m in comps[row * 4:(row + 1) * 4]]
        k = size / np.median([f.shape[0] for f in fs])
        fs = [shrink(f, k) for f in fs]
        apply = palette(fs, 24)
        fs = [apply(f) for f in fs]
        heads = []
        for f in fs:
            top = f[: f.shape[0] // 5, :, 3] > 0
            heads.append(np.nonzero(top.any(0))[0].mean())
        left = max(heads); right = max(f.shape[1] - h for f, h in zip(fs, heads))
        W = int(np.ceil(left + right)) + 2
        H = max(f.shape[0] for f in fs)
        cells = []
        for f, h in zip(fs, heads):
            cell = np.zeros((H, W, 4), np.uint8)
            paste(cell, f, int(round(W / 2 - h)), H - f.shape[0])
            cells.append(cell)
        if cut is not None:                                    # drop what the painted counter hides
            keep = H - (fy - cut)
            cells = [c[:keep] for c in cells]
            H, by = keep, cut
        else:
            by = fy
        save(np.concatenate([cells[i] for i in loop], axis=1), f'chow_{name}')
        print(f'chow_{name}: frame {W}x{H}, {len(loop)} columns, position ({fx * 2.5}, {by * 720 / 216:.1f}), scale 2.5')

# ── Round-1 panel: the drone's fly-in (it skims in from the treeline, hovers over the cage, drops the sock, leaves) ──
FLY_BOX = (40, 0, 300, 80)                    # the sprite's canvas in game px (x0, y0, x1, y1)
SOCK_AT = (186, 23)                           # bottom-centre of sock_on_roof, game px (465, 78 in the 960x720 space)
def drone_flyin():
    sheet = np.asarray(Image.open('sprites/source/drone.png').convert('RGBA'))
    fw = sheet.shape[1] // 2
    drones = [sheet[:, i * fw:(i + 1) * fw] for i in range(2)]
    bare = [d[:14].copy() for d in drones]                   # body and rotors only: rows 14+ are the hanging sock
    sock = np.asarray(Image.open('sprites/sock_on_roof.png').convert('RGBA'))
    x0, y0, x1, y1 = FLY_BOX
    W, H = x1 - x0, y1 - y0
    hover = (SOCK_AT[0], 1)                                  # the drone's top-centre while it hovers over the cage
    def frame(n, pos, img, sock_pos=None):
        cell = np.zeros((H, W, 4), np.uint8)
        if sock_pos:
            paste(cell, sock, int(round(sock_pos[0] - sock.shape[1] / 2 - x0)), int(round(sock_pos[1] - sock.shape[0] - y0)))
        if img is not None:
            px, py = int(round(pos[0] - img.shape[1] / 2 - x0)), int(round(pos[1] - y0))
            if -img.shape[1] < px < W and -img.shape[0] < py < H:
                paste(cell, img, px, py)
        return cell
    ease = lambda t: 1 - (1 - t) ** 2
    frames = []
    start = (70, 62)
    for i in range(14):                                     # skims in from the treeline, rising over the wire
        t = ease((i + 1) / 14)
        frames.append(frame(i, (start[0] + (hover[0] - start[0]) * t, start[1] + (hover[1] - start[1]) * t), drones[i % 2]))
    for i in range(4):                                      # hangs over the cage
        frames.append(frame(i, (hover[0], hover[1] + (i % 2)), drones[i % 2]))
    sock_fall = [(SOCK_AT[0], 27), (SOCK_AT[0], SOCK_AT[1])]
    for i, sp in enumerate(sock_fall):                      # lets go: the sock drops onto the mesh
        frames.append(frame(i, hover, bare[i % 2], sp))
    for i in range(3):
        frames.append(frame(i, (hover[0], hover[1] - i), bare[i % 2], SOCK_AT))
    end = (x1 + 20, -6)
    for i in range(8):                                      # and leaves, up and away to the right
        t = ((i + 1) / 8) ** 1.6
        frames.append(frame(i, (hover[0] + (end[0] - hover[0]) * t, hover[1] + (end[1] - hover[1]) * t), bare[i % 2], SOCK_AT))
    frames.append(frame(0, (0, 0), None, SOCK_AT))     # the last frame: only the sock (held while the sprite is up)
    save(np.concatenate(frames, axis=1), 'drone_flyin')
    print(f'drone_flyin: frame {W}x{H}, {len(frames)} columns, position ({(x0 + x1) / 2 * 2.5}, {y1 * 720 / 216:.1f}), scale 2.5, 8 fps')

# ── Round-1 panel: Kroll and Dunleavy in the corridor behind the shower bars, the painted bars in front of them ──
BARS_BOX = (312, 100, 384, 212)                # game px region of the bars and the corridor behind them
GUARDS = {'kroll': (373, 207, 88), 'dunleavy': (343, 207, 86)}   # feet bottom-centre (game px) and height
def shower_guards():
    a, mask = keyed('sprites/raw/chow_staff_raw.webp')
    comps = components(mask, 20000)
    comps.sort(key=lambda t: ((t[0][0].start + t[0][0].stop) // 768, t[0][1].start))
    kroll = rgba(a, *comps[4])                              # the guard's first frame: standing still
    dun = dunleavy_frames()[3]                              # Dunleavy looking at his watch (his phone, the lines say)
    x0, y0, x1, y1 = BARS_BOX
    W, H = x1 - x0, y1 - y0
    bg = np.asarray(Image.open('backgrounds/showers.webp').convert('RGB'))[2::5, 2::5].astype(int)
    region = bg[y0:y1, x0:x1]
    lum = region.mean(2)
    dark = lum < 150
    cols = dark.mean(0)
    bar_cols = cols > 0.55                                  # the vertical bars: columns that are dark most of the way down
    bar_rows = dark.mean(1) > 0.6                           # the crossbar
    front = (bar_cols[None, :] & dark) | (bar_rows[:, None] & dark)
    cell = np.zeros((H, W, 4), np.uint8)
    for who, img in (('kroll', kroll), ('dunleavy', dun)):  # Kroll behind, Dunleavy in front
        fx, fy, size = GUARDS[who]
        f = shrink(img, size / img.shape[0])
        f = palette([f], 20)(f)
        lit = f.copy()
        lit[..., :3] = np.clip(f[..., :3].astype(float) * np.array([0.62, 0.72, 0.70]), 0, 255).astype(np.uint8)   # the corridor's dim green light
        paste(cell, lit, int(round(fx - f.shape[1] / 2 - x0)), fy - f.shape[0] - y0)
    him = cell[..., 3] > 0
    cell[him & front, :3] = region[him & front].astype(np.uint8)   # the painted bars in front of them
    save(cell, 'shower_guards')
    print(f'shower_guards: frame {W}x{H}, position ({(x0 + x1) / 2 * 2.5}, {y1 * 720 / 216:.1f}), scale 2.5')

if __name__ == '__main__':
    camera()
    dunleavy()
    drone()
    sock()
    tray()
    fan()
    drips()
    shelf()
    icons()
    people()
    staff()
    drone_flyin()
    shower_guards()
