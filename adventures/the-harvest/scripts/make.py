#!/usr/bin/env python3
"""Rebuild The Harvest from its scripts, check it, and prove what can be proven: one command.

    python3 adventures/the-harvest/scripts/make.py all          # art, audio, first floor (with the opening), maze, check, prove (not play)
    python3 adventures/the-harvest/scripts/make.py art          # pictures and sprite sheets from the raw Gemini art
    python3 adventures/the-harvest/scripts/make.py audio        # stand-in music and effects (never overwrite real clips)
    python3 adventures/the-harvest/scripts/make.py first_floor  # scripts/first_floor/ (the opening, every first-floor room, the whole-game parts) into adventure.json
    python3 adventures/the-harvest/scripts/make.py maze         # the vent maze and the ending (scripts/maze/, REVAMP.md) into adventure.json
    python3 adventures/the-harvest/scripts/make.py adventure     # first_floor + maze: every step that writes adventure.json
    python3 adventures/the-harvest/scripts/make.py check        # first floor and opening match scripts/first_floor/, every floor against its mask, the validator (Act 1), the showcase bar (fails on its errors)
                                                               # (first floor), voice coverage, and the package under its budget
    python3 adventures/the-harvest/scripts/make.py idempotence  # the adventure steps twice on a COPY: the 2nd run must change nothing
    python3 adventures/the-harvest/scripts/make.py prove        # the soft-lock milestones (each exhaustive; the maze zones)
    python3 adventures/the-harvest/scripts/make.py play         # every browser suite (dev server on :5173)

Steps run in this order whatever order you name them in. Run from anywhere; paths are resolved from this file.

adventure.json is generated in two parts, each patched in place: the first floor, the opening and the whole-game parts
(scripts/first_floor/, opening.py among them, written by build_first_floor.py) and the vent maze with the ending
(scripts/maze/: the Outer Ducts, the Gut, the Purge Core and the Airlock Bay, written by build_maze.py). Each generator holds its lines in
their final words and declares its death sounds and footsteps (advkit.wiring); there are no passes after them. Edit a
line in the generator that writes it, never in adventure.json (scripts/voice_guide.md says how the pilot talks).
`idempotence` proves the order is stable without touching the real file: it copies the whole adventure folder into a
temp dir, runs the adventure steps there twice, and fails if the second run changed any file. It also says how far the
committed adventure.json is from a fresh rebuild (drift: a hand edit a script will undo, or a script not re-run).

Dependencies: Python 3 with Pillow, NumPy and OpenCV, ffmpeg, Node 20+, and Playwright for `play`.
What each script reads and writes: scripts/README.md.
"""
import difflib, glob, hashlib, json, os, shutil, subprocess, sys, tempfile, time

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
ROOT = os.path.dirname(os.path.dirname(SCN))
REL = os.path.relpath(SCN, ROOT)                       # adventures/the-harvest
JSON = f'{REL}/adventure.json'
PY = sys.executable
os.environ.setdefault('ADVKIT_TOOLS', os.path.join(ROOT, 'tools'))   # scripts/first_floor/ builds on tools/advkit, also in a temp copy

def run(cmd, cwd):
    t = time.time()
    print(f'\n$ {" ".join(cmd)}   (in {os.path.relpath(cwd, ROOT) or "."})', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)
    print(f'  done in {time.time() - t:.0f} s', flush=True)

