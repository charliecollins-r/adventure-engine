/**
 * The lobby every player goes through (the owner's design, Dec 13 2026): the Play an adventure page is a lobby. Alone,
 * a card's Play starts the game as before; friends invited into the seats make it a shared lobby, where the host
 * chooses the adventure, guests suggest, and Begin starts it for everyone. When the host's game ends everyone is back
 * in the lobby.
 *
 * Where the players come from:
 *  - the desktop app with Steam: Invite makes a friends-only Steam lobby (no adventure yet) and opens Steam's invite
 *    window; a friend who accepts arrives through bridge.onJoinRequest;
 *  - browser tabs, for building and testing: ?lobby=host|join&room=<name>[&name=<player>][&lag=<ms>].
 *
 * The lobby's messages and the game's share one transport; the lobby session stays up during a game, so a friend can
 * join late and is taken straight into it. What a host names as the game is checked here before anything loads: the
 * adventure must be one this player has (its own copy), with the same version hash.
 *
 * A Workshop pick (docs/STEAM.md milestone 8): the host writes it into the Steam lobby's data as well (setLobbyPick),
 * and each guest's app fetches that item (the bridge subscribes and downloads it only when the joined lobby names it),
 * waits for it, checks its version (Steam's update time and the adventure hash) and reports where it is (lobby.ts
 * lhave); the seats show it, and Begin waits until every guest is ready. A guest that can't get it says why.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { Adventure } from '../engine/types';
import type { CoopSetup } from '../components/AdventurePlayer';
import type { LobbyView } from '../components/lobbyView';
import { LobbySession, ADVENTURE_ID, everyoneHasPick, type HaveReport, type HaveWhy, type LobbyGame, type LobbyMode, type LobbyState, type PickInfo } from './lobby';
import { isWorkshopId, workshopBridge, type WorkshopFetch } from '../workshop';
import type { ChatLine } from './chat';
import { inviteStep, type InviteEvent, type InviteSeat } from './inviteSeat';
import { LoopbackTransport, SteamTransport, steamBridge, type Transport } from './transport';
import { adventureHash } from './stateHash';
import { publicUrl } from '../publicUrl';

const ROOM = /^[a-z0-9-]{1,40}$/i;

interface Live { session: LobbySession; transport: Transport; name: string; steam: boolean }

/** A game the lobby wants started: the adventure (already checked) and the co-op setup to play it with. */
export interface LobbyStart { adventure: Adventure; setup: CoopSetup; n: number }

async function loadAdventure(id: string): Promise<Adventure | null> {
  if (!ADVENTURE_ID.test(id)) return null;
  try {
    const r = await fetch(publicUrl(`/adventures/${id}/adventure.json`));
    if (!r.ok) return null;
    return (await r.json()) as Adventure;
  } catch { return null; }
}

/** How often a guest asks after a Workshop pick on its way; how long the lobby's data may lag the host's word. */
const FETCH_POLL_MS = 1500;
const NOT_NAMED_GRACE_MS = 30_000;
/** How long an installed copy older than the host's may wait for Steam's update before it is called different. */
const UPDATE_GRACE_MS = 90_000;

/** This player's own copy of the host's pick, as far as it can tell (with Steam's reason when its copy is refused). */
export interface MyHave extends HaveReport { detail?: string }

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/**
 * Where this player is with `target` (the host's pick, at `info`'s version), told to `tell` as it changes, until
 * `live()` says stop. A shipped or local adventure is a version check; a Workshop item is fetched through the bridge
 * first (subscribed and downloaded), waited for, then checked.
 */
