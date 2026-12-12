import { BuildMatrix, TOOLBOX } from './BuildMatrix';
import { SeeItInAction } from './BuildClips';
import { FitBox } from './FitBox';
import { GalleryLife } from './GalleryLife';
import { AdventureCard, AdventureChip, ADVENTURE_CARD_CSS, ConstructionNotice, cardTags, coverVideos, underConstruction, type AdventureInfo } from './AdventureCard';
import { useState, useEffect, useRef, type CSSProperties } from 'react';
import type { Scenario } from '../engine/types';
import { enterFullscreen } from '../fullscreen';
import { openAdventureFile } from '../packageLoader';
import { resolveAsset, unloadPackage } from '../engine/assetResolver';
import { PasswordScreen, wrongCodeLine } from './PasswordScreen';
import { findPassword, loadReachedCodes } from '../engine/passwords';
import { preloadUiSounds, playUiSound, playUiHover, holdUiHover, chooseSound, UI_CONTROL, setUiSoundMuted } from '../uiSound';

interface ScenarioLoaderProps {
  /** Start a game; `password` (setting.passwords id): start it from that code's state. */
  onLoad: (scenario: Scenario, opts?: { password?: string }) => void;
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
  // how a finished game reaches anyone else (round 8's builder: nothing said how to share one)
  { n: '4', title: 'Share it', text: 'node tools/pack-scenario.mjs scenarios/<id> packs the folder into one .zip. Anyone plays it with Load an adventure file, on the Play an adventure page.' },
];

/** The menu's own paintings (client/public/menu/), with a painted-looking gradient until the art is in. */
const ART = {
  community: { file: '/menu/community.webp', fallback: 'radial-gradient(ellipse at 30% 30%, #3a5a6a 0%, #1c2a33 45%, #0b0f12 100%)' },
  build: { file: '/menu/build.webp', fallback: 'radial-gradient(ellipse at 60% 40%, #6a5230 0%, #2e2416 45%, #0d0a06 100%)' },
  // the splash's own 16:9 painting (the owner's; source in client/public/menu/source/): a gallery of adventure paintings
  splash: { file: '/menu/splash.webp', fallback: 'radial-gradient(ellipse at 50% 45%, #4a3a22 0%, #241b10 50%, #0b0906 100%)' },
};

/** The menu's title theme (the owner's "Invitation to Adventure"), mastered by tools/make-menu-music.py to -20 LUFS
 *  and played at MENU_MUSIC_VOLUME: heard about -31 LUFS, under the UI sounds (-24 to -26). It fades out and has a
 *  short silence at its end, so <audio loop> restarts it cleanly. A showcase's metadata.menu_audio is the fallback
 *  if the theme can't load. */
export const MENU_MUSIC = '/menu/music/invitation_to_adventure.mp3';
export const MENU_MUSIC_VOLUME = 0.28;
/** localStorage: 'off' when the menu's ♪ Sound is switched off */
export const MENU_SOUND_KEY = 'ae.menu.sound';   // keep in step with VOLUME in tools/make-menu-music.py

interface ScenarioMeta extends AdventureInfo {
  description: string;
  difficulty?: string;
  estimated_minutes?: number;
  audience?: string;
  menuAudio?: string;
  menuVolume?: number;
  loading: boolean;
}

/** "ten minutes" for 10, "25 minutes" past twenty (a hint reads as words, not a chip). */
const spellMinutes = (n: number) =>
  `${['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen', 'twenty'][n] ?? n}\u00a0minute${n === 1 ? '' : 's'}`;

/** The line under the title: what this is, for the person deciding what to click. */
const MENU_SUBTITLE = 'Old-style point-and-click adventures. Click on everything: the walls usually answer.';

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
  // the names the capability map uses (BuildMatrix's GENRES), so the door and the map agree (round 10's skeptic)
  { name: 'Escape room', how: 'One room, a locked door, codes hidden in plain sight. A first one takes minutes.' },
  { name: 'Noir detective', how: 'Clues you carry in your head, suspects with branching dialogue, several endings.' },
  { name: 'Survival horror', how: 'Air or light running out, something hunting you from behind the walls.' },
  { name: 'Stealth infiltration', how: 'Guards on a patrol clock, places to hide, security cameras to plan by.' },
  { name: 'Heist', how: 'Keypads, locks, machines that only open in the right order, and timing.' },
  { name: 'Fairy-tale quest', how: 'A painted kingdom, odd things to collect, gentle puzzles. Deaths are your call.' },
];

/** The Build page's tabs: one screen each, never scrolled. */
const BUILD_TABS = [
  { id: 'ways', label: 'Two ways to build', color: '#c3a8d6', glyph: '❦', start: true },
  // each building block filmed in the showcases (BuildClips.tsx; the owner, Dec 12 2026)
  { id: 'see', label: 'See it in action', color: '#f0c95a', glyph: '▶' },
  { id: 'make', label: 'What you can make', color: '#d9c79c', glyph: '✦' },
  { id: 'guides', label: 'Guides and tools', color: '#b3c48e', glyph: '❀' },
];

/** The Build page's accents: the same five colours as the capability map (BuildMatrix), one per panel, so the page
 *  reads as one family instead of all gold. Each panel gets a coloured top edge, a faint wash of its colour fading
 *  into the dark, and a coloured heading. */
// the menu's warm family: parchment, dusty lavender, clay and sage beside the title gold, never neon (round 10)
const ACCENT = { violet: '#c3a8d6', teal: '#d9c79c', red: '#e0907a', green: '#b3c48e', gold: '#f0c95a' };
function accentPanel(c: string): CSSProperties {
  return {
    borderColor: `${c}55`, borderTop: `2px solid ${c}`,
    background: `linear-gradient(180deg, ${c}1f 0%, rgba(10,9,7,0.86) 120px, rgba(10,9,7,0.86) 100%)`,
    boxShadow: `0 10px 30px rgba(0,0,0,0.45), 0 0 24px ${c}14`,
  };
}
function accentHead(c: string): CSSProperties { return { color: c }; }
// one gold for every number: told apart by their labels (round 10's art director: the page left the menu's palette)
const NUMBER_COLORS = [ACCENT.gold, ACCENT.gold, ACCENT.gold, ACCENT.gold];

/** A touch screen with no mouse: the splash says "Tap" (round 7). */
const TOUCH = typeof window !== 'undefined' && !!window.matchMedia?.('(hover: none) and (pointer: coarse)').matches;

/** The two ways to make one. */
const AGENT_PROMPT = `You are going to help me build a point-and-click adventure for Adventure Engine, step by step. Hold my hand: I may not be technical.

SETUP
1. Clone https://github.com/charliecollins-r/adventure-engine (branch main). In .claude/skills/scenario-builder/SKILL.md, read these first, closely: the Ground Rules, "Build order for a showcase" (follow it step by step), The Showcase Recipe (how Tilly and the Attic Door got from one prompt to a finished showcase) and Writing the Words. Chat-only agents start from the Fast path. Keep the rest of the guide as your reference while you work. The Ground Rules are not optional. If you can start sub-agents, follow "Work in Parallel: Sub-agents Make It Fast": split the script, art, sound, engine work, docs and the review panel across agents (one owner per file) and keep checking for work that has become unblocked. Use .claude/skills/scenario-builder/examples/snowbound-observatory/ as your reference package, and scenarios/tilly-and-the-attic-door/ as the example of the finished quality to aim for.
2. Start the engine so I can play as we go: cd client && npm install && npm run dev, then tell me the exact link to open (http://localhost:5173/?play=<my-scenario-id>).
   If you can only chat (no commands, no files): say so, read the guide (.claude/skills/scenario-builder/SKILL.md on GitHub at the address above), and write scenario.json and design.md here in full; I will put them in scenarios/<id>/ and run the validator and the soft-lock search for you (node tools/validate-scenario.mjs scenarios/<id>/scenario.json --showcase, then node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win), pasting back what they say.

INTERVIEW ME FIRST (one short question at a time, offer 2-4 suggestions for each, and accept "you pick")
- The idea: a theme, a place and a goal in one line ("Escape a flooding submarine", "Find Grandma's lost cat in a haunted toy shop").
- Who plays it: kids, everyone, or grown-ups (scary, deaths allowed?).
- Size: one room (about 10 minutes), a few rooms, or bigger. Recommend one room for a first adventure.
- Difficulty and tone: cosy, funny, tense, spooky.
- The hero: who they are and how they talk (lines are first person, short and a little wry).
- Spelling: British or American (it goes in --locale).
- Art: can I make images in Gemini (free) or another image tool? A one-room game needs about 20 to 25 pictures from me. If not, we build with labelled placeholder boxes first: the game is fully playable without art.
- Voices and sound: do I have ElevenLabs? (a) connected to you as a connector/MCP: you generate the lines yourself, one take each, after showing me the credit estimate and a short voice test; (b) an API key: put it in an environment variable, never in chat or in a file you commit; (c) neither: you give me a numbered script of lines and I record or generate them myself; (d) no voices: text only. Room sound can be synthesised by a script, no account needed.
Then write back a one-paragraph plan (story, rooms, the puzzle chain, how it ends) and wait for my OK.

BUILD
3. Scaffold it, don't hand-write it: node tools/new-scenario.mjs <id> --title "<title>" --template showcase --audience <young|all> --prompt "<my one-line idea>" --hero "<the hero>" --pronouns <he|she|they> --locale <en-US|en-GB>, then pip install -r scenarios/<id>/requirements.txt (and ffmpeg). It writes scripts/build_scenario.py (the source of truth: edit it, never scenario.json), make.py, a runbook, a route and stand-in art and sound that already walk, talk and win. Write the puzzle chain as a list in design.md first, then into build_scenario.py; every item and clue must be reachable, nothing consumed that is still needed.
4. Make it playable with the stand-ins, then run, and fix until all three are clean:
   python3 scenarios/<id>/scripts/make.py check showcase   (the validator, then the showcase bar and its checklist: fix every FAIL row; only the cover video waits for the end)
   node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win
   node tools/playthrough/route-check.mjs <id>
   Tell me in plain words what the checks proved. Then ask me to play it and tell you what felt off.

ART (if I have an image tool)
5. First show me the whole art list (the guide's "The Art List" section): room paintings, close-ups, every object that visibly changes (things I take from a painted spot, doors and lids that open), the hero and anything alive (idle, walk and talking sheets, and a pose for every physical interaction: sitting, riding, tugging), and item icons. Make a true-size reference picture for every pose (The Showcase Recipe). Then give me the image prompts one at a time, numbered, each in a copy-ready block, using the guide's prompt template (16:9 backgrounds; sprites and item icons on a flat pure-blue #0000FF background). Say exactly what to do: "Paste this into Gemini, download the picture, and drop it in this chat" (or save it as scenarios/<id>/backgrounds/<name>.webp if you can't receive images). After each one arrives: install it, refit every hotspot to the painting with node tools/preview-hotspots.mjs, key and trim sprites as the guide says, and show me a screenshot. For a painting edit, make the magenta mask yourself and send it to me as a file with its prompt.
6. Never ship a still, silent room (Ground Rule 13): add room sound, music, footsteps, a light that breathes and at least two things that move. Ask me for sprite art for anything alive (a pet, the hero). Credit every sound you didn't make. Open with the hero speaking in the room itself, not a text box, and land the ending (Ground Rule 15).

VOICES AND SOUND
7. Mark which lines matter most (the clues, the solutions, the ending). Follow the option I chose: generate with my connector (test 1-2 lines first, show the cost, one take per line), or hand me a numbered script with file names (audio/voice/<object>_<n>.mp3) and tell me where to drop the files. Master and wire every clip, then let me listen in the game.

FINISH
8. Film the card's hover loop with node tools/cover-video.mjs scenarios/<id> (dev server running), then re-run python3 scenarios/<id>/scripts/make.py check showcase prove --strict (every checklist row must pass), then node tools/playthrough/play.cjs <id> <out> (it must win) and tour.cjs, and look at every screenshot yourself. To share it, node tools/pack-scenario.mjs scenarios/<id> makes one .zip anyone can play with Load an adventure file on the Play an adventure page. Then run the guide's seven-persona review panel ("The Review Panel") for three rounds, fixing between rounds, and report 🟢/🔴 with each persona's score before you hand it to me. Give me a short walkthrough and tell me what to try next. Keep going until I say it's done.`;
const HAND_TOOLS = [
  'A visual editor: drag hotspots, draw floors, preview sprites',
  'A validator that catches broken references and missing files',
  'A soft-lock search that proves the game can be finished',
  'A preview tool that draws every hotspot on your painting',
];

/** The Build page's headline numbers: everything in them is plain JSON. Counted from the capability map's own lists
 *  (TOOLBOX in BuildMatrix.tsx), so the door, the header and the map always agree: only what works today (the
 *  specified-but-not-working ones, drawn dashed in the map, are left out). tools/check-docs.mjs checks those lists
 *  against tools/schema-keys.json, so a new effect or condition can't be left off. */
