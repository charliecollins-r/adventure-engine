import { useSyncExternalStore } from 'react';
import type { MouthSpec } from '../engine/types';
import { talkSignal } from '../talkSignal';

export const MOUTH_COLOR = '#2a0f0c';

/** The open part of a mouth (spec.points / width / open in frame pixels) for an openness 0..1, in frame pixels. */
export function mouthShape(spec: MouthSpec, column: number, openness: number) {
  const [x, y] = spec.points[Math.min(column, spec.points.length - 1)] ?? spec.points[0];
  const h = Math.max(1, (spec.open ?? spec.width / 2) * openness);
  const w = spec.width * (0.75 + 0.25 * openness);
  return { x, y, w, h };
}

/**
 * The player's mouth drawn over a DOM sprite (character or object), as a child of the sprite's own box so it
 * follows its flip. `scale` is the sprite's render scale (screen px per frame px). Nothing while he is silent.
 */
export function Mouth({ spec, column, scale }: { spec: MouthSpec; column: number; scale: number }) {
  const open = useSyncExternalStore(talkSignal.subscribe, talkSignal.get);
  if (open === null || open <= 0) return null;
  const m = mouthShape(spec, column, open);
  return (
    <div data-mouth style={{
      position: 'absolute', left: (m.x - m.w / 2) * scale, top: (m.y - m.h * 0.3) * scale, width: m.w * scale, height: m.h * scale,
      borderRadius: '50%', background: spec.color ?? MOUTH_COLOR, pointerEvents: 'none',
    }} />
  );
}
