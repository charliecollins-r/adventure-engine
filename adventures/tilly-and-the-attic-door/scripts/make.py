#!/usr/bin/env python3
"""Rebuild Tilly and the Attic Door's adventure.json, check it, prove it can be finished, play it: one command.

    python3 adventures/tilly-and-the-attic-door/scripts/make.py art              # every picture the scripts make, in order
    python3 adventures/tilly-and-the-attic-door/scripts/make.py audio            # synthesised sounds, then voice/step levels
    python3 adventures/tilly-and-the-attic-door/scripts/make.py repro            # rebuild art + audio in a temp copy: do the
                                                                                 # committed files come out the same?
    python3 adventures/tilly-and-the-attic-door/scripts/make.py adventure         # adventure.json from build_adventure.py
    python3 adventures/tilly-and-the-attic-door/scripts/make.py check            # the validator (0 errors, 0 warnings) and
                                                                                 # every sound on the loudness table, the floor against its mask
    python3 adventures/tilly-and-the-attic-door/scripts/make.py check --strict   # validator, the attic prompt against the
                                                                                 # lock (painted facts), RUNBOOK.md against
                                                                                 # runbook.json, then rebuild
                                                                                 # adventure.json in a temp dir: exit 1 if
                                                                                 # it drifted
    python3 adventures/tilly-and-the-attic-door/scripts/make.py prove            # soft-lock search (seconds)
    python3 adventures/tilly-and-the-attic-door/scripts/make.py play [dir]       # playthrough, tour, audio, script
    python3 adventures/tilly-and-the-attic-door/scripts/make.py pack             # the adventure package, under 12 MB
    python3 adventures/tilly-and-the-attic-door/scripts/make.py runbook          # the owner's runbook from scripts/runbook.json:
                                                                                 # masks, references, RUNBOOK.md, an HTML page
    python3 adventures/tilly-and-the-attic-door/scripts/make.py all              # art, audio, adventure, check, prove, runbook

Steps run in this order whatever order you name them in. Run from anywhere; paths are resolved from this file.
The art and sound steps run every script in the order their inputs need (see scripts/README.md for what each reads
and writes); they need Pillow, NumPy, OpenCV and ffmpeg. `play` needs the dev server (cd client && npm run dev) and Playwright with Chromium.
"""
import difflib, os, subprocess, sys, tempfile, time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
ROOT = os.path.dirname(os.path.dirname(SCN))
ID = os.path.basename(SCN)                             # tilly-and-the-attic-door
REL = os.path.relpath(SCN, ROOT)                       # adventures/tilly-and-the-attic-door
JSON = f'{REL}/adventure.json'

def run(cmd, cwd=ROOT):
    t = time.time()
    print(f'\n$ {" ".join(cmd)}   (in {os.path.relpath(cwd, ROOT)})', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    print(f'  done in {time.time() - t:.0f} s', flush=True)

# The order matters: each script reads what the ones before it write (README.md has the table).
ART = ['build_paint_edits.py', 'build_closeup_edits.py', 'build_floor.py', 'build_chest_lift.py', 'build_top_spin.py',
       'build_lid_lining.py', 'build_lid_drawing.py',
       'build_drawing_item.py', 'build_sprites.py', 'build_walkout_poses.py', 'build_pose_talk.py', 'build_yawn.py',
       'draw_window_rain.py',
       'build_win_cocoa.py', 'build_intro_picture.py', 'build_lantern_sway.py', 'build_cover.py']
AUDIO = ['make_ambience.py', 'make_sfx.py', 'make_recorded_sfx.py', 'master_audio.py', 'make_music.py']

def art(where=SCN):
    for f in ART:
        run([sys.executable, os.path.join(SCRIPTS, f)], cwd=where)

def audio(where=SCN):
    # recorded takes first (tools/advkit/voice.py: trim, -16 LUFS, audio/voice/voices.json; installed clips are left
    # alone, so this is a no-op once they are in), then the synthesised sounds and the levels
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'voice.py'), 'scripts/voice_takes.json'], cwd=where)
    for f in AUDIO:
        run([sys.executable, os.path.join(SCRIPTS, f)], cwd=where)

