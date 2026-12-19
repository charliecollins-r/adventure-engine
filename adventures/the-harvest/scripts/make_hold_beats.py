"""Stand-in sounds for the Stasis Hold's two timed beats (events pod_fluid_drains and specimen_stirs), from
tools/sfx.py recipes. Never overwrites a file (a real recording replaces it by hand); --force rebuilds.

Writes audio/pod_drain.mp3 (the last fluid gurgling out of his pod, with drips) and audio/pod_rattle.mp3 (a pod's
glass rattling as the thing inside stirs). Run from adventures/the-harvest: python3 scripts/make_hold_beats.py
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
import sfx  # noqa: E402

FORCE = '--force' in sys.argv


def drain():
    secs = 3.4
    gurgle = sfx.flush(2.6) * 0.55
    x = np.zeros(int(secs * sfx.SR))
    x[:len(gurgle)] += sfx.band(gurgle, 150, 1800)
    for at, p in [(0.2, 1.0), (0.9, 0.8), (1.6, 1.1), (2.3, 0.9), (2.9, 1.2), (3.15, 1.0)]:
        d = sfx.drip(p) * 0.6
        s = int(at * sfx.SR); x[s:s + len(d)] += d[:len(x) - s]
    return x


def rattle():
    secs = 1.4
    x = np.zeros(int(secs * sfx.SR))
    for i, at in enumerate([0.0, 0.07, 0.15, 0.21, 0.3, 0.42, 0.55]):
        c = sfx.clank(2.2 + 0.15 * (i % 3), 0.5) * (1 - 0.1 * i)
        s = int(at * sfx.SR); x[s:s + len(c)] += c[:len(x) - s]
    k = sfx.knock(2, 0.2, 0.6)[:len(x)]
    x[:len(k)] += 0.3 * k
    return x


for path, make in [('audio/pod_drain.mp3', drain), ('audio/pod_rattle.mp3', rattle)]:
    if os.path.exists(path) and not FORCE:
        print(f'{path}: kept'); continue
    sfx.save(make(), path, lufs=-20)
    print(f'{path}: written')
