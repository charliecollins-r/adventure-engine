// A line said over a pose with no mouth (Halfmoon's round 24, Ground Rule 27: the hero always talks on screen): the
// hero's own voiced line said while one of his poses stands in for him (a play_pose step with his `sprite_set`, or a
// pose object in his place) keeps his mouth shut if that set or object has no mouth art (`talk_overlay`, `talk` or
// `mouth`): Amos said every line kneeling, reaching, pouring, winding, fishing and holding the book with a still face.
// Draw one by code with no new pictures: advkit.sprites.drawn_mouth_overlay (Halfmoon's build_pose_talk.py,
// Blackmarsh's build_gus_talk.py).
//
// Read: every effect list (object interactions, combinations, events, views' on_enter, puzzle widgets' on_solve); a
// play_pose is said over when a voiced hero line (no other `speaker`, not radio or telepathic, `lip_sync` not false)
// is in the same list, in the same sequence beat, or in one of its own steps' effects, or when the pose is held for a
// line (`ends_with_line`). A pose with `hide_player: false` (someone else's reaction beside him) is not his.
// metadata.lint.pose_mouth: `true` makes it a warning ("pose mouth", counted by --strict), or {allow: [set or object
// ids]} (a pose seen from behind, a face too small) with it on; without it, every game gets it as an advisory note
// ("pose mouth advisory", never failing --strict). One warning per pose set or object, naming where it is said.
import { list } from './util.mjs';

const norm = (x) => String(x ?? '').trim().toLowerCase();
const hasMouth = (sp) => !!(sp && (sp.talk_overlay || sp.talk || sp.mouth));

export function find(s) {
  const hero = norm(s.character?.name);
  const sets = s.character?.sprite_sets || {};
  const objs = new Map((s.objects || []).map((o) => [o.id, o]));
  const heroLine = (e) => e?.type === 'message' && typeof e.voice === 'string' && e.voice
    && e.style !== 'radio' && e.style !== 'telepathic' && e.lip_sync !== false
    && (!e.speaker || norm(e.speaker) === hero) && !(e.portrait && typeof e.portrait === 'object' && e.portrait.name && norm(e.portrait.name) !== hero);
  const bad = new Map();   // set or object id -> [where]
  // from: the first step on screen while the line is said (a line in a later step's own effects is said from there on:
  // Tilly's reach, said on the hold step that has her mouth, not over the climb before it)
  const note = (pose, where, from = 0) => {
    if (pose.hide_player === false) return;
    for (const st of (pose.steps || []).slice(from)) {
      if (!st || typeof st !== 'object') continue;
      let id = null, ok = true;
      if (st.sprite_set) { id = st.sprite_set; ok = hasMouth(sets[st.sprite_set]); }
      else if (st.object) { id = st.object; ok = hasMouth(objs.get(st.object)?.sprite); }
      if (id && !ok) (bad.get(id) || bad.set(id, []).get(id)).push(where);
    }
  };
  const walk = (es, where) => {
    if (!Array.isArray(es)) return;
    const said = es.some(heroLine);
    for (const e of es) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'play_pose') {
        const own = (e.steps || []).findIndex((st) => (st?.effects || []).some(heroLine));
        if (said) note(e, where);
        else if (own >= 0) note(e, where, own);
        else if (e.ends_with_line === true) note(e, where);
      }
      for (const k of ['then', 'else', 'effects', 'chain']) if (Array.isArray(e[k])) walk(e[k], where);
      for (const b of e.beats || []) walk(b?.effects, where);
      for (const st of e.steps || []) walk(st?.effects, where);
      for (const c of e.choices || []) walk(c?.then, where);
    }
  };
  for (const o of s.objects || []) for (const it of o.interactions || []) walk(it?.then, `${o.id} ${it?.verb ?? '?'}${it?.item ? ' ' + it.item : ''}`);
  for (const c of s.combinations || []) walk(c?.then, `combine ${(c.items || []).join('+')}`);
  for (const ev of s.events || []) walk(ev?.effects, `event ${ev?.id}`);
  for (const v of s.views || []) walk(v?.on_enter, `view ${v?.id} on_enter`);
  for (const w of s.puzzle_widgets || []) walk(w?.on_solve, `widget ${w?.id}`);
  return bad;
}

export function check(s) {
  const opt = s.metadata?.lint?.pose_mouth;
  const allow = new Set(opt && typeof opt === 'object' && Array.isArray(opt.allow) ? opt.allow : []);
  const label = opt ? 'pose mouth' : 'pose mouth advisory';
  const out = [];
  for (const [id, where] of find(s)) {
    if (allow.has(id)) continue;
    const uniq = [...new Set(where)];
    out.push(`${label}: the hero speaks over his pose "${id}", which has no mouth art (talk_overlay, talk or mouth), so his face stays shut on ${uniq.length} line(s): ${list(uniq, 3)}; draw one by code (advkit.sprites.drawn_mouth_overlay) or metadata.lint.pose_mouth.allow it with why`);
  }
  return out;
}
