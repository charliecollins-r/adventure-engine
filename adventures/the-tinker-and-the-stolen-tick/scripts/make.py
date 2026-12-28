#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: rebuild, check, prove, capture and play it in one command.

    python3 scripts/make.py art              # every picture from the raw sheets: rooms, sprites, props, floors
    python3 scripts/make.py audio            # recorded takes installed, then effects, beds, footsteps and music
    python3 scripts/make.py adventure        # adventure.json from scripts/build_adventure.py, and the cover
    python3 scripts/make.py check            # the validator, pixel art, edge copies, the route (--strict: README, drift)
    python3 scripts/make.py showcase         # the validator's showcase bar and checklist (--strict: warnings fail)
    python3 scripts/make.py prove            # the soft-lock search, in segments
    python3 scripts/make.py play [dir]       # with the dev server running: route, tour, opening, items, footsteps, audio
    python3 scripts/make.py capture <N>      # a review round's material in playthrough-out/<id>/round-N/
    python3 scripts/make.py pack             # packages/<id>.zip (options in pack.json)
    python3 scripts/make.py all              # art, audio, adventure, check, prove

New pictures, takes and sounds are fetched by hand, one budgeted call at a time: make_pictures.py, voice_batch.py with
tools/advkit/voicegen.py, soundgen.py and musicgen.py.

