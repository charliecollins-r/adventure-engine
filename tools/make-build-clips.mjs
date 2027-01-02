#!/usr/bin/env node
// The Build page's "See it in action" gallery: one tile per capability a builder can use, each shown with what fits it
// best, all taken from the adventures in adventures/manifest.json. A tile is one of three kinds:
//   clip   a short muted loop filmed live in a game (<key>.webm, <key>.mp4 and a <key>.webp poster)
//   still  one frame of a game, for a feature whose picture says it all (<key>.webp)
//   demo   a small animated diagram drawn by the menu itself (BuildGallery's demos), for things footage can't show
//          (a meter draining, a cycle's phases, first match against last match)
// A tile can have both: footage (a clip or a still) and its own diagram. Most puzzle patterns are filmed working in one of
// the games (`film` on a pattern: p_<n>.webm), and some effects and conditions show a filmed moment of that very use
// (`look`); the tile plays the footage and, opened, "How it works" shows the diagram.
// Every tile also carries a one-line meaning, the game and room it comes from, the few JSON lines that make it (read
// from that adventure.json now, so they never drift), and the docs/ADVENTURE_SCHEMA.md heading it is explained under.
// It writes client/public/menu/clips/ and its index.json, which BuildClips.tsx (the gallery) and BuildMatrix.tsx (the
// capability map's clip previews) read.
//
//   node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>]
//   node tools/make-build-clips.mjs --index      rewrite index.json only (snippets, names), no browser
//   node tools/make-build-clips.mjs --check      exit 1 if a snippet, a doc heading or a file is missing, a poster is
//                                                near-black, or the clips are over budget
//   node tools/make-build-clips.mjs --posters    re-cut every near-black clip poster from its own clip (no browser)
//
// Each filmed moment opens ?play=<id>&view=<view>&skipIntro&noPatrols&framed in Chromium with a fake clock, puts the
// game in the moment's state through the engine's own effects (`setup`: set_flag, set_state, add_item...), then clicks
// the way a player does (window.__playerClick: he walks there, the interaction runs) and steps the clock frame by
// frame, screenshotting the 960x540 picture. ffmpeg fades the ends and writes the files. Needs the dev server
// (cd client && npm run dev), Playwright and ffmpeg. A moment whose click is refused or whose page errors fails the run.
// --only refilms some moments and keeps the others' files.
// A clip's poster is what its tile shows at rest, so it is never frame 0 or the fade at either end: the moment's own
// `poster` second when that frame is bright enough to read on a small tile, else the brightest frame between the fades
// (a death card or a dark overlay reads as a black tile; the fall before it doesn't). --check fails a poster under
// POSTER_MIN.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { harnessTag } = require('./playthrough/common.cjs');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'client/public/menu/clips');
const BUDGET_MB = 12;
/** A poster darker than this (mean luminance, % of white) reads as a black tile at rest. */
const POSTER_MIN = 8;
/** Each clip fades in and out over this many seconds (the loop's seam); posters come from between the fades. */
const FADE = 0.35;
const USAGE = 'usage: node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>] | --index | --check | --posters [--only key[,key]]';

// ---- reading the adventures ------------------------------------------------------------------------------------------
const cache = {};
const adventure = (id) => (cache[id] ??= JSON.parse(fs.readFileSync(path.join(ROOT, 'adventures', id, 'adventure.json'), 'utf8')));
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
    if (x && typeof x === 'object' && typeof x.__raw === 'string') return x.__raw;   // an elision: "… 2 more"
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
// The gallery's four categories are the Build page's own numbers (the header's "working effects", "working
// conditions", "puzzle patterns"), each with a tile for every item in BuildMatrix.tsx's lists, then More: every
// feature below that isn't one of those (walking, floors, sprites, light, sound, cinematics, passwords, co-op…).
const FAMILIES = [['patterns', 'Puzzle patterns'], ['conditions', 'Conditions'], ['effects', 'Effects'], ['more', 'More']];
// the features' own grouping, kept as each More tile's `group` (the search reads it)
const GROUPS = {
  world: 'Rooms and staging', people: 'Characters', story: 'Words and story', puzzles: 'Puzzles',
  danger: 'Danger and time', look: 'Light, sound and pictures', help: 'Help and play',
};

const TL = 'tilly-and-the-attic-door', BM = 'blackmarsh', HM = 'halfmoon-ledge', FW = 'follow-the-water', MG = 'wreck-of-the-marguerite';
const FTW = 'follow-the-water';
// Halfmoon's kipper becomes `warm_kipper` once warmed on the stove (the owner's ask, Dec 20 2026): its dish tiles read
// whichever id the game has, so the gallery follows the game either side of that change
const KIPPER = adventure(HM).items.some((i) => i.id === 'warm_kipper') ? 'warm_kipper' : 'kipper';
const KIPPER_N = KIPPER === 'warm_kipper' ? 0 : 1;   // the dish's answer that feeds him (the first try with a cold one only gets a line)

