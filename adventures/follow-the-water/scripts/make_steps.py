#!/usr/bin/env python3
"""Follow the Water: her footsteps, by floor. Run from anywhere:

    python3 adventures/follow-the-water/scripts/make_steps.py

Writes six steps of each kind to audio/steps/, mastered to -24 LUFS (tools/advkit/audio.py TARGETS: footsteps) with
sfx.save_short, each then measured as the loudness check measures it and levelled again if it is more than 1 dB off
(advkit.audio.relevel; round 14: leaf_step_6 came out 6 dB under the rest, a loud transient into the limiter):

    leaf_step_1..6     leaf litter and soft earth, everywhere else (character.footsteps): cut from the owner's recording,
                       audio/steps/source/jungle_steps.mp3 (an ElevenLabs sound effect, Dec 19 2026) by
                       sfx.recorded_steps, or sfx.footstep('leaf') without it
    gravel_step_1..6   the river's gravel bar: sfx.footstep('gravel')
    sand_step_1..6     the spring pool's white sand: sfx.footstep('sand')
    stone_step_1..6    the ruin's plaza and stair, the cave mouth's limestone, the falls' rock ledge and the Old Steps'
                       paving: cut by sfx.recorded_steps from a recorded take, audio/source/sfx/stone_steps.mp3 (an
                       ElevenLabs sound effect of leather boots on bare stone, Dec 27 2026, the owner: "needs to be more
                       real sounding"; declared in recorded_sfx.json with no `out`, fetched by fetch_recorded_sfx.py),
                       or sfx.footstep('stone') without it. Wren's warm house plays the same six (its make.py steps).

The surfaces live in tools/sfx.py (round 15: they were written out here first); the clips come out byte for byte as
they did (the stone set came from them until Dec 27 2026). build_adventure.py gives river, pool, ruin, cave, falls and aguada_hill their own set (walk_area.footsteps,
FLOOR_STEPS) as soon as all six files exist. Gravel and sand are still made by code, stand-ins until recorded steps replace them.
Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, "../../.."))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import sfx
from advkit import audio

STEPS = os.path.join(SCN, 'audio', 'steps')
os.makedirs(STEPS, exist_ok=True)
TARGET = -24.0
SRC = os.path.join(STEPS, 'source', 'jungle_steps.mp3')
STONE_SRC = os.path.join(SCN, 'audio', 'source', 'sfx', 'stone_steps.mp3')

# made in this order (sfx.noise draws from one shared generator, so the order keeps the clips as they were)
SETS = {
    'leaf': sfx.recorded_steps(SRC) if os.path.exists(SRC) else [sfx.footstep('leaf', i) for i in range(1, 7)],
    'gravel': [sfx.footstep('gravel', i) for i in range(1, 7)],
    'sand': [sfx.footstep('sand', i) for i in range(1, 7)],
    # made last, so the recorded take leaves the code-made sets above byte for byte as they were
    'stone': (sfx.recorded_steps(STONE_SRC, secs=0.42) if os.path.exists(STONE_SRC)
              else [sfx.footstep('stone', i) for i in range(1, 7)]),
}
for kind, steps in SETS.items():
    levels = []
    for i, x in enumerate(steps, 1):
        path = os.path.join(STEPS, f'{kind}_step_{i}.mp3')
        sfx.save_short(x, path, lufs=TARGET)
        levels.append(audio.relevel(path, TARGET))
    print(f'{kind}: ' + ', '.join(f'{v:.1f}' for v in levels) + ' LUFS')
