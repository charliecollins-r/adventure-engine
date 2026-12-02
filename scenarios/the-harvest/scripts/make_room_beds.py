#!/usr/bin/env python3
"""Room sound levels and two synthesised beds for The Harvest's first floor (from the art-and-sound review).

Run from scenarios/the-harvest:  python3 scripts/make_room_beds.py
Idempotent: originals are kept in audio/source/ (copied there the first time) and every output is rebuilt from them.

  audio/door_open_close.mp3   the room-change door, mastered to -24 LUFS with its tail cut to 1.1 s (it was -12.9 LUFS,
                              as loud as a voice line on every room change). Source: audio/source/door_open_close.wav.
  audio/alarm.mp3             the ship alarm, mastered to -20 LUFS (was -13.6). Source: audio/source/alarm.mp3.
  audio/music_stasis.mp3      the Stasis Hold's music, 3.9 dB quieter (the 0.18 the review asked for, at the global
                              music_volume 0.28), so it sits under the room's voices. Source: audio/source/music_stasis.mp3.
  audio/ambient_ship_drone.mp3  the ship's default bed (replaces haunted.wav, which had no licence): a low organic
                              drone that breathes slowly, with far-off hull groans and ticks. -20 LUFS, a 60 s loop.
  audio/ambient_feeding.mp3   the Feeding Station's own bed: the energy barrier's hum and crackle, wet drips into the
                              troughs and an occasional gurgle. -20 LUFS, a 40 s loop.
All synthesised here with tools/sfx.py; CC0 (made for this project).
"""
import os, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx

SR = sfx.SR
os.makedirs('audio/source', exist_ok=True)


def keep(name):
    """The original of audio/<name>, kept once in audio/source/."""
    src = os.path.join('audio/source', name)
    if not os.path.exists(src):
        shutil.copy2(os.path.join('audio', name), src)
    return src


def ff_master(src, out, lufs, extra=''):
    """Gain a recording to an exact loudness with ffmpeg, keeping its channels (measure, gain, limiter)."""
    tmp = out + '.tmp.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src] + (['-af', extra] if extra else []) + [tmp], check=True)
    gain = lufs - sfx.loudness(tmp)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                    '-ar', str(SR), '-c:a', 'libmp3lame', '-q:a', '2', out], check=True)
    os.remove(tmp)
    print(f'{out}: {sfx.loudness(out):.1f} LUFS')


def save_loop(x, out, lufs):
    """Master a loop to an exact loudness with a plain gain (sfx.save's limiter delays the signal a few
    milliseconds, which leaves a click at the loop seam; these beds peak well under full scale anyway)."""
    x = sfx.norm(np.asarray(x, dtype=np.float64), 0.5)
    raw, wav = out + '.f32', out + '.tmp.wav'
    x.astype('<f4').tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw, wav], check=True)
    gain = lufs - sfx.loudness(wav)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB', '-ac', '2',
                    '-ar', str(SR), '-c:a', 'libmp3lame', '-q:a', '2', out], check=True)
    os.remove(raw); os.remove(wav)
    print(f'{out}: {sfx.loudness(out):.1f} LUFS')


def seamless(x, secs, xf=2.0):
    """Fold the last `xf` seconds of x (secs + xf long) over its start, so the loop has no seam."""
    n, m = int(secs * SR), int(xf * SR)
    y = x[:n].copy()
    ramp = np.linspace(0, 1, m)
    y[:m] = y[:m] * ramp + x[n:n + m] * (1 - ramp)
    return y


# ── levels ──
ff_master(keep('door_open_close.wav'), 'audio/door_open_close.mp3', -24, 'atrim=0:1.1,afade=t=out:st=0.7:d=0.4')
ff_master(keep('alarm.mp3'), 'audio/alarm.mp3', -20)
src = keep('music_stasis.mp3')
ff_master(src, 'audio/music_stasis.mp3', sfx.loudness(src) - 3.9)


