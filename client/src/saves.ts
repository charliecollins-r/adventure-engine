import type { EngineSnapshot } from './engine/AdventureEngine';
import type { Adventure } from './engine/types';

/** Saved games (Sierra's Save / Restore): a few named slots and an autosave per adventure, in this browser's
 *  localStorage under `ae.save.<adventure id>`. A save is the engine's own snapshot (the state Undo uses) plus what
 *  the Restore list shows: the room, the score, when. setting.saves: false turns them off. Every read and write is
 *  guarded: private windows and full storage just mean no saves. */

export const SAVE_SLOTS = 5;
export type SlotId = 'auto' | number;

export interface SaveEntry {
  slot: SlotId;
  /** The room's name when it was saved. */
  room: string;
  score: number;
  maxScore?: number;
  /** ISO time. */
  at: string;
  snap: EngineSnapshot;
}

interface SaveFile { version: 1; slots: Partial<Record<string, SaveEntry>> }

const key = (id: string) => `ae.save.${id}`;

function read(id: string): SaveFile {
  try {
    const raw = window.localStorage.getItem(key(id));
    const f = raw ? JSON.parse(raw) as SaveFile : null;
    if (f && f.version === 1 && f.slots && typeof f.slots === 'object') return f;
  } catch { /* no storage, or a broken file: no saves */ }
  return { version: 1, slots: {} };
}

/** Saves are on unless the adventure turns them off. */
export const savesOn = (adventure: Adventure) => adventure.setting.saves !== false;

/** Every save of this adventure, the autosave first, then slots 1..SAVE_SLOTS (missing ones left out). */
export function listSaves(id: string): SaveEntry[] {
  const f = read(id);
  return (['auto', ...Array.from({ length: SAVE_SLOTS }, (_, i) => i + 1)] as SlotId[])
    .map((s) => f.slots[String(s)]).filter((e): e is SaveEntry => !!e && !!e.snap);
}

/** Write a save; false if the browser refused (storage full or off). */
export function writeSave(id: string, entry: SaveEntry): boolean {
  try {
    const f = read(id);
    f.slots[String(entry.slot)] = entry;
    window.localStorage.setItem(key(id), JSON.stringify(f));
    return true;
  } catch { return false; }
}

export function deleteSave(id: string, slot: SlotId): void {
  try {
    const f = read(id);
    delete f.slots[String(slot)];
    window.localStorage.setItem(key(id), JSON.stringify(f));
  } catch { /* nothing to delete */ }
}

/** May the player's game be saved now (the autosave, ☰ Save game)? Only when nothing is still to play out: the
 *  engine's own canSave() (at rest, no locked moment, pose, delay, beat or cutscene still to run: a snapshot holds the
 *  state, never that work, and a restore drops it) and nothing of the screen's own under way (a walk, a room fade, a
 *  cinematic, a voice still playing). A save due before then waits for it (AdventurePlayer), so no save ever comes
 *  back half a moment in (the Tinker's build, Dec 28 2026: a restored standoff with nothing to click, an item lost). */
export function saveReady(e: { canSave(): boolean }, screen: { busy: boolean; talking: boolean }): boolean {
  return !screen.busy && !screen.talking && e.canSave();
}

/** The newest save (autosave or slot): what the menu's Continue starts from. */
export function latestSave(id: string): SaveEntry | null {
  return listSaves(id).reduce<SaveEntry | null>((a, e) => (!a || e.at > a.at ? e : a), null);
}

/** A finished adventure (owner, Dec 17 2026: a won game shouldn't offer Continue; the card says Play again and the
 *  best score). Kept under `ae.done.<adventure id>`; the autosave is dropped at the win, named slots are kept. */
export interface Finish { at: string; score: number; best: number; max?: number }
const doneKey = (id: string) => `ae.done.${id}`;

export function lastFinish(id: string): Finish | null {
  try {
    const raw = window.localStorage.getItem(doneKey(id));
    const f = raw ? JSON.parse(raw) as Finish : null;
    return f && typeof f.at === 'string' && typeof f.score === 'number' ? { ...f, best: typeof f.best === 'number' ? f.best : f.score } : null;
  } catch { return null; }
}

/** The player won: remember it (and the best score) and drop the autosave, so the card starts a fresh game. */
export function recordFinish(id: string, score: number, max?: number, at = new Date().toISOString()): void {
  const prev = lastFinish(id);
  const f: Finish = { at, score, best: Math.max(score, prev?.best ?? 0), ...(max ? { max } : {}) };
  try { window.localStorage.setItem(doneKey(id), JSON.stringify(f)); } catch { /* no storage: nothing kept */ }
  deleteSave(id, 'auto');
}

/** Is there anything to Continue? Only a save made after the last win (the menu's card asks). */
export const hasSave = (id: string) => {
  const s = latestSave(id);
  if (!s) return false;
  const f = lastFinish(id);
  return !f || s.at > f.at;
};

/** A save this adventure can still load: its room and items still exist (an adventure updated since may have moved on). */
export function saveFits(adventure: Adventure, e: SaveEntry): boolean {
  const views = new Set(adventure.views.map((v) => v.id));
  const items = new Set((adventure.items ?? []).map((i) => i.id));
  return views.has(e.snap.view) && e.snap.inventory.every((i) => items.has(i));
}

/** "Saved 3 min ago" style wording for the Restore list. */
export function savedAgo(at: string, now = Date.now()): string {
  const s = Math.max(0, (now - Date.parse(at)) / 1000);
  if (!Number.isFinite(s)) return '';
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return new Date(at).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
}

/** setting.secrets: every secret ever found in this adventure on this computer, across plays (`ae.secrets.<id>`), so the
 *  card can say "Secrets found: 3 of 5" and a replayer knows there is more, never what. */
const secretsKey = (id: string) => `ae.secrets.${id}`;

export function secretsEverFound(id: string): string[] {
  try {
    const raw = window.localStorage.getItem(secretsKey(id));
    const v = raw ? JSON.parse(raw) : [];
    return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [];
  } catch { return []; }
}

/** Add these secrets to the ones ever found (kept in the order first found). */
export function recordSecrets(id: string, found: string[]): void {
  const had = secretsEverFound(id);
  const all = [...had, ...found.filter((x) => !had.includes(x))];
  if (all.length === had.length) return;
  try { window.localStorage.setItem(secretsKey(id), JSON.stringify(all)); } catch { /* no storage: nothing kept */ }
}
