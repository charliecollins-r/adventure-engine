import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from 'react';
import type { GameOverResult } from '../engine/types';
import { resolveAsset } from '../engine/assetResolver';
import type { SecretsTally } from '../scoreLines';
import { wholeWordPieces } from '../wholeWords';

/**
 * The end screen (game_over). A death keeps the dark curtain with a red heading. A win is a celebration: the room
 * stays bright under a light warm wash, the card is a bright cream-and-gold panel with dark text, a big score line,
 * the ending's own picture framed on the card (game_over `image`), and a burst of confetti (game_over `celebrate`).
 */

/** Does this ending throw confetti? `celebrate` decides when set; otherwise wins do and deaths don't. */
export function shouldCelebrate(result: Pick<GameOverResult, 'won' | 'celebrate'>): boolean {
  return result.celebrate ?? result.won;
}

/** The win card's zoom on a short screen: its natural height (CSS px at zoom 1) into the height it may take, never
 *  above 1 and never below `min` (past that the overlay scrolls). The Marguerite's round 19: at 1280x720 the card ran
 *  past the screen, its picture's top cut off and Play again / Main menu over its inner border. */
export function cardFitZoom(natural: number, avail: number, min = 0.55): number {
  if (!(natural > 0) || !(avail > 0)) return 1;
  return Math.max(min, Math.min(1, avail / natural));
}

function prefersReducedMotion(): boolean {
  try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; }
}

// ── Confetti ──────────────────────────────────────────────────────────────────
const CONFETTI_COLORS = ['#f4c75a', '#ffdf80', '#f39a3c', '#e8613c', '#fff2c8', '#f4a7a0', '#d9822b', '#c94f4f'];
const CONFETTI_MS = 2600;

interface Bit { x: number; y: number; vx: number; vy: number; rot: number; vr: number; w: number; h: number; color: string; shape: 'rect' | 'disc' | 'star'; wobble: number; }

function star(ctx: CanvasRenderingContext2D, r: number) {
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = (Math.PI / 5) * i - Math.PI / 2;
    const rr = i % 2 === 0 ? r : r * 0.45;
    ctx.lineTo(Math.cos(a) * rr, Math.sin(a) * rr);
  }
  ctx.closePath();
  ctx.fill();
}

/** A ~2.6 s burst of warm confetti and a few gold stars, thrown up from two points and drifting down as it fades. */
export function Confetti() {
  const ref = useRef<HTMLCanvasElement>(null);
  const [running, setRunning] = useState(true);
  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas?.getContext('2d');
    if (!canvas || !ctx) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = window.innerWidth, H = window.innerHeight;
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    ctx.scale(dpr, dpr);
    const unit = Math.max(0.7, Math.min(1.6, Math.min(W, H) / 720));   // bigger bits on bigger screens
    const bits: Bit[] = [];
    const burst = (cx: number, n: number) => {
      for (let i = 0; i < n; i++) {
        const a = -Math.PI / 2 + (Math.random() - 0.5) * 1.5;
        const sp = (9 + Math.random() * 11) * unit;
        const s = Math.random();
        const shape: Bit['shape'] = s < 0.1 ? 'star' : s < 0.3 ? 'disc' : 'rect';
        bits.push({
          x: cx + (Math.random() - 0.5) * 40 * unit, y: H * 0.62 + (Math.random() - 0.5) * 30 * unit,
          vx: Math.cos(a) * sp, vy: Math.sin(a) * sp,
          rot: Math.random() * Math.PI, vr: (Math.random() - 0.5) * 0.35,
          w: (shape === 'star' ? 9 : 6 + Math.random() * 5) * unit, h: (4 + Math.random() * 4) * unit,
          color: shape === 'star' ? '#ffd65a' : CONFETTI_COLORS[(Math.random() * CONFETTI_COLORS.length) | 0],
          shape, wobble: Math.random() * Math.PI * 2,
        });
      }
    };
    burst(W * 0.28, 80);
    burst(W * 0.72, 80);
    const t0 = performance.now();
    let last = t0;
    let raf = 0;
    const frame = (now: number) => {
      const t = now - t0;
      const dt = Math.min(2, (now - last) / 16.67);
      last = now;
      ctx.clearRect(0, 0, W, H);
      const fade = t < CONFETTI_MS - 800 ? 1 : Math.max(0, (CONFETTI_MS - t) / 800);
      ctx.globalAlpha = fade;
      for (const b of bits) {
        b.vy += 0.32 * unit * dt;            // gravity
        b.vx *= 0.985 ** dt; b.vy *= 0.985 ** dt;   // air
        if (b.vy > 4.5 * unit) b.vy = 4.5 * unit;   // paper flutters, it doesn't drop like a stone
        b.wobble += 0.12 * dt;
        b.x += (b.vx + Math.sin(b.wobble) * 0.8 * unit) * dt; b.y += b.vy * dt;
        b.rot += b.vr * dt;
        ctx.save();
        ctx.translate(b.x, b.y);
        ctx.rotate(b.rot);
        ctx.fillStyle = b.color;
        if (b.shape === 'star') {
          ctx.shadowColor = 'rgba(255, 220, 120, 0.9)'; ctx.shadowBlur = 8 * unit;
          star(ctx, b.w);
        } else if (b.shape === 'disc') {
          ctx.beginPath(); ctx.arc(0, 0, b.h * 0.7, 0, Math.PI * 2); ctx.fill();
        } else {
          ctx.scale(1, Math.abs(Math.cos(b.wobble)) * 0.8 + 0.2);   // turning over as it falls
          ctx.fillRect(-b.w / 2, -b.h / 2, b.w, b.h);
        }
        ctx.restore();
      }
      if (t < CONFETTI_MS) raf = requestAnimationFrame(frame);
      else { ctx.clearRect(0, 0, W, H); setRunning(false); }
    };
    raf = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(raf);
  }, []);
  return (
    <canvas ref={ref} data-confetti={running ? 'on' : 'done'} aria-hidden
      style={{ position: 'fixed', inset: 0, width: '100vw', height: '100vh', pointerEvents: 'none', zIndex: 1002 }} />
  );
}

