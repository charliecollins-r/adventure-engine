#!/usr/bin/env node
// The puzzle dependency graph of an adventure, as a Mermaid flowchart: what each step needs (items, flags, object
// states), the action that takes it (an interaction, a dialogue choice, a combination), and what it gives (items,
// flags, states). By default only the main chain: the steps that lead, through what they give, to a win.
//
//   node tools/puzzle-graph.mjs adventures/blackmarsh/adventure.json [--out puzzle-graph.md] [--all]
//        [--ignore time,sched,went_out]   flags to leave out (the day loop and other bookkeeping)
//
// Pure flavour (an interaction that gives nothing) is left out. Flags set by more than 8 actions are treated as
// bookkeeping and left out too unless named in --keep.
import fs from 'fs';

const args = process.argv.slice(2);
const file = args.find((a) => !a.startsWith('--') && a.endsWith('.json'));
if (!file) { console.error('usage: puzzle-graph.mjs <adventure.json> [--out file.md] [--all] [--ignore a,b] [--keep a,b]'); process.exit(1); }
const opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
const all = args.includes('--all');
const ignore = new Set((opt('--ignore') || 'time,sched,went_out').split(',').filter(Boolean));
const keep = new Set((opt('--keep') || '').split(',').filter(Boolean));
const s = JSON.parse(fs.readFileSync(file, 'utf8'));
const objName = Object.fromEntries((s.objects || []).map((o) => [o.id, o.name || o.id]));
const itemName = Object.fromEntries((s.items || []).map((i) => [i.id, i.name || i.id]));
const VERB = { look: 'Look at', hand: 'Hand', talk: 'Talk to', move: 'Move', use_item: 'Use' };

