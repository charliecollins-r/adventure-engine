"""Follow the Water's recorded sounds: every sound in scripts/recorded_sfx.json with a raw ElevenLabs take in
audio/source/sfx/<name>.mp3 (fetch_recorded_sfx.py) is mastered to its `out` file.

A one-shot: leading and trailing silence cut (under -50 dB), an optional `trim` [start, end] in seconds, a short
fade-in so the cut never clicks, optional `pieces` (stretches of the take spliced with silences between), a fade-out (`fade`, default 0.08 s), then mastered to its `lufs` by advkit.audio
(measure, gain, limiter, measure again; a clip under 1.2 s measured looped). A `loop` bed (asked of ElevenLabs as a
seamless loop) has its last two seconds crossfaded into its first as well (advkit.audio.make_loop, Dec 22 2026), and
a bed may name a second take (`also`, with no `out` of its own) laid after it into one bed over 40 s, or be
`mirror`ed (the take, then the take backwards: water and wind) or `regrain`ed (the take, then its pieces played
forward from anywhere in it at jittered lengths, never a piece holding a call, advkit.audio.regrained: drips, fire,
frogs, birds; `regrain` {grain, seed} sets the pieces), with an optional `under` {take, db, seed} (another take
regrained and laid under the whole bed), so every bed is 40 s or more; its wrap is
read back from the finished file, played three times: a sample step at the wrap larger than any inside the bed, or the 100 ms round it
under the bed's own quietest 100 ms and 9 dB under the 4 s round it, stops the build. make_audio.py and make_intro_audio.py skip every sound that has a take here
(`recorded_outs`), so a recorded clip is never overwritten by a code-made stand-in.

Run from the adventure folder after make_audio.py: python3 scripts/make_recorded_sfx.py (needs ffmpeg)."""
import json, os, subprocess, sys, tempfile, wave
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


