/**
 * Play together from a game played alone (owner, Dec 20 2026: "pull someone in the middle of your game"). The solo
 * game becomes a lobby game this player hosts, with the game already on (useLobby.hostGame); a friend invited then
 * joins it the way any late joiner joins a lobby game: the lobby names the game, their app loads its own copy, and the
 * host's co-op session welcomes them with its state. These are the two checks around that switch.
 */
import type { Adventure } from '../engine/types';
import { adventureHash } from './stateHash';
import { ADVENTURE_ID } from './lobby';
import { publicUrl } from '../publicUrl';

async function fetchServed(id: string): Promise<Adventure | null> {
  try {
    const r = await fetch(publicUrl(`/adventures/${id}/adventure.json`));
    if (!r.ok) return null;
    return (await r.json()) as Adventure;
  } catch { return null; }
}

/**
 * Whether a friend's app could load this very adventure the way a lobby guest does (from `/adventures/<id>/`, at the
 * same version). A shipped adventure, a local folder or a Workshop item served by the desktop app can be shared; a
 * dropped .zip package (blob: URLs on this computer only) or a copy edited since it was served cannot, so the game
 * offers no Play together.
 */
export async function servedCopyMatches(adventure: Adventure, load: (id: string) => Promise<Adventure | null> = fetchServed): Promise<boolean> {
  const id = adventure?.metadata?.id;
  if (typeof id !== 'string' || !ADVENTURE_ID.test(id)) return false;
  const served = await load(id);
  return !!served && adventureHash(served) === adventureHash(adventure);
}

/**
 * Wait until `settled()` holds (checked every `everyMs`), at most `timeoutMs`: true once it does, false if it never
 * did. The host's game switches to co-op only at rest (no line, pose, beat or walk under way), so nothing is half
 * played when a friend arrives; a plain timer started alone that runs later is announced by the engine under an id no
 * guest holds (AdventureEngine's gate), and a guest that joined before it ran takes the host's state.
 */
export async function whenSettled(settled: () => boolean, opts: { timeoutMs?: number; everyMs?: number; wait?: (ms: number) => Promise<void>; now?: () => number } = {}): Promise<boolean> {
  const timeoutMs = opts.timeoutMs ?? 15_000, everyMs = opts.everyMs ?? 100;
  const wait = opts.wait ?? ((ms: number) => new Promise<void>((r) => setTimeout(r, ms)));
  const now = opts.now ?? Date.now;
  const start = now();
  for (;;) {
    if (settled()) return true;
    if (now() - start >= timeoutMs) return false;
    await wait(everyMs);
  }
}
