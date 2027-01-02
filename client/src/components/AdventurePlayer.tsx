import { useState, useRef, useCallback, useEffect, useLayoutEffect, type CSSProperties } from 'react';
import { touchExitVerb, lastPointerWasTouch, plainWayOut } from '../touchExits';
import { itemTipFor } from '../itemTip';
import { fitToLines } from '../fitLines';
import { stagedMoment } from '../staged';
import { cueShows, fadeStops, holdsBlack, fadeOpacityAt, type ScreenFade } from '../fadeCue';
import { capLines, bandTopFraction, bandAvoids, wrappedLineCount, cornerCovers, portraitPlace, stickySide, stickyPortraitSide, PORTRAIT_BAND_W, portraitBandBoxes, portraitBandHides, bandBoxes, chooseEdge, keepOffThings, covers, HIDES_HERO, slideAside, slideAsidePortrait, zoomBox, topBandAt, type FigureBox } from '../subtitleBand';
import { stopAllAudio, trackAudioContext, openGate, closeGate } from '../audioBus';
import type { CharacterPlacement, Condition, DevSkip, Facing, Password, Adventure, AdventureObject, TutorialTrigger, WalkArea } from '../engine/types';
import { heroFigureBox } from '../engine/hitbox';
import { heroOwnsClick, onHeroPixels } from '../heroHit';
import { depthScaleAt, facingFromDelta, findPath, isOnFloor, pathLength, pointAlong, resolveFacing, type Pt } from '../engine/walkable';
import { AdventureEngine, wordCount, type EngineSnapshot } from '../engine/AdventureEngine';
import { resolveAsset } from '../engine/assetResolver';
import { BackBar, GameView } from './GameView';
import { CHOICE_ACTION, clickActionKey, emptyClickWalks, isNextLineClick, moveOnThing } from '../clickAction';
import { quickExitAllowed } from '../quickExit';
import { TRAY_FOLD_START, trayFoldTurn } from '../trayFold';
import { type HeldClick, heldClickTurn, heroClickIsEmpty, holdsForMoment, lockedLineHoldsClick, momentHoldsClick, thingClickIsEmpty } from '../heldClick';
import { openingSkipStep, startOpeningSkip, type OpeningSkip } from '../openingSkip';
import { useCursors } from '../cursors';
import { CursorPanel } from './CursorPanel';
import { createPortal } from 'react-dom';
import { useItemCursor } from '../itemCursor';
import { IntroSequence } from './IntroSequence';
import { CharacterSprite } from './CharacterSprite';
import { IntroCinematic } from './IntroCinematic';
import { introSkipLands } from '../engine/introTimeline';
import { toggleFullscreen } from '../fullscreen';
import { InventoryPanel } from './InventoryPanel';
import { NoiseIndicator } from './NoiseIndicator';
import MeterGauge from './MeterGauge';
import { Journal } from './Journal';
import { CloseupOverlay } from './CloseupOverlay';
import { currentMusic } from '../engine/music';
import { PortraitFrame, portraitImages, preloadPortraits, portraitFrameHeight, PORTRAIT_MAX_H } from './PortraitFrame';
import { PIXEL_ART_CSS, pixelPushZoom, pixelStageScale } from '../pixelArt';
import { DialogueOverlay } from './DialogueOverlay';
import { menuWaits } from '../dialogueHold';
import { KeypadWidget, keypadKeys, keypadLength, type PadPress } from './KeypadWidget';
import { RhythmWidget } from './RhythmWidget';
import { EyeOpenTransition } from './EyeOpenTransition';
import { DevPanel } from './DevPanel';
import { TutorialCoach } from './TutorialCoach';
import { VerbNudge } from './VerbNudge';
import { clickableBoxes, nudgeSpot, NUDGE_BOX } from '../nudgePlace';
import { statusPx } from '../hudType';
import { captionDue, captionReadingMs, watchCaption, endCardDue, watchEndCard } from '../captionTime';
import { advanceWalk, walkFrame, fadeOutOpacity } from '../engine/walkStep';
import { inDeathHold, isTypingTarget, newWheelState, stepVerb, verbForKey, verbsLearnt, wheelVerbStep } from '../verbInput';
import { PasswordReveal, PasswordScreen, codeLength, wrongCodeLine, type ReachedCode } from './PasswordScreen';
import { findPassword, loadReachedCodes, passwordList, saveReachedCodes, startingPassword } from '../engine/passwords';
import { codeBannerClose, codeBannerMayShow } from '../codeBanner';
import { endBonusLine, secretToast, secretsTally } from '../scoreLines';
import { SaveScreen } from './SaveScreen';
import { GameTracker, telemetry } from '../telemetry';
import { latestSave, listSaves, recordFinish, recordSecrets, saveFits, saveReady, savesOn, writeSave, type SaveEntry } from '../saves';
import { EndScreen } from './EndScreen';
import { CoopSession, SUGGEST_MS, type Suggestion } from '../coop/session';
import type { Transport } from '../coop/transport';
import { keySkip } from '../coop/keySkip';
import type { Cmd, Control, Mode, OpenState, PadState, Player, Stamp, Verb } from '../coop/protocol';
import { OPENING, SUGGESTABLE } from '../coop/protocol';
import { PLAYER_COLOURS } from '../coop/protocol';
import { adventureHash, stateHash } from '../coop/stateHash';
import { dialogueKey, snapshotFits, validateCmd } from '../coop/validate';
import { CoopChip, RemoteCursors, SuggestionMarks, suggestionText, type RemoteCursor, type ShownSuggestion } from '../coop/CoopLayer';
import { displayName } from '../coop/labels';
import { CoopWaiting } from '../coop/CoopWaiting';
import { whenSettled } from '../coop/hostMidGame';
import { TestStartsPanel } from './TestStartsPanel';
import { loadTestStarts, fullSnap, startHoldsItems, type TestStart } from '../testStarts';
import { heroMouthMoves, npcMouthNames, unnamedClipMoves, startMouth, tapLevel, flapLevel, type MouthLine, type SpeakerNames } from '../talkSignal';
import { uiSoundFile } from '../uiSound';
import { trayPlacement, coversAny, tabSide, tabCandidates, trayPlaceHeld, type TrayPlace, type PxBox } from '../itemTray';
/** A touch screen (no hover, a coarse pointer): the item tip says "tap" there (itemTip.ts). */
const TOUCH_SCREEN = typeof window !== 'undefined' && !!window.matchMedia?.('(hover: none) and (pointer: coarse)').matches;

interface AdventurePlayerProps {
  adventure: Adventure;
  onExit: () => void;
  /** Continue: start from this adventure's newest save (saves.latestSave), past the opening. */
  startSave?: boolean;
  /** Start from this password (setting.passwords id): a fresh game in its state, past the opening. */
  startPassword?: string;
  /** Play together (docs/STEAM.md → Part 3): this player hosts, or follows `hostId`'s game, from the start. */
  coop?: CoopSetup;
  /** ☰ Play together, offered when this game played alone can start hosting mid-game (the desktop app with Steam, or a
   *  tabs lobby; App.tsx): the co-op setup the game switches to, kept as it is, or null. */
  startCoop?: () => Promise<CoopSetup | null>;
  /** What ☰'s Exit and the end card's Main menu say ("Back to the lobby" in a lobby game). */
  exitLabel?: string;
}

/** A box an element is drawn in (offset box, CSS px) and a ref that keeps it current as the element resizes. */
function useBoxRef(): [{ x: number; y: number; w: number; h: number } | null, (el: HTMLDivElement | null) => void] {
  const [rect, setRect] = useState<{ x: number; y: number; w: number; h: number } | null>(null);
  const obs = useRef<ResizeObserver | null>(null);
  const ref = useCallback((el: HTMLDivElement | null) => {
    obs.current?.disconnect();
    obs.current = null;
    if (!el) { setRect(null); return; }
    const read = () => setRect((r) => {
      const n = { x: el.offsetLeft, y: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight };
      return r && r.x === n.x && r.y === n.y && r.w === n.w && r.h === n.h ? r : n;
    });
    read();
    if (typeof ResizeObserver !== 'undefined') { obs.current = new ResizeObserver(read); obs.current.observe(el); }
  }, []);
  return [rect, ref];
}

export interface CoopSetup {
  transport: Transport;
  role: 'host' | 'guest';
  name: string;
  hostId?: string;
  /** Host: open the invite (Steam's overlay); absent where there is nothing to open. */
  onInvite?: () => void;
  /** The session ended or the player left co-op. */
  onEnd?: (reason: string) => void;
  /** Host: the players to wait for (the lobby's, by transport id) before the game and its opening start. */
  expect?: { id: string; name: string }[];
  /** Host: how the group plays. 'driver' (the default): one player drives, the others' clicks are suggestions the
   * driver can take; the wheel is passed around. 'free': everyone's clicks play. */
  mode?: 'driver' | 'free';
}

/** A fresh engine: the game's start, or a password's state (past the opening, see AdventureEngine.startFromPassword). */
/** A game loaded from a save (☰ Restore, the card's Continue): begun, then put back exactly as saved (restore()
 *  drops the opening's lines, timers and sounds). Codes this player has reached already show no banner again (the
 *  player's quietCodes). */
function restoredEngine(adventure: Adventure, snap: EngineSnapshot): AdventureEngine {
  const e = new AdventureEngine(adventure, { begin: false });
  e.beginGame();
  if (e.getCutscene()) e.finishCutscene();
  e.restore(snap);
  e.takePasswordReveals();
  return e;
}

function freshEngine(adventure: Adventure, password?: Password | null): AdventureEngine {
  if (!password) return new AdventureEngine(adventure);
  const e = new AdventureEngine(adventure, { begin: false });
  e.startFromPassword(password);
  return e;
}


const styles: Record<string, CSSProperties> = {
  container: {
    minHeight: '100vh',
    backgroundColor: '#0d0d0a',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    paddingTop: '8px',
    overflowY: 'auto' as const,
  },
  titleBar: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    width: '960px',
    padding: '8px 0',
    marginBottom: '4px',
  },
  titleLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  title: {
    fontSize: '1rem',
    fontFamily: '"Georgia", serif',
    color: '#c0a030',
    letterSpacing: '2px',
  },
  /** setting.secrets: the quiet toast as one is found (top centre, warm gold, gone in about 4 s) */
  secretToast: {
    position: 'fixed', left: '50%', top: '12px', transform: 'translateX(-50%)', zIndex: 54, padding: '7px 18px', borderRadius: '999px',
    background: 'rgba(42,26,10,0.9)', border: '1px solid #d8b060', color: '#ffe9b0', fontSize: '14px', letterSpacing: '0.4px', fontStyle: 'italic',
    boxShadow: '0 4px 16px rgba(0,0,0,0.45)', pointerEvents: 'none', maxWidth: '90vw', textAlign: 'center', animation: 'ae-secret-toast 4.2s ease forwards',
  } as React.CSSProperties,
  codeToast: {
    position: 'fixed', left: '50%', top: '12px', transform: 'translateX(-50%)', zIndex: 55, padding: '8px 18px', borderRadius: '4px',
    background: 'rgba(16,26,72,0.94)', border: '2px solid #9fb4ff', color: '#fff6d0', fontSize: '14px', letterSpacing: '0.5px',
    boxShadow: '0 6px 20px rgba(0,0,0,0.5)', pointerEvents: 'none', maxWidth: '90vw', textAlign: 'center',
  },
  chromeButton: {
    padding: '4px 16px',
    fontSize: '12px',
    fontFamily: 'monospace',
    color: '#6a5a3a',
    backgroundColor: 'transparent',
    // longhands, never the `border` shorthand: the menu's buttons set borderColor over it (React warns on the mix when
    // a style changes, as the ☰ menu returns to the doors: the menu suite failed on it now and then)
    borderWidth: 1, borderStyle: 'solid', borderColor: '#2a2018',
    borderRadius: '3px',
    cursor: 'pointer',
  },
  gameArea: {
    position: 'relative' as const,
    width: '960px',
    overflow: 'hidden' as const,
  },
  bottomHud: {
    position: 'absolute' as const,
    bottom: 0,
    left: 0,
    right: 0,
    zIndex: 15,
    display: 'flex',
    flexDirection: 'column' as const,
    pointerEvents: 'none' as const,
  },
  inputLock: { position: 'absolute', inset: 0, zIndex: 2500, background: 'transparent' },
  viewportSkip: {
    // top right, under the menu: the bottom corner belongs to the room name and the hint button
    position: 'absolute', right: '16px', top: '44px', background: 'rgba(8,8,6,0.6)', border: '1px solid rgba(160,130,60,0.6)',
    color: '#e0c060', fontFamily: 'monospace', fontSize: '12px', letterSpacing: '1px', padding: '6px 12px',
    borderRadius: '4px', cursor: 'pointer', zIndex: 55,
  },
  // Full-screen play: the picture fills the window, controls are small and translucent at its edges.
  fsContainer: { position: 'fixed', inset: 0, background: '#000', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'clip' },   // clip, not hidden: the blurred backdrop reaches 40 px past each edge, and a hidden box can still be scrolled (focus, a hint) — the picture jumped 40 px
  fsAmbient: {
    position: 'absolute', inset: '-40px', backgroundSize: 'cover', backgroundPosition: 'center',
    filter: 'blur(28px) brightness(0.32) saturate(1.2)', pointerEvents: 'none',
  },
  fsStage: { position: 'relative', width: 'min(100vw, calc(100vh * 16 / 9))', aspectRatio: '16 / 9', overflow: 'hidden' },
  fsTop: {
    position: 'absolute', top: 0, left: 0, right: 0, zIndex: 70, display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    padding: '8px 64px 8px 12px', pointerEvents: 'none',   // the top-right corner stays picture (right-click there changes the verb); the verb label sits below this row
  },
  fsTopLeft: { pointerEvents: 'auto', opacity: 0.85 },
  fsStatus: {
    display: 'inline-block', marginLeft: 0, fontSize: '13px', color: '#e0d0a8', background: 'rgba(8,8,6,0.6)',
    // the HUD's own type (the room name's serif), figures in even widths so a ticking clock doesn't jitter
    fontFamily: '"Georgia", serif', fontVariantNumeric: 'tabular-nums',
    border: '1px solid rgba(120,100,60,0.5)', borderRadius: '4px', padding: '4px 9px', letterSpacing: '0.5px',
  },
  fsButton: {
    pointerEvents: 'auto', background: 'rgba(8,8,6,0.55)', borderWidth: 1, borderStyle: 'solid', borderColor: 'rgba(120,100,60,0.45)', color: '#b8a878',
    fontFamily: 'monospace', fontSize: '13px', padding: '5px 10px', borderRadius: '4px', cursor: 'pointer', backdropFilter: 'blur(2px)',
  },
  fsMenu: {
    position: 'absolute', top: 44, right: 64, zIndex: 80, minWidth: 210, padding: '12px', borderRadius: '6px',
    background: 'rgba(10,9,7,0.94)', border: '1px solid rgba(120,100,60,0.5)', boxShadow: '0 6px 24px rgba(0,0,0,0.6)',
    maxHeight: 'calc(100% - 56px)', overflowY: 'auto', boxSizing: 'border-box',   // a long menu on a short window scrolls inside itself
  },
  // a short window: the panel from just under the ☰ to the foot, and its buttons a little tighter (still 13 px text)
  fsMenuShort: { top: 40, right: 56, padding: '8px 10px', maxHeight: 'calc(100% - 46px)' },
  fsMenuButtonShort: { padding: '4px 12px', fontSize: '13px' },
  // the cue at the foot of a menu that scrolls: stuck to the panel's visible bottom over a fade, a tap scrolls on
  fsMenuMore: {
    position: 'sticky', bottom: 0, display: 'block', width: '100%', margin: '-6px 0 0', padding: '18px 0 4px',
    border: 'none', cursor: 'pointer', textAlign: 'center', fontSize: '13px', letterSpacing: 1,
    fontFamily: '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif', color: '#f0d27a',
    background: 'linear-gradient(to bottom, rgba(10,9,7,0), rgba(10,9,7,0.97) 55%)',
  },
  // the ☰ menu's buttons: light text at 14 px (the old 12 px brown on black read at about 2.9:1)
  fsMenuButton: {
    padding: '6px 14px', fontSize: '14px', fontFamily: '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif',
    color: '#eadfbd', backgroundColor: 'rgba(255,255,255,0.03)', borderWidth: 1, borderStyle: 'solid', borderColor: 'rgba(170,145,90,0.6)', borderRadius: '4px', cursor: 'pointer',
  },
  fsMenuNote: { fontSize: '13px', lineHeight: 1.45, fontFamily: '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif', color: '#d8cba4' },
  fsTray: {
    position: 'absolute', left: 12, bottom: 50, zIndex: 70, maxWidth: 'min(720px, 70%)', borderRadius: '6px',
    background: 'rgba(10,9,7,0.9)', border: '1px solid rgba(120,100,60,0.45)', boxShadow: '0 6px 24px rgba(0,0,0,0.6)', overflow: 'hidden',
  },
  // Lines read like subtitles: see-through, and clicks go straight through them to the room
  // centred at the bottom, clear of the room name and hint button in the bottom-right corner
  fsLines: { position: 'absolute', left: '20%', right: '20%', bottom: 14, zIndex: 65, pointerEvents: 'none' },
  // beside an open widget (keypad, rhythm): the panel is ~380 px wide and centred, so the line keeps to the left of it
  fsLinesBeside: { left: '2%', right: 'auto', width: 'max(200px, calc(50% - 240px))', bottom: '6%' },
  fsUsing: {
    position: 'absolute', top: '12%', left: '50%', transform: 'translateX(-50%)', zIndex: 66, pointerEvents: 'none', whiteSpace: 'nowrap',
    background: 'rgba(8, 7, 5, 0.78)', border: '1px solid rgba(160, 130, 60, 0.55)', borderRadius: '6px', padding: '4px 14px',
    fontFamily: '"Georgia", serif', color: '#e8d8a8', textShadow: '0 1px 2px #000',
  },
  // message.position "top": the band sits at the top of the picture, clear of action in the bottom third
  fsLinesTop: { bottom: 'auto', top: '9%' },
  fsItemsCollapse: {
    display: 'block', marginBottom: '4px', padding: '3px 8px', pointerEvents: 'auto', fontFamily: '"Georgia", serif', color: '#e8d6a0',
    background: 'rgba(10,8,5,0.75)', border: '1px solid rgba(217,181,74,0.45)', borderRadius: '5px', cursor: 'pointer', whiteSpace: 'nowrap',
  },
  fsSoftPanel: {
    // a feathered dark pool behind the words: invisible on dark rooms, enough to keep them readable over a white hull
    background: 'radial-gradient(ellipse at center, rgba(0,0,0,0.5) 0%, rgba(0,0,0,0.34) 45%, rgba(0,0,0,0.12) 68%, rgba(0,0,0,0) 82%)', borderRadius: '28px',
    textAlign: 'center', textShadow: '0 0 3px #000, 0 0 2px #000, 1px 1px 0 #000, -1px -1px 0 #000, 1px -1px 0 #000, -1px 1px 0 #000, 0 2px 8px rgba(0,0,0,0.8)',
  },
  // setting.subtitle_style "box": a Sierra (King's Quest) talk box: a mostly opaque dark panel (88%) with a thin double rule,
  // sized to the words and centred at the bottom; the speaker's name sits small at its top left
  fsBoxPanel: {
    background: 'rgba(10, 10, 26, 0.88)', border: '3px double rgba(236, 226, 196, 0.9)', borderRadius: '4px',
    boxShadow: '0 2px 10px rgba(0,0,0,0.45), inset 0 0 0 1px rgba(0,0,0,0.6)', textAlign: 'left', textShadow: '1px 1px 0 #000', width: 'fit-content',
  },
  fsBoxSpeaker: {
    fontFamily: '"Georgia", serif', fontWeight: 'bold', letterSpacing: '1px', color: '#f0c85a', lineHeight: 1.2, textShadow: '1px 1px 0 #000',
  },
  fsMessagePanel: {
    background: 'rgba(4, 3, 2, 0.9)', border: 'none', borderTop: 'none', borderRadius: '6px',
    maxHeight: '42%', cursor: 'inherit', textShadow: '1px 1px 0 #000',
  },
  // a slim icon strip flush with the right edge, so it hides as little of the room as possible
  // open, the strip hangs from the same spot as the closed tab (so it never jumps out from under the mouse), wrapping
  // into more columns before the bottom of the picture
  fsItems: {
    position: 'absolute', right: 6, top: '14%', bottom: '11%', display: 'flex', flexDirection: 'column', alignItems: 'flex-end', zIndex: 70,   // ends above the room name and ? row
    borderRadius: '6px', pointerEvents: 'none',   // only the item buttons take clicks (InventoryPanel)
  },
  // closed, the tab sits high on the right edge, under the ☰ menu, clear of things painted mid-wall on the right
  fsItemsClosed: {
    position: 'absolute', right: 6, top: '14%', zIndex: 70,
    borderRadius: '6px', pointerEvents: 'none',   // only the item buttons take clicks (InventoryPanel)
  },
  // the tab before the player has opened the items once: full strength, a gold rim
  fsItemsTabNew: { background: 'rgba(18, 13, 6, 0.9)', borderColor: 'rgba(230, 190, 80, 0.9)', color: '#f6dc80', boxShadow: '0 0 8px rgba(0,0,0,0.7)' },
  fsItemsTab: {
    pointerEvents: 'auto', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2, padding: '10px 8px', cursor: 'pointer',
    background: 'rgba(10, 9, 7, 0.72)', borderWidth: 1, borderStyle: 'solid', borderColor: 'rgba(120, 100, 60, 0.55)', borderRadius: '6px',
    fontFamily: '"Georgia", serif', color: '#e0c060', letterSpacing: '1px',
  },
  fsItemsHead: { fontFamily: 'monospace', fontSize: '11px', letterSpacing: '2px', textTransform: 'uppercase', color: '#8a7a5a', padding: '6px 8px 0' },
  messagePanel: {
    width: '960px',
    padding: '10px 16px',
    backgroundColor: '#0d0d0a',
    borderTop: '1px solid #2a2018',
    cursor: 'pointer',
    maxHeight: '120px',
    overflowY: 'auto' as const,
    boxSizing: 'border-box' as const,
  },
  messageText: {
    fontSize: '14px',
    fontFamily: '"Georgia", serif',
    color: '#e0d0a0',
    lineHeight: '1.6',
    margin: '0 0 4px',
  },
  dismissHint: {
    fontSize: '11px',
    fontFamily: 'monospace',
    color: '#3a3020',
    textAlign: 'right' as const,
    marginTop: '4px',
  },
  ambientPanel: {
    width: '960px',
    padding: '8px 16px',
    fontSize: '13px',
    fontFamily: '"Georgia", serif',
    color: 'rgba(90, 74, 48, 0.5)',
    fontStyle: 'italic',
    backgroundColor: '#0d0d0a',
    boxSizing: 'border-box' as const,
  },
  tabRow: {
    display: 'flex',
    justifyContent: 'space-between',
    pointerEvents: 'none' as const,
    padding: '0 4px',
  },
  inventoryTab: {
    padding: '3px 12px',
    fontSize: '11px',
    fontFamily: 'monospace',
    backgroundColor: 'transparent',
    border: 'none',
    cursor: 'pointer',
    letterSpacing: '1px',
    transition: 'color 0.2s ease',
  },
  hintCorner: { display: 'flex', alignItems: 'center', gap: '8px', pointerEvents: 'none' as const },
  // outlined words beside the hint button, never in the subtitle's centre lane (full screen adds a dark plate: roomNameFit)
  roomName: {
    marginBottom: '9px', maxWidth: '17vw', whiteSpace: 'nowrap' as const,
    overflow: 'hidden' as const, textOverflow: 'ellipsis' as const,
    fontSize: '13px', lineHeight: '17px', fontFamily: '"Georgia", serif', fontStyle: 'italic', letterSpacing: '1px', color: 'rgba(236, 215, 154, 0.8)',
    textShadow: '0 0 3px #000, 0 0 2px #000, 0 1px 2px #000', pointerEvents: 'none' as const, transition: 'opacity 0.3s',
  },
  hintTab: {
    pointerEvents: 'auto' as const,
    width: '24px',
    height: '24px',
    margin: '0 8px 8px 0',
    padding: 0,
    fontSize: '15px',
    fontWeight: 'bold',
    lineHeight: '22px',
    fontFamily: '"Georgia", serif',
    color: '#c0a030',
    backgroundColor: 'rgba(13, 11, 6, 0.78)',
    border: '1.5px solid rgba(192, 160, 48, 0.85)',
    borderRadius: '50%',
    cursor: 'pointer',
    transition: 'color 0.2s ease',
  },
  lockPing: {
    position: 'absolute', transform: 'translate(-50%, -130%)', padding: '4px 12px', borderRadius: 14, whiteSpace: 'nowrap',
    background: 'rgba(40, 26, 10, 0.82)', border: '1px solid rgba(255, 220, 140, 0.6)', color: '#ffe7a8',
    fontFamily: '"Georgia", serif', fontSize: '15px', pointerEvents: 'none', animation: 'ae-lock-ping 1.4s ease-out both',
  },
  itemTip: {
    position: 'absolute', top: 56, left: '50%', transform: 'translateX(-50%)', zIndex: 40, maxWidth: 560, textAlign: 'center',
    padding: '4px 14px', color: '#e8d8a8', fontFamily: '"Georgia", serif', fontStyle: 'italic', fontSize: '14px', lineHeight: 1.4, pointerEvents: 'none',
    textShadow: '0 0 3px #000, 0 0 2px #000, 1px 1px 0 #000, -1px -1px 0 #000, 0 2px 8px rgba(0,0,0,0.8)',
  },
  score: { fontSize: '11px', fontFamily: 'monospace', color: '#8a7a5a', letterSpacing: '1px', marginLeft: '12px' },
};

/** Seconds of play as m:ss (or h:mm:ss). */
/** prefers-reduced-motion: a hiding pose's exit steps are skipped (he walks off at once, as without them). */
const prefersReducedMotion = () => {
  try { return !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches; } catch { return false; }
};

function formatClock(seconds: number): string {
  const t = Math.floor(seconds);
  const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), sec = String(t % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`;
}

/** A game's exit cut, waiting a tick in case the same player mounts again straight away (StrictMode). */
let pendingExit = 0;

/** Ramp an audio element's volume to `to` over `ms`; with `stop`, pause and release it at the end (a fade out). */
function fadeAudio(a: HTMLAudioElement, to: number, ms: number, stop = false): void {
  const from = a.volume, t0 = performance.now();
  const prev = (a as unknown as { _fade?: number })._fade;
  if (prev) clearInterval(prev);
  const id = window.setInterval(() => {
    const k = Math.min(1, (performance.now() - t0) / Math.max(1, ms));
    const eased = k * k * (3 - 2 * k);   // smoothstep: no click at either end
    a.volume = Math.max(0, Math.min(1, from + (to - from) * eased));
    if (k >= 1) { clearInterval(id); if (stop) { a.pause(); a.src = ''; } }
  }, 40);
  (a as unknown as { _fade?: number })._fade = id;
}

export function AdventurePlayer({ adventure, onExit, startPassword, startSave, coop: coopAtStart, startCoop, exitLabel }: AdventurePlayerProps) {
  const startPw = useRef(startPassword ? startingPassword(adventure, startPassword) : null).current;
  // Continue (the card): the newest save, if this version of the adventure can still load it
  const startSv = useRef((() => {
    if (!startSave || startPw || !savesOn(adventure)) return null;
    const e = latestSave(adventure.metadata.id);
    return e && saveFits(adventure, e) ? e : null;
  })()).current;
  const engineRef = useRef<AdventureEngine>(null as unknown as AdventureEngine);
  // the subtitle band's side, kept for as long as one line is up (subtitleBand.stickySide)
  const lineSideRef = useRef<{ key: string; top: boolean } | null>(null);
  const lineAsideRef = useRef<{ key: string; aside: { x0: number; x1: number } | null } | null>(null);
  const portraitSideRef = useRef<{ who: string; view: string; side: 'left' | 'right' } | null>(null);
  // the meters panel's and the items tray's drawn boxes (CSS px, in the stage), so a top caption keeps clear of them
  // (subtitleBand.topBandAt) and a line slid aside stops short of the tray
  const [meterRect, meterRef] = useBoxRef();
  const [trayRect, trayBoxRef] = useBoxRef();
  const trayRef = useCallback((el: HTMLDivElement | null) => { trayEl.current = el; trayBoxRef(el); }, [trayBoxRef]);
  // co-op: the game waits, untouched, until every player is here (the session's start); then all begin it together
  if (!engineRef.current) engineRef.current = startSv ? restoredEngine(adventure, startSv.snap)
    : (coopAtStart || adventure.setting.intro_scenes?.length) && !startPw ? new AdventureEngine(adventure, { begin: false })
    : freshEngine(adventure, startPw);
  /** Co-op's start gate: 'waiting' until every player is here; 'open' when the game starts with them all (the whole
   *  opening plays on every screen), 'late' for a player who joined a game already under way (no opening). */
  const [coopGate, setCoopGate] = useState<'off' | 'waiting' | 'open' | 'late'>(() => (coopAtStart ? 'waiting' : 'off'));
  const coopGateRef = useRef(coopGate);
  const gateWaiting = coopGate === 'waiting';
  const [, setVersion] = useState(0);
  const bump = useCallback(() => setVersion((v) => v + 1), []);
  // Anonymous play telemetry (telemetry.ts): this game's events. Started once at mount (StrictMode's second mount
  // cancels the first unmount's quit), observed on every render, told of undo, restores, hints and leaving.
  const trackRef = useRef<GameTracker | null>(null);
  if (!trackRef.current) trackRef.current = new GameTracker(adventure, { coop: !!coopAtStart });
  const track = trackRef.current;
  useEffect(() => {
    const t = trackRef.current!;
    t.attach(startPw ? 'code' : startSv ? 'continue' : 'fresh');
    const onHide = () => { if (document.visibilityState === 'hidden') t.quit('tab_hidden'); };
    const onGone = () => t.quit('closed');
    document.addEventListener('visibilitychange', onHide);
    window.addEventListener('pagehide', onGone);
    return () => { document.removeEventListener('visibilitychange', onHide); window.removeEventListener('pagehide', onGone); t.detach(); };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { trackRef.current?.observe(engineRef.current); });
  const leaveGame = useCallback(() => { trackRef.current?.quit('menu'); onExit(); }, [onExit]);

  const devParams = useRef((() => {
    const params = new URLSearchParams(window.location.search);
    const isDev = params.has('dev');
    return {
      startView: params.get('view'),
      // a game started from a password (setting.passwords) is past the opening too: no intro, prologue or wake-up
      skipIntro: params.has('skipIntro') || !!params.get('view') || isDev || !!startPassword || !!startSv,
      debug: params.has('debug') || isDev,
      isDev,
      forceTutorial: params.has('tutorial'),
      noPatrols: params.has('noPatrols'),
    };
  })());

  const dev = devParams.current;

  const [showIntro, setShowIntro] = useState(() => {
    if (dev.skipIntro) return false;
    // a playable prologue is the opening: the paged intro_text only shows without one
    return !!(adventure.setting.intro_scenes?.length || (!adventure.setting.prologue && adventure.setting.intro_text?.length));
  });
  // A playable prologue (setting.prologue): after the intro cinematic the game starts in the prologue's view, with no
  // wake-up; a play_cutscene with `wake: true` ends it. Skipped with the intro (?skipIntro, ?view, ?dev).
  const prologue = adventure.setting.prologue;
  const [prologueActive, setPrologueActive] = useState(() => !!prologue && !dev.skipIntro && !!adventure.views.find((v) => v.id === prologue.view));
  /** The prologue was played through to its cutscene (not skipped): "if_skipped" tutorial tips stay hidden. */
  const [prologuePlayed, setProloguePlayed] = useState(false);
  /** The wake-up staging (setting.wake) may run: at once without a prologue, after the prologue's cutscene with one. */
  const [wakeArmed, setWakeArmed] = useState(() => !prologueActive);
  /** A short fade up from black as the prologue's first view appears. */
  const [prologueFade, setPrologueFade] = useState(false);
  /** The cold open just cut into play: that one room change shows at once, with no fade from black. */
  const [seamlessCut, setSeamlessCut] = useState(false);
  /** The prologue's first view has been entered (until then the engine still sits in the start view). */
  const [prologueEntered, setPrologueEntered] = useState(false);
  // Players get full-screen play: the picture fills the window and the controls are small pop-overs at its edges.
  // ?dev (and ?framed) keep the framed layout with the title bar and panels, which the dev panel and the test suites use.
  const fullscreen = !dev.isDev && !new URLSearchParams(window.location.search).has('framed');
  const [stageScale, setStageScale] = useState(1);
  // the window's size in full screen: the item tray goes in the bars around the picture when they have room (itemTray.ts)
  const [fsWin, setFsWin] = useState(() => ({ w: typeof window !== 'undefined' ? window.innerWidth : 960, h: typeof window !== 'undefined' ? window.innerHeight : 540 }));
  // setting.pixel_art: hard, square pixels everywhere in the game while it is on screen
  useEffect(() => {
    if (!adventure.setting.pixel_art) return;
    const tag = document.createElement('style');
    tag.textContent = PIXEL_ART_CSS;
    document.head.appendChild(tag);
    document.body.dataset.pixelArt = '';
    return () => { tag.remove(); delete document.body.dataset.pixelArt; };
  }, [adventure.setting.pixel_art]);
  const [hudMenuOpen, setHudMenuOpen] = useState(false);
  const hudMenuOpenRef = useRef(false);
  hudMenuOpenRef.current = hudMenuOpen;   // a game of one: the clock (patrols, meters, clock events) waits while the ☰ menu is open
  const [controlsOpen, setControlsOpen] = useState(false);
  useEffect(() => { if (!hudMenuOpen) setControlsOpen(false); }, [hudMenuOpen]);
  // A ☰ menu taller than the window scrolls inside itself with a cue at its foot ("More ▾", a tap scrolls on) while
  // anything is below the fold (Tilly at 844x390, panel Dec 27 2026: it ran off at "Save game" with no sign of more)
  const hudMenuRef = useRef<HTMLDivElement | null>(null);
  const [hudMenuMore, setHudMenuMore] = useState(false);
  const checkHudMenuMore = useCallback(() => {
    const m = hudMenuRef.current;
    setHudMenuMore(!!m && m.scrollHeight - m.scrollTop - m.clientHeight > 6);
  }, []);
  useLayoutEffect(() => {
    if (!hudMenuOpen) { setHudMenuMore(false); return; }
    checkHudMenuMore();
    const m = hudMenuRef.current;
    if (!m || typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(checkHudMenuMore);
    ro.observe(m);
    Array.from(m.children).forEach((c) => ro.observe(c));
    return () => ro.disconnect();
  }, [hudMenuOpen, controlsOpen, fsWin.h, checkHudMenuMore]);
  // Esc closes the ☰ menu (before anything else reads the key)
  useEffect(() => {
    if (!hudMenuOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      e.preventDefault(); e.stopImmediatePropagation();
      setHudMenuOpen(false);
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [hudMenuOpen]);
  /** A click (or right-click) anywhere but the open ☰ menu and its button closes the menu and does nothing else:
   *  it never reaches the room, the items or a HUD button under it. */
  const closeMenuOnOutside = (e: React.MouseEvent) => {
    if (!hudMenuOpen || (e.target as HTMLElement).closest?.('[data-hud-menu-panel],[data-hud-menu]')) return;
    e.preventDefault(); e.stopPropagation();
    setHudMenuOpen(false);
  };
  // Passwords (setting.passwords): the codes revealed and waiting to be shown, the password screen, and the line that
  // says which code a game started from
  const hasPasswords = passwordList(adventure).length > 0;
  const [revealQueue, setRevealQueue] = useState<Password[]>([]);
  const revealing = revealQueue[0];
  const [codeScreenOpenRaw, setCodeScreenOpen] = useState(false);
  // ☰ Save game / Restore game (SaveScreen): pauses the game like the password screen
  const [saveScreen, setSaveScreen] = useState<'save' | 'restore' | null>(null);
  const codeScreenOpen = codeScreenOpenRaw || !!saveScreen;
  const codeScreenOpenRef = useRef(false);
  codeScreenOpenRef.current = codeScreenOpen;   // the game clock stops while it is open, like the journal
  const [codeToast, setCodeToast] = useState<string | null>(() => (startPw && !startPw.id.startsWith('dev_skip:') ? `Code accepted · ${startPw.title}` : startSv ? `Game restored · ${startSv.room}` : null));
  // The room name fades while the subtitle band or a speaker's portrait runs into it (measured after each render: the
  // band's size depends on its words, the screen and where it sits; a portrait framed in the bottom-right corner sat
  // over "Cell D-14, Night", Blackmarsh polish round 8); opacity only, so the name keeps its box and the measure
  // stays stable
  // The status chip ("Day 1 · Morning · …") fades the same way under the line, a portrait or an open conversation
  // panel: on a phone held sideways (844x390) it drew over the top-left corner of Ruiz's dialogue panel (Blackmarsh
  // polish round 9)
  const [nameUnderLine, setNameUnderLine] = useState(false);
  const [chipUnderLine, setChipUnderLine] = useState(false);
  const measureNameUnderLine = useCallback(() => {
    const under = (sel: string, over: string) => {
      const el = document.querySelector(sel);
      if (!el) return false;
      const a = el.getBoundingClientRect();
      return Array.from(document.querySelectorAll(over)).some((b) => {
        const r = b.getBoundingClientRect();
        return r.width > 1 && Math.min(a.right, r.right) - Math.max(a.left, r.left) > 0 && Math.min(a.bottom, r.bottom) - Math.max(a.top, r.top) > 0;
      });
    };
    const hit = under('[data-room-name]', '[data-subtitle-style], [data-portrait]');
    const chip = under('[data-status-line]', '[data-subtitle-style], [data-portrait], [data-dialogue-panel]');
    setNameUnderLine((was) => (was === hit ? was : hit));
    setChipUnderLine((was) => (was === chip ? was : chip));
  }, []);
  // after every render, and on a slow tick for what changes size without one (fonts loading, the window resizing)
  useLayoutEffect(measureNameUnderLine);
  // every speaker's face fetched while the opening plays, so a first line never shows an empty frame
  useEffect(() => { preloadPortraits(adventure.metadata.id, portraitImages(adventure)); }, [adventure]);
  useEffect(() => { const t = window.setInterval(measureNameUnderLine, 300); return () => window.clearInterval(t); }, [measureNameUnderLine]);
  useEffect(() => { if (!codeToast) return; const t = window.setTimeout(() => setCodeToast(null), 4500); return () => window.clearTimeout(t); }, [codeToast]);
  /** Every code this player has reached in this adventure: this game's and earlier games' (browser storage). */
  const reachedCodes = (): ReachedCode[] => {
    const got = new Set([...loadReachedCodes(adventure.metadata.id), ...engineRef.current.getRevealedPasswords()]);
    return passwordList(adventure).filter((p) => got.has(p.id)).map(({ id, title, code }) => ({ id, title, code }));
  };
  // The journal (setting.journal, default on): every line shown this game, so a faded subtitle can be read again.
  const journalOn = adventure.setting.journal !== false;
  const [journalOpen, setJournalOpen] = useState(false);
  const journalOpenRef = useRef(false);
  journalOpenRef.current = journalOpen;
  const closeJournal = useCallback(() => setJournalOpen(false), []);
  useEffect(() => {
    if (!journalOn) return;
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if ((e.key === 'j' || e.key === 'J') && !e.ctrlKey && !e.metaKey && !e.altKey && !/INPUT|TEXTAREA/.test(t.tagName)) {
        setJournalOpen(true);
        setHudMenuOpen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [journalOn]);
  // Full screen: the items fold into a small tab on the right edge (so they never cover the room); hover it or press I to open.
  const [itemsOpenRaw, setItemsOpen] = useState(false);
  // the item strip starts open (pinned) so it's in your face until you've used it; its ‹ button collapses it to the
  // tab, and clicking the tab pins it open again (hovering the tab only peeks)
  const [itemsPinned, setItemsPinned] = useState(true);
  // The strip starts pinned open. Once it holds more than five items (a second column would grow over the room), it
  // folds itself to its tab while the mouse is away, unless the player pinned it open himself (tab click or I).
  const playerPinned = useRef(false);
  /** The room (coverKey) where the pinned tray folded itself because it covered a thing there (itemTray.ts). */
  const [coverFolded, setCoverFolded] = useState<string | null>(null);
  /** The closed tab's spot (px from the picture's top, and the edge), clear of the room's things; null: its usual spot. */
  const [tabTop, setTabTop] = useState<{ top: number; side: 'left' | 'right' } | null>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const trayEl = useRef<HTMLDivElement | null>(null);
  const trayFoldRef = useRef(TRAY_FOLD_START);
  const overItems = useRef(false);
  const itemsCloseTimer = useRef(0);
  // Until the player has opened the items once (hover, tab or I), the tab stays at full strength: never dimmed with the
  // idle HUD, a brighter rim. A game's first foothold can be the item already in his pocket (Halfmoon's wet matches),
  // and a half-faded tab against a pale wall read as nothing there (Halfmoon's first-room panel).
  const [itemsSeen, setItemsSeen] = useState(false);
  const openItems = useCallback(() => { clearTimeout(itemsCloseTimer.current); setItemsOpen(true); setItemsSeen(true); }, []);
  const closeItemsSoon = useCallback(() => { clearTimeout(itemsCloseTimer.current); itemsCloseTimer.current = window.setTimeout(() => setItemsOpen(false), 350); }, []);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if ((e.key === 'i' || e.key === 'I') && !e.ctrlKey && !e.metaKey && !e.altKey && !/INPUT|TEXTAREA/.test(t.tagName)) { setItemsSeen(true); setItemsPinned((p) => { playerPinned.current = !p; return !p; }); setItemsOpen(false); }
    };
    window.addEventListener('keydown', onKey);
    return () => { window.removeEventListener('keydown', onKey); clearTimeout(itemsCloseTimer.current); };
  }, []);
  // setting.hotspot_reveal (default on): hold Tab (or Space, when no close-up, conversation or puzzle is open) to mark
  // every thing in the room you can click; the ☰ menu's entry shows them for a few seconds.
  const revealOn = adventure.setting.hotspot_reveal !== false;
  const [revealHeld, setRevealHeld] = useState(false);
  const [revealFlash, setRevealFlash] = useState(0);
  const overlayOpenRef = useRef(false);
  useEffect(() => {
    if (!revealOn) return;
    const isKey = (e: KeyboardEvent) => e.key === 'Tab' || (e.key === ' ' && !overlayOpenRef.current);
    const down = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (!isKey(e) || e.ctrlKey || e.metaKey || e.altKey || /INPUT|TEXTAREA|BUTTON|SELECT/.test(t.tagName)) return;
      e.preventDefault();
      setRevealHeld(true);
    };
    const up = (e: KeyboardEvent) => { if (e.key === 'Tab' || e.key === ' ') setRevealHeld(false); };
    const blur = () => setRevealHeld(false);
    window.addEventListener('keydown', down);
    window.addEventListener('keyup', up);
    window.addEventListener('blur', blur);
    return () => { window.removeEventListener('keydown', down); window.removeEventListener('keyup', up); window.removeEventListener('blur', blur); };
  }, [revealOn]);
  useEffect(() => {
    if (!revealFlash) return;
    const t = window.setTimeout(() => setRevealFlash(0), 2600);
    return () => window.clearTimeout(t);
  }, [revealFlash]);
  // Real browser full screen (☰ menu or F); the controls fade while the mouse rests, so the painting has the screen.
  const [isFullscreen, setIsFullscreen] = useState(() => !!document.fullscreenElement);
  const [hudIdle, setHudIdle] = useState(false);
  const idleTimer = useRef(0);
  useEffect(() => {
    if (!fullscreen) return;
    const onFs = () => setIsFullscreen(!!document.fullscreenElement);
    const wake = () => { setHudIdle(false); clearTimeout(idleTimer.current); idleTimer.current = window.setTimeout(() => setHudIdle(true), 3000); };
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if ((e.key === 'f' || e.key === 'F') && !e.ctrlKey && !e.metaKey && !e.altKey && !/INPUT|TEXTAREA/.test(t.tagName)) toggleFullscreen();
    };
    document.addEventListener('fullscreenchange', onFs);
    window.addEventListener('mousemove', wake);
    window.addEventListener('keydown', onKey);
    wake();
    return () => { document.removeEventListener('fullscreenchange', onFs); window.removeEventListener('mousemove', wake); window.removeEventListener('keydown', onKey); clearTimeout(idleTimer.current); };
  }, [fullscreen]);
  useEffect(() => {
    if (!fullscreen) return;
    const pa = adventure.setting.pixel_art;
    const fit = () => {
      const w = Math.min(window.innerWidth, (window.innerHeight * 16) / 9);
      setStageScale(pa ? pixelStageScale(pa, w, window.devicePixelRatio || 1) : w / 960);
      setFsWin((o) => (o.w === window.innerWidth && o.h === window.innerHeight ? o : { w: window.innerWidth, h: window.innerHeight }));
    };
    fit();
    window.addEventListener('resize', fit);
    return () => window.removeEventListener('resize', fit);
  }, [fullscreen]);
  const [eyeOpen, setEyeOpen] = useState(false);
  const [skipEyeTransition, setSkipEyeTransition] = useState(() => dev.skipIntro);
  // A paged intro staged over the start room with the player standing in it ends on the room itself: no fade from black.
  const [stagedIntro] = useState(() => !!(adventure.setting.intro_text?.length && !adventure.setting.intro_scenes?.length && !adventure.setting.prologue
    && adventure.setting.intro_backdrop !== false && adventure.setting.intro_figure !== false
    && adventure.views.find((v) => v.id === adventure.setting.initial_view)?.character && adventure.character));
  const simpleVerbs = !!adventure.setting.simple_verbs;   // one smart click (auto) before look/move/hand/talk
  const [activeVerb, setActiveVerb] = useState(simpleVerbs ? 'auto' : 'look');
  const plainVerb = activeVerb === 'auto' ? 'look' : activeVerb;   // what an auto click on nothing means
  const [selectedItem, setSelectedItem] = useState<string | null>(null);
  // the menu's ♪ Sound off (AdventureLoader's MENU_SOUND_KEY, 'ae.menu.sound') carries into the game
  const [muted, setMuted] = useState(() => { try { return window.localStorage.getItem('ae.menu.sound') === 'off'; } catch { return false; } });
  const [debugMode, setDebugMode] = useState(() => dev.debug);
  const [inventoryOpen, setInventoryOpen] = useState(false);
  const [combinedOnce, setCombinedOnce] = useState(false);
  /** The game as it was just before the player's latest action ("Undo last move" on a death screen). */
  const undoRef = useRef<EngineSnapshot | null>(null);

  // ── First-play tutorial (setting.tutorial) ────────────────────────────────
  const tutorialSteps = adventure.setting.tutorial?.steps ?? [];
  // Tips show in every new game. "Skip tutorial" hides them for this game only; the ☰ menu's Tips switch is the one
  // remembered choice (per adventure, in this browser).
  const tipsOffKey = `kq-tips-off:${adventure.metadata.id}`;
  const [tipsOff, setTipsOff] = useState(() => { try { return localStorage.getItem(tipsOffKey) === '1'; } catch { return false; } });
  // "nudge": no tip boxes, just a small right-click badge until the player has changed verbs a few times
  // On by default: every adventure teaches right-click this way unless it has tip boxes or turns it off.
  const nudgeMode = adventure.setting.verb_nudge !== false
    && (adventure.setting.tutorial?.style === 'nudge' || !(adventure.setting.tutorial?.steps?.length));
  const [verbCycles, setVerbCycles] = useState(0);
  // The verbs the player has acted with (clicked something with), for the nudge: it goes once he has used two
  // different verbs or changed verb three times (verbInput.ts verbsLearnt), not only after all four
  const [usedVerbs, setUsedVerbs] = useState<string[]>([]);
  const markVerbUsed = useCallback((v: string) => {
    if (['look', 'move', 'hand', 'talk'].includes(v)) setUsedVerbs((u) => (u.includes(v) ? u : [...u, v]));
  }, []);
  // (b) a right-click shows the new verb's icon large beside the pointer for a moment
  const pointerRef = useRef({ x: 0, y: 0 });
  useEffect(() => {
    const mv = (e: MouseEvent) => { pointerRef.current = { x: e.clientX, y: e.clientY }; };
    window.addEventListener('mousemove', mv, true);
    window.addEventListener('mousedown', mv, true);
    return () => { window.removeEventListener('mousemove', mv, true); window.removeEventListener('mousedown', mv, true); };
  }, []);
  const [verbFlash, setVerbFlash] = useState<{ n: number; x: number; y: number } | null>(null);
  useEffect(() => {
    if (!verbFlash) return;
    const t = window.setTimeout(() => setVerbFlash((f) => (f && f.n === verbFlash.n ? null : f)), 1000);
    return () => window.clearTimeout(t);
  }, [verbFlash]);
  const [nudgeReady, setNudgeReady] = useState(false);
  const [tutIndex, setTutIndex] = useState<number | null>(null);
  const tutRef = useRef<number | null>(null);
  tutRef.current = tutIndex;
  const finishTutorial = useCallback(() => { setTutIndex(null); }, []);
  // Tips marked `prologue: "only"` belong to the prologue; `"if_skipped"` ones repeat its lessons for a player who skipped it.
  const prologueRef = useRef({ active: prologueActive, played: prologuePlayed });
  prologueRef.current = { active: prologueActive, played: prologuePlayed };
  const stepApplies = useCallback((i: number) => {
    const st = tutorialSteps[i];
    if (!st) return false;
    if (st.prologue === 'only') return prologueRef.current.active;
    if (st.prologue === 'if_skipped') return !prologueRef.current.active && !prologueRef.current.played;
    return true;
  }, [tutorialSteps]);
  /** The first tip from `from` on that applies, or null. */
  const nextTip = useCallback((from: number) => {
    for (let j = from; j < tutorialSteps.length; j++) if (stepApplies(j)) return j;
    return null;
  }, [tutorialSteps.length, stepApplies]);
  const advanceTutorial = useCallback(() => {
    const i = tutRef.current;
    if (i === null) return;
    const j = nextTip(i + 1);
    if (j === null) finishTutorial();
    else setTutIndex(j);
  }, [nextTip, finishTutorial]);
  /** Tell the tutorial the player just did something; the current tip moves on if it was waiting for that (and showing). */
  const tutorialEvent = useCallback((t: TutorialTrigger) => {
    const i = tutRef.current;
    if (i !== null && tutorialSteps[i]?.done_when === t && engineRef.current.checkConditions(tutorialSteps[i].when)) advanceTutorial();
  }, [tutorialSteps, advanceTutorial]);
  // A tip waiting in a room the player has left (its `when` no longer holds) is passed over when a later one fits here:
  // a player who opened the panel without first drifting around still gets the panel's tip.
  const viewNow = engineRef.current.currentViewId;
  useEffect(() => {
    const i = tutRef.current;
    const eng = engineRef.current;
    if (i === null || eng.checkConditions(tutorialSteps[i]?.when)) return;
    for (let j = i + 1; j < tutorialSteps.length; j++) {
      if (stepApplies(j) && eng.checkConditions(tutorialSteps[j].when)) { setTutIndex(j); return; }
    }
  }, [viewNow, tutorialSteps, stepApplies]);
  // When the prologue ends, its own tips are dropped.
  useEffect(() => {
    if (prologueActive) return;
    const i = tutRef.current;
    if (i === null || stepApplies(i)) return;
    const j = nextTip(i);
    if (j === null) finishTutorial(); else setTutIndex(j);
  }, [prologueActive, stepApplies, nextTip, finishTutorial]);
  const [walkthroughHighlights, setWalkthroughHighlights] = useState<string[]>([]);
  const [devPanelOpen, setDevPanelOpen] = useState(() => dev.isDev);
  const audioRefs = useRef<HTMLAudioElement[]>([]);

  const engine = engineRef.current;
  const itemCursor = useItemCursor(engine, selectedItem);
  const cursorSet = useCursors(); // the worn cursor set (cursorChoice.ts): cosmetic only
  const [cursorsOpen, setCursorsOpen] = useState(false);
  const closeCursors = useCallback(() => setCursorsOpen(false), []);
  // ☰ → Test: go to a room… (a temporary testing aid: testStarts.ts, TEST_STARTS_ON; tools/test-starts.mjs)
  const [testStarts, setTestStarts] = useState<TestStart[] | null>(null);
  const [testStartsOpen, setTestStartsOpen] = useState(false);
  useEffect(() => {
    let live = true;
    void loadTestStarts(adventure).then((s) => { if (live) setTestStarts(s); });
    return () => { live = false; };
  }, [adventure]);
  (window as unknown as Record<string, unknown>).__engine = engine;
  (window as unknown as Record<string, unknown>).__bump = bump;
  (window as unknown as Record<string, unknown>).__setHighlights = (ids: string[]) => { setWalkthroughHighlights(ids); };
  (window as unknown as Record<string, unknown>).__setDebug = (on: boolean) => { setDebugMode(on); };
  // the tour's `hold`: an item in hand before a hover check (tools/playthrough/tour.cjs)
  (window as unknown as Record<string, unknown>).__holdItem = (id: string | null) => { setSelectedItem(id); };

  const [standingUp, setStandingUp] = useState(() => dev.skipIntro || prologueActive);
  const [introVoiceDurationMs, setIntroVoiceDurationMs] = useState<number | null>(null);

  const standupSet = adventure.character?.sprite_sets?.['standup'];
  const standupAnimMs = standupSet
    ? ((standupSet.columns ?? 1) / (standupSet.frame_rate || 3)) * 1000 + 200
    : 0;

  // Delayed effects (delay_then) change state between clicks: redraw when they fire.
  // A delayed traverse (a fall, a second leg of a stunt) starts here too, and delayed sounds play.
  useEffect(() => { engine.setChangeListener(() => onEngineChangeRef.current()); return () => engine.setChangeListener(null); }, [engine]);
  const savedCodes = useRef('');
  // a restored game: the codes this player had reached when it loaded show no banner when the engine finds them again
  const quietCodes = useRef<Set<string>>(new Set(startSv ? loadReachedCodes(adventure.metadata.id) : []));
  // A password reached (reveal_when came true after a move): show it, and remember it for this adventure's Codes.
  // A game started from a password remembers the codes it starts past, without showing them.
  useEffect(() => {
    if (!hasPasswords) return;
    const fresh = engine.takePasswordReveals();
    const ids = engine.getRevealedPasswords();
    if (ids.join() !== savedCodes.current) { savedCodes.current = ids.join(); saveReachedCodes(adventure.metadata.id, ids); }
    // setting.passwords_banner false: reached codes go to the journal and ☰ → Codes without a banner
    const shown = adventure.setting.passwords_banner === false ? [] : fresh.filter((p) => !quietCodes.current.has(p.id));
    if (shown.length) setRevealQueue((q) => [...q, ...shown]);
  });

  const hasIntroVoice = !!adventure.setting.sounds?.intro_voice;
  const voiceDurationValid = introVoiceDurationMs != null && introVoiceDurationMs > 0;
  const timingReady = !hasIntroVoice || introVoiceDurationMs != null;

  const wake = adventure.setting.wake;
  const voiceDelayMs = (wake?.voice_delay ?? 0) * 1000;
  // He gets up as the room description ends (or after 3 s without one).
  // wake.stand_by caps it: a long wake line keeps playing while he gets up.
  // wake.stand_from is the floor: a short wake line doesn't get him up before his eyes are open.
  const standupDelayMs = Math.max((wake?.stand_from ?? 0) * 1000, Math.min(
    voiceDurationValid ? Math.max(voiceDelayMs + introVoiceDurationMs - standupAnimMs, 2000) : (standupSet ? 3000 : 0),
    wake?.stand_by != null ? Math.max(0, wake.stand_by * 1000 - standupAnimMs) : Infinity));
  const fadeDurationMs = wake?.fade_seconds != null
    ? wake.fade_seconds * 1000
    : standupSet
      ? standupDelayMs + standupAnimMs
      : (voiceDurationValid ? introVoiceDurationMs : 4000);

  useEffect(() => {
    const introVoicePath = adventure.setting.sounds?.intro_voice;
    if (!introVoicePath) return;
    const audio = new Audio();
    audio.preload = 'metadata';
    let settled = false;
    const settle = (ms: number) => { if (!settled) { settled = true; setIntroVoiceDurationMs(ms); } };
    const onMeta = () => {
      const dur = audio.duration * 1000;
      settle(Number.isFinite(dur) && dur > 0 ? dur : -1);
    };
    const onError = () => settle(-1);
    audio.addEventListener('loadedmetadata', onMeta);
    audio.addEventListener('error', onError);
    audio.src = resolveAsset(adventure.metadata.id, introVoicePath);
    audio.load();
    // Some browsers (Safari, low-power modes) don't load an audio file's length until it plays.
    // Never let the wake-up wait on it: after 2 s, go ahead without knowing the length.
    const fallback = window.setTimeout(() => settle(-1), 2000);
    return () => {
      clearTimeout(fallback);
      audio.removeEventListener('loadedmetadata', onMeta);
      audio.removeEventListener('error', onError);
    };
  }, [adventure]);

  // Without a prologue to play (none, or skipped by ?skipIntro/?view/?dev), the game proper begins now.
  // In co-op it waits for the start gate (openCoopGate).
  // An opening cinematic (setting.intro_scenes) plays first: the game begins when it ends or is skipped
  // (handleIntroComplete, skipPrologue), so the first phase's lines, voices and music never play under it.
  const introHolds = showIntro && !!adventure.setting.intro_scenes?.length;
  useEffect(() => { if (!prologueActive && !introHolds && !coopGateRef.current.startsWith('w')) { engine.beginGame(); bump(); } }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (dev.startView) {
      engine.navigateToView(dev.startView);
      bump();
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const wakeViewRef = useRef<string | null>(null);   // the room he wakes in (the stand-up plays only there)
  useEffect(() => {
    if (!showIntro && wakeArmed && !eyeOpen && timingReady && !gateWaiting) {
      if (standupSet) {
        wakeViewRef.current = engine.getCurrentView().id;
        engine.setCharacterOverride({ sprite_set: 'standup', frame: 0 });
        bump();
      }
      setEyeOpen(true);
    }
  }, [showIntro, wakeArmed, eyeOpen, engine, bump, adventure, standupSet, timingReady, gateWaiting]);

  useEffect(() => {
    if (!eyeOpen || standingUp || !standupSet) return;
    const timer = setTimeout(() => {
      // he gets up where he woke; if he is somewhere else by now (a jump, ?view=), he is simply standing there
      if (engine.getCurrentView().id === wakeViewRef.current) engine.setCharacterOverride({ sprite_set: 'standup' });
      bump();
      setStandingUp(true);
    }, standupDelayMs);
    return () => clearTimeout(timer);
  }, [eyeOpen, standingUp, engine, bump, standupSet, standupDelayMs]);

  // An intro whose last scene cuts (transition "cut") lands on the first room's own picture: the wake-up then starts
  // from the room, not from black (no hold, no fade), so the cut is seamless. A prologue comes between them otherwise.
  const introScenes = adventure.setting.intro_scenes;
  const introCuts = !!introScenes?.length && introScenes[introScenes.length - 1].transition === 'cut' && !adventure.setting.prologue;
  const wakeHoldMs = introCuts ? 0 : (wake?.hold_seconds ?? 0.2) * 1000;
  // The wake-up opens on pure black: its first line (the narration's text) waits until the narrator starts speaking
  // (wake.voice_delay), or at least until the black hold ends, so no subtitle floats over the black on its own.
  const [wakeTextReady, setWakeTextReady] = useState(false);
  useEffect(() => {
    if (!eyeOpen) { setWakeTextReady(false); return; }
    const t = window.setTimeout(() => setWakeTextReady(true), Math.max(wakeHoldMs, adventure.setting.sounds?.intro_voice ? voiceDelayMs : 0));
    return () => clearTimeout(t);
  }, [eyeOpen, wakeHoldMs, voiceDelayMs, adventure]);
  const wakeQuiet = wakeArmed && !skipEyeTransition && !wakeTextReady;
  // The wake-up's black hold (wake.hold_seconds) is the game's first beat: only sound (the music, the room bed). Nothing
  // shows on the picture or around it (no status line, ☰, items, verb nudge, tips) and clicks do nothing, until the
  // room starts to fade up.
  const [wakeHoldDone, setWakeHoldDone] = useState(false);
  useEffect(() => {
    if (!eyeOpen) { setWakeHoldDone(false); return; }
    const t = window.setTimeout(() => setWakeHoldDone(true), wakeHoldMs);
    return () => clearTimeout(t);
  }, [eyeOpen, wakeHoldMs]);
  const wakeBlack = wakeArmed && !skipEyeTransition && !stagedIntro && !wakeHoldDone;
  /** The wake-up's fade from black has finished (co-op: the opening isn't over, so no state check, until it has). */
  const [wakeFaded, setWakeFaded] = useState(false);
  useEffect(() => { if (!eyeOpen) setWakeFaded(false); }, [eyeOpen]);
  const onWakeFaded = useCallback(() => setWakeFaded(true), []);
  (window as unknown as Record<string, unknown>).__wakeBlack = wakeBlack;

  // Full screen: lines are subtitles. Nothing to click away. A voiced line stays as long as its voice (and a short
  // beat after: a grunt doesn't hold its box, a slow read never loses its words); an unvoiced one, or one whose clip
  // never sounds (muted, blocked), for its reading time (captionTime.ts).
  const lineKey = fullscreen && !wakeQuiet ? engine.getMessages().join('\n') : '';
  useEffect(() => {
    if (!lineKey) return;
    const watch = watchCaption(performance.now(), lineKey.length, wordCount(lineKey));
    const t = window.setInterval(() => {
      const a = voiceRef.current;
      // these lines' own clip (playPendingSounds marks it), really sounding here, and still being said as the game
      // counts it (co-op: the host's word that the voice has ended ends the line here too, so the caption leaves
      // with the host's, whatever this screen's clip, started a moment later, is doing)
      const sounding = !!a && a.dataset.lineKey === lineKey && !a.paused && !a.ended && a.currentTime > 0 && engine.isTalking();
      if (!captionDue(watch, performance.now(), sounding)) return;
      window.clearInterval(t);
      if (engine.getMessages().join('\n') === lineKey) { engine.dismissMessages(); bump(); }
    }, 100);
    return () => window.clearInterval(t);
  }, [lineKey, engine, bump]);
  const cutscene = engine.getCutscene();
  /** A full-screen cinematic is up (the intro or a cutscene): the rooms' sound and the clock wait. */
  const cinematicUp = showIntro || !!cutscene;
  const prevAudioKey = useRef<string>('');
  /** Nothing from the rooms plays under a cinematic, nor from the start view in the moment before a prologue takes over. */
  /** view.enter_camera.quiet_seconds: the opening shot plays in silence until this clears. */
  const [cameraQuiet, setCameraQuiet] = useState(() => prologueActive && !!adventure.views.find((v) => v.id === prologue?.view)?.enter_camera?.quiet_seconds);
  const roomAudioHeld = cinematicUp || (prologueActive && !prologueEntered) || cameraQuiet || gateWaiting;
  // Room sound comes and goes with fades, never a hard cut: a long fade in when it returns after a cinematic or the
  // quiet before the game (the wake-up after the intro), a short one between rooms.
  // A browser that blocks sound until the player interacts (a game opened from a link) refuses the room's first
  // play(): try again on the first click or key, if that track is still the one that should be playing.
  const playOrWait = useCallback((a: HTMLAudioElement, stillWanted: () => boolean) => {
    a.play().catch(() => {
      const retry = () => {
        window.removeEventListener('pointerdown', retry, true);
        window.removeEventListener('keydown', retry, true);
        if (stillWanted() && a.paused) a.play().catch(() => {});
      };
      window.addEventListener('pointerdown', retry, true);
      window.addEventListener('keydown', retry, true);
    });
  }, []);
  const wasHeld = useRef(roomAudioHeld);
  const fadeInMs = useRef(1200);
  if (wasHeld.current !== roomAudioHeld) { if (wasHeld.current && !roomAudioHeld) fadeInMs.current = 4000; wasHeld.current = roomAudioHeld; }
  useEffect(() => {
    const view = engine.getCurrentView();
    const raw = view.ambient_audio ?? adventure.setting.ambient_audio;
    // nothing from the rooms plays while the intro is up (the intro has its own sound)
    const files = roomAudioHeld ? [] : raw ? (Array.isArray(raw) ? raw : [raw]) : [];
    const key = files.join('|');

    if (key === prevAudioKey.current) return;
    prevAudioKey.current = key;

    for (const a of audioRefs.current) fadeAudio(a, 0, 1200, true);
    audioRefs.current = [];

    if (files.length === 0) return;

    const adventureId = adventure.metadata.id;
    const elements: HTMLAudioElement[] = [];
    const inMs = fadeInMs.current; fadeInMs.current = 1200;
    for (const file of files) {
      const audio = new Audio(resolveAsset(adventureId, file));
      audio.loop = true;
      audio.volume = 0;
      audio.muted = muted;
      playOrWait(audio, () => audioRefs.current.includes(audio));
      fadeAudio(audio, 0.35, inMs);
      elements.push(audio);
    }
    audioRefs.current = elements;
  });

  // Music: its own channel. It only changes when the track does, so it carries on across rooms.
  const musicRef = useRef<HTMLAudioElement | null>(null);
  const [audioRun, setAudioRun] = useState(0);   // bumped by Restart: the music starts again even on the same track
  // re-read on every render, which every engine state change causes: setting.music_when turns the track on and off
  const musicFile = currentMusic(engine);
  // The opening's music, handed over as it ends (IntroCinematic onMusicHandoff): the room's music takes it from
  // there, a crossfade over HANDOFF_MS (or the same piece carries on), never a cut and a silence. Unclaimed (no music
  // in the first room, or its audio held), it fades out on its own.
  const introMusic = useRef<HTMLAudioElement | null>(null);
  const HANDOFF_MS = 4000;
  const handOffMusic = useCallback((audio: HTMLAudioElement, file: string) => {
    audio.dataset.file = file;
    introMusic.current = audio;
    setAudioRun((n) => n + 1);   // the music effect runs now and claims it
    window.setTimeout(() => {
      if (introMusic.current === audio) { introMusic.current = null; fadeAudio(audio, 0, HANDOFF_MS, true); }
    }, 1500);
  }, []);
  useEffect(() => () => { introMusic.current?.pause(); introMusic.current = null; }, []);
  useEffect(() => {
    const cur = musicRef.current;
    const handed = introMusic.current;
    if (!handed && cur && cur.dataset.file === (musicFile ?? '') && !roomAudioHeld) return;
    const keep = !!handed && !!cur && cur.dataset.file === (musicFile ?? '') && !roomAudioHeld;
    if (cur && !keep) { fadeAudio(cur, 0, handed ? HANDOFF_MS : 1500, true); musicRef.current = null; }
    if (!musicFile || roomAudioHeld) return;
    const target = adventure.setting.music_volume ?? 0.3;
    if (handed) {
      introMusic.current = null;
      if (handed.dataset.file === musicFile) {   // the same piece: it carries on, easing to the room's level
        handed.loop = true; handed.muted = muted;
        fadeAudio(handed, target, HANDOFF_MS);
        musicRef.current = handed;
        return;
      }
      fadeAudio(handed, 0, HANDOFF_MS, true);
      if (cur && cur.dataset.file === musicFile && musicRef.current === cur) {   // the room's piece already started under it
        fadeAudio(cur, target, HANDOFF_MS);
        return;
      }
    }
    const a = new Audio(resolveAsset(adventure.metadata.id, musicFile));
    a.dataset.file = musicFile; a.loop = true; a.volume = 0; a.muted = muted;
    playOrWait(a, () => musicRef.current === a);
    fadeAudio(a, target, handed ? HANDOFF_MS : Math.max(fadeInMs.current, 2000));
    musicRef.current = a;
  }, [musicFile, roomAudioHeld, muted, adventure, audioRun, playOrWait]);
  // Unmount: stop the music and forget it. Forgetting matters: React's StrictMode mounts, unmounts and remounts once,
  // and a paused track left in musicRef looked like "already playing this file" to the remount, so the room's music
  // stayed silent (play() interrupted by pause()). Now the remount starts it afresh.
  useEffect(() => () => {
    const m = musicRef.current;
    if (m) { m.pause(); musicRef.current = null; }
  }, []);

  useEffect(() => {
    for (const a of audioRefs.current) {
      a.muted = muted;
    }
    if (musicRef.current) musicRef.current.muted = muted;
  }, [muted]);

  const adventureId = adventure.metadata.id;

  const voiceRef = useRef<HTMLAudioElement | null>(null);
  /** The caption (lines joined) whose own voice clip last played to its end: the end screen needs no reading time for it. */
  const voiceDoneKey = useRef('');
  // Skipping talk (ADVENTURE_SCHEMA → Skipping talk): when the player last started something or a voice last began, so
  // a click right after (a double-click) never skips the line it has just started; and what his last action was.
  const lastSayAt = useRef(0);
  const lastAction = useRef('');

  // Lines the player must hear (message lock_input): while one's voice plays, and a moment after (so a
  // back-and-forth stays locked between lines), clicks in the picture are ignored.
  const [inputLocked, setInputLocked] = useState(false);
  const [lockPing, setLockPing] = useState<{ x: number; y: number; seq: number } | null>(null);
  useEffect(() => { if (!inputLocked) setLockPing(null); }, [inputLocked]);
  const inputLockedRef = useRef(false);
  inputLockedRef.current = inputLocked;
  // for the playthrough harness: it waits, like a player must, while a lock_input line holds the picture
  (window as unknown as Record<string, unknown>).__inputLocked = () => inputLockedRef.current;
  const lockTimer = useRef(0);
  // Skip intro also skips the landing's locked lines (openingSkip.ts): set while that run goes on
  const openingSkipRef = useRef<OpeningSkip | null>(null);
  // every line the player must hear, by its words (voiced or not): is the line on screen one of them?
  const lockLines = useRef<Set<string> | null>(null);
  const stagingNow = () => engineRef.current.isStaging() || !!walkRef.current || !!exitRef.current;
  const lockedLineNow = () => {
    if (!lockLines.current) {
      const set = new Set<string>();
      const walk = (x: unknown) => {
        if (Array.isArray(x)) { x.forEach(walk); return; }
        if (x && typeof x === 'object') {
          const o = x as Record<string, unknown>;
          if (o.lock_input === true && typeof o.text === 'string') set.add(o.text);
          Object.values(o).forEach(walk);
        }
      };
      walk(adventure);
      lockLines.current = set;
    }
    return inputLockedRef.current || engineRef.current.getMessages().some((t) => lockLines.current!.has(t));
  };
  const lockVoices = useRef<Set<string> | null>(null);
  const isLockVoice = useCallback((file: string) => {
    if (!lockVoices.current) {
      const set = new Set<string>();
      const walk = (x: unknown) => {
        if (Array.isArray(x)) { x.forEach(walk); return; }
        if (x && typeof x === 'object') {
          const o = x as Record<string, unknown>;
          if (o.lock_input === true && typeof o.voice === 'string') set.add(o.voice);
          Object.values(o).forEach(walk);
        }
      };
      walk(adventure);
      lockVoices.current = set;
    }
    return lockVoices.current.has(file);
  }, [adventure]);
  const releaseLock = useCallback((afterMs: number) => {
    clearTimeout(lockTimer.current);
    lockTimer.current = window.setTimeout(() => setInputLocked(false), afterMs);
  }, []);
  useEffect(() => () => clearTimeout(lockTimer.current), []);
  // An unvoiced line with lock_input (its voice not recorded yet) holds the picture for its subtitle's reading time.
  const lockTexts = useRef<Set<string> | null>(null);
  const lockSeen = useRef<string[]>([]);
  const lockedLineKey = engine.getMessages().join('\n');
  useEffect(() => {
    if (!lockedLineKey) { lockSeen.current = []; return; }
    if (!lockTexts.current) {
      const set = new Set<string>();
      const walk = (x: unknown) => {
        if (Array.isArray(x)) { x.forEach(walk); return; }
        if (x && typeof x === 'object') {
          const o = x as Record<string, unknown>;
          if (o.lock_input === true && typeof o.text === 'string' && typeof o.voice !== 'string') set.add(o.text);
          Object.values(o).forEach(walk);
        }
      };
      walk(adventure);
      lockTexts.current = set;
    }
    const now = engine.getMessages();
    const before = lockSeen.current;
    lockSeen.current = now;
    const locked = now.filter((t) => !before.includes(t) && lockTexts.current!.has(t));   // only lines that just appeared
    if (locked.length === 0) return;
    setInputLocked(true);
    releaseLock(captionReadingMs(locked.join(' ').length));   // the subtitle's own reading time (see lineKey)
  }, [lockedLineKey, engine, adventure, releaseLock]);

  const stopVoice = useCallback(() => {
    if (voiceRef.current) {
      const cut = voiceRef.current;
      cut.pause();
      voiceRef.current = null;
      // nothing is being said by it any more: timed lines waiting for it may come (after the line that cut it off)
      if (cut.dataset.voiceFile) engineRef.current.voiceStopped(cut.dataset.voiceFile);
    }
    releaseLock(0);
  }, [releaseLock]);

  /** Voices delivered over a radio (message style "radio") or a suit mic ("comms") go through a filter; a voice in
   *  the head ("telepathic") is doubled with a slowly drifting copy and given a long, soft echo. */
  const voiceCtx = useRef<AudioContext | null>(null);
  const routeVoice = useCallback((audio: HTMLAudioElement, style: 'radio' | 'comms' | 'telepathic', signal = 0.3, mouth = false, who: string[] | null = null) => {
    try {
      const ctx = voiceCtx.current ?? (voiceCtx.current = trackAudioContext(new AudioContext()));
      if (ctx.state === 'suspended') ctx.resume().catch(() => {});
      const radio = style === 'radio';
      const src = ctx.createMediaElementSource(audio);
      if (style === 'telepathic') {
        const out = ctx.createGain(); out.gain.value = 0.9; out.connect(ctx.destination);
        const dry = ctx.createGain(); dry.gain.value = 0.75; src.connect(dry).connect(out);
        // two drifting copies a few milliseconds behind: a shimmer, as if several voices said it at once
        for (const [ms, rate, depth, lvl] of [[17, 0.21, 0.004, 0.5], [29, 0.13, 0.006, 0.38]] as const) {
          const d = ctx.createDelay(0.1); d.delayTime.value = ms / 1000;
          const lfo = ctx.createOscillator(); lfo.frequency.value = rate; const lg = ctx.createGain(); lg.gain.value = depth;
          lfo.connect(lg).connect(d.delayTime); lfo.start();
          const g = ctx.createGain(); g.gain.value = lvl; src.connect(d).connect(g).connect(out);
        }
        // a short, dark echo (owner: no trailing on): the inside of a skull is a small, strange room
        const len = Math.floor(ctx.sampleRate * 1.3), ir = ctx.createBuffer(2, len, ctx.sampleRate);
        for (let c = 0; c < 2; c++) { const ch = ir.getChannelData(c); for (let i = 0; i < len; i++) ch[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3.4); }
        const conv = ctx.createConvolver(); conv.buffer = ir;
        const wetLp = ctx.createBiquadFilter(); wetLp.type = 'lowpass'; wetLp.frequency.value = 3200;
        const wet = ctx.createGain(); wet.gain.value = 0.24; src.connect(conv).connect(wetLp).connect(wet).connect(out);
        return;
      }
      if (mouth || who) talkStop.current = startMouth(audio, tapLevel(ctx, src), mouth ? null : who);   // said over a suit mic
      const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = radio ? 450 : 170;
      const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = radio ? 3300 : 7000;
      const pk = ctx.createBiquadFilter(); pk.type = 'peaking'; pk.frequency.value = radio ? 1800 : 2600; pk.Q.value = 0.8; pk.gain.value = radio ? 6 : 3;
      src.connect(hp).connect(lp).connect(pk);
      if (radio) {
        // a little grit, more for a worse signal
        const sh = ctx.createWaveShaper(); const k = 2 + 30 * Math.max(0, Math.min(1, signal)); const n = 1024; const curve = new Float32Array(n);
        for (let i = 0; i < n; i++) { const x = (i * 2) / n - 1; curve[i] = ((1 + k) * x) / (1 + k * Math.abs(x)); }
        sh.curve = curve;
        const g = ctx.createGain(); g.gain.value = 0.8;
        pk.connect(sh).connect(g).connect(ctx.destination);
      } else pk.connect(ctx.destination);
    } catch { /* no Web Audio: play it plain */ }
  }, []);
  useEffect(() => () => { voiceCtx.current?.close().catch(() => {}); voiceCtx.current = null; }, []);

  /** His spoken lines (said out loud, not thought) move his mouth: sprite set `talk`, or a sprite's `mouth`. The
   *  voice's loudness, read every animation frame, sets how open it is. Without Web Audio it simply flaps. */
  const talkStop = useRef<(() => void) | null>(null);
  const trackMouth = useCallback((audio: HTMLAudioElement, who: string[] | null = null) => {
    let read: () => number;
    try {
      const ctx = voiceCtx.current ?? (voiceCtx.current = trackAudioContext(new AudioContext()));
      if (ctx.state === 'suspended') ctx.resume().catch(() => {});
      const src = ctx.createMediaElementSource(audio);
      src.connect(ctx.destination);
      read = tapLevel(ctx, src);
    } catch { read = flapLevel(); }
    talkStop.current = startMouth(audio, read, who);
  }, []);
  useEffect(() => () => { talkStop.current?.(); }, []);
  /** voice clip -> does his mouth move on it? (heroMouthMoves: his own lines only, said out loud or lip_sync
   *  "always"; never a line someone else says.) A clip used by several lines moves it only if every one is his. */
  const spokenVoices = useRef<Map<string, boolean> | null>(null);
  /** voice clip -> the names of the other person whose sprite's mouth moves on it (npcMouthNames: their sprite's
   *  `speaker`), or null. A clip used by several lines moves it only if every one is that same person's. */
  const npcVoices = useRef<Map<string, string[] | null>>(new Map());
  const isSpokenVoice = useCallback((file: string) => {
    if (!spokenVoices.current) {
      const map = new Map<string, boolean>();
      const npcs = new Map<string, string[] | null>();
      const speakers = adventure.setting?.speakers as SpeakerNames | undefined;
      const walk = (x: unknown) => {
        if (Array.isArray(x)) { x.forEach(walk); return; }
        if (x && typeof x === 'object') {
          const o = x as Record<string, unknown>;
          const note = (voice: unknown, text: unknown) => {
            if (typeof voice !== 'string' || typeof text !== 'string') return;
            const moves = heroMouthMoves({ ...(o as MouthLine), text }, adventure.character);
            map.set(voice, (map.get(voice) ?? true) && moves);
            const who = npcMouthNames({ ...(o as MouthLine), text }, adventure.character, speakers);
            const had = npcs.get(voice);
            npcs.set(voice, had === undefined ? who : had && who && had.join('|') === who.join('|') ? had : null);
          };
          if (o.type === 'show_dialogue') note(o.voice, o.prompt);   // a prompt said aloud: as a message with its speaker
          else if (o.type === 'random_message' && Array.isArray(o.voices) && Array.isArray(o.messages))
            o.voices.forEach((v, i) => note(v, (o.messages as unknown[])[i]));
          else note(o.voice, o.text);
          Object.values(o).forEach(walk);
        }
      };
      walk(adventure);
      spokenVoices.current = map;
      npcVoices.current = npcs;
    }
    const known = spokenVoices.current.get(file);
    if (known !== undefined) return known;
    // a clip no line names: only sounds.intro_voice moves it (lip_sync "always"); never a death card's or a patrol's
    return unnamedClipMoves(file, adventure.character, adventure.setting.sounds?.intro_voice);
  }, [adventure]);
  // Leaving the game (Main menu, a new adventure) cuts every sound at once, and keeps a stray timer from the old
  // game from starting one on the menu.
  // (Deferred a tick, so React's development double-mount, an unmount followed at once by a mount, cuts nothing.)
  // A layout effect, so the gate opens before any of this component's ordinary effects run: the room's ambience and
  // music start in effects declared above this one, and their play() used to reach a gate the last game's exit had
  // closed, so a second game in one session (New game, Continue, any replay) began without its rain and music.
  useLayoutEffect(() => {
    clearTimeout(pendingExit);
    openGate();
    return () => { pendingExit = window.setTimeout(() => { engineRef.current.dispose(); closeGate(); stopAllAudio(); }, 0); };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const playSound = useCallback(
    (file: string): HTMLAudioElement | undefined => {
      if (muted) return undefined;
      const lineStyle = engineRef.current.getLineStyle(file);
      const isVoice = file.includes('voice/') || !!lineStyle;
      const audio = new Audio(resolveAsset(adventureId, file));
      audio.volume = isVoice ? 0.9 : 0.5;
      const spoken = isVoice && lineStyle?.style !== 'radio' && lineStyle?.style !== 'telepathic' && isSpokenVoice(file);
      // someone else's line said out loud: their sprite's mouth moves (sprite.speaker), never his
      const other = isVoice && !spoken && lineStyle?.style !== 'radio' && lineStyle?.style !== 'telepathic' ? npcVoices.current.get(file) ?? null : null;
      if (lineStyle) routeVoice(audio, lineStyle.style, lineStyle.static, spoken, other);
      else if (spoken) trackMouth(audio);   // said out loud (not a thought): his mouth moves
      else if (other) trackMouth(audio, other);
      if (isVoice) {
        stopVoice();
        voiceRef.current = audio;
        audio.dataset.voiceFile = file;
        audio.dataset.startedAt = String(performance.now());
        lastSayAt.current = performance.now();
        // timed lines (a delay_then, an event, a patrol warning) wait until this clip has finished
        engineRef.current.voiceStarted(file);
        const locks = isLockVoice(file);
        // a sequence beat waiting for this line (after_voice) carries on when it ends, fails or is refused
        const ended = () => { engineRef.current.voiceEnded(file); bump(); };
        audio.onended = () => { voiceRef.current = null; voiceDoneKey.current = audio.dataset.lineKey ?? ''; if (locks) releaseLock(1200); ended(); };
        audio.onerror = () => { if (locks) releaseLock(0); ended(); };
        // Skip intro is skipping the landing's locked lines: this one is skipped within a tick, so it makes no sound
        // (one said under a pose or a walk is heard until that ends: openingSkipStep waits for the staging)
        if (locks && openingSkipRef.current && !stagingNow()) audio.muted = true;
        if (locks) {
          setInputLocked(true);
          releaseLock(30000);   // never stuck: a clip that never ends still lets go
        }
      }
      // A voice the browser refuses to play (autoplay blocked: no click yet) never ends, so it must not hold input.
      audio.play().catch(() => { if (isVoice && voiceRef.current === audio) { if (isLockVoice(file)) releaseLock(0); engineRef.current.voiceEnded(file); } });
      return audio;
    },
    [adventureId, muted, stopVoice, routeVoice, trackMouth, isSpokenVoice, isLockVoice, releaseLock, bump],
  );

  useEffect(() => {
    if (!eyeOpen) return;
    const introVoice = adventure.setting.sounds?.intro_voice;
    if (!introVoice) return;
    const t = window.setTimeout(() => playSound(introVoice), voiceDelayMs);
    return () => clearTimeout(t);
  }, [eyeOpen, playSound, adventure, voiceDelayMs]);

  useEffect(() => {
    if (!standingUp || !wakeArmed) return;
    const standupSet = adventure.character?.sprite_sets?.['standup'];
    if (!standupSet) return;
    const frameRate = standupSet.frame_rate || 3;
    const duration = (standupSet.columns / frameRate) * 1000 + 200;
    const timer = setTimeout(() => {
      if (engine.getCurrentView().id === wakeViewRef.current) engine.setCharacterOverride({ sprite_set: 'idle' });
      bump();
    }, duration);
    return () => clearTimeout(timer);
  }, [standingUp, wakeArmed, engine, bump, adventure]);

  // A patrol's warn_cue: the picture jiggles and pulses faintly red while it comes (drained with the sounds).
  // While a fade to black plays, the picture takes no clicks: the player can't see what he would click (asleep in
  // the bunk, a click in the dark walked him to the toilet before the morning came). The host refuses such commands.
  const darkUntilRef = useRef(0);
  // the last fade to black (when it began) and when this screen first saw the game over: a game ended in the black
  // keeps the black under its card (fadeCue.ts holdsBlack)
  const fadeStartRef = useRef<{ at: number; fade: { down: number; hold: number; up: number } } | null>(null);
  const overSeenRef = useRef<number | null>(null);
  // A traverse that began while the screen was dipped to black is part of that cinematic: the HUD (items, verb chip,
  // top row) stays down until it, and any traverse it hands straight on to, has played out. Half a second with no
  // such traverse running lets it back (the engine starts a chained traverse on its own clock, a frame or two after
  // the drawing ends). Presentation only.
  const [cineWalk, setCineWalk] = useState(false);
  const cineWalkRef = useRef(false);
  useEffect(() => {
    if (!cineWalk) return;
    let idle = 0;
    const t = window.setInterval(() => {
      if (walkRef.current?.cine) { idle = 0; return; }
      if (++idle < 2) return;
      cineWalkRef.current = false;
      setCineWalk(false);
    }, 250);
    return () => window.clearInterval(t);
  }, [cineWalk]);
  const [screenCue, setScreenCue] = useState<{ shake: number; color: [number, number, number]; seconds: number; seq: number; fade?: { down: number; hold: number; up: number } } | null>(null);
  useEffect(() => {
    if (!screenCue) return;
    const t = setTimeout(() => setScreenCue(null), screenCue.seconds * 1000);
    return () => clearTimeout(t);
  }, [screenCue]);
  const playPendingSounds = useCallback(() => {
    const sounds = engine.getPendingSounds();
    for (const s of sounds) {
      const a = playSound(s);
      // a line's own voice: its caption stays as long as it sounds (the lineKey effect; captionTime.ts)
      if (a && voiceRef.current === a) a.dataset.lineKey = engine.getMessages().join('\n');
    }
    engine.clearPendingSounds();
    const cue = engine.takeScreenCue();
    if (cue) {
      setScreenCue(cue);
      if (cue.fade) {
        darkUntilRef.current = performance.now() + (cue.fade.down + cue.fade.hold + cue.fade.up) * 1000;
        fadeStartRef.current = { at: performance.now(), fade: cue.fade };
      }
    }
  }, [engine, playSound]);
  /** Is anything being said: a voice playing, a line within its reading time, or more lines to come from the
   *  player's last action? */
  const talkingNow = useCallback(() => {
    const a = voiceRef.current;
    return (!!a && !a.paused && !a.ended) || (engine.getMessages().length > 0 && engine.isTalking()) || engine.isChainBusy();
  }, [engine]);
  // A reached password waits until the game is at rest (no line said or to come, no pose, traverse, walk, puzzle,
  // close-up, conversation or menu) for about a second, so the banner never lands in the middle of the moment that
  // earned it. A moment that never comes to rest (a beat waiting on a voice that never plays) lets it through after 30 s.
  const [revealReady, setRevealReady] = useState(false);
  useEffect(() => {
    if (!revealing) { setRevealReady(false); return; }
    if (revealReady) return;
    let calm = 0;
    const since = Date.now();
    const t = window.setInterval(() => {
      const e = engineRef.current;
      const uiBusy = (window as unknown as { __uiBusy?: () => boolean }).__uiBusy?.() ?? false;
      const rest = e.isAtRest() && !talkingNow() && !uiBusy && !e.getCloseupImage() && !codeScreenOpen && !journalOpen && !hudMenuOpen;
      calm = rest ? calm + 1 : 0;
      if (calm >= 4 || (Date.now() - since > 30000 && !stagedMoment(e))) setRevealReady(true);
    }, 250);
    return () => window.clearInterval(t);
  }, [revealing, revealReady, talkingNow, codeScreenOpen, journalOpen, hudMenuOpen]);
  const closeBanner = useCallback(() => { setRevealReady(false); setRevealQueue((q) => q.slice(1)); }, []);
  const bannerUp = !!revealing && revealReady && codeBannerMayShow({
    dialogue: !!engine.getDialogue(), widget: !!engine.getActiveWidget(), closeup: !!engine.getCloseupImage(), gameOver: engine.isGameOver(), staged: stagedMoment(engine) });
  // Once up, the banner goes at the first of: the player's next action (any click or key but one on the banner), a
  // new line that isn't the moment that earned it, something opening over the picture, or about 6 s (codeBanner.ts)
  useEffect(() => {
    if (!bannerUp) return;
    const watch = { shownAt: Date.now(), lines: engineRef.current.getMessages().slice() };
    let acted = false, done = false;
    const check = () => {
      if (done) return;
      const e = engineRef.current;
      const why = codeBannerClose(watch, { now: Date.now(), lines: e.getMessages(), acted,
        dialogue: !!e.getDialogue(), widget: !!e.getActiveWidget(), closeup: !!e.getCloseupImage(), gameOver: e.isGameOver(), staged: stagedMoment(e) });
      if (why) { done = true; closeBanner(); }
    };
    const onInput = (ev: Event) => {
      if ((ev.target as Element | null)?.closest?.('[data-code-reveal]')) return;   // a click on it closes it itself
      acted = true; check();
    };
    window.addEventListener('pointerdown', onInput, true);
    window.addEventListener('keydown', onInput, true);
    const t = window.setInterval(check, 200);
    return () => { done = true; window.clearInterval(t); window.removeEventListener('pointerdown', onInput, true); window.removeEventListener('keydown', onInput, true); };
  }, [bannerUp, closeBanner]);
  /** Skip the line being said (a click, Esc, Space, Enter): its voice stops, its subtitle clears, and the next line of
   *  the chain comes. A line the player must hear (lock_input) is skipped too, but its staged sequence carries on.
   *  `click`: a click within 300 ms of the line starting is taken as a double-click and skips nothing. Returns whether
   *  anything was being said. */
  const skipTalk = useCallback((click = false): boolean => {
    if (!talkingNow()) return false;
    if (click && performance.now() - lastSayAt.current < 300) return true;
    const a = voiceRef.current;
    const file = a?.dataset.voiceFile;
    if (a) { a.pause(); voiceRef.current = null; }
    engine.skipLine(file);
    // the lock lets go at once, as when a line was dismissed before: a staged chain's next lines still come (the
    // engine never drops them), and its next locked line locks again
    releaseLock(0);
    playPendingSounds();
    bump();
    return true;
  }, [engine, talkingNow, releaseLock, playPendingSounds, bump]);
  /** A new action (a click on a thing or the floor): the line being said stops, and the rest of what the last action
   *  was saying is dropped (its effects still apply: engine.cutTalk). */
  const cutTalk = useCallback((action: string) => {
    stopVoice();
    engine.cutTalk();
    lastAction.current = action;
    lastSayAt.current = performance.now();
  }, [engine, stopVoice]);
  // Esc, Space or Enter skips the line being said (before a close-up's own keys, which close it once all is said)
  const overlayKeysRef = useRef(false);
  /** Co-op: a key's skip goes to the host (set where the co-op `send` is made); null alone. */
  const coopSkipRef = useRef<(() => void) | null>(null);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' && e.key !== ' ' && e.key !== 'Enter') return;
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || overlayKeysRef.current || engine.isGameOver()) return;
      const t = e.target as HTMLElement;
      if (/INPUT|TEXTAREA|SELECT/.test(t.tagName)) return;
      // in co-op the key is a skip request to the host (coop/keySkip.ts), as a click on the floor is
      if (keySkip(talkingNow(), coopSkipRef.current, () => skipTalk())) { e.preventDefault(); e.stopImmediatePropagation(); }
    };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [engine, skipTalk, talkingNow]);
  // test harnesses that call the engine directly (tools/playthrough/tour.cjs) start its sounds and voices as a click would
  (window as unknown as Record<string, unknown>).__playPending = playPendingSounds;

  // ── Game clock (setting.clock) and patrols (adventure.patrols) ─────────────
  // The clock runs only while the player is in control: not during the intro or the wake-up, and it
  // stops for dialogue, puzzle widgets, close-up overlays, death screens and a hidden tab.
  useEffect(() => { if (dev.noPatrols) engine.patrolsEnabled = false; }, [engine, dev.noPatrols]);
  const clockOn = !cinematicUp && !prologueActive && (!standupSet || standingUp) && !gateWaiting;
  useEffect(() => {
    if (!clockOn) return;
    let last = performance.now();
    let lastSecond = Math.floor(engine.getClock());
    let frame = 0, timer = 0;
    const step = (now: number) => {
      // Co-op: the host's game keeps the clock for everyone (its steps reach the others as `tick`s, in order with
      // its commands), so a guest's game never moves its own clock, and the host's runs on while its window is hidden,
      // its journal, ☰ menu or code screen open: those are one player's, not the game's
      const sess = coopRef.current;
      const shared = !!sess && sess.isStarted;
      if (shared && sess!.role === 'guest') { last = now; schedule(); return; }
      const dt = Math.min(shared ? 1 : 0.25, Math.max(0, (now - last) / 1000));
      last = now;
      const paused = (!shared && (document.hidden || journalOpenRef.current || codeScreenOpenRef.current || hudMenuOpenRef.current)) || engine.isGameOver() || !!engine.getDialogue() || !!engine.getActiveWidget() || !!engine.getCloseupImage();
      // setting.clock.hold_for_voice: the clock waits while he is saying something (or a line the player must hear holds the picture)
      if (adventure.setting.clock?.hold_for_voice) {
        const a = voiceRef.current;
        engine.holdClock('voice', (!!a && !a.paused && !a.ended) || inputLockedRef.current);
      }
      // Undo on a death the clock causes (a patrol): when no move has been made since the last Undo or restart,
      // the moment before the clock moves on is the one to go back to.
      if (!paused && !undoRef.current && !engine.isGameOver()) undoRef.current = engine.snapshot();
      if (!paused && !engine.isClockHeld()) {
        // in steps of at most a quarter second (a hidden window's timers come once a second), each sent before it runs
        let changed = false;
        for (let left = dt; left > 1e-6 && !engine.isGameOver();) {
          const d = Math.min(0.25, left);
          left -= d;
          if (shared) sess!.clockStep(d);
          if (engine.advanceClock(d)) changed = true;
        }
        if (changed) { playPendingSounds(); bump(); }
        else if (engine.getPatrolSightings().length || engine.hasCycleSprites() || Math.floor(engine.getClock()) !== lastSecond) bump();
        lastSecond = Math.floor(engine.getClock());
      }
      schedule();
    };
    // a shared game's clock runs on timers too, which keep going (slowly) in a hidden window; animation frames stop
    const schedule = () => {
      if (coopRef.current) timer = window.setTimeout(() => step(performance.now()), 16);
      else frame = requestAnimationFrame(step);
    };
    schedule();
    return () => { cancelAnimationFrame(frame); window.clearTimeout(timer); };
  }, [clockOn, engine, bump, playPendingSounds, adventure]);

  // view.enter_camera: zoomed in on a point, easing out to the whole room (the first visit, unless every_time).
  const [enterCam, setEnterCam] = useState<{ z: number; tx: number; ty: number; seconds: number; going: boolean } | null>(null);
  const camSeen = useRef(new Set<string>());
  const camView = engine.currentViewId;
  useEffect(() => {
    const cam = engine.getCurrentView().enter_camera;
    if (!cam || cinematicUp || (!cam.every_time && camSeen.current.has(camView))) return;
    camSeen.current.add(camView);
    const z = Math.max(1, cam.zoom);
    const fx = cam.focus[0], fy = cam.focus[1] * 0.75;   // 960x540 picture pixels
    const tx = Math.min(0, Math.max(960 - 960 * z, 480 - fx * z)), ty = Math.min(0, Math.max(540 - 540 * z, 270 - fy * z));
    setEnterCam({ z, tx, ty, seconds: cam.seconds, going: false });
    // after `hold` seconds of black (or at once), the move starts
    const holdMs = (cam.hold ?? 0) * 1000;
    let r = 0;
    const go = () => { r = requestAnimationFrame(() => requestAnimationFrame(() => setEnterCam((c) => (c ? { ...c, going: true } : c)))); };
    const held = holdMs ? window.setTimeout(go, holdMs) : (go(), 0);
    let finished = false;
    const done = window.setTimeout(() => { finished = true; setEnterCam(null); }, holdMs + cam.seconds * 1000 + 100);
    setCameraQuiet(!!cam.quiet_seconds);
    const quiet = cam.quiet_seconds ? window.setTimeout(() => setCameraQuiet(false), cam.quiet_seconds * 1000) : 0;
    // interrupted before it ran (React's development double-mount): let the next run start it again
    return () => { cancelAnimationFrame(r); clearTimeout(held); clearTimeout(done); clearTimeout(quiet); if (!finished) { camSeen.current.delete(camView); setEnterCam(null); } };
  }, [camView, cinematicUp, engine]);
  // camera_zoom effect: the room's camera pushes in on a point (and holds) until the room changes or a cutscene ends.
  // `out`: easing back out to the whole room (zoom 1), still drawn pushed in until its transition ends
  const [fxCam, setFxCam] = useState<{ z: number; tx: number; ty: number; seconds: number; out?: boolean } | null>(null);
  const fxCamRaf = useRef(0);
  const fxCamOut = useRef(0);
  // the camera_zoom push (or its ease back out) still under way: the item tray holds its place till it settles
  // (itemTray.trayPlaceHeld; the tab hopped edges as the room's things slid under it during the Tinker's standoff push)
  const [camEasing, setCamEasing] = useState(false);
  const camEaseTimer = useRef(0);
  const easeCamFor = (seconds: number) => {
    clearTimeout(camEaseTimer.current);
    setCamEasing(true);
    camEaseTimer.current = window.setTimeout(() => setCamEasing(false), seconds * 1000 + 150);
  };
  useEffect(() => {
    const c = engine.takeCameraZoom();
    if (!c) return;
    const z = Math.max(1, c.zoom);
    if (z === 1) {
      setFxCam((f) => (f ? { z: 1, tx: 0, ty: 0, seconds: c.seconds, out: true } : f));
      easeCamFor(c.seconds);
      clearTimeout(fxCamOut.current);
      fxCamOut.current = window.setTimeout(() => setFxCam((f) => (f && f.out ? { ...f, out: false } : f)), c.seconds * 1000);
      return;
    }
    clearTimeout(fxCamOut.current);
    // setting.pixel_art: a push of 2x or more lands on a whole number (2.4 → 2) and on whole picture pixels, so every
    // game pixel is drawn the same whole size once it settles (a 2.4x push smeared the pixel art); gentler pushes
    // (under 2x, a drift toward something) keep their size
    const zz = adventure.setting.pixel_art && z >= 2 ? pixelPushZoom(z) : z;
    const fx = c.focus[0], fy = c.focus[1] * 0.75;   // 960x540 picture pixels
    let tx = Math.min(0, Math.max(960 - 960 * zz, 480 - fx * zz)), ty = Math.min(0, Math.max(540 - 540 * zz, 270 - fy * zz));
    if (adventure.setting.pixel_art) { tx = Math.round(tx); ty = Math.round(ty); }
    setFxCam({ z: 1, tx: 0, ty: 0, seconds: c.seconds });
    easeCamFor(c.seconds + 0.05);   // two frames before the push starts, then its seconds
    // the push starts two frames later (so the transition runs from 1). Not cancelled by a re-render in between: the
    // zoom has been taken from the engine, so a cancelled push would never come back (it once never ran at all).
    cancelAnimationFrame(fxCamRaf.current);
    fxCamRaf.current = requestAnimationFrame(() => { fxCamRaf.current = requestAnimationFrame(() => setFxCam({ z: zz, tx, ty, seconds: c.seconds })); });
  });
  useEffect(() => () => { cancelAnimationFrame(fxCamRaf.current); clearTimeout(fxCamOut.current); clearTimeout(camEaseTimer.current); }, []);
  const fxCamUp = useRef(false);
  useEffect(() => {   // a cutscene ending, or another room, puts the camera back at once
    if (cinematicUp) { fxCamUp.current = true; return; }
    if (fxCamUp.current) { fxCamUp.current = false; setFxCam(null); clearTimeout(camEaseTimer.current); setCamEasing(false); }
  }, [cinematicUp]);
  useEffect(() => { cancelAnimationFrame(fxCamRaf.current); setFxCam(null); clearTimeout(camEaseTimer.current); setCamEasing(false); }, [camView]);
  const finishEnterCam = () => { setCameraQuiet(false); setEnterCam((c) => (c && c.going ? { ...c, seconds: 0.45, z: 1, tx: 0, ty: 0 } : c)); };

  const prevViewRef = useRef(engine.currentViewId);
  useEffect(() => {
    const currentView = engine.currentViewId;
    if (prevViewRef.current !== currentView) {
      // the last room's line stops; a line said by the very action that changed the room (a door's first-time line,
      // "said on the way") started a moment ago, in the same click, and keeps playing in the new room
      const said = voiceRef.current;
      if (!said || performance.now() - Number(said.dataset.startedAt ?? 0) > 250) stopVoice();
      // set_view's own `sound`, else the new view's enter_sound, else setting.sounds.room_transition (null/"" = silent)
      const asked = engine.takeTransitionSound();
      const enter = engine.getCurrentView().enter_sound;
      const s = asked !== undefined ? asked : enter !== undefined ? enter : adventure.setting.sounds?.room_transition;
      if (s) playSound(adventure.setting.sounds?.[s] ?? s);
      prevViewRef.current = currentView;
    }
  });

  // The verb nudge waits for the opening's lines too (a control hint is no use while clicks are held, and it sits
  // where the caption box goes), then shows after 2.5 s with the controls free and nothing being said.
  const nudgeLinesUp = lockedLineKey !== '';
  useEffect(() => {
    if (!nudgeMode) return;
    if (gateWaiting || showIntro || wakeBlack || (standupSet && !standingUp) || inputLocked || nudgeLinesUp || nudgeReady) return;
    const t = setTimeout(() => setNudgeReady(true), 2500);
    return () => clearTimeout(t);
  }, [nudgeMode, gateWaiting, showIntro, wakeBlack, standupSet, standingUp, inputLocked, nudgeLinesUp, nudgeReady]);
  useEffect(() => {
    if (nudgeMode) return;
    if (gateWaiting || showIntro || wakeBlack || !tutorialSteps.length) return;
    // wait until the player is on their feet (the wake-up narration has had its moment)
    if (standupSet && !standingUp) return;
    if ((dev.isDev || dev.skipIntro) && !dev.forceTutorial) return;
    let done = false;
    done = !dev.forceTutorial && tipsOff;
    if (done) return;
    const first = nextTip(0);
    if (first === null) return;
    const t = setTimeout(() => setTutIndex((i) => (i === null ? first : i)), standupSet && !prologueActive ? standupAnimMs + 1200 : 1500);
    return () => clearTimeout(t);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [showIntro, standingUp, wakeBlack, gateWaiting]);
  useEffect(() => { if (inventoryOpen) tutorialEvent('items_opened'); }, [inventoryOpen, tutIndex, tutorialEvent]);

  // A loud action is heard: play setting.sounds.noise when the noise level jumps by 3 or more.
  const prevNoise = useRef(0);
  useEffect(() => {
    const n = engine.getNoiseLevel();
    const loud = adventure.setting.sounds?.noise;
    if (loud && n >= prevNoise.current + (adventure.setting.noise_sound_min ?? 3)) playSound(loud);
    prevNoise.current = n;
  });

  // Points: a short sting when the score rises (setting.sounds.score, else discovery).
  const prevScore = useRef(0);
  useEffect(() => {
    const sc = engine.getScore() + engine.getBonus();
    if (sc > prevScore.current) { const s = adventure.setting.sounds?.score ?? adventure.setting.sounds?.discovery; if (s) playSound(s); }
    prevScore.current = sc;
  });

  // setting.secrets: a secret just found gets a soft chime and a quiet toast, and is remembered across plays (the
  // card's "Secrets found"); co-op guests find it as their engine replays the host's commands, so every screen shows it
  const [secretShown, setSecretShown] = useState<{ key: number; text: string } | null>(null);
  useEffect(() => {
    const found = engine.takeFoundSecrets();
    if (!found.length) return;
    if (!dev.isDev) recordSecrets(adventure.metadata.id, found.map((x) => x.id));
    for (const x of found) track.secret(x.id);
    const last = found[found.length - 1];
    setSecretShown({ key: Date.now(), text: secretToast(adventure.setting, last.title, last.points) });
    const named = last.sound ?? adventure.setting.sounds?.secret;
    const chime = named ? adventure.setting.sounds?.[named] ?? named : null;
    if (chime) playSound(chime);
    else if (!muted) { try { const a = new Audio(uiSoundFile('begin')); a.volume = 0.35; void a.play().catch(() => {}); } catch { /* no audio */ } }
  });
  useEffect(() => { if (!secretShown) return; const t = window.setTimeout(() => setSecretShown(null), 4300); return () => window.clearTimeout(t); }, [secretShown]);

  const prevItemCount = useRef(-1);
  const prevBegun = useRef(false);
  useEffect(() => {
    const count = engine.getInventory().length;
    // what the game starts with (the first phase's on_enter as the opening hands over) is kit, not a pickup: no chime,
    // no strip, no tutorial step (Follow the Water's lighter chimed over the first frame, round 11)
    const begun = engine.isGameBegun();
    const starting = begun && !prevBegun.current;
    prevBegun.current = begun;
    if (!starting && prevItemCount.current >= 0 && count > prevItemCount.current) {
      tutorialEvent('item_taken');
      setInventoryOpen(true);
      const pickupSound = adventure.setting.sounds?.item_pickup;
      if (pickupSound) playSound(pickupSound);
    }
    prevItemCount.current = count;
  });

  /** Has an action of the player's run yet this game? Until it has, a locked moment is the opening's, which holds a
   *  click on a thing and answers it after (heldClick.ts `thingClickIsEmpty`). */
  const playerActedRef = useRef(false);
  /** Run an interaction now (also used when a walk arrives). */
  const runInteraction = useCallback(
    (objectId: string, verb: string, itemId?: string) => {
      playerActedRef.current = true;
      if (!engine.isGameOver()) undoRef.current = engine.snapshot();
      const invBefore = new Set(engine.getInventory().map((i) => i.id));
      if (verb === 'use_item' && itemId) engine.interact(objectId, 'use_item', itemId);
      else engine.interact(objectId, verb);
      if (verb === 'look') tutorialEvent('looked');
      else if (verb === 'hand') tutorialEvent('handled');
      else if (verb === 'talk') tutorialEvent('talked');
      const invAfter = new Set(engine.getInventory().map((i) => i.id));
      const itemConsumed = [...invBefore].some((id) => !invAfter.has(id));
      const itemTransformed = [...invAfter].some((id) => !invBefore.has(id));
      if (itemConsumed || itemTransformed) {
        const useSound = adventure.setting.sounds?.item_pickup;
        if (useSound) playSound(useSound);
      }
      playPendingSounds();
      takeMoves();
      bump();
    },
    [engine, bump, playPendingSounds, playSound, adventure, tutorialEvent],
  );
  const traverseRef = useRef<(r: { path: Pt[]; seconds?: number; sprite_set?: string; end: Pt & { facing?: Facing }; route_facing?: Facing; fade_out?: number }) => void>(() => {});
  const walkInRef = useRef<(r: { path: Pt[]; end: Pt & { facing?: Facing } }) => void>(() => {});
  /** After anything the player does (a click, a choice, a code, a combination, a HUD action): a traverse (a rope, a
   *  ladder) animates him along its route, and a `set_view` with `walk_in` walks him in from the door. Taken at once,
   *  so the new room never shows him at the walk-in's end first (a choice whose effects change the room used to). */
  function takeMoves() {
    const e = engineRef.current;
    const route = e.takeTraverse();
    if (route) traverseRef.current(route);
    const walkIn = e.takeWalkIn();
    if (walkIn) walkInRef.current(walkIn);
  }
  const onEngineChangeRef = useRef<() => void>(() => {});
  onEngineChangeRef.current = () => {
    takeMoves();
    playPendingSounds();
    bump();
  };
  // test harnesses (tour.cjs) that drive the engine directly: draw what a click would (a traverse, a walk-in, sounds)
  (window as unknown as Record<string, unknown>).__engineChanged = () => onEngineChangeRef.current();
  const runRef = useRef(runInteraction);
  runRef.current = runInteraction;

  // ── Walking (docs/WALKABLE_AREAS.md) ─────────────────────────────────────
  // The engine stores where the character stands; this animates him along a route and runs the
  // pending interaction on arrival. Views without a walk_area never get here.
  interface WalkJob {
    /** A traverse begun while the screen was dipped to black (or chained on from one that was): part of that
     *  cinematic, so the HUD stays down until it and the traverses it hands on to are done (cineWalk). */
    cine?: boolean;
    path: Pt[];
    travelled: number;
    last: number;
    viewId: string;
    area: WalkArea;
    walkSet: string;
    pending: { objectId: string; verb: string; itemId?: string } | null;
    finalFacing?: Facing;
    stepAt: number;
    walkTime: number;
    lastFrame: number;
    shown: number;
    /** A traverse: fixed route, fixed speed, no footsteps; a click on a thing waits until it ends (`held`). */
    locked?: boolean;
    /** The last click on a thing made during a locked walk, played as it ends (heldClick.ts). */
    held?: HeldClick | null;
    speed?: number;
    /** Where his feet end up (a traverse drawn by the hands ends with him standing elsewhere). */
    endAt?: Pt & { facing?: Facing };
    /** A traverse's `route_facing`: the way he faces the whole route (backing down a bank), not the way it runs. */
    routeFacing?: Facing;
    /** A traverse's `fade_out`: seconds he fades out over at the end of the route (out through a doorway). */
    fadeOut?: number;
    /** Co-op: the walk's end (his position and the click it was for) under the engine's timing gate, so it lands at
     *  the host's moment on every screen; `done` once it has. */
    gate?: { trigger: () => void; now: () => void; cancel: () => void } | null;
    done?: boolean;
  }
  const [pose, setPose] = useState<Partial<CharacterPlacement> | null>(null);
  const poseRef = useRef(pose);
  poseRef.current = pose;
  const walkRef = useRef<WalkJob | null>(null);
  // Co-op: the command being played and how the host's game saw it (where the hero stood, "next line"): every game
  // plays a command from the host's view, never from its own animation's timing (coop/session.ts)
  const coopStampRef = useRef<{ at?: { x: number; y: number; f?: Facing }; next?: boolean } | null>(null);
  /** Where he is drawn right now (mid-walk too); while a co-op command plays, where the host's game had him. */
  const drawnAt = (): Pt | null => {
    const at = coopStampRef.current?.at;
    if (at) return { x: at.x, y: at.y };
    const p = poseRef.current;
    return walkRef.current && p?.x !== undefined && p?.y !== undefined ? { x: p.x, y: p.y } : null;
  };
  // for the playthrough harness's idle(): the player is still animating something (a walk, a traverse, a lock_input
  // line, a cinematic); with engine.isBusy() it says when the game has come to rest
  // Getting out of a hiding pose before a walk (object.exit_steps): the pose shown in his place right now, and the
  // walk the last click asked for, which starts when the steps end. Presentation only: the engine ended the hiding.
  const [standIn, setStandIn] = useState<AdventureObject | null>(null);
  const exitRef = useRef<{ job: WalkJob; timer: number } | null>(null);
  (window as unknown as Record<string, unknown>).__uiBusy = () => !!walkRef.current || !!exitRef.current || inputLockedRef.current || cinematicUp
    || performance.now() < darkUntilRef.current;
  const rafRef = useRef(0);
  const clickPointRef = useRef<{ x: number; y: number } | null>(null);

  /** The walk area if the character can walk right now (not during the intro stand-up or after death). */
  const walkableNow = useCallback((): WalkArea | null => {
    const area = engine.getWalkArea();
    const p = engine.getCharacterPlacement();
    if (!area || !p || p.sprite_set === 'standup' || engine.isGameOver()) return null;
    return area;
  }, [engine]);

  const directionsOf = (set: string) => adventure.character?.sprite_sets[set]?.directions;

  // Footsteps (character.footsteps, overridden per view by walk_area.footsteps; false = silent)
  const lastStepRef = useRef(-1);
  const stepConfig = (area: WalkArea, walkSet: string) => {
    const cfg = area.footsteps === false ? null : (area.footsteps ?? adventure.character?.footsteps ?? null);
    if (!cfg || !cfg.sounds?.length) return null;
    const fr = adventure.character?.sprite_sets[walkSet]?.frame_rate || 6;
    return { ...cfg, interval: cfg.interval ?? 2 / fr };
  };
  const playStep = (cfg: { sounds: string[]; volume?: number }) => {
    if (muted) return;
    let i = Math.floor(Math.random() * cfg.sounds.length);
    if (cfg.sounds.length > 1 && i === lastStepRef.current) i = (i + 1) % cfg.sounds.length;
    lastStepRef.current = i;
    const a = new Audio(resolveAsset(adventure.metadata.id, cfg.sounds[i]));
    a.volume = Math.max(0, Math.min(1, (cfg.volume ?? 0.4) * (0.85 + Math.random() * 0.15)));
    (a as HTMLAudioElement & { preservesPitch?: boolean }).preservesPitch = false;
    a.playbackRate = 0.94 + Math.random() * 0.12;
    a.play().catch(() => {});
  };

  // Sensing patrols need to know where he is drawn and whether he is walking.
  useEffect(() => {
    const placed = engine.getCharacterPlacement();
    const moving = !!pose && !walkRef.current?.locked;
    engine.setLivePosition(pose?.x !== undefined && pose?.y !== undefined ? { x: pose.x, y: pose.y } : placed ? { x: placed.x, y: placed.y } : null, moving);
  });

  /** Stop walking where he is (his current spot becomes his position). */
  const stopWalk = useCallback(() => {
    if (walkRef.current?.locked) return;
    cancelAnimationFrame(rafRef.current);
    const job = walkRef.current;
    walkRef.current = null;
    job?.gate?.cancel();
    // co-op: where the host's game had him (the engine's position is already set to it)
    const at = coopStampRef.current?.at ? null : pose;
    if (job && at && at.x !== undefined && at.y !== undefined && engine.getCurrentView().id === job.viewId) {
      engine.setCharacterPosition({ x: at.x, y: at.y, facing: at.facing });
    }
    setPose(null);
  }, [engine, pose]);

  const finishWalk = useCallback((job: WalkJob) => {
    if (job.endAt) {
      // the engine put him at the end, facing and all, when the traverse began, and a turn or a move since (its
      // `then`, his talk_facing for a line said on the way) is the engine's too: the drawing only lets him go. It
      // never writes the engine here: this is the animation's own clock, and in co-op a state change at one
      // screen's moment (not the host's) left the games apart, for good once the game was over
      walkRef.current = null;
      if (job.fadeOut) {
        // faded out: he stays unseen at the end until the engine hides him (hide_at_end lands on its own clock, a
        // frame or two either side of this one), the room changes or a new walk takes over; never a flash of him
        const held: Partial<CharacterPlacement> = { opacity: 0 };
        setPose(held);
        const until = performance.now() + 3000;
        const release = () => {
          if (poseRef.current !== held) return;
          const e = engineRef.current;
          if (e.isHiding() || e.isGameOver() || e.getCurrentView().id !== job.viewId || performance.now() > until) { setPose(null); bump(); return; }
          window.setTimeout(release, 100);
        };
        window.setTimeout(release, 100);
        bump();
        return;
      }
      setPose(null); bump();
      if (job.held) playHeld(job.held);
      return;
    }
    if (job.gate) {
      // co-op: the arrival is the host's to time. Following it, he stands at the end until its word comes.
      if (!job.done) {
        job.gate.trigger();
        if (!job.done && walkRef.current === job) {
          // still ticking, so a room change or the end lets the walk go as it does on the host
          const end = walkEndFacing(job), p = poseRef.current;
          if (p?.x !== end.x || p?.y !== end.y || p?.frame !== undefined) setPose({ x: end.x, y: end.y, facing: end.facing });
          rafRef.current = requestAnimationFrame((t) => tickRef.current(t));
        }
      }
      return;
    }
    arriveRef.current(job);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engine, bump, adventure]);
  /** A click held through a locked walk (heldClick.ts): played once the walk has ended and the input is free. */
  const objectClickRef = useRef<(objectId: string, as?: { verb: string; item?: string }) => void>(() => {});
  // the click held through a staged moment (only the latest one: a newer click replaces it)
  const stagedHeldRef = useRef<HeldClick | null>(null);
  const playHeld = (held: HeldClick) => {
    if (held.staged && stagedHeldRef.current !== held) return;   // replaced by a newer click
    const e = engineRef.current;
    const w = walkRef.current;
    const turn = heldClickTurn(held, {
      viewId: e.getCurrentView().id, gameOver: e.isGameOver(), inputLocked: inputLockedRef.current,
      overlay: !!(e.getDialogue() || e.getActiveWidget()), coop: !!coopRef.current,
      walking: !w ? 'none' : w.locked ? 'scripted' : 'player', ms: performance.now(),
      staged: e.isLockedMoment() || e.isStaging(),
      talking: e.isTalking() || e.getQueuedLines().length > 0,
    });
    if (held.staged && turn !== 'wait') stagedHeldRef.current = null;
    if (turn === 'run') objectClickRef.current(held.objectId, { verb: held.verb, item: held.item });
    else if (turn === 'wait') {
      if (w?.locked && !held.staged) { w.held = held; return; }      // another crossing follows: it plays as that one ends
      window.setTimeout(() => playHeld(held), 120);
    }
  };
  /** A click on the picture's input lock (a `lock_input` line being said): the room's thing under it, if the opening
   *  holds it (heldClick.ts `lockedLineHoldsClick`), is held as a staged click and played when the moment ends. */
  const holdLockedClick = (x: number, y: number) => {
    const e = engineRef.current;
    if (typeof document.elementsFromPoint !== 'function') return;
    let objectId: string | null = null;
    for (const n of document.elementsFromPoint(x, y)) {
      if ((n as HTMLElement).closest('[data-input-locked]')) continue;
      if ((n as HTMLElement).closest('[data-character]')) continue;
      const t = (n as HTMLElement).closest('[data-object-id], [data-object-hit-pad]');
      objectId = t ? t.getAttribute('data-object-id') ?? t.getAttribute('data-object-hit-pad') : null;
      break;
    }
    if (!lockedLineHoldsClick({ objectId, heroObject: e.getCharacterPlacement()?.object_id, coop: !!coopRef.current,
      opening: !playerActedRef.current || prologueRef.current.active })) return;
    const verb = activeVerb === 'auto' ? e.smartVerb(objectId!) : activeVerb;
    const held: HeldClick = { objectId: objectId!, verb, item: selectedItem ?? undefined, viewId: e.getCurrentView().id,
      at: performance.now(), staged: true, opening: true };
    stagedHeldRef.current = held;
    playHeld(held);
  };
  /** Where a walk leaves him: its last point, facing its finalFacing or the way the last leg went. */
  const walkEndFacing = (job: WalkJob): Pt & { facing: Facing } => {
    const end = job.path[job.path.length - 1];
    const prev = job.path.length > 1 ? job.path[job.path.length - 2] : end;
    const dx = end.x - prev.x;
    const idle = engine.getCharacterPlacement()?.sprite_set ?? '';
    const want = job.finalFacing ?? (job.path.length > 1 ? facingFromDelta(dx, end.y - prev.y) : engine.getCharacterPlacement()?.facing ?? 'right');
    return { x: end.x, y: end.y, facing: resolveFacing(want, directionsOf(idle), dx) };
  };
  /** A walk has ended: his position, then the click it was for. Once only; in co-op at the host's moment. */
  const arriveRef = useRef<(job: WalkJob) => void>(() => {});
  arriveRef.current = (job: WalkJob) => {
    if (job.done) return;
    job.done = true;
    if (walkRef.current === job) { cancelAnimationFrame(rafRef.current); walkRef.current = null; }
    if (exitRef.current?.job === job) { window.clearTimeout(exitRef.current.timer); exitRef.current = null; setStandIn(null); }
    if (engine.getCurrentView().id !== job.viewId || engine.isGameOver()) { setPose(null); bump(); return; }
    engine.setCharacterPosition(walkEndFacing(job));
    setPose(null);
    if (job.pending) runRef.current(job.pending.objectId, job.pending.verb, job.pending.itemId);
    // an arrival can run events (a floor zone's flag changed: the crocodile's bank), so draw what they started
    else onEngineChangeRef.current();
  };

  const tick = useCallback((now: number) => {
    const job = walkRef.current;
    if (!job) return;
    if (engine.getCurrentView().id !== job.viewId || engine.isGameOver()) {
      walkRef.current = null;
      job.gate?.cancel();
      setPose(null);
      return;
    }
    // By elapsed time (engine/walkStep.ts): the same ground per second at any frame rate. A long frame goes in
    // sub-steps along the path, each at its own spot's speed (depth), and a stall counts for a quarter second at most.
    const speedAt = (travelled: number) => {
      if (job.speed != null) return job.speed;
      const at = pointAlong(job.path, travelled).pt;
      return (adventure.character?.walk_speed ?? 150) * depthScaleAt(job.area, at.y, at.x) * (job.area.speed ?? 1);
    };
    const here = pointAlong(job.path, job.travelled).pt;
    const step = advanceWalk(job, (now - job.last) / 1000, speedAt, pathLength(job.path));
    job.last = now;
    job.travelled = step.travelled;
    job.walkTime = step.walkTime;
    const speed = step.speed;
    const steps = job.locked ? null : stepConfig(job.area, job.walkSet);
    const ws = adventure.character?.sprite_sets[job.walkSet];
    const motion = job.area.motion ?? adventure.character?.walk_motion ?? 'paced';
    const synced = motion !== 'smooth' && !!ws && (ws.frame_rate ?? 0) > 0;
    let shownAt = job.travelled;
    let frame: number | undefined;
    if (synced) {
      // The walk-cycle frame and the footsteps share one clock with the movement.
      const cols = ws!.columns, phase = job.walkTime * ws!.frame_rate!;
      // a step sounds as the cycle enters a plant frame; a long frame that skipped one still sounds it, once
      const { frameNo, changed, step: plant } = walkFrame(job.walkTime, ws!.frame_rate!, cols, job.lastFrame);
      if (changed) {
        job.lastFrame = frameNo; job.shown = job.travelled;
        if (steps && plant) playStep(steps);
      }
      frame = frameNo % cols;
      if (motion === 'stepped') {
        // Sierra-style: the drawn position only advances when the frame changes.
        shownAt = job.shown;
      } else {
        // "paced": continuous, but each stride slows as the foot plants and speeds up mid-stride.
        // Offset is 0 at every frame boundary, so he never jumps; speed varies between (1 - pulse) and (1 + pulse).
        const pulse = Math.min(0.95, Math.max(0, adventure.character?.walk_pulse ?? 0.6));
        const stride = speed / ws!.frame_rate!, u = phase - frameNo;
        shownAt = Math.max(0, job.travelled - (pulse * stride * Math.sin(2 * Math.PI * u)) / (2 * Math.PI));
      }
    } else if (steps && now >= job.stepAt) {
      playStep(steps);
      job.stepAt = now + (steps.interval * 1000) / Math.max(0.3, depthScaleAt(job.area, here.y, here.x));
    }
    if (pointAlong(job.path, job.travelled).done) { finishWalk(job); return; }
    const { pt, leg } = pointAlong(job.path, shownAt);
    const a = job.path[Math.max(0, leg - 1)], b = job.path[Math.max(1, leg)] ?? a;
    const facing = job.routeFacing ?? resolveFacing(facingFromDelta(b.x - a.x, b.y - a.y), directionsOf(job.walkSet), b.x - a.x);
    // a traverse's fade_out: drawn on top of the room the whole way, fading over its last seconds (no occluder cuts him)
    const opacity = job.fadeOut ? fadeOutOpacity(pathLength(job.path) - shownAt, speed, job.fadeOut) : undefined;
    setPose({ x: pt.x, y: pt.y, facing, sprite_set: job.walkSet, frame, ...(opacity !== undefined ? { opacity } : {}) });
    rafRef.current = requestAnimationFrame((t) => tickRef.current(t));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engine, adventure, finishWalk, muted]);
  const tickRef = useRef(tick);
  tickRef.current = tick;

  /** Walk to `target` (snapped onto the floor), then run `pending` if given. Returns false if he can't walk here. */
  const startWalk = useCallback(
    (target: { x: number; y: number }, pending: WalkJob['pending'], finalFacing?: Facing): boolean => {
      if (walkRef.current?.locked) {
        // crossing a rope: ignore clicks until he's across. A co-op command came from a screen where he is across:
        // he is here too (the engine put him at the end when it began)
        if (!coopStampRef.current) return true;
        finishWalk(walkRef.current);
      }
      const area = walkableNow();
      if (!area) return false;
      const superseding = !!exitRef.current;
      const exit = !walkRef.current && !superseding && !prefersReducedMotion() ? engine.getHidingExit() : null;
      engine.noteWalk(); // a pose or scripted walk still to end keeps its deeds but never walks him back over this one
      if (!superseding) engine.stopHiding(); // walking brings him out of hiding (at once, in the engine; exit_steps are only shown)
      const placed = engine.getCharacterPlacement()!;
      const from = drawnAt() ?? { x: placed.x, y: placed.y };
      const sets = adventure.character?.sprite_sets ?? {};
      const walkSet = sets[placed.sprite_set]?.walk ?? (sets.walk ? 'walk' : placed.sprite_set);
      const prev = walkRef.current;
      const job: WalkJob = {
        path: findPath(area, from, target), travelled: 0, last: performance.now(),
        viewId: engine.getCurrentView().id, area, walkSet, pending, finalFacing,
        stepAt: prev ? prev.stepAt : performance.now() + 60,
        // a redirect keeps the walk cycle going instead of restarting it
        walkTime: prev ? prev.walkTime : 0,
        lastFrame: prev ? prev.lastFrame : -1,
        shown: 0,
      };
      // co-op: the end of the walk is timed by the host's game (it is named by this command, the same everywhere)
      if (engine.getTiming() !== 'none') job.gate = engine.deferred('walk', () => arriveRef.current(job));
      // getting out of a hiding pose: the walk waits for the steps and goes where the last click says
      if (exitRef.current) {
        exitRef.current.job.gate?.cancel();
        exitRef.current.job = job;
        return true;
      }
      engine.dismissMessages();
      if (!pending) tutorialEvent('walked');
      if (exit) {
        const holder = { job, timer: 0 };
        exitRef.current = holder;
        const viewId = engine.getCurrentView().id, epoch = engine.getEpoch();
        const step = (i: number) => {
          if (exitRef.current !== holder) return;
          // something else took over (a new hiding, another room, a restart or undo, the end): no walk
          const over = engine.isHiding() || engine.isGameOver() || engine.getCurrentView().id !== viewId || engine.getEpoch() !== epoch;
          if (over || i >= exit.steps.length) {
            exitRef.current = null;
            setStandIn(null);
            if (over) holder.job.gate?.cancel();
            else beginWalkRef.current(holder.job);
            bump();
            return;
          }
          const st = exit.steps[i];
          setStandIn(st.object);
          if (st.sound) playSound(st.sound);
          holder.timer = window.setTimeout(() => step(i + 1), st.seconds * 1000);
        };
        step(0);
        return true;
      }
      prev?.gate?.cancel();
      beginWalkRef.current(job);
      return true;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [engine, adventure, pose, walkableNow, finishWalk, tutorialEvent, playSound, bump],
  );
  /** Set a planned walk going (at once, or after the hiding pose's exit steps). */
  const beginWalkRef = useRef<(job: WalkJob) => void>(() => {});
  beginWalkRef.current = (job: WalkJob) => {
    if (job.done) return;   // co-op: the host's game had him there already
    cancelAnimationFrame(rafRef.current);
    if (walkRef.current && walkRef.current !== job) walkRef.current.gate?.cancel();
    job.last = performance.now();
    walkRef.current = job;
    if (pathLength(job.path) < 0.5) {
      // no walk at all: every game decides that the same way, so it ends now everywhere
      if (job.gate) job.gate.now(); else finishWalk(job);
      return;
    }
    rafRef.current = requestAnimationFrame((t) => tickRef.current(t));
  };
  const startWalkRef = useRef(startWalk);
  startWalkRef.current = startWalk;
  // leaving the game: no exit step fires after it
  useEffect(() => () => { if (exitRef.current) window.clearTimeout(exitRef.current.timer); }, []);

  /** Carry him along a traverse route (the engine has already put him at its end). */
  traverseRef.current = (route) => {
    const area = engine.getWalkArea();
    const len = pathLength(route.path);
    // no route to speak of (the engine sends a still traverse as one point): no walk frames, he stands where it ends
    if (!area || route.path.length < 2 || len < 1) {
      if (walkRef.current?.locked) { cancelAnimationFrame(rafRef.current); walkRef.current = null; setPose(null); }
      bump();
      return;
    }
    cancelAnimationFrame(rafRef.current);
    walkRef.current?.gate?.cancel();
    const placed = engine.getCharacterPlacement();
    const sets = adventure.character?.sprite_sets ?? {};
    const idle = placed?.sprite_set ?? 'idle';
    const walkSet = route.sprite_set ?? sets[idle]?.walk ?? (sets.walk ? 'walk' : idle);
    const job: WalkJob = {
      path: route.path, travelled: 0, last: performance.now(), viewId: engine.getCurrentView().id, area, walkSet,
      pending: null, stepAt: 0, walkTime: 0, lastFrame: -1, shown: 0, locked: true, endAt: route.end,
      speed: route.seconds ? len / route.seconds : undefined, routeFacing: route.route_facing,
      ...(route.fade_out ? { fadeOut: route.fade_out } : {}),
    };
    // begun under a dip to black, or chained straight on from such a traverse: the HUD stays down through it (the
    // Marguerite's first-room round 5: the item tray came back while Ida was still sliding down the shot line)
    if (performance.now() < darkUntilRef.current || cineWalkRef.current) {
      job.cine = true;
      cineWalkRef.current = true;
      setCineWalk(true);
    }
    walkRef.current = job;
    // his first frame faces the way the walk starts, as every later frame does (the tick's own rule), never the way
    // he will face at its end: that flicked him the wrong way for a frame or two at the start (the Tinker, Dec 29 2026)
    const p0 = route.path[0];
    const p1 = route.path.find((q) => Math.hypot(q.x - p0.x, q.y - p0.y) >= 1) ?? p0;
    const startFacing = route.route_facing
      ?? (p1 !== p0 ? resolveFacing(facingFromDelta(p1.x - p0.x, p1.y - p0.y), directionsOf(walkSet), p1.x - p0.x) : placed?.facing);
    setPose({ x: p0.x, y: p0.y, facing: startFacing, sprite_set: walkSet, frame: 0 });
    rafRef.current = requestAnimationFrame((t) => tickRef.current(t));
  };

  /** Walk in through the door he came by (character.walk_in): an ordinary walk, so any click takes over. */
  walkInRef.current = (route) => {
    const area = engine.getWalkArea();
    if (!area || route.path.length < 2) return;
    cancelAnimationFrame(rafRef.current);
    walkRef.current?.gate?.cancel();
    const placed = engine.getCharacterPlacement();
    const sets = adventure.character?.sprite_sets ?? {};
    const idle = placed?.sprite_set ?? 'idle';
    const walkSet = sets[idle]?.walk ?? (sets.walk ? 'walk' : idle);
    const now = performance.now();
    walkRef.current = {
      path: route.path, travelled: 0, last: now, viewId: engine.getCurrentView().id, area, walkSet,
      pending: null, finalFacing: route.end.facing, stepAt: now + 60, walkTime: 0, lastFrame: -1, shown: 0,
    };
    setPose({ x: route.path[0].x, y: route.path[0].y, facing: route.end.facing, sprite_set: walkSet, frame: 0 });
    rafRef.current = requestAnimationFrame((t) => tickRef.current(t));
  };

  useEffect(() => () => cancelAnimationFrame(rafRef.current), []);

  /** Turn to face an object without moving (Look/Talk in a walking view). */
  const faceToward = useCallback((objectId: string) => {
    if (!walkableNow()) return;
    stopWalk();
    const p = engine.getCharacterPlacement();
    const f = engine.getObjectFocus(objectId);
    if (!p || !f) return;
    const dx = f.x - p.x;
    engine.setCharacterPosition({ x: p.x, y: p.y, facing: resolveFacing(facingFromDelta(dx, f.y - p.y), directionsOf(p.sprite_set), dx) });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engine, walkableNow, stopWalk, adventure]);

  /** Is this point (960x720) on the player character's figure? His drawn pixels, inside his current set's `hitbox` if
   *  it has one (a prone swimmer is a long low box); the middle of his frame until the sheet is read (heroHit.ts). */
  const onCharacter = useCallback((pt: { x: number; y: number }) => {
    // his drawn pixels (heroHit.ts, the hover's test too), the body box only until his sheet has been read
    return onHeroPixels(engine, adventure.metadata.id, pt);
  }, [engine, adventure]);

  /** What a click on a thing means now: a `fallbacks.self` line if it lands on him, its action key, and whether it
   *  is "next line" (the same click again while its lines are still being said) rather than a new action. */
  const clickPlanRef = useRef<(objectId: string, verb: string, itemId?: string) => { own: ReturnType<AdventureEngine['fallbackEntry']>; action: string; next: boolean }>(null!);
  clickPlanRef.current = (objectId, verb, itemId) => {
    // A view with its own `fallbacks.self` answers a click on the player even when a hotspot sits behind him
    // (and that click is its own action, not the hotspot's: clickAction.ts); an item too, with a `self.use_item` pool,
    // unless the thing takes that item itself, is drawn in front of him there, or the point is off his drawn pixels
    // (heroHit.ts `heroOwnsClick`, which the hover name asks too)
    const pt = clickPointRef.current;
    const held = itemId ? adventure.items.find((i) => i.id === itemId) : undefined;
    const own = pt && heroOwnsClick(engine, adventure.metadata.id, verb, objectId, itemId, pt)
      ? engine.fallbackEntry(verb, 'self', '', held?.name ?? '', undefined, { itemInLine: held?.name_in_line, itemFallback: held?.fallback, itemSelf: held?.on_self })
      : null;
    const action = clickActionKey({ objectId, verb, itemId, onSelf: !!own });
    const a = voiceRef.current;
    const next = isNextLineClick(action, lastAction.current, engine.isChainBusy() || (engine.isSayingLastAction() && !!a && !a.paused && !a.ended), engine.isTalking());
    return { own, action, next };
  };

  // The verb a click on a thing runs: the current one (auto: the thing's smart verb), except that a finger's tap on a
  // plain way out leaves by it under Look or Talk too (touchExits.ts: no hover on touch to show it is a way out).
  // A mouse click never changes. Co-op sends the verb this gives, as any click's.
  const tapVerb = (objectId: string): string => {
    const verb = activeVerb === 'auto' ? engine.smartVerb(objectId) : activeVerb;
    if (!lastPointerWasTouch()) return verb;
    const obj = adventure.objects.find((o) => o.id === objectId);
    return touchExitVerb({ verb, touch: true, plain: !!obj && plainWayOut(obj, engine.exitOpen(objectId)), hasItem: !!selectedItem, obj,
      lookNow: verb === 'look' ? engine.interactionNow(objectId, 'look') : null });
  };
  const handleObjectClick = useCallback(
    // `as`: the verb (and item) to click with instead of the cursor's (play.cjs drives a route through here)
    (objectId: string, as?: { verb: string; item?: string }) => {
      const stamp = coopStampRef.current;
      // A click on the hero himself while a staged moment plays or a scripted walk carries him is a click on nothing:
      // it skips the line and is never held to be answered after (the Marguerite's round 18: her own Look said over
      // the climax's last line). heldClick.ts `heroClickIsEmpty`.
      if (!stamp && !as && heroClickIsEmpty({ objectId, heroObject: engine.getCharacterPlacement()?.object_id,
        locked: engine.isLockedMoment(), walkLocked: !!walkRef.current?.locked, coop: !!coopRef.current })) {
        skipTalk(true);
        return;
      }
      if (walkRef.current?.locked) {
        if (!stamp) {
          // he's mid-crossing, hands full: the click is held and played as the crossing ends (heldClick.ts)
          walkRef.current.held = {
            objectId, verb: as ? as.verb : tapVerb(objectId),
            item: as ? as.item : selectedItem ?? undefined, viewId: engine.getCurrentView().id, at: performance.now(),
          };
          return;
        }
        finishWalk(walkRef.current);   // co-op: he is across on the screen this command came from
      }
      const itemId = as ? as.item : selectedItem ?? undefined;
      const verb = itemId ? 'use_item' : as ? as.verb : tapVerb(objectId);
      const cursorVerb = as ? as.verb : activeVerb;
      // A staged moment still playing (an opening's lines said sitting down, engine.isLockedMoment()): a click that
      // would move him is held and played once the moment is over, never run in a pause between its lines (heldClick.ts)
      if (!stamp && !coopRef.current && engine.isLockedMoment()) {
        // a click on a thing mid-moment only skips the line: never answered after it, with a line gone stale (round 19).
        // A way out is still held; so is anything in the opening, before the player's first action (heldClick.ts)
        const opening = !playerActedRef.current || prologueRef.current.active;
        if (!as && thingClickIsEmpty({ locked: true, coop: false, opening,
          exit: engine.isExit(objectId) && verb !== 'look' && verb !== 'talk' && !itemId })) {
          skipTalk(true);
          return;
        }
        const from = drawnAt() ?? undefined;
        const movesHero = walkableNow() && !engine.actsInPlace(objectId, verb, itemId)
          && (verb === 'look' ? !!engine.getLookApproach(objectId, from) : verb === 'talk' ? !!engine.getTalkApproach(objectId, from) : true);
        if (holdsForMoment({ locked: true, coop: false, verb, movesHero })) {
          const held: HeldClick = { objectId, verb: as ? as.verb : verb === 'use_item' ? activeVerb : verb, item: itemId,
            viewId: engine.getCurrentView().id, at: performance.now(), staged: true, opening };
          stagedHeldRef.current = held;
          playHeld(held);
          return;
        }
      }
      const plan = clickPlanRef.current(objectId, verb, itemId);
      const { own, action } = plan;
      // A try that only gets a line keeps the item in hand, to try on the next thing (as the classic games did); a use
      // that does something puts it away. A route's scripted use (`as`) always puts it away.
      const keepItem = !!itemId && !as && !engine.itemUseActs(objectId, itemId);
      // The same click again while its lines are still being said is "next line", never the whole thing again
      // (co-op: as the host's game judged it, whatever this screen's voice is doing)
      if (stamp?.next ?? plan.next) {
        skipTalk(true);
        return;
      }
      // Anything else is a new action: the rest of what the last one was saying is dropped (its effects still apply)
      cutTalk(action);
      {
        if (own) {
          if (!itemId) markVerbUsed(cursorVerb);
          if (!keepItem) setSelectedItem(null);
          engine.dismissMessages(); engine.showMessage(own.text, own.voice); playPendingSounds(); bump(); return;
        }
      }
      if (!itemId) markVerbUsed(cursorVerb);
      if (itemId && !keepItem) setSelectedItem(null);
      // The opening has no generic filler lines: a verb a thing doesn't answer to just clears the line (Move still walks).
      if (prologueActive && verb !== 'move' && !adventure.objects.find((o) => o.id === objectId)?.interactions.some((x) => x.verb === verb || (verb === 'hand' && x.verb === 'take'))) {
        engine.dismissMessages(); bump(); return;
      }
      if (prologueActive && verb === 'move' && !walkableNow() && !engine.isExit(objectId)) { engine.dismissMessages(); bump(); return; }
      if (!walkableNow()) { runInteraction(objectId, verb, itemId); return; }
      if (verb === 'look') {
        // A look range (ADVENTURE_SCHEMA → Look range): too far to make it out, so he walks until he can, then looks.
        // Planned from where he is drawn now (mid-walk too); a click on the way replaces it like any walk.
        const from = drawnAt() ?? undefined;
        const stop = engine.getLookApproach(objectId, from);
        if (stop) { startWalk(stop, { objectId, verb, itemId }, stop.facing); bump(); return; }
      }
      if (verb === 'talk') {
        // A talk range (ADVENTURE_SCHEMA → Talk range): he walks up to a person before he speaks
        const from = drawnAt() ?? undefined;
        const stop = engine.getTalkApproach(objectId, from);
        if (stop) { startWalk(stop, { objectId, verb, itemId }, stop.facing); bump(); return; }
      }
      if (verb === 'look' || verb === 'talk') {
        faceToward(objectId);
        runInteraction(objectId, verb, itemId);
        return;
      }
      // Move on anything that isn't an exit (clickAction.ts `moveOnThing`): a thing with its own Move answer now walks
      // him over and then says it, like Hand; anything else (a rug, a floor grating, the ceiling pipes) walks to the spot.
      const moveKind = verb === 'move'
        ? moveOnThing({ isExit: engine.isExit(objectId), movesAlong: engine.movesAlong(objectId), ownMove: !!engine.interactionNow(objectId, 'move') })
        : null;
      if (moveKind === 'walk') {
        if (clickPointRef.current) startWalk(clickPointRef.current, null);
        bump();
        return;
      }
      if (moveKind === 'answer' && !engine.actsInPlace(objectId, verb) && !engine.getApproach(objectId)) {
        // no stand spot of its own (walk_to: false): walk to the clicked spot, then answer
        if (clickPointRef.current) { startWalk(clickPointRef.current, { objectId, verb }); bump(); return; }
        faceToward(objectId);
        runInteraction(objectId, verb);
        return;
      }
      // done where he lies (interaction.in_place while hiding): no walk, no getting up
      if (engine.actsInPlace(objectId, verb, itemId)) { runInteraction(objectId, verb, itemId); return; }
      const approach = engine.getApproach(objectId);
      if (!approach) {
        faceToward(objectId);
        runInteraction(objectId, verb, itemId);
        return;
      }
      startWalk(approach, { objectId, verb, itemId }, approach.facing);
      bump();
    },
    [engine, activeVerb, selectedItem, bump, runInteraction, walkableNow, faceToward, startWalk, finishWalk, prologueActive, adventure, onCharacter, markVerbUsed, pose, skipTalk, cutTalk, playPendingSounds],
  );
  objectClickRef.current = handleObjectClick;


  /** A double-click on a way out leaves at once (setting.quick_exit; quickExit.ts): the walk to it is skipped and its
   *  Move runs, once, from the spot the walk would have ended on, through the walk's own arrival, so the game is in
   *  the very state a walk would have left it in (his spot, the floor zone under it, then the interaction). A single
   *  player's game only: in a shared game the walk's end is the host's to time. */
  const handleObjectDoubleClick = useCallback((objectId: string) => {
    const first = tapVerb(objectId);
    const pending = walkRef.current?.pending;
    const patrols = adventure.patrols ?? [];
    const ok = quickExitAllowed({
      setting: adventure.setting.quick_exit, view: engine.getCurrentView().quick_exit,
      isExit: engine.isExit(objectId), hasItem: !!selectedItem, hiding: engine.isHiding() || !!exitRef.current,
      patrolNear: patrols.length > 0 && engine.conditionsHold([{ type: 'any_of', conditions: patrols.map((p) => ({ type: 'patrol_near', patrol: p.id })) }] as Condition[]),
      locked: !!walkRef.current?.locked || inputLockedRef.current || (!coopRef.current && engine.isLockedMoment()), gameOver: engine.isGameOver(), coop: !!coopRef.current,
      verb: first, pendingHere: !!pending && pending.objectId === objectId && pending.verb === 'move' && !walkRef.current?.done,
    });
    if (!ok || engine.getDialogue() || engine.getActiveWidget()) return;
    cutTalk(clickActionKey({ objectId, verb: 'move' }));
    const approach = walkableNow() && !engine.actsInPlace(objectId, 'move') ? engine.getApproach(objectId) : null;
    if (!approach) {
      // no floor here (or done in place): nothing to skip. Move was not the first click's verb, so it has not run.
      if (first !== 'move') runInteraction(objectId, 'move');
      return;
    }
    startWalk(approach, { objectId, verb: 'move' }, approach.facing);
    const job = walkRef.current;
    if (job && !job.done && job.pending?.objectId === objectId) arriveRef.current(job);
    bump();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [engine, adventure, activeVerb, selectedItem, walkableNow, startWalk, runInteraction, cutTalk, bump]);

  /** Does a click here, on no thing, walk him there? (clickAction.ts `emptyClickWalks`: Move always, any other verb
   *  on open floor.) The same answer on every screen's own click; the walk itself is the host-ordered `walk`. */
  const emptyWalks = (point?: { x: number; y: number }): boolean => {
    const area = point ? walkableNow() : null;
    if (!point || !area) return false;
    const plain = activeVerb === 'move' || activeVerb === 'auto';
    return emptyClickWalks({
      verb: activeVerb, hasItem: !!selectedItem, walkable: true, floorClick: adventure.setting.floor_click,
      onFloor: plain || isOnFloor(area, point), talking: !plain && talkingNow(), onSelf: !plain && onCharacter(point),
    });
  };
  const handleEmptyClick = useCallback((point?: { x: number; y: number }) => {
    // A staged moment still playing (an opening's lines said sitting down, a climax): a click on the floor, the water
    // or the hero only skips the line being said. It never walks him off mid-scene, and never answers with a line of
    // its own between the moment's lines (the Marguerite's round 17: "Water, and the light moving in it." six times
    // over STOP, W-H-O and MARCHAND). heldClick.ts `momentHoldsClick`.
    if (momentHoldsClick({ locked: engine.isLockedMoment(), coop: !!coopRef.current })) { skipTalk(true); return; }
    // a floor click under Look, Hand or Talk is a walk, not a use of that verb (the badge's count stays honest)
    const walks = emptyWalks(point);
    if (!selectedItem && (!walks || activeVerb === 'move' || activeVerb === 'auto')) markVerbUsed(activeVerb);
    if (point && walks) {
      cutTalk('walk');   // walking off is a new action: the rest of what was being said is dropped
      startWalk(point, null);
      bump();
      return;
    }
    // A click on nothing while something is being said only skips to the next line
    if (skipTalk(true)) return;
    lastAction.current = '';
    engine.dismissMessages();
    // A click on the player character (clicks pass through him to whatever is behind): the adventure's "self" lines.
    // A view's own `fallbacks.self` answers even during a prologue.
    if (point && onCharacter(point) && (!prologueActive || engine.getCurrentView().fallbacks?.self)) {
      const heldItem = selectedItem ? adventure.items.find((i) => i.id === selectedItem) : undefined;
      const own = engine.fallbackEntry(selectedItem ? 'use_item' : plainVerb, 'self', '', heldItem?.name ?? '', undefined,
        { itemInLine: heldItem?.name_in_line, itemFallback: heldItem?.fallback, itemSelf: heldItem?.on_self });
      if (own) { engine.showMessage(own.text, own.voice); setSelectedItem(null); playPendingSounds(); bump(); return; }
    }
    // The opening has no unvoiced filler: an empty click there just clears the line.
    if (prologueActive) { setSelectedItem(null); bump(); return; }
    const pick = (pool: string[]) => engine.narrate(pool[Math.floor(Math.random() * pool.length)]);
    const held = selectedItem ? adventure.items.find((i) => i.id === selectedItem) : undefined;
    const ownEmpty = engine.fallbackEntry(selectedItem ? 'use_item' : plainVerb, 'empty', '', held?.name ?? '', undefined,
      { itemInLine: held?.name_in_line, itemFallback: held?.fallback });
    if (ownEmpty) { engine.showMessage(ownEmpty.text, ownEmpty.voice); setSelectedItem(null); playPendingSounds(); bump(); return; }
    if (selectedItem) {
      engine.showMessage(
        pick([
          "You can't use that here.",
          "There's nothing here to use that on.",
          "That won't work on empty space.",
        ]),
      );
      setSelectedItem(null);
      bump();
    } else {
      const pools: Record<string, string[]> = {
        move: [
          "You can't go that way.",
          "There's no passage there.",
          "That direction leads nowhere.",
          "You don't see an exit there.",
        ],
        look: [
          "You don't see anything noteworthy there.",
          "Nothing catches your eye.",
          "Just the walls of the room.",
          "Nothing unusual in that spot.",
        ],
        hand: [
          "There's nothing to interact with there.",
          "You grasp at nothing.",
          "Your hand finds only empty air.",
          "Nothing useful within reach there.",
        ],
        talk: [
          "There's nobody to talk to there.",
          "You speak into the silence. No reply.",
          "Your words echo back unanswered.",
          "Nobody responds.",
        ],
      };
      const pool = pools[plainVerb] ?? ['Nothing happens.', "That doesn't do anything."];
      engine.showMessage(pick(pool));
      bump();
    }
  }, [engine, adventure, activeVerb, plainVerb, selectedItem, bump, walkableNow, startWalk, prologueActive, onCharacter, skipTalk, cutTalk, playPendingSounds, talkingNow]);

  const VERB_ORDER = simpleVerbs ? ['auto', 'look', 'move', 'hand', 'talk'] : ['look', 'move', 'hand', 'talk'];

  const selectedItemRef = useRef<string | null>(null);
  selectedItemRef.current = selectedItem;
  /** The verb changed by the player's own hand (right-click, wheel, a number key, the chip): counted for the nudge. */
  const verbChanged = useCallback(() => {
    setVerbCycles((n) => n + 1);
    // (the verb icon used to flash beside the pointer here; the owner found it noisy: the cursor itself shows the verb)
    tutorialEvent('verb_changed');
  }, [tutorialEvent]);
  /** Right-click (and the wheel, the verb chip): the next verb, or with `dir` -1 the one before. With an item in hand
   *  it only puts the item away: the verb stays where it was. */
  const handleCycleVerb = useCallback((dir: number = 1) => {
    if (selectedItemRef.current) { setSelectedItem(null); return; }
    setActiveVerb((prev) => stepVerb(VERB_ORDER, prev, dir < 0 ? -1 : 1));
    verbChanged();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [verbChanged, simpleVerbs]);
  /** May a key or the wheel change the verb now? Not while a conversation, puzzle, cinematic, the journal, the menu,
   *  a code, save or cursor screen has the keys, nor once the game is over. */
  const cursorsOpenRef = useRef(false);
  cursorsOpenRef.current = cursorsOpen;
  const activeVerbRef = useRef(activeVerb);
  activeVerbRef.current = activeVerb;
  const verbInputOk = useCallback(() => !overlayKeysRef.current && !cursorsOpenRef.current && !engineRef.current.isGameOver(), []);
  // Keys 1-4 pick a verb outright, in the cycle's order (look, move, hand, talk; with simple_verbs 1 is the smart
  // verb). Never while typing (a code, a save's name, chat) or while something else has the keys.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || isTypingTarget(e.target as HTMLElement | null) || !verbInputOk()) return;
      const verb = verbForKey(VERB_ORDER, e.key, e.code);
      if (!verb) return;
      e.preventDefault();
      setSelectedItem(null);
      if (activeVerbRef.current !== verb) { setActiveVerb(verb); verbChanged(); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [verbInputOk, verbChanged, simpleVerbs]);
  // The mouse wheel over the picture steps the verb both ways (full-screen play: the framed layout's page scrolls).
  const wheelState = useRef(newWheelState());
  useEffect(() => {
    if (!fullscreen) return;
    const onWheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey || !verbInputOk()) return;   // ctrl+wheel is the browser's zoom
      const t = e.target as HTMLElement | null;
      if (!t?.closest?.('[data-game-view]')) return;
      const step = wheelVerbStep(wheelState.current, e.deltaY, e.deltaMode, performance.now());
      if (step) handleCycleVerb(step);
    };
    window.addEventListener('wheel', onWheel, { passive: true });
    return () => window.removeEventListener('wheel', onWheel);
  }, [fullscreen, verbInputOk, handleCycleVerb]);

  /** One item used on another in the items panel: they combine (or say why not). */
  const combineNow = useCallback((a: string, b: string) => {
    cutTalk(`combine|${a}|${b}`);
    undoRef.current = engine.snapshot();
    const result = engine.combineItems(a, b);
    if (result.success) {
      setCombinedOnce(true);
      // A successful combination sounds like getting a new item (setting.sounds.combine, else item_pickup).
      const combineSound = adventure.setting.sounds?.combine ?? adventure.setting.sounds?.item_pickup;
      if (combineSound) playSound(combineSound);
    }
    setSelectedItem(null);
    playPendingSounds();
    takeMoves();
    bump();
    return result;
  }, [engine, bump, playPendingSounds, playSound, adventure, cutTalk]);
  const handleItemSelect = useCallback(
    (itemId: string) => {
      // a staged moment: an item may be taken in hand, but nothing is said or combined over its lines
      const held = momentHoldsClick({ locked: engine.isLockedMoment(), coop: !!coopRef.current });
      if (held && selectedItem !== itemId) { setSelectedItem(itemId); return; }
      if (selectedItem && selectedItem !== itemId) {
        combineNow(selectedItem, itemId);
      } else if (selectedItem === itemId) {
        setSelectedItem(null);
      } else {
        // taken in hand: announced once, by the "Using X" label (full screen) or the strip's own line (framed); no
        // caption of its description beside it (first-room panel round 2: three announcements at once). A Look on the
        // item (right-click, or Look as the verb) still says its `examine`/description.
        setSelectedItem(itemId);
        tutorialEvent('item_selected');
      }
    },
    [engine, selectedItem, tutorialEvent, combineNow],
  );

  const handleItemExamine = useCallback(
    (itemId: string) => {
      if (momentHoldsClick({ locked: engine.isLockedMoment(), coop: !!coopRef.current })) { skipTalk(true); return; }
      cutTalk(`examine|${itemId}`);
      engine.examineItem(itemId, 'look');
      playPendingSounds();
      takeMoves();
      bump();
    },
    [engine, bump, playPendingSounds, cutTalk, skipTalk],
  );

  // A click on the subtitle skips the line being said (the next line of the chain comes), else puts it away
  const handleDismiss = useCallback(() => {
    if (skipTalk(true)) return;
    stopVoice();
    engine.dismissMessages();
    bump();
  }, [engine, bump, stopVoice, skipTalk]);

  /** Death screen: put the game back to just before the move that killed him. */
  const handleUndo = useCallback(() => {
    if (!undoRef.current) return;
    cancelAnimationFrame(rafRef.current);
    walkRef.current?.gate?.cancel();
    walkRef.current = null;
    setPose(null);
    engine.restore(undoRef.current, { patrolGrace: 15 });   // a patrol that caught him is pushed back: the whole warning again, and time to act
    trackRef.current?.undo();
    // back from a death with his back to us (the reach that killed him), he turns to the camera where he stands, as he
    // idles (Blackmarsh's first-room panel, round 2: Gus stood back to camera under the light after Undo)
    const at = engine.getCharacterPosition();
    if (at?.facing === 'up' && !engine.isHiding()) engine.setCharacterPosition({ ...at, facing: 'down' });
    stopAllAudio({ oneShotsOnly: true });   // the death sting stops; the room's ambience and music carry on
    setSelectedItem(null);
    bump();
  }, [engine, bump]);

  /** A new game: from the start, or from a password's state (setting.passwords). */
  const restartFrom = useCallback((password: Password | null) => {
    undoRef.current = null;
    saveDue.current = { auto: false, slot: null };   // a save due in the old game is not this one's
    cancelAnimationFrame(rafRef.current);
    walkRef.current = null;
    setPose(null);
    // a clean slate for the ears too: every sound stops, and the new game's ambience and music start afresh
    engineRef.current.dispose();
    stopAllAudio();
    voiceCtx.current = null;
    prevAudioKey.current = '';
    if (musicRef.current) { musicRef.current.src = ''; musicRef.current = null; }
    setAudioRun((n) => n + 1);
    engineRef.current = freshEngine(adventure, password);
    armTimingRef.current(engineRef.current);
    engineRef.current.beginGame();   // a restart starts in the ship, past any prologue (a password's game has begun already)
    setActiveVerb(simpleVerbs ? 'auto' : 'look');
    setSelectedItem(null);
    setInventoryOpen(false);
    setRevealQueue([]);
    quietCodes.current = new Set();
    if (password) setCodeToast(`Code accepted · ${password.title}`);
    bump();
  }, [adventure, bump]);
  const handleRestart = useCallback(() => restartFrom(null), [restartFrom]);
  // A save waits until the moment has played out (saves.ts saveReady, AdventureEngine.canSave): a snapshot holds the
  // state, never the delays, beats, poses and cutscene still to come, and a restore drops them, so a save taken in the
  // middle came back with nothing left to finish it (the Tinker's build, Dec 28 2026). The autosave and a ☰ Save made
  // mid-moment are due here and written the first time the game is at rest; a restart, a restore or a death drops them.
  const saveDue = useRef<{ auto: boolean; slot: number | null }>({ auto: false, slot: null });
  const saveReadyNow = () => saveReady(engineRef.current, { busy: !!walkRef.current || !!exitRef.current || inputLockedRef.current || cinematicUp
    || performance.now() < darkUntilRef.current, talking: talkingNow() });
  const saveReadyRef = useRef(saveReadyNow);
  saveReadyRef.current = saveReadyNow;
  useEffect(() => {
    const t = window.setInterval(() => {
      const due = saveDue.current;
      if (!due.auto && due.slot === null) return;
      if (engineRef.current.isGameOver()) { due.auto = false; due.slot = null; return; }
      if (!saveReadyRef.current()) return;
      if (due.auto) writeSave(adventure.metadata.id, saveEntryRef.current('auto'));
      if (due.slot !== null) {
        const slot = due.slot;
        setCodeToast(writeSave(adventure.metadata.id, saveEntryRef.current(slot)) ? `Game saved · slot ${slot}` : 'The game could not be saved here');
      }
      due.auto = false; due.slot = null;
    }, 250);
    return () => window.clearInterval(t);
  }, [adventure]);
  // the autosave: kept each time he enters a room (not the first room as the game opens, not in an opening or after
  // the end), so the card's Continue and ☰ Restore always have the last room
  const autosaveView = useRef<string | null>(null);
  useEffect(() => {
    const e = engineRef.current;
    if (autosaveView.current === null) { autosaveView.current = viewNow; return; }
    if (autosaveView.current === viewNow) return;
    autosaveView.current = viewNow;
    if (!savesOn(adventure) || prologueActive || cinematicUp || e.isGameOver() || dev.isDev) return;
    saveDue.current.auto = true;   // written once the moment has played out (saveReady)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewNow]);
  // and each time he scores (a one-room game has no room changes to autosave on)
  const scoreNow = engineRef.current.getScore();
  const autosaveScore = useRef(scoreNow);
  useEffect(() => {
    const e = engineRef.current;
    if (scoreNow <= autosaveScore.current) { autosaveScore.current = scoreNow; return; }
    autosaveScore.current = scoreNow;
    if (!savesOn(adventure) || prologueActive || cinematicUp || e.isGameOver() || dev.isDev) return;
    saveDue.current.auto = true;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scoreNow]);

  // Saved games (saves.ts): a slot or the autosave holds the engine's snapshot plus the room, score and time
  const saveEntry = (slot: SaveEntry['slot']): SaveEntry => {
    const e = engineRef.current;
    return { slot, room: e.getCurrentView().name, score: e.getScore(), ...(adventure.setting.max_score ? { maxScore: adventure.setting.max_score } : {}), at: new Date().toISOString(), snap: e.snapshot() };
  };
  const saveEntryRef = useRef(saveEntry);
  saveEntryRef.current = saveEntry;
  /** ☰ Save game: written now if the game is at rest, else once the moment has played out ('later'). */
  const saveTo = (slot: number): boolean | 'later' => {
    if (saveReadyNow()) return writeSave(adventure.metadata.id, saveEntry(slot));
    saveDue.current.slot = slot;
    return 'later';
  };
  /** ☰ Restore game: a new game put back exactly as saved (sounds, walks and poses of the old one stop). */
  const restoreSave = useCallback((entry: SaveEntry) => {
    restartFrom(null);
    engineRef.current.dispose();
    engineRef.current = restoredEngine(adventure, entry.snap);
    armTimingRef.current(engineRef.current);
    trackRef.current?.restore();
    quietCodes.current = new Set(loadReachedCodes(adventure.metadata.id));
    setCodeToast(`Game restored · ${entry.room}`);
    bump();
  }, [restartFrom, adventure, bump]);
  /** ☰ → Test: go to a room… (testing aid): a new game put in the state the route had there, then its `then` effects
   *  (the win card's game_over). Nothing of the game being played carries over. */
  const startTest = useCallback((t: TestStart) => {
    restartFrom(null);
    engineRef.current.dispose();
    engineRef.current = restoredEngine(adventure, fullSnap(adventure, t.snap));
    armTimingRef.current(engineRef.current);
    quietCodes.current = new Set(loadReachedCodes(adventure.metadata.id));
    if (t.then?.length) engineRef.current.runEffects(t.then);
    setTutIndex(null);
    if (startHoldsItems(t)) setItemTip('done');   // items already in hand: no first-item tip (testStarts.ts)
    playPendingSounds();
    setCodeToast(`Test start · ${t.label}`);
    bump();
  }, [restartFrom, adventure, bump, playPendingSounds]);

  const handleNavigateBack = useCallback(() => {
    // Leaving a view the way you came sounds like entering it did (a silent close-up stays silent).
    const leaving = engine.getCurrentView().enter_sound;
    engine.navigateBack();
    // stepping back runs the events, and one may stage him (a climb back down the tree he went up): draw it now,
    // not on the next change, or he stands at the old spot until something else happens
    takeMoves();
    playPendingSounds();
    const s = leaving !== undefined ? leaving : adventure.setting.sounds?.room_transition;
    if (s) playSound(adventure.setting.sounds?.[s] ?? s);
    prevViewRef.current = engine.currentViewId;
    bump();
  }, [engine, bump, playSound, playPendingSounds, adventure]);

  const handleHint = useCallback(() => {
    if (momentHoldsClick({ locked: engine.isLockedMoment(), coop: !!coopRef.current })) { skipTalk(true); return; }
    tutorialEvent('hint_used');
    trackRef.current?.hint();
    const hint = engine.askHint();
    if (hint) {
      engine.showMessage(hint);
      playPendingSounds();              // a voiced hint (ViewHint.voice) is heard as well as read
    } else {
      engine.showMessage('No hints available for this room.');
    }
    bump();
  }, [engine, bump, tutorialEvent, playPendingSounds, skipTalk]);

  const handleDevViewChange = useCallback(
    (viewId: string) => {
      engine.navigateToView(viewId);
      bump();
    },
    [engine, bump],
  );

  const handleDevHighlight = useCallback(
    (objectId: string | null) => {
      setWalkthroughHighlights(objectId ? [objectId] : []);
    },
    [],
  );

  const handleDevCharOverride = useCallback(
    (override: Parameters<typeof engine.setCharacterOverride>[0]) => {
      engine.setCharacterOverride(override);
      bump();
    },
    [engine, bump],
  );

  const handleDialogueSelect = useCallback(
    (index: number) => {
      undoRef.current = engine.snapshot();
      // the prompt's own voice (show_dialogue.voice) stops as he answers
      const asked = engine.getDialogue()?.voice;
      if (asked && voiceRef.current?.dataset.voiceFile === asked) stopVoice();
      engine.selectDialogueChoice(index);
      // the answer's lines are the choice's, not the click that opened the talk: the same Talk again while they are
      // said is a new conversation, never "next line" (the independent panel's round 24: a second Talk on Preacher,
      // Shoes or the pipe did nothing, with a real mouse, until his answer had ended)
      lastAction.current = CHOICE_ACTION;
      playPendingSounds();
      takeMoves();   // a choice that changes the room walks him in from its door, as a click does
      bump();
    },
    [engine, bump, playPendingSounds, stopVoice],
  );

  // show_dialogue.return: a conversation comes back once its answer's words are said (the game at rest: no line, voice,
  // pose or chain), so the player picks the next question or leaves. Each screen brings it back as its own game gets to
  // rest; in co-op an answer that arrives first brings it back on the host too (validateCmd)
  useEffect(() => {
    const id = window.setInterval(() => {
      const e = engineRef.current;
      if (e.hasDialogueReturn() && e.isAtRest() && !walkRef.current && e.reopenDialogue()) bump();
    }, 150);
    return () => window.clearInterval(id);
  }, [bump]);

  // tools/playthrough/play.cjs plays a route as the player does: each step through the player's own click handlers, so
  // walking, stand spots, look and talk ranges, traverses and the next-line rule run as they do for a real click.
  // `__playerClick` clicks an object's middle with a verb (and item); false while he can't act (mid-crossing).
  // The route waits for rest, not for the last line to end, so a repeated action is never read as "next line".
  Object.assign(window as unknown as Record<string, unknown>, {
    __playerClick: (objectId: string, verb: string, item?: string): boolean => {
      if (walkRef.current?.locked) return false;
      const f = engine.getObjectFocus(objectId);
      clickPointRef.current = f ? { x: f.x, y: f.y } : null;
      lastAction.current = '';
      handleObjectClick(objectId, { verb, item });
      return true;
    },
    // a click on no thing at a point (the floor, the water, or the hero himself): what an impatient player's click does
    __playerEmptyClick: (x: number, y: number): boolean => {
      if (walkRef.current?.locked) return false;
      handleEmptyClick({ x, y });
      return true;
    },
    __playerCombine: (a: string, b: string) => combineNow(a, b),
    __playerChoose: (index: number) => handleDialogueSelect(index),
    __playerExamine: (itemId: string) => handleItemExamine(itemId),
    __playerBack: () => handleNavigateBack(),
    // a walk across the floor to a point (a route's `walk` step: where he stands matters in a game with floor zones)
    __playerWalk: (x: number, y: number): boolean => {
      if (walkRef.current?.locked || !walkableNow()) return false;
      cutTalk('walk');
      startWalk({ x, y }, null);
      bump();
      return true;
    },
  });
  const handleWidgetKey = useCallback(() => { engine.pressWidgetKey(); }, [engine]);
  const handleWidgetSubmit = useCallback(
    (entry: string[]) => {
      undoRef.current = engine.snapshot();
      const result = engine.submitWidget(entry);
      playPendingSounds();
      takeMoves();
      bump();
      return result;
    },
    [engine, bump, playPendingSounds],
  );
  const handleWidgetClose = useCallback(() => { engine.closeWidget(); bump(); }, [engine, bump]);

  // Co-op's shared keypad: one entry for every player, built from the host's ordered `wkey` commands, so every
  // screen holds the same entry and submits it at the same command (it is UI state, not engine state: a wrong entry
  // clears at once on every screen, and only its red flash is timed).
  type Pad = { wid: string | null; entry: PadPress[]; flash: PadPress[] | null; feedback: string | null; seq: number };
  const padRef = useRef<Pad>({ wid: null, entry: [], flash: null, feedback: null, seq: 0 });
  const [pad, setPadState] = useState<Pad>(padRef.current);
  const setPad = (p: Pad) => { padRef.current = p; setPadState(p); };
  const coopKeypadPress = (i: number, slot: number) => {
    const e = engineRef.current;
    const w = e.getActiveWidget();
    if (!w || w.widget_type !== 'keypad') return;
    const keys = keypadKeys(w);
    const k = keys[i];
    if (!k) return;
    const p = padRef.current.wid === w.id ? padRef.current : { wid: w.id, entry: [], flash: null, feedback: null, seq: padRef.current.seq };
    const length = keypadLength(w);
    if (p.entry.length >= length) return;
    e.pressWidgetKey();
    const snd = k.sound ?? w.config.press_sound;
    if (snd) playSound(adventure.setting.sounds?.[snd] ?? snd);
    const entry = [...p.entry, { i, slot }];
    if (entry.length < length) { setPad({ ...p, entry, flash: null, feedback: null, seq: p.seq + 1 }); return; }
    const r = handleWidgetSubmit(entry.map((x) => keys[x.i].value));
    if (r.solved) { setPad({ ...p, entry, flash: null, feedback: null, seq: p.seq + 1 }); return; }
    if (w.config.fail_sound) playSound(adventure.setting.sounds?.[w.config.fail_sound] ?? w.config.fail_sound);
    const failed: Pad = { wid: w.id, entry: [], flash: entry, feedback: r.feedback ?? 'Nothing happens.', seq: p.seq + 1 };
    setPad(failed);
    window.setTimeout(() => { if (padRef.current.flash === failed.flash) setPad({ ...padRef.current, flash: null }); }, 450);
  };
  const coopKeypadClear = () => setPad({ ...padRef.current, entry: [], flash: null, feedback: null });
  const handleRhythmFinish = useCallback((solved: boolean) => {
    undoRef.current = engine.snapshot();
    engine.finishRhythm(solved);
    playPendingSounds();
    takeMoves();
    bump();
  }, [engine, bump, playPendingSounds]);
  /** setting.actions: a HUD button (hold your breath and listen). */
  const handleAction = useCallback((id: string) => {
    if (walkRef.current?.locked) return;
    if (momentHoldsClick({ locked: engine.isLockedMoment(), coop: !!coopRef.current })) { skipTalk(true); return; }
    undoRef.current = engine.snapshot();
    engine.runAction(id);
    playPendingSounds();
    takeMoves();
    bump();
  }, [engine, bump, playPendingSounds, skipTalk]);
  // an action's key (setting.actions[].key): runs it only while its button is on screen, so the same rules decide
  // (its `when`, no cinematic, no end card); onActionUI goes through co-op like a click
  const actionUIRef = useRef<(id: string) => void>(() => {});
  useEffect(() => {
    const keyed = (adventure.setting.actions ?? []).filter((a) => typeof a.key === 'string' && a.key.length === 1);
    if (!keyed.length) return;
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat || /INPUT|TEXTAREA|SELECT/.test(t.tagName) || t.isContentEditable) return;
      for (const a of keyed) {
        if (a.key!.toLowerCase() !== e.key.toLowerCase()) continue;
        if (!document.querySelector(`[data-action="${CSS.escape(a.id)}"]`)) continue;
        e.preventDefault();
        actionUIRef.current(a.id);
        return;
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [adventure]);
  /** Death screen: back to the start of the zone (set_checkpoint). */
  const handleCheckpoint = useCallback(() => {
    cancelAnimationFrame(rafRef.current);
    walkRef.current = null;
    setPose(null);
    engine.restoreCheckpoint();
    trackRef.current?.checkpoint();
    stopAllAudio({ oneShotsOnly: true });   // the death sting stops
    undoRef.current = null;
    setSelectedItem(null);
    prevViewRef.current = engine.currentViewId;
    bump();
  }, [engine, bump]);

  // ── Prologue and cutscenes ─────────────────────────────────────────────────
  /** Start the wake-up staging (setting.wake) in the current view; the prologue is over. */
  const startWake = useCallback(() => {
    engineRef.current.beginGame();
    setPrologueActive(false);
    setWakeArmed(true);
    setEyeOpen(false);
    setStandingUp(false);
  }, []);
  /** The intro cinematic ended: into the prologue's first view (or the wake-up, without a prologue). */
  const handleIntroComplete = useCallback((skipped = false) => {
    setShowIntro(false);
    if (!prologueActive || !prologue) {
      engine.beginGame();   // the game proper starts as the cinematic ends (held back at mount, see introHolds)
      playPendingSounds();
      bump();
      return;
    }
    engine.runEffects([{ type: 'set_view', view: prologue.view, sound: null }]);
    setPrologueEntered(true);
    prevViewRef.current = engine.currentViewId;
    // a cold open whose last shot cuts straight into play needs no fade; otherwise fade up from its black
    // (a skipped cinematic has faded to black whatever its last transition, so the prologue fades up too)
    if (skipped || !adventure.setting.intro_scenes?.length || adventure.setting.intro_scenes.slice(-1)[0]?.transition !== 'cut') setPrologueFade(true);
    else { setSeamlessCut(true); window.setTimeout(() => setSeamlessCut(false), 400); }
    playPendingSounds();
    bump();
  }, [engine, prologue, prologueActive, playPendingSounds, bump]);
  // No opening cinematic: the prologue starts at once (its first view can have its own enter_camera move).
  useEffect(() => { if (prologueActive && !showIntro && !coopGateRef.current.startsWith('w')) handleIntroComplete(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  /** Co-op: the session started the game. On time, the opening plays here as it does alone (what the mount effects
   *  above held back); late, this player is past it and takes the host's state (the session restores it next). */
  const openCoopGate = (late: boolean) => {
    if (coopGateRef.current !== 'waiting') return;
    coopGateRef.current = late ? 'late' : 'open';
    setCoopGate(coopGateRef.current);
    if (late) {
      setShowIntro(false);
      setPrologueActive(false);
      setPrologueEntered(true);
      setCameraQuiet(false);
      setWakeArmed(false);
      setSkipEyeTransition(true);
      setStandingUp(true);
      return;
    }
    if (!prologueActive) { if (!introHolds) engine.beginGame(); }
    else if (!showIntro) handleIntroComplete();
    playPendingSounds();
    bump();
  };
  /** Skip the prologue (from the intro's skip button or the title-bar button): straight to the real start and the wake-up. */
  const skipPrologue = useCallback(() => {
    setShowIntro(false);
    if (!prologueActive) { engine.beginGame(); playPendingSounds(); bump(); return; }
    cancelAnimationFrame(rafRef.current);
    walkRef.current = null;
    setPose(null);
    stopVoice();
    engine.cancelDelays();
    if (engine.getCutscene()) engine.finishCutscene();
    if (engine.currentViewId !== adventure.setting.initial_view) {
      engine.runEffects([{ type: 'set_view', view: adventure.setting.initial_view, sound: null }]);
    }
    engine.clearPendingSounds();
    engine.dismissMessages();
    prevViewRef.current = engine.currentViewId;   // startWake → beginGame() shows the opening message
    undoRef.current = null;
    setSelectedItem(null);
    startWake();
    bump();
  }, [engine, prologueActive, adventure, stopVoice, startWake, playPendingSounds, bump]);
  /** "skip intro" (or Escape) on the opening cinematic: into a playable prologue as if the cinematic had ended (the
   *  prologue keeps its own skip button), else straight to the start (introSkipLands). */
  const skipIntro = useCallback(() => {
    trackRef.current?.skipIntro();
    if (introSkipLands(!!(prologueActive && prologue)) === 'prologue') handleIntroComplete(true);
    else { openingSkipRef.current = startOpeningSkip(performance.now()); setOpeningSkipping(true); skipPrologue(); }
  }, [prologueActive, prologue, handleIntroComplete, skipPrologue]);
  // Skip intro also skips the lines the landing locks input for (the player asked to skip; a single player's game
  // only: a shared game's opening has no Skip). Each is skipped as his own click would skip it (skipTalk →
  // engine.skipLine): never an effect, and a beat waiting on the voice goes on as if the clip had ended, so the game
  // ends up exactly where it would have. It stops at the first line that doesn't lock input, when nothing is staged
  // any more, when the player clicks or presses a key, or after 45 s.
  const [openingSkipping, setOpeningSkipping] = useState(false);
  const skipTalkRef = useRef(skipTalk);
  skipTalkRef.current = skipTalk;
  useEffect(() => {
    if (!openingSkipping) return;
    const startedAt = performance.now();
    let took = false;
    const stop = () => { openingSkipRef.current = null; setOpeningSkipping(false); };
    const mine = (e: Event) => { if (e.isTrusted && performance.now() - startedAt > 400 && !(e as KeyboardEvent).repeat) took = true; };
    window.addEventListener('pointerdown', mine, true);
    window.addEventListener('keydown', mine, true);
    const t = window.setInterval(() => {
      const s = openingSkipRef.current;
      const e = engineRef.current;
      if (!s) { stop(); return; }
      const step = openingSkipStep(s, performance.now(), {
        talking: talkingNow(), lockedLine: lockedLineNow(),
        busy: e.isBusy({ lines: false }) || !!walkRef.current || !!exitRef.current || openingBusyRef.current || inputLockedRef.current,
        staging: stagingNow(), over: took || e.isGameOver() || !!coopRef.current,
      });
      if (step === 'skip') skipTalkRef.current(false);
      else if (step === 'done') stop();
    }, 60);
    return () => { window.clearInterval(t); window.removeEventListener('pointerdown', mine, true); window.removeEventListener('keydown', mine, true); };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [openingSkipping]);
  /** A cutscene ended (or was skipped): its `then` effects, and the wake-up if it asked for one. */
  const handleCutsceneEnd = useCallback(() => {
    cancelAnimationFrame(rafRef.current);
    walkRef.current = null;
    setPose(null);
    const { wake } = engine.finishCutscene();
    prevViewRef.current = engine.currentViewId;
    undoRef.current = null;
    if (wake) { setProloguePlayed(true); startWake(); }
    playPendingSounds();
    bump();
  }, [engine, startWake, playPendingSounds, bump]);
  const endPrologueFade = useCallback(() => setPrologueFade(false), []);

  /** The tips this player will see, in order: the prologue's own, or the ones repeating it for a player who skipped it. */
  const sawPrologue = prologueActive || prologuePlayed;
  const tipRoute = tutorialSteps.map((_, i) => i).filter((i) => {
    const pr = tutorialSteps[i].prologue;
    return pr === 'only' ? sawPrologue : pr === 'if_skipped' ? !sawPrologue : true;
  });
  /** The current tip is on screen (not waiting for its room, the wake-up or a cinematic). */
  const tipVisible = tutIndex !== null && !cinematicUp && !(wakeArmed && !standingUp) && engine.checkConditions(tutorialSteps[tutIndex]?.when);
  // A tip with a voice speaks once, when it first shows, after whatever is being said has finished.
  const tipVoiced = useRef(new Set<number>());
  useEffect(() => {
    const st = tutIndex !== null ? tutorialSteps[tutIndex] : null;
    if (!tipVisible || !st?.voice || tipVoiced.current.has(tutIndex!)) return;
    let t = 0;
    const go = () => {
      const v = voiceRef.current;
      if (v && !v.paused && !v.ended) { t = window.setTimeout(go, 300); return; }
      tipVoiced.current.add(tutIndex!);
      playSound(st.voice!);
    };
    t = window.setTimeout(go, 500);
    return () => clearTimeout(t);
  }, [tipVisible, tutIndex, tutorialSteps, playSound]);

  const messages = engine.getMessages();
  const inventory = engine.getInventory();
  useEffect(() => {
    if (!fullscreen || !itemsPinned || playerPinned.current || inventory.length <= 5) return;
    const t = window.setInterval(() => { if (!overItems.current) setItemsPinned(false); }, 6000);
    return () => window.clearInterval(t);
  }, [fullscreen, itemsPinned, inventory.length]);
  // The "?" button glows after a minute with no new line and no new item: a player who is stuck may not know it's there.
  const [hintPulse, setHintPulse] = useState(false);
  // an exit hint's label in the bottom-right corner hides the room's name meanwhile (exitHintOverName, GameView)
  const [exitPillOverName, setExitPillOverName] = useState(false);
  const nameLeft = engine.getCurrentView().name_corner === 'left';
  // the figures the room's name keeps off: the poses standing in his place, and the hero himself where he is drawn
  // (Tilly's polish round 5: on a phone 'Grandpa's Attic' sat over her legs as she stood by Biscuit's pouf)
  const heroAt = engine.isHiding() ? null : (pose?.x !== undefined && pose?.y !== undefined ? { x: pose.x, y: pose.y } : engine.getCharacterPlacement());
  const nameFeet = [...engine.getPoseFeet(), ...(heroAt ? [{ x: heroAt.x, y: heroAt.y }] : [])];
  // the room's name is drawn inside the scaled stage: on a phone its 13 px came out about 7 screen px, unreadable over
  // the Marguerite's rope coil (first-room panel round 3). Like the hover names (GameView labelPx), it never reads
  // under 12.5 screen px, and on a short stage it sits on a soft dark backing, so a busy floor never swallows it.
  // Polish round 13 (at 844x390 'Teo's Launch' was still about 12 px of cream on the light planks, on the frame's foot
  // edge): 13.5 screen px at least, full-strength cream on a darker backing, lifted a few px off the edge.
  const roomNameK = fullscreen && stageScale < 0.96 ? 13.5 / 13 / stageScale : 1;
  // The Marguerite's first-room round 5 (the polish lead): at 1280 and 1366 'Teo's Launch' was cream on tan planks with
  // only its outline, while the phone had a plate. Every size full screen gets the plate now; only the phone's is scaled.
  const roomNameFit = roomNameK > 1
    ? { fontSize: `${Math.round(13 * roomNameK * 10) / 10}px`, lineHeight: `${Math.round(17 * roomNameK)}px`, maxWidth: '30vw',
        padding: `${Math.round(roomNameK)}px ${Math.round(6 * roomNameK)}px`, borderRadius: 4, background: 'rgba(10,10,8,0.72)',
        color: 'rgb(240, 222, 166)', marginBottom: `${Math.round(15 * roomNameK)}px` }
    : fullscreen ? { padding: '1px 6px', borderRadius: 4, background: 'rgba(10,10,8,0.62)', color: 'rgb(240, 222, 166)' } : null;
  const progressKey = `${messages.join('|')}#${inventory.length}`;
  useEffect(() => {
    setHintPulse(false);
    const t = window.setTimeout(() => setHintPulse(true), 60000);
    return () => clearTimeout(t);
  }, [progressKey]);
  // setting.item_tip: the first item of a game brings a one-time tip on how items work. It shows once, the first
  // time the player holds an item with nothing else on screen (no cinematic, no death screen), and never again
  // this session: not on other screens, not after Undo, a checkpoint or a restart (the state lives here, not in the
  // engine's snapshots), and never late: a death while it waits retires it.
  const itemTipOn = adventure.setting.item_tip !== false && !tipsOff && (!(dev.isDev || dev.skipIntro) || dev.forceTutorial);
  const [itemTip, setItemTip] = useState<'pending' | 'shown' | 'done'>('pending');
  const itemTipBlocked = cinematicUp || engine.isGameOver();
  // it waits until the game is at rest (as a reached password's banner does), so it never sits beside the line that
  // gave the item, unvoiced in a voiced game; its 9 s start then
  useEffect(() => {
    if (itemTip !== 'pending' || !itemTipOn || inventory.length === 0 || itemTipBlocked) return;
    // shown after 2 s at rest; or, if the game never comes to rest (a patrol, a cycle), after 30 s of nobody talking:
    // that clock pauses while a line is said, so an opening monologue (Follow the Water's) never gets the tip in the middle
    let calm = 0;
    let quiet = 0;
    const t = window.setInterval(() => {
      const e = engineRef.current;
      const uiBusy = (window as unknown as { __uiBusy?: () => boolean }).__uiBusy?.() ?? false;
      const talking = talkingNow() || e.isTalking();
      calm = e.isAtRest() && !stagedMoment(e, !!walkRef.current?.locked) && !talking && !uiBusy && !e.getCloseupImage() ? calm + 1 : 0;
      if (!talking) quiet += 250;
      if (calm >= 8 || (quiet > 30000 && !stagedMoment(e))) setItemTip('shown');
    }, 250);
    return () => window.clearInterval(t);
  }, [itemTip, itemTipOn, inventory.length, itemTipBlocked, talkingNow]);
  useEffect(() => { if (tipsOff && itemTip === 'shown') setItemTip('done'); }, [tipsOff, itemTip]);
  // a death before it ever came to rest: its moment (the first pickup) has passed, so it never turns up after Undo
  // (Blackmarsh's first-room panel, round 2: the tip surfaced for the first time after the Lights Out death)
  const deadNow = engine.isGameOver();
  useEffect(() => { if (deadNow && itemTip !== 'done' && inventory.length > 0) setItemTip('done'); }, [deadNow, itemTip, inventory.length]);
  // it belongs to the screen where the item was found: leaving it (or selecting an item) retires the tip
  const itemTipView = useRef<string | null>(null);
  useEffect(() => {
    if (itemTip !== 'shown') { itemTipView.current = null; return; }
    if (itemTipView.current === null) itemTipView.current = viewNow;
    else if (itemTipView.current !== viewNow) setItemTip('done');
  }, [itemTip, viewNow]);
  useEffect(() => { if (selectedItem && itemTip === 'shown') setItemTip('done'); }, [selectedItem, itemTip]);
  const widgetOpenNow = !!engine.getActiveWidget();
  useEffect(() => { if (widgetOpenNow && itemTip === 'shown') setItemTip('done'); }, [widgetOpenNow, itemTip]);   // a widget opening ends the tip
  // setting.score_format: the score in the adventure's own words ("{score} of {max} stars!"); default "Score: 7 of 20"
  const scoreText = () => {
    const max = adventure.setting.max_score;
    const fmt = adventure.setting.score_format ?? (max ? 'Score: {score} of {max}' : 'Score: {score}');
    return fmt.replace(/\{score\}/g, String(engine.getScore())).replace(/\{max\}/g, String(max ?? ''));
  };
  // setting.bonus_format: the bonus points (add_score `bonus: true`) as their own line under the score, never part of
  // it; none found: setting.bonus_none, or no line (scoreLines.ts); on the win card only
  const bonusText = (won: boolean): string | null => endBonusLine(adventure.setting, engine.getBonus(), won);
  // item_tip `{text, voice}`: said out loud as it shows (once); on a touch screen its tap words (itemTip.ts)
  const itemTipLine = itemTipFor(adventure.setting, TOUCH_SCREEN);
  const itemTipVoice = itemTipLine.voice;
  // A line said while the tip shows (a Look straight after it) hides the tip until the line has gone: the two never
  // share the screen (on a phone the tip sat clipped against the subtitle box: Halfmoon's first-room panel). Its 9 s
  // count only while it is on screen.
  const itemTipHeld = messages.length > 0;
  const itemTipHeldRef = useRef(itemTipHeld);
  itemTipHeldRef.current = itemTipHeld;
  // its voice is said only while its words are up, and heard whole: a line that cuts it off (a hint asked straight
  // after it: Follow the Water's first-room panel heard 0.3 s of it) hides the tip, and the voice starts again from the
  // top when the tip comes back; once it has played to its end it is never said again
  const itemTipVoiceDone = useRef(false);
  useEffect(() => {
    if (itemTip !== 'shown' || !itemTipVoice || itemTipHeld || itemTipVoiceDone.current) return;
    const audio = playSound(itemTipVoice);
    if (!audio) { itemTipVoiceDone.current = true; return; }
    audio.addEventListener('ended', () => { itemTipVoiceDone.current = true; });
    // an unvoiced line hides the tip too: its voice stops with its words (and starts over when they come back)
    return () => {
      if (!itemTipHeldRef.current || itemTipVoiceDone.current || audio.paused) return;
      if (voiceRef.current === audio) stopVoice(); else audio.pause();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [itemTip, itemTipHeld]);
  // once it has been read (3 s up, or its voice heard to the end), anything that hides it retires it: it is a one-time
  // tip, never back after a line or the Items tray (Follow the Water's first-room panel, round 3: on a phone it came
  // back after the player had opened Items)
  const itemTipRead = useRef(false);
  useEffect(() => {
    if (itemTip !== 'shown') return;
    let shownMs = 0;
    const t = window.setInterval(() => {
      if (!itemTipHeldRef.current) shownMs += 250;
      if (shownMs >= 3000 || itemTipVoiceDone.current) itemTipRead.current = true;
      if (shownMs >= 9000) setItemTip('done');
    }, 250);
    return () => clearInterval(t);
  }, [itemTip]);
  useEffect(() => { if (itemTip === 'shown' && itemTipHeld && itemTipRead.current) setItemTip('done'); }, [itemTip, itemTipHeld]);
  // opening the Items (the tray it is about) is the tip taken in
  useEffect(() => { if (itemTip === 'shown' && (itemsOpenRaw || inventoryOpen)) setItemTip('done'); }, [itemTip, itemsOpenRaw, inventoryOpen]);
  // setting.item_tab_pulse (default on): the first item of the game makes the full-screen Items tab glow for ~3 s
  // "every": each new item pulses the tab again and shows its icon there for ~1.5 s
  const [itemTabPulse, setItemTabPulse] = useState(false);
  const [arrivedItem, setArrivedItem] = useState<string | null>(null);
  const itemTabPulsed = useRef(false);
  const knownItems = useRef<Set<string> | null>(null);
  const pulseEvery = adventure.setting.item_tab_pulse === 'every';
  const inventoryKey = inventory.map((i) => i.id).join('|');
  useEffect(() => {
    const ids = inventoryKey ? inventoryKey.split('|') : [];
    const before = knownItems.current;
    knownItems.current = new Set(ids);
    if (adventure.setting.item_tab_pulse === false || ids.length === 0 || itemTipBlocked) return;
    const fresh = before ? ids.filter((id) => !before.has(id)) : ids;
    if (pulseEvery ? fresh.length === 0 : itemTabPulsed.current) return;
    itemTabPulsed.current = true;
    setItemTabPulse(true);
    if (pulseEvery) setArrivedItem(fresh[fresh.length - 1]);
    const t = window.setTimeout(() => setItemTabPulse(false), pulseEvery ? 1600 : 3200);
    const t2 = window.setTimeout(() => setArrivedItem(null), 1500);
    return () => { clearTimeout(t); clearTimeout(t2); setItemTabPulse(false); setArrivedItem(null); };
  }, [inventoryKey, itemTipBlocked, adventure.setting.item_tab_pulse, pulseEvery]);
  const noiseLevel = engine.getNoiseLevel();
  const gameOverResult = engine.getGameOverResult();
  // The end screen waits for the last line. Full screen: if a line is on screen (or its voice is still playing) when
  // the game ends, the end screen comes once there has been time to read it and the voice is done (or on a click or
  // key), so the ending's last words are never dimmed behind the card. The framed (?dev) layout shows it at once.
  const endSig = gameOverResult ? `${gameOverResult.won}|${gameOverResult.title ?? ''}|${gameOverResult.text}` : '';
  // A win ends the adventure on the menu: no Continue, the card says Play again with the best score (saves.ts)
  const wonNow = !!gameOverResult?.won;
  useEffect(() => {
    if (!wonNow || dev.isDev) return;
    recordFinish(adventure.metadata.id, engineRef.current.getScore(), adventure.setting.max_score);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wonNow]);
  const [endShown, setEndShown] = useState('');
  useEffect(() => {
    if (!endSig) { setEndShown(''); return; }
    const lines = engine.getMessages();
    const v = voiceRef.current;
    const voiceOn = () => { const a = voiceRef.current; return !!a && !a.paused && !a.ended; };
    if (!fullscreen || (lines.length === 0 && !(v && !v.paused))) { setEndShown(endSig); return; }
    // a voiced last line, heard to its end or still sounding, needs no reading time: the card follows its voice by
    // about a second (Blackmarsh's marsh, owner, Dec 24 2026: "such a long pause after gus stops speaking at the
    // end"; Follow the Water's falls, polish round 6: 4 s of empty ledge after she went over on her last words)
    const key = lines.join('\n');
    const heard = !voiceOn() && voiceDoneKey.current !== '' && voiceDoneKey.current === key;
    const voicedNow = voiceOn() && v?.dataset.lineKey === key;
    const watch = watchEndCard(performance.now(), lines.join(' ').length, voicedNow, heard);
    let done = false;
    const reveal = () => {
      if (done) return;
      done = true;
      clearInterval(poll);
      window.removeEventListener('pointerdown', onInput, true);
      window.removeEventListener('keydown', onInput, true);
      setEndShown(endSig);
    };
    const onInput = (e: Event) => {
      if ((e.target as HTMLElement | null)?.closest?.('[data-hud-menu],[data-hud-menu-panel]')) return;
      e.preventDefault(); e.stopPropagation(); reveal();
    };
    const poll = window.setInterval(() => {
      if (endCardDue(watch, performance.now(), voiceOn())) reveal();
    }, 200);
    window.addEventListener('pointerdown', onInput, true);
    window.addEventListener('keydown', onInput, true);
    return () => { done = true; clearInterval(poll); window.removeEventListener('pointerdown', onInput, true); window.removeEventListener('keydown', onInput, true); };
  }, [endSig, engine, fullscreen]);
  /** Where the hero is drawn, as fractions of the picture (0-1): a pose of his that shows (kneeling at the bowl,
   *  in the bunk) or, unless he hides, where he stands; null when neither. The dialogue box keeps clear of it. */
  const heroOnScreen = (): { x: number; y: number } | null => {
    const shown = new Set(engine.getHeroPosesShown());
    const o = engine.getVisibleObjects().find((v) => shown.has(v.id));
    const at = o ? (o.sprite ? o.position : { x: o.position.x + o.size.width / 2, y: o.position.y + o.size.height })   // a sprite's position is its feet
      : !engine.isHiding() ? engine.getCharacterPosition() ?? engine.getCharacterPlacement() : null;
    return at ? { x: at.x / 960, y: at.y / 720 } : null;
  };
  /** The hero's figure as drawn (fractions of the picture): his feet (heroOnScreen, or mid-walk where he is drawn)
   *  and his frame at that depth. A speaker's portrait keeps off it. */
  const heroBox = (): FigureBox | null => {
    const walking = pose?.x !== undefined && pose?.y !== undefined && !engine.isHiding() && !engine.getHeroPosesShown().length;
    const feet = walking ? { x: pose!.x! / 960, y: pose!.y! / 720 } : heroOnScreen();
    if (!feet) return null;
    const pl = engine.getCharacterPlacement();
    const area = engine.getWalkArea();
    const at = { x: feet.x * 960, y: feet.y * 720 };
    const b = heroFigureBox(adventure.character, pl ?? { x: at.x, y: at.y, sprite_set: 'idle' } as CharacterPlacement,
      area ? depthScaleAt(area, at.y, at.x) : 1, at);
    return b ? { x0: b.x / 960, x1: (b.x + b.w) / 960, y0: b.y / 720, y1: (b.y + b.h) / 720 } : null;
  };
  /** The end card is up: the HUD (items, room name, hint button) steps aside for it. */
  const endCardUp = !!endSig && endShown === endSig;
  // its voice (game_over `voice`) is said as the card appears
  const endVoiceSaid = useRef('');
  useEffect(() => {
    if (!endCardUp) { if (!endSig) endVoiceSaid.current = ''; return; }
    if (endVoiceSaid.current === endSig) return;
    endVoiceSaid.current = endSig;
    // game_over voice_parts: the card is said part by part, each clip after the last has ended (gone with the card)
    const clips = [gameOverResult?.voice, ...(gameOverResult?.voicesAfter ?? [])].filter((v): v is string => !!v);
    const sig = endSig;
    const say = (i: number) => {
      if (i >= clips.length || endVoiceSaid.current !== sig) return;
      const a = playSound(clips[i]);
      if (a && i + 1 < clips.length) a.addEventListener('ended', () => window.setTimeout(() => say(i + 1), 250), { once: true });
    };
    say(0);
  }, [endCardUp, endSig, gameOverResult?.voice, gameOverResult?.voicesAfter, playSound]);
  // The end of the game has its own sound (setting.sounds.death / win), and the music fades out under it.
  const endKey = gameOverResult ? (gameOverResult.won ? (endCardUp ? 'win' : null) : 'death') : null;
  const prevEndKey = useRef<string | null>(null);
  useEffect(() => {
    if (endKey === prevEndKey.current) return;
    prevEndKey.current = endKey;
    const m = musicRef.current;
    if (!endKey) { if (m && m.paused && !muted) m.play().catch(() => {}); return; }
    // a death's own sound (game_over `sound`), else the adventure's death / win sound
    const file = gameOverResult?.sound ?? adventure.setting.sounds?.[endKey];
    if (file) playSound(file);
    if (m && endKey === 'death') {
      fadeAudio(m, 0, 900);
      window.setTimeout(() => { m.pause(); m.volume = adventure.setting.music_volume ?? 0.3; }, 950);   // back at full volume for Undo
    }
  }, [endKey, gameOverResult?.sound, adventure, playSound, muted]);
  const closeupImage = engine.getCloseupImage();
  const dialogue = engine.getDialogue();
  // full screen: a conversation's menu waits while any line's caption is still up, whoever says it (dialogueHold.ts);
  // only a captioned line (lineKey) holds it, since that caption is sure to leave on its own
  const menuHeld = !!dialogue && fullscreen && !!lineKey && menuWaits(
    engine.getMessages().map((m) => ({ portrait: engine.getPortrait(m), speaker: engine.getSpeaker(m), text: m })));
  const activeWidget = engine.getActiveWidget();
  // the line beside an open widget fits the room left of its panel as drawn (a keypad with its reference beside the
  // keys is wider than a plain one), so it never runs over the panel's edge
  const [besideW, setBesideW] = useState<number | null>(null);
  const widgetUp = activeWidget?.id ?? null;
  useLayoutEffect(() => {
    if (!widgetUp) { setBesideW(null); return; }
    const measure = () => {
      const panel = document.querySelector('[data-keypad-look]');
      const stage = (document.querySelector('[data-lines]') as HTMLElement | null)?.offsetParent;
      if (!panel || !stage) return;
      const p = panel.getBoundingClientRect(), s = stage.getBoundingClientRect();
      setBesideW(Math.max(160, Math.round(p.left - s.left - s.width * 0.02 - 16)));
    };
    measure();
    const raf = requestAnimationFrame(measure);   // the panel scales to fit after its first layout
    window.addEventListener('resize', measure);
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', measure); };
  }, [widgetUp, messages.length]);
  overlayOpenRef.current = !!(closeupImage || dialogue || activeWidget || cinematicUp);
  // a conversation, puzzle, cinematic, the journal or the menu keeps its own keys (a close-up doesn't: talk first)
  overlayKeysRef.current = !!(dialogue || activeWidget || cinematicUp || journalOpen || hudMenuOpen || codeScreenOpen || testStartsOpen);
  const ambientText = engine.getCurrentView().ambient_text ?? adventure.setting.ambient_text;

  // A click on a close-up while something is being said skips the line; once all is said it closes the close-up
  const handleCloseupDismiss = useCallback(() => {
    if (skipTalk(true)) return;
    engine.dismissCloseup();
    bump();
  }, [engine, bump, skipTalk]);

  // ── Co-op (docs/STEAM.md → Part 3) ──────────────────────────────────────
  // Every click that changes the game goes to the session: the host plays it for everyone, a guest asks the host.
  // Each game plays a command through the same handlers a local click uses, so walks, lines and poses look the same.
  // Picking an item, cycling the verb, hints and the keypad's key presses stay on this player's own screen.
  const [coop, setCoop] = useState<CoopSetup | undefined>(coopAtStart);
  const coopRef = useRef<CoopSession | null>(null);
  const [coopPlayers, setCoopPlayers] = useState<Player[]>([]);
  const [coopStatus, setCoopStatus] = useState<{ text: string; ok: boolean }>({ text: '', ok: true });
  const [coopCursors, setCoopCursors] = useState<Record<number, RemoteCursor>>({});
  const [coopSlot, setCoopSlot] = useState(0);
  const [coopOn, setCoopOn] = useState(!!coopAtStart);
  // driver mode: who drives, the suggestions on screen (one per player, gone after 8 s or once played) and who asks
  const [coopCtl, setCoopCtl] = useState<Control | null>(null);
  const [suggestions, setSuggestions] = useState<ShownSuggestion[]>([]);
  const [askedBy, setAskedBy] = useState<number | null>(null);
  const lastSuggestAt = useRef(0);
  const suggestRef = useRef<(s: Suggestion) => void>(() => {});
  const noteRef = useRef<(text: string) => void>(() => {});
  const selectedRef = useRef<string | null>(null);
  selectedRef.current = selectedItem;
  const coopApply = useRef<(cmd: Cmd, slot: number, st?: Stamp) => void>(() => {});
  const coopRestore = useRef<(snap: unknown, rng: number | null, pad?: PadState, open?: OpenState) => boolean>(() => false);
  /** Guest: each time it took the host's state, and what that changed here (the harness reads it). */
  const coopHeals = useRef<{ at: number; healed: string[]; why: string }[]>([]);
  /** Another player's command must not drop the item this player has picked up (unless it's gone). */
  const keepSelection = (fn: () => void, slot: number) => {
    const mine = slot === (coopRef.current?.slot ?? 0);
    const keep = selectedRef.current;
    fn();
    if (!mine && keep) setSelectedItem(engineRef.current.getInventoryIds().includes(keep) ? keep : null);
  };
  const [introPage, setIntroPage] = useState(0);
  const openGateRef = useRef(openCoopGate);
  openGateRef.current = openCoopGate;
  /** The opening is still playing (or hasn't started): the game isn't at rest, so no state check runs mid-cinematic. */
  const openingBusyRef = useRef(false);
  openingBusyRef.current = gateWaiting || showIntro || !!engine.getCutscene() || prologueFade
    || (wakeArmed && !skipEyeTransition && !stagedIntro && (!eyeOpen || !wakeFaded || (!!standupSet && !standingUp)));
  /** The session went away while waiting (the host left): the game starts here alone rather than stay on the wait. */
  useEffect(() => { if (!coopOn && coopGateRef.current === 'waiting') openCoopGate(false); }, [coopOn]); // eslint-disable-line react-hooks/exhaustive-deps
  // whose action the lines on screen answer: another player's gets a small name chip in their colour on the line
  const [lineBy, setLineBy] = useState<{ slot: number; msgs: string[] } | null>(null);
  coopApply.current = (cmd, slot, st) => {
    // every game plays the command from where the host's game had him, and as it judged the click
    coopStampRef.current = st ?? {};
    try {
      coopSyncPos(st);
      applyCoopCmd(cmd, slot);
    } finally {
      coopStampRef.current = null;
    }
    const same = JSON.stringify(cmd);
    setSuggestions((ss) => (ss.some((x) => JSON.stringify(x.cmd) === same) ? ss.filter((x) => JSON.stringify(x.cmd) !== same) : ss));
    // a skipped line, a cleared keypad or the opening's steps answer nothing: the chip stays on what is still said
    if (cmd.k === 'skip' || cmd.k === 'wclear' || cmd.k === 'introdone' || cmd.k === 'cutend' || cmd.k === 'intronext') return;
    const msgs = engineRef.current.getMessages();
    setLineBy(msgs.length > 0 ? { slot, msgs: [...msgs] } : null);
  };
  /** Co-op: put the engine's hero where the host's game had him as it gave the command (mid-walk too, where only
   *  the drawing knew). Every game then plans the command (a walk, a look's turn, a click on him) from the same spot. */
  const coopSyncPos = (st?: Stamp) => {
    const e = engineRef.current;
    const at = st?.at;
    if (!at || !walkableNow() || e.isHiding() || walkRef.current?.locked) return;
    const cur = e.getCharacterPosition() ?? e.getCharacterPlacement();
    if (cur && Math.abs(cur.x - at.x) < 0.01 && Math.abs(cur.y - at.y) < 0.01 && (!at.f || cur.facing === at.f)) return;
    e.setCharacterPosition({ x: at.x, y: at.y, ...(at.f ? { facing: at.f } : cur?.facing ? { facing: cur.facing } : {}) });
  };
  /** Host: how its game sees a command as it gives it (coop/session.ts `stamp`): where he is drawn, and for a click on
   *  a thing whether it is "next line". */
  const coopStamp = (cmd: Cmd): Stamp | undefined => {
    const e = engineRef.current;
    const st: Stamp = {};
    const placed = e.getCharacterPlacement();
    const p = poseRef.current;
    const drawn = walkRef.current && !walkRef.current.locked && p?.x !== undefined && p?.y !== undefined ? { x: p.x, y: p.y, facing: p.facing } : placed;
    if (drawn && walkableNow() && !e.isHiding() && !walkRef.current?.locked) {
      st.at = { x: Math.round(drawn.x * 100) / 100, y: Math.round(drawn.y * 100) / 100, ...(drawn.facing ? { f: drawn.facing } : {}) };
    }
    if (cmd.k === 'click') {
      const f = e.getObjectFocus(cmd.obj);
      clickPointRef.current = cmd.x !== undefined && cmd.y !== undefined ? { x: cmd.x, y: cmd.y } : f ? { x: f.x, y: f.y } : null;
      coopSyncPos(st);
      st.next = clickPlanRef.current(cmd.obj, cmd.item ? 'use_item' : cmd.verb, cmd.item).next;
    }
    return Object.keys(st).length ? st : undefined;
  };
  const coopStampRef2 = useRef(coopStamp);
  coopStampRef2.current = coopStamp;
  /** Point the engine's co-op timing at this session: the host's game leads, a guest's follows (or none, alone). */
  const armTiming = (e: AdventureEngine) => {
    const sess = coopRef.current;
    if (!sess) e.setTiming('none');
    else if (sess.role === 'host') e.setTiming('lead', (id, v) => coopRef.current?.beat(id, v));
    else e.setTiming('follow');
  };
  const armTimingRef = useRef(armTiming);
  armTimingRef.current = armTiming;
  const applyCoopCmd = (cmd: Cmd, slot: number) => {
    switch (cmd.k) {
      case 'click': {
        const f = engineRef.current.getObjectFocus(cmd.obj);
        clickPointRef.current = cmd.x !== undefined && cmd.y !== undefined ? { x: cmd.x, y: cmd.y } : f ? { x: f.x, y: f.y } : null;
        keepSelection(() => handleObjectClick(cmd.obj, { verb: cmd.verb === 'use_item' ? 'hand' : cmd.verb, item: cmd.item }), slot);
        return;
      }
      case 'walk': cutTalk('walk'); startWalk({ x: cmd.x, y: cmd.y }, null); bump(); return;
      case 'combine': keepSelection(() => { combineNow(cmd.a, cmd.b); }, slot); return;
      case 'examine': handleItemExamine(cmd.item); return;
      case 'choose': handleDialogueSelect(cmd.i); return;
      case 'wsubmit': handleWidgetSubmit(cmd.entry); return;
      case 'wclose': handleWidgetClose(); return;
      case 'rhythm': handleRhythmFinish(cmd.solved); return;
      case 'action': handleAction(cmd.id); return;
      case 'back': handleNavigateBack(); return;
      case 'skip': handleDismiss(); return;
      case 'closeup': handleCloseupDismiss(); return;
      case 'wkey': if (cmd.i !== undefined) coopKeypadPress(cmd.i, slot); return;
      case 'wclear': coopKeypadClear(); return;
      // the opening, in step on every screen: the host's game decides when a cinematic has ended
      case 'introdone': if (showIntro) handleIntroComplete(); return;
      case 'cutend': if (engineRef.current.getCutscene()) handleCutsceneEnd(); return;
      case 'intronext': setIntroPage((n) => n + 1); return;
    }
  };
  coopRestore.current = (snap, rng, padIn, openIn) => {
    if (!snapshotFits(adventure, snap)) return false;
    // the shared keypad's entry so far comes with the state, so a player who joins mid-entry sees the same keys
    const takePad = (e: AdventureEngine) => {
      const w = e.getActiveWidget();
      const keys = w?.widget_type === 'keypad' ? keypadKeys(w) : [];
      const entry = padIn && w && padIn.wid === w.id ? padIn.entry.filter((x) => x.i < keys.length).slice(0, keypadLength(w)) : [];
      setPad({ wid: w?.id ?? null, entry, flash: null, feedback: null, seq: padRef.current.seq + 1 });
    };
    // before the start, the host's game is the adventure's untouched beginning, as this one is: only the seed is new
    if (coopGateRef.current === 'waiting') { engineRef.current.setRandomState(rng); return true; }
    try {
      // what the host's state put right here (tools/playthrough/coop.cjs counts these: a heal is a drift that happened)
      const mine = engineRef.current.snapshot() as unknown as Record<string, unknown>, theirs = snap as unknown as Record<string, unknown>;
      const healed: string[] = [];
      for (const k of Object.keys(theirs)) {
        if (['clock', 'journal', 'journalSeq', 'journalPinned', 'posHistory', 'patrolStarted', 'patrolShift', 'hintsNudged'].includes(k)) continue;
        const a = mine[k], b = theirs[k];
        if (JSON.stringify(a) === JSON.stringify(b)) continue;
        if (a && b && typeof a === 'object' && typeof b === 'object' && !Array.isArray(a)) {
          for (const kk of new Set([...Object.keys(a), ...Object.keys(b)])) {
            const x = (a as Record<string, unknown>)[kk], y = (b as Record<string, unknown>)[kk];
            if (JSON.stringify(x) !== JSON.stringify(y)) healed.push(`${k}.${kk}: ${JSON.stringify(x)} → ${JSON.stringify(y)}`);
          }
        } else healed.push(`${k}: ${JSON.stringify(a)?.slice(0, 80)} → ${JSON.stringify(b)?.slice(0, 80)}`);
      }
      coopHeals.current.push({ at: Date.now(), healed: healed.slice(0, 12), why: coopRef.current?.asked ?? '' });
      const e = restoredEngine(adventure, snap);
      e.setRandomState(rng);
      if (openIn) e.restoreOpen(openIn);   // the lock, dialogue or close-up open on the host's screen
      cancelAnimationFrame(rafRef.current);
      walkRef.current = null;
      setPose(null);
      stopVoice();
      engineRef.current.dispose();
      engineRef.current = e;
      armTiming(e);
      trackRef.current?.reseed();
      prevViewRef.current = e.currentViewId;
      undoRef.current = null;
      setSelectedItem((sel) => (sel && e.getInventoryIds().includes(sel) ? sel : null));
      takePad(e);
      bump();
      return true;
    } catch {
      return false;
    }
  };
  useEffect(() => {
    if (!coop) return;
    const hostEngine = engineRef.current;
    if (coop.role === 'host') hostEngine.setRandomState((Math.random() * 2 ** 32) >>> 0);
    let statusTimer = 0;
    // the constructor may already call back (the host lists itself), before `session` is assigned
    let session: CoopSession | null = null;
    session = new CoopSession(coop.transport, {
      adventureId: adventure.metadata.id,
      adventureHash: adventureHash(adventure),
      // a key pressed while a wrong code still flashes red would start the next try with a press nobody saw land:
      // the host drops it (four players pressing at once spilled two keys into a fresh entry)
      validate: (cmd) => validateCmd(engineRef.current, cmd, { dark: performance.now() < darkUntilRef.current }) && !(cmd.k === 'wkey' && padRef.current.flash),
      // a command's timed work is named by its number, the same in every game (AdventureEngine.withGateScope)
      apply: (cmd, slot, seq, st) => engineRef.current.withGateScope(`c${seq}`, () => coopApply.current(cmd, slot, st)),
      stamp: (cmd) => coopStampRef2.current(cmd),
      beat: (id, v) => {
        const ok = engineRef.current.hostRan(id, v);
        if (ok) onEngineChangeRef.current();
        return ok;
      },
      clock: (steps, from) => {
        const e = engineRef.current;
        if (from !== undefined) e.followClock(from);
        let changed = false;
        for (const d of steps) { if (e.isGameOver()) break; if (e.advanceClock(d)) changed = true; }
        onEngineChangeRef.current();
        return changed;
      },
      clockNow: () => engineRef.current.getClock(),
      snapshot: () => {
        const e = engineRef.current, w = e.getActiveWidget(), p = padRef.current;
        const pad = w && p.wid === w.id && p.entry.length > 0 ? { wid: w.id, entry: p.entry.map(({ i, slot }) => ({ i, slot })) } : undefined;
        const o = e.openState();
        const open = { ...(o.widget ? { widget: o.widget } : {}), ...(o.dialogue ? { dialogue: o.dialogue, ...(o.choices ? { choices: o.choices } : {}) } : {}), ...(o.closeup ? { closeup: o.closeup } : {}) };
        return { snap: e.snapshot(), rng: e.getRandomState(), ...(pad ? { pad } : {}), ...(Object.keys(open).length ? { open } : {}) };
      },
      restore: (snap, rng, pad, open) => coopRestore.current(snap, rng, pad, open),
      atRest: () => engineRef.current.isAtRest() && !walkRef.current && !openingBusyRef.current,
      // no timed work under way: a state sent now leaves a guest nothing to miss (coop/session.ts payOwed)
      idle: () => !engineRef.current.isBusy({ lines: false }) && !walkRef.current && !openingBusyRef.current,
      hash: () => stateHash(engineRef.current.snapshot()),
    }, {
      players: (ps) => { setCoopPlayers(ps); setCoopSlot(session ? session.slot : coop.role === 'host' ? 0 : -1); },
      cursor: (slot, x, y, verb, item, obj, key, cs) => setCoopCursors((c) => ({ ...c, [slot]: { slot, x, y, verb, item, obj, key, cs, at: Date.now() } })),
      status: (text, ok) => {
        setCoopStatus({ text, ok });
        window.clearTimeout(statusTimer);
        if (ok) statusTimer = window.setTimeout(() => setCoopStatus({ text: '', ok: true }), 5000);
      },
      ended: (reason) => { coopRef.current = null; engineRef.current.setTiming('none'); setCoopOn(false); setCoopCursors({}); setSuggestions([]); setCoopCtl(null); coop.onEnd?.(reason); setCoop(undefined); },
      started: (late) => openGateRef.current(late),
      control: (c) => {
        setCoopCtl(c); setAskedBy(null);
        if (c.mode === 'free') setSuggestions([]);
        // say who drives whenever it changes: a player always knows whether a click plays or suggests
        const me = session ? session.slot : 0;
        const who = session?.playerList.find((p) => p.slot === c.driver)?.name ?? 'The host';
        noteRef.current(c.mode === 'free' ? 'Everyone drives now' : c.driver === me ? "You're driving" : `${who} is driving: your clicks are suggestions`);
      },
      suggestion: (sg) => suggestRef.current(sg),
      asks: (by) => setAskedBy(by),
    }, { role: coop.role, name: coop.name, hostId: coop.hostId, expect: coop.expect, mode: coop.mode ?? 'driver' });
    const live = session;
    coopRef.current = live;
    armTimingRef.current(engineRef.current);
    setCoopSlot(live.slot);
    setCoopOn(true);
    return () => { window.clearTimeout(statusTimer); live.close(); coopRef.current = null; engineRef.current.setTiming('none'); coop.onEnd?.('closed'); };
  }, [coop]); // eslint-disable-line react-hooks/exhaustive-deps
  const coopGuest = coopOn && coop?.role === 'guest';
  /** The host after an undo, restart or restore: every player takes the new state. */
  const coopResync = () => { if (coopRef.current?.role === 'host') window.setTimeout(() => coopRef.current?.resyncAll(), 0); };
  const noteTimer = useRef(0);
  const coopNote = (text: string) => {
    setCoopStatus({ text, ok: true });
    window.clearTimeout(noteTimer.current);
    noteTimer.current = window.setTimeout(() => setCoopStatus((st) => (st.text === text ? { text: '', ok: true } : st)), 4500);
  };
  noteRef.current = coopNote;
  /** Am I driving (or is everyone)? A player who isn't sends suggestions: one every 2 s, the rest of their clicks stay put. */
  const iDrive = !coopCtl || coopCtl.mode === 'free' || coopCtl.driver === coopSlot;
  const driverName = coopCtl ? (coopPlayers.find((p) => p.slot === coopCtl.driver)?.name ?? 'The driver') : '';
  const send = (cmd: Cmd) => {
    const s = coopRef.current;
    if (!s) return;
    if (!iDrive && s.isStarted && !OPENING.has(cmd.k)) {
      if (!SUGGESTABLE.has(cmd.k)) { if (cmd.k !== 'skip') coopNote(`${driverName} is driving`); return; }
      const now = Date.now();
      if (now - lastSuggestAt.current < SUGGEST_MS) { coopNote('One suggestion every 2 seconds'); return; }
      lastSuggestAt.current = now;
    }
    s.request(cmd);
  };
  const VERB_SET: readonly string[] = ['look', 'move', 'hand', 'talk'];
  const onObjectClickUI = coopOn ? (objectId: string) => {
    if (walkRef.current?.locked) return;
    const itemId = selectedItem ?? undefined;
    const raw = tapVerb(objectId);
    const verb = (itemId ? 'use_item' : VERB_SET.includes(raw) ? raw : 'look') as Verb;
    const pt = clickPointRef.current;
    if (!itemId) markVerbUsed(activeVerb);
    else if (engine.itemUseActs(objectId, itemId)) setSelectedItem(null);   // a try that only gets a line keeps it in hand
    send({ k: 'click', obj: objectId, verb, ...(itemId ? { item: itemId } : {}), ...(pt ? { x: Math.round(pt.x), y: Math.round(pt.y) } : {}) });
  } : handleObjectClick;
  const onEmptyClickUI = coopOn ? (point?: { x: number; y: number }) => {
    if (point && emptyWalks(point)) {
      if (activeVerb === 'move' || activeVerb === 'auto') markVerbUsed(activeVerb);
      send({ k: 'walk', x: Math.round(point.x), y: Math.round(point.y) });
      return;
    }
    if (talkingNow()) { send({ k: 'skip' }); return; }
    handleEmptyClick(point);   // nothing here: a line only this player sees
  } : handleEmptyClick;
  const onItemSelectUI = coopOn ? (itemId: string) => {
    if (selectedItem && selectedItem !== itemId) { setSelectedItem(null); send({ k: 'combine', a: selectedItem, b: itemId }); return; }
    handleItemSelect(itemId);
  } : handleItemSelect;
  const onItemExamineUI = coopOn ? (itemId: string) => send({ k: 'examine', item: itemId }) : handleItemExamine;
  const choose = (i: number): Cmd => { const q = dialogueKey(engineRef.current); return { k: 'choose', i, ...(q ? { q } : {}) }; };
  const onDialogueSelectUI = coopOn ? (i: number) => send(choose(i)) : handleDialogueSelect;
  const onWidgetSubmitUI = coopOn ? (entry: string[]) => {
    const r = engine.previewWidgetSubmit(entry);
    send({ k: 'wsubmit', entry });
    return { solved: r.solved, feedback: r.feedback, messages: [] };
  } : handleWidgetSubmit;
  const onWidgetCloseUI = coopOn ? () => send({ k: 'wclose' }) : handleWidgetClose;
  const onRhythmFinishUI = coopOn ? (solved: boolean) => send({ k: 'rhythm', solved }) : handleRhythmFinish;
  const onActionUI = coopOn ? (id: string) => send({ k: 'action', id }) : handleAction;
  actionUIRef.current = onActionUI;
  const onBackUI = coopOn ? () => send({ k: 'back' }) : handleNavigateBack;
  const onDismissUI = coopOn ? () => send({ k: 'skip' }) : handleDismiss;
  coopSkipRef.current = coopOn ? () => send({ k: 'skip' }) : null;
  const onCloseupDismissUI = coopOn ? () => send({ k: 'closeup' }) : handleCloseupDismiss;
  const onPointerWorld = coopOn ? (p: { x: number; y: number }, obj?: string, key?: number) => coopRef.current?.cursor(p.x, p.y, activeVerb, selectedItem ?? undefined, obj, key, cursorSet.id) : undefined;
  // tools/playthrough/coop.cjs drives a co-op game through these, as a player's clicks would go (to the session)
  if (coopOn) Object.assign(window as unknown as Record<string, unknown>, {
    __coop: {
      click: (obj: string, verb: Verb, item?: string) => {
        const f = engineRef.current.getObjectFocus(obj);
        send({ k: 'click', obj, verb, ...(item ? { item } : {}), ...(f ? { x: Math.round(f.x), y: Math.round(f.y) } : {}) });
      },
      combine: (a: string, b: string) => send({ k: 'combine', a, b }),
      examine: (item: string) => send({ k: 'examine', item }),
      back: () => send({ k: 'back' }),
      closeup: () => send({ k: 'closeup' }),
      choose: (i: number) => send(choose(i)),
      skip: () => send({ k: 'skip' }),
      walk: (x: number, y: number) => send({ k: 'walk', x, y }),
      key: (i: number) => send({ k: 'wkey', i }),
      rhythm: (solved: boolean) => send({ k: 'rhythm', solved }),
      pass: (slot: number) => coopRef.current?.passTo(slot),
      ask: () => coopRef.current?.askToDrive(),
      mode: (m: Mode) => coopRef.current?.setMode(m),
      state: () => {
        const e = engineRef.current;
        return { hash: stateHash(e.snapshot()), seq: coopRef.current?.commandNumber ?? -1, joined: !!coopRef.current?.isJoined,
          atRest: e.isAtRest() && !walkRef.current, over: e.getGameOverResult(), view: e.currentViewId, items: e.getInventoryIds(),
          score: e.getScore(), players: coopRef.current?.playerList.length ?? 0, slot: coopRef.current?.slot ?? -1,
          dialogue: e.getDialogue()?.choices.map((c) => c.label) ?? null, widget: e.getActiveWidget()?.id ?? null,
          started: !!coopRef.current?.isStarted, gate: coopGateRef.current, opening: openingBusyRef.current,
          waitingFor: coopRef.current?.waitingFor.map((w) => w.name) ?? [],
          pad: padRef.current.wid && padRef.current.wid === e.getActiveWidget()?.id ? padRef.current.entry : [],
          control: coopRef.current?.control ?? null, suggestions: suggestions.map((x) => ({ by: x.by, k: x.cmd.k, text: x.text })),
          asked: askedBy, status: coopStatus.text, heals: coopHeals.current };
      },
    },
  });
  // the host's list of who hasn't arrived, refreshed while it waits
  const [coopWaitingFor, setCoopWaitingFor] = useState<string[]>([]);
  useEffect(() => {
    if (!gateWaiting || !coopOn) return;
    const tick = () => setCoopWaitingFor(coopRef.current?.waitingFor.map((w) => w.name) ?? []);
    tick();
    const t = window.setInterval(tick, 500);
    return () => window.clearInterval(t);
  }, [gateWaiting, coopOn]);
  const coopOverlay = coopOn ? (
    <RemoteCursors cursors={Object.values(coopCursors)} players={coopPlayers}
      itemName={(id) => displayName(id, adventure.items?.find((i) => i.id === id))}
      itemIcon={(id) => { const f = adventure.items?.find((i) => i.id === id)?.icon_file; return f ? resolveAsset(adventure.metadata.id, f) : null; }}
      thing={(id) => { const o = engine.getVisibleObjects().find((v) => v.id === id); return o ? { name: displayName(o.id, o), smart: engine.smartVerb(o.id) } : null; }}
      suggesting={suggestions.filter((x) => x.cmd.k !== 'wkey' && x.cmd.k !== 'choose').map((x) => x.by)} />
  ) : null;
  const suggestHelp = {
    itemName: (id: string) => displayName(id, adventure.items?.find((i) => i.id === id)),
    thing: (id: string) => { const o = engineRef.current.getVisibleObjects().find((v) => v.id === id); return o ? { name: displayName(o.id, o), smart: engineRef.current.smartVerb(o.id) } : null; },
    choice: (i: number) => engineRef.current.getDialogue()?.choices[i]?.label ?? null,
    key: (i: number) => { const w = engineRef.current.getActiveWidget(); const k = w?.widget_type === 'keypad' ? keypadKeys(w)[i] : undefined; return k ? (k.label ?? k.value) : null; },
    action: (id: string) => engineRef.current.getActions().find((a) => a.id === id)?.label ?? null,
  };
  suggestRef.current = (sg) => {
    const shown: ShownSuggestion = { ...sg, text: suggestionText(sg.cmd, suggestHelp) || 'Do this', at: Date.now() };
    setSuggestions((ss) => [...ss.filter((x) => x.by !== sg.by), shown]);
  };
  // a suggestion fades after 8 s, and a new room clears them all
  useEffect(() => {
    if (suggestions.length === 0) return;
    const t = window.setTimeout(() => setSuggestions((ss) => ss.filter((x) => Date.now() - x.at < 8000)), 500);
    return () => window.clearTimeout(t);
  }, [suggestions]);
  useEffect(() => { setSuggestions([]); }, [engine.currentViewId]);
  // A staged moment (a climax, a finale told on screen) folds the item tray to its tab, and pins it again after if it
  // was pinned (trayFold.ts; the Marguerite's round 18: the open tray covered Sully and the launch)
  // A view with `items_tray: "folded"` holds it folded the same way while the player is there (the Marguerite's stern)
  const trayHeld = engine.isLockedMoment() || engine.getCurrentView()?.items_tray === 'folded';
  useEffect(() => {
    const t = trayFoldTurn(trayFoldRef.current, { locked: trayHeld, pinned: itemsPinned });
    trayFoldRef.current = t.next;
    if (t.act === 'fold') { clearTimeout(itemsCloseTimer.current); setItemsOpen(false); setItemsPinned(false); }
    else if (t.act === 'repin') setItemsPinned(true);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [trayHeld]);
  const suggestionColour = (slot: number) => PLAYER_COLOURS[slot % PLAYER_COLOURS.length];
  const suggestionName = (slot: number) => coopPlayers.find((p) => p.slot === slot)?.name ?? `Player ${slot + 1}`;
  const marked = (k: 'wkey' | 'choose') => suggestions.filter((x) => x.cmd.k === k)
    .map((x) => ({ i: (x.cmd as { i: number }).i, colour: suggestionColour(x.by), name: suggestionName(x.by) }));
  const coopSuggestions = coopOn && suggestions.some((x) => x.cmd.k !== 'wkey' && x.cmd.k !== 'choose') ? (
    <SuggestionMarks suggestions={suggestions.filter((x) => x.cmd.k !== 'wkey' && x.cmd.k !== 'choose')} players={coopPlayers}
      canTake={iDrive && coopCtl?.mode === 'driver'}
      onTake={(sg) => { setSuggestions((ss) => ss.filter((x) => x.id !== sg.id)); coopRef.current?.request(sg.cmd); }}
      onDismiss={(id) => setSuggestions((ss) => ss.filter((x) => x.id !== id))} />
  ) : null;

  // The intro and cutscenes play inside the picture box, so the page keeps one layout from the title card to the game.
  const cinematic = gateWaiting ? null : showIntro && adventure.setting.intro_scenes?.length ? (
    <IntroCinematic
      key="intro"
      embedded
      scenes={adventure.setting.intro_scenes}
      adventureId={adventure.metadata.id}
      title={adventure.setting.intro_title === false ? undefined : adventure.metadata.title}
      onComplete={coopOn ? () => { if (coopRef.current?.role === 'host') send({ k: 'introdone' }); } : () => handleIntroComplete()}
      onSkip={coopOn ? undefined : skipIntro}
      onMusicHandoff={handOffMusic}
      locked={coopOn}
      engine={engine}
      pixelArt={adventure.setting.pixel_art}
      cursor={cursorSet.verbs[activeVerb]}
      onCycleVerb={handleCycleVerb}
    />
  ) : cutscene && adventure.setting.cutscenes?.[cutscene.id]?.length ? (
    <IntroCinematic
      key={cutscene.id}
      embedded
      scenes={adventure.setting.cutscenes[cutscene.id]}
      adventureId={adventure.metadata.id}
      onComplete={coopOn ? () => { if (coopRef.current?.role === 'host') send({ k: 'cutend' }); } : handleCutsceneEnd}
      skipLabel={cutscene.wake ? 'skip intro ›' : 'skip ›'}
      locked={coopOn}
      engine={engine}
      pixelArt={adventure.setting.pixel_art}
      cursor={cursorSet.verbs[activeVerb]}
      onCycleVerb={handleCycleVerb}
    />
  ) : null;

  const introStartView = adventure.views.find((v) => v.id === adventure.setting.initial_view);
  const introFigurePl = adventure.setting.intro_figure !== false && adventure.character ? introStartView?.character : undefined;
  const introBackdrop = adventure.setting.intro_backdrop === false ? null
    : adventure.setting.intro_backdrop ?? adventure.views.find((v) => v.id === adventure.setting.initial_view)?.background_file ?? null;
  if (showIntro && !gateWaiting && !adventure.setting.intro_scenes?.length && adventure.setting.intro_text?.length) {
    return (
      <IntroSequence
        pages={adventure.setting.intro_text}
        title={adventure.metadata.title}
        onComplete={() => handleIntroComplete()}
        onAdvance={coopOn ? () => send({ k: 'intronext' }) : undefined}
        advanceSignal={coopOn ? introPage : undefined}
        backdrop={introBackdrop ? resolveAsset(adventure.metadata.id, introBackdrop) : undefined}
        voices={adventure.setting.intro_voices}
        onVoice={playSound}
        onStopVoice={stopVoice}
        figure={introBackdrop && introFigurePl && adventure.character ? (
          <CharacterSprite config={adventure.character} placement={introFigurePl} adventureId={adventure.metadata.id}
            scaleX={1} scaleY={0.75} depthScale={depthScaleAt(introStartView?.walk_area, introFigurePl.y, introFigurePl.x)} />
        ) : undefined}
      />
    );
  }

  // A reached code: only once the game is at rest (revealReady), never over a dialogue or the end card, and at the
  // picture's other edge from the subtitle band (linesTop: the lines are at the top, so the banner goes to the bottom)
  // (codeBanner.ts: never over a conversation, the keypad or any widget, a close-up or the end card)
  const revealBanner = (place: { at: 'top' | 'bottom'; x0?: number }) => bannerUp && revealing ? (
    <PasswordReveal key={revealing.id} title={revealing.title} code={revealing.code} at={place.at} x0={place.x0}
      young={adventure.metadata.audience === 'young'} onDone={closeBanner} />
  ) : null;

  const overlays = (
    <>
      {gateWaiting && coopOn && (
        <CoopWaiting title={adventure.metadata.title} isHost={coop?.role === 'host'} here={coopPlayers.map((p) => p.name)}
          waitingFor={coopWaitingFor} hostName={coopPlayers.find((p) => p.slot === 0)?.name}
          onStartNow={() => coopRef.current?.startNow()} />
      )}
      {cursorsOpen && <CursorPanel onClose={closeCursors} />}
      {/* Passwords (setting.passwords): the one just reached, and the password screen from the ☰ menu */}
      {codeToast && !revealing && (
        <div data-code-started role="status" style={styles.codeToast}>{codeToast}</div>
      )}
      {/* the reached code (revealBanner, below): framed play draws it here; full screen draws it beside the subtitles */}
      {!fullscreen && revealBanner({ at: 'top' })}
      {saveScreen && (
        <SaveScreen mode={saveScreen} adventure={adventure.metadata.title} saves={listSaves(adventure.metadata.id)}
          fits={(e) => saveFits(adventure, e)} onClose={() => setSaveScreen(null)}
          onSave={(slot) => { const ok = saveTo(slot); if (ok) { setSaveScreen(null); setCodeToast(ok === 'later' ? `Saving to slot ${slot} once this moment is over` : `Game saved · slot ${slot}`); } return !!ok; }}
          onRestore={(e) => { setSaveScreen(null); restoreSave(e); coopResync(); }} />
      )}
      {testStartsOpen && testStarts && (
        <TestStartsPanel adventure={adventure.metadata.title} starts={testStarts} onClose={() => setTestStartsOpen(false)}
          onPick={(t) => { setTestStartsOpen(false); startTest(t); }} />
      )}
      {codeScreenOpenRaw && (
        <PasswordScreen adventure={adventure.metadata.title} reached={reachedCodes()} onClose={() => setCodeScreenOpen(false)} length={codeLength(passwordList(adventure))}
          onTry={(code) => {
            const p = findPassword(adventure, code);
            trackRef.current?.code(!!p);
            if (!p) return wrongCodeLine(code, adventure.metadata.title);
            setCodeScreenOpen(false);
            restartFrom(p);
            trackRef.current?.start('code');
            return null;
          }} />
      )}
      {/* The journal: lines shown this game, key lines pinned first */}
      {journalOpen && journalOn && (() => { const j = engine.getJournal(); return <Journal pinned={j.pinned} recent={j.recent} onClose={closeJournal} />; })()}

      {/* Closeup overlay */}
      {closeupImage && (
        <CloseupOverlay
          imageSrc={resolveAsset(adventure.metadata.id, closeupImage)}
          layerSrcs={engine.getCloseupLayers().map((l) => resolveAsset(adventure.metadata.id, l))}
          onClose={onCloseupDismissUI}
          lineShowing={engine.getMessages().length > 0}
          pixelArt={adventure.setting.pixel_art}
        />
      )}

      {/* Dialogue choice overlay */}
      {dialogue && !menuHeld && (
        <DialogueOverlay
          prompt={dialogue.prompt}
          choices={dialogue.choices}
          onSelect={onDialogueSelectUI}
          scale={fullscreen ? stageScale : 1}
          avoid={fullscreen ? heroOnScreen() : null}
          portrait={dialogue.portrait}
          adventureId={adventure.metadata.id}
          pixelArt={!!adventure.setting.pixel_art}
          suggested={coopOn ? marked('choose') : undefined}
          leave={dialogue.leave}
          escape={dialogue.escape}
          asked={dialogue.asked}
        />
      )}

      {/* Puzzle widget overlay (keypad) */}
      {activeWidget && activeWidget.widget_type === 'keypad' && (
        <KeypadWidget
          key={activeWidget.id}
          widget={activeWidget}
          adventureId={adventure.metadata.id}
          onKeyPress={handleWidgetKey}
          onSubmit={onWidgetSubmitUI}
          onClose={onWidgetCloseUI}
          playSound={(k) => playSound(adventure.setting.sounds?.[k] ?? k)}
          prompt={engine.widgetPrompt(activeWidget)}
          referenceImage={activeWidget.config.reference && engine.conditionsHold(activeWidget.config.reference.when ?? []) ? activeWidget.config.reference.image : undefined}
          referenceMarks={(activeWidget.config.reference?.marks ?? []).filter((m) => engine.conditionsHold(m.when ?? []))
            .map((m) => ({ at: m.at, radius: m.radius ?? 0.08 }))}
          crispReference={!!adventure.setting.pixel_art}
          shared={coopOn ? {
            ...(pad.wid === activeWidget.id ? pad : { entry: [], flash: null, feedback: null, seq: pad.seq }),
            onPress: (i) => send({ k: 'wkey', i }),
            onClear: () => send({ k: 'wclear' }),
            colour: (slot) => PLAYER_COLOURS[slot % PLAYER_COLOURS.length],
            // the other players' pointers on a key, ringed in their colour with their name
            pointers: Object.values(coopCursors).filter((c) => c.key !== undefined && Date.now() - c.at < 4000)
              .map((c) => ({ i: c.key!, colour: PLAYER_COLOURS[c.slot % PLAYER_COLOURS.length], name: coopPlayers.find((p) => p.slot === c.slot)?.name ?? `Player ${c.slot + 1}` })),
            suggested: marked('wkey'),
          } : undefined}
        />
      )}

      {activeWidget && activeWidget.widget_type === 'rhythm' && engine.getRhythmSetup() && (
        <RhythmWidget
          key={`${activeWidget.id}:${engine.getRhythmSetup()!.beatMs}`}
          setup={engine.getRhythmSetup()!}
          referenceSrc={engine.getRhythmSetup()!.reference ? resolveAsset(adventure.metadata.id, engine.getRhythmSetup()!.reference!) : undefined}
          scale={fullscreen ? stageScale : 1}
          playSound={(k) => playSound(adventure.setting.sounds?.[k] ?? k)}
          onFinish={onRhythmFinishUI}
        />
      )}

      {/* Game over: the end screen (components/EndScreen.tsx) */}
      {/* ☰ Play together on its way, or why it couldn't open (a game still played alone) */}
      {!coopOn && !coop && coopStatus.text && (
        <div data-coop-status role="status" style={{ position: 'fixed', left: 12, bottom: 12, zIndex: 2700, background: 'rgba(20,14,8,0.82)',
          border: '1px solid rgba(200,160,90,0.55)', borderRadius: 8, padding: '5px 10px', font: '600 12px/1.2 system-ui, sans-serif',
          color: coopStatus.ok ? '#bfe3a6' : '#ffb0a0' }}>{coopStatus.text}</div>
      )}
      {(coopOn || (coop && coopStatus.text)) && (
        <CoopChip players={coopOn ? coopPlayers : []} mySlot={coopSlot} status={coopStatus.text} statusOk={coopStatus.ok}
          role={coop?.role ?? 'host'} onInvite={coopOn ? coop?.onInvite : undefined}
          control={coopOn && coopCtl ? coopCtl : undefined}
          onPass={(slot) => coopRef.current?.passTo(slot)}
          onAsk={() => { coopRef.current?.askToDrive(); coopNote(`Asked ${driverName} for the wheel`); }}
          onMode={coop?.role === 'host' ? (m: Mode) => coopRef.current?.setMode(m) : undefined}
          asking={askedBy !== null && iDrive && coopCtl?.mode === 'driver' ? { slot: askedBy, name: suggestionName(askedBy) } : undefined}
          onGive={(slot) => { setAskedBy(null); coopRef.current?.passTo(slot); }}
          onDecline={() => setAskedBy(null)}
          onLeave={() => { coopRef.current?.close(); coopRef.current = null; engineRef.current.setTiming('none'); setCoopOn(false); setCoopCursors({}); setSuggestions([]); setCoopCtl(null); setCoopStatus({ text: '', ok: true }); coop?.onEnd?.('left'); setCoop(undefined); }} />
      )}
      {gameOverResult && endCardUp && (
        <EndScreen
          result={gameOverResult}
          adventureId={adventure.metadata.id}
          scoreLine={(adventure.setting.max_score || engine.getScore() > 0) ? scoreText() : null}
          bonusLine={bonusText(gameOverResult.won)}
          secrets={gameOverResult.won ? secretsTally(adventure.setting, engine.getSecretsFound()) : null}
          fullscreen={fullscreen}
          stageScale={stageScale}
          checkpointLabel={engine.getCheckpoint()?.label ?? null}
          onCheckpoint={coopGuest ? undefined : () => { handleCheckpoint(); coopResync(); }}
          onUndo={!coopGuest && adventure.setting.allow_undo !== false && undoRef.current && !engine.getCheckpoint()?.noUndo ? () => { handleUndo(); coopResync(); } : null}
          onRestore={!coopGuest && savesOn(adventure) && listSaves(adventure.metadata.id).length > 0 ? () => setSaveScreen('restore') : null}
          onRestart={coopGuest ? null : () => { handleRestart(); trackRef.current?.start('fresh'); coopResync(); }}
          onExit={leaveGame}
          onFeedback={telemetry().enabled ? (f) => trackRef.current?.feedback(gameOverResult.won ? 'win' : 'death', f.rating, f.text) : undefined}
          exitLabel={exitLabel}
        />
      )}

    </>
  );

  // ── Layout parts, shared by the framed (?dev) layout and full-screen play ──
  const statusLine = engine.getStatusLine();
  // Full screen: small HUD text (item names, the clock) scales with the picture, 13px at 1080p, never under 12px
  const hudPx = Math.max(12, Math.round(6.5 * stageScale));
  const actionK = stageScale * 960 < 900 ? 0.78 : 1;   // the prominent action button's size on a narrow stage
  const titleLeft = (
        <div style={styles.titleLeft}>
          {!fullscreen && <div style={styles.title}>{adventure.metadata.title}</div>}
          {(!fullscreen || noiseLevel > 0) && <NoiseIndicator level={noiseLevel} />}
          {(adventure.setting.max_score || engine.getScore() > 0) && !fullscreen && (
            <span style={styles.score} data-score>Score: {engine.getScore()}{adventure.setting.max_score ? ` of ${adventure.setting.max_score}` : ''}</span>
          )}
          {/* no chip over an end card (Tilly's "Secrets: 2 of 2" sat on her win card, panel Dec 27 2026) */}
          {statusLine && !prologueActive && !cinematicUp && !wakeBlack && !endCardUp && (
            <span data-status-line data-under={chipUnderLine ? 'yes' : undefined} style={{ ...styles.score, ...(fullscreen ? { ...styles.fsStatus, fontSize: `${statusPx(stageScale)}px` } : { color: '#c0a878' }), ...(chipUnderLine ? { opacity: 0, transition: 'none' } : null) }}>{statusLine}</span>
          )}
          {adventure.setting.clock?.show && !prologueActive && !endCardUp && (
            <span style={{ ...styles.score, ...(fullscreen ? { ...styles.fsStatus, fontSize: `${hudPx}px`, padding: '2px 8px' } : {}) }} data-clock title="Time played">Time {formatClock(engine.getClock())}</span>
          )}
          {!fullscreen && <MeterGauge meters={engine.getMeters()} unit={hudPx} fullscreen={false} />}
        </div>
  );
  // The ☰ menu's buttons (full screen): the HUD's readable face at 14 px, well over 4.5:1 on the panel; the framed
  // (dev) layout keeps its small bar buttons.
  // a short window (a phone on its side, 844x390) gets the compact menu: tighter buttons, so more of it shows at once
  const shortMenu = fullscreen && fsWin.h < 560;
  const menuButton: React.CSSProperties = fullscreen ? (shortMenu ? { ...styles.fsMenuButton, ...styles.fsMenuButtonShort } : styles.fsMenuButton) : styles.chromeButton;
  const menuBorder = fullscreen ? 'rgba(170,145,90,0.6)' : '#2a2018';
  const titleRight = (
        // framed: wrap onto more rows inside the 960 px bar; one row of dev skips used to overflow it,
        // and clicking a button past the edge scrolled the whole page (picture and all) sideways
        <div style={fullscreen ? { display: 'flex', flexDirection: 'column', gap: '8px', alignItems: 'stretch' } : { display: 'flex', flexWrap: 'wrap', justifyContent: 'flex-end', gap: '6px 8px', alignItems: 'center', flex: '1 1 0', minWidth: 0, marginLeft: '12px' }}>
          {!fullscreen && !engine.isGameOver() && !cinematicUp && engine.getActions().map((a) => (
            <button key={a.id} data-action={a.id} title={a.title ?? a.label}
              style={{ ...menuButton, color: '#9ad0e0', borderColor: '#2a4a5a', whiteSpace: 'nowrap' }}
              onClick={() => onActionUI(a.id)}>
              {a.label}
            </button>
          ))}
          {/* saved games (setting.saves, default on): Sierra's Save / Restore */}
          {savesOn(adventure) && !coopGuest && !cinematicUp && !prologueActive && !engine.isGameOver() && (
            <button data-save-open style={fullscreen ? { ...menuButton, width: '100%' } : { ...menuButton, whiteSpace: 'nowrap' }}
              onClick={() => { setHudMenuOpen(false); setSaveScreen('save'); }}>
              Save game
            </button>
          )}
          {savesOn(adventure) && !coopGuest && !cinematicUp && !prologueActive && listSaves(adventure.metadata.id).length > 0 && (
            <button data-restore-open style={fullscreen ? { ...menuButton, width: '100%' } : { ...menuButton, whiteSpace: 'nowrap' }}
              onClick={() => { setHudMenuOpen(false); setSaveScreen('restore'); }}>
              Restore game
            </button>
          )}
          {/* co-op (docs/STEAM.md → Part 3): host this game for friends (the desktop app with Steam) */}
          {/* a game played alone turns into a lobby game this player hosts, the game kept as it is (coop/hostMidGame.ts) */}
          {startCoop && !coop && !cinematicUp && !prologueActive && !openingBusyRef.current && !engine.isGameOver() && (
            <button data-coop-start style={fullscreen ? { ...menuButton, width: '100%' } : { ...menuButton, whiteSpace: 'nowrap' }}
              onClick={() => {
                setHudMenuOpen(false);
                setCoopStatus({ text: 'Opening a game for friends…', ok: true });
                const failed = (text = "Couldn't open the game to friends (is Steam running?).") => {
                  setCoopStatus({ text, ok: false });
                  window.setTimeout(() => setCoopStatus((st) => (st.text === text ? { text: '', ok: true } : st)), 6000);
                };
                // at rest, as a co-op host checks its state, and best with no timed work left at all (a moment's
                // wait); a plain timer still due (a kettle in a minute) may stay: the engine announces it when it runs,
                // and a friend who joined before then takes the host's state once
                const settled = () => engineRef.current.isAtRest() && !walkRef.current && !openingBusyRef.current && !engineRef.current.isGameOver();
                const idle = () => settled() && !engineRef.current.isBusy({ lines: false });
                void whenSettled(idle, { timeoutMs: 2000 }).then((clean) => clean || whenSettled(settled)).then((ok) => {
                  if (!ok) { failed('Busy right now. Try Play together again in a moment.'); return; }
                  return startCoop().then((c) => {
                    if (!c) { failed(); return; }
                    setCoop(c);
                    noteRef.current(c.onInvite ? 'Friends you invite join this game as it is.' : 'Friends who join the lobby join this game as it is.');
                  });
                }).catch(() => failed());
              }}>
              Play together
            </button>
          )}
          {/* Cursors (CursorPanel.tsx): the player's cursor set, cosmetic only, in any game (co-op too) */}
          {!cinematicUp && (
            <button data-cursors-open style={fullscreen ? { ...menuButton, width: '100%' } : { ...menuButton, whiteSpace: 'nowrap' }}
              onClick={() => { setHudMenuOpen(false); setCursorsOpen(true); }}>
              Cursors
            </button>
          )}
          {/* passwords (setting.passwords): the password screen, players' too */}
          {hasPasswords && !coopOn && !cinematicUp && !prologueActive && (
            <button data-code-open style={fullscreen ? { ...menuButton, width: '100%' } : { ...menuButton, whiteSpace: 'nowrap' }}
              onClick={() => { setHudMenuOpen(false); setCodeScreenOpen(true); }}>
              Enter a code
            </button>
          )}
          {/* testing shortcuts under ?dev; one marked `menu: true` shows without it too (a temporary testing aid; packages leave dev_skip out) */}
          {adventure.setting.dev_skip && !coopOn && !engine.isGameOver() && !cinematicUp && !prologueActive && ([] as DevSkip[]).concat(adventure.setting.dev_skip).map((skip, i) => (dev.isDev || skip.menu) && (
            <button
              key={i}
              data-dev-skip={i}
              title="Testing aid: runs setting.dev_skip"
              style={fullscreen && !dev.isDev ? { ...menuButton, width: '100%', color: '#e09030', borderColor: '#5a3a18' } : { ...menuButton, color: '#e09030', borderColor: '#5a3a18', whiteSpace: 'nowrap' }}
              onClick={() => {
                setHudMenuOpen(false);
                stopWalk();
                undoRef.current = engine.snapshot();
                engine.runEffects(skip.effects);
                engine.seedSeenViews(skip.seen_views);
                setTutIndex(null);
                playPendingSounds();
                bump();
              }}
            >
              {skip.label}
            </button>
          ))}
          {/* testing aid (testStarts.ts): every room, and the endings, in one click; not in co-op or a cinematic */}
          {testStarts && !coopOn && !cinematicUp && !prologueActive && (
            <button data-test-starts-open title="Testing aid: start in any room (test-starts.json)"
              style={fullscreen ? { ...menuButton, width: '100%', color: '#e09030', borderColor: '#5a3a18' } : { ...menuButton, color: '#e09030', borderColor: '#5a3a18', whiteSpace: 'nowrap' }}
              onClick={() => { setHudMenuOpen(false); setTestStartsOpen(true); }}>
              Test: go to a room…
            </button>
          )}
          {dev.isDev && (
            <button
              style={{
                ...menuButton,
                color: devPanelOpen ? '#44cc66' : menuButton.color,
                borderColor: devPanelOpen ? '#2a6a30' : menuBorder,
              }}
              onClick={() => setDevPanelOpen((d) => !d)}
              onMouseEnter={(e) => { (e.target as HTMLElement).style.borderColor = '#2a6a30'; }}
              onMouseLeave={(e) => { if (!devPanelOpen) (e.target as HTMLElement).style.borderColor = menuBorder; }}
            >
              {devPanelOpen ? 'DEV ON' : 'DEV'}
            </button>
          )}
          {/* the hotspot debug overlay is a builder's tool: only with ?dev or ?debug in the address */}
          {(dev.isDev || dev.debug) && <button
            style={{
              ...menuButton,
              color: debugMode ? '#e0c040' : menuButton.color,
              borderColor: debugMode ? '#6a5a30' : menuBorder,
            }}
            onClick={() => setDebugMode((d) => !d)}
            onMouseEnter={(e) => {
              (e.target as HTMLElement).style.borderColor = '#6a5a30';
            }}
            onMouseLeave={(e) => {
              if (!debugMode) (e.target as HTMLElement).style.borderColor = menuBorder;
            }}
          >
            {debugMode ? 'Debug ON' : 'Debug'}
          </button>}
          {(adventure.setting.ambient_audio || adventure.views.some(v => v.ambient_audio)) && (
            <button
              style={menuButton}
              onClick={() => setMuted((m) => !m)}
              onMouseEnter={(e) => {
                (e.target as HTMLElement).style.borderColor = '#6a5a30';
              }}
              onMouseLeave={(e) => {
                (e.target as HTMLElement).style.borderColor = menuBorder;
              }}
            >
              {muted ? 'Unmute' : 'Mute'}
            </button>
          )}
          <button
            style={menuButton}
            onClick={leaveGame}
            onMouseEnter={(e) => {
              (e.target as HTMLElement).style.borderColor = '#6a5a30';
            }}
            onMouseLeave={(e) => {
              (e.target as HTMLElement).style.borderColor = menuBorder;
            }}
          >
            {exitLabel ?? 'Menu'}
          </button>
        </div>
  );
  // setting.item_tip: its words (a string, or {text, voice}), else the default for the verbs in use
  const itemTipText = itemTipLine.text;
  // the full-screen tip's box fits its own balanced lines (fitLines.ts; Follow the Water's first-room round 3: the
  // phone's shorter touch words sat in a box sized for two full lines), measured again whenever it lays out anew
  const tipTextRef = useRef<HTMLParagraphElement>(null);
  useLayoutEffect(() => { fitToLines(tipTextRef.current); });
  const itemTipUp = itemTip === 'shown' && !itemTipHeld && !inputLocked && !cinematicUp && !wakeBlack && !stagedMoment(engine, !!walkRef.current?.locked) && !activeWidget;
  const viewport = (
    <>
      {/* Game viewport with HUD overlays */}
      <div style={styles.gameArea}>
        <div data-screen-cue={screenCue && !engine.isGameOver() ? 'on' : 'off'} style={screenCue && !screenCue.fade && !engine.isGameOver() ? {
          ['--kq-shake' as string]: `${screenCue.shake}px`, animation: 'kq-cue-jiggle 0.18s linear infinite' } : undefined}>
        <div data-enter-camera={enterCam ? (enterCam.going ? 'moving' : 'start') : 'off'} data-camera-zoom={fxCam && fxCam.z > 1 ? 'in' : 'off'} onPointerDownCapture={finishEnterCam}
          style={enterCam ? {
            transformOrigin: '0 0',
            transform: enterCam.going ? 'none' : `translate(${enterCam.tx}px, ${enterCam.ty}px) scale(${enterCam.z})`,
            transition: enterCam.going ? `transform ${enterCam.seconds}s cubic-bezier(0.45, 0, 0.2, 1)` : 'none',
          } : fxCam ? {
            transformOrigin: '0 0',
            transform: `translate(${fxCam.tx}px, ${fxCam.ty}px) scale(${fxCam.z})`,
            transition: `transform ${fxCam.seconds}s cubic-bezier(0.45, 0, 0.2, 1)`,
          } : undefined}>
        {(() => {
          // view.camera_drift: the whole picture breathes (a slow zoom in and out with a little pan), once any
          // enter_camera move has settled; it starts and ends at rest, so nothing jumps.
          const drift = !enterCam && !cinematicUp ? engine.getCurrentView().camera_drift : undefined;
          const z = drift ? Math.max(1, drift.zoom ?? 1.04) : 1;
          const lim = (z - 1) * 480 / z;   // the most a pan can move before an edge shows
          const [px, py] = (drift?.pan ?? [0, 0]).map((v, i) => Math.max(-lim * (i ? 0.56 : 1), Math.min(lim * (i ? 0.56 : 1), v)));
          return drift ? <style>{`@keyframes kq-drift { 0%,100% { transform: scale(1) translate(0,0) } 50% { transform: scale(${z}) translate(${px}px, ${py}px) } }`}</style> : null;
        })()}
        <div data-camera-drift={!enterCam && !cinematicUp && engine.getCurrentView().camera_drift ? 'on' : 'off'}
          style={!enterCam && !cinematicUp && engine.getCurrentView().camera_drift ? {
            transformOrigin: '50% 50%', animation: `kq-drift ${engine.getCurrentView().camera_drift!.seconds ?? 18}s ease-in-out infinite`,
          } : undefined}>
        <GameView
          engine={engine}
          activeVerb={activeVerb}
          selectedItem={selectedItem}
          debugMode={debugMode}
          walkthroughHighlights={walkthroughHighlights}
          onObjectClick={onObjectClickUI}
          onEmptyClick={onEmptyClickUI}
          onObjectDoubleClick={coopOn ? undefined : handleObjectDoubleClick}
          onCycleVerb={handleCycleVerb}
          onFrameSound={(s) => playSound(adventure.setting.sounds?.[s] ?? s)}
          onClickPoint={(p) => { clickPointRef.current = p; }}
          onPointerWorld={onPointerWorld}
          overlay={coopOverlay || coopSuggestions ? <>{coopOverlay}{coopSuggestions}</> : null}
          characterPose={pose}
          heroStandIn={standIn}
          fadeRooms={!seamlessCut}
          // (while the prologue's Skip intro button shows, the label sits under it and the item tray moves down to 22%)
          labelTop={fullscreen ? (prologueActive && !cinematic ? 84 : Math.ceil(44 / stageScale) + 2) : 6}
          labelRight={fullscreen ? 16 : 8}
          uiScale={fullscreen ? stageScale : 1}
          // the label is drawn in the picture, so a camera push would blow it up over the HUD: hidden while pushed in,
          // and while the push eases back out (it once showed, blown up over ☰, as Blackmarsh's lights out zoomed back)
          // and while the screen dips to black (a visual_cue fade_to_black: nothing to name in the black; the
          // Marguerite's first-room round 4 saw "→ The Reef" over the climb's dip)
          hideVerbLabel={inputLocked || inDeathHold(engine) || !!activeWidget || !!enterCam || !!(fxCam && (fxCam.z > 1 || fxCam.out))
            || !!(screenCue?.fade && cueShows(screenCue, engine.isGameOver())) || cineWalk}
          heroBox={adventure.setting.exit_hints ? heroBox() : null}
          onExitHintOverName={setExitPillOverName}
          // the selected item is named once, by "Using X" (full screen) or the item strip (framed), never also on the verb chip
          hideItemLabel
          showRoomName={false}
          reveal={revealOn && (revealHeld || !!revealFlash) && !cinematicUp && !engine.isGameOver()}
          scriptedWalk={!!walkRef.current?.locked}
        />
        </div>
        </div>
        </div>
        {/* the back bar sits outside the camera moves above, fixed like the HUD (GameView's BackBar) */}
        {engine.getBackLabel() && <BackBar label={engine.getBackLabel()!} onBack={onBackUI} />}
        {screenCue?.fade && cueShows(screenCue, engine.isGameOver()) && (
          // visual_cue "fade_to_black": down to black, hold, back up (the room may change underneath while it's black);
          // it plays out over a game that has just ended, so a card staged in the black comes in the black (fadeCue.ts).
          // Its opacity is set each frame on the main thread (FadeToBlack), never a compositor animation that could lift
          // the black over the last room while the new one is still being drawn.
          <FadeToBlack key={screenCue.seq} fade={screenCue.fade} startedAt={fadeStartRef.current?.at ?? performance.now()} />
        )}
        {(() => {
          // a game that ended in a fade's black keeps it under the card (round 25: the room came back up behind it)
          if (!engine.isGameOver()) { overSeenRef.current = null; return null; }
          if (overSeenRef.current === null) overSeenRef.current = performance.now();
          const f = fadeStartRef.current;
          const held = f ? holdsBlack(f.fade, f.at, overSeenRef.current) : null;
          if (!held) return null;
          return (
            <div data-fade-held aria-hidden style={{ position: 'absolute', inset: 0, zIndex: 30, background: '#000', pointerEvents: 'none',
              opacity: held.fadeIn > 0 ? 0 : 1, animation: held.fadeIn > 0 ? `kq-fade-held ${held.fadeIn}s linear forwards` : undefined }}>
              <style>{'@keyframes kq-fade-held { from { opacity: 0 } to { opacity: 1 } }'}</style>
            </div>
          );
        })()}
        {screenCue && !screenCue.fade && !engine.isGameOver() && (
          <div key={screenCue.seq} aria-hidden style={{ position: 'absolute', inset: 0, pointerEvents: 'none', zIndex: 30,
            boxShadow: `inset 0 0 120px 30px rgba(${screenCue.color.join(',')},0.55)`,
            background: `rgba(${screenCue.color.join(',')},0.06)`, animation: 'kq-cue-pulse 1.1s ease-in-out infinite' }}>
            <style>{`@keyframes kq-cue-pulse { 0%,100% { opacity: .15 } 50% { opacity: .75 } }
              @keyframes kq-cue-jiggle { 0%,100% { transform: translate(0,0) } 25% { transform: translate(var(--kq-shake), calc(var(--kq-shake) * -.5)) }
                50% { transform: translate(calc(var(--kq-shake) * -.6), calc(var(--kq-shake) * .5)) } 75% { transform: translate(calc(var(--kq-shake) * .4), var(--kq-shake)) } }`}</style>
          </div>
        )}

        {nudgeMode && (
          <VerbNudge cycles={verbCycles} onCycle={handleCycleVerb} {...(() => {
            const spot = nudgeSpot(clickableBoxes(engine.getVisibleObjects()), NUDGE_BOX.w, NUDGE_BOX.h, NUDGE_BOX.top);
            return { left: spot.x, passThrough: !spot.clear };
          })()} visible={nudgeReady && !inputLocked && !verbsLearnt(usedVerbs.length, verbCycles) && !tipsOff && !cinematicUp && !(wakeArmed && standupSet && !standingUp)
            && !inDeathHold(engine) && (!(dev.isDev || dev.skipIntro) || dev.forceTutorial)
            // a line in the top band would put the badge on its frame: it steps aside until the line has gone
            && !(fullscreen && messages.length > 0 && !!lineSideRef.current?.top)} />
        )}
        {verbFlash && !simpleVerbs && cursorSet.icons[activeVerb] && createPortal(
          <img key={verbFlash.n} data-verb-flash={activeVerb} src={cursorSet.icons[activeVerb]} alt="" aria-hidden width={56} height={56}
            style={{ position: 'fixed', left: verbFlash.x + 26, top: verbFlash.y - 34, zIndex: 300, pointerEvents: 'none', imageRendering: 'pixelated',
              filter: 'drop-shadow(0 0 6px rgba(240,200,90,0.7)) drop-shadow(0 2px 3px #000)', animation: 'ae-verb-flash 1s ease-out forwards' }} />, document.body,
        )}
        {verbFlash && <style>{'@keyframes ae-verb-flash { 0% { opacity: 0; transform: scale(0.6); } 15% { opacity: 1; transform: scale(1.08); } 30% { transform: scale(1); } 70% { opacity: 1; } 100% { opacity: 0; } }'}</style>}
        {tipVisible && tutIndex !== null && !wakeBlack && !inDeathHold(engine) && (
          <TutorialCoach steps={tutorialSteps} index={tutIndex} onNext={advanceTutorial} onSkip={finishTutorial} number={tipRoute.indexOf(tutIndex) + 1} total={tipRoute.length} />
        )}

        {/* framed layout only: full screen draws the tip outside the zoomed picture, as a subtitle (itemTipFs below) */}
        {!fullscreen && itemTipUp && (
          <div data-item-tip aria-hidden style={styles.itemTip}>{itemTipText}</div>
        )}
        <style>{'@keyframes ae-lock-ping { 0% { opacity: 0; margin-top: 6px; } 15% { opacity: 1; margin-top: 0; } 75% { opacity: 1; } 100% { opacity: 0; } }'}</style>

        {/* Bottom HUD overlay: the hint button, a gold ring that glows after a minute without progress (hidden under
            the end card: the room name and ? don't belong over a win or death screen) */}
        <div style={{ ...styles.bottomHud, ...(endCardUp ? { display: 'none' } : {}) }} data-bottom-hud>
          <style>{'@keyframes ae-hint-pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(240,192,64,0.0); } 50% { box-shadow: 0 0 12px 4px rgba(240,192,64,0.65); } }'}</style>
          <div style={styles.tabRow}>
            {/* view.name_corner "left": the room's name in the bottom-left corner, for a room whose bottom right holds a
                thing to click (the Marguerite's launch sack) */}
            <div style={styles.hintCorner}>
            {nameLeft && engine.getCurrentView().name && !cinematicUp && !cornerCovers(nameFeet, undefined, undefined, 'left') && !exitPillOverName && (
              <span data-room-name style={{ ...styles.roomName, marginLeft: '8px', ...roomNameFit, ...(nameUnderLine ? { opacity: 0, transition: 'none' } : null) }}>{engine.getCurrentView().name}</span>
            )}
            </div>
            <div data-hud-blackout style={styles.hintCorner}>
            {/* The room's name sits beside the hint button on a dark backing: readable on pale walls, never under the button,
                and outside the camera moves (camera_drift, enter_camera) that scale the picture */}
            {/* hidden while a pose kneels or the hero stands in this corner (cornerCovers), so the name never sits over a figure */}
            {/* and faded while the subtitle band or a portrait runs into it (a two-line line at the bottom, 1920x1080), back after */}
            {!nameLeft && engine.getCurrentView().name && !cinematicUp && !cornerCovers(nameFeet) && !exitPillOverName && (
              <span data-room-name style={{ ...styles.roomName, ...roomNameFit, ...(nameUnderLine ? { opacity: 0, transition: 'none' } : null) }}>{engine.getCurrentView().name}</span>
            )}
            <button
              data-hint-button data-hint-pulse={hintPulse && !cinematicUp ? '' : undefined}
              aria-label="Hint"
              title="Hint"
              style={{ ...styles.hintTab, ...(hintPulse && !cinematicUp ? { animation: 'ae-hint-pulse 1.8s ease-in-out infinite', color: '#f0c040' } : {}),
                // faded with the room's name while a pose kneels in this corner (Tilly's petting, Dec 28 2026: her shoes
                // beside the ?), back as the pose ends; a click during a pose is held anyway
                ...(!nameLeft && cornerCovers(engine.getPoseFeet()) ? { opacity: 0, pointerEvents: 'none' as const, transition: 'opacity 0.3s' } : null) }}
              onClick={() => { setHintPulse(false); handleHint(); }}
              onMouseEnter={(e) => {
                (e.target as HTMLElement).style.color = '#f0c040';
              }}
              onMouseLeave={(e) => {
                (e.target as HTMLElement).style.color = '#c0a030';
              }}
            >
              ?
            </button>
            </div>
          </div>
        </div>

        {/* The wake-up's black hold: clicks do nothing yet (a click there used to queue a room description ahead of the opening).
            Not over the opening cinematic, which takes its own clicks (next line, its skip button) */}
        {wakeBlack && !cinematic && (
          <div data-wake-hold aria-hidden style={{ ...styles.inputLock, cursor: 'default' }}
            onMouseDown={(e) => { e.preventDefault(); e.stopPropagation(); }}
            onClick={(e) => { e.preventDefault(); e.stopPropagation(); }}
            onContextMenu={(e) => { e.preventDefault(); e.stopPropagation(); }} />
        )}
        {/* A line the player must hear (lock_input) is playing: the picture quietly ignores clicks until it is done (the cursor stays the verb cursor, no wait spinner) */}
        {inputLocked && (
          <div data-input-locked aria-hidden style={{ ...styles.inputLock, cursor: selectedItem ? itemCursor : cursorSet.verbs[activeVerb] }}
            onMouseDown={(e) => { e.preventDefault(); e.stopPropagation(); }}
            onClick={(e) => {
              e.preventDefault(); e.stopPropagation();
              // in the opening a click on a thing is also held and played once the staged moment is over, never lost
              // (heldClick.ts `lockedLineHoldsClick`; Tilly's round 3: the shelf clicked during her second line)
              holdLockedClick(e.clientX, e.clientY);
              // a click skips the line being said (only the line: the staged moment carries on, and never the action)
              if (performance.now() - lastSayAt.current >= 300 && skipTalk(true)) return;
              // a click that can't act yet still gets an answer: a small "listening" ear where the player clicked
              const r = e.currentTarget.getBoundingClientRect();
              setLockPing((p) => ({ x: ((e.clientX - r.left) / r.width) * 100, y: ((e.clientY - r.top) / r.height) * 100, seq: (p?.seq ?? 0) + 1 }));
            }}
            onContextMenu={(e) => { e.preventDefault(); e.stopPropagation(); }}>
            {lockPing && (
              <div key={lockPing.seq} data-lock-ping style={{ ...styles.lockPing, left: `${lockPing.x}%`, top: `${lockPing.y}%` }}>
                <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden style={{ verticalAlign: '-4px', marginRight: 6 }}>
                  <path d="M8 9a5 5 0 0 1 10 0c0 3-3 4-3 7a3 3 0 0 1-6 0" fill="none" stroke="#ffe7a8" strokeWidth="2.2" strokeLinecap="round" />
                  <path d="M11 10a2 2 0 0 1 4 0c0 1.2-1.4 1.6-1.4 2.6" fill="none" stroke="#ffe7a8" strokeWidth="1.8" strokeLinecap="round" />
                </svg>
                listening…
              </div>
            )}
          </div>
        )}

        {cinematic}
        {prologueActive && !cinematic && (
          <button data-skip-prologue data-skip-intro onClick={skipPrologue} style={{ ...styles.viewportSkip, zIndex: 2600 }}>
            {prologue?.skip_label ?? 'skip intro ›'}
          </button>
        )}

        {/* Eye-open animation scoped to viewport */}
        {prologueFade && <EyeOpenTransition active durationMs={(engine.getCurrentView().enter_camera?.fade_in ?? 0.9) * 1000} holdMs={(engine.getCurrentView().enter_camera?.hold ?? 0) * 1000} onComplete={endPrologueFade} />}
        {!skipEyeTransition && !stagedIntro && wakeArmed && <EyeOpenTransition key={prologuePlayed ? 'after-prologue' : 'start'} active={eyeOpen} durationMs={fadeDurationMs} blink={!!wake?.blink && !introCuts} holdMs={wakeHoldMs} clear={introCuts} onComplete={onWakeFaded} />}
      </div>

    </>
  );
  const inventoryPanel = (
            <InventoryPanel
            items={inventory}
            selectedItem={selectedItem}
            adventureId={adventure.metadata.id}
            onItemSelect={onItemSelectUI}
            onItemExamine={onItemExamineUI}
            showCombineTip={!combinedOnce && itemTip !== 'done'}
          />
  );
  // Full screen: lines are about 2.2% of the picture's height (24px at 1080p), scaled with it.
  const subScale = Math.min(2, Math.max(0.7, adventure.setting.subtitle_scale ?? 1));   // setting.subtitle_scale
  const fsLine = Math.max(16, Math.round(540 * stageScale * 0.03 * subScale));
  // setting.subtitle_style "soft" (the default): no dark box, just outlined text centred low on the picture, so the scene shows through.
  // "band" opts into the dark box; "box" is a Sierra-style talk box (translucent, double rule, the speaker named).
  const subStyle = adventure.setting.subtitle_style === 'band' || adventure.setting.subtitle_style === 'box' ? adventure.setting.subtitle_style : 'soft';
  const softSubs = subStyle === 'soft';
  const boxSubs = fullscreen && subStyle === 'box';
  const pixelBox = boxSubs && !!adventure.setting.pixel_art;   // crisp: square corners, whole-pixel rules, no soft shadow
  const lineSize: CSSProperties = fullscreen ? { fontSize: `${fsLine}px`, lineHeight: 1.45, margin: `0 0 ${Math.round(fsLine * 0.25)}px` } : {};
  // setting.subtitle_max_lines: full screen shows only the newest lines (the journal keeps them all)
  // once the end card is up the band clears, so a line never sits under or over the card (the card says the ending)
  const shownLines = fullscreen ? (endCardUp ? [] : capLines(messages, adventure.setting.subtitle_max_lines ?? 1)) : messages;
  // Full screen: where the line goes (the top or the bottom of the picture) and its portrait's side
  const hasLine = fullscreen && !cinematicUp && !wakeQuiet && messages.length > 0;
  // A short stage (a phone held sideways, stageScale under 0.85): the items column, opened by default, covered a
  // fifth of the picture and the radio line at the Marguerite's bow (polish round 8). There it stays folded to its
  // tab unless the player opens it (hover, a tap on the tab, I); a column the player pinned stays theirs.
  const shortStage = fullscreen && stageScale < 0.85;
  // Where the tray goes (itemTray.ts): in the bar under or beside the picture when the window leaves room for every
  // item there (always open: it covers nothing), else in the picture's right edge, where it folds to its tab while it
  // would cover something the player can click, and the tab moves down the edge to a spot clear of the room's things
  // (a playtester, Dec 27 2026: at 1016x900 Follow the Water's right-hand ways out lay under the items)
  const trayFit: TrayPlace = fullscreen ? trayPlacement(fsWin, { w: 960 * stageScale, h: 540 * stageScale }, inventory.length, hudPx) : { place: 'inside' };
  const trayInside = trayFit.place === 'inside';
  const coverKey = `${engine.currentViewId}|${engine.getVisibleObjects().map((o) => o.id).join(',')}|${inventoryKey}|${stageScale}|${fsWin.w}x${fsWin.h}`;
  const coverFold = trayInside && coverFolded === coverKey;
  const itemsOpen = !trayInside || itemsOpenRaw || (itemsPinned && inventory.length > 0 && (!shortStage || playerPinned.current) && !coverFold);
  // On a short stage the open column in the picture's edge folds back to its tab once an item is picked from it (the
  // item stays in hand, "Using X" says so): left open it lay over the Marguerite's ladder and the bench while she held
  // the hammer, so a held item couldn't be tried on them (first-room panel round 3). A tap on the tab opens it again
  // (to combine). Presentation only.
  const onTrayItemSelect = (itemId: string) => {
    onItemSelectUI(itemId);
    if (shortStage && trayInside) { playerPinned.current = false; setItemsPinned(false); setItemsOpen(false); }
  };
  // the room's hotspots settle after this render (a room's fade, an outgoing layer, a sprite that walks in): measure
  // again a moment later, so the fold and the tab never go by the room before
  const [trayTick, setTrayTick] = useState(0);
  // the room and the things it was placed for, last time the tray was placed (itemTray.trayPlaceHeld)
  const trayPlacedFor = useRef<{ view: string; key: string } | null>(null);
  useEffect(() => {
    if (!fullscreen || !trayInside) return;
    const t = [500, 1400].map((ms) => window.setTimeout(() => setTrayTick((n) => n + 1), ms));
    return () => t.forEach((x) => window.clearTimeout(x));
  }, [coverKey, fullscreen, trayInside]);
  useLayoutEffect(() => {
    if (!fullscreen || !trayInside) return;
    const stage = stageRef.current, tray = trayEl.current;
    if (!stage || !tray) return;
    // while the camera eases or a staged moment plays, the room's things slide under the tray: it keeps its place
    // and is placed again once the camera is at rest and the moment is over (a breathing camera_drift room: once per
    // room state and settle tick)
    const placeKey = `${coverKey}|${trayTick}|${itemsOpen ? 1 : 0}`;
    const placedFor = trayPlacedFor.current && trayPlacedFor.current.view === engine.currentViewId ? trayPlacedFor.current.key : null;
    const drifting = !enterCam && !cinematicUp && !!engine.getCurrentView().camera_drift;
    if (trayPlaceHeld({ moving: !!enterCam || camEasing, locked: engine.isLockedMoment(), drift: drifting, key: placeKey }, placedFor)) return;
    trayPlacedFor.current = { view: engine.currentViewId, key: placeKey };
    const sr = stage.getBoundingClientRect();
    const rel = (r: DOMRect): PxBox => ({ x0: r.left - sr.left, y0: r.top - sr.top, x1: r.right - sr.left, y1: r.bottom - sr.top });
    // what a click in the room can reach: hotspots, sprites and hit pads that take clicks (never the hero)
    const things: { box: PxBox; exit: boolean }[] = [];
    for (const el of Array.from(stage.querySelectorAll<HTMLElement>('[data-object-id], [data-object-hit-pad]'))) {
      if (tray.contains(el) || el.closest('[data-character]')) continue;
      const id = el.getAttribute('data-object-id') ?? el.getAttribute('data-object-hit-pad') ?? '';
      const r = el.getBoundingClientRect();
      if (r.width < 2 || r.height < 2 || getComputedStyle(el).pointerEvents === 'none') continue;
      things.push({ box: rel(r), exit: engine.isExit(id) });
    }
    if (itemsOpen && !itemsOpenRaw) {
      // open because it is pinned: fold it while any of its buttons covers a thing
      const btns = Array.from(tray.querySelectorAll('button')).map((b) => rel(b.getBoundingClientRect()));
      if (coversAny(btns, things.map((t) => t.box))) setCoverFolded(coverKey);
    } else if (!itemsOpen) {
      const tab = tray.querySelector('[data-items-tab]');
      if (!tab) return;
      const tb = rel(tab.getBoundingClientRect());
      const picH = 540 * stageScale, picW = sr.width, tabH = tb.y1 - tb.y0;
      const top0 = prologueActive && !cinematic ? 0.22 * picH : Math.max(0.14 * picH, Math.ceil(50 + 26 * stageScale));
      // the HUD that lives on the left edge: the tab keeps off it there
      const leftHud = Array.from(stage.querySelectorAll('[data-meters], [data-prominent-actions], [data-back-button]')).map((el) => rel(el.getBoundingClientRect()));
      const spot = tabSide(tabCandidates(top0, 0.86 * picH, tabH), tb.x1 - tb.x0, tabH, picW, 6, things, leftHud);
      setTabTop((was) => (was && was.top === spot.top && was.side === spot.side ? was : spot));
    }
  });
  // the band moves to the top while a play_pose figure stands under it (by default), and with
  // setting.subtitle_avoid also while he (or a patrol unit) does; subtitle_avoid: false never moves it
  const avoid = adventure.setting.subtitle_avoid;
  // view.subtitle_position "bottom": the band stays at the foot of this room (what the player watches is up high: the
  // yard's camera on its pole); only a line's own message.position moves it
  // a line's own position "bottom" does the same for that line (a line about something high in the room)
  const keepLow = engine.getCurrentView().subtitle_position === 'bottom' || shownLines.some((m) => engine.isLineHeldLow(m));
  const linesAvoid = hasLine && !activeWidget && avoid !== false && !keepLow && (() => {
    let hero: { x: number; y: number } | null = null;
    if (avoid && !engine.isHiding()) {
      const at = pose?.x !== undefined && pose?.y !== undefined ? { x: pose.x, y: pose.y } : engine.getCharacterPosition() ?? engine.getCharacterPlacement();
      if (at) hero = { x: at.x, y: at.y };
    } else if (avoid) hero = engine.getHidePoseFeet();   // the pose he hides in is where he is drawn (a kneel at the bowl)
    const patrols = avoid ? engine.getPatrolSightings().map((p) => ({ x: p.x, y: p.y })) : [];
    // the box style's speaker name adds most of a line on top
    const boxExtra = boxSubs && shownLines.some((m) => engine.getSpeaker(m)) ? 0.6 : 0;
    // the lines as wrapped in the panel (fsLines: 60% of the picture, less its padding), not one per message
    const wrapped = wrappedLineCount(shownLines, 960 * stageScale * 0.6 - 1.6 * fsLine, fsLine);
    return bandAvoids(avoid, bandTopFraction(wrapped + boxExtra, fsLine, 540 * stageScale), engine.getPoseFeet(), hero, patrols);
  })();
  const linesUp = hasLine && !activeWidget && (linesAvoid || engine.getCurrentView().subtitle_position === 'top'
    || shownLines.some((m) => engine.getLinePosition(m) === 'top'));
  // a speaker's portrait beside the line keeps off the hero: the side away from him, up with the line when he is low
  // (subtitleBand.portraitPlace; the dialogue box follows the same rule, DialogueOverlay's `avoid`)
  const linePortrait = shownLines.map((m) => engine.getPortrait(m)).find(Boolean) ?? null;
  // the face as PortraitFrame draws it (capped at PORTRAIT_MAX_H of the picture), and where a top line starts: under
  // the meters when its columns would meet them (a phone), else 9% down (subtitleBand.topBandAt)
  const fsPicW = 960 * stageScale, fsPicH = 540 * stageScale;
  const portraitPx = Math.round(fsPicH * 0.3), portraitMaxPx = Math.round(fsPicH * PORTRAIT_MAX_H);
  const portraitFrac = linePortrait ? Math.min(0.6, portraitFrameHeight(adventure.metadata.id, linePortrait, portraitPx, !!adventure.setting.pixel_art, portraitMaxPx) / fsPicH) : 0;
  const meterTop = Math.round(14 + hudPx * 2.6) + (engine.getCurrentView().back_label ? Math.round(40 * stageScale) : 0);
  const hudBox: FigureBox | null = meterRect ? { x0: 12 / fsPicW, x1: (12 + meterRect.w) / fsPicW, y0: meterTop / fsPicH, y1: (meterTop + meterRect.h) / fsPicH } : null;
  const trayBox: FigureBox | null = trayRect && trayRect.w > 2 ? { x0: trayRect.x / fsPicW, x1: (trayRect.x + trayRect.w) / fsPicW, y0: trayRect.y / fsPicH, y1: (trayRect.y + trayRect.h) / fsPicH } : null;
  const bandHalf = linePortrait ? PORTRAIT_BAND_W / 2 : 0.3;
  // a line with no portrait may move right of the meters (keeping 45% of the picture for its words); with a portrait it
  // goes under them, where it mostly meets the hero and so goes to the bottom
  const topBand = topBandAt(hudBox, 0.5 - bandHalf, 0.5 + bandHalf, 0.09, trayBox, linePortrait ? Infinity : 0.45);
  const topAt = topBand.top;
  const topShift = topBand.x0 !== 0.5 - bandHalf ? topBand : null;
  // a line slid aside stops short of the items tray (on a phone it is about an eighth of the picture wide), on
  // whichever edge the tray is: its width in from that edge (Halfmoon's first-room panel round 2: with the tab moved to
  // the left edge, `1 - x0` came to the whole picture, so no line could slide off him and a low caption covered him
  // from the chest down at 844x390); a tray outside the picture (the letterbox) stops nothing
  const trayIn = trayBox && trayBox.x1 > 0 && trayBox.x0 < 1 ? trayBox : null;
  const sideEdge = Math.max(0.1, trayIn ? ((trayIn.x0 + trayIn.x1) / 2 >= 0.5 ? 1 - trayIn.x0 : trayIn.x1) + 0.01 : 0);
  const portraitPlaced = hasLine && !activeWidget && linePortrait
    ? portraitPlace(heroBox(), linePortrait.side, linesUp, { w: 0.19, h: portraitFrac }, { from: 0.5 - bandHalf, to: 0.5 + bandHalf, bottom: 0.015, top: topAt }, linePortrait.side !== undefined) : null;
  const portraitLow = portraitPlaced && keepLow && !linesUp ? { ...portraitPlaced, top: false } : portraitPlaced;
  // one side per speaker for the whole scene, so the face never jumps across between his lines (stickyPortraitSide)
  const portraitKept = portraitLow && linePortrait
    ? stickyPortraitSide(portraitSideRef.current, shownLines.map((m) => engine.getSpeaker(m)).find(Boolean) ?? linePortrait.image, engine.getCurrentView().id, portraitLow.side)
    : null;
  if (portraitKept) portraitSideRef.current = portraitKept;
  const portraitAt = portraitLow && portraitKept ? { ...portraitLow, side: portraitKept.side } : portraitLow;
  // chosen once per line: a pose ending or the hero moving mid-line never sends the box to the other edge
  // setting.subtitle_avoid: the edge chosen so far is tested against his figure as drawn (heroBox, through the
  // camera_zoom's push), the top box as much as the bottom one, portrait included: if it hides him and the other edge
  // doesn't, the line goes there; still hidden, the panel slides to the side away from him (subtitleBand.chooseEdge,
  // slideAside). A room's or a line's own position is kept to (its other edge is not allowed).
  const subKey = hasLine && !activeWidget ? shownLines.join('\u0001') : '';
  const heroSeen = (hasLine || bannerUp) && avoid !== false ? zoomBox(heroBox(), fxCam) : null;
  // the speaker's own sprite (an object sprite whose `speaker` names him: Don Tito on his bench), kept clear too
  const speakerFigs: FigureBox[] = (() => {
    if (!subKey) return [];
    const who = new Set(shownLines.map((m) => engine.getSpeaker(m)).filter((w): w is string => !!w));
    if (!who.size) return [];
    return engine.getVisibleObjects().flatMap((o) => {
      const sp = o.sprite;
      const names = sp ? (Array.isArray(sp.speaker) ? sp.speaker : sp.speaker ? [sp.speaker] : []) : [];
      if (!sp || !names.some((n) => who.has(n))) return [];
      const k = sp.scale ?? 1, w = (sp.frame_width ?? 0) * k, h = (sp.frame_height ?? 0) * k;
      if (!w || !h) return [];
      const b = zoomBox({ x0: (o.position.x - w / 2) / 960, x1: (o.position.x + w / 2) / 960, y0: o.position.y / 720 - h / 540, y1: o.position.y / 720 }, fxCam);
      return b ? [b] : [];
    });
  })();
  // message.about: the things the line describes, as drawn (a sprite's frame, else the hotspot's box), kept clear too
  const aboutFigs: FigureBox[] = (() => {
    if (!subKey || !fullscreen) return [];
    const ids = new Set(shownLines.flatMap((m) => engine.getLineAbout(m)));
    if (!ids.size) return [];
    return engine.getVisibleObjects().flatMap((o) => {
      if (!ids.has(o.id)) return [];
      const sp = o.sprite;
      const k = sp?.scale ?? 1, w = (sp?.frame_width ?? 0) * k, h = (sp?.frame_height ?? 0) * k;
      const raw: FigureBox = sp && w && h
        ? { x0: (o.position.x - w / 2) / 960, x1: (o.position.x + w / 2) / 960, y0: o.position.y / 720 - h / 540, y1: o.position.y / 720 }
        : { x0: o.position.x / 960, x1: (o.position.x + (o.size?.width ?? 0)) / 960, y0: o.position.y / 720, y1: (o.position.y + (o.size?.height ?? 0)) / 720 };
      const b = zoomBox(raw, fxCam);
      return b ? [b] : [];
    });
  })();
  const portraitBandH = () => 1 - bandTopFraction(wrappedLineCount(shownLines, fsPicW * (PORTRAIT_BAND_W - 0.21) - 1.6 * fsLine, fsLine) + (boxSubs && shownLines.some((m) => engine.getSpeaker(m)) ? 0.6 : 0), fsLine, fsPicH);
  const lineBoxes = (() => {
    if (!subKey) return null;
    const boxExtra = boxSubs && shownLines.some((m) => engine.getSpeaker(m)) ? 0.6 : 0;
    const wrapped = wrappedLineCount(shownLines, fsPicW * 0.6 - 1.6 * fsLine, fsLine);
    const longest = Math.max(...shownLines.map((m) => m.length));
    const w = (Math.min(longest, 400) * fsLine * 0.5 + 1.6 * fsLine) / fsPicW;
    const boxes = bandBoxes(1 - bandTopFraction(wrapped + boxExtra, fsLine, fsPicH), w, linePortrait ? portraitFrac : 0, topAt);
    if (!topShift) return boxes;
    // moved right of the meters: narrower, so its words wrap deeper
    const deep = 1 - bandTopFraction(wrappedLineCount(shownLines, fsPicW * (topShift.x1 - topShift.x0) - 1.6 * fsLine, fsLine) + boxExtra, fsLine, fsPicH);
    return { ...boxes, top: { x0: topShift.x0, x1: topShift.x1, y0: topAt, y1: Math.min(1, topAt + deep) } };
  })();
  // each edge as the line would be drawn there: with a portrait the words and the face as their two boxes, the top
  // one in its final place (under the meters on a phone)
  const edgeParts = lineBoxes && linePortrait && portraitAt
    ? { bottom: portraitBandBoxes(portraitBandH(), portraitFrac, portraitAt.side, false), top: portraitBandBoxes(portraitBandH(), portraitFrac, portraitAt.side, true, topAt) }
    : lineBoxes;
  const forcedTop = engine.getCurrentView().subtitle_position === 'top' || shownLines.some((m) => engine.getLinePosition(m) === 'top');
  const wantTop = linesUp || !!portraitAt?.top;
  const edgeHero = edgeParts && heroSeen ? chooseEdge(heroSeen, edgeParts, wantTop, { top: !keepLow, bottom: !forcedTop }, speakerFigs) : wantTop;
  // then off the thing the line is about (message.about): the other edge if it is clear of both, else aside of it
  const aboutKept = edgeParts && aboutFigs.length && avoid !== false
    ? keepOffThings(aboutFigs, heroSeen, edgeParts, edgeHero, { top: !keepLow, bottom: !forcedTop }, sideEdge) : null;
  const edgeTop = aboutKept ? aboutKept.top : edgeHero;
  const lineSide = stickySide(lineSideRef.current, subKey, edgeTop);
  lineSideRef.current = lineSide;
  const linesTop = lineSide.top;
  // chosen once per line too: the hero walking mid-line never sends the panel back and forth
  // with a portrait the words keep at least a quarter of the picture's width beside it (slideAsidePortrait)
  // with a portrait, the words and the face are tested as the two boxes they are (portraitBandBoxes): only if one of
  // them hides him does the panel slide aside
  const portraitClear = !!(lineBoxes && heroSeen && linePortrait && portraitAt) && !portraitBandHides(heroSeen, portraitBandBoxes(
    portraitBandH(), portraitFrac, portraitAt!.side, linesTop, topAt));
  const asideNow = lineBoxes && heroSeen && !portraitClear
    ? (linePortrait ? slideAsidePortrait(heroSeen, linesTop ? lineBoxes.top : lineBoxes.bottom) : slideAside(heroSeen, linesTop ? lineBoxes.top : lineBoxes.bottom, 0.3, 0.6, 0.02, sideEdge)) : null;
  const lineAside = lineAsideRef.current && subKey && lineAsideRef.current.key === subKey ? lineAsideRef.current.aside
    : asideNow ?? (aboutKept && aboutKept.top === linesTop ? aboutKept.aside : null);
  lineAsideRef.current = subKey ? { key: subKey, aside: lineAside } : null;
  // the code banner (shown at rest, so mostly with no line up): the other edge from a line, else the edge that keeps
  // off his figure, slid aside if both hide him (the panel: PIPE TALK over Gus's torso); its box is about 120 px tall
  // and min(560 px, 62%) wide, as PasswordScreen draws it
  const bannerPlace = ((): { at: 'top' | 'bottom'; x0?: number } => {
    if (!bannerUp) return { at: linesTop ? 'bottom' : 'top' };
    const pictureW = 960 * stageScale, h = 120 / (540 * stageScale), w = Math.min(560, 0.62 * pictureW) / pictureW;
    const box = (top: boolean): FigureBox => ({ x0: 0.5 - w / 2, x1: 0.5 + w / 2, y0: top ? 0.09 : 0.89 - h, y1: top ? 0.09 + h : 0.89 });
    const top = hasLine ? !linesTop : chooseEdge(heroSeen, { top: box(true), bottom: box(false) }, true);
    const aside = slideAside(heroSeen, box(top), w - 0.005, w, 0.03, 0.03);
    return { at: top ? 'top' : 'bottom', ...(aside ? { x0: aside.x0 } : {}) };
  })();
  // a found secret's toast (top centre): drawn here, after the line's place is known, so that it keeps off what the
  // line is about (message.about), going to the foot of the picture while the line is at the top and the toast's own
  // box would cover the thing (the Marguerite's tin, on a phone)
  const toastLow = (() => {
    if (!secretShown || !fullscreen || !aboutFigs.length || !linesTop) return false;
    const picTop = Math.max(0, (fsWin.h - fsPicH) / 2), picLeft = Math.max(0, (fsWin.w - fsPicW) / 2);
    const w = Math.min(0.9 * fsWin.w, secretShown.text.length * 8 + 50), h = 36;
    const box: FigureBox = { x0: (fsWin.w / 2 - w / 2 - picLeft) / fsPicW, x1: (fsWin.w / 2 + w / 2 - picLeft) / fsPicW, y0: (12 - picTop) / fsPicH, y1: (12 + h - picTop) / fsPicH };
    return aboutFigs.some((t) => covers(t, box) > HIDES_HERO);
  })();
  const secretToastEl = secretShown && !gameOverResult ? (<>
    <style>{'@keyframes ae-secret-toast{0%{opacity:0;transform:translate(-50%,-6px)}12%{opacity:1;transform:translate(-50%,0)}80%{opacity:1}100%{opacity:0}}'}</style>
    <div key={secretShown.key} data-secret-toast data-low={toastLow ? 'yes' : undefined} role="status" style={toastLow ? { ...styles.secretToast, top: 'auto', bottom: '12px' } : styles.secretToast}>✦ {secretShown.text}</div>
  </>) : null;
  const messageBlock = (
    <>
        {/* Messages or ambient text */}
        {cinematicUp || wakeQuiet ? null : shownLines.length > 0 ? (
          (() => { const portrait = shownLines.map((m) => engine.getPortrait(m)).find(Boolean) ?? null;
          // the box names who speaks, unless the portrait beside it already says so; the soft and band styles name
          // only someone who isn't the hero (character.name), e.g. Grandpa calling up the stairs
          const said = shownLines.map((m) => engine.getSpeaker(m)).find(Boolean) ?? null;
          const hero = adventure.character?.name;
          const named = boxSubs ? said : said && said !== hero && said !== engine.speakerName(hero) ? said : null;
          const speaker = named && named !== portrait?.name ? named : null; const band = (
          <div data-subtitle-style={subStyle} style={{ ...styles.messagePanel, ...(fullscreen ? { ...styles.fsMessagePanel, padding: `${Math.round(fsLine * 0.45)}px ${Math.round(fsLine * 0.8)}px`, ...(softSubs ? styles.fsSoftPanel : null) } : {}), width: fullscreen && softSubs ? 'auto' : '100%', ...(fullscreen && softSubs ? { maxWidth: '100%', margin: '0 auto' } : null),
            ...(boxSubs ? { ...styles.fsBoxPanel, maxWidth: '100%', margin: '0 auto', padding: `${Math.round(fsLine * (speaker ? 0.35 : 0.5))}px ${Math.round(fsLine * 0.8)}px ${Math.round(fsLine * 0.5)}px`,
              ...(pixelBox ? { borderRadius: 0, boxShadow: 'none', borderWidth: 3 * Math.max(1, Math.round(stageScale)) } : null) } : null),
            ...(portrait ? { flex: '1 1 auto', minWidth: 0 } : {}) }} onClick={onDismissUI}>
            {coopOn && lineBy && lineBy.slot !== coopSlot && shownLines.some((m) => lineBy.msgs.includes(m)) && (() => {
              const who = coopPlayers.find((p) => p.slot === lineBy.slot)?.name ?? `Player ${lineBy.slot + 1}`;
              return <div data-line-by={who} style={{ display: 'inline-flex', alignItems: 'center', gap: 6, fontFamily: 'Inter, system-ui, sans-serif', fontSize: `${Math.max(11, Math.round(fsLine * 0.55))}px`, color: '#f4ecd8', background: 'rgba(10,8,6,0.72)', borderRadius: 999, padding: '2px 10px 2px 7px', marginBottom: Math.round(fsLine * 0.15), textShadow: 'none' }}>
                <span aria-hidden style={{ width: 9, height: 9, borderRadius: '50%', background: PLAYER_COLOURS[lineBy.slot % PLAYER_COLOURS.length] }} />{who}
              </div>; })()}
            {speaker && <div data-subtitle-speaker style={{ ...styles.fsBoxSpeaker, fontSize: `${Math.max(11, Math.round(fsLine * 0.68))}px`, marginBottom: Math.round(fsLine * 0.12) }}>{speaker}</div>}
            {shownLines.map((msg, i) => {
              const ls = engine.getLineStyle(msg);
              return ls?.style === 'radio' ? (
                <p key={i} data-radio-line style={{ ...styles.messageText, ...lineSize, fontStyle: 'italic', color: '#9ad0e0' }}>
                  <span style={{ fontSize: fullscreen ? `${Math.max(11, Math.round(fsLine * 0.62))}px` : '10px', letterSpacing: '2px', color: '#7ab4c6', marginRight: '8px', fontStyle: 'normal', fontWeight: 'bold', verticalAlign: '0.1em' }}>RADIO</span>{msg}
                </p>
              ) : ls?.style === 'telepathic' ? (
                <p key={i} data-telepathic-line style={{ ...styles.messageText, ...lineSize, fontStyle: 'italic', color: '#cdb8ff', textShadow: '0 0 10px rgba(160,120,255,0.55), 0 1px 3px #000' }}>{msg}</p>
              ) : (
                <p key={i} style={{ ...styles.messageText, ...lineSize }}>{msg}</p>
              );
            })}
            {!fullscreen && <div style={styles.dismissHint}>click to dismiss</div>}
          </div>);
          // message.portrait: the speaker's talking head, framed beside the subtitle (Sierra style). The words hug the
          // picture's edge: level with the face's foot at the bottom, with its top at the top, as subtitleBand's
          // portraitBandBoxes places them (a top line drawn at the face's foot hung over the Marguerite's hero and the
          // Corbetts' launch, which the edge test had seen clear: polish round 9)
          return portrait ? (
            <div data-line-portrait data-portrait-side={portraitAt?.side ?? portrait.side ?? 'left'} style={{ display: 'flex', alignItems: fullscreen && linesTop ? 'flex-start' : 'flex-end', gap: fullscreen ? Math.round(fsLine * 0.6) : 10, width: '100%', flexDirection: (portraitAt?.side ?? portrait.side) === 'right' ? 'row-reverse' : 'row' }}>
              <PortraitFrame portrait={portrait} adventureId={adventure.metadata.id} height={Math.round((fullscreen ? 540 * stageScale : 540) * 0.3)} maxHeight={fullscreen ? portraitMaxPx : undefined} pixelArt={!!adventure.setting.pixel_art} />
              {band}
            </div>
          ) : band; })()
        ) : ambientText && !fullscreen ? (
          <div style={{ ...styles.ambientPanel, width: '100%' }}>{ambientText}</div>
        ) : null}
    </>
  );

  if (fullscreen) {
    return (
      <div data-fullscreen data-hud-idle={hudIdle && !hudMenuOpen && !inventoryOpen ? '' : undefined} data-widget-open={activeWidget ? '' : undefined} style={styles.fsContainer}
        onClickCapture={closeMenuOnOutside} onContextMenuCapture={closeMenuOnOutside}>
        {/* while a visual_cue fade_to_black runs, the HUD (top row, meters, items, the hint corner) goes down to black
            and back with it, so nothing hangs over the black (Follow the Water's polish round 7: the fig climb's fade);
            presentation only, no fill: the HUD's own idle and dim rules apply again once it ends */}
        {screenCue?.fade && cueShows(screenCue, engine.isGameOver()) && (() => {
          const { total, a, b } = fadeStops(screenCue.fade);
          // the item tray goes down with it whether or not it has been opened yet (it is data-hud-dim only once seen:
          // the Marguerite's first-room round 4 saw the item column lit over the climb's black); and while the room
          // that came in under the black is still held black for its picture (GameView's data-room-fade "hold"), the
          // HUD stays down, so it never comes up over a room that is still black
          const HUD = ':is([data-hud-fade], [data-hud-dim], [data-hud-blackout], [data-items-tray])';
          return <style>{`@keyframes kq-hud-black-${screenCue.seq} { 0% { opacity: 1 } ${a.toFixed(2)}% { opacity: 0 } ${b.toFixed(2)}% { opacity: 0 } 100% { opacity: 1 } } [data-fullscreen] ${HUD} { animation: kq-hud-black-${screenCue.seq} ${total}s linear; }`
            + ` [data-fullscreen]:has([data-room-fade="hold"]) ${HUD} { opacity: 0 !important; }`}</style>;
        })()}
        <style>{'[data-fullscreen][data-hud-idle] [data-hud-fade] { opacity: 0 !important; transition: opacity 0.8s ease; } [data-hud-fade] { transition: opacity 0.25s ease; } [data-fullscreen][data-hud-idle] [data-hud-dim] { opacity: 0.45; transition: opacity 0.8s ease; } [data-hud-dim] { transition: opacity 0.25s ease; } [data-fullscreen] [data-game-view] { border: none !important; border-radius: 0 !important; }'
          // an open puzzle widget owns the screen: the HUD under it is hidden, not just dimmed behind its backdrop (on a
          // phone the Marguerite's Morse panel ran under the Items tab, ☰, hint and room name: polish round 8)
          + ' [data-fullscreen][data-widget-open] [data-hud-fade], [data-fullscreen][data-widget-open] [data-hud-dim], [data-fullscreen][data-widget-open] [data-hud-blackout] { visibility: hidden !important; }'
          // the right-click badge is gone at once (no 0.9 s fade, no frame late) while a line or the item tip is in the top
          // band: on a phone the band starts about 35 px down and the badge's foot is at 38 (first-room panel round 2)
          + ' [data-fullscreen]:has([data-lines-top], [data-item-tip]) [data-verb-nudge] { opacity: 0 !important; transition: none !important; pointer-events: none !important; }'
          // a traverse begun under a dip to black is part of it (cineWalk): the HUD stays down until it has played out
          + (cineWalk ? ' [data-fullscreen] :is([data-hud-fade], [data-hud-dim], [data-hud-blackout], [data-items-tray]) { opacity: 0 !important; animation: none !important; pointer-events: none !important; }' : '')}</style>
        {/* The bars around the 16:9 picture show a soft, dark blur of the room, so the screen is never boxed in black (pixel-art games keep plain black bars: a blur around hard pixels reads as a smeared frame) */}
        {!cinematicUp && !adventure.setting.pixel_art && engine.getCurrentView().background_file && (
          <div aria-hidden style={{ ...styles.fsAmbient, backgroundImage: `url(${resolveAsset(adventure.metadata.id, engine.getCurrentView().background_file!)})` }} />
        )}
        {/* the tray in the bar under (or beside) the picture, when the window has room for it there (itemTray.ts) */}
        {!trayInside && inventory.length > 0 && !endCardUp && !inDeathHold(engine) && !cinematicUp && !wakeBlack && !dialogue && !activeWidget && (
          <div data-items-tray data-items-open data-items-place={trayFit.place} data-hud-dim style={trayFit.place === 'below'
            ? { position: 'absolute', left: 8, right: 8, top: `calc(50% + ${Math.round(270 * stageScale) + 8}px)`, zIndex: 70, pointerEvents: 'none', display: 'flex', justifyContent: 'center' }
            : { position: 'absolute', left: `calc(50% + ${Math.round(480 * stageScale) + 8}px)`, top: `calc(50% - ${Math.round(270 * stageScale) - 8}px)`, height: Math.round(540 * stageScale) - 16, width: trayFit.place === 'right' ? trayFit.width + 12 : undefined, zIndex: 70, pointerEvents: 'none' }}>
            <InventoryPanel
              items={inventory}
              selectedItem={selectedItem}
              adventureId={adventure.metadata.id}
              onItemSelect={onItemSelectUI}
              onItemExamine={onItemExamineUI}
              showCombineTip={!combinedOnce && itemTip !== 'done'}
              vertical
              outside={trayFit.place === 'below' ? 'row' : 'column'}
              iconPx={trayFit.iconPx}
              labelPx={hudPx}
            />
          </div>
        )}
        <div ref={stageRef} style={adventure.setting.pixel_art ? { ...styles.fsStage, width: 960 * stageScale } : styles.fsStage}>
          <div data-viewport style={adventure.setting.pixel_art
            // pixel art: CSS zoom lays the picture out at its final size, so the browser draws every game pixel hard;
            // a transform scale is drawn small and then stretched (smoothly) by the GPU on many machines
            ? { position: 'absolute', left: 0, top: 0, width: 960, zoom: stageScale }
            : { position: 'absolute', left: 0, top: 0, width: 960, transform: `scale(${stageScale})`, transformOrigin: '0 0' }}>
            {viewport}
          </div>
          {/* Top: what matters in play stays visible (noise, meters, time, actions); the rest is behind ☰ */}
          <div data-hud-fade style={wakeBlack ? { ...styles.fsTop, visibility: 'hidden' } : styles.fsTop}>
            {/* in a close-up the back button sits top left: the time and meters go just below it, not over it */}
            <div style={{ ...styles.fsTopLeft, marginTop: engine.getCurrentView().back_label ? Math.round(40 * stageScale) : 0 }}>{titleLeft}</div>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', alignSelf: 'flex-start' }}>
              {!engine.isGameOver() && !cinematicUp && engine.getActions().filter((a) => !a.prominent).map((a) => (
                <button key={a.id} data-action={a.id} title={a.title ?? a.label} style={{ ...styles.fsButton, color: '#9ad0e0', borderColor: 'rgba(90,140,160,0.5)' }} onClick={() => onActionUI(a.id)}>{a.label}</button>
              ))}
              <button data-hud-menu aria-label="Menu" aria-expanded={hudMenuOpen} style={styles.fsButton} onClick={() => setHudMenuOpen((o) => !o)}>☰</button>
            </div>
          </div>
          {/* the meters: a panel of their own under the top row that never fades with the HUD (owner, Dec 19 2026: hidden to the eye) */}
          {/* (not while a conversation is open: its panel sits top centre, and on a phone the meters lay over it) */}
          {!wakeBlack && !cinematicUp && !prologueActive && !endCardUp && !dialogue && engine.getMeters().length > 0 && (
            <div ref={meterRef} data-meters data-hud-blackout style={{ position: 'absolute', left: 12, top: Math.round(14 + hudPx * 2.6) + (engine.getCurrentView().back_label ? Math.round(40 * stageScale) : 0), zIndex: 71 }}>
              <MeterGauge meters={engine.getMeters()} unit={hudPx} fullscreen compact={stageScale * 960 < 760} />
            </div>
          )}
          {/* the game's main action (setting.actions prominent): a big button bottom left that never fades with the HUD
              (owner, Dec 19 2026: the Marguerite's boots were tucked up in the top corner) */}
          {!wakeBlack && !cinematicUp && !prologueActive && !endCardUp && !engine.isGameOver() && engine.getActions().some((a) => a.prominent) && (
            <div data-prominent-actions data-hud-blackout style={{ position: 'absolute', left: 12, bottom: 14, zIndex: 71, display: 'flex', gap: 10 }}>
              {/* a narrow stage (a phone) gets a smaller button, so it stays clear of the subtitle box's left edge */}
              {engine.getActions().filter((a) => a.prominent).map((a) => (
                <button key={a.id} data-action={a.id} title={a.title ?? a.label}
                  style={{ ...styles.fsButton, fontSize: Math.round(hudPx * actionK * 1.3), padding: `${Math.round(hudPx * actionK * 0.55)}px ${Math.round(hudPx * actionK * 1.1)}px`,
                    color: '#d8f0f8', background: 'rgba(14,40,52,0.88)', border: '2px solid rgba(120,190,215,0.85)', borderRadius: 8,
                    boxShadow: '0 4px 16px rgba(0,0,0,0.55)', opacity: 1, display: 'flex', alignItems: 'center', gap: Math.round(hudPx * 0.5) }}
                  onClick={(e) => { e.stopPropagation(); onActionUI(a.id); }} onMouseDown={(e) => e.stopPropagation()}>
                  <span>{a.label}</span>
                  {a.key && <kbd aria-hidden style={{ fontSize: Math.round(hudPx * actionK * 0.85), padding: '1px 6px', borderRadius: 4, border: '1px solid rgba(160,210,230,0.6)', color: '#9ad0e0', fontFamily: 'inherit' }}>{a.key.toUpperCase()}</kbd>}
                </button>
              ))}
            </div>
          )}
          {hudMenuOpen && (
            <div data-hud-menu-panel ref={hudMenuRef} onScroll={checkHudMenuMore} role="menu" aria-label="Game menu" style={shortMenu ? { ...styles.fsMenu, ...styles.fsMenuShort } : styles.fsMenu} onClick={(e) => e.stopPropagation()}>
              <div style={{ ...styles.title, marginBottom: 4 }}>{adventure.metadata.title}</div>
              {(adventure.setting.max_score || engine.getScore() > 0) && (
                <div style={{ ...styles.score, fontSize: '13px', color: '#c8b88a', marginLeft: 0, marginBottom: 6 }} data-score>Score: {engine.getScore()}{adventure.setting.max_score ? ` of ${adventure.setting.max_score}` : ''}</div>
              )}
              <button data-fullscreen-toggle style={{ ...menuButton, marginTop: 8, width: '100%' }} onClick={() => toggleFullscreen()}>
                {isFullscreen ? 'Exit full screen (F)' : 'Full screen (F)'}
              </button>
              <button data-tips-toggle style={{ ...menuButton, marginTop: 8, width: '100%' }} onClick={() => {
                const off = !tipsOff;
                setTipsOff(off);
                try { if (off) localStorage.setItem(tipsOffKey, '1'); else localStorage.removeItem(tipsOffKey); } catch { /* no storage: this game only */ }
                if (off) setTutIndex(null);
                else if (tutRef.current === null) { const first = nextTip(0); if (first !== null) setTutIndex(first); }
              }}>
                {tipsOff ? 'Tips: off' : 'Tips: on'}
              </button>
              {revealOn && (
                <button data-reveal-open style={{ ...menuButton, marginTop: 8, width: '100%' }} onClick={() => { setHudMenuOpen(false); setRevealFlash(Date.now()); }}>
                  Show what I can click (Tab)
                </button>
              )}
              {journalOn && (
                <button data-journal-open style={{ ...menuButton, marginTop: 8, width: '100%' }} onClick={() => { setHudMenuOpen(false); setJournalOpen(true); }}>
                  Journal (J)
                </button>
              )}
              <button data-controls-toggle aria-expanded={controlsOpen} style={{ ...menuButton, marginTop: 8, width: '100%' }} onClick={() => setControlsOpen((o) => !o)}>
                Controls
              </button>
              {controlsOpen && (
                <div data-controls-list style={{ ...styles.fsMenuNote, marginTop: 8, maxWidth: 260, display: 'grid', gap: 4 }}>
                  <div><b>Click</b> a thing: do it with the verb your cursor shows</div>
                  <div><b>Click</b> the floor: walk there, whichever verb is up</div>
                  {adventure.setting.quick_exit !== false && !coopOn && <div><b>Double-click</b> a way out: leave at once</div>}
                  <div><b>Right-click</b>, the <b>wheel</b>, <b>{simpleVerbs ? '1-5' : '1-4'}</b> or a click on the verb chip: change verb ({simpleVerbs ? 'Auto, ' : ''}Look, Move, Hand, Talk)</div>
                  <div><b>Right-click</b> with an item in hand: put it away</div>
                  <div><b>Click</b>, <b>Esc</b>, <b>Space</b> or <b>Enter</b>: skip the line being said</div>
                  {revealOn && <div>Hold <b>Tab</b>: show what you can click</div>}
                  <div><b>I</b>: items{journalOn ? <> · <b>J</b>: journal</> : null} · <b>F</b>: full screen</div>
                  <div><b>Esc</b>: close this menu</div>
                </div>
              )}
              {hasPasswords && (() => {
                const got = reachedCodes();
                return (
                  <div data-codes-list style={{ marginTop: 10, display: 'grid', gap: 4 }}>
                    <div style={{ fontSize: 11, letterSpacing: 2, textTransform: 'uppercase', color: '#b8aa86' }}>Codes</div>
                    {got.length ? got.map((c) => (
                      <div key={c.id} data-code-reached-item={c.id} style={{ display: 'grid', gap: 1, padding: '4px 6px', border: '1px solid rgba(154,140,108,0.35)', borderRadius: 3 }}>
                        <span style={{ fontFamily: 'ui-monospace, Menlo, monospace', fontSize: 13, letterSpacing: 2, color: '#f0d27a' }}>{c.code}</span>
                        <span style={{ fontSize: 11, color: '#c8b88a' }}>{c.title}</span>
                      </div>
                    )) : <div style={{ fontSize: 12, color: '#b8aa86', maxWidth: 200 }}>None yet: the game shows you a code at each milestone.</div>}
                  </div>
                );
              })()}
              {titleRight}
              {hudMenuMore && (
                <button data-hud-menu-more aria-label="More of the menu below" style={styles.fsMenuMore}
                  onClick={() => { const m = hudMenuRef.current; if (m) m.scrollBy({ top: Math.round(m.clientHeight * 0.7), behavior: 'smooth' }); }}>
                  More ▾
                </button>
              )}
            </div>
          )}
          {/* Bottom: items behind a small tab, lines as subtitles over the picture */}
          {/* Items: a column on the right edge, always in reach; it dims (never hides) while the mouse rests. It starts under
              the verb chip: on a short stage (a tablet held upright) 14% of it lay over the chip, so a tap on the chip opened Items.
              Not while a conversation is open, as the meters aren't: no choice takes an item, and on a phone the column lay over
              the panel's right edge (Follow the Water's polish round 9, Don Tito's questions); nor while a death is staged
              before its card (engine.isDeathStaged(): it came back as she lay still after her last line) */}
          {/* nor while a puzzle widget is open (no widget takes an item): before the Items tab was seen it had no
              data-hud-dim, so the widget-open rule didn't hide it, and on a phone it lay over the Morse row's 13th slot
              (the Marguerite's polish round 12) */}
          {trayInside && inventory.length > 0 && !endCardUp && !inDeathHold(engine) && !cinematicUp && !wakeBlack && !dialogue && !activeWidget && (
            <div ref={trayRef} data-items-tray data-items-open={itemsOpen || undefined} data-items-covered={coverFold || undefined} data-hud-dim={itemsSeen || undefined} style={{ ...(itemsOpen ? styles.fsItems : styles.fsItemsClosed), top: `max(14%, ${Math.ceil(50 + 26 * stageScale)}px)`, ...(prologueActive && !cinematic ? { top: '22%' } : null),
              // the tab (and the column a hover opens from it) moved down the edge, clear of the room's things
              ...(tabTop !== null && (!itemsOpen || itemsOpenRaw) ? { top: tabTop.top, ...(tabTop.side === 'left' ? { right: 'auto', left: 6, alignItems: 'flex-start' } : null) } : null) }} onMouseLeave={() => { overItems.current = false; if (!itemsPinned) closeItemsSoon(); }} onMouseEnter={() => { overItems.current = true; if (itemsOpen) openItems(); }}>
              {!itemsOpen ? (
                <button data-items-tab data-items-pulse={itemTabPulse || undefined} data-item-arrived={arrivedItem ?? undefined} style={{ ...styles.fsItemsTab, ...(itemsSeen ? null : styles.fsItemsTabNew), ...(itemTabPulse ? { animation: `ae-items-pulse 1s ease-in-out ${pulseEvery ? 1 : 3}`, borderColor: 'rgba(240,192,64,0.9)' } : null) }} onMouseEnter={openItems} onClick={() => { setItemsSeen(true); if (coverFold) { openItems(); return; } playerPinned.current = true; setItemsPinned(true); setItemsOpen(shortStage); }} title="Items (I)">
                  {itemTabPulse && <style>{'@keyframes ae-items-pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(240,192,64,0); transform: scale(1); } 50% { box-shadow: 0 0 16px 6px rgba(240,192,64,0.7); transform: scale(1.08); } }'}</style>}
                  {(arrivedItem ?? selectedItem) && (() => { const it = inventory.find((i) => i.id === (arrivedItem ?? selectedItem)); return it?.icon_file
                    ? <img src={resolveAsset(adventure.metadata.id, it.icon_file)} alt={it.name} style={{ height: 30, width: 'auto', display: 'block', margin: '0 auto 4px' }} />
                    : null; })()}
                  <span style={{ fontSize: hudPx }}>Items</span>
                  <span style={{ fontSize: hudPx, opacity: 0.75 }}>{inventory.length}</span>
                </button>
              ) : (
              <>
              <button data-items-collapse onClick={() => { playerPinned.current = !itemsPinned; setItemsPinned(!itemsPinned); setItemsOpen(false); }} title={itemsPinned ? 'Hide items (I)' : 'Keep items open (I)'}
                style={{ ...styles.fsItemsCollapse, fontSize: hudPx }}>
                {itemsPinned ? 'Items ›' : 'Items 📌'}
              </button>
              <InventoryPanel
                items={inventory}
                selectedItem={selectedItem}
                adventureId={adventure.metadata.id}
                onItemSelect={onTrayItemSelect}
                onItemExamine={onItemExamineUI}
                showCombineTip={!combinedOnce && itemTip !== 'done'}
                vertical
                labelPx={hudPx}
              />
              </>
              )}
            </div>
          )}
          {/* the selected item: "Using X" at the top centre, under the verb badge, clear of the room's middle */}
          {selectedItem && !cinematicUp && !engine.isGameOver() && !activeWidget && (() => { const it = inventory.find((i) => i.id === selectedItem); return it ? (
            <div data-using-label aria-hidden style={{ ...styles.fsUsing, fontSize: Math.max(13, Math.round(fsLine * 0.8)), ...(linesTop ? { top: 'auto', bottom: '6%' } : {}) }}>
              Using <b style={{ color: '#f0d060' }}>{it.name}</b>
            </div>) : null; })()}
          {/* setting.item_tip at full screen: drawn as a subtitle (the game's own subtitle style, size and backing, up to
              two balanced lines) in the top band, outside the zoomed picture, so a phone reads it at subtitle size
              (first-room panel round 2: at 844x390 it was one unboxed italic line about 10 px tall). No line is up
              while it shows (itemTipHeld), so it never shares the band. */}
          {itemTipUp && !endCardUp && (
            <div data-item-tip aria-hidden style={{ ...styles.fsLines, ...styles.fsLinesTop, top: `${(topAt * 100).toFixed(1)}%`, zIndex: 64,
              ...(topShift ? { left: `${(topShift.x0 * 100).toFixed(1)}%`, right: `${((1 - topShift.x1) * 100).toFixed(1)}%` } : null) }}>
              <div style={{ ...styles.messagePanel, ...styles.fsMessagePanel, padding: `${Math.round(fsLine * 0.45)}px ${Math.round(fsLine * 0.8)}px`,
                ...(softSubs ? { ...styles.fsSoftPanel, width: 'auto', maxWidth: '100%', margin: '0 auto' } : { width: '100%' }),
                ...(boxSubs ? { ...styles.fsBoxPanel, maxWidth: '100%', margin: '0 auto', padding: `${Math.round(fsLine * 0.5)}px ${Math.round(fsLine * 0.8)}px`,
                  ...(pixelBox ? { borderRadius: 0, boxShadow: 'none', borderWidth: 3 * Math.max(1, Math.round(stageScale)) } : null) } : null) }}>
                <p ref={tipTextRef} style={{ ...styles.messageText, ...lineSize, margin: 0, textWrap: 'balance' } as CSSProperties}>{itemTipText}</p>
              </div>
            </div>
          )}
          {/* while a puzzle widget is open its panel sits in the middle: the line moves to the left of it, so it never covers the widget's buttons */}
          {hasLine && (() => { const top = linesTop, avoid = linesAvoid; return (
            <div data-lines data-lines-beside={activeWidget ? '' : undefined} data-lines-aside={!activeWidget && lineAside ? '' : undefined} data-lines-top={top ? '' : undefined} data-lines-avoid={avoid ? '' : undefined}
              style={{ ...(activeWidget ? { ...styles.fsLines, ...styles.fsLinesBeside, ...(besideW !== null ? { width: besideW } : null) } : top ? { ...styles.fsLines, ...styles.fsLinesTop, top: `${(topAt * 100).toFixed(1)}%` } : styles.fsLines),
                // a line with a portrait gets the wider band (PORTRAIT_BAND_W), so the face doesn't squeeze the words
                ...(!activeWidget && !lineAside && linePortrait ? { left: `${((1 - PORTRAIT_BAND_W) * 50).toFixed(1)}%`, right: `${((1 - PORTRAIT_BAND_W) * 50).toFixed(1)}%` } : null),
                ...(!activeWidget && !lineAside && top && topShift ? { left: `${(topShift.x0 * 100).toFixed(1)}%`, right: `${((1 - topShift.x1) * 100).toFixed(1)}%` } : null),
                ...(!activeWidget && lineAside ? { left: `${(lineAside.x0 * 100).toFixed(1)}%`, right: `${((1 - lineAside.x1) * 100).toFixed(1)}%` } : null),
                // a show_closeup picture (z 500) never hides the line that comes with it
                ...(closeupImage ? { zIndex: 510 } : {}) }} data-lines-over-closeup={closeupImage ? '' : undefined}>{messageBlock}</div>); })()}
        </div>
        {revealBanner(bannerPlace)}
        {overlays}
        {secretToastEl}
      </div>
    );
  }

  return (
    <div style={{
      ...styles.container,
      ...(devPanelOpen ? { flexDirection: 'row' as const, alignItems: 'stretch', paddingTop: 0, height: '100vh', overflow: 'hidden' as const } : {}),
    }}>
      {/* Game column */}
      <div style={devPanelOpen ? { flex: 1, display: 'flex', flexDirection: 'column' as const, alignItems: 'center', paddingTop: '8px', overflowY: 'auto' as const } : { width: '100%', display: 'contents' }}>
      {/* Minimal title bar */}
      <div style={styles.titleBar}>
        {titleLeft}
        {titleRight}
      </div>

      {/* Game viewport with HUD overlays */}
      {viewport}

      {/* Inventory + text feedback below viewport */}
      <div style={{ width: '960px', backgroundColor: '#0d0d0a' }}>
        {/* Inventory toggle tab */}
        <div style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '0 4px',
          borderTop: '1px solid #2a2018',
        }}>
          <button
            style={{
              ...styles.inventoryTab,
              color: inventoryOpen ? '#c0a030' : '#5a4a30',
            }}
            onClick={() => setInventoryOpen((o) => !o)}
            onMouseEnter={(e) => {
              (e.target as HTMLElement).style.color = '#c0a030';
            }}
            onMouseLeave={(e) => {
              if (!inventoryOpen) (e.target as HTMLElement).style.color = '#5a4a30';
            }}
          >
            {inventoryOpen ? '▾' : '▸'} Items
            {inventory.length > 0 ? ` (${inventory.length})` : ''}
          </button>
        </div>
        {/* Collapsible inventory tray */}
        <div
          style={{
            overflow: 'hidden',
            maxHeight: inventoryOpen ? '220px' : '0', // room for the items to wrap onto several rows
            transition: 'max-height 0.3s ease',
            backgroundColor: '#0d0d0a',
            borderBottom: inventoryOpen ? '1px solid rgba(42, 32, 24, 0.4)' : 'none',
          }}
        >
          {inventoryPanel}
        </div>
        {messageBlock}
        {journalOn && (
          <div style={{ display: 'flex', justifyContent: 'flex-end', padding: '2px 4px 4px' }}>
            <button data-journal-open style={{ ...styles.chromeButton, padding: '2px 10px', fontSize: '11px' }} onClick={() => setJournalOpen(true)}>
              Journal (J)
            </button>
          </div>
        )}
      </div>

      {overlays}
      {secretToastEl}

      {/* Close game column wrapper */}
      </div>

      {/* Dev panel */}
      {devPanelOpen && (
        <DevPanel
          engine={engine}
          adventure={adventure}
          onViewChange={handleDevViewChange}
          onHighlightObject={handleDevHighlight}
          onCharacterOverride={handleDevCharOverride}
          bump={bump}
        />
      )}
    </div>
  );
}

/** The visual_cue fade_to_black's black, its opacity set every animation frame from the time since it began
 *  (fadeOpacityAt). It swallows clicks while it is up. */
function FadeToBlack({ fade, startedAt }: { fade: ScreenFade; startedAt: number }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let raf = 0;
    const tick = () => {
      const el = ref.current;
      if (el) el.style.opacity = String(fadeOpacityAt(fade, performance.now() - startedAt));
      raf = requestAnimationFrame(tick);
    };
    tick();
    return () => cancelAnimationFrame(raf);
  }, [fade, startedAt]);
  const stop = (e: React.SyntheticEvent) => { e.preventDefault(); e.stopPropagation(); };
  return (
    <div ref={ref} data-fade-to-black aria-hidden style={{ position: 'absolute', inset: 0, zIndex: 30, background: '#000',
      opacity: fadeOpacityAt(fade, performance.now() - startedAt) }}
      onMouseDown={stop} onClick={stop} onContextMenu={stop} />
  );
}
