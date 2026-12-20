#!/usr/bin/env python3
"""Follow the Water: stand-in sounds, music and voices from code (tools/sfx.py recipes, tools/chiptune.py songs). Run
from anywhere:

    python3 adventures/follow-the-water/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects about -18..-21 LUFS,
footsteps -24, room beds -30 (under the music), music -22, and a wordless murmur at -16 in audio/voice/standin/ for each
of lines.py's payoff lines that has no recording yet. build_adventure.py wires each file in as soon as it exists; real
recordings replace them (voices by exact text, audio/voice/voices.json). Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
sys.path.insert(0, HERE)
import numpy as np
import sfx, chiptune
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)
SR = sfx.SR
R = np.random.default_rng(7)


def env(secs, attack, tau):
    tt = sfx.t(secs)
    return np.clip(tt / attack, 0, 1) * np.exp(-tt / tau)


def chop(secs=0.45):
    """A machete into green wood: a sharp thwack and a short woody knock."""
    tt = sfx.t(secs)
    hit = sfx.noise(secs, 1200, 7000) * env(secs, 0.002, 0.025)
    body = np.sin(2 * np.pi * np.cumsum(260 + 180 * np.exp(-tt / 0.02)) / SR) * env(secs, 0.002, 0.08)
    return sfx.norm(hit + 0.7 * body)


def catch(secs=2.2):
    """Tinder catching: a breath, a few crackles, the soft rush of flame."""
    tt = sfx.t(secs)
    breath = sfx.noise(secs, 300, 2000) * np.exp(-((tt - 0.3) / 0.18) ** 2) * 0.5
    rush = sfx.noise(secs, 150, 2500) * np.clip((tt - 0.5) / 0.6, 0, 1) * np.exp(-np.clip(tt - 1.1, 0, None) / 0.8)
    return sfx.norm(breath + rush + crackle(secs, 9, 1) * 0.6)


def crackle(secs, rate=5.0, seed=4):
    r = np.random.default_rng(seed)
    n = int(secs * SR)
    out = np.zeros(n)
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2) + 2)):
        s = int(t0 * SR)
        if s >= n - 400:
            break
        out[s:s + 300] += sfx.band(r.standard_normal(300), 1500, 7000) * np.exp(-np.arange(300) / 40) * (0.3 + 0.7 * r.random())
    return out


def boil(secs=2.4):
    """Water coming to the boil in bamboo: a hiss and small bubbles."""
    tt = sfx.t(secs)
    hiss = sfx.noise(secs, 2500, 8000) * np.clip(tt / 0.6, 0, 1) * 0.4
    bub = np.zeros(len(tt))
    for t0 in np.cumsum(R.exponential(0.06, 60)):
        s = int(t0 * SR)
        if s >= len(tt) - 800:
            break
        f = 500 + 900 * R.random()
        k = np.arange(800) / SR
        bub[s:s + 800] += np.sin(2 * np.pi * f * (1 + 3 * k) * k) * np.exp(-k / 0.01) * 0.6
    return sfx.norm((hiss + bub) * np.clip((secs - tt) / 0.3, 0, 1))


def splash(secs=0.9):
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 400, 5000) * env(secs, 0.01, 0.18) + 0.4 * sfx.running_water(secs) * env(secs, 0.05, 0.4))


def chatter(secs=1.4):
    """A capuchin: quick high squeaks and a chirr."""
    out = np.zeros(int(secs * SR))
    t0 = 0.0
    while t0 < secs - 0.2:
        d = 0.05 + 0.06 * R.random()
        k = np.arange(int(d * SR)) / SR
        f = 1800 + 900 * R.random()
        s = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.6 * np.sin(np.pi * k / d))) / SR) * np.sin(np.pi * k / d)
        i = int(t0 * SR)
        out[i:i + len(s)] += s
        t0 += d + 0.03 + 0.1 * R.random()
    return sfx.norm(sfx.band(out, 900, 6000))


def engine(secs=6.0):
    """An inboard engine coming up the river: a low putter that grows."""
    tt = sfx.t(secs)
    put = (np.sin(2 * np.pi * 9.5 * tt) > 0.2).astype(float)
    x = sfx.band(sfx.noise(secs, 60, 600, 'brown') * (0.4 + put), 50, 900)
    return sfx.norm(x * np.clip(tt / secs, 0.1, 1) ** 1.5)


def horn(secs=1.6):
    """Two short toots of a launch's horn."""
    tt = sfx.t(secs)
    f = 233.0
    tone = sum(np.sin(2 * np.pi * f * k * tt) / k for k in range(1, 8))
    gate = ((tt > 0.0) & (tt < 0.45)) | ((tt > 0.65) & (tt < 1.4))
    return sfx.norm(sfx.band(tone, 150, 3000) * sfx.band(gate.astype(float), None, 40))