export async function checkHave(target: string, info: { hash: string; updated?: number }, tell: (h: MyHave) => void, live: () => boolean,
  deps: { load?: (id: string) => Promise<Adventure | null>; bridge?: ReturnType<typeof workshopBridge>; now?: () => number; wait?: (ms: number) => Promise<void> } = {}): Promise<void> {
  const load = deps.load ?? loadAdventure;
  const now = deps.now ?? Date.now;
  const wait = deps.wait ?? sleep;
  const fail = (why: HaveWhy, detail?: string) => tell({ adventure: target, state: 'failed', why, ...(detail ? { detail } : {}) });
  const versionOf = async (): Promise<'ready' | 'different' | 'missing'> => {
    const s = await load(target);
    if (!s) return 'missing';
    return adventureHash(s) === info.hash ? 'ready' : 'different';
  };
  if (!isWorkshopId(target)) {
    const v = await versionOf();
    if (!live()) return;
    if (v === 'ready') tell({ adventure: target, state: 'ready' }); else fail(v);
    return;
  }
  const bridge = deps.bridge !== undefined ? deps.bridge : workshopBridge();
  if (!bridge || typeof bridge.workshopFetch !== 'function') { fail('no-steam'); return; }
  const item = target.slice(3);
  const started = now();
  let olderSince = 0;
  let missingTries = 0;
  while (live()) {
    const r: WorkshopFetch = await bridge.workshopFetch(item).catch((): WorkshopFetch => ({ ok: false, reason: 'failed' }));
    if (!live()) return;
    if (r.ok === false) {
      // the lobby's data can reach this computer a moment after the host's word: wait for it, a while
      if (r.reason === 'not-named' && now() - started < NOT_NAMED_GRACE_MS) tell({ adventure: target, state: 'getting' });
      else { fail(r.reason === 'no-steam' ? 'no-steam' : r.reason === 'too-many' ? 'too-many' : r.reason === 'not-named' ? 'not-found' : 'failed'); return; }
    } else {
      const it = r.item;
      if (it.state === 'invalid') { fail('refused', it.reason); return; }
      if (it.state !== 'installed') tell({ adventure: target, state: 'getting', ...(typeof it.progress === 'number' ? { progress: it.progress } : {}) });
      else if (info.updated && it.updated && it.updated > info.updated) { fail('newer-here'); return; }
      else if (info.updated && it.updated && it.updated < info.updated) {
        // Steam updates an installed item on its own (the bridge nudged it); a copy it never updates is a different one
        olderSince ||= now();
        if (now() - olderSince > UPDATE_GRACE_MS) { fail('different'); return; }
        tell({ adventure: target, state: 'getting' });
      } else {
        const v = await versionOf();
        if (!live()) return;
        if (v === 'ready') { tell({ adventure: target, state: 'ready' }); return; }
        if (v === 'different') { fail('different'); return; }
        // installed but not served yet (the app checks a folder as it lists it): a few more tries
        if (++missingTries > 5) { fail('missing'); return; }
        tell({ adventure: target, state: 'getting' });
      }
    }
    await wait(FETCH_POLL_MS);
  }
}

/** How long the old lobby's goodbyes get to go out before the new lobby is joined. */
const GOODBYE_MS = 400;
/** Joins a friend's lobby: its transport and host, or why not. */
type Connect = () => Promise<{ transport: Transport; host: string; name: string; steam: boolean } | { error: string }>;
/** An invitation waiting for a yes: what taking it would leave, and who is there now. */
interface PendingInvite { key: string; leaving: 'game' | 'lobby' | 'their-lobby'; others: string[]; connect: Connect }

/** The tabs' lobby from the URL (?lobby=host|join&room=…), made once (React runs a first effect twice in development). */
type Loopback = { transport: Transport; role: 'host' | 'guest'; name: string; hostId?: string } | null;
let loopbackMade: Loopback | undefined;
function loopbackLobby(): Loopback {
  if (loopbackMade === undefined) loopbackMade = makeLoopback();
  return loopbackMade;
}
function makeLoopback(): Loopback {
  const p = new URLSearchParams(window.location.search);
  const role = p.get('lobby'), room = p.get('room') ?? 'local';
  if ((role !== 'host' && role !== 'join') || !ROOM.test(room)) return null;
  const hostId = `lobby-host-${room}`;
  const delayMs = Math.max(0, Math.min(2000, Number(p.get('lag') ?? 0) || 0));
  const transport = new LoopbackTransport(`lobby-${room}`, { ...(role === 'host' ? { selfId: hostId } : {}), delayMs, jitterMs: delayMs / 2 });
  const name = (p.get('name') ?? (role === 'host' ? 'Host' : 'Guest')).slice(0, 32);
  return role === 'host' ? { transport, role: 'host', name } : { transport, role: 'guest', name, hostId };
}

