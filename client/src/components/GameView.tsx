import { exitArrow, exitHintPlace, exitHintOverName } from '../exitHint';
import { stagedMoment } from '../staged';
import { chooseLabelSpot, heroHeadRect, type Rect as LabelRect } from '../hoverLabel';
import type { FigureBox } from '../subtitleBand';
import { useState, useEffect, useRef, useCallback, type CSSProperties } from 'react';
import type { AdventureEngine } from '../engine/AdventureEngine';
import { exitIsThing, hoverName, hoverable, revealMarkers } from '../engine/hotspotReveal';
import { resolveAsset } from '../engine/assetResolver';
import type { CharacterPlacement, AdventureObject } from '../engine/types';
import { depthScaleAt } from '../engine/walkable';
import { pickSize } from '../engine/sizes';
import { keptSheets } from '../heroSheets';
import { AmbientCanvas } from './AmbientCanvas';
import { boxClipPath, maskBox } from '../engine/foregroundLight';
import { ParticleCanvas } from './ParticleCanvas';
import { CharacterSprite } from './CharacterSprite';
import { CctvFeed, ScreenFeedEl } from './CctvFeed';
import { SpriteObject, markViewEntered } from './SpriteObject';
import { ObjectRunner } from './ObjectRunner';
import { ObjectLineEl } from './ObjectLineEl';
import { fractionAtX } from '../engine/lines';
import { PixelGrid, pixelGridOf } from '../pixelArt';
import { VERB_CURSORS, useCursors } from '../cursors';
import { useItemCursor } from '../itemCursor';
import { roomFadeSeconds } from '../quickExit';
import { neighbourBackgrounds, pictureReady } from '../roomFade';
import { grainOf, withGrain, SpriteGrainDefs } from '../spriteGrain';
import { newLongPress, pressEnd, pressFire, pressMove, pressStart, swallow, LONG_PRESS_MS } from '../longPress';
import { selfPoolFor } from '../heroClick';
import { heroClickTarget, heroOwnsClick, onHeroPixels, preloadHeroSheet } from '../heroHit';
import { heroPoseFade, lastFrameOf, poseFadeInDelay, poseFadeRunning } from '../poseFade';
import { lastPointerWasTouch, notePointer, plainWayOut, touchExitBoxes, touchExitMarker, type Rect } from '../touchExits';

/** hoveredObject while the mouse is on the hero where a click answers as him (`selfAnswers`): his name shows. */
const HERO_HOVER = '@hero';   // no object id starts with @: data-hover-name reads it

/** A touch screen with no mouse (a tablet, a phone): the verb chip always shows, "Auto" included, so a tap can change
 *  the verb (with a mouse, the auto verb has no chip: a right-click changes it). */
const TOUCH_SCREEN = typeof window !== 'undefined' && !!window.matchMedia?.('(hover: none) and (pointer: coarse)').matches;

export { VERB_CURSORS };

interface GameViewProps {
  engine: AdventureEngine;
  activeVerb: string;
  selectedItem: string | null;
  debugMode: boolean;
  walkthroughHighlights?: string[];
  onObjectClick: (objectId: string) => void;
  /** Click on no object; `point` is in 960x720 authoring space. */
  onEmptyClick?: (point: { x: number; y: number }) => void;
  /** A double-click on a thing (setting.quick_exit: a way out is left at once). The two clicks have already gone to
   *  onObjectClick. */
  onObjectDoubleClick?: (objectId: string) => void;
  /** Right-click in the picture, or a click on the verb chip: the next verb (with an item in hand, put it away). */
  onCycleVerb?: () => void;
  /** sprite.frame_sounds: a sound (a setting.sounds key or a file) as its frame shows. */
  onFrameSound?: (sound: string) => void;
  /** Every click's position in 960x720 space, reported before the object/empty handlers run. */
  onClickPoint?: (point: { x: number; y: number }) => void;
  /** Where the pointer is over the picture, in the adventure's 960x720 space (co-op cursors). */
  /** co-op: where the pointer is, and the thing under it (its hotspot's object id), for the other players' screens */
  onPointerWorld?: (point: { x: number; y: number }, obj?: string, key?: number) => void;
  /** Drawn over the picture in the same 960x720 space (co-op: the other players' cursors). */
  overlay?: React.ReactNode;
  /** While walking: position, facing and sprite set that override the engine's placement. */
  characterPose?: Partial<CharacterPlacement> | null;
  /** Getting out of a hiding pose (object.exit_steps): the pose sprite object drawn in the hero's place right now. */
  heroStandIn?: AdventureObject | null;
  /** False: the next room change appears at once, without the fade from black (a cinematic cutting straight into play). */
  fadeRooms?: boolean;
  /** How far down the current-verb label sits (picture px). Full-screen play puts it under the ☰ button. Default 6. */
  labelTop?: number;
  /** How many screen px one picture px is (full-screen play's stage scale; 1 framed). The labels drawn in the picture
   *  (the hover name, the exit pill, the verb chip) keep at least about 12 screen px on a short stage: at 844x390 the
   *  picture is drawn at 0.72 and their 13 px came out about 9 (Follow the Water's first-room panel, round 2). */
  uiScale?: number;
  /** Screen px from the picture's right edge for the verb label (default 8). */
  labelRight?: number;
  /** "Show me what I can click" (setting.hotspot_reveal): while true, every clickable thing gets a soft marker. */
  reveal?: boolean;
  /** A scripted walk (a traverse) under way: the hover name and exit hint stand back as for a pose (staged.ts). */
  scriptedWalk?: boolean;
  /** Hide the verb label while an item is selected (full screen shows "Using X" instead). */
  hideItemLabel?: boolean;
  /** No verb or item chip at all (a locked moment, an ending, a dip to black): nothing to click. The hover name and
   *  the exit hint stand back too. */
  hideVerbLabel?: boolean;
  /** The hero's figure on the stage (fractions), for labels that keep off him (the exit hint). */
  heroBox?: FigureBox | null;
  /** Told whether the exit hint shown now runs into the bottom-right corner, where the player writes the room's name
   *  (it hides the name meanwhile: exitHintOverName). */
  onExitHintOverName?: (over: boolean) => void;
  /** Draw the room's name at the bottom right (default). The player draws it itself, beside the hint button and outside any camera move, so it passes false. */
  showRoomName?: boolean;
}

const preloadedSprites = new Map<string, HTMLImageElement>();   // kept alive so the browser keeps them decoded
function preloadViewSprites(engine: AdventureEngine, viewId: string) {
  const sc = engine.getAdventure();
  const view = sc.views.find((v) => v.id === viewId);
  for (const id of view?.objects ?? []) {
    const sp = sc.objects.find((o) => o.id === id)?.sprite;
    for (const f of [sp?.file, sp?.talk?.file]) {
      if (!f) continue;
      const url = resolveAsset(sc.metadata.id, f);
      if (preloadedSprites.has(url)) continue;
      const img = new Image(); img.src = url; img.decode?.().catch(() => {});
      preloadedSprites.set(url, img);
    }
  }
  // the pictures of the rooms one door away, fetched and decoded ahead, so a room change has its picture at once
  for (const f of neighbourBackgrounds(sc, viewId)) {
    const url = resolveAsset(sc.metadata.id, f);
    if (preloadedSprites.has(url)) continue;
    const img = new Image(); img.src = url; img.decode?.().catch(() => {});
    preloadedSprites.set(url, img);
  }
}

/** z-index in the walking depth layer: things whose base is lower on screen are drawn in front. */
/** prefers-reduced-motion: move_object runs jump to their end (the engine has already put the object there). */
const reducedMotion = () => {
  try { return !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches; } catch { return false; }
};
const depthZ = (baseY720: number) => 10 + 2 * Math.round(Math.max(0, Math.min(720, baseY720)) * (540 / 720));
/** Above every sorted sprite (depthZ tops out near 1090), below objects with layer "front". */
const CHAR_FRONT_Z = 1500;
const OBJ_FRONT_Z = 1600;
/** view.foreground masks without a baseline: in front of the hero (even draw_order "front"), behind layer "front" objects. */
const FOREGROUND_Z = 1550;

const VIEW_WIDTH = 960;
const VIEW_HEIGHT = 540;
const COORD_SPACE_W = 960;
const COORD_SPACE_H = 720;
const SCALE_X = VIEW_WIDTH / COORD_SPACE_W;
const SCALE_Y = VIEW_HEIGHT / COORD_SPACE_H;

