"""advkit.audio: master a sound to an exact loudness, the one way every adventure does it.

ffmpeg's one-pass `loudnorm` misses its target by up to 9 dB on short clips (CLAUDE.md, Sound and voice), so this
measures, applies the gain, limits the peaks, and measures again until the file lands within `tol` LUFS:

    from advkit import audio
    audio.master("raw/rain.wav", "audio/attic_rain.mp3", lufs=-22)           # a file
    audio.master_array(samples, 44100, "audio/pickup.mp3", lufs=-20)         # NumPy float samples (-1..1), mono

Loudness targets (the table in the agent guide, Sound and Voices): voices -16 LUFS, effects about -18, room beds
about -20 alone (about -30 under music), footsteps about -24. A clip under SHORT_SECS (1.2 s) is also measured looped
(`lufs(short=True)` does it automatically) and the louder reading counts, so a 0.2 s footstep or a 0.4 s squelch
gets its level while it plays, not -inf or -70 (EBU R128 gates on 400 ms blocks, so a clip barely longer than one
block measures as near silence).

Seamless music loops: `seamless_loop(src, dst, bpm, beats)` (below), `loop_point`, `make_loop`, `seam_steps`.
Tone: `eq(x, sr, low_shelf, bell)` (zero-phase) and `small_speaker(path)`: music read through a 200 Hz high-pass;
`--check` warns when a piece loses more than SMALL_SPEAKER_GAP (10 dB) there (mostly bass: unheard on a phone).

CLI: python3 tools/advkit/audio.py <file>...                prints each file's loudness (LUFS) and true peak (dBTP)
     python3 tools/advkit/audio.py --check <adventure.json> [--views PREFIX] [--exclude PREFIX[,PREFIX]]
                                                             measures every sound the adventure plays against the
                                                             loudness table (TARGETS), as heard; exit 1 if any is off.
                                                             --views/--exclude keep it to the sounds the rooms in
                                                             scope play (the validator passes its own scope on)
Needs ffmpeg (and NumPy for master_array).

The loudness table (the one every doc points to: the agent guide, Sound and Voices). "Heard" is the file's loudness
plus the gain the player plays it at, 20 x log10(volume): voices at 0.9, effects at 0.5, room beds at 0.35, music at
setting.music_volume (default 0.3), footsteps at their `volume` (default 0.4). The intro and cutscenes have their
own mixer: one-shots at 0.9, loops at 0.7 (or an IntroSound's `volume`, a scene's `loop_volume`), music at the scene's `music_volume`
(default 0.5); a loop keeps the role the rooms give its file, else it is a bed. They are measured at those gains, so an intro one-shot mastered like a
room's effect (about -18) is heard 5 dB louder: master it about -23, or give it `volume` 0.5 in the scene's
`sounds` (a file shared with a room is read as the intro plays it). Roles: a line in style "radio" is a
radio line (a voice over a speaker); "comms" is the hero on his own helmet radio, so it is a voice, unless its
`speaker` is someone else. Cutscene lines (lines[] with a voice) are read the same way, by their style.

    role        master the file to           plays at         heard (checked)
    voice       -16 LUFS                     0.9              -18 to -15.5
    radio line  -25.5 (style radio, or comms  0.9              -28 to -24
                 said by someone not the hero)
    effect      about -18 (-23 to -15)       0.5              -29 to -21
    room bed    -20 alone, -30 under music   0.35             -40 to -28
    music       -20 to -26                   music_volume     -38 to -28 (Tilly -34 at 0.2, Blackmarsh about -33)
    footsteps   -24 (sfx.save_short)         volume 0.35-0.5  -42 to -27 (the owner halved The Harvest's, Dec 2026)
"""
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

__all__ = ["lufs", "peak", "master", "master_array", "relevel", "TARGETS", "GAIN", "INTRO_GAIN", "SHORT_SECS", "sounds_by_role", "check",
           "loop_point", "make_loop", "seam_steps", "seamless_loop", "regrained"]

# heard loudness (file LUFS + 20 log10(playback volume)) each role must land in, and the player's playback volume
TARGETS = {"voice": (-18.0, -15.5), "radio": (-28.0, -24.0), "effect": (-29.0, -21.0), "bed": (-40.0, -28.0),
           "music": (-38.0, -28.0), "footsteps": (-42.0, -27.0)}
GAIN = {"voice": 0.9, "radio": 0.9, "effect": 0.5, "bed": 0.35}
# the intro cinematic's own mixer (client/src/engine/introTimeline.ts SOUND_VOLUME, LOOP_VOLUME, MUSIC_VOLUME;
# a scene's `loop_volume` overrides the loop's)
INTRO_GAIN = {"sound": 0.9, "loop": 0.7, "music": 0.5}
# clips shorter than this are measured looped (R128 integrates over 400 ms blocks: a 0.42 s clip read -70 LUFS)
SHORT_SECS = 1.2
# the names the player itself plays from setting.sounds (always in scope)
ENGINE_SOUNDS = ("room_transition", "item_pickup", "discovery", "score", "combine", "noise", "death", "win", "intro_voice")


