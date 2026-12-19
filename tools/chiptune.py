#!/usr/bin/env python3
"""Music from a text file: render a song written as JSON to a looping, mastered MP3 with AdLib-style FM voices.

A builder's agent can compose an adventure's whole score this way: write one small song file per cue, render it,
listen, change a note, render again. Nothing to install but Python 3 with NumPy, and ffmpeg.

    python3 tools/chiptune.py adventures/blackmarsh/audio/songs/music_cell.json adventures/blackmarsh/audio/music_cell.mp3
    python3 tools/chiptune.py --voices          # list the instruments

A song file:

    {
      "tempo": 80,                 beats per minute (a beat is a quarter note)
      "loop": true,                the end wraps into the start: ringing notes carry over the seam, so it loops cleanly
      "loudness": -20,             LUFS of the finished file (music under room sound: -20 to -24)
      "tracks": [
        { "voice": "bass",  "volume": 0.9, "repeat": 2,
          "notes": "A1:1 E2:1 A2:1 E2:1  F1:1 C2:1 F2:1 C2:1" },
        { "voice": "harmonica", "volume": 0.6,
          "notes": "r:2 E4:1 A4:1 | C5:2 B4:1 A4:1" },
        { "voice": "pad", "volume": 0.35, "notes": "A3+C4+E4:4 F3+A3+C4:4" },
        { "voice": "snare", "notes": "r:1 x:1 r:1 x:1" }
      ]
    }

Notes: `<pitch>:<beats>`. Pitch is a note name with octave (C4 is middle C; sharps `C#4`, flats `Bb3`), `r` is a rest,
`x` is a hit for a drum voice, and `A3+C4+E4` is a chord. Bars (`|`) are only for reading. `repeat` plays a track's
notes that many times. Every track should add up to the same number of beats (the song is as long as the longest).
Optional per track: `"octave": 1` (shift up), `"swing": 0.2` (delay the off-beats), `"pan": -0.5` (left) to `0.5` (right).
"""
import json, re, subprocess, sys, tempfile, os
import numpy as np

SR = 44100
NOTE = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}

def freq(name):
    m = re.fullmatch(r'([A-G])([#b]?)(-?\d)', name)
    if not m:
        raise ValueError(f'bad note {name!r}')
    n = NOTE[m[1]] + {'#': 1, 'b': -1, '': 0}[m[2]] + 12 * (int(m[3]) + 1)
    return 440.0 * 2 ** ((n - 69) / 12)

def env(n, a, d, s, r, hold):
    """ADSR envelope, n samples long; `hold` = samples before release."""
    t = np.arange(n) / SR
    e = np.where(t < a, t / max(a, 1e-4), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    rel = t > hold / SR
    e[rel] *= np.exp(-(t[rel] - hold / SR) / max(r, 1e-4))
    return e

def fm(f, n, hold, ratio, index, a, d, s, r, idx_decay=0.0, vib=0.0, feedback=0.0):
    """Two-operator FM, like one OPL2 channel: a modulator at f*ratio bends the phase of a sine carrier at f."""
    t = np.arange(n) / SR
    vibrato = 1 + vib * np.sin(2 * np.pi * 5.5 * t) * np.clip(t / 0.3, 0, 1)
    ph_c = 2 * np.pi * np.cumsum(f * vibrato) / SR
    ph_m = 2 * np.pi * np.cumsum(f * ratio * vibrato) / SR
    idx = index * (np.exp(-t / idx_decay) if idx_decay else 1.0)
    mod = np.sin(ph_m + feedback * np.sin(ph_m))
    return np.sin(ph_c + idx * mod) * env(n, a, d, s, r, hold)

def noise(n, hold, a, d, s, r, lo=None, hi=None, seed=0):
    x = np.random.default_rng(seed).standard_normal(n)
    if lo or hi:                                   # crude band-pass with FFT
        X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
        if lo: X[fr < lo] = 0
        if hi: X[fr > hi] = 0
        x = np.fft.irfft(X, n)
        x /= max(1e-9, np.abs(x).max())
    return x * env(n, a, d, s, r, hold)

# The instruments. Each takes (frequency, samples to render, samples the note is held) and returns a waveform.
VOICES = {
    'bass':      lambda f, n, h: fm(f, n, h, 1.0, 2.2, 0.005, 0.25, 0.45, 0.08, idx_decay=0.25),
    'pluck':     lambda f, n, h: fm(f, n, h, 2.0, 2.5, 0.002, 0.18, 0.0, 0.1, idx_decay=0.12),
    'harmonica': lambda f, n, h: fm(f, n, h, 1.0, 2.8, 0.04, 0.3, 0.75, 0.12, vib=0.006, feedback=0.6),
    'lead':      lambda f, n, h: fm(f, n, h, 1.0, 1.6, 0.01, 0.2, 0.7, 0.1, vib=0.004),
    'brass':     lambda f, n, h: fm(f, n, h, 1.0, 3.2, 0.05, 0.4, 0.8, 0.15, vib=0.003, feedback=0.3),
    'organ':     lambda f, n, h: fm(f, n, h, 2.0, 0.9, 0.02, 0.1, 0.9, 0.08),
    'pad':       lambda f, n, h: fm(f, n, h, 2.0, 0.7, 0.6, 1.0, 0.8, 0.8, vib=0.002),
    'bell':      lambda f, n, h: fm(f, n, h, 3.5, 4.0, 0.002, 0.9, 0.0, 0.9, idx_decay=0.6),
    'kick':      lambda f, n, h: np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-np.arange(n) / SR / 0.04)) / SR) * env(n, 0.002, 0.18, 0, 0.05, h),
    'snare':     lambda f, n, h: 0.7 * noise(n, h, 0.001, 0.12, 0, 0.05, 900, 7000, 1) + 0.3 * np.sin(2 * np.pi * 190 * np.arange(n) / SR) * env(n, 0.001, 0.06, 0, 0.03, h),
    'brush':     lambda f, n, h: 0.6 * noise(n, h, 0.02, 0.2, 0, 0.1, 2000, 9000, 2),
    'hihat':     lambda f, n, h: 0.5 * noise(n, h, 0.001, 0.04, 0, 0.02, 6000, None, 3),
}
DRUMS = {'kick', 'snare', 'brush', 'hihat'}
TAIL = {'bass': 0.4, 'pad': 2.5, 'bell': 2.0}     # seconds a released note may ring (default 0.6)