# ---- art: from the raw Gemini pictures (sprites/raw/, intro/sprites/raw/, backgrounds/edit_raw/ ...) ------------
# Order matters inside each group. Pictures are rewritten in place: look at `git status` afterwards.
# Not here, because they need arguments or a hand step: build_player_idle.py <gemini look frame>, build_rope_sheet.py
# (writes sprites/character_rope.png; copy it to sprites/source/ before clean_player_sprites.py), merge_bg_edit.py (one edit at a time), install_voice_takes.py,
# tts_intro_lines.py (ElevenLabs).
ART = [
    # the player: the walk sheet into sprites/source/, then the cleaned sheets, then what is built from them
    'build_walk_v3.py', 'clean_player_sprites.py', 'build_helmet_back.py', 'build_talk_sheet.py', 'build_helmet_anchors.py',
    # the opening: the pilot, the panel, the cutscene poses (first_floor/opening.py reads their sizes and eva_rail_v3.json)
    'build_eva_v3.py', 'build_eva_tune.py', 'build_intro_v2_sprites.py', 'build_intro_sprites.py', 'gut_panel.py',
    # the first floor: the glyph screens merged in, the glyph keys (found on the painting's data plate) before the tag
    # code and the panel that use them; the hub screens,
    # then the cover, then the glow
    'build_glyph_screens.py', 'extract_glyphs.py', 'build_tag_code.py', 'build_breach_panel.py', 'build_vent_open.py', 'build_okafor_eyes.py',
    'build_pod_shard.py',   # the glinting shard on his pod's rim, the first pickup (from the item's own icon)
    'build_hub_screens.py', 'build_hub_cover.py', 'build_hub_override_cap.py', 'build_override_glyph.py', 'draw_line_ends.py',
    'defringe_props.py',   # blue key fringe off four props, the instrument tray's empty frame (reads sprites/source/)
    'build_hunter_drone.py', 'build_curator_sheet.py', 'build_cat_run.py',
    'build_keth_sheet.py', 'build_pilot_poses.py',   # the owner's Keth-Vari sheet and the pilot's leap, fall and hook climb
    'build_idle_life.py',   # the rooms' ceiling lights breathing and stuttering, cut from the paintings above
    # the vents (REVAMP.md): the new paintings, cut-outs and icons, and the map's you-are-here layers
    'build_maze_art.py', 'draw_maze_map.py',
    # the Community card's cover: three paintings side by side
    'build_cover.py',
    # the walking floors: each room's floor mask from its painting, traced into floors.json (the generators read it)
    'build_floor_masks.py',
]

def art():
    for script in ART:
        run([PY, f'scripts/{script}'], SCN)

def audio():
    # stand-ins only where no real clip exists (each script skips files that are there; --force would overwrite)
    for script in ('make_placeholder_assets.py', 'make_intro_placeholders.py', 'make_radio_rock.py', 'make_maze_audio.py',
                   'make_hold_beats.py', 'make_crt_power_on.py', 'make_panel_chirp.py',
                   'make_room_beds.py'):   # the last one rebuilds the first floor's beds and levels from audio/source/
        run([PY, f'scripts/{script}'], SCN)
    run([PY, 'scripts/install_music.py'], SCN)         # the owner's score: seamless loops from audio/music/source/
    run([PY, 'scripts/master_intro_audio.py'], SCN)    # every mastered clip from its untouched source (any order: the
                                                       # opening waits for each voice, it never measures a clip)

# ---- the steps that write adventure.json, as functions of the folder they work in (the real one or a copy) -------
def first_floor_json(scn):
    run([PY, 'scripts/build_first_floor.py'], scn)    # the opening and the first floor's rooms, items, events, patrols from scripts/first_floor/

def maze_json(scn):
    run([PY, 'scripts/build_maze.py'], scn)   # scripts/maze/: the three zones and the ending; it removes what the v6 maze owned

def first_floor():
    first_floor_json(SCN)

def maze():
    maze_json(SCN)

def adventure():
    first_floor_json(SCN)
    maze_json(SCN)

# The first floor's strict showcase bar: Act 1 without the maze and the ending (scripts/maze/, proved and checked on
# their own below).
# Accepted warnings by class and count (tools/lint/accept.mjs), each with its reason; a count can only go down.
FIRST_FLOOR_EXCLUDE = 'act1_vent_,act1_gut,act1_core,act1_airlock,act1_earth'
FIRST_FLOOR_ACCEPT = {
    'showcase': {'count': 1, 'why': 'the first floor ends at the vent: the titled, voiced win is in the Airlock Bay, out of this scope'},
    'death-staging': {'count': 1, 'why': '"Caught": the hunter drone\'s catch cuts to its card; staging it needs a drone strike or a fall of his own (the owner\'s sheet)'},
}

