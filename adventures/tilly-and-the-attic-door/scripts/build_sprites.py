"""Tilly's sprites from the owner's Gemini sheets in sprites/raw/ (pure-blue backgrounds):
  tilly_idle.png   4 standing frames, facing the camera (feet on one line)
  tilly_walk.png   a six-frame walk cycle facing right, built from four raw frames (raw frame 1 dropped: a stray bun
                   of hair; raw 5 dropped: a third stride in a row). Feet plant on frames 0 and 3, where the engine
                   plays a footstep (agent guide, "Walking: the standard method"): stride, settle, pass, stride,
                   settle, pass. The settle and pass frames are shared by both halves (in profile her legs match).
  biscuit_loaf.png Biscuit lying in a loaf on the pouf, napping: 7 Gemini frames (open, eyes shut, half-shut, a look, an ear
                   flick, tail up), sizes matched, baked into a slow loop with her eyes shut but for one slow blink
  biscuit_peek.png the loaf's own frames, eyes opening, looking, closing (12 steps at 4 fps): her peek at the key's
                   CLINK and the raisin, in the loaf's place and size, so the swap is invisible
  tilly_tug.png    Tilly tugging at the locked chest (4 frames, mirrored to face it), a 12-step loop
  tilly_sit_talk.png the sitting frames with her talking mouths (4 rows; in sprites/source/, cut down to
                   tilly_sit_mouth.png, the mouth patches, at the end)
  tilly_sit.png    Tilly sitting sideways on the blanket over Grandpa's armchair, feet dangling and swinging, eyes closing (an 11-step loop)
  source/tilly_talk.png her standing frame with four mouths (closed, oo, oh, ah): each talking frame's mouth is blended
                   onto idle frame 0 after lining the faces up; build_pose_talk.py cuts the idle set's mouth patches
                   (sprites/tilly_idle_mouth.png) from it
  tilly_ride.png   Tilly riding Pepper: the painted Pepper cut out of the attic painting (so the ride lines up with
                   the room), with Tilly from tilly_ride_talk_raw (cut off Gemini's horse by colour) on its saddle,
                   rocked about the rockers: a 12-step loop; tilly_ride_talk.png has the same columns with 4 rows
                   (closed, oo, oh, ah) so her mouth follows the voice (sprite.talk)
  tilly_fish.png   kneeling by the crack, lowering the magnet, wiggling, the key on it, holding it up (21 steps)
  tilly_climb.png  climbing into the armchair (reach, knee up, two in-betweens, kneeling, sitting), each frame drawn
                   where it happens in one shared box; tilly_climb_down.png the same frames the other way
  old_raisins.png  a clump of three very old raisins on the crack's splinter, drawn in code (the raisin secret's seen cue)
Run from the adventure folder: python3 scripts/build_sprites.py (needs Pillow, NumPy)."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

def load(name):
    a = np.asarray(Image.open(f'sprites/raw/{name}.webp').convert('RGB')).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    dom = b - np.maximum(r, g)
    alpha = np.clip((120 - dom) / 50, 0, 1)
    # despill: pull leftover blue out of edge pixels
    b2 = np.minimum(b, np.maximum(r, g) + 12)
    a = np.stack([r, g, np.where(alpha < 1, b2, b)], -1)
    # drawn ground lines: thin dark rows that run across most of the sheet
    occ = (alpha > 0.5).sum(1) / alpha.shape[1]
    for y in np.where(occ > 0.6)[0]:
        if occ[max(0, y - 10)] < 0.45 and occ[min(len(occ) - 1, y + 10)] < 0.45:   # thin: empty-ish above and below
            alpha[max(0, y - 3):y + 4] = 0
    alpha[alpha < 0.08] = 0
    return warm_edges(a, alpha), alpha

def warm_edges(a, alpha, band=4):
    """The blue screen leaves a navy-purple tint on the outline: within `band` px of the transparent edge, pixels
    where blue dominates are recoloured to a warm dark brown of the same brightness (her painting inside is untouched)."""
    solid = alpha > 0.5
    near = ~solid
    grown = near.copy()
    for _ in range(band):
        g = grown.copy()
        g[1:] |= grown[:-1]; g[:-1] |= grown[1:]; g[:, 1:] |= grown[:, :-1]; g[:, :-1] |= grown[:, 1:]
        grown = g
    r, gch, b = a[..., 0], a[..., 1], a[..., 2]
    bluish = grown & solid & (b > r + 6) & (b > gch)
    lum = 0.3 * r + 0.59 * gch + 0.11 * b
    out = a.copy()
    out[..., 0] = np.where(bluish, np.clip(lum * 1.3, 0, 255), r)
    out[..., 1] = np.where(bluish, np.clip(lum * 0.95, 0, 255), gch)
    out[..., 2] = np.where(bluish, np.clip(lum * 0.7, 0, 255), b)
    return out

def runs(alpha, gap=6):
    cols = np.where((alpha > 0.5).sum(0) > 3)[0]
    out = []; s = p = cols[0]
    for c in cols[1:]:
        if c > p + gap: out.append((s, p)); s = c
        p = c
    out.append((s, p)); return out

def rgba(a, al):
    return Image.fromarray(np.dstack([a, al * 255]).clip(0, 255).astype(np.uint8), 'RGBA')

def sheet(frames, anchors, pad=6):
    """frames: RGBA images; anchors: (x, y) in each frame that should line up (x centre, feet y)."""
    left = max(ax for ax, ay in anchors); right = max(f.width - ax for f, (ax, ay) in zip(frames, anchors))
    top = max(ay for ax, ay in anchors); bottom = max(f.height - ay for f, (ax, ay) in zip(frames, anchors))
    W, H = left + right + 2 * pad, top + bottom + pad
    out = Image.new('RGBA', (W * len(frames), H), (0, 0, 0, 0))
    for i, (f, (ax, ay)) in enumerate(zip(frames, anchors)):
        out.paste(f, (i * W + pad + left - ax, pad + top - ay), f)
    return out, W, H

def figure_frames(name, keep=None):
    a, al = load(name); fr = []; anc = []
    for i, (x0, x1) in enumerate(runs(al)):
        if keep is not None and i not in keep: continue
        sub = al[:, x0:x1 + 1]; ys = np.where((sub > 0.5).sum(1) > 0)[0]; y0, y1 = ys.min(), ys.max()
        crop_a, crop_al = a[y0:y1 + 1, x0:x1 + 1], al[y0:y1 + 1, x0:x1 + 1]
        h = crop_al.shape[0]
        head = np.where(crop_al[: int(h * 0.3)] > 0.5)[1]     # line up on the head: no sideways wobble
        anc.append((int(round((head.min() + head.max()) / 2)), h))
        fr.append(rgba(crop_a, crop_al))
    return fr, anc

# The walk: raw frames 0 (stride), 2 (settle: front foot down, back heel up), 3 (pass: standing on one foot, the
# other knee up), 4 (stride). Measured on the raw sheet (feet x from the head line, raw px): stride 0 at -41/+88,
# settle -49/+54, pass -2 (the other foot 56 px up), stride 4 at -52/+83. The planted foot travels back about 132 raw px
# per half cycle, so her footfall in the game is 132 x 0.39 = ~51 units (build_adventure.py: walk_speed x 3 / frame_rate).
WALK_ORDER = [0, 1, 2, 3, 1, 2]   # indices into the kept frames: stride, settle, pass, stride, settle, pass
for name, out, keep in [('tilly_idle_raw', 'tilly_idle', None), ('tilly_walk_raw', 'tilly_walk', [0, 2, 3, 4])]:
    fr, anc = figure_frames(name, keep)
    im, W, H = sheet(fr, anc)
    order = None
    if out == 'tilly_idle':   # a slow loop: mostly still, then up on her toes, a lean, a head tilt
        order = [0, 0, 0, 0, 1, 0, 0, 0, 2, 2, 0, 0, 0, 3, 3, 0]
    if out == 'tilly_walk':
        order = WALK_ORDER
    if order:
        loop = Image.new('RGBA', (W * len(order), H), (0, 0, 0, 0))
        for i, k in enumerate(order): loop.paste(im.crop((k * W, 0, (k + 1) * W, H)), (i * W, 0))
        im = loop
    im.save(f'sprites/{out}.png'); print(out, im.width // W, 'frames', W, 'x', H)

# Talking frames: the mouths from the talk sheet, blended onto idle frame 0 (advkit.sprites.blend_mouths: each talk
# frame's face lined up on the idle face's eyes and nose, then only the mouth ellipse copied across)
import cv2, os, sys  # noqa: E401
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import sprites as S  # noqa: E402
idle = np.asarray(Image.open('sprites/tilly_idle.png'))[:, :307].astype(float)
fr, anc = figure_frames('tilly_talk_raw')
MOUTH = (150, 150)           # her mouth in idle frame 0
talk, matches = S.blend_mouths(idle, fr, MOUTH, order=[None, 3, 1, 2])   # closed (the idle frame), oo, oh, ah
talk_sheet = np.concatenate(talk, 1)
Image.fromarray(talk_sheet.clip(0, 255).astype(np.uint8), 'RGBA').save('sprites/source/tilly_talk.png'); print('tilly_talk 4 frames')


def components(name, min_area=3000):
    """Each figure on a raw sheet as an RGBA image, in reading order (rows top to bottom, then left to right)."""
    a, al = load(name)
    k, lab, st, _ = cv2.connectedComponentsWithStats((al > 0.5).astype(np.uint8))
    ids = [i for i in range(1, k) if st[i, 4] > min_area]
    rows = sorted(ids, key=lambda i: (st[i, 1] + st[i, 3] // 2) // 200 * 10000 + st[i, 0])
    out = []
    for i in rows:
        x, y, w, h, area = st[i]
        m = (lab[y:y + h, x:x + w] == i)
        out.append((rgba(a[y:y + h, x:x + w], al[y:y + h, x:x + w] * m), area))
    return out

def bottom_anchor(im):
    al = np.asarray(im)[..., 3] > 128; ys, xs = np.where(al)
    return int(np.median(xs)), int(ys.max())

def top_anchor(im):
    al = np.asarray(im)[..., 3] > 128; ys, xs = np.where(al)
    top = ys.min(); head = xs[ys < top + 60]
    return int(np.median(head)), int(top)

def loop_sheet(frames, order, out, pad=4, anchor=None):
    anc = [(anchor or bottom_anchor)(f) for f in frames]
    sh, W, H = sheet(frames, anc, pad=pad)
    loop = Image.new('RGBA', (W * len(order), H))
    for j, k in enumerate(order): loop.paste(sh.crop((k * W, 0, (k + 1) * W, H)), (j * W, 0))
    loop.save(f'sprites/{out}.png'); print(out, len(order), 'steps', W, 'x', H)


ROCKERS = [[(52, 240), (62, 250), (100, 262), (165, 280), (220, 278), (270, 262), (305, 240), (328, 225), (330, 215), (320, 211), (300, 216), (270, 235), (235, 250), (200, 258), (165, 258), (125, 250), (95, 240), (80, 230), (65, 226), (55, 230)],
           [(10, 230), (15, 220), (30, 219), (50, 225), (100, 229), (150, 230), (200, 230), (235, 226), (260, 225), (280, 228), (270, 235), (235, 240), (200, 240), (150, 239), (100, 238), (60, 235), (35, 242), (18, 244)]]
def pepper_mask(reg, pgrgb):
    """The painted Pepper's silhouette in the pepper_gone box. The Pepper-less edit repainted the area around her too,
    so the difference alone is no clean outline: the body and legs come from GrabCut seeded by the strongest
    differences, the rockers from the brown wood in the low band where the painting differs."""
    H_, W_ = reg.shape[:2]
    d = np.abs(reg[..., ::-1].astype(float) - pgrgb).sum(2)
    init = np.full((H_, W_), cv2.GC_PR_BGD, np.uint8)
    strong = cv2.morphologyEx((d > 110).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    init[strong > 0] = cv2.GC_PR_FGD
    init[:4] = cv2.GC_BGD; init[-2:] = cv2.GC_BGD; init[:, :4] = cv2.GC_BGD; init[:, -4:] = cv2.GC_BGD
    cv2.grabCut(reg, init, None, np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_MASK)
    body = (init == cv2.GC_FGD) | (init == cv2.GC_PR_FGD)
    k, lab, st, _ = cv2.connectedComponentsWithStats(body.astype(np.uint8))
    body = ndimage.binary_fill_holes(lab == 1 + int(np.argmax(st[1:, 4])))
    # the rockers, traced by hand (they are the same brown as the repainted floor, so no cut finds them), in the
    # pepper_gone box's pixels
    rk = np.zeros((H_, W_), np.uint8)
    for poly in ROCKERS: cv2.fillPoly(rk, [np.int32(poly)], 1)
    return body | rk.astype(bool)

# Riding Pepper: the painted Pepper itself, cut out of the room's painting (where it differs from pepper_gone), with
# Tilly from tilly_ride_talk_raw (cut off its horse by colour) sitting on the painted saddle. The whole rocks about the
# rockers' bottom centre, so the level frame lines up exactly with the painting. Four rows of mouths (sprite.talk).
from scipy import ndimage
bg = np.asarray(Image.open('backgrounds/attic.webp').convert('RGB')).astype(float)
IH, IW = bg.shape[:2]
pg = np.asarray(Image.open('sprites/pepper_gone.png').convert('RGBA')).astype(float)
PH, PW = pg.shape[:2]
px0 = round(631 * IW / 960 - PW / 2); py0 = round(543.8 * IH / 720 - PH)      # pepper_gone's place in the painting
reg = bg[py0:py0 + PH, px0:px0 + PW]
m = pepper_mask(cv2.cvtColor(reg.astype(np.uint8), cv2.COLOR_RGB2BGR), pg[..., :3])
pep_a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
pepper = np.dstack([reg, pep_a * 255])
ys, xs = np.where(m); rock_bottom = ys.max(); rock_cx = (xs.min() + xs.max()) / 2
# the painted saddle: brown, desaturated, in the middle of the horse's back
r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
sad = m & (r > g) & (g > b) & (r - b > 35) & (r < 175) & (ys.min() + 0.2 * (ys.max() - ys.min()) < np.arange(PH)[:, None]) \
      & (np.arange(PH)[:, None] < ys.min() + 0.5 * (ys.max() - ys.min())) & (np.arange(PW)[None] > xs.min() + 0.35 * (xs.max() - xs.min()))
k2, lab2, st2, _ = cv2.connectedComponentsWithStats(sad.astype(np.uint8))
j = 1 + int(np.argmax(st2[1:, 4])); sx, sy, sw, sh, _ = st2[j]
SEAT = (sx + sw / 2, sy)                                                             # top centre of the painted saddle
print('pepper', xs.min(), xs.max(), ys.min(), ys.max(), 'saddle', sx, sy, sw, sh)

# Tilly for the ride (tilly_ride_raw: four frames seated, hands forward to hold Pepper's handle peg; mouths:
# closed smile, oo, oh, a laugh). Frame 0 is the base; each other mouth is blended onto its face (the faces are lined
# up on the mouth itself: the heads turn a little between frames, so only a small patch around the mouth moves).
# She is sized by her head to the earlier ride (owner-approved size at Pepper's depth) and placed with her fists on
# the painted peg (PEG), so the peg sits in her hands.
def mouth_at(A, guess, r=26):
    """The mouth's centre near `guess` (x, y in the frame): the dark red-brown pixels there."""
    x0, y0 = guess
    sub = A[y0 - r:y0 + r, x0 - r:x0 + r]
    R, G, B, Al = [sub[..., i] for i in range(4)]
    m = (Al > 128) & (R < 150) & (R > B + 10) & (0.3 * R + 0.59 * G + 0.11 * B < 105)
    ys, xs = np.nonzero(m)
    return (x0 - r + xs.mean(), y0 - r + ys.mean()) if len(xs) > 8 else (x0, y0)
