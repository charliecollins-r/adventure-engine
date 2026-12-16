#!/usr/bin/env node
// The Build page's "See it in action" gallery: one tile per capability a builder can use, each shown with what fits it
// best, all taken from the adventures in scenarios/manifest.json. A tile is one of three kinds:
//   clip   a short muted loop filmed live in a game (<key>.webm, <key>.mp4 and a <key>.webp poster)
//   still  one frame of a game, for a feature whose picture says it all (<key>.webp)
//   demo   a small animated diagram drawn by the menu itself (BuildGallery's demos), for things footage can't show
//          (a meter draining, a cycle's phases, first match against last match)
// Every tile also carries a one-line meaning, the game and room it comes from, the few JSON lines that make it (read
// from that scenario.json now, so they never drift), and the docs/SCENARIO_SCHEMA.md heading it is explained under.
// It writes client/public/menu/clips/ and its index.json, which BuildClips.tsx (the gallery) and BuildMatrix.tsx (the
// capability map's clip previews) read.
//
//   node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>]
//   node tools/make-build-clips.mjs --index      rewrite index.json only (snippets, names), no browser
//   node tools/make-build-clips.mjs --check      exit 1 if a snippet, a doc heading or a file is missing, or over budget
//
// Each filmed moment opens ?play=<id>&view=<view>&skipIntro&noPatrols&framed in Chromium with a fake clock, puts the
// game in the moment's state through the engine's own effects (`setup`: set_flag, set_state, add_item...), then clicks
// the way a player does (window.__playerClick: he walks there, the interaction runs) and steps the clock frame by
// frame, screenshotting the 960x540 picture. ffmpeg fades the ends and writes the files. Needs the dev server
// (cd client && npm run dev), Playwright and ffmpeg. A moment whose click is refused or whose page errors fails the run.
// --only refilms some moments and keeps the others' files.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'client/public/menu/clips');
const BUDGET_MB = 12;
const USAGE = 'usage: node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>] | --index | --check';

// ---- reading the scenarios ------------------------------------------------------------------------------------------
const cache = {};
const scenario = (id) => (cache[id] ??= JSON.parse(fs.readFileSync(path.join(ROOT, 'scenarios', id, 'scenario.json'), 'utf8')));
const view = (s, id) => s.views.find((v) => v.id === id);
const obj = (s, id) => s.objects.find((o) => o.id === id);
const item = (s, id) => s.items.find((o) => o.id === id);
/** An object's interaction: the n-th one with this verb (and item). */
const inter = (s, id, verb, n = 0, it) => (obj(s, id)?.interactions ?? []).filter((i) => i.verb === verb && (!it || i.item === it))[n];
/** The first value anywhere under `root` that `pred` accepts (depth first, in file order). */
function deep(root, pred) {
  let hit;
  const walk = (o) => {
    if (hit !== undefined || !o || typeof o !== 'object') return;
    if (pred(o)) { hit = o; return; }
    for (const v of Array.isArray(o) ? o : Object.values(o)) walk(v);
  };
  walk(root);
  return hit;
}
const effect = (root, type, extra = () => true) => deep(root, (o) => o.type === type && extra(o));

/** The snippet's text: the value as JSON, short. Long strings end in "…", long arrays show their first entries and a
 *  count, deep objects fold to {…}; an object or array that fits on one line is written on one line. */
function fmt(v, ind = '', depth = 0) {
  const MAXS = 64, MAXA = 3, W = 74;
  const one = (x, d) => {
    if (typeof x === 'string') return JSON.stringify(x.length > MAXS ? `${x.slice(0, MAXS - 1).trimEnd()}…` : x);
    if (x === null || typeof x !== 'object') return JSON.stringify(x);
    if (d > 4) return Array.isArray(x) ? '[…]' : '{…}';
    if (Array.isArray(x)) {
      const items = x.slice(0, MAXA).map((y) => one(y, d + 1));
      if (x.length > MAXA) items.push(`… ${x.length - MAXA} more`);
      return `[${items.join(', ')}]`;
    }
    return `{ ${Object.entries(x).map(([k, y]) => `"${k}": ${one(y, d + 1)}`).join(', ')} }`;
  };
  const flat = one(v, depth);
  if (flat.length + ind.length <= W || v === null || typeof v !== 'object' || depth > 4) return flat;
  const next = `${ind}  `;
  if (Array.isArray(v)) {
    const items = v.slice(0, MAXA).map((y) => `${next}${fmt(y, next, depth + 1)}`);
    if (v.length > MAXA) items.push(`${next}… ${v.length - MAXA} more`);
    return `[\n${items.join(',\n')}\n${ind}]`;
  }
  return `{\n${Object.entries(v).map(([k, y]) => `${next}"${k}": ${fmt(y, next, depth + 1)}`).join(',\n')}\n${ind}}`;
}
/** The snippet as shown: `"key": value`, at most 18 lines. */
function snippetText(key, value) {
  let t = key ? `"${key}": ${fmt(value, '')}` : fmt(value, '');
  const lines = t.split('\n');
  if (lines.length > 18) t = `${lines.slice(0, 17).join('\n')}\n  …`;
  return t;
}

// ---- the gallery ----------------------------------------------------------------------------------------------------
// The families, in the order the filter lists them (BuildClips.tsx gives each its colour).
const FAMILIES = [
  ['world', 'Rooms and staging'], ['people', 'Characters'], ['story', 'Words and story'], ['puzzles', 'Puzzles'],
  ['danger', 'Danger and time'], ['look', 'Light, sound and pictures'], ['help', 'Help and play'],
];

const HV = 'the-harvest', TL = 'tilly-and-the-attic-door', BM = 'blackmarsh', WR = 'wren-and-the-frozen-flame', HM = 'halfmoon-ledge';

/** One tile per capability. `keys` are the effect, condition and JSON names it shows (the capability map lights the
 *  first clip that lists a chip's or block's key). `snip` is [scenario, view (the room it is from, or null for the
 *  whole game), key (the name the value sits under, or null), (s) => the value]. `doc` is a SCENARIO_SCHEMA heading
 *  (an h2 or h3: the reader anchors only those). `film` is a moment to film (below); `still: true` keeps only its
 *  poster; `demo` names a diagram the menu draws, with `icons` [scenario, item ids] for the ones that show items.
 *
 *  A filmed moment: `view` to open; `lead` how long the room plays before the click, `seconds` the clip's length,
 *  `poster` the second the still is taken at; `at` puts the hero near the moment first ({x, y, facing}); `crop`
 *  [x, y, width] films part of the picture close; `full` films the full-screen layout; `pixel` scales a pixel-art game
 *  by area; `settle` waits that many seconds for the room to settle first; `skip` runs the game clock that many
 *  seconds after the click before the first frame (a long walk-up cut); `hud` keeps the player's controls on screen;
 *  `steps` [{at, choose} | {at, click} | {at, press} | {at, effects} | {at, key} | {at, examine}] are later
 *  beats (press: a CSS selector clicked; effects: run by the engine; key: a key pressed; examine: an item looked at
 *  in the inventory); `patrols` keeps the patrols running (off by default, so a guard never walks into
 *  a clip). */
