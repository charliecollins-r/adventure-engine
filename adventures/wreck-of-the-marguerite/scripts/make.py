#!/usr/bin/env python3
"""The Wreck of the Marguerite: rebuild, check, prove and play it, one command a step.

    python3 adventures/wreck-of-the-marguerite/scripts/make.py art              # every picture the ART scripts make, in order
    python3 adventures/wreck-of-the-marguerite/scripts/make.py audio            # stand-in sounds and music (make_audio.py)
    python3 adventures/wreck-of-the-marguerite/scripts/make.py adventure         # adventure.json from build_adventure.py, the cover, the route
    python3 adventures/wreck-of-the-marguerite/scripts/make.py check            # the validator with the showcase bar under --strict, no copied room edges
                                                                    # (metadata.lint.accept), the route in Node,
                                                                    # every floor proved against its mask, pixel art,
                                                                    # no seam or residue in a hole filled in code,
                                                                    # the proof's cache status
    python3 adventures/wreck-of-the-marguerite/scripts/make.py check --strict   # also: scripts/README.md names every script, and the
                                                                    # committed adventure.json and route.json match their scripts
    python3 adventures/wreck-of-the-marguerite/scripts/make.py prove            # the soft-lock search in milestones (setting.dev_skip),
                                                                    # cached in scripts/proof_cache.json
    python3 adventures/wreck-of-the-marguerite/scripts/make.py cover            # covers/cover.webp only
    python3 adventures/wreck-of-the-marguerite/scripts/make.py tourjson         # scripts/playthrough/tour.json from TOUR below
    python3 adventures/wreck-of-the-marguerite/scripts/make.py play [dir]       # dev server running: route, tour, footsteps, audio facts, every line
    python3 adventures/wreck-of-the-marguerite/scripts/make.py tour [dir]       # dev server running: the tour alone
    python3 adventures/wreck-of-the-marguerite/scripts/make.py pack             # packages/wreck-of-the-marguerite.zip
    python3 adventures/wreck-of-the-marguerite/scripts/make.py all              # art, audio, adventure, check, prove

Steps run in this order whatever order you name them in. Run from anywhere. PLAYTHROUGH_BASE (or --base in the shared
harness) points play and tour at a dev server on another port.
"""
import difflib, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_floors import FLOAT_AT

HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)


def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, '../../..'))


ROOT = _engine_root()
SCRIPTS = HERE
JSON = os.path.join(SCN, 'adventure.json')
ID = 'wreck-of-the-marguerite'
PT = os.path.join(SCRIPTS, 'playthrough')
ROUTE = os.path.join(PT, 'route.json')
TOUR_JSON = os.path.join(PT, 'tour.json')
CACHE = os.path.join(SCRIPTS, 'proof_cache.json')
OUT = os.path.join(ROOT, 'playthrough-out', ID)


def run(cmd, cwd=ROOT, **kw):
    print(f'\n$ {" ".join(cmd)}', flush=True)
    return subprocess.run(cmd, cwd=cwd, check=True, **kw)


def py(script, *args):
    """The adventure's scripts read and write paths relative to the adventure folder: run them from there."""
    run([sys.executable, os.path.join(SCRIPTS, script), *args], SCN)


# The art scripts, in the order their inputs need (scripts/README.md has the table): the rooms on their own grid
# (backgrounds/source/<room>_low.png, read by everything after), the gulls drawn in code, the sprites and icons, the
# reef's second cast set swimming, the rooms' changed states cut from the edits (they read the rooms' game pixels and
# items/spanner.png, hammer.png, knife.png), the close-ups
# (they read the rooms and sprites/source/odile_doll.png), the floor masks; last the picture log, from every raw folder.
# build_talk.py after build_payoff.py: it draws mouths on the payoff's press and faceplate sheets (polish round 1), and
# after build_dip.py, whose arm-down glide gets its bubbles too (polish round 8)
ART = ['build_rooms.py', 'build_intro_night.py', 'build_gulls.py', 'build_tin.py', 'build_sprites.py', 'build_win.py', 'build_sea_life.py', 'build_tenants.py',
       'build_reactions.py', 'build_payoff.py', 'build_dip.py', 'build_climb.py', 'build_talk.py', 'build_intro_reef.py', 'build_overlays.py', 'build_rail_fall.py', 'build_ledger.py', 'build_closeups.py', 'build_floors.py', 'log_pictures.py']


def art():
    for f in ART:
        py(f)


def audio():
    # recorded takes first, once there are any (tools/advkit/voice.py: trim, -16 LUFS, audio/voice/voices.json; an
    # installed clip is left alone), then the stand-in sounds and music
    takes = os.path.join(SCRIPTS, 'voice_takes.json')
    if os.path.exists(takes):
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'voice.py'), 'scripts/voice_takes.json'], SCN)
    py('make_audio.py')


def cover():
    py('build_cover.py')        # the cover draws the built room, as the game starts


def adventure():
    py('build_adventure.py', JSON)
    cover()
    py('make_route.py')         # scripts/playthrough/route.json, then replayed by `check`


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


def _same(committed, rebuilt, what, how):
    a, b = open(committed, encoding='utf-8').read(), open(rebuilt, encoding='utf-8').read()
    if a != b:
        print(f'\nDRIFT: {what} is not what {how} makes (edit the script, then `make.py adventure`):')
        for line in list(difflib.unified_diff(a.splitlines(), b.splitlines(), 'committed', 'rebuilt', n=0, lineterm=''))[:20]:
            print('  ' + line[:150])
        sys.exit(1)
    print(f'No drift: {what} matches {how}.')


def no_drift():
    """adventure.json and route.json rebuilt in a temp dir must equal the committed files (no hand edits)."""
    with tempfile.TemporaryDirectory() as tmp:
        t = os.path.join(tmp, 'adventure.json')
        run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), t], SCN, stdout=subprocess.DEVNULL)
        _same(JSON, t, 'adventure.json', 'build_adventure.py')
    before = open(ROUTE, encoding='utf-8').read()
    py('make_route.py')
    after = open(ROUTE, encoding='utf-8').read()
    if before != after:
        open(ROUTE, 'w', encoding='utf-8').write(before)
        sys.exit('\nDRIFT: playthrough/route.json is not what make_route.py makes (edit make_route.py, then `make.py adventure`)')
    print('No drift: playthrough/route.json matches make_route.py.')


