#!/usr/bin/env node
/**
 * Docs drift lint: retired facts must not come back into the guides an agent reads cold.
 *
 *   node tools/check-docs.mjs            # exit 1 and file:line for every retired fact found
 *
 * Scans README.md, CLAUDE.md, ADVENTURE_BUILDER.md, TECHNICAL_DEEP_DIVE.md, docs/*.md (not HISTORY.md, the build log,
 * which keeps the past on purpose), every .claude/skills/<name>/SKILL.md and every README.md under tools/.
 *
 * Whoever retires a fact adds a row to RETIRED: the pattern, and what replaced it.
 *
 * It also keeps the three references in step (schemaDrift): tools/schema-keys.json (built from types.ts) is the truth.
 * Every effect type has a row in SCENARIO_SCHEMA's Effect Types table and in ADVENTURE_BUILDER's Effects Reference;
 * every field a SCENARIO_SCHEMA row names is named in the builder's guide row too (or that row says "see
 * SCENARIO_SCHEMA"); every effect field is named in some SCENARIO_SCHEMA row; and every view, object and sprite key
 * appears in SCENARIO_SCHEMA. So a new field can't land in types.ts and one guide and miss the other.
 */
import { readFileSync, readdirSync, existsSync, statSync } from 'fs';
import { join, relative, dirname } from 'path';
import { fileURLToPath } from 'url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