def parse(notes):
    out = []
    for tok in notes.replace('|', ' ').split():
        pitch, beats = tok.rsplit(':', 1)
        out.append((pitch, float(beats)))
    return out

def render(song):
    beat = 60.0 / song['tempo']
    tracks = []
    for tr in song['tracks']:
        seq = parse(tr['notes']) * int(tr.get('repeat', 1))
        tracks.append((tr, seq, sum(b for _, b in seq)))
    beats = max(t[2] for t in tracks)
    total = int(round(beats * beat * SR))
    pad = int(3 * SR)
    mix = np.zeros((total + pad, 2))
    for tr, seq, _ in tracks:
        voice = VOICES[tr['voice']]
        vol = tr.get('volume', 0.7)
        shift = 12 * tr.get('octave', 0)
        swing = tr.get('swing', 0.0)
        pan = tr.get('pan', 0.0)
        gains = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * np.sqrt(2)
        pos = 0.0
        for pitch, b in seq:
            start = pos + (swing if abs(pos % 1 - 0.5) < 0.01 else 0)     # in beats; swing delays the off-beats
            pos += b
            if pitch == 'r':
                continue
            hold = int(b * beat * SR)
            n = hold + int(TAIL.get(tr['voice'], 0.6) * SR)
            if tr['voice'] in DRUMS:
                wave = voice(0, n, hold)
            else:
                notes = pitch.split('+')
                wave = sum(voice(freq(p) * 2 ** (shift / 12), n, hold) for p in notes) / np.sqrt(len(notes))
            i = int(start * beat * SR)
            seg = mix[i:i + n]
            seg += (vol * wave[:len(seg)])[:, None] * gains
    out = mix[:total].copy()
    if song.get('loop', True):
        out[:pad] += mix[total:total + pad]             # ringing notes wrap round the seam
    else:
        out = mix[:total + int(2 * SR)]
    return out / max(1e-9, np.abs(out).max()) * 0.9

def loudness(path):
    """Integrated loudness (LUFS) of an audio file, measured by ffmpeg."""
    err = subprocess.run(['ffmpeg', '-i', path, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    # the report is the last {...} block; ffmpeg 8 prints more after it, so cut at its closing brace
    start = err.rindex('{')
    return float(json.loads(err[start:err.index('}', start) + 1])['input_i'])

def write(song, path):
    """Render, then set the loudness exactly: measure, apply the gain, and catch any peaks with a limiter.
    (ffmpeg's one-pass loudnorm misses its target on short clips by several dB, so it isn't used.)"""
    audio = render(song)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'raw.wav')
        raw = os.path.join(tmp, 'raw.f32')
        audio.astype('<f4').tofile(raw)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw, wav], check=True)
        gain = song.get('loudness', -20) - loudness(wav)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav,
                        '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false', '-ar', str(SR),
                        '-c:a', 'libmp3lame', '-q:a', '2', path], check=True)
    return len(audio) / SR

if __name__ == '__main__':
    if '--voices' in sys.argv:
        print('voices:', ', '.join(VOICES), '(drums:', ', '.join(sorted(DRUMS)) + ')')
        sys.exit()
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    song = json.load(open(sys.argv[1]))
    secs = write(song, sys.argv[2])
    print(f'wrote {sys.argv[2]} ({secs:.1f} s)')
