"""The two ends of the grappling line over the Stasis Hold gap, as VGA pixel art: the knot around the near railing
stump (with two loose tails) and the carcass hook cupping the far railing, its eyelet knotted. The strap between them
is drawn by the engine (object.line on gap_grappling_line: it hangs, and sinks under him while he climbs, through
traverse.along), so this draws only the ends, one still picture, plus the line's two end points.

Screen-space anchors (960x540 viewport) were measured on the painted background:
A = near torn railing stump (tie-off), B = broken railing stub on the cataloguer platform (the hook cups it).
Writes sprites/grappling_line_ends.png (drawn at sprite scale 0.5, so every pixel lands on one screen pixel) and
scripts/grappling_line.json (the line's from/to in 960x720 and its sag, and the colours of the strap), which
scripts/first_floor/stasis_hold.py reads.

  cd adventures/the-harvest && python3 scripts/draw_line_ends.py [backgrounds/act1_stasis_hold.webp /tmp/preview.png]
"""
import json
import sys
from PIL import Image, ImageDraw

SS = 2  # sprite pixels per screen pixel
box = (536, 316, 792, 444)
A = (553, 413)               # near torn railing stump (tie-off point)
B = (761, 343)
W, H = (box[2] - box[0]) * SS, (box[3] - box[1]) * SS
w1, h1 = W // SS, H // SS    # the 1x (screen pixel) canvas

# Palette: leather strap, tinted 18% toward the Stasis Hold's green backlight.
GREEN = (60, 170, 120)
def tint(c, k=0.18): return tuple(round(c[i] * (1 - k) + GREEN[i] * k) for i in range(3)) + (255,)
OUTLINE = tint((22, 14, 10), 0.10)
DARK, MID, LIGHT, HIGH = tint((92, 40, 28)), tint((134, 62, 42)), tint((172, 100, 66)), tint((214, 160, 112))


def L(p):  # screen point -> 1x canvas point
    return (p[0] - box[0], p[1] - box[1])


hook = Image.open('sprites/source/carcass_hook.png').convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM)
hh = 30 * SS; hw = round(hook.width * hh / hook.height)
hook = hook.resize((hw, hh), Image.LANCZOS)
apex = (round(hw * 0.62), round(hh * 0.12))          # inner top of the inverted J
hx, hy = L(B)[0] * SS - apex[0], L(B)[1] * SS - apex[1] - 2 * SS
eye = ((hx + round(hw * 0.24)) / SS, (hy + round(hh * 0.90)) / SS)   # eyelet (1x), near side, bottom
a = L(A)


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


def render():
    """The ends: the near knot at 1x, blown up 2x (nearest), the hook on top, then the eyelet knot."""
    px = {}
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


im = render()
im.save('sprites/grappling_line_ends.png')
J = lambda p: [round(p[0] + box[0], 1), round((p[1] + box[1]) / 0.75, 1)]   # 1x canvas -> 960x720
c = lambda col: list(col[:3])
line = {'from': J(a), 'to': J(eye), 'sag': round(10 / 0.75, 1), 'width': 2,
        'color': c(LIGHT), 'twist': c(DARK), 'outline': c(OUTLINE),
        'sprite': {'x': (box[0] + box[2]) / 2, 'y': round(box[3] / 0.75), 'frame_width': W, 'frame_height': H, 'scale': 1 / SS}}
json.dump(line, open('scripts/grappling_line.json', 'w'))
print('sprites/grappling_line_ends.png', im.size, 'line', line['from'], '->', line['to'])
if len(sys.argv) > 2:                                    # a preview over the painting, ends only
    bg = Image.open(sys.argv[1]).convert('RGBA').resize((960, 540))
    bg.alpha_composite(im.resize((w1, h1), Image.NEAREST), (box[0], box[1]))
    bg.crop((500, 290, 820, 470)).resize((960, 540), Image.NEAREST).save(sys.argv[2])
