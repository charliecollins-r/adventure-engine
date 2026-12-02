import { BuildMatrix } from './BuildMatrix';
import { FitBox } from './FitBox';
import { useState, useEffect, useRef, type CSSProperties } from 'react';
import type { Scenario } from '../engine/types';
import { enterFullscreen } from '../fullscreen';
import { openAdventureFile } from '../packageLoader';
import { unloadPackage } from '../engine/assetResolver';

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
  madeNote?: string;
  madeBy?: string;
  madeStats?: { n: string; label: string }[];
  madeStatsTitle?: string;
  madePrompt?: string;
  showcase?: boolean;
  size?: string;
  rating?: number;
  playTime?: string;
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

/** The Build page's tabs: one screen each, never scrolled. */
const BUILD_TABS = [
  { id: 'ways', label: 'Two ways to build', color: '#b48cff', glyph: '❦' },
  { id: 'make', label: 'What you can make', color: '#4fd1c5', glyph: '✦' },
  { id: 'guides', label: 'Guides and tools', color: '#7fd67f', glyph: '❀' },
];

/** The Build page's accents: the same five colours as the capability map (BuildMatrix), one per panel, so the page
 *  reads as one family instead of all gold. Each panel gets a coloured top edge, a faint wash of its colour fading
 *  into the dark, and a coloured heading. */
const ACCENT = { violet: '#b48cff', teal: '#4fd1c5', red: '#ff6b6b', green: '#7fd67f', gold: '#f0c95a' };
function accentPanel(c: string): CSSProperties {
  return {
    borderColor: `${c}55`, borderTop: `2px solid ${c}`,
    background: `linear-gradient(180deg, ${c}1f 0%, rgba(10,9,7,0.86) 120px, rgba(10,9,7,0.86) 100%)`,
    boxShadow: `0 10px 30px rgba(0,0,0,0.45), 0 0 24px ${c}14`,
  };
}
function accentHead(c: string): CSSProperties { return { color: c }; }
const NUMBER_COLORS = [ACCENT.gold, ACCENT.violet, ACCENT.teal, ACCENT.green];

/** The two ways to make one. */
const AGENT_PROMPT = `You are going to help me build a point-and-click adventure for Adventure Engine, step by step. Hold my hand: I may not be technical.

SETUP
1. Clone https://github.com/charliecollins-r/adventure-engine (branch main). In .claude/skills/scenario-builder/SKILL.md, read these first, closely: the Ground Rules, the Fast path and The Showcase Recipe (how Tilly and the Attic Door got from one prompt to a finished showcase). Keep the rest of the guide as your reference while you work. The Ground Rules are not optional. If you can start sub-agents, follow "Work in Parallel: Sub-agents Make It Fast": split the script, art, sound, engine work, docs and the review panel across agents (one owner per file) and keep checking for work that has become unblocked. Use .claude/skills/scenario-builder/examples/snowbound-observatory/ as your reference package, and scenarios/tilly-and-the-attic-door/ as the example of the finished quality to aim for.
2. Start the engine so I can play as we go: cd client && npm install && npm run dev, then tell me the exact link to open (http://localhost:5173/?play=<my-scenario-id>).

INTERVIEW ME FIRST (one short question at a time, offer 2-4 suggestions for each, and accept "you pick")
- The idea: a theme, a place and a goal in one line ("Escape a flooding submarine", "Find Grandma's lost cat in a haunted toy shop").
- Who plays it: kids, everyone, or grown-ups (scary, deaths allowed?).
- Size: one room (about 10 minutes), a few rooms, or bigger. Recommend one room for a first adventure.
- Difficulty and tone: cosy, funny, tense, spooky.
- The hero: who they are and how they talk (lines are first person, short and a little wry).
- Art: can I make images in Gemini (free) or another image tool? If not, we build with labelled placeholder boxes first: the game is fully playable without art.
- Voices and sound: do I have ElevenLabs? (a) connected to you as a connector/MCP: you generate the lines yourself, one take each, after showing me the credit estimate and a short voice test; (b) an API key: put it in an environment variable, never in chat or in a file you commit; (c) neither: you give me a numbered script of lines and I record or generate them myself; (d) no voices: text only. Room sound can be synthesised by a script, no account needed.
Then write back a one-paragraph plan (story, rooms, the puzzle chain, how it ends) and wait for my OK.

BUILD
3. Create scenarios/<id>/ with scenario.json and design.md, add the id to scenarios/manifest.json. Write the puzzle chain as a list first; every item and clue must be reachable, nothing consumed that is still needed.
4. Make it playable with placeholders, then run, and fix until both are clean:
   node tools/validate-scenario.mjs scenarios/<id>/scenario.json
   node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win
   Tell me in plain words what the checks proved. Then ask me to play it and tell you what felt off.

ART (if I have an image tool)
5. First show me the whole art list (the guide's "The Art List" section): room paintings, close-ups, every object that visibly changes (things I take from a painted spot, doors and lids that open), the hero and anything alive (idle, walk and talking sheets, and a pose for every physical interaction: sitting, riding, tugging), and item icons. Make a true-size reference picture for every pose (The Showcase Recipe). Then give me the image prompts one at a time, numbered, each in a copy-ready block, using the guide's prompt template (16:9 backgrounds; sprites and item icons on a flat pure-blue #0000FF background). Say exactly what to do: "Paste this into Gemini, download the picture, and drop it in this chat" (or save it as scenarios/<id>/backgrounds/<name>.webp if you can't receive images). After each one arrives: install it, refit every hotspot to the painting with node tools/preview-hotspots.mjs, key and trim sprites as the guide says, and show me a screenshot. For a painting edit, make the magenta mask yourself and send it to me as a file with its prompt.
6. Never ship a still, silent room (Ground Rule 13): add room sound, music, footsteps, a light that breathes and at least two things that move. Ask me for sprite art for anything alive (a pet, the hero). Credit every sound you didn't make. Open with the hero speaking in the room itself, not a text box, and land the ending (Ground Rule 15).

VOICES AND SOUND
7. Mark which lines matter most (the clues, the solutions, the ending). Follow the option I chose: generate with my connector (test 1-2 lines first, show the cost, one take per line), or hand me a numbered script with file names (audio/voice/<object>_<n>.mp3) and tell me where to drop the files. Master and wire every clip, then let me listen in the game.

FINISH
8. Re-run both checks, play the whole adventure yourself in the browser from the start to the win, give me a short walkthrough, and tell me what to try next. Keep going until I say it's done.`;
const HAND_TOOLS = [
  'A visual editor: drag hotspots, draw floors, preview sprites',
  'A validator that catches broken references and missing files',
  'A soft-lock search that proves the game can be finished',
  'A preview tool that draws every hotspot on your painting',
];

