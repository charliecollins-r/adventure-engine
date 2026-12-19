import { useCallback, useEffect, useRef, useState } from 'react';
import { MAX_CHAT_CHARS, type ChatLine } from './chat';
import { PLAYER_COLOURS } from './protocol';

/** How long a new line stays (it fades over the last part of it). */
const SHOW_MS = 6500;
/** Lines shown while the chat is open. */
const OPEN_LINES = 8;
/** The "T chat" hint at the start of a lobby game. */
const HINT_MS = 6000;

const colour = (slot: number) => PLAYER_COLOURS[((slot % PLAYER_COLOURS.length) + PLAYER_COLOURS.length) % PLAYER_COLOURS.length];
const isField = (t: EventTarget | null) => {
  const el = t as HTMLElement | null;
  return !!el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable);
};

/**
 * The lobby's chat over a lobby game (App.tsx mounts it beside the AdventurePlayer). Invisible most of the time: a new
 * line shows bottom left, above the co-op players chip, for a few seconds and fades; it never takes a click. T opens
 * the chat (the last lines and an input); Enter sends and closes it, Esc or an empty Enter closes, and so does a click elsewhere.
 *
 * While the input has the focus no key reaches the game (Space and Enter skip lines, J opens the journal, F full screen,
 * Esc, digits…): a capture listener on window stops them before any of the game's. It must be registered before the
 * game's own window listeners, so App.tsx renders this before the AdventurePlayer, in the same commit, and the listener
 * is added once and never re-added.
 */
export function ChatOverlay({ lines, onSend }: { lines: readonly ChatLine[]; onSend(text: string): boolean }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState('');
  const [slow, setSlow] = useState(false);
  const [hint, setHint] = useState(true);
  const [, setTick] = useState(0);
  const mountedAt = useRef(Date.now());
  const rootRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const openRef = useRef(false);
  openRef.current = open;
  const textRef = useRef('');
  textRef.current = text;
  const sendRef = useRef(onSend);
  sendRef.current = onSend;

  const close = useCallback(() => { setOpen(false); setText(''); setSlow(false); }, []);
  const submit = useCallback(() => {
    const t = textRef.current;
    if (!t.trim()) { close(); return; }
    if (sendRef.current(t)) close(); else setSlow(true);   // sent: back to the game, as in most games
  }, [close]);

  // the keys: T opens; while typing, nothing reaches the game
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (openRef.current && e.target === inputRef.current) {
        e.stopImmediatePropagation();
        if (e.key === 'Escape') { e.preventDefault(); close(); }
        else if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); submit(); }
        return;
      }
      if (openRef.current || e.repeat || e.ctrlKey || e.metaKey || e.altKey || (e.key !== 't' && e.key !== 'T') || isField(e.target)) return;
      e.preventDefault();   // the T itself is not typed into the input
      e.stopImmediatePropagation();
      setOpen(true);
    };
    const onKeyOther = (e: KeyboardEvent) => { if (openRef.current && e.target === inputRef.current) e.stopImmediatePropagation(); };
    const onPointer = (e: PointerEvent) => { if (openRef.current && !rootRef.current?.contains(e.target as Node)) close(); };
    window.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('keyup', onKeyOther, true);
    window.addEventListener('keypress', onKeyOther, true);
    window.addEventListener('pointerdown', onPointer, true);
    return () => {
      window.removeEventListener('keydown', onKeyDown, true);
      window.removeEventListener('keyup', onKeyOther, true);
      window.removeEventListener('keypress', onKeyOther, true);
      window.removeEventListener('pointerdown', onPointer, true);
    };
  }, [close, submit]);

  useEffect(() => { if (open) { inputRef.current?.focus(); setHint(false); } }, [open]);
  useEffect(() => { const t = window.setTimeout(() => setHint(false), HINT_MS); return () => window.clearTimeout(t); }, []);

  const now = Date.now();
  const fresh = lines.filter((l) => l.rx > mountedAt.current && now - l.rx < SHOW_MS);
  // re-render when the oldest fresh line is due to go
  useEffect(() => {
    if (!fresh.length) return;
    const due = Math.min(...fresh.map((l) => l.rx + SHOW_MS)) - Date.now();
    const t = window.setTimeout(() => setTick((n) => n + 1), Math.max(50, due + 20));
    return () => window.clearTimeout(t);
  });

  const shown = open ? lines.slice(-OPEN_LINES) : fresh;
  return (
    <div ref={rootRef} data-chat-overlay={open ? 'open' : 'closed'} className={open ? 'ae-gchat open' : 'ae-gchat'}>
      <style>{GAME_CHAT_CSS}</style>
      {shown.length > 0 && (
        <div className="ae-gchat-lines" role="log" aria-live="polite" aria-label="Chat">
          {shown.map((l) => (
            <div key={l.id} data-chat-line={l.slot} className={open ? 'ae-gchat-line' : 'ae-gchat-line fading'}>
              <b style={{ color: colour(l.slot) }}>{l.name}</b> <span>{l.text}</span>
            </div>
          ))}
        </div>
      )}
      {open && (
        <div className="ae-gchat-form">
          <input ref={inputRef} data-chat-input type="text" value={text} maxLength={MAX_CHAT_CHARS} autoComplete="off" spellCheck
            aria-label="Chat message" placeholder={slow ? 'A little slower…' : 'Say something · Enter sends · Esc closes'}
            onChange={(e) => setText(e.target.value)} />
        </div>
      )}
      {hint && !open && fresh.length === 0 && <div data-chat-hint className="ae-gchat-hint"><kbd>T</kbd> chat</div>}
    </div>
  );
}

const GAME_CHAT_CSS = `
.ae-gchat { position: fixed; left: 12px; bottom: 50px; z-index: 2750; width: min(34vw, 420px); min-width: 220px; pointer-events: none;
  display: flex; flex-direction: column; gap: 6px; font: 600 14px/1.3 system-ui, -apple-system, "Segoe UI", sans-serif; color: #f6ecd8; }
.ae-gchat.open { pointer-events: auto; background: rgba(20,14,8,0.55); -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px);
  border: 1px solid rgba(255,240,210,0.14); border-radius: 10px; padding: 8px; box-sizing: border-box; }
.ae-gchat-lines { display: flex; flex-direction: column; gap: 3px; overflow-wrap: anywhere; }
.ae-gchat-line { text-shadow: 0 1px 3px rgba(0,0,0,0.95), 0 0 8px rgba(0,0,0,0.7); }
.ae-gchat-line.fading { animation: ae-gchat-fade ${SHOW_MS}ms ease-out forwards; }
@keyframes ae-gchat-fade { 0% { opacity: 0; transform: translateY(4px); } 4% { opacity: 1; transform: none; } 82% { opacity: 1; } 100% { opacity: 0; } }
.ae-gchat-form input { width: 100%; box-sizing: border-box; font: inherit; font-weight: 500; color: #f6ecd8; background: rgba(0,0,0,0.45);
  border: 1px solid rgba(255,214,140,0.5); border-radius: 6px; padding: 6px 9px; outline: none; }
.ae-gchat-hint { align-self: flex-start; font-weight: 500; font-size: 12px; opacity: 0.75; text-shadow: 0 1px 3px rgba(0,0,0,0.95); }
.ae-gchat-hint kbd { font: inherit; font-weight: 700; border: 1px solid rgba(255,240,210,0.5); border-radius: 4px; padding: 0 5px; margin-right: 3px; }
@media (prefers-reduced-motion: reduce) { .ae-gchat-line.fading { animation: none; } }
`;
