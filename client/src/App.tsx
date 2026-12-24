import { useEffect, useRef, useState } from 'react';
import './App.css';
import type { Adventure } from './engine/types';
import { AdventurePlayer } from './components/AdventurePlayer';
import { AdventureLoader } from './components/AdventureLoader';
import { DocsViewer } from './components/DocsViewer';
import { unloadPackage } from './engine/assetResolver';
import type { CoopSetup } from './components/AdventurePlayer';
import { LoopbackTransport } from './coop/transport';
import { useLobby } from './coop/useLobby';
import { InviteCard } from './coop/InviteCard';
import { ChatOverlay } from './coop/ChatOverlay';
import { servedCopyMatches } from './coop/hostMidGame';
import { startCursorChoice } from './cursorChoice';
import { DitherWipe } from './components/DitherWipe';

const reducedMotion = () => { try { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; } };

// ?coop=host|join&room=<name>[&name=<player>]: co-op between tabs of this browser (LoopbackTransport), for building
// and testing co-op without Steam (docs/STEAM.md → Part 3). The host tab's id is fixed by the room, a named guest's by
// the room and its name. &expect=<name>,<name> (host): wait for those guests before starting, as a lobby game does, so
// the opening plays on every screen together (without it the host starts at once and a guest joins late).
const ROOM = /^[a-z0-9-]{1,40}$/i;
function loopbackCoop(): CoopSetup | undefined {
  const p = new URLSearchParams(window.location.search);
  const role = p.get('coop'), room = p.get('room') ?? 'local';
  if ((role !== 'host' && role !== 'join') || !ROOM.test(room)) return undefined;
  const hostId = `host-${room}`;
  const delayMs = Number(p.get('lag') ?? 0) || 0;
  const name = (p.get('name') ?? (role === 'host' ? 'Host' : 'Guest')).slice(0, 32);
  const guestId = (n: string) => `guest-${room}-${n}`;
  const transport = new LoopbackTransport(room, { ...(role === 'host' ? { selfId: hostId } : p.get('name') ? { selfId: guestId(name) } : {}), delayMs, jitterMs: delayMs / 2 });
  const expect = (p.get('expect') ?? '').split(',').map((n) => n.trim().slice(0, 32)).filter(Boolean).map((n) => ({ id: guestId(n), name: n }));
  return role === 'host' ? { transport, role: 'host', name, ...(expect.length ? { expect } : {}) } : { transport, role: 'guest', name, hostId };
}

const docsParam = () => new URLSearchParams(window.location.search).get('docs');
// ?password=<id> (or ?devSkip=<N>, a setting.dev_skip milestone): the first game starts there, past the opening, as a
// player who typed that code does (tools/playthrough's route "start" step)
const startParam = () => {
  const p = new URLSearchParams(window.location.search);
  return p.get('password') ?? (p.get('devSkip') != null ? `dev_skip:${p.get('devSkip')}` : null) ?? undefined;
};

// ?continue: the first game starts from its newest save (as the card's Continue does)
const continueParam = () => new URLSearchParams(window.location.search).has('continue');

