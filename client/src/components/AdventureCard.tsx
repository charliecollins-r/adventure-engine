import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { resolveAsset } from '../engine/assetResolver';

/**
 * The one way an adventure is shown, everywhere (CLAUDE.md: "One adventure card, everywhere"). Every adventure gets
 * the same card, the same size and the same layout, driven only by its scenario metadata: a cover painting, the title,
 * one maker line (metadata.made_by, else the author: makerLine), a brief description (metadata.tagline), an "at a glance"
 * row (difficulty, play time, points to earn) and a big Play button. The longer story (description, made_stats, made_note,
 * made_prompt, credits, every tag) opens over the card itself under "About", so cards stay the same height. A Showcase
 * adventure only gets a small badge. metadata.tags show as one line of small chips under the brief (as many as fit,
 * then "+N"; coloured by family). Community and Steam Workshop adventures use exactly this card.
 * `AdventureChip` is the same design in miniature, for lists inside other things (the menu's play door).
 */
export interface AdventureInfo {
  id: string;
  title: string;
  description?: string;
  tagline?: string;
  /** metadata.cover, or the first view's background_file */
  cover?: string;
  /** metadata.cover_video: the cover's live loop (paths in the order to try), played over it on hover or focus */
  coverVideo?: string[];
  /** metadata.made_by: who made it, in the maker's words ("an AI agent, with some human love") */
  madeBy?: string;
  /** metadata.author: the maker line when there is no made_by */
  author?: string;
  madeStats?: { n: string; label: string }[];
  madeStatsTitle?: string;
  madeNote?: string;
  madePrompt?: string;
  credits?: string;
  showcase?: boolean;
  /** metadata.tags: "theme: prison break", "feature: day loop", "style: VGA pixel art", or a plain tag */
  tags?: string[];
  /** metadata.rooms, else counted from the views (those without back_label); kept, not shown on the card */
  rooms?: number | string;
  /** setting.max_score: the points there are to earn */
  points?: number;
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

const SERIF = '"Georgia", "Times New Roman", serif';
const MONO = 'ui-monospace, Menlo, monospace';
const GOLD = '#f0d27a';

/** The showcases' maker line (their metadata.made_by, the owner's words). */
export const MAKER_LINE = 'Made by an AI agent, with some human love';
/** Who made it, one line in the same place on every card: metadata.made_by ("Made by …"), else metadata.author
 *  ("By …"), else nothing claimed. Never the showcases' line on someone else's adventure. */
export function makerLine(a?: AdventureInfo): string {
  const by = a?.madeBy?.trim();
  if (by) return /^made\b/i.test(by) ? by : `Made by ${by}`;
  const author = a?.author?.trim();
  // "builder" is new-scenario.mjs's placeholder, not a name
  if (author && !/^(ai-generated|builder)$/i.test(author)) return `By ${author}`;
  return 'Made with Adventure Engine';
}

/** metadata.status: an adventure still being built. */
export function underConstruction(a?: { status?: string }): boolean {
  return a?.status === 'under_construction';
}
export const DEFAULT_STATUS_NOTE = 'Still being built: some of it may be missing or rough.';
export function statusNote(a: AdventureInfo): string {
  return a.statusNote?.trim() || DEFAULT_STATUS_NOTE;
}

/** The note's first sentence, for the one line on the cover (the whole note is in About). */
export function firstSentence(note: string): string {
  return note.match(/^.*?[.!?](?=\s|$)/)?.[0] ?? note;
}

/** Hazard tape: amber and near-black stripes. */
const HAZARD = 'repeating-linear-gradient(135deg, #e8b53a 0 9px, #1a1408 9px 18px)';

/** The striped ribbon across the cover's top-right corner. */
function ConstructionRibbon() {
  return (
    <div data-card-construction aria-label="Under construction" style={s.ribbonWrap}>
      <div style={s.ribbon}><span style={s.ribbonText}>Under construction</span></div>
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
    <div data-construction-notice={a.id} role="dialog" aria-modal="true" aria-label={`${a.title} is under construction`} style={s.noticeBack}
      onClick={(e) => { if (e.target === e.currentTarget) onBack(); }}>
      <div style={s.noticeBox}>
        <div style={{ ...s.noticeArt, backgroundImage: img ? `url("${img}")` : undefined }}>
          <div style={s.noticeArtShade} />
          <div style={s.noticeTape} />
        </div>
        <div style={s.noticeBody}>
          <div style={s.noticeKicker}>⚠ Under construction</div>
          <div style={s.noticeTitle}>{a.title}</div>
          <p data-construction-note style={s.noticeText}>{statusNote(a)}</p>
          <p style={s.noticeSmall}>You may hit unfinished rooms, missing voices or stand-in art. Thanks for playing it early.</p>
          <div style={s.noticeActions}>
            <button data-construction-back onClick={onBack} style={s.noticeBtnBack}>‹ Back</button>
            <button ref={playRef} data-construction-play onClick={onPlay} style={s.play}>▶ Play anyway</button>
          </div>
        </div>
      </div>
    </div>
  );
}

function coverUrl(a: AdventureInfo): string | undefined {
  return a.cover ? resolveAsset(a.id, a.cover) : undefined;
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
      style={{ ...s.video, opacity: playing && live ? 1 : 0 }}>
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

// Only the Showcase adventures carry a badge (owner: the others aren't "community" adventures, so no badge at all)
function Badge({ showcase }: { showcase?: boolean }) {
  return showcase ? <span data-card-badge style={s.badge}>★ Showcase</span> : null;
}

/** A tag's family (SCENARIO_SCHEMA → Tags) picks its chip's colour; the prefix itself is not shown. */
const TAG_FAMILIES: Record<string, { label: string; color: string; border: string; bg: string }> = {
  theme: { label: 'Theme', color: '#f0d27a', border: 'rgba(240,210,122,0.45)', bg: 'rgba(240,210,122,0.08)' },
  feature: { label: 'Feature', color: '#8fd6c8', border: 'rgba(120,200,185,0.45)', bg: 'rgba(120,200,185,0.08)' },
  style: { label: 'Style', color: '#c9b4f2', border: 'rgba(180,150,240,0.45)', bg: 'rgba(180,150,240,0.08)' },
};
const PLAIN_TAG = { label: 'Tag', color: '#d8ccae', border: 'rgba(217,204,174,0.35)', bg: 'rgba(217,204,174,0.06)' };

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

function TagChip({ tag, measure }: { tag: string; measure?: boolean }) {
  const { family, text } = parseTag(tag);
  const f = (family && TAG_FAMILIES[family]) || PLAIN_TAG;
  const label = family ? `${f.label}: ${text}` : text;
  if (measure) return <span style={{ ...s.tag, color: f.color, borderColor: f.border, background: f.bg }}>{text}</span>;
  return <span data-card-tag={family ?? 'plain'} role="listitem" title={label} aria-label={label} style={{ ...s.tag, color: f.color, borderColor: f.border, background: f.bg }}>{text}</span>;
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
      const room = el.clientWidth, gap = 5, more = 30;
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

export function AdventureCard({ a, busy, loading, copied, onPlay, onTry, onCode, badge = true }: {
  a: AdventureInfo; busy?: boolean; loading?: boolean; copied?: boolean;
  /** show the ★ Showcase badge (the menu hides it when every adventure listed is a Showcase one: it would say nothing) */
  badge?: boolean;
  onPlay: () => void; onTry?: () => void;
  /** "Enter a code" (setting.passwords): shown when the adventure has codes */
  onCode?: () => void;
}) {
  const [open, setOpen] = useState(false);
  const [hover, setHover] = useState(false);
  const [focused, setFocused] = useState(false);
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
  const disabled = !!a.loading || !!a.error || !!busy;
  const rating = a.rating != null ? Math.max(0, Math.min(10, Math.round(a.rating))) : null;
  const img = coverUrl(a);
  const building = underConstruction(a);
  const close = () => { setOpen(false); toggleRef.current?.focus(); };

  const glance: { key: string; label: string; value: ReactNode; title?: string; hot?: boolean }[] = [
    { key: 'difficulty', label: 'Difficulty', hot: true, title: rating != null ? `Difficulty ${rating} out of 10` : 'Difficulty not rated',
      value: rating != null ? <span style={{ display: 'grid', gap: '3px' }}><span style={s.hot}>{rating}<span style={s.hotOf}>/10</span></span><Stars rating={rating} size={10} /></span> : '—' },
    { key: 'time', label: 'Play time', value: a.playTime ?? '—', title: 'How long a first play takes' },
    { key: 'points', label: 'Points', value: a.points ? `${a.points}` : '—', title: a.points ? `${a.points} points to earn` : 'No score' },
  ];

  return (
    <article data-adventure-card={a.id} data-showcase-card={a.showcase ? '' : undefined} data-under-construction={building ? '' : undefined} style={s.card}
      data-card-live={hover || focused ? '' : undefined}
      onPointerEnter={(e) => { if (e.pointerType !== 'touch') setHover(true); }} onPointerLeave={() => setHover(false)}
      // only keyboard focus wakes the card: the menu focuses the first Play button for the keyboard, and a mouse
      // visitor must not see that card lifted and lit as if it were special (round 2)
      onFocus={(e) => { if ((e.target as HTMLElement).matches?.(':focus-visible')) setFocused(true); }} onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setFocused(false); }}>
      <div data-card-cover style={s.cover} onClick={() => { if (!disabled) onPlay(); }}>
        <div data-card-art style={{ ...s.art, backgroundImage: img ? `url("${img}")` : undefined }}>
          <CoverVideo a={a} live={(hover || focused) && !open} />
          {!img && <NoCover title={a.title} />}
        </div>
        <div style={s.coverShade} />
        <div data-card-sheen aria-hidden="true" />
        <div style={s.coverTop}><Badge showcase={a.showcase && badge} /></div>
        {building && <ConstructionRibbon />}
        {building && <div data-card-status-note style={s.coverNote} title={statusNote(a)}>{firstSentence(statusNote(a))}</div>}
      </div>

      <div style={s.body}>
        <div style={{ display: 'grid', gap: '3px' }}>
          <h2 style={s.title}>{a.title}</h2>
          <div data-card-maker style={s.maker}>{makerLine(a)}</div>
        </div>
        <p style={s.tagline}>{a.tagline || a.description || ' '}</p>
        {/* one line, always there (empty without tags), so every card keeps the same height */}
        <TagRow tags={a.tags} />

        <section data-card-glance style={{ ...s.row, gridTemplateColumns: 'minmax(0, 1.1fr) minmax(0, 1fr) minmax(0, 1fr)' }} aria-label="At a glance">
          {glance.map((g) => (
            <div key={g.key} title={g.title ?? (typeof g.value === 'string' ? g.value : undefined)} style={s.cell}>
              <div style={g.hot ? s.hotBox : s.value}>{g.value}</div>
              <div style={s.label}>{g.label}</div>
            </div>
          ))}
        </section>

        <div style={onCode ? { ...s.actions, gridTemplateColumns: 'minmax(0, 1fr) auto auto' } : s.actions}>
          <button data-play-community={a.id} data-play={a.showcase ? '' : undefined} disabled={disabled} onClick={onPlay}
            style={{ ...s.play, ...(disabled ? { opacity: 0.6, cursor: 'default' } : null) }}>
            {loading ? 'Loading…' : a.error ? 'Unavailable' : a.loading ? '…' : '▶ Play'}
          </button>
          {onCode && (
            <button data-enter-code={a.id} disabled={disabled} onClick={onCode} style={s.more} title="Enter a code: start at a point you have reached">
              Code
            </button>
          )}
          <button ref={toggleRef} data-made-toggle aria-expanded={open} onClick={() => setOpen(true)} style={s.more}>
            About ▴
          </button>
        </div>
      </div>

      {open && (
        <div data-made-panel ref={panelRef} onScroll={measureMore} data-more={more || undefined} role="dialog" aria-label={`About ${a.title}`}
          style={s.panel}
          onKeyDown={(e) => { if (e.key === 'Escape') { e.stopPropagation(); close(); } }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{ ...s.label, fontSize: '11px', letterSpacing: '3px', color: '#c9b582', flex: 1 }}>{a.title}</div>
            <button ref={closeRef} data-made-close onClick={close} style={s.closeBtn} aria-label="Close">✕</button>
          </div>
          {building && (
            <div data-made-construction style={s.panelConstruction}>
              <div style={s.panelTape} />
              <div style={{ display: 'grid', gap: '3px', padding: '8px 12px 9px' }}>
                <div style={{ ...s.label, color: '#f2c45a' }}>⚠ Under construction</div>
                <div style={{ fontSize: '13px', color: '#f0e2bc', lineHeight: 1.45 }}>{statusNote(a)}</div>
              </div>
            </div>
          )}
          {a.description && a.description !== a.tagline && <p data-card-description style={s.desc}>{a.description}</p>}
          {!!a.tags?.length && (
            <div data-made-tags role="list" aria-label="Tags" style={{ display: 'flex', flexWrap: 'wrap', gap: '5px' }}>
              {a.tags.map((x) => <TagChip key={x} tag={x} />)}
            </div>
          )}
          {!!a.madeStats?.length && <div style={{ ...s.label, color: '#c9b582' }}>{a.madeStatsTitle ?? 'How it was made'}</div>}
          {!!a.madeStats?.length && (
            <div data-made-stats style={s.allStats}>
              {a.madeStats.map((x) => (
                <div key={x.label} style={s.cell}>
                  <div style={{ ...s.statN, fontSize: String(x.n).length > 4 ? '17px' : '21px' }}>{x.n}</div>
                  <div style={s.label}>{x.label}</div>
                </div>
              ))}
            </div>
          )}
          {a.madeNote && <p data-made-note style={s.note}>{a.madeNote}</p>}
          {a.madePrompt && (
            <div data-made-prompt style={s.prompt}>
              <div style={s.label}>The prompt</div>
              <div style={s.promptText}>“{a.madePrompt}”</div>
              {onTry && (
                <button data-try-prompt style={s.tryBtn} title="Copies the agent brief with this idea filled in: paste it into your AI agent" onClick={onTry}>
                  {copied ? 'Copied ✓' : 'Try this prompt'}
                </button>
              )}
            </div>
          )}
          {a.credits && <div data-card-credits style={s.credits}>{a.credits}</div>}
          {more && <div data-made-more aria-hidden style={s.panelMore} />}
        </div>
      )}
    </article>
  );
}

/** The chip's second line: the first tag and the play time ("Sci-fi horror · 2–4 hours"), or the maker line. */
export function chipLine(a: AdventureInfo): string {
  const first = a.tags?.[0] ? parseTag(a.tags[0]).text : '';
  const kind = first ? first.charAt(0).toUpperCase() + first.slice(1) : '';
  const parts = [kind, a.playTime].filter(Boolean);
  return parts.length ? parts.join(' · ') : makerLine(a);
}

/** An adventure with no cover yet (no metadata.cover and no painted first room): an empty gilt frame with its title,
 *  so a fresh adventure's card reads as "picture to come", not as a broken image. */
function NoCover({ title }: { title: string }) {
  return (
    <div data-card-nocover style={s.noCover}>
      <div style={s.noCoverFrame}>
        <div style={s.noCoverTitle}>{title}</div>
        <div style={s.noCoverHint}>cover painting to come</div>
      </div>
    </div>
  );
}

/** The card in miniature: the same cover, badge and title, with its kind and play time, for a line in a list (the menu's play door). */
export function AdventureChip({ a, badge = true }: { a: AdventureInfo; badge?: boolean }) {
  const img = coverUrl(a);
  return (
    <div data-adventure-chip={a.id} style={s.chip}>
      <div style={{ ...s.chipArt, backgroundImage: img ? `url("${img}")` : undefined }} />
      <div style={{ display: 'grid', gap: '2px', minWidth: 0 }}>
        {/* the badges wrap under the title when the row is narrow (a phone), so the title is never squeezed */}
        <div data-chip-row style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '4px 8px', minWidth: 0 }}>
          <span data-chip-title style={s.chipTitle}>{a.title}</span><Badge showcase={a.showcase && badge} />
          {underConstruction(a) && <span data-chip-construction title={statusNote(a)} style={s.chipTag}>Under construction</span>}
        </div>
        {/* what kind of game and how long, not the maker line again (it is on every card; round 2: six times on one screen) */}
        <span data-chip-line style={s.chipBy}>{chipLine(a)}</span>
      </div>
    </div>
  );
}

