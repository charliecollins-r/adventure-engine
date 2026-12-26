#!/usr/bin/env python3
"""Follow the Water: the intro cinematic's stand-in sounds, from code (tools/sfx.py building blocks). Run from anywhere:

    python3 adventures/follow-the-water/scripts/make_intro_audio.py

Writes, each mastered for the intro player (one-shots play at 0.9, loops at 0.7; no room volume in between):
    audio/intro_flight.mp3   7 s: light and a bit comic (owner, Dec 26 2026): a putt-putt engine, the putts spacing
                             out, a small pop as it dies, a soft slide whistle down to the trees (the third scene);
                             its first 1.6 s carry the mountains' recorded drone (intro_cruise.mp3) fading out under
                             low putts, so the plane sounds the same across the dissolve (polish round 7)
    audio/intro_crash.mp3    1.3 s: a leafy rustle and one soft cartoon thunk (no crunch)
    audio/intro_birds.mp3    2.4 s: a flock flushed out of the canopy: wings and alarm calls
    audio/intro_tick.mp3     3 s: the hot engine ticking as it cools, under the jungle bed (the last scene)
    audio/intro_takeoff.mp3  7.5 s: the first scene, Flores at dawn: the Cub's engine run up, the roll and the climb out
    audio/intro_cruise.mp3   17 s: the second scene, over the Maya Mountains: the engine steady and far off, wind
                             to the east, fading as she goes, with a few dawn birds (made last, so the four above are
                             never re-rolled by it)

Its own seeded generator, so the game's other sounds (make_audio.py) are never re-rolled by a change here. The
timings match the first scene in build_adventure.py (INTRO_*): change them together.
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
import numpy as np
import sfx

A = os.path.join(SCN, 'audio')

# round 18: a sound with a recorded ElevenLabs take (recorded_sfx.json, make_recorded_sfx.py) is never overwritten here
from make_recorded_sfx import recorded_outs
_RECORDED = recorded_outs()
for _fn in ('save', 'save_short'):
    def _skip(x, path, *a, _orig=getattr(sfx, _fn), **kw):
        if os.path.normpath(os.path.abspath(path)) in _RECORDED:
            return 0.0
        return _orig(x, path, *a, **kw)
    setattr(sfx, _fn, _skip)
SR = sfx.SR
R = np.random.default_rng(1953)
sfx.rng = np.random.default_rng(53)          # sfx.noise() draws from its module generator: seed it for this script


def tt(secs):
    return np.arange(int(secs * SR)) / SR


def engine_note(f, secs):
    """A small radial-ish piston engine: a buzzy pulse train at the firing rate with a propeller thrum under it."""
    ph = 2 * np.pi * np.cumsum(f) / SR
    pulses = sum(np.sin(k * ph) / k ** 0.8 for k in range(1, 18))
    thrum = np.sin(0.5 * ph) * 0.6
    return sfx.band(pulses + thrum + 0.25 * sfx.noise(secs, 80, 2500), 40, 3200)


def putt(f0=150, secs=0.07):
    """One cartoon engine putt: a short buzzy blip with a drop in pitch and a breath of exhaust."""
    k = tt(secs)
    f = f0 * (1 - 0.35 * k / secs)
    x = sum(np.sin(n * 2 * np.pi * np.cumsum(f) / SR) / n for n in range(1, 7))
    x = x + 0.4 * sfx.noise(secs, 200, 2500)
    return x * np.exp(-k / (secs * 0.35)) * np.clip(k / 0.004, 0, 1)


def flight(secs=6.95, sputter=3.4, pop=5.0, dive=5.3):
    """Owner, Dec 26 2026 ("lightweight and quirky", the heavy grind overdone): a putt-putt engine coming over, the
    putts spacing out from `sputter`, one small pop as it dies at `pop`, then a soft slide whistle down to the trees
    from `dive` (the dive's sprite), ending as she reaches them. Its own generator: the others are never re-rolled."""
    g = np.random.default_rng(2612)
    t = tt(secs)
    out = np.zeros(len(t))
    p = 0.0
    while p < pop - 0.12:
        gap = 0.085 if p < sputter else 0.085 + 0.42 * ((p - sputter) / (pop - sputter)) ** 1.3
        lvl = min(1.0, 0.25 + p / 1.6) * (1 - 0.35 * max(0.0, p - sputter) / (pop - sputter))
        # polish round 7: the first putts low and drone-like (down near the cruise's note), rising to the putt-putt's
        # own pitch over HANDOFF, so the mountains' engine and this one read as the same plane
        low = max(0.0, 1 - p / HANDOFF)
        x = putt(150 + 20 * g.random() - 18 * max(0.0, p - sputter) - 45 * low)
        i = int(p * SR)
        out[i:i + len(x)] += x * lvl * (0.8 + 0.3 * g.random())
        p += gap * (0.9 + 0.2 * g.random())
    k = tt(0.12)                                                          # the pop: a cork, not a backfire
    blip = np.sin(2 * np.pi * np.cumsum(900 * np.exp(-k / 0.03) + 300) / SR) * np.exp(-k / 0.03)
    i = int(pop * SR)
    out[i:i + len(blip)] += blip * 0.9
    out[i:i + len(k)] += sfx.noise(0.12, 800, 5000) * np.exp(-k / 0.015) * 0.5
    d = dive + 0.0
    w = np.clip((t - d) / 0.25, 0, 1) * np.clip((secs - t) / 0.15, 0, 1)   # the slide whistle, with a wobble
    fq = 1500 * (500 / 1500) ** np.clip((t - d) / (secs - d), 0, 1) * (1 + 0.02 * np.sin(2 * np.pi * 6 * t))
    out += np.sin(2 * np.pi * np.cumsum(fq) / SR) * w * (0.16 - 0.08 * np.clip((t - d) / (secs - d), 0, 1))
    out += sfx.noise(secs, 500, 2000) * w * 0.06                          # a breath of air past the wings
    # polish round 7 (the Polish Lead: the recorded drone over the mountains jumped to cartoon putts at the dissolve,
    # a different plane): the cruise's own steady drone carries on under the first HANDOFF seconds and fades out as
    # the putts fade in (no random draws, so the sounds made after this one are unchanged)
    dr = drone_tail(HANDOFF)
    if dr is not None:
        k = tt(HANDOFF)
        fade = np.cos(0.5 * np.pi * k / HANDOFF) ** 2
        putts = np.sqrt(np.mean(out[int(0.8 * SR):int(2.5 * SR)] ** 2)) + 1e-9
        out[:len(k)] += dr / (np.sqrt(np.mean(dr ** 2)) + 1e-9) * putts * 1.1 * fade
    return sfx.norm(out)


HANDOFF = 1.6


def drone_tail(secs):
    """A steady stretch of the mountains' recorded engine (audio/intro_cruise.mp3, its middle), or None."""
    path = os.path.join(A, 'intro_cruise.mp3')
    if not os.path.exists(path):
        return None
    x = sfx.load(path, 9.0, 9.0 + secs)
    n = int(secs * SR)
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def crash(secs=1.3):
    """The landing in the canopy, light: a leafy rustle and one soft cartoon thunk (the birds burst up after it)."""
    g = np.random.default_rng(2613)
    t = tt(secs)
    out = sfx.noise(secs, 900, 6000) * np.clip(t / 0.03, 0, 1) * np.exp(-t / 0.35) * 0.5
    for _ in range(7):                                                    # a few twigs and leaves
        i = int(g.random() * 0.5 * SR)
        k = tt(0.04)
        out[i:i + len(k)] += sfx.noise(0.04, 2000, 7000) * np.exp(-k / 0.008) * (0.2 + 0.3 * g.random())
    k = tt(0.45)                                                          # the thunk: a hollow bonk, dropping a little
    th = np.sin(2 * np.pi * np.cumsum(220 * (1 - 0.3 * np.clip(k / 0.15, 0, 1))) / SR) * np.exp(-k / 0.09)
    th += 0.5 * np.sin(2 * np.pi * np.cumsum(440 * (1 - 0.3 * np.clip(k / 0.15, 0, 1))) / SR) * np.exp(-k / 0.05)
    i = int(0.08 * SR)
    out[i:i + len(k)] += th * 0.9
    return sfx.norm(out)


def birds(secs=2.4):
    t = tt(secs)
    wings = sfx.noise(secs, 300, 3000) * (0.5 + 0.5 * np.sin(2 * np.pi * 17 * t)) * np.exp(-t / 0.9)
    out = wings * 0.6
    for _ in range(14):                                                  # alarm calls
        t0 = R.random() * 1.6
        d = 0.05 + 0.08 * R.random()
        k = tt(d)
        f = (2200 + 1800 * R.random()) * (1 - 0.3 * k / d)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * k / d) ** 2
        i = int(t0 * SR)
        out[i:i + len(s)] += s * (0.25 + 0.4 * R.random())
    return sfx.norm(out)