export const RETIRED = [
  [/pixelate\(rgb, low=\(384/, 'pixel art is read on its own grid with advkit.pixgrid (never averaged down to 384x216)'],
  [/384\s*x\s*216 game pixels/i, "Isolation's rooms are 480x270 game pixels, read on the painting's own grid"],
  [/48 colou?rs, drawn 5x/i, 'no palette cut; drawn 4x (480x270 at 1920x1080)'],
  [/all drawn at scale 2\.5/, 'pixel-art sprites are drawn at scale 2.0 in a 480-wide game'],
  [/\bfive[- ](?:persona|panel reviewer|review persona)/i, 'the review panel has six personas (the AI Agent was added)'],
  [/(?:^|[^\d])-30 LUFS/, 'room beds are mastered to about -20 LUFS (measure, gain, limiter)'],
  [/delaying each by the clip lengths/i, 'lines that follow voiced lines use a sequence with after_voice (advkit.voice.talk)'],
];

function files() {
  const out = [];
  for (const f of ['README.md', 'CLAUDE.md', 'ADVENTURE_BUILDER.md', 'TECHNICAL_DEEP_DIVE.md']) if (existsSync(join(ROOT, f))) out.push(join(ROOT, f));
  for (const f of readdirSync(join(ROOT, 'docs'))) if (f.endsWith('.md') && f !== 'HISTORY.md') out.push(join(ROOT, 'docs', f));
  const skills = join(ROOT, '.claude', 'skills');
  if (existsSync(skills)) for (const d of readdirSync(skills)) if (existsSync(join(skills, d, 'SKILL.md'))) out.push(join(skills, d, 'SKILL.md'));
  const walk = (d) => { for (const f of readdirSync(d)) {
    const p = join(d, f);
    if (f === 'node_modules' || f.startsWith('.') || f === '__pycache__') continue;
    if (statSync(p).isDirectory()) walk(p); else if (f === 'README.md') out.push(p);
  } };
  walk(join(ROOT, 'tools'));
  return out;
}

export function findRetired() {
  const hits = [];
  for (const f of files()) {
    readFileSync(f, 'utf8').split('\n').forEach((line, i) => {
      for (const [re, now] of RETIRED) if (re.test(line)) hits.push(`${relative(ROOT, f)}:${i + 1}: ${line.trim().slice(0, 90)}\n    retired: ${now}`);
    });
  }
  return hits;
}

/** The rows of the first markdown table after a heading matching `start` (up to a heading matching `stop`):
 *  type -> { line, fields (backticked names in the Fields cell), names (backticked names anywhere in the row), see }. */
export function effectRows(md, start, stop) {
  const lines = md.split('\n');
  const at = lines.findIndex((l) => start.test(l));
  const rows = new Map();
  if (at < 0) return rows;
  const named = (text) => new Set([...text.matchAll(/`([a-z_]+)\b/g)].map((m) => m[1]));
  for (let j = at + 1; j < lines.length && !stop.test(lines[j]); j++) {
    if (!lines[j].startsWith('|')) continue;
    const cells = lines[j].split(/(?<!\\)\|/).slice(1, -1).map((c) => c.trim());
    const types = [...cells[0].matchAll(/`([a-z_]+)`/g)].map((m) => m[1]);
    if (cells.length < 2 || !types.length) continue;
    const row = { line: j + 1, fields: named(cells[1]), names: named(cells.slice(1).join(' ')), see: /SCENARIO_SCHEMA/.test(cells.slice(1).join(' ')) };
    for (const t of types) rows.set(t, row);
  }
  return rows;
}

/** Where SCENARIO_SCHEMA, ADVENTURE_BUILDER and tools/schema-keys.json disagree (empty: in step). */
export function schemaDrift({ keys, schema, builder } = {}) {
  keys ??= JSON.parse(readFileSync(join(ROOT, 'tools/schema-keys.json'), 'utf8')).kinds;
  schema ??= readFileSync(join(ROOT, 'docs/SCENARIO_SCHEMA.md'), 'utf8');
  builder ??= readFileSync(join(ROOT, 'ADVENTURE_BUILDER.md'), 'utf8');
  const out = [];
  const fieldKeys = new Set(keys.effect.keys.filter((k) => k !== 'type'));
  const sch = effectRows(schema, /^### Effect Types/, /^#{2,3} /);
  const ab = effectRows(builder, /^## Effects Reference/, /^## /);
  for (const t of keys.effect.types) {
    const s = sch.get(t), a = ab.get(t);
    if (!s) out.push(`docs/SCENARIO_SCHEMA.md (Effect Types): no row for the effect \`${t}\``);
    if (!a) out.push(`ADVENTURE_BUILDER.md (Effects Reference): no row for the effect \`${t}\``);
    if (!s || !a || a.see) continue;
    const missing = [...s.fields].filter((k) => fieldKeys.has(k) && !a.names.has(k));
    if (missing.length) out.push(`ADVENTURE_BUILDER.md:${a.line}: the \`${t}\` row doesn't name ${missing.map((k) => `\`${k}\``).join(', ')} (SCENARIO_SCHEMA.md:${s.line} does)`);
  }
  const anywhere = new Set([...sch.values()].flatMap((r) => [...r.names]));
  const unnamed = [...fieldKeys].filter((k) => !anywhere.has(k));
  if (unnamed.length) out.push(`docs/SCENARIO_SCHEMA.md (Effect Types): no row names the effect field(s) ${unnamed.map((k) => `\`${k}\``).join(', ')}`);
  for (const kind of ['view', 'object', 'sprite']) {
    const missing = (keys[kind]?.keys || []).filter((k) => !new RegExp(`[\`.]${k}\\b`).test(schema));
    if (missing.length) out.push(`docs/SCENARIO_SCHEMA.md: the ${kind} key(s) ${missing.map((k) => `\`${k}\``).join(', ')} are not described anywhere`);
  }
  return out;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const hits = findRetired(), drift = schemaDrift();
  for (const h of hits) console.log(h);
  for (const d of drift) console.log(d);
  console.log(hits.length ? `\n${hits.length} retired fact(s) in the docs` : 'docs: no retired facts');
  console.log(drift.length ? `${drift.length} place(s) where the schema docs and types.ts disagree` : 'schema docs: in step with types.ts');
  process.exit(hits.length || drift.length ? 1 : 0);
}
