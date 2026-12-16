#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: stand-in sounds, music and voices from code (tools/sfx.py recipes, tools/chiptune.py songs). Run from
anywhere:

    python3 scenarios/halfmoon-ledge/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects and chimes about -18 LUFS,
footsteps -24, the storm bed -30 (under the music), music -22, and a wordless murmur at -16 (voices) in
audio/voice/standin/ for each of lines.py's voiced lines that has no recording yet. build_scenario.py
wires each file in as soon as it exists; real recordings replace them (the voices by exact text, voices.json).
Needs NumPy and ffmpeg.
"""
import os, sys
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
import sfx, chiptune
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)

SR = sfx.SR
def rumble(secs=3.5, seed=0):
    """Thunder far off: low brown noise that rolls in, cracks once and rolls away."""
    r = np.random.default_rng(seed)
    x = sfx.noise(secs, 30, 260, 'brown')
    tt = sfx.t(secs)
    env = np.clip(tt / 0.25, 0, 1) * np.exp(-tt / (secs * 0.35)) * (0.7 + 0.3 * np.sin(2 * np.pi * 1.7 * tt + r.random()))
    return sfx.norm(x * env)

def crackle(secs, rate=5.0, seed=4):
    """A stove's fire: small dry clicks at random, never regular."""
    r = np.random.default_rng(seed)
    n = int(secs * SR)
    out = np.zeros(n)
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2))):
        s = int(t0 * SR)
        if s >= n - 400:
            break
        click = sfx.band(r.standard_normal(300), 1500, 7000) * np.exp(-np.arange(300) / 40)
        out[s:s + 300] += click * (0.3 + 0.7 * r.random())
    return out

def pour(secs=1.8):
    """Kerosene from a tap into a can: a glugging stream that rises in pitch as the can fills."""
    tt = sfx.t(secs)
    stream = sfx.noise(secs, 300, 3000) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * tt) ** 2)
    f = 180 + 220 * tt / secs
    glug = np.sin(2 * np.pi * np.cumsum(f) / SR) * (np.sin(2 * np.pi * 5.5 * tt) > 0.6)
    env = np.clip(tt / 0.05, 0, 1) * np.clip((secs - tt) / 0.15, 0, 1)
    return sfx.norm((stream + 0.5 * glug) * env)

def iron_steps(n=9, gap=0.42):
    """Boots going up an iron spiral stair, each step a little farther away."""
    out = np.zeros(int((n * gap + 0.8) * SR))
    for i in range(n):
        step = sfx.clank(pitch=0.55 + 0.03 * (i % 3), secs=0.5) * 0.5
        s = int(i * gap * SR)
        g = 1.0 - 0.75 * i / n
        out[s:s + len(step)] += sfx.band(step, 120, 3000 - 200 * i) * g
    return sfx.norm(out)

def whoomph(secs=1.4):
    """A big lamp catching: a soft rush of air and a low swell of flame."""
    tt = sfx.t(secs)
    rush = sfx.noise(secs, 200, 2500) * np.clip(tt / 0.08, 0, 1) * np.exp(-tt / 0.45)
    body = np.sin(2 * np.pi * np.cumsum(70 + 30 * np.exp(-tt / 0.2)) / SR) * np.exp(-tt / 0.6)
    return sfx.norm(rush + 0.6 * body)

def boom(secs=2.6):
    """Forty gallons of kerosene going up at once."""
    tt = sfx.t(secs)
    blast = sfx.noise(secs, 40, 5000, 'brown') * np.exp(-tt / 0.5)
    roar = sfx.noise(secs, 300, 3000) * np.clip(tt / 0.1, 0, 1) * np.exp(-tt / 1.2) * 0.5
    return sfx.norm(blast + roar)

def hiss(secs=0.9):
    """The last of the steam off a matchbox on hot iron: a soft hiss that thins out and stops."""
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 2500, 9000) * np.clip(tt / 0.04, 0, 1) * np.exp(-tt / 0.3))

