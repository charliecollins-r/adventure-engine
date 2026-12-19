"""Stand-ins for Tally, the cataloguer that counts (scripts/first_floor/stasis_hold.py, specimen_archive.py,
security_hub.py). Its lines are subtitles with no recorded voice, so the player hears it answer: every Tally line plays
`tally_chirp` (a till-like run of three ticks and a bright blip: it counts as it talks), and a wrong count in front of
it plays `tally_stall` (the ticks stutter, catch, slow and grind down) while its sprite shudders (move_object).

    cd adventures/the-harvest && python3 scripts/make_tally_sfx.py      # --force overwrites a real recording

Writes audio/tally_chirp.mp3 and audio/tally_stall.mp3 (never over a file that is there, unless --force), mastered to
-18 LUFS (effects). Deterministic (tools/sfx.py).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
import numpy as np  # noqa: E402
import sfx  # noqa: E402

SR = sfx.SR


def tick(pitch=1.0, secs=0.07):
    """One counting tick: a dry click with a little glassy ring (a jar on a rack)."""
    return sfx.norm(sfx.noise(secs, 2500, 9000) * sfx.decay(secs, 0.004)
                    + 0.5 * sfx.tone([1900 * pitch, 3100 * pitch], secs, [0.02, 0.012]))


def place(out, x, at, gain=1.0):
    s = int(at * SR)
    out[s:s + len(x)] += gain * x[:max(0, len(out) - s)]


def chirp():
    out = np.zeros(int(0.55 * SR))
    for i, p in enumerate((1.0, 1.06, 1.12)):
        place(out, tick(p), 0.075 * i, 0.8)
    blip = np.sin(2 * np.pi * 1760 * sfx.t(0.16)) * sfx.decay(0.16, 0.05)
    place(out, blip, 0.25, 0.6)
    return sfx.norm(out)


def stall():
    out = np.zeros(int(1.6 * SR))
    at = 0.0
    for i, gap in enumerate((0.07, 0.07, 0.07, 0.05, 0.05, 0.05, 0.05, 0.09, 0.14, 0.22)):
        place(out, tick(1.0 + 0.04 * (i % 3)), at, 0.8)   # the same three ticks over and over, then slowing
        at += gap
    place(out, sfx.servo(0.55, lo=700, hi=260), at, 0.55)   # the motor runs down
    return sfx.norm(out)


for name, make in (('tally_chirp', chirp), ('tally_stall', stall)):
    path = f'audio/{name}.mp3'
    if os.path.exists(path) and '--force' not in sys.argv:
        continue
    sfx.save(make(), path, lufs=-18)
    print('wrote', path)