def _probe(path):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null",
                          "-"], capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", out)
    p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", out)
    return (float(i[-1]) if i else float("-inf")), (float(p[-1]) if p else float("-inf"))


def _seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def lufs(path, short=None, min_secs=2.4):
    """Integrated loudness in LUFS. A clip shorter than SHORT_SECS (or with short=True) is also measured looped to
    `min_secs`, and the louder reading counts: R128's 400 ms gating reads a 0.42 s squelch as -70 (looped: -21), while
    looping a 0.84 s line adds its padding and reads about 1 dB low (straight: right)."""
    if short is None:
        short = _seconds(path) < SHORT_SECS
    straight = _probe(path)[0]
    if not short:
        return straight
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "loop.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", path, "-t", str(min_secs),
                        wav], check=True)
        return max(straight, _probe(wav)[0])


def peak(path):
    """True peak in dBTP."""
    return _probe(path)[1]


# A phone, a laptop or a TV's own speakers play next to nothing under about 200 Hz. A piece of music whose tune lives
# down there (Halfmoon's first sea-song loop: 93% of its energy at 60-125 Hz) reads right in LUFS and is all but
# silent on them: -23 LUFS whole, -40 through a 200 Hz high-pass.
SMALL_SPEAKER_HZ = 200
SMALL_SPEAKER_GAP = 10.0     # dB: the check warns when music loses more than this through the high-pass


def small_speaker(path, hz=SMALL_SPEAKER_HZ):
    """Integrated loudness in LUFS as a small speaker plays it: through a 24 dB/octave high-pass at `hz`. Compare
    with lufs(path): a gap over SMALL_SPEAKER_GAP means the piece is mostly bass."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                          f"highpass=f={hz}:p=2,highpass=f={hz}:p=2,ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    i = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", out)
    return float(i[-1]) if i else float("-inf")


def eq(x, sr, low_shelf=None, bell=None):
    """Samples `x` (frames, or frames x channels) with a zero-phase tone curve: `low_shelf` (hz, dB) turns
    everything under about `hz` by `dB` (a smooth 12 dB/octave knee), `bell` (hz, dB, octaves) lifts or cuts a band
    `octaves` wide round `hz`. Done on the whole piece in the frequency domain, so nothing rings, pumps or shifts in
    time; use it on a take BEFORE cutting its loop (the piece's own ends are then inside the crossfade)."""
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    f = np.fft.rfftfreq(x.shape[0], 1.0 / sr)
    db = np.zeros_like(f)
    if low_shelf:
        hz, g = low_shelf
        db += g / (1.0 + (f / hz) ** 2)
    if bell:
        hz, g, octs = bell
        db += g * np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / hz) / (octs / 2.0)) ** 2)
    gain = 10 ** (db / 20.0)
    if x.ndim == 1:
        return np.fft.irfft(np.fft.rfft(x) * gain, n=x.shape[0])
    return np.fft.irfft(np.fft.rfft(x, axis=0) * gain[:, None], n=x.shape[0], axis=0)


def master(src, dst, lufs_target=-18.0, limit=0.84, channels=1, bitrate="128k", tol=0.4, tries=4, short=None):
    """Level `src` to `lufs_target` LUFS under a limiter (`limit` is linear: 0.84 is about -1.5 dBTP), written to `dst`
    (format by extension; 44.1 kHz, `channels`). Measures, gains, limits and measures again (the limiter shaves a
    little) until within `tol`. Returns the measured loudness of `dst`. The limiter runs with its latency compensated
    (Dec 22 2026): without it, alimiter delays the sound by its 5 ms attack, so every mastered file began with 5 ms of
    near silence and lost its last 5 ms, and every loop clicked at its wrap (the Marguerite's reef bed: a 0.08 jump)."""
    is_short = short if short is not None else _seconds(src) < SHORT_SECS
    gain = lufs_target - lufs(src, is_short)
    got = None
    for _ in range(tries):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af",
                        f"volume={gain:.2f}dB,alimiter=limit={limit}:level=false:latency=1", "-ar", "44100", "-ac",
                        str(channels), *(["-b:a", bitrate] if dst.endswith(".mp3") else []), dst], check=True)
        got = lufs(dst, is_short)
        if abs(got - lufs_target) <= tol:
            break
        gain += lufs_target - got
    return got


def master_array(samples, sr, dst, lufs_target=-18.0, **kw):
    """master() for NumPy samples (float, mono, about -1..1): written to a temporary WAV, then mastered to `dst`."""
    import numpy as np
    x = np.asarray(samples, dtype=np.float64)
    x = x / max(1e-9, float(np.abs(x).max())) * 0.7
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "x.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        wav], input=(x * 32767).astype("<i2").tobytes(), check=True)
        return master(wav, dst, lufs_target, **kw)


