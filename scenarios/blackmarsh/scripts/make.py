#!/usr/bin/env python3
"""Rebuild Blackmarsh from its raw pictures and sounds, check it, and prove it can be finished: one command.

    python3 scenarios/blackmarsh/scripts/make.py all        # art, audio, scenario, check, prove (prove takes about 2.5 hours, 6 GB a segment, two at a time)
    python3 scenarios/blackmarsh/scripts/make.py art        # backgrounds, state sprites, Gus, people, props and icons
    python3 scenarios/blackmarsh/scripts/make.py audio      # room beds, effects and music
    python3 scenarios/blackmarsh/scripts/make.py scenario   # scenario.json from scripts/build_scenario.py
    python3 scenarios/blackmarsh/scripts/make.py check      # validator, showcase bar, pixel art (warning), puzzle graph, walkthrough
    python3 scenarios/blackmarsh/scripts/make.py check --strict   # validator and showcase bar, then rebuild scenario.json, puzzle-graph.md
                                                                 # and walkthrough.md in a temp dir: exit 1 if they drifted, or on
                                                                 # any validator warning not in ACCEPTED_WARNINGS
    python3 scenarios/blackmarsh/scripts/make.py prove      # the soft-lock proof, every dev_skip milestone in one run
    python3 scenarios/blackmarsh/scripts/make.py pack       # packages/blackmarsh.zip (validator-gated; voices mono 48 kbps,
                                                           # music 128 kbps; fails over PACK_BUDGET_MB; 24.3 MB)
    python3 scenarios/blackmarsh/scripts/make.py play [dir] # playthrough + tour + audio facts (dev server must be running)
    python3 scenarios/blackmarsh/scripts/make.py runbook    # the owner's runbooks (scripts/runbooks/*.json → .md): their
                                                           # true-size references remade, finished steps dropped

Steps run in this order whatever order you name them in. Run from anywhere; paths are resolved from this file.
Dependencies: scenarios/blackmarsh/requirements.txt, ffmpeg, Node 20+, and Playwright for `play` (see scripts/README.md).
"""
import difflib, os, re, subprocess, sys, tempfile, time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
ROOT = os.path.dirname(os.path.dirname(SCN))
REL = os.path.relpath(SCN, ROOT)                       # scenarios/blackmarsh
JSON = f'{REL}/scenario.json'

