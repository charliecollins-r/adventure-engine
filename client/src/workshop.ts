/**
 * Steam Workshop adventures in the menu (docs/STEAM.md → Part 2: The Workshop). Only the desktop app has them: its
 * preload (desktop/preload.cjs) adds three functions to window.adventureSteam, and its main process (workshop.cjs)
 * checks each subscribed item's folder and serves an installed one as the adventure `ws-<item id>`, listed in
 * /adventures/manifest.json like any other. In a browser there is no bridge and none of this shows.
 *
 * Everything that comes from an item (its title, its adventure.json) is a stranger's data: it is only ever shown as
 * text (React escapes it) and read by the engine, never run.
 *
 * Until our App ID is live, the Workshop preview (workshopPreview.ts) stands in where no real Workshop answers: a
 * browser on the dev server, or the desktop app without Steam. It has the same bridge shape, so nothing below changes
 * for it; a real bridge that answers always wins.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { previewBridge } from './workshopPreview';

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
  /** The browse panel (absent in an older app): a page of this app's Workshop items. */
  workshopBrowse?(q: BrowseQuery): Promise<BrowseResult>;
  /** Subscribe to an item the browse panel was shown (Steam then downloads it). */
  workshopSubscribe?(item: string): Promise<{ ok: true } | { ok: false; reason: SubscribeReason }>;
  /** A shown item's preview picture as a data: URL (fetched by the app from Steam's image hosts), or null. */
  workshopPreview?(item: string): Promise<string | null>;
}

// ---- the browse panel (WorkshopBrowser.tsx) ----

export type BrowseSort = 'popular' | 'newest' | 'trending' | 'subscribed';
export const BROWSE_SORTS: { id: BrowseSort; label: string }[] = [
  { id: 'popular', label: 'Most popular' },
  { id: 'newest', label: 'Newest' },
  { id: 'trending', label: 'Trending' },
  { id: 'subscribed', label: 'Subscribed' },
];
export interface BrowseQuery { sort: BrowseSort; tags?: string[]; page?: number }

/** One item from the browse panel's query: a stranger's words, cleaned by the app (desktop/workshop-browse.cjs). */
export interface BrowseItem {
  item: string;
  title: string;
  description?: string;
  tags: string[];
  /** a preview picture can be asked for (workshopPreview) */
  preview: boolean;
  subscribers?: number;
  upvotes?: number;
  downvotes?: number;
  /** seconds since 1970 */
  updated?: number;
  /** not out yet: the card wears the "Coming soon" ribbon and its button can't be pressed (no Subscribe, no Play). Only
   *  the Workshop preview sets it (workshopPreview.ts, its catalog's coming-soon items). */
  status?: 'coming_soon';
}
export type BrowseReason = 'bad-request' | 'no-steam' | 'busy' | 'failed';
export type SubscribeReason = 'bad-item' | 'not-listed' | 'no-steam' | 'busy' | 'failed';
export type BrowseResult =
  | { ok: true; sort: BrowseSort; tags: string[]; page: number; pages: number; total: number; items: BrowseItem[]; tagList: string[] }
  | { ok: false; reason: BrowseReason };

/** The words for a browse that failed. */
export function browseProblem(reason: BrowseReason | string): string {
  if (reason === 'no-steam') return 'Start Steam (signed in), then try again: the Workshop needs it.';
  if (reason === 'busy') return 'That was a lot of asking. Wait a few seconds, then try again.';
  return "Steam didn't answer. Try again in a moment, or open the Workshop in Steam.";
}

/** The words for a subscription that failed. */
export function subscribeProblem(reason: SubscribeReason | string): string {
  if (reason === 'no-steam') return 'Start Steam (signed in) to subscribe.';
  if (reason === 'busy') return 'Too many subscriptions at once. Wait a moment, then try again.';
  return "Steam didn't subscribe to it. Try again, or subscribe on its Workshop page.";
}

/** Whether the app can browse (the bridge has the panel's three functions). */
export function canBrowse(b: WorkshopBrowser | WorkshopBridge | null): b is WorkshopBrowser {
  return !!b && typeof b.workshopBrowse === 'function' && typeof b.workshopSubscribe === 'function' && typeof b.workshopPreview === 'function';
}
export type WorkshopBrowser = WorkshopBridge & Required<Pick<WorkshopBridge, 'workshopBrowse' | 'workshopSubscribe' | 'workshopPreview'>>;

/** What a browsed item's card says and does, from what this machine has of it (useWorkshop's list). */
export type BrowseCardState =
  | { kind: 'available' }
  | { kind: 'subscribing' }
  | { kind: 'queued' }
  | { kind: 'downloading'; progress?: number }
  | { kind: 'installed'; id: string }
  | { kind: 'invalid'; reason?: string }
  | { kind: 'soon' };

/** `soon`: the item isn't out yet (BrowseItem.status "coming_soon"): nothing to subscribe to or play. */
export function browseCardState(item: string, mine: WorkshopItem[], subscribing: boolean, soon = false): BrowseCardState {
  if (soon) return { kind: 'soon' };
  const it = mine.find((x) => x.item === item);
  if (!it) return subscribing ? { kind: 'subscribing' } : { kind: 'available' };
  if (it.state === 'installed') return { kind: 'installed', id: it.id };
  if (it.state === 'invalid') return { kind: 'invalid', reason: it.reason };
  if (it.state === 'downloading') return { kind: 'downloading', progress: it.progress };
  return { kind: 'queued' };
}

