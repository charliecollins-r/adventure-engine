"""The pilot's helmet radio on the spacewalk: easy-listening rock he plays while he works, and the same song
crackling out into static as the stars go out (the first shot of the abduction cutscene).

Source: intro/audio/source/radio_rock.mp3 if it exists (now "rock music loop" by Prime45, freesound.org/s/470766, CC0); otherwise a
synthesised stand-in song is written there first (never overwriting a real one: a .placeholder marker sits beside it).

Outputs (both through a small-helmet-speaker filter, loudness-matched under the voices):
  intro/audio/radio_rock.mp3      the radio tuning in (intro/audio/source/fm_tuning.wav), then the song twice; loops (view music
                                  on the spacewalk and the panel close-up)
  intro/audio/radio_rock_out.mp3  ~12 s: the song for ~3.5 s, then dropouts and crackle growing until it is all static,
                                  which fades out by ~11 s (timed to the stars dying in the cutscene's first shot)

Run from adventures/the-harvest: python3 scripts/make_radio_rock.py
"""
import os
import subprocess

import numpy as np

SR = 44100
SRC = 'intro/audio/source/radio_rock.mp3'
LOOP = 'intro/audio/radio_rock.mp3'
OUT = 'intro/audio/radio_rock_out.mp3'
TARGET = -28.5   # LUFS: played at the music volume (0.28) it sits well under the voices, like a radio in the helmet (owner: a third quieter, twice)
TUNE_SECONDS = 5.5   # how long he spends tuning in (the opening shows him with a hand on his helmet meanwhile)
SQUELCH = 'intro/audio/radio_squelch.mp3'   # the "chhh" of an incoming transmission
TUNE = 'intro/audio/source/fm_tuning.wav'   # "FM radio tuning" by MrAuralization (freesound.org/s/269702, CC BY 4.0)


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    pcm = (np.stack([x, x], 1) * 32767).astype(np.int16).tobytes() if x.ndim == 1 else (x * 32767).astype(np.int16).tobytes()
    import wave
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm); w.close()


def read(path):
    r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', path, '-f', 's16le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.int16).astype(np.float32) / 32768


# ── the stand-in song: 96 bpm, a lazy I-V-vi-IV in E, kick/snare/hats, picked bass, a crunchy rhythm guitar ──────────
def stand_in():
    rng = np.random.default_rng(7)
    bpm = 96; beat = 60 / bpm; bars = 8; n = int(SR * beat * 4 * bars)
    t = np.arange(n) / SR
    out = np.zeros(n)
    chords = [(40, [52, 56, 59]), (47, [59, 63, 66]), (49, [61, 64, 68]), (45, [57, 61, 64])]   # E, B, C#m, A (midi)
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)

    def env(length, a=0.005, d=0.25):
        k = np.arange(int(SR * length)) / SR
        return np.minimum(1, k / a) * np.exp(-k / d)

    def put(sig, at):
        i = int(at * SR); j = min(n, i + len(sig)); out[i:j] += sig[: j - i]

    for bar in range(bars):
        root, tri = chords[bar % 4]
        b0 = bar * 4 * beat
        for k in range(4):   # drums
            at = b0 + k * beat
            kk = np.arange(int(SR * 0.35)) / SR
            if k in (0, 2):
                put(0.9 * np.sin(2 * np.pi * (55 + 90 * np.exp(-kk * 30)) * kk) * np.exp(-kk * 9), at)
            if k in (1, 3):
                put(0.45 * rng.standard_normal(len(kk)) * np.exp(-kk * 14) + 0.25 * np.sin(2 * np.pi * 190 * kk) * np.exp(-kk * 18), at)
            for h in (0, 0.5):
                hh = np.arange(int(SR * 0.06)) / SR
                put(0.12 * rng.standard_normal(len(hh)) * np.exp(-hh * 60), at + h * beat)
        for k in range(8):   # bass, eighth notes
            at = b0 + k * beat / 2
            e = env(beat / 2 * 0.95, 0.004, 0.18)
            kk = np.arange(len(e)) / SR
            note = root - 12 + (7 if k in (3, 7) else 0)
            put(0.35 * np.tanh(2.2 * np.sin(2 * np.pi * hz(note) * kk)) * e, at)
        for k, dur in ((0, 1.5), (1.5, 1.0), (2.5, 1.5)):   # guitar: a lazy strum pattern
            at = b0 + k * beat
            e = env(dur * beat, 0.01, 0.6)
            kk = np.arange(len(e)) / SR
            g = sum(np.sin(2 * np.pi * hz(m) * kk + i) + 0.5 * np.sin(2 * np.pi * 2 * hz(m) * kk) for i, m in enumerate(tri))
            put(0.16 * np.tanh(2.5 * g) * e, at + 0.012 * rng.random())
    out /= np.max(np.abs(out)) * 1.1
    return out


