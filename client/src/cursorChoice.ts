/**
 * Which cursor set this player wears (cursorSets.ts), and which store products they own.
 *
 * - The choice is this player's own, kept in localStorage (`ae.cursorSet`). Storage that throws (private windows,
 *   blocked site data) just means the choice lasts this session.
 * - Ownership comes only from Steam, through the desktop app's bridge (window.adventureSteam.storeOwned, answered by
 *   desktop/store.cjs in the main process). It is never stored: each launch starts with nothing owned and asks Steam
 *   again, so a refunded DLC drops its set at the next launch, and the set worn falls back to the default.
 * - In a browser there is no bridge: nothing can be owned, and the store says the Supporter Pack is in the desktop app.
 *
 * A set is cosmetic only (docs/STEAM.md → The store and the rules): nothing here touches the engine.
 *
 * `?cursorDemo=owned|locked` (the dev server only; a production build never reads it) pretends to be the desktop app
 * owning the Supporter Pack, or not, for screenshots and the menu's browser suite.
 */
import { DEFAULT_CURSOR_SET, PRODUCTS, canWear, wornSet } from './cursorSets';

export const CURSOR_CHOICE_KEY = 'ae.cursorSet';

/** The desktop app's store functions (desktop/preload.cjs). */
export interface StoreBridge {
  /** the products this Steam account owns, and those on sale (a DLC with an App ID), or why there is no answer */
  storeOwned(): Promise<{ ok: true; owned: string[]; forSale: string[] } | { ok: false; reason: string }>;
  /** opens a product's store page: in the Steam overlay ('overlay') or in Steam's own window ('steam') */
  storeBuy(product: string, how: 'overlay' | 'steam'): Promise<boolean>;
}

export function storeBridge(): StoreBridge | null {
  const b = (globalThis as unknown as { adventureSteam?: Partial<StoreBridge> }).adventureSteam;
  return b && typeof b.storeOwned === 'function' && typeof b.storeBuy === 'function' ? (b as StoreBridge) : null;
}

export interface CursorChoice {
  /** the set the player picked (may not be worn: not owned, or not owned yet this launch) */
  chosen: string;
  /** the set worn: the chosen one if free or owned, else the default */
  worn: string;
  /** the desktop app's store is there (else a browser: nothing can be bought here) */
  present: boolean;
  /** Steam has answered at least once this launch (or there is no store to ask) */
  ready: boolean;
  owned: ReadonlySet<string>;
  /** products that can be bought now (a DLC App ID is set in desktop/store.cjs) */
  forSale: ReadonlySet<string>;
  /** why Steam gave no answer (not running) */
  reason?: string;
}

type Demo = 'owned' | 'locked' | null;
function demoMode(): Demo {
  try {
    if (!import.meta.env.DEV || typeof window === 'undefined') return null;
    const v = new URLSearchParams(window.location.search).get('cursorDemo');
    return v === 'owned' || v === 'locked' ? v : null;
  } catch { return null; }
}

function readChosen(): string {
  try {
    const v = globalThis.localStorage?.getItem(CURSOR_CHOICE_KEY);
    return typeof v === 'string' && v.length <= 64 ? v : DEFAULT_CURSOR_SET;
  } catch { return DEFAULT_CURSOR_SET; }
}

function writeChosen(id: string): void {
  try { globalThis.localStorage?.setItem(CURSOR_CHOICE_KEY, id); } catch { /* this session only */ }
}

const known = (list: unknown, max = 32): string[] =>
  Array.isArray(list) ? list.slice(0, max).filter((p): p is string => typeof p === 'string' && Object.prototype.hasOwnProperty.call(PRODUCTS, p)) : [];

let state: CursorChoice = make(readChosen(), false, false, new Set(), new Set());
const listeners = new Set<() => void>();

function make(chosen: string, present: boolean, ready: boolean, owned: ReadonlySet<string>, forSale: ReadonlySet<string>, reason?: string): CursorChoice {
  return { chosen, worn: wornSet(chosen, owned), present, ready, owned, forSale, ...(reason ? { reason } : {}) };
}

