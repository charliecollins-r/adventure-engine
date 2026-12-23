"""Halfmoon's recorded sounds: every sound in scripts/recorded_sfx.json with a raw ElevenLabs take in
audio/source/sfx/<name>.mp3 (fetched once by tools/advkit/soundgen.py) is trimmed and mastered over the stand-in
make_audio.py wrote at the same `out`, so a recording always wins and a sound with no take keeps its stand-in.

A one-shot: leading and trailing silence cut (under -50 dB), a 5 ms fade in and a fade out (`fade`, default 0.08 s),
mono, mastered to its `lufs` by advkit.audio. A room bed (`loop`): kept stereo and whole, its last `crossfade` seconds
blended into its first so the file wraps without a seam (equal-power), then mastered to its `lufs`. `trim` [start, end] keeps the steady part of a bed's take;
`steady`: the bed's loudness evened out (a slow gain, each half second toward the take's median level, at most
`steady` dB either way), so no gust or wave stands out of it as it loops; `mirror`: the take played forward and then
backward before the loop is closed (round 22, the Director: the 7-8 s beds were heard to repeat; rain, wind and a
far sea read the same either way, so a bed twice as long costs no new take);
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
    if s.get('mirror'):                                                  # forward, then backward: twice as long
        x = np.concatenate([x, x[::-1]])
    c = int(s.get('crossfade', 1.5) * sr)
    k = np.linspace(0, np.pi / 2, c)[:, None]
    loop = x[:len(x) - c].copy()
    loop[:c] = x[:c] * np.sin(k) + x[len(x) - c:] * np.cos(k)          # the tail fades into the head
    w = os.path.join(tmp, 'bed.wav')
    with wave.open(w, 'wb') as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
    return audio.master(w, s['out'], s['lufs'], channels=2)


if __name__ == '__main__':
    for s in recorded().values():
        with tempfile.TemporaryDirectory() as tmp:
            got = (bed if s.get('loop') else one_shot)(s, tmp)
        print(f"wrote {s['out']} {seconds(s['out']):.2f} s {got:.1f} LUFS (recorded: {s['name']})")
