import { useState, useEffect, useRef, type CSSProperties } from 'react';
import type { Scenario } from '../engine/types';
import { enterFullscreen } from '../fullscreen';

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

/** The menu's own paintings (client/public/menu/), with a painted-looking gradient until the art is in. */
const ART = {
  community: { file: '/menu/community.webp', fallback: 'radial-gradient(ellipse at 30% 30%, #3a5a6a 0%, #1c2a33 45%, #0b0f12 100%)' },
  build: { file: '/menu/build.webp', fallback: 'radial-gradient(ellipse at 60% 40%, #6a5230 0%, #2e2416 45%, #0d0a06 100%)' },
};

interface ScenarioMeta {
  id: string;
  title: string;
  description: string;
  difficulty?: string;
  estimated_minutes?: number;
  credits?: string;
  cover?: string;
  tagline?: string;
  menuAudio?: string;
  menuVolume?: number;
  loading: boolean;
  error?: string;
}

/** The line under the title: what this is, for the person deciding what to click. */
const MENU_SUBTITLE = 'Painted worlds, clever puzzles and the occasional untimely death. Play one, or build your own.';

/** Golden motes that rise through a door while it is hovered: left %, size px, seconds, delay, sideways drift px. */
const MOTES = Array.from({ length: 18 }, (_, i) => {
  const r = (k: number) => ((Math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1 + 1) % 1;
  return { x: 6 + r(1) * 88, s: 2.5 + r(2) * 4, d: 4.5 + r(3) * 4, delay: -r(4) * 8, dx: (r(5) - 0.5) * 60 };
});
function DoorLife() {
  return (
    <>
      <div data-door-sheen aria-hidden="true" />
      <div data-door-motes aria-hidden="true">
        {MOTES.map((m, i) => (
          <span key={i} style={{ ['--x' as string]: `${m.x}%`, ['--s' as string]: `${m.s}px`, ['--d' as string]: `${m.d}s`, ['--delay' as string]: `${m.delay}s`, ['--dx' as string]: `${m.dx}px` } as CSSProperties} />
        ))}
      </div>
    </>
  );
}

/** Kinds of game one scenario.json can be, each with what makes it possible (all in docs/SCENARIO_SCHEMA.md today). */
const GENRES = [
  { name: 'Point-and-click adventure', how: 'Rooms to explore, items to combine, characters to talk to.' },
  { name: 'Escape room', how: 'One room, a locked door, codes hidden in plain sight. A first one takes minutes.' },
  { name: 'Mystery', how: 'Clues you carry in your head, suspects with branching dialogue, several endings.' },
  { name: 'Horror and survival', how: 'Air or light running out, something hunting you from behind the walls.' },
  { name: 'Stealth', how: 'Guards on a patrol clock, places to hide, security cameras to plan by.' },
  { name: 'Puzzle box', how: 'Keypads, rhythm locks, machines that only open in the right order.' },
  { name: 'Interactive story', how: 'Choices that change what people remember, cutscenes, full voice acting.' },
  { name: "Kids' storybook", how: 'Gentle puzzles, friendly voices, no deaths at all. Your call.' },
];

/** The two ways to make one. */
const AGENT_PROMPT = `Read ${'https://github.com/charliecollins-r/adventure-engine/blob/main/.claude/skills/scenario-builder/SKILL.md'}
and build me a one-room escape adventure:
"Break out of a lighthouse before the storm floods it."`;
const HAND_TOOLS = [
  'A visual editor: drag hotspots, draw floors, preview sprites',
  'A validator that catches broken references and missing files',
  'A soft-lock search that proves the game can be finished',
  'A preview tool that draws every hotspot on your painting',
];

/** The Build page's headline numbers: everything in them is plain JSON. */
const BUILD_NUMBERS: { n: string; label: string; short?: string }[] = [
  { n: '39', label: 'effects' },
  { n: '23', label: 'conditions' },
  { n: '30', label: 'puzzle patterns', short: 'patterns' },
  { n: '0', label: 'lines of code' },
];

/** What you can make: the schema's capabilities, grouped the way a storyteller thinks about them. */
const BUILD_CAPS = [
  { title: 'Stories with choices', text: 'Branching dialogue whose options depend on what you did, acts that change the world, scores and several endings.', eg: 'A prisoner who remembers whether you kept your promise.' },
  { title: 'Cinematic moments', text: 'Intro cinematics, mid-game cutscenes, a playable prologue, camera moves, and lines the player can\'t click past.', eg: 'A tutorial that is the opening scene.' },
  { title: 'Voices and sound', text: 'Voiced lines with moving lips, radio and helmet-mic filters, music and ambience that fade from room to room, a sound for every death.', eg: 'A dispatcher crackling in over a helmet radio.' },
  { title: 'Puzzles', text: '30 documented patterns, items to combine, keypads and rhythm locks, knowledge you carry in your head, hints that grow more specific.', eg: 'A code you can only read once you have crossed a pit on a rope you made.' },
  { title: 'Danger', text: 'Patrols on a clock, hunters behind the walls, hiding places, breath that runs out, security cameras to plan by, checkpoints and undo.', eg: 'A drone sweep you learn by watching the monitors.' },
  { title: 'Rooms that feel alive', text: 'Click-to-walk with perspective, animated sprites with shadows, flickering light, rooms that react to what has happened.', eg: 'A corridor whose lights turn red when the alarm goes.' },
];

/** A taste of the format: one interaction, the whole idea. */
const JSON_EXAMPLE = `{
  "verb": "hand",
  "when": [{ "type": "has_item", "item": "rope" }],
  "then": [
    { "type": "message", "text": "It'll hold." },
    { "type": "set_flag", "flag": "rigged" },
    { "type": "show_object", "object": "bridge" }
  ]
}`;

/** The project on GitHub: the guides live there, for people and for AI agents. */
const REPO = 'https://github.com/charliecollins-r/adventure-engine';
const GH = (path: string) => `${REPO}/blob/main/${path}`;
const HUMAN_GUIDES = [
  { title: "Builder's guide", text: 'Make an adventure from scratch, step by step.', path: 'ADVENTURE_BUILDER.md', doc: 'builder' },
  { title: 'Scenario reference', text: 'Every field of scenario.json.', path: 'docs/SCENARIO_SCHEMA.md', doc: 'schema' },
  { title: 'Art guide', text: 'Painted rooms, pixel-art sprites, prompts that work.', path: 'docs/ART_GUIDE.md', doc: 'art' },
  { title: 'Placing hotspots', text: 'From painting pixels to clickable boxes.', path: 'docs/HOTSPOT_POSITIONING_GUIDE.md', doc: 'hotspots' },
];
const AI_GUIDES = [
  { title: 'Scenario-builder skill', text: 'Hand it to an AI agent with a theme ("a haunted lighthouse in 1890s Maine") and it writes the whole package: story, rooms, puzzles, JSON, art and audio prompts.', path: '.claude/skills/scenario-builder/SKILL.md' },
  { title: 'Scenario reference', text: 'The full schema an agent writes against.', path: 'docs/SCENARIO_SCHEMA.md' },
  { title: 'Validator and soft-lock search', text: 'The checks an agent runs before it calls a scenario done.', path: 'tools/validate-scenario.mjs' },
];

const SERIF = '"Georgia", "Times New Roman", serif';
const MONO = 'ui-monospace, Menlo, monospace';
const styles: Record<string, CSSProperties> = {
  screen: { position: 'fixed', inset: 0, background: '#050504', overflow: 'hidden', color: '#e8dcc0', fontFamily: SERIF, display: 'flex', flexDirection: 'column' },
  head: { padding: 'clamp(14px, 3.2vh, 34px) max(16px, 4vw) clamp(8px, 1.6vh, 16px)', display: 'grid', justifyItems: 'center', gap: 'clamp(6px, 1.2vh, 12px)', textAlign: 'center' },
  titleRow: { display: 'flex', alignItems: 'center', gap: 'clamp(10px, 2vw, 28px)', width: '100%', justifyContent: 'center' },
  titleRule: { flex: '0 1 clamp(40px, 14vw, 240px)', height: '1px', background: 'linear-gradient(90deg, rgba(217,181,74,0), rgba(217,181,74,0.75))' },
  titleGem: { color: '#f0d27a', fontSize: 'clamp(10px, 1vw, 14px)', textShadow: '0 0 10px rgba(240,210,122,0.8)' },
  title: {
    fontSize: 'clamp(21px, 5vw, 74px)', letterSpacing: '0.16em', marginRight: '-0.16em', textTransform: 'uppercase', lineHeight: 1, whiteSpace: 'nowrap',
    background: 'linear-gradient(100deg, #9c7a2a 0%, #d9b54a 22%, #f0d27a 38%, #fff4c8 48%, #f0d27a 58%, #d9b54a 76%, #9c7a2a 100%)', backgroundSize: '260% 100%',
    WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent',
    filter: 'drop-shadow(0 2px 18px rgba(0,0,0,0.85)) drop-shadow(0 0 22px rgba(217,181,74,0.22))', animation: 'kq-title-sweep 8s ease-in-out infinite',
  },
  tagline: { fontSize: 'clamp(14px, 1.25vw, 18px)', color: '#b3a582', fontStyle: 'italic', maxWidth: '95ch', textWrap: 'balance' } as CSSProperties,
  // the three ways in, side by side (stacked on narrow screens: see the media query)
  doors: { flex: 1, minHeight: 0, display: 'flex', gap: '14px', padding: '8px max(16px, 4vw) 12px' },
  door: {
    position: 'relative', flex: 1, minWidth: 0, borderRadius: '10px', overflow: 'hidden', border: '1px solid rgba(120,100,60,0.55)',
    cursor: 'pointer', padding: 0, textAlign: 'left', color: '#e8dcc0', fontFamily: SERIF, background: '#0b0a08', transition: 'flex 0.45s ease, border-color 0.3s ease',
  },
  doorArt: { position: 'absolute', inset: '-3%', backgroundSize: 'cover', backgroundPosition: 'center', transition: 'transform 1.2s ease, filter 0.6s ease', filter: 'brightness(0.78) saturate(0.95)' },
  doorShade: { position: 'absolute', inset: 0, background: 'linear-gradient(0deg, rgba(5,5,4,0.95) 0%, rgba(5,5,4,0.78) 32%, rgba(5,5,4,0.4) 52%, rgba(5,5,4,0) 72%)' },
  doorText: { position: 'absolute', left: 0, right: 0, bottom: 0, padding: 'clamp(16px, 2.6vw, 30px)', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '8px' },
  doorKicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', color: '#b8a472', textTransform: 'uppercase' },
  doorName: { fontSize: 'clamp(24px, 2.6vw, 38px)', letterSpacing: '3px', textTransform: 'uppercase', color: '#f0d27a', textShadow: '0 2px 16px rgba(0,0,0,0.8)' },
  doorLine: { fontSize: 'clamp(14px, 1.15vw, 17px)', color: '#d8ccae', lineHeight: 1.45, maxWidth: '38ch', textShadow: '0 1px 3px #000' },
  doorGo: { justifySelf: 'start', marginTop: '6px', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', color: '#120e06', background: '#d9b54a', padding: '7px 14px', borderRadius: '3px', textTransform: 'uppercase' },
  credits: { fontFamily: MONO, fontSize: '11px', color: '#7a6a4a', textAlign: 'right', padding: '0 max(16px, 4vw) 12px' },
  // a door opened: its painting fills the screen, with the page over it
  page: { position: 'absolute', inset: 0, zIndex: 5, overflowY: 'auto', background: '#050504' },
  pageArt: { position: 'fixed', inset: 0, backgroundSize: 'cover', backgroundPosition: 'center', filter: 'brightness(0.45) saturate(0.9)' },
  pageShade: { position: 'fixed', inset: 0, background: 'linear-gradient(90deg, rgba(5,5,4,0.92) 0%, rgba(5,5,4,0.7) 45%, rgba(5,5,4,0.35) 100%)' },
  pageBody: { position: 'relative', maxWidth: '980px', padding: 'clamp(20px, 5vh, 56px) max(16px, 5vw)', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '22px' },
  back: { justifySelf: 'start', background: 'rgba(10,9,7,0.6)', border: '1px solid rgba(217,181,74,0.5)', color: '#f0d27a', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', padding: '7px 14px', borderRadius: '3px', cursor: 'pointer', textTransform: 'uppercase' },
  pageTitle: { fontSize: 'clamp(30px, 4vw, 56px)', letterSpacing: '4px', color: '#d9b54a', textTransform: 'uppercase', lineHeight: 1.05 },
  pageLead: { fontSize: 'clamp(16px, 1.4vw, 19px)', color: '#e2d6b8', lineHeight: 1.55, maxWidth: '56ch' },
  formula: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', fontFamily: MONO, fontSize: '13px', color: '#cfc3a6' },
  chip: { border: '1px solid rgba(217,181,74,0.5)', borderRadius: '3px', padding: '4px 9px', background: 'rgba(10,9,7,0.6)', color: '#f0d27a' },
  plus: { color: '#8a7a5a' },
  routeTitle: { fontSize: 'clamp(20px, 1.8vw, 26px)', color: '#f0d27a', letterSpacing: '1px' },
  numbers: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(140px, 40%), 1fr))', gap: '14px' },
  number: { background: 'linear-gradient(180deg, rgba(40,32,14,0.85), rgba(10,9,7,0.85))', border: '1px solid rgba(217,181,74,0.6)', borderRadius: '10px', padding: '16px 18px', boxShadow: '0 0 24px rgba(217,181,74,0.12), inset 0 1px 0 rgba(255,230,160,0.08)' },
  numberN: { fontSize: 'clamp(38px, 4.2vw, 60px)', color: '#f0d27a', lineHeight: 1, textShadow: '0 0 18px rgba(240,210,122,0.35)' },
  infinite: { fontSize: 'clamp(19px, 1.7vw, 26px)', fontStyle: 'italic', color: '#fff0c0', textShadow: '0 0 18px rgba(240,210,122,0.55), 0 1px 3px #000' },
  genreChips: { display: 'flex', flexWrap: 'wrap', gap: '5px' },
  genreChip: { fontFamily: MONO, fontSize: '10.5px', letterSpacing: '0.5px', color: '#f0e2b8', background: 'rgba(10,9,7,0.62)', border: '1px solid rgba(217,181,74,0.42)', borderRadius: '999px', padding: '3px 9px', whiteSpace: 'nowrap' },
  genres: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(210px, 100%), 1fr))', gap: '10px' },
  genre: { background: 'rgba(10,9,7,0.78)', border: '1px solid rgba(217,181,74,0.35)', borderRadius: '8px', padding: '12px 14px', display: 'grid', gap: '4px', alignContent: 'start' },
  doorNumbers: { display: 'flex', flexWrap: 'wrap', gap: '6px 13px', margin: '2px 0' },
  doorNumber: { display: 'grid', gap: '2px' },
  doorNumberN: { fontSize: 'clamp(22px, 2vw, 30px)', color: '#f0d27a', lineHeight: 1, textShadow: '0 0 12px rgba(240,210,122,0.4), 0 1px 3px #000' },
  doorNumberL: { fontFamily: MONO, fontSize: '9.5px', letterSpacing: '1.5px', whiteSpace: 'nowrap', color: '#c9b582', textTransform: 'uppercase', textShadow: '0 1px 2px #000' },
  numberL: { fontFamily: MONO, fontSize: '11px', letterSpacing: '2px', color: '#b8a472', textTransform: 'uppercase', marginTop: '6px' },
  caps: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(260px, 100%), 1fr))', gap: '14px' },
  cap: { background: 'rgba(10,9,7,0.8)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '8px', padding: '14px 16px', display: 'grid', gap: '6px', alignContent: 'start' },
  capEg: { fontSize: '13px', color: '#c9a95a', fontStyle: 'italic', lineHeight: 1.45 },
  code: { margin: 0, padding: '12px 14px', background: 'rgba(0,0,0,0.55)', border: '1px solid rgba(120,100,60,0.4)', borderRadius: '6px', color: '#e8dcc0', fontFamily: MONO, fontSize: '12px', lineHeight: 1.5, overflowX: 'auto', whiteSpace: 'pre' },
  get: { fontSize: 'clamp(12px, 0.95vw, 14px)', color: '#d8ccae', textShadow: '0 1px 3px #000', lineHeight: 1.35 },
  bigFormula: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '10px', fontFamily: MONO, fontSize: 'clamp(15px, 1.6vw, 20px)', color: '#cfc3a6' },
  bigChip: { border: '1px solid #d9b54a', borderRadius: '4px', padding: '7px 13px', background: 'rgba(10,9,7,0.7)', color: '#f0d27a' },
  twoCol: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(300px, 100%), 1fr))', gap: '16px' },
  panelHead: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', color: '#b8a472', textTransform: 'uppercase' },
  guide: { display: 'grid', gap: '2px' },
  panel: { background: 'rgba(10,9,7,0.82)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '8px', padding: '20px 22px', display: 'grid', gap: '14px', backdropFilter: 'blur(4px)' },
  step: { display: 'grid', gridTemplateColumns: '28px 1fr', gap: '10px', alignItems: 'start' },
  stepN: { width: '26px', height: '26px', borderRadius: '50%', border: '1px solid #d9b54a', color: '#d9b54a', display: 'grid', placeItems: 'center', fontFamily: MONO, fontSize: '13px' },
  stepTitle: { color: '#e8dcc0', fontSize: '16px' },
  stepText: { color: '#9a8c6c', fontSize: '14px', lineHeight: 1.5, marginTop: '2px' },
  links: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '6px 16px' },
  docLink: { color: '#d9b54a', textDecoration: 'none', fontSize: '15px', padding: '4px 0', background: 'none', border: 'none', textAlign: 'left', cursor: 'pointer', fontFamily: SERIF },
  cards: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(230px, 1fr))', gap: '16px' },
  card: { borderRadius: '8px', border: '1px solid rgba(120,100,60,0.5)', background: 'rgba(10,9,7,0.82)', overflow: 'hidden', display: 'flex', flexDirection: 'column', textAlign: 'left', color: '#e8dcc0', fontFamily: SERIF, padding: 0, cursor: 'pointer' },
  cardSoon: { border: '1px dashed rgba(120,100,60,0.6)', background: 'rgba(10,9,7,0.55)', cursor: 'default' },
  thumb: { height: '130px', backgroundSize: 'cover', backgroundPosition: 'center' },
  thumbSoon: { height: '130px', display: 'grid', placeItems: 'center', color: '#5a4d32', fontSize: '42px', background: 'repeating-linear-gradient(135deg, rgba(60,50,30,0.25) 0 10px, rgba(0,0,0,0) 10px 20px)' },
  cardBody: { padding: '12px 14px 14px', display: 'grid', gap: '6px' },
  cardTitle: { fontSize: '17px', color: '#f0d27a' },
  cardText: { fontSize: '13px', color: '#9a8c6c', lineHeight: 1.5 },
  cardTag: { fontFamily: MONO, fontSize: '10px', letterSpacing: '2px', color: '#8a7a5a', textTransform: 'uppercase' },
};

