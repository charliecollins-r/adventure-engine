#!/usr/bin/env python3
"""The Moon Fell in the Millpond: the life in the two rooms added on Dec 17 2026, the bee garden and the mill race
(Ground Rule 13: never a still room; Ground Rule 24: a room just for the view still breathes). Run from anywhere
(make.py art runs it after build_room.py):

    python3 adventures/moon-in-the-millpond/scripts/build_night_life.py

  the owl          sprites/raw/owl_hedgehog.png (scripts/prompts/owl_hedgehog.txt, the garden attached): a tawny
                   owl on the apple tree's low branch, looking at us, blinking now and then, turning its head away
  the hedgehog     the same sheet: snuffling at the ferns by the weir, snout down, then up (drawn facing right,
                   mirrored to face the bank)
  the weir         advkit.sprites.flicker on the white water spilling over the weir, read off race_low.png
  the race         the foam on the race shimmering as it runs (the same, a slower pattern)
  the moth         advkit.sprites.orbit: a pale moth circling the foxgloves in the garden's near corner
  the glow         advkit.sprites.pulse on the Moon's light coming up over the garden hedge from the pond

Each creature is keyed (#0000FF), cut into figures and READ on a grid whose step makes it the size it is in the game,
one value per cell (advkit.pixgrid; never averaged), so one sprite pixel is one room pixel at `scale: 2.0`. The water
is the painting's own pixels relit. Writes sprites/owl.png, sprites/hedgehog.png (with sidecars), sprites/idle/
weir_*.png and race_*.png, and scripts/night_life.json ({id: {name, view, sprite, position}}), which build_adventure.py
lays over the rooms as pass-through props.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
from scipy import ndimage
from advkit import pixgrid as P, sprites as S

os.chdir(SCN)
OWL_H, HOG_H = 26, 11                   # game pixels tall: a small owl on a branch, a hedgehog in the grass
OUTLINE = (24, 20, 30)
SIZE = (480, 270)


def read(rgb, piece, step):
    """One figure read on a grid of `step` raw pixels per game pixel; the blue screen's blend at its edge becomes
    the outline colour."""
    sl, own = piece
    own = ndimage.binary_fill_holes(own)
    crop = S.rgba(rgb, sl, own)
    g = P.grid_of(rgb.astype(np.uint8), step)
    c = S.crop_to_content(P.cells(crop, g, off=(sl[0].start, sl[1].start))).copy()
    px = c[..., :3].astype(int)
    lead = px[..., 2] - px[..., :2].max(2)
    blue = (c[..., 3] > 0) & (((lead > 40) & (px[..., 2] > 80)) |
                              ((lead > 18) & (px[..., 2] > 45) & ndimage.binary_dilation(c[..., 3] == 0)))
    c[blue, :3] = OUTLINE
    return c


rgb, mask = S.keyed('sprites/raw/owl_hedgehog.png')
pieces = S.components(mask, 3000)
height = lambda p: p[0][0].stop - p[0][0].start
owls = sorted([p for p in pieces if p[0][0].stop < rgb.shape[0] * 0.55], key=lambda p: p[0][1].start)
hogs = sorted([p for p in pieces if p[0][0].start > rgb.shape[0] * 0.55], key=lambda p: p[0][1].start)
assert len(owls) == 4 and len(hogs) == 2, (len(owls), len(hogs))

k_owl = float(np.median([height(p) for p in owls])) / OWL_H
oc, _, _ = S.cells([read(rgb, p, k_owl) for p in owls], anchor='feet', pad=0)
# looking at us; a blink (half, shut, half) every few seconds; now and then a look away to the lane
OWL_SEQ = [0] * 12 + [1, 2, 1] + [0] * 10 + [3] * 7 + [0] * 6 + [1, 2, 1] + [0] * 4
S.save_sheet(oc, 'sprites/owl.png', frame_rate=4, scale=2.0, sequence=OWL_SEQ)

k_hog = float(np.median([height(p) for p in hogs])) / HOG_H
hc, _, _ = S.cells([S.mirror(read(rgb, p, k_hog)) for p in hogs], anchor='feet', pad=0)
HOG_SEQ = [0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1, 0]
S.save_sheet(hc, 'sprites/hedgehog.png', frame_rate=2, scale=2.0, sequence=HOG_SEQ)

# ── the water, from the race's own pixels ───────────────────────────────────────────────────────────────────────
LOW = os.path.join(SCN, 'backgrounds', 'source', 'race_low.png')
WEIR = (398, 138, 462, 176)             # the white water spilling over the weir, x0, y0, x1, y1 in game pixels
RACE = (168, 178, 352, 222)             # the race's foam where it runs past the sluice toward the mill
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)
out = {}


def save(key, name, view, frames, box, rate):
    rel = f'sprites/idle/{key}.png'
    spr, pos = S.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel, pass_through=True)
    out[key] = {'name': name, 'view': view, 'sprite': spr, 'position': pos}


# a pale moth circling the foxglove bells in the garden's near corner, and the glow over the hedge breathing
GLOVES = (14, 168, 58, 200)             # the box it circles in (game pixels)
save('garden_moth', 'Moth', 'garden', S.orbit((GLOVES[2] - GLOVES[0], GLOVES[3] - GLOVES[1]), (22, 15), (14, 9),
                                              frames=16, body=(200, 192, 170), wing=(236, 228, 206)), GLOVES, 9)
GLOW = (424, 96, 480, 170)              # the Moon's light coming up over the hedge from the pond
save('hedge_glow', 'Glow over the hedge', 'garden',
     S.pulse(os.path.join(SCN, 'backgrounds', 'source', 'garden_low.png'), GLOW, frames=12, amount=0.12,
             threshold=120, tint=(220, 230, 255)), GLOW, 3)
save('weir_water', 'Weir', 'race', S.flicker(LOW, WEIR, pattern='mnompnmlmnopomnm', amount=0.35, threshold=150,
                                             tint=(225, 238, 255)), WEIR, 8)
save('race_foam', 'Mill race', 'race', S.flicker(LOW, RACE, pattern='mmnommlmmnmolmmn', amount=0.4, threshold=140,
                                                 tint=(220, 232, 255)), RACE, 6)
with open(os.path.join(HERE, 'night_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/owl.png ({oc[0].shape[1]}x{oc[0].shape[0]}), sprites/hedgehog.png '
      f'({hc[0].shape[1]}x{hc[0].shape[0]}), sprites/idle/: {", ".join(out)}')
