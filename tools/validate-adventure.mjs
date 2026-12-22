#!/usr/bin/env node
/**
 * Adventure validator: catches the mistakes that parse fine but silently break play.
 *
 * Usage:
 *   node tools/validate-adventure.mjs adventures/<id>/adventure.json [--views <prefix>]
 *
 * Errors (exit code 1):
 *   - duplicate keys in any JSON object (the LAST one silently wins in browsers)
 *   - use_item interactions without an `item` (the engine can never match them)
 *   - references to unknown item / object / view ids (incl. object ids used as item ids)
 *   - views listing unknown objects; initial_view missing
 *   - ambient lights missing required numeric fields (NaN crashes the lighting canvas)
 *   - referenced asset files (backgrounds, sprites, icons, audio) missing on disk, or git-ignored (they would never reach the repository)
 * Warnings:
 *   - plain hotspots outside the 960x720 space; sprite anchors outside it
 *   - items that are used/required but never granted by anything
 *   - flags read by conditions but never set and not initialised
 *   - unconditional hints placed after conditional ones (getHint returns the LAST match)
 *   - files in the adventure folder that nothing references (one summarised warning, plus one listing unused
 *     audio/voice/ clips; a clip whose recorded words are 75% like an unvoiced line is reported as that line
 *     "reworded", pair by pair: tools/lint/reworded.mjs); working files are not counted: raw/, source/, scripts/, art_refs/, refs/, edit_masks/,
 *     edit_raw/, edits/, design/, walkthrough/ and backup folders (tools/adventure-files.mjs → isWorkingFile).
 *     `node tools/pack-adventure.mjs <folder> --report --list` lists them all.
 *
 * Also (the first-try mistakes the AI Agent reviews found; SKILL → Validate and Prove Solvable):
 *   - voices: a line whose `voice` is a clip recorded for other words (audio/voice/voices.json; error), a recorded
 *     take not attached (warning), a voiced line cut off by another said in the same moment (needs ffprobe; warning)
 *   - chained delays (`chain: true`) and `sequence` `in_view` beats that hold state changes (dropped on leaving)
 *   - pixel-art games: a depth_scale or walk_area.scale with no hero sizes (warning), a fractional file-less size (error), sprite scales and backgrounds off the game's pixel grid (warnings)
 *   - lint modules (tools/lint/*.mjs): keys and effect/condition types the engine doesn't read (tools/schema-keys.json,
 *     built from types.ts), exits that answer different verbs, a fair hunt (patrols: a hiding spot that answers it or a
 *     way out of every room it sweeps, 6 s of warning, a danger hint, a first-catch grace), names used before the
 *     hero can know them (opt-in: metadata.lint.reveals), play_pose sprites off the hero's size or spot, and (once a
 *     adventure uses look_range) small details with no look range, big things that inherit one, ignored ranges, and
 *     shadowed lines (tools/lint/shadowed.mjs): an interaction an earlier one always beats (first match wins) or a
 *     hint a later one always beats (last match wins)
 *   - metadata.audience "young": deaths (errors), simple_verbs off, hints with no nudge, unvoiced lines on the winning
 *     route of a voiced game (the soft-lock search's shortest win, replayed)
 *
 * --showcase adds the showcase bar (SKILL → Ground Rules 6, 13, 15; The Showcase Recipe → The card), as warnings:
 * fallbacks for every verb, empty and self; pickup/combine/score/win sounds; music and room sound; a breathing light
 * and two moving things per walking room; a hint ladder; max_score equal to the points on offer; the card fields;
 * a voiced, titled win; payoff lines voiced in a voiced game. It also runs two media checks whose failures are
 * ERRORS: tools/check-pixel-art.py (setting.pixel_art: every picture in whole, hard game pixels) and
 * tools/advkit/audio.py --check (every sound on the loudness table, as heard); --no-media skips them.
 * And it prints the Showcase Recipe as a checklist (tools/lint/showcase-checklist.mjs): pass, fail (also a warning,
 * except the opening row: printed only, `warn: false`)
 * or to check by eye, for every recipe item.
 *
 * --strict fails (exit 1) on any warning not accepted by class and count in metadata.lint.accept (or --accept '<JSON>',
 * which wins): {"choice-voice": {"count": 16, "why": "owner ask: ..."}}; also on a class whose count rose above the
 * accepted one, and on a stale entry that matches no warning (tools/lint/accept.mjs says how a warning gets its class).
 *
 * --views limits object/interaction checks to views whose id starts with the prefix
 * (useful while later acts are still stubs); --exclude PREFIX[,PREFIX] leaves views starting with any of them out
 * of every scoped check (the lints, the showcase bar, the loudness check), e.g. The Harvest's
 * --views act1 --exclude act1_v6 for the opening and first floor without the vent maze.
 */
import { readFileSync, existsSync } from 'fs';
import { basename, dirname, join, resolve } from 'path';
import { spawnSync } from 'child_process';
import { unusedAssets } from './adventure-files.mjs';
import { lint } from './lint/index.mjs';
import * as passwordLint from './lint/passwords.mjs';
import * as reworded from './lint/reworded.mjs';
import * as comings from './lint/comings.mjs';
import { checklist as showcaseChecklist, format as formatChecklist } from './lint/showcase-checklist.mjs';
import { facts as pictureFacts, writeSheet as writePictureFacts } from './lint/picture-facts.mjs';
import * as accept from './lint/accept.mjs';
import { loadSchemaKeys } from './lint/schema-keys.mjs';

const args = process.argv.slice(2);
const file = args[0];
if (!file) { console.log('Usage: node tools/validate-adventure.mjs <adventure.json> [--views prefix] [--exclude prefix[,prefix]] [--showcase [--no-media]] [--strict] [--accept \'{"class": {"count": N, "why": "..."}}\']'); process.exit(1); }
const vi = args.indexOf('--views');
const prefix = vi >= 0 ? args[vi + 1] : '';
const xi = args.indexOf('--exclude');
const excludes = xi >= 0 ? String(args[xi + 1] || '').split(',').filter(Boolean) : [];
const excluded = (id) => excludes.some((e) => String(id).startsWith(e));
const showcase = args.includes('--showcase');
const strict = args.includes('--strict');
const ai = args.indexOf('--accept');
let cliAccept = null;
if (ai >= 0) {
  try { cliAccept = JSON.parse(args[ai + 1]); }
  catch (err) { console.log(`--accept takes JSON, e.g. '{"choice-voice": {"count": 16, "why": "owner ask"}}' (${err.message})`); process.exit(1); }
}
const dir = dirname(file);
const raw = readFileSync(file, 'utf8');
const errors = [], warnings = [];

// ---- duplicate-key scan (JSON.parse drops duplicates silently) ---------------
(function scanDupes(src) {
  let i = 0; const path = [];
  const ws = () => { while (/\s/.test(src[i])) i++; };
  const str = () => { let s = ''; i++; while (src[i] !== '"') { if (src[i] === '\\') { s += src[i] + src[i + 1]; i += 2; } else s += src[i++]; } i++; return s; };
  function val() {
    ws();
    if (src[i] === '{') {
      i++; const seen = new Set(); ws();
      if (src[i] === '}') { i++; return; }
      for (;;) {
        ws(); const k = str();
        if (seen.has(k)) errors.push(`duplicate key "${k}" at ${path.join('.') || '(root)'} (line ${src.slice(0, i).split('\n').length})`);
        seen.add(k); ws(); i++; path.push(k); val(); path.pop(); ws();
        if (src[i] === ',') { i++; continue; } i++; return;
      }
    }
    if (src[i] === '[') {
      i++; ws(); let n = 0;
      if (src[i] === ']') { i++; return; }
      for (;;) { path.push(n++); val(); path.pop(); ws(); if (src[i] === ',') { i++; continue; } i++; return; }
    }
    if (src[i] === '"') { str(); return; }
    while (i < src.length && !/[,\]}\s]/.test(src[i])) i++;
  }
  val();
})(raw);

const s = JSON.parse(raw);
const itemIds = new Set(s.items.map(x => x.id));
const objIds = new Set(s.objects.map(x => x.id));
const viewIds = new Set(s.views.map(x => x.id));
const widgetIds = new Set((s.puzzle_widgets || []).map(w => w.id));
const meterIds = new Set((s.meters || []).map(m => m.id));
const cycleIds = new Set((s.cycles || []).map(c => c.id));
const pursuerIds = new Set((s.pursuers || []).map(p => p.id));
const patrolIds = new Set((s.patrols || []).map(p => p.id));
const scopeViews = s.views.filter(v => v.id.startsWith(prefix) && !excluded(v.id));
// the adventure as the scoped checks see it (--exclude): the excluded views are left out, everything else stays
// and so are the objects that show only in them
const sScoped = (() => {
  if (!excludes.length) return s;
  const kept = s.views.filter((v) => !excluded(v.id)), keptObjs = new Set(kept.flatMap((v) => v.objects || []));
  const onlyOut = new Set(s.views.filter((v) => excluded(v.id)).flatMap((v) => v.objects || []).filter((o) => !keptObjs.has(o)));
  return { ...s, views: kept, objects: s.objects.filter((o) => !onlyOut.has(o.id)) };
})();
const scopeObjs = new Set(scopeViews.flatMap(v => v.objects));
const openedWidgets = new Set();
const granted = new Set(), required = new Set(), flagsSet = new Set(Object.keys(s.flags || {})), flagsRead = new Map();
const where = (o, it) => `${o}${it ? ` [${it.verb}${it.item ? ' ' + it.item : ''}]` : ''}`;