/** Hover life (like the menu doors: lift, gold border, a slow push-in on the painting, a sheen) and phone tweaks.
 *  Rendered once by whatever shows cards. */
export const ADVENTURE_CARD_CSS = `
@keyframes kq-card-sheen { 0% { transform: translateX(-130%) skewX(-18deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(260%) skewX(-18deg); opacity: 0; } }
@keyframes kq-card-push { 0%, 100% { transform: scale(1.04) translate(0, 0); } 50% { transform: scale(1.09) translate(-0.6%, -0.8%); } }
[data-adventure-card] { transition: transform 0.4s ease, border-color 0.3s ease, box-shadow 0.45s ease; }
[data-adventure-card]:hover, [data-adventure-card]:has(:focus-visible) { transform: translateY(-3px); border-color: ${GOLD} !important; box-shadow: 0 0 0 1px rgba(240,210,122,0.45), 0 14px 44px rgba(0,0,0,0.6), 0 0 40px rgba(217,181,74,0.2) !important; }
[data-card-art] { transform: scale(1.02); transition: transform 1.2s ease, filter 0.6s ease; }
[data-adventure-card]:hover [data-card-art], [data-adventure-card][data-card-live] [data-card-art] { filter: brightness(1.06) saturate(1.08) !important; animation: kq-card-push 8s ease-in-out infinite; }
[data-card-sheen] { position: absolute; top: 0; bottom: 0; left: 0; width: 40%; pointer-events: none; opacity: 0; background: linear-gradient(90deg, rgba(255,240,190,0) 0%, rgba(255,240,190,0.18) 50%, rgba(255,240,190,0) 100%); mix-blend-mode: screen; }
[data-adventure-card]:hover [data-card-sheen] { animation: kq-card-sheen 1.4s ease-out 0.05s 1 both; }
/* a pixel glint on hover: a four-point star drawn in 2px squares, flashing once in steps (an old title-screen sparkle) */
@keyframes kq-pixel-glint { 0% { transform: scale(0); opacity: 0; } 30% { transform: scale(1); opacity: 1; } 55% { transform: scale(1.5); opacity: 1; } 100% { transform: scale(0); opacity: 0; } }
[data-card-cover]::after { content: ''; position: absolute; z-index: 1; top: 16%; right: 18%; width: 2px; height: 2px; background: #fffbe6; pointer-events: none; opacity: 0;
  box-shadow: 0 -2px #fff4c8, 0 2px #fff4c8, -2px 0 #fff4c8, 2px 0 #fff4c8, 0 -4px #f0d27a, 0 4px #f0d27a, -4px 0 #f0d27a, 4px 0 #f0d27a, 0 -6px rgba(240,210,122,0.6), 0 6px rgba(240,210,122,0.6), -6px 0 rgba(240,210,122,0.6), 6px 0 rgba(240,210,122,0.6); }
[data-adventure-card]:hover [data-card-cover]::after, [data-adventure-card]:has(:focus-visible) [data-card-cover]::after { animation: kq-pixel-glint 0.7s steps(5, end) 0.25s 1 both; }
[data-adventure-card] [data-play-community]:hover:not(:disabled), [data-adventure-card] [data-play-community]:focus-visible { filter: brightness(1.1); box-shadow: 0 0 22px rgba(240,210,122,0.55) !important; outline: none; }
[data-made-toggle]:hover:not(:disabled), [data-made-toggle]:focus-visible { color: ${GOLD} !important; border-color: ${GOLD} !important; outline: none; }
[data-construction-play]:hover, [data-construction-play]:focus-visible { filter: brightness(1.1); box-shadow: 0 0 22px rgba(240,210,122,0.55) !important; outline: none; }
[data-construction-back]:hover, [data-construction-back]:focus-visible { color: ${GOLD} !important; border-color: ${GOLD} !important; outline: none; }
@media (prefers-reduced-motion: reduce) { [data-adventure-card], [data-card-art], [data-card-sheen], [data-card-cover]::after { animation: none !important; transition: none !important; } [data-adventure-card]:hover { transform: none; } [data-card-video] { display: none !important; } }
`;

