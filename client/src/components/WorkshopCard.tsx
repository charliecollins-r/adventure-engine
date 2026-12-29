/** What the Workshop tile says in a browser, where there is no Steam (docs/STEAM.md → Workshop). */
export const WORKSHOP_SOON = 'Steam Workshop adventures play in the desktop app: subscribe to one in Steam and it appears here as a card.';
/** What "Open in Steam" says while the Workshop preview stands in (client/src/workshopPreview.ts). */
export const WORKSHOP_PREVIEW_STEAM = "This is a preview of the Workshop: its pages in Steam (ratings, comments, reports) open once it goes live with our Steam release.";
/** What it says in the desktop app while Steam isn't running. */
export const WORKSHOP_NO_STEAM = 'Start Steam (signed in), then come back: the Workshop and your subscribed adventures need it.';

import { useEffect, useState } from 'react';
import { safeCoverSrc } from './AdventureCard';
import { DISPLAY } from './menuStyle';
import { canBrowse, type WorkshopBridge } from '../workshop';

/** How many Workshop covers the tile shows at most: a wall of three by three (three or fewer: one tall row). */
export const WS_THUMBS = 9;
/** One cover on the tile: a checked data: URL, and whether its item is coming soon (dimmed a touch, a gold corner). */
export interface WorkshopThumb { src: string; soon?: boolean }

/**
 * The first few Workshop items' covers for the tile (owner, Dec 28 2026: "make sure we have thumbnail for a few of our
 * workshop adventures"), asked through the same checked path the browse panel's cards use: the bridge's
 * `workshopPreview` (the desktop app fetches it from Steam's picture hosts and sniffs it; the Workshop preview reads it
 * from the item's folder and sniffs it, at most 1 MB) and kept only if it is a `data:image/...;base64` URL
 * (safeCoverSrc). Never a builder's URL. Most popular's first page, in its order; items without a preview are skipped.
 * None when the bridge can't browse or Steam doesn't answer: the tile keeps its placeholders.
 */
export async function workshopThumbs(bridge: WorkshopBridge | null, max = WS_THUMBS): Promise<WorkshopThumb[]> {
  if (!canBrowse(bridge)) return [];
  const r = await bridge.workshopBrowse({ sort: 'popular', page: 1 }).catch(() => null);
  if (!r || r.ok !== true) return [];
  const want = r.items.filter((it) => it.preview).slice(0, max);
  const pics = await Promise.all(want.map((it) => bridge.workshopPreview(it.item).catch(() => null)));
  const out: WorkshopThumb[] = [];
  pics.forEach((p, i) => {
    const src = safeCoverSrc(p);
    if (src) out.push(want[i].status === 'coming_soon' ? { src, soon: true } : { src });
  });
  return out;
}

/** The tile's covers while `active` (the Play page is open): asked again when the bridge changes or Steam comes up. */
export function useWorkshopThumbs(bridge: WorkshopBridge | null, active: boolean, ready: boolean): WorkshopThumb[] {
  const [thumbs, setThumbs] = useState<WorkshopThumb[]>([]);
  useEffect(() => {
    if (!active) return;
    let live = true;
    workshopThumbs(bridge).then((t) => { if (live) setThumbs(t); }, () => { if (live) setThumbs([]); });
    return () => { live = false; };
  }, [bridge, active, ready]);
  return thumbs;
}

/**
 * The Steam Workshop's place in the lobby's row of cards: a Steam-blue tile the size of an adventure card.
 *  - In the desktop app with Steam running (`mode` "ready"): Browse the Workshop opens the app's Workshop in the Steam
 *    overlay, and "Open in Steam" in Steam's own window (for when the overlay doesn't show over the game). The
 *    adventures subscribed there appear beside it as ordinary AdventureCards with a small Workshop badge.
 *  - Without Steam ("no-steam") or in a browser ("browser"): the button says why (never a dead click).
 *  - The Workshop preview ("preview", client/src/workshopPreview.ts): Browse opens the browse panel over the preview's
 *    catalog; there is no Steam window to open yet.
 * `thumbs` (useWorkshopThumbs: checked data: URLs only) puts the first items' covers on the tile: one row of tall
 * frames for up to three, a wall of three by three for more (one coming soon dimmed a touch, with the ribbon's gold
 * across its corner); without them it shows a grid of empty frames. Nothing on it animates.
 *
 * With `load` (the Play page alone, not with friends in) the tile keeps its size and splits (owner, Dec 29 2026: "split
 * 2/3 filled with steam workshop and a 1/3 separate button that will allow them to load their own adventure file"): the
 * Workshop in its top two thirds, and below it its own button to open an adventure file (a .zip package or a bare
 * adventure.json: AdventureLoader's file input, packageLoader.ts, the same checks as ever; a file dropped anywhere on
 * the page opens too, and the button lights while one is dragged over). It replaced the stand-alone bar under the row.
 */
