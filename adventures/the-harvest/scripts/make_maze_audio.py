#!/usr/bin/env python3
"""Stand-in sounds for The Harvest's redesigned vent maze (the Outer Ducts, the Gut, the Purge Core), from code.

    python3 adventures/the-harvest/scripts/make_maze_audio.py        # from anywhere; NumPy and ffmpeg

Writes audio/maze/*.mp3 and audio/maze/README.md (each file's purpose, length and measured LUFS), every time: the run
is deterministic (seeded) and overwrites every file, so it is idempotent. Recipes come from tools/sfx.py; each file is
mastered with tools/advkit/audio.py `master_array` to the file loudness below, which lands inside advkit's TARGETS once
the player's playback gain is applied (bed 0.35: -20 → about -29 heard; effect 0.5: -18 → about -24 heard). The run
ends with a loudness check of every file and exits 1 if one is off its target by more than 1 LU.

Beds are seamless loops: every slow modulation runs a whole number of cycles per loop, noise layers are made a little
longer and their tail cross-faded into their head, and placed events wrap with sfx.at(). No music, no paid services;
real recordings replace any file at the same path.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import sfx                                                   # noqa: E402
from advkit import audio                                     # noqa: E402

OUT = os.path.join(HERE, '..', 'audio', 'maze')
SR = sfx.SR
BED_LUFS, FX_LUFS = -20.0, -18.0
rng = np.random.default_rng(2026)


# ── helpers ──
def tt(secs):
    return sfx.t(secs)


def env(n, attack, release):
    """A linear attack and release envelope (seconds) over n samples."""
    e = np.ones(n)
    a = min(n, int(attack * SR)); r = min(n, int(release * SR))
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e


def seamless(make, secs, fade=2.0):
    """A noise layer `secs` long whose end runs into its start: made `secs + fade` long, the tail blended (equal power)
    into the head."""
    x = make(secs + fade)
    n = int(fade * SR); L = int(secs * SR)
    head, tail = x[:n], x[L:L + n]
    w = np.linspace(0, np.pi / 2, n)
    out = x[:L].copy()
    out[:n] = head * np.sin(w) + tail * np.cos(w)
    return out


def lfo(secs, cycles, phase=0.0):
    """A slow sine with a whole number of cycles in `secs` (so it loops)."""
    return np.sin(2 * np.pi * cycles * tt(secs) / secs + phase)


def glide(f0, f1, secs, curve=1.0):
    """A sine sweeping from f0 to f1."""
    k = (tt(secs) / secs) ** curve
    f = f0 + (f1 - f0) * k
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def reverb(x, room=0.35, decay=0.6):
    """A cheap metal-room tail: a few echoes, duller each time."""
    out = np.zeros(len(x) + int(1.2 * SR))
    for d, g in ((0, 1.0), (0.043, room), (0.097, room * 0.7), (0.17, room * 0.5), (0.29, room * 0.3), (0.45, room * 0.18)):
        s = int(d * SR); out[s:s + len(x)] += g * (x if d == 0 else sfx.band(x, 60, 3000 * decay / max(d, 0.05) ** 0.3))
    return out


# ── beds (loops) ──
def duct_bed(L=48):
    """The Outer Ducts: metal throat, distant airflow drifting, the hull ticking and a far groan now and then."""
    air = seamless(lambda s: sfx.noise(s, 120, 900, 'brown'), L) * (0.55 + 0.25 * lfo(L, 3) + 0.1 * lfo(L, 7, 1.1))
    hiss = seamless(lambda s: sfx.noise(s, 1800, 5000), L) * 0.05 * (0.6 + 0.4 * lfo(L, 2, 0.4))
    drone = 0.18 * np.sin(2 * np.pi * 58 * tt(L)) + 0.08 * np.sin(2 * np.pi * 87.5 * tt(L))
    layers = [air, hiss, drone * (0.8 + 0.2 * lfo(L, 4))]
    for s, p in ((5.2, 1.3), (17.8, 0.9), (29.1, 1.6), (40.6, 1.1)):        # the hull ticking as it cools
        layers.append(sfx.at(sfx.clank(p, 0.4), s, L, gain=0.12, far=True))
    for s in (12.0, 34.5):                                                  # a far groan of metal
        g = glide(70, 48, 3.0) * env(int(3 * SR), 1.0, 1.6) + 0.3 * sfx.noise(3.0, 60, 400) * env(int(3 * SR), 1.0, 1.6)
        layers.append(sfx.at(g, s, L, gain=0.22, far=True))
    return sfx.bed(L, layers)


def gut_bed(L=48):
    """The Gut: a slow wet pulse (40 bpm), slick gurgles, drips and a breath through the walls."""
    pulse = np.zeros(int(L * SR))
    beat = sfx.band(sfx.noise(0.5), 25, 140) * sfx.decay(0.5, 0.12) + 0.6 * np.sin(2 * np.pi * 38 * tt(0.5)) * sfx.decay(0.5, 0.15)
    for i in range(int(L / 1.5)):
        pulse += sfx.at(beat, i * 1.5, L, gain=0.55)
    slosh = seamless(lambda s: sfx.noise(s, 90, 700, 'brown'), L) * (0.35 + 0.2 * lfo(L, 6) * lfo(L, 2, 0.7))
    breath = seamless(lambda s: sfx.noise(s, 150, 1100), L) * 0.12 * np.clip(lfo(L, 8), 0, None) ** 2   # inhale every 6 s
    layers = [pulse, slosh, breath]
    for i in range(14):                                                     # wet gurgles and pops
        d = 0.15 + 0.25 * rng.random()
        f0 = 180 + 380 * rng.random()
        g = glide(f0, f0 * (1.6 + rng.random()), d, 0.6) * sfx.decay(d, d / 3) * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * tt(d)))
        layers.append(sfx.at(g, rng.random() * L, L, gain=0.12 + 0.1 * rng.random()))
    for i in range(6):
        layers.append(sfx.at(sfx.drip(0.6 + 0.6 * rng.random()), rng.random() * L, L, gain=0.15, far=True))
    return sfx.bed(L, layers)


def core_bed(L=40):
    """The Purge Core: a deep electric hum with a heartbeat-like double throb (about 54 bpm) and a crackle of nerve."""
    hum = (np.sin(2 * np.pi * 41 * tt(L)) + 0.5 * np.sin(2 * np.pi * 82 * tt(L)) + 0.2 * np.sin(2 * np.pi * 123.5 * tt(L)))
    hum *= 0.35 * (0.85 + 0.15 * lfo(L, 5))
    buzz = seamless(lambda s: sfx.noise(s, 100, 260), L) * 0.08
    heart = np.zeros(int(L * SR))
    lub = np.sin(2 * np.pi * np.cumsum(55 * (1 + 0.6 * sfx.decay(0.45, 0.04))) / SR) * sfx.decay(0.45, 0.12)
    dub = np.sin(2 * np.pi * np.cumsum(48 * (1 + 0.4 * sfx.decay(0.4, 0.04))) / SR) * sfx.decay(0.4, 0.1) * 0.7
    period = L / 36                                                        # 36 beats a loop, about 54 bpm
    for i in range(36):
        heart += sfx.at(lub, i * period, L, gain=0.9)
        heart += sfx.at(dub, i * period + 0.28, L, gain=0.9)
    layers = [hum, buzz, heart]
    for i in range(10):                                                     # nerve crackle
        d = 0.25
        c = sfx.noise(d, 2500, 9000) * (rng.random(int(d * SR)) > 0.985) * sfx.decay(d, 0.08)
        layers.append(sfx.at(c, rng.random() * L, L, gain=0.25))
    return sfx.bed(L, layers)


def heart_bed(L=24):
    """The Purge Heart's chamber: the great fan's blades sweeping past (a whoosh each, 2 a second) over a brown roar."""
    roar = seamless(lambda s: sfx.noise(s, 40, 400, 'brown'), L) * 0.6
    sweep = seamless(lambda s: sfx.noise(s, 300, 2500), L) * (0.5 + 0.5 * lfo(L, 2 * L)) ** 2 * 0.35
    rumble = np.sin(2 * np.pi * 36 * tt(L)) * 0.25 * (0.8 + 0.2 * lfo(L, 6))
    return sfx.bed(L, [roar, sweep, rumble])


# ── effects ──
def purge_warning():
    """The purge coming: a hiss building through the ducts, with a low rising moan under it (3.5 s)."""
    s = 3.5
    h = sfx.noise(s, 2200, 10000) * np.clip(tt(s) / s, 0, 1) ** 1.6 * (0.8 + 0.2 * np.sin(2 * np.pi * 11 * tt(s)))
    moan = glide(60, 110, s, 1.5) * np.clip(tt(s) / s, 0, 1) * 0.4
    return np.concatenate([h + moan, np.zeros(int(0.1 * SR))]) * env(int((s + 0.1) * SR), 0.05, 0.25)


def purge_roar():
    """The purge itself: a roar of scalding gas through the duct, a hiss on top, dying away (4.5 s)."""
    s = 4.5
    e = env(int(s * SR), 0.08, 2.6)
    roar = sfx.noise(s, 40, 400, 'brown') * e
    scald = sfx.noise(s, 1500, 9000) * 0.5 * e * (0.7 + 0.3 * np.sin(2 * np.pi * 6 * tt(s)))
    rumble = np.sin(2 * np.pi * 36 * tt(s)) * 0.5 * e
    return reverb(roar + scald + rumble, 0.3)


def valve_squelch():
    """A fleshy valve turned: a wet suck, a creak of gristle and a pop (1.1 s)."""
    s = 0.6
    suck = sfx.noise(s, 200, 1600) * env(int(s * SR), 0.3, 0.2) * (0.5 + 0.5 * np.sin(2 * np.pi * 30 * tt(s)))
    creak = glide(140, 95, 0.4) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 37 * tt(0.4)))) * env(int(0.4 * SR), 0.02, 0.15) * 0.5
    pop = glide(300, 700, 0.12, 0.5) * sfx.decay(0.12, 0.03)
    return np.concatenate([suck, creak, pop, np.zeros(int(0.1 * SR))])


def vesk_chitter(v):
    """The Vesk, a small creature: quick clicks and a tiny chirp; three variants by seed."""
    r = np.random.default_rng(100 + v)
    s = 0.7 + 0.25 * v
    out = np.zeros(int(s * SR))
    k = 0.02
    base = (3400, 2800, 4100)[v]
    while k < s - 0.15:
        n = int(0.012 * SR)
        click = sfx.band(r.standard_normal(n), base * 0.7, base * 1.3) * np.exp(-np.arange(n) / (0.002 * SR))
        i = int(k * SR); out[i:i + n] += click * (0.5 + 0.5 * r.random())
        k += 0.025 + 0.05 * r.random()
    cd = 0.12 + 0.05 * v
    f0 = (1900, 1500, 2300)[v]
    chirp = glide(f0, f0 * (1.5 if v != 1 else 0.7), cd) * env(int(cd * SR), 0.01, 0.06) * (0.6 + 0.4 * np.sin(2 * np.pi * 70 * tt(cd)))
    i = int((s * (0.4 + 0.15 * v)) * SR); out[i:i + len(chirp)] += chirp * 0.6
    return out


def pod_clamps():
    """The drop pod's clamps letting go: three heavy bolts in turn, a hydraulic sigh (2.6 s)."""
    s = 2.6
    out = np.zeros(int(s * SR))
    for i, (d, p) in enumerate(((0.05, 0.8), (0.35, 0.7), (0.62, 0.9))):
        b = sfx.clunk(0.7)
        out += sfx.at(b, d, s, gain=0.9 - 0.1 * i)
    sigh = sfx.noise(1.5, 600, 4000) * env(int(1.5 * SR), 0.05, 1.2) * 0.35
    out += sfx.at(np.concatenate([sigh, np.zeros(int((s - 1.5) * SR))]), 0.95, s)
    return reverb(out, 0.3)[:int((s + 0.6) * SR)]


