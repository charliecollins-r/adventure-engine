#!/usr/bin/env python3
"""The yard's living things and the breakfast tray, from the owner's Gemini sheets (art Steps 25 to 29).

Keys out the blue and reads each sheet onto the rooms' 480x270 game-pixel grid. Gemini's sheets are already pixel
art, so every sheet's grid is found (advkit.pixgrid) and each game pixel is one cell read at its centre, in the
sheet's own colours: never averaged, never cut to a small palette (averaging onto a grid that doesn't line up is what
made Blackmarsh blurry). Everything is drawn at scale 2.0, one sprite pixel per game pixel.
Run from the adventure folder (after build_backgrounds.py and build_state_sprites.py):

  sprites/dunleavy_smoke.png  Dunleavy smoking just outside the cage gate (Step 25). He is mirrored to face away
                              from the yard, and drawn BEHIND the gate: the painting's gate frame and rails are
                              copied back over him and a chain-link lattice is drawn across him, so the sheet is
                              the gate's panel area (GATE, game px) with only his visible pixels.
  sprites/yard_camera.png     the camera head turning, 14 columns, one per second of the 14 s `camera_sweep`
                              cycle (away 8 s, watching 6 s): the sprite follows it with `sync_cycle` (Step 27).
                              build_backgrounds.py paints the camera head out of the yard so only this one shows.
  sprites/drone_flyin.png     the drone skimming in, dropping the sock on the roof and leaving (Step 28)
  sprites/sock_on_roof.png    the sock lying on the cage roof, without Gemini's square of mesh (Step 29)
  sprites/food_slot_open.png  the open food slot WITH the tray on its shelf (Step 26), from food_slot_open_empty.png
  sprites/shower_fan.png      the fan's blades turning inside the painted housing (Step 30)
  sprites/shelf_*.png, dish_soap.png  the shelf items and the soap in the shower dish (Step 32)
  items/<item>.png            inventory icons (Steps 33 to 36, 38 and 40: reply_kite, danny_letter mirrored), on their own grid, drawn at a whole-number scale
  sprites/chow_tank.png, chow_tank_stand.png, chow_tank_legs.png, chow_tank_stand_legs.png  Tank sitting at the left
                              table and standing up behind it, bust and legs cut from one figure of his own sheet
                              (chow_tank_v3_raw.png, Dec 19 2026), and portraits/tank.png from the same sheet
  sprites/chow_ruiz.png       Ruiz writing in his notebook behind the corner table (the owner's second people sheet,
                              chow_people_v2_raw.webp)
  sprites/chow_ruiz_legs.png  his shins and feet under the table, so he reads as sitting (Gus's own lower legs from
                              gus_idle.png, shown only where the painting's floor or the far stool is)
  sprites/chow_shoes.png, chow_guard.png  Shoes behind the serving counter and the guard by the detector (Step 37b)
  sprites/shower_dunleavy.png, shower_kroll.png  Dunleavy and Kroll in the corridor behind the shower bars, each his
                              own idle loop and slice of the corridor
and prints each sprite's fields (position = bottom centre in the 960x720 space: x * 2.0, y * 720/270).
"""
import numpy as np
from PIL import Image
from scipy import ndimage
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit.pixgrid import grid_of, cells, phase
from advkit import keying

UX, UY = 2.0, 720 / 270                       # 960x720 units per game pixel

