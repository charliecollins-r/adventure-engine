// setting.secrets (secrets for replay): each secret needs a unique id, a title and a non-empty `when` list; its points
// are a positive number; its line is {text, voice?}; setting.secrets_reveal is "none", "count" or "titles". A secret
// whose conditions read a flag nothing ever sets (and that doesn't start set) can never be found: flagged, cheaply,
// from the file (the engine and the soft-lock search leave secrets out, so this is the only check they get).
// Unknown keys inside a secret are the unknown-keys lint's (kind `secret`).

const REVEAL = new Set(['none', 'count', 'titles']);

/** Every flag value some set_flag writes, anywhere in the file (dev skips and passwords left out: no player gets them). */
function flagWrites(s) {
  const out = new Map();
  const walk = (v, key) => {
    if (key === 'dev_skip' || key === 'passwords' || key === 'metadata' || key === 'secrets') return;
    if (Array.isArray(v)) { v.forEach((x) => walk(x)); return; }
    if (!v || typeof v !== 'object') return;
    if (v.type === 'set_flag' && v.flag) {
      if (!out.has(v.flag)) out.set(v.flag, new Set());
      out.get(v.flag).add(v.add !== undefined ? '*' : String(v.value ?? 'true'));
    }
    for (const [k, x] of Object.entries(v)) walk(x, k);
  };
  walk(s);
  return out;
}

export function check(s) {
  const list = s.setting?.secrets;
  const out = [];
  const reveal = s.setting?.secrets_reveal;
  if (reveal !== undefined && !REVEAL.has(reveal)) out.push(`secrets: setting.secrets_reveal is "${reveal}" (use "none", "count" or "titles")`);
  if (list === undefined) return out;
  if (!Array.isArray(list)) return [...out, 'secrets: setting.secrets must be a list of {id, title, when}'];
  const writes = flagWrites(s);
  const start = s.flags || {};
  const ids = new Set();
  list.forEach((x, i) => {
    const where = `setting.secrets[${i}]${x?.id ? ` (${x.id})` : ''}`;
    if (!x || typeof x !== 'object') { out.push(`secrets: ${where} is not an object`); return; }
    if (typeof x.id !== 'string' || !x.id) out.push(`secrets: ${where} has no id`);
    else if (ids.has(x.id)) out.push(`secrets: ${where}: the id "${x.id}" is used twice`);
    else ids.add(x.id);
    if (typeof x.title !== 'string' || !x.title.trim()) out.push(`secrets: ${where} has no title (the toast and the win card name it)`);
    if (!Array.isArray(x.when) || !x.when.length) out.push(`secrets: ${where} needs a non-empty "when" list (with none it is never found)`);
    if (x.points !== undefined && !(typeof x.points === 'number' && x.points > 0)) out.push(`secrets: ${where}: points must be a positive number`);
    if (x.line !== undefined && !(x.line && typeof x.line === 'object' && typeof x.line.text === 'string' && x.line.text.trim()))
      out.push(`secrets: ${where}: line must be {"text": "...", "voice"?: "..."}`);
    // a flag it needs that no one can ever set (to that value): never found
    const never = [];
    const conds = (cs) => (Array.isArray(cs) ? cs : []).forEach((c) => {
      if (!c || typeof c !== 'object') return;
      if (c.type === 'all_of') conds(c.conditions);
      if (c.type === 'flag_is' && c.flag) {
        const want = String(c.value ?? 'true');
        const w = writes.get(c.flag);
        const startsSo = String(start[c.flag] ?? '') === want;
        if (!startsSo && !(w && (w.has(want) || w.has('*')))) never.push(`${c.flag}=${want}`);
      }
    });
    conds(x.when);
    if (never.length) out.push(`secrets: ${where} can never be found: nothing sets ${never.join(', ')}`);
  });
  return out;
}