ride = [np.asarray(f).astype(float) for f, _ in components('tilly_ride_raw')]
GUESS = [(138, 107), (81, 122), (84, 122), (144, 113)]          # mouths by eye, per frame (refined by mouth_at)
mouths = [mouth_at(f, g) for f, g in zip(ride, GUESS)]
base = ride[0]
Hb, Wb = base.shape[:2]
yy, xx = np.mgrid[0:Hb, 0:Wb]
variants = [base]
def mouth_tilt(A, c, r=30):
    """The mouth's slant in degrees (its dark pixels' long axis; positive: the right corner lower)."""
    x0, y0 = int(c[0]), int(c[1])
    sub = A[y0 - r:y0 + r, x0 - r:x0 + r]
    R, G, B, Al = [sub[..., i] for i in range(4)]
    m = (Al > 128) & (R < 150) & (R > B + 10) & (0.3 * R + 0.59 * G + 0.11 * B < 105)
    ys, xs = np.nonzero(m)
    if len(xs) < 20: return 0.0
    w, v = np.linalg.eigh(np.cov(np.stack([xs - xs.mean(), ys - ys.mean()])))
    ax = v[:, -1]; ax = ax if ax[0] >= 0 else -ax
    return float(np.degrees(np.arctan2(ax[1], ax[0])))
