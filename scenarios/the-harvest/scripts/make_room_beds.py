#!/usr/bin/env python3
"""Room sound levels and two synthesised beds for The Harvest's first floor (from the art-and-sound review).

Run from scenarios/the-harvest:  python3 scripts/make_room_beds.py
Idempotent: originals are kept in audio/source/ (copied there the first time) and every output is rebuilt from them.

  audio/door_open_close.mp3   the room-change door, mastered to -22.5 LUFS (the loudness table's effect floor) with its tail cut to 1.1 s (it was -12.9 LUFS,
                              as loud as a voice line on every room change). Source: audio/source/door_open_close.wav.
  audio/alarm.mp3             the ship alarm, mastered to -20 LUFS (was -13.6). Source: audio/source/alarm.mp3.
  audio/music_stasis.mp3      the Stasis Hold's music, 3.9 dB quieter (the 0.18 the review asked for, at the global
                              music_volume 0.28), so it sits under the room's voices. Source: audio/source/music_stasis.mp3.
  audio/ambient_ship_drone.mp3  the ship's default bed (replaces haunted.wav, which had no licence): a low organic
                              drone that breathes slowly, with far-off hull groans and ticks. -20 LUFS, a 60 s loop.
  audio/ambient_feeding.mp3   the Feeding Station's own bed: the energy barrier's hum and crackle, wet drips into the
                              troughs and an occasional gurgle. -20 LUFS, a 40 s loop.
  audio/ambient_lab.mp3       the lab's bed, cut to a seamless 90 s stereo loop from the first part of the original 10-minute
                              recording and mastered to -20 LUFS (it was -14.6, about 5 dB over every other bed, and 9.6 MB).
                              Source: audio/source/ambient_lab.mp3.
  audio/ambient_industrial.mp3  the corridor's and the shaft's machinery bed, a seamless 24 s stereo loop at -20 LUFS (it was
                              a 7.8 MB WAV at -18). Source: audio/source/ambient_industrial.wav.
  audio/ambient_stasis_hold.mp3  the Stasis Hold's own bed (and its cataloguer close-up's): a pod hum, slow drips of
                              stasis fluid and a low pump like a heartbeat. -21 LUFS, a 48 s loop.
  audio/ambient_morgue.mp3    the morgue (it was silent): a refrigeration compressor's cold hum, now and then a tick of
                              cooling metal and a far drip. -24 LUFS, a 45 s loop.
  audio/ambient_archive.mp3   the Specimen Archive: a low drone under a crystalline shimmer (slowly beating high partials).
                              -21 LUFS, a 40 s loop.
  audio/curator_steps.mp3     the distant footsteps, mastered to -22.5 LUFS with the top cut and a long tail, so they are felt
                              through the hull (they were -40.8 LUFS, 20 dB under the room). Source: audio/source/curator_steps.mp3.
  audio/score.mp3, audio/death_sting.mp3   mastered to -20 LUFS (they were -16.7 and -25.4: the score sting was louder than
                              the pickup it follows, the generic death sting quieter than the per-death clips).
  audio/alarm_hunt.mp3, audio/noise_clang.mp3, audio/item_pickup.wav   onto the loudness table (-21, -20, -21 LUFS;
                              they were -24.4, -23.8, -23.3, heard under the effect floor). Sources in audio/source/.
Every level goes through advkit.audio.master, so `python3 tools/advkit/audio.py --check` passes on what this writes.
All synthesised here with tools/sfx.py; CC0 (made for this project).
"""
import os, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx
from advkit import audio

SR = sfx.SR
os.makedirs('audio/source', exist_ok=True)


def keep(name):
    """The original of audio/<name>, kept once in audio/source/."""
    src = os.path.join('audio/source', name)
    if not os.path.exists(src):
        shutil.copy2(os.path.join('audio', name), src)
    return src


def ff_master(src, out, lufs, extra=''):
    """Gain a recording to an exact loudness with ffmpeg, keeping its channels (measure, gain, limiter), then measure
    again (advkit.audio.lufs) and correct the gain until it lands within 0.4 LUFS: the limiter shaves a little, and a
    single pass fell up to 2 dB short, under the loudness table."""
    tmp = out + '.tmp.wav'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src] + (['-af', extra] if extra else []) + [tmp], check=True)
    gain = lufs - sfx.loudness(tmp)
    for _ in range(4):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                        '-ar', str(SR)] + (['-c:a', 'libmp3lame', '-q:a', '2'] if out.endswith('.mp3') else []) + [out], check=True)
        got = audio.lufs(out)
        if abs(got - lufs) <= 0.4:
            break
        gain += lufs - got
    os.remove(tmp)
    print(f'{out}: {got:.1f} LUFS')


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
ff_master(keep('door_open_close.wav'), 'audio/door_open_close.mp3', -22.5, 'atrim=0:1.1,afade=t=out:st=0.7:d=0.4')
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


# ── levels (round 2) ──
ff_master(keep('curator_steps.mp3'), 'audio/curator_steps.mp3', -22.5,
          'lowpass=f=1400,aecho=0.8:0.6:180|420:0.35|0.2,apad=pad_dur=1.2')
ff_master(keep('score.mp3'), 'audio/score.mp3', -20)
ff_master(keep('death_sting.mp3'), 'audio/death_sting.mp3', -20)

