// A pose much shorter than the line that tells its deed (Halfmoon round 21, the Director): he lifted his hands for 2.4 s
// and then stood idle through 5 s of "Down the tube, a feel for it, and up she comes, slow. The winding crank." The
// words told the fishing; the picture had stopped. The mirror of pose-outlasts-line: hold the pose for the line
// (`ends_with_line: true`, its seconds the clip's length) with the deed on its last step, or cut the line to the motion.
//
// Read: every effect list holding a play_pose whose steps' effects or `then` do a deed (add_item, show_object,
// hide_object, set_state) and a voiced line beside it, or a voiced line in its `then` beside a deed there (the result
// given as the pose ends: a pickup's comment after the grab, with the item given on a step, is its own beat); the pose
// runs under SHORT of the line's clip and the line is at least LONG seconds: he stands idle for the rest. Clip lengths
// by ffprobe (skipped without it). Opt-in (`metadata.lint.pose_short_of_line: true`, or `{allow: [object ids]}`).
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const SHORT = 0.5, LONG = 4;
const DEEDS = new Set(['add_item', 'show_object', 'hide_object', 'set_state']);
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
const hasDeed = (effs) => Array.isArray(effs) && effs.some((e) => e && DEEDS.has(e.type));
const poseDeed = (p) => hasDeed(p.then) || hasDeed(p.effects) || (p.steps || []).some((st) => hasDeed(st?.effects));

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
  return out;
}

export function find(s, ctx = {}) {
  if (!ctx.file) return [];
  const dir = path.dirname(ctx.file);
  const out = [];
  for (const { effs, where } of lists(s)) {
    for (const p of effs.filter((e) => e?.type === 'play_pose' && e.ends_with_line !== true && poseDeed(e))) {
      // the line said while it plays (beside it), or said as it ends together with the deed's result (the crank
      // given in its `then`): a pickup's comment after the grab is its own beat, not the deed told
      const voiced = (l) => (l || []).filter((e) => e?.type === 'message' && typeof e.voice === 'string');
      const said = [...voiced(effs), ...(hasDeed(p.then) ? voiced(p.then) : [])];
      const line = Math.max(0, ...said.map((m) => clipSeconds(dir, m.voice) ?? 0));
      const secs = poseSeconds(p);
      if (line >= LONG && secs < SHORT * line && !out.some((x) => x.where === where)) out.push({ where, secs, line });
    }
  }
  return out;
}

export function check(s, ctx = {}) {
  const opt = s.metadata?.lint?.pose_short_of_line;
  if (!opt) return [];
  const allow = new Set(opt?.allow || []);
  const f = find(s, ctx).filter((x) => !allow.has(x.where.split('.')[0]));
  return f.length ? [`pose short of line: a play_pose that does a deed ends long before the voiced line that tells it, so he stands idle under the words (hold it for the line with ends_with_line: true and the deed on its last step, or cut the line): ${f.map((x) => `${x.where} ${x.secs.toFixed(1)} s against a ${x.line.toFixed(1)} s line`).join('; ')}`] : [];
}
