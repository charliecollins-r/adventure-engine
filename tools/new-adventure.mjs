#!/usr/bin/env node
// Start a new adventure package: a one-room adventure that already validates and can be won, a design doc to fill in,
// and the manifest entry, so the main menu lists it at once.
//
//   node tools/new-adventure.mjs <id> [--title "The Haunted Lighthouse"] [--template plain|showcase] [--out-dir <dir>] [--force]
//                                    [--audience young|all] [--prompt "the builder's one-line ask"] [--hero "who the hero is"]
//                                    [--pronouns he|she|they] [--voice "how the hero sounds"] [--speaker "Name=how they sound"]...
//                                    [--author "Your Name"] [--locale en-US|en-GB]
//
//   <id>          the folder name: lower case, digits and hyphens (adventures/<id>/)
//   --title       the title on the menu (default: the id in title case)
//   --template showcase   (or --generated, the same) a showcase generator, not just a JSON (where Tilly ended, not from scratch): also writes
//                 scripts/build_adventure.py (on tools/advkit, with Tilly's conventions: LINE, THEN, pocket, a score
//                 that check_score() proves, check_views()), scripts/make.py (art, audio, adventure, check,
//                 check --strict, prove, runbook, play, pack, all; Tilly's steps), scripts/make_audio.py
//                 (tools/sfx.py and tools/chiptune.py), scripts/runbook.json (the owner's asks, starting with the
//                 room's painting: tools/advkit/runbook.py), scripts/voice_takes.json (tools/advkit/voice.py),
//                 pack.json, scripts/README.md (check --strict fails if a script is missing from it),
//                 requirements.txt and scripts/playthrough/route.json + tour.json (with expects) for the shared
//                 harness in tools/playthrough/. It also passes every machine-checked row of the Showcase Recipe
//                 (validate-adventure.mjs --showcase) but the cover video, on stand-ins made by code until the real
//                 art and voices arrive: a hero (advkit.sprites.standin_hero: idle, a six-frame walk on the standard
//                 cycle, four talking mouths; scripts/build_standins.py), a flat room in the painting's layout, a floor
//                 from its mask (advkit.floors; scripts/build_floors.py), setting.wake and a spoken opening (a sequence
//                 on each voice; the lines in scripts/lines.py, murmured stand-ins in audio/voice/standin/), chimes,
//                 footsteps and music (make_audio.py), a walk-out through the door before the win (traverse), look
//                 ranges, the card (credits, made_by, made_prompt, audience) and its cover (scripts/build_cover.py).
//                 runbook.json asks the owner for each real piece: the room, the hero's idle, walk (with the
//                 advkit.refs.walk_guide stick-leg guide), talk and a pose (true-size references), the key's icon and
//                 the voices. adventure.json is built by running the scripts (Python 3 with NumPy, SciPy, Pillow and
//                 OpenCV, and ffmpeg); it validates, the soft-lock search wins it, and play.cjs wins it.
//   --audience    young, or all (the default; "general" is the same): metadata.audience (young: the validator holds
//                 it to the kids' rules, and the scaffold turns on simple_verbs and bigger subtitles)
//   --prompt      the builder's ask, on the card as metadata.made_prompt (default: a one-room adventure called <title>)
//   --hero        who the hero is, written into the runbook's art and voice prompts (default: a young adventurer)
//   --pronouns    he, she or they (the default): the hero's pronouns in every prompt, stage note and comment the
//                 template writes ("they stand", "their arms"); match it to --hero
//   --voice       how the hero sounds, for the runbook's voice steps (default: made from --hero's first words and
//                 --audience: "the hero, a young adventurer of about twenty: warm and curious, quietly wry, ...")
//   --speaker     "Name=how they sound", once per other character who speaks (lines with speaker "Name"): scripts/
//                 lines.py's SPEAKERS lists them with the hero, and runbook.json gets a voice step for each (the
//                 generator refuses a speaker with no step; make.py check runs advkit.runbook --coverage)
//   --author      metadata.author, the card's "By …" when there is no made_by (default: none)
//   --locale      en-US (the default) or en-GB: metadata.lint.locale, the spelling the validator holds every line to
//   --template plain      (the default) the JSON, design doc and manifest entry only, with a placeholder painting
//                 (backgrounds/room.png, "Replace me", made with ImageMagick) as the room and the card's cover
//   --out-dir     where the adventure folder goes (default: adventures/). The manifest is updated only if <dir> has a
//                 manifest.json (adventures/ does); use a scratch dir to try the tool without touching the repo.
//   --force       write into an existing folder (files are overwritten)
//
// Next: node tools/validate-adventure.mjs adventures/<id>/adventure.json, then the adventure-builder guide
// (.claude/skills/adventure-builder/SKILL.md) or ADVENTURE_BUILDER.md.
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const USAGE = 'usage: node tools/new-adventure.mjs <id> [--title "..."] [--template plain|showcase] [--generated] [--out-dir <dir>] [--force] [--audience young|all] [--prompt "..."] [--hero "..."] [--pronouns he|she|they] [--voice "..."] [--speaker "Name=voice"]... [--author "..."] [--locale en-US|en-GB]';

const args = process.argv.slice(2);
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const flag = (k) => args.includes(k);
if (flag('-h') || flag('--help')) { console.log(USAGE); process.exit(0); }
const valued = new Set(['--title', '--out-dir', '--template', '--audience', '--prompt', '--hero', '--pronouns', '--voice', '--speaker', '--author', '--locale']);
const id = args.find((a, i) => !a.startsWith('--') && !valued.has(args[i - 1]));
if (!id) { console.error(USAGE); process.exit(1); }
if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id) || id.length < 2 || id.length > 48) { console.error(`bad id "${id}": use 2-48 lower-case letters, digits and single hyphens (the-haunted-lighthouse)`); process.exit(1); }
const title = opt('--title') || id.split('-').map((w) => w[0].toUpperCase() + w.slice(1)).join(' ');
const template = opt('--template') || (flag('--generated') ? 'showcase' : 'plain');
if (!['plain', 'showcase'].includes(template)) { console.error(`unknown --template "${template}": plain or showcase`); process.exit(1); }
const generated = template === 'showcase';
const audience = { general: 'all' }[opt('--audience')] || opt('--audience') || 'all';
if (!['young', 'all'].includes(audience)) { console.error(`unknown --audience "${opt('--audience')}": young or all (general)`); process.exit(1); }
const author = opt('--author');
const locale = opt('--locale') || 'en-US';
if (!['en-US', 'en-GB'].includes(locale)) { console.error(`unknown --locale "${locale}": en-US or en-GB`); process.exit(1); }
const madePrompt = opt('--prompt') || `A one-room adventure called ${title}: find the way out of a locked room.`;
const hero = opt('--hero') || 'a young adventurer of about twenty with short brown hair, a plain rust-red wool tunic belted at the waist, brown trousers and dark brown boots';
// the hero's pronouns for every sentence the template writes; vb() picks the verb that agrees ("he stands", "they stand")
const PRONOUNS = {
  he: { he: 'he', him: 'him', his: 'his', himself: 'himself' },
  she: { he: 'she', him: 'her', his: 'her', himself: 'herself' },
  they: { he: 'they', him: 'them', his: 'their', himself: 'themselves' },
};
const pronouns = opt('--pronouns') || 'they';
if (!PRONOUNS[pronouns]) { console.error(`unknown --pronouns "${pronouns}": he, she or they`); process.exit(1); }
const PR = { ...PRONOUNS[pronouns], His: PRONOUNS[pronouns].his[0].toUpperCase() + PRONOUNS[pronouns].his.slice(1) };
const vb = (one, many) => (pronouns === 'they' ? many : one);
// the hero's voice for the runbook's voice steps: --voice, else who --hero says the hero is (its first words, before the
// clothes) in the tone the audience wants
const heroWho = hero.split(/,|;| with | wearing | in a | in an /)[0].trim();
const heroVoice = opt('--voice') || (audience === 'young'
  ? `the hero, ${heroWho}: bright, warm and playful, clear enough for a young child to follow`
  : `the hero, ${heroWho}: warm and curious, quietly wry, speaking to ${PR.himself}`);
