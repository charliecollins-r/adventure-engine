// A pose that outlasts its line (Halfmoon round 20, the Director and the Player): a play_pose padded to cover the voiced
// line said beside it (he holds the book for the whole of "I take it down and thumb it…", the clip's length plus a
// second) goes on after the player skips that line: he stood holding the book silently for about 11 seconds, and a
// floor click answered with another Look while he held it. Give such a pose `ends_with_line: true` (a skip or a new
// action ends it, its deeds and `then` still in order) or cut its `seconds` to the motion itself.
//
// Read: every effect list; a play_pose there without `ends_with_line` whose seconds (the steps' sum) run more than
// MARGIN seconds past the longest voiced line in the same list, or that is padded to cover it (at least HELD seconds
// long and at least 80% of the line): either way a skipped line leaves him in the pose. Clip lengths come from ffprobe (skipped without it, or
// when the file is missing). Opt-in (`metadata.lint.pose_outlasts_line: true`, or `{allow: [object ids]}` to accept one):
// on Dec 22 2026 it finds such poses in Follow the Water, the Marguerite and Tilly too, which their own builders weigh.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const MARGIN = 3, HELD = 5;
const lengths = new Map();

function clipSeconds(dir, file) {
  const f = path.join(dir, file);
  if (lengths.has(f)) return lengths.get(f);
  let v = null;
  if (fs.existsSync(f)) {
    const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], { encoding: 'utf8' });
    const n = parseFloat(r.stdout);
    if (r.status === 0 && Number.isFinite(n)) v = n;
  }
  lengths.set(f, v);
  return v;
}

const poseSeconds = (e) => (e.steps?.length ? e.steps.reduce((n, st) => n + (Number(st?.seconds) || 0), 0) : Number(e.seconds) || 0);

function lists(s) {
  const out = [];
  const walk = (effs, where) => {
    if (!Array.isArray(effs)) return;
    out.push({ effs, where });
    for (const e of effs) {
      if (!e || typeof e !== 'object') continue;
      for (const k of ['then', 'else', 'effects', 'chain']) if (Array.isArray(e[k])) walk(e[k], where);
      for (const b of e.beats || []) walk(b?.effects, where);
      for (const st of e.steps || []) walk(st?.effects, where);
    }
  };
  for (const o of s.objects || []) for (const [i, it] of (o.interactions || []).entries()) walk(it?.then, `${o.id}.${it?.verb ?? '?'}${it?.item ? ` ${it.item}` : ''}[${i}]`);
  for (const ev of s.events || []) walk(ev?.effects, `event ${ev?.id}`);
  for (const v of s.views || []) walk(v?.on_enter, `view ${v?.id} on_enter`);
  return out;
}

export function find(s, ctx = {}) {
  if (!ctx.file) return [];
  const dir = path.dirname(ctx.file);
  const out = [];
  for (const { effs, where } of lists(s)) {
    const poses = effs.filter((e) => e?.type === 'play_pose' && e.ends_with_line !== true);
    if (!poses.length) continue;
    const voiced = effs.filter((e) => e?.type === 'message' && typeof e.voice === 'string');
    if (!voiced.length) continue;
    const line = Math.max(0, ...voiced.map((m) => clipSeconds(dir, m.voice) ?? 0));
    if (!line) continue;
    for (const p of poses) {
      const secs = poseSeconds(p);
      if ((secs > line + MARGIN || (secs >= HELD && secs >= 0.8 * line)) && !out.some((x) => x.where === where)) out.push({ where, secs, line });
    }
  }
  return out;
}

export function check(s, ctx = {}) {
  const opt = s.metadata?.lint?.pose_outlasts_line;
  if (!opt) return [];
  const allow = new Set(opt?.allow || []);
  const f = find(s, ctx).filter((x) => !allow.has(x.where.split('.')[0]));
  return f.length ? [`pose outlasts line: a play_pose held for (or past) the voiced line beside it stays on after the player skips that line (give it ends_with_line: true, or cut its seconds to the motion): ${f.map((x) => `${x.where} ${x.secs.toFixed(1)} s against a ${x.line.toFixed(1)} s line`).join('; ')}`] : [];
}
