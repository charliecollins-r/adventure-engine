"""Draw the rigged grappling line that spans the Stasis Hold gap, as VGA pixel art.

The strap is drawn one screen pixel at a time (960x540 viewport pixels), then blown up 2x with nearest-neighbour,
so at sprite scale 0.5 every strap pixel lands on one screen pixel: a dark outline, a two-tone twist that slants
every 6 px, a lighter highlight along the top, and a knot at both ends (around the torn railing stump, with two
loose tails, and through the hook's eyelet). Its colours are tinted toward the room's green backlight.

Screen-space anchors (960x540 viewport) were measured on the painted background:
A = near torn railing stump (tie-off), B = broken railing stub on the cataloguer platform (the hook cups it).
Usage (from scenarios/the-harvest):
  python3 scripts/draw_rigged_line.py sprites/source/carcass_hook.png sprites/grappling_line_rigged.png \
      backgrounds/act1_stasis_hold.webp /tmp/preview.png

Also writes the sheets that sag under him while he climbs (sprites/grappling_line_bounce.png and _back.png):
FRAMES frames played once over the crossing (frame_rate = FRAMES / CROSS_SECONDS). Each frame's low point sits
under his hands at that moment: the scenario's traverse route (CROSS_PATH, the same points as the traverse
effect on gap_grappling_line) is walked at constant speed, as the player does, and the dip follows his x.
"""
import math
import sys
from PIL import Image, ImageDraw

SS = 2  # sprite pixels per screen pixel
box = (536, 316, 792, 444)
A = (553, 413)               # near torn railing stump (tie-off point)
B = (761, 343)
W, H = (box[2] - box[0]) * SS, (box[3] - box[1]) * SS
w1, h1 = W // SS, H // SS    # the 1x (screen pixel) canvas

# The traverse effect's route (960x720 JSON) and length: keep in step with gap_grappling_line in scenario.json.
CROSS_PATH = [[500, 525], [553, 532], [565, 555], [590, 552], [616, 547], [641, 541], [667, 533], [692, 523],
              [718, 511], [743, 498], [761, 436]]
CROSS_SECONDS = 4.2
FRAMES, DIP = 16, 22         # DIP in screen pixels

# Palette: leather strap, tinted 18% toward the Stasis Hold's green backlight.
GREEN = (60, 170, 120)
def tint(c, k=0.18): return tuple(round(c[i] * (1 - k) + GREEN[i] * k) for i in range(3)) + (255,)
OUTLINE = tint((22, 14, 10), 0.10)
DARK, MID, LIGHT, HIGH = tint((92, 40, 28)), tint((134, 62, 42)), tint((172, 100, 66)), tint((214, 160, 112))


def bez(p0, c, p1, n=60):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in [i / n for i in range(n + 1)]]


def L(p):  # screen point -> 1x canvas point
    return (p[0] - box[0], p[1] - box[1])


hook = Image.open(sys.argv[1]).convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM)
hh = 30 * SS; hw = round(hook.width * hh / hook.height)
hook = hook.resize((hw, hh), Image.LANCZOS)
apex = (round(hw * 0.62), round(hh * 0.12))          # inner top of the inverted J
hx, hy = L(B)[0] * SS - apex[0], L(B)[1] * SS - apex[1] - 2 * SS
eye = ((hx + round(hw * 0.24)) / SS, (hy + round(hh * 0.90)) / SS)   # eyelet (1x), near side, bottom
a = L(A)
ctrl = ((a[0] + eye[0]) / 2, (a[1] + eye[1]) / 2 + 20)


