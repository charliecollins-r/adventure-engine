import { BuildMatrix, TOOLBOX } from './BuildMatrix';
import { SeeItInAction } from './BuildClips';
import { FitBox } from './FitBox';
import { GalleryLife } from './GalleryLife';
import { AdventureCard, ADVENTURE_CARD_CSS, ConstructionNotice, cardTags, coverFocus, coverVideos, underConstruction, type AdventureInfo } from './AdventureCard';
import { AdventureCarousel } from './AdventureCarousel';
import { useState, useEffect, useRef, useCallback, type CSSProperties } from 'react';
import type { LobbyView } from './lobbyView';
import { lobbyTogether } from './lobbyView';
import { MENU_CSS, UI, lowFx, stillPointer, tiltHandlers } from './menuStyle';
import { LobbySeats, LOBBY_SEATS_CSS, seatColour, initialOf } from './LobbySeats';
import { LobbyDock, LOBBY_DOCK_CSS } from './LobbyDock';
import { LobbyChat, LOBBY_CHAT_CSS } from './LobbyChat';
import { cleanChat, type ChatLine } from '../coop/chat';
import type { LobbyMode } from '../coop/lobby';
import { WorkshopCard, useWorkshopThumbs, WORKSHOP_CSS, WORKSHOP_SOON, WORKSHOP_NO_STEAM, WORKSHOP_PREVIEW_STEAM } from './WorkshopCard';
import { canBrowse, isWorkshopId, useWorkshop, workshopStatus, workshopTitle, type WorkshopItem } from '../workshop';
import { WorkshopBrowser, WORKSHOP_BROWSER_CSS } from './WorkshopBrowser';
import type { CardWorkshop } from './AdventureCard';
import { hasSave, lastFinish } from '../saves';
import type { Adventure } from '../engine/types';
import { enterFullscreen } from '../fullscreen';
import { openAdventureFile } from '../packageLoader';
import { adventureRef, setTelemetryPref, telemetry, telemetryPref, track } from '../telemetry';
import { resolveAsset, unloadPackage } from '../engine/assetResolver';
import { PasswordScreen, wrongCodeLine } from './PasswordScreen';
import { findPassword, loadReachedCodes } from '../engine/passwords';
import { CursorPanel, SupporterBanner, SUPPORTER_BANNER_ON, SUPPORTER_CSS } from './CursorPanel';
import { preloadUiSounds, playUiSound, playUiHover, holdUiHover, chooseSound, UI_CONTROL, setUiSoundMuted } from '../uiSound';
import { publicUrl } from '../publicUrl';
import { fetchAdventureJson } from '../adventureJson';

interface AdventureLoaderProps {
  /** Start a game; `password` (setting.passwords id): start it from that code's state. */
  onLoad: (adventure: Adventure, opts?: { password?: string; continue?: boolean }) => void;
  /**
   * Skip the menu and start an adventure straight away when the URL asks for it: ?play=<id>, or the developer
   * parameters ?dev / ?skipIntro / ?view (the first adventure in the manifest). Only on the first visit,
   * so leaving a game always lands on the menu.
   */
  autoLaunch?: boolean;
  /** The lobby (lobbyView.ts): who is seated, what the host chose. Absent: alone, with no invite (seats say "Desktop app"). */
  lobby?: LobbyView;
  /** When this changes to a new non-zero value: skip the splash and open the Play page (a Steam invite landed, or a
   *  game came back to the lobby). */
  openPlay?: number;
}

/** What a newcomer needs to know first: an adventure is data. */
const BUILD_STEPS = [
  { n: '1', title: 'Write an adventure.json', text: 'Rooms, objects, items, puzzles, dialogue and deaths, all as plain JSON. No code.' },
  { n: '2', title: 'Drop in images and audio', text: 'A painting per room, sprites, music and voices in the same folder.' },
  { n: '3', title: 'Check it, then play it', text: 'The validator catches mistakes, and the soft-lock search proves it can be finished.' },
  // how a finished game reaches anyone else (round 8's builder: nothing said how to share one)
  { n: '4', title: 'Share it', text: 'node tools/pack-adventure.mjs adventures/<id> packs the folder into one .zip. Anyone plays it with Load an adventure file, on the Play an adventure page.' },
];

/** The menu's own paintings (client/public/menu/), with a painted-looking gradient until the art is in. */
const ART = {
  community: { file: publicUrl('/menu/community.webp'), fallback: 'radial-gradient(ellipse at 30% 30%, #3a5a6a 0%, #1c2a33 45%, #0b0f12 100%)' },
  build: { file: publicUrl('/menu/build.webp'), fallback: 'radial-gradient(ellipse at 60% 40%, #6a5230 0%, #2e2416 45%, #0d0a06 100%)' },
  // the splash's own 16:9 painting (the owner's; source in client/public/menu/source/): a gallery of adventure paintings
  splash: { file: publicUrl('/menu/splash.webp'), fallback: 'radial-gradient(ellipse at 50% 45%, #4a3a22 0%, #241b10 50%, #0b0906 100%)' },
  // the splash's two parallax layers, cut from it by tools/make-menu-layers.py: the room with the telescope and books
  // painted out (plate), and the telescope and books alone (front)
  splashPlate: { file: publicUrl('/menu/splash_plate.webp'), fallback: 'radial-gradient(ellipse at 50% 45%, #4a3a22 0%, #241b10 50%, #0b0906 100%)' },
  splashFront: { file: publicUrl('/menu/splash_front.webp'), fallback: 'none' },
  // the menu's and the Play page's backdrops, blurred once by that script (the cheap path: no live blur filter)
  splashBlur: { file: publicUrl('/menu/splash_blur.webp'), fallback: 'radial-gradient(ellipse at 50% 45%, #4a3a22 0%, #241b10 50%, #0b0906 100%)' },
  communityBlur: { file: publicUrl('/menu/community_blur.webp'), fallback: 'radial-gradient(ellipse at 50% 45%, #3a2d18 0%, #1a140b 60%, #0c0a07 100%)' },
};

/** The menu's title theme (the owner's "Invitation to Adventure"), mastered by tools/make-menu-music.py to -20 LUFS
 *  and played at MENU_MUSIC_VOLUME: heard about -31 LUFS, under the UI sounds (-24 to -26). It fades out and has a
 *  short silence at its end, so <audio loop> restarts it cleanly. A showcase's metadata.menu_audio is the fallback
 *  if the theme can't load. */
export const MENU_MUSIC = publicUrl('/menu/music/invitation_to_adventure.mp3');
export const MENU_MUSIC_VOLUME = 0.28;
/** localStorage: 'off' when the menu's ♪ Sound is switched off */
export const MENU_SOUND_KEY = 'ae.menu.sound';   // keep in step with VOLUME in tools/make-menu-music.py

interface AdventureMeta extends AdventureInfo {
  description: string;
  difficulty?: string;
  estimated_minutes?: number;
  audience?: string;
  menuAudio?: string;
  menuVolume?: number;
  loading: boolean;
}

/** Only a string (an adventure from the Workshop is a stranger's file: a title that is an object would crash the menu). */
const str = (v: unknown): string | undefined => (typeof v === 'string' ? v : undefined);
const num = (v: unknown): number | undefined => (typeof v === 'number' && Number.isFinite(v) ? v : undefined);

/** A card's facts from its adventure.json (the menu reads every listed adventure's), each kept to the type it shows as. */
function metaFrom(m: AdventureMeta, data: unknown): AdventureMeta {
  const d = (data && typeof data === 'object' ? data : {}) as { metadata?: Record<string, unknown>; setting?: Record<string, unknown>; views?: unknown };
  const md = d.metadata && typeof d.metadata === 'object' ? d.metadata : {};
  const st = d.setting && typeof d.setting === 'object' ? d.setting : {};
  const views = Array.isArray(d.views) ? (d.views as { back_label?: string; id?: string; background_file?: unknown }[]).filter((v) => v && typeof v === 'object') : undefined;
  const minutes = num(md.estimated_minutes);
  const stats = Array.isArray(md.made_stats)
    ? (md.made_stats as { n?: unknown; label?: unknown }[]).filter((x) => x && (typeof x.n === 'string' || typeof x.n === 'number') && typeof x.label === 'string')
      .map((x) => ({ n: String(x.n), label: x.label as string }))
    : undefined;
  const passwords = Array.isArray(st.passwords)
    ? ((st.passwords as { id?: unknown; title?: unknown; code?: unknown }[]).filter((x) => x && typeof x.id === 'string' && typeof x.title === 'string' && typeof x.code === 'string') as { id: string; title: string; code: string }[])
    : undefined;
  return {
    ...m,
    title: str(md.title) ?? m.title,
    description: str(md.description) ?? '',
    difficulty: str(md.difficulty),
    estimated_minutes: minutes,
    audience: str(md.audience),
    credits: str(md.credits),
    tagline: str(md.tagline),
    madeNote: str(md.made_note),
    madeBy: str(md.made_by),
    author: str(md.author),
    madeStats: stats,
    madeStatsTitle: str(md.made_stats_title),
    showcase: md.showcase === true,
    highlight: str(md.highlight),
    tags: cardTags(md.tags),
    rooms: num(md.rooms) ?? str(md.rooms) ?? countRooms(views),
    points: num(st.max_score),
    secrets: Array.isArray(st.secrets) && st.secrets_reveal !== 'none' ? st.secrets.length || undefined : undefined,
    madePrompt: str(md.made_prompt),
    rating: num(md.difficulty_rating),
    playTime: str(md.play_time) ?? (minutes ? `about ${minutes} min` : undefined),
    cover: str(md.cover) ?? str(views?.[0]?.background_file),
    coverVideo: coverVideos(md.cover_video),
    coverFocus: coverFocus(md.cover_focus),
    menuAudio: str(md.menu_audio),
    menuVolume: num(md.menu_audio_volume),
    status: str(md.status),
    statusNote: str(md.status_note),
    passwords,
    loading: false,
  };
}

/** The line under the title: what this is, for the person deciding what to click. */

