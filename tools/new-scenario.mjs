#!/usr/bin/env node
// Start a new scenario package: a one-room adventure that already validates and can be won, a design doc to fill in,
// and the manifest entry, so the main menu lists it at once.
//
//   node tools/new-scenario.mjs <id> [--title "The Haunted Lighthouse"] [--generated] [--out-dir <dir>] [--force]
//
//   <id>          the folder name: lower case, digits and hyphens (scenarios/<id>/)
//   --title       the title on the menu (default: the id in title case)
//   --generated   the JSON is made by a script, not edited by hand: also writes scripts/build_scenario.py (on
//                 tools/advkit), scripts/make.py (scenario, audio, check, check --strict, prove, play, all;
//                 the same steps as Isolation's and Tilly's), scripts/make_audio.py
//                 (tools/sfx.py and tools/chiptune.py), scripts/README.md, requirements.txt and
//                 scripts/playthrough/route.json + tour.json for the shared harness in tools/playthrough/.
//                 scenario.json is then built by running build_scenario.py (Python 3 with NumPy, SciPy and Pillow).
//   --out-dir     where the scenario folder goes (default: scenarios/). The manifest is updated only if <dir> has a
//                 manifest.json (scenarios/ does); use a scratch dir to try the tool without touching the repo.
//   --force       write into an existing folder (files are overwritten)
//
// Next: node tools/validate-scenario.mjs scenarios/<id>/scenario.json, then the scenario-builder guide
// (.claude/skills/scenario-builder/SKILL.md) or ADVENTURE_BUILDER.md.
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const USAGE = 'usage: node tools/new-scenario.mjs <id> [--title "..."] [--generated] [--out-dir <dir>] [--force]';

const args = process.argv.slice(2);
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const flag = (k) => args.includes(k);
if (flag('-h') || flag('--help')) { console.log(USAGE); process.exit(0); }
const valued = new Set(['--title', '--out-dir']);
const id = args.find((a, i) => !a.startsWith('--') && !valued.has(args[i - 1]));
if (!id) { console.error(USAGE); process.exit(1); }
if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id)) { console.error(`bad id "${id}": use lower case, digits and hyphens (the-haunted-lighthouse)`); process.exit(1); }
const title = opt('--title') || id.split('-').map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');
const generated = flag('--generated');
const outRoot = path.resolve(opt('--out-dir') || path.join(ROOT, 'scenarios'));
const dir = path.join(outRoot, id);
if (fs.existsSync(dir) && fs.readdirSync(dir).length && !flag('--force')) {
  console.error(`${path.relative(process.cwd(), dir) || dir} already exists (use --force to write into it)`); process.exit(1);
}
const written = [];
const write = (rel, text) => {
  const f = path.join(dir, rel);
  fs.mkdirSync(path.dirname(f), { recursive: true });
  fs.writeFileSync(f, text);
  written.push(rel);
};
const rel = (from, to) => path.relative(from, to).split(path.sep).join('/');

