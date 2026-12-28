/** What the Workshop tile says in a browser, where there is no Steam (docs/STEAM.md → Workshop). */
export const WORKSHOP_SOON = 'Steam Workshop adventures play in the desktop app: subscribe to one in Steam and it appears here as a card.';
/** What "Open in Steam" says while the Workshop preview stands in (client/src/workshopPreview.ts). */
export const WORKSHOP_PREVIEW_STEAM = "This is a preview of the Workshop: its pages in Steam (ratings, comments, reports) open once it goes live with our Steam release.";
/** What it says in the desktop app while Steam isn't running. */
export const WORKSHOP_NO_STEAM = 'Start Steam (signed in), then come back: the Workshop and your subscribed adventures need it.';

/**
 * The Steam Workshop's place in the lobby's row of cards: a Steam-blue tile the size of an adventure card.
 *  - In the desktop app with Steam running (`mode` "ready"): Browse the Workshop opens the app's Workshop in the Steam
 *    overlay, and "Open in Steam" in Steam's own window (for when the overlay doesn't show over the game). The
 *    adventures subscribed there appear beside it as ordinary AdventureCards with a small Workshop badge.
 *  - Without Steam ("no-steam") or in a browser ("browser"): the button says why (never a dead click).
 *  - The Workshop preview ("preview", client/src/workshopPreview.ts): Browse opens the browse panel over the preview's
 *    one item; there is no Steam window to open yet.
 */
export function WorkshopCard({ onBrowse, onOpenSteam, short, mode = 'browser', count = 0 }: {
  onBrowse: () => void; onOpenSteam?: () => void; short?: boolean; mode?: 'browser' | 'no-steam' | 'ready' | 'preview'; count?: number;
}) {
  const ready = mode === 'ready';
  const line = ready || mode === 'preview' ? (count ? `${count} subscribed` : mode === 'preview' ? 'A preview: subscribe, then play' : 'Subscribe, then play here')
    : mode === 'no-steam' ? 'Steam is not running' : 'In the desktop app';
  return (
    <article data-workshop-card={mode} className="ae-card ae-ws" aria-label="Steam Workshop">
      <div className="ae-card-cover ae-ws-cover" onClick={onBrowse}>
        <div className="ae-ws-grid" aria-hidden="true">{Array.from({ length: 9 }, (_, i) => <span key={i} />)}</div>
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
}

export const WORKSHOP_CSS = `
.ae-ws { background: #0d1520; }
.ae-ws-cover { background: radial-gradient(120% 80% at 80% 0%, rgba(102,192,244,0.35), transparent 60%), linear-gradient(160deg, #16263a, #0d1520); }
.ae-ws-cover::after { content: ''; position: absolute; inset: 0; pointer-events: none; background: linear-gradient(180deg, rgba(13,21,32,0) 25%, rgba(13,21,32,0.96) 72%); }
.ae-ws-grid { position: absolute; left: 1em; right: 1em; top: 1em; display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.5em; opacity: 0.55; }
.ae-ws-grid span { aspect-ratio: 4 / 3; border-radius: 0.5em; background: linear-gradient(135deg, rgba(255,255,255,0.14), rgba(255,255,255,0.03)); border: 1px solid rgba(255,255,255,0.08); }
.ae-ws .ae-card-cap { z-index: 2; }
.ae-ws-soon { font-size: 0.74em; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #66c0f4; }
.ae-ws .ae-card-foot { background: #0d1520; }
.ae-ws .ae-ghost { border-color: rgba(102,192,244,0.4); color: #cfeaff; }
.ae-ws .ae-ghost:hover, .ae-ws .ae-ghost:focus-visible { border-color: #66c0f4; background: rgba(102,192,244,0.14); }
`;
