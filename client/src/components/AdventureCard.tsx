import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { resolveAsset } from '../engine/assetResolver';
import { DIM, DISPLAY, GOLD, INK, UI, tiltHandlers } from './menuStyle';

const cardTilt = tiltHandlers(7);
import { secretsEverFound } from '../saves';

/**
 * The one way an adventure is shown, everywhere (CLAUDE.md: "One adventure card, everywhere"). Every adventure gets
 * the same card, the same size and the same layout, driven only by its adventure metadata: the cover painting edge to
 * edge with the title, one line: its spoiler-free tagline, else the maker line (makerLine) and small chips on a dark fade (the
 * play time, then metadata.tags as many as fit, then "+N"; coloured by family), and under it the action pill (Play, or
 * Continue from a save; Code when there are passwords) and a round "i". "i" opens About over the card itself (the
 * tagline, description, difficulty, play time, points, made_stats, made_note, made_prompt, credits, every tag), so cards
 * stay the same size. A Showcase adventure only gets a small badge. In a lobby the card takes an `action` in place of
 * Play (Choose, Suggest), a gold ring when `selected`, a player's `tag` and a "You have it" chip. Community and Steam
 * Workshop adventures use exactly this card.
 * `AdventureChip` is the same design in miniature, for lists inside other things (the menu's play door).
 */
export interface AdventureInfo {
  id: string;
  title: string;
  description?: string;
  tagline?: string;
  /** metadata.cover, or the first view's background_file */
  cover?: string;
  /** a picture to show as the cover as it is, in place of `cover`: only a data: URL of a PNG, JPEG, GIF or WebP (the
   *  Workshop browse panel's preview, fetched by the desktop app from Steam's image hosts); anything else is ignored */
  coverSrc?: string;
  /** metadata.cover_video: the cover's live loop (paths in the order to try), played over it on hover or focus */
  coverVideo?: string[];
  /** metadata.cover_focus: the cover's subject, % of its height from the top, kept in view when the card crops it */
  coverFocus?: number;
  /** metadata.made_by: who made it, in the maker's words ("an AI agent, plus some human love") */
  madeBy?: string;
  /** metadata.author: the maker line when there is no made_by */
  author?: string;
  madeStats?: { n: string; label: string }[];
  madeStatsTitle?: string;
  madeNote?: string;
  madePrompt?: string;
  credits?: string;
  showcase?: boolean;
  /** metadata.highlight: a short badge in the card's badge corner ("First community adventure"); read only for the
   *  adventures that ship in adventures/manifest.json, never from a package or a Workshop item */
  highlight?: string;
  /** metadata.tags: "theme: prison break", "feature: day loop", "style: VGA pixel art", or a plain tag */
  tags?: string[];
  /** metadata.rooms, else counted from the views (those without back_label); kept, not shown on the card */
  rooms?: number | string;
  /** setting.max_score: the points there are to earn */
  points?: number;
  /** setting.secrets: how many there are (unset with secrets_reveal "none"); About says how many this computer has found */
  secrets?: number;
  rating?: number;
  playTime?: string;
  /** metadata.status: "under_construction" puts a ribbon on the cover and a notice before Play */
  status?: string;
  /** metadata.status_note: what is playable so far */
  statusNote?: string;
  /** setting.passwords: the codes that start it at a later point (the card offers "Code" when there are any) */
  passwords?: { id: string; title: string; code: string }[];
  loading?: boolean;
  error?: string;
}


/** Who made it, one line in the same place on every card: metadata.made_by ("Made by …"), else metadata.author
 *  ("By …"), else nothing claimed. Never the showcases' line on someone else's adventure. */
export function makerLine(a?: AdventureInfo): string {
  const by = a?.madeBy?.trim();
  if (by) return /^made\b/i.test(by) ? by : `Made by ${by}`;
  const author = a?.author?.trim();
  // "builder" is new-adventure.mjs's placeholder, not a name
  if (author && !/^(ai-generated|builder)$/i.test(author)) return `By ${author}`;
  return 'Made with Adventure Engine';
}

/** metadata.status: an adventure still being built. */
export function underConstruction(a?: { status?: string }): boolean {
  return a?.status === 'under_construction';
}
/** What the menu says about an adventure still being built: only that, never what is missing (owner, Dec 21 2026:
 *  "just don't give any detail"). `metadata.status_note` stays in the JSON for builders and is not shown. */
export const UC_LABEL = 'Still being built';
/** A Workshop item not out yet (the Workshop preview's coming-soon items, owner, Dec 28 2026: "mark them with a banner
 *  saying coming soon"): the same ribbon, saying COMING_SOON; its button can't be pressed. */
export const COMING_SOON = 'Coming soon';
export function comingSoon(a?: { status?: string }): boolean {
  return a?.status === 'coming_soon';
}
export function statusNote(a: AdventureInfo): string {
  return comingSoon(a) ? COMING_SOON : UC_LABEL;
}

/** The amber caps label (UC_TAG) saying only "Still being built", for the About panel and the lobby's chip; the card's
 *  cover carries the corner ribbon (ConstructionBadge). Never a note of what is missing. */
const UC_TAG: CSSProperties = {
  fontFamily: UI, fontSize: '10px', fontWeight: 700, letterSpacing: '0.06em', textTransform: 'uppercase', color: '#1a1408', background: '#e8b53a',
  borderRadius: '999px', padding: '2px 8px', whiteSpace: 'nowrap', flexShrink: 0,
};

/** The cover's corner ribbon: "Still being built" on a gold sign band across the top-right corner, the painting dimmed
 *  under it (owner, Dec 22 2026: "much more pronounced in the menus", replacing round 8's small pill). Sized in the card's
 *  em, so it reads the same on the three-across carousel, a phone and the lobby; it never takes the cover's click. */
function ConstructionBadge({ a }: { a: AdventureInfo }) {
  return (
    <div data-card-construction className="ae-uc-ribbon" role="note" aria-label={statusNote(a)}>
      <span className="ae-uc-band" aria-hidden="true">{statusNote(a)}</span>
    </div>
  );
}

