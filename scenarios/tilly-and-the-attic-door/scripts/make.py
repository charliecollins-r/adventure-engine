#!/usr/bin/env python3
"""Rebuild Tilly and the Attic Door's scenario.json, check it, prove it can be finished, play it: one command.

    python3 scenarios/tilly-and-the-attic-door/scripts/make.py scenario         # scenario.json from build_scenario.py
    python3 scenarios/tilly-and-the-attic-door/scripts/make.py check            # the validator (0 errors, 0 warnings)
    python3 scenarios/tilly-and-the-attic-door/scripts/make.py check --strict   # validator, then rebuild scenario.json
                                                                                 # in a temp dir: exit 1 if it drifted
    python3 scenarios/tilly-and-the-attic-door/scripts/make.py prove            # soft-lock search (seconds)
    python3 scenarios/tilly-and-the-attic-door/scripts/make.py play [dir]       # playthrough, tour, audio, script
    python3 scenarios/tilly-and-the-attic-door/scripts/make.py all              # scenario, check, prove

Steps run in this order whatever order you name them in. Run from anywhere; paths are resolved from this file.
The art and sound scripts (build_sprites.py, make_sfx.py...) are run by hand when their raw material changes: see
scripts/README.md. `play` needs the dev server (cd client && npm run dev) and Playwright with Chromium.
"""
import difflib, os, subprocess, sys, tempfile, time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
ROOT = os.path.dirname(os.path.dirname(SCN))
ID = os.path.basename(SCN)                             # tilly-and-the-attic-door
REL = os.path.relpath(SCN, ROOT)                       # scenarios/tilly-and-the-attic-door
JSON = f'{REL}/scenario.json'

def run(cmd, cwd=ROOT):
    t = time.time()
    print(f'\n$ {" ".join(cmd)}   (in {os.path.relpath(cwd, ROOT)})', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    print(f'  done in {time.time() - t:.0f} s', flush=True)

def scenario():
    run([sys.executable, f'{REL}/scripts/build_scenario.py', JSON])

def check():
    run(['node', 'tools/validate-scenario.mjs', JSON])

def check_strict():
    """The validator, then scenario.json rebuilt into a temp dir and compared with the committed file. Writes
    nothing in the repo; exits 1 on drift (someone hand-edited the JSON: move the edit into build_scenario.py)."""
    check()
    read = lambda f: open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'scenario.json')
        run([sys.executable, f'{REL}/scripts/build_scenario.py', out])
        committed, rebuilt = read(os.path.join(SCN, 'scenario.json')), read(out)
    if committed == rebuilt:
        print('\n  scenario.json: up to date (matches build_scenario.py byte for byte)')
        return
    diff = list(difflib.unified_diff(committed.splitlines(), rebuilt.splitlines(), 'scenario.json (committed)',
                                     'scenario.json (rebuilt)', n=0, lineterm=''))
    print(f'\n  scenario.json: DRIFT, {sum(1 for l in diff[2:] if l[:1] in "+-")} lines differ')
    for l in diff[2:14]:
        print('    ' + l[:150])
    print('\nThe committed scenario.json is not what build_scenario.py makes: edit the script, then `make.py scenario`.')
    sys.exit(1)

# The whole game, exhaustively (a few hundred states). The keypad lets the search guess the code, so the clue is
# proven reachable on its own too.
GOALS = [('the win', ['--goal', 'win']), ('the clue (the drawing seen)', ['--goal', 'flag:drawing_seen=true'])]

def prove():
    for name, args in GOALS:
        print(f'\n## {name}')
        run(['node', 'tools/softlock-search.mjs', JSON] + args)

def play(out=None):
    # the shared harness in tools/playthrough/ with this scenario's route.json and tour.json (the local wrappers in
    # playthrough/ set Tilly's settle time for the spoken opening)
    out = os.path.abspath(out or os.path.join(ROOT, 'playthrough-out', ID))
    pt = f'{REL}/scripts/playthrough'
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), f'{pt}/route.json'])
    run(['node', f'{pt}/tour.cjs', os.path.join(out, 'tour')])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    print(f'\n  playthrough written to {out}')

STEPS = {'scenario': scenario, 'check': check, 'prove': prove, 'play': play}
ALL = ['scenario', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    if strict and args != ['check']:
        sys.exit('--strict goes with check alone: make.py check --strict')
    play_dir = args[1] if len(args) == 2 and args[0] == 'play' else None
    names = ALL if args == ['all'] else [a for a in args if a in STEPS]
    bad = [a for a in args if a not in STEPS and a != 'all' and a != play_dir]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: all, {", ".join(STEPS)})')
    for name in [n for n in STEPS if n in names]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'check' and strict:
            check_strict()
        elif name == 'play':
            play(play_dir)
        else:
            STEPS[name]()
    print('\nAll steps passed.')