const FEATURES = [
  // ── Rooms and staging
  { key: 'walk', family: 'world', keys: ['walk_area', 'depth_scale'], title: 'Click, and she walks there',
    what: 'A walk_area is the open floor: click a thing or the floor and the hero finds the way there; depth_scale shrinks her as she walks into the room.',
    doc: 'walkable-areas-click-to-walk', snip: [TL, 'attic', 'walk_area', (s) => view(s, 'attic').walk_area],
    film: { scenario: TL, view: 'attic', at: { x: 800, y: 700, facing: 'left' }, click: ['toy_chest', 'hand'], lead: 0.3, seconds: 6, poster: 3.4 } },
  { key: 'exits', family: 'world', keys: ['set_view', 'walk_in', 'view_is', 'not_in_view'], title: 'Through a door to the next room',
    what: 'An exit is a Move that runs set_view; he walks to the door, the room changes, and walk_in walks him in from the edge.',
    doc: 'views', snip: [WR, 'workshop', null, (s) => inter(s, 'nav_warmhouse', 'move')],
    film: { scenario: WR, view: 'workshop', at: { x: 620, y: 650, facing: 'right' }, click: ['nav_warmhouse', 'move'], lead: 0.3, seconds: 6, poster: 4.5 } },
  { key: 'rope', family: 'world', keys: ['traverse', 'line', 'along'], title: 'Hand over hand',
    what: 'traverse carries the hero along a path; with along he climbs an object.line, the grappling line over the pit.',
    doc: 'notable-effects', snip: [HV, 'act1_stasis_hold', null, (s) => effect(inter(s, 'gap_grappling_line', 'hand'), 'traverse')],
    film: { view: 'act1_stasis_hold', full: true, at: { x: 500, y: 717, facing: 'right' },
      setup: [{ type: 'set_flag', flag: 'gap_crossed', value: 'true' }, { type: 'show_object', object: 'gap_grappling_line' }],
      click: ['gap_grappling_line', 'hand'], lead: 0.4, seconds: 8, poster: 4.5 } },
  { key: 'move_object', family: 'world', keys: ['move_object'], title: 'A cat runs off',
    what: 'move_object sends a sprite along a path: pet the corridor cat and it bolts through the door.',
    doc: 'effect-types', snip: [HV, 'act1_containment_corridor', null, (s) => effect(obj(s, 'black_cat'), 'move_object')],
    film: { view: 'act1_containment_corridor', setup: [{ type: 'show_object', object: 'black_cat' }], at: { x: 560, y: 590, facing: 'right' },
      crop: [420, 260, 480], click: ['black_cat', 'hand'], lead: 0.4, seconds: 6, poster: 3.5 } },
  { key: 'chain', family: 'world', keys: ['then', 'play_pose', 'traverse', 'move_object'], title: 'One click, a little scene',
    what: 'Effects chain with then: he kneels to fill the dish (play_pose), steps back (traverse), and the cat leaps down to it (move_object).',
    doc: 'notable-effects', snip: [HM, 'room', null, (s) => effect(inter(s, 'dish', 'use_item', 0, 'kipper'), 'play_pose')],
    film: { scenario: HM, view: 'room', pixel: true, crop: [0, 170, 620], setup: [{ type: 'add_item', item: 'kipper' }], click: ['dish', 'use_item', 'kipper'], lead: 0.3, seconds: 7, poster: 4.6 } },
  { key: 'stages', family: 'world', keys: ['visible_when', 'object_visible', 'object_hidden', 'events', 'time_after'], title: 'A threat you watch come closer',
    what: 'Timed events set a flag per stage; each schooner sprite has visible_when on its stage, so the ship draws nearer in the window.',
    doc: 'objects', snip: [HM, 'room', null, (s) => ({ events: [{ ...s.events[0], effects: s.events[0].effects.slice(0, 1) }], schooner_light_1: { visible_when: obj(s, 'schooner_light_1').visible_when } })],
    film: { scenario: HM, view: 'room', pixel: true, crop: [226, 196, 210],
      steps: [{ at: 1.2, effects: [{ type: 'set_flag', flag: 'schooner_1', value: 'true' }] }, { at: 2.6, effects: [{ type: 'set_flag', flag: 'schooner_2', value: 'true' }] }, { at: 4, effects: [{ type: 'set_flag', flag: 'schooner_3', value: 'true' }] }],
      lead: 0.2, seconds: 5.4, poster: 4.6 } },
  { key: 'camera_zoom', family: 'world', keys: ['camera_zoom', 'visual_cue'], title: 'The camera leans in',
    what: 'camera_zoom pushes the picture in on the override button; visual_cue pulses the room red as the alarm starts.',
    doc: 'effect-types', snip: [HV, 'act1_security_hub', null, (s) => effect(obj(s, 'hub_override_button'), 'camera_zoom')],
    film: { view: 'act1_security_hub', setup: [{ type: 'set_flag', flag: 'terminal_unlocked', value: 'true' }],
      click: ['hub_override_button', 'hand'], lead: 0.4, seconds: 7, poster: 4 } },
  { key: 'drift', family: 'world', keys: ['camera_drift', 'enter_fade', 'enter_camera'], title: 'A room that breathes',
    what: 'camera_drift zooms the whole picture slowly in and back; enter_fade brings the room up out of black the first time.',
    doc: 'views', snip: [BM, 'marsh', null, (s) => ({ camera_drift: view(s, 'marsh').camera_drift, enter_fade: view(s, 'marsh').enter_fade })],
    film: { scenario: BM, view: 'marsh', pixel: true, settle: 0.4, lead: 0, seconds: 6, poster: 4.5, speed: 3 } },
  { key: 'closeup_view', family: 'world', keys: ['back_label', 'show_closeup'], title: 'Lean in for a closer look',
    what: 'A close-up is a view of its own with a back_label: the lab terminal fills the screen, and the label takes you back to the room.',
    doc: 'views', snip: [HV, 'act1_lab_terminal_closeup', null, (s) => ({ id: 'act1_lab_terminal_closeup', back_label: view(s, 'act1_lab_terminal_closeup').back_label, background_file: view(s, 'act1_lab_terminal_closeup').background_file })],
    film: { view: 'act1_lab_terminal_closeup', still: true, hud: true, lead: 0, seconds: 1, poster: 0.5 } },

  // ── Characters
  { key: 'pet', family: 'people', keys: ['play_pose'], title: 'A pose for one moment',
    what: 'play_pose stands a pose in for the hero: she kneels by the cushion and scratches Biscuit\'s ear, then stands up again.',
    doc: 'notable-effects', snip: [TL, 'attic', null, (s) => effect(obj(s, 'biscuit_cat'), 'play_pose')],
    film: { scenario: TL, view: 'attic', at: { x: 700, y: 640, facing: 'right' }, crop: [460, 220, 500], click: ['biscuit_cat', 'hand'], lead: 0.4, seconds: 8, poster: 4 } },
  { key: 'play_pose', family: 'people', keys: ['foreground', 'play_pose'], title: 'A climb, drawn in front',
    what: 'play_pose plays his climb up the drawer wall step by step; view.foreground keeps the rail in front of him.',
    doc: 'views', snip: [HV, 'act1_morgue', 'foreground', (s) => view(s, 'act1_morgue').foreground],
    film: { view: 'act1_morgue', click: ['morgue_carcass_hook', 'hand'], lead: 0.4, seconds: 8, poster: 4 } },
  { key: 'start_hiding', family: 'people', keys: ['start_hiding', 'stop_hiding', 'is_hiding', 'not_hiding'], title: 'Lying low',
    what: 'start_hiding plays him getting into the bunk; the game answers differently while he is hidden.',
    doc: 'getting-into-and-out-of-a-hiding-pose', snip: [BM, 'cell', null, (s) => effect(obj(s, 'bunk'), 'start_hiding')],
    film: { scenario: BM, view: 'cell', pixel: true, settle: 9, crop: [0, 180, 640], click: ['bunk', 'hand'], steps: [{ at: 2.6, choose: 0 }], lead: 0.4, seconds: 8, poster: 5 } },
  { key: 'message', family: 'people', keys: ['message', 'voice', 'spoken', 'lip_sync', 'talk'], title: 'Voiced, with moving lips',
    what: 'message plays the line\'s recording; while it plays her idle set swaps to its talk frames, so her mouth moves with the words.',
    doc: 'character-sprite', snip: [TL, null, 'character', (s) => ({ lip_sync: s.character.lip_sync, sprite_sets: { idle: s.character.sprite_sets.idle, talk: s.character.sprite_sets.talk } })],
    film: { scenario: TL, view: 'attic', crop: [305, 282, 360], click: ['round_door', 'look'], lead: 0.4, seconds: 6, poster: 4 } },
  { key: 'wearable', family: 'people', keys: ['equip_item', 'unequip_item', 'wearable'], title: 'Something he wears',
    what: 'An item with a wearable is drawn on the hero once equipped: the helmet rides his head on every frame of his walk.',
    doc: 'character-sprite', snip: [HV, null, 'wearable', (s) => item(s, 'emergency_suit_helmet').wearable],
    film: { view: 'act1_security_hub', at: { x: 300, y: 690, facing: 'right' },
      setup: [{ type: 'add_item', item: 'emergency_suit_helmet' }, { type: 'equip_item', item: 'emergency_suit_helmet' }],
      click: ['key_card_drawer', 'hand'], crop: [200, 120, 740], lead: 0.2, seconds: 4.2, poster: 2 } },
  { key: 'portraits', family: 'people', keys: ['speakers', 'portrait', 'speaker'], title: 'Who is speaking',
    what: 'setting.speakers gives each speaker a portrait once; every line with that speaker shows it beside the words.',
    doc: 'portraits', snip: [BM, null, 'speakers', (s) => ({ Dunleavy: s.setting.speakers.Dunleavy, Kroll: s.setting.speakers.Kroll })],
    film: { scenario: BM, view: 'cell', pixel: true, settle: 9, still: true, click: ['shoes_face', 'talk'], lead: 0.2, seconds: 5.6, poster: 5.2 } },
  { key: 'look_range', family: 'people', keys: ['look_range', 'talk_range', 'walk_to'], demo: 'range', data: (s) => { const o = s.objects.find((x) => x.talk_range && x.look_range); return { name: o.name, look: o.look_range, talk: o.talk_range }; }, title: 'Walk up before you look',
    what: 'look_range and talk_range: a small detail clicked from across the room walks him into range first, so he never reads a label from the far wall.',
    doc: 'walkable-areas-click-to-walk', snip: [BM, 'chow_hall', null, (s) => { const o = s.objects.find((x) => x.talk_range && x.look_range) ?? s.objects.find((x) => x.talk_range); return { id: o.id, look_range: o.look_range, talk_range: o.talk_range }; }] },

  // ── Words and story
  { key: 'show_dialogue', family: 'story', keys: ['show_dialogue', 'portrait', 'speakers'], title: 'A conversation with choices',
    what: 'show_dialogue opens the choices; each answer can set flags, and a choice can show only when its condition holds.',
    doc: 'effect-types', snip: [BM, 'cell', null, (s) => effect(obj(s, 'shoes_face'), 'show_dialogue')],
    film: { scenario: BM, view: 'cell', pixel: true, settle: 9, click: ['shoes_face', 'talk'], lead: 0.4, seconds: 6, poster: 5 } },
  { key: 'sequence', family: 'story', keys: ['sequence', 'after_voice', 'delay_then'], demo: 'sequence', data: (s) => ({ beats: effect(item(s, 'grandpas_drawing'), 'sequence').beats.map((b) => ({ wait: b.wait ?? 0, after_voice: !!b.after_voice, line: effect(b, 'message')?.text, closeup: !!effect(b, 'show_closeup') })) }), title: 'A moment, beat by beat',
    what: 'sequence stages a moment in beats: each waits for the last line\'s voice (after_voice) or a set time, so re-recording a line re-times nothing.',
    doc: 'notable-effects', snip: [TL, 'attic', null, (s) => effect(s.items.find((i) => i.id === 'grandpas_drawing'), 'sequence')] },
  { key: 'styles', family: 'story', keys: ['style', 'telepathic', 'radio', 'comms'], title: 'Voices in the head',
    what: 'message style sets how a line looks: telepathic for a creature in your head, radio and comms for a voice over the air.',
    doc: 'effect-types', snip: [HV, 'act1_feeding_station', null, (s) => effect(s.objects, 'message', (o) => o.style === 'telepathic')],
    film: { view: 'act1_feeding_station', full: true, still: true, steps: [{ at: 0.1, effects: [{ __from: 'styles' }] }], lead: 0, seconds: 2.2, poster: 2 } },
  { key: 'cutscene', family: 'story', keys: ['play_cutscene', 'cutscenes'], title: 'A cinematic between rooms',
    what: 'play_cutscene plays a named setting.cutscenes cinematic: pictures, camera moves, sounds and lines, then back to play.',
    doc: 'cutscenes-and-a-playable-prologue', snip: [HV, null, 'abduction', (s) => s.setting.cutscenes.abduction[0]],
    film: { view: 'act1_stasis_hold', full: true, steps: [{ at: 0.1, effects: [{ type: 'play_cutscene', cutscene: 'abduction' }] }], skip: 3, lead: 0, seconds: 6, poster: 3.5 } },
  { key: 'prologue', family: 'story', keys: ['prologue', 'enter_camera', 'wake'], title: 'A prologue you play',
    what: 'setting.prologue makes the opening playable: the spacewalk starts on a slow enter_camera pull-back while the stars drift.',
    doc: 'a-playable-prologue', snip: [HV, 'intro_spacewalk', null, (s) => ({ prologue: s.setting.prologue, enter_camera: view(s, 'intro_spacewalk').enter_camera })],
    film: { view: 'intro_spacewalk', full: true, settle: 0.5, lead: 0, seconds: 6, poster: 5, speed: 2 } },
  { key: 'fallbacks', family: 'story', keys: ['fallbacks', 'fallback', 'random_message'], demo: 'fallbacks', data: (s) => { const f = s.setting.fallbacks; const name = (id) => obj(s, id).name.toLowerCase(); const pick = [['hand', 'milk_crock'], ['talk', 'hearth'], ['use_item', 'beehive', item(s, 'oven_mitts').name], ['look', 'plaques']]; return { lines: pick.map(([v, o, it]) => ({ verb: v, line: f[v][0].replaceAll('{object}', name(o)).replaceAll('{item}', (it || '').toLowerCase()) })) }; }, title: 'Every click gets an answer',
    what: 'fallbacks are the catch-all lines in the hero\'s own voice, for anything a builder didn\'t answer: an object, an item, a room or the whole game.',
    doc: 'setting--views', snip: [WR, null, 'fallbacks', (s) => s.setting.fallbacks] },
  { key: 'journal', family: 'story', keys: ['journal'], title: 'A journal of what mattered',
    what: 'A message with journal: true is kept: press J and the game\'s important lines are there to read again.',
    doc: 'journal', snip: [HV, null, null, (s) => effect(s.objects, 'message', (o) => o.journal)],
    film: { view: 'act1_stasis_hold', full: true, hud: true, still: true, quiet: true,
      setup: (s) => s.objects.flatMap((o) => (o.interactions ?? []).map((i) => effect(i, 'message', (x) => x.journal))).filter(Boolean).slice(0, 5).map(({ voice, ...m }) => m),
      steps: [{ at: 0.2, key: 'j' }], lead: 0, seconds: 1.4, poster: 1.2 } },
  { key: 'game_over', family: 'story', keys: ['game_over', 'add_score', 'win_conditions', 'epilogue'], title: 'Walking out to the win',
    what: 'traverse walks her out through the door, then game_over shows the win card with its epilogue.',
    doc: 'win--lose-conditions', snip: [TL, 'attic', null, (s) => effect(s, 'game_over', (o) => o.result === 'win')],
    film: { scenario: TL, view: 'attic', setup: [{ type: 'set_state', object: 'round_door', state: 'unlocked' }, { type: 'show_object', object: 'door_open' }],
      click: ['round_door', 'hand'], lead: 0.4, seconds: 9, poster: 8 } },
  { key: 'branches', family: 'story', keys: ['conditional_effect', 'flag_is', 'flag_not', 'set_flag', 'all_of', 'any_of'], demo: 'branch', data: (s) => { const c = view(s, 'yard').on_enter[0]; return { flags: c.when.map((w) => `${w.type === 'flag_not' ? 'not ' : ''}${w.flag}`), yes: effect(c.then, 'message').text, no: effect(c.else, 'message').text }; }, title: 'The game remembers',
    what: 'set_flag remembers a fact; conditions read it, and conditional_effect does one thing or the other: the same door answers differently tonight.',
    doc: 'notable-effects', snip: [BM, 'yard', null, (s) => view(s, 'yard').on_enter[0]] },

  // ── Puzzles
  { key: 'open_widget', family: 'puzzles', keys: ['open_widget', 'widget_solved', 'puzzle_widgets'], title: 'A colour lock',
    what: 'open_widget opens a keypad over the room: Grandpa\'s round door wants four colours in order.',
    doc: 'overlay-widgets-implemented-keypad', snip: [TL, null, 'puzzle_widgets', (s) => s.puzzle_widgets[0]],
    film: { scenario: TL, view: 'attic', full: true, click: ['round_door', 'hand'], lead: 0.4, seconds: 5, poster: 4.2 } },
  { key: 'rhythm', family: 'puzzles', keys: ['rhythm'], title: 'Answer in time',
    what: 'A rhythm widget plays a phrase of long and short beats; the player answers it in time with the mouse or Space.',
    doc: 'rhythm-widget', snip: [HV, null, null, (s) => s.puzzle_widgets.find((w) => w.widget_type === 'rhythm')],
    film: { view: 'act1_v6_court_queen', full: true, still: true, steps: [{ at: 0.1, effects: [{ type: 'open_widget', widget: 'v6_queen_audience' }] }], lead: 0, seconds: 1.6, poster: 1.4 } },
  { key: 'combinations', family: 'puzzles', keys: ['combinations', 'consumes'], demo: 'combine', data: (s) => ({ line: s.combinations[0].message }), icons: [HV, ['restraint_strap', 'carcass_hook', 'grappling_line']], title: 'Two things make a third',
    what: 'A combination joins two items into a new one, with its own line and voice; consumes takes the two away.',
    doc: 'combinations', snip: [HV, null, null, (s) => s.combinations[0]] },
  { key: 'items', family: 'puzzles', keys: ['add_item', 'remove_item', 'has_item', 'not_has_item', 'item_count', 'transform_item', 'use_item'], demo: 'items', data: (s) => ({ line: effect(inter(s, 'beehive', 'use_item', 0, 'smoke_jar'), 'message')?.text, target: obj(s, 'beehive').name }), icons: [WR, ['smoke_jar', 'mortar', 'fire_pepper', 'honeycomb']], title: 'Pick it up, use it on something',
    what: 'add_item puts a thing in the inventory; selecting it and clicking the world runs use_item with that item\'s id, and has_item gates what follows.',
    doc: 'items', snip: [WR, 'warmhouse', null, (s) => inter(s, 'beehive', 'use_item', 0, 'smoke_jar')] },
  { key: 'show_closeup', family: 'puzzles', keys: ['show_closeup', 'examine'], title: 'A clue in close-up',
    what: 'show_closeup frames a detail picture over the room: examine Grandpa\'s drawing and the balloons hold the lock\'s colours.',
    doc: 'effect-types', snip: [TL, null, null, (s) => item(s, 'grandpas_drawing').examine[0]],
    film: { scenario: TL, view: 'attic', full: true, still: true, setup: [{ type: 'add_item', item: 'grandpas_drawing' }], steps: [{ at: 0.1, examine: 'grandpas_drawing' }], lead: 0, seconds: 1.6, poster: 1.4 } },
  { key: 'score', family: 'puzzles', keys: ['add_score', 'max_score', 'bonus', 'max_bonus'], demo: 'score', data: (s) => ({ max: s.setting.max_score, bonus: s.setting.max_bonus, score_format: s.setting.score_format, bonus_format: s.setting.bonus_format }), title: 'Points and secret bonuses',
    what: 'add_score awards points once each; bonus points sit outside max_score, and the end card counts them on a line of their own.',
    doc: 'setting--views', snip: [TL, null, null, (s) => ({ max_score: s.setting.max_score, score_format: s.setting.score_format, max_bonus: s.setting.max_bonus, bonus_format: s.setting.bonus_format })] },
  { key: 'states', family: 'puzzles', keys: ['set_state', 'object_state', 'initial_state'], demo: 'states', data: (s) => ({ states: ['locked', 'unlocked', 'open'].filter((x) => JSON.stringify(s).includes(`"state":"${x}"`) || x === obj(s, 'round_door').initial_state) }), title: 'Things that change',
    what: 'set_state moves an object from state to state (locked, unlocked, open), and object_state lets every later click answer for the state it is in.',
    doc: 'object-states', snip: [TL, 'attic', null, (s) => ({ id: 'round_door', initial_state: obj(s, 'round_door').initial_state, interactions: obj(s, 'round_door').interactions.slice(0, 2).map((i) => ({ verb: i.verb, when: i.when })) })] },

  // ── Danger and time
  { key: 'death', family: 'danger', keys: ['game_over', 'allow_undo', 'sprite_set'], title: 'A death, then Undo',
    what: 'The first try only warns; the second runs traverse with a crouch, a leap and a fall (sprite sets), then game_over shows the card with Undo.',
    doc: 'win--lose-conditions', snip: [HV, 'act1_stasis_hold', null, (s) => effect(obj(s, 'platform_gap'), 'traverse', (o) => o.sprite_set === 'crouch')],
    film: { view: 'act1_stasis_hold', full: true, hud: true, at: { x: 500, y: 714, facing: 'right' }, setup: [{ type: 'set_flag', flag: 'gap_eyed', value: 'true' }], click: ['platform_gap', 'hand'], skip: 2.6, lead: 0.2, seconds: 7, speed: 1.6, poster: 6.9 } },
  { key: 'patrols', family: 'danger', keys: ['patrols', 'patrol_near', 'patrol_active', 'warn_seconds'], title: 'A patrol, with a warning',
    what: 'A patrol sweeps on the game clock; warn_seconds before it comes the warning plays, and patrol_near lets a hiding place or a hint answer it.',
    doc: 'patrols-and-the-game-clock', snip: [HV, 'act1_stasis_hold', null, (s) => { const p = s.patrols[0]; return { id: p.id, when: p.when, period: p.period, warn_seconds: p.warn_seconds, warn_message: p.warn_message, sprite: p.sprite }; }],
    film: { view: 'act1_stasis_hold', full: true, patrols: true, setup: [{ type: 'set_flag', flag: 'curator_glimpsed', value: 'true' }], skip: 33, lead: 0, seconds: 6, speed: 2, poster: 4 } },
  { key: 'clock', family: 'danger', keys: ['clock', 'time_after', 'time_before', 'status_line'], demo: 'clock', data: (s) => ({ chips: ['Morning · Yard day', 'Evening · Chow: knock, {flag:chow_left} left', 'Night · Tomorrow: showers'].filter((t) => s.setting.status_line.some((x) => x.text.includes(t))).map((t) => `Day 3 · ${t.replace('{flag:chow_left}', '2')}`) }), title: 'A clock and a day loop',
    what: 'The game clock runs while you play; time_after and time_before read it, and a status_line chip tells the player where they are in the day.',
    doc: 'patrols-and-the-game-clock', snip: [BM, null, 'status_line', (s) => ['Morning · Yard day', 'Evening · Chow: knock', 'Night · Tomorrow: showers'].map((c) => s.setting.status_line.find((x) => x.text.includes(c)))] },
  { key: 'meters', family: 'danger', keys: ['meters', 'meter_add', 'meter_set', 'meter_transfer', 'meter_below', 'meter_above'], demo: 'meter', data: (s) => { const m = s.meters[0]; return { label: m.label, max: m.max, color: m.color, warnings: m.warnings.map((w) => ({ at: w.at, line: w.message })) }; }, title: 'Something running out',
    what: 'A meter drains as you act (breath, light, warmth); warnings speak at set levels, a refill puts it back, and on_empty is the death.',
    doc: 'meters', snip: [HV, null, null, (s) => s.meters[0]] },
  { key: 'cycles', family: 'danger', keys: ['cycles', 'cycle_is', 'sync_cycle', 'frame_when'], demo: 'cycle', data: (s) => ({ phases: s.cycles[0].phases.map((p) => ({ id: p.id, seconds: p.seconds })) }), title: 'A rhythm the room keeps',
    what: 'A cycle loops through timed phases (a breath in, a breath out); cycle_is lets a duct be safe only on the in-breath, and sprites follow the beat.',
    doc: 'cycles', snip: [HV, null, null, (s) => s.cycles[0]] },
  { key: 'pursuers', family: 'danger', keys: ['pursuers', 'pursuer_near', 'pursuer_divert', 'pursuer_reset', 'sense'], demo: 'pursuer', data: (s) => ({ name: s.pursuers[0].name, start: s.pursuers[0].start_distance, hum: s.pursuers[0].hum_message }), title: 'Something hunting behind the walls',
    what: 'A pursuer moves room to room through its zone, closer every turn; sense tells the player how near and which way, and a lure diverts it.',
    doc: 'pursuers-behind-walls', snip: [HV, null, null, (s) => { const p = s.pursuers[0]; return { ...p, zone: p.zone }; }] },
  { key: 'checkpoints', family: 'danger', keys: ['set_checkpoint', 'clear_checkpoint', 'checkpoint_is'], demo: 'checkpoint', data: (s) => ({ text: effect(s, 'set_checkpoint').text }), title: 'Start again from here',
    what: 'set_checkpoint marks a place to restart from: die deep in the maze and Restart from… puts you at its door, not the beginning.',
    doc: 'checkpoints', snip: [HV, null, null, (s) => effect(s, 'set_checkpoint')] },
  { key: 'cues', family: 'danger', keys: ['visual_cue', 'shake', 'red_pulse', 'flash', 'fade_to_black'], demo: 'cues', poster: 'death', title: 'Shake, flash, fade',
    what: 'visual_cue shakes the picture, pulses it red, flashes, flickers, dims, or fades to black and back while time passes.',
    doc: 'effect-types', snip: [BM, 'cell', null, (s) => effect(s, 'visual_cue', (o) => o.cue === 'fade_to_black')] },

  // ── Light, sound and pictures
  { key: 'particles', family: 'look', keys: ['particles', 'ambient_lighting'], title: 'Dust in the lamplight',
    what: 'view.particles drifts motes and twinkles over the painting, and ambient_lighting breathes the lamps.',
    doc: 'particles', snip: [TL, 'attic', 'particles', (s) => view(s, 'attic').particles],
    film: { scenario: TL, view: 'attic', lead: 0.2, seconds: 5, poster: 2 } },
  { key: 'lighting', family: 'look', keys: ['lighting_variants', 'flash'], title: 'The light comes on',
    what: 'He climbs to the lamp; lighting_variants swap the room\'s lights when lamp_lit is set, a flash cue fires, and the schooner turns away.',
    doc: 'views', snip: [HM, 'room', 'lighting_variants', (s) => view(s, 'room').lighting_variants],
    film: { scenario: HM, view: 'room', pixel: true, setup: [{ type: 'add_item', item: 'lamp_wick' }, { type: 'add_item', item: 'oil_can_full' }, { type: 'add_item', item: 'dry_matches' }, { type: 'set_flag', flag: 'schooner_1', value: 'true' }],
      at: { x: 880, y: 660, facing: 'right' }, click: ['stair', 'move'], skip: 4.6, lead: 0.2, seconds: 6, poster: 3.6 } },
  { key: 'glow', family: 'look', keys: ['glow', 'set_animation'], title: 'A glow that breathes',
    what: 'sprite.glow lights an object from inside, pulsing: the override glyph on the lab terminal.',
    doc: 'object-sprites', snip: [HV, null, 'glow', (s) => s.objects.find((o) => o.sprite?.glow).sprite.glow],
    film: { view: 'act1_lab_terminal_closeup', setup: [{ type: 'set_flag', flag: 'terminal_unlocked', value: 'true' }], crop: [340, 200, 320], lead: 0.2, seconds: 4, poster: 1.5 } },
  { key: 'idle', family: 'look', keys: ['sprite', 'sequence', 'frame_sounds', 'loop'], title: 'A room that is alive',
    what: 'Object sprites loop their own frames: steam off the hot spring, a bee at the hive, all placed in the room\'s JSON.',
    doc: 'object-sprites', snip: [WR, 'warmhouse', 'sprite', (s) => obj(s, 'spring_steam').sprite],
    film: { scenario: WR, view: 'warmhouse', crop: [80, 150, 640], lead: 0.2, seconds: 5, poster: 2.5 } },
  { key: 'cctv', family: 'look', keys: ['cctv', 'screen_feed', 'patrol_near'], title: 'Live camera feeds',
    what: 'view.cctv shows other rooms live, one camera at a time (object.screen_feed puts one inside a painted monitor): flick through the feeds and learn the ship.',
    doc: 'security-feeds-viewcctv', snip: [HV, 'act1_security_cctv', 'cctv', (s) => view(s, 'act1_security_cctv').cctv],
    film: { view: 'act1_security_cctv', patrols: true, steps: [{ at: 1.8, press: '[data-cctv-next]' }, { at: 3.6, press: '[data-cctv-next]' }], lead: 0.2, seconds: 5.6, poster: 1 } },
  { key: 'pixel_art', family: 'look', keys: ['pixel_art'], title: 'Real pixel art',
    what: 'setting.pixel_art draws the game on its own pixel grid (480x270 here), scaled by whole pixels, never blurred.',
    doc: 'pixel-art', snip: [BM, null, 'pixel_art', (s) => s.setting.pixel_art],
    film: { scenario: BM, view: 'chow_hall', pixel: true, settle: 9, still: true, crop: [20, 300, 300], lead: 0, seconds: 1, poster: 0.5, nearest: true } },
  { key: 'grain', family: 'look', keys: ['sprite_grain', 'sprite_filter', 'filter'], title: 'Sprites lit like the room',
    what: 'sprite_filter tints every sprite to the room\'s light, and sprite_grain lays the painting\'s paper grain over flat sprite art.',
    doc: 'setting--views', snip: [TL, null, null, (s) => ({ sprite_grain: s.setting.sprite_grain, filter: obj(s, s.objects.find((o) => o.sprite?.filter).id).sprite.filter })],
    film: { scenario: TL, view: 'attic', still: true, crop: [500, 330, 340], lead: 0, seconds: 1, poster: 0.5 } },
  { key: 'music', family: 'look', keys: ['music', 'music_variants', 'ambient_audio', 'sounds', 'play_sound'], demo: 'music', data: (s) => ({ flag: s.setting.music_variants[0].when[0].flag, music: s.setting.music_variants[0].music.split('/').pop(), base: view(s, 'act1_stasis_hold').music?.split('/').pop() ?? s.setting.music?.split('/').pop() }), title: 'Music that follows the story',
    what: 'Each room has its music and ambient bed; music_variants switch to another piece while a condition holds, the alarm theme while the hunters are out.',
    doc: 'setting--views', snip: [HV, null, 'music_variants', (s) => s.setting.music_variants] },

  // ── Help and play
  { key: 'hints', family: 'help', keys: ['hints', 'view.hints', 'nudge'], demo: 'hints', data: (s) => ({ hints: view(s, 'attic').hints.slice(0, 4).map((h) => ({ text: h.text, nudge: h.nudge ?? null, when: (h.when ?? []).length })) }), title: 'Hints that sharpen',
    what: 'Each room\'s hints are a ladder: the last one whose conditions hold is shown, a nudge first and the answer only if asked again.',
    doc: 'view-hints', snip: [TL, 'attic', 'hints', (s) => view(s, 'attic').hints.slice(1, 3)] },
  { key: 'first_match', family: 'help', keys: ['interactions', 'when'], demo: 'match', data: (s) => ({ rows: obj(s, 'stair').interactions.filter((i) => i.verb === 'move').map((i) => ({ when: (i.when ?? []).map((w) => `${w.type} ${w.item ?? w.flag ?? ''}`.trim()), line: effect(i.then, 'message')?.text })) }), title: 'First match wins, last hint wins',
    what: 'Interactions are read top down and the first whose conditions hold runs; hints are the opposite: the last that holds is shown.',
    doc: 'interaction-resolution', snip: [HM, 'room', null, (s) => obj(s, 'stair').interactions.slice(1, 5).map((i) => ({ verb: i.verb, when: i.when, then: i.then.length > 1 ? '…' : i.then }))] },
  { key: 'verbs', family: 'help', keys: ['verb_nudge', 'simple_verbs', 'tutorial'], demo: 'verbs', title: 'Four verbs, one right-click',
    what: 'Right-click cycles Look, Move, Hand and Talk, each with its own cursor; verb_nudge shows the badge, simple_verbs makes one smart click for young players.',
    doc: 'interaction-verbs', snip: [TL, null, null, (s) => ({ verb_nudge: s.setting.verb_nudge, simple_verbs: s.setting.simple_verbs })] },
  { key: 'passwords', family: 'help', keys: ['passwords', 'reveal_when'], title: 'Codes for a milestone',
    what: 'setting.passwords: reach a milestone and the game shows a code; type it on the card next time to start right there.',
    doc: 'passwords-settingpasswords', snip: [BM, null, null, (s) => s.setting.passwords[0]],
    film: { scenario: BM, view: 'cell', pixel: true, full: true, hud: true, settle: 9, still: true, steps: [{ at: 0.1, press: '[data-hud-menu]' }, { at: 0.4, pressText: 'Enter a code' }], lead: 0, seconds: 1.2, poster: 1 } },
  { key: 'saves', family: 'help', keys: ['saves'], title: 'Save and restore',
    what: 'setting.saves (on by default): five slots and an autosave on every room change, Restore on a death card, Continue on the adventure\'s card.',
    doc: 'saved-games-settingsaves', snip: [WR, null, null, null, '"setting": {\n  "saves": true\n}\n\nOn by default: every adventure saves,\nwith nothing to write. false turns it off.'],
    film: { scenario: WR, view: 'den', full: true, hud: true, still: true, steps: [{ at: 0.1, press: '[data-hud-menu]' }, { at: 0.4, press: '[data-save-open]' }], lead: 0, seconds: 1.2, poster: 1 } },
  { key: 'coop', family: 'help', keys: ['coop'], demo: 'coop', poster: 'exits', title: 'Play together',
    what: 'Up to four players share one game: the host\'s engine decides, every screen follows, and each player\'s cursor shows its verb and what a click would do.',
    doc: null, snip: [WR, null, null, null, 'Nothing to write: every adventure can be\nplayed together. Invite friends from the\nPlay page; the host picks the adventure\nand Begin starts it on every screen.'] },
];