// every other character who speaks: --speaker "Name=voice", once each (their lines carry speaker "Name")
const speakers = args.flatMap((a, i) => (a === '--speaker' && args[i + 1] ? [args[i + 1]] : [])).map((x) => {
  const k = x.indexOf('=');
  if (k <= 0 || !x.slice(k + 1).trim()) { console.error(`--speaker "${x}": give it as "Name=how they sound"`); process.exit(1); }
  return { name: x.slice(0, k).trim(), voice: x.slice(k + 1).trim() };
});
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '');
const outRoot = path.resolve(opt('--out-dir') || path.join(ROOT, 'adventures'));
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
const adventure = {
  schema_version: '1.0',
  metadata: {
    id, title,
    description: `${title}: a one-room adventure, freshly scaffolded. Replace this with the pitch.`,
    tagline: 'One room, one locked door.',
    ...(author ? { author } : {}),
    difficulty: 'easy',
    estimated_minutes: 5,
    difficulty_rating: 1,
    play_time: '2–5 min',
    tags: ['escape'],
    version: '0.1',
    // a fresh scaffold is not a finished game: the Play grid lists it last with the badge (delete both when it's ready)
    status: 'under_construction',
    status_note: 'Just started: one room, stand-in art.',
    lint: { locale },
    ...(generated ? { generated_by: 'scripts/build_adventure.py' } : {}),
  },
  setting: {
    initial_view: 'room',
    ambient_text: 'A small, quiet room. The door is shut.',
    room_style: { background_color: '#1c1a24', wall_color: '#2c2838', floor_color: '#3a2e22' },
    // no {object} or {item} in them: a templated line can never be recorded, and these are the clicks a player
    // makes most (ADVENTURE_SCHEMA → fallbacks)
    fallbacks: {
      look: ['Nothing new there.', 'I look again. Still nothing.'],
      hand: ['I give it a try. Nothing happens.', "It won't do anything for me."],
      talk: ["No answer. I didn't really expect one."],
      move: ["That's not a way out."],
      use_item: ["That doesn't do anything here.", 'No, that does nothing.'],
      combine: ["Those two don't go together."],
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
    id: 'brass_key', name: 'Brass Key', description: 'Still warm from the drawer. Something in here has a lock this small.', icon: 'key',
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
const adventureText = JSON.stringify(adventure, null, 2) + '\n';
// the showcase card: who made it and from what ask, who it is for, the credits (the stand-ins are made here)
const showMeta = {
  ...adventure.metadata, audience, made_by: 'an AI agent, plus some human love', made_prompt: madePrompt, rooms: 1,
  credits: 'Stand-in art, sounds, music and voices made by code for this game (tools/advkit, tools/sfx.py, tools/chiptune.py), replaced as the real ones arrive.',
};

// ── design.md ──
write('design.md', `# ${title}: design

Scaffolded by \`tools/new-adventure.mjs\`. Replace each section; the agent guide
(\`.claude/skills/adventure-builder/SKILL.md\`) says what goes in each.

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

${audience === 'young'
    ? 'None, ever: this game is for young players (metadata.audience "young"), and the validator errors on a game_over that loses. A wrong move gets a funny, harmless answer instead.'
    : 'None yet. Every death needs a warning first (a line, a sound or a sign the player can read in time), its own sound and card, and Undo.'}

## Hero

${generated ? `${hero[0].toUpperCase()}${hero.slice(1)}. Voice: ${heroVoice}. Until the owner's sheets arrive ${PR.he} ${vb('is', 'are')} a plain stand-in drawn by code (\`scripts/build_standins.py\`); \`scripts/runbook.json\` asks for the idle, walk, talk and pose sheets.` : 'Not yet: the game is played without a visible hero. See the agent guide, "Character Sprite".'}

## Art

${generated ? 'The room is a flat stand-in in the layout the painting prompt asks for (`scripts/build_standins.py`), so the game is playable now.' : 'No paintings yet: each object is drawn as a labelled box, so the game is playable now.'} Background prompts, sprites
and icons: \`docs/ART_GUIDE.md\`.${generated ? ` Every ask of the owner is a step in \`scripts/runbook.json\` (\`make.py runbook\`).` : ''}

Each room's prompt lives here. Once a painting is approved, rewrite its prompt to describe what was painted (the
number of buttons, which colours, where things stand): this doc is the next builder's template, and the script, the
hotspots and the prompt must all tell the same story.

## Sound and voices

${generated ? 'Stand-in sounds and music come from `scripts/make_audio.py` (`tools/sfx.py`, `tools/chiptune.py`).' : 'None yet. See the agent guide, "Sound and Voices".'}

## Proof

\`node tools/validate-adventure.mjs adventures/${id}/adventure.json\`: 0 errors.
\`node tools/softlock-search.mjs adventures/${id}/adventure.json --goal win\`: 0 soft-locked.
`);

// ── the generated package ──
if (generated) {
  const scripts = path.join(dir, 'scripts');
  const rootRel = rel(scripts, ROOT);
  // every script finds the engine checkout the same way (moved, copied or packed with the engine beside it)
  const ENGINE = `HERE = os.path.dirname(os.path.abspath(__file__))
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
    return os.path.normpath(os.path.join(HERE, ${JSON.stringify(rootRel)}))
sys.path.insert(0, os.path.join(_engine_root(), 'tools'))`;
  const young = audience === 'young';

  // ── the hero's voiced lines: one place, read by the generator (the lines), make_audio.py (their stand-in
  // murmurs) and checked against runbook.json's voice step (the takes the owner records) ──
  const OPENING = [
    ['intro_1', 'Okay. One small room, one locked door, and me.'],
    ['intro_2', 'Somebody locked me in. There has to be a key in here somewhere.'],
    ['intro_3', 'Right. A proper look around, then.'],
  ];
  const PAYOFF = [['drawer_key', 'I slide the drawer open. A small brass key! Mine now.'],
    ['door_opens', 'The key turns with a clunk, and the door swings open.']];
  const WIN_LINE = "I'm out! Fresh air at last, and that little brass key still warm in my pocket.";
  // the win card remembers how the player did it: one part shown by condition, each said in turn (voice_parts)
  const EPILOGUE = [['win_rattled', 'tried_door', 'Next time I check the drawer before I rattle the door.'],
    ['win_straight', null, 'Straight to the drawer, like I had done it a hundred times.']];
  write('scripts/lines.py', `"""${title}: the hero's voiced lines, by clip. build_adventure.py says them, make_audio.py makes a stand-in
murmur for each (audio/voice/standin/<clip>.mp3, so the opening and the win are paced and heard before the real
takes exist), and build_adventure.py checks that scripts/runbook.json's hero_voice step asks for exactly these words.
Reword a line here AND in that step; its recording (audio/voice/<clip>.mp3, by exact text) then goes silent until the
new take is installed.
"""
STANDIN_DIR = 'audio/voice/standin'

# the opening: said beat by beat as the room fades in (a sequence whose beats wait for each voice)
OPENING = [
${OPENING.map(([c, t]) => `    (${JSON.stringify(c)}, ${JSON.stringify(t)}),`).join('\n')}
]

# the payoffs: the lines said where points are scored
DRAWER_KEY = ${JSON.stringify(PAYOFF[0][1])}
DOOR_OPENS = ${JSON.stringify(PAYOFF[1][1])}

# the win card's line, in the hero's own words (Ground Rule 15: titled, voiced, first person)
WIN_LINE = ${JSON.stringify(WIN_LINE)}

# the card's epilogue: one part by what the player did (clip, the flag that shows it or None for the other, words)
EPILOGUE = [
${EPILOGUE.map(([c, f, t]) => `    (${JSON.stringify(c)}, ${f ? JSON.stringify(f) : 'None'}, ${JSON.stringify(t)}),`).join('\n')}
]

STANDIN = dict(OPENING + [('drawer_key', DRAWER_KEY), ('door_opens', DOOR_OPENS), ('win', WIN_LINE)]
               + [(c, t) for c, _, t in EPILOGUE])

# Everyone who speaks, by the \`speaker\` their lines carry ("hero": the hero's lines, which carry none), and how they
# sound. runbook.json needs a voice step for each (its "speaker"; build_adventure.py refuses one without), and
# make.py check lists any speaker with silent lines and no step (tools/advkit/runbook.py --coverage). Add a character
# here and a step there together.
SPEAKERS = ${pyDict(Object.fromEntries([['hero', heroVoice], ...speakers.map((s) => [s.name, s.voice])]), 0)}
`);

  write('scripts/build_adventure.py', `#!/usr/bin/env python3
"""${title}: adventure.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py adventure check      (from adventures/${id}/)

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/item() build objects and items, write_json() writes the canonical format.

What the showcase recipe needs is here from the start, on stand-ins until the real art and voices arrive:
the hero (sprites/standin/, advkit.sprites.standin_hero: idle, a walk on the standard cycle, four talking mouths;
real sheets named in sprites/hero.json replace them set by set), the floor (backgrounds/floor_masks/room.png, traced
with advkit.floors), the wake and a spoken opening (lines.py, a sequence on each voice), the chimes, footsteps and
music (make_audio.py), a walk-out through the door before the win, look ranges, the card and its cover.
"""
import os, sys
${ENGINE}
import json
from advkit.adventure import *
from advkit import voice as voicekit, floors, walk
from lines import OPENING, DRAWER_KEY, DOOR_OPENS, WIN_LINE, EPILOGUE, STANDIN, STANDIN_DIR, SPEAKERS

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SCN, 'adventure.json')

# Recorded lines are attached by exact text (audio/voice/voices.json, written by \`make.py audio\` from
# scripts/voice_takes.json): a reworded line simply goes silent until it is re-recorded.
VOICE_MAP = os.path.join(SCN, 'audio', 'voice', 'voices.json')
VOICES = json.load(open(VOICE_MAP, encoding='utf-8')) if os.path.exists(VOICE_MAP) else {}

# Never ship a silent game: make_audio.py's stand-ins (make.py audio) are wired in as soon as they exist; real
# recordings replace them file by file under the same names.
def have(rel):
    return os.path.exists(os.path.join(SCN, rel))
def SFX(rel):
    return [SOUND(rel)] if have(rel) else []

def V(clip, text):
    """A line's voice: its recording (voices.json, by exact text), else the stand-in murmur make_audio.py made for
    it (audio/voice/standin/<clip>.mp3), else none."""
    if text in VOICES:
        return VOICES[text]
    rel = f'{STANDIN_DIR}/{clip}.mp3'
    return rel if have(rel) else None

def SAY(text, clip=None, lock=False):
    """A line in the hero's voice. clip= one of lines.py's lines: it is voiced by its recording or its stand-in.
    lock=True keeps clicks off the picture while it plays (a line the player must hear)."""
    v = V(clip, text) if clip else None
    d = M(text, voice=v) if v else M(text)
    if lock:
        d['lock_input'] = True
    return d

def AFTER_SAID(line, *effects):
    """The line, then \`effects\` once it has been said (advkit THEN: after its recording, else its reading time).
    Never a delay timed to a clip."""
    return THEN(line, *effects, voices=VOICES)

def check_runbook_lines():
    """scripts/runbook.json's hero_voice step must ask for exactly lines.py's words (until it is done), and every
    speaker in lines.py's SPEAKERS must have a voice step (its "speaker"; the hero's: hero_voice)."""
    rb = json.load(open(os.path.join(HERE, 'runbook.json'), encoding='utf-8'))
    voiced = {s.get('speaker') or 'hero' for s in rb['steps'] if s.get('kind') in ('voice', 'unvoiced')}
    missing = [n for n in SPEAKERS if n not in voiced]
    if missing:
        sys.exit(f'runbook.json has no voice step for {", ".join(missing)} (lines.py SPEAKERS): add one '
                 '({"kind": "unvoiced", "speaker": <name>, "voice": <how they sound>, ...}) with the character')
    st = next((s for s in rb['steps'] if s['id'] == 'hero_voice'), None)
    if st is None or (st.get('done_when') and have(st['done_when'])):
        return
    asked = {l['clip']: l['text'] for l in st['lines']}
    if asked != STANDIN:
        sys.exit('runbook.json hero_voice asks for other words than lines.py: change both together')

# ── the room ─────────────────────────────────────────────────────────────────────────────────────────────────────
# The painting (backgrounds/room.webp, runbook step room_painting) or, until it exists, the stand-in that
# build_standins.py draws with the same layout. The floor is traced from its mask (build_floors.py), rule 16.
PAINTING = 'backgrounds/room.webp' if have('backgrounds/room.webp') else 'backgrounds/standin/room.png'
FLOOR_MASK = 'backgrounds/floor_masks/room.png'
# 14 units in from the painted floor front and back; sideways about half ${PR.his} stance
walk_area = floors.walk_area_from_mask(os.path.join(SCN, FLOOR_MASK), inset=(22, 14))

# ── the hero ─────────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/standin/hero.json is the stand-in build_standins.py draws (advkit.sprites.standin_hero). As the real sheets
# arrive (runbook.json, the hero_* steps), the script that keys them writes sprites/hero.json:
#   {"sets": {"walk": {"file": "sprites/hero_walk.png", "frame_width": .., "frame_height": .., "columns": 6,
#                      "stride_px": ..}}}
# and every set it names replaces the stand-in's. Each set is sized to HERO_PX on screen whatever its frame size.
HERO_PX = 200          # ${PR.his} height in the 960x540 viewport: about 0.7 of the door
def hero_sets():
    st = json.load(open(os.path.join(SCN, 'sprites', 'standin', 'hero.json'), encoding='utf-8'))
    sets = {k: {'file': f"sprites/standin/{st['files'][k]}", 'frame_width': st['frame_width'],
                'frame_height': st['frame_height'], 'columns': st['columns'][k]} for k in ('idle', 'walk', 'talk')}
    sets['walk']['stride_px'] = st['stride_px']
    if have('sprites/hero.json'):
        sets.update(json.load(open(os.path.join(SCN, 'sprites', 'hero.json'), encoding='utf-8')).get('sets', {}))
    return sets
HERO = hero_sets()
def hero_set(k, **kw):
    s = HERO[k]
    return {'file': s['file'], 'columns': s['columns'], 'rows': 1, **kw, 'frame_width': s['frame_width'],
            'frame_height': s['frame_height'], 'scale': round(HERO_PX / s['frame_height'], 4)}
# Pace first (about 9 s across the screen), then the legs: the frame rate that keeps the planted foot still for the
# drawn stride (advkit.walk; the agent guide, "Walking: the standard method"). Steps play on frames 0 and columns/2.
W_ = HERO['walk']
PACE = walk.numbers(W_['stride_px'] * HERO_PX / W_['frame_height'], columns=W_['columns'], seconds_across=9.0)
STEPS = [f'audio/steps/wood_step_{i}.mp3' for i in range(1, 7)]
character = {
    'sprite_sets': {
        'idle': hero_set('idle', frame_rate=2, directions=['down'], talk='talk'),
        'walk': hero_set('walk', frame_rate=PACE['frame_rate'], directions=['right']),
        'talk': hero_set('talk', frame_rate=0, directions=['down']),   # four mouths the voice drives
    },
    **{k: hero_set('idle')[k] for k in ('frame_width', 'frame_height', 'scale')},
    'shadow': {'width': 50, 'height': 10, 'color': 'rgba(30,20,25,0.7)', 'opacity': 0.8, 'offset_y': -3},
    'walk_speed': PACE['walk_speed'],
    'lip_sync': 'always',
    **({'footsteps': {'sounds': STEPS, 'volume': 0.35}} if all(have(s) for s in STEPS) else {}),
}

# ── the things in it ─────────────────────────────────────────────────────────────────────────────────────────────
drawer_closed = ST('drawer', 'closed')
door_locked, door_open = ST('door', 'locked'), ST('door', 'open')

# The ending: ${PR.he} ${vb('walks', 'walk')} out through the open door (traverse: hide_at_end, ${PR.he} ${vb('is', 'are')} gone), then the win card with ${PR.his} line.
# epilogue: a part per way of playing it, each with its own take; voice_parts says the line, then the part shown
def _part(clip, flag, text):
    p = {'text': text, **({'when': [F(flag)]} if flag else {'when': [NF(f) for _, f, _ in EPILOGUE if f]})}
    return {**p, 'voice': V(clip, text)} if V(clip, text) else p
WIN_CARD = WIN('Out!', WIN_LINE, **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}),
               epilogue=[_part(*e) for e in EPILOGUE], voice_parts=True)
WALK_OUT = [TRAVERSE([(730, 592), (730, 566), (730, 548)], 1.4, 'walk', hide_at_end=True, then=[WIN_CARD])]

objects = [
    obj('door', 'Door', 'A heavy wooden door with a brass lock.', 640, 170, 180, 370, [
        I('look', SAY("A heavy wooden door. The brass lock is the only shiny thing in the room."), [door_locked]),
        I('look', SAY("The door stands open. Fresh air, and the way out.")),
        I('use_item', [SS('door', 'open'), SHOW('door_open'), SCORE('door_opened', 5), *SFX('audio/key_turn.mp3'),
                       SAY(DOOR_OPENS, 'door_opens')], [door_locked], item='brass_key'),
        I('use_item', SAY("It's open already. Time to go."), item='brass_key'),
        I('hand', [SAY('Locked. The keyhole is small and brass.'), SF('tried_door')], [door_locked]),
        I('hand', WALK_OUT),
        I('move', [SAY("It's locked. I'll need the key."), SF('tried_door')], [door_locked]),
        I('move', WALK_OUT),
    ], state='locked', color='rgba(150,110,70,0.45)', walk_to=(730, 592, 'up'),
        look_range=False),   # big: looked at from anywhere
    obj('drawer', 'Desk Drawer', 'A desk drawer, slightly ajar.', 175, 476, 230, 52, [
        I('look', SAY('A desk drawer, open a crack. Something glints inside.'), [drawer_closed]),
        I('look', SAY('An empty drawer.')),
        I('hand', [SAY(DRAWER_KEY, 'drawer_key'), *SFX('audio/drawer.mp3'), ADD('brass_key'),
                   SS('drawer', 'open'), SCORE('key_found', 5)], [drawer_closed]),
        I('hand', SAY('Empty. I already took the key.')),
    ], state='closed', color='rgba(120,90,60,0.45)', walk_to=(300, 618, 'up')),
    # the open doorway, shown when the key turns (build_standins.py draws the stand-in; repaint it with the room)
    prop('door_open', 'Open Door', 730, 540,
         sprite('sprites/standin/door_open.png', 360, 555, scale=0.5, pass_through=True), visible=False),
]
# things that move (build_idle_life.py): drawn over the painting, no clicks of their own
IDLE_FILE = os.path.join(HERE, 'idle_life.json')
IDLE = json.load(open(IDLE_FILE, encoding='utf-8')) if os.path.exists(IDLE_FILE) else {}
objects += [prop(k, v['name'], *v['position'], v['sprite']) for k, v in IDLE.items()]
# lights that breathe: the window's daylight and the lock's warm gleam (fractions of the picture)
LIGHTS = [light(0.16, 0.27, 0.22, [150, 180, 255], 0.35, 0.2, 0.2, 0),
          light(0.83, 0.52, 0.05, [255, 220, 120], 1.1, 0.5, 0.3, 0.8)]

# Items with their own art: pocket(id, name, desc, icon, look) wants items/<id>.png (the built-in icon is the
# fallback). Until the icon is drawn (runbook step icon_brass_key), item() with a built-in icon keeps it green.
KEY_LOOK = SAY("A small brass key. It looks about the size of that door's lock.")
items = [
    pocket('brass_key', 'Brass Key', 'Still warm from the drawer. Something in here has a lock this small.', 'key', KEY_LOOK)
    if have('items/brass_key.png') else
    item('brass_key', 'Brass Key', 'Still warm from the drawer. Something in here has a lock this small.', KEY_LOOK, icon='key'),
]

# ── the opening: dropped into the room (setting.wake), then the hero speaking, each line after the last one's voice
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=2.6),          # as the room finishes fading in
    *[BEAT(SAY(t, c, lock=i < len(OPENING) - 2), after_voice=True, wait=0.4) for i, (c, t) in enumerate(OPENING[1:])])

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win') if have(f'audio/{k}.mp3')}

adventure = {
    'schema_version': '1.0',
    'metadata': {**${pyDict(showMeta, 4)},
                 **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {})},
    'setting': {**${pyDict(adventure.setting, 4)}, 'max_score': 10,
                'wake': {'hold_seconds': 0.3, 'fade_seconds': 2.5},
                'sprite_grain': 0.3,   # paper grain on the flat sprites, so they sit in a painted room (0 in pixel art)
                'look_range': 220,     # small details make ${PR.him} walk closer to look (ADVENTURE_SCHEMA → Look range)${young ? `
                'subtitle_scale': 1.2,   # a little bigger for young readers
                'simple_verbs': True,    # one smart click: Hand if it answers, else Look` : ''}
                **({'sounds': SOUNDS} if SOUNDS else {}),
                **({'ambient_audio': 'audio/ambient_room.mp3'} if have('audio/ambient_room.mp3') else {}),
                **({'music': 'audio/music_room.mp3', 'music_volume': 0.3} if have('audio/music_room.mp3') else {})},
    'views': [{
        'id': 'room', 'name': 'The Room', 'background_key': 'room', 'background_file': PAINTING,
        'objects': [o['id'] for o in objects],
        'character': {'x': 480, 'y': 640, 'facing': 'down', 'sprite_set': 'idle'},
        'walk_area': walk_area,
        'ambient_lighting': {'flicker': False, 'lights': LIGHTS},
        'hints': [
            # each hint nudges first, then answers when asked again (the agent guide, Hints)
            H('Look around the room. Something here must open that door.',
              nudge='That door has a lock. Locks have keys.'),
            H('The desk drawer is open a crack. I should open it all the way.', [NHAS('brass_key')],
              nudge='Desks have drawers, and drawers have things in them.'),
            H('Click the brass key in your items, then click the door.', [HAS('brass_key'), door_locked],
              nudge='A brass key, and a door with a brass lock...'),
            H('The door is open. Click it to walk out.', [door_open], nudge='The way out is open.'),
        ],
    }],
    'items': items,
    'combinations': [],
    'objects': objects,
    'character': character,
    'phases': [{'id': 'start', 'name': 'The room', 'on_enter': [opening]}],
}

if __name__ == '__main__':
    check_runbook_lines()      # the voice step asks for the words the game says
    check_score(adventure)      # max_score is exactly the points on offer
    check_views(adventure)      # every object is in exactly one view
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice')))
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(adventure['views'])} views, {len(objects)} objects, {len(items)} items; "
          f"walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps ({PACE['seconds_across']} s across)")