def master(x, path, target=TARGET):
    tmp = path + '.tmp.wav'
    write_wav(tmp, x)
    probe = subprocess.run(['ffmpeg', '-nostats', '-i', tmp, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    import re
    measured = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', probe)[-1])
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={target - measured:.2f}dB,alimiter=limit=0.89:level=false',
                    '-b:a', '160k', path], check=True)
    os.remove(tmp)
    print(f'{path}: {measured:6.1f} -> {target} LUFS')


def helmet(x):
    """A small speaker inside a helmet: no lows, no air, a little boxy, a little compressed."""
    tmp_in, tmp_out = '/tmp/_radio_in.wav', '/tmp/_radio_out.wav'
    write_wav(tmp_in, x)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp_in, '-af',
                    'highpass=f=320,lowpass=f=3600,equalizer=f=1400:t=q:w=1.2:g=4,acompressor=threshold=-20dB:ratio=3:attack=10:release=200',
                    tmp_out], check=True)
    return read(tmp_out)


def crackle_out(x):
    """The song gets a second, then FM tuning noise scrambles it away within ~2 s (before Relay's "Say again" comes in),
    leaving a faint static that fades out by ~6.5 s."""
    rng = np.random.default_rng(3)
    n = int(SR * 7)
    song = np.tile(x, int(np.ceil(n / len(x))))[:n] if len(x) < n else x[:n]
    t = np.arange(n) / SR
    decay = np.clip((t - 0.6) / 1.4, 0, 1)          # the song holds for 0.6 s, gone by 2 s
    gate = np.ones(n)
    i = int(0.6 * SR)
    while i < n:                                     # dropouts, faster and faster as it goes
        d = decay[i]
        gap = int(SR * rng.uniform(0.02, 0.06 + 0.15 * d))
        if rng.random() < 0.3 + 0.7 * d:
            gate[i:i + gap] = rng.uniform(0, 0.3 * (1 - d))
        i += gap + int(SR * rng.uniform(0.02, 0.03 + 0.15 * (1 - d)))
    smooth = np.convolve(gate, np.ones(220) / 220, mode='same')
    if os.path.exists(TUNE):
        tune = read(TUNE)
        tune = np.tile(tune, int(np.ceil(n / len(tune))))[:n]
        static = tune * (np.sqrt(np.mean(song ** 2)) / (np.sqrt(np.mean(tune ** 2)) + 1e-9)) * 2.2   # louder than the song
    else:
        static = np.convolve(rng.standard_normal(n) * 0.35, [0.25, 0.5, 0.25], mode='same')
    # the scramble swells over the song's last second, then settles to a faint hiss under the voice
    swell = np.interp(t, [0, 0.5, 1.4, 2.2, 3.0], [0.05, 0.4, 1.0, 0.5, 0.18])
    pops = (rng.random(n) < 0.0008 + 0.004 * decay) * rng.standard_normal(n) * 1.5
    mix = song * smooth * (1 - decay) + static * swell + pops * (0.2 + 0.8 * (1 - np.clip((t - 2.2) / 1.0, 0, 1)))
    fade = np.clip((6.5 - t) / 3.5, 0, 1)
    return helmet(mix * fade)