// ── the starter adventure: one room, a drawer with a key, a locked door, a win ──
const scenario = {
  schema_version: '1.0',
  metadata: {
    id, title,
    description: `${title}: a one-room adventure, freshly scaffolded. Replace this with the pitch.`,
    tagline: 'One room, one locked door.',
    author: 'builder',
    difficulty: 'easy',
    estimated_minutes: 5,
    difficulty_rating: 1,
    play_time: '2–5 min',
    tags: ['escape'],
    version: '0.1',
    ...(generated ? { generated_by: 'scripts/build_scenario.py' } : {}),
  },
  setting: {
    initial_view: 'room',
    ambient_text: 'A small, quiet room. The door is shut.',
    room_style: { background_color: '#1c1a24', wall_color: '#2c2838', floor_color: '#3a2e22' },
    fallbacks: {
      look: ['Just the {object}. Nothing new.'],
      hand: ["I fiddle with the {object}. Nothing happens."],
      talk: ['The {object} has nothing to say.'],
      move: ["The {object} isn't a way out."],
      use_item: ["That doesn't do anything to the {object}."],
      combine: ["The {a} and the {b} don't go together."],
      empty: { look: ['Bare wall.'], hand: ['Nothing there to grab.'] },
      self: { look: ["That's me. Still here."] },
    },
  },
  views: [{
    id: 'room',
    name: 'The Room',
    background_key: 'room',
    objects: ['door', 'drawer'],
    hints: [
      { text: 'Look around the room. Something here must open that door.' },
      { text: 'Desks have drawers, and drawers have things in them.', when: [{ type: 'not_has_item', item: 'brass_key' }] },
      { text: 'Click the brass key in your items, then click the door.', when: [{ type: 'has_item', item: 'brass_key' }] },
    ],
  }],
  items: [{
    id: 'brass_key', name: 'Brass Key', description: 'A small brass key, warm from the drawer.', icon: 'key',
    examine: [{ verb: 'look', when: [], then: [{ type: 'message', text: 'A small brass key. It looks about the size of that door\'s lock.' }] }],
  }],
  combinations: [],
  objects: [
    {
      id: 'door', name: 'Door', description: 'A heavy wooden door with a brass lock.',
      position: { x: 640, y: 150 }, size: { width: 180, height: 420 },
      visual: { color: 'rgba(150,110,70,0.45)', label: 'Door' }, initial_state: 'locked', initially_visible: true,
      interactions: [
        { verb: 'look', when: [], then: [{ type: 'message', text: 'A heavy wooden door. The brass lock is the only shiny thing in the room.' }] },
        { verb: 'use_item', item: 'brass_key', when: [], then: [
          { type: 'message', text: 'The key turns with a satisfying clunk. The door swings open.' },
          { type: 'set_state', object: 'door', state: 'open' },
          { type: 'game_over', result: 'win', title: 'Out!', reason: 'The door swings open and fresh air rolls in. You made it out.' },
        ] },
        { verb: 'hand', when: [], then: [{ type: 'message', text: 'Locked. The keyhole is small and brass.' }] },
        { verb: 'move', when: [], then: [{ type: 'message', text: "It's locked. I'll need the key." }] },
      ],
    },
    {
      id: 'drawer', name: 'Desk Drawer', description: 'A desk drawer, slightly ajar.',
      position: { x: 160, y: 400 }, size: { width: 260, height: 120 },
      visual: { color: 'rgba(120,90,60,0.45)', label: 'Desk Drawer' }, initial_state: 'closed', initially_visible: true,
      interactions: [
        { verb: 'look', when: [{ type: 'object_state', object: 'drawer', state: 'closed' }], then: [{ type: 'message', text: 'A desk drawer, open a crack. Something glints inside.' }] },
        { verb: 'look', when: [], then: [{ type: 'message', text: 'An empty drawer.' }] },
        { verb: 'hand', when: [{ type: 'object_state', object: 'drawer', state: 'closed' }], then: [
          { type: 'message', text: 'I slide the drawer open. A small brass key! Mine now.' },
          { type: 'add_item', item: 'brass_key' },
          { type: 'set_state', object: 'drawer', state: 'open' },
        ] },
        { verb: 'hand', when: [], then: [{ type: 'message', text: "Empty. I already took the key." }] },
      ],
    },
  ],
};
const scenarioText = JSON.stringify(scenario, null, 2) + '\n';

// ── design.md ──
write('design.md', `# ${title}: design

Scaffolded by \`tools/new-scenario.mjs\`. Replace each section; the agent guide
(\`.claude/skills/scenario-builder/SKILL.md\`) says what goes in each.

## Pitch

One or two sentences: who the hero is, where they are, what they want, what stands in the way.

## Rooms

| View | What's there | Exits |
| --- | --- | --- |
| \`room\` | the door (locked), the desk drawer (the key) | the door, once unlocked (the win) |

## Puzzle chain

1. Hand the **desk drawer**: the **brass key**.
2. Use the **brass key** on the **door**: the win.

## Items

| Item | Where | Used on |
| --- | --- | --- |
| \`brass_key\` | the desk drawer | the door |

## Deaths

None yet. Every death needs a warning first, and Undo.

## Art

No paintings yet: each object is drawn as a labelled box, so the game is playable now. Background prompts, sprites
and icons: \`docs/ART_GUIDE.md\`.

## Sound and voices

${generated ? 'Stand-in sounds and music come from `scripts/make_audio.py` (`tools/sfx.py`, `tools/chiptune.py`).' : 'None yet. See the agent guide, "Sound and Voices".'}

## Proof

\`node tools/validate-scenario.mjs scenarios/${id}/scenario.json\`: 0 errors.
\`node tools/softlock-search.mjs scenarios/${id}/scenario.json --goal win\`: 0 soft-locked.
`);

