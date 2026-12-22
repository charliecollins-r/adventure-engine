"""Follow the Water's recorded sounds: every sound in scripts/recorded_sfx.json with a raw ElevenLabs take in
audio/source/sfx/<name>.mp3 (fetch_recorded_sfx.py) is mastered to its `out` file.

A one-shot: leading and trailing silence cut (under -50 dB), an optional `trim` [start, end] in seconds, a short
fade-in so the cut never clicks, optional `pieces` (stretches of the take spliced with silences between), a fade-out
(`fade`, default 0.08 s), then mastered to its `lufs` by advkit.audio
(measure, gain, limiter, measure again; a clip under 1.2 s measured looped). A `loop` bed is mastered whole, as cut,
so its seamless seam is kept. make_audio.py and make_intro_audio.py skip every sound that has a take here
(`recorded_outs`), so a recorded clip is never overwritten by a code-made stand-in.

Run from the adventure folder after make_audio.py: python3 scripts/make_recorded_sfx.py (needs ffmpeg)."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
RAW = os.path.join(SCN, 'audio', 'source', 'sfx')


def recorded():
    """The sounds in recorded_sfx.json that have a raw take: {name: spec}."""
    spec = json.load(open(os.path.join(HERE, 'recorded_sfx.json')))
    return {s['name']: s for s in spec['sounds'] if s.get('out') and os.path.exists(os.path.join(RAW, f"{s['name']}.mp3"))}


def recorded_outs():
    """The output paths (absolute) that come from a recording: the stand-in scripts skip them."""
    return {os.path.normpath(os.path.join(SCN, s['out'])) for s in recorded().values()}


def seconds(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                                capture_output=True, text=True).stdout)


def splice(src, pieces, tmp):
    """The take re-cut as `pieces`, [[start, end, gap], ...] in seconds: each stretch faded in and out over 20 ms and
    followed by `gap` seconds of silence (round 19: the launch's horn came back as one long honk; its first 0.4 s
    and then the whole of it are two honks)."""
    parts = []
    for i, (start, end, gap) in enumerate(pieces):
        part = os.path.join(tmp, f'p{i}.wav')
        d = end - start
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af',
                        f'atrim=start={start}:end={end},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,'
                        f'afade=t=out:st={max(0, d - 0.06):.3f}:d=0.06,apad=pad_dur={gap}', '-ac', '1', part],
                       check=True)
        parts.append(part)
    out = os.path.join(tmp, 'spliced.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *sum((['-i', p] for p in parts), []), '-filter_complex',
                    ''.join(f'[{i}:a]' for i in range(len(parts))) + f'concat=n={len(parts)}:v=0:a=1', out],
                   check=True)
    return out


def make(s):
    src, dst = os.path.join(RAW, f"{s['name']}.mp3"), os.path.join(SCN, s['out'])
    if s.get('loop'):
        got = audio.master(src, dst, s['lufs'], channels=2)
    else:
        start, end = s.get('trim', [0, None])
        fade = s.get('fade', 0.08)
        cut = f'atrim=start={start}' + (f':end={end}' if end else '') + ',asetpts=PTS-STARTPTS,'
        strip = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01,areverse,'
                 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse')
        with tempfile.TemporaryDirectory() as tmp:
            a, b = os.path.join(tmp, 'a.wav'), os.path.join(tmp, 'b.wav')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', cut + strip, '-ac', '1', a], check=True)
            if s.get('pieces'):
                a = splice(a, s['pieces'], tmp)
            n = seconds(a)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                            f'afade=t=in:d=0.005,afade=t=out:st={max(0, n - fade):.3f}:d={fade}', b], check=True)
            got = audio.master(b, dst, s['lufs'], channels=2)
    print(f"wrote {s['out']} {seconds(dst):.2f} s {got:.1f} LUFS (recorded: {s['name']})")


if __name__ == '__main__':
    for s in recorded().values():
        make(s)