const s: Record<string, CSSProperties> = {
  card: {
    position: 'relative', display: 'flex', flexDirection: 'column', minWidth: 0, borderRadius: '10px', overflow: 'hidden', textAlign: 'left',
    border: '1px solid rgba(120,100,60,0.6)', background: 'linear-gradient(180deg, rgba(22,18,10,0.94), rgba(10,9,7,0.94))', color: '#e8dcc0',
    fontFamily: SERIF, boxShadow: '0 10px 30px rgba(0,0,0,0.5)',
  },
  cover: { position: 'relative', aspectRatio: '16 / 9', overflow: 'hidden', cursor: 'pointer', background: '#14110b', flexShrink: 0 },
  art: { position: 'absolute', inset: 0, backgroundSize: 'cover', backgroundPosition: 'center', filter: 'brightness(0.92) saturate(0.98)' },
  // the live loop sits exactly over the still (same box, same cover framing) and cross-fades with it
  video: { position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', objectPosition: 'center', pointerEvents: 'none', transition: 'opacity 0.45s ease', display: 'block' },
  noCover: { position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', padding: '8%',
    background: 'radial-gradient(ellipse at 50% 40%, #3a2d18 0%, #1a140b 60%, #0c0a07 100%)' },
  noCoverFrame: { width: '100%', height: '100%', display: 'grid', alignContent: 'center', justifyItems: 'center', gap: '8px', padding: '6%',
    border: '3px double rgba(217,181,74,0.55)', borderRadius: '3px', boxShadow: 'inset 0 0 30px rgba(0,0,0,0.6)', textAlign: 'center' },
  noCoverTitle: { fontFamily: SERIF, fontSize: 'clamp(16px, 2.2vw, 30px)', color: '#e8cf86', letterSpacing: '1px', lineHeight: 1.2 },
  noCoverHint: { fontFamily: MONO, fontSize: '11px', letterSpacing: '2px', textTransform: 'uppercase', color: '#8f8064' },
  coverShade: { position: 'absolute', inset: 0, background: 'linear-gradient(0deg, rgba(14,12,8,0.9) 0%, rgba(14,12,8,0) 34%), linear-gradient(180deg, rgba(5,5,4,0.45) 0%, rgba(5,5,4,0) 28%)' },
  coverTop: { position: 'absolute', top: '10px', left: '12px' },
  badge: {
    fontFamily: MONO, fontSize: '10px', letterSpacing: '1.5px', textTransform: 'uppercase', color: GOLD, border: '1px solid rgba(240,210,122,0.6)',
    background: 'rgba(10,9,7,0.72)', borderRadius: '999px', padding: '3px 9px', whiteSpace: 'nowrap', flexShrink: 0,
  },
  // one line of chips: the row is one chip tall and chips that don't fit wrap out of sight (the About panel has them all)
  tagLine: { position: 'relative', display: 'flex', alignItems: 'center', gap: '5px', height: '18px', marginTop: '-3px', minWidth: 0, overflow: 'hidden' },
  tagRuler: { position: 'absolute', left: 0, top: 0, display: 'flex', gap: '5px', visibility: 'hidden', pointerEvents: 'none', whiteSpace: 'nowrap' },
  tag: {
    fontFamily: MONO, fontSize: '10px', letterSpacing: '0.6px', lineHeight: '16px', height: '18px', boxSizing: 'border-box', padding: '0 7px',
    border: '1px solid', borderRadius: '999px', whiteSpace: 'nowrap', maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', flexShrink: 0,
  },
  tagMore: { flex: 'none', fontFamily: MONO, fontSize: '10px', lineHeight: '18px', color: '#b3a582', whiteSpace: 'nowrap' },
  body: { flex: 1, display: 'flex', flexDirection: 'column', gap: '11px', padding: '12px 16px 16px' },
  title: { margin: 0, fontWeight: 'normal', fontSize: '23px', color: GOLD, letterSpacing: '0.5px', lineHeight: 1.12, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  maker: { fontSize: '13px', color: '#b3a582', fontStyle: 'italic' },
  // two lines, always: the rows under it line up across the cards
  tagline: {
    margin: 0, fontSize: '14px', color: '#d8ccae', lineHeight: 1.45, minHeight: 'calc(2 * 1.45em)', display: '-webkit-box', WebkitLineClamp: 2,
    WebkitBoxOrient: 'vertical', overflow: 'hidden',
  } as CSSProperties,
  row: { display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: '8px 10px', alignItems: 'start', paddingTop: '10px', borderTop: '1px solid rgba(217,181,74,0.2)' },
  cell: { display: 'grid', alignContent: 'start', gap: '4px', paddingLeft: '9px', borderLeft: '2px solid rgba(217,181,74,0.35)', minWidth: 0 },
  // two lines at most, always that tall, so the rows below line up across the cards
  value: {
    fontSize: '15px', color: '#f0e2bc', lineHeight: 1.25, height: '2.5em', overflowWrap: 'anywhere', display: '-webkit-box', WebkitLineClamp: 2,
    WebkitBoxOrient: 'vertical', overflow: 'hidden',
  } as CSSProperties,
  hotBox: { height: '37.5px' },
  hot: { fontSize: '24px', color: GOLD, lineHeight: 1, textShadow: '0 0 12px rgba(240,210,122,0.4)' },
  hotOf: { fontSize: '13px', color: '#b8a472', marginLeft: '1px' },
  label: { fontFamily: MONO, fontSize: '10px', letterSpacing: '1.4px', textTransform: 'uppercase', color: '#9d8c66', lineHeight: 1.35 },
  statN: { fontSize: '21px', color: GOLD, lineHeight: 1, textShadow: '0 0 12px rgba(240,210,122,0.35)', whiteSpace: 'nowrap' },
  more: { fontFamily: MONO, fontSize: '10.5px', letterSpacing: '1px', textTransform: 'uppercase', color: '#c9b582', background: 'transparent',
    border: '1px solid rgba(217,181,74,0.4)', borderRadius: '4px', padding: '6px 12px', cursor: 'pointer', whiteSpace: 'nowrap',
  },
  actions: { marginTop: 'auto', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) auto', gap: '8px', alignItems: 'stretch' },
  desc: { margin: 0, fontSize: '13.5px', color: '#e2d5b4', lineHeight: 1.5 },
  play: { fontFamily: MONO, fontSize: '15px', letterSpacing: '4px', textTransform: 'uppercase', color: '#120e06',
    background: 'linear-gradient(180deg, #f6dc8a, #d9b54a)', border: '1px solid #f0d27a', borderRadius: '6px', padding: '12px 20px', cursor: 'pointer',
    boxShadow: '0 4px 18px rgba(217,181,74,0.3)',
  },
  // "How it was made", opened over the card so the card keeps its size
  panel: {
    position: 'absolute', inset: 0, zIndex: 2, display: 'flex', flexDirection: 'column', gap: '12px', padding: '14px 16px 16px', overflowY: 'auto',
    // opaque: the card under it must not show through (round 2: its title and buttons ghosted through the numbers)
    background: 'linear-gradient(180deg, #1a150b, #0a0907) #0c0a07', borderTop: `2px solid ${GOLD}`,
  },
  // drawn over the panel's last visible lines (not a mask: a mask would let the card under it show through)
  panelMore: { position: 'sticky', bottom: '-16px', flexShrink: 0, height: '48px', marginTop: '-48px', marginBottom: '-16px', pointerEvents: 'none',
    background: 'linear-gradient(180deg, rgba(10,9,7,0), #0a0907 85%)' },
  closeBtn: { background: 'transparent', border: '1px solid rgba(217,181,74,0.5)', color: GOLD, borderRadius: '4px', width: '28px', height: '28px', cursor: 'pointer', fontSize: '13px', flexShrink: 0 },
  allStats: { display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '12px 12px' },
  note: { margin: 0, fontSize: '13px', color: '#d8c89c', fontStyle: 'italic', lineHeight: 1.45 },
  prompt: { display: 'grid', gap: '5px', justifyItems: 'start', padding: '8px 12px', borderLeft: '2px solid rgba(180,140,255,0.6)', background: 'rgba(180,140,255,0.06)', borderRadius: '0 6px 6px 0' },
  promptText: { fontSize: '13px', color: '#f0e2bc', fontStyle: 'italic', lineHeight: 1.4 },
  tryBtn: { fontFamily: MONO, fontSize: '11px', letterSpacing: '1px', padding: '6px 11px', background: 'transparent', color: '#cdb4ff', border: '1px solid rgba(180,140,255,0.6)', borderRadius: '4px', cursor: 'pointer' },
  credits: { fontFamily: MONO, fontSize: '10px', color: '#8f8064', lineHeight: 1.5 },
  // the under-construction ribbon: a striped band across the cover's top-right corner, clipped by the cover
  // the band's centre sits 58px in from the corner along the diagonal, so the whole label shows inside the clip
  ribbonWrap: { position: 'absolute', top: 0, right: 0, width: '170px', height: '170px', overflow: 'hidden', pointerEvents: 'none' },
  ribbon: {
    position: 'absolute', top: '47px', left: '-8px', width: '240px', transform: 'rotate(45deg)', textAlign: 'center',
    background: HAZARD, padding: '4px 0', boxShadow: '0 3px 10px rgba(0,0,0,0.55)', borderTop: '1px solid rgba(255,230,160,0.6)', borderBottom: '1px solid rgba(0,0,0,0.6)',
  },
  ribbonText: {
    display: 'inline-block', fontFamily: MONO, fontSize: '9px', fontWeight: 'bold', letterSpacing: '1.2px', textTransform: 'uppercase', color: '#f6dc8a',
    background: 'rgba(14,11,5,0.92)', padding: '2px 8px', borderRadius: '2px',
  },
  coverNote: {
    position: 'absolute', left: '12px', right: '12px', bottom: '9px', fontSize: '12.5px', color: '#f6e2a8', fontStyle: 'italic', lineHeight: 1.3,
    textShadow: '0 1px 3px #000, 0 0 8px rgba(0,0,0,0.9)', paddingLeft: '9px', borderLeft: '3px solid #e8b53a',
    whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
  },
  panelConstruction: { borderRadius: '6px', overflow: 'hidden', border: '1px solid rgba(232,181,58,0.55)', background: 'rgba(232,181,58,0.08)', flexShrink: 0 },
  panelTape: { height: '6px', background: HAZARD },
  chipTag: {
    fontFamily: MONO, fontSize: '9px', letterSpacing: '1.2px', textTransform: 'uppercase', color: '#1a1408', background: '#e8b53a',
    borderRadius: '3px', padding: '2px 6px', whiteSpace: 'nowrap', flexShrink: 0, fontWeight: 'bold',
  },
  // the notice before Play
  noticeBack: {
    position: 'fixed', inset: 0, zIndex: 60, display: 'grid', placeItems: 'center', padding: '16px',
    background: 'rgba(5,4,2,0.72)', backdropFilter: 'blur(6px)', WebkitBackdropFilter: 'blur(6px)', fontFamily: SERIF,
  } as CSSProperties,
  noticeBox: {
    width: 'min(560px, 100%)', borderRadius: '12px', overflow: 'hidden', border: '1px solid rgba(232,181,58,0.7)', color: '#e8dcc0',
    background: 'linear-gradient(180deg, rgba(26,21,11,0.98), rgba(10,9,7,0.98))',
    boxShadow: '0 20px 70px rgba(0,0,0,0.75), 0 0 50px rgba(232,181,58,0.15)',
  },
  noticeArt: { position: 'relative', height: '150px', backgroundSize: 'cover', backgroundPosition: 'center', backgroundColor: '#14110b' },
  noticeArtShade: { position: 'absolute', inset: 0, background: 'linear-gradient(0deg, rgba(18,14,8,1) 0%, rgba(18,14,8,0.2) 60%, rgba(18,14,8,0.35) 100%)' },
  noticeTape: { position: 'absolute', left: 0, right: 0, bottom: 0, height: '10px', background: HAZARD, boxShadow: '0 -2px 8px rgba(0,0,0,0.5)' },
  noticeBody: { display: 'grid', gap: '10px', padding: '18px 24px 22px' },
  noticeKicker: { fontFamily: MONO, fontSize: '12px', letterSpacing: '3px', textTransform: 'uppercase', color: '#f2c45a' },
  noticeTitle: { fontSize: '28px', color: GOLD, lineHeight: 1.1 },
  noticeText: { margin: 0, fontSize: '17px', color: '#f0e2bc', lineHeight: 1.45 },
  noticeSmall: { margin: 0, fontSize: '13.5px', color: '#b3a582', fontStyle: 'italic', lineHeight: 1.45 },
  noticeActions: { display: 'grid', gridTemplateColumns: 'auto minmax(0, 1fr)', gap: '10px', marginTop: '6px' },
  noticeBtnBack: {
    fontFamily: MONO, fontSize: '13px', letterSpacing: '2px', textTransform: 'uppercase', color: '#c9b582', background: 'transparent',
    border: '1px solid rgba(217,181,74,0.45)', borderRadius: '6px', padding: '12px 18px', cursor: 'pointer',
  },
  chip: { display: 'flex', alignItems: 'center', gap: '10px', minWidth: 0 },
  chipArt: { width: '64px', aspectRatio: '16 / 9', flexShrink: 0, borderRadius: '4px', backgroundSize: 'cover', backgroundPosition: 'center', backgroundColor: '#14110b', border: '1px solid rgba(240,210,122,0.45)', boxShadow: '0 2px 8px rgba(0,0,0,0.6)' },
  chipTitle: { maxWidth: '100%', fontSize: 'clamp(14px, 1.15vw, 17px)', color: '#f0e2bc', textShadow: '0 1px 3px #000', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' },
  chipBy: { fontSize: '13px', color: '#b3a582', fontStyle: 'italic', textShadow: '0 1px 3px #000' },
};