def floors():
    """Every walking room's floor proved against its mask (CLAUDE.md rule 16): the room's walk_area, and in the rooms
    where she floats with her boots off, the floating floor (the view's walk_area) against <room>_float.png and the
    boots-on floor (walk_area_variants) against <room>.png (and the band she rises to, <room>_float_rest.png); a stand spot up in the water is off the boots-on floor by
    design (she floats to it), so only the mask's own edge counts there. Exit 1 listing every floor that fails."""
    s = json.load(open(JSON, encoding='utf-8'))
    masks = os.path.join(SCN, 'backgrounds', 'floor_masks')
    shots = os.path.join(OUT, 'floors')
    os.makedirs(shots, exist_ok=True)
    bad, n = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for v in s['views']:
            if not v.get('walk_area'):
                continue
            room = v['id']
            fl = os.path.join(masks, f'{room}_float.png')
            checks = []
            if os.path.exists(fl):
                checks.append((f'{room} (afloat)', fl, None))
                for k, var in enumerate(v.get('walk_area_variants') or []):
                    side = os.path.join(tmp, f'{room}_{k}.json')
                    var = var.get('walk_area', var)
                    wa = {key: var[key] for key in ('floor', 'blocked') if key in var}
                    json.dump({room: wa}, open(side, 'w'))
                    # rising as the boots come off (build_floors.FLOAT_CAP): the water above the room's rest height
                    rising = any(c.get('flag') == 'rising' for c in v['walk_area_variants'][k].get('when', []))
                    checks.append((f'{room} (rising)', os.path.join(masks, f'{room}_float_rest.png'), side) if rising
                                  else (f'{room} (boots on)', os.path.join(masks, f'{room}.png'), side))
            else:
                checks.append((room, os.path.join(masks, f'{room}.png'), None))
                # a floor up a ladder (the boiler room's ledge): its own mask, <room>_ledge.png; each floor's stand
                # spots on the other floor are off it by design, so only "off the floor" may fail on either
                for k, var in enumerate(v.get('walk_area_variants') or []):
                    side = os.path.join(tmp, f'{room}_{k}.json')
                    var = var.get('walk_area', var)
                    json.dump({room: {key: var[key] for key in ('floor', 'blocked') if key in var}}, open(side, 'w'))
                    checks[-1] = (room, checks[-1][1], 'base')
                    checks.append((f'{room} (ledge)', os.path.join(masks, f'{room}_ledge.png'), side))
            for label, mask, side in checks:
                n += 1
                if not os.path.exists(mask):
                    bad.append(f'{label}: no mask {os.path.relpath(mask, ROOT)}')
                    continue
                cmd = ['node', 'tools/preview-hotspots.mjs', JSON, room, '--check', '--mask', mask, '--clean', '--ghosts',
                       '--out', os.path.join(shots, label.replace(' ', '_').replace('(', '').replace(')', '') + '.png')]
                if side and side != 'base':
                    cmd += ['--floors', side]
                r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
                floor_lines = [l for l in r.stdout.splitlines() if l.startswith('FLOOR')]
                if side and r.returncode and floor_lines and all('is off the floor' in l for l in floor_lines):
                    # the boots-on floor: stand spots up in the water (the porthole, the bunk, the air pocket) are
                    # reached afloat, and the floating floor above was proved to hold them
                    continue
                if r.returncode:
                    said = [l for l in (r.stdout + r.stderr).splitlines() if l.strip() and not l.startswith(('LOOK', 'Wrote'))]
                    bad.append(f'{label}:\n    ' + '\n    '.join(said[-12:]))
    if bad:
        sys.exit('\nFloors that fail their masks:\n  ' + '\n  '.join(bad))
    print(f'\nAll {n} floors proved against their masks (pictures in {os.path.relpath(shots, ROOT)}).')


# every picture filled in code, read back as shipped: (picture, its holes (build_rooms.py saves them: 0 the debris box's
# sand put back as the room had it, 1 specks and one-row runs filled from the sand beside them, 2 the shot line's run
# over the hull, 3 the old pipe's footprint), the layers whose rim meets the scraps, weeds and rocks the edit drew (read
# against the sand round them only: a rock's outline is an edge, not a seam), the columns never read (the shot line))
SEAMS = [('backgrounds/descent.webp', 'backgrounds/source/descent_holes.npy', [0, 1, 2, 3], [0, 1, 3], (243, 249))]