// ── Styles ────────────────────────────────────────────────────────────────────
const overlay: CSSProperties = {
  position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
  display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', zIndex: 1000,
  // no automatic hyphenation on an end card: words wrap whole (a hyphenated word is kept together too: Words)
  hyphens: 'manual', WebkitHyphens: 'manual',
};
/** Full screen, the death card's buttons and score grow with the picture (first-impression panel, Dec 27 2026: at
 *  1920x1080 they read about 11-12 px tall on a full-screen black card): 18 px on a 960-wide stage, about 24 at 1080p,
 *  never past 28. */
export function deathButtonPx(stageScale: number): number { return Math.max(18, Math.min(28, Math.round(12 * (stageScale || 1)))); }
/** Full screen, the death card's title fits in 88% of the picture's width on one line where it can (Halfmoon's
 *  first-room panel round 3, the Polish Lead: on a phone, 844x390, "REGULATION FIFTEEN" ran 698 px across a 693 px
 *  picture): Georgia's capitals are about 0.6 em wide plus the 6 px spacing; never past 56 px (3.5 rem), never under 26
 *  (a long title wraps at its spaces instead). */
export function deathTitlePx(stageScale: number, title: string): number {
  const room = 0.88 * 960 * (stageScale || 1);
  const fit = (room / Math.max(1, title.length) - 6) / 0.6;
  return Math.max(26, Math.min(56, Math.floor(fit)));
}
export function deathScorePx(stageScale: number): number { return Math.max(15, Math.min(22, Math.round(9.5 * (stageScale || 1)))); }

const deathStyles = {
  // 'safe center': on a short screen (a phone held sideways, the feedback box open) the card scrolls from its top
  // instead of being cut off above and below
  overlay: { ...overlay, backgroundColor: 'rgba(0, 0, 0, 0.88)', justifyContent: 'safe center', overflowY: 'auto', padding: '16px 0', boxSizing: 'border-box' } as CSSProperties,
  title: {
    fontSize: '3.5rem', fontFamily: '"Georgia", serif', letterSpacing: '6px', textTransform: 'uppercase', marginBottom: '16px', overflowWrap: 'anywhere', maxWidth: '92vw', textAlign: 'center',
    color: '#cc4444', textShadow: '0 0 30px rgba(204, 68, 68, 0.4)',
  } as CSSProperties,
  text: {
    fontSize: '1.1rem', fontFamily: '"Georgia", serif', color: '#c8b890', marginBottom: '32px', textAlign: 'center',
    maxWidth: '500px', lineHeight: '1.6',
  } as CSSProperties,
  score: { fontSize: '0.9rem', fontFamily: '"Georgia", serif', color: '#c0a030', marginTop: '-16px', marginBottom: '24px', letterSpacing: '1px' } as CSSProperties,
  button: {
    padding: '0.55em 1.55em', fontSize: 'max(18px, 1em)', fontFamily: '"Georgia", serif', color: '#c0a030', backgroundColor: '#2a1a10',
    border: '2px solid #3a2a18', borderRadius: '4px', cursor: 'pointer',
  } as CSSProperties,
};

