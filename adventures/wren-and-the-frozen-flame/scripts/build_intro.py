#!/usr/bin/env python3
"""Wren and the Frozen Flame: the narrated opening (setting.intro_scenes, about 25 s) and the narrator's win-card bookend.

The platform standard (owner, Dec 19 2026): 20-30 s, two or three scenes that blend like a film, a few lines of back
story read by the platform's one narrator, the inciting event shown, landing on the first room. Everything in it is
the partner's story, told from the game's own words (Oda's note "Back Thursday", the others "up in the high meadow
with Oda", Cinder "the baby", "Around here, Cinder is the flint", "Your favorite. Burnt oats."); nothing new is
claimed, and the opening never shows why her flame went out (the frost-stone is the game's first puzzle).

    1. The yard at dusk (backgrounds/yard_dusk.webp, prompts/yard_dusk.txt: the win card's barn turned back to the
       evening before, doors shut, firelight in the window, one Gemini call drawn with the ending attached, on its
       grid). Oda's three grown dragons, Bramble, Thistle and Pudding, in their plaques' green, blue and gold (drawn
       here in code on the game's grid), fly off over the hills to the high meadow. Dissolves into
    2. the den that night: the den's own game pixels graded to firelight (backgrounds/intro_den_fire.webp), the hearth
       burning (sprites/hearth_fire.png) and Cinder warm in her nest; on the narrator's second line the fire dies,
       the room cross-fades to cold moonlight (backdrop intro_den_cold.webp), warm Cinder turns into cold Cinder and
       frost glints round the nest. Dissolves (the same frame: night into morning) into
    3. the den in the morning, drawn as the game opens it: cold Cinder, her smoke, the dust in the light, the frost on
       the hoard, Wren by the doors facing in, and the den's lights; it cuts onto the room and play begins.

The narrator's lines are captions wired to clips (audio/voice/intro_narr_0N.mp3, win_narr.mp3) that attach on the
next run once recorded. Sounds are stand-ins made here with tools/sfx.py. Idempotent: run it after apply_art.py.

    python3 adventures/wren-and-the-frozen-flame/scripts/build_intro.py
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '../../../tools')))
import numpy as np
from PIL import Image
from advkit import pixgrid as P
import sfx

PATH = os.path.join(SCN, 'adventure.json')
GAME = (480, 270)


def rel(p):
    return os.path.join(SCN, p)


def have(p):
    return os.path.exists(rel(p))


def NV(clip):
    """The narrator's take for a line once installed: audio/voice/<clip>.mp3."""
    p = f'audio/voice/{clip}.mp3'
    return p if have(p) else None


def NARR(clip, text, **kw):
    v = NV(clip)
    return {'text': text, **({'voice': v} if v else {}), **kw}


INTRO_LINES = [   # (clip, text): the narrator batch reads the same words
    ('intro_narr_01', "Master Oda's dragon farm. A cold night in spring."),
    ('intro_narr_02', "Oda took the grown dragons up to the high meadow, and left her apprentice, Wren, in charge."),
    ('intro_narr_03', "One dragon stayed home: Cinder, the baby. Cinder is the barn's fire."),
    ('intro_narr_04', "Sometime before dawn, the fire went out."),
    ('intro_narr_05', "Wren didn't know yet. She was busy burning the oats. The rest is up to you."),
]
WIN_NARR = ('win_narr', "And that is how Wren thawed a dragon before Thursday. Thank you for minding the barn.")
NL = [NARR(c, t) for c, t in INTRO_LINES]


# ── pictures: the den at night, by fire and cold, graded per game pixel (never resampled) ─────────────────────────
def night_dens():
    low = np.asarray(Image.open(rel('backgrounds/source/den_low.png')).convert('RGB')).astype(float) / 255
    h, w = low.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = low @ [0.3, 0.59, 0.11]
    # firelight: the room sunk to night blue, then a warm pool round the hearth (its fire sits at 322, 196) and on the nest
    night = lum[..., None] * np.array([0.26, 0.30, 0.52]) + low * 0.16
    glow = np.exp(-(((xx - 322) / 150.0) ** 2 + ((yy - 190) / 95.0) ** 2))
    fire = night + low * glow[..., None] * np.array([1.05, 0.70, 0.38]) * 0.95
    # cold: no fire, a little more blue, the roof's chinks letting the moon in where the morning beams fall
    cold = lum[..., None] * np.array([0.20, 0.25, 0.46]) + low * 0.10
    for name, img in (('intro_den_fire', fire), ('intro_den_cold', cold)):
        q = (np.clip(img, 0, 1) * 255).round().astype(np.uint8)
        P.save(P.upscale(q, 4), rel(f'backgrounds/{name}.webp'))
        print(f'wrote backgrounds/{name}.webp')