def seams():
    """advkit.edits.seam_report on every hole filled in code (first-room panel round 7: the descent's sand kept a
    pale straight-edged box with dotted residue from the debris edit): no straight seam on a hole's rim, no lighter,
    darker or smoother box, no scrap left floating inside it. Exit 1 on a finding."""
    import numpy as np
    from scipy import ndimage
    from advkit import pixgrid as P, edits
    bad = []
    for pic, npy, holes, on_sand, (c0, c1) in SEAMS:
        layers = np.load(os.path.join(SCN, npy))
        img = P.load(os.path.join(SCN, pic))
        k = img.shape[1] // layers.shape[2]                        # drawn back k times with hard pixels
        low = img[k // 2::k, k // 2::k][:layers.shape[1], :layers.shape[2]]
        ign = np.zeros(layers.shape[1:], bool); ign[:, c0:c1] = True
        a = low[..., :3].astype(int)
        not_sand = ndimage.binary_dilation(~((a[..., 2] > a[..., 0] + 30) & (a.mean(2) > 110)))
        for h in holes:
            found = edits.seam_report(low, layers[h], ignore=ign | (not_sand & ~layers[h]) if h in on_sand else ign)
            if found:
                bad.append(f'{pic} (hole {h}): {found}')
    if bad:
        sys.exit('A hole filled in code shows a seam, a box or residue (fix build_rooms.py, re-run it):\n  '
                 + '\n  '.join(bad))
    print(f'No seams or residue: {len(SEAMS)} picture filled in code, every hole clean (advkit.edits.seam_report)')


def check(strict=False):
    if strict:
        readme_lists_every_script()
        no_drift()
    # the showcase bar and checklist under --strict: a warning not accepted by class and count in
    # metadata.lint.accept (build_adventure.py) fails the step; the media checks (pixel art, loudness) are errors
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', '--strict'])
    run(['node', 'tools/playthrough/route-check.mjs', ID])
    floors()
    run([sys.executable, 'tools/check-pixel-art.py', JSON])
    seams()
    # no two rooms share a copied edge strip (metadata.lint.edge_copies accepts the boiler room and stokehold, one room)
    run([sys.executable, 'tools/check-edge-copies.py', JSON])
    # the proof's status, no search: each segment proven (date) or STALE (what changed)
    with proof_json() as pj:
        run(['node', 'tools/softlock-search.mjs', pj, '--milestones', '--ignore-meters', '--cache', CACHE, '--cache-status'])


def hazard_flags(s):
    """The warning flags of the game's hazards (build_adventure.py HAZARD): a conditional_effect that reads
    `flag_not F` and sets F in its `then` (the first careless try, a warning) and ends the game lost in its `else`."""
    out = set()

    def loses(x):
        # a lose card anywhere in the else, staged behind a delay, a pose or a traverse included
        if isinstance(x, list):
            return any(loses(y) for y in x)
        if isinstance(x, dict):
            if x.get('type') == 'game_over' and x.get('result') == 'lose':
                return True
            return any(loses(y) for y in x.values())
        return False

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            if x.get('type') == 'conditional_effect' and len(x.get('when') or []) == 1:
                c = x['when'][0]
                sets = [e for e in x.get('then') or [] if e.get('type') == 'set_flag' and e.get('flag') == c.get('flag')]
                dies = loses(x.get('else') or [])
                if c.get('type') == 'flag_not' and sets and dies:
                    out.add(c['flag'])
            for y in x.values():
                walk(y)
    walk(s)
    return sorted(out)


class proof_json:
    """adventure.json as the proof reads it: every hazard's warning already heard (its flag set at the start). Exact:
    a warning only says a line and sets its flag (a stutter), so a state where it has been heard can win exactly when
    the same state where it hasn't can; the second try, the death, stays reachable and is reported. Without this each
    warning doubles the states (seven of them: 128 times), and the proof would not fit in a run."""
    def __enter__(self):
        s = json.load(open(JSON, encoding='utf-8'))
        flags = hazard_flags(s)
        s['flags'] = {**(s.get('flags') or {}), **{f: 'true' for f in flags}}
        self.tmp = tempfile.TemporaryDirectory()
        path = os.path.join(self.tmp.name, 'adventure.json')
        json.dump(s, open(path, 'w', encoding='utf-8'), indent=2)
        print(f'proof: hazard warnings heard at the start ({len(flags)}): {", ".join(flags)}')
        return path

    def __exit__(self, *a):
        self.tmp.cleanup()


def prove():
    # every setting.dev_skip segment, start → the next milestone → the win, exhaustive; two segments at a time.
    # --ignore-meters is sound here: an empty Air meter only ends the game or revives her in place (Teo pumps her
    # back once, then it kills); it gates nothing. A segment whose logic is
    # unchanged since its last exhaustive pass is skipped (--cache); rewording, voices and art re-prove nothing.
    # The hazards' warnings are heard at the start (proof_json: exact, see there).
    with proof_json() as pj:
        run(['node', '--max-old-space-size=6000', 'tools/softlock-search.mjs', pj, '--milestones', '--ignore-meters',
             '--max', '6000000', '--jobs', '2', '--cache', CACHE])


# ---------------------------------------------------------------------------------------------------------------------
# The tour: every room in every state, every person and pose, the death and the win. Each stop starts from the state
# the winning route has at an anchor (route-check.mjs --state on the route cut there, so no stop holds flags a player
# can't have together), then plays its own steps. Anchors: ('start',) a fresh game; ('before', 'note text') the route
# up to that note; ('after', obj, verb[, item]) the route up to and including that step (its first match).
def I(o, verb, item=None):
    return {'do': 'interact', 'obj': o, 'verb': verb, **({'item': item} if item else {})}


AFLOAT = [{'type': 'set_flag', 'flag': 'afloat', 'value': 'true'}]
# a state jump sets the flag but not how she is drawn: an afloat stop also puts her in her floating set
FLOAT = AFLOAT + [{'type': 'set_character', 'sprite_set': 'float'}]
TOUR = [
    # the launch
    dict(name='launch-morning', at=('start',), wait=1500, expect={'visible': ['teo', 'odile']}),
    dict(name='launch-talk-teo', at=('start',), steps=[I('teo', 'talk')], wait_for='dialogue', wait=600),
    # first-room panel round 5 (the director): she says her question to us, then turns to the one answering
    dict(name='launch-teo-answers', clicks=True, at=('start',),
         steps=[I('teo', 'talk'), {'do': 'choose', 'label': 'Corbetts'}], wait=4500,
         expect={'facing': 'left', 'hero_near': [428, 566, 24]}),
    dict(name='launch-odile-answers', clicks=True, at=('start',),
         steps=[I('odile', 'talk'), {'do': 'choose', 'label': 'Why did you come'}], wait=4500,
         expect={'facing': 'right', 'hero_near': [510, 526, 24]}),
    # round 5 (the designer): a second look in the wheelhouse finds Teo's tobacco tin (a secret)
    dict(name='launch-wheelhouse-tin', at=('start',), steps=[I('wheelhouse', 'look'), I('wheelhouse', 'look')],
         wait=1500, expect={'line': "Teo's tobacco tin", 'visible': ['teo_tin_sprite']}),
    dict(name='launch-pomme-home', at=('after', 'basket_line', 'use_item', 'pomme'), go='launch', wait=1500,
         expect={'visible': ['odile_doll']}),
    dict(name='launch-dusk', at=('before', 'Up the shot line'), go='launch', wait=1500),
    # first-room panel (Dec 27 2026): her catch-alls are said to us (talk_facing "camera"), never side-on or from behind:
    # the knife's own catch-all on Odile (she stands at Odile's side, facing right) and the launch's own Hand line on
    # the island (said where she stands, no march behind the pump)
    # first-room panel round 2: an item on Odile gets her own shake and Ida's line about it (object fallbacks), never
    # an item's catch-all about a thing; the island and the far boat have their own Hand lines
    dict(name='launch-knife-odile', at=('before', 'The reef and the bow'), go='launch',
         steps=[I('odile', 'use_item', 'knife')], wait=900,
         expect={'line': 'She needs answers from me, not tools.'}),
    dict(name='launch-hand-island', at=('before', 'The reef and the bow'), go='launch',
         steps=[I('island', 'hand')], wait=900,
         expect={'facing': 'down', 'line': "It's a mile off."}),
    dict(name='launch-hammer-teo', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('teo', 'use_item', 'hammer')], wait=900, expect={'line': 'They go down with me, not back to Teo.'}),
    dict(name='launch-hand-odile', clicks=True, at=('start',), steps=[I('odile', 'hand')], wait=2500,
         expect={'line': "It's you going down"}),
    dict(name='launch-talk-ida', at=('start',), steps=[I('ida', 'talk')], wait=900,
         expect={'facing': 'down', 'line': 'Talking to myself already.'}),
    # first-room panel round 2 (Ida stood on top of Odile through their talk when she came from the left or the
    # pump, and took the tools with her helmet at Odile's shoulder): every approach ends at Odile's side or the
    # bench's right, clear of her
    # round 8: her first Talk says her back story before the questions (round 7, `odile_told`): up to 20 s for them
    dict(name='launch-talk-odile-from-pump', clicks=True, at=('start',), steps=[{'do': 'walk', 'to': [330, 650]}, I('odile', 'talk')],
         wait_for='dialogue', wait_for_ms=20000, wait=600, expect={'hero_near': [510, 526, 24]}),
    dict(name='launch-talk-odile-from-ladder', clicks=True, at=('start',), steps=[{'do': 'walk', 'to': [780, 640]}, I('odile', 'talk')],
         wait_for='dialogue', wait_for_ms=20000, wait=600, expect={'hero_near': [510, 526, 24]}),
    dict(name='launch-bench-grab', clicks=True, at=('start',), steps=[I('tools_bench', 'hand')], wait=900,
         expect={'hero_near': [764, 622, 24], 'sprite_set': 'grab_high'}),
    # first-room panel round 9 (the director and the polish lead: Teo's "Give me the tools." emptied the bench across
    # the deck while she stood by the pump): the choice walks her to the bench and plays the bench Hand's reach, the
    # tools still on the bench as her glove goes out, gone from it once it closes, and Teo's line said then
    dict(name='launch-tools-from-teo-reach', clicks=True, at=('start',),
         steps=[I('teo', 'talk'), {'do': 'choose', 'label': 'Give me the tools.'}], wait=20000, capture='on_expect',
         expect={'hero_near': [764, 622, 24], 'sprite_set': 'grab_high', 'visible': ['tools_bench']}),
    dict(name='launch-tools-from-teo-taken', clicks=True, at=('start',),
         steps=[I('teo', 'talk'), {'do': 'choose', 'label': 'Give me the tools.'}], wait=20000, capture='on_expect',
         expect={'hero_near': [764, 622, 24], 'hidden': ['tools_bench'], 'line': 'Signal hammer and your knife.'}),
    dict(name='launch-talk-bench', clicks=True, at=('start',), steps=[I('tools_bench', 'talk')], wait=900,
         expect={'line': 'The hammer does my talking down there.'}),
    # round 9 (the designer): Teo's tin is on the sill from the start; the second Look names it
    dict(name='launch-tin-from-the-start', at=('start',), wait=900, expect={'visible': ['teo_tin_sprite']}),
    # round 9 (the director: "I flap a glove at it" while she stood still): her glove up at it twice as it flies
    dict(name='launch-hand-gull', clicks=True, at=('start',), steps=[I('launch_gull_0', 'hand')], wait=3000,
         capture='on_expect', expect={'sprite_set': 'glove_up', 'line': 'I flap a glove at it.'}),
    # first-room panel round 4 (a Move on her own helmet walked her behind Teo, a floor click at the strip's tip stood
    # her inside Odile, and a Move on a near thing ended in silence): her own Move is answered where she stands, the
    # back strip ends right of Teo and left of Odile, and each near thing has its line once she is there
    dict(name='launch-move-ida', clicks=True, at=('start',), steps=[I('ida', 'move')], wait=900,
         expect={'facing': 'down', 'line': "I'm going down the ladder"}),
    dict(name='launch-floor-behind-teo', clicks=True, at=('start',), steps=[{'do': 'walk', 'to': [354, 498]}, I('ida', 'look')], wait=600,
         expect={'hero_near': [418, 498, 24]}),
    dict(name='launch-floor-by-odile', clicks=True, at=('start',), steps=[{'do': 'walk', 'to': [590, 500]}, I('ida', 'look')], wait=600,
         expect={'hero_near': [514, 510, 24]}),
    # first-room panel round 6 (the player): the open middle deck is floor, in front of Odile; a click there stands her
    # on it, not at the frame's foot
    dict(name='launch-floor-middle', clicks=True, at=('start',), steps=[{'do': 'walk', 'to': [700, 560]}, I('ida', 'look')], wait=600,
         expect={'hero_near': [700, 588, 24]}),   # round 8: the floor's top in front of the bench, up from 614
    dict(name='launch-move-teo', clicks=True, at=('start',), steps=[I('teo', 'move')], wait=900,
         expect={'hero_near': [428, 566, 24], 'line': 'Teo moves for nobody'}),
    dict(name='launch-move-odile', clicks=True, at=('start',), steps=[I('odile', 'move')], wait=900,
         expect={'hero_near': [510, 526, 24], 'line': 'Miss Marchand in the one dry spot'}),

    # first-room panel round 3 (these were written into tour.json alone, so `make.py tourjson` dropped them): far things
    # answer Move where she stands, her own knife and a gull's item line, the climb onto the ladder before the splash,
    # and the room name on a phone's short stage
    *[dict(name=n, clicks=True, at=('before', 'The reef and the bow'), go='launch', steps=[I(o, v, *it)], wait=900,
           expect={'line': line})
      for n, o, v, it, line in (
          # round 8: the island and the wheelhouse in her own words too (batch v22)
          ('launch-move-island', 'island', 'move', (), "Move an island? I can barely move in these boots."),
          ('launch-move-wheelhouse', 'wheelhouse', 'move', (), "Teo built that wheelhouse round his kettle."),
          # first-room panel round 6: the gulls and the Corbetts' launch answer Move in their own words
          ('launch-move-corbetts', 'corbett_launch', 'move', (), "If I could shove the Corbetts' launch out to sea"),
          ('launch-move-gull', 'launch_gull_0', 'move', (), "A gull goes where the wind and the fish say."),
          ('launch-knife-ida', 'ida', 'use_item', ('knife',), "My knife stays sheathed till there's a net to cut."),
          ('launch-hammer-gull', 'launch_gull_1', 'use_item', ('hammer',), "It's a gull. It'd only take it."),
          # first-room panel round 7: the far things answer an item in her own words, not the item's catch-all
          ('launch-hammer-island', 'island', 'use_item', ('hammer',), "Saint Ilse is a mile off across the water."),
          ('launch-knife-wheelhouse', 'wheelhouse', 'use_item', ('knife',), "Teo's wheelhouse wants nothing of mine."),
          # first-room panel round 9 (the critic): the near things answer Talk in their own words, not "out there"
          ('launch-talk-phonograph', 'phonograph', 'talk', (), "Teo talks to it on long days."),
          ('launch-talk-wheelhouse', 'wheelhouse', 'talk', (), "the only thing aboard that whistles back."),
          ('launch-talk-pump', 'pump', 'talk', (), "Keep turning, old girl."),
          ('launch-talk-ladder', 'ladder', 'talk', (), "The sea doesn't do conversation."))],
    dict(name='launch-over-the-side', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('ladder', 'move')], wait=3000, capture='on_expect', expect={'sprite_set': 'grab_high'}),
    # first-room panel round 8 (a busy machine shot these two at fixed times a step early or late): both shot as soon
    # as their expect holds (capture "on_expect", the game frozen for each check, so the reef walk gets 45 s), as
    # launch-over-the-rail is
    # polish round 13 (at 1 s, under load, its shot landed in the dip: a black frame with only the item tray on it):
    # shot once she is down the line on the reef, past the dip (her climb onto the ladder: launch-over-the-rail)
    dict(name='launch-over-the-side-climb', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('ladder', 'move')], wait=45000, capture='on_expect', expect={'facing': 'right', 'hero_near': [548, 664, 24]}),
    # first-room panel round 4: her leg over the rail at the ladder's top, held before the dip (build_climb.py); round
    # 5: up in the ladder's gap in the bulwark, her leg out over the sill, then down the outboard side behind the sill
    # (LADDER_SILL), and the item tray still down while she slides down the line (the player's cineWalk)
    # first-room panel round 7 (shot at a fixed 1.55 s, a busy machine missed the half-second leg over the sill once):
    # shot as soon as she is on the over_rail frame (capture "on_expect": the running game frozen for each check)
    dict(name='launch-over-the-rail', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('ladder', 'move')], wait=6000, capture='on_expect', expect={'sprite_set': 'over_rail'}),
    dict(name='launch-over-the-sill', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('ladder', 'move')], wait=2350),
    dict(name='launch-down-the-line', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('ladder', 'move')], wait=5200, expect={'hero_near': [486, 664, 24]}),
    # first-room panel round 6 (the director): she comes down the far side of the hull (DESCENT_HULL, in front of her)
    # and onto the line under the keel, no longer drawn across its planks; the line hangs from the keel
    dict(name='launch-under-the-keel', clicks=True, at=('before', 'The reef and the bow'), go='launch',
         steps=[I('ladder', 'move')], wait=6400),
    dict(name='phone-launch-room-name', at=('before', 'The reef and the bow'), go='launch', viewport='844x390', wait=900),
    dict(name='launch-gull', at=('start',), steps=[I('launch_gull_0', 'look')], wait=900,
         expect={'facing': 'down', 'line': "A gull, waiting to see whether I'm lunch."}),
    # the reef and the bow
    dict(name='descent', at=('after', 'descent_to_bow', 'move'), go='descent', wait=1500),
    dict(name='bow-leak', at=('after', 'descent_to_bow', 'move'), wait=1500),
    dict(name='bow-basket-down', at=('after', 'descent_to_bow', 'move'), steps=[I('basket_line', 'hand')], wait=4000),
    # polish round 3: each basket delivery in order, through her clicks: the basket down to her glove, her step up to
    # the line, the glove out as the thing changes hands, her step back, the basket up (Pomme riding in it)
    dict(name='bow-basket-clamp-film', clicks=True, at=('after', 'descent_to_bow', 'move'), steps=[I('basket_line', 'hand')],
         film={'every': 0.5, 'max': 14}, wait=300),
    dict(name='bow-basket-pomme-film', clicks=True, at=('after', 'promenade_to_bow', 'move'),
         steps=[I('basket_line', 'use_item', 'pomme')], film={'every': 0.75, 'max': 40}, wait=300),
    dict(name='bow-plate-closeup', at=('after', 'ida', 'use_item', 'clamp'), steps=[I('bow_plate', 'look')],
         wait=1500),
    # the promenade
    dict(name='promenade-net', at=('after', 'bow_to_promenade', 'move'), wait=1500, expect={'visible': ['ghost_net']}),
    # polish round 2: her boots left standing on the deck where she unclips them (show_object at_hero), filmed as she
    # lifts off them
    dict(name='promenade-boots-down', at=('after', 'bow_to_promenade', 'move'), clicks=True, steps=[I('ida', 'hand')],
         wait=300, film={'every': 0.5, 'max': 6}, expect={'visible': ['boots_promenade'], 'sprite_set': 'float'}),
    dict(name='promenade-afloat', at=('after', 'ghost_net', 'use_item', 'knife'), extra=FLOAT, wait=1500,
         expect={'visible': ['net_cleared']}),
    dict(name='promenade-net-cut', clicks=True, at=('after', 'ida', 'hand'), steps=[I('ghost_net', 'use_item', 'knife')],
         wait=500, film={'every': 0.5, 'max': 5}, expect={'visible': ['net_cleared']}),
    # polish round 1: she saws at the cords three strokes (grab_float) and the net drifts off in front of her     # net_drift is a move_object run: hidden at its end in the state
    # the funnel and the stern
    dict(name='funnel', at=('after', 'promenade_to_funnel', 'move'), wait=1500),
    # round 11: the ring struck side-on with her own strike sets, shot on the blow (the shake and the rust)
    dict(name='pose-funnel-hammer', at=('after', 'promenade_to_funnel', 'move'),
         steps=[I('funnel_obj', 'use_item', 'hammer')], wait=1000, film={'every': 0.25, 'max': 6},
         expect={'line': 'swing the hammer', 'heroes': 1}),
    dict(name='funnel-grouper-out', at=('after', 'promenade_to_funnel', 'move'),
         steps=[I('funnel_obj', 'use_item', 'hammer')], wait=500, film={'every': 1.5, 'max': 28}),
    # polish round 1: Bartholomew noses out, faces her through "He looks at me", turns to the funnel, and rises
    # over the hull top right (filmed: a move_object run)
    dict(name='stern-afternoon', at=('after', 'motor_car', 'hand'), go='stern', wait=1500),
    dict(name='stern-dusk-charge', at=('after', 'funnel_to_stern', 'move'), wait=1500,
         expect={'visible': ['charge', 'sully_charge']}),
    # in the afternoon (round 7: at dusk the hammer opens the Morse widget over the pose): two taps, all's well;
    # polish round 2: struck from behind on the plating at STERN_STRIKE, the hammer head on the iron
    dict(name='pose-stern-hammer', at=('after', 'motor_car', 'hand'), go='stern',
         steps=[I('stern_hull', 'use_item', 'hammer')], wait=4000, capture='on_expect', clicks=True,
         expect={'sprite_set': 'strike_back_hit'}),
    dict(name='stern-morse-widget', at=('after', 'funnel_to_stern', 'move'),
         steps=[I('stern_hull', 'use_item', 'hammer')], wait_for='widget', wait_for_ms=15000, wait=600),
    dict(name='stern-morse-card', at=('after', 'funnel_to_stern', 'move'),   # the card beside the beats
         steps=[I('stern_hull', 'use_item', 'morse_card')], wait_for='widget', wait_for_ms=15000, wait=600),
    # polish round 8, on a phone (844x390, shared player code): the Morse widget draws the card at a crisp quarter with
    # "Tap to read", and the HUD (items tab, menu, hint, room name, verb) is hidden while it is open (no overlaps); the
    # items column folds to its tab on a short stage, so Teo's radio line and her words are never under it; polish
    # round 9: a line with a portrait is tested where the row draws it (on the portrait's foot), so on a phone Teo's
    # radio line goes to the foot over her boots, not over the helmet it is about (clear_of hero)
    dict(name='phone-stern-morse-widget', at=('after', 'funnel_to_stern', 'move'), viewport='844x390',
         steps=[I('stern_hull', 'use_item', 'morse_card')], wait_for='widget', wait_for_ms=15000, wait=600),
    dict(name='phone-bow-basket-down', at=('after', 'descent_to_bow', 'move'), viewport='844x390',
         steps=[I('basket_line', 'hand')], wait=4000, expect={'clear_of': {'items': 0, 'hero': 0.1}}),
    dict(name='phone-promenade-boots-down', at=('after', 'bow_to_promenade', 'move'), viewport='844x390', clicks=True,
         steps=[I('ida', 'hand')], wait=1500, expect={'clear_of': {'items': 0, 'hero': 0.1}}),
    dict(name='phone-cabin14-photo', at=('after', 'to_cabin14', 'move'), viewport='844x390',
         steps=[I('anton_photo', 'look')], wait=1500, expect={'clear_of': {'items': 0, 'hero': 0.1}}),
    dict(name='stern-charge-lifted', at=('before', 'Up the shot line'), go='stern', wait=3000,
         expect={'visible': ['sully_point', 'lashings_slack']}),
    # round 20: after the lift every line shows on screen: Sully re-points on Talk (Ida lifts her glove at him) and
    # jabs up the line on Hand (sully_point_react), the empty lashings are drawn and stood at clear of him
    dict(name='after-sully-talk', at=('before', 'Up the shot line'), go='stern', steps=[I('sully_point', 'talk')],
         capture='on_expect', wait=4000, expect={'frames': {'sully_point': 1}}),
    dict(name='after-sully-talk-film', at=('before', 'Up the shot line'), go='stern', steps=[I('sully_point', 'talk')],
         clicks=True, film={'every': 0.5, 'max': 16}, wait=500),
    dict(name='after-sully-hand', at=('before', 'Up the shot line'), go='stern', steps=[I('sully_point', 'hand')],
         clicks=False, capture='on_expect', wait=4000, expect={'frames': {'sully_point': 2}}),
    dict(name='after-lashings', at=('before', 'Up the shot line'), go='stern', steps=[I('charge_lashings', 'hand')],
         clicks=True, wait=3000, expect={'visible': ['lashings_slack']}),
    dict(name='after-corbett-line', at=('before', 'Up the shot line'), go='stern', steps=[I('corbett_line', 'look')],
         wait=2500),
    # polish round 2: "I lift my glove" is a raised glove, not a level point at his chest (round 4: one glove, glove_up)
    dict(name='react-sully-glove', at=('before', 'Up the shot line'), go='stern', clicks=True,
         steps=[I('sully_point', 'talk')], wait=900, expect={'sprite_set': 'glove_up'}),
    # round 8: the climax filmed beat by beat (the Morse answered: Ida turns to Sully, strikes her answer on the
    # plating, the world answers); the widget's on_solve run as the player's last beat lands, from the hull's stand
    # spot where the player opened it (round 9: from the arrival spot she struck the open water)
    dict(name='stern-climax-film', at=('after', 'stern_hull', 'use_item', 'morse_card'), solve='morse',
         stand='stern_hull', film={'every': 1.0, 'max': 60}, wait=500),
    # Dec 21 2026: every character answers on screen (play_animation `frames`, build_reactions.py and
    # build_tenants.py): each stop shot as the reaction's frame shows (`frames`), the best of them filmed
    # polish round 1: her glove goes out to his shoulder (grab_high, from SULLY_SPOT) and the shove lands on it
    dict(name='react-sully-shove', clicks=True, at=('after', 'funnel_to_stern', 'move'), steps=[I('sully_charge', 'hand')],
         # polish round 11: the walk to his side, the 0.5 s pose step and 1.5 s of frame 0 put the jabs past 6 s
         capture='on_expect', wait=9000, expect={'visible': ['sully_charge'], 'frames': {'sully_charge': [4, 5]}}),
    # polish round 3: the expect asked for frame 2 (pointing up the line), which the shove never plays; its jabs are
    # frame 5 (at the charge) and 4 (at her)
    dict(name='react-sully-talk', at=('after', 'funnel_to_stern', 'move'), steps=[I('sully_charge', 'talk')],
         capture='on_expect', wait=3000, expect={'frames': {'sully_charge': 1}}),
    # polish round 13 (the slowed turn: a film ends when the game rests or at its cap, so its closing expect landed
    # after the line had gone): the line is checked as soon as it shows (capture "on_expect"), and the knock and spin
    # are filmed in their own stop with nothing to expect at its end but the turn back to him
    dict(name='react-charge-warning', at=('after', 'funnel_to_stern', 'move'), steps=[I('charge', 'hand')],
         clicks=True, capture='on_expect', wait=6000, expect={'line': 'jabs a finger at the charge'}),
    dict(name='react-charge-warning-film', at=('after', 'funnel_to_stern', 'move'), steps=[I('charge', 'hand')],
         film={'every': 0.25, 'max': 9}, wait=500),
    dict(name='react-moray-snap', at=('after', 'motor_car', 'hand'), go='stern', steps=[I('moray', 'hand')],
         capture='on_expect', wait=3000, expect={'frames': {'moray': 4}}),
    dict(name='react-moray-duck', at=('after', 'motor_car', 'hand'), go='stern',
         steps=[I('moray', 'use_item', 'hammer')], capture='on_expect', wait=4000, expect={'frames': {'moray': 5}}),
    # polish round 3: played on the engine from the arrival spot she pushed his flank from across the room and the
    # paused game never reached the reach's frame, so the snap never showed: through her clicks, shot as it lands
    dict(name='react-grouper-snap', clicks=True, at=('after', 'to_ballroom', 'move'), steps=[I('grouper', 'hand')],
         wait=700, expect={'frames': {'grouper': [2, 3]}, 'sprite_set': 'grab_float'}),
    # polish round 1: played by a click, so she glides to his flank and her glove meets him as the gills flare
    dict(name='react-grouper-snap-film', clicks=True, at=('after', 'to_ballroom', 'move'), steps=[I('grouper', 'hand')],
         film={'every': 0.25, 'max': 3}, wait=500, expect={'line': 'gills flare'}),
    dict(name='react-grouper-roost-turn', at=('after', 'funnel_obj', 'use_item', 'hammer'), go='ballroom',
         steps=[I('grouper_roost', 'talk')], capture='on_expect', wait=4000, expect={'frames': {'grouper_roost': 5}}),
    # round 14: the reaction stops play through clicks, so she walks to the stand spot first (acted on directly, she
    # reacted from the room's arrival spot: the panel saw her glove far short of the crate and her body over the crab;
    # a clicked stop can't shoot "on_expect", so each waits a beat past her arrival)
    dict(name='react-scorpionfish-flare', clicks=True, at=('after', 'motor_car', 'hand'), steps=[I('hold_crates', 'hand')],
         wait=700, expect={'frames': {'scorpionfish': 1}}),
    # round 13: her reach played through clicks, so she walks to the stand spot where her glove meets the crate
    dict(name='pose-scorpionfish-reach', kind='pose', clicks=True, at=('after', 'motor_car', 'hand'),
         steps=[I('hold_crates', 'hand')], wait=1300, expect={'line': 'weedy lump'}),
    # round 17: a Talk takes her to his Hand spot first (TALK_AT_SPOT), so the shot waits for her to get there
    dict(name='react-crab-talk', clicks=True, at=('after', 'to_bridge', 'move'), steps=[I('tenant_crab', 'talk')],
         wait=900, expect={'frames': {'tenant_crab': 2}, 'line': 'Steady as she goes'}),
    dict(name='react-crab-hand', clicks=True, at=('after', 'to_bridge', 'move'), steps=[I('tenant_crab', 'hand')],
         wait=700, expect={'frames': {'tenant_crab': 0}}),
    dict(name='react-octopus-ink', clicks=True, at=('after', 'dining_to_galley', 'move'), steps=[I('tenant_octopus', 'hand')],
         wait=350, expect={'frames': {'tenant_octopus': 0}}),
    dict(name='react-teo-nod', at=('start',), steps=[I('teo', 'talk')], capture='on_expect', wait=3000,
         expect={'frames': {'teo': 2}}),
    dict(name='react-odile-nod', at=('start',), steps=[I('odile', 'talk')], capture='on_expect', wait=3000,
         expect={'frames': {'odile_plain': 1}}),
    # inside: the stair hall and the ballroom
    dict(name='staircase-afloat', at=('after', 'porthole', 'hand'), extra=FLOAT, wait=1500),
    dict(name='staircase-deck-plan', at=('after', 'porthole', 'hand'), steps=[I('deck_plan', 'look')],
         wait=1500),
    dict(name='ballroom-grouper', at=('after', 'to_ballroom', 'move'), wait=1500, expect={'visible': ['grouper']}),
    dict(name='ballroom-roost', at=('after', 'funnel_obj', 'use_item', 'hammer'), go='ballroom', wait=1500,
         expect={'visible': ['grouper_roost']}),
    dict(name='cabin14-pomme', at=('after', 'to_cabin14', 'move'), wait=1500, expect={'visible': ['pomme_doll']}),
    dict(name='cabin14-photo', at=('after', 'to_cabin14', 'move'), steps=[I('anton_photo', 'look')], wait=1500),
    dict(name='cabin14-empty', at=('after', 'bunk', 'hand'), wait=1500, expect={'hidden': ['pomme_doll']}),
    dict(name='dining', at=('after', 'to_dining', 'move'), wait=1500),
    dict(name='dining-teacup', at=('after', 'to_dining', 'move'), steps=[I('tenant_teacup', 'hand')], wait=2500),
    dict(name='galley-hatch', at=('after', 'dining_to_galley', 'move'), wait=1500),
    dict(name='music', at=('after', 'to_music', 'move'), wait=1500),
    dict(name='music-tag', at=('after', 'to_music', 'move'), steps=[I('dictating', 'look')], wait=1500),
    dict(name='purser', at=('after', 'music_to_purser', 'move'), wait=1500),
    dict(name='purser-ledger', at=('after', 'music_to_purser', 'move'), steps=[I('ledger', 'look')],
         wait=1500),
    # round 13: the page seen torn from the ledger as her glove closes on it (ledger_torn)
    dict(name='pose-ledger-page', kind='pose', clicks=True, at=('after', 'ledger', 'look'), steps=[I('ledger', 'hand')],
         wait=300, film={'every': 0.4, 'max': 4}, expect={'visible': ['ledger_torn']}),
    # polish round 1 (filmed): afloat she glides in over the desk's corner until her glove is on the page
    dict(name='purser-safe-lock', at=('after', 'ledger', 'hand'), steps=[I('safe', 'hand')], wait_for='widget', wait=600),
    dict(name='purser-safe-open', at=('after', 'safe_open', 'hand'), wait=1500, expect={'visible': ['safe_open']}),
    # up the ventilator
    dict(name='wireless', at=('after', 'shaft', 'hand'), wait=1500),
    dict(name='wireless-card-gone', at=('after', 'morse_chart', 'hand'), wait=1500, expect={'visible': ['card_gone']}),
    dict(name='bridge', at=('after', 'to_bridge', 'move'), wait=1500),
    dict(name='bridge-door-plate', at=('after', 'to_bridge', 'move'), steps=[I('master_door', 'look')],
         wait=1500),
    dict(name='bridge-log', at=('after', 'to_bridge', 'move'), steps=[I('log', 'look')], wait=1500),
    # round 16: her glove goes to the log's loose page and it comes away as it closes (afloat over the chart table)
    # round 17: the reach held 0.8 s before the page comes away (1.2 s in): shot on the held reach, the page in hand
    dict(name='pose-log-page', kind='pose', clicks=True, at=('after', 'to_bridge', 'move'), steps=[I('log', 'hand')],
         wait=1300, expect={'sprite_set': 'grab_float', 'visible': ['log_page_held_float'], 'hero_near': [650, 545, 30]}),
    # polish round 2 (the shot showed the reach by the wheel: `capture: on_expect` runs the steps without the clicks,
    # so she reached from where she arrived, not from the log): clicked, so she swims to the log first, then shot
    # 1.3 s after she arrives, the page in her glove; hero_near holds her at the log's spot
    # polish round 1: the 600 ms shot came before the walk and the deed (1.2 s into the reach): shot as they show
    # round 18: the page in her glove (log_page_held_float) as her line is said; the shot waits from the line, which
    # comes at the deed's frame
    # below: the hold, the engine room, the boiler room (the lamp on her helmet)
    dict(name='hold', at=('after', 'hatch', 'move'), wait=1500),
    dict(name='pose-hold-kneel', at=('after', 'hatch', 'move'), steps=[I('motor_car', 'hand')], wait=4000,
         capture='on_expect', expect={'pose': 'motor_car_kneel', 'heroes': 1}),
    dict(name='engine', at=('after', 'hold_to_engine', 'move'), wait=1500),
    dict(name='pose-engine-store', at=('after', 'hold_to_engine', 'move'), steps=[I('store', 'use_item', 'store_key')],
         wait=4000, capture='on_expect', expect={'pose': 'store_reach', 'heroes': 1}),
    dict(name='pose-engine-grease', at=('after', 'store', 'hand'), steps=[I('boiler_hatch', 'use_item', 'lard')],
         wait=4000, capture='on_expect', expect={'pose': 'boiler_hatch_kneel', 'heroes': 1}),
    dict(name='pose-engine-spanner', at=('after', 'boiler_hatch', 'use_item', 'lard'),
         steps=[I('boiler_hatch', 'use_item', 'spanner')], wait=4000, capture='on_expect',
         expect={'pose': 'boiler_hatch_spanner', 'heroes': 1}),
    dict(name='engine-hatch-open', at=('after', 'boiler_hatch', 'use_item', 'spanner'), wait=2500,
         expect={'visible': ['store_open', 'hatch_open']}),
    dict(name='boiler', at=('after', 'boiler_hatch', 'move'), wait=1500),
    dict(name='pose-boiler-pry', at=('after', 'air_pocket', 'hand'),   # down off the ledge first, as the route goes
         steps=[I('boiler_ladder', 'move'), I('grating', 'use_item', 'crowbar')],
         wait=4000, capture='on_expect', expect={'pose': 'grating_pry', 'heroes': 1}),
    # round 7: the scenic stokehold (never on the route) and its keepsake; the tenants answer a Hand
    dict(name='stokehold', at=('after', 'ledge_down', 'move'), go='stokehold', wait=1500),
    dict(name='stokehold-badge', at=('after', 'ledge_down', 'move'), go='stokehold',
         steps=[I('cap_badge_obj', 'hand')], wait=3000, expect={'hidden': ['cap_badge_obj']}),
    # round 13: each keepsake counts itself in the journal, read from the bag (the route takes none: this is the first)
    dict(name='keepsake-count', at=('after', 'ledge_down', 'move'), go='stokehold',
         steps=[I('cap_badge_obj', 'hand')], capture='on_expect', wait=20000, expect={'line': 'One keepsake for Odile'}),
    dict(name='boiler-puffer', at=('after', 'ledge_down', 'move'), steps=[I('tenant_puffer', 'hand')],
         wait=2500),
    dict(name='boiler-tin', at=('after', 'grating', 'use_item', 'crowbar'), wait=2500, expect={'visible': ['tin_obj']}),
    # round 16: the tin cut filmed (the lamp on her breastplate on every frame; the cylinder up to her faceplate on
    # "He spoke it here")
    dict(name='boiler-tin-cut-film', clicks=True, at=('after', 'grating', 'use_item', 'crowbar'),
         steps=[I('tin_obj', 'use_item', 'knife')], film={'every': 1.0, 'max': 16}, wait=500),
    # polish round 7, each played by real clicks and filmed: afloat, her glove at the seahorse's side over the lower
    # bunk (never lying in it under the blanket's hem) and level with the piano's keys beside the cuttlefish (never
    # tucked under the keyboard); booted, a kneel to the conger at the pipe's mouth on the floor
    dict(name='cabin14-seahorse-afloat-film', clicks=True, at=('after', 'to_cabin14', 'move'),
         steps=[I('tenant_seahorse', 'hand')], film={'every': 0.75, 'max': 6}, wait=300),
    dict(name='music-cuttlefish-afloat-film', clicks=True, at=('after', 'to_music', 'move'),
         steps=[I('tenant_cuttlefish', 'hand')], film={'every': 0.75, 'max': 6}, wait=300),
    # polish round 8: the hose's slack run over the dining saloon's floor to the teacup (filmed through her clicks)
    dict(name='dining-teacup-film', clicks=True, at=('after', 'to_dining', 'move'), steps=[I('tenant_teacup', 'hand')],
         film={'every': 0.75, 'max': 5}, wait=300),
    dict(name='engine-eel-kneel-film', clicks=True, at=('after', 'hold_to_engine', 'move'),
         steps=[I('tenant_eel', 'hand')], film={'every': 0.4, 'max': 8}, wait=300),
    # polish round 7, the hose on arrival: into the wireless room from the bridge, it comes up out of the hatch over
    # its near lip and lies along the boards (no taut diagonal from the lid's top); into the purser's office it runs
    # round under the desk, never across the ledger; into the stair hall from the dining saloon she turns, facing left
    dict(name='wireless-from-bridge', clicks=True, at=('after', 'to_bridge', 'move'),
         steps=[I('bridge_to_wireless', 'move')], wait=6000),
    dict(name='purser-arrival', clicks=True, at=('after', 'to_music', 'move'), steps=[I('music_to_purser', 'move')],
         wait=6000),
    # polish round 11: back into the music salon from the purser's office, afloat, the hose leans down to the boards
    # behind her and meets them at a slant (it fell in a ruled vertical and turned a square corner at the floor)
    dict(name='music-from-purser', clicks=True, at=('after', 'music_to_purser', 'move'),
         steps=[I('purser_to_music', 'move')], wait=6000),
    dict(name='stair-from-dining-film', clicks=True, at=('after', 'porthole', 'hand'),
         steps=[I('to_dining', 'move'), I('dining_to_staircase', 'move')], film={'every': 0.25, 'max': 16}, wait=300),
    # the game over (no death in this game: she is hauled up): Sully Corbett finds her on the decks a second time
    # (the first time is a warning)
    dict(name='caught-hauled-up', kind='death', at=('after', 'motor_car', 'hand'), go='stern',
         extra=[{'type': 'set_flag', 'flag': 'sully_grace', 'value': 'true'}], patrols=True, advance=45,
         wait_for='game_over', wait=1500, expect={'game_over': 'lose', 'reason': 'Sully Corbett'}),
    # the deaths (the owner's King's Quest V danger): each hazard warns on the first careless try and kills on the
    # second, so each stop makes the try twice
    dict(name='death-cut-line', kind='death', clicks=True, at=('after', 'descent_to_bow', 'move'), go='descent',
         steps=[I('old_wreck', 'hand'), I('old_wreck', 'hand')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'hose like a letter'}),
    dict(name='death-up-like-a-cork', kind='death', clicks=True, at=('after', 'descent_to_bow', 'move'),
         steps=[I('ida', 'hand'), I('ida', 'hand')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'Fifteen fathoms'}),
    dict(name='death-fouled', kind='death', clicks=True, at=('after', 'ida', 'hand'),
         steps=[I('porthole', 'move'), I('porthole', 'move')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'ghost net'}),
    dict(name='death-gilt-edge', kind='death', clicks=True, at=('after', 'porthole', 'hand'),
         steps=[I('balustrade', 'hand'), I('balustrade', 'hand')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'bracket'}),
    dict(name='death-grouper', kind='death', clicks=True, at=('after', 'to_ballroom', 'move'),
         steps=[I('grouper', 'hand'), I('grouper', 'hand')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'grouper'}),
    dict(name='death-out-of-air', kind='death', at=('after', 'hatch', 'move'),
         extra=[{'type': 'set_flag', 'flag': 'air_grace', 'value': 'true'}],   # Teo has pumped her back once already
         steps=[I('hold_to_engine', 'move'), I('engine_to_hold', 'move')] * 6, wait_for='game_over', wait_for_ms=20000, wait=1500,
         expect={'game_over': 'lose', 'reason': 'hand pump'},
         dark=True),   # the card over the hold, dark since round 10 (its lamp pool and vignette)
    dict(name='death-moray', kind='death', clicks=True, at=('after', 'funnel_to_stern', 'move'),   # its doorstep twice
         steps=[{'do': 'walk', 'to': [800, 650]}, {'do': 'walk', 'to': [800, 650]}], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'moray'}),
    dict(name='death-scorpionfish', kind='death', clicks=True, at=('after', 'hatch', 'move'),
         steps=[I('hold_crates', 'hand'), I('hold_crates', 'hand')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'scorpionfish'}, dark=True),   # the same
    dict(name='death-second-sinking', kind='death', clicks=True, at=('after', 'funnel_to_stern', 'move'),
         steps=[I('charge', 'hand'), I('charge', 'hand')], wait_for='game_over', wait=1500,
         expect={'game_over': 'lose', 'reason': 'firing wire'}),
    # the win: up the shot line with the cylinder, into the gold
    # round 16 (the panel: the funnel stayed noon cyan at dusk): the funnel in the dusk light, like the stern
    dict(name='funnel-dusk', at=('before', 'Up the shot line'), go='funnel', wait=1500),
    dict(name='win-sunset', at=('before', 'Up the shot line'), go='descent', steps=[I('shot_line', 'move')],
         until_end_card=150, expect={'game_over': 'win'}),   # ten unvoiced lines: over 90 s before the card
    # round 16 (the panel: the cap push-in cut Ida's head at 1.7): the finale filmed beat by beat to the card
    dict(name='win-finale-film', at=('before', 'Up the shot line'), go='descent', steps=[I('shot_line', 'move')],
         film={'every': 2.0, 'max': 150}, wait=500, expect={'game_over': 'win'}),
]