const styles: Record<string, CSSProperties> = {
  viewport: {
    position: 'relative',
    width: `${VIEW_WIDTH}px`,
    height: `${VIEW_HEIGHT}px`,
    overflow: 'hidden',
    margin: '0 auto',
    border: '2px solid #2a2018',
    borderRadius: '2px',
    // a held finger is the right-click (longPress.ts): no text selection or image callout under it
    WebkitTouchCallout: 'none',
    WebkitUserSelect: 'none',
    userSelect: 'none',
  } as CSSProperties,
  objectLabel: {
    position: 'absolute',
    bottom: '-18px',
    left: '50%',
    transform: 'translateX(-50%)',
    fontSize: '11px',
    fontFamily: '"Georgia", serif',
    color: '#e0d0a0',
    whiteSpace: 'nowrap',
    pointerEvents: 'none',
    textShadow: '0 1px 3px rgba(0,0,0,0.9)',
  },
};

function objectHotspotStyle(
  x: number,
  y: number,
  w: number,
  h: number,
  hovered: boolean,
  cursor: string,
  isNav: boolean,
  debugMode: boolean,
): CSSProperties {
  const base: CSSProperties = {
    position: 'absolute',
    left: `${x * SCALE_X}px`,
    top: `${y * SCALE_Y}px`,
    width: `${w * SCALE_X}px`,
    height: `${h * SCALE_Y}px`,
    backgroundColor: 'transparent',
    opacity: 1,
    border: '2px solid transparent',
    borderRadius: '2px',
    cursor,
    transition: 'border-color 0.15s ease',
    boxSizing: 'border-box',
    outline: 'none',
  };
  if (debugMode) {
    base.border = `2px solid ${isNav ? 'rgba(220,50,50,0.7)' : 'rgba(192,160,48,0.4)'}`;
    base.backgroundColor = isNav ? 'rgba(220,50,50,0.06)' : 'rgba(192,160,48,0.06)';
  }
  if (hovered && debugMode) {
    base.border = `2px solid ${isNav ? '#4a90d9' : '#c0a030'}`;
  }
  return base;
}

const ANIMATION_KEYFRAMES = `
@keyframes glint-flash {
  0%, 100% { opacity: 0; transform: scale(0.3) rotate(0deg); }
  8% { opacity: 1; transform: scale(1) rotate(15deg); }
  12% { opacity: 0.6; transform: scale(0.8) rotate(20deg); }
  16% { opacity: 0; transform: scale(0.3) rotate(25deg); }
  30% { opacity: 0; }
  34% { opacity: 0.5; transform: scale(0.6) rotate(-10deg); }
  37% { opacity: 0; transform: scale(0.3) rotate(-5deg); }
}
@keyframes screen-glow {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.7; }
}
@keyframes room-fade-in {
  0% { opacity: 1; }
  100% { opacity: 0; }
}
@keyframes wt-ring-pulse {
  0%, 100% { transform: translate(-50%, -50%) scale(1); opacity: 0.9; }
  50% { transform: translate(-50%, -50%) scale(1.15); opacity: 0.6; }
}
@keyframes ae-verb-chip {
  0% { transform: scale(1.35); box-shadow: 0 0 14px 4px rgba(240, 200, 90, 0.75); }
  100% { transform: scale(1); box-shadow: 0 0 0 0 rgba(240, 200, 90, 0); }
}
@keyframes ae-reveal-in {
  0% { opacity: 0; transform: translate(-50%, -50%) scale(0.4); }
  100% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
}
@keyframes ae-touch-exit {
  0%, 100% { opacity: 0.72; }
  50% { opacity: 1; }
}
@keyframes wt-arrow-bob {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-6px); }
}
`;

let stylesInjected = false;
function injectAnimationStyles() {
  if (stylesInjected) return;
  stylesInjected = true;
  const el = document.createElement('style');
  el.textContent = ANIMATION_KEYFRAMES;
  document.head.appendChild(el);
}