Steps run in this order whatever order you name them in. Run from anywhere. The game plays at
http://localhost:5173/?play=<id> on the dev server once its folder is in adventures/ (no menu entry needed).
"""

import difflib, json, os, re, shutil, subprocess, sys, tempfile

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
SCRIPTS = HERE
ROOT = _engine_root()  # the Adventure Engine checkout
JSON = os.path.join(SCN, 'adventure.json')
ID = os.path.basename(SCN)
BASE = os.environ.get('ADVENTURE_BASE', 'http://localhost:5173')


def run(cmd, cwd=ROOT, check=True):
    print(f'\n$ {" ".join(cmd)}', flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check).returncode


# The art scripts, in the order their inputs need (scripts/README.md has the table).
ART = ['build_rooms.py', 'build_sprites.py', 'build_props.py', 'build_floors.py']


def art():
    for f in ART:
        run([sys.executable, os.path.join(SCRIPTS, f)], SCN)


def adventure():
    run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])
    run([sys.executable, os.path.join(SCRIPTS, 'build_cover.py')], SCN)  # the cover draws the built room
    if 'cover' not in json.load(open(JSON, encoding='utf-8'))['metadata']:  # a first cover: put it on the card
        run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])


def audio():
    # recorded takes installed (tools/advkit/voice.py: trim, -16 LUFS, audio/voice/voices.json), then every other sound
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'voice.py'), 'scripts/voice_takes.json'], SCN)
    run([sys.executable, os.path.join(SCRIPTS, 'make_audio.py')], SCN)


def readme_lists_every_script():
    """scripts/README.md must name every script here (playthrough/ too) and every ART step, so a new script can't
    slip in undocumented."""
    readme = open(os.path.join(SCRIPTS, 'README.md'), encoding='utf-8').read()
    names = {
        os.path.relpath(os.path.join(d, f), SCRIPTS)
        for d, ds, fs in os.walk(SCRIPTS)
        for f in fs
        if f.endswith(('.py', '.cjs', '.mjs')) and f != '__init__.py' and '__pycache__' not in d
    } | set(ART)
    missing = sorted(n for n in names if f'`{n}`' not in readme)
    if missing:
        sys.exit(f'scripts/README.md does not mention: {", ".join(missing)} (add a row: what it reads and writes)')
    print(f'scripts/README.md names all {len(names)} scripts')


def check(strict=False):
    if strict:
        readme_lists_every_script()
    run(['node', 'tools/validate-adventure.mjs', JSON])
    run([sys.executable, 'tools/check-pixel-art.py', JSON])
    run([sys.executable, 'tools/check-edge-copies.py', JSON])  # the rooms' edges are their own, not the anchor's
    run(['node', 'tools/playthrough/route-check.mjs', ID])
    run(['node', os.path.join(SCRIPTS, 'playthrough/hints.mjs')])  # no two rooms' hints point at each other
    run(['node', 'tools/playthrough/restores.mjs', os.path.join(SCN, 'adventure.json')])  # every autosave on the way can be finished from
    run(['node', os.path.join(SCRIPTS, 'playthrough/black_pan.mjs')])  # and the one off the way: out to her with a black pan
    if strict:
        with tempfile.TemporaryDirectory() as tmp:
            t = os.path.join(tmp, 'adventure.json')
            run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), t])
            a, b = open(JSON, encoding='utf-8').read(), open(t, encoding='utf-8').read()
            if a != b:
                print('\nDRIFT: adventure.json is not what build_adventure.py makes (edit the script, then `make.py adventure`):')
                for line in list(difflib.unified_diff(a.splitlines(), b.splitlines(), 'committed', 'rebuilt', n=0, lineterm=''))[:20]:
                    print('  ' + line[:150])
                sys.exit(1)
            print('\nNo drift: adventure.json matches build_adventure.py.')


def showcase(strict=False):
    # the showcase bar as warnings and the Showcase Recipe checklist (pass, fail, by eye); the cover video is filmed
    # last, with the dev server running (node tools/cover-video.mjs adventures/<id>). With --strict a warning (a
    # checklist FAIL among them) fails the step.
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', *(['--strict'] if strict else [])])


def prove():
    # in segments between the passwords' states; --cache skips a segment whose puzzle logic hasn't changed
    run(
        [
            'node',
            '--max-old-space-size=6000',
            'tools/softlock-search.mjs',
            JSON,
            '--milestones',
            '--max',
            '12000000',
            '--jobs',
            '2',
            '--cache',
            os.path.join(SCRIPTS, 'proof_cache.json'),
        ]
    )


def play(out=None, keep_going=False):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    # a capture goes on past a failed check, so the reviewers get the rest and the failure is listed; `play` stops at it
    failed = []

    def go(cmd):
        if run(cmd, check=not keep_going):
            failed.append(cmd[1])

    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    base = ['--base', BASE]
    go(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json'), '--mouse', *base])
    go(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json'), *base])
    go(['node', 'tools/playthrough/intro.cjs', ID, os.path.join(out, 'intro'), *base])
    go(['node', 'tools/playthrough/items-cover.cjs', ID, '--out', os.path.join(out, 'items-cover'), *base])
    go(['node', 'tools/playthrough/footsteps.cjs', ID, 'cross', os.path.join(out, 'footsteps'), *base])
    go([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    go([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    go([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])
    wt = os.path.join(SCN, 'walkthrough.md')  # his answers carry their own quotes, and a password check is no chapter
    text = open(wt, encoding='utf-8').read().replace('*""', '*"').replace('""*', '"*')
    text = re.sub(r'(?m)^## PASSWORD .*\n\n?', '', text)
    text = re.sub(
        r'(to|on|at) the \*\*(Tock|Somebody Small|Absalom Quill|Mother Nettlebone|Gentleman Grisle|Glint|Dame Honoria|Mossback|Sootkin|Parsnip|The Tick)\b',
        r'\1 **\2',
        text,
    )
    text = re.sub(r'(?m)^(- Say: \*"(.+?)"\*) \*\2\*$', r'\1', text)  # the question said twice
    open(wt, 'w', encoding='utf-8').write(re.sub(r'\n{3,}', '\n\n', text))
    if failed:
        print('\nFAILED in this capture: ' + ', '.join(failed))


def capture(n):
    # a review round's material, exactly the loop's capture list, in one folder the reviewers read (never the fixer's
    # notes or the commit messages): run with the dev server up and nothing else in its browser
    out = os.path.join(ROOT, 'playthrough-out', ID, f'round-{n}')
    os.makedirs(out, exist_ok=True)
    play(out, keep_going=True)
    with open(os.path.join(out, 'validator.txt'), 'w', encoding='utf-8') as f:
        subprocess.run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase'], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    with open(os.path.join(out, 'voice.txt'), 'w', encoding='utf-8') as f:
        subprocess.run([sys.executable, 'tools/advkit/voice.py', '--report', JSON], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    with open(os.path.join(out, 'route-check.txt'), 'w', encoding='utf-8') as f:
        subprocess.run(
            ['node', 'tools/playthrough/route-check.mjs', JSON, os.path.join(SCRIPTS, 'playthrough', 'route.json')],
            cwd=ROOT,
            stdout=f,
            stderr=subprocess.STDOUT,
        )
    prev = os.path.join(ROOT, 'playthrough-out', ID, f'round-{int(n) - 1}', 'reviews')
    if os.path.isdir(prev):
        shutil.copytree(prev, os.path.join(out, 'previous-reviews'), dirs_exist_ok=True)
    print(f'\nround {n} material: {out} (reviewers write their JSON to {out}/reviews/)')


def pack():
    # the package players download (packages/<id>.zip; a Steam Workshop item: tools/publish-workshop.mjs --dry-run)
    run(['node', 'tools/pack-adventure.mjs', SCN])


ORDER = ['art', 'audio', 'adventure', 'check', 'showcase', 'prove', 'play', 'capture', 'pack']
ALL = ['art', 'audio', 'adventure', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    if '--base' in args:
        i = args.index('--base')
        BASE = args[i + 1]
        del args[i : i + 2]
    if 'all' in args:
        args = [a for a in args if a != 'all'] + ALL
    extra = {}
    for step in ('play', 'capture'):
        if step in args:
            i = args.index(step)
            rest = [a for a in args[i + 1 :] if a not in ORDER]
            extra[step] = rest
            args = args[: i + 1] + [a for a in args[i + 1 :] if a in ORDER]
    bad = [a for a in args if a not in ORDER]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: {", ".join(ORDER)}, all)')
    for name in [n for n in ORDER if n in args]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'check':
            check(strict)
        elif name == 'showcase':
            showcase(strict)
        elif name == 'play':
            play((extra['play'] or [None])[0])
        elif name == 'capture':
            if not extra['capture']:
                sys.exit('capture needs a round number: make.py capture 1')
            capture(extra['capture'][0])
        else:
            globals()[name]()
    print('\nAll steps passed.')
