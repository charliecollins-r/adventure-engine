/**
 * The password screen (setting.passwords), like an old console game's: big letter tiles the player types into, and
 * Go. A code opens a fresh game in a later state; a wrong one says so kindly. Opened from an adventure's card on the
 * Play page and from the in-game ☰ menu, which also lists the codes this player has reached. Keyboard first (type,
 * Enter, Esc); a tap on the tiles brings up a phone's keyboard. See ADVENTURE_SCHEMA → Passwords.
 */
import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { CODE_MAX, normalizeCode } from '../engine/passwords';
import { playUiSound } from '../uiSound';

export interface ReachedCode { id: string; title: string; code: string }

const MONO = 'ui-monospace, Menlo, Consolas, monospace';
const SERIF = '"Georgia", "Times New Roman", serif';

/** The tiles a password screen shows: the adventure's longest code (spaces and hyphens left out), at least 4. */
export function codeLength(passwords: { code: string }[]): number | undefined {
  const n = Math.max(0, ...passwords.map((p) => normalizeCode(p.code).replace(/[^A-Z0-9]/g, '').length));
  return n ? Math.max(4, Math.min(CODE_MAX, n)) : undefined;
}

export function PasswordScreen({ adventure, onTry, onClose, reached = [], tone = 'game', length }: {
  /** The adventure's title, shown at the top. */
  adventure: string;
  /** Try a code: null when it opened (the screen goes), else the line to show. */
  onTry: (code: string) => Promise<string | null> | string | null;
  onClose: () => void;
  /** The codes this player has reached so far (the ☰ menu's Codes): shown under the tiles, a click fills them in. */
  reached?: ReachedCode[];
  /** "menu" when it opens from an adventure's card: the menu's gold and dark wood instead of the game's console blue
   *  (round 3: a royal-blue box on the gold front door read as another template). */
  tone?: 'game' | 'menu';
  /** How many tiles: the adventure's longest code (codeLength); default 6. More appear as he types past them. */
  length?: number;
}) {
  const m = tone === 'menu';
  const [typed, setTyped] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [shake, setShake] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    input.current?.focus();
    return () => { opener?.focus?.(); };
  }, []);

  const code = normalizeCode(typed).replace(/[^A-Z0-9]/g, '').slice(0, CODE_MAX);
  // the adventure's longest code (length) is exactly that many tiles until he types past it; unknown: six and one more
  const slots = length ? Math.max(length, Math.min(CODE_MAX, code.length > length ? code.length + 1 : 0)) : Math.max(6, Math.min(CODE_MAX, code.length + 1));
  const close = () => { playUiSound('back'); onClose(); };
  const submit = async () => {
    if (busy) return;
    if (!code) { setError('Type the code first: letters and numbers, as the game showed it.'); return; }
    setBusy(true);
    const err = await onTry(code);
    setBusy(false);
    if (err) {
      playUiSound('back');
      setError(err);
      setShake((n) => n + 1);
      input.current?.focus();
      input.current?.select();
    } else {
      playUiSound('select');
    }
  };

  return (
    <div data-code-backdrop data-code-tone={tone} style={m ? { ...st.backdrop, ...mt.backdrop } : st.backdrop} onMouseDown={(e) => { if (e.target === e.currentTarget) close(); }}
      onKeyDown={(e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } }}>
      <style>{CSS}</style>
      <div data-code-screen role="dialog" aria-modal="true" aria-labelledby="ae-code-title" style={m ? { ...st.panel, ...mt.panel } : st.panel}>
        <div style={m ? { ...st.kicker, ...mt.kicker } : st.kicker}>{adventure}</div>
        <div id="ae-code-title" style={m ? { ...st.title, ...mt.title } : st.title}>Enter a code</div>
        <div style={m ? { ...st.lead, ...mt.lead } : st.lead}>Each code starts a new game at a point you have reached. The game shows you one at each milestone: write it down.</div>

        <label data-code-tiles key={shake} className={shake ? 'ae-code-shake' : undefined} style={st.tiles}>
          {Array.from({ length: slots }, (_, i) => (
            <span key={i} data-code-tile style={{ ...st.tile, ...(m ? mt.tile : null), ...(i === code.length ? st.tileCursor : null), ...(code[i] ? (m ? mt.tileFull : st.tileFull) : null) }}>
              {code[i] ?? (i === code.length ? <span className="ae-code-caret">▮</span> : '')}
            </span>
          ))}
          <input ref={input} data-code-input aria-label="Code" value={code} autoComplete="off" autoCorrect="off" autoCapitalize="characters" spellCheck={false}
            inputMode="text" maxLength={CODE_MAX + 4} style={st.input}
            onChange={(e) => {
              const next = normalizeCode(e.target.value).replace(/[^A-Z0-9]/g, '').slice(0, CODE_MAX);
              if (next.length > code.length) playUiSound('hover');
              setTyped(next);
              setError(null);
            }}
            onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); void submit(); } }} />
        </label>

        <div style={m ? { ...st.hint, ...mt.lead } : st.hint}>Letters and numbers, no spaces.</div>
        <div data-code-error aria-live="polite" style={{ ...st.error, visibility: error ? 'visible' : 'hidden' }}>{error ?? ' '}</div>

        <div style={st.buttons}>
          <button data-code-close onClick={close} style={m ? { ...st.back, ...mt.back } : st.back}>‹ Back</button>
          <button data-code-go onClick={() => void submit()} disabled={busy} style={{ ...st.go, ...(code ? null : st.goIdle) }}>{busy ? 'Opening…' : 'Go ▶'}</button>
        </div>

        {reached.length > 0 && (
          <div data-code-reached style={st.reached}>
            <div style={st.reachedHead}>Codes you have reached</div>
            {reached.map((r) => (
              <button key={r.id} data-code-pick={r.id} style={st.pick} title="Fill in this code" onClick={() => { setTyped(normalizeCode(r.code)); setError(null); input.current?.focus(); }}>
                <span style={st.pickCode}>{r.code}</span><span style={st.pickTitle}>{r.title}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

/** The line a wrong code gets: kind, and a hint when it can't be one (0 and 1 are never used). */
export function wrongCodeLine(code: string, adventure: string): string {
  if (/[01]/.test(code)) return 'Codes never use 0 or 1. Was that an O or an I?';
  return `That code doesn't open anything in ${adventure}. Check each letter and try again.`;
}

/**
 * The password reveal: a banner over the game ("Password PEPPER · write it down"), drawn like the win card (cream and
 * gold, serif), never in the subtitle band: `at` says which edge of the picture it sits at (the player puts it at the
 * top while the lines are at the bottom, and the other way round). `young` (metadata.audience "young") keeps it up
 * a little longer. The player shows it only once the game is at rest (AdventureEngine.isAtRest).
 */
export function PasswordReveal({ title, code, onDone, at = 'top', young = false, x0 }: {
  title: string; code: string; onDone: () => void; at?: 'top' | 'bottom'; young?: boolean;
  /** its left edge as a fraction of the picture, when the player slid it aside off the hero (else centred) */
  x0?: number;
}) {
  // the caller's onDone is a new function each render: keep the latest in a ref, so a re-render never restarts the
  // 9 s timer (it once did on every frame, and the first code stayed on screen for the whole game)
  const done = useRef(onDone);
  done.current = onDone;
  useEffect(() => { const t = window.setTimeout(() => done.current(), young ? 12000 : 9000); return () => window.clearTimeout(t); }, [young]);
  return (
    <div data-code-reveal data-code-reveal-at={at} role="status" style={{ ...st.reveal, ...(at === 'bottom' ? st.revealBottom : null), ...(x0 !== undefined ? { left: `${(x0 * 100).toFixed(1)}%`, transform: 'none', animation: 'ae-code-in-aside 0.35s ease-out both' } : null) }} data-code-reveal-aside={x0 !== undefined ? '' : undefined} onClick={onDone}>
      <style>{CSS}</style>
      <div style={st.revealInner} />
      <div style={st.revealKicker}>Password</div>
      <div data-code-reveal-code style={st.revealCode}>{code}</div>
      <div style={st.revealTitle}>{title}</div>
      <div style={st.revealNote}>Write it down: it brings you back here. (In the menu ☰ under Codes, too.)</div>
    </div>
  );
}

const CSS = `
@keyframes ae-code-blink { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0; } }
@keyframes ae-code-shake { 0%, 100% { transform: translateX(0); } 20% { transform: translateX(-9px); } 40% { transform: translateX(8px); } 60% { transform: translateX(-6px); } 80% { transform: translateX(4px); } }
@keyframes ae-code-in { from { transform: translate(-50%, -18px); opacity: 0; } to { transform: translate(-50%, 0); opacity: 1; } }
@keyframes ae-code-in-aside { from { transform: translate(0, -18px); opacity: 0; } to { transform: translate(0, 0); opacity: 1; } }
.ae-code-caret { animation: ae-code-blink 1s steps(1) infinite; }
.ae-code-shake { animation: ae-code-shake 0.4s ease-out; }
[data-code-pick]:hover, [data-code-pick]:focus-visible { border-color: #f0d27a !important; background: rgba(240,210,122,0.12) !important; outline: none; }
[data-code-go]:hover, [data-code-go]:focus-visible { filter: brightness(1.12); outline: 2px solid #fff6d0; outline-offset: 2px; }
[data-code-close]:hover, [data-code-close]:focus-visible { color: #f0d27a !important; border-color: #f0d27a !important; outline: none; }
[data-code-tiles]:focus-within [data-code-tile] { border-color: #8fb4ff; }
@media (prefers-reduced-motion: reduce) { .ae-code-caret, .ae-code-shake, [data-code-reveal] { animation: none !important; } }
`;

/** The menu tone's overrides (gold, dark wood, serif), the same family as the adventure cards and the notices. */
const mt: Record<string, CSSProperties> = {
  backdrop: { background: 'rgba(5,4,2,0.78)', backdropFilter: 'blur(6px)' },
  panel: { background: 'linear-gradient(180deg, #1a150b, #0a0907)', border: '1px solid rgba(240,210,122,0.7)', borderRadius: '12px', boxShadow: '0 20px 70px rgba(0,0,0,0.75), 0 0 50px rgba(217,181,74,0.15)', color: '#e8dcc0', fontFamily: SERIF },
  kicker: { color: '#c9b582' },
  title: { textShadow: '0 0 18px rgba(240,210,122,0.35)' },
  lead: { color: '#d8ccae' },
  tile: { background: '#0c0a07', border: '2px solid rgba(217,181,74,0.45)' },
  tileFull: { background: '#2a2110', borderColor: '#d9b54a', color: '#fff6d0', textShadow: '0 2px 0 #000' },
  back: { color: '#c9b582', border: '1px solid rgba(217,181,74,0.45)' },
};

const st: Record<string, CSSProperties> = {
  backdrop: { position: 'fixed', inset: 0, zIndex: 60, background: 'rgba(4,6,14,0.82)', backdropFilter: 'blur(3px)', display: 'grid', placeItems: 'center', padding: '16px', boxSizing: 'border-box' },
  panel: { width: 'min(620px, 100%)', maxHeight: '100%', overflowY: 'auto', boxSizing: 'border-box', padding: 'clamp(18px, 3vh, 30px) clamp(16px, 3vw, 34px)', display: 'grid', gap: '14px', justifyItems: 'center', textAlign: 'center',
    background: 'linear-gradient(180deg, #1a2a6c 0%, #101a48 55%, #0a1030 100%)', border: '4px double #e8e4ff', borderRadius: '6px', boxShadow: '0 0 0 3px #0a1030, 0 24px 70px rgba(0,0,0,0.75)', color: '#e8e4ff' },
  kicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', textTransform: 'uppercase', color: '#9fb4ff' },
  title: { fontFamily: SERIF, fontSize: 'clamp(26px, 4vw, 36px)', color: '#f0d27a', letterSpacing: '1px', textShadow: '0 3px 0 #0a1030' },
  lead: { fontSize: '14px', lineHeight: 1.5, color: '#c8ccf0', maxWidth: '44ch' },
  tiles: { position: 'relative', display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '8px', padding: '8px 4px', cursor: 'text' },
  tile: { width: 'clamp(30px, 7vw, 42px)', height: 'clamp(40px, 9vw, 54px)', display: 'grid', placeItems: 'center', boxSizing: 'border-box', fontFamily: MONO, fontSize: 'clamp(18px, 4vw, 26px)', fontWeight: 700, color: '#ffffff',
    background: '#060a22', border: '2px solid #4a5aa8', borderRadius: '4px', boxShadow: 'inset 0 -4px 0 rgba(0,0,0,0.45)' },
  tileFull: { background: '#22337c', borderColor: '#9fb4ff', color: '#fff6d0', textShadow: '0 2px 0 #060a22' },
  tileCursor: { borderColor: '#f0d27a', color: '#f0d27a' },
  input: { position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0, border: 'none', fontSize: '16px', cursor: 'text', caretColor: 'transparent' },
  hint: { marginTop: '-8px', fontSize: '12px', color: '#a8b0e0' },
  error: { minHeight: '1.4em', fontSize: '14px', lineHeight: 1.4, color: '#ffc8a0', maxWidth: '46ch' },
  buttons: { display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' },
  back: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', padding: '0.9em 1.4em', background: 'transparent', color: '#c8ccf0', border: '2px solid #4a5aa8', borderRadius: '4px', cursor: 'pointer' },
  go: { fontFamily: MONO, fontSize: '14px', letterSpacing: '3px', textTransform: 'uppercase', padding: '0.85em 2em', background: '#f0d27a', color: '#120e06', border: '2px solid #fff6d0', borderRadius: '4px', cursor: 'pointer', boxShadow: '0 4px 0 #8a6a1a' },
  goIdle: { opacity: 0.7 },
  reached: { width: '100%', display: 'grid', gap: '6px', marginTop: '4px', paddingTop: '12px', borderTop: '1px solid rgba(159,180,255,0.3)' },
  reachedHead: { fontFamily: MONO, fontSize: '10px', letterSpacing: '2px', textTransform: 'uppercase', color: '#9fb4ff' },
  pick: { display: 'flex', alignItems: 'baseline', gap: '14px', textAlign: 'left', padding: '8px 12px', background: 'rgba(6,10,34,0.6)', border: '1px solid #33408a', borderRadius: '4px', color: '#e8e4ff', cursor: 'pointer' },
  pickCode: { fontFamily: MONO, fontSize: '14px', letterSpacing: '2px', color: '#fff6d0', whiteSpace: 'nowrap' },
  pickTitle: { fontSize: '13px', color: '#c8ccf0' },
  // the win card's skin (EndScreen): cream paper, a gold rule, a serif hand
  reveal: { position: 'fixed', left: '50%', top: '9%', transform: 'translate(-50%, 0)', zIndex: 55, width: 'max-content', minWidth: 'min(360px, 80%)', maxWidth: 'min(560px, 62%)', boxSizing: 'border-box', padding: '12px 26px 14px', display: 'grid', gap: '4px', justifyItems: 'center', textAlign: 'center',
    background: 'linear-gradient(180deg, #fffaf0 0%, #fbeccb 60%, #f3d99c 100%)', border: '3px solid #c8952e', borderRadius: '14px', boxShadow: '0 0 0 4px rgba(255,236,180,0.35), 0 14px 40px rgba(70,35,0,0.45)', color: '#3b2410', fontFamily: SERIF, cursor: 'pointer', animation: 'ae-code-in 0.35s ease-out both' },
  revealBottom: { top: 'auto', bottom: '11%' },
  revealInner: { position: 'absolute', inset: 5, border: '1px solid rgba(176, 124, 34, 0.45)', borderRadius: 10, pointerEvents: 'none' },
  revealKicker: { fontSize: '12px', letterSpacing: '3px', textTransform: 'uppercase', color: '#8a4f0e' },
  revealCode: { fontFamily: SERIF, fontSize: '30px', fontWeight: 700, letterSpacing: '6px', color: '#8a4f0e', textShadow: '0 1px 0 #fff6dc, 0 0 14px rgba(255, 196, 80, 0.5)' },
  revealTitle: { fontSize: '17px', color: '#3b2410' },
  revealNote: { fontSize: '13px', fontStyle: 'italic', color: '#6a3e0c' },
};
