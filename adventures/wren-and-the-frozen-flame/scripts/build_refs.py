#!/usr/bin/env python3
"""Wren and the Frozen Flame: the reference pictures the Gemini prompts attach, drawn in code (no picture costs).

    backgrounds/raw/refs/den_blockout.png        the den's layout as flat blocks on the 480x270 grid, drawn 4x
    backgrounds/raw/refs/workshop_blockout.png   Oda's workshop, the same way
    backgrounds/raw/refs/warmhouse_blockout.png  the warm house, the same way
    sprites/raw/refs/walk_guide.png              the side walk's guide: a two-tone stick figure in four frames, the
                                                 NEAR leg light and the FAR leg dark, at Wren's height (112 game px)
    backgrounds/raw/refs/grid_480.png            copied from the Millpond (Blackmarsh's cell, a true 480x270 grid):
                                                 attached to the den, the anchor room, for its pixel size only

Every block sits where the partner's hotspots already are (adventure.json, 960x720 units: x / 960 and y / 720 of the
frame), so the redrawn rooms keep the game's layout and the hotspots move as little as possible.

    python3 adventures/wren-and-the-frozen-flame/scripts/build_refs.py
"""
import os, shutil
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
W, H, K = 480, 270, 4


def canvas(colour):
    img = Image.new('RGB', (W, H), colour)
    return img, ImageDraw.Draw(img)


