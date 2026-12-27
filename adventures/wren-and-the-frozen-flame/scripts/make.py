#!/usr/bin/env python3
"""Wren and the Frozen Flame: rebuild the art and check the game, one command each (scripts/README.md).

    python3 adventures/wren-and-the-frozen-flame/scripts/make.py art     # raw pictures → rooms, sheets, floors, adventure.json
    python3 adventures/wren-and-the-frozen-flame/scripts/make.py check   # validator (showcase bar), pixel art, floors, route
    python3 adventures/wren-and-the-frozen-flame/scripts/make.py prove   # the soft-lock search to the win
    python3 adventures/wren-and-the-frozen-flame/scripts/make.py cover   # covers/cover.webp (the hover loop: tools/cover-video.mjs)
    python3 adventures/wren-and-the-frozen-flame/scripts/make.py steps   # the Warm House's stone footsteps, from a recorded take
"""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
ROOT = os.path.normpath(os.path.join(SCN, '../..'))
REL = os.path.relpath(SCN, ROOT)
ART = ['build_refs.py', 'build_rooms.py', 'build_sprites.py', 'build_states.py', 'build_idle_life.py',
       'build_floors.py', 'apply_art.py', 'build_intro.py']


def run(*cmd):
    print('$', ' '.join(cmd), flush=True)
    if subprocess.call(cmd, cwd=ROOT):
        sys.exit(f'failed: {" ".join(cmd)}')


def art():
    for s in ART:
        run(sys.executable, os.path.join(HERE, s))


def check():
    run('node', 'tools/validate-adventure.mjs', f'{REL}/adventure.json', '--showcase')
    run(sys.executable, 'tools/check-pixel-art.py', f'{REL}/adventure.json')
    for v in ('den', 'workshop', 'warmhouse'):
        run('node', 'tools/preview-hotspots.mjs', f'{REL}/adventure.json', v, '--check', '--mask',
            f'{REL}/backgrounds/floor_masks/{v}.png', '--clean', '--ghosts', '--out', f'playthrough-out/wren-floor-{v}.png')
    run('node', 'tools/playthrough/route-check.mjs', os.path.basename(SCN))


def prove():
    run('node', 'tools/softlock-search.mjs', f'{REL}/adventure.json', '--goal', 'win')


def cover():
    run(sys.executable, os.path.join(HERE, 'build_cover.py'))


def steps():
    run(sys.executable, os.path.join(HERE, 'make_steps.py'))


STEPS = {'art': art, 'check': check, 'prove': prove, 'cover': cover, 'steps': steps}
if __name__ == '__main__':
    for step in sys.argv[1:] or ['art', 'check', 'prove']:
        STEPS[step]()