export function WorkshopCard({ onBrowse, onOpenSteam, short, mode = 'browser', count = 0, thumbs = [], load }: {
  onBrowse: () => void; onOpenSteam?: () => void; short?: boolean; mode?: 'browser' | 'no-steam' | 'ready' | 'preview'; count?: number;
  thumbs?: WorkshopThumb[];
  load?: { onPick: () => void; busy?: string | null; dragging?: boolean };
}) {
  const pics = thumbs.flatMap((t) => { const src = safeCoverSrc(t?.src); return src ? [{ src, soon: !!t.soon }] : []; }).slice(0, WS_THUMBS);
  const ready = mode === 'ready';
  const line = ready || mode === 'preview' ? (count ? `${count} subscribed` : mode === 'preview' ? 'A preview: subscribe, then play' : 'Subscribe, then play here')
    : mode === 'no-steam' ? 'Steam is not running' : 'In the desktop app';
  const card = (
    <article data-workshop-card={mode} className="ae-card ae-ws" aria-label="Steam Workshop">
      <div className="ae-card-cover ae-ws-cover" data-ws-shelf={pics.length ? '' : undefined} onClick={onBrowse}>
        {pics.length ? (
          <div className={pics.length > 3 ? 'ae-ws-shelf ae-ws-wall' : 'ae-ws-shelf'} data-workshop-thumbs={pics.length} aria-hidden="true">
            {Array.from({ length: pics.length > 3 ? WS_THUMBS : 3 }, (_, i) => (pics[i]
              ? <span key={i} data-workshop-thumb={pics[i].soon ? 'soon' : ''} style={{ backgroundImage: `url("${pics[i].src}")` }} />
              : <span key={i} />))}
          </div>
        ) : (
          <div className="ae-ws-grid" aria-hidden="true">{Array.from({ length: 9 }, (_, i) => <span key={i} />)}</div>
        )}
        <div className="ae-card-cap">
          <div className="ae-ws-soon">{line}</div>
          <h2 className="ae-card-name">Steam Workshop</h2>
          <div className="ae-card-chips"><span className="ae-chip">Made by players</span></div>
        </div>
      </div>
      <div className="ae-card-foot">
        <button type="button" data-workshop-browse className="ae-ghost" style={{ flex: '1 1 auto', minWidth: 0 }} onClick={onBrowse}>
          {short ? 'Browse' : 'Browse the Workshop'}
        </button>
        {ready && onOpenSteam && (
          <button type="button" data-workshop-steam className="ae-ghost" style={{ flex: 'none' }} onClick={onOpenSteam}
            title="Open the Workshop in Steam's own window (if the overlay doesn't show over the game)">
            In Steam
          </button>
        )}
      </div>
    </article>
  );
  if (!load) return card;
  return (
    <div data-workshop-tile className="ae-ws-tile">
      {card}
      <button type="button" data-load-file className="ae-ws-load" data-dragging={load.dragging ? '' : undefined} disabled={!!load.busy}
        aria-label="Load an adventure file: a .zip package or an adventure.json" onClick={load.onPick}>
        <span className="ae-ws-load-icon" aria-hidden="true">+</span>
        <span className="ae-ws-load-name">{load.busy ? 'Opening…' : 'Load an adventure file'}</span>
        <span className="ae-ws-load-sub">{load.busy ? load.busy : load.dragging ? 'Let go to open it'
          : <>A .zip or an adventure.json someone sent you<span className="ae-ws-load-drop">, or drop it here</span></>}</span>
      </button>
    </div>
  );
}

