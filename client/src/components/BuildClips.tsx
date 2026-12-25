import { createPortal } from 'react-dom';
import { useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent as ReactKeyboardEvent } from 'react';
import { DISPLAY, UI, INK, DIM, GOLD } from './menuStyle';
import { Demo, DEMO_CSS } from './BuildDemos';
import { publicUrl } from '../publicUrl';

/**
 * The Build page's "See it in action" gallery, in the header's own four categories: every puzzle pattern, every working
 * condition and every working effect has a tile, then More (walking, floors, sprites, light, sound, cinematics, saves,
 * co-op…). tools/make-build-clips.mjs writes client/public/menu/clips/ and its index.json, and --check fails if one
 * of BuildMatrix's lists has no tile. A tile is small (its picture and its name, the game under it): a clip filmed live
 * in a game, a still, or an animated diagram (BuildDemos.tsx) drawn from the tile's data (on the small tile its thumbnail:
 * one picture, a pattern's glyph or the game's item icons, and a few big words; opened, the whole diagram); a few are marked
 * "Example" (written for the tile, no game uses them yet). A tile can have both, footage and a diagram (most puzzle
 * patterns: the moment filmed in a game, and the diagram that says how it works): the tile shows the footage, and opened,
 * a two-way switch shows "In the game" or "How it works". A click or Enter opens it in a modal: large, its one line,
 * the game and room, the JSON that makes it (read from that adventure.json) and its ADVENTURE_SCHEMA heading in the guide
 * reader (Esc closes and gives focus back to the tile, arrow keys step). The capability map (BuildMatrix.tsx) previews
 * the clips on hover of a chip or a block. Muted, looped, lazy: in the grid a tile plays while hovered or focused (a
 * diagram at rest shows all of itself), in the modal at once; under reduced motion the poster alone.
 */
export type Clip = {
  key: string; keys: string[]; title: string; what: string;
  adventure: string; showcase: string; room: string;
  webm?: string; mp4?: string; poster?: string;
  family?: string; kind?: 'clip' | 'still' | 'demo'; demo?: string; doc?: string | null;
  /** the feature's own name under a type's tile, or a pattern's number; `group`: a More tile's old family */
  sub?: string; group?: string; example?: boolean;
  /** the filmed moment a tile with its own diagram shows (a feature's key, or a pattern's p_<n>) */
  look?: string;
  snippet?: { text: string; from: string; note?: boolean };
  icons?: { id: string; name: string; src: string }[];
  data?: Record<string, unknown>;
};
type Family = { id: string; name: string };
type Gallery = { families: Family[]; tiles: Clip[] };

let loading: Promise<Gallery> | null = null;
/** The gallery's index, fetched once per page. Empty until it arrives, and if it can't (the gallery is optional). */
function useGallery(): Gallery {
  const [g, setG] = useState<Gallery>({ families: [], tiles: [] });
  useEffect(() => {
    let live = true;
    loading ??= fetch(publicUrl('/menu/clips/index.json')).then((r) => (r.ok ? r.json() : [])).catch(() => [])
      // the first index was a bare list of clips
      .then((j) => (Array.isArray(j) ? { families: [], tiles: j } : { families: j.families ?? [], tiles: j.tiles ?? [] }))
      // its file paths are root-relative (/menu/clips/…): under the build's base path on the Pages site
      .then((x: Gallery) => ({ ...x, tiles: x.tiles.map((t) => ({ ...t, poster: t.poster && publicUrl(t.poster), webm: t.webm && publicUrl(t.webm), mp4: t.mp4 && publicUrl(t.mp4), icons: t.icons?.map((ic) => ({ ...ic, src: publicUrl(ic.src) })) })) }));
    loading.then((x) => { if (live) setG(x); });
    return () => { live = false; };
  }, []);
  return g;
}

/** The filmed clips (for the capability map's previews). */
export function useClips(): Clip[] {
  const g = useGallery();
  return useMemo(() => g.tiles.filter((t) => (t.kind ?? 'clip') === 'clip' && t.webm), [g]);
}