def save(img, rel):
    out = os.path.join(SCN, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.resize((W * K, H * K), Image.NEAREST).save(out)
    print('wrote', rel)


def F(x0, y0, x1, y1):
    """A box given as fractions of the frame."""
    return [round(x0 * W), round(y0 * H), round(x1 * W) - 1, round(y1 * H) - 1]


WALL, BEAM, FLOOR, DOOR, STONE = (96, 70, 46), (62, 42, 30), (120, 92, 60), (84, 56, 34), (120, 118, 124)

# ── the den: the dragon barn's stall ───────────────────────────────────────────────────────────────────────────
img, d = canvas(WALL)
d.rectangle(F(0, 0, 1, 0.12), fill=BEAM)                      # the roof beams
d.rectangle(F(0, 0.72, 1, 1.0), fill=FLOOR)                   # the plank floor
d.polygon([(0, 0), (0.17 * W, 0.18 * H), (0.17 * W, 0.74 * H), (0, 0.9 * H)], fill=(80, 58, 40))   # left wall
d.polygon([(W, 0), (0.82 * W, 0.18 * H), (0.82 * W, 0.74 * H), (W, 0.9 * H)], fill=(80, 58, 40))  # right wall
d.rectangle(F(0.03, 0.26, 0.14, 0.80), fill=DOOR)              # the plank door to the workshop
for i, c in enumerate([(224, 180, 40), (60, 160, 70), (200, 50, 40), (60, 110, 210)]):     # four stall plaques
    x0 = 0.235 + i * 0.055
    d.rectangle(F(x0, 0.32, x0 + 0.045, 0.41), fill=(150, 110, 60))
    d.ellipse(F(x0 + 0.012, 0.335, x0 + 0.033, 0.395), fill=c)
d.ellipse(F(0.17, 0.60, 0.38, 0.78), fill=(200, 170, 80))     # the straw nest, empty
d.ellipse(F(0.39, 0.72, 0.49, 0.80), fill=(190, 180, 150))    # the hoard
d.rectangle(F(0.53, 0.53, 0.58, 0.64), fill=(220, 210, 190))  # the milk crock
d.rectangle(F(0.525, 0.64, 0.585, 0.74), fill=(110, 76, 46))  # its stool
d.rectangle(F(0.63, 0.0, 0.71, 0.50), fill=STONE)             # the chimney
d.rectangle(F(0.59, 0.48, 0.75, 0.76), fill=STONE)            # the hearth
d.rectangle(F(0.63, 0.58, 0.71, 0.74), fill=(30, 26, 30))     # its cold mouth
d.rectangle(F(0.73, 0.37, 0.78, 0.48), fill=(230, 220, 190))  # Oda's note
d.rectangle(F(0.84, 0.19, 0.98, 0.85), fill=DOOR)             # the big barn doors, shut
save(img, 'backgrounds/raw/refs/den_blockout.png')

# ── Oda's workshop ─────────────────────────────────────────────────────────────────────────────────────────────
img, d = canvas(WALL)
d.rectangle(F(0, 0, 1, 0.12), fill=BEAM)
d.rectangle(F(0, 0.74, 1, 1.0), fill=FLOOR)
d.polygon([(0, 0), (0.17 * W, 0.18 * H), (0.17 * W, 0.76 * H), (0, 0.9 * H)], fill=(80, 58, 40))
d.polygon([(W, 0), (0.82 * W, 0.18 * H), (0.82 * W, 0.76 * H), (W, 0.9 * H)], fill=(80, 58, 40))
d.rectangle(F(0.04, 0.32, 0.14, 0.84), fill=(140, 190, 150))  # the glass door to the warm house
d.rectangle(F(0.02, 0.15, 0.16, 0.22), fill=(130, 100, 60))   # a shelf of jars
d.rectangle(F(0.21, 0.47, 0.32, 0.56), fill=(230, 220, 190))  # the Almanac, open on its lectern
d.rectangle(F(0.25, 0.56, 0.28, 0.74), fill=(110, 76, 46))
d.rectangle(F(0.33, 0.34, 0.48, 0.74), fill=DOOR)             # the herb cabinet, shut
for i, c in enumerate([(200, 50, 40), (60, 160, 70), (224, 180, 40), (60, 110, 210)]):     # its four eggs
    x0 = 0.345 + i * 0.033
    d.ellipse(F(x0, 0.43, x0 + 0.022, 0.48), fill=c)
d.rectangle(F(0.54, 0.0, 0.63, 0.50), fill=STONE)             # the chimney
d.rectangle(F(0.51, 0.48, 0.66, 0.75), fill=STONE)            # the hearth
d.ellipse(F(0.55, 0.61, 0.62, 0.71), fill=(40, 40, 44))       # the cauldron
d.rectangle(F(0.66, 0.41, 0.80, 0.43), fill=(130, 100, 60))   # a bare wall shelf
d.rectangle(F(0.65, 0.58, 0.83, 0.61), fill=(140, 104, 64))   # the workbench top
d.rectangle(F(0.66, 0.61, 0.82, 0.75), fill=(110, 76, 46))
d.rectangle(F(0.76, 0.50, 0.79, 0.58), fill=(240, 230, 120))  # the jar of fireflies
d.rectangle(F(0.86, 0.22, 0.98, 0.85), fill=DOOR)             # the door to the den
save(img, 'backgrounds/raw/refs/workshop_blockout.png')

# ── the warm house ─────────────────────────────────────────────────────────────────────────────────────────────
img, d = canvas((170, 210, 190))                              # glass walls, the garden green beyond
d.rectangle(F(0, 0, 1, 0.14), fill=(200, 225, 220))           # the glass roof
for x in (0.0, 0.18, 0.5, 0.82):
    d.rectangle(F(x, 0, x + 0.02, 0.74), fill=BEAM)           # the frame posts
d.rectangle(F(0, 0.60, 0.84, 0.66), fill=(130, 128, 120))     # the low stone wall under the glass
d.rectangle(F(0, 0.74, 1, 1.0), fill=(150, 146, 130))         # the stone-flag floor
d.rectangle(F(0.84, 0.10, 1.0, 0.90), fill=(110, 80, 52))     # the wooden end wall
d.rectangle(F(0.86, 0.27, 0.97, 0.80), fill=(150, 190, 170))  # the glass door to the workshop
d.rectangle(F(0.30, 0.48, 0.41, 0.68), fill=(230, 225, 210))  # the beehive
d.rectangle(F(0.31, 0.68, 0.40, 0.75), fill=(110, 76, 46))    # its stand
d.rectangle(F(0.52, 0.60, 0.69, 0.62), fill=(140, 104, 64))   # the potting table
d.rectangle(F(0.53, 0.62, 0.68, 0.75), fill=(110, 76, 46))
d.rectangle(F(0.54, 0.50, 0.58, 0.60), fill=(170, 170, 176))  # the bee smoker
d.ellipse(F(0.67, 0.33, 0.83, 0.60), fill=(50, 120, 50))      # the fire-pepper plant
d.rectangle(F(0.70, 0.58, 0.80, 0.76), fill=(180, 90, 50))    # its big clay pot
d.ellipse(F(0.11, 0.77, 0.42, 0.93), fill=(110, 170, 190))    # the hot spring, ringed with stones
d.rectangle(F(0.0, 0.70, 0.10, 1.0), fill=(50, 110, 50))      # potted ferns in the corner
save(img, 'backgrounds/raw/refs/warmhouse_blockout.png')

# ── the walk guide: a stick figure 112 game pixels tall, four frames, near leg light, far leg dark ──────────────
GW, GH = 4 * 84, 140
img = Image.new('RGB', (GW, GH), (0, 0, 255))
d = ImageDraw.Draw(img)
NEAR, FAR, BODY = (250, 250, 250), (90, 90, 90), (200, 200, 200)
FOOT = 129                                   # the sole line; the head's top at 17: 112 game pixels tall
FRAMES = [(+17, -17, 0, 0), (0, +3, 0, 11), (-17, +17, 0, 0), (+3, 0, 11, 0)]
for i, (nx, fx, nl, fl) in enumerate(FRAMES):
    cx, hip = 42 + 84 * i, 81
    d.ellipse([cx - 8, 17, cx + 8, 34], fill=BODY)
    d.line([(cx, 34), (cx, hip)], fill=BODY, width=6)
    for x, lift, col in ((fx, fl, FAR), (nx, nl, NEAR)):
        knee = (cx + x // 2 + (6 if lift else 0), (hip + FOOT) // 2 - lift)
        d.line([(cx, hip), knee, (cx + x, FOOT - lift // 2)], fill=col, width=6)
        d.line([(cx + x, FOOT - lift // 2), (cx + x + 8, FOOT - lift // 2)], fill=col, width=4)
    d.line([(cx, 42), (cx - nx // 2, 70)], fill=FAR, width=4)
    d.line([(cx, 42), (cx - fx // 2, 70)], fill=NEAR, width=4)
out = os.path.join(SCN, 'sprites/raw/refs/walk_guide.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
img.resize((GW * 4, GH * 4), Image.NEAREST).save(out)
print('wrote sprites/raw/refs/walk_guide.png')

grid = os.path.join(SCN, 'backgrounds/raw/refs/grid_480.png')
if not os.path.exists(grid):
    shutil.copy(os.path.join(SCN, '../moon-in-the-millpond/backgrounds/raw/refs/grid_480.png'), grid)
    print('copied backgrounds/raw/refs/grid_480.png')

# ── the state edits: the room with one area painted magenta (scripts/layout.py EDITS) ──────────────────────────
import sys
sys.path.insert(0, HERE)
from layout import EDITS, FIXES, ROOM_RAW
for name, e in {**EDITS, **FIXES}.items():
    src = os.path.join(SCN, ROOM_RAW[e['room']])
    if not os.path.exists(src):
        continue
    img = Image.open(src).convert('RGB')
    ImageDraw.Draw(img).polygon(e['poly'], fill=(255, 0, 255))
    img.save(os.path.join(SCN, f'backgrounds/raw/refs/{name}_masked.png'))
    print(f'wrote backgrounds/raw/refs/{name}_masked.png')