`);

  write('scripts/build_standins.py', `#!/usr/bin/env python3
"""${title}: the stand-ins that let the game walk, talk and be judged before its art exists, all drawn by code.
Run from anywhere (make.py art runs it first):

    python3 adventures/${id}/scripts/build_standins.py

Writes (never over the real art, which lives under other names):
  sprites/standin/hero_{idle,walk,talk}.png + hero.json   advkit.sprites.standin_hero: idle (4), walk on the
                                                          standard cycle (6, strides on 0 and 3), talk (4 mouths)
  sprites/standin/door_open.png                           the open doorway shown when the key turns
  backgrounds/standin/room.png                            a flat stand-in room in the layout runbook.json's
                                                          room_painting prompt asks for (door right, desk left)
  sprites/raw/walk_guide.png                              advkit.refs.walk_guide: the stick-leg guide the walk
                                                          step attaches
  sprites/raw/hero_model.png                              the hero model the walk, talk and pose steps attach: the
                                                          owner's idle sheet (sprites/raw/hero_idle_raw.webp) once
                                                          it exists, else the stand-in
"""
import os, sys
${ENGINE}
import numpy as np
from PIL import Image, ImageDraw
from advkit import sprites, refs

def P(*parts):
    p = os.path.join(SCN, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p

# the hero, drawn 240 px tall (the generator sizes every set to its HERO_PX on screen)
hero = sprites.standin_hero(240, out_dir=os.path.join(SCN, 'sprites', 'standin'), columns=6)

# the room: 1920x1080, 2 painting px per 960x720 unit across and 1.5 down (the engine's cover fit)
U = lambda x, y: (x * 2, y * 1.5)
room = Image.new('RGB', (1920, 1080), (112, 98, 128))
d = ImageDraw.Draw(room)
def rect(x0, y0, x1, y1, fill, outline=(36, 30, 40), width=3):
    d.rectangle([*U(x0, y0), *U(x1, y1)], fill=fill, outline=outline, width=width)
rect(0, 540, 960, 720, (122, 88, 60), outline=None)                 # the floor: one flat colour (the mask fills it)
rect(0, 522, 960, 540, (70, 56, 64), outline=None)                  # skirting
for y in range(560, 720, 40):                                       # a few board lines
    d.line([U(0, y), U(960, y)], fill=(108, 78, 54), width=2)
rect(630, 160, 830, 540, (72, 50, 36))                              # door frame
rect(640, 170, 820, 540, (150, 104, 64))                            # the door
for y0 in (190, 370):
    rect(660, y0, 800, y0 + 150, (138, 95, 58), width=2)            # panels
d.ellipse([*U(785, 366), *U(805, 386)], fill=(222, 182, 70), outline=(60, 40, 20), width=3)   # the brass lock
rect(150, 450, 430, 470, (96, 66, 44))                              # desk top
rect(160, 470, 420, 545, (84, 58, 40))                              # desk body
rect(175, 476, 405, 528, (118, 84, 56), width=2)                    # the drawer, open a crack
d.ellipse([*U(282, 495), *U(298, 509)], fill=(200, 170, 90))
rect(160, 545, 180, 592, (70, 48, 32), width=2)                     # legs, standing on the floor
rect(400, 545, 420, 592, (70, 48, 32), width=2)
rect(60, 90, 250, 300, (150, 170, 196))                             # a window (not a hotspot)
d.line([U(155, 90), U(155, 300)], fill=(36, 30, 40), width=4)
room.save(P('backgrounds', 'standin', 'room.png'))

# the open door: a dark doorway with the door swung in, drawn at 2x (scale 0.5) at the door's 180x370 units
W, H = 360, 555
door = Image.new('RGBA', (W, H), (0, 0, 0, 0))
dd = ImageDraw.Draw(door)
dd.rectangle([0, 0, W - 1, H - 1], fill=(24, 20, 30, 255), outline=(36, 30, 40, 255), width=4)
dd.polygon([(W - 1, 0), (W - 70, 40), (W - 70, H - 30), (W - 1, H - 1)], fill=(150, 104, 64, 255),
           outline=(36, 30, 40, 255))
door.save(P('sprites', 'standin', 'door_open.png'))

# the walk guide the walk step attaches: a 480 px tall figure, the head line at the stand-in's head size
refs.walk_guide(480, head_frac=hero['head_frac'], columns=6, out=P('sprites', 'raw', 'walk_guide.png'))

# the hero model the later hero steps attach: the owner's idle sheet once it exists, else the stand-in on blue
raw = os.path.join(SCN, 'sprites', 'raw', 'hero_idle_raw.webp')
if os.path.exists(raw):
    Image.open(raw).convert('RGB').save(P('sprites', 'raw', 'hero_model.png'))
else:
    fw = hero['frame_width']
    fig = Image.fromarray(hero['sheets']['idle'][:, :fw]).resize((fw * 2, hero['frame_height'] * 2), Image.NEAREST)
    model = Image.new('RGBA', (fw * 2 + 80, hero['frame_height'] * 2 + 80), (0, 0, 255, 255))
    model.alpha_composite(fig, (40, 40))
    model.convert('RGB').save(P('sprites', 'raw', 'hero_model.png'))
print('wrote the stand-ins: sprites/standin/, backgrounds/standin/room.png, sprites/raw/walk_guide.png, sprites/raw/hero_model.png')
`);

  write('scripts/build_floors.py', `#!/usr/bin/env python3
"""${title}: the room's floor mask, made from its painting with no human in the loop (CLAUDE.md rule 16).

advkit.floors.floor_mask_from_painting() flood-fills the open floor from SEEDS; EXCLUDE cuts the floor under and
behind furniture (${PR.he} ${vb('is', 'are')} always drawn over the painting, so ${PR.he} must never stand where the desk should hide ${PR.him}). The
mask is the painting with its floor pure magenta, backgrounds/floor_masks/room.png; build_adventure.py traces the
walk_area from it (advkit.floors.walk_area_from_mask) and this script proves that floor against it.

    python3 adventures/${id}/scripts/build_floors.py

When the real painting lands (backgrounds/room.webp), refit SEEDS (a point on every differently lit patch of floor)
and EXCLUDE (furniture from its top down to its base) to it, run this, and LOOK at the mask once. Then:
    node tools/preview-hotspots.mjs adventures/${id}/adventure.json room --check --mask adventures/${id}/backgrounds/floor_masks/room.png --clean --ghosts
"""
import os, sys
${ENGINE}
from advkit import floors

PAINTING = os.path.join(SCN, 'backgrounds', 'room.webp')
if not os.path.exists(PAINTING):
    PAINTING = os.path.join(SCN, 'backgrounds', 'standin', 'room.png')
SEEDS = [(480, 650), (200, 690), (800, 650)]          # 960x720 units, on the open floor
EXCLUDE = [[150, 530, 280, 66]]                        # the desk: [x, y, w, h], down to its legs' feet
OUT = os.path.join(SCN, 'backgrounds', 'floor_masks', 'room.png')
os.makedirs(os.path.dirname(OUT), exist_ok=True)

mask = floors.floor_mask_from_painting(PAINTING, SEEDS, exclude=EXCLUDE, out=OUT)
area = floors.walk_area_from_mask(OUT, inset=(22, 14))
bad = floors.check_floor(area['floor'], OUT, inset=10)
if bad:
    sys.exit(f'the floor leaves the mask: {bad[:5]}')
print(f'wrote backgrounds/floor_masks/room.png: {int(mask.sum())} square units of floor, {len(area["floor"])} points')
`);

  write('scripts/build_idle_life.py', `#!/usr/bin/env python3
"""${title}: things that move in the room, drawn by code (Ground Rule 13: never a still room). Run from anywhere
(make.py art runs it after the stand-ins):

    python3 adventures/${id}/scripts/build_idle_life.py

  the brass lock's glint   advkit.sprites.pulse: the painted lock's bright pixels breathing, cut from the painting
  dust in the window light advkit.sprites.motes: a few specks turning slowly below the window

Writes sprites/idle/*.png and scripts/idle_life.json ({id: {name, sprite, position}}), which build_adventure.py lays
over the room as pass-through props. When the real painting lands, refit LOCK_BOX and DUST_BOX to it.
"""
import json, os, sys
${ENGINE}
from PIL import Image
from advkit import sprites

PAINTING = 'backgrounds/room.webp' if os.path.exists(os.path.join(SCN, 'backgrounds', 'room.webp')) else 'backgrounds/standin/room.png'
W, H = Image.open(os.path.join(SCN, PAINTING)).size
LOCK_BOX = (round(W * 772 / 960), round(H * 354 / 720), round(W * 818 / 960), round(H * 398 / 720))   # x0, y0, x1, y1 px
DUST_BOX = (50, 150, 110, 80)     # x, y, w, h in a 640x360 grid (each speck 1.5 viewport px): below the window
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)

