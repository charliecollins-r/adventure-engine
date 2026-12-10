// Narration tics: the same phrase across many of one speaker's lines. A hand-written script repeats itself on
// purpose now and then (a refrain, a catchphrase); a generated one leans on a few formulas until they read
// machine-made (Blackmarsh's round 12: "A screwdriver, if you squint" answered eight objects, "from the door, in the
// dark" three in a row, about forty lines ended on a "Nobody …" punchline). Two checks, per speaker (the hero's lines,
// whoever else speaks, and the end cards):
//
//   phrases   a run of `words` or more words (default 6) found in `min_lines` or more different lines (default 3).
//             Each phrase is grown to the longest run all its lines share, and shorter runs inside it are not
//             reported again. A line used word for word in several places counts once: reusing a line is a constant,
//             not a tic. Phrases that share most of their lines (one template's pieces) are reported once.
//   openers   a sentence-opening word (not a pronoun, article, contraction or name: a word written with a capital
//             mid-sentence is a name) that opens sentences in `opener_share` or more of the speaker's lines (default
//             0.02, at least `opener_min` lines, default 10): "Nobody …".
//
// Settings, all optional: "metadata": { "lint": { "repetition": { "words": 6, "min_lines": 3, "opener_share": 0.02,
// "opener_min": 10, "allow": ["thirty-one years", "Nobody"] } } } (`allow`: phrases or openers kept on purpose, matched
// without case or punctuation). The warning is one class ("repetition: N phrase(s) …"), so a known count can also be
// accepted in metadata.lint.accept. Hints are left out (their nudge-then-answer ladders repeat by design), and so are
// dialogue choices (a short label). Used by tools/validate-scenario.mjs through index.mjs.

const STOP_OPENERS = new Set(('i a an the it its it\'s and but or so then if when what who where why how that this these those ' +
  'there here he she they we you my your his her their our me him them us not no yes one two three all just now ' +
  'still too only once in on at of to for from with by up down out off over under into back ' +
  "i'm i'll i've i'd it'll that's there's here's he's she's they're we're you're what's let's don't can't won't " +
  "isn't didn't doesn't wasn't ain't").split(' '));

const words = (t) => String(t).toLowerCase().replace(/[“”"]/g, ' ').replace(/[‘’]/g, "'").match(/[a-z0-9][a-z0-9'-]*/g) || [];
const key = (t) => words(t).join(' ');

/** Every player-facing line with who says it: [{ text, who }] (hero = the player character, by name or none). */
export function spokenLines(s, prefix = '') {
  const hero = String(s.character?.name || s.setting?.character?.name || '').toLowerCase();
  const heroFirst = hero.split(/\s+/)[0] || null;
  const who = (sp) => (!sp || String(sp).toLowerCase() === hero || String(sp).toLowerCase() === heroFirst ? 'the hero' : String(sp));
  const out = [];
  const inScope = (vid) => !prefix || String(vid).startsWith(prefix);
  const objView = new Map();
  for (const v of s.views || []) for (const o of v.objects || []) objView.set(o, v.id);
  const walk = (x, where) => {
    if (Array.isArray(x)) { x.forEach((y) => walk(y, where)); return; }
    if (!x || typeof x !== 'object') return;
    if (x.type === 'message' && typeof x.text === 'string') out.push({ text: x.text, who: who(x.speaker), where });
    else if (x.type === 'random_message' && Array.isArray(x.messages)) for (const m of x.messages) out.push({ text: typeof m === 'string' ? m : m?.text || '', who: who(m?.speaker), where });
    else if (x.type === 'show_dialogue' && typeof x.prompt === 'string') out.push({ text: x.prompt, who: who(x.speaker), where });
    else if (x.type === 'game_over') {
      if (typeof x.reason === 'string') out.push({ text: x.reason, who: 'end cards', where });
      for (const p of x.epilogue || []) if (typeof p?.text === 'string') out.push({ text: p.text, who: 'end cards', where });
    }
    for (const [k, v] of Object.entries(x)) if (k !== 'hints' && k !== 'choices_label') walk(v, where);
  };
  for (const o of s.objects || []) { const v = objView.get(o.id); if (!v || inScope(v)) walk(o.interactions, v || o.id); }
  for (const v of s.views || []) if (inScope(v.id)) walk({ on_enter: v.on_enter, effects: v.effects }, v.id);
  if (!prefix) { walk(s.events, 'events'); walk(s.items, 'items'); walk(s.combinations, 'combinations'); walk(s.phases, 'phases'); walk(s.patrols, 'patrols'); }
  return out.filter((l) => l.text.trim());
}

