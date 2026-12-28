/**
 * The Steam Workshop browse panel (docs/STEAM.md → "The browse panel"): opened from the Workshop tile on the Play page
 * in the desktop app. Our own window onto Steam's Workshop for this app: Most popular, Newest, Trending and the player's
 * Subscribed, tag chips to narrow it, paging, and every item shown with the same AdventureCard as everywhere else (a
 * small Workshop badge). Subscribe → Steam downloads it (the card counts up) → Play. Ratings, comments and Report stay
 * on Steam's own page: each card's About has "Open in Steam", and the header opens the whole Workshop there.
 *
 * Everything an item says about itself is a stranger's: the desktop app has already cleaned it to plain words
 * (desktop/workshop-browse.cjs) and the preload checked it again; here it is only ever shown as text (React escapes
 * it). Its preview picture arrives as a data: URL fetched by the app from Steam's image hosts, and the card shows it
 * only if it is one (AdventureCard's safeCoverSrc).
 */
import { useCallback, useEffect, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from 'react';
import { AdventureCard, type CardWorkshop } from './AdventureCard';
import {
  BROWSE_SORTS, browseButton, browseCardState, browseProblem, browseStats, subscribeProblem, workshopStatus,
  type BrowseItem, type BrowseResult, type BrowseSort, type WorkshopBrowser as Bridge, type WorkshopItem,
} from '../workshop';

const PREVIEW_KEEP = 150; // previews kept while the panel is open (data: URLs, up to about 1 MB each)

export function WorkshopBrowser({ bridge, mine, together = false, preview = false, onClose, onPlay, onSubscribed, onOpenSteam, onOpenItem, initial }: {
  bridge: Bridge;
  /** this machine's subscribed items (useWorkshop's list): what each card's button says */
  mine: WorkshopItem[];
  /** friends in the lobby: an installed item isn't played from here (the host chooses it in the row) */
  together?: boolean;
  /** the Workshop preview stands in (client/src/workshopPreview.ts): said in the header, no Steam window to open */
  preview?: boolean;
  onClose: () => void;
  /** play an installed item (`ws-<item>`) */
  onPlay: (id: string) => void;
  /** a subscription went through: ask Steam for the list again now */
  onSubscribed: () => void;
  /** the whole Workshop in Steam (the overlay, else Steam's window) */
  onOpenSteam: () => void;
  /** one item's page in Steam: ratings, comments, Report */
  onOpenItem: (item: string) => void;
  /** the first answer and previews to show before Steam's comes (the panel's tests render it with no effects) */
  initial?: { result: BrowseResult; previews?: Record<string, string>; sort?: BrowseSort; tags?: string[] };
}) {
  const [sort, setSort] = useState<BrowseSort>(initial?.sort ?? 'popular');
  const [tags, setTags] = useState<string[]>(initial?.tags ?? []);
  const [page, setPage] = useState(1);
  const [result, setResult] = useState<BrowseResult | null>(initial?.result ?? null);
  const [loading, setLoading] = useState(!initial);
  const [tagList, setTagList] = useState<string[]>(() => (initial?.result.ok ? (initial.result as { tagList: string[] }).tagList : []));
  const [subscribing, setSubscribing] = useState<Set<string>>(() => new Set());
  const [note, setNote] = useState<string | null>(null);
  const [retry, setRetry] = useState(0);
  const [previews, setPreviews] = useState<Map<string, string>>(() => new Map(Object.entries(initial?.previews ?? {})));
  const asked = useRef(new Set<string>());
  const boxRef = useRef<HTMLDivElement>(null);
  const gridRef = useRef<HTMLDivElement>(null);
  const live = useRef(true);
  useEffect(() => { live.current = true; return () => { live.current = false; }; }, []);

  // one query at a time from here; an answer to an older query is dropped
  const req = useRef(0);
  useEffect(() => {
    const n = ++req.current;
    setLoading(true);
    bridge.workshopBrowse({ sort, tags: sort === 'subscribed' ? [] : tags, page }).then((r) => {
      if (!live.current || n !== req.current) return;
      setResult(r);
      setLoading(false);
      if (r.ok) { if (r.tagList.length) setTagList(r.tagList); gridRef.current?.scrollTo?.({ top: 0 }); }
    }, () => { if (live.current && n === req.current) { setResult({ ok: false, reason: 'failed' }); setLoading(false); } });
  }, [bridge, sort, tags, page, retry]);

  // the subscribed tab follows this machine's list: a new subscription shows there without a reload
  const mineKey = mine.map((x) => x.item).sort().join(',');
  const firstMine = useRef(true);
  useEffect(() => {
    if (firstMine.current) { firstMine.current = false; return; }
    if (sort === 'subscribed') setRetry((x) => x + 1);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [mineKey]);

  // a card's preview is asked for when it comes into view (the app fetches at most a few at a time)
  const wantPreview = useCallback((item: string) => {
    if (asked.current.has(item)) return;
    asked.current.add(item);
    void bridge.workshopPreview(item).then((url) => {
      if (!live.current || !url) return;
      setPreviews((prev) => {
        const next = new Map(prev);
        next.set(item, url);
        while (next.size > PREVIEW_KEEP) { const first = next.keys().next().value as string; next.delete(first); asked.current.delete(first); }
        return next;
      });
    }, () => {});
  }, [bridge]);
  const items = result && result.ok ? result.items : [];
  useEffect(() => {
    const grid = gridRef.current;
    if (!grid || !items.length) return;
    const want = (el: Element) => { const it = el.getAttribute('data-browse-item'); const x = items.find((y) => y.item === it); if (x?.preview) wantPreview(x.item); };
    if (typeof IntersectionObserver === 'undefined') { grid.querySelectorAll('[data-browse-item]').forEach(want); return; }
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) { want(e.target); io.unobserve(e.target); }
    }, { root: grid, rootMargin: '200px' });
    grid.querySelectorAll('[data-browse-item]').forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, [items, wantPreview]);

  // keys: Esc closes (an open About on a card takes its own Esc first), Tab stays inside the panel
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    requestAnimationFrame(() => boxRef.current?.querySelector<HTMLElement>('[role="tab"][aria-selected="true"]')?.focus());
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape' && !e.defaultPrevented) { e.preventDefault(); onClose(); } };
    window.addEventListener('keydown', onKey);
    return () => { window.removeEventListener('keydown', onKey); try { before?.focus?.(); } catch { /* gone */ } };
  }, [onClose]);
  const trapTab = (e: ReactKeyboardEvent) => {
    if (e.key !== 'Tab' || !boxRef.current) return;
    const all = Array.from(boxRef.current.querySelectorAll<HTMLElement>('button:not([disabled]), [href], [tabindex]:not([tabindex="-1"])')).filter((el) => el.offsetParent !== null);
    if (!all.length) return;
    const first = all[0], last = all[all.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  };
  const tabKeys = (e: ReactKeyboardEvent) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    const i = BROWSE_SORTS.findIndex((s) => s.id === sort);
    const next = BROWSE_SORTS[(i + (e.key === 'ArrowRight' ? 1 : BROWSE_SORTS.length - 1)) % BROWSE_SORTS.length];
    chooseSort(next.id);
    requestAnimationFrame(() => boxRef.current?.querySelector<HTMLElement>(`[data-browse-sort="${next.id}"]`)?.focus());
  };

  const chooseSort = (s: BrowseSort) => { if (s !== sort) { setSort(s); setPage(1); } };
  const toggleTag = (t: string) => { setTags((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : prev.length >= 5 ? prev : [...prev, t])); setPage(1); };

  const subscribe = (item: string) => {
    setNote(null);
    setSubscribing((prev) => new Set(prev).add(item));
    void bridge.workshopSubscribe(item).then((r) => {
      if (!live.current) return;
      if (r.ok) { onSubscribed(); return; }
      setSubscribing((prev) => { const n = new Set(prev); n.delete(item); return n; });
      setNote(subscribeProblem((r as { reason?: string }).reason ?? 'failed'));
    }, () => {
      if (!live.current) return;
      setSubscribing((prev) => { const n = new Set(prev); n.delete(item); return n; });
      setNote(subscribeProblem('failed'));
    });
  };

  const card = (it: BrowseItem) => {
    const soon = it.status === 'coming_soon';
    const st = browseCardState(it.item, mine, subscribing.has(it.item), soon);
    const btn = browseButton(st, together);
    const own = mine.find((x) => x.item === it.item);
    const ws: CardWorkshop = {
      state: st.kind === 'available' || st.kind === 'subscribing' || st.kind === 'soon' ? 'available' : st.kind,
      status: own ? workshopStatus(own) : undefined,
      progress: st.kind === 'downloading' ? st.progress : undefined,
      reason: st.kind === 'invalid' ? st.reason : undefined,
      stats: browseStats(it) || undefined,
      onOpenPage: () => onOpenItem(it.item),
    };
    const act = st.kind === 'available' ? () => subscribe(it.item)
      : st.kind === 'installed' ? (together ? onClose : () => onPlay(st.id)) : () => {};
    return (
      <div key={it.item} data-browse-item={it.item} data-browse-state={st.kind} data-browse-soon={soon || undefined} className="ae-wsb-cell">
        <AdventureCard
          a={{ id: `ws-${it.item}`, title: it.title, tagline: it.description, tags: it.tags.length ? it.tags : undefined, coverSrc: previews.get(it.item) ?? '',
            status: soon ? 'coming_soon' : undefined }}
          onPlay={act}
          action={{ label: btn.label, kind: btn.kind, disabled: btn.disabled, onClick: act,
            title: soon ? `${it.title} isn't out yet: it comes to the Workshop soon.` : undefined }}
          workshop={ws} />
      </div>
    );
  };

  const empty = sort === 'subscribed' ? "You haven't subscribed to any adventures yet. Subscribe to one here and it joins your Play page."
    : tags.length ? 'No adventures have all of these tags yet. Take one off to see more.'
    : 'No adventures here yet. Builders publish theirs from the Build page.';

  return (
    <div data-workshop-browser role="dialog" aria-modal="true" aria-label="Steam Workshop" className="ae-ui ae-wsb"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={boxRef} className="ae-wsb-box" onKeyDown={trapTab}>
        <div className="ae-wsb-head">
          <div className="ae-wsb-titles">
            <h2 className="ae-display ae-wsb-title">Steam Workshop</h2>
            <div className="ae-dim ae-wsb-sub" data-browse-preview={preview || undefined}>{preview
              ? 'A preview: the Workshop opens with our Steam release. Its first adventure is here already, with more coming soon: subscribe, and it joins your Play page.'
              : 'Adventures made by players. Subscribe, and Steam downloads it to your Play page.'}</div>
          </div>
          {!preview && <button type="button" data-browse-steam className="ae-ghost ae-wsb-steam" onClick={onOpenSteam}
            title="Steam's own Workshop page: ratings, comments, collections and reports">Open in Steam</button>}
          <button type="button" data-browse-close className="ae-round" aria-label="Close" onClick={onClose}>✕</button>
        </div>
        <div className="ae-wsb-controls">
          <div role="tablist" aria-label="Sort" className="ae-wsb-tabs" onKeyDown={tabKeys}>
            {BROWSE_SORTS.map((s) => (
              <button key={s.id} type="button" role="tab" aria-selected={sort === s.id} tabIndex={sort === s.id ? 0 : -1}
                data-browse-sort={s.id} className="ae-wsb-tab" onClick={() => chooseSort(s.id)}>{s.label}</button>
            ))}
          </div>
          {sort !== 'subscribed' && tagList.length > 0 && (
            <div className="ae-wsb-tags" role="group" aria-label="Only adventures with these tags">
              {tagList.map((t) => (
                <button key={t} type="button" data-browse-tag={t} aria-pressed={tags.includes(t)} className="ae-chip ae-wsb-tag"
                  disabled={!tags.includes(t) && tags.length >= 5} onClick={() => toggleTag(t)}>{tags.includes(t) ? `✓ ${t}` : t}</button>
              ))}
              {tags.length > 0 && <button type="button" data-browse-clear className="ae-wsb-clear" onClick={() => { setTags([]); setPage(1); }}>Clear</button>}
            </div>
          )}
        </div>
        {note && <div data-browse-note role="status" className="ae-wsb-note">{note}</div>}
        <div ref={gridRef} className="ae-wsb-body" aria-busy={loading || undefined}>
          {result === null ? (
            <div data-browse-status="loading" className="ae-wsb-msg" role="status">Asking Steam…</div>
          ) : !result.ok ? (
            <div data-browse-status="error" className="ae-wsb-msg" role="alert">
              <span>{browseProblem((result as { reason?: string }).reason ?? 'failed')}</span>
              <button type="button" data-browse-retry className="ae-ghost" onClick={() => setRetry((x) => x + 1)}>Try again</button>
            </div>
          ) : items.length === 0 ? (
            <div data-browse-status="empty" className="ae-wsb-msg" role="status">{empty}</div>
          ) : (
            <div data-browse-grid className="ae-wsb-grid" data-loading={loading || undefined}>{items.map(card)}</div>
          )}
        </div>
        {result && result.ok && result.pages > 1 && (
          <div data-browse-pager className="ae-wsb-pager">
            <button type="button" data-browse-prev className="ae-ghost" disabled={page <= 1 || loading} onClick={() => setPage((p) => Math.max(1, p - 1))}>‹ Previous</button>
            <span data-browse-page className="ae-dim">Page {result.page} of {result.pages}</span>
            <button type="button" data-browse-next className="ae-ghost" disabled={page >= result.pages || loading} onClick={() => setPage((p) => p + 1)}>Next ›</button>
          </div>
        )}
      </div>
    </div>
  );
}