PACK_BUDGET_MB = 47  # the act1 package (voices mono 48 kbps, the owner's score at 128 kbps: 46.3 MB on Dec 10 2026; pack.json holds the options); lower it as the art shrinks.
# 41 -> 46 (Dec 5 2026): the first floor's main-path voices (71 clips, about 10 minutes) and 4 held takes add about 5 MB

def floors_check():
    """The floors still match their masks, and every floor is proved against its mask (CLAUDE.md rule 16)."""
    run([PY, 'scripts/build_floor_masks.py', '--check'], SCN)
    sys.path.insert(0, SCRIPTS)
    import build_floor_masks
    out = tempfile.mkdtemp(prefix='harvest-floors-')
    # the maze's own floors (scripts/maze/floors_*.py → floors_*.json) are proved the same way
    maze_rooms = [v for f in sorted(glob.glob(os.path.join(SCRIPTS, 'maze', 'floors_*.json'))) for v in json.load(open(f))]
    for view in [*build_floor_masks.ROOMS, *maze_rooms]:
        run(['node', 'tools/preview-hotspots.mjs', JSON, view, '--check', '--mask', f'{REL}/backgrounds/floor_masks/{view}.png',
             '--clean', '--ghosts', '--out', os.path.join(out, f'{view}.png')], ROOT)
    print(f'  ghosts pictures (look once after a floor change): {out}', flush=True)

def check():
    run([PY, 'scripts/build_first_floor.py', '--check'], SCN)   # no hand edits to the first floor or the opening in adventure.json
    run([PY, 'scripts/build_maze.py', '--check'], SCN)          # nor to the maze and the ending
    floors_check()
    run(['node', 'tools/validate-adventure.mjs', JSON, '--views', 'act1'], ROOT)
    # the showcase bar on the whole game (the lints, the loudness pass, the checklist): its errors fail the check
    # (warnings are gaps to close, listed)
    print('\n--- showcase bar, the whole game (errors fail; warnings are gaps to close) ---', flush=True)
    run(['node', 'tools/validate-adventure.mjs', JSON, '--views', 'act1', '--showcase'], ROOT)
    # the first floor (the opening's rooms are not act1*: the validator's own run above covers them) is the showcase a
    # player meets: --strict fails on any warning there that FIRST_FLOOR_ACCEPT doesn't name by class and count
    print('\n--- the first floor, strict (a warning not accepted below fails the check) ---', flush=True)
    run(['node', 'tools/validate-adventure.mjs', JSON, '--views', 'act1', '--showcase', '--exclude', FIRST_FLOOR_EXCLUDE,
         '--no-media', '--strict', '--accept', json.dumps(FIRST_FLOOR_ACCEPT)], ROOT)
    # the first floor's coverage (the showcase's scope), with the payoff lines to record first; the card's count is the
    # whole game's (game.py's card_stats: every act1 room but the generated maze)
    print('\n--- voice coverage: the first floor ---', flush=True)
    run([PY, 'tools/advkit/voice.py', '--report', JSON, '--views', 'act1', '--exclude', FIRST_FLOOR_EXCLUDE, '--payoff'], ROOT)
    print('\n--- the first floor\'s proof (make.py prove re-proves a STALE segment) ---', flush=True)
    prove_status()
    pack()

def pack():
    """packages/the-harvest.zip (Act 1, options in pack.json); fails when it is over PACK_BUDGET_MB."""
    run(['node', 'tools/pack-adventure.mjs', REL, '--budget', str(PACK_BUDGET_MB), '--fail-over-budget'], ROOT)

# ---- idempotence: everything on a copy ----------------------------------------------------------------------------
SKIP = shutil.ignore_patterns('__pycache__', 'shots', 'full_log.json', '*.pyc')

def _hashes(d):
    out = {}
    for base, dirs, files in os.walk(d):
        dirs[:] = [x for x in dirs if x not in ('__pycache__', 'shots')]
        for f in files:
            p = os.path.join(base, f)
            if f.endswith('.pyc'):
                continue
            with open(p, 'rb') as fh:
                out[os.path.relpath(p, d)] = hashlib.sha1(fh.read()).hexdigest()
    return out

