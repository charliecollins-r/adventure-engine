// One spelling (opt-in: metadata.lint.locale "en-GB" or "en-US"): a word spelt the other side's way. A script written
// by many hands, or by an agent across many sessions, drifts between "colour" and "color", "grey" and "gray", and a
// reader hunting machine tells catches it (The Harvest's round 9: "metres", "grey" and "appetising" beside "color",
// "Center" and "appetizing"). Only pairs with one meaning are listed: not "meter" (a gauge), "program", "tire" or
// "check". -ize and -ise are not counted: Oxford British spelling writes "memorize" too, so "en-GB" accepts both.
//
// Words are read from every player-facing line in scope: lines, dialogue prompts and choices, hints and nudges, end
// cards, object and item names and descriptions, view names (with --views, the scoped views and their objects;
// without, items, combinations, events, phases and patrols too). One warning class ("locale: N word(s) …"), so a
// known count can be accepted in metadata.lint.accept.

// [British, American]; each also matches its -s/-ed/-ing/-ful/-ly/-ist forms through the stem rules below.
export const PAIRS = [
  ['colour', 'color'], ['coloured', 'colored'], ['colourful', 'colorful'], ['colourless', 'colorless'], ['colour-coded', 'color-coded'],
  ['centre', 'center'], ['centred', 'centered'], ['kilometre', 'kilometer'], ['centimetre', 'centimeter'], ['millimetre', 'millimeter'],
  ['litre', 'liter'], ['grey', 'gray'], ['greyish', 'grayish'], ['armour', 'armor'], ['armoured', 'armored'], ['armoury', 'armory'],
  ['favour', 'favor'], ['favourite', 'favorite'], ['honour', 'honor'], ['harbour', 'harbor'], ['behaviour', 'behavior'],
  ['neighbour', 'neighbor'], ['labour', 'labor'], ['vapour', 'vapor'], ['odour', 'odor'], ['humour', 'humor'], ['rumour', 'rumor'],
  ['tumour', 'tumor'], ['flavour', 'flavor'], ['splendour', 'splendor'], ['rigour', 'rigor'], ['parlour', 'parlor'], ['valour', 'valor'],
  ['mould', 'mold'], ['mouldy', 'moldy'], ['smoulder', 'smolder'], ['theatre', 'theater'], ['fibre', 'fiber'], ['sombre', 'somber'],
  ['spectre', 'specter'], ['sabre', 'saber'], ['lustre', 'luster'], ['defence', 'defense'], ['offence', 'offense'], ['pretence', 'pretense'],
  ['catalogue', 'catalog'], ['analyse', 'analyze'], ['paralyse', 'paralyze'], ['travelled', 'traveled'], ['travelling', 'traveling'],
  ['traveller', 'traveler'], ['cancelled', 'canceled'], ['labelled', 'labeled'], ['signalled', 'signaled'], ['fuelled', 'fueled'],
  ['jewellery', 'jewelry'], ['plough', 'plow'], ['aluminium', 'aluminum'], ['sceptical', 'skeptical'], ['sceptic', 'skeptic'],
  ['cosy', 'cozy'], ['cosier', 'cozier'], ['pyjamas', 'pajamas'], ['aeroplane', 'airplane'], ['moustache', 'mustache'],
  ['manoeuvre', 'maneuver'], ['oesophagus', 'esophagus'], ['haemorrhage', 'hemorrhage'], ['anaesthetic', 'anesthetic'],
  ['foetus', 'fetus'], ['grey-green', 'gray-green'], ['woollen', 'woolen'], ['draught', 'draft'], ['storey', 'story'],
];
// "draught" (a breeze) and "storey" (a floor) are British only in those senses; "draft" and "story" are common words in
// both, so only the British side of those two is looked for in an en-US game.
const ONE_WAY_US = new Set(['draft', 'story']);

const PLURAL = (w) => `${w}(?:s|es)?`;

