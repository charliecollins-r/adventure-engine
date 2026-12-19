// A fair hunt (ADVENTURE_SCHEMA → Patrols; agent guide → Ground Rules): a hunter is heard 6 s or more ahead, every
// room it sweeps has a hiding spot that answers it or a way out to a room it isn't in, the room's hint names the
// danger while it is near, and the first catch lets you go. Each rule was learnt from a panel complaint.
import { deep, condsDeep, list } from './util.mjs';

/** Does this patrol's leg in `from` overlap the time it spends in `to`, warning included (on its circular sweep)? */
function busy(p, fromStops, toStops) {
  const T = p.period, warn = p.warn_seconds ?? 5;
  const overlap = (a0, a1, b0, b1) => {   // intervals on a circle of length T
    for (const k of [-1, 0, 1]) if (a0 < b1 + k * T && b0 + k * T < a1) return true;
    return false;
  };
  return fromStops.some((f) => toStops.some((t) => overlap(f.enter - warn, f.leave, t.enter, t.leave)));
}

const nearThis = (cs, id) => condsDeep(cs).some((c) => c.type === 'patrol_near' && c.patrol === id);

export function check(s, ctx = {}) {
  const prefix = ctx.prefix || '';
  const out = [];
  const viewOf = Object.fromEntries((s.views || []).map((v) => [v.id, v]));
  const objOf = Object.fromEntries((s.objects || []).map((o) => [o.id, o]));
  const shortWarn = [], noGrace = [], hintless = [];
  for (const p of s.patrols || []) {
    const stops = p.stops || [];
    const rooms = [...new Set(stops.flatMap((st) => st.views || []))].filter((v) => viewOf[v] && (!prefix || v.startsWith(prefix)));
    if (!rooms.length) continue;
    const sensing = stops.length && stops.every((st) => st.sense);   // seen walking in the room; no warning before it comes
    if (!sensing && (p.warn_seconds ?? 5) < 6) shortWarn.push(`${p.id} (${p.warn_seconds ?? '5, the default'})`);
    // the first catch ends the game: a game_over straight in on_caught, not inside a conditional_effect (a grace)
    if ((p.on_caught || []).some((e) => e.type === 'game_over')) noGrace.push(p.id);
    const trapped = [], noHint = [];
    for (const vid of rooms) {
      const v = viewOf[vid];
      if (v.back_label) continue;   // a close-up belongs to the room it was opened from
      const legs = stops.filter((st) => (st.views || []).includes(vid));
      const objs = (v.objects || []).map((id) => objOf[id]).filter(Boolean);
      const hides = objs.some((o) => (o.interactions || []).some((it) => it.verb === 'hand'
        && deep(it.then).some((e) => e.type === 'start_hiding' || e.type === 'play_pose')
        && (!(it.when || []).length || nearThis(it.when, p.id))));
      const escapes = objs.some((o) => (o.interactions || []).some((it) => it.verb === 'move'
        && deep(it.then).some((e) => {
          if (e.type !== 'set_view' || !viewOf[e.view] || e.view === vid) return false;
          const there = stops.filter((st) => (st.views || []).includes(e.view));
          return !there.length || !busy(p, legs, there);
        })));
      const otherwise = legs.some((st) => st.sense || (st.safe_when || []).length);   // stand still in a shadow, up on a ledge
      if (!hides && !escapes && !otherwise) trapped.push(vid);
      if (!(v.hints || []).some((h) => nearThis(h.when, p.id))) noHint.push(vid);
    }
    if (trapped.length) out.push(`fair hunt: patrol ${p.id} sweeps ${trapped.length} room(s) with no hiding spot that answers it (a Hand whose "when" has patrol_near "${p.id}", first on the object, that runs start_hiding) and no Move out to a room it isn't in by then: once it's heard there is nothing to do but wait to be caught. ${list(trapped, 6)}`);
    if (noHint.length) hintless.push([p.id, noHint]);
  }
  if (hintless.length) {
    const n = hintless.reduce((a, [, vs]) => a + vs.length, 0);
    out.push(`fair hunt: ${n} room(s) a patrol sweeps have no hint for when it's near (a view hint whose "when" has patrol_near on it, placed last so it wins: "Something's coming. Hide, or get out."): ` +
      hintless.map(([id, vs]) => `${id} in ${list(vs, 3)}`).slice(0, 6).join('; ') + (hintless.length > 6 ? `; … ${hintless.length - 6} more patrols` : ''));
  }
  if (shortWarn.length) out.push(`fair hunt: ${shortWarn.length} patrol(s) warn less than 6 s ahead (warn_seconds): give players 6 to 9 s to hear it, think and act: ${list(shortWarn, 6)}`);
  if (noGrace.length) out.push(`fair hunt: ${noGrace.length} patrol(s) end the game on the first catch (a game_over straight in on_caught): let the first catch go with a warning, in a conditional_effect on a flag (The Harvest's drone_grace), so a player learns the rule before it kills: ${list(noGrace, 6)}`);
  return out;
}
