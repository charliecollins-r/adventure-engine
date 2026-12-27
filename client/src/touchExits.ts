/**
 * Ways out on a touch screen (a tablet, a phone). With a mouse the cursor lights a way out and names it, and the
 * player picks Move with a right-click; a finger has neither, so on touch only:
 *
 *  1. a plain way out gets a bigger, forgiving tap area (`touchExitBoxes`): one near a stage edge reaches to that edge and
 *     grows along it, every one is at least TOUCH_EXIT_MIN square, and the grown area never takes a tap from another
 *     clickable thing (things and people win: the growth is cut back where it would overlap them);
 *  2. a tap on an open, plain way out (`plainWayOut`) leaves by it under Look and Talk too (`touchExitVerb`): under Look a tap
 *     on Follow the Water's path out of the fig only said "Back toward the Cub." (the owner tapped ten times).
 *
 * Presentation and input only: a tap becomes the same click command a mouse player's Move gives (co-op unchanged).
 * Boxes are in the adventure's 960x720 space. Pure, so the rules are tested without a browser (touchExits.test.ts).
 */

import type { AdventureObject, Effect, Interaction } from './engine/types';

export interface Rect { x: number; y: number; w: number; h: number }

export const TOUCH_EXIT_W = 960;
export const TOUCH_EXIT_H = 720;
/** A way out whose box comes within this of a stage edge reaches to the edge. */
export const TOUCH_EXIT_EDGE = 80;
/** How far a way out on an edge grows along it, each way. */
export const TOUCH_EXIT_ALONG = 60;
/** The smallest tap area a way out gets (each side). */
export const TOUCH_EXIT_MIN = 96;
/** A margin added all round. */
export const TOUCH_EXIT_PAD = 16;

const overlaps = (a: Rect, b: Rect) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** One way out's grown tap area: `exit` grown, then cut back so it overlaps none of `others` (each other clickable
 *  thing's box). The area never shrinks inside the exit's own box, and a thing that already overlaps the exit's own
 *  box is left to the drawing order, as today. */
