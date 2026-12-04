// The Showcase Recipe (agent guide, .claude/skills/scenario-builder/SKILL.md) as a checklist: every item a machine
// can check is checked (pass or fail), and the ones only eyes can judge are listed as manual, with how to check them.
// `validate-scenario.mjs --showcase` prints it; each fail is also a warning. checklist(scenario, { dir }) -> rows of
// { status: 'pass' | 'fail' | 'manual', item, detail }. Tests: node --test tools/test/lint.test.mjs
import { existsSync, readFileSync } from 'fs';
import { join } from 'path';
import { deep, list } from './util.mjs';

const SAYS = new Set(['message', 'random_message']);
/** Every effect list in the scenario (any array of objects with a `type`), flattened through nested lists. */
const allEffects = (s) => {
  const out = [];
  (function walk(x) {
    if (Array.isArray(x)) { if (x.some((e) => e && typeof e.type === 'string')) out.push(...x); x.forEach(walk); }
    else if (x && typeof x === 'object') Object.values(x).forEach(walk);
  })(s);
  return deep(out);
};

export function checklist(s, { dir = '.', prefix = '' } = {}) {
  const st = s.setting || {}, md = s.metadata || {}, ch = s.character || {};
  const rows = [];
  const row = (ok, item, detail = '') => rows.push({ status: ok ? 'pass' : 'fail', item, detail: ok ? '' : detail });
  const manual = (item, detail) => rows.push({ status: 'manual', item, detail });
  const effects = allEffects(s);
  const objOf = Object.fromEntries((s.objects || []).map((o) => [o.id, o]));
  const sets = ch.sprite_sets || {};

  // 1. The opening: dropped into the room, the hero speaking, beat by beat on his voice
  const first = (s.phases || [])[0];
  const opening = deep(first?.on_enter || []);
  const staged = opening.some((e) => e.type === 'sequence' && (e.beats || []).some((b) => b.after_voice)) || !!st.prologue || opening.some((e) => e.type === 'play_cutscene');
  row(!!st.wake || !!st.prologue, 'The opening drops the player into the room (setting.wake, or a playable setting.prologue)', 'set setting.wake (a short fade_seconds), or a setting.prologue');
  row(staged, 'The opening is the hero speaking, beat by beat (a sequence with after_voice in the first phase\'s on_enter; advkit.voice.talk)', 'play the intro as voiced message beats in one sequence with after_voice');

  // 2. Poses: every physical action shows something; a talking hero moves his mouth
  const poses = effects.filter((e) => e.type === 'play_pose' || (e.type === 'start_hiding' && e.object) || e.type === 'traverse' || (e.type === 'set_character' && (e.sprite_set || e.frame != null)));
  row(poses.length > 0, 'The hero has poses for his physical actions (play_pose, a hiding pose, traverse)', 'give the hero a pose for each physical interaction (riding, sitting, tugging, climbing)');
  const flat = [];
  const inScope = new Set((s.views || []).filter((v) => !prefix || v.id.startsWith(prefix)).flatMap((v) => v.objects || []));
  for (const o of s.objects || []) {
    if (!inScope.has(o.id) || (o.interactions || []).some((it) => deep(it.then || []).some((e) => e.type === 'set_view'))) continue;   // in scope, not a door
    const frames = o.sprite ? (o.sprite.frames || (o.sprite.columns || 1) * (o.sprite.rows || 1)) : 0;
    if (frames < 2 || o.pass_through || o.sprite.pass_through) continue;   // a creature or a thing that moves (an animated sprite)
    for (const it of o.interactions || []) {
      if (it.verb !== 'hand') continue;
      const d = deep(it.then || []);
      if (d.length && d.every((e) => SAYS.has(e.type))) { flat.push(o.id); break; }
    }
  }
  row(!flat.length, 'A Hand on an animated sprite (a creature, a thing that moves) does something you see or hear, not only a line', `give these a play_pose, a play_sound or a play_animation: ${list(flat, 6)}`);
  if (ch.lip_sync) {
    const talks = Object.values(sets).some((ss) => ss && (ss.talk || ss.talk_overlay)) || !!ch.talk_overlay || Object.values(objOf).some((o) => o.sprite?.mouth) || Object.values(sets).some((ss) => ss?.mouth);
    row(talks, 'character.lip_sync has mouths to move (a talk set, talk_overlay patches or a mouth)', 'add a talk sheet cut to talk_overlay patches (advkit.sprites.talk_overlay), or mouth points');
  }

  // 3. Puzzles: the clue is shown once it is held, the points add up to about 20
  for (const w of s.puzzle_widgets || []) {
    if (w.type !== 'keypad' || !w.reference) continue;
    const when = w.reference.when || [];
    row(when.some((c) => c?.type === 'has_item' || c?.type === 'flag_is'), `Keypad ${w.id} shows its reference once the hero holds the clue (reference.when)`, 'set reference.when: [{type: "has_item", item: <the clue>}]');
  }
  const scores = new Map();
  for (const e of effects) if (e.type === 'add_score' && e.id) scores.set(e.id, e.points || 0);
  const total = [...scores.values()].reduce((a, b) => a + b, 0);
  if (!prefix) row(total > 0 && st.max_score === total, 'Points for each step (add_score with ids, about 20 in a one-room game; setting.max_score equal to their sum)', `the points on offer add up to ${total}, setting.max_score is ${st.max_score ?? 'unset'}`);

  // 4. The ending: a walk-out, a title, a first-person line with its voice
  const wins = effects.filter((e) => e.type === 'game_over' && /win/i.test(String(e.result ?? '')));
  row(wins.some((e) => e.title && e.voice), 'The win has a title and a voiced first-person line (Ground Rule 15)', 'give the winning game_over a title, a reason in the hero\'s words and its voice');
  row(effects.some((e) => e.type === 'traverse' && (e.hide_at_end || e.front)) || effects.some((e) => e.type === 'play_pose' && deep(e.then || []).some((x) => x.type === 'game_over')), 'The hero walks out at the end (traverse with front / hide_at_end, the win in its then)', 'walk him out through the doorway before the win card');

  // 5. Sound
  row(!!st.music || (s.views || []).some((v) => v.music), 'Music (setting.music; tools/chiptune.py stands in)', 'add setting.music');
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

  // what only eyes and ears can judge: the tour's expect checklist (tools/playthrough/tour.cjs)
  manual('Contact: hands on what they grab, seats under bottoms, feet on the floor', 'a tour stop per pose with expect.pose; read each screenshot');
  manual('The win card describes its painting, and the painting shows the moment', 'a tour stop on the win with expect.game_over "win"; read the screenshot');
  manual('Every line describes what is on screen; painted facts (counts, colours) match the script and the keypad', 'read the tour and the room pictures against the script');
  manual('Footsteps sound like the floor (wood, rug, stone, metal)', 'listen in the game; sfx.footstep(surface=...)');
  manual('The combination is the player\'s idea: no event says it before about 20 s or the hint ladder', 'read the events and hints that name it');
  manual('Every line on the winning route is voiced (a voiced game)', `node tools/softlock-search.mjs <scenario.json> --goal win --hint-trail (the route's unvoiced lines)`);
  return rows;
}

/** The checklist as printable lines. */
export function format(rows) {
  const mark = { pass: '[pass]', fail: '[FAIL]', manual: '[look]' };
  const n = (k) => rows.filter((r) => r.status === k).length;
  return [`Showcase checklist (agent guide → The Showcase Recipe): ${n('pass')} pass, ${n('fail')} fail, ${n('manual')} to check by eye`,
    ...rows.map((r) => `  ${mark[r.status]} ${r.item}${r.detail ? `\n         ${r.status === 'manual' ? 'how' : 'fix'}: ${r.detail}` : ''}`)];
}
