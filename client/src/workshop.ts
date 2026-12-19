/**
 * Steam Workshop adventures in the menu (docs/STEAM.md → Part 2: The Workshop). Only the desktop app has them: its
 * preload (desktop/preload.cjs) adds three functions to window.adventureSteam, and its main process (workshop.cjs)
 * checks each subscribed item's folder and serves an installed one as the adventure `ws-<item id>`, listed in
 * /adventures/manifest.json like any other. In a browser there is no bridge and none of this shows.
 *
 * Everything that comes from an item (its title, its adventure.json) is a stranger's data: it is only ever shown as
 * text (React escapes it) and read by the engine, never run.
 */
import { useCallback, useEffect, useRef, useState } from 'react';

export type WorkshopState = 'installed' | 'downloading' | 'queued' | 'invalid';

export interface WorkshopItem {
  /** Steam's published file id, a decimal string */
  item: string;
  /** the adventure id the app serves it as: `ws-<item>` */
  id: string;
  state: WorkshopState;
  /** from its adventure.json once installed, else from Steam's item query (may be missing) */
  title?: string;
  /** why an item can't be played (state "invalid") */
  reason?: string;
  /** 0..1 while downloading, when Steam knows the size */
  progress?: number;
  /** installed, with a newer version on its way */
  needsUpdate?: boolean;
  /** installed: when Steam last updated this copy (seconds); the same on every machine with the same version */
  updated?: number;
}

/** Why a lobby's Workshop pick couldn't be fetched (desktop/workshop.cjs fetchItem). */
export type WorkshopFetchReason = 'no-steam' | 'bad-item' | 'not-named' | 'too-many' | 'subscribe-failed' | 'failed';
export type WorkshopFetch = { ok: true; item: WorkshopItem } | { ok: false; reason: WorkshopFetchReason };

export type WorkshopList = { ok: true; items: WorkshopItem[] } | { ok: false; reason: string };

/** The three Workshop functions of window.adventureSteam (desktop/preload.cjs). */
export interface WorkshopBridge {
  workshopList(): Promise<WorkshopList>;
  workshopUnsubscribe(item: string): Promise<boolean>;
  /** null: the app's Workshop page; an item: its own page. 'overlay': the Steam overlay; 'steam': Steam's own window */
  workshopOpen(item: string | null, how: 'overlay' | 'steam'): Promise<boolean>;
  /** A lobby guest gets its host's Workshop pick (subscribe, download); only an item the joined lobby names. Absent in
   * an older app. */
  workshopFetch?(item: string): Promise<WorkshopFetch>;
}

/** The desktop app's Workshop bridge, or null (a browser, or an app without it). */
export function workshopBridge(): WorkshopBridge | null {
  const b = (globalThis as unknown as { adventureSteam?: Partial<WorkshopBridge> }).adventureSteam;
  return b && typeof b.workshopList === 'function' && typeof b.workshopUnsubscribe === 'function' && typeof b.workshopOpen === 'function'
    ? (b as WorkshopBridge) : null;
}

const WS_ID = /^ws-\d{1,20}$/;
/** Whether an adventure id is a Workshop item's (`ws-<digits>`). */
export function isWorkshopId(id: string): boolean {
  return WS_ID.test(id);
}

/** The words for an item that isn't playable yet, shown on its card. */
export function workshopStatus(it: Pick<WorkshopItem, 'state' | 'progress' | 'reason'>): string {
  if (it.state === 'downloading') return typeof it.progress === 'number' ? `Downloading ${Math.floor(it.progress * 100)}%` : 'Downloading…';
  if (it.state === 'queued') return 'Waiting for Steam to download it';
  if (it.state === 'invalid') return "Can't be played";
  return 'Ready to play';
}

/** A card's title for an item: its own, else a stand-in with its id. */
export function workshopTitle(it: Pick<WorkshopItem, 'title' | 'item'>): string {
  return it.title?.trim() || `Workshop adventure ${it.item}`;
}

/** How long to wait before asking again: quicker while something is on its way. */
export function pollDelay(items: WorkshopItem[]): number {
  return items.some((x) => x.state === 'downloading' || x.state === 'queued') ? 1500 : 5000;
}

/** Whether two lists say the same thing (so an unchanged poll doesn't re-render the menu). */
export function sameItems(a: WorkshopItem[], b: WorkshopItem[]): boolean {
  if (a.length !== b.length) return false;
  return a.every((x, i) => {
    const y = b[i];
    return x.item === y.item && x.state === y.state && x.title === y.title && x.reason === y.reason && x.progress === y.progress && x.needsUpdate === y.needsUpdate && x.updated === y.updated;
  });
}

export interface WorkshopView {
  /** the desktop app with its bridge (Steam itself may still be down: see `reason`) */
  present: boolean;
  /** Steam answered: the list is real */
  ready: boolean;
  /** why there is no list (Steam not running) */
  reason?: string;
  items: WorkshopItem[];
  unsubscribe(item: string): Promise<boolean>;
  open(item: string | null, how: 'overlay' | 'steam'): Promise<boolean>;
}

/** The subscribed Workshop items, asked for while `active` (the Play page is open) and kept fresh by polling. */
export function useWorkshop(active: boolean): WorkshopView {
  const [bridge] = useState(workshopBridge);
  const [items, setItems] = useState<WorkshopItem[]>([]);
  const [ready, setReady] = useState(false);
  const [reason, setReason] = useState<string | undefined>();
  const itemsRef = useRef(items);
  itemsRef.current = items;
  const [nudge, setNudge] = useState(0);

  useEffect(() => {
    if (!bridge || !active) return;
    let live = true, timer = 0;
    const poll = () => {
      bridge.workshopList().then((r) => {
        if (!live) return;
        if (r.ok === true) {
          setReady(true); setReason(undefined);
          if (!sameItems(itemsRef.current, r.items)) setItems(r.items);
          timer = window.setTimeout(poll, pollDelay(r.items));
        } else {
          setReady(false); setReason((r as { reason?: string }).reason);
          if (itemsRef.current.length) setItems([]);
          timer = window.setTimeout(poll, 5000);
        }
      }, () => { if (live) timer = window.setTimeout(poll, 5000); });
    };
    poll();
    return () => { live = false; clearTimeout(timer); };
  }, [bridge, active, nudge]);

  const unsubscribe = useCallback(async (item: string) => {
    if (!bridge) return false;
    const ok = await bridge.workshopUnsubscribe(item);
    if (ok) { setItems((prev) => prev.filter((x) => x.item !== item)); setNudge((n) => n + 1); }
    return ok;
  }, [bridge]);
  const open = useCallback((item: string | null, how: 'overlay' | 'steam') => (bridge ? bridge.workshopOpen(item, how) : Promise.resolve(false)), [bridge]);

  return { present: !!bridge, ready, reason, items, unsubscribe, open };
}
