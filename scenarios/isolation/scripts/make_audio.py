#!/usr/bin/env python3
"""Isolation's sound: room beds built from CC0 recordings in audio/source/ plus synthesised room tone.

Run from the scenario folder: python3 scripts/make_audio.py  (needs ffmpeg)

  audio/ambient_cell_night.mp3   lights out: a faint cell-block hum, and a man coughing a few cells down the tier
                                 twice per 45 s loop (OwlStorm's "Cough (3)", freesound.org/s/151217, CC0)

Every bed is mastered quiet (-30 LUFS) so lines and effects sit on top. The originals stay in audio/source/ untouched.
"""
import subprocess

def ff(*args):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *args], check=True)

LOOP = 45                         # seconds
COUGHS = [(9.0, 0, 1.0), (31.5, -2, 0.7)]   # (start s, semitones, gain): the second a little lower and further off

def cell_night():
    src = 'audio/source/cough_owlstorm_151217.wav'
    inputs, chains, mix = [], [], []
    # room tone: a low mains hum and soft brown noise, as if through the walls
    chains.append(f'sine=f=60:d={LOOP},volume=0.025[hum]')
    chains.append(f'anoisesrc=c=brown:a=0.02:d={LOOP},lowpass=f=300[air]')
    mix += ['[hum]', '[air]']
    for i, (at, semis, gain) in enumerate(COUGHS):
        inputs += ['-i', src]
        rate = 44100 * 2 ** (semis / 12)
        # down the tier: duller (low-pass), thinner (high-pass), a concrete corridor's echo, delayed into place
        chains.append(f'[{i}:a]aformat=channel_layouts=mono,asetrate={rate:.0f},aresample=44100,'
                      f'highpass=f=180,lowpass=f=1800,aecho=0.8:0.6:90|190:0.35|0.2,'
                      f'volume={0.5 * gain},adelay={int(at * 1000)},apad=whole_dur={LOOP}[c{i}]')
        mix.append(f'[c{i}]')
    chains.append(f'{"".join(mix)}amix=inputs={len(mix)}:normalize=0,atrim=0:{LOOP},'
                  f'afade=t=in:d=0.5,afade=t=out:st={LOOP - 0.5}:d=0.5,loudnorm=I=-30:TP=-3:LRA=15[out]')
    ff(*inputs, '-filter_complex', ';'.join(chains), '-map', '[out]', '-ac', '2', '-ar', '44100',
       '-c:a', 'libmp3lame', '-q:a', '3', 'audio/ambient_cell_night.mp3')
    print('wrote audio/ambient_cell_night.mp3')

if __name__ == '__main__':
    cell_night()