out = {}
glint = sprites.pulse(os.path.join(SCN, PAINTING), LOCK_BOX, frames=8, amount=0.3, tint=(255, 230, 150),
                      threshold=160)   # only the brass: brighter than the wood around it
spr, pos = sprites.idle_sheet(glint, os.path.join(SCN, 'sprites', 'idle', 'lock_glint.png'), LOCK_BOX[:2], (W, H),
                              frame_rate=5, file='sprites/idle/lock_glint.png', pass_through=True)
out['lock_glint'] = {'name': 'Glint', 'sprite': spr, 'position': pos}
x, y, w, h = DUST_BOX
dust = sprites.motes((w, h), count=9, frames=16, seed=3)
spr, pos = sprites.idle_sheet(dust, os.path.join(SCN, 'sprites', 'idle', 'dust.png'), (x, y), (640, 360),
                              frame_rate=4, file='sprites/idle/dust.png', pass_through=True)
out['window_dust'] = {'name': 'Dust', 'sprite': spr, 'position': pos}
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
`);

  write('scripts/build_cover.py', `#!/usr/bin/env python3
"""${title}: the card's cover, the room as the game starts with the hero on ${PR.his} spot and every sprite that shows
(advkit.cover.room_as_played), so it never gives away which things are pickups. Writes covers/cover.webp
(metadata.cover; make.py adventure runs it). \`--spec\` prints the panel for tools/cover-video.mjs, which films it live
for the hover loop (covers/cover_live.mp4/.webm; then add metadata.cover_video in build_adventure.py).
"""
import os, sys
${ENGINE}
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "panels": [{"view": "room", "centre": 960, "hero": True}],   # one panel: the whole room
}

