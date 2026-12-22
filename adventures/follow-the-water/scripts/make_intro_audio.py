#!/usr/bin/env python3
"""Follow the Water: the intro cinematic's stand-in sounds, from code (tools/sfx.py building blocks). Run from anywhere:

    python3 adventures/follow-the-water/scripts/make_intro_audio.py

Writes, each mastered for the intro player (one-shots play at 0.9, loops at 0.7; no room volume in between):
    audio/intro_flight.mp3   8 s: the Cub's engine coming over (a four-cylinder drone), coughing at 2.7 s, dead by
                             4.2 s, then the wind in the wires as she glides down (setting.intro_scenes[0].sound)
    audio/intro_crash.mp3    2.6 s: branches breaking, the thump, a metal crunch, leaves settling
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


def flight(secs=8.0, cough=2.7, dead=4.2):
    t = tt(secs)
    f = 74 + 4 * np.tanh((t - 1.6) / 0.6)                              # a touch of Doppler as she passes
    f = np.where(t > cough, f * (1 - 0.18 * np.clip((t - cough) / (dead - cough), 0, 1)), f)
    x = engine_note(f, secs)
    level = np.clip(t / 1.8, 0.05, 1) ** 1.4                             # coming over
    gate = np.ones_like(t)                                               # the cough: the engine catching and dropping out
    for a, b in ((cough, cough + 0.22), (cough + 0.42, cough + 0.55), (cough + 0.78, cough + 1.05), (dead - 0.25, secs)):
        gate[(t >= a) & (t < b)] = 0.04
    gate = np.convolve(gate, np.ones(400) / 400, 'same')
    x = x * level * gate
    for p in (cough + 0.22, cough + 0.55, cough + 1.05):                 # backfires
        i = int(p * SR)
        pop = sfx.noise(0.12, 100, 3000) * np.exp(-tt(0.12) / 0.025)
        x[i:i + len(pop)] += pop * 0.9
    glide = sfx.noise(secs, 400, 2400) * np.clip((t - dead) / 1.5, 0, 1) * np.clip((6.2 - t) / 0.3, 0, 1)
    whistle = np.sin(2 * np.pi * np.cumsum(500 + 260 * np.clip(t - dead, 0, None)) / SR) * 0.15
    x += (glide * 1.2 + whistle * 1.5 * np.clip((t - dead) / 1.5, 0, 1) * (t < 6.2)) * 0.6
    return sfx.norm(x)


def crash(secs=2.6):
    out = np.zeros(int(secs * SR))
    for k in range(16):                                                  # branches snapping, densest at the impact
        p = abs(R.normal(0.35, 0.3))
        i = int(min(p, secs - 0.3) * SR)
        s = sfx.noise(0.08, 1500, 7000) * np.exp(-tt(0.08) / (0.01 + 0.01 * R.random()))
        out[i:i + len(s)] += s * (0.3 + 0.6 * R.random())
    thump = np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-tt(1.2) / 0.06)) / SR) * np.exp(-tt(1.2) / 0.3)
    i = int(0.45 * SR)
    out[i:i + len(thump)] += thump * 1.4
    out[i:i + int(0.9 * SR)] += sfx.clank(0.42, 0.9) * 0.5                 # the cowling and the struts
    out += sfx.noise(secs, 600, 6000) * np.clip((tt(secs) - 0.5) / 0.1, 0, 1) * np.exp(-np.clip(tt(secs) - 0.6, 0, None) / 0.7) * 0.35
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


# inside the effects band of the loudness table (advkit.audio: -23 to -15 LUFS); the crash leads
for name, x, lufs in [('intro_flight', flight(), -21), ('intro_crash', crash(), -18), ('intro_birds', birds(), -21),
                      ('intro_tick', tick(), -21), ('intro_takeoff', takeoff(), -22),
                      ('intro_cruise', cruise(), -23)]:     # last, so the seeded noise of the others is unchanged
    sfx.save(x, os.path.join(A, f'{name}.mp3'), lufs=lufs)
    print(f'audio/{name}.mp3')
