import type { EngineSnapshot } from './engine/ScenarioEngine';
import type { Scenario } from './engine/types';

/** Saved games (Sierra's Save / Restore): a few named slots and an autosave per adventure, in this browser's
 *  localStorage under `ae.save.<scenario id>`. A save is the engine's own snapshot (the state Undo uses) plus what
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

/** Saves are on unless the scenario turns them off. */
export const savesOn = (scenario: Scenario) => scenario.setting.saves !== false;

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

/** The newest save (autosave or slot): what the menu's Continue starts from. */
export function latestSave(id: string): SaveEntry | null {
  return listSaves(id).reduce<SaveEntry | null>((a, e) => (!a || e.at > a.at ? e : a), null);
}

/** Is there anything to Continue? (The menu's card asks.) */
export const hasSave = (id: string) => latestSave(id) !== null;

/** A save this scenario can still load: its room and items still exist (an adventure updated since may have moved on). */
export function saveFits(scenario: Scenario, e: SaveEntry): boolean {
  const views = new Set(scenario.views.map((v) => v.id));
  const items = new Set((scenario.items ?? []).map((i) => i.id));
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
