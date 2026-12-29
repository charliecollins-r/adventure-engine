/**
 * Cursors: every cursor set (cursorSets.ts) with a preview of each of its cursors, which one this player wears, and
 * for a set the player doesn't own, the way to get it (the desktop app opens its store page in the Steam overlay; a
 * browser says it is in the desktop app). The menu's Cursors pill and the game's ☰ → Cursors open the same panel.
 *
 * Also the Supporter Pack's banner on the Play page (SupporterBanner, hidden while SUPPORTER_BANNER_ON is false). Both are cosmetic: a set changes how the
 * pointer looks, never what a click does.
 */
import { useEffect, useRef, useState, useSyncExternalStore, type CSSProperties } from 'react';
import { CURSOR_KINDS, CURSOR_SETS, PRODUCTS, canWear, setsOf, type CursorKind } from '../cursorSets';
import { cursorSet } from '../cursors';
import { buyProduct, chooseCursorSet, getCursorChoice, subscribeCursorChoice, type CursorChoice } from '../cursorChoice';
import { MENU_CSS } from './menuStyle';

const KIND_WORD: Record<CursorKind, string> = { look: 'Look', move: 'Walk', hand: 'Hand', talk: 'Talk', use: 'Use an item' };

export function useCursorChoice(): CursorChoice {
  return useSyncExternalStore(subscribeCursorChoice, getCursorChoice, getCursorChoice);
}

/** The words and the button for getting a product, as things stand: in the desktop app, on sale or not, Steam up or not. */
export function storeState(c: CursorChoice, product: string): { can: boolean; label: string; note?: string } {
  if (c.owned.has(product)) return { can: false, label: 'Owned' };
  if (!c.present) return { can: false, label: 'In the desktop app', note: `The ${PRODUCTS[product]?.name ?? 'pack'} is sold on Steam: get it in the Adventure Engine desktop app.` };
  if (c.reason && !c.forSale.size) return { can: false, label: 'Steam is not running', note: 'Start Steam, then come back here to get it.' };
  if (!c.forSale.has(product)) return { can: false, label: 'Coming soon', note: 'It isn’t on sale on Steam yet.' };
  return { can: true, label: `Get the ${PRODUCTS[product]?.name ?? 'pack'}` };
}

/** One set's cursors in a row, at the size the game draws them (2x), on a dark and a light strip. */
export function CursorRow({ id, size = 34, labels = false, light = false }: { id: string; size?: number; labels?: boolean; light?: boolean }) {
  const set = cursorSet(id);
  return (
    <div data-cursor-row={id} style={{ display: 'flex', gap: size * 0.3, alignItems: 'flex-end', flexWrap: 'wrap',
      ...(light ? { background: 'linear-gradient(180deg, #efe6cf, #d8c9a5)', borderRadius: 8, padding: '6px 8px' } : {}) }}>
      {CURSOR_KINDS.map((k) => (
        <span key={k} style={{ display: 'grid', justifyItems: 'center', gap: 3 }}>
          <img data-cursor-preview={k} src={set.icons[k]} alt={labels ? '' : `${KIND_WORD[k]} cursor`} width={size} height={size}
            style={{ imageRendering: 'pixelated', display: 'block' }} />
          {labels && <span style={{ fontSize: 11, color: light ? '#3a2c14' : '#b7ab97', fontWeight: 600 }}>{KIND_WORD[k]}</span>}
        </span>
      ))}
    </div>
  );
}