const WIN_CSS = `
@keyframes ae-win-fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes ae-win-pop { 0% { opacity: 0; transform: translateY(18px) scale(0.92); } 60% { opacity: 1; transform: translateY(-3px) scale(1.015); } 100% { opacity: 1; transform: none; } }
@keyframes ae-win-shine { 0%,100% { box-shadow: 0 0 0 5px rgba(255,236,180,0.35), 0 22px 60px rgba(70,35,0,0.45), 0 0 70px rgba(255,200,90,0.45); }
  50% { box-shadow: 0 0 0 5px rgba(255,236,180,0.5), 0 22px 60px rgba(70,35,0,0.45), 0 0 110px rgba(255,210,110,0.75); } }
[data-win-card] button { transition: transform 0.12s ease, filter 0.12s ease; }
[data-win-card] button:hover, [data-win-card] button:focus-visible { transform: translateY(-1px); filter: brightness(1.08); outline: none; }
@media (prefers-reduced-motion: reduce) { [data-win-card], [data-game-over="win"] { animation: none !important; } }
`;

const win = {
  overlay: {
    ...overlay, animation: 'ae-win-fade 0.9s ease-out both', padding: '2vh 4vw', boxSizing: 'border-box',
    // the card is zoomed to fit (cardFitZoom); only past its floor does the overlay scroll (the card's margin: auto
    // keeps its top reachable then, where centring would cut it off)
    justifyContent: 'flex-start', overflowY: 'auto',
    // no dark curtain: the room stays bright under a light warm wash, a little deeper at the edges
    background: 'radial-gradient(ellipse at 50% 48%, rgba(255,232,170,0.30) 0%, rgba(255,205,120,0.16) 55%, rgba(90,45,10,0.30) 100%)',
  } as CSSProperties,
  card: {
    position: 'relative', boxSizing: 'border-box', width: 'min(92vw, clamp(440px, 44vw, 860px))', margin: 'auto 0', flexShrink: 0,
    display: 'flex', flexDirection: 'column', alignItems: 'center', textAlign: 'center',
    padding: 'clamp(16px, 2.4vh, 34px) clamp(18px, 2.6vw, 48px) clamp(18px, 2.8vh, 38px)',
    background: 'linear-gradient(180deg, #fffaf0 0%, #fbeccb 55%, #f3d99c 100%)',
    border: '3px solid #c8952e', borderRadius: 16, color: '#3b2410', fontFamily: '"Georgia", serif',
    animation: 'ae-win-pop 0.7s cubic-bezier(.2,.8,.3,1.2) both, ae-win-shine 3.2s ease-in-out 0.7s infinite',
  } as CSSProperties,
  inner: { position: 'absolute', inset: 6, border: '1px solid rgba(176, 124, 34, 0.45)', borderRadius: 11, pointerEvents: 'none' } as CSSProperties,
  frame: {
    boxSizing: 'border-box', width: '100%', marginBottom: 'clamp(10px, 1.8vh, 22px)', padding: 5, borderRadius: 10,
    background: 'linear-gradient(135deg, #d9a640, #a8731c 50%, #e7bd5a)',
    boxShadow: '0 6px 18px rgba(80, 45, 5, 0.35)',
  } as CSSProperties,
  title: {
    fontSize: 'clamp(1.9rem, 3.3vw, 3.6rem)', letterSpacing: '0.12em', textTransform: 'uppercase', lineHeight: 1.1, overflowWrap: 'anywhere',
    color: '#8a4f0e', textShadow: '0 1px 0 #fff6dc, 0 0 18px rgba(255, 196, 80, 0.55)', margin: '0 0 clamp(8px, 1.4vh, 16px)',
  } as CSSProperties,
  text: {
    fontSize: 'clamp(1.02rem, 1.3vw, 1.45rem)', lineHeight: 1.55, color: '#3b2410', maxWidth: '40em', overflowWrap: 'anywhere',
    margin: '0 0 clamp(12px, 2vh, 24px)',
  } as CSSProperties,
  /** The narrator's closing line: set apart from the hero's words, in his storyteller's italic. */
  closing: {
    fontSize: 'clamp(0.98rem, 1.2vw, 1.35rem)', lineHeight: 1.5, color: '#6b4514', fontStyle: 'italic', maxWidth: '38em',
    margin: 'calc(-1 * clamp(4px, 1vh, 12px)) 0 clamp(12px, 2vh, 24px)',
  } as CSSProperties,
  score: {
    display: 'inline-flex', alignItems: 'center', gap: '0.5em', fontWeight: 'bold',
    fontSize: 'clamp(1.25rem, 1.8vw, 2rem)', color: '#5a3206', letterSpacing: '0.03em',
    padding: '0.3em 1.1em', borderRadius: 999, margin: '0 0 clamp(14px, 2.4vh, 28px)',
    background: 'linear-gradient(180deg, #ffe39a, #f2c55a)', border: '2px solid #c8952e',
    boxShadow: 'inset 0 1px 0 #fff4cf, 0 3px 10px rgba(120, 70, 10, 0.3)',
  } as CSSProperties,
  star: { color: '#c97a12', fontSize: '0.85em' } as CSSProperties,
  secrets: { width: '100%', margin: '0 0 clamp(14px, 2.4vh, 28px)', display: 'grid', gap: 'clamp(4px, 0.7vh, 8px)', justifyItems: 'center' } as CSSProperties,
  secretsHead: { fontSize: 'clamp(0.95rem, 1.15vw, 1.25rem)', color: '#5a3608', fontWeight: 600, letterSpacing: '0.02em' } as CSSProperties,
  secretsPoints: { fontWeight: 400, fontStyle: 'italic', color: '#6a3e0c' } as CSSProperties,
  secretsRow: { display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '6px', width: '92%' } as CSSProperties,
  secretFound: { fontSize: 'clamp(0.8rem, 0.95vw, 1rem)', color: '#5a3608', background: '#fbe7b4', border: '1px solid #c8952e', borderRadius: 999, padding: '2px 10px' } as CSSProperties,
  secretUnfound: { fontSize: 'clamp(0.8rem, 0.95vw, 1rem)', color: '#8a6a3c', border: '1px dashed #c8a46a', borderRadius: 999, padding: '2px 10px', letterSpacing: '0.08em' } as CSSProperties,
  /** The bonus line, set like the secrets' head under it (Follow the Water's polish round 2: one tally in italic and
   *  the next in bold read as two styles on one card). */
  bonus: { fontSize: 'clamp(0.95rem, 1.15vw, 1.25rem)', fontWeight: 600, letterSpacing: '0.02em', color: '#5a3608',
    margin: '0 0 clamp(14px, 2.4vh, 28px)' } as CSSProperties,
  buttons: { display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 12 } as CSSProperties,
  primary: {
    padding: '0.55em 1.5em', fontSize: 'clamp(16px, 1.15vw, 20px)', fontFamily: '"Georgia", serif', cursor: 'pointer',
    color: '#fff6dc', background: 'linear-gradient(180deg, #a5661a, #7c4a10)', border: '2px solid #6a3e0c', borderRadius: 8,
    boxShadow: '0 3px 8px rgba(90, 50, 5, 0.35)',
  } as CSSProperties,
  secondary: {
    padding: '0.55em 1.5em', fontSize: 'clamp(16px, 1.15vw, 20px)', fontFamily: '"Georgia", serif', cursor: 'pointer',
    color: '#6a3e0c', background: '#fff4d6', border: '2px solid #c8952e', borderRadius: 8,
  } as CSSProperties,
};