# owner: her mouth must read level while she talks on Pepper. The small oo and oh mouths go on a face whose smile is
# painted out (the smile's corners showed beside them; a wider patch brought in the other drawing's jaw line instead,
# a slanted stroke), and the laugh, drawn on a tilted head, is turned level.
def smile_out(A, c, r=34):
    """`A` with the closed smile around `c` painted over with the skin around it (cv2.inpaint)."""
    x0, y0 = int(c[0]), int(c[1])
    rgb = A[..., :3].clip(0, 255).astype(np.uint8).copy()
    R, G, B = [rgb[..., i].astype(int) for i in range(3)]
    dark = (R < 160) & (R > B + 5) & (0.3 * R + 0.59 * G + 0.11 * B < 130)
    box = np.zeros(dark.shape, bool); box[y0 - 14:y0 + 12, x0 - r:x0 + r] = True
    m = cv2.dilate((dark & box).astype(np.uint8), np.ones((5, 5), np.uint8))
    out = A.copy(); out[..., :3] = cv2.inpaint(rgb, m, 5, cv2.INPAINT_TELEA)
    return out
plain = smile_out(base, mouths[0])
for k, (rx, ry, level) in ((1, (14, 13, False)), (2, (16, 15, False)), (3, (38, 26, True))):  # oo, oh (tight: the other drawing's jaw line sits close), the laugh
    src = ride[k]
    if level:
        t = mouth_tilt(src, mouths[k])
        src = cv2.warpAffine(src, cv2.getRotationMatrix2D(tuple(map(float, mouths[k])), t, 1.0),
                             (src.shape[1], src.shape[0]), flags=cv2.INTER_LINEAR)
        print('ride laugh turned level by', round(t, 1), 'degrees')
    dx, dy = mouths[k][0] - mouths[0][0], mouths[k][1] - mouths[0][1]
    M = np.float32([[1, 0, dx], [0, 1, dy]])                        # sample src at (x + dx, y + dy)
    warped = cv2.warpAffine(src, M, (Wb, Hb), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    d = ((xx - mouths[0][0]) / rx) ** 2 + ((yy - mouths[0][1]) / ry) ** 2
    msk = (np.clip((1 - d) / 0.45, 0, 1) * (warped[..., 3] > 200))[..., None]
    under = plain if k < 3 else base
    v = base.copy(); v[..., :3] = warped[..., :3] * msk + under[..., :3] * (1 - msk)
    variants.append(v)
print('ride mouths', [tuple(round(c) for c in m) for m in mouths])
TS = 0.41                                                          # her head is as big as on the earlier ride
fists = np.nonzero(base[..., 3] > 128)
band = (fists[0] > 0.45 * Hb) & (fists[0] < 0.6 * Hb)              # the fists: the leftmost part of the arm band
fx = fists[1][band]; fy = fists[0][band]; near = fx < fx.min() + 45
HANDS = (fx[near].mean(), fy[near].mean())
PEG = (865 - px0, 352 - py0)                                       # the painted handle peg's back end (it runs x 845-867,
                                                                   # y 349), in the pepper_gone box: her seat lands on the saddle
rows = [Image.fromarray(v.clip(0, 255).astype(np.uint8), 'RGBA') for v in variants]
rows = [im.resize((round(im.width * TS), round(im.height * TS)), Image.LANCZOS) for im in rows]
print('ride hands', tuple(round(c) for c in HANDS), 'peg', PEG)
P = 60
# Dec 28 2026 (the independent panel's director: "she perches on the horse's neck ahead of the saddle; the saddle is
# empty behind her"): with her fists on the painted peg's back end her seat landed on the saddle's front lip. She sits
# back in the saddle's dip now (SEAT_SHIFT, in the pepper_gone box's pixels), and the handle runs on through her fists:
# the painted peg carried back in its own colours (peg_run, drawn on Pepper under her, so her hands close round it)
SEAT_SHIFT = (14, -1)
peg_px = reg[PEG[1] - 3:PEG[1] + 4, PEG[0] - 16:PEG[0] - 2]                     # the painted peg's own wood
def peg_run(c):
    """The handle peg carried on from its painted back end to under her fists, in the peg's own shading."""
    a = np.asarray(c).astype(float)
    for dx in range(-2, SEAT_SHIFT[0] + 6):
        x = P + PEG[0] + dx
        col = peg_px[:, (dx + 2) % peg_px.shape[1]]
        for k_, dy in enumerate(range(-3, 4)):
            y = P + PEG[1] + dy
            rgb = col[k_] * (0.72 if dy in (-3, 3) else 1.0)                     # the dark outline top and bottom
            a[y, x, :3] = rgb; a[y, x, 3] = 255
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
# Dec 28 2026 (the independent panel's designer: "Pepper changes drawing for the ride"): the ride is drawn with no
# filter and no paper grain (art(grain=False)), so the cut-out Pepper is pixel for pixel the painted one; the room's
# warm sprite filter (SPRITE_WARM in build_adventure.py: sepia 0.16, saturate 1.04, brightness 0.97, contrast 0.96,
# CSS filter maths) is baked into Tilly alone, so she still matches herself in every other pose.
def warm(im):
    a = np.asarray(im).astype(float); rgb = a[..., :3] / 255
    s_ = 1 - 0.16
    sep = np.array([[0.393 + 0.607 * s_, 0.769 - 0.769 * s_, 0.189 - 0.189 * s_],
                    [0.349 - 0.349 * s_, 0.686 + 0.314 * s_, 0.168 - 0.168 * s_],
                    [0.272 - 0.272 * s_, 0.534 - 0.534 * s_, 0.131 + 0.869 * s_]])
    k = 1.04
    sat = np.array([[0.213 + 0.787 * k, 0.715 - 0.715 * k, 0.072 - 0.072 * k],
                    [0.213 - 0.213 * k, 0.715 + 0.285 * k, 0.072 - 0.072 * k],
                    [0.213 - 0.213 * k, 0.715 - 0.715 * k, 0.072 + 0.928 * k]])
    rgb = np.clip(rgb @ sep.T, 0, 1); rgb = np.clip(rgb @ sat.T, 0, 1)
    rgb = np.clip(rgb * 0.97, 0, 1); rgb = np.clip((rgb - 0.5) * 0.96 + 0.5, 0, 1)
    a[..., :3] = rgb * 255
    return Image.fromarray(a.round().clip(0, 255).astype(np.uint8), 'RGBA')
def compose(tilly):
    tilly = warm(tilly)
    c = Image.new('RGBA', (PW + 2 * P, PH + 2 * P))
    c.alpha_composite(Image.fromarray(pepper.clip(0, 255).astype(np.uint8), 'RGBA'), (P, P))
    c = peg_run(c)
    c.alpha_composite(tilly, (round(P + PEG[0] + SEAT_SHIFT[0] - HANDS[0] * TS),
                              round(P + PEG[1] + SEAT_SHIFT[1] - HANDS[1] * TS)))
    return c
def turned(c, deg): return c.rotate(deg, resample=Image.BICUBIC, center=(P + rock_cx, P + rock_bottom))
poses = [[turned(compose(rows[k_]), d) for d in (0, 5, -6)] for k_ in range(4)]  # level, back, forward
order = [0, 1, 1, 0, 2, 2, 0, 1, 1, 0, 2, 2]
FW, FH = PW + 2 * P, PH + 2 * P
for name, rr in (('tilly_ride', poses[:1]), ('tilly_ride_talk', poses)):
    sh = Image.new('RGBA', (FW * len(order), FH * len(rr)))
    for i, row in enumerate(rr):
        for j, k_ in enumerate(order): sh.paste(row[k_], (j * FW, i * FH))
    sh.save(f'sprites/{name}.png' if name == 'tilly_ride' else f'sprites/source/{name}.png')   # the full talk sheet is a source
pos = ((px0 + PW / 2) * 960 / IW, (py0 + PH + P) * 720 / IH)
print('tilly_ride', len(order), 'steps', FW, 'x', FH, 'scale', round(960 / IW, 4), 'position', round(pos[0], 1), round(pos[1], 1))

# Tilly in the armchair, sitting turned a little to the side (the second sheet; the first sat square-on and looked
# pasted onto the chair): legs together, two swings, eyes closed
figs = [f for f, _ in components('tilly_sit_raw')]
loop_sheet(figs, [0, 0, 0, 1, 2, 1, 2, 0, 0, 3, 3], 'tilly_sit', anchor=top_anchor)   # her head stays put; only the legs swing

# ...and talking while she sits: the standing face's four mouths (talk[k], lined up on idle frame 0 above) placed on
# her sitting face. The sitting frames are lined up on her head, so one placement fits every column.
# tilly_sit_talk.png: the same 11 columns, 4 rows (closed, oo, oh, ah); see sprite.talk.
rows_out, v, s3 = S.mouths_onto('sprites/tilly_sit.png', 11, idle, talk[1:], MOUTH)
Image.fromarray(np.concatenate(rows_out, 0).clip(0, 255).astype(np.uint8), 'RGBA').save('sprites/source/tilly_sit_talk.png')
print('tilly_sit_talk 11 x 4, face match', round(v, 2), 'scale', round(s3, 3))

# Biscuit lying on the pouf: sizes matched by area (the first frame came out larger)
figs = components('biscuit_loaf_raw')
ref_area = np.median([a for _, a in figs])
cats = []
for f, area in figs:
    s = (ref_area / area) ** 0.5
    cats.append(f if abs(s - 1) < 0.03 else f.resize((round(f.width * s), round(f.height * s)), Image.LANCZOS))
def room_tone(im, warm=0.08, desat=0.10, soften=0.6):
    """Gemini's cat is crisper and brighter than the gouache pouf: a warm multiply, a little less saturation and a
    slightly softer outline make her sit in the painting instead of on it."""
    from PIL import ImageFilter
    a = np.asarray(im).astype(float); rgb, al = a[..., :3], a[..., 3]
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    rgb = rgb + (lum[..., None] - rgb) * desat
    rgb = rgb * (1 - warm) + rgb * np.array([1.0, 0.86, 0.66]) * warm
    al = np.asarray(Image.fromarray(al.astype(np.uint8)).filter(ImageFilter.GaussianBlur(soften))).astype(float)
    return Image.fromarray(np.dstack([rgb, np.minimum(al, a[..., 3])]).clip(0, 255).astype(np.uint8), 'RGBA')
cats = [room_tone(c) for c in cats]
# ...and graded toward the pouf's cool lavender shade (round 11: she was lit as if under the lantern). The same grade
# is on her trot sheets (build_walkout_poses.py), easing off as she trots into the light.
import os, sys  # noqa: E401
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../tools'))
from advkit import sprites as S  # noqa: E402
POUF_SHADE = S.room_colour('backgrounds/attic.webp', (900, 640, 940, 690))    # the pouf's top, right of her
SHADE_K, SHADE_DARK = 0.18, 0.06
cats = [Image.fromarray(S.shade_to(np.asarray(c), POUF_SHADE, SHADE_K, SHADE_DARK), 'RGBA') for c in cats]
# reading order: open (drawn from another angle: unused), eyes shut, half-shut / open, eyes shut (her rest), ear flick
# with half-shut eyes, tail up. She is napping (every line says so): round 12, eyes shut for 9 of the loop's 10 s,
# with one slow half-blink and an ear flick (frame 5); open eyes are kept for biscuit_peek below
loop_sheet(cats, [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 4, 4, 4, 4], 'biscuit_loaf')
# Dec 28 2026 (the independent panel's designer: "a still loaf ... the near corner is not alive"): she breathes and
# flicks an ear, drawn in code from her own resting frame in its own cell (no new picture): a breath in lifts and
# widens her a few per cent from where she lies (anchored on her bottom centre), and the flick drops her right ear's
# tip for a beat. The half-blink (columns 14-15) stays out of the loaf's sequence (build_adventure.py LOAF_FRAMES).
BREATH = [0, 1, 2, 2, 1, 0, 0, 0, 1, 2, 2, 1, 0, 3, 0, 0, 0, 1, 2, 1]    # per column: rest, half, full breath, ear flick
def loaf_life(path='sprites/biscuit_loaf.png', cw=318):
    sh = Image.open(path); H_ = sh.height
    rest = sh.crop((0, 0, cw, H_))
    def breath(k):
        sx, sy = 1 + 0.006 * k, 1 + 0.016 * k
        big = rest.resize((round(cw * sx), round(H_ * sy)), Image.LANCZOS)
        out = Image.new('RGBA', (cw, H_)); out.alpha_composite(big.crop(((big.width - cw) // 2, big.height - H_,
                                                                          (big.width - cw) // 2 + cw, big.height)))
        return out
    def ear_flick():
        a = np.asarray(rest).astype(float).copy()
        x0, x1, top, base, k = 145, 213, 34, 96, 0.82      # her right ear (our right), its tip pressed toward its base
        ys = np.arange(top, base)
        src = base - (base - ys) / k
        box = a[:, x0:x1].copy(); out = np.zeros_like(box[top:base])
        for i, sy_ in enumerate(src):
            if sy_ < 0: continue
            lo = int(np.floor(sy_)); t = sy_ - lo
            out[i] = box[lo] * (1 - t) + box[min(lo + 1, H_ - 1)] * t
        a[top:base, x0:x1] = out
        return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
    frames = [rest, breath(1), breath(2), ear_flick()]
    for j, kind in enumerate(BREATH):
        if j in (14, 15): continue                                      # the half-blink, kept as drawn
        sh.paste(frames[kind], (j * cw, 0))
    sh.save(path)
loaf_life()
# Biscuit's peek (round 12: it was cut from the trot sheet at a third of the loaf's pixels, soft and a different cat):
# the loaf's own frames, in the same cells (every figure sets the cell size, so the swap lines up pixel for pixel):
# eyes shut, half open, open (she looks at Tilly, held), half, shut. 4 fps, 3 s
loop_sheet(cats, [4, 5, 5, 3, 3, 3, 3, 3, 3, 5, 5, 4], 'biscuit_peek')

# Tilly tugging at the locked chest: drawn facing right, mirrored to face the chest on her left. The three gripping
# frames line up on her hands (their leftmost point, on the lid's edge) and feet; the huff frame keeps her head where
# it was in the first frame. Grip, pull, strain (three times), then a huff.
def head_x(im):
    al = np.asarray(im)[..., 3] > 128; ys, xs = np.where(al); return int(np.median(xs[ys < ys.min() + 60]))
def left_feet(im):
    al = np.asarray(im)[..., 3] > 128; ys, xs = np.where(al); return int(xs.min()), int(ys.max())
figs = [f.transpose(Image.FLIP_LEFT_RIGHT) for f, _ in components('tilly_tug_raw')]
anc = [left_feet(f) for f in figs[:3]]
hand_to_head = head_x(figs[0]) - anc[0][0]
anc.append((head_x(figs[3]) - hand_to_head, left_feet(figs[3])[1]))
sh, W, H = sheet(figs, anc, pad=4)
order = [0, 0, 1, 2, 2, 1, 2, 2, 1, 2, 2, 3, 3, 3, 3, 3, 3, 3]   # 6 s at 3 fps, the length of her line
loop = Image.new('RGBA', (W * len(order), H))
for j, k in enumerate(order): loop.paste(sh.crop((k * W, 0, (k + 1) * W, H)), (j * W, 0))
loop.save('sprites/tilly_tug.png'); print('tilly_tug', len(order), 'steps', W, 'x', H, 'hands at x', 4 + max(a[0] for a in anc))

# Fishing the key out (tilly_fish_raw: lowering the magnet, wiggling, the key on it, holding it up). Drawn facing
# left, toward the crack. The string is thin, so the frames are cut by columns, not connected parts. Lined up on
# her body (the string and magnet swing): its right edge and her knees.
a, al = load('tilly_fish_raw')
fish = []
for x0, x1 in runs(al, gap=20):
    sub = al[:, x0:x1 + 1]; ys = np.where((sub > 0.5).sum(1) > 0)[0]
    fish.append(rgba(a[ys.min():ys.max() + 1, x0:x1 + 1], sub[ys.min():ys.max() + 1]))
def body_anchor(im):
    m = (np.asarray(im)[..., 3] > 128).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))       # drop the string
    k, lab, st, _ = cv2.connectedComponentsWithStats(m)
    i = 1 + int(np.argmax(st[1:, 4])); x, y, w, h, _ = st[i]
    return x + w, y + h                                                       # her right edge, her knees
sh, FW_, FH_ = sheet(fish, [body_anchor(f) for f in fish], pad=4)
# 3 fps, the line's 7 s: lower and wiggle until "CLINK!" (about 4.7 s in), the key on the magnet, then she holds it up
order = [0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 4, 2, 2, 3, 3, 3, 3]   # 4: the turn (below), at the CLINK
# Dec 28 2026 (the independent panel's director and polish lead: "the magnet never goes down the crack"): Gemini's
# wiggle frame (raw 1) swings the string 65 px right, which lands the magnet on the right plank's broken lip, off the
# gap and the key. The wiggle is drawn from frame 0 instead (the magnet hangs straight down over the key glint): the
# magnet slid a few pixels left and right, the string re-ruled from her fingers to it, so it sways in the dark gap.
def sway(cell, dx, hand=(44.5, 198), top=456):
    c = np.asarray(cell).copy()
    string = c[230, 44:46].astype(float).mean(0)                              # the string's own colour
    c[hand[1]:top, 40:50] = 0                                                 # the straight string out
    mag = c[top:, 18:72].copy(); c[top:, 18:72] = 0
    c[top:, 18 + dx:72 + dx] = np.where(mag[..., 3:] > 0, mag, c[top:, 18 + dx:72 + dx])
    out = Image.fromarray(c, 'RGBA'); d = ImageDraw.Draw(out)
    d.line([hand, (hand[0] + dx, top + 2)], fill=tuple(int(v) for v in string[:3]) + (255,), width=2)
    return out
cells = [sh.crop((k * FW_, 0, (k + 1) * FW_, FH_)) for k in range(4)]
SWAYS = [sway(cells[0], -7), sway(cells[0], 7)]
# Dec 28 2026 (the polish lead, round 5): the lifting frame (raw 2) has a second, pale string from the top of her fist
# down across her sleeve, a loose end beside the real one. Painted out with the hand's and sleeve's own colours (the
# pixel four to its right that isn't pale).
def no_loose_string(cell, pts=((36, 77), (47, 120), (66, 168))):
    c = np.asarray(cell).copy()
    lum = lambda px: int(px[0]) * 3 + int(px[1]) * 6 + int(px[2])
    for y in range(pts[0][1], pts[-1][1] + 1):
        x0 = int(round(np.interp(y, [p[1] for p in pts], [p[0] for p in pts])))
        # the hand or sleeve beside it: the first solid, not-dark pixel to its right
        ref = next((c[y, x] for x in range(x0 + 4, x0 + 12) if c[y, x, 3] > 250 and c[y, x, :3].max() > 120), None)
        if ref is None:
            continue
        for x in range(x0 - 3, x0 + 4):
            if c[y, x, 3] > 0 and (c[y, x, :3].min() > 170 or lum(c[y, x]) > lum(ref) + 300):
                c[y, x] = ref
        if y >= pts[1][1]:                                                    # over the sleeve: its grey edges too
            for x in range(x0 - 1, x0 + 2):
                if c[y, x, 3] > 250 and abs(lum(c[y, x]) - lum(ref)) > 250:
                    c[y, x] = ref
    for y in range(pts[-1][1] - 4, pts[-1][1] + 6):                           # its loose tip past the sleeve
        for x in range(pts[-1][0] - 4, pts[-1][0] + 5):
            if not c[y, x - 6, 3]:
                c[y, x, 3] = 0
    return Image.fromarray(c, 'RGBA')
cells[2] = no_loose_string(cells[2])
# The turn (the polish lead, round 5: side-on lowering cut straight to facing us with the key up): one in-between at
# the CLINK, drawn from the two frames she already has: her side-on body still reaching with the yo-yo (raw 0) under
# her face turned to us (raw 2's head, right of its raised hand), the magnet coming up halfway with the key on it.
TURN_LIFT = 40                                    # the magnet hangs this much lower than in the lifting frame
def turn_cell(side, front):
    s_, f_ = np.asarray(side).copy(), np.asarray(front)
    s_[190:, :80] = 0                             # the side-on string and magnet below the yo-yo
    # her turned face and hair: left of the face only what joins it (the left pigtail), never the raised fist or the
    # sleeve, which stand apart from the hair in the lifting frame below its pigtail
    head = f_[:128].copy()
    head[110:, :85] = 0
    lab, _ = ndimage.label(head[..., 3] > 128)
    keep = np.isin(lab, [v for v in np.unique(lab[:, 85:]) if v])
    keep = ndimage.binary_dilation(keep, iterations=2)          # the soft edge pixels round what is kept
    head[~keep] = 0
    s_[:128] = np.where(head[..., 3:] > 0, head, s_[:128])
    out = Image.fromarray(s_, 'RGBA')
    MAG_TOP = 226                                 # the magnet's top in the lifting frame (its string above left out)
    out.alpha_composite(Image.fromarray(f_[MAG_TOP:325, :80].copy(), 'RGBA'), (0, MAG_TOP + TURN_LIFT))
    ImageDraw.Draw(out).line([(45, 198), (28, MAG_TOP + TURN_LIFT + 1)], fill=(122, 78, 48, 255), width=2)
    return out
cells.append(turn_cell(cells[0], cells[2]))       # raw index 4: the turn
loop = Image.new('RGBA', (FW_ * len(order), FH_))
n_sway = 0
for j, k in enumerate(order):
    if k == 1:
        loop.paste(SWAYS[n_sway % 2], (j * FW_, 0)); n_sway += 1
    else:
        loop.paste(cells[k], (j * FW_, 0))
# Dec 28 2026 (the independent panel's round 3: "the line starts at the crack's edge, 35 px below the yo-yo"): the
# string Gemini drew is a pale tan, the planks' own colour, so over the floor it vanished and only showed against the
# dark gap. Every thin run of the string (a run of at most 5 opaque pixels in a row, below her hand, left of her body)
# is drawn in the yo-yo's dark wood with a darker edge either side, so it reads from her fingers down into the crack.
# Done before the key and its twinkle go on, so the star's thin arms are never taken for string.
STRING_CORE, STRING_EDGE = (122, 78, 48, 255), (48, 30, 20, 190)
def dark_string(cell):
    c = np.asarray(cell).copy(); a = c[..., 3] > 40
    out = c.copy()
    for y in range(125, c.shape[0]):
        xs = np.where(a[y, :101])[0]
        if not len(xs):
            continue
        for run in np.split(xs, np.where(np.diff(xs) > 1)[0] + 1):
            if run.max() - run.min() > 4 or run.max() >= 100 or (run.max() + 1 < c.shape[1] and a[y, run.max() + 1]):
                continue                                                      # the yo-yo, the magnet, her arm: not string
            out[y, run] = STRING_CORE
            for x in (run.min() - 1, run.max() + 1):
                if 0 <= x < c.shape[1] and not a[y, x]:
                    out[y, x] = STRING_EDGE
    return Image.fromarray(out, 'RGBA')
for j in range(len(order)):
    loop.paste(dark_string(loop.crop((j * FW_, 0, (j + 1) * FW_, FH_))), (j * FW_, 0))
# The key is small at her size, so it twinkles as it comes up: a four-point star over it from "CLINK!" on (raw frame
# 2: the key on the magnet; raw frame 3: held up by her face), growing and shrinking step by step.
def twinkle(im, cx, cy, r):
    g = Image.new('RGBA', im.size, (0, 0, 0, 0)); px = np.zeros((im.height, im.width, 4), np.float32)
    yy, xx = np.mgrid[0:im.height, 0:im.width]; dx, dy = np.abs(xx - cx), np.abs(yy - cy)
    star = np.clip(1 - (dx * dy) ** 0.5 / (r * 0.16) - np.hypot(dx, dy) / r, 0, 1)   # thin cross arms
    halo = np.clip(1 - np.hypot(dx, dy) / (r * 0.5), 0, 1) ** 1.5 * 0.85
    a = np.clip(star + halo, 0, 1)
    px[..., 0], px[..., 1], px[..., 2], px[..., 3] = 255, 246, 190, a * 255
    g = Image.fromarray(px.astype(np.uint8), 'RGBA'); im.alpha_composite(g)
KEY_AT = {2: (42, 280), 3: (62, 86), 4: (42, 320)}   # the key in each raw frame (4: the turn, TURN_LIFT lower)
# Gemini's key on the magnet is a few dark pixels, lost under the twinkle at her size: the item icon (the star key the
# player is about to get) is stuck to the magnet's poles in the lifting frames, big enough to read (round 6), and the
# twinkle sits on its bow instead of over it.
KEY_ICON = Image.open('items/little_key.png').convert('RGBA')
KEY_ICON = KEY_ICON.crop(KEY_ICON.getbbox()).rotate(-35, resample=Image.BICUBIC, expand=True)
KEY_ICON = KEY_ICON.resize((48, round(48 * KEY_ICON.height / KEY_ICON.width)), Image.LANCZOS)
KEY_ON_MAGNET = (40, 292)                         # the icon's centre, just under the magnet's poles in raw frame 2
for j, k in enumerate(order):
    if k in KEY_AT:
        cell = loop.crop((j * FW_, 0, (j + 1) * FW_, FH_))
        if k in (2, 4):
            ky = KEY_ON_MAGNET[1] + (TURN_LIFT if k == 4 else 0)
            cell.alpha_composite(KEY_ICON, (KEY_ON_MAGNET[0] - KEY_ICON.width // 2, ky - KEY_ICON.height // 2))
            twinkle(cell, KEY_ON_MAGNET[0] - 12, ky - 10, (30, 46, 38)[j % 3])
        else:
            twinkle(cell, *KEY_AT[k], (52, 80, 64)[j % 3])
        loop.paste(cell, (j * FW_, 0))
loop.save('sprites/tilly_fish.png'); print('tilly_fish', len(order), 'steps', FW_, 'x', FH_, 'anchor', body_anchor(fish[0]), fish[0].size)

# Climbing into the armchair (tilly_climb_raw: reaching for the seat, a knee up, kneeling on it, sitting). Drawn facing
# right, toward the chair. The thin chair lines Gemini drew under her hands are removed. Each frame is placed where
# it happens (the floor in front of the chair, then the seat), so the sheet's frames are one big shared box and the
# sprite never moves: CLIMB_AT gives each frame's feet or knees in the raw sheet's own pixels relative to frame 0's
# feet.
a, al = load('tilly_climb_raw')
k, lab, st, _ = cv2.connectedComponentsWithStats((al > 0.5).astype(np.uint8))
climb = []
for i in sorted([i for i in range(1, k) if st[i, 4] > 3000], key=lambda i: st[i, 0]):
    x, y, w, h, _ = st[i]
    m = (lab[y:y + h, x:x + w] == i).astype(np.uint8)
    body = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    body = cv2.dilate(body, np.ones((5, 5), np.uint8)) & m                # thin lines gone, her edges kept
    climb.append(rgba(a[y:y + h, x:x + w], al[y:y + h, x:x + w] * body))
def feet(im):
    al_ = np.asarray(im)[..., 3] > 128; ys, xs = np.where(al_); return int(np.median(xs[ys > ys.max() - 25])), int(ys.max())
# where each frame goes, in the game's 960x540 picture: frame 0's feet in front of the chair (Tilly's walk_to), a
# foot still there as her knee goes up, her knees on the seat, then sitting with her feet where tilly_sit's are
CLIMB_S = 0.274                                    # her size by the chair (131 px standing, like the idle there)
CLIMB_AT = [(736, 448), (742, 448), (790, 368)]
# the last frame (sitting, a hand on the blanket) hands over to tilly_sit, so its head goes exactly where tilly_sit's is
_sit = Image.open('sprites/tilly_sit.png'); _sit = _sit.crop((0, 0, _sit.width // 11, _sit.height))
_hx, _hy = top_anchor(_sit)
SIT_HEAD = (812 + (_hx - _sit.width / 2) * 0.215, 510 * 0.75 - (_sit.height - _hy) * 0.215)   # tilly_sit at (812, 510), scale 0.215
def place(frames, anchors, targets, s, out, tween=None):
    tl = [(tx / s - ax, ty / s - ay) for (ax, ay), (tx, ty) in zip(anchors, targets)]
    if tween is not None:
        # Dec 28 2026 (the independent panel's round 9 polish lead: from the knee up on the floor to the knees on the
        # seat she jumped most of a body in one frame): two in-betweens from her own pixels, the frame before the jump
        # carried a third of the way toward the next and the frame after it held back a third, so she is seen to
        # scramble up (or down) instead of popping
        i = tween
        (x0_, y0_), (x1_, y1_) = tl[i], tl[i + 1]
        d = ((x1_ - x0_) / 3, (y1_ - y0_) / 3)
        frames = frames[:i + 1] + [frames[i], frames[i + 1]] + frames[i + 1:]
        tl = tl[:i + 1] + [(x0_ + d[0], y0_ + d[1]), (x1_ - d[0], y1_ - d[1])] + tl[i + 1:]
    x0 = min(x for x, _ in tl); y0 = min(y for _, y in tl)
    x1 = max(x + f.width for (x, _), f in zip(tl, frames)); y1 = max(y + f.height for (_, y), f in zip(tl, frames))
    W, H = int(np.ceil(x1 - x0)) + 2, int(np.ceil(y1 - y0)) + 2
    sh = Image.new('RGBA', (W * len(frames), H))
    for i, ((x, y), f) in enumerate(zip(tl, frames)): sh.paste(f, (i * W + round(x - x0), round(y - y0)), f)
    sh.save(f'sprites/{out}.png')
    pos = ((x0 + W / 2) * s, (y0 + H) * s / 0.75)  # the sprite's bottom centre in adventure coordinates (960x720)
    print(out, len(frames), 'frames', W, 'x', H, 'scale', s, 'position', round(pos[0], 1), round(pos[1], 1))
    return sh, W, H
anc = [feet(f) for f in climb[:3]] + [top_anchor(climb[3])]
tgt = CLIMB_AT + [SIT_HEAD]
place(climb, anc, tgt, CLIMB_S, 'tilly_climb', tween=1)          # 6 frames: the knee up, two in-betweens, the seat
# ...and back down: the same frames the other way, from sitting to her feet on the floor
place(climb[::-1], anc[::-1], tgt[::-1], CLIMB_S, 'tilly_climb_down', tween=1)

# The ride's and the chair's talking frames as mouth-only patches (sprite.talk_overlay): the full talk sheets (written
# to sprites/source/ above) are cut down to the mouth around each frame, and the spec (patch size, one anchor per
# column) goes to scripts/talk_overlays.json, which build_adventure.py reads.
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import sprites as S
specs = {}
# The chair's talk frames repaint her nose a little slimmer above each mouth: keep_nose keeps the sitting frame's nose
# (13 rows) so only the mouth moves (the mouth audit, Dec 29 2026); the ride's small face changes only at the mouth.
for name, fw, fh, cols, nose in (('tilly_sit', 366, 592, 11, 13), ('tilly_ride', 467, 415, 12, 0)):
    _, spec = S.talk_overlay(f'sprites/{name}.png', f'sprites/source/{name}_talk.png', fw, fh, cols, 4, keep_nose=nose,
                             out=f'sprites/{name}_mouth.png')
    specs[name] = spec
    print(f'sprites/{name}_mouth.png', spec['frame_width'], 'x', spec['frame_height'], spec['columns'], 'columns')
json.dump(specs, open('scripts/talk_overlays.json', 'w'), indent=1)


# Dec 28 2026 (the independent panel's player: "both secrets hide behind repeats"): the very old raisins her Look at the
# emptied crack names are drawn there, so the Hand that finds the secret is invited by what the player sees. Three
# wrinkled raisins, drawn in code at 4x and brought down (smooth edges like the painting's), in a raisin's plum-brown
# with a warm rim of the lantern's light so they read on the crack's dark; no new picture.
def raisins():
    # Dec 28 2026 (the independent panel's round 6: three round red specks apart in the crack's dark "read as a
    # creature's eyes watching"): a little clump of three touching each other, one heaped on two, lumpy (each outline
    # a wobbly polygon, never an ellipse), in a dried raisin's dull brown with wrinkle creases and a warm ridge, no white
    # speck, sitting on the pale splinter at the crack's right lip (build_adventure.py places them) with a soft contact
    # shadow under them, so they read as dried fruit left on a ledge
    import math, random
    rnd = random.Random(7)
    K = 6; W_, H_ = 30, 18
    im = Image.new('RGBA', (W_ * K, H_ * K), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([3 * K, 12.6 * K, 27 * K, 17.4 * K], fill=(20, 10, 12, 110))      # contact shadow
    im.alpha_composite(sh)
    def lump(cx, cy, rx, ry, rot, base, dark, ridge):
        pts = []
        for k in range(14):
            t = 2 * math.pi * k / 14
            w = 1 + rnd.uniform(-0.16, 0.12)
            x, y = rx * w * math.cos(t), ry * w * math.sin(t)
            c, s_ = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            pts.append(((cx + x * c - y * s_) * K, (cy + x * s_ + y * c) * K))
        blob = Image.new('RGBA', im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(blob)
        bd.polygon(pts, fill=base, outline=(26, 14, 12, 255), width=K)
        for k_ in (-0.45, 0.05, 0.5):                                                  # wrinkles: crease + ridge
            x = cx + k_ * rx
            bd.line([(x * K, (cy - ry * 0.6) * K), ((x + 1.1) * K, (cy + ry * 0.55) * K)], fill=dark, width=K)
            bd.line([((x + 0.8) * K, (cy - ry * 0.5) * K), ((x + 1.7) * K, (cy + ry * 0.35) * K)],
                    fill=ridge, width=K // 2 + 1)
        im.alpha_composite(blob)
    BASE, DARK, RIDGE = (82, 48, 36, 255), (44, 24, 20, 255), (112, 72, 52, 255)
    lump(10.0, 12.2, 5.6, 3.6, -8, BASE, DARK, RIDGE)            # the two below
    lump(19.5, 12.6, 5.2, 3.4, 10, (74, 42, 32, 255), DARK, RIDGE)
    lump(14.6, 8.2, 5.0, 3.3, -4, (92, 56, 40, 255), DARK, (126, 84, 58, 255))   # the one heaped on them, nearer the light
    im.resize((W_, H_), Image.LANCZOS).save('sprites/old_raisins.png'); print('old_raisins', W_, 'x', H_)
raisins()