# ── sprites: Oda's three grown dragons in flight, drawn on the game's grid ───────────────────────────────────────
DRAGON = [   # facing right; o outline, b body, l belly, w wing, h horn
    ['.....oo.........',
     '....owwo........',
     '....owwwo.......',
     '.....owwwo...oo.',
     'oo....owwo..obho',
     '.oo.oobbbbooobbo',
     '..oobbbbbbbbbbo.',
     '....olllllllo...',
     '.....oo...oo....',
     '................'],
    ['................',
     '................',
     '................',
     '.............oo.',
     'oo..........obho',
     '.oo.oobbbbooobbo',
     '..oobbbbbbbbbbo.',
     '....owwwwllllo..',
     '.....owwwo.oo...',
     '......owo.......'],
]
COLOURS = [   # the plaques' eggs: Bramble green, Thistle blue, Pudding gold (a little dimmed for the dusk)
    {'b': (74, 132, 66), 'l': (160, 182, 104), 'w': (46, 94, 56)},
    {'b': (70, 106, 182), 'l': (146, 172, 214), 'w': (48, 72, 136)},
    {'b': (200, 160, 58), 'l': (232, 210, 132), 'w': (150, 112, 40)},
]


def dragons():
    fw, fh = len(DRAGON[0][0]), len(DRAGON[0])
    im = Image.new('RGBA', (fw * 2, fh * 3), (0, 0, 0, 0))
    px = im.load()
    for r, col in enumerate(COLOURS):
        pal = {'o': (26, 20, 38), 'h': (222, 212, 184), **col}
        for c, frame in enumerate(DRAGON):
            for y, row in enumerate(frame):
                for x, ch in enumerate(row):
                    if ch != '.':
                        px[c * fw + x, r * fh + y] = (*pal[ch], 255)
    im.save(rel('sprites/intro_dragons.png'))
    # Wren's shadow under her in the landing shot, as the engine draws it (character.shadow: 52x10, rgba(30,20,25,0.7) at 0.75)
    sh = Image.new('RGBA', (52, 10), (0, 0, 0, 0))
    from PIL import ImageDraw
    ImageDraw.Draw(sh).ellipse((0, 0, 51, 9), fill=(30, 20, 25, round(255 * 0.7 * 0.75)))
    sh.save(rel('sprites/intro_wren_shadow.png'))
    print('wrote sprites/intro_dragons.png, sprites/intro_wren_shadow.png')
    return fw, fh


# ── stand-in sounds ───────────────────────────────────────────────────────────────────────────────────────────
def audio():
    SR = sfx.SR
    # the night: a soft wind and crickets, a 20 s loop
    secs = 20
    bed = sfx.wind(secs, 90, 700) * 0.6
    chirp = np.concatenate([np.sin(2 * np.pi * 4300 * sfx.t(0.022)) * np.hanning(int(0.022 * SR)), np.zeros(int(0.012 * SR))] * 3)
    rng = np.random.default_rng(3)
    s = 0.3
    while s < secs - 0.2:
        bed += sfx.at(chirp, s, secs, gain=0.10 * (0.6 + 0.4 * rng.random()))
        s += 0.6 + 0.7 * rng.random()
    sfx.save(bed, rel('audio/intro_night.mp3'), lufs=-27, loop=True)
    # three dragons' wings, beating away over the hills
    wings = np.zeros(int(6.0 * SR))
    for d, start, rate in ((0, 0.0, 2.1), (1, 0.6, 2.4), (2, 1.3, 1.9)):
        k = 0
        while True:
            at = start + k / rate
            if at > 5.5:
                break
            far = max(0.0, 1 - (at - start) / 4.6)
            flap = sfx.noise(0.2, 60, 500) * np.sin(np.pi * np.linspace(0, 1, int(0.2 * SR))) ** 2
            i = int(at * SR)
            wings[i:i + len(flap)] += flap[:len(wings) - i] * far
            k += 1
    sfx.save(wings, rel('audio/intro_wings.mp3'), lufs=-23)
    # the hearth: a low roar and pops, fading as the fire dies
    secs = 6.0
    roar = sfx.noise(secs, 70, 500, 'brown') * 0.5
    for _ in range(26):
        at = rng.random() * (secs - 0.3)
        pop = sfx.noise(0.03, 1500, 7000) * np.linspace(1, 0, int(0.03 * SR)) * (0.4 + 0.6 * rng.random())
        i = int(at * SR)
        roar[i:i + len(pop)] += pop
    roar *= np.clip((secs - sfx.t(secs)) / 1.0, 0, 1)
    sfx.save(roar, rel('audio/intro_crackle.mp3'), lufs=-25)
    # the flame going out: a soft whump and a hiss of embers
    n = 1.8
    whump = np.sin(2 * np.pi * np.cumsum(38 + 50 * sfx.decay(n, 0.08)) / SR) * sfx.decay(n, 0.22)
    out = whump + sfx.noise(n, 2500, 9000) * sfx.decay(n, 0.5) * 0.25
    sfx.save(out, rel('audio/intro_fire_out.mp3'), lufs=-18)
    print('wrote audio/intro_night.mp3, intro_wings.mp3, intro_crackle.mp3, intro_fire_out.mp3')