def _diff(name, a, b, show=14):
    if a == b:
        return 0
    diff = list(difflib.unified_diff(a.splitlines(), b.splitlines(), f'{name} (a)', f'{name} (b)', n=0, lineterm=''))
    changed = sum(1 for l in diff if l[:1] in '+-' and not l.startswith(('+++', '---')))
    for l in diff[2:2 + show]:
        print('    ' + l[:160])
    if len(diff) > 2 + show:
        print(f'    ... ({len(diff) - 2 - show} more diff lines)')
    return changed

def _paths(a, b, path='', out=None):
    """Where two parsed JSON values differ, as readable paths (objects by id where they have one); 1 == 1.0."""
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in list(a) + [k for k in b if k not in a]:
            if k not in b: out.append(f'{path}.{k}: removed by the rebuild')
            elif k not in a: out.append(f'{path}.{k}: added by the rebuild')
            else: _paths(a[k], b[k], f'{path}.{k}', out)
    elif isinstance(a, list) and isinstance(b, list):
        ida = {x.get('id'): x for x in a if isinstance(x, dict) and 'id' in x}
        idb = {x.get('id'): x for x in b if isinstance(x, dict) and 'id' in x}
        if ida and len(ida) == len(a) and len(idb) == len(b):
            for k in list(ida) + [k for k in idb if k not in ida]:
                if k not in idb: out.append(f'{path}[{k}]: removed by the rebuild')
                elif k not in ida: out.append(f'{path}[{k}]: added by the rebuild')
                else: _paths(ida[k], idb[k], f'{path}[{k}]', out)
        elif len(a) != len(b):
            out.append(f'{path}: {len(a)} entries committed, {len(b)} rebuilt')
        else:
            for i, (x, y) in enumerate(zip(a, b)): _paths(x, y, f'{path}[{i}]', out)
    elif a != b:
        out.append(f'{path}: {json.dumps(a, ensure_ascii=False)[:60]} -> {json.dumps(b, ensure_ascii=False)[:60]}')
    return out

def idempotence():
    """Copy the adventure folder to a temp dir, run the adventure.json steps there twice, and compare. Writes nothing in
    the repo. Exit 1 if the second run changed any file in the copy."""
    real = os.path.join(SCN, 'adventure.json')
    with open(real, 'rb') as fh:
        before_real = hashlib.sha1(fh.read()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='harvest-idem-') as tmp:
        copy = os.path.join(tmp, os.path.basename(SCN))
        print(f'copying {REL} to {copy} ...', flush=True)
        shutil.copytree(SCN, copy, ignore=SKIP)
        committed = open(os.path.join(copy, 'adventure.json'), encoding='utf-8').read()
        print('\n=== run 1 (on the copy) ===')
        first_floor_json(copy); maze_json(copy)
        first, h1 = open(os.path.join(copy, 'adventure.json'), encoding='utf-8').read(), _hashes(copy)
        print('\n=== run 2 (on the copy) ===')
        first_floor_json(copy); maze_json(copy)
        second, h2 = open(os.path.join(copy, 'adventure.json'), encoding='utf-8').read(), _hashes(copy)

        print('\n=== result ===')
        changed = sorted(k for k in set(h1) | set(h2) if h1.get(k) != h2.get(k))
        n = _diff('adventure.json', first, second)
        if changed:
            print(f'NOT idempotent: the second run changed {len(changed)} file(s): {", ".join(changed[:10])}')
            if n:
                print(f'  adventure.json: {n} lines differ between run 1 and run 2 (shown above)')
        else:
            print('Idempotent: the second run changed nothing (adventure.json and every other file in the folder).')
        print('\nDrift (the committed adventure.json against one rebuild, compared as data; informational):')
        d = _paths(json.loads(committed), json.loads(first))
        for path in d[:15]:
            print('    ' + path)
        if len(d) > 15:
            print(f'    ... ({len(d) - 15} more)')
        print(f'  {len(d)} value(s) differ: a hand edit the scripts will undo on the next rebuild, or a script that was not re-run'
              if d else '  none: the committed file is what the scripts make')
        if first != committed and not d:
            print('  (the text differs only in number formatting: 1.0 against 1)')
    with open(real, 'rb') as fh:
        if hashlib.sha1(fh.read()).hexdigest() != before_real:
            print('\nnote: the real adventure.json changed while this ran (someone else is editing it); this check never writes it.')
    if changed:
        sys.exit(1)