function checkItem(id, ctx) {
  if (!id) return;
  if (!itemIds.has(id)) errors.push(`${ctx}: unknown item "${id}"${objIds.has(id) ? ' (that is an OBJECT id; use the item it yields)' : ''}`);
}
function conds(cs, ctx) {
  for (const c of cs || []) {
    if (['has_item', 'not_has_item', 'item_count'].includes(c.type)) { checkItem(c.item, ctx); if (c.type === 'has_item') required.add(c.item); }
    if (c.type === 'object_state' && !objIds.has(c.object)) errors.push(`${ctx}: condition on unknown object "${c.object}"`);
    if ((c.type === 'object_visible' || c.type === 'object_hidden') && !objIds.has(c.object)) errors.push(`${ctx}: ${c.type} on unknown object "${c.object}"`);
    if (c.type === 'widget_solved' && !widgetIds.has(c.widget)) errors.push(`${ctx}: widget_solved on unknown widget "${c.widget}"`);
    if (c.type === 'view_is' && !viewIds.has(c.view)) errors.push(`${ctx}: condition on unknown view "${c.view}"`);
    if (c.type === 'patrol_near' && !(s.patrols || []).some((p) => p.id === c.patrol)) errors.push(`${ctx}: patrol_near on unknown patrol "${c.patrol}"`);
    if (c.type === 'flag_is' || c.type === 'flag_not') { if (!flagsRead.has(c.flag)) flagsRead.set(c.flag, ctx); }
    if ((c.type === 'meter_below' || c.type === 'meter_above') && !meterIds.has(c.meter)) errors.push(`${ctx}: ${c.type} on unknown meter "${c.meter}"`);
    if (c.type === 'cycle_is') {
      const cy = (s.cycles || []).find((x) => x.id === c.cycle);
      if (!cy) errors.push(`${ctx}: cycle_is on unknown cycle "${c.cycle}"`);
      else if (!cy.phases.some((ph) => ph.id === c.phase)) errors.push(`${ctx}: cycle_is "${c.cycle}" has no phase "${c.phase}"`);
    }
    if (c.type === 'patrol_active' && !patrolIds.has(c.patrol)) errors.push(`${ctx}: patrol_active on unknown patrol "${c.patrol}"`);
    if (c.type === 'pursuer_near' && !pursuerIds.has(c.pursuer)) errors.push(`${ctx}: pursuer_near on unknown pursuer "${c.pursuer}"`);
    conds(c.conditions, ctx);
  }
}
function effs(es, ctx) {
  for (const e of es || []) {
    if (['add_item', 'remove_item', 'transform_item'].includes(e.type)) checkItem(e.item, ctx);
    if (e.type === 'add_item') granted.add(e.item);
    if (e.type === 'transform_item') { checkItem(e.into, ctx); granted.add(e.into); }
    if ((['set_state', 'show_object', 'hide_object', 'set_animation'].includes(e.type) || (e.type === 'start_hiding' && e.object)) && !objIds.has(e.object)) errors.push(`${ctx}: effect "${e.type}" on unknown object "${e.object}"`);
    if (e.type === 'play_pose') {   // the pose objects (steps or object), and the ones shown alongside (also)
      const ps = [...(e.steps || []).map((p) => p.object).filter(Boolean), ...(e.object ? [e.object] : []), ...(e.also || [])];
      if (!e.object && !e.sprite_set && !(e.steps || []).length) errors.push(`${ctx}: play_pose needs "object" or "sprite_set" (with "seconds"), or "steps"`);
      // sprite_set: one of the hero's own sets, played on him where he stands (instead of an object)
      for (const st of [...(e.steps || []), ...(e.steps?.length ? [] : [e])]) {
        if (st.object && st.sprite_set) errors.push(`${ctx}: play_pose ${st === e ? '' : 'step '}has both "object" and "sprite_set": name one`);
        else if (st !== e && !st.object && !st.sprite_set) errors.push(`${ctx}: play_pose step needs "object" or "sprite_set"`);
        if (st.sprite_set && !s.character?.sprite_sets?.[st.sprite_set]) errors.push(`${ctx}: play_pose sprite_set "${st.sprite_set}" is not one of character.sprite_sets`);
      }
      for (const o of [...ps, ...(e.instead_of || [])]) if (!objIds.has(o)) errors.push(`${ctx}: play_pose on unknown object "${o}"`);
      for (const st of e.steps || []) if (st.sound && !s.setting?.sounds?.[st.sound] && !existsSync(join(dir, st.sound)))
        errors.push(`${ctx}: play_pose step "${st.object ?? st.sprite_set}" sound "${st.sound}" is neither a setting.sounds key nor a file`);
    }
    if (e.type === 'start_hiding') {   // the way in (steps): pose objects like play_pose steps
      for (const st of e.steps || []) {
        if (!objIds.has(st?.object)) errors.push(`${ctx}: start_hiding step on unknown object "${st?.object}"`);
        else if (!s.objects.find((x) => x.id === st.object)?.sprite) warnings.push(`${ctx}: start_hiding step "${st.object}" has no sprite (nothing is drawn in his place)`);
        if (!(st?.seconds > 0)) errors.push(`${ctx}: start_hiding step "${st?.object}" needs "seconds" above 0`);
        if (st?.sound && !s.setting?.sounds?.[st.sound] && !existsSync(join(dir, st.sound)))
          errors.push(`${ctx}: start_hiding step "${st.object}" sound "${st.sound}" is neither a setting.sounds key nor a file`);
        if (st?.effects?.length) errors.push(`${ctx}: start_hiding step "${st.object}" has "effects", which only play_pose steps run: put them in start_hiding.then`);
      }
    }
    if (e.type === 'move_object') {   // a sprite object running along a path (feet points, 960x720; off-canvas is fine)
      const o = s.objects.find((x) => x.id === e.object);
      if (!o) errors.push(`${ctx}: move_object on unknown object "${e.object}"`);
      else if (!o.sprite) warnings.push(`${ctx}: move_object on "${e.object}", which has no sprite (only its hotspot moves, and nothing is drawn running)`);
      if (!Array.isArray(e.path) || !e.path.length || !e.path.every((p) => Array.isArray(p) && p.length === 2 && p.every((n) => typeof n === 'number')))
        errors.push(`${ctx}: move_object needs a "path" of [x, y] points`);
      if (e.facing != null && !['left', 'right'].includes(e.facing)) errors.push(`${ctx}: move_object facing "${e.facing}" must be "left" or "right"`);
    }
    if (e.type === 'set_view' && !viewIds.has(e.view)) errors.push(`${ctx}: set_view to unknown view "${e.view}"`);
    if (e.type === 'game_over' && !e.reason) errors.push(`${ctx}: game_over has no "reason" (the text shown${e.message || e.text ? `; it has "${e.message ? 'message' : 'text'}", which the engine ignores` : ''})`);
    if (e.type === 'set_flag') flagsSet.add(e.flag);
    if (e.type === 'open_widget') { if (!widgetIds.has(e.widget)) errors.push(`${ctx}: open_widget for unknown widget "${e.widget}"`); else openedWidgets.add(e.widget); }
    if (e.type === 'show_closeup' && e.image && !existsSync(join(dir, e.image))) errors.push(`${ctx}: closeup image missing: ${e.image}`);
    for (const l of e.layers || []) { if (!existsSync(join(dir, l.image || ''))) errors.push(`${ctx}: closeup layer image missing: ${l.image}`); conds(l.when, ctx); }
    if (['meter_add', 'meter_set', 'meter_transfer'].includes(e.type) && !meterIds.has(e.meter)) errors.push(`${ctx}: ${e.type} on unknown meter "${e.meter}"`);
    if (e.type === 'meter_transfer' && !meterIds.has(e.to)) errors.push(`${ctx}: meter_transfer to unknown meter "${e.to}"`);
    if (['pursuer_divert', 'pursuer_reset'].includes(e.type) && !pursuerIds.has(e.pursuer)) errors.push(`${ctx}: ${e.type} on unknown pursuer "${e.pursuer}"`);
    if (e.type === 'set_checkpoint' && !e.id) errors.push(`${ctx}: set_checkpoint has no "id"`);
    if (e.type === 'play_cutscene' && !s.setting?.cutscenes?.[e.cutscene]) errors.push(`${ctx}: play_cutscene for unknown cutscene "${e.cutscene}" (setting.cutscenes)`);
    if (e.type === 'message' && e.style && !['radio', 'comms', 'telepathic'].includes(e.style)) errors.push(`${ctx}: message style "${e.style}" must be "radio", "comms" or "telepathic"`);
    if (e.type === 'message' && e.voice) asset(e.voice, `${ctx} message voice`);
    if (e.type === 'show_dialogue' && e.voice) asset(e.voice, `${ctx} show_dialogue voice`);   // the prompt said aloud
    if (e.type === 'random_message') {
      if (e.voices != null && (!Array.isArray(e.voices) || e.voices.length > (e.messages || []).length)) errors.push(`${ctx}: random_message "voices" must be a list no longer than "messages" (one clip or null per line)`);
      for (const v of Array.isArray(e.voices) ? e.voices : []) if (v) asset(v, `${ctx} random_message voice`);
    }
    if ((e.type === 'message' || e.type === 'show_dialogue') && e.portrait) {   // a talking head beside the line
      const pt = typeof e.portrait === 'string' ? { image: e.portrait } : e.portrait;
      if (!pt.image) errors.push(`${ctx}: ${e.type} portrait has no "image"`); else asset(pt.image, `${ctx} ${e.type} portrait`);
      if (pt.side && !['left', 'right'].includes(pt.side)) errors.push(`${ctx}: portrait side "${pt.side}" must be "left" or "right"`);
    }
    if (e.type === 'game_over' && e.sound && !s.setting?.sounds?.[e.sound]) asset(e.sound, `${ctx} game_over sound`);
    if (e.type === 'game_over' && e.voice) asset(e.voice, `${ctx} game_over voice`);
    if (e.type === 'game_over') for (const p of e.epilogue || []) if (p?.voice) asset(p.voice, `${ctx} game_over epilogue voice`);
    if (e.type === 'game_over' && e.image) asset(e.image, `${ctx} game_over image`);
    if (e.type === 'game_over' && e.image_fit && !['cover', 'contain'].includes(e.image_fit)) errors.push(`${ctx}: game_over image_fit "${e.image_fit}" must be "cover" or "contain"`);
    if (e.type === 'sense') for (const k of e.kinds || []) {
      if (k.patrol && !patrolIds.has(k.patrol)) errors.push(`${ctx}: sense kind "${k.label}" on unknown patrol "${k.patrol}"`);
      for (const v of k.views || []) if (!viewIds.has(v)) errors.push(`${ctx}: sense kind "${k.label}" names unknown view "${v}"`);
    }
    if (e.type === 'sense') conds(e.bonus?.when, ctx);
    if (e.type === 'sequence') {   // staged beats: each { wait?, after_voice?, effects }
      if (!(e.beats || []).length) errors.push(`${ctx}: sequence has no "beats"`);
      (e.beats || []).forEach((b, i) => {
        if (!Array.isArray(b.effects)) errors.push(`${ctx}: sequence beat #${i + 1} has no "effects" list`);
        if (b.wait != null && !(typeof b.wait === 'number' && b.wait >= 0)) errors.push(`${ctx}: sequence beat #${i + 1} "wait" must be a number of seconds`);
        // (a line said inside a conditional_effect branch counts, as in the engine; so does a line with no clip:
        // after_voice waits its reading time, ADVENTURE_SCHEMA → sequence)
        const voiced = (es) => (es || []).some((d) => (d.type === 'message' && (d.text || d.voice)) || (d.type === 'conditional_effect' && (voiced(d.then) || voiced(d.else))));
        // an at_voice beat (a sound on a word mid-line) carries the line before it through (keep_voice): look past it
        let k = i - 1;
        while (k > 0 && e.beats[k].at_voice != null && !voiced(e.beats[k].effects)) k--;
        if (b.after_voice && i > 0 && !voiced(e.beats[k].effects))
          warnings.push(`${ctx}: sequence beat #${i + 1} waits for a line (after_voice), but beat #${k + 1} says none, so it runs at once`);
      });
      if (typeof e.in_view === 'string' && !viewIds.has(e.in_view)) errors.push(`${ctx}: sequence in_view names unknown view "${e.in_view}"`);
    }
    conds(e.when, ctx); effs(e.then, ctx); effs(e.else, ctx); effs(e.effects, ctx);
    for (const b of e.beats || []) effs(b.effects, ctx);
    if (e.type === 'play_pose') (e.steps || []).forEach((st, j) => {
      effs(st?.effects, `${ctx} play_pose step #${j + 1}`);
      if (st?.at_frame != null && !st.effects?.length) warnings.push(`${ctx} play_pose step #${j + 1}: at_frame without effects does nothing`);
    });
    for (const ch of e.choices || []) { conds(ch.when, ctx); effs(ch.then, ctx); }
  }
}
const asset = (p, ctx) => { if (p && !existsSync(join(dir, p))) errors.push(`${ctx}: missing file ${p}`); };
// talk_overlay (sprite sets and object sprites): the file, its shapes and size, one anchor per frame/column, patches inside the frame
const pngSize = (p) => { try { const b = readFileSync(join(dir, p)); return b.toString('ascii', 12, 16) === 'IHDR' ? [b.readUInt32BE(16), b.readUInt32BE(20)] : null; } catch { return null; } };
// A sprite sheet's picture against its declared frames (frame_width x columns, frame_height x rows): a sheet rebuilt
// with a frame more or less than the JSON says plays sliced frames, and nothing else would notice. An error when a
// frame cut from the picture (its width / columns, its height / rows) is more than a pixel off the declared frame.
function checkSheet(sp, ctx, fallback = {}) {
  if (!sp?.file || !/\.png$/i.test(sp.file)) return;
  const fw = sp.frame_width ?? fallback.frame_width, fh = sp.frame_height ?? fallback.frame_height;
  if (!(fw > 0 && fh > 0)) return;
  const size = pngSize(sp.file);
  if (!size) return;
  const cols = sp.columns || 1, rows = sp.rows || 1;
  if (Math.abs(size[0] / cols - fw) > 1 || Math.abs(size[1] / rows - fh) > 1)
    errors.push(`${ctx}: ${sp.file} is ${size[0]}x${size[1]}, but ${cols} column(s) x ${rows} row(s) of ${fw}x${fh} frames is ${fw * cols}x${fh * rows}: every frame plays sliced (set frame_width/frame_height, columns and rows from the sheet the art script wrote)`);
  // its talking sheet (sprite.talk): the same columns and frame size, one row per mouth shape
  if (sp.talk?.file && /\.png$/i.test(sp.talk.file)) {
    asset(sp.talk.file, `${ctx}.talk`);
    const ts = pngSize(sp.talk.file), tr = sp.talk.rows || 1;
    if (ts && (Math.abs(ts[0] / cols - fw) > 1 || Math.abs(ts[1] / tr - fh) > 1))
      errors.push(`${ctx}.talk: ${sp.talk.file} is ${ts[0]}x${ts[1]}, but ${cols} column(s) x ${tr} row(s) of ${fw}x${fh} frames is ${fw * cols}x${fh * tr} (a talking sheet has the sprite's columns and frame size, one row per mouth shape)`);
  }
  checkSidecar(sp, ctx);
}
// sizes (ADVENTURE_SCHEMA → Size and perspective): each drawn size of a sheet. A size with its own file is a sheet
// like any other (same columns and rows); one without a file draws the base sheet at scale x size, which in a
// pixel-art game only stays crisp at a whole size (2, 3, …).
function checkSizes(sp, ctx, fallback = {}) {
  if (sp?.sizes == null) return;
  if (!Array.isArray(sp.sizes)) { errors.push(`${ctx}.sizes: must be a list of { size, file?, frame_width?, frame_height?, scale? }`); return; }
  const pixel = !!s.setting?.pixel_art;
  sp.sizes.forEach((z, i) => {
    const c = `${ctx}.sizes[${i}]`;
    if (!(z?.size > 0)) { errors.push(`${c}: "size" must be a positive number (1 is the sheet as drawn)`); return; }
    if (z.file) {
      asset(z.file, c);
      checkSheet({ ...sp, file: z.file, frame_width: z.frame_width ?? sp.frame_width ?? fallback.frame_width, frame_height: z.frame_height ?? sp.frame_height ?? fallback.frame_height, talk: undefined }, c, fallback);
    } else if (pixel && Math.abs(z.size - Math.round(z.size)) > 0.01) {
      errors.push(`${c}: size ${z.size} with no file of its own would draw the sheet at a fraction of its pixels in a pixel-art game: give it its own drawn file, or use a whole size`);
    }
  });
}
// The sheet's sidecar (sprites/<name>.json beside sprites/<name>.png, written by advkit.sprites.save_sheet or
// run_sheet): the art script's own numbers. A sprite block that says otherwise was copied by hand and has drifted.
function checkSidecar(sp, ctx) {
  const side = sp.file.replace(/\.png$/i, '.json');
  if (!existsSync(join(dir, side))) return;
  let m;
  try { m = JSON.parse(readFileSync(join(dir, side), 'utf8')); } catch { return; }
  if (!m || typeof m !== 'object' || Array.isArray(m) || (m.file && m.file !== sp.file)) return;
  const off = ['frame_width', 'frame_height', 'columns', 'rows'].filter((k) => typeof m[k] === 'number' && (sp[k] ?? (k === 'columns' || k === 'rows' ? 1 : undefined)) !== m[k]);
  if (off.length) warnings.push(`${ctx}: ${off.map((k) => `${k} ${sp[k] ?? 'unset'}`).join(', ')}, but its sidecar ${side} says ${off.map((k) => `${k} ${m[k]}`).join(', ')}: build the block from the sidecar (advkit.adventure.sheet), never from numbers copied off a script's output`);
}
function checkTalkOverlay(t, base, ctx) {
  if (!t) return;
  ctx = `${ctx}.talk_overlay`;
  if (!t.file) { errors.push(`${ctx}: no file`); return; }
  asset(t.file, ctx);
  const cols = base.columns || 1, rows = base.rows || 1, n = cols * rows;
  if (!(t.shapes >= 1)) errors.push(`${ctx}: "shapes" must be at least 1 (rows of the overlay sheet, closed to wide open)`);
  if (!(t.frame_width > 0 && t.frame_height > 0)) { errors.push(`${ctx}: frame_width and frame_height must be positive`); return; }
  const oc = t.columns ?? 1;
  if (![1, cols, n].includes(oc)) errors.push(`${ctx}: columns ${oc} must be 1, the sprite's columns (${cols}) or columns x rows (${n})`);
  const an = t.anchor || [];
  if (![1, cols, n].includes(an.length)) errors.push(`${ctx}: ${an.length} anchors; give 1, one per column (${cols}) or one per frame (${n})`);
  an.forEach((a, i) => {
    if (!Array.isArray(a) || a.length !== 2 || a.some((v) => typeof v !== 'number')) { errors.push(`${ctx}: anchor #${i} must be [x, y]`); return; }
    if (base.frame_width && base.frame_height && (a[0] < 0 || a[1] < 0 || a[0] + t.frame_width > base.frame_width || a[1] + t.frame_height > base.frame_height))
      warnings.push(`${ctx}: anchor #${i} [${a}] puts the ${t.frame_width}x${t.frame_height} patch outside the ${base.frame_width}x${base.frame_height} frame`);
  });
  const size = /\.png$/i.test(t.file) ? pngSize(t.file) : null;
  if (size && (size[0] < oc * t.frame_width || size[1] < t.shapes * t.frame_height))
    errors.push(`${ctx}: ${t.file} is ${size[0]}x${size[1]}, smaller than ${oc} x ${t.shapes} patches of ${t.frame_width}x${t.frame_height}`);
}

