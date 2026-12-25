#!/usr/bin/env python3
"""Follow the Water: rebuild, check, prove and play it in one command .

    python3 adventures/follow-the-water/scripts/make.py art              # every picture the ART scripts make, in order
    python3 adventures/follow-the-water/scripts/make.py audio            # recorded takes (voice_takes.json), then make_audio.py, make_steps.py, make_music.py, make_intro_audio.py, make_recorded_sfx.py
    python3 adventures/follow-the-water/scripts/make.py adventure         # adventure.json from scripts/build_adventure.py, and the cover
    python3 adventures/follow-the-water/scripts/make.py check            # the validator (0 errors expected), and the
                                                             # tour when the dev server is up (FTW_NO_TOUR=1 skips it)
    python3 adventures/follow-the-water/scripts/make.py check --strict   # also: scripts/README.md names every script, the
                                                             # committed adventure.json matches the script, and
                                                             # RUNBOOK.md matches scripts/runbook.json
    python3 adventures/follow-the-water/scripts/make.py showcase         # the validator's showcase bar and checklist
    python3 adventures/follow-the-water/scripts/make.py prove            # the soft-lock search to the win, meters held full (about 22 min, exhaustive)
    python3 adventures/follow-the-water/scripts/make.py prove_meters     # the same with the meters on, in two segments (each caps at 6 M)
    python3 adventures/follow-the-water/scripts/make.py runbook          # the owner's runbook from scripts/runbook.json
    python3 adventures/follow-the-water/scripts/make.py play [dir]       # playthrough, tour, audio facts, every line (dev server running)
    python3 adventures/follow-the-water/scripts/make.py pack             # packages/follow-the-water.zip (options in pack.json)
    python3 adventures/follow-the-water/scripts/make.py all              # art, audio, adventure, check, prove, runbook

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
ID = "follow-the-water"

def run(cmd, cwd=ROOT):
    print(f'\n$ {" ".join(cmd)}', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)

# The art scripts, in the order their inputs need (each reads what the ones before it write; scripts/README.md has
# the table): the rooms on their own grid, then the sprites and icons, then the floors traced from their masks.
ART = ['build_rooms.py', 'build_sprites.py', 'build_gully.py', 'build_far_walk.py', 'build_reactions.py', 'build_pose_talk.py', 'build_machete.py', 'build_floors.py']

def art():
    for f in ART:
        run([sys.executable, os.path.join(SCRIPTS, f)], SCN)

def adventure():
    run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])
    run([sys.executable, os.path.join(SCRIPTS, 'build_cover.py')], SCN)        # the cover draws the built room
    run([sys.executable, os.path.join(SCRIPTS, 'build_win_card.py')], SCN)     # the win card: the finale's last shot
    if 'cover' not in json.load(open(JSON, encoding='utf-8'))['metadata']:   # a first cover: put it on the card
        run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])

def audio():
    # recorded takes first (tools/advkit/voice.py: trim, -16 LUFS, audio/voice/voices.json; an installed clip is
    # left alone), then the stand-in sounds, music and murmurs
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'voice.py'), 'scripts/voice_takes.json'], SCN)
    run([sys.executable, os.path.join(SCRIPTS, 'make_audio.py')], SCN)
    run([sys.executable, os.path.join(SCRIPTS, 'make_steps.py')], SCN)       # her footsteps, by floor
    run([sys.executable, os.path.join(SCRIPTS, 'make_music.py')], SCN)       # the recorded cave and finale cues, cut into their loops
    run([sys.executable, os.path.join(SCRIPTS, 'make_intro_audio.py')], SCN)
    run([sys.executable, os.path.join(SCRIPTS, 'make_recorded_sfx.py')], SCN)   # the ElevenLabs takes, mastered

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
    # every icon, pose, painting and speaker still on a stand-in has a runbook step (tools/advkit/runbook.py): exit 1 if not
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), '--coverage', os.path.join(SCRIPTS, 'runbook.json'), JSON, '--strict'])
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
        # RUNBOOK.md against scripts/runbook.json: a declaration edited without `make.py runbook` leaves the owner a
        # stale doc asking for words the game no longer says (Halfmoon round 2): exit 1 on drift
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--check',
             'RUNBOOK.md'], SCN)
    tour()


def dev_server_up(url='http://localhost:5173/'):
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def tour():
    # the tour (every stop in scripts/playthrough/tour.json, exit 1 on a page or step error) whenever the dev server is
    # up: round 12 found the tour red after round 11 moved arrivals (a stop that stood her in the croc's zone), and
    # nothing had run it. Skipped without a server (CI) or with FTW_NO_TOUR=1.
    if os.environ.get('FTW_NO_TOUR') or not dev_server_up():
        print('\nTour skipped (no dev server on :5173, or FTW_NO_TOUR set): run `make.py check` with `npm run dev` up.')
        return
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(ROOT, 'playthrough-out', ID, 'tour'),
         os.path.join(SCRIPTS, 'playthrough', 'tour.json')])

def showcase(strict=False):
    # the showcase bar as warnings and the Showcase Recipe checklist (pass, fail, by eye); the cover video is filmed
    # last, with the dev server running (node tools/cover-video.mjs adventures/<id>). With --strict a warning (a
    # checklist FAIL among them) fails the step.
    print('The cover video row fails until you film it: node tools/cover-video.mjs adventures/follow-the-water with the dev server running.\n', flush=True)
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', *(['--strict'] if strict else [])])

def prove():
    # a win that types a keypad code proves nothing about its clue: the search prints a note; prove the clue's flag too
    # exhaustive to the win, meters on (Water and Energy are part of the state); 4 GB heap (shared machine). The cap
    # went from 3 M to 6 M on Dec 18 2026 for the five side views: the room is in the state, and with the Water meter
    # every side trip is new states (1.38 M -> 4.45 M, 16 min, peak 2.06 GB)
    # Dec 19 2026: Water went to twenty drops and the whole game passed 6 M states with no win yet, so the proof runs
    # in two segments at the one milestone (setting.dev_skip 0, safe water: after it the meter stops counting); both
    # still cap at 6 M, and more milestones don't help (from safe water a goal two moves away caps at 2 M: the space is
    # free roaming over 15 views times the meters, whatever the goal; panel round 10, Dec 20 2026).
    # So the exhaustive proof holds the meters full (--ignore-meters: since Dec 20 2026 they keep their starting values,
    # so the too-tired gates pass): 2.81 M states, 0 soft-locked, a win, about 22 min. Sound here because running low
    # only ever ends in a collapse she gets up from or a warned death, and food lies on eleven of the fifteen screens.
    # Dec 22 2026 (round 17): the whole-game search reached 5,991,697 states against its 6 M cap (87 min, peak 3.21 GB)
    # and round 17 added a second ocote stump and a food on the trail, so it runs in two segments at the one
    # milestone (setting.dev_skip 0, safe water), one after the other on the same 3 GB heap, the same cap each:
    # named, not raised.
    run(['node', '--max-old-space-size=3000', 'tools/softlock-search.mjs', JSON, '--ignore-meters', '--milestones',
         '--order', 'start,0', '--goal', 'win', '--max', '6000000'])


def prove_meters():
    # the meters-on search in its two segments (a lower bound: each caps at 6 M states; 0 soft-locked counted so far)
    run(['node', '--max-old-space-size=3000', 'tools/softlock-search.mjs', JSON, '--milestones', '--order', 'start,0',
         '--goal', 'win', '--max', '6000000', '--jobs', '2'])

def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    run(['node', os.path.join(pt, 'intro.cjs'), os.path.join(out, 'intro')])
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json')])
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json')])
    run(['node', 'tools/playthrough/footsteps.cjs', ID, 'crash', os.path.join(out, 'footsteps')])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])

def runbook():
    # every open owner ask in scripts/runbook.json: masks and true-size references made fresh unvoiced lines in one batch; RUNBOOK.md (commit it) and a
    # self-contained HTML page + dashboard cards in playthrough-out/
    out = os.path.join(ROOT, 'playthrough-out', ID)
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--md', 'RUNBOOK.md',
         '--html', os.path.join(out, 'runbook.html'), '--cards', os.path.join(out, 'runbook_cards.json')], SCN)

def pack():
    # the package players download (packages/<id>.zip); its options live in pack.json, read on every pack
    run(['node', 'tools/pack-adventure.mjs', SCN])

ORDER = ['art', 'audio', 'adventure', 'check', 'showcase', 'prove', 'runbook', 'play', 'pack']
ALL = ['art', 'audio', 'adventure', 'check', 'prove', 'runbook']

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
