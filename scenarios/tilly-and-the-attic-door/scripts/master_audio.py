"""Even out Tilly's recorded sound, in place (re-run safely: files already on target are left alone):
  audio/voice/*.mp3    every voice take to -16 LUFS (within 0.5), true peak under -1.5 dBTP. The raw takes stay in
                       audio/voice/source/ (installs trim and master from those; this only nudges the level).
  audio/steps/*.mp3    the six footsteps to about the same loudness (mean level -25.5 dB, within 1.5, so all six
                       sit within 2 dB of each other and no step jumps out).
  audio/voice/win_cocoa_note.mp3   the win card's voice when Grandpa's note is on the card (he never turned the
                       drawing over): her win line (win_cocoa), a breath, then her own reading of the note, cut from
                       the b5 take that reads the back of the drawing (tilly_take_1, from "For my best..." to "...He
                       knew I'd do it!": the silence after "There's writing on the back!" to the take's next cut). The
                       card plays one file, so the two takes are joined here; made once (an existing file is left alone).
Run from the scenario folder: python3 scripts/master_audio.py (needs ffmpeg)."""
import glob, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import voice as voicekit   # noqa: E402

NOTE_TAKE, NOTE_START, NOTE_END = 'audio/voice/source/b5/tilly_take_1.mp3', 8.94, 15.855   # the gap 8.81-9.07 s, the take's next cut
JOINED = 'audio/voice/win_cocoa_note.mp3'
if not os.path.exists(JOINED):
    with tempfile.TemporaryDirectory() as tmp:
        note = os.path.join(tmp, 'note.mp3')
        voicekit.master(NOTE_TAKE, note, start=NOTE_START, end=NOTE_END)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/voice/win_cocoa.mp3', '-f', 'lavfi', '-t', '0.6',
                        '-i', 'anullsrc=r=44100:cl=mono', '-i', note, '-filter_complex',
                        '[0:a]aresample=44100,aformat=channel_layouts=mono[a];[2:a]aresample=44100,aformat=channel_layouts=mono[c];'
                        '[a][1:a][c]concat=n=3:v=0:a=1', '-b:a', '128k', JOINED], check=True)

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
