// A win that isn't held (Halfmoon's round 24: a click during the strike, the lamp catching or the cutscene was
// answered; the log walked Amos away from the lit lamp mid-payoff and "Granite..." played over the flash). A winning
// `game_over` reached through timed staging (a play_pose's steps or `then`, a traverse's or move_object's `then`, a
// delay_then, a later sequence beat) is a climax the player watches: unless a locked moment holds it, every click in it
// is answered over the ending. Held means the staging starts inside a `sequence` that is a locked moment: one marked
// `lock_input: true` (advkit SEQ(..., locked=True)) or one that says a `lock_input` line (ADVENTURE_SCHEMA → Skipping
// talk); then its poses are part of the moment until their `then` has run, a click on a thing only skips, and a click
// on a way out waits.
//
// Read: object interactions, combinations, events and puzzle widgets' on_solve. metadata.lint.climax_hold: `true` makes
// it a warning ("climax hold", counted by --strict), or {allow: [where]} with it on; without it, every game gets it as
// an advisory note ("climax hold advisory", never failing --strict). One warning per action.
import { list } from './util.mjs';

const isWin = (e) => e?.type === 'game_over' && /win/i.test(String(e.result ?? ''));
const lockedSeq = (e) => e?.type === 'sequence' && (e.lock_input === true || /"lock_input":\s*true/.test(JSON.stringify(e.beats || [])));

export function find(s) {
  const out = [];
  // timed: on the way through staging that plays out over time; held: inside a locked sequence
  const walk = (es, timed, held, how) => {
    let hit = null;
    // a list, or one effect written on its own (The Harvest's delay_then chains are single effects)
    const list = Array.isArray(es) ? es : es && typeof es === 'object' ? [es] : [];
    for (const e of list) {
      if (!e || typeof e !== 'object') continue;
      if (isWin(e) && timed && !held) return how;
      const h = held || lockedSeq(e);
      const sub = (l, t, why) => { if (!hit) hit = walk(l, t, h, why); };
      if (e.type === 'play_pose') {
        for (const st of Array.isArray(e.steps) ? e.steps : []) sub(st?.effects, true, how || 'a play_pose');
        sub(e.then, true, how || 'a play_pose');
      } else if (e.type === 'traverse' || e.type === 'move_object' || e.type === 'start_hiding') sub(e.then, true, how || `a ${e.type}`);
      else if (e.type === 'delay_then') { sub(e.then, true, how || 'a delay_then'); sub(e.chain, true, how || 'a delay_then'); }
      else if (e.type === 'sequence') (Array.isArray(e.beats) ? e.beats : []).forEach((b, i) => sub(b?.effects, timed || i > 0, how || (i > 0 ? 'a later sequence beat' : null)));
      else if (e.type === 'play_cutscene') sub(e.then, true, how || 'a cutscene');
      else for (const k of ['then', 'else', 'effects']) if (Array.isArray(e[k])) sub(e[k], timed, how);
      for (const c of Array.isArray(e.choices) ? e.choices : []) sub(c?.then, timed, how);
    }
    return hit;
  };
  const scan = (es, where) => { const how = walk(es, false, false, null); if (how) out.push({ where, how }); };
  for (const o of s.objects || []) for (const it of o.interactions || []) scan(it?.then, `${o.id} ${it?.verb ?? '?'}${it?.item ? ' ' + it.item : ''}`);
  for (const c of s.combinations || []) scan(c?.then, `combine ${(c.items || []).join('+')}`);
  for (const ev of s.events || []) scan(ev?.effects, `event ${ev?.id}`);
  for (const w of s.puzzle_widgets || []) scan(w?.on_solve, `widget ${w?.id}`);
  return out;
}

export function check(s) {
  const opt = s.metadata?.lint?.climax_hold;
  const allow = new Set(opt && typeof opt === 'object' && Array.isArray(opt.allow) ? opt.allow : []);
  const found = find(s).filter((f) => !allow.has(f.where));
  if (!found.length) return [];
  const label = opt ? 'climax hold' : 'climax hold advisory';
  return [`${label}: ${found.length} win(s) come after staging no locked moment holds, so a click mid-climax is answered over the ending: ${list(found.map((f) => `${f.where} (after ${f.how})`), 4)}; put the staging in a sequence with lock_input: true (advkit SEQ(..., locked=True)) or say its lines lock_input`];
}
