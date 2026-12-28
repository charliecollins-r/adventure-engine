// One spelling (opt-in: metadata.lint.locale "en-GB" or "en-US"): a word spelt the other side's way. A script written
// by many hands, or by an agent across many sessions, drifts between "colour" and "color", "grey" and "gray", and a
// reader hunting machine tells catches it (The Harvest's round 9: "metres", "grey" and "appetising" beside "color",
// "Center" and "appetizing"). Only pairs with one meaning are listed: not "meter" (a gauge), "program", "tire" or
// "check". An en-GB game accepts -ize too (Oxford British spelling writes "memorize"); an en-US game is warned on the
// -ise verbs listed below ("synthesised", "organisation").
//
// Words are read from every player-facing line in scope: lines, dialogue prompts and choices, hints and nudges, end
// cards, object and item names and descriptions, view names (with --views, the scoped views and their objects;
// without, items, combinations, events, phases, patrols and puzzle widgets too: a keypad's title, prompt,
// prompt_variants, fail_text and key labels). One warning class ("locale: N word(s) …"), so a
// known count can be accepted in metadata.lint.accept.

// [British, American]; each also matches its -s/-ed/-ing/-er/-ful/-ly/-ist/-less forms (SUFFIXES below), in a hyphenated
// compound too ("coffee-flavoured").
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
// "draught" (a breeze), "storey" (a floor), "tyre" (on a wheel) and "maths" are British only in those senses; "draft",
// "story", "tire" (to grow weary) and "math" are words in both, so only the British side of those is looked for in an
// en-US game. "torch" is not listed: an American torch is a flame, a British one a flashlight, and only the picture knows.
const ONE_WAY_US = new Set(['draft', 'story', 'tire', 'math']);
PAIRS.push(['tyre', 'tire'], ['maths', 'math'], ['practise', 'practice'], ['programme', 'program']);
ONE_WAY_US.add('practice').add('program');

// Verbs whose final l a British writer doubles before -ed, -ing and -er (travelled, stencilled), an American doesn't.
export const L_VERBS = ['travel', 'cancel', 'label', 'signal', 'fuel', 'initial', 'stencil', 'model', 'level', 'marshal',
  'channel', 'tunnel', 'dial', 'duel', 'total', 'pedal', 'shovel', 'snorkel', 'swivel', 'unravel', 'grovel', 'yodel',
  'jewel', 'counsel', 'refuel', 'enamel', 'panel', 'quarrel', 'rival', 'spiral', 'equal', 'kennel', 'tassel', 'trowel'];
// -ise verbs: British spelling writes either -ise or -ize (Oxford), so en-GB accepts both; American writes only -ize, so
// an en-US game is warned on these (and their -isation nouns). Listed, not guessed: "rise", "promise", "surprise".
export const ISE_VERBS = ['realise', 'recognise', 'organise', 'apologise', 'memorise', 'synthesise', 'emphasise', 'criticise',
  'sympathise', 'specialise', 'summarise', 'minimise', 'maximise', 'prioritise', 'authorise', 'civilise', 'finalise',
  'harmonise', 'hypnotise', 'immobilise', 'itemise', 'legalise', 'mobilise', 'neutralise', 'normalise', 'optimise',
  'personalise', 'publicise', 'sanitise', 'scrutinise', 'standardise', 'sterilise', 'stabilise', 'symbolise', 'utilise',
  'visualise', 'vocalise', 'energise', 'agonise', 'fantasise', 'idolise', 'jeopardise', 'materialise', 'metabolise',
  'patronise', 'pulverise', 'terrorise', 'theorise', 'traumatise', 'vaporise', 'categorise', 'characterise', 'colonise',
  'customise', 'demoralise', 'dramatise', 'economise', 'equalise', 'fertilise', 'localise', 'magnetise', 'motorise',
  'oxidise', 'polarise', 'rationalise', 'revitalise', 'socialise', 'tantalise', 'mesmerise', 'galvanise', 'cauterise',
  'crystallise', 'fossilise', 'immunise', 'mechanise', 'moisturise', 'appetise', 'deodorise', 'pressurise', 'sensitise'];

