import { useEffect, useState } from 'react';
import './App.css';
import type { Scenario } from './engine/types';
import { ScenarioPlayer } from './components/ScenarioPlayer';
import { ScenarioLoader } from './components/ScenarioLoader';
import { DocsViewer } from './components/DocsViewer';

const docsParam = () => new URLSearchParams(window.location.search).get('docs');

function App() {
  const [scenario, setScenario] = useState<Scenario | null>(null);
  // The menu may jump straight into a game on the first visit only (?play=<id>, ?dev …); leaving a game shows it.
  const [firstVisit, setFirstVisit] = useState(true);
  // ?docs=<id>: the creator guides, read in the app
  const [docs, setDocs] = useState<string | null>(docsParam);
  useEffect(() => {
    const onPop = () => setDocs(docsParam());
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  if (docs !== null) return <DocsViewer docId={docs} />;

  if (scenario) {
    return <ScenarioPlayer scenario={scenario} onExit={() => { setFirstVisit(false); setScenario(null); }} />;
  }

  return <ScenarioLoader onLoad={setScenario} autoLaunch={firstVisit} />;
}

export default App;