/** Shown before an under-construction adventure starts from the menu: Play anyway (Enter) or Back (Escape). */
export function ConstructionNotice({ a, onPlay, onBack }: { a: AdventureInfo; onPlay: () => void; onBack: () => void }) {
  const playRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { playRef.current?.focus(); }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); onBack(); }
      else if (e.key === 'Enter' && (e.target as HTMLElement)?.tagName !== 'BUTTON') { e.preventDefault(); e.stopImmediatePropagation(); onPlay(); }
    };
    // capture, so the menu's own Enter/Escape shortcuts never see these keys while the notice is up
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [onPlay, onBack]);
  const img = coverUrl(a);
  return (
    <div data-construction-notice={a.id} className="ae-ui" role="dialog" aria-modal="true" aria-label={`${a.title} is still being built`} style={s.noticeBack}
      onClick={(e) => { if (e.target === e.currentTarget) onBack(); }}>
      <div style={s.noticeBox}>
        <div style={{ ...s.noticeArt, backgroundImage: img ? `url("${img}")` : undefined }}>
          <div style={s.noticeArtShade} />
        </div>
        <div style={s.noticeBody}>
          <div><span style={UC_TAG}>{UC_LABEL}</span></div>
          <div style={s.noticeTitle}>{a.title}</div>
          <div style={s.noticeActions}>
            <button data-construction-back onClick={onBack} className="ae-ghost">‹ Back</button>
            <button ref={playRef} data-construction-play onClick={onPlay} className="ae-cta" style={{ flex: 1 }}>▶ Play anyway</button>
          </div>
        </div>
      </div>
    </div>
  );
}

/** A data: URL the card may put in its cover's CSS: one of four picture types, plain base64 (nothing that could end
 *  the url("…") it sits in). */
const COVER_DATA = /^data:image\/(?:png|jpeg|gif|webp);base64,[A-Za-z0-9+/]+={0,2}$/;
export function safeCoverSrc(v: unknown): string | undefined {
  return typeof v === 'string' && v.length <= 1_500_000 && COVER_DATA.test(v) ? v : undefined;
}

function coverUrl(a: AdventureInfo): string | undefined {
  if (a.coverSrc !== undefined) return safeCoverSrc(a.coverSrc);
  return a.cover ? resolveAsset(a.id, a.cover) : undefined;
}

/** metadata.cover_focus as a percentage (0-100), or undefined when it is missing or not a finite number. */
export function coverFocus(v: unknown): number | undefined {
  return typeof v === 'number' && Number.isFinite(v) ? Math.max(0, Math.min(100, v)) : undefined;
}

/** metadata.cover_video as a list (it may be one path or several). */
export function coverVideos(v: unknown): string[] | undefined {
  const list = (Array.isArray(v) ? v : [v]).filter((x): x is string => typeof x === 'string' && x.trim() !== '');
  return list.length ? list : undefined;
}

const VIDEO_TYPE: Record<string, string> = { webm: 'video/webm', mp4: 'video/mp4', m4v: 'video/mp4', ogv: 'video/ogg', mov: 'video/quicktime' };

function prefersReducedMotion(): boolean {
  try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; }
}

/**
 * The cover come alive (metadata.cover_video): a muted loop laid exactly over the still, inside the same art layer,
 * so it gets the same framing, filter and push-in. Nothing is fetched until the card is first hovered or focused
 * (`awake`); it fades in only once frames are actually playing, and pauses and fades back out when `live` ends.
 * Players who prefer reduced motion never get it.
 */
function CoverVideo({ a, live }: { a: AdventureInfo; live: boolean }) {
  const ref = useRef<HTMLVideoElement>(null);
  const [awake, setAwake] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [reduced] = useState(prefersReducedMotion);
  const files = a.coverVideo;
  useEffect(() => { if (live && !reduced) setAwake(true); }, [live, reduced]);
  useEffect(() => {
    const v = ref.current;
    if (!v) return;
    if (live) { v.play().catch(() => setPlaying(false)); }
    else { v.pause(); setPlaying(false); }
  }, [live, awake]);
  if (!files || reduced || !awake) return null;
  return (
    <video ref={ref} data-card-video muted loop playsInline preload="auto" aria-hidden="true" tabIndex={-1}
      onPlaying={() => { if (live) setPlaying(true); }} onPause={() => setPlaying(false)} onError={() => setPlaying(false)}
      style={{ ...s.video, ...(a.coverFocus !== undefined ? { objectPosition: `50% ${a.coverFocus}%` } : null), opacity: playing && live ? 1 : 0 }}>
      {files.map((f) => <source key={f} src={resolveAsset(a.id, f)} type={VIDEO_TYPE[f.split('.').pop()!.toLowerCase()]} />)}
    </video>
  );
}

function Stars({ rating, size = 12 }: { rating: number; size?: number }) {
  return (
    <span data-stars aria-hidden style={{ display: 'flex', maxWidth: `${size * 10}px`, fontSize: `${size}px`, lineHeight: 1, overflow: 'hidden' }}>
      {Array.from({ length: 10 }, (_, i) => <span key={i} style={{ flex: '1 1 0', minWidth: 0, textAlign: 'center', color: i < rating ? GOLD : 'rgba(240,210,122,0.2)' }}>★</span>)}
    </span>
  );
}

// No Showcase badge (owner, Dec 17 2026: "they're all basically showcases"); only a shipped adventure the owner
// highlights carries one (metadata.highlight; none of the five shipped adventures has one since Dec 27 2026: Wren, which
// had "First community adventure", is off the menu until its author publishes it on the Workshop)
function Badge({ highlight }: { showcase?: boolean; highlight?: string }) {
  const text = highlight?.trim().slice(0, 32);
  return text ? <span data-card-badge data-card-highlight style={s.badge} title={text}>★ {text}</span> : null;
}

/** A tag's family (ADVENTURE_SCHEMA → Tags) picks its chip's colour; the prefix itself is not shown. */
const TAG_FAMILIES: Record<string, { label: string; color: string; bg: string }> = {
  theme: { label: 'Theme', color: '#ffe4a6', bg: 'rgba(242,200,107,0.18)' },
  feature: { label: 'Feature', color: '#bdeee4', bg: 'rgba(120,200,185,0.18)' },
  style: { label: 'Style', color: '#ddd0fb', bg: 'rgba(180,150,240,0.2)' },
};
const PLAIN_TAG = { label: 'Tag', color: INK, bg: 'rgba(255,255,255,0.13)' };

/** "feature: day loop" → { family: "feature", text: "day loop" }; a plain or unknown-family tag keeps its words. */
export function parseTag(tag: string): { family: string | null; text: string } {
  const m = /^\s*([a-z]+)\s*:\s*(.+?)\s*$/i.exec(tag);
  if (m && TAG_FAMILIES[m[1].toLowerCase()]) return { family: m[1].toLowerCase(), text: m[2] };
  return { family: null, text: tag.trim() };
}