export function GameView({
  engine,
  activeVerb,
  selectedItem,
  debugMode,
  walkthroughHighlights,
  onObjectClick,
  onEmptyClick,
  onObjectDoubleClick,
  onCycleVerb,
  onFrameSound,
  onClickPoint,
  onPointerWorld,
  overlay,
  characterPose,
  heroStandIn = null,
  fadeRooms = true,
  labelTop = 6,
  labelRight = 8,
  uiScale = 1,
  hideItemLabel = false,
  hideVerbLabel = false,
  heroBox,
  onExitHintOverName,
  showRoomName = true,
  reveal = false,
  scriptedWalk = false,
}: GameViewProps) {
  const itemCursor = useItemCursor(engine, selectedItem);
  // a picture label's font size in picture px: its own size, or larger on a short stage so it reads at 12.5 screen px
  const labelPx = (px: number) => Math.max(px, Math.round((12.5 / (uiScale || 1)) * 10) / 10);
  const labelK = labelPx(13) / 13;
  const wornCursors = useCursors(); // the worn cursor set (cursorChoice.ts)
  const verbCursors = wornCursors.verbs;
  const [hoveredObject, setHoveredObject] = useState<string | null>(null);
  useEffect(() => { injectAnimationStyles(); }, []);

  const currentViewId = engine.getCurrentView().id;
  const enteredRef = useRef<string | null>(null);
  if (enteredRef.current !== currentViewId) { enteredRef.current = currentViewId; markViewEntered(); }
  // The room's fade up from black (roomFade.ts). Started in the render that shows the new room (never an effect a
  // frame later), held black until the new room's picture is decoded (bgReady), then faded up over its enter_fade.
  const [fadeView, setFadeView] = useState<string | null>(null);
  const [lastView, setLastView] = useState(currentViewId);
  if (lastView !== currentViewId) {
    setLastView(currentViewId);
    setFadeView(fadeRooms && roomFadeSeconds(engine.getCurrentView()) > 0 ? currentViewId : null);
  }
  const adventureId = engine.getAdventure().metadata.id;
  const bgFileNow = engine.getBackgroundFile();
  const bgUrl = bgFileNow ? resolveAsset(adventureId, bgFileNow) : null;
  const [bgReady, setBgReady] = useState<string | null>(null);   // the picture URL that is decoded and on screen
  const pictureIn = !bgUrl || bgReady === bgUrl;
  const fadingUp = fadeView === currentViewId && pictureIn;
  useEffect(() => {
    if (!fadingUp) return;
    const t = setTimeout(() => setFadeView(null), roomFadeSeconds(engine.getCurrentView()) * 1000);
    return () => clearTimeout(t);
  }, [fadingUp, currentViewId]); // eslint-disable-line react-hooks/exhaustive-deps
  const onBackground = useCallback((img: HTMLImageElement | null) => {
    if (!img) return;
    const url = img.getAttribute('src');
    pictureReady(img).then(() => setBgReady(url));
  }, []);

  const view = engine.getCurrentView();
  const shown = engine.getVisibleObjects();
  const objects = heroStandIn && !shown.some((o) => o.id === heroStandIn.id) ? [...shown, heroStandIn] : shown;
  const heroHidden = engine.isHiding() || !!heroStandIn;   // a pose in his place: he isn't drawn beside it
  // move_object: sprite objects running along a path (the engine already has them at the end); drawn by ObjectRunner
  const moves = reducedMotion() ? [] : engine.getObjectMoves();
  const running = new Set(moves.map((m) => m.object.id));
  const [, setMoveTick] = useState(0);
  const nextMoveEnd = moves.length ? Math.min(...moves.map((m) => m.startedAt + m.seconds * 1000)) : 0;
  useEffect(() => {
    if (!nextMoveEnd) return;
    const t = setTimeout(() => setMoveTick((n) => n + 1), Math.max(0, nextMoveEnd - Date.now()) + 20);
    return () => clearTimeout(t);
  }, [nextMoveEnd]);
  // sprite.fade_out: an object hidden while the player is in the room keeps drawing, fading, for that many seconds.
  const seenRef = useRef<{ view: string; objs: Map<string, (typeof objects)[number]> }>({ view: '', objs: new Map() });
  // pose figures change one at a time (poseFade.ts): when the figure leaving has faded away, and the poses shown last
  const figureClearRef = useRef(0);
  const posesWasRef = useRef<string[]>([]);
  const fadingRef = useRef<Map<string, { obj: (typeof objects)[number]; until: number; seconds: number; run: number }>>(new Map());
  const [, setFadeTick] = useState(0);
  {
    const now = performance.now();
    const visibleIds = new Set(objects.map((o) => o.id));
    if (seenRef.current.view !== currentViewId) fadingRef.current.clear();
    else for (const [id, o] of seenRef.current.objs) {
      if (!visibleIds.has(id) && o.sprite?.fade_out && !fadingRef.current.has(id) && !running.has(id)) {
        fadingRef.current.set(id, { obj: o, until: now + o.sprite.fade_out * 1000, seconds: o.sprite.fade_out, run: engine.getAnimationRun(id) });
        // a pose figure leaving: the next figure (a pose, or the hero) waits until it has gone (poseFade.ts)
        if (posesWasRef.current.includes(id)) figureClearRef.current = Math.max(figureClearRef.current, now + o.sprite.fade_out * 1000);
      }
    }
    for (const [id, f] of fadingRef.current) if (visibleIds.has(id) || f.until <= now) fadingRef.current.delete(id);
    seenRef.current = { view: currentViewId, objs: new Map(objects.filter((o) => o.sprite).map((o) => [o.id, o])) };
  }
  const fading = [...fadingRef.current.values()];
  // A touch screen: every plain way out (open to Move now, never deadly, not kept secret: touchExits.ts plainWayOut)
  // gets a bigger tap area, kept off every other clickable thing, and a faint marker at its edge. Nothing of this with
  // a mouse.
  const touchExits = (() => {
    if (!TOUCH_SCREEN) return [];
    const exits: { id: string; box: Rect }[] = [];
    const things: Rect[] = [];
    for (const o of objects) {
      if (!o.interactions?.length || running.has(o.id)) continue;
      if (o.sprite) {
        if (o.sprite.pass_through) continue;
        const w = o.sprite.frame_width * o.sprite.scale / SCALE_X, h = o.sprite.frame_height * o.sprite.scale / SCALE_Y;
        const pw = Math.max(w, o.sprite.hit_min ?? 0), ph = Math.max(h, o.sprite.hit_min ?? 0);
        things.push({ x: o.position.x - pw / 2, y: o.position.y - h / 2 - ph / 2, w: pw, h: ph });
        continue;
      }
      if (o.size.width < 4 || o.size.height < 4) continue;   // a placeholder (the hero's own object) takes no taps
      const box = { x: o.position.x, y: o.position.y, w: o.size.width, h: o.size.height };
      if (plainWayOut(o, engine.exitOpen(o.id))) exits.push({ id: o.id, box });
      else things.push(box);
    }
    return touchExitBoxes(exits, things);
  })();
  const nextFadeEnd = fading.length ? Math.min(...fading.map((f) => f.until)) : 0;
  useEffect(() => {
    if (!nextFadeEnd) return;
    const t = setTimeout(() => setFadeTick((n) => n + 1), Math.max(0, nextFadeEnd - performance.now()) + 20);
    return () => clearTimeout(t);
  }, [nextFadeEnd]);
  // Load every sprite sheet the room can show, hidden ones too, so one that appears later (a lid lifting, a door
  // opening) plays from its first frame instead of popping in after the download.
  useEffect(() => { preloadViewSprites(engine, currentViewId); }, [engine, currentViewId]);

  const bgColor = engine.getBackgroundColor();
  const bgFile = engine.getBackgroundFile();
  const cursor = selectedItem
    ? itemCursor
    : verbCursors[activeVerb] ?? 'default';

  // setting.hover_names: over a thing the player can click the cursor is lit (the same drawing with a light halo); an
  // item in hand keeps its own picture. The CSS cursor only shows for a mouse, so touch gets nothing.
  const litCursor = selectedItem ? itemCursor : wornCursors.lit[activeVerb] ?? cursor;
  const cursorFor = (obj: AdventureObject) => (hoverable(engine, obj) ? litCursor : cursor);
  // The name beside the cursor: one label, moved with the pointer without a render (a ref), filled from hoveredObject
  const hoverLabelRef = useRef<HTMLDivElement>(null);
  const hoverAt = useRef({ x: 0, y: 0 });
  const placeHoverLabel = () => {
    const el = hoverLabelRef.current;
    if (!el) return;
    const { x, y } = hoverAt.current;
    // right of and under the cursor; left of it near the right edge, over it near the bottom
    const left = x > 720;
    const put = (up: boolean, onLeft = left) => {
      el.style.left = `${Math.round(onLeft ? x - 12 : x + 18)}px`;
      el.style.top = `${Math.round(up ? y - 14 : y + 24)}px`;
      el.style.transform = `translate(${onLeft ? '-100%' : '0'}, ${up ? '-100%' : '0'})`;
    };
    const up = y > 470;
    put(up);
    // never under a line on screen (Blackmarsh's first-room panel, round 3: the roach's name tucked under the
    // caption while he talked to it): the other side of the cursor, else hidden while the line is up; and off another
    // thing's sprite where a spot is free (Follow the Water's first-room panel, round 3: the tin's name over the
    // machete's blade): over or under the cursor, then the other side of it (chooseLabelSpot)
    const subs = typeof document !== 'undefined' ? Array.from(document.querySelectorAll('[data-subtitle-style]'), (n) => n.getBoundingClientRect()) : [];
    const own = el.getAttribute('data-hover-name');
    const room = viewRef.current;
    const bounds = room?.getBoundingClientRect();
    const sprites = room ? Array.from(room.querySelectorAll('[data-frame][data-object-id]'))
      .filter((n) => n.getAttribute('data-object-id') !== own).map((n) => n.getBoundingClientRect()).filter((r) => r.width > 0 && r.height > 0) : [];
    // and off the hero's face (heroHeadRect), unless the name is his own
    const heroEl = room?.querySelector('[data-character]');
    const faces: LabelRect[] = [];
    const heroBox = heroEl && (!own || engine.getCharacterPlacement()?.object_id !== own) ? heroHeadRect(heroEl.getBoundingClientRect()) : null;
    if (heroBox) faces.push(heroBox);
    // and off a pose drawn in his place (its fade out too, after isPosing() has let go: Tilly's polish lead, round 8)
    if (room) for (const id of engine.getHeroPoseObjects()) {
      if (id === own) continue;
      const sel = CSS.escape(id);   // a pose is a pass-through sprite (data-sprite-object); a clickable one has data-object-id
      const n = room.querySelector(`[data-frame][data-sprite-object="${sel}"], [data-frame][data-object-id="${sel}"]`);
      const r = n?.getBoundingClientRect();
      const head = r && r.width > 0 && r.height > 0 ? heroHeadRect(r) : null;
      if (head) faces.push(head);
    }
    // a view's hover_clear boxes (960x720), painted details the name keeps off as it keeps off sprites
    if (bounds) for (const [bx, by, bw, bh] of engine.getCurrentView().hover_clear ?? []) {
      const sx = bounds.width / 960, sy = bounds.height / 720;
      sprites.push({ left: bounds.left + bx * sx, top: bounds.top + by * sy, right: bounds.left + (bx + bw) * sx, bottom: bounds.top + (by + bh) * sy } as DOMRect);
    }
    if (!subs.length && !sprites.length && !faces.length) { el.style.visibility = 'visible'; return; }
    const tries: { up: boolean; left: boolean }[] = [{ up, left }, { up: !up, left }];
    // the other side of the cursor too, where the label still fits in the room (for a sprite only; a line flips up/down)
    if ((sprites.length || faces.length) && x > 160 && x < 800) tries.push({ up, left: !left }, { up: !up, left: !left });
    const rects = tries.map((t) => { put(t.up, t.left); return el.getBoundingClientRect(); });
    const inRoom = (r: DOMRect) => !bounds || (r.left >= bounds.left && r.right <= bounds.right && r.top >= bounds.top && r.bottom <= bounds.bottom);
    const pick = chooseLabelSpot(rects.map((r, i) => (i < 2 || inRoom(r) ? r : { left: 0, top: 0, right: 1e6, bottom: 1e6 })), subs, sprites, faces);
    const at = tries[Math.max(0, pick)];
    put(at.up, at.left);
    el.style.visibility = pick < 0 ? 'hidden' : 'visible';
  };
  // a line can come up while the mouse rests: the label is placed again after every render
  useEffect(() => { placeHoverLabel(); });
  // the hero's sheet read for its pixels before the mouse reaches him (heroHit.ts; once per sheet)
  useEffect(() => { preloadHeroSheet(engine, adventureId); });
  /** The room's thing under a screen point if the hero weren't drawn there: the first element under it that takes
   *  clicks and isn't part of him, if it is a thing of this view (a hotspot, a sprite, a hit pad). */
  const thingBehindHero = (x: number, y: number): string | null => {
    const view = viewRef.current;
    if (!view || typeof document.elementsFromPoint !== 'function') return null;
    for (const n of document.elementsFromPoint(x, y)) {
      if (!view.contains(n)) return null;   // past the room (the HUD, the page): nothing behind him
      if ((n as HTMLElement).closest('[data-character]')) continue;
      const t = (n as HTMLElement).closest('[data-object-id], [data-object-hit-pad]');
      if (!t || !view.contains(t)) return null;   // the floor or the painting: nothing behind him
      return t.getAttribute('data-object-id') ?? t.getAttribute('data-object-hit-pad');
    }
    return null;
  };
  /** Is this picture point (960x540) on the hero's drawn pixels, over `objectId`, where a click answers as him?
   *  heroHit.ts `heroOwnsClick`, the test the click asks too. */
  const overSelf = (at: { x: number; y: number }, objectId: string): boolean => {
    const verb = activeVerb === 'auto' ? engine.smartVerb(objectId) : activeVerb;   // the verb the click would run
    return heroOwnsClick(engine, adventureId, verb, objectId, selectedItem, { x: at.x, y: (at.y * 720) / 540 });
  };
  const overThing = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.pointerType !== 'mouse') return;   // a finger has no hover: nothing on touch
    const r = e.currentTarget.getBoundingClientRect();
    if (r.width && r.height) hoverAt.current = { x: ((e.clientX - r.left) / r.width) * 960, y: ((e.clientY - r.top) / r.height) * 540 };
    placeHoverLabel();
    const el = (e.target as HTMLElement).closest?.('[data-object-id], [data-object-hit-pad]');
    // over the hero: the thing behind him is what a click there reaches (heroClick), so its name shows
    const overHero = !el && !!(e.target as HTMLElement).closest?.('[data-character]');
    const world = { x: hoverAt.current.x, y: (hoverAt.current.y * 720) / 540 };
    let id = el?.getAttribute('data-object-id') ?? el?.getAttribute('data-object-hit-pad') ?? (overHero ? thingBehindHero(e.clientX, e.clientY) : null);
    // a hero whose placement names an object takes clicks himself: the name is whoever heroClick gives the click to
    // (heroHit.ts heroClickTarget: his drawn pixels, the thing behind him, a puzzle target), so hover and click agree
    // (Follow the Water's first-room panel round 3: "The Cub" over Nell with the lighter, and her "Out of fuel…")
    if (overHero && charClickable && placement?.object_id) {
      const to = heroClickTarget(engine, adventureId, placement.object_id, id, selectedItem ?? null, world);
      id = to === 'hero' ? placement.object_id : to;
      setHoveredObject((was) => (was === id ? was : id));
      return;
    }
    // ...unless a click there answers as him (a view's `fallbacks.self`, on his drawn pixels, the thing not drawn in
    // front of him: heroHit.ts, as the click asks it): then he is what the name says (Halfmoon's first-room panel
    // round 2: "Table" over Amos's coat; round 3: never the cat's dish beside his legs). Over bare floor, nothing.
    if (id && overSelf(hoverAt.current, id)) id = HERO_HOVER;
    // over bare floor on his drawn pixels, where an empty click answers as him (a `self` pool for the verb or the
    // held item: AdventurePlayer's empty click), his name shows too
    else if (!id && !charClickable && placement && onHeroPixels(engine, adventureId, world)
      && selfPoolFor(engine.getAdventure(), engine.getCurrentView(), activeVerb === 'auto' ? 'look' : activeVerb, selectedItem)) id = HERO_HOVER;
    setHoveredObject((was) => (was === id ? was : id));
  };
  const hoverText = hoveredObject === HERO_HOVER
    ? (engine.getAdventure().setting.hover_names === false ? null : engine.getAdventure().character?.name?.trim() || null)
    : hoverName(engine, hoveredObject);
  // a way out with setting.exit_hints names the room it leads to instead (the hint below); a way out that is also a
  // thing you talk at or use items on (a cell door) keeps its own name too (exitIsThing)
  const exitHinted = !!hoveredObject && !!engine.getAdventure().setting.exit_hints && !selectedItem && !!engine.exitHint(hoveredObject)
    && !exitIsThing(objects.find((o) => o.id === hoveredObject));
  // setting.exit_hints: the label for the way out under the cursor ("↑ The Watch Room"), placed off the hero (exitHint.ts)
  const exitPill = (() => {
    // never while there is nothing to click (hideVerbLabel: a lock_input line, a dip to black, a widget, a death's hold),
    // as the hover name (the Marguerite's first-room round 4: "→ The Reef" rode the climb onto the ladder into the dip)
    if (!engine.getAdventure().setting.exit_hints || !hoveredObject || selectedItem || hideVerbLabel || stagedMoment(engine, scriptedWalk)) return null;
    const obj = objects.find((o) => o.id === hoveredObject);
    const name = obj ? engine.exitHint(obj.id) : null;
    if (!obj || !name) return null;
    const box = { x: obj.position.x * SCALE_X, y: obj.position.y * SCALE_Y, w: obj.size.width * SCALE_X, h: obj.size.height * SCALE_Y };
    const label = { w: (30 + name.length * 7) * labelK, h: 22 * labelK };
    return { name, box, label, arrow: exitArrow(box, 960, 540, 40, obj.exit_arrow), at: exitHintPlace(box, label, heroBox ?? null) };
  })();
  const pillOverName = !!exitPill && exitHintOverName(exitPill.at, exitPill.label);
  useEffect(() => { onExitHintOverName?.(pillOverName); }, [pillOverName, onExitHintOverName]);
  useEffect(() => { placeHoverLabel(); });

  const cursorLabel = selectedItem
    ? `Use ${engine.getInventory().find((it) => it.id === selectedItem)?.name ?? selectedItem} on...`
    : activeVerb === 'auto' ? (TOUCH_SCREEN ? 'Auto' : '') : activeVerb.charAt(0).toUpperCase() + activeVerb.slice(1);

  // co-op: the pointer is followed on the whole page, so the other players still see this cursor while an overlay
  // covers the room (a line that locks input, a close-up, the HUD), with the thing under it found through the overlay
  const viewRef = useRef<HTMLDivElement>(null);
  const tapRef = useRef<{ x: number; y: number } | null>(null);   // the last click's point (960x720)
  const heroLightRef = useRef<{ x: number; y: number } | null>(null);
  const pointerRef = useRef(onPointerWorld);
  pointerRef.current = onPointerWorld;
  const following = !!onPointerWorld;
  useEffect(() => {
    if (!following) return;
    const move = (e: PointerEvent) => {
      const el = viewRef.current;
      const cb = pointerRef.current;
      if (!el || !cb) return;
      const r = el.getBoundingClientRect();
      if (!r.width || !r.height) return;
      const top = document.elementFromPoint(e.clientX, e.clientY);
      // over a keypad key: which one (the others see it ringed in this player's colour)
      const keyEl = top?.closest('[data-key-index]');
      const key = keyEl ? Number(keyEl.getAttribute('data-key-index')) : undefined;
      if (key === undefined && (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)) return;
      // the thing under the pointer, only when nothing but the room (or the clear input lock over it) is on top:
      // a panel over the room (a keypad, a close-up, a menu) is not a click on what is behind it
      const onRoom = !!top && (el.contains(top) || !!top.closest('[data-input-locked]'));
      const hit = onRoom ? document.elementsFromPoint(e.clientX, e.clientY).find((n) => el.contains(n) && n.closest('[data-object-id]')) : undefined;
      cb({ x: ((e.clientX - r.left) / r.width) * COORD_SPACE_W, y: ((e.clientY - r.top) / r.height) * COORD_SPACE_H },
        hit?.closest('[data-object-id]')?.getAttribute('data-object-id') ?? undefined, Number.isInteger(key) ? key : undefined);
    };
    window.addEventListener('pointermove', move, { passive: true });
    return () => window.removeEventListener('pointermove', move);
  }, [following]);

  const toWorld = (e: React.MouseEvent<HTMLDivElement>) => {
    const r = e.currentTarget.getBoundingClientRect();
    return {
      x: ((e.clientX - r.left) / r.width) * COORD_SPACE_W,
      y: ((e.clientY - r.top) / r.height) * COORD_SPACE_H,
    };
  };

  const handleViewportClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const target = e.target as HTMLElement;
    const isObject = target.closest('[data-object-hotspot]');
    if (!isObject && onEmptyClick) {
      onEmptyClick(toWorld(e));
    }
  };

  // Walking views draw sprite objects and the character in one layer sorted by their base.
  const walkArea = engine.getWalkArea();
  const layered = !!walkArea;
  const basePlacement = engine.getCharacterPlacement();
  // A pose whose sprite fades in (`fade_in`) stands in for him as a cross-dissolve: he fades out over the same time
  // instead of popping off, and fades back in over its `fade_out` when it ends (Tilly up onto the toy chest and down
  // again, the independent panel's round 4: she popped from the floor onto the lid). Presentation only.
  // Since the panel's round 7 the change is one figure at a time, never two of him at once: he fades out, then the
  // pose fades in (its fade_in waits, poseFadeInDelay); the pose fades out, then he fades in (poseFade.ts).
  const posesShown = engine.getHeroPosesShown();
  // a pose's `also` objects (a painting with the thing the pose's figure replaces taken out) fade in with that figure,
  // after he has faded out, so what they hide never blinks off before the pose's own copy of it is there
  const poseAlsoShown = engine.getPoseAlsoShown();
  const poseShown = posesShown[0] ?? null;
  const poseFadeRef = useRef<{ pose: string | null; kind: 'out' | 'in' | null; start: number; ms: number; wait: number }>({ pose: null, kind: null, start: 0, ms: 0, wait: 0 });
  const nowMs = performance.now();
  if (poseShown !== poseFadeRef.current.pose) {
    const was = poseFadeRef.current.pose;
    const find = (id: string | null) => (id ? engine.getAdventure().objects.find((o) => o.id === id) : undefined);
    const ms = !was && poseShown ? (find(poseShown)?.sprite?.fade_in ?? 0) * 1000
      : was && !poseShown ? (find(was)?.sprite?.fade_out ?? 0) * 1000 : 0;
    const kind = ms > 0 && !reducedMotion() ? (poseShown ? 'out' : 'in') : null;
    // he is gone once his fade out ends; coming back, he waits for the pose's own fade out
    if (kind === 'out') figureClearRef.current = Math.max(figureClearRef.current, nowMs + ms);
    const wait = kind === 'in' ? Math.max(0, figureClearRef.current - nowMs) : 0;
    poseFadeRef.current = { pose: poseShown, kind, start: nowMs, ms, wait };
  }
  if (reducedMotion()) figureClearRef.current = 0;
  const poseFade = poseFadeRef.current;
  const heroFade = heroPoseFade(poseFade.kind, nowMs, poseFade.start, poseFade.ms, poseFade.wait);
  const [, setPoseFadeTick] = useState(0);
  const poseFadeLive = poseFadeRunning(poseFade.kind, nowMs, poseFade.start, poseFade.ms, poseFade.wait);
  useEffect(() => {
    if (!poseFadeLive) return undefined;
    const r = requestAnimationFrame(() => setPoseFadeTick((t) => t + 1));
    return () => cancelAnimationFrame(r);
  });
  posesWasRef.current = posesShown;
  const heroFadingOut = poseFade.kind === 'out' && heroFade !== undefined;
  const placement0 = basePlacement ? { ...basePlacement, ...(characterPose ?? {}) } : null;
  const placement = placement0 && heroFade !== undefined
    ? { ...placement0, opacity: Math.min(placement0.opacity ?? 1, heroFade) } : placement0;
  // the hero's feet on the lighting canvas, for a light that follows him (LightSource.follow, AmbientCanvas)
  heroLightRef.current = placement ? { x: placement.x * SCALE_X, y: placement.y * SCALE_Y } : null;
  const charConfig = engine.getAdventure().character;
  // Clicks pass through the character unless his placement names a real object.
  const charClickable = !!placement?.object_id && engine.getAdventure().objects.some((o) => o.id === placement.object_id);
  // a finger's tap on the hero where he stands in a way out's touch pad (he arrives on the doorway) is a tap on the way
  // out: he is never what a player taps on a doorway for (touchExits.ts). A mouse click on him is his own, as ever.
  const heroClick = (id: string, e?: React.MouseEvent) => {
    // A click on him where a thing of the room is behind him goes to that thing (a playtester, Dec 27 2026: at the
    // Falls Nell stood in front of the fruit, and every click on it was a click on her): he is what the player
    // clicks only where nothing else is under the cursor, or with an item he answers himself (heroWins, heroClick.ts)
    // Since the first-room panels' round 3 only his drawn pixels are him (heroHit.ts heroClickTarget, the hover's test
    // too): off them the click is the thing behind, or a click on the floor there; a puzzle target behind him wins.
    const behind = e ? thingBehindHero(e.clientX, e.clientY) : null;
    const r = viewRef.current?.getBoundingClientRect();
    const pt = e && r && r.width ? { x: ((e.clientX - r.left) / r.width) * COORD_SPACE_W, y: ((e.clientY - r.top) / r.height) * COORD_SPACE_H } : null;
    const to = heroClickTarget(engine, adventureId, id, behind, selectedItem ?? null, pt);
    if (to === null) { if (pt && onEmptyClick) onEmptyClick(pt); return; }
    if (to !== 'hero') { onObjectClick(to); return; }
    const at = tapRef.current;
    const pad = TOUCH_SCREEN && lastPointerWasTouch() && at
      ? touchExits.find(({ box }) => at.x >= box.x && at.x <= box.x + box.w && at.y >= box.y && at.y <= box.y + box.h) : undefined;
    onObjectClick(pad ? pad.id : id);
  };
  // view.sprite_filter (or the lighting variant's that holds now): the hero and every sprite lit like the room
  const roomFilter = engine.getSpriteFilter();
  // setting/view sprite_grain: paper grain on the hero and the object sprites (spriteGrain.tsx)
  const grain = grainOf(engine.getAdventure().setting, engine.getCurrentView());
  const characterEl = charConfig && placement ? (
    <CharacterSprite
      config={charConfig}
      placement={placement}
      rate={engine.getPoseSpeed()}
      adventureId={adventureId}
      scaleX={SCALE_X}
      scaleY={SCALE_Y}
      cursor={cursor}
      onObjectClick={charClickable ? heroClick : undefined}
      equippedOverlays={engine.getEquippedOverlays()}
      layerZ={layered ? (charConfig?.draw_order === 'front' ? CHAR_FRONT_Z : depthZ(placement.y)) : undefined}
      shadowZ={layered && charConfig?.draw_order === 'front' ? CHAR_FRONT_Z - 1 : undefined}
      depthScale={layered ? depthScaleAt(walkArea, placement.y, placement.x) : 1}
      roomFilter={withGrain(roomFilter === 'none' ? undefined : roomFilter, !!grain)}
      viewKey={currentViewId}
      showBox={debugMode}
    />
  ) : null;
  // While a pose stands in for him, his sheets stay painted (heroSheets.ts), so the frame he comes back in draws him.
  const keepSheets = heroHidden && charConfig && placement
    ? keptSheets(charConfig, (placement.scale ?? 1) * (layered ? depthScaleAt(walkArea, placement.y, placement.x) : 1)).map((k) => (
      <div key={`keep:${k.name}`} data-keep-sheet={k.name} aria-hidden style={{
        position: 'absolute', left: placement.x * SCALE_X, top: placement.y * SCALE_Y - 2, width: 1, height: 1,
        opacity: 0.004, pointerEvents: 'none', backgroundImage: `url(${resolveAsset(adventureId, k.file)})`,
        backgroundRepeat: 'no-repeat', backgroundSize: k.size, backgroundPosition: k.pos,
        imageRendering: k.pixelated ? 'pixelated' : 'auto',
      }} />
    )) : null;
  // `at`: a move_object run's current point (ObjectRunner); it takes no clicks on the way
  // sprite.scale_with_depth: sized like the hero by the floor's depth, relative to its authored spot
  const authored = (id: string) => engine.getAdventure().objects.find((o) => o.id === id)?.position;
  const pixelArt = !!engine.getAdventure().setting.pixel_art;
  const depthSprite = (obj: (typeof objects)[number], x: number, y: number, runSize = 1) => {
    const home = layered && obj.sprite?.scale_with_depth ? authored(obj.id) : undefined;
    if (!home && runSize === 1) return obj.sprite!;
    // a move_object run's own `size` (a boat growing as it nears) times the floor's depth, if it follows one
    const k = runSize * (home ? depthScaleAt(walkArea, y, x) / (depthScaleAt(walkArea, home.y, home.x) || 1) : 1);
    // Size and perspective (engine/sizes.ts): the nearest size the art exists at (`sizes`); in a pixel-art game
    // only those sizes, never in between
    const sp = obj.sprite!, pick = pickSize(sp, k, pixelArt);
    return { ...sp, file: pick.file, frame_width: pick.frame_width, frame_height: pick.frame_height, scale: pick.scale };
  };
  // a pose seen before plays faster (setting.pose_replay_speed): its frames keep step with its shorter steps
  const paced = (obj: (typeof objects)[number], sp: NonNullable<(typeof objects)[number]['sprite']>) => {
    const fast = engine.getPoseSpeed(obj.id);
    // a pose's copy of the hero's tether follows the same conditional points as his (polish round 5: at the boiler
    // room's air pocket the line cut straight across the water, its ledge points dropped)
    const t = sp.tether ? { ...sp, tether: engine.resolveTether(sp.tether) } : sp;
    return fast > 1 ? { ...t, frame_rate: t.frame_rate * fast } : t;
  };
  const spriteEl = (obj: (typeof objects)[number], fadingOut?: number, run?: number, at?: { x: number; y: number; opacity: number; size?: number }) => (
    <SpriteObject
      key={at ? `${obj.id}:running` : `${obj.id}:${run ?? engine.getAnimationRun(obj.id)}`}
      fadingOut={fadingOut}
      fadeDelay={!fadingOut && !at && (posesShown.includes(obj.id) || poseAlsoShown.includes(obj.id)) ? poseFadeInDelay(figureClearRef.current, performance.now()) : undefined}
      objectId={obj.id}
      sprite={paced(obj, depthSprite(obj, at?.x ?? obj.position.x, at?.y ?? obj.position.y, at?.size ?? 1))}
      shadow={obj.shadow}
      adventureId={adventureId}
      x={at?.x ?? obj.position.x}
      y={at?.y ?? obj.position.y}
      scaleX={SCALE_X}
      scaleY={SCALE_Y}
      cursor={at ? cursor : cursorFor(obj)}
      onClick={() => onObjectClick(obj.id)}
      glint={!at && obj.visual?.animation === 'glimmer'}
      passThrough={!!at || !!obj.sprite!.pass_through}
      opacity={at?.opacity}
      roomFilter={roomFilter}
      grain={!!grain}
      layerZ={layered ? (obj.layer === 'floor' ? 2 : obj.layer === 'front' ? OBJ_FRONT_Z : depthZ(at?.y ?? obj.position.y)) : undefined}
      fixedFrame={fadingOut && obj.sprite!.loop === false ? lastFrameOf(obj.sprite!) : engine.getSpriteFrame(obj)}
      once={at ? undefined : engine.getAnimationOnce(obj.id, obj.sprite!.frame_rate)}
      glow={engine.isGlowing(obj) ? obj.sprite!.glow : undefined}
      onFrameSound={obj.sprite!.frame_sounds ? onFrameSound : undefined}
    />
  );
  const runnerEls = moves.map((m) => (
    <ObjectRunner key={`run:${m.object.id}:${m.startedAt}`} move={m} draw={(x, y, opacity, size) => spriteEl(m.object, undefined, undefined, { x, y, opacity, size })} />
  ));

  // object.line: ropes and straps the engine draws; the one he is on (traverse.along) sinks under him
  const rider = engine.getLineRider();
  const lineEls = objects.filter((o) => o.line).map((o) => (
    <ObjectLineEl key={`line:${o.id}`} objectId={o.id} line={o.line!} scaleX={SCALE_X} scaleY={SCALE_Y} filter={roomFilter}
      zIndex={layered ? (o.layer === 'floor' ? 2 : o.layer === 'front' ? OBJ_FRONT_Z : depthZ(o.position.y)) - (o.sprite ? 1 : 0) : 3}
      load={rider === o.id && characterPose && placement ? fractionAtX(o.line!, placement.x) : undefined} />
  ));

  // view.foreground: the painting's own pixels inside each polygon, drawn again in front of sprites and the hero
  // and the room's ambient light again over each mask (the same light, clipped to it), so a lit or dusk room's
  // foreground is lit as the painting under it is, never a box of the unlit painting (the Marguerite, round 6)
  const roomLight = engine.getLighting(view);
  const foregroundEls = bgFile ? engine.getForeground().flatMap((m, i) => {
    const clip = `polygon(${m.polygon.map(([x, y]) => `${(x / 9.6).toFixed(3)}% ${(y / 7.2).toFixed(3)}%`).join(', ')})`;
    const z = layered ? (m.baseline !== undefined ? depthZ(m.baseline) + 1 : FOREGROUND_Z) : 7;
    const box = roomLight ? maskBox(m.polygon, VIEW_WIDTH, VIEW_HEIGHT) : null;
    return [
      <img key={`fg:${bgUrl}:${i}`} data-foreground={i} src={resolveAsset(adventureId, bgFile)} alt="" aria-hidden
        style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', objectFit: view.background_fit ?? 'cover',
          pointerEvents: 'none', clipPath: clip, zIndex: z }} />,
      // the light canvas covers only the mask's box and draws only the lights that reach it (none: no canvas)
      ...(roomLight && box ? [<AmbientCanvas key={`fglight:${bgUrl}:${i}`} lighting={roomLight} width={VIEW_WIDTH} height={VIEW_HEIGHT}
        heroRef={heroLightRef} box={box} clipPath={boxClipPath(m.polygon, box, VIEW_WIDTH, VIEW_HEIGHT)} zIndex={z} />] : []),
    ];
  }) : [];

  // Patrol units walking through this room (adventure.patrols), scaled by the floor's depth like the character.
  const patrolEls = engine.getPatrolSightings().filter((p) => p.sprite).map((p) => (
    <SpriteObject
      key={`patrol:${p.id}`}
      patrolId={p.id}
      passThrough
      opacity={p.opacity}
      sprite={{ ...p.sprite!, scale: p.sprite!.scale * (layered ? depthScaleAt(walkArea, p.y, p.x) : 1), flip: p.flip !== !!p.sprite!.flip }}
      shadow={p.shadow}
      roomFilter={roomFilter}
      grain={!!grain}
      adventureId={adventureId}
      x={p.x}
      y={p.y}
      scaleX={SCALE_X}
      scaleY={SCALE_Y}
      cursor={cursor}
      onClick={() => {}}
      layerZ={layered ? depthZ(p.y) : 5}
    />
  ));

  // a long press with a finger is the right-click (longPress.ts): fires once, then the browser's own contextmenu and
  // the click that ends the press are swallowed. A mouse or pen never starts one.
  const press = useRef(newLongPress());
  const pressTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const clearPress = () => { pressEnd(press.current); if (pressTimer.current) { clearTimeout(pressTimer.current); pressTimer.current = null; } };
  useEffect(() => clearPress, []);
  const handleContextMenu = (e: React.MouseEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (swallow(press.current, performance.now())) return;
    clearPress();
    if (onCycleVerb) onCycleVerb();
  };
  const onPressDown = (e: React.PointerEvent<HTMLDivElement>) => {
    notePointer(e.pointerType);   // a tap on a way out with a finger leaves by it (touchExits.ts)
    clearPress();
    if (!onCycleVerb || !pressStart(press.current, e.pointerType, e.clientX, e.clientY, performance.now())) return;
    pressTimer.current = setTimeout(() => { pressTimer.current = null; if (pressFire(press.current, performance.now())) onCycleVerb(); }, LONG_PRESS_MS + 10);
  };

  return (
    <PixelGrid.Provider value={pixelGridOf(engine.getAdventure().setting.pixel_art)}>
    <div
      ref={viewRef}
      data-game-view
      style={{
        ...styles.viewport,
        backgroundColor: bgColor,
        cursor,
      }}
      onClick={handleViewportClick}
      onClickCapture={(e) => { if (swallow(press.current, performance.now())) { e.stopPropagation(); e.preventDefault(); return; } tapRef.current = toWorld(e); onClickPoint?.(tapRef.current); }}
      onContextMenu={handleContextMenu}
      onPointerDown={onPressDown}
      onPointerUp={clearPress}
      onPointerCancel={clearPress}
      onDoubleClick={onObjectDoubleClick ? (e) => {
        const el = (e.target as HTMLElement).closest?.('[data-object-id], [data-object-hit-pad], [data-touch-exit]');
        const id = el?.getAttribute('data-object-id') ?? el?.getAttribute('data-object-hit-pad') ?? el?.getAttribute('data-touch-exit');
        if (id) onObjectDoubleClick(id);
      } : undefined}
      onPointerMove={(e) => { pressMove(press.current, e.clientX, e.clientY); overThing(e); }}
      onPointerLeave={() => setHoveredObject(null)}
    >
      {grain && <SpriteGrainDefs grain={grain} />}
      {/* Background image */}
      {/* a new img per picture (keyed by its URL): an img whose src changes keeps painting the old room until the
          new picture is decoded, which showed the last room through the fade (roomFade.ts) */}
      {bgFile && (
        <img
          key={`bg:${bgUrl}`}
          ref={onBackground}
          data-room-background
          src={resolveAsset(adventureId, bgFile)}
          alt=""
          onError={(e) => { (e.target as HTMLElement).style.display = 'none'; }}
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            objectFit: view.background_fit ?? 'cover',
            pointerEvents: 'none',
            zIndex: 0,
          }}
        />
      )}

      {/* A security feed (view.cctv): another room, live */}
      {view.cctv && <CctvFeed key={view.id} engine={engine} feed={view.cctv} />}

      {/* Painted monitors showing another room live (object.screen_feed) */}
      {objects.filter((o) => o.screen_feed && (o.screen_feed.power_on || engine.conditionsHold(o.screen_feed.when))).map((o) => (
        <ScreenFeedEl key={`feed:${view.id}:${o.id}`} engine={engine} feed={o.screen_feed!}
          box={{ x: o.position.x * SCALE_X, y: o.position.y * SCALE_Y, w: o.size.width * SCALE_X, h: o.size.height * SCALE_Y }} />
      ))}

      {/* Canvas-based ambient lighting */}
      <AmbientCanvas lighting={engine.getLighting(view)} width={VIEW_WIDTH} height={VIEW_HEIGHT} heroRef={heroLightRef} />

      {/* view.particles: shooting stars, twinkles, drifting motes, sparks, flashes ("back" behind sprites, "front" over them) */}
      {view.particles?.length ? (
        <ParticleCanvas key={`particles:${view.id}`} viewId={view.id} emitters={view.particles} active={engine.particlesActive(view)}
          pixelWidth={engine.getAdventure().setting.pixel_art?.width || null}
          backgroundUrl={bgFile ? resolveAsset(adventureId, bgFile) : null} backgroundFit={view.background_fit}
          zBack={1} zFront={8} />
      ) : null}

      {/* Character sprite (classic views); walking views draw it in the depth layer below */}
      {!layered && lineEls}
      {!layered && (!heroHidden || heroFadingOut) && characterEl}
      {keepSheets}
      {!layered && patrolEls}
      {!layered && foregroundEls}

      {/* Walking views: sprite objects + character, sorted by base. The layer itself takes no clicks. */}
      {layered && (
        <div style={{ position: 'absolute', inset: 0, zIndex: 4, pointerEvents: 'none' }}>
          {objects.filter((o) => o.sprite && !running.has(o.id)).map((o) => spriteEl(o))}
          {fading.map((f) => spriteEl(f.obj, f.seconds, f.run))}
          {runnerEls}
          {lineEls}
          {(!heroHidden || heroFadingOut) && characterEl}
          {patrolEls}
          {foregroundEls}
        </div>
      )}

      {/* The current verb: a gold word on a dark chip, so it reads on any painting; it pulses when the verb changes */}
      <div
        key={`verb:${activeVerb}`}
        style={{
          position: 'absolute',
          top: `${labelTop}px`,
          right: `${labelRight}px`,
          whiteSpace: 'nowrap',
          display: hideVerbLabel || (hideItemLabel && selectedItem) ? 'none' : cursorLabel ? undefined : 'none',
          fontSize: `${labelPx(14)}px`,
          fontFamily: '"Georgia", serif',
          letterSpacing: '0.5px',
          color: '#f0d27a',
          background: 'rgba(10, 8, 5, 0.72)',
          border: '1px solid rgba(217, 181, 74, 0.5)',
          borderRadius: '5px',
          padding: '2px 9px',
          textShadow: '0 1px 2px #000',
          zIndex: 10,
          // a click on the chip is one more way to change verb (with an item in hand: put it away), like a right-click
          pointerEvents: onCycleVerb ? 'auto' : 'none',
          cursor: onCycleVerb ? 'pointer' : undefined,
          animation: 'ae-verb-chip 0.9s ease-out',
          // the pulse grows down from its top edge: grown from its middle it rose into the ☰ button just above it
          transformOrigin: '50% 0',
        }}
        title={onCycleVerb ? 'Click, right-click, the mouse wheel or keys 1-4 change what you do' : undefined}
        onClick={onCycleVerb ? (e) => { e.stopPropagation(); onCycleVerb(); } : undefined}
        data-verb-label
      >
        {cursorLabel}
      </div>

      {/* setting.hotspot_reveal: while the player holds the key, a soft marker on every thing he can click */}
      {reveal && (
        <div data-hotspot-reveal aria-hidden style={{ position: 'absolute', inset: 0, zIndex: 18, pointerEvents: 'none' }}>
          {revealMarkers(engine).map((m) => (
            <div key={m.id} data-reveal-marker={m.id} data-reveal-exit={m.exit ? '' : undefined} style={{
              position: 'absolute', left: `${m.x * SCALE_X}px`, top: `${m.y * SCALE_Y}px`, transform: 'translate(-50%, -50%)',
              width: m.exit ? 22 : 14, height: m.exit ? 22 : 14, borderRadius: '50%',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              background: m.exit ? 'rgba(20, 30, 50, 0.72)' : 'radial-gradient(circle, rgba(255,236,170,0.95) 0%, rgba(240,200,90,0.85) 45%, rgba(240,200,90,0) 72%)',
              border: m.exit ? '1.5px solid rgba(150, 200, 255, 0.9)' : 'none',
              boxShadow: m.exit ? '0 0 8px rgba(120, 180, 255, 0.6)' : '0 0 10px 3px rgba(240, 200, 90, 0.45)',
              color: '#cfe4ff', fontSize: '13px', lineHeight: 1, fontFamily: 'sans-serif',
              animation: 'ae-reveal-in 0.25s ease-out',
            }}>{m.exit ? '\u2794' : null}</div>
          ))}
        </div>
      )}

      {/* The back bar (a view's back_label) is drawn by the player outside the camera moves: BackBar below */}

      {/* A touch screen: each way out's bigger tap area (first, so the things drawn after it at its depth win), and a
          faint chevron at its edge, since a finger has no hover to find it by (touchExits.ts) */}
      {touchExits.map(({ id, box }) => (
        <div key={`touch-exit:${id}`} data-object-hotspot data-touch-exit={id} onClick={() => onObjectClick(id)}
          style={{ position: 'absolute', left: `${box.x * SCALE_X}px`, top: `${box.y * SCALE_Y}px`, width: `${box.w * SCALE_X}px`,
            height: `${box.h * SCALE_Y}px`, zIndex: 1, background: debugMode ? 'rgba(80,160,255,0.12)' : 'transparent',
            outline: debugMode ? '1px dashed rgba(80,160,255,0.7)' : undefined }} />
      ))}
      {!hideVerbLabel && !stagedMoment(engine, scriptedWalk) && touchExits.map(({ id, box }) => {
        // the object's own exit_arrow points it (a stair on the right edge that goes up), else its place
        const m = touchExitMarker(box, objects.find((o) => o.id === id)?.exit_arrow);
        // a tap-sized marker on every screen: at least 30 CSS px across however small the picture is drawn (the
        // first-room panel on an 844x390 phone: 26 stage units drawn at 0.72 were a faint 19 px ring with a tiny glyph)
        const size = Math.max(26, Math.round(30 / (uiScale || 1)));
        // a way out inside the picture (a path into the distance, a doorway) points up above two thirds of the stage and
        // down below, as the desktop's exit hint does (exitHint.ts), not a dot that reads as a button
        const dir = m.dir ?? (m.y < 480 ? 'up' : 'down');
        const rot = dir === 'left' ? 180 : dir === 'up' ? -90 : dir === 'down' ? 90 : 0;
        return (
          <div key={`touch-exit-mark:${id}`} data-touch-exit-marker={id} data-touch-exit-dir={m.dir ?? 'none'} aria-hidden style={{
            position: 'absolute', left: `${m.x * SCALE_X}px`, top: `${m.y * SCALE_Y}px`, transform: 'translate(-50%, -50%)',
            width: size, height: size, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
            background: 'rgba(13,13,10,0.62)', border: `${Math.max(1, Math.round(size / 18))}px solid rgba(240,210,122,0.8)`,
            boxShadow: '0 1px 4px rgba(0,0,0,0.6)', boxSizing: 'border-box',
            pointerEvents: 'none', zIndex: 15, animation: 'ae-touch-exit 3.2s ease-in-out infinite',
          }}>
            <svg width={size * 0.56} height={size * 0.56} viewBox="0 0 10 10" style={{ transform: `rotate(${rot}deg)`, overflow: 'visible' }}>
              <path d="M3.5 1.5 L7 5 L3.5 8.5" fill="none" stroke="#f0d27a" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
        );
      })}

      {/* Object hotspots */}
      {!layered && fading.map((f) => spriteEl(f.obj, f.seconds, f.run))}
      {!layered && runnerEls}
      {objects.map((obj) => {
        if (obj.sprite) return layered || running.has(obj.id) ? null : spriteEl(obj);
        const isHovered = hoveredObject === obj.id;
        const isNav = obj.id.startsWith('nav_');
        const animation = obj.visual.animation;
        const hotspotStyle = objectHotspotStyle(
          obj.position.x,
          obj.position.y,
          obj.size.width,
          obj.size.height,
          isHovered,
          cursorFor(obj),
          isNav,
          debugMode,
        );
        // no painting yet (no background_file): draw each object as its own coloured, labelled box, so the room
        // is playable from the JSON alone while the art is being made
        if (!bgFile) {
          hotspotStyle.backgroundColor = obj.visual.color || 'rgba(217,181,74,0.18)';
          hotspotStyle.border = `2px solid ${isHovered ? '#f0d27a' : 'rgba(240,210,122,0.45)'}`;
          hotspotStyle.borderRadius = '8px';
          hotspotStyle.display = 'flex';
          hotspotStyle.alignItems = 'center';
          hotspotStyle.justifyContent = 'center';
        }
        const showGlint = animation === 'glimmer' && !isHovered;
        const showGlow = animation === 'pulse' && !isHovered;
        return (
          <div
            key={obj.id}
            data-object-hotspot
            data-object-id={obj.id}
            style={{
              ...hotspotStyle,
              zIndex: isNav ? 2 : 1,
              overflow: 'visible',
            }}
            onClick={() => onObjectClick(obj.id)}
          >
            {showGlint && (
              <div style={{ position: 'absolute', top: '30%', left: '40%', width: '0px', height: '0px', pointerEvents: 'none', animation: 'glint-flash 8s ease-in-out infinite' }}>
                <div style={{
                  position: 'absolute', top: '-6px', left: '-1px', width: '2px', height: '12px',
                  background: 'linear-gradient(180deg, transparent, rgba(255,255,255,0.95), transparent)',
                }} />
                <div style={{
                  position: 'absolute', top: '-1px', left: '-6px', width: '12px', height: '2px',
                  background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.95), transparent)',
                }} />
                <div style={{
                  position: 'absolute', top: '-4px', left: '-4px', width: '8px', height: '8px',
                  transform: 'rotate(45deg)',
                  background: 'radial-gradient(circle, rgba(255,255,255,1) 0%, rgba(200,230,255,0.7) 40%, transparent 70%)',
                }} />
                <div style={{
                  position: 'absolute', top: '-8px', left: '-8px', width: '16px', height: '16px',
                  borderRadius: '50%',
                  background: 'radial-gradient(circle, rgba(200,220,255,0.3) 0%, transparent 70%)',
                }} />
              </div>
            )}
            {showGlow && (
              <div
                style={{
                  position: 'absolute',
                  top: '50%',
                  left: '50%',
                  width: '6px',
                  height: '6px',
                  marginTop: '-3px',
                  marginLeft: '-3px',
                  borderRadius: '50%',
                  background: 'radial-gradient(circle, rgba(140,220,180,0.8) 0%, rgba(100,200,150,0.3) 40%, transparent 70%)',
                  boxShadow: '0 0 8px 4px rgba(100,200,150,0.2)',
                  animation: 'screen-glow 4s ease-in-out infinite',
                  pointerEvents: 'none',
                }}
              />
            )}
            {!bgFile && !debugMode && (
              <span data-placeholder-label style={{ pointerEvents: 'none', textAlign: 'center', padding: '2px 6px', fontFamily: 'Georgia, serif', fontSize: '13px', color: '#f4ead0', textShadow: '0 1px 3px #000', lineHeight: 1.2 }}>{obj.visual.label || obj.name}</span>
            )}
            {isHovered && debugMode && <div style={styles.objectLabel}>{obj.visual.label}</div>}
          </div>
        );
      })}

      {/* setting.hover_names: the name of the thing under the mouse, beside the cursor (never a hidden thing: hoverName) */}
      {hoverText && !exitHinted && !hideVerbLabel && !stagedMoment(engine, scriptedWalk) && !engine.getDialogue() && !engine.getActiveWidget() && (
        <div ref={hoverLabelRef} data-hover-name={hoveredObject ?? undefined} aria-hidden style={{
          position: 'absolute', left: 0, top: 0, padding: '2px 9px', borderRadius: 4, background: 'rgba(13,13,10,0.82)',
          border: '1px solid rgba(240,210,122,0.45)', color: '#f4ead0', fontFamily: 'Georgia, serif', fontSize: `${labelPx(13)}px`,
          whiteSpace: 'nowrap', pointerEvents: 'none', zIndex: 17, textShadow: '0 1px 2px #000',
        }}>{hoverText}</div>
      )}

      {/* setting.exit_hints: hovering a way out names the room it leads to */}
      {exitPill && (() => {
        const { name, label, arrow, at } = exitPill;
        return (
          <div data-exit-hint data-exit-arrow={arrow} style={{
            position: 'absolute', left: `${at.x + label.w / 2}px`, top: `${at.y}px`, transform: 'translate(-50%, 0)',
            padding: '3px 10px', borderRadius: 999, background: 'rgba(13,13,10,0.82)', border: '1px solid rgba(240,192,64,0.55)',
            color: '#f0d27a', fontFamily: 'Georgia, serif', fontSize: `${labelPx(13)}px`, whiteSpace: 'nowrap', pointerEvents: 'none', zIndex: 16,
            textShadow: '0 1px 2px #000',
          }}>{arrow} {name}</div>
        );
      })()}

      {/* Walkthrough highlight rings */}
      {walkthroughHighlights && walkthroughHighlights.length > 0 && objects
        .filter(obj => walkthroughHighlights.includes(obj.id))
        .map(obj => {
          const cx = (obj.position.x + obj.size.width / 2) * SCALE_X;
          const cy = (obj.position.y + obj.size.height / 2) * SCALE_Y;
          const radius = Math.max(obj.size.width * SCALE_X, obj.size.height * SCALE_Y) * 0.7;
          return (
            <div key={`wt-${obj.id}`} style={{ position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', pointerEvents: 'none', zIndex: 15 }}>
              <div style={{
                position: 'absolute',
                left: `${cx}px`,
                top: `${cy}px`,
                width: `${radius}px`,
                height: `${radius}px`,
                borderRadius: '50%',
                border: '3px solid rgba(255, 60, 60, 0.9)',
                boxShadow: '0 0 12px 4px rgba(255, 60, 60, 0.3), inset 0 0 8px 2px rgba(255, 60, 60, 0.1)',
                animation: 'wt-ring-pulse 1.5s ease-in-out infinite',
                pointerEvents: 'none',
              }} />
              <div style={{
                position: 'absolute',
                left: `${cx}px`,
                top: `${cy - radius / 2 - 18}px`,
                transform: 'translateX(-50%)',
                fontSize: '18px',
                lineHeight: '1',
                animation: 'wt-arrow-bob 1s ease-in-out infinite',
                pointerEvents: 'none',
                filter: 'drop-shadow(0 1px 3px rgba(0,0,0,0.8))',
              }}>
                <span style={{ color: 'rgba(255, 60, 60, 0.95)' }}>&#x25BC;</span>
              </div>
            </div>
          );
        })
      }

      {/* Room name label */}
      {view.name && showRoomName && (
        <div
          style={{
            position: 'absolute',
            bottom: '38px',   // clear of the round hint button below it
            right: '10px',
            fontSize: '11px',
            fontFamily: '"Georgia", serif',
            color: 'rgba(192, 160, 48, 0.5)',
            zIndex: 10,
            pointerEvents: 'none',
            letterSpacing: '1px',
            textShadow: '0 1px 4px rgba(0, 0, 0, 0.9)',
          }}
        >
          {view.name}
        </div>
      )}

      {/* Room transition overlay: black while the new room's picture decodes, then its fade up (roomFade.ts) */}
      {fadeView === currentViewId && (
        <div
          key={`room-fade:${currentViewId}:${fadingUp ? 'up' : 'hold'}`}
          data-room-fade={fadingUp ? 'up' : 'hold'}
          aria-hidden
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            width: '100%',
            height: '100%',
            backgroundColor: '#000',
            animation: fadingUp ? `room-fade-in ${roomFadeSeconds(view) * 1000}ms ease-out forwards` : undefined,
            pointerEvents: 'none',
            zIndex: 20,
          }}
        />
      )}
      {overlay}
    </div>
    </PixelGrid.Provider>
  );
}

