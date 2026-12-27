#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: stand-in sounds, music and voices from code (tools/sfx.py recipes, tools/chiptune.py songs), so the game
is never silent (CLAUDE.md: never ship a silent game). Run from anywhere:

    python3 adventures/<id>/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects and chimes -18 LUFS,
footsteps -24, the room bed -30, music -22, and a wordless murmur for each of lines.py's lines at -16 (voices) in
audio/voice/standin/, so the opening, the deaths and the win are paced and heard before the real takes exist. The
recorded score replaces the chiptune per area once the cap allows (tools/advkit/musicgen.py; the agent guide, Sound
and Voices). Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this adventure was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import numpy as np
import sfx, chiptune
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR, NARRATOR_LINES

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)

# effects: a key turning in a lock, the drawer sliding, the door slammed in the opening, the fall down the cellar
sfx.save(sfx.clank(pitch=1.4, secs=0.5), os.path.join(A, 'key_turn.mp3'), lufs=-18)
sfx.save(sfx.rasp(strokes=2, rate=3.0), os.path.join(A, 'drawer.mp3'), lufs=-20)
sfx.save(sfx.clank(pitch=0.6, secs=0.8), os.path.join(A, 'door_slam.mp3'), lufs=-23)   # an intro impact: -23 (its mixer)
sfx.save(sfx.clank(pitch=0.4, secs=0.6), os.path.join(A, 'thud.mp3'), lufs=-18)
sfx.save(sfx.clank(pitch=0.9, secs=0.7), os.path.join(A, 'gate_rattle.mp3'), lufs=-18)

# the chimes (setting.sounds): a pickup, a combine, a point scored, the win
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([523.3, 659.3, 784.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([392.0, 523.3, 659.3, 784.0, 1046.5], step=0.14, hold=0.9), os.path.join(A, 'win.mp3'), lufs=-18)

# footsteps on the floorboards (character.footsteps): six so no two in a row sound the same; give each floor its own
# surface with walk_area.footsteps once the rooms are real (sfx.footstep: wood, stone, gravel, grass...)
for i in range(1, 7):
    sfx.save_short(sfx.footstep('wood', variant=i), os.path.join(A, 'steps', f'wood_step_{i}.mp3'), lufs=-24)

# a room bed: a low hum with a drip now and then (a 30 s loop)
bed = sfx.bed(30, [sfx.hum(30, 110, 0.2), sfx.at(sfx.drip(), 9.0, 30, gain=0.5), sfx.at(sfx.drip(1.2), 21.5, 30, gain=0.4)])
sfx.save(bed, os.path.join(A, 'ambient_room.mp3'), lufs=-30, loop=True)

def murmur(text, seed=0, f=118):
    """A stand-in voice: a hummed, wordless murmur with syllables, about as long as the line takes to say, so the
    sequence that waits for it is paced like the real take. Never mistaken for words. f: the pitch (the narrator lower)."""
    r = np.random.default_rng(seed)
    secs = max(1.0, 0.85 * reading_seconds(text))
    n = int(secs * sfx.SR)
    t = np.arange(n) / sfx.SR
    f0 = f * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t + 6 * r.random())) * np.linspace(1.06, 0.9, n)
    ph = 2 * np.pi * np.cumsum(f0) / sfx.SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    syl = max(2, round(secs * 4.0))
    centres = (np.arange(syl) + 0.5 + 0.25 * (r.random(syl) - 0.5)) * secs / syl
    env = sum(np.exp(-0.5 * ((t - c) / (0.32 * secs / syl)) ** 2) for c in centres)
    mix = np.interp(t, centres, r.random(syl))                 # each syllable its own vowel colour
    out = (sfx.band(src, 220, 900) * (1 - 0.6 * mix) + sfx.band(src, 900, 2600) * (0.3 + 0.6 * mix)) * env
    return sfx.norm(out)

for i, (clip, text) in enumerate(STANDIN.items()):
    sfx.save(murmur(text, i, 92 if clip in NARRATOR_LINES else 118), os.path.join(SCN, STANDIN_DIR, f'{clip}.mp3'), lufs=-16)

# music: a short looping tune (see tools/chiptune.py for the song format and the voices)
song = {
    'tempo': 84, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.8, 'notes': 'A2:2 E2:2 F2:2 E2:2'},
        {'voice': 'pad', 'volume': 0.35, 'notes': 'A3+C4+E4:4 F3+A3+C4:2 E3+G#3+B3:2'},
    ],
}
secs = chiptune.write(song, os.path.join(A, 'music_room.mp3'))
print(f'wrote audio/: effects, chimes, footsteps, ambient_room, music_room ({secs:.1f} s), {len(STANDIN)} stand-in voices')