/** Golden motes that rise through a door while it is hovered: left %, size px, seconds, delay, sideways drift px. */
const doorTilt = tiltHandlers(5);
const MOTES = Array.from({ length: 18 }, (_, i) => {
  const r = (k: number) => ((Math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1 + 1) % 1;
  return { x: 6 + r(1) * 88, s: 2.5 + r(2) * 4, d: 4.5 + r(3) * 4, delay: -r(4) * 8, dx: (r(5) - 0.5) * 60 };
});
function DoorLife() {
  return (
    <>
      <div data-door-sheen aria-hidden="true" />
      <div data-door-glare aria-hidden="true" />
      <div data-door-motes aria-hidden="true">
        {MOTES.map((m, i) => (
          <span key={i} style={{ ['--x' as string]: `${m.x}%`, ['--s' as string]: `${m.s}px`, ['--d' as string]: `${m.d}s`, ['--delay' as string]: `${m.delay}s`, ['--dx' as string]: `${m.dx}px` } as CSSProperties} />
        ))}
      </div>
    </>
  );
}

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
const AGENT_PROMPT = `You are going to help me build a point-and-click adventure for Adventure Engine, step by step. Hold my hand: I may not be technical. You will get the foundation working fast (rooms, puzzles, the JSON, a version I can win), then review and polish it on your own against an independent review panel until it holds the guide's bars, so my first play goes on taste, not bugs; making it feel right still takes my taste and rounds of me playing it and telling you what feels off, so plan for both.

SETUP
1. Clone https://github.com/charliecollins-r/adventure-engine (branch main). In .claude/skills/adventure-builder/SKILL.md, read these first, closely: the Dark Factory (the phases and their gates, the review loop and its reviewer and fixer templates, the bars), the First-Try Checklist (its At a glance list), the Ground Rules, "Build order for a showcase" (follow it step by step), The Showcase Recipe (what every finished showcase has: the opening, the staging, the card) and Writing the Words, then docs/ART_GUIDE.md's "The House Style". Chat-only agents start from the Fast path. Keep the rest of the guide as your reference while you work. The Ground Rules are not optional. Never change the engine or the shared tools (client/, desktop/, tools/): everything you write lives in adventures/<my-adventure-id>/, which is all a package carries. If the engine can't do something, find another way with the schema, or note it under "Engine requests" in design.md and tell me. If you can start sub-agents, follow "Work in Parallel: Sub-agents Make It Fast": split the script, art, sound, docs and the review panel across agents (one owner per file) and keep checking for work that has become unblocked. Use .claude/skills/adventure-builder/examples/snowbound-observatory/ as your reference package, and adventures/halfmoon-ledge/ and adventures/follow-the-water/ as the finished quality to aim for (adventures/tilly-and-the-attic-door/ only for a game for young children).
2. Start the engine so I can play as we go: cd client && npm install && npm run dev, then tell me the exact link to open (http://localhost:5173/?play=<my-adventure-id>).
   If you can only chat (no commands, no files): say so, read the guide (.claude/skills/adventure-builder/SKILL.md on GitHub at the address above), and write adventure.json and design.md here in full; I will put them in adventures/<id>/ and run the validator and the soft-lock search for you (node tools/validate-adventure.mjs adventures/<id>/adventure.json --showcase, then node tools/softlock-search.mjs adventures/<id>/adventure.json --goal win), pasting back what they say.

INTERVIEW ME FIRST (one short question at a time, offer 2-4 suggestions for each, and accept "you pick"). Whichever way we work, before any build work or paid generation you write the full concept doc (the Dark Factory's Phase 0 template: the idea, story, opening, cast with voice candidates, every room, the puzzles and deaths, secrets, art and sound direction, a cost estimate) and wait for my explicit approval. If I say "run it on your own", ask what the doc needs in one message (theme, audience, size, hero, spelling, my spending caps, whether you may cast the voices), send me the doc, and once I approve it build and iterate without me until the hand-off report.
- The idea: a theme, a place and a goal in one line ("Escape a flooding submarine", "Find Grandma's lost cat in a haunted toy shop").
- Who plays it: everyone (gentle, no deaths) or grown-ups (scary, deaths allowed?).
- Size: four screens (about 20-40 minutes, like Halfmoon Ledge), more, or bigger (Follow the Water has fifteen). Recommend four to six; one room only for young children.
- Difficulty and tone: cosy, funny, tense, spooky.
- The hero: who they are and how they talk (lines are first person, short and a little wry).
- Spelling: British or American (it goes in --locale).
- Art: you make every picture yourself through the Gemini API (tools/advkit/imagegen.py) with my key, given to you as a network secret or an environment variable, never in chat: a four-screen game takes about 25 to 40 pictures, about $2-3. The cap is the one in the concept doc I approve. Only if I have no key (or I'd rather do it), you give me the prompts one at a time and I paste them into Gemini.
- Voices and music: you record them yourself through the ElevenLabs API (tools/advkit/voicegen.py for voices, tools/advkit/musicgen.py for music) with my key, the same way: about 0.44 credits a character for voices and 15 a second for music, within the concept doc's cap. Only if I have no key: a numbered script of lines for me to record, or text only. Room sound can be synthesised by a script, no account needed.
Then send me the concept doc (Phase 0) and wait for my approval before you build anything.

BUILD
3. Scaffold it, don't hand-write it: node tools/new-adventure.mjs <id> --title "<title>" --template showcase --audience <young|all> --prompt "<my one-line idea>" --hero "<the hero>" --pronouns <he|she|they> --locale <en-US|en-GB>, then pip install -r adventures/<id>/requirements.txt (and ffmpeg). It writes scripts/build_adventure.py (the source of truth: edit it, never adventure.json), make.py, a runbook, a route and stand-in art and sound that already walk, talk and win. Write the puzzle chain as a list in design.md first, then into build_adventure.py; every item and clue must be reachable, nothing consumed that is still needed.
4. Make it playable with the stand-ins, then run, and fix until all three are clean:
   python3 adventures/<id>/scripts/make.py check showcase   (the validator, then the showcase bar and its checklist: fix every FAIL row; only the cover video waits for the end)
   node tools/softlock-search.mjs adventures/<id>/adventure.json --goal win
   node tools/playthrough/route-check.mjs <id>
   Tell me in plain words what the checks proved. Then ask me to play it and tell you what felt off.

ART
5. The whole art list first (the guide's "The Art List" section): rooms, close-ups, every object that visibly changes, the hero and anything alive (idle, walk and talking sheets, and a pose for every deed and every death), and item icons, each a step in scripts/runbook.json with its prompt from ART_GUIDE's house-style templates (scripts/prompts/slots.json holds my theme's words). Unless I ask for painted art, everything is VGA pixel art on a 480x270 grid like a 1993 adventure: the anchor room first, drawn from text with only a pixel-size reference, then every other picture with it attached. Make them yourself with python3 adventures/<id>/scripts/make.py pictures, one at a time, and look at each at 200% before the next; a wrong picture gets a rewritten prompt, small flaws are fixed in code. After each: read it on its grid, refit every hotspot and floor to it (node tools/preview-hotspots.mjs), key and trim sprites as the guide says, and look at it in the running game. (If I chose to paste prompts myself: give me each step complete, its pictures attached in order, one copy-ready prompt, and what to do with the result.)
6. Never ship a still, silent room (Ground Rule 13): add room sound, music, footsteps, a light that breathes and at least two things that move. Credit every sound you didn't make. Open with the narrated opening and the hero speaking to camera in the room itself, and land the ending on screen (Ground Rule 15).

VOICES AND SOUND
7. Freeze the words first (the guide's script audit). Make a casting page with 2-3 candidate voices per speaker reading their real lines (the narrator is always David, no casting), and pick from it unless I said I'd choose. Then record every line with python3 adventures/<id>/scripts/make.py voices (one take per line, never retried, the payoffs first), and the music per area with tools/advkit/musicgen.py, all within the approved cap; ask me only before going over it. Install with make.py audio, then let me listen in the game.

FINISH
8. Film the card's hover loop with node tools/cover-video.mjs adventures/<id> (dev server running), then re-run python3 adventures/<id>/scripts/make.py check showcase prove --strict (every checklist row must pass), then node tools/playthrough/play.cjs <id> <out> (it must win) and tour.cjs, and look at every screenshot yourself. To share it, node tools/pack-adventure.mjs adventures/<id> makes one .zip anyone can play with Load an adventure file on the Play an adventure page. Then run the guide's review loop ("The Review Panel", with the Dark Factory's templates): independent review-only sub-agents, one fixer between rounds who never scores, a fresh panel each round, until the whole game averages 9.4 or more with no reviewer under 9, the Polish Lead's pass is 9.5 or more and the first-room panel is 9 or more for every reviewer, all on one commit; then send me the hand-off report (🟢/🔴 first, each panel's scores by round, the spend, my asks with their pictures inline). Give me a short walkthrough and tell me what to try next. The panel and the checks get it most of the way; it is done when I have played it, we have gone round on what feels off, and I say it's done.`;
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
  { title: "Builder's guide", text: 'Make an adventure from scratch, step by step. Opens at its Quick Start.', path: 'ADVENTURE_BUILDER.md', doc: 'builder', anchor: 'quick-start--your-first-adventure' },
  { title: 'Adventure reference', text: 'Every field of adventure.json.', path: 'docs/ADVENTURE_SCHEMA.md', doc: 'schema' },
  { title: 'Art guide', text: 'Painted rooms, pixel-art sprites, prompts that work.', path: 'docs/ART_GUIDE.md', doc: 'art' },
  { title: 'Placing hotspots', text: 'From painting pixels to clickable boxes.', path: 'docs/HOTSPOT_POSITIONING_GUIDE.md', doc: 'hotspots' },
];
const CLI_TOOLS = [
  { id: 'new', title: 'Start an adventure', text: 'A one-room game you can already win, to build on (the agent\'s way: the generator).', cmd: 'node tools/new-adventure.mjs <id> --template showcase', path: 'tools/new-adventure.mjs' },
  { id: 'preview', title: 'Hotspot preview', text: 'Draws every hotspot, sprite and floor on your painting.', cmd: 'node tools/preview-hotspots.mjs <adventure.json> <view>', path: 'tools/preview-hotspots.mjs' },
  { id: 'graph', title: 'Puzzle graph', text: 'Your puzzle chain as a chart.', cmd: 'node tools/puzzle-graph.mjs <adventure.json>', path: 'tools/puzzle-graph.mjs' },
  { id: 'pack', title: 'Pack to share', text: 'One .zip anyone can play.', cmd: 'node tools/pack-adventure.mjs adventures/<id>', path: 'tools/pack-adventure.mjs' },
];
const AI_GUIDES = [
  { title: 'Adventure-builder skill', text: 'Hand it to an AI agent with a theme ("a haunted lighthouse in 1890s Maine") and it writes the whole package: story, rooms, puzzles, JSON, art and audio prompts.', path: '.claude/skills/adventure-builder/SKILL.md', doc: 'agent' },
  { title: 'Validator and soft-lock search', text: 'The checks an agent runs before it calls an adventure done.', path: 'tools/README.md', doc: 'tools' },
];

/**
 * The splash's reveal, in the manner of a late-80s/early-90s adventure title screen (generic techniques only): the
 * painting comes in through a coarse block dissolve while its colours step up like a palette fade, the name is unveiled
 * left to right in steps and glows straight on the painting (no box), and the glass "Click anywhere to begin" pill
 * fades in last (no line under the title since Dec 27 2026, the owner's call). Faint scanlines fade away over it (the modern touch). The title is
 * readable within the first second (the panel review: the first second and a half used to be near black); about 3 s in
 * all; a click or key finishes it at once (the next one begins). Silent: no sound may play before the first gesture.
 * prefers-reduced-motion: no reveal at all.
 */
/** The reveal is strictly in order: the box and title, and only once the title's wipe has finished (GO_START_MS)
 *  "Click anywhere to begin" fades in from nothing over GO_FADE_MS; the reveal ends when that fade has. REVEAL_MS is
 *  only a safety net in case the prompt never reports back. */
