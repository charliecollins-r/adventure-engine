// setting.exit_hints: where the "→ Room" label goes when a way out is hovered, and which way its arrow points.
// Round 23 of Follow the Water (the panel): the lane south's label sat over the hero's legs and pointed right for a
// way down. The arrow follows the edge of the stage the way out lies on; the label keeps off the hero's figure.
// All boxes here are in stage pixels (960 x 540; a hotspot's JSON y times 0.75).
import type { FigureBox } from './subtitleBand';

export interface Box { x: number; y: number; w: number; h: number }
export type ExitArrow = '←' | '→' | '↑' | '↓';

const NAMED: Record<string, ExitArrow> = { left: '←', right: '→', up: '↑', down: '↓', '←': '←', '→': '→', '↑': '↑', '↓': '↓' };

/** The arrow for a way out. An object's own `exit_arrow` ("left", "right", "up", "down") wins. Else the stage edge its
 *  box lies on (within `near` px), the nearest one; a box on two edges as near (a path off the left edge that runs
 *  down to the foot) takes the edge it runs furthest along, as a share of that edge. A box on no edge: a doorway
 *  (taller than wide) in the outer quarter of the picture points to its side; anything else is a way on through the
 *  picture, ↑ when its middle is in the upper two thirds (a trail climbing the middle, a door in the back wall), ↓
 *  below that (a hatch in the floor).
 *  First-room panel of Follow the Water (Dec 27 2026): the creek's path off the left edge read ↓, the trail climbing
 *  the middle read →. */
export function exitArrow(box: Box, stageW = 960, stageH = 540, near = 40, own?: string | null): ExitArrow {
  const named = own ? NAMED[own] : undefined;
  if (named) return named;
  const edges: [number, number, ExitArrow][] = [   // gap to the edge, share of that edge the box runs along, arrow
    [box.x, box.h / stageH, '←'], [stageW - (box.x + box.w), box.h / stageH, '→'],
    [stageH - (box.y + box.h), box.w / stageW, '↓'], [box.y, box.w / stageW, '↑'],
  ];
  const closest = Math.min(...edges.map(([gap]) => gap));
  // the nearest edge; edges as near as it (within 8 px) go to the one the box runs furthest along
  const on = edges.filter(([gap]) => gap <= near && gap <= closest + 8);
  if (on.length) return on.reduce((a, b) => (b[1] > a[1] ? b : a))[2];
  const cx = box.x + box.w / 2;
  if (box.h >= box.w && (cx < stageW / 4 || cx > stageW * 3 / 4)) return cx < stageW / 2 ? '←' : '→';   // a door in a side wall
  return box.y + box.h / 2 < stageH * (2 / 3) ? '↑' : '↓';
}

/** The label's box (its top-left, width and height in stage px): above the hotspot, under it when that is too near
 *  the top, inside it when it runs from the top to the foot, then beside the hero, whichever side has room, when it would cover him (hero: stage fractions). */
export function exitHintPlace(box: Box, label: { w: number; h: number }, hero: FigureBox | null,
  stageW = 960, stageH = 540): { x: number; y: number } {
  const clampX = (cx: number) => Math.min(stageW - label.w - 4, Math.max(4, cx - label.w / 2));
  const cx = box.x + box.w / 2;
  const above = { x: clampX(cx), y: box.y - 6 - label.h };
  const under = { x: clampX(cx), y: box.y + box.h + 6 };
  // a way out from the top of the picture to its foot (the shower block's bars): neither above nor under is on the
  // stage, so the label sits inside it, at its middle (polish round 3: it hung off the picture's bottom edge)
  const inside = { x: clampX(cx), y: Math.min(stageH - label.h - 2, Math.max(2, box.y + box.h / 2 - label.h / 2)) };
  const first = box.y >= 40 ? above : under.y + label.h <= stageH - 2 ? under : inside;
  if (!hero) return first;
  const h = { x0: hero.x0 * stageW, x1: hero.x1 * stageW, y0: hero.y0 * stageH, y1: hero.y1 * stageH };
  const hits = (p: { x: number; y: number }) => p.x < h.x1 && p.x + label.w > h.x0 && p.y < h.y1 && p.y + label.h > h.y0;
  if (!hits(first)) return first;
  const y = first.y;
  const left = { x: h.x0 - 8 - label.w, y }, right = { x: h.x1 + 8, y };
  const fits = (p: { x: number }) => p.x >= 4 && p.x + label.w <= stageW - 4;
  // the side nearer the hotspot's middle first
  const sides = cx < (h.x0 + h.x1) / 2 ? [left, right] : [right, left];
  for (const p of sides) if (fits(p) && !hits(p)) return p;
  const other = box.y < 40 ? above : under;
  return hits(other) ? first : { ...other, y: Math.min(other.y, stageH - label.h - 2) };
}

/** Does the label (stage px, as exitHintPlace gives it) run into the bottom-right corner where the player writes the
 *  room's name beside the hint button? Halfmoon polish round 7: the keeper's room stair's "↑ The Watch Room" sat right
 *  over "The Keeper's Room". The name hides while the label is there, and is back once the label goes. */
export function exitHintOverName(at: { x: number; y: number }, label: { w: number; h: number },
  stageW = 960, stageH = 540, xFrom = 0.6, yFrom = 0.86): boolean {
  return at.x + label.w > stageW * xFrom && at.y + label.h > stageH * yFrom;
}
