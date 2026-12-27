/**
 * The co-op state check: a short fingerprint of the parts of a game that decide what happens next (room, flags,
 * object states, items, score, the end, where the hero stands), so two players' games can be compared cheaply. The
 * clock, the journal and hints are left out (inside a checkpoint's saved snapshot too): they follow from timing, which
 * differs a little on every machine, and never decide a puzzle on their own.
 */
import type { EngineSnapshot } from '../engine/AdventureEngine';

const LEFT_OUT = new Set(['characterPos', 'posHistory', 'clock', 'patrolStarted', 'patrolShift', 'journal', 'journalPinned', 'journalSeq', 'hintsNudged', 'noise', 'dialogueAsked']);

/** JSON with object keys sorted, so the same state always gives the same text. */
export function stableStringify(v: unknown): string {
  if (v === null || typeof v !== 'object') return JSON.stringify(v) ?? 'null';
  if (Array.isArray(v)) return `[${v.map(stableStringify).join(',')}]`;
  const o = v as Record<string, unknown>;
  return `{${Object.keys(o).filter((k) => o[k] !== undefined).sort().map((k) => `${JSON.stringify(k)}:${stableStringify(o[k])}`).join(',')}}`;
}

/** cyrb53: a fast 53-bit string hash (drift detection between friends, not security). */
function cyrb53(s: string): string {
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    h1 = Math.imul(h1 ^ c, 2654435761);
    h2 = Math.imul(h2 ^ c, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(36);
}

/** A snapshot without the parts that follow from timing (LEFT_OUT). */
function decisive(s: Record<string, unknown>): Record<string, unknown> {
  const kept: Record<string, unknown> = {};
  for (const k of Object.keys(s)) if (!LEFT_OUT.has(k)) kept[k] = s[k];
  return kept;
}

export function stateHash(snap: EngineSnapshot): string {
  const s = snap as unknown as Record<string, unknown>;
  const kept = decisive(s);
  // a checkpoint (set_checkpoint) holds a whole snapshot taken as it was set, often mid-walk on arriving in a room: its
  // clock, journal times and where the hero was that instant differ by a few milliseconds on every screen, so they
  // are left out of it as they are at the top (the Marguerite's hold: every arrival there sets one). Restarting from
  // it is a host command, and the state it puts back is compared again at the top, his spot included.
  const cp = s.checkpoint as { snap?: unknown } | null | undefined;
  if (cp && typeof cp === 'object' && cp.snap && typeof cp.snap === 'object') {
    kept.checkpoint = { ...cp, snap: decisive(cp.snap as Record<string, unknown>) };
  }
  // where the hero stands (to the unit): every game places him from the host's view of each command and the host's
  // moment for each walk's end, so at rest it is the same everywhere, and a game where it isn't takes the host's
  const pos = s.characterPos as { x?: number; y?: number; facing?: string } | null | undefined;
  if (pos && typeof pos.x === 'number' && typeof pos.y === 'number') kept.pos = [Math.round(pos.x), Math.round(pos.y), pos.facing ?? null];
  return cyrb53(stableStringify(kept));
}

/** A fingerprint of the adventure itself, so players only join a game they have the same version of. */
export function adventureHash(adventure: unknown): string {
  return cyrb53(stableStringify(adventure));
}
