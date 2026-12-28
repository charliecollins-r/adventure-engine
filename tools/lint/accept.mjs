// Accepted warnings, by class and count (validate-adventure.mjs --strict).
//
// A showcase's check must fail on a new warning (the panel's round 10: a reworded line silently lost its voice while
// the check said "All steps passed"), yet some warnings stand for a known reason (an owner ask: a portrait, a take
// not recorded yet). Such a warning is accepted by its CLASS and a COUNT, each with a reason:
//
//   "metadata": { "lint": { "accept": { "choice-voice": { "count": 16, "why": "owner ask: Gus's \"Not yet.\" takes" } } } }
//
// (or `--accept '<same JSON>'` on the command line, which wins over the file's). With --strict the validator exits 1
// on a warning whose class isn't accepted, on a class whose count rose above the accepted one (one more silent choice
// is a new problem, not the old one), and on a stale entry (no warning of that class any more: remove it). A count
// that fell is a note: lower it, so it can only ratchet down.
// An ADVISORY class (below) that isn't accepted is a note too: it never fails --strict.
//
// A warning's class: a named rule below, else its leading label ("portraits: …" → portraits, "choice voice: …" →
// choice-voice), else "other" (accept that only as a last resort). Its count: the number the warning states first
// ("16 dialogue choice(s) …" → 16), else 1 per warning; a class's count is the sum over its warnings.

const RULES = [
  [/^showcase: (\d+) payoff line\(s\) unvoiced/, 'payoff-voice'],
  [/^showcase checklist: (\d+) item\(s\) fail/, 'showcase-checklist'],
  [/^(\d+) file\(s\) in the folder that adventure\.json never references/, 'unused-files'],
  [/^(\d+) voice clip\(s\) in audio\/voice\/ that no line uses/, 'unused-voice'],
  [/^(\d+) line\(s\) have a recorded take/, 'voice-unattached'],
  [/^(\d+) declared flag\(s\) that no condition reads/, 'dead-flags'],
  [/^(?:voiced line cut off: |… (\d+) more voiced lines cut off)/, 'voice-cut-off'],
  [/^unknown /, 'unknown-keys'],
  [/^item "[^"]*" is required/, 'items-never-granted'],
  [/^flag "[^"]*" is read/, 'flags-never-set'],
  [/^view [^:]*: unconditional hint/, 'hint-order'],
  [/^object [^:]*: (?:sprite anchor|hotspot) .* (?:outside|exceeds) 960x720/, 'off-canvas'],
  [/^lint [\w-]+ could not run/, 'lint-crashed'],
];

// Classes only the --showcase bar can raise: without --showcase an accepted one is not stale, just not checked.
export const SHOWCASE_ONLY = new Set(['payoff-voice', 'showcase-checklist', 'showcase', 'item-coverage', 'words-vs-picture', 'death-staging']);

// Advisory classes: printed like any warning, but under --strict an unaccepted one is a note, not a failure (a new
// rule's first weeks, until the games it names have been looked at). Accepting one in metadata.lint.accept makes it
// count like any other class.
export const ADVISORY = new Set(['partly-covered-hotspot', 'key-blue-in-the-hero', 'pose-mouth-advisory', 'climax-hold-advisory', 'walk-then-shuffle-advisory', 'hud-words-advisory', 'item-promise-advisory', 'pose-end-advisory']);

export function classify(w) {
  for (const [rx, cls] of RULES) {
    const m = w.match(rx);
    if (m) return { cls, count: m[1] ? Number(m[1]) : 1 };
  }
  const m = w.match(/^([a-z][a-z' -]{1,40}?): (\d+ )?/);
  if (m) {
    const cls = m[1].replace(/['"]/g, '').trim().replace(/\s+/g, '-');
    return { cls, count: m[2] ? Number(m[2]) : 1 };
  }
  return { cls: 'other', count: 1 };
}

/** Warnings → Map class → { count, warnings }. */
export function tally(warnings) {
  const out = new Map();
  for (const w of warnings) {
    const { cls, count } = classify(w);
    if (!out.has(cls)) out.set(cls, { count: 0, warnings: [] });
    const t = out.get(cls);
    t.count += count; t.warnings.push(w);
  }
  return out;
}

/** The accepted list (metadata.lint.accept merged with the command line's), each { count, why }; problems with it. */
export function acceptedList(s, cli) {
  const list = { ...(s?.metadata?.lint?.accept || {}), ...(cli || {}) };
  const bad = [];
  for (const [cls, a] of Object.entries(list)) {
    if (!a || typeof a !== 'object' || !Number.isInteger(a.count) || a.count < 1) bad.push(`accepted warning "${cls}": needs a whole "count" of 1 or more`);
    else if (!a.why || typeof a.why !== 'string') bad.push(`accepted warning "${cls}": needs a "why" (the reason it stands, and whose job it is)`);
  }
  return { list, bad };
}

/** Judge the warnings against the accepted list. Returns { failures: [text], notes: [text], accepted: [text] }. */
export function judge(warnings, list, { showcase = false } = {}) {
  const t = tally(warnings);
  const failures = [], notes = [], accepted = [];
  for (const [cls, { count, warnings: ws }] of t) {
    const a = list[cls];
    if (!a && ADVISORY.has(cls)) { for (const w of ws) notes.push(`advisory [${cls}]: ${w.length > 240 ? w.slice(0, 240) + '…' : w}`); continue; }
    if (!a) { for (const w of ws) failures.push(`unaccepted warning [${cls}]: ${w.length > 240 ? w.slice(0, 240) + '…' : w}`); continue; }
    if (count > a.count) failures.push(`accepted warning "${cls}" rose from ${a.count} to ${count}: fix the new ones (or, if they stand too, raise its count with a reason)`);
    else {
      accepted.push(`${cls} ${count}${count < a.count ? ` (of ${a.count})` : ''}: ${a.why}`);
      if (count < a.count) notes.push(`accepted warning "${cls}" fell from ${a.count} to ${count}: lower its count to ${count}`);
    }
  }
  for (const [cls, a] of Object.entries(list)) {
    if (t.has(cls)) continue;
    if (!showcase && SHOWCASE_ONLY.has(cls)) { notes.push(`accepted warning "${cls}" not checked (a --showcase class)`); continue; }
    failures.push(`stale accepted warning: "${cls}" (${a.why}) matches no warning: remove it`);
  }
  return { failures, notes, accepted };
}