/** End-card words with each hyphenated word kept whole (wholeWords.ts): plain text nodes, never HTML. */
function Words({ text }: { text: string }) {
  return <>{wholeWordPieces(text).map((p, i) => (p.whole ? <span key={i} style={{ whiteSpace: 'nowrap' }}>{p.text}</span> : p.text))}</>;
}

export interface EndScreenProps {
  result: GameOverResult;
  adventureId: string;
  /** The score line ("Score: 7 of 20"), or null when the adventure keeps no score. */
  scoreLine: string | null;
  /** The bonus line ("Secret giggles: 2 of 6", setting.bonus_format), under the score on the win card only (a death
   *  card never shows it); null when there is none. */
  bonusLine?: string | null;
  /** setting.secrets: the tally under the score (how many of how many, found titles, the rest "???"), win card only. */
  secrets?: SecretsTally | null;
  /** Full-screen play: the death card's text grows with the picture's scale. */
  fullscreen: boolean;
  stageScale: number;
  /** Death only: "Restart from …" (a checkpoint). */
  checkpointLabel?: string | null;
  onCheckpoint?: () => void;
  /** Death only: Undo last move, when allowed. */
  onUndo?: (() => void) | null;
  /** Death only: Restore a saved game (☰ Save game), when there is one. */
  onRestore?: (() => void) | null;
  /** null: no restart here (a co-op guest: the host restarts for everyone). */
  onRestart: (() => void) | null;
  onExit: () => void;
  /** The exit button's words (default "Main menu"). */
  exitLabel?: string;
  /** The optional feedback under the buttons (telemetry.ts `feedback`): sent only on its Send click; absent when
   *  telemetry is off (Do Not Track, the Privacy toggle, the dev server). */
  onFeedback?: (f: { rating?: number; text?: string }) => void;
}

