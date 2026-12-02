#!/usr/bin/env python3
"""Rebuild Isolation from its raw pictures and sounds, check it, and prove it can be finished: one command.

    python3 scenarios/isolation/scripts/make.py all        # art, audio, scenario, check, prove (prove takes ~30 min, ~13 GB)
    python3 scenarios/isolation/scripts/make.py art        # backgrounds, state sprites, Gus, people, props and icons
    python3 scenarios/isolation/scripts/make.py audio      # room beds, effects and music
    python3 scenarios/isolation/scripts/make.py scenario   # scenario.json from scripts/build_scenario.py
    python3 scenarios/isolation/scripts/make.py check      # validator, puzzle graph, walkthrough
    python3 scenarios/isolation/scripts/make.py prove      # the four soft-lock milestones (exhaustive)
    python3 scenarios/isolation/scripts/make.py play [dir] # playthrough + tour + audio facts (dev server must be running)

Steps run in this order whatever order you name them in. Run from anywhere; paths are resolved from this file.
Dependencies: scenarios/isolation/requirements.txt, ffmpeg, Node 20+, and Playwright for `play` (see scripts/README.md).
"""
import os, subprocess, sys, time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
ROOT = os.path.dirname(os.path.dirname(SCN))
REL = os.path.relpath(SCN, ROOT)                       # scenarios/isolation
JSON = f'{REL}/scenario.json'

def run(cmd, cwd):
    t = time.time()
    print(f'\n$ {" ".join(cmd)}   (in {os.path.relpath(cwd, ROOT) or "."})', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    print(f'  done in {time.time() - t:.0f} s', flush=True)

def art():
    # order matters: state sprites read the rebuilt backgrounds; props composite onto the state sprites
    for script in ('build_backgrounds.py', 'build_state_sprites.py', 'build_gus.py', 'build_people.py', 'build_props.py'):
        run([sys.executable, f'scripts/{script}'], SCN)

def audio():
    run([sys.executable, 'scripts/make_audio.py'], SCN)

def scenario():
    run([sys.executable, f'{REL}/scripts/build_scenario.py', JSON], ROOT)

def check():
    run(['node', 'tools/validate-scenario.mjs', JSON], ROOT)
    run(['node', 'tools/puzzle-graph.mjs', JSON, '--out', f'{REL}/puzzle-graph.md'], ROOT)
    log = os.environ.get('PLAY_LOG')                  # a play.cjs log.md: the walkthrough quotes each step's line
    if log:
        run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py', log], ROOT)
    else:
        print('  (walkthrough.md left as it is: set PLAY_LOG=<play log.md>, or run `make.py play`, to regenerate it)')

# The whole game is too big for one exhaustive search (it passes 13 GB), so it is proven in four milestones, each
# exhaustive, three of them starting from a setting.dev_skip shortcut. A goal needs a value: flag:bribed=true.
MILESTONES = [
    ('start to the kite read (chow hall excluded)', ['--exclude', 'chow', '--goal', 'flag:kite_read=true']),
    ('kite read to the order sent', ['--from-dev-skip', '--dev-skip', '2', '--goal', 'flag:order_sent=true']),
    ('plan sent to Dunleavy bribed', ['--from-dev-skip', '--dev-skip', '1', '--goal', 'flag:bribed=true']),
    ('drop day to the win', ['--from-dev-skip', '--dev-skip', '0', '--goal', 'win']),
]

def prove():
    for name, args in MILESTONES:
        print(f'\n## {name}')
        run(['node', '--max-old-space-size=13000', 'tools/softlock-search.mjs', JSON, '--max', '7000000'] + args, ROOT)

def play(out=None):
    out = out or os.path.join(ROOT, 'playthrough-out')
    run(['node', f'{REL}/scripts/playthrough/play.cjs', os.path.join(out, 'play')], ROOT)
    run(['node', f'{REL}/scripts/playthrough/tour.cjs', os.path.join(out, 'tour')], ROOT)
    run([sys.executable, f'{REL}/scripts/playthrough/audio_facts.py', os.path.join(out, 'audio.md')], ROOT)
    run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py', os.path.join(out, 'play', 'log.md')], ROOT)

STEPS = {'art': art, 'audio': audio, 'scenario': scenario, 'check': check, 'prove': prove, 'play': play}
ALL = ['art', 'audio', 'scenario', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    names = ALL if args == ['all'] else [a for a in args if a in STEPS]
    bad = [a for a in args if a not in STEPS and a != 'all' and not (args[0] == 'play' and a == args[-1] and len(args) == 2)]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: all, {", ".join(STEPS)})')
    for name in [n for n in STEPS if n in names]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'play':
            play(args[1] if len(args) == 2 and args[0] == 'play' else None)
        else:
            STEPS[name]()
    print('\nAll steps passed.')