if __name__ == '__main__':
    cover_main(SPEC)
`);

  write('scripts/make.py', `#!/usr/bin/env python3
"""${title}: rebuild, check, prove and play it in one command (Tilly's make.py, as a starting point).

    python3 adventures/${id}/scripts/make.py art              # every picture the ART scripts make, in order
    python3 adventures/${id}/scripts/make.py audio            # recorded takes (voice_takes.json), then make_audio.py
    python3 adventures/${id}/scripts/make.py adventure         # adventure.json from scripts/build_adventure.py, and the cover
    python3 adventures/${id}/scripts/make.py check            # the validator (0 errors expected)
    python3 adventures/${id}/scripts/make.py check --strict   # also: scripts/README.md names every script, the
                                                             # committed adventure.json matches the script, and
                                                             # RUNBOOK.md matches scripts/runbook.json
    python3 adventures/${id}/scripts/make.py showcase         # the validator's showcase bar and checklist
    python3 adventures/${id}/scripts/make.py prove            # the soft-lock search to the win (seconds for one room)
    python3 adventures/${id}/scripts/make.py runbook          # the owner's runbook from scripts/runbook.json
    python3 adventures/${id}/scripts/make.py play [dir]       # playthrough, tour, audio facts, every line (dev server running)
    python3 adventures/${id}/scripts/make.py pack             # packages/${id}.zip (options in pack.json)
    python3 adventures/${id}/scripts/make.py all              # art, audio, adventure, check, prove, runbook

Steps run in this order whatever order you name them in. Run from anywhere.
"""
import difflib, json, os, subprocess, sys, tempfile

${ENGINE}
SCRIPTS = HERE
ROOT = _engine_root()   # the Adventure Engine checkout
JSON = os.path.join(SCN, 'adventure.json')
ID = ${JSON.stringify(id)}

def run(cmd, cwd=ROOT):
    print(f'\\n$ {" ".join(cmd)}', flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)

# The art scripts, in the order their inputs need (each reads what the ones before it write; scripts/README.md has
# the table). Add yours here as you write them: keying the hero's sheets, the icons, merging edits.
ART = ['build_standins.py', 'build_floors.py', 'build_idle_life.py']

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

def readme_lists_every_script():
    """scripts/README.md must name every script here (playthrough/ too) and every ART step, so a new script can't
    slip in undocumented."""
    readme = open(os.path.join(SCRIPTS, 'README.md'), encoding='utf-8').read()
    names = {f for d, ds, fs in os.walk(SCRIPTS) for f in fs if f.endswith(('.py', '.cjs', '.mjs'))
             and '__pycache__' not in d} | set(ART)
    missing = sorted(n for n in names if f'\`{n}\`' not in readme)
    if missing:
        sys.exit(f'scripts/README.md does not mention: {", ".join(missing)} (add a row: what it reads and writes)')
    print(f'scripts/README.md names all {len(names)} scripts')

def check(strict=False):
    if strict:
        readme_lists_every_script()
    run(['node', 'tools/validate-adventure.mjs', JSON])
    # every icon, pose, painting and speaker still on a stand-in has a runbook step (tools/advkit/runbook.py): exit 1 if not
    run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), '--coverage', os.path.join(SCRIPTS, 'runbook.json'), JSON, '--strict'])
    if strict:
        with tempfile.TemporaryDirectory() as tmp:
            t = os.path.join(tmp, 'adventure.json')
            run([sys.executable, os.path.join(SCRIPTS, 'build_adventure.py'), t])
            a, b = open(JSON, encoding='utf-8').read(), open(t, encoding='utf-8').read()
            if a != b:
                print('\\nDRIFT: adventure.json is not what build_adventure.py makes (edit the script, then \`make.py adventure\`):')
                for line in list(difflib.unified_diff(a.splitlines(), b.splitlines(), 'committed', 'rebuilt', n=0, lineterm=''))[:20]:
                    print('  ' + line[:150])
                sys.exit(1)
            print('\\nNo drift: adventure.json matches build_adventure.py.')
        # RUNBOOK.md against scripts/runbook.json: a declaration edited without \`make.py runbook\` leaves the owner a
        # stale doc asking for words the game no longer says (Halfmoon round 2): exit 1 on drift
        run([sys.executable, os.path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--check',
             'RUNBOOK.md'], SCN)

def showcase(strict=False):
    # the showcase bar as warnings and the Showcase Recipe checklist (pass, fail, by eye); the cover video is filmed
    # last, with the dev server running (node tools/cover-video.mjs adventures/<id>). With --strict a warning (a
    # checklist FAIL among them) fails the step.
    print('The cover video row fails until you film it: node tools/cover-video.mjs adventures/${id} with the dev server running.\\n', flush=True)
    run(['node', 'tools/validate-adventure.mjs', JSON, '--showcase', *(['--strict'] if strict else [])])

def prove():
    # a win that types a keypad code proves nothing about its clue: the search prints a note; prove the clue's flag too
    run(['node', 'tools/softlock-search.mjs', JSON, '--goal', 'win'])

def play(out=None):
    # the shared harness (tools/playthrough/README.md); the game must be in adventures/ for the dev server to serve it
    out = out or os.path.join(ROOT, 'playthrough-out', ID)
    pt = os.path.join(SCRIPTS, 'playthrough')
    run(['node', 'tools/playthrough/play.cjs', ID, os.path.join(out, 'play'), os.path.join(pt, 'route.json')])
    run(['node', 'tools/playthrough/tour.cjs', ID, os.path.join(out, 'tour'), os.path.join(pt, 'tour.json')])
    run(['node', 'tools/playthrough/footsteps.cjs', ID, 'room', os.path.join(out, 'footsteps')])
    run([sys.executable, 'tools/playthrough/audio_facts.py', ID, os.path.join(out, 'audio.md')])
    run([sys.executable, 'tools/playthrough/script_dump.py', ID, os.path.join(out, 'script.md')])
    run([sys.executable, 'tools/playthrough/walkthrough.py', ID, os.path.join(out, 'play', 'log.md')])

def runbook():
    # every open owner ask in scripts/runbook.json: masks and true-size references made fresh (and the hero model the
    # hero steps attach, refreshed by build_standins.py), unvoiced lines in one batch; RUNBOOK.md (commit it) and a
    # self-contained HTML page + dashboard cards in playthrough-out/
    run([sys.executable, os.path.join(SCRIPTS, 'build_standins.py')], SCN)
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
        print(f'\\n=== {name} ===', flush=True)
        if name == 'check': check(strict)
        elif name == 'showcase': showcase(strict)
        elif name == 'play': play(out)
        else: globals()[name]()
    print('\\nAll steps passed.')
