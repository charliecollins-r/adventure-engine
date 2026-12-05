// Walk slide: the planted foot should hold still. For each walk set of the hero (the set named "walk", "walk_*", or a
// set another set names in `walk`), the footfall the game moves him per step, walk_speed × (columns/2) / frame_rate,
// is compared with the stride the art draws; more than SLIDE_MAX apart and the planted foot visibly skates (too
// little: backwards, moonwalking; too much: it skids forwards). The drawn stride, in game units, comes from
//   1. the set's `walk_stride` (game units per footstep: advkit.walk.footfall(walk.measure(frames), plants, scale)), or
//   2. a sidecar the art scripts write next to the sheets: sprites/hero.json `{"sets": {"walk": {"file", "stride_px"}}}`
//      or the stand-in's sprites/standin/hero.json (advkit.sprites.standin_hero: `stride_px`), × the set's scale;
// with neither, only the columns are checked. Steps play every columns/2 frames, so an odd number of columns puts
// half the steps on an in-between frame (Tilly's five-column walk: 24 of 42 steps off a plant): that warns always.
// Pace wins over planted feet (the agent guide, "Walking: the standard method"): when the frame rate that fits would
// run the legs faster than advkit.walk's 3.35 steps a second, the warning asks for longer strides instead.
import { readFileSync, existsSync } from 'fs';
import { dirname, join } from 'path';

export const SLIDE_MAX = 0.25;
export const MAX_STEPS_PER_SECOND = 3.35;   // advkit.walk.MAX_STEPS_PER_SECOND

const readJson = (p) => { try { return existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : null; } catch { return null; } };

/** The drawn stride in game units for a set, and where it came from (or null). */
export function drawnStride(set, c, dir) {
  const scale = set.scale ?? c.scale ?? 1;
  if (typeof set.walk_stride === 'number' && set.walk_stride > 0) return { units: set.walk_stride, from: 'walk_stride' };
  if (!dir) return null;
  const hero = readJson(join(dir, 'sprites', 'hero.json'));
  for (const v of Object.values(hero?.sets || {})) if (v && v.file === set.file && v.stride_px > 0) return { units: v.stride_px * scale, from: `sprites/hero.json stride_px ${v.stride_px} × scale ${scale}` };
  const st = readJson(join(dir, 'sprites', 'standin', 'hero.json'));
  if (st && st.stride_px > 0 && typeof set.file === 'string' && set.file.startsWith('sprites/standin/') && Object.values(st.files || {}).some((f) => set.file.endsWith(`/${f}`)) && /walk/.test(set.file)) return { units: st.stride_px * scale, from: `sprites/standin/hero.json stride_px ${st.stride_px} × scale ${scale}` };
  return null;
}

export function walkSets(c) {
  const sets = c?.sprite_sets || {};
  const named = new Set(Object.values(sets).map((s) => s?.walk).filter(Boolean));
  return Object.entries(sets).filter(([k]) => k === 'walk' || k.startsWith('walk_') || named.has(k));
}

const r1 = (x) => Math.round(x * 10) / 10;

export function check(s, ctx = {}) {
  const c = s.character;
  if (!c) return [];
  const dir = ctx.file ? dirname(ctx.file) : null;
  const out = [];
  for (const [k, set] of walkSets(c)) {
    const cols = set.columns || 0;
    if (cols > 1 && cols % 2) out.push(`walk slide: character.sprite_sets.${k} has ${cols} columns; footsteps play every columns/2 frames, so an odd count puts half the steps on an in-between frame. Draw or cut an even cycle (six: strides on 0 and 3)`);
    const sideways = !set.directions || set.directions.some((d) => d === 'left' || d === 'right');
    const speed = set.walk_speed ?? c.walk_speed;
    if (!sideways || !(set.frame_rate > 0) || !(speed > 0) || cols < 2 || cols % 2) continue;
    const drawn = drawnStride(set, c, dir);
    if (!drawn) continue;
    const half = cols / 2;
    const footfall = (speed * half) / set.frame_rate;
    const off = (footfall - drawn.units) / drawn.units;
    if (Math.abs(off) <= SLIDE_MAX) continue;
    const fit = r1((speed * half) / drawn.units);
    const cap = r1(MAX_STEPS_PER_SECOND * half);
    const how = off < 0 ? 'the planted foot skates backwards (legs faster than the ground)' : 'the planted foot skids forwards (legs slower than the ground)';
    const fix = fit <= cap
      ? `frame_rate ${fit} keeps it planted at walk_speed ${speed}`
      : `the frame rate that fits (${fit}) runs the legs past ${MAX_STEPS_PER_SECOND} steps a second; pace wins, so ask for longer strides (or set frame_rate ${cap} and accept the slide)`;
    out.push(`walk slide: character.sprite_sets.${k} moves ${r1(footfall)} units a step (walk_speed ${speed} × ${half} / frame_rate ${set.frame_rate}) against a drawn stride of ${r1(drawn.units)} (${drawn.from}): ${Math.round(Math.abs(off) * 100)}% off, ${how}; ${fix}`);
  }
  return out;
}
