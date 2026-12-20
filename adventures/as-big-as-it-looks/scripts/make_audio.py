#!/usr/bin/env python3
"""As Big as It Looks: stand-in sound and music from code (tools/sfx.py recipes, tools/chiptune.py songs).

    python3 adventures/as-big-as-it-looks/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects about -18 LUFS, footsteps
-24, room beds -30 (under the music), music -22. No voices: the game ships with subtitles (the owner's call, Dec 16
2026: nothing spent on ElevenLabs); the progress dashboard shows what recording them would cost. Real recordings
replace these files one by one. Needs NumPy and ffmpeg.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.normpath(os.path.join(SCN, '..', '..', 'tools')))
import sfx, chiptune

A = os.path.join(SCN, 'audio')
os.makedirs(os.path.join(A, 'steps'), exist_ok=True)
SR = sfx.SR
R = np.random.default_rng(11)


def env(secs, attack, tau):
    tt = sfx.t(secs)
    return np.clip(tt / attack, 0, 1) * np.exp(-tt / tau)


def sweep(f0, f1, secs, tau):
    tt = sfx.t(secs)
    f = f0 * (f1 / f0) ** (tt / secs)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(secs, 0.004, tau)


def pop(secs=0.35):
    """A cork coming out: a hollow pop that rises."""
    return sfx.norm(sweep(300, 900, secs, 0.05) + 0.3 * sfx.noise(secs, 800, 5000) * env(secs, 0.001, 0.01))


def pinch(secs=0.5):
    """The forced-perspective pinch: a tiny 'plink' and a little rising sparkle."""
    tt = sfx.t(secs)
    pl = np.sin(2 * np.pi * 1760 * tt) * env(secs, 0.001, 0.04) + 0.5 * np.sin(2 * np.pi * 2637 * tt) * env(secs, 0.06, 0.06)
    return sfx.norm(pl + 0.4 * sweep(1200, 3200, secs, 0.15))


def shriek(secs=1.2):
    """An acorn-cap whistle: a shrill, wavering whistle with breath in it."""
    tt = sfx.t(secs)
    f = 2900 + 120 * np.sin(2 * np.pi * 9 * tt)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR)
    e = np.clip(tt / 0.04, 0, 1) * np.clip((secs - tt) / 0.15, 0, 1)
    return sfx.norm((tone + 0.25 * sfx.noise(secs, 2000, 6000)) * e)


def baa(secs=0.9, f0=210):
    """A sheep: a buzzy, wobbling bleat."""
    tt = sfx.t(secs)
    f = f0 * (1 + 0.04 * np.sin(2 * np.pi * 7 * tt)) * (1 - 0.15 * tt / secs)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    e = np.clip(tt / 0.05, 0, 1) * np.clip((secs - tt) / 0.25, 0, 1)
    return sfx.norm(sfx.band(saw * e, 300, 3000))


def cough(times=3):
    """A mouse coughing: three tiny dry coughs."""
    out = []
    for i in range(times):
        s = 0.16
        out.append(sfx.noise(s, 1500, 6000) * env(s, 0.004, 0.035) * (1 - 0.2 * i))
        out.append(np.zeros(int(0.09 * SR)))
    return sfx.norm(np.concatenate(out))


def flutter(secs=1.6):
    """A paper kite in the wind, then snagging: a papery flutter and a rustle of leaves."""
    tt = sfx.t(secs)
    rattle = sfx.noise(secs, 800, 4000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 18 * tt))) * np.clip(tt / 0.3, 0, 1)
    rattle *= np.clip((1.0 - tt) / 0.2, 0, 1)
    snag = sfx.noise(secs, 1500, 7000) * np.exp(-np.clip(tt - 1.0, 0, None) / 0.18) * (tt > 1.0)
    return sfx.norm(0.6 * rattle + snag)


def boom(secs=0.9, weight=1.0):
    """A giant's footfall: a deep thud with a little rumble."""
    tt = sfx.t(secs)
    th = np.sin(2 * np.pi * np.cumsum(38 + 40 * np.exp(-tt / 0.05)) / SR) * env(secs, 0.004, 0.18 * weight)
    return sfx.norm(th + 0.3 * sfx.noise(secs, 40, 300, 'brown') * env(secs, 0.01, 0.3))