def _route_cut(route, at):
    if at[0] == 'start':
        return []
    for k, st in enumerate(route):
        if at[0] == 'before' and st.get('do') == 'note' and st['text'].startswith(at[1]):
            return route[:k]
        if at[0] == 'after' and st.get('do') == 'interact' and st.get('obj') == at[1] and st.get('verb') == at[2] \
                and (len(at) < 4 or st.get('item') == at[3]):
            return route[:k + 1]
    sys.exit(f'tour: no route step for anchor {at} (route.json changed: fix TOUR in make.py)')


def _state(cut, cache={}):
    """The effects that build the route's state where it is cut (route-check.mjs --state), the phase entered first
    (--state leaves the phase out; build_adventure.py enters each phase with advance_phase where its flag is set)."""
    key = json.dumps(cut)
    if key not in cache:
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            json.dump(cut, f)
        try:
            r = subprocess.run(['node', 'tools/playthrough/route-check.mjs', ID, f.name, '--state'], cwd=ROOT,
                               capture_output=True, text=True)
        finally:
            os.unlink(f.name)
        if r.returncode:
            sys.exit(f'tour: route-check --state failed for a cut of {len(cut)} steps:\n{r.stdout}{r.stderr}')
        eff = json.loads(r.stdout.strip().splitlines()[-1])
        flags = {e['flag']: e['value'] for e in eff if e['type'] == 'set_flag'}
        phase = None
        for flag, ph in (('funnel_rung', 'noon'), ('key_found', 'afternoon'), ('cylinder_sealed', 'dusk')):
            if flags.get(flag) == 'true':
                phase = ph
        cache[key] = ([{'type': 'advance_phase', 'phase': phase}] if phase else []) + eff
    return cache[key]


