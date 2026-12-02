#!/usr/bin/env python3
"""Stand-in sound effects and room beds from code: short, punchy, 1990-style, no recording needed.

A builder's agent imports this from a scenario's scripts/make_audio.py, builds each sound from a few recipes, mixes
real recordings in where it has them, and saves mastered files. Python 3 with NumPy, and ffmpeg.

    import sys; sys.path.insert(0, '../../tools')          # from scenarios/<id>/
    import sfx
    sfx.save(sfx.clank(), 'audio/slot_clank.mp3', lufs=-18)
    bed = sfx.bed(45, [sfx.hum(45, 120), sfx.at(sfx.drip(), 7.5, 45), sfx.at(sfx.slam(), 20, 45, gain=0.3, far=True)])
    sfx.save(bed, 'audio/ambient_cell.mp3', lufs=-30, loop=True)

Every recipe returns a mono NumPy array at 44.1 kHz. `at()` places a sound in a loop, `far=True` there makes it sound
down a corridor (duller, thinner, an echo), `load()` reads a recording, `save()` masters and writes an MP3.
See the effects in scenarios/isolation/scripts/make_audio.py for every recipe in use.
"""
import json, os, subprocess, tempfile
import numpy as np

SR = 44100
rng = np.random.default_rng(7)

def t(secs):
    return np.arange(int(secs * SR)) / SR

def decay(secs, tau):
    return np.exp(-t(secs) / tau)

def band(x, lo=None, hi=None):
    """Band-pass with an FFT (fine for stand-ins)."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    if lo: X[f < lo] = 0
    if hi: X[f > hi] = 0
    return np.fft.irfft(X, len(x))

def noise(secs, lo=None, hi=None, kind='white'):
    n = int(secs * SR)
    x = rng.standard_normal(n)
    if kind == 'brown':
        x = np.cumsum(x); x -= np.convolve(x, np.ones(2000) / 2000, 'same')
    x = band(x, lo, hi) if (lo or hi) else x
    return x / max(1e-9, np.abs(x).max())

def norm(x, peak=0.9):
    return x / max(1e-9, np.abs(x).max()) * peak

def tone(freqs, secs, taus, amps=None):
    """A struck object: sine partials, each with its own decay."""
    amps = amps or [1] * len(freqs)
    return sum(a * np.sin(2 * np.pi * f * t(secs)) * decay(secs, d) for f, d, a in zip(freqs, taus, amps))

# ── effects ──
def clank(pitch=1.0, secs=0.6):
    """Metal on metal: a food slot, a tray, a cell door's latch."""
    hit = tone([523 * pitch, 1371 * pitch, 2210 * pitch, 3480 * pitch], secs, [0.25, 0.12, 0.08, 0.05], [1, 0.7, 0.5, 0.3])
    return norm(hit + 0.6 * noise(secs, 1500, 8000) * decay(secs, 0.01))

def slam(secs=1.8):
    """A heavy steel door: a low thump, a clank and the room ringing after it."""
    thump = np.sin(2 * np.pi * np.cumsum(45 + 60 * decay(secs, 0.05)) / SR) * decay(secs, 0.25)
    ring = 0.5 * noise(secs, 80, 900) * decay(secs, 0.6)
    return norm(thump + 0.4 * clank(0.55, secs) + ring)

def knock(times=3, gap=0.18, pitch=1.0):
    """Knocking on a pipe: a hollow resonance, a few times."""
    one = tone([180 * pitch, 540 * pitch, 990 * pitch], 0.4, [0.12, 0.06, 0.03], [1, 0.5, 0.25])
    out = np.zeros(int((gap * times + 0.5) * SR))
    for i in range(times):
        s = int(i * gap * SR); out[s:s + len(one)] += one * (1 - 0.15 * i)
    return norm(out)

def flush(secs=3.0):
    """A prison toilet: a rush of water swelling, gurgling and draining away."""
    x = noise(secs, 300, 3500)
    swell = np.clip(t(secs) / 0.25, 0, 1) * np.exp(-np.clip(t(secs) - 0.8, 0, None) / 0.9)
    gurgle = 0.75 + 0.25 * np.sin(2 * np.pi * (7 + 3 * np.sin(2 * np.pi * 0.7 * t(secs))) * t(secs))
    return norm(x * swell * gurgle)