/** A view's back bar ("Climb down", a view's `back_label`). The player draws it over the picture but outside the
 *  camera moves (enter_camera, camera_zoom, camera_drift), so it stays put at its size like the HUD while the picture
 *  is pushed in (round 18, Follow the Water: the canopy's breathing zoom scaled "Climb down" with the painting). */
export function BackBar({ label, onBack }: { label: string; onBack?: () => void }) {
  return (
    <div
          data-object-hotspot
          data-back-bar
          onClick={(e) => { e.stopPropagation(); onBack?.(); }}
          style={{
            position: 'absolute',
            top: '8px',
            left: '8px',
            zIndex: 12,
            padding: '4px 14px',
            fontSize: '12px',
            fontFamily: '"Georgia", serif',
            color: '#c0a030',
            backgroundColor: 'rgba(13, 13, 10, 0.7)',
            border: '1px solid rgba(192, 160, 48, 0.3)',
            borderRadius: '3px',
            cursor: 'pointer',
            pointerEvents: 'auto',
            letterSpacing: '1px',
            transition: 'background-color 0.2s ease, border-color 0.2s ease',
          }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLElement).style.backgroundColor = 'rgba(42, 32, 24, 0.9)';
            (e.currentTarget as HTMLElement).style.borderColor = 'rgba(192, 160, 48, 0.6)';
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLElement).style.backgroundColor = 'rgba(13, 13, 10, 0.7)';
            (e.currentTarget as HTMLElement).style.borderColor = 'rgba(192, 160, 48, 0.3)';
          }}
        >
          &#x25C0; {label}
        </div>
  );
}