export const REVEAL_MS = 6000;
export const GO_FADE_MS = 900;
/** the title's wipe ends at 1.0 s (0.4 s delay + 0.6 s): the prompt starts a beat after it */
const GO_START_MS = 1250;
const SPLASH_CSS = `
@property --kq-wipe { syntax: '<percentage>'; inherits: false; initial-value: 104%; }
@keyframes kq-vga-in { 0% { filter: brightness(0) saturate(0); } 45% { filter: brightness(0.38) saturate(0.3); } 100% { filter: brightness(0.78) saturate(0.95); } }
@keyframes kq-step-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes kq-go-in { from { opacity: 0; } to { opacity: 1; } }
/* "Click anywhere to begin" breathes in its glow, never in its opacity (it stays fully readable) */
@keyframes kq-go-breathe { 0%, 100% { box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 0 0 0.3em rgba(242,200,107,0.04), 0 0.5em 2em rgba(0,0,0,0.4); }
  50% { box-shadow: inset 0 1px 0 rgba(255,255,255,0.12), 0 0 0 0.55em rgba(242,200,107,0.1), 0 0 2.6em rgba(242,200,107,0.28); } }
/* Lantern Glass: the slow gold light sweep across the title (a gradient clipped to the letters) */
@keyframes kq-title-sweep { 0% { background-position: 110% 0; } 55%, 100% { background-position: -10% 0; } }
@keyframes kq-wipe { from { --kq-wipe: 0%; } to { --kq-wipe: 104%; } }
@keyframes kq-scan-out { 0% { opacity: 1; } 60% { opacity: 0.55; } 100% { opacity: 0; } }
@keyframes kq-palette-in { 0% { filter: brightness(0) saturate(0); } 40% { filter: brightness(0.35) saturate(0.3); } 100% { filter: brightness(1) saturate(1); } }
@keyframes kq-palette-out { from { filter: brightness(1) saturate(1); } to { filter: brightness(0) saturate(0); } }
/* the splash art carries an inline animation (its slow breathing): the reveal's animation replaces it while it plays,
   hence !important */
[data-splash-scan], [data-splash-dissolve] { display: none; }
[data-reveal="playing"] [data-splash-scan], [data-reveal="playing"] [data-splash-dissolve] { display: block; }
[data-reveal="playing"] [data-splash-stage] { animation: kq-vga-in 1.5s steps(8, end) both, kq-door-breathe 16s ease-in-out infinite !important; }
[data-reveal="playing"] [data-splash-box] { animation: kq-step-in 0.25s steps(4, end) 0.25s both; }
/* the name is unveiled left to right, in steps, then glows on the painting */
[data-reveal="playing"] [data-title-name] { -webkit-mask-image: linear-gradient(90deg, #000 calc(var(--kq-wipe) - 4%), transparent var(--kq-wipe)); mask-image: linear-gradient(90deg, #000 calc(var(--kq-wipe) - 4%), transparent var(--kq-wipe)); animation: kq-wipe 0.6s steps(12, end) 0.4s both; }
/* the prompt is invisible until the title is up (data-go, set GO_START_MS into the reveal), then fades in from
   nothing and starts its pulse; a click that finishes the reveal early shows it with a quick fade. data-go is set once
   and stays, so the reveal ending never restarts the fade. */
[data-splash-go] { opacity: 0; }
[data-go] [data-splash-go] { opacity: 1; animation: kq-go-in 0.9s ease-out both, kq-go-breathe 2.8s ease-in-out 0.9s infinite; }
[data-go][data-skipped] [data-splash-go] { animation: kq-go-in 0.3s ease-out both, kq-go-breathe 2.8s ease-in-out 0.3s infinite; }
[data-splash-scan] { position: absolute; inset: 0; pointer-events: none; z-index: 3; background: repeating-linear-gradient(0deg, rgba(0,0,0,0.32) 0 1px, rgba(0,0,0,0) 1px 3px); box-shadow: inset 0 0 160px rgba(0,0,0,0.6); animation: kq-scan-out 3s ease-out both; }
[data-splash-dissolve] { position: absolute; inset: 0; width: 100%; height: 100%; image-rendering: pixelated; pointer-events: none; }
[data-splash="leaving"] { animation: kq-palette-out 0.3s steps(4, end) both; }
[data-palette-in] { animation: kq-palette-in 0.45s steps(5, end) backwards; }
[data-palette-in="late"] { animation-delay: 0.3s; }
@media (prefers-reduced-motion: reduce) { [data-splash="leaving"], [data-palette-in] { animation: none !important; } }

/* Lantern Glass (Dec 22 2026): the painting as a two-layer stage. The back (the room, with the telescope and books
   painted out) and the front (the telescope and books) share one cover crop; SplashParallax moves them by --px/--py
   (-1..1: the mouse, or a slow idle drift), the front about three times as far, so the room has depth. The stage holds
   the reveal's palette fade and the slow breathing; GalleryLife's canvas rides on the back layer. */
[data-splash-stage] { position: absolute; inset: -2%; filter: brightness(0.8) saturate(0.97); animation: kq-door-breathe 16s ease-in-out infinite; }
/* the cheap path (lowFx: a software renderer or a weak machine): the painting holds still, no layer moves */
[data-lowfx] [data-splash-stage], [data-lowfx][data-reveal="playing"] [data-splash-stage] { animation: none !important; transform: scale(1.03); }
[data-lowfx][data-reveal="playing"] [data-splash-stage] { animation: kq-vga-in 1.5s steps(8, end) both !important; }
[data-lowfx] [data-title-name] { animation: none !important; background-position: 50% 0 !important; }
[data-lowfx][data-reveal="playing"] [data-title-name] { animation: kq-wipe 0.6s steps(12, end) 0.4s both !important; }
[data-splash-art], [data-splash-front] { position: absolute; inset: 0; background-size: cover; will-change: transform; }
[data-splash-art] { transform: translate3d(calc(var(--px, 0) * -0.5vw), calc(var(--py, 0) * -0.35vh), 0) scale(1.04); }
[data-splash-front] { pointer-events: none; transform: translate3d(calc(var(--px, 0) * -1.6vw), calc(var(--py, 0) * -0.9vh), 0) scale(1.06); }
/* the fine gold rules above and below the title, each with a small diamond, and four corner marks on the frame */
[data-splash-hair] { display: flex; align-items: center; justify-content: center; gap: 1.1em; width: min(36em, 70vw); color: #f2c86b; font-size: clamp(10px, 1.1vw, 18px); }
[data-splash-hair]::before, [data-splash-hair]::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, transparent, rgba(242,200,107,0.55) 30%, rgba(242,200,107,0.55) 70%, transparent); }
[data-splash-hair] b { width: 0.5em; height: 0.5em; transform: rotate(45deg); border: 1px solid #f2c86b; box-shadow: 0 0 0.6em rgba(242,200,107,0.6); }
[data-splash-corner] { position: absolute; width: clamp(28px, 3.4vw, 64px); height: clamp(28px, 3.4vw, 64px); border: 0 solid rgba(242,200,107,0.5); pointer-events: none; }
[data-splash-corner="tl"] { left: clamp(14px, 2.1vw, 40px); top: clamp(14px, 2.1vw, 40px); border-width: 1px 0 0 1px; }
[data-splash-corner="tr"] { right: clamp(14px, 2.1vw, 40px); top: clamp(14px, 2.1vw, 40px); border-width: 1px 1px 0 0; }
[data-splash-corner="bl"] { left: clamp(14px, 2.1vw, 40px); bottom: clamp(14px, 2.1vw, 40px); border-width: 0 0 1px 1px; }
[data-splash-corner="br"] { right: clamp(14px, 2.1vw, 40px); bottom: clamp(14px, 2.1vw, 40px); border-width: 0 1px 1px 0; }
/* the title: gold letters with a slow light sweeping across them (the shadow is a drop-shadow filter: a text-shadow
   would show through letters filled by background-clip) */
[data-title-name] { background: linear-gradient(100deg, #d9a24a 0%, #f6d58e 30%, #fff8e4 47%, #fffdf5 50%, #fff8e4 53%, #f6d58e 70%, #c8903d 100%);
  background-size: 260% 100%; background-position: -10% 0; -webkit-background-clip: text; background-clip: text; color: transparent !important; text-shadow: none !important;
  filter: drop-shadow(0 0.04em 0.18em rgba(0,0,0,0.7)) drop-shadow(0 0 0.3em rgba(255,190,90,0.16)); animation: kq-title-sweep 7s cubic-bezier(.45,0,.2,1) 1.2s infinite; padding: 0.04em 0.06em 0.24em; margin-bottom: -0.2em !important; }
[data-reveal="playing"] [data-title-name] { animation: kq-wipe 0.6s steps(12, end) 0.4s both, kq-title-sweep 7s cubic-bezier(.45,0,.2,1) 1.2s infinite; }
@media (prefers-reduced-motion: reduce) { [data-title-name] { animation: none !important; background-position: 50% 0; } [data-splash-stage] { animation: none !important; } }
`;

/**
 * The menu's shell (menuStyle.ts's glass and gold): the gallery painting blurred behind everything, the name and three
 * small glass pills at the top, two painted doors that lift with a gold ring, and the lobby (the Play page): seats,
 * a row of cards, the dock or the file loader. The lobby is sized in em from one font size that grows with the screen.
 */