export function ScenarioLoader({ onLoad, autoLaunch }: ScenarioLoaderProps) {
  const [metas, setMetas] = useState<ScenarioMeta[]>([]);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  // which door is open: null = the three ways in; 'community' / 'build' = that page
  const [section, setSection] = useState<null | 'community' | 'build'>(null);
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
                        tagline: data.metadata?.tagline,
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
  const start = (id: string) => { enterFullscreen(); handleCardClick(id); };
  const openGuide = (id: string) => window.open(`/?docs=${id}`, '_blank', 'noopener');
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && section) { setSection(null); return; }
      if (e.key === 'Enter' && !section && featured && !featured.loading && !loadingId && (e.target as HTMLElement)?.tagName !== 'BUTTON') start(featured.id);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });
  const short = (t: string, n: number) => (t.length > n ? t.slice(0, n).replace(/\s+\S*$/, '') + '…' : t);
  const ready = featured && !featured.loading && !featured.error;

  const bg = (art: { file: string; fallback: string }) => `url(${art.file}), ${art.fallback}`;
  const demoArt = featured?.cover ? `url(/scenarios/${featured.id}/${featured.cover})` : ART.community.fallback;
  return (
    <div style={styles.screen} data-title-screen>
      <style>{'@keyframes kq-title-sweep { 0%, 100% { background-position: 100% 0; } 50% { background-position: 0% 0; } } @keyframes kq-door-breathe { 0%, 100% { transform: scale(1.02); } 50% { transform: scale(1.06); } } @keyframes kq-door-hover { 0%, 100% { transform: scale(1.03) translate(0, 0); } 50% { transform: scale(1.075) translate(-0.5%, -0.7%); } } @keyframes kq-sheen { 0% { transform: translateX(-130%) skewX(-18deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(230%) skewX(-18deg); opacity: 0; } } @keyframes kq-mote { 0% { transform: translate(0, 0) scale(0.5); opacity: 0; } 12% { opacity: 1; } 70% { opacity: 0.85; } 100% { transform: translate(var(--dx), -78vh) scale(1.1); opacity: 0; } } @keyframes kq-mote-twinkle { 0%, 100% { filter: brightness(1); } 50% { filter: brightness(1.8); } } @keyframes kq-go-glow { 0%, 100% { box-shadow: 0 0 0 rgba(240,210,122,0); } 50% { box-shadow: 0 0 18px rgba(240,210,122,0.55); } } [data-door] { transition: flex 0.45s ease, border-color 0.3s ease, box-shadow 0.5s ease, transform 0.45s ease !important; } [data-door]:hover, [data-door]:focus-visible { flex: 1.35 !important; border-color: #f0d27a !important; outline: none; box-shadow: 0 0 0 1px rgba(240,210,122,0.5), 0 10px 50px rgba(0,0,0,0.6), 0 0 46px rgba(217,181,74,0.22), inset 0 0 80px rgba(240,210,122,0.07); transform: translateY(-3px); } [data-door]:hover [data-door-art], [data-door]:focus-visible [data-door-art] { filter: brightness(1.04) saturate(1.08) !important; animation: kq-door-hover 7s ease-in-out infinite !important; } [data-door="demo"] [data-door-art] { animation: kq-door-breathe 12s ease-in-out infinite; } [data-door="build"] { flex: 1.3 !important; border-color: rgba(217,181,74,0.85) !important; box-shadow: 0 0 0 1px rgba(240,210,122,0.25), 0 0 40px rgba(217,181,74,0.18); } [data-door="build"]:hover, [data-door="build"]:focus-visible { flex: 1.5 !important; } [data-door="build"] [data-door-motes] { opacity: 0.55; } [data-door="build"] [data-door-motes] span { animation-play-state: running; } [data-door="build"] [data-door-art] { animation: kq-door-breathe 14s ease-in-out infinite; } [data-door] [data-door-art] { transform: scale(1.02); } [data-door-sheen] { position: absolute; top: 0; bottom: 0; left: 0; width: 45%; pointer-events: none; opacity: 0; background: linear-gradient(90deg, rgba(255,240,190,0) 0%, rgba(255,240,190,0.16) 50%, rgba(255,240,190,0) 100%); mix-blend-mode: screen; } [data-door]:hover [data-door-sheen], [data-door]:focus-visible [data-door-sheen] { animation: kq-sheen 1.5s ease-out 0.05s 1 both; } [data-door-motes] { position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.8s ease; overflow: hidden; } [data-door]:hover [data-door-motes], [data-door]:focus-visible [data-door-motes] { opacity: 1; } [data-door-motes] span { position: absolute; bottom: -8px; left: var(--x); width: var(--s); height: var(--s); border-radius: 50%; background: radial-gradient(circle, #fffbe6 0%, #f0d27a 45%, rgba(240,210,122,0) 72%); box-shadow: 0 0 8px rgba(240,210,122,0.9); mix-blend-mode: screen; animation: kq-mote var(--d) linear var(--delay) infinite, kq-mote-twinkle 1.7s ease-in-out infinite; animation-play-state: paused; } [data-door]:hover [data-door-motes] span, [data-door]:focus-visible [data-door-motes] span { animation-play-state: running; } [data-door] [data-door-name] { transition: text-shadow 0.5s ease, letter-spacing 0.6s ease; } [data-door]:hover [data-door-name], [data-door]:focus-visible [data-door-name] { text-shadow: 0 2px 16px rgba(0,0,0,0.8), 0 0 24px rgba(240,210,122,0.45); letter-spacing: 4px !important; } [data-door]:hover [data-door-go], [data-door]:focus-visible [data-door-go] { animation: kq-go-glow 2.2s ease-in-out infinite; background: #f0d27a !important; } [data-doc-link]:hover, [data-doc-link]:focus-visible { color: #f0d27a !important; text-decoration: underline !important; outline: none; } [data-card]:hover { border-color: #f0d27a !important; } @media (max-width: 900px) { [data-doors] { flex-direction: column !important; overflow-y: auto; } [data-door] { min-height: 260px; flex: none !important; } [data-door="build"] { min-height: 430px; } [data-door]:hover { transform: none; } } @media (max-width: 600px) { [data-title-rule] { display: none; } } @media (prefers-reduced-motion: reduce) { [data-door-art], [data-title-name], [data-door-sheen], [data-door-motes] span, [data-door-go] { animation: none !important; transition: none !important; } [data-door]:hover { transform: none; } }'}</style>
      <input ref={fileRef} type="file" accept=".json" style={{ display: 'none' }} onChange={handleFileUpload} />

      <div style={styles.head}>
        <div style={styles.titleRow}>
          <span data-title-rule style={styles.titleRule} /><span data-title-rule style={styles.titleGem}>✦</span>
          <h1 data-title-name style={{ ...styles.title, margin: 0, fontWeight: 'normal' }}>Adventure Engine</h1>
          <span data-title-rule style={styles.titleGem}>✦</span><span data-title-rule style={{ ...styles.titleRule, transform: 'scaleX(-1)' }} />
        </div>
        <div data-menu-question style={styles.tagline}>{MENU_SUBTITLE}</div>
      </div>

      {/* Three ways in. Each opens onto as much as it needs. */}
      <div data-doors style={styles.doors}>
        <button data-door="demo" data-play autoFocus style={styles.door} disabled={!ready || !!loadingId} onClick={() => featured && start(featured.id)}>
          <div data-door-art style={{ ...styles.doorArt, backgroundImage: demoArt }} />
          <div style={styles.doorShade} />
          <DoorLife />
          <div style={styles.doorText}>
            <div style={styles.doorKicker}>I'm here to play · showcase</div>
            <div data-door-name style={styles.doorName}>{featured ? `Play ${featured.title}` : 'Play'}</div>
            <div style={styles.doorLine}>{featured ? short(featured.tagline || featured.description || '', 110) : 'Loading…'}</div>
            <span data-door-go style={styles.doorGo}>{loadingId === featured?.id ? 'Loading…' : 'Play'}</span>
          </div>
        </button>
        <button data-door="build" style={styles.door} onClick={() => setSection('build')}>
          <div data-door-art style={{ ...styles.doorArt, backgroundImage: bg(ART.build) }} />
          <div style={styles.doorShade} />
          <DoorLife />
          <div style={styles.doorText}>
            <div style={styles.doorKicker}>I'm here to make one</div>
            <div data-door-name style={styles.doorName}>Build your own</div>
            <div data-infinite style={styles.infinite}>Infinite possibilities.</div>
            <div data-door-genres style={styles.genreChips}>
              {GENRES.map((g) => <span key={g.name} style={styles.genreChip}>{g.name}</span>)}
            </div>
            <div style={{ ...styles.formula, fontSize: '12px' }}><span style={styles.chip}>JSON</span><span style={styles.plus}>+</span><span style={styles.chip}>images</span><span style={styles.plus}>+</span><span style={styles.chip}>audio</span><span style={{ color: '#e8dcc0' }}>That's it.</span></div>
            <div data-door-numbers style={styles.doorNumbers}>
              {BUILD_NUMBERS.map((x) => (
                <div key={x.label} style={styles.doorNumber}><div style={styles.doorNumberN}>{x.n}</div><div style={styles.doorNumberL}>{x.short ?? x.label}</div></div>
              ))}
            </div>
            <div style={styles.doorLine}>Generate one in minutes with your own AI agent, or build it by hand with real tools.</div>
            <span data-door-go style={styles.doorGo}>Start building</span>
          </div>
        </button>
        <button data-door="community" style={styles.door} onClick={() => setSection('community')}>
          <div data-door-art style={{ ...styles.doorArt, backgroundImage: bg(ART.community) }} />
          <div style={styles.doorShade} />
          <DoorLife />
          <div style={styles.doorText}>
            <div style={styles.doorKicker}>I'm here to play more</div>
            <div data-door-name style={styles.doorName}>Community adventures</div>
            <div style={styles.doorLine}>New adventures made by other players: haunted manors, lost temples, strange ships. Steam Workshop coming soon.</div>
            <span data-door-go style={styles.doorGo}>Browse</span>
          </div>
        </button>
      </div>
      {featured?.credits && <div data-credits style={styles.credits}>{featured.title}: {featured.credits}</div>}

      {section === 'community' && (
        <div data-menu-page="community" style={styles.page}>
          <div style={{ ...styles.pageArt, backgroundImage: bg(ART.community) }} /><div style={styles.pageShade} />
          <div style={styles.pageBody}>
            <button data-menu-back style={styles.back} onClick={() => setSection(null)}>‹ Back</button>
            <div style={styles.pageTitle}>Community adventures</div>
            <div style={styles.pageLead}>Adventures built by other people with Adventure Engine. Subscribing on the Steam Workshop is coming; for now, play what is here or load an adventure file someone sent you.</div>
            <div style={styles.cards}>
              {metas.slice(1).map((m) => (
                <button key={m.id} data-card style={styles.card} disabled={m.loading || !!m.error || !!loadingId} onClick={() => start(m.id)}>
                  <div style={{ ...styles.thumb, backgroundImage: m.cover ? `url(/scenarios/${m.id}/${m.cover})` : undefined }} />
                  <div style={styles.cardBody}><div style={styles.cardTitle}>{m.title}</div>{(m.tagline || m.description) && <div style={styles.cardText}>{short(m.tagline || m.description, 90)}</div>}</div>
                </button>
              ))}
              <div data-card aria-disabled="true" style={{ ...styles.card, ...styles.cardSoon }}>
                <div style={styles.thumbSoon}>…</div>
                <div style={styles.cardBody}><div style={styles.cardTitle}>Steam Workshop</div><div style={styles.cardText}>Browse, subscribe and play adventures from everyone.</div><div style={styles.cardTag}>Coming soon</div></div>
              </div>
              <button data-card style={{ ...styles.card, ...styles.cardSoon, cursor: 'pointer' }} onClick={() => fileRef.current?.click()}>
                <div style={styles.thumbSoon}>+</div>
                <div style={styles.cardBody}><div style={styles.cardTitle}>Load an adventure file</div><div style={styles.cardText}>Play a scenario.json someone shared with you.</div><div style={styles.cardTag}>Open file →</div></div>
              </button>
            </div>
          </div>
        </div>
      )}

      {section === 'build' && (
        <div data-menu-page="build" style={styles.page}>
          <div style={{ ...styles.pageArt, backgroundImage: bg(ART.build) }} /><div style={styles.pageShade} />
          <div style={styles.pageBody}>
            <button data-menu-back style={styles.back} onClick={() => setSection(null)}>‹ Back</button>
            <div style={styles.pageTitle}>Build your own adventure</div>
            <div data-build-formula style={styles.bigFormula} aria-label="scenario.json plus images plus audio equals a whole adventure. That's it.">
              <span style={styles.bigChip}>scenario.json</span><span style={styles.plus}>+</span>
              <span style={styles.bigChip}>images</span><span style={styles.plus}>+</span>
              <span style={styles.bigChip}>audio</span><span style={styles.plus}>=</span>
              <span style={{ color: '#f0d27a' }}>a whole adventure.</span>
            </div>
            <div data-build-numbers style={styles.numbers}>
              {BUILD_NUMBERS.map((x) => (
                <div key={x.label} style={styles.number}><div style={styles.numberN}>{x.n}</div><div style={styles.numberL}>{x.label}</div></div>
              ))}
            </div>
            <div style={styles.pageLead}><b style={{ color: '#f0d27a' }}>That's it.</b> No code and no engine changes: one JSON file describes the rooms, objects, puzzles, dialogue and deaths; the paintings and sounds sit in the same folder. Write it yourself, or hand the job to an AI agent.</div>
            <div style={styles.infinite}>Infinite possibilities.</div>
            <div data-build-genres style={styles.genres}>
              {GENRES.map((g) => (
                <div key={g.name} style={styles.genre}><div style={styles.stepTitle}>{g.name}</div><div style={styles.stepText}>{g.how}</div></div>
              ))}
            </div>
            <div data-build-routes style={styles.twoCol}>
              <div data-route="agent" style={{ ...styles.panel, borderColor: '#d9b54a' }}>
                <div style={styles.panelHead}>Generate it with your AI agent</div>
                <div style={styles.routeTitle}>An adventure in minutes</div>
                <div style={styles.stepText}>Hand any coding agent our agent guide and a one-line idea. It designs the puzzles, writes the JSON and the art prompts, then checks its own work with the validator and the soft-lock search. In our test, an agent that had never seen the engine built a one-room escape, provably winnable, in under two minutes.</div>
                <pre data-agent-prompt style={{ ...styles.code, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{AGENT_PROMPT}</pre>
                <a data-doc-link style={styles.docLink} href={GH('.claude/skills/scenario-builder/SKILL.md')} target="_blank" rel="noopener">The agent guide →</a>
              </div>
              <div data-route="hand" style={styles.panel}>
                <div style={styles.panelHead}>Build it by hand</div>
                <div style={styles.routeTitle}>Every detail, your way</div>
                <div style={styles.stepText}>Write the JSON yourself with tools that catch mistakes as you go:</div>
                {HAND_TOOLS.map((t) => <div key={t} style={styles.get}><span style={{ color: '#d9b54a' }}>✦</span> {t}</div>)}
                <a data-doc-link style={styles.docLink} href={GH('ADVENTURE_BUILDER.md')} target="_blank" rel="noopener">The builder's guide →</a>
              </div>
            </div>
            <div style={styles.panelHead}>What you can make</div>
            <div data-build-caps style={styles.caps}>
              {BUILD_CAPS.map((c) => (
                <div key={c.title} style={styles.cap}>
                  <div style={styles.stepTitle}>{c.title}</div>
                  <div style={styles.stepText}>{c.text}</div>
                  <div style={styles.capEg}>e.g. {c.eg}</div>
                </div>
              ))}
            </div>
            <div style={{ ...styles.twoCol, gridTemplateColumns: 'repeat(auto-fit, minmax(460px, 1fr))' }}>
              <div style={{ ...styles.panel, gap: '8px' }}>
                <div style={styles.panelHead}>The whole idea, in one interaction</div>
                <pre data-build-example style={styles.code}>{JSON_EXAMPLE}</pre>
                <div style={styles.stepText}>Use the rope on something, if you have it: say a line, remember it happened, show the bridge. Every puzzle, door and death in an adventure is built this way.</div>
              </div>
              <div style={{ ...styles.panel, gap: '10px', alignContent: 'start' }}>
                <div style={styles.panelHead}>How it comes together</div>
            <div data-build style={{ display: 'grid', gap: '14px' }}>
              {BUILD_STEPS.map((st) => (
                <div key={st.n} style={styles.step}>
                  <div style={styles.stepN}>{st.n}</div>
                  <div><div style={styles.stepTitle}>{st.title}</div><div style={styles.stepText}>{st.text}</div></div>
                </div>
              ))}
            </div>
              </div>
            </div>
            <div style={styles.twoCol}>
              <div data-guides="human" style={styles.panel}>
                <div style={styles.panelHead}>Guides for people</div>
                {HUMAN_GUIDES.map((g) => (
                  <div key={g.title} style={styles.guide}>
                    <a data-doc-link style={styles.docLink} href={GH(g.path)} target="_blank" rel="noopener">{g.title} →</a>
                    <div style={styles.stepText}>{g.text} <button data-doc-link style={{ ...styles.docLink, fontSize: '13px', padding: 0 }} onClick={() => openGuide(g.doc)}>Read it here</button></div>
                  </div>
                ))}
              </div>
              <div data-guides="ai" style={styles.panel}>
                <div style={styles.panelHead}>Guides for AI agents</div>
                {AI_GUIDES.map((g) => (
                  <div key={g.title} style={styles.guide}>
                    <a data-doc-link style={styles.docLink} href={GH(g.path)} target="_blank" rel="noopener">{g.title} →</a>
                    <div style={styles.stepText}>{g.text}</div>
                  </div>
                ))}
              </div>
            </div>
            <div style={{ ...styles.panel, gap: '8px' }}>
              <div style={styles.panelHead}>Tools</div>
              <div style={styles.links}>
                <a data-doc-link style={styles.docLink} href={REPO} target="_blank" rel="noopener">Adventure Engine on GitHub →</a>
                <a data-doc-link style={styles.docLink} href="/editor.html" target="_blank" rel="noopener">Visual editor →</a>
                <button data-doc-link style={styles.docLink} onClick={() => fileRef.current?.click()}>Test your scenario.json…</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