// ── the generated package ──
if (generated) {
  const scripts = path.join(dir, 'scripts');
  const rootRel = rel(scripts, ROOT);
  write('scripts/build_scenario.py', `#!/usr/bin/env python3
"""${title}: scenario.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py scenario check      (from scenarios/${id}/)

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/item() build objects and items, write_json() writes the canonical format.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, ${JSON.stringify(rootRel)}))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
from advkit.scenario import *

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'scenario.json')

drawer_closed = ST('drawer', 'closed')

objects = [
    obj('door', 'Door', 'A heavy wooden door with a brass lock.', 640, 150, 180, 420, [
        I('look', M("A heavy wooden door. The brass lock is the only shiny thing in the room.")),
        I('use_item', [M('The key turns with a satisfying clunk. The door swings open.'), SS('door', 'open'),
                       WIN('Out!', 'The door swings open and fresh air rolls in. You made it out.')], item='brass_key'),
        I('hand', M('Locked. The keyhole is small and brass.')),
        I('move', M("It's locked. I'll need the key.")),
    ], state='locked', color='rgba(150,110,70,0.45)'),
    obj('drawer', 'Desk Drawer', 'A desk drawer, slightly ajar.', 160, 400, 260, 120, [
        I('look', M('A desk drawer, open a crack. Something glints inside.'), [drawer_closed]),
        I('look', M('An empty drawer.')),
        I('hand', [M('I slide the drawer open. A small brass key! Mine now.'), ADD('brass_key'), SS('drawer', 'open')], [drawer_closed]),
        I('hand', M('Empty. I already took the key.')),
    ], state='closed', color='rgba(120,90,60,0.45)'),
]

items = [
    item('brass_key', 'Brass Key', 'A small brass key, warm from the drawer.',
         "A small brass key. It looks about the size of that door's lock.", icon='key'),
]

scenario = {
    'schema_version': '1.0',
    'metadata': ${pyDict(scenario.metadata, 4)},
    'setting': ${pyDict(scenario.setting, 4)},
    'views': [{
        'id': 'room', 'name': 'The Room', 'background_key': 'room', 'objects': [o['id'] for o in objects],
        'hints': [
            H('Look around the room. Something here must open that door.'),
            H('Desks have drawers, and drawers have things in them.', [NHAS('brass_key')]),
            H('Click the brass key in your items, then click the door.', [HAS('brass_key')]),
        ],
    }],
    'items': items,
    'combinations': [],
    'objects': objects,
}

if __name__ == '__main__':
    write_json(scenario, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(scenario['views'])} views, {len(objects)} objects, {len(items)} items")
`);
  write('scripts/make.py', `#!/usr/bin/env python3
"""${title}: rebuild, check and play it in one command (Isolation's make.py, cut down).

    python3 scenarios/${id}/scripts/make.py scenario         # scenario.json from scripts/build_scenario.py
    python3 scenarios/${id}/scripts/make.py audio            # stand-in sounds and music (scripts/make_audio.py)
    python3 scenarios/${id}/scripts/make.py check            # the validator (0 errors expected)
    python3 scenarios/${id}/scripts/make.py check --strict   # also: does the committed scenario.json match the script?
    python3 scenarios/${id}/scripts/make.py prove            # the soft-lock search to the win (seconds for one room)
    python3 scenarios/${id}/scripts/make.py play [dir]       # playthrough, tour, audio facts, every line (dev server running)
    python3 scenarios/${id}/scripts/make.py all              # scenario, audio, check, prove

Steps run in this order whatever order you name them in. Run from anywhere.
"""
import difflib, os, subprocess, sys, tempfile

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(SCRIPTS)
HERE = SCRIPTS
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, ${JSON.stringify(rootRel)}))
ROOT = _engine_root()   # the Adventure Engine checkout
JSON = os.path.join(SCN, 'scenario.json')
ID = ${JSON.stringify(id)}

def run(cmd, cwd=ROOT):
    print(f'\\n$ {" ".join(cmd)}', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)

def scenario():
    run([sys.executable, os.path.join(SCRIPTS, 'build_scenario.py'), JSON])

def audio():
    run([sys.executable, os.path.join(SCRIPTS, 'make_audio.py')], SCN)

def check(strict=False):
    run(['node', 'tools/validate-scenario.mjs', JSON])
    if strict:
        with tempfile.TemporaryDirectory() as tmp:
            t = os.path.join(tmp, 'scenario.json')
            run([sys.executable, os.path.join(SCRIPTS, 'build_scenario.py'), t])
            a, b = open(JSON, encoding='utf-8').read(), open(t, encoding='utf-8').read()
            if a != b:
                print('\\nDRIFT: scenario.json is not what build_scenario.py makes (edit the script, then \`make.py scenario\`):')
                for line in list(difflib.unified_diff(a.splitlines(), b.splitlines(), 'committed', 'rebuilt', n=0, lineterm=''))[:20]:
                    print('  ' + line[:150])
                sys.exit(1)
            print('\\nNo drift: scenario.json matches build_scenario.py.')

def prove():
    # a win that types a keypad code proves nothing about its clue: the search prints a note; prove the clue's flag too
    run(['node', 'tools/softlock-search.mjs', JSON, '--goal', 'win'])

def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in scenarios/ for the dev server to serve it
    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json')])
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json')])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])

ORDER = ['scenario', 'audio', 'check', 'prove', 'play']
ALL = ['scenario', 'audio', 'check', 'prove']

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
        print(f'\\n=== {name} ===', flush=True)
        if name == 'check': check(strict)
        elif name == 'play': play(out)
        else: globals()[name]()
    print('\\nAll steps passed.')
`);
  write('scripts/make_audio.py', `#!/usr/bin/env python3
"""${title}: stand-in sounds and music from code (tools/sfx.py recipes, tools/chiptune.py songs). Run from anywhere:

    python3 scenarios/${id}/scripts/make_audio.py

Writes audio/*.mp3, mastered to the project's levels (effects -18 LUFS, room beds -30, music about -22).
To use them, add them to scripts/build_scenario.py: setting.sounds, a view's ambient_audio, setting.music.
Needs NumPy and ffmpeg.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SCN = os.path.dirname(HERE)
def _engine_root():
    """The Adventure Engine checkout: ADVENTURE_ENGINE, else the nearest folder up from here with tools/advkit,
    else where it was when this scenario was scaffolded."""
    if os.environ.get('ADVENTURE_ENGINE'):
        return os.environ['ADVENTURE_ENGINE']
    d = HERE
    while os.path.dirname(d) != d:
        if os.path.isdir(os.path.join(d, 'tools', 'advkit')):
            return d
        d = os.path.dirname(d)
    return os.path.normpath(os.path.join(HERE, ${JSON.stringify(rootRel)}))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))
import sfx, chiptune

A = os.path.join(SCN, 'audio')
os.makedirs(A, exist_ok=True)

# effects: a key turning in the lock, the drawer sliding
sfx.save(sfx.clank(pitch=1.4, secs=0.5), os.path.join(A, 'key_turn.mp3'), lufs=-18)
sfx.save(sfx.rasp(strokes=2, rate=3.0), os.path.join(A, 'drawer.mp3'), lufs=-20)

# a room bed: a low hum with a drip now and then (a 30 s loop)
bed = sfx.bed(30, [sfx.hum(30, 110, 0.2), sfx.at(sfx.drip(), 9.0, 30, gain=0.5), sfx.at(sfx.drip(1.2), 21.5, 30, gain=0.4)])
sfx.save(bed, os.path.join(A, 'ambient_room.mp3'), lufs=-30, loop=True)

# music: a short looping tune (see tools/chiptune.py for the song format and the voices)
song = {
    'tempo': 84, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.8, 'notes': 'A2:2 E2:2 F2:2 E2:2'},
        {'voice': 'pad', 'volume': 0.35, 'notes': 'A3+C4+E4:4 F3+A3+C4:2 E3+G#3+B3:2'},
    ],
}
secs = chiptune.write(song, os.path.join(A, 'music_room.mp3'))
print(f'wrote audio/: key_turn, drawer, ambient_room, music_room ({secs:.1f} s)')
`);
  write('scripts/README.md', `# ${title}: build scripts

\`scenario.json\` is generated: **edit \`build_scenario.py\`, never the JSON.** It is written with tools/advkit
(\`tools/advkit/README.md\`). Isolation's \`scenarios/isolation/scripts/README.md\` is the full-size example.

| Command | What it does |
| --- | --- |
| \`python3 scripts/make.py scenario\` | rebuilds \`scenario.json\` from \`build_scenario.py\` |
| \`python3 scripts/make.py audio\` | stand-in sounds and music from \`make_audio.py\` (\`tools/sfx.py\`, \`tools/chiptune.py\`) |
| \`python3 scripts/make.py check\` | the validator (0 errors expected) |
| \`python3 scripts/make.py check --strict\` | also rebuilds \`scenario.json\` in a temp dir and fails if the committed one differs |
| \`python3 scripts/make.py prove\` | the soft-lock search to the win (a win that types a keypad code gets a note: prove the clue's flag too) |
| \`python3 scripts/make.py play [dir]\` | with the dev server running: plays \`playthrough/route.json\`, takes \`playthrough/tour.json\`, lists the audio and every line, writes the walkthrough (the shared harness, \`tools/playthrough/README.md\`) |
| \`python3 scripts/make.py all\` | scenario, audio, check, prove |

Every script, what it reads and what it writes (add a row for each art or sound script you write):

| Script | Reads | Writes |
| --- | --- | --- |
| \`build_scenario.py\` | the numbers the art scripts print | \`scenario.json\` (built on \`tools/advkit\`) |
| \`make_audio.py\` | nothing (recipes in code) | \`audio/*.mp3\`: stand-in effects, room bed and music |
| \`make.py\` | | runs the steps above |
| \`playthrough/\` | \`route.json\`, \`tour.json\` | thin wrappers over the shared \`tools/playthrough/\` harness (see its README) |

Install: \`pip install -r requirements.txt\`, plus ffmpeg, Node 20+ and (for \`play\`) Playwright with Chromium.
`);
  write('requirements.txt', `# Python packages for this scenario's scripts (tools/advkit, tools/sfx.py, tools/chiptune.py). Also needed:
#   ffmpeg (audio), Node 20+ (validator, soft-lock search, playthrough), Playwright with Chromium (make.py play)
numpy>=1.26
scipy>=1.11
Pillow>=10.0
`);
  write('scripts/playthrough/route.json', JSON.stringify([
    { do: 'note', text: 'The room' },
    { do: 'interact', obj: 'door', verb: 'look' },
    { do: 'interact', obj: 'door', verb: 'hand' },
    { do: 'interact', obj: 'drawer', verb: 'look' },
    { do: 'interact', obj: 'drawer', verb: 'hand' },
    { do: 'examine', item: 'brass_key' },
    { do: 'interact', obj: 'door', verb: 'use_item', item: 'brass_key', wait: 1500 },
  ], null, 2) + '\n');
  write('scripts/playthrough/tour.json', JSON.stringify([
    { name: 'room-start', effects: [{ type: 'set_view', view: 'room' }] },
    { name: 'room-drawer-open', effects: [{ type: 'set_view', view: 'room' }], steps: [{ do: 'interact', obj: 'drawer', verb: 'hand' }] },
    { name: 'win', effects: [{ type: 'add_item', item: 'brass_key' }], steps: [{ do: 'interact', obj: 'door', verb: 'use_item', item: 'brass_key' }], wait: 2500 },
  ], null, 2) + '\n');
  try {
    execFileSync(process.env.PYTHON || 'python3', [path.join(scripts, 'build_scenario.py')], { stdio: 'inherit' });
    written.push('scenario.json (from scripts/build_scenario.py)');
  } catch {
    console.error('build_scenario.py failed (Python 3 with NumPy, SciPy and Pillow needed for tools/advkit): wrote the template scenario.json instead');
    write('scenario.json', scenarioText);
  }
} else {
  write('scenario.json', scenarioText);
}