# ── the ship's drone ──
def groan(secs=3.5, f0=70, f1=48):
    """A hull groan: a low, slowly falling, slightly rough tone that swells and fades."""
    tt = sfx.t(secs)
    f = f0 + (f1 - f0) * tt / secs
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.sin(np.pi * tt / secs) ** 2
    rough = 1 + 0.25 * sfx.band(sfx.noise(secs), 8, 40) / 3
    return (np.sin(ph) + 0.35 * np.sin(2 * ph + 0.4)) * env * rough * 0.6


L = 60
tt = sfx.t(L + 2)
breath = 0.7 + 0.3 * np.sin(2 * np.pi * tt * (6 / L))          # the ship breathes: 6 slow swells a minute
drone = (np.sin(2 * np.pi * 41 * tt) * 0.55 + np.sin(2 * np.pi * 61.5 * tt + 1) * 0.25
         + np.sin(2 * np.pi * 82 * tt + 2) * 0.12 * (0.5 + 0.5 * np.sin(2 * np.pi * tt * (3 / L))))
air = sfx.norm(sfx.band(sfx.noise(L + 2, kind='brown'), 30, 320)) * 0.35
hiss = sfx.norm(sfx.band(sfx.noise(L + 2, kind='brown'), 250, 1400)) * 0.07   # air moving in the ducts, so it reads on small speakers
bed = seamless((drone + air + hiss) * breath, L)
for at_s, g, f0, f1 in ((9, 0.5, 72, 50), (31, 0.35, 64, 44), (47, 0.42, 80, 57)):
    bed += sfx.at(groan(3.5, f0, f1), at_s, L, gain=g, far=True)
for at_s in (17.3, 17.6, 40.2):                                 # distant ticks somewhere in the walls
    bed += sfx.at(sfx.band(sfx.clank(1.8, 0.3), 600, 4000) * 0.15, at_s, L, far=True)
save_loop(bed, 'audio/ambient_ship_drone.mp3', -20)

# ── the Feeding Station ──
L = 40
tt = sfx.t(L + 2)
f = 100                                                         # the barrier: a buzzing field that wavers
buzz = (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * 2 * f * tt) + 0.3 * np.sign(np.sin(2 * np.pi * 3 * f * tt)) * 0.3)
buzz *= 0.75 + 0.25 * np.sin(2 * np.pi * tt * (10 / L))
crackle = np.zeros(len(tt))
rng = np.random.default_rng(11)
for s in rng.uniform(0, L + 2, 70):                             # sparse sparks along the field
    i = int(s * SR); n = int(rng.uniform(0.004, 0.02) * SR)
    crackle[i:i + n] += rng.standard_normal(min(n, len(crackle) - i)) * rng.uniform(0.3, 1.0)
crackle = sfx.band(crackle, 1500, 9000) * 0.5
low = np.sin(2 * np.pi * 50 * tt) * 0.4
bed = seamless(sfx.band(buzz, 60, 2500) * 0.35 + crackle + low * 0.6, L)
for at_s, p, g in ((2.1, 1.0, 0.9), (5.6, 1.25, 0.7), (9.9, 0.9, 0.8), (14.2, 1.1, 0.6), (18.8, 1.0, 0.9),
                   (23.5, 1.3, 0.6), (27.1, 0.95, 0.8), (31.4, 1.15, 0.7), (35.8, 1.0, 0.85), (38.4, 1.2, 0.5)):
    d = sfx.drip(p)                                             # wet drips into the troughs, with a little room echo
    bed += sfx.at(d, at_s, L, gain=g * 0.8) + sfx.at(d, at_s + 0.11, L, gain=g * 0.25)
for at_s in (12.0, 29.5):                                       # the trough gurgles now and then
    gl = 0.0
    for k in range(9):
        b = sfx.band(sfx.noise(0.12), 150, 700) * np.hanning(int(0.12 * SR))
        gl = b if k == 0 else np.concatenate([gl, b * rng.uniform(0.4, 1.0)])
    bed += sfx.at(gl, at_s, L, gain=0.5)
save_loop(bed, 'audio/ambient_feeding.mp3', -20)