def repro():
    """Rebuild every picture and sound in a temp copy of the adventure and compare them with the committed files by
    hash: what differs was hand-edited or comes from a script that changed. Writes nothing in the repo."""
    import hashlib, shutil
    digest = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, 'adventures', ID)
        shutil.copytree(SCN, copy)
        os.symlink(os.path.join(ROOT, 'tools'), os.path.join(tmp, 'tools'))     # the scripts import tools/ by path
        before = {os.path.relpath(os.path.join(d, f), copy): digest(os.path.join(d, f))
                  for d, _, fs in os.walk(copy) for f in fs}
        art(copy); audio(copy)
        changed = sorted(r for r, h in before.items() if os.path.exists(os.path.join(copy, r))
                         and digest(os.path.join(copy, r)) != h)
    if changed:
        print(f'\n  repro: {len(changed)} file(s) came out different from the committed ones:')
        for r in changed:
            print('    ' + r)
        sys.exit(1)
    print('\n  repro: every picture and sound rebuilds to the committed bytes')

def adventure():
    run([sys.executable, f'{REL}/scripts/build_adventure.py', JSON])

def check():
    run(['node', 'tools/validate-adventure.mjs', JSON])
    # every sound against the loudness table, as heard (tools/advkit/audio.py TARGETS): exit 1 if one is off
    run([sys.executable, 'tools/advkit/audio.py', '--check', JSON])
    # the floor against its mask (rule 16): every edge inside the painted floor, every stand spot on it
    run(['node', 'tools/preview-hotspots.mjs', JSON, 'attic', '--check', '--mask',
         f'{REL}/backgrounds/floor_masks/attic.png', '--clean', '--ghosts', '--out',
         os.path.join(tempfile.gettempdir(), 'tilly-attic-floor.png')])
    # every icon, pose, painting and speaker still on a stand-in has a runbook step (tools/advkit/runbook.py)
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), '--coverage', 'scripts/runbook.json'], cwd=SCN)

def readme_lists_every_script():
    """scripts/README.md's table must name every script in this folder (playthrough/ too) and every
    step make.py runs, so a new script can't slip in undocumented. Exits 1 with the missing names."""
    readme = open(os.path.join(SCRIPTS, 'README.md'), encoding='utf-8').read()
    names = {f for d, ds, fs in os.walk(SCRIPTS) for f in fs if f.endswith(('.py', '.cjs', '.mjs'))
             and '__pycache__' not in d} | set(ART) | set(AUDIO)
    missing = sorted(n for n in names if f'`{n}`' not in readme and f'/{n}`' not in readme and f' {n}' not in readme)
    if missing:
        print(f'\n  scripts/README.md doesn\'t mention: {", ".join(missing)}  (add a row: what it reads and writes)')
        sys.exit(1)
    print(f'\n  scripts/README.md: names all {len(names)} scripts')

def painted_facts():
    """The painted facts written back into the prompts (ART_GUIDE -> Painted Facts): the attic's prompt in design.md
    must describe the colour lock as built (its key count and every colour), or the doc no longer describes the game
    the next builder copies. Exits 1 on a miss."""
    import json
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from advkit.adventure import design_prompt, check_painted_keypad
    scn = json.load(open(os.path.join(SCN, 'adventure.json'), encoding='utf-8'))
    lock = next(w for w in scn['puzzle_widgets'] if w['id'] == 'color_lock')
    try:
        n = check_painted_keypad(design_prompt(os.path.join(SCN, 'design.md'), '### 1.'), lock)
    except AssertionError as e:
        sys.exit(f'\n  design.md: {e}')
    print(f'\n  design.md: the attic prompt paints the lock as built ({n} keys, every colour)')

