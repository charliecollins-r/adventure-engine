/** What the Workshop tile's button says until the Workshop is wired in (docs/STEAM.md → Workshop). */
export const WORKSHOP_SOON = 'Steam Workshop is coming soon: adventures you subscribe to will appear here as cards.';

/**
 * The Steam Workshop's place in the lobby's row of cards, until it is wired in: a Steam-blue tile the size of an
 * adventure card, a faint grid of thumbnails to come, "Coming soon", and a button that says what is coming (never a
 * dead click). Later, the adventures a player subscribes to appear beside it as ordinary AdventureCards.
 */
export function WorkshopCard({ onBrowse, short }: { onBrowse: () => void; short?: boolean }) {
  return (
    <article data-workshop-card className="ae-card ae-ws" aria-label="Steam Workshop, coming soon">
      <div className="ae-card-cover ae-ws-cover" onClick={onBrowse}>
        <div className="ae-ws-grid" aria-hidden="true">{Array.from({ length: 9 }, (_, i) => <span key={i} />)}</div>
        <div className="ae-card-cap">
          <div className="ae-ws-soon">Coming soon</div>
          <h2 className="ae-card-name">Steam Workshop</h2>
          <div className="ae-card-chips"><span className="ae-chip">Made by players</span></div>
        </div>
      </div>
      <div className="ae-card-foot">
        <button type="button" data-workshop-browse className="ae-ghost" style={{ flex: '1 1 auto', minWidth: 0 }} onClick={onBrowse}>
          {short ? 'Browse' : 'Browse the Workshop'}
        </button>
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
