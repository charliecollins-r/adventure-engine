import { useState, useEffect, useRef, type CSSProperties } from 'react';
import type { Scenario } from '../engine/types';
import { enterFullscreen } from '../fullscreen';
import { GUIDES } from './DocsViewer';

interface ScenarioLoaderProps {
  onLoad: (scenario: Scenario) => void;
  /**
   * Skip the menu and start a scenario straight away when the URL asks for it: ?play=<id>, or the developer
   * parameters ?dev / ?skipIntro / ?view (the first scenario in the manifest). Only on the first visit,
   * so leaving a game always lands on the menu.
   */
  autoLaunch?: boolean;
}

/** What a newcomer needs to know first: an adventure is data. */
const BUILD_STEPS = [
  { n: '1', title: 'Write a scenario.json', text: 'Rooms, objects, items, puzzles, dialogue and deaths, all as plain JSON. No code.' },
  { n: '2', title: 'Drop in images and audio', text: 'A painting per room, sprites, music and voices in the same folder.' },
  { n: '3', title: 'Check it, then play it', text: 'The validator catches mistakes, and the soft-lock search proves it can be finished.' },
];

/** The rest of the gallery: what is coming, so the flagship demo reads as one of many. */
const COMING = [
  { title: 'More adventures', text: 'New stories are on the way.', tag: 'More to come' },
  { title: 'Community adventures', text: 'Browse and subscribe on the Steam Workshop.', tag: 'Coming soon' },
  { title: 'Your adventure', text: 'A JSON file, images and sounds are all it takes.', tag: 'Build your own', build: true },
];

interface ScenarioMeta {
  id: string;
  title: string;
  description: string;
  difficulty?: string;
  estimated_minutes?: number;
  credits?: string;
  cover?: string;
  menuAudio?: string;
  menuVolume?: number;
  loading: boolean;
  error?: string;
}

/** Specks of dust drifting up through the light: fixed positions and timings (no randomness between renders). */
const MOTES = Array.from({ length: 26 }, (_, i) => {
  const r = (n: number) => ((Math.sin(i * 12.9898 + n * 78.233) * 43758.5453) % 1 + 1) % 1;
  return { x: 30 + r(1) * 68, size: 1.5 + r(2) * 2.5, dur: 16 + r(3) * 18, delay: -r(4) * 30, sway: Math.round((r(5) - 0.5) * 80) };
});

