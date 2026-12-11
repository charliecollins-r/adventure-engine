"""Install the owner's recorded score (ElevenLabs Music, Dec 10 2026) as seamless, mastered loops.

    cd scenarios/the-harvest && python3 scripts/install_music.py [--report]

Reads the owner's files as they came (audio/music/source/*.mp3, 60 s, 44.1 kHz stereo) and writes
audio/music/the_hold.mp3, corridors.mp3 and alarm.mp3:

1. The loop point: the generator plays on past a whole bar and (Corridors) fades out at the end, so each piece is cut
   at the beat, near the end, where the music sounds most like its own first two seconds (log-spectrum bands, compared
   frame by frame; searched a few frames either side of the beat, then to the sample by waveform cross-correlation).
2. The seam: the first CROSSFADE seconds of the loop are blended with what followed the cut (equal power), so the
   wrap from the last sample back to the first carries on the reverb and the pads instead of restarting them.
3. Mastered with advkit.audio.master to each piece's LUFS (the loudness table's music row: at music_volume 0.28 heard
   at about -34.5 (the Hold, under the room's voices), -34 (Corridors) and -32 (the Alarm)), stereo 128 kbps.

--report renders three loops of each and prints the loudness of the second right around each seam against the music
around it (a click or a gap shows as a jump).
"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio  # noqa: E402

SRC = 'audio/music/source'
# out name: (the owner's file, BPM, beats in the loop, crossfade seconds, LUFS)
PIECES = {
    'the_hold': ('living_hull.mp3', 60, 56, 1.0, -23.5),       # "The Hold": the Stasis Hold, its close-up, the glimpse
    'corridors': ('deep_hull_loop.mp3', 70, 64, 1.0, -23.0),   # "Corridors": every other first-floor room, under speech
    'alarm': ('pursuit_loop.mp3', 140, 132, 0.25, -21.0),      # "Alarm": while the hunters are out
}


def load(path):
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ar', '44100', '-ac', '2', wav], check=True)
        w = wave.open(wav)
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768
        return x, w.getframerate()


def bands(m, hop=512, n=2048):
    win = np.hanning(n)
    S = np.log1p(np.array([np.abs(np.fft.rfft(m[i:i + n] * win)) for i in range(0, len(m) - n, hop)]))
    edges = np.unique(np.geomspace(2, S.shape[1] - 1, 48).astype(int))
    return np.stack([S[:, a:b].mean(1) for a, b in zip(edges[:-1], edges[1:])], 1)


def loop_point(x, sr, bpm, beats, w=2.0, hop=512):
    m = x.mean(1)
    B = bands(m, hop)
    fps = sr / hop
    W = int(w * fps)
    z = lambda a: (a - a.mean()) / a.std()
    ref = z(B[:W])
    f0 = int(beats * 60 / bpm * fps)
    f = max(range(f0 - 6, f0 + 7), key=lambda f: (ref * z(B[f:f + W])).mean())
    # to the sample: the cut whose next 50 ms lines up best with the first 50 ms
    s0, k = f * hop, int(0.05 * sr)
    lags = range(-hop, hop + 1)
    s = max(lags, key=lambda d: float(np.dot(m[s0 + d:s0 + d + k], m[:k])))
    return s0 + s


def make_loop(x, sr, L, cf):
    n = int(cf * sr)
    out = x[:L].copy()
    t = np.linspace(0, np.pi / 2, n)[:, None]
    out[:n] = x[:n] * np.sin(t) + x[L:L + n] * np.cos(t)
    return out


def write_wav(path, x, sr):
    with wave.open(path, 'wb') as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())


def seam_report(path):
    x, sr = load(path)
    m = x.mean(1)
    L = len(m)
    three = np.concatenate([m, m, m])
    rms = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    for seam in (L, 2 * L):
        near = rms(three[seam - int(0.05 * sr):seam + int(0.05 * sr)])
        around = rms(three[seam - 2 * sr:seam + 2 * sr])
        jump = np.abs(np.diff(three[seam - 64:seam + 64])).max()
        print(f'  seam at {seam / sr:6.2f} s: 100 ms around it {near:5.1f} dB, 4 s around it {around:5.1f} dB, '
              f'largest sample step {jump:.3f}')


def main():
    os.makedirs('audio/music', exist_ok=True)
    for name, (src, bpm, beats, cf, target) in PIECES.items():
        x, sr = load(os.path.join(SRC, src))
        L = loop_point(x, sr, bpm, beats)
        loop = make_loop(x, sr, L, cf)
        out = f'audio/music/{name}.mp3'
        with tempfile.TemporaryDirectory() as tmp:
            wav = os.path.join(tmp, 'loop.wav')
            write_wav(wav, loop, sr)
            got = audio.master(wav, out, target, channels=2, bitrate='128k')
        print(f'{out}: loop {L / sr:.3f} s ({beats} beats at {bpm}), crossfade {cf} s, {got:.1f} LUFS')
        if '--report' in sys.argv:
            seam_report(out)


if __name__ == '__main__':
    main()