// ---- arguments ------------------------------------------------------------------------------------------------------
const args = process.argv.slice(2);
const opt = { only: '', fps: 15, width: 480, base: process.env.PLAYTHROUGH_BASE || 'http://localhost:5173', keep: null, index: false, check: false };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
  const k = a.replace(/^--/, '');
  if (!a.startsWith('--') || !(k in opt)) { console.error(`unknown argument ${a}\n${USAGE}`); process.exit(1); }
  if (typeof opt[k] === 'boolean') opt[k] = true;
  else opt[k] = typeof opt[k] === 'number' ? Number(args[++i]) : args[++i];
}
const keys = new Set(FEATURES.map((f) => f.key));
if (keys.size !== FEATURES.length) { console.error('two features share a key'); process.exit(1); }
const only = opt.only ? new Set(opt.only.split(',')) : null;
const todo = FEATURES.filter((f) => f.film && (!only || only.has(f.key)));
if (only && [...only].some((k) => !keys.has(k) || !FEATURES.find((f) => f.key === k).film)) { console.error(`unknown or unfilmed key in --only: ${opt.only}`); process.exit(1); }

// ---- the index ------------------------------------------------------------------------------------------------------
const scenarioOf = (f) => f.film?.scenario ?? f.snip[0];
const roomName = (id, v) => (v ? view(scenario(id), v)?.name || v : 'the whole game');
const files = (f) => (!f.film ? [] : f.film.still ? [`${f.key}.webp`] : ['webm', 'mp4', 'webp'].map((x) => `${f.key}.${x}`));