function set(next: CursorChoice): void {
  state = next;
  for (const l of [...listeners]) { try { l(); } catch (e) { console.error(e); } }
}

export function subscribeCursorChoice(cb: () => void): () => void {
  listeners.add(cb);
  return () => { listeners.delete(cb); };
}
export const getCursorChoice = (): CursorChoice => state;
/** The set this player wears now (useSyncExternalStore's snapshot: a string, so equal ids never re-render). */
export const wornCursorSet = (): string => state.worn;

/**
 * Picks a set. Refused (false) for a set not in the catalog or not owned now; the default is always allowed. The
 * choice is remembered, and worn at once.
 */
export function chooseCursorSet(id: string): boolean {
  if (!canWear(id, state.owned)) return false;
  writeChosen(id);
  set(make(id, state.present, state.ready, state.owned, state.forSale, state.reason));
  return true;
}

let asking = 0;
/** Asks Steam (through the bridge) what this player owns. Never rejects; an answer that comes late is dropped. */
export async function refreshOwnership(): Promise<CursorChoice> {
  const demo = demoMode();
  const bridge = storeBridge();
  if (demo) {
    const all = new Set(Object.keys(PRODUCTS));
    set(make(state.chosen, true, true, demo === 'owned' ? all : new Set(), all));
    return state;
  }
  if (!bridge) {
    if (!state.ready || state.present) set(make(state.chosen, false, true, new Set(), new Set()));
    return state;
  }
  const n = ++asking;
  let r: Awaited<ReturnType<StoreBridge['storeOwned']>> | null = null;
  try { r = await bridge.storeOwned(); } catch { r = null; }
  if (n !== asking) return state; // a newer question is on its way
  if (r && r.ok === true) {
    set(make(state.chosen, true, true, new Set(known(r.owned)), new Set(known(r.forSale))));
  } else {
    const reason = r && r.ok === false && typeof r.reason === 'string' ? r.reason.slice(0, 200) : "Steam didn't answer";
    // no answer: nothing is owned for now (the default is worn); asked again on focus and after a purchase
    set(make(state.chosen, true, true, new Set(), state.forSale, reason));
  }
  return state;
}

let watching = false;
let pollTimer: ReturnType<typeof setTimeout> | null = null;

/** Asks once at launch and again whenever the window comes back (the overlay closing after a purchase does it). */
export function startCursorChoice(): void {
  if (watching) return;
  watching = true;
  void refreshOwnership();
  try {
    window.addEventListener('focus', () => { void refreshOwnership(); });
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') void refreshOwnership(); });
  } catch { /* no window: tests */ }
}

/**
 * Opens a product's store page and keeps asking for a while (every 3 s for 3 minutes, or until it is owned), since
 * Steam says nothing to the game when a purchase completes in the overlay. Answers whether the page opened.
 */
export async function buyProduct(product: string, how: 'overlay' | 'steam' = 'overlay'): Promise<boolean> {
  const bridge = storeBridge();
  if (!bridge || !Object.prototype.hasOwnProperty.call(PRODUCTS, product)) return false;
  let ok = false;
  try { ok = (await bridge.storeBuy(product, how)) === true; } catch { ok = false; }
  if (ok) {
    if (pollTimer) clearTimeout(pollTimer);
    const until = Date.now() + 180_000;
    const poll = () => {
      pollTimer = null;
      void refreshOwnership().then((s) => {
        if (!s.owned.has(product) && Date.now() < until) pollTimer = setTimeout(poll, 3000);
      });
    };
    pollTimer = setTimeout(poll, 3000);
  }
  return ok;
}

/** For tests: forget everything (the stored choice is read again). */
export function resetCursorChoiceForTests(): void {
  asking++;
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null; }
  state = make(readChosen(), false, false, new Set(), new Set());
  for (const l of [...listeners]) l();
}