def run(cmd, cwd):
    t = time.time()
    print(f'\n$ {" ".join(cmd)}   (in {os.path.relpath(cwd, ROOT) or "."})', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    print(f'  done in {time.time() - t:.0f} s', flush=True)

def art():
    # order matters: state sprites read the rebuilt backgrounds; props composite onto the state sprites
    for script in ('build_backgrounds.py', 'build_floors.py', 'build_state_sprites.py', 'build_gus.py', 'build_lie_bunk.py', 'build_bunk_sit.py', 'build_bed_poses.py', 'build_people.py', 'build_props.py', 'build_marsh.py', 'build_sunbar.py', 'build_idle_life.py', 'build_cover.py'):
        run([sys.executable, f'scripts/{script}'], SCN)

def audio():
    run([sys.executable, 'scripts/make_audio.py'], SCN)
    run([sys.executable, 'scripts/make_win_applause.py', 'jingle_win.mp3'], SCN)

def scenario():
    run([sys.executable, f'{REL}/scripts/build_scenario.py', JSON], ROOT)

# Validator warnings that are known and accepted, each with its reason: `check --strict` fails on any other warning
# (the panel's round 10: a reworded line silently lost its recorded voice while the check said "All steps passed").
# A regex on the warning's line, and why it stands. Remove an entry the day its reason goes.
ACCEPTED_WARNINGS = [
    (r'^warning  portraits: Tank speaks', "owner ask: Tank's portrait (and his voice: not cast yet)"),
    (r'^warning  choice voice: \d+ dialogue choice\(s\)', 'owner ask: Gus saying "Not yet." aloud (no take of it exists; CH(say=) wires one)'),
    (r'^warning  showcase: \d+ payoff line\(s\) unvoiced', "owner ask: the next voice batch (new and reworded lines, the deaths' narration)"),
    (r'^warning  showcase checklist: 1 item\(s\) fail: A hover loop for the card$', 'agent: film metadata.cover_video with tools/cover-video.mjs when a dev server is free'),
]

def validate(args):
    """Run the validator, print what it says, and return its warning lines (it fails the step on an error)."""
    t = time.time()
    cmd = ['node', 'tools/validate-scenario.mjs', JSON, *args]
    print(f'\n$ {" ".join(cmd)}', flush=True)
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
    if r.returncode:
        raise subprocess.CalledProcessError(r.returncode, cmd)
    print(f'  done in {time.time() - t:.0f} s', flush=True)
    return [l for l in r.stdout.splitlines() if l.startswith('warning ')]

def unaccepted(warnings):
    """The warnings no ACCEPTED_WARNINGS entry covers (each printed once)."""
    out = []
    for w in dict.fromkeys(warnings):
        if not any(re.search(rx, w) for rx, _ in ACCEPTED_WARNINGS):
            out.append(w)
    print(f'\n  validator warnings: {len(set(warnings))}, accepted {len(set(warnings)) - len(out)}, new {len(out)}')
    for rx, why in ACCEPTED_WARNINGS:
        if any(re.search(rx, w) for w in warnings):
            print(f'    accepted: {why}')
    return out

def showcase_bar():
    """The showcase bar (agent guide → Validate and Prove Solvable), as The Harvest's make.py check runs it: its errors
    fail the check; its warnings are the gaps still to close, listed. --no-media leaves out the two media passes it
    would otherwise run as errors: the pixel-art crispness pass fails on the empty marsh (backgrounds/ending_marsh),
    still painted on its own coarser grid, which is a known owner ask (a repaint at the rooms' pixel size, CLAUDE.md →
    Blackmarsh → Open work), so it runs below on its own as a warning; and the loudness pass needs every clip measured,
    which the check of the scenario's logic shouldn't wait on (`python3 tools/advkit/audio.py --check` runs it)."""
    print('\n--- showcase bar (errors fail; warnings are gaps to close) ---', flush=True)
    warnings = validate(['--showcase', '--no-media'])
    print('\n--- pixel art (a warning only until the owner repaints ending_marsh at the rooms\' pixel size) ---', flush=True)
    r = subprocess.run([sys.executable, 'tools/check-pixel-art.py', JSON], cwd=ROOT)
    if r.returncode:
        print('  warning: check-pixel-art.py failed (above); the known case is backgrounds/ending_marsh, an owner ask', flush=True)
    return warnings

def check():
    run(['node', 'tools/validate-scenario.mjs', JSON], ROOT)
    run(['node', 'tools/playthrough/route-check.mjs', JSON], ROOT)   # route.json still wins, headless
    showcase_bar()
    run([sys.executable, 'scripts/build_floors.py', '--check'], SCN)   # the floors still match the painted masks
    run(['node', 'tools/puzzle-graph.mjs', JSON, '--out', f'{REL}/puzzle-graph.md'], ROOT)
    log = os.environ.get('PLAY_LOG')                  # a play.cjs log.md: the walkthrough quotes each step's line
    if log:
        run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py', log], ROOT)
    else:
        print('  (walkthrough.md left as it is: set PLAY_LOG=<play log.md>, or run `make.py play`, to regenerate it)')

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
    """design.md's own numbers (items, deaths, points) against scenario.json: the package's design doc is what a builder
    reads first, so it must not describe an older game. Returns the drift lines (empty when they agree)."""
    import json
    scn = json.load(open(os.path.join(SCN, 'scenario.json'), encoding='utf-8'))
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
            out.append(f'design.md says {said.group(1) if said else "nothing"} {what}; scenario.json has {n}')
    print('  design.md counts: ' + ('match scenario.json' if not out else '; '.join(out)))
    return out

def check_strict():
    """The validator, then the generated files rebuilt into a temp dir and compared with the committed ones.
    Writes nothing in the repo; exits 1 on drift (rebuild with `make.py scenario check`, or `make.py play` for the
    walkthrough's quotes), or on a validator warning not in ACCEPTED_WARNINGS."""
    warnings = validate([])
    warnings += showcase_bar()
    run([sys.executable, 'scripts/build_floors.py', '--check'], SCN)
    read = lambda f: open(f, encoding='utf-8').read() if os.path.exists(f) else ''
    drift = []
    with tempfile.TemporaryDirectory() as tmp:
        tjson = os.path.join(tmp, 'scenario.json')
        run([sys.executable, f'{REL}/scripts/build_scenario.py', tjson], ROOT)
        if _differs('scenario.json', read(os.path.join(SCN, 'scenario.json')), read(tjson)):
            drift.append('scenario.json (edit build_scenario.py, then `make.py scenario`)')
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
    drift += [f'a validator warning not in make.py ACCEPTED_WARNINGS (fix it, or accept it there with a reason): {w}'
              for w in unaccepted(warnings)]
    if drift:
        print('\nDrift: the committed files are not what the scripts make:\n  ' + '\n  '.join(drift))
        sys.exit(1)
    print('\nNo drift: scenario.json, puzzle-graph.md and walkthrough.md match their scripts.')

# The whole game is too big for one search, so it is proven in milestones from the setting.dev_skip shortcuts.
def prove():
    # every setting.dev_skip segment in one run (softlock-search --milestones): one shortcut to the state of the next,
    # the last to the win; one table, exit 1 on a soft-lock or an unreachable goal
    # in play order (the start → met Preacher → kite read → plan sent → shower-day night → drop day → the win), two
    # segments at a time; every segment is exhaustive (Dec 5 2026: the first three 5.67, 5.68 and 5.75 M states, about an
    # hour each, peak 4.0-4.35 GB; then 2.53 M, 131 k, 56 k), so a 6 GB heap each and the 8 M cap only catches a change
    # that blows the search up; about 2.5 hours in all. --cache skips a segment whose logic (not its words, voices or
    # art) is unchanged since it was last proven (scripts/proof-cache.json; commit it with the scenario)
    run(['node', '--max-old-space-size=6000', 'tools/softlock-search.mjs', JSON, '--milestones', '--order', 'start,4,2,1,5,0',
         '--max', '8000000', '--jobs', '2', '--cache', f'{REL}/scripts/proof-cache.json'], ROOT)

# The packed zip measured 24.3 MB (MiB, as pack-scenario prints it) on Dec 8 2026 with voices at mono 48 kbps and the
# music at 128 kbps (29.7 MB with voices at 64 kbps; 41.8 MB with the sounds as recorded): 50 minutes of voice is about
# 17 MB even at 48 kbps, so the 24 MB aim is out of reach without cutting lines. The budget is the measured size + 1,
# so the package can only shrink; lower it when it does.
PACK_BUDGET_MB = 25.3
VOICE_KBPS = 48       # voice clips (audio/voice/) mono at this rate in the package; music and effects as pack-scenario does

def pack():
    # the shareable package: the validator gates it, the dev_skip shortcuts are left out, PNGs are shrunk losslessly
    # and the sounds re-encoded (voices mono VOICE_KBPS, music 128 kbps); over the budget it fails
    run(['node', 'tools/pack-scenario.mjs', REL, '--compact-audio', '--voice-kbps', str(VOICE_KBPS),
         '--budget', str(PACK_BUDGET_MB), '--fail-over-budget'], ROOT)
    size = os.path.getsize(os.path.join(ROOT, 'packages', 'blackmarsh.zip')) / 1048576   # MiB, as pack-scenario counts
    if size > PACK_BUDGET_MB:
        sys.exit(f'packages/blackmarsh.zip is {size:.1f} MB, over the {PACK_BUDGET_MB} MB budget')

def play(out=None):
    # the shared harness in tools/playthrough/ with this scenario's route.json and tour.json
    out = out or os.path.join(ROOT, 'playthrough-out')
    pt = f'{REL}/scripts/playthrough'
    run(['node', 'tools/playthrough/play.cjs', 'blackmarsh', os.path.join(out, 'play'), f'{pt}/route.json'], ROOT)
    run(['node', 'tools/playthrough/tour.cjs', 'blackmarsh', os.path.join(out, 'tour'), f'{pt}/tour.json'], ROOT)
    run([sys.executable, 'tools/playthrough/audio_facts.py', 'blackmarsh', os.path.join(out, 'audio.md')], ROOT)
    run([sys.executable, 'tools/playthrough/script_dump.py', 'blackmarsh', os.path.join(out, 'script.md')], ROOT)
    run([sys.executable, f'{REL}/scripts/playthrough/walkthrough.py', os.path.join(out, 'play', 'log.md')], ROOT)

def runbook():
    for spec in sorted(f for f in os.listdir(os.path.join(SCRIPTS, 'runbooks')) if f.endswith('.json')):
        name = spec[:-5]
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), f'scripts/runbooks/{spec}',
             '--md', f'scripts/runbooks/{name}.md'], SCN)

STEPS = {'art': art, 'audio': audio, 'scenario': scenario, 'check': check, 'prove': prove, 'pack': pack, 'play': play, 'runbook': runbook}
ALL = ['art', 'audio', 'scenario', 'check', 'prove']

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
