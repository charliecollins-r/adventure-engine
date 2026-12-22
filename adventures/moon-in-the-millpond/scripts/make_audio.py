#!/usr/bin/env python3
"""The Moon Fell in the Millpond: stand-in sounds, music and voices from code (tools/sfx.py recipes, tools/chiptune.py songs). Run from
anywhere:

    python3 adventures/moon-in-the-millpond/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects and chimes about -18 LUFS,
footsteps -24, the pond, mill, garden and race beds -21 (played at 0.35: about -30 as heard, under the music), music -22, and a wordless murmur at -16 (voices) in
audio/voice/standin/ for each of lines.py's voiced lines that has no recording yet. build_adventure.py
wires each file in as soon as it exists; real recordings replace them (the voices by exact text, voices.json).
Needs NumPy and ffmpeg.
"""
import os, sys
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
import sfx, chiptune
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)

SR = sfx.SR


def env_ad(secs, a, tau):
    tt = sfx.t(secs)
    return np.clip(tt / a, 0, 1) * np.exp(-np.maximum(tt - a, 0) / tau)


def hic(secs=0.35):
    """The Moon's hiccup: a small, round, surprised 'hup', a vowel that jumps up and stops."""
    tt = sfx.t(secs)
    f = 260 + 140 * np.clip(tt / 0.05, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    v = sum(np.sin(k * ph) / k for k in range(1, 8))
    return sfx.norm(sfx.band(v, 200, 1800) * env_ad(secs, 0.01, 0.06))


def plop(secs=0.5, pitch=1.0):
    """Something small into water: a quick rising bubble and a splash of droplets."""
    tt = sfx.t(secs)
    bub = np.sin(2 * np.pi * np.cumsum(500 * pitch + 900 * pitch * np.clip(tt / 0.06, 0, 1)) / SR) * env_ad(secs, 0.002, 0.04)
    spl = sfx.noise(secs, 1500, 7000) * env_ad(secs, 0.004, 0.09) * 0.5
    return sfx.norm(bub + spl)


def sploosh(secs=2.2):
    """A girl going into deep water: a big splash, then bubbles going down."""
    tt = sfx.t(secs)
    big = sfx.noise(secs, 200, 6000) * env_ad(secs, 0.01, 0.35)
    r = np.random.default_rng(3)
    bubbles = sum(sfx.at(plop(0.3, 0.6 + 0.6 * r.random()), 0.5 + 1.4 * r.random(), secs, gain=0.4) for _ in range(9))
    return sfx.norm(big + sfx.band(bubbles, 100, 2500))


def fill(secs=1.4):
    """A bucket dipped and filled: water rushing in, the pitch rising."""
    tt = sfx.t(secs)
    rush = sfx.noise(secs, 300, 4000) * np.clip(tt / 0.1, 0, 1) * np.clip((secs - tt) / 0.3, 0, 1)
    glug = np.sin(2 * np.pi * np.cumsum(220 + 260 * tt / secs) / SR) * (np.sin(2 * np.pi * 6 * tt) > 0.5)
    return sfx.norm(rush + 0.4 * glug)


def gulp(secs=0.6):
    """A heron swallowing a minnow: a wet click and a long low gulp."""
    tt = sfx.t(secs)
    click = sfx.noise(secs, 2000, 8000) * env_ad(secs, 0.001, 0.01)
    down = np.sin(2 * np.pi * np.cumsum(300 * np.exp(-tt / 0.2) + 90) / SR) * env_ad(secs, 0.05, 0.15)
    return sfx.norm(click * 0.5 + sfx.band(down, 80, 1200))


def slurp(secs=0.9):
    """The Moon taking a spoonful of honey: a slow, sticky slurp and a satisfied 'mm'."""
    tt = sfx.t(secs)
    s = sfx.noise(secs, 800, 5000) * np.sin(np.pi * np.clip(tt / 0.5, 0, 1)) * (tt < 0.5)
    mm = np.sin(2 * np.pi * np.cumsum(180 - 20 * tt) / SR) * np.clip((tt - 0.5) / 0.05, 0, 1) * np.exp(-np.maximum(tt - 0.5, 0) / 0.2)
    return sfx.norm(s * 0.6 + mm)


def sneeze(secs=1.4):
    """A big old man's sneeze: a rising 'ah... ah...', then the CHOO."""
    tt = sfx.t(secs)
    f = 150 + 120 * np.clip(tt / 0.9, 0, 1)
    ph = 2 * np.pi * np.cumsum(f) / SR
    ah = sfx.band(sum(np.sin(k * ph) / k for k in range(1, 10)), 200, 2000)
    ah *= ((np.sin(np.pi * np.clip(tt / 0.4, 0, 1)) ** 2) * 0.4 + (np.sin(np.pi * np.clip((tt - 0.45) / 0.45, 0, 1)) ** 2) * 0.6)
    choo = sfx.noise(secs, 600, 7000) * env_ad(secs, 0.005, 0.12) * (tt > 0.95)
    return sfx.norm(ah * 0.6 + choo)


def snore(secs=1.6):
    """One long snore: a rough low drone in, a wheeze out."""
    tt = sfx.t(secs)
    inn = np.sin(2 * np.pi * np.cumsum(np.full(len(tt), 70.0)) / SR) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 30 * tt)))
    inn = sfx.band(inn, 60, 900) * np.sin(np.pi * np.clip(tt / 0.9, 0, 1))
    out = sfx.noise(secs, 400, 2500) * np.sin(np.pi * np.clip((tt - 0.95) / 0.6, 0, 1)) * 0.3
    return sfx.norm(inn + out)


