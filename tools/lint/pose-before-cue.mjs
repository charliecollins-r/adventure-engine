// A pose that ends before the beat it stages (Follow the Water round 22, REAL film 088): she raised the signal mirror
// for 2.6 s, and the flash it was raised for came in a later `sequence` beat that waited for her 7.4 s line
// (`after_voice`): the light hit the launch after she had lowered the mirror. The picture said the deed was over before
// the world answered it.
//
// Read: every effect list with a play_pose and a sequence started with it (beside it, or in one of its steps'
// `effects`, counted from that step). The sequence's beats are timed as the engine runs them: `wait` after the beat
// before, `after_voice` once the previous beat's voiced line has ended (its clip's length by ffprobe; no clip, no
// check), `at_voice` that far into the clip (at the latest its end). The first beat that plays a `visual_cue` (a flash,
// a shake: the deed landing; a beat that only shows an object is the world answering afterwards, the Marguerite's
// grouper after the bell) before any beat stages a pose, walk or room change of its own (at any depth), and that falls at or after the pose's
// end, is reported: hold the pose through the beat (its seconds from a mark in the take, or `ends_with_line`) or fire
// the beat at a mark inside the line (`at_voice`). On for every adventure; `metadata.lint.pose_before_cue: {allow:
// [object ids]}` accepts one, `false` switches it off.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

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

const SHOWS = new Set(['visual_cue']);
const STAGES = new Set(['play_pose', 'traverse', 'set_view']);
const stepSecs = (st) => Number(st?.seconds) || 0;
const deep = (effs, test) => (effs || []).some((e) => e && typeof e === 'object' && (test(e)
  || ['then', 'else', 'effects', 'chain'].some((k) => Array.isArray(e[k]) && deep(e[k], test))));
const poseSeconds = (p) => (p.steps?.length ? p.steps.reduce((n, st) => n + stepSecs(st), 0) : Number(p.seconds) || 0);

/** When (seconds after the sequence starts) its first showing beat fires, or null: that beat and its time.
 *  `clip(voice)` gives a voiced line's length; a beat timed to a line with no known length ends the reading. */
export function firstShow(seq, clip) {
  let t = 0, prevStart = 0, prevLine = null;
  for (const [i, b] of (seq.beats || []).entries()) {
    const effs = b?.effects || [];
    if (i > 0 && deep(effs, (e) => STAGES.has(e.type))) return null;
    if (typeof b?.at_voice === 'number') {
      if (prevLine == null) return null;
      t = prevStart + Math.min(b.at_voice, prevLine);
    } else if (b?.after_voice) {
      if (prevLine == null) return null;
      t = prevStart + prevLine + (Number(b.wait) || 0);
    } else t += Number(b?.wait) || 0;
    if (i > 0 && effs.some((e) => e && SHOWS.has(e.type))) return { beat: i, at: t };
    const said = effs.filter((e) => e?.type === 'message' && typeof e.voice === 'string').map((m) => clip(m.voice));
    prevStart = t;
    prevLine = said.length && said.every((x) => typeof x === 'number') ? Math.max(...said) : (said.length ? null : 0);
  }
  return null;
}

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

export function find(s, ctx = {}, clip) {
  if (!clip) {
    if (!ctx.file) return [];
    const dir = path.dirname(ctx.file);
    clip = (v) => clipSeconds(dir, v);
  }
  const out = [];
  for (const { effs, where } of lists(s)) {
    for (const p of effs.filter((e) => e?.type === 'play_pose')) {
      const secs = poseSeconds(p);
      // a sequence beside the pose starts with it; one in a step's effects starts as that step shows
      const seqs = effs.filter((e) => e?.type === 'sequence').map((q) => ({ q, from: 0 }));
      let from = 0;
      for (const st of p.steps || []) {
        for (const e of st?.effects || []) if (e?.type === 'sequence') seqs.push({ q: e, from });
        from += stepSecs(st);
      }
      for (const { q, from: start } of seqs) {
        const f = firstShow(q, clip);
        if (f && start + f.at >= secs - 1e-6 && !out.some((x) => x.where === where))
          out.push({ where, secs, at: +(start + f.at).toFixed(2), beat: f.beat });
      }
    }
  }
  return out;
}

export function check(s, ctx = {}) {
  const opt = s.metadata?.lint?.pose_before_cue;
  if (opt === false) return [];
  const allow = new Set(opt?.allow || []);
  const f = find(s, ctx).filter((x) => !allow.has(x.where.split('.')[0]));
  return f.length ? [`pose before cue: a play_pose ends before the sequence beat it stages plays its cue (the flash came after she lowered the mirror); hold the pose through the beat, or fire the beat at a mark inside the line (at_voice): ${f.map((x) => `${x.where} pose ${x.secs.toFixed(1)} s, beat ${x.beat} at ${x.at} s`).join('; ')}`] : [];
}