def thump(secs=0.6):
    """A heavy cat landing on floorboards."""
    tt = sfx.t(secs)
    body = np.sin(2 * np.pi * np.cumsum(90 + 60 * np.exp(-tt / 0.03)) / SR) * np.exp(-tt / 0.09)
    return sfx.norm(body + 0.3 * sfx.noise(secs, 300, 2500) * np.exp(-tt / 0.02))

def grumble(secs=0.9):
    """A big cat disturbed: a low, rough growl that rises a little and gives up."""
    tt = sfx.t(secs)
    f = 95 + 25 * np.sin(np.pi * tt / secs)
    voice = np.sin(2 * np.pi * np.cumsum(f) / SR)
    rough = 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 24 * tt))
    env = np.sin(np.pi * np.clip(tt / secs, 0, 1)) ** 1.5
    return sfx.norm(sfx.band(voice * rough + 0.2 * sfx.noise(secs, 200, 1500), 80, 1800) * env)

# the effects, each where it happens
sfx.save(grumble(), os.path.join(A, 'cat_grumble.mp3'), lufs=-20)
sfx.save(pour(), os.path.join(A, 'pour.mp3'), lufs=-20)
sfx.save(sfx.clunk(0.6), os.path.join(A, 'padlock.mp3'), lufs=-20)
sfx.save(thump(), os.path.join(A, 'cat_thump.mp3'), lufs=-19)
sfx.save(iron_steps(), os.path.join(A, 'stair_climb.mp3'), lufs=-21)
sfx.save(whoomph(), os.path.join(A, 'lamp_lit.mp3'), lufs=-20)
sfx.save(boom(), os.path.join(A, 'boom.mp3'), lufs=-17)
sfx.save(hiss(), os.path.join(A, 'hiss.mp3'), lufs=-22)

# the opening cinematic (build_scenario.py INTRO): the schooner's fog horn, a hand-pumped reed, two long blasts far off
# in the fog; and the thunderclap the opening cuts to the room on (a crack, then the roll)
def foghorn(blasts=2, secs=1.5, gap=0.45, f=146.8):
    one = int(secs * SR)
    tt = np.arange(one) / SR
    env = np.clip(tt / 0.25, 0, 1) * np.clip((secs - tt) / 0.35, 0, 1) * (0.85 + 0.15 * np.sin(2 * np.pi * 2.3 * tt))
    ph = 2 * np.pi * np.cumsum(f * (1 + 0.004 * np.sin(2 * np.pi * 5 * tt)) * (1 - 0.03 * tt / secs)) / SR
    reed = sum(np.sin(k * ph) / k ** 0.9 for k in range(1, 12))
    blast = sfx.band(reed, 90, 1400) * env
    out = np.zeros(int((blasts * (secs + gap) + 1.5) * SR))
    for i in range(blasts):
        s = int(i * (secs + gap) * SR)
        out[s:s + one] += blast * (1.0 if i == 0 else 0.92)
    return sfx.norm(sfx.distant(out))

def thunderclap(secs=3.6):
    tt = sfx.t(secs)
    crack = sfx.noise(secs, 400, 6000) * np.exp(-tt / 0.08) * 0.8
    return sfx.norm(crack + rumble(secs, seed=7))

sfx.save(foghorn(), os.path.join(A, 'intro_foghorn.mp3'), lufs=-20)

# the payoff (setting.cutscenes.lamp_lit): the schooner's bell as she goes about (the card: "I heard her bell"), a
# ship's bell rung in pairs, far off across the water
def ship_bell(pairs=2):
    strike = sfx.tone([523.0, 1243.0, 1660.0, 2350.0], 2.2, [0.9, 0.5, 0.35, 0.2], [1.0, 0.45, 0.3, 0.15])
    out = np.zeros(int((pairs * 1.1 + 2.4) * SR))
    for i in range(pairs):
        for j, g in ((0, 1.0), (0.32, 0.85)):
            s = int((i * 1.1 + j) * SR)
            out[s:s + len(strike)] += strike * g
    return sfx.norm(sfx.distant(out))
sfx.save(ship_bell(), os.path.join(A, 'ship_bell.mp3'), lufs=-23)
sfx.save(thunderclap(), os.path.join(A, 'intro_thunder.mp3'), lufs=-23)