def rasp(strokes=6, rate=4.0):
    """A hacksaw: strokes of filtered noise, push and pull at different pitches."""
    one = 1 / rate
    out = []
    for i in range(strokes):
        x = noise(one, 1800 if i % 2 else 1200, 7000 if i % 2 else 5000)
        env = np.sin(np.pi * t(one) / one) ** 0.6
        out.append(x * env * (0.85 if i % 2 else 1))
    return norm(np.concatenate(out))

def buzz(secs=3.0, f=170, fall=0.06):
    """A small drone or quadcopter going over: buzzing rotors, the pitch falling as it passes."""
    ft = f * (1 - fall * t(secs) / secs)
    ph = 2 * np.pi * np.cumsum(ft) / SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 9))
    rotor = 0.7 + 0.3 * np.sin(2 * np.pi * 31 * t(secs))
    fade = np.minimum(np.clip(t(secs) / 0.6, 0, 1), np.clip((secs - t(secs)) / 0.8, 0, 1))
    return norm(band(saw * rotor, 80, 4000) * fade)

def servo(secs=0.7, lo=500, hi=850):
    """A camera motor turning: a whine that rises, with a gear buzz."""
    ft = lo + (hi - lo) * np.clip(t(secs) / secs, 0, 1)
    ph = 2 * np.pi * np.cumsum(ft) / SR
    sq = np.sign(np.sin(ph)) * 0.3 + np.sin(ph)
    env = np.minimum(np.clip(t(secs) / 0.05, 0, 1), np.clip((secs - t(secs)) / 0.08, 0, 1))
    return norm(band(sq * env, 200, 5000)) * 0.8

def snap(secs=0.5):
    """A padlock or a bolt giving: a hard click and a short metal ring."""
    click = noise(secs, 2000, 12000) * decay(secs, 0.004)
    return norm(click + 0.5 * tone([2250, 3900], secs, [0.06, 0.03]))

def drip(pitch=1.0):
    """A water drop: a quick upward blip."""
    secs = 0.12
    ft = (700 + 1400 * np.clip(t(secs) / 0.04, 0, 1)) * pitch
    return norm(np.sin(2 * np.pi * np.cumsum(ft) / SR) * decay(secs, 0.025))

def chime(notes=(1318.5, 1975.5), gap=0.09):
    """A Sierra-style pickup: two quick bell notes."""
    out = np.zeros(int((gap * len(notes) + 0.8) * SR))
    for i, f in enumerate(notes):
        b = np.sin(2 * np.pi * f * t(0.8) + 2.5 * decay(0.8, 0.2) * np.sin(2 * np.pi * 3.5 * f * t(0.8))) * decay(0.8, 0.25)
        s = int(i * gap * SR); out[s:s + len(b)] += b
    return norm(out)

def brass(notes, step=0.12, hold=0.5, vib=0.0):
    """A short FM brass phrase: a score sting going up, a death sting going down."""
    out = np.zeros(int((step * len(notes) + hold + 0.4) * SR))
    for i, f in enumerate(notes):
        secs = (hold if i == len(notes) - 1 else step) + 0.25
        ff = f * (1 + vib * np.sin(2 * np.pi * 5 * t(secs)) * np.clip(t(secs) / 0.2, 0, 1))
        ph = 2 * np.pi * np.cumsum(ff) / SR
        env = np.clip(t(secs) / 0.03, 0, 1) * np.exp(-np.clip(t(secs) - (secs - 0.25), 0, None) / 0.08)
        idx = 3 * np.clip(t(secs) / 0.06, 0, 1)
        n = np.sin(ph + idx * np.sin(ph)) * env
        s = int(i * step * SR); out[s:s + len(n)] += n[:len(out) - s]
    return norm(out)

# ── beds ──
def hum(secs, f=120.0, buzz_amt=0.3):
    """Fluorescent tubes or mains hum: a low tone with a little buzz."""
    x = np.sin(2 * np.pi * f * t(secs)) + 0.4 * np.sin(2 * np.pi * 2 * f * t(secs)) + buzz_amt * np.sign(np.sin(2 * np.pi * f * t(secs))) * 0.2
    return x * 0.25