// Meters, cycles, pursuers, player actions (ADVENTURE_SCHEMA: Meters ... Rhythm widget)
for (const m of s.meters || []) {
  const ctx = `meter ${m.id}`;
  if (typeof m.max !== 'number' || m.max <= 0) errors.push(`${ctx}: "max" must be a positive number`);
  conds(m.active_when, ctx); conds(m.visible_when, ctx); effs(m.on_empty, ctx + ' on_empty');
  for (const w of m.warnings || []) { if (typeof w.at !== 'number') errors.push(`${ctx}: a warning has no numeric "at"`); if (w.sound && !s.setting.sounds?.[w.sound]) asset(w.sound, ctx); }
  if (m.cost_per_move && !m.on_empty?.length) warnings.push(`${ctx}: costs per move but has no on_empty (running out does nothing)`);
}
for (const c of s.cycles || []) {
  const ctx = `cycle ${c.id}`;
  if (!c.phases?.length) errors.push(`${ctx}: no phases`);
  for (const ph of c.phases || []) if (!(ph.seconds > 0)) errors.push(`${ctx} phase ${ph.id}: "seconds" must be > 0`);
  for (const v of c.views || []) if (!viewIds.has(v)) errors.push(`${ctx}: unknown view "${v}"`);
  conds(c.when, ctx);
}
for (const p of s.pursuers || []) {
  const ctx = `pursuer ${p.id}`;
  for (const v of [...(p.zone || []), ...(p.strike_views || [])]) if (!viewIds.has(v)) errors.push(`${ctx}: unknown view "${v}"`);
  for (const v of p.strike_views || []) if (!(p.zone || []).includes(v)) errors.push(`${ctx}: strike view "${v}" is outside its zone`);
  if (!p.on_strike?.length) errors.push(`${ctx}: no on_strike`);
  if (!p.hum_message && !p.hum_sound) warnings.push(`${ctx}: no hum_message or hum_sound: the player gets no warning before it strikes`);
  conds(p.when, ctx); effs(p.on_strike, ctx + ' on_strike');
}
for (const a of s.setting?.actions || []) { conds(a.when, `action ${a.id}`); effs(a.effects, `action ${a.id}`); }
for (const v of s.views) {
  if (v.on_enter) effs(v.on_enter, `view ${v.id} on_enter`);
  for (const id of v.objects || []) {
    const o = s.objects.find((x) => x.id === id);
    if (o?.screen_feed) {
      if (!viewIds.has(o.screen_feed.view)) errors.push(`object ${id}: screen_feed on unknown view "${o.screen_feed.view}"`);
      conds(o.screen_feed.when, `object ${id} screen_feed`);
      asset(o.screen_feed.power_on?.static?.file, `object ${id} screen_feed power_on static`);
    }
    if (o?.sprite?.sync_cycle && !cycleIds.has(o.sprite.sync_cycle)) errors.push(`object ${id}: sprite.sync_cycle on unknown cycle "${o.sprite.sync_cycle}"`);
    for (const f of o?.sprite?.frame_when || []) { conds(f.when, `object ${id} frame_when`); if (f.frame >= (o.sprite.columns || 1)) errors.push(`object ${id}: frame_when frame ${f.frame} is past the sheet's last column`); }
  }
}
for (const w of s.puzzle_widgets || []) if (w.widget_type === 'rhythm') {
  const ph = w.config?.phrases;
  if (!Array.isArray(ph) || !ph.length || ph.some((p) => !/^[LS]+$/.test(p))) errors.push(`widget ${w.id}: rhythm "phrases" must be strings of L and S`);
  for (const x of w.config?.extra_phrases || []) { if (!/^[LS]+$/.test(x.pattern || '')) errors.push(`widget ${w.id}: extra phrase "${x.pattern}" must be L and S`); conds(x.when, `widget ${w.id}`); }
}

// Intro cinematic and cutscenes: every file exists, lights are complete, sprites have frames, lines have text
const cinematics = [['intro', s.setting?.intro_scenes || []], ...Object.entries(s.setting?.cutscenes || {}).map(([id, scs]) => [`cutscene ${id}`, scs])];
for (const [what, scenes] of cinematics) scenes.forEach((sc, i) => {
  const ctx = `${what} scene #${i + 1}`;
  asset(sc.background, ctx); asset(sc.sound, ctx); asset(sc.loop, ctx); if (sc.music) asset(sc.music, ctx);
  if (sc.feed) {
    if (!sc.feed.view || !s.views.some((v) => v.id === sc.feed.view)) errors.push(`${ctx}: feed shows unknown view "${sc.feed.view}"`);
    if (what === 'intro') warnings.push(`${ctx}: a feed in the intro shows the room before the game has started (its sprites as at the start); it is meant for cutscenes`);
    if (sc.background) warnings.push(`${ctx}: has both a background and a feed: the background covers the feed`);
  }
  const nLines = (sc.lines || []).length;
  const cueOk = (c, where) => {
    if (c == null || c === 'start' || c === 'end') return;
    const m = /^line:(\d+)$/.exec(c);
    if (!m) errors.push(`${ctx} ${where}: cue "${c}" must be "start", "end" or "line:N"`);
    else if (+m[1] < 1 || +m[1] > nLines) errors.push(`${ctx} ${where}: cue "${c}" but the scene has ${nLines} line(s)`);
  };
  (sc.sounds || []).forEach((snd, j) => { asset(snd.file, `${ctx} sound #${j + 1}`); cueOk(snd.cue, `sound #${j + 1}`); });
  (sc.effects || []).forEach((e, j) => { cueOk(e.cue, `effect #${j + 1}`); if (e.type === 'backdrop') asset(e.image, `${ctx} effect #${j + 1} backdrop`); });
  (sc.sprites || []).forEach((sp, j) => { cueOk(sp.cue, `sprite #${j + 1}`); cueOk(sp.until_cue, `sprite #${j + 1} until_cue`); });
  (sc.lines || []).forEach((l, j) => {
    if (!l.text) errors.push(`${ctx} line #${j + 1}: no text`);
    asset(l.voice, `${ctx} line #${j + 1}`);
  });
  (sc.sprites || []).forEach((sp, j) => {
    asset(sp.file, `${ctx} sprite #${j + 1}`);
    for (const k of ['frame_width', 'frame_height', 'columns', 'frame_rate', 'scale']) if (typeof sp[k] !== 'number') errors.push(`${ctx} sprite #${j + 1}: missing numeric "${k}"`);
    if (!Array.isArray(sp.at) || sp.at.length !== 2) errors.push(`${ctx} sprite #${j + 1}: "at" must be [x, y]`);
    checkSheet(sp, `${ctx} sprite #${j + 1}`);
    checkSizes(sp, `${ctx} sprite #${j + 1}`);
    if (sp.size != null && !(sp.size > 0)) errors.push(`${ctx} sprite #${j + 1}: "size" must be a positive number`);
    if (sp.move?.size != null && !(sp.move.size > 0)) errors.push(`${ctx} sprite #${j + 1}: move.size must be a positive number`);
    (sp.frames || []).forEach(f => { if (f >= sp.columns) errors.push(`${ctx} sprite #${j + 1}: frame ${f} is past column ${sp.columns - 1}`); });
  });
  (sc.ambient_lighting?.lights || []).forEach((l, j) => {
    for (const k of ['x', 'y', 'radius', 'pulse_speed', 'pulse_amount', 'alpha']) if (typeof l[k] !== 'number') errors.push(`${ctx}: ambient light #${j + 1} missing numeric "${k}"`);
  });
  if (!sc.background && !(sc.lines || []).length && !sc.title_card && !sc.black && !sc.sound && !(sc.sounds || []).length) warnings.push(`${ctx}: no background and no lines (an empty, silent black screen; mark a deliberate pause with "black": true)`);
});