# ── levels (round 9: the loudness table, effects heard -29 to -21 at 0.5, i.e. files -23 to -15 LUFS) ──
ff_master(keep('alarm_hunt.mp3'), 'audio/alarm_hunt.mp3', -21)       # the hunt alarm, under the ship alarm (-20)
ff_master(keep('noise_clang.mp3'), 'audio/noise_clang.mp3', -20)
ff_master(keep('item_pickup.wav'), 'audio/item_pickup.wav', -21)     # on every pickup: under the score sting (-20)


def load_stereo(path, start, secs):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', str(start), '-t', str(secs), '-i', path, '-ac', '2',
                          '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').astype(np.float64).reshape(-1, 2)


def save_stereo_loop(x, out, lufs, secs, xf=3.0):
    """Fold the last xf seconds over the start (equal-power), then master with a plain gain like save_loop."""
    n, m = int(secs * SR), int(xf * SR)
    y = x[:n].copy()
    ramp = np.sqrt(np.linspace(0, 1, m))[:, None]
    y[:m] = y[:m] * ramp + x[n:n + m] * np.sqrt(1 - ramp ** 2)
    raw, wav = out + '.f32', out + '.tmp.wav'
    y.astype('<f4').tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw, wav], check=True)
    gain = lufs - sfx.loudness(wav)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                    '-ar', str(SR), '-c:a', 'libmp3lame', '-q:a', '3', out], check=True)
    os.remove(raw); os.remove(wav)
    print(f'{out}: {sfx.loudness(out):.1f} LUFS, {os.path.getsize(out) / 1e6:.1f} MB')


# ── the lab: a 90 s loop, at the other beds' level ──
save_stereo_loop(load_stereo(keep('ambient_lab.mp3'), 5, 94), 'audio/ambient_lab.mp3', -20, 90)

# ── the corridor (and the ventilation shaft): the machinery recording as a seamless 24 s stereo MP3 loop at the other
# beds' level (it was a 7.8 MB WAV at -18 LUFS, the loudest bed on the floor). Source: audio/source/ambient_industrial.wav.
save_stereo_loop(load_stereo(keep('ambient_industrial.wav'), 0, 27), 'audio/ambient_industrial.mp3', -20, 24)

# ── the Stasis Hold ──
L = 48
tt = sfx.t(L + 2)
pods = sfx.hum(L + 2, f=55, buzz_amt=0.15) * (0.8 + 0.2 * np.sin(2 * np.pi * tt * (4 / L)))
pods += np.sin(2 * np.pi * 220.5 * tt) * 0.03 * (0.5 + 0.5 * np.sin(2 * np.pi * tt * (3 / L)))   # a faint glassy overtone
air = sfx.norm(sfx.band(sfx.noise(L + 2, kind='brown'), 40, 500)) * 0.25
bed = seamless(pods + air, L)
beat = sfx.band(np.sin(2 * np.pi * 48 * sfx.t(0.35)) * sfx.decay(0.35, 0.08), 30, 200)
for k in range(int(L / 1.6)):                                   # the pump: lub-dub every 1.6 s, slow and low
    bed += sfx.at(beat, k * 1.6, L, gain=0.55) + sfx.at(beat, k * 1.6 + 0.28, L, gain=0.35)
for at_s, p, g in ((3.2, 0.8, 0.5), (11.7, 0.7, 0.4), (19.9, 0.85, 0.45), (28.4, 0.75, 0.5), (37.1, 0.8, 0.35), (44.0, 0.7, 0.4)):
    d = sfx.drip(p)                                             # stasis fluid, dripping into the channel
    bed += sfx.at(d, at_s, L, gain=g * 0.7) + sfx.at(d, at_s + 0.14, L, gain=g * 0.2)
save_loop(bed, 'audio/ambient_stasis_hold.mp3', -21)

# ── the morgue ──
L = 45
tt = sfx.t(L + 2)
comp = (np.sin(2 * np.pi * 60 * tt) * 0.5 + np.sin(2 * np.pi * 120 * tt) * 0.2 + np.sin(2 * np.pi * 180 * tt) * 0.06)
comp *= 0.85 + 0.15 * np.sin(2 * np.pi * tt * (2 / L))
cold = sfx.norm(sfx.band(sfx.noise(L + 2, kind='brown'), 80, 900)) * 0.12
bed = seamless(comp * 0.6 + cold, L)
for at_s in (8.4, 26.9, 38.2):                                  # cooling metal ticks
    bed += sfx.at(sfx.band(sfx.clank(2.2, 0.2), 1500, 6000) * 0.12, at_s, L)
for at_s in (15.5, 33.0):
    bed += sfx.at(sfx.drip(0.6), at_s, L, gain=0.25, far=True)
save_loop(bed, 'audio/ambient_morgue.mp3', -24)

# ── the Specimen Archive ──
L = 40
tt = sfx.t(L + 2)
drone = np.sin(2 * np.pi * 73.4 * tt) * 0.4 + np.sin(2 * np.pi * 110.1 * tt) * 0.15
shimmer = sum(np.sin(2 * np.pi * f * tt) * a * (0.5 + 0.5 * np.sin(2 * np.pi * tt * r + ph))
              for f, a, r, ph in ((1760, 0.05, 0.11, 0), (1767, 0.05, 0.13, 1.1), (2637, 0.03, 0.07, 2.0),
                                  (2642, 0.03, 0.09, 0.4), (3520, 0.015, 0.05, 1.7)))
air = sfx.norm(sfx.band(sfx.noise(L + 2, kind='brown'), 60, 700)) * 0.15
save_loop(seamless(drone + shimmer + air, L), 'audio/ambient_archive.mp3', -21)