def loop_bed(src, dst, lufs, also=None, mirror=False, peak_db=None, kbps=48, regrain=False, under=None):
    """A room bed: the take (with a second take `also` laid after it, advkit.audio.joined, into a bed over 40 s; or,
    `mirror`, the take and then the take played backwards, for running water, which sounds the same either way: twice
    as long before it comes round, from one take), its last two seconds crossfaded into its first, mastered to `lufs`;
    with `peak_db`, held steady first (advkit.audio.steady: a drip or a branch that comes round once a loop sits in the
    bed) and limited to that peak; its wrap read back from the finished file (advkit.audio.wrap_report) and a click or
    a hole stops the build. Returns (LUFS, the wrap report)."""
    import numpy as np
    x, sr = audio._load_stereo(src)
    if also and os.path.exists(os.path.join(RAW, f'{also}.mp3')):
        x = audio.joined([x, audio._load_stereo(os.path.join(RAW, f'{also}.mp3'))[0]], sr)
    take = x
    if mirror:
        x = audio.joined([x, x[::-1].copy()], sr)
    if regrain:
        # round 21 (the panel: five beds came round every 20 s): the take re-cut, its pieces played forward in reverse
        # order (advkit.audio.regrained), laid after it, so a bed of drips, crackles or frogs comes round after about
        # 40 s with no sound played backwards
        # round 22 (the panel: the aguada, cave and chicle beds' calls still came back, 0.5-0.6): the pieces drawn
        # from anywhere in the take at jittered lengths, never one holding a call (advkit.audio.calls), so each call
        # is heard once a loop; audio.py --check warns on a room bed whose self-correlation is 0.5 or more
        # pieces of about 0.8 s (0.5-1.1): measured on the cave, chicle and ruin takes, 2.5 s pieces still read 0.5-0.7
        # and 0.8 s ones 0.1-0.5; the aguada's own take reads 0.65 (its frog croaks the same croak): round 30 gives it
        # 0.5 s pieces and the ruin's take `under` it (below), 0.43 as finished
        # round 30 (the aguada still read 0.57): `regrain` may be {grain, seed}, shorter pieces and a seed of its own
        rg = regrain if isinstance(regrain, dict) else {}
        x = audio.joined([x, audio.regrained(take, sr, grain=rg.get('grain', 0.8), crossfade=0.15, jitter=0.4,
                                             seed=rg.get('seed', sum(map(ord, os.path.basename(src))) % 997),
                                             avoid=audio.calls(take, sr))], sr)
    if under:
        # round 30: `under` {take, db, seed}: another room's take, regrained the same way, laid under the whole bed
        # `db` under it (by RMS), so the one croak the aguada's take repeats has a different bed under it each time it
        # comes round (the reservoir lies past the ruin: the ruin's insects and birds belong there); measured on the
        # finished file, the aguada's self-correlation went from 0.57 to under 0.5
        y = audio._load_stereo(os.path.join(RAW, f"{under['take']}.mp3"))[0]
        y = audio.joined([y, audio.regrained(y, sr, grain=0.8, crossfade=0.15, jitter=0.4, seed=under.get('seed', 1),
                                             avoid=audio.calls(y, sr))], sr)
        while len(y) < len(x):
            y = np.concatenate([y, y])
        rms = lambda a: float(np.sqrt((a ** 2).mean()))
        x = x + y[:len(x)] * (rms(x) / rms(y[:len(x)])) * 10 ** (under['db'] / 20)
    if peak_db is not None:
        x = audio.steady(x, sr)
    cross = min(2.0, len(x) / sr / 4)
    loop = audio.make_loop(x, sr, len(x) - int(cross * sr), cross)
    with tempfile.TemporaryDirectory() as tmp:
        w = os.path.join(tmp, 'loop.wav')
        with wave.open(w, 'wb') as f:
            f.setnchannels(2), f.setsampwidth(2), f.setframerate(sr)
            f.writeframes((np.clip(loop, -1, 1) * 32767).astype('<i2').tobytes())
        # 96 kbps (Dec 22 2026): nine beds of 22-48 s at 128 put the package over its budget; a bed of leaves,
        # water and insects under the music loses nothing a player hears at 96. 64 since round 20 (Dec 23 2026):
        # the beds grew longer and louder, and the package has no room; heard under the music, 3 dB up, at 64
        # 48 since round 21 (Dec 23 2026): every bed 40 s or more (five were 20 s), inside the same budget; insects,
        # leaves and water under the music, about 30 dB down, at 48 kbps
        got = audio.master(w, dst, lufs, channels=2, bitrate=f'{kbps}k',
                           **({'limit': 10 ** (peak_db / 20)} if peak_db is not None else {}))
    rep = audio.wrap_report(dst)
    if not audio.wraps_cleanly(rep):
        sys.exit(f'{dst}: the bed does not wrap cleanly (100 ms {rep[0]:.1f} dB, 4 s {rep[1]:.1f} dB, step {rep[2]:.3f})')
    return got, (rep[0], rep[1], rep[2], rep[3], rep[4])


def make(s):
    src, dst = os.path.join(RAW, f"{s['name']}.mp3"), os.path.join(SCN, s['out'])
    if s.get('loop'):
        got, seam = loop_bed(src, dst, s['lufs'], s.get('also'), s.get('mirror', False), s.get('peak_db'),
                             s.get('kbps', 48), s.get('regrain', False), s.get('under'))
        print(f"  {s['out']}: wrap 100 ms {seam[0]:.1f} dB / 4 s {seam[1]:.1f} dB, step {seam[2]:.3f} (largest inside "
              f"{seam[3]:.3f}), quietest 100 ms inside {seam[4]:.1f} dB")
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
            # `mono`: one channel at 64 kbps, for a short one-shot with nothing in its stereo (round 19's horn and
            # tumble: the package stays inside its budget)
            got = (audio.master(b, dst, s['lufs'], channels=1, bitrate='64k') if s.get('mono')
                   else audio.master(b, dst, s['lufs'], channels=2))
    print(f"wrote {s['out']} {seconds(dst):.2f} s {got:.1f} LUFS (recorded: {s['name']})")


if __name__ == '__main__':
    # names on the command line: only those (python3 scripts/make_recorded_sfx.py ambient_aguada)
    only = set(sys.argv[1:])
    for s in recorded().values():
        if not only or s['name'] in only:
            make(s)
