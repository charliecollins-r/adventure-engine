/**
 * Pure timing for the intro cinematic (setting.intro_scenes): how long a line lasts, where the camera
 * is, and where each sprite is at a given moment. No DOM, so it is unit-tested.
 */
import type { IntroCamera, IntroLine, IntroScene, IntroSprite } from './types';

/** The intro mixer's default gains (tools/advkit/audio.py INTRO_GAIN mirrors them): one-shots, loops, music. */
export const SOUND_VOLUME = 0.9;
export const LOOP_VOLUME = 0.7;
export const MUSIC_VOLUME = 0.5;

/** The gain a scene's `loop` plays at: its `loop_volume` (clamped to 0..1), else LOOP_VOLUME. */
export function sceneLoopVolume(scene: Pick<IntroScene, 'loop_volume'>): number {
  const v = scene.loop_volume;
  return typeof v === 'number' && Number.isFinite(v) ? Math.max(0, Math.min(1, v)) : LOOP_VOLUME;
}

/**
 * Where skipping the opening cinematic lands: in a playable prologue (setting.prologue) when there is one, as if the
 * cinematic had ended (the prologue has its own skip), else at the game's start.
 */
export function introSkipLands(hasPrologue: boolean): 'prologue' | 'start' {
  return hasPrologue ? 'prologue' : 'start';
}

/** Seconds a line stays up: its voice clip's length, or 0.06 s per character (3 s minimum). */
export function lineSeconds(line: IntroLine, voiceSeconds?: number | null): number {
  if (voiceSeconds && Number.isFinite(voiceSeconds) && voiceSeconds > 0) return voiceSeconds + 0.3;
  return Math.max(3, line.text.length * 0.06);
}

/** Smooth start and finish (0..1 → 0..1). */
export function ease(t: number): number {
  const c = Math.min(1, Math.max(0, t));
  return c * c * (3 - 2 * c);
}

/** A dissolve's outgoing frame: its opacity `t` seconds into a `seconds`-long cross-fade (1 → 0, eased). */
export function dissolveAlpha(t: number, seconds: number): number {
  return 1 - ease(t / Math.max(0.001, seconds));
}

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export interface CameraState { zoom: number; x: number; y: number }

export function cameraAt(camera: IntroCamera | undefined, t: number): CameraState {
  const from = { zoom: camera?.from?.zoom ?? 1, x: camera?.from?.x ?? 0, y: camera?.from?.y ?? 0 };
  if (!camera?.to) return from;
  const to = { zoom: camera.to.zoom ?? from.zoom, x: camera.to.x ?? from.x, y: camera.to.y ?? from.y };
  const k = ease(Math.max(0, t - (camera.delay ?? 0)) / Math.max(0.001, camera.seconds ?? 10));
  return { zoom: lerp(from.zoom, to.zoom, k), x: lerp(from.x, to.x, k), y: lerp(from.y, to.y, k) };
}

/**
 * The camera as drawn: never past the picture's edges. A scene's painting covers the 960x720 frame at zoom 1, so a
 * zoom under 1 or a pan wider than the zoom leaves room for would show the canvas behind it (a black band). `shake`
 * (960x720 units, the most a shake effect moves the picture this frame) is covered too: the zoom grows just enough
 * to hide it, and the pan keeps that much clear of each edge.
 */
export function coverCamera(cam: CameraState, shake = 0): CameraState {
  const sh = Math.max(0, shake);
  const zoom = Math.max(1, cam.zoom, 1 + sh / 360);   // the shake (unscaled) fits inside the overscan on both axes
  const limX = Math.max(0, 480 * (1 - 1 / zoom) - sh / zoom);
  const limY = Math.max(0, 360 * (1 - 1 / zoom) - sh / zoom);
  return { zoom, x: Math.max(-limX, Math.min(limX, cam.x)), y: Math.max(-limY, Math.min(limY, cam.y)) };
}

export interface SpriteState {
  visible: boolean;
  /** Feet, 960x720 coordinates. */
  x: number;
  y: number;
  scale: number;
  /** The figure's size (`size`, `move.size`): which of its `sizes` draws it. */
  size: number;
  /** Degrees. */
  rotation: number;
  opacity: number;
  /** Column of the sheet to draw. */
  column: number;
}

export function spriteAt(s: IntroSprite, t: number): SpriteState {
  const delay = s.delay ?? 0;
  const fade = s.fade ?? 0.4;
  const local = t - delay;
  const until = s.until ?? Infinity;
  let opacity = s.opacity ?? 1;
  const visible = local >= 0 && t < until;
  if (fade > 0) {
    opacity *= Math.min(1, Math.max(0, local / fade));
    if (Number.isFinite(until)) opacity *= Math.min(1, Math.max(0, (until - t) / fade));
  }
  let [x, y] = s.at;
  let scale = s.scale;
  let size = s.size ?? 1;
  if (s.move) {
    const k = ease((local - (s.move.delay ?? 0)) / Math.max(0.001, s.move.seconds));
    x = lerp(s.at[0], s.move.to[0], k);
    y = lerp(s.at[1], s.move.to[1], k);
    if (s.move.scale != null) scale = lerp(s.scale, s.move.scale, k);
    // a size grows evenly by ratio, so every drawn size between gets its share of the glide
    if (s.move.size != null && s.move.size > 0 && size > 0) size = Math.exp(lerp(Math.log(size), Math.log(s.move.size), k));
  }
  if (s.bob) y += Math.sin((local / Math.max(0.001, s.bob.period)) * Math.PI * 2) * s.bob.amount;
  const rotation = (s.rotate ?? 0) + (s.spin ?? 0) * Math.max(0, local);
  const order = s.frames?.length ? s.frames : Array.from({ length: Math.max(1, s.columns) }, (_, i) => i);
  let step = s.frame_rate > 0 ? Math.floor(Math.max(0, local) * s.frame_rate) : 0;
  step = s.loop === false ? Math.min(step, order.length - 1) : step % order.length;
  return { visible: visible && opacity > 0, x, y, scale, size, rotation, opacity, column: order[step] };
}

/** Deterministic pseudo-random in [0, 1) for particle n of effect k. */
export function hash01(k: number, n: number, salt = 0): number {
  const v = Math.sin(k * 127.1 + n * 311.7 + salt * 74.7) * 43758.5453;
  return v - Math.floor(v);
}

/** When the scene's moments happened, in seconds since the scene started (null: not yet). */
export interface CueTimes {
  /** lines[i]: when line i (0-based) appeared. */
  lines: (number | undefined)[];
  /** When the last line finished. */
  end: number | null;
}

/** Seconds since scene start at which a cue ("start", "line:N" 1-based, "end") happened, or null if it hasn't yet. */
export function cueSeconds(cue: string | undefined, times: CueTimes): number | null {
  if (!cue || cue === 'start') return 0;
  if (cue === 'end') return times.end;
  const m = /^line:(\d+)$/.exec(cue);
  if (m) return times.lines[Number(m[1]) - 1] ?? null;
  return 0; // unknown cue: treat as start (the validator reports it)
}
