/**
 * Where the right-click badge (VerbNudge) sits along the top of the picture.
 *
 * It used to sit top-centre whatever was painted there: in Blackmarsh's cell that is the caged ceiling light, the
 * room's key light and its warned death, and the badge swallowed the light's hover name and clicks for the whole
 * first visit (first-impression panel, Dec 27 2026). Now it takes the first of a few spots along the top whose box
 * covers no clickable thing, or the one that covers least. Everything is in picture fractions (0..1 of the width and
 * of the height), as subtitleBand's boxes are.
 */
export interface NudgeBox { x0: number; x1: number; y0: number; y1: number }

/** The spots tried, as the badge's centre across the picture, in order: the middle first, then out from it. They
 *  keep clear of the status chip at the top left and the verb chip and ☰ at the top right. */
/** The badge's box as picture fractions: about 100 x 42 stage units (of 960 x 540) at 12 units from the top, with a
 *  margin for its swell when it calls. */
export const NUDGE_BOX = { w: 110 / 960, h: 46 / 540, top: 8 / 540 };

export const NUDGE_SPOTS = [0.5, 0.38, 0.62, 0.3, 0.7];

function overlap(a: NudgeBox, b: NudgeBox): number {
  return Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
}

/** The badge's box (w, h, top as picture fractions) at each spot, and the first that covers nothing; else the one that
 *  covers least. `clear` says whether it covers nothing (then it may take clicks; otherwise it lets them through). */
export function nudgeSpot(things: NudgeBox[], w: number, h: number, top: number): { x: number; clear: boolean } {
  let best = { x: NUDGE_SPOTS[0], cover: Infinity };
  for (const x of NUDGE_SPOTS) {
    const box = { x0: x - w / 2, x1: x + w / 2, y0: top, y1: top + h };
    const cover = things.reduce((s, t) => s + overlap(box, t), 0);
    if (cover === 0) return { x, clear: true };
    if (cover < best.cover) best = { x, cover };
  }
  return { x: best.x, clear: false };
}

/** The clickable things of a view as picture-fraction boxes (960x720 units): an object with interactions, its sprite's
 *  click box as GameView takes it (bottom centre, `hit_min`), or its hotspot box; pass-through sprites and placeholders
 *  take no clicks. */
export function clickableBoxes(objects: Array<{
  interactions?: unknown[];
  position: { x: number; y: number };
  size: { width: number; height: number };
  sprite?: { pass_through?: boolean; frame_width: number; frame_height: number; scale: number; hit_min?: number } | null;
}>): NudgeBox[] {
  const out: NudgeBox[] = [];
  for (const o of objects) {
    if (!o.interactions?.length) continue;
    if (o.sprite) {
      if (o.sprite.pass_through) continue;
      const w = o.sprite.frame_width * o.sprite.scale, h = (o.sprite.frame_height * o.sprite.scale) / 0.75;
      const pw = Math.max(w, o.sprite.hit_min ?? 0), ph = Math.max(h, o.sprite.hit_min ?? 0);
      out.push({ x0: (o.position.x - pw / 2) / 960, x1: (o.position.x + pw / 2) / 960, y0: (o.position.y - h / 2 - ph / 2) / 720, y1: (o.position.y - h / 2 + ph / 2) / 720 });
      continue;
    }
    if (o.size.width < 4 || o.size.height < 4) continue;
    out.push({ x0: o.position.x / 960, x1: (o.position.x + o.size.width) / 960, y0: o.position.y / 720, y1: (o.position.y + o.size.height) / 720 });
  }
  return out;
}