def row(secs=1.6):
    """Rowing a walnut boat: two small dips and a trickle."""
    out = np.zeros(int(secs * SR))
    for t0 in (0.1, 0.8):
        d = sfx.noise(0.3, 500, 4000) * env(0.3, 0.02, 0.08)
        s = int(t0 * SR)
        out[s:s + len(d)] += d
    return sfx.norm(out + 0.3 * sfx.running_water(secs) * env(secs, 0.2, 0.8))


def birds(secs, seed=0, rate=0.3, lo=2400, hi=4200):
    r = np.random.default_rng(seed)
    out = np.zeros(int(secs * SR))
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2) + 2)):
        s = int(t0 * SR)
        if s >= len(out) - SR:
            break
        f = lo + (hi - lo) * r.random()
        for k in range(r.integers(2, 5)):
            d = 0.07 + 0.05 * r.random()
            tt = sfx.t(d)
            chirp = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.3 * tt / d)) / SR) * np.sin(np.pi * tt / d) ** 2
            a = s + int(k * 0.13 * SR)
            out[a:a + len(chirp)] += chirp * (0.4 + 0.6 * r.random())
    return out


def save(x, name, lufs=-18):
    sfx.save(x, os.path.join(A, f'{name}.mp3'), lufs=lufs)


save(sfx.chime(), 'item_pickup')
save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), 'combine')
save(sfx.brass([587.3, 740.0, 880.0]), 'score')
save(sfx.death_sting(), 'death')   # the platform's death sting (tools/sounds/death_sting.mp3)
save(sfx.brass([523.3, 659.3, 784.0, 1046.5, 1318.5], step=0.15, hold=1.2), 'win')
save(pinch(), 'pinch')
sfx.save_short(pop(), os.path.join(A, 'acorn_pop.mp3'), lufs=-18)   # 0.35 s: too short for the plain measure
save(sfx.knock(3, 0.2, 1.4), 'knock_small', -22)
save(sfx.clunk(), 'letterbox')
save(shriek(), 'whistle', -17)
save(baa(), 'baa')
save(baa(0.7, 250), 'baa_crunch')
save(cough(), 'cough', -20)
save(flutter(), 'kite_snag')
save(boom(), 'giant_step', -18)
save(boom(0.5, 0.6), 'giant_pad', -24)   # each of Mr. Little's steps up the lane (frame_sounds), footstep level
save(row(), 'row')
save(sfx.chime((1568.0, 2093.0, 2637.0, 3136.0), gap=0.05), 'sparkle', -20)
for i in range(4):
    sfx.save_short(sfx.footstep('concrete', i, 0.8), os.path.join(A, 'steps', f'step_{i}.mp3'), lufs=-24)

L = 40.0
brook = sfx.running_water(L) * 0.35
sfx.save(sfx.bed(L, [birds(L, 1) * 0.4, sfx.wind(L, 200, 900) * 0.25, brook]), os.path.join(A, 'ambient_lane.mp3'), lufs=-30, loop=True)
sfx.save(sfx.bed(L, [sfx.band(birds(L, 2, 0.2), None, 2500) * 0.3, sfx.wind(L, 100, 400) * 0.3]), os.path.join(A, 'ambient_hedge.mp3'), lufs=-30, loop=True)
sfx.save(sfx.bed(L, [sfx.wind(L, 150, 1500) * 0.6, birds(L, 3, 0.12, 3000, 4800) * 0.2]), os.path.join(A, 'ambient_valley.mp3'), lufs=-30, loop=True)
sfx.save(sfx.bed(L, [birds(L, 4, 0.25) * 0.35, sfx.wind(L, 200, 900) * 0.2]), os.path.join(A, 'ambient_door.mp3'), lufs=-30, loop=True)

