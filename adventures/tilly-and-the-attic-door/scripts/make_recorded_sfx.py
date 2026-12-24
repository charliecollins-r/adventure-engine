"""Tilly's recorded one-shots: every sound in scripts/recorded_sfx.json with a raw ElevenLabs take in
audio/source/sfx/<name>.mp3 (fetch_recorded_sfx.py) is trimmed and mastered to its `out` file.

Each take: leading and trailing silence cut (under -50 dB), an optional `trim` [start, end] in seconds, a short
fade-in so the cut never clicks, a fade-out (`fade`, default 0.08 s), then mastered to its `lufs` by advkit.audio
(measure, gain, limiter, measure again). make_sfx.py and make_ambience.py skip every sound that has a take here, so a
recorded clip is never overwritten by a stand-in.

Run from the adventure folder after make_sfx.py: python3 scripts/make_recorded_sfx.py (needs ffmpeg)."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio

RAW = 'audio/source/sfx'


def recorded():
    """The sounds in recorded_sfx.json that have a raw take: {name: spec}."""
    spec = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recorded_sfx.json')))
    return {s['name']: s for s in spec['sounds'] if s.get('out') and os.path.exists(os.path.join(RAW, f"{s['name']}.mp3"))}


def recorded_outs():
    """The output paths (relative to the adventure folder) that come from a recording: the stand-in scripts skip them."""
    return {s['out'] for s in recorded().values()}


def seconds(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                                capture_output=True, text=True).stdout)


def make(s):
    src = os.path.join(RAW, f"{s['name']}.mp3")
    start, end = s.get('trim', [0, None])
    fade = s.get('fade', 0.08)
    cut = f'atrim=start={start}' + (f':end={end}' if end else '') + ',asetpts=PTS-STARTPTS,'
    # silence off both ends (the reverse trick trims the tail), then the edges eased so nothing clicks
    strip = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01,areverse,'
             'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse')
    with tempfile.TemporaryDirectory() as tmp:
        a, b = os.path.join(tmp, 'a.wav'), os.path.join(tmp, 'b.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', cut + strip, '-ac', '1', a], check=True)
        n = seconds(a)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                        f'afade=t=in:d=0.005,afade=t=out:st={max(0, n - fade):.3f}:d={fade}' + s.get('af', ''),
                        b], check=True)
        got = audio.master(b, s['out'], s['lufs'], channels=2)
    print(f"wrote {s['out']} {seconds(s['out']):.2f} s {got:.1f} LUFS (recorded: {s['name']})")


if __name__ == '__main__':
    for s in recorded().values():
        make(s)