/** metadata.tags, kept to non-empty strings. */
export function cardTags(v: unknown): string[] | undefined {
  const list = Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string' && x.trim() !== '') : [];
  return list.length ? list : undefined;
}

/** "sci-fi horror" → "Sci-fi horror": a chip reads as a label. */
const cap = (t: string) => (t ? t.charAt(0).toUpperCase() + t.slice(1) : t);

function TagChip({ tag, measure }: { tag: string; measure?: boolean }) {
  const { family, text } = parseTag(tag);
  const f = (family && TAG_FAMILIES[family]) || PLAIN_TAG;
  const label = family ? `${f.label}: ${text}` : text;
  const style = { ...s.tag, color: f.color, background: f.bg };
  if (measure) return <span className="ae-chip" style={style}>{cap(text)}</span>;
  return <span data-card-tag={family ?? 'plain'} role="listitem" title={label} aria-label={label} className="ae-chip" style={style}>{cap(text)}</span>;
}

/** The card's one line of tags: as many chips as fit, then "+N" for the rest (all of them are in About). Measured, so
 *  a count is never clipped out of sight (round 2: two cards hid their "+N" and showed different numbers of chips). */
function TagRow({ tags }: { tags?: string[] }) {
  const row = useRef<HTMLDivElement>(null);
  const ruler = useRef<HTMLDivElement>(null);
  const list = tags ?? [];
  const [fit, setFit] = useState(list.length);
  useEffect(() => {
    const el = row.current, r = ruler.current;
    if (!el || !r) return;
    // the ruler holds every chip, unseen, at its natural width: as many as fit go in the row, then "+N" right after them
    const measure = () => {
      const widths = (Array.from(r.children) as HTMLElement[]).map((c) => c.offsetWidth);
      const room = el.clientWidth;
      const em = parseFloat(getComputedStyle(el).fontSize) || 14;
      const gap = 0.35 * em, more = 2.4 * em;
      let used = 0, n = 0;
      for (let i = 0; i < widths.length; i++) {
        const need = used + (n ? gap : 0) + widths[i];
        const last = i === widths.length - 1;
        if (need + (last ? 0 : gap + more) > room) break;
        used = need; n++;
      }
      setFit(n);
    };
    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, [tags]);
  const hidden = list.length - fit;
  return (
    <div ref={row} data-card-tags style={s.tagLine} role="list" aria-label="Tags"
      title={hidden ? list.map((x) => parseTag(x).text).join(' · ') : undefined}>
      <div ref={ruler} data-tag-ruler aria-hidden="true" style={s.tagRuler}>{list.map((x) => <TagChip key={x} tag={x} measure />)}</div>
      {list.slice(0, fit).map((x) => <TagChip key={x} tag={x} />)}
      {hidden > 0 && <span data-card-tags-more style={s.tagMore}>+{hidden}</span>}
    </div>
  );
}

/**
 * A Steam Workshop adventure's extras on its card (client/src/workshop.ts): a small "Workshop" badge in the Showcase
 * badge's place, its download shown on the cover while it isn't playable yet, why it can't be played, and in About its
 * Open in Steam (its Workshop page) and Unsubscribe (asked twice). Everything else is the same card.
 */
export interface CardWorkshop {
  /** 'available': on the Workshop, not subscribed (the browse panel) */
  state: 'installed' | 'downloading' | 'queued' | 'invalid' | 'available';
  /** the words for a card that isn't playable yet ("Downloading 45%") */
  status?: string;
  /** 0..1 while downloading */
  progress?: number;
  /** why it can't be played */
  reason?: string;
  needsUpdate?: boolean;
  /** a line of its Workshop numbers in About (the browse panel: subscribers, liked, updated) */
  stats?: string;
  /** absent: no Unsubscribe (an item not subscribed) */
  onUnsubscribe?: () => void;
  onOpenPage: () => void;
}

/** The button a lobby puts on a card in place of Play (Choose, ✓ Chosen, Suggest …). */
export interface CardAction { label: string; kind: 'gold' | 'glass'; onClick: () => void; disabled?: boolean; title?: string }

export function AdventureCard({ a, busy, loading, onPlay, onCode, onContinue, finished, badge = true, action, selected, tag, haveIt, workshop }: {
  a: AdventureInfo; busy?: boolean; loading?: boolean;
  /** unused since the Showcase badge was dropped (Dec 17 2026); kept so callers need no change */
  badge?: boolean;
  onPlay: () => void;
  /** "Enter a code" (setting.passwords): shown when the adventure has codes */
  onCode?: () => void;
  /** Continue from the newest save (saves.ts): shown when there is one; Play then reads "New game" */
  onContinue?: () => void;
  /** the player has won it (saves.lastFinish): the button says Play again and Points shows the best score */
  finished?: { best: number; max?: number };
  /** the lobby's button in place of Play (Choose, Suggest …); the cover then does it too */
  action?: CardAction;
  /** the lobby's pick: a gold ring and a lift */
  selected?: boolean;
  /** a player's badge at the top left, in their colour ("Sam likes this") */
  tag?: { slot: number; text: string; colour: string; initial: string };
  /** this computer has the adventure (a guest's lobby): a green chip */
  haveIt?: boolean;
  /** a Steam Workshop adventure: its badge, download and Unsubscribe */
  workshop?: CardWorkshop;
}) {
  const [open, setOpen] = useState(false);
  const [sure, setSure] = useState(false); // Unsubscribe asks twice
  useEffect(() => { if (!open) setSure(false); }, [open]);
  const [hover, setHover] = useState(false);
  const [focused, setFocused] = useState(false);
  // a touch screen has no hover: the first tap on a cover with a live loop previews it, the next one plays
  const [preview, setPreview] = useState(false);
  const closeRef = useRef<HTMLButtonElement>(null);
  const toggleRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { if (open) closeRef.current?.focus(); }, [open]);
  // the About panel scrolls inside the card: fade its bottom edge while more is below, so a cut-off line reads as "scroll"
  const panelRef = useRef<HTMLDivElement>(null);
  const [more, setMore] = useState(false);
  const measureMore = () => { const el = panelRef.current; setMore(!!el && el.scrollHeight - el.scrollTop - el.clientHeight > 4); };
  useEffect(() => {
    if (!open) return;
    measureMore();
    const el = panelRef.current;
    if (!el || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(measureMore); ro.observe(el);
    return () => ro.disconnect();
  }, [open]);
  const unavailable = !!a.loading || !!a.error;
  const disabled = unavailable || !!busy;
  const actDisabled = unavailable || !!action?.disabled;
  const rating = a.rating != null ? Math.max(0, Math.min(10, Math.round(a.rating))) : null;
  const img = coverUrl(a);
  const building = underConstruction(a) || comingSoon(a);
  const close = () => { setOpen(false); toggleRef.current?.focus(); };
  const primary = action ? action.onClick : (onContinue ?? onPlay);
  // the badge corner (Workshop, highlight): on a card still being built the ribbon holds the top-right corner, so the
  // badge moves to the left column under who suggested it
  const corner = workshop ? <span data-card-badge data-card-workshop style={s.wsBadge} title="From the Steam Workshop">Workshop</span>
    : <Badge showcase={a.showcase && badge} highlight={a.highlight} />;
  const coverClick = (e?: { nativeEvent?: Event }) => {
    const touch = (e?.nativeEvent as PointerEvent | undefined)?.pointerType === 'touch' || (typeof window !== 'undefined' && !!window.matchMedia?.('(hover: none)').matches);
    if (touch && a.coverVideo?.length && !preview && !prefersReducedMotion()) { setPreview(true); return; }
    if (action ? !actDisabled : !disabled) primary();
  };

  const glance: { key: string; label: string; value: ReactNode; title?: string; hot?: boolean }[] = [
    { key: 'difficulty', label: 'Difficulty', hot: true, title: rating != null ? `Difficulty ${rating} out of 10` : 'Difficulty not rated',
      value: rating != null ? <span style={{ display: 'grid', gap: '3px' }}><span style={s.hot}>{rating}<span style={s.hotOf}>/10</span></span><Stars rating={rating} size={10} /></span> : '—' },
    { key: 'time', label: 'Play time', value: a.playTime ?? '—', title: 'How long a first play takes' },
    finished
      ? { key: 'points', label: 'Your best', value: a.points || finished.max ? `${finished.best}/${a.points || finished.max}` : '✓', title: 'You finished it: your best score' }
      : { key: 'points', label: 'Points', value: a.points ? `${a.points}` : '—', title: a.points ? `${a.points} points to earn` : 'No score' },
  ];
  const waiting = workshop && (workshop.state === 'downloading' || workshop.state === 'queued' || workshop.state === 'invalid');
  const playLabel = loading ? 'Loading…' : waiting ? (workshop.state === 'invalid' ? 'Unavailable' : 'Downloading…')
    : a.error ? 'Unavailable' : a.loading ? '…' : onContinue ? '▶ Continue' : finished ? '▶ Play again' : '▶ Play';

  return (
    <article data-adventure-card={a.id} data-showcase-card={a.showcase ? '' : undefined} data-under-construction={building ? '' : undefined}
      data-selected={selected ? '' : undefined} className="ae-card"
      data-card-live={hover || focused || preview ? '' : undefined}
      onPointerEnter={(e) => { if (e.pointerType !== 'touch') setHover(true); }} onPointerLeave={(e) => { setHover(false); cardTilt.onPointerLeave(e); }}
      onPointerMove={cardTilt.onPointerMove}
      // only keyboard focus wakes the card: the menu focuses the first Play button for the keyboard, and a mouse
      // visitor must not see that card lifted and lit as if it were special (round 2)
      onFocus={(e) => { if ((e.target as HTMLElement).matches?.(':focus-visible')) setFocused(true); }} onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setFocused(false); }}>
      <div data-card-cover className="ae-card-cover" onClick={coverClick} title={a.tagline || undefined}>
        <div data-card-art className="ae-card-art" style={{ backgroundImage: img ? `url("${img}")` : undefined, ...(a.coverFocus !== undefined ? { backgroundPosition: `50% ${a.coverFocus}%` } : null) }}>
          <CoverVideo a={a} live={(hover || focused || preview) && !open} />
          {!img && <NoCover id={a.id} />}
        </div>
        <div className="ae-card-shade" />
        <div data-card-sheen aria-hidden="true" />
        {/* one top row, laid out together so nothing overlaps: who suggested it and the construction note on the left,
            the badge on the right; on a narrow card the badge drops under them and the note wraps (round 10) */}
        <div className="ae-card-top">
          {(tag || building) && (
            <div className="ae-card-top-left">
              {tag && (
                <span data-card-player-tag={tag.slot} className="ae-card-who">
                  <i className="ae-av" style={{ background: tag.colour }}>{tag.initial}</i>{tag.text}
                </span>
              )}
              {building && corner}
            </div>
          )}
          {!building && corner}
        </div>
        {building && <ConstructionBadge a={a} />}
        {waiting && (
          <div data-card-download={workshop.state} style={s.wsDownload} role="status" title={workshop.reason || undefined}>
            <div style={s.wsDownloadText}>{workshop.status}</div>
            {workshop.state !== 'invalid' && (
              <div style={s.wsBar} aria-hidden="true">
                <div data-card-download-bar style={{ ...s.wsBarFill, width: `${Math.round((workshop.progress ?? 0) * 100)}%` }} />
              </div>
            )}
          </div>
        )}
        <div className="ae-card-cap">
          <h2 className="ae-card-name">{a.title}</h2>
          {/* a short, spoiler-free description, not a maker line: who made the shipped ones is said once, under the Play
              page's title (owner, Dec 18 2026); an adventure with no tagline still says who made it */}
          <div data-card-maker data-card-blurb={a.tagline ? '' : undefined} className="ae-card-maker">{a.tagline?.trim() || makerLine(a)}</div>
          <div className="ae-card-chips">
            {haveIt && <span data-card-have className="ae-chip" data-have="">✓ You have it</span>}
            {a.playTime && <span data-card-time className="ae-chip">{a.playTime}</span>}
            <TagRow tags={a.tags} />
          </div>
        </div>
      </div>

      <div className="ae-card-foot">
        {action ? (
          <button data-play-community={a.id} data-card-action={action.kind} disabled={actDisabled} onClick={action.onClick} title={action.title}
            className={action.kind === 'gold' ? 'ae-cta' : 'ae-ghost'} style={s.grow}>
            {a.error ? 'Unavailable' : a.loading ? '…' : action.label}
          </button>
        ) : (<>
          <button data-play-community={a.id} data-play={a.showcase ? '' : undefined} data-continue={onContinue ? '' : undefined} disabled={disabled}
            onClick={onContinue ?? onPlay} className="ae-cta" style={s.grow} title={onContinue ? 'Carry on from your last save' : finished ? `You finished it${finished.max ? ` · best score ${finished.best} of ${finished.max}` : ''}. Start a new game` : undefined}>
            {playLabel}
          </button>
          {onContinue && !unavailable && (
            <button data-new-game={a.id} disabled={disabled} onClick={onPlay} className="ae-ghost" style={s.small} title="Start from the beginning (your saves are kept)">New</button>
          )}
          {onCode && (
            <button data-enter-code={a.id} disabled={disabled} onClick={onCode} className="ae-ghost" style={s.small} title="Enter a code the game showed you, to start from that point">
              Code
            </button>
          )}
        </>)}
        <button ref={toggleRef} data-made-toggle aria-expanded={open} aria-label={`About ${a.title}`} title="About this adventure" onClick={() => setOpen(true)} className="ae-round">
          i
        </button>
      </div>

      {open && (
        <div data-made-panel ref={panelRef} onScroll={measureMore} data-more={more || undefined} role="dialog" aria-label={`About ${a.title}`}
          style={s.panel}
          onKeyDown={(e) => { if (e.key === 'Escape') { e.stopPropagation(); close(); } }}>
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: '10px' }}>
            <div style={{ flex: 1, display: 'grid', gap: '2px' }}>
              <div style={s.panelTitle}>{a.title}</div>
              <div style={s.panelMaker}>{makerLine(a)}</div>
            </div>
            <button ref={closeRef} data-made-close onClick={close} className="ae-round" aria-label="Close">✕</button>
          </div>
          {building && (
            <div data-made-construction style={s.panelConstruction}>
              <span style={UC_TAG}>{statusNote(a)}</span>
            </div>
          )}
          {a.tagline && <p data-card-tagline style={s.panelTagline}>{a.tagline}</p>}
          {a.description && a.description !== a.tagline && <p data-card-description style={s.desc}>{a.description}</p>}
          <section data-card-glance style={s.row} aria-label="At a glance">
            {glance.map((g) => (
              <div key={g.key} title={g.title ?? (typeof g.value === 'string' ? g.value : undefined)} style={s.cell}>
                <div data-glance-value={g.key} style={g.hot ? s.hotBox : g.key === 'time' ? s.valueTime : s.value}>{g.value}</div>
                <div style={s.label}>{g.label}</div>
              </div>
            ))}
          </section>
          {!!a.tags?.length && (
            <div data-made-tags role="list" aria-label="Tags" style={{ display: 'flex', flexWrap: 'wrap', gap: '5px', fontSize: '14px' }}>
              {a.tags.map((x) => <TagChip key={x} tag={x} />)}
            </div>
          )}
          {!!a.secrets && (() => {
            // setting.secrets: how many found across every play on this computer (saves.ts), never which or how
            const n = Math.min(a.secrets, secretsEverFound(a.id).length);
            return <div data-card-secrets style={s.credits} title="Secrets are small things to find on a replay; the end card counts them">{n ? `Secrets found (best): ${n} of ${a.secrets}` : `Secrets to find: ${a.secrets}`}</div>;
          })()}
          {a.credits && <div data-card-credits style={s.credits}>{a.credits}</div>}
          {workshop && (
            <div data-made-workshop style={s.wsPanel}>
              <div style={s.label}>Steam Workshop</div>
              {workshop.reason && <div data-workshop-reason style={{ fontSize: '13px', color: '#f0c0a8', lineHeight: 1.45 }}>{workshop.status}: {workshop.reason}.</div>}
              {workshop.needsUpdate && <div style={{ fontSize: '12.5px', color: DIM }}>A newer version is on its way from Steam.</div>}
              {workshop.stats && <div data-workshop-stats style={{ fontSize: '12.5px', color: DIM }}>{workshop.stats}</div>}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                <button data-workshop-page className="ae-ghost" style={{ fontSize: '12px' }} onClick={workshop.onOpenPage} title="Its page in the Steam Workshop: rate it, comment, report it, see its updates">Open in Steam</button>
                {workshop.onUnsubscribe && <button data-workshop-unsubscribe className="ae-ghost" style={{ fontSize: '12px' }}
                  onClick={() => { if (sure) { setSure(false); workshop.onUnsubscribe?.(); } else setSure(true); }}
                  title="Steam removes it from this computer; your saves for it are kept">
                  {sure ? 'Sure? Unsubscribe' : 'Unsubscribe'}
                </button>}
              </div>
            </div>
          )}
          {more && <div data-made-more aria-hidden style={s.panelMore}><span style={s.panelMoreHint}>↓ more</span></div>}
        </div>
      )}
    </article>
  );
}

