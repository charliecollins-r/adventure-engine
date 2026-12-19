"""A stand-in for the Security Hub's three monitors warming up (curator_glimpse): a relay click, a degauss thunk, a
thin rising whine, a wash of static that settles into a low hum. About 1.6 s, mastered to -18 LUFS (an effect).

    cd adventures/the-harvest && python3 scripts/make_crt_power_on.py      # --force overwrites a real recording

Writes audio/crt_power_on.mp3 (never over a file that is there, unless --force). Deterministic (tools/sfx.py is seeded).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
import numpy as np  # noqa: E402
import sfx  # noqa: E402

OUT = 'audio/crt_power_on.mp3'
if os.path.exists(OUT) and '--force' not in sys.argv:
    sys.exit(0)

secs = 1.6
n = int(secs * sfx.SR)
tt = sfx.t(secs)
x = np.zeros(n)

def put(y, start, gain=1.0):
    i = int(start * sfx.SR)
    y = y[: n - i]
    x[i:i + len(y)] += gain * y

put(sfx.snap(0.25), 0.0, 0.5)                                    # the relay
thunk = np.sin(2 * np.pi * np.cumsum(38 + 50 * sfx.decay(0.7, 0.04)) / sfx.SR) * sfx.decay(0.7, 0.16)
put(thunk, 0.04, 1.0)                                            # the degauss thunk
whine_f = 1800 + 4200 * np.clip(tt / 0.5, 0, 1)                  # a thin whine climbing out of hearing
whine = np.sin(2 * np.pi * np.cumsum(whine_f) / sfx.SR) * np.clip(1 - tt / 0.9, 0, 1) * 0.08
x += whine
crackle = sfx.noise(secs, 900, 7000) * np.clip((tt - 0.25) / 0.25, 0, 1) * np.clip((1.35 - tt) / 0.5, 0, 1)
x += 0.32 * crackle                                              # the static
x += 0.18 * sfx.hum(secs, 60, 0.4) * np.clip((tt - 0.6) / 0.4, 0, 1) * np.clip((secs - tt) / 0.4, 0, 1)   # the hum it settles into

sfx.save(x, OUT, lufs=-18)
print('wrote', OUT)