def smoke_hiss(secs=2.0):
    """Green leaves on a hot fire: a long, wet hiss."""
    tt = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 2000, 9000) * np.clip(tt / 0.2, 0, 1) * np.exp(-tt / 1.2) + 0.3 * crackle(secs, 6, 3))


def leaf_step(variant):
    """A step on leaf litter and soft earth: a dull thud with a dry rustle."""
    r = np.random.default_rng(100 + variant)
    secs = 0.35
    tt = sfx.t(secs)
    thud = np.sin(2 * np.pi * np.cumsum(90 + 40 * np.exp(-tt / 0.02)) / SR) * env(secs, 0.003, 0.04)
    rustle = sfx.noise(secs, 1500 + 400 * r.random(), 7000) * env(secs, 0.01, 0.07 + 0.03 * r.random())
    return sfx.norm(0.7 * thud + 0.6 * rustle)


def birds(secs, seed=0, rate=0.35):
    """Far birdsong: little whistled phrases at random."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(secs * SR))
    for t0 in np.cumsum(r.exponential(1 / rate, int(secs * rate * 2) + 2)):
        if t0 > secs - 1.5:
            break
        notes = r.integers(2, 6)
        base = 1800 + 1600 * r.random()
        t1 = t0
        for _ in range(notes):
            d = 0.06 + 0.12 * r.random()
            k = np.arange(int(d * SR)) / SR
            f = base * (1 + 0.3 * (r.random() - 0.5)) * (1 + 0.15 * np.sin(np.pi * k / d))
            s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * k / d) ** 2
            i = int(t1 * SR)
            out[i:i + len(s)] += s * (0.3 + 0.5 * r.random())
            t1 += d + 0.04
    return out


def insects(secs, f=4200, rate=31):
    tt = sfx.t(secs)
    return sfx.band(sfx.noise(secs, f - 600, f + 600) * (0.5 + 0.5 * np.sin(2 * np.pi * rate * tt)) *
                    (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * tt)), f - 900, f + 900)


def howler(secs, at=12.0):
    """Howler monkeys a long way off: a deep, rising and falling roar."""
    out = np.zeros(int(secs * SR))
    d = 3.0
    k = sfx.t(d)
    f = 110 + 40 * np.sin(np.pi * k / d)
    s = sfx.band(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) + 0.4 * sfx.noise(d, 100, 1500), 120, 1200) * np.sin(np.pi * k / d) ** 2
    i = int(at * SR)
    s = sfx.distant(s)[:len(out) - i]
    out[i:i + len(s)] += s
    return out


# the effects, each where it happens
for name, x, lufs in [('chop', chop(), -19), ('fire_catch', catch(), -20), ('boil', boil(), -21), ('splash', splash(), -21),
                      ('monkey', chatter(), -20), ('engine', engine(), -21), ('horn', horn(), -18),
                      ('smoke_hiss', smoke_hiss(), -21)]:
    sfx.save(x, os.path.join(A, f'{name}.mp3'), lufs=lufs)

# the chimes (setting.sounds)
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([587.3, 740.0, 880.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([392.0, 493.9, 587.3, 784.0, 987.8], step=0.16, hold=1.2), os.path.join(A, 'win.mp3'), lufs=-18)
sfx.save(sfx.death_sting([440.0, 392.0, 349.2, 293.7]), os.path.join(A, 'death.mp3'), lufs=-18)

def recorded_steps(path, n=6):
    """Footsteps cut from one recording (audio/steps/source/jungle_steps.mp3: boots on wet leaf litter, an ElevenLabs
    sound effect, Dec 19 2026, the owner wanted a real jungle step): each step from its onset, 0.45 s, the n with the
    most even loudness."""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 's.f32')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '1', '-ar', str(sfx.SR), '-f', 'f32le', wav], check=True)
        x = np.fromfile(wav, '<f4').astype(np.float64)
    win = int(sfx.SR * 0.01)
    env = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, 'same'))
    thr, gap, on, i = env.max() * 0.18, int(sfx.SR * 0.3), [], 0
    while i < len(env):
        if env[i] > thr:
            on.append(i); i += gap
        else:
            i += 1
    cuts = [x[max(0, o - int(0.02 * sfx.SR)):o + int(0.45 * sfx.SR)] for o in on]
    cuts = [c * np.linspace(1, 0, len(c)) ** 0.5 for c in cuts if len(c) > int(0.3 * sfx.SR)]
    peaks = np.array([np.abs(c).max() for c in cuts])
    keep = np.argsort(np.abs(peaks - np.median(peaks)))[:n]
    return [cuts[k] for k in sorted(keep)]


STEPS_SRC = os.path.join(A, 'steps', 'source', 'jungle_steps.mp3')
steps = recorded_steps(STEPS_SRC) if os.path.exists(STEPS_SRC) else [leaf_step(i) for i in range(1, 7)]
for i, st in enumerate(steps, 1):
    sfx.save_short(st, os.path.join(A, 'steps', f'leaf_step_{i}.mp3'), lufs=-24)

# room beds (40 s loops): insects and birds everywhere, water where there is water
L = 40
jungle = [insects(L) * 0.25, insects(L, 6100, 47) * 0.12, birds(L, 1) * 0.35, sfx.wind(L, 200, 900) * 0.25]
sfx.save(sfx.bed(L, jungle + [howler(L)]), os.path.join(A, 'ambient_jungle.mp3'), lufs=-30, loop=True)
sfx.save(sfx.bed(L, jungle + [sfx.running_water(L) * 0.8]), os.path.join(A, 'ambient_creek.mp3'), lufs=-30, loop=True)
sfx.save(sfx.bed(L, [birds(L, 2) * 0.25, sfx.noise(L, 80, 2500, 'brown') * 1.2]), os.path.join(A, 'ambient_falls.mp3'), lufs=-28, loop=True)
cave = np.zeros(int(L * SR))
for t0 in np.cumsum(R.exponential(1.3, 60)):
    if t0 > L - 1:
        break
    d = sfx.drip(0.8 + 0.5 * R.random())
    i = int(t0 * SR)
    cave[i:i + len(d)] += d[:len(cave) - i] * (0.3 + 0.6 * R.random())
sfx.save(sfx.bed(L, [cave, sfx.running_water(L) * 0.4, sfx.wind(L, 60, 300) * 0.4]), os.path.join(A, 'ambient_cave.mp3'), lufs=-30, loop=True)
river = sfx.noise(L, 60, 900, 'brown') * (0.7 + 0.3 * np.sin(2 * np.pi * sfx.t(L) / 7.0))
sfx.save(sfx.bed(L, [river, birds(L, 3, 0.25) * 0.3, insects(L) * 0.15]), os.path.join(A, 'ambient_river.mp3'), lufs=-30, loop=True)


def murmur(text, seed=0):
    """A stand-in voice: a hummed, wordless murmur about as long as the line, so a sequence that waits for it is paced
    like the real take. Never mistaken for words."""
    r = np.random.default_rng(seed)
    secs = max(1.0, 0.85 * reading_seconds(text))
    n = int(secs * SR)
    t = np.arange(n) / SR
    f0 = 196 * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t + 6 * r.random())) * np.linspace(1.06, 0.9, n)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    syl = max(2, round(secs * 4.0))
    centres = (np.arange(syl) + 0.5 + 0.25 * (r.random(syl) - 0.5)) * secs / syl
    e = sum(np.exp(-0.5 * ((t - c) / (0.32 * secs / syl)) ** 2) for c in centres)
    mix = np.interp(t, centres, r.random(syl))
    return sfx.norm((sfx.band(src, 260, 1000) * (1 - 0.6 * mix) + sfx.band(src, 1000, 2800) * (0.3 + 0.6 * mix)) * e)


for i, (clip, text) in enumerate(STANDIN.items()):
    standin = os.path.join(SCN, STANDIN_DIR, f'{clip}.mp3')
    if os.path.exists(os.path.join(A, 'voice', f'{clip}.mp3')):
        if os.path.exists(standin):
            os.remove(standin)
        continue
    sfx.save(murmur(text, i), standin, lufs=-16)

# music: a light marimba-like tune in G, pluck over a walking bass and soft brushes (the jungle theme)
theme = {
    'tempo': 96, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.6, 'repeat': 2,
         'notes': 'G2:2 D3:2 G2:2 B2:2 | C3:2 G2:2 C3:2 E3:2 | A2:2 E3:2 D3:2 F#2:2 | G2:2 D3:2 G2:4'},
        {'voice': 'pluck', 'volume': 0.42,
         'notes': 'B4:1 D5:1 G5:2 F#5:1 E5:1 D5:2 | E5:1 G5:1 C6:2 B5:1 A5:1 G5:2 | A5:1 G5:1 F#5:1 E5:1 D5:2 A4:2 '
                  '| B4:2 D5:2 G4:4 | D5:1 E5:1 G5:2 B5:2 A5:2 | G5:1 E5:1 C5:2 E5:2 G5:2 | F#5:2 A5:2 D5:2 C5:2 | B4:4 G4:4'},
        {'voice': 'brush', 'volume': 0.2, 'repeat': 8, 'notes': 'x:1 x:1 x:1 x:1 x:1 x:1 x:1 x:1'},
    ],
}
# the recorded jungle theme (audio/music/area_jungle.mp3, Dec 19 2026) replaces this one; it is written only without it
s1 = 0.0 if os.path.exists(os.path.join(A, 'music', 'area_jungle.mp3')) else chiptune.write(theme, os.path.join(A, 'music_jungle.mp3'))
cave_song = {
    'tempo': 60, 'loop': True, 'loudness': -24,
    'tracks': [
        {'voice': 'pad', 'volume': 0.3, 'notes': 'E2+B2:8 | C2+G2:8 | D2+A2:8 | E2+B2:8'},
        {'voice': 'bell', 'volume': 0.25, 'notes': 'r:2 B4:2 r:2 G4:2 | r:4 E5:4 | r:2 A4:2 r:2 F#4:2 | r:4 E4:4'},
    ],
}
s2 = chiptune.write(cave_song, os.path.join(A, 'music_cave.mp3'))
finale = {
    'tempo': 84, 'loop': False, 'loudness': -22,
    'tracks': [
        {'voice': 'pad', 'volume': 0.3, 'notes': 'G2+B2+D3:8 | C3+E3+G3:8 | D3+F#3+A3:8 | G2+B2+D3+G3:8'},
        {'voice': 'bass', 'volume': 0.5, 'notes': 'G2:8 | C2:8 | D2:8 | G1:8'},
        {'voice': 'pluck', 'volume': 0.42,
         'notes': 'D5:2 G5:2 B5:3 A5:1 | G5:2 E5:2 C5:4 | D5:2 F#5:2 A5:3 C6:1 | B5:8'},
    ],
}
s3 = chiptune.write(finale, os.path.join(A, 'music_finale.mp3'))
# ── round 7 (Dec 19 2026): the side views' own beds and the ruin stair's stone. Kept at the end of the file with their
# own random generator, so nothing above draws a different number and every earlier sound stays byte for byte.
R7 = np.random.default_rng(19)


def stone_tumble(secs=1.8):
    """A carved block bouncing down a stone stair: low knocks, each a little softer and closer together, and grit."""
    out = np.zeros(int(secs * SR))
    t0, gap, amp = 0.0, 0.32, 1.0
    while t0 < secs - 0.35 and amp > 0.15:
        f = 95 + 50 * R7.random()
        k = sfx.t(0.35)
        knock = sfx.tone([f, f * 2.7, f * 5.1], 0.35, [0.09, 0.04, 0.02], [1, 0.45, 0.2])
        grit = sfx.noise(0.35, 900, 6000) * np.exp(-k / 0.03) * 0.5
        i = int(t0 * SR)
        n = min(len(knock), len(out) - i)
        out[i:i + n] += (knock + grit)[:n] * amp
        t0 += gap * (0.8 + 0.4 * R7.random())
        gap *= 0.82
        amp *= 0.8
    return sfx.norm(out)


def frogs(secs, rate=1.6):
    """Frogs on still water: short pulsed croaks, low and high, here and there."""
    out = np.zeros(int(secs * SR))
    for t0 in np.cumsum(R7.exponential(1 / rate, int(secs * rate * 2) + 2)):
        if t0 > secs - 0.6:
            break
        d = 0.18 + 0.25 * R7.random()
        f = (180 if R7.random() < 0.5 else 520) * (0.85 + 0.3 * R7.random())
        k = sfx.t(d)
        pulse = (np.sin(2 * np.pi * (18 + 14 * R7.random()) * k) > 0).astype(float)
        c = sfx.band(np.sign(np.sin(2 * np.pi * f * k)) * pulse, 120, 2500) * np.sin(np.pi * k / d)
        i = int(t0 * SR)
        out[i:i + len(c)] += c[:len(out) - i] * (0.25 + 0.6 * R7.random())
    return out


def pot_fire(secs):
    """A small fire under an iron pot: a soft flame rush, crackles, and now and then a thick bubble from the pot."""
    flame = sfx.noise(secs, 120, 1400, 'brown') * (0.6 + 0.4 * np.sin(2 * np.pi * sfx.t(secs) / 5.3)) * 0.5
    bub = np.zeros(int(secs * SR))
    for t0 in np.cumsum(R7.exponential(0.9, int(secs * 2))):
        if t0 > secs - 0.2:
            break
        f = 160 + 140 * R7.random()
        k = np.arange(2400) / SR
        i = int(t0 * SR)
        b = np.sin(2 * np.pi * f * (1 + 2 * k) * k) * np.exp(-k / 0.025)
        bub[i:i + len(b)] += b[:len(bub) - i] * 0.5
    return flame + crackle(secs, 4.0, 9) * 0.9 + bub


L7 = 40
quiet = [insects(L7) * 0.2, birds(L7, 5, 0.2) * 0.3]
# the swath: wind across the open lane, the canopy hissing, fewer birds
sfx.save(sfx.bed(L7, [sfx.wind(L7, 250, 2200) * 0.9, birds(L7, 6, 0.15) * 0.25, insects(L7, 5200, 23) * 0.08]),
         os.path.join(A, 'ambient_swath.mp3'), lufs=-30, loop=True)
# the chicle grove: Tito's pot fire close by, the jungle behind it
sfx.save(sfx.bed(L7, [pot_fire(L7) * 0.8, *quiet]), os.path.join(A, 'ambient_chicle.mp3'), lufs=-30, loop=True)
# the old reservoir: frogs and insects on still water
sfx.save(sfx.bed(L7, [frogs(L7) * 0.8, insects(L7, 3600, 27) * 0.3, birds(L7, 7, 0.12) * 0.2]),
         os.path.join(A, 'ambient_aguada.mp3'), lufs=-30, loop=True)
# the ruin: a hush among the stones, a slow wind, a bird or two, cicadas
sfx.save(sfx.bed(L7, [sfx.wind(L7, 120, 700) * 0.5, birds(L7, 8, 0.18) * 0.35, insects(L7, 4800, 37) * 0.22]),
         os.path.join(A, 'ambient_ruin.mp3'), lufs=-30, loop=True)
sfx.save(stone_tumble(), os.path.join(A, 'stone_tumble.mp3'), lufs=-18)

# ── round 11 (Dec 20 2026): the gully crossing's beats (owner: "needs to be dramatically improved"), each where it
# happens: her boots in the mud going down, the liana creaking under her weight, a wade over the stones, the mud and
# roots giving as she hauls over the far lip. Their own generator, at the end, so nothing above changes.
R11 = np.random.default_rng(1120)


def squelch(secs=0.55):
    """A boot pulling out of wet mud: a low sucking pop with a wet, falling body."""
    tt = sfx.t(secs)
    f = 180 * np.exp(-tt / 0.12) + 60
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(secs, 0.01, 0.12)
    wet = sfx.noise(secs, 200, 1800) * env(secs, 0.02, 0.09)
    pop = sfx.noise(secs, 600, 3000) * env(secs, 0.001, 0.012)
    return sfx.norm(body + 0.6 * wet + 0.5 * pop)


def creak(secs=1.0, groans=2):
    """A green liana taking weight: slow rubbing groans, rough and woody."""
    out = np.zeros(int(secs * SR))
    for i in range(groans):
        d = secs / groans
        tt = sfx.t(d)
        f = 140 + 90 * tt / d + 15 * R11.random()
        tone = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.4 + np.sin(2 * np.pi * np.cumsum(f * 2.02) / SR)
        rasp = sfx.noise(d, 300, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * tt))
        e = np.sin(np.pi * tt / d) ** 2
        seg = (tone * 0.5 + rasp * 0.5) * e
        j = int(i * d * SR)
        out[j:j + len(seg)] += seg[:len(out) - j]
    return sfx.norm(out)


def wade(secs=1.4, steps=3):
    """Boots through a shallow stream: a slosh per step and the water running past."""
    out = 0.35 * sfx.running_water(secs) * env(secs, 0.1, 1.2)
    for i in range(steps):
        x = sfx.noise(0.35, 350, 4500) * env(0.35, 0.01, 0.08)
        j = int((0.1 + i * secs / steps) * SR)
        out[j:j + len(x)] += x[:len(out) - j]
    return sfx.norm(out)


def scramble(secs=0.9):
    """Roots and clods giving under her as she hauls over the lip: a scrape, a crumble and a thump."""
    tt = sfx.t(secs)
    scrape = sfx.noise(secs, 500, 3500) * np.clip(tt / 0.05, 0, 1) * np.exp(-tt / 0.3)
    crumbs = np.zeros_like(tt)
    for _ in range(9):
        j = int(R11.random() * 0.6 * SR)
        k = sfx.noise(0.05, 1200, 6000) * env(0.05, 0.001, 0.01)
        crumbs[j:j + len(k)] += k * R11.random()
    thump = np.sin(2 * np.pi * 70 * tt) * env(secs, 0.002, 0.08)
    i = int(0.5 * SR)
    thump = np.concatenate([np.zeros(i), thump[:len(tt) - i]])
    return sfx.norm(0.5 * scrape + crumbs + 0.8 * thump)


def howler_roar(secs=1.6):
    """The ridge's howlers close by (their roar frame plays it): two deep barking swells, rough and throaty."""
    out = np.zeros(int(secs * SR))
    for t0, d in ((0.0, 0.8), (0.7, 0.9)):
        k = sfx.t(d)
        f = 95 + 35 * np.sin(np.pi * k / d)
        s = sfx.band(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) + 0.6 * sfx.noise(d, 90, 1800), 90, 1600)
        s *= np.sin(np.pi * k / d) ** 1.5 * (0.8 + 0.2 * np.sin(2 * np.pi * 9 * k))
        i = int(t0 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return sfx.norm(out)


for name, x, lufs in [('gully_squelch', squelch(), -20), ('gully_creak', creak(), -22), ('gully_wade', wade(), -21),
                      ('gully_scramble', scramble(), -20), ('howler_roar', howler_roar(), -21)]:
    sfx.save(x, os.path.join(A, f'{name}.mp3'), lufs=lufs)


def egret_croak(secs=0.7):
    """An egret's answer to a clap across the river: one harsh, rasping croak, a rusty gate."""
    r = np.random.default_rng(31)
    k = sfx.t(secs)
    f = 310 - 90 * k / secs
    buzz = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * (0.6 + 0.4 * (r.random(len(k)) > 0.5))
    return sfx.norm(sfx.band(buzz + 0.5 * sfx.noise(secs, 300, 3000), 250, 2600) * np.sin(np.pi * k / secs) ** 0.7)


def frog_peep(secs=0.35):
    """The reservoir's frog: one short rising peep, then a lower one."""
    out = np.zeros(int(secs * SR))
    for t0, f0, d in ((0.0, 2300, 0.09), (0.17, 1900, 0.11)):
        k = sfx.t(d)
        s = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 0.25 * k / d)) / SR) * np.sin(np.pi * k / d)
        i = int(t0 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return sfx.norm(out)


for name, x in [('egret_croak', egret_croak()), ('frog_peep', frog_peep())]:   # a Hand on the river's egrets, the frog
    sfx.save_short(x, os.path.join(A, f'{name}.mp3'), lufs=-22)


# round 13: a Hand on the four stateless creatures (the bat, the ants, the chicle sulphur, the anole) is heard as well
# as read, since none of them leaves (the showcase checklist: a Hand on an animated sprite does something you hear)
def bat_squeak(secs=0.3):
    """The cave bat: two pin-thin squeaks, very high, falling."""
    out = np.zeros(int(secs * SR))
    for t0, f0, d in ((0.0, 7200, 0.05), (0.12, 6600, 0.06)):
        k = sfx.t(d)
        s = np.sin(2 * np.pi * np.cumsum(f0 * (1 - 0.3 * k / d)) / SR) * np.sin(np.pi * k / d)
        i = int(t0 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return sfx.norm(out)


def leaf_ticks(secs=0.6, seed=41):
    """The leafcutters: a dry ticking of leaf scraps, many tiny clicks close together."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(secs * SR))
    for t0 in np.sort(r.random(18)) * (secs - 0.02):
        i = int(t0 * SR)
        n = int(0.006 * SR)
        out[i:i + n] += sfx.band(r.standard_normal(n), 2500, 7000) * np.hanning(n) * (0.5 + 0.5 * r.random())
    return sfx.norm(out)


def wing_whir(secs=0.4):
    """The sulphur's wings shut: a soft papery whir, three beats."""
    k = sfx.t(secs)
    return sfx.norm(sfx.noise(secs, 400, 2400) * np.abs(np.sin(2 * np.pi * 7.5 * k)) * np.sin(np.pi * k / secs))


def claw_scratch(secs=0.35, seed=43):
    """The anole's claws on the altar stone: a quick dry scratch."""
    r = np.random.default_rng(seed)
    out = np.zeros(int(secs * SR))
    for t0 in (0.0, 0.07, 0.13, 0.2):
        i = int(t0 * SR)
        n = int(0.03 * SR)
        out[i:i + n] += sfx.band(r.standard_normal(n), 1800, 6000) * np.hanning(n)
    return sfx.norm(out)


for name, x in [('bat_squeak', bat_squeak()), ('leaf_ticks', leaf_ticks()), ('wing_whir', wing_whir()),
                ('claw_scratch', claw_scratch())]:
    sfx.save_short(x, os.path.join(A, f'{name}.mp3'), lufs=-22)

print(f"wrote audio/: effects, chimes, leaf steps, 9 beds, the stone tumble, music_jungle ({s1:.1f} s), music_cave ({s2:.1f} s), "
      f"music_finale ({s3:.1f} s), {len(STANDIN)} stand-in murmurs")