function buildIndex() {
  return FEATURES.map((f) => {
    // [scenario, view, key, get] reads the snippet from the scenario; a fifth entry is words instead, for a feature
    // that needs no JSON (saves are on by default, co-op is the lobby's)
    const [sid, sview, skey, get, literal] = f.snip;
    const value = literal ?? get(scenario(sid));
    if (value === undefined || value === null) throw new Error(`${f.key}: its snippet is gone from ${sid}/scenario.json`);
    const filmedIn = f.film ? scenarioOf(f) : sid;
    const kind = f.film ? (f.film.still ? 'still' : 'clip') : 'demo';
    const t = {
      key: f.key, family: f.family, kind, keys: f.keys, title: f.title, what: f.what,
      scenario: filmedIn, showcase: scenario(filmedIn).metadata?.title || filmedIn, room: roomName(filmedIn, f.film ? f.film.view : sview),
      doc: f.doc, snippet: { text: literal ?? snippetText(skey, value), note: !!literal, from: `${scenario(sid).metadata?.title || sid}${sview ? ` · ${roomName(sid, sview)}` : ''}` },
    };
    if (kind === 'clip') Object.assign(t, { webm: `/menu/clips/${f.key}.webm`, mp4: `/menu/clips/${f.key}.mp4`, poster: `/menu/clips/${f.key}.webp` });
    if (kind === 'still') t.poster = `/menu/clips/${f.key}.webp`;
    if (kind === 'demo') {
      t.demo = f.demo;
      if (f.data) t.data = f.data(scenario(sid));
      if (f.poster) t.poster = `/menu/clips/${f.poster}.webp`;
      if (f.icons) {
        const [iid, ids] = f.icons;
        t.icons = ids.map((id) => ({ id, name: item(scenario(iid), id).name, src: `/scenarios/${iid}/${item(scenario(iid), id).icon_file}` }));
      }
    }
    return t;
  });
}