/** The repeated phrases and openers: { phrases: [{ who, phrase, lines }], openers: [{ who, word, lines, total }] }. */
export function find(s, opts = {}) {
  const cfg = { words: 6, min_lines: 3, opener_share: 0.02, opener_min: 10, allow: [], ...(s.metadata?.lint?.repetition || {}), ...opts };
  const allow = (cfg.allow || []).map(key).filter(Boolean);
  const allowed = (p) => allow.some((a) => (' ' + p + ' ').includes(' ' + a + ' '));
  const bySpeaker = new Map();
  for (const l of spokenLines(s, cfg.prefix || '')) {
    if (!bySpeaker.has(l.who)) bySpeaker.set(l.who, new Map());
    bySpeaker.get(l.who).set(key(l.text), l.text);   // one entry per distinct line
  }
  const phrases = [], openers = [];
  for (const [who, lineMap] of bySpeaker) {
    const lines = [...lineMap.entries()].map(([k, text]) => ({ w: k.split(' '), text })).filter((l) => l.w[0]);
    // phrases: n-grams in min_lines+ distinct lines, grown to the longest run they all share
    const grams = new Map();
    lines.forEach((l, i) => {
      const seen = new Set();
      for (let j = 0; j + cfg.words <= l.w.length; j++) {
        const g = l.w.slice(j, j + cfg.words).join(' ');
        if (seen.has(g)) continue;
        seen.add(g);
        if (!grams.has(g)) grams.set(g, []);
        grams.get(g).push(i);
      }
    });
    const found = new Map();
    for (const [g, idx] of grams) {
      if (idx.length < cfg.min_lines) continue;
      // grow: extend the run in the first line while every line in the set still contains it
      const first = lines[idx[0]].w, n = cfg.words;
      const hasAll = (run) => idx.every((i) => (' ' + lines[i].w.join(' ') + ' ').includes(' ' + run + ' '));
      let best = g;
      for (let j = 0; j + n <= first.length; j++) {
        if (first.slice(j, j + n).join(' ') !== g) continue;
        let a = j, b = j + n;
        while (a > 0 && hasAll(first.slice(a - 1, b).join(' '))) a--;
        while (b < first.length && hasAll(first.slice(a, b + 1).join(' '))) b++;
        const run = first.slice(a, b).join(' ');
        if (run.length > best.length) best = run;
      }
      const prev = found.get(best);
      if (!prev || prev.length < idx.length) found.set(best, idx);
    }
    // one template's pieces share most of their lines: keep the phrase in the most lines (the longest on a tie)
    const list = [...found.entries()].sort((x, y) => y[1].length - x[1].length || y[0].length - x[0].length);
    const kept = [];
    for (const [p, idx] of list) {
      if (allowed(p)) continue;
      const set = new Set(idx);
      if (kept.some((k) => k.idx.filter((i) => set.has(i)).length * 2 > Math.min(k.idx.length, idx.length))) continue;
      kept.push({ who, phrase: p, idx, lines: idx.map((i) => lines[i].text) });
    }
    for (const k of kept) delete k.idx;
    phrases.push(...kept);
    // openers: the first word of each sentence; a word written with a capital mid-sentence is a name, not a tic
    const sentences = (t) => t.trim().split(/(?<=[.!?…:]["”]?)\s+/);
    const names = new Set();
    for (const l of lines) for (const sn of sentences(l.text)) for (const m of sn.slice(1).matchAll(/(?<=[\s,;(-])["“]?([A-Z][a-z'-]+)/g)) names.add(m[1].toLowerCase());
    const open = new Map();
    for (const l of lines) {
      const firsts = new Set(sentences(l.text).map((sn) => words(sn)[0]).filter(Boolean));
      for (const f of firsts) { if (!open.has(f)) open.set(f, []); open.get(f).push(l.text); }
    }
    for (const [word, ls] of open) {
      if (STOP_OPENERS.has(word) || names.has(word) || allowed(word)) continue;
      if (ls.length >= cfg.opener_min && ls.length / lines.length >= cfg.opener_share) openers.push({ who, word, lines: ls, total: lines.length });
    }
  }
  phrases.sort((a, b) => b.lines.length - a.lines.length);
  openers.sort((a, b) => b.lines.length - a.lines.length);
  return { phrases, openers };
}

const cap = (w) => w[0].toUpperCase() + w.slice(1);

export function check(s, ctx = {}) {
  const { phrases, openers } = find(s, { prefix: ctx.prefix || '' });
  const n = phrases.length + openers.length;
  if (!n) return [];
  const show = [
    ...openers.map((o) => `"${cap(o.word)} …" opens sentences in ${o.lines.length} of ${o.who}'s ${o.total} lines`),
    ...phrases.map((p) => `"${p.phrase.length > 60 ? p.phrase.slice(0, 57) + '…' : p.phrase}" (${p.who}, ${p.lines.length} lines, e.g. "${p.lines[0].slice(0, 70)}")`),
  ];
  return [`repetition: ${n} phrase(s) repeated across many of one speaker's lines read as a tic: ${show.slice(0, 8).join('; ')}${show.length > 8 ? `; … ${show.length - 8} more` : ''}. Say each in its own words (one specific detail per joke), or keep it on purpose with metadata.lint.repetition.allow`];
}
