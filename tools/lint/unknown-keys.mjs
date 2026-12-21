// Unknown keys: a key the engine doesn't read is a feature the builder thinks is on and isn't (a typo, a field from
// another node, a field nothing implements). Keys come from tools/schema-keys.json (built from types.ts).
// Also: effect and condition `type`s the engine has no case for (they do nothing, silently).
import { loadSchemaKeys } from './schema-keys.mjs';
import { didYouMean, list } from './util.mjs';

const COND_LISTS = new Set(['when', 'conditions', 'safe_when', 'active_when', 'visible_when', 'music_when', 'masked_when']);
const EFFECT_LISTS = new Set(['then', 'else', 'effects', 'on_enter', 'on_caught', 'on_empty', 'on_strike', 'on_solve', 'on_fail', 'on_max_fail']);

export function check(s, ctx = {}, keys = loadSchemaKeys()) {
  if (!keys) return [];
  const K = keys.kinds;
  const known = Object.fromEntries(Object.entries(K).map(([k, v]) => [k, new Set(v.keys)]));
  const unread = Object.fromEntries(Object.entries(K).map(([k, v]) => [k, new Set(v.unread)]));
  const effectTypes = new Set(K.effect.types), condTypes = new Set(K.condition.types);
  const prefix = ctx.prefix || '';
  const found = new Map();   // "kind\0key\0note" → [where...]
  const seen = new Set();
  const add = (kind, key, where, note) => {
    const k = `${kind}\0${key}\0${note || ''}`;
    if (!found.has(k)) found.set(k, []);
    found.get(k).push(where);
  };
  const node = (kind, n, where) => {
    if (!n || typeof n !== 'object' || Array.isArray(n) || seen.has(n)) return;
    seen.add(n);
    for (const key of Object.keys(n)) {
      if (unread[kind].has(key)) { add(kind, key, where, 'unread'); continue; }
      if (known[kind].has(key)) continue;
      add(kind, key, where);
    }
  };
  const conds = (cs, where) => {
    if (!Array.isArray(cs)) return;
    for (const c of cs) {
      if (!c || typeof c !== 'object' || seen.has(c)) continue;
      node('condition', c, `${where} (${c.type})`);
      if (c.type && !condTypes.has(c.type) && c.type !== 'timer') add('condition', c.type, where, 'type');
      conds(c.conditions, where);
    }
  };
  const effs = (es, where) => {
    if (!Array.isArray(es)) return;
    for (const e of es) {
      if (!e || typeof e !== 'object' || seen.has(e)) continue;
      node('effect', e, `${where} (${e.type})`);
      if (e.type && !effectTypes.has(e.type)) add('effect', e.type, where, 'type');
      conds(e.when, where);
      for (const k of ['then', 'else', 'effects']) effs(e[k], where);
      for (const b of e.beats || []) effs(b.effects, where);
      for (const st of e.steps || []) effs(st?.effects, where);
      for (const ch of e.choices || []) { node('dialogue_choice', ch, where); conds(ch.when, where); effs(ch.then, where); }
    }
  };
  const inScope = (vid) => !prefix || String(vid).startsWith(prefix);

  node('adventure', s, '(root)');
  node('metadata', s.metadata, 'metadata');
  node('setting', s.setting, 'setting');
  const viewOfObj = new Map();
  for (const v of s.views || []) {
    for (const id of v.objects || []) if (!viewOfObj.has(id)) viewOfObj.set(id, v.id);
    if (!inScope(v.id)) continue;
    node('view', v, v.id);
    for (const h of v.hints || []) { node('view_hint', h, `${v.id} hint`); conds(h.when, `${v.id} hint`); }
    if (v.walk_area) node('walk_area', v.walk_area, `${v.id}.walk_area`);
    (v.particles || []).forEach((pe, i) => { node('particle_emitter', pe, `${v.id}.particles #${i + 1}`); conds(pe?.when, `${v.id}.particles #${i + 1}`); });
    for (const wv of v.walk_area_variants || []) { node('walk_area', wv.walk_area, `${v.id}.walk_area_variants`); conds(wv.when, v.id); }
    if (v.character) node('view_character', v.character, `${v.id}.character`);
    effs(v.on_enter, `${v.id} on_enter`);
  }
  for (const o of s.objects || []) {
    const vid = viewOfObj.get(o.id);
    if (prefix && !(vid && inScope(vid))) continue;
    node('object', o, o.id);
    if (o.sprite) node('sprite', o.sprite, `${o.id}.sprite`);
    for (const it of o.interactions || []) {
      const w = `${o.id} [${it.verb}]`;
      node('interaction', it, w); conds(it.when, w); effs(it.then, w);
    }
  }
  for (const it of s.items || []) {
    node('item', it, `item ${it.id}`);
    for (const x of it.examine || []) { conds(x.when, `item ${it.id}`); effs(x.then, `item ${it.id}`); }
  }
  for (const c of s.combinations || []) { const w = `combination ${(c.items || []).join('+')}`; node('combination', c, w); conds(c.conditions, w); effs(c.then, w); }
  if (s.character) {
    node('character', s.character, 'character');
    for (const [k, ss] of Object.entries(s.character.sprite_sets || {})) node('sprite_set', ss, `character.sprite_sets.${k}`);
  }
  for (const p of s.patrols || []) {
    node('patrol', p, `patrol ${p.id}`);
    if (p.sprite) node('sprite', p.sprite, `patrol ${p.id}.sprite`);
    (p.stops || []).forEach((st, i) => { node('patrol_stop', st, `patrol ${p.id} stop #${i + 1}`); conds(st.safe_when, `patrol ${p.id} stop #${i + 1}`); });
    conds(p.when, `patrol ${p.id}`); effs(p.on_caught, `patrol ${p.id} on_caught`);
  }
  // setting.secrets: each secret's keys (its `when` is swept below with every other condition list)
  if (known.secret) (Array.isArray(s.setting?.secrets) ? s.setting.secrets : []).forEach((x, i) => node('secret', x, `setting.secrets[${i}]${x?.id ? ` (${x.id})` : ''}`));
  // an intro particles effect written as a room emitter (`kind`): the emitter's keys, less those a scene can't read
  if (known.intro_emitter) {
    const INTRO_UNREAD = new Set(['when', 'anchor', 'threshold']);
    (s.setting?.intro_scenes || []).forEach((sc, i) => (sc?.effects || []).forEach((e, j) => {
      if (!e || e.type !== 'particles' || typeof e.kind !== 'string') return;
      const where = `setting.intro_scenes[${i}].effects[${j}]`;
      for (const key of Object.keys(e)) {
        if (INTRO_UNREAD.has(key)) add('intro_emitter', key, where, 'intro');
        else if (!known.intro_emitter.has(key)) add('intro_emitter', key, where);
      }
    }));
  }
  // effect and condition lists everywhere else (events, meters, pursuers, widgets, actions, dev skips, status lines)
  (function sweep(x, where, key) {
    if (Array.isArray(x)) {
      if (COND_LISTS.has(key)) conds(x, where);
      else if (EFFECT_LISTS.has(key)) effs(x, where);
      else x.forEach((v) => sweep(v, where, null));
      return;
    }
    if (!x || typeof x !== 'object') return;
    // an event's trigger is one condition, not a list: an unknown type there is true at once (the engine's default)
    if (key === 'trigger') { conds([x], where); return; }
    for (const [k, v] of Object.entries(x)) {
      if (k === 'intro_scenes' || k === 'cutscenes') continue;   // cinematic scenes: their own effect format
      if (k === 'views' || k === 'objects') continue;            // walked above (scoped by --views)
      sweep(v, x.id ? `${where ? where + ' › ' : ''}${x.id}` : where, k);
    }
  })(s, '', null);

  const out = [];
  for (const [k, where] of found) {
    const [kind, key, note] = k.split('\0');
    const at = `${where.length > 1 ? `${where.length}x: ` : ''}${list([...new Set(where)], 4)}`;
    if (note === 'intro') { out.push(`unknown key "${key}" on an intro emitter: a scene has no state, so the intro doesn't read it; delete it (${at})`); continue; }
    if (note === 'unread') { out.push(`unknown key "${key}" on ${kind}: types.ts declares it but nothing in the engine or player reads it, so it does nothing; delete it (${at})`); continue; }
    if (note === 'type') {
      const pool = kind === 'effect' ? effectTypes : condTypes;
      const dym = didYouMean(key, pool);
      out.push(`unknown ${kind} type "${key}": the engine has no such ${kind}, so it ${kind === 'effect' ? 'does nothing' : 'is always true (the engine passes a condition it doesn\'t know: an event with it fires on the first action)'}${dym ? ` (did you mean "${dym}"?)` : ''} (${at})`);
      continue;
    }
    const dym = didYouMean(key, known[kind]);
    const elsewhere = Object.entries(known).filter(([kk, ks]) => kk !== kind && ks.has(key)).map(([kk]) => kk);
    const hint = dym ? ` (did you mean "${dym}"?)` : elsewhere.length ? ` (that key belongs on ${elsewhere.slice(0, 3).join(' / ')})` : '';
    out.push(`unknown key "${key}" on ${kind}: the engine doesn't read it${hint} (${at})`);
  }
  return out;
}
