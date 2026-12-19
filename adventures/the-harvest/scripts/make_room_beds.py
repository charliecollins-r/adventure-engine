#!/usr/bin/env python3
"""Room sound levels and two synthesised beds for The Harvest's first floor (from the art-and-sound review).

Run from adventures/the-harvest:  python3 scripts/make_room_beds.py
Idempotent: originals are kept in audio/source/ (copied there the first time) and every output is rebuilt from them.

  audio/door_open_close.mp3   the room-change door: a living ship's iris unsealing with a breath of air, sliding open with a wet
                              rasp over a servo's moan and seating with a soft thud, 1.1 s, made here (ship_door()), mastered
                              to -22.5 LUFS (the loudness table's effect floor). It replaces a CC BY-NC recording (Dec 19 2026).
  audio/alarm.mp3             the ship alarm, mastered to -20 LUFS (was -13.6). Source: audio/source/alarm.mp3.
  audio/ambient_ship_drone.mp3  the ship's default bed (replaces haunted.wav, which had no licence): a low organic
                              drone that breathes slowly, with far-off hull groans and ticks. -20 LUFS, a 60 s loop.
  audio/ambient_feeding.mp3   the Feeding Station's own bed: the energy barrier's hum and crackle, wet drips into the
                              troughs and an occasional gurgle. -20 LUFS, a 40 s loop.
  audio/ambient_lab.mp3       the lab's bed, made here (lab_bed()): equipment hum, vent air, bubbling specimen tanks, alien
                              instruments chirping and a scanner sweep, a seamless 90 s stereo loop at -20 LUFS. It replaces a
                              recording whose licence couldn't be shown (Dec 19 2026).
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


def save_wav(x, path):
    """A mono float array as a 16-bit WAV (a temp file for ff_master)."""
    raw = path + '.f32'
    sfx.norm(np.asarray(x, dtype=np.float64), 0.9).astype('<f4').tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw, path], check=True)
    os.remove(raw)


def ship_door(secs=1.1):
    """The room-change door on a living ship: an iris of hide and chitin that unseals with a breath of air, slides open
    with a wet, rasping hiss over a servo's moan, and settles with a soft, heavy thud and a low hull resonance. Its own
    seeded noise, so the beds below keep theirs (sfx.noise draws from one shared generator)."""
    g = np.random.default_rng(156)
    n = int(secs * SR); tt = sfx.t(secs); out = np.zeros(n)
    wn = lambda s: g.standard_normal(int(s * SR))
    # 1. the seal giving: a short sucking pop and a burst of pressurised air
    pop = sfx.band(wn(0.05), 200, 1800) * sfx.decay(0.05, 0.012)
    out[:len(pop)] += 0.9 * pop
    burst = sfx.band(wn(0.35), 1800, 9000) * sfx.decay(0.35, 0.09)
    out[int(0.02 * SR):int(0.02 * SR) + len(burst)] += 0.45 * burst
    # 2. the iris sliding open: band noise whose centre falls (a rasp of plates over wet membrane), with a slow flutter
    s0, sl = int(0.06 * SR), 0.62
    k = int(sl * SR); ts = sfx.t(sl)
    env = np.sin(np.pi * np.clip(ts / sl, 0, 1)) ** 1.5
    rasp = np.zeros(k)
    for lo, hi, a in ((300, 900, 0.5), (900, 2600, 0.35), (2600, 6000, 0.15)):
        rasp += a * sfx.band(wn(sl), lo, hi)
    rasp *= env * (0.75 + 0.25 * np.sin(2 * np.pi * 23 * ts)) * np.linspace(1.0, 0.6, k)
    out[s0:s0 + k] += 0.8 * rasp
    # a servo's moan under it, falling as the iris opens (organic: a little vibrato, no square buzz)
    f = 180 - 70 * ts / sl + 4 * np.sin(2 * np.pi * 6 * ts)
    moan = (np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)) * env
    out[s0:s0 + k] += 0.35 * moan
    # 3. the iris seating: a soft, heavy thud (no metal ring) and the hull answering low
    s1 = int(0.66 * SR); m = n - s1; tm = sfx.t(m / SR)
    thud = np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-tm / 0.02)) / SR) * np.exp(-tm / 0.09)
    knock = sfx.band(wn(m / SR), 120, 900) * np.exp(-tm / 0.015)
    hull = (np.sin(2 * np.pi * 63 * tm) + 0.4 * np.sin(2 * np.pi * 97 * tm)) * np.exp(-tm / 0.22)
    out[s1:] += 0.9 * thud + 0.35 * knock + 0.25 * hull
    fade = np.clip((secs - tt) / 0.12, 0, 1)                     # never a click at the end
    return sfx.band(out * fade, 35, 12000)


# ── the room-change door (made here since Dec 19 2026: it replaces a CC BY-NC recording that a commercial release can't ship) ──
save_wav(ship_door(), 'audio/_door.wav')
ff_master('audio/_door.wav', 'audio/door_open_close.mp3', -22.5)
os.remove('audio/_door.wav')
ff_master(keep('alarm.mp3'), 'audio/alarm.mp3', -20)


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
def lab_bed(secs):
    """The Processing Lab (made here since Dec 19 2026; the recording it replaces had no licence that could be shown): a
    stereo bed of the lab's machines. Equipment hum with a faint high whine, air through the vents, specimen tanks
    bubbling slowly (left and right), alien instruments chirping now and then, and a scanner sweeping every half
    minute. Its own seeded noise, so the other beds keep theirs."""
    g = np.random.default_rng(212)
    tt = sfx.t(secs); n = len(tt)
    wn = lambda s: g.standard_normal(int(s * SR))
    def brown(s, lo, hi):
        x = np.cumsum(wn(s)); x -= np.convolve(x, np.ones(2000) / 2000, 'same')
        return sfx.norm(sfx.band(x, lo, hi))
    hum = (np.sin(2 * np.pi * 58 * tt) * 0.5 + np.sin(2 * np.pi * 116 * tt + 0.7) * 0.22
           + np.sin(2 * np.pi * 174 * tt + 1.9) * 0.08) * (0.85 + 0.15 * np.sin(2 * np.pi * tt / 11))
    whine = np.sin(2 * np.pi * np.cumsum(4180 + 6 * np.sin(2 * np.pi * tt / 7)) / SR) * 0.003
    air = brown(secs, 60, 900) * 0.22 + sfx.norm(sfx.band(wn(secs), 1200, 5000)) * 0.018
    mono = hum + whine + air
    L, R = mono.copy(), mono.copy()
    # the tanks: soft bubbles rising, a cluster every couple of seconds, one tank nearer each side
    def bubble(p):
        s = 0.09; ts = sfx.t(s)
        f = (260 + 900 * (ts / s) ** 0.6) * p
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * ts / s) ** 2
    for side, base in ((L, 0.0), (R, 0.9)):
        tnow = base
        while tnow < secs - 1:
            for j in range(g.integers(2, 6)):
                b = bubble(g.uniform(0.7, 1.4)) * g.uniform(0.04, 0.1)
                i = int((tnow + j * g.uniform(0.05, 0.16)) * SR)
                side[i:i + len(b)] += b[:max(0, n - i)]
                other = R if side is L else L                  # a little of each tank in the other ear
                other[i:i + len(b)] += 0.3 * b[:max(0, n - i)]
            tnow += g.uniform(1.4, 3.2)
    # the instruments: short FM chirps, quiet, never a melody
    for at_s in np.sort(g.uniform(1, secs - 2, 14)):
        s = g.uniform(0.08, 0.22); ts = sfx.t(s); f0 = g.choice([1310, 1750, 2090, 2630])
        f = f0 * (1 + g.choice([-0.2, 0.15, 0.3]) * ts / s)
        ph = 2 * np.pi * np.cumsum(f) / SR
        c = np.sin(ph + 1.5 * np.sin(1.5 * ph)) * np.clip(ts / 0.01, 0, 1) * np.exp(-ts / (s / 2.5)) * 0.035
        i = int(at_s * SR); pan = g.uniform(0.2, 0.8)
        L[i:i + len(c)] += (1 - pan) * c; R[i:i + len(c)] += pan * c
    # the scanner: a slow filtered sweep, left to right, every 30 s
    for at_s in (8.0, 38.0, 68.0):
        s = 3.0; ts = sfx.t(s); k = len(ts)
        sweep = sfx.band(wn(s), 500, 2500) * np.sin(np.pi * ts / s) ** 2 * 0.05
        sweep += np.sin(2 * np.pi * np.cumsum(330 + 120 * ts / s) / SR) * np.sin(np.pi * ts / s) ** 2 * 0.03
        i = int(at_s * SR); pan = ts / s
        L[i:i + k] += (1 - pan) * sweep
        R[i:i + k] += pan * sweep
    return np.stack([L, R], axis=1)


save_stereo_loop(lab_bed(93), 'audio/ambient_lab.mp3', -20, 90)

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
