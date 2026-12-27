"""Tilly's attic ambience, audio/attic_rain.mp3: the owner's recorded rain (audio/source/attic_rain_real.mp3, made in
ElevenLabs Sound Effects from the runbook's rain_bed step) cut to a seamless loop with a 2 s crossfade and mastered to
-20 LUFS, then played forwards and backwards (a 36 s round). Without that file it falls back to the old synthesised rain (soft rain on the roof, the odd heavier drip, a
far-off rumble, a creak of old beams; a seamless 60 s loop).
Also the chimes, the sad trombone, the door creak and the chest lid. Every file is mastered by
tools/advkit/audio.py (measure, gain, limiter, measure again), never ffmpeg's one-pass loudnorm (it misses short clips).
Run from the adventure folder: python3 scripts/make_ambience.py (needs NumPy and ffmpeg)."""
import numpy as np, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio
SR = 44100; T = 60; N = SR * T
rng = np.random.default_rng(7)

def lowpass(x, a):  # one-pole
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += a * (x[i] - acc); y[i] = acc
    return y

def lp_fft(x, cutoff, lo=0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    X[(f > cutoff) | (f < lo)] = 0
    return np.fft.irfft(X, len(x))

REAL_RAIN = 'audio/source/attic_rain_real.mp3'
if os.path.exists(REAL_RAIN):
    # a 20 s take of steady rain: cut where the 2 s after the cut sound most like the start, crossfaded (equal power)
    secs, lufs = audio.seamless_loop(REAL_RAIN, 'audio/attic_rain.mp3', bpm=60, beats=18, crossfade=2.0, lufs_target=-20.0)
    # Dec 27 2026 (the polish review, audio.py --check: an 18 s bed comes round too often): the loop, then the same loop
    # backwards (rain reads the same either way; both seams join a sample to itself), so it comes round every 36 s
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as tmp:
        one = os.path.join(tmp, 'one.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/attic_rain.mp3', one], check=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', one, '-filter_complex',
                        '[0]asplit[a][b];[b]areverse[r];[a][r]concat=n=2:v=0:a=1', '-b:a', '128k',
                        'audio/attic_rain.mp3'], check=True)
    print(f'wrote audio/attic_rain.mp3 (the recorded rain, a {secs:.1f} s loop and the same backwards)', round(lufs, 1), 'LUFS')

# rain bed: band-limited noise, gently swelling (periods divide 60 s, so it loops)
bed = lp_fft(rng.standard_normal(N), 5200, 180)
t = np.arange(N) / SR
bed *= 0.75 + 0.18 * np.sin(2 * np.pi * t / 20) + 0.07 * np.sin(2 * np.pi * t / 7.5 + 1)
bed /= np.abs(bed).max()
roof = lp_fft(rng.standard_normal(N), 700, 40); roof /= np.abs(roof).max()
out = 0.32 * bed + 0.35 * roof

# patter: many tiny droplet ticks on the roof
def tick(freq, dur, amp):
    n = int(SR * dur); tt = np.arange(n) / SR
    return amp * np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 90) * (rng.random() * 0.5 + 0.5)
for _ in range(2600):
    p = rng.integers(0, N - 4000); s = tick(rng.uniform(1800, 5200), 0.03, rng.uniform(0.02, 0.07))
    out[p:p + len(s)] += s
# heavier drips (a gutter by the window), every few seconds
for _ in range(16):
    p = rng.integers(0, N - 20000); n = int(SR * 0.25); tt = np.arange(n) / SR
    f = 900 * np.exp(-tt * 6) + 500
    s = 0.16 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 22)
    out[p:p + n] += s
# two far-off rumbles of thunder, very soft
for start in (14, 43):
    p = start * SR; n = 6 * SR; tt = np.arange(n) / SR
    env = (1 - np.exp(-tt * 2.5)) * np.exp(-tt * 0.7)
    r = lp_fft(rng.standard_normal(n), 120, 25); r /= np.abs(r).max()
    out[p:p + n] += 0.5 * r * env
# an old beam creaks once
p = 29 * SR; n = int(SR * 0.9); tt = np.arange(n) / SR
f = 140 + 40 * np.sin(2 * np.pi * 3 * tt)
saw = 2 * ((np.cumsum(f) / SR) % 1) - 1
cre = lp_fft(saw * (1 + 0.6 * rng.standard_normal(n)), 1400, 90)
out[p:p + n] += 0.12 * cre / np.abs(cre).max() * np.sin(np.pi * tt / tt[-1])