/**
 * "Anything we should fix?" on an end card: a small link that opens a 1-5 rating and a plain text box (500
 * characters). Nothing is sent until Send is clicked; the words are never shown back anywhere (telemetry.ts cleans
 * and caps them). Keys typed here stay here: the game's keys ignore a textarea.
 */
export function FeedbackBox({ tone, onSend, onLayout }: { tone: 'win' | 'death'; onSend: (f: { rating?: number; text?: string }) => void; onLayout?: () => void }) {
  const [open, setOpen] = useState(false);
  const [rating, setRating] = useState(0);
  const [text, setText] = useState('');
  const [sent, setSent] = useState(false);
  const layout = useRef(onLayout);
  layout.current = onLayout;
  useEffect(() => { layout.current?.(); }, [open, sent]);
  const win = tone === 'win';
  const ink = win ? '#6a3e0c' : '#c8b890';
  const line = win ? 'rgba(176, 124, 34, 0.6)' : 'rgba(192, 160, 48, 0.45)';
  const small: CSSProperties = { fontFamily: '"Georgia", serif', fontSize: '14px', color: ink };
  if (sent) return <div data-feedback-sent style={{ ...small, marginTop: 14, opacity: 0.85 }}>Thank you. It helps.</div>;
  if (!open) {
    return (
      <button data-feedback-open type="button" onClick={() => setOpen(true)}
        style={{ ...small, marginTop: 14, background: 'none', border: 'none', textDecoration: 'underline', textUnderlineOffset: 3, cursor: 'pointer', opacity: 0.8, padding: 4 }}>
        Anything we should fix? (optional)
      </button>
    );
  }
  const send = () => { onSend({ ...(rating ? { rating } : {}), ...(text.trim() ? { text: text.slice(0, 500) } : {}) }); setSent(true); };
  return (
    <div data-feedback style={{ marginTop: 14, width: 'min(420px, 88vw)', display: 'grid', gap: 8, justifyItems: 'center' }}
      onKeyDown={(e) => e.stopPropagation()}>
      <div role="radiogroup" aria-label="How was it? 1 to 5" style={{ display: 'flex', gap: 4, alignItems: 'center', ...small }}>
        <span style={{ marginRight: 6 }}>How was it?</span>
        {[1, 2, 3, 4, 5].map((n) => (
          <button key={n} type="button" role="radio" aria-checked={rating === n} aria-label={`${n} of 5`} data-feedback-star={n}
            onClick={() => setRating(rating === n ? 0 : n)}
            style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '20px', lineHeight: 1, padding: '2px 3px', color: n <= rating ? (win ? '#c97a12' : '#e0b040') : line }}>
            {n <= rating ? '★' : '☆'}
          </button>
        ))}
      </div>
      <textarea data-feedback-text value={text} maxLength={500} rows={3} aria-label="Anything we should fix? (optional)"
        placeholder="Anything we should fix? (optional)" onChange={(e) => setText(e.target.value)}
        style={{ ...small, width: '100%', boxSizing: 'border-box', resize: 'vertical', padding: '8px 10px', borderRadius: 6,
          border: `1px solid ${line}`, background: win ? 'rgba(255, 250, 235, 0.9)' : 'rgba(20, 14, 8, 0.85)', color: win ? '#3b2410' : '#e8dcc0' }} />
      <div style={{ display: 'flex', gap: 10, alignItems: 'center', ...small, fontSize: '12px', opacity: 0.85 }}>
        <span>Anonymous. Please don't include personal details.</span>
        <button data-feedback-send type="button" disabled={!rating && !text.trim()} onClick={send}
          style={{ ...small, padding: '4px 14px', borderRadius: 6, cursor: 'pointer', border: `1px solid ${line}`, background: win ? '#fff4d6' : '#2a1a10', opacity: !rating && !text.trim() ? 0.5 : 1 }}>
          Send
        </button>
      </div>
    </div>
  );
}

