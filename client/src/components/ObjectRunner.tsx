import { useEffect, useState, type ReactNode } from 'react';
import type { ObjectMove } from '../engine/AdventureEngine';

/** The point `fraction` (0..1) of the way along a path, by length (a steady speed over the whole route). */
export function pointAlong(path: { x: number; y: number }[], fraction: number): { x: number; y: number } {
  if (path.length === 0) return { x: 0, y: 0 };
  if (path.length === 1 || fraction <= 0) return { ...path[0] };
  const lens = path.slice(1).map((p, i) => Math.hypot(p.x - path[i].x, p.y - path[i].y));
  const total = lens.reduce((a, b) => a + b, 0);
  if (total <= 0 || fraction >= 1) return { ...path[path.length - 1] };
  let left = total * fraction;
  for (let i = 0; i < lens.length; i++) {
    if (left <= lens[i]) {
      const k = lens[i] ? left / lens[i] : 0, a = path[i], b = path[i + 1];
      return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k };
    }
    left -= lens[i];
  }
  return { ...path[path.length - 1] };
}

/** Where a move_object run is now: its feet, opacity (fading out over its last `fadeOut` seconds) and drawn size
 *  (move_object `size`: from its start to its end evenly by ratio; 1 without one), or null once it is over. */
export function runnerAt(move: ObjectMove, now: number): { x: number; y: number; opacity: number; size: number } | null {
  const t = (now - move.startedAt) / 1000;
  if (t >= move.seconds) return null;
  const f = move.seconds > 0 ? t / move.seconds : 1;
  const p = pointAlong(move.path, f);
  const fadeFrom = move.seconds - move.fadeOut;
  const opacity = move.fadeOut > 0 && t > fadeFrom ? Math.max(0, 1 - (t - fadeFrom) / move.fadeOut) : 1;
  const size = move.size ? move.size[0] * Math.pow(move.size[1] / move.size[0], Math.min(1, Math.max(0, f))) : 1;
  return { ...p, opacity, size };
}

/**
 * A sprite object running along a move_object path. The engine has already put it at the end; this draws it on the
 * way there, frame by frame, with its shadow (`draw` renders the sprite at a point), and draws nothing once the run
 * is over (GameView then shows the object where the engine put it, or not at all when it was hidden at the end).
 */
export function ObjectRunner({ move, draw }: { move: ObjectMove; draw: (x: number, y: number, opacity: number, size: number) => ReactNode }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    let raf = 0;
    const tick = () => {
      setNow(Date.now());
      if (Date.now() < move.startedAt + move.seconds * 1000) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [move]);
  const at = runnerAt(move, now);
  return at ? <>{draw(at.x, at.y, at.opacity, at.size)}</> : null;
}