// requirement / output keys: item:x, flag:f=v, state:o=s
const needsOf = (conds = []) => {
  const out = [];
  for (const c of conds) {
    if (c.type === 'has_item') out.push(`item:${c.item}`);
    else if (c.type === 'flag_is') out.push(`flag:${c.flag}=${c.value ?? 'true'}`);
    else if (c.type === 'object_state') out.push(`state:${c.object}=${c.state}`);
    else if (c.type === 'all_of') out.push(...needsOf(c.conditions));
    // any_of / negatives: no single requirement, left out
  }
  return out;
};
const actions = [];   // { id, label, needs: Set, gives: Set, wins }
// A room is "gated" when every way into it (a set_view in an interaction) has requirements: the chain then has to get
// there. Objects that live only in gated rooms need that room.
const gated = {};
{
  const entries = {};   // view -> [needs count of each way in]
  const scan = (effects, n) => { for (const e of effects || []) {
    if (e.type === 'set_view') (entries[e.view] ||= []).push(n);
    for (const k of ['then', 'else', 'effects']) if (Array.isArray(e[k])) scan(e[k], n + (k === 'then' && e.type === 'conditional_effect' ? 1 : 0));
    for (const b of e.beats || []) scan(b.effects, n);
    for (const ch of (e.dialogue || e).choices || []) scan(ch.then, n);
  } };
  for (const o of s.objects || []) for (const it of o.interactions || []) scan(it.then, (it.when || []).length + (it.item ? 1 : 0));
  const views = new Set(Object.entries(entries).filter(([v, ns]) => v !== s.setting?.initial_view && ns.every((n) => n > 0)).map(([v]) => v));
  for (const v of s.views || []) if (views.has(v.id)) for (const oid of v.objects || []) {
    const homes = (s.views || []).filter((x) => (x.objects || []).includes(oid)).map((x) => x.id);
    if (homes.every((h) => views.has(h))) gated[oid] = homes[0];
  }
}
function walk(effects = [], ctx) {
  for (const e of effects) {
    if (e.type === 'open_widget') {   // a keypad or other widget: solving it is part of the same action
      const w = (s.puzzle_widgets || []).find((x) => x.id === (e.widget || e.widget_id || e.id));
      if (w && !ctx.widgets?.has(w.id)) { (ctx.widgets ||= new Set()).add(w.id); walk(w.on_solve, ctx); }
    }
    if (e.type === 'add_item') ctx.gives.add(`item:${e.item}`);
    else if (e.type === 'set_view' && Object.values(gated).includes(e.view)) ctx.gives.add(`view:${e.view}`);
    else if (e.type === 'set_flag') ctx.gives.add(`flag:${e.flag}=${e.value ?? 'true'}`);
    else if (e.type === 'set_state') ctx.gives.add(`state:${e.object}=${e.state}`);
    else if (e.type === 'transform_item') ctx.gives.add(`item:${e.to || e.into || e.result}`);
    else if (e.type === 'game_over' && (e.result === 'win' || e.won)) ctx.wins = true;
    if (e.type === 'conditional_effect') {
      // the branch taken when its conditions hold needs them too
      const sub = { ...ctx, needs: new Set([...ctx.needs, ...needsOf(e.when || e.conditions)]), gives: new Set(), wins: false };
      walk(e.then, sub);
      if (sub.gives.size || sub.wins) { sub.needs.forEach((n) => ctx.needs.add(n)); sub.gives.forEach((g) => ctx.gives.add(g)); ctx.wins ||= sub.wins; }
      walk(e.else, ctx);
      continue;
    }
    for (const k of ['then', 'effects']) if (Array.isArray(e[k])) walk(e[k], ctx);
    for (const b of e.beats || []) walk(b.effects, ctx);
    const d = e.type === 'show_dialogue' ? (e.dialogue || e) : null;
    for (const ch of d?.choices || []) {
      const sub = { id: `${ctx.id}>${actions.length}`, label: `${ctx.label} › “${(ch.label || '').slice(0, 40)}”`,
        needs: new Set([...ctx.needs, ...needsOf(ch.when)]), gives: new Set(), wins: false };
      walk(ch.then, sub);
      if (sub.gives.size || sub.wins) actions.push(sub);
    }
  }
}
for (const o of s.objects || []) {
  const earlier = {};   // verb -> object states an earlier interaction caught (first match wins, so later ones need "not that")
  for (const it of o.interactions || []) {
    const before = earlier[it.verb + (it.item || '')] ||= [];
    const label = `${VERB[it.verb] || it.verb} ${it.item ? `${itemName[it.item] || it.item} on ` : ''}${objName[o.id]}`;
    const ctx = { id: `${o.id}.${it.verb}.${it.item || ''}.${actions.length}`, label, needs: new Set(needsOf(it.when)), gives: new Set(), wins: false };
    if (it.item) ctx.needs.add(`item:${it.item}`);
    for (const st of before) if (!ctx.needs.has(st.replace('!=', '='))) ctx.needs.add(st);
    if (gated[o.id]) ctx.needs.add(`view:${gated[o.id]}`);
    walk(it.then, ctx);
    if (ctx.gives.size || ctx.wins) actions.push(ctx);
    const w = it.when || [];
    if (w.length === 1 && w[0].type === 'object_state') before.push(`state:${w[0].object}!=${w[0].state}`);
    if (w.length === 1 && w[0].type === 'flag_not') before.push(`flag:${w[0].flag}=${w[0].value ?? 'true'}`);
  }
}
for (const c of s.combinations || []) {
  const ctx = { id: `combine.${c.items.join('+')}`, label: `Combine ${c.items.map((i) => itemName[i] || i).join(' + ')}`,
    needs: new Set(c.items.map((i) => `item:${i}`)), gives: new Set([`item:${c.result}`]), wins: false };
  walk(c.then, ctx);
  actions.push(ctx);
}
for (const ev of s.events || []) {   // events fire by themselves when their trigger holds
  const t = ev.trigger || {};
  const conds = t.type === 'condition' || t.conditions ? (t.conditions || []) : (t.type && t.type !== 'time_after' ? [t] : []);
  const ctx = { id: `event.${ev.id}`, label: `Event: ${ev.id.replace(/_/g, ' ')}`, needs: new Set(needsOf(conds)), gives: new Set(), wins: false };
  walk(ev.effects || ev.then, ctx);
  if (ctx.gives.size || ctx.wins) actions.push(ctx);
}
for (const v of s.views || []) {
  const ctx = { id: `view.${v.id}`, label: `Enter ${v.name || v.id}`, needs: new Set(), gives: new Set(), wins: false };
  walk(v.on_enter, ctx);
  if (ctx.gives.size) actions.push(ctx);
}

// bookkeeping flags: set by many actions
const producers = new Map();
for (const a of actions) for (const g of a.gives) producers.set(g, [...(producers.get(g) || []), a]);
for (const a of actions) for (const n of a.needs) if (n.includes('!=')) {
  const [o, st] = n.slice(6).split('!=');
  const list = [...producers].filter(([k]) => k.startsWith(`state:${o}=`) && k !== `state:${o}=${st}`).flatMap(([, l]) => l);
  producers.set(n, list);
}
const flagSetters = new Map();
for (const [k, list] of producers) if (k.startsWith('flag:')) { const f = k.slice(5).split('=')[0]; flagSetters.set(f, (flagSetters.get(f) || 0) + list.length); }
const noise = (key) => {
  if (!key.startsWith('flag:')) return false;
  const f = key.slice(5).split('=')[0];
  return !keep.has(f) && (ignore.has(f) || (flagSetters.get(f) || 0) > 8);
};
for (const a of actions) { for (const k of [...a.needs]) if (noise(k)) a.needs.delete(k); for (const k of [...a.gives]) if (noise(k)) a.gives.delete(k); }

