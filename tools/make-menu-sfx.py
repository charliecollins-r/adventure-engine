#!/usr/bin/env python3
"""The menu's UI sounds, made from code (no recordings): a soft hover tick and the harp run every click plays (the
splash's "begin" flourish; owner, Dec 10 2026: one click sound everywhere). Warm and wooden, to sit with the menu's
gold King's Quest look. The select, door and back sounds it once made were cut when every click became the harp run.

    python3 tools/make-menu-sfx.py            # writes client/public/menu/sfx/*.mp3 and prints each one's loudness

The menu plays them through client/src/uiSound.ts at volume 0.5 (the game's effect gain), so the files are mastered
like effects (the loudness table in tools/advkit/audio.py): begin at -18 LUFS (heard about -24),
the hover tick at -24 LUFS (heard about -30, well under everything else). Needs NumPy and ffmpeg.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sfx  # noqa: E402
from sfx import SR, band, decay, noise, norm, t, tone  # noqa: E402

OUT = os.path.join(HERE, '..', 'client', 'public', 'menu', 'sfx')


def pluck(f, secs=1.0, bright=0.5, seed=1):
    """A plucked string (Karplus-Strong): a harp or lute note. `bright` 0..1, lower is warmer."""
    r = np.random.default_rng(seed)
    p = max(2, int(round(SR / f)))
    buf = band(r.standard_normal(p * 8), None, 2500 + 5000 * bright)[:p]
    buf = buf / max(1e-9, np.abs(buf).max())
    n = int(secs * SR)
    out = np.empty(n)
    damp = 0.4985 + 0.0013 * bright
    ring = buf.copy()
    for i in range(n):
        j = i % p
        out[i] = ring[j]
        ring[j] = damp * (ring[j] + ring[(j + 1) % p])
    env = np.minimum(1, t(secs) / 0.002) * np.clip((secs - t(secs)) / 0.2, 0, 1) ** 2   # no click where it stops
    return out * env


def place(dst, x, at, gain=1.0):
    s = int(at * SR)
    m = min(len(x), len(dst) - s)
    dst[s:s + m] += gain * x[:m]
    return dst


def wood_tick(pitch=1.0, secs=0.09):
    """A small wooden click: a knock on a carved frame."""
    body = tone([1180 * pitch, 2650 * pitch, 410 * pitch], secs, [0.012, 0.006, 0.02], [1, 0.45, 0.5])
    click = band(noise(secs), 1500, 7000) * decay(secs, 0.0015)
    return norm(body + 0.35 * click)


def hover():
    return wood_tick(1.0)


def whoosh(secs=0.8, lo=250, hi=2600):
    """Air moving as a door swings: band noise that swells and falls, its brightness rising then settling."""
    x = noise(secs, lo, hi, 'brown') * 0.6 + noise(secs, lo * 2, hi) * 0.4
    env = np.sin(np.pi * np.clip(t(secs) / secs, 0, 1)) ** 1.6
    return norm(x * env)


def begin():
    """The splash's first click: a harp run up an E major chord into a small bell chime."""
    out = np.zeros(int(1.9 * SR))
    for k, f in enumerate((164.81, 246.94, 329.63, 415.30, 493.88, 659.25)):
        place(out, pluck(f, 1.5, 0.4 + 0.04 * k, 20 + k), 0.055 * k, 0.8)
    bell = sfx.chime((1318.5, 1975.5), 0.1)
    bell *= np.clip(np.linspace(1, 0, len(bell)) * 3, 0, 1)   # its bells stop at 0.8 s: fade them out first
    place(out, bell, 0.34, 0.18)
    place(out, whoosh(1.0, 200, 1800), 0, 0.25)
    return norm(out)


SOUNDS = {
    # name: (recipe, file LUFS, mastering)
    'hover': (hover, -24, 'short'),
    'begin': (begin, -18, 'long'),
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, (recipe, lufs, how) in SOUNDS.items():
        path = os.path.join(OUT, f'{name}.mp3')
        x = recipe()
        secs = (sfx.save_short if how == 'short' else sfx.save)(x, path, lufs=lufs)
        got = sfx.loudness_short(path) if how == 'short' else sfx.loudness(path)
        print(f'{name:7s} {secs:4.2f} s  {got:6.1f} LUFS (target {lufs}, heard at 0.5: {got - 6.0:.1f})  {os.path.getsize(path) // 1024} KB')


if __name__ == '__main__':
    main()