# ---- prove: the soft-lock milestones ------------------------------------------------------------------------------
# The whole of Act 1 is far too big for one exhaustive search. The vent maze is proven zone by zone: the zones are
# joined by one-way doors and each zone start is a checkpoint and a setting.dev_skip shortcut. Meters are ignored
# (running out only kills, and checkpoints recover). The first floor is below.
# The maze is proven zone by zone from its shortcuts (setting.dev_skip 0-2 and 8, first_floor/game.py): the zones are
# joined by one-way doors (the gas seal, the Heart Valve, the hatch), each zone start is a checkpoint, and running out
# of breath never kills (the Core's meter recovers him where he stands), so meters are ignored. --cache skips a zone
# whose logic hasn't changed since its last exhaustive pass.
PROOF_CACHE = 'adventures/the-harvest/scripts/proof_cache.json'
# One --milestones run: shortcut 0 (into the vents) → 1 (the Gut) → 2 (the Purge Core) → 8 (the Airlock Bay) → the win.
MAZE_PROOF = ['--views', 'act1', '--ignore-meters', '--milestones', '--order', '0,1,2,8', '--goal', 'win', '--cache', PROOF_CACHE]

# The first floor: one --milestones run over the shortcuts 3 (after the wake-up), 4 (across the gap) and 5 (after the
# override) to the shaft, each segment exhaustive with the maze left out. --cache skips a segment whose logic hasn't
# changed since its last exhaustive pass (rewording, voices and art re-prove nothing); `check` prints the status.
# The first segment grew from 1.68 M states (Dec 5 2026) past 5 M (Dec 11 2026) as the floor gained answers; its cap is
# FIRST_FLOOR_MAX (see docs/HISTORY.md for the variable that grew).
FIRST_FLOOR_MAX = '16000000'
FIRST_FLOOR_PROOF = ['--views', 'act1', '--exclude', FIRST_FLOOR_EXCLUDE, '--ignore-meters', '--milestones', '--order', '3,4,5',
                     '--goal', 'view:act1_ventilation_shaft', '--cache', PROOF_CACHE]

def prove_status():
    """Each first-floor segment proven (date) or STALE (what changed): no search."""
    run(['node', 'tools/softlock-search.mjs', JSON] + FIRST_FLOOR_PROOF + ['--cache-status'], ROOT)

def prove():
    print('\n## the maze: the Outer Ducts → the Gut → the Purge Core → the Airlock Bay → the win')
    run(['node', '--max-old-space-size=7000', 'tools/softlock-search.mjs', JSON] + MAZE_PROOF, ROOT)
    print('\n## the first floor: after the wake-up → across the gap → after the override → the shaft')
    run(['node', '--max-old-space-size=11000', 'tools/softlock-search.mjs', JSON] + FIRST_FLOOR_PROOF
        + ['--max', FIRST_FLOOR_MAX, '--profile'], ROOT)

def play():
    run(['node', 'run-all.cjs'], os.path.join(SCRIPTS, 'playthrough'))

STEPS = {'art': art, 'audio': audio, 'first_floor': first_floor, 'maze': maze, 'adventure': adventure, 'check': check,
         'pack': pack, 'idempotence': idempotence, 'prove': prove, 'play': play}
ALL = ['art', 'audio', 'first_floor', 'maze', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    bad = [a for a in args if a not in STEPS and a != 'all']
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: all, {", ".join(STEPS)})')
    names = set(ALL if 'all' in args else args)
    if 'adventure' in names and names & {'first_floor', 'maze'}:   # adventure is both: never run a step twice
        names = (names - {'adventure'}) | {'first_floor', 'maze'}
    for name in [n for n in STEPS if n in names]:
        print(f'\n=== {name} ===', flush=True)
        STEPS[name]()
    print('\nAll steps passed.')