export const WORKSHOP_BROWSER_CSS = `
.ae-wsb { position: fixed; inset: 0; z-index: 55; display: flex; box-sizing: border-box; padding: clamp(10px, 2.4vw, 32px);
  background: radial-gradient(120% 80% at 80% 0%, rgba(102,192,244,0.16), transparent 60%), rgba(6,10,16,0.9);
  -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); }
.ae-wsb-box { width: min(1500px, 100%); margin: 0 auto; min-height: 0; display: flex; flex-direction: column; gap: 0.8em; }
.ae-wsb-head, .ae-wsb-controls, .ae-wsb-note, .ae-wsb-pager { flex: none; }
.ae-wsb-head { display: flex; align-items: center; gap: 0.8em; flex-wrap: wrap; }
.ae-wsb-titles { flex: 1 1 20em; min-width: 0; display: grid; gap: 0.15em; }
.ae-wsb-title { margin: 0; font-size: clamp(22px, 2.6vw, 34px); color: #eaf6ff; }
.ae-wsb-sub { font-size: 14px; }
.ae-wsb .ae-ghost { border-color: rgba(102,192,244,0.4); color: #cfeaff; }
.ae-wsb .ae-ghost:hover:not(:disabled), .ae-wsb .ae-ghost:focus-visible { border-color: #66c0f4; background: rgba(102,192,244,0.14); }
.ae-wsb-controls { display: flex; flex-wrap: wrap; align-items: center; gap: 0.6em 1em; }
.ae-wsb-tabs { display: inline-flex; gap: 0.25em; padding: 0.25em; border-radius: 999px; background: rgba(255,255,255,0.06); box-shadow: inset 0 0 0 1px rgba(102,192,244,0.22); }
.ae-wsb-tab { font-family: inherit; font-weight: 600; font-size: 14px; line-height: 1.2; color: #cfe3f2; background: transparent; border: 0; border-radius: 999px; padding: 0.5em 1.05em; cursor: pointer; white-space: nowrap; }
.ae-wsb-tab[aria-selected="true"] { background: #66c0f4; color: #0b1724; }
.ae-wsb-tab:focus-visible, .ae-wsb-tag:focus-visible, .ae-wsb-clear:focus-visible { outline: 2px solid #9fd8ff; outline-offset: 2px; }
.ae-wsb-tags { display: flex; flex-wrap: wrap; gap: 0.35em; align-items: center; min-width: 0; }
.ae-wsb-tag { font-size: 13px; cursor: pointer; border: 1px solid rgba(102,192,244,0.3); background: rgba(102,192,244,0.08); color: #d8eefc; }
.ae-wsb-tag[aria-pressed="true"] { background: rgba(102,192,244,0.32); border-color: #66c0f4; color: #fff; }
.ae-wsb-tag:disabled { opacity: 0.45; cursor: default; }
.ae-wsb-clear { font-family: inherit; font-weight: 600; font-size: 13px; line-height: 1.2; color: #9fd8ff; background: none; border: 0; cursor: pointer; text-decoration: underline; padding: 0.3em 0.4em; }
.ae-wsb-note { font-size: 14px; color: #ffd9c4; }
.ae-wsb-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; margin-inline: -0.8em; padding: 0.9em 0.8em 1.2em; }
.ae-wsb-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(15.5em, 100%), 1fr)); grid-auto-rows: 21em; gap: 1.2em; font-size: 14px; }
.ae-wsb-grid[data-loading] { opacity: 0.55; }
.ae-wsb-cell { display: flex; min-width: 0; min-height: 0; }
.ae-wsb-cell > .ae-card { flex: 1 1 auto; }
.ae-wsb-msg { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.9em; min-height: 12em; text-align: center; font-size: 15px; color: #cfe3f2; padding: 1em; }
.ae-wsb-pager { display: flex; align-items: center; justify-content: center; gap: 1em; flex-wrap: wrap; }
/* a short window (a landscape phone): one row of controls that scrolls sideways, smaller cards */
@media (max-height: 520px) {
  .ae-wsb { padding: 8px 12px; }
  .ae-wsb-box { gap: 0.45em; }
  .ae-wsb-sub { display: none; }
  .ae-wsb-title { font-size: 20px; }
  .ae-wsb-controls { flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; padding: 2px; }
  .ae-wsb-controls::-webkit-scrollbar { display: none; }
  .ae-wsb-tags { flex-wrap: nowrap; }
  .ae-wsb-tag { white-space: nowrap; }
  .ae-wsb-tab { padding: 0.4em 0.85em; font-size: 13px; }
  .ae-wsb-grid { grid-auto-rows: 15.5em; font-size: 12px; gap: 0.9em; }
  .ae-wsb-body { padding-top: 0.6em; }
}
@media (max-width: 560px) { .ae-wsb-steam { order: 3; } }
@media (prefers-reduced-motion: reduce) { .ae-wsb, .ae-wsb * { transition: none !important; animation: none !important; } }
`;
