import { useEffect, useRef, useState } from 'react';
import { MAX_CHAT_CHARS } from '../coop/chat';
import { seatColour } from './LobbySeats';
import type { LobbyView } from './lobbyView';

/**
 * The lobby's chat (the Play page, once friends are in): the recent lines, each name in its player's colour, and an
 * input with Send (Enter sends). Lines are plain React text: never HTML, never markdown, links not clickable.
 */
export function LobbyChat({ lobby }: { lobby: LobbyView }) {
  const lines = lobby.chat ?? [];
  const [text, setText] = useState('');
  const [slow, setSlow] = useState(false);
  const logRef = useRef<HTMLDivElement>(null);
  // the newest line in view
  useEffect(() => { const el = logRef.current; if (el) el.scrollTop = el.scrollHeight; }, [lines.length]);
  useEffect(() => { if (!slow) return; const t = window.setTimeout(() => setSlow(false), 3000); return () => window.clearTimeout(t); }, [slow]);
  const send = () => {
    if (!text.trim()) return;
    if (lobby.onChat?.(text)) { setText(''); setSlow(false); } else setSlow(true);
  };
  return (
    <div data-lobby-chat className="ae-glass ae-lchat">
      <div ref={logRef} className="ae-lchat-log" role="log" aria-live="polite" aria-label="Lobby chat">
        {lines.length === 0 && <div className="ae-dim ae-lchat-empty">Say hello to everyone here.</div>}
        {lines.map((l) => (
          <div key={l.id} data-lobby-chat-line={l.slot} className="ae-lchat-line">
            <b style={{ color: seatColour(l.slot) }}>{l.name}</b> <span>{l.text}</span>
          </div>
        ))}
      </div>
      <form className="ae-lchat-form" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <input data-lobby-chat-input type="text" value={text} maxLength={MAX_CHAT_CHARS} autoComplete="off" spellCheck
          placeholder={slow ? 'A little slower…' : 'Message'} aria-label="Chat message" onChange={(e) => setText(e.target.value)} />
        <button type="submit" data-lobby-chat-send className="ae-lchat-send" disabled={!text.trim()}>Send</button>
      </form>
    </div>
  );
}

export const LOBBY_CHAT_CSS = `
.ae-lobby-together { display: flex; align-items: flex-end; gap: 1em; }
.ae-lobby-together > [data-lobby-dock] { flex: 1 1 auto; min-width: 0; }
.ae-lchat { flex: 0 0 22em; border-radius: 18px; padding: 0.55em 0.6em 0.6em; display: flex; flex-direction: column; gap: 0.45em; box-sizing: border-box; }
.ae-lchat-log { max-height: 6.6em; min-height: 1.6em; overflow-y: auto; font-size: 0.9em; line-height: 1.35; padding: 0 0.4em; overflow-wrap: anywhere; scrollbar-width: thin; }
.ae-lchat-line b { font-weight: 700; }
.ae-lchat-empty { font-size: 0.95em; }
.ae-lchat-form { display: flex; gap: 0.4em; }
.ae-lchat-form input { flex: 1; min-width: 0; font: inherit; font-size: 0.92em; color: #f6ecd8; background: rgba(0,0,0,0.28); border: 1px solid rgba(255,240,210,0.14);
  border-radius: 999px; padding: 0.5em 0.95em; outline: none; }
.ae-lchat-form input:focus { border-color: rgba(255,214,140,0.6); }
.ae-lchat-send { all: unset; cursor: pointer; border-radius: 999px; padding: 0.5em 1em; font-weight: 600; font-size: 0.92em; background: rgba(255,214,140,0.2); color: #ffe7b8; }
.ae-lchat-send:disabled { opacity: 0.45; cursor: default; }
.ae-lchat-send:focus-visible { outline: 2px solid rgba(255,214,140,0.8); }
@media (max-width: 760px) { .ae-lobby-together { flex-direction: column; align-items: stretch; } .ae-lchat { flex: none; } }
`;
