#!/usr/bin/env python3
"""Rebuild Blackmarsh from its raw pictures and sounds, check it, and prove it can be finished: one command.

    python3 adventures/blackmarsh/scripts/make.py all        # art, audio, adventure, check, prove (prove takes hours: two queues, 11 GB + 3.5 GB; see prove())
    python3 adventures/blackmarsh/scripts/make.py art        # backgrounds, state sprites, Gus, people, props and icons
    python3 adventures/blackmarsh/scripts/make.py audio      # room beds, effects and music
    python3 adventures/blackmarsh/scripts/make.py adventure   # adventure.json from scripts/build_adventure.py
    python3 adventures/blackmarsh/scripts/make.py check      # validator, showcase bar, pixel art (warning), puzzle graph, walkthrough,
                                                           # and the proof's status (proven or stale per segment, no search);
                                                           # with a dev server up (DEV_BASE, default :5173), one impatient
                                                           # click during the opening (play.cjs --early-click toilet, ~1 min)
    python3 adventures/blackmarsh/scripts/make.py check --strict   # validator and showcase bar with --strict (exit 1 on a warning not
                                                                 # accepted by class and count in metadata.lint.accept, a count that rose, or a
                                                                 # stale entry), then rebuild adventure.json, puzzle-graph.md and
                                                                 # walkthrough.md in a temp dir: exit 1 if they drifted; a stale
                                                                 # proof segment is a warning
    python3 adventures/blackmarsh/scripts/make.py prove      # the soft-lock proof, every dev_skip milestone in one run
    python3 adventures/blackmarsh/scripts/make.py pack       # packages/blackmarsh.zip (validator-gated; voices mono 48 kbps,
                                                           # music 128 kbps; fails over PACK_BUDGET_MB)
    python3 adventures/blackmarsh/scripts/make.py play [dir] # playthrough + tour + audio facts (dev server must be running)
    python3 adventures/blackmarsh/scripts/make.py cover      # the card's hover loop, covers/cover_live.webm and .mp4 (tools/cover-video.mjs;
                                                           # dev server must be running)
    python3 adventures/blackmarsh/scripts/make.py runbook    # the owner's runbooks (scripts/runbooks/*.json → .md): their
                                                           # true-size references remade, finished steps dropped

Steps run in this order whatever order you name them in. Run from anywhere; paths are resolved from this file.
Dependencies: adventures/blackmarsh/requirements.txt, ffmpeg, Node 20+, and Playwright for `play` and `cover` (see scripts/README.md).
"""
import difflib, os, re, subprocess, sys, tempfile, time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
ROOT = os.path.dirname(os.path.dirname(SCN))
REL = os.path.relpath(SCN, ROOT)                       # adventures/blackmarsh
JSON = f'{REL}/adventure.json'

