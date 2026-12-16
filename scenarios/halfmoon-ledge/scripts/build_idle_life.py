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
# the schooner drawn as a night silhouette: a black hull with her deck caught in her own lantern's light (the warm
# rim is what reads against the dark sea), masts a step lighter than the sky, grey sails
INK = {'H': (16, 14, 22, 255), 'D': (126, 94, 58, 255), 'M': (84, 90, 108, 255), 'S': (128, 132, 148, 255),
       's': (96, 102, 120, 255), 'L': LAMP, 'G': GLOW, 'R': REFLECT,
       # the same ship with the beam on her sails (the payoff): the room's lamp-gold, two shades
       'Y': (236, 206, 132, 255), 'y': (184, 150, 92, 255)}

def draw(rows):
    """A tiny picture from rows of letters (INK; '.' is clear), one letter a game pixel."""
    w = max(len(r) for r in rows)
    b = np.zeros((len(rows), w, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                b[y, x] = INK[ch]
    return b

# her hull at stage 2 ("I can see her hull now, and her lantern swinging"): two bare masts, the hull, the lantern
SHIP_2 = ['...M..M..',
          '...M..M..',
          '...M..M..',
          '...M..M..',
          'DDDDDDDLG',
          'HHHHHHHH.',
          '.HHHHHH..',
          '......R..']
# her sails at stage 3 ("I can count her sails now"): fore and main, bow to the left, the lantern on her stern
SHIP_3 = ['.....M.........',
          '....SM....M....',
          '...SsM...SM....',
          '..SSsM..SsM....',
          '.SSSsM.SSsM....',
          'SSSSsMSSSsM....',
          'SSSSsMSSSsMs...',
          '.DDDDDDDDDDDDLG',
          'HHHHHHHHHHHHHH.',
          '.HHHHHHHHHHHH..',
          '..HHHHHHHHHH...',
          '.............R.']

def stage(n):
    """The schooner nearer: n = 1 a brighter lantern with a glow, 2 her lantern over the dark line of her hull and two
    masts, 3 the whole ship with her sails. Each lower in the window (nearer) and bigger."""
    if n == 1:
        b = np.zeros((7, 5, 4), np.uint8)
        b[2, 2] = LAMP; b[2, 1] = b[2, 3] = b[1, 2] = GLOW; b[3, 2] = REFLECT; b[4, 2] = REFLECT
    else:
        b = draw(SHIP_2 if n == 2 else SHIP_3)
    return bob(12, b)

STAGES = {1: (108, 84), 2: (106, 87), 3: (103, 89)}               # top-left of each stage's box, in game pixels

def lit(rows):
    return [r.replace('S', 'Y').replace('s', 'y') for r in rows]

# the payoff: the beam finds her and she goes about and runs off. Played once (loop false) while move_object carries
# her left and fades her: lit broadside, turning (her length shortening), stern-on, smaller, her lantern alone.
AWAY_3 = [lit(SHIP_3), lit(SHIP_3),
          lit(['....M......',
               '...YM...M..',
               '..YyM..YM..',
               '.YYyM.YyM..',
               'YYYyMYYyM..',
               'YYYyMYYyMy.',
               '.DDDDDDDDLG',
               'HHHHHHHHHH.',
               '.HHHHHHHH..',
               '.........R.']),
          lit(['...M...',
               '..YM...',
               '.YyMY..',
               'YYyMYy.',
               'YYyMYy.',
               '.DDLDD.',
               '.HHHHH.',
               '..HHH..',
               '...R...']),
          lit(['.M...',
               'YMY..',
               'YMy..',
               'DLD..',
               'HHH..',
               '.R...']),
          ['L.', 'R.']]
AWAY_2 = [SHIP_2, SHIP_2,
          ['..M.M..',
           '..M.M..',
           'DDDDDLG',
           'HHHHHH.',
           '.HHHH..',
           '.....R.'],
          ['.M.', '.M.', 'DLD', 'HHH', '.R.'],
          ['L.', 'R.']]

def away(rows_list, size):
    """Frames of one size, each picture's bottom-left on the box's bottom-left (her hull stays on the water)."""
    w, h = size
    out = []
    for rows in rows_list:
        b = draw(rows)
        f = np.zeros((h, w, 4), np.uint8)
        f[h - b.shape[0]:, :b.shape[1]] = b
        out.append(f)
    return out

# the beam, once the lamp is lit. Seen from the keeper's room at the foot of the tower, the light goes out over our
# heads and lies on the sea as a narrow pale wedge: its tip on the horizon, widening toward us, sweeping left to right
# across the sea band of the window (the glass, x 94-128, sea from the horizon at y 86 down to y 101). Inside the wedge
# the water takes one of three lamp-gold shades by how bright the painting is there, so the crests it crosses flash
# brightest; the sky gets only a two-pixel lift where the beam meets the haze on the horizon. Palette colours, hard
# edges, nothing else on the glass changes. 10 frames of sweep, then 10 dark (about 3.3 s at 6 fps).
GLASS = (94, 80, 129, 102)
HORIZON = 86
SHADES = ((60, (80, 82, 68)), (140, (156, 144, 102)), (999, (246, 230, 168)))
def beam(frames=20, sweep=10):
    lo = np.asarray(sprites.load_rgb(LOW)).astype(int)
    x0, y0, x1, y1 = GLASS
    crop = lo[y0:y1, x0:x1]
    h, w = crop.shape[:2]
    lum = crop.mean(2)
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        if i < sweep:
            a = -1 + 2 * i / (sweep - 1)                                   # -1 left .. +1 right
            far = (w - 1) / 2 + a * (w / 2 + 3)                            # the tip on the horizon swings widest
            near = (w - 1) / 2 + a * (w / 2 - 6)                           # the near end swings less
            for y in range(HORIZON - y0, h):
                t = (y - (HORIZON - y0)) / (h - 1 - (HORIZON - y0))
                cx, half = far + (near - far) * t, 0.6 + 4.2 * t
                for x in range(w):
                    if abs(x - cx) <= half:
                        col = next(c for lim, c in SHADES if lum[y, x] < lim)
                        f[y, x] = (*col, 255)
            for dy, half in ((1, 1.6), (2, 0.6)):                          # the lift on the horizon haze
                y = HORIZON - y0 - dy
                for x in range(w):
                    if abs(x - far) <= half:
                        f[y, x] = (*np.clip(crop[y, x] + 34, 0, 255), 255)
        out.append(f)
    return out

# the spiral stair's near rail, in front of him while he climbs: its dark iron pixels (the outer handrail, the
# balusters and the stringer of the lower flight, and the outer rail of the flight above), cut from the painting
# exactly as painted, so he goes up behind the rail and on the treads. Shown only while he climbs (build_scenario.py).
RAIL_BOX = (250, 22, 320, 172)                                        # x0, y0, x1, y1 (game px) round the spiral
RAIL_BANDS = [(298, 72, 319, 158), (250, 22, 265, 96)]                 # the near rails: lower right, upper left
def rail():
    lo = np.asarray(sprites.load_rgb(LOW)).astype(int)
    x0, y0, x1, y1 = RAIL_BOX
    f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    for bx0, by0, bx1, by1 in RAIL_BANDS:
        part = lo[by0:by1, bx0:bx1]
        dark = part.mean(2) < 46
        sub = f[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
        sub[dark, :3] = part[dark]
        sub[dark, 3] = 255
    from scipy import ndimage                                         # no specks: cracks in the wall behind it
    lab, n = ndimage.label(f[..., 3] > 0, np.ones((3, 3)))
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    f[np.isin(lab, [i + 1 for i, s in enumerate(sizes) if s < 6])] = 0
    return [f]

out = {}
save('stove_fire', 'Stove fire', sprites.pulse(LOW, STOVE_BOX, frames=8, amount=0.3, tint=(255, 170, 90),
                                               threshold=110), STOVE_BOX, 4)
save('lamp_flame', 'Lamp flame', sprites.flicker(LOW, LAMP_BOX, pattern='mmnmmommnmmomnmmmpmm', amount=0.25,
                                                 threshold=150, tint=(255, 220, 150)), LAMP_BOX, 7)
save('schooner_light', 'Schooner lantern', lantern(), LANTERN_AT, 3)
for n, at in STAGES.items():
    save(f'schooner_light_{n}', 'Schooner', stage(n), at, 3)
save('ship_away_3', 'The schooner going about', away(AWAY_3, (15, 12)), STAGES[3], 2)
save('ship_away_2', 'The schooner going about', away(AWAY_2, (9, 8)), STAGES[2], 2)
save('beam', 'The beam on the sea', beam(), GLASS, 6)
save('stair_rail', 'The stair rail', rail(), RAIL_BOX, 0)
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