if (!viewIds.has(s.setting?.initial_view)) errors.push(`setting.initial_view "${s.setting?.initial_view}" is not a view`);
// A prologue starts in its own view and must end with a play_cutscene that wakes the player
if (s.setting?.prologue) {
  if (!viewIds.has(s.setting.prologue.view)) errors.push(`setting.prologue.view "${s.setting.prologue.view}" is not a view`);
  if (!JSON.stringify(s).includes('"wake":true')) warnings.push('setting.prologue: no play_cutscene with "wake": true, so the prologue never ends (only Skip intro leaves it)');
}
(s.setting?.tutorial?.steps || []).forEach((st, i) => {
  conds(st.when, `tutorial tip #${i + 1}`);
  if (st.prologue && !['only', 'if_skipped'].includes(st.prologue)) errors.push(`tutorial tip #${i + 1}: prologue must be "only" or "if_skipped"`);
  if (st.prologue && !s.setting?.prologue) warnings.push(`tutorial tip #${i + 1}: marked prologue "${st.prologue}" but the adventure has no setting.prologue`);
});
// object.visible_with / visible_when: derived visibility follows a real object, and show/hide on it does nothing
for (const o of s.objects) {
  if (o.visible_with !== undefined && !objIds.has(o.visible_with)) errors.push(`object ${o.id}: visible_with unknown object "${o.visible_with}"`);
  if (o.visible_when) conds(o.visible_when, `object ${o.id} visible_when`);
}
// setting.speakers: each portrait's picture, and each variant's conditions
for (const [who, d] of Object.entries(s.setting?.speakers || {})) {
  for (const p of [d?.portrait, ...(d?.variants || []).map((x) => x.portrait)]) if (p) asset(typeof p === 'string' ? p : p.image, `setting.speakers.${who}`);
  (d?.variants || []).forEach((x, i) => conds(x.when, `setting.speakers.${who} variant #${i + 1}`));
}
for (const v of scopeViews) {
  for (const o of v.objects) if (!objIds.has(o)) errors.push(`view ${v.id}: lists unknown object "${o}"`);
  asset(v.background_file, `view ${v.id}`);
  if (v.cctv) {
    if (!(v.cctv.cameras || []).length) errors.push(`view ${v.id}: cctv has no cameras`);
    for (const c of v.cctv.cameras || []) if (!viewIds.has(c.view)) errors.push(`view ${v.id}: cctv camera on unknown view "${c.view}"`);
    asset(v.cctv.overlay, `view ${v.id} cctv overlay`);
    asset(v.cctv.static?.file, `view ${v.id} cctv static`);
    if (v.cctv.camera_flag && !(v.cctv.camera_flag in (s.flags || {}))) warnings.push(`view ${v.id}: cctv camera_flag "${v.cctv.camera_flag}" is not in flags`);
  }
  (v.ambient_lighting?.lights || []).forEach((l, i) => {
    for (const k of ['x', 'y', 'radius', 'pulse_speed', 'pulse_amount', 'alpha']) if (typeof l[k] !== 'number') errors.push(`view ${v.id}: ambient light #${i} missing numeric "${k}"`);
  });
  for (const h of v.hints || []) {
    conds(h.when, `view ${v.id} hint`);
    if (h.voice) asset(h.voice, `view ${v.id} hint voice`);              // ViewHint.voice / nudge_voice: a spoken hint
    if (h.nudge_voice) asset(h.nudge_voice, `view ${v.id} hint nudge_voice`);
  }
  (v.hints || []).forEach((h, i, hs) => {
    const unconditional = !h.when || h.when.length === 0;
    if (unconditional && hs.slice(0, i).some(x => x.when && x.when.length)) warnings.push(`view ${v.id}: unconditional hint #${i} comes after conditional ones; the engine shows the LAST matching hint, so it masks them. Move it first.`);
  });
}
for (const o of s.objects) {
  if (!scopeObjs.has(o.id)) continue;
  const { x, y } = o.position || {}; const { width: w, height: h } = o.size || {};
  if (o.sprite) {
    asset(o.sprite.file, `object ${o.id} sprite`);
    checkSheet(o.sprite, `object ${o.id} sprite`);
    checkSizes(o.sprite, `object ${o.id} sprite`);
    // frame_sounds: a frame the sheet has, a sound that exists (a setting.sounds key or a file)
    for (const [f, snd] of Object.entries(o.sprite.frame_sounds || {})) {
      const n = (o.sprite.columns || 1);
      if (!/^\d+$/.test(f) || +f >= n) errors.push(`object ${o.id} sprite frame_sounds: frame "${f}" is not one of its ${n} frames (0-${n - 1})`);
      if (!s.setting?.sounds?.[snd]) asset(snd, `object ${o.id} sprite frame_sounds["${f}"] (not a setting.sounds key either)`);
    }
    checkTalkOverlay(o.sprite.talk_overlay, o.sprite, `object ${o.id} sprite`);
    if (x < 0 || x > 960 || y < 0 || y > 720) warnings.push(`object ${o.id}: sprite anchor (${x},${y}) outside 960x720`);
  } else if (x < 0 || y < 0 || x + w > 960 || y + h > 720) warnings.push(`object ${o.id}: hotspot (${x},${y}) ${w}x${h} exceeds 960x720`);
  // object.enter / object.leave: a creature coming in and going off (presentation only; tools/lint/comings.mjs)
  if (o.enter !== undefined || o.leave !== undefined) {
    const c = comings.checkObject(o, (sp, ctx) => { asset(sp.file, ctx); checkSheet(sp, ctx); },
      (id) => s.objects.find((x) => x.id === id),
      (a, b) => (s.views || []).some((v) => (v.objects || []).includes(a) && (v.objects || []).includes(b)));
    errors.push(...c.errors); warnings.push(...c.warnings);
    if (Array.isArray(o.enter?.when)) conds(o.enter.when, `object ${o.id} enter when`);
  }
  // a hiding pose's way out (exit_steps): sprite objects in the pose's rooms, each with its seconds and an optional sound
  (o.exit_steps || []).forEach((st, i) => {
    const ctx = `object ${o.id} exit_steps #${i + 1}`;
    const so = s.objects.find((x) => x.id === st.object);
    if (!so) { errors.push(`${ctx}: unknown object "${st.object}"`); return; }
    if (!(st.seconds > 0)) errors.push(`${ctx}: needs "seconds" above 0`);
    if (!so.sprite) warnings.push(`${ctx}: "${st.object}" has no sprite, so the step is skipped`);
    const rooms = s.views.filter((v) => (v.objects || []).includes(o.id));
    const missing = rooms.filter((v) => !(v.objects || []).includes(st.object)).map((v) => v.id);
    if (missing.length) warnings.push(`${ctx}: "${st.object}" is not in ${missing.join(', ')} (where ${o.id} shows), so the step is skipped there`);
    if (st.sound && !s.setting?.sounds?.[st.sound]) asset(st.sound, `${ctx} sound`);
  });
  for (const it of o.interactions || []) {
    const ctx = `object ${where(o.id, it)}`;
    if (it.verb === 'use_item' && !it.item) errors.push(`object ${o.id}: use_item interaction has no "item" — it can never match`);
    if (it.verb === 'use_item') { checkItem(it.item, `object ${o.id} [use_item]`); required.add(it.item); }
    conds(it.when, ctx); effs(it.then, ctx);
  }
}
for (const it of s.items) {
  asset(it.icon_file, `item ${it.id} icon`);
  for (const x of it.examine || []) { conds(x.when, `item ${it.id}`); effs(x.then, `item ${it.id}`); }
}
for (const w of s.puzzle_widgets || []) {
  const ctx = `widget ${w.id}`;
  if (prefix && !openedWidgets.has(w.id) && !(w.view || '').startsWith(prefix)) continue;
  for (const k of ['on_solve', 'on_fail', 'on_max_fail']) effs(w[k], ctx);
  if (w.presentation === 'overlay' && w.widget_type === 'keypad') {
    const keys = (w.config?.keys || []).map(k => (typeof k === 'string' ? { value: k } : k));
    const values = new Set(keys.map(k => k.value));
    const sol = typeof w.config?.solution === 'string' ? w.config.solution.split('') : (w.config?.solution || []).map(String);
    if (!sol.length) errors.push(`${ctx}: keypad has no solution`);
    for (const v of sol) if (!values.has(v)) errors.push(`${ctx}: solution value "${v}" is not one of the keys`);
    if (w.config?.code_length && w.config.code_length !== sol.length) errors.push(`${ctx}: code_length ${w.config.code_length} != solution length ${sol.length}`);
    // two keys may share a value (two yellows that both count as yellow) when they look different: a colour or an image each
    const looks = keys.map(k => k.color || k.image || k.label || k.value);
    if (values.size !== keys.length && (keys.some(k => !k.color && !k.image) || new Set(looks).size !== keys.length)) errors.push(`${ctx}: duplicate key values (allowed only when each key has its own color or image)`);
    for (const k of keys) asset(k.image, `${ctx} key ${k.value}`);
  }
}
for (const c of s.combinations || []) {
  const ctx = `combination ${c.items.join('+')}`;
  c.items.forEach(i => { checkItem(i, ctx); required.add(i); }); checkItem(c.result, ctx); granted.add(c.result); conds(c.conditions, ctx);
}
for (const [k, p] of Object.entries(s.setting?.sounds || {})) asset(p, `setting.sounds.${k}`);
// voiced catch-all lines (setting/view/object fallbacks entries {text, voice}) and a voiced item tip
{
  const fbVoices = (fb, ctx) => {
    const walkFb = (p, c) => Array.isArray(p)
      ? p.forEach((l, i) => { if (l && typeof l === 'object') { if (!l.text) errors.push(`${c}[${i}]: a {text, voice} entry has no text`); if (l.voice) { asset(l.voice, `${c}[${i}] voice`); if (/\{(object|item|a|b)\}/.test(l.text || '')) warnings.push(`${c}[${i}]: a voiced fallback fills in {object}/{item}, but its take says fixed words: write the words out or drop the voice`); } } })
      : p && typeof p === 'object' && Object.entries(p).forEach(([k, q]) => walkFb(q, `${c}.${k}`));
    walkFb(fb, ctx);
  };
  fbVoices(s.setting?.fallbacks, 'setting.fallbacks');
  for (const v of s.views || []) { fbVoices(v.fallbacks, `view ${v.id} fallbacks`); for (const o of v.objects || []) if (o && typeof o === 'object') fbVoices(o.fallbacks, `object ${o.id} fallbacks`); }
  for (const o of s.objects || []) fbVoices(o.fallbacks, `object ${o.id} fallbacks`);
  const tip = s.setting?.item_tip;
  if (tip && typeof tip === 'object' && tip.voice) asset(tip.voice, 'setting.item_tip voice');
}
const ambient = s.setting?.ambient_audio; (Array.isArray(ambient) ? ambient : ambient ? [ambient] : []).forEach(p => asset(p, 'setting.ambient_audio'));
if (s.character) for (const [k, ss] of Object.entries(s.character.sprite_sets || {})) {
  asset(ss.file, `character.sprite_sets.${k}`);
  checkSheet(ss, `character.sprite_sets.${k}`, s.character);
  checkSizes(ss, `character.sprite_sets.${k}`, s.character);
  checkTalkOverlay(ss.talk_overlay, { columns: ss.columns, rows: ss.rows, frame_width: ss.frame_width ?? s.character.frame_width, frame_height: ss.frame_height ?? s.character.frame_height }, `character.sprite_sets.${k}`);
}
// tether.anchor: a named point some sprite set gives per frame (sprite set `anchors`); none does, and the line only
// ever clips on at `attach`
for (const v of s.views || []) {
  const a = v.character?.tether?.anchor;
  if (a && !Object.values(s.character?.sprite_sets || {}).some((ss) => ss.anchors?.[a])) {
    warnings.push(`view ${v.id}: character.tether.anchor "${a}" is a point no sprite set gives (sprite set anchors); the line clips on at attach`);
  }
}

