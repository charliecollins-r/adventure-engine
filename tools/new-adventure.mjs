#!/usr/bin/env node
// Start a new adventure package. Two templates:
//
//   showcase  the house style from the first build (--template showcase, or --generated): what Follow the Water and
//             Halfmoon Ledge ended with, as a generator to fill in from the approved concept doc (the agent guide,
//             Dark Factory → Phase 0), not a finished game.
//   plain     (the default) one room as hand-written JSON, a design doc and a placeholder painting: for trying the
//             format by hand.
//
//   node tools/new-adventure.mjs <id> [--title "The Haunted Lighthouse"] [--template plain|showcase] [--out-dir <dir>] [--force]
//                                    [--register] [--audience young|all] [--prompt "the builder's one-line ask"] [--hero "who the hero is"]
//                                    [--pronouns he|she|they] [--voice "how the hero sounds"] [--speaker "Name=how they sound"]...
//                                    [--author "Your Name"] [--locale en-US|en-GB]
//
//   <id>          the folder name: lower case, digits and hyphens (adventures/<id>/)
//   --title       the title on the card (default: the id in title case)
//   --template showcase   writes scripts/build_adventure.py (on tools/advkit) and everything around it, then runs it:
//                 - four rooms (a study, a hall, a garden, a gate) as stand-ins drawn on the 480x270 game grid
//                   (setting.pixel_art; every pixel a hard 4x4 block, so tools/check-pixel-art.py passes), a floor
//                   per room from its mask (advkit.floors), exits that answer Look, Move and Hand alike;
//                 - a plain hero (advkit.sprites.standin_hero, hard-edged: idle, a six-frame walk on the standard
//                   cycle, four mouths) who talks on screen to camera on every line (lip_sync "always",
//                   talk_facing "camera");
//                 - a narrated opening of about 25 s in three scenes that dissolve, landing on the first room with a
//                   cut (setting.intro_scenes; four narrator lines for David, the platform narrator), then the
//                   hero's first words as a sequence on each voice;
//                 - a warned death staged before its card (WARNED + a play_pose and a cue), three secrets, a password
//                   whose state is the route's own (password_from_route), hover names, saves, a stateless creature,
//                   idle life, look ranges, a walk-out before a win card with an epilogue and the narrator's last word;
//                 - every line in scripts/lines.py with a stand-in murmur, chimes, footsteps, a room bed and music
//                   (make_audio.py); the card (tagline, tags, play_time, credits) and its cover (build_cover.py);
//                 - scripts/make.py with the steps art, pictures, voices, audio, adventure, check, showcase, prove,
//                   runbook, play, capture, pack, all; scripts/runbook.json lists every real picture and voice as a
//                   complete house-style prompt (ART_GUIDE → The House Style) that `make.py pictures` draws through
//                   the Gemini API (tools/advkit/imagegen.py) and `make.py voices` records through the ElevenLabs
//                   API (tools/advkit/voicegen.py), within scripts/caps.json (0 until the concept doc is approved:
//                   nothing is spent before then); scripts/prompts/slots.json holds the theme's words;
//                 - route.json and tour.json for the shared harness (tools/playthrough/).
//                 It validates with 0 errors, the soft-lock search wins it, and `validate-adventure.mjs --showcase`
//                 passes every machine-checked row but the card's hover loop (filmed last, tools/cover-video.mjs).
//                 What it cannot give you is the game: the concept, the rooms, the puzzles, the words, the art and
//                 the voices are the build (the agent guide's phases), and the panel rounds make it good.
//                 Needs Python 3 with NumPy, SciPy, Pillow and OpenCV, and ffmpeg.
//   --register    add the id to <out-dir>/manifest.json, which lists it on the Play page. The built-in five are the
//                 owner's call: a new adventure is played at /?play=<id> on the dev server and shipped as a package
//                 (tools/pack-adventure.mjs, tools/publish-workshop.mjs), so leave this off unless you maintain the
//                 menu.
//   --audience    young, or all (the default; "general" is the same): metadata.audience (young: the validator holds
//                 it to the gentle rules, and the scaffold turns on simple_verbs and bigger subtitles)
//   --prompt      the builder's ask, written at the top of design.md (never on the card)
//   --hero        who the hero is, written into the runbook's art and voice prompts (default: a young adventurer)
//   --pronouns    he, she or they (the default): the hero's pronouns in every prompt, stage note and comment the
//                 template writes ("they stand", "their arms"); match it to --hero
//   --voice       how the hero sounds, for the runbook's voice steps (default: made from --hero's first words and
//                 --audience)
//   --speaker     "Name=how they sound", once per other character who speaks (lines with speaker "Name"): scripts/
//                 lines.py's SPEAKERS lists them with the hero and the narrator, and runbook.json gets a voice step
//                 for each (the generator refuses a speaker with no step; make.py check runs advkit.runbook --coverage)
//   --author      metadata.author, in the card's credits (default: none)
//   --locale      en-US (the default) or en-GB: metadata.lint.locale, the spelling the validator holds every line to
//   --out-dir     where the adventure folder goes (default: adventures/); a scratch dir to try the tool
//   --force       write into an existing folder (files are overwritten)
//
// Next: node tools/validate-adventure.mjs adventures/<id>/adventure.json, then the adventure-builder guide
// (.claude/skills/adventure-builder/SKILL.md) or ADVENTURE_BUILDER.md.
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const USAGE = 'usage: node tools/new-adventure.mjs <id> [--title "..."] [--template plain|showcase] [--generated] [--out-dir <dir>] [--force] [--register] [--audience young|all] [--prompt "..."] [--hero "..."] [--pronouns he|she|they] [--voice "..."] [--speaker "Name=voice"]... [--author "..."] [--locale en-US|en-GB]';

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
const madePrompt = opt('--prompt') || (generated ? `A four-room adventure called ${title}: find the way out of a locked house.` : `A one-room adventure called ${title}: find the way out of a locked room.`);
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
  ? `the hero, ${heroWho}: bright, warm and playful, clear enough for anyone to follow`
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
    tagline: generated ? 'A locked house, and two keys somewhere in it.' : 'One room, one locked door.',
    ...(author ? { author } : {}),
    difficulty: 'easy',
    estimated_minutes: 5,
    difficulty_rating: 1,
    play_time: generated ? '10-20 min' : '2-5 min',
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
      empty: { look: ['Bare wall.'], hand: ['Nothing there to grab.'], talk: ['Hello? No. Nobody there.'] },
      self: { look: ["That's me. Still here."], hand: ['I pat my pockets. All present.'], talk: ['Talking to myself again. At least I listen.'] },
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
// the showcase card as the Play page shows it now (CLAUDE.md → Metadata for cards): a spoiler-free tagline, tags,
// play_time, the cover and the credits; no maker line and no prompt (the ask goes in design.md)
const showMeta = {
  ...adventure.metadata, audience, rooms: 4, difficulty_rating: 3, estimated_minutes: 15,
  tags: ['theme: mystery', 'style: pixel art', 'feature: narrated opening'],
  credits: 'Stand-in art, sounds, music and voices made by code for this game (tools/advkit, tools/sfx.py, tools/chiptune.py), replaced as the real ones arrive.',
};