export function touchExitBox(exit: Rect, others: Rect[]): Rect {
  let x0 = exit.x, y0 = exit.y, x1 = exit.x + exit.w, y1 = exit.y + exit.h;
  const nearL = x0 <= TOUCH_EXIT_EDGE, nearR = x1 >= TOUCH_EXIT_W - TOUCH_EXIT_EDGE;
  const nearT = y0 <= TOUCH_EXIT_EDGE, nearB = y1 >= TOUCH_EXIT_H - TOUCH_EXIT_EDGE;
  if (nearL) x0 = 0;
  if (nearR) x1 = TOUCH_EXIT_W;
  if (nearT) y0 = 0;
  if (nearB) y1 = TOUCH_EXIT_H;
  // along the edge it lies on (a way out on the left or right edge grows up and down; on the top or foot, sideways)
  if (nearL || nearR) { y0 -= TOUCH_EXIT_ALONG; y1 += TOUCH_EXIT_ALONG; }
  if (nearT || nearB) { x0 -= TOUCH_EXIT_ALONG; x1 += TOUCH_EXIT_ALONG; }
  x0 -= TOUCH_EXIT_PAD; y0 -= TOUCH_EXIT_PAD; x1 += TOUCH_EXIT_PAD; y1 += TOUCH_EXIT_PAD;
  // at least TOUCH_EXIT_MIN each way, grown about its middle
  if (x1 - x0 < TOUCH_EXIT_MIN) { const c = (x0 + x1) / 2; x0 = c - TOUCH_EXIT_MIN / 2; x1 = c + TOUCH_EXIT_MIN / 2; }
  if (y1 - y0 < TOUCH_EXIT_MIN) { const c = (y0 + y1) / 2; y0 = c - TOUCH_EXIT_MIN / 2; y1 = c + TOUCH_EXIT_MIN / 2; }
  x0 = Math.max(0, x0); y0 = Math.max(0, y0); x1 = Math.min(TOUCH_EXIT_W, x1); y1 = Math.min(TOUCH_EXIT_H, y1);
  // never smaller than the authored box (an authored box partly off the stage stays as it was)
  x0 = Math.min(x0, exit.x); y0 = Math.min(y0, exit.y); x1 = Math.max(x1, exit.x + exit.w); y1 = Math.max(y1, exit.y + exit.h);

  for (const o of others) {
    if (o.w <= 0 || o.h <= 0 || overlaps(o, exit)) continue;
    const g = { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
    if (!overlaps(o, g)) continue;
    // cut one side back to the thing's edge: whichever keeps the most area without cutting into the exit's own box
    const cuts: [number, number, number, number][] = [];
    if (o.x + o.w <= exit.x) cuts.push([o.x + o.w, y0, x1, y1]);            // the thing is to the left
    if (o.x >= exit.x + exit.w) cuts.push([x0, y0, o.x, y1]);               // to the right
    if (o.y + o.h <= exit.y) cuts.push([x0, o.y + o.h, x1, y1]);            // above
    if (o.y >= exit.y + exit.h) cuts.push([x0, y0, x1, o.y]);               // below
    if (!cuts.length) continue;
    const best = cuts.reduce((a, b) => ((b[2] - b[0]) * (b[3] - b[1]) > (a[2] - a[0]) * (a[3] - a[1]) ? b : a));
    [x0, y0, x1, y1] = best;
  }
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}

/** Every way out's tap area. `exits` are the ways out's own boxes; `things` every other clickable thing's box. A way
 *  out keeps clear of the other ways out's own boxes, and of the areas already grown before it (the first listed wins
 *  where two would meet in a corner). */
export function touchExitBoxes(exits: { id: string; box: Rect }[], things: Rect[]): { id: string; box: Rect }[] {
  const out: { id: string; box: Rect }[] = [];
  for (const e of exits) {
    const grown = out.map((o) => o.box).filter((b) => !overlaps(b, e.box));
    out.push({ id: e.id, box: touchExitBox(e.box, [...things, ...exits.filter((o) => o.id !== e.id).map((o) => o.box), ...grown]) });
  }
  return out;
}

/** Does any of these effects end the game (nested through then/else, delays, sequence beats and dialogue choices)? */
function endsGame(effects: Effect[] | undefined): boolean {
  return (effects ?? []).some((e) => e.type === 'game_over' || endsGame(e.then) || endsGame(e.else) || endsGame(e.effects)
    || (e.beats ?? []).some((b) => endsGame(b.effects)) || (e.choices ?? []).some((c) => endsGame(c.then)));
}

/** A plain way out, the kind a touch screen helps with: open now (`open`: engine.exitOpen, its Move leads out now), no Move of it can
 *  end the game (the river, the rail, a deadly door keep their own box: a stray tap must never kill), not a sprite
 *  (people and props that also lead somewhere), not kept secret (`hover`/`reveal` false), and either a `nav_` box, a
 *  box near the left, right or bottom edge, or a thing with no item answers (a mid-room tree you climb, with items to
 *  use on it, is a thing first). */
export function plainWayOut(o: AdventureObject, open: boolean): boolean {
  if (!open || o.sprite || o.hover === false || o.reveal === false) return false;
  if ((o.interactions ?? []).some((i) => i.verb === 'move' && endsGame(i.then))) return false;
  const x0 = o.position.x, x1 = o.position.x + o.size.width, y1 = o.position.y + o.size.height;
  const edge = x0 <= TOUCH_EXIT_EDGE || x1 >= TOUCH_EXIT_W - TOUCH_EXIT_EDGE || y1 >= TOUCH_EXIT_H - TOUCH_EXIT_EDGE;
  return o.id.startsWith('nav_') || edge || !(o.interactions ?? []).some((i) => i.verb === 'use_item');
}

/** Effects that only say or sound something: a Look made of these is words, nothing a player would miss doing. */
const WORDS = new Set(['message', 'random_message', 'play_sound']);

/** The verb a tap on a thing runs. With a finger (`touch`), no item in hand, on a plain way out (`plain`), Look leaves
 *  by it instead unless the Look it would run now (`lookNow`) does more than speak (sets a flag, shows a close-up: a
 *  clue the player would lose), and Talk leaves unless the way out answers Talk itself. Hand and Move are already
 *  answered by the way out. A mouse, an item in hand or anything else keeps the verb. */
export function touchExitVerb(o: { verb: string; touch: boolean; plain: boolean; hasItem: boolean; obj?: AdventureObject;
  lookNow?: Interaction | null }): string {
  if (!o.touch || !o.plain || o.hasItem) return o.verb;
  if (o.verb === 'look') return (o.lookNow?.then ?? []).every((e) => WORDS.has(e.type)) ? 'move' : o.verb;
  if (o.verb === 'talk') return (o.obj?.interactions ?? []).some((i) => i.verb === 'talk') ? o.verb : 'move';
  return o.verb;
}

// The kind of pointer that last went down on the picture (GameView notes it), so a click knows it was a finger's.
let lastTouch = false;
/** GameView: a pointer went down on the picture. */
export function notePointer(pointerType: string): void { lastTouch = pointerType === 'touch'; }
/** Was the last pointer to go down on the picture a finger? A mouse or pen never sets it. */
export function lastPointerWasTouch(): boolean { return lastTouch; }

export type TouchExitDir = 'left' | 'right' | 'up' | 'down';
const DIRS = new Set<string>(['left', 'right', 'up', 'down']);

/** Where a way out's faint touch marker sits (its tap area's edge middle) and which way it points: the object's own
 *  `exit_arrow` when set (`own`; the desktop exit hint honours it too, exitHint.ts), else toward the stage edge the
 *  area lies on, else none (a door mid-room: GameView points it up or down by its height). Only the direction follows
 *  `exit_arrow`; the place is always the area's. Halfmoon's keeper's room (Dec 27 2026): the spiral stair's way up, on
 *  the right edge, showed "›" over the rail. */
export function touchExitMarker(box: Rect, own?: string | null): { x: number; y: number; dir: TouchExitDir | null } {
  const m = touchExitPlace(box);
  return own && DIRS.has(own) ? { ...m, dir: own as TouchExitDir } : m;
}

function touchExitPlace(box: Rect): { x: number; y: number; dir: TouchExitDir | null } {
  const cx = box.x + box.w / 2, cy = box.y + box.h / 2;
  if (box.x <= 0 && box.x + box.w < TOUCH_EXIT_W) return { x: box.x + 22, y: cy, dir: 'left' };
  if (box.x + box.w >= TOUCH_EXIT_W && box.x > 0) return { x: box.x + box.w - 22, y: cy, dir: 'right' };
  if (box.y + box.h >= TOUCH_EXIT_H && box.y > 0) return { x: cx, y: box.y + box.h - 40, dir: 'down' };
  if (box.y <= 0 && box.y + box.h < TOUCH_EXIT_H) return { x: cx, y: box.y + 30, dir: 'up' };
  return { x: cx, y: cy, dir: null };
}
