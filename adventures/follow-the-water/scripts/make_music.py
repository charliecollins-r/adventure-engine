"""The recorded cues cut from their raw ElevenLabs Music takes (audio/music/source/) into seamless loops in audio/music/.

Dec 20 2026 (the coordinator's ask: the cave and the finale were the last chiptune): the cave's cue, tense and close,
in the area themes' palette (gourd marimba, clay ocarina, log drum, drips), one take (`cave_v1.mp3`). Each loop is cut
on its own phrase line (`advkit.audio.loop_point`), blended over its wrap, mastered to the area themes' level and read
through a small speaker; the script exits on a click, a hole at the wrap or a cue that is mostly bass. A cue whose raw
take is missing is skipped, and the generator keeps the chiptune (`audio/music_cave.mp3`, `audio/music_finale.mp3`)
for it. The finale's cue (`finale_v1.mp3`, Dec 20 2026, the owner: "record ending"): the rescue at the river, hopeful
and rising in the same palette (gourd marimba carrying a climbing tune, clay ocarina answering, soft log drums and
shakers, a river texture), G major like the area themes, 80 BPM, no brass; one take, never retried.
The jungle theme (`jungle_hush_v1.mp3`, Dec 21 2026, the owner: the music after the crash was "upbeat and motivational
almost", tone it down generally): the area theme on most screens, the crash room's included, re-recorded hushed, a
little dazed and wary, warm but unresolved (sparse gourd marimba, a far clay ocarina, a low string pad, a few shaker
brushes; no beat, no swell), G minor leaning to major, 72 BPM; it is cut into `area_jungle.mp3` in place of the first
take (`area_jungle_v1.mp3`, kept in source/), so nothing else changes; one take, never retried.

    python3 adventures/follow-the-water/scripts/make_music.py
"""
import os
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, '..', 'audio')
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools', 'advkit'))
import audio as AU  # noqa: E402

MUSIC_LUFS = -20.4          # the area themes' level (the first jungle theme read -20.4)

# (raw take, loop file, BPM the take was asked for, beats in the loop)
CUES = [('cave_v1.mp3', 'cave.mp3', 72, 36), ('finale_v1.mp3', 'finale.mp3', 80, 40),
        # 42 beats (about 34.9 s, round 20: the panel heard the 30 s loop come round on a long screen; the take fades
        # out from about 36 s, and a cut at 43 beats or more lands in that fade, a hole at the wrap)
        ('jungle_hush_v1.mp3', 'area_jungle.mp3', 72, 42),
        # the water theme, cut by hand before this script (Dec 22 2026: its file clicked at the wrap, a 0.08 step against
        # 0.035 inside, the limiter's 5 ms delay): the same 21.8 s cut, made here now so it rebuilds; 42 beats since
        # round 22 (28.6 s, the panel: a 22 s loop on the river and the creek): the take runs 32 s and stops short; 44
        # beats (30.0 s) put the package 7 KB over its budget, 42 wraps clean (100 ms -19.3 dB against -19.5 round it,
        # step 0.004 against 0.050 inside)
        ('area_water_v1.mp3', 'area_water.mp3', 88, 42)]


def recorded_loop(src, dst, bpm, beats, lufs=MUSIC_LUFS, crossfade=1.0):
    x, sr = AU._load_stereo(os.path.join(A, 'music', 'source', src))
    cut = AU.loop_point(x, sr, bpm, beats)
    loop = AU.make_loop(x, sr, cut, crossfade)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'loop.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
        got = AU.master(wav, os.path.join(A, 'music', dst), lufs, channels=2, bitrate='96k')   # the area themes' rate
    seams = AU.seam_steps(loop, sr)
    body = np.abs(np.diff(loop.mean(1))).max()
    for at, near, wide, step in seams:
        if step > body or near < wide - 9:
            sys.exit(f'{dst}: the loop does not wrap cleanly at {at:.2f} s (100 ms {near:.1f} dB, 4 s {wide:.1f} dB, '
                     f'step {step:.3f} against {body:.3f} inside the piece)')
    small = AU.small_speaker(os.path.join(A, 'music', dst))
    if got - small > AU.SMALL_SPEAKER_GAP:
        sys.exit(f'{dst}: mostly bass: {small:.1f} LUFS through a 200 Hz high-pass against {got:.1f} whole')
    print(f'  audio/music/{dst}: {len(loop) / sr:.2f} s, {got:.1f} LUFS ({small:.1f} on a small speaker), wrap 100 ms '
          f'{seams[0][1]:.1f} dB / 4 s {seams[0][2]:.1f} dB, step {seams[0][3]:.3f} (largest inside {body:.3f})')


# The fig theme's loop has no raw take of its own here: the finished loop (cut by hand when the area themes went in,
# Dec 19 2026) is kept as `source/jungle_fig_loop_v1.mp3`, and `jungle_fig.mp3` is made from it with its last 2 ms
# blended into its first (round 20: the panel heard a tick at the wrap, a 0.064 step). Made from the kept loop every
# time, so running this again never shortens it twice.
WRAP_FIXES = [('jungle_fig_loop_v1.mp3', 'jungle_fig.mp3', 0.002)]


def wrap_blend(src, dst, seconds, lufs=MUSIC_LUFS):
    x, sr = AU._load_stereo(os.path.join(A, 'music', 'source', src))
    n = max(1, int(seconds * sr))
    t = np.linspace(0, np.pi / 2, n)[:, None]
    loop = x[:-n].copy()
    loop[:n] = x[:n] * np.sin(t) + x[-n:] * np.cos(t)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, 'loop.wav')
        with wave.open(wav, 'wb') as w:
            w.setnchannels(2), w.setsampwidth(2), w.setframerate(sr)
            w.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
        got = AU.master(wav, os.path.join(A, 'music', dst), lufs, channels=2, bitrate='96k')
    rep = AU.wrap_report(os.path.join(A, 'music', dst))
    if not AU.wraps_cleanly(rep):
        sys.exit(f'{dst}: the loop does not wrap cleanly (100 ms {rep[0]:.1f} dB, 4 s {rep[1]:.1f} dB, step {rep[2]:.3f})')
    print(f'  audio/music/{dst}: {len(loop) / sr:.2f} s, {got:.1f} LUFS, wrap step {rep[2]:.3f} (largest inside {rep[3]:.3f})')


if __name__ == '__main__':
    for src, dst, secs in WRAP_FIXES:
        if os.path.exists(os.path.join(A, 'music', 'source', src)):
            wrap_blend(src, dst, secs)
    for src, dst, bpm, beats in CUES:
        if os.path.exists(os.path.join(A, 'music', 'source', src)):
            recorded_loop(src, dst, bpm, beats)
        else:
            print(f'  {src} not recorded: the chiptune stays for {dst}')