def grate(secs=1.6):
    """Stale bread on a nutmeg grater: quick dry rasps."""
    return sfx.rasp(strokes=6, rate=4.0)[:int(secs * SR)]


def croak(pitch=1.0, secs=0.35):
    """A frog's croak: a buzzy, wooden note."""
    tt = sfx.t(secs)
    f = 160 * pitch
    v = np.sign(np.sin(2 * np.pi * f * tt)) * (0.5 + 0.5 * np.sin(2 * np.pi * 38 * tt))
    return sfx.norm(sfx.band(v, 120, 1600) * env_ad(secs, 0.01, secs / 2))


def frog_tune():
    """The frog's tune, the Rising Song's first phrase: long, short, short."""
    out = np.zeros(int(2.2 * SR))
    for start, secs in ((0.0, 0.8), (0.95, 0.3), (1.4, 0.3)):
        c = croak(1.0, secs)
        out[int(start * SR):int(start * SR) + len(c)] += c
    return sfx.norm(out)


def hum_note(secs, f=294.0):
    """The Moon humming one note of the Rising Song: a soft, round, wordless tone."""
    tt = sfx.t(secs)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5 * tt))) / SR
    v = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    return sfx.norm(v * np.clip(tt / 0.04, 0, 1) * np.clip((secs - tt) / 0.08, 0, 1))


def rise(secs=4.5):
    """The Moon rising: a slow swell of shimmering bells and air."""
    tt = sfx.t(secs)
    air = sfx.noise(secs, 2000, 9000) * np.sin(np.pi * tt / secs) * 0.3
    bells = sum(sfx.at(sfx.chime((f, f * 1.5), gap=0.05), s, secs, gain=0.5)
                for s, f in ((0.2, 784.0), (0.9, 987.8), (1.6, 1174.7), (2.3, 1568.0), (3.0, 1975.5)))
    return sfx.norm(air + bells)


def grass_step(variant=0):
    """A soft footstep in damp grass: a brush of blades, no knock."""
    r = np.random.default_rng(200 + variant)
    secs = 0.22
    tt = sfx.t(secs)
    x = sfx.band(r.standard_normal(len(tt)), 400 + 80 * variant, 3500) * env_ad(secs, 0.02, 0.05)
    return sfx.norm(x)


# the effects, each where it happens
sfx.save_short(hic(), os.path.join(A, 'hic.mp3'), lufs=-13)
sfx.save(sploosh(), os.path.join(A, 'sploosh.mp3'), lufs=-18)
sfx.save(fill(), os.path.join(A, 'fill.mp3'), lufs=-20)
sfx.save(plop(0.6), os.path.join(A, 'splash_small.mp3'), lufs=-20)
sfx.save(gulp(), os.path.join(A, 'gulp.mp3'), lufs=-20)
sfx.save(slurp(), os.path.join(A, 'slurp.mp3'), lufs=-20)
sfx.save(sneeze(), os.path.join(A, 'sneeze.mp3'), lufs=-18)
sfx.save(snore(), os.path.join(A, 'snore.mp3'), lufs=-18)
sfx.save(grate(), os.path.join(A, 'grate.mp3'), lufs=-20)
sfx.save(croak(1.0, 0.4), os.path.join(A, 'croak.mp3'), lufs=-21)
sfx.save(sfx.knock(times=2, gap=0.09, pitch=1.6), os.path.join(A, 'clack.mp3'), lufs=-21)
sfx.save(frog_tune(), os.path.join(A, 'frog_tune.mp3'), lufs=-20)
sfx.save(hum_note(0.7), os.path.join(A, 'hum_long.mp3'), lufs=-20)
sfx.save_short(hum_note(0.25, 330.0), os.path.join(A, 'hum_short.mp3'), lufs=-20)   # a keypad key's note: too short for save's meter
sfx.save(rise(), os.path.join(A, 'rise.mp3'), lufs=-18)