/** The first clip that shows one of these keys (an effect, a condition, a JSON field), in the keys' order. */
export function clipFor(clips: Clip[], keys: string[]): Clip | undefined {
  for (const k of keys) { const c = clips.find((x) => x.keys.includes(k)); if (c) return c; }
  return undefined;
}

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Each clip fades in from black over its first 0.35 s (FADE in tools/make-build-clips.mjs). */
const CLIP_FADE = 0.4;

/** One clip: its poster, playing while `play` is true (never under reduced motion). */
export function ClipVideo({ clip, play, style }: { clip: Clip; play: boolean; style?: CSSProperties }) {
  const ref = useRef<HTMLVideoElement>(null);
  const still = reducedMotion();
  useEffect(() => {
    const v = ref.current; if (!v) return;
    if (play) {
      // start past the clip's fade in from black (its loop seam), so the poster gives way to a picture, not to black
      if (v.currentTime < CLIP_FADE) { try { v.currentTime = CLIP_FADE; } catch { /* not seekable yet: from the start */ } }
      v.play().catch(() => { /* autoplay refused: the poster stays */ });
    } else if (v.currentTime > 0) {
      // at rest the tile shows its poster again, never the frame it stopped on (it may be the fade out to black)
      v.pause();
      v.currentTime = 0;
      v.load();
    }
  }, [play, clip.key]);
  const box: CSSProperties = { display: 'block', width: '100%', aspectRatio: '16 / 9', objectFit: 'cover', background: '#0a0907', borderRadius: '4px', ...style };
  if (still || !clip.webm) return <img data-clip-poster={clip.key} src={clip.poster} alt={`${clip.title}, in ${clip.showcase}`} style={box} />;
  return (
    <video ref={ref} data-clip={clip.key} key={clip.key} muted loop playsInline preload="none" poster={clip.poster} aria-label={`${clip.title}, in ${clip.showcase}`} style={box}>
      <source src={clip.webm} type="video/webm" />
      <source src={clip.mp4} type="video/mp4" />
    </video>
  );
}

/** Footage (a clip or a still) and a diagram of its own: the diagram is a switch away when the tile is opened. */
export const hasDiagram = (t: Clip) => !!t.demo && (t.kind === 'clip' || t.kind === 'still');

/** Whatever shows the tile: its clip, its still, or its diagram. */
function Media({ t, play, big }: { t: Clip; play: boolean; big?: boolean }) {
  const kind = t.kind ?? 'clip';
  if (kind === 'demo') return <Demo tile={t} play={play} big={big} />;
  if (kind === 'still') return <img data-clip-still={t.key} src={t.poster} alt={`${t.title}, in ${t.showcase}`} loading={big ? 'eager' : 'lazy'} style={{ display: 'block', width: '100%', aspectRatio: '16 / 9', objectFit: 'cover', background: '#0a0907', borderRadius: '4px' }} />;
  return <ClipVideo clip={t} play={play} />;
}

// the four categories' colours, in the menu's warm key
const FAMILY_COLOR: Record<string, string> = { patterns: '#d9c79c', conditions: '#c3a8d6', effects: '#f0c95a', more: '#a9c7bd' };
/** Effects and conditions are named by their JSON type, in the code face. */
const isType = (t: Clip) => t.family === 'effects' || t.family === 'conditions';
const colorOf = (t: Clip) => FAMILY_COLOR[t.family ?? ''] ?? GOLD;
const KIND_LABEL: Record<string, string> = { clip: '▶ Filmed', still: '◼ Still', demo: '✦ Diagram' };
const kindLabel = (t: Clip) => (t.example ? '✎ Example' : KIND_LABEL[t.kind ?? 'clip']);
const docHref = (slug?: string | null) => (slug ? `/?docs=schema#${slug}` : '/?docs=builder');

