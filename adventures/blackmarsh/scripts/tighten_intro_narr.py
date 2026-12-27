#!/usr/bin/env python3
"""The opening's five narrator clips, tightened so the opening keeps inside its 30 s with room to spare.

    python3 scripts/tighten_intro_narr.py        # run from adventures/blackmarsh

Reads David's clips as first installed, trimmed and mastered (audio/voice/source/narrator/mastered/intro_narr_0N.mp3,
copied there from audio/voice/ the first time, so they are never lost; the raw takes are one folder up) and writes audio/voice/intro_narr_0N.mp3: every pause
inside a line longer than PAUSE seconds is shortened to PAUSE (the middle of the silence cut out, 10 ms crossfades),
then the line is played TEMPO times as fast (ffmpeg atempo: pitch kept). No word is cut and no take re-recorded.

Why (the first-room confirmation panel, Dec 27 2026): the opening measured 32.5-34 s on a loaded machine against
intro.cjs's 30 s + 2 s bar; the scenes hold nothing after the last line, so the time is in the takes themselves.
The pauses between David's sentences (0.22-0.37 s) and a 5% faster read give back about two and a half seconds; the
rest comes from the scenes' gaps (parts/intro.py). Idempotent: always from the source takes.
"""
import os, shutil, subprocess, tempfile, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SRC = os.path.join(ROOT, "audio/voice/source/narrator/mastered")
OUT = os.path.join(ROOT, "audio/voice")
CLIPS = [f"intro_narr_0{i}" for i in range(1, 6)]
PAUSE = 0.15          # the longest pause kept inside a line (seconds)
TEMPO = 1.05          # a touch faster (pitch kept): about 1.3 s over the five lines
FLOOR_DB = 40         # a frame this far under the line's loudest is silence
XF = 0.01             # crossfade at each cut


def _ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def tighten(src, dst):
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "in.wav")
        _ff("-i", src, "-ac", "1", "-ar", "44100", raw)
        with wave.open(raw) as w:
            sr = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
        hop = sr // 100
        n = len(x) // hop
        e = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-3)
        quiet = e < e.max() - FLOOR_DB
        speech = np.nonzero(~quiet)[0]
        first, last = speech[0], speech[-1]
        keep, i = [], 0
        cuts = []
        f = first
        while f <= last:                      # quiet runs strictly inside the line
            if quiet[f]:
                g = f
                while g <= last and quiet[g]:
                    g += 1
                if (g - f) / 100 > PAUSE:
                    excess = (g - f) / 100 - PAUSE
                    mid = (f + g) / 2 / 100
                    cuts.append((mid - excess / 2, mid + excess / 2))
                f = g
            else:
                f += 1
        y, pos = [], 0
        xf = int(XF * sr)
        for a, b in cuts:
            a, b = int(a * sr), int(b * sr)
            seg = x[pos:a].copy()
            if y:
                ramp = np.linspace(0, 1, xf)
                seg[:xf] = seg[:xf] * ramp + y[-1][-xf:] * (1 - ramp)
                y[-1] = y[-1][:-xf]
            y.append(seg)
            pos = b
        tail = x[pos:].copy()
        if y:
            ramp = np.linspace(0, 1, xf)
            tail[:xf] = tail[:xf] * ramp + y[-1][-xf:] * (1 - ramp)
            y[-1] = y[-1][:-xf]
        y.append(tail)
        z = np.clip(np.concatenate(y), -32768, 32767).astype(np.int16)
        mid = os.path.join(tmp, "mid.wav")
        with wave.open(mid, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(z.tobytes())
        # the same loudness as the clip as mastered (cutting silence and re-encoding moves it about half a LU)
        fast = os.path.join(tmp, "fast.wav")
        _ff("-i", mid, "-af", f"atempo={TEMPO}", fast)
        want, gain = lufs(src), 0.0
        for _ in range(3):                    # measured on the encoded clip itself, until within 0.15 LU
            _ff("-i", fast, "-af", f"volume={gain:.2f}dB", "-ac", "1", "-ar", "44100", "-b:a", "128k", dst)
            off = want - lufs(dst)
            if abs(off) < 0.15:
                break
            gain += off
        return sum(b - a for a, b in cuts)


def lufs(path):
    import re
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", err, re.M)[-1])


def main():
    os.makedirs(SRC, exist_ok=True)
    for c in CLIPS:
        src, dst = os.path.join(SRC, f"{c}.mp3"), os.path.join(OUT, f"{c}.mp3")
        if not os.path.exists(src):
            shutil.copy2(dst, src)
        cut = tighten(src, dst)
        d = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                           capture_output=True, text=True).stdout)
        print(f"{c}: {d(src):.2f} s -> {d(dst):.2f} s (pauses {cut:.2f} s shorter)")


if __name__ == "__main__":
    main()