# How she is drawn is not in the route's state (route-check --state gives flags, items and the room): round 7's panel
# found fourteen stops with `afloat` set and Ida standing on the floor, and the boiler tin shot with her down off the
# ledge. A stop is drawn as the route has her there: afloat in her floating set (and its tour expect says so, unless
# its steps can change it), up on the ledge when `on_ledge` holds.
LEDGE_AT = {'x': 530, 'y': 326, 'facing': 'right'}
BOOT_STEPS = {'ida', 'porthole', 'hall_porthole', 'boiler_hatch', 'hatch', 'shaft', 'down_shaft'}


def _drawn(eff, steps):
    flags = {}
    for e in eff:
        if e['type'] == 'set_flag':
            flags[e['flag']] = e.get('value', 'true')
    expect = {}
    if flags.get('afloat') == 'true':
        if not any(e['type'] == 'set_character' for e in eff):
            eff = eff + [{'type': 'set_character', 'sprite_set': 'float'}]
        if not any(st.get('obj') in BOOT_STEPS or st.get('verb') == 'move' or st.get('do') == 'walk' for st in steps):
            expect['sprite_set'] = 'float'
    view = next((e['view'] for e in reversed(eff) if e['type'] == 'set_view'), None)
    # polish round 5: a state jump puts her at the room's own spot, on the floor; afloat she is shown where she comes
    # to rest afloat in that room (build_floors.FLOAT_AT: the panel saw her under the wireless desk and flat on the
    # bridge's boards in the tour's afloat stops)
    if flags.get('afloat') == 'true' and view in FLOAT_AT and not any(
            e['type'] == 'set_view' and e.get('at') for e in eff):
        x, y, f = FLOAT_AT[view]
        eff = [e for e in eff if e['type'] != 'set_view'] + [{'type': 'set_view', 'view': view,
                                                              'at': {'x': x, 'y': y, 'facing': f}, 'walk_in': False}]
    if flags.get('on_ledge') == 'true' and view == 'boiler':
        eff = [e for e in eff if e['type'] != 'set_view'] + [{'type': 'set_view', 'view': 'boiler', 'at': LEDGE_AT}]
    return eff, expect


