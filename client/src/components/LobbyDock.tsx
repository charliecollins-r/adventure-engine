import { MAX_PLAYERS } from '../coop/protocol';
import { haveWhyWords, type LobbyView } from './lobbyView';
import type { LobbyMode } from '../coop/lobby';

/** The two ways to play together, as the host chooses between them (lobby.ts LobbyState.mode). */
const MODES: { id: LobbyMode; label: string; tip: string }[] = [
  { id: 'driver', label: 'One driver', tip: 'One player at the controls, the others suggest; the wheel passes around.' },
  { id: 'free', label: 'Everyone drives', tip: "Everyone's clicks play." },
];

/** The host's two-option toggle (a radio group), or for a guest the host's choice, read only. */
function ModePicker({ lobby }: { lobby: LobbyView }) {
  const mode = lobby.mode ?? 'driver';
  if (lobby.role !== 'host') {
    const m = MODES.find((x) => x.id === mode)!;
    return <span data-lobby-mode={mode} className="ae-dock-mode-read" title={m.tip}>{m.label}</span>;
  }
  return (
    <span data-lobby-mode={mode} role="radiogroup" aria-label="How you play together" className="ae-dock-mode">
      {MODES.map((m) => (
        <button key={m.id} type="button" role="radio" aria-checked={mode === m.id} data-lobby-mode-option={m.id} title={m.tip}
          className={mode === m.id ? 'on' : undefined} onClick={() => lobby.onMode?.(m.id)}>{m.label}</button>
      ))}
    </span>
  );
}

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
        </>) : lobby.myHave && lobby.myHave.state !== 'ready' ? (<>
          {lobby.myHave.state === 'getting' ? (
            <span data-lobby-have="getting"><b>{pickTitle ?? 'The adventure'}</b> <span className="ae-dim">· getting it from the Workshop{typeof lobby.myHave.progress === 'number' ? ` (${Math.floor(lobby.myHave.progress * 100)}%)` : '…'}</span></span>
          ) : (
            <span data-lobby-have="failed" title={lobby.myHave.detail}>You can’t play <b>{pickTitle ?? 'it'}</b>: you {haveWhyWords(lobby.myHave.why, true)}{lobby.myHave.detail ? ` (${lobby.myHave.detail})` : ''}. <span className="ae-dim">Suggest another to {lobby.hostName ?? host}.</span></span>
          )}
          <span className="ae-dock-gap" />
          <span className="ae-dock-count">{n} of {MAX_PLAYERS} seats</span>
        </>) : (<>
          <span className="ae-dim" data-lobby-waiting>{lobby.pick && pickTitle ? <><b>{pickTitle}</b> · </> : null}Waiting for {lobby.hostName ?? host} to begin…</span>
          <span className="ae-dock-gap" />
          <ModePicker lobby={lobby} />
          <span className="ae-dock-count">{n} of {MAX_PLAYERS} seats</span>
        </>)}
      </div>
    );
  }
  // who doesn't have the pick yet, or can't play it (Begin waits for everyone)
  const others = lobby.seats.filter((x) => !x.host);
  const cant = others.filter((x) => x.have?.state === 'failed');
  const getting = others.filter((x) => !x.have || x.have.state === 'getting');
  const waitLine = !lobby.pick || lobby.pickReady !== false ? null
    : cant.length ? `${cant[0].name} ${haveWhyWords(cant[0].have?.why)}${cant.length > 1 ? `, and ${cant.length - 1} more can’t play it` : ''}`
    : getting.length ? `waiting for ${getting.map((x) => x.name).join(' and ')} to have it…` : null;
  return (
    <div data-lobby-dock="host" className="ae-glass ae-dock">
      {lobby.pick && pickTitle
        ? <span><b>{pickTitle}</b> <span className="ae-dim" data-lobby-pick-wait={waitLine ? (cant.length ? 'failed' : 'getting') : undefined}>· {waitLine ?? `${n} players`}</span></span>
        : <span className="ae-dim">Choose an adventure for everyone</span>}
      <span className="ae-dock-gap" />
      <ModePicker lobby={lobby} />
      <button type="button" data-lobby-begin className="ae-cta" disabled={!lobby.pick || lobby.pickReady === false} onClick={() => lobby.onBegin()}>Begin for everyone →</button>
    </div>
  );
}

export const LOBBY_DOCK_CSS = `
@keyframes ae-dock-in { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
.ae-dock { display: flex; align-items: center; gap: 1em; border-radius: 999px; padding: 0.55em 0.6em 0.55em 1.5em; font-size: 1.02em; font-weight: 500; min-height: 3.6em; box-sizing: border-box;
  border-color: rgba(255,235,200,0.16); box-shadow: inset 0 1px 0 rgba(255,255,255,0.08), inset 0 0 0 1px rgba(242,200,107,0.08), 0 12px 40px rgba(0,0,0,0.35);
  animation: ae-dock-in 0.35s ease-out both; }
.ae-dock b { font-weight: 700; }
.ae-dock-gap { flex: 1; }
.ae-dock-mode { display: inline-flex; border-radius: 999px; padding: 0.2em; background: rgba(255,255,255,0.06); gap: 0.15em; flex: none; }
.ae-dock-mode button { all: unset; cursor: pointer; border-radius: 999px; padding: 0.45em 0.95em; font-weight: 600; font-size: 0.92em; white-space: nowrap; color: rgba(255,255,255,0.72); }
.ae-dock-mode button:hover { color: #fff; }
.ae-dock-mode button:focus-visible { outline: 2px solid rgba(255,214,140,0.8); outline-offset: 1px; }
.ae-dock-mode button.on { background: rgba(255,214,140,0.2); color: #ffe7b8; box-shadow: inset 0 0 0 1px rgba(255,214,140,0.45); }
.ae-dock-mode-read { border-radius: 999px; padding: 0.45em 1em; background: rgba(255,214,140,0.12); color: #ffe7b8; font-weight: 600; font-size: 0.92em; white-space: nowrap; }
.ae-dock-count { border-radius: 999px; padding: 0.45em 1em; background: rgba(255,255,255,0.06); font-weight: 600; font-size: 0.92em; white-space: nowrap; }
/* a landscape phone: the pick's name on its own line above the controls, never one word a line */
@media (max-height: 520px) and (min-width: 761px) { .ae-dock { border-radius: 22px; flex-wrap: wrap; row-gap: 0.4em; padding: 0.6em 0.7em 0.6em 1.2em; } .ae-dock > :first-child { flex: 1 1 100%; } .ae-dock-gap { display: none; } }
@media (max-width: 760px) { .ae-dock { border-radius: 22px; flex-wrap: wrap; padding: 0.7em 0.8em 0.7em 1.1em; gap: 0.6em; } .ae-dock .ae-cta { flex: 1 1 100%; } }
@media (prefers-reduced-motion: reduce) { .ae-dock { animation: none; } }
`;
