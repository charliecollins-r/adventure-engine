// design.md's opening against the game's own (round 13, the Builder on Follow the Water: design.md still said
// "three scenes, about 20 s, five lines, Older Joe" while the game played four scenes, about 40 s and seven lines by
// David). A builder's agent reads design.md first, so a stale one teaches the next game the wrong opening.
//
// Opt in with `metadata.lint.design_opening: true` (design.md beside adventure.json). The design's first `## ` section
// whose heading names the intro or the opening is read for what it states, each checked only when it is stated:
//   - "N scenes" (a number or a word up to twelve), and its numbered list (one item per scene), against the number
//     of `setting.intro_scenes`;
//   - "N lines" ("five lines", "7 narrator lines") against the scenes' lines;
//   - "about N s" (in the heading or the text) against the opening's length as the player times it
//     (showcase-checklist.mjs introSeconds), within 5 s.
import { readFileSync, existsSync } from 'fs';
import { join, dirname } from 'path';
import { introSeconds } from './showcase-checklist.mjs';

const WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
const NUM = `(\\d+|${WORDS.join('|')})`;
const num = (w) => (/^\d+$/.test(w) ? Number(w) : WORDS.indexOf(w.toLowerCase()));
export const SECONDS_SLACK = 5;

/** The design's opening section: { heading, text }, or null. */
export function openingSection(md) {
  const parts = String(md).split(/^## /m).slice(1);
  for (const p of parts) {
    const nl = p.indexOf('\n');
    const heading = (nl < 0 ? p : p.slice(0, nl)).trim();
    if (/\b(intro|opening)\b/i.test(heading)) return { heading, text: nl < 0 ? '' : p.slice(nl + 1) };
  }
  return null;
}

/** What the section states: { scenes, listed, lines, seconds } (each null when it doesn't say). */
export function stated(section) {
  const all = `${section.heading}\n${section.text}`;
  const first = (rx) => { const m = all.match(rx); return m ? num(m[1]) : null; };
  const listed = (section.text.match(/^\d+\. /gm) || []).length || null;
  const s = all.match(/\babout (\d+(?:\.\d+)?) ?(?:s|seconds)\b/i);
  return {
    scenes: first(new RegExp(`\\b${NUM} scenes\\b`, 'i')),
    listed,
    lines: first(new RegExp(`\\b${NUM} (?:short )?(?:narrator |narrated )?lines\\b`, 'i')),
    seconds: s ? Number(s[1]) : null,
  };
}

/** The mismatches between a design.md's text and the adventure's opening, as phrases. */
export function compare(md, adventure, { dir = null } = {}) {
  const sec = openingSection(md);
  if (!sec) return ['it has no "## …" section about the intro or the opening'];
  const scenes = adventure.setting?.intro_scenes || [];
  const lines = scenes.reduce((n, sc) => n + (sc.lines || []).length, 0);
  const st = stated(sec);
  const out = [];
  if (st.scenes !== null && st.scenes !== scenes.length) out.push(`says ${st.scenes} scenes, setting.intro_scenes has ${scenes.length}`);
  if (st.listed !== null && st.listed !== scenes.length) out.push(`lists ${st.listed} numbered scenes, setting.intro_scenes has ${scenes.length}`);
  if (st.lines !== null && st.lines !== lines) out.push(`says ${st.lines} lines, the scenes have ${lines}`);
  if (st.seconds !== null && scenes.length) {
    const t = introSeconds(scenes, { dir });
    if (Math.abs(t - st.seconds) > SECONDS_SLACK) out.push(`says about ${st.seconds} s, the opening runs about ${t} s`);
  }
  return out.map((m) => `"## ${sec.heading}" ${m}`);
}

export function check(s, ctx = {}) {
  if (!s.metadata?.lint?.design_opening || !ctx.file) return [];
  const dir = dirname(ctx.file);
  const path = join(dir, 'design.md');
  if (!existsSync(path)) return ['design opening: metadata.lint.design_opening is on but there is no design.md beside adventure.json'];
  const bad = compare(readFileSync(path, 'utf8'), s, { dir });
  return bad.length ? [`design opening: design.md is out of step with setting.intro_scenes: ${bad.join('; ')} (rewrite the section from the game)`] : [];
}