/** The Build page's headline numbers: everything in them is plain JSON. */
// Only what works today: 40 effects and 23 conditions are specified, but trigger_event (a no-op) and
// killer_is (always false) are not implemented yet (BuildMatrix draws those two dashed).
// Counted as SCENARIO_SCHEMA's table rows (equip/unequip_item and meter_below/above are one row each).
const BUILD_NUMBERS: { n: string; label: string; short?: string }[] = [
  { n: '39', label: 'working effects', short: 'effects' },
  { n: '22', label: 'working conditions', short: 'conditions' },
  { n: '30', label: 'puzzle patterns', short: 'patterns' },
  { n: '0', label: 'lines of code' },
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
  doorPick: { display: 'flex', alignItems: 'baseline', gap: '10px', fontSize: 'clamp(14px, 1.15vw, 17px)', textShadow: '0 1px 3px #000', lineHeight: 1.35 },
  doorPickBadge: { flexShrink: 0, fontFamily: MONO, fontSize: '10px', letterSpacing: '1.5px', textTransform: 'uppercase', color: '#f0d27a', border: '1px solid rgba(240,210,122,0.6)', background: 'rgba(240,210,122,0.12)', borderRadius: '999px', padding: '2px 9px', minWidth: '92px', textAlign: 'center', boxSizing: 'border-box' },
  doorPickTitle: { color: '#f0e2bc' },
  doorPickBy: { color: '#b3a582', fontStyle: 'italic' },
  blockHead: { display: 'flex', alignItems: 'center', gap: '14px', fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', textTransform: 'uppercase', color: '#b8a472', marginTop: '4px' },
  blockRule: { flex: 1, height: '1px', background: 'linear-gradient(90deg, rgba(217,181,74,0.45), rgba(217,181,74,0))' },
  communityRow: { display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) minmax(220px, 300px)', gap: '18px', alignItems: 'start' },
  communityCards: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(560px, 100%), 1fr))', gap: '18px' },
  doorArt: { position: 'absolute', inset: '-3%', backgroundSize: 'cover', backgroundPosition: 'center', transition: 'transform 1.2s ease, filter 0.6s ease', filter: 'brightness(0.78) saturate(0.95)' },
  doorShade: { position: 'absolute', inset: 0, background: 'linear-gradient(0deg, rgba(5,5,4,0.95) 0%, rgba(5,5,4,0.78) 32%, rgba(5,5,4,0.4) 52%, rgba(5,5,4,0) 72%)' },
  doorText: { position: 'absolute', left: 0, right: 0, bottom: 0, padding: 'clamp(16px, 2.6vw, 30px)', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '8px' },
  doorKicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', color: '#b8a472', textTransform: 'uppercase' },
  doorName: { fontSize: 'clamp(24px, 2.6vw, 38px)', letterSpacing: '3px', textTransform: 'uppercase', color: '#f0d27a', textShadow: '0 2px 16px rgba(0,0,0,0.8)' },
  doorLine: { fontSize: 'clamp(14px, 1.15vw, 17px)', color: '#d8ccae', lineHeight: 1.45, maxWidth: '38ch', textShadow: '0 1px 3px #000' },
  doorGo: { justifySelf: 'start', marginTop: '6px', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', color: '#120e06', background: '#d9b54a', padding: '7px 14px', borderRadius: '3px', textTransform: 'uppercase' },
  credits: { fontFamily: MONO, fontSize: '11px', color: '#7a6a4a', textAlign: 'right', padding: '0 max(16px, 4vw) 12px' },
  // a door opened: its painting fills the screen, with the page over it
  page: { position: 'absolute', inset: 0, zIndex: 5, overflow: 'hidden', background: '#050504' },
  // a page is one screen: a header, maybe tabs, and content that FitBox scales to fit (never a scrollbar)
  frame: { position: 'relative', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: 'clamp(10px, 1.8vh, 18px)', padding: 'clamp(14px, 3vh, 32px) max(16px, 3.5vw)' },
  frameHead: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '12px 22px' },
  frameTitle: { fontSize: 'clamp(22px, 2.4vw, 36px)', letterSpacing: '4px', color: '#d9b54a', textTransform: 'uppercase', lineHeight: 1.05 },
  frameLead: { fontSize: 'clamp(14px, 1.15vw, 17px)', color: '#d8ccae', lineHeight: 1.5, flex: '1 1 380px', maxWidth: '80ch' },
  headFormula: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', fontFamily: MONO, fontSize: 'clamp(12px, 1.1vw, 15px)', color: '#cfc3a6' },
  headNumbers: { display: 'flex', gap: '18px', marginLeft: 'auto', alignItems: 'flex-end', paddingBottom: '6px' },
  headNumber: { display: 'grid', gap: '2px' },
  headNumberN: { fontSize: 'clamp(24px, 2.4vw, 34px)', color: '#f0d27a', lineHeight: 1, textShadow: '0 0 14px rgba(240,210,122,0.35)' },
  tabs: { display: 'flex', flexWrap: 'wrap', alignItems: 'flex-end', gap: '4px', borderBottom: '1px solid rgba(217,181,74,0.35)' },
  tab: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#b8a472', background: 'transparent', border: '1px solid transparent', borderBottom: 'none', borderRadius: '6px 6px 0 0', padding: '9px 16px', cursor: 'pointer', marginBottom: '-1px' },
  tabOn: { color: '#f0d27a', background: 'rgba(10,9,7,0.85)', borderColor: 'rgba(217,181,74,0.55)', borderBottomColor: 'rgba(10,9,7,0.85)' },
  threeCol: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(320px, 100%), 1fr))', gap: '16px', alignItems: 'start' },
  pageArt: { position: 'fixed', inset: 0, backgroundSize: 'cover', backgroundPosition: 'center', filter: 'brightness(0.45) saturate(0.9)' },
  pageShade: { position: 'fixed', inset: 0, background: 'linear-gradient(90deg, rgba(5,5,4,0.92) 0%, rgba(5,5,4,0.7) 45%, rgba(5,5,4,0.35) 100%)' },
  pageBody: { position: 'relative', maxWidth: '980px', padding: 'clamp(20px, 5vh, 56px) max(16px, 5vw)', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '22px' },
  dropOverlay: { position: 'absolute', inset: 0, zIndex: 20, display: 'grid', placeItems: 'center', background: 'rgba(5,5,4,0.72)', border: '3px dashed #f0d27a', pointerEvents: 'none' },
  dropBox: { fontFamily: SERIF, fontSize: '28px', color: '#f0d27a', textAlign: 'center', textShadow: '0 0 24px rgba(240,210,122,0.45)' },
  dropSub: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#b8a472', marginTop: '8px' },
  pkgError: { position: 'fixed', left: '50%', bottom: '24px', transform: 'translateX(-50%)', zIndex: 50, maxWidth: 'min(640px, calc(100vw - 32px))', boxSizing: 'border-box', display: 'flex', gap: '16px', alignItems: 'center', padding: '14px 18px', borderRadius: '8px', border: '1px solid rgba(255,140,110,0.7)', background: 'rgba(24,10,8,0.94)', color: '#f0e2bc', fontFamily: SERIF, fontSize: '14px', lineHeight: 1.45, boxShadow: '0 10px 40px rgba(0,0,0,0.6)' },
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
  copyBtn: { position: 'absolute', top: '8px', right: '14px', fontFamily: MONO, fontSize: '11px', letterSpacing: '1px', padding: '6px 10px', background: '#d9b54a', color: '#1a1208', border: 'none', borderRadius: '4px', cursor: 'pointer', boxShadow: '0 2px 8px rgba(0,0,0,0.5)' },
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
};