/** The chip's second line: the first tag and the play time ("Sci-fi horror · 1-2 hours"), or the maker line. */
export function chipLine(a: AdventureInfo): string {
  const first = a.tags?.[0] ? parseTag(a.tags[0]).text : '';
  const kind = cap(first);
  const parts = [kind, a.playTime].filter(Boolean);
  return parts.length ? parts.join(' · ') : makerLine(a);
}

/**
 * Quiet backdrops for an adventure with no cover yet (owner, Dec 29 2026: the coming-soon Workshop pictures "all look
 * too AI", so they wait for each game's own opening; "come up with some generic background for each"): muted, dark
 * hues fitting a pixel-art shelf, one picked from the adventure's id so the same game always gets the same one.
 */
export const PLAIN_HUES = ['#2f6264', '#465f39', '#583e5a', '#694232', '#3b4b70', '#68562f', '#633549', '#2c5545'] as const;
/** The backdrop hue for an id: a small string hash, stable across sessions. */
export function plainHue(id: string): string {
  let h = 0;
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) >>> 0;
  return PLAIN_HUES[h % PLAIN_HUES.length];
}

/** An adventure with no cover yet (no metadata.cover and no painted first room): a plain backdrop in its own muted
 *  hue, stepped in hard bands with a faint ordered dither (pure CSS, no picture), so a card without a picture reads as
 *  quiet, not broken. The card's own title and tagline sit on it as on any cover. */