/** One tile per capability. `keys` are the effect, condition and JSON names it shows (the capability map lights the
 *  first clip that lists a chip's or block's key). `snip` is [adventure, view (the room it is from, or null for the
 *  whole game), key (the name the value sits under, or null), (s) => the value]. `doc` is an ADVENTURE_SCHEMA heading
 *  (an h2 or h3: the reader anchors only those). `film` is a moment to film (below); `still: true` keeps only its
 *  poster; `demo` names a diagram the menu draws, with `icons` [adventure, item ids] for the ones that show items.
 *
 *  A filmed moment: `view` to open; `lead` how long the room plays before the click, `seconds` the clip's length,
 *  `poster` the second the still is taken at; `at` puts the hero near the moment first ({x, y, facing}); `crop`
 *  [x, y, width] films part of the picture close; `full` films the full-screen layout (its subtitles sit on the
 *  picture: a moment told in words); `width` encodes it wider than --width; `pixel` scales a pixel-art game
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
    film: { adventure: TL, view: 'attic', at: { x: 800, y: 700, facing: 'left' }, click: ['toy_chest', 'hand'], lead: 0.3, seconds: 6, poster: 3.4 } },
  { key: 'exits', family: 'world', keys: ['set_view', 'walk_in', 'view_is', 'not_in_view'], title: 'Through a door to the next room',
    what: 'An exit is a Move that runs set_view; he walks to the door, the room changes, and walk_in walks him in from the edge.',
    doc: 'views', snip: [FW, 'creek', null, (s) => inter(s, 'creek_to_falls', 'move')],
    film: { adventure: FW, view: 'creek', pixel: true, at: { x: 420, y: 600, facing: 'left' }, click: ['creek_to_falls', 'move'], lead: 0.3, seconds: 6, poster: 2.2 } },
  // round 16 (Follow the Water, the Builder: "no gallery tile to find the feature by"): filmed at the ruin, the coatis
  // walk in as she arrives (enter) and a Hand on one sends the pair off up the stair together (leave.with)
  { key: 'comings', family: 'world', keys: ['enter', 'leave', 'with'], title: 'Coming and going',
    what: 'object.enter walks a creature in as the player arrives; object.leave sends it off when she reaches for it, its with list taking the pair along, back next visit. Presentation only: no flag, nothing to prove.',
    doc: 'coming-and-going-objectenter-and-objectleave', snip: [FTW, 'ruin', null, (s) => { const o = obj(s, 'ruin_coati'); return { id: o.id, enter: { ...o.enter, sprite: '…' }, leave: { ...o.leave, sprite: '…' } }; }],
    film: { adventure: FTW, view: 'fig', pixel: true, full: true, width: 640, crop: [400, 190, 560], steps: [{ at: 0.1, effects: [{ type: 'set_view', view: 'ruin' }] }],
      click: ['ruin_coati', 'hand'], lead: 5.6, seconds: 9, poster: 6.3 } },
  { key: 'rope', family: 'world', keys: ['traverse', 'route_facing', 'foreground', 'tether'], title: 'Down the line and up the far bank',
    what: 'traverse carries the hero along a path in beats: down the mud on her liana line, through the stream, up the far bank\'s roots, and up the trail behind its trees (view.foreground keeps them in front of her).',
    doc: 'notable-effects', snip: [FW, 'trail', null, (s) => effect(inter(s, 'gully', 'move', 2), 'traverse')],
    film: { adventure: FW, view: 'trail', pixel: true, full: true, width: 640, at: { x: 400, y: 500, facing: 'left' },
      setup: [{ type: 'set_flag', flag: 'line_tied', value: 'true' }, { type: 'show_object', object: 'liana_coil' }, { type: 'show_object', object: 'hand_line' }],
      click: ['gully', 'move'], lead: 0.3, seconds: 9, speed: 1.4, poster: 4 } },
  { key: 'move_object', family: 'world', keys: ['move_object'], title: 'A crow flies off',
    what: 'move_object sends a sprite along a path: wave at the crow on the razor wire and it flaps away over the marsh.',
    doc: 'effect-types', snip: [BM, 'yard', null, (s) => effect(obj(s, 'yard_crow'), 'move_object')],
    film: { adventure: BM, view: 'yard', pixel: true, settle: 6, crop: [600, 170, 340], click: ['yard_crow', 'hand'], lead: 0.6, seconds: 4.5, poster: 1 } },
  { key: 'chain', family: 'world', keys: ['then', 'play_pose', 'traverse', 'move_object'], title: 'One click, a little scene',
    what: 'Effects chain with then: he kneels to fill the dish (play_pose), steps back (traverse), and the cat leaps down to it (move_object).',
    doc: 'notable-effects', snip: [HM, 'room', null, (s) => effect(inter(s, 'dish', 'use_item', KIPPER_N, KIPPER), 'play_pose')],
    film: { adventure: HM, view: 'room', pixel: true, crop: [0, 170, 620], setup: [{ type: 'add_item', item: KIPPER }, { type: 'set_flag', flag: 'kipper_warm', value: 'true' }], click: ['dish', 'use_item', KIPPER], lead: 0.3, seconds: 7, poster: 4.6 } },
  { key: 'stages', family: 'world', keys: ['visible_when', 'object_visible', 'object_hidden', 'events', 'time_after'], title: 'A threat you watch come closer',
    what: 'Timed events set a flag per stage; each schooner sprite has visible_when on its stage, so the ship draws nearer in the window.',
    doc: 'objects', snip: [HM, 'room', null, (s) => ({ events: [{ ...s.events[0], effects: s.events[0].effects.slice(0, 1) }], schooner_light_1: { visible_when: obj(s, 'schooner_light_1').visible_when } })],
    film: { adventure: HM, view: 'room', pixel: true, crop: [190, 158, 220], at: { x: 640, y: 660, facing: 'left' },
      steps: [{ at: 1.2, effects: [{ type: 'set_flag', flag: 'schooner_1', value: 'true' }] }, { at: 2.6, effects: [{ type: 'set_flag', flag: 'schooner_2', value: 'true' }] }, { at: 4, effects: [{ type: 'set_flag', flag: 'schooner_3', value: 'true' }] }],
      lead: 0.2, seconds: 5.4, poster: 4.6 } },
  { key: 'camera_zoom', family: 'world', keys: ['camera_zoom'], title: 'The camera leans in',
    what: 'camera_zoom pushes the picture in on a point: Gus flicks the sun off his mirror at the pines while the camera looks away, and the camera leans in on the treeline for the answering flash.',
    doc: 'effect-types', snip: [BM, 'yard', null, (s) => effect(inter(s, 'treeline', 'use_item', 8, 'steel_mirror'), 'camera_zoom')],
    film: { adventure: BM, view: 'yard', pixel: true, settle: 1, setup: [...['bribed', 'order_sent', 'reply_read'].map((flag) => ({ type: 'set_flag', flag, value: 'true' })), { type: 'add_item', item: 'steel_mirror' }], quiet: true, click: ['treeline', 'use_item', 'steel_mirror'], lead: 0.4, seconds: 6, poster: 4 } },
  { key: 'drift', family: 'world', keys: ['camera_drift', 'enter_fade', 'enter_camera'], title: 'A room that breathes',
    what: 'camera_drift zooms the whole picture slowly in and back; enter_fade brings the room up out of black the first time.',
    doc: 'views', snip: [BM, 'marsh', null, (s) => ({ camera_drift: view(s, 'marsh').camera_drift, enter_fade: view(s, 'marsh').enter_fade })],
    film: { adventure: BM, view: 'marsh', pixel: true, settle: 0.4, lead: 0, seconds: 6, poster: 4.5, speed: 3 } },
  { key: 'closeup_view', family: 'world', keys: ['back_label', 'show_closeup'], title: 'Lean in for a closer look',
    what: 'A close-up is a view of its own with a back_label: the toy chest fills the screen, and the label takes you back to the attic.',
    doc: 'views', snip: [TL, 'chest_closeup', null, (s) => ({ id: 'chest_closeup', back_label: view(s, 'chest_closeup').back_label, background_file: view(s, 'chest_closeup').background_file })],
    film: { adventure: TL, view: 'chest_closeup', still: true, hud: true, lead: 0, seconds: 1, poster: 0.5 } },

  // ── Characters
  { key: 'pet', family: 'people', keys: ['play_pose'], title: 'A pose for one moment',
    what: 'play_pose stands a pose in for the hero: she kneels by the cushion and scratches Biscuit\'s ear, then stands up again.',
    doc: 'notable-effects', snip: [TL, 'attic', null, (s) => effect(obj(s, 'biscuit_cat'), 'play_pose')],
    film: { adventure: TL, view: 'attic', at: { x: 700, y: 640, facing: 'right' }, crop: [460, 220, 500], click: ['biscuit_cat', 'hand'], lead: 0.4, seconds: 8, poster: 4 } },
  { key: 'start_hiding', family: 'people', keys: ['start_hiding', 'stop_hiding', 'is_hiding', 'not_hiding'], title: 'Lying low',
    what: 'start_hiding plays him getting into the bunk; the game answers differently while he is hidden.',
    doc: 'getting-into-and-out-of-a-hiding-pose', snip: [BM, 'cell', null, (s) => effect(obj(s, 'bunk'), 'start_hiding')],
    film: { adventure: BM, view: 'cell', pixel: true, settle: 14, crop: [0, 180, 640], click: ['bunk', 'hand'], steps: [{ at: 2.6, choose: 0 }], lead: 0.4, seconds: 8, poster: 5 } },
  { key: 'message', family: 'people', keys: ['message', 'voice', 'spoken', 'lip_sync', 'talk'], title: 'Voiced, with moving lips',
    what: 'message plays the line\'s recording; while it plays a talk_overlay draws her mouth over her idle frames, so only her mouth moves with the words.',
    doc: 'character-sprite', snip: [TL, null, 'character', (s) => ({ lip_sync: s.character.lip_sync, sprite_sets: { idle: { file: s.character.sprite_sets.idle.file, talk_overlay: s.character.sprite_sets.idle.talk_overlay } } })],
    film: { adventure: TL, view: 'attic', crop: [305, 282, 360], click: ['round_door', 'look'], lead: 0.4, seconds: 6, poster: 4 } },
  { key: 'wearable', family: 'people', keys: ['wearable', 'auto_equip', 'equip_item', 'unequip_item'], title: 'Something she carries',
    what: 'An item with a wearable is drawn on the hero while she has it: the torch rides her hand on every frame of her walk, front, side and back, with walk and idle sets of its own.',
    doc: 'character-sprite', snip: [FW, null, 'wearable', (s) => item(s, 'torch').wearable],
    film: { adventure: FW, view: 'cave', pixel: true, full: true, width: 640, at: { x: 640, y: 640, facing: 'left' }, setup: [{ type: 'add_item', item: 'torch' }], quiet: true,
      click: ['passage', 'look'], lead: 0.3, seconds: 5, poster: 2 } },
  { key: 'portraits', family: 'people', keys: ['speakers', 'portrait', 'speaker'], title: 'Who is speaking',
    what: 'setting.speakers gives each speaker a portrait once; every line with that speaker shows it beside the words.',
    doc: 'portraits', snip: [BM, null, 'speakers', (s) => ({ Dunleavy: s.setting.speakers.Dunleavy, Kroll: s.setting.speakers.Kroll })],
    film: { adventure: BM, view: 'cell', pixel: true, settle: 9, still: true, click: ['shoes_face', 'talk'], lead: 0.2, seconds: 5.6, poster: 5.2 } },
  { key: 'look_range', family: 'people', keys: ['look_range', 'talk_range', 'walk_to'], demo: 'range', data: (s) => { const o = s.objects.find((x) => x.talk_range && x.look_range); return { name: o.name, look: o.look_range, talk: o.talk_range }; }, title: 'Walk up before you look',
    what: 'look_range and talk_range: a small detail clicked from across the room walks him into range first, so he never reads a label from the far wall.',
    doc: 'walkable-areas-click-to-walk', snip: [BM, 'chow_hall', null, (s) => { const o = s.objects.find((x) => x.talk_range && x.look_range) ?? s.objects.find((x) => x.talk_range); return { id: o.id, look_range: o.look_range, talk_range: o.talk_range }; }] },

  // ── Words and story
  { key: 'show_dialogue', family: 'story', keys: ['show_dialogue', 'portrait', 'speakers'], title: 'A conversation with choices',
    what: 'show_dialogue opens the choices; each answer can set flags, and a choice can show only when its condition holds.',
    doc: 'effect-types', snip: [BM, 'cell', null, (s) => effect(obj(s, 'shoes_face'), 'show_dialogue')],
    film: { adventure: BM, view: 'cell', pixel: true, settle: 9, click: ['shoes_face', 'talk'], lead: 0.4, seconds: 6, poster: 5 } },
  { key: 'sequence', family: 'story', keys: ['sequence', 'after_voice', 'delay_then'], demo: 'sequence', data: (s) => ({ beats: effect(item(s, 'grandpas_drawing'), 'sequence').beats.map((b) => ({ wait: b.wait ?? 0, after_voice: !!b.after_voice, line: effect(b, 'message')?.text, closeup: !!effect(b, 'show_closeup') })) }), title: 'A moment, beat by beat',
    what: 'sequence stages a moment in beats: each waits for the last line\'s voice (after_voice) or a set time, so re-recording a line re-times nothing.',
    doc: 'notable-effects', snip: [TL, 'attic', null, (s) => effect(s.items.find((i) => i.id === 'grandpas_drawing'), 'sequence')] },
  { key: 'styles', family: 'story', keys: ['style', 'radio', 'comms', 'telepathic'], title: 'A voice over the air',
    what: 'message style sets how a line looks: radio for Teo\'s voice down the hose telephone, comms for the hero\'s own, telepathic for a creature in your head.',
    doc: 'effect-types', snip: [MG, null, null, (s) => effect(s.objects, 'message', (o) => o.style === 'radio')],
    film: { adventure: MG, view: 'bow', pixel: true, full: true, still: true, settle: 4, steps: [{ at: 0.1, effects: [{ __from: 'styles' }] }], lead: 0, seconds: 2.2, poster: 2 } },
  { key: 'cutscene', family: 'story', keys: ['play_cutscene', 'cutscenes'], title: 'A cinematic between rooms',
    what: 'play_cutscene plays a named setting.cutscenes cinematic: the lamp lit, the view cuts out to sea, and the schooner turns away from the ledge, then back to play.',
    doc: 'cutscenes-and-a-playable-prologue', snip: [HM, null, 'lamp_lit', (s) => s.setting.cutscenes.lamp_lit[0]],
    film: { adventure: HM, view: 'lamp_room', pixel: true, full: true, steps: [{ at: 0.1, effects: [{ type: 'play_cutscene', cutscene: 'lamp_lit' }] }], lead: 0, seconds: 6, poster: 3.5 } },
  { key: 'prologue', family: 'story', keys: ['prologue', 'enter_camera', 'wake'], title: 'A prologue you play',
    what: 'setting.prologue makes the opening playable: the player moves before the story proper starts, and a play_cutscene with wake: true ends it and wakes the hero in the first room.',
    demo: 'fx', data: { verb: 'hand', obj: 'The hatch, in the prologue', type: 'play_cutscene', args: 'cutscene: taken, wake: true', line: 'The hatch opens onto stars.' },
    example: { setting: { prologue: { view: 'deck' } }, hatch: { verb: 'hand', then: [{ type: 'play_cutscene', cutscene: 'taken', wake: true }] } },
    doc: 'a-playable-prologue' },
  { key: 'fallbacks', family: 'story', keys: ['fallbacks', 'fallback', 'random_message'], demo: 'fallbacks', data: (s) => { const f = s.setting.fallbacks; const name = (id) => obj(s, id).name.toLowerCase(); const pick = [['hand', 'stove'], ['talk', 'book'], ['use_item', 'dish', item(s, 'wick_scissors').name], ['look', 'lamp']]; return { lines: pick.map(([v, o, it]) => ({ verb: v, line: (f[v][0].text ?? f[v][0]).replaceAll('{object}', name(o)).replaceAll('{item}', (it || '').toLowerCase()) })) }; }, title: 'Every click gets an answer',
    what: 'fallbacks are the catch-all lines in the hero\'s own voice, for anything a builder didn\'t answer: an object, an item, a room or the whole game.',
    doc: 'setting--views', snip: [HM, null, 'fallbacks', (s) => s.setting.fallbacks] },
  { key: 'journal', family: 'story', keys: ['journal'], title: 'A journal of what mattered',
    what: 'A message with journal: true is kept: press J and the game\'s important lines are there to read again.',
    doc: 'journal', snip: [MG, null, null, (s) => effect(s.objects, 'message', (o) => o.journal)],
    film: { adventure: MG, view: 'bow', pixel: true, full: true, hud: true, still: true, quiet: true, settle: 4,
      setup: (s) => {   // the lines a player has pinned by the third keepsake: Odile's ask first, then the count, each once
        const all = []; deep(s, (o) => { if (o.type === 'message' && o.journal && !all.some((m) => m.text === o.text)) all.push(o); return false; });
        return [...all.filter((m) => /asks/.test(m.text)), ...all.filter((m) => !/asks/.test(m.text)).slice(0, 3)].map(({ voice, ...m }) => m);
      },
      steps: [{ at: 0.2, key: 'j' }], lead: 0, seconds: 1.4, poster: 1.2 } },
  { key: 'game_over', family: 'story', keys: ['game_over', 'add_score', 'win_conditions', 'epilogue'], title: 'Walking out to the win',
    what: 'traverse walks her out through the door, then game_over shows the win card with its epilogue.',
    doc: 'win--lose-conditions', snip: [TL, 'attic', null, (s) => effect(s, 'game_over', (o) => o.result === 'win')],
    film: { adventure: TL, view: 'attic', setup: [{ type: 'set_state', object: 'round_door', state: 'unlocked' }, { type: 'show_object', object: 'door_open' }],
      click: ['round_door', 'hand'], lead: 0.4, seconds: 9, poster: 8 } },
  { key: 'branches', family: 'story', keys: ['conditional_effect', 'flag_is', 'flag_not', 'set_flag', 'all_of', 'any_of'], demo: 'branch', data: (s) => { const c = view(s, 'yard').on_enter[0]; return { flags: c.when.map((w) => `${w.type === 'flag_not' ? 'not ' : ''}${w.flag}`), yes: effect(c.then, 'message').text, no: effect(c.else, 'message').text }; }, title: 'The game remembers',
    what: 'set_flag remembers a fact; conditions read it, and conditional_effect does one thing or the other: the same door answers differently tonight.',
    doc: 'notable-effects', snip: [BM, 'yard', null, (s) => view(s, 'yard').on_enter[0]] },

  // ── Puzzles
  { key: 'open_widget', family: 'puzzles', keys: ['open_widget', 'widget_solved', 'puzzle_widgets'], title: 'A colour lock',
    what: 'open_widget opens a keypad over the room: Grandpa\'s round door wants four colours in order.',
    doc: 'overlay-widgets-implemented-keypad', snip: [TL, null, 'puzzle_widgets', (s) => s.puzzle_widgets[0]],
    film: { adventure: TL, view: 'attic', full: true, click: ['round_door', 'hand'], lead: 0.4, seconds: 5, poster: 4.2 } },
  { key: 'rhythm', family: 'puzzles', keys: ['rhythm'], title: 'Answer in time',
    what: 'A rhythm widget plays a phrase of long and short beats; the player answers it in time with the mouse or Space. Use it only where it can\'t fail a player: our games solve puzzles by noticing and remembering, never by reflexes.',
    // a diagram with a short example (owner, Dec 22 2026: no timing puzzles in our games)
    demo: 'fx', data: { verb: 'hand', obj: 'The old door', type: 'open_widget', args: 'widget: knock (rhythm, phrases LSL LSSL)', line: 'Knock it the way the note says.' },
    example: { id: 'knock', widget_type: 'rhythm', config: { prompt: 'Knock it the way the note says.', phrases: ['LSL', 'LSSL'] } },
    doc: 'rhythm-widget' },
  { key: 'combinations', family: 'puzzles', keys: ['combinations', 'consumes'], demo: 'combine', data: (s) => ({ line: s.combinations[0].message }), icons: [TL, ['magnet', 'yoyo', 'magnet_on_string']], title: 'Two things make a third',
    what: 'A combination joins two items into a new one, with its own line and voice; consumes takes the two away.',
    doc: 'combinations', snip: [TL, null, null, (s) => s.combinations[0]] },
  { key: 'items', family: 'puzzles', keys: ['add_item', 'remove_item', 'has_item', 'not_has_item', 'item_count', 'transform_item', 'use_item'], demo: 'items', data: (s) => ({ line: firstLine(inter(s, 'stove', 'use_item', 0, 'wet_matches')), target: obj(s, 'stove').name }), icons: [HM, ['wet_matches', 'dry_matches', 'oil_can_full', 'kipper']], title: 'Pick it up, use it on something',
    what: 'add_item puts a thing in the inventory; selecting it and clicking the world runs use_item with that item\'s id, and has_item gates what follows.',
    doc: 'items', snip: [HM, 'room', null, (s) => inter(s, 'stove', 'use_item', 0, 'wet_matches')] },
  { key: 'show_closeup', family: 'puzzles', keys: ['show_closeup', 'examine'], title: 'A clue in close-up',
    what: 'show_closeup frames a detail picture over the room: examine Grandpa\'s drawing and the balloons hold the lock\'s colours.',
    doc: 'effect-types', snip: [TL, null, null, (s) => item(s, 'grandpas_drawing').examine[0]],
    film: { adventure: TL, view: 'attic', full: true, still: true, setup: [{ type: 'add_item', item: 'grandpas_drawing' }], steps: [{ at: 0.1, examine: 'grandpas_drawing' }], lead: 0, seconds: 1.6, poster: 1.4 } },
  { key: 'score', family: 'puzzles', keys: ['add_score', 'max_score', 'bonus', 'max_bonus'], demo: 'score', data: (s) => ({ max: s.setting.max_score, bonus: s.setting.max_bonus, score_format: s.setting.score_format ?? 'Score: {score} of {max}', bonus_format: s.setting.bonus_format }), title: 'Points and secret bonuses',
    what: 'add_score awards points once each; bonus points sit outside max_score, and the end card counts them on a line of their own.',
    doc: 'setting--views', snip: [MG, null, null, (s) => ({ max_score: s.setting.max_score, max_bonus: s.setting.max_bonus, bonus_format: s.setting.bonus_format })] },
  { key: 'states', family: 'puzzles', keys: ['set_state', 'object_state', 'initial_state'], demo: 'states', data: (s) => ({ states: ['locked', 'unlocked', 'open'].filter((x) => JSON.stringify(s).includes(`"state":"${x}"`) || x === obj(s, 'round_door').initial_state) }), title: 'Things that change',
    what: 'set_state moves an object from state to state (locked, unlocked, open), and object_state lets every later click answer for the state it is in.',
    doc: 'object-states', snip: [TL, 'attic', null, (s) => ({ id: 'round_door', initial_state: obj(s, 'round_door').initial_state, interactions: obj(s, 'round_door').interactions.slice(0, 2).map((i) => ({ verb: i.verb, when: i.when })) })] },

  // ── Danger and time
  { key: 'death', family: 'danger', keys: ['game_over', 'allow_undo', 'sprite_set'], title: 'A death, then Undo',
    what: 'The first try only warns; the second plays her slip and her fall over the falls (her own sprite sets), then game_over shows the card with Undo.',
    doc: 'win--lose-conditions', snip: [FW, 'falls', null, (s) => effect(inter(s, 'waterfall', 'hand', 1), 'game_over')],
    film: { adventure: FW, view: 'falls', pixel: true, full: true, hud: true, setup: [{ type: 'set_flag', flag: 'lip_warned', value: 'true' }], click: ['waterfall', 'hand'], lead: 0.2, seconds: 9, speed: 1.4, poster: 4.8 } },
  { key: 'patrols', family: 'danger', keys: ['patrols', 'patrol_near', 'patrol_active', 'warn_seconds'], title: 'A patrol, with a warning',
    what: 'A patrol sweeps on the game clock; warn_seconds before it comes the warning plays, and patrol_near lets a hiding place or a hint answer it.',
    doc: 'patrols-and-the-game-clock', snip: [MG, 'stern', null, (s) => { const p = s.patrols[0]; return { id: p.id, when: p.when, first_after: p.first_after, period: p.period, warn_seconds: p.warn_seconds, warn_message: p.warn_message, stops: p.stops.slice(0, 1) }; }],
    film: { adventure: MG, view: 'stern', pixel: true, full: true, patrols: true, settle: 2, setup: [{ type: 'advance_phase', phase: 'afternoon' }, { type: 'set_view', view: 'stern' }], skip: 22, lead: 0, seconds: 12, speed: 1.6, poster: 6.2 } },
  { key: 'clock', family: 'danger', keys: ['clock', 'time_after', 'time_before', 'status_line'], demo: 'clock', data: (s) => ({ chips: ['Morning · Yard day', 'Evening · Chow: knock, {flag:chow_left} left', 'Night · Tomorrow: showers'].filter((t) => s.setting.status_line.some((x) => x.text.includes(t))).map((t) => `Day 3 · ${t.replace('{flag:chow_left}', '2')}`) }), title: 'A clock and a day loop',
    what: 'The game clock runs while you play; time_after and time_before read it, and a status_line chip tells the player where they are in the day.',
    doc: 'patrols-and-the-game-clock', snip: [BM, null, 'status_line', (s) => ['Morning · Yard day', 'Evening · Chow: knock', 'Night · Tomorrow: showers'].map((c) => s.setting.status_line.find((x) => x.text.includes(c)))] },
  { key: 'meters', family: 'danger', keys: ['meters', 'meter_add', 'meter_set', 'meter_transfer', 'meter_below', 'meter_above'], demo: 'meter', data: (s) => { const m = s.meters[0]; return { label: m.label, max: m.max, color: m.color, warnings: m.warnings.map((w) => ({ at: w.at, line: w.message })) }; }, title: 'Something running out',
    what: 'A meter drains as you act (breath, light, warmth); warnings speak at set levels, a refill puts it back, and on_empty is the death.',
    doc: 'meters', snip: [FW, null, null, (s) => s.meters[0]] },
  { key: 'cycles', family: 'danger', keys: ['cycles', 'cycle_is', 'sync_cycle', 'frame_when'], demo: 'cycle', data: (s) => ({ phases: s.cycles[0].phases.map((p) => ({ id: p.id, seconds: p.seconds })) }), title: 'A rhythm the room keeps',
    what: 'A cycle loops through timed phases: the yard camera looks away, then watches; cycle_is lets a move be safe only while it looks away, and sprites follow the beat.',
    doc: 'cycles', snip: [BM, null, null, (s) => s.cycles[0]] },
  { key: 'pursuers', family: 'danger', keys: ['pursuers', 'pursuer_near', 'pursuer_divert', 'pursuer_reset', 'sense'], demo: 'pursuer', data: { name: 'The thing in the walls', start: 4, hum: 'A hum in the walls, closer.' }, title: 'Something hunting behind the walls',
    what: 'A pursuer moves room to room through its zone, closer every turn; sense tells the player how near and which way, and a lure diverts it.',
    example: { id: 'walls', name: 'The thing in the walls', zone: ['duct_a', 'duct_b', 'duct_c', 'duct_d'], strike_views: ['duct_d'], start_distance: 4, reset_distance: 3, strike_seconds: 4, hum_message: 'A hum in the walls, closer.', on_strike: [{ type: 'game_over', result: 'lose', title: 'Found', reason: 'It found you.' }] },
    doc: 'pursuers-behind-walls' },
  { key: 'checkpoints', family: 'danger', keys: ['set_checkpoint', 'clear_checkpoint', 'checkpoint_is'], demo: 'checkpoint', data: (s) => ({ text: effect(s, 'set_checkpoint').text }), title: 'Start again from here',
    what: 'set_checkpoint marks a place to restart from: drown deep in the wreck and Restart from… puts you back in the stair hall, not on the launch.',
    doc: 'checkpoints', snip: [MG, null, null, (s) => effect(s, 'set_checkpoint')] },
  { key: 'cues', family: 'danger', keys: ['visual_cue', 'shake', 'red_pulse', 'flash', 'fade_to_black'], demo: 'cues', poster: 'death', title: 'Shake, flash, fade',
    what: 'visual_cue shakes the picture, pulses it red, flashes, flickers, dims, or fades to black and back while time passes.',
    doc: 'effect-types', snip: [BM, 'cell', null, (s) => effect(s, 'visual_cue', (o) => o.cue === 'fade_to_black')] },

  // ── Light, sound and pictures
  { key: 'particles', family: 'look', keys: ['particles', 'ambient_lighting'], title: 'Dust in the lamplight',
    what: 'view.particles drifts motes and twinkles over the painting, and ambient_lighting breathes the lamps.',
    doc: 'particles', snip: [TL, 'attic', 'particles', (s) => view(s, 'attic').particles],
    film: { adventure: TL, view: 'attic', lead: 0.2, seconds: 5, poster: 2 } },
  { key: 'lighting', family: 'look', keys: ['lighting_variants', 'flash'], title: 'The light comes on',
    what: 'He strikes a match at the lamp; lighting_variants swap the lamp room\'s lights when lamp_lit is set, a flash cue fires, and the schooner turns away.',
    doc: 'views', snip: [HM, 'lamp_room', 'lighting_variants', (s) => view(s, 'lamp_room').lighting_variants],
    film: { adventure: HM, view: 'lamp_room', pixel: true, quiet: true,
      setup: [...['wick_trimmed', 'wick_fitted', 'lamp_filled', 'schooner_1'].map((flag) => ({ type: 'set_flag', flag, value: 'true' })), { type: 'add_item', item: 'dry_matches' }],
      click: ['lamp', 'use_item', 'dry_matches'], lead: 0.4, seconds: 5, poster: 3.4 } },
  { key: 'glow', family: 'look', keys: ['glow', 'set_animation'], title: 'A glow that breathes',
    what: 'sprite.glow lights an object from inside, pulsing: the great lamp\'s flame and lens, drawn as stepped rings on the game\'s pixel grid.',
    doc: 'object-sprites', snip: [HM, null, 'glow', (s) => obj(s, 'lamp_fire').sprite.glow],
    film: { adventure: HM, view: 'lamp_room', pixel: true, quiet: true, setup: ['wick_trimmed', 'wick_fitted', 'lamp_filled', 'flame_lit', 'lamp_lit'].map((flag) => ({ type: 'set_flag', flag, value: 'true' })),
      crop: [330, 220, 320], lead: 0.2, seconds: 4, poster: 1.5 } },
  { key: 'idle', family: 'look', keys: ['sprite', 'sequence', 'frame_sounds', 'loop'], title: 'A room that is alive',
    what: 'Object sprites loop their own frames: an agouti nosing the fallen fruit, a butterfly on the flowers, each placed in the room\'s JSON.',
    doc: 'object-sprites', snip: [FW, 'chicle', 'sprite', (s) => obj(s, 'chicle_agouti').sprite],
    film: { adventure: FW, view: 'chicle', pixel: true, crop: [240, 170, 560], lead: 0.2, seconds: 7.5, poster: 4 } },
  { key: 'cctv', family: 'look', keys: ['cctv', 'screen_feed', 'patrol_near'], title: 'Live camera feeds',
    what: 'view.cctv shows other rooms live, one camera at a time (object.screen_feed puts one inside a painted monitor): flick through the feeds and learn the guard\'s round.',
    demo: 'fx', data: { verb: 'look', obj: 'The guard post\'s monitors', type: 'set_view', args: 'view: monitors (cctv: 3 feeds)', line: 'Three cameras. The guard is on the second.' },
    example: { id: 'monitors', name: 'Monitors', back_label: 'Back to the guard post', cctv: { cameras: [{ view: 'gate', label: '1' }, { view: 'tier', label: '2' }, { view: 'yard', label: '3' }] } },
    doc: 'security-feeds-viewcctv' },
  { key: 'pixel_art', family: 'look', keys: ['pixel_art'], title: 'Real pixel art',
    what: 'setting.pixel_art draws the game on its own pixel grid (480x270 here), scaled by whole pixels, never blurred.',
    doc: 'pixel-art', snip: [BM, null, 'pixel_art', (s) => s.setting.pixel_art],
    film: { adventure: BM, view: 'chow_hall', pixel: true, settle: 9, still: true, crop: [20, 300, 300], lead: 0, seconds: 1, poster: 0.5, nearest: true } },
  { key: 'grain', family: 'look', keys: ['sprite_grain', 'sprite_filter', 'filter'], title: 'Sprites lit like the room',
    what: 'sprite_filter tints every sprite to the room\'s light, and sprite_grain lays the painting\'s paper grain over flat sprite art.',
    doc: 'setting--views', snip: [TL, null, null, (s) => ({ sprite_grain: s.setting.sprite_grain, filter: obj(s, s.objects.find((o) => o.sprite?.filter).id).sprite.filter })],
    film: { adventure: TL, view: 'attic', still: true, crop: [500, 330, 340], lead: 0, seconds: 1, poster: 0.5 } },
  { key: 'music', family: 'look', keys: ['music', 'music_variants', 'ambient_audio', 'sounds', 'play_sound'], demo: 'music', data: (s) => ({ flag: s.setting.music_variants[0].when[0].flag, music: s.setting.music_variants[0].music.split('/').pop(), base: view(s, 'lamp_room').music?.split('/').pop() ?? s.setting.music?.split('/').pop() }), title: 'Music that follows the story',
    what: 'Each room has its music and ambient bed; music_variants switch to another piece while a condition holds: the keeper\'s song turns to its fiddle\'s climb once the lamp is lit.',
    doc: 'setting--views', snip: [HM, null, 'music_variants', (s) => s.setting.music_variants] },

  // ── Help and play
  { key: 'hints', family: 'help', keys: ['hints', 'view.hints', 'nudge'], demo: 'hints', data: (s) => ({ hints: view(s, 'attic').hints.slice(0, 4).map((h) => ({ text: h.text, nudge: h.nudge ?? null, when: (h.when ?? []).length })) }), title: 'Hints that sharpen',
    what: 'Each room\'s hints are a ladder: the last one whose conditions hold is shown, a nudge first and the answer only if asked again.',
    doc: 'view-hints', snip: [TL, 'attic', 'hints', (s) => view(s, 'attic').hints.slice(1, 3)] },
  { key: 'first_match', family: 'help', keys: ['interactions', 'when'], demo: 'match', title: 'First match wins, last hint wins',
    // the lamp's answers to the matches: three "not yet" lines, then the one that lights it
    data: (s) => ({ obj: obj(s, 'lamp').name, item: item(s, 'dry_matches').name, rows: obj(s, 'lamp').interactions.filter((i) => i.item === 'dry_matches').map((i) => ({ when: (i.when ?? []).map((w) => `${w.type} ${w.item ?? w.flag ?? ''}`.trim()), line: effect(i.then, 'message')?.text ?? (effect(i.then, 'set_flag', (e) => e.flag === 'lamp_lit') ? 'He strikes the match, and the lamp is lit.' : '…') })) }),
    what: 'Interactions are read top down and the first whose conditions hold runs; hints are the opposite: the last that holds is shown.',
    doc: 'interaction-resolution', snip: [HM, 'lamp_room', null, (s) => { const m = obj(s, 'lamp').interactions.filter((i) => i.item === 'dry_matches').map((i) => ({ verb: i.verb, item: i.item, when: i.when, then: i.then.length > 1 || i.then[0]?.type !== 'message' ? '…' : i.then })); return [m[0], { __raw: `… ${m.length - 2} more, each with its own when` }, m.at(-1)]; }] },
  { key: 'verbs', family: 'help', keys: ['verb_nudge', 'simple_verbs', 'tutorial'], demo: 'verbs', title: 'Four verbs, one right-click',
    what: 'Right-click cycles Look, Move, Hand and Talk, each with its own cursor; verb_nudge shows the badge, simple_verbs makes one smart click for a gentler game.',
    doc: 'interaction-verbs', snip: [TL, null, null, (s) => ({ verb_nudge: s.setting.verb_nudge, simple_verbs: s.setting.simple_verbs })] },
  { key: 'passwords', family: 'help', keys: ['passwords', 'reveal_when'], title: 'Codes for a milestone',
    what: 'setting.passwords: reach a milestone and the game shows a code; type it on the card next time to start right there.',
    doc: 'passwords-settingpasswords', snip: [BM, null, null, (s) => s.setting.passwords[0]],
    film: { adventure: BM, view: 'cell', pixel: true, full: true, hud: true, settle: 9, still: true, steps: [{ at: 0.1, press: '[data-hud-menu]' }, { at: 0.4, pressText: 'Enter a code' }], lead: 0, seconds: 1.2, poster: 1 } },
  { key: 'saves', family: 'help', keys: ['saves'], title: 'Save and restore',
    what: 'setting.saves (on by default): five slots and an autosave on every room change, Restore on a death card, Continue on the adventure\'s card.',
    doc: 'saved-games-settingsaves', snip: [HM, null, null, null, '"setting": {\n  "saves": true\n}\n\nOn by default: every adventure saves,\nwith nothing to write. false turns it off.'],
    film: { adventure: HM, view: 'room', pixel: true, full: true, hud: true, still: true, steps: [{ at: 0.1, press: '[data-hud-menu]' }, { at: 0.4, press: '[data-save-open]' }], lead: 0, seconds: 1.2, poster: 1 } },
  { key: 'coop', family: 'help', keys: ['coop'], demo: 'coop', poster: 'exits', title: 'Play together',
    what: 'Up to four players share one game: the host\'s engine decides, every screen follows, and each player\'s cursor shows its verb and what a click would do.',
    doc: null, snip: [HM, null, null, null, 'Nothing to write: every adventure can be\nplayed together. Invite friends from the\nPlay page; the host picks the adventure\nand Begin starts it on every screen.'] },
];

// ---- the toolbox's tiles: every working effect, every working condition, every puzzle pattern ---------------------
// The lists are BuildMatrix.tsx's own (EFFECTS, CONDITIONS, PLANNED, PATTERNS: the ones the header counts and
// tools/check-docs.mjs keeps in step with the schema), so --check fails the moment one has no tile. A tile either
// takes over a feature above (`from`: its clip, still or diagram, its JSON and its words; the feature then leaves
// More), or shows a real use found in the games (`at`: [adventure, object, verb, item] or found by itself, read from
// that adventure.json now) drawn as a diagram (with `look`, a filmed moment that shows that very use on the tile, the
// diagram kept for the modal's "How it works"), or, for the few no game uses yet, a short `example` marked as one.
const MATRIX = fs.readFileSync(path.join(ROOT, 'client/src/components/BuildMatrix.tsx'), 'utf8');
const unq = (q, s) => s.replace(new RegExp(`\\\\${q}`, 'g'), q);
/** One of BuildMatrix's [name, meaning] lists (the same lines check-docs.mjs reads). */
function matrixList(name) {
  const at = MATRIX.indexOf(`const ${name}`);
  const body = MATRIX.slice(at, MATRIX.indexOf('\n];', at));
  return [...body.matchAll(/\[\s*'([a-z_]+)'\s*,\s*(['"])((?:\\.|(?!\2).)*)\2\s*\]/g)].map((m) => [m[1], unq(m[2], m[3])]);
}
const PLANNED = [...(MATRIX.match(/const PLANNED = new Set\(\[([^\]]*)\]/)?.[1] ?? '').matchAll(/'([a-z_]+)'/g)].map((m) => m[1]);
const M_EFFECTS = matrixList('EFFECTS').filter(([t]) => !PLANNED.includes(t));
const M_CONDITIONS = matrixList('CONDITIONS').filter(([t]) => !PLANNED.includes(t));
const M_PATTERNS = (() => {
  const at = MATRIX.indexOf('const PATTERNS');
  const body = MATRIX.slice(at, MATRIX.indexOf('\n];', at));
  return [...body.matchAll(/\[\s*(\d+)\s*,\s*'((?:\\.|[^'])*)'\s*,\s*(['"])((?:\\.|(?!\3).)*)\3\s*\]/g)].map((m) => [Number(m[1]), unq("'", m[2]), unq(m[3], m[4])]);
})();

const MANIFEST = JSON.parse(fs.readFileSync(path.join(ROOT, 'adventures/manifest.json'), 'utf8'));
// where a use is looked for first: the small games read best in a tile
// Only the adventures on the Play page are read or filmed (owner, Dec 27 2026: five shipped adventures; The Harvest,
// As Big as It Looks and the Millpond are abandoned; Wren is its author's to publish): --check fails any tile from a game
// not in adventures/manifest.json, with no exemption
const SEARCH = [TL, HM, FW, MG, BM].filter((x) => MANIFEST.includes(x));
const NOT_PLAY = new Set(['dev_skip', 'passwords', 'metadata', 'lint']);   // tester shortcuts aren't a use

/** depth-first, file order, skipping tester shortcuts: the first value `pred` accepts, with its parent array/object */
function findIn(root, pred) {
  let hit;
  // parent: what holds it (an array or an object); owner: the nearest object above it (an event holding a `when`)
  const walk = (o, parent, owner) => {
    if (hit || !o || typeof o !== 'object') return;
    if (!Array.isArray(o) && pred(o)) { hit = { node: o, parent, owner }; return; }
    const next = Array.isArray(o) || o.type === 'all_of' || o.type === 'any_of' ? owner : o;
    for (const [k, v] of Array.isArray(o) ? o.map((x, i) => [i, x]) : Object.entries(o)) if (!NOT_PLAY.has(k)) walk(v, o, next);
  };
  walk(root, null, null);
  return hit;
}
const roomOfObject = (s, id) => s.views.find((v) => (v.objects ?? []).includes(id))?.id ?? null;
const firstLine = (x) => findIn(x, (o) => o.type === 'message' && typeof o.text === 'string')?.node.text;
/** An effect's own fields on one line (its type left out), for the diagram. */
const argsOf = (e) => Object.entries(e).filter(([k]) => !['type', 'then', 'else', 'effects', 'beats', 'steps', 'voice', 'chain'].includes(k))
  .map(([k, v]) => `${k}: ${typeof v === 'object' ? (Array.isArray(v) ? `[${v.length}]` : '{…}') : JSON.stringify(v)}`).join(', ');
const ARG_KEYS = ['flag', 'item', 'object', 'view', 'phase', 'widget', 'patrol', 'pursuer', 'meter', 'cycle', 'checkpoint', 'seconds', 'count', 'threshold'];
/** A condition on one line: `flag_is lamp_lit`, `object_state door = open`, `meter_below air < 20`. */
function condLabel(c) {
  const k = ARG_KEYS.find((x) => c[x] != null);
  let t = c.type + (k ? ` ${c[k]}` : '');
  if (c.state) t += ` = ${c.state}`;
  if (c.flag && c.value != null && c.value !== 'true') t += ` = ${c.value}`;
  for (const [f, op] of [['below', '<'], ['above', '>'], ['value', '']]) if (!c.flag && c[f] != null && typeof c[f] !== 'object') t += op ? ` ${op} ${c[f]}` : ` ${c[f]}`;
  return t;
}
/** `then` around one effect: the effects before and after it folded to a count. */
function around(list, e) {
  const i = list.indexOf(e);
  if (i < 0) return [e];
  const out = [];
  if (i > 0) out.push({ __raw: `… ${i} before` });
  out.push(e);
  if (i < list.length - 1) out.push({ __raw: `… ${list.length - 1 - i} more` });
  return out;
}
const containsType = (x, kind, type) => !!findIn(x, (o) => o.type === type);
const contains = (x, t) => x === t || (!!x && typeof x === 'object' && Object.values(x).some((v) => contains(v, t)));
/** `x` cut down around `t`: every list on the way to it folded to counts before and after, so the snippet shows it. */
function focus(x, t) {
  if (x === t || !x || typeof x !== 'object') return x;
  if (Array.isArray(x)) { const i = x.findIndex((e) => contains(e, t)); return i < 0 ? x : around(x, x[i]).map((e) => (e === x[i] ? focus(e, t) : e)); }
  return Object.fromEntries(Object.entries(x).map(([k, v]) => [k, contains(v, t) ? focus(v, t) : v]));
}

/** A real use of an effect or condition type in the games: the interaction it sits in (or the event, view, item…). */
function findUse(type, kind, at) {
  const order = at ? [at[0]] : SEARCH;
  // first an interaction a player clicks, in any game; then anywhere (an event, a view's entry, an item, a hint)
  for (const sid of order) {
    const s = adventure(sid);
    for (const o of s.objects) {
      if (at && at[1] && o.id !== at[1]) continue;
      for (const i of o.interactions ?? []) {
        if (at && at[2] && i.verb !== at[2]) continue;
        if (at && at[3] && i.item !== at[3]) continue;
        const hit = findIn(kind === 'effect' ? i.then : i.when, (x) => x.type === type);
        if (hit) return { sid, s, o, i, hit, view: roomOfObject(s, o.id) };
      }
    }
  }
  if (at && at[1]) return null;
  for (const sid of order) {
    const s = adventure(sid);
    const hit = findIn(s, (x) => x.type === type);
    if (hit) return { sid, s, hit };
  }
  return null;
}

/** The tile's JSON: the interaction cut down to the part that shows the type. */
function useSnippet(u, kind) {
  const t = u.hit.node;
  if (u.i) {
    const { verb, item, when, then } = u.i;
    const v = { verb };
    if (item) v.item = item;
    if (kind === 'condition') {
      v.when = focus(when, t);
      v.then = (then ?? []).length > 1 ? [then[0], { __raw: `… ${then.length - 1} more` }] : then;
    } else {
      if (when?.length) v.when = when.length > 2 ? [...when.slice(0, 2), { __raw: `… ${when.length - 2} more` }] : when;
      v.then = focus(then, t);
    }
    return { key: null, value: v };
  }
  // outside an interaction: the event, hint or conditional_effect that reads the condition, or the effect itself
  if (kind === 'condition' && u.hit.owner) {
    const o = Object.fromEntries(Object.entries(u.hit.owner).filter(([k]) => !['interactions', 'sprite', 'description', 'voice'].includes(k)));
    return { key: null, value: focus(o, t) };
  }
  return { key: null, value: t };
}

const EX = 'Example';
const EFFECT_TILES = {
  message: { from: 'message' }, random_message: {}, set_flag: { at: [HM, 'book', 'use_item', 'wick_scissors'], look: 'p_6' }, set_state: { from: 'states' },
  add_item: { from: 'items' }, remove_item: { at: [HM, 'lamp', 'use_item', 'oil_can_full'], look: 'p_22' }, transform_item: { at: [HM, 'stove', 'use_item', 'kipper'] }, equip_item: { at: [MG, 'basket_line', 'hand'] },
  show_object: { at: [MG, 'boiler_hatch', 'use_item', 'spanner'], look: 'p_5' }, hide_object: { at: [HM, 'twine', 'hand'] }, move_object: { from: 'move_object' }, set_animation: { at: [TL, 'toy_chest', 'use_item', 'little_key'], look: 'p_7' }, play_animation: {},
  set_view: { from: 'exits' }, show_closeup: { from: 'show_closeup' }, show_dialogue: { from: 'show_dialogue' },
  open_widget: { from: 'open_widget' }, game_over: { from: 'game_over' }, add_score: { from: 'score' },
  advance_phase: {}, conditional_effect: { from: 'branches' }, delay_then: { at: [HM, 'stove', 'use_item', 'wet_matches'], look: 'p_1' }, sequence: { from: 'sequence' },
  play_sound: {}, play_cutscene: { from: 'cutscene' }, camera_zoom: { from: 'camera_zoom' }, play_pose: { from: 'pet' },
  set_character: {}, traverse: { from: 'rope' },
  add_noise: { example: { verb: 'hand', then: [{ type: 'add_noise', amount: 30 }, { type: 'message', text: 'The crate scrapes across the floor. Too loud.' }] },
    data: { verb: 'hand', obj: 'Crate', line: 'The crate scrapes across the floor. Too loud.' } },
  set_noise: { example: { verb: 'hand', when: [{ type: 'noise_above', threshold: 29 }], then: [{ type: 'message', text: 'I squeeze into the empty drawer and lie still.' }, { type: 'set_noise', amount: 10 }] },
    data: { verb: 'hand', obj: 'Drawer', line: 'I squeeze into the empty drawer and lie still.' } },
  start_hiding: { from: 'start_hiding' }, stop_hiding: { at: [BM, 'vent_grille', 'use_item', 'wrapped_blade'], look: 'p_16' }, meter_add: { from: 'meters' }, meter_set: {},
  meter_transfer: { example: { verb: 'use_item', item: 'canteen', then: [{ type: 'meter_transfer', from: 'canteen', to: 'water', amount: 5 }, { type: 'message', text: 'I drink half the canteen.' }] },
    data: { verb: 'use_item', obj: 'Canteen', line: 'I drink half the canteen.' } },
  set_checkpoint: { from: 'checkpoints' },
  clear_checkpoint: { example: { verb: 'move', then: [{ type: 'clear_checkpoint' }, { type: 'set_view', view: 'daylight' }] },
    data: { verb: 'move', obj: 'Out into daylight', line: 'Out. No more restarting from the cellar.' } },
  pursuer_divert: { example: { verb: 'use_item', item: 'music_box', then: [{ type: 'pursuer_divert', pursuer: 'walls', distance: 4 }, { type: 'message', text: 'I wind it and push it down the duct. The hum follows the tune.' }] },
    data: { verb: 'use_item', obj: 'The duct', line: 'I wind it and push it down the duct. The hum follows the tune.' } },
  pursuer_reset: { example: { id: 'walls_lost', trigger: { type: 'flag_is', flag: 'door_sealed' }, effects: [{ type: 'pursuer_reset', pursuer: 'walls' }] },
    data: { verb: 'event', obj: 'The door sealed behind you', line: 'The hum fades back to where it started.' } },
  sense: { example: { verb: 'talk', then: [{ type: 'sense', radius: 2, kinds: [{ label: 'cold air', views: ['vent_exit'] }, { label: 'the hunter', patrol: 'drone' }], text: 'Nothing I can hear. Nothing I can smell.' }] },
    data: { verb: 'talk', obj: 'Listen', line: 'Cold air to the north, 2 screens away.' } },
  visual_cue: { from: 'cues' },
};
const CONDITION_TILES = {
  flag_is: { at: [HM, 'clockwork', 'look'], look: 'p_3' }, flag_not: { at: [HM, 'book', 'use_item', 'wick_scissors'], look: 'p_6' }, object_state: { at: [TL, 'toy_chest', 'use_item', 'little_key'], look: 'p_7' }, has_item: { at: [FW, 'crack', 'move'], look: 'p_12' }, not_has_item: {}, item_count: {}, view_is: {}, not_in_view: {},
  phase_is: {},
  widget_solved: { example: { verb: 'hand', when: [{ type: 'widget_solved', widget: 'cellar_lock' }], then: [{ type: 'message', text: 'The cellar door swings open on oiled hinges.' }] },
    data: { cond: 'widget_solved cellar_lock', yes: 'The cellar door swings open on oiled hinges.', no: 'The dials sit tight.' } }, object_visible: {}, object_hidden: {},
  noise_above: { example: { id: 'noise_listening', trigger: { type: 'noise_above', threshold: 49 }, one_shot: false, effects: [{ type: 'message', text: 'Footsteps stop overhead. Someone is listening.' }] },
    data: { cond: 'noise_above 49', yes: 'Footsteps stop overhead. Someone is listening.', no: 'Quiet enough: nothing stirs.' } },
  noise_below: { example: { verb: 'move', when: [{ type: 'noise_below', threshold: 20 }], then: [{ type: 'message', text: 'Quiet now. I slip past the door.' }] },
    data: { cond: 'noise_below 20', yes: 'Quiet now. I slip past the door.', no: 'Too much racket to risk the hallway.' } },
  is_hiding: {}, not_hiding: {}, patrol_near: { from: 'patrols' },
  patrol_active: { example: { verb: 'look', when: [{ type: 'patrol_active', patrol: 'drones' }], then: [{ type: 'message', text: 'Lights sweep the far corridor. The drones are out.' }] },
    data: { cond: 'patrol_active drones', yes: 'Lights sweep the far corridor. The drones are out.', no: 'The corridor is dark and still.' } },
  pursuer_near: { example: { verb: 'look', when: [{ type: 'pursuer_near', pursuer: 'walls', distance: 1 }], then: [{ type: 'message', text: 'The hum is right behind this grate.' }] },
    data: { cond: 'pursuer_near walls', yes: 'The hum is right behind this grate.', no: 'Nothing behind the grate. For now.' } }, meter_below: {}, cycle_is: { from: 'cycles' }, checkpoint_is: {},
  time_after: { from: 'clock' }, time_before: {},
};

// The 30 patterns: a real moment from the games where one shows it (`at` as above, or `snip` like a feature's),
// else the schema's own example. `shape` draws the diagram: rows of steps that run into `end` (`alt`: the rows are
// two ways to the same thing, lit in turn). `film` films that moment (as a feature's film, with its `adventure`):
// the tile shows it working in the game, and its diagram stays a switch away in the modal ("How it works"); `look`
// borrows a feature's clip instead. Pick the earliest moment that shows the whole pattern, never a late solution.
const P = (rows, end, alt) => ({ rows, end, alt: !!alt });
const PATTERN_TILES = {
  1: { at: [HM, 'stove', 'use_item', 'wet_matches'], shape: P([['wet matches on the stove']], 'dry matches'), what: 'An easy first win with nothing needed first: stand the wet matches on the hot stove and they steam dry.',
    film: { adventure: HM, view: 'room', pixel: true, full: true, width: 640, crop: [0, 90, 800], setup: [{ type: 'add_item', item: 'wet_matches' }], click: ['stove', 'use_item', 'wet_matches'], lead: 0.3, seconds: 7.5, speed: 2.6, poster: 7.2 } },
  2: { at: [TL, 'floor_crack', 'use_item', 'magnet_on_string'], shape: P([['magnet + yo-yo', 'fish the key', 'open the chest', 'the drawing']], 'the round door'), what: 'Each answer opens the next question: the magnet on its string fishes the key out of the crack, the key opens the chest, the chest holds the drawing.',
    film: { adventure: TL, view: 'attic', crop: [200, 230, 480], setup: [{ type: 'add_item', item: 'magnet_on_string' }], click: ['floor_crack', 'use_item', 'magnet_on_string'], lead: 0.3, seconds: 8, poster: 5 } },
  3: { at: [HM, 'clockwork', 'use_item', 'winding_crank'], shape: P([['oil, a wick, a match: the flame'], ['the crank: wind the clockwork']], 'the beam turns'), what: 'Two needs met in either order: the lamp lit and the lens\'s clockwork wound. Wound first, the clock waits for a flame; lit first, the light stands fixed until he winds it.',
    film: { adventure: HM, view: 'lamp_room', pixel: true, full: true, width: 640, at: { x: 580, y: 678, facing: 'left' }, setup: [{ type: 'add_item', item: 'winding_crank' }], click: ['clockwork', 'use_item', 'winding_crank'], lead: 0.3, seconds: 7, poster: 3 } },
  4: { at: [HM, 'weight_tube', 'look', null, 1], shape: P([['open the tube\'s little door'], ['look at the tube again']], 'the crank, out of reach'), what: 'Look again once you know more: with the weight tube\'s little door open, the same Look finds the lost crank down on the weight (a Look gated on a flag).',
    film: { adventure: HM, view: 'watch_room', pixel: true, full: true, width: 640, settle: 10, setup: [{ type: 'set_flag', flag: 'tube_open', value: 'true' }], click: ['weight_tube', 'look'], lead: 0.3, seconds: 7, poster: 5 } },
  5: { at: [MG, 'boiler_hatch', 'use_item', 'spanner', 1], shape: P([['the store key', 'a spanner', 'seized: grease first']], 'the boiler room'), what: 'The way through opens onto one more problem: the store key gives a spanner, the spanner slips, and the bolts want grease first.',
    film: { adventure: MG, view: 'engine', pixel: true, setup: [{ type: 'add_item', item: 'spanner' }, { type: 'add_item', item: 'lard' }], click: ['boiler_hatch', 'use_item', 'spanner'],
      steps: [{ at: 3.4, click: ['boiler_hatch', 'use_item', 'lard'] }, { at: 6.6, click: ['boiler_hatch', 'use_item', 'spanner'] }], lead: 0.3, seconds: 10, poster: 8.6 } },
  6: { at: [HM, 'book', 'use_item', 'wick_scissors'], shape: P([['the scissors on the book'], ['the scissors on the wick']], 'the key, and the lamp'), what: 'One thing, two very different uses: the wick scissors trim the great lamp up top, and they slit the pasted fold in the Board\'s book.',
    film: { adventure: HM, view: 'room', pixel: true, full: true, width: 640, at: { x: 600, y: 610, facing: 'right' }, setup: [{ type: 'add_item', item: 'wick_scissors' }], click: ['book', 'use_item', 'wick_scissors'], lead: 0.3, seconds: 6, poster: 4.5 } },
  7: { at: [TL, 'toy_chest', 'use_item', 'little_key'], shape: P([['a key down a crack', 'the chest it opens', 'the drawing inside']], 'the lock\'s colours'), what: 'A secret inside a secret: the key from the floor crack opens the toy chest, and the chest holds Grandpa\'s drawing.',
    film: { adventure: TL, view: 'attic', at: { x: 300, y: 560, facing: 'left' }, setup: [{ type: 'add_item', item: 'little_key' }], click: ['toy_chest', 'use_item', 'little_key'], lead: 0.3, seconds: 6, poster: 4.6 } },
  8: { look: 'open_widget', snip: [TL, null, 'puzzle_widgets', (s) => ({ id: s.puzzle_widgets[0].id, widget_type: s.puzzle_widgets[0].widget_type, solution: s.puzzle_widgets[0].solution ?? s.puzzle_widgets[0].config?.solution })], shape: P([['the drawing\'s balloons']], 'the colour lock'), what: 'Nothing in the hand opens it, only knowing the answer: the lock takes the colours at any time.' },
  9: { at: [FW, 'passage', 'use_item', 'torch'], shape: P([['the torch at the opening']], 'the draft shows a way out'), what: 'A light that shows what the dark hid: held at the cave\'s black opening, the torch flame leans in on a draft, so there is another way out.',
    film: { adventure: FW, view: 'cave', pixel: true, full: true, width: 640, setup: [{ type: 'add_item', item: 'torch' }], click: ['passage', 'use_item', 'torch'], lead: 0.3, seconds: 6, poster: 4 } },
  10: { example: { id: 'cellar_lock', widget_type: 'keypad', config: { prompt: 'Four brass dials.', code_length: 4, solution: '1847' } }, shape: P([['the portrait: the year'], ['the diary: read it backwards']], 'the cellar lock'), what: 'Two clues from two places make the answer: one gives the digits, the other the order, and neither alone opens the lock.' },
  11: { example: [{ verb: 'use_item', item: 'nail', then: [{ type: 'set_state', object: 'case', state: 'open' }, { type: 'add_noise', amount: 5 }] }, { verb: 'hand', then: [{ type: 'set_state', object: 'case', state: 'open' }, { type: 'add_noise', amount: 40 }] }], shape: P([['pick it: quiet, slow'], ['smash it: loud, quick']], 'the case open', true), what: 'A loud way and a quiet way to the same thing: two interactions on one object, with different add_noise.' },
  12: { at: [FW, 'crack', 'move', null, 0], shape: P([['three steps into the crack'], ['the flame shrinks: dead air']], 'now you know'), what: 'Take a risk to learn more: three steps into the crack with the torch, the flame shrinks and her head goes light. A dead end, learnt with a fright (go further and it kills).',
    film: { adventure: FW, view: 'cave', pixel: true, full: true, width: 640, at: { x: 470, y: 620, facing: 'right' }, setup: [{ type: 'add_item', item: 'torch' }], click: ['crack', 'move'], lead: 0.3, seconds: 6, poster: 4.5 } },
  13: { look: 'chain', at: [HM, 'dish', 'use_item', KIPPER, KIPPER_N], shape: P([['warm the kipper', 'he leaps down to eat']], 'take the wick box'), what: 'Lure the guard away, then move: Commodore takes nothing from a hand, but a warm kipper in his dish brings him down off the wick box.' },
  14: { look: 'stages', snip: [HM, null, null, (s) => ({ events: s.events.slice(0, 2).map((e) => ({ ...e, effects: e.effects.slice(0, 1) })) })], shape: P([['the schooner nears']], 'light the lamp in time'), what: 'Time is running out on screen: timed events bring the schooner closer, stage by stage.' },
  15: { at: [HM, 'reading_lamp', 'use_item', 'oil_can_full'], shape: P([['fill the lit lamp: a warning'], ['fill it again: the end']], 'the obvious move costs', true), what: 'The obvious move works but costs dearly, and it is fairly warned first: the first try warns, the second kills.',
    film: { adventure: HM, view: 'room', pixel: true, full: true, hud: true, setup: [{ type: 'set_flag', flag: 'lamp_oil_warned', value: 'true' }, { type: 'add_item', item: 'oil_can_full' }], click: ['reading_lamp', 'use_item', 'oil_can_full'], skip: 4, lead: 0.3, seconds: 8, poster: 7.6 } },
  16: { at: [BM, 'vent_grille', 'use_item', 'wrapped_blade', 2], shape: P([['Preacher flushes', 'saw under the racket']], 'the bolts cut'), what: 'Move while something louder covers you: Preacher flushes, the pipes bang, and under the racket Gus saws the grille.',
    film: { adventure: BM, view: 'cell_night', pixel: true, full: true, width: 640, settle: 6, at: { x: 470, y: 690, facing: 'up' }, setup: [{ type: 'stop_hiding' }, { type: 'add_item', item: 'wrapped_blade' }, { type: 'set_flag', flag: 'cover', value: 'true' }], click: ['vent_grille', 'use_item', 'wrapped_blade'], lead: 0.3, seconds: 7, poster: 4.5 } },
  17: { example: { verb: 'use_item', item: 'bucket_of_water', when: [{ type: 'object_state', object: 'door', state: 'closed' }], then: [{ type: 'remove_item', item: 'bucket_of_water' }, { type: 'set_flag', flag: 'door_trap_set' }] }, shape: P([['set the bucket', 'wait']], 'the trap springs'), what: 'Prepare the room for what is coming: a flag the danger\'s arrival checks.' },
  18: { example: { verb: 'hand', then: [{ type: 'message', text: 'A lantern with no wick and no oil. Pretty, and no use to anyone.' }] }, shape: P([['a lantern: no wick, no oil']], 'nothing to light'), what: 'A shiny thing that leads nowhere: it answers every verb with its own line and opens nothing. Keep them rare, and let the words say so.' },
  19: { snip: [HM, null, null, (s) => s.combinations.find((c) => c.result === 'hook_line')], shape: P([['an iron hook'], ['tarred twine']], 'a hook and line'), what: 'Two odd things make a useful third: a combination ties the iron hook to the twine, with its own line.',
    film: { adventure: HM, view: 'watch_room', pixel: true, full: true, hud: true, setup: [{ type: 'remove_item', item: 'wet_matches' }, { type: 'add_item', item: 'iron_hook' }, { type: 'add_item', item: 'twine' }], crop: [520, 0, 440], width: 640,
      // as the player does it: pick the hook up in the item strip, then click the twine (marked + to combine)
      steps: [{ at: 0.3, press: '[data-items-tab]' }, { at: 1.2, press: '[data-item-id="iron_hook"]' }, { at: 2.8, press: '[data-item-id="twine"]' }], lead: 0, seconds: 5.5, poster: 2.4 } },
  20: { at: [FW, 'driftwood', 'use_item', 'torch', 2], shape: P([['the torch to the driftwood'], ['tinder under it, then the lighter']], 'the signal fire', true), what: 'More than one way through: the signal fire lights from her torch, or from termite tinder packed under the driftwood and her lighter, each its own use_item.',
    film: { adventure: FW, view: 'river', pixel: true, full: true, width: 640, setup: [{ type: 'set_flag', flag: 'snake_gone', value: 'true' }, { type: 'hide_object', object: 'snake' }, { type: 'add_item', item: 'torch' }], quiet: true,
      click: ['driftwood', 'use_item', 'torch'], lead: 0.3, seconds: 7, poster: 5.5 } },
  21: { example: { verb: 'use_item', item: 'reading_glass', when: [{ type: 'flag_is', flag: 'sun_out' }], then: [{ type: 'set_state', object: 'fuse', state: 'lit' }, { type: 'message', text: 'No matches, no flame. But the sun is out, and the glass makes one.' }] }, shape: P([['no matches left', 'the sun through a lens']], 'the fuse lit'), what: 'Break the rule the game taught you: fire needs matches and there are none left, but the sun through a reading glass makes a flame.' },
  22: { at: [HM, 'lamp', 'use_item', 'oil_can_full'], shape: P([['trim', 'a new wick', 'oil', 'a match']], 'the lamp burns'), what: 'A machine with no manual: the great lamp wants trimming, a wick, oil and a match, in its own order, and a wrong step is answered with what it still lacks.',
    film: { adventure: HM, view: 'lamp_room', pixel: true, quiet: true, at: { x: 640, y: 690, facing: 'left' }, setup: [{ type: 'set_flag', flag: 'wick_trimmed', value: 'true' }, { type: 'set_flag', flag: 'wick_fitted', value: 'true' }, { type: 'add_item', item: 'oil_can_full' }], click: ['lamp', 'use_item', 'oil_can_full'], lead: 0.3, seconds: 6, poster: 3.5 } },
  23: { example: { verb: 'hand', when: [{ type: 'flag_is', flag: 'fuse_computer' }], then: [{ type: 'set_state', object: 'computer', state: 'powered' }, { type: 'set_flag', flag: 'fuse_lamp', value: 'false' }] }, shape: P([['power the computer'], ['or the lamp']], 'one at a time', true), what: 'Not enough power for everything: powering one thing takes it from another.' },
  24: { example: { verb: 'hand', when: [{ type: 'flag_is', flag: 'at_window', value: 'true' }], then: [{ type: 'add_item', item: 'far_bell' }, { type: 'message', text: 'From the window the bell tower is no bigger than my thumb. I pinch the bell.' }] }, shape: P([['stand where it looks small']], 'pinch the far thing'), what: 'See it from the right spot: a floor zone (walk_area.zones) sets a flag where the hero stands, and from there the far thing looks small enough to pinch.' },
  25: { example: [{ text: 'Free her.', then: [{ type: 'set_flag', flag: 'freed_ally' }, { type: 'remove_item', item: 'pliers' }] }, { text: 'Leave her.', then: [{ type: 'set_flag', flag: 'left_ally' }] }], shape: P([['free her: lose the pliers'], ['leave her: keep them']], 'two endings', true), what: 'A choice that costs either way: each answer sets its own flag, and the ending reads it.' },
  26: { at: [BM, 'chow_shoes', 'use_item', 'fixed_radio'], shape: P([['fix his radio', 'twenty stamps']], 'money for the next deal'), what: 'Someone who helps if you help them: Shoes gets his radio back working and pays twenty stamps, the very thing the next deal needs.',
    film: { adventure: BM, view: 'chow_hall', pixel: true, full: true, width: 640, settle: 9, setup: [{ type: 'add_item', item: 'fixed_radio' }], click: ['chow_shoes', 'use_item', 'fixed_radio'], lead: 0.3, seconds: 8, poster: 5 } },
  27: { example: { verb: 'use_item', item: 'acid', then: [{ type: 'remove_item', item: 'acid' }, { type: 'set_state', object: 'lock', state: 'dissolved' }, { type: 'message', text: 'The lock is gone. So is the acid.' }] }, shape: P([['look first', 'commit']], 'no way back'), what: 'A door that closes behind you: a state with no way back, warned by a Look first.' },
  28: { at: [BM, 'vent_grille', 'hand', null, 4], shape: P([['a dummy in the bunk', 'into the wall']], 'the count goes by'), what: 'Hide by blending in: a dummy under the blanket breathes for him, so the 2 a.m. count sees a sleeping man while Gus crawls into the wall.',
    film: { adventure: BM, view: 'cell_night', pixel: true, settle: 6, at: { x: 520, y: 690, facing: 'left' }, setup: [{ type: 'stop_hiding' }, { type: 'set_state', object: 'vent_grille', state: 'open' }, { type: 'show_object', object: 'grille_hole' }, { type: 'set_state', object: 'bunk', state: 'dummy' }, { type: 'show_object', object: 'dummy_in_bunk' }], click: ['vent_grille', 'hand'], lead: 0.3, seconds: 6, poster: 2.6 } },
  29: { look: 'cutscene', at: [HM, 'lamp', 'use_item', 'dry_matches', 3], shape: P([['light the lamp up here']], 'a ship turns away out there'), what: 'What you do here changes something there: the great lamp lit and its clockwork wound in the lamp room, and out on the sea the schooner, seen from every window, turns away from the ledge.' },
  30: { example: { id: 'boarded', trigger: { type: 'all_of', conditions: [{ type: 'time_after', time: 300 }, { type: 'object_state', object: 'window', state: 'cut' }] }, effects: [{ type: 'set_state', object: 'window', state: 'boarded' }] }, shape: P([['wait too long', 'boarded', 'padlocked']], 'harder every visit'), what: 'The world gets worse while you wait: timed events push the obstacle a state further.' },
};

// Each pattern's picture on its small tile: a glyph the menu draws (BuildDemos.tsx GLYPHS), at the end of its steps.
const PATTERN_GLYPHS = {
  1: 'door', 2: 'chain', 3: 'fork', 4: 'eye', 5: 'summit', 6: 'key', 7: 'nest', 8: 'bulb', 9: 'torch', 10: 'pages',
  11: 'speaker', 12: 'dice', 13: 'lure', 14: 'clock', 15: 'hook', 16: 'note', 17: 'trap', 18: 'fish', 19: 'spark', 20: 'paths',
  21: 'moon', 22: 'gear', 23: 'bolt', 24: 'perspective', 25: 'scales', 26: 'pair', 27: 'oneway', 28: 'mask', 29: 'ripples', 30: 'hourglass',
};

/** The ADVENTURE_SCHEMA heading of a pattern (Pattern N: The …). */
const patternDoc = (n, anchors) => [...anchors].find((a) => a.startsWith(`pattern-${n}-`)) ?? 'design-patterns';

// ---- arguments ------------------------------------------------------------------------------------------------------
const args = process.argv.slice(2);
const opt = { only: '', fps: 15, width: 480, base: process.env.PLAYTHROUGH_BASE || 'http://localhost:5173', keep: null, index: false, check: false, posters: false };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '-h' || a === '--help') { console.log(USAGE); process.exit(0); }
  const k = a.replace(/^--/, '');
  if (!a.startsWith('--') || !(k in opt)) { console.error(`unknown argument ${a}\n${USAGE}`); process.exit(1); }
  if (typeof opt[k] === 'boolean') opt[k] = true;
  else opt[k] = typeof opt[k] === 'number' ? Number(args[++i]) : args[++i];
}
// every filmed moment: the features', then the patterns' own (`film` on a pattern: p_<n>.webm, .mp4, .webp)
const PATTERN_MOMENTS = Object.entries(PATTERN_TILES).filter(([, p]) => p.film).map(([n, p]) => {
  if (!p.film.adventure) { console.error(`pattern ${n}: its film names no adventure`); process.exit(1); }
  return { key: `p_${n}`, film: p.film, snip: [p.film.adventure] };
});
const MOMENTS = [...FEATURES, ...PATTERN_MOMENTS];
const keys = new Set(MOMENTS.map((f) => f.key));
if (keys.size !== MOMENTS.length) { console.error('two moments share a key'); process.exit(1); }
const only = opt.only ? new Set(opt.only.split(',')) : null;
const todo = MOMENTS.filter((f) => f.film && (!only || only.has(f.key)));
if (only && [...only].some((k) => !keys.has(k) || !MOMENTS.find((f) => f.key === k).film)) { console.error(`unknown or unfilmed key in --only: ${opt.only}`); process.exit(1); }

// ---- the index ------------------------------------------------------------------------------------------------------
const adventureOf = (f) => f.film?.adventure ?? f.snip[0];
const roomName = (id, v) => (v ? view(adventure(id), v)?.name || v : 'the whole game');
const files = (f) => (!f.film ? [] : f.film.still ? [`${f.key}.webp`] : ['webm', 'mp4', 'webp'].map((x) => `${f.key}.${x}`));

/** Mean luminance (% of white) of each frame of a picture or a frame sequence (`-i` input), read small by ffmpeg. */
function lumas(input, pre = []) {
  const buf = execFileSync('ffmpeg', ['-v', 'error', ...pre, '-i', input, '-vf', 'scale=64:36,format=gray', '-f', 'rawvideo', '-'], { maxBuffer: 1 << 28 });
  const n = 64 * 36, out = [];
  for (let i = 0; i + n <= buf.length; i += n) { let s = 0; for (let j = i; j < i + n; j++) s += buf[j]; out.push(s / n / 2.55); }
  return out;
}
/** The frame a clip's poster is cut from: the authored one if it reads, else the brightest between the fades. */
function posterFrame(m, lum, fps) {
  const total = lum.length, edge = Math.ceil((FADE + 0.1) * fps);
  const lo = Math.min(edge, total - 1), hi = Math.max(lo, total - 1 - edge);
  const want = Math.min(Math.max(Math.round(m.poster * fps), lo), hi);
  if (lum[want] >= POSTER_MIN) return want;
  let best = want;
  for (let i = lo; i <= hi; i++) if (lum[i] > lum[best]) best = i;
  return best;
}

/** A feature's tile, as it shows in More (or as the media and words a toolbox tile takes over). */
function featureTile(f) {
  // `example`: a feature no shipped game uses (yet): its diagram and a short JSON example, marked as one
  if (f.example) {
    return { key: f.key, family: 'more', group: GROUPS[f.family], keys: f.keys, title: f.title, what: f.what, ...EXAMPLE_PLACE, example: true, doc: f.doc,
      snippet: { text: snippetText(null, f.example), note: true, from: EXAMPLE_PLACE.from }, ...mediaOf(f) };
  }
  // [adventure, view, key, get] reads the snippet from the adventure; a fifth entry is words instead, for a feature
  // that needs no JSON (saves are on by default, co-op is the lobby's)
  const [sid, sview, skey, get, literal] = f.snip;
  const value = literal ?? get(adventure(sid));
  if (value === undefined || value === null) throw new Error(`${f.key}: its snippet is gone from ${sid}/adventure.json`);
  const filmedIn = f.film ? adventureOf(f) : sid;
  const kind = f.film ? (f.film.still ? 'still' : 'clip') : 'demo';
  const t = {
    key: f.key, family: 'more', group: GROUPS[f.family], kind, keys: f.keys, title: f.title, what: f.what,
    adventure: filmedIn, showcase: adventure(filmedIn).metadata?.title || filmedIn, room: roomName(filmedIn, f.film ? f.film.view : sview),
    doc: f.doc, snippet: { text: literal ?? snippetText(skey, value), note: !!literal, from: `${adventure(sid).metadata?.title || sid}${sview ? ` · ${roomName(sid, sview)}` : ''}` },
  };
  Object.assign(t, mediaOf(f));
  return t;
}
/** A feature's picture: its clip, its still, or its diagram (with the diagram's data). */
function mediaOf(f) {
  const sid = f.snip?.[0];
  if (f.film && !f.film.still) return { kind: 'clip', webm: `/menu/clips/${f.key}.webm`, mp4: `/menu/clips/${f.key}.mp4`, poster: `/menu/clips/${f.key}.webp` };
  if (f.film) return { kind: 'still', poster: `/menu/clips/${f.key}.webp` };
  const m = { kind: 'demo', demo: f.demo };
  if (f.data) m.data = typeof f.data === 'function' ? f.data(adventure(sid)) : f.data;
  if (f.poster) m.poster = `/menu/clips/${f.poster}.webp`;
  if (f.icons) {
    const [iid, ids] = f.icons;
    m.icons = ids.map((id) => ({ id, name: item(adventure(iid), id).name, src: `/adventures/${iid}/${item(adventure(iid), id).icon_file}` }));
  }
  return m;
}
const feature = (key) => { const f = FEATURES.find((x) => x.key === key); if (!f) throw new Error(`no feature ${key}`); return f; };
/** A filmed moment by key: a feature's, or a pattern's own (p_<n>). */
const moment = (key) => { const f = MOMENTS.find((x) => x.key === key); if (!f?.film) throw new Error(`no filmed moment ${key}`); return f; };
/** Where a moment was filmed, as a tile's adventure, game and room. */
const filmedAt = (f) => { const sid = adventureOf(f); return { adventure: sid, showcase: titleOf(sid), room: roomName(sid, f.film.view) }; };
/** A filmed moment's picture for a tile that keeps its own diagram (`demo`, `data`): the clip or still, where it was
 *  filmed, and `look` (the moment's key). The tile shows the footage; opened, its diagram is a toggle away. */
const footage = (key) => { const f = moment(key); const m = mediaOf(f); return { kind: m.kind, ...(m.webm ? { webm: m.webm, mp4: m.mp4 } : {}), poster: m.poster, ...filmedAt(f), look: key }; };
const titleOf = (sid) => adventure(sid).metadata?.title || sid;

/** An interaction picked by [adventure, object, verb, item, n] (n: the n-th that matches). */
function pickInteraction([sid, oid, verb, it, n = 0]) {
  const s = adventure(sid), o = obj(s, oid);
  const i = (o?.interactions ?? []).filter((x) => (!verb || x.verb === verb) && (!it || x.item === it))[n];
  if (!i) throw new Error(`${sid}: no ${verb ?? ''} interaction${it ? ` with ${it}` : ''} on ${oid}`);
  return { sid, s, o, i, view: roomOfObject(s, oid) };
}
/** Where a real use sits, as a tile's adventure, room and "from" line. */
const placeOf = (sid, vid) => ({ adventure: sid, showcase: titleOf(sid), room: vid ? roomName(sid, vid) : 'the whole game', from: `${titleOf(sid)}${vid ? ` · ${roomName(sid, vid)}` : ''}` });
const EXAMPLE_PLACE = { adventure: null, showcase: EX, room: 'a short example', from: 'An example (no game uses it yet)' };

/** One tile for a working effect or condition. */
function typeTile(kind, type, meaning) {
  const spec = (kind === 'effect' ? EFFECT_TILES : CONDITION_TILES)[type];
  const family = kind === 'effect' ? 'effects' : 'conditions';
  const base = { key: `${kind === 'effect' ? 'e' : 'c'}_${type}`, family, title: type, keys: [type], doc: kind === 'effect' ? 'effect-types' : 'atomic-conditions' };
  if (!spec) throw new Error(`the ${kind} ${type} has no tile in make-build-clips.mjs (${kind === 'effect' ? 'EFFECT' : 'CONDITION'}_TILES)`);
  if (spec.from) {
    const f = feature(spec.from), t = featureTile(f);
    if (!f.keys.includes(type)) throw new Error(`${type}: the feature ${f.key} doesn't show it (its keys)`);
    return { ...t, ...base, keys: [type, ...f.keys.filter((k) => k !== type)], sub: f.title, what: f.what, doc: f.doc ?? base.doc, family, group: undefined, from: f.key };
  }
  if (spec.example) {
    const data = kind === 'effect' ? { type, ...spec.data, args: argsOf(findIn(spec.example, (o) => o.type === type).node) } : spec.data;
    return { ...base, sub: meaning, what: meaning, ...EXAMPLE_PLACE, example: true, kind: 'demo', demo: kind === 'effect' ? 'fx' : 'cond', data,
      snippet: { text: snippetText(null, spec.example), note: true, from: EXAMPLE_PLACE.from } };
  }
  const u = findUse(type, kind, spec.at);
  if (!u) throw new Error(`${type}: no game uses it; give its tile an example`);
  const vid = u.view ?? null;
  const pl = placeOf(u.sid, vid);
  const sn = useSnippet(u, kind);
  let data;
  if (kind === 'effect') {
    const line = (type === 'message' || type === 'random_message') ? (u.hit.node.text ?? u.hit.node.messages?.[0]?.text ?? u.hit.node.messages?.[0] ?? firstLine(u.hit.node)) : firstLine(u.i?.then ?? u.hit.node);
    data = { type, verb: u.i?.verb ?? 'event', obj: u.o?.name ?? (u.i ? '' : u.hit.owner?.id ?? 'the game'), item: u.i?.item ? (item(u.s, u.i.item)?.name ?? u.i.item) : null, args: argsOf(u.hit.node), line: line ?? null };
  } else {
    let no = null;
    if (u.i && u.o) {
      const list = u.o.interactions, at = list.indexOf(u.i);
      const next = list.slice(at + 1).find((x) => x.verb === u.i.verb && (x.item ?? null) === (u.i.item ?? null) && !containsType(x.when, kind, type));
      no = next ? firstLine(next.then) ?? null : null;
    }
    const holder = u.hit.owner;
    const yes = firstLine(u.i?.then ?? holder?.then ?? holder?.effects ?? holder) ?? holder?.text ?? null;
    data = { cond: condLabel(u.hit.node), verb: u.i?.verb ?? null, obj: u.o?.name ?? null, yes, no: no ?? firstLine(holder?.else) ?? null };
  }
  const tile = { ...base, sub: meaning, what: meaning, adventure: pl.adventure, showcase: pl.showcase, room: pl.room, kind: 'demo', demo: kind === 'effect' ? 'fx' : 'cond', data,
    snippet: { text: snippetText(sn.key, sn.value), note: false, from: pl.from } };
  // `look`: a filmed moment that shows this very use (a feature's or a pattern's), its diagram kept beside it
  if (spec.look) Object.assign(tile, footage(spec.look));
  return tile;
}

/** One tile for a puzzle pattern. */
function patternTile([n, name, meaning], anchors) {
  const spec = PATTERN_TILES[n];
  if (!spec) throw new Error(`pattern ${n} (${name}) has no tile in make-build-clips.mjs (PATTERN_TILES)`);
  const base = { key: `p_${n}`, family: 'patterns', title: name, sub: `Pattern ${n}`, n, keys: [`pattern ${n}`, name], what: spec.what ?? meaning, doc: patternDoc(n, anchors),
    kind: 'demo', demo: 'pattern', data: { n, glyph: PATTERN_GLYPHS[n], ...spec.shape } };
  let pl, value, note = false;
  if (spec.example) { pl = EXAMPLE_PLACE; value = spec.example; note = true; }
  else if (spec.snip) { const [sid, vid, , get] = spec.snip; pl = placeOf(sid, vid); value = get(adventure(sid)); }
  else if (spec.type) {
    const u = findUse(spec.type, 'effect', spec.at);
    if (!u) throw new Error(`pattern ${n}: no ${spec.type} in ${spec.at?.[0]}`);
    pl = placeOf(u.sid, u.view ?? null); value = useSnippet(u, 'effect').value;
  } else {
    const u = pickInteraction(spec.at);
    pl = placeOf(u.sid, u.view);
    const { verb, item: it, when, then } = u.i;
    value = { verb, ...(it ? { item: it } : {}), ...(when?.length ? { when } : {}), then: then.length > 3 ? [...then.slice(0, 3), { __raw: `… ${then.length - 3} more` }] : then };
  }
  if (value === undefined || value === null) throw new Error(`pattern ${n}: its snippet is gone`);
  const t = { ...base, adventure: pl.adventure, showcase: pl.showcase, room: pl.room, snippet: { text: snippetText(null, value), note, from: pl.from } };
  if (note) t.example = true;
  // the footage: the pattern's own filmed moment, or a feature's (`look`); the pattern's diagram stays with it
  if (spec.film) Object.assign(t, footage(`p_${n}`));
  else if (spec.look) Object.assign(t, feature(spec.look).film ? footage(spec.look) : { ...mediaOf(feature(spec.look)), look: spec.look });
  return t;
}

/** Every tile, in the gallery's order: the patterns, the conditions, the effects, then More. */
function buildIndex() {
  const anchors = docAnchors();
  const tiles = [
    ...M_PATTERNS.map((p) => patternTile(p, anchors)),
    ...M_CONDITIONS.map(([t, d]) => typeTile('condition', t, d)),
    ...M_EFFECTS.map(([t, d]) => typeTile('effect', t, d)),
  ];
  const taken = new Set(tiles.map((t) => t.from).filter(Boolean));
  for (const f of FEATURES) if (!taken.has(f.key)) tiles.push(featureTile(f));
  return tiles;
}

/** What the toolbox lists that the gallery doesn't show (empty: every one has its tile). */
function coverage(index) {
  const have = new Set(index.map((t) => t.key));
  return [
    ...M_PATTERNS.filter(([n]) => !have.has(`p_${n}`)).map(([n, name]) => `pattern ${n} (${name}) has no tile`),
    ...M_CONDITIONS.filter(([t]) => !have.has(`c_${t}`)).map(([t]) => `the working condition ${t} has no tile`),
    ...M_EFFECTS.filter(([t]) => !have.has(`e_${t}`)).map(([t]) => `the working effect ${t} has no tile`),
  ];
}

function writeIndex() {
  const index = buildIndex();
  const out = { families: FAMILIES.map(([id, name]) => ({ id, name })), tiles: index };
  fs.writeFileSync(path.join(OUT, 'index.json'), JSON.stringify(out, null, 2) + '\n');
  const total = fs.readdirSync(OUT).reduce((a, f) => a + fs.statSync(path.join(OUT, f)).size, 0);
  const n = (k) => index.filter((t) => t.kind === k && !t.example).length;
  const per = FAMILIES.map(([id, name]) => `${name} ${index.filter((t) => t.family === id).length}`).join(', ');
  console.log(`wrote client/public/menu/clips/index.json: ${index.length} tiles (${per}; ${n('clip')} clips, ${n('still')} stills, ${n('demo')} diagrams, ${index.filter((t) => t.example).length} examples), ${(total / 1048576).toFixed(2)} MB in all`);
  return index;
}

/** The doc anchors the reader makes (DocsViewer's slug: GitHub's, for h1-h3). */
function docAnchors() {
  const md = fs.readFileSync(path.join(ROOT, 'docs/ADVENTURE_SCHEMA.md'), 'utf8').replace(/```[\s\S]*?```/g, '');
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
  if (index.length) bad.push(...coverage(index));
  // every tile comes from a game on the Play page, with no exemption (an example names no game)
  for (const t of index) if (t.adventure && !MANIFEST.includes(t.adventure)) bad.push(`${t.key}: from ${t.adventure}, which is not on the Play page (adventures/manifest.json)`);
  const anchors = docAnchors();
  for (const t of index) if (t.doc && !anchors.has(t.doc)) bad.push(`${t.key}: no heading #${t.doc} in docs/ADVENTURE_SCHEMA.md`);
  for (const f of MOMENTS) {
    if (f.doc && !anchors.has(f.doc)) bad.push(`${f.key}: no heading #${f.doc} in docs/ADVENTURE_SCHEMA.md`);
    for (const x of files(f)) if (!fs.existsSync(path.join(OUT, x))) bad.push(`${f.key}: ${x} is missing (film it: --only ${f.key})`);
    if (f.poster && !fs.existsSync(path.join(OUT, `${f.poster}.webp`))) bad.push(`${f.key}: its backdrop ${f.poster}.webp is missing`);
  }
  let written = null;
  try { written = JSON.parse(fs.readFileSync(path.join(OUT, 'index.json'), 'utf8')); } catch { bad.push('index.json is missing or unreadable'); }
  if (written && index.length && JSON.stringify(written.tiles) !== JSON.stringify(index)) bad.push('index.json is stale: run node tools/make-build-clips.mjs --index');
  for (const f of fs.readdirSync(OUT).filter((x) => x.endsWith('.webp'))) {
    const l = lumas(path.join(OUT, f))[0];
    if (l < POSTER_MIN) bad.push(`${f}: a near-black poster (${l.toFixed(1)}% bright, under ${POSTER_MIN}%): its tile looks black at rest (--posters re-cuts a clip's; refilm a still)`);
  }
  const total = fs.readdirSync(OUT).reduce((a, f) => a + fs.statSync(path.join(OUT, f)).size, 0) / 1048576;
  if (total > BUDGET_MB) bad.push(`the clips are ${total.toFixed(2)} MB, over the ${BUDGET_MB} MB budget`);
  const used = new Set(['index.json', ...MOMENTS.flatMap(files)]);
  for (const f of fs.readdirSync(OUT)) if (!used.has(f)) bad.push(`${f} is in clips/ but no tile uses it`);
  console.log(bad.length ? bad.map((b) => `  FAIL  ${b}`).join('\n') : `  ok    ${index.length} tiles: every working effect (${M_EFFECTS.length}), condition (${M_CONDITIONS.length}) and pattern (${M_PATTERNS.length}) has one; snippets found, doc headings exist, files present, posters readable, ${total.toFixed(2)} MB of ${BUDGET_MB}`);
  process.exit(bad.length ? 1 : 0);
}

if (opt.check) check();
if (opt.posters) { recutPosters(); process.exit(0); }

/** --posters: each clip whose poster is near-black gets a new one cut from its own clip (from between the fades). */
function recutPosters() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'build-posters-'));
  for (const f of todo.filter((x) => !x.film.still)) {
    const poster = path.join(OUT, `${f.key}.webp`), webm = path.join(OUT, `${f.key}.webm`);
    if (!fs.existsSync(webm) || (fs.existsSync(poster) && lumas(poster)[0] >= POSTER_MIN)) continue;
    const lum = lumas(webm, ['-c:v', 'libvpx-vp9']);
    const pick = posterFrame(f.film, lum, opt.fps);
    const png = path.join(tmp, `${f.key}.png`);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-c:v', 'libvpx-vp9', '-i', webm, '-vf', `select=eq(n\\,${pick})`, '-frames:v', '1', png]);
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', png, '-quality', '80', poster]);
    console.log(`  ${f.key}: poster re-cut from frame ${pick} of ${lum.length} (${lum[pick].toFixed(1)}% bright)`);
  }
  fs.rmSync(tmp, { recursive: true, force: true });
}
if (opt.index) { writeIndex(); process.exit(0); }