def tourjson():
    route = json.load(open(ROUTE, encoding='utf-8'))
    stops = []
    for t in TOUR:
        eff = list(_state(_route_cut(route, t['at'])))
        eff += t.get('extra', [])
        if t.get('solve'):   # a widget's on_solve, as if the player had just solved it (the tour doesn't enter the code)
            adv = json.load(open(JSON, encoding='utf-8'))
            if t.get('stand'):   # where the player stood to open it: the object's stand spot, before the on_solve
                obj = next(o for o in adv['objects'] if o['id'] == t['stand'])    # (round 9: the film had her at
                view = next(e['view'] for e in reversed(eff) if e['type'] == 'set_view')  # the room's arrival)
                eff = [e for e in eff if e['type'] != 'set_view'] + [{'type': 'set_view', 'view': view,
                                                                      'at': obj['walk_to'], 'walk_in': False}]
            eff += next(w for w in adv['puzzle_widgets'] if w['id'] == t['solve'])['on_solve']
        if t.get('go'):
            eff = [e for e in eff if e['type'] != 'set_view'] + [{'type': 'set_view', 'view': t['go']}]
        eff, drawn = _drawn(eff, t.get('steps', []))
        stop = {'name': t['name'], **({'kind': t['kind']} if 'kind' in t else {}), 'effects': eff}
        for k in ('steps', 'film', 'clicks', 'wait_for', 'wait_for_ms', 'wait', 'capture', 'patrols', 'advance', 'until_end_card',
                  'expect', 'dark', 'viewport'):
            if k in t:
                stop[k] = t[k]
        if drawn and 'kind' not in t:
            stop['expect'] = {**drawn, **stop.get('expect', {})}   # a stop's own expect wins (a reach afloat)
        # round 15 (the builder): a Hand or item step is played through her clicks by default, so she walks to her
        # stand spot as a player's would (a stop shot on_expect is paused and can't click: it plays on the engine)
        if 'clicks' not in stop and any(x.get('do') == 'interact' and x.get('verb') in ('hand', 'use_item')
                                        for x in stop.get('steps', [])):
            stop['clicks'] = stop.get('capture') != 'on_expect'
        stops.append(stop)
    with open(TOUR_JSON, 'w', encoding='utf-8') as f:
        json.dump(stops, f, indent=2)
        f.write('\n')
    print(f'wrote {os.path.relpath(TOUR_JSON, ROOT)}: {len(stops)} stops')


