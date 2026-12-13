import { useEffect, useState } from 'react';
import './App.css';
import type { Scenario } from './engine/types';
import { ScenarioPlayer } from './components/ScenarioPlayer';
import { ScenarioLoader } from './components/ScenarioLoader';
import { DocsViewer } from './components/DocsViewer';
import { unloadPackage } from './engine/assetResolver';
import type { CoopSetup } from './components/ScenarioPlayer';
import { LoopbackTransport, SteamTransport, steamBridge } from './coop/transport';
import { scenarioHash } from './coop/stateHash';

// ?coop=host|join&room=<name>[&name=<player>]: co-op between tabs of this browser (LoopbackTransport), for building
// and testing co-op without Steam (docs/STEAM.md → Part 3). The host tab's id is fixed by the room.
const ROOM = /^[a-z0-9-]{1,40}$/i;
function loopbackCoop(): CoopSetup | undefined {
  const p = new URLSearchParams(window.location.search);
  const role = p.get('coop'), room = p.get('room') ?? 'local';
  if ((role !== 'host' && role !== 'join') || !ROOM.test(room)) return undefined;
  const hostId = `host-${room}`;
  const delayMs = Number(p.get('lag') ?? 0) || 0;
  const transport = new LoopbackTransport(room, { ...(role === 'host' ? { selfId: hostId } : {}), delayMs, jitterMs: delayMs / 2 });
  const name = (p.get('name') ?? (role === 'host' ? 'Host' : 'Guest')).slice(0, 32);
  return role === 'host' ? { transport, role: 'host', name } : { transport, role: 'guest', name, hostId };
}

const SCENARIO_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;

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
  const [scenario, setScenario] = useState<Scenario | null>(null);
  // a game started from a password (setting.passwords): its id
  const [password, setPassword] = useState<string | undefined>(undefined);
  // Continue (an adventure's card): start from its newest save (saves.ts)
  const [continueSave, setContinueSave] = useState(false);
  // The menu may jump straight into a game on the first visit only (?play=<id>, ?dev …); leaving a game shows it.
  const [firstVisit, setFirstVisit] = useState(true);
  // co-op: a session this game starts with (a tab's ?coop=…, or a Steam invite accepted)
  const [coop, setCoop] = useState<CoopSetup | undefined>(() => loopbackCoop());
  const [coopKey, setCoopKey] = useState(0);
  // ?docs=<id>: the creator guides, read in the app
  const [docs, setDocs] = useState<string | null>(docsParam);
  useEffect(() => {
    const onPop = () => setDocs(docsParam());
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  // The desktop app with Steam: a friend's invitation accepted in Steam opens their game here, as a guest
  useEffect(() => {
    const bridge = steamBridge();
    if (!bridge) return;
    return bridge.onJoinRequest((lobby) => {
      void (async () => {
        const [me, joined] = await Promise.all([bridge.available(), bridge.joinLobby(lobby)]);
        if (!me.ok || !me.id || !joined.ok || !joined.host || !joined.scenario || !SCENARIO_ID.test(joined.scenario)) {
          window.alert(`Couldn't join your friend's game${joined.reason ? `: ${joined.reason}` : '.'}`);
          return;
        }
        const r = await fetch(`/scenarios/${joined.scenario}/scenario.json`);
        if (!r.ok) { window.alert("You don't have the adventure your friend is playing."); void bridge.leaveLobby(); return; }
        const s = (await r.json()) as Scenario;
        if (scenarioHash(s) !== joined.hash) { window.alert('You have a different version of the adventure your friend is playing.'); void bridge.leaveLobby(); return; }
        unloadPackage();
        setPassword(undefined); setContinueSave(false);
        setCoop({ transport: new SteamTransport(bridge, me.id), role: 'guest', name: me.name ?? 'Player', hostId: joined.host,
          onEnd: () => { void bridge.leaveLobby(); } });
        setCoopKey((k) => k + 1);
        setScenario(s);
      })();
    });
  }, []);

  // a package's files are blob: URLs; once its game has gone (unmounted), revoke them
  useEffect(() => { if (!scenario) unloadPackage(); }, [scenario]);

  if (docs !== null) return <DocsViewer docId={docs} />;

  if (scenario) {
    const bridge = steamBridge();
    // Host this game for friends (☰ Play together): a Steam lobby, then Steam's invite window
    const startCoop = bridge ? async (): Promise<CoopSetup | null> => {
      const me = await bridge.available();
      if (!me.ok || !me.id) return null;
      const lobby = await bridge.hostLobby({ scenario: scenario.metadata.id, hash: scenarioHash(scenario) });
      if (!lobby.ok) return null;
      void bridge.invite();
      return { transport: new SteamTransport(bridge, me.id), role: 'host', name: me.name ?? 'Host',
        onInvite: () => { void bridge.invite(); }, onEnd: () => { void bridge.leaveLobby(); } };
    } : undefined;
    return <ScenarioPlayer key={`${scenario.metadata.id}:${password ?? ''}:${continueSave}:${coopKey}`} scenario={scenario} startPassword={password} startSave={continueSave}
      coop={coop} startCoop={startCoop}
      onExit={() => { coop?.onEnd?.('exit'); setCoop(undefined); setFirstVisit(false); setScenario(null); setPassword(undefined); setContinueSave(false); }} />;
  }

  return <ScenarioLoader onLoad={(s, opts) => {
    setPassword(opts?.password ?? (firstVisit ? startParam() : undefined));
    setContinueSave(!!(opts as { continue?: boolean } | undefined)?.continue || (firstVisit && continueParam()));
    setScenario(s);
  }} autoLaunch={firstVisit} />;
}

export default App;
