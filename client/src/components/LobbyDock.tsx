import { MAX_PLAYERS } from '../coop/protocol';
import type { LobbyView } from './lobbyView';

/**
 * The glass dock under the cards once friends are in the lobby. The host: what is chosen and for how many, and one gold
 * "Begin for everyone". A guest: waiting for the host, and how many seats are taken; while a game is on (a guest who
 * left it), a gold "Rejoin the game"; while the host's pick loads on this computer, that it is opening.
 */
export function LobbyDock({ lobby, pickTitle }: { lobby: LobbyView; pickTitle?: string }) {
  const n = lobby.seats.length;
  const host = lobby.seats.find((x) => x.host)?.name ?? lobby.hostName ?? 'The host';
  if (lobby.role === 'guest') {
    return (
      <div data-lobby-dock="guest" className="ae-glass ae-dock">
        {lobby.starting ? (<>
          <span data-lobby-starting><b>{pickTitle ?? 'The game'}</b> <span className="ae-dim">· opening it on this computer…</span></span>
          <span className="ae-dock-gap" />
          <span className="ae-dock-count">{n} of {MAX_PLAYERS} seats</span>
        </>) : lobby.gameOn ? (<>
          <span><b>{pickTitle ?? 'The game'}</b> <span className="ae-dim">· {host} is playing</span></span>
          <span className="ae-dock-gap" />
          <button type="button" data-lobby-rejoin className="ae-cta" onClick={() => lobby.onRejoin()}>Rejoin the game →</button>
        </>) : (<>
          <span className="ae-dim" data-lobby-waiting>Waiting for {lobby.hostName ?? host} to begin…</span>
          <span className="ae-dock-gap" />
          <span className="ae-dock-count">{n} of {MAX_PLAYERS} seats</span>
        </>)}
      </div>
    );
  }
  return (
    <div data-lobby-dock="host" className="ae-glass ae-dock">
      {lobby.pick && pickTitle
        ? <span><b>{pickTitle}</b> <span className="ae-dim">· {n} players</span></span>
        : <span className="ae-dim">Choose an adventure for everyone</span>}
      <span className="ae-dock-gap" />
      <button type="button" data-lobby-begin className="ae-cta" disabled={!lobby.pick} onClick={() => lobby.onBegin()}>Begin for everyone →</button>
    </div>
  );
}

export const LOBBY_DOCK_CSS = `
@keyframes ae-dock-in { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
.ae-dock { display: flex; align-items: center; gap: 1em; border-radius: 999px; padding: 0.55em 0.6em 0.55em 1.5em; font-size: 1.02em; font-weight: 500; min-height: 3.4em; box-sizing: border-box;
  animation: ae-dock-in 0.35s ease-out both; }
.ae-dock b { font-weight: 700; }
.ae-dock-gap { flex: 1; }
.ae-dock-count { border-radius: 999px; padding: 0.45em 1em; background: rgba(255,255,255,0.06); font-weight: 600; font-size: 0.92em; white-space: nowrap; }
@media (max-width: 760px) { .ae-dock { border-radius: 22px; flex-wrap: wrap; padding: 0.7em 0.8em 0.7em 1.1em; gap: 0.6em; } .ae-dock .ae-cta { flex: 1 1 100%; } }
@media (prefers-reduced-motion: reduce) { .ae-dock { animation: none; } }
`;
