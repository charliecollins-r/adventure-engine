#!/usr/bin/env python3
"""The Moon Fell in the Millpond: things that move in the mill, drawn by code (Ground Rule 13: never a still room).
Run from anywhere (make.py art runs it after build_room.py):

    python3 adventures/moon-in-the-millpond/scripts/build_idle_life.py

  the hearth's fire   advkit.sprites.flicker: the banked flames under the kettle stutter in the draught
  the embers          advkit.sprites.pulse: the bed of coals breathing
  Mister Hob's legs   a knitted lap blanket over his knees, draped down the front of the armchair, with his shins,
                      socks and felt slippers below its fringe (owner, Dec 17 2026: his sheet ends at the hips, so he sat in the chair
                      with no legs). Drawn here pixel by pixel on the game's grid, in the room's own light: the fire's
                      side warmer. A still, one frame.

Both are read off backgrounds/source/mill_low.png (the painting on its own 480x270 grid, build_room.py), so one sheet
pixel is one game pixel and nothing leaves the grid. Writes sprites/idle/*.png and scripts/idle_life.json
({id: {name, view, sprite, position}}), which build_adventure.py lays over the room as pass-through props.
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
    """Mister Hob's lap blanket, his shins and his slippers, on the 480x270 grid: (frame, box). His sheet (miller*.png,
    bottom centre 282, 490) ends at his hips at y ~180; the chair's seat front edge is at y ~189 and its front legs stand
    on the floor at y ~218, between the arms (left arm's front at x <= 106, the right arm's roll at x >= 140).
    A knitted check over two knees, draped to mid-shin with a fringe; his trouser cuffs and wool socks below it, and a
    pair of felt slippers on the floor (owner, Dec 17 2026: a seated man must have legs)."""
    from PIL import Image, ImageDraw
    import numpy as np
    X0, Y0, X1, Y1 = 102, 172, 150, 220
    im = Image.new('RGBA', (X1 - X0, Y1 - Y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = lambda pts: [(x - X0, y - Y0) for x, y in pts]
    INK = (34, 24, 22, 255)
    TROU, TROU_D = (84, 62, 46, 255), (58, 42, 34, 255)
    SOCK, SOCK_D = (150, 140, 128, 255), (112, 104, 96, 255)
    SLIP, SLIP_L, SLIP_D = (150, 62, 44, 255), (190, 96, 62, 255), (98, 40, 32, 255)
    # shins: two legs coming down from under the drape, a little apart, then the slippers on the floor
    for lx in (111, 126):
        d.rectangle(o([(lx, 203), (lx + 6, 209)]), fill=TROU, outline=INK)
        d.line(o([(lx + 5, 204), (lx + 5, 208)]), fill=TROU_D)
        d.rectangle(o([(lx, 209), (lx + 6, 212)]), fill=SOCK, outline=INK)
        d.line(o([(lx + 5, 210), (lx + 5, 211)]), fill=SOCK_D)
        # the slipper: a rounded felt toe pointing at us, wider than the ankle
        d.polygon(o([(lx - 2, 212), (lx + 8, 212), (lx + 10, 215), (lx + 9, 218), (lx - 3, 218), (lx - 4, 215)]),
                  fill=SLIP, outline=INK)
        d.line(o([(lx - 2, 213), (lx + 7, 213)]), fill=SLIP_L)
        d.line(o([(lx - 3, 217), (lx + 8, 217)]), fill=SLIP_D)
        d.point(o([(lx + 1, 214), (lx + 2, 214)]), fill=SLIP_L)
    # the blanket: over the thighs (two knee bumps on top) and hanging straight down the seat's front
    top = [(108, 186), (109, 181), (112, 178), (116, 177), (119, 179), (122, 178), (126, 176), (131, 176), (135, 178),
           (140, 177), (145, 177), (147, 180), (143, 186)]
    drape = [(143, 186), (144, 196), (142, 204), (138, 205), (133, 204), (128, 205), (123, 204), (118, 205),
             (113, 204), (108, 205), (105, 204), (106, 195)]
    d.polygon(o(top + drape), fill=(1, 1, 1, 255), outline=INK)
    a = np.array(im)
    body = (a[..., 3] > 0) & np.all(a[..., :3] == 1, axis=2)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    gx, gy = xx + X0, yy + Y0
    # a two-green knitted check with cream lines, lit from the fire on the left
    G1, G2, G3, G4, CREAM = (60, 84, 50), (86, 112, 66), (112, 140, 82), (44, 62, 40), (196, 178, 128)
    check = ((gx // 5) + (gy // 5)) % 2
    shade = np.where(gy < 187, 2, np.where(gx > 136, 0, 1))      # lap top lit, drape mid, far side darker
    pal = np.array([[G4, G1], [G1, G2], [G2, G3]], dtype=np.uint8)
    col = pal[shade, check]
    a[body, :3] = col[body]
    lines = body & (((gx % 10) == 3) | ((gy % 10) == 1))
    a[lines & (shade > 0), :3] = CREAM if False else (168, 154, 112)
    a[lines & (shade == 0), :3] = (120, 112, 84)
    # the fold where it turns over the knees, and two soft folds down the drape
    a[body & (gy == 187), :3] = G4
    for fx in (115, 124, 133):
        a[body & (gx == fx) & (gy > 189) & (gy < 203), :3] = G4
    # a cream hem and a fringe of tassels under it
    a[body & (gy == 203), :3] = CREAM
    for tx in range(106, 143, 2):
        a[205 - Y0, tx - X0] = (*CREAM, 255)
        a[206 - Y0, tx - X0] = (150, 136, 98, 255)
    return a, (X0, Y0, X1, Y1)


blanket, box = hob_blanket()
save('hob_blanket', "Mister Hob's lap blanket", [blanket], box, 0)
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
