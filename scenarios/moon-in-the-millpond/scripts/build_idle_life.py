#!/usr/bin/env python3
"""The Moon Fell in the Millpond: things that move in the mill, drawn by code (Ground Rule 13: never a still room).
Run from anywhere (make.py art runs it after build_room.py):

    python3 scenarios/moon-in-the-millpond/scripts/build_idle_life.py

  the hearth's fire   advkit.sprites.flicker: the banked flames under the kettle stutter in the draught
  the embers          advkit.sprites.pulse: the bed of coals breathing
  Mister Hob's legs   a knitted lap blanket over his knees, draped down the front of the armchair, with his slipper
                      toes under its fringe (owner, Dec 17 2026: his sheet ends at the hips, so he sat in the chair
                      with no legs). Drawn here pixel by pixel on the game's grid, in the room's own light: the fire's
                      side warmer. A still, one frame.

Both are read off backgrounds/source/mill_low.png (the painting on its own 480x270 grid, build_room.py), so one sheet
pixel is one game pixel and nothing leaves the grid. Writes sprites/idle/*.png and scripts/idle_life.json
({id: {name, view, sprite, position}}), which build_scenario.py lays over the room as pass-through props.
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
from advkit import sprites

LOW = os.path.join(SCN, 'backgrounds', 'source', 'mill_low.png')     # the mill at game resolution (480x270)
SIZE = (480, 270)
FLAMES = (30, 174, 60, 190)          # the flames under the kettle, x0, y0, x1, y1 in game pixels
COALS = (22, 189, 62, 201)           # the coals along the hearth's floor
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)
out = {}


def save(key, name, frames, box, rate):
    rel = f'sprites/idle/{key}.png'
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel,
                                  pass_through=True)
    out[key] = {'name': name, 'view': 'mill', 'sprite': spr, 'position': pos}


save('hearth_flames', 'Hearth fire', sprites.flicker(LOW, FLAMES, pattern='mmnmmommnmmomnmmmpmlm', amount=0.3,
                                                     threshold=120, tint=(255, 190, 110)), FLAMES, 7)
save('hearth_coals', 'Embers', sprites.pulse(LOW, COALS, frames=8, amount=0.3, tint=(255, 150, 80), threshold=90),
     COALS, 3)
def hob_blanket():
    """Mister Hob's lap blanket and slipper toes, on the 480x270 grid: (frame, box). His sheet (miller*.png, bottom
    centre 282, 490) ends at his hips at y ~180; the chair's seat front edge is at y ~189 and its front legs stand on
    the floor at y ~218, between the arms (left arm's front at x <= 106, the right arm's roll at x >= 140)."""
    from PIL import Image, ImageDraw
    import numpy as np
    X0, Y0, X1, Y1 = 104, 172, 148, 220
    im = Image.new('RGBA', (X1 - X0, Y1 - Y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = lambda pts: [(x - X0, y - Y0) for x, y in pts]
    INK, DARK, BASE, LIGHT, CREAM = (34, 24, 22, 255), (52, 66, 44, 255), (80, 102, 62, 255), (112, 136, 80, 255), (186, 168, 120, 255)
    SLIP, SLIP_D = (164, 78, 52, 255), (112, 52, 38, 255)
    # slipper toes first: under the fringe, on the floor in front of the chair
    for sx in (110, 126):
        d.polygon(o([(sx, 213), (sx + 8, 213), (sx + 9, 218), (sx - 1, 218)]), fill=SLIP, outline=INK)
        d.line(o([(sx, 217), (sx + 8, 217)]), fill=SLIP_D)
        d.point(o([(sx + 2, 215)]), fill=(196, 112, 72, 255))
    # the lap (thighs going forward over the cushion) and the drape down the seat's front
    lap = [(111, 178), (124, 176), (144, 175), (146, 178), (140, 183), (140, 190)]
    drape = [(140, 190), (141, 212), (138, 214), (134, 213), (130, 214), (126, 213), (122, 214), (118, 213),
             (114, 214), (110, 213), (106, 214), (106, 190), (108, 186)]
    d.polygon(o(lap + drape), fill=BASE, outline=INK)
    a = np.array(im)
    inside = a[..., 3] > 0
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    gx, gy = xx + X0, yy + Y0
    body = inside & np.all(a[..., :3] == BASE[:3], axis=2)
    # the lap's top faces up into the lamp and fire light; the drape faces us, a step darker
    a[body & (gy < 188)] = LIGHT
    a[body & (gy < 188) & (gx > 137)] = BASE
    a[body & (gy >= 188)] = BASE
    # the knees: the edge where it turns over the seat's front, lit, with a shadow fold under it
    a[body & (gy == 188)] = LIGHT
    a[body & (gy == 190)] = DARK
    for kx in (114, 129):                       # two knees, a little rounder
        for dx in range(-3, 4):
            if inside[188 - Y0 - 1, kx + dx - X0]:
                a[188 - Y0 - 1, kx + dx - X0] = LIGHT
    # the drape: soft vertical folds where it hangs between the shins
    for fx, top in ((111, 193), (121, 192), (125, 195), (134, 193)):
        a[body & (gx == fx) & (gy >= top) & (gy < 211)] = DARK
    a[body & (gx >= 137) & (gy >= 191)] = DARK  # the side away from the fire
    # a cream border along the hem, then the fringe
    a[body & (gy == 209)] = CREAM
    a[body & (gy == 210) & (gx % 2 == 0)] = CREAM
    return a, (X0, Y0, X1, Y1)


blanket, box = hob_blanket()
save('hob_blanket', "Mister Hob's lap blanket", [blanket], box, 0)
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