function writeIndex() {
  const index = buildIndex();
  const out = { families: FAMILIES.map(([id, name]) => ({ id, name })), tiles: index };
  fs.writeFileSync(path.join(OUT, 'index.json'), JSON.stringify(out, null, 2) + '\n');
  const total = fs.readdirSync(OUT).reduce((a, f) => a + fs.statSync(path.join(OUT, f)).size, 0);
  const n = (k) => index.filter((t) => t.kind === k).length;
  console.log(`wrote client/public/menu/clips/index.json: ${index.length} tiles (${n('clip')} clips, ${n('still')} stills, ${n('demo')} demos), ${(total / 1048576).toFixed(2)} MB in all`);
  return index;
}

/** The doc anchors the reader makes (DocsViewer's slug: GitHub's, for h1-h3). */
function docAnchors() {
  const md = fs.readFileSync(path.join(ROOT, 'docs/SCENARIO_SCHEMA.md'), 'utf8').replace(/```[\s\S]*?```/g, '');
  const seen = new Map(), out = new Set();
  for (const m of md.matchAll(/^(#{1,3}) (.+)$/gm)) {
    const text = m[2].replace(/`/g, '').replace(/\[([^\]]*)\]\([^)]*\)/g, '$1').replace(/\*\*/g, '');
    const base = text.toLowerCase().trim().replace(/<[^>]+>/g, '').replace(/&[a-z]+;|&#\d+;/g, '').replace(/[^\p{L}\p{N}\s_-]/gu, '').replace(/\s/g, '-');
    const n = seen.get(base) ?? 0; seen.set(base, n + 1);
    out.add(n ? `${base}-${n}` : base);
  }
  return out;
}

function check() {
  const bad = [];
  let index = [];
  try { index = buildIndex(); } catch (e) { bad.push(String(e.message)); }
  const anchors = docAnchors();
  for (const f of FEATURES) {
    if (f.doc && !anchors.has(f.doc)) bad.push(`${f.key}: no heading #${f.doc} in docs/SCENARIO_SCHEMA.md`);
    for (const x of files(f)) if (!fs.existsSync(path.join(OUT, x))) bad.push(`${f.key}: ${x} is missing (film it: --only ${f.key})`);
    if (f.poster && !fs.existsSync(path.join(OUT, `${f.poster}.webp`))) bad.push(`${f.key}: its backdrop ${f.poster}.webp is missing`);
  }
  let written = null;
  try { written = JSON.parse(fs.readFileSync(path.join(OUT, 'index.json'), 'utf8')); } catch { bad.push('index.json is missing or unreadable'); }
  if (written && index.length && JSON.stringify(written.tiles) !== JSON.stringify(index)) bad.push('index.json is stale: run node tools/make-build-clips.mjs --index');
  const total = fs.readdirSync(OUT).reduce((a, f) => a + fs.statSync(path.join(OUT, f)).size, 0) / 1048576;
  if (total > BUDGET_MB) bad.push(`the clips are ${total.toFixed(2)} MB, over the ${BUDGET_MB} MB budget`);
  const used = new Set(['index.json', ...FEATURES.flatMap(files)]);
  for (const f of fs.readdirSync(OUT)) if (!used.has(f)) bad.push(`${f} is in clips/ but no tile uses it`);
  console.log(bad.length ? bad.map((b) => `  FAIL  ${b}`).join('\n') : `  ok    ${FEATURES.length} tiles: snippets found, doc headings exist, files present, ${total.toFixed(2)} MB of ${BUDGET_MB}`);
  process.exit(bad.length ? 1 : 0);
}

if (opt.check) check();
if (opt.index) { writeIndex(); process.exit(0); }

// ---- filming --------------------------------------------------------------------------------------------------------
// Everything over the picture goes but the subtitles inside it: hover labels, the frame's border, the verb word.
const HIDE_HUD = `
  [data-verb-label], [data-hotspot-reveal], [data-room-name], [data-hint-button], [data-hud-menu], [data-items-tab] { visibility: hidden !important; }
  [data-object-hotspot]:not([data-frame]):not([data-character]) { background: none !important; border: none !important; box-shadow: none !important; outline: none !important; }
`;
const HIDE_HOVER = `[data-verb-label], [data-hotspot-reveal] { visibility: hidden !important; }
  [data-object-hotspot]:not([data-frame]):not([data-character]) { background: none !important; border: none !important; box-shadow: none !important; outline: none !important; }`;

const work = opt.keep ? path.resolve(opt.keep) : fs.mkdtempSync(path.join(os.tmpdir(), 'build-clips-'));
fs.mkdirSync(OUT, { recursive: true });

async function film(browser, f) {
  const m = f.film, sc = scenarioOf(f);
  const frames = path.join(work, f.key);
  fs.rmSync(frames, { recursive: true, force: true });
  fs.mkdirSync(frames, { recursive: true });
  // `full`: the full-screen layout (no frame), for an overlay taller than the framed picture (the keypad)
  const page = await browser.newPage({ viewport: m.full ? { width: 960, height: 540 } : { width: 1280, height: 860 }, deviceScaleFactor: 2 });
  const errors = [];
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.clock.install();
  await page.goto(`${opt.base}/?play=${encodeURIComponent(sc)}&view=${encodeURIComponent(m.view)}&skipIntro${m.patrols ? '' : '&noPatrols'}${m.full ? '' : '&framed'}`);
  await page.waitForFunction(() => window.__engine && window.__playerClick, null, { timeout: 30000 });
  await page.waitForTimeout((m.settle ?? 3) * 1000);      // the room settles (walk-in, a wake-up, opening lines)
  const setup = typeof m.setup === 'function' ? m.setup(scenario(sc)) : m.setup;
  await page.evaluate(({ setup, at, quiet }) => {
    const e = window.__engine;
    e.dismissMessages?.(); e.cancelDelays?.();
    if (setup?.length) e.runEffects(setup);
    if (quiet) e.dismissMessages?.();                     // `quiet`: the setup's own lines are not the moment
    if (at) e.setCharacterPosition(at);                   // start him near the moment, so the clip isn't a long walk
    window.__bump?.();
  }, { setup: setup || [], at: m.at || null, quiet: !!m.quiet });
  await page.addStyleTag({ content: m.hud ? HIDE_HOVER : HIDE_HUD });
  await page.mouse.move(2, 2);
  await page.waitForTimeout(600);
  await page.clock.pauseAt(Date.now() + 1000);
  const box = m.full ? { x: 0, y: 0, width: 960 } : await (await page.$('[data-game-view]')).boundingBox();
  // `crop` [x, y, width] in the game's 960-wide picture: a small moment filmed close (the height follows 16:9)
  const k = box.width / 960, [cx, cy, cw] = m.crop || [0, 0, 960];
  const clip = { x: box.x + cx * k, y: box.y + cy * k, width: cw * k, height: cw * k * 9 / 16 };
  const step = 1000 / opt.fps * (m.speed ?? 1);            // `speed`: a slow move filmed faster than life
  const total = Math.round(m.seconds * opt.fps);
  const at = Math.round((m.lead ?? 0.4) * opt.fps);
  const skipAt = m.skip ? (m.click ? at + 1 : at) : -1;   // after the click, or before the first frame
  const t0 = await page.evaluate(() => document.timeline.currentTime);
  let clock = 0;
  const run = async (ms) => {
    await page.clock.runFor(ms);
    clock += ms;
    await page.evaluate((t) => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = t; } }, t0 + clock);
  };
  for (let f2 = 0; f2 < total; f2++) {
    if (f2 === at && m.click) {
      const ok = await page.evaluate(([o, v, it]) => window.__playerClick(o, v, it), m.click);
      if (!ok) throw new Error(`${f.key}: the click on ${m.click.join(' ')} was refused`);
    }
    for (const st of m.steps || []) {                    // later beats: a dialogue choice, another click
      if (f2 !== Math.round(st.at * opt.fps)) continue;
      if (st.press) { await page.evaluate((sel) => document.querySelector(sel)?.click(), st.press); continue; }   // the player's own control (a camera's ▶)
      if (st.pressText) { await page.evaluate((t) => [...document.querySelectorAll('button')].find((b) => b.textContent.includes(t))?.click(), st.pressText); continue; }
      if (st.key) { await page.keyboard.press(st.key); continue; }
      if (st.examine) { await page.evaluate((it) => { window.__playerExamine(it); window.__bump?.(); }, st.examine); continue; }
      if (st.effects) {
        // `{__from: key}`: the effect the tile's own snippet shows (a line that really is in the game)
        const effs = st.effects.map((x) => (x.__from ? FEATURES.find((y) => y.key === x.__from).snip[3](scenario(sc)) : x));
        await page.evaluate((e) => { window.__engine.runEffects(e); window.__bump?.(); }, effs);
        continue;
      }
      const ok = await page.evaluate((x) => (x.choose != null ? (window.__playerChoose(x.choose), true) : window.__playerClick(...x.click)), st);
      if (!ok) throw new Error(`${f.key}: the step at ${st.at} s was refused`);
    }
    if (f2 === skipAt) await run(m.skip * 1000);
    await run(step);
    if (m.still && f2 !== Math.min(Math.round(m.poster * opt.fps), total - 1)) continue;
    await page.screenshot({ path: path.join(frames, `f${String(f2).padStart(5, '0')}.png`), clip });
  }
  await page.close();
  if (errors.length) throw new Error(`${f.key}: page errors\n${errors.join('\n')}`);
  return frames;
}

function encode(f, frames) {
  const m = f.film;
  const w = opt.width, h = Math.round(w * 9 / 32) * 2;
  const flags = m.nearest ? 'neighbor' : m.pixel ? 'area' : 'lanczos';
  const pick = Math.min(Math.round(m.poster * opt.fps), Math.round(m.seconds * opt.fps) - 1);
  const still = path.join(frames, `f${String(pick).padStart(5, '0')}.png`);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', still, '-vf', `scale=${w}:${h}:flags=${flags}`, '-quality', '80', path.join(OUT, `${f.key}.webp`)]);
  if (m.still) return;
  const fade = 0.35, len = m.seconds;
  const vf = `scale=${w}:${h}:flags=${flags},fade=t=in:st=0:d=${fade},fade=t=out:st=${(len - fade).toFixed(2)}:d=${fade}`;
  const common = ['-y', '-loglevel', 'error', '-framerate', String(opt.fps), '-i', path.join(frames, 'f%05d.png'), '-an', '-vf', vf];
  execFileSync('ffmpeg', [...common, '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '38', '-row-mt', '1', '-pix_fmt', 'yuv420p', path.join(OUT, `${f.key}.webm`)]);
  execFileSync('ffmpeg', [...common, '-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(OUT, `${f.key}.mp4`)]);
}

const { chromium } = require('playwright');
const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
try {
  for (const f of todo) {
    const frames = await film(browser, f);
    encode(f, frames);
    const kb = files(f).map((x) => `${x.split('.').pop()} ${(fs.statSync(path.join(OUT, x)).size / 1024).toFixed(0)} KB`).join(', ');
    console.log(`  ${f.key}: ${scenarioOf(f)} / ${f.film.view}: ${kb}`);
  }
} finally {
  await browser.close();
}
writeIndex();
if (!opt.keep) fs.rmSync(work, { recursive: true, force: true });