# the dangers (Dec 17 2026): a groan of old wood as a warning, and each death's own sound
def creak(secs=1.1, pitch=1.0):
    """Old wood taking weight: a slow, rough, falling groan."""
    tt = sfx.t(secs)
    f = 95 * pitch * (1 + 0.25 * np.sin(2 * np.pi * 1.3 * tt)) * np.linspace(1.15, 0.85, len(tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    v = sum(np.sign(np.sin(k * ph)) / k ** 1.5 for k in range(1, 6))
    grain = 0.5 + 0.5 * (np.sin(2 * np.pi * 31 * tt) > 0)
    return sfx.norm(sfx.band(v * grain, 120, 2400) * np.sin(np.pi * tt / secs))


def then_splash(first, delay, secs):
    """A sound, then the big splash `delay` seconds in (secs long enough for both: at() wraps)."""
    return sfx.norm(sfx.at(first, 0.0, secs) + sfx.at(sploosh(2.2), delay, secs, gain=0.9))


sfx.save(creak(), os.path.join(A, 'creak.mp3'), lufs=-20)
sfx.save(then_splash(sfx.norm(creak(0.5, 1.4) + sfx.snap(0.5)), 0.55, 3.0), os.path.join(A, 'planks.mp3'), lufs=-18)
sfx.save(then_splash(creak(1.6, 0.7), 1.2, 3.6), os.path.join(A, 'wheel_turn.mp3'), lufs=-18)
sfx.save(then_splash(sfx.knock(times=2, gap=0.09, pitch=1.6), 0.45, 3.0), os.path.join(A, 'heron_strike.mp3'), lufs=-18)
sfx.save(sfx.norm(sfx.at(snore(1.0), 0.0, 3.0) + sfx.at(sfx.slam(1.8), 1.0, 3.0, gain=0.8)), os.path.join(A, 'roar.mp3'),
         lufs=-18)

# the chimes (setting.sounds): a pickup, a combine, a point scored, the win, a death
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.chime((1568.0, 2093.0), gap=0.06), os.path.join(A, 'score.mp3'), lufs=-19)
sfx.save(sfx.brass([392.0, 493.9, 587.3, 784.0, 987.8], step=0.16, hold=1.2), os.path.join(A, 'win.mp3'), lufs=-18)
sfx.save(sfx.death_sting([392.0, 349.2, 311.1, 261.6]), os.path.join(A, 'death.mp3'), lufs=-18)

# footsteps: damp grass on the bank, boards in the mill; six each so no two in a row sound the same
for i in range(1, 7):
    sfx.save_short(grass_step(i), os.path.join(A, 'steps', f'grass_step_{i}.mp3'), lufs=-26)
    sfx.save_short(sfx.footstep('wood', variant=i), os.path.join(A, 'steps', f'wood_step_{i}.mp3'), lufs=-24)

# the pond bed (a 48 s loop): frogs in the reeds, crickets, the pond lapping, the willow in a breath of wind
L = 48
tt = sfx.t(L)
r = np.random.default_rng(7)
frogs = sum(sfx.at(croak(0.8 + 0.5 * r.random(), 0.2 + 0.2 * r.random()), r.random() * (L - 1), L, gain=0.25 + 0.3 * r.random())
            for _ in range(40))
crickets = sfx.band(np.sin(2 * np.pi * 4200 * tt) * (np.sin(2 * np.pi * 28 * tt) > 0.3) * (np.sin(2 * np.pi * 0.7 * tt) > -0.2), 3000, 6000) * 0.12
lap = sfx.noise(L, 80, 700, 'brown') * (0.5 + 0.5 * np.sin(2 * np.pi * tt / 5.0) ** 2) * 0.5
bed = sfx.bed(L, [sfx.distant(frogs), crickets, lap, sfx.wind(L, 200, 1200) * 0.3])
sfx.save(bed, os.path.join(A, 'ambient_pond.mp3'), lufs=-21, loop=True)

# the mill bed: the banked fire, the old man snoring now and then, the wheel creaking once
crackle = np.zeros(int(L * SR))
for t0 in np.cumsum(r.exponential(1 / 4.0, int(L * 8))):
    s = int(t0 * SR)
    if s >= len(crackle) - 300:
        break
    crackle[s:s + 300] += sfx.band(r.standard_normal(300), 1500, 7000) * np.exp(-np.arange(300) / 40) * (0.3 + 0.7 * r.random())
mill = sfx.bed(L, [crackle * 0.3, sfx.noise(L, 40, 300, 'brown') * 0.25,
                   *[sfx.at(snore(), s, L, gain=0.35) for s in (6.0, 15.0, 27.0, 38.0)]])
sfx.save(mill, os.path.join(A, 'ambient_mill.mp3'), lufs=-21, loop=True)

# ── the bee garden and the mill race (Dec 17 2026, two more screens) ───────────────────────────────────────────
def hoot(secs=1.6):
    """A tawny owl: 'hoo', a breath, then a long wavering 'hoo-oo-oo'."""
    out = np.zeros(int(secs * SR))
    for start, length, f in ((0.0, 0.32, 410.0), (0.62, 0.85, 395.0)):
        tt = sfx.t(length)
        fr = f * (1 + 0.03 * np.sin(2 * np.pi * 9 * tt) * (tt > 0.2))
        v = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.clip(tt / 0.05, 0, 1) * np.clip((length - tt) / 0.12, 0, 1)
        out[int(start * SR):int(start * SR) + len(v)] += v
    return sfx.norm(sfx.band(out + 0.04 * sfx.noise(secs, 300, 900), 250, 1400))


def bee_hum(secs=2.6, f=196.0):
    """The bees in their skeps, woken a little: a low drowsy drone, long, short, short."""
    tt = sfx.t(secs)
    gate = np.zeros(len(tt))
    for start, length in ((0.0, 1.1), (1.3, 0.4), (1.85, 0.4)):
        gate += np.clip((tt - start) / 0.08, 0, 1) * np.clip((start + length - tt) / 0.12, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.01 * np.sin(2 * np.pi * 6 * tt))) / SR
    v = sum(np.sign(np.sin(k * ph)) / k ** 1.4 for k in range(1, 5)) * (0.7 + 0.3 * np.sin(2 * np.pi * 31 * tt))
    return sfx.norm(sfx.band(v, 120, 1400) * gate)