def relevel(path, lufs_target, tol=1.0, channels=2, short=None):
    """Measure `path` as the loudness check does (lufs(); a short clip looped) and, if it landed more than `tol` dB off
    `lufs_target`, level it again in place with master(). Returns the loudness it ends at. A quick mastering pass
    (sfx.save_short) can miss on a clip whose loud transient runs into the limiter: Follow the Water's leaf_step_6
    came out 6 dB under the rest (round 14). Use it on every clip of a set, e.g. footsteps at TARGETS' -24:

        sfx.save_short(sfx.footstep('gravel', i), p, lufs=-24); audio.relevel(p, -24)
    """
    if not (isinstance(lufs_target, (int, float)) and math.isfinite(lufs_target)):
        raise ValueError(f"relevel: lufs_target must be a finite number, not {lufs_target!r}")
    got = lufs(path, short)
    if abs(got - lufs_target) <= tol:
        return got
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "src" + os.path.splitext(path)[1])
        shutil.copyfile(path, src)
        return master(src, path, lufs_target, channels=channels, short=short)


# ── seamless music loops (from The Harvest's install_music.py, Dec 2026) ─────────────────────────────────────────
# A recorded piece plays on past a whole bar and often fades out, so `<audio loop>` restarts it with a jump. Cut it at
# the beat near the end where it sounds most like its own first seconds, then blend the start with what followed the
# cut, so the wrap carries on the reverb instead of restarting it:
#
#     audio.seamless_loop("audio/music/source/hull.mp3", "audio/music/hull.mp3", bpm=70, beats=64, lufs_target=-23)

def _load_stereo(path):
    import numpy as np
    import wave
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "x.wav")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ar", "44100", "-ac", "2", wav], check=True)
        w = wave.open(wav)
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float64) / 32768
        return x, w.getframerate()


def _bands(m, hop=512, n=2048):
    import numpy as np
    win = np.hanning(n)
    S = np.log1p(np.array([np.abs(np.fft.rfft(m[i:i + n] * win)) for i in range(0, len(m) - n, hop)]))
    edges = np.unique(np.geomspace(2, S.shape[1] - 1, 48).astype(int))
    return np.stack([S[:, a:b].mean(1) for a, b in zip(edges[:-1], edges[1:])], 1)


def loop_point(x, sr, bpm, beats, match_secs=2.0, hop=512):
    """The sample to cut a loop at: near `beats` beats at `bpm` (searched 6 frames of `hop` samples either side), where
    the next `match_secs` sound most like the first (log-spectrum bands, frame by frame), then to the sample where the
    next 50 ms line up best with the first 50 ms. `x`: (n,) mono or (n, channels) float samples."""
    import numpy as np
    m = x.mean(1) if x.ndim > 1 else x
    B = _bands(m, hop)
    fps = sr / hop
    W = int(match_secs * fps)
    z = lambda a: (a - a.mean()) / (a.std() or 1)
    ref = z(B[:W])
    f0 = int(beats * 60 / bpm * fps)
    cands = [f for f in range(f0 - 6, f0 + 7) if 0 < f and f + W <= len(B)]
    if not cands:
        raise ValueError(f"{beats} beats at {bpm} BPM ({beats * 60 / bpm:.1f} s) is past the end of the piece")
    f = max(cands, key=lambda f: (ref * z(B[f:f + W])).mean())
    s0, k = f * hop, int(0.05 * sr)
    lags = [d for d in range(-hop, hop + 1) if s0 + d + k <= len(m)]
    return s0 + max(lags, key=lambda d: float(np.dot(m[s0 + d:s0 + d + k], m[:k])))


def make_loop(x, sr, cut, crossfade=1.0):
    """The loop: the first `cut` samples, its first `crossfade` seconds blended (equal power) with the `crossfade`
    seconds after the cut, so the last sample runs on into the first."""
    import numpy as np
    n = min(int(crossfade * sr), len(x) - cut)
    out = x[:cut].copy()
    if n > 0:
        t = np.linspace(0, np.pi / 2, n)
        t = t[:, None] if x.ndim > 1 else t
        out[:n] = x[:n] * np.sin(t) + x[cut:cut + n] * np.cos(t)
    return out


def seam_steps(loop, sr):
    """How the wrap sounds, played three times: [(seam seconds, dB of 100 ms around it, dB of 4 s around it, largest
    sample step at it)]. A click shows as a large step, a gap as a 100 ms reading well under the 4 s one."""
    import numpy as np
    m = loop.mean(1) if loop.ndim > 1 else loop
    L = len(m)
    three = np.concatenate([m, m, m])
    rms = lambda a: float(20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9))
    return [(seam / sr, rms(three[seam - int(0.05 * sr):seam + int(0.05 * sr)]), rms(three[max(0, seam - 2 * sr):seam + 2 * sr]),
             float(np.abs(np.diff(three[seam - 64:seam + 64])).max())) for seam in (L, 2 * L)]