// ── the manifest ──
const manifest = path.join(outRoot, 'manifest.json');
if (fs.existsSync(manifest)) {
  const list = JSON.parse(fs.readFileSync(manifest, 'utf8'));
  if (!list.includes(id)) {
    list.push(id);
    fs.writeFileSync(manifest, JSON.stringify(list, null, 2) + '\n');
    written.push(`../manifest.json (added "${id}")`);
  }
}

const shown = rel(process.cwd(), dir) || '.';
console.log(`\nScaffolded ${title} in ${shown}/:\n  ${written.join('\n  ')}`);
console.log(`\nNext:\n  node ${rel(process.cwd(), path.join(ROOT, 'tools/validate-scenario.mjs'))} ${shown}/scenario.json`);
if (generated) console.log(`  python3 ${shown}/scripts/make.py all            # edit scripts/build_scenario.py, then: make.py scenario check prove`);
console.log('  Then read .claude/skills/scenario-builder/SKILL.md (agents) or ADVENTURE_BUILDER.md (people).');

// a Python dict literal from JSON-able data (for the generator's metadata and setting)
function pyDict(v, indent) {
  const json = JSON.stringify(v, null, 4).split('\n').map((l, i) => (i ? ' '.repeat(indent) + l : l)).join('\n');
  return json.replace(/\btrue\b/g, 'True').replace(/\bfalse\b/g, 'False').replace(/\bnull\b/g, 'None');
}