`);

  write('scripts/make_audio.py', `#!/usr/bin/env python3
"""${title}: stand-in sounds, music and voices from code (tools/sfx.py recipes, tools/chiptune.py songs). Run from
anywhere:

    python3 adventures/${id}/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects and chimes -18 LUFS,
footsteps -24, the room bed -30, music -22, and a wordless murmur for each of lines.py's lines at -16 (voices) in
audio/voice/standin/, so the opening and the win are paced and heard before the real takes exist. build_adventure.py
wires each file in as soon as it exists; real recordings replace them (the voices by exact text, voices.json).
Needs NumPy and ffmpeg.
"""
import os, sys
${ENGINE}
import numpy as np
import sfx, chiptune
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)

# effects: a key turning in the lock, the drawer sliding
sfx.save(sfx.clank(pitch=1.4, secs=0.5), os.path.join(A, 'key_turn.mp3'), lufs=-18)
sfx.save(sfx.rasp(strokes=2, rate=3.0), os.path.join(A, 'drawer.mp3'), lufs=-20)

# the chimes (setting.sounds): a pickup, a combine, a point scored, the win
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([523.3, 659.3, 784.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([392.0, 523.3, 659.3, 784.0, 1046.5], step=0.14, hold=0.9), os.path.join(A, 'win.mp3'), lufs=-18)

# footsteps on the floorboards (character.footsteps): six so no two in a row sound the same
for i in range(1, 7):
    sfx.save_short(sfx.footstep('wood', variant=i), os.path.join(A, 'steps', f'wood_step_{i}.mp3'), lufs=-24)

# a room bed: a low hum with a drip now and then (a 30 s loop)
bed = sfx.bed(30, [sfx.hum(30, 110, 0.2), sfx.at(sfx.drip(), 9.0, 30, gain=0.5), sfx.at(sfx.drip(1.2), 21.5, 30, gain=0.4)])
sfx.save(bed, os.path.join(A, 'ambient_room.mp3'), lufs=-30, loop=True)

def murmur(text, seed=0):
    """A stand-in voice: a hummed, wordless murmur with syllables, about as long as the line takes to say, so the
    sequence that waits for it is paced like the real take. Never mistaken for words."""
    r = np.random.default_rng(seed)
    secs = max(1.0, 0.85 * reading_seconds(text))
    n = int(secs * sfx.SR)
    t = np.arange(n) / sfx.SR
    f0 = 118 * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t + 6 * r.random())) * np.linspace(1.06, 0.9, n)
    ph = 2 * np.pi * np.cumsum(f0) / sfx.SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    syl = max(2, round(secs * 4.0))
    centres = (np.arange(syl) + 0.5 + 0.25 * (r.random(syl) - 0.5)) * secs / syl
    env = sum(np.exp(-0.5 * ((t - c) / (0.32 * secs / syl)) ** 2) for c in centres)
    mix = np.interp(t, centres, r.random(syl))                 # each syllable its own vowel colour
    out = (sfx.band(src, 220, 900) * (1 - 0.6 * mix) + sfx.band(src, 900, 2600) * (0.3 + 0.6 * mix)) * env
    return sfx.norm(out)

for i, (clip, text) in enumerate(STANDIN.items()):
    sfx.save(murmur(text, i), os.path.join(SCN, STANDIN_DIR, f'{clip}.mp3'), lufs=-16)

# music: a short looping tune (see tools/chiptune.py for the song format and the voices)
song = {
    'tempo': 84, 'loop': True, 'loudness': -22,
    'tracks': [
        {'voice': 'bass', 'volume': 0.8, 'notes': 'A2:2 E2:2 F2:2 E2:2'},
        {'voice': 'pad', 'volume': 0.35, 'notes': 'A3+C4+E4:4 F3+A3+C4:2 E3+G#3+B3:2'},
    ],
}
secs = chiptune.write(song, os.path.join(A, 'music_room.mp3'))
print(f'wrote audio/: effects, chimes, footsteps, ambient_room, music_room ({secs:.1f} s), {len(STANDIN)} stand-in voices')
`);

  write('scripts/README.md', `# ${title}: build scripts

