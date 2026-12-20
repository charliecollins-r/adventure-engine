#!/usr/bin/env python3
"""Follow the Water: her footsteps, by floor. Run from anywhere:

    python3 adventures/follow-the-water/scripts/make_steps.py

Writes six steps of each kind to audio/steps/, mastered to -24 LUFS (tools/advkit/audio.py TARGETS: footsteps), each
checked as measured afterwards and levelled again if it is more than 1 dB off (round 14: leaf_step_6 came out 6 dB
under the rest, a loud transient into the limiter):

    leaf_step_1..6     leaf litter and soft earth, everywhere else (character.footsteps): cut from the owner's recording,
                       audio/steps/source/jungle_steps.mp3 (an ElevenLabs sound effect, Dec 19 2026), or made here
                       without it
    gravel_step_1..6   the river's gravel bar: a crunch of shifting pebbles over the heel
    sand_step_1..6     the spring pool's white sand: a soft hush, no clicks
    stone_step_1..6    the ruin's plaza and stair, the cave mouth's limestone and the Old Steps' paving: a firm dry heel
                       and a little grit

build_adventure.py gives river, pool, ruin, cave and aguada_hill their own set (walk_area.footsteps, FLOOR_STEPS) as
soon as all six files exist. Made by code, stand-ins until recorded steps replace them file by file. Needs NumPy and
ffmpeg.
"""
import os, shutil, sys, tempfile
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
from advkit import audio

STEPS = os.path.join(SCN, 'audio', 'steps')
os.makedirs(STEPS, exist_ok=True)
SR = sfx.SR
TARGET = -24.0


def env(secs, attack, tau):
    tt = sfx.t(secs)
    return np.clip(tt / attack, 0, 1) * np.exp(-tt / tau)


def thud(secs, f0=90, tau=0.04):
    """The heel coming down: a short falling low tone."""
    tt = sfx.t(secs)
    return np.sin(2 * np.pi * np.cumsum(f0 + 40 * np.exp(-tt / 0.02)) / SR) * env(secs, 0.003, tau)


def leaf_step(variant):
    """A step on leaf litter and soft earth: a dull thud with a dry rustle (without the owner's recording)."""
    r = np.random.default_rng(100 + variant)
    secs = 0.35
    rustle = sfx.noise(secs, 1500 + 400 * r.random(), 7000) * env(secs, 0.01, 0.07 + 0.03 * r.random())
    return sfx.norm(0.7 * thud(secs) + 0.6 * rustle)


def recorded_steps(path, n=6):
    """Footsteps cut from one recording (audio/steps/source/jungle_steps.mp3: boots on wet leaf litter): each step from
    its onset, 0.45 s, the n with the most even loudness."""
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, 's.f32')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', raw],
                       check=True)
        x = np.fromfile(raw, '<f4').astype(np.float64)
    win = int(SR * 0.01)
    e = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, 'same'))
    thr, gap, on, i = e.max() * 0.18, int(SR * 0.3), [], 0
    while i < len(e):
        if e[i] > thr:
            on.append(i); i += gap
        else:
            i += 1
    cuts = [x[max(0, o - int(0.02 * SR)):o + int(0.45 * SR)] for o in on]
    cuts = [c * np.linspace(1, 0, len(c)) ** 0.5 for c in cuts if len(c) > int(0.3 * SR)]
    peaks = np.array([np.abs(c).max() for c in cuts])
    keep = np.argsort(np.abs(peaks - np.median(peaks)))[:n]
    return [cuts[k] for k in sorted(keep)]


def grains(secs, r, count, lo, hi, spread, tail=0.004):
    """`count` tiny clicks (pebbles or grit shifting), packed toward the start and thinning over `spread` seconds."""
    n = int(secs * SR)
    out = np.zeros(n)
    k = int(tail * SR)
    for t0 in np.sort(r.exponential(spread / 3, count)):
        i = int((0.006 + t0) * SR)
        if i >= n - k:
            continue
        g = sfx.band(r.standard_normal(k * 3), lo, hi)[:k] * np.exp(-np.arange(k) / (k / 4))
        out[i:i + k] += g * (0.3 + 0.7 * r.random()) * np.exp(-t0 / spread)
    return out