sfx.save(hoot(), os.path.join(A, 'hoot.mp3'), lufs=-21)
sfx.save(sfx.norm(sfx.band(sfx.noise(0.45, 300, 2500), 300, 2500) * env_ad(0.45, 0.01, 0.08)
                  + sfx.at(sfx.band(sfx.noise(0.3, 300, 2500), 300, 2500) * env_ad(0.3, 0.01, 0.06), 0.18, 0.45)),
         os.path.join(A, 'huff.mp3'), lufs=-22)                     # a hedgehog's huff: two short puffs
sfx.save(bee_hum(), os.path.join(A, 'bee_hum.mp3'), lufs=-20)
sfx.save(then_splash(sfx.norm(creak(0.5, 1.6) + sfx.snap(0.5) * 0.5), 0.5, 3.0), os.path.join(A, 'slip.mp3'), lufs=-18)

# the garden bed: crickets in the lawn, the pond's frogs far off over the hedge, an owl now and then, the bees
# murmuring in their sleep, a breath of wind in the apple tree
gb = sfx.bed(L, [crickets * 1.2, sfx.distant(sfx.distant(frogs)) * 0.7, sfx.wind(L, 250, 1600) * 0.35,
                 *[sfx.at(hoot(), s, L, gain=0.22, far=True) for s in (9.0, 31.0)],
                 sfx.band(sfx.noise(L, 150, 400, 'brown'), 150, 400) * 0.08])
sfx.save(gb, os.path.join(A, 'ambient_garden.mp3'), lufs=-21, loop=True)