# ── the scenes ───────────────────────────────────────────────────────────────────────────────────────────────
def scenes(d, fw, fh):
    objs = {o['id']: o for o in d['objects']}
    den = next(v for v in d['views'] if v['id'] == 'den')

    def obj_sprite(oid, **kw):
        o = objs[oid]
        sp = o['sprite']
        cols = sp.get('columns', 1)
        return {'file': sp['file'], 'frame_width': sp['frame_width'], 'frame_height': sp['frame_height'], 'columns': cols,
                'frame_rate': sp.get('frame_rate', 0), 'scale': sp.get('scale', 2.0),
                'at': [o['position']['x'], o['position']['y']],
                **({'filter': sp['filter']} if sp.get('filter') not in (None, 'none') else {}), **kw}

    # 1. the yard at dusk: the three grown dragons fly off to the high meadow
    flights = []
    for row, (frm, to, delay, rate) in enumerate((((392, 128), (1010, 214), 2.6, 5),
                                                    ((372, 150), (1010, 248), 3.3, 6),
                                                    ((400, 112), (1010, 186), 4.0, 4))):
        flights.append({'file': 'sprites/intro_dragons.png', 'frame_width': fw, 'frame_height': fh, 'columns': 2, 'rows': 3,
                        'row': row, 'frame_rate': rate, 'scale': 2.0, 'at': list(frm),
                        'move': {'to': list(to), 'seconds': 6.2}, 'bob': {'amount': 3, 'period': 1.3 + 0.2 * row},
                        'delay': delay, 'fade': 0.5})
    yard = {
        'background': 'backgrounds/yard_dusk.webp',
        'fade_in': 2.5,
        'loop': 'audio/intro_night.mp3',
        'camera': {'from': {'zoom': 1.0}, 'to': {'zoom': 1.05, 'x': 16, 'y': -6}, 'seconds': 11},
        'sprites': flights,
        'sounds': [{'file': 'audio/intro_wings.mp3', 'delay': 2.6, 'volume': 0.7}],
        'effects': [
            # smoke off the chimney (the den's hearth, still lit) and the first stars
            {'type': 'particles', 'motion': 'rise', 'area': [396, 0, 28, 96], 'count': 8, 'color': [196, 196, 214],
             'size': 6, 'alpha': 0.35, 'speed': 12},
            {'type': 'particles', 'motion': 'twinkle', 'area': [470, 0, 490, 110], 'count': 10, 'color': [240, 240, 255],
             'size': 2, 'alpha': 0.8},
        ],
        'lines': [{**NL[0], 'pause': 1.2}, {**NL[1], 'pause': 0.5}],
        'hold': 10.4, 'tail': 0.4,
        'transition': 'dissolve', 'transition_seconds': 1.5,
    }

    # 2. the den that night: the fire dies on the narrator's second line
    fire = obj_sprite('hearth_fire')
    night = {
        'background': 'backgrounds/intro_den_fire.webp',
        'loop': 'audio/intro_night.mp3',
        'camera': {'from': {'zoom': 1.06, 'x': 20, 'y': 10}, 'to': {'zoom': 1.1, 'x': -24, 'y': 16}, 'seconds': 10},
        'sprites': [
            {**fire, 'until_cue': 'line:2', 'fade': 1.0},
            {**obj_sprite('cinder_warm'), 'filter': 'brightness(0.92) saturate(0.95)', 'until_cue': 'line:2', 'fade': 2.2},
            {**obj_sprite('cinder_cold'), 'filter': 'brightness(0.4) saturate(0.55)', 'cue': 'line:2', 'delay': 0.2,
             'fade': 2.2},
        ],
        'sounds': [{'file': 'audio/intro_crackle.mp3', 'delay': 0, 'volume': 0.8},
                   {'file': 'audio/intro_fire_out.mp3', 'cue': 'line:2', 'volume': 0.5}],
        'effects': [
            {'type': 'backdrop', 'image': 'backgrounds/intro_den_cold.webp', 'from': 0, 'to': 1, 'seconds': 2.4,
             'cue': 'line:2'},
            # the impact: the flame puffs out (a small shake), the last embers spark, and frost glints round the nest
            {'type': 'shake', 'amount': 3, 'cue': 'line:2', 'until': 0.45},
            {'type': 'sparks', 'at': [644, 512], 'color': [255, 170, 80], 'every': 20, 'cue': 'line:2', 'until': 0.5},
            {'type': 'particles', 'motion': 'rise', 'area': [604, 380, 80, 130], 'count': 10, 'color': [120, 120, 136],
             'size': 8, 'alpha': 0.5, 'speed': 18, 'cue': 'line:2', 'delay': 0.2, 'grow': 1.5},
            {'type': 'particles', 'motion': 'twinkle', 'area': [150, 470, 270, 90], 'count': 14, 'color': [206, 228, 255],
             'size': 3, 'alpha': 0.9, 'cue': 'line:2', 'delay': 1.0, 'fade_in': 1.5},
        ],
        'lines': [{**NL[2], 'pause': 0.6}, {**NL[3], 'pause': 0.9}],
        'hold': 8.6, 'tail': 1.1,
        # the same frame, night into morning
        'transition': 'dissolve', 'transition_seconds': 1.8,
    }

    # 3. the den in the morning, as the game opens it
    hero = d['character']
    idle = hero['sprite_sets']['idle']
    start = den['character']
    dirs = idle['directions']
    # the game draws her to camera from the first frame (talk_facing "camera" with her opening lines locked), not at
    # her placement's facing: the landing shot draws her the same way, so the cut adds only the HUD
    facing = 'down' if hero.get('talk_facing') == 'camera' else start.get('facing', 'down')
    row, flip = (dirs.index('right'), True) if facing == 'left' else (dirs.index(facing), False)
    morning = {
        'background': den['background_file'],
        'loop': 'audio/ambient_room.mp3',
        'ambient_lighting': den['ambient_lighting'],
        'sprites': [obj_sprite('cinder_cold'), obj_sprite('cinder_smoke'), obj_sprite('den_dust'), obj_sprite('hoard_frost'),
                    {'file': 'sprites/intro_wren_shadow.png', 'frame_width': 52, 'frame_height': 10, 'columns': 1,
                     'frame_rate': 0, 'scale': 1, 'at': [start['x'], start['y'] + 3]},
                    {'file': idle['file'], 'frame_width': idle['frame_width'], 'frame_height': idle['frame_height'],
                     'columns': idle['columns'], 'rows': idle.get('rows', 1), 'row': row, 'frame_rate': idle.get('frame_rate', 2),
                     'scale': idle['scale'], 'at': [start['x'], start['y']], **({'flip': True} if flip else {})}],
        'lines': [{**NL[4], 'pause': 0.7}],
        'hold': 5.4, 'tail': 0.4,
        'transition': 'cut',
    }
    return [yard, night, morning]


