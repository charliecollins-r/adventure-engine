#!/usr/bin/env python3
"""Tilly's music, from the owner's two tracks in audio/source/ (kept exactly as they arrived, 60 s each):
  audio/music_attic.mp3   "Attic Door Adventure", the attic theme (setting.music): a seamless loop. The track ends
                          in a short fade, so the loop is its first 58 s with the last 2 s cross-faded into the
                          opening (equal power): the end runs straight back into the start with no gap or bump.
                          Mastered to -20 LUFS (heard at music_volume 0.2: about -34, under her voice).
  audio/win_applause.mp3  "The Secret Round Door", the win (setting.sounds.win): it plays under the end card while
                          she says her last line, so it is cut to 40 s with a 7 s fade from 33 s, the applause
                          (audio/source/sfx/applause.mp3, a take from ElevenLabs sound generation, recorded_sfx.json)
                          under its first 7 s, mastered to -22 LUFS (an effect at 0.5: about -28 heard).
The music-box sting make_ambience.py writes (audio/win.mp3) is only kept as a source: moved to audio/source/.
Run from the adventure folder: python3 scripts/make_music.py (needs ffmpeg, NumPy)."""
import os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent.parent / 'tools'))
from advkit import audio  # noqa: E402

SR = 44100

def decode(path):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, '<f4').reshape(-1, 2).astype(np.float64)

def write(x, dst, lufs):
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'x.wav')
        x = x / max(1e-9, float(np.abs(x).max())) * 0.7
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', wav],
                       input=(x * 32767).astype('<i2').tobytes(), check=True)
        got = audio.master(wav, str(dst), lufs, channels=2, bitrate='160k')
    print(f'wrote {dst.relative_to(ROOT)}: {got:.1f} LUFS, {len(x) / SR:.1f} s')

# the attic theme as a loop
x = decode(ROOT / 'audio/source/attic_door_adventure.mp3')
END, XF = 58.0, 2.0                                            # before the track's own fade; the cross-fade
n, f = int(END * SR), int(XF * SR)
t = np.linspace(0, np.pi / 2, f)[:, None]
loop = x[:n - f].copy()
loop[:f] = x[:f] * np.sin(t) + x[n - f:n] * np.cos(t)           # the tail fades out over the opening fading in
write(loop, ROOT / 'audio/music_attic.mp3', -20.0)          # the old nursery rhyme's level (owner-set music_volume)

# the win
w = decode(ROOT / 'audio/source/secret_round_door.mp3')
LEN, FADE_AT = 40.0, 33.0
w = w[:int(LEN * SR)].copy()
k = np.arange(len(w)) / SR
w *= np.clip((LEN - k) / (LEN - FADE_AT), 0, 1)[:, None] ** 1.5
ap = decode(ROOT / 'audio/source/sfx/applause.mp3')[:int(7 * SR)]   # ElevenLabs (fetch_recorded_sfx.py)
ka = np.arange(len(ap)) / SR
ap *= (np.clip(ka / 0.4, 0, 1) * np.clip((len(ap) / SR - ka) / 2.5, 0, 1))[:, None]
d = int(0.3 * SR)
w[d:d + len(ap)] += ap * 10 ** (-8 / 20) * (np.abs(w).max() / max(1e-9, np.abs(ap).max()))
write(w, ROOT / 'audio/win_applause.mp3', -22.0)

sting = ROOT / 'audio/win.mp3'
if sting.exists():
    sting.replace(ROOT / 'audio/source/win.mp3')
