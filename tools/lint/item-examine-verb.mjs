// An item's examine answers only Look: the player examines an item in the satchel with Look and nothing else
// (AdventurePlayer calls examineItem(id, 'look')), so a Hand, Talk or Move examine is a line no player can hear, and a
// deed in one (As Big as It Looks' acorn cap, twisted off on a Hand) is a soft-lock the search can't see. Put the
// deed on the Look, or on a use_item or a combination. (`--strict` fails on it.)

export function find(s) {
  const out = [];
  for (const it of s.items || []) for (const x of it.examine || []) if (x?.verb !== 'look') out.push(`${it.id}.${x?.verb ?? '(no verb)'}`);
  return [...new Set(out)];
}

export function check(s) {
  const f = find(s);
  return f.length ? [`item examine verb: ${f.length} item examine(s) answer a verb no player can use on an item (only Look examines one; put the line or deed on the Look, a use_item or a combination): ${f.slice(0, 6).join(', ')}${f.length > 6 ? ', …' : ''}`] : [];
}