def tour(out=None):
    out = out or OUT
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), TOUR_JSON])


def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    out = out or OUT
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), ROUTE])
    tour(out)
    run(['node', 'tools/playthrough/footsteps.cjs', ID, 'launch', os.path.join(out, 'footsteps')])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])


def pack():
    # the package players download (packages/<id>.zip): voices and effects compacted, a budget so it can only shrink
    # (pack.json in the adventure folder, when there is one, holds the options instead)
    if os.path.exists(os.path.join(SCN, 'pack.json')):
        run(['node', 'tools/pack-adventure.mjs', SCN])
    else:
        run(['node', 'tools/pack-adventure.mjs', SCN, '--compact-audio', '--budget', '32.0'])   # 32.0 since round 17 (Dec 23 2026): measured 31.5 with no headroom; the voices are already mono 48 kbps and the music 128 kbps, nothing left to trim a player wouldn't hear; measured + 0.5, as before. Was: measured 29.2 MB + 1 (Dec 20 2026: the voices, the recorded score, then batch v5's first 82 takes, about 3.1 MB; 29.7 with all 96; it was 9 before any); 31.5 since Dec 22 2026: the package was already about 30.4 with batches v6-v7, and the recorded dusk cue (0.47 MB in place of a chiptune file) and beds of 40 s and more (the panel heard the 13-18 s ones repeat) add 0.6 after the hull and reef went mono 64 kbps; measured 31.0 + 0.5


ORDER = ['art', 'audio', 'adventure', 'cover', 'check', 'prove', 'tourjson', 'play', 'tour', 'pack']
ALL = ['art', 'audio', 'adventure', 'check', 'prove']

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    strict = '--strict' in args
    args = [a for a in args if a != '--strict']
    if 'all' in args:
        args = [a for a in args if a != 'all'] + ALL
    out = args.pop() if len(args) > 1 and args[-2] in ('play', 'tour') else None
    bad = [a for a in args if a not in ORDER]
    if bad:
        sys.exit(f'unknown step: {", ".join(bad)} (steps: {", ".join(ORDER)}, all)')
    for name in [n for n in ORDER if n in args]:
        print(f'\n=== {name} ===', flush=True)
        if name == 'check': check(strict)
        elif name in ('play', 'tour'): globals()[name](out)
        else: globals()[name]()
    print('\nAll steps passed.')
