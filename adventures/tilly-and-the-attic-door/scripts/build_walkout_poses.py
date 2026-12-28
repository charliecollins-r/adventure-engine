"""The walk-out and raisin poses from the owner's Gemini sheets in sprites/raw/ (pure-blue backgrounds):
  tilly_walk_away.png   Tilly from behind, walking away (6 frames), sized like tilly_walk: the character's
                        `walk_away` set, played as she walks up through the round door (directions ["up"])
  biscuit_trot_a/b/c.png Biscuit waking on her pouf (loaf, head up, stretch), hopping down and trotting to the round
                        door, where she fades out in the doorway (drawn whole, over the rim). An object can't move, so each step is drawn
                        where it happens (like tilly_climb), shrinking with the floor's depth, with a soft contact
                        shadow; the route is cut into three sheets shown one after another (one sheet would be
                        tens of thousands of pixels wide). Timings and places go to scripts/biscuit_trot.json, which
                        build_adventure.py reads.
  (biscuit_peek.png, her peek at the key's CLINK, is made by build_sprites.py from the loaf's frames: its numbers go
                        under `peek` here.)
  Every Biscuit frame is graded toward the pouf's shade (advkit.sprites.shade_to), easing off as she trots away.
  tilly_raisin.png      Tilly kneeling at the crack: reaching in, pinching the raisin, sitting back holding it up in
                        disgust (3 frames, facing left), placed where tilly_fish kneels (her knees and back line up).
  tilly_pet.png         Tilly kneeling against Biscuit's pouf, her fingers behind Biscuit's ear (3 frames: a smile, eyes
                        shut, a laugh), tilly_fish's kneeling size at the pouf's depth (its place under `pet`).
  source/tilly_reach_shelf_full.png  Tilly on the closed toy chest taking the magnet off the high shelf (4 frames:
                        reaching, on tiptoe, the magnet in her hand, held to her chest), her standing size in front of
                        the chest (under `reach_shelf`); build_pose_talk.py cuts the played sheets from it (the grab, the
                        hold, the tiptoes).
Run from the adventure folder after build_sprites.py: python3 scripts/build_walkout_poses.py (Pillow, NumPy, SciPy, OpenCV)."""
import json, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import sprites as S  # noqa: E402
from advkit.adventure import depth_at  # noqa: E402

def figures(name, row_height=None, min_px=3000):
    """Soft-keyed figures (RGBA uint8) in reading order, blue edge tint warmed, the drawn ground line dropped."""
    rgb = S.load_rgb(f'sprites/raw/{name}.webp')
    col, alpha = S.soft_key(rgb)
    col = S.warm_edges(col, alpha)
    hard = S.drop_ground_line(alpha > 0.5)
    out = []
    for sl, own in S.components(hard, min_px, row_height):
        own = ndimage.binary_fill_holes(own)
        own = ndimage.binary_dilation(own, iterations=2) & (alpha[sl] > 0)
        f = np.zeros(own.shape + (4,), np.float64)
        f[..., :3] = col[sl]
        f[..., 3] = np.where(own, alpha[sl], 0) * 255
        out.append(f.clip(0, 255).astype(np.uint8))
    return out

def resize(f, k):
    im = Image.fromarray(f, 'RGBA')
    return np.asarray(im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS))

def height(f):
    ys = np.nonzero((f[..., 3] > 128).any(1))[0]
    return ys.max() - ys.min() + 1