def run(cmd, cwd):
    t = time.time()
    print(f'\n$ {" ".join(cmd)}   (in {os.path.relpath(cwd, ROOT) or "."})', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    print(f'  done in {time.time() - t:.0f} s', flush=True)

def art():
    # order matters: state sprites read the rebuilt backgrounds; props composite onto the state sprites
    for script in ('build_backgrounds.py', 'build_floors.py', 'build_state_sprites.py', 'build_gus.py', 'build_bed_poses.py', 'build_people.py', 'build_props.py', 'build_caught.py', 'build_take.py', 'build_floor.py', 'build_deeds.py', 'build_back_patch.py', 'build_reactions.py', 'build_work.py', 'build_hands.py', 'build_mouths.py', 'build_gus_talk.py', 'build_marsh.py', 'build_sunbar.py', 'build_idle_life.py', 'build_intro.py', 'build_cover.py'):
        run([sys.executable, f'scripts/{script}'], SCN)

def audio():
    run([sys.executable, 'scripts/make_audio.py'], SCN)

def adventure():
    run([sys.executable, f'{REL}/scripts/build_adventure.py', JSON], ROOT)

# Validator warnings that are known and accepted, by class and count, each with its reason, live in the generator:
# metadata.lint.accept (scripts/parts/sound.py; tools/lint/accept.mjs says how a warning gets its class). `check --strict`
# runs the validator with --strict, which fails on a warning of any other class, on a class whose count rose, and on a
# stale entry (no warning of that class any more: remove it). A count that fell is a note: lower it.

def validate(args, strict=False):
    """Run the validator with the accepted list and print what it says. It fails the step on an error; with `strict`,
    its --strict problems (an unaccepted warning, a count that rose, a stale entry) are returned instead."""
    t = time.time()
    cmd = ['node', 'tools/validate-adventure.mjs', JSON, *args, *(['--strict'] if strict else [])]
    print(f'\n$ node tools/validate-adventure.mjs {JSON} {" ".join(args)}{" --strict" if strict else ""}', flush=True)
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
    problems = [l[8:].strip() for l in r.stdout.splitlines() if l.startswith('STRICT  ')]
    if r.returncode and not (strict and problems and re.search(r'^0 error\(s\)', r.stdout, re.M)):
        raise subprocess.CalledProcessError(r.returncode, cmd)
    print(f'  done in {time.time() - t:.0f} s', flush=True)
    return problems

def showcase_bar(strict=False):
    """The showcase bar (agent guide → Validate and Prove Solvable), as The Harvest's make.py check runs it: its errors
    fail the check; its warnings are the gaps still to close, listed. --no-media leaves out the loudness pass, which needs
    every clip measured and which the check of the adventure's logic shouldn't wait on (`python3 tools/advkit/audio.py
    --check` runs it); the pixel-art crispness pass runs below on its own, as an error (every picture is on the rooms'
    480x270 grid since the marsh ending was redrawn, Dec 19 2026)."""
    print('\n--- showcase bar (errors fail; warnings are gaps to close) ---', flush=True)
    problems = validate(['--showcase', '--no-media'], strict)
    print('\n--- pixel art ---', flush=True)
    r = subprocess.run([sys.executable, 'tools/check-pixel-art.py', JSON], cwd=ROOT)
    if r.returncode:
        if not strict:
            raise SystemExit('check-pixel-art.py failed (above): a picture off the rooms\' 480x270 grid')
        problems.append('check-pixel-art.py failed (above): a picture off the rooms\' 480x270 grid')
    return problems

def check():
    run(['node', 'tools/validate-adventure.mjs', JSON], ROOT)
    run(['node', 'tools/playthrough/route-check.mjs', JSON], ROOT)   # route.json still wins, headless
    run([sys.executable, f'{REL}/scripts/playthrough/chow_paths.py'], ROOT)   # every way through the first chow's day gets there
    showcase_bar()
    run([sys.executable, 'scripts/build_floors.py', '--check'], SCN)   # the floors still match the painted masks
    run(['node', 'tools/puzzle-graph.mjs', JSON, '--out', f'{REL}/puzzle-graph.md'], ROOT)
    proof_status()
    early_click()
    log = os.environ.get('PLAY_LOG')                  # a play.cjs log.md: the walkthrough quotes each step's line
    if log:
        run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py', log], ROOT)
    else:
        print('  (walkthrough.md left as it is: set PLAY_LOG=<play log.md>, or run `make.py play`, to regenerate it)')

def early_click():
    """A click on the toilet during the opening's locked moment is held and played after it (the independent panel's
    round 27: the check failed on the opening's own walk off the bunk, which it now tells from the click's). Needs a
    dev server (DEV_BASE, default http://localhost:5173) and Playwright; skipped, saying so, without one."""
    import urllib.request
    base = os.environ.get('DEV_BASE', 'http://localhost:5173')
    try:
        urllib.request.urlopen(base, timeout=3)
    except OSError:
        print(f'  (early click skipped: no dev server at {base}; set DEV_BASE or start `npm run dev`)')
        return
    out = os.path.join(tempfile.gettempdir(), 'blackmarsh-early-click')
    run(['node', 'tools/playthrough/play.cjs', 'blackmarsh', out, '--base', base, '--early-click', 'toilet'], ROOT)


def _differs(name, committed, rebuilt, show=12):
    """A short report of how a committed file differs from its rebuild; True if it does."""
    if committed == rebuilt:
        print(f'  {name}: up to date')
        return False
    diff = list(difflib.unified_diff(committed.splitlines(), rebuilt.splitlines(), f'{name} (committed)', f'{name} (rebuilt)', n=0, lineterm=''))
    changed = sum(1 for l in diff if l[:1] in '+-' and not l.startswith(('+++', '---')))
    print(f'  {name}: DRIFT, {changed} lines differ')
    for l in diff[2:2 + show]:
        print('    ' + l[:150])
    if len(diff) > 2 + show:
        print(f'    ... ({len(diff) - 2 - show} more diff lines)')
    return True

def _strip_quotes(text):
    """walkthrough.md without the play log's quotes: a step line may end in ` *what the game said*`."""
    out = []
    for l in text.splitlines():
        m = re.fullmatch(r'(- Say: \*".*?"\*)( \*.*\*)?', l) or re.fullmatch(r'(- .*?\*\*.*?(?:\.|\*\*))( \*.*\*)', l)
        out.append(m.group(1) if m else l)
    return '\n'.join(out) + '\n'

def _design_counts():
    """design.md's own numbers (items, deaths, points) against adventure.json: the package's design doc is what a builder
    reads first, so it must not describe an older game. Returns the drift lines (empty when they agree)."""
    import json
    scn = json.load(open(os.path.join(SCN, 'adventure.json'), encoding='utf-8'))
    text = json.dumps(scn)
    deaths = {t for t in re.findall(r'"type": "game_over"[^{}]*?"title": "([^"]+)"', text)}
    deaths |= {t for t in re.findall(r'"title": "([^"]+)"[^{}]*?"type": "game_over"', text)}
    wins = {t for t in re.findall(r'"title": "([^"]+)"[^{}]*?"won": true', text)} | {t for t in re.findall(r'"won": true[^{}]*?"title": "([^"]+)"', text)}
    facts = {'items': len(scn['items']), 'deaths': len(deaths - wins - {'Free'}), 'points': scn['setting'].get('max_score')}
    design = open(os.path.join(SCN, 'design.md'), encoding='utf-8').read()
    out = []
    for what, n in facts.items():
        said = re.search(rf'^(\d+) {what}\b', design, re.M)
        said = said or re.search(rf'\b(\d+) {what}\b', design)
        if not said or int(said.group(1)) != n:
            out.append(f'design.md says {said.group(1) if said else "nothing"} {what}; adventure.json has {n}')
    print('  design.md counts: ' + ('match adventure.json' if not out else '; '.join(out)))
    return out

def check_strict():
    """The validator, then the generated files rebuilt into a temp dir and compared with the committed ones.
    Writes nothing in the repo; exits 1 on drift (rebuild with `make.py adventure check`, or `make.py play` for the
    walkthrough's quotes), or on a validator --strict problem (a warning not in metadata.lint.accept, a count that rose, a stale
    entry). A stale proof segment is a warning only (the proof takes hours; `make.py prove` refreshes it)."""
    problems = validate([], strict=True)
    problems += showcase_bar(strict=True)
    run([sys.executable, 'scripts/build_floors.py', '--check'], SCN)
    read = lambda f: open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    drift = []
    with tempfile.TemporaryDirectory() as tmp:
        tjson = os.path.join(tmp, 'adventure.json')
        run([sys.executable, f'{REL}/scripts/build_adventure.py', tjson], ROOT)
        if _differs('adventure.json', read(os.path.join(SCN, 'adventure.json')), read(tjson)):
            drift.append('adventure.json (edit scripts/parts/, then `make.py adventure`)')
        tgraph = os.path.join(tmp, 'puzzle-graph.md')
        run(['node', 'tools/puzzle-graph.mjs', tjson, '--out', tgraph], ROOT)
        graph = read(tgraph).replace(tjson, JSON)          # the graph's header names the JSON it was made from
        if _differs('puzzle-graph.md', read(os.path.join(SCN, 'puzzle-graph.md')), graph):
            drift.append('puzzle-graph.md (`make.py check`)')
        twalk = os.path.join(tmp, 'walkthrough.md')
        log = os.environ.get('PLAY_LOG')
        run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py'] + ([log] if log else []) + ['--out', twalk], ROOT)
        walk, committed = read(twalk), read(os.path.join(SCN, 'walkthrough.md'))
        if not log:                                       # no play log, no quotes: compare the steps only
            committed = _strip_quotes(committed)
        if _differs('walkthrough.md' + ('' if log else ' (steps only: no PLAY_LOG)'), committed, walk):
            drift.append('walkthrough.md (`make.py play`, or PLAY_LOG=<log.md> make.py check)')
    drift += _design_counts()
    drift += [f'validator --strict (fix it, or accept its class in scripts/parts/sound.py metadata.lint.accept with a reason): {p}' for p in dict.fromkeys(problems)]
    proof_status(strict=True)
    if drift:
        print('\nDrift: the committed files are not what the scripts make:\n  ' + '\n  '.join(drift))
        sys.exit(1)
    print('\nNo drift: adventure.json, puzzle-graph.md and walkthrough.md match their scripts.')

# the milestone proof's segments and cache (prove runs them; check reads their status)
PROOF = ['--milestones', '--order', 'start,4,2,1,5,0', '--cache', f'{REL}/scripts/proof-cache.json']

# The whole game is too big for one search, so it is proven in milestones from the setting.dev_skip shortcuts.
def prove():
    # every setting.dev_skip segment (softlock-search --milestones): one shortcut to the state of the next, the last to the
    # win; exit 1 on a soft-lock or an unreachable goal. In play order: the start → met Preacher → kite read → plan sent →
    # shower-day night → drop day → the win. Two queues side by side, each one segment at a time, so the memory fits a
    # 15 GB machine: the three big early segments (Dec 15 2026, after the forced first chow: over 7.5 M states each, about
    # 0.9 GB per million states) with an 11 GB heap and a 12 M cap, and the three small late ones (2.7 M, 0.2 M, 0.1 M
    # on Dec 11) with 3.5 GB. Run it detached for a long proof (nohup ... &): the segments are hours each. --cache skips
    # a segment whose logic (not its words, voices or art) is unchanged since it was last proven, and records each one
    # the moment it passes (scripts/proof-cache.json; commit it with the adventure)
    tool = ['tools/softlock-search.mjs', JSON, '--milestones', '--cache', f'{REL}/scripts/proof-cache.json']
    big = subprocess.Popen(['node', '--max-old-space-size=11000', *tool, '--order', 'start,4,2', '--goal', 'skip:1',
                            '--max', '12000000'], cwd=ROOT)
    small = subprocess.Popen(['node', '--max-old-space-size=3500', *tool, '--order', '1,5,0', '--max', '4000000'], cwd=ROOT)
    codes = [small.wait(), big.wait()]
    if any(codes):
        sys.exit(f'prove: a proof queue failed (exit {codes[1]} for the start to plan sent, {codes[0]} for plan sent to the win)')

def proof_status(strict=False):
    """One line: which proof segments are still proven (their logic fingerprint matches scripts/proof-cache.json) and
    which are stale (`softlock-search.mjs --cache-status`: no search, a second). Stale is a warning, never a failure:
    the proof takes hours, and `make.py prove` refreshes it."""
    r = subprocess.run(['node', 'tools/softlock-search.mjs', JSON, *PROOF, '--cache-status'], cwd=ROOT, capture_output=True, text=True)
    lines = r.stdout.splitlines()
    status = next((l for l in lines if l.startswith('proof status:')), f'proof status: unknown ({(r.stderr or r.stdout).strip()[:200]})')
    print(f'\n  {status}', flush=True)
    if 'stale' in status or r.returncode:
        for l in lines:
            if 'STALE' in l:
                print('  ' + l.strip())
        if strict:
            print('  warning: a stale proof segment (not a failure; `make.py prove` re-proves only the stale ones)', flush=True)

# The packed zip measured 24.3 MB (MiB, as pack-adventure prints it) on Dec 8 2026 with voices at mono 48 kbps and the
# music at 128 kbps (29.7 MB with voices at 64 kbps; 41.8 MB with the sounds as recorded): 50 minutes of voice is about
# 17 MB even at 48 kbps, so the 24 MB aim is out of reach without cutting lines. The budget is the measured size + 1,
# so the package can only shrink; lower it when it does. Dec 9 2026: 28.1 MB, after the showers, chow hall and dawn
# music (about 2.7 MB at 128 kbps) and the round 11 voice lines (20 clips, about 0.6 MB). Dec 10 2026: 31.8 MB, after
# voice batch 4 (133 clips: Ruiz, Tank, the CO, the death cards and Gus's last silent lines, about 3.7 MB). Dec 22 2026:
# 33.4 MB at 48 kbps after the later batches and Gus's mouths, over the budget; voices at mono 44 kbps measure 29.8 MB.
# Dec 27 2026: 34.5 MB after voice batch 11 (the hints in David's voice); the owner chose a higher budget over a lower bitrate.
PACK_BUDGET_MB = 35.5
VOICE_KBPS = 44       # voice clips (audio/voice/) mono at this rate in the package; music and effects as pack-adventure does

def pack():
    # the shareable package: the validator gates it, the dev_skip shortcuts are left out, PNGs are shrunk losslessly
    # and the sounds re-encoded (voices mono VOICE_KBPS, music 128 kbps); over the budget it fails
    run(['node', 'tools/pack-adventure.mjs', REL, '--compact-audio', '--voice-kbps', str(VOICE_KBPS),
         '--budget', str(PACK_BUDGET_MB), '--fail-over-budget'], ROOT)
    size = os.path.getsize(os.path.join(ROOT, 'packages', 'blackmarsh.zip')) / 1048576   # MiB, as pack-adventure counts
    if size > PACK_BUDGET_MB:
        sys.exit(f'packages/blackmarsh.zip is {size:.1f} MB, over the {PACK_BUDGET_MB} MB budget')

def play(out=None):
    # the shared harness in tools/playthrough/ with this adventure's route.json and tour.json
    out = out or os.path.join(ROOT, 'playthrough-out')
    pt = f'{REL}/scripts/playthrough'
    run(['node', 'tools/playthrough/play.cjs', 'blackmarsh', os.path.join(out, 'play'), f'{pt}/route.json'], ROOT)
    run(['node', 'tools/playthrough/tour.cjs', 'blackmarsh', os.path.join(out, 'tour'), f'{pt}/tour.json'], ROOT)
    run([sys.executable, 'tools/playthrough/audio_facts.py', 'blackmarsh', os.path.join(out, 'audio.md')], ROOT)
    run([sys.executable, 'tools/playthrough/script_dump.py', 'blackmarsh', os.path.join(out, 'script.md')], ROOT)
    run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py', os.path.join(out, 'play', 'log.md')], ROOT)

def cover():
    # the card's hover loop (metadata.cover_video): each panel of covers/cover_collage.webp filmed live in the running
    # game, looped, as covers/cover_live.webm and .mp4 (tools/cover-video.mjs; the dev server must be running, like play)
    # (build_cover.py --spec names the panels and the files; metadata.cover_video in scripts/parts/setting.py lists them)
    run(['node', 'tools/cover-video.mjs', REL], ROOT)

def runbook():
    for spec in sorted(f for f in os.listdir(os.path.join(SCRIPTS, 'runbooks')) if f.endswith('.json')):
        name = spec[:-5]
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), f'scripts/runbooks/{spec}',
             '--md', f'scripts/runbooks/{name}.md'], SCN)

STEPS = {'art': art, 'audio': audio, 'adventure': adventure, 'check': check, 'prove': prove, 'pack': pack, 'play': play, 'cover': cover, 'runbook': runbook}
ALL = ['art', 'audio', 'adventure', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    if strict and args != ['check']:
        sys.exit('--strict goes with check alone: make.py check --strict')
    names = ALL if args == ['all'] else [a for a in args if a in STEPS]
    bad = [a for a in args if a not in STEPS and a != 'all' and not (args[0] == 'play' and a == args[-1] and len(args) == 2)]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: all, {", ".join(STEPS)})')
    for name in [n for n in STEPS if n in names]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'check' and strict:
            check_strict()
        elif name == 'play':
            play(args[1] if len(args) == 2 and args[0] == 'play' else None)
        else:
            STEPS[name]()
    print('\nAll steps passed.')