function NoCover({ id }: { id: string }) {
  return <div data-card-nocover className="ae-card-plain" aria-hidden="true" style={{ '--plain': plainHue(id) } as CSSProperties} />;
}

/** The card in miniature: the same cover, badge and title, with its kind and play time, for a line in a list. */
export function AdventureChip({ a, badge = true }: { a: AdventureInfo; badge?: boolean }) {
  const img = coverUrl(a);
  return (
    <div data-adventure-chip={a.id} style={s.chip}>
      <div style={{ ...s.chipArt, backgroundImage: img ? `url("${img}")` : undefined }} />
      <div style={{ display: 'grid', gap: '2px', minWidth: 0 }}>
        {/* the badges wrap under the title when the row is narrow (a phone), so the title is never squeezed */}
        <div data-chip-row style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '4px 8px', minWidth: 0 }}>
          <span data-chip-title style={s.chipTitle}>{a.title}</span><Badge showcase={a.showcase && badge} highlight={a.highlight} />
          {underConstruction(a) && <span data-chip-construction style={s.chipTag}>{UC_LABEL}</span>}
        </div>
        <span data-chip-line style={s.chipBy}>{chipLine(a)}</span>
      </div>
    </div>
  );
}

/**
 * The card's look (menuStyle.ts's glass and gold): the cover fills the card edge to edge with the title and chips on a
 * dark fade, and a footer holds the action pill and a round "i" for About. Hover or keyboard focus lifts it; the lobby's
 * pick gets a gold ring. Sized in em from the page's font size, so it grows with the screen. Rendered once by whatever
 * shows cards.
 */