// ---- filming --------------------------------------------------------------------------------------------------------
// Everything over the picture goes but the subtitles inside it: hover labels, the frame's border, the verb word.
const HIDE_HUD = `
  [data-verb-label], [data-hotspot-reveal], [data-room-name], [data-hint-button], [data-hud-menu], [data-items-tab], [data-status-line] { visibility: hidden !important; }
  [data-object-hotspot]:not([data-frame]):not([data-character]) { background: none !important; border: none !important; box-shadow: none !important; outline: none !important; }
`;
const HIDE_HOVER = `[data-verb-label], [data-hotspot-reveal] { visibility: hidden !important; }
  [data-object-hotspot]:not([data-frame]):not([data-character]) { background: none !important; border: none !important; box-shadow: none !important; outline: none !important; }`;

const work = opt.keep ? path.resolve(opt.keep) : fs.mkdtempSync(path.join(os.tmpdir(), 'build-clips-'));
fs.mkdirSync(OUT, { recursive: true });

async function film(browser, f) {
  const m = f.film, sc = adventureOf(f);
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
  const setup = typeof m.setup === 'function' ? m.setup(adventure(sc)) : m.setup;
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
        const effs = st.effects.map((x) => (x.__from ? FEATURES.find((y) => y.key === x.__from).snip[3](adventure(sc)) : x));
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
  const w = m.width ?? opt.width, h = Math.round(w * 9 / 32) * 2;   // `width`: a moment whose words must read (its subtitle) a little larger
  const flags = m.nearest ? 'neighbor' : m.pixel ? 'area' : 'lanczos';
  const pick = m.still ? Math.min(Math.round(m.poster * opt.fps), Math.round(m.seconds * opt.fps) - 1)
    : posterFrame(m, lumas(path.join(frames, 'f%05d.png'), ['-framerate', String(opt.fps)]), opt.fps);
  const still = path.join(frames, `f${String(pick).padStart(5, '0')}.png`);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', still, '-vf', `scale=${w}:${h}:flags=${flags}`, '-quality', '80', path.join(OUT, `${f.key}.webp`)]);
  if (m.still) return;
  const fade = FADE, len = m.seconds;
  const vf = `scale=${w}:${h}:flags=${flags},fade=t=in:st=0:d=${fade},fade=t=out:st=${(len - fade).toFixed(2)}:d=${fade}`;
  const common = ['-y', '-loglevel', 'error', '-framerate', String(opt.fps), '-i', path.join(frames, 'f%05d.png'), '-an', '-vf', vf];
  execFileSync('ffmpeg', [...common, '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', '38', '-row-mt', '1', '-pix_fmt', 'yuv420p', path.join(OUT, `${f.key}.webm`)]);
  execFileSync('ffmpeg', [...common, '-c:v', 'libx264', '-preset', 'slow', '-crf', '28', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(OUT, `${f.key}.mp4`)]);
}

const { chromium } = require('playwright');
const browser = harnessTag(await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }), 'build-clips');
try {
  for (const f of todo) {
    const frames = await film(browser, f);
    encode(f, frames);
    const kb = files(f).map((x) => `${x.split('.').pop()} ${(fs.statSync(path.join(OUT, x)).size / 1024).toFixed(0)} KB`).join(', ');
    console.log(`  ${f.key}: ${adventureOf(f)} / ${f.film.view}: ${kb}`);
  }
} finally {
  await browser.close();
}
writeIndex();
if (!opt.keep) fs.rmSync(work, { recursive: true, force: true });