def win_bookend(d):
    """The narrator closes the win card after Wren's own words: an epilogue part with narrator: true."""
    clip, text = WIN_NARR
    v = NV(clip)
    part = {'text': text, 'narrator': True, **({'voice': v} if v else {})}

    def walk(x):
        if isinstance(x, dict):
            if x.get('type') == 'game_over' and x.get('result') == 'win':
                x['epilogue'] = [p for p in x.get('epilogue', []) if not p.get('narrator')] + [part]
            for v_ in x.values():
                walk(v_)
        elif isinstance(x, list):
            for v_ in x:
                walk(v_)
    walk(d)



def death_voices(d):
    """The narrator reads every death card (owner, Dec 18 2026): a lose card's voice is audio/voice/death_<title>.mp3
    once its take is installed (scripts/narrator_takes.json; the clip names docs/voice/narrator_batch.json gives)."""
    def walk(x):
        if isinstance(x, dict):
            if x.get('type') == 'game_over' and x.get('result') == 'lose' and x.get('title'):
                v = NV('death_' + re.sub(r'[^a-z0-9]+', '_', x['title'].lower().replace("'", '')).strip('_'))
                if v:
                    x['voice'] = v
            for v_ in x.values():
                walk(v_)
        elif isinstance(x, list):
            for v_ in x:
                walk(v_)
    walk(d)

if __name__ == '__main__':
    night_dens()
    fw, fh = dragons()
    audio()
    with open(PATH, encoding='utf-8') as f:
        d = json.load(f)
    d['setting']['intro_title'] = False
    d['setting']['intro_scenes'] = scenes(d, fw, fh)
    win_bookend(d)
    death_voices(d)
    with open(PATH, 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print('wrote adventure.json: setting.intro_scenes (3 scenes), the narrator on the win card')
