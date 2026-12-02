"""Even out Tilly's recorded sound, in place (re-run safely: files already on target are left alone):
  audio/voice/*.mp3    every voice take to -16 LUFS (within 0.4), true peak under -1.5 dBTP. The raw takes stay in
                       audio/voice/source/ (installs trim and master from those; this only nudges the level).
  audio/steps/*.mp3    the six footsteps to the same loudness (mean level -25.5 dB, within 0.5), so no step jumps out.
Run from the scenario folder: python3 scripts/master_audio.py (needs ffmpeg)."""
import glob, re, subprocess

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
        if abs(lufs + 16) <= 0.4:
            break
        gain(f, -16 - lufs)
    print(f'{f}: {measure_lufs(f):.1f} LUFS')

for f in sorted(glob.glob('audio/steps/*.mp3')):
    m = mean_db(f)
    if abs(m + 25.5) > 0.5:
        gain(f, -25.5 - m)
    print(f'{f}: mean {mean_db(f):.1f} dB')