const SERIF = '"Georgia", "Times New Roman", serif';
const MONO = 'ui-monospace, Menlo, monospace';
const styles: Record<string, CSSProperties> = {
  // A full-screen title screen: the flagship adventure's painting breathes behind the engine's own menu.
  screen: { position: 'fixed', inset: 0, background: '#050504', overflow: 'hidden', color: '#e8dcc0', fontFamily: SERIF },
  breathe: { position: 'absolute', inset: 0, animation: 'kq-title-breathe 9s ease-in-out infinite', willChange: 'transform, filter' },
  glow: {
    position: 'absolute', inset: '-10%', pointerEvents: 'none', mixBlendMode: 'screen',
    background: 'radial-gradient(ellipse 45% 40% at 72% 38%, rgba(255,214,150,0.30), rgba(255,180,90,0.07) 55%, rgba(0,0,0,0) 75%)',
    animation: 'kq-title-glow 9s ease-in-out infinite',
  },
  motes: { position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'hidden' },
  art: { position: 'absolute', inset: '-2%', backgroundSize: 'cover', backgroundPosition: 'center', animation: 'kq-title-drift 40s ease-in-out infinite alternate' },
  shade: {
    position: 'absolute', inset: 0,
    background: 'linear-gradient(90deg, rgba(5,5,4,0.94) 0%, rgba(5,5,4,0.78) 38%, rgba(5,5,4,0.35) 70%, rgba(5,5,4,0.55) 100%), linear-gradient(0deg, rgba(5,5,4,0.95) 0%, rgba(5,5,4,0.6) 32%, rgba(5,5,4,0) 60%)',
  },
  // the content scrolls on short windows; columns stack on narrow ones (see the media query in CSS)
  content: {
    position: 'absolute', inset: 0, overflowY: 'auto', padding: 'clamp(20px, 5vh, 56px) max(16px, 5vw) 20px',
    display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) minmax(300px, 400px)', gridTemplateRows: 'auto auto auto auto', alignContent: 'safe center', gap: '24px 48px', boxSizing: 'border-box',
  },
  hero: { alignSelf: 'center', display: 'flex', flexDirection: 'column', gap: '16px', maxWidth: '620px' },
  eyebrow: { fontFamily: MONO, fontSize: '12px', letterSpacing: '4px', color: '#9a8a64', textTransform: 'uppercase' },
  title: { fontSize: 'clamp(40px, 6vw, 84px)', letterSpacing: '6px', color: '#d9b54a', textTransform: 'uppercase', lineHeight: 1, textShadow: '0 2px 24px rgba(0,0,0,0.7)', animation: 'kq-title-shine 9s ease-in-out infinite' },
  tagline: { fontSize: 'clamp(17px, 1.6vw, 21px)', lineHeight: 1.55, color: '#e2d6b8', maxWidth: '40ch', textShadow: '0 1px 3px #000' },
  formula: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', fontFamily: MONO, fontSize: '13px', color: '#cfc3a6' },
  chip: { border: '1px solid rgba(217,181,74,0.5)', borderRadius: '3px', padding: '4px 9px', background: 'rgba(10,9,7,0.6)', color: '#f0d27a' },
  plus: { color: '#8a7a5a' },
  ctaRow: { display: 'flex', flexWrap: 'wrap', gap: '12px', marginTop: '6px' },
  play: {
    padding: '13px 30px', fontFamily: SERIF, fontSize: '17px', letterSpacing: '3px', textTransform: 'uppercase',
    color: '#120e06', background: '#d9b54a', border: '1px solid #f0d27a', borderRadius: '3px', cursor: 'pointer', boxShadow: '0 4px 24px rgba(217,181,74,0.25)',
    animation: 'kq-play-pulse 4.5s ease-in-out infinite',
  },
  ghost: {
    padding: '13px 26px', fontFamily: SERIF, fontSize: '17px', letterSpacing: '3px', textTransform: 'uppercase', color: '#f0d27a',
    background: 'rgba(10,9,7,0.55)', border: '1px solid rgba(217,181,74,0.6)', borderRadius: '3px', cursor: 'pointer', textDecoration: 'none',
  },
  build: {
    alignSelf: 'center', background: 'rgba(10,9,7,0.82)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '8px',
    padding: '20px 22px', display: 'grid', gap: '14px', backdropFilter: 'blur(4px)',
  },
  buildTitle: { fontSize: '20px', color: '#f0d27a', letterSpacing: '1px' },
  step: { display: 'grid', gridTemplateColumns: '28px 1fr', gap: '10px', alignItems: 'start' },
  stepN: { width: '26px', height: '26px', borderRadius: '50%', border: '1px solid #d9b54a', color: '#d9b54a', display: 'grid', placeItems: 'center', fontFamily: MONO, fontSize: '13px' },
  stepTitle: { color: '#e8dcc0', fontSize: '15px' },
  stepText: { color: '#9a8c6c', fontSize: '13px', lineHeight: 1.5, marginTop: '2px' },
  links: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px 12px', borderTop: '1px solid rgba(120,100,60,0.35)', paddingTop: '12px' },
  docLink: { color: '#d9b54a', textDecoration: 'none', fontSize: '14px', padding: '4px 0', background: 'none', border: 'none', textAlign: 'left', cursor: 'pointer', fontFamily: SERIF },
  galleryHead: { gridColumn: '1 / -1', display: 'flex', alignItems: 'baseline', gap: '14px', fontFamily: MONO, fontSize: '12px', letterSpacing: '3px', color: '#9a8a64', textTransform: 'uppercase' },
  gallery: { gridColumn: '1 / -1', display: 'flex', gap: '16px', overflowX: 'auto', paddingBottom: '8px', scrollSnapType: 'x mandatory', overflowY: 'hidden', minHeight: '262px' },
  card: {
    flex: '0 0 auto', width: '240px', borderRadius: '8px', border: '1px solid rgba(120,100,60,0.5)', background: 'rgba(10,9,7,0.82)',
    overflow: 'hidden', display: 'flex', flexDirection: 'column', scrollSnapAlign: 'start', textAlign: 'left', color: '#e8dcc0', fontFamily: SERIF, padding: 0,
  },
  cardFeatured: { width: '340px', border: '1px solid #d9b54a', boxShadow: '0 6px 30px rgba(0,0,0,0.5)', cursor: 'pointer' },
  cardSoon: { border: '1px dashed rgba(120,100,60,0.6)', background: 'rgba(10,9,7,0.55)' },
  thumb: { height: '120px', flexShrink: 0, backgroundSize: 'cover', backgroundPosition: 'center', position: 'relative' },
  thumbSoon: { height: '120px', flexShrink: 0, display: 'grid', placeItems: 'center', color: '#5a4d32', fontSize: '42px', background: 'repeating-linear-gradient(135deg, rgba(60,50,30,0.25) 0 10px, rgba(0,0,0,0) 10px 20px)' },
  badge: { position: 'absolute', left: '10px', top: '10px', fontFamily: MONO, fontSize: '10px', letterSpacing: '2px', textTransform: 'uppercase', background: '#d9b54a', color: '#120e06', padding: '3px 7px', borderRadius: '2px' },
  cardBody: { padding: '12px 14px 14px', display: 'grid', gap: '6px' },
  cardTitle: { fontSize: '17px', color: '#f0d27a' },
  cardText: { fontSize: '13px', color: '#9a8c6c', lineHeight: 1.5 },
  cardTag: { fontFamily: MONO, fontSize: '10px', letterSpacing: '2px', color: '#8a7a5a', textTransform: 'uppercase' },
  credits: { gridColumn: '1 / -1', fontFamily: MONO, fontSize: '11px', color: '#7a6a4a', textAlign: 'right' },
};