export const WORKSHOP_CSS = `
.ae-ws { background: #0d1520; }
/* the split tile: the Workshop's two thirds over the load button's third, together the size of one adventure card */
.ae-ws-tile { display: flex; flex-direction: column; gap: 0.8em; min-width: 0; min-height: 0; }
.ae-ws-tile > .ae-ws { flex: 2 1 0; }
.ae-ws-tile .ae-ws-cover { min-height: 6em; }
.ae-ws-load { flex: 1 1 0; min-height: 6.4em; display: grid; align-content: center; justify-items: center; gap: 0.3em; padding: 0.9em 1.1em; box-sizing: border-box;
  border-radius: 1.05em; border: 1px solid rgba(242,200,107,0.24); color: #f6efe1; font: inherit; text-align: center; cursor: pointer;
  background: linear-gradient(180deg, rgba(30,23,15,0.82), rgba(16,12,8,0.9)); box-shadow: 0 0.6em 1.6em rgba(0,0,0,0.38), inset 0 1px 0 rgba(255,240,210,0.06);
  -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); transition: border-color 0.2s ease, background-color 0.2s ease, box-shadow 0.2s ease; }
.ae-ws-load:hover, .ae-ws-load:focus-visible, .ae-ws-load[data-dragging] { border-color: rgba(242,200,107,0.62); outline: none;
  box-shadow: 0 0.6em 1.6em rgba(0,0,0,0.38), inset 0 1px 0 rgba(255,240,210,0.08), 0 0 0 0.18em rgba(242,200,107,0.16); }
.ae-ws-load[data-dragging] { background: linear-gradient(180deg, rgba(52,39,20,0.88), rgba(24,18,10,0.92)); }
.ae-ws-load:disabled { cursor: progress; opacity: 0.85; }
.ae-ws-load-icon { display: grid; place-items: center; width: 1.9em; height: 1.9em; border-radius: 50%; border: 0.1em dashed rgba(242,200,107,0.7); color: #f2c86b; font-size: 1.05em; line-height: 1; }
.ae-ws-load-name { font-family: ${DISPLAY}; font-weight: 600; font-size: 1.08em; line-height: 1.15; color: #f2e6c8; }
.ae-ws-load-sub { font-size: 0.76em; line-height: 1.35; color: rgba(233,222,200,0.62); max-width: 17em; text-wrap: balance; }
@media (max-height: 640px) { .ae-ws-load-sub { display: none; } }
@media (hover: none), (pointer: coarse) { .ae-ws-load-drop { display: none; } }
@media (prefers-reduced-motion: reduce) { .ae-ws-load { transition: none; } }
.ae-ws-cover { background: radial-gradient(120% 80% at 80% 0%, rgba(102,192,244,0.35), transparent 60%), linear-gradient(160deg, #16263a, #0d1520); }
.ae-ws-cover::after { content: ''; position: absolute; inset: 0; pointer-events: none; background: linear-gradient(180deg, rgba(13,21,32,0) 25%, rgba(13,21,32,0.96) 72%); }
.ae-ws-grid { position: absolute; left: 1em; right: 1em; top: 1em; display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.5em; opacity: 0.55; }
.ae-ws-grid span { aspect-ratio: 4 / 3; border-radius: 0.5em; background: linear-gradient(135deg, rgba(255,255,255,0.14), rgba(255,255,255,0.03)); border: 1px solid rgba(255,255,255,0.08); }
.ae-ws-cover[data-ws-shelf]::after { background: linear-gradient(180deg, rgba(13,21,32,0) 55%, rgba(13,21,32,0.9) 74%, rgba(13,21,32,0.97) 84%); }
.ae-ws-shelf { position: absolute; left: 0.8em; right: 0.8em; top: 0.8em; bottom: max(24%, 6.4em); -webkit-mask-image: linear-gradient(180deg, #000 62%, transparent 96%); mask-image: linear-gradient(180deg, #000 62%, transparent 96%); display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.4em; }
.ae-ws-shelf span { border-radius: 0.45em; border: 1px solid rgba(102,192,244,0.28); background: linear-gradient(135deg, rgba(255,255,255,0.12), rgba(255,255,255,0.03)); background-size: auto 140%; background-position: 50% 6%; box-shadow: 0 0.35em 0.9em rgba(0,0,0,0.45); }
.ae-ws-shelf span[data-workshop-thumb] { position: relative; overflow: hidden; border-color: rgba(207,234,255,0.32); }
.ae-ws-shelf span[data-workshop-thumb="soon"]::before { content: ''; position: absolute; inset: 0; background: rgba(13,21,32,0.3); }
.ae-ws-wall { grid-template-rows: repeat(3, 1fr); bottom: max(23%, 6.2em); gap: 0.35em; -webkit-mask-image: linear-gradient(180deg, #000 80%, transparent 100%); mask-image: linear-gradient(180deg, #000 80%, transparent 100%); }
.ae-ws-cover[data-ws-shelf]:has(.ae-ws-wall)::after { background: linear-gradient(180deg, rgba(13,21,32,0) 70%, rgba(13,21,32,0.92) 82%, rgba(13,21,32,0.97) 90%); }
.ae-ws-wall span[data-workshop-thumb=""] { background-size: 135% auto; background-position: 50% 12%; }
.ae-ws-wall span { background-size: cover; background-position: 50% 42%; border-radius: 0.35em; box-shadow: 0 0.2em 0.5em rgba(0,0,0,0.4); }
.ae-ws-shelf span[data-workshop-thumb="soon"]::after { content: ''; position: absolute; top: 0.55em; right: -1.7em; width: 5em; height: 0.42em; transform: rotate(45deg); background: linear-gradient(90deg, #b8862e, #f2cf74, #b8862e); box-shadow: 0 1px 3px rgba(0,0,0,0.6); }
.ae-ws .ae-card-cap { z-index: 2; }
.ae-ws-soon { font-size: 0.74em; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #66c0f4; }
.ae-ws .ae-card-foot { background: #0d1520; }
.ae-ws .ae-ghost { border-color: rgba(102,192,244,0.4); color: #cfeaff; }
.ae-ws .ae-ghost:hover, .ae-ws .ae-ghost:focus-visible { border-color: #66c0f4; background: rgba(102,192,244,0.14); }
`;