// main chain: walk back from the winning actions through what they need
let chosen = actions.filter((a) => a.gives.size || a.wins);
if (!all) {
  const keepActs = new Set(); const seen = new Set();
  const queue = actions.filter((a) => a.wins);
  while (queue.length) {
    const a = queue.shift();
    if (keepActs.has(a)) continue;
    keepActs.add(a);
    for (const n of a.needs) {
      if (seen.has(n)) continue;
      seen.add(n);
      for (const p of producers.get(n) || []) if (!keepActs.has(p)) queue.push(p);
    }
  }
  chosen = actions.filter((a) => keepActs.has(a));
}
// merge duplicates: the same dialogue on Hand and Talk, and one action's variants (per time of day, per state)
{
  const merged = new Map();
  for (const a of chosen) {
    const label = a.label.includes(' › ') ? a.label.replace(/^(Hand|Talk to) /, '') : a.label;
    const key = `${label}|${[...a.gives].sort().join(',')}|${a.wins}`;   // only variants that give the same things
    const m = merged.get(key);
    if (m) { a.needs.forEach((n) => m.needs.add(n)); a.gives.forEach((g) => m.gives.add(g)); m.wins ||= a.wins; }
    else merged.set(key, { ...a, label, needs: new Set(a.needs), gives: new Set(a.gives) });
  }
  chosen = [...merged.values()];
  // a merged action needs only what every variant needed would be stricter; keep the union but drop needs it gives itself
  for (const a of chosen) for (const g of a.gives) a.needs.delete(g);
}
const usedKeys = new Set();
for (const a of chosen) { a.needs.forEach((k) => usedKeys.add(k)); a.gives.forEach((k) => usedKeys.add(k)); }
if (!all) for (const k of [...usedKeys]) {   // drop what the chain gives but nothing in it needs (side outputs)
  if (!chosen.some((a) => a.needs.has(k))) { usedKeys.delete(k); for (const a of chosen) a.gives.delete(k); }
}

const nid = (k) => k.replace(/[^a-zA-Z0-9]/g, '_');
const esc = (t) => String(t).replace(/"/g, "'");
const keyLabel = (k) => {
  const [kind, rest] = [k.slice(0, k.indexOf(':')), k.slice(k.indexOf(':') + 1)];
  if (kind === 'item') return `${itemName[rest] || rest}`;
  if (kind === 'view') return `in ${(s.views || []).find((v) => v.id === rest)?.name || rest}`;
  if (kind === 'flag') { const [f, v] = rest.split('='); return v === 'true' ? f : `${f} = ${v}`; }
  if (rest.includes('!=')) { const [o, st] = rest.split('!='); return `${objName[o] || o}: not ${st}`; }
  const [o, st] = rest.split('='); return `${objName[o] || o}: ${st}`;
};
const lines = ['flowchart LR'];
lines.push('  classDef item fill:#fde9b6,stroke:#9a6b00,color:#3a2800');
lines.push('  classDef flag fill:#dbe8fb,stroke:#3c64a0,color:#16294a');
lines.push('  classDef state fill:#e3f1dd,stroke:#4c7f3a,color:#1d3514');
lines.push('  classDef act fill:#ffffff,stroke:#666,color:#111');
lines.push('  classDef win fill:#ffd27a,stroke:#a35b00,color:#3a2000,font-weight:bold');
for (const k of usedKeys) {
  const kind = k.slice(0, k.indexOf(':'));
  const shape = kind === 'item' ? ['([', '])'] : kind === 'flag' ? ['{{', '}}'] : kind === 'view' ? ['[(', ')]'] : ['[/', '/]'];
  lines.push(`  ${nid(k)}${shape[0]}"${esc(keyLabel(k))}"${shape[1]}:::${kind === 'view' ? 'state' : kind}`);
}
chosen.forEach((a, i) => {
  lines.push(`  a${i}["${esc(a.label)}"]:::${a.wins ? 'win' : 'act'}`);
  for (const n of a.needs) if (usedKeys.has(n)) lines.push(`  ${nid(n)} --> a${i}`);
  for (const g of a.gives) if (usedKeys.has(g)) lines.push(`  a${i} --> ${nid(g)}`);
});
const title = s.metadata?.title || file;
const md = [`# ${title}: puzzle graph`, '',
  `Generated by \`node tools/puzzle-graph.mjs ${file}${all ? ' --all' : ''}\` from the adventure's JSON. ${all ? 'Every step that gives something.' : 'The main chain only: the steps that lead, through what they give, to the win.'} Items are gold, flags blue, object states green, actions white; the win is orange. Day-loop flags (${[...ignore].join(', ')}) and bookkeeping flags set in more than 8 places are left out.`,
  '', `${chosen.length} actions, ${usedKeys.size} items, flags and states.`, '', '```mermaid', ...lines, '```', ''].join('\n');
const out = opt('--out');
if (out) { fs.writeFileSync(out, md); console.log(`wrote ${out}: ${chosen.length} actions, ${usedKeys.size} nodes`); }
else process.stdout.write(md);
