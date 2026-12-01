"""Tilly's sprites from the owner's Gemini sheets in sprites/raw/ (pure-blue backgrounds):
  tilly_idle.png   4 standing frames, facing the camera (feet on one line)
  tilly_walk.png   5 walking frames facing right (raw frame 2 dropped: a stray bun of hair)
  biscuit_peek.png the cat's head cut out along her painted cushion, so she rests her chin on the room's pouf;
                   frames baked into a slow 14-step loop (mostly still, an ear flick, a blink, a glance)
  tilly_talk.png   her standing frame with four mouths (closed, oo, oh, ah): each talking frame's mouth is blended onto
                   idle frame 0 after lining the faces up, so only the mouth moves while she speaks
  tilly_ride.png   Tilly riding Pepper: four frames (mirrored to face left like the painted horse, sizes matched),
                   plus a tipped-forward frame, baked into a 12-step rocking loop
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

# Biscuit: keep the head above a curve through where her cheeks meet the cushion and just under her nose.
# In the room she peeks over the far edge of the pouf: pouf_rim_front.png (the painted pouf below its rim, cut from
# the background) is drawn in front of her, so the painted outline crosses in front of her chin.
a, al = load('biscuit_raw'); heads = []; anc = []
for (x0, x1) in runs(al):
    A = a[:, x0:x1 + 1]; AL = al[:, x0:x1 + 1].copy()
    r, g, b = A[..., 0], A[..., 1], A[..., 2]
    pink = (r > 190) & (g < 175) & (b > 140) & (b < 215)
    ny, nx = np.where(pink[300:420]); ny = ny + 300
    nose_x, nose_bot = int(np.median(nx)), int(ny.max())
    row = np.where(AL[338] > 0.5)[0]
    # the cushion spans the whole panel at 350+, so take the head's width a little higher up
    xl, xr = row.min(), row.max()
    if xr - xl > 0.9 * AL.shape[1]:
        row = np.where(AL[330] > 0.5)[0]; xl, xr = row.min(), row.max()
    side_y = 362     # where the fur meets the generated cushion at the sides of her head
    xs = np.arange(AL.shape[1])
    # parabola through (xl, side_y), (nose_x, nose_bot + 5), (xr, side_y)
    c = np.polyfit([xl, nose_x, xr], [side_y, nose_bot, side_y], 2)
    cut = np.polyval(c, xs)
    cut = np.where((xs < xl) | (xs > xr), side_y - 30, cut)   # nothing outside the head (stray whiskers)
    yy = np.arange(AL.shape[0])[:, None]
    AL *= np.clip((cut[None, :] - yy) / 2.5, 0, 1)        # soft 2-3 px edge along the cut
    ys = np.where((AL > 0.5).sum(1) > 0)[0]; y0, y1 = ys.min(), ys.max()
    xsx = np.where((AL > 0.5).sum(0) > 0)[0]; xa, xb = xsx.min(), xsx.max()
    heads.append(rgba(A[y0:y1 + 1, xa:xb + 1], AL[y0:y1 + 1, xa:xb + 1]))
    anc.append((nose_x - xa, nose_bot - y0))          # line up on the chin
fr, W, H = None, None, None
im, W, H = sheet(heads, anc, pad=2)
order = [0, 0, 0, 0, 1, 0, 0, 0, 2, 0, 0, 3, 3, 0]
loop = Image.new('RGBA', (W * len(order), H), (0, 0, 0, 0))
for i, k in enumerate(order): loop.paste(im.crop((k * W, 0, (k + 1) * W, H)), (i * W, 0))
loop.save('sprites/biscuit_peek.png'); print('biscuit_peek', len(order), 'steps', W, 'x', H)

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

# Riding Pepper
a, A = load('tilly_ride_raw')
n, lab, st, cen = cv2.connectedComponentsWithStats((A > 0.5).astype(np.uint8))
comps = sorted(sorted(range(1, n), key=lambda i: -st[i, 4])[:4], key=lambda i: st[i, 0])
ref = st[comps[1], 4]
frames = []
for k, i in enumerate(comps):
    x, y, w, h, area = st[i]
    m = (lab[y:y+h, x:x+w] == i)
    al = A[y:y+h, x:x+w] * m
    im = rgba(a[y:y+h, x:x+w], al)
    s = (ref / area) ** 0.5
    if abs(s - 1) > 0.02: im = im.resize((round(w*s), round(h*s)), Image.LANCZOS)
    if k != 2: im = im.transpose(Image.FLIP_LEFT_RIGHT)   # Pepper faces left in the painting
    frames.append(im)
# a nose-down frame: the level frame tipped forward about its rocker
lv = frames[1]; pad = 40
big = Image.new('RGBA', (lv.width + 2*pad, lv.height + 2*pad)); big.paste(lv, (pad, pad))
down = big.rotate(-9, resample=Image.BICUBIC, center=(pad + lv.width/2, pad + lv.height))
down = down.crop(down.getbbox()); frames.append(down)
def anchor(im):
    al = np.asarray(im)[..., 3] > 128; ys, xs = np.where(al)
    bot = ys.max(); low = xs[ys > bot - 25]
    return int(np.median(np.where(al)[1])), bot
anc = [anchor(f) for f in frames]
sh, W, H = sheet(frames, anc, pad=4)
# loop: level, back, level, forward ... (0 level,1 back,2 level(alt),3 back(alt),4 forward)
srcs = {'level': 1, 'back': 0, 'level2': 3, 'back2': 2, 'fwd': 4}
order = [1, 0, 0, 1, 4, 4, 3, 2, 2, 3, 4, 4]
loop = Image.new('RGBA', (W * len(order), H))
for j, k in enumerate(order): loop.paste(sh.crop((k*W, 0, (k+1)*W, H)), (j*W, 0))
loop.save('sprites/tilly_ride.png'); print('tilly_ride', len(order), W, H)

# The pouf in front of Biscuit: background pixels below the pouf's painted rim line, around where she sits
bgp = np.asarray(Image.open('backgrounds/attic.webp').convert('RGBA')).copy()
lum = bgp[..., :3].astype(float).mean(2)
X0, X1, YTOP, YBOT = 1170, 1300, 570, 650
xs = np.arange(X0, X1)
rim = np.array([606 + np.argmax(lum[606:640, x] > 118) - 1.5 for x in xs], float)   # the dark outline just above the bright pouf top
k = np.polyfit(xs, rim, 1); rim = np.polyval(k, xs)          # the rim is a gentle slope here: fit a line
yy = np.arange(YTOP, YBOT)[:, None]
alpha = np.clip((yy - (rim[None, :] - 2.5)) / 1.5, 0, 1)      # from just above the dark outline downwards
alpha *= np.clip(np.minimum(xs - X0, X1 - 1 - xs) / 8, 0, 1)[None, :]   # fade out at the strip's ends
occ = bgp[YTOP:YBOT, X0:X1].copy(); occ[..., 3] = (alpha * 255).astype(np.uint8)
Image.fromarray(occ, 'RGBA').save('sprites/pouf_rim_front.png')
print('pouf_rim_front', X1 - X0, 'x', YBOT - YTOP, 'rim at x=1230:', round(float(np.polyval(k, 1230)), 1), 'slope', round(float(k[0]), 3))
