#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: things that move in the four rooms, drawn by code (Ground Rule 13: never a still room).
Run from anywhere (make.py art runs it after build_room.py and build_sprites.py):

    python3 adventures/halfmoon-ledge/scripts/build_idle_life.py

The keeper's room (backgrounds/source/room_low.png):
  stove_fire        advkit.sprites.pulse: the painted grate's embers breathing
  lamp_flame        advkit.sprites.flicker: the little reading lamp's flame stutters in the draught
  schooner_light*   the schooner in the window: her lantern far out (one warm pixel riding the swell), then three nearer
                    stages (each lower on the glass and bigger, the last with her hull and sails), one per schooner event

The watch room halfway up (backgrounds/source/watch_room_low.png):
  w_schooner_light* the schooner stages in its arched window;
  well_glow         the stove's light coming up the stairwell, breathing
  baro_needle       the barometer's needle, the painted one, trembling a pixel off true as the gusts hit
  crate_moth        a moth batting at the spare chimneys in the crate (the dead one in the oil can's brother)

The gallery outside (backgrounds/source/gallery_low.png):
  g_schooner_light* the schooner stages out over the sea; ledge_spray, the surf breaking white on the ledge
  g_gulls           two gulls hanging on the wind in the open sky by the lantern, wings working, going nowhere
                    (15- and 11-pixel spans with dark wingtips; they answer a Look)

The lamp room (backgrounds/source/lamp_low.png):
  up_schooner_*     the same schooner stages in the left-hand pane, so she is coming on whichever room he is in
  up_ship_away_*    the schooner lit gold, going about and running off (played once at the climax)
  up_beam           the beam on the sea in that pane once the lamp is lit
  hatch_glow        the stove's light coming up the hatch, breathing
  burner_clean      the burner mouth with the burnt stub trimmed away; wick_new, the new wick in it
  lamp_fire         the lamp's own flame once lit; lens_lit, the lens's prisms catching it, a bright band turning

All are read off the paintings on their own 480x270 grids (build_room.py), so one sheet pixel is one game pixel
(scale 2.0) and nothing leaves the grid. Writes sprites/idle/*.png and scripts/idle_life.json
({id: {name, view, sprite, position}}), which build_adventure.py lays over the rooms as pass-through props.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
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


LOW = os.path.join(SCN, 'backgrounds', 'source', 'room_low.png')     # the keeper's room at game resolution
UPPER = os.path.join(SCN, 'backgrounds', 'source', 'lamp_low.png')   # the lamp room
SIZE = (480, 270)
STOVE_BOX = (84, 184, 110, 216)      # the grate's bars, x0, y0, x1, y1 in game pixels
LAMP_BOX = (203, 108, 222, 132)      # the reading lamp's chimney and flame
HORIZON = 110                        # the sea's edge in both rooms' glass (the same painted horizon line)
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)

def save(key, name, frames, box, rate, view='room'):
    rel = f'sprites/idle/{key}.png'
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, rel), box, SIZE, frame_rate=rate, file=rel,
                                  pass_through=True)
    out[key] = {'name': name, 'view': view, 'sprite': spr, 'position': pos}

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
       'Y': (236, 206, 132, 255), 'y': (184, 150, 92, 255),
       # the lamp room's own drawings: brass, a cotton wick, a flame
       'k': (30, 24, 22, 255), 'c': (70, 52, 40, 255), 'w': (226, 218, 196, 255), 'v': (170, 160, 140, 255),
       'f': (255, 236, 170, 255), 'o': (255, 186, 84, 255), 'r': (214, 110, 40, 255),
       'F': (255, 252, 236, 255)}   # the flame's near-white core: the hottest pixels on the screen (round 15)

def draw(rows):
    """A tiny picture from rows of letters (INK; '.' is clear), one letter a game pixel."""
    w = max(len(r) for r in rows)
    b = np.zeros((len(rows), w, 4), np.uint8)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != '.':
                b[y, x] = INK[ch]
    return b

# round 22 (the Director: stage 4 "white all round her" was drawn as stage 3, and at stage 3 "I can count her sails"
# showed none to count): she is drawn by code at one size a stage, bigger and lower on the glass each time, her
# sails and hull readable from stage 3 on, and at stage 4 in the broken water, white foam round her hull, animated
INK.update({'X': (226, 240, 246, 255), 'x': (150, 182, 192, 255)})
def schooner(L, sails, foam=False, frame=0, length=None):
    """The schooner bow to the left as letter rows: a hull L pixels long (`length` shorter for her turning: the masts
    and sails close up with it), two masts, gaff sails and a jib when `sails`, the stern lantern on her deck's right
    end; `foam`: the broken water round her, her hull's lower rows under it (frame turns the spray)."""
    n = length or L
    mh = max(4, round(L * 0.62))                     # mast height above the deck
    hh = 2 if L < 16 else 3                          # hull rows under the deck
    W, Hh = n + 2, mh + 1 + hh + 1
    g = [['.'] * W for _ in range(Hh + (3 if foam else 0))]
    deck = mh
    for x in range(n):
        g[deck][x] = 'D'
    g[deck][n] = 'L'; g[deck][n + 1] = 'G'          # the stern lantern and its glow
    for i in range(hh):
        for x in range(i + 1 if i else 0, n - i):  # the bow rakes back more than the stern
            g[deck + 1 + i][x] = 'H'
    # round 24 (the panel: a stray orange pixel under her hull, stage 3 and the lit glass): her lantern's reflection
    # is drawn only at the far stages (stage 1's own frame); under a drawn hull it read as a fleck of paint
    fx, mx = round(n * 0.32), round(n * 0.66)        # fore and main masts
    for m, top in ((fx, 1), (mx, 0)):
        for y in range(top, deck):
            g[y][m] = 'M'
    if sails:
        def gaff(m, w, top):                         # a gaff sail aft of the mast, its head peaked up toward the mast
            for y in range(top + 1, deck - 1):
                reach = min(w, 1 + (y - top) * w // max(1, (deck - 2 - top) // 2 + 1))
                for x in range(m + 1, min(W - 2, m + 1 + reach)):
                    g[y][x] = 's' if x == m + 1 else 'S'
        gaff(fx, max(2, mx - fx - 1), 1)
        gaff(mx, max(2, n - mx - 2), 0)
        for y in range(2, deck - 1):                 # the jib, from the foremast's head to the bow
            for x in range(max(0, fx - (y - 1) * fx // (deck - 2)), fx):
                g[y][x] = 'S'
    rows = [''.join(r) for r in g]
    if foam:                                         # the white water: her lower hull under it, spray thrown up
        # round 23 (the panel: a thin dotted row): three rows of broken foam like the gallery's own surf (a solid
        # white crest, a broken white-and-grey row, scattered grey under it, each wider than her hull) and spray
        # thrown up at her bow and stern in white spurts that change every frame
        b = draw(rows)
        rng = np.random.RandomState(7 + frame)
        wl = deck + 2                                # the waterline: her second hull row, the rest under the foam
        P = 4                                        # the foam's reach past her ends
        out = np.zeros((b.shape[0], W + 2 * P, 4), np.uint8)
        out[:, P:P + W] = b
        x0, x1 = P, P + n                            # her hull's span in the wider frame
        for edge, (pad, p, white) in enumerate(((1, 0.97, 0.85), (3, 0.85, 0.5), (P, 0.5, 0.15))):
            y = wl + edge
            if y >= out.shape[0]:
                break
            for x in range(max(0, x0 - pad), min(out.shape[1], x1 + pad)):
                if rng.rand() < p:
                    out[y, x] = INK['X'] if rng.rand() < white else INK['x']
                elif out[y, x, 3]:                   # her hull under the water: the sea, not black
                    out[y, x] = 0
        for y in range(wl + 3, out.shape[0]):        # nothing of her drawn under the foam
            out[y, x0:x1] = np.where(out[y, x0:x1, 3:] > 0, 0, out[y, x0:x1])
        for cx in (x0 + rng.randint(0, 3), x1 - 1 - rng.randint(0, 3)):   # spray at her bow and her stern
            for k in range(3 + rng.randint(0, 3)):
                x = int(np.clip(cx + rng.randint(-2, 3), 0, out.shape[1] - 1))
                top = wl - 1 - rng.randint(0, 4 if L >= 20 else 3)
                for y in range(max(0, top), wl):
                    if out[y, x, 3] == 0 or (out[y, x, :3] == INK['H'][:3]).all():
                        out[y, x] = INK['X'] if (y - top) < 2 else INK['x']
        return out
    return draw(rows)

SIZE_OF = {2: 13, 3: 19, 4: 23}                      # her hull's length in game pixels at each stage
def stage(n, L=None):
    """The schooner nearer: n = 1 a brighter lantern with a glow, 2 her lantern over the dark line of her hull and two
    bare masts, 3 the whole ship with her sails, 4 bigger still in the broken water. Each lower and bigger."""
    if n == 1:
        b = np.zeros((7, 5, 4), np.uint8)
        b[2, 2] = LAMP; b[2, 1] = b[2, 3] = b[1, 2] = GLOW; b[3, 2] = REFLECT; b[4, 2] = REFLECT
        return bob(12, b)
    if n == 4:                                       # pitching in the white water: the foam turns every frame
        return [schooner(L or SIZE_OF[4], True, foam=True, frame=i) for i in range(12)]
    return bob(12, schooner(L or SIZE_OF[n], n >= 3))
def place(stages, sizes=None):
    """{n: (cx, bottom)} for the drawn stages 2-4 → the top-left of each frame (centred on cx, its foot on bottom)."""
    out = {}
    for n, (cx, bottom) in stages.items():
        f = stage(n, (sizes or {}).get(n))[0]
        out[n] = (cx - f.shape[1] // 2, bottom - f.shape[0])
    return out

# top-left of each stage's box in game pixels: the lantern on the horizon (y 111 in the three rooms' glass), then each
# nearer stage bigger and lower on the glass (round 22: placed by its foot, `place`); the windows' glass runs about
# x 126-170 (the keeper's room and the watch room) and 26-77 (the lamp room's left pane), down to y 141
NEAR = {2: 116, 3: 121, 4: 131}                                                 # each stage's foot on the glass
STAGES_DOWN = {0: (146, 107), 1: (144, 108), **place({n: (148, y) for n, y in NEAR.items()})}   # the keeper's room
STAGES_UP = {0: (52, 107), 1: (50, 108), **place({n: (52, y) for n, y in NEAR.items()})}        # the lamp room's pane
def lit(rows):
    return [r.replace('S', 'Y').replace('s', 'y') for r in rows]

# the payoff: the beam finds her and she goes about and runs off. Played once (loop false) while move_object carries
# her off and fades her: lit broadside, turning (her length shortening), stern-on, smaller, her lantern alone. Drawn
# at the stage she was at (round 22: the same sizes as the stages), every frame's deck on one row.
GOLD = {tuple(INK['S'][:3]): INK['Y'], tuple(INK['s'][:3]): INK['y']}
def recolour(b, table):
    b = b.copy()
    for src, dst in table.items():
        b[(b[..., :3] == src).all(-1) & (b[..., 3] > 0)] = dst
    return b
def away(n):
    """Round 23 (the panel: she shrank to nothing within 0.8 s and left a smudge): lit broadside, then going about,
    her length closing to about half as she turns stern-on, and HELD there (the sheet is played once, loop false, and
    the engine keeps its last frame up): she stays in the glass, turned, until the payoff cuts away."""
    L = SIZE_OF[n]
    # round 24 (the panel: lit at stage 2 the glass showed two bare gilt masts while the lamp_lit cutscene shows her
    # under sail): the beam finds her with her canvas set at every stage, caught gold, as the cutscene draws her
    table = GOLD
    foam = n == 4
    def ship(length=None, frame=0):
        return schooner(L, True, foam=foam, frame=frame, length=length)
    pics = [ship(), ship(frame=1)] + [ship(length=max(4, round(L * k)), frame=2 + i)
                                      for i, k in enumerate((0.82, 0.66, 0.55))]
    pics = [recolour(p, table) for p in pics]
    h, w = pics[0].shape[0], pics[0].shape[1]
    out = []
    for b in pics:
        f = np.zeros((h, w, 4), np.uint8)
        hh_, ww_ = min(h, b.shape[0]), min(w, b.shape[1])
        x = (w - ww_) // 2                            # turning about her middle, not her bow
        f[:hh_, x:x + ww_] = b[:hh_, :ww_]
        out.append(f)
    return out

# the beam, once the lamp is lit, seen from the lamp room: the light goes out over the gallery and lies on the sea,
# sweeping across the left-hand pane (x 26-78, the sea from the horizon down to the gallery rail at y 139). Round 22
# (the Director: a wedge with its tip on the horizon, darkened to an olive cone under the lit room's wash, read as a
# second schooner's sail beside the turned ship): now a flat oval of light ON the water, wider than it is tall, its
# middle a few rows under the horizon, the sea's own pixels lifted toward the lamp's gold (crests most, so the waves
# glitter in it), and a short pale streak in the haze over it. Nothing in it is darker than the sea it lies on.
# 10 frames of sweep, then 10 dark.
GLASS_UP = (27, 96, 78, 139)
BEAM_GOLD = np.array((250, 230, 170), float)
def beam(painting, glass, frames=20, sweep=10):
    """Round 23 (the panel: the oval read as a pale smudge): a clean flat ellipse on the water, two tones of the sea
    lifted toward the lamp's gold (a core and a rim), every pixel inside its outline, no speckle and no haze streak."""
    lo = np.asarray(sprites.load_rgb(painting)).astype(int)
    x0, y0, x1, y1 = glass
    crop = lo[y0:y1, x0:x1]
    h, w = crop.shape[:2]
    hz = HORIZON - y0
    cy, ry, rx = hz + 3.5, 2.6, 11.0                   # its middle three rows under the horizon, five rows tall
    out = []
    for i in range(frames):
        f = np.zeros((h, w, 4), np.uint8)
        if i < sweep:
            a = -1 + 2 * i / (sweep - 1)                                   # -1 left .. +1 right
            cx = (w - 1) / 2 + a * (w / 2 + 4)
            for y in range(h):
                for x in range(w):
                    r = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                    # polish round 2 (the reviewer: a crude two-tone pale lozenge at her stern): the light lies on the
                    # wave rows, every other row, each streak broken where a trough runs through it (the gaps moving
                    # frame to frame, so it glitters), not a solid oval
                    if r <= 1 and (int(np.floor(y - cy)) % 2 == 0) and (x + 5 * y + 3 * i) % 7 != 0:
                        k = 0.8 if r <= 0.35 else 0.52
                        c = crop[y, x] + (BEAM_GOLD - crop[y, x]) * k
                        f[y, x] = (*np.clip(np.round(c / 8) * 8, 0, 255), 255)
        out.append(f)
    return out

# ── the lamp room's lamp ────────────────────────────────────────────────────────────────────────────────────────
# build_room.py painted out Gemini's flame and stamped a burnt stub on the burner (STUB at STUB_AT); these are the
# lamp's states over it: the stub trimmed away, a new wick in its place, and the flame.
STUB_AT = (237, 119)                 # build_room.py's stub, 4x3 game pixels
STUB_BOX = (234, 116, 246, 124)      # the box the states are drawn in (x0, y0, x1, y1)
# the trimmed burner's mouth (polish round 2: the stub's pixels filled from six to the left took the lens glass's teal,
# a flat block on the burner): a brass collar in three warm values, lit on its rim, its wick slot dark down the middle
BRASS_COLLAR = ['LMML',
                'DkkD',
                'DMMD']
BRASS = {'L': (176, 140, 82), 'M': (128, 96, 52), 'D': (84, 60, 32), 'k': (22, 18, 24)}
def burner_clean():
    """The burner mouth with the stub gone: a brass collar over the stub's 4x3 pixels."""
    x0, y0, x1, y1 = STUB_BOX
    f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    sx, sy = STUB_AT
    for dy, row in enumerate(BRASS_COLLAR):
        for dx, ch in enumerate(row):
            f[sy + dy - y0, sx + dx - x0] = (*BRASS[ch], 255)
    return [f]

WICK = ['....',  # the new wick, flat cotton standing a pixel proud of the burner, in the stub's place
        '.ww.',
        'wvvw']
# Round 15: the flame read as a pale blob no brighter than the lit glass. Now a near-white core (F) three cells wide at
# its belly, yellow round it, a one-cell orange rim, and the lens's glass held a value step under it (lens_lit's cap), so
# the flame is the single brightest spot in the lamp room. Three frames: upright, leaning left, leaning right.
FLAME = [['.....o.....', '.....fo....', '....ofo....', '....fFfo...', '...ofFFfo..', '..ofFFFfo..', '..ofFFFfo..',
          '...ofFFfo..', '....ofFfo..', '....oorr...', '....kww....'],
         ['....o......', '....fo.....', '...ofo.....', '...ofFfo...', '...ofFFfo..', '..ofFFFfo..', '..ofFFFfo..',
          '...ofFFfo..', '....ofFfo..', '....oorr...', '....kww....'],
         ['......o....', '.....of....', '.....ofo...', '....ofFfo..', '...ofFFfo..', '..ofFFFfo..', '..ofFFFfo..',
          '...ofFFfo..', '....ofFfo..', '....oorr...', '....kww....']]
def wick_new():
    x0, y0, x1, y1 = STUB_BOX
    f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    b = draw(WICK)
    sx, sy = STUB_AT
    f[sy - y0 - 1:sy - y0 + 2, sx - x0:sx - x0 + 4] = b
    return [f]
FLAME_BOX = (234, 106, 245, 122)     # the flame's frames, its foot on the wick (WICK's top row at y 120-121)
def lamp_fire():
    """The lamp lit: a small bright flame on the new wick, leaning in the draught off the open lens door."""
    x0, y0, x1, y1 = FLAME_BOX
    out = []
    for i in (0, 1, 0, 2, 0, 1, 2, 0):
        f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        b = draw(FLAME[i])
        f[y1 - y0 - b.shape[0]:, :b.shape[1]] = b
        out.append(f)
    return out

LENS_BOX = (200, 26, 300, 160)       # the lens and its open door
# the lens's own outline in the box (its domed prisms, then its body and open door), so the window glass and the rain
# streaks behind the dome are not lit with it (round 14: sprite.glow ringed them, a warm outline round the rain)
LENS_SHAPE = [(29, 0), (54, 0), (79, 54), (100, 56), (100, 134), (0, 134), (0, 56), (3, 50)]
def lens_lit(frames=10):
    """The lens catching the flame: every glass pixel (cool and bright) inside the lens's outline warmed toward
    lamp-gold, and a brighter band turning across the prisms, so the lens reads as lit and turning. Brass and the
    frame stay as painted."""
    from PIL import Image, ImageDraw
    lo = np.asarray(sprites.load_rgb(UPPER)).astype(float)
    x0, y0, x1, y1 = LENS_BOX
    crop = lo[y0:y1, x0:x1]
    lum = crop.mean(2)
    shape = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(shape).polygon(LENS_SHAPE, fill=255)
    glass = ((np.maximum(crop[..., 1], crop[..., 2]) > crop[..., 0] + 12) & (lum > 60)   # the pale green-blue glass
             & (np.asarray(shape) > 0))
    gold = np.array([255, 238, 170.0])
    cap = gold - 24                                       # a value step under the flame's yellow (round 15)
    h, w = glass.shape
    xs = np.arange(w)[None, :].repeat(h, 0)
    out = []
    for i in range(frames):
        cx = -10 + (w + 20) * i / frames
        band = np.clip(1 - np.abs(xs - cx) / 9.0, 0, 1)
        k = (0.78 + 0.2 * band)[..., None]                    # glass full of light, not tinted: the climax must read
        rgb = np.minimum(crop * (1 - k) + gold * k * (0.72 + 0.28 * lum[..., None] / 255), cap)
        f = np.zeros((h, w, 4), np.uint8)
        f[glass, :3] = np.clip(np.round(rgb[glass] / 8) * 8, 0, 255).astype(np.uint8)   # palette steps, not a gradient
        f[glass, 3] = 255
        out.append(f)
    return out

def lens_fixed():
    """Lit but standing still (lit before the clockwork is wound; round 21, the Director: it read as a flat khaki
    wash): the glass takes a duller amber than the turning lens's gold and only part of it (k 0.5, no band), and its
    values are pulled apart around their middle, so the prisms' dark edges show. Light, but plainly not the mark."""
    from PIL import Image, ImageDraw
    lo = np.asarray(sprites.load_rgb(UPPER)).astype(float)
    x0, y0, x1, y1 = LENS_BOX
    crop = lo[y0:y1, x0:x1]
    lum = crop.mean(2)
    shape = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(shape).polygon(LENS_SHAPE, fill=255)
    glass = ((np.maximum(crop[..., 1], crop[..., 2]) > crop[..., 0] + 12) & (lum > 60) & (np.asarray(shape) > 0))
    amber = np.array([226, 184, 104.0])
    k = 0.5
    rgb = crop * (1 - k) + amber * k * (0.55 + 0.45 * lum[..., None] / 255)
    mid = rgb[glass].mean(0)
    rgb = np.clip(mid + (rgb - mid) * 1.45, 0, 255)
    # round 23 (the panel: the mask was speckled, scattered gold pixels and a dotted outline where the glow ringed
    # every island of glass): solid within LENS_SHAPE, as the turning lens reads; what isn't glass (the brass bars,
    # the burner's dark behind them) is the painting's own pixel with a little of the amber in it, so the sprite is
    # one piece and its glow rings only the lens's outline; it is drawn on the floor layer (build_adventure.py), under
    # the lamp's own burner and flame sprites, so the painting's unlit burner in it never covers the flame
    inside = np.asarray(shape) > 0
    rest = inside & ~glass
    rgb[rest] = crop[rest] * 0.82 + amber * 0.18
    f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    f[inside, :3] = np.clip(np.round(rgb[inside] / 8) * 8, 0, 255).astype(np.uint8)
    f[inside, 3] = 255
    return [f]

HATCH_BOX = (66, 218, 200, 258)      # the hatch, lit from the stove below

# ── the watch room, halfway up (backgrounds/source/watch_room_low.png) ─────────────────────────────────────────────
WATCH = os.path.join(SCN, 'backgrounds', 'source', 'watch_room_low.png')
# in its arched window, on its horizon (y 111, as the keeper's room's: round 22 measured the stages 4-7 pixels low)
STAGES_WATCH = {0: (146, 107), 1: (144, 108), **place({n: (148, y) for n, y in NEAR.items()})}
WELL_BOX = (323, 212, 452, 258)       # the stairwell in the floor, lit from the stove two floors down

NEEDLE_BOX = (270, 84, 279, 100)      # the barometer's dial round its needle (the needle is column 274, rows 86-98)
def needle(gusts=(4, 6, 13)):
    """The painted needle, and on a gust its top three pixels a column right (the bottom half stays on its hub): the
    dial face under the old top is the face's own colour beside it. Mostly still; it shivers on the gust frames."""
    lo = np.asarray(sprites.load_rgb(WATCH)).astype(np.uint8)
    x0, y0, x1, y1 = NEEDLE_BOX
    still = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    still[..., :3] = lo[y0:y1, x0:x1]
    still[..., 3] = 255
    shiver = still.copy()
    nx = 274 - x0
    for y in range(86, 89):
        shiver[y - y0, nx, :3] = lo[y, 272]          # the face beside the needle
        shiver[y - y0, nx + 1, :3] = lo[y, 274]      # the needle's own dark, a column right
    return [shiver if i in gusts else still for i in range(18)]

MOTH_BOX = (266, 146, 300, 166)       # over the spare chimneys' mouths in the crate (tops at about y 159)
MOTH_PATH = [(10, 11), (12, 9), (15, 10), (18, 13), (17, 15), (14, 16), (12, 14), (9, 12), (12, 11), (16, 12),
             (19, 15), (16, 16), (13, 15), (11, 13)]          # a jittery loop, bumping the glass at the bottom of each pass
MOTH = ((222, 212, 184, 255), (150, 140, 118, 255))   # pale, so it reads against the dark wall
def moth():
    """A moth two pixels wide, its wings open and shut on alternate frames, batting round the chimneys."""
    x0, y0, x1, y1 = MOTH_BOX
    out = []
    for i, (x, y) in enumerate(MOTH_PATH):
        f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        f[y, x] = MOTH[0]
        if i % 2 == 0:
            f[y, x + 1] = MOTH[0]; f[y - 1, x - 1] = MOTH[1]; f[y - 1, x + 2] = MOTH[1]   # wings up
        else:
            f[y, x + 1] = MOTH[1]                                                       # wings shut
        out.append(f)
    return out

# ── the gallery, outside (backgrounds/source/gallery_low.png) ────────────────────────────────────────────────────
GALLERY = os.path.join(SCN, 'backgrounds', 'source', 'gallery_low.png')
# out over the open sea past the rail (horizon y 137), coming on toward the ledge's white water (x 330-480) and kept
# above the rail's top, which runs down from y 141 at x 232 to y 156 at x 330 (round 22: stage 4 at the ledge's surf)
# round 23 (the panel: stage 4 sat on the horizon well left of the surf): at stage 4 she is over the ledge's own
# breaking water at its west end (x 350-380, y 145-153), behind the rocks' foot, and bigger out here than through the
# windows' glass (SIZE_GAL)
SIZE_GAL = {4: 29}
STAGES_GAL = {0: (230, 133), 1: (228, 134), **place({2: (262, 142), 3: (288, 145), 4: (364, 152)}, SIZE_GAL)}
SPRAY_BOX = (330, 136, 480, 172)      # the sea breaking white on Halfmoon Ledge
# Round 11: the first gulls were five-pixel flecks the size of the rain; these are drawn at a 15- and an 11-pixel span
# with dark wingtips, in the open sky on the lantern's side of the rail where nothing else moves (the schooner's
# stages ride lower, at y 126-133), and the box is 20 game pixels (40 units) tall, so the Look is easy to hit.
GULLS_BOX = (268, 82, 312, 102)       # x0, y0, x1, y1: open sky between the door's frame and the far rail post
INK.update({'W': (226, 232, 238, 255), 'g': (140, 148, 162, 255), 'K': (30, 34, 44, 255)})
GULL = [['K.............K',                                               # wings up (body on row 4)
         'KW...........WK',
         '.WW.........WW.',
         '..WWW.....WWW..',
         '....WWgWgWW....',
         '......WKW......',
         '...............'],
        ['...............',                                               # level, the tips dipped a pixel
         '...............',                                               # (round 12: a straight line read as rain)
         '...............',
         '...............',
         '.WWWWWgWgWWWWW.',
         'K.....WKW.....K',
         '...............'],
        ['...............',                                               # wings down
         '...............',
         '...............',
         '...............',
         '...WWWgWgWWW...',
         '.WWW..WKW..WWW.',
         'KK...........KK']]
GULL_FAR = [['K.........K', '.W.......W.', '..WW...WW..', '....WgW....', '.....K.....', '...........'],
            ['...........', '...........', '...........', '.WWWWgWWWW.', 'K....K....K', '...........'],
            ['...........', '...........', '...........', '..WWWgWWW..', '.W...K...W.', 'K.........K']]
def gulls():
    """Two gulls hanging on the gale in place: wings working (up, level, down, level), each lifted and dropped a pixel
    by the gusts, the far one smaller, higher and a beat behind."""
    x0, y0, x1, y1 = GULLS_BOX
    out = []
    for i in range(8):
        f = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        for rows, (gx, gy), lag in ((GULL, (2, 8), 0), (GULL_FAR, (29, 2), 1)):
            b = draw(rows[(0, 1, 2, 1)[(i + lag) % 4]])
            dy = (0, 0, 1, 1, 1, 0, -1, -1)[(i + 3 * lag) % 8]
            f[gy + dy:gy + dy + b.shape[0], gx:gx + b.shape[1]] = np.where(b[..., 3:] > 0, b,
                                                                          f[gy + dy:gy + dy + b.shape[0], gx:gx + b.shape[1]])
        out.append(f)
    return out

out = {}
save('stove_fire', 'Stove fire', sprites.pulse(LOW, STOVE_BOX, frames=8, amount=0.3, tint=(255, 170, 90),
                                               threshold=110), STOVE_BOX, 4)
save('lamp_flame', 'Lamp flame', sprites.flicker(LOW, LAMP_BOX, pattern='mmnmmommnmmomnmmmpmm', amount=0.25,
                                                 threshold=150, tint=(255, 220, 150)), LAMP_BOX, 7)
for prefix, stages, view in (('', STAGES_DOWN, 'room'), ('up_', STAGES_UP, 'lamp_room')):
    save(f'{prefix}schooner_light', 'Schooner lantern', lantern(), stages[0], 3, view)
    for n in (1, 2, 3, 4):
        save(f'{prefix}schooner_light_{n}', 'Schooner', stage(n), stages[n], 3, view)
for n in range(5):
    save(f'w_schooner_light{"_" + str(n) if n else ""}', 'Schooner lantern' if not n else 'Schooner',
         lantern() if not n else stage(n), STAGES_WATCH[n], 3, 'watch_room')
    save(f'g_schooner_light{"_" + str(n) if n else ""}', 'Schooner lantern' if not n else 'Schooner',
         lantern() if not n else stage(n, SIZE_GAL.get(n)), STAGES_GAL[n], 3, 'gallery')
save('well_glow', 'Stairwell glow', sprites.pulse(WATCH, WELL_BOX, frames=8, amount=0.16, tint=(255, 170, 90),
                                                 threshold=150), WELL_BOX, 4, 'watch_room')
save('baro_needle', 'Barometer needle', needle(), NEEDLE_BOX, 6, 'watch_room')
save('crate_moth', 'A moth', moth(), MOTH_BOX, 8, 'watch_room')
save('g_gulls', 'Gulls', gulls(), GULLS_BOX, 4, 'gallery')
save('ledge_spray', 'Surf on the ledge', sprites.pulse(GALLERY, SPRAY_BOX, frames=10, amount=0.4,
                                                      tint=(236, 248, 255), threshold=150), SPRAY_BOX, 5, 'gallery')
save('up_beam', 'The beam on the sea', beam(UPPER, GLASS_UP), GLASS_UP, 6, 'lamp_room')   # under the ship (listed first)
for n in (4, 3, 2):
    save(f'up_ship_away_{n}', 'The schooner going about', away(n), STAGES_UP[n], 2, 'lamp_room')
save('hatch_glow', 'Hatch glow', sprites.pulse(UPPER, HATCH_BOX, frames=8, amount=0.14, tint=(255, 170, 90),
                                               threshold=150), HATCH_BOX, 4, 'lamp_room')
save('burner_clean', 'Burner', burner_clean(), STUB_BOX, 0, 'lamp_room')
save('wick_new', 'New wick', wick_new(), STUB_BOX, 0, 'lamp_room')
save('lens_lit', 'The lens, lit', lens_lit(), LENS_BOX, 8, 'lamp_room')
save('lens_fixed', 'The lens, lit and still', lens_fixed(), LENS_BOX, 0, 'lamp_room')
save('lamp_fire', 'The lamp flame', lamp_fire(), FLAME_BOX, 8, 'lamp_room')
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
