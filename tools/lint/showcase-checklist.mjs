// The Showcase Recipe (agent guide, .claude/skills/adventure-builder/SKILL.md) as a checklist: every item a machine
// can check is checked (pass or fail), and the ones only eyes can judge are listed as manual, with how to check them.
// `validate-adventure.mjs --showcase` prints it; each fail is also a warning (except a row with `warn: false`: the
// NPC mouths row, and the opening row of a game with metadata.lint.opening_legacy). checklist(adventure, { dir }) -> rows of
// { status: 'pass' | 'fail' | 'manual', item, detail }. Tests: node --test tools/test/lint.test.mjs
import { existsSync, readFileSync } from 'fs';
import { join } from 'path';
import { deep, list, condsDeep } from './util.mjs';
import { SMALL, boxOf } from './look-range.mjs';
import { check as npcMouthCheck } from './npc-mouth.mjs';
import { cards as endCards } from './end-cards.mjs';
import { leavesOn } from './comings.mjs';

const SAYS = new Set(['message', 'random_message']);
/** Every effect list in the adventure (any array of objects with a `type`), flattened through nested lists. */
const allEffects = (s) => {
  const out = [];
  (function walk(x) {
    if (Array.isArray(x)) { if (x.some((e) => e && typeof e.type === 'string')) out.push(...x); x.forEach(walk); }
    else if (x && typeof x === 'object') Object.values(x).forEach(walk);
  })(s);
  return deep(out);
};

/** How a scene moves: a sprite that travels or turns (move, spin), or effects that animate (particles, stars_out, sparks). */
const sceneMoves = (sc) => (sc.sprites || []).some((sp) => sp && (sp.move || sp.spin))
  || (sc.effects || []).some((e) => e && ['particles', 'stars_out', 'sparks'].includes(e.type));
const sceneSounds = (sc) => !!(sc.sound || sc.loop || sc.music || (sc.sounds || []).length);
/** An MP3's length in seconds, from its frames (MPEG-1/2/2.5 layer III; an ID3v2 tag skipped), or null if it isn't
 *  one. Walking the frames reads a VBR clip right too. */
export function mp3Seconds(buf) {
  if (!buf || buf.length < 10) return null;
  let i = 0;
  if (buf.toString('latin1', 0, 3) === 'ID3') i = 10 + ((buf[6] & 0x7f) << 21 | (buf[7] & 0x7f) << 14 | (buf[8] & 0x7f) << 7 | (buf[9] & 0x7f));
  const RATES = { 3: [44100, 48000, 32000], 2: [22050, 24000, 16000], 0: [11025, 12000, 8000] };
  const KBPS1 = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320];
  const KBPS2 = [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160];
  let secs = 0, frames = 0;
  while (i + 4 <= buf.length) {
    if (buf[i] !== 0xff || (buf[i + 1] & 0xe0) !== 0xe0) { i++; continue; }
    const ver = (buf[i + 1] >> 3) & 3, layer = (buf[i + 1] >> 1) & 3;
    const br = (buf[i + 2] >> 4) & 15, sr = (buf[i + 2] >> 2) & 3, pad = (buf[i + 2] >> 1) & 1;
    if (ver === 1 || layer !== 1 || br === 0 || br === 15 || sr === 3) { i++; continue; }
    const rate = RATES[ver][sr], kbps = (ver === 3 ? KBPS1 : KBPS2)[br];
    const samples = ver === 3 ? 1152 : 576;
    const len = Math.floor((samples / 8) * kbps * 1000 / rate) + pad;
    if (len < 4) { i++; continue; }
    secs += samples / rate; frames++; i += len;
  }
  return frames ? secs : null;
}

/** A line's recorded clip and its length (seconds), or null: its own `voice`, else the take recorded for its exact
 *  words in `audio/voice/voices.json` (`voices`), read from the adventure folder `dir`. */
function clipSeconds(line, dir, voices) {
  const rel = line?.voice || (voices && voices[String(line?.text || '')]);
  if (!rel || !dir) return null;
  const file = join(dir, rel);
  try { return existsSync(file) ? mp3Seconds(readFileSync(file)) : null; } catch { return null; }
}

/** The step between two scenes the player takes beyond the scene's own timing (the next scene's sounds starting),
 *  measured in the browser on the Marguerite's opening, Dec 20 2026: about 0.45 s each. */
export const SCENE_STEP_S = 0.45;

/** Seconds the opening runs, as IntroCinematic times it. Each scene: its lines, then `tail` (default 1), or `hold` if
 *  longer. A line waits its `pause` (0.8 before the first, 0.4 after), but the first waits for the picture too: a
 *  scene's `fade_in` (3.5 s on the first scene, unless given) is counted when it is longer than that pause. A voiced
 *  line lasts its clip (its `voice`, else the take for its exact words in audio/voice/voices.json, when `dir` holds
 *  the adventure); an unvoiced one 0.06 s a character, 3 s at least. Between scenes: the 0.7 s fade through black
 *  (none for a `cut` or a `dissolve`, which overlaps the two) and the player's step (SCENE_STEP_S). */