# the chimes (setting.sounds): a pickup, a combine, a point scored, the win, a death
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([523.3, 659.3, 784.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([293.7, 370.0, 440.0, 587.3, 740.0], step=0.16, hold=1.2), os.path.join(A, 'win.mp3'), lufs=-18)
sfx.save(sfx.brass([440.0, 392.0, 349.2, 293.7], step=0.22, hold=0.9, vib=0.02), os.path.join(A, 'death.mp3'), lufs=-18)

# footsteps on the floorboards (character.footsteps): six so no two in a row sound the same
for i in range(1, 7):
    sfx.save_short(sfx.footstep('wood', variant=i), os.path.join(A, 'steps', f'wood_step_{i}.mp3'), lufs=-24)

# the room bed (a 48 s loop): rain on the window, the wind round the tower, the sea on the ledge, the stove. No thunder:
# the lightning in the window (view.particles) comes at random, and a rumble in a loop can't follow it
L = 48
tt = sfx.t(L)
rain = sfx.noise(L, 1500, 7000) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.37 * tt)) * 0.35
sea = sfx.noise(L, 40, 420, 'brown') * (0.45 + 0.55 * np.sin(2 * np.pi * tt / 8.0) ** 2) * 0.9
bed = sfx.bed(L, [rain, sfx.wind(L, 120, 900) * 0.8, sea, crackle(L) * 0.25])
sfx.save(bed, os.path.join(A, 'ambient_room.mp3'), lufs=-30, loop=True)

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

# music: a slow, rolling tune in D minor, a shanty heard through a storm (tools/chiptune.py)
song = {
    'tempo': 76, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.7, 'repeat': 2,
         'notes': 'D2:2 A2:2 D2:2 A2:2 | Bb1:2 F2:2 C2:2 G2:2 | D2:2 A2:2 Bb1:2 F2:2 | A1:2 E2:2 A1:2 C#2:2'},
        {'voice': 'harmonica', 'volume': 0.45,
         'notes': 'r:4 A4:2 D5:1 E5:1 | F5:3 E5:1 D5:2 C5:2 | D5:2 A4:2 F4:2 G4:1 A4:1 | E4:6 r:2 '
                  '| D5:2 F5:2 A5:3 G5:1 | F5:2 E5:2 D5:2 C5:2 | Bb4:2 D5:2 C5:2 A4:2 | D4:6 r:2'},
        {'voice': 'pad', 'volume': 0.25, 'repeat': 2,
         'notes': 'D3+F3+A3:8 | Bb2+D3+F3:4 C3+E3+G3:4 | D3+F3+A3:4 Bb2+D3+F3:4 | A2+C#3+E3:8'},
    ],
}
secs = chiptune.write(song, os.path.join(A, 'music_room.mp3'))

# the finale (a stand-in): the shanty's tune moved to D major, slower, harmonica over a held pad, ending on a long D
# chord. It swells in as the lamp catches (setting.music_variants on lamp_lit) and carries on under the card.
finale = {
    'tempo': 66, 'loop': False, 'loudness': -22,
    'tracks': [
        {'voice': 'pad', 'volume': 0.3,
         'notes': 'D3+F#3+A3:8 | G2+B2+D3:4 A2+C#3+E3:4 | D3+F#3+A3:4 G2+B2+D3:4 | D3+F#3+A3+D4:8'},
        {'voice': 'bass', 'volume': 0.55, 'notes': 'D2:8 | G1:4 A1:4 | D2:4 G1:4 | D2:8'},
        {'voice': 'harmonica', 'volume': 0.42,
         'notes': 'r:2 A4:1 D5:1 E5:1 F#5:3 | E5:1 D5:1 C#5:2 D5:2 A4:2 | B4:2 A4:1 G4:1 F#4:2 E4:2 | D4:8'},
    ],
}
fsecs = chiptune.write(finale, os.path.join(A, 'music_finale.mp3'))
print(f"wrote audio/: effects, chimes, footsteps, ambient_room, music_room ({secs:.1f} s), music_finale ({fsecs:.1f} s)")