// Grants and sets are read from the WHOLE adventure, whatever the scope: an item granted or a flag set only in a view
// --views/--exclude leaves out still exists for the views in scope (only the reports are scoped).
{
  const walkAll = (x) => {
    if (Array.isArray(x)) { x.forEach(walkAll); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'add_item' && typeof x.item === 'string') granted.add(x.item);
    if (x.type === 'transform_item' && typeof x.into === 'string') granted.add(x.into);
    if (x.type === 'set_flag' && typeof x.flag === 'string') flagsSet.add(x.flag);
    Object.values(x).forEach(walkAll);
  };
  walkAll(s);
}
const scopedItemRefs = new Set();
for (const o of s.objects) if (scopeObjs.has(o.id)) for (const it of o.interactions || []) if (it.item) scopedItemRefs.add(it.item);
for (const i of required) if (scopedItemRefs.has(i) && !granted.has(i)) warnings.push(`item "${i}" is required somewhere but nothing grants it`);
// events: their effects set flags and show/hide objects; their triggers read flags
for (const ev of s.events || []) { effs(ev.effects, `event ${ev.id}`); if (ev.trigger && ev.trigger.type !== 'timer') conds([ev.trigger], `event ${ev.id}`); }
// an event's trigger is ONE condition (all_of for several); the engine passes a type it doesn't know, so a trigger
// such as {"type": "condition", "conditions": [...]} fires the event on the first action
{
  const condTypes = new Set(loadSchemaKeys()?.kinds?.condition?.types || []);
  const walk = (c, ctx) => {
    if (!c || typeof c !== 'object') return;
    if (c.type !== 'timer' && condTypes.size && !condTypes.has(c.type)) errors.push(`${ctx}: trigger has unknown condition type "${c.type}", which the engine treats as always true, so the event fires on the first action (a trigger is one condition: use all_of for several)`);
    for (const x of c.conditions || []) walk(x, ctx);
  };
  for (const ev of s.events || []) if (ev.trigger) walk(ev.trigger, `event ${ev.id}`);
}
[].concat(s.setting?.dev_skip ?? []).forEach((d, i) => effs(d.effects, `setting.dev_skip[${i}]`));
// passwords (setting.passwords): their states and reveal conditions name real things; the codes can be typed and told
// apart (tools/lint/passwords.mjs); the warnings are in the lint pass below
(Array.isArray(s.setting?.passwords) ? s.setting.passwords : []).forEach((p, i) => {
  effs(p?.effects, `setting.passwords[${i}]`); conds(p?.reveal_when, `setting.passwords[${i}] reveal_when`);
});
for (const e of passwordLint.errors(s)) errors.push(e);
{ const pa = s.setting?.pixel_art;   // pixel-art rendering: the picture's size in game pixels
  if (pa && !(pa.width > 0 && pa.height > 0)) errors.push('setting.pixel_art needs a positive "width" and "height" (the picture in game pixels, e.g. 480 x 270)');
  if (pa?.integer_scale && !['auto', 'always', 'never'].includes(pa.integer_scale)) errors.push(`setting.pixel_art.integer_scale "${pa.integer_scale}" must be "auto", "always" or "never"`); }
{ const ml = s.setting?.subtitle_max_lines;   // full-screen subtitle cap
  if (ml !== undefined && !(Number.isInteger(ml) && ml >= 1)) errors.push(`setting.subtitle_max_lines must be a whole number of 1 or more (got ${JSON.stringify(ml)})`); }
// setting.dev_skip (testing shortcuts) is fine to keep: only ?dev shows it, and pack-adventure.mjs leaves it out of the package
// patrols: rooms exist, legs make sense, sounds and sprites exist, and you're warned before each leg
for (const p of s.patrols || []) {
  const ctx = `patrol ${p.id}`;
  if (!(p.period > 0)) errors.push(`${ctx}: "period" must be a positive number of seconds`);
  if (!p.stops?.length) errors.push(`${ctx}: no stops`);
  const snd = (k, f) => { if (k && !(s.setting?.sounds || {})[k]) asset(k, `${ctx} ${f}`); };
  snd(p.warn_sound, 'warn_sound'); snd(p.enter_sound, 'enter_sound');
  if (p.sprite) asset(p.sprite.file, `${ctx} sprite`);
  if (!p.on_caught?.length) warnings.push(`${ctx}: no on_caught effects, so it never catches anyone`);
  effs(p.on_caught, ctx); conds(p.when, ctx);
  (p.stops || []).forEach((st, i) => {
    const sc = `${ctx} stop #${i + 1}`;
    for (const v of st.views || []) if (!viewIds.has(v)) errors.push(`${sc}: unknown view "${v}"`);
    if (!(st.leave > st.enter)) errors.push(`${sc}: "leave" must be after "enter"`);
    if (st.leave > p.period) errors.push(`${sc}: leaves at ${st.leave}s, after the next sweep starts (period ${p.period}s)`);
    if (!st.sense && !st.warn_message && !p.warn_message && !p.warn_sound) warnings.push(`${sc}: no warning (warn_message or warn_sound): the player can't hear it coming`);
    conds(st.safe_when, sc);
    for (const q of st.path || []) if (!Array.isArray(q) || q.length !== 2) errors.push(`${sc}: path points must be [x, y]`);
  });
}
for (const v of s.views || []) for (const wa of [v.walk_area, ...(v.walk_area_variants || []).map(x => x.walk_area)])
  for (const z of wa?.zones || []) if (typeof z.flag === 'string') flagsSet.add(z.flag);   // a floor zone sets its flag
for (const [f, ctx] of flagsRead) if (!flagsSet.has(f)) warnings.push(`flag "${f}" is read (${ctx}) but never set or initialised`);
// declared flags nothing reads (dead weight), anywhere in the file: one warning listing them
{
  const readAnywhere = new Set();
  const walk = (x) => {
    if (Array.isArray(x)) { x.forEach(walk); return; }
    if (x && typeof x === 'object') {
      if ((x.type === 'flag_is' || x.type === 'flag_not') && typeof x.flag === 'string') readAnywhere.add(x.flag);
      for (const k of ['camera_flag', 'silent_flag']) if (typeof x[k] === 'string') readAnywhere.add(x[k]);   // read by field
      Object.values(x).forEach(walk);
    }
  };
  walk(s);
  for (const m of JSON.stringify(s).matchAll(/\{flag:([A-Za-z0-9_]+)\}/g)) readAnywhere.add(m[1]);     // {flag:x} in a text
  const dead = Object.keys(s.flags || {}).filter((f) => !readAnywhere.has(f));
  if (dead.length) warnings.push(`${dead.length} declared flag(s) that no condition reads (delete them from "flags"): ${dead.slice(0, 12).join(', ')}${dead.length > 12 ? ', ...' : ''}`);
}
// a view's character placement may name the object that stands for him (clicking him); it must exist
for (const v of scopeViews) if (v.character?.object_id && !objIds.has(v.character.object_id))
  warnings.push(`view ${v.id}: character.object_id "${v.character.object_id}" names no object (leave it out, or declare the object)`);

// ---- first-try checks (the AI Agent persona's list): voices, chains, pixel art, patrols, audience, showcase ----
// Every effect list in the file, with a context: a generic walk (lists of objects that carry a "type"), so nothing
// (dialogue choices, dev skips, events, sequences) is missed.
const CONDITION_LIKE = new Set(['flag_is', 'flag_not', 'object_state', 'has_item', 'not_has_item', 'item_count', 'view_is', 'not_in_view',
  'phase_is', 'is_hiding', 'not_hiding', 'object_visible', 'object_hidden', 'noise_above', 'noise_below', 'time_after', 'time_before', 'widget_solved', 'meter_below',
  'meter_above', 'cycle_is', 'patrol_near', 'patrol_active', 'pursuer_near', 'checkpoint_is', 'killer_is', 'all_of', 'any_of', 'timer']);
const STATE_EFFECTS = new Set(['set_flag', 'set_state', 'add_item', 'remove_item', 'transform_item', 'show_object', 'hide_object', 'move_object',
  'add_score', 'advance_phase', 'equip_item', 'unequip_item', 'set_checkpoint', 'meter_set', 'meter_add', 'meter_transfer']);