def pod_launch():
    """The pod fired out: a thump, a rising rocket roar and the hull falling away (5 s)."""
    s = 5.0
    thump = np.sin(2 * np.pi * np.cumsum(40 + 70 * sfx.decay(s, 0.06)) / SR) * sfx.decay(s, 0.35)
    rise = np.clip(tt(s) / 1.2, 0, 1) * np.exp(-np.clip(tt(s) - 2.2, 0, None) / 1.2)
    roar = sfx.noise(s, 50, 1800, 'brown') * rise
    whine = glide(220, 900, s, 0.7) * rise * 0.12
    return (thump + roar + whine) * env(int(s * SR), 0.005, 0.5)


def siphon_die():
    """The siphon beams dying: an electric whine falling away with a stutter, a last crackle (3.2 s)."""
    s = 3.2
    k = tt(s) / s
    f = 1400 * (1 - k) ** 1.8 + 60
    ph = 2 * np.pi * np.cumsum(f) / SR
    whine = (np.sin(ph) + 0.35 * np.sign(np.sin(ph)) * 0.5 + 0.2 * np.sin(2 * ph))
    stutter = 1 - 0.6 * (np.sin(2 * np.pi * (14 + 8 * k) * tt(s)) > 0.4) * np.clip((k - 0.35) * 3, 0, 1)
    crackle = sfx.noise(s, 3000, 9000) * (rng.random(int(s * SR)) > 0.99) * np.clip(1 - k * 1.2, 0, 1) * 0.6
    return (whine * stutter + crackle) * env(int(s * SR), 0.01, 0.6) * np.clip(1.15 - k, 0, 1)


