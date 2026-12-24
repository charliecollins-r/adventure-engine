#!/usr/bin/env python3
"""As Big as It Looks: rebuild, check, prove and play it in one command.

    python3 adventures/as-big-as-it-looks/scripts/make.py art              # the paintings, sprites and floors, in order
    python3 adventures/as-big-as-it-looks/scripts/make.py audio            # stand-in music, effects and room beds
    python3 adventures/as-big-as-it-looks/scripts/make.py adventure         # adventure.json from scripts/build_adventure.py, and the cover
    python3 adventures/as-big-as-it-looks/scripts/make.py check            # the validator (0 errors expected)
    python3 adventures/as-big-as-it-looks/scripts/make.py check --strict   # also: scripts/README.md names every script, and
                                                                          # the committed adventure.json matches the script
    python3 adventures/as-big-as-it-looks/scripts/make.py showcase [--strict]  # the validator's showcase bar and checklist
    python3 adventures/as-big-as-it-looks/scripts/make.py prove            # the soft-lock search to the win (seconds, exhaustive)
    python3 adventures/as-big-as-it-looks/scripts/make.py play [dir]       # playthrough, tour, footsteps, audio facts, every line
                                                                          # (dev server running; PLAYTHROUGH_BASE for another port)
    python3 adventures/as-big-as-it-looks/scripts/make.py pack             # packages/as-big-as-it-looks.zip (options in pack.json)
    python3 adventures/as-big-as-it-looks/scripts/make.py all              # art, audio, adventure, check, prove

The Gemini pictures are made once by scripts/make_pictures.py (never re-made; not part of `all`).
Steps run in this order whatever order you name them in. Run from anywhere.
"""
import difflib, json, os, subprocess, sys, tempfile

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
ROOT = _engine_root()   # the Adventure Engine checkout
JSON = os.path.join(SCN, 'adventure.json')
ID = "as-big-as-it-looks"

def run(cmd, cwd=ROOT):
    print(f'\n$ {" ".join(cmd)}', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)

# The art scripts, in the order their inputs need (each reads what the ones before it write; scripts/README.md has
# the table): the rooms on their own grid, then the sprites (every drawn size) and icons, then the floors.
ART = ['build_rooms.py', 'build_sprites.py', 'build_floors.py']

def art():
    for f in ART:
        run([sys.executable, os.path.join(SCRIPTS, f)], SCN)

def adventure():
    run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])
    run([sys.executable, os.path.join(SCRIPTS, 'build_cover.py')], SCN)        # the cover draws the built room
    if 'cover' not in json.load(open(JSON, encoding='utf-8'))['metadata']:   # a first cover: put it on the card
        run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])

def audio():
    # no voices yet (the owner's call): the stand-in music, effects and room beds (tools/chiptune.py, tools/sfx.py)
    run([sys.executable, os.path.join(SCRIPTS, 'make_audio.py')], SCN)

def readme_lists_every_script():
    """scripts/README.md must name every script here (playthrough/ too) and every ART step, so a new script can't
    slip in undocumented."""
    readme = open(os.path.join(SCRIPTS, 'README.md'), encoding='utf-8').read()
    names = {f for d, ds, fs in os.walk(SCRIPTS) for f in fs if f.endswith(('.py', '.cjs', '.mjs'))
             and '__pycache__' not in d} | set(ART)
    missing = sorted(n for n in names if f'`{n}`' not in readme)
    if missing:
        sys.exit(f'scripts/README.md does not mention: {", ".join(missing)} (add a row: what it reads and writes)')
    print(f'scripts/README.md names all {len(names)} scripts')

def check(strict=False):
    if strict:
        readme_lists_every_script()
    run(['node', 'tools/validate-adventure.mjs', JSON])
    # no two rooms share a copied left or right third (tools/check-edge-copies.py: exit 1 over 10%)
    run([sys.executable, os.path.join(ROOT, 'tools', 'check-edge-copies.py'), JSON])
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
    print('The cover video row fails until you film it: node tools/cover-video.mjs adventures/as-big-as-it-looks with the dev server running.\n', flush=True)
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', *(['--strict'] if strict else [])])

def prove():
    # exhaustive to the win (85 states); the floor zones are stand moves, so where she stands is part of the search
    run(['node', 'tools/softlock-search.mjs', JSON, '--goal', 'win'])

def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json')])
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json')])
    # a step on a plant frame at every drawn size: the lane (she grows as she nears), the village (big), the valley (tiny)
    for view, extra in (('lane', ['--from', '330,620', '--to', '640,640']), ('village', []), ('valley', [])):
        run(['node', 'tools/playthrough/footsteps.cjs', ID, view, os.path.join(out, 'footsteps', view), '--settle', '16000', *extra])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])

def pack():
    # the package players download (packages/<id>.zip); its options live in pack.json, read on every pack
    run(['node', 'tools/pack-adventure.mjs', SCN])

ORDER = ['art', 'audio', 'adventure', 'check', 'showcase', 'prove', 'play', 'pack']
ALL = ['art', 'audio', 'adventure', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    if 'all' in args:
        args = [a for a in args if a != 'all'] + ALL
    out = args.pop() if len(args) > 1 and args[-2] == 'play' else None
    bad = [a for a in args if a not in ORDER]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: {", ".join(ORDER)}, all)')
    for name in [n for n in ORDER if n in args]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'check': check(strict)
        elif name == 'showcase': showcase(strict)
        elif name == 'play': play(out)
        else: globals()[name]()
    print('\nAll steps passed.')
