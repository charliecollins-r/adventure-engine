/**
 * object.enter and object.leave (ADVENTURE_SCHEMA → Coming and going): a sprite object that comes in to its spot as
 * the player enters its room, or goes off when the player reaches for it. Presentation only: the runs are drawn by
 * the player like a move_object run, and nothing here is game state. Pure helpers, so every number read from an
 * adventure (which may be a stranger's Workshop package) is checked in one place.
 */
import type { ObjectEnter, ObjectLeave } from './types';

/** How far off the 960x720 canvas a run's point may lie (it comes in or runs off past the frame's edge); farther
 *  points are pulled in to this. */
export const RUN_MARGIN_X = 480;
export const RUN_MARGIN_Y = 360;
/** At most this many points in a run, and at most this many seconds. */
export const RUN_MAX_POINTS = 32;
export const RUN_MAX_SECONDS = 30;
/** The verbs a leave may answer, and its default. */
export const LEAVE_VERBS = ['look', 'hand', 'talk', 'move', 'use_item'] as const;
export const LEAVE_DEFAULT_VERBS = ['hand'];

const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);
const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));

/** A run's points as numbers on (or a little off) the canvas: points that aren't two finite numbers are dropped,
 *  the rest pulled inside the margin, at most RUN_MAX_POINTS of them. */
export function runPoints(raw: unknown): { x: number; y: number }[] {
  if (!Array.isArray(raw)) return [];
  const out: { x: number; y: number }[] = [];
  for (const p of raw) {
    if (out.length >= RUN_MAX_POINTS) break;
    if (!Array.isArray(p) || p.length < 2 || !finite(p[0]) || !finite(p[1])) continue;
    out.push({ x: clamp(p[0], -RUN_MARGIN_X, 960 + RUN_MARGIN_X), y: clamp(p[1], -RUN_MARGIN_Y, 720 + RUN_MARGIN_Y) });
  }
  return out;
}

/** The length of a path of points. */
export function runLength(path: { x: number; y: number }[]): number {
  let total = 0;
  for (let i = 1; i < path.length; i++) total += Math.hypot(path[i].x - path[i - 1].x, path[i].y - path[i - 1].y);
  return total;
}

/** How long a run takes: `seconds` when it is a finite number, else its length at `speed` (else `walkSpeed`, else
 *  150 units a second); never negative, never over RUN_MAX_SECONDS. */
export function runSeconds(spec: { seconds?: unknown; speed?: unknown }, path: { x: number; y: number }[], walkSpeed?: unknown): number {
  let secs: number;
  if (finite(spec.seconds)) secs = spec.seconds;
  else {
    const speed = finite(spec.speed) && spec.speed > 0 ? spec.speed : finite(walkSpeed) && walkSpeed > 0 ? walkSpeed : 150;
    secs = runLength(path) / speed;
  }
  return clamp(finite(secs) ? secs : 0, 0, RUN_MAX_SECONDS);
}

/** The facing a run gives the sprite: true = mirrored ("left"), false = as drawn ("right"), undefined = its own. */
export function runFlip(facing: unknown): boolean | undefined {
  return facing === 'left' ? true : facing === 'right' ? false : undefined;
}

/** Seconds a leave fades over at its end: a finite number from 0 to the run's length. */
export function runFade(fade: unknown, seconds: number): number {
  return finite(fade) ? clamp(fade, 0, seconds) : 0;
}

/** The verbs that send an object off: its `leave.verbs` that are known verbs ("take" counts as "hand"), else Hand. */
export function leaveVerbs(leave: Pick<ObjectLeave, 'verbs'>): Set<string> {
  const known = new Set<string>(LEAVE_VERBS);
  const vs = Array.isArray(leave.verbs) ? leave.verbs.filter((v): v is string => typeof v === 'string' && known.has(v)) : [];
  return new Set(vs.length ? vs : LEAVE_DEFAULT_VERBS);
}

/** At most this many objects go off with one (`leave.with`). */
export const LEAVE_MAX_WITH = 8;

/** The objects that go off with this one: `leave.with`'s string ids, without itself or repeats, at most
 *  LEAVE_MAX_WITH of them. */
export function leaveWith(leave: Pick<ObjectLeave, 'with'> | undefined, selfId: string): string[] {
  if (!leave || typeof leave !== 'object' || !Array.isArray(leave.with)) return [];
  const out: string[] = [];
  for (const id of leave.with) {
    if (out.length >= LEAVE_MAX_WITH) break;
    if (typeof id === 'string' && id && id !== selfId && !out.includes(id)) out.push(id);
  }
  return out;
}

/** Does this answered verb send the object off? */
export function sendsOff(leave: ObjectLeave | undefined, verb: string): boolean {
  if (!leave || typeof leave !== 'object') return false;
  return leaveVerbs(leave).has(verb === 'take' ? 'hand' : verb === 'use' ? 'use_item' : verb);
}

/** An enter's points before the object's spot (its spot appended), or null when it has no usable point. */
export function enterPath(enter: ObjectEnter | undefined, spot: { x: number; y: number }): { x: number; y: number }[] | null {
  if (!enter || typeof enter !== 'object') return null;
  const pts = runPoints(enter.path);
  return pts.length ? [...pts, { x: spot.x, y: spot.y }] : null;
}

/** A leave's points from the object's spot, or null when it has no usable point. */
export function leavePath(leave: ObjectLeave | undefined, spot: { x: number; y: number }): { x: number; y: number }[] | null {
  if (!leave || typeof leave !== 'object') return null;
  const pts = runPoints(leave.path);
  return pts.length ? [{ x: spot.x, y: spot.y }, ...pts] : null;
}

/** The sprite a run draws: `raw` when it is a usable sprite block (a file and finite, positive frame sizes), else the
 *  object's own. */
export function runSprite<S extends { file?: unknown; frame_width?: unknown; frame_height?: unknown }>(raw: unknown, own: S | undefined): S | undefined {
  if (raw && typeof raw === 'object') {
    const s = raw as { file?: unknown; frame_width?: unknown; frame_height?: unknown };
    if (typeof s.file === 'string' && s.file && finite(s.frame_width) && s.frame_width > 0 && finite(s.frame_height) && s.frame_height > 0)
      return raw as S;
  }
  return own;
}