export function introSeconds(scenes, { dir = null } = {}) {
  let voices = null;
  if (dir) { try { voices = JSON.parse(readFileSync(join(dir, 'audio/voice/voices.json'), 'utf8')); } catch { voices = null; } }
  let total = 0;
  (scenes || []).forEach((sc, i) => {
    let lines = 0;
    (sc.lines || []).forEach((ln, j) => {
      let wait = ln?.pause ?? (j === 0 ? 0.8 : 0.4);
      if (j === 0) wait = Math.max(wait, sc.fade_in ?? (i === 0 ? 3.5 : 0));
      const clip = clipSeconds(ln, dir, voices);
      lines += wait + (clip ?? Math.max(3, String(ln?.text || '').length * 0.06));
    });
    total += Math.max(sc.hold ?? 0, lines + (sc.tail ?? 1));
    if (i < scenes.length - 1) total += SCENE_STEP_S + (['cut', 'dissolve'].includes(sc.transition ?? 'fade') ? 0 : 0.7);
  });
  return Math.round(total * 10) / 10;
}
/** The opening's length (owner, Dec 19 2026: "extend the intro … to like 15 to 20 seconds", then "a good 20 to 30
 *  second narrated intro, multi-scene"); the row allows a second either side of 20-30 for the estimate. */
export const OPENING_MIN_S = 19;
export const OPENING_MAX_S = 31;
export const OPENING_ROW = 'A narrated animated opening (setting.intro_scenes): 20-30 s, two or three scenes that blend, 3-6 lines of back story for the narrator, ending on the first room';