def body(f):
    """The figure without thin bits (a string, a raisin held out): the largest piece after an opening."""
    m = cv2.morphologyEx((f[..., 3] > 128).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    k, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return lab == 1 + int(np.argmax(st[1:, 4]))

def right_knees(f):
    """Her back/feet (right edge) and knees (bottom) of the body: the point a kneeling pose stays put on."""
    ys, xs = np.nonzero(body(f))
    return xs.max() + 1, ys.max() + 1

# ── Tilly walking away ───────────────────────────────────────────────────────────────────────────────────────────
walk = np.asarray(Image.open('sprites/tilly_walk.png'))
# her height in tilly_walk's pixels: the taller of the two stride frames (0 and 3, both feet down; the six-frame cycle
# repeats its settle and pass frames, so a median over the sheet would lean on those)
side_h = max(height(walk[:, i * 223:(i + 1) * 223]) for i in (0, 3))
away = figures('tilly_walk_away_raw')
k = side_h / np.median([height(f) for f in away])
away = [resize(f, k) for f in away]
cells, W, H = S.cells(away, anchor='head', pad=4)
S.save(S.loop(cells, range(len(cells))), 'sprites/tilly_walk_away.png')
print('tilly_walk_away', len(cells), 'frames', W, 'x', H, '(scale it like tilly_walk, 0.39)')

# ── Tilly and the raisin ─────────────────────────────────────────────────────────────────────────────────────────
FISH_W, FISH_H, FISH_S, FISH_AT = 295, 499, 0.29, (432, 627)       # tilly_fish's frame, scale and place
fish0 = np.asarray(Image.open('sprites/tilly_fish.png'))[:, :FISH_W]
def shins(f):
    """Width of the kneeling legs on the floor (the bottom eighth of the body): her size, whatever she does above."""
    m = body(f); ys = np.nonzero(m.any(1))[0]; band = m[ys.max() - (ys.max() - ys.min()) // 8:ys.max() + 1]
    xs = np.nonzero(band.any(0))[0]; return xs.max() - xs.min() + 1
def height_of_body(f):
    ys = np.nonzero(body(f).any(1))[0]; return ys.max() - ys.min() + 1
rais = figures('tilly_raisin_raw')
RS = 0.29                                                           # drawn at tilly_fish's scale
k = height_of_body(fish0) / height_of_body(rais[2])               # head to knees, kneeling upright in both
rais = [resize(f, k) for f in rais]
fx, fy = right_knees(fish0)
target = (FISH_AT[0] - FISH_W * FISH_S / 2 + fx * FISH_S, FISH_AT[1] * 0.75 - (FISH_H - fy) * FISH_S)   # 960x540
NUDGE = (-4, 9)                                                     # a little lower and left: her fingers dip into the crack's mouth
target = (target[0] + NUDGE[0], target[1] + NUDGE[1])
sheet, W, H, pos = S.place_at(rais, [right_knees(f) for f in rais], [target] * 3, RS)
order = [0, 0, 0, 1, 1, 1, 2]                                       # 2 fps: reach, pinch, then hold it up (held)
S.save(np.concatenate([sheet[:, i * W:(i + 1) * W] for i in order], 1), 'sprites/tilly_raisin.png')
print('tilly_raisin', len(order), 'steps', W, 'x', H, 'scale', RS, 'size k', round(k, 3),
      'position', round(pos[0], 1), round(pos[1], 1))

# ── Biscuit wakes and trots to the door ──────────────────────────────────────────────────────────────────────────
# Dec 28 2026 (the independent panel's designer: she read small for the near pouf, a third of Tilly's height at the
# back wall though she lies in the foreground): a quarter bigger, 0.19 → 0.2375; the trot, the peek and the pet's
# reach to her ear are all measured from this, so they grow with her
LOAF_W, LOAF_H, LOAF_S, LOAF_AT = 318, 320, 0.2375, (828, 667)      # biscuit_loaf's frame, scale and place (round 12
# re-review: 8 units left of 858, so Tilly's petting hand reaches her ear with her knees still on the boards)
# her eyes-open loaf frame (the trot's size and centre are measured on it): biscuit_peek's 4th step (build_sprites.py)
loaf0 = np.asarray(Image.open('sprites/biscuit_peek.png'))[:, 3 * LOAF_W:4 * LOAF_W]
def width(f):
    xs = np.nonzero((f[..., 3] > 128).any(0))[0]; return xs.max() - xs.min() + 1
cats = figures('biscuit_trot_raw', row_height=300)                  # loaf, loaf (head up), stretch, 5 trot frames
k = width(loaf0) / np.median([width(f) for f in cats[:2]])
# the room's tone (build_sprites.py room_tone: warm multiply, a little less saturation)
def room_tone(f, warm=0.08, desat=0.10):
    rgb = f[..., :3].astype(float); lum = rgb @ np.array([0.3, 0.59, 0.11])
    rgb = rgb + (lum[..., None] - rgb) * desat
    rgb = rgb * (1 - warm) + rgb * np.array([1.0, 0.86, 0.66]) * warm
    return np.dstack([rgb, f[..., 3]]).clip(0, 255).astype(np.uint8)
cats = [room_tone(resize(f, k)) for f in cats]                      # now in biscuit_loaf's pixels (drawn at LOAF_S)
with open('adventure.json', encoding='utf-8') as _f:                   # the attic floor's depth_scale, read, not copied
    _SCN = json.load(_f)
def depth(y):
    return depth_at((_SCN, 'attic'), y)
POUF_DEPTH = depth(700)                                              # the pouf stands at the front of the floor
loaf_cx = np.nonzero((loaf0[..., 3] > 128).any(0))[0].mean()       # her centre in the loaf frame (not the cell's)
FPS, SPEED = 8, 210                                                 # steps per second; trot speed in 960x720 px/s
steps = []                                                           # (frame, x, y (720), lift px, fade)
start = (LOAF_AT[0] + (loaf_cx - LOAF_W / 2) * LOAF_S, LOAF_AT[1])
for fr in (0, 0, 1, 1, 1, 2, 2, 2):                                 # wake, look up, stretch: 1 s
    steps.append((fr, *start, 0, 1))
hop_to = (738, 684)
for i in range(1, 4):                                                # hop down off the pouf in an arc
    t = i / 3
    steps.append((3 + i % 5, start[0] + (hop_to[0] - start[0]) * t, start[1] + (hop_to[1] - start[1]) * t,
                  28 * np.sin(np.pi * t), 1))
route = [hop_to, (565, 602), (482, 550), (412, 526), (398, 490), (394, 452), (392, 436)]
seg = [np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(route, route[1:])]
total = sum(seg)
# the floor at the trot's speed; from the doorway's foot (route[3]) she slows to a careful step up into it, so her
# fade has time to read (about 0.7 s, six frames) instead of blinking out in three
# Dec 28 2026 (the independent panel's round 8: "she fades out on the floorboards beside the crack, a body length
# below and right of the round doorway"): she stays whole until her feet reach the rim's foot (y 474, where Tilly's
# own fade starts), then steps up onto the sill at a careful pace (SILL_K) and fades over her last 38 units, inside
# the opening, as Tilly does
SLOW_FROM, SLOW_K = sum(seg[:3]), 0.6
FADE_FROM, FADE_TO, SILL_K = 474, 436, 0.32
SILL_FROM = sum(seg[:4]) + seg[4] * (route[4][1] - FADE_FROM) / (route[4][1] - route[5][1])
dists, d = [], 0.0
while d < total:
    d = min(total, d + SPEED / FPS * (SILL_K if d >= SILL_FROM else SLOW_K if d >= SLOW_FROM else 1))
    dists.append(d)
for i, d in enumerate(dists, 1):
    j = 0
    while j < len(seg) - 1 and d > seg[j]: d -= seg[j]; j += 1
    a, b = route[j], route[j + 1]; t = min(1, d / seg[j])
    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
    # she is drawn whole, over the painting and the door's rim, the whole way (owner, Dec 22 2026: nothing crops her);
    # she fades smoothly as she steps up into the doorway, from the rim's foot (y 474) to nothing on the stairs (436)
    fade = float(np.clip((FADE_FROM - y) / (FADE_FROM - FADE_TO), 0, 1))
    steps.append((3 + (i + 3) % 5, x, y, 0, 1 - fade))
steps.append((3, *route[-1], 0, 0))                                 # gone
SHEET_S = 0.5                                                        # sheet px per screen px: 2 (sharp when scaled up)
TROT_K = 1.3                                                         # trot frames' size to the loaf's (head widths)
# the pouf's shade grade (build_sprites.py gives the loaf the same), full on the pouf, gone by the middle of the floor
POUF_SHADE = S.room_colour('backgrounds/attic.webp', (900, 640, 940, 690))
def shade_k(x):
    return 0.18 * float(np.clip((x - 565) / (start[0] - 565), 0, 1))
def cat_frame(fr, y, lift, alpha, x=None):
    f = cats[fr]
    if x is not None:
        f = S.shade_to(f, POUF_SHADE, shade_k(x), 0.06 * shade_k(x) / 0.18)
    s = LOAF_S * (POUF_DEPTH if fr < 3 and lift == 0 and y < 680 else depth(y)) / POUF_DEPTH / SHEET_S
    if fr >= 3:   # Gemini drew the trotting cat smaller than the loaf (her head was about 3/4 its size): match them
        s *= TROT_K
    f = resize(f, s).astype(float)
    h, w = f.shape[:2]; pad = int(lift / SHEET_S) + 6
    cell = np.zeros((h + pad, w, 4))
    ys, xs = np.nonzero(f[..., 3] > 128); cx = (xs.min() + xs.max()) / 2
    # a soft contact shadow on the floor (biscuit_loaf's), under her feet even mid-hop
    yy, xx = np.mgrid[0:h + pad, 0:w]
    sh = np.clip(1 - ((xx - cx) / (w * 0.36)) ** 2 - ((yy - (h + pad - 3)) / 5.0) ** 2, 0, 1) ** 0.7
    cell[..., :3] = (45, 25, 30); cell[..., 3] = sh * 0.45 * 255
    top = h + pad - h - int(lift / SHEET_S) - 3
    sub = cell[top:top + h]; a = f[..., 3:4] / 255
    sub[..., :3] = f[..., :3] * a + sub[..., :3] * (1 - a)
    sub[..., 3] = f[..., 3] + sub[..., 3] * (1 - a[..., 0])
    cell[..., 3] *= alpha
    return cell.clip(0, 255).astype(np.uint8), cx, h + pad - 3          # the frame, its feet point
SEGMENTS = [(0, 11), (11, 22), (22, len(steps))]
out = {'fps': FPS, 'scale': SHEET_S, 'loaf_scale': LOAF_S, 'segments': []}
t0 = 0.0
for name, (a, b) in zip('abc', SEGMENTS):
    frs, anc, tgt = [], [], []
    for fr, x, y, lift, alpha in steps[a:b]:
        f, cx, fy = cat_frame(fr, y, lift, alpha, x)
        frs.append(f); anc.append((cx, fy)); tgt.append((x, y * 0.75))
    sheet, W, H, pos = S.place_at(frs, anc, tgt, SHEET_S)
    S.save(sheet, f'sprites/biscuit_trot_{name}.png')
    out['segments'].append({'file': f'sprites/biscuit_trot_{name}.png', 'frame_width': W, 'frame_height': H,
                            'columns': b - a, 'position': [round(pos[0], 1), round(pos[1], 1)],
                            'start': round(t0, 3)})
    print(f'biscuit_trot_{name}', b - a, 'steps', W, 'x', H, 'position', round(pos[0], 1), round(pos[1], 1),
          'from', round(t0, 2), 's')
    t0 += (b - a) / FPS
out['seconds'] = round(t0, 3)

# Biscuit's mid-game peek: build_sprites.py makes it from the loaf's own frames (round 12), so it takes the loaf's
# frame, size and place; only its timing is written here, for build_adventure.py
_peek = Image.open('sprites/biscuit_peek.png')
out['peek'] = {'file': 'sprites/biscuit_peek.png', 'frame_width': LOAF_W, 'frame_height': LOAF_H,
               'columns': _peek.width // LOAF_W, 'fps': 4, 'scale': LOAF_S, 'position': list(LOAF_AT)}
assert _peek.width % LOAF_W == 0 and _peek.height == LOAF_H, 'biscuit_peek is no longer in the loaf frame size'

# ── Tilly pets Biscuit ───────────────────────────────────────────────────────────────────────────────────────────
# tilly_pet_raw (the owner's sheet, Dec 5 2026): kneeling, turned to the right, one hand up scratching; a smile, a
# giggle with her eyes shut, a laugh. Sized like the other kneeling poses (head to knees, as tilly_fish), drawn at
# the pouf's depth, and placed so her scratching fingers land behind Biscuit's left ear: the floor stops at the
# pouf's left side, so she kneels against its front, a short step right of where she stood.
pet = figures('tilly_pet_raw')
k = height_of_body(fish0) / np.median([height_of_body(f) for f in pet])
pet = [resize(f, k) for f in pet]                                    # now in tilly_fish's pixels
def fingers(f):
    """Her scratching fingertips: the rightmost opaque point in the top half (the raised hand)."""
    a = f[..., 3] > 128; top = a[:a.shape[0] // 2]; ys, xs = np.nonzero(top)
    i = int(np.argmax(xs)); return xs[i], ys[i]
def knees(f):
    """The bottom centre of her body (knees and shoes on the floor): the point the pose stays put on."""
    ys, xs = np.nonzero(body(f)); return (xs.min() + xs.max()) / 2, ys.max() + 1
# round 12: she floated halfway up the pouf's side wall and was lit like the lantern. Now a little smaller and set
# down and left, so her knees are on the boards at the pouf's foot and her hand on Biscuit's head, graded toward the
# pouf's shade like Biscuit (her contact shadow is the prop's `shadow`, build_adventure.py). Round 12 re-review: her
# fingertips hung short of the ear, so the nudge is now right and up of the ear point (with the loaf 8 units left)
PET_K, PET_NUDGE = 0.94, (1, 10)                                    # size factor; knees moved, in 960x540 units
PET_S = FISH_S * depth(700) / depth(FISH_AT[1]) * PET_K             # tilly_fish's size at the pouf's depth, a touch smaller
pet = [S.shade_to(f, POUF_SHADE, 0.22, 0.08) for f in pet]
EAR = (55, 75)                                                       # behind her left ear, in the loaf frame's pixels
ear = (LOAF_AT[0] + (EAR[0] - LOAF_W / 2) * LOAF_S, LOAF_AT[1] * 0.75 - (LOAF_H - EAR[1]) * LOAF_S)
fx_, fy_ = fingers(pet[0]); kx, ky = knees(pet[0])
base = (ear[0] - (fx_ - kx) * PET_S + PET_NUDGE[0], ear[1] + (ky - fy_) * PET_S + PET_NUDGE[1])   # frame 0's knees, 960x540
sheet, W, H, pos = S.place_at(pet, [knees(f) for f in pet], [base] * len(pet), PET_S)
# 2 fps over her line (5.7 s): reaching in with a smile, eyes shut as the purr starts (1.4 s in), laughing at the
# "tiny motorboat", eyes shut again as she lets go
PET = [0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 1, 1]
S.save(np.concatenate([sheet[:, i * W:(i + 1) * W] for i in PET], 1), 'sprites/tilly_pet.png')
out['pet'] = {'file': 'sprites/tilly_pet.png', 'frame_width': W, 'frame_height': H, 'columns': len(PET), 'fps': 2,
              'scale': round(PET_S, 4), 'position': [round(pos[0], 1), round(pos[1], 1)]}
print('tilly_pet', len(PET), 'steps', W, 'x', H, 'scale', round(PET_S, 4), 'position', round(pos[0], 1), round(pos[1], 1))

# ── Tilly takes the magnet off the high shelf ────────────────────────────────────────────────────────────────────
# tilly_reach_shelf_raw (the owner's sheet, Dec 5 2026): standing, both arms up (a smile), both arms up (oh!), one
# hand up with the red magnet, holding it at her chest with a grin. She stands on the closed toy chest under the shelf:
# her size is her standing size on the floor in front of the chest (the last frame, standing straight, as tall as
# tilly_idle there), her feet on the lid (REACH_AT, where the runbook's true-size reference stood her).
idle0 = np.asarray(Image.open('sprites/tilly_idle.png'))[:, :307]
IDLE_S = _SCN['character']['sprite_sets']['idle']['scale']
REACH_AT, REACH_FLOOR = (190, 404), (176, 566)                     # her feet on the lid (right of centre: the magnet in her hand where it lay); the floor in front of the chest
reach = figures('tilly_reach_shelf_raw')
k = height(idle0) / height(reach[3])                                # in tilly_idle's pixels
reach = [resize(f, k) for f in reach]
REACH_S = IDLE_S * depth(REACH_FLOOR[1])
def feet(f):
    """The bottom centre of her shoes (the lowest band of the figure)."""
    a = f[..., 3] > 128; ys, xs = np.nonzero(a); low = ys > ys.max() - 12
    return (xs[low].min() + xs[low].max()) / 2, ys.max() + 1
sheet, W, H, pos = S.place_at(reach, [feet(f) for f in reach], [(REACH_AT[0], REACH_AT[1] * 0.75)] * 4, REACH_S)
# 2 fps over her line (4.3 s): reaching (1 s), on tiptoe (oh!), the magnet in her hand (it leaves the shelf at 2 s),
# then held to her chest with a grin
REACH = [0, 0, 1, 1, 2, 2, 3, 3, 3]
S.save(np.concatenate([sheet[:, i * W:(i + 1) * W] for i in REACH], 1), 'sprites/source/tilly_reach_shelf_full.png')
out['reach_shelf'] = {'file': 'sprites/source/tilly_reach_shelf_full.png', 'frame_width': W, 'frame_height': H,
                      'columns': len(REACH), 'fps': 2, 'scale': round(REACH_S, 4), 'magnet_gone': 2.0,
                      'position': [round(pos[0], 1), round(pos[1], 1)]}
print('tilly_reach_shelf', len(REACH), 'steps', W, 'x', H, 'scale', round(REACH_S, 4),
      'position', round(pos[0], 1), round(pos[1], 1))
json.dump(out, open('scripts/biscuit_trot.json', 'w'), indent=1)