\`adventure.json\` is generated: **edit \`build_adventure.py\`, never the JSON.** It is written with tools/advkit
(\`tools/advkit/README.md\`). Blackmarsh's \`adventures/blackmarsh/scripts/README.md\` is the full-size example.

Everything the showcase recipe asks for is in from the start on stand-ins drawn and synthesised by code (a plain
hero, a flat room, chimes, footsteps, music, murmured lines), so the game walks, talks and can be judged at once;
\`runbook.json\` asks the owner for the real thing, step by step, and each arrival replaces its stand-in.

| Command | What it does |
| --- | --- |
| \`python3 scripts/make.py art\` | runs the \`ART\` scripts in \`make.py\`, in order: the stand-ins, then the floor mask (add each art script there and here) |
| \`python3 scripts/make.py audio\` | installs recorded takes (\`voice_takes.json\`, \`tools/advkit/voice.py\`), then stand-in sounds, music and murmurs from \`make_audio.py\` |
| \`python3 scripts/make.py adventure\` | rebuilds \`adventure.json\` from \`build_adventure.py\`, then the cover |
| \`python3 scripts/make.py check\` | the validator (0 errors expected) |
| \`python3 scripts/make.py check --strict\` | also: this README names every script, and \`adventure.json\` rebuilt in a temp dir matches the committed one |
| \`python3 scripts/make.py showcase\` | the validator's showcase bar and the Showcase Recipe checklist (only the cover video fails until it is filmed) |
| \`python3 scripts/make.py prove\` | the soft-lock search to the win (a win that types a keypad code gets a note: prove the clue's flag too) |
| \`python3 scripts/make.py runbook\` | the owner's runbook from \`runbook.json\` (\`tools/advkit/runbook.py\`): makes its masks and references, writes \`RUNBOOK.md\` and an HTML page with every picture inline |
| \`python3 scripts/make.py play [dir]\` | with the dev server running: plays \`playthrough/route.json\`, takes \`playthrough/tour.json\`, checks the footsteps land on the planted frames, lists the audio and every line, writes the walkthrough (the shared harness, \`tools/playthrough/README.md\`) |
| \`python3 scripts/make.py pack\` | \`packages/${id}.zip\` (\`tools/pack-adventure.mjs\`, options in \`pack.json\`) |
| \`python3 scripts/make.py all\` | art, audio, adventure, check, prove, runbook |

Every script, what it reads and what it writes (add a row for each art or sound script you write):

| Script | Reads | Writes |
| --- | --- | --- |
| \`build_standins.py\` | \`sprites/raw/hero_idle_raw.webp\` once the owner sends it | \`sprites/standin/\` (the hero's idle, walk and talk sheets + \`hero.json\`, the open door), \`backgrounds/standin/room.png\`, \`sprites/raw/walk_guide.png\` and \`sprites/raw/hero_model.png\` (attached by the runbook's hero steps) |
| \`build_idle_life.py\` | the room painting | \`sprites/idle/\` (the lock's glint, dust in the window light) and \`idle_life.json\`, which \`build_adventure.py\` lays over the room |
| \`build_floors.py\` | the room painting (\`backgrounds/room.webp\`, else the stand-in) | \`backgrounds/floor_masks/room.png\` (the floor in magenta), proved against the traced floor |
| \`lines.py\` | | the hero's voiced lines by clip (the opening, the win), read by \`build_adventure.py\` and \`make_audio.py\` |
| \`build_adventure.py\` | \`lines.py\`, \`sprites/standin/hero.json\` (and \`sprites/hero.json\` for real sheets), the floor mask, \`audio/voice/voices.json\` | \`adventure.json\` (built on \`tools/advkit\`) |
| \`build_cover.py\` | \`adventure.json\` and its pictures | \`covers/cover.webp\` (\`advkit.cover.room_as_played\`); \`--spec\` for \`tools/cover-video.mjs\` |
| \`make_audio.py\` | \`lines.py\` | \`audio/*.mp3\`: effects, chimes, footsteps (\`audio/steps/\`), room bed, music, and stand-in murmurs (\`audio/voice/standin/\`) |
| \`voice_takes.json\` (read by \`tools/advkit/voice.py\`) | raw takes in \`audio/voice/source/\` | \`audio/voice/<clip>.mp3\` (trimmed, -16 LUFS) and \`audio/voice/voices.json\` (exact text -> clip), which \`build_adventure.py\` attaches by text |
| \`runbook.json\` (read by \`tools/advkit/runbook.py\`) | the pictures and the adventure it names | true-size references, \`RUNBOOK.md\`; a step drops out once its \`done_when\` file exists |
| \`make.py\` | | runs the steps above |
| \`playthrough/\` | \`route.json\`, \`tour.json\` | thin wrappers over the shared \`tools/playthrough/\` harness (see its README) |

Install: \`pip install -r requirements.txt\`, plus ffmpeg, Node 20+ and (for \`play\`) Playwright with Chromium.
`);
  write('requirements.txt', `# Python packages for this adventure's scripts (tools/advkit, tools/sfx.py, tools/chiptune.py). Also needed:
#   ffmpeg (audio), Node 20+ (validator, soft-lock search, playthrough), Playwright with Chromium (make.py play)
numpy>=1.26
scipy>=1.11
Pillow>=10.0
opencv-python-headless>=4.8
`);
  write('scripts/voice_takes.json', JSON.stringify({
    _note: 'Recorded takes to install (tools/advkit/voice.py, the first step of make.py audio): {take, clip, text}. The runbook\'s voice steps print the entries to paste here.',
    target_lufs: -16,
    takes: [],
  }, null, 2) + '\n');
  write('pack.json', JSON.stringify({
    _note: 'Read by tools/pack-adventure.mjs on every pack (make.py pack or by hand). Raise the budget only with a reason.',
    args: ['--compact-audio', '--budget', '10'],
  }, null, 2) + '\n');

  // ── the owner's runbook: every ask complete, with its pictures (made fresh by the runbook) ──
  const STYLE = 'Crisp VGA pixel art in the style of a 1990s Sierra point-and-click adventure (King\'s Quest V and VI): a dark one-pixel outline, a limited palette, flat colour with one shadow tone, no blur, not painterly, not photorealistic.';
  const BLUE = 'Pure solid #0000FF blue background, no blue anywhere on the character, no cast shadow, no floor line. No text, no numbers or labels.';
  const ROOM_REF = { label: `The hero at ${PR.his} true size in the room (the plain stand-in figure shows how tall to draw ${PR.him})`, path: 'sprites/raw/ref_hero_room.png', ref: { view: 'room', at: [480, 640], crop: [200, 120, 760, 712], zoom: 2 } };
  const MODEL = { label: "The hero's model (the stand-in figure until the idle sheet arrives, then the owner's sheet)", path: 'sprites/raw/hero_model.png' };
  const keyed = (raw, what) => `Save it as ${raw} and drop it into this chat. The agent keys it (advkit.sprites: keyed, frames, scale_to, cells), saves ${what}, writes the set into sprites/hero.json (build_adventure.py then uses it instead of the stand-in) and looks at it in the running game beside the room.`;
  write('scripts/runbook.json', JSON.stringify({
    title: `${title}: what's left for the owner`,
    intro: 'Every ask of the owner, complete the first time: the pictures to attach in order, one prompt to copy, what to do with the result. Built by `python3 scripts/make.py runbook` (tools/advkit/runbook.py). Until each arrives, the game runs on a stand-in drawn or synthesised by code; a step drops out once its done_when file exists.',
    steps: [{
      id: 'room_painting', title: 'The room\'s painting', tool: 'Gemini',
      why: 'The room is a flat stand-in drawn by code until it has a painting.',
      attach: [],
      prompt: `A 2D gouache painting of a small, quiet room for a point-and-click adventure game, in the style of 1990s Sierra King's Quest V and VI: visible brushstrokes, soft ink outlines, saturated colour even in the shadows (shadows lean blue and purple), not photorealistic. Seen straight on from a little above eye height. The back wall meets the wooden floor about 75% of the way down; the floor fills the rest, clear and open where a person would stand. A heavy wooden door with a round brass lock stands in the back wall on the right, from about 24% to 75% down and from about 67% to 85% across. A small wooden desk with one drawer, open a crack, stands against the wall on the left, about waist-high to a grown-up, its top about 63% down and its legs reaching the floor about 82% down, from about 16% to 45% across; the drawer just under its top, from about 66% to 73% down. A small window high on the left wall. Warm lamplight from the upper left. No people, no living creatures. No text, no numbers or labels. 16:9, 1920x1080.`,
      result: 'Save it as backgrounds/room.webp. The agent runs make.py art adventure: build_floors.py re-makes the floor mask from the painting (refit its SEEDS and EXCLUDE, look at the mask once), the hotspots are fitted to the painting (node tools/preview-hotspots.mjs adventure.json room --image backgrounds/room.webp), the open door is cut from an edit of it, and design.md\'s prompt is rewritten to describe what was painted.',
      done_when: 'backgrounds/room.webp',
    }, {
      id: 'hero_idle', title: 'The hero standing (the model sheet)', tool: 'Gemini',
      why: `The hero is a plain stand-in figure drawn by code; this sheet is ${PR.his} look, and the model every other hero step attaches.`,
      attach: [ROOM_REF],
      prompt: `Draw this character for a point-and-click adventure game: ${hero}. ${STYLE} Four frames side by side in one row, evenly spaced, all the same size, each the whole figure from head to boots, facing the viewer, standing still with ${PR.his} arms at ${PR.his} sides. Frame 1: relaxed. Frame 2: breathing in, ${PR.his} shoulders a hair higher. Frame 3: the same as frame 1. Frame 4: the same as frame 1 with ${PR.his} eyes closed (a blink). ${PR.His} boots rest on the same flat line in every frame. Make ${PR.him} as tall, compared with the door and the desk, as the plain figure standing in the attached picture of the room, and draw only ${PR.him}: no room, no door, no desk. ${BLUE}`,
      result: keyed('sprites/raw/hero_idle_raw.webp', 'sprites/hero_idle.png (the idle set)'),
      done_when: 'sprites/raw/hero_idle_raw.webp',
    }, {
      id: 'hero_walk', title: 'The hero walking (six frames, the standard cycle)', tool: 'Gemini',
      why: 'The stand-in walks on the right cycle; the real hero must too, so the footsteps land when a boot is planted.',
      attach: [{ label: 'The walk guide: one frame per cell, head on the red line, chin on the orange, soles on the blue', path: 'sprites/raw/walk_guide.png' }, MODEL, ROOM_REF],
      prompt: `Draw the character from the second attached picture walking to the right, seen exactly from the side, as a six-frame walk cycle in one row: ${hero}. Follow the first attached picture exactly: one frame in each of its six cells, left to right, the top of ${PR.his} head on its red line, ${PR.his} chin on its orange line and ${PR.his} soles on its blue line, the same size in every frame, ${PR.his} body over the same spot in each cell. Frame 1, the stride: ${PR.his} near leg (the one nearer the viewer) in front, both boots flat on the ground, a quarter of ${PR.his} height apart. Frame 2, the settle: ${PR.he} ${vb('stands', 'stand')} on the near leg; the far boot is behind ${PR.him}, heel lifting, toe still touching the ground. Frame 3, the pass: ${PR.he} ${vb('stands', 'stand')} on the near leg, nearly straight; the far leg swings past it with the knee a little bent and the boot just off the ground, low, never kicked up. Frame 4, the stride: the far leg in front, both boots flat on the ground, a quarter of ${PR.his} height apart. Frame 5, the settle: ${PR.he} ${vb('stands', 'stand')} on the far leg; the near boot is behind ${PR.him}, heel lifting, toe touching. Frame 6, the pass: ${PR.he} ${vb('stands', 'stand')} on the far leg; the near leg swings past it, boot just off the ground, low. ${PR.His} arms swing a little, opposite to ${PR.his} legs. Make ${PR.him} as tall, compared with the door, as the figure in the third attached picture. ${STYLE} ${BLUE}`,
      result: 'Save it as sprites/raw/hero_walk_raw.webp and drop it into this chat. The agent keys and cuts it (frames 1 and 4 are the strides, on columns 0 and 3), measures the drawn stride (advkit.walk.measure, footfall) so the planted boot holds still, writes the walk set into sprites/hero.json, and runs node tools/playthrough/footsteps.cjs to prove every step lands on a planted frame.',
      done_when: 'sprites/raw/hero_walk_raw.webp',
    }, {
      id: 'hero_talk', title: 'The hero talking (four mouths)', tool: 'Gemini',
      why: `${PR.His} voice moves four drawn mouths (lip_sync); the stand-in has four simple ones.`,
      attach: [MODEL],
      prompt: `Draw the character from the attached picture four times side by side in one row, facing the viewer, standing still with ${PR.his} arms at ${PR.his} sides, exactly like its first frame: ${hero}. All four frames are identical in size, pose and position except the mouth. Frame 1: mouth closed. Frame 2: lips pushed into a small round "oo". Frame 3: mouth open in a medium "oh". Frame 4: mouth wide open, "ah", the jaw dropped a little. ${STYLE} ${BLUE}`,
      result: keyed('sprites/raw/hero_talk_raw.webp', 'sprites/hero_talk.png (the talk set; or mouth patches with advkit.sprites.talk_overlay)'),
      done_when: 'sprites/raw/hero_talk_raw.webp',
    }, {
      id: 'hero_drawer_pose', title: 'A pose: pulling the desk drawer open', tool: 'Gemini',
      why: `Every physical action should show something; today ${PR.he} only ${vb('says', 'say')} ${PR.he} ${vb('opens', 'open')} the drawer.`,
      attach: [{ label: `The hero at ${PR.his} true size at the desk, where ${PR.he} will stand to open the drawer`, path: 'sprites/raw/ref_pose_drawer.png', ref: { view: 'room', at: [300, 618], crop: [100, 300, 520, 712], zoom: 2 } }, MODEL],
      prompt: `Draw the character from the second attached picture in two frames side by side, seen from behind and a little to ${PR.his} left, standing at a desk and opening its drawer: ${hero}. Frame 1: ${PR.he} ${vb('leans', 'lean')} forward a little, ${PR.his} right hand on the drawer's knob. Frame 2: ${PR.he} ${vb('has', 'have')} pulled the drawer toward ${PR.himself}, ${PR.his} hand still on the knob, the other hand lifting a small brass key out of it. Draw ONLY ${PR.him}: no desk, no drawer, no key on its own, no room; ${PR.his} hands end where the knob would be. Make ${PR.him} exactly as tall as the figure in the first attached picture, ${PR.his} boots on the same flat line in both frames. ${STYLE} ${BLUE}`,
      result: `Save it as sprites/raw/hero_drawer_raw.webp and drop it into this chat. The agent keys it, places it as a pose sprite at the drawer (bottom-centre on ${PR.his} feet at 300, 618), plays it on Hand with play_pose, and checks ${PR.his} hand ${vb('meets', 'meet')} the knob with node tools/preview-hotspots.mjs adventure.json room --pose.`,
      done_when: 'sprites/raw/hero_drawer_raw.webp',
    }, {
      id: 'icon_brass_key', title: 'The brass key\'s item icon', tool: 'Gemini',
      why: 'The key shows the engine\'s built-in key icon until it has its own.',
      attach: [],
      prompt: `A single small brass key as an inventory icon for a point-and-click adventure game: an old-fashioned key with a round bow, a short shaft and a simple bit, warm brass with one bright highlight, lying diagonally from lower left to upper right, filling most of a square frame. ${STYLE} Pure solid #0000FF blue background, no blue in the key, no cast shadow. No text, no numbers or labels.`,
      result: 'Save it as items/raw/brass_key_raw.webp and drop it into this chat. The agent keys and trims it to items/brass_key.png; build_adventure.py then gives the key its own icon (pocket()).',
      done_when: 'items/raw/brass_key_raw.webp',
    }, {
      id: 'hero_voice', kind: 'voice', title: 'The hero\'s voice: the opening, the payoffs and the win',
      why: 'The opening and the win card are paced on stand-in murmurs (audio/voice/standin/); these are the lines that carry the game.',
      voice: heroVoice, model: 'Eleven v4', batch: 'hero_v1',
      lines: [...OPENING.map(([clip, text], i) => ({ clip, cue: [`waking up, a little dazed, to ${PR.himself}`, 'frowning, puzzled', `brisk, rolling up ${PR.his} sleeves`][i], text })),
        { clip: 'drawer_key', cue: 'a small delighted discovery', text: PAYOFF[0][1] },
        { clip: 'door_opens', cue: 'satisfied, a little relieved', text: PAYOFF[1][1] },
        { clip: 'win', cue: 'relieved and happy, a breath of fresh air', text: WIN_LINE },
        ...EPILOGUE.map(([clip, , text], i) => ({ clip, cue: ['rueful, laughing at ' + PR.himself, 'quietly pleased with ' + PR.himself][i], text }))],
      result: 'Drop the takes into this chat (or name the ElevenLabs flow). The agent saves each at its take path, adds the takes block to scripts/voice_takes.json and runs make.py audio adventure: the recordings replace the stand-in murmurs by exact text.',
      done_when: 'audio/voice/win.mp3',
    }, {
      id: 'other_lines', kind: 'unvoiced', title: 'The hero\'s other lines',
      why: 'Every line on the winning route should be heard in a voiced game.',
      speaker: 'hero', voice: heroVoice, model: 'Eleven v4', adventure: 'adventure.json', default_cue: 'curious, matter-of-fact', batch: 'hero_v2',
      result: 'Drop the takes into this chat; the agent installs them (scripts/voice_takes.json, make.py audio adventure).',
    }, ...speakers.map((s) => ({
      id: `voice_${slug(s.name)}`, kind: 'unvoiced', speaker: s.name, title: `${s.name}'s voice`,
      why: `${s.name} speaks; every line of theirs should be heard (lines with speaker "${s.name}"). The step drops out while they have no silent line.`,
      voice: `${s.name}: ${s.voice}`, model: 'Eleven v4', adventure: 'adventure.json', default_cue: 'in character', batch: `${slug(s.name)}_v1`,
      result: 'Drop the takes into this chat; the agent installs them (scripts/voice_takes.json, make.py audio adventure).',
    }))],
  }, null, 2) + '\n');

  write('scripts/playthrough/route.json', JSON.stringify([
    { do: 'note', text: 'The room' },
    { do: 'wait', ms: 9000 },
    { do: 'interact', obj: 'door', verb: 'look' },
    { do: 'interact', obj: 'door', verb: 'hand' },
    { do: 'interact', obj: 'drawer', verb: 'look' },
    { do: 'interact', obj: 'drawer', verb: 'hand' },
    { do: 'examine', item: 'brass_key' },
    { do: 'interact', obj: 'door', verb: 'use_item', item: 'brass_key' },
    { do: 'interact', obj: 'door', verb: 'move', wait: 8000 },
  ], null, 2) + '\n');
  write('scripts/playthrough/tour.json', JSON.stringify([
    { name: 'room-start', effects: [{ type: 'set_view', view: 'room' }] },
    { name: 'room-drawer-open', effects: [{ type: 'set_view', view: 'room' }], steps: [{ do: 'interact', obj: 'drawer', verb: 'hand' }] },
    { name: 'room-drawer-line', effects: [{ type: 'set_view', view: 'room' }], steps: [{ do: 'interact', obj: 'drawer', verb: 'look' }], wait: 2500, capture: 'on_expect', expect: { line: 'open a crack' } },
    { name: 'room-door-open', effects: [{ type: 'add_item', item: 'brass_key' }], steps: [{ do: 'interact', obj: 'door', verb: 'use_item', item: 'brass_key' }], wait: 2500, expect: { visible: ['door_open'] } },
    { name: 'win', kind: 'win', effects: [{ type: 'set_state', object: 'door', state: 'open' }, { type: 'show_object', object: 'door_open' }], steps: [{ do: 'interact', obj: 'door', verb: 'move' }], wait: 8000, expect: { game_over: 'win' } },
  ], null, 2) + '\n');

  const py = process.env.PYTHON || 'python3';
  const runPy = (f, what) => {
    try { execFileSync(py, [path.join(scripts, f)], { stdio: 'inherit', cwd: dir }); return true; } catch { console.error(`${f} failed (${what})`); return false; }
  };
  // the stand-ins and the floor first, then the sounds, so the first adventure.json walks and is not silent
  runPy('build_standins.py', 'Python 3 with NumPy, SciPy and Pillow needed for tools/advkit');
  runPy('build_floors.py', 'OpenCV needed for advkit.floors');
  runPy('build_idle_life.py', 'the lock glint and the dust');
  runPy('make_audio.py', 'ffmpeg and NumPy needed: the adventure starts silent; run make.py audio adventure later');
  if (runPy('build_adventure.py', 'the stand-ins and the floor mask are needed') && runPy('build_cover.py', 'the cover') && runPy('build_adventure.py', 'with the cover')) {
    written.push('adventure.json (from scripts/build_adventure.py), stand-in art, audio and the cover');
    // RUNBOOK.md from day one, so \`make.py check --strict\` (which fails when it drifts from runbook.json) passes
    try {
      execFileSync(py, [path.join(ROOT, 'tools', 'advkit', 'runbook.py'), 'scripts/runbook.json', '--md', 'RUNBOOK.md'], { stdio: 'pipe', cwd: dir });
      written.push('RUNBOOK.md (from scripts/runbook.json: make.py runbook rebuilds it)');
    } catch { console.error('RUNBOOK.md not written (tools/advkit/runbook.py failed): run scripts/make.py runbook'); }
  } else if (!fs.existsSync(path.join(dir, 'adventure.json'))) {
    console.error('wrote the plain template adventure.json instead; fix the step above, then run scripts/make.py all');
    write('adventure.json', adventureText);
  }
} else {
  // a placeholder painting, so the game, the editor and the card show a room to replace instead of a blank or a
  // broken image: the room's colours, a faint grid, and where the real painting goes
  const placeholder = 'backgrounds/room.png';
  try {
    fs.mkdirSync(path.join(dir, 'backgrounds'), { recursive: true });
    const { wall_color: wall, floor_color: floor } = adventure.setting.room_style;
    const grid = ['-size', '1920x1080', `gradient:${wall}-${floor}`,
      '-stroke', 'rgba(255,255,255,0.07)', '-strokewidth', '2', '-draw',
      [...Array.from({ length: 13 }, (_, i) => `line ${i * 160},0 ${i * 160},1080`), ...Array.from({ length: 8 }, (_, i) => `line 0,${i * 160} 1920,${i * 160}`)].join(' ')];
    const label = ['-stroke', 'none', '-fill', 'rgba(255,240,210,0.55)', '-gravity', 'center', '-pointsize', '44', '-annotate', '+0+0', `Replace me: ${placeholder}`];
    const target = path.join(dir, placeholder);
    // the label needs a font; ImageMagick with no fonts installed (a bare CI runner) fails on it, so draw the
    // gradient and grid alone then
    try { execFileSync('convert', [...grid, ...label, target], { stdio: 'pipe' }); }
    catch { execFileSync('convert', [...grid, target], { stdio: 'pipe' }); }
    adventure.views[0].background_file = placeholder;
    adventure.metadata.cover = placeholder;
    written.push(`${placeholder} (a placeholder painting: replace it)`);
  } catch (e) { console.error(`(ImageMagick failed: no placeholder painting; the room is drawn in its room_style colours until ${placeholder} exists)\n${e.stderr || e.message}`); }
  write('adventure.json', JSON.stringify(adventure, null, 2) + '\n');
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
console.log(`\nNext:\n  node ${rel(process.cwd(), path.join(ROOT, 'tools/validate-adventure.mjs'))} ${shown}/adventure.json`);
// repo-relative when the scaffold is inside the repository (the Build page's prompt says the same command)
const fromRoot = rel(ROOT, dir);
const mk = fromRoot.startsWith('..') || path.isAbsolute(fromRoot) ? dir : fromRoot;
if (generated) console.log(`  python3 ${mk}/scripts/make.py check showcase prove   # edit scripts/build_adventure.py, then: make.py adventure check`);
console.log('  Then read .claude/skills/adventure-builder/SKILL.md (agents) or ADVENTURE_BUILDER.md (people).');

// a Python dict literal from JSON-able data (for the generator's metadata and setting)
function pyDict(v, indent) {
  const json = JSON.stringify(v, null, 4).split('\n').map((l, i) => (i ? ' '.repeat(indent) + l : l)).join('\n');
  return json.replace(/\btrue\b/g, 'True').replace(/\bfalse\b/g, 'False').replace(/\bnull\b/g, 'None');
}
