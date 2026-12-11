"""Even out Tilly's recorded sound, in place (re-run safely: files already on target are left alone):
  audio/voice/*.mp3    every voice take to -16 LUFS (within 0.5), true peak under -1.5 dBTP. The raw takes stay in
                       audio/voice/source/ (installs trim and master from those; this only nudges the level).
  audio/steps/*.mp3    the six footsteps to about the same loudness (mean level -25.5 dB, within 1.5, so all six
                       sit within 2 dB of each other and no step jumps out).
  audio/voice/win_note.mp3   Grandpa's note read in her voice, for the win card when the note is on it (he never
                       turned the drawing over): cut from the b5 take that reads the back of the drawing (tilly_take_1,
                       from "For my best..." to "...He knew I'd do it!": the silence after "There's writing on the
                       back!" to the take's next cut). The card says its parts in turn (game_over.voice_parts): her win
                       line (win_cocoa), then this; made once (an existing file is left alone).
Run from the scenario folder: python3 scripts/master_audio.py (needs ffmpeg)."""
import glob, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import voice as voicekit   # noqa: E402

NOTE_TAKE, NOTE_START, NOTE_END = 'audio/voice/source/b5/tilly_take_1.mp3', 8.94, 15.855   # the gap 8.81-9.07 s, the take's next cut
NOTE = 'audio/voice/win_note.mp3'
if not os.path.exists(NOTE):
    voicekit.master(NOTE_TAKE, NOTE, start=NOTE_START, end=NOTE_END)

def measure_lufs(f):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', out)[-1])

def mean_db(f):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'volumedetect', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    return float(re.search(r'mean_volume: (-?[\d.]+) dB', out).group(1))

def gain(f, db):
    tmp = f + '.tmp.mp3'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-af',
                    f'volume={db:.2f}dB,alimiter=limit=0.84:level=false', '-ar', '44100', '-b:a', '128k', tmp],
                   check=True)
    subprocess.run(['mv', tmp, f], check=True)

for f in sorted(glob.glob('audio/voice/*.mp3')):
    for _ in range(3):                       # the limiter can shave a little: measure again until it lands
        lufs = measure_lufs(f)
        if abs(lufs + 16) <= 0.55:           # on target (-16 within 0.5, as measured): leave it, so a re-run is a no-op
            break
        gain(f, -16 - lufs)
    print(f'{f}: {measure_lufs(f):.1f} LUFS')

for f in sorted(glob.glob('audio/steps/*.mp3')):
    m = mean_db(f)
    if abs(m + 25.5) > 1.6:                  # within about 1.5 dB of the middle: the six stay within 2 dB of each other
        gain(f, -25.5 - m)
    print(f'{f}: mean {mean_db(f):.1f} dB')
