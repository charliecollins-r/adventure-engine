// setting.actions[].key: one letter or digit, not a key the player already uses (J journal, I items, F full screen,
// T chat), and not the same key on two actions that can show at once (two actions can share a key only when their
// `when`s never hold together, like the Marguerite's "Boots off" and "Boots on"; this lint can't tell, so a shared
// key is fine and only a reserved or malformed one warns).
const RESERVED = new Set(['j', 'i', 'f', 't']);

export function find(s) {
  const out = [];
  for (const a of s.setting?.actions || []) {
    if (a?.key === undefined) continue;
    if (typeof a.key !== 'string' || !/^[A-Za-z0-9]$/.test(a.key)) out.push(`${a.id}: "${a.key}" is not one letter or digit`);
    else if (RESERVED.has(a.key.toLowerCase())) out.push(`${a.id}: ${a.key.toUpperCase()} is the player's own key`);
  }
  return out;
}

export function check(s) {
  const f = find(s);
  return f.length ? [`action key: ${f.join('; ')} (J, I, F and T open the journal, items, full screen and chat)`] : [];
}
