#!/usr/bin/env python3
"""Install Blackmarsh's recorded voice lines.   Run from adventures/blackmarsh:

    python3 scripts/install_voice.py            # rebuild every clip in scripts/voice_cues.json from audio/voice/source/
    python3 scripts/install_voice.py ID ...     # rebuild only these lines (the rest keep their clips)

Each line in voice_cues.json has one or more parts (Gus and Preacher can share a line: Gus says "Then a muffled
voice:" and Preacher answers). Each part's raw take is audio/voice/source/<id>[_<n>].mp3 (one take, Eleven v4).
A part may take only `start`..`end` seconds of its take (when a line that held two speakers is split into two).
Per part: silence trimmed from both ends; Preacher's pipe parts (voice `preacher`; `preacher_yard` is him face to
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
                if part['voice'] == 'preacher':   # up the pipe; 'preacher_yard' stays dry
                    fx += ',' + PIPE
                run('-i', src, '-af', fx, '-ar', '44100', '-ac', '1', out)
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