/** The card's button for that state. */
export function browseButton(st: BrowseCardState, together = false): { label: string; kind: 'gold' | 'glass'; disabled: boolean } {
  switch (st.kind) {
    case 'available': return { label: 'Subscribe', kind: 'gold', disabled: false };
    case 'subscribing': return { label: 'Subscribing…', kind: 'glass', disabled: true };
    case 'queued': return { label: 'Subscribed ✓', kind: 'glass', disabled: true };
    case 'downloading': return { label: typeof st.progress === 'number' ? `Downloading ${Math.floor(st.progress * 100)}%` : 'Downloading…', kind: 'glass', disabled: true };
    case 'installed': return together ? { label: 'Subscribed ✓', kind: 'glass', disabled: false } : { label: '▶ Play', kind: 'gold', disabled: false };
    case 'invalid': return { label: "Can't be played", kind: 'glass', disabled: true };
    case 'soon': return { label: 'Coming soon', kind: 'glass', disabled: true };
  }
}

/** A short line of a browsed item's numbers: "1,234 subscribers · 92% liked · updated 3 Dec 2026". */
export function browseStats(it: Pick<BrowseItem, 'subscribers' | 'upvotes' | 'downvotes' | 'updated'>, locale?: string): string {
  const parts: string[] = [];
  if (typeof it.subscribers === 'number') parts.push(`${it.subscribers.toLocaleString(locale)} ${it.subscribers === 1 ? 'subscriber' : 'subscribers'}`);
  const up = it.upvotes ?? 0, down = it.downvotes ?? 0;
  if (up + down > 0) parts.push(`${Math.round((up / (up + down)) * 100)}% liked`);
  if (typeof it.updated === 'number') {
    try { parts.push(`updated ${new Date(it.updated * 1000).toLocaleDateString(locale, { day: 'numeric', month: 'short', year: 'numeric' })}`); } catch { /* skip */ }
  }
  return parts.join(' · ');
}

/** The desktop app's Workshop bridge, or null (a browser, or an app without it). */
export function workshopBridge(): WorkshopBridge | null {
  const b = (globalThis as unknown as { adventureSteam?: Partial<WorkshopBridge> }).adventureSteam;
  return b && typeof b.workshopList === 'function' && typeof b.workshopUnsubscribe === 'function' && typeof b.workshopOpen === 'function'
    ? (b as WorkshopBridge) : null;
}

/** The bridge a lobby asks for a Workshop pick: the desktop app's, else the Workshop preview's (null on the public site). */
export function activeWorkshopBridge(): WorkshopBridge | null {
  return workshopBridge() ?? previewBridge();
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
  /** ask Steam again now (after a subscribe) */
  refresh(): void;
  /** the bridge, for the browse panel (null in a browser without the preview) */
  bridge: WorkshopBridge | null;
  /** the Workshop preview stands in (workshopPreview.ts): no real Workshop answered */
  preview: boolean;
}

/** The subscribed Workshop items, asked for while `active` (the Play page is open) and kept fresh by polling. */
export function useWorkshop(active: boolean): WorkshopView {
  const [real] = useState(workshopBridge);
  const [stand] = useState(previewBridge);
  const [usePreview, setUsePreview] = useState(!real && !!stand);
  const bridge: WorkshopBridge | null = usePreview ? stand : real;
  const [items, setItems] = useState<WorkshopItem[]>([]);
  const [ready, setReady] = useState(false);
  const [reason, setReason] = useState<string | undefined>();
  const itemsRef = useRef(items);
  itemsRef.current = items;
  const [nudge, setNudge] = useState(0);

  useEffect(() => {
    if ((!real && !stand) || !active) return;
    let live = true, timer = 0;
    const failed = (): WorkshopList => ({ ok: false, reason: 'failed' });
    // the real Workshop first, every time (Steam may start while the menu is open); the preview only if it doesn't answer
    const ask = async (): Promise<{ r: WorkshopList; preview: boolean }> => {
      if (real) {
        const r = await real.workshopList().catch(failed);
        if (r.ok === true || !stand) return { r, preview: false };
      }
      return { r: await stand!.workshopList().catch(failed), preview: true };
    };
    const poll = () => {
      ask().then(({ r, preview }) => {
        if (!live) return;
        setUsePreview(preview);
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
  }, [real, stand, active, nudge]);

  const unsubscribe = useCallback(async (item: string) => {
    if (!bridge) return false;
    const ok = await bridge.workshopUnsubscribe(item);
    if (ok) { setItems((prev) => prev.filter((x) => x.item !== item)); setNudge((n) => n + 1); }
    return ok;
  }, [bridge]);
  const open = useCallback((item: string | null, how: 'overlay' | 'steam') => (bridge ? bridge.workshopOpen(item, how) : Promise.resolve(false)), [bridge]);

  const refresh = useCallback(() => setNudge((n) => n + 1), []);

  return { present: !!bridge, ready, reason, items, unsubscribe, open, refresh, bridge, preview: usePreview };
}
