#!/usr/bin/env python3
"""Wren and the Frozen Flame: the Warm House's stone footsteps (walk_area.footsteps on `warmhouse`). Run from anywhere:

    python3 adventures/wren-and-the-frozen-flame/scripts/make_steps.py      # or: make.py steps

Cuts audio/steps/source/stone_steps.mp3 (one ElevenLabs sound-generation take of leather boots on bare stone, Dec 27
2026, the owner: the code-made stone steps needed to sound "more real"; the same take Follow the Water's cave and ruin
use, its prompt in adventures/follow-the-water/scripts/recorded_sfx.json) into audio/steps/stone_step_1..6 with
sfx.recorded_steps, each mastered to -24 LUFS (tools/advkit/audio.py TARGETS: footsteps) and measured again
(advkit.audio.relevel). The wood steps came with the package and are left alone. Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SCN, '..', '..', 'tools'))
import sfx
from advkit import audio

STEPS = os.path.join(SCN, 'audio', 'steps')
SRC = os.path.join(STEPS, 'source', 'stone_steps.mp3')
TARGET = -24.0

if __name__ == '__main__':
    steps = sfx.recorded_steps(SRC, secs=0.42)
    if len(steps) < 6:
        sys.exit(f'{SRC}: only {len(steps)} steps found')
    levels = []
    for i, x in enumerate(steps, 1):
        path = os.path.join(STEPS, f'stone_step_{i}.mp3')
        sfx.save_short(x, path, lufs=TARGET)
        levels.append(audio.relevel(path, TARGET))
    print('stone: ' + ', '.join(f'{v:.1f}' for v in levels) + ' LUFS')
