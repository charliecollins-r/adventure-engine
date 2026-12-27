#!/usr/bin/env python3
"""Stand-in sound effects and room beds from code: short, punchy, 1990-style, no recording needed.

A builder's agent imports this from an adventure's scripts/make_audio.py, builds each sound from a few recipes, mixes
real recordings in where it has them, and saves mastered files. Python 3 with NumPy, and ffmpeg.

    import sys; sys.path.insert(0, '../../tools')          # from adventures/<id>/
    import sfx
    sfx.save(sfx.clank(), 'audio/slot_clank.mp3', lufs=-18)
    bed = sfx.bed(45, [sfx.hum(45, 120), sfx.at(sfx.drip(), 7.5, 45), sfx.at(sfx.slam(), 20, 45, gain=0.3, far=True)])
    sfx.save(bed, 'audio/ambient_cell.mp3', lufs=-30, loop=True)

Every recipe returns a mono NumPy array at 44.1 kHz. `at()` places a sound in a loop, `far=True` there makes it sound
down a corridor (duller, thinner, an echo), `load()` reads a recording, `save()` masters and writes an MP3.
See the effects in adventures/blackmarsh/scripts/make_audio.py for every recipe in use.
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

# ── boots outdoors (Follow the Water, Dec 2026): leaf litter, a gravel bar, dry sand, stone paving ──
def _env(secs, attack, tau):
    tt = t(secs)
    return np.clip(tt / attack, 0, 1) * np.exp(-tt / tau)

def _heel(secs, f0=90, tau=0.04):
    """A boot heel coming down: a short falling low tone."""
    tt = t(secs)
    return np.sin(2 * np.pi * np.cumsum(f0 + 40 * np.exp(-tt / 0.02)) / SR) * _env(secs, 0.003, tau)

def grains(secs, r, count, lo, hi, spread, tail=0.004):
    """`count` tiny clicks (pebbles or grit shifting) from the generator `r`, packed toward the start and thinning
    over `spread` seconds."""
    n = int(secs * SR)
    out = np.zeros(n)
    k = int(tail * SR)
    for t0 in np.sort(r.exponential(spread / 3, count)):
        i = int((0.006 + t0) * SR)
        if i >= n - k:
            continue
        g = band(r.standard_normal(k * 3), lo, hi)[:k] * np.exp(-np.arange(k) / (k / 4))
        out[i:i + k] += g * (0.3 + 0.7 * r.random()) * np.exp(-t0 / spread)
    return out

def _boot_step(surface, variant, weight):
    """The outdoor boot surfaces of footstep(); seeds and draws as Follow the Water's make_steps.py had them, so its
    clips come out byte for byte the same."""
    if surface == 'leaf':                       # leaf litter and soft earth: a dull thud with a dry rustle
        r = np.random.default_rng(100 + variant)
        secs = 0.35
        rustle = noise(secs, 1500 + 400 * r.random(), 7000) * _env(secs, 0.01, 0.07 + 0.03 * r.random())
        return norm(0.7 * _heel(secs, 90 / weight) + 0.6 * rustle)
    if surface == 'gravel':                     # a river's gravel bar: the heel, then pebbles shifting and knocking
        r = np.random.default_rng(300 + variant)
        secs = 0.38
        crunch = grains(secs, r, 70 + int(20 * r.random()), 1800, 8000, 0.11)
        knocks = grains(secs, r, 12, 500, 1800, 0.09, tail=0.007)
        hiss_ = noise(secs, 2500, 7000) * _env(secs, 0.008, 0.05)
        return norm(0.55 * _heel(secs, (80 + 12 * r.random()) / weight, 0.035) + 0.9 * crunch + 0.6 * knocks
                    + 0.25 * hiss_)
    if surface == 'sand':                       # dry sand: a muffled heel and a hush of sand giving, no clicks
        r = np.random.default_rng(400 + variant)
        secs = 0.4
        hush = band(noise(secs, 300, 2600), 300, 2600) * _env(secs, 0.025 + 0.01 * r.random(), 0.09)
        shh = noise(secs, 3000, 6500) * _env(secs, 0.03, 0.06) * 0.25
        heel = band(_heel(secs, (65 + 10 * r.random()) / weight, 0.05), None, 400)
        return norm(0.6 * heel + 0.8 * hush + shh)
    # stone paving in the open: a firm heel tap with a little ring in the stone, grit, the toe after the heel
    r = np.random.default_rng(500 + variant)
    secs = 0.3
    k = 0.92 + 0.16 * r.random()
    knock_ = tone([620 * k, 1350 * k, 2300 * k], secs, [0.018, 0.012, 0.008], [1.0, 0.5, 0.25])
    tap = noise(secs, 1500, 8000) * _env(secs, 0.001, 0.006)
    grit = grains(secs, r, 10, 2500, 8000, 0.05)
    toe = np.zeros(int(secs * SR))
    j = int((0.07 + 0.02 * r.random()) * SR)
    toe[j:] = (0.35 * noise(secs, 900, 5000) * _env(secs, 0.002, 0.012))[:len(toe) - j]
    return norm(0.8 * _heel(secs, (100 + 15 * r.random()) / weight, 0.025) + 0.5 * knock_ + 0.7 * tap + 0.35 * grit
                + toe)

BOOT_SURFACES = ('leaf', 'gravel', 'sand', 'stone')
SURFACES = ('concrete', 'tile', 'brick', 'wood', 'grating', 'plate') + BOOT_SURFACES

def recorded_steps(path, n=6, secs=0.45):
    """Footsteps cut from one recording of someone walking (Follow the Water's audio/steps/source/jungle_steps.mp3, and
    its audio/source/sfx/stone_steps.mp3, boots on bare stone, which Wren's Warm House plays too):
    each step from just before its onset, `secs` long with a fade, the `n` whose peaks are nearest the median (the
    most even set). Returns mono arrays at SR, in the recording's order; fewer than `n` if it has fewer steps."""
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, 's.f32')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', raw],
                       check=True)
        x = np.fromfile(raw, '<f4').astype(np.float64)
    win = int(SR * 0.01)
    e = np.sqrt(np.convolve(x ** 2, np.ones(win) / win, 'same'))
    thr, gap, on, i = e.max() * 0.18, int(SR * 0.3), [], 0
    while i < len(e):
        if e[i] > thr:
            on.append(i); i += gap
        else:
            i += 1
    cuts = [x[max(0, o - int(0.02 * SR)):o + int(secs * SR)] for o in on]
    cuts = [c * np.linspace(1, 0, len(c)) ** 0.5 for c in cuts if len(c) > int(0.3 * SR)]
    if not cuts:
        return []
    peaks = np.array([np.abs(c).max() for c in cuts])
    keep = np.argsort(np.abs(peaks - np.median(peaks)))[:n]
    return [cuts[k] for k in sorted(keep)]