def tick(secs=3.0):
    out = np.zeros(int(secs * SR))
    p = 0.15
    while p < secs - 0.1:
        s = sfx.tone([2900 + 800 * R.random(), 5100], 0.05, [0.006, 0.003])
        i = int(p * SR)
        out[i:i + len(s)] += s * (0.4 + 0.5 * R.random())
        p += 0.15 + 0.3 * R.random()
    out += sfx.noise(secs, 3000, 9000) * 0.12                            # a faint hiss off the cylinders
    return sfx.norm(out)


def cruise(secs=17.0):
    """The second scene, over the mountains: the Cub's engine steady and far off, coming in and going away again."""
    t = tt(secs)
    f = 74 + 3 * np.tanh((t - secs / 2) / 3)                             # a slow Doppler as she crosses the frame
    x = engine_note(f, secs)
    level = np.clip(t / 3.0, 0.05, 1) ** 1.4 * np.clip((secs - t) / 4.0, 0.05, 1) ** 1.4
    wind = sfx.noise(secs, 200, 1800) * 0.25                             # air at altitude
    return sfx.norm(x * level + wind * (0.5 + 0.5 * level))


def takeoff(secs=7.5, roll=1.4, lift=3.6):
    """Run-up at the strip's end, the throttle opened at `roll`, airborne about `lift`, then climbing away (fading)."""
    t = tt(secs)
    f = 52 + 26 * np.clip((t - roll) / 1.4, 0, 1) ** 0.7 - 6 * np.clip((t - lift) / 3, 0, 1)   # idle, full power, the Doppler drop
    x = engine_note(f, secs)
    level = (0.45 + 0.55 * np.clip((t - roll) / 1.0, 0, 1)) * np.clip(1 - (t - lift) / (secs - lift + 0.8), 0.06, 1) ** 1.6
    x = x * level * np.clip(t / 0.3, 0, 1)
    out = x
    for _ in range(9):                                                   # a few dawn birds over the lake
        t0 = R.random() * (secs - 0.5)
        d = 0.08 + 0.1 * R.random()
        k = tt(d)
        fq = (2600 + 1400 * R.random()) * (1 + 0.25 * np.sin(np.pi * k / d))
        b = np.sin(2 * np.pi * np.cumsum(fq) / SR) * np.sin(np.pi * k / d) ** 2
        i = int(t0 * SR)
        out[i:i + len(b)] += b * 0.08
    return sfx.norm(out)


# inside the effects band of the loudness table (advkit.audio: -23 to -15 LUFS); the flight and the landing are
# quiet and light since Dec 26 2026 (the owner: the grind and crunch were overdone)
for name, x, lufs in [('intro_flight', flight(), -24), ('intro_crash', crash(), -23), ('intro_birds', birds(), -21),
                      ('intro_tick', tick(), -21), ('intro_takeoff', takeoff(), -22),
                      ('intro_cruise', cruise(), -23)]:     # last, so the seeded noise of the others is unchanged
    sfx.save(x, os.path.join(A, f'{name}.mp3'), lufs=lufs)
    print(f'audio/{name}.mp3')