# the race bed: the race running hard past the sluice, the weir's white water, crickets in the far bank's grass
rush = sfx.running_water(L) * 0.9 + sfx.noise(L, 60, 500, 'brown') * (0.8 + 0.2 * np.sin(2 * np.pi * tt / 6.0)) * 0.6
rb = sfx.bed(L, [rush, sfx.band(sfx.noise(L, 1500, 9000), 1500, 9000) * 0.12, crickets * 0.6])
sfx.save(rb, os.path.join(A, 'ambient_race.mp3'), lufs=-21, loop=True)

def murmur(text, seed=0):
    """A stand-in voice: a hummed, wordless murmur with syllables, about as long as the line takes to say, so the
    sequence that waits for it is paced like the real take. Never mistaken for words."""
    r = np.random.default_rng(seed)
    secs = max(1.0, 0.85 * reading_seconds(text))
    n = int(secs * sfx.SR)
    t = np.arange(n) / sfx.SR
    f0 = 118 * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t + 6 * r.random())) * np.linspace(1.06, 0.9, n)
    ph = 2 * np.pi * np.cumsum(f0) / sfx.SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    syl = max(2, round(secs * 4.0))
    centres = (np.arange(syl) + 0.5 + 0.25 * (r.random(syl) - 0.5)) * secs / syl
    env = sum(np.exp(-0.5 * ((t - c) / (0.32 * secs / syl)) ** 2) for c in centres)
    mix = np.interp(t, centres, r.random(syl))                 # each syllable its own vowel colour
    out = (sfx.band(src, 220, 900) * (1 - 0.6 * mix) + sfx.band(src, 900, 2600) * (0.3 + 0.6 * mix)) * env
    return sfx.norm(out)

for i, (clip, text) in enumerate(STANDIN.items()):
    standin = os.path.join(SCN, STANDIN_DIR, f'{clip}.mp3')
    if os.path.exists(os.path.join(A, 'voice', f'{clip}.mp3')):     # recorded: the murmur is no longer needed
        if os.path.exists(standin):
            os.remove(standin)
        continue
    sfx.save(murmur(text, i), standin, lufs=-16)

# music: a slow lullaby waltz in G, music-box and soft pad (tools/chiptune.py), and the finale cue as she rises
song = {
    'tempo': 84, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.55, 'repeat': 2,
         'notes': 'G2:3 | D2:3 | E2:3 | B1:3 | C2:3 | G2:3 | A2:3 | D2:3'},
        {'voice': 'bell', 'volume': 0.4,
         'notes': 'D5:2 B4:1 | A4:2 G4:1 | E4:2 G4:1 | B4:3 | C5:2 E5:1 | D5:2 B4:1 | A4:2 F#4:1 | A4:3 '
                  '| D5:2 B4:1 | A4:2 G4:1 | E4:2 G4:1 | B4:3 | C5:2 A4:1 | G4:2 F#4:1 | G4:3 | r:3'},
        {'voice': 'pad', 'volume': 0.22, 'repeat': 2,
         'notes': 'G3+B3+D4:3 | D3+F#3+A3:3 | E3+G3+B3:3 | B2+D3+F#3:3 | C3+E3+G3:3 | G3+B3+D4:3 | A3+C4+E4:3 | D3+F#3+A3:3'},
    ],
}
secs = chiptune.write(song, os.path.join(A, 'music_pond.mp3'))
finale = {
    'tempo': 72, 'loop': False, 'loudness': -20,
    'tracks': [
        {'voice': 'pad', 'volume': 0.35, 'notes': 'G3+B3+D4:4 | C4+E4+G4:4 | D4+F#4+A4:4 | G3+B3+D4+G4:8'},
        {'voice': 'bell', 'volume': 0.45, 'notes': 'D5:1 G5:1 B5:2 | C6:1 B5:1 G5:2 | A5:1 F#5:1 D5:2 | G5:8'},
        {'voice': 'bass', 'volume': 0.5, 'notes': 'G2:4 | C2:4 | D2:4 | G1:8'},
    ],
}
fsecs = chiptune.write(finale, os.path.join(A, 'music_rise.mp3'))
print(f"wrote audio/: effects, chimes, footsteps, ambient_pond, ambient_mill, ambient_garden, ambient_race, music_pond ({secs:.1f} s), music_rise ({fsecs:.1f} s)")