def seamless_loop(src, dst, bpm, beats, crossfade=1.0, lufs_target=-23.0, channels=2, bitrate="128k"):
    """A recorded piece (`src`, any format ffmpeg reads) cut to a seamless loop of about `beats` beats at `bpm`,
    crossfaded and mastered to `lufs_target` into `dst`. Returns (loop seconds, measured LUFS)."""
    import numpy as np
    import wave
    x, sr = _load_stereo(src)
    cut = loop_point(x, sr, bpm, beats)
    loop = make_loop(x, sr, cut, crossfade)
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "loop.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(loop, -1, 1) * 32767).astype("<i2").tobytes())
        return cut / sr, master(wav, dst, lufs_target, channels=channels, bitrate=bitrate)


def steady(x, sr, over_db=4.0, window=0.4, smooth=1.0):
    """A room bed held steady: wherever its level (RMS over `window` seconds) rises more than `over_db` above its own
    median, it is turned down to that, the gain eased over `smooth` seconds, so a groan or a gust that comes round once
    a loop (the Marguerite's hull, 13 dB) sits in the bed instead of over it. Quieter stretches are left alone.
    `x`: (n,) or (n, channels) float samples; returns the same shape."""
    import numpy as np
    m = x.mean(1) if x.ndim > 1 else x
    hop, w = max(1, int(min(0.05, window / 4) * sr)), max(1, int(window * sr))
    pad = np.concatenate([m, m[:w]])
    env = np.array([20 * np.log10(np.sqrt((pad[i:i + w] ** 2).mean()) + 1e-9) for i in range(0, len(m), hop)])
    cap = np.median(env) + over_db
    g = np.minimum(0.0, cap - env)
    k = max(1, int(smooth * sr / hop))
    ext = np.concatenate([g[-k:], g, g[:k]])
    ext = np.lib.stride_tricks.sliding_window_view(np.concatenate([ext, ext[:k - 1]]), k).min(1)[:len(ext)]
    ext = np.roll(ext, k // 2)                       # each cut held across its own window, so the easing can't miss it
    g = np.convolve(ext, np.ones(k) / k, "same")[k:-k]
    lin = 10 ** (np.interp(np.arange(len(m)), np.arange(len(g)) * hop + w // 2, g) / 20)
    return x * (lin[:, None] if x.ndim > 1 else lin)


def joined(takes, sr, crossfade=2.0):
    """Several takes of one bed laid end to end into one longer bed, each levelled to the first's RMS and each join
    blended equal-power over `crossfade` seconds (a sound generation is at most 30 s; a bed heard for minutes wants
    40 s or more before it comes round)."""
    import numpy as np
    rms = lambda a: float(np.sqrt((a ** 2).mean()) + 1e-12)
    out = takes[0]
    for t in takes[1:]:
        t = t * (rms(takes[0]) / rms(t))
        n = min(int(crossfade * sr), len(out) // 2, len(t) // 2)
        a = np.linspace(0, np.pi / 2, n)[:, None] if out.ndim > 1 else np.linspace(0, np.pi / 2, n)
        out = np.concatenate([out[:-n], out[-n:] * np.cos(a) + t[:n] * np.sin(a), t[n:]])
    return out


def regrained(x, sr, grain=2.5, crossfade=0.25, jitter=0.0, seed=0, avoid=None):
    """A take re-cut for a longer bed: its pieces of about `grain` seconds played forward in reverse order, each join
    blended equal-power over `crossfade` seconds. Laid after the take (`joined`), a 20 s bed comes round after about
    40 s and its second half never repeats the first's order. Each piece plays forward, so drips, crackles, croaks and
    bird calls keep their attack: a take played backwards (`mirror`) suits only running water and wind.

    With `jitter` (0-1) or `avoid`, the pieces are drawn instead (Follow the Water's round 22: the panel still heard a
    bed's calls come back, its halves correlating 0.5-0.6): each `grain` x (1 +- jitter) long, from anywhere in the take
    (a seeded draw, `seed`), never one that holds a frame of `avoid` (a boolean per CALL_HOP frame of the take, e.g.
    calls(x, sr): a call heard once in the take is not heard again), as long as the take in all."""
    import numpy as np
    if not jitter and avoid is None:
        n = max(1, int(round(len(x) / (grain * sr))))
        edges = np.linspace(0, len(x), n + 1).astype(int)
        pieces = [x[a:b] for a, b in zip(edges[:-1], edges[1:])][::-1]
    else:
        rng = np.random.default_rng(seed)
        hop = int(CALL_HOP * sr)
        bad = np.zeros(len(x) // hop + 2, bool) if avoid is None else np.concatenate([np.asarray(avoid, bool), [False, False]])
        pieces, total, last = [], 0, -1
        for _ in range(4000):
            if total >= len(x):
                break
            n = int(grain * sr * (1 + jitter * rng.uniform(-1, 1)))
            n = max(int(2.5 * crossfade * sr), min(n, len(x) // 2))
            a = int(rng.integers(0, max(1, len(x) - n)))
            if bad[a // hop:(a + n) // hop + 1].any() or abs(a - last) < n:
                continue
            pieces.append(x[a:a + n])
            total += n - int(crossfade * sr)
            last = a
        if not pieces:
            return regrained(x, sr, grain, crossfade)
    out = pieces[0]
    for p in pieces[1:]:
        k = min(int(crossfade * sr), len(out) // 2, len(p) // 2)
        a = np.linspace(0, np.pi / 2, k)[:, None] if out.ndim > 1 else np.linspace(0, np.pi / 2, k)
        out = np.concatenate([out[:-k], out[-k:] * np.cos(a) + p[:k] * np.sin(a), p[k:]])
    return out if (not jitter and avoid is None) else out[:len(x)]


CALL_HOP = 0.05       # s: the frames calls() and self_correlation() read
CALL_OVER_DB = 6.0    # a frame this much over the bed's median loudness is a call (a bird, a drip, a crackle)
REPEAT_CORR = 0.5     # self_correlation() at or over this: a room bed whose calls come back (check() warns)


def _mono16(x, sr):
    import numpy as np
    m = x.mean(1) if x.ndim > 1 else x
    step = max(1, sr // 16000)
    return m[::step], sr // step


def _band_frames(m, sr, nb=24):
    """Log energy in `nb` bands (80 Hz up, geometric) per CALL_HOP frame: dB, frames x bands."""
    import numpy as np
    n = int(CALL_HOP * sr)
    w = 2 * n
    if len(m) < w + n:
        return np.zeros((0, nb))
    idx = np.arange(0, len(m) - w, n)
    fr = np.stack([m[i:i + w] for i in idx]) * np.hanning(w)
    P = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    f = np.fft.rfftfreq(w, 1 / sr)
    edges = np.geomspace(80, min(12000, sr / 2 - 1), nb + 1)
    B = np.stack([P[:, (f >= a) & (f < b)].sum(1) for a, b in zip(edges[:-1], edges[1:])], 1)
    return 10 * np.log10(B + 1e-10)


def calls(x, sr, over_db=CALL_OVER_DB):
    """Which CALL_HOP frames of `x` hold a call: louder than the take's median frame by `over_db` (boolean array)."""
    import numpy as np
    m, sr16 = _mono16(x, sr)
    n = int(CALL_HOP * sr16)
    k = len(m) // n
    if k == 0:
        return np.zeros(0, bool)
    rms = np.sqrt((m[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-9
    db = 20 * np.log10(rms)
    return db >= np.median(db) + over_db


def self_correlation(x, sr, window=1.5, min_lag=3.0):
    """How plainly a looping bed's calls come back: for each call (a frame CALL_OVER_DB over the median), the
    1.5 s of bands round it is matched against every other place in the loop at least `min_lag` seconds away
    (circular: the loop wraps), and the best match kept; the median over the calls. A call heard twice reads near 1;
    a call against texture under about 0.45 (running water and wind read 0.4-0.45 with no repeat). 0.0 with no calls.
    Returns (score, number of calls read)."""
    import numpy as np
    m, sr16 = _mono16(x, sr)
    S = _band_frames(m, sr16)
    T = len(S)
    W = int(window / CALL_HOP)
    lo = int(min_lag / CALL_HOP)
    if T < 2 * lo + W:
        return 0.0, 0
    loud = 10 * np.log10((10 ** (S / 10)).sum(1))
    ev = np.nonzero(loud >= np.median(loud) + CALL_OVER_DB)[0]
    if not len(ev):
        return 0.0, 0
    S = S - S.mean(0)
    ext = np.concatenate([S, S[:W]])
    patches = np.stack([ext[i:i + W].ravel() for i in range(T)])
    patches = patches - patches.mean(1, keepdims=True)
    patches /= np.linalg.norm(patches, axis=1, keepdims=True) + 1e-9
    starts = sorted({int(e - W // 2) % T for e in ev[::3]})
    best = []
    for s0 in starts:
        c = patches @ patches[s0]
        lags = (np.arange(T) - s0) % T
        c[(lags < lo) | (lags > T - lo)] = -1
        best.append(float(c.max()))
    return float(np.median(best)), len(starts)


def wrap_report(path):
    """How a finished loop file wraps, read from the file as a player's decoder reads it, played three times:
    (100 ms round the wrap dB, 4 s round it dB, sample step at the wrap, largest step inside, quietest 100 ms inside
    dB). A click shows as a step larger than any inside; a hole as the 100 ms reading under the quietest inside."""
    import numpy as np
    x, sr = _load_stereo(path)
    m = x.mean(1)
    at, near, wide, step = seam_steps(m, sr)[0]
    n = int(0.1 * sr)
    rests = float(np.percentile([20 * np.log10(np.sqrt((m[i:i + n] ** 2).mean()) + 1e-9)
                                 for i in range(0, len(m) - n, n // 2)], 5))
    return near, wide, step, float(np.abs(np.diff(m)).max()), rests


def wraps_cleanly(report):
    """wrap_report()'s verdict: no step at the wrap past the largest inside, no hole under the piece's own rests."""
    near, wide, step, body, rests = report
    return step <= body and not (near < wide - 9 and near < rests)


def _in_scope(views, exclude):
    """A test for view ids: starts with one of `views` (a prefix or list; empty: every view), none of `exclude`."""
    inc = [views] if isinstance(views, str) else list(views or [])
    exc = [exclude] if isinstance(exclude, str) else list(exclude or [])
    return lambda vid: (not inc or any(str(vid).startswith(p) for p in inc if p)) and not any(
        str(vid).startswith(e) for e in exc if e)


def _view_ids(x, out):
    """Every view id a condition tree names (view_is / not_in_view)."""
    if isinstance(x, list):
        for v in x:
            _view_ids(v, out)
    elif isinstance(x, dict):
        if x.get("type") in ("view_is", "not_in_view") and isinstance(x.get("view"), str):
            out.add(x["view"])
        for v in x.values():
            _view_ids(v, out)
    return out


def _scoped(scn, views=None, exclude=None):
    """The adventure cut to the rooms in scope: views, the objects in them, the patrols that sweep them, the events
    not tied to rooms out of scope. Everything else (setting, cutscenes, phases, items) stays."""
    ok = _in_scope(views, exclude)
    vs = [v for v in scn.get("views", []) if ok(v.get("id", ""))]
    keep = {o for v in vs for o in v.get("objects") or []}
    out = dict(scn)
    out["views"] = vs
    out["objects"] = [o for o in scn.get("objects", []) if o.get("id") in keep]
    out["patrols"] = [p for p in scn.get("patrols", []) or []
                      if any(ok(r) for st in p.get("stops") or p.get("route") or [] if isinstance(st, dict)
                             for r in (st.get("views") or [st.get("view")]) if r)]
    out["events"] = [e for e in scn.get("events", []) or []
                     if not (ids := _view_ids(e.get("trigger"), set())) or any(ok(v) for v in ids)]
    st = dict(scn.get("setting") or {})
    st.pop("dev_skip", None)                                    # ?dev shortcuts: the player never hears them
    out["setting"] = st
    # systems kept only when the rooms in scope name them (a meter, cycle, widget or pursuer of the vent maze is out)
    named = set()
    _strings({k: v for k, v in out.items() if k not in _SYSTEMS}, named)
    for k in _SYSTEMS:
        if isinstance(scn.get(k), list):
            out[k] = [x for x in scn[k] if not isinstance(x, dict) or x.get("id") in named]
    return out


_SYSTEMS = ("puzzle_widgets", "meters", "cycles", "pursuers")


def _strings(x, out):
    if isinstance(x, str):
        out.add(x)
    elif isinstance(x, list):
        for v in x:
            _strings(v, out)
    elif isinstance(x, dict):
        for v in x.values():
            _strings(v, out)
    return out


def sounds_by_role(scn, views=None, exclude=None):
    """{path: (role, playback volume)} for every sound an adventure plays (a path in two roles keeps the first).
    `views`/`exclude` (view id prefixes) keep it to the rooms in scope; setting.sounds then counts only the names
    the player itself plays (ENGINE_SOUNDS) and those the rooms in scope name."""
    scoped = views or exclude
    if scoped:
        scn = _scoped(scn, views, exclude)
    out = {}
    st = scn.get("setting") or {}
    named = st.get("sounds") or {}
    said = set()

    def add(path, role, vol=None):
        for p in ([path] if isinstance(path, str) else path or []):
            if isinstance(p, str) and p and p not in out:
                out[p] = (role, GAIN.get(role, 1.0) if vol is None else vol)

    def role_of(x):
        style = x.get("style")
        if style == "radio":
            return "radio"
        hero = (scn.get("character") or {}).get("name")
        if style == "comms" and x.get("speaker") and x.get("speaker") != hero:
            return "radio"                                     # someone else on the hero's comms
        return "voice"                                         # comms: the hero on his own helmet radio

    def walk(x):
        if isinstance(x, list):
            for v in x:
                walk(v)
            return
        if isinstance(x, str):
            if x in named:
                said.add(x)
            return
        if not isinstance(x, dict):
            return
        t = x.get("type")
        if t == "message" and x.get("voice"):
            add(x["voice"], role_of(x))
        elif t == "game_over":
            add(x.get("voice"), "voice"); add(x.get("sound"), "effect")
        elif t == "play_sound":
            add(x.get("sound"), "effect")
        elif not t and isinstance(x.get("text"), str):            # a hint, a cutscene line, a tutorial step
            add(x.get("voice"), role_of(x)); add(x.get("nudge_voice"), "voice")
        if isinstance(x.get("items"), list) and x.get("voice"):  # a combination
            add(x["voice"], "voice")
        for k in ("sound", "fail_sound", "enter_sound"):
            if t is None and isinstance(x.get(k), str) and x.get(k).startswith("audio/"):
                add(x[k], "effect")
        for k, v in x.items():
            if k != "sounds" or x is not st:
                walk(v)

    if st.get("music"):
        add(st["music"], "music", st.get("music_volume", 0.3))
    for mv in st.get("music_variants") or []:          # music that follows the game's state (an alarm cue)
        if mv.get("music"):
            add(mv["music"], "music", st.get("music_volume", 0.3))
    add(st.get("ambient_audio"), "bed")
    fs = (scn.get("character") or {}).get("footsteps")
    if isinstance(fs, dict):
        add(fs.get("sounds"), "footsteps", fs.get("volume", 0.4))
    for v in scn.get("views", []):
        add(v.get("ambient_audio"), "bed")
        if v.get("music"):
            add(v["music"], "music", v.get("music_volume", st.get("music_volume", 0.3)))
        wfs = (v.get("walk_area") or {}).get("footsteps")
        if isinstance(wfs, dict):
            add(wfs.get("sounds"), "footsteps", wfs.get("volume", 0.4))
    walk(scn)
    for name, v in named.items():
        if not scoped or name in ENGINE_SOUNDS or name in said:
            add(v, "voice" if name == "intro_voice" else "effect")
    # the intro and cutscenes (setting.intro_scenes, setting.cutscenes) play through their own mixer
    # (IntroCinematic.tsx): one-shots at 0.9, loops at 0.7 (a scene's `loop_volume`), an IntroSound's own `volume` if it has one, music at the
    # scene's music_volume (default 0.5). They win over a room's reading of the same file (the intro plays it louder).
    # A file the intro plays at several gains is read at its loudest.
    # A loop keeps the role the rooms give the file (a room's bed, a heartbeat played as an effect), else it is a bed.
    seen = set()

    def intro(path, role, vol):
        if isinstance(path, str) and path:
            if role == "loop":
                role = out[path][0] if path in out and out[path][0] in ("bed", "effect") else "bed"
            if path in seen:                           # played twice in the intro: read at its loudest
                role, vol = (role, vol) if vol > out[path][1] else out[path]
            seen.add(path)
            out[path] = (role, vol)
    scenes = list(st.get("intro_scenes") or [])
    for cs in (st.get("cutscenes") or {}).values():
        scenes += cs if isinstance(cs, list) else []
    for sc in scenes:
        if not isinstance(sc, dict):
            continue
        intro(sc.get("sound"), "effect", INTRO_GAIN["sound"])
        lv = sc.get("loop_volume")
        intro(sc.get("loop"), "loop", max(0.0, min(1.0, float(lv))) if isinstance(lv, (int, float)) and not isinstance(lv, bool)
              else INTRO_GAIN["loop"])
        for snd in sc.get("sounds") or []:
            if isinstance(snd, dict):
                lp = bool(snd.get("loop"))
                intro(snd.get("file"), "loop" if lp else "effect", snd.get("volume", INTRO_GAIN["loop" if lp else "sound"]))
        if sc.get("music"):
            intro(sc["music"], "music", sc.get("music_volume", INTRO_GAIN["music"]))
    return out


# a room bed shorter than this comes round often enough that a player who stays hears it (Follow the Water round 21:
# five beds of 20 s)
SHORT_BED_SECONDS = 30


_MP3_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}   # MPEG version id -> rates
_MP3_KBPS = {(3, 1): (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),       # MPEG-1 layer III
             (2, 1): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)}            # MPEG-2/2.5 layer III


def mp3_seconds(path):
    """An MP3's length in seconds from its own frame headers: every audio frame counted and its samples added, no
    decoder involved, so it is the same on every machine (ffprobe's figure moves by a tenth of a second between
    ffmpeg versions on some clips, which made a generator that rounds it to 0.1 s rebuild differently in CI:
    Halfmoon Ledge, Dec 24 2026). An ID3v2 tag is skipped and a Xing/Info header frame is not counted as audio.
    Returns 0.0 for a file with no MPEG layer III frames."""
    with open(path, "rb") as f:
        data = f.read()
    i = 0
    if data[:3] == b"ID3" and len(data) >= 10:
        i = 10 + ((data[6] & 0x7F) << 21 | (data[7] & 0x7F) << 14 | (data[8] & 0x7F) << 7 | (data[9] & 0x7F))
    samples, rate, first = 0, 0, True
    n = len(data)
    while i + 4 <= n:
        if data[i] != 0xFF or (data[i + 1] & 0xE0) != 0xE0:
            i += 1
            continue
        ver, layer = (data[i + 1] >> 3) & 3, (data[i + 1] >> 1) & 3
        bi, ri, pad = data[i + 2] >> 4, (data[i + 2] >> 2) & 3, (data[i + 2] >> 1) & 1
        if ver == 1 or layer != 1 or bi in (0, 15) or ri == 3:
            i += 1
            continue
        r = _MP3_RATES[ver][ri]
        kbps = _MP3_KBPS[(3, 1) if ver == 3 else (2, 1)][bi]
        per = 1152 if ver == 3 else 576
        size = per // 8 * kbps * 1000 // r + pad
        if size < 4:
            i += 1
            continue
        if first:
            first = False
            mono = (data[i + 3] >> 6) == 3
            side = (17 if mono else 32) if ver == 3 else (9 if mono else 17)
            tag = data[i + 4 + side:i + 8 + side]
            if tag in (b"Xing", b"Info"):
                i += size
                continue
        samples += per
        rate = r
        i += size
    return samples / rate if rate else 0.0


def duration(path):
    """A sound file's length in seconds (ffprobe)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def check(adventure_path, log=print, views=None, exclude=None, warnings=None):
    """Measure every sound the adventure plays (in the rooms in scope: `views`/`exclude`, view id prefixes) against
    TARGETS, as heard. Returns the list of problems (empty: all in). With a `warnings` list, each piece of music is
    also read as a small speaker plays it (small_speaker) and one that is mostly bass is added to the list: a
    warning, never a problem."""
    import json
    import math
    root = os.path.dirname(os.path.abspath(adventure_path))
    with open(adventure_path, encoding="utf-8") as f:
        scn = json.load(f)
    bad = []
    rows = sorted(sounds_by_role(scn, views, exclude).items(), key=lambda kv: (kv[1][0], kv[0]))
    room_beds = {v.get("ambient_audio") for v in scn.get("views", []) if isinstance(v.get("ambient_audio"), str)}
    room_beds.add((scn.get("setting") or {}).get("ambient_audio"))
    for path, (role, vol) in rows:
        full = os.path.join(root, path)
        if not os.path.exists(full):
            continue                                   # the validator reports missing files
        file_l = lufs(full)
        heard = file_l + 20 * math.log10(max(vol, 1e-6))
        lo, hi = TARGETS[role]
        ok = lo <= heard <= hi
        log(f"{'  ' if ok else '!!'} {role:9} {heard:6.1f} heard ({file_l:6.1f} LUFS at {vol:g})  {path}")
        if not ok:
            bad.append(f"{path}: {role} heard at {heard:.1f}, outside {lo} to {hi} (file {file_l:.1f} LUFS, played at {vol:g})")
        if role == "bed" and path in room_beds and warnings is not None:
            secs = duration(full)
            if secs < SHORT_BED_SECONDS:
                log(f"   warning: a short room bed: it comes round every {secs:.1f} s")
                warnings.append(f"{path}: a room bed that comes round every {secs:.1f} s (under {SHORT_BED_SECONDS} s: "
                                f"a player who stays in the room hears the same bird or drip return). Lay a second take "
                                f"after it (joined), or the take re-cut (regrained) or, for water and wind, backwards")
            score, n = self_correlation(*_load_stereo(full))
            if score >= REPEAT_CORR:
                log(f"   warning: a room bed whose calls come back: self-correlation {score:.2f} over {n} calls")
                warnings.append(f"{path}: a room bed whose calls come back (self-correlation {score:.2f} over {n} calls, "
                                f"{REPEAT_CORR} or more: a player who stays hears the same bird or drip again). Re-cut it "
                                f"with regrained(jitter=..., avoid=calls(take)) so no call is heard twice, or lay a second take")
        if role == "music" and warnings is not None:
            small = small_speaker(full)
            if file_l - small > SMALL_SPEAKER_GAP:
                log(f"   warning: mostly bass: {small:.1f} LUFS through a {SMALL_SPEAKER_HZ} Hz high-pass, "
                    f"{file_l - small:.1f} dB under the whole piece")
                warnings.append(f"{path}: music is mostly bass: {small:.1f} LUFS through a {SMALL_SPEAKER_HZ} Hz "
                                f"high-pass against {file_l:.1f} whole ({file_l - small:.1f} dB down, heard about "
                                f"{small + 20 * math.log10(max(vol, 1e-6)):.1f}): a phone or laptop speaker plays "
                                f"almost none of it. Lift the tune (advkit.audio.eq) or pick a take with it in the mids")
            else:
                log(f"   small speaker: {small:.1f} LUFS through a {SMALL_SPEAKER_HZ} Hz high-pass "
                    f"({file_l - small:.1f} dB under the whole piece)")
    return bad


if __name__ == "__main__":
    if sys.argv[1:2] == ["--check"]:
        a = sys.argv[3:]
        opt = lambda k: [p for i, x in enumerate(a[:-1]) if x == k for p in a[i + 1].split(",") if p]
        warns = []
        problems = check(sys.argv[2], views=opt("--views"), exclude=opt("--exclude"), warnings=warns)
        print(f"\n{len(problems)} sound(s) off the loudness table" + ("" if not problems else ":\n  " + "\n  ".join(problems)))
        if warns:
            print(f"{len(warns)} warning(s) (not counted):\n  " + "\n  ".join(warns))
        sys.exit(1 if problems else 0)
    for f in sys.argv[1:]:
        print(f"{f}: {lufs(f):.1f} LUFS, peak {peak(f):.1f} dBTP")