/** The Cursors panel: a dialog over the menu or the game. Esc or ✕ closes it; it keeps the keys while open. */
export function CursorPanel({ onClose }: { onClose: () => void }) {
  const c = useCursorChoice();
  const closeRef = useRef<HTMLButtonElement>(null);
  const [opening, setOpening] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    closeRef.current?.focus();
    // the panel has the keys: Esc closes it, and nothing reaches the menu or the game underneath while it is open
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); onClose(); return; }
      if (e.key !== 'Tab' && e.key !== 'Enter' && e.key !== ' ') e.stopPropagation();
    };
    window.addEventListener('keydown', onKey, true);
    return () => { window.removeEventListener('keydown', onKey, true); try { before?.focus?.(); } catch { /* gone */ } };
  }, [onClose]);

  const get = async (product: string) => {
    setOpening(product); setNote(null);
    const ok = await buyProduct(product, 'overlay');
    setOpening(null);
    setNote(ok ? 'The store page is open in the Steam overlay (Shift+Tab). The set unlocks here as soon as Steam says it is yours.'
      : "Steam couldn't open the store page. Is the Steam overlay on? (Steam → Settings → In Game)");
  };

  return (
    <div data-cursor-panel role="dialog" aria-modal="true" aria-label="Cursors" className="ae-ui" style={panel.back}
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <style>{MENU_CSS}</style>
      <div className="ae-glass" style={panel.box}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <h2 className="ae-display" style={{ margin: 0, flex: 1, fontSize: 30 }}>Cursors</h2>
          <button ref={closeRef} data-cursor-panel-close className="ae-round" aria-label="Close" onClick={onClose}>✕</button>
        </div>
        <p className="ae-dim" style={{ margin: 0, fontSize: 14, lineHeight: 1.5 }}>
          How your pointer looks, on your screen and to friends in a game together. Every set has the same shapes and
          click points, and none changes how a game plays.
        </p>
        <div style={{ display: 'grid', gap: 12 }}>
          {CURSOR_SETS.map((s) => {
            const wearing = c.worn === s.id;
            const mayWear = canWear(s.id, c.owned);
            const st = s.product ? storeState(c, s.product) : null;
            return (
              <div key={s.id} data-cursor-set={s.id} data-wearing={wearing ? '' : undefined} data-owned={mayWear ? '' : undefined}
                style={{ ...panel.card, borderColor: wearing ? 'rgba(242,200,107,0.75)' : 'rgba(255,240,210,0.14)' }}>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 10, flexWrap: 'wrap' }}>
                  <span className="ae-display" style={{ fontSize: 21 }}>{s.name}</span>
                  {s.product && <span className="ae-chip" data-have={mayWear ? '' : undefined}>{mayWear ? `${PRODUCTS[s.product]?.name} ✓` : `🔒 ${PRODUCTS[s.product]?.name}`}</span>}
                  <span style={{ flex: 1 }} />
                  {wearing ? (
                    <span data-cursor-wearing className="ae-chip" style={{ background: 'rgba(242,200,107,0.22)', color: '#ffe3a3' }}>Wearing</span>
                  ) : mayWear ? (
                    <button data-cursor-wear={s.id} className="ae-cta" style={{ fontSize: 14 }} onClick={() => chooseCursorSet(s.id)}>Wear</button>
                  ) : st && (
                    <button data-cursor-get={s.product} className={st.can ? 'ae-cta' : 'ae-ghost'} style={{ fontSize: 14 }} disabled={!st.can || opening === s.product}
                      onClick={() => s.product && get(s.product)}>{opening === s.product ? 'Opening Steam…' : st.label}</button>
                  )}
                </div>
                <div className="ae-dim" style={{ fontSize: 13.5, lineHeight: 1.45 }}>{s.blurb}</div>
                <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                  <CursorRow id={s.id} labels />
                  <CursorRow id={s.id} labels light />
                </div>
                {!mayWear && st?.note && <div data-cursor-store-note className="ae-dim" style={{ fontSize: 13 }}>{st.note}</div>}
              </div>
            );
          })}
        </div>
        {note && <div data-cursor-buy-note role="status" style={{ fontSize: 13.5, lineHeight: 1.45, color: '#f6efe1' }}>{note}</div>}
      </div>
    </div>
  );
}

const panel: Record<string, CSSProperties> = {
  back: { position: 'fixed', inset: 0, zIndex: 60, display: 'grid', placeItems: 'center', padding: 16, background: 'rgba(0,0,0,0.66)', boxSizing: 'border-box' },
  box: { width: 'min(640px, 100%)', maxHeight: '100%', overflowY: 'auto', boxSizing: 'border-box', display: 'grid', gap: 14, padding: '20px 22px 22px',
    borderRadius: 22, background: 'rgba(22,17,12,0.92)' },
  card: { display: 'grid', gap: 9, padding: '12px 14px 14px', borderRadius: 16, border: '1px solid', background: 'rgba(255,255,255,0.04)' },
};

const BANNER_KEY = 'ae.supporterBanner';

/**
 * The one switch for the Supporter Pack's banner at the top of the Play page. Off for early demos and first impressions
 * (owner, Dec 29 2026: "its cluttering the menu too much ... we'll add it back eventually"; "you can keep cursors and keep
 * the discovery of that within there ... i just meant the ad for them at the top"). Only the banner goes: the Cursors
 * panel, its Supporter Pack set and its way to get it, the store bridge and desktop/store.cjs stay as they are. Flip it
 * to true to bring the banner back.
 */
export const SUPPORTER_BANNER_ON: boolean = false;

/**
 * The Supporter Pack's strip at the top of the Play page: what it is, its cursors, and the way to get it (the
 * desktop app: the store page in the Steam overlay; a browser: where to get it). Once owned it is a small thanks with a
 * way to the Cursors panel. ✕ hides it for this session. It never blocks the lobby or the cards.
 */