/** A small tile: its picture and its name, the game under it. Hover or focus plays it; a click opens it. */
function Tile({ t, onOpen }: { t: Clip; onOpen: (t: Clip, el: HTMLElement) => void }) {
  const [hover, setHover] = useState(false);
  const c = colorOf(t);
  return (
    <button data-clip-tile={t.key} data-clip-effect={t.keys[0]} data-tile-kind={t.kind ?? 'clip'} data-family={t.family} data-example={t.example ? '' : undefined}
      className="bg-tile" style={{ ...s.tile, ['--fam' as string]: c }} onClick={(e) => onOpen(t, e.currentTarget)}
      onMouseEnter={() => setHover(true)} onMouseLeave={() => setHover(false)} onFocus={() => setHover(true)} onBlur={() => setHover(false)}
      title={`${t.title}: ${t.what}`} aria-label={`${t.title}${t.example ? ', an example' : `, in ${t.showcase}`}. Open it.`}>
      <div style={s.mediaBox}><Media t={t} play={hover} /></div>
      <div style={s.cap}>
        <span data-tile-name style={isType(t) ? s.nameCode : s.name}>{t.title}</span>
        <span style={{ ...s.game, ...(t.example ? { color: c, fontStyle: 'italic' } : null) }}>{t.example ? 'Example' : t.showcase}</span>
      </div>
    </button>
  );
}

/** A tile opened large: the clip playing, the whole snippet, the schema link. Esc closes, ← → step. */
function Opened({ t, list, families, onGo, onClose }: { t: Clip; list: Clip[]; families: Record<string, string>; onGo: (t: Clip) => void; onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);
  const i = list.findIndex((x) => x.key === t.key);
  const prev = list[(i - 1 + list.length) % list.length], next = list[(i + 1) % list.length];
  const both = hasDiagram(t);
  // footage first; "How it works" shows the tile's diagram in its place (each tile opens on its footage)
  const [how, setHow] = useState(false);
  useEffect(() => { setHow(false); }, [t.key]);
  useEffect(() => { closeRef.current?.focus(); }, []);
  const onKey = (e: ReactKeyboardEvent) => {
    if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); onClose(); return; }
    if (e.key === 'ArrowRight' && list.length > 1) { e.preventDefault(); onGo(next); }
    if (e.key === 'ArrowLeft' && list.length > 1) { e.preventDefault(); onGo(prev); }
    if (e.key === 'Tab') {   // keep the keyboard inside the dialog
      const f = Array.from(panelRef.current?.querySelectorAll<HTMLElement>('button, a[href]') ?? []);
      if (!f.length) return;
      const first = f[0], last = f[f.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); } else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  };
  const c = colorOf(t);
  return (
    <div data-tile-open={t.key} style={s.backdrop} onKeyDown={onKey} onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={panelRef} role="dialog" aria-modal="true" aria-labelledby="bg-open-title" className="ae-glass" style={{ ...s.panel, borderColor: `${c}66` }}>
        <div style={s.openMedia}>
          {both && (
            <div data-open-show role="group" aria-label="Show" style={s.seg}>
              <button className="bg-seg" data-open-show-game aria-pressed={!how} onClick={() => setHow(false)} style={{ ...s.segBtn, ['--fam' as string]: c }}>▶ In the game</button>
              <button className="bg-seg" data-open-show-how aria-pressed={how} onClick={() => setHow(true)} style={{ ...s.segBtn, ['--fam' as string]: c }}>✦ How it works</button>
            </div>
          )}
          {both && how ? <div data-open-diagram><Demo tile={t} play big /></div> : <Media t={t} play big />}
          <div style={s.openNav}>
            <button className="ae-round" data-open-prev aria-label={`Previous: ${prev.title}`} onClick={() => onGo(prev)}>‹</button>
            <span style={s.openCount}>{i + 1} of {list.length}</span>
            <button className="ae-round" data-open-next aria-label={`Next: ${next.title}`} onClick={() => onGo(next)}>›</button>
          </div>
        </div>
        <div style={s.openText}>
          <div style={s.openTop}>
            <span style={{ ...s.openFamily, color: c }}>{families[t.family ?? ''] ?? ''} · {kindLabel(t)}</span>
            <button ref={closeRef} className="ae-round" data-open-close aria-label="Close" onClick={onClose}>✕</button>
          </div>
          <h3 id="bg-open-title" style={isType(t) ? { ...s.openTitle, fontFamily: MONO, fontSize: '25px' } : s.openTitle}>{t.title}</h3>
          {t.sub && t.sub !== t.what && <div data-open-sub style={s.openSub}>{t.sub}</div>}
          <p style={s.openWhat}>{t.what}</p>
          <div style={s.keyRow}>{t.keys.map((k) => <code key={k} style={{ ...s.code, borderColor: `${c}88` }}>{k}</code>)}</div>
          <div style={s.openWhere}>{t.example ? 'An example, written for this tile: no game uses it yet' : `${t.kind === 'demo' ? 'Drawn from' : t.kind === 'still' ? 'Seen in' : 'Filmed in'} ${t.kind === 'demo' ? t.snippet?.from : `${t.showcase} · ${t.room}`}`}</div>
          {t.snippet && (
            <>
              <div style={s.snipHead}>{t.example ? 'In adventure.json, it would read' : t.snippet.note ? 'In adventure.json, for example' : 'The JSON that makes it'}
                {/* footage from one place, JSON from another (a game-wide list, or a sibling moment): say where the JSON is */}
                {!t.example && !t.snippet.note && t.kind !== 'demo' && t.snippet.from !== `${t.showcase} · ${t.room}` ? `, from ${t.snippet.from}` : ''}</div>
              <pre data-open-snippet style={s.snipFull}>{t.snippet.text}</pre>
            </>
          )}
          <a data-open-doc className="ae-ghost" style={s.docLink} href={docHref(t.doc)} target="_blank" rel="noopener">{t.doc ? 'Read it in the schema guide ↗' : 'Read the builder\'s guide ↗'}</a>
        </div>
      </div>
    </div>
  );
}