/** The narrator's lines in the intro: narration or card lines (not radio, not a character's quoted words). */
export const narratorLines = (scenes) => (scenes || []).flatMap((sc) => sc?.lines || [])
  .filter((ln) => ln && (ln.style ?? 'narration') !== 'radio' && !/^["“]/.test(String(ln.text || '').trim()));

/** The opening row (owner, Dec 16 2026: every adventure opens with a short animated intro; Dec 19 2026: 20-30 s, a
 *  few scenes that blend like a film, and the platform narrator reading a few lines of back story). A playable
 *  prologue with its own cutscene (The Harvest's spacewalk and abduction) counts. A FAIL is a warning, so --strict
 *  fails a new showcase without a fitting opening (round 11, the AI Agent: a FAIL that never failed anything taught
 *  nothing). Two ways out, each with its reason in the adventure:
 *   - `metadata.lint.opening_legacy: "<why>"`: built before the rule (or recorded long before it): printed as a FAIL,
 *     not a warning;
 *   - `metadata.lint.opening: {reason, max_seconds, max_lines}`: the owner asked for a longer opening (Follow the
 *     Water's says Pruitt's rule in two more lines, about 40 s): those bounds replace 31 s and 6 lines. */
export function openingRow(s, { dir = null } = {}) {
  const st = s.setting || {};
  const scenes = Array.isArray(st.intro_scenes) ? st.intro_scenes : [];
  const lintOpts = s.metadata?.lint || {};
  const warn = !lintOpts.opening_legacy;
  const over = lintOpts.opening && typeof lintOpts.opening === 'object' && lintOpts.opening.reason ? lintOpts.opening : null;
  const maxS = over?.max_seconds ?? OPENING_MAX_S, maxLines = over?.max_lines ?? 6;
  const fix = 'build setting.intro_scenes in the generator: 20-30 s, two or three scenes joined by a `dissolve` (or a `cut` on a matching camera), the inciting event moving on screen with stand-in sounds and an impact cue, 3-6 short lines of back story for the platform narrator (captions wired to clip names until recorded), the last scene on the first room\'s painting with `transition: "cut"` (agent guide → The Opening Cinematic)';
  if (!scenes.length) {
    const cut = Object.values(st.cutscenes || {}).flat().filter(Boolean);
    if (st.prologue && cut.some(sceneMoves) && cut.some(sceneSounds))
      return { status: 'pass', item: OPENING_ROW, detail: `a playable prologue (${st.prologue.view}) with an animated cutscene`, warn };
    return { status: 'fail', item: OPENING_ROW, detail: `no setting.intro_scenes: the game fades in from black; ${fix}`, warn };
  }
  const secs = introSeconds(scenes, { dir });
  const narr = narratorLines(scenes).length;
  const black = scenes.slice(0, -1).map((sc, i) => ((sc.transition ?? 'fade') === 'fade' && !sc.black && !scenes[i + 1]?.black ? i + 1 : 0)).filter(Boolean);
  const miss = [!scenes.some(sceneMoves) && 'nothing moves (give a sprite a move or spin, or add particles)',
    !scenes.some(sceneSounds) && 'no sound (a scene sound, loop, sounds[] or music)',
    scenes.length < 2 && 'one scene (make two or three that blend)',
    black.length && `scene ${black.join(', ')} fades through black into the next (blend them: "transition": "dissolve", or "cut" on a matching camera)`,
    narr < 3 && `${narr} narrator line(s) (3-6 short lines of back story)`,
    narr > maxLines && `${narr} narrator lines (keep it to 3-${maxLines})`,
    secs > maxS && `about ${secs} s long (keep it to 20-${over ? maxS : 30} s: fewer or shorter lines, a smaller hold)`,
    secs < OPENING_MIN_S && `about ${secs} s long (make it 20-30 s: a scene of back story before the inciting event)`].filter(Boolean);
  const title = st.intro_title === false ? '' : ', plus the 5 s title card before it (setting.intro_title: false drops it)';
  const legacy = warn ? '' : ` (metadata.lint.opening_legacy: ${lintOpts.opening_legacy}; not a warning)`;
  const why = over ? ` (metadata.lint.opening: up to ${maxS} s and ${maxLines} lines: ${over.reason})` : '';
  return miss.length ? { status: 'fail', item: OPENING_ROW, detail: `${miss.join('; ')}; ${fix}${legacy}`, warn }
    : { status: 'pass', item: OPENING_ROW, detail: `${scenes.length} scenes, about ${secs} s, ${narr} narrator lines${title}${why}`, warn };
}

export function checklist(s, { dir = '.', prefix = '', scoped = !!prefix, routeVoices = null } = {}) {
  const st = s.setting || {}, md = s.metadata || {}, ch = s.character || {};
  const rows = [];
  const row = (ok, item, detail = '') => rows.push({ status: ok ? 'pass' : 'fail', item, detail: ok ? '' : detail });
  const manual = (item, detail) => rows.push({ status: 'manual', item, detail });
  // a row about something the scope leaves out (the win in a scope that doesn't hold it): neither pass nor fail
  const outOfScope = (item, detail) => rows.push({ status: 'manual', item, detail: `out of scope: ${detail}` });
  const effects = allEffects(s);
  const objOf = Object.fromEntries((s.objects || []).map((o) => [o.id, o]));
  const sets = ch.sprite_sets || {};

  // 1. The opening: dropped into the room, the hero speaking, beat by beat on his voice
  const first = (s.phases || [])[0];
  const opening = deep(first?.on_enter || []);
  const staged = opening.some((e) => e.type === 'sequence' && (e.beats || []).some((b) => b.after_voice)) || !!st.prologue || opening.some((e) => e.type === 'play_cutscene');
  row(!!st.wake || !!st.prologue, 'The opening drops the player into the room (setting.wake, or a playable setting.prologue)', 'set setting.wake (a short fade_seconds), or a setting.prologue');
  row(staged, 'The opening is the hero speaking, beat by beat (a sequence with after_voice in the first phase\'s on_enter; advkit.voice.talk)', 'play the intro as voiced message beats in one sequence with after_voice');
  rows.push(openingRow(s, { dir }));   // the animated intro before it (a FAIL is a warning unless metadata.lint.opening_legacy)

  // 2. Poses: every physical action shows something; a talking hero moves his mouth
  const poses = effects.filter((e) => e.type === 'play_pose' || (e.type === 'start_hiding' && e.object) || e.type === 'traverse' || (e.type === 'set_character' && (e.sprite_set || e.frame != null)));
  row(poses.length > 0, 'The hero has poses for his physical actions (play_pose, a hiding pose, traverse)', 'give the hero a pose for each physical interaction (riding, sitting, tugging, climbing)');
  const flat = [], people = [];
  const inScope = new Set((s.views || []).filter((v) => !prefix || v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  for (const o of s.objects || []) {
    if (!inScope.has(o.id) || (o.interactions || []).some((it) => deep(it.then || []).some((e) => e.type === 'set_view'))) continue;   // in scope, not a door
    const frames = o.sprite ? (o.sprite.frames || (o.sprite.columns || 1) * (o.sprite.rows || 1)) : 0;
    if (frames < 2 || o.pass_through || o.sprite.pass_through) continue;   // a creature or a thing that moves (an animated sprite)
    // a person (someone who speaks with a portrait or a speaker name) answers a Hand with a line plus a sound or a
    // pose (a nudge, a shove, a handshake: play_sound, play_pose, traverse) or a conversation; a creature or a thing
    // that moves needs anything besides words (an animation, a sound, a pose)
    const person = deep((o.interactions || []).flatMap((it) => it.then || [])).some((e) => e.type === 'message' && (e.speaker || e.portrait));
    // a move_object (the cat runs off) is a reaction for both; a Hand gated on a flag another Hand of the same thing
    // sets as it reacts is the afterwards line ("The cat is gone."), not the reaction
    const hands = (o.interactions || []).filter((it) => it.verb === 'hand' && deep(it.then || []).length);
    const reacts = (it) => { const d = deep(it.then || []);
      if (leavesOn(o, it.verb)) return true;   // its object `leave` runs it off on screen (comings.mjs)
      return person ? d.some((e) => ['play_sound', 'play_pose', 'traverse', 'show_dialogue', 'set_character', 'move_object'].includes(e.type) || (e.type === 'message' && e.sfx))
        : !d.every((e) => SAYS.has(e.type)); };
    const after = new Set(hands.filter(reacts).flatMap((it) => deep(it.then).filter((e) => e.type === 'set_flag' && e.flag).map((e) => e.flag)));
    const gate = (it) => condsDeep(it.when || []).some((c) => c.type === 'flag_is' && after.has(c.flag));
    if (hands.some((it) => !reacts(it) && !gate(it))) (person ? people : flat).push(o.id);
  }
  const handFix = [flat.length && `give these a play_pose, a play_sound or a play_animation: ${list(flat, 6)}`,
    people.length && `people: a line plus a play_sound or a pose (a nudge, a handshake), or a conversation: ${list(people, 6)}`].filter(Boolean).join('; ');
  row(!flat.length && !people.length, 'A Hand on an animated sprite (a person, a creature, a thing that moves) does something you see or hear, not only a line', handFix);
  if (ch.lip_sync) {
    const talks = Object.values(sets).some((ss) => ss && (ss.talk || ss.talk_overlay)) || !!ch.talk_overlay || Object.values(objOf).some((o) => o.sprite?.mouth) || Object.values(sets).some((ss) => ss?.mouth);
    row(talks, 'character.lip_sync has mouths to move (a talk set, talk_overlay patches or a mouth)', 'add a talk sheet cut to talk_overlay patches (advkit.sprites.talk_overlay), or mouth points');
  }

  // The hero walks, idles and talks: an idle set, a walk on the standard cycle (an even number of frames, at least
  // four, playing), and something for his voice to move (a talk set, talk_overlay patches or mouth points)
  const walkSet = sets.walk, idleSet = sets.idle || sets.standup;
  const talks = Object.values(sets).some((ss) => ss && (ss.talk || ss.talk_overlay || ss.mouth)) || !!ch.talk_overlay;
  // An owner's decision that his mouth never moves stands in for the talk set: metadata.lint.hero_talk says why
  // ("owner: no mouth movement, faces camera") and character.talk_facing "camera" turns him to us for his lines,
  // so his face shows while he speaks. The row passes with that reason shown.
  const heroTalk = md.lint && typeof md.lint.hero_talk === 'string' && md.lint.hero_talk.trim() ? md.lint.hero_talk.trim() : '';
  const talkWaived = !talks && !!heroTalk && ch.talk_facing === 'camera';
  const heroMiss = [!idleSet && 'an idle set', !(walkSet && (walkSet.columns || 0) >= 4 && (walkSet.columns % 2 === 0) && walkSet.frame_rate > 0) && 'a walk set (columns even, at least 4, with a frame_rate)', !talks && !talkWaived && 'a talk set or mouths'].filter(Boolean);
  const HERO_ROW = 'The hero walks, idles and talks (idle, walk on the standard cycle, a talk set or mouths)';
  const talkFix = !talks && heroTalk && ch.talk_facing !== 'camera' ? ' (metadata.lint.hero_talk waives the talk set only with character.talk_facing "camera")' : '';
  if (!heroMiss.length && talkWaived) rows.push({ status: 'pass', item: HERO_ROW, detail: `no talk set, by decision (metadata.lint.hero_talk): ${heroTalk}; he faces the camera for his lines (talk_facing "camera")` });
  else row(!heroMiss.length, HERO_ROW, `character.sprite_sets lacks ${heroMiss.join(', ')} (advkit.sprites.standin_hero draws a stand-in of all three)${talkFix}`);

  // Everyone else who speaks on screen moves their mouth too (Ground Rule 26). The npc-mouth lint already warns per
  // speaker, so the row is printed, not a second warning (warn false).
  const stillMouths = npcMouthCheck(s, { prefix }).map((w) => w.replace(/^npc mouth: (.*?) says .*/, '$1'));
  rows.push({ status: stillMouths.length ? 'fail' : 'pass', warn: false,
    item: 'Everyone who speaks on screen has a moving mouth (sprite.speaker with a talk_overlay, talk or mouth)',
    detail: stillMouths.length ? `still while they speak: ${list(stillMouths, 6)} (advkit.sprites.drawn_mouth_overlay; the npc-mouth warnings)` : '' });

  // 3. Puzzles: the clue is shown once it is held, the points add up to about 20
  for (const w of s.puzzle_widgets || []) {
    if (w.type !== 'keypad' || !w.reference) continue;
    const when = w.reference.when || [];
    row(when.some((c) => c?.type === 'has_item' || c?.type === 'flag_is'), `Keypad ${w.id} shows its reference once the hero holds the clue (reference.when)`, 'set reference.when: [{type: "has_item", item: <the clue>}]');
  }
  const scores = new Map();
  for (const e of effects) if (e.type === 'add_score' && e.id && e.bonus !== true) scores.set(e.id, e.points || 0);   // bonus points are apart from max_score
  const total = [...scores.values()].reduce((a, b) => a + b, 0);
  if (!prefix) row(total > 0 && st.max_score === total, 'Points for each step (add_score with ids, about 20 in a one-room game; setting.max_score equal to their sum)', `the points on offer add up to ${total}, setting.max_score is ${st.max_score ?? 'unset'}`);

  // 4. The ending: a walk-out, a title, a first-person line with its voice
  const wins = effects.filter((e) => e.type === 'game_over' && /win/i.test(String(e.result ?? '')));
  // in a scope (--views/--exclude) with no win in it (one act of several, the maze alone), the ending rows are
  // about rooms the scope leaves out: say so instead of failing them
  const winOut = scoped && !wins.length;
  const WIN_ROW = 'The win has a title and a voiced first-person line (Ground Rule 15)';
  if (winOut) outOfScope(WIN_ROW, 'no winning game_over in the views in scope; check it on the whole game');
  else row(wins.some((e) => e.title && (e.voice || (e.epilogue || []).some((p) => p?.voice))), WIN_ROW, 'give the winning game_over a title, a reason in the hero\'s words and its voice');
  // the win follows a traverse that leaves: one with hide_at_end or front, or one followed (in its own then or the
  // same effect list) by a set_view to the ending, in an action that wins (Blackmarsh's gate: traverse, then the tunnel)
  const winsIn = (es) => deep(es).some((e) => e.type === 'game_over' && /win/i.test(String(e.result ?? '')));
  const leaves = (es) => {
    const d = deep(es);
    const i = d.findIndex((e) => e.type === 'traverse');
    return i >= 0 && winsIn(es) && (d[i].hide_at_end || d[i].front || d.slice(i + 1).some((e) => e.type === 'set_view'));
  };
  const lists = [...(s.objects || []).flatMap((o) => (o.interactions || []).map((it) => it.then || [])),
    ...(s.events || []).map((e) => e.effects || []), ...(s.combinations || []).map((c) => c.then || []),
    ...(s.puzzle_widgets || []).flatMap((w) => [w.on_solve || [], w.on_fail || []])];
  const WALK_ROW = 'The hero walks out at the end (a traverse that leaves, then the win: hide_at_end, front, or a set_view to the ending)';
  // round 24 (Follow the Water, the Builder): this row passed on any play_pose whose then held a game_over, so a
  // finale that dipped to black, came back up on the same shot and only then showed the card passed it. Now the win
  // must follow something seen to move in the action that wins (a walk out as before, or a move_object bringing
  // the ride in), and a fade_to_black that fades back up before the card fails it.
  const finale = winFinale(lists, (line) => clipSeconds(line, dir, null));
  const walkOk = lists.some(leaves) || effects.some((e) => e.type === 'traverse' && (e.hide_at_end || e.front) && winsIn(e.then || []))
    || finale.moves;
  if (winOut) outOfScope(WALK_ROW, 'no winning game_over in the views in scope');
  else if (finale.fadeBack.length) row(false, WALK_ROW, `the picture fades back up from black before the win card (${finale.fadeBack.join('; ')}): it reads as the same shot again; drop the fade_to_black's fade_back (or make its hold outlast the wait) so the card comes in the black, or end on the shot itself`);
  else row(walkOk, WALK_ROW, 'show the ending move before the win card: walk him out (traverse with hide_at_end and the win in its then), or bring what comes for her in with move_object, in the action that wins');
  const LOCK_ROW = "The win's closing sequence is a locked moment (its lines lock_input: a click skips a line and waits, never answers over it)";
  if (winOut) outOfScope(LOCK_ROW, 'no winning game_over in the views in scope');
  else row(!finale.unlocked.length, LOCK_ROW, `${finale.unlocked.length} closing sequence(s) say lines with none lock_input, so a click mid-finale is answered with its own line over the ending and can cut its lines short: ${list(finale.unlocked, 3)}; mark the finale's lines lock_input (ADVENTURE_SCHEMA → Skipping talk)`);

  // Small details make him walk closer to look: a small thing (SMALL units or less on both sides) that answers Look in
  // a walking view needs a range in effect (its own, its view's or setting.look_range), or look_range: false on
  // purpose. Checked here whether or not the adventure uses look_range yet (the lint only once it does).
  const walking = (v) => !!(v.walk_area && Array.isArray(v.walk_area.floor) && v.walk_area.floor.length >= 3 && v.character);
  const walkViews = (s.views || []).filter((v) => (!prefix || v.id.startsWith(prefix)) && walking(v));
  const isExit = (o) => (o.interactions || []).some((i) => i.verb === 'move' && deep(i.then || []).some((e) => e.type === 'set_view' || e.type === 'game_over'));
  const farLooks = [];
  const seenSmall = new Set();
  for (const v of walkViews) for (const id of v.objects || []) {
    const o = objOf[id];
    if (!o || seenSmall.has(id) || o.look_range !== undefined || o.walk_to === false || isExit(o) || !(o.interactions || []).some((i) => i.verb === 'look')) continue;
    seenSmall.add(id);
    const { w, h } = boxOf(o);
    if (w <= SMALL && h <= SMALL && typeof (v.look_range ?? st.look_range) !== 'number') farLooks.push(`${id} (${v.id})`);
  }
  row(!farLooks.length, 'Small details make the hero walk closer to look (look_range on small things, or a setting/view default)', `${farLooks.length} small detail(s) can be read from across the room: ${list(farLooks, 6)}; give each a look_range (about 100-160), or set setting.look_range (ADVENTURE_SCHEMA → Look range)`);
  // Every walking floor is traced from a floor mask (CLAUDE.md rule 16): backgrounds/floor_masks/<view>.png
  const noMask = walkViews.filter((v) => !existsSync(join(dir, 'backgrounds', 'floor_masks', `${v.id}.png`))).map((v) => v.id);
  if (walkViews.length) row(!noMask.length, 'Every walking view has a floor mask (backgrounds/floor_masks/<view>.png; advkit.floors)', `${noMask.length} walking view(s) without one: ${list(noMask, 6)} (advkit.floors.floor_mask_from_painting, then walk_area_from_mask)`);

  // 5. Sound
  // one spelling, chosen for the setting: a script in British spelling in an American prison is a skeptic's tell
  const loc = s.metadata?.lint?.locale;
  row(loc === 'en-US' || loc === 'en-GB', 'One spelling, chosen for the setting (metadata.lint.locale "en-US" or "en-GB")', 'set metadata.lint.locale to the spelling the setting speaks ("en-US" or "en-GB"); the locale lint then flags every word spelt the other way');
  row(!!st.music || (s.views || []).some((v) => v.music), 'Music (setting.music; tools/chiptune.py stands in)', 'add setting.music');
  if (st.music && Array.isArray(st.music_when) && st.music_when.length) {
    // music_when evaluated on the opening state: flags as setting up, no items held
    const flagAt = (f) => String((s.flags || {})[f] ?? 'false');
    const holds = (c) => {
      if (!c || typeof c !== 'object') return true;
      switch (c.type) {
        case 'flag_is': return flagAt(c.flag) === String(c.value ?? 'true');
        case 'flag_not': return flagAt(c.flag) !== String(c.value ?? 'true');
        case 'has_item': return false;
        case 'not_has_item': return true;
        case 'all_of': return (c.conditions || []).every(holds);
        case 'any_of': return (c.conditions || []).some(holds);
        default: return true;   // anything else (a view, the clock): not judged here
      }
    };
    row(st.music_when.every(holds), 'The music plays from the first beat (music_when only ends it or changes it)',
      'setting.music_when holds the theme back at the start; start it with the room, under the opening, and gate it only to end it (e.g. [flag_not walking_out]: Tilly\'s theme once waited for the chest, and the owner said to play it from the very beginning)');
  }
  row(!!(ch.footsteps || (s.views || []).some((v) => v.walk_area?.footsteps)), 'Footsteps (character.footsteps)', 'add character.footsteps (sfx.footstep or steps cut from a recording)');
  const snd = st.sounds || {};
  const missing = ['item_pickup', 'combine', 'score', 'win'].filter((k) => !snd[k]);
  row(!missing.length, 'Chimes for pickup, combine, score and win (setting.sounds)', `setting.sounds has no ${missing.join(', ')}`);
  const credits = [join(dir, 'audio', 'CREDITS.md'), join(dir, 'CREDITS.md')].filter(existsSync).map((f) => readFileSync(f, 'utf8')).join('\n');
  if (/CC[ -]BY(?![ -]?0)/i.test(credits)) row(!!(md.credits && String(md.credits).trim()), 'CC BY sounds are credited on the card (metadata.credits)', 'the audio credits name CC BY files: credit them in metadata.credits');

  // 6. The card
  const card = ['tagline', 'difficulty_rating', 'play_time', 'credits'].filter((k) => md[k] == null || md[k] === '');
  row(!card.length, 'The card is filled (tagline, difficulty_rating, play_time, credits)', `metadata has no ${card.join(', ')}`);
  const coverOk = md.cover && existsSync(join(dir, md.cover));
  row(!!coverOk, 'A cover picture (metadata.cover, rooms drawn as played: advkit.cover.room_as_played)', md.cover ? `${md.cover} is missing` : 'no metadata.cover');
  const vids = [].concat(md.cover_video || []);
  row(vids.length > 0 && vids.every((v) => existsSync(join(dir, v))), 'A hover loop for the card (metadata.cover_video; node tools/cover-video.mjs)', vids.length ? `missing: ${vids.filter((v) => !existsSync(join(dir, v))).join(', ')}` : 'no metadata.cover_video');

  // voices: every line on the winning route, and the catch-alls. A pass/fail row once the game says it means to be
  // fully voiced (metadata.lint.route_voiced: true); otherwise how far it is, to check by ear. A speaker in
  // metadata.lint.voice_pending ({"Grandpa": "why"}; "catch-alls" for the fallback lines) is waiting on an owner
  // take: his lines don't fail the rows.
  const pending = md.lint?.voice_pending || {};
  const strictVoices = md.lint?.route_voiced === true;
  const voiceRow = (ok, item, detail, info) => (ok || strictVoices ? row(ok, item, detail) : manual(item, info));
  if (routeVoices) {
    const bySpeaker = new Map(effects.filter((e) => e.type === 'message' && e.speaker).map((e) => [e.text, e.speaker]));
    const silent = routeVoices.lines.filter((l) => !l.voice && !(pending[bySpeaker.get(l.text)] != null));
    const n = routeVoices.lines.length;
    voiceRow(!silent.length, 'Every line on the winning route is voiced (scripts/playthrough/route.json replayed; node tools/playthrough/route-check.mjs <id> --voice-json <file>)',
      `${silent.length} of ${n} route line(s) silent: ${list(silent.map((l) => `step ${l.step}: "${l.text.slice(0, 50)}"`), 4)}`,
      `${n - silent.length} of ${n} route lines voiced${silent.length ? `; silent: ${list(silent.map((l) => `"${l.text.slice(0, 40)}"`), 3)}` : ''} (metadata.lint.route_voiced: true makes this pass/fail)`);
  }
  const fbLines = [];
  const fbWalk = (x) => { if (typeof x === 'string') fbLines.push({ text: x }); else if (Array.isArray(x)) x.forEach(fbWalk); else if (x && typeof x === 'object') { if (typeof x.text === 'string') fbLines.push(x); else Object.values(x).forEach(fbWalk); } };
  fbWalk(st.fallbacks);
  for (const v of s.views || []) fbWalk(v.fallbacks);
  const fbSilent = fbLines.filter((l) => !l.voice && l.text !== '+');
  if (fbLines.length) voiceRow(!fbSilent.length || pending['catch-alls'] != null, 'The catch-alls are voiced (setting and view fallbacks as {text, voice}; metadata.lint.voice_pending "catch-alls" while their take is with the owner)',
    `${fbSilent.length} of ${fbLines.length} catch-all line(s) silent: ${list(fbSilent.map((l) => `"${l.text.slice(0, 40)}"`), 3)}`,
    `${fbLines.length - fbSilent.length} of ${fbLines.length} catch-all lines voiced`);

  // a click on nothing (empty ground, the sky) or on the hero answers in the hero's words, never the player's stock
  // second-person lines ("You can't use that here."; Follow the Water's first-room panel): `empty` and `self` pools for
  // look, hand and talk, and an item there answered by `empty.use_item`/`self.use_item` or the held item's own
  // `fallback` (the engine reads it after those pools). Printed, not a warning (`warn: false`): older games miss parts.
  {
    const fbs = st.fallbacks || {};
    const gaps = [];
    // the hero clickable as an object (a view's character.object_id): its own interactions answer for `self`
    const heroObjs = new Set((s.views || []).map((v) => v.character?.object_id).filter(Boolean));
    const heroVerbs = new Set((s.objects || []).filter((o) => heroObjs.has(o.id)).flatMap((o) => (o.interactions || []).map((i) => i.verb)));
    for (const where of ['empty', 'self']) {
      const missing = ['look', 'hand', 'talk'].filter((v) => !fbs[where]?.[v]?.length && !(where === 'self' && heroVerbs.has(v)));
      if (missing.length) gaps.push(`${where} has no ${missing.join(', ')}`);
    }
    const bare = (s.items || []).filter((i) => !i.fallback?.some((l) => !/\{object\}/i.test(typeof l === 'string' ? l : l?.text ?? '')));
    if (!fbs.empty?.use_item?.length && bare.length) gaps.push(`an item on bare ground gets the stock line (${list(bare.map((i) => i.id), 4)}: no fallback without {object})`);
    rows.push({ status: gaps.length ? 'fail' : 'pass', warn: false,
      item: 'Clicks on nothing or on the hero answer in the hero\'s words (setting.fallbacks.empty and .self, or the hero\'s own object, for look, hand, talk; an item there: empty.use_item or each item\'s own fallback)',
      detail: gaps.join('; ') });
  }

  // what only eyes and ears can judge: the tour's expect checklist (tools/playthrough/tour.cjs)
  manual('Contact: hands on what they grab, seats under bottoms, feet on the floor', 'a tour stop per pose with expect.pose; read each screenshot');
  manual('The win card describes its painting, and the painting shows the moment', 'a tour stop on the win with expect.game_over "win"; read the screenshot');
  // every end card a player can get, read whole (tools/lint/end-cards.mjs assembles each variant: its reason, then the
  // epilogue parts whose `when` holds): a card with parts gets a row per variant, the plain cards one row together
  const ecs = endCards(s, prefix);
  for (const c of ecs.filter((c) => c.epilogue)) manual(`End card, read whole: ${c.title || c.result}${c.variant ? ` (${c.variant})` : ''}`, c.text);
  const plain = ecs.filter((c) => !c.epilogue);
  if (plain.length) manual(`End cards with no epilogue, read whole (${plain.length})`, plain.map((c) => `${c.title || c.result}: ${c.text}`).join(' | '));
  manual('Every line describes what is on screen; painted facts (counts, colours) match the script and the keypad', 'read the tour and the room pictures against the script');
  const pf = md.lint?.picture_facts;
  const nPf = pf && typeof pf === 'object' ? Object.keys(pf).length : 0;
  manual('Clue pictures show what the words say (metadata.lint.picture_facts)', nPf
    ? `read playthrough-out/picture-facts/${md.id || '<id>'}/index.md: ${nPf} picture(s), each cropped beside its facts (written by --showcase)`
    : 'list what the words say each clue picture shows (a drawing, a code, a count) in metadata.lint.picture_facts; --showcase then crops each picture beside its facts');
  manual('Footsteps sound like the floor (wood, rug, stone, metal)', 'listen in the game; sfx.footstep(surface=...)');
  manual('The combination is the player\'s idea: no event says it before about 20 s or the hint ladder', 'read the events and hints that name it');
  if (!routeVoices) manual('Every line on the winning route is voiced (a voiced game)', `write scripts/playthrough/route.json (then --showcase replays it), or node tools/softlock-search.mjs <adventure.json> --goal win --hint-trail (the route's unvoiced lines)`);
  return rows;
}

/** The checklist as printable lines. */
export function format(rows) {
  const mark = { pass: '[pass]', fail: '[FAIL]', manual: '[look]' };
  const n = (k) => rows.filter((r) => r.status === k).length;
  return [`Showcase checklist (agent guide → The Showcase Recipe): ${n('pass')} pass, ${n('fail')} fail, ${n('manual')} to check by eye`,
    ...rows.map((r) => `  ${mark[r.status]} ${r.item}${r.detail ? `\n         ${({ manual: 'how', pass: 'why' })[r.status] || 'fix'}: ${r.detail}` : ''}`)];
}

/** The win's last moments in each list that wins (Follow the Water round 24): `moves` when a move_object (not one run
 *  off with hide_at_end) brings something in before the winning game_over in the same action (the launch running in
 *  to her: the walk out's other shape, the ride coming for her), and `fadeBack` naming
 *  each fade_to_black that fades back up before the card: a sequence beat with it followed by the winning beat whose
 *  wait is at least the fade's seconds + hold, or whose fade beat is timed by the clock after a voiced line (the card
 *  waits for the line, which can outlast the black), or a delay_then holding the win no sooner than that. */
export function winFinale(lists, clipLen = null) {
  const isWin = (e) => e?.type === 'game_over' && /win/i.test(String(e.result ?? ''));
  const fadeOf = (es) => (es || []).find((x) => x?.type === 'visual_cue' && x.cue === 'fade_to_black');
  const black = (f) => (f.seconds ?? 1.5) + (f.hold ?? 0.8);
  const fadesBack = (f) => (f.fade_back ?? 1.2) > 0;
  let moves = false;
  const fadeBack = [];
  for (const es of lists) {
    const d = deep(es);
    const w = d.findIndex(isWin);
    if (w < 0) continue;
    if (d.slice(0, w).some((e) => e.type === 'move_object' && !e.hide_at_end)) moves = true;
    for (const e of d) {
      if (Array.isArray(e.beats)) e.beats.forEach((b, i) => {
        const f = fadeOf(b?.effects), nx = e.beats[i + 1];
        if (!(f && fadesBack(f) && nx && deep(nx.effects).some(isWin))) return;
        if (!nx.at_voice && (nx.wait ?? 0) >= black(f)) fadeBack.push(`a beat fades to black for ${black(f)} s and the card's beat waits ${nx.wait ?? 0} s`);
        // the fade on the clock while an earlier beat's voiced line may still be said: the card waits for the line
        // (timed lines wait their turn) and comes after the fade is back up (the finale before round 24)
        if (!b.after_voice && b.at_voice === undefined) {
          let k = i - 1;
          for (; k >= 0; k--) {
            if (deep(e.beats[k]?.effects).some((x) => x.type === 'message' && x.voice)) break;
            if (e.beats[k]?.after_voice) { k = -1; break; }
          }
          // round 30 (Follow the Water: the dip timed by `wait` from the boatman's beat, so a skip of his line can't
          // bring it before her walk to the boat): a clock wait that outlasts the voiced line's clip (`clipLen`,
          // measured) can't find the line still being said, so the card isn't held for it
          if (k >= 0 && clipLen) {
            const longest = Math.max(0, ...deep(e.beats[k].effects).filter((x) => x.type === 'message' && x.voice).map((x) => clipLen(x) ?? Infinity));
            const waited = e.beats.slice(k + 1, i + 1).reduce((t, x) => t + (x?.wait ?? 0), 0);
            if (waited >= longest) k = -1;
          }
          if (k >= 0) fadeBack.push(`the fade_to_black beat is timed by the clock (wait ${b.wait ?? 0} s) after a voiced line, so the card waits for the line and comes after the fade is back up (give the fade's beat after_voice)`);
        }
      });
      const f = fadeOf([e]);
      if (f && fadesBack(f)) {
        const sib = es.includes(e) ? es : null;
        for (const x of sib || []) if (x?.type === 'delay_then' && deep(x.then).some(isWin) && (x.seconds ?? 0) >= black(f))
          fadeBack.push(`a fade_to_black of ${black(f)} s and the card ${x.seconds} s after`);
      }
    }
  }
  // round 29 (Follow the Water, the Player: a Look on her at "Here! Over here!" was answered with her own Look, the
  // boatman's line never came and the card came early): a closing sequence that says lines before the win is a locked
  // moment only if one of its lines is `lock_input` (engine isLockedMoment), so clicks skip lines and wait for it.
  // `unlocked` names each winning sequence with lines and none locked.
  const unlocked = [];
  for (const es of lists) {
    for (const e of deep(es)) {
      if (!Array.isArray(e.beats) || !deep([e]).some(isWin)) continue;
      const said = deep([e]).filter((x) => x.type === 'message' && x.text);
      if (said.length && !said.some((x) => x.lock_input === true)) unlocked.push(`"${String(said[0].text).slice(0, 40)}…" (${said.length} line(s))`);
    }
  }
  return { moves, fadeBack: [...new Set(fadeBack)], unlocked: [...new Set(unlocked)] };
}