def gravel_step(variant):
    """A boot on a river's gravel bar: the heel, then a crunch of pebbles shifting and knocking under the sole, the
    knocks lower and woodier than grit (small stones), dying off over a quarter second."""
    r = np.random.default_rng(300 + variant)
    secs = 0.38
    crunch = grains(secs, r, 70 + int(20 * r.random()), 1800, 8000, 0.11)
    knocks = grains(secs, r, 12, 500, 1800, 0.09, tail=0.007)
    hiss = sfx.noise(secs, 2500, 7000) * env(secs, 0.008, 0.05)
    return sfx.norm(0.55 * thud(secs, 80 + 12 * r.random(), 0.035) + 0.9 * crunch + 0.6 * knocks + 0.25 * hiss)


def sand_step(variant):
    """A boot in dry white sand: a soft, muffled heel and a hush of sand giving under the sole, slow to start and
    soft to end, no clicks."""
    r = np.random.default_rng(400 + variant)
    secs = 0.4
    hush = sfx.band(sfx.noise(secs, 300, 2600), 300, 2600) * env(secs, 0.025 + 0.01 * r.random(), 0.09)
    shh = sfx.noise(secs, 3000, 6500) * env(secs, 0.03, 0.06) * 0.25
    heel = sfx.band(thud(secs, 65 + 10 * r.random(), 0.05), None, 400)
    return sfx.norm(0.6 * heel + 0.8 * hush + shh)


def stone_step(variant):
    """A boot on dry stone paving: a firm heel tap (a short hard knock, a little ring in the stone) and a little grit
    under the sole; no echo, the ruin and the terraces are in the open."""
    r = np.random.default_rng(500 + variant)
    secs = 0.3
    k = 0.92 + 0.16 * r.random()
    knock = sfx.tone([620 * k, 1350 * k, 2300 * k], secs, [0.018, 0.012, 0.008], [1.0, 0.5, 0.25])
    tap = sfx.noise(secs, 1500, 8000) * env(secs, 0.001, 0.006)
    grit = grains(secs, r, 10, 2500, 8000, 0.05)
    toe = np.zeros(int(secs * SR))
    j = int((0.07 + 0.02 * r.random()) * SR)                       # the toe coming down after the heel, softer
    toe[j:] = (0.35 * sfx.noise(secs, 900, 5000) * env(secs, 0.002, 0.012))[:len(toe) - j]
    return sfx.norm(0.8 * thud(secs, 100 + 15 * r.random(), 0.025) + 0.5 * knock + 0.7 * tap + 0.35 * grit + toe)


def write(x, name):
    """Master to TARGET; then measure it as the loudness check does (advkit.audio.lufs) and level it again with
    advkit.audio.master if it landed more than 1 dB off."""
    path = os.path.join(STEPS, f'{name}.mp3')
    sfx.save_short(x, path, lufs=TARGET)
    got = audio.lufs(path)
    if abs(got - TARGET) > 1.0:
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, 'src.mp3')
            shutil.copyfile(path, src)
            got = audio.master(src, path, TARGET, channels=2, short=True)
    return got


SRC = os.path.join(STEPS, 'source', 'jungle_steps.mp3')
SETS = {
    'leaf': recorded_steps(SRC) if os.path.exists(SRC) else [leaf_step(i) for i in range(1, 7)],
    'gravel': [gravel_step(i) for i in range(1, 7)],
    'sand': [sand_step(i) for i in range(1, 7)],
    'stone': [stone_step(i) for i in range(1, 7)],
}
for kind, steps in SETS.items():
    levels = [write(x, f'{kind}_step_{i}') for i, x in enumerate(steps, 1)]
    print(f'{kind}: ' + ', '.join(f'{v:.1f}' for v in levels) + ' LUFS')
