#!/usr/bin/env python3
"""Install Blackmarsh's recorded voice lines.   Run from adventures/blackmarsh:

    python3 scripts/install_voice.py            # rebuild every clip in scripts/voice_cues.json from audio/voice/source/
    python3 scripts/install_voice.py ID ...     # rebuild only these lines (the rest keep their clips)

Each line in voice_cues.json has one or more parts (Gus and Preacher can share a line: Gus says "Then a muffled
voice:" and Preacher answers). Each part's raw take is audio/voice/source/<id>[_<n>].mp3 (one take, Eleven v4).
A part may take only `start`..`end` seconds of its take (when a line that held two speakers is split into two).
Per part: silence trimmed from both ends; a part cut from a longer take loses the next line's first sound (or the
last line's final one) that the cut caught (clean_cut_edges); Preacher's pipe parts (voice `preacher`; `preacher_yard` is him face to
face in the yard, left dry) get the pipe treatment (heard up a steel pipe: band-pass
250-3500 Hz, a 25 ms metallic slap and a little room). Parts are joined with a short pause, mastered to -16 LUFS
with a -1 dBFS limiter (re-measured until within ±0.5 LU: advkit.voice.level), and written to audio/voice/<id>.mp3. Then audio/voice/voices.json (exact line text -> clip)
is rewritten; build_adventure.py reads it to put `voice` on every matching message.
"""
import json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import voice as voicekit  # noqa: E402

VOICE = 'audio/voice'
TARGET = -16.0
PIPE = ('highpass=f=250,lowpass=f=3500,'
        'aecho=0.8:0.55:25|61:0.35|0.18,'          # metallic slap off the pipe walls, then a faint second bounce
        'equalizer=f=1400:t=q:w=2:g=4,'             # the pipe's ring
        'aecho=0.85:0.3:90:0.12')                   # a little cell room


def run(*a):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)


def lufs(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float(re.findall(r'^\s+I:\s+(-?[\d.]+) LUFS', out, re.M)[-1])


def clean_cut_edges(path, head=True, tail=True):
    """A part cut from a longer take at the take's tag times often ends on the onset of the next line's first word
    (or begins on the last syllable of the line before): a 10-110 ms burst after a 120+ ms pause, running into the cut.
    Find it on a 10 ms loudness envelope (frames within 35 dB of the part's peak are speech) and cut it off: the part
    ends 120 ms (at most half the pause) after its own last word, with a 30 ms fade, or starts the same way.
    Rewrites `path` in place; returns the seconds trimmed from the head and the tail."""
    import wave
    import numpy as np
    with wave.open(path) as w:
        sr, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    hop = sr // 100
    n = len(x) // hop
    if n < 3:
        return 0.0, 0.0
    e = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-3)
    on = e > e.max() - 35
    segs, i = [], 0
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]:
                j += 1
            segs.append((i, j))
            i = j
        else:
            i += 1
    a0, a1 = 0, len(x)
    if tail and len(segs) >= 2:
        (_, pe), (s0, s1) = segs[-2], segs[-1]
        if s1 - s0 <= 11 and s0 - pe >= 12 and n - s1 <= 2:
            a1 = (pe + min(12, (s0 - pe) // 2)) * hop
    if head and len(segs) >= 2:
        (s0, s1), (ns, _) = segs[0], segs[1]
        if s1 - s0 <= 11 and ns - s1 >= 12 and s0 <= 8:
            a0 = (ns - min(5, (ns - s1) // 2)) * hop
    if (a0, a1) == (0, len(x)):
        return 0.0, 0.0
    y = x[a0:a1].copy()
    f = int(sr * 0.03)
    if a1 < len(x):
        y[-f:] *= np.linspace(1, 0, f)
    if a0 > 0:
        y[:f] *= np.linspace(0, 1, f)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())
    return a0 / sr, (len(x) - a1) / sr


def main():
    cues = json.load(open('scripts/voice_cues.json'))
    voices = {}
    with tempfile.TemporaryDirectory() as tmp:
        for lid, line in cues['lines'].items():
            if ONLY and lid not in ONLY:   # keep the clip as it is; it still goes in voices.json
                if os.path.exists(line['file']):
                    voices[line['text']] = line['file']
                continue
            missing = [pt['take'] for pt in line['parts'] if not os.path.exists(f"{VOICE}/source/{pt['take']}.mp3")]
            if missing:
                print(f'{lid}: not recorded yet ({", ".join(missing)}), skipped')
                continue
            parts = []
            for n, part in enumerate(line['parts']):
                src = f"{VOICE}/source/{part['take']}.mp3"
                out = os.path.join(tmp, f'{lid}_{n}.wav')
                fx = ('silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,'
                      'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,areverse')
                if 'end' in part or 'start' in part:   # a part cut from a longer take (a line split between speakers)
                    fx = f"atrim=start={part.get('start', 0)}:end={part.get('end', 9999)},asetpts=PTS-STARTPTS," + fx
                cut = os.path.join(tmp, f'{lid}_{n}_cut.wav')
                run('-i', src, '-af', fx, '-ar', '44100', '-ac', '1', '-c:a', 'pcm_s16le', cut)
                if 'end' in part or 'start' in part:   # a cut from a longer take: drop the next or last line's bleed
                    head, tail = clean_cut_edges(cut, 'start' in part, 'end' in part)
                    if head or tail:
                        print(f'{lid}: part {n}: trimmed {head * 1000:.0f} ms of the line before, {tail * 1000:.0f} ms of the line after')
                fx2 = PIPE if part['voice'] == 'preacher' else 'anull'   # up the pipe; 'preacher_yard' stays dry
                run('-i', cut, '-af', fx2, '-ar', '44100', '-ac', '1', out)
                parts.append(out)
            joined = os.path.join(tmp, f'{lid}.wav')
            if len(parts) == 1:
                os.replace(parts[0], joined)
            else:   # a 0.35 s breath between speakers
                gap = os.path.join(tmp, 'gap.wav')
                run('-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', '0.35', gap)
                seq = []
                for p in parts:
                    seq += [p, gap]
                seq = seq[:-1]
                args = []
                for p in seq:
                    args += ['-i', p]
                run(*args, '-filter_complex', ''.join(f'[{i}:a]' for i in range(len(seq))) + f'concat=n={len(seq)}:v=0:a=1', joined)
            clip = f'{VOICE}/{lid}.mp3'
            # measure, gain, limit, then re-measure and re-gain until within ±0.5 LU (advkit.voice.level; the old two
            # fixed passes left short takes up to 2 LU under the floor)
            voicekit.level(joined, clip, TARGET, limit=0.89, bitrate='160k')
            voices[line['text']] = clip
            print(f'{lid}: {lufs(clip):.1f} LUFS')
    with open(f'{VOICE}/voices.json', 'w') as f:
        json.dump(voices, f, indent=2, ensure_ascii=False)
        f.write('\n')


if __name__ == '__main__':
    import sys
    ONLY = set(sys.argv[1:])   # line ids to rebuild (default: all)
    main()