/** The pattern for the words a locale doesn't use, and a map from each (lower case) to the spelling it wants. */
export function wrongWords(locale) {
  const gb = locale === 'en-GB';
  const want = new Map();
  for (const [uk, us] of PAIRS) {
    if (gb && !ONE_WAY_US.has(us)) want.set(us, uk);
    if (!gb) want.set(uk, us);
  }
  const alts = [...want.keys()].sort((a, b) => b.length - a.length).map((w) => PLURAL(w.replace(/-/g, '\\-')));
  return { re: new RegExp(`(?<![\\w-])(?:${alts.join('|')})(?![\\w-])`, 'gi'), want };
}

/** Every player-facing string in scope: [{ text, where }]. */
export function texts(s, prefix = '') {
  const out = [];
  const inScope = (vid) => !prefix || String(vid).startsWith(prefix);
  const objView = new Map();
  for (const v of s.views || []) for (const o of v.objects || []) if (!objView.has(o)) objView.set(o, v.id);
  const TEXT = new Set(['text', 'reason', 'title', 'prompt', 'nudge', 'label', 'response']);
  const walk = (x, where) => {
    if (Array.isArray(x)) { x.forEach((y) => walk(y, where)); return; }
    if (!x || typeof x !== 'object') return;
    for (const [k, v] of Object.entries(x)) {
      if (typeof v === 'string' && TEXT.has(k)) out.push({ text: v, where });
      else if (k === 'messages' && Array.isArray(v)) {
        for (const m of v) out.push({ text: typeof m === 'string' ? m : m?.text || '', where });
      } else if (k === 'fallbacks' && v && typeof v === 'object') {
        for (const pool of Object.values(v)) for (const m of [].concat(pool)) if (typeof m === 'string') out.push({ text: m, where });
      } else if (typeof v === 'object') walk(v, where);
    }
  };
  const named = (o, where) => { for (const k of ['name', 'description']) if (typeof o?.[k] === 'string') out.push({ text: o[k], where }); };
  for (const o of s.objects || []) {
    const v = objView.get(o.id);
    if (v ? !inScope(v) : prefix) continue;
    named(o, o.id); walk(o.interactions, o.id); walk({ fallbacks: o.fallbacks }, o.id);
  }
  for (const v of s.views || []) if (inScope(v.id)) { named(v, v.id); walk({ on_enter: v.on_enter, hints: v.hints, fallbacks: v.fallbacks }, v.id); }
  if (!prefix) {
    for (const i of s.items || []) { named(i, i.id); walk(i.examine, i.id); }
    walk(s.combinations, 'combinations'); walk(s.events, 'events'); walk(s.phases, 'phases'); walk(s.patrols, 'patrols');
  }
  return out.filter((t) => t.text.trim());
}

/** The words spelt the other way: [{ word, want, count, where }] by count. */
export function find(s, ctx = {}) {
  const locale = s.metadata?.lint?.locale;
  if (locale !== 'en-GB' && locale !== 'en-US') return [];
  const { re, want } = wrongWords(locale);
  const hits = new Map();
  for (const t of texts(s, ctx.prefix || '')) {
    for (const m of t.text.matchAll(re)) {
      const w = m[0].toLowerCase(), stem = want.has(w) ? w : w.replace(/(?:es|s)$/, '');
      const fix = want.get(stem) ?? want.get(w.replace(/s$/, ''));
      if (!fix) continue;
      const h = hits.get(stem) || { word: stem, want: fix, count: 0, where: [] };
      h.count++;
      if (!h.where.includes(t.where)) h.where.push(t.where);
      hits.set(stem, h);
    }
  }
  return [...hits.values()].sort((a, b) => b.count - a.count);
}

export function check(s, ctx = {}) {
  const found = find(s, ctx);
  if (!found.length) return [];
  const locale = s.metadata.lint.locale;
  const n = found.reduce((a, h) => a + h.count, 0);
  const shown = found.slice(0, 8).map((h) => `"${h.word}" for "${h.want}" ×${h.count} (${h.where.slice(0, 3).join(', ')}${h.where.length > 3 ? ', …' : ''})`);
  return [`locale: ${n} word(s) spelt the ${locale === 'en-GB' ? 'American' : 'British'} way in an ${locale} game (metadata.lint.locale): ${shown.join('; ')}${found.length > 8 ? `; … ${found.length - 8} more` : ''}`];
}