def check_strict():
    """The README check, the painted facts, the validator, then adventure.json rebuilt into a temp dir and compared
    with the committed file. Writes nothing in the repo; exits 1 on drift (someone hand-edited the JSON: move the
    edit into build_adventure.py)."""
    readme_lists_every_script()
    painted_facts()
    check()
    # RUNBOOK.md against scripts/runbook.json (round 12: a stale doc once asked for 73 flat takes): exit 1 on drift
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--check',
         'RUNBOOK.md'], cwd=SCN)
    read = lambda f: open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'adventure.json')
        run([sys.executable, f'{REL}/scripts/build_adventure.py', out])
        committed, rebuilt = read(os.path.join(SCN, 'adventure.json')), read(out)
    if committed == rebuilt:
        print('\n  adventure.json: up to date (matches build_adventure.py byte for byte)')
        return
    diff = list(difflib.unified_diff(committed.splitlines(), rebuilt.splitlines(), 'adventure.json (committed)',
                                     'adventure.json (rebuilt)', n=0, lineterm=''))
    print(f'\n  adventure.json: DRIFT, {sum(1 for l in diff[2:] if l[:1] in "+-")} lines differ')
    for l in diff[2:14]:
        print('    ' + l[:150])
    print('\nThe committed adventure.json is not what build_adventure.py makes: edit the script, then `make.py adventure`.')
    sys.exit(1)

# The whole game, exhaustively (a few hundred states). The keypad lets the search guess the code, so the clue is
# proven reachable on its own, and the win again with the code entered only after its clue (--fair-keypads).
GOALS = [('the win', ['--goal', 'win']), ('the clue (the drawing seen)', ['--goal', 'flag:drawing_seen=true']),
         ('the win, the code only after its clue', ['--goal', 'win', '--fair-keypads']),
         # each password's state (setting.passwords) to the win, built as the player gets it
         ('password PEPPER (key) to the win', ['--from-password', 'key', '--goal', 'win']),
         ('password BISCUIT (drawing) to the win', ['--from-password', 'drawing', '--goal', 'win'])]

def prove():
    for name, args in GOALS:
        print(f'\n## {name}')
        run(['node', 'tools/softlock-search.mjs', JSON] + args)

def play(out=None):
    # the shared harness in tools/playthrough/ with this adventure's route.json and tour.json (the local wrappers in
    # playthrough/ set Tilly's settle time for the spoken opening)
    out = os.path.abspath(out or os.path.join(ROOT, 'playthrough-out', ID))
    pt = f'{REL}/scripts/playthrough'
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), f'{pt}/route.json'])
    run(['node', f'{pt}/tour.cjs', os.path.join(out, 'tour')])
    # every footstep against the walk frame on screen: exit 1 if one lands off a plant frame (0 or columns/2)
    run(['node', 'tools/playthrough/footsteps.cjs', ID, 'attic', os.path.join(out, 'footsteps')])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    print(f'\n  playthrough written to {out}')

# The package players download (packages/<id>.zip). Its options live in the adventure's pack.json, which
# tools/pack-adventure.mjs reads on every pack, so `node tools/pack-adventure.mjs adventures/tilly-and-the-attic-door`
# by hand makes the same small package (under the 12 MB budget: the figure lives in pack.json's note).
def pack():
    run(['node', 'tools/pack-adventure.mjs', REL])

# The owner's runbook (tools/advkit/runbook.py): every open ask in scripts/runbook.json, its masks and true-size
# references made fresh, her unvoiced lines gathered into one batch. RUNBOOK.md is committed (pictures by path); the
# self-contained page and the dashboard cards go to playthrough-out/ (send or publish the page).
def runbook():
    out = os.path.join(ROOT, 'playthrough-out', ID)
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--md', 'RUNBOOK.md',
         '--html', os.path.join(out, 'runbook.html'), '--cards', os.path.join(out, 'runbook_cards.json')], cwd=SCN)

STEPS = {'art': art, 'audio': audio, 'repro': repro, 'adventure': adventure, 'check': check, 'prove': prove, 'pack': pack,
         'play': play, 'runbook': runbook}
ALL = ['art', 'audio', 'adventure', 'check', 'prove', 'runbook']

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
