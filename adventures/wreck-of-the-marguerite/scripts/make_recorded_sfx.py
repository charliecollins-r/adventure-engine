"""The Marguerite's recorded effects: every sound in scripts/recorded_sfx.json with a raw ElevenLabs take in
audio/source/sfx/<name>.mp3 (fetch_recorded_sfx.py) is trimmed and mastered to its `out` file (advkit.audio, the
loudness table's targets). make_audio.py runs this last, so a recording always replaces the code-made stand-in at
the same path; a sound with no take keeps its stand-in.

Each one-shot: silence under -50 dB cut off both ends, an optional `trim` [start, end] in seconds, a short fade-in so
the cut never clicks, a fade-out (`fade`, default 0.08 s), an optional extra filter `af` (a low-pass on the few takes
that came back brighter than the helmet lets through), then mastered to its `lufs`. A `loop` (a room bed, the leak):
its last two seconds crossfaded into its first (advkit.audio.make_loop), so `<audio loop>` wraps without a seam.

Built from the recorded taps, in code: the hull Morse (tap: all's well, S-S-S; tap_name: MARCHAND at the hammer
pose's unit, scripts/morse.py), the third and fourth boot steps (the first two a little lower), and the funnel touched
with a glove (funnel_touch: the bell's take softened and far quieter).

Run from anywhere after make_audio.py's stand-ins: python3 scripts/make_recorded_sfx.py (needs ffmpeg and NumPy)."""
import json, os, subprocess, sys, tempfile, wave
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'tools'))
sys.path.insert(0, HERE)
import numpy as np
from advkit import audio
import morse

RAW = os.path.join(SCN, 'audio', 'source', 'sfx')
SR = 44100
MORSE_UNIT = 0.1     # make_audio.py's and build_adventure.py's: the hammer pose and these taps keep the same time


def spec():
    return json.load(open(os.path.join(HERE, 'recorded_sfx.json')))['sounds']


def recorded():
    """The sounds in recorded_sfx.json that have a raw take: {name: spec}."""
    return {s['name']: s for s in spec() if os.path.exists(os.path.join(RAW, f"{s['name']}.mp3"))}


def seconds(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                                capture_output=True, text=True).stdout)


def read(path):
    """Mono float samples at 44.1 kHz."""
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, 'x.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', path, '-ac', '1', '-ar', str(SR), w], check=True)
        f = wave.open(w)
        return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float64) / 32768


def write_master(x, dst, lufs):
    return audio.master_array(x, SR, dst, lufs, channels=2)


def make(s):
    src, dst = os.path.join(RAW, f"{s['name']}.mp3"), os.path.join(SCN, s['out'])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if s.get('loop'):
        x = read(src)
        cross = min(2.0, len(x) / SR / 4)
        loop = audio.make_loop(x, SR, len(x) - int(cross * SR), cross)
        got = write_master(loop, dst, s['lufs'])
    else:
        start, end = s.get('trim', [0, None])
        fade = s.get('fade', 0.08)
        cut = f'atrim=start={start}' + (f':end={end}' if end else '') + ',asetpts=PTS-STARTPTS,'
        strip = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.01,areverse,'
                 'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse')
        with tempfile.TemporaryDirectory() as tmp:
            a, b = os.path.join(tmp, 'a.wav'), os.path.join(tmp, 'b.wav')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', cut + strip, '-ac', '1', a],
                           check=True)
            n = seconds(a)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                            f'afade=t=in:d=0.005,afade=t=out:st={max(0, n - fade):.3f}:d={fade}' + s.get('af', ''),
                            b], check=True)
            got = audio.master(b, dst, s['lufs'], channels=2)
    print(f"  {s['out']}: {seconds(dst):.2f} s, {got:.1f} LUFS (recorded: {s['name']})")


def lay(marks, total):
    """[(samples, start seconds)] mixed into one track `total` seconds long."""
    out = np.zeros(int(total * SR))
    for x, t0 in marks:
        i = int(t0 * SR)
        m = min(len(x), len(out) - i)
        out[i:i + m] += x[:m]
    return out


def morse_from_takes():
    """The hull Morse from the mastered recorded taps: a dot a tap_short, a dash a tap_long (left ringing)."""
    short_, long_ = read(os.path.join(SCN, 'audio', 'tap_short.mp3')), read(os.path.join(SCN, 'audio', 'tap_long.mp3'))
    marks, t0 = [], 0.0
    for kind, n in morse.timeline('MARCHAND'):
        if kind in ('dot', 'dash'):
            marks.append((long_ if kind == 'dash' else short_ * 0.8, t0))
        t0 += MORSE_UNIT * n
    got = write_master(lay(marks, t0 + len(long_) / SR), os.path.join(SCN, 'audio', 'tap_name.mp3'), -19)
    print(f'  audio/tap_name.mp3: MARCHAND from the recorded taps, {got:.1f} LUFS')
    got = write_master(lay([(short_, i * 0.32) for i in range(3)], 0.64 + len(short_) / SR),
                       os.path.join(SCN, 'audio', 'tap.mp3'), -19)
    print(f'  audio/tap.mp3: all\'s well (three taps) from the recorded tap, {got:.1f} LUFS')


def more_steps():
    """Four boot steps from the two recorded ones: the third and fourth a touch lower, so no two in a row match."""
    for src, dst in (('boot_1', 'boot_3'), ('boot_2', 'boot_4')):
        a, b = os.path.join(SCN, 'audio', 'steps', f'{src}.mp3'), os.path.join(SCN, 'audio', 'steps', f'{dst}.mp3')
        with tempfile.TemporaryDirectory() as tmp:
            w = os.path.join(tmp, 'x.wav')
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a, '-af',
                            f'asetrate={int(SR * 0.93)},aresample={SR}', w], check=True)
            got = audio.master(w, b, -24, channels=2)
        print(f'  audio/steps/{dst}.mp3: {src} lowered, {got:.1f} LUFS')


def funnel_touch():
    """The funnel touched with a glove ("It rings faintly"): the recorded bell, its strike softened, far quieter."""
    src, dst = os.path.join(SCN, 'audio', 'funnel_bell.mp3'), os.path.join(SCN, 'audio', 'funnel_touch.mp3')
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, 'x.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af',
                        'lowpass=f=900,afade=t=in:d=0.25,atrim=end=2.6,afade=t=out:st=1.6:d=1.0', w], check=True)
        got = audio.master(w, dst, -22, channels=2)
    print(f'  audio/funnel_touch.mp3: the bell touched, not struck, {got:.1f} LUFS')


def main():
    takes = recorded()
    for s in takes.values():
        make(s)
    if {'tap_short', 'tap_long'} <= set(takes):
        morse_from_takes()
    if {'boot_1', 'boot_2'} <= set(takes):
        more_steps()
    if 'funnel_bell' in takes:
        funnel_touch()
    print(f'recorded effects: {len(takes)} takes installed')


if __name__ == '__main__':
    main()
