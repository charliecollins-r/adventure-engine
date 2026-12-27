#!/usr/bin/env python3
"""The Light at Halfmoon Ledge: rebuild, check, prove and play it in one command (Tilly's make.py, as a starting point).

    python3 adventures/halfmoon-ledge/scripts/make.py art              # every picture the ART scripts make, in order
    python3 adventures/halfmoon-ledge/scripts/make.py audio            # recorded takes (voice_takes.json), then make_audio.py
    python3 adventures/halfmoon-ledge/scripts/make.py adventure         # adventure.json from scripts/build_adventure.py, and the cover
    python3 adventures/halfmoon-ledge/scripts/make.py check            # the validator (0 errors expected), the seam and residue check
    python3 adventures/halfmoon-ledge/scripts/make.py check --strict   # also: scripts/README.md names every script, the
                                                             # committed adventure.json matches the script, RUNBOOK.md
                                                             # matches runbook.json
    python3 adventures/halfmoon-ledge/scripts/make.py showcase         # the validator's showcase bar and checklist
    python3 adventures/halfmoon-ledge/scripts/make.py prove            # the soft-lock search to the win (seconds for one room)
    python3 adventures/halfmoon-ledge/scripts/make.py runbook          # the owner's runbook from scripts/runbook.json
    python3 adventures/halfmoon-ledge/scripts/make.py play [dir]       # playthrough, tour, audio facts, every line (dev server running)
    python3 adventures/halfmoon-ledge/scripts/make.py pack             # packages/halfmoon-ledge.zip (options in pack.json)
    python3 adventures/halfmoon-ledge/scripts/make.py all              # art, audio, adventure, check, prove, runbook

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
ID = "halfmoon-ledge"

def run(cmd, cwd=ROOT):
    print(f'\n$ {" ".join(cmd)}', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)

# The art scripts, in the order their inputs need (each reads what the ones before it write; scripts/README.md has
# the table). Every picture starts as a Gemini raw (scripts/prompts/, the raws and their imagegen-log.jsonl in each
# raw/ folder); these turn the raws into game art on the rooms' 480x270 grid.
ART = ['build_room.py', 'build_sprites.py', 'build_clockwork.py', 'build_rail.py', 'build_pose_talk.py', 'build_reactions.py', 'build_deeds.py', 'clean_hands.py', 'build_idle_life.py', 'build_intro.py', 'build_floors.py']

def art():
    for f in ART:
        run([sys.executable, os.path.join(SCRIPTS, f)], SCN)

def adventure():
    run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])
    run([sys.executable, os.path.join(SCRIPTS, 'build_cover.py')], SCN)        # the cover draws the built room
    if 'cover' not in json.load(open(JSON, encoding='utf-8'))['metadata']:   # a first cover: put it on the card
        run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), JSON])

def audio():
    # recorded takes first (tools/advkit/voice.py: trim, -16 LUFS, audio/voice/voices.json; an installed clip is
    # left alone), then the stand-in sounds, music and murmurs
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'voice.py'), 'scripts/voice_takes.json'], SCN)
    run([sys.executable, os.path.join(SCRIPTS, 'make_audio.py')], SCN)
    # the recorded sounds over their stand-ins (round 21: ElevenLabs sound generation, scripts/recorded_sfx.json)
    run([sys.executable, os.path.join(SCRIPTS, 'make_recorded_sfx.py')], SCN)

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

# The pictures filled in code (a hole where the schooner or the beam was), each with the .npy its art script writes:
# the filled pixels (one layer per hole) and the pixels the check leaves out (the tower, a beam drawn back, her).
SEAMS = [('backgrounds/intro_sea.webp', 'backgrounds/source/intro_holes.npy', [0, 1], [2]),
         ('backgrounds/intro_sea_lit.webp', 'backgrounds/source/intro_holes.npy', [0], [2, 3]),
         ('backgrounds/ending.webp', 'backgrounds/source/ending_holes.npy', [0], [1])]

def seams():
    """advkit.edits.seam_report on every picture filled in code, read back as shipped (one value per game pixel):
    no straight seam on a filled hole's rim, no lighter, darker or smoother box, no scrap left floating inside it
    (residue: the old sprite matched against and copied on). Exit 1 on a finding."""
    import numpy as np
    from advkit import pixgrid as P, edits
    bad = []
    for pic, npy, holes, ignore in SEAMS:
        layers = np.load(os.path.join(SCN, npy))
        img = P.load(os.path.join(SCN, pic))
        k = img.shape[1] // layers.shape[2]                        # drawn back k times with hard pixels
        low = img[k // 2::k, k // 2::k][:layers.shape[1], :layers.shape[2]]
        ign = np.any(layers[ignore], 0)
        for h in holes:
            found = edits.seam_report(low, layers[h], ignore=ign)
            if found:
                bad.append(f'{pic} (hole {h}): {found}')
    if bad:
        sys.exit('A hole filled in code shows a seam, a box or residue (fix the art script, re-run make.py art):\n  '
                 + '\n  '.join(bad))
    print(f'No seams or residue: {len(SEAMS)} pictures filled in code, every hole clean (advkit.edits.seam_report)')

def check(strict=False):
    if strict:
        readme_lists_every_script()
    run(['node', 'tools/validate-adventure.mjs', JSON])
    # no two rooms share a copied left or right third (tools/check-edge-copies.py: exit 1 over 10%)
    run([sys.executable, os.path.join(ROOT, 'tools', 'check-edge-copies.py'), JSON])
    seams()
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
        # RUNBOOK.md against scripts/runbook.json (as Tilly does): exit 1 if the committed runbook has drifted
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--check',
             'RUNBOOK.md'], SCN)

def showcase(strict=False):
    # the showcase bar as warnings and the Showcase Recipe checklist (pass, fail, by eye); the cover video is filmed
    # last, with the dev server running (node tools/cover-video.mjs adventures/<id>). With --strict a warning (a
    # checklist FAIL among them) fails the step.
    print('The cover video row fails until you film it: node tools/cover-video.mjs adventures/halfmoon-ledge with the dev server running.\n', flush=True)
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', *(['--strict'] if strict else [])])

def prove():
    # a win that types a keypad code proves nothing about its clue: the search prints a note; prove the clue's flag too
    run(['node', 'tools/softlock-search.mjs', JSON, '--goal', 'win'])

def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    run(['node', os.path.join(pt, 'intro.cjs'), os.path.join(out, 'intro')])
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json')])
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json')])
    # --settle: wait out the opening cinematic (about 10 s) before walking; the tool skips the lines after it
    run(['node', 'tools/playthrough/footsteps.cjs', ID, 'room', os.path.join(out, 'footsteps'), '--settle', '12000'])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])

def runbook():
    # every open ask in scripts/runbook.json (only the optional rest of Amos's lines): RUNBOOK.md (commit it) and a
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