function App() {
  // the cursor set worn (cursorChoice.ts): ownership asked of Steam once at launch, and whenever the window comes back
  useEffect(() => { startCursorChoice(); }, []);
  const [adventure, setAdventure] = useState<Adventure | null>(null);
  // The dither wipe (components/DitherWipe.tsx) as a game starts from the menu and as it comes back: "cover" over the
  // screen being left, then the switch, then "reveal" off the screen arriving. A cut under reduced motion. Never
  // anything that co-op times: a lobby game starts with no wipe, and a co-op game's way back gets the reveal only,
  // after it has left.
  const [wipe, setWipe] = useState<{ phase: 'cover' | 'reveal'; n: number } | null>(null);
  const wipeThen = useRef<(() => void) | null>(null);
  const wipeN = useRef(0);
  const reveal = () => { if (!reducedMotion()) setWipe({ phase: 'reveal', n: ++wipeN.current }); };
  const withWipe = (fn: () => void) => {
    if (reducedMotion()) { fn(); return; }
    wipeThen.current = fn;
    setWipe({ phase: 'cover', n: ++wipeN.current });
  };
  const wipeDone = () => {
    if (wipe?.phase === 'cover') {
      const fn = wipeThen.current; wipeThen.current = null;
      fn?.();
      setWipe({ phase: 'reveal', n: ++wipeN.current });
    } else setWipe(null);
  };
  const wipeEl = wipe && <DitherWipe key={wipe.n} phase={wipe.phase} onDone={wipeDone} />;
  // a game started from a password (setting.passwords): its id
  const [password, setPassword] = useState<string | undefined>(undefined);
  // Continue (an adventure's card): start from its newest save (saves.ts)
  const [continueSave, setContinueSave] = useState(false);
  // The menu may jump straight into a game on the first visit only (?play=<id>, ?dev …); leaving a game shows it.
  const [firstVisit, setFirstVisit] = useState(true);
  // co-op: a session this game starts with (a tab's ?coop=…, or a Steam invite accepted)
  const [coop, setCoop] = useState<CoopSetup | undefined>(() => loopbackCoop());
  const [coopKey, setCoopKey] = useState(0);
  // a game started from the lobby (everyone in it plays it together)
  const [lobbyGame, setLobbyGame] = useState(false);
  const lobbyGameRef = useRef(false);
  lobbyGameRef.current = lobbyGame;
  // The lobby every player is in on the Play page (useLobby): friends invited, an adventure chosen, begun together
  const endGameRef = useRef<() => void>(() => {});
  const lobby = useLobby({
    inGame: lobbyGame,
    anyGame: !!adventure,
    endGame: () => endGameRef.current(),
    onStart: ({ adventure: s, setup }) => {
      unloadPackage();
      setPassword(undefined); setContinueSave(false);
      setCoop(setup); setLobbyGame(true); lobbyGameRef.current = true;
      setCoopKey((k) => k + 1);
      setAdventure(s);
    },
    onBack: () => {
      if (!lobbyGameRef.current) return;
      lobbyGameRef.current = false;
      setLobbyGame(false); setCoop(undefined); setAdventure(null); setFirstVisit(false);
      reveal();
    },
  });
  // ?docs=<id>: the creator guides, read in the app
  const [docs, setDocs] = useState<string | null>(docsParam);
  useEffect(() => {
    const onPop = () => setDocs(docsParam());
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  // Play together from a game played alone (coop/hostMidGame.ts): offered only when a friend's app could load this
  // very adventure as a lobby guest does (not a dropped package), and co-op can run here (useLobby.canHostGame)
  const [shareable, setShareable] = useState<Adventure | null>(null);
  useEffect(() => {
    setShareable(null);
    if (!adventure) return;
    let on = true;
    void servedCopyMatches(adventure).then((ok) => { if (on && ok) setShareable(adventure); });
    return () => { on = false; };
  }, [adventure]);

  // a package's files are blob: URLs; once its game has gone (unmounted), revoke them
  useEffect(() => { if (!adventure) unloadPackage(); }, [adventure]);

  // a friend's invitation that would leave something behind (a game, a lobby with others): asked over any screen
  const inviteCard = lobby.invite && <InviteCard invite={lobby.invite} onJoin={lobby.acceptInvite} onStay={lobby.declineInvite} />;

  if (docs !== null) return <DocsViewer docId={docs} />;

  if (adventure) {
    const leave = () => {
      if (lobbyGame) lobby.leaveGame(); else coop?.onEnd?.('exit');
      setCoop(undefined); setLobbyGame(false); lobbyGameRef.current = false; setFirstVisit(false); setAdventure(null); setPassword(undefined); setContinueSave(false);
    };
    // alone: the game dithers out, then the menu dithers in; together: the game leaves at once (the others are told
    // straight away), and only the menu's reveal plays here
    const exit = () => { if (lobbyGame || coop) { leave(); reveal(); } else withWipe(leave); };
    endGameRef.current = exit;
    // a lobby game: the lobby's chat over it (T to talk). Rendered before the player, in the same commit, so its key
    // listener comes first and keys typed into the chat never reach the game (coop/ChatOverlay.tsx)
    // ☰ Play together: the game on screen becomes this player's lobby game, already on, and friends join it late
    const startCoop = !lobbyGame && !coop && shareable === adventure && lobby.canHostGame ? async () => {
      const setup = await lobby.hostGame(adventure);
      if (!setup) return null;
      lobbyGameRef.current = true; setLobbyGame(true);
      // End co-op on the chip: the game goes on here alone (Play together offered again)
      return { ...setup, onEnd: (reason: string) => { setup.onEnd?.(reason); if (reason === 'left') { lobbyGameRef.current = false; setLobbyGame(false); } } };
    } : undefined;
    const chat = lobbyGame ? <ChatOverlay key={`chat:${coopKey}`} lines={lobby.chat} onSend={lobby.sendChat} /> : null;
    return <>{wipeEl}{inviteCard}{chat}<AdventurePlayer key={`${adventure.metadata.id}:${password ?? ''}:${continueSave}:${coopKey}`} adventure={adventure} startPassword={password} startSave={continueSave}
      coop={coop} startCoop={startCoop} exitLabel={lobbyGame ? 'Back to the lobby' : undefined} onExit={exit} /></>;
  }

  return <>{wipeEl}{inviteCard}<AdventureLoader lobby={lobby.view} openPlay={lobby.openPlay || undefined} onLoad={(s, opts) => {
    const go = () => {
      setPassword(opts?.password ?? (firstVisit ? startParam() : undefined));
      setContinueSave(!!(opts as { continue?: boolean } | undefined)?.continue || (firstVisit && continueParam()));
      setAdventure(s);
    };
    // a game opened by the address (?play=<id> on the first visit: tests, links) starts at once; one chosen in the
    // menu gets the wipe
    if (firstVisit && new URLSearchParams(window.location.search).has('play')) go(); else withWipe(go);
  }} autoLaunch={firstVisit} /></>;
}

export default App;