export function EndScreen(props: EndScreenProps) {
  return props.result.won ? <WinScreen {...props} /> : <DeathScreen {...props} />;
}

function WinScreen({ result, adventureId, scoreLine, bonusLine, secrets, onRestart, onExit, exitLabel, onFeedback }: EndScreenProps) {
  const [celebrate] = useState(() => shouldCelebrate(result) && !prefersReducedMotion());
  const fit = result.imageFit ?? 'cover';
  const picMax = result.closing ? '31vh' : '44vh';
  // a short screen (1280x720, 1366x657): the whole card is zoomed down to fit inside the overlay's padding, so its
  // picture, words and buttons all show inside its border (cardFitZoom). Measured again on a resize and when the
  // picture loads.
  const cardRef = useRef<HTMLDivElement>(null);
  const zoomRef = useRef(1);
  const [zoom, setZoom] = useState(1);
  const fitCard = () => {
    const el = cardRef.current;
    if (!el) return;
    // offsetHeight: the card's layout height at zoom 1, whatever zoom it wears now, and untouched by its pop-in
    // transform (a bounding rect read mid-animation is 8% short)
    const natural = el.offsetHeight;
    const next = cardFitZoom(natural, window.innerHeight * 0.96);
    if (Math.abs(next - zoomRef.current) > 0.004) { zoomRef.current = next; setZoom(next); }
  };
  useLayoutEffect(() => {
    fitCard();
    window.addEventListener('resize', fitCard);
    return () => window.removeEventListener('resize', fitCard);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return (
    <div data-game-over="win" style={win.overlay}>
      <style>{WIN_CSS}</style>
      <div ref={cardRef} data-win-card data-card-zoom={zoom.toFixed(3)} style={{ ...win.card, ...(zoom < 1 ? { zoom } : null) }} role="dialog" aria-label={result.title ?? 'You Escaped'}>
        <div style={win.inner} />
        {result.image && (
          <div style={win.frame}>
            <img data-end-image src={resolveAsset(adventureId, result.image)} alt="" onLoad={fitCard}
              style={{
                display: 'block', width: '100%', borderRadius: 6, background: '#2a1a0c',
                // a framed illustration: 16:9 and cropped ("cover"), or the whole picture at its own shape ("contain"),
                // never taller than leaves room for the words and buttons
                // (a narrator's closing line takes a line or two more: the picture gives up the room)
                ...(fit === 'cover' ? { aspectRatio: '16 / 9', objectFit: 'cover', maxHeight: picMax } : { height: 'auto', maxHeight: picMax, objectFit: 'contain' }),
              }} />
          </div>
        )}
        <div style={win.title}><Words text={result.title ?? 'You Escaped'} /></div>
        <div style={win.text}><Words text={result.text} /></div>
        {result.closing && <div data-end-closing style={win.closing}><Words text={result.closing} /></div>}
        {scoreLine && (
          <div data-end-score style={{ ...win.score, ...(bonusLine ? { marginBottom: 'clamp(6px, 1vh, 12px)' } : null) }}><span style={win.star}>★</span>{scoreLine}<span style={win.star}>★</span></div>
        )}
        {bonusLine && <div data-end-bonus style={{ ...win.bonus, ...(secrets ? { marginBottom: 'clamp(4px, 0.8vh, 10px)' } : null) }}>{bonusLine}</div>}
        {secrets && (
          <div data-end-secrets style={win.secrets}>
            <div style={win.secretsHead}>{secrets.head}{secrets.points && <span style={win.secretsPoints}> · {secrets.points}</span>}</div>
            <div style={win.secretsRow}>
              {secrets.entries.map((e, i) => (
                <span key={i} data-secret={e.found ? 'found' : 'unfound'} style={e.found ? win.secretFound : win.secretUnfound}>{e.found ? '✦ ' : ''}{e.title}</span>
              ))}
            </div>
          </div>
        )}
        <div style={win.buttons}>
          {onRestart && <button style={win.primary} onClick={onRestart} autoFocus>Play again</button>}
          <button style={win.secondary} onClick={onExit}>{exitLabel ?? 'Main menu'}</button>
        </div>
        {onFeedback && <FeedbackBox tone="win" onSend={onFeedback} onLayout={fitCard} />}
      </div>
      {celebrate && <Confetti />}
    </div>
  );
}

function DeathScreen({ result, adventureId, scoreLine, fullscreen, stageScale, checkpointLabel, onCheckpoint, onUndo, onRestore, onRestart, onExit, exitLabel, onFeedback }: EndScreenProps) {
  const [celebrate] = useState(() => shouldCelebrate(result) && !prefersReducedMotion());   // a joke death may opt in
  return (
    <div data-game-over="death" style={{ ...deathStyles.overlay, ...(result.image ? { background: '#000' } : {}) }}>
      {result.image && (<>
        <img data-end-image src={resolveAsset(adventureId, result.image)} alt=""
          style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: result.imageFit ?? 'cover', zIndex: -1, pointerEvents: 'none' }} />
        {/* a readable pool of shade behind the text in the middle; the picture stays clear toward the edges */}
        <div style={{ position: 'absolute', inset: 0, zIndex: -1, pointerEvents: 'none',
          background: 'radial-gradient(ellipse 46% 34% at 50% 50%, rgba(0,0,0,0.84) 0%, rgba(0,0,0,0.68) 55%, rgba(0,0,0,0.25) 100%)' }} />
      </>)}
      <div data-end-title style={{ ...deathStyles.title, ...(fullscreen ? { fontSize: `${deathTitlePx(stageScale, result.title ?? 'Game Over')}px`, maxWidth: Math.round(0.88 * 960 * (stageScale || 1)) } : {}) }}>{result.title ?? 'Game Over'}</div>
      <div style={{ ...deathStyles.text, ...(fullscreen ? { fontSize: `${Math.max(18, Math.round(540 * stageScale * 0.024))}px`, maxWidth: Math.round(600 * Math.max(1, stageScale * 0.8)) } : {}) }}><Words text={result.text} /></div>
      {result.closing && <div data-end-closing style={{ ...deathStyles.text, fontStyle: 'italic', opacity: 0.85 }}><Words text={result.closing} /></div>}
      {scoreLine && <div data-end-score style={{ ...deathStyles.score, ...(fullscreen ? { fontSize: `${deathScorePx(stageScale)}px` } : {}) }}>{scoreLine}</div>}
      <div data-end-buttons style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', justifyContent: 'center',
        ...(fullscreen ? { fontSize: `${deathButtonPx(stageScale)}px` } : {}) }}>
        {checkpointLabel && onCheckpoint && (
          <button style={{ ...deathStyles.button, borderColor: '#c0a030' }} onClick={onCheckpoint} data-checkpoint autoFocus>
            Restart from {checkpointLabel}
          </button>
        )}
        {onUndo && (
          <button style={{ ...deathStyles.button, borderColor: '#c0a030' }} onClick={onUndo} data-undo autoFocus>
            Undo last move
          </button>
        )}
        {onRestore && <button style={deathStyles.button} onClick={onRestore} data-end-restore>Restore</button>}
        {onRestart && <button style={deathStyles.button} onClick={onRestart}>Restart</button>}
        <button style={deathStyles.button} onClick={onExit}>{exitLabel ?? 'Main menu'}</button>
      </div>
      {onFeedback && <FeedbackBox tone="death" onSend={onFeedback} />}
      {celebrate && <Confetti />}
    </div>
  );
}
