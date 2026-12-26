import { useLayoutEffect, useRef } from 'react';
import { restClamp, restX, tetherPath } from '../engine/tetherPath';
import type { Tether } from '../engine/types';
import { lockSvgBob } from '../bobClock';

/**
 * A safety tether (a character placement's or a sprite object's `tether`): a loose line from a fixed point in the room
 * to a point on the figure (`attach`, fractions of its frame; on the hero, `anchor`: a named point per frame), redrawn
 * as he moves. With `bob`, the figure's end rises and falls with the same period as the figure's own bob, so the line
 * stays clipped on while he floats.
 */
export function TetherLine({ tether, attach, scaleX, scaleY, frameLeft, frameTop, frameW, frameH, mirrored, bob, zIndex, opacity = 1, depth = 1, behind = 0 }: {
  tether: Tether;
  /** Where it clips on this frame (fractions; engine/wearables.ts tetherAttach: `tether.anchor`'s point), else `attach`. */
  attach?: [number, number];
  scaleX: number; scaleY: number;
  /** The figure's frame on screen (px). */
  frameLeft: number; frameTop: number; frameW: number; frameH: number;
  mirrored?: boolean;
  /** The figure's float: rise in screen px and period in seconds. */
  bob?: { amount: number; period: number };
  zIndex: number; opacity?: number;
  /** The figure's depth scale (walk_area.depth_scale): the line thins as he drifts away, at 60% of the rate he shrinks. */
  depth?: number;
  /** Which way is behind the figure on screen (-1 left, 1 right, 0 front or back on): where `rest_behind` lays the line. */
  behind?: -1 | 0 | 1;
}) {
  const svgRef = useRef<SVGSVGElement>(null);
  // the end's bob on the same clock as the figure's (bobClock.ts), every render, so it never drifts off him
  useLayoutEffect(() => { if (bob?.amount) lockSvgBob(svgRef.current, bob.period); });
  const [fx, fy] = attach ?? tether.attach ?? [0.5, 0.55];
  const x1 = tether.from[0] * scaleX, y1 = tether.from[1] * scaleY;
  const x2 = frameLeft + (mirrored ? 1 - fx : fx) * frameW, y2 = frameTop + fy * frameH;
  const sag = (tether.sag ?? 30) * scaleY;
  // `via` (fixed points) and `rest` (down to his feet line under the clip, then up to him): the first stretch keeps
  // the sag, the rest bend smoothly through the points (engine/tetherPath.ts), never a corner. getCharacterPlacement
  // has already dropped points whose `when` fails, so only plain points reach here.
  const via = (tether.via ?? []).flatMap((p) => (Array.isArray(p) ? [[p[0] * scaleX, p[1] * scaleY] as [number, number]] : []));
  const feetY = frameTop + frameH;
  // rest_floor: a figure floating high trails the line down to the floor line, not to its feet in mid-water
  // (getCharacterPlacement has already resolved a `{y, when}` to a number, or dropped it)
  const floorY = typeof tether.rest_floor === 'number' ? tether.rest_floor * scaleY : -Infinity;
  // the side the line comes from (its last fixed point): where `rest_side` lays it on a front or back frame
  const lastFixed = via.length ? via[via.length - 1][0] : x1;
  const toward: -1 | 1 = lastFixed < x2 ? -1 : 1;
  const d = (y: number) => {
    const pts: [number, number][] = [...via];
    if (tether.rest) pts.push([restClamp(restX(x2, behind, tether.rest_behind, scaleX, tether.rest_side, toward), lastFixed, x2),
      Math.max(feetY, y, floorY)]);
    return tetherPath([x1, y1], sag, pts, [x2, y]);
  };
  const [r, g, b] = tether.color ?? [225, 205, 150];
  const k = 0.4 + 0.6 * depth;   // follows his size most of the way, never down to a hairline
  const w = (tether.width ?? 2) * scaleX * k;
  const anim = bob && bob.amount ? (
    <animate attributeName="d" dur={`${bob.period}s`} repeatCount="indefinite" calcMode="spline"
      keyTimes="0;0.5;1" keySplines="0.42 0 0.58 1;0.42 0 0.58 1" values={`${d(y2)};${d(y2 - bob.amount)};${d(y2)}`} />
  ) : null;
  return (
    <svg ref={svgRef} data-tether style={{ position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', overflow: 'visible', pointerEvents: 'none', zIndex, opacity }}>
      <path d={d(y2)} fill="none" stroke="rgba(15,10,6,0.85)" strokeWidth={w + 2 * k} strokeLinecap="round">{anim}</path>
      <path d={d(y2)} fill="none" stroke={`rgb(${r},${g},${b})`} strokeWidth={w} strokeLinecap="round" strokeDasharray={tether.dashed ? `${w * 3} ${w * 2}` : undefined}>{anim}</path>
    </svg>
  );
}