# seamless loop: crossfade the last 2 s into the start
xf = 2 * SR; w = np.linspace(0, 1, xf)
out[:xf] = out[:xf] * w + out[-xf:] * (1 - w); out = out[:-xf]
if not os.path.exists(REAL_RAIN):
    print('wrote audio/attic_rain.mp3', round(audio.master_array(out, SR, 'audio/attic_rain.mp3', -25, limit=0.7), 1), 'LUFS')

# little music-box chimes: picking something up, combining two things, and the door opening (win)
def bell(freq, dur=0.9, amp=0.5):
    n = int(SR * dur); tt = np.arange(n) / SR
    return amp * (np.sin(2 * np.pi * freq * tt) + 0.35 * np.sin(2 * np.pi * freq * 2.76 * tt) * np.exp(-tt * 9)) * np.exp(-tt * 5)
def tune(notes, gap, name):
    n = int(SR * (gap * len(notes) + 1.2)); y = np.zeros(n)
    for i, f in enumerate(notes):
        b = bell(f); p = int(SR * gap * i); y[p:p + len(b)] += b
    print(f'wrote audio/{name}.mp3', round(audio.master_array(y, SR, f'audio/{name}.mp3', -20, limit=0.79), 1), 'LUFS')
C5, E5, G5, C6, A5, D5 = 523.25, 659.25, 783.99, 1046.5, 880.0, 587.33
tune([G5, C6], 0.11, 'pickup')
tune([C5, E5, G5, C6], 0.09, 'combine')
tune([C5, E5, G5, C6, G5, A5, C6, E5 * 2], 0.16, 'win')
tune([E5 * 2, G5 * 2], 0.07, 'score')   # a quick high sparkle when the score goes up

# the joke death: a sad trombone, wah wah wah waaah (a muted brassy saw sliding down)
def wah(f0, f1, dur, amp=0.5):
    n = int(SR * dur); tt = np.arange(n) / SR
    f = np.linspace(f0, f1, n) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * tt) * (tt > dur * 0.4))
    ph = np.cumsum(f) / SR
    saw = sum(np.sin(2 * np.pi * k * ph) / k for k in range(1, 9))
    env = np.minimum(1, tt / 0.04) * np.minimum(1, (dur - tt) / 0.12) * (0.6 + 0.4 * np.sin(np.pi * np.minimum(tt / 0.25, 1)))
    return amp * lp_fft(saw * env, 1500, 60)
y = np.concatenate([wah(294, 285, 0.42), wah(277, 268, 0.42), wah(262, 252, 0.42), wah(247, 220, 1.3)])
print('wrote audio/wah_wah.mp3', round(audio.master_array(y, SR, 'audio/wah_wah.mp3', -20, limit=0.79), 1), 'LUFS')

# the round door easing open: a slow wooden creak (a rough saw sweeping in pitch through a woody band) and a soft bump
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_recorded_sfx import recorded_outs
RECORDED = recorded_outs()   # a sound with a recorded take (make_recorded_sfx.py) is never overwritten by its stand-in
def save(y, name, lufs=-22):
    if f'audio/{name}.mp3' in RECORDED:
        print(f'recorded, kept audio/{name}.mp3'); return
    print(f'wrote audio/{name}.mp3', round(audio.master_array(y, SR, f'audio/{name}.mp3', lufs, limit=0.7), 1), 'LUFS')
n = int(SR * 1.3); tt = np.arange(n) / SR
f = 95 + 70 * np.sin(np.pi * tt / 1.3) + 12 * np.sin(2 * np.pi * 7 * tt)
ph = np.cumsum(f) / SR
grain = (np.sin(2 * np.pi * ph * 3) > 0.6).astype(float) * (0.6 + 0.4 * rng.random(n))
creak = lp_fft(grain * np.minimum(1, tt / 0.08) * np.minimum(1, (1.3 - tt) / 0.25), 2400, 250)
bump = np.zeros(n); k = int(SR * 1.15); m = int(SR * 0.12)
bump[k:k + m] = lp_fft(rng.standard_normal(m), 300, 30) * np.exp(-np.arange(m) / SR * 40)
save(creak + 0.8 * bump / max(1e-9, np.abs(bump).max()) * np.abs(creak).max(), 'door_creak', lufs=-18)   # a payoff: as loud as the effects
# the toy chest's lid lifting: a short wooden knock with a little hinge squeak
n = int(SR * 0.6); tt = np.arange(n) / SR
knock = lp_fft(rng.standard_normal(n), 500, 40) * np.exp(-tt * 18)
sq = np.sin(2 * np.pi * (900 + 400 * tt) * tt) * np.exp(-((tt - 0.12) / 0.06) ** 2) * 0.25
save(knock + sq, 'chest_open', lufs=-18)