def footstep(surface='concrete', variant=0, weight=1.0):
    """One footstep, about 0.2-0.4 s.
    A rubber sandal indoors: 'concrete' (dry and dull), 'tile' (wet: a sharper slap and a small splash), 'brick'
    (gritty, with a short tunnel echo), 'wood' (a shoe on old floorboards: a hollow knock and the board ringing a
    little). A boot on iron: 'grating' (an open iron grating: a bright ring and a short rattle of the bars) or 'plate'
    (an iron deck plate: a duller, lower ring). A boot outdoors (BOOT_SURFACES): 'leaf' (leaf litter and soft earth: a
    dull thud and a dry rustle), 'gravel' (a river's gravel bar: a crunch of pebbles shifting), 'sand' (dry sand: a
    soft hush, no clicks) or 'stone' (stone paving or bare rock: a firm heel tap and a little grit). `variant` (any
    int) changes the timing, pitch and grain a little so a set of steps never repeats; `weight` above 1 is a heavier
    walker (a deeper, longer thud; the outdoor boots only deepen). An unknown surface raises ValueError.
    Master a set with save_short() and check it with advkit.audio.relevel() (footsteps: -24 LUFS)."""
    if surface not in SURFACES:
        raise ValueError(f'footstep: unknown surface {surface!r} (one of {", ".join(SURFACES)})')
    if surface in BOOT_SURFACES:
        return _boot_step(surface, variant, weight)
    r = np.random.default_rng(1000 + 17 * variant + {'concrete': 0, 'tile': 1, 'brick': 2, 'wood': 4, 'grating': 5,
                                                     'plate': 6}.get(surface, 3))
    secs = 0.3 if surface == 'brick' else 0.22
    n = int(secs * SR); out = np.zeros(n)
    f0 = (62 + 10 * r.random()) / weight
    thump = np.sin(2 * np.pi * np.cumsum(f0 + 50 * decay(secs, 0.015)) / SR) * decay(secs, 0.035 * weight)
    out += 0.9 * thump
    g = r.standard_normal(n)                                    # the rubber sole slapping down, a beat after the heel
    slap_at = int((0.025 + 0.02 * r.random()) * SR)
    lo, hi = (250, 2500) if surface != 'tile' else (600, 6000)
    slap = band(g, lo, hi)[:n - slap_at] * decay(secs, 0.012 if surface == 'tile' else 0.02)[:n - slap_at]
    slap[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))     # a soft onset: rubber, not a click
    out[slap_at:] += (0.9 if surface == 'tile' else 0.55) * slap / max(1e-9, np.abs(slap).max())
    if surface == 'tile':                                       # a small splash: a few droplets and wet hiss
        s0 = slap_at + int(0.01 * SR)
        hissy = band(r.standard_normal(n - s0), 2500, 9000) * decay(secs, 0.03)[:n - s0]
        hissy[:int(0.005 * SR)] *= np.linspace(0, 1, int(0.005 * SR))
        out[s0:] += 0.25 * hissy / max(1e-9, np.abs(hissy).max())
        for k in range(3):
            d = drip(1.6 + 0.5 * r.random()) * 0.2
            d0 = s0 + int((0.02 + 0.05 * r.random()) * SR)
            m = min(len(d), n - d0); out[d0:d0 + m] += d[:m]
    if surface == 'wood':                                       # the board knocks back: a few hollow modes
        k = 0.9 + 0.2 * r.random()
        board = tone([190 * k, 410 * k, 730 * k], secs, [0.05, 0.03, 0.018], [1.0, 0.6, 0.3])
        b0 = slap_at
        out[b0:] += 0.6 * board[:n - b0] / max(1e-9, np.abs(board).max())
    if surface in ('grating', 'plate'):                         # iron rings back under the boot
        k = 0.92 + 0.16 * r.random()
        if surface == 'grating':                                # open bars: bright modes, and the bars rattle once
            ring = tone([520 * k, 1240 * k, 2310 * k, 3650 * k], secs, [0.09, 0.06, 0.04, 0.025], [1.0, 0.7, 0.5, 0.3])
            rattle = band(r.standard_normal(n), 1500, 6000) * decay(secs, 0.008)
            d = int((0.03 + 0.01 * r.random()) * SR)
            out[slap_at + d:] += 0.35 * rattle[:n - slap_at - d] / max(1e-9, np.abs(rattle).max())
        else:                                                   # a solid deck plate: low, damped
            ring = tone([240 * k, 610 * k, 1130 * k], secs, [0.06, 0.04, 0.025], [1.0, 0.5, 0.25])
        out[slap_at:] += 0.7 * ring[:n - slap_at] / max(1e-9, np.abs(ring).max())
    if surface == 'brick':                                      # grit crunching under the sole
        grit = (r.random(n) < 0.004) * r.standard_normal(n)
        grit = band(grit, 1500, 7000) * decay(secs, 0.06)
        out += 0.5 * grit / max(1e-9, np.abs(grit).max())
        dry = out.copy()                                        # and the tunnel answering once, short and dull
        for delay, gain in ((0.045, 0.35), (0.09, 0.18)):
            d = int(delay * SR); out[d:] += gain * band(dry[:n - d], None, 2500)
    a = int(0.002 * SR); out[:a] *= np.linspace(0, 1, a)
    out *= np.minimum(1, np.linspace(2.5, 0, n))               # let the tail die before the clip ends
    return norm(out)

