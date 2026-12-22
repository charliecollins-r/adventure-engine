import type { CSSProperties } from 'react';
import { MAX_PLAYERS, PLAYER_COLOURS } from '../coop/protocol';
import { seatHaveWords, type LobbyView } from './lobbyView';

/** A player's colour by seat (coop/protocol.ts), and their initial for the avatar. */
export const seatColour = (slot: number) => PLAYER_COLOURS[((slot % PLAYER_COLOURS.length) + PLAYER_COLOURS.length) % PLAYER_COLOURS.length];
export const initialOf = (name: string) => (name.trim().charAt(0) || '?').toUpperCase();

const DESKTOP_ONLY = 'Playing together needs the desktop app with Steam';

/**
 * The lobby's seat bar: a glass pill with a seat for each of the four players. A filled seat is an avatar in the
 * player's colour with their initial, their name and a small role line; an invited seat spins in the next colour while
 * Steam's invite window is open, then waits still with a ✕ (coop/inviteSeat.ts) until the friend arrives; an empty seat is a dashed gold "+ Invite" (Steam's invite window), or "Desktop app" where playing
 * together isn't possible (a browser), so co-op is found without a dead end. Guests see only the filled seats.
 */
export function LobbySeats({ lobby }: { lobby: LobbyView }) {
  const together = lobby.seats.length > 1;
  const seats = [...lobby.seats].sort((a, b) => a.slot - b.slot).slice(0, MAX_PLAYERS);
  const guest = lobby.role === 'guest';
  const open = guest ? 0 : Math.max(0, MAX_PLAYERS - seats.length);
  const invited = lobby.role === 'host' && lobby.canInvite ? Math.min(open, Math.max(0, lobby.invited)) : 0;
  const used = new Set(seats.map((x) => x.slot));
  const nextSlots = Array.from({ length: MAX_PLAYERS }, (_, i) => i).filter((i) => !used.has(i));
  return (
    <div data-lobby-seats className="ae-glass ae-seats" role="list" aria-label="Players">
      {seats.map((p) => {
        // alone in a browser the seat has no name to show: it reads "You · Player 1"
        const role = p.host && together ? 'Host' : p.you ? (lobby.role === 'solo' ? 'Player 1' : 'You') : 'Joined';
        // a guest's seat with the host's pick chosen: whether they have it (Ready, Getting 42%, Can't play it)
        const have = seatHaveWords(p.have);
        const c = seatColour(p.slot);
        const state = p.have === undefined ? undefined : p.have === null ? 'checking' : p.have.state;
        return (
          <div key={`p${p.slot}`} data-seat={p.slot} data-seat-you={p.you ? '' : undefined} data-seat-have={state} role="listitem" className="ae-seat" title={`${p.name} · ${have ?? role}`}>
            <span className="ae-av ae-seat-av" style={{ background: c, ['--ring' as string]: `${c}80` } as CSSProperties}>{initialOf(p.name)}</span>
            <span className="ae-seat-text">{p.name}<small className={state ? `ae-have-${state}` : undefined}>{have ?? role}</small></span>
            {p.have?.state === 'getting' && typeof p.have.progress === 'number' && (
              <span className="ae-seat-bar" aria-hidden="true"><span style={{ width: `${Math.round(p.have.progress * 100)}%` }} /></span>
            )}
          </div>
        );
      })}
      {Array.from({ length: open }, (_, i) => {
        const slot = nextSlots[i] ?? i;
        if (i < invited) {
          const choosing = lobby.inviting !== 'waiting';
          return (
            <div key={`w${i}`} data-seat-invited={choosing ? 'choosing' : 'waiting'} role="listitem" className="ae-seat ae-seat-wait"
              title={choosing ? 'Choosing a friend in Steam' : 'Invited: waiting for them to join'}>
              <span className={`ae-seat-av ${choosing ? 'ae-seat-spin' : 'ae-seat-still'}`} style={{ ['--c' as string]: seatColour(slot) } as CSSProperties} aria-hidden="true" />
              <span className="ae-seat-text">{choosing ? 'Choosing…' : 'Invited'}<small>{choosing ? 'in Steam' : 'waiting'}</small></span>
              {!choosing && lobby.onCancelInvite && (
                <button type="button" data-seat-cancel className="ae-seat-x" onClick={() => lobby.onCancelInvite?.()} aria-label="Stop waiting" title="Stop waiting">✕</button>
              )}
            </div>
          );
        }
        if (!lobby.canInvite) {
          return (
            <div key={`e${i}`} data-seat-empty="desktop" role="listitem" aria-disabled="true" className="ae-seat ae-seat-empty ae-seat-off" title={DESKTOP_ONLY} aria-label={`Empty seat. ${DESKTOP_ONLY}`}>
              <span className="ae-seat-av" aria-hidden="true">+</span><span className="ae-seat-text">Desktop app</span>
            </div>
          );
        }
        return (
          <button key={`e${i}`} type="button" data-seat-empty="invite" className="ae-seat ae-seat-empty" onClick={() => lobby.onInvite()} title="Invite a Steam friend" aria-label="Invite a Steam friend">
            <span className="ae-seat-av" aria-hidden="true">+</span><span className="ae-seat-text">Invite</span>
          </button>
        );
      })}
    </div>
  );
}