export function useLobby(opts: {
  /** Start a lobby game (the App sets the adventure and co-op setup). */
  onStart(start: LobbyStart): void;
  /** The lobby's game ended or this player left it: back to the lobby page. */
  onBack(): void;
  /** Whether a lobby game is on screen now. */
  inGame: boolean;
  /** Whether any game is on screen now (a lobby game, or one played alone). */
  anyGame?: boolean;
  /** End the game on screen at once (an invitation accepted mid-game): the App leaves it as ☰'s exit does. */
  endGame?(): void;
}) {
  const [live, setLive] = useState<Live | null>(null);
  const [st, setSt] = useState<LobbyState | null>(null);
  /** The lobby's chat (the session keeps the last 50 lines; a new lobby starts empty). */
  const [chat, setChat] = useState<readonly ChatLine[]>([]);
  /** The mode the last game started here was given (tools/playthrough/lobby.cjs reads it). */
  const lastMode = useRef<LobbyMode | null>(null);
  /** The "invited" seat (coop/inviteSeat.ts): spinning while Steam's invite window is open, then waiting. */
  const [inviteSeat, setInviteSeat] = useState<InviteSeat | null>(null);
  const step = useCallback((e: InviteEvent) => setInviteSeat((s) => inviteStep(s, e)), []);
  const [status, setStatus] = useState<LobbyView['status']>(null);
  const [starting, setStarting] = useState(false);
  const [steamName, setSteamName] = useState<string | null>(null);
  /** A friend's invitation waiting for a yes, because taking it would leave something (a game, a lobby with others). */
  const [pending, setPending] = useState<PendingInvite | null>(null);
  const [canSteam, setCanSteam] = useState(false);
  /** A guest: where this computer is with the host's pick. */
  const [myHave, setMyHave] = useState<MyHave | null>(null);
  /** Bumped to open the Play page (an invite landed, a game ended). */
  const [openPlay, setOpenPlay] = useState(0);
  const started = useRef(0);          // the last game number started here
  const left = useRef(0);             // a game this guest walked out of (Rejoin offers it again)
  const optsRef = useRef(opts);
  optsRef.current = opts;
  const liveRef = useRef<Live | null>(null);
  liveRef.current = live;

  const say = useCallback((text: string, tone: 'info' | 'error' = 'info') => setStatus({ text, tone }), []);

  const attach = useCallback((transport: Transport, role: 'host' | 'guest', name: string, steam: boolean, hostId?: string) => {
    liveRef.current?.session.close();
    started.current = 0; left.current = 0;
    const session = new LobbySession(transport, { role, name, hostId }, {
      state: (s) => setSt(s),
      chat: (_line, all) => setChat(all),
      ended: (reason) => {
        setLive((l) => (l?.session === session ? null : l));
        setSt(null); setChat([]); setInviteSeat(null);
        if (steam) void steamBridge()?.leaveLobby();
        say(reason, 'error');
        // onto the Play page, where the reason shows: the menu has no place for it, and a player dropped there from a
        // game (the host closed their tab) saw no word of why
        setOpenPlay((n) => n + 1);
        optsRef.current.onBack();
      },
    });
    const l = { session, transport, name, steam };
    // at once, not on the next render: a second attach before then (React's dev double effect, a double click)
    // must close this session, or it lives on beside the new one and both send the lobby's state, one of them stale
    liveRef.current = l;
    setLive(l);
    setSt(session.state);
    setChat(session.chat);
    setStatus(null);
    setOpenPlay((n) => n + 1);
    return l;
  }, [say]);

  // the tabs' lobby, and Steam's name and availability
  useEffect(() => {
    const lb = loopbackLobby();
    if (lb) attach(lb.transport, lb.role, lb.name, false, lb.hostId);
    const bridge = steamBridge();
    if (bridge) void bridge.available().then((me) => { setCanSteam(!!me.ok); if (me.ok && me.name) setSteamName(me.name); });
  }, [attach]);

  // closing the window or tab says goodbye at once (otherwise the others notice after 15 s of silence)
  useEffect(() => {
    const bye = () => liveRef.current?.session.close();
    window.addEventListener('pagehide', bye);
    return () => window.removeEventListener('pagehide', bye);
  }, []);

  /**
   * Leave whatever this player is in, cleanly, and take a seat in a friend's lobby. The game on screen ends first (its
   * co-op session says goodbye as it closes), then this lobby's session says goodbye (guests hear "The host closed the
   * lobby" at once instead of after 15 s of silence), and only then is the new lobby joined: a Steam lobby is left by
   * the bridge once the new one has been joined and checked, so the goodbyes still reach the old lobby's members.
   */
  const joinFriend = useCallback(async (connect: Connect) => {
    setPending(null);
    if (optsRef.current.anyGame) optsRef.current.endGame?.();
    const old = liveRef.current;
    if (old) {
      old.session.close();
      liveRef.current = null;
      setLive(null); setSt(null); setChat([]); setInviteSeat(null); setStarting(false);
      await new Promise((r) => setTimeout(r, GOODBYE_MS));   // the game unmounts and the goodbyes go out
    }
    const got = await connect();
    if ('error' in got) {
      if (old && !old.steam) { old.transport.close(); }
      if (old?.steam) void steamBridge()?.leaveLobby();
      say(`Couldn't join your friend's lobby${got.error ? `: ${got.error}` : '.'}`, 'error');
      setOpenPlay((n) => n + 1);
      return;
    }
    if (old && !old.steam) old.transport.close();
    attach(got.transport, 'guest', got.name, got.steam, got.host);
  }, [attach, say]);

  /** An invitation arrives: straight in when nothing would be left behind, else a card asks first. */
  const offerInvite = useCallback((connect: Connect, key: string) => {
    const l = liveRef.current;
    const leaving: PendingInvite['leaving'] = optsRef.current.anyGame ? 'game'
      : l && l.session.role === 'host' && (l.session.state.players?.length ?? 1) > 1 ? 'lobby'
      : l && l.session.role === 'guest' ? 'their-lobby'
      : null;
    if (!leaving) { void joinFriend(connect); return; }
    const others = (l?.session.state.players ?? []).filter((p) => p.id !== l?.transport.selfId).map((p) => p.name);
    setPending({ key, leaving, others, connect });
  }, [joinFriend]);

  // a friend's invitation accepted in Steam: their lobby (asking first if this player is busy)
  useEffect(() => {
    const bridge = steamBridge();
    if (!bridge) return;
    return bridge.onJoinRequest((lobbyId) => {
      offerInvite(async () => {
        const [me, joined] = await Promise.all([bridge.available(), bridge.joinLobby(lobbyId)]);
        if (!me.ok || !me.id || !joined.ok || !joined.host) return { error: joined.reason ?? '' };
        return { transport: new SteamTransport(bridge, me.id), host: joined.host, name: me.name ?? 'Player', steam: true };
      }, `steam:${lobbyId}`);
    });
  }, [offerInvite]);

  // a guest: get and check the host's pick (or the game on, for a late joiner), and tell the host where it is
  const target = st?.game?.adventure ?? st?.pick ?? null;
  const targetInfo: { hash: string; updated?: number } | null = !target ? null
    : st?.pickInfo && st.pickInfo.adventure === target ? { hash: st.pickInfo.hash, ...(st.pickInfo.updated ? { updated: st.pickInfo.updated } : {}) }
    : st?.game && st.game.adventure === target ? { hash: st.game.hash } : null;
  const targetKey = target && targetInfo ? `${target}|${targetInfo.hash}|${targetInfo.updated ?? ''}` : '';
  const guestHere = live?.session.role === 'guest' && !!st?.joined;
  useEffect(() => {
    setMyHave(null);
    const l = liveRef.current;
    if (!guestHere || !l || !target || !targetInfo) return;
    let on = true;
    void checkHave(target, targetInfo, (h) => {
      if (!on || liveRef.current !== l) return;
      setMyHave(h);
      const { detail: _d, ...report } = h;
      l.session.report(report);
    }, () => on && liveRef.current === l);
    return () => { on = false; };
  }, [guestHere, targetKey]);   // eslint-disable-line react-hooks/exhaustive-deps

  // a game named by the host: check it and start it (late joiners included); the game gone: back to the lobby
  const game: LobbyGame | null = st?.game ?? null;
  // a Workshop game starts here once this computer has it (a late joiner may still be getting it)
  const gameReady = !game || !isWorkshopId(game.adventure) || live?.session.role !== 'guest' || (myHave?.adventure === game.adventure && myHave.state === 'ready');
  useEffect(() => {
    const l = liveRef.current;
    if (!l || !st?.joined) return;
    if (!game) {
      const was = started.current;
      started.current = 0; left.current = 0;
      if (was && optsRef.current.inGame) { setOpenPlay((n) => n + 1); optsRef.current.onBack(); }   // back on the lobby page, not the menu
      setStarting(false);
      return;
    }
    if (game.n === started.current || game.n === left.current) return;
    if (!gameReady) return;
    started.current = game.n;
    setStarting(true);   // the adventure is loading: the dock says so instead of offering Rejoin
    void (async () => {
      const s = await loadAdventure(game.adventure);
      if (liveRef.current !== l || started.current !== game.n) return;   // the lobby moved on while it loaded
      setStarting(false);
      if (!s) { say("You don't have the adventure your friend chose.", 'error'); return; }
      if (adventureHash(s) !== game.hash) { say('You have a different version of the adventure your friend chose.', 'error'); return; }
      setStatus(null);
      const role = l.session.role;
      const mode = l.session.state.mode;
      lastMode.current = mode;
      optsRef.current.onStart({ adventure: s, n: game.n, setup: {
        transport: l.transport, role, name: l.name, mode, hostId: role === 'guest' ? l.session.host ?? undefined : undefined,
        // the host waits for everyone in the lobby before the game, and its opening, starts (lobby ids are transport ids)
        expect: role === 'host' ? (l.session.state.players ?? []).filter((p) => p.id !== l.transport.selfId).map((p) => ({ id: p.id, name: p.name })) : undefined,
        // a lobby game's session ending only ever means "back to the lobby"; the lobby itself stays
        onEnd: (reason) => { if (reason !== 'closed' && reason !== 'exit' && role === 'guest') { setOpenPlay((n) => n + 1); optsRef.current.onBack(); } },
      } });
    })();
  }, [game, st?.joined, say, gameReady]);   // eslint-disable-line react-hooks/exhaustive-deps

  // once a friend has arrived, the "invited" seat has done its job
  const seated = st?.players.length ?? 1;
  useEffect(() => { step({ t: 'seated', n: seated }); }, [seated, step]);
  // while the seat spins, the player's first click or key back in the page means the invite window has closed
  const phase = inviteSeat?.phase ?? null;
  useEffect(() => {
    if (!phase) return;
    const back = () => step({ t: 'input', now: Date.now() });
    const tick = window.setInterval(() => step({ t: 'tick', now: Date.now() }), 1000);
    if (phase === 'choosing') { window.addEventListener('pointerdown', back, true); window.addEventListener('keydown', back, true); window.addEventListener('focus', back); }
    return () => {
      window.clearInterval(tick);
      window.removeEventListener('pointerdown', back, true); window.removeEventListener('keydown', back, true); window.removeEventListener('focus', back);
    };
  }, [phase, step]);

  /**
   * The version a host names with its pick (`s`: its own copy), and for a Workshop item Steam's update time, with the
   * item written into the Steam lobby's data first (a guest's app gets a Workshop item only when its lobby names it).
   * A string: why it can't be chosen.
   */
  const pickInfoOf = async (id: string, s: Adventure, l: Live): Promise<Omit<PickInfo, 'adventure'> | string> => {
    const bridge = l.steam ? steamBridge() : null;
    const info: Omit<PickInfo, 'adventure'> = { hash: adventureHash(s) };
    const title = typeof s.metadata?.title === 'string' ? s.metadata.title : undefined;
    if (title) info.title = title;
    if (isWorkshopId(id)) {
      const list = await workshopBridge()?.workshopList().catch(() => null);
      const it = list && list.ok ? list.items.find((x) => x.id === id) : undefined;
      if (!it || it.state !== 'installed') return "That Workshop adventure isn't ready on this computer yet.";
      if (it.updated) info.updated = it.updated;
      if (bridge?.setLobbyPick && !(await bridge.setLobbyPick(id))) return "Steam didn't take the choice. Try again.";
    } else void bridge?.setLobbyPick?.(id);
    return info;
  };

  const invite = useCallback(async () => {
    const l = liveRef.current;
    if (l && l.session.role === 'guest') return;
    if (l && !l.steam) { say('Open another tab with ?lobby=join&room=… to join this lobby.'); return; }
    const bridge = steamBridge();
    if (!bridge) { say('Playing together needs the desktop app with Steam.'); return; }
    const me = await bridge.available();
    if (!me.ok || !me.id) { say(`Steam isn't available${me.reason ? `: ${me.reason}` : '.'}`, 'error'); return; }
    let cur = l;
    if (!cur) {
      const made = await bridge.hostLobby();
      if (!made.ok) { say(`Couldn't open a lobby${made.reason ? `: ${made.reason}` : '.'}`, 'error'); return; }
      cur = attach(new SteamTransport(bridge, me.id), 'host', me.name ?? 'Host', true);
    }
    step({ t: 'opened', now: Date.now(), seated: cur.session.state.players.length });
    const opened = await bridge.invite().catch(() => false);
    if (!opened) { step({ t: 'failed' }); say("Steam's invite window didn't open. Is the Steam overlay turned on?", 'error'); }
  }, [attach, say, step]);

  const leave = useCallback(() => {
    const l = liveRef.current;
    if (!l) return;
    l.session.close();
    if (l.steam) void steamBridge()?.leaveLobby();
    else { l.transport.close(); loopbackMade = null; }
    setLive(null); setSt(null); setChat([]); setInviteSeat(null); setStatus(null); setStarting(false);
  }, []);

  /** Host: choose an adventure for everyone (again: none), with this copy's version for the guests to check theirs. */
  const choose = useCallback(async (id: string) => {
    const l = liveRef.current;
    if (!l || l.session.role !== 'host') return;
    const bridge = l.steam ? steamBridge() : null;
    if (l.session.state.pick === id) {
      l.session.choose(null);
      void bridge?.setLobbyPick?.(null);
      return;
    }
    const s = await loadAdventure(id);
    if (liveRef.current !== l) return;
    if (!s) { say("That adventure couldn't be loaded.", 'error'); return; }
    const info = await pickInfoOf(id, s, l);
    if (liveRef.current !== l) return;
    if (typeof info === 'string') { say(info, 'error'); return; }
    l.session.choose(id, info);
  }, [say]);

  /**
   * Host, from a game played alone: make it this lobby's game, already on (docs/STEAM.md → Part 3, "Play together
   * mid-game"). No lobby yet: a Steam lobby is opened, as Invite does. The adventure is chosen and started in the
   * lobby without loading anything here (the game on screen is it), so a friend who joins is taken straight into it
   * like any late joiner, and Steam's invite window opens. The co-op setup for the game on screen, or null (why is
   * in the lobby's status).
   */
  const hostGame = useCallback(async (s: Adventure): Promise<CoopSetup | null> => {
    const id = s?.metadata?.id;
    if (typeof id !== 'string' || !ADVENTURE_ID.test(id)) return null;
    let l = liveRef.current;
    if (l && (l.session.role !== 'host' || l.session.state.game)) return null;
    let fresh = false;
    if (!l) {
      const bridge = steamBridge();
      if (!bridge) return null;
      const me = await bridge.available();
      if (!me.ok || !me.id) return null;
      const made = await bridge.hostLobby();
      if (!made.ok) return null;
      l = attach(new SteamTransport(bridge, me.id), 'host', me.name ?? 'Host', true);
      fresh = true;
    }
    const info = await pickInfoOf(id, s, l);
    if (liveRef.current !== l || typeof info === 'string' || l.session.state.game) {
      if (fresh && liveRef.current === l) leave();
      return null;
    }
    l.session.choose(id, info);
    const game = l.session.startGame(id, info.hash);
    // the game is on screen already: the lobby's game effect must not load and start it again here
    started.current = game.n; left.current = 0;
    lastMode.current = l.session.state.mode;
    if (l.steam) { void steamBridge()?.setLobbyAdventure({ adventure: id, hash: info.hash }); void invite(); }
    const lobbyNow = l;
    return {
      transport: l.transport, role: 'host', name: l.name, mode: l.session.state.mode,
      ...(l.steam ? { onInvite: () => { void invite(); } } : {}),
      // End co-op (the chip): the lobby's game ends for the friends (back to their lobby), and this player plays on
      // alone, the lobby kept; started is cleared first so the game effect doesn't take this player off the game too
      onEnd: (reason) => {
        if (reason !== 'left' || liveRef.current !== lobbyNow) return;
        started.current = 0;
        lobbyNow.session.endGame();
        if (lobbyNow.steam) void steamBridge()?.setLobbyAdventure(null);
      },
    };
  }, [attach, invite, leave]);   // eslint-disable-line react-hooks/exhaustive-deps

  const begin = useCallback(async () => {
    const l = liveRef.current;
    const pick = l?.session.state.pick;
    if (!l || l.session.role !== 'host' || !pick) return;
    const lst = l.session.state;
    if (!everyoneHasPick(lst)) {
      const waiting = lst.players.filter((p) => p.slot !== 0 && !lst.have.some((h) => h.slot === p.slot && h.adventure === pick && h.state === 'ready')).map((p) => p.name);
      say(`Waiting for ${waiting.join(' and ')} to have it.`);
      return;
    }
    const s = await loadAdventure(pick);
    if (!s) { say("That adventure couldn't be loaded.", 'error'); return; }
    const hash = adventureHash(s);
    if (lst.pickInfo && lst.pickInfo.hash !== hash) { say('This adventure changed since you chose it. Choose it again.', 'error'); return; }
    l.session.startGame(pick, hash);
    if (l.steam) void steamBridge()?.setLobbyAdventure({ adventure: pick, hash });
  }, [say]);


  /** The player leaves the lobby's game (☰ or the end card). The host ends it for everyone. */
  const leaveGame = useCallback(() => {
    const l = liveRef.current;
    if (!l) return;
    if (l.session.role === 'host') {
      l.session.endGame();
      if (l.steam) void steamBridge()?.setLobbyAdventure(null);
    } else left.current = started.current;
    started.current = 0;
    setOpenPlay((n) => n + 1);
  }, []);

  const rejoin = useCallback(() => {
    left.current = 0;
    started.current = 0;
    setSt((s) => (s ? { ...s } : s));   // re-run the game effect
  }, []);

  const view: LobbyView = useMemo(() => {
    const me = live?.name ?? steamName ?? 'You';
    if (!live || !st) {
      return {
        role: 'solo', seats: [{ slot: 0, name: me, you: true, host: true }], invited: 0, canInvite: canSteam,
        pick: null, suggestions: [], gameOn: false, status,
        onInvite: () => { void invite(); }, onChoose: () => {}, onSuggest: () => {}, onBegin: () => {}, onLeave: () => {}, onRejoin: () => {},
      };
    }
    const host = st.players.find((p) => p.slot === 0);
    const guest = live.session.role === 'guest';
    return {
      role: guest ? 'guest' : 'host',
      seats: st.players.map((p) => {
        const h = p.slot !== 0 && st.pick ? st.have.find((x) => x.slot === p.slot && x.adventure === st.pick) : undefined;
        return { slot: p.slot, name: p.name, you: p.slot === st.slot, host: p.slot === 0, ...(st.pick && p.slot !== 0 ? { have: h ? { state: h.state, progress: h.progress, why: h.why } : null } : {}) };
      }),
      invited: guest || !inviteSeat ? 0 : 1,
      inviting: guest ? null : phase,
      onCancelInvite: () => step({ t: 'cancel' }),
      canInvite: !guest,
      hostName: host?.name,
      pick: st.game ? st.game.adventure : st.pick,
      pickTitle: st.pickInfo?.title,
      pickReady: everyoneHasPick(st),
      myHave: guest ? myHave : undefined,
      suggestions: st.suggestions,
      mySuggestion: guest ? st.suggestions.find((x) => x.slot === st.slot)?.adventure ?? null : undefined,
      gameOn: !!st.game && !opts.inGame && !starting,
      starting: !!st.game && !opts.inGame && starting,
      status,
      onInvite: () => { void invite(); },
      onChoose: (id) => { if (!guest) void choose(id); },
      onSuggest: (id) => {
        if (!guest) return;
        const mine = st.suggestions.find((x) => x.slot === st.slot)?.adventure;
        live.session.suggest(mine === id ? null : id);
      },
      onBegin: () => { void begin(); },
      onLeave: leave,
      onRejoin: rejoin,
      mode: st.mode,
      onMode: (m) => { if (!guest) live.session.setMode(m); },
      chat,
      onChat: (text) => live.session.sendChat(text),
    };
  }, [chat, live, st, inviteSeat, phase, step, canSteam, steamName, status, starting, invite, begin, choose, leave, rejoin, myHave, opts.inGame]);

  // tabs mode only (?lobby=…): the lobby for tools/playthrough/lobby.cjs to read and drive
  useEffect(() => {
    if (!loopbackMade) return;
    (window as unknown as { __lobby?: unknown }).__lobby = {
      view, state: st, inGame: opts.inGame, get lastMode() { return lastMode.current; }, chat: chat.map((l) => ({ slot: l.slot, name: l.name, text: l.text })),
      invite: pending && { leaving: pending.leaving, others: pending.others },
      // an invitation to another tab's lobby, as a friend's Steam invite arrives (tools/playthrough/lobby.cjs)
      inviteTo: (room: string, name: string) => {
        if (!ROOM.test(room)) return;
        offerInvite(async () => {
          const transport = new LoopbackTransport(`lobby-${room}`, {});
          loopbackMade = { transport, role: 'guest', name, hostId: `lobby-host-${room}` };
          return { transport, host: `lobby-host-${room}`, name, steam: false };
        }, `tabs:${room}`);
      },
    };
  }, [view, st, chat, opts.inGame, pending, offerInvite]);

  const acceptInvite = useCallback(() => { const i = pending; if (i) void joinFriend(i.connect); }, [pending, joinFriend]);
  const declineInvite = useCallback(() => setPending(null), []);
  const sendChat = useCallback((text: string) => liveRef.current?.session.sendChat(text) ?? false, []);
  /** A game played alone can become this player's lobby game (hostGame): in a lobby this player hosts with no game
   *  on, or with Steam to open one. Not as a guest in someone else's lobby. */
  const canHostGame = live ? live.session.role === 'host' && !st?.game : canSteam;
  return { view, openPlay, inLobby: !!live, canHostGame, hostGame, chat, sendChat, mySlot: st?.slot ?? 0, leaveGame, isHost: live?.session.role === 'host', players: st?.players.length ?? 1,
    invite: pending && { leaving: pending.leaving, others: pending.others }, acceptInvite, declineInvite };
}