theme = {
    'tempo': 112, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.55, 'repeat': 2,
         'notes': 'F2:1 C3:1 F2:1 C3:1 | Bb2:1 F3:1 Bb2:1 F3:1 | C3:1 G3:1 C3:1 G3:1 | F2:1 C3:1 F2:2'},
        {'voice': 'pluck', 'volume': 0.42,
         'notes': 'A4:1 C5:1 F5:2 | D5:1 F5:1 Bb5:2 | G5:1 E5:1 C5:1 E5:1 | F5:2 C5:2 '
                  '| A5:1 G5:1 F5:1 A5:1 | Bb5:1 A5:1 G5:2 | E5:1 G5:1 C6:1 Bb5:1 | A5:4'},
        {'voice': 'brush', 'volume': 0.18, 'repeat': 8, 'notes': 'x:1 x:1 x:1 x:1'},
    ],
}
s1 = chiptune.write(theme, os.path.join(A, 'music_lane.mp3'))
tiny = {
    'tempo': 132, 'loop': True, 'loudness': -23,
    'tracks': [
        {'voice': 'bell', 'volume': 0.3, 'repeat': 2,
         'notes': 'C6:0.5 E6:0.5 G6:0.5 E6:0.5 C6:1 r:1 | D6:0.5 F6:0.5 A6:0.5 F6:0.5 D6:1 r:1 | B5:0.5 D6:0.5 G6:0.5 D6:0.5 B5:1 r:1 | C6:2 G5:2'},
        {'voice': 'pluck', 'volume': 0.3, 'repeat': 2, 'notes': 'C4:2 G4:2 | D4:2 A4:2 | G3:2 D4:2 | C4:4'},
    ],
}
s2 = chiptune.write(tiny, os.path.join(A, 'music_hedge.mp3'))
finale = {
    'tempo': 76, 'loop': False, 'loudness': -22,
    'tracks': [
        {'voice': 'pad', 'volume': 0.3, 'notes': 'F2+A2+C3:4 | Bb2+D3+F3:4 | C3+E3+G3:4 | F2+A2+C3+F3:8'},
        {'voice': 'bass', 'volume': 0.5, 'notes': 'F1:4 | Bb1:4 | C2:4 | F1:8'},
        {'voice': 'brass', 'volume': 0.32, 'notes': 'C5:2 F5:2 | D5:2 Bb5:2 | G5:1 A5:1 Bb5:1 C6:1 | A5:8'},
    ],
}
s3 = chiptune.write(finale, os.path.join(A, 'music_finale.mp3'))
# ── mishaps and passages (stand-ins) ────────────────────────────────────────────────────────────────────────────────
def splash(secs=1.4):
    """In the brook: a plunge, then the water carrying her off."""
    tt = sfx.t(secs)
    hit = sfx.noise(secs, 300, 6000) * env(secs, 0.002, 0.12)
    return sfx.norm(hit + 0.5 * sfx.running_water(secs) * np.clip(tt / 0.2, 0, 1))


def whoosh(secs=0.8):
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 300, 3000) * np.sin(np.pi * np.clip(tt / secs, 0, 1)) ** 2)


def rustle(secs=1.2):
    """Leaves and twigs: crawling through the hedge (its own seed, so the beds after it never change)."""
    rr = np.random.default_rng(23)
    out = np.zeros(int(SR * secs))
    for k in range(9):
        s0 = int(SR * rr.uniform(0, secs - 0.15))
        d = sfx.noise(0.15, 1500, 7000) * env(0.15, 0.005, 0.04) * rr.uniform(0.4, 1.0)
        out[s0:s0 + len(d)] += d
    return sfx.norm(out)


def creak(secs=0.9):
    tt = sfx.t(secs)
    f = 180 + 60 * np.sin(2 * np.pi * 1.3 * tt)
    saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
    return sfx.norm(sfx.band(saw * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * tt))), 300, 2500) * env(secs, 0.05, 0.4))


save(splash(), 'splash')
save(whoosh(), 'whoosh', -20)
save(boom(0.7, 0.8), 'thud', -18)
save(sfx.buzz(1.6, 220, 0.02), 'buzz', -20)
save(rustle(), 'rustle', -20)
save(creak(), 'gate_creak', -20)
save(sfx.snap(), 'snap', -20)


print(f'wrote audio/: effects, steps, 4 beds, music_lane ({s1:.1f} s), music_hedge ({s2:.1f} s), music_finale ({s3:.1f} s)')
