"""Tilly's sprites from the owner's Gemini sheets in sprites/raw/ (pure-blue backgrounds):
  tilly_idle.png   4 standing frames, facing the camera (feet on one line)
  tilly_walk.png   5 walking frames facing right (raw frame 2 dropped: a stray bun of hair)
  biscuit_loaf.png Biscuit lying in a loaf on the pouf: 7 Gemini frames (open, eyes shut, half-shut, a look, an ear
                   flick, tail up), sizes matched, baked into a slow loop
  tilly_tug.png    Tilly tugging at the locked chest (4 frames, mirrored to face it), a 12-step loop
  tilly_sit_talk.png the sitting frames with her talking mouths (4 rows)
  tilly_sit.png    Tilly sitting sideways on the blanket over Grandpa's armchair, feet dangling and swinging, eyes closing (an 11-step loop)
  tilly_talk.png   her standing frame with four mouths (closed, oo, oh, ah): each talking frame's mouth is blended onto
                   idle frame 0 after lining the faces up, so only the mouth moves while she speaks
  tilly_ride.png   Tilly riding Pepper (tilly_ride_talk_raw: four horses, four mouths): a clean horse pieced from the
                   sheet, rocked by turning it: a 12-step loop; tilly_ride_talk.png has the same columns with 4 rows
                   (closed, oo, oh, ah) so her mouth follows the voice (sprite.talk)
  tilly_fish.png   kneeling by the crack, lowering the magnet, wiggling, the key on it, holding it up (21 steps)
  tilly_climb.png  climbing into the armchair (reach, knee up, kneeling, sitting), each frame drawn where it happens
                   in one shared box; tilly_climb_down.png the same frames the other way
Run from the scenario folder: python3 scripts/build_sprites.py (needs Pillow, NumPy)."""
import numpy as np
from PIL import Image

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

