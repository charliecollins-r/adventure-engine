import type { ObjectLine } from '../engine/types';
import { linePath } from '../engine/lines';

/**
 * object.line: a rope, cable or strap drawn by the engine (engine/lines.ts has the geometry). At rest it hangs in one
 * curve; with `load` (the fraction along it where the hero hangs, during a traverse.along) it sinks under him.
 * Drawn crisp (no anti-aliasing), so a strap reads as pixel art next to VGA sprites.
 */
export function ObjectLineEl({ line, scaleX, scaleY, zIndex, load, objectId, filter }: {
  line: ObjectLine; scaleX: number; scaleY: number; zIndex: number;
  load?: number; objectId?: string; filter?: string;
}) {
  const d = linePath(line, scaleX, scaleY, load);
  const w = (line.width ?? 3) * scaleX;
  const [r, g, b] = line.color ?? [134, 62, 42];
  const outline = line.outline === undefined ? [22, 14, 10] : line.outline;
  const twist = line.twist;
  const band = (line.twist_length ?? 6) * scaleX;
  return (
    <svg data-line={objectId} data-line-loaded={load !== undefined ? 'true' : undefined}
      style={{ position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', overflow: 'visible', pointerEvents: 'none', zIndex,
        filter: filter && filter !== 'none' ? filter : undefined }}>
      {outline && <path d={d} fill="none" stroke={`rgb(${outline[0]},${outline[1]},${outline[2]})`} strokeWidth={w + 2}
        strokeLinecap="round" shapeRendering="crispEdges" />}
      <path d={d} fill="none" stroke={`rgb(${r},${g},${b})`} strokeWidth={w} strokeLinecap="round" shapeRendering="crispEdges" />
      {twist && <path d={d} fill="none" stroke={`rgb(${twist[0]},${twist[1]},${twist[2]})`} strokeWidth={w}
        strokeDasharray={`${band} ${band}`} shapeRendering="crispEdges" />}
    </svg>
  );
}