def main():
    os.makedirs(os.path.dirname(SRC), exist_ok=True)
    marker = SRC + '.placeholder'
    if not os.path.exists(SRC) or os.path.exists(marker):
        x = stand_in()
        tmp = '/tmp/_radio_song.wav'; write_wav(tmp, x)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-b:a', '192k', SRC], check=True)
        open(marker, 'w').write('synthesised stand-in: replace radio_rock.mp3 with a real track and delete this file\n')
        print('wrote stand-in song', SRC)
    song = read(SRC)
    radio = helmet(song)
    # a real track is expected to be a loop already (the current one is Prime45's "rock music loop"); only the stand-in
    # needs its end crossfaded into its start
    # Prime45's loop fades out over its last ~10 s and ends in ~6 s of silence, so played as is the radio went quiet
    # for eight seconds at a time (owner: "the song stops"). Keep only the part at full level (trim the silence at the
    # start and the fade at the end: the last half-second window within 4 dB of the median level), then crossfade its
    # end into its start, so the song never stops until the cutscene crackles it out.
    if not os.path.exists(marker):
        w = int(0.5 * SR)
        rms = np.array([np.sqrt(np.mean(radio[i:i + w] ** 2)) + 1e-9 for i in range(0, len(radio) - w, w)])
        db = 20 * np.log10(rms); med = np.median(db)
        loud = np.where(db > med - 4)[0]
        radio = radio[loud[0] * w:(loud[-1] + 1) * w]
    m = int(1.5 * SR); ramp = np.linspace(0, 1, m)
    loop = radio[:-m].copy(); loop[:m] = radio[:m] * ramp + radio[-m:] * (1 - ramp)
    # he tunes in first: TUNE_SECONDS of FM tuning that settles onto the song (crossfaded over 1.2 s), then the song twice.
    # The file loops, so after about two and a half minutes the radio drifts and he tunes it back in.
    if os.path.exists(TUNE):
        tune = helmet(read(TUNE))
        tune = tune * (np.sqrt(np.mean(loop ** 2)) / (np.sqrt(np.mean(tune ** 2)) + 1e-9)) * 2.2   # louder than the song: it's a signal
        a, x = int(TUNE_SECONDS * SR), int(1.2 * SR)
        head = tune[:a].copy(); head[:int(0.15 * SR)] *= np.linspace(0, 1, int(0.15 * SR))
        body = np.concatenate([loop, loop])
        out = np.concatenate([head[:-x], head[-x:] * np.linspace(1, 0, x) + body[:x] * np.linspace(0, 1, x), body[x:]])
        out[-int(0.3 * SR):] *= np.linspace(1, 0, int(0.3 * SR))   # no click where it loops back to the tuning
        loop = out
    master(loop, LOOP)
    # the squelch: a quarter-second of the tuning noise, sharp attack, quick tail, through the helmet speaker
    if os.path.exists(TUNE):
        raw = read(TUNE)
        seg = raw[int(1.0 * SR):int(1.0 * SR) + int(0.32 * SR)].copy()
        k = np.arange(len(seg)) / SR
        seg *= np.minimum(1, k / 0.008) * np.exp(-np.maximum(0, k - 0.12) / 0.06)
        sq = helmet(np.concatenate([seg, np.zeros(int(0.05 * SR))]))
        sq = sq / (np.max(np.abs(sq)) + 1e-9) * 0.55          # peaks about 5 dB below full scale: a clear click of static
        tmp = SQUELCH + '.tmp.wav'; write_wav(tmp, sq)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-b:a', '160k', SQUELCH], check=True); os.remove(tmp)
        print('wrote', SQUELCH)
    # the crackle-out picks the song up a little way in (not from its very start)
    start = int(min(len(song) * 0.25, 20 * SR))
    master(crackle_out(song[start:]), OUT, TARGET + 6)   # the scramble cuts through: louder than the radio song


if __name__ == '__main__':
    main()