const effectLists = [];
(function collect(x, ctx) {
  if (Array.isArray(x)) {
    if (x.length && x.every((e) => e && typeof e === 'object' && !Array.isArray(e)) && x.some((e) => typeof e.type === 'string' && !CONDITION_LIKE.has(e.type))) effectLists.push([x, ctx]);
    x.forEach((e, i) => collect(e, e && e.id ? `${ctx} ${e.id}` : ctx));
  } else if (x && typeof x === 'object') {
    for (const [k, v] of Object.entries(x)) if (!['when', 'conditions', 'safe_when', 'requires', 'done_when', 'trigger', 'active_when', 'visible_when'].includes(k)) collect(v, x.id && k !== 'id' ? `${ctx ? ctx + ' › ' : ''}${x.id}` : ctx);
  }
})(s, '');
function deepTypes(es, out = []) {   // effect types anywhere inside a list (branches, delays, beats, choices)
  for (const e of es || []) {
    if (!e || typeof e !== 'object') continue;
    if (e.type) out.push(e);
    for (const k of ['then', 'else', 'effects']) if (Array.isArray(e[k])) deepTypes(e[k], out);
    for (const b of e.beats || []) deepTypes(b.effects, out);
    for (const st of e.steps || []) deepTypes(st?.effects, out);
    for (const ch of e.choices || []) deepTypes(ch.then, out);
  }
  return out;
}
// (a) a chained delay or an in_view sequence is dropped when the player leaves the room: only words belong in it.
// A dialogue's choices are not counted: they only run when the player picks one, so dropping the dialogue loses
// nothing (the conversation is offered again), which is exactly what an in_view conversation should do.
{
  const deeds = (es, out = []) => {
    for (const e of es || []) {
      if (!e || typeof e !== 'object') continue;
      out.push(e);
      for (const k of ['then', 'else', 'effects']) if (Array.isArray(e[k])) deeds(e[k], out);
      for (const b of e.beats || []) deeds(b.effects, out);
    }
    return out;
  };
  const bad = new Map();
  for (const [list, ctx] of effectLists) for (const e of list) {
    const lost = e.type === 'delay_then' && e.chain ? deeds(e.effects)
      : e.type === 'sequence' && e.in_view ? (e.beats || []).slice(1).flatMap((b) => deeds(b.effects)) : [];
    const st = lost.filter((x) => STATE_EFFECTS.has(x.type)).map((x) => `${x.type} ${x.flag || x.item || x.object || x.id || ''}`.trim());
    if (st.length) bad.set(`${ctx || '(root)'} (${e.type === 'sequence' ? 'sequence in_view' : 'delay_then chain'})`, st);
  }
  for (const [ctx, st] of bad) warnings.push(`${ctx}: holds state changes that are lost if the player leaves the room before it runs (${[...new Set(st)].slice(0, 4).join(', ')}). Only words belong in a chained delay or a later sequence beat: run the deeds first (advkit.voice.talk does this).`);
}
// (b) voices: audio/voice/voices.json (advkit.voice.install writes it: exact text -> clip) against the lines
{
  const vmapFile = join(dir, 'audio', 'voice', 'voices.json');
  if (existsSync(vmapFile)) {
    let vmap = {};
    try { vmap = JSON.parse(readFileSync(vmapFile, 'utf8')); } catch { errors.push(`audio/voice/voices.json is not valid JSON`); }
    const byClip = new Map();
    for (const [t, c] of Object.entries(vmap)) { if (!byClip.has(c)) byClip.set(c, []); byClip.get(c).push(t); }
    const norm = (t) => String(t).replace(/[“”"]/g, '"').replace(/\s+/g, ' ').trim();
    const reworded = [], attachable = [];
    // a game_over card may say more than its voice: the clip reads the card's opening words, the rest is read on screen
    // (an epilogue card: the clip may read the reason and one of its parts)
    const line = (text, clip, ctx, head = false, alts = []) => {
      if (typeof text !== 'string') return;
      const same = (t) => [text, ...alts].some((x) => norm(t) === norm(x) || (head && norm(x).startsWith(norm(t) + ' ')));
      if (clip && byClip.has(clip) && !byClip.get(clip).some(same)) reworded.push(`${ctx}: "${text.slice(0, 60)}" plays ${clip}, recorded as "${byClip.get(clip)[0].slice(0, 50)}"`);
      if (!clip && vmap[text]) attachable.push(text);
    };
    (function walk(x, ctx) {
      if (Array.isArray(x)) { x.forEach((v) => walk(v, ctx)); return; }
      if (!x || typeof x !== 'object') return;
      const c = x.id ? `${ctx ? ctx + ' › ' : ''}${x.id}` : ctx;
      if (x.type === 'message') line(x.text, x.voice, c);
      else if (x.type === 'show_dialogue') line(x.prompt, x.voice, `${c} dialogue prompt`);
      else if (x.type === 'random_message') (x.messages || []).forEach((m, i) => line(m, (x.voices || [])[i], `${c} random line #${i + 1}`));
      else if (x.type === 'game_over') {
        // a card voiced through its parts (no voice of its own, a part with one: the engine plays the first shown part's)
        // is not a reason waiting for its take
        // voice_parts: the reason's take reads the reason alone, each part's take reads its part alone; with no
        // take of its own the reason may be read by a part's take with that part (a name the player learned: one
        // joined take per variant, said first)
        if (x.voice_parts) {
          line(x.reason, x.voice, c);
          for (const p of x.epilogue || []) if (p) line(p.text, p.voice, `${c} epilogue part`, false, x.voice ? [] : [`${x.reason} ${p.text}`]);
          for (const [k, v] of Object.entries(x)) if (k !== 'epilogue') walk(v, c);
          return;
        }
        // a narrator's closing part is its own take, said last (the engine's `closing`): read alone
        for (const p of x.epilogue || []) if (p && p.narrator) line(p.text, p.voice, `${c} narrator's closing line`);
        const parts = (x.epilogue || []).filter((p) => p && !p.narrator);
        const viaParts = !x.voice && parts.some((p) => p.voice);
        if (!viaParts) line(x.reason, x.voice, c, true, parts.map((p) => `${x.reason} ${p.text}`));
        // a part's own voice reads the reason with that part (the card's voice when the game_over has none)
        for (const p of parts) if (p.voice) line(`${x.reason} ${p.text}`, p.voice, `${c} epilogue`, true);
        // the card's own voice reads a part that shows only sometimes: on the other cards it says words that aren't
        // there (Blackmarsh's win take said "Preacher won" to a player who called him Abel)
        if (x.voice && byClip.has(x.voice)) for (const p of x.epilogue || []) {
          if (!p || !(p.when || []).length || p.voice) continue;
          if (byClip.get(x.voice).some((t) => norm(t).startsWith(norm(`${x.reason} ${p.text}`))))
          {
            const w = `voice reads a part that shows only sometimes: ${c}: ${x.voice} reads "${String(p.text).slice(0, 40)}", an epilogue part with a "when", so the other cards hear words they don't show. Put the voice on that part (game_over.epilogue[].voice) and record a take for each other variant`;
            if (!warnings.includes(w)) warnings.push(w);
          }
        }
      }
      else if (!x.type && typeof x.text === 'string' && ('nudge' in x || 'voice' in x)) { line(x.text, x.voice, `${c} hint`); line(x.nudge, x.nudge_voice, `${c} hint nudge`); }
      for (const [k, v] of Object.entries(x)) if (!(x.type === 'game_over' && k === 'epilogue')) walk(v, c);
    })(s, '');
    for (const r of reworded) errors.push(`voice says other words: ${r}. The line was reworded after recording: re-record it, or attach voices by exact text (advkit.voice.attach) so it goes unvoiced instead.`);
    if (attachable.length) warnings.push(`${attachable.length} line(s) have a recorded take in audio/voice/voices.json but no "voice" (run advkit.voice.attach in the generator): "${attachable[0].slice(0, 60)}"${attachable.length > 1 ? ', …' : ''}`);
  }
}
// (c) a voiced line cut off by the next voiced line (one clip plays at a time; a new voice stops the last). A line a
// timer brings (delay_then) waits for the line being said, so only lines said in the same moment cut each other off:
// two voiced lines straight in one effect list, or a timed line marked `interrupt: true` (meant to cut; not flagged).
// Timed from one effect list: lines said now and in delay_then children (offsets add up). Needs ffprobe.
{
  const durCache = new Map();
  let ffprobe = true;
  const dur = (clip) => {
    if (!ffprobe) return null;
    if (durCache.has(clip)) return durCache.get(clip);
    const f = join(dir, clip);
    let d = null;
    if (existsSync(f)) {
      const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], { encoding: 'utf8' });
      if (r.error) { ffprobe = false; return null; }
      d = parseFloat(r.stdout) || null;
    }
    durCache.set(clip, d);
    return d;
  };
  const timeline = (es, t0, out) => {
    for (const e of es || []) {
      if (e?.type === 'message' && e.voice) out.push({ t: t0, e });
      if (e?.type === 'delay_then' && typeof e.seconds === 'number') timeline(e.effects, t0 + e.seconds, out);
    }
    return out;
  };
  const seen = new Set(), cut = [];
  for (const [list, ctx] of effectLists) {
    const tl = timeline(list, 0, []);
    if (tl.length < 2) continue;
    tl.sort((a, b) => a.t - b.t);
    for (let i = 1; i < tl.length; i++) {
      const a = tl[i - 1], b = tl[i];
      if (seen.has(b.e)) continue;
      const d = dur(a.e.voice);
      // a delayed line (b.t > 0) waits its turn in the engine; one said straight after the first (b.t === 0) does not
      if (b.t > 0 || b.e.interrupt) continue;
      if (d && b.t < a.t + d - 0.3) { seen.add(b.e); cut.push(`${ctx || '(root)'}: "${String(a.e.text).slice(0, 40)}" (${d.toFixed(1)} s) is cut off at once by "${String(b.e.text).slice(0, 40)}"`); }
    }
  }
  for (const c of cut.slice(0, 12)) warnings.push(`voiced line cut off: ${c}. Two voiced lines said in the same moment: put the second in a delay_then (any delay: a timed line waits for the line being said) or a sequence beat with after_voice.`);
  if (cut.length > 12) warnings.push(`… ${cut.length - 12} more voiced lines cut off by the next line`);
}
// (d) pixel-art games: one pixel size everywhere (ART_GUIDE → Pixel-Art Games)
const imgSize = (p) => {   // [w, h] of a PNG or WebP, read from its header
  try {
    const b = readFileSync(join(dir, p));
    if (b.toString('ascii', 12, 16) === 'IHDR') return [b.readUInt32BE(16), b.readUInt32BE(20)];
    if (b.toString('ascii', 0, 4) === 'RIFF' && b.toString('ascii', 8, 12) === 'WEBP') {
      const kind = b.toString('ascii', 12, 16);
      if (kind === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
      if (kind === 'VP8L') { const n = b.readUInt32LE(21); return [1 + (n & 0x3fff), 1 + ((n >> 14) & 0x3fff)]; }
      if (kind === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
    }
  } catch { /* missing: reported elsewhere */ }
  return null;
};
{
  const pa = s.setting?.pixel_art;
  if (pa?.width > 0 && pa?.height > 0) {
    const unit = 960 / pa.width;   // 960x720 units per game pixel
    const offGrid = [];
    const sc = (scale, ctx) => { const k = unit / (scale ?? 1); if (Math.abs(k - Math.round(k)) > 0.01 || Math.round(k) < 1) offGrid.push(`${ctx} (scale ${scale ?? 1})`); };
    // a size change in pixel art draws one of the hero's drawn sizes (sprite_sets[].sizes), never a resample
    const heroSized = Object.values(s.character?.sprite_sets || {}).some((ss) => Array.isArray(ss.sizes) && ss.sizes.length);
    if (!heroSized) for (const v of s.views) {
      const wa = v.walk_area;
      if (wa?.depth_scale || (wa?.scale != null && wa.scale !== 1)) warnings.push(`view ${v.id}: walk_area ${wa.depth_scale ? 'depth_scale' : 'scale'} in a pixel-art game, but the hero's sprite sets have no "sizes": he stays at one size here (give the sets drawn sizes, ADVENTURE_SCHEMA → Size and perspective)`);
    }
    if (s.character) {
      sc(s.character.scale, 'character');
      for (const [k, ss] of Object.entries(s.character.sprite_sets || {})) if (ss.scale != null) sc(ss.scale, `character.sprite_sets.${k}`);
    }
    for (const o of s.objects) if (o.sprite) sc(o.sprite.scale, `object ${o.id}`);
    if (offGrid.length) warnings.push(`pixel art: ${offGrid.length} sprite(s) whose scale doesn't land a sheet pixel on whole game pixels (${unit} / scale must be a whole number: 2 for game-pixel sheets, 0.5 for 4x sheets): ${offGrid.slice(0, 6).join(', ')}${offGrid.length > 6 ? ', …' : ''}`);
    const badBg = [];
    for (const f of new Set(s.views.map((v) => v.background_file).filter(Boolean))) {
      const z = imgSize(f);
      if (z && (z[0] % pa.width || z[1] % pa.height || z[0] / pa.width !== z[1] / pa.height)) badBg.push(`${f} ${z[0]}x${z[1]}`);
    }
    if (badBg.length) warnings.push(`pixel art: background(s) not a whole multiple of the game's ${pa.width}x${pa.height} pixels (read them on their own grid with advkit.pixgrid, then upscale by a whole number): ${badBg.join(', ')}`);
  }
}
// (e) the lint checks, one module each in tools/lint/ (tests: tools/test/lint.test.mjs): unknown keys and types,
// exits that answer different verbs, a fair hunt, names the hero can't know yet (metadata.lint.reveals), poses that
// don't fit where they play, look ranges (small details without one, big things with one)
for (const w of lint(sScoped, { prefix, file, exclude: excludes, showcase })) warnings.push(w);
// (f) metadata.audience "young": no deaths, one smart click, hints that nudge first (SKILL → Ground Rules 14-15)
if (s.metadata?.audience != null && !['young', 'all'].includes(s.metadata.audience)) errors.push(`metadata.audience "${s.metadata.audience}" must be "young" or "all"`);
if (s.metadata?.audience === 'young') {
  for (const [list, ctx] of effectLists) for (const e of list) if (e.type === 'game_over' && e.result !== 'win' && !/win/i.test(String(e.result ?? ''))) {
    errors.push(`audience "young": ${ctx || '(root)'} ends the game in a death ("${String(e.title || e.reason || '').slice(0, 40)}"). Keep the joke as a gag with a sound and play on (Ground Rule 15).`);
  }
  for (const m of s.meters || []) if ((m.on_empty || []).length && deepTypes(m.on_empty).some((e) => e.type === 'game_over')) errors.push(`audience "young": meter ${m.id} kills when it runs out`);
  if (!s.setting?.simple_verbs) warnings.push('audience "young": turn on setting.simple_verbs (one smart click) and set verb_nudge: false');
  const bare = s.views.flatMap((v) => (v.hints || []).filter((h) => h.when?.length && !h.nudge).map(() => v.id));
  if (bare.length) warnings.push(`audience "young": ${bare.length} conditional hint(s) with no "nudge" (a gentle first press before the answer), in ${[...new Set(bare)].slice(0, 4).join(', ')}`);
  // in a voiced game, every line on the winning route is voiced: a child who can't read follows the voice, and a
  // silent line between spoken ones reads as a bug. The route is the soft-lock search's shortest win with fair keypads
  // (codes only after their clue: metadata.lint.clues), replayed in the real engine (--hint-trail).
  const said = deepTypes(effectLists.map(([l]) => l).flat()).filter((e) => e.type === 'message');
  if (!prefix && said.length && said.filter((m) => m.voice).length / said.length > 0.2) {
    const { mkdtempSync } = await import('fs');
    const { tmpdir } = await import('os');
    const tmp = mkdtempSync(join(tmpdir(), 'route-'));
    const r = spawnSync(process.execPath, ['--max-old-space-size=4000', join(dirname(new URL(import.meta.url).pathname), 'softlock-search.mjs'), file,
      '--goal', 'win', '--hint-trail', join(tmp, 'trail.md'), '--summary-json', join(tmp, 'sum.json'), '--max', '2000000'],
      { encoding: 'utf8', timeout: 120000 });
    let sum = null;
    try { sum = JSON.parse(readFileSync(join(tmp, 'sum.json'), 'utf8')); } catch { /* the search did not finish: no route to check */ }
    // metadata.lint.voice_pending: {"Grandpa": "why"}: a speaker whose voice an owner step is still to record. His
    // lines on the route are listed, not warned about (his subtitles ship now; the takes attach by text when they land)
    const pending = s.metadata?.lint?.voice_pending || {};
    const pendingText = new Set(said.filter((m) => m.speaker && pending[m.speaker] != null).map((m) => m.text));
    const unvAll = sum?.routeUnvoiced || [];
    const unv = unvAll.filter((t) => !pendingText.has(t));
    if (unvAll.length > unv.length) console.log(`audience "young": ${unvAll.length - unv.length} unvoiced line(s) on the winning route by a speaker whose voice is pending (metadata.lint.voice_pending: ${Object.keys(pending).join(', ')})`);
    if (unv.length) warnings.push(`audience "young": ${unv.length} line(s) on the winning route have no voice (a child who can't read follows the voice; record them or reword to a recorded line): ${unv.slice(0, 3).map((t) => `"${String(t).slice(0, 50)}"`).join('; ')}${unv.length > 3 ? '; …' : ''} (all: node tools/softlock-search.mjs ${file} --goal win --hint-trail)`);
    else if (!sum && r.status !== 0) warnings.push('audience "young": could not replay the winning route to check its voices (the soft-lock search did not finish)');
  }
}
// (g) --showcase: the bar every showcase meets (warnings; each names the rule)
if (showcase) {
  const st = s.setting || {}, md = s.metadata || {}, snd = st.sounds || {};
  const fb = st.fallbacks || {};
  const fbMissing = ['hand', 'talk', 'move', 'use_item', 'empty', 'self'].filter((k) => !fb[k]);
  if (fbMissing.length) warnings.push(`showcase: setting.fallbacks has no ${fbMissing.join(', ')}: write them in the hero's voice (Ground Rule 6; SKILL → The Showcase Recipe → Words)`);
  { const ic = await import('./lint/item-coverage.mjs'); console.log(ic.format(ic.coverage(sScoped, { prefix }))); warnings.push(...ic.check(sScoped, { prefix })); }   // items answered only by the fallback (tools/lint/item-coverage.mjs)
  const sMissing = ['item_pickup', 'combine', 'score', 'win'].filter((k) => !snd[k]);
  if (sMissing.length) warnings.push(`showcase: setting.sounds has no ${sMissing.join(', ')} (Ground Rule 13)`);
  if (!st.music && !s.views.some((v) => v.music)) warnings.push('showcase: no music (setting.music); stand-in music from tools/chiptune.py is fine until a real track exists');
  const silent = scopeViews.filter((v) => !v.back_label && !v.ambient_audio && !st.ambient_audio && !v.sound).map((v) => v.id);
  if (silent.length) warnings.push(`showcase: ${silent.length} room(s) with no room sound (view ambient_audio or setting.ambient_audio): ${silent.slice(0, 5).join(', ')}${silent.length > 5 ? ', …' : ''}`);
  const objOf = Object.fromEntries(s.objects.map((o) => [o.id, o]));
  const still = [], dark = [];
  for (const v of scopeViews.filter((x) => x.walk_area)) {
    const moving = (v.objects || []).map((id) => objOf[id]).filter((o) => o?.sprite && o.initially_visible !== false && ((o.sprite.columns || 1) * (o.sprite.rows || 1) > 1) && (o.sprite.frame_rate ?? 1) > 0);
    if (moving.length < 2) still.push(`${v.id} (${moving.length})`);
    if (!(v.ambient_lighting?.lights || []).length) dark.push(v.id);
  }
  if (still.length) warnings.push(`showcase: walking room(s) with fewer than two things that move (animated sprites; Ground Rule 13): ${still.slice(0, 5).join(', ')}${still.length > 5 ? ', …' : ''}`);
  if (dark.length) warnings.push(`showcase: walking room(s) with no light that breathes (ambient_lighting; Ground Rule 13): ${dark.slice(0, 5).join(', ')}${dark.length > 5 ? ', …' : ''}`);
  const noLook = s.objects.filter((o) => scopeObjs.has(o.id) && !o.pass_through && o.initially_visible !== false && (o.interactions || []).length && !(o.interactions || []).some((it) => it.verb === 'look' || it.verb === 'examine')).map((o) => o.id);
  if (noLook.length) warnings.push(`showcase: ${noLook.length} object(s) with no look line (Ground Rule 6): ${noLook.slice(0, 6).join(', ')}${noLook.length > 6 ? ', …' : ''}`);
  const nohint = scopeViews.filter((v) => !v.back_label && (v.objects || []).length >= 3 && !(v.hints || []).length).map((v) => v.id);
  if (nohint.length) warnings.push(`showcase: ${nohint.length} room(s) with no hints: ${nohint.slice(0, 5).join(', ')}${nohint.length > 5 ? ', …' : ''}`);
  const scores = new Map();
  for (const e of deepTypes(effectLists.map(([l]) => l).flat())) if (e.type === 'add_score' && e.id && e.bonus !== true) scores.set(e.id, e.points || 0);   // bonus points are apart from max_score
  const total = [...scores.values()].reduce((a, b) => a + b, 0);
  if (scores.size && st.max_score !== total && !prefix) warnings.push(`showcase: setting.max_score is ${st.max_score ?? 'unset'}, but the points on offer (add_score, counted once per id) add up to ${total}`);
  const card = ['tagline', 'difficulty_rating', 'play_time', 'cover', 'credits'].filter((k) => md[k] == null || md[k] === '');
  if (card.length) warnings.push(`showcase: metadata has no ${card.join(', ')} (SKILL → The Showcase Recipe → The card)`);
  const wins = effectLists.flatMap(([l]) => l).filter((e) => e.type === 'game_over' && /win/i.test(String(e.result ?? '')));
  const flat = wins.filter((e) => !e.title || !(e.voice || (e.epilogue || []).some((p) => p?.voice)));   // a part's voice is the card's too
  if (wins.length && flat.length === wins.length) warnings.push('showcase: the win has no title or its line (reason) has no voice (Ground Rule 15: a titled, voiced, first-person win)');
  // in a voiced game, the payoffs are voiced: lines said where points are scored, the win, the opening
  const msgs = deepTypes(effectLists.map(([l]) => l).flat()).filter((e) => e.type === 'message');
  const voicedShare = msgs.length ? msgs.filter((m) => m.voice).length / msgs.length : 0;
  if (voicedShare > 0.2) {
    const unv = [];
    for (const [list, ctx] of effectLists) if (list.some((e) => e.type === 'add_score')) for (const m of list) if (m.type === 'message' && !m.voice) unv.push(`${ctx}: "${String(m.text).slice(0, 40)}"`);
    for (const ph of (s.phases || []).slice(0, 1)) for (const m of deepTypes(ph.on_enter)) if (m.type === 'message' && !m.voice) unv.push(`opening: "${String(m.text).slice(0, 40)}"`);
    if (unv.length) warnings.push(`showcase: ${unv.length} payoff line(s) unvoiced in a voiced game (where points are scored, the opening): ${unv.slice(0, 3).join('; ')}${unv.length > 3 ? '; …' : ''}`);
  }
  // The two checks a screenshot can't make, run as part of the gate (errors, so a green showcase means they pass):
  // every picture of a pixel-art game in whole, hard game pixels, and every sound on the loudness table as heard.
  // --no-media skips them (they need Python with Pillow and NumPy, and ffmpeg; the loudness pass takes a minute).
  if (!args.includes('--no-media')) {
    const tools = dirname(new URL(import.meta.url).pathname);
    const py = (script, ...a) => spawnSync('python3', [join(tools, script), ...a], { encoding: 'utf8', maxBuffer: 64 * 2 ** 20 });
    if (st.pixel_art) {
      const r = py('check-pixel-art.py', file, '--quiet');
      if (r.status === null || r.error || (r.status !== 0 && !/FAIL/.test(r.stdout || ''))) warnings.push(`showcase: could not run tools/check-pixel-art.py (${(r.stderr || String(r.error || '')).trim().split('\n').pop()})`);
      else for (const l of (r.stdout || '').split('\n')) if (l.startsWith('FAIL')) errors.push(`showcase: pixel art not crisp: ${l.slice(4).trim()} (re-read it on its own grid with tools/advkit/pixgrid.py, or re-prompt it; python3 tools/check-pixel-art.py ${file})`);
    }
    const r = py('advkit/audio.py', '--check', file, ...(prefix ? ['--views', prefix] : []), ...(excludes.length ? ['--exclude', excludes.join(',')] : []));
    if (r.status === null || r.error || (r.status !== 0 && !/off the loudness table/.test(r.stdout || ''))) warnings.push(`showcase: could not run tools/advkit/audio.py --check (${(r.stderr || String(r.error || '')).trim().split('\n').pop()})`);
    else for (const l of (r.stdout || '').split('\n')) if (l.startsWith('!!')) errors.push(`showcase: sound off the loudness table: ${l.slice(2).trim().replace(/\s+/g, ' ')} (master it with advkit.audio.master; python3 tools/advkit/audio.py --check ${file})`);
  }
}

// ---- walkable areas (docs/WALKABLE_AREAS.md): uses the real engine + geometry, bundled ----
const walkViews = scopeViews.filter((v) => v.walk_area);
if (walkViews.length || s.views.some((v) => v.walk_area)) {
  const { createRequire } = await import('module');
  const { mkdtempSync } = await import('fs');
  const { tmpdir } = await import('os');
  const { join: pj, resolve } = await import('path');
  const root = resolve(dirname(new URL(import.meta.url).pathname), '..');
  const req = createRequire(pj(root, 'client', 'package.json'));
  const esbuild = req('esbuild');
  const outFile = pj(mkdtempSync(pj(tmpdir(), 'validate-')), 'walk.cjs');
  esbuild.buildSync({
    stdin: { contents: "export * from './walkable'; export { AdventureEngine } from './AdventureEngine';", resolveDir: pj(root, 'client/src/engine'), loader: 'ts' },
    bundle: true, platform: 'node', format: 'cjs', outfile: outFile, logLevel: 'error',
  });
  const W = createRequire(outFile)(outFile);
  const pt = ([x, y]) => ({ x, y });
  const inCanvas = ([x, y]) => x >= 0 && x <= 960 && y >= 0 && y <= 720;
  const sets = s.character?.sprite_sets || {};
  for (const [k, ss] of Object.entries(sets)) if (ss.walk && !sets[ss.walk]) errors.push(`character.sprite_sets.${k}.walk: no sprite set named "${ss.walk}"`);
  const viewById = Object.fromEntries(s.views.map((v) => [v.id, v]));
  for (const v of walkViews) {
    const ctx = `view ${v.id} walk_area`;
    const wa = v.walk_area;
    if (!Array.isArray(wa.floor)) { errors.push(`${ctx}: floor must be a list of [x, y] points`); continue; }
    for (const pr of W.outlineProblems(wa.floor)) errors.push(`${ctx}.floor: ${pr}`);
    if (wa.floor.some((p) => !inCanvas(p))) errors.push(`${ctx}.floor: points must be inside 960x720`);
    (wa.blocked || []).forEach((b, bi) => {
      for (const pr of W.outlineProblems(b)) errors.push(`${ctx}.blocked[${bi}]: ${pr}`);
      if (b.some((p) => !W.strictlyInsideOutline(pt(p), wa.floor))) errors.push(`${ctx}.blocked[${bi}]: must lie strictly inside the floor (not touching its outline)`);
      (wa.blocked || []).forEach((o, oi) => { if (oi !== bi && b.some((p) => W.strictlyInsideOutline(pt(p), o))) errors.push(`${ctx}.blocked[${bi}] overlaps blocked[${oi}]`); });
    });
    (wa.zones || []).forEach((z, zi) => {
      const c = `${ctx}.zones[${zi}]`;
      if (!z?.flag || typeof z.flag !== 'string') errors.push(`${c}: needs a "flag" name`);
      if (!Array.isArray(z?.region) || z.region.length < 3 || !z.region.every((q) => Array.isArray(q) && q.length === 2 && q.every(Number.isFinite))) errors.push(`${c}: "region" must be a polygon of at least three [x, y] points`);
      else if (!z.region.some((q) => W.isOnFloor(wa, pt(q))) && !wa.floor.some((q) => W.strictlyInsideOutline(pt(q), z.region))) warnings.push(`${c}: its region doesn't touch the floor, so he can never stand in it`);
    });
    const ds = wa.depth_scale;
    const pair = (q) => Array.isArray(q) && q.length === 2 && q.every(Number.isFinite);
    if (ds && (!(ds.far > 0) || !(ds.near > 0))) warnings.push(`${ctx}.depth_scale: expects far > 0 and near > 0`);
    else if (ds && (ds.far_at || ds.near_at) && !(pair(ds.far_at) && pair(ds.near_at) && (ds.far_at[0] !== ds.near_at[0] || ds.far_at[1] !== ds.near_at[1]))) warnings.push(`${ctx}.depth_scale: far_at and near_at must be two different [x, y] points`);
    else if (ds && !ds.far_at && !(ds.far_y < ds.near_y)) warnings.push(`${ctx}.depth_scale: expects far_y < near_y (or far_at/near_at points)`);
    if (!v.character) { warnings.push(`${ctx}: view has no character placement, so nobody walks here`); continue; }
    if (!s.character) { warnings.push(`${ctx}: adventure has no character config`); continue; }
    const start = { x: v.character.x, y: v.character.y };
    if (!W.isOnFloor(wa, start)) errors.push(`${ctx}: the character's start spot (${start.x}, ${start.y}) is not on the floor`);
    const eng = new W.AdventureEngine(s);
    eng.navigateToView(v.id);
    for (const id of v.objects) {
      const o = s.objects.find((x) => x.id === id); if (!o) continue;
      // a spot used from a floor variant (a ledge up a ladder, the boots' floor) is on that floor
      const onVariant = (q) => (v.walk_area_variants || []).some((vr) => vr && vr.walk_area && W.isOnFloor(vr.walk_area, q));
      if (o.walk_to && !W.isOnFloor(wa, o.walk_to) && !onVariant(o.walk_to)) errors.push(`object ${id}: walk_to (${o.walk_to.x}, ${o.walk_to.y}) is not on the floor of ${v.id}`);
      for (const wv of o.walk_to_variants || []) {
        const q = wv?.walk_to;
        if (q && !W.isOnFloor(wa, q) && !onVariant(q)) errors.push(`object ${id}: a walk_to_variants spot (${q.x}, ${q.y}) is not on any floor of ${v.id}`);
      }
      const ap = eng.getApproach(id); if (!ap) continue;
      const path = W.findPath(wa, start, ap); const end = path[path.length - 1];
      if (Math.hypot(end.x - ap.x, end.y - ap.y) > 0.5) warnings.push(`object ${id}: its stand point (${Math.round(ap.x)}, ${Math.round(ap.y)}) can't be reached from the start spot in ${v.id}`);
    }
  }
  // set_view `at`: must land on the target view's floor
  const walkEffects = (es, ctx) => { for (const e of es || []) {
    if (e.type === 'set_view' && e.at) {
      const tv = viewById[e.view];
      if (!tv?.walk_area) warnings.push(`${ctx}: set_view "at" is ignored because ${e.view} has no walk_area`);
      else if (!W.isOnFloor(tv.walk_area, e.at)) errors.push(`${ctx}: set_view "at" (${e.at.x}, ${e.at.y}) is not on the floor of ${e.view}`);
    }
    walkEffects(e.then, ctx); walkEffects(e.else, ctx);
  } };
  for (const o of s.objects) if (scopeObjs.has(o.id)) for (const it of o.interactions || []) walkEffects(it.then, where(o.id, it));
}

// Every file the adventure uses must reach the repository: a file that exists here but is git-ignored plays for you
// and is silently missing for everyone who pulls (82 voice clips were lost this way once).
{
  const used = new Set();
  const walkFiles = (x) => {
    if (Array.isArray(x)) { x.forEach(walkFiles); return; }
    if (x && typeof x === 'object') { Object.values(x).forEach(walkFiles); return; }
    if (typeof x === 'string' && /^[\w./-]+\.(mp3|wav|ogg|m4a|png|webp|jpe?g|gif)$/i.test(x) && existsSync(join(dir, x))) used.add(join(dir, x));
  };
  walkFiles(s);
  if (used.size) {
    try {
      const r = spawnSync('git', ['check-ignore', '--stdin'], { cwd: dir, input: [...used].join('\n'), encoding: 'utf8' });
      for (const f of (r.stdout || '').split('\n').filter(Boolean)) errors.push(`file is git-ignored, so it never reaches the repository: ${f} (fix .gitignore or git add -f it)`);
    } catch { /* not a git checkout: nothing to check */ }
  }
}

// Files nothing references: they bloat the repository and confuse the next builder. Summarised, so a big
// adventure isn't flooded; working files (raw art, sources, scripts, masks, backups) are not counted.
{
  const unused = unusedAssets(s, dir);
  const voice = unused.filter((r) => /^audio\/voice\//.test(r));
  const other = unused.filter((r) => !voice.includes(r));
  const first = (l, n) => l.slice(0, n).join(', ') + (l.length > n ? `, … ${l.length - n} more` : '');
  if (other.length) warnings.push(`${other.length} file(s) in the folder that adventure.json never references (unused or retired art and sound; ` +
    `move keepers into a raw/, source/ or *_backup/ folder, delete the rest): ${first(other, 5)}. All of them: node tools/pack-adventure.mjs ${dir}${prefix ? ` --views ${prefix}` : ""} --report --list`);
  // a clip whose recorded words are close to a line that now has no voice: that line was reworded (say so, pair by pair)
  let vmap = {};
  try { vmap = JSON.parse(readFileSync(join(dir, 'audio', 'voice', 'voices.json'), 'utf8')); } catch { /* no map: nothing to pair */ }
  const paired = reworded.pairs(s, vmap, voice);
  for (const p of paired) warnings.push(reworded.say(p));
  const lone = voice.filter((c) => !paired.some((p) => p.clip === c));
  if (lone.length) warnings.push(`${lone.length} voice clip(s) in audio/voice/ that no line uses (a retired take, or a line reworded beyond recognition): ${first(lone, 15)}`);
}

// metadata.lint.picture_facts: a bad entry is a warning; under --showcase each picture is cropped beside its facts
// (playthrough-out/picture-facts/<id>/index.md) for the checklist's by-eye row (tools/lint/picture-facts.mjs)
{
  const pf = pictureFacts(s, dir);
  for (const e of pf) if (e.error) warnings.push(`picture facts: ${e.key}: ${e.error} (metadata.lint.picture_facts)`);
  if (showcase && pf.some((e) => !e.error) && !args.includes('--no-media')) {
    try {
      const out = join(dirname(dirname(resolve(dir))), 'playthrough-out', 'picture-facts', s.metadata?.id || basename(dir));
      console.log(`picture facts: ${pf.filter((e) => !e.error).length} picture(s) cropped beside their facts: ${writePictureFacts(pf, dir, out)}`);
    } catch (err) { warnings.push(`picture facts: could not write the crops (${String(err.message || err).split('\n')[0]})`); }
  }
}
// the Showcase Recipe as a checklist (pass, fail, or to check by eye); a fail is also a warning
if (showcase) {
  // the winning route's lines and their voices (route-check replays scripts/playthrough/route.json in the engine)
  let routeVoices = null;
  if (existsSync(join(dir, 'scripts', 'playthrough', 'route.json'))) {
    const { mkdtempSync } = await import('fs');
    const { tmpdir } = await import('os');
    const out = join(mkdtempSync(join(tmpdir(), 'route-voices-')), 'voices.json');
    spawnSync(process.execPath, [join(dirname(new URL(import.meta.url).pathname), 'playthrough', 'route-check.mjs'), file, '--voice-json', out], { encoding: 'utf8', timeout: 120000 });
    try { routeVoices = JSON.parse(readFileSync(out, 'utf8')); } catch { /* no route replayed: no row */ }
  }
  const rows = showcaseChecklist(sScoped, { dir, prefix, scoped: !!prefix || excludes.length > 0, routeVoices });
  console.log(formatChecklist(rows).join('\n') + '\n');
  const fails = rows.filter((r) => r.status === 'fail' && r.warn !== false);   // warn false: printed, not a warning (the opening row)
  if (fails.length) warnings.push(`showcase checklist: ${fails.length} item(s) fail: ${fails.map((r) => r.item.split(' (')[0]).join('; ')}`);
}
for (const e of errors) console.log('ERROR   ', e);
for (const w of warnings) console.log('warning ', w);
console.log(`\n${errors.length} error(s), ${warnings.length} warning(s)${prefix || excludes.length ? ` (objects scoped to views "${prefix}*"${excludes.length ? `, without ${excludes.map((e) => `"${e}*"`).join(', ')}` : ''})` : ''}`);

// accepted warnings, by class and count (metadata.lint.accept, --accept; tools/lint/accept.mjs): listed always;
// with --strict, an unaccepted warning, a count above the accepted one or a stale entry fails the run
const { list: acceptList, bad: acceptBad } = accept.acceptedList(s, cliAccept);
let strictFail = false;
if (Object.keys(acceptList).length || strict) {
  const j = accept.judge(warnings, acceptList, { showcase });
  for (const a of j.accepted) console.log('accepted', a);
  for (const n of j.notes) console.log('note    ', n);
  const fails = [...acceptBad, ...j.failures];
  if (strict) {
    for (const f of fails) console.log('STRICT  ', f);
    console.log(fails.length ? `--strict: ${fails.length} problem(s) above (fix the warning, or accept its class with a count and a reason in metadata.lint.accept)` : '--strict: every warning is accepted');
    strictFail = fails.length > 0;
  } else for (const f of fails) console.log('(strict) ', f);
}
process.exit(errors.length || strictFail ? 1 : 0);