export const ADVENTURE_CARD_CSS = `
@keyframes kq-card-sheen { 0% { transform: translateX(-130%) skewX(-18deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(260%) skewX(-18deg); opacity: 0; } }
@keyframes kq-card-push { 0%, 100% { transform: scale(1.04) translate(0, 0); } 50% { transform: scale(1.09) translate(-0.6%, -0.8%); } }
.ae-card { position: relative; display: flex; flex-direction: column; min-width: 0; min-height: 0; border-radius: 1.05em; overflow: hidden; text-align: left;
  background: #15100b; color: ${INK}; font-family: ${UI};
  box-shadow: 0 0 0 1px rgba(255,235,200,0.12), 0 1em 2.4em rgba(0,0,0,0.5);
  transform: perspective(70em) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg));
  transition: transform 0.6s cubic-bezier(.2,1.35,.3,1), box-shadow 0.35s ease; }
/* Lantern Glass: the hovered or focused card lifts off the shelf and tilts toward the cursor (tiltHandlers), on a
   spring; an inset gold hairline and a sheen sweep catch the light */
.ae-card::after { content: ""; position: absolute; z-index: 4; inset: 0.55em; border-radius: 0.7em; border: 1px solid rgba(242,200,107,0); pointer-events: none; transition: border-color 0.3s ease; }
.ae-card:hover, .ae-card:has(:focus-visible) { transform: perspective(70em) translateY(-0.6em) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)); z-index: 2;
  box-shadow: 0 0 0 1px rgba(242,200,107,0.6), 0 2em 3.6em rgba(0,0,0,0.6), 0 0 2.6em rgba(242,180,90,0.2); transition: transform 0.2s ease-out, box-shadow 0.35s ease; }
.ae-card:hover::after, .ae-card:has(:focus-visible)::after { border-color: rgba(242,200,107,0.5); }
.ae-card[data-selected] { transform: perspective(70em) translateY(-0.35em) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)); box-shadow: 0 0 0 0.16em ${GOLD}, 0 0 2.4em rgba(242,200,107,0.35), 0 1em 2.4em rgba(0,0,0,0.5); }
.ae-card[data-selected]:hover { transform: perspective(70em) translateY(-0.6em) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)); box-shadow: 0 0 0 0.16em ${GOLD}, 0 0 2.8em rgba(242,200,107,0.4), 0 2em 3.6em rgba(0,0,0,0.6); }
@media (hover: none), (pointer: coarse) { .ae-card, .ae-card:hover, .ae-card[data-selected], .ae-card[data-selected]:hover { transform: none; } }
.ae-card-cover { position: relative; flex: 1 1 auto; min-height: 9em; overflow: hidden; cursor: pointer; background: #14110b; }
.ae-card-art { position: absolute; inset: 0; background-size: cover; background-position: center; transform: scale(1.02); transition: transform 1.2s ease, filter 0.6s ease; }
/* a card with no cover: its hue in hard bands (a darker sky, the hue, a darker ground), a 2x2 ordered dither over it */
.ae-card-plain { position: absolute; inset: 0; background-color: var(--plain);
  background-image: conic-gradient(rgba(255,255,255,0.045) 25%, transparent 0 50%, rgba(255,255,255,0.045) 0 75%, transparent 0),
    linear-gradient(180deg, rgba(0,0,0,0.34) 0 34%, rgba(0,0,0,0.12) 34% 37%, transparent 37% 62%, rgba(0,0,0,0.2) 62% 65%, rgba(0,0,0,0.32) 65%);
  background-size: 4px 4px, 100% 100%; image-rendering: pixelated; }
.ae-card:hover .ae-card-art, .ae-card[data-card-live] .ae-card-art { filter: brightness(1.06) saturate(1.08); animation: kq-card-push 8s ease-in-out infinite; }
.ae-card-shade { position: absolute; inset: 0; pointer-events: none; background: linear-gradient(180deg, rgba(0,0,0,0.28) 0%, rgba(0,0,0,0) 22%, rgba(0,0,0,0) 38%, rgba(12,9,6,0.93) 100%); }
[data-card-sheen] { position: absolute; top: 0; bottom: 0; left: 0; width: 40%; pointer-events: none; opacity: 0; background: linear-gradient(90deg, rgba(255,240,190,0) 0%, rgba(255,240,190,0.16) 50%, rgba(255,240,190,0) 100%); mix-blend-mode: screen; }
.ae-card:hover [data-card-sheen], .ae-card:has(:focus-visible) [data-card-sheen] { animation: kq-card-sheen 1.3s ease-out 0.05s 1 both; }
.ae-card-top { position: absolute; z-index: 2; top: 0.75em; left: 0.75em; right: 0.75em; display: flex; flex-wrap: wrap; align-items: flex-start; gap: 0.4em; pointer-events: none; }
.ae-card-top > * { pointer-events: auto; max-width: 100%; }
.ae-card-top-left { flex: 1 1 13em; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; gap: 0.4em; pointer-events: none; }
.ae-card-top-left > * { pointer-events: auto; max-width: 100%; }
.ae-card-top > [data-card-badge] { margin-left: auto; }
.ae-card-who { display: inline-flex; align-items: center; gap: 0.45em; font-size: 0.78em; font-weight: 700; padding: 0.22em 0.75em 0.22em 0.22em; border-radius: 999px;
  background: rgba(10,8,6,0.72); -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); box-shadow: 0 0 0 1px rgba(255,255,255,0.08); white-space: nowrap; }
.ae-card-who .ae-av { width: 1.55em; height: 1.55em; font-size: 0.9em; font-style: normal; }
.ae-card-cap { position: absolute; z-index: 1; left: 0.95em; right: 0.95em; bottom: 0.85em; display: grid; gap: 0.3em; pointer-events: none; }
.ae-card-cap [data-card-tags], .ae-card-cap [data-card-tags] * { pointer-events: auto; }
.ae-card-name { margin: 0; font-family: ${DISPLAY}; font-weight: 700; font-size: 1.6em; line-height: 1.08; letter-spacing: -0.01em; text-wrap: balance;
  text-shadow: 0 0.06em 0.6em rgba(0,0,0,0.6); overflow-wrap: anywhere; }
.ae-card-maker { font-size: 0.78em; font-weight: 500; line-height: 1.3; color: ${DIM}; overflow: hidden; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; text-wrap: pretty; }
.ae-card-chips { display: flex; align-items: center; gap: 0.35em; min-width: 0; margin-top: 0.15em; }
.ae-card-foot { display: flex; align-items: center; gap: 0.45em; padding: 0.75em 0.85em; background: #15100b; flex: none; }
.ae-card-foot .ae-cta, .ae-card-foot .ae-ghost { font-size: 0.92em; padding: 0.6em 0.95em; }
.ae-card-foot .ae-round { font-size: 0.88em; font-family: ${DISPLAY}; }
@keyframes kq-pixel-glint { 0% { transform: scale(0); opacity: 0; } 30% { transform: scale(1); opacity: 1; } 55% { transform: scale(1.5); opacity: 1; } 100% { transform: scale(0); opacity: 0; } }
.ae-card[data-under-construction] .ae-card-art { filter: saturate(0.62) brightness(0.66); }
.ae-card[data-under-construction]:hover .ae-card-art, .ae-card[data-under-construction][data-card-live] .ae-card-art { filter: saturate(0.8) brightness(0.82); }
.ae-uc-ribbon { position: absolute; z-index: 2; top: 0; right: 0; width: 14em; height: 14em; overflow: hidden; pointer-events: none; }
.ae-uc-band { position: absolute; top: 4.35em; right: -4.6em; width: 20em; height: 2.1em; display: flex; align-items: center; justify-content: center; box-sizing: border-box; text-align: center;
  transform: rotate(45deg); font-family: ${UI}; font-size: 1em; line-height: 1; white-space: nowrap; font-weight: 800; letter-spacing: 0.09em; text-transform: uppercase; color: #1a1206;
  background: linear-gradient(180deg, #f6d37a 0%, #e8b53a 55%, #c98f1f 100%);
  border-top: 0.18em solid #4a3315; border-bottom: 0.18em solid #4a3315;
  box-shadow: inset 0 0.12em 0 rgba(255,245,210,0.55), inset 0 -0.12em 0 rgba(90,55,10,0.35), 0 0.25em 0.9em rgba(0,0,0,0.6);
  text-shadow: 0 1px 0 rgba(255,236,180,0.45); }
.ae-uc-band::before, .ae-uc-band::after { content: ""; position: absolute; left: 0; right: 0; height: 0; border-top: 0.07em dashed rgba(60,38,10,0.55); }
.ae-uc-band::before { top: 0.2em; } .ae-uc-band::after { bottom: 0.2em; }
[data-construction-play]:hover, [data-construction-play]:focus-visible { filter: brightness(1.08); outline: none; }
@media (prefers-reduced-motion: reduce) { .ae-card, .ae-card-art, [data-card-sheen] { animation: none !important; transition: none !important; } .ae-card, .ae-card:hover, .ae-card:has(:focus-visible), .ae-card[data-selected], .ae-card[data-selected]:hover { transform: none; } [data-card-video] { display: none !important; } }
`;

