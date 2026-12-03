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

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const hits = findRetired();
  for (const h of hits) console.log(h);
  console.log(hits.length ? `\n${hits.length} retired fact(s) in the docs` : 'docs: no retired facts');
  process.exit(hits.length ? 1 : 0);
}
