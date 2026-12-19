#!/usr/bin/env node
// Did a panel round's promised word fixes reach the build? For every agent improvement (needs_owner false) in a
// review round (reviews/<id>/round-N.json), the words its title or fix says to cut must be gone from adventure.json,
// and the words its fix rewrites a line to (`'old' → "new"`) must be in it. The round 12 agent persona asked for it:
// a round can report a fix "done" while the old words still play. Only quoted words are read (four words or more for
// a rewrite target), so a fix written in prose is never guessed at.
//
//   node tools/review-check.mjs reviews/<id>/round-N.json [adventures/<id>/adventure.json] [--strict]
//
// Prints each promise as kept or open; --strict exits 1 when one is open. Used after fixing a round (agent guide →
// The Review Panel).
import { readFileSync, existsSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';

const Q = `['"‘“]`, QE = `['"’”]`;
const norm = (t) => String(t).replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/\\"/g, '"').replace(/\s+/g, ' ').toLowerCase();

/** The promises in one improvement: [{ kind: 'cut' | 'add', words, where }]. */
export function promises(imp) {
  const out = [];
  const text = `${imp.title || ''}\n${imp.fix || ''}`;
  // "Cut 'but only if you go now'", "drop "X"", "remove 'X'": the quoted words must be gone
  for (const m of text.matchAll(new RegExp(`\\b(?:cut|drop|remove|delete)\\s+(?:the\\s+(?:clause|line|words?)\\s+)?${Q}([^'"‘’“”]{3,200})${QE}`, 'gi'))) out.push({ kind: 'cut', words: m[1].trim() });
  // "'old' → "new"" / "old → "new"": the new words must be there (four words or more, so a label isn't read as a line)
  for (const m of text.matchAll(new RegExp(`(?:→|->)\\s*${Q}([^"“”]{8,400}?)${QE}(?=\\s*(?:[;,.)]|$|\\n|/))`, 'g'))) {
    const w = m[1].trim();
    if (w.split(/\s+/).length >= 4) out.push({ kind: 'add', words: w });
  }
  // a quoted fragment ("…rings down the tier like a dropped tray.") is matched without its ellipses
  const bare = (w) => w.replace(/^(?:…|\.\.\.)\s*/, '').replace(/\s*(?:…|\.\.\.)$/, '');
  return out.map((p) => ({ ...p, words: bare(p.words), where: imp.where || '', title: imp.title || '' }));
}

/** Every agent promise of a round checked against the adventure's text: [{ kind, words, title, kept }]. */
export function check(round, adventure) {
  const hay = norm(JSON.stringify(adventure));
  const seen = new Set(), out = [];
  for (const p of round.personas || []) for (const imp of p.improvements || []) {
    if (imp.needs_owner) continue;
    for (const pr of promises(imp)) {
      const k = `${pr.kind}:${norm(pr.words)}`;
      if (seen.has(k)) continue;
      seen.add(k);
      const there = hay.includes(norm(pr.words).replace(/"/g, '\\"')) || hay.includes(norm(pr.words));
      out.push({ ...pr, kept: pr.kind === 'cut' ? !there : there });
    }
  }
  return out;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const args = process.argv.slice(2).filter((a) => !a.startsWith('--'));
  const strict = process.argv.includes('--strict');
  if (!args[0]) { console.error('usage: node tools/review-check.mjs reviews/<id>/round-N.json [adventure.json] [--strict]'); process.exit(2); }
  const round = JSON.parse(readFileSync(args[0], 'utf8'));
  const root = join(dirname(fileURLToPath(import.meta.url)), '..');
  const file = args[1] || join(root, 'adventures', round.adventure || '', 'adventure.json');
  if (!existsSync(file)) { console.error(`no adventure at ${file}`); process.exit(2); }
  const res = check(round, JSON.parse(readFileSync(file, 'utf8')));
  for (const r of res) console.log(`${r.kept ? 'kept' : 'OPEN'}  ${r.kind === 'cut' ? 'cut ' : 'add '} "${r.words.slice(0, 90)}"  (${r.title.slice(0, 60)})`);
  const open = res.filter((r) => !r.kept).length;
  console.log(`${res.length} promise(s) in quoted words, ${open} open`);
  if (strict && open) process.exit(1);
}
