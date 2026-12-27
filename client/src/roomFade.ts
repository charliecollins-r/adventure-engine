// Room changes without a flicker (Follow the Water, Dec 27 2026: "sometimes transitions between rooms flicker in a
// weird way"). GameView used to swap the background <img>'s src in place: a browser keeps painting an img's old picture
// until the new one has loaded and decoded, so on a first visit (or a busy main thread) the room's fade from black
// played over the OLD room, with the hero already standing at his new spot in it, and then the new painting popped in
// at full brightness. Most often behind a visual_cue fade_to_black (a stair, a wall walk, a cave passage): its black
// hold covered the set_view, then it faded back up onto the last room. Now each room's picture is a new <img> (keyed
// by its URL), the black stays up until that picture is decoded (pictureReady), capped so a broken file never holds
// the screen black, and the pictures of the rooms one door away are fetched and decoded ahead (neighbourBackgrounds).

import type { Adventure } from './engine/types';

/** The most a room's fade waits, black, for its picture before it fades up anyway (a missing or very slow file). */
export const PICTURE_WAIT_MS = 2500;

/** Every view a `set_view` anywhere in this view's objects (its doors, scripted walks, delays, poses' `then`) can
 *  send the player to, other than itself. */
export function neighbourViews(adventure: Adventure, viewId: string): string[] {
  const view = adventure.views.find((v) => v.id === viewId);
  if (!view) return [];
  const out = new Set<string>();
  const walk = (x: unknown): void => {
    if (Array.isArray(x)) { for (const v of x) walk(v); return; }
    if (!x || typeof x !== 'object') return;
    const o = x as Record<string, unknown>;
    if (o.type === 'set_view' && typeof o.view === 'string' && o.view !== viewId) out.add(o.view);
    for (const v of Object.values(o)) walk(v);
  };
  for (const id of view.objects ?? []) {
    const obj = adventure.objects.find((o) => o.id === id);
    if (obj) walk(obj.interactions);
  }
  return [...out];
}

/** The background files of the rooms one door away (neighbourViews), each once, none of this view's own. */
export function neighbourBackgrounds(adventure: Adventure, viewId: string): string[] {
  const own = adventure.views.find((v) => v.id === viewId)?.background_file;
  const files = new Set<string>();
  for (const id of neighbourViews(adventure, viewId)) {
    const f = adventure.views.find((v) => v.id === id)?.background_file;
    if (f && f !== own) files.add(f);
  }
  return [...files];
}

/** Resolves once the img can be painted at once (loaded and decoded), on an error too, or after `capMs` at most. */
export function pictureReady(img: HTMLImageElement, capMs = PICTURE_WAIT_MS): Promise<void> {
  return new Promise((resolve) => {
    let done = false;
    const finish = () => { if (!done) { done = true; clearTimeout(cap); resolve(); } };
    const cap = setTimeout(finish, capMs);
    if (typeof img.decode === 'function') img.decode().then(finish, finish);
    else if (img.complete) finish();
    else { img.addEventListener('load', finish, { once: true }); img.addEventListener('error', finish, { once: true }); }
  });
}
