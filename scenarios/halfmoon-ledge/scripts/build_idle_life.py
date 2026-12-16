#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: things that move in the room, drawn by code (Ground Rule 13: never a still room). Run from anywhere
(make.py art runs it after the stand-ins):

    python3 scenarios/halfmoon-ledge/scripts/build_idle_life.py

  the stove's fire        advkit.sprites.pulse: the painted grate's embers breathing
  the reading lamp        advkit.sprites.flicker: the little flame on the table stutters in the draught
  the schooner's lantern  one warm game pixel riding the swell out past the ledge, drawn here; three nearer stages
                          (each lower in the window and bigger, the last with her hull and sails), shown as each
                          schooner event fires, so "she's nearer" is something the player sees
  the beam                once the lamp is lit: a pale-gold band sweeping across the window glass every few seconds,
                          brightest on the wave crests, over the room's own pixels

All three are read off backgrounds/source/room_low.png (the painting on its own 320x180 grid, build_room.py), so one sheet
pixel is one game pixel (scale 3.0) and nothing leaves the grid. Writes sprites/idle/*.png and scripts/idle_life.json
({id: {name, sprite, position}}), which build_scenario.py lays over the room as pass-through props.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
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
from advkit import sprites

LOW = os.path.join(SCN, 'backgrounds', 'source', 'room_low.png')     # the room at game resolution (320x180)
SIZE = (320, 180)
STOVE_BOX = (51, 129, 76, 148)       # the grate's bars, x0, y0, x1, y1 in game pixels
LAMP_BOX = (137, 92, 148, 107)       # the reading lamp's chimney and flame
LANTERN_AT = (110, 81)               # the schooner's lantern box (5x5), its top-left: on the horizon in the window
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)

def save(key, name, frames, box, rate):
    rel = f'sprites/idle/{key}.png'
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel,
                                  pass_through=True)
    out[key] = {'name': name, 'sprite': spr, 'position': pos}

def lantern(frames=12):
    """A ship's lantern far off in the rain: one warm pixel and a fainter one under it (its glow on the water),
    lifting a pixel on the swell and dipping again, and lost behind a wave for a frame now and then."""
    out = []
    for i in range(frames):
        f = np.zeros((5, 5, 4), np.uint8)
        y = 2 - (1 if 3 <= i < 8 else 0)
        if i not in (10,):
            f[y, 2] = (255, 214, 120, 255)
            f[y + 1, 2] = (120, 92, 58, 255)
        out.append(f)
    return out

def bob(frames, base, dy_frames=(3, 4, 5, 6)):
    """The same small picture riding the swell: one pixel higher on some frames."""
    out = []
    for i in range(frames):
        f = np.zeros_like(base)
        up = 1 if i in dy_frames else 0
        f[:base.shape[0] - up] = base[up:]
        out.append(f)
    return out

LAMP, GLOW, REFLECT = (255, 214, 120, 255), (200, 140, 70, 255), (120, 92, 58, 255)
HULL, SAIL, SAIL_LIT, MAST = (28, 26, 40, 255), (112, 118, 134, 255), (150, 152, 160, 255), (40, 36, 48, 255)

def stage(n):
    """The schooner nearer: n = 1 a brighter lantern with a glow, 2 her lantern and the dark line of her hull under
    a mast, 3 the whole ship, hull, two masts and grey sails, her lantern at the stern. Each one row of the sea lower."""
    if n == 1:
        b = np.zeros((7, 5, 4), np.uint8)
        b[2, 2] = LAMP; b[2, 1] = b[2, 3] = b[1, 2] = GLOW; b[3, 2] = REFLECT; b[4, 2] = REFLECT
    elif n == 2:
        b = np.zeros((9, 9, 4), np.uint8)
        b[1:5, 4] = MAST; b[5, 1:8] = HULL; b[6, 2:7] = HULL; b[4, 6] = LAMP; b[4, 7] = GLOW; b[7, 6] = REFLECT
    else:
        b = np.zeros((14, 15, 4), np.uint8)
        b[1:10, 5] = MAST; b[3:10, 10] = MAST
        for r in range(2, 10):                                    # the foresail and mainsail, triangles to the masts
            w = (r - 1) // 2 + 1
            b[r, 5 - w:5] = SAIL
            b[r, 10 - w - 1:10] = SAIL_LIT if r > 4 else SAIL
        b[10, 1:14] = HULL; b[11, 2:13] = HULL; b[12, 3:12] = HULL
        b[9, 12] = LAMP; b[9, 13] = GLOW; b[13, 12] = REFLECT
    return bob(12, b)

STAGES = {1: (108, 84), 2: (106, 86), 3: (103, 88)}               # top-left of each stage's box, in game pixels

# the beam: the window's glass (an arch, x 93-128, y 42-101 game pixels) read off the painting; a slanted band of
# pale gold sweeps across it left to right in 7 frames, then the glass is left dark for 13 (about 3.3 s at 6 fps)
GLASS = (93, 42, 129, 102)
def beam(frames=20, sweep=7):
    lo = np.asarray(sprites.load_rgb(LOW)).astype(float)
    x0, y0, x1, y1 = GLASS
    crop = lo[y0:y1, x0:x1]
    h, w = crop.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cx, top = (w - 1) / 2, 18                                      # the arch's centre and where it stops curving
    glass = (yy >= top) | (((xx - cx) / (w / 2)) ** 2 + ((yy - top) / top) ** 2 <= 1)
    lum = crop.mean(2)
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        if i < sweep:
            centre = -6 + (w + 12) * i / (sweep - 1) + (yy - h) * 0.25   # leaning: the light comes from above
            band = (np.abs(xx - centre) <= 3) & glass
            k = np.where(lum > 120, 0.6, 0.32)                          # the crests catch it most
            col = crop * (1 - k[..., None]) + np.array([255, 236, 180]) * k[..., None]
            f[band, :3] = col[band].round().astype(np.uint8)
            f[band, 3] = 255
        out.append(f)
    return out

out = {}
save('stove_fire', 'Stove fire', sprites.pulse(LOW, STOVE_BOX, frames=8, amount=0.3, tint=(255, 170, 90),
                                               threshold=110), STOVE_BOX, 4)
save('lamp_flame', 'Lamp flame', sprites.flicker(LOW, LAMP_BOX, pattern='mmnmmommnmmomnmmmpmm', amount=0.25,
                                                 threshold=150, tint=(255, 220, 150)), LAMP_BOX, 7)
save('schooner_light', 'Schooner lantern', lantern(), LANTERN_AT, 3)
for n, at in STAGES.items():
    save(f'schooner_light_{n}', 'Schooner', stage(n), at, 3)
save('beam', 'The beam on the window', beam(), GLASS, 6)
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
