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
 * Every effect type has a row in ADVENTURE_SCHEMA's Effect Types table and in ADVENTURE_BUILDER's Effects Reference;
 * every field an ADVENTURE_SCHEMA row names is named in the builder's guide row too (or that row says "see
 * ADVENTURE_SCHEMA"); every effect field is named in some ADVENTURE_SCHEMA row; and every view, object and sprite key
 * appears in ADVENTURE_SCHEMA. So a new field can't land in types.ts and one guide and miss the other.
 *
 * And the Build page's numbers (buildNumbersDrift): the capability map's EFFECTS and CONDITIONS lists
 * (client/src/components/BuildMatrix.tsx) name every effect and condition type in tools/schema-keys.json (as
 * ADVENTURE_SCHEMA's rows: equip/unequip_item and meter_below/above one each, the composites all_of/any_of left out),
 * its PLANNED set names only listed types, the menu's BUILD_NUMBERS count from TOOLBOX (no number typed in), and
 * CLAUDE.md's "N rows ...; M work" lines match.
 *
 * And the repository (repoDrift): every github.com/<owner>/<repo> in the Build page (REPO, the agent prompt's clone
 * line), README.md and CONTRIBUTING.md is the one client/package.json's "repository" names (GitHub-hosted uploads,
 * github.com/user-attachments/..., such as the README's trailers, are not a repository).
 *
 * And the README's facts (readmeDrift), in README.md and in adventures/README.md (README_FACT_FILES): the adventures
 * table's rows ("| [**Title**](adventures/<id>/) | …", or "(<id>/)" from inside adventures/) come in
 * adventures/manifest.json's order, each quoting its card's `metadata.play_time` as written (plain hyphen); every row
 * linking a round ("[N](reviews/<id>/round-N.json)", "../reviews/…" from inside adventures/, or "[**avg**](…)" in the
 * README's one table) names the newest round and gives the panel average in reviews/<id>/latest.json as **avg**, every
 * game in the adventures table has such a row, and the averages in the chart's alt text are newest averages too.
 *
 * And the framing (oneShotClaims): no public copy or card words claim a finished game from one prompt (owner, Dec 19 2026),
 * and no card words (an adventure's `metadata` strings: credits, made_note, …) open with "Made by an AI agent"
 * (AI_BOAST_OPENING; owner, Dec 18-19 2026: an agent lays the foundation, people make it lovable).
 */
import { readFileSync, readdirSync, existsSync, statSync } from 'fs';
import { join, relative, dirname } from 'path';
import { fileURLToPath } from 'url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

export const RETIRED = [
  [/pixelate\(rgb, low=\(384/, 'pixel art is read on its own grid with advkit.pixgrid (never averaged down to 384x216)'],
  [/384\s*x\s*216 game pixels/i, "Blackmarsh's rooms are 480x270 game pixels, read on the painting's own grid"],
  [/48 colou?rs, drawn 5x/i, 'no palette cut; drawn 4x (480x270 at 1920x1080)'],
  [/all drawn at scale 2\.5/, 'pixel-art sprites are drawn at scale 2.0 in a 480-wide game'],
  [/\bfive[- ](?:persona|panel reviewer|review persona)/i, 'the review panel has six reviewers (critic, player, designer, director, polish lead, builder; the older personas are their lenses)'],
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
    const row = { line: j + 1, fields: named(cells[1]), names: named(cells.slice(1).join(' ')), see: /ADVENTURE_SCHEMA/.test(cells.slice(1).join(' ')) };
    for (const t of types) rows.set(t, row);
  }
  return rows;
}

/** Where ADVENTURE_SCHEMA, ADVENTURE_BUILDER and tools/schema-keys.json disagree (empty: in step). */
export function schemaDrift({ keys, schema, builder } = {}) {
  keys ??= JSON.parse(readFileSync(join(ROOT, 'tools/schema-keys.json'), 'utf8')).kinds;
  schema ??= readFileSync(join(ROOT, 'docs/ADVENTURE_SCHEMA.md'), 'utf8');
  builder ??= readFileSync(join(ROOT, 'ADVENTURE_BUILDER.md'), 'utf8');
  const out = [];
  const fieldKeys = new Set(keys.effect.keys.filter((k) => k !== 'type'));
  const sch = effectRows(schema, /^### Effect Types/, /^#{2,3} /);
  const ab = effectRows(builder, /^## Effects Reference/, /^## /);
  for (const t of keys.effect.types) {
    const s = sch.get(t), a = ab.get(t);
    if (!s) out.push(`docs/ADVENTURE_SCHEMA.md (Effect Types): no row for the effect \`${t}\``);
    if (!a) out.push(`ADVENTURE_BUILDER.md (Effects Reference): no row for the effect \`${t}\``);
    if (!s || !a || a.see) continue;
    const missing = [...s.fields].filter((k) => fieldKeys.has(k) && !a.names.has(k));
    if (missing.length) out.push(`ADVENTURE_BUILDER.md:${a.line}: the \`${t}\` row doesn't name ${missing.map((k) => `\`${k}\``).join(', ')} (ADVENTURE_SCHEMA.md:${s.line} does)`);
  }
  const anywhere = new Set([...sch.values()].flatMap((r) => [...r.names]));
  const unnamed = [...fieldKeys].filter((k) => !anywhere.has(k));
  if (unnamed.length) out.push(`docs/ADVENTURE_SCHEMA.md (Effect Types): no row names the effect field(s) ${unnamed.map((k) => `\`${k}\``).join(', ')}`);
  for (const kind of ['view', 'object', 'sprite']) {
    const missing = (keys[kind]?.keys || []).filter((k) => !new RegExp(`[\`.]${k}\\b`).test(schema));
    if (missing.length) out.push(`docs/ADVENTURE_SCHEMA.md: the ${kind} key(s) ${missing.map((k) => `\`${k}\``).join(', ')} are not described anywhere`);
  }
  return out;
}

/** Types the capability map shows as one row with another (as ADVENTURE_SCHEMA's tables do), and the composites it
 *  leaves out. */
export const MAP_MERGED = { unequip_item: 'equip_item', meter_above: 'meter_below' };
export const MAP_LEFT_OUT = ['all_of', 'any_of'];

/** The names in one of BuildMatrix's lists: `const NAME: [string, string][] = [ ['x', '...'], ... ];`. */
export function mapList(src, name) {
  const at = src.indexOf(`const ${name}`);
  if (at < 0) return null;
  const end = src.indexOf('\n];', at);
  return [...src.slice(at, end).matchAll(/\[\s*'([a-z_]+)'\s*,/g)].map((m) => m[1]);
}

/** Where the Build page's numbers could drift from the schema (empty: in step). */
export function buildNumbersDrift({ keys, matrix, loader, claude } = {}) {
  keys ??= JSON.parse(readFileSync(join(ROOT, 'tools/schema-keys.json'), 'utf8')).kinds;
  matrix ??= readFileSync(join(ROOT, 'client/src/components/BuildMatrix.tsx'), 'utf8');
  loader ??= readFileSync(join(ROOT, 'client/src/components/AdventureLoader.tsx'), 'utf8');
  claude ??= readFileSync(join(ROOT, 'CLAUDE.md'), 'utf8');
  const out = [];
  const planned = [...(matrix.match(/const PLANNED = new Set\(\[([^\]]*)\]/)?.[1] ?? '').matchAll(/'([a-z_]+)'/g)].map((m) => m[1]);
  const counts = {};
  for (const [kind, list] of [['effect', 'EFFECTS'], ['condition', 'CONDITIONS']]) {
    const names = mapList(matrix, list);
    if (!names) { out.push(`BuildMatrix.tsx: no ${list} list`); continue; }
    const want = new Set(keys[kind].types.filter((t) => !MAP_LEFT_OUT.includes(t)).map((t) => MAP_MERGED[t] ?? t));
    const have = new Set(names);
    const missing = [...want].filter((t) => !have.has(t)), extra = [...have].filter((t) => !want.has(t));
    if (missing.length) out.push(`BuildMatrix.tsx ${list}: missing the ${kind} type(s) ${missing.map((t) => `\`${t}\``).join(', ')} (tools/schema-keys.json has them)`);
    if (extra.length) out.push(`BuildMatrix.tsx ${list}: ${extra.map((t) => `\`${t}\``).join(', ')} is not a ${kind} type in tools/schema-keys.json`);
    if (names.length !== have.size) out.push(`BuildMatrix.tsx ${list}: a type is listed twice`);
    counts[kind] = { rows: names.length, working: names.filter((t) => !planned.includes(t)).length };
  }
  const listed = new Set([...(mapList(matrix, 'EFFECTS') ?? []), ...(mapList(matrix, 'CONDITIONS') ?? [])]);
  for (const t of planned) if (!listed.has(t)) out.push(`BuildMatrix.tsx PLANNED: \`${t}\` is not in EFFECTS or CONDITIONS`);
  const nums = loader.match(/BUILD_NUMBERS[^=]*=\s*\[([\s\S]*?)\n\];/)?.[1] ?? '';
  if (!/TOOLBOX\.effects\.working/.test(nums) || !/TOOLBOX\.conditions\.working/.test(nums)) out.push('AdventureLoader.tsx BUILD_NUMBERS: count the effects and conditions from TOOLBOX (BuildMatrix.tsx), never typed in');
  const eff = claude.match(/Effect Types has (\d+) rows[^;]*; (\d+) work/), cond = claude.match(/Conditions has (\d+) table rows[^;]*; (\d+) of them work/);
  if (counts.effect && eff && (+eff[1] !== counts.effect.rows || +eff[2] !== counts.effect.working)) out.push(`CLAUDE.md: "Effect Types has ${eff[1]} rows; ${eff[2]} work", the map lists ${counts.effect.rows}, ${counts.effect.working} working`);
  if (counts.condition && cond && (+cond[1] !== counts.condition.rows || +cond[2] !== counts.condition.working)) out.push(`CLAUDE.md: "Conditions has ${cond[1]} table rows; ${cond[2]} of them work", the map lists ${counts.condition.rows}, ${counts.condition.working} working`);
  return out;
}

/** The GitHub repository named anywhere a person or an agent is sent to clone it (the Build page's REPO and agent
 *  prompt, the README) is the one client/package.json's "repository" names (empty: in step). A renamed repository
 *  is changed in package.json, and this says every place still on the old name. */
export function repoDrift({ pkg, texts } = {}) {
  pkg ??= JSON.parse(readFileSync(join(ROOT, 'client/package.json'), 'utf8'));
  texts ??= Object.fromEntries(['client/src/components/AdventureLoader.tsx', 'README.md', 'CONTRIBUTING.md']
    .filter((f) => existsSync(join(ROOT, f))).map((f) => [f, readFileSync(join(ROOT, f), 'utf8')]));
  const url = typeof pkg.repository === 'string' ? pkg.repository : pkg.repository?.url;
  const want = url?.match(/github\.com[/:]([\w-]+\/[\w.-]+?)(?:\.git)?$/)?.[1];
  if (!want) return ['client/package.json: no "repository" with a github.com URL (the one the guides clone)'];
  const out = [];
  for (const [f, src] of Object.entries(texts)) {
    for (const m of src.matchAll(/github\.com\/([\w-]+\/[\w.-]+?)(?:\.git)?(?=[/\s)'"`#]|$)/gm)) {
      // GitHub-hosted uploads (the README's trailers) live under github.com/user-attachments, not a repository
      if (m[1] !== want && !m[1].startsWith('user-attachments/')) out.push(`${f}: github.com/${m[1]}, but client/package.json's repository is github.com/${want}`);
    }
  }
  return [...new Set(out)];
}

/** The Build page's agent prompt sends an agent to sections of the agent guide by name; each name it uses must still be
 *  a heading there (a renamed section would send every new agent looking for nothing). */
export const PROMPT_SECTIONS = ['Dark Factory', 'First-Try Checklist', 'Ground Rules', 'Fast path', 'Build order for a showcase', 'The Showcase Recipe', 'Writing the Words', 'Work in Parallel: Sub-agents Make It Fast', 'The Art List', 'The Review Panel'];
export function promptSectionsDrift({ loader, skill } = {}) {
  loader ??= readFileSync(join(ROOT, 'client/src/components/AdventureLoader.tsx'), 'utf8');
  skill ??= readFileSync(join(ROOT, '.claude/skills/adventure-builder/SKILL.md'), 'utf8');
  const prompt = loader.match(/const AGENT_PROMPT = `([\s\S]*?)`;/)?.[1];
  if (!prompt) return ['client/src/components/AdventureLoader.tsx: no AGENT_PROMPT found (check-docs reads its section names)'];
  const heads = [...skill.matchAll(/^#{1,4}\s+(.+)$/gm)].map((m) => m[1].trim().toLowerCase());
  return PROMPT_SECTIONS.filter((name) => prompt.includes(name) && !heads.some((h) => h.startsWith(name.toLowerCase()) || h.startsWith(`the ${name.toLowerCase()}`)))
    .map((name) => `AdventureLoader.tsx AGENT_PROMPT names the agent guide's "${name}", but SKILL.md has no heading by that name`);
}

/** An adventure's FEATURES.md maps each thing a player sees to where it is in adventure.json and the module that builds
 *  it ("Built by", relative to adventures/<id>/scripts/, the adventure, tools/advkit or the repository). Every view or
 *  object id the second column names in backticks must appear in one of the .py files the fourth column names, or in
 *  the adventure's generator (`metadata.generated_by`), by its id or its picture's file name (round 12 of The Harvest
 *  found nine rows pointing at the wrong module). Rows naming no .py file are skipped, and so are ids no script in
 *  scripts/ holds whole (built from parts by code: text can't check them). A named module that doesn't exist fails. */
export function featuresDrift({ root = ROOT } = {}) {
  const out = [];
  const dir = join(root, 'adventures');
  if (!existsSync(dir)) return out;
  for (const id of readdirSync(dir)) {
    const f = join(dir, id, 'FEATURES.md'), sj = join(dir, id, 'adventure.json'), scripts = join(dir, id, 'scripts');
    if (!existsSync(f) || !existsSync(sj)) continue;
    let s;
    try { s = JSON.parse(readFileSync(sj, 'utf8')); } catch { continue; }
    const ids = new Set([...(s.views || []).map((v) => v.id), ...(s.objects || []).map((o) => o.id)]);
    // an art module builds the picture, not the id: its file's name (stem) counts as the id
    const stems = new Map([...(s.views || []).map((v) => [v.id, v.background_file]), ...(s.objects || []).map((o) => [o.id, o.sprite?.file])]
      .map(([k, file]) => [k, file ? file.split('/').pop().replace(/\.[a-z0-9]+$/i, '') : null]));
    const cache = new Map();
    const read = (rel) => {   // relative to scripts/, the adventure folder, tools/advkit or the repository
      if (!cache.has(rel)) {
        const p = [join(scripts, rel), join(dir, id, rel), join(root, 'tools/advkit', rel), join(root, rel)].find((q) => existsSync(q));
        cache.set(rel, p ? readFileSync(p, 'utf8') : null);
      }
      return cache.get(rel);
    };
    const all = () => {
      if (!cache.has('*')) {
        const walk = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? walk(join(d, e.name)) : e.name.endsWith('.py') ? [readFileSync(join(d, e.name), 'utf8')] : []);
        cache.set('*', existsSync(scripts) ? walk(scripts).join('\n') : '');
      }
      return cache.get('*');
    };
    // a generator that is a driver (Blackmarsh's build_adventure.py runs scripts/parts/): the folders it imports count as it
    const genParts = (gen) => {
      const t = read(gen.replace(/^scripts\//, ''));
      if (t === null || !existsSync(scripts)) return [];
      return readdirSync(scripts, { withFileTypes: true }).filter((e) => e.isDirectory() && e.name !== '__pycache__' && new RegExp(`(^|[^\\w])${e.name}[./]`).test(t)).map((e) => e.name);
    };
    const genText = (rel) => {
      const t = read(rel);
      if (t === null) return t;
      return [t, ...genParts(rel).flatMap((d) => readdirSync(join(scripts, d)).filter((n) => n.endsWith('.py')).map((n) => readFileSync(join(scripts, d, n), 'utf8')))].join('\n');
    };
    const lines = readFileSync(f, 'utf8').split('\n');
    lines.forEach((line, i) => {
      if (!line.startsWith('|')) return;
      const cols = line.split('|').slice(1, -1);
      if (cols.length < 4) return;
      const mods = [...cols[3].matchAll(/`([\w./-]+\.py)`/g)].map((m) => m[1]);
      if (!mods.length) return;
      const missingMods = mods.filter((m) => read(m) === null);
      for (const m of missingMods) out.push(`adventures/${id}/FEATURES.md:${i + 1}: "Built by" names \`${m}\`, which is not in scripts/, the adventure, tools/advkit or the repository`);
      // the generator (metadata.generated_by) defines every id; a row that names only the art module counts it too
      const gen = s.metadata?.generated_by;
      const texts = [...mods.map(read), ...(gen && !mods.some((m) => m === gen || m === gen.replace(/^scripts\//, '') || genParts(gen).some((d) => m.startsWith(`${d}/`))) ? [genText(gen.replace(/^scripts\//, ''))] : [])].filter((t) => t !== null && t !== undefined);
      if (!texts.length) return;
      const named = [...cols[1].matchAll(/`([^`]+)`/g)].flatMap((m) => m[1].split(/[\s,]+/)).map((w) => w.replace(/[^\w-]/g, '')).filter((w) => ids.has(w));
      for (const w of new Set(named)) {
        const re = new RegExp(`(^|[^\\w])${w.replace(/-/g, '\\-')}([^\\w]|$)`);
        const stem = stems.get(w), reStem = stem && new RegExp(`(^|[^\\w])${stem.replace(/[-.]/g, '\\$&')}([^\\w]|$)`);
        if (texts.some((t) => re.test(t) || (reStem && reStem.test(t)))) continue;
        if (!re.test(all())) continue;   // built from parts: no module holds the id
        out.push(`adventures/${id}/FEATURES.md:${i + 1}: \`${w}\` is not in ${mods.map((m) => `\`${m}\``).join(', ')} (the "Built by" column); another script defines it`);
      }
    });
  }
  return out;
}

/** No studio, game series or console named in public copy (owner, Dec 2026: the README dropped "Sierra"): the README
 *  and every adventure's card words (`metadata`, which the Play grid and About show). Returns {errors, notes}: every
 *  hit is an error (card words were notes until the three showcases were clean, Dec 12 2026); notes stay empty. */
export const NAMES = /\b(Sierra(?: On-Line)?|LucasArts|King'?s Quest|KQ ?[1-8]\b|SNES|Nintendo|Sega|Super NES|Commodore|Amiga)\b/i;
export function publicNames({ root = ROOT } = {}) {
  const errors = [], notes = [];
  const readme = join(root, 'README.md');
  if (existsSync(readme)) readFileSync(readme, 'utf8').split('\n').forEach((line, i) => {
    const m = line.match(NAMES);
    if (m) errors.push(`README.md:${i + 1}: names "${m[1]}" in public copy (say the style instead: "early-90s painted adventure", "a classic adventure death")`);
  });
  const dir = join(root, 'adventures');
  if (existsSync(dir)) for (const id of readdirSync(dir)) {
    const f = join(dir, id, 'adventure.json');
    if (!existsSync(f)) continue;
    let md;
    try { md = JSON.parse(readFileSync(f, 'utf8')).metadata || {}; } catch { continue; }
    const walk = (x, path) => {
      if (typeof x === 'string') { const m = x.match(NAMES); if (m) errors.push(`adventures/${id}: metadata.${path} names "${m[1]}" ("${x.slice(Math.max(0, m.index - 30), m.index + 40)}")`); }
      else if (Array.isArray(x)) x.forEach((y, i) => walk(y, `${path}[${i}]`));
      else if (x && typeof x === 'object') for (const [k, v] of Object.entries(x)) if (k !== 'lint') walk(v, path ? `${path}.${k}` : k);
    };
    walk(md, '');
  }
  return { errors, notes };
}

/** No "one prompt → a finished game" claims in public copy (owner, Dec 19 2026): a one-line prompt is a great way to get
 *  an adventure's foundation working, and people's rounds of play and polish make it lovable; a finished game framed as
 *  one-shot loses players to AI-slop friction before they try it. Scans the README, ADVENTURE_BUILDER.md,
 *  CONTRIBUTING.md, docs/STEAM.md, the Build page and card components, and every adventure's card words (`metadata`,
 *  but not `lint` or `made_prompt`, the prompt itself). Say what the agent laid down and what people added instead. */
export const ONE_SHOT = [
  /\bone[- ]shot(?:ted)?\s+(?:prompts?|builds?|games?|adventures?|it)\b/i,
  /\b(?:built|made|generated|created|written)\s+(?:in\s+)?one[- ]shot\b/i,
  /\bone[- ]shot(?:ted)?\s+by\b/i,
  /\b(?:game|adventure)s?\s+(?:was\s+|were\s+)?(?:built|made|generated|created)\s+(?:entirely\s+)?(?:by\s+(?:an?\s+)?(?:AI\s+)?agents?\s+)?from\s+(?:a\s+single|one|a)\s+(?:prompt|sentence|line)\b/i,
  /\b(?:one|a\s+single)\s+(?:prompt|sentence|line)\s*(?:→|->|to)\s*(?:a\s+)?(?:playable\s+|finished\s+)?(?:game|adventure)\b/i,
  /\bprompts?\s+to\s+a\s+(?:playable|finished)\s+(?:game|adventure)\b/i,
  /\bfinished\b[^.]{0,60}\bfrom\s+(?:one|a\s+single)\s+(?:prompt|sentence|line)\b/i,
  /\bentirely\s+(?:made\s+|built\s+)?by\s+(?:an?\s+)?AI\b/i,
  /\b(?:built|made)\s+by\s+(?:an?\s+)?(?:AI\s+)?agents?\s+from\s+(?:a\s+single|one)\s+(?:prompt|sentence|line)\b/i,
];
export const ONE_SHOT_FILES = ['README.md', 'ADVENTURE_BUILDER.md', 'CONTRIBUTING.md', 'docs/STEAM.md',
  'client/src/components/AdventureLoader.tsx', 'client/src/components/AdventureCard.tsx', 'client/src/components/BuildClips.tsx'];
/** Card words that open by crediting the AI alone ("Made by an AI agent: story, puzzles, code …"). Narrow on purpose:
 *  only the opening of a card string; say "An AI agent laid the foundation: …" and what people added instead. */
export const AI_BOAST_OPENING = /^\s*Made\s+(?:entirely\s+)?by\s+(?:an?\s+)?AI\b/i;
/** The maker line a card would show for metadata.made_by, as AdventureCard's makerLine() builds it ("Made by …"),
 *  when that line opens by crediting the AI (Dec 28 2026, the independent panel: Tilly's About opened "Made by an AI
 *  agent, plus some human love", which no string check caught because the "Made by" is added by the card). Null if
 *  it is fine or there is none. */
export function makerBoast(madeBy) {
  const by = typeof madeBy === 'string' ? madeBy.trim() : '';
  if (!by) return null;
  const line = /^made\b/i.test(by) ? by : `Made by ${by}`;
  return AI_BOAST_OPENING.test(line) ? line : null;
}
export function oneShotClaims({ root = ROOT, texts } = {}) {
  const out = [];
  const check = (where, text) => { for (const re of ONE_SHOT) { const m = text.match(re); if (m) { out.push(`${where}: claims a game from one prompt ("${m[0]}"): call the prompt the foundation, and say what people added`); return; } } };
  const docs = texts ?? Object.fromEntries(ONE_SHOT_FILES.filter((f) => existsSync(join(root, f))).map((f) => [f, readFileSync(join(root, f), 'utf8')]));
  for (const [f, text] of Object.entries(docs)) text.split('\n').forEach((line, i) => check(`${f}:${i + 1}`, line));
  const dir = join(root, 'adventures');
  let shipped = new Set();
  try { shipped = new Set(JSON.parse(readFileSync(join(dir, 'manifest.json'), 'utf8'))); } catch { /* no manifest */ }
  if (!texts && existsSync(dir)) for (const id of readdirSync(dir)) {
    const f = join(dir, id, 'adventure.json');
    if (!existsSync(f)) continue;
    let md;
    try { md = JSON.parse(readFileSync(f, 'utf8')).metadata || {}; } catch { continue; }
    const walk = (x, path) => {
      if (typeof x === 'string') {
        check(`adventures/${id}: metadata.${path}`, x);
        if (AI_BOAST_OPENING.test(x)) out.push(`adventures/${id}: metadata.${path} opens with "${x.match(AI_BOAST_OPENING)[0].trim()}": say "An AI agent laid the foundation" and what people added (the Marguerite's credits are the model)`);
      }
      else if (Array.isArray(x)) x.forEach((y, i) => walk(y, `${path}[${i}]`));
      else if (x && typeof x === 'object') for (const [k, v] of Object.entries(x)) if (k !== 'lint' && k !== 'made_prompt') walk(v, path ? `${path}.${k}` : k);
    };
    walk(md, '');
    const boast = shipped.has(id) && makerBoast(md.made_by);
    if (boast) out.push(`adventures/${id}: metadata.made_by makes the card's maker line "${boast}": drop made_by (the card reads "Made with Adventure Engine") and say what the agent and people did in the credits`);
  }
  return out;
}

/** The README's facts that go stale first (owner, Dec 20 2026: "wherever you mention those scores, they're still pretty
 *  stale"). Cheap checks against the data, in each of README_FACT_FILES (`file`): (1) the adventures table's rows come
 *  in adventures/manifest.json's order and none is missing; (2) each row quotes its card's `metadata.play_time` exactly
 *  (a plain hyphen, as the card shows it); (3) every row linking a round names the newest one and gives that adventure's
 *  newest panel average (reviews/<id>/latest.json: its `average`, else the mean of its personas' scores) as **avg**, and
 *  the panel chart's alt text ("now a, b, c and d") holds only current averages. The README has one table (title,
 *  hook, play time, the average linked to its round); adventures/README.md has the hooks table and the scores by round. */
export function panelAverage(latest) {
  if (typeof latest?.average === 'number') return latest.average;
  const scores = (latest?.personas || []).map((p) => p.score).filter((n) => typeof n === 'number');
  return scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : null;
}
export const README_FACT_FILES = ['README.md', 'adventures/README.md'];
export function readmeDrift({ root = ROOT, readme, file = 'README.md' } = {}) {
  const out = [];
  const text = readme ?? (existsSync(join(root, file)) ? readFileSync(join(root, file), 'utf8') : null);
  const manifestFile = join(root, 'adventures', 'manifest.json');
  if (text === null || !existsSync(manifestFile)) return out;
  const manifest = JSON.parse(readFileSync(manifestFile, 'utf8'));
  const lines = text.split('\n');
  const rows = [];
  lines.forEach((line, i) => { const m = line.match(/^\|\s*\[\*\*[^*]+\*\*\]\((?:adventures\/)?([\w-]+)\/\)/); if (m && manifest.includes(m[1])) rows.push({ id: m[1], line, n: i + 1 }); });
  if (!rows.length) return out;   // a README with no adventures table has nothing to drift
  const order = rows.map((b) => b.id);
  for (const id of manifest) if (!order.includes(id)) out.push(`${file}: no row in the adventures table for \`${id}\`, which adventures/manifest.json lists (add "| [**Title**](adventures/${id}/) | … |")`);
  const want = manifest.filter((id) => order.includes(id));
  if (order.join() !== want.join()) out.push(`${file}:${rows[0].n}: the adventures table is in the order ${order.join(', ')}; the Play page's (adventures/manifest.json) is ${want.join(', ')}`);
  const scores = new Map(), newest = new Map();
  for (const b of rows) {
    const f = join(root, 'adventures', b.id, 'adventure.json');
    if (existsSync(f)) {
      let md = {};
      try { md = JSON.parse(readFileSync(f, 'utf8')).metadata || {}; } catch { /* the validator reports a broken file */ }
      if (md.play_time && !b.line.includes(md.play_time)) out.push(`${file}:${b.n}: \`${b.id}\`'s row doesn't say its card's play time, "${md.play_time}" (metadata.play_time, written the same way)`);
    }
    const r = join(root, 'reviews', b.id, 'latest.json');
    if (existsSync(r)) {
      let latest = null;
      try { latest = JSON.parse(readFileSync(r, 'utf8')); } catch { /* not ours to report */ }
      const avg = latest && panelAverage(latest);
      if (avg !== null && avg !== undefined) scores.set(b.id, avg.toFixed(2));
      if (typeof latest?.round === 'number') newest.set(b.id, latest.round);
    }
  }
  const scored = new Set();
  lines.forEach((line, i) => {
    const m = line.match(/^\|.*\]\((?:\.\.\/)?reviews\/([\w-]+)\/round-(\d+)\.json\)/);
    if (!m) return;
    const [, id, round] = m;
    scored.add(id);
    if (newest.has(id) && Number(round) !== newest.get(id)) out.push(`${file}:${i + 1}: the scores table gives \`${id}\`'s round ${round}; its newest is round ${newest.get(id)} (reviews/${id}/latest.json)`);
    const avg = scores.get(id);
    if (avg && !line.includes(`**${avg}**`)) out.push(`${file}:${i + 1}: the scores table doesn't give \`${id}\`'s newest panel average, **${avg}** (reviews/${id}/latest.json)`);
  });
  // A file with no scores column (the README since Dec 26 2026: adventures/README.md keeps the scores) needs no score rows.
  if (scored.size) for (const id of scores.keys()) if (!scored.has(id)) out.push(`${file}: the scores table has no row for \`${id}\` (link its newest round: [N](reviews/${id}/round-N.json))`);
  const current = new Set(scores.values());
  lines.forEach((line, i) => {
    const m = line.match(/readme-panel\.svg[^>]*\(now ([^)]+)\)/);
    if (!m) return;
    for (const n of m[1].match(/\d+\.\d+/g) || []) if (!current.has(Number(n).toFixed(2))) out.push(`${file}:${i + 1}: the panel chart's alt text says ${n}, which is no adventure's newest average (redraw with tools/make-readme-panel.py and copy its numbers)`);
  });
  return out;
}

/** The engine is not open source (owner, Dec 27 2026; README → License): free to play, build with and publish, but the
 *  engine, tools and app aren't free to copy or redistribute. No public copy may call it open source: the README, the
 *  builder docs, the menu and card components (the menu's Credits said "open-source") and every adventure's card words.
 *  A line that says it is NOT open source ("doesn't mean open source", "is not open source") is fine. */
export const OPEN_SOURCE = /\bopen[- ]source\b/i;
export const OPEN_SOURCE_NEGATED = /\b(?:not|isn't|isn’t|doesn't|doesn’t|never|no)\b[^.]{0,40}\bopen[- ]source\b/i;
export const OPEN_SOURCE_FILES = [...ONE_SHOT_FILES, 'client/src/components/CursorPanel.tsx', 'desktop/main.cjs'];
export function openSourceClaims({ root = ROOT, texts } = {}) {
  const out = [];
  const check = (where, text) => { if (OPEN_SOURCE.test(text) && !OPEN_SOURCE_NEGATED.test(text)) out.push(`${where}: calls the engine open source; it isn't (README → License): say "free to play and build with"`); };
  const docs = texts ?? Object.fromEntries(OPEN_SOURCE_FILES.filter((f) => existsSync(join(root, f))).map((f) => [f, readFileSync(join(root, f), 'utf8')]));
  for (const [f, text] of Object.entries(docs)) text.split('\n').forEach((line, i) => check(`${f}:${i + 1}`, line));
  const dir = join(root, 'adventures');
  if (!texts && existsSync(dir)) for (const id of readdirSync(dir)) {
    const f = join(dir, id, 'adventure.json');
    if (!existsSync(f)) continue;
    let md;
    try { md = JSON.parse(readFileSync(f, 'utf8')).metadata || {}; } catch { continue; }
    const walk = (x, path) => {
      if (typeof x === 'string') check(`adventures/${id}: metadata.${path}`, x);
      else if (Array.isArray(x)) x.forEach((y, i) => walk(y, `${path}[${i}]`));
      else if (x && typeof x === 'object') for (const [k, v] of Object.entries(x)) if (k !== 'lint') walk(v, path ? `${path}.${k}` : k);
    };
    walk(md, '');
  }
  return out;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const hits = findRetired(), drift = schemaDrift(), nums = buildNumbersDrift(), repo = repoDrift(), secs = promptSectionsDrift(), feats = featuresDrift(), names = publicNames(), shots = oneShotClaims(), oss = openSourceClaims(), facts = README_FACT_FILES.flatMap((file) => readmeDrift({ file }));
  for (const h of hits) console.log(h);
  for (const d of drift) console.log(d);
  for (const d of nums) console.log(d);
  for (const d of repo) console.log(d);
  for (const d of secs) console.log(d);
  for (const d of feats) console.log(d);
  for (const d of names.errors) console.log(d);
  for (const d of names.notes) console.log(`note: ${d}`);
  for (const d of shots) console.log(d);
  for (const d of oss) console.log(d);
  for (const d of facts) console.log(d);
  console.log(hits.length ? `\n${hits.length} retired fact(s) in the docs` : 'docs: no retired facts');
  console.log(drift.length ? `${drift.length} place(s) where the schema docs and types.ts disagree` : 'schema docs: in step with types.ts');
  console.log(nums.length ? `${nums.length} place(s) where the Build page's numbers could drift` : "Build page numbers: counted from the capability map, in step with types.ts");
  console.log(repo.length ? `${repo.length} place(s) that name another repository` : 'repository: one name everywhere (client/package.json)');
  console.log(secs.length ? `${secs.length} agent-guide section(s) the Build page's prompt names are gone` : "agent prompt: every guide section it names exists");
  console.log(feats.length ? `${feats.length} FEATURES.md row(s) name a module that doesn't build the id` : 'FEATURES.md: every "Built by" module holds the ids its row names');
  console.log(names.errors.length ? `${names.errors.length} studio or console name(s) in public copy` : `public copy: no studio or console names${names.notes.length ? ` in the README (${names.notes.length} in card words, notes above)` : ''}`);
  console.log(shots.length ? `${shots.length} place(s) in public copy that claim a game from one prompt` : 'public copy: no one-prompt claims (an agent lays the foundation; people make it lovable)');
  console.log(oss.length ? `${oss.length} place(s) in public copy that call the engine open source` : 'public copy: never calls the engine open source (README → License)');
  console.log(facts.length ? `${facts.length} README fact(s) out of step with the adventures or the reviews` : "README and adventures/README.md: the adventures in the Play page's order, play times, newest rounds and panel averages as the data has them");
  process.exit(facts.length || hits.length || drift.length || nums.length || repo.length || secs.length || feats.length || names.errors.length || shots.length || oss.length ? 1 : 0);
}