for name, out, keep in [('tilly_idle_raw', 'tilly_idle', None), ('tilly_walk_raw', 'tilly_walk', [0, 2, 3, 4, 5])]:
    fr, anc = figure_frames(name, keep)
    im, W, H = sheet(fr, anc)
    if out == 'tilly_idle':   # a slow loop: mostly still, then up on her toes, a lean, a head tilt
        order = [0, 0, 0, 0, 1, 0, 0, 0, 2, 2, 0, 0, 0, 3, 3, 0]
        loop = Image.new('RGBA', (W * len(order), H), (0, 0, 0, 0))
        for i, k in enumerate(order): loop.paste(im.crop((k * W, 0, (k + 1) * W, H)), (i * W, 0))
        im = loop
    im.save(f'sprites/{out}.png'); print(out, im.width // W, 'frames', W, 'x', H)

# Talking frames: the mouths from the talk sheet, blended onto idle frame 0
import cv2
idle = np.asarray(Image.open('sprites/tilly_idle.png'))[:, :307].astype(float)
fr, anc = figure_frames('tilly_talk_raw')
gi = cv2.cvtColor(idle[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
# face template from the idle frame: eyes and nose (no mouth)
MX, MY = 150, 150
res = []
for k, f in enumerate(fr):
    A = np.asarray(f).astype(float)
    best = None
    for s in np.linspace(0.8, 1.25, 46):
        Ar = cv2.resize(A, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(Ar[..., :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
        tpl = gi[MY-75:MY-15, MX-60:MX+60]
        if g.shape[0] < tpl.shape[0] or g.shape[1] < tpl.shape[1]: continue
        m = cv2.matchTemplate(g[:int(g.shape[0]*0.45)], tpl, cv2.TM_CCOEFF_NORMED)
        _, v, _, loc = cv2.minMaxLoc(m)
        if best is None or v > best[0]: best = (v, s, loc)
    res.append((best, Ar))
out = []
H, W = idle.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]
for k, f in enumerate(fr):
    (v, s, loc), _ = res[k]
    A = cv2.resize(np.asarray(f).astype(float), None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    dx, dy = (MX-60) - loc[0], (MY-75) - loc[1]
    canvas = np.zeros_like(idle)
    h, w = A.shape[:2]
    x0, y0 = max(0, dx), max(0, dy); x1, y1 = min(W, dx+w), min(H, dy+h)
    canvas[y0:y1, x0:x1] = A[y0-dy:y1-dy, x0-dx:x1-dx]
    d = ((xx-(MX+2))/42)**2 + ((yy-(MY+3))/24)**2
    m = np.clip((1.0 - d) / 0.35, 0, 1)[..., None]
    o = idle.copy(); o[..., :3] = canvas[..., :3]*m + idle[..., :3]*(1-m)
    out.append(o)
order = [None, 3, 1, 2]      # closed (the idle frame itself), oo, oh, ah: columns by how open the mouth is
talk_sheet = np.concatenate([idle if k is None else out[k] for k in order], 1)
Image.fromarray(talk_sheet.clip(0, 255).astype(np.uint8), 'RGBA').save('sprites/tilly_talk.png'); print('tilly_talk 4 frames')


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

# Riding Pepper and talking (tilly_ride_talk_raw: four horses, Tilly's mouth closed-smile, ah, oh, oo).
# The horses overlap at the rockers, so the base is horse 0 with its rear rocker tail taken from horse 3 (the only
# clean one there), lined up on the horse's body. Each mouth is blended onto that base after lining the faces up,
# so only the mouth changes. The rocking is the base turned about the rocker's contact point. Drawn facing left,
# like the painted Pepper; sized to the old ride (horse 318 px wide at scale 0.6).
a, al = load('tilly_ride_talk_raw')
A = np.dstack([a, al * 255])
A = np.pad(A, ((0, 0), (0, 420), (0, 0)))           # room past the right edge for horse 3
H0, W0 = A.shape[:2]
def crop(x0, x1): return A[:, x0:x1].copy()
X0 = 0; HW = 400                                   # horse 0 spans x 4..~395
g = cv2.cvtColor(a.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
def offset_of(tpl_box, search_x0, search_x1):
    x0, y0, x1, y1 = tpl_box
    m = cv2.matchTemplate(g[:, search_x0:search_x1], g[y0:y1, x0:x1], cv2.TM_CCOEFF_NORMED)
    _, v, _, loc = cv2.minMaxLoc(m)
    return loc[0] + search_x0 - x0, loc[1] - y0, v
# horse body (neck, saddle) of horse 0 → where it is in horse 3
dx3, dy3, v3 = offset_of((60, 250, 300, 420), 950, W0)
base = crop(0, HW)
h3 = np.zeros_like(base)
sx0 = dx3; sl = A[:, sx0:sx0 + HW]
h3[:, :sl.shape[1]] = np.roll(sl, -dy3, 0)[:, :HW] if dy3 else sl
SEAM_X, SEAM_Y = 292, 455
base[SEAM_Y:, SEAM_X:] = h3[SEAM_Y:, SEAM_X:]
# keep only the horse itself (the next horse's head pokes into the crop) and drop leftover blue between the rockers
k_, lab_, st_, _ = cv2.connectedComponentsWithStats((base[..., 3] > 128).astype(np.uint8))
keep_ = (lab_ == 1 + int(np.argmax(st_[1:, 4])))
keep_ = cv2.dilate(keep_.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
bluish_ = (base[..., 2] > np.maximum(base[..., 0], base[..., 1]) + 60); bluish_[:500] = False   # only screen blue, only by the rockers
base[..., 3] *= keep_ & ~bluish_
print('ride base: horse 3 offset', dx3, dy3, 'match', round(v3, 2))
# the faces: eyes and nose of horse 0's Tilly (mouth below them) → each other horse
FACE = (205, 120, 290, 178)                         # eyes + nose box in horse 0
MOUTH = (247, 190)                                  # mouth centre in horse 0
variants = [base]
for k in (3, 2, 1):                                 # oo, oh, ah (closed is the base itself)
    dxk, dyk, vk = offset_of(FACE, 330 * k - 60, 330 * k + 420)
    src = A[:, dxk:dxk + HW]
    src = np.roll(src, -dyk, 0)
    yy, xx = np.mgrid[0:H0, 0:HW]
    d = ((xx - MOUTH[0]) / 30) ** 2 + ((yy - MOUTH[1]) / 22) ** 2
    msk = np.clip((1 - d) / 0.35, 0, 1)[..., None]
    v = base.copy(); v[..., :3] = src[..., :3] * msk + base[..., :3] * (1 - msk)
    variants.append(v); print('  mouth', k, 'offset', dxk, dyk, 'match', round(vk, 2))
# trim to the base's box, mirror, size
al0 = base[..., 3] > 128; ys, xs = np.where(al0)
box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
s_ = 318 / (box[2] - box[0])
ims = [Image.fromarray(v.clip(0, 255).astype(np.uint8), 'RGBA').crop(box) for v in variants]   # already faces left, like the painted Pepper
ims = [im.resize((round(im.width * s_), round(im.height * s_)), Image.LANCZOS) for im in ims]
# rocking: turned about the rockers' bottom centre
P = 40
def turned(im, deg):
    big = Image.new('RGBA', (im.width + 2 * P, im.height + 2 * P)); big.paste(im, (P, P))
    return big.rotate(deg, resample=Image.BICUBIC, center=(P + im.width / 2, P + im.height))
poses = [[turned(im, 0), turned(im, 7), turned(im, -9)] for im in ims]   # level, back, forward
bb = None
for row in poses:
    for f in row:
        b = f.getbbox(); bb = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
FW, FH = bb[2] - bb[0] + 8, bb[3] - bb[1] + 4
order = [0, 1, 1, 0, 2, 2, 0, 1, 1, 0, 2, 2]
rows = []
for row in poses:
    r = Image.new('RGBA', (FW * len(order), FH))
    for j, k in enumerate(order): r.paste(row[k].crop((bb[0] - 4, bb[1] - 2, bb[0] - 4 + FW, bb[1] - 2 + FH)), (j * FW, 0))
    rows.append(r)
rows[0].save('sprites/tilly_ride.png')
talk = Image.new('RGBA', (FW * len(order), FH * 4))
for i, r in enumerate(rows): talk.paste(r, (0, i * FH))
talk.save('sprites/tilly_ride_talk.png')
print('tilly_ride', len(order), 'steps', FW, 'x', FH, '+ tilly_ride_talk (4 rows)')

# Tilly in the armchair, sitting turned a little to the side (the second sheet; the first sat square-on and looked
# pasted onto the chair): legs together, two swings, eyes closed
figs = [f for f, _ in components('tilly_sit_raw_b')]
loop_sheet(figs, [0, 0, 0, 1, 2, 1, 2, 0, 0, 3, 3], 'tilly_sit', anchor=top_anchor)   # her head stays put; only the legs swing

# ...and talking while she sits: the standing face's four mouths (out[k], lined up on idle frame 0 above) placed on
# her sitting face. The sitting frames are lined up on her head, so one placement fits every column.
# tilly_sit_talk.png: the same 11 columns, 4 rows (closed, oo, oh, ah); see sprite.talk.
sit = np.asarray(Image.open('sprites/tilly_sit.png')).astype(float)
SW = sit.shape[1] // 11; SH = sit.shape[0]
g0 = cv2.cvtColor(sit[:, :SW, :3].astype(np.uint8), cv2.COLOR_RGB2GRAY)
best = None
for s in np.linspace(0.75, 1.3, 56):                  # where her standing face sits on the sitting face
    I = cv2.resize(gi, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    tpl = I[int((MY - 75) * s):int((MY - 15) * s), int((MX - 60) * s):int((MX + 60) * s)]
    m = cv2.matchTemplate(g0[:int(SH * 0.45)], tpl, cv2.TM_CCOEFF_NORMED)
    _, v, _, loc = cv2.minMaxLoc(m)
    if best is None or v > best[0]: best = (v, s, loc)
v, s3, loc3 = best
dx = loc3[0] - int((MX - 60) * s3); dy = loc3[1] - int((MY - 75) * s3)
mx, my = MX * s3 + dx, MY * s3 + dy
yy2, xx2 = np.mgrid[0:SH, 0:SW]
d = ((xx2 - (mx + 2 * s3)) / (42 * s3)) ** 2 + ((yy2 - (my + 3 * s3)) / (24 * s3)) ** 2
mask = np.clip((1.0 - d) / 0.35, 0, 1)[..., None]
rows_out = [sit]
for k in (3, 1, 2):                                    # oo, oh, ah
    Mk = cv2.resize(out[k], None, fx=s3, fy=s3, interpolation=cv2.INTER_AREA)
    canvas = np.zeros((SH, SW, 4))
    h, w = Mk.shape[:2]
    x0, y0 = max(0, dx), max(0, dy); x1, y1 = min(SW, dx + w), min(SH, dy + h)
    canvas[y0:y1, x0:x1] = Mk[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
    row = sit.copy()
    for c in range(11):
        cell = row[:, c * SW:(c + 1) * SW]
        cell[..., :3] = canvas[..., :3] * mask + cell[..., :3] * (1 - mask)
    rows_out.append(row)
Image.fromarray(np.concatenate(rows_out, 0).clip(0, 255).astype(np.uint8), 'RGBA').save('sprites/tilly_sit_talk.png')
print('tilly_sit_talk 11 x 4, face match', round(v, 2), 'scale', round(s3, 3))

# Biscuit lying on the pouf: sizes matched by area (the first frame came out larger)
figs = components('biscuit_loaf_raw')
ref_area = np.median([a for _, a in figs])
cats = []
for f, area in figs:
    s = (ref_area / area) ** 0.5
    cats.append(f if abs(s - 1) < 0.03 else f.resize((round(f.width * s), round(f.height * s)), Image.LANCZOS))
# reading order: open (drawn from another angle: unused), eyes shut, half-shut / open (her rest), eyes shut, ear flick, tail up
loop_sheet(cats, [3, 3, 3, 3, 4, 4, 4, 3, 3, 2, 2, 3, 3, 5, 3, 3, 6, 6, 3, 3], 'biscuit_loaf')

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
order = [0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 2, 2, 2, 3, 3, 3, 3]
loop = Image.new('RGBA', (FW_ * len(order), FH_))
for j, k in enumerate(order): loop.paste(sh.crop((k * FW_, 0, (k + 1) * FW_, FH_)), (j * FW_, 0))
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
CLIMB_AT = [(736, 448), (742, 448), (790, 368), (812, 380)]
def place(frames, anchors, targets, s, out):
    tl = [(tx / s - ax, ty / s - ay) for (ax, ay), (tx, ty) in zip(anchors, targets)]
    x0 = min(x for x, _ in tl); y0 = min(y for _, y in tl)
    x1 = max(x + f.width for (x, _), f in zip(tl, frames)); y1 = max(y + f.height for (_, y), f in zip(tl, frames))
    W, H = int(np.ceil(x1 - x0)) + 2, int(np.ceil(y1 - y0)) + 2
    sh = Image.new('RGBA', (W * len(frames), H))
    for i, ((x, y), f) in enumerate(zip(tl, frames)): sh.paste(f, (i * W + round(x - x0), round(y - y0)), f)
    sh.save(f'sprites/{out}.png')
    pos = ((x0 + W / 2) * s, (y0 + H) * s / 0.75)  # the sprite's bottom centre in scenario coordinates (960x720)
    print(out, len(frames), 'frames', W, 'x', H, 'scale', s, 'position', round(pos[0], 1), round(pos[1], 1))
    return sh, W, H
place(climb, [feet(f) for f in climb], CLIMB_AT, CLIMB_S, 'tilly_climb')
# ...and back down: the same frames the other way, from sitting to her feet on the floor
place(climb[::-1], [feet(f) for f in climb[::-1]], CLIMB_AT[::-1], CLIMB_S, 'tilly_climb_down')
