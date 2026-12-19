#!/usr/bin/env python3
"""Install new voice takes for in-game lines (audio/voice/<name>.mp3).

Usage: python3 scripts/install_voice_takes.py <name>=<raw take .mp3> [...] [--backup <folder name>]

For each take: the current clip and its raw source go to audio/voice/source/retired/<backup>/ (default `previous_takes`),
the raw take becomes audio/voice/source/<name>.mp3, and the clip is rebuilt from it: silence trimmed from
both ends, loudness set to -16 LUFS, a limiter at -1 dBFS, 44.1 kHz, 160 kbps. Run from adventures/the-harvest.
"""
import os, re, shutil, subprocess, sys, tempfile

VOICE = 'audio/voice'
TARGET = -16.0

def lufs(path):
    out = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'^\s+I:\s+(-?[\d.]+) LUFS', out, re.M)[-1])

def main():
    args = sys.argv[1:]
    backup = 'previous_takes'
    if '--backup' in args:
        i = args.index('--backup'); backup = args[i + 1]; del args[i:i + 2]
    backup = f'source/retired/{backup}'
    os.makedirs(f'{VOICE}/{backup}', exist_ok=True)
    for pair in args:
        name, raw = pair.split('=', 1)
        clip, src = f'{VOICE}/{name}.mp3', f'{VOICE}/source/{name}.mp3'
        if os.path.exists(clip): shutil.copy(clip, f'{VOICE}/{backup}/{name}.mp3')
        if os.path.exists(src): shutil.copy(src, f'{VOICE}/{backup}/{name}_source.mp3')
        shutil.copy(raw, src)
        with tempfile.TemporaryDirectory() as tmp:
            trim = os.path.join(tmp, 'trim.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af',
                            'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.05,areverse,'
                            'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.15,areverse', trim], check=True)
            gain = TARGET - lufs(trim)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', trim, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.89:level=false',
                            '-ar', '44100', '-b:a', '160k', clip], check=True)
        print(f'{name}: {lufs(clip):.1f} LUFS')

if __name__ == '__main__':
    main()