/** One adventure on the Community page, always in the same order: who made it, the title and teaser, a big Play
 *  button, then two labelled blocks of facts ("At a glance", then "How it was made"), then the credits. The showcase
 *  (metadata.showcase) is the same card, larger and lit. */
function AdventureCard({ m, showcase, busy, loading, copied, onPlay, onTry }: {
  m: ScenarioMeta; showcase?: boolean; busy: boolean; loading: boolean; copied: boolean;
  onPlay: () => void; onTry: () => void;
}) {
  const disabled = m.loading || !!m.error || busy;
  const rating = m.rating != null ? Math.max(0, Math.min(10, Math.round(m.rating))) : null;
  const glance: { key: string; value: React.ReactNode; label: string; title?: string }[] = [];
  if (rating != null) glance.push({
    key: 'difficulty', label: 'Difficulty', title: `Difficulty ${rating} out of 10`,
    value: <span style={{ display: 'inline-flex', flexWrap: 'wrap', alignItems: 'baseline', gap: '2px 7px' }}>
      <span data-stars aria-hidden style={{ fontSize: showcase ? '14px' : '12px', letterSpacing: '1px', whiteSpace: 'nowrap' }}>
        {Array.from({ length: 10 }, (_, i) => <span key={i} style={{ color: i < rating ? '#f0d27a' : 'rgba(240,210,122,0.22)' }}>★</span>)}
      </span>
      <span>{rating}/10</span>
    </span>,
  });
  if (m.playTime) glance.push({ key: 'time', label: 'Play time', value: m.playTime, title: 'How long a first play takes' });
  if (m.size) glance.push({ key: 'size', label: 'Size', value: m.size });
  const kicker = showcase ? `Showcase · by ${m.madeBy ?? 'the creator of Adventure Engine'}` : m.madeBy ? `Made by ${m.madeBy}` : 'Community adventure';
  const accent = showcase ? '#f0d27a' : ACCENT.teal;
  return (
    <article data-adv-card={m.id} data-showcase-card={showcase ? '' : undefined} style={{ ...cardStyles.card, ...(showcase ? cardStyles.cardShowcase : null) }}>
      <div data-adv-thumb aria-hidden style={{ ...cardStyles.thumb, backgroundImage: m.cover ? `url(/scenarios/${m.id}/${m.cover})` : undefined, cursor: disabled ? 'default' : 'pointer' }}
        onClick={() => { if (!disabled) onPlay(); }} />
      <div style={{ ...cardStyles.body, ...(showcase ? { padding: '22px 26px 20px', gap: '16px' } : null) }}>
        <header style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '12px 20px' }}>
         <div style={{ display: 'grid', gap: '6px', flex: '1 1 260px', minWidth: 0 }}>
          <div data-card-kicker style={{ ...cardStyles.kicker, color: accent, borderColor: `${accent}66`, background: `${accent}14` }}>{showcase ? '★ ' : ''}{kicker}</div>
          <h2 style={{ ...cardStyles.title, ...(showcase ? { fontSize: 'clamp(30px, 2.6vw, 40px)' } : null) }}>{m.title}</h2>
          {(m.tagline || m.description) && <p style={{ ...cardStyles.tagline, ...(showcase ? { fontSize: '16px' } : null) }}>{m.tagline || m.description}</p>}
         </div>
          <button data-play={showcase ? '' : undefined} data-play-community={m.id} disabled={disabled} onClick={onPlay}
            style={{ ...cardStyles.play, ...(showcase ? { fontSize: '16px', padding: '13px 34px' } : null), ...(disabled ? { opacity: 0.6, cursor: 'default' } : null) }}>
            {loading ? 'Loading…' : m.error ? 'Unavailable' : '▶ Play'}
          </button>
        </header>
        {glance.length > 0 && (
          <section data-card-glance style={cardStyles.block}>
            <div style={cardStyles.blockLabel}>At a glance</div>
            <div data-fact-grid style={cardStyles.factGrid}>
              {glance.map((g) => (
                <div key={g.key} title={g.title} style={{ ...cardStyles.fact, gridColumn: 'span 2' }}>
                  <div style={cardStyles.factValue}>{g.value}</div>
                  <div style={cardStyles.factLabel}>{g.label}</div>
                </div>
              ))}
            </div>
          </section>
        )}
        {(m.madeStats?.length || m.madeNote || m.madePrompt) && (
          <section data-made-stats style={cardStyles.block}>
            <div style={cardStyles.blockLabel}>{m.madeStatsTitle ?? 'How it was made'}</div>
            {!!m.madeStats?.length && (
              <div data-fact-grid style={cardStyles.statGrid}>
                {m.madeStats.map((x) => (
                  <div key={x.label} style={cardStyles.fact}>
                    <div style={{ ...cardStyles.statN, ...(showcase ? { fontSize: '28px' } : null), ...(String(x.n).length > 4 ? { fontSize: showcase ? '22px' : '17px', lineHeight: 1.25 } : null) }}>{x.n}</div>
                    <div style={cardStyles.factLabel}>{x.label}</div>
                  </div>
                ))}
              </div>
            )}
            {m.madeNote && <p data-made-note style={cardStyles.note}>{m.madeNote}</p>}
            {m.madePrompt && (
              <div data-made-prompt style={cardStyles.prompt}>
                <div style={{ ...cardStyles.factLabel, gridColumn: '1 / -1' }}>The prompt</div>
                <div style={cardStyles.promptText}>“{m.madePrompt}”</div>
                <button data-try-prompt style={cardStyles.tryBtn} title="Copies the agent brief with this idea filled in: paste it into your AI agent" onClick={onTry}>
                  {copied ? 'Copied ✓' : 'Try this prompt'}
                </button>
              </div>
            )}
          </section>
        )}
        {m.credits && <div data-card-credits style={cardStyles.credits}>{m.credits}</div>}
      </div>
    </article>
  );
}