def wind(secs, lo=150, hi=1200):
    """Wind: noise whose loudness and brightness drift slowly."""
    x = noise(secs, lo, hi, 'brown')
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * t(secs) / secs * 3 + 1.3) * np.sin(2 * np.pi * t(secs) / secs * 5)
    return norm(x * swell) * 0.6

def hiss(secs, swells=4):
    """Steam escaping: high noise that swells and falls."""
    x = noise(secs, 2500, 12000)
    return x * (0.35 + 0.3 * np.sin(2 * np.pi * swells * t(secs) / secs) ** 2) * 0.5

def throb(secs, f=42, rate=1.1):
    """A boiler or machine deep in the walls: a low tone that pulses."""
    return np.sin(2 * np.pi * f * t(secs)) * (0.6 + 0.4 * np.sin(2 * np.pi * rate * t(secs))) * 0.6

def running_water(secs):
    """A shower running or a tap left on: steady bright noise with a slight flutter."""
    return noise(secs, 400, 7000) * (0.85 + 0.15 * np.sin(2 * np.pi * 9 * t(secs))) * 0.35

def fan(secs, f=95, blades=4, rps=12):
    """An extractor fan: a motor hum chopped by its blades."""
    return (np.sin(2 * np.pi * f * t(secs)) * 0.5 + noise(secs, 200, 1500) * 0.3) * (0.8 + 0.2 * np.sin(2 * np.pi * blades * rps * t(secs))) * 0.5

# ── putting it together ──
def distant(x):
    """Down a corridor: duller, thinner, with a concrete echo."""
    y = band(x, 180, 1800)
    out = np.zeros(len(y) + int(0.5 * SR))
    for d, g in ((0, 1.0), (0.09, 0.35), (0.19, 0.2), (0.31, 0.1)):
        s = int(d * SR); out[s:s + len(y)] += g * y
    return out

def at(x, start, loop_secs, gain=1.0, far=False):
    """Place a sound at `start` seconds in a loop of `loop_secs`; whatever runs past the end wraps to the start.
    `far=True` puts it down a corridor (see distant())."""
    x = distant(x) if far else x
    out = np.zeros(int(loop_secs * SR))
    idx = (np.arange(len(x)) + int(start * SR)) % len(out)
    np.add.at(out, idx, gain * x)
    return out

def bed(secs, layers):
    """Sum layers (each already `secs` long, or placed with at()) into one loop."""
    out = np.zeros(int(secs * SR))
    for layer in layers:
        out[:min(len(out), len(layer))] += layer[:len(out)]
    return out

def load(path, start=0.0, end=None, pitch=1.0):
    """Read part of a recording as mono 44.1 kHz; `pitch` above 1 plays it higher and shorter."""
    args = ['ffmpeg', '-loglevel', 'error', '-ss', str(start)] + (['-to', str(end)] if end else []) + ['-i', path]
    af = f'asetrate={int(SR * pitch)},aresample={SR}' if pitch != 1 else 'anull'
    raw = subprocess.run(args + ['-af', af, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').astype(np.float64)

def loudness(path):
    err = subprocess.run(['ffmpeg', '-i', path, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float(json.loads(err[err.rindex('{'):])['input_i'])

def save(x, path, lufs=-18, loop=False):
    """Master to an exact loudness in LUFS (measure, then gain and a limiter) and write an MP3. Effects: about -18;
    room beds: about -30. Loops get no fades at the seam (place sounds with at() so they wrap); one-shots get a tiny
    fade-out so they never click."""
    x = np.asarray(x, dtype=np.float64)
    if not loop:
        n = min(len(x), int(0.01 * SR)); x[-n:] *= np.linspace(1, 0, n)
    x = norm(x, 0.9)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav'); raw = os.path.join(tmp, 'x.f32')
        x.astype('<f4').tofile(raw)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw, wav], check=True)
        gain = lufs - loudness(wav)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                        '-ac', '2', '-ar', str(SR), '-c:a', 'libmp3lame', '-q:a', '3', path], check=True)
    return len(x) / SR
