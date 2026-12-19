"""Procedural stand-in audio for the intro cinematic (setting.intro_scenes), until the ElevenLabs clips arrive.

    cd adventures/the-harvest && python3 scripts/make_intro_placeholders.py      # needs NumPy and ffmpeg

Writes intro/audio/music_dread.mp3, sting_dread.mp3, title_hit.mp3, rumble.mp3, rumble_deep.mp3, rumble_hold.mp3 and blast.mp3 where they do not exist yet (real audio is never overwritten;
pass --force to regenerate every stand-in).
Deterministic (seeded).
"""
import os, subprocess, sys, tempfile, wave
import numpy as np

SR = 44100
rng = np.random.default_rng(11)

def t(sec): return np.arange(int(sec * SR)) / SR
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < lo) | (f > hi)] = 0; return np.fft.irfft(X, len(x))
def noise(sec): return rng.normal(size=int(sec * SR))
def write(path, x, br='128k'):
    if os.path.exists(path) and '--force' not in sys.argv: return
    x = np.clip(x / (np.abs(x).max() + 1e-9) * 0.8, -1, 1)
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f: tmp = f.name
    w = wave.open(tmp, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-b:a', br, path], check=True); os.remove(tmp)
def add(x, i, b):
    m = max(0, min(len(b), len(x) - i)); x[i:i + m] += b[:m]
def ramp(n, a, b): return np.linspace(a, b, n)
def thump(sec, f0=55, decay=9):
    tt = t(sec); return np.sin(2 * np.pi * (f0 - 20 * tt) * tt) * np.exp(-tt * decay)

def dread_sting():  # the ship revealed: a heavy hit and a screeching dissonant cluster that hangs and dies
    dur = 6.5; tt = t(dur); n = len(tt)
    hit = np.sin(2 * np.pi * (46 - 14 * tt) * tt) * np.exp(-tt * 2.2) + 0.6 * band(noise(dur), 40, 500) * np.exp(-tt * 5)
    cluster = np.zeros(n)
    for f in (98, 103.8, 146.8, 155.6, 207.7, 220):            # minor seconds stacked: no consonance anywhere
        trem = 0.75 + 0.25 * np.sin(2 * np.pi * (7 + f % 3) * tt)
        cluster += np.sin(2 * np.pi * f * tt + f) * trem
    cluster *= np.minimum(1, tt / 0.04) * np.exp(-tt * 0.45) / 6
    screech = band(noise(dur), 2400, 5200) * np.exp(-tt * 1.4) * np.minimum(1, tt / 0.3) * 0.25
    return hit + 0.9 * cluster + screech
def music_dread():  # under the ship and the abduction: a low beating cluster, a slow throb, distant groans; loopable
    dur = 40; tt = t(dur)
    x = sum(np.sin(2 * np.pi * f * tt + i) for i, f in enumerate((41.2, 43.65, 55, 58.27))) / 4
    x *= 0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * tt) ** 2                    # a slow throb
    x += 0.35 * band(noise(dur), 30, 160) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * tt))
    for s0 in (6.0, 19.0, 31.0):                                         # distant metal groans
        i = int(s0 * SR); g = t(4.0)
        add(x, i, 0.25 * np.sin(2 * np.pi * (70 + 25 * np.sin(2 * np.pi * 0.4 * g)) * g) * np.sin(np.pi * g / 4.0))
    n = 3 * SR; r = np.linspace(0, 1, n); y = x[:-n].copy(); y[:n] = x[:n] * r + x[-n:] * (1 - r)   # seamless loop
    return y

def title_hit():  # the title card: one deep hit with a long, dark tail (no melody: the silence after the beam stays)
    dur = 5.5; tt = t(dur)
    boom = np.sin(2 * np.pi * (48 - 14 * np.clip(tt, 0, 1)) * tt) * np.exp(-tt * 1.1)
    body = band(noise(dur), 30, 180) * np.exp(-tt * 2.2) * 0.6
    air = band(noise(dur), 1500, 6000) * np.exp(-tt * 9) * 0.25
    return boom + body + air
def rumble():  # the harvester arriving overhead: a sub-bass swell felt more than heard, 9 s, peaks at ~6 s, fades
    dur = 9; tt = t(dur); e = np.clip(tt / 6, 0, 1) ** 1.6 * np.exp(-np.maximum(0, tt - 6.5) * 1.4)
    x = band(noise(dur), 25, 120) + 0.7 * np.sin(2 * np.pi * (31 + 3 * np.sin(2 * np.pi * 0.17 * tt)) * tt)
    x += 0.25 * band(noise(dur), 200, 900) * (np.sin(2 * np.pi * 0.9 * tt) > 0.3)   # hull groans
    return x * e

def rumble_deep():  # the stars shot into the reveal: a sub-bass rumble that builds for 15 s and holds (owner: more bass)
    dur = 18; tt = t(dur); e = np.clip(tt / 15, 0, 1) ** 1.4 * np.clip((dur - tt) / 1.5, 0, 1)
    x = 1.2 * band(noise(dur), 22, 90) + 0.9 * np.sin(2 * np.pi * (29 + 2.5 * np.sin(2 * np.pi * 0.11 * tt)) * tt)
    x += 0.5 * np.sin(2 * np.pi * (43.5 + 1.5 * np.sin(2 * np.pi * 0.07 * tt)) * tt)          # a second low note, beating
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.35 * tt) ** 2                                      # it surges
    x += 0.18 * band(noise(dur), 150, 700) * np.clip((tt - 6) / 9, 0, 1)                       # hull strain, late
    return x * e
def rumble_hold():  # the same rumble already at full strength, for the reveal and the beam (it carries the build on)
    dur = 12; tt = t(dur); e = np.clip(tt / 0.25, 0, 1) * np.clip((dur - tt) / 1.5, 0, 1)
    x = 1.2 * band(noise(dur), 22, 90) + 0.9 * np.sin(2 * np.pi * (29 + 2.5 * np.sin(2 * np.pi * 0.11 * tt)) * tt)
    x += 0.5 * np.sin(2 * np.pi * (43.5 + 1.5 * np.sin(2 * np.pi * 0.07 * tt)) * tt)
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * 0.35 * tt) ** 2
    x += 0.18 * band(noise(dur), 150, 700)
    return x * e
def blast():  # the moment before the title: a huge low impact with a long sub tail (owner: more of a blast)
    dur = 6; tt = t(dur)
    crack = band(noise(dur), 200, 5000) * np.exp(-tt * 14) * 0.9
    boom = np.sin(2 * np.pi * (70 - 40 * np.clip(tt / 0.8, 0, 1)) * tt) * np.exp(-tt * 0.9) * 1.3
    body = band(noise(dur), 20, 140) * np.exp(-tt * 1.3) * 1.1
    return crack + boom + body

os.makedirs('intro/audio', exist_ok=True)
for name, fn in [('sting_dread', dread_sting), ('music_dread', music_dread),
                 ('title_hit', title_hit), ('rumble', rumble), ('rumble_deep', rumble_deep), ('rumble_hold', rumble_hold), ('blast', blast)]:
    write(f'intro/audio/{name}.mp3', fn())
print('intro placeholder audio written')
