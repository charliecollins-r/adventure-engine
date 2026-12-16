// Meter on_empty that moves the hero: a set_view anywhere inside meters[].on_empty (a delay, a sequence beat, a
// pose's then, a dialogue choice) carries him to another room the moment a meter runs out, wherever he is. Follow the
// Water's collapse did this: running out of water put the pilot back at the crash site, undoing the walk to the river.
// A collapse that is recovered from belongs where he is (a fade, a line, the meter refilled); a meter that must end
// somewhere is a game_over or a checkpoint. A move that is meant (a faint carries him home) is accepted with why in
// metadata.lint.meter_set_view: {"<meter id>": "why"}.
import { deep } from './util.mjs';

export function check(s) {
  const ok = s.metadata?.lint?.meter_set_view || {};
  const out = [];
  for (const m of s.meters || []) {
    if (!m?.id || ok[m.id]) continue;
    const views = deep(m.on_empty).filter((e) => e.type === 'set_view').map((e) => e.view ?? '?');
    if (!views.length) continue;
    out.push(`meter set_view: meter "${m.id}" on_empty moves him to ${[...new Set(views)].join(', ')} wherever he runs out (a set_view in on_empty undoes the way he came). Recover him where he stands (a fade, a line, meter_set), end with game_over or a checkpoint, or list "${m.id}" in metadata.lint.meter_set_view with why`);
  }
  return out;
}