def twist(secs=0.9):
    """Fiddly foley: tape tearing off a roll, then something twisted tight, a few small creaks and taps."""
    r = np.random.default_rng(31)
    n = int(secs * SR); out = np.zeros(n)
    tear = int(0.28 * SR)                                       # tape: a fast crackle of tiny clicks, rising then stopping
    clicks = (r.random(tear) < np.linspace(0.004, 0.03, tear)) * r.standard_normal(tear)
    out[:tear] += 0.8 * band(clicks, 1200, 9000) * np.minimum(1, np.linspace(0, 6, tear))
    for k in range(4):                                          # twisting: short squeaky creaks
        c0 = int((0.36 + 0.12 * k) * SR); c = int(0.07 * SR)
        f = 700 + 180 * k + 60 * r.random()
        tt = np.arange(c) / SR
        creak = np.sign(np.sin(2 * np.pi * f * tt)) * (r.random(c) < 0.5) * np.hanning(c)
        out[c0:c0 + c] += 0.35 * band(creak, 400, 5000)
    for k in range(2):                                          # two small taps as it's pressed into place
        tap = tone([900 + 300 * k, 2100], 0.1, [0.02, 0.01]) * 0.5
        t0 = int((0.78 + 0.05 * k) * SR); m = min(len(tap), n - t0)
        out[t0:t0 + m] += tap[:m]
    return norm(out)