export function SupporterBanner({ onCursors }: { onCursors: () => void }) {
  const c = useCursorChoice();
  const product = 'supporter-pack';
  const [hidden, setHidden] = useState(() => { try { return sessionStorage.getItem(BANNER_KEY) === 'hidden'; } catch { return false; } });
  const [opening, setOpening] = useState(false);
  const [note, setNote] = useState<string | null>(null);
  if (hidden || !PRODUCTS[product]) return null;
  const owned = c.owned.has(product);
  const st = storeState(c, product);
  const set = setsOf(product)[0];
  const hide = () => { setHidden(true); try { sessionStorage.setItem(BANNER_KEY, 'hidden'); } catch { /* this page only */ } };
  const get = async () => {
    setOpening(true); setNote(null);
    const ok = await buyProduct(product, 'overlay');
    setOpening(false);
    setNote(ok ? 'Opened in the Steam overlay. Your cursors unlock here once Steam says the pack is yours.' : "Steam couldn't open the store page.");
  };
  return (
    <div data-supporter-banner={owned ? 'owned' : st.can ? 'for-sale' : c.present ? 'unavailable' : 'browser'} className="ae-glass ae-supporter" role="region" aria-label="Supporter Pack">
      {set && <div className="ae-supporter-art" aria-hidden><CursorRow id={set.id} size={26} /></div>}
      {owned ? (
        <div className="ae-supporter-text" title={`Thank you for supporting Adventure Engine. ${set?.name ?? 'Your cursor set'} is yours: choose it under Cursors.`}>
          <b className="ae-display">Thank you for supporting Adventure Engine.</b>
          <span className="ae-dim"> {set?.name ?? 'Your cursor set'} is yours: choose it under Cursors.</span>
        </div>
      ) : (
        <div className="ae-supporter-text" title={`Support Adventure Engine with the Supporter Pack: ${set?.name ?? 'a cursor set'}, a pixel-art cursor for every verb, seen on your screen and your friends’. It changes the look, never the play.`}>
          <b className="ae-display">Support Adventure Engine</b>
          <span className="ae-dim"> with the Supporter Pack: {set?.name ?? 'a cursor set'}, a pixel-art cursor for every verb, seen on your screen and your friends’. It changes the look, never the play.</span>
          {(note || (!st.can && c.present && st.note)) && <span data-supporter-note className="ae-dim" style={{ display: 'block', marginTop: '0.2em', color: '#e9dec8' }}>{note || st.note}</span>}
        </div>
      )}
      <div className="ae-supporter-do">
        {owned ? (
          <button data-supporter-cursors className="ae-ghost" onClick={onCursors}>Cursors</button>
        ) : (
          <>
            <button data-supporter-get className={st.can ? 'ae-cta' : 'ae-ghost'} disabled={!st.can || opening} onClick={get}>{opening ? 'Opening Steam…' : st.label}</button>
            <button data-supporter-cursors className="ae-ghost" onClick={onCursors}>Preview</button>
          </>
        )}
        <button data-supporter-hide className="ae-round" aria-label="Hide for now" title="Hide for now" onClick={hide}>✕</button>
      </div>
    </div>
  );
}

/** The banner's layout, in the lobby's em (AdventureLoader renders it with the menu's CSS). */
export const SUPPORTER_CSS = `
.ae-supporter { display: flex; align-items: center; gap: 0.8em; padding: 0.3em 0.4em 0.3em 0.9em; border-radius: 999px; font-size: 0.86em; line-height: 1.3;
  width: 100%; max-width: 62em; min-width: 0;
  border-color: rgba(242,200,107,0.32); background: linear-gradient(90deg, rgba(60,44,18,0.62), rgba(22,17,12,0.58)); }
.ae-supporter-art { flex: none; }
/* beside Menu and four seats there is room for the cursor strip only on a wide screen */
@media (max-width: 1279px) { .ae-supporter-art { display: none; } }
/* one line in the lobby's top row: the long words are cut with an ellipsis (the whole sentence is the title) */
.ae-supporter-text { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ae-supporter-text [data-supporter-note] { display: inline !important; margin: 0 0 0 0.5em !important; }
.ae-supporter-text b { font-weight: 600; font-size: 1.12em; letter-spacing: -0.01em; }
.ae-supporter-do { display: flex; align-items: center; gap: 0.5em; flex: none; }
.ae-supporter-do .ae-cta, .ae-supporter-do .ae-ghost { font-size: 0.95em; padding: 0.4em 1em; }
@media (max-width: 760px), (max-height: 520px) {
  .ae-supporter { font-size: 0.8em; }
  .ae-supporter-art { display: none; }
}
`;
