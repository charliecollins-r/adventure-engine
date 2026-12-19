"""Install the owner's recorded score (ElevenLabs Music, Dec 10 2026) as seamless, mastered loops.

    cd adventures/the-harvest && python3 scripts/install_music.py [--report]

Reads the owner's files as they came (audio/music/source/*.mp3, 60 s, 44.1 kHz stereo) and writes
audio/music/the_hold.mp3, corridors.mp3 and alarm.mp3:

1. The loop point: the generator plays on past a whole bar and (Corridors) fades out at the end, so each piece is cut
   at the beat, near the end, where the music sounds most like its own first two seconds (log-spectrum bands, compared
   frame by frame; searched a few frames either side of the beat, then to the sample by waveform cross-correlation).
2. The seam (1 and 2 are advkit.audio.seamless_loop): the first CROSSFADE seconds of the loop are blended with what followed the cut (equal power), so the
   wrap from the last sample back to the first carries on the reverb and the pads instead of restarting them.
3. Mastered with advkit.audio.master to each piece's LUFS (the loudness table's music row: at music_volume 0.28 heard
   at about -34.5 (the Hold, under the room's voices), -34 (Corridors) and -32 (the Alarm)), stereo 128 kbps.

--report renders three loops of each and prints the loudness of the second right around each seam against the music
around it (a click or a gap shows as a jump).
"""
import os
import sys

sys.path.insert(0, os.environ.get('ADVKIT_TOOLS') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools'))
from advkit import audio  # noqa: E402

SRC = 'audio/music/source'
# out name: (the owner's file, BPM, beats in the loop, crossfade seconds, LUFS)
PIECES = {
    'the_hold': ('living_hull.mp3', 60, 56, 1.0, -23.5),       # "The Hold": the Stasis Hold, its close-up, the glimpse
    'corridors': ('deep_hull_loop.mp3', 70, 64, 1.0, -23.0),   # "Corridors": every other first-floor room, under speech
    'alarm': ('pursuit_loop.mp3', 140, 132, 0.25, -21.0),      # "Alarm": while the hunters are out
}


def main():
    # the method is advkit.audio's (loop_point, make_loop, master: tested there); this script only names the pieces
    for name, (src, bpm, beats, cf, target) in PIECES.items():
        out = f'audio/music/{name}.mp3'
        secs, got = audio.seamless_loop(os.path.join(SRC, src), out, bpm, beats, crossfade=cf, lufs_target=target)
        print(f'{out}: loop {secs:.3f} s ({beats} beats at {bpm}), crossfade {cf} s, {got:.1f} LUFS')
        if '--report' in sys.argv:
            x, sr = audio._load_stereo(out)
            for seam, near, around, jump in audio.seam_steps(x, sr):
                print(f'  seam at {seam:6.2f} s: 100 ms around it {near:5.1f} dB, 4 s around it {around:5.1f} dB, '
                      f'largest sample step {jump:.3f}')


if __name__ == '__main__':
    main()