export function ScenarioLoader({ onLoad, autoLaunch }: ScenarioLoaderProps) {
  const [metas, setMetas] = useState<ScenarioMeta[]>([]);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    fetch('/scenarios/manifest.json')
      .then((r) => r.json())
      .then((ids: string[]) => {
        setMetas(
          ids.map((id) => ({
            id,
            title: id.replace(/-/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()),
            description: '',
            loading: true,
          })),
        );
        const params = new URLSearchParams(window.location.search);
        const direct = params.get('play') || (['dev', 'skipIntro', 'view'].some((k) => params.has(k)) ? ids[0] : null);
        if (autoLaunch && direct) {
          fetch(`/scenarios/${direct}/scenario.json`)
            .then((r) => r.json())
            .then((data) => onLoad(data as Scenario))
            .catch(() => {});
          return;
        }
        ids.forEach((id) => {
          fetch(`/scenarios/${id}/scenario.json`)
            .then((r) => r.json())
            .then((data) => {
              setMetas((prev) =>
                prev.map((m) =>
                  m.id === id
                    ? {
                        ...m,
                        title: data.metadata?.title ?? m.title,
                        description: data.metadata?.description ?? '',
                        difficulty: data.metadata?.difficulty,
                        estimated_minutes: data.metadata?.estimated_minutes,
                        credits: data.metadata?.credits,
                        cover: data.metadata?.cover ?? (data.views?.[0]?.background_file as string | undefined),
                        menuAudio: data.metadata?.menu_audio,
                        menuVolume: data.metadata?.menu_audio_volume,
                        loading: false,
                      }
                    : m,
                ),
              );
            })
            .catch(() => {
              setMetas((prev) =>
                prev.map((m) =>
                  m.id === id ? { ...m, loading: false, error: 'Failed to load' } : m,
                ),
              );
            });
        });
      })
      .catch(() => {
        // No manifest — show upload-only mode
      });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCardClick = async (id: string) => {
    if (loadingId) return;
    setLoadingId(id);
    try {
      const r = await fetch(`/scenarios/${id}/scenario.json`);
      const scenario = (await r.json()) as Scenario;
      onLoad(scenario);
    } catch {
      setLoadingId(null);
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const scenario = JSON.parse(reader.result as string) as Scenario;
        onLoad(scenario);
      } catch {
        alert('Invalid JSON file');
      }
    };
    reader.readAsText(file);
  };

  const featured = metas[0];
  // metadata.menu_audio: a looping bed under the title screen, faded in; browsers that block autoplay start it on the
  // first click or key. It is allowed past the audio gate (data-menu-audio) and stops when the menu goes away.
  const menuAudioUrl = featured?.menuAudio ? `/scenarios/${featured.id}/${featured.menuAudio}` : null;
  const menuVolume = featured?.menuVolume ?? 0.7;
  useEffect(() => {
    if (!menuAudioUrl) return;
    const a = new Audio(menuAudioUrl);
    a.loop = true; a.volume = 0; a.dataset.menuAudio = '1';
    let fade = 0;
    const fadeTo = (target: number, ms: number) => {
      clearInterval(fade);
      const from = a.volume, t0 = performance.now();
      fade = window.setInterval(() => {
        const k = Math.min(1, (performance.now() - t0) / ms);
        a.volume = from + (target - from) * k;
        if (k >= 1) clearInterval(fade);
      }, 50);
    };
    const start = () => { a.play().then(() => { fadeTo(menuVolume, 2500); remove(); }).catch(() => {}); };
    const remove = () => { window.removeEventListener('pointerdown', start); window.removeEventListener('keydown', start); };
    window.addEventListener('pointerdown', start); window.addEventListener('keydown', start);
    start();
    return () => { remove(); clearInterval(fade); a.pause(); a.src = ''; };
  }, [menuAudioUrl, menuVolume]);
  const others = metas.slice(1);
  const start = (id: string) => { enterFullscreen(); handleCardClick(id); };
  const openGuide = (id: string) => window.open(`/?docs=${id}`, '_blank', 'noopener');
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Enter' && featured && !featured.loading && !loadingId && (e.target as HTMLElement)?.tagName !== 'BUTTON') start(featured.id); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });
  const short = (t: string, n: number) => (t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t);
  const ready = featured && !featured.loading && !featured.error;

  return (
    <div style={styles.screen} data-title-screen>
      <style>{'@keyframes kq-title-drift { from { transform: scale(1.02) translate(0, 0); } to { transform: scale(1.09) translate(-1.5%, -1%); } } @keyframes kq-title-breathe { 0%, 100% { transform: scale(1); filter: brightness(0.92) saturate(1); } 50% { transform: scale(1.035); filter: brightness(1.04) saturate(1.08); } } @keyframes kq-title-glow { 0%, 100% { opacity: 0.35; transform: translate(0, 0) scale(1); } 50% { opacity: 0.7; transform: translate(-3%, 2%) scale(1.08); } } @keyframes kq-title-mote { 0% { transform: translate(0, 0); opacity: 0; } 12% { opacity: 0.8; } 85% { opacity: 0.5; } 100% { transform: translate(var(--kq-sway, 20px), -105vh); opacity: 0; } } @keyframes kq-title-shine { 0%, 100% { text-shadow: 0 2px 24px rgba(0,0,0,0.7); } 50% { text-shadow: 0 2px 24px rgba(0,0,0,0.7), 0 0 28px rgba(217,181,74,0.35); } } @keyframes kq-play-pulse { 0%, 100% { box-shadow: 0 4px 24px rgba(217,181,74,0.25); } 50% { box-shadow: 0 4px 34px rgba(217,181,74,0.5); } } @media (prefers-reduced-motion: reduce) { [data-title-art], [data-title-breathe], [data-title-glow], [data-title-mote], [data-play], [data-title-name] { animation: none !important; } [data-title-mote] { display: none; } } [data-play]:hover, [data-play]:focus-visible { background: #f0d27a !important; outline: none; } [data-ghost]:hover, [data-ghost]:focus-visible { background: rgba(217,181,74,0.15) !important; outline: none; } [data-doc-link]:hover, [data-doc-link]:focus-visible { color: #f0d27a !important; text-decoration: underline !important; outline: none; } [data-card]:hover, [data-card]:focus-visible { border-color: #f0d27a !important; outline: none; } @media (max-width: 900px) { [data-menu-content] { grid-template-columns: minmax(0, 1fr) !important; grid-template-rows: auto !important; } }'}</style>
      {featured?.cover && (
        // The flagship's painting breathes: a slow in-and-out (9 s) over a long drift (40 s), with light that swells with it.
        <div data-title-breathe style={styles.breathe}>
          <div data-title-art style={{ ...styles.art, backgroundImage: `url(/scenarios/${featured.id}/${featured.cover})` }} />
        </div>
      )}
      <div data-title-glow style={styles.glow} />
      <div aria-hidden style={styles.motes}>
        {MOTES.map((m, i) => (
          <span key={i} data-title-mote style={{ position: 'absolute', left: `${m.x}%`, bottom: '-4%', width: m.size, height: m.size, borderRadius: '50%',
            ['--kq-sway' as string]: `${m.sway}px`, background: 'rgba(255,236,190,0.8)', boxShadow: '0 0 6px rgba(255,220,150,0.7)', opacity: 0,
            animation: `kq-title-mote ${m.dur}s linear ${m.delay}s infinite` }} />
        ))}
      </div>
      <div data-title-shade style={styles.shade} />
      <input ref={fileRef} type="file" accept=".json" style={{ display: 'none' }} onChange={handleFileUpload} />

      <div data-menu-content style={styles.content}>
        {/* The engine first: what it is, and how little an adventure takes */}
        <div style={styles.hero}>
          <div style={styles.eyebrow}>Point-and-click adventures, built from data</div>
          <div data-title-name style={styles.title}>Adventure Engine</div>
          <div style={styles.tagline}>Make a Sierra-style adventure without writing code. Describe it in one JSON file, add your paintings and sounds, and it plays.</div>
          <div style={styles.formula} aria-label="scenario.json plus images plus audio equals an adventure">
            <span style={styles.chip}>scenario.json</span><span style={styles.plus}>+</span>
            <span style={styles.chip}>images</span><span style={styles.plus}>+</span>
            <span style={styles.chip}>audio</span><span style={styles.plus}>=</span>
            <span style={{ color: '#e8dcc0' }}>a whole adventure</span>
          </div>
          <div style={styles.ctaRow}>
            <button data-play autoFocus style={styles.play} disabled={!ready || !!loadingId} onClick={() => featured && start(featured.id)}>
              {loadingId === featured?.id ? 'Loading…' : 'Play the demo'}
            </button>
            <button data-ghost style={styles.ghost} onClick={() => openGuide('builder')}>Build your own</button>
          </div>
        </div>

        {/* Build your own: the three steps, and where to read more */}
        <div data-build style={styles.build}>
          <div style={styles.buildTitle}>Build your own adventure</div>
          {BUILD_STEPS.map((st) => (
            <div key={st.n} style={styles.step}>
              <div style={styles.stepN}>{st.n}</div>
              <div><div style={styles.stepTitle}>{st.title}</div><div style={styles.stepText}>{st.text}</div></div>
            </div>
          ))}
          <div style={styles.links}>
            {GUIDES.map((g) => (
              <button key={g.id} data-doc-link style={styles.docLink} onClick={() => openGuide(g.id)}>{g.title} →</button>
            ))}
            <a data-doc-link style={styles.docLink} href="/editor.html" target="_blank" rel="noopener">Visual editor →</a>
            <button data-doc-link style={styles.docLink} onClick={() => fileRef.current?.click()}>Load your own…</button>
          </div>
        </div>

        {/* The gallery: the flagship demo first, then what is coming */}
        <div style={styles.galleryHead}><span>Adventures</span><span style={{ letterSpacing: '1px', textTransform: 'none', color: '#7a6c4c' }}>Made with Adventure Engine</span></div>
        <div data-gallery style={styles.gallery}>
          {featured && (
            <button data-card data-featured style={{ ...styles.card, ...styles.cardFeatured }} disabled={!ready || !!loadingId} onClick={() => start(featured.id)}>
              <div style={{ ...styles.thumb, backgroundImage: featured.cover ? `url(/scenarios/${featured.id}/${featured.cover})` : undefined }}>
                <span style={styles.badge}>Flagship demo</span>
              </div>
              <div style={styles.cardBody}>
                <div style={styles.cardTitle}>{featured.title}</div>
                {featured.description && <div style={styles.cardText}>{short(featured.description, 120)}</div>}
                <div style={styles.cardTag}>{featured.difficulty ? `${featured.difficulty} · ` : ''}Act 1 · Play</div>
              </div>
            </button>
          )}
          {others.map((m) => (
            <button key={m.id} data-card style={styles.card} disabled={m.loading || !!m.error || !!loadingId} onClick={() => start(m.id)}>
              <div style={{ ...styles.thumb, backgroundImage: m.cover ? `url(/scenarios/${m.id}/${m.cover})` : undefined }} />
              <div style={styles.cardBody}>
                <div style={styles.cardTitle}>{m.title}</div>
                {m.description && <div style={styles.cardText}>{short(m.description, 90)}</div>}
              </div>
            </button>
          ))}
          {COMING.map((c) => (
            c.build ? (
              <button key={c.title} data-card style={{ ...styles.card, ...styles.cardSoon, cursor: 'pointer' }} onClick={() => openGuide('builder')}>
                <div style={styles.thumbSoon}>+</div>
                <div style={styles.cardBody}><div style={styles.cardTitle}>{c.title}</div><div style={styles.cardText}>{c.text}</div><div style={styles.cardTag}>{c.tag} →</div></div>
              </button>
            ) : (
              <div key={c.title} data-card aria-disabled="true" style={{ ...styles.card, ...styles.cardSoon }}>
                <div style={styles.thumbSoon}>…</div>
                <div style={styles.cardBody}><div style={styles.cardTitle}>{c.title}</div><div style={styles.cardText}>{c.text}</div><div style={styles.cardTag}>{c.tag}</div></div>
              </div>
            )
          ))}
        </div>
        {featured?.credits && <div data-credits style={styles.credits}>{featured.title}: {featured.credits}</div>}
      </div>
    </div>
  );
}