def clunk(secs=0.9):
    """A heavy lock throwing: a bolt sliding, then a deep clunk with a short steel ring, no slam."""
    n = int(secs * SR); out = np.zeros(n)
    s = int(0.12 * SR)                                          # the bolt sliding home
    out[:s] += 0.3 * band(noise(0.12), 300, 2500) * np.linspace(0.3, 1, s)
    hit = np.sin(2 * np.pi * np.cumsum(55 + 90 * decay(secs, 0.02)) / SR) * decay(secs, 0.08)
    ring = tone([310, 742, 1460], secs, [0.18, 0.1, 0.05], [0.5, 0.35, 0.2])
    body = hit + 0.45 * ring + 0.35 * noise(secs, 800, 5000) * decay(secs, 0.008)
    out[s:] += body[:n - s]
    return norm(out)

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

# The platform's death sting: a recorded 1990-style "you have died" phrase (four falling notes onto a long low one;
# ElevenLabs sound generation, Dec 19 2026, the owner's ask for a classic death sound). Every adventure's
# audio/death.mp3 is made from it; the synthesised brass phrase is the fallback when the file is missing.
DEATH_STING = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sounds', 'death_sting.mp3')


def death_sting(fallback_notes=(440.0, 392.0, 349.2, 293.7)):
    """The death sting as mono samples (save() it to audio/death.mp3 at about -18 LUFS)."""
    if os.path.exists(DEATH_STING):
        return load(DEATH_STING)
    return brass(list(fallback_notes), step=0.22, hold=0.9, vib=0.02)


def loudness(path):
    err = subprocess.run(['ffmpeg', '-i', path, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    # the report is the last {...} block; ffmpeg 8 prints more after it, so cut at its closing brace
    start = err.rindex('{')
    return float(json.loads(err[start:err.index('}', start) + 1])['input_i'])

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

def loudness_short(path, min_secs=1.2):
    """Loudness in LUFS of a clip too short for loudness() (under 0.4 s the gating returns -inf): the clip is
    repeated back to back until it lasts `min_secs`, so the figure is how loud it is while it plays."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-stream_loop', '-1', '-i', path, '-t', str(min_secs), wav], check=True)
        return loudness(wav)

def save_short(x, path, lufs=-24):
    """save() for very short one-shots (footsteps, clicks): masters with loudness_short() so a 0.2 s clip lands on
    `lufs` instead of being pushed into the limiter. Same tiny fade-out, limiter and MP3 settings as save()."""
    x = np.asarray(x, dtype=np.float64)
    n = min(len(x), int(0.01 * SR)); x[-n:] *= np.linspace(1, 0, n)
    x = norm(x, 0.9)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav'); raw = os.path.join(tmp, 'x.f32')
        x.astype('<f4').tofile(raw)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', raw, wav], check=True)
        gain = lufs - loudness_short(wav)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                        '-ac', '2', '-ar', str(SR), '-c:a', 'libmp3lame', '-q:a', '3', path], check=True)
    return len(x) / SR