/** The one or two "how it was built" numbers a list row shows: a prompt count or a person's time first, then pictures or
 *  voiced lines, each with a short label. Falls back to the first stats; none when the adventure has no made_stats. */
const LIST_METRICS: { test: RegExp; short: (n: string) => string }[] = [
  { test: /prompt/i, short: (n) => (n === '1' ? 'prompt' : 'prompts') },
  { test: /person'?s time|human time|of a person/i, short: () => 'human time' },
  { test: /painting/i, short: () => 'paintings' },
  { test: /picture|image/i, short: () => 'pictures' },
  { test: /voiced/i, short: () => 'voiced lines' },
];
function listMetrics(m: ScenarioMeta): { n: string; label: string }[] {
  const stats = m.madeStats ?? [];
  const out: { n: string; label: string }[] = [];
  for (const rule of LIST_METRICS) {
    const hit = stats.find((x) => rule.test.test(x.label));
    if (hit && !out.some((o) => o.n === hit.n && o.label === rule.short(hit.n))) out.push({ n: hit.n, label: rule.short(hit.n) });
    if (out.length === 2) return out;
  }
  for (const x of stats) {
    if (out.length === 2) break;
    if (!out.some((o) => o.n === x.n)) out.push({ n: x.n, label: x.label.replace(/\s*[(,].*$/, '') });
  }
  return out;
}

/** Every adventure in the manifest as one compact row: title and maker, difficulty, play time, how it was built, Play.
 *  Missing metadata shows a dash, never an invented value. */
function AdventureList({ metas, busy, loadingId, onPlay }: { metas: ScenarioMeta[]; busy: boolean; loadingId: string | null; onPlay: (id: string) => void }) {
  return (
    <section data-adventure-list style={{ display: 'grid', gap: '8px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '14px', fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', textTransform: 'uppercase', color: '#b8a472', marginTop: '4px' }}>
        <span>{metas.length} {metas.length === 1 ? 'adventure' : 'adventures'}</span>
        <span style={{ flex: 1, height: '1px', background: 'linear-gradient(90deg, rgba(217,181,74,0.45), rgba(217,181,74,0))' }} />
      </div>
      <div style={listStyles.table}>
        {metas.map((m, idx) => {
          const rating = m.rating != null ? Math.max(0, Math.min(10, Math.round(m.rating))) : null;
          const metrics = listMetrics(m);
          const disabled = m.loading || !!m.error || busy;
          return (
            <div key={m.id} data-adventure-row={m.id} style={{ ...listStyles.row, ...(idx === 0 ? { borderTop: 'none' } : null) }}>
              <div data-list-cell="title" style={{ minWidth: 0 }}>
                <div style={listStyles.title}>{m.title}</div>
                <div style={cardStyles.factLabel}>{m.madeBy ? `by ${m.madeBy}` : 'maker —'}</div>
              </div>
              <div data-list-cell="difficulty" title={rating != null ? `Difficulty ${rating} out of 10` : 'Difficulty not rated'} style={cardStyles.fact}>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', whiteSpace: 'nowrap' }}>
                  <span style={listStyles.big}>{rating != null ? <>{rating}<span style={{ fontSize: '13px', color: '#b8a472' }}>/10</span></> : '—'}</span>
                  {rating != null && (
                    <span data-stars aria-hidden style={{ fontSize: '11px', letterSpacing: '1px' }}>
                      {Array.from({ length: 10 }, (_, i) => <span key={i} style={{ color: i < rating ? '#f0d27a' : 'rgba(240,210,122,0.22)' }}>★</span>)}
                    </span>
                  )}
                </div>
                <div style={cardStyles.factLabel}>Difficulty</div>
              </div>
              <div data-list-cell="time" style={cardStyles.fact}>
                <div style={{ ...cardStyles.factValue, whiteSpace: 'nowrap' }}>{m.playTime ?? '—'}</div>
                <div style={cardStyles.factLabel}>Play time</div>
              </div>
              {[0, 1].map((k) => (
                <div key={k} data-list-cell={`built-${k}`} style={cardStyles.fact}>
                  <div style={{ ...listStyles.big, fontSize: '18px', whiteSpace: 'nowrap' }}>{metrics[k]?.n ?? '—'}</div>
                  <div style={cardStyles.factLabel}>{metrics[k]?.label ?? (k === 0 ? 'how it was built' : '')}</div>
                </div>
              ))}
              <button data-list-play={m.id} disabled={disabled} onClick={() => onPlay(m.id)}
                style={{ ...cardStyles.play, fontSize: '12px', padding: '8px 18px', justifySelf: 'end', ...(disabled ? { opacity: 0.6, cursor: 'default' } : null) }}>
                {loadingId === m.id ? 'Loading…' : m.error ? 'Unavailable' : '▶ Play'}
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}

const listStyles: Record<string, CSSProperties> = {
  table: { display: 'grid', borderRadius: '10px', overflow: 'hidden', border: '1px solid rgba(120,100,60,0.55)', background: 'rgba(10,9,7,0.86)', boxShadow: '0 10px 30px rgba(0,0,0,0.45)', fontFamily: SERIF, color: '#e8dcc0' },
  // one grid per row with the same columns, so the cells line up down the list; phones wrap it (see the media rule)
  row: { display: 'grid', gridTemplateColumns: 'minmax(170px, 1.5fr) minmax(190px, 1.3fr) minmax(100px, 0.8fr) minmax(110px, 0.9fr) minmax(110px, 0.9fr) auto', alignItems: 'center', gap: '8px 16px', padding: '9px 16px', borderTop: '1px solid rgba(217,181,74,0.16)' },
  title: { fontSize: '18px', color: '#f0d27a', lineHeight: 1.15, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' },
  big: { fontSize: '22px', color: '#f0d27a', lineHeight: 1, textShadow: '0 0 12px rgba(240,210,122,0.35)' },
};

/** A small card on the Community page for something that isn't an adventure yet (Steam Workshop, loading a file). */
function SideCard({ icon, title, text, tag, onClick }: { icon: string; title: string; text: string; tag: string; onClick?: () => void }) {
  const Tag = onClick ? 'button' : 'div';
  return (
    <Tag data-card aria-disabled={onClick ? undefined : 'true'} onClick={onClick} style={{ ...cardStyles.side, cursor: onClick ? 'pointer' : 'default' }}>
      <div aria-hidden style={cardStyles.sideIcon}>{icon}</div>
      <div style={{ display: 'grid', gap: '3px' }}>
        <div style={{ fontSize: '16px', color: '#f0d27a' }}>{title}</div>
        <div style={{ fontSize: '13px', color: '#a89a78', lineHeight: 1.4 }}>{text}</div>
        <div style={{ ...cardStyles.factLabel, marginTop: '4px' }}>{tag}</div>
      </div>
    </Tag>
  );
}

const cardStyles: Record<string, CSSProperties> = {
  card: {
    display: 'grid', gridTemplateColumns: 'minmax(0, 0.7fr) minmax(0, 1.3fr)', borderRadius: '10px', overflow: 'hidden', textAlign: 'left',
    border: '1px solid rgba(120,100,60,0.55)', background: 'rgba(10,9,7,0.86)', color: '#e8dcc0', fontFamily: SERIF, boxShadow: '0 10px 30px rgba(0,0,0,0.45)',
  },
  cardShowcase: {
    gridTemplateColumns: 'minmax(0, 0.8fr) minmax(0, 1.2fr)', border: '1px solid rgba(240,210,122,0.75)',
    background: 'linear-gradient(180deg, rgba(60,46,16,0.55) 0%, rgba(10,9,7,0.9) 180px)',
    boxShadow: '0 0 0 1px rgba(240,210,122,0.25), 0 14px 44px rgba(0,0,0,0.6), 0 0 48px rgba(217,181,74,0.18)',
  },
  thumb: { minHeight: '200px', backgroundSize: 'cover', backgroundPosition: 'center', backgroundColor: '#14110b' },
  body: { padding: '16px 18px 16px', display: 'grid', gap: '12px', alignContent: 'start' },
  kicker: { justifySelf: 'start', fontFamily: MONO, fontSize: '10.5px', letterSpacing: '2px', textTransform: 'uppercase', border: '1px solid', borderRadius: '999px', padding: '4px 11px' },
  title: { margin: 0, fontWeight: 'normal', fontSize: '24px', color: '#f0d27a', letterSpacing: '0.5px', lineHeight: 1.1 },
  tagline: { margin: 0, fontSize: '14px', color: '#cfc3a6', fontStyle: 'italic', lineHeight: 1.45 },
  play: {
    flexShrink: 0, fontFamily: MONO, fontSize: '14px', letterSpacing: '3px', textTransform: 'uppercase', color: '#120e06', background: 'linear-gradient(180deg, #f6dc8a, #d9b54a)',
    border: '1px solid #f0d27a', borderRadius: '6px', padding: '10px 26px', cursor: 'pointer', boxShadow: '0 4px 18px rgba(217,181,74,0.3)',
  },
  block: { display: 'grid', gap: '9px', paddingTop: '11px', borderTop: '1px solid rgba(217,181,74,0.22)' },
  blockLabel: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', textTransform: 'uppercase', color: '#b8a472' },
  // both blocks share one six-column grid (a fact spans two), so their dividers line up
  factGrid: { display: 'grid', gridTemplateColumns: 'repeat(6, minmax(0, 1fr))', gap: '10px 12px' },
  fact: { display: 'grid', alignContent: 'start', gap: '4px', paddingLeft: '10px', borderLeft: '2px solid rgba(217,181,74,0.35)' },
  factValue: { fontSize: '16px', color: '#f0e2bc', lineHeight: 1.2 },
  factLabel: { fontFamily: MONO, fontSize: '10.5px', letterSpacing: '1.5px', textTransform: 'uppercase', color: '#9d8c66', lineHeight: 1.35 },
  // the stats: six columns like the facts above when the card is wide enough, fewer (wrapping onto a second row)
  // when a value would not fit, so a long one ("< 30 min") never runs into its neighbour
  statGrid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(max(96px, calc((100% - 60px) / 6)), 1fr))', gap: '10px 12px' },
  statN: { fontSize: '22px', color: '#f0d27a', lineHeight: 1, textShadow: '0 0 12px rgba(240,210,122,0.35)', whiteSpace: 'nowrap' },
  note: { margin: 0, fontSize: '13px', color: '#d8c89c', fontStyle: 'italic', lineHeight: 1.45 },
  prompt: { display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) auto', alignItems: 'center', gap: '4px 14px', padding: '8px 12px', borderLeft: '2px solid rgba(180,140,255,0.6)', background: 'rgba(180,140,255,0.06)', borderRadius: '0 6px 6px 0', justifyItems: 'start' },
  promptText: { fontSize: '13px', color: '#f0e2bc', fontStyle: 'italic', lineHeight: 1.4 },
  tryBtn: { fontFamily: MONO, fontSize: '11px', letterSpacing: '1px', padding: '6px 11px', marginTop: '2px', background: 'transparent', color: '#cdb4ff', border: '1px solid rgba(180,140,255,0.6)', borderRadius: '4px', cursor: 'pointer' },
  credits: { fontFamily: MONO, fontSize: '10px', color: '#8f8064', lineHeight: 1.45 },
  side: { display: 'grid', gridTemplateColumns: '44px minmax(0, 1fr)', gap: '12px', alignItems: 'start', textAlign: 'left', padding: '14px 16px', borderRadius: '10px', border: '1px dashed rgba(120,100,60,0.65)', background: 'rgba(10,9,7,0.62)', color: '#e8dcc0', fontFamily: SERIF },
  sideIcon: { width: '42px', height: '42px', borderRadius: '50%', display: 'grid', placeItems: 'center', fontSize: '20px', color: '#b8a472', border: '1px solid rgba(217,181,74,0.35)', background: 'rgba(217,181,74,0.06)' },
};

export function ScenarioLoader({ onLoad, autoLaunch }: ScenarioLoaderProps) {
  const [metas, setMetas] = useState<ScenarioMeta[]>([]);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  // which door is open: null = the three ways in; 'community' / 'build' = that page
  const [copied, setCopied] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [buildTab, setBuildTab] = useState('ways');
  const [section, setSection] = useState<null | 'community' | 'build'>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  // opening an adventure package (.zip) or a bare scenario.json: from the file picker or dropped on the Community page
  const [pkgBusy, setPkgBusy] = useState<string | null>(null);
  const [pkgError, setPkgError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const dragDepth = useRef(0);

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
                        madeNote: data.metadata?.made_note,
                        madeBy: data.metadata?.made_by,
                        madeStats: data.metadata?.made_stats,
                        madeStatsTitle: data.metadata?.made_stats_title,
                        showcase: !!data.metadata?.showcase,
                        size: data.metadata?.size,
                        madePrompt: data.metadata?.made_prompt,
                        rating: data.metadata?.difficulty_rating,
                        playTime: data.metadata?.play_time ?? (data.metadata?.estimated_minutes ? `about ${data.metadata.estimated_minutes} min` : undefined),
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
    unloadPackage();
    try {
      const r = await fetch(`/scenarios/${id}/scenario.json`);
      const scenario = (await r.json()) as Scenario;
      onLoad(scenario);
    } catch {
      setLoadingId(null);
    }
  };

  const openFile = async (file: File | undefined) => {
    if (!file || pkgBusy) return;
    setPkgError(null);
    setPkgBusy(file.name);
    try {
      const { scenario } = await openAdventureFile(file);
      enterFullscreen();
      onLoad(scenario);
    } catch (e) {
      setPkgError((e as Error).message || `${file.name} could not be opened.`);
      setPkgBusy(null);
    }
  };
  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = ''; // picking the same file again still opens it
    void openFile(file);
  };
  const dropHandlers = {
    onDragEnter: (e: React.DragEvent) => { if (!e.dataTransfer.types.includes('Files')) return; e.preventDefault(); dragDepth.current++; setDragging(true); },
    onDragOver: (e: React.DragEvent) => { if (!e.dataTransfer.types.includes('Files')) return; e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; },
    onDragLeave: () => { dragDepth.current = Math.max(0, dragDepth.current - 1); if (!dragDepth.current) setDragging(false); },
    onDrop: (e: React.DragEvent) => { e.preventDefault(); dragDepth.current = 0; setDragging(false); void openFile(e.dataTransfer.files?.[0]); },
  };

  // the creator's showcase (metadata.showcase) leads the Community page; without one, the first adventure in the manifest
  const featured = metas.find((m) => m.showcase) ?? metas[0];
  const others = metas.filter((m) => m !== featured);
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
  const tryPrompt = (m: ScenarioMeta) => {
    if (!m.madePrompt) return;
    void navigator.clipboard?.writeText(`${AGENT_PROMPT}\n\nMY IDEA (skip the idea question): ${m.madePrompt}`)
      .then(() => { setCopiedId(m.id); setTimeout(() => setCopiedId(null), 1800); }).catch(() => {});
  };
  const openGuide = (id: string) => window.open(`/?docs=${id}`, '_blank', 'noopener');
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && section) { setSection(null); return; }
      if (e.key !== 'Enter' || (e.target as HTMLElement)?.tagName === 'BUTTON') return;
      // Enter opens the adventures; on that page, Enter plays the showcase
      e.preventDefault();
      if (!section) setSection('community');
      else if (section === 'community' && featured && !featured.loading && !featured.error && !loadingId) start(featured.id);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const bg = (art: { file: string; fallback: string }) => `url(${art.file}), ${art.fallback}`;
  const demoArt = featured?.cover ? `url(/scenarios/${featured.id}/${featured.cover})` : ART.community.fallback;
  return (
    <div style={styles.screen} data-title-screen>
      <style>{'@keyframes kq-title-sweep { 0%, 100% { background-position: 100% 0; } 50% { background-position: 0% 0; } } @keyframes kq-door-breathe { 0%, 100% { transform: scale(1.02); } 50% { transform: scale(1.06); } } @keyframes kq-door-hover { 0%, 100% { transform: scale(1.03) translate(0, 0); } 50% { transform: scale(1.075) translate(-0.5%, -0.7%); } } @keyframes kq-sheen { 0% { transform: translateX(-130%) skewX(-18deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(230%) skewX(-18deg); opacity: 0; } } @keyframes kq-mote { 0% { transform: translate(0, 0) scale(0.5); opacity: 0; } 12% { opacity: 1; } 70% { opacity: 0.85; } 100% { transform: translate(var(--dx), -78vh) scale(1.1); opacity: 0; } } @keyframes kq-mote-twinkle { 0%, 100% { filter: brightness(1); } 50% { filter: brightness(1.8); } } @keyframes kq-go-glow { 0%, 100% { box-shadow: 0 0 0 rgba(240,210,122,0); } 50% { box-shadow: 0 0 18px rgba(240,210,122,0.55); } } [data-door] { transition: flex 0.45s ease, border-color 0.3s ease, box-shadow 0.5s ease, transform 0.45s ease !important; } [data-door]:hover, [data-door]:focus-visible { border-color: #f0d27a !important; outline: none; box-shadow: 0 0 0 1px rgba(240,210,122,0.5), 0 10px 50px rgba(0,0,0,0.6), 0 0 46px rgba(217,181,74,0.22), inset 0 0 80px rgba(240,210,122,0.07); transform: translateY(-3px); } [data-door]:hover [data-door-art], [data-door]:focus-visible [data-door-art] { filter: brightness(1.04) saturate(1.08) !important; animation: kq-door-hover 7s ease-in-out infinite !important; } [data-door="community"] [data-door-art] { animation: kq-door-breathe 12s ease-in-out infinite; } [data-door] [data-door-art] { transform: scale(1.02); } [data-door-sheen] { position: absolute; top: 0; bottom: 0; left: 0; width: 45%; pointer-events: none; opacity: 0; background: linear-gradient(90deg, rgba(255,240,190,0) 0%, rgba(255,240,190,0.16) 50%, rgba(255,240,190,0) 100%); mix-blend-mode: screen; } [data-door]:hover [data-door-sheen], [data-door]:focus-visible [data-door-sheen] { animation: kq-sheen 1.5s ease-out 0.05s 1 both; } [data-door-motes] { position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.8s ease; overflow: hidden; } [data-door]:hover [data-door-motes], [data-door]:focus-visible [data-door-motes] { opacity: 1; } [data-door-motes] span { position: absolute; bottom: -8px; left: var(--x); width: var(--s); height: var(--s); border-radius: 50%; background: radial-gradient(circle, #fffbe6 0%, #f0d27a 45%, rgba(240,210,122,0) 72%); box-shadow: 0 0 8px rgba(240,210,122,0.9); mix-blend-mode: screen; animation: kq-mote var(--d) linear var(--delay) infinite, kq-mote-twinkle 1.7s ease-in-out infinite; animation-play-state: paused; } [data-door]:hover [data-door-motes] span, [data-door]:focus-visible [data-door-motes] span { animation-play-state: running; } [data-door] [data-door-name] { transition: text-shadow 0.5s ease, letter-spacing 0.6s ease; } [data-door]:hover [data-door-name], [data-door]:focus-visible [data-door-name] { text-shadow: 0 2px 16px rgba(0,0,0,0.8), 0 0 24px rgba(240,210,122,0.45); letter-spacing: 4px !important; } [data-door]:hover [data-door-go], [data-door]:focus-visible [data-door-go] { animation: kq-go-glow 2.2s ease-in-out infinite; background: #f0d27a !important; } [data-doc-link]:hover, [data-doc-link]:focus-visible { color: #f0d27a !important; text-decoration: underline !important; outline: none; } [data-card]:hover, [data-adv-card]:hover { border-color: #f0d27a !important; } [data-adv-card] [data-play-community]:hover:not(:disabled), [data-adv-card] [data-play-community]:focus-visible { filter: brightness(1.1); box-shadow: 0 0 22px rgba(240,210,122,0.55) !important; outline: none; } [data-adv-thumb] { transition: filter 0.4s ease; } [data-adv-card]:hover [data-adv-thumb] { filter: brightness(1.08) saturate(1.05); } @media (max-width: 900px) { [data-doors] { flex-direction: column !important; overflow-y: auto; } [data-door] { min-height: 340px; flex: none !important; } [data-adv-card], [data-community-row] { grid-template-columns: minmax(0, 1fr) !important; } [data-adv-thumb] { min-height: 0 !important; aspect-ratio: 16 / 9; } [data-adventure-row] { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; } [data-adventure-row] [data-list-cell="title"] { grid-column: 1 / -1; } [data-adventure-row] [data-list-play] { grid-column: 1 / -1; justify-self: stretch !important; } [data-fact-grid] { grid-template-columns: repeat(3, minmax(0, 1fr)) !important; } [data-fact-grid] > * { grid-column: auto !important; } [data-stars] { font-size: 9px !important; letter-spacing: 0 !important; } [data-door="build"] { min-height: 430px; } [data-door]:hover { transform: none; } } @media (max-width: 600px) { [data-title-rule] { display: none; } [data-door-name] { font-size: 21px !important; } } @media (prefers-reduced-motion: reduce) { [data-door-art], [data-title-name], [data-door-sheen], [data-door-motes] span, [data-door-go] { animation: none !important; transition: none !important; } [data-door]:hover { transform: none; } }'}</style>
      <input ref={fileRef} data-adventure-file type="file" accept=".zip,.json,application/zip,application/json" style={{ display: 'none' }} onChange={handleFileUpload} />
      {pkgError && (
        <div data-package-error role="alert" style={styles.pkgError}>
          <div style={{ display: 'grid', gap: '4px' }}>
            <strong style={{ color: '#ffb4a0', fontWeight: 'normal', letterSpacing: '1px' }}>That adventure couldn't be opened</strong>
            <span>{pkgError}</span>
          </div>
          <button data-package-error-close style={styles.back} onClick={() => setPkgError(null)}>OK</button>
        </div>
      )}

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
        <button data-door="community" autoFocus style={styles.door} onClick={() => setSection('community')}>
          <div data-door-art style={{ ...styles.doorArt, backgroundImage: demoArt }} />
          <div style={styles.doorShade} />
          <DoorLife />
          <div style={styles.doorText}>
            <div style={styles.doorKicker}>I'm here to play</div>
            <div data-door-name style={styles.doorName}>Play an adventure</div>
            <div style={styles.doorLine}>Pick one and play. Start with the showcase:</div>
            {featured && (
              <div data-door-showcase style={styles.doorPick}>
                <span style={styles.doorPickBadge}>★ Showcase</span>
                <span><span style={styles.doorPickTitle}>{featured.title}</span><span style={styles.doorPickBy}> · by the creator of Adventure Engine</span></span>
              </div>
            )}
            {others.slice(0, 2).map((o) => (
              <div key={o.id} style={styles.doorPick}>
                <span style={{ ...styles.doorPickBadge, color: ACCENT.teal, borderColor: `${ACCENT.teal}77`, background: `${ACCENT.teal}14` }}>Community</span>
                <span><span style={styles.doorPickTitle}>{o.title}</span>{o.madeBy && <span style={styles.doorPickBy}> · made by {o.madeBy}</span>}</span>
              </div>
            ))}
            <div style={{ ...styles.doorLine, fontSize: '13px', color: '#a89a78' }}>Steam Workshop coming soon.</div>
            <span data-door-go style={styles.doorGo}>Choose an adventure</span>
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
      </div>
      {featured?.credits && <div data-credits style={styles.credits}>{featured.title}: {featured.credits}</div>}

      {section === 'community' && (
        <div data-menu-page="community" style={styles.page} {...dropHandlers}>
          <div style={{ ...styles.pageArt, backgroundImage: bg(ART.community) }} /><div style={styles.pageShade} />
          <div style={styles.frame}>
            <div style={styles.frameHead}>
              <button data-menu-back style={styles.back} onClick={() => setSection(null)}>‹ Back</button>
              <div style={styles.frameTitle}>Community adventures</div>
              <div style={styles.frameLead}>Every adventure made with Adventure Engine, starting with the showcase. Steam Workshop subscriptions are coming; for now, play what is here or load an adventure file someone sent you.</div>
            </div>
            {/* phones lay the cards out readable and scroll; a desktop window still fits it all on one screen */}
            <FitBox min={0.8}>
              <div data-community style={{ display: 'grid', gap: '18px' }}>
                {featured && (
                  <AdventureCard m={featured} showcase={!!featured.showcase} busy={!!loadingId} loading={loadingId === featured.id}
                    copied={copiedId === featured.id} onPlay={() => start(featured.id)} onTry={() => tryPrompt(featured)} />
                )}
                <div style={styles.blockHead}><span>From the community</span><span style={styles.blockRule} /></div>
                <div data-community-row style={styles.communityRow}>
                  <div style={styles.communityCards}>
                    {others.map((m) => (
                      <AdventureCard key={m.id} m={m} busy={!!loadingId} loading={loadingId === m.id}
                        copied={copiedId === m.id} onPlay={() => start(m.id)} onTry={() => tryPrompt(m)} />
                    ))}
                  </div>
                  <div style={{ display: 'grid', gap: '14px', alignContent: 'start' }}>
                    <SideCard icon="…" title="Steam Workshop" text="Browse, subscribe and play adventures from everyone." tag="Coming soon" />
                    <SideCard icon="+" title="Load an adventure file" text={pkgBusy ? `Opening ${pkgBusy}…` : 'Play an adventure package (.zip) or a scenario.json someone shared with you, or drop it on this page.'} tag={pkgBusy ? 'Opening…' : 'Open file →'} onClick={() => fileRef.current?.click()} />
                  </div>
                </div>
                <AdventureList metas={metas} busy={!!loadingId} loadingId={loadingId} onPlay={(id) => start(id)} />
              </div>
            </FitBox>
          </div>
          {dragging && (
            <div data-drop-overlay style={styles.dropOverlay}>
              <div style={styles.dropBox}>Drop the adventure here<div style={styles.dropSub}>a package (.zip) or a scenario.json</div></div>
            </div>
          )}
        </div>
      )}

      {section === 'build' && (
        <div data-menu-page="build" style={styles.page}>
          <div style={{ ...styles.pageArt, backgroundImage: bg(ART.build) }} /><div style={styles.pageShade} />
          <div style={styles.frame}>
            <div style={styles.frameHead}>
              <button data-menu-back style={styles.back} onClick={() => setSection(null)}>‹ Back</button>
              <div style={styles.frameTitle}>Build your own</div>
              <div data-build-formula style={styles.headFormula} aria-label="scenario.json plus images plus audio equals a whole adventure. That's it.">
                <span style={styles.bigChip}>scenario.json</span><span style={styles.plus}>+</span>
                <span style={styles.bigChip}>images</span><span style={styles.plus}>+</span>
                <span style={styles.bigChip}>audio</span><span style={styles.plus}>=</span>
                <span style={{ color: '#f0d27a' }}>a whole adventure. That's it.</span>
              </div>
            </div>
            <div data-build-tabs style={styles.tabs} role="tablist">
              {BUILD_TABS.map((t) => (
                <button key={t.id} role="tab" aria-selected={buildTab === t.id} data-build-tab={t.id} onClick={() => setBuildTab(t.id)}
                  style={{ ...styles.tab, borderColor: 'transparent', borderTop: '2px solid transparent', background: 'transparent', textShadow: 'none', ...(buildTab === t.id ? { ...styles.tabOn, color: t.color, borderColor: `${t.color}88`, borderTop: `2px solid ${t.color}`, textShadow: `0 0 12px ${t.color}55` } : null) }}>
                  <span style={{ color: t.color, marginRight: '8px', opacity: buildTab === t.id ? 1 : 0.6 }}>{t.glyph}</span>{t.label}</button>
              ))}
              <div data-build-numbers style={styles.headNumbers}>
                {BUILD_NUMBERS.map((x, k) => (
                  <div key={x.label} style={styles.headNumber}><div style={{ ...styles.headNumberN, color: NUMBER_COLORS[k], textShadow: `0 0 14px ${NUMBER_COLORS[k]}59` }}>{x.n}</div><div style={styles.numberL}>{x.label}</div></div>
                ))}
              </div>
            </div>
            <FitBox key={buildTab}>
              {buildTab === 'make' && <BuildMatrix />}
              {buildTab === 'ways' && (
                <div data-build-routes style={styles.threeCol}>
                  <div data-route="agent" style={{ ...styles.panel, ...accentPanel(ACCENT.violet) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.violet) }}>❦ Generate it with your AI agent</div>
                    <div style={styles.routeTitle}>An adventure in minutes</div>
                    <div style={styles.stepText}>Copy the prompt below into your AI agent. It asks you a few questions, then designs the puzzles, writes the JSON and the art prompts, then checks its own work with the validator and the soft-lock search. In our tests, an agent that had never seen the engine built a provably winnable one-room escape in under two minutes.</div>
                    <div style={{ position: 'relative' }}>
                      <pre data-agent-prompt style={{ ...styles.code, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', maxHeight: '430px', overflowY: 'auto', margin: 0, paddingTop: '36px', fontSize: '11.5px', lineHeight: 1.5 }}>{AGENT_PROMPT}</pre>
                      <button data-copy-prompt style={styles.copyBtn} onClick={() => { void navigator.clipboard?.writeText(AGENT_PROMPT).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1800); }).catch(() => {}); }}>{copied ? 'Copied ✓' : 'Copy prompt'}</button>
                    </div>
                    <div style={{ ...styles.stepText, fontSize: '12.5px' }}>Paste it into any coding agent that can run commands (Claude Code, for example). It interviews you, plans the story, builds and checks the game, then walks you through the art and the voices one step at a time.</div>
                    <a data-doc-link style={styles.docLink} href={GH('.claude/skills/scenario-builder/SKILL.md')} target="_blank" rel="noopener">The agent guide →</a>
                  </div>
                  <div data-route="hand" style={{ ...styles.panel, ...accentPanel(ACCENT.teal) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.teal) }}>✦ Build it by hand</div>
                    <div style={styles.routeTitle}>Every detail, your way</div>
                    <div data-build style={{ display: 'grid', gap: '12px' }}>
                      {BUILD_STEPS.map((st) => (
                        <div key={st.n} style={styles.step}>
                          <div style={{ ...styles.stepN, borderColor: ACCENT.teal, color: ACCENT.teal, background: `${ACCENT.teal}14` }}>{st.n}</div>
                          <div><div style={styles.stepTitle}>{st.title}</div><div style={styles.stepText}>{st.text}</div></div>
                        </div>
                      ))}
                    </div>
                    <div style={styles.stepText}>With tools that catch mistakes as you go:</div>
                    {HAND_TOOLS.map((t) => <div key={t} style={styles.get}><span style={{ color: ACCENT.teal }}>✦</span> {t}</div>)}
                    <a data-doc-link style={styles.docLink} href={GH('ADVENTURE_BUILDER.md')} target="_blank" rel="noopener">The builder's guide →</a>
                  </div>
                  <div style={{ ...styles.panel, ...accentPanel(ACCENT.gold), gap: '10px', alignContent: 'start' }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.gold) }}>✧ The whole idea, in one interaction</div>
                    <pre data-build-example style={{ ...styles.code, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{JSON_EXAMPLE}</pre>
                    <div style={styles.stepText}>Use the rope on something, if you have it: say a line, remember it happened, show the bridge. Every puzzle, door and death in an adventure is built this way.</div>
                  </div>
                </div>
              )}
              {buildTab === 'guides' && (
                <div style={styles.threeCol}>
                  <div data-guides="human" style={{ ...styles.panel, ...accentPanel(ACCENT.teal) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.teal) }}>✦ Guides for people</div>
                    {HUMAN_GUIDES.map((g) => (
                      <div key={g.title} style={styles.guide}>
                        <a data-doc-link style={styles.docLink} href={GH(g.path)} target="_blank" rel="noopener">{g.title} →</a>
                        <div style={styles.stepText}>{g.text} <button data-doc-link style={{ ...styles.docLink, fontSize: '13px', padding: 0 }} onClick={() => openGuide(g.doc)}>Read it here</button></div>
                      </div>
                    ))}
                  </div>
                  <div data-guides="ai" style={{ ...styles.panel, ...accentPanel(ACCENT.violet) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.violet) }}>❦ Guides for AI agents</div>
                    {AI_GUIDES.map((g) => (
                      <div key={g.title} style={styles.guide}>
                        <a data-doc-link style={styles.docLink} href={GH(g.path)} target="_blank" rel="noopener">{g.title} →</a>
                        <div style={styles.stepText}>{g.text}</div>
                      </div>
                    ))}
                  </div>
                  <div style={{ ...styles.panel, ...accentPanel(ACCENT.green), alignContent: 'start' }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.green) }}>❀ Tools</div>
                    <div style={{ display: 'grid', gap: '10px' }}>
                      <a data-doc-link style={styles.docLink} href={REPO} target="_blank" rel="noopener">Adventure Engine on GitHub →</a>
                      <a data-doc-link style={styles.docLink} href="/editor.html" target="_blank" rel="noopener">Visual editor →</a>
                      <button data-doc-link style={{ ...styles.docLink, textAlign: 'left' }} onClick={() => fileRef.current?.click()}>Test your scenario.json or package (.zip)…</button>
                    </div>
                  </div>
                </div>
              )}
            </FitBox>
          </div>
        </div>
      )}
    </div>
  );
}