// The forms each word takes: [suffix for a word ending in e, suffix otherwise]. Forms that don't exist are harmless.
const SUFFIXES = [['', ''], ['s', 's'], ['s', 'es'], ['d', 'ed'], ['ing', 'ing'], ['r', 'er'], ['rs', 'ers'], ['', 'ful'],
  ['', 'ly'], ['', 'hood'], ['', 'ist'], ['', 'ists'], ['', 'ish'], ['', 'y'], ['', 'less'], ['', 'able']];
const inflect = (w, [e, other]) => (w.endsWith('e') ? (e === 'ing' ? w.slice(0, -1) + e : (e ? w + e : (other ? null : w))) : w + other);

/** Every form a locale doesn't use, mapped to [the base word it is a form of, that base's wanted spelling]. */
export function forms(locale) {
  const gb = locale === 'en-GB';
  const want = new Map();
  const add = (form, base, fix) => { if (form && !want.has(form)) want.set(form, [base, fix]); };
  const pair = (uk, us) => {
    const [wrong, right] = gb ? [us, uk] : [uk, us];
    if (gb && ONE_WAY_US.has(us)) return;
    for (const suf of SUFFIXES) add(inflect(wrong, suf), wrong, right);
  };
  for (const [uk, us] of PAIRS) pair(uk, us);
  for (const v of L_VERBS) {
    for (const [uk, us] of [[v + 'led', v + 'ed'], [v + 'ling', v + 'ing'], [v + 'ler', v + 'er'], [v + 'lers', v + 'ers']]) {
      const [wrong, right] = gb ? [us, uk] : [uk, us];
      add(wrong, wrong, right);
    }
  }
  if (!gb) {
    for (const v of ISE_VERBS) {
      const z = v.replace(/ise$/, 'ize');
      for (const suf of SUFFIXES.slice(0, 7)) add(inflect(v, suf), v, z);
      add(v.replace(/ise$/, 'isation'), v.replace(/ise$/, 'isation'), z.replace(/ize$/, 'ization'));
      add(v.replace(/ise$/, 'isations'), v.replace(/ise$/, 'isation'), z.replace(/ize$/, 'ization'));
    }
  }
  return want;
}

/** The pattern for the words a locale doesn't use (every form; a hyphen is a word edge, so "coffee-flavoured" counts),
 *  and a map from each (lower case) to [its base word, the spelling the locale wants]. */
export function wrongWords(locale) {
  const want = forms(locale);
  const alts = [...want.keys()].sort((a, b) => b.length - a.length).map((w) => w.replace(/-/g, '\\-'));
  return { re: new RegExp(`(?<![\\w'])(?:${alts.join('|')})(?![\\w'])`, 'gi'), want };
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
      else if ((k === 'messages' || k === 'fail_text') && Array.isArray(v)) {
        for (const m of v) out.push({ text: typeof m === 'string' ? m : m?.text || '', where });
      } else if (k === 'fallbacks' && v && typeof v === 'object') {
        // verb pools, and the empty/self groups of pools; an entry is a string or {text, voice}
        const lines = (p) => Array.isArray(p) ? p : p && typeof p === 'object' ? Object.values(p).flatMap(lines) : [p];
        for (const m of lines(v)) { const t = typeof m === 'string' ? m : m?.text; if (typeof t === 'string') out.push({ text: t, where }); }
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
    // puzzle widgets: a keypad's title, prompt, prompt_variants and fail_text, its keys' labels and its effects
    // (Tilly's round 6: "Four colours, in the right order." on an en-US lock went unseen)
    for (const w of s.puzzle_widgets || []) walk(w, `widget ${w.id}`);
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
      const [stem, fix] = want.get(m[0].toLowerCase()) || [];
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
