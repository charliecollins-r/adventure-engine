#!/usr/bin/env python3
"""The Tinker and the Stolen Tick: rebuild, make its pictures and voices, check, prove, capture and play it in one command.

    python3 scripts/make.py art              # every picture the ART scripts make, in order (stand-ins, the rooms on
                                             # the game grid, floors, idle life)
    python3 scripts/make.py pictures [id]    # the NEXT open picture step in runbook.json (or that one), drawn through
                                             # the Gemini API (tools/advkit/imagegen.py) within caps.json's pictures_usd;
                                             # look at it (and install it) before the next
    python3 scripts/make.py voices           # every voice step with a voice_id: its lines recorded through the
                                             # ElevenLabs API (tools/advkit/voicegen.py) within caps.json's voice_credits
    python3 scripts/make.py audio            # recorded takes installed (voice_takes.json), then make_audio.py's stand-ins
    python3 scripts/make.py adventure        # adventure.json from scripts/build_adventure.py, and the cover
    python3 scripts/make.py check            # the validator (0 errors), runbook coverage, pixel art, edge copies
    python3 scripts/make.py check --strict   # also: scripts/README.md names every script, no drift from the
                                             # generator, RUNBOOK.md matches runbook.json
    python3 scripts/make.py showcase         # the validator's showcase bar and checklist (--strict: warnings fail)
    python3 scripts/make.py prove            # the soft-lock search to the win
    python3 scripts/make.py runbook          # RUNBOOK.md: what is still a stand-in, each step complete
    python3 scripts/make.py play [dir]       # with the dev server running: play.cjs --mouse, the tour, the opening,
                                             # items-cover, footsteps, audio facts, every line, the walkthrough
    python3 scripts/make.py capture <N>      # a review round's material in playthrough-out/<id>/round-N/ (the agent
                                             # guide's Dark Factory → The loop → Capture); --base http://localhost:<port>
    python3 scripts/make.py pack             # packages/<id>.zip (options in pack.json)
    python3 scripts/make.py all              # art, audio, adventure, check, prove, runbook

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
ROOT = _engine_root()   # the Adventure Engine checkout
JSON = os.path.join(SCN, 'adventure.json')
ID = os.path.basename(SCN)
BASE = os.environ.get('ADVENTURE_BASE', 'http://localhost:5173')

def run(cmd, cwd=ROOT, check=True):
    print(f'\n$ {" ".join(cmd)}', flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check).returncode

# The art scripts, in the order their inputs need (each reads what the ones before it write; scripts/README.md has
# the table). Add yours here as you write them: keying the hero's sheets, the icons, merging edits.
ART = ['build_standins.py', 'build_rooms.py', 'build_floors.py', 'build_idle_life.py']

def caps():
    """The spending caps from the approved concept doc (scripts/caps.json). Until they are set, nothing is spent."""
    c = json.load(open(os.path.join(SCRIPTS, 'caps.json'), encoding='utf-8'))
    return c

def art():
    for f in ART:
        run([sys.executable, os.path.join(SCRIPTS, f)], SCN)

def pictures(names=()):
    # One picture per run unless ids are named: look at each (at 200%, on its grid) before the next (the agent guide,
    # Budget guidance). The prompts are runbook.json's steps; their {{SLOTS}} are filled from the approved concept.
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from advkit import runbook as rb, imagegen
    cap = caps().get('pictures_usd')
    if not cap:
        sys.exit('caps.json has no pictures_usd: set it to the approved concept doc\'s picture cap first')
    run([sys.executable, os.path.join(SCRIPTS, 'build_standins.py')], SCN)    # backgrounds/raw/anchor.png, hero_model.png
    spec = rb.load(os.path.join(SCRIPTS, 'runbook.json'))
    slots = json.load(open(os.path.join(SCRIPTS, 'prompts', 'slots.json'), encoding='utf-8'))
    todo = [s for s in rb.open_steps(spec) if s.get('kind', 'picture') == 'picture' and (not names or s['id'] in names)]
    for st in todo:
        need = st.get('needs')
        if need and not os.path.exists(os.path.join(SCN, need)):
            print(f'{st["id"]}: waits for {need}')
            continue
        prompt = rb.step_prompt(spec, st)
        for k, v in slots.items():
            if not k.startswith('_') and v:
                prompt = prompt.replace('{{' + k + '}}', v)
        if '{{' in prompt:
            sys.exit(f'{st["id"]}: fill scripts/prompts/slots.json from the approved concept first (left: '
                     f'{", ".join(sorted(set(re.findall(r"{{([^}]+)}}", prompt))))})')
        rb.make_assets(spec, [st])
        refs = [os.path.join(SCN, a['path']) for a in st.get('attach', []) if a.get('role') != 'now']
        print(f'\n{st["id"]}: {st["title"]} ({len(refs)} reference(s)) -> {st["done_when"]}', flush=True)
        imagegen.generate(prompt, os.path.join(SCN, st['done_when']), refs=refs, aspect=st.get('aspect', '16:9'),
                          model=st.get('model'), budget=cap)
        print(f'spent: ${imagegen.spent(SCN)[0]:.2f} of ${cap:.2f}. Look at it now; then: {st["result"]}')
        if not names:
            break

def voices():
    # Each voice step with a voice_id (the casting's pick; the narrator's is David's) becomes takes in
    # voice_takes.json, recorded through the API within caps.json's voice_credits, then installed by `audio`.
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from advkit import runbook as rb, voicegen
    cap = caps().get('voice_credits')
    if not cap:
        sys.exit('caps.json has no voice_credits: set it to the approved concept doc\'s voice cap first')
    spec = rb.load(os.path.join(SCRIPTS, 'runbook.json'))
    tf = os.path.join(SCRIPTS, 'voice_takes.json')
    takes = json.load(open(tf, encoding='utf-8'))
    have = {t['clip'] for t in takes['takes']}
    for st in rb.open_steps(spec):
        if st.get('kind') not in ('voice', 'unvoiced'):
            continue
        if not st.get('voice_id'):
            print(f'{st["id"]}: no voice_id yet (cast it: the concept doc\'s candidates, then a casting page)')
            continue
        batch = st.get('batch') or st['id']
        for l in rb.voice_lines(spec, st):
            if l['clip'] in have:
                continue
            takes['takes'].append({'take': f'audio/voice/source/{batch}/{l["clip"]}.mp3', 'clip': l['clip'],
                                   'text': l['text'], **({'tag': f'[{l["cue"]}]'} if l.get('cue') else {}),
                                   'voice_id': st['voice_id']})
            have.add(l['clip'])
    with open(tf, 'w', encoding='utf-8') as f:
        json.dump(takes, f, indent=2, ensure_ascii=False)
        f.write('\n')
    voicegen.record(tf, budget=cap)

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
    run([sys.executable, 'tools/check-pixel-art.py', JSON])
    # every icon, pose, painting and speaker still on a stand-in has a runbook step (tools/advkit/runbook.py): exit 1 if not
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), '--coverage', os.path.join(SCRIPTS, 'runbook.json'), JSON, '--strict'])
    if any(os.path.exists(os.path.join(SCN, 'backgrounds', f'{v}.webp')) for v in ('hall', 'garden', 'gate')):
        run([sys.executable, 'tools/check-edge-copies.py', JSON])     # the rooms' edges are their own, not the anchor's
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
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--check',
             'RUNBOOK.md'], SCN)

def showcase(strict=False):
    # the showcase bar as warnings and the Showcase Recipe checklist (pass, fail, by eye); the cover video is filmed
    # last, with the dev server running (node tools/cover-video.mjs adventures/<id>). With --strict a warning (a
    # checklist FAIL among them) fails the step.
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', *(['--strict'] if strict else [])])

def prove():
    # a win that types a keypad code proves nothing about its clue: the search prints a note; prove the clue's flag too
    run(['node', 'tools/softlock-search.mjs', JSON, '--goal', 'win'])

def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    base = ['--base', BASE]
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json'), '--mouse', *base])
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json'), *base])
    run(['node', 'tools/playthrough/intro.cjs', ID, os.path.join(out, 'intro'), *base])
    run(['node', 'tools/playthrough/items-cover.cjs', ID, os.path.join(out, 'items-cover'), *base])
    run(['node', 'tools/playthrough/footsteps.cjs', ID, 'room', os.path.join(out, 'footsteps'), *base])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])

def capture(n):
    # a review round's material, exactly the loop's capture list, in one folder the reviewers read (never the fixer's
    # notes or the commit messages): run with the dev server up and nothing else in its browser
    out = os.path.join(ROOT, 'playthrough-out', ID, f'round-{n}')
    os.makedirs(out, exist_ok=True)
    play(out)
    with open(os.path.join(out, 'validator.txt'), 'w', encoding='utf-8') as f:
        subprocess.run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase'], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    with open(os.path.join(out, 'voice.txt'), 'w', encoding='utf-8') as f:
        subprocess.run([sys.executable, 'tools/advkit/voice.py', '--report', JSON], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    with open(os.path.join(out, 'route-check.txt'), 'w', encoding='utf-8') as f:
        subprocess.run(['node', 'tools/playthrough/route-check.mjs', JSON, os.path.join(SCRIPTS, 'playthrough', 'route.json')],
                       cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    prev = os.path.join(ROOT, 'playthrough-out', ID, f'round-{int(n) - 1}', 'reviews')
    if os.path.isdir(prev):
        shutil.copytree(prev, os.path.join(out, 'previous-reviews'), dirs_exist_ok=True)
    print(f'\nround {n} material: {out} (reviewers write their JSON to {out}/reviews/)')

def runbook():
    # what is still a stand-in: masks and true-size references made fresh, unvoiced lines in one batch; RUNBOOK.md
    # (commit it) and a self-contained HTML page in playthrough-out/
    run([sys.executable, os.path.join(SCRIPTS, 'build_standins.py')], SCN)
    out = os.path.join(ROOT, 'playthrough-out', ID)
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--md', 'RUNBOOK.md',
         '--html', os.path.join(out, 'runbook.html'), '--cards', os.path.join(out, 'runbook_cards.json')], SCN)

def pack():
    # the package players download (packages/<id>.zip; a Steam Workshop item: tools/publish-workshop.mjs --dry-run)
    run(['node', 'tools/pack-adventure.mjs', SCN])

ORDER = ['art', 'pictures', 'voices', 'audio', 'adventure', 'check', 'showcase', 'prove', 'runbook', 'play', 'capture', 'pack']
ALL = ['art', 'audio', 'adventure', 'check', 'prove', 'runbook']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    if '--base' in args:
        i = args.index('--base')
        BASE = args[i + 1]
        del args[i:i + 2]
    if 'all' in args:
        args = [a for a in args if a != 'all'] + ALL
    extra = {}
    for step in ('play', 'capture', 'pictures'):
        if step in args:
            i = args.index(step)
            rest = [a for a in args[i + 1:] if a not in ORDER]
            extra[step] = rest
            args = args[:i + 1] + [a for a in args[i + 1:] if a in ORDER]
    bad = [a for a in args if a not in ORDER]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: {", ".join(ORDER)}, all)')
    for name in [n for n in ORDER if n in args]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'check': check(strict)
        elif name == 'showcase': showcase(strict)
        elif name == 'play': play((extra['play'] or [None])[0])
        elif name == 'capture':
            if not extra['capture']:
                sys.exit('capture needs a round number: make.py capture 1')
            capture(extra['capture'][0])
        elif name == 'pictures': pictures(extra['pictures'])
        else: globals()[name]()
    print('\nAll steps passed.')
