"""Halfmoon's recorded sounds: every sound in scripts/recorded_sfx.json with a raw ElevenLabs take in
audio/source/sfx/<name>.mp3 (fetched once by tools/advkit/soundgen.py) is trimmed and mastered over the stand-in
make_audio.py wrote at the same `out`, so a recording always wins and a sound with no take keeps its stand-in.

A one-shot: leading and trailing silence cut (under -50 dB), a 5 ms fade in and a fade out (`fade`, default 0.08 s),
mono, mastered to its `lufs` by advkit.audio. A room bed (`loop`): kept stereo and whole, its last `crossfade` seconds
blended into its first so the file wraps without a seam (equal-power), then mastered to its `lufs`. `trim` [start, end] keeps the steady part of a bed's take;
`steady`: the bed's loudness evened out (a slow gain, each half second toward the take's median level, at most
`steady` dB either way), so no gust or wave stands out of it as it loops; `mirror`: the take played forward and then
backward before the loop is closed, and `regrain` N re-cuts of the take laid after that (round 24: 40 s or more
before a bed comes round; round 22, the Director: the 7-8 s beds were heard to repeat; rain, wind and a
far sea read the same either way, so a bed twice as long costs no new take). Then every bed goes through the shared
advkit.audio helpers (round 23, the panel: a 17 dB, 3 s hole in the gallery's bed every loop, where its take dies away
and the mirror doubled it; a tick at the watch room's seam): `steady` turns down any gust above the bed's median,
`make_loop` closes it, and `wrap_report` reads the finished file back as a player's decoder does, the build stopping
on a click or a hole at the wrap;
`out` null: a take fetched but not installed (its `note` says why).

Run from the adventure folder after make_audio.py (make.py audio does): python3 scripts/make_recorded_sfx.py"""
import json, os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio

RAW = 'audio/source/sfx'
SPEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recorded_sfx.json')


def recorded():
    """The sounds in recorded_sfx.json that have a raw take: {name: spec}."""
    spec = json.load(open(SPEC))
    return {s['name']: s for s in spec['sounds'] if s.get('out') and os.path.exists(os.path.join(RAW, f"{s['name']}.mp3"))}


def seconds(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                                capture_output=True, text=True).stdout)


def one_shot(s, tmp):
    src, a, b = os.path.join(RAW, f"{s['name']}.mp3"), os.path.join(tmp, 'a.wav'), os.path.join(tmp, 'b.wav')
    strip = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01,areverse,'
             'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', strip, '-ac', '1', a], check=True)
    n, fade = seconds(a), s.get('fade', 0.08)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                    f'afade=t=in:d=0.005,afade=t=out:st={max(0, n - fade):.3f}:d={fade}', b], check=True)
    return audio.master(b, s['out'], s['lufs'])


def bed(s, tmp):
    import wave
    x, sr = audio._load_stereo(os.path.join(RAW, f"{s['name']}.mp3"))
    if s.get('trim'):                                                    # the take's steady part
        a, b = s['trim']
        x = x[int(a * sr):int(b * sr) if b else None]
    if s.get('steady'):                                                  # even its level out, slowly
        win = sr // 2
        n = len(x) // win
        rms = np.array([np.sqrt(np.mean(x[i * win:(i + 1) * win] ** 2)) + 1e-9 for i in range(n)])
        db = 20 * np.log10(rms)
        g = np.clip(np.median(db) - db, -float(s['steady']), float(s['steady']))
        g = np.convolve(np.pad(g, 2, mode='edge'), np.ones(5) / 5, mode='valid')     # no step between windows
        t = (np.arange(n) + 0.5) * win
        gain = 10 ** (np.interp(np.arange(len(x)), t, g) / 20)
        x = x * gain[:, None]
    take = x
    if s.get('mirror'):                                                  # forward, then backward: twice as long
        x = np.concatenate([x, x[::-1]])
    # round 24 (the panel: the beds came round every 15-27 s): `regrain` N re-cuts of the take laid after it, each its
    # pieces drawn forward from anywhere in the take at jittered lengths, never one holding a gust or a crack
    # (advkit.audio.regrained, as Follow the Water's beds), each with its own seed, so a bed runs 40 s or more
    for k in range(int(s.get('regrain', 0))):
        x = audio.joined([x, audio.regrained(take, sr, grain=0.8, crossfade=0.15, jitter=0.4,
                                             seed=(sum(map(ord, s['name'])) + 101 * k) % 997,
                                             avoid=audio.calls(take, sr))], sr)
    x = audio.steady(x, sr)                                              # no gust over the bed (advkit, shared)
    c = int(s.get('crossfade', 1.5) * sr)
    loop = audio.make_loop(x, sr, len(x) - c, s.get('crossfade', 1.5))   # the tail runs on into the head
    w = os.path.join(tmp, 'bed.wav')
    with wave.open(w, 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
    got = audio.master(w, s['out'], s['lufs'], channels=2)
    rep = audio.wrap_report(s['out'])                                    # read back as a player's decoder reads it
    if not audio.wraps_cleanly(rep):
        sys.exit(f"{s['out']}: does not wrap cleanly (100 ms {rep[0]:.1f} dB, 4 s {rep[1]:.1f} dB, step {rep[2]:.3f} "
                 f"against {rep[3]:.3f} inside, quietest inside {rep[4]:.1f} dB)")
    return got


if __name__ == '__main__':
    for s in recorded().values():
        with tempfile.TemporaryDirectory() as tmp:
            got = (bed if s.get('loop') else one_shot)(s, tmp)
        print(f"wrote {s['out']} {seconds(s['out']):.2f} s {got:.1f} LUFS (recorded: {s['name']})")