// ── design.md ──
if (generated) write('design.md', `# ${title}: design

Scaffolded by \`tools/new-adventure.mjs --template showcase\`. The builder's ask: "${madePrompt}"

This doc follows the approved concept doc (the agent guide, Dark Factory → Phase 0: nothing is built before the
owner approves it). Replace each section with the concept's; keep it true as the game changes (the agent guide says
what goes in each). The scaffold's own content (a study, a hall, a garden, a gate, two keys) is a worked example of
every pattern, to be replaced, not kept.

## Pitch

One or two sentences: who the hero is, where and when, what they want, what stands in the way.

## Rooms

| View | What's there | Exits |
| --- | --- | --- |
| \`room\` (the study, the anchor room) | the door (locked), the desk drawer (the brass key) | the door to the hall, once unlocked |
| \`hall\` | the portrait (the clue: a blue flowerpot), the cellar hatch (a warned death) | the study, the garden |
| \`garden\` | the blue flowerpot (the iron key), a crow (stateless) | the hall, the gate |
| \`gate\` | the iron gate (locked) | the garden, the gate (the win, once open) |

## Puzzle chain

1. Hand the **desk drawer**: the **brass key**.
2. Use the **brass key** on the **door**: the hall.
3. Look at the **portrait**: a blue flowerpot.
4. Hand the **blue flowerpot** in the garden: the **iron key**.
5. Use the **iron key** on the **gate**, then walk through it: the win.

## Items

| Item | Where | Used on |
| --- | --- | --- |
| \`brass_key\` | the desk drawer | the door |
| \`gate_key\` | under the blue flowerpot | the iron gate |

## Deaths

${audience === 'young'
    ? 'None, ever: this is a gentle game (metadata.audience "young"), and the validator errors on a game_over that loses. Take the cellar hatch out.'
    : 'The cellar hatch: the first step only warns (a line in the hero\'s voice), the second is the death, staged before its card (a pose, a shake, a thud), the card read by the narrator. Several more, spread through the rooms, each warned or seen first (Ground Rule 23).'}

## The opening

Three scenes, about 25 s: the garden (who, where, when; the crow flying across), the hall (the door slammed), the
study (a cut onto the first room). Four narrator lines (\`scripts/lines.py\` NARRATION).

## Hero

${hero[0].toUpperCase()}${hero.slice(1)}. Voice: ${heroVoice}. Until the real sheets are drawn ${PR.he} ${vb('is', 'are')} a plain stand-in (\`scripts/build_standins.py\`); \`scripts/runbook.json\` has the model sheet, walk, talk and pose steps.

## Art

The house style (\`docs/ART_GUIDE.md\` → The House Style): 480x270 pixel art. The rooms are flat stand-ins in the
layouts their prompts ask for, so the game is playable now; \`make.py pictures\` draws each real one (the anchor room
first, from text with only a pixel-size reference; every other picture with it attached). Once a room is approved,
rewrite its prompt here to describe what was drawn: the script, the hotspots and the prompt tell the same story.

## Sound and voices

Stand-in sounds and music from \`scripts/make_audio.py\`; every line murmured until recorded. \`make.py voices\`
records the cast (the casting's picks, \`voice_id\` on each runbook step; the narrator is David) within
\`scripts/caps.json\`.

## Proof

\`python3 scripts/make.py check showcase prove\`: 0 errors, the checklist, 0 soft-locked.

## Rounds

One line per panel round: its scores and what it fixed (the game's own record; the repository's
docs/HISTORY.md is for the engine's maintainers).
`);
else write('design.md', `# ${title}: design

Scaffolded by \`tools/new-adventure.mjs\`. Replace each section; the agent guide
(\`.claude/skills/adventure-builder/SKILL.md\`) says what goes in each. The builder's ask: "${madePrompt}"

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
    ? 'None, ever: this is a gentle game (metadata.audience "young"), and the validator errors on a game_over that loses. A wrong move gets a funny, harmless answer instead.'
    : 'None yet. Every death needs a warning first (a line, a sound or a sign the player can read in time), its own sound and card, and Undo.'}

## Hero

Not yet: the game is played without a visible hero. See the agent guide, "Character Sprite".

## Art

No paintings yet: each object is drawn as a labelled box, so the game is playable now. Background prompts, sprites
and icons: \`docs/ART_GUIDE.md\`.

## Sound and voices

None yet. See the agent guide, "Sound and Voices".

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
    ['intro_1', 'Right. The study, the hall, the garden and the gate. And me, locked in the wrong end of it.'],
    ['intro_2', 'Somebody turned the key on me. There has to be another one in here somewhere.'],
  ];
  const PAYOFF = [['drawer_key', 'I slide the drawer open. A small brass key! Mine now.'],
    ['door_opens', 'The key turns with a clunk, and the door swings open.'],
    ['gate_key', 'Under the blue pot, just like the portrait said. A big iron key, cold as a fish.'],
    ['gate_opens', 'The old lock grinds, gives, and the gate swings out onto the lane.']];
  const WIN_LINE = "I'm out! Fresh air at last, and two keys heavier than when I started.";
  // the win card remembers how the player did it: one part shown by condition, each said in turn (voice_parts)
  const EPILOGUE = [['win_rattled', 'tried_door', 'Next time I check the drawer before I rattle the door.'],
    ['win_straight', null, 'Straight to the drawer, like I had done it a hundred times.']];
  // the platform narrator (David, ElevenLabs ppLqTilh7rH7fbUVlXsf): the opening's back story, every death card, and
  // one closing line on the win card. Second or third person, dry, warm, wry: never the hero's own voice.
  const NARRATION = [
    ['intro_narr_01', `A house at the end of a lane, one grey afternoon.`],
    ['intro_narr_02', `${hero[0].toUpperCase()}${hero.slice(1).split(/,| with | wearing /)[0]} came to look round it. Nobody mentioned the locks.`],
    ['intro_narr_03', 'Then a door shut, a key turned, and footsteps went away down the lane.'],
    ['intro_narr_04', 'Which left the study, and one way out of it.'],
  ];
  const DEATH_HATCH = 'You went down the cellar steps in the dark. There were fewer of them than you thought. Look before you leap, and light before you look.';
  const WIN_NARR = 'And the house went back to waiting for the next visitor. It has a lot of keys.';
  write('scripts/lines.py', `"""${title}: every voiced line, by clip, in one place. build_adventure.py says them, make_audio.py makes a stand-in
murmur for each (audio/voice/standin/<clip>.mp3, so the opening, the deaths and the win are paced and heard before the
real takes exist), and build_adventure.py checks that scripts/runbook.json's voice steps ask for exactly these words.
Reword a line here AND in that step; its recording (audio/voice/<clip>.mp3, by exact text) then goes silent until the
new take is recorded (make.py voices) and installed (make.py audio).
"""
STANDIN_DIR = 'audio/voice/standin'

# the hero's first words, said beat by beat as the opening lands in the study (a sequence whose beats wait for each voice)
OPENING = [
${OPENING.map(([c, t]) => `    (${JSON.stringify(c)}, ${JSON.stringify(t)}),`).join('\n')}
]

# the payoffs: the lines said where points are scored
DRAWER_KEY = ${JSON.stringify(PAYOFF[0][1])}
DOOR_OPENS = ${JSON.stringify(PAYOFF[1][1])}
GATE_KEY = ${JSON.stringify(PAYOFF[2][1])}
GATE_OPENS = ${JSON.stringify(PAYOFF[3][1])}

# the win card's line, in the hero's own words (Ground Rule 15: titled, voiced, first person)
WIN_LINE = ${JSON.stringify(WIN_LINE)}

# the card's epilogue: one part by what the player did (clip, the flag that shows it or None for the other, words)
EPILOGUE = [
${EPILOGUE.map(([c, f, t]) => `    (${JSON.stringify(c)}, ${f ? JSON.stringify(f) : 'None'}, ${JSON.stringify(t)}),`).join('\n')}
]

# the platform narrator: the opening's back story (setting.intro_scenes), the death card, the win card's last word
NARRATION = [
${NARRATION.map(([c, t]) => `    (${JSON.stringify(c)}, ${JSON.stringify(t)}),`).join('\n')}
]
DEATH_HATCH = ${JSON.stringify(DEATH_HATCH)}
WIN_NARR = ${JSON.stringify(WIN_NARR)}

HERO_LINES = dict(OPENING + [('drawer_key', DRAWER_KEY), ('door_opens', DOOR_OPENS), ('gate_key', GATE_KEY),
                             ('gate_opens', GATE_OPENS), ('win', WIN_LINE)] + [(c, t) for c, _, t in EPILOGUE])
NARRATOR_LINES = dict(NARRATION + [('death_hatch', DEATH_HATCH), ('win_narr', WIN_NARR)])
STANDIN = {**HERO_LINES, **NARRATOR_LINES}

# Everyone who speaks, by the \`speaker\` their lines carry ("hero": the hero's lines, which carry none; "narrator": the
# opening, the death cards and the win card's last word), and how they sound. runbook.json needs a voice step for each
# (build_adventure.py refuses one without), and make.py check lists any speaker with silent lines and no step
# (tools/advkit/runbook.py --coverage). Add a character here and a step there together.
SPEAKERS = ${pyDict(Object.fromEntries([['hero', heroVoice], ['narrator', 'the platform narrator, David: measured, unhurried, dry, warm and a little wry'], ...speakers.map((s) => [s.name, s.voice])]), 0)}
`);

  write('scripts/build_adventure.py', `#!/usr/bin/env python3
"""${title}: adventure.json is made by this script. Edit this, never the JSON, then rebuild:

    python3 scripts/make.py adventure check      (from the adventure folder)

It uses tools/advkit (see tools/advkit/README.md): effects and conditions are UPPER CASE helpers, I() is one
interaction, obj()/item() build objects and items, write_json() writes the canonical format.

The house style from the first build, on stand-ins drawn on the 480x270 game grid until the real pictures arrive
(make.py pictures draws each through the Gemini API, one at a time): four rooms (the study, the hall, the garden, the
gate), the hero (sprites/standin/, advkit.sprites.standin_hero, hard-edged; real sheets named in sprites/hero.json
replace them set by set), a floor per room from its mask (advkit.floors), a 20-30 s narrated opening in three
scenes (setting.intro_scenes; the narrator's lines in lines.py), the hero talking to camera on every line, a warned
death staged before its card, three secrets, a password, hover names, the chimes, footsteps and music
(make_audio.py), a walk-out through the gate before the win, look ranges, the card and its cover.
Replace the rooms, the chain and the words with the approved concept's (design.md), keeping each pattern.
"""
import os, sys
${ENGINE}
import json
from advkit.adventure import *
from advkit import voice as voicekit, floors, walk
from lines import (OPENING, DRAWER_KEY, DOOR_OPENS, GATE_KEY, GATE_OPENS, WIN_LINE, EPILOGUE, NARRATION, DEATH_HATCH,
                   WIN_NARR, HERO_LINES, NARRATOR_LINES, STANDIN, STANDIN_DIR, SPEAKERS)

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

def check_runbook_lines():
    """scripts/runbook.json's hero_voice and narrator_voice steps must ask for exactly lines.py's words (until they are
    done), and every speaker in lines.py's SPEAKERS must have a voice step (its "speaker"; the hero's: hero_voice)."""
    rb = json.load(open(os.path.join(HERE, 'runbook.json'), encoding='utf-8'))
    voiced = {s.get('speaker') or 'hero' for s in rb['steps'] if s.get('kind') in ('voice', 'unvoiced')}
    missing = [n for n in SPEAKERS if n not in voiced]
    if missing:
        sys.exit(f'runbook.json has no voice step for {", ".join(missing)} (lines.py SPEAKERS): add one '
                 '({"kind": "unvoiced", "speaker": <name>, "voice": <how they sound>, ...}) with the character')
    for sid, want in (('hero_voice', HERO_LINES), ('narrator_voice', NARRATOR_LINES)):
        st = next((s for s in rb['steps'] if s['id'] == sid), None)
        if st is None or (st.get('done_when') and have(st['done_when'])):
            continue
        if {l['clip']: l['text'] for l in st['lines']} != want:
            sys.exit(f'runbook.json {sid} asks for other words than lines.py: change both together')

# ── the pixel grid ───────────────────────────────────────────────────────────────────────────────────────────────
# 480x270 game pixels (ART_GUIDE → The House Style): every room is read on its own grid and drawn back 4x
# (build_rooms.py), every sprite pixel is one game pixel (scale 2.0), and tools/check-pixel-art.py proves it.
PIXEL = {'width': 480, 'height': 270}
SCALE = 2.0

def painting(view):
    """The room's picture: the real one (backgrounds/<view>.webp, from build_rooms.py) or the stand-in."""
    return f'backgrounds/{view}.webp' if have(f'backgrounds/{view}.webp') else f'backgrounds/standin/{view}.png'

def floor(view):
    """The walk_area traced from the room's floor mask (build_floors.py; CLAUDE.md rule 16), 14 units in from the
    painted floor front and back and about half ${PR.his} stance sideways."""
    return floors.walk_area_from_mask(os.path.join(SCN, f'backgrounds/floor_masks/{view}.png'), inset=(22, 14))

# ── the hero ─────────────────────────────────────────────────────────────────────────────────────────────────────
# sprites/standin/hero.json is the stand-in build_standins.py draws (hard-edged, on the game grid). As the real sheets
# arrive (runbook.json's hero_* steps, drawn by make.py pictures and read on the grid by the script that keys them),
# that script writes sprites/hero.json:
#   {"sets": {"walk": {"file": "sprites/hero_walk.png", "frame_width": .., "frame_height": .., "columns": 6,
#                      "stride_px": ..}}}
# and every set it names replaces the stand-in's. Every sheet is drawn one sheet pixel to one game pixel (scale 2.0).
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
            'frame_height': s['frame_height'], 'scale': SCALE}
# Pace first (about 9 s across the screen), then the legs: the frame rate that keeps the planted foot still for the
# drawn stride (advkit.walk; the agent guide, "Walking: the standard method"). Steps play on frames 0 and columns/2.
W_ = HERO['walk']
PACE = walk.numbers(W_['stride_px'] * SCALE, columns=W_['columns'], seconds_across=9.0)
STEPS = [f'audio/steps/wood_step_{i}.mp3' for i in range(1, 7)]
character = {
    'name': 'hero',
    'sprite_sets': {
        'idle': hero_set('idle', frame_rate=2, directions=['down'], talk='talk'),
        'walk': hero_set('walk', frame_rate=PACE['frame_rate'], directions=['right']),
        'talk': hero_set('talk', frame_rate=0, directions=['down']),   # four mouths the voice drives
    },
    **{k: hero_set('idle')[k] for k in ('frame_width', 'frame_height', 'scale')},
    'shadow': {'width': 50, 'height': 10, 'color': 'rgba(30,20,25,0.7)', 'opacity': 0.8, 'offset_y': -3},
    'walk_speed': PACE['walk_speed'],
    # the hero always talks on screen, to camera, thinking aloud included (Ground Rule 27; CLAUDE.md User Preferences)
    'lip_sync': 'always',
    'talk_facing': 'camera',
    **({'footsteps': {'sounds': STEPS, 'volume': 0.35}} if all(have(s) for s in STEPS) else {}),
}

# ── the rooms: the study (start), the hall, the garden, the gate ──────────────────────────────────────────────────
# Every way out answers Look, Move and Hand the same everywhere (the exit-verbs lint), and the hero walks to the
# edge before the room changes. Replace these with the approved concept's map (design.md → Rooms).
def exit_to(id_, name, desc, x, w, to, at, stand):
    go = [VIEW(to, at=at)]
    return obj(id_, name, desc, x, 260, w, 400, [I('look', SAY(desc)), I('move', go), I('hand', go)],
               color='rgba(90,140,200,0.35)', walk_to=stand, look_range=False)

drawer_closed = ST('drawer', 'closed')
door_locked, door_open = ST('door', 'locked'), ST('door', 'open')
gate_locked, gate_open = ST('gate', 'locked'), ST('gate', 'open')

# A warned death, King's Quest style (Ground Rule 23): the first careless try only warns, the second kills, and the
# death is a little scene before the narrator's card (a pose on the hero where ${PR.he} ${vb('stands', 'stand')}, a cue and a sound: the
# death-staging lint), never words cutting to a card.
FALL = play_pose(steps=[{'sprite_set': 'idle', 'seconds': 0.9, 'effects': [CUE('shake'), *SFX('audio/thud.mp3')]}],
                 then=[DIE('Mind the Step', DEATH_HATCH, **({'voice': V('death_hatch', DEATH_HATCH)} if V('death_hatch', DEATH_HATCH) else {}))])
HATCH_WARN = [SAY("It's pitch black down there. I'm not climbing into that blind.")]

# The ending: ${PR.he} ${vb('walks', 'walk')} out through the open gate (traverse: hide_at_end, ${PR.he} ${vb('is', 'are')} gone), then the win card: ${PR.his} line,
# the part for how it was played (voice_parts says each in turn) and the narrator's last word (narrator: True).
def _part(clip, flag, text):
    p = {'text': text, **({'when': [F(flag)]} if flag else {'when': [NF(f) for _, f, _ in EPILOGUE if f]})}
    return {**p, 'voice': V(clip, text)} if V(clip, text) else p
WIN_CARD = WIN('Out!', WIN_LINE, **({'voice': V('win', WIN_LINE)} if V('win', WIN_LINE) else {}),
               epilogue=[_part(*e) for e in EPILOGUE]
                        + [{'text': WIN_NARR, 'narrator': True, **({'voice': V('win_narr', WIN_NARR)} if V('win_narr', WIN_NARR) else {})}],
               voice_parts=True)
WALK_OUT = [SEQ(BEAT(TRAVERSE([(480, 600), (480, 560), (480, 540)], 1.6, 'walk', hide_at_end=True, then=[WIN_CARD])),
                locked=True)]

