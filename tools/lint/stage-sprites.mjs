// Two stages of one thing on screen at once (Halfmoon Ledge's round 22: the schooner drawn at one stage of her approach
// stayed in the lamp room's glass while the picture of her going about came in beside it). A thing that changes by
// stages is drawn as one sprite object a stage (`schooner_light_1`, `_2`, …, each with a `visible_when`), and often
// as a further sprite shown by an effect at the payoff. Two such sprites in one view whose drawn boxes overlap must
// never show together: each pair needs a flag that one requires and the other forbids (flag_is / flag_not), or, for a
// sprite shown by an effect, a flag set earlier in the same effects (or in the interaction's `when`) that the other's
// `visible_when` forbids. This lint finds the pairs it can't prove apart: a numbered sprite (id ending in _<n>)
// overlapping another sprite of its family (the same id without the number) or any sprite a show_object / move_object /
// play_animation brings in. Fix the `visible_when` (add the later stage's flag as a flag_not), or accept a pair that
// is meant to overlap in metadata.lint.stage_sprites: {"<a>+<b>": "why"}. (`--strict` fails on it.)

import { implications } from './end-cards.mjs';

const stem = (id) => id.replace(/_\d+$/, '');
const numbered = (id) => /_\d+$/.test(id);

/** A condition list as {flag: true|false} literals it requires (composites and other types are left out). */
function literals(when) {
  const out = {};
  for (const c of Array.isArray(when) ? when : []) {
    if (!c || typeof c !== 'object') continue;
    if (c.type === 'flag_is') out[c.flag] = String(c.value ?? 'true') === 'true';
    else if (c.type === 'flag_not') out[c.flag] = String(c.value ?? 'true') !== 'true';
  }
  return out;
}
const clash = (a, b) => Object.keys(a).some((f) => f in b && a[f] !== b[f]);
/** The literals with what they imply (end-cards' implications: the clock ladder, schooner_4 → schooner_3): a flag
 *  true makes what it implies true, a flag false makes what implies it false. */
function close(lits, imp) {
  const out = { ...lits };
  let grew = true;
  while (grew) {
    grew = false;
    for (const [a, bs] of imp) for (const b of bs) {
      if (out[a] === true && !(b in out)) { out[b] = true; grew = true; }
      if (out[b] === false && !(a in out)) { out[a] = false; grew = true; }
    }
  }
  return out;
}

/** Every effect that shows an object, with the flags known to hold there: the interaction's or event's `when`,
 *  set_flags earlier in the same list or in the lists around it, and a conditional_effect's `if`. */
function shows(s) {
  const out = [];
  const walkList = (list, known) => {
    if (!Array.isArray(list)) return;
    let k = { ...known };
    for (const e of list) {
      if (!e || typeof e !== 'object') continue;
      if (e.type === 'set_flag' && e.flag) k = { ...k, [e.flag]: String(e.value ?? 'true') === 'true' };
      if ((e.type === 'show_object' || e.type === 'play_animation') && e.object) out.push({ id: e.object, known: k });
      if (e.type === 'conditional_effect') {
        walkList(e.then, { ...k, ...literals(e.if ?? e.when ?? e.condition) });
        walkList(e.else, k);
      }
      for (const key of ['then', 'effects', 'chain', 'beats', 'steps', 'also_then']) {
        if (e.type === 'conditional_effect' && (key === 'then')) continue;
        const v = e[key];
        if (!Array.isArray(v)) continue;
        if (key === 'beats' || key === 'steps') v.forEach((x) => walkList(x?.effects, k));   // each beat's own effects
        else walkList(v, k);                                                                 // a list of effects, in order
      }
    }
  };
  for (const o of s.objects ?? []) for (const i of o.interactions ?? []) walkList(i.then, literals(i.when));
  for (const ev of s.events ?? []) walkList(ev.effects ?? ev.then, literals(ev.trigger ? [ev.trigger] : ev.when));
  for (const it of s.items ?? []) for (const i of it.interactions ?? []) walkList(i.then, literals(i.when));
  return out;
}

function box(o) {
  const sp = o.sprite; if (!sp || !o.position) return null;
  const sc = sp.scale ?? 1, w = (sp.frame_width ?? 0) * sc, h = ((sp.frame_height ?? 0) * sc) / 0.75;
  return { x0: o.position.x - w / 2, x1: o.position.x + w / 2, y0: o.position.y - h, y1: o.position.y };
}
function overlap(a, b) {
  const w = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0), h = Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0);
  if (w <= 0 || h <= 0) return 0;
  return (w * h) / Math.max(1, Math.min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0)));
}

export function find(s, ctx = {}) {
  const imp = implications(s);
  const lit = (w) => close(literals(w), imp);
  const objs = new Map((s.objects ?? []).map((o) => [o.id, o]));
  const shown = shows(s);
  const out = [];
  for (const v of s.views ?? []) {
    if (ctx.prefix && !v.id.startsWith(ctx.prefix)) continue;
    const here = (v.objects ?? []).map((id) => objs.get(id)).filter((o) => o?.sprite);
    for (let i = 0; i < here.length; i++) for (let j = i + 1; j < here.length; j++) {
      let a = here[i], b = here[j];
      const family = stem(a.id) === stem(b.id) && (numbered(a.id) || numbered(b.id));
      const aBrought = shown.some((x) => x.id === a.id), bBrought = shown.some((x) => x.id === b.id);
      const staged = (numbered(a.id) && a.visible_when && bBrought && !b.visible_when)
        || (numbered(b.id) && b.visible_when && aBrought && !a.visible_when);
      if (!family && !staged) continue;
      const ba = box(a), bb = box(b);
      if (!ba || !bb || overlap(ba, bb) < 0.3) continue;
      let together = false;
      if (a.visible_when && b.visible_when) together = !clash(lit(a.visible_when), lit(b.visible_when));
      else {
        if (!a.visible_when) [a, b] = [b, a];          // a: the staged one with visible_when; b: shown by effects
        if (!a.visible_when) continue;
        const wa = lit(a.visible_when);
        together = shown.filter((x) => x.id === b.id).some((x) => !clash(wa, close(x.known, imp)));
      }
      if (together) out.push({ view: v.id, a: a.id, b: b.id });
    }
  }
  return out;
}

export function check(s, ctx = {}) {
  const ok = s.metadata?.lint?.stage_sprites ?? {};
  return find(s, ctx).filter((f) => !ok[`${f.a}+${f.b}`] && !ok[`${f.b}+${f.a}`]).map((f) =>
    `stage sprites together: in ${f.view}, ${f.a} and ${f.b} draw one thing at two stages in the same place, and ` +
    'nothing keeps them apart (no flag one requires and the other forbids): both can show at once. Add the later ' +
    `stage's flag to the earlier one's visible_when as a flag_not, or accept the pair in metadata.lint.stage_sprites with why`);
}
