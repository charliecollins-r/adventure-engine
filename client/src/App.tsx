import { useEffect, useState } from 'react';
import './App.css';
import type { Scenario } from './engine/types';
import { ScenarioPlayer } from './components/ScenarioPlayer';
import { ScenarioLoader } from './components/ScenarioLoader';
import { DocsViewer } from './components/DocsViewer';
import { unloadPackage } from './engine/assetResolver';

const docsParam = () => new URLSearchParams(window.location.search).get('docs');
// ?password=<id> (or ?devSkip=<N>, a setting.dev_skip milestone): the first game starts there, past the opening, as a
// player who typed that code does (tools/playthrough's route "start" step)
const startParam = () => {
  const p = new URLSearchParams(window.location.search);
  return p.get('password') ?? (p.get('devSkip') != null ? `dev_skip:${p.get('devSkip')}` : null) ?? undefined;
};

function App() {
  const [scenario, setScenario] = useState<Scenario | null>(null);
  // a game started from a password (setting.passwords): its id
  const [password, setPassword] = useState<string | undefined>(undefined);
  // The menu may jump straight into a game on the first visit only (?play=<id>, ?dev …); leaving a game shows it.
  const [firstVisit, setFirstVisit] = useState(true);
  // ?docs=<id>: the creator guides, read in the app
  const [docs, setDocs] = useState<string | null>(docsParam);
  useEffect(() => {
    const onPop = () => setDocs(docsParam());
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  // a package's files are blob: URLs; once its game has gone (unmounted), revoke them
  useEffect(() => { if (!scenario) unloadPackage(); }, [scenario]);

  if (docs !== null) return <DocsViewer docId={docs} />;

  if (scenario) {
    return <ScenarioPlayer key={`${scenario.metadata.id}:${password ?? ''}`} scenario={scenario} startPassword={password}
      onExit={() => { setFirstVisit(false); setScenario(null); setPassword(undefined); }} />;
  }

  return <ScenarioLoader onLoad={(s, opts) => { setPassword(opts?.password ?? (firstVisit ? startParam() : undefined)); setScenario(s); }} autoLaunch={firstVisit} />;
}

export default App;
