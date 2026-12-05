#!/usr/bin/env python3
"""The menu's title theme, mastered from the owner's recording (client/public/menu/source/invitation_to_adventure.mp3).

    python3 tools/make-menu-music.py      # writes client/public/menu/music/invitation_to_adventure.mp3, prints its loudness

The source (the owner's second take, Dec 5 2026; the first is kept as invitation_to_adventure_v1.mp3) is a 120 s cue
that already fades out on its own over its last ~8 s and starts at full strength. Its natural fade is kept; a short
2 s tail fade catches the very end, 2.5 s of silence follow, and the menu's <audio loop> starts
it again (a 30 ms fade-in keeps the restart click-free).

Level: music under the UI sounds (tools/advkit/audio.py TARGETS["music"] is -38 to -28 as heard). The file is
mastered to -20 LUFS, stereo, and ScenarioLoader plays it at MENU_MUSIC_VOLUME 0.28 (20 x log10(0.28) = -11 dB), so
it is heard at about -31 LUFS, as The Harvest's menu bed was (-21.8 at 0.35), and under the UI sounds (-24 to -26;
the hover tick about -30). Needs ffmpeg.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from advkit.audio import lufs, master, peak  # noqa: E402

MENU = os.path.join(HERE, '..', 'client', 'public', 'menu')
SRC = os.path.join(MENU, 'source', 'invitation_to_adventure.mp3')
DST = os.path.join(MENU, 'music', 'invitation_to_adventure.mp3')
FILE_LUFS = -20.0
VOLUME = 0.28          # keep in step with MENU_MUSIC_VOLUME in client/src/components/ScenarioLoader.tsx
FADE_OUT = 2.0         # seconds: the cue fades out on its own; this only catches the tail
GAP = 2.5              # seconds of silence before it starts again


def main():
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC],
                               capture_output=True, text=True, check=True).stdout)
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        shaped = os.path.join(tmp, 'shaped.wav')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', SRC, '-af',
                        f'afade=t=in:d=0.03,afade=t=out:st={dur - FADE_OUT:.3f}:d={FADE_OUT},apad=pad_dur={GAP}',
                        shaped], check=True)
        got = master(shaped, DST, FILE_LUFS, channels=2, bitrate='160k')
    import math
    heard = got + 20 * math.log10(VOLUME)
    print(f'{os.path.relpath(DST)}: {got:.1f} LUFS, peak {peak(DST):.1f} dBTP; heard at volume {VOLUME}: {heard:.1f} LUFS '
          f'(source {lufs(SRC):.1f} LUFS)')


if __name__ == '__main__':
    main()