const MENU_SHELL_CSS = `
@keyframes kq-door-breathe { 0%, 100% { transform: scale(1.02); } 50% { transform: scale(1.06); } }
@keyframes kq-door-hover { 0%, 100% { transform: scale(1.03) translate(0, 0); } 50% { transform: scale(1.075) translate(-0.5%, -0.7%); } }
@keyframes kq-sheen { 0% { transform: translateX(-130%) skewX(-18deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(230%) skewX(-18deg); opacity: 0; } }
@keyframes kq-mote { 0% { transform: translate(0, 0) scale(0.5); opacity: 0; } 12% { opacity: 1; } 70% { opacity: 0.85; } 100% { transform: translate(var(--dx), -78vh) scale(1.1); opacity: 0; } }
@keyframes kq-mote-twinkle { 0%, 100% { filter: brightness(1); } 50% { filter: brightness(1.8); } }
/* the living gallery behind the doors: a picture blurred once (tools/make-menu-layers.py), never a live blur filter,
   drifting very slowly (still under reduced motion and on the cheap path) */
@keyframes kq-bg-drift { 0%, 100% { transform: scale(1.08) translate3d(-1%, -0.6%, 0); } 50% { transform: scale(1.12) translate3d(1%, 0.6%, 0); } }
.ae-menu-bg { position: absolute; inset: -5%; background-size: cover; background-position: center; filter: saturate(1.15) brightness(0.5); transform: scale(1.08); pointer-events: none; animation: kq-bg-drift 48s ease-in-out infinite; }
[data-lowfx] .ae-menu-bg { animation: none; }
.ae-menu-shade { position: absolute; inset: 0; pointer-events: none; background: radial-gradient(120% 90% at 50% 20%, rgba(8,6,4,0.15), rgba(8,6,4,0.86)); }
.ae-menu-head { position: relative; z-index: 1; display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: clamp(14px, 3vh, 40px) clamp(16px, 3.4vw, 64px) 0; }
/* the doors' heading reads as the Play page's "‹ Choose an adventure" (owner, Dec 30 2026: one family): the same face,
   size (2.5em of the lobby's type scale), line height and shadow, with no chevron at the top level */
.ae-brand { flex: 1 0 auto; margin: 0; font-size: calc(2.5 * clamp(13px, 0.72vw + 0.42vh, 24px)); line-height: 1.02; text-shadow: 0 2px 20px rgba(0,0,0,0.5); }
@media (max-width: 760px), (max-height: 520px) { .ae-brand { font-size: calc(2 * clamp(13px, 0.72vw + 0.42vh, 24px)); } }
.ae-menu-pills { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.ae-menu-pills .ae-pill { font-size: clamp(13px, min(0.95vw, 1.7vh), 17px); }
[data-doors] { position: relative; flex: 1; min-height: 0; display: grid; grid-template-columns: 1fr 1fr; gap: clamp(14px, 2.6vw, 56px); perspective: 1600px;
  padding: clamp(14px, 3vh, 36px) clamp(16px, 3.4vw, 64px) clamp(18px, 4vh, 52px); }
/* a door: a rounded glass panel with an inset gold hairline, tilting toward the cursor (tiltHandlers: --rx/--ry) on a
   spring, with a sheen across it and a soft glare that follows the pointer (--mx) */
.ae-door { position: relative; min-width: 0; border: 0; padding: 0; margin: 0; cursor: pointer; text-align: left; color: #f6efe1; font-family: inherit; background: #0b0a08; overflow: hidden;
  border-radius: clamp(16px, 1.5vw, 28px); box-shadow: 0 0 0 1px rgba(255,235,200,0.14), 0 1.6vw 4.2vw rgba(0,0,0,0.55);
  transform: rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)); transform-style: preserve-3d;
  transition: transform 0.55s cubic-bezier(.2,1.25,.3,1), box-shadow 0.35s ease, filter 0.35s ease; }
.ae-door::after { content: ""; position: absolute; z-index: 2; inset: clamp(8px, 0.75vw, 14px); border-radius: clamp(10px, 1vw, 18px); border: 1px solid rgba(242,200,107,0.32); pointer-events: none; transition: border-color 0.35s ease; }
.ae-door:hover, .ae-door:focus-visible { transform: translateY(-6px) rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg)) translateZ(16px); outline: none;
  box-shadow: 0 0 0 1px rgba(242,200,107,0.7), 0 2.4vw 6vw rgba(0,0,0,0.6), 0 0 4vw rgba(242,180,90,0.22); transition: transform 0.18s ease-out, box-shadow 0.35s ease; }
.ae-door:focus-visible { box-shadow: 0 0 0 3px #fff1c8, 0 2.4vw 6vw rgba(0,0,0,0.6), 0 0 4vw rgba(242,180,90,0.22); }
.ae-door:hover::after, .ae-door:focus-visible::after { border-color: rgba(242,200,107,0.75); }
[data-doors]:has(.ae-door:hover) .ae-door:not(:hover) { filter: brightness(0.86); }
[data-door-glare] { position: absolute; inset: 0; z-index: 1; pointer-events: none; opacity: 0; transition: opacity 0.4s ease;
  background: radial-gradient(60% 50% at var(--mx, 50%) 20%, rgba(255,240,205,0.12), rgba(255,240,205,0) 70%); mix-blend-mode: screen; }
.ae-door:hover [data-door-glare] { opacity: 1; }
[data-door-art] { position: absolute; inset: -3%; background-size: cover; background-position: center; filter: brightness(0.86); transform: scale(1.02); transition: transform 1.2s ease, filter 0.6s ease; }
[data-door="community"] [data-door-art] { animation: kq-door-breathe 12s ease-in-out infinite; }
.ae-door:hover [data-door-art], .ae-door:focus-visible [data-door-art] { filter: brightness(1.02) saturate(1.06); animation: kq-door-hover 7s ease-in-out infinite; }
.ae-door-shade { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0) 30%, rgba(10,7,4,0.9) 100%); }
[data-door-text] { position: absolute; z-index: 1; left: 0; right: 0; bottom: 0; display: flex; flex-direction: column; align-items: flex-start; gap: clamp(6px, 1vh, 14px);
  padding: clamp(40px, 10vh, 140px) clamp(22px, 2.9vw, 56px) clamp(22px, 2.7vw, 52px); background: linear-gradient(0deg, rgba(10,7,4,0.62), rgba(10,7,4,0)); }
[data-door-name] { font-size: clamp(30px, min(3.6vw, 6.6vh), 76px); line-height: 1; text-shadow: 0 2px 22px rgba(0,0,0,0.6); }
[data-door-line] { font-size: clamp(14px, min(1.4vw, 2.5vh), 25px); color: #e9dec8; text-shadow: 0 1px 8px rgba(0,0,0,0.8); }
[data-door-go] { margin-top: 0.45em; font-size: clamp(14px, min(1.3vw, 2.3vh), 23px); pointer-events: none; }
.ae-door:hover [data-door-go].ae-ghost, .ae-door:focus-visible [data-door-go].ae-ghost { border-color: rgba(242,200,107,0.7); background: rgba(255,255,255,0.14); }
[data-door-sheen] { position: absolute; top: 0; bottom: 0; left: 0; width: 45%; pointer-events: none; opacity: 0; background: linear-gradient(90deg, rgba(255,240,190,0) 0%, rgba(255,240,190,0.14) 50%, rgba(255,240,190,0) 100%); mix-blend-mode: screen; }
.ae-door:hover [data-door-sheen], .ae-door:focus-visible [data-door-sheen] { animation: kq-sheen 1.5s ease-out 0.05s 1 both; }
[data-door-motes] { position: absolute; inset: 0; pointer-events: none; opacity: 0; transition: opacity 0.8s ease; overflow: hidden; -webkit-mask-image: linear-gradient(180deg, #000 0%, #000 30%, transparent 52%); mask-image: linear-gradient(180deg, #000 0%, #000 30%, transparent 52%); }
.ae-door:hover [data-door-motes], .ae-door:focus-visible [data-door-motes] { opacity: 1; }
[data-door-motes] span { position: absolute; bottom: -8px; left: var(--x); width: var(--s); height: var(--s); border-radius: 50%; background: radial-gradient(circle, #fffbe6 0%, #f0d27a 45%, rgba(240,210,122,0) 72%); box-shadow: 0 0 8px rgba(240,210,122,0.9); mix-blend-mode: screen; animation: kq-mote var(--d) linear var(--delay) infinite, kq-mote-twinkle 1.7s ease-in-out infinite; animation-play-state: paused; }
.ae-door:hover [data-door-motes] span, .ae-door:focus-visible [data-door-motes] span { animation-play-state: running; }
[data-doc-link]:hover, [data-doc-link]:focus-visible { color: #f0d27a !important; text-decoration: underline !important; outline: none; }

/* the lobby */
.ae-lobby { font-size: clamp(13px, 0.72vw + 0.42vh, 24px); }
.ae-lobby-frame { position: relative; height: 100%; box-sizing: border-box; display: flex; flex-direction: column; gap: clamp(12px, 2.3vh, 30px);
  padding: clamp(14px, 3vh, 40px) clamp(16px, 3.4vw, 64px) clamp(16px, 3.4vh, 44px); overflow-y: auto; overflow-x: hidden; container-type: inline-size; }
.ae-lobby-top { display: flex; align-items: center; column-gap: 1.2em; row-gap: 0.6em; flex-wrap: wrap; }
.ae-lobby-top > [data-lobby-seats] { margin-left: auto; }
.ae-lobby-top-mid { flex: 1 1 18em; min-width: 0; display: flex; justify-content: center; }
@media (max-width: 600px) { .ae-lobby-top-mid { order: 3; flex-basis: 100%; } .ae-lobby-top > [data-lobby-seats] { margin-left: 0; } }
.ae-lobby-title { margin: 0; font-size: 2.5em; line-height: 1.02; text-shadow: 0 2px 20px rgba(0,0,0,0.5); min-width: 0; }
/* the heading is the way back: the chevron leans left on hover and focus, the words warm to gold */
.ae-lobby-back { all: unset; box-sizing: border-box; display: inline-flex; align-items: baseline; gap: 0.28em; cursor: pointer; border-radius: 0.22em;
  padding: 0.02em 0.18em 0.06em 0.06em; margin-left: -0.06em; color: inherit; transition: color 0.2s ease; }
.ae-lobby-chev { display: inline-block; color: #f2c86b; font-weight: 600; transform: translateY(-0.04em); transition: transform 0.2s ease, color 0.2s ease; }
.ae-lobby-back:hover .ae-lobby-chev, .ae-lobby-back:focus-visible .ae-lobby-chev { transform: translate(-0.14em, -0.04em); color: #ffe3a0; }
.ae-lobby-back:hover .ae-lobby-name, .ae-lobby-back:focus-visible .ae-lobby-name { color: #fff1c8; }
.ae-lobby-name { transition: color 0.2s ease; overflow-wrap: anywhere; }
.ae-lobby-back:focus-visible { outline: none; box-shadow: 0 0 0 2px rgba(255,241,200,0.9); }
@media (prefers-reduced-motion: reduce) { .ae-lobby-back, .ae-lobby-chev, .ae-lobby-name { transition: none; } }
/* the row fills the page down to its foot (owner, Dec 30 2026: "the tiles need to expand to the bottom of the screen");
   capped by the row's width (the frame is a size container) so a card never grows past about 2.8 times its width on a
   squarish window, the row then centred in the height left */
.ae-lobby-cards { position: relative; flex: 1 1 auto; min-height: 24em; max-height: max(46em, 60cqw); margin-block: auto; display: grid; grid-template-columns: repeat(var(--cols, 4), minmax(0, 1fr)); grid-auto-rows: minmax(24em, 1fr); gap: 1.3em; padding-top: 0.35em; }
/* the lit shelf the cards stand on: a warm pool of light along their feet and a thin gold edge */
.ae-lobby-cards::after { content: ""; position: absolute; z-index: 0; left: -1em; right: -1em; bottom: -1.6em; height: 2.4em; pointer-events: none;
  background: radial-gradient(50% 100% at 50% 0, rgba(242,190,110,0.2), rgba(242,190,110,0) 70%), linear-gradient(90deg, transparent, rgba(242,200,107,0.28) 25%, rgba(242,200,107,0.28) 75%, transparent) top / 100% 1px no-repeat; }
.ae-lobby-cards > * { position: relative; z-index: 1; }
@media (min-width: 761px) and (min-height: 521px) { .ae-lobby-cards[data-carousel-on] { grid-template-columns: minmax(0, 3.4fr) minmax(0, 1fr); } }
/* the carousel: three cards in view, the next faded at the right edge (AdventureCarousel.tsx) */
/* the view reaches past the row (--ox to the left, 2em above, 2.6em below) so a lifted card's shadow and the chosen
   card's gold glow are never cut off by its clip; --w (resolved in the view, whose width is the row's plus --ox) stays
   the row's card width */
.ae-carousel { position: relative; min-width: 0; --g: 1.3em; --ox: 1.6em; --w: calc((100% - var(--ox) - 3 * var(--g)) / (3 + var(--peek))); }
.ae-carousel-view { position: absolute; inset: -2em 0 -2.6em calc(-1 * var(--ox)); overflow: hidden;
  -webkit-mask-image: linear-gradient(to right, #000 calc(100% - var(--w) * var(--peek) - var(--g) * 0.5), rgba(0,0,0,0.15));
  mask-image: linear-gradient(to right, #000 calc(100% - var(--w) * var(--peek) - var(--g) * 0.5), rgba(0,0,0,0.15)); }
.ae-carousel-slot { position: absolute; top: 2em; bottom: 2.6em; width: var(--w); left: calc(var(--ox) + var(--slot) * (var(--w) + var(--g)));
  display: grid; transition: left var(--turn) cubic-bezier(.3,.7,.2,1), opacity var(--turn) ease; }
.ae-carousel-slot > * { min-width: 0; min-height: 0; }
.ae-carousel-arrow { position: absolute; top: 42%; z-index: 3; width: 4em; height: 4em; margin-top: -2em; padding: 0; border-radius: 50%; display: grid; place-items: center;
  font: inherit; font-size: 1em; color: #1a1208; background: linear-gradient(180deg, #f6d68a, #e0b04f); border: none; cursor: pointer;
  box-shadow: 0 6px 22px rgba(0,0,0,0.55), 0 0 0 0.25em rgba(12,9,6,0.55); transition: transform 0.2s ease, box-shadow 0.2s ease, filter 0.2s ease; }
.ae-carousel-arrow svg { width: 1.7em; height: 1.7em; }
.ae-carousel-arrow:hover, .ae-carousel-arrow:focus-visible { transform: scale(1.08); filter: brightness(1.08); outline: none; box-shadow: 0 8px 26px rgba(0,0,0,0.6), 0 0 0 0.25em rgba(12,9,6,0.55), 0 0 0 0.45em rgba(242,200,107,0.55); }
.ae-carousel-arrow:active { transform: scale(0.97); }
.ae-carousel:has([data-made-panel]) .ae-carousel-arrow { visibility: hidden; pointer-events: none; }
.ae-carousel-prev { left: -2em; }
.ae-carousel-next { right: calc(var(--w) * var(--peek) * 0.22 - 2em); }
.ae-carousel-dots { position: absolute; left: 0; right: 0; bottom: -1.05em; display: flex; justify-content: center; gap: 0.45em; pointer-events: none; }
.ae-carousel-dots i { width: 0.42em; height: 0.42em; border-radius: 50%; background: rgba(242,200,107,0.28); transition: background-color 0.3s ease; }
.ae-carousel-dots i[data-on] { background: #f2c86b; }
@media (prefers-reduced-motion: reduce) { .ae-carousel-slot { transition: none; } }
.ae-lobby-bottom { flex: none; }
.ae-lobby-bottom:empty { display: none; }
/* with nothing under the row (playing alone: Load an adventure file is the Workshop tile's lower third), room for the
   shelf's glow, the carousel's dots and a lifted card's shadow so the page stays one screen */
.ae-lobby-frame:has(> .ae-lobby-bottom:empty) { padding-bottom: calc(clamp(16px, 3.4vh, 44px) + 1.2em); }
@media (max-width: 760px), (max-height: 520px) {
  .ae-lobby-cards { grid-template-columns: none; grid-auto-flow: column; grid-auto-columns: min(62%, 19em); grid-auto-rows: auto; min-height: min(30em, 64vh); max-height: none;
    overflow-x: auto; overscroll-behavior-x: contain; scroll-snap-type: x mandatory; scroll-padding-inline: clamp(16px, 3.4vw, 64px);
    margin-inline: calc(-1 * clamp(16px, 3.4vw, 64px)); padding: 0.35em clamp(16px, 3.4vw, 64px) 0.8em; scrollbar-width: none; }
  .ae-lobby-cards::-webkit-scrollbar { display: none; }
  .ae-lobby-cards > *, .ae-lobby-cards > [data-adventure-carousel] > * { scroll-snap-align: start; }
  .ae-lobby-title { font-size: 2em; }
  .ae-lobby-cards::after { display: none; }
}
/* a portrait phone: the dock stays at the foot while the page scrolls (a landscape phone is too short to give it up) */
@media (max-width: 760px) {
  .ae-lobby-bottom { position: sticky; bottom: 0; z-index: 3; margin-inline: calc(-1 * clamp(16px, 3.4vw, 64px)); padding: 0.6em clamp(16px, 3.4vw, 64px) 0;
    background: linear-gradient(180deg, rgba(8,6,4,0), rgba(8,6,4,0.92) 30%); }
}
@media (max-width: 760px) {
  [data-doors] { grid-template-columns: 1fr; grid-auto-rows: minmax(300px, 1fr); overflow-y: auto; perspective: none; }
  .ae-door, .ae-door:hover { transform: none; }
}
@media (hover: none), (pointer: coarse) { .ae-door:hover { transform: none; } }
@media (max-height: 520px) and (min-width: 761px) { [data-doors] { gap: 14px; } [data-door-text] { padding-top: 30px; } }
@media (prefers-reduced-motion: reduce) {
  [data-door-art], [data-title-name], [data-door-sheen], [data-door-motes] span, [data-door-go], [data-splash-go], .ae-door { animation: none !important; transition: none !important; }
  .ae-door:hover, .ae-door:focus-visible { transform: none; }
  .ae-menu-bg { animation: none; }
}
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

/**
 * The splash's parallax (Lantern Glass): writes --px/--py (-1..1) on the splash as the mouse moves, eased, and a slow
 * idle drift when it hasn't moved for a few seconds. Off (both layers at rest) on touch or coarse pointers, a phone's
 * width and under reduced motion. One rAF loop, paused while the tab is hidden.
 */
function useSplashParallax(ref: React.RefObject<HTMLDivElement | null>) {
  useEffect(() => {
    const el = ref.current;
    if (!el || stillPointer() || lowFx() || window.innerWidth <= 760) return;
    let tx = 0, ty = 0, x = 0, y = 0, lastMove = -1e9, raf = 0;
    const t0 = performance.now();
    const onMove = (e: PointerEvent) => {
      if (e.pointerType === 'touch') return;
      tx = (e.clientX / window.innerWidth) * 2 - 1; ty = (e.clientY / window.innerHeight) * 2 - 1; lastMove = performance.now();
    };
    const tick = (now: number) => {
      raf = requestAnimationFrame(tick);
      // idle: a slow figure of eight, about 14 s round; the mouse takes over at once and hands back after 4 s
      const idle = now - lastMove > 4000, t = (now - t0) / 1000;
      const gx = idle ? 0.55 * Math.sin(t * 0.45) : tx, gy = idle ? 0.4 * Math.sin(t * 0.9 + 0.6) : ty;
      x += (gx - x) * (idle ? 0.02 : 0.06); y += (gy - y) * (idle ? 0.02 : 0.06);
      el.style.setProperty('--px', x.toFixed(4)); el.style.setProperty('--py', y.toFixed(4));
    };
    const start = () => { if (!raf && !document.hidden) raf = requestAnimationFrame(tick); };
    const stop = () => { cancelAnimationFrame(raf); raf = 0; };
    const onVis = () => (document.hidden ? stop() : start());
    window.addEventListener('pointermove', onMove);
    document.addEventListener('visibilitychange', onVis);
    start();
    return () => { stop(); window.removeEventListener('pointermove', onMove); document.removeEventListener('visibilitychange', onVis); };
  }, [ref]);
}

/** The splash (see SPLASH_CSS). `reveal` "playing" runs the reveal; "done" shows it finished. */
function Splash({ reveal, skipped, leaving, art, front, onClick, onGoShown }: { reveal: 'playing' | 'done'; skipped: boolean; leaving: boolean; art: string; front: string; onClick: () => void; onGoShown: () => void }) {
  const stageRef = useRef<HTMLDivElement>(null);
  useSplashParallax(stageRef);
  // the prompt waits for the title's wipe, then fades in (at once when the reveal is done: a click, a key, reduced motion)
  const [goReady, setGoReady] = useState(reveal === 'done');
  useEffect(() => {
    if (reveal === 'done') { setGoReady(true); return; }
    setGoReady(false);
    const t = window.setTimeout(() => setGoReady(true), GO_START_MS);
    return () => clearTimeout(t);
  }, [reveal]);
  const artPos = usePortrait() ? SPLASH_ART_POSITION_PORTRAIT : SPLASH_ART_POSITION;
  const goRef = useRef(onGoShown);
  goRef.current = onGoShown;
  useEffect(() => { if (goReady) goRef.current(); }, [goReady]);
  return (
    <div ref={stageRef} data-splash={leaving ? 'leaving' : ''} data-lowfx={lowFx() ? '' : undefined} data-reveal={reveal} data-skipped={skipped ? '' : undefined} data-go={goReady ? '' : undefined} role="button" tabIndex={0} aria-label="Adventure Engine: click to begin" style={styles.splash} onClick={onClick}>
      <div data-splash-stage aria-hidden="true">
        {/* the cheap path shows the whole painting as one layer (nothing moves, so the front layer would only cost a
            full-screen composite) */}
        <div data-splash-art style={{ backgroundImage: art, backgroundPosition: `${artPos[0] * 100}% ${artPos[1] * 100}%` }}><GalleryLife src={lowFx() ? ART.splash.file : ART.splashPlate.file} position={artPos} bloom={!lowFx()} /></div>
        {!lowFx() && <div data-splash-front style={{ backgroundImage: front, backgroundPosition: `${artPos[0] * 100}% ${artPos[1] * 100}%` }} />}
      </div>
      <div data-splash-vignette aria-hidden="true" style={styles.splashVignette} />
      {(['tl', 'tr', 'bl', 'br'] as const).map((c) => <i key={c} data-splash-corner={c} aria-hidden="true" />)}
      {reveal === 'playing' && <SplashDissolve />}
      <div data-splash-box style={styles.splashBox}>
        <div data-splash-hair aria-hidden="true"><b /></div>
        <h1 data-title-name className="ae-display" style={styles.title}>Adventure Engine</h1>
        <div data-splash-hair aria-hidden="true"><b /></div>
        <div data-splash-go className="ae-glass" style={styles.splashGo}>{TOUCH ? 'Tap' : 'Click'} anywhere to begin{!TOUCH && <span aria-hidden="true" style={styles.key}>↵</span>}</div>
      </div>
      <div data-splash-scan aria-hidden="true" />
    </div>
  );
}

const reducedMotion = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

/** Whether the splash has been dismissed in this page load (leaving a game remounts the menu without it). */
let splashSeen = false;
/** The last openPlay value acted on (kept across remounts: a game coming back to the lobby remounts the menu). */
let openPlayDone = 0;

const noop = () => {};
/** No lobby from App.tsx: alone, and no Steam here (the empty seats say "Desktop app"). */
const SOLO_LOBBY: LobbyView = {
  role: 'solo', seats: [{ slot: 0, name: 'You', you: true, host: true }], invited: 0, canInvite: false, pick: null, suggestions: [], gameOn: false,
  onInvite: noop, onChoose: noop, onSuggest: noop, onBegin: noop, onLeave: noop, onRejoin: noop,
};

/**
 * ?lobbyDemo=host|guest|rejoin (the dev server only; a production build never reads it): a sample lobby with two
 * players, so the multiplayer screens can be reviewed without Steam. host: Charlie hosting Sam, one more invited, Sam
 * likes Tilly, Choose and Begin work on this page; guest: Sam in Charlie's lobby, Charlie chose Tilly, Suggest works;
 * rejoin: the guest while Charlie's game is on. Begin, Rejoin and Leave only say what they would do.
 */
function useDemoLobby(): LobbyView | null {
  const mode = import.meta.env.DEV ? new URLSearchParams(window.location.search).get('lobbyDemo') : null;
  const [pick, setPick] = useState<string | null>('tilly-and-the-attic-door');
  const [mine, setMine] = useState<string | null>('tilly-and-the-attic-door');
  const [status, setStatus] = useState<string | null>(null);
  const [playMode, setPlayMode] = useState<LobbyMode>('driver');
  const [chat, setChat] = useState<ChatLine[]>(() => [{ id: 1, slot: 1, name: 'Sam', text: 'Tilly? I hear there is a cat.', at: 0, rx: 0 }]);
  const timer = useRef<number | undefined>(undefined);
  const say = (t: string) => { setStatus(t); window.clearTimeout(timer.current); timer.current = window.setTimeout(() => setStatus(null), 4000); };
  if (mode !== 'host' && mode !== 'guest' && mode !== 'rejoin') return null;
  const host = mode === 'host';
  return {
    role: host ? 'host' : 'guest',
    seats: [{ slot: 0, name: 'Charlie', you: host, host: true }, { slot: 1, name: 'Sam', you: !host, host: false }],
    invited: host ? 1 : 0, canInvite: true, hostName: host ? undefined : 'Charlie',
    pick, suggestions: [{ slot: 1, adventure: 'tilly-and-the-attic-door' }], mySuggestion: host ? undefined : mine,
    gameOn: mode === 'rejoin',
    status: status ? { text: status, tone: 'info' } : null,
    onInvite: () => say('Demo: Steam\'s invite window would open here.'),
    onChoose: (id) => setPick(id),
    onSuggest: (id) => setMine((m) => (m === id ? null : id)),
    onBegin: () => say('Demo: everyone would start the chosen adventure now.'),
    onLeave: () => say('Demo: you would leave the lobby.'),
    onRejoin: () => say('Demo: you would rejoin the game.'),
    mode: playMode, onMode: setPlayMode, chat,
    onChat: (text) => {
      const t = cleanChat(text);
      if (!t) return false;
      setChat((c) => [...c, { id: c.length + 1, slot: host ? 0 : 1, name: host ? 'Charlie' : 'Sam', text: t, at: Date.now(), rx: Date.now() }].slice(-50));
      return true;
    },
  };
}

const SERIF = '"Georgia", "Times New Roman", serif';
const MONO = 'ui-monospace, Menlo, monospace';
const styles: Record<string, CSSProperties> = {
  // clip, not hidden: the blurred painting reaches 5% past the edges, and a hidden overflow can still be scrolled by
  // focus() (a page's first control) so the whole menu sat 44 px left and 52 px up of the window
  screen: { position: 'fixed', inset: 0, background: '#050504', overflow: 'clip', color: '#e8dcc0', fontFamily: SERIF, display: 'flex', flexDirection: 'column' },
  // the splash title: large Fraunces with a soft glow, straight on the painting; sized by the window's width and height,
  // and never wider than its box (11.6cqi: the name is about 8.4 em wide, so it fits the box's inner width with room
  // to spare; it once ran 72 px past a 1920 window's box, off to the right only, and took the ornaments with it)
  title: { margin: 0, fontSize: 'min(clamp(40px, min(8vw, 14vh), 160px), 11.6cqi)', fontWeight: 600, letterSpacing: '-0.025em', lineHeight: 1.15, color: '#f8f1e3', whiteSpace: 'nowrap' },
  // the splash: the name over the gallery painting, until the first click or key
  splash: { position: 'absolute', inset: 0, zIndex: 20, display: 'grid', placeItems: 'center', cursor: 'pointer', background: '#050504', padding: '16px', overflow: 'hidden', boxSizing: 'border-box' },
  // the splash painting fills the screen (cover), sharp; a phone's tall crop is centred a little right of the middle,
  // on the panelled wall, the arched painting and the telescope
  // a soft darkening behind the name (and a vignette at the edges), so it reads over the painting's bright lamps
  splashVignette: { position: 'absolute', inset: 0, pointerEvents: 'none', background: 'radial-gradient(ellipse 52% 42% at 50% 50%, rgba(6,4,2,0.42) 0%, rgba(6,4,2,0.18) 60%, rgba(6,4,2,0) 100%), radial-gradient(70% 60% at 50% 45%, rgba(0,0,0,0.05), rgba(6,4,2,0.75))' },
  // the title's box: its one column can't grow past the box (minmax(0, 1fr)), and it is the title's size container
  splashBox: { position: 'relative', display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', containerType: 'inline-size', justifyItems: 'center', gap: 'clamp(12px, 2.4vh, 26px)', textAlign: 'center', width: 'min(1360px, 100%)', boxSizing: 'border-box', padding: '0 clamp(8px, 3vw, 40px)' },
  key: { display: 'inline-grid', placeItems: 'center', minWidth: '1.7em', height: '1.7em', padding: '0 0.4em', borderRadius: '0.4em', background: 'rgba(255,255,255,0.14)', fontSize: '0.85em', fontWeight: 700 },
  splashGo: { marginTop: 'clamp(10px, 3.4vh, 40px)', display: 'inline-flex', alignItems: 'center', gap: '14px', borderRadius: '999px', padding: 'clamp(9px, 1.3vh, 16px) clamp(16px, 1.4vw, 24px) clamp(9px, 1.3vh, 16px) clamp(20px, 1.9vw, 32px)', fontFamily: UI, fontSize: 'clamp(14px, min(1.15vw, 2.1vh), 20px)', fontWeight: 600, color: '#f6efe1', border: '1px solid rgba(242,200,107,0.45)' },
  // a door opened: its page over the menu
  page: { position: 'absolute', inset: 0, zIndex: 5, overflow: 'hidden', background: '#050504' },
  // a page is one screen: a header, maybe tabs, and content that FitBox scales to fit (never a scrollbar)
  frame: { position: 'relative', height: '100%', boxSizing: 'border-box', display: 'flex', flexDirection: 'column', gap: 'clamp(10px, 1.8vh, 18px)', padding: 'clamp(14px, 3vh, 32px) max(16px, 3.5vw)' },
  frameHead: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '12px 22px' },
  // Lantern Glass: the page's name in the menu's Fraunces and gold (the Build page keeps its own layout)
  frameTitle: { fontSize: 'clamp(26px, 2.8vw, 44px)', color: '#f2c86b', lineHeight: 1.05, textShadow: '0 2px 16px rgba(0,0,0,0.5)' },
  frameLead: { fontSize: 'clamp(14px, 1.15vw, 17px)', color: '#d8ccae', lineHeight: 1.5, flex: '1 1 380px', maxWidth: '80ch' },
  headFormula: { display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', fontFamily: MONO, fontSize: 'clamp(12px, 1.1vw, 15px)', color: '#cfc3a6' },
  headNumbers: { display: 'flex', gap: '18px', marginLeft: 'auto', alignItems: 'flex-end', paddingBottom: '6px' },
  headNumber: { display: 'grid', gap: '2px' },
  headNumberN: { fontSize: 'clamp(24px, 2.4vw, 34px)', color: '#f0d27a', lineHeight: 1, textShadow: '0 0 14px rgba(240,210,122,0.35)' },
  tabs: { display: 'flex', flexWrap: 'wrap', alignItems: 'flex-end', gap: '4px', borderBottom: '1px solid rgba(217,181,74,0.35)' },
  tab: { fontFamily: MONO, fontSize: '12px', letterSpacing: '2px', textTransform: 'uppercase', color: '#b8a472', background: 'transparent', border: '1px solid transparent', borderBottom: 'none', borderRadius: '6px 6px 0 0', padding: '9px 16px', cursor: 'pointer', marginBottom: '-1px' },
  startHere: { marginLeft: '10px', fontSize: '10px', letterSpacing: '1.5px', color: '#1a1408', background: '#f0d27a', borderRadius: '999px', padding: '2px 8px', verticalAlign: '1px' },
  tabOn: { color: '#f0d27a', background: 'rgba(10,9,7,0.85)', borderColor: 'rgba(217,181,74,0.55)', borderBottomColor: 'rgba(10,9,7,0.85)' },
  galleryScroll: { flex: 1, minHeight: 0, overflowY: 'auto', overflowX: 'hidden', margin: '0 -6px', padding: '0 6px', scrollbarColor: 'rgba(242,200,107,0.4) transparent' },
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

/** A card's room count when metadata.rooms is missing: the views a player walks around in (not close-ups). */
function countRooms(views: { back_label?: string; id?: string }[] | undefined): number | undefined {
  const n = (views ?? []).filter((v) => !v.back_label).length;
  return n || undefined;
}

export function AdventureLoader({ onLoad, autoLaunch, lobby: lobbyProp, openPlay }: AdventureLoaderProps) {
  // the lobby (lobbyView.ts): App.tsx's; else, on the dev server, a sample under ?lobbyDemo (useDemoLobby); else alone
  const demoLobby = useDemoLobby();
  const lobby: LobbyView = demoLobby ?? lobbyProp ?? SOLO_LOBBY;
  const together = lobbyTogether(lobby);
  const hostName = lobby.hostName ?? lobby.seats.find((x) => x.host)?.name ?? 'Your host';
  // a request to open the Play page (openPlay) that this menu hasn't acted on yet: no splash, the page open at once
  const freshOpenPlay = !!openPlay && openPlay !== openPlayDone;
  // a short notice over the lobby (the Workshop tile's "coming soon")
  const [toast, setToast] = useState<string | null>(null);
  const toastTimer = useRef<number | undefined>(undefined);
  const showToast = (t: string) => { setToast(t); window.clearTimeout(toastTimer.current); toastTimer.current = window.setTimeout(() => setToast(null), 5000); };
  useEffect(() => () => window.clearTimeout(toastTimer.current), []);
  const [metas, setMetas] = useState<AdventureMeta[]>([]);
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
  const [buildTab, setBuildTab] = useState('ways');
  const [section, setSection] = useState<null | 'community' | 'build'>(() => (freshOpenPlay ? 'community' : null));
  // metadata.status "under_construction": Play from the menu shows a short notice first (the adventure's id)
  const [notice, setNotice] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  // opening an adventure package (.zip) or a bare adventure.json: from the file picker or dropped on the Community page
  const [pkgBusy, setPkgBusy] = useState<string | null>(null);
  const [pkgError, setPkgError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const dragDepth = useRef(0);

  useEffect(() => {
    fetch(publicUrl('/adventures/manifest.json'))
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
          fetchAdventureJson(direct)
            .then((data) => onLoad(data))
            .catch(() => {});
          return;
        }
        ids.forEach((id) => {
          fetchAdventureJson(id)
            .then((data) => {
              setMetas((prev) => prev.map((m) => (m.id === id ? metaFrom(m, data) : m)));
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

  // Steam Workshop adventures (the desktop app only: client/src/workshop.ts). An item that finishes downloading joins
  // the cards (its adventure.json read like any other); one unsubscribed or refused leaves them.
  const workshop = useWorkshop(section === 'community');
  const workshopThumbs = useWorkshopThumbs(workshop.bridge, section === 'community', workshop.ready);
  const wsInstalled = workshop.items.filter((x) => x.state === 'installed').map((x) => x.id).join(',');
  const metasRef = useRef(metas);
  metasRef.current = metas;
  useEffect(() => {
    if (!workshop.ready) return;
    const want = new Set(wsInstalled ? wsInstalled.split(',') : []);
    const add = [...want].filter((id) => !metasRef.current.some((m) => m.id === id));
    setMetas((prev) => {
      const kept = prev.filter((m) => !isWorkshopId(m.id) || want.has(m.id));
      const fresh = add.filter((id) => !kept.some((m) => m.id === id))
        .map((id) => ({ id, title: workshopTitle(workshop.items.find((x) => x.id === id) ?? { item: id.slice(3) }), description: '', loading: true }));
      return fresh.length || kept.length !== prev.length ? [...kept, ...fresh] : prev;
    });
    for (const id of add) {
      fetchAdventureJson(id).then((data) => {
        setMetas((p) => p.map((m) => (m.id === id ? metaFrom(m, data) : m)));
      }).catch(() => setMetas((p) => p.map((m) => (m.id === id ? { ...m, loading: false, error: 'Failed to load' } : m))));
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [workshop.ready, wsInstalled]);
  const wsItem = (id: string) => workshop.items.find((x) => x.id === id);
  const unsubscribe = (it: WorkshopItem) => {
    void workshop.unsubscribe(it.item).then((ok) => showToast(ok ? (workshop.preview ? `Unsubscribed from ${workshopTitle(it)}. Your saves are kept.` : `Unsubscribed from ${workshopTitle(it)}. Steam removes it when you quit; your saves are kept.`) : "Steam didn't unsubscribe it. Try again, or unsubscribe on its Workshop page."));
  };
  const cardWorkshop = (it: WorkshopItem): CardWorkshop => ({
    state: it.state, status: workshopStatus(it), progress: it.progress, reason: it.reason, needsUpdate: it.needsUpdate,
    onUnsubscribe: () => unsubscribe(it),
    onOpenPage: () => { if (workshop.preview) { showToast(WORKSHOP_PREVIEW_STEAM); return; } void workshop.open(it.item, 'overlay').then((ok) => { if (!ok) void workshop.open(it.item, 'steam'); }); },
  });
  // the browse panel (WorkshopBrowser.tsx): our own window onto the Workshop, in an app whose bridge can browse
  const [browseOpen, setBrowseOpen] = useState(false);
  const closeBrowse = useCallback(() => { playUiSound('back'); setBrowseOpen(false); }, []);
  useEffect(() => { if (section !== 'community') setBrowseOpen(false); }, [section]);
  const browser = canBrowse(workshop.bridge) ? workshop.bridge : null;
  const openWorkshopPage = () => {
    if (workshop.preview) { showToast(WORKSHOP_PREVIEW_STEAM); return; }
    void workshop.open(null, 'overlay').then((ok) => {
      if (ok) showToast('The Workshop is open in the Steam overlay (Shift+Tab). Subscribe to an adventure and it appears here. No overlay? Use "In Steam".');
      else void workshop.open(null, 'steam').then((ok2) => showToast(ok2 ? 'The Workshop is open in Steam. Subscribe to an adventure and it appears here.' : WORKSHOP_NO_STEAM));
    });
  };
  const openItemPage = (item: string) => { if (workshop.preview) { showToast(WORKSHOP_PREVIEW_STEAM); return; } void workshop.open(item, 'overlay').then((ok) => { if (!ok) void workshop.open(item, 'steam').then((ok2) => { if (!ok2) showToast("Steam couldn't open its page. Is Steam running?"); }); }); };
  const browseWorkshop = () => {
    track('workshop_browse');
    if (!workshop.present) { showToast(WORKSHOP_SOON); return; }
    if (!workshop.ready) { showToast(WORKSHOP_NO_STEAM); return; }
    if (browser) { setBrowseOpen(true); return; }
    void workshop.open(null, 'overlay').then((ok) => {
      if (ok) showToast('The Workshop is open in the Steam overlay (Shift+Tab). Subscribe to an adventure and it appears here. No overlay? Use "In Steam".');
      else void workshop.open(null, 'steam').then((ok2) => showToast(ok2 ? 'The Workshop is open in Steam. Subscribe to an adventure and it appears here.' : WORKSHOP_NO_STEAM));
    });
  };
  const openWorkshopInSteam = () => { if (workshop.preview) { showToast(WORKSHOP_PREVIEW_STEAM); return; } void workshop.open(null, 'steam').then((ok) => showToast(ok ? 'The Workshop is open in Steam. Subscribe to an adventure and it appears here.' : WORKSHOP_NO_STEAM)); };
  // items not playable yet (downloading, queued, refused) get a card too, after the playable ones
  const wsPending = workshop.items.filter((x) => x.state !== 'installed');

  const handleCardClick = async (id: string, opts?: { continue?: boolean }) => {
    if (loadingId) return;
    setLoadingId(id);
    unloadPackage();
    try {
      const adventure = await fetchAdventureJson(id);
      onLoad(adventure, opts);
    } catch {
      setLoadingId(null);
    }
  };

  const openFile = async (file: File | undefined) => {
    if (!file || pkgBusy) return;
    setPkgError(null);
    setPkgBusy(file.name);
    try {
      const { adventure } = await openAdventureFile(file);
      track('file_loaded', { kind: /\.json$/i.test(file.name) ? 'json' : 'zip' });   // never the file's name
      enterFullscreen();
      onLoad(adventure);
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

  // the order is adventures/manifest.json's, the owner's curated order (Dec 27 2026: the five that ship: Follow the
  // Water, the Marguerite, Halfmoon, Blackmarsh, Tilly); a package opened from a file or a fresh stub joins at the end
  const featured = metas[0];
  const others = metas.slice(1);
  // Workshop adventures too, with friends in: a guest's app gets the host's pick from the Workshop (docs/STEAM.md
  // milestone 8; coop/useLobby.ts), and Begin waits until everyone has it
  const ordered = featured ? [featured, ...others] : metas;
  // the ★ Showcase badge only means something beside adventures that aren't (a package, later the Workshop); round 7
  const badges = metas.some((m) => !m.showcase);
  // the Build page's example of a real game whose foundation an agent built from one line: the first adventure that shows its prompt
  const fromPrompt = ordered.find((m) => m.madePrompt && m.cover && !m.loading && !m.error);
  // The title theme (MENU_MUSIC), looping under the splash and the menu, faded in; browsers that block autoplay start
  // it on the first click or key. It is allowed past the audio gate (data-menu-audio) and stops when the menu goes
  // away. If it can't load, the showcase's metadata.menu_audio plays instead (at its menu_audio_volume).
  const fallbackAudio = useRef<{ url: string; volume: number } | null>(null);
  fallbackAudio.current = featured?.menuAudio ? { url: publicUrl(`/adventures/${featured.id}/${featured.menuAudio}`), volume: featured.menuVolume ?? 0.7 } : null;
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
  // Privacy (MenuPrivacy): what the anonymous play telemetry counts, and its off switch (telemetry.ts)
  const [privacyOpen, setPrivacyOpen] = useState(false);
  const closePrivacy = () => { playUiSound('back'); setPrivacyOpen(false); requestAnimationFrame(() => document.querySelector<HTMLElement>('[data-menu-privacy]')?.focus()); };
  const closeCredits = () => { playUiSound('back'); setCreditsOpen(false); requestAnimationFrame(() => document.querySelector<HTMLElement>('[data-menu-credits]')?.focus()); };
  // Cursors (CursorPanel.tsx): the cursor sets, from the foot's pill and the Supporter Pack banner on the Play page
  const [cursorsOpen, setCursorsOpen] = useState(false);
  const closeCursors = useCallback(() => { playUiSound('back'); setCursorsOpen(false); }, []);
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
  // Continue (the card, when there is a save: saves.ts): the newest save, no under-construction notice (played before)
  const continueGame = (id: string) => { if (loadingId) return; setNotice(null); enterFullscreen(); void handleCardClick(id, { continue: true }); };
  // the heading's ‹ (back to the menu), or leaving a lobby with friends in it: a Steam lobby (host or guest) is left, then back to the doors
  const goBack = () => { if (lobby.role !== 'solo') lobby.onLeave(); setSection(null); };
  // a card in a lobby with friends: the host chooses (a guest's suggestion shows as their avatar), a guest suggests and
  // sees the host's pick; alone, a card is played as ever
  const lobbyCard = (m: AdventureMeta) => {
    if (!together) return {};
    const picked = lobby.pick === m.id;
    const seat = (slot: number) => lobby.seats.find((x) => x.slot === slot);
    const tagFor = (slot: number, text: string) => ({ slot, text, colour: seatColour(slot), initial: initialOf(seat(slot)?.name ?? '?') });
    if (lobby.role === 'host') {
      const fans = lobby.suggestions.filter((x) => x.adventure === m.id && seat(x.slot));
      const name = fans.length ? seat(fans[0].slot)!.name : '';
      return {
        selected: picked,
        action: { label: picked ? '✓ Chosen' : 'Choose', kind: picked ? 'gold' : 'glass', onClick: () => lobby.onChoose(m.id) } as const,
        tag: fans.length ? tagFor(fans[0].slot, fans.length === 1 ? `${name} likes this` : `${name} and ${fans.length - 1} more like this`) : undefined,
      };
    }
    const host = lobby.seats.find((x) => x.host);
    const mine = lobby.mySuggestion === m.id;
    return {
      selected: picked,
      haveIt: picked,
      action: { label: mine ? 'Suggested ✓' : 'Suggest', kind: 'glass', onClick: () => lobby.onSuggest(m.id) } as const,
      tag: picked && host ? tagFor(host.slot, `${hostName} chose this`) : undefined,
    };
  };
  useEffect(() => {
    if (!openPlay || openPlay === openPlayDone) return;
    openPlayDone = openPlay;
    // a Steam invite landed, or a game came back to the lobby: straight to the Play page, whatever was open
    splashSeen = true;
    setSplash('gone'); setNotice(null); setCodeFor(null); setCreditsOpen(false); setCursorsOpen(false); setPromptOpen(false);
    openSection('community');
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [openPlay]);
  // "Enter a code" on a card (setting.passwords): the password screen for that adventure (its id)
  const [codeFor, setCodeFor] = useState<string | null>(null);
  const codeMeta = codeFor ? metas.find((m) => m.id === codeFor) : undefined;
  const tryCode = async (code: string): Promise<string | null> => {
    const m = codeMeta;
    if (!m) return 'That adventure is not here any more.';
    try {
      const adventure = await fetchAdventureJson(m.id);
      const p = findPassword(adventure, code);
      track('code_entered', { ok: !!p, adventure: adventureRef(adventure).ref });   // never the code
      if (!p) return wrongCodeLine(code, m.title);
      unloadPackage();
      enterFullscreen();
      setCodeFor(null);
      onLoad(adventure, { password: p.id });
      return null;
    } catch {
      return `${m.title} could not be loaded. Try again in a moment.`;
    }
  };
  const openGuide = (id: string, anchor?: string) => { track('guide_open', { guide: id }); window.open(`/?docs=${id}${anchor ? `#${anchor}` : ''}`, '_blank', 'noopener'); };
  // the splash shows once per load (coming back from a game goes straight to the doors); a click or key dismisses it
  // ?menu (the guide reader's way back) skips it too: the reader is only reached from the menu
  const [splash, setSplash] = useState<'on' | 'leaving' | 'gone'>(() => (splashSeen || freshOpenPlay || new URLSearchParams(window.location.search).has('menu') ? 'gone' : 'on'));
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
  // the title is up: the prompt is fading in; the reveal is over when it has
  const goTimer = useRef<number | undefined>(undefined);
  const onGoShown = () => { clearTimeout(goTimer.current); goTimer.current = window.setTimeout(() => setReveal('done'), GO_FADE_MS); };
  const leaveSplash = () => {
    if (splash !== 'on') return;
    // a browser goes full screen only on a click or key, so the splash's first one takes it (not under ?dev or ?framed)
    const q = new URLSearchParams(window.location.search);
    if (!q.has('dev') && !q.has('framed')) enterFullscreen();
    if (reveal === 'playing') { setReveal('done'); setSkipped(true); return; }
    playUiSound('begin');   // the first click or key after the reveal: the menu's first sound
    splashSeen = true;
    track('splash_done');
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
      if (notice || codeFor || cursorsOpen || browseOpen) return;   // the under-construction notice, the password screen, Cursors and the Workshop panel have the keys
      if (creditsOpen) { if (e.key === 'Escape') { e.preventDefault(); closeCredits(); } return; }
      if (privacyOpen) { if (e.key === 'Escape') { e.preventDefault(); closePrivacy(); } return; }
      if (promptOpen) { if (e.key === 'Escape') { e.preventDefault(); playUiSound('back'); setPromptOpen(false); } return; }   // the prompt dialog has the keys
      if (splash !== 'gone') { if (splash === 'on' && !e.repeat) { e.preventDefault(); leaveSplash(); } return; }
      // Escape goes back, but never walks out of a lobby with friends in it (Leave does that)
      if (e.key === 'Escape' && section) { if (section === 'community' && together) return; playUiSound('back'); if (section === 'community') goBack(); else setSection(null); return; }
      if (e.key !== 'Enter' || /^(BUTTON|INPUT|TEXTAREA|SELECT)$/.test((e.target as HTMLElement)?.tagName ?? '')) return;   // Enter in a field submits its form
      // Enter opens the adventures; on that page, Enter plays the first card (the featured Showcase adventure)
      e.preventDefault();
      if (!section) { playUiSound('open'); openSection('community'); }
      else if (section === 'community' && !together && featured && !featured.loading && !featured.error && !loadingId) { playUiSound('select'); start(featured.id); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  // Keyboard focus follows what is on screen: the doors and the foot are inert while the splash, a page or a notice
  // covers them (Tab never walks through hidden doors); the splash's end focuses the Play door; a page opening focuses
  // its first control (the first card's Play, or the open Build tab), and closing it focuses the door it came from. The
  // hover tick is held for a moment, so a focus the menu moves itself doesn't tick over the open/back sound.
  const lastDoor = useRef<'community' | 'build'>('community');
  const openSection = (sec: 'community' | 'build') => { lastDoor.current = sec; setSection(sec); track('menu_door', { door: sec === 'community' ? 'play' : 'build' }); };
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
  const menuCovered = !!section || splash !== 'gone' || !!notice || creditsOpen || privacyOpen;

  // UI sounds (uiSound.ts): a tick on hovering or keyboard-focusing a control, a sound on choosing one. Delegated from
  // here, so every button, door, card, tab and link in the menu gets them without wiring each one.
  useEffect(() => { preloadUiSounds(); holdUiHover(500); }, []);
  // a hidden tab pauses the menu's CSS animations (menuStyle.ts: [data-ae-hidden]); the canvases stop their own loops
  useEffect(() => {
    const root = document.documentElement;
    const on = () => { if (document.hidden) root.setAttribute('data-ae-hidden', ''); else root.removeAttribute('data-ae-hidden'); };
    document.addEventListener('visibilitychange', on);
    return () => { document.removeEventListener('visibilitychange', on); root.removeAttribute('data-ae-hidden'); };
  }, []);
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
  const fxLow = lowFx();
  return (
    <div style={styles.screen} data-title-screen data-lowfx={fxLow ? '' : undefined} {...uiHandlers}>
      <style>{MENU_CSS + MENU_SHELL_CSS + ADVENTURE_CARD_CSS + LOBBY_SEATS_CSS + LOBBY_DOCK_CSS + LOBBY_CHAT_CSS + WORKSHOP_CSS + WORKSHOP_BROWSER_CSS + SUPPORTER_CSS}</style>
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

      {/* The menu: the gallery painting, blurred, behind the name, the small glass pills and the two painted doors */}
      <div className="ae-menu-bg" aria-hidden="true" style={{ backgroundImage: bg(ART.splashBlur) }} /><div className="ae-menu-shade" aria-hidden="true" />
      <div className="ae-ui ae-menu-head" data-palette-in={doorsIn ? 'late' : undefined} inert={menuCovered} aria-hidden={menuCovered || undefined}>
        <h1 data-menu-title className="ae-display ae-brand">Adventure Engine</h1>
        <div data-menu-foot className="ae-menu-pills">
          <button data-menu-sound className="ae-pill" aria-pressed={!soundOff} onClick={() => { track('menu_pill', { pill: 'sound' }); setSoundOff((v) => !v); }} title="The title music and the menu's sounds">{soundOff ? '♪ Sound off' : '♪ Sound on'}</button>
          <button data-menu-cursors className="ae-pill" aria-haspopup="dialog" onClick={() => { track('menu_pill', { pill: 'cursors' }); setCursorsOpen(true); }} title="Your pointer's look">Cursors</button>
          <button data-menu-credits className="ae-pill" aria-haspopup="dialog" onClick={() => { track('menu_pill', { pill: 'credits' }); setCreditsOpen(true); }}>Credits</button>
          <button data-menu-privacy className="ae-pill" aria-haspopup="dialog" onClick={() => { track('menu_pill', { pill: 'privacy' }); setPrivacyOpen(true); }} title="What the game counts, and how to turn it off">Privacy</button>
          <button data-menu-exit className="ae-pill" onClick={() => { track('menu_pill', { pill: 'exit' }); telemetry().flush(true); exitApp(); }} title="Leave Adventure Engine">Exit</button>
        </div>
      </div>
      <div data-doors className="ae-ui" data-palette-in={doorsIn ? 'late' : undefined} inert={menuCovered} aria-hidden={menuCovered || undefined}>
        <button data-door="community" className="ae-door" onClick={() => openSection('community')} {...doorTilt}>
          <div data-door-art style={{ backgroundImage: bg(ART.community) }} />
          <div className="ae-door-shade" />
          <DoorLife />
          <div data-door-text>
            <div data-door-name className="ae-display">Play an adventure</div>
            <div data-door-line>On your own, or with up to three friends</div>
            <span data-door-go className="ae-cta">Play →</span>
          </div>
        </button>
        <button data-door="build" className="ae-door" onClick={() => openSection('build')} {...doorTilt}>
          <div data-door-art style={{ backgroundImage: bg(ART.build) }} />
          <div className="ae-door-shade" />
          <DoorLife />
          <div data-door-text>
            <div data-door-name className="ae-display">Build your own</div>
            <div data-door-line>Make a whole game from one file</div>
            <span data-door-go className="ae-ghost">Start building →</span>
          </div>
        </button>
      </div>
      {creditsOpen && <MenuCredits onClose={closeCredits} />}
      {privacyOpen && <MenuPrivacy onClose={closePrivacy} />}
      {cursorsOpen && <CursorPanel onClose={closeCursors} />}

      {splash !== 'gone' && <Splash reveal={reveal} skipped={skipped} leaving={splash === 'leaving'} art={bg(lowFx() ? ART.splash : ART.splashPlate)} front={`url(${ART.splashFront.file})`} onClick={leaveSplash} onGoShown={onGoShown} />}

      {section === 'community' && (
        <div data-menu-page="community" data-palette-in className="ae-ui ae-lobby" data-lobby-role={lobby.role} data-together={together ? '' : undefined} style={styles.page} {...dropHandlers}>
          <div className="ae-menu-bg" aria-hidden="true" style={{ backgroundImage: bg(ART.communityBlur) }} /><div className="ae-menu-shade" aria-hidden="true" />
          <div data-community className="ae-lobby-frame">
            {/* one row (owner, Dec 29 2026: "put like a < in front of Choose an adventure and remove the < Menu button. then
                put the online multiplayer on the same row as the heading"): the heading is the way back, the seats beside it */}
            <div className="ae-lobby-top">
              <h1 data-lobby-title className="ae-display ae-lobby-title">
                <button type="button" data-menu-back className="ae-lobby-back" onClick={goBack}
                  aria-label={together ? 'Leave the lobby' : 'Back to menu'} title={together ? 'Leave the lobby' : 'Back to the menu'}>
                  <span className="ae-lobby-chev" aria-hidden="true">‹</span>
                  <span className="ae-lobby-name">{lobby.role === 'guest' ? `${hostName}'s lobby` : 'Choose an adventure'}</span>
                </button>
              </h1>
              {/* no maker line here: how the shipped adventures were made is told on the Build page (owner, Dec 20 2026) */}
              {/* the Supporter Pack sits in this row, between the heading and the seats (owner, Dec 18 2026); hidden for early
                  demos (SUPPORTER_BANNER_ON, owner, Dec 29 2026): the Cursors pill still shows its set */}
              {SUPPORTER_BANNER_ON && <div className="ae-lobby-top-mid"><SupporterBanner onCursors={() => setCursorsOpen(true)} /></div>}
              <LobbySeats lobby={lobby} />
            </div>
            <div data-adventure-grid className="ae-lobby-cards" data-carousel-on={ordered.length > 3 ? '' : undefined}
              style={{ ['--cols' as string]: Math.min(4, ordered.length + 1) } as CSSProperties}>
              <AdventureCarousel show={together && lobby.pick ? ordered.findIndex((m) => m.id === lobby.pick) : undefined}>
              {ordered.map((m) => {
                const ws = isWorkshopId(m.id) ? wsItem(m.id) : undefined;
                return (
                  <AdventureCard key={m.id} a={m} badge={badges} busy={!!loadingId} loading={loadingId === m.id}
                    onPlay={() => start(m.id)}
                    onCode={!together && m.passwords?.length ? () => setCodeFor(m.id) : undefined}
                    onContinue={!together && !m.loading && !m.error && hasSave(m.id) ? () => continueGame(m.id) : undefined}
                    finished={lastFinish(m.id) ?? undefined}
                    workshop={ws ? cardWorkshop(ws) : undefined}
                    {...lobbyCard(m)} />
                );
              })}
              {!together && wsPending.map((it) => (
                <AdventureCard key={it.id} a={{ id: it.id, title: workshopTitle(it), loading: true }} busy onPlay={() => {}} workshop={cardWorkshop(it)} />
              ))}
              </AdventureCarousel>
              <WorkshopCard short={together} mode={!workshop.present ? 'browser' : workshop.preview ? 'preview' : workshop.ready ? 'ready' : 'no-steam'}
                count={workshop.items.length} thumbs={workshopThumbs} onBrowse={browseWorkshop} onOpenSteam={openWorkshopInSteam}
                load={together ? undefined : { onPick: () => fileRef.current?.click(), busy: pkgBusy, dragging }} />
            </div>
            <div className="ae-lobby-bottom">
              {together ? (
                <div className="ae-lobby-together">
                  <LobbyDock lobby={lobby} pickTitle={metas.find((m) => m.id === lobby.pick)?.title ?? lobby.pickTitle} />
                  <LobbyChat lobby={lobby} />
                </div>
              ) : null}
            </div>
          </div>
          {dragging && (
            <div data-drop-overlay style={styles.dropOverlay}>
              <div style={styles.dropBox}>Drop the adventure here<div style={styles.dropSub}>a package (.zip) or an adventure.json</div></div>
            </div>
          )}
        </div>
      )}
      {section === 'community' && browseOpen && browser && (
        <WorkshopBrowser bridge={browser} mine={workshop.items} together={together} preview={workshop.preview} onClose={closeBrowse}
          onPlay={(id) => { setBrowseOpen(false); start(id); }} onSubscribed={workshop.refresh}
          onOpenSteam={openWorkshopPage} onOpenItem={openItemPage} />
      )}
      {section === 'community' && (lobby.status?.text || toast) && (
        <div data-lobby-toast className="ae-glass ae-toast" role="status" aria-live="polite" data-tone={lobby.status?.text ? lobby.status.tone : 'info'}>
          <span>{lobby.status?.text || toast}</span>
          {!lobby.status?.text && <button className="ae-round" aria-label="Close" onClick={() => setToast(null)}>✕</button>}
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
              <button data-menu-back className="ae-ghost ae-ui" onClick={() => setSection(null)}>‹ Back</button>
              <div className="ae-display" style={styles.frameTitle}>Build your own</div>
              <div data-build-formula style={styles.headFormula} aria-label="adventure.json plus images plus audio equals a whole adventure">
                <span style={styles.bigChip}>adventure.json</span><span style={styles.plus}>+</span>
                <span style={styles.bigChip}>images</span><span style={styles.plus}>+</span>
                <span style={styles.bigChip}>audio</span>
                {/* "=" and its answer wrap together, never an "=" left alone at a line's end (a phone) */}
                <span style={{ whiteSpace: 'nowrap' }}><span style={styles.plus}>=</span> <span style={{ color: '#f0d27a' }}>a whole adventure</span></span>
              </div>
            </div>
            <div data-build-tabs style={{ ...styles.tabs, zoom: headZoom }} role="tablist">
              {BUILD_TABS.map((t) => (
                <button key={t.id} role="tab" aria-selected={buildTab === t.id} data-build-tab={t.id} onClick={() => { setBuildTab(t.id); track('build_tab', { tab: t.id }); }}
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
            {/* the gallery is long: it scrolls inside its tab at full size rather than shrinking to fit (the owner, Dec 16 2026) */}
            {buildTab === 'see' && (
              <div data-gallery-scroll style={styles.galleryScroll}><SeeItInAction zoom={narrow ? 1 : headZoom} /></div>
            )}
            {buildTab !== 'see' && <FitBox key={buildTab} max={narrow ? 1 : 1.45} min={narrow ? 1 : 0.93}>
              {buildTab === 'make' && <BuildMatrix />}
              {buildTab === 'ways' && (
                <div data-build-routes style={buildCols}>
                  <div data-route="agent" style={{ ...styles.panel, ...accentPanel(ACCENT.violet) }}>
                    <div style={{ ...styles.panelHead, ...accentHead(ACCENT.violet) }}>❦ Generate it with your AI agent</div>
                    <div style={styles.routeTitle}>Lay the foundation from one line</div>
                    <div style={styles.stepText}>Copy the prompt below into a coding agent. It asks you a few questions, designs the puzzles, writes the JSON and the art prompts, and runs the validator and the soft-lock search on its own work. It is a great way to get the foundation working fast. Every adventure on the Play page was made this way: an AI agent laid the foundation, and people spent many rounds playing and polishing it. {fromPrompt ? `${fromPrompt.title} began this way, from the line shown with it here; many rounds of a person playing it and sending back notes made it the game it is.` : 'Making it good still takes a person: you play it, say what feels off, and go round again.'}</div>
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
                    <div data-build-bring style={styles.stepText}><b style={{ color: '#f0e2b8', fontWeight: 'normal' }}>What you bring:</b> the taste and the play-testing, round after round (that is what makes it feel hand-made), and the pictures (about 20 to 25 for one room; Gemini is enough). For voices, an ElevenLabs account. Until then it plays on drawn stand-ins and text.</div>
                    <a data-doc-link style={styles.docLink} href={GH('.claude/skills/adventure-builder/SKILL.md')} target="_blank" rel="noopener">The agent guide →</a>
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
                          <div style={styles.realKicker}>A real one: one line to start, many rounds to finish</div>
                          <div style={styles.realTitle}>{fromPrompt.title}</div>
                          <div style={styles.realPrompt}>“{fromPrompt.madePrompt}”</div>
                          {/* play it, then see what it is made of: its one JSON file and its folder (a builder's first question) */}
                          <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '6px 14px' }}>
                            <button data-build-real-play style={styles.realPlay} onClick={() => start(fromPrompt.id)}>▶ Play it</button>
                            <a data-doc-link data-build-real-json style={styles.ghLink} href={GH(`adventures/${fromPrompt.id}/adventure.json`)} target="_blank" rel="noopener">its adventure.json ↗</a>
                            <a data-doc-link data-build-real-folder style={styles.ghLink} href={`${REPO}/tree/main/adventures/${fromPrompt.id}`} target="_blank" rel="noopener">its folder ↗</a>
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
                      <a data-doc-link style={styles.docLink} href={publicUrl('/editor.html')} target="_blank" rel="noopener">Visual editor →</a>
                      <div style={styles.stepText}>Drag hotspots onto your painting, draw the floor your hero walks on, line up sprites and their shadows.</div>
                    </div>
                    <div data-tool="open" style={styles.guide}>
                      <button data-doc-link style={styles.docLink} onClick={() => fileRef.current?.click()}>Load an adventure file →</button>
                      <div style={styles.stepText}>Open an adventure.json or a package (.zip) and play it here, as a player will.</div>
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
            </FitBox>}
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
    ['Adventure Engine', 'A free engine for point-and-click adventures in the manner of the early-90s classics, built by AI agents with a person directing them. Free to play and to build with; the engine itself is not open source.'],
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
/**
 * Privacy (the menu's foot): what the anonymous play telemetry counts (telemetry.ts), in plain words, and its off
 * switch. The switch is a preference kept in this browser (localStorage `ae.telemetry`), never an identifier.
 */
function MenuPrivacy({ onClose }: { onClose: () => void }) {
  const closeRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { closeRef.current?.focus(); }, []);
  const [on, setOn] = useState(() => telemetryPref());
  const t = telemetry();
  const blocked = on && !t.enabled ? t.why : null;
  const rows: [string, string][] = [
    ['What we count', 'Anonymous gameplay events: which adventure you start, the rooms you reach, deaths, wins, hints asked and time played, plus a rough screen size and your language. It tells us where players get stuck so we can fix it.'],
    ["What we don't", "No accounts, no cookies, no names, no chat or anything you type, and no IP address is stored. Each visit gets a random id that lives only in memory: reload the page and it is a new one, so visits can't be joined together."],
    ['Feedback', 'The box on the end cards is optional and sent only when you press Send. Please leave personal details out of it.'],
    ['Who sees it', 'The events go to PostHog (US), which stores them for us. We use them only to make the games better.'],
    ['Turning it off', 'Use the switch below, or turn on Do Not Track or Global Privacy Control in your browser: we honour both, and nothing is sent.'],
  ];
  const flip = () => { const next = !on; setTelemetryPref(next); setOn(next); };
  return (
    <div data-menu-privacy-panel role="dialog" aria-modal="true" aria-label="Privacy" style={creditStyles.back} onClick={onClose}>
      <div style={creditStyles.box} onClick={(e) => e.stopPropagation()}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={creditStyles.title}>Privacy</div>
          <button ref={closeRef} data-menu-privacy-close aria-label="Close" style={creditStyles.close} onClick={onClose}>✕</button>
        </div>
        {rows.map(([k, v]) => (
          <div key={k} style={{ display: 'grid', gap: '2px' }}>
            <div style={creditStyles.key}>{k}</div>
            <div style={creditStyles.val}>{v}</div>
          </div>
        ))}
        <label data-privacy-toggle style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer', ...creditStyles.val }}>
          <input type="checkbox" checked={on} onChange={flip} style={{ width: 18, height: 18, accentColor: '#d9b54a' }} />
          Share anonymous play data
        </label>
        <div data-privacy-note style={{ ...creditStyles.val, fontSize: '13px', color: '#c9b582' }}>
          {!on ? 'Off: nothing is sent from this browser.' : blocked ? `Nothing is being sent right now: ${blocked}.` : 'On. Thank you: it helps us fix what trips players up.'}
        </div>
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