/** The "See it in action" tab: every tile in the header's four categories, with a filter and a search. It scrolls
 *  inside its tab. */
export function SeeItInAction({ zoom = 1 }: { zoom?: number }) {
  const { families, tiles } = useGallery();
  const [family, setFamily] = useState('all');
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState<Clip | null>(null);
  const opener = useRef<HTMLElement | null>(null);
  const q = query.trim().toLowerCase();
  const shown = useMemo(() => tiles.filter((t) => (family === 'all' || t.family === family)
    && (!q || [t.title, t.what, t.sub ?? '', t.group ?? '', t.showcase, t.room, ...t.keys].some((x) => x.toLowerCase().includes(q)))), [tiles, family, q]);
  const names = useMemo(() => Object.fromEntries(families.map((f) => [f.id, f.name])), [families]);
  const fams = families.length ? families : [{ id: '', name: '' }];
  const games = new Set(tiles.filter((t) => !t.example).map((t) => t.showcase)).size;
  const count = (id: string) => tiles.filter((t) => t.family === id).length;
  const close = () => { setOpen(null); opener.current?.focus(); };

  return (
    <div data-see-it style={{ ...s.outer, zoom } as CSSProperties}>
      <style>{CSS}{DEMO_CSS}</style>
      <div style={s.intro}>
        <span style={s.kicker}>See it in action</span>
        <span style={s.lead}>{tiles.length ? `Every puzzle pattern, condition and effect, and ${count('more')} more, shown in our ${games} games. Open a tile for its JSON.` : 'Each building block, shown in our games.'}</span>
      </div>
      <div data-gallery-filter style={s.filterRow} role="toolbar" aria-label="Show a category">
        <button className="bg-fam" aria-pressed={family === 'all'} data-family-filter="all" onClick={() => setFamily('all')} style={{ ...s.fam, ['--fam' as string]: GOLD }}>All <span style={s.famN}>{tiles.length}</span></button>
        {families.map((f) => (
          <button key={f.id} className="bg-fam" aria-pressed={family === f.id} data-family-filter={f.id} onClick={() => setFamily(f.id)} style={{ ...s.fam, ['--fam' as string]: FAMILY_COLOR[f.id] ?? GOLD }}>
            {f.name} <span style={s.famN}>{count(f.id)}</span>
          </button>
        ))}
        <input data-gallery-search type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search: patrol, voice, cat…" aria-label="Search the gallery" style={s.search} />
      </div>
      {tiles.length === 0 && <div style={s.lead}>The gallery is on its way: it is made by tools/make-build-clips.mjs.</div>}
      {tiles.length > 0 && shown.length === 0 && <div data-gallery-empty style={s.lead}>Nothing matches “{query}”. Try a feature's name, like keypad or meter.</div>}
      {fams.map((f) => {
        const group = families.length ? shown.filter((t) => t.family === f.id) : shown;
        if (!group.length) return null;
        return (
          <section key={f.id || 'all'} data-gallery-family={f.id} style={s.section}>
            {families.length > 0 && (
              <h3 style={{ ...s.famHead, color: FAMILY_COLOR[f.id] ?? GOLD }}>
                <span style={{ ...s.famBar, background: FAMILY_COLOR[f.id] ?? GOLD }} />{f.name}<span data-family-count style={s.famCount}>{group.length}</span>
              </h3>
            )}
            <div data-clip-grid style={s.grid}>
              {group.map((t) => <Tile key={t.key} t={t} onOpen={(x, el) => { opener.current = el; setOpen(x); }} />)}
            </div>
          </section>
        );
      })}
      {/* over the whole page, outside the tab's zoom */}
      {open && createPortal(<Opened t={open} list={shown.length ? shown : tiles} families={names} onGo={setOpen} onClose={close} />, document.body)}
    </div>
  );
}

const MONO = 'ui-monospace, Menlo, monospace';
const CSS = `
.bg-tile { all: unset; box-sizing: border-box; cursor: pointer; transition: transform 0.16s ease, border-color 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease; }
.bg-tile:hover, .bg-tile:focus-visible { transform: translateY(-2px); border-color: var(--fam) !important; box-shadow: 0 10px 28px rgba(0,0,0,0.45), 0 0 0 1px var(--fam); background-color: rgba(30,24,16,0.86) !important; }
.bg-tile:focus-visible { outline: 2px solid #fff1c8; outline-offset: 2px; }
.bg-fam { cursor: pointer; transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease; }
.bg-fam:hover, .bg-fam:focus-visible { border-color: var(--fam) !important; color: ${INK} !important; outline: none; }
.bg-fam[aria-pressed="true"] { background: var(--fam) !important; border-color: var(--fam) !important; color: #1a1208 !important; }
.bg-seg { cursor: pointer; transition: background-color 0.2s ease, color 0.2s ease; }
.bg-seg:hover, .bg-seg:focus-visible { color: ${INK} !important; outline: none; box-shadow: inset 0 0 0 1px var(--fam); }
.bg-seg[aria-pressed="true"] { background: var(--fam) !important; color: #1a1208 !important; }
[data-gallery-search]:focus { outline: none; border-color: ${GOLD} !important; }
[data-tile-open] { animation: bg-in 0.18s ease-out; }
@keyframes bg-in { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .bg-tile, .bg-fam, .bg-seg { transition: none; } .bg-tile:hover, .bg-tile:focus-visible { transform: none; } [data-tile-open] { animation: none; } }
@media (max-width: 760px) { [data-tile-open] [role="dialog"] { flex-direction: column !important; max-height: calc(100% - 16px) !important; overflow-y: auto !important; } [data-tile-open] [role="dialog"] > div { flex: none !important; width: 100% !important; } }
`;
const s: Record<string, CSSProperties> = {
  outer: { display: 'flex', flexDirection: 'column', gap: '14px', padding: '4px 2px 24px', fontFamily: UI, color: INK },
  intro: { display: 'flex', alignItems: 'baseline', gap: '6px 14px', flexWrap: 'wrap' },
  kicker: { fontFamily: DISPLAY, fontWeight: 700, fontSize: '26px', color: '#f0d27a', letterSpacing: '-0.01em' },
  lead: { fontSize: '15px', color: '#e2d6b8', lineHeight: 1.45 },
  filterRow: { display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' },
  fam: { fontFamily: UI, fontSize: '13px', fontWeight: 600, color: '#e2d6b8', background: 'rgba(10,8,5,0.6)', border: '1px solid rgba(255,240,210,0.2)', borderRadius: '999px', padding: '5px 12px', display: 'inline-flex', alignItems: 'center', gap: '6px' },
  famN: { fontSize: '11px', fontWeight: 700, opacity: 0.7 },
  search: { marginLeft: 'auto', minWidth: 0, flex: '0 1 240px', fontFamily: UI, fontSize: '13.5px', color: INK, background: 'rgba(10,8,5,0.7)', border: '1px solid rgba(255,240,210,0.22)', borderRadius: '999px', padding: '6px 14px' },
  section: { display: 'flex', flexDirection: 'column', gap: '10px' },
  famHead: { display: 'flex', alignItems: 'center', gap: '9px', margin: '6px 0 0', fontFamily: UI, fontSize: '12px', fontWeight: 700, letterSpacing: '2px', textTransform: 'uppercase' },
  famBar: { width: '3px', height: '13px', borderRadius: '2px' },
  famCount: { fontSize: '11px', fontWeight: 700, opacity: 0.65, letterSpacing: '1px' },
  // small tiles: about seven across on a laptop, two on a phone
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(150px, calc(50% - 5px)), 1fr))', gap: '10px' },
  tile: { display: 'flex', flexDirection: 'column', gap: '5px', padding: '5px', background: 'rgba(10,8,5,0.78)', border: '1px solid rgba(201,165,90,0.28)', borderRadius: '7px', textAlign: 'left', color: INK, fontFamily: UI, minWidth: 0 },
  mediaBox: { position: 'relative' },
  cap: { display: 'flex', flexDirection: 'column', gap: '1px', padding: '0 3px 2px', minWidth: 0 },
  name: { fontFamily: UI, fontWeight: 600, fontSize: '12.5px', color: '#f4e6c0', lineHeight: 1.25, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
  nameCode: { fontFamily: MONO, fontWeight: 600, fontSize: '11.5px', color: '#f4e6c0', lineHeight: 1.35, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
  game: { fontSize: '10.5px', color: '#9a8a68', lineHeight: 1.3, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
  code: { fontFamily: MONO, fontSize: '11.5px', color: '#f0e2b8', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(201,165,90,0.4)', borderRadius: '4px', padding: '1px 6px' },
  openSub: { marginTop: '-4px', fontFamily: DISPLAY, fontSize: '17px', color: '#e8d6a8' },
  backdrop: { position: 'fixed', inset: 0, zIndex: 60, fontFamily: UI, color: INK, display: 'grid', placeItems: 'center', padding: '16px', background: 'rgba(4,3,2,0.78)', boxSizing: 'border-box' },
  panel: { display: 'flex', gap: '20px', width: 'min(1240px, 100%)', maxHeight: 'calc(100vh - 32px)', boxSizing: 'border-box', padding: '18px', borderRadius: '16px', border: '1px solid', background: 'rgba(18,14,9,0.94)', overflow: 'hidden' },
  openMedia: { flex: '1.45 1 0', minWidth: 0, display: 'flex', flexDirection: 'column', gap: '10px', justifyContent: 'center' },
  seg: { alignSelf: 'center', display: 'inline-flex', padding: '3px', gap: '3px', borderRadius: '999px', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(255,240,210,0.16)' },
  segBtn: { all: 'unset', boxSizing: 'border-box', fontFamily: UI, fontSize: '13px', fontWeight: 600, color: '#d8caa8', padding: '5px 14px', borderRadius: '999px' },
  openNav: { display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '12px' },
  openCount: { fontSize: '12.5px', color: DIM },
  openText: { flex: '1 1 0', minWidth: 0, display: 'flex', flexDirection: 'column', gap: '10px', overflowY: 'auto' },
  openTop: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' },
  openFamily: { fontSize: '12px', fontWeight: 700, letterSpacing: '1.5px', textTransform: 'uppercase' },
  openTitle: { margin: 0, fontFamily: DISPLAY, fontWeight: 700, fontSize: '28px', lineHeight: 1.1, color: '#f8eed6' },
  openWhat: { margin: 0, fontSize: '15px', lineHeight: 1.5, color: '#e2d6b8' },
  keyRow: { display: 'flex', flexWrap: 'wrap', gap: '5px' },
  openWhere: { fontSize: '12px', fontWeight: 600, letterSpacing: '1px', textTransform: 'uppercase', color: '#a8987a' },
  snipHead: { fontSize: '11.5px', fontWeight: 600, color: DIM, marginBottom: '-4px' },
  snipFull: { margin: 0, fontFamily: MONO, fontSize: '12px', lineHeight: 1.45, color: '#efe2bf', background: 'rgba(0,0,0,0.5)', border: '1px solid rgba(255,240,210,0.12)', borderRadius: '8px', padding: '10px 12px', overflow: 'auto', maxHeight: '46vh', whiteSpace: 'pre' },
  docLink: { alignSelf: 'flex-start', fontSize: '13.5px' },
};