# id, kind, purpose, recipe
SOUNDS = [
    ('maze_duct_bed', 'bed', 'Outer Ducts room bed: metal duct, distant airflow, the hull ticking, a far groan', duct_bed),
    ('maze_gut_bed', 'bed', 'The Gut room bed: slow wet pulse, gurgles, drips, a breath in the walls', gut_bed),
    ('maze_core_bed', 'bed', 'Purge Core room bed: deep hum, heartbeat-like double throb, nerve crackle', core_bed),
    ('maze_heart_bed', 'bed', 'The Purge Heart chamber: the fan blades sweeping past over a roar of gas', heart_bed),
    ('maze_purge_warning', 'effect', 'Purge warning: a hiss building through the ducts over a rising moan', purge_warning),
    ('maze_purge_roar', 'effect', 'Purge: scalding gas roaring through the duct, dying away (also a death sound)', purge_roar),
    ('maze_valve_squelch', 'effect', 'A fleshy valve turned: wet suck, gristle creak, pop', valve_squelch),
    ('maze_vesk_chitter_1', 'effect', 'The Vesk chitters (variant 1: clicks and a rising chirp)', lambda: vesk_chitter(0)),
    ('maze_vesk_chitter_2', 'effect', 'The Vesk chitters (variant 2: lower, falling chirp)', lambda: vesk_chitter(1)),
    ('maze_vesk_chitter_3', 'effect', 'The Vesk chitters (variant 3: higher, longer)', lambda: vesk_chitter(2)),
    ('maze_pod_clamps', 'effect', 'Drop pod clamps release: three heavy bolts and a hydraulic sigh', pod_clamps),
    ('maze_pod_launch', 'effect', 'Drop pod launch: a thump, a rising roar, falling away', pod_launch),
    ('maze_siphon_die', 'effect', 'Siphon beams dying: a falling electric whine that stutters out', siphon_die),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    rows, bad = [], []
    for name, kind, purpose, make in SOUNDS:
        target = BED_LUFS if kind == 'bed' else FX_LUFS
        x = np.asarray(make(), dtype=np.float64)
        dst = os.path.join(OUT, name + '.mp3')
        audio.master_array(x, SR, dst, target, bitrate='96k' if kind == 'bed' else '128k')
        got = audio.lufs(dst)
        secs = audio._seconds(dst)
        ok = abs(got - target) <= 1.0
        if not ok:
            bad.append(name)
        rows.append((name, kind, purpose, secs, got, target, ok))
        print(f'{"ok " if ok else "OFF"} {name:22s} {kind:6s} {secs:5.1f} s  {got:6.1f} LUFS (target {target:.0f})')
    write_readme(rows)
    if bad:
        print('loudness off target:', ', '.join(bad)); sys.exit(1)


def write_readme(rows):
    lines = [
        '# The vent maze: stand-in sounds',
        '',
        'Made from code by `scripts/make_maze_audio.py` (tools/sfx.py recipes, mastered with `advkit.audio.master_array`).',
        'Run `python3 adventures/the-harvest/scripts/make_maze_audio.py` to regenerate every file and this table; it is',
        'deterministic and ends with a loudness check (exit 1 if a file is more than 1 LU off). No music, no paid services.',
        'A real recording replaces any file at the same path (then take its row out of the script).',
        '',
        'Beds are seamless loops for a view\'s `ambient_audio` (mono 96 kbps, -20 LUFS: about -29 heard at the player\'s bed',
        'gain 0.35); effects are one-shots for `play_sound` (mono 128 kbps, -18 LUFS: about -24 heard at gain 0.5).',
        '',
        '| File | Kind | Purpose | Length | LUFS |',
        '|------|------|---------|-------:|-----:|',
    ]
    for name, kind, purpose, secs, got, target, ok in rows:
        lines.append(f'| `{name}.mp3` | {kind} | {purpose} | {secs:.1f} s | {got:.1f} |')
    lines.append('')
    with open(os.path.join(OUT, 'README.md'), 'w') as f:
        f.write('\n'.join(lines))


if __name__ == '__main__':
    main()