export const BUILD_NUMBERS: { n: string; label: string; short?: string }[] = [
  { n: String(TOOLBOX.effects.working), label: 'working effects', short: 'effects' },
  { n: String(TOOLBOX.conditions.working), label: 'working conditions', short: 'conditions' },
  { n: String(TOOLBOX.patterns), label: 'puzzle patterns', short: 'patterns' },
  // not "0 lines of code": the showcases' own build scripts are code, and the About panels say so (round 2's skeptic)
  { n: '1', label: 'JSON file per game', short: 'JSON file' },
];

/** A taste of the format: one interaction, the whole idea. */
const JSON_EXAMPLE = `{
  "verb": "use_item",
  "item": "rope",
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
  { title: "Builder's guide", text: 'Make an adventure from scratch, step by step. Opens at its Quick Start.', path: 'ADVENTURE_BUILDER.md', doc: 'builder', anchor: 'quick-start--your-first-scenario' },
  { title: 'Scenario reference', text: 'Every field of scenario.json.', path: 'docs/SCENARIO_SCHEMA.md', doc: 'schema' },
  { title: 'Art guide', text: 'Painted rooms, pixel-art sprites, prompts that work.', path: 'docs/ART_GUIDE.md', doc: 'art' },
  { title: 'Placing hotspots', text: 'From painting pixels to clickable boxes.', path: 'docs/HOTSPOT_POSITIONING_GUIDE.md', doc: 'hotspots' },
];
const CLI_TOOLS = [
  { id: 'new', title: 'Start a scenario', text: 'A one-room game you can already win, to build on (the agent\'s way: the generator).', cmd: 'node tools/new-scenario.mjs <id> --template showcase', path: 'tools/new-scenario.mjs' },
  { id: 'preview', title: 'Hotspot preview', text: 'Draws every hotspot, sprite and floor on your painting.', cmd: 'node tools/preview-hotspots.mjs <scenario.json> <view>', path: 'tools/preview-hotspots.mjs' },
  { id: 'graph', title: 'Puzzle graph', text: 'Your puzzle chain as a chart.', cmd: 'node tools/puzzle-graph.mjs <scenario.json>', path: 'tools/puzzle-graph.mjs' },
  { id: 'pack', title: 'Pack to share', text: 'One .zip anyone can play.', cmd: 'node tools/pack-scenario.mjs scenarios/<id>', path: 'tools/pack-scenario.mjs' },
];
const AI_GUIDES = [
  { title: 'Scenario-builder skill', text: 'Hand it to an AI agent with a theme ("a haunted lighthouse in 1890s Maine") and it writes the whole package: story, rooms, puzzles, JSON, art and audio prompts.', path: '.claude/skills/scenario-builder/SKILL.md', doc: 'agent' },
  { title: 'Validator and soft-lock search', text: 'The checks an agent runs before it calls a scenario done.', path: 'tools/README.md', doc: 'tools' },
];

/**
 * The splash's reveal, in the manner of a late-80s/early-90s adventure title screen (generic techniques only): the
 * painting comes in through a coarse block dissolve while its colours step up like a palette fade, the box's gold
 * double border draws itself round, the title is unveiled left to right behind a glint, the rules grow out and the
 * gems sparkle, the line under it types out, and "Click anywhere to begin" fades in last. Faint scanlines fade away
 * over it (the modern touch). The title is readable within the first second (the panel review: the first second
 * and a half used to be near black); about 3 s in all; a click or key finishes it at once (the next one begins). Silent: no
 * sound may play before the first gesture. prefers-reduced-motion: no reveal at all.
 */
/** The reveal is strictly in order: the box and title, then the typed line, and only once the line has finished typing
 *  (its own completion, not a timer) "Click anywhere to begin" fades in from nothing over GO_FADE_MS; the reveal ends
 *  when that fade has. REVEAL_MS is only a safety net in case typing never reports back. */
export const REVEAL_MS = 6000;
export const GO_FADE_MS = 900;
const TYPE_START_MS = 1250, TYPE_MS_PER_CHAR = 12;
const SPLASH_CSS = `
@property --kq-wipe { syntax: '<percentage>'; inherits: false; initial-value: 104%; }
@keyframes kq-vga-in { 0% { filter: brightness(0) saturate(0); } 45% { filter: brightness(0.38) saturate(0.3); } 100% { filter: brightness(0.78) saturate(0.95); } }
@keyframes kq-step-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes kq-go-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes kq-step-out { from { opacity: 1; } to { opacity: 0; } }
@keyframes kq-draw-x { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes kq-draw-y { from { transform: scaleY(0); } to { transform: scaleY(1); } }
@keyframes kq-border-on { from { border-color: rgba(217,181,74,0); } to { border-color: rgba(217,181,74,0.75); } }
@keyframes kq-wipe { from { --kq-wipe: 0%; } to { --kq-wipe: 104%; } }
@keyframes kq-glint { 0% { left: 0%; opacity: 0; } 8% { opacity: 1; } 92% { opacity: 1; } 100% { left: 100%; opacity: 0; } }
@keyframes kq-rule-l { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@keyframes kq-rule-r { from { transform: scaleX(0); } to { transform: scaleX(-1); } }
@keyframes kq-gem-spark { 0% { opacity: 0; transform: scale(0) rotate(0deg); } 45% { opacity: 1; transform: scale(2) rotate(90deg); filter: brightness(2.2); } 100% { opacity: 1; transform: scale(1) rotate(180deg); filter: brightness(1); } }
@keyframes kq-scan-out { 0% { opacity: 1; } 60% { opacity: 0.55; } 100% { opacity: 0; } }
@keyframes kq-palette-in { 0% { filter: brightness(0) saturate(0); } 40% { filter: brightness(0.35) saturate(0.3); } 100% { filter: brightness(1) saturate(1); } }
@keyframes kq-palette-out { from { filter: brightness(1) saturate(1); } to { filter: brightness(0) saturate(0); } }
/* the splash art, title and prompt carry inline animations (breathing, the gold sweep, the blink): the reveal's
   animations replace them while it plays, hence !important */
[data-splash-draw], [data-splash-glint], [data-splash-scan], [data-splash-dissolve] { display: none; }
[data-reveal="playing"] [data-splash-draw], [data-reveal="playing"] [data-splash-glint], [data-reveal="playing"] [data-splash-scan], [data-reveal="playing"] [data-splash-dissolve] { display: block; }
[data-reveal="playing"] [data-splash-art] { animation: kq-vga-in 1.5s steps(8, end) both, kq-door-breathe 16s ease-in-out infinite !important; }
[data-reveal="playing"] [data-splash-box] { animation: kq-step-in 0.25s steps(4, end) 0.25s both, kq-border-on 0.15s steps(3, end) 1.15s both; }
[data-splash-draw] { position: absolute; pointer-events: none; border: 0 double #e0bc52; filter: drop-shadow(0 0 3px rgba(240,210,122,0.6)); }
[data-splash-draw="t"] { top: -3px; left: -3px; right: -3px; height: 0; border-top-width: 3px; transform-origin: left; animation: kq-draw-x 0.2s steps(10, end) 0.45s both, kq-step-out 0.15s 1.25s both; }
[data-splash-draw="r"] { top: -3px; right: -3px; bottom: -3px; width: 0; border-right-width: 3px; transform-origin: top; animation: kq-draw-y 0.14s steps(6, end) 0.65s both, kq-step-out 0.15s 1.25s both; }
[data-splash-draw="b"] { bottom: -3px; left: -3px; right: -3px; height: 0; border-bottom-width: 3px; transform-origin: right; animation: kq-draw-x 0.2s steps(10, end) 0.79s both, kq-step-out 0.15s 1.25s both; }
[data-splash-draw="l"] { top: -3px; left: -3px; bottom: -3px; width: 0; border-left-width: 3px; transform-origin: bottom; animation: kq-draw-y 0.14s steps(6, end) 0.99s both, kq-step-out 0.15s 1.25s both; }
[data-reveal="playing"] [data-title-name] { -webkit-mask-image: linear-gradient(90deg, #000 calc(var(--kq-wipe) - 4%), transparent var(--kq-wipe)); mask-image: linear-gradient(90deg, #000 calc(var(--kq-wipe) - 4%), transparent var(--kq-wipe)); animation: kq-wipe 0.6s steps(12, end) 0.4s both, kq-title-sweep 8s ease-in-out infinite !important; }
[data-splash-glint] { position: absolute; top: -12%; bottom: -12%; width: 3px; margin-left: -1px; pointer-events: none; background: linear-gradient(180deg, rgba(255,250,220,0), #fffbe6 50%, rgba(255,250,220,0)); box-shadow: 0 0 12px 3px rgba(255,236,170,0.7); mix-blend-mode: screen; animation: kq-glint 0.6s steps(12, end) 0.4s both; }
[data-reveal="playing"] [data-rule="l"] { transform-origin: right; animation: kq-rule-l 0.3s steps(6, end) 1.05s both; }
[data-reveal="playing"] [data-rule="r"] { transform-origin: center; animation: kq-rule-r 0.3s steps(6, end) 1.05s both; }
[data-reveal="playing"] [data-gem] { display: inline-block; animation: kq-gem-spark 0.5s ease-out 1.2s both; }
/* the prompt is invisible until the typed line has finished (data-go, set from the typing itself), then fades in from
   nothing and starts its pulse; a click that finishes the reveal early shows it with a quick fade. data-go is set once
   and stays, so the reveal ending never restarts the fade. */
[data-splash-go] { opacity: 0; }
[data-go] [data-splash-go] { opacity: 1; animation: kq-go-in 0.9s ease-out both, kq-splash-blink 2.4s ease-in-out 2.9s infinite; }
[data-go][data-skipped] [data-splash-go] { animation: kq-go-in 0.3s ease-out both, kq-splash-blink 2.4s ease-in-out 1.6s infinite; }
[data-splash-scan] { position: absolute; inset: 0; pointer-events: none; z-index: 3; background: repeating-linear-gradient(0deg, rgba(0,0,0,0.32) 0 1px, rgba(0,0,0,0) 1px 3px); box-shadow: inset 0 0 160px rgba(0,0,0,0.6); animation: kq-scan-out 3s ease-out both; }
[data-splash-dissolve] { position: absolute; inset: 0; width: 100%; height: 100%; image-rendering: pixelated; pointer-events: none; }
[data-splash-cursor] { color: #f0d27a; font-style: normal; animation: kq-splash-blink 0.5s steps(2, end) infinite; }
[data-splash="leaving"] { animation: kq-palette-out 0.3s steps(4, end) both; }
[data-palette-in] { animation: kq-palette-in 0.45s steps(5, end) backwards; }
[data-palette-in="late"] { animation-delay: 0.3s; }
@media (prefers-reduced-motion: reduce) { [data-splash="leaving"], [data-palette-in] { animation: none !important; } }
`;

/** The block dissolve: the painting is covered by coarse black blocks that clear in a random order. */
function SplashDissolve({ ms = 1100, delay = 60, block = 22 }: { ms?: number; delay?: number; block?: number }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current;
    const ctx = c?.getContext('2d');
    if (!c || !ctx) return;
    const cols = Math.max(1, Math.ceil(c.clientWidth / block)), rows = Math.max(1, Math.ceil(c.clientHeight / block));
    c.width = cols; c.height = rows;
    ctx.fillStyle = '#050504';
    ctx.fillRect(0, 0, cols, rows);
    const order = Array.from({ length: cols * rows }, (_, i) => i);
    for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    let done = 0, raf = 0;
    const t0 = performance.now() + delay;
    const tick = (now: number) => {
      // eased so it starts sparse and floods at the end, the way an old dissolve felt
      const k = Math.max(0, Math.min(1, (now - t0) / ms));
      const want = Math.floor(order.length * (k * k * (3 - 2 * k)));
      for (; done < want; done++) ctx.clearRect(order[done] % cols, Math.floor(order[done] / cols), 1, 1);
      if (k < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ms, delay, block]);
  return <canvas ref={ref} data-splash-dissolve aria-hidden="true" />;
}

/** Where the splash picture's cover crop sits (background-position), shared with its life layer (GalleryLife). */
const SPLASH_ART_POSITION: [number, number] = [0.55, 0.5];
/** On a portrait screen the centre of the painting is its plain back wall: show the left wall's paintings instead. */
const SPLASH_ART_POSITION_PORTRAIT: [number, number] = [0.14, 0.5];
function usePortrait(): boolean {
  const q = '(orientation: portrait) and (max-width: 760px)';
  const [p, setP] = useState(() => { try { return window.matchMedia(q).matches; } catch { return false; } });
  useEffect(() => {
    let m: MediaQueryList;
    try { m = window.matchMedia(q); } catch { return; }
    const on = () => setP(m.matches);
    m.addEventListener('change', on);
    return () => m.removeEventListener('change', on);
  }, []);
  return p;
}

/** The splash (see SPLASH_CSS). `reveal` "playing" runs the reveal; "done" shows it finished. */
function Splash({ reveal, skipped, leaving, art, onClick, onTyped }: { reveal: 'playing' | 'done'; skipped: boolean; leaving: boolean; art: string; onClick: () => void; onTyped: () => void }) {
  // the tagline types out, a character at a time, with a block cursor; its layout never moves (the rest is hidden)
  const [typed, setTyped] = useState(reveal === 'done' ? MENU_SUBTITLE.length : 0);
  useEffect(() => {
    if (reveal === 'done') { setTyped(MENU_SUBTITLE.length); return; }
    setTyped(0);
    let n = 0, iv = 0;
    const start = window.setTimeout(() => {
      iv = window.setInterval(() => { n++; setTyped(n); if (n >= MENU_SUBTITLE.length) clearInterval(iv); }, TYPE_MS_PER_CHAR);
    }, TYPE_START_MS);
    return () => { clearTimeout(start); clearInterval(iv); };
  }, [reveal]);
  const typing = reveal === 'playing' && typed < MENU_SUBTITLE.length;
  const typedDone = typed >= MENU_SUBTITLE.length;
  const artPos = usePortrait() ? SPLASH_ART_POSITION_PORTRAIT : SPLASH_ART_POSITION;
  const typedRef = useRef(onTyped);
  typedRef.current = onTyped;
  useEffect(() => { if (typedDone) typedRef.current(); }, [typedDone]);
  return (
    <div data-splash={leaving ? 'leaving' : ''} data-reveal={reveal} data-skipped={skipped ? '' : undefined} data-go={typedDone ? '' : undefined} role="button" tabIndex={0} aria-label="Adventure Engine: click to begin" style={styles.splash} onClick={onClick}>
      <div data-splash-art style={{ ...styles.splashArt, backgroundImage: art, backgroundPosition: `${artPos[0] * 100}% ${artPos[1] * 100}%` }}><GalleryLife src={ART.splash.file} position={artPos} /></div>
      <div data-splash-vignette aria-hidden="true" style={styles.splashVignette} />
      {reveal === 'playing' && <SplashDissolve />}
      <div data-splash-box style={styles.splashBox}>
        <span data-splash-draw="t" /><span data-splash-draw="r" /><span data-splash-draw="b" /><span data-splash-draw="l" />
        <div style={styles.titleRow}>
          <span data-title-rule data-rule="l" style={styles.titleRule} /><span data-title-rule style={styles.titleGem}><span data-gem>✦</span></span>
          <span style={{ position: 'relative', flex: 'none', display: 'block' }}>
            <h1 data-title-name style={{ ...styles.title, marginTop: 0, marginBottom: 0, marginLeft: 0, fontWeight: 'normal' }}>Adventure Engine</h1>
            <span data-splash-glint aria-hidden="true" />
          </span>
          <span data-title-rule style={styles.titleGem}><span data-gem>✦</span></span><span data-title-rule data-rule="r" style={{ ...styles.titleRule, transform: 'scaleX(-1)' }} />
        </div>
        <div data-menu-question style={styles.tagline} aria-label={MENU_SUBTITLE}>
          <span aria-hidden="true">{MENU_SUBTITLE.slice(0, typed)}</span>
          {typing && typed > 0 && <span data-splash-cursor aria-hidden="true">▌</span>}
          <span aria-hidden="true" style={{ visibility: 'hidden' }}>{MENU_SUBTITLE.slice(typed)}</span>
        </div>
        <div data-splash-go style={styles.splashGo}>{TOUCH ? 'Tap' : 'Click'} anywhere to begin</div>
      </div>
      <div data-splash-scan aria-hidden="true" />
    </div>
  );
}

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Whether the splash has been dismissed in this page load (leaving a game remounts the menu without it). */
let splashSeen = false;

const SERIF = '"Georgia", "Times New Roman", serif';
const MONO = 'ui-monospace, Menlo, monospace';
const styles: Record<string, CSSProperties> = {
  screen: { position: 'fixed', inset: 0, background: '#050504', overflow: 'hidden', color: '#e8dcc0', fontFamily: SERIF, display: 'flex', flexDirection: 'column' },
  head: { padding: 'clamp(14px, 3.2vh, 34px) max(16px, 4vw) clamp(8px, 1.6vh, 16px)', display: 'grid', justifyItems: 'center', gap: 'clamp(6px, 1.2vh, 12px)', textAlign: 'center' },
  // the splash title: sized by the box it sits in (cqi, the splash box is a size container), so the title takes about
  // two thirds of the box and the rules and gems share the rest evenly at every window size
  titleRow: { display: 'flex', alignItems: 'center', gap: 'clamp(8px, 1.6cqi, 22px)', width: '100%', justifyContent: 'center' },
  titleRule: { flex: '1 1 0', minWidth: '24px', maxWidth: '200px', height: '1px', background: 'linear-gradient(90deg, rgba(217,181,74,0), rgba(217,181,74,0.75))' },
  titleGem: { flex: 'none', color: '#f0d27a', fontSize: 'clamp(10px, 1.3cqi, 15px)', lineHeight: 1, textShadow: '0 0 10px rgba(240,210,122,0.8)' },
  title: {
    flex: 'none', fontSize: 'clamp(18px, 5.4cqi, 72px)', letterSpacing: '0.16em', marginRight: '-0.16em', textTransform: 'uppercase', lineHeight: 1, whiteSpace: 'nowrap',
    background: 'linear-gradient(100deg, #9c7a2a 0%, #d9b54a 22%, #f0d27a 38%, #fff4c8 48%, #f0d27a 58%, #d9b54a 76%, #9c7a2a 100%)', backgroundSize: '260% 100%',
    WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent', WebkitTextFillColor: 'transparent',
    filter: 'drop-shadow(0 2px 18px rgba(0,0,0,0.85)) drop-shadow(0 0 22px rgba(217,181,74,0.22))', animation: 'kq-title-sweep 8s ease-in-out infinite',
  },
  tagline: { fontSize: 'clamp(14px, 1.25vw, 18px)', color: '#b3a582', fontStyle: 'italic', maxWidth: '95ch', textWrap: 'balance' } as CSSProperties,
  // the three ways in, side by side (stacked on narrow screens: see the media query)
  doors: { flex: 1, minHeight: 0, display: 'flex', gap: '14px', padding: 'max(16px, 2.4vh) max(16px, 4vw) 12px' },
  door: {
    position: 'relative', flex: 1, minWidth: 0, borderRadius: '10px', overflow: 'hidden', border: '1px solid rgba(120,100,60,0.55)',
    cursor: 'pointer', padding: 0, textAlign: 'left', color: '#e8dcc0', fontFamily: SERIF, background: '#0b0a08', transition: 'flex 0.45s ease, border-color 0.3s ease',
  },
  doorPicks: { display: 'grid', gap: '8px', margin: '2px 0' },
  // the adventures: one card each, all the same size (AdventureCard); 3 across on a desktop
  adventureGrid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(330px, 100%), 1fr))', gap: '20px', alignItems: 'stretch' },
  sideRow: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(min(380px, 100%), 1fr))', gap: '12px' },
  doorArt: { position: 'absolute', inset: '-3%', backgroundSize: 'cover', backgroundPosition: 'center', transition: 'transform 1.2s ease, filter 0.6s ease', filter: 'brightness(0.78) saturate(0.95)' },
  doorShade: { position: 'absolute', inset: 0, background: 'linear-gradient(0deg, rgba(5,5,4,0.95) 0%, rgba(5,5,4,0.78) 32%, rgba(5,5,4,0.4) 52%, rgba(5,5,4,0) 72%)' },
  // the words sit on their own soft dark backing (bottom up, fading out above the kicker), above the
  // hover motes (which are masked off the lower door too), so the kicker and lines read over any painting
  doorText: { position: 'absolute', left: 0, right: 0, bottom: 0, padding: 'clamp(40px, 6vh, 80px) clamp(16px, 2.6vw, 30px) clamp(16px, 2.6vw, 30px)', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '8px',
    background: 'linear-gradient(0deg, rgba(5,5,4,0.82) 0%, rgba(5,5,4,0.66) 62%, rgba(5,5,4,0) 100%)' },
  doorKicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '3px', color: '#d8c48e', textTransform: 'uppercase', textShadow: '0 1px 3px #000, 0 0 10px rgba(0,0,0,0.9)' },
  doorName: { fontSize: 'clamp(24px, 2.6vw, 38px)', letterSpacing: '3px', textTransform: 'uppercase', color: '#f0d27a', textShadow: '0 2px 16px rgba(0,0,0,0.8)' },
  doorLine: { fontSize: 'clamp(14px, 1.15vw, 17px)', color: '#d8ccae', lineHeight: 1.45, maxWidth: '38ch', textShadow: '0 1px 3px #000' },
  doorGo: { justifySelf: 'start', marginTop: '6px', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', color: '#120e06', background: '#d9b54a', padding: '7px 14px', borderRadius: '3px', textTransform: 'uppercase' },
  // under the doors: Exit (each adventure's credits are in its card's About)
  foot: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '16px', padding: '0 max(16px, 4vw) 12px' },
  exit: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#b8a472', background: 'rgba(5,5,4,0.6)', border: '1px solid rgba(120,100,60,0.55)', borderRadius: '4px', padding: '6px 14px', cursor: 'pointer' },
  // the splash: a King's Quest-style box over the community painting, until the first click or key
  splash: { position: 'absolute', inset: 0, zIndex: 20, display: 'grid', placeItems: 'center', cursor: 'pointer', background: '#050504', padding: '16px', overflow: 'hidden', boxSizing: 'border-box' },
  // the splash painting fills the screen (cover), sharp; a phone's tall crop is centred a little right of the middle,
  // on the panelled wall, the arched painting and the telescope
  splashArt: { position: 'absolute', inset: '-2%', backgroundSize: 'cover', backgroundPosition: `${SPLASH_ART_POSITION[0] * 100}% ${SPLASH_ART_POSITION[1] * 100}%`, filter: 'brightness(0.78) saturate(0.95)', animation: 'kq-door-breathe 16s ease-in-out infinite' },
  // a soft darkening behind the title box (and at the edges), so the box reads over the painting's bright lamps
  splashVignette: { position: 'absolute', inset: 0, pointerEvents: 'none', background: 'radial-gradient(ellipse 60% 55% at 50% 50%, rgba(5,5,4,0.5) 0%, rgba(5,5,4,0.3) 55%, rgba(5,5,4,0) 80%), radial-gradient(ellipse at 50% 50%, rgba(5,5,4,0) 55%, rgba(5,5,4,0.55) 100%)' },
  splashBox: {
    position: 'relative', display: 'grid', justifyItems: 'center', gap: 'clamp(10px, 2vh, 22px)', textAlign: 'center', width: 'min(1100px, 100%)', boxSizing: 'border-box', containerType: 'inline-size',
    padding: 'clamp(22px, 5vh, 56px) clamp(16px, 4vw, 56px)', background: 'rgba(8,7,5,0.72)', border: '3px double rgba(217,181,74,0.75)', borderRadius: '10px',
    boxShadow: '0 20px 80px rgba(0,0,0,0.7), inset 0 0 60px rgba(217,181,74,0.06)', backdropFilter: 'blur(3px)',
  },
  splashGo: { marginTop: 'clamp(4px, 1vh, 12px)', fontFamily: MONO, fontSize: 'clamp(11px, 1vw, 14px)', letterSpacing: '3px', textTransform: 'uppercase', color: '#f0d27a' },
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
  startHere: { marginLeft: '10px', fontSize: '10px', letterSpacing: '1.5px', color: '#1a1408', background: '#f0d27a', borderRadius: '999px', padding: '2px 8px', verticalAlign: '1px' },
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
  promptBox: { display: 'grid', gap: '10px', padding: '12px 14px', background: 'rgba(0,0,0,0.55)', border: '1px solid rgba(180,140,255,0.35)', borderRadius: '6px' },
  promptPreview: { display: 'block', width: '100%', padding: 0, margin: 0, background: 'none', border: 'none', textAlign: 'left', cursor: 'zoom-in', color: 'inherit', WebkitMaskImage: 'linear-gradient(180deg, #000 45%, transparent 100%)', maskImage: 'linear-gradient(180deg, #000 45%, transparent 100%)' },
  promptPreviewText: { margin: 0, fontFamily: MONO, fontSize: '12px', lineHeight: 1.5, color: '#e8dcc0', whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', maxHeight: '10.5em', overflow: 'hidden' },
  promptActions: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px 12px' },
  copyBig: { fontFamily: MONO, fontSize: '13px', letterSpacing: '1.5px', textTransform: 'uppercase', padding: '9px 18px', background: '#d9b54a', color: '#1a1208', border: 'none', borderRadius: '4px', cursor: 'pointer', boxShadow: '0 2px 8px rgba(0,0,0,0.5)', minWidth: '10.5em', transition: 'background 0.25s ease' },
  showPrompt: { fontFamily: MONO, fontSize: '12px', letterSpacing: '1.5px', textTransform: 'uppercase', padding: '8px 14px', background: 'rgba(180,140,255,0.1)', color: '#cdb6ff', border: '1px solid rgba(180,140,255,0.55)', borderRadius: '4px', cursor: 'pointer' },
  promptMeta: { fontFamily: MONO, fontSize: '11px', color: '#7d7058', marginLeft: 'auto' },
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
  panel: { background: 'rgba(10,9,7,0.82)', border: '1px solid rgba(120,100,60,0.5)', borderRadius: '8px', padding: '20px 22px', display: 'grid', gap: '14px', alignContent: 'start', backdropFilter: 'blur(4px)' },
  step: { display: 'grid', gridTemplateColumns: '28px 1fr', gap: '10px', alignItems: 'start' },
  stepN: { width: '26px', height: '26px', borderRadius: '50%', border: '1px solid #d9b54a', color: '#d9b54a', display: 'grid', placeItems: 'center', fontFamily: MONO, fontSize: '13px' },
  stepTitle: { color: '#e8dcc0', fontSize: '16px' },
  stepText: { color: '#9a8c6c', fontSize: '14px', lineHeight: 1.5, marginTop: '2px' },
  links: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '6px 16px' },
  realGame: { display: 'grid', gap: '12px', marginTop: 'auto', paddingTop: '14px', borderTop: '1px solid rgba(240,201,90,0.25)' },
  realArt: { aspectRatio: '16 / 9', borderRadius: '6px', backgroundSize: 'cover', backgroundPosition: 'center', border: '1px solid rgba(240,210,122,0.4)', boxShadow: '0 6px 20px rgba(0,0,0,0.5)' },
  realKicker: { fontFamily: MONO, fontSize: '11px', letterSpacing: '2px', textTransform: 'uppercase', color: '#c9b582' },
  realTitle: { fontSize: '20px', color: '#f0d27a' },
  realPrompt: { fontSize: '14px', color: '#e8dcc0', fontStyle: 'italic', lineHeight: 1.45 },
  realPlay: { justifySelf: 'start', fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#120e06', background: '#d9b54a', border: 'none', borderRadius: '4px', padding: '8px 14px', cursor: 'pointer' },
  ghLink: { color: '#9d8c66', textDecoration: 'none', fontFamily: MONO, fontSize: '11px', letterSpacing: '0.5px', whiteSpace: 'nowrap' },
  docLink: { color: '#d9b54a', textDecoration: 'none', fontSize: '15px', padding: '4px 0', background: 'none', border: 'none', textAlign: 'left', cursor: 'pointer', fontFamily: SERIF },
};


/** Something on the Community page that isn't an adventure (Steam Workshop, loading a file): a slim, clearly
 *  secondary strip under the adventure cards, never styled as one. */
function SideCard({ icon, title, text, tag, onClick }: { icon: string; title: string; text: string; tag: string; onClick?: () => void }) {
  const Tag = onClick ? 'button' : 'div';
  return (
    <Tag data-card aria-disabled={onClick ? undefined : 'true'} onClick={onClick} style={{ ...sideStyles.side, cursor: onClick ? 'pointer' : 'default' }}>
      <div aria-hidden style={sideStyles.icon}>{icon}</div>
      <div style={{ display: 'grid', gap: '2px', minWidth: 0 }}>
        <div style={{ fontSize: '15px', color: '#e8d6a6' }}>{title}</div>
        <div style={{ fontSize: '12.5px', color: '#a89a78', lineHeight: 1.4 }}>{text}</div>
      </div>
      <div style={sideStyles.tag}>{tag}</div>
    </Tag>
  );
}

const sideStyles: Record<string, CSSProperties> = {
  side: { display: 'grid', gridTemplateColumns: '34px minmax(0, 1fr) auto', gap: '12px', alignItems: 'center', textAlign: 'left', padding: '10px 14px', borderRadius: '8px', border: '1px dashed rgba(120,100,60,0.65)', background: 'rgba(10,9,7,0.62)', color: '#e8dcc0', fontFamily: SERIF },
  icon: { width: '32px', height: '32px', borderRadius: '50%', display: 'grid', placeItems: 'center', fontSize: '16px', color: '#b8a472', border: '1px solid rgba(217,181,74,0.35)', background: 'rgba(217,181,74,0.06)' },
  tag: { fontFamily: MONO, fontSize: '10px', letterSpacing: '1.5px', textTransform: 'uppercase', color: '#9d8c66', whiteSpace: 'nowrap' },
};

/** Copies text: the Clipboard API where the page may use it (https, localhost), else a hidden textarea and
 *  execCommand (a game served over plain http on a LAN). Resolves true when the text reached the clipboard. */
async function copyText(text: string): Promise<boolean> {
  try { if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; } } catch { /* fall through */ }
  try {
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    const ok = document.execCommand('copy');
    ta.remove();
    return ok;
  } catch { return false; }
}

/** The window's width, kept current: phones scroll the Build page at full size instead of shrinking it. */
function useViewportWidth(): number {
  const [w, setW] = useState(() => (typeof window === 'undefined' ? 1280 : window.innerWidth));
  useEffect(() => { const on = () => setW(window.innerWidth); window.addEventListener('resize', on); return () => window.removeEventListener('resize', on); }, []);
  return w;
}

/** The agent prompt's first lines, shown on the Build page; the whole prompt opens in PromptDialog. */
const PROMPT_PREVIEW = AGENT_PROMPT.split('\n').slice(0, 6).join('\n');
const PROMPT_LINES = AGENT_PROMPT.split('\n').filter((l) => l.trim()).length;
const PROMPT_WORDS = AGENT_PROMPT.split(/\s+/).filter(Boolean).length;

/**
 * The whole agent prompt on one screen: a full-window dialog whose text is set in columns and scaled (FitBox) until it
 * fits, so it reads without scrolling on a desktop (a phone scrolls it at full size). Its own Copy button; Esc, the
 * close button or a click outside closes it, and focus goes back to the button that opened it. Tab stays inside.
 */
function PromptDialog({ onClose, copied, onCopy, narrow }: { onClose: () => void; copied: boolean; onCopy: () => void; narrow: boolean }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    box.current?.querySelector<HTMLElement>('[data-prompt-copy]')?.focus();
    return () => { opener?.focus?.(); };
  }, []);
  const onKey = (e: React.KeyboardEvent) => {
    if (e.key !== 'Tab' || !box.current) return;
    const f = Array.from(box.current.querySelectorAll<HTMLElement>('button, [href], [tabindex]:not([tabindex="-1"])'));
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  };
  return (
    <div data-prompt-backdrop style={promptStyles.backdrop} onMouseDown={(e) => { if (e.target === e.currentTarget) { playUiSound('back'); onClose(); } }}>
      <div ref={box} data-prompt-dialog role="dialog" aria-modal="true" aria-labelledby="kq-prompt-title" style={promptStyles.dialog} onKeyDown={onKey}>
        <div style={promptStyles.head}>
          <div style={{ display: 'grid', gap: '4px', flex: '1 1 260px' }}>
            <div style={{ ...promptStyles.kicker }}>❦ Generate it with your AI agent</div>
            <div id="kq-prompt-title" style={promptStyles.title}>The agent prompt</div>
          </div>
          <div style={promptStyles.meta}>{PROMPT_WORDS.toLocaleString('en')} words · paste it whole into your agent</div>
          <button data-prompt-copy style={{ ...promptStyles.copy, ...(copied ? promptStyles.copyDone : null) }} onClick={onCopy}>{copied ? 'Copied ✓' : 'Copy prompt'}</button>
          <button data-prompt-close aria-label="Close the prompt" title="Close (Esc)" style={promptStyles.close} onClick={onClose}>✕</button>
        </div>
        <span aria-live="polite" style={promptStyles.sr}>{copied ? 'Prompt copied to the clipboard' : ''}</span>
        <FitBox min={narrow ? 1 : 0.5} max={2}>
          <pre data-prompt-full tabIndex={0} aria-label="The full agent prompt" style={{ ...promptStyles.text, columnWidth: narrow ? 'auto' : '58ch' }}>{AGENT_PROMPT}</pre>
        </FitBox>
      </div>
    </div>
  );
}

const promptStyles: Record<string, CSSProperties> = {
  backdrop: { position: 'fixed', inset: 0, zIndex: 40, background: 'rgba(5,5,4,0.78)', backdropFilter: 'blur(3px)', display: 'flex', padding: 'clamp(8px, 2.2vh, 28px) max(8px, 2vw)', boxSizing: 'border-box' },
  dialog: { flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 'clamp(10px, 1.6vh, 18px)', boxSizing: 'border-box', padding: 'clamp(14px, 2.2vh, 26px) clamp(14px, 1.8vw, 30px)', borderRadius: '10px', border: '1px solid #c3a8d655', borderTop: '2px solid #c3a8d6', background: 'linear-gradient(180deg, #c3a8d61f 0%, rgba(10,9,7,0.97) 140px, rgba(10,9,7,0.97) 100%)', boxShadow: '0 20px 60px rgba(0,0,0,0.7), 0 0 30px #c3a8d61a', color: '#e8dcc0' },
  head: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '10px 18px' },
  kicker: { fontFamily: MONO, fontSize: 'clamp(11px, 0.7vw, 15px)', letterSpacing: '3px', color: '#c3a8d6', textTransform: 'uppercase' },
  title: { fontFamily: SERIF, fontSize: 'clamp(20px, 1.8vw, 34px)', color: '#f0d27a', letterSpacing: '1px' },
  meta: { fontFamily: MONO, fontSize: 'clamp(11px, 0.75vw, 15px)', color: '#9a8c6c' },
  copy: { fontFamily: MONO, fontSize: 'clamp(13px, 0.9vw, 18px)', letterSpacing: '1.5px', textTransform: 'uppercase', padding: '0.7em 1.3em', background: '#d9b54a', color: '#1a1208', border: 'none', borderRadius: '5px', cursor: 'pointer', boxShadow: '0 2px 10px rgba(0,0,0,0.5)', minWidth: '11em' },
  copyDone: { background: '#b3c48e' },
  close: { fontFamily: MONO, fontSize: 'clamp(15px, 1vw, 20px)', width: '2.4em', height: '2.4em', display: 'grid', placeItems: 'center', background: 'rgba(10,9,7,0.6)', color: '#f0d27a', border: '1px solid rgba(217,181,74,0.5)', borderRadius: '5px', cursor: 'pointer' },
  text: { margin: 0, fontFamily: MONO, fontSize: '13px', lineHeight: 1.55, color: '#e8dcc0', whiteSpace: 'pre-wrap', overflowWrap: 'anywhere', columnGap: '36px', columnRule: '1px solid rgba(180,140,255,0.22)', outline: 'none' },
  sr: { position: 'absolute', width: '1px', height: '1px', overflow: 'hidden', clip: 'rect(0 0 0 0)', whiteSpace: 'nowrap' },
};

/** The menu doors' words grow with the window: 1x up to ~1050x620, about 2x on a 2000-wide screen (owner: at 100%
 *  zoom on a big monitor the door text was much too small). CSS zoom keeps the layout honest (it lays out at that size). */
function useDoorZoom(): number {
  const calc = () => (typeof window === 'undefined' ? 1 : Math.max(1, Math.min(2, window.innerWidth / 1050, window.innerHeight / 600)));
  const [z, setZ] = useState(calc);
  useEffect(() => { const on = () => setZ(calc()); window.addEventListener('resize', on); return () => window.removeEventListener('resize', on); }, []);
  return z;
}

/** A card's room count when metadata.rooms is missing: the views a player walks around in (not close-ups). */
function countRooms(views: { back_label?: string; id?: string }[] | undefined): number | undefined {
  const n = (views ?? []).filter((v) => !v.back_label).length;
  return n || undefined;
}

export function ScenarioLoader({ onLoad, autoLaunch }: ScenarioLoaderProps) {
  const doorZoom = useDoorZoom();
  const wideMenu = doorZoom > 1 || (typeof window !== 'undefined' && window.innerWidth >= 1000);   // a desktop: one row of up to 3 cards
  const [metas, setMetas] = useState<ScenarioMeta[]>([]);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  // which door is open: null = the three ways in; 'community' / 'build' = that page
  const [copied, setCopied] = useState(false);
  const [promptOpen, setPromptOpen] = useState(false);
  const vw = useViewportWidth();
  const narrow = vw < 700;   // a phone: the Build page scrolls at full size rather than shrinking to fit
  const copyTimer = useRef<number | undefined>(undefined);
  const copyPrompt = () => {
    void copyText(AGENT_PROMPT).then((ok) => {
      if (!ok) return;
      setCopied(true);
      window.clearTimeout(copyTimer.current);
      copyTimer.current = window.setTimeout(() => setCopied(false), 2200);
    });
  };
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [buildTab, setBuildTab] = useState('ways');
  const [section, setSection] = useState<null | 'community' | 'build'>(null);
  // metadata.status "under_construction": Play from the menu shows a short notice first (the adventure's id)
  const [notice, setNotice] = useState<string | null>(null);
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
                        audience: data.metadata?.audience,
                        credits: data.metadata?.credits,
                        tagline: data.metadata?.tagline,
                        madeNote: data.metadata?.made_note,
                        madeBy: data.metadata?.made_by,
                        author: data.metadata?.author,
                        madeStats: data.metadata?.made_stats,
                        madeStatsTitle: data.metadata?.made_stats_title,
                        showcase: !!data.metadata?.showcase,
                        tags: cardTags(data.metadata?.tags),
                        rooms: data.metadata?.rooms ?? countRooms(data.views),
                        points: typeof data.setting?.max_score === 'number' ? data.setting.max_score : undefined,
                        madePrompt: data.metadata?.made_prompt,
                        rating: data.metadata?.difficulty_rating,
                        playTime: data.metadata?.play_time ?? (data.metadata?.estimated_minutes ? `about ${data.metadata.estimated_minutes} min` : undefined),
                        cover: data.metadata?.cover ?? (data.views?.[0]?.background_file as string | undefined),
                        coverVideo: coverVideos(data.metadata?.cover_video),
                        menuAudio: data.metadata?.menu_audio,
                        menuVolume: data.metadata?.menu_audio_volume,
                        status: data.metadata?.status,
                        statusNote: data.metadata?.status_note,
                        passwords: Array.isArray(data.setting?.passwords) ? data.setting.passwords : undefined,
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

  // finished adventures before ones still being built (round 7: a stranger's first card, and the Play button that takes
  // the focus, was the unfinished flagship); the first finished Showcase adventure leads, else the first finished one
  // finished Showcase adventures, other finished ones, Showcase adventures still being built, then the rest (round 8: a
  // builder's fresh stub went in front of the flagship)
  const rank = (m: ScenarioMeta) => (underConstruction(m) ? 2 : 0) + (m.showcase ? 0 : 1);
  const sorted = metas.map((m, k) => ({ m, k })).sort((a, b) => rank(a.m) - rank(b.m) || a.k - b.k).map((x) => x.m);
  const finished = sorted.filter((m) => !underConstruction(m));
  const featured = finished.find((m) => m.showcase) ?? finished[0] ?? sorted[0];
  const others = sorted.filter((m) => m !== featured);
  // every adventure as an equal card, the featured one first (a Showcase adventure only gets a badge)
  const ordered = featured ? [featured, ...others] : metas;
  // the ★ Showcase badge only means something beside adventures that aren't (a package, later the Workshop); round 7
  const badges = metas.some((m) => !m.showcase);
  // which to start with, from the cards' own data: the first two finished adventures (their play times are on the chips)
  const starters = ordered.filter((m) => !underConstruction(m) && !m.loading && !m.error).slice(0, 2);
  // one recommendation the list under it can't make (round 9: the play times were already on the chips): the shortest
  // finished game, by its short name, how long, and "no deaths" for a young audience; only on the door
  const first = [...starters].sort((a, b) => (a.estimated_minutes ?? 999) - (b.estimated_minutes ?? 999))[0];
  const shortName = (t: string) => (/^(The|A|An) /.test(t) ? t : t.split(' ')[0]);
  const startHint = first
    ? `New here? Start with ${shortName(first.title)}${first.estimated_minutes ? `: about ${spellMinutes(first.estimated_minutes)}` : ''}${first.audience === 'young' ? ', no deaths' : ''}.`
    : 'Pick one and play.';
  // the Build page's example of a real game made from one sentence: the first adventure that shows its prompt
  const fromPrompt = ordered.find((m) => m.madePrompt && m.cover && !m.loading && !m.error);
  // The title theme (MENU_MUSIC), looping under the splash and the menu, faded in; browsers that block autoplay start
  // it on the first click or key. It is allowed past the audio gate (data-menu-audio) and stops when the menu goes
  // away. If it can't load, the showcase's metadata.menu_audio plays instead (at its menu_audio_volume).
  const fallbackAudio = useRef<{ url: string; volume: number } | null>(null);
  fallbackAudio.current = featured?.menuAudio ? { url: `/scenarios/${featured.id}/${featured.menuAudio}`, volume: featured.menuVolume ?? 0.7 } : null;
  // ♪ Sound on/off on the menu's foot (round 7: an old front end lets you turn it down): the title theme and the UI
  // sounds, remembered per browser
  const [soundOff, setSoundOff] = useState(() => { try { return localStorage.getItem(MENU_SOUND_KEY) === 'off'; } catch { return false; } });
  const themeRef = useRef<HTMLAudioElement | null>(null);
  useEffect(() => {
    setUiSoundMuted(soundOff);
    if (themeRef.current) themeRef.current.muted = soundOff;
    try { localStorage.setItem(MENU_SOUND_KEY, soundOff ? 'off' : 'on'); } catch { /* private window */ }
  }, [soundOff]);
  const [creditsOpen, setCreditsOpen] = useState(false);
  const closeCredits = () => { playUiSound('back'); setCreditsOpen(false); requestAnimationFrame(() => document.querySelector<HTMLElement>('[data-menu-credits]')?.focus()); };
  useEffect(() => {
    let menuVolume = MENU_MUSIC_VOLUME, live = true;
    const a = new Audio(MENU_MUSIC);
    themeRef.current = a;
    try { a.muted = localStorage.getItem(MENU_SOUND_KEY) === 'off'; } catch { /* private window */ }
    a.loop = true; a.volume = 0; a.dataset.menuAudio = '1';
    a.addEventListener('error', () => {
      const fb = fallbackAudio.current;
      if (!live || !fb || a.src.endsWith(fb.url)) return;
      menuVolume = fb.volume; a.src = fb.url; start();
    });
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
    // back from a game (the splash already seen) the theme comes back in about a second; the first time, slower
    const fadeMs = splashSeen ? 1000 : 2500;
    const start = () => { a.play().then(() => { fadeTo(menuVolume, fadeMs); remove(); }).catch(() => {}); };
    const remove = () => { window.removeEventListener('pointerdown', start); window.removeEventListener('keydown', start); };
    window.addEventListener('pointerdown', start); window.addEventListener('keydown', start);
    start();
    return () => { live = false; remove(); clearInterval(fade); a.pause(); a.removeAttribute('src'); a.load(); themeRef.current = null; };
  }, []);
  const play = (id: string) => { setNotice(null); enterFullscreen(); handleCardClick(id); };
  // an adventure still being built says so before it starts (direct ?play= links and opened files skip this)
  const start = (id: string) => {
    if (loadingId) return;
    if (underConstruction(metas.find((m) => m.id === id))) setNotice(id);
    else play(id);
  };
  const noticeMeta = notice ? metas.find((m) => m.id === notice) : undefined;
  // "Enter a code" on a card (setting.passwords): the password screen for that adventure (its id)
  const [codeFor, setCodeFor] = useState<string | null>(null);
  const codeMeta = codeFor ? metas.find((m) => m.id === codeFor) : undefined;
  const tryCode = async (code: string): Promise<string | null> => {
    const m = codeMeta;
    if (!m) return 'That adventure is not here any more.';
    try {
      const r = await fetch(`/scenarios/${m.id}/scenario.json`);
      const scenario = (await r.json()) as Scenario;
      const p = findPassword(scenario, code);
      if (!p) return wrongCodeLine(code, m.title);
      unloadPackage();
      enterFullscreen();
      setCodeFor(null);
      onLoad(scenario, { password: p.id });
      return null;
    } catch {
      return `${m.title} could not be loaded. Try again in a moment.`;
    }
  };
  const tryPrompt = (m: ScenarioMeta) => {
    if (!m.madePrompt) return;
    void navigator.clipboard?.writeText(`${AGENT_PROMPT}\n\nMY IDEA (skip the idea question): ${m.madePrompt}`)
      .then(() => { setCopiedId(m.id); setTimeout(() => setCopiedId(null), 1800); }).catch(() => {});
  };
  const openGuide = (id: string, anchor?: string) => window.open(`/?docs=${id}${anchor ? `#${anchor}` : ''}`, '_blank', 'noopener');
  // the splash shows once per load (coming back from a game goes straight to the doors); a click or key dismisses it
  // ?menu (the guide reader's way back) skips it too: the reader is only reached from the menu
  const [splash, setSplash] = useState<'on' | 'leaving' | 'gone'>(() => (splashSeen || new URLSearchParams(window.location.search).has('menu') ? 'gone' : 'on'));
  // the reveal plays each time the splash shows (the first load, and after Exit); a click or key during it finishes
  // it at once, and the next one begins (so a click never lands on a half-drawn screen)
  const [reveal, setReveal] = useState<'playing' | 'done'>(() => (reducedMotion() ? 'done' : 'playing'));
  const [skipped, setSkipped] = useState(false);   // the reveal was finished early by a click or key
  const [doorsIn, setDoorsIn] = useState(false);
  useEffect(() => {
    if (splash !== 'on') return;
    if (reducedMotion()) { setReveal('done'); return; }
    setReveal('playing');
    setSkipped(false);
    const t = window.setTimeout(() => setReveal('done'), REVEAL_MS);
    return () => { clearTimeout(t); clearTimeout(goTimer.current); };
  }, [splash]);
  // the typed line has finished: the prompt is fading in; the reveal is over when it has
  const goTimer = useRef<number | undefined>(undefined);
  const onTyped = () => { clearTimeout(goTimer.current); goTimer.current = window.setTimeout(() => setReveal('done'), GO_FADE_MS); };
  const leaveSplash = () => {
    if (splash !== 'on') return;
    // a browser goes full screen only on a click or key, so the splash's first one takes it (not under ?dev or ?framed)
    const q = new URLSearchParams(window.location.search);
    if (!q.has('dev') && !q.has('framed')) enterFullscreen();
    if (reveal === 'playing') { setReveal('done'); setSkipped(true); return; }
    playUiSound('begin');   // the first click or key after the reveal: the menu's first sound
    splashSeen = true;
    // the splash steps down to black, then the doors step up out of it (a palette fade, both ways)
    setSplash('leaving');
    setDoorsIn(true);
    setTimeout(() => setSplash('gone'), 300);
    setTimeout(() => setDoorsIn(false), 900);
  };
  // Exit: a desktop build closes its window here; in a browser tab, leave full screen and go back to the splash
  const exitApp = () => {
    setSection(null);
    try { window.close(); } catch { /* a tab the page didn't open stays open */ }
    if (document.fullscreenElement) void document.exitFullscreen().catch(() => {});
    splashSeen = false;
    setSplash('on');
  };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (notice || codeFor) return;   // the under-construction notice and the password screen have the keys
      if (creditsOpen) { if (e.key === 'Escape') { e.preventDefault(); closeCredits(); } return; }
      if (promptOpen) { if (e.key === 'Escape') { e.preventDefault(); playUiSound('back'); setPromptOpen(false); } return; }   // the prompt dialog has the keys
      if (splash !== 'gone') { if (splash === 'on' && !e.repeat) { e.preventDefault(); leaveSplash(); } return; }
      if (e.key === 'Escape' && section) { playUiSound('back'); setSection(null); return; }
      if (e.key !== 'Enter' || /^(BUTTON|INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement)?.tagName ?? '')) return;   // Enter in a field submits its form
      // Enter opens the adventures; on that page, Enter plays the first card (the featured Showcase adventure)
      e.preventDefault();
      if (!section) { playUiSound('open'); openSection('community'); }
      else if (section === 'community' && featured && !featured.loading && !featured.error && !loadingId) { playUiSound('select'); start(featured.id); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  // Keyboard focus follows what is on screen: the doors and the foot are inert while the splash, a page or a notice
  // covers them (Tab never walks through hidden doors); the splash's end focuses the Play door; a page opening focuses
  // its first control (the first card's Play, or the open Build tab), and closing it focuses the door it came from. The
  // hover tick is held for a moment, so a focus the menu moves itself doesn't tick over the open/back sound.
  const lastDoor = useRef<'community' | 'build'>('community');
  const openSection = (sec: 'community' | 'build') => { lastDoor.current = sec; setSection(sec); };
  const prevFocusState = useRef<{ section: typeof section; splash: typeof splash } | null>(null);
  useEffect(() => {
    const prev = prevFocusState.current;
    prevFocusState.current = { section, splash };
    if (splash !== 'gone' || notice) return;
    const focus = (sel: string[]) => requestAnimationFrame(() => {
      for (const q of sel) {
        const el = document.querySelector<HTMLElement>(q);
        if (el && !(el as HTMLButtonElement).disabled) { holdUiHover(400); el.focus({ preventScroll: true }); return; }
      }
    });
    if (section && section !== prev?.section) {
      focus(section === 'community'
        ? ['[data-menu-page="community"] [data-play-community]:not(:disabled)', '[data-menu-page="community"] [data-menu-back]']
        : ['[data-menu-page="build"] [role="tab"][aria-selected="true"]', '[data-menu-page="build"] [data-menu-back]']);
    } else if (!section && (prev === null || prev.section || prev.splash !== 'gone')) {
      focus([`[data-door="${prev?.section ?? lastDoor.current}"]`, '[data-door="community"]']);
    }
  }, [section, splash, notice]);
  const menuCovered = !!section || splash !== 'gone' || !!notice || creditsOpen;

  // UI sounds (uiSound.ts): a tick on hovering or keyboard-focusing a control, a sound on choosing one. Delegated from
  // here, so every button, door, card, tab and link in the menu gets them without wiring each one.
  useEffect(() => { preloadUiSounds(); holdUiHover(500); }, []);
  const hovered = useRef<Element | null>(null);
  const lastMove = useRef('');
  const control = (t: EventTarget | null) => (t instanceof Element ? t.closest(UI_CONTROL) : null);
  const uiHandlers = {
    onPointerMove: (e: React.PointerEvent) => { lastMove.current = `${e.clientX},${e.clientY}`; },
    onPointerOver: (e: React.PointerEvent) => {
      const el = control(e.target);
      if (el === hovered.current) return;
      hovered.current = el;
      // the browser also sends pointerover when the page changes under a still mouse (a door opened): only a real
      // move ticks (on a move, pointerover comes at the new spot before that spot's pointermove)
      const still = `${e.clientX},${e.clientY}` === lastMove.current;
      if (el && !still && e.pointerType !== 'touch' && !el.matches('[data-splash], [disabled], [aria-disabled="true"]')) playUiHover();
    },
    onFocus: (e: React.FocusEvent) => {
      const el = control(e.target);
      if (el && el.matches(':focus-visible') && !el.matches('[data-splash]')) playUiHover();   // keyboard focus only
    },
    onClickCapture: (e: React.MouseEvent) => {
      const el = control(e.target);
      const sound = el && chooseSound((sel) => el.matches(sel));
      if (sound) playUiSound(sound);
    },
  };

  // the Build page's three panels: side by side on a desktop (so scaling to fit never folds them into a column), equal
  // heights filling the page; stacked on a narrow window
  // the Build page's header grows with a big screen too (CSS zoom lays it out at that size): 1x to 1500 wide, 1.6x at 2400
  const headZoom = Math.max(1, Math.min(1.6, vw / 1500));
  const buildCols: CSSProperties = vw >= 900
    ? { ...styles.threeCol, gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', alignItems: 'stretch', flex: 1 }
    : { ...styles.threeCol, alignItems: 'stretch' };
  const bg = (art: { file: string; fallback: string }) => `url(${art.file}), ${art.fallback}`;
  return (
    <div style={styles.screen} data-title-screen {...uiHandlers}>
      <style>{'@keyframes kq-title-sweep { 0%, 100% { background-position: 100% 0; } 50% { background-position: 0% 0; } } @keyframes kq-door-breathe { 0%, 100% { transform: scale(1.02); } 50% { transform: scale(1.06); } } @keyframes kq-door-hover { 0%, 100% { transform: scale(1.03) translate(0, 0); } 50% { transform: scale(1.075) translate(-0.5%, -0.7%); } } @keyframes kq-sheen { 0% { transform: translateX(-130%) skewX(-18deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(230%) skewX(-18deg); opacity: 0; } } @keyframes kq-mote { 0% { transform: translate(0, 0) scale(0.5); opacity: 0; } 12% { opacity: 1; } 70% { opacity: 0.85; } 100% { transform: translate(var(--dx), -78vh) scale(1.1); opacity: 0; } } @keyframes kq-mote-twinkle { 0%, 100% { filter: brightness(1); } 50% { filter: brightness(1.8); } } @keyframes kq-splash-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.35; } } @keyframes kq-go-glow { 0%, 100% { box-shadow: 0 0 0 rgba(240,210,122,0); } 50% { box-shadow: 0 0 18px rgba(240,210,122,0.55); } } [data-door] { transition: flex 0.45s ease, border-color 0.3s ease, box-shadow 0.5s ease, transform 0.45s ease !important; } [data-door]:hover, [data-door]:focus-visible { border-color: #f0d27a !important; outline: none; box-shadow: 0 0 0 1px rgba(240,210,122,0.5), 0 10px 50px rgba(0,0,0,0.6), 0 0 46px rgba(217,181,74,0.22), inset 0 0 80px rgba(240,210,122,0.07); transform: translateY(-3px); } [data-door]:hover [data-door-art], [data-door]:focus-visible [data-door-art] { filter: brightness(1.04) saturate(1.08) !important; animation: kq-door-hover 7s ease-in-out infinite !important; } [data-door="community"] [data-door-art] { animation: kq-door-breathe 12s ease-in-out infinite; } [data-door] [data-door-art] { transform: scale(1.02); } [data-door-sheen] { position: absolute; top: 0; bottom: 0; left: 0; width: 45%; pointer-events: none; opacity: 0; background: linear-gradient(90deg, rgba(255,240,190,0) 0%, rgba(255,240,190,0.16) 50%, rgba(255,240,190,0) 100%); mix-blend-mode: screen; } [data-door]:hover [data-door-sheen], [data-door]:focus-visible [data-door-sheen] { animation: kq-sheen 1.5s ease-out 0.05s 1 both; } [data-door-motes] { position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.8s ease; overflow: hidden; -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 30%, transparent 52%); mask-image: linear-gradient(180deg, #000 0%, #000 30%, transparent 52%); } [data-door]:hover [data-door-motes], [data-door]:focus-visible [data-door-motes] { opacity: 1; } [data-door-motes] span { position: absolute; bottom: -8px; left: var(--x); width: var(--s); height: var(--s); border-radius: 50%; background: radial-gradient(circle, #fffbe6 0%, #f0d27a 45%, rgba(240,210,122,0) 72%); box-shadow: 0 0 8px rgba(240,210,122,0.9); mix-blend-mode: screen; animation: kq-mote var(--d) linear var(--delay) infinite, kq-mote-twinkle 1.7s ease-in-out infinite; animation-play-state: paused; } [data-door]:hover [data-door-motes] span, [data-door]:focus-visible [data-door-motes] span { animation-play-state: running; } [data-door] [data-door-name] { transition: text-shadow 0.5s ease, letter-spacing 0.6s ease; } [data-door]:hover [data-door-name], [data-door]:focus-visible [data-door-name] { text-shadow: 0 2px 16px rgba(0,0,0,0.8), 0 0 24px rgba(240,210,122,0.45); letter-spacing: 4px !important; } [data-door]:hover [data-door-go], [data-door]:focus-visible [data-door-go] { animation: kq-go-glow 2.2s ease-in-out infinite; background: #f0d27a !important; } [data-card]:hover { border-color: #f0d27a !important; } [data-doc-link]:hover, [data-doc-link]:focus-visible { color: #f0d27a !important; text-decoration: underline !important; outline: none; } @media (max-width: 900px) { [data-doors] { flex-direction: column !important; overflow-y: auto; } [data-door] { min-height: 340px; flex: none !important; } [data-door="build"] { min-height: 400px; } [data-door]:hover { transform: none; } [data-menu-foot] { padding-top: 10px !important; } } @media (max-width: 600px) { [data-title-rule] { display: none; } [data-title-name] { font-size: clamp(18px, 7cqi, 40px) !important; } [data-door-name] { font-size: 21px !important; } } @media (prefers-reduced-motion: reduce) { [data-door-art], [data-title-name], [data-door-sheen], [data-door-motes] span, [data-door-go], [data-splash-go] { animation: none !important; transition: none !important; } [data-door]:hover { transform: none; } }'}</style>
      <style>{ADVENTURE_CARD_CSS}</style>
      <style>{SPLASH_CSS}</style>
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

      {/* Three ways in. Each opens onto as much as it needs. */}
      <div data-doors data-palette-in={doorsIn ? 'late' : undefined} style={styles.doors} inert={menuCovered} aria-hidden={menuCovered || undefined}>
        <button data-door="community" style={styles.door} onClick={() => openSection('community')}>
          <div data-door-art style={{ ...styles.doorArt, backgroundImage: bg(ART.community) }} />
          <div style={styles.doorShade} />
          <DoorLife />
          <div data-door-text style={{ ...styles.doorText, zoom: doorZoom } as CSSProperties}>
            <div style={styles.doorKicker}>I'm here to play</div>
            <div data-door-name style={styles.doorName}>Play an adventure</div>
            <div style={styles.doorLine}>{startHint}</div>
            <div data-door-picks style={styles.doorPicks}>
              {featured && <div data-door-showcase><AdventureChip a={featured} badge={badges} /></div>}
              {others.slice(0, 2).map((o) => <AdventureChip key={o.id} a={o} badge={badges} />)}
            </div>
            <span data-door-go style={styles.doorGo}>Choose an adventure</span>
          </div>
        </button>
        <button data-door="build" style={styles.door} onClick={() => openSection('build')}>
          <div data-door-art style={{ ...styles.doorArt, backgroundImage: bg(ART.build) }} />
          <div style={styles.doorShade} />
          <DoorLife />
          <div data-door-text style={{ ...styles.doorText, zoom: doorZoom } as CSSProperties}>
            <div style={styles.doorKicker}>I'm here to make one</div>
            <div data-door-name style={styles.doorName}>Build your own</div>
            <div data-infinite style={styles.infinite}>Every game here is made this way.</div>
            <div data-door-genres style={styles.genreChips}>
              {GENRES.map((g) => <span key={g.name} style={styles.genreChip}>{g.name}</span>)}
            </div>
            {/* the counts and the JSON + images + audio formula live on the Build page's header, not on a player's door (round 7) */}
            <div style={styles.doorLine}>Describe a game to your own AI agent and let it build it, or build it by hand with the editor and the checkers.</div>
            <span data-door-go style={styles.doorGo}>Start building</span>
          </div>
        </button>
      </div>
      <div data-menu-foot data-palette-in={doorsIn ? 'late' : undefined} style={styles.foot} inert={menuCovered} aria-hidden={menuCovered || undefined}>
        <button data-menu-exit style={styles.exit} onClick={exitApp} title="Leave Adventure Engine">⏻ Exit</button>
        <span style={{ display: 'flex', gap: '10px' }}>
          <button data-menu-sound style={styles.exit} aria-pressed={!soundOff} onClick={() => setSoundOff((v) => !v)} title="The title music and the menu's sounds">{soundOff ? '♪ Sound off' : '♪ Sound on'}</button>
          <button data-menu-credits style={styles.exit} aria-haspopup="dialog" onClick={() => setCreditsOpen(true)}>Credits</button>
        </span>
      </div>
      {creditsOpen && <MenuCredits onClose={closeCredits} />}

      {splash !== 'gone' && <Splash reveal={reveal} skipped={skipped} leaving={splash === 'leaving'} art={bg(ART.splash)} onClick={leaveSplash} onTyped={onTyped} />}

      {section === 'community' && (
        <div data-menu-page="community" data-palette-in style={styles.page} {...dropHandlers}>
          <div style={{ ...styles.pageArt, backgroundImage: bg(ART.community) }} /><div style={styles.pageShade} />
          <div style={styles.frame}>
            <div style={styles.frameHead}>
              <button data-menu-back style={styles.back} onClick={() => setSection(null)}>‹ Back</button>
              <div style={styles.frameTitle}>Play an adventure</div>
              <div style={styles.frameLead}>Every adventure made with Adventure Engine, or load an adventure file someone sent you.</div>
            </div>
            {/* phones lay the cards out readable and scroll; a desktop window still fits it all on one screen */}
            {/* the cards fill the page: laid out at a width, then scaled (up on a big screen, down on a small one) until
                they fill the height too; the width always fills */}
            <FitBox min={0.8} max={3}>
              {/* the padding keeps room under the header for a hovered card's lift (3px) and gold ring (on a phone,
                  where FitBox scrolls and so clips, it keeps them inside the scroll box) */}
              <div data-community style={{ display: 'grid', gap: '18px', flex: 1, gridTemplateRows: 'minmax(0, 1fr) auto', padding: '8px 6px 4px' }}>
                <div data-adventure-grid style={wideMenu ? { ...styles.adventureGrid, gridTemplateColumns: `repeat(${Math.min(3, Math.max(1, ordered.length))}, minmax(0, 1fr))` } : styles.adventureGrid}>
                  {ordered.map((m) => (
                    <AdventureCard key={m.id} a={m} badge={badges} busy={!!loadingId} loading={loadingId === m.id}
                      copied={copiedId === m.id} onPlay={() => start(m.id)} onTry={m.madePrompt ? () => tryPrompt(m) : undefined}
                      onCode={m.passwords?.length ? () => setCodeFor(m.id) : undefined} />
                  ))}
                </div>
                <div data-community-more style={styles.sideRow}>
                  <SideCard icon="+" title="Load an adventure file" text={pkgBusy ? `Opening ${pkgBusy}…` : 'Someone sent you an adventure? Open the file here (a .zip or a scenario.json), or drop it on this page.'} tag={pkgBusy ? 'Opening…' : 'Open file →'} onClick={() => fileRef.current?.click()} />
                </div>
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

      {codeMeta && (
        <PasswordScreen tone="menu" adventure={codeMeta.title} onTry={tryCode} onClose={() => setCodeFor(null)}
          reached={(() => { const got = new Set(loadReachedCodes(codeMeta.id)); return (codeMeta.passwords ?? []).filter((p) => got.has(p.id)); })()} />
      )}
      {noticeMeta && <ConstructionNotice a={noticeMeta} onPlay={() => { playUiSound('select'); play(noticeMeta.id); }} onBack={() => { playUiSound('back'); setNotice(null); }} />}

      {section === 'build' && (
        <div data-menu-page="build" data-palette-in style={styles.page}>
          <div style={{ ...styles.pageArt, backgroundImage: bg(ART.build) }} /><div style={styles.pageShade} />
          <div style={styles.frame}>
            <div style={{ ...styles.frameHead, zoom: headZoom }}>
              <button data-menu-back style={styles.back} onClick={() => setSection(null)}>‹ Back</button>
              <div style={styles.frameTitle}>Build your own</div>
              <div data-build-formula style={styles.headFormula} aria-label="scenario.json plus images plus audio equals a whole adventure">
                <span style={styles.bigChip}>scenario.json</span><span style={styles.plus}>+</span>
                <span style={styles.bigChip}>images</span><span style={styles.plus}>+</span>
                <span style={styles.bigChip}>audio</span>
                {/* "=" and its answer wrap together, never an "=" left alone at a line's end (a phone) */}
                <span style={{ whiteSpace: 'nowrap' }}><span style={styles.plus}>=</span> <span style={{ color: '#f0d27a' }}>a whole adventure</span></span>
              </div>
            </div>
            <div data-build-tabs style={{ ...styles.tabs, zoom: headZoom }} role="tablist">
              {BUILD_TABS.map((t) => (
                <button key={t.id} role="tab" aria-selected={buildTab === t.id} data-build-tab={t.id} onClick={() => setBuildTab(t.id)}
                  style={{ ...styles.tab, borderColor: 'transparent', borderTop: '2px solid transparent', background: 'transparent', textShadow: 'none', ...(buildTab === t.id ? { ...styles.tabOn, color: t.color, borderColor: `${t.color}88`, borderTop: `2px solid ${t.color}`, textShadow: `0 0 12px ${t.color}55` } : null) }}>
                  <span style={{ color: t.color, marginRight: '8px', opacity: buildTab === t.id ? 1 : 0.6 }}>{t.glyph}</span>{t.label}{'start' in t && t.start && <span data-start-here style={styles.startHere}>Start here</span>}</button>
              ))}
              <div data-build-numbers style={styles.headNumbers}>
                {BUILD_NUMBERS.map((x, k) => (
                  <div key={x.label} style={styles.headNumber}><div style={{ ...styles.headNumberN, color: NUMBER_COLORS[k], textShadow: `0 0 14px ${NUMBER_COLORS[k]}59` }}>{x.n}</div><div style={styles.numberL}>{vw < 2400 ? (x.short ?? x.label) : x.label}</div></div>
                ))}
              </div>
            </div>
            {/* each tab fills the screen: laid out, then scaled up (or down) until it fills the height; a phone scrolls */}
            {/* body text (14 px) never under 13 px nor over about 20 px: below that a laptop tab scrolls instead of shrinking
                to fine print, above it a big screen leaves the panels taller rather than billboard type (round 7) */}
            <FitBox key={buildTab} max={narrow ? 1 : 1.45} min={narrow ? 1 : 0.93}>
              {buildTab === 'make' && <BuildMatrix />}
              {buildTab === 'see' && <SeeItInAction />}
              {buildTab === 'ways' && (
                <div data-build-routes style={buildCols}>
                  <div data-route="agent" style={{ ...styles.panel, ...accentPanel(ACCENT.violet) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.violet) }}>❦ Generate it with your AI agent</div>
                    <div style={styles.routeTitle}>Start from one sentence</div>
                    <div style={styles.stepText}>Copy the prompt below into a coding agent. It asks you a few questions, designs the puzzles, writes the JSON and the art prompts, and runs the validator and the soft-lock search on its own work. {fromPrompt ? `${fromPrompt.title} began this way: one sentence (shown with it here), and a playable draft a few minutes later. Making it good took a person several rounds of notes.` : 'Making it good still takes a person: you play it and say what feels off.'}</div>
                    {/* the prompt, collapsed: its first lines (a click opens it whole) and a big Copy button */}
                    <div data-agent-prompt-box style={styles.promptBox}>
                      <button data-agent-prompt data-show-prompt-preview aria-label="Show the full prompt" title="Show the full prompt" style={styles.promptPreview} onClick={() => setPromptOpen(true)}>
                        <pre style={styles.promptPreviewText}>{PROMPT_PREVIEW}</pre>
                      </button>
                      <div style={styles.promptActions}>
                        <button data-copy-prompt style={{ ...styles.copyBig, ...(copied ? { background: ACCENT.green } : null) }} onClick={copyPrompt}>{copied ? 'Copied ✓' : 'Copy prompt'}</button>
                        <button data-show-prompt style={styles.showPrompt} aria-haspopup="dialog" onClick={() => setPromptOpen(true)}>Show full prompt ⤢</button>
                        <span style={styles.promptMeta}>{PROMPT_LINES} lines · {PROMPT_WORDS.toLocaleString('en')} words</span>
                        <span aria-live="polite" style={promptStyles.sr}>{copied && !promptOpen ? 'Prompt copied to the clipboard' : ''}</span>
                      </div>
                    </div>
                    <div style={styles.stepText}>Paste it into any coding agent that can run commands (Claude Code, for example). It interviews you, plans the story, builds and checks the game, then takes you through the pictures and the voices one at a time.</div>
                    <div data-build-bring style={styles.stepText}><b style={{ color: '#f0e2b8', fontWeight: 'normal' }}>What you bring:</b> the taste, and the pictures (about 20 to 25 for one room; Gemini is enough). For voices, an ElevenLabs account. Until then it plays on drawn stand-ins and text.</div>
                    <a data-doc-link style={styles.docLink} href={GH('.claude/skills/scenario-builder/SKILL.md')} target="_blank" rel="noopener">The agent guide →</a>
                  </div>
                  <div data-route="hand" style={{ ...styles.panel, ...accentPanel(ACCENT.teal) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.teal) }}>✦ Build it by hand</div>
                    <div style={styles.routeTitle}>Write it yourself</div>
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
                    {import.meta.env.DEV && <NewAdventure />}
                    <a data-doc-link style={styles.docLink} href={GH('ADVENTURE_BUILDER.md')} target="_blank" rel="noopener">The builder's guide →</a>
                  </div>
                  <div style={{ ...styles.panel, ...accentPanel(ACCENT.gold), gap: '10px', containerType: 'inline-size' }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.gold) }}>✧ The whole idea, in one interaction</div>
                    {/* sized to the panel so the JSON keeps its shape (wrapped JSON reads badly) */}
                    <pre data-build-example style={{ ...styles.code, fontSize: 'clamp(9px, 2.45cqi, 13px)' }}>{JSON_EXAMPLE}</pre>
                    <div style={styles.stepText}>Use the rope on the gap: say a line, remember it happened, show the bridge. Every puzzle, door and death in an adventure is built this way.</div>
                    {fromPrompt && (
                      <div data-build-real style={styles.realGame}>
                        <div style={{ ...styles.realArt, backgroundImage: `url("${resolveAsset(fromPrompt.id, fromPrompt.cover!)}")` }} />
                        <div style={{ display: 'grid', gap: '6px', alignContent: 'start' }}>
                          <div style={styles.realKicker}>A real one, from one sentence</div>
                          <div style={styles.realTitle}>{fromPrompt.title}</div>
                          <div style={styles.realPrompt}>“{fromPrompt.madePrompt}”</div>
                          {/* play it, then see what it is made of: its one JSON file and its folder (a builder's first question) */}
                          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px 14px' }}>
                            <button data-build-real-play style={styles.realPlay} onClick={() => start(fromPrompt.id)}>▶ Play it</button>
                            <a data-doc-link data-build-real-json style={styles.ghLink} href={GH(`scenarios/${fromPrompt.id}/scenario.json`)} target="_blank" rel="noopener">its scenario.json ↗</a>
                            <a data-doc-link data-build-real-folder style={styles.ghLink} href={`${REPO}/tree/main/scenarios/${fromPrompt.id}`} target="_blank" rel="noopener">its folder ↗</a>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              )}
              {buildTab === 'guides' && (
                <div data-build-guides style={{ ...buildCols, alignItems: 'start' }}>
                  {/* the guides stacked in the first column, the tools in the other two (round 8: one long column beside two short) */}
                  <div style={{ display: 'grid', gap: '16px', alignContent: 'start' }}>
                  <div data-guides="human" style={{ ...styles.panel, ...accentPanel(ACCENT.teal) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.teal) }}>✦ Guides for people</div>
                    {HUMAN_GUIDES.map((g) => (
                      <div key={g.title} style={styles.guide}>
                        <button data-doc-link data-read-here={g.doc} style={styles.docLink} onClick={() => openGuide(g.doc, (g as { anchor?: string }).anchor)}>{g.title} →</button>
                        <div style={styles.stepText}>{g.text} <a data-doc-link data-github style={styles.ghLink} href={GH(g.path)} target="_blank" rel="noopener">on GitHub ↗</a></div>
                      </div>
                    ))}
                  </div>
                  <div data-guides="ai" style={{ ...styles.panel, ...accentPanel(ACCENT.violet) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.violet) }}>❦ Guides for AI agents</div>
                    {AI_GUIDES.map((g) => (
                      <div key={g.title} style={styles.guide}>
                        <button data-doc-link data-read-here={g.doc} style={styles.docLink} onClick={() => openGuide(g.doc, (g as { anchor?: string }).anchor)}>{g.title} →</button>
                        <div style={styles.stepText}>{g.text} <a data-doc-link data-github style={styles.ghLink} href={GH(g.path)} target="_blank" rel="noopener">on GitHub ↗</a></div>
                      </div>
                    ))}
                  </div>
                  </div>
                  <div style={{ ...styles.panel, ...accentPanel(ACCENT.green) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.green) }}>❀ Tools</div>
                    {/* each tool says what it does, like the guides beside it (round 15: a column of bare links read unfinished) */}
                    <div data-tool="editor" style={styles.guide}>
                      <a data-doc-link style={styles.docLink} href="/editor.html" target="_blank" rel="noopener">Visual editor →</a>
                      <div style={styles.stepText}>Drag hotspots onto your painting, draw the floor your hero walks on, line up sprites and their shadows.</div>
                    </div>
                    <div data-tool="open" style={styles.guide}>
                      <button data-doc-link style={styles.docLink} onClick={() => fileRef.current?.click()}>Load an adventure file →</button>
                      <div style={styles.stepText}>Open a scenario.json or a package (.zip) and play it here, as a player will.</div>
                    </div>
                    <div data-tool="repo" style={styles.guide}>
                      <a data-doc-link style={styles.docLink} href={REPO} target="_blank" rel="noopener">Adventure Engine on GitHub ↗</a>
                      <div style={styles.stepText}>The engine, the tools and all three showcase adventures with their build scripts. Free.</div>
                    </div>
                  </div>
                  <div data-tools-cli style={{ ...styles.panel, ...accentPanel(ACCENT.gold) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.gold) }}>✧ On the command line</div>
                    {/* the command-line tools a builder reaches for most (round 8: the tab read empty beside the guides) */}
                    {CLI_TOOLS.map((t) => (
                      <div key={t.cmd} data-tool={t.id} style={styles.guide}>
                        <a data-doc-link style={styles.docLink} href={GH(t.path)} target="_blank" rel="noopener">{t.title} ↗</a>
                        <div style={styles.stepText}>{t.text} <code style={{ display: 'block', marginTop: '3px', fontFamily: MONO, fontSize: '12px', color: '#cdbf9c' }}>{t.cmd}</code></div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </FitBox>
          </div>
          {promptOpen && <PromptDialog narrow={narrow} copied={copied} onCopy={copyPrompt} onClose={() => setPromptOpen(false)} />}
        </div>
      )}
    </div>
  );
}

/** The menu's own credits (each adventure's are in its card's About): a small panel in the menu's gold and wood. */
function MenuCredits({ onClose }: { onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { closeRef.current?.focus(); }, []);
  const rows: [string, string][] = [
    ['Adventure Engine', 'A free, open-source engine for point-and-click adventures in the manner of the early-90s classics, built by AI agents with a person directing them.'],
    ['The gallery painting', 'Made by the project\'s maker in Gemini, then edited to hang our three games on its walls.'],
    ['Title theme', '"Invitation to Adventure", by the project\'s maker.'],
    ['Menu sounds', 'Made in code: no recordings.'],
    ['Built with', 'React, Vite, TypeScript, fflate and marked.'],
    ['The adventures', 'Each one\'s pictures, voices and music are credited under About on its card.'],
  ];
  return (
    <div data-menu-credits-panel role="dialog" aria-modal="true" aria-label="Credits" style={creditStyles.back} onClick={onClose}>
      <div style={creditStyles.box} onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={creditStyles.title}>Credits</div>
          <button ref={closeRef} data-menu-credits-close aria-label="Close" style={creditStyles.close} onClick={onClose}>✕</button>
        </div>
        {rows.map(([k, v]) => (
          <div key={k} style={{ display: 'grid', gap: '2px' }}>
            <div style={creditStyles.key}>{k}</div>
            <div style={creditStyles.val}>{v}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
const creditStyles: Record<string, CSSProperties> = {
  back: { position: 'fixed', inset: 0, zIndex: 40, display: 'grid', placeItems: 'center', padding: '16px', background: 'rgba(0,0,0,0.72)' },
  box: { width: 'min(520px, 100%)', maxHeight: '100%', overflowY: 'auto', display: 'grid', gap: '12px', padding: '18px 22px 22px',
    background: 'linear-gradient(180deg, #1a150b, #0a0907)', border: '1px solid rgba(217,181,74,0.55)', borderTop: '2px solid #f0d27a', borderRadius: '8px', boxShadow: '0 20px 60px rgba(0,0,0,0.7)' },
  title: { flex: 1, fontFamily: SERIF, fontSize: '24px', letterSpacing: '4px', textTransform: 'uppercase', color: '#f0d27a' },
  close: { background: 'transparent', border: '1px solid rgba(217,181,74,0.5)', color: '#f0d27a', borderRadius: '4px', width: '28px', height: '28px', cursor: 'pointer' },
  key: { fontFamily: MONO, fontSize: '11px', letterSpacing: '2px', textTransform: 'uppercase', color: '#c9b582' },
  val: { fontFamily: SERIF, fontSize: '15px', color: '#e8dcc0', lineHeight: 1.45 },
};

/** A scenario id from a title: "The Haunted Lighthouse" → "the-haunted-lighthouse" (the dev server's rule: 2-48 of a-z,
 *  0-9 and hyphens, starting with a letter or digit). */
export function slugify(title: string): string {
  return title.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 48).replace(/-+$/, '');
}
const ID_RULE = /^[a-z0-9][a-z0-9-]{1,47}$/;

/**
 * "Start a new adventure" on the Build page, dev server only (`import.meta.env.DEV`; a production build has neither
 * this nor the route): a title and an id, and Create posts them to the dev server's /__editor/new-scenario
 * (client/vite.config.ts), which runs tools/new-scenario.mjs: a one-room adventure that already validates and can be
 * won, in scenarios/<id>/ with its manifest entry. It answers with the Play and Editor links shown here.
 */
const dir = (m: { folder: string }) => m.folder.replace(/\/$/, '');
function NewAdventure() {
  const [title, setTitle] = useState('');
  const [id, setId] = useState('');
  const [idTouched, setIdTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // plain: the JSON alone, to edit by hand; showcase: the generator, make.py and stand-ins the agent prompt scaffolds
  const [template, setTemplate] = useState<'plain' | 'showcase'>('showcase');
  // the showcase scaffold's questions (the agent prompt's step 3); blank ones keep the scaffold's defaults
  const [idea, setIdea] = useState('');
  const [hero, setHero] = useState('');
  const [pronouns, setPronouns] = useState<'they' | 'he' | 'she'>('they');
  const [audience, setAudience] = useState<'all' | 'young'>('all');
  const [locale, setLocale] = useState<'en-US' | 'en-GB'>('en-US');
  const [made, setMade] = useState<{ id: string; play: string; editor: string; folder: string; template?: string } | null>(null);
  const shownId = idTouched ? id : slugify(title);
  const idOk = ID_RULE.test(shownId);
  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setError(null); setMade(null);
    if (!title.trim()) { setError('Give it a title first.'); return; }
    if (!idOk) { setError('The id is 2-48 of a-z, 0-9 and hyphens, starting with a letter or digit.'); return; }
    setBusy(true);
    try {
      const r = await fetch('/__editor/new-scenario', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id: shownId, title: title.trim(), template,
        ...(template === 'showcase' ? { pronouns, audience, locale, ...(idea.trim() ? { prompt: idea.trim() } : null), ...(hero.trim() ? { hero: hero.trim() } : null) } : null) }) });
      const body = await r.json().catch(() => ({}));
      if (r.ok) { setMade(body); setTitle(''); setId(''); setIdTouched(false); }
      else if (r.status === 409) setError(`There is already an adventure called "${shownId}" (scenarios/${shownId}/). Pick another id.`);
      else if (r.status === 400) setError(`The dev server refused that: ${body.error ?? 'bad id or title'}.`);
      else if (r.status === 404) setError('This server has no new-adventure route. Run the dev server (cd client && npm run dev).');
      else setError(`It didn't work (${r.status}): ${body.error ?? r.statusText}`);
    } catch (err) {
      setError(`The dev server didn't answer: ${String(err)}`);
    } finally {
      setBusy(false);
    }
  };
  return (
    <form data-new-adventure onSubmit={create} style={newStyles.box} aria-labelledby="new-adventure-head">
      <div id="new-adventure-head" style={newStyles.head}>✦ Start a new adventure <span style={newStyles.dev}>dev server</span></div>
      <div style={newStyles.row}>
        <label style={{ ...newStyles.label, flex: '1.4 1 170px' }}>Title
          <input data-new-title style={newStyles.input} value={title} maxLength={80} placeholder="The Lighthouse" disabled={busy}
            onChange={(e) => setTitle(e.target.value)} />
        </label>
        <label style={newStyles.label}>Id (its folder)
          <input data-new-id style={{ ...newStyles.input, fontFamily: MONO, ...(shownId && !idOk ? { borderColor: '#ff6b6b' } : null) }} value={shownId} maxLength={48}
            placeholder="the-lighthouse" disabled={busy} aria-invalid={!!shownId && !idOk} spellCheck={false}
            onChange={(e) => { setIdTouched(true); setId(e.target.value.toLowerCase()); }} />
        </label>
        <label style={{ ...newStyles.label, flex: '0 1 auto' }}>Start from
          <select data-new-template style={newStyles.select} value={template} disabled={busy} onChange={(e) => setTemplate(e.target.value as 'plain' | 'showcase')}>
            <option value="showcase">A generator script (recommended)</option>
            <option value="plain">One JSON file (by hand)</option>
          </select>
        </label>
        <button data-new-create type="submit" style={{ ...newStyles.create, ...(busy ? { opacity: 0.6, cursor: 'wait' } : null) }} disabled={busy}>{busy ? 'Creating…' : 'Create'}</button>
      </div>
      {template === 'showcase' && (
        <div data-new-showcase style={newStyles.row}>
          <label style={{ ...newStyles.label, flex: '2 1 260px' }}>Your idea, in one line
            <input data-new-idea style={newStyles.input} value={idea} maxLength={400} placeholder="Escape a lighthouse before the storm reaches it" disabled={busy} onChange={(e) => setIdea(e.target.value)} />
          </label>
          <label style={{ ...newStyles.label, flex: '1.4 1 200px' }}>The hero
            <input data-new-hero style={newStyles.input} value={hero} maxLength={120} placeholder="a lighthouse keeper's daughter, twelve" disabled={busy} onChange={(e) => setHero(e.target.value)} />
          </label>
          <label style={{ ...newStyles.label, flex: '0 1 auto' }}>Pronouns
            <select data-new-pronouns style={newStyles.select} value={pronouns} disabled={busy} onChange={(e) => setPronouns(e.target.value as 'they' | 'he' | 'she')}>
              <option value="they">they</option><option value="she">she</option><option value="he">he</option>
            </select>
          </label>
          <label style={{ ...newStyles.label, flex: '0 1 auto' }}>For
            <select data-new-audience style={newStyles.select} value={audience} disabled={busy} onChange={(e) => setAudience(e.target.value as 'all' | 'young')}>
              <option value="all">everyone</option><option value="young">kids (no deaths)</option>
            </select>
          </label>
          <label style={{ ...newStyles.label, flex: '0 1 auto' }}>Spelling
            <select data-new-locale style={newStyles.select} value={locale} disabled={busy} onChange={(e) => setLocale(e.target.value as 'en-US' | 'en-GB')}>
              <option value="en-US">American</option><option value="en-GB">British</option>
            </select>
          </label>
        </div>
      )}
      <div aria-live="polite">
        {error && <div data-new-error role="alert" style={newStyles.error}>{error}</div>}
        {made && (
          <div data-new-made style={newStyles.made}>
            <span>Made <code style={{ fontFamily: MONO }}>{made.folder}</code>: a one-room adventure that already validates and can be won.</span>
            <span style={{ display: 'flex', gap: '14px', flexWrap: 'wrap' }}>
              <a data-new-play data-doc-link style={styles.docLink} href={made.play}>▶ Play it →</a>
              <a data-new-editor data-doc-link style={styles.docLink} href={made.editor} target="_blank" rel="noopener">Open it in the editor ↗</a>
            </span>
            {/* what to do next, so the builder isn't left with a blank room (round 7) */}
            <ol data-new-next style={{ margin: '2px 0 0', paddingLeft: '20px', display: 'grid', gap: '2px' }}>
              {made.template === 'showcase' ? (<>
                <li>Edit <code style={{ fontFamily: MONO }}>{dir(made)}/scripts/build_scenario.py</code>: it writes scenario.json, so never edit the JSON itself.</li>
                <li>Rebuild and check: <code style={{ fontFamily: MONO }}>python3 {dir(made)}/scripts/make.py all</code> (its RUNBOOK.md lists the pictures to make).</li>
                <li>Share it: <code style={{ fontFamily: MONO }}>node tools/pack-scenario.mjs {dir(made)}</code></li>
              </>) : (<>
                <li>Change the door's lines in <code style={{ fontFamily: MONO }}>{dir(made)}/scenario.json</code> (the builder's guide's Quick Start walks through it).</li>
                <li>Drop a 16:9 painting in <code style={{ fontFamily: MONO }}>{dir(made)}/backgrounds/</code>, set the room's background_file to it, and line up the hotspots in the editor.</li>
                <li>Check it: <code style={{ fontFamily: MONO }}>node tools/validate-scenario.mjs {dir(made)}/scenario.json</code>, then share it: <code style={{ fontFamily: MONO }}>node tools/pack-scenario.mjs {dir(made)}</code></li>
              </>)}
            </ol>
          </div>
        )}
      </div>
    </form>
  );
}
const newStyles: Record<string, CSSProperties> = {
  box: { display: 'grid', gap: '8px', padding: '10px 12px', border: `1px dashed ${ACCENT.teal}88`, borderRadius: '6px', background: `${ACCENT.teal}0d` },
  head: { color: ACCENT.teal, fontSize: '15px' },
  dev: { fontFamily: MONO, fontSize: '10px', letterSpacing: '1px', textTransform: 'uppercase', color: '#7d7058', border: '1px solid #7d705888', borderRadius: '3px', padding: '1px 5px', marginLeft: '6px', verticalAlign: 'middle' },
  row: { display: 'flex', flexWrap: 'wrap', gap: '8px', alignItems: 'end' },
  label: { display: 'grid', gap: '3px', flex: '1 1 150px', color: '#9a8c6c', fontSize: '12px' },
  input: { background: 'rgba(0,0,0,0.55)', border: '1px solid rgba(120,100,60,0.6)', borderRadius: '4px', color: '#e8dcc0', padding: '6px 8px', fontSize: '14px', minWidth: 0 },
  // the native select in the inputs' dress (round 9: the browser's grey control stood out), a small gold ▾ at the right
  select: {
    appearance: 'none', WebkitAppearance: 'none', background: `rgba(0,0,0,0.55) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M0 0h10L5 6z' fill='%23d9b54a'/%3E%3C/svg%3E") no-repeat right 10px center`,
    border: `1px solid ${ACCENT.teal}88`, borderRadius: '4px', color: '#e8dcc0', padding: '6px 28px 6px 8px', fontSize: '14px', minWidth: 0, cursor: 'pointer', fontFamily: 'inherit',
  },
  create: { fontFamily: MONO, fontSize: '12px', letterSpacing: '1.5px', textTransform: 'uppercase', padding: '8px 14px', background: ACCENT.gold, color: '#1a1206', border: 'none', borderRadius: '4px', cursor: 'pointer' },
  error: { color: '#ffb4a0', fontSize: '13px', lineHeight: 1.4 },
  made: { display: 'grid', gap: '4px', color: '#d8ccae', fontSize: '13px', lineHeight: 1.4 },
};