const s: Record<string, CSSProperties> = {
  grow: { flex: '1 1 auto', minWidth: 0 },
  small: { flex: 'none' },
  // the live loop sits exactly over the still (same box, same cover framing) and cross-fades with it
  video: { position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center', pointerEvents: 'none', transition: 'opacity 0.45s ease', display: 'block' },
  badge: {
    fontFamily: UI, fontSize: '0.72em', fontWeight: 700, color: GOLD, background: 'rgba(10,8,6,0.72)', borderRadius: '999px', padding: '0.25em 0.75em',
    whiteSpace: 'nowrap', flexShrink: 0, boxShadow: '0 0 0 1px rgba(242,200,107,0.45)', backdropFilter: 'blur(8px)', WebkitBackdropFilter: 'blur(8px)',
  } as CSSProperties,
  // one line of chips: as many as fit, then "+N" (TagRow measures them)
  tagLine: { position: 'relative', flex: '1 1 0', display: 'flex', alignItems: 'center', gap: '0.35em', minWidth: 0, overflow: 'hidden' },
  tagRuler: { position: 'absolute', left: 0, top: 0, display: 'flex', gap: '0.35em', visibility: 'hidden', pointerEvents: 'none', whiteSpace: 'nowrap' },
  tag: { maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis' },
  tagMore: { flex: 'none', fontSize: '0.78em', fontWeight: 600, color: DIM, whiteSpace: 'nowrap' },
  // About, opened over the card so the card keeps its size: opaque (round 2: the card ghosted through)
  panel: {
    position: 'absolute', inset: 0, zIndex: 3, display: 'flex', flexDirection: 'column', gap: '12px', padding: '14px 16px 16px', overflowY: 'auto',
    background: 'linear-gradient(180deg, #1c150d, #100c08) #100c08', boxShadow: `inset 0 2px 0 ${GOLD}`, fontFamily: UI, fontSize: '14px',
  },
  panelTitle: { fontFamily: DISPLAY, fontWeight: 700, fontSize: '20px', lineHeight: 1.1, color: INK },
  panelMaker: { fontSize: '12.5px', color: DIM },
  panelTagline: { margin: 0, fontFamily: DISPLAY, fontWeight: 600, fontSize: '15px', color: '#f3e4c2', lineHeight: 1.4 },
  // on a solid pill of the panel's own dark, so the cue never sits on a line of text (first-impression panel, Dec 27
  // 2026: on a phone it read "next d↓more")
  panelMoreHint: { position: 'absolute', right: '0', bottom: '16px', fontSize: '11px', fontWeight: 600, color: DIM, background: '#100c08',
    padding: '1px 4px 1px 8px', borderRadius: '8px', boxShadow: '-10px 0 8px #100c08' },
  // its own strip (Halfmoon's first-room panel round 3, the Polish Lead: on a phone the pill still sat on the last
  // line, "nods off over a ↓ more"): the text fades out over the strip's top and the cue sits on its solid foot (of
  // the 60 px, 44 show above the panel's bottom edge, solid from 30), so it never shares a row with words
  panelMore: { position: 'sticky', bottom: '-16px', flexShrink: 0, height: '60px', marginTop: '-60px', marginBottom: '-16px', pointerEvents: 'none',
    background: 'linear-gradient(180deg, rgba(16,12,8,0), #100c08 50%)' },
  desc: { margin: 0, fontSize: '13.5px', color: '#e2d8c4', lineHeight: 1.55 },
  // the middle column never narrower than its play time: "1.5-2 hours" stays on one line (valueTime)
  row: { display: 'grid', gridTemplateColumns: 'minmax(0, 1.1fr) minmax(min-content, 1fr) minmax(0, 1fr)', gap: '8px 10px', alignItems: 'start', paddingTop: '10px', borderTop: '1px solid rgba(255,240,210,0.12)' },
  cell: { display: 'grid', alignContent: 'start', gap: '4px', paddingLeft: '9px', borderLeft: '2px solid rgba(242,200,107,0.35)', minWidth: 0 },
  value: { fontSize: '14px', fontWeight: 600, color: INK, lineHeight: 1.3, overflowWrap: 'anywhere' },
  valueTime: { fontSize: '14px', fontWeight: 600, color: INK, lineHeight: 1.3, whiteSpace: 'nowrap' },
  hotBox: {},
  hot: { fontFamily: DISPLAY, fontSize: '22px', fontWeight: 700, color: GOLD, lineHeight: 1 },
  hotOf: { fontSize: '12px', color: DIM, marginLeft: '1px', fontFamily: UI },
  label: { fontSize: '10.5px', fontWeight: 600, letterSpacing: '0.08em', textTransform: 'uppercase', color: '#a3977f', lineHeight: 1.35 },
  credits: { fontSize: '11.5px', color: '#9a8e78', lineHeight: 1.55 },
  // a Workshop adventure: Steam's blue, small, in the card's badge corner
  wsBadge: {
    fontFamily: UI, fontSize: '0.72em', fontWeight: 700, color: '#cfeaff', background: 'rgba(13,21,32,0.8)', borderRadius: '999px', padding: '0.25em 0.75em',
    whiteSpace: 'nowrap', flexShrink: 0, boxShadow: '0 0 0 1px rgba(102,192,244,0.55)', backdropFilter: 'blur(8px)', WebkitBackdropFilter: 'blur(8px)',
  } as CSSProperties,
  wsDownload: {
    position: 'absolute', left: '0.9em', right: '0.9em', top: '42%', zIndex: 2, display: 'grid', gap: '0.45em', padding: '0.6em 0.8em',
    borderRadius: '0.7em', background: 'rgba(13,21,32,0.82)', boxShadow: '0 0 0 1px rgba(102,192,244,0.4)', fontFamily: UI,
  } as CSSProperties,
  wsDownloadText: { fontSize: '0.82em', fontWeight: 600, color: '#cfeaff' },
  wsBar: { height: '6px', borderRadius: '999px', background: 'rgba(255,255,255,0.12)', overflow: 'hidden' },
  wsBarFill: { height: '100%', borderRadius: '999px', background: '#66c0f4', transition: 'width 0.6s ease' },
  wsPanel: { display: 'grid', gap: '6px', paddingTop: '10px', borderTop: '1px solid rgba(102,192,244,0.3)', flexShrink: 0 },
  panelConstruction: { display: 'grid', gap: '6px', justifyItems: 'start', padding: '9px 12px 10px', borderRadius: '10px', boxShadow: 'inset 0 0 0 1px rgba(232,181,58,0.5)', background: 'rgba(14,11,5,0.82)', flexShrink: 0 },
  chipTag: UC_TAG,
  // the notice before Play
  noticeBack: {
    position: 'fixed', inset: 0, zIndex: 60, display: 'grid', placeItems: 'center', padding: '16px',
    background: 'rgba(5,4,2,0.6)', backdropFilter: 'blur(10px)', WebkitBackdropFilter: 'blur(10px)', fontFamily: UI,
  } as CSSProperties,
  noticeBox: {
    width: 'min(560px, 100%)', borderRadius: '20px', overflow: 'hidden', color: INK,
    background: 'rgba(22,17,12,0.92)', border: '1px solid rgba(255,240,210,0.14)',
    boxShadow: '0 24px 70px rgba(0,0,0,0.7), inset 0 1px 0 rgba(255,255,255,0.06)',
  },
  noticeArt: { position: 'relative', height: '170px', backgroundSize: 'cover', backgroundPosition: 'center', backgroundColor: '#14110b' },
  noticeArtShade: { position: 'absolute', inset: 0, background: 'linear-gradient(0deg, rgba(22,17,12,1) 0%, rgba(22,17,12,0.1) 65%)' },
  noticeBody: { display: 'grid', gap: '10px', padding: '6px 26px 24px' },
  noticeTitle: { fontFamily: DISPLAY, fontWeight: 700, fontSize: '30px', letterSpacing: '-0.01em', lineHeight: 1.1 },
  noticeActions: { display: 'flex', gap: '10px', marginTop: '8px', fontSize: '15px' },
  chip: { display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 },
  chipArt: { width: '64px', aspectRatio: '16 / 9', flexShrink: 0, borderRadius: '6px', backgroundSize: 'cover', backgroundPosition: 'center', backgroundColor: '#14110b', boxShadow: '0 0 0 1px rgba(255,255,255,0.12), 0 2px 8px rgba(0,0,0,0.6)' },
  chipTitle: { maxWidth: '100%', fontFamily: DISPLAY, fontWeight: 600, fontSize: 'clamp(14px, 1.15vw, 17px)', color: INK, textShadow: '0 1px 3px #000', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
  chipBy: { fontFamily: UI, fontSize: '12.5px', color: DIM, textShadow: '0 1px 3px #000' },
};
