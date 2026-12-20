// A meter condition (`meter_below`, `meter_above`) compares the meter with `threshold`. Written with `value` (as a
// flag condition is) or `amount` (as a meter effect is), the engine reads no threshold, compares with 0, and the
// condition is quietly never true for meter_below (a meter is never under 0) and true whenever the meter has
// anything in it for meter_above: the Marguerite's low-air hints never showed. A meter condition with no threshold
// at all is flagged too. (`--strict` fails on it.)

const METER = new Set(['meter_below', 'meter_above']);

export function find(s) {
  const out = [];
  const walk = (v, path) => {
    if (Array.isArray(v)) { v.forEach((x, i) => walk(x, `${path}[${i}]`)); return; }
    if (!v || typeof v !== 'object') return;
    if (METER.has(v.type) && typeof v.threshold !== 'number') {
      const wrote = 'value' in v ? 'value' : 'amount' in v ? 'amount' : null;
      out.push({ path, type: v.type, meter: v.meter, wrote });
    }
    for (const [k, x] of Object.entries(v)) {
      if (!path && k === 'metadata') continue;   // lint settings and card words, not game logic
      walk(x, path ? `${path}.${k}` : k);
    }
  };
  walk(s, '');
  return out;
}

export function check(s) {
  const f = find(s);
  if (!f.length) return [];
  const wrote = [...new Set(f.map((x) => x.wrote).filter(Boolean))];
  const how = wrote.length ? `written with ${wrote.map((w) => `"${w}"`).join(' or ')}` : 'with no threshold';
  return [`meter condition without threshold: ${f.length} meter_below/meter_above condition(s) ${how} (the engine compares the meter with "threshold", so it reads 0 and the condition is wrong): ${f.slice(0, 6).map((x) => `${x.path} (${x.type} ${x.meter ?? '?'})`).join(', ')}${f.length > 6 ? ', …' : ''}`];
}