study = [
    obj('door', 'Door', 'A heavy wooden door with a brass lock.', 640, 170, 180, 370, [
        I('look', SAY("A heavy wooden door. The brass lock is the only shiny thing in the room."), [door_locked]),
        I('look', SAY("The door stands open onto the hall.")),
        I('use_item', [SS('door', 'open'), SHOW('door_open'), SCORE('door_opened', 5), *SFX('audio/key_turn.mp3'),
                       SAY(DOOR_OPENS, 'door_opens')], [door_locked], item='brass_key'),
        I('use_item', SAY("It's open already."), item='brass_key'),
        I('hand', [SAY('Locked. The keyhole is small and brass.'), SF('tried_door')], [door_locked]),
        I('hand', [VIEW('hall', at=(140, 640))]),
        I('move', [SAY("It's locked. Something in here must open it."), SF('tried_door')], [door_locked]),
        I('move', [VIEW('hall', at=(140, 640))]),
    ], state='locked', color='rgba(150,110,70,0.45)', walk_to=(730, 600, 'up'), look_range=False),
    obj('drawer', 'Desk Drawer', 'A desk drawer, slightly ajar.', 175, 476, 230, 52, [
        I('look', SAY('A desk drawer, open a crack. Something glints inside.'), [drawer_closed]),
        I('look', SAY('An empty drawer.')),
        I('hand', [SAY(DRAWER_KEY, 'drawer_key'), *SFX('audio/drawer.mp3'), ADD('brass_key'),
                   SS('drawer', 'open'), SCORE('key_found', 5)], [drawer_closed]),
        I('hand', SAY('Empty. I already took the key.')),
    ], state='closed', color='rgba(120,90,60,0.45)', walk_to=(300, 618, 'up')),
    # the open doorway, shown when the key turns (build_standins.py draws the stand-in on the game grid)
    prop('door_open', 'Open Door', 730, 540, sprite('sprites/standin/door_open.png', 90, 139, scale=SCALE, pass_through=True),
         visible=False),
]
hall = [
    exit_to('hall_back', 'The Study', 'Back into the study.', 0, 90, 'room', (700, 620), (60, 640, 'left')),
    exit_to('hall_on', 'The Garden', 'A doorway out to the garden. Daylight, and birds.', 870, 90, 'garden', (130, 640), (900, 640, 'right')),
    obj('hatch', 'Cellar Hatch', 'An open hatch in the floor, steps going down into the dark.', 390, 500, 180, 50, [
        I('look', SAY("The cellar hatch is open. Stone steps, then nothing but dark.")),
        *WARNED('hatch_warned', HATCH_WARN, [FALL], verb='move'),
        *WARNED('hatch_warned', HATCH_WARN, [FALL], verb='hand'),
    ], color='rgba(40,30,40,0.5)', walk_to=(480, 600, 'up')),
    obj('portrait', 'Portrait', 'A portrait of a stern old woman in a garden.', 380, 150, 200, 220, [
        I('look', [SAY("Great-aunt somebody, leaning on a blue flowerpot like she owns it. Which she probably did."), SF('portrait_seen')]),
        I('hand', SAY("It's screwed to the wall. She's not going anywhere, and neither is her pot.")),
        I('talk', SAY("Afternoon. Lovely pot.")),
    ], walk_to=(480, 620, 'up')),
]
garden = [
    exit_to('garden_back', 'The Hall', 'Back into the house.', 0, 90, 'hall', (820, 640), (60, 640, 'left')),
    exit_to('garden_on', 'The Gate', 'The path runs on round the side of the house to the gate.', 870, 90, 'gate', (130, 640), (900, 640, 'right')),
    obj('blue_pot', 'Blue Flowerpot', 'A blue flowerpot full of geraniums.', 600, 470, 90, 80, [
        I('look', SAY('A blue flowerpot. The same blue as the one in the portrait.')),
        I('hand', [SAY(GATE_KEY, 'gate_key'), ADD('gate_key'), SF('pot_lifted'), SCORE('gate_key', 5)], [NF('pot_lifted')]),
        I('hand', SAY('Nothing else under there but a worm, and he was here first.')),
    ], color='rgba(70,110,200,0.45)', walk_to=(645, 610, 'up')),
    # a creature with no state (Ground Rule 25: a living world): it answers where ${PR.he} ${vb('stands', 'stand')} and flies off on a Hand,
    # back next visit (object leave, ADVENTURE_SCHEMA → Coming and going)
    *creature('garden_crow', 'Crow', 'A crow on the wall, watching me.', (300, 330),
              "A crow on the wall. It's looking at my pockets.", "It hops away from my hand and flaps off over the wall.",
              [SAY("Hello, crow."), SF('crow_greeted')],
              sprite('sprites/standin/crow.png', 14, 12, columns=2, frame_rate=1.5, scale=SCALE),
              stateless=True, flee=([(420, 160), (700, -40)], 1.4, 'right'), size=(40, 36)),
]
gate = [
    exit_to('gate_back', 'The Garden', 'Back round to the garden.', 0, 90, 'garden', (820, 640), (60, 640, 'left')),
    obj('gate', 'Iron Gate', 'A tall iron gate onto the lane, locked.', 380, 170, 200, 370, [
        I('look', SAY('A tall iron gate, and the lane beyond it. The lock is the size of my fist.'), [gate_locked]),
        I('look', SAY('The gate stands open. The lane, and the way home.')),
        I('use_item', [SS('gate', 'open'), SHOW('gate_open'), SCORE('gate_opened', 5), *SFX('audio/key_turn.mp3'),
                       SAY(GATE_OPENS, 'gate_opens')], [gate_locked], item='gate_key'),
        I('use_item', SAY('It\\'s open. No need to lock it again.'), item='gate_key'),
        I('use_item', SAY('That key is far too small for a lock this big.'), [gate_locked], item='brass_key'),
        I('hand', [SAY('Locked tight. It rattles, and that is all it does.'), *SFX('audio/gate_rattle.mp3')], [gate_locked]),
        I('hand', WALK_OUT),
        I('move', SAY('Not through a locked gate, I\\'m not.'), [gate_locked]),
        I('move', WALK_OUT),
    ], state='locked', color='rgba(60,60,70,0.45)', walk_to=(480, 600, 'up'), look_range=False),
    prop('gate_open', 'Open Gate', 480, 540, sprite('sprites/standin/gate_open.png', 100, 139, scale=SCALE, pass_through=True),
         visible=False),
]

# things that move (build_idle_life.py): drawn over the painting on the game grid, no clicks of their own
IDLE_FILE = os.path.join(HERE, 'idle_life.json')
IDLE = json.load(open(IDLE_FILE, encoding='utf-8')) if os.path.exists(IDLE_FILE) else {}
idle = {v: [prop(k, d['name'], *d['position'], d['sprite']) for k, d in IDLE.items() if d['view'] == v]
        for v in ('room', 'hall', 'garden', 'gate')}
objects = study + hall + garden + gate + [o for v in idle.values() for o in v]

# Items with their own art: pocket(id, name, desc, icon, look) wants items/<id>.png (the built-in icon is the
# fallback). Each item has its own catch-all line for things it doesn't fit (no {object}: a line that can be recorded).
def key_item(id_, name, desc, look, fb):
    if have(f'items/{id_}.png'):
        return pocket(id_, name, desc, 'key', SAY(look), fallback=fb)
    return item(id_, name, desc, SAY(look), icon='key', fallback=fb)
items = [
    key_item('brass_key', 'Brass Key', 'Still warm from the drawer.', "A small brass key. It looks about the size of that door's lock.",
             "The brass key doesn't go with that."),
    key_item('gate_key', 'Iron Key', 'A big iron key, cold as a fish.', 'A big iron key. Made for a big iron lock.',
             "The iron key won't do anything there."),
]

# ── the opening: a narrated animated intro (20-30 s, three scenes that dissolve), then the hero's first words ─────
# The model is Follow the Water's and Halfmoon's (agent guide → The Opening Cinematic): a lead-in (who, where, when),
# the inciting event moving on screen with a sound, the landing on the first room's picture with a cut. The
# narrator's lines are captions on stand-in murmurs until David's takes are recorded (make.py voices).
def narr(clip, text, pause=0.3):
    v = V(clip, text)
    return {'text': text, **({'voice': v} if v else {}), 'pause': pause}
CROW_FLY = {'file': 'sprites/standin/crow.png', 'frame_width': 14, 'frame_height': 12, 'columns': 2, 'frame_rate': 6,
            'scale': SCALE, 'at': [-40, 200], 'move': {'to': [1000, 120], 'seconds': 7.0, 'delay': 1.0}}
INTRO = [
    {'background': painting('garden'), 'loop': 'audio/ambient_room.mp3', 'loop_volume': 0.35, 'fade_in': 2.0,
     'camera': {'from': {'zoom': 1.15, 'x': -60, 'y': -30}, 'to': {'zoom': 1.0, 'x': 0, 'y': 0}, 'seconds': 9.0},
     'sprites': [CROW_FLY], 'lines': [narr(*NARRATION[0]), narr(*NARRATION[1])], 'hold': 9.0, 'tail': 0.3,
     'transition': 'dissolve', 'transition_seconds': 1.6},
    {'background': painting('hall'), 'loop': 'audio/ambient_room.mp3', 'loop_volume': 0.35,
     **({'sounds': [{'file': 'audio/door_slam.mp3', 'at': 0.8, 'volume': 0.5}]} if have('audio/door_slam.mp3') else {}),
     'camera': {'from': {'zoom': 1.0, 'x': 0, 'y': 0}, 'to': {'zoom': 1.12, 'x': 0, 'y': 20}, 'seconds': 6.0},
     'lines': [narr(*NARRATION[2])], 'hold': 6.0, 'tail': 0.2, 'transition': 'dissolve', 'transition_seconds': 1.6},
    {'background': painting('room'), 'loop': 'audio/ambient_room.mp3', 'loop_volume': 0.35,
     'lines': [narr(*NARRATION[3])], 'hold': 4.0, 'tail': 0.3, 'transition': 'cut'},
]
opening = SEQ(
    BEAT(SAY(OPENING[0][1], OPENING[0][0], lock=True), wait=1.2),          # as the room finishes fading in
    *[BEAT(SAY(t, c), after_voice=True, wait=0.4) for c, t in OPENING[1:]])

# ── secrets for replay (CLAUDE.md User Preferences): named by the deed, never by the recipe, read from flags the game
# already sets, never needed to win; the win card counts them and leaves the rest ??? ──────────────────────────────
SECRETS = [
    {'id': 'rattled', 'title': 'Tried the door first', 'when': [F('tried_door')]},
    {'id': 'leaned', 'title': 'Looked into the dark and lived', 'when': [F('hatch_warned')]},
    {'id': 'crow', 'title': 'Passed the time of day', 'when': [F('crow_greeted')]},
]

SOUNDS = {k: f'audio/{k}.mp3' for k in ('item_pickup', 'combine', 'score', 'win') if have(f'audio/{k}.mp3')}
HINTS = {
    'room': [H('Look around the room. Something here must open that door.', nudge='That door has a lock. Locks have keys.'),
             H('The desk drawer is open a crack. I should open it all the way.', [NHAS('brass_key')],
               nudge='Desks have drawers, and drawers have things in them.'),
             H('Click the brass key in your items, then click the door.', [HAS('brass_key'), door_locked],
               nudge='A brass key, and a door with a brass lock...'),
             H('The door is open. The hall is through it.', [door_open], nudge='The way out of here is open.')],
    'hall': [H('Not the cellar: the garden is through the doorway on the right.', nudge='Daylight to the right.'),
             H('The portrait shows a blue flowerpot. The garden might have one.', [F('portrait_seen'), NHAS('gate_key')],
               nudge='She looks very pleased with that pot.')],
    'garden': [H('Look under the blue flowerpot.', [NHAS('gate_key')], nudge='One of these pots is a very particular blue.'),
               H('The gate is round the side, to the right.', [HAS('gate_key')], nudge='A key that big wants a gate.')],
    'gate': [H('Use the iron key on the gate.', [HAS('gate_key'), gate_locked], nudge='A big key, a big lock.'),
             H('The gate is open. Walk through it.', [gate_open], nudge='The lane, and home.')],
}
def view(id_, name, objs, at, **kw):
    return {'id': id_, 'name': name, 'background_key': id_, 'background_file': painting(id_),
            'objects': [o['id'] for o in objs], 'character': {'x': at[0], 'y': at[1], 'facing': at[2], 'sprite_set': 'idle'},
            'walk_area': floor(id_), 'hints': HINTS[id_], **kw}

adventure = {
    'schema_version': '1.0',
    'metadata': {**${pyDict(showMeta, 4)},
                 **({'cover': 'covers/cover.webp'} if have('covers/cover.webp') else {})},
    'setting': {**${pyDict(adventure.setting, 4)}, 'max_score': 20,
                'pixel_art': PIXEL,
                'intro_scenes': INTRO,
                'wake': {'hold_seconds': 0.3, 'fade_seconds': 1.2},
                'hover_names': True,   # the lit cursor and the thing's name (on by default; the house keeps it on)
                'saves': True,         # Save, Restore and Continue (on by default)
                'secrets': SECRETS,
                'look_range': 220,     # small details make ${PR.him} walk closer to look (ADVENTURE_SCHEMA → Look range)${young ? `
                'subtitle_scale': 1.2,   # a little bigger, easier to read
                'simple_verbs': True,    # one smart click: Hand if it answers, else Look` : ''}
                **({'sounds': SOUNDS} if SOUNDS else {}),
                **({'ambient_audio': 'audio/ambient_room.mp3'} if have('audio/ambient_room.mp3') else {}),
                **({'music': 'audio/music_room.mp3', 'music_volume': 0.3} if have('audio/music_room.mp3') else {})},
    'views': [
        view('room', 'The Study', study + idle['room'], (480, 640, 'down'),
             ambient_lighting={'flicker': False, 'lights': [light(0.16, 0.27, 0.22, [150, 180, 255], 0.35, 0.2, 0.2, 0)]}),
        view('hall', 'The Hall', hall + idle['hall'], (140, 640, 'right'),
             ambient_lighting={'flicker': False, 'lights': [light(0.95, 0.55, 0.25, [255, 240, 200], 0.3, 0.2, 0.15, 0)]}),
        view('garden', 'The Garden', garden + idle['garden'], (130, 640, 'right'),
             ambient_lighting={'flicker': False, 'lights': [light(0.3, 0.1, 0.4, [255, 236, 180], 0.3, 0.15, 0.12, 0)]}),
        view('gate', 'The Gate', gate + idle['gate'], (130, 640, 'right'),
             ambient_lighting={'flicker': False, 'lights': [light(0.5, 0.35, 0.3, [255, 236, 180], 0.3, 0.15, 0.12, 0)]}),
    ],
    'items': items,
    'combinations': [],
    'objects': objects,
    'character': character,
    'phases': [{'id': 'start', 'name': 'The house', 'on_enter': [opening]}],
}

# A password a player is shown on reaching the hall, which starts a fresh game there (ADVENTURE_SCHEMA → Passwords):
# its state is the route's own, replayed through the engine (never a hand-typed list), so it can't drift.
ROUTE = json.load(open(os.path.join(HERE, 'playthrough', 'route.json'), encoding='utf-8'))
TO_HALL = ROUTE[:next(i for i, s in enumerate(ROUTE) if s.get('do') == 'note' and s.get('text') == 'The hall')]
adventure['setting']['passwords'] = [password_from_route(adventure, TO_HALL, 'hall', 'Into the hall', 'HALLWAY',
                                                         reveal_when=[door_open])]

if __name__ == '__main__':
    check_runbook_lines()      # the voice steps ask for the words the game says
    check_score(adventure)      # max_score is exactly the points on offer
    check_views(adventure)      # every object is in exactly one view
    voicekit.attach(adventure, VOICES, keys=(('text', 'voice'), ('nudge', 'nudge_voice')))
    write_json(adventure, OUT)
    print(f"wrote {os.path.relpath(OUT)}: {len(adventure['views'])} views, {len(objects)} objects, {len(items)} items; "
          f"walk {PACE['walk_speed']} units/s at {PACE['frame_rate']} fps ({PACE['seconds_across']} s across)")
`);

  write('scripts/build_standins.py', `#!/usr/bin/env python3
"""${title}: the stand-ins that let the game walk, talk and be judged before its art exists, all drawn by code on the
480x270 game grid (every pixel a hard 4x4 block in a room, one sheet pixel per game pixel in a sprite), so
tools/check-pixel-art.py passes from the first build. Run from anywhere (make.py art runs it first):

    python3 adventures/<id>/scripts/build_standins.py

Writes (never over the real art, which lives under other names):
  sprites/standin/hero_{idle,walk,talk}.png + hero.json   advkit.sprites.standin_hero at HERO_H game pixels, its edges
                                                          made hard (no half-transparent pixel): idle (4), walk on the
                                                          standard cycle (6, strides on 0 and 3), talk (4 mouths)
  sprites/standin/door_open.png, gate_open.png, crow.png  the open door and gate, a two-frame crow
  backgrounds/standin/{room,hall,garden,gate}.png         flat stand-in rooms in the layouts runbook.json's prompts ask for
  backgrounds/raw/pixel_size_ref.png                      the pixel-size reference the anchor room's prompt attaches
                                                          (480x270 blocks drawn back at 1920x1080, nothing to copy)
  backgrounds/raw/anchor.png                                  what the other rooms' prompts attach: the anchor room's raw
                                                          picture (backgrounds/raw/room.png) once it exists, else the stand-in
  sprites/raw/walk_guide.png                              advkit.refs.walk_guide: the stick-leg guide the walk step attaches
  sprites/raw/hero_model.png                              the model the later hero steps attach: the model sheet
                                                          (sprites/raw/hero_idle_raw.png) once it exists, else the stand-in
"""
import os, shutil, sys
${ENGINE}
import numpy as np
from PIL import Image, ImageDraw
from advkit import sprites, refs

def P(*parts):
    p = os.path.join(SCN, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p

# ── the hero: HERO_H game pixels tall (a third of the 270-pixel picture, like Follow the Water's 87 and Halfmoon's
# 118), drawn one sheet pixel per game pixel; the box filter's soft rim made hard, so no pixel is half see-through
HERO_H = 96
hero = sprites.standin_hero(HERO_H, out_dir=os.path.join(SCN, 'sprites', 'standin'), columns=6)
for k, f in hero['files'].items():
    p = os.path.join(SCN, 'sprites', 'standin', f)
    a = np.asarray(Image.open(p).convert('RGBA')).copy()
    a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    Image.fromarray(a).save(p)

# ── the rooms: drawn at 480x270 game pixels, saved 4x with nearest-neighbour (1920x1080 in hard 4x4 blocks).
# g(x, y) turns 960x720 units into game pixels (x / 2, y * 0.375). Layouts match runbook.json's prompts and the
# hotspots in build_adventure.py.
OUTLINE = (36, 30, 40)
def g(x, y):
    return (round(x / 2), round(y * 0.375))
def room(wall, floor_c, skirting=(70, 56, 64)):
    im = Image.new('RGB', (480, 270), wall)
    d = ImageDraw.Draw(im)
    d.rectangle([*g(0, 540), *g(960, 720)], fill=floor_c)
    d.rectangle([*g(0, 522), *g(960, 540)], fill=skirting)
    return im, d
def rect(d, a, b, fill, outline=OUTLINE):
    d.rectangle([*g(*a), *g(*b)], fill=fill, outline=outline)
def save_room(im, name):
    im.resize((1920, 1080), Image.NEAREST).save(P('backgrounds', 'standin', f'{name}.png'))
def door_way(d, x0, x1):           # a way out at a side edge: a darker opening, clearly a door
    rect(d, (x0, 260), (x1, 540), (40, 34, 44))

# the study: a door on the right (locked), a desk with a drawer on the left, a window high on the left
im, d = room((112, 98, 128), (122, 88, 60))
for y in range(560, 720, 40):
    d.line([g(0, y), g(960, y)], fill=(108, 78, 54))
rect(d, (630, 160), (830, 540), (72, 50, 36)); rect(d, (640, 170), (820, 540), (150, 104, 64))
rect(d, (660, 190), (800, 340), (138, 95, 58)); rect(d, (660, 370), (800, 520), (138, 95, 58))
d.rectangle([*g(785, 366), *g(805, 386)], fill=(222, 182, 70), outline=(60, 40, 20))
rect(d, (150, 450), (430, 470), (96, 66, 44)); rect(d, (160, 470), (420, 545), (84, 58, 40))
rect(d, (175, 476), (405, 528), (118, 84, 56))
rect(d, (160, 545), (180, 592), (70, 48, 32)); rect(d, (400, 545), (420, 592), (70, 48, 32))
rect(d, (60, 90), (250, 300), (150, 170, 196)); d.line([g(155, 90), g(155, 300)], fill=OUTLINE)
save_room(im, 'room')

# the hall: ways out left (the study) and right (the garden), a portrait, an open cellar hatch in the floor
im, d = room((98, 92, 120), (110, 82, 58))
door_way(d, 0, 90); door_way(d, 870, 960)
rect(d, (380, 150), (580, 370), (120, 96, 60)); rect(d, (396, 166), (564, 354), (96, 128, 96))
d.ellipse([*g(450, 200), *g(510, 290)], fill=(200, 170, 140), outline=OUTLINE)
rect(d, (560, 300), (590, 350), (70, 110, 200))
d.rectangle([*g(390, 500), *g(570, 550)], fill=(16, 12, 20), outline=(60, 44, 30))
save_room(im, 'hall')

# the garden: a lawn, a stone wall at the back (the crow's perch), flowerpots, ways out left and right
im, d = room((150, 184, 210), (84, 128, 70), skirting=(100, 96, 90))
rect(d, (0, 330), (960, 522), (128, 120, 112))
door_way(d, 0, 90); door_way(d, 870, 960)
for x, c in ((420, (190, 90, 60)), (600, (70, 110, 200)), (760, (190, 90, 60))):
    rect(d, (x, 480), (x + 90, 550), c)
    d.ellipse([*g(x + 5, 440), *g(x + 85, 490)], fill=(60, 140, 60), outline=OUTLINE)
save_room(im, 'garden')

# the gate: a way back left, the iron gate in the middle of a high wall, the lane beyond it
im, d = room((150, 184, 210), (128, 118, 100), skirting=(100, 96, 90))
rect(d, (0, 250), (960, 522), (118, 108, 100))
door_way(d, 0, 90)
rect(d, (380, 170), (580, 540), (170, 200, 220))
for x in range(390, 580, 24):
    d.line([g(x, 170), g(x, 540)], fill=(40, 40, 50), width=2)
d.rectangle([*g(560, 340), *g(578, 370)], fill=(60, 60, 70), outline=OUTLINE)
save_room(im, 'gate')

# the open door and gate: game-pixel sprites at scale 2.0 (90 x 139 and 100 x 139 game pixels: the hotspots' size)
def opening(w, h, leaf):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rectangle([0, 0, w - 1, h - 1], fill=(24, 20, 30, 255), outline=OUTLINE + (255,))
    dd.polygon([(w - 1, 0), (w - 18, 10), (w - 18, h - 8), (w - 1, h - 1)], fill=leaf + (255,), outline=OUTLINE + (255,))
    return im
opening(90, 139, (150, 104, 64)).save(P('sprites', 'standin', 'door_open.png'))
opening(100, 139, (60, 60, 70)).save(P('sprites', 'standin', 'gate_open.png'))

# the crow: two frames 14 x 12 game pixels (wings up, wings down)
crow = Image.new('RGBA', (28, 12), (0, 0, 0, 0))
cd = ImageDraw.Draw(crow)
for i, up in enumerate((True, False)):
    ox = i * 14
    cd.ellipse([ox + 3, 5, ox + 11, 10], fill=(28, 26, 34, 255))
    cd.rectangle([ox + 10, 4, ox + 12, 6], fill=(28, 26, 34, 255))
    cd.point((ox + 13, 5), fill=(220, 170, 60, 255))
    cd.polygon([(ox + 4, 7), (ox + 8, 7), (ox + 2, 1 if up else 11)], fill=(44, 40, 52, 255))
crow.save(P('sprites', 'standin', 'crow.png'))

# the pixel-size reference for the anchor room: 480x270 blocks of a dithered nothing, drawn back at 1920x1080, so
# the model copies the block size and nothing else (ART_GUIDE → The House Style, step 1)
# Blackmarsh's cell (a true 480x270 room drawn back at 1920x1080) is the proven one: Follow the Water's anchor was drawn
# with it and landed on a true 480 grid; outside the engine's checkout, a dithered field on the same grid stands in
proven = os.path.join(_engine_root(), 'adventures', 'blackmarsh', 'backgrounds', 'cell_day.webp')
rng = np.random.default_rng(7)
low = (rng.integers(0, 2, (270, 480, 1)) * 40 + np.linspace(60, 160, 480)[None, :, None]).astype(np.uint8)
low = np.concatenate([low, low * 0 + 90, 200 - low // 2], 2).astype(np.uint8)
if os.path.exists(proven):
    Image.open(proven).convert('RGB').save(P('backgrounds', 'raw', 'pixel_size_ref.png'))
else:
    Image.fromarray(low).resize((1920, 1080), Image.NEAREST).save(P('backgrounds', 'raw', 'pixel_size_ref.png'))

# what the other rooms' and the sheets' prompts attach: the anchor room's own picture as soon as it exists
anchor_raw = os.path.join(SCN, 'backgrounds', 'raw', 'room.png')
shutil.copyfile(anchor_raw if os.path.exists(anchor_raw) else os.path.join(SCN, 'backgrounds', 'standin', 'room.png'),
                P('backgrounds', 'raw', 'anchor.png'))

# the walk guide the walk step attaches: a 480 px tall figure, the head line at the stand-in's head size
refs.walk_guide(480, head_frac=hero['head_frac'], columns=6, out=P('sprites', 'raw', 'walk_guide.png'))

# the hero model the later hero steps attach: the model sheet once it exists, else the stand-in on blue
raw = os.path.join(SCN, 'sprites', 'raw', 'hero_idle_raw.png')
if os.path.exists(raw):
    Image.open(raw).convert('RGB').save(P('sprites', 'raw', 'hero_model.png'))
else:
    fw = hero['frame_width']
    fig = Image.fromarray(hero['sheets']['idle'][:, :fw]).resize((fw * 4, hero['frame_height'] * 4), Image.NEAREST)
    model = Image.new('RGBA', (fw * 4 + 80, hero['frame_height'] * 4 + 80), (0, 0, 255, 255))
    model.alpha_composite(fig, (40, 40))
    model.convert('RGB').save(P('sprites', 'raw', 'hero_model.png'))
print('wrote the stand-ins: sprites/standin/, backgrounds/standin/ (4 rooms), backgrounds/raw/pixel_size_ref.png, '
      'backgrounds/raw/anchor.png, sprites/raw/walk_guide.png, sprites/raw/hero_model.png')
`);

  write('scripts/build_rooms.py', `#!/usr/bin/env python3
"""${title}: each room Gemini drew (backgrounds/raw/<view>.png, made by make.py pictures) read on its own pixel grid
and drawn back on the game grid: backgrounds/source/<view>_low.png (480x270, the game pixels other scripts read) and
backgrounds/<view>.webp (1920x1080, 4x nearest-neighbour), which build_adventure.py then uses instead of the stand-in.
Follow the Water's build_rooms.py is the full-size example (ART_GUIDE → How the build scripts read the pictures).

    python3 adventures/<id>/scripts/build_rooms.py

A room whose grid isn't the anchor room's (advkit.pixgrid.same_grid) is refused: re-prompt it, never resample it.
"""
import os, sys
${ENGINE}
from PIL import Image
from advkit import pixgrid

ROOMS = ['room', 'hall', 'garden', 'gate']     # the anchor room first
RAW = os.path.join(SCN, 'backgrounds', 'raw')
anchor = os.path.join(RAW, 'room.png')
done = []
for v in ROOMS:
    raw = os.path.join(RAW, f'{v}.png')
    if not os.path.exists(raw):
        continue
    if v != 'room' and os.path.exists(anchor):
        ok, cell, ref = pixgrid.same_grid(raw, anchor)
        if not ok:
            sys.exit(f'backgrounds/raw/{v}.png is on a {cell:.2f}-pixel grid, the anchor room on {ref:.2f}: re-prompt it '
                     f'(runbook step {v}_painting), never resample it')
    low, _ = pixgrid.read(pixgrid.load(raw))
    low = pixgrid.fit(low, (480, 270))
    os.makedirs(os.path.join(SCN, 'backgrounds', 'source'), exist_ok=True)
    pixgrid.save(low, os.path.join(SCN, 'backgrounds', 'source', f'{v}_low.png'))
    Image.fromarray(pixgrid.upscale(low, 4)).save(os.path.join(SCN, 'backgrounds', f'{v}.webp'), lossless=True)
    done.append(v)
print(f'rooms on the game grid: {", ".join(done) or "none yet (stand-ins in use)"}')
`);

  write('scripts/build_floors.py', `#!/usr/bin/env python3
"""${title}: every walking room's floor mask, made from its picture with no human in the loop (CLAUDE.md rule 16).

advkit.floors.floor_mask_from_painting() flood-fills the open floor from each room's SEEDS; EXCLUDE cuts the floor
under and behind furniture and everything painted in the foreground, from its top to the frame's foot (${PR.he} ${vb('is', 'are')}
always drawn over the picture, so ${PR.he} must never stand where the desk should hide ${PR.him}). Each mask is the picture with
its floor pure magenta, backgrounds/floor_masks/<view>.png; build_adventure.py traces the walk_area from it and this
script proves that floor against it.

    python3 adventures/<id>/scripts/build_floors.py

When a real room lands (make.py pictures, then build_rooms.py), refit its SEEDS (a point on every differently lit
patch of floor) and EXCLUDE ([x, y, w, h] in 960x720 units) to it, run this, LOOK at the mask, then prove the
whole figure along every walk:
    node tools/preview-hotspots.mjs <adventure.json> <view> --check --mask <its mask> --clean --ghosts --walks
"""
import os, sys
${ENGINE}
from advkit import floors

ROOMS = {   # view: (seeds, exclude)
    'room': ([(480, 650), (200, 690), (800, 650)], [[150, 530, 280, 66]]),        # the desk, down to its legs' feet
    'hall': ([(480, 650), (200, 660), (800, 660)], [[380, 490, 200, 70]]),        # the cellar hatch and its rim
    'garden': ([(300, 660), (520, 690), (800, 660)], [[410, 470, 450, 90]]),      # the flowerpots
    'gate': ([(480, 650), (200, 660), (800, 660)], []),
}
for v, (seeds, exclude) in ROOMS.items():
    pic = os.path.join(SCN, 'backgrounds', f'{v}.webp')
    if not os.path.exists(pic):
        pic = os.path.join(SCN, 'backgrounds', 'standin', f'{v}.png')
    out = os.path.join(SCN, 'backgrounds', 'floor_masks', f'{v}.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    mask = floors.floor_mask_from_painting(pic, seeds, exclude=exclude, grid=4, out=out)
    area = floors.walk_area_from_mask(out, inset=(22, 14))
    bad = floors.check_floor(area['floor'], out, inset=10)
    if bad:
        sys.exit(f'{v}: the floor leaves the mask: {bad[:5]}')
    print(f'wrote backgrounds/floor_masks/{v}.png: {int(mask.sum())} square units of floor, {len(area["floor"])} points')
`);

  write('scripts/build_idle_life.py', `#!/usr/bin/env python3
"""${title}: small things that move, drawn by code on the game grid (Ground Rule 13: never a still room; ART_GUIDE →
The House Style: Gemini draws everything big, code draws the tiny moving details). Run from anywhere (make.py art
runs it after the stand-ins):

    python3 adventures/<id>/scripts/build_idle_life.py

  dust in the study's window light   advkit.sprites.motes, one speck per game pixel
  pollen over the garden            the same, warmer

Writes sprites/idle/*.png and scripts/idle_life.json ({id: {name, view, sprite, position}}), which build_adventure.py
lays over each room as pass-through props. When a real room lands, refit each box to it (480x270 game pixels).
"""
import json, os, sys
${ENGINE}
from advkit import sprites

# Two things that move in every walking room (Ground Rule 13). Motes are the cheapest stand-in: replace them with life
# that has a job (a creature with advkit.adventure.creature, a flame, a drip, smoke: Follow the Water's rooms) as the
# real rooms land.
LIFE = {   # id: (name, view, box x, y, w, h in game pixels, colour, seed)
    'study_dust': ('Dust', 'room', (34, 40, 50, 60), (255, 244, 214), 3),
    'study_dust_desk': ('Dust', 'room', (80, 120, 70, 50), (255, 236, 200), 4),
    'hall_dust': ('Dust', 'hall', (190, 60, 100, 70), (240, 230, 210), 6),
    'hall_draught': ('Dust', 'hall', (195, 150, 90, 50), (200, 200, 220), 7),
    'garden_pollen': ('Pollen', 'garden', (160, 120, 200, 60), (255, 236, 150), 5),
    'gate_leaves': ('Pollen', 'gate', (200, 70, 80, 80), (255, 236, 150), 8),
    'gate_midges': ('Midges', 'gate', (60, 150, 90, 50), (60, 60, 50), 9),
}
os.makedirs(os.path.join(SCN, 'sprites', 'idle'), exist_ok=True)
out = {}
for k, (name, view, (x, y, w, h), colour, seed) in LIFE.items():
    frames = sprites.motes((w, h), count=9, frames=16, colour=colour, seed=seed)
    spr, pos = sprites.idle_sheet(frames, os.path.join(SCN, 'sprites', 'idle', f'{k}.png'), (x, y), (480, 270),
                                  frame_rate=4, file=f'sprites/idle/{k}.png', pass_through=True)
    out[k] = {'name': name, 'view': view, 'sprite': spr, 'position': pos}
with open(os.path.join(HERE, 'idle_life.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, indent=2)
    f.write('\\n')
print(f'wrote sprites/idle/: {", ".join(out)}')
`);

  write('scripts/build_cover.py', `#!/usr/bin/env python3
"""${title}: the card's cover, one room as the game starts with every sprite that shows (advkit.cover.room_as_played),
so it never gives away a pickup or a solution. Each card has its own subject and framing (CLAUDE.md → Metadata for
cards): pick the room and the crop that sell the place once the real art is in (a creature, a prop, the hero
mid-action, close or wide; never a late room). Writes covers/cover.webp (metadata.cover; make.py adventure runs it).
\`--spec\` prints the panel for tools/cover-video.mjs, which films it live for the hover loop (covers/cover_live.mp4/
.webm; then add metadata.cover_video in build_adventure.py).
"""
import os, sys
${ENGINE}
from advkit.cover import cover_main

SPEC = {
    "still": "covers/cover.webp",
    "video": "covers/cover_live",
    "panels": [{"view": "garden", "centre": 960, "hero": False}],   # one panel: the garden, the crow on its wall
}

if __name__ == '__main__':
    cover_main(SPEC)
`);

  write('scripts/make.py', `#!/usr/bin/env python3
"""${title}: rebuild, make its pictures and voices, check, prove, capture and play it in one command.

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

${ENGINE}
SCRIPTS = HERE
ROOT = _engine_root()   # the Adventure Engine checkout
JSON = os.path.join(SCN, 'adventure.json')
ID = os.path.basename(SCN)
BASE = os.environ.get('ADVENTURE_BASE', 'http://localhost:5173')

def run(cmd, cwd=ROOT, check=True):
    print(f'\\n$ {" ".join(cmd)}', flush=True)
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
        sys.exit('caps.json has no pictures_usd: set it to the approved concept doc\\'s picture cap first')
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
        print(f'\\n{st["id"]}: {st["title"]} ({len(refs)} reference(s)) -> {st["done_when"]}', flush=True)
        imagegen.generate(prompt, os.path.join(SCN, st['done_when']), refs=refs, aspect=st.get('aspect', '16:9'),
                          model=st.get('model'), budget=cap)
        print(f'spent: \${imagegen.spent(SCN)[0]:.2f} of \${cap:.2f}. Look at it now; then: {st["result"]}')
        if not names:
            break

def voices():
    # Each voice step with a voice_id (the casting's pick; the narrator's is David's) becomes takes in
    # voice_takes.json, recorded through the API within caps.json's voice_credits, then installed by \`audio\`.
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from advkit import runbook as rb, voicegen
    cap = caps().get('voice_credits')
    if not cap:
        sys.exit('caps.json has no voice_credits: set it to the approved concept doc\\'s voice cap first')
    spec = rb.load(os.path.join(SCRIPTS, 'runbook.json'))
    tf = os.path.join(SCRIPTS, 'voice_takes.json')
    takes = json.load(open(tf, encoding='utf-8'))
    have = {t['clip'] for t in takes['takes']}
    for st in rb.open_steps(spec):
        if st.get('kind') not in ('voice', 'unvoiced'):
            continue
        if not st.get('voice_id'):
            print(f'{st["id"]}: no voice_id yet (cast it: the concept doc\\'s candidates, then a casting page)')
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
        f.write('\\n')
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
    missing = sorted(n for n in names if f'\`{n}\`' not in readme)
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
                print('\\nDRIFT: adventure.json is not what build_adventure.py makes (edit the script, then \`make.py adventure\`):')
                for line in list(difflib.unified_diff(a.splitlines(), b.splitlines(), 'committed', 'rebuilt', n=0, lineterm=''))[:20]:
                    print('  ' + line[:150])
                sys.exit(1)
            print('\\nNo drift: adventure.json matches build_adventure.py.')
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
    print(f'\\nround {n} material: {out} (reviewers write their JSON to {out}/reviews/)')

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
        print(f'\\n=== {name} ===', flush=True)
        if name == 'check': check(strict)
        elif name == 'showcase': showcase(strict)
        elif name == 'play': play((extra['play'] or [None])[0])
        elif name == 'capture':
            if not extra['capture']:
                sys.exit('capture needs a round number: make.py capture 1')
            capture(extra['capture'][0])
        elif name == 'pictures': pictures(extra['pictures'])
        else: globals()[name]()
    print('\\nAll steps passed.')
`);

  write('scripts/make_audio.py', `#!/usr/bin/env python3
"""${title}: stand-in sounds, music and voices from code (tools/sfx.py recipes, tools/chiptune.py songs), so the game
is never silent (CLAUDE.md: never ship a silent game). Run from anywhere:

    python3 adventures/<id>/scripts/make_audio.py

Writes audio/*.mp3 mastered to the loudness table (tools/advkit/audio.py TARGETS): effects and chimes -18 LUFS,
footsteps -24, the room bed -30, music -22, and a wordless murmur for each of lines.py's lines at -16 (voices) in
audio/voice/standin/, so the opening, the deaths and the win are paced and heard before the real takes exist. The
recorded score replaces the chiptune per area once the cap allows (tools/advkit/musicgen.py; the agent guide, Sound
and Voices). Needs NumPy and ffmpeg.
"""
import os, sys
${ENGINE}
import numpy as np
import sfx, chiptune
from advkit.voice import reading_seconds
from lines import STANDIN, STANDIN_DIR, NARRATOR_LINES

A = os.path.join(SCN, 'audio')
for sub in ('', 'steps', os.path.relpath(os.path.join(SCN, STANDIN_DIR), A)):
    os.makedirs(os.path.join(A, sub), exist_ok=True)

# effects: a key turning in a lock, the drawer sliding, the door slammed in the opening, the fall down the cellar
sfx.save(sfx.clank(pitch=1.4, secs=0.5), os.path.join(A, 'key_turn.mp3'), lufs=-18)
sfx.save(sfx.rasp(strokes=2, rate=3.0), os.path.join(A, 'drawer.mp3'), lufs=-20)
sfx.save(sfx.clank(pitch=0.6, secs=0.8), os.path.join(A, 'door_slam.mp3'), lufs=-23)   # an intro impact: -23 (its mixer)
sfx.save(sfx.clank(pitch=0.4, secs=0.6), os.path.join(A, 'thud.mp3'), lufs=-18)
sfx.save(sfx.clank(pitch=0.9, secs=0.7), os.path.join(A, 'gate_rattle.mp3'), lufs=-18)

# the chimes (setting.sounds): a pickup, a combine, a point scored, the win
sfx.save(sfx.chime(), os.path.join(A, 'item_pickup.mp3'), lufs=-18)
sfx.save(sfx.chime((987.8, 1318.5, 1568.0), gap=0.07), os.path.join(A, 'combine.mp3'), lufs=-18)
sfx.save(sfx.brass([523.3, 659.3, 784.0]), os.path.join(A, 'score.mp3'), lufs=-18)
sfx.save(sfx.brass([392.0, 523.3, 659.3, 784.0, 1046.5], step=0.14, hold=0.9), os.path.join(A, 'win.mp3'), lufs=-18)

# footsteps on the floorboards (character.footsteps): six so no two in a row sound the same; give each floor its own
# surface with walk_area.footsteps once the rooms are real (sfx.footstep: wood, stone, gravel, grass...)
for i in range(1, 7):
    sfx.save_short(sfx.footstep('wood', variant=i), os.path.join(A, 'steps', f'wood_step_{i}.mp3'), lufs=-24)

# a room bed: a low hum with a drip now and then (a 30 s loop)
bed = sfx.bed(30, [sfx.hum(30, 110, 0.2), sfx.at(sfx.drip(), 9.0, 30, gain=0.5), sfx.at(sfx.drip(1.2), 21.5, 30, gain=0.4)])
sfx.save(bed, os.path.join(A, 'ambient_room.mp3'), lufs=-30, loop=True)

def murmur(text, seed=0, f=118):
    """A stand-in voice: a hummed, wordless murmur with syllables, about as long as the line takes to say, so the
    sequence that waits for it is paced like the real take. Never mistaken for words. f: the pitch (the narrator lower)."""
    r = np.random.default_rng(seed)
    secs = max(1.0, 0.85 * reading_seconds(text))
    n = int(secs * sfx.SR)
    t = np.arange(n) / sfx.SR
    f0 = f * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t + 6 * r.random())) * np.linspace(1.06, 0.9, n)
    ph = 2 * np.pi * np.cumsum(f0) / sfx.SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    syl = max(2, round(secs * 4.0))
    centres = (np.arange(syl) + 0.5 + 0.25 * (r.random(syl) - 0.5)) * secs / syl
    env = sum(np.exp(-0.5 * ((t - c) / (0.32 * secs / syl)) ** 2) for c in centres)
    mix = np.interp(t, centres, r.random(syl))                 # each syllable its own vowel colour
    out = (sfx.band(src, 220, 900) * (1 - 0.6 * mix) + sfx.band(src, 900, 2600) * (0.3 + 0.6 * mix)) * env
    return sfx.norm(out)

for i, (clip, text) in enumerate(STANDIN.items()):
    sfx.save(murmur(text, i, 92 if clip in NARRATOR_LINES else 118), os.path.join(SCN, STANDIN_DIR, f'{clip}.mp3'), lufs=-16)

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
(\`tools/advkit/README.md\`). Halfmoon Ledge's \`adventures/halfmoon-ledge/scripts/README.md\` and Follow the Water's are
the full-size examples.

The house style is in from the first build on stand-ins drawn and synthesised by code on the 480x270 game grid (four
plain rooms, a plain hero, chimes, footsteps, music, murmured lines, a narrated opening), so the game walks, talks and
can be judged at once. \`runbook.json\` lists every real picture and voice still to make; the agent makes them itself
(\`make.py pictures\` through the Gemini API, \`make.py voices\` through the ElevenLabs API) within the caps the approved
concept doc set (\`caps.json\`), and each arrival replaces its stand-in.

| Command | What it does |
| --- | --- |
| \`python3 scripts/make.py art\` | runs the \`ART\` scripts in \`make.py\`, in order: the stand-ins, the rooms on the game grid, the floor masks, the idle life (add each art script there and here) |
| \`python3 scripts/make.py pictures [id]\` | the next open picture step of \`runbook.json\` (or the one named), its \`{{SLOTS}}\` filled from \`prompts/slots.json\`, drawn through \`tools/advkit/imagegen.py\` within \`caps.json\` \`pictures_usd\`; one at a time, so each is looked at before the next |
| \`python3 scripts/make.py voices\` | every voice step with a \`voice_id\` (the casting's pick; the narrator is David): its lines added to \`voice_takes.json\` and recorded through \`tools/advkit/voicegen.py\` within \`caps.json\` \`voice_credits\` |
| \`python3 scripts/make.py audio\` | installs recorded takes (\`voice_takes.json\`, \`tools/advkit/voice.py\`), then stand-in sounds, music and murmurs from \`make_audio.py\` |
| \`python3 scripts/make.py adventure\` | rebuilds \`adventure.json\` from \`build_adventure.py\`, then the cover |
| \`python3 scripts/make.py check\` | the validator (0 errors expected), pixel art, runbook coverage, edge copies once the rooms are real |
| \`python3 scripts/make.py check --strict\` | also: this README names every script, \`adventure.json\` rebuilt in a temp dir matches the committed one, \`RUNBOOK.md\` matches \`runbook.json\` |
| \`python3 scripts/make.py showcase\` | the validator's showcase bar and the Showcase Recipe checklist (only the cover video fails until it is filmed) |
| \`python3 scripts/make.py prove\` | the soft-lock search to the win (a win that types a keypad code gets a note: prove the clue's flag too) |
| \`python3 scripts/make.py runbook\` | \`RUNBOOK.md\` from \`runbook.json\` (\`tools/advkit/runbook.py\`): what is still a stand-in, each step complete |
| \`python3 scripts/make.py play [dir]\` | with the dev server running: plays \`playthrough/route.json\` with the real mouse, takes \`playthrough/tour.json\`, times the opening, checks the items bar, the footsteps, the audio and every line, writes the walkthrough (the shared harness, \`tools/playthrough/README.md\`) |
| \`python3 scripts/make.py capture <N>\` | a review round's material in \`playthrough-out/${id}/round-N/\` (the agent guide's Dark Factory → The loop) |
| \`python3 scripts/make.py pack\` | \`packages/${id}.zip\` (\`tools/pack-adventure.mjs\`, options in \`pack.json\`); a Steam Workshop item is published from it with \`tools/publish-workshop.mjs\` |
| \`python3 scripts/make.py all\` | art, audio, adventure, check, prove, runbook |

Every script, what it reads and what it writes (add a row for each art or sound script you write):

| Script | Reads | Writes |
| --- | --- | --- |
| \`build_standins.py\` | \`sprites/raw/hero_idle_raw.png\` and \`backgrounds/raw/room.png\` once drawn | \`sprites/standin/\` (the hero's idle, walk and talk sheets + \`hero.json\`, the open door and gate, the crow), \`backgrounds/standin/\` (four rooms on the game grid), \`backgrounds/raw/pixel_size_ref.png\`, \`backgrounds/raw/anchor.png\`, \`sprites/raw/walk_guide.png\` and \`sprites/raw/hero_model.png\` (attached by the runbook's steps) |
| \`build_rooms.py\` | \`backgrounds/raw/<view>.png\` (Gemini's pictures) | \`backgrounds/source/<view>_low.png\` (480x270 game pixels) and \`backgrounds/<view>.webp\` (4x, hard pixels); refuses a room off the anchor's grid |
| \`build_floors.py\` | each room's picture (\`backgrounds/<view>.webp\`, else the stand-in) | \`backgrounds/floor_masks/<view>.png\` (the floor in magenta), proved against the traced floor |
| \`build_idle_life.py\` | | \`sprites/idle/\` (dust, pollen) and \`idle_life.json\`, which \`build_adventure.py\` lays over the rooms |
| \`lines.py\` | | every voiced line by clip (the hero's opening, payoffs and win; the narrator's opening, death card and closing), read by \`build_adventure.py\` and \`make_audio.py\` |
| \`build_adventure.py\` | \`lines.py\`, \`sprites/standin/hero.json\` (and \`sprites/hero.json\` for real sheets), the floor masks, \`audio/voice/voices.json\`, \`playthrough/route.json\` (the password's state) | \`adventure.json\` (built on \`tools/advkit\`) |
| \`build_cover.py\` | \`adventure.json\` and its pictures | \`covers/cover.webp\` (\`advkit.cover.room_as_played\`); \`--spec\` for \`tools/cover-video.mjs\` |
| \`make_audio.py\` | \`lines.py\` | \`audio/*.mp3\`: effects, chimes, footsteps (\`audio/steps/\`), room bed, music, and stand-in murmurs (\`audio/voice/standin/\`) |
| \`voice_takes.json\` (read by \`tools/advkit/voicegen.py\` and \`tools/advkit/voice.py\`) | raw takes in \`audio/voice/source/\` | the takes recorded, then \`audio/voice/<clip>.mp3\` (trimmed, -16 LUFS) and \`audio/voice/voices.json\` (exact text -> clip), which \`build_adventure.py\` attaches by text |
| \`runbook.json\` (read by \`tools/advkit/runbook.py\` and \`make.py pictures\`/\`voices\`) | the pictures and the adventure it names | true-size references, \`RUNBOOK.md\`; a step drops out once its \`done_when\` file exists |
| \`caps.json\` | | the spending caps from the approved concept doc (\`pictures_usd\`, \`voice_credits\`, \`music_credits\`); 0 until it is approved, and nothing is spent while they are 0 |
| \`prompts/slots.json\` | | the theme's words for the house-style templates' \`{{SLOTS}}\` (ART_GUIDE → The House Style) |
| \`make.py\` | | runs the steps above |
| \`playthrough/\` | \`route.json\`, \`tour.json\` | thin wrappers over the shared \`tools/playthrough/\` harness (see its README) |

Install: \`pip install -r requirements.txt\`, plus ffmpeg, Node 20+ and (for \`play\` and \`capture\`) Playwright with Chromium.
`);
  write('requirements.txt', `# Python packages for this adventure's scripts (tools/advkit, tools/sfx.py, tools/chiptune.py). Also needed:
#   ffmpeg (audio), Node 20+ (validator, soft-lock search, playthrough), Playwright with Chromium (make.py play)
numpy>=1.26
scipy>=1.11
Pillow>=10.0
opencv-python-headless>=4.8
`);
  write('scripts/voice_takes.json', JSON.stringify({
    _note: 'Takes to record (tools/advkit/voicegen.py, make.py voices) and install (tools/advkit/voice.py, the first step of make.py audio): {take, clip, text, tag, voice_id}. make.py voices adds the runbook\'s voice steps here.',
    model: 'eleven_v4',
    target_lufs: -16,
    takes: [],
  }, null, 2) + '\n');
  write('scripts/caps.json', JSON.stringify({
    _note: 'The spending caps from the approved concept doc (the agent guide, Dark Factory → Phase 0). Within them the agent makes every picture, voice and piece of music without asking again; over them it asks. 0 until the owner approves the concept: nothing is spent while a cap is 0.',
    pictures_usd: 0,
    voice_credits: 0,
    music_credits: 0,
  }, null, 2) + '\n');
  write('scripts/prompts/slots.json', JSON.stringify({
    _note: "The theme's words for the house-style templates (ART_GUIDE → The House Style, the slots table). Fill every one from the approved concept doc; make.py pictures refuses while one is empty.",
    SETTING: '',
    PALETTE: '',
    LIGHT: '',
    'ANCHOR LANDMARKS': '',
    WORLD: '',
    'SETTING WORD': '',
    HERO: hero,
  }, null, 2) + '\n');
  write('pack.json', JSON.stringify({
    _note: 'Read by tools/pack-adventure.mjs on every pack (make.py pack or by hand). Raise the budget only with a reason.',
    args: ['--compact-audio', '--budget', '30'],
  }, null, 2) + '\n');

  // ── runbook.json: every picture and voice still a stand-in, each a complete house-style prompt the agent runs
  // itself (make.py pictures / voices), the attachments in order ──
  const ANCHOR_OPEN = "Pixel art game background in the style of a 1993 VGA point-and-click adventure game, drawn at a resolution of 480x270 pixels and scaled up 4 times with hard square pixels to 1920x1080: every pixel is a clearly visible 4x4 block, exactly the size of the pixel blocks in the attached picture (use the attached picture ONLY for that pixel size: do NOT copy its room, objects or colours). A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT a smooth digital painting, NOT 3D rendered, NOT photorealistic. 16:9, 1920x1080.";
  const ANCHOR_CLOSE = 'Seen straight on from a little above eye height, with the floor clear and open where a person would stand. Saturated colours even in the shadows: {{PALETTE}}. No people, no living creatures. No text, no letters, numbers or labels anywhere, no UI. Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture.';
  const ROOM_OPEN = "Pixel art game background in the style of a 1993 VGA point-and-click adventure game, the same game as the attached picture: drawn at a resolution of 480x270 pixels and scaled up with hard square pixels, every pixel a clearly visible square block exactly as fine as the blocks in the attached picture (480 blocks across the width). Finer, more detailed pixel art, like a 1993 VGA adventure. Match the attached picture's palette, outlines, dithering, light and level of detail exactly, so the two pictures sit side by side as rooms of one game: {{SETTING}}, {{PALETTE}}. Do NOT copy the attached picture's {{ANCHOR LANDMARKS}} or layout: it is a different place in the same {{WORLD}}. A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT 3D rendered, NOT photorealistic. 16:9.";
  const ROOM_CLOSE = 'Seen straight on from a little above eye height. No people, no living creatures. No text, no letters, numbers or labels anywhere, no UI. Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture.';
  const SPRITE_OPEN = (what) => `Pixel art ${what} for a 1993 VGA point-and-click adventure game, drawn with the same large, hard square pixels as the attached {{SETTING WORD}} room: visible blocky pixels, a limited palette, flat colour with dithered shading, crisp dark outlines, no anti-aliasing, no blur. NOT painterly, NOT smooth, NOT 3D rendered.`;
  const FROM_MODEL = `Pixel art character sprite sheet for a 1993 VGA point-and-click adventure game, drawn with exactly the same large, hard square pixels, palette and outlines as the attached picture: visible blocky pixels, flat colour with dithered shading, crisp dark outlines, no anti-aliasing, no blur. NOT painterly, NOT smooth, NOT 3D rendered. Subject: exactly the same person as in the attached model sheet, drawn identically and at the same size: {{HERO}}.`;
  const BLUE = (who) => `${who} lit like the attached room: {{LIGHT}}. The background is a flat, pure blue (#0000FF) everywhere around the figures, from edge to edge, with no blue anywhere on the figures, no shadow on the ground, no floor, no scenery. No text, no letters, numbers or labels.`;
  const ANCHOR = { label: 'The anchor room (the study as Gemini drew it): every other room and sheet copies its pixel size, palette and light', path: 'backgrounds/raw/anchor.png' };
  const MODEL = { label: "The hero's model sheet (the stand-in figure until it is drawn)", path: 'sprites/raw/hero_model.png' };
  const after = (raw) => `Look at it at 200% and on its grid (advkit.pixgrid.grid_of: about 2.865 px a cell on a 1376 px picture). Then key it (advkit.sprites: keyed, frames, cells on its own grid), save the sheet one sheet pixel per game pixel, write its set into sprites/hero.json (build_adventure.py uses it instead of the stand-in), add the keying script to make.py ART and scripts/README.md, and look at it in the running game beside the room. Raw: ${raw}.`;
  const roomStep = (view, name, body) => ({
    id: `${view}_painting`, title: `${name}: the room`, tool: 'Gemini', model: 'gemini-3.1-flash-image', aspect: '16:9',
    why: `${name} is a flat stand-in drawn by code until it is drawn.`, covers: [`painting:${view}`], needs: 'backgrounds/raw/room.png',
    attach: [ANCHOR],
    prompt: `${ROOM_OPEN}\n\n${body}\n\n${ROOM_CLOSE}`,
    result: `make.py art adventure: build_rooms.py reads it on its grid (refused if off the anchor's: re-prompt), build_floors.py re-makes the floor (refit its SEEDS and EXCLUDE, look at the mask), fit the hotspots (node tools/preview-hotspots.mjs adventure.json ${view} --image backgrounds/${view}.webp), then python3 tools/check-edge-copies.py adventure.json.`,
    done_when: `backgrounds/raw/${view}.png`,
  });
  write('scripts/runbook.json', JSON.stringify({
    title: `${title}: pictures and voices still to make`,
    intro: 'Every picture and voice still a stand-in, each one complete: the pictures to attach in order, one prompt, what to do with the result. The agent makes them itself within scripts/caps.json (make.py pictures, make.py voices); a builder who prefers can paste a step into Gemini or ElevenLabs by hand. {{SLOTS}} are filled from scripts/prompts/slots.json. Built by `python3 scripts/make.py runbook` (tools/advkit/runbook.py); a step drops out once its done_when file exists.',
    steps: [{
      id: 'room_painting', title: 'The study: the anchor room, drawn from text', tool: 'Gemini', model: 'gemini-3.1-flash-image', aspect: '16:9',
      why: 'The anchor room sets the pixel size, palette and light every other picture copies (ART_GUIDE → The House Style, step 1).',
      covers: ['painting:room'],
      attach: [{ label: 'A pixel-size reference only: a 480x270 room of another game drawn back at 1920x1080', path: 'backgrounds/raw/pixel_size_ref.png' }],
      prompt: `${ANCHOR_OPEN}\n\nA small, quiet study in {{SETTING}}. A heavy wooden door with a round brass lock stands in the back wall on the right, from about 24% to 75% down and from about 67% to 85% across. A small wooden desk with one drawer, open a crack, stands against the wall on the left, its top about 63% down and its legs reaching the floor about 82% down, from about 16% to 45% across; the drawer just under its top, from about 66% to 73% down. A small window high on the left wall, from about 12% to 42% down and 6% to 26% across, lets in the light. Open, flat floorboards from about 75% down to the bottom, across most of the width, clear where a person would stand.\n\n${ANCHOR_CLOSE}`,
      result: 'make.py art adventure: build_rooms.py reads it on its grid, build_standins.py copies it to backgrounds/raw/anchor.png for every later step, build_floors.py re-makes the floor (refit SEEDS and EXCLUDE), fit the hotspots to it (node tools/preview-hotspots.mjs adventure.json room --image backgrounds/room.webp), and describe what was drawn in design.md.',
      done_when: 'backgrounds/raw/room.png',
    },
    roomStep('hall', 'The hall', 'A narrow hall in the same house. A doorway out on the far left edge, from about 36% to 75% down and 0% to 9% across, clearly a way back. A doorway out on the far right edge, the same size, daylight beyond it, clearly a way out to a garden. A framed portrait of a stern old woman leaning on a blue flowerpot hangs on the back wall in the middle, from about 21% to 51% down and 40% to 60% across. An open square cellar hatch in the floor in the middle, from about 69% to 76% down and 41% to 59% across, stone steps going down into pitch dark. Open, flat floorboards from about 75% down to the bottom, clear where a person would stand.'),
    roomStep('garden', 'The garden', 'A small walled garden behind the house, in daylight. A low stone wall across the back from about 46% to 72% down, the sky above it. A gap out on the far left edge (back into the house) and a path out on the far right edge, both clearly ways out. Three clay flowerpots of geraniums along the front of the wall: a terracotta one from about 44% to 53% across, a bright blue one from about 63% to 72% across, a terracotta one from about 79% to 88% across, each from about 61% to 76% down. Open, flat lawn from about 75% down to the bottom, clear where a person would stand.'),
    roomStep('gate', 'The gate', 'The side of the house where a high stone wall meets the lane. A tall wrought-iron gate in the middle of the wall, from about 24% to 75% down and 40% to 60% across, its big lock on the right; through its bars, a country lane in daylight. A path out on the far left edge, clearly the way back to the garden. Open, flat flagstones from about 75% down to the bottom, clear where a person would stand.'),
    {
      id: 'hero_idle', title: "The hero's model sheet (front, side and back, standing)", tool: 'Gemini', model: 'gemini-3.1-flash-image', aspect: '16:9',
      why: `The hero is a plain stand-in figure drawn by code; this sheet is ${PR.his} look, and the model every other hero step attaches.`,
      needs: 'backgrounds/raw/room.png',
      attach: [ANCHOR],
      prompt: `${SPRITE_OPEN('character model sheet')} Subject: {{HERO}}. Layout: one horizontal row of three frames, evenly spaced, the same size and height in every frame, feet on the same baseline, each figure about 85% of the image height with clear blue space between figures. Frame 1: facing the viewer, standing still, arms at ${PR.his} sides. Frame 2: facing right, seen exactly from the side. Frame 3: facing away from the viewer. ${BLUE(PR.He + ' is')}`,
      result: after('sprites/raw/hero_idle_raw.png') + ' build_standins.py then copies it to sprites/raw/hero_model.png for the later hero steps.',
      done_when: 'sprites/raw/hero_idle_raw.png',
    }, {
      id: 'hero_walk', title: 'The hero walking (six frames, the standard cycle)', tool: 'Gemini', model: 'gemini-3.1-flash-image', aspect: '21:9',
      why: 'The stand-in walks on the standard cycle; the real hero must too, so the footsteps land when a boot is planted.',
      needs: 'sprites/raw/hero_idle_raw.png',
      attach: [MODEL, { label: 'The walk guide: one frame per cell, head on the red line, chin on the orange, soles on the blue', path: 'sprites/raw/walk_guide.png' }],
      prompt: `${FROM_MODEL} Layout: walking to the right, seen exactly from the side, a six-frame walk cycle in one row, following the second attached picture exactly: one frame in each of its six cells, the top of ${PR.his} head on its red line, ${PR.his} chin on its orange line and ${PR.his} soles on its blue line. Frame 1, the stride: ${PR.his} near leg in front, both boots flat on the ground, a quarter of ${PR.his} height apart. Frame 2, the settle: ${PR.he} ${vb('stands', 'stand')} on the near leg; the far boot behind, heel lifting, toe touching. Frame 3, the pass: on the near leg, nearly straight; the far leg swings past with the boot just off the ground, low. Frame 4, the stride: the far leg in front, both boots flat. Frame 5, the settle: on the far leg; the near boot behind, heel lifting. Frame 6, the pass: on the far leg; the near leg swings past, low. ${PR.His} arms swing a little, opposite to ${PR.his} legs. ${BLUE(PR.He + ' is')}`,
      result: after('sprites/raw/hero_walk_raw.png') + ' Measure the drawn stride (advkit.walk.measure) so the planted boot holds still, and run node tools/playthrough/footsteps.cjs: every step on a planted frame.',
      done_when: 'sprites/raw/hero_walk_raw.png',
    }, {
      id: 'hero_talk', title: 'The hero talking to camera (four mouths)', tool: 'Gemini', model: 'gemini-3.1-flash-image', aspect: '21:9',
      why: `${PR.His} voice moves four drawn mouths (lip_sync "always", talk_facing "camera": the hero always talks on screen).`,
      needs: 'sprites/raw/hero_idle_raw.png',
      attach: [MODEL],
      prompt: `${FROM_MODEL} Layout: one horizontal row of four frames, facing the viewer, standing still with ${PR.his} arms at ${PR.his} sides, exactly like the model sheet's first frame; all four identical in size, pose and position except the mouth. Frame 1: mouth closed. Frame 2: lips pushed into a small round "oo". Frame 3: mouth open in a medium "oh". Frame 4: mouth wide open, "ah", the jaw dropped a little. ${BLUE(PR.He + ' is')}`,
      result: after('sprites/raw/hero_talk_raw.png') + ' Or draw the mouth by code (advkit.sprites.drawn_mouth_overlay) and skip this call.',
      done_when: 'sprites/raw/hero_talk_raw.png',
    }, {
      id: 'hero_poses', title: 'The hero\'s poses (3x3: the drawer, the pot, the hatch fall, the wave)', tool: 'Gemini', model: 'gemini-3.1-flash-image', aspect: '1:1',
      why: `Every physical deed shows on ${PR.him}: the drawer opened, the pot lifted, the fall down the cellar steps (the death staged before its card).`,
      needs: 'sprites/raw/hero_idle_raw.png',
      attach: [MODEL],
      prompt: `${FROM_MODEL} Layout: a 3x3 grid of nine frames, evenly spaced, each the whole figure at the same size, feet on each row's baseline. Row 1, seen from behind and a little to the left: leaning to a desk drawer at waist height, ${PR.his} right hand on its knob; the drawer pulled, the other hand lifting a small key; standing back up. Row 2, side-on facing right: crouching, both hands on a flowerpot on the ground; lifting it; holding a big iron key up. Row 3: stepping forward off an edge, arms out (side-on, facing right); falling backward, arms flung up; lying in a heap, eyes shut. Draw ONLY ${PR.him}: no desk, no pot, no hatch, no scenery. ${BLUE(PR.He + ' is')}`,
      result: after('sprites/raw/hero_poses_raw.png') + ' Each row becomes a sprite set played with play_pose sprite_set steps (the fall row before the death card: FALL in build_adventure.py).',
      done_when: 'sprites/raw/hero_poses_raw.png',
    }, {
      id: 'crow_sheet', title: 'The crow (four frames)', tool: 'Gemini', model: 'gemini-2.5-flash-image', aspect: '16:9',
      why: 'The garden\'s crow is a two-frame stand-in; a living world needs it drawn like the rooms.',
      needs: 'backgrounds/raw/room.png',
      attach: [ANCHOR],
      prompt: `${SPRITE_OPEN('sprite sheet')} Subject: a glossy black crow with a dark grey beak, small and plump. Layout: one horizontal row of four frames, evenly spaced, the same size, feet on the same baseline: perched, side-on facing right; head turned to the viewer; wings half raised; flying, wings up. A dark one-pixel outline goes all the way round it in every frame. ${BLUE('It is')}`,
      result: 'Key it on its grid into sprites/crow.png (one sheet pixel per game pixel) and point the crow\'s sprite at it in build_adventure.py.',
      done_when: 'sprites/raw/crow_raw.png',
    }, {
      id: 'icons_sheet', title: 'The item icons (one sheet)', tool: 'Gemini', model: 'gemini-2.5-flash-image', aspect: '4:3',
      why: 'The brass_key and the gate_key show the engine\'s built-in key icon until they have their own.',
      needs: 'backgrounds/raw/room.png',
      attach: [ANCHOR],
      prompt: `${SPRITE_OPEN('inventory items')} Layout: two items side by side, each filling most of its half, lying diagonally from lower left to upper right. Item 1: a small old brass key with a round bow, warm brass with one bright highlight. Item 2: a big black wrought-iron key with an ornate bow, cold grey highlights. A dark one-pixel outline round each. ${BLUE('They are')}`,
      result: 'Key and trim each into items/brass_key.png and items/gate_key.png on the game grid; build_adventure.py then gives each key its own icon (pocket()).',
      done_when: 'items/raw/icons_raw.png',
    }, {
      id: 'hero_voice', kind: 'voice', title: 'The hero\'s voice: the opening, the payoffs and the win',
      why: 'The opening and the win card are paced on stand-in murmurs (audio/voice/standin/); these are the lines that carry the game.',
      voice: heroVoice, voice_id: '', model: 'Eleven v4', batch: 'hero_v1',
      lines: [...OPENING.map(([clip, text], i) => ({ clip, cue: ['dry, to the player', `frowning, puzzled, to ${PR.himself}`][i], text })),
        { clip: 'drawer_key', cue: 'a small delighted discovery', text: PAYOFF[0][1] },
        { clip: 'door_opens', cue: 'satisfied, a little relieved', text: PAYOFF[1][1] },
        { clip: 'gate_key', cue: 'pleased, wry', text: PAYOFF[2][1] },
        { clip: 'gate_opens', cue: 'relieved', text: PAYOFF[3][1] },
        { clip: 'win', cue: 'relieved and happy, a breath of fresh air', text: WIN_LINE },
        ...EPILOGUE.map(([clip, , text], i) => ({ clip, cue: ['rueful, laughing at ' + PR.himself, 'quietly pleased with ' + PR.himself][i], text }))],
      result: 'Put the casting\'s pick in voice_id, then make.py voices audio adventure: the recordings replace the stand-in murmurs by exact text.',
      done_when: 'audio/voice/win.mp3',
    }, {
      id: 'narrator_voice', kind: 'voice', speaker: 'narrator', title: 'The narrator: the opening, the death card, the win card\'s last word',
      why: 'One narrator across every adventure: David, measured and dry, reads the back story, every death card and the closing line.',
      voice: 'David, the platform narrator: measured, unhurried, dry, warm and a little wry', voice_id: 'ppLqTilh7rH7fbUVlXsf', model: 'Eleven v4', batch: 'narrator_v1',
      lines: [...NARRATION.map(([clip, text]) => ({ clip, cue: 'measured, warm, storytelling', text })),
        { clip: 'death_hatch', cue: 'dry, deadpan', text: DEATH_HATCH },
        { clip: 'win_narr', cue: 'warm, wry, closing the book', text: WIN_NARR }],
      result: 'make.py voices audio adventure.',
      done_when: 'audio/voice/win_narr.mp3',
    }, {
      id: 'other_lines', kind: 'unvoiced', title: 'The hero\'s other lines',
      why: 'Every line a player can hear is voiced in a showcase (the catch-alls with {item} or {object} stay captions).',
      speaker: 'hero', voice: heroVoice, voice_id: '', model: 'Eleven v4', adventure: 'adventure.json', default_cue: 'curious, matter-of-fact', batch: 'hero_v2',
      result: 'make.py voices audio adventure.',
    }, ...speakers.map((s) => ({
      id: `voice_${slug(s.name)}`, kind: 'unvoiced', speaker: s.name, title: `${s.name}'s voice`,
      why: `${s.name} speaks; every line of theirs should be heard (lines with speaker "${s.name}"). The step drops out while they have no silent line.`,
      voice: `${s.name}: ${s.voice}`, voice_id: '', model: 'Eleven v4', adventure: 'adventure.json', default_cue: 'in character', batch: `${slug(s.name)}_v1`,
      result: 'make.py voices audio adventure.',
    }))],
  }, null, 2) + '\n');

  write('scripts/playthrough/route.json', JSON.stringify([
    { do: 'note', text: 'The study' },
    { do: 'wait', ms: 36000 },
    { do: 'interact', obj: 'door', verb: 'look' },
    { do: 'interact', obj: 'drawer', verb: 'look' },
    { do: 'interact', obj: 'drawer', verb: 'hand' },
    { do: 'examine', item: 'brass_key' },
    { do: 'interact', obj: 'door', verb: 'use_item', item: 'brass_key' },
    { do: 'interact', obj: 'door', verb: 'move' },
    { do: 'note', text: 'The hall' },
    { do: 'interact', obj: 'portrait', verb: 'look' },
    { do: 'interact', obj: 'hall_on', verb: 'move' },
    { do: 'note', text: 'The garden' },
    { do: 'interact', obj: 'blue_pot', verb: 'hand' },
    { do: 'interact', obj: 'garden_on', verb: 'move' },
    { do: 'note', text: 'The gate' },
    { do: 'interact', obj: 'gate', verb: 'use_item', item: 'gate_key' },
    { do: 'interact', obj: 'gate', verb: 'move', wait: 12000 },
  ], null, 2) + '\n');
  write('scripts/playthrough/tour.json', JSON.stringify([
    { name: 'opening', opening: true, wait: 4000 },
    { name: 'room-start', effects: [{ type: 'set_view', view: 'room' }] },
    { name: 'room-drawer-open', effects: [{ type: 'set_view', view: 'room' }], steps: [{ do: 'interact', obj: 'drawer', verb: 'hand' }] },
    { name: 'room-door-open', effects: [{ type: 'add_item', item: 'brass_key' }], steps: [{ do: 'interact', obj: 'door', verb: 'use_item', item: 'brass_key' }], wait: 2500, expect: { visible: ['door_open'] } },
    { name: 'hall', effects: [{ type: 'set_view', view: 'hall' }] },
    { name: 'hall-death', kind: 'death', effects: [{ type: 'set_view', view: 'hall' }, { type: 'set_flag', flag: 'hatch_warned', value: 'true' }], steps: [{ do: 'interact', obj: 'hatch', verb: 'move' }], wait: 6000, expect: { game_over: 'lose' } },
    { name: 'garden', effects: [{ type: 'set_view', view: 'garden' }] },
    { name: 'gate', effects: [{ type: 'set_view', view: 'gate' }] },
    { name: 'win', kind: 'win', effects: [{ type: 'set_view', view: 'gate' }, { type: 'set_state', object: 'gate', state: 'open' }, { type: 'show_object', object: 'gate_open' }], steps: [{ do: 'interact', obj: 'gate', verb: 'move' }], wait: 12000, expect: { game_over: 'win' } },
  ], null, 2) + '\n');

  const py = process.env.PYTHON || 'python3';
  const runPy = (f, what) => {
    try { execFileSync(py, [path.join(scripts, f)], { stdio: 'inherit', cwd: dir }); return true; } catch { console.error(`${f} failed (${what})`); return false; }
  };
  // the stand-ins and the floors first, then the sounds, so the first adventure.json walks and is not silent
  runPy('build_standins.py', 'Python 3 with NumPy, SciPy and Pillow needed for tools/advkit');
  runPy('build_floors.py', 'OpenCV needed for advkit.floors');
  runPy('build_idle_life.py', 'the dust and the pollen');
  runPy('make_audio.py', 'ffmpeg and NumPy needed: the adventure starts silent; run make.py audio adventure later');
  if (runPy('build_adventure.py', 'the stand-ins and the floor masks are needed') && runPy('build_cover.py', 'the cover') && runPy('build_adventure.py', 'with the cover')) {
    written.push('adventure.json (from scripts/build_adventure.py), stand-in art, audio and the cover');
    // RUNBOOK.md from day one, so `make.py check --strict` (which fails when it drifts from runbook.json) passes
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

// ── the manifest: only with --register (the Play page's list is the owner's; a new adventure is played at
// /?play=<id> on the dev server and shipped as a package) ──
const manifest = path.join(outRoot, 'manifest.json');
if (flag('--register') && fs.existsSync(manifest)) {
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
if (!flag('--register') && path.resolve(outRoot) === path.join(ROOT, 'adventures')) console.log(`  Play it: cd client && npm run dev, then http://localhost:5173/?play=${id} (not on the Play page: --register adds it)`);
console.log('  Then read .claude/skills/adventure-builder/SKILL.md (agents) or ADVENTURE_BUILDER.md (people).');

// a Python dict literal from JSON-able data (for the generator's metadata and setting)
function pyDict(v, indent) {
  const json = JSON.stringify(v, null, 4).split('\n').map((l, i) => (i ? ' '.repeat(indent) + l : l)).join('\n');
  return json.replace(/\btrue\b/g, 'True').replace(/\bfalse\b/g, 'False').replace(/\bnull\b/g, 'None');
}
