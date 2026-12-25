/**
 * Test starts (a TEMPORARY testing aid, the owner's ask of Dec 19 2026; remove before release): a way into every room
 * of an adventure in one click from the ☰ menu, each with a state the route had there (tools/test-starts.mjs writes
 * adventures/<id>/test-starts.json from the winning route). Set TEST_STARTS_ON to false, or delete the files, and the
 * ☰ menu has no "Test: go to a room…" button. Packages and Workshop items never carry the file.
 */
import type { Adventure, Effect } from './engine/types';
import type { EngineSnapshot } from './engine/AdventureEngine';
import { resolveAsset, hasPackage } from './engine/assetResolver';
import { isWorkshopId } from './workshop';
import { PUBLIC_SITE } from './publicUrl';

/** The one switch: false hides the testing list everywhere. Always off on the public site (the GitHub Pages build). */
export const TEST_STARTS_ON: boolean = !PUBLIC_SITE;

/** A start: the room, a hint (the route step, or what to do next), the engine state, and effects to run after it. */
export interface TestStart { label: string; view: string; step: number; hint?: string; snap: EngineSnapshot & { compact?: boolean }; then?: Effect[] }

/** The adventure's test-starts.json, or null (none, a package, a Workshop item, switched off, or not loadable). */
export async function loadTestStarts(adventure: Adventure): Promise<TestStart[] | null> {
  const id = adventure.metadata.id;
  if (!TEST_STARTS_ON || isWorkshopId(id) || hasPackage(id)) return null;
  try {
    const r = await fetch(resolveAsset(id, 'test-starts.json'), { cache: 'no-cache' });
    if (!r.ok) return null;
    const f = JSON.parse(await r.text()) as { starts?: TestStart[] };   // a server's HTML fallback page fails here: no list
    return Array.isArray(f.starts) && f.starts.length ? f.starts : null;
  } catch {
    return null;
  }
}

/** A start's snapshot as restore() takes it: a compact one lists only the object states and visibility that differ
 *  from the adventure's start (tools/test-starts.mjs compactSnap), so the rest are filled back in from its objects. */
export function fullSnap(adventure: Adventure, snap: TestStart['snap']): EngineSnapshot {
  const fill = (s: TestStart['snap']): EngineSnapshot => {
    if (!s.compact) return s;
    const { compact: _c, ...rest } = s;
    const states: Record<string, string> = {}, shown: Record<string, boolean> = {};
    for (const o of adventure.objects) { states[o.id] = o.initial_state; shown[o.id] = o.initially_visible; }
    return { ...rest, objectStates: { ...states, ...s.objectStates }, objectVisibility: { ...shown, ...s.objectVisibility } };
  };
  const out = fill(structuredClone(snap));
  if (out.checkpoint?.snap) out.checkpoint = { ...out.checkpoint, snap: fill(out.checkpoint.snap as TestStart['snap']) };
  return out;
}

/** Does a start already hold items (Follow the Water's round 30: a test start mid-game, items in hand, brought the
 *  one-time "how items work" tip nine seconds later, over the first thing the tester did)? The tip is for a player
 *  finding a first item, so a start that hands over items retires it. */
export function startHoldsItems(t: Pick<TestStart, 'snap'>): boolean {
  return Array.isArray(t.snap.inventory) && t.snap.inventory.length > 0;
}