def keyed(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(int)
    blue = (a[..., 2] > 140) & (a[..., 2] - a[..., 0] > 90) & (a[..., 2] - a[..., 1] > 90)
    return a, ~blue

_grids = {}
def grid(a, k):
    """The sheet's grid for a scale of k game px per raw px (step 1/k), its phase fitted to the whole sheet."""
    key = (id(a), round(k, 6))
    if key not in _grids:
        _grids[key] = grid_of(a.astype(np.uint8), 1 / k)
    return _grids[key]

def components(mask, min_px=3000):
    lab, _ = ndimage.label(mask)
    out = [(sl, lab[sl] == i) for i, sl in enumerate(ndimage.find_objects(lab), 1) if (lab[sl] == i).sum() >= min_px]
    return sorted(out, key=lambda t: t[0][1].start)

def rgba(a, sl, m):
    out = np.zeros(m.shape + (4,), np.uint8)
    out[..., :3] = a[sl]
    out[..., 3] = m * 255
    return out

def off(sl):
    return (sl[0].start, sl[1].start)

def shrink(img, a, k, at, fringe=(60, 60, 66)):
    """img (cut from sheet a at at=(y, x)) read on the sheet's grid at k game px per raw px: one cell's centre per pixel."""
    out = cells(img, grid(a, k), at)
    al = out[..., 3] > 0
    tint = al & (out[..., 2].astype(int) - np.maximum(out[..., 0], out[..., 1]) > 30)   # blue-screen fringe
    out[tint, :3] = fringe
    return out

def save(img, name):
    Image.fromarray(img, 'RGBA').save(f'sprites/{name}.png')

def paste(cell, f, x0, y0):
    """Alpha-paste f into cell with its top-left at (x0, y0), clipped."""
    h, w = f.shape[:2]
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(cell.shape[1], x0 + w), min(cell.shape[0], y0 + h)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sub = f[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]
    on = sub[..., 3] > 0
    cell[cy0:cy1, cx0:cx1][on] = sub[on]

def chow_floor():
    """Where the chow hall's floor shows (True) in game px, not a table, post or stool. Read off the owner's painting of the
    room (backgrounds/raw/chow_hall_original.webp), its plain red floor easy to tell from the steel: the room was
    redrawn on Dec 19 2026 on exactly that layout, with teal and navy shadows under the tables that a colour test would
    mistake for the stools' outlines."""
    import build_backgrounds as BG
    rgb = np.asarray(Image.open('backgrounds/raw/chow_hall_original.webp').convert('RGB'))
    bg = np.asarray(BG.pixelate(rgb, 'chow_hall'))[2::4, 2::4].astype(int)
    return (bg[..., 0] > bg[..., 1] + 30) & (bg[..., 0] > bg[..., 2] + 30)

def room(name):
    """A room at its game-pixel size: the files are drawn 4x, so read each 4x4 block's centre."""
    return np.asarray(Image.open(f'backgrounds/{name}.webp').convert('RGB'))[2::4, 2::4]

# ── Step 25: Dunleavy smoking behind the gate ──
DUN_STEP = 5.375                              # raw px a game px: his sheet's own grid, which makes him 125 game px, a
                                              # grown man beside Gus's 120 (owner, Dec 7 2026), the size he is in the showers
DUN_LOOP = [0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 3, 3, 3, 3]   # lift, drag, the cigarette in his lips, the watch
DUN_ON_DUTY = 20                              # the column after the loop: the watch with no cigarette (unpaid, on duty;
                                              # parts/art.py frame_when), never in the paid loop (sprite.sequence)
GATE = (22, 62, 86, 263)                      # the gate panel area in game px (x0, y0, x1, y1)
DUN_FEET = (54, 238)                          # bottom-centre of his feet, game px (hidden behind the bottom rail)
MESH = 9                                      # the painted chain-link's diamond pitch, game px

def gate_structure(x, y):
    """True where the painted gate (frame, middle rail, lock, bottom rail) is in front of him (fitted to the yard)."""
    left = x <= 35
    right = x >= 74
    top = y <= 70
    rail = (y >= 142.5 - (x - 32.5) * 5 / 35) & (y <= 151.25 - (x - 32.5) * 8 / 35)
    bottom = y >= 257.5 - 0.6 * x
    return left | right | top | rail | bottom

def dunleavy_frames():
    """Dunleavy's four frames from the Step 25 sheet, cut out (no post, bar or ground line), unmirrored:
    (the sheet, [(rgba crop, (y, x) in the sheet)])."""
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
        frames.append((f[ys.min():ys.max() + 1, xs.min():xs.max() + 1], (sl[0].start + ys.min(), sl[1].start + xs.min())))
    return a, frames

# the lit end of his cigarette (polish round 6: "smoking slow" with no ember or smoke): one orange game pixel at the
# tip of the cigarette's white (the leftmost near-white cell by his mouth or hand) on the smoking frames; the smoke
# itself is the yard's particles (parts/yard.py DUN_SMOKE)
# Polish round 7 (the independent panel: a one-pixel ember with no stick, floating a pixel off his lip on some
# frames): a cigarette drawn whole on each smoking drawing, STICK white game pixels from his lips or fingers out to
# the ember at its tip, one row: between his fingers at his mouth, in his lips, down in his hand (the drag)
EMBER = (232, 112, 44, 255)
PAPER = (232, 228, 218, 255)
# Polish round 8 (the independent panel: the stick hung alone at chest height on the drag drawing, his hand hidden by
# the gate post, and the hand-to-mouth drawing wore another jacket): the drag drawing (2) is gone from the loop, the
# cigarette is in his fingers at his lips (0) or in his lips (1, and the watch, 3) on every paid frame, and the
# hand-to-mouth drawing is his head and raised hand over the drag drawing's body (the shirt with pockets every other
# frame wears), joined under the gate's middle rail, which hides the seam (rail_bottom)
# Polish round 9 (the independent panel: on the arms-crossed watch the stick sat at his jaw, on the hand-down drawing
# it stopped a game pixel short of the lip, and his head shifted and changed drawing between his three poses, a pop at
# 2 fps): ONE head for the loop, the hand-down drawing's profile (1): the hand-to-mouth drawing is pasted HEAD_NUDGE
# columns over so its crown sits on the same pixels (measured on the crown rows 51-61), and the watch drawing (3, and
# the on-duty column) wears drawing 1's head and shoulders above ONE_HEAD_ROW (one_head); the cigarette is placed from
# a lip point measured per drawing at 14x: (x, y) of the lip's (or the fingers') edge pixel, which the stick's last
# paper pixel covers, so it touches, then STICK_LEN paper pixels out to the ember
STICK = {0: (17, 70), 1: (19, 70), 3: (19, 70)}   # drawing: its lip point in his frame (the watch wears 1's head)
STICK_LEN = 4
HEAD_NUDGE = {0: -2}                              # drawing: columns its paste moves so its crown is drawing 1's
ONE_HEAD_ROW = 77                                 # the collar's top row on drawings 1 and 3: the head above it is 1's
ONE_HEAD_SHOULDER = (74, 31)                      # from this row, right of this column, the watch keeps its own wider shoulder


def ember(cell, drawing):
    c = cell.copy()
    x, y = STICK[drawing]
    c[y, x - STICK_LEN + 1:x + 1] = PAPER
    c[y, x - STICK_LEN] = EMBER
    return c


def one_head(cell, head):
    """`cell` (the watch) with `head`'s drawing (the hand-down profile) above the collar (ONE_HEAD_ROW), its own
    shoulder kept right of ONE_HEAD_SHOULDER's column from that row down; the lattice and gate are in frame
    coordinates, so the pasted pixels already carry them."""
    c = cell.copy()
    r, x = ONE_HEAD_SHOULDER
    c[:r] = head[:r]
    c[r:ONE_HEAD_ROW, :x] = head[r:ONE_HEAD_ROW, :x]
    return c


def rail_bottom(x):
    """The gate's middle rail's lower edge in his frame's rows at frame column x (gate_structure's rail)."""
    gx = x + GATE[0]
    return int(np.ceil(151.25 - (gx - 32.5) * 8 / 35)) - GATE[1]


def one_jacket(head, body):
    """The hand-to-mouth drawing on the shirt every other drawing wears: `head` above the rail, `body` below it."""
    c = head.copy()
    for x in range(c.shape[1]):
        y = max(rail_bottom(x), 0)
        c[y:, x] = body[y:, x]
    return c


def dunleavy():
    a, raw = dunleavy_frames()
    frames = [np.ascontiguousarray(shrink(f, a, 1 / DUN_STEP, at)[:, ::-1]) for f, at in raw]   # face away from the yard
    gx0, gy0, gx1, gy1 = GATE
    W, H = gx1 - gx0, gy1 - gy0
    bg = room('yard')
    yy, xx = np.mgrid[gy0:gy1, gx0:gx1]
    front = gate_structure(xx, yy)
    lattice = ((xx + yy) % MESH == 0) | ((xx - yy) % MESH == 0)
    mesh = np.array([122, 131, 136], np.uint8)
    sheet = []
    for f in frames:
        cell = np.zeros((H, W, 4), np.uint8)
        # head anchored (the arm swings, the body stays put)
        top = f[: f.shape[0] // 4, :, 3] > 0
        cx = np.nonzero(top.any(0))[0].mean()
        paste(cell, f, int(round(DUN_FEET[0] - gx0 - cx)) + HEAD_NUDGE.get(len(sheet), 0), DUN_FEET[1] - gy0 - f.shape[0])
        him = cell[..., 3] > 0
        cell[him & lattice & ~front, :3] = mesh                # the chain-link in front of him
        cell[him & front, :3] = bg[gy0:gy1, gx0:gx1][him & front]   # the gate's frame and rails in front of him
        sheet.append(cell)
    sheet[0] = one_jacket(sheet[0], sheet[2])
    sheet[3] = one_head(sheet[3], sheet[1])
    duty = sheet[3].copy()                                 # on duty, no cigarette: the raw sheet's own stub off his lips
    x, y = STICK[1]
    duty[y - 1:y + 2, :x + 1] = 0
    cols = [ember(sheet[i], i) for i in DUN_LOOP] + [duty]
    assert len(cols) == DUN_ON_DUTY + 1
    save(np.concatenate(cols, axis=1), 'dunleavy_smoke')
    print(f'dunleavy_smoke: frame {W}x{H}, {len(cols)} columns, position ({(gx0 + gx1) / 2 * UX}, {gy1 * UY:.1f}), scale 2.0')

# ── Step 27: the yard camera ──
CAM_POLE_W = 7                                # the painted pole is 7 game px wide, outlines included
CAM_AT = (304.5, 82)                          # where the sprite's pole ends on the painted pole, game px
CAM_LOOP = [1, 2, 3, 3, 3, 3, 3, 2, 1, 0, 0, 0, 0, 0]   # one column per second: away 8 s, then watching 6 s

def camera():
    a, mask = keyed('sprites/raw/camera_raw.webp')
    raw = []
    for sl, m in components(mask, 20000):
        foot = m[-30:]
        cols = np.nonzero(foot.any(0))[0]
        raw.append((rgba(a, sl, m), off(sl), (cols.min() + cols.max() + 1) / 2, cols.max() + 1 - cols.min()))
    k = CAM_POLE_W / np.median([w for *_, w in raw])
    frames = [(shrink(f, a, k, at), c * k) for f, at, c, _ in raw]
    left = max(c for _, c in frames)
    right = max(f.shape[1] - c for f, c in frames)
    half = int(np.ceil(max(left, right))) + 1
    H = max(f.shape[0] for f, _ in frames)
    out = []
    for f, c in frames:
        cell = np.zeros((H, 2 * half, 4), np.uint8)
        paste(cell, f, int(round(half - c)), H - f.shape[0])
        out.append(cell)
    save(np.concatenate([out[i] for i in CAM_LOOP], axis=1), 'yard_camera')
    print(f'yard_camera: frame {2 * half}x{H}, {len(CAM_LOOP)} columns, position ({CAM_AT[0] * UX}, {CAM_AT[1] * UY:.1f}), scale 2.0')

# ── Step 28: the drone ──
DRONE_W = 42
def drone():
    a, mask = keyed('sprites/raw/drone_raw.webp')
    raw = [(rgba(a, sl, m), off(sl)) for sl, m in components(mask, 20000)]
    k = DRONE_W / np.median([f.shape[1] for f, _ in raw])
    fs = [shrink(f, a, k, at) for f, at in raw]
    W, H = max(f.shape[1] for f in fs), max(f.shape[0] for f in fs)
    out = []
    for f in fs:
        cell = np.zeros((H, W, 4), np.uint8)
        paste(cell, f, (W - f.shape[1]) // 2, H - f.shape[0])
        out.append(cell)
    save(np.concatenate(out, axis=1), 'source/drone')   # only an input to the fly-in below
    print(f'drone: frame {W}x{H}, 2 columns, scale 2.0')

# ── Step 29: the sock on the roof (the painting already has the roof's mesh) ──
SOCK_W = 27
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
    f = shrink(rgba(a, sl, m[sl]), a, SOCK_W / (xs.max() + 1 - xs.min()), off(sl))
    f = np.pad(f, ((1, 1), (1, 1), (0, 0)))                    # a dark outline, so it reads against the roof mesh
    al = f[..., 3] > 0
    ring = ndimage.binary_dilation(al) & ~al
    f[ring] = (28, 28, 32, 255)
    save(f, 'sock_on_roof')
    print(f'sock_on_roof: frame {f.shape[1]}x{f.shape[0]}, scale 2.0')

# ── Step 26: the tray on the open slot ──
# The styrofoam cup is the first thing the player needs (it bails the toilet), but read from the raw sheet at 38 game
# px it came out as a smudge with two dark "eyes" in its rim. It is drawn again here on the same game pixels, by hand:
# a white rim round the cold coffee, a tapered body shaded on its right, a dark outline against the tray and the door.
CUP_AT = (4, 0)                               # the grid's top-left in the tray's own game px
CUP = ["..ooooo....",
       ".oWWWWWo...",
       "oWcCCCcWo..",
       "oWWcccWWo..",
       ".oWWWWlo...",
       ".oWWWWlo...",
       ".oWWWWlo...",
       ".oWWWlmo...",
       "..oWWlo....",
       "..oWWlo....",
       "..ooooo...."]
CUP_INK = {'o': (66, 66, 70), 'W': (244, 244, 238), 'l': (204, 204, 198), 'm': (160, 160, 156),
           'c': (104, 70, 44), 'C': (70, 46, 28)}
def crisp_cup(f):
    """Draw CUP over the tray's game-pixel array `f` (in place): the rows above the tray's rim (0-4) are replaced
    whole, so nothing of the old cup is left beside the new one; lower down only the cup's own pixels are drawn."""
    cx, cy = CUP_AT
    for y, row in enumerate(CUP):
        for x, ch in enumerate(row):
            if ch != '.':
                f[cy + y, cx + x] = (*CUP_INK[ch], 255)
            elif cy + y <= 4:
                f[cy + y, cx + x] = 0

TRAY_W = 38                                   # game px
TRAY_AT = (150, 200)                          # bottom-centre on the slot's shelf, in food_slot_open's own (screen) pixels
def tray():
    a, mask = keyed('sprites/raw/tray_raw.webp')
    (sl, m), = components(mask, 100000)
    f = shrink(rgba(a, sl, m), a, TRAY_W / m.shape[1], off(sl))
    crisp_cup(f)
    f = np.repeat(np.repeat(f, 4, 0), 4, 1)                    # the slot sprite is in screen pixels, 4 per game px
    slot = np.asarray(Image.open('sprites/source/food_slot_open_empty.png').convert('RGBA')).copy()
    # build_state_sprites.py snaps the slot's crop to whole game pixels, so its grid starts at 0
    x0 = TRAY_AT[0] - f.shape[1] // 2; x0 -= x0 % 4
    y0 = TRAY_AT[1] - f.shape[0];      y0 -= y0 % 4
    paste(slot, f, x0, y0)
    save(slot, 'food_slot_open')
    print(f'food_slot_open: tray pasted at ({x0}, {y0}), {f.shape[1]}x{f.shape[0]}')

# ── Step 30: the shower fan, its blades turning inside the painted housing (on the side wall, so squashed) ──
FAN_BOX = (43, 25, 61, 57)                    # the painted fan's round opening, game px (x0, y0, x1, y1)
def fan():
    a, mask = keyed('sprites/raw/shower_fan_raw.webp')
    x0, y0, x1, y1 = FAN_BOX
    W, H = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:H, 0:W]
    ell = ((xx + 0.5 - W / 2) / (W / 2)) ** 2 + ((yy + 0.5 - H / 2) / (H / 2)) ** 2 <= 1
    gray = a.astype(float).mean(2)
    out = []
    for sl, m in components(mask, 20000):
        f = rgba(a, sl, m)
        h, w = m.shape
        r = int(min(h, w) * 0.36)                             # the round opening inside the square frame
        cy, cx = h // 2, w // 2
        f = f[cy - r:cy + r, cx - r:cx + r].copy()
        f[f[..., 3] == 0] = (28, 40, 42, 255)                 # the dark duct behind the blades
        sx, sy = 2 * r / W, 2 * r / H                         # squashed: its own step along each axis
        g = (sx, sy, phase(gray, 1, sx), phase(gray, 0, sy))
        c = cells(f, g, (sl[0].start + cy - r, sl[1].start + cx - r))[:H, :W]
        fringe = c[..., 2].astype(int) - np.maximum(c[..., 0], c[..., 1]) > 30     # blue-screen fringe: the duct's dark
        c[fringe, :3] = (28, 40, 42)
        cell = np.zeros((H, W, 4), np.uint8)
        cell[:c.shape[0], :c.shape[1], :3] = c[..., :3]
        cell[..., 3] = ell * 255
        out.append(cell)
    save(np.concatenate(out, axis=1), 'shower_fan')
    print(f'shower_fan: frame {W}x{H}, {len(out)} columns, position ({(x0 + x1) / 2 * UX}, {y1 * UY:.1f}), scale 2.0')

def pad_to(f, H, W):
    """f in an H x W cell, top-left."""
    c = np.zeros((H, W, 4), np.uint8)
    c[:min(H, f.shape[0]), :min(W, f.shape[1])] = f[:H, :W]
    return c

# (Step 31, the shower's keyed drips, is gone: build_idle_life.py draws the drip by code)

# ── Step 32: the cell shelf's toilet paper, toothpaste and request form, and the soap in the shower dish ──
SHELF = {   # name: (frame in the sheet, size in game px along its longest side)
    'shelf_toilet_paper': (0, 9), 'shelf_toothpaste': (1, 10), 'dish_soap': (2, 12), 'shelf_form': (3, 11)}
def shelf():
    a, mask = keyed('sprites/raw/shelf_items_raw.webp')
    comps = components(mask, 5000)
    for name, (i, size) in SHELF.items():
        sl, m = comps[i]
        f = shrink(rgba(a, sl, m), a, size / max(m.shape), off(sl))
        ys, xs = np.nonzero(f[..., 3])
        f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        save(f, name)
        print(f'{name}: frame {f.shape[1]}x{f.shape[0]}, scale 2.0')

# ── Steps 33 and 34: inventory icons, on their own grid ──
ICON_CELLS = 48                               # about this many of the sheet's cells along the longest side
ICON_FILE = 224                               # the file's longest side at most: drawn at a whole-number scale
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
        period = grid_of(a.astype(np.uint8))[0]                                   # the sheet's own cell size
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
            ys, xs = np.nonzero(m)
            sl = (slice(sl[0].start + ys.min(), sl[0].start + ys.max() + 1), slice(sl[1].start + xs.min(), sl[1].start + xs.max() + 1))
            m = mask[sl]
            n = max(1, round(max(m.shape) / period / ICON_CELLS))        # every n-th cell for the biggest drawings
            f = shrink(rgba(a, sl, m), a, 1 / (period * n), off(sl))
            ys, xs = np.nonzero(f[..., 3])
            f = f[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            side = max(f.shape[:2]) + 2
            cell = np.zeros((side, side, 4), np.uint8)
            paste(cell, f, (side - f.shape[1]) // 2, (side - f.shape[0]) // 2)
            s = max(1, ICON_FILE // side)
            Image.fromarray(np.repeat(np.repeat(cell, s, 0), s, 1), 'RGBA').save(f'items/{name}.png')
        print(f'{sheet}: {len([n for n in names if n])} icons (cell {period:.2f} raw px)')
    # Step 40: two folded papers drawn as their twins seen from the other side (mirrored, every pixel kept), so no
    # paper in the Items strip falls back to a built-in icon: Preacher's answer is his kite turned over, the letter
    # to Danny the order kite's fold (both can be held beside their twin, so they face the other way)
    for src, dst in (('kite', 'reply_kite'), ('order_kite', 'danny_letter')):
        Image.open(f'items/{src}.png').transpose(Image.FLIP_LEFT_RIGHT).save(f'items/{dst}.png')
    print('Step 40: reply_kite, danny_letter mirrored from kite, order_kite')
    white_king_standin()

# a stand-in until the owner's icon (dashboard card "Draw the white king's inventory icon"): the bread pawn's own cells,
# its round head swapped for a crown band and a cross, the bread rubbed paler. Drawn on the icon's 5 px cells.
KING_TOP = [   # rows 0-13 of the 42-cell icon: # outline, + bread, o shade, . clear
    "..................####....................",
    "..................#++#....................",
    "................###++###..................",
    "................#+++++o#..................",
    "................###++###..................",
    "..................#+o#....................",
    "...............##########.................",
    "..............#+++++++++o#................",
    "..............#+#++#++#+o#................",
    "..............#++++++++oo#................",
    "...............#+++++++o#.................",
    "...............#+++++++o#.................",
    "...............##+++++oo##................",
]
def white_king_standin():
    a = np.array(Image.open('items/bread_pawn.png').convert('RGBA'))
    cells = a[2::5, 2::5].copy()
    dark = cells[..., 3] > 0
    lum = cells[..., :3].mean(2)
    pick = lambda m: cells[m][len(cells[m]) // 2]
    ink, bread, shade = pick(dark & (lum < 90)), pick(dark & (lum >= 170)), pick(dark & (lum >= 90) & (lum < 170))
    cells[:13] = 0
    for r, row in enumerate(KING_TOP):
        for c, ch in enumerate(row):
            if ch != '.':
                cells[r, c] = {'#': ink, '+': bread, 'o': shade}[ch]
    body = (cells[..., 3] > 0) & (cells[..., :3].mean(2) >= 90)
    cells[body, :3] = np.minimum(255, cells[body, :3].astype(int) * 0.85 + 255 * 0.15).astype(np.uint8)   # rubbed pale
    Image.fromarray(np.repeat(np.repeat(cells, 5, 0), 5, 1), 'RGBA').save('items/white_king.png')

# ── Tank, sitting and standing, from one sheet (owner, Dec 19 2026: "Tank's legs don't match his body whatsoever. Make
# his upper half a little taller too. All I can see is his shoulders.") ──
# chow_tank_v3_raw.png: four sitting frames and one standing, the whole man from crown to sandals on one baseline
# (scripts/prompts/tank_sheet.txt). Each frame is read on the sheet's own grid and set into the room as one figure: his
# fists' bottom on the table's far edge (game row 191). What the room shows of him is cut from that one figure, so his
# legs are his own: the bust is every row above the table edge (`chow_tank`, `chow_tank_stand`), the legs every row
# below the table top (from row 215) that is open floor or the far stool he sits on (`chow_tank_legs`,
# `chow_tank_stand_legs`); the table top, its centre post and the near stools stay in front of him.
TANK_SHEET = 'sprites/raw/chow_tank_v3_raw.png'
TANK_COLS = [(2, 319), (330, 634), (638, 947), (951, 1254), (1257, 1584)]   # each figure's raw columns, left to right
TANK_FIST, TANK_SOLE = 350, 666            # raw rows: the fists' bottom (on the table edge) and the soles
TANK_K = 0.19                              # game px a raw px sitting: his head about Ruiz's, his bust 57 rows
TANK_K_STAND = 0.205                       # standing (Gemini drew him short-legged standing): 138 game px, a head over Gus
TANK_CX, TANK_EDGE, TANK_UNDER = 65, 191, 215   # his centre column, the table's far edge row, the first row under its top
TANK_STOOL = (55, 215, 71, 241)            # the far stool behind him (x0, y0, x1, y1), game px
TANK_LOOP = [0, 0, 1, 1, 1, 0, 0, 2, 2, 0, 3, 3, 3]

def tank_figure(a, k, cols):
    """One figure of the Tank sheet read at k game px a raw px, and the row its soles land on."""
    blue = ~keyed(TANK_SHEET)[1]
    whole = np.zeros(a.shape[:2] + (4,), np.uint8)
    whole[..., :3] = a
    whole[..., 3] = (~blue) * 255
    sl = (slice(0, a.shape[0]), slice(*cols))
    f = shrink(whole[sl], a, k, off(sl))
    g = grid(a, k)
    sole = int(round((TANK_SOLE - g[3]) / g[1] - np.ceil((0 - g[3]) / g[1])))   # the row of the soles in f
    return f, sole

def tank_portrait():
    """Tank's talking head (the owner's ask, until now a gap: every other speaker had one): the first sitting frame's
    head and shoulders, read on the sheet's own grid one cell a pixel, at the size of Shoes's and Ruiz's (96 x 89). The
    blue behind him becomes their barred tier: Shoes's top rows (only bars) repeated down, shaded like Ruiz's edge."""
    from advkit.pixgrid import sample
    a, mask = keyed(TANK_SHEET)
    sx, sy, ox, oy = grid_of(a.astype(np.uint8))
    X0, Y0 = 0, 20                                  # a little air over his crown (raw row 51)
    crop = a[Y0:Y0 + int(89 * sy) + 2, X0:X0 + int(96 * sx) + 2]
    low = sample(crop, sx, sy, (ox - X0) % sx, (oy - Y0) % sy)[:89, :96].astype(int)
    on = sample(mask[Y0:Y0 + crop.shape[0], X0:X0 + crop.shape[1]], sx, sy, (ox - X0) % sx, (oy - Y0) % sy)[:89, :96]
    tint = on & (low[..., 2] - np.maximum(low[..., 0], low[..., 1]) > 30)    # the blue-screen fringe
    low[tint] = (24, 20, 30)
    bars = np.median(np.asarray(Image.open('portraits/shoes.png').convert('RGB')).astype(int)[:6], axis=0)
    edge = np.asarray(Image.open('portraits/ruiz.png').convert('RGB')).astype(int)[:, :4].mean((1, 2))
    back = np.clip(bars[None] * (edge / edge[:6].mean())[:, None, None], 0, 255)
    Image.fromarray(np.where(on[..., None], low, back).astype(np.uint8)).save('portraits/tank.png')
    print('portraits/tank.png: 96x89')

def crown(c, rows=2):
    """The standing figure's crown closed over (round 21 Polish: Gemini drew him with his scalp on the sheet's top
    edge, so the standing bust's head ended in a flat cut). Two rows on top, in the figure's own pixels: the top row's
    skin between two outline pixels, then a shorter run of outline over it. The frame grows by `rows`; the
    bottom (the table edge) stays where it was."""
    top = np.nonzero(c[0, :, 3])[0]
    x0, x1 = top.min(), top.max()
    ink = c[0, x0 + 1].copy()                            # the dark outline just inside the scalp's grey rim
    out = np.zeros((c.shape[0] + rows, c.shape[1], 4), np.uint8)
    out[rows:] = c
    out[1, x0 + 1] = out[1, x1 - 1] = ink
    # the scalp's fill from the first row of real skin under the cut (round 26 Polish: the cut row's own dull, greyed
    # rim pixels, copied up, read as a one-pixel nub on his crown), on the closing row and on the cut row itself
    skin = c[1, x0 + 2:x1 - 1].copy()
    out[1, x0 + 2:x1 - 1] = skin
    out[rows, x0 + 2:x1 - 1] = skin
    out[0, x0 + 3:x1 - 2] = ink
    return out

def tank():
    a, _ = keyed(TANK_SHEET)
    floor = chow_floor()
    sx0, sy0, sx1, sy1 = TANK_STOOL
    sole_row = TANK_EDGE + int(round((TANK_SOLE - TANK_FIST) * TANK_K))   # where his sandals stand (row 251)
    def placed(i, k):
        f, sole = tank_figure(a, k, TANK_COLS[i])
        low = f[f.shape[0] // 2:, :, 3] > 0                                 # centred on his legs and stool, not his arms
        cx = np.nonzero(low.any(0))[0]
        cx = (cx.min() + cx.max() + 1) / 2
        return f, int(round(TANK_CX - cx)), sole_row - sole - 1
    def legs_of(f, x0, y0):
        out = np.zeros((sole_row - TANK_UNDER, 480, 4), np.uint8)
        for y in range(f.shape[0]):
            gy = y0 + y
            if not TANK_UNDER <= gy < sole_row:
                continue
            for x in range(f.shape[1]):
                gx = x0 + x
                if f[y, x, 3] and 0 <= gx < 480 and (floor[gy, gx] or (sx0 <= gx < sx1 and sy0 <= gy < sy1)):
                    out[gy - TANK_UNDER, gx] = f[y, x]
        xs = np.nonzero(out[..., 3].any(0))[0]
        return out[:, xs.min():xs.max() + 1], (xs.min() + xs.max() + 1) / 2
    def bust_of(frames):
        """The rows above the table edge of each placed frame, on one cell size (frames share the bottom row)."""
        top = min(y0 + np.nonzero(f[..., 3].any(1))[0].min() for f, x0, y0 in frames)
        xl = min(x0 + np.nonzero(f[..., 3].any(0))[0].min() for f, x0, y0 in frames)
        xr = max(x0 + np.nonzero(f[..., 3].any(0))[0].max() + 1 for f, x0, y0 in frames)
        cells_ = []
        for f, x0, y0 in frames:
            c = np.zeros((TANK_EDGE - top, xr - xl, 4), np.uint8)
            paste(c, f[:max(0, TANK_EDGE - y0)], x0 - xl, y0 - top)
            cells_.append(c)
        return cells_, (xl + xr) / 2, top
    sit = [placed(i, TANK_K) for i in range(4)]
    busts, bx, top = bust_of(sit)
    save(np.concatenate([busts[i] for i in TANK_LOOP], axis=1), 'chow_tank')
    print(f'chow_tank: frame {busts[0].shape[1]}x{busts[0].shape[0]}, {len(TANK_LOOP)} columns, '
          f'position ({bx * UX}, {TANK_EDGE * UY:.1f}), scale 2.0 (crown row {top})')
    legs, lx = legs_of(*sit[0])
    save(legs, 'chow_tank_legs')
    print(f'chow_tank_legs: frame {legs.shape[1]}x{legs.shape[0]}, position ({lx * UX}, {sole_row * UY:.1f}), scale 2.0')
    stand = placed(4, TANK_K_STAND)
    (sb,), sbx, stop = bust_of([stand])
    sb = crown(sb)
    save(sb, 'chow_tank_stand')
    print(f'chow_tank_stand: frame {sb.shape[1]}x{sb.shape[0]}, position ({sbx * UX}, {TANK_EDGE * UY:.1f}), scale 2.0 (crown row {stop})')
    # Polish round 6 (the independent panel: seated to standing between two frames): halfway up, the standing bust
    # drawn half the climb lower (its bottom rows go under the table's edge), shown for a beat between the two
    rise = sb[:sb.shape[0] - (sb.shape[0] - busts[0].shape[0]) // 2]
    save(rise, 'chow_tank_rise')
    print(f'chow_tank_rise: frame {rise.shape[1]}x{rise.shape[0]}, position as chow_tank_stand, scale 2.0')
    sl_, slx = legs_of(*stand)
    save(sl_, 'chow_tank_stand_legs')
    print(f'chow_tank_stand_legs: frame {sl_.shape[1]}x{sl_.shape[0]}, position ({slx * UX}, {sole_row * UY:.1f}), scale 2.0')

# ── The panel's "Ruiz is half the size of Tank": the owner's second people sheet ──
# Read on the sheet's own grid (about 5.39 raw px a cell), cut at the row where the chow hall's table edge crosses him
# (the bust's bottom row lands on the table edge, as the seated Tank's does). Ruiz is drawn big on the sheet: he is read
# on every second cell (two cells a game pixel, exactly). One frame. (The sheet's standing Tank was used until Dec 19
# 2026; he now comes from his own sheet, tank() above.)
PEOPLE_V2 = {   # name: (left-to-right figure on the sheet, raw px a game pixel, raw row of the table edge)
    'ruiz': (0, 2 * 5.39, 650),          # the edge crosses his notepad: he writes on the table
}
def people_v2():
    a, mask = keyed('sprites/raw/chow_people_v2_raw.webp')
    figs = components(mask, 20000)                # left to right
    for name, (idx, step, cut) in PEOPLE_V2.items():
        sl, m = figs[idx]
        sl2 = (slice(sl[0].start, cut), sl[1])
        f = shrink(rgba(a, sl2, m[:cut - sl[0].start]), a, 1 / step, off(sl2))
        ys, xs = np.nonzero(f[..., 3].any(1))[0], np.nonzero(f[..., 3].any(0))[0]
        f = f[ys.min():, xs.min():xs.max() + 1]
        save(f, f'chow_{name}')
        print(f'chow_{name}: frame {f.shape[1]}x{f.shape[0]}, 1 column, scale 2.0')

# ── Step 37b: Shoes behind the serving counter, the guard beside the metal detector ──
STAFF = {   # name: (row, full height in game px, feet bottom-centre in game px, keep rows above this game y, loop)
    # the food pans' back edge (game row 134) hides his legs: everything from the pans down is in front of him, and the
    # sneeze guard's top rail crosses his chest (view.foreground in build_adventure.py), so he stands behind the counter
    'shoes': (0, 100, (300, 188), 134, [0, 0, 0, 1, 1, 0, 0, 2, 2, 0, 0, 3, 3]),
    # the CO read 10% larger (polish round 6: at 105 he stood a head under Gus on the same foot row in Beep Beep and
    # read as a smaller-scale sprite, not a shorter man; 116 is a man a little shorter than Gus's 126)
    'guard': (1, 116, (382, 192), None, [0, 0, 0, 0, 1, 1, 0, 0, 0, 2, 2, 0, 0, 3, 3]),
}
def staff_frames():
    a, mask = keyed('sprites/raw/chow_staff_raw.webp')
    comps = components(mask, 20000)
    comps.sort(key=lambda t: ((t[0][0].start + t[0][0].stop) // 768, t[0][1].start))
    return a, comps

def staff():
    a, comps = staff_frames()
    for name, (row, size, (fx, fy), cut, loop) in STAFF.items():
        raw = [(rgba(a, sl, m), off(sl)) for sl, m in comps[row * 4:(row + 1) * 4]]
        k = size / np.median([f.shape[0] for f, _ in raw])
        fs = [shrink(f, a, k, at) for f, at in raw]
        heads = []
        for f in fs:
            top = f[: f.shape[0] // 5, :, 3] > 0
            heads.append(np.nonzero(top.any(0))[0].mean())
        # head on the frame's centre line (the anchor), so the cell reaches as far as the widest pose on either side:
        # a raised baton or ladle sticks out on one side only, and a cell centred on the head but sized left + right
        # sliced it off
        half = int(np.ceil(max(max(heads), max(f.shape[1] - h for f, h in zip(fs, heads))))) + 1
        W = 2 * half
        H = max(f.shape[0] for f in fs)
        out = []
        for f, h in zip(fs, heads):
            cell = np.zeros((H, W, 4), np.uint8)
            paste(cell, f, int(round(half - h)), H - f.shape[0])
            out.append(cell)
        if cut is not None:                                    # drop what the painted counter hides
            keep = H - (fy - cut)
            out = [c[:keep] for c in out]
            H, by = keep, cut
        else:
            by = fy
        save(np.concatenate([out[i] for i in loop], axis=1), f'chow_{name}')
        print(f'chow_{name}: frame {W}x{H}, {len(loop)} columns, position ({fx * UX}, {by * UY:.1f}), scale 2.0')

# ── Round-1 panel: the drone's fly-in (it skims in from the treeline, hovers over the cage, drops the sock, leaves) ──
FLY_BOX = (50, 0, 375, 100)                   # the sprite's canvas in game px (x0, y0, x1, y1)
SOCK_AT = (232.5, 29)                         # bottom-centre of sock_on_roof, game px (465, 77.3 in the 960x720 space)
def drone_flyin():
    sheet = np.asarray(Image.open('sprites/source/drone.png').convert('RGBA'))
    fw = sheet.shape[1] // 2
    drones = [sheet[:, i * fw:(i + 1) * fw] for i in range(2)]
    body = next(y for y in range(sheet.shape[0] - 1, -1, -1) if (sheet[y, :, 3] > 0).sum() > 0.5 * fw) + 1
    bare = [d[:body].copy() for d in drones]                   # body and rotors only: the rows below are the hanging sock
    sock_img = np.asarray(Image.open('sprites/sock_on_roof.png').convert('RGBA'))
    x0, y0, x1, y1 = FLY_BOX
    W, H = x1 - x0, y1 - y0
    hover = (SOCK_AT[0], 1)                                  # the drone's top-centre while it hovers over the cage
    def frame(pos, img, sock_pos=None):
        cell = np.zeros((H, W, 4), np.uint8)
        if sock_pos:
            paste(cell, sock_img, int(round(sock_pos[0] - sock_img.shape[1] / 2 - x0)), int(round(sock_pos[1] - sock_img.shape[0] - y0)))
        if img is not None:
            px, py = int(round(pos[0] - img.shape[1] / 2 - x0)), int(round(pos[1] - y0))
            if -img.shape[1] < px < W and -img.shape[0] < py < H:
                paste(cell, img, px, py)
        return cell
    ease = lambda t: 1 - (1 - t) ** 2
    frames = []
    start = (87.5, 77.5)
    for i in range(14):                                     # skims in from the treeline, rising over the wire
        t = ease((i + 1) / 14)
        frames.append(frame((start[0] + (hover[0] - start[0]) * t, start[1] + (hover[1] - start[1]) * t), drones[i % 2]))
    for i in range(4):                                      # hangs over the cage
        frames.append(frame((hover[0], hover[1] + (i % 2)), drones[i % 2]))
    for i, sp in enumerate([(SOCK_AT[0], 34), SOCK_AT]):    # lets go: the sock drops onto the mesh
        frames.append(frame(hover, bare[i % 2], sp))
    for i in range(3):
        frames.append(frame((hover[0], hover[1] - i), bare[i % 2], SOCK_AT))
    end = (x1 + 25, -8)
    for i in range(8):                                      # and leaves, up and away to the right
        t = ((i + 1) / 8) ** 1.6
        frames.append(frame((hover[0] + (end[0] - hover[0]) * t, hover[1] + (end[1] - hover[1]) * t), bare[i % 2], SOCK_AT))
    frames.append(frame((0, 0), None, SOCK_AT))             # the last frame: only the sock (held while the sprite is up)
    save(np.concatenate(frames, axis=1), 'drone_flyin')
    print(f'drone_flyin: frame {W}x{H}, {len(frames)} columns, position ({(x0 + x1) / 2 * UX}, {y1 * UY:.1f}), scale 2.0, 8 fps')

# ── Kroll and Dunleavy in the corridor behind the shower bars, the painted gate in front of them ──
# Each his own sprite, idle loop and hotspot (owner, Dec 5 2026: "Kroll needs his own animation, separate from
# Dunleavy ... it's hard to click on either one"): Dunleavy in front on the left, looking at his watch (his phone, the
# lines say) between stretches of standing; Kroll a step behind his shoulder on the right, tapping his baton. Kroll is
# the owner's own sheet (sprites/raw/shower_kroll_raw.webp, Dec 7 2026: one row of four on blue: standing still, the
# baton in his palm, weight on the other foot, head turned a little toward us), keyed with advkit.keying.
# Their size (owner, Dec 7 2026: "like tiny compared to our main character"): the gate is at the front of the room,
# so the men just behind it are as near the camera as Gus at his nearest, and grown men: each is read on his sheet's
# OWN grid (5.375 raw px a cell for both sheets, which makes Dunleavy 125 game px and Kroll 134, a big man; Gus is
# 120). Both are drawn at scale 2.0, one sprite pixel per game pixel, like Gus.
BARS_BOX = (390, 100, 480, 270)                # game px region of the gate and the corridor behind it
SHOWER_GUARDS = {   # who: (cell x0, x1 in game px, feet x, feet y, raw px a game px, frames, loop); Dunleavy in front
    'dunleavy': (404, 460, 433, 267, 5.375, [1, 3], [0] * 10 + [1] * 6 + [0] * 4),
    # Kroll at 2 fps: mostly still, the baton into his palm and held, a look toward us, the weight on his other foot
    'kroll': (446, 480, 469, 264, 5.375, [0, 1, 2, 3], [0] * 5 + [1, 1, 1, 0] + [0] * 3 + [3] * 3 + [0] * 2 + [2] * 3),
}
KROLL_RAW = 'sprites/raw/shower_kroll_raw.webp'
def kroll_frames():
    """Kroll's four frames from the owner's sheet, left to right: (the sheet, [(rgba crop, (y, x) in the sheet)]).
    A hard key (pixel art: no soft edge; his mirrored lenses lead blue by at most about 12, the screen by 250)."""
    a = np.asarray(Image.open(KROLL_RAW).convert('RGB')).astype(int)
    _, alpha = keying.screen_key(a, hard=85, despill=None)
    comps = components(alpha > 0.5, 20000)
    assert len(comps) == 4, f'{KROLL_RAW}: {len(comps)} figures, not 4 (re-prompt the runbook step)'
    return a, [(rgba(a, sl, m), off(sl)) for sl, m in comps]
def feet_x(f, rows=6):
    """The middle of his shoes (the bottom rows): where a standing man is planted, whatever his arms and head do."""
    return np.nonzero((f[-rows:, :, 3] > 0).any(0))[0].mean()
GUARD_LIGHT = np.array([0.86, 0.94, 0.91])     # the corridor's green light
def shower_bar_columns(region, y0):
    """The bars' columns in the corridor picture: every column that is the bars' grey (or their black outline) most
    of the way down, below the crossbar (game rows 155-260); a one-column gap (a bar's highlight) is closed. The tiles
    behind are greener."""
    band = region[155 - y0:260 - y0]
    bar = (np.median(band[..., 1] - band[..., 0], 0) < 37) | ((band.sum(2) < 80).mean(0) > 0.5)
    bar[1:-1] |= bar[:-2] & bar[2:]
    return bar
def shower_gate_front(region, x0, y0):
    """True where the painted gate is in front of the men: its bars, the crossbar (it slopes down to the right, about
    126-131 at the stile and 131-138 at the frame's edge, outlines included) and the lock box on the stile."""
    h, w = region.shape[:2]
    yy, xx = np.mgrid[y0:y0 + h, x0:x0 + w]
    cross = (yy >= 125 + (xx - 399) * 5 / 81) & (yy <= 132 + (xx - 399) * 7 / 81)
    lock = (xx >= 398) & (xx <= 416) & (yy >= 130) & (yy <= 162)
    return np.broadcast_to(shower_bar_columns(region, y0)[None, :], (h, w)) | cross | lock
def shower_guards():
    da, dframes = dunleavy_frames()
    x0, y0, x1, y1 = BARS_BOX
    region = room('showers')[y0:y1, x0:x1].astype(int)
    front = shower_gate_front(region, x0, y0)
    taken = np.zeros(region.shape[:2], bool)                # Dunleavy's pixels: Kroll stands just behind his shoulder
    for who, (cx0, cx1, fx, fy, step, picks, loop) in SHOWER_GUARDS.items():
        if who == 'kroll':
            ka, kframes = kroll_frames()
            raw = [(kframes[k][0], kframes[k][1], False) for k in picks]
            a = ka
        else:
            raw = [(dframes[k][0], dframes[k][1], True) for k in picks]
            a = da
        cells, mine = [], np.zeros(region.shape[:2], bool)
        heads = []
        fs = []
        for img, at, mirror in raw:
            f = shrink(img, a, 1 / step, at)
            if mirror:
                f = np.ascontiguousarray(f[:, ::-1])
            f[..., :3] = np.clip(f[..., :3].astype(float) * GUARD_LIGHT, 0, 255).astype(np.uint8)
            fs.append(f)
            if who == 'kroll':                                 # feet anchored: his weight shifts and his head turns
                heads.append(feet_x(f))
            else:                                              # the head alone, not the shoulders
                heads.append(np.nonzero((f[: f.shape[0] // 10, :, 3] > 0).any(0))[0].mean())
        for f, hd in zip(fs, heads):                          # anchored: the arm moves, the man stays put
            cell = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
            paste(cell, f, int(round(fx - fs[0].shape[1] / 2 + heads[0] - hd - x0)), fy - f.shape[0] - y0)
            cell[taken] = 0
            him = cell[..., 3] > 0
            mine |= him
            cell[him & front, :3] = region[him & front].astype(np.uint8)   # the painted gate in front of him
            cells.append(cell[:, cx0 - x0:cx1 - x0])                       # his own slice of the corridor
        taken |= mine
        top = min(np.nonzero(c[..., 3].any(1))[0].min() for c in cells)
        bottom = fy - y0                                                    # the cell ends at his feet (the anchor)
        cells = [c[top:bottom] for c in cells]
        save(np.concatenate([cells[i] for i in loop], axis=1), f'shower_{who}')
        H, W = cells[0].shape[:2]
        print(f'shower_{who}: frame {W}x{H}, {len(loop)} columns, position ({(cx0 + cx1) / 2 * UX}, {fy * UY:.1f}), '
              f'scale 2.0, {max(f.shape[0] for f in fs)} game px tall')

# ── Shoes through the open food slot: his white T-shirt fills the slot's opening while he stands at the door ──
# The slit window shows his face (build_people.py: his hair from game y 68, his shirt collar from y 97), so he is
# cut from his chow-hall frame at the size that puts his collar there, centred on the slit, and only what the slot's
# opening (the corridor's warm brick, in food_slot_open_empty.png) would show of him is kept.
SLOT_ANCHOR = (398, 174)          # the tray sprite's bottom-centre, game px (the tray object's 796, 464 in 960x720)
SLIT_X, HAIR_Y, COLLAR_Y = 417, 68, 97
def shoes_in_slot():
    a, comps = staff_frames()
    sl, m = comps[0]                                           # Shoes, standing
    img = rgba(a, sl, m)
    al = img[..., 3] > 0
    white = al & (img[..., :3].min(2) > 200)
    rows = np.nonzero(white.sum(1) > 0.4 * al.sum(1).clip(1))[0]
    top, collar = np.nonzero(al.any(1))[0][0], rows[rows > al.shape[0] * 0.1][0]
    k = (COLLAR_Y - HAIR_Y) / (collar - top)
    f = shrink(img, a, k, off(sl))
    fal = f[..., 3] > 0
    head = np.nonzero(fal[: f.shape[0] // 8].any(0))[0].mean()
    fx0 = int(round(SLIT_X - head)); fy0 = HAIR_Y - int(np.nonzero(fal.any(1))[0][0])
    slot = np.asarray(Image.open('sprites/source/food_slot_open_empty.png').convert('RGBA'))[::4, ::4].astype(int)
    sh, sw = slot.shape[:2]
    sx0, sy0 = SLOT_ANCHOR[0] - sw // 2, SLOT_ANCHOR[1] - sh
    warm = (slot[..., 3] > 0) & (slot[..., 0] - slot[..., 2] > 45)          # the brick and its mortar seen through the slot
    warm = ndimage.binary_closing(warm, iterations=2) & (slot[..., 3] > 0)
    out = np.zeros((sh, sw, 4), np.uint8)
    paste(out, f, fx0 - sx0, fy0 - sy0)
    out[~warm] = 0
    ys, xs = np.nonzero(out[..., 3] > 0)
    # kept down to one row under the slot's bottom, so the depth sort draws him over the tray sprite (anchored there)
    out = np.concatenate([out, np.zeros((1, sw, 4), np.uint8)])[ys.min():, xs.min():xs.max() + 1]
    save(out, 'shoes_in_slot')
    bx = sx0 + (xs.min() + xs.max() + 1) / 2; by = sy0 + sh + 1
    print(f'shoes_in_slot: {out.shape[1]}x{out.shape[0]}, position ({bx * UX}, {by * UY:.1f}), scale 2.0')

# ── The guards through the open food slot (the owner: "Kroll doesn't have a body" while breakfast keeps the slot
# open): whoever's face fills the window shows his uniform through the slot, the way Shoes does. Each guard is cut from
# his own standing frame at the size Shoes's body is (his crown to his collar the window's hair-to-collar span: a
# collar sits at COLLAR_SHARE of a standing man's height in these sheets), centred on the slit, and only what the
# slot's opening would show of him is kept.
COLLAR_SHARE = 0.19
def guard_in_slot(name, a, img, at, mirror=False):
    al = img[..., 3] > 0
    ys = np.nonzero(al.any(1))[0]
    k = (COLLAR_Y - HAIR_Y) / ((ys[-1] - ys[0]) * COLLAR_SHARE)
    f = shrink(img, a, k, at)
    if mirror:
        f = np.ascontiguousarray(f[:, ::-1])
    fal = f[..., 3] > 0
    head = np.nonzero(fal[: f.shape[0] // 8].any(0))[0].mean()
    fx0 = int(round(SLIT_X - head)); fy0 = HAIR_Y - int(np.nonzero(fal.any(1))[0][0])
    slot = np.asarray(Image.open('sprites/source/food_slot_open_empty.png').convert('RGBA'))[::4, ::4].astype(int)
    sh, sw = slot.shape[:2]
    sx0, sy0 = SLOT_ANCHOR[0] - sw // 2, SLOT_ANCHOR[1] - sh
    warm = (slot[..., 3] > 0) & (slot[..., 0] - slot[..., 2] > 45)
    warm = ndimage.binary_closing(warm, iterations=2) & (slot[..., 3] > 0)
    out = np.zeros((sh, sw, 4), np.uint8)
    paste(out, f, fx0 - sx0, fy0 - sy0)
    out[~warm] = 0
    ys, xs = np.nonzero(out[..., 3] > 0)
    out = np.concatenate([out, np.zeros((1, sw, 4), np.uint8)])[ys.min():, xs.min():xs.max() + 1]
    save(out, f'{name}_in_slot')
    bx = sx0 + (xs.min() + xs.max() + 1) / 2; by = sy0 + sh + 1
    print(f'{name}_in_slot: {out.shape[1]}x{out.shape[0]}, position ({bx * UX}, {by * UY:.1f}), scale 2.0')

# ── The seated men's legs (owner, Dec 5 2026: "they need legs or benches so they read as sitting") ──
# Gus's own shins and sandals (gus_idle.png frame 0, the same orange and the same game pixels), his stance closed up,
# under each table from the table top's bottom edge to the floor by the far stool. A leg pixel shows only where the
# painting there is open floor (red) or the far stool he sits on (behind him); the table top, its centre post and
# the near stools stay in front. Rows and columns are game pixels of chow_hall.webp (1920x1080 = 4x).
SEATED = {  # name: (x centre, first floor row under the table top, sole row + 1, the far stool behind him (x0, y0, x1, y1))
    'ruiz': (445, 213, 238, (456, 213, 464, 230)),
}
def seated_legs():
    floor_ = chow_floor()
    gus = np.asarray(Image.open('sprites/gus_idle.png').convert('RGBA'))[:124, :80]
    legs = np.concatenate([gus[:, :38], gus[:, 43:]], axis=1)          # the gap between his feet closed up: knees together
    for name, (cx, top, sole, (bx0, by0, bx1, by1)) in SEATED.items():
        h = sole - top
        f = legs[legs.shape[0] - h:]
        xs = np.nonzero(f[..., 3].any(0))[0]
        f = f[:, xs.min():xs.max() + 1].copy()
        x0 = cx - f.shape[1] // 2
        for y in range(h):
            for x in range(f.shape[1]):
                gx, gy = x0 + x, top + y
                floor = floor_[gy, gx]
                if not (floor or (bx0 <= gx < bx1 and by0 <= gy < by1)):
                    f[y, x, 3] = 0
        f[..., 3] = np.where(f[..., 3] > 0, 255, 0)
        save(f, f'chow_{name}_legs')
        print(f'chow_{name}_legs: frame {f.shape[1]}x{f.shape[0]}, 1 column, position ({(x0 + f.shape[1] / 2) * UX}, {sole * UY:.1f}), scale 2.0')

def guards_in_slot():
    ka, kframes = kroll_frames()
    kroll, kat = kframes[0]                # Kroll standing still, from his own sheet, as behind the shower bars
    guard_in_slot('kroll', ka, kroll, kat)
    da, dframes = dunleavy_frames()
    dun, dat = dframes[0]
    guard_in_slot('dunleavy', da, dun, dat, mirror=True)

if __name__ == '__main__':
    camera()
    dunleavy()
    drone()
    sock()
    tray()
    fan()
    shelf()
    icons()
    tank()
    tank_portrait()
    people_v2()
    staff()
    drone_flyin()
    shower_guards()
    shoes_in_slot()
    guards_in_slot()
    seated_legs()