def strap(px, pts):
    """Draw a 2-px strap with a 1-px outline along pts (1x canvas) into the pixel dict px."""
    dense, s, out = [], 0.0, []
    for i in range(len(pts) - 1):           # resample to ~0.25 px steps with arc length
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) * 4))
        for j in range(n):
            t = j / n; dense.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    dense.append(pts[-1])
    for i, (x, y) in enumerate(dense):
        if i: s += math.hypot(x - dense[i - 1][0], y - dense[i - 1][1])
        j0, j1 = max(0, i - 2), min(len(dense) - 1, i + 2)
        tx, ty = dense[j1][0] - dense[j0][0], dense[j1][1] - dense[j0][1]
        m = math.hypot(tx, ty) or 1
        nx, ny = -ty / m, tx / m
        if ny < 0: nx, ny = -nx, -ny            # normal points down the screen
        out.append((x, y, nx, ny, s))
    for o in (-2, 1):                           # outline rows above and below
        for x, y, nx, ny, _ in out:
            px.setdefault((round(x + nx * o), round(y + ny * o)), OUTLINE)
    for o in (-1, 0):                           # the strap: top row lit, bottom row in shade, twisting every 6 px
        for x, y, nx, ny, s in out:
            band = int((s - o * 2) // 6) % 2      # band 0 faces the light, band 1 is the strap's twisted underside
            c = (HIGH if not band else MID) if o == -1 else (LIGHT if not band else DARK)
            px[(round(x + nx * o), round(y + ny * o))] = c


def knot(px, c, tails=False):
    """A knot: a 4x4 lump with an outline (and two short loose tails hanging from it)."""
    cx, cy = round(c[0]), round(c[1])
    for dx in range(-2, 4):
        for dy in range(-2, 4):
            if dx in (-2, 3) and dy in (-2, 3): continue
            px[(cx + dx, cy + dy)] = OUTLINE
    shade = [[HIGH, LIGHT, LIGHT, MID], [LIGHT, MID, MID, DARK], [LIGHT, MID, DARK, DARK], [MID, DARK, DARK, DARK]]
    for dy in range(4):
        for dx in range(4):
            px[(cx - 1 + dx, cy - 1 + dy)] = shade[dy][dx]
    if tails:                                   # two loose ends, 1 px wide, splaying as they hang
        for k, (x0, step) in enumerate([(cx - 1, -1), (cx + 2, 1)]):
            for i in range(6):
                x, y = x0 + step * (i // 3), cy + 3 + i
                px.setdefault((x + step, y), OUTLINE)
                px[(x, y)] = MID if i % 2 else LIGHT
            px.setdefault((x0 + step * (5 // 3), cy + 9), OUTLINE)


def render(pts):
    """One frame: strap and knots at 1x, blown up 2x (nearest), the hook on top, then the eyelet knot."""
    px = {}
    strap(px, pts)
    knot(px, a, tails=True)
    small = Image.new('RGBA', (w1, h1), (0, 0, 0, 0))
    for (x, y), c in px.items():
        if 0 <= x < w1 and 0 <= y < h1: small.putpixel((x, y), c)
    big = small.resize((W, H), Image.NEAREST)
    big.alpha_composite(hook, (hx, hy))
    top = {}
    knot(top, eye)
    over = Image.new('RGBA', (w1, h1), (0, 0, 0, 0))
    for (x, y), c in top.items():
        if 0 <= x < w1 and 0 <= y < h1: over.putpixel((x, y), c)
    big.alpha_composite(over.resize((W, H), Image.NEAREST))
    return big


im = render(bez(a, ctrl, eye, 120))
im.save(sys.argv[2])
print('size', im.size, 'anchor screen', ((box[0] + box[2]) / 2, box[3]), 'json', ((box[0] + box[2]) / 2, round(box[3] / 0.75)))
bg = Image.open(sys.argv[3]).convert('RGBA').resize((960, 540))
small = im.resize((w1, h1), Image.NEAREST)
bg.alpha_composite(small, (box[0], box[1]))
bg.crop((500, 290, 820, 470)).resize((960, 540), Image.NEAREST).save(sys.argv[4])

# ── The line under load: sprites/grappling_line_bounce.png ─────────────────────────────────
base = bez(a, ctrl, eye, n=400)


def at_fraction(path, f):
    """His hands' point (screen px) a fraction f of the way along the route, walked at constant speed.
    The player measures the route in 960x720 JSON units, so the fraction is taken there."""
    pts = [(x, y) for x, y in path]
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    goal = f * sum(segs)
    for i, sl in enumerate(segs):
        if goal <= sl or i == len(segs) - 1:
            t = min(1.0, goal / sl if sl else 0)
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, (pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t) * 0.75)
        goal -= sl


sheet = Image.new('RGBA', (W * FRAMES, H), (0, 0, 0, 0))
lo, hi = base[int(0.06 * 400)][0], base[int(0.94 * 400)][0]
for k in range(FRAMES):
    hxs, _ = at_fraction(CROSS_PATH, (k + 0.5) / FRAMES)
    x1 = hxs - box[0]
    # on the line: the dip under his hands; on the lead-in and lead-out legs it eases in and out at the ends
    xc = min(max(x1, lo), hi)
    edge = 1.0 if lo <= x1 <= hi else max(0.0, 1 - min(abs(x1 - lo), abs(x1 - hi)) / 30)
    i = min(range(len(base)), key=lambda j: abs(base[j][0] - xc))
    wx, wy = base[i][0], base[i][1] + DIP * edge
    seg = bez(a, ((a[0] + wx) / 2, (a[1] + wy) / 2 + 4), (wx, wy), 60) + \
        bez((wx, wy), ((wx + eye[0]) / 2, (wy + eye[1]) / 2 + 4), eye, 60)[1:]
    sheet.alpha_composite(render(seg), (k * W, 0))
sheet.save('sprites/grappling_line_bounce.png')
back = Image.new('RGBA', sheet.size, (0, 0, 0, 0))          # the same frames in reverse, for the way back
for k in range(FRAMES): back.paste(sheet.crop(((FRAMES - 1 - k) * W, 0, (FRAMES - k) * W, H)), (k * W, 0))
back.save('sprites/grappling_line_bounce_back.png')
print('bounce sheet', sheet.size, f'{FRAMES} frames of {W}x{H}; set columns {FRAMES}, frame_rate {FRAMES / CROSS_SECONDS:.2f}')