export const LOBBY_SEATS_CSS = `
.ae-seats { display: flex; align-items: center; gap: 0.6em; border-radius: 999px; padding: 0.42em 0.5em; flex-wrap: wrap; justify-content: flex-end; }
.ae-seat { display: inline-flex; align-items: center; gap: 0.6em; padding: 0.22em 0.95em 0.22em 0.22em; border-radius: 999px; position: relative; font-family: inherit; font-weight: 600; font-size: 0.95em; line-height: 1.15;
  color: inherit; background: transparent; border: 0; text-align: left; white-space: nowrap; }
.ae-seat small { display: block; font-weight: 500; font-size: 0.78em; color: #b7ab97; }
.ae-seat-av { width: 2.2em; height: 2.2em; font-size: 0.95em; box-shadow: 0 0 0 0.16em rgba(0,0,0,0.5), 0 0 0 0.32em var(--ring, transparent), 0 0 1.1em var(--ring, transparent); }
.ae-seat-empty { color: #f2c86b; cursor: pointer; transition: background-color 0.2s ease; }
.ae-seat-empty .ae-seat-av { display: grid; place-items: center; border-radius: 50%; border: 0.13em dashed rgba(242,200,107,0.7); font-size: 1.15em; width: 1.9em; height: 1.9em; box-shadow: none; font-weight: 600; }
button.ae-seat-empty:hover, button.ae-seat-empty:focus-visible { background: rgba(242,200,107,0.12); outline: none; }
.ae-seat-off { color: #a99d88; cursor: help; }
.ae-seat-off .ae-seat-av { border-color: rgba(183,171,151,0.5); }
@keyframes ae-spin { to { transform: rotate(1turn); } }
.ae-seat-still { display: block; border-radius: 50%; width: 1.95em; height: 1.95em; border: 0.16em solid var(--c); opacity: 0.75; }
.ae-seat-x { margin-left: 0.2em; width: 1.6em; height: 1.6em; border-radius: 50%; border: 0; background: rgba(255,255,255,0.08); color: #b7ab97; font: inherit; font-size: 0.8em; cursor: pointer; }
.ae-seat-x:hover, .ae-seat-x:focus-visible { background: rgba(255,255,255,0.18); color: #fff; outline: none; }
.ae-seat-spin { display: block; border-radius: 50%; width: 1.95em; height: 1.95em; background: conic-gradient(var(--c) 0 25%, transparent 0), rgba(255,255,255,0.08);
  -webkit-mask: radial-gradient(circle, transparent 52%, #000 54%); mask: radial-gradient(circle, transparent 52%, #000 54%); animation: ae-spin 1.4s linear infinite; }
.ae-seat-wait { color: #e9dfcc; }
.ae-seat small.ae-have-ready { color: #9fd89a; }
.ae-seat small.ae-have-getting, .ae-seat small.ae-have-checking { color: #f2c86b; }
.ae-seat small.ae-have-failed { color: #f0a08a; }
.ae-seat-bar { position: absolute; left: 2.9em; right: 0.95em; bottom: 0.05em; height: 0.18em; border-radius: 1em; background: rgba(255,255,255,0.12); overflow: hidden; }
.ae-seat-bar > span { display: block; height: 100%; background: #f2c86b; transition: width 0.4s ease; }
@media (max-width: 760px) {
  .ae-seats { gap: 0.3em; padding: 0.3em; }
  .ae-seat { padding: 0.15em; }
  .ae-seat .ae-seat-text { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
}
@media (prefers-reduced-motion: reduce) { .ae-seat-spin { animation: none; } }
`;
