import { useContext, useLayoutEffect, useRef } from 'react';
import { bendNeeded, bendPoint, bowPlan, bowPoints, directIndex, filletPlan, filletPoints, liftPoint, restClamp, restPastTarget, restX, RISE_MIN, riseShift, roundTurn, slackPoints, tetherPath, trailPoints } from '../engine/tetherPath';
import type { Tether } from '../engine/types';
import { lockSvgBob } from '../bobClock';
import { PixelGrid } from '../pixelArt';
import { pixelTether, rimColor } from '../engine/pixelTether';

/**
 * A safety tether (a character placement's or a sprite object's `tether`): a loose line from a fixed point in the room
 * to a point on the figure (`attach`, fractions of its frame; on the hero, `anchor`: a named point per frame), redrawn
 * as he moves. With `bob`, the figure's end rises and falls with the same period as the figure's own bob, so the line
 * stays clipped on while he floats.
 */
export function TetherLine({ tether, attach, scaleX, scaleY, frameLeft, frameTop, frameW, frameH, mirrored, bob, zIndex, opacity = 1, depth = 1, behind = 0, trail }: {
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
  /** The drawn sprite set's `tether_trail`: points relative to the clip the line runs through last (side-on frames). */
  trail?: [number, number][];
}) {
  const svgRef = useRef<SVGSVGElement>(null);
  // setting.pixel_art: one game pixel in this picture's px (the line is drawn on that grid, never smooth)
  const grid = useContext(PixelGrid);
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
  // a sprite set's trail (a prone swimmer: back over her shoulders, off past her feet), farthest point first, turned
  // toward the line's last fixed point (never past it); the same points at every bob height
  const trailAt = (y: number) => trailPoints(trail, [x2, y], behind, scaleX, scaleY, lastFixed);
  const tr0 = trailAt(y2);
  // with a trail, a line whose last fixed point lies behind the figure runs straight on to the trail (laid down to
  // the floor under the trail and up again, it doubled back on itself in a hairpin); from in front of him it
  // passes under him to below the trail
  const fromBehind = tr0.length > 0 && Math.sign(lastFixed - x2) === behind;
  // running straight on, a line laid down a wall to the floor that must climb back up to her turns through a U
  // (decided once, at rest, so the bob's two paths keep the same points)
  const lastPt: [number, number] | null = via.length ? via[via.length - 1] : null;
  const prevPt: [number, number] = via.length > 1 ? via[via.length - 2] : [x1, y1];
  const bend = fromBehind && lastPt !== null && bendNeeded(prevPt, lastPt, tr0[0]);
  // a resting line whose fixed point (`from` or a `via`) is right beside her goes to her in one short sag from it,
  // never down to the floor and back up beside itself (engine/tetherPath.ts directIndex)
  const direct = tether.rest ? directIndex([[x1, y1], ...via], [x2, y2], scaleX, scaleY, Math.max(feetY, y2, floorY)) : -1;
  // the rest's corner and its lift point; a long steep rise up to her leans into the floor run (its corner moved toward
  // the line's source by `shift`, a point partway up straight above it: engine/tetherPath.ts riseShift)
  const besideRise = (cornerX: number, trailN: number) => behind === 0 && trailN === 0 && Math.abs(cornerX - x2) <= 0.75 * frameW;
  const restParts = (y: number, shift: number) => {
    const tr = trailAt(y);
    // with a trail the line comes down under its farthest point; without, behind or beside the clip (on a front or
    // back frame never under the figure: clear of its frame's half width, so the rise up to the clip shows)
    const rx = tr.length ? tr[0][0] : restX(x2, behind, tether.rest_behind, scaleX, tether.rest_side, toward, frameW / 2 + 4 * scaleX);
    const corner: [number, number] = [restPastTarget(restClamp(rx, lastFixed, x2), lastFixed, (tr[0] ?? [x2])[0]) + shift,
      Math.max(feetY, y, floorY)];
    const top = tr[0] ?? [x2, y];
    // a line that turns back on itself on the floor rounds the turn (a U, never a V: at least 25 units across)
    const turn = roundTurn(via.length ? via[via.length - 1] : [x1, y1], corner, top, 25 * scaleX);
    // front or back on, come down close beside him: the line rises straight up beside him to his shoulder and tucks in
    // behind it there, so it reads as running up his back to the clip (drawn behind him, a slant from the floor to the
    // clip went in behind his hip and read as ending there)
    if (besideRise(corner[0], tr.length)) {
      const shoulder: [number, number] = [corner[0], y + 0.28 * frameH];
      return { turn, lift: turn.length === 1 ? liftPoint(corner, shoulder, 22 * scaleX) : null, lean: shoulder };
    }
    // an L (along the floor, then up) leaves the corner along the rise, never sagging under the floor line first
    // (polish round 11: the lean point stood straight above the corner, so a short rise still left the floor in a
    // ruled vertical with a square corner; it now sits half the shift back toward the figure, and the line leaves
    // the floor toward it at a slant)
    const leanX = corner[0] + 0.5 * (top[0] - corner[0]);
    const lift = turn.length === 1 ? liftPoint(corner, shift ? [leanX, top[1]] : top, 22 * scaleX) : null;
    const lean: [number, number] | null = shift && lift ? [leanX, top[1] + 0.4 * (lift[1] - top[1])] : null;
    return { turn, lift, lean };
  };
  // decided at rest, so the bob's two paths keep the same points
  const shift = tether.rest && !fromBehind && direct < 0 ? (() => {
    const r = restParts(y2, 0);
    if (r.lean) return 0;   // rising beside him (besideRise): the corner stays where it is
    return r.lift ? riseShift(r.lift, tr0[0] ?? [x2, y2], tether.slack, toward, RISE_MIN * scaleY) : 0;
  })() : 0;
  const raw = (y: number): [number, number][] => {
    if (direct >= 0) return via.slice(0, direct);
    const pts: [number, number][] = [...via];
    const tr = trailAt(y);
    if (tether.rest && !fromBehind) {
      const r = restParts(y, shift);
      pts.push(...r.turn);
      if (r.lift) pts.push(r.lift);
      if (r.lean) pts.push(r.lean);
    } else if (bend && lastPt) {
      pts.push(bendPoint(lastPt, tr0[0], 40 * scaleX));
    }
    pts.push(...tr);
    return slackPoints(pts, tether.slack, 160 * scaleX);
  };
  // polish round 12: a long steep rise up to a prone swimmer (a trail drawn) bows out the way the floor run was
  // going, and every corner sharper than 60 degrees is rounded (engine/tetherPath.ts bowPoints, filletPoints): no
  // plumb rod off the boards, no square bracket at the helmet. Planned at rest, so the bob keeps its points.
  const rest0 = raw(y2);
  const bows = tr0.length ? bowPlan([x1, y1], rest0, 50 * scaleY) : [];
  const bowed0 = bowPoints(rest0, bows);
  const fillets = filletPlan([x1, y1], bowed0, [x2, y2]);
  const d = (y: number) => {
    const pts = filletPoints([x1, y1], bowPoints(raw(y), bows), [x2, y], fillets, 16 * scaleX);
    return tetherPath([x1, y1], sag, pts, [x2, y]);
  };
  const [r, g, b] = tether.color ?? [225, 205, 150];
  const k = 0.4 + 0.6 * depth;   // follows his size most of the way, never down to a hairline
  const w = (tether.width ?? 2) * scaleX * k;
  if (grid) {
    // pixel art: whole game pixels, a dark one-cell outline, the hose's colour and a lit edge (engine/pixelTether.ts);
    // a bobbing end steps through eight heights on the bob's clock (discrete, so each frame stays on the grid)
    const dark = tether.from_dark ? { at: [x1, y1] as [number, number], r: tether.from_dark * scaleX } : undefined;
    const layers = (y: number) => pixelTether(d(y), grid, w, dark);
    const rest = layers(y2);
    const steps = bob && bob.amount ? Array.from({ length: 9 }, (_, i) => layers(y2 - bob.amount * (1 - Math.cos((2 * Math.PI * i) / 8)) / 2)) : null;
    const [hr, hg, hb] = rimColor([r, g, b]);
    const [dr, dg, db] = tether.from_dark_color ?? [15, 10, 6];
    const layer = (name: 'outline' | 'body' | 'rim' | 'dark', fill: string) => (
      <path d={rest[name]} fill={fill} shapeRendering="crispEdges">
        {steps && <animate attributeName="d" dur={`${bob!.period}s`} repeatCount="indefinite" calcMode="discrete"
          keyTimes={steps.map((_, i) => (i / 8).toFixed(3)).join(';')} values={steps.map((l) => l[name]).join(';')} />}
      </path>
    );
    return (
      <svg ref={svgRef} data-tether data-pixel-tether style={{ position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', overflow: 'visible', pointerEvents: 'none', zIndex, opacity }}>
        {layer('outline', 'rgb(15,10,6)')}
        {layer('body', `rgb(${r},${g},${b})`)}
        {layer('rim', `rgb(${hr},${hg},${hb})`)}
        {dark && layer('dark', `rgb(${dr},${dg},${db})`)}
      </svg>
    );
  }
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
