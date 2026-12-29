import { depthScaleAt, facingFromDelta, findPath, floorPointAbove, lookDistance, lookStop, nearestFloorPoint, pathLength, pointAlong } from './walkable';
import { lineRoute } from './lines';
import { passwordEffects, passwordList, passwordSeenViews } from './passwords';
import { inRegion } from './sizes';
import { enterPath, leavePath, leaveWith, runFade, runFlip, runSeconds, runSprite, sendsOff } from './comings';
import type {
  Facing,
  PointXY,
  PoseStep,
  SequenceStep,
  StandPoint,
  WalkArea,
  Adventure,
  View,
  AdventureObject,
  ForegroundMask,
  ParticleEmitter,
  Item,
  Condition,
  Effect,
  Interaction,
  InteractionResult,
  GameOverResult,
  CharacterPlacement,
  DialogueChoice,
  Portrait,
  PuzzleWidget,
  WidgetSubmitResult,
  Patrol,
  ObjectSprite,
  Meter,
  Pursuer,
  RhythmConfig,
  PlayerAction,
  CharacterShadow, Password, Fallbacks, FallbackPools, FallbackLine, FallbackReact, Secret, Tether } from './types';

/** A patrol unit walking through the room the player is in, for the UI to draw. */
export interface PatrolSighting {
  id: string; sprite?: ObjectSprite; shadow?: CharacterShadow; x: number; y: number; flip: boolean; opacity: number;
}

/** A sprite object running along a path (move_object), for the UI to animate. The engine has already put it at the
 *  end (and hidden it, with hide_at_end); `object` is how it looks there (its facing applied). */
export interface ObjectMove {
  object: AdventureObject; view: string; path: { x: number; y: number }[]; seconds: number;
  /** Seconds it fades out over at the end of the run (0: it doesn't). */
  fadeOut: number;
  /** It is hidden when the run ends. */
  hidden: boolean;
  /** Date.now() when the run began. */
  startedAt: number;
  /** move_object `size`: the drawn size at the run's start and end (evenly by ratio between). */
  size?: [number, number];
}

/** Opaque engine state from AdventureEngine.snapshot(). */
export interface EngineSnapshot {
  view: string; flags: Record<string, string>; objectStates: Record<string, string>; objectVisibility: Record<string, boolean>;
  objectAnimations: Record<string, string>; inventory: string[]; noise: number; viewHistory: string[];
  objectPositions?: Record<string, { x: number; y: number }>; objectFlips?: Record<string, boolean>;
  gameOver: GameOverResult | null; phase: string | null; hiding: boolean; hidePose?: string | null; poseOnly?: boolean; characterOverride: Partial<CharacterPlacement> | null;
  /** A play_pose sprite_set held on its last frame under the end card (one still playing is timed work, not state). */
  heroPose?: { set: string; frame?: number };
  characterPos: StandPoint | null; posHistory: (StandPoint | null)[]; eventsFired: string[]; eventsActive: string[];
  widgetAttempts: Record<string, number>; solvedWidgets: Record<string, boolean>; equipped: [string, string][];
  score: number; bonus?: number; scoredIds: string[];
  /** setting.secrets found this game, in the order found. */
  secrets?: string[]; clock: number; patrolStarted?: Record<string, number>; patrolShift?: Record<string, number>;
  meters?: Record<string, number>; meterEmptied?: string[];
  pursuers?: Record<string, { distance: number; humming: boolean; hum: number }>;
  checkpoint?: Checkpoint | null;
  hintsNudged?: string[];
  /** The choices already picked in returning conversations (presentation: shown dimmed with a check). */
  dialogueAsked?: string[];
  journal?: JournalEntry[]; journalPinned?: JournalEntry[]; journalSeq?: number;
}

/** A line in the player's journal: what was shown, how it was delivered, where and when (game-clock seconds). */
export interface JournalEntry { id: number; text: string; style?: 'radio' | 'comms' | 'telepathic'; view: string; clock: number; pinned?: boolean }

/** How many lines the journal keeps (oldest dropped first), and how many key lines it pins. */
export const JOURNAL_MAX = 200;
export const JOURNAL_PINNED_MAX = 50;

/** A saved zone start (set_checkpoint): the death screen restarts from here. */
export interface Checkpoint { id: string; label: string; noUndo: boolean; snap: EngineSnapshot }

/** A meter as the HUD draws it. */
export interface MeterView { id: string; label: string; value: number; max: number; style: 'pips' | 'bar'; color?: string; tip?: string; perMove?: number; lowAt?: number; alert?: boolean; pipValue?: number }

/** What the rhythm widget plays and expects. */
export interface RhythmSetup { phrases: string[]; beatMs: number; longMs: number; maxErrors: number; hint: boolean; config: RhythmConfig;
  /** config.reference's picture when its conditions hold, else undefined. */
  reference?: string }

/** Timed lines that may wait at once (the oldest drops out), and the breath between one line and the next. */
/** How often a delay_then marked `at_rest` looks again for the game at rest once it is due. */
const AT_REST_POLL_MS = 250;
const MAX_QUEUED_LINES = 4;
const LINE_GAP_MS = 350;
/** A voice that never reports its end stops counting as being said after this long. */
const MAX_VOICE_MS = 60000;

/** How long a line takes to read, in seconds: 1.2 s plus 70 ms a character, at most 14 s. A line counts as being said
 *  for this long (or until its voice ends), and a timed line waits for it. */
export function lineReadingSeconds(text: string): number {
  return Math.min(14, 1.2 + text.length * 0.07);
}

/** How many words a line has (for its reading floor). */
export function wordCount(text: string): number {
  return text.split(/\s+/).filter((w) => /[\p{L}\p{N}]/u.test(w)).length;
}

/**
 * The least time a line stays up, voiced or not: about 2.8 words a second plus a beat to find it, 1.8 s at the least
 * (a playtester, Dec 27 2026: some replies had gone within seconds, read only later in the journal). A quick voice
 * holds its caption (captionTime.ts) and the next timed line or sequence beat (`after_voice`, the line queue) until
 * then; a skip or a new action still cuts it.
 */
export function lineFloorSeconds(text: string): number {
  return Math.max(1.8, wordCount(text) / 2.8 + 0.6);
}

/** traverse: a route shorter than this (960x720 units) is no walk: he stays put and turns (see the traverse case). */
export const TRAVERSE_MIN_LENGTH = 4;

/** Does this `then` go straight on into another pose (a play_pose, or one at the end of a traverse)? */
function chainsHeroPose(effects: Effect[] | undefined): boolean {
  return (effects ?? []).some((e) => e.type === 'play_pose' || (e.type === 'traverse' && chainsHeroPose(e.then)));
}

/** A `then` left over from an action the player has walked away from (a pose or scripted walk cut short by a walk):
 *  its deeds stay (state, sounds, lines), but nothing that moves the hero or puts a pose in his place, so the old
 *  action can't pull him back from the walk the player started (Tilly's polish round 5: pet Biscuit, click the shelf
 *  while she purrs, and the pet pose's walk back to the pouf overrode the walk to the shelf and lost the click).
 *  A traverse gives way to its own `then`; a pose on him to its steps' effects and its `then`. */
export function dropHeroMoves(effects: Effect[] | undefined): Effect[] {
  const out: Effect[] = [];
  for (const e of effects ?? []) {
    if (e.type === 'traverse') { out.push(...dropHeroMoves(e.then)); continue; }
    if (e.type === 'play_pose' && (e.hide_player !== false || (e.steps ?? []).some((st) => st.sprite_set))) {
      out.push(...dropHeroMoves([...(e.steps ?? []).flatMap((st) => st.effects ?? []), ...(e.then ?? [])]));
      continue;
    }
    out.push(e);
  }
  return out;
}

export class AdventureEngine {
  private adventure: Adventure;
  private _currentViewId: string;
  private flags: Record<string, string>;
  private objectStates: Record<string, string>;
  private objectVisibility: Record<string, boolean>;
  /** The objects whose visible_when is being evaluated right now (isObjectShown: a loop through object_visible). */
  private shownAsking = new Set<string>();
  private objectAnimations: Record<string, string>;
  /** move_object: where moved sprite objects stand now (their feet), and the way they face (true = mirrored). */
  private objectPositions: Record<string, { x: number; y: number }> = {};
  private objectFlips: Record<string, boolean> = {};
  /** move_object runs the UI is animating (or about to): dropped once their seconds are over. */
  private _objectMoves: ObjectMove[] = [];
  /** object.leave: objects that went off this visit (id → its room), drawn and clicked no more until the player next
   *  comes into that room. Presentation only: not in snapshot(), never set under immediateDelays (the soft-lock search
   *  and route checks see the object as always there). */
  private _away = new Map<string, string>();
  private inventory: string[];
  private _noiseLevel: number;
  /** The lines on screen now (read and written through `_messages`, which logs new lines in the journal). */
  private _lines: string[] = [];
  /** Every line shown this game, oldest first (capped), and the key lines (message `journal: true`). */
  private journalLog: JournalEntry[] = [];
  private journalPinned: JournalEntry[] = [];
  private journalSeq = 0;
  /** Passwords (setting.passwords) shown to the player this game, and those waiting for the player to show them. An
   *  Undo doesn't take one back: a code he has seen stays his. */
  private passwordsRevealed = new Set<string>();
  private passwordReveals: Password[] = [];
  /** Tools (the soft-lock search) set this: delay_then effects then apply at once instead of on a timer. */
  immediateDelays = false;
  /** Called when state changes outside an action (a delay_then firing), so the UI can redraw. */
  private changeListener: (() => void) | null = null;
  private viewHistory: string[];
  private _gameOver: GameOverResult | null;
  private _currentPhaseId: string | null;
  private _isHiding: boolean;
  /** start_hiding.object: the pose shown in his place while he hides (put away when hiding ends). */
  private _hidePose: string | null = null;
  /** Counts start_hiding effects: a way in (start_hiding.steps) goes on only while no newer one has begun. */
  private _hideRun = 0;
  /** The hiding is only a pose shown by show_object/play_animation (he wasn't hiding): hiding that pose ends it. */
  private _poseOnly = false;
  /** The play_pose step objects being shown right now (getPoseFeet: the subtitles keep clear of them). */
  private _posing = new Set<string>();
  /** Every object the adventure ever shows in the hero's place (start_hiding.object, play_pose steps without
   *  hide_player: false): only one of them is shown at a time (showHeroPose). */
  private heroPoses = new Set<string>();
  /** The `also` objects of hero poses under way (getPoseAlsoShown: they fade in with the pose's figure). */
  private _poseAlso = new Map<string, number>();
  /** play_pose with `sprite_set`: the hero's own set played on him where he stands (a collapse); `frame` once the game
   *  ended under it (the death card shows him on its last frame). Null: his own look. */
  private _heroPose: { set: string; frame?: number; speed?: number } | null = null;
  /** His own line said over a pose, waiting to turn him once the pose ends (turnToTalk, afterPoseTurn). */
  private _turnAfterPose: Effect | null = null;
  /** Poses the player has watched to the end (a key per pose and room). In memory only: never in a snapshot, a save
   *  or the state fingerprint, so replaying one faster changes nothing but how long it shows. */
  private seenPoses = new Set<string>();
  /** The pose objects being played faster right now, and how much (getPoseSpeed). */
  private poseSpeeds = new Map<string, number>();
  /** Effect lists being applied that also hold timed effects (delay_then, sequence, traverse, move_object), and
   *  sequence beats being applied: a pose staged against either always plays at full length. */
  private stagedDepth = 0;
  /** Counts the hero-set poses put on him: a pose goes on only while its own is still the one on him. */
  private _heroPoseRun = 0;
  private _closeupImage: string | null;
  private _characterOverride: Partial<CharacterPlacement> | null;
  /** Where the character stands in the current view after walking or a set_view `at`; null = the view's placement. */
  private _characterPos: StandPoint | null = null;
  /** Character position at each viewHistory entry, so leaving a close-up puts him back where he stood. */
  private posHistory: (StandPoint | null)[] = [];
  private eventsFired = new Set<string>();
  private eventsActive = new Set<string>();
  private _pendingSounds: string[];
  /** A patrol's warn_cue waiting for the player to show it (taken with takeScreenCue()). */
  private _screenCue: { shake: number; color: [number, number, number]; seconds: number; seq: number; fade?: { down: number; hold: number; up: number } } | null = null;
  private _screenCueSeq = 0;
  private _dialoguePrompt: string | null;
  private _dialogueChoices: DialogueChoice[];
  /** The show_dialogue effect now open (its `return`, `leave_label`). */
  private _dialogueSpec: Effect | null = null;
  /** show_dialogue.return: the conversation to bring back once the last choice's words are said (in the room it was
   *  asked in), or null. A new action drops it. */
  private _dialogueReturn: { spec: Effect; view: string } | null = null;
  /** The choices already picked in returning conversations (show_dialogue.return), by dialogueAskedKey: shown dimmed
   *  with a check (setting.dialogue_mark_asked). Presentation only: in snapshot() (saves, undo, checkpoints) but read
   *  by no condition, left out of co-op's state check, and never part of the soft-lock search's state. */
  private _dialogueAsked = new Set<string>();
  private _activeWidgetId: string | null;
  private widgetAttempts: Record<string, number>;
  private solvedWidgets: Record<string, boolean>;
  private equippedItems: Map<string, string>;
  /** Bumped by restore(): delayed effects scheduled before an undo are dropped. */
  private epoch = 0;
  /** delay_then `chain: true`: bumped by every set_view and every new chained delay; a chained delay only runs if it still matches. */
  private chainEpoch = 0;
  /** sequence beats waiting for a voiced line to finish (`after_voice`): the clip, and what to run when it ends. */
  private voiceWaiters: { voice: string; run: () => void; chain?: number; now?: () => void }[] = [];
  /** sequence beats placed inside a voiced line (`at_voice`): re-timed from the moment its clip starts playing. */
  private voiceStarters: { voice: string; run: () => void }[] = [];
  /** Timed lines (a message fired by a timer, an event, a patrol...) waiting for the line being said to finish.
   *  Only the words wait: the effects that fired with them have applied. `stale` drops one that no longer makes sense. */
  /** Timed lines waiting for the line being said. In co-op each is timed work (`g`): the host's game says when it is
   *  said, since when a voice ends is each screen's own (a guest's clip that started late held its next line back). */
  private lineQueue: { effect: Effect; stale: () => boolean; chain: number; g?: { id: string; trigger: (v?: number) => void; skip: () => void } }[] = [];
  // ── Skippable talk (ADVENTURE_SCHEMA → Skipping talk). Every player action (interact, combine, examine, a dialogue
  // choice) starts a "chain": the lines it says now and the ones its sequences and chained delays say later.
  /** The last chain number handed out, and the chain of the player's latest action. */
  private chainSeq = 0;
  private playerChain = 0;
  /** The chain whose effects are running right now (0: none: an event, a patrol, the opening). */
  private talkChain = 0;
  /** The chain the line on screen was said in. */
  private lineChain = 0;
  /** Chains whose words the player cut off with a new action: their later lines go to the journal, unsaid (their
   *  flags, items and states still apply). */
  private hushedChains = new Set<number>();
  /** Chains that say a `lock_input` line (a staged moment): a new action never hushes them; lines skip one by one. */
  private stagedChains = new Set<number>();
  /** Beats and chained delays still to come, per chain (isChainBusy). */
  private chainWork = new Map<number, number>();
  /** Sequence beats waiting out a pause (`wait`), which skipping a line of their chain brings on at once. */
  private hurries: { chain: number; run: () => void }[] = [];
  /** ends_with_line poses under way: a new action (cutTalk) ends them too, as a skip does (they are also in hurries). */
  private poseCuts: { chain: number; run: () => void }[] = [];
  /** ends_with_line poses under way, by the lines they are held for (the message after them in their list, the lines
   *  their own steps say, or the line on screen as they began): a skip (or a new action) that takes one of those lines
   *  off the screen ends the pose, whatever started it: an event or a timer as well as an action (whose chain alone
   *  hurries poseCuts). `staged`: begun in a staged moment's chain, which keeps its poses to their own time. */
  private poseTies: { texts: Set<string>; voices: Set<string>; staged: boolean; skip: () => void; cut: () => void }[] = [];
  /** Chains whose latest line the player skipped (0: lines said outside any action): an ends_with_line pose that
   *  begins in one with no line of its own to come is held for a line already gone, so it ends as it begins. */
  private skippedLineChains = new Set<number>();
  /** The voiced line a sequence beat said (or queued), wherever it sat: a conditional_effect branch counts too. */
  private beatSaid: { voice: string; text: string } | null = null;
  /** The unvoiced lines a sequence beat said (or queued): an `after_voice` beat after it waits their reading time. */
  private beatUnvoiced: string[] = [];
  /** `after_voice` beats waiting out an unvoiced line's reading time: a skip of that line (or a new action that cuts
   *  its chain's talk) brings them on at once, like a voiced wait. */
  private readingWaiters: { chain: number; lines: string[]; run: () => void; now?: () => void }[] = [];
  // ── Co-op timing (coop/session.ts). In a shared game one game keeps time for everyone: the host's ('lead') runs
  // its timed work (delays, sequence beats, traverse ends, a walk arriving) on its own clock and voices and reports
  // each piece as it runs; every other game ('follow') holds its own timed work until the host's word for it comes
  // (hostRan), so it runs at the same point between the same two commands on every screen. Each piece has an id
  // made from where it was scheduled (the command, the clock step or the timed work that scheduled it, and its
  // number there), so the ids agree on every machine without being sent. 'none': a game of one, as always.
  private timing: 'none' | 'lead' | 'follow' = 'none';
  /** Timed work started under 'none' that ran under 'lead' (gate): numbers its announcement. */
  private aloneRuns = 0;
  private onTimed: ((id: string, v: number) => void) | null = null;
  private gateScope = { id: 'x', n: 0 };
  /** follow: timed work waiting for the host's word; `due`: its own timer or voice has come (it is late, not idle). */
  private held = new Map<string, { kind: string; run: (v: number) => void; due: boolean }>();
  /** follow: timed work run here at once (`now`) whose word from the host hasn't come yet (the last few dozen). */
  private ranHere = new Set<string>();
  /** follow: a timed line of the hero's whose talk_facing turn waits for the host's word (by its line gate's id). When
   *  a timed line is said hangs on each screen's own voice, so this screen may show it before or after the host does
   *  (or not at all); the turn it brings to his facing (shared state) comes at the host's moment instead (hostRan). */
  private lineTurns = new Map<string, Effect>();
  private lineTimer: ReturnType<typeof setTimeout> | null = null;
  /** The line being said: until when its words take to read (Date.now() ms), and the voice clip it was given. */
  private talkUntil = 0;
  /** How long the lines on screen take to read at the least (lineFloorSeconds), counted from when their voice was
   *  heard starting: a voiced line's turn doesn't end before then. */
  private talkFloorMs = 0;
  /** skipLine is running: the beats it lets go don't wait out a line's reading floor. */
  private skipping = false;
  /** When each voice clip was last heard starting (voiceStarted): a sequence beat after it waits out its line's
   *  reading floor from then. */
  private voiceHeardAt = new Map<string, number>();
  private talkVoice: string | null = null;
  /** The voice clip the UI says is playing now (voiceStarted / voiceEnded), and since when. */
  private voicePlaying: { file: string; at: number } | null = null;
  /** >0 while effects run from a timer: their message effects wait for the line being said (see deliverLine). */
  private timedDepth = 0;
  /** While timedDepth > 0: whether a line queued now has gone stale by the time it would be said. */
  private timedStale: () => boolean = () => false;
  private _score = 0;
  /** Bonus points (add_score `bonus: true`): counted apart from the score and setting.max_score. */
  private _bonus = 0;
  /** setting.secrets found this game, in the order found. Replaced, never mutated in place (the soft-lock search builds
   *  engines on a shared prototype). Nothing in the adventure can read it: a secret never changes what can happen. */
  private _secrets: string[] = [];
  /** Secrets found since the player last asked (takeFoundSecrets): its toast and chime. */
  private _secretsNew: string[] = [];
  private scoredIds = new Set<string>();
  /** Hints (view id + index) whose nudge the player has already seen: the next ask gives the full text. */
  private hintsNudged = new Set<string>();
  /** The transition sound chosen by the last set_view (undefined = use the view's default). */
  private _transitionSound: string | null | undefined = undefined;
  private _cameraZoom: { focus: [number, number]; zoom: number; seconds: number } | null = null;
  /** A traverse effect waiting for the UI to animate it. */
  private _lineRider: string | null = null;
  private _traverse: { path: StandPoint[]; seconds?: number; sprite_set?: string; end: StandPoint; along?: string; route_facing?: Facing; fade_out?: number } | null = null;
  /** A walk-in through a door waiting for the UI to animate it (character.walk_in). */
  private _walkIn: { path: StandPoint[]; end: StandPoint } | null = null;
  /** play_animation counters per object: a change restarts that object's sprite from its first frame. */
  private animationRuns: Record<string, number> = {};
  /** play_animation with `frames`: the one-shot the object's latest run plays before its own loop. */
  private animationOnce: Record<string, { frames: number[]; fps?: number; at: number }> = {};
  /** Seconds of play (setting.clock); advanced by the UI with advanceClock(). */
  private _clock = 0;
  /** Patrol warnings already given ("patrol:sweep:stop"), so each is given once. */
  private patrolWarned = new Set<string>();
  /** Patrols that have come into the player's room on this leg ("patrol:sweep:stop"). */
  private patrolEntered = new Set<string>();
  /** Seconds each patrol has had the player in plain sight. */
  private patrolSeen: Record<string, number> = {};
  /** Patrol visits (patrol:sweep:stop) whose on_caught let the player go: they don't catch him again. */
  private patrolSpared = new Set<string>();
  /** Reasons the game clock is held (holdClock): a voiced line playing, a line the player must hear. */
  private clockHolds = new Set<string>();
  private timeEvents: boolean | null = null;
  /** When each `first_after` patrol's `when` first held (game-clock seconds). */
  private patrolStarted: Record<string, number> = {};
  /** Seconds each patrol's timetable has been pushed back (restore with patrolGrace: an Undo after a catch). */
  private patrolShift: Record<string, number> = {};
  /** Patrol legs already heard from next door ("patrol:sweep:stop"). */
  private patrolHeard = new Set<string>();
  /** Views next door to each view: rooms with an exit (a Move interaction that can set_view) into it. Built on first use. */
  private neighbourIndex: Map<string, Set<string>> | null = null;
  /** Tools (tests, the soft-lock search) can switch patrols off. */
  patrolsEnabled = true;
  /** Meter values by id, and meters whose on_empty has fired (until refilled). */
  private meterValues: Record<string, number> = {};
  private meterEmptied = new Set<string>();
  /** Pursuer state: moves it needs to reach you, and whether it is humming at the grate you're on (seconds so far). */
  private pursuerState: Record<string, { distance: number; humming: boolean; hum: number }> = {};
  private _checkpoint: Checkpoint | null = null;
  /** Images drawn over the open close-up (show_closeup layers). */
  private _closeupLayers: string[] = [];
  /** Where the character is drawn right now and whether he is walking (the UI reports it; sensing patrols use it). */
  private livePos: { x: number; y: number } | null = null;
  private liveMoving = false;
  /** Last phase seen per cycle (for its sound and message). */
  private cyclePhaseSeen: Record<string, string> = {};
  /** A cutscene waiting to be played by the UI (play_cutscene). */
  private _pendingCutscene: { id: string; wake: boolean; then: Effect[]; locked?: boolean } | null = null;
  /** How message lines are delivered (style "radio"/"comms"), keyed by text and by voice file. */
  private lineStyles = new Map<string, { style: 'radio' | 'comms' | 'telepathic'; static?: number }>();
  /** message.portrait: the talking head shown beside a line (by its text). */
  private linePortraits = new Map<string, Portrait>();
  /** message.speaker: who says a line (by its text), named on the "box" subtitle. */
  private lineSpeakers = new Map<string, string>();
  private _dialoguePortrait: Portrait | null = null;
  /** show_dialogue.voice: the open prompt's voice clip (null when it has none). */
  private _dialogueVoice: string | null = null;
  /** message.position: lines whose subtitle sits at the top of the picture (by text). */
  private topLines = new Set<string>();
  /** Lines given `position: "bottom"` in so many words: held at the foot even while setting.subtitle_avoid would lift
   *  them for the hero (a line about something high in the room, Halfmoon's window). */
  private bottomLines = new Set<string>();
  /** message.about: the objects each line is about (its subtitle keeps off them). */
  private lineAbout = new Map<string, string[]>();
  /** Headless runs (tests, the soft-lock search): play_cutscene applies its `then` effects at once. */
  autoCutscenes = false;

  private objectIndex: Map<string, AdventureObject>;
  private itemIndex: Map<string, Item>;

  /** The engine's dice (random_message, the fallback pools): Math.random until seeded. A co-op game seeds every
   *  player's engine alike and hands the state over with a resync, so the same click picks the same line everywhere. */
  private rngState: number | null = null;

  private random(): number {
    if (this.rngState === null) return Math.random();
    // mulberry32
    this.rngState = (this.rngState + 0x6d2b79f5) >>> 0;
    let t = this.rngState;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  /** Seed the dice (a whole number), or null for Math.random again. */
  setRandomState(state: number | null): void { this.rngState = state === null ? null : state >>> 0; }

  /** Where the seeded dice are now (null: not seeded), to hand to another engine with setRandomState. */
  getRandomState(): number | null { return this.rngState; }

  /** `begin: false` leaves the game unbegun (no first phase's on_enter): startFromPassword, which skips the opening. */
  constructor(adventure: Adventure, opts: { begin?: boolean } = {}) {
    this.adventure = adventure;
    this._currentViewId = adventure.setting.initial_view;
    this.flags = { ...adventure.flags };
    this.objectStates = {};
    this.objectVisibility = {};
    this.objectAnimations = {};
    this.inventory = [];
    this._noiseLevel = 0;
    this._messages = [];
    this.viewHistory = [];
    this._gameOver = null;
    this._currentPhaseId = adventure.phases?.[0]?.id ?? null;
    this._isHiding = false;
    this._closeupImage = null;
    this._characterOverride = null;
    this._pendingSounds = [];
    this._dialoguePrompt = null;
    this._dialogueChoices = [];
    this._activeWidgetId = null;
    this.widgetAttempts = {};
    this.solvedWidgets = {};
    this.equippedItems = new Map();

    this.objectIndex = new Map();
    for (const obj of adventure.objects) {
      this.objectIndex.set(obj.id, obj);
      this.objectStates[obj.id] = obj.initial_state;
      this.objectVisibility[obj.id] = obj.initially_visible;
    }

    this.itemIndex = new Map();
    for (const item of adventure.items) {
      this.itemIndex.set(item.id, item);
    }

    // The hero's poses: one hero on screen at a time, however a pose is shown (showHeroPose).
    const scanPoses = (x: unknown): void => {
      if (Array.isArray(x)) { for (const y of x) scanPoses(y); return; }
      if (!x || typeof x !== 'object') return;
      const e = x as { type?: string; object?: string; steps?: PoseStep[]; hide_player?: boolean };
      if (e.type === 'start_hiding' && e.object) this.heroPoses.add(e.object);
      if (e.type === 'start_hiding') for (const st of e.steps ?? []) if (st?.object) this.heroPoses.add(st.object);
      if (e.type === 'play_pose' && e.hide_player !== false) {
        for (const st of e.steps ?? []) if (st?.object) this.heroPoses.add(st.object);
        if (!e.steps?.length && e.object) this.heroPoses.add(e.object);
      }
      for (const v of Object.values(x as object)) if (v && typeof v === 'object') scanPoses(v);
    };
    scanPoses(adventure);

    for (const m of adventure.meters ?? []) this.meterValues[m.id] = m.initial ?? m.max;
    for (const p of adventure.pursuers ?? []) this.pursuerState[p.id] = { distance: p.start_distance, humming: false, hum: 0 };
    this.syncZones();   // walk_area.zones: the flags for where he starts

    // With a playable prologue, the game proper (the first phase's on_enter) begins when the prologue ends: beginGame().
    if (!adventure.setting.prologue && opts.begin !== false) this.beginGame();
  }

  private gameBegun = false;
  /** Run the first phase's on_enter (its opening message and sound), once. The constructor does this unless the
   *  adventure has a prologue; then the UI calls it when the prologue ends or is skipped. */
  /** Whether the game proper has begun (beginGame, or a password's start): the player counts what the first phase's
   *  on_enter gave as starting kit, not a pickup. */
  isGameBegun(): boolean { return this.gameBegun; }

  beginGame(): void {
    if (this.gameBegun) return;
    this.gameBegun = true;
    if (this._currentPhaseId && this.adventure.phases?.[0]?.on_enter) {
      this._messages = [];
      const on = this.adventure.phases[0].on_enter;
      this.withGateScope('begin', () => this.applyEffects(on));
    }
  }

  /** Co-op timing (see `timing`): 'lead' reports each piece of timed work to `onRan` as it runs; 'follow' holds it
   *  for hostRan. Leaving 'follow' runs what was held and already due here. */
  setTiming(mode: 'none' | 'lead' | 'follow', onRan?: (id: string, v: number) => void): void {
    const was = this.timing;
    this.timing = mode;
    this.onTimed = mode === 'lead' ? onRan ?? null : null;
    if (was === 'follow' && mode !== 'follow') {
      const due = [...this.held.values()].filter((h) => h.due);
      this.held.clear();
      this.lineTurns.clear();
      for (const h of due) h.run(0);
    }
  }

  getTiming(): 'none' | 'lead' | 'follow' { return this.timing; }

  /** Run `fn` with timed work it schedules named from `name` (a command's number, say), the same on every machine. */
  withGateScope<T>(name: string, fn: () => T): T {
    const outer = this.gateScope;
    this.gateScope = { id: name, n: 0 };
    try { return fn(); } finally { this.gateScope = outer; }
  }

  /** follow: the host's game ran timed work `id` (`v`: which way it went). Runs it here now; false if there is none
   *  by that id (it was cancelled, or this game took the host's state since); true, doing nothing, for work both games
   *  ran at once (`now`). */
  hostRan(id: string, v = 0): boolean {
    const h = this.held.get(id);
    if (!h) {
      // a line this screen said (or let go) by its own voice's timing: the host has said it now, so he turns now
      const turn = this.lineTurns.get(id);
      if (turn) { this.lineTurns.delete(id); this.turnToTalk(turn); }
      return this.ranHere.delete(id);
    }
    h.run(v);
    return true;
  }

  /** Timed work in this game held (follow) for the host's word, and how many of those are already due here. */
  getHeldWork(): { held: number; due: number } {
    let due = 0;
    for (const h of this.held.values()) if (h.due) due++;
    return { held: this.held.size, due };
  }

  /**
   * A piece of timed work under the co-op gate. `trigger`: its own timer or voice has come (in 'follow' that only
   * marks it due, and it waits for hostRan); `now`: run it at once in every mode (a command that decides the same way
   * on every machine, like cutTalk); `drop`: never run it. It runs once at most. In 'none' it simply runs.
   */
  private gate(kind: string, fn: (v: number) => void): { id: string; trigger: (v?: number) => void; now: (v?: number) => void; drop: () => void; skip: () => void } {
    if (this.timing === 'none') {
      let ran = false;
      // work started alone that runs after the game began leading co-op (☰ Play together mid-game): announced under
      // an id no guest holds, so a guest that joined before it ran asks for the host's state once it is done
      const run = (v = 0) => { if (!ran) { ran = true; if (this.timing === 'lead') this.onTimed?.(gateId(`alone/${++this.aloneRuns}`), v); fn(v); } };
      return { id: '', trigger: run, now: run, drop: () => { ran = true; }, skip: () => { ran = true; } };
    }
    const id = gateId(`${this.gateScope.id}/${++this.gateScope.n}`);
    let done = false;
    const run = (v: number) => {
      if (done) return;
      done = true;
      this.held.delete(id);
      if (this.timing === 'lead') this.onTimed?.(id, v);
      this.withGateScope(id, () => fn(v));
    };
    const h = { kind, run, due: false };
    if (this.timing === 'follow') this.held.set(id, h);
    return {
      id,
      trigger: (v = 0) => { if (done) return; if (this.timing === 'follow' && this.held.has(id)) h.due = true; else run(v); },
      now: (v = 0) => {
        // decided here at the same point as on the host (a walk of no length): the host's word for it still comes,
        // and is no news (it used to read as work this game didn't have, and the guest asked for the host's state)
        if (!done && this.timing === 'follow') this.ranNow(id);
        run(v);
      },
      drop: () => { done = true; this.held.delete(id); },
      // not done here, and the host's word for it is no news either (a waiting line the queue let go: the host's
      // screen may have said it, by its own voice's timing)
      skip: () => { if (!done && this.timing === 'follow') this.ranNow(id); done = true; this.held.delete(id); },
    };
  }

  private ranNow(id: string): void {
    this.ranHere.add(id);
    if (this.ranHere.size > 64) this.ranHere.delete(this.ranHere.values().next().value!);
  }

  /** A piece of timed work the UI owns (a walk arriving, and the click it was for), under the co-op gate like the
   *  engine's own: `trigger` when it happens here, `now` when every machine decides it at the same point (a walk of
   *  no length), `cancel` when a later command makes it moot. */
  deferred(kind: string, fn: () => void): { trigger: () => void; now: () => void; cancel: () => void } {
    const g = this.gate(kind, () => fn());
    return { trigger: () => g.trigger(0), now: () => g.now(0), cancel: () => g.drop() };
  }

  get currentViewId(): string {
    return this._currentViewId;
  }

  getAdventure(): Adventure {
    return this.adventure;
  }

  getBackgroundFile(): string | undefined {
    return this.getCurrentView().background_file;
  }

  getBackgroundColor(): string {
    return this.adventure.setting.room_style?.background_color ?? '#0a1520';
  }

  getCurrentView(): View {
    const view = this.adventure.views.find(v => v.id === this._currentViewId);
    if (!view) {
      throw new Error(`View not found: ${this._currentViewId}`);
    }
    return view;
  }

  /** Visible objects in the current view, or in `viewId` (a security feed showing another room). */
  getVisibleObjects(viewId?: string): AdventureObject[] {
    const view = viewId ? this.adventure.views.find((v) => v.id === viewId) : this.getCurrentView();
    if (!view) return [];
    const objects: AdventureObject[] = [];
    for (const objId of view.objects) {
      if (this._away.has(objId)) continue;   // object.leave: it went off this visit (presentation only)
      if (this.isObjectShown(objId)) {
        const obj = this.placed(this.objectIndex.get(objId));
        if (obj) {
          const animOverride = this.objectAnimations[objId];
          if (animOverride !== undefined) {
            objects.push({
              ...obj,
              visual: { ...obj.visual, animation: animOverride || undefined },
            });
          } else {
            objects.push(obj);
          }
        }
      }
    }
    return objects;
  }

  /** Is this object shown now? Its own show/hide state, or (object.visible_with) its leader's; and visible_when. */
  isObjectShown(id: string, depth = 0): boolean {
    const o = this.objectIndex.get(id);
    if (o?.visible_with && depth < 8) { if (!this.isObjectShown(o.visible_with, depth + 1)) return false; }
    else if (this.objectVisibility[id] === false) return false;
    if (!o?.visible_when) return true;
    // a visible_when that asks (through object_visible) whether this same object is shown: not shown, never a loop
    if (this.shownAsking.has(id)) return false;
    this.shownAsking.add(id);
    try { return this.evaluateConditions(o.visible_when); } finally { this.shownAsking.delete(id); }
  }

  /** The object where it stands now: moved by move_object (its position and facing), else as the adventure places it. */
  private placed(obj: AdventureObject | undefined): AdventureObject | undefined {
    if (!obj) return obj;
    const pos = this.objectPositions[obj.id], flip = this.objectFlips[obj.id];
    if (!pos && flip === undefined) return obj;
    return {
      ...obj,
      ...(pos ? { position: { ...obj.position, x: pos.x, y: pos.y } } : {}),
      ...(flip !== undefined && obj.sprite ? { sprite: { ...obj.sprite, flip } } : {}),
    };
  }

  /** show_object at_hero: the object put down at the hero's feet (his walked-to spot, else the view's character spot),
   *  plus `offset`. A sprite's position is its feet; a plain hotspot's box is centred on them with its foot there. */
  private placeAtHero(objectId: string, offset?: [number, number]): void {
    const obj = this.objectIndex.get(objectId);
    const at = this._characterPos ?? this.getCharacterPlacement();
    if (!obj || !at || typeof at.x !== 'number' || typeof at.y !== 'number') return;
    const [dx, dy] = Array.isArray(offset) && offset.length === 2 && offset.every((v) => Number.isFinite(v)) ? offset : [0, 0];
    const fx = at.x + dx, fy = at.y + dy;
    this.objectPositions[obj.id] = obj.sprite
      ? { x: fx, y: fy }
      : { x: fx - (obj.size?.width ?? 0) / 2, y: fy - (obj.size?.height ?? 0) };
  }

  /** Where a sprite object's feet are now (move_object), or its adventure position. */
  getObjectPosition(objectId: string): { x: number; y: number } | null {
    const obj = this.placed(this.objectIndex.get(objectId));
    return obj ? { x: obj.position.x, y: obj.position.y } : null;
  }

  /** move_object runs still under way in the current view (or `viewId`): the UI draws each along its path. */
  getObjectMoves(viewId?: string): ObjectMove[] {
    const now = Date.now();
    this._objectMoves = this._objectMoves.filter((m) => m.startedAt + m.seconds * 1000 > now);
    const view = viewId ?? this._currentViewId;
    return this._objectMoves.filter((m) => m.view === view);
  }

  /** A tether as drawn now: `via` points with `when` kept only while their conditions hold, and a `rest_floor`
   *  `{y, when}` only while its conditions hold (presentation only). The hero's tether and a pose object's copy of it
   *  (a pose sprite's `tether`) both go through here, so a line drawn on a pose follows the same points. */
  resolveTether<T extends Tether>(tether: T): T {
    let t = tether;
    if (t.via?.some((p) => !Array.isArray(p))) {
      const via = t.via
        .filter((p) => Array.isArray(p) || this.evaluateConditions(p.when))
        .map((p) => (Array.isArray(p) ? p : p.at));
      t = { ...t, via };
    }
    const rf = t.rest_floor;
    if (rf !== undefined && typeof rf !== 'number') {
      const { rest_floor: _rf, ...rest } = t;
      t = (this.evaluateConditions(rf.when) ? { ...rest, rest_floor: rf.y } : rest) as T;
    }
    return t;
  }

  getCharacterPlacement(): CharacterPlacement | null {
    const view = this.getCurrentView();
    const base = view.character;
    if (!base) return null;
    const placed = { ...base, ...this._characterOverride };
    if (placed.tether) placed.tether = this.resolveTether(placed.tether);
    if (this._characterPos) {
      placed.x = this._characterPos.x;
      placed.y = this._characterPos.y;
      if (this._characterPos.facing) placed.facing = this._characterPos.facing;
    }
    // play_pose sprite_set: his own set, played where he stands (a frame of set_character's never freezes it)
    if (this._heroPose) {
      placed.sprite_set = this._heroPose.set;
      if (this._heroPose.frame !== undefined) placed.frame = this._heroPose.frame; else delete placed.frame;
    }
    return placed;
  }

  /** The hero sprite set a play_pose is playing on him (or holding under the end card), or null. */
  getHeroPoseSet(): string | null { return this._heroPose?.set ?? null; }
  /** A play_pose is playing now (a step object in his place, or one of his own sets on him): the hover name keeps out
   *  of the way while he does the deed (the independent panel's round 24: "Toilet Paper" sat over his reach). */
  isPosing(): boolean { return this._posing.size > 0 || this._heroPose !== null; }
  /** A death is being staged before its card: a play_pose or traverse whose `then` ends the game (anywhere in it) is
   *  playing, or its `then` is waiting its turn. The player keeps the verb chip and hover names off the hold, so the
   *  HUD doesn't come back while she lies still before the card (Follow the Water's polish round 9: the Look chip
   *  returned for about 1.5 s after the death line ended). Presentation only; a room change or a load drops it. */
  isDeathStaged(): boolean {
    const d = this._deathStaged;
    return !!d && d.epoch === this.epoch && d.view === this._currentViewId && !this._gameOver;
  }
  private _deathStaged: { epoch: number; view: string; action: number } | null = null;
  /** The player action (asAction's chain number) the running timer was scheduled under, inherited by the timers it
   *  schedules in turn; -1 outside any timer. A timed line from an earlier action is not said over a death staged by
   *  a later one (Blackmarsh's polish round 9: Dunleavy's "Twenty minutes. I smoke slow.", 1.6 s after the yard's
   *  door, came up over the Lights, Camera, Lockdown death when the mirror was flashed at once). */
  private timerAction = -1;
  private currentAction(): number { return this.timerAction >= 0 ? this.timerAction : this.playerChain; }
  /** A timed line that belongs to an earlier action than the death being staged now: dropped to the journal. */
  private overDeath(action: number): boolean {
    return this.isDeathStaged() && this._deathStaged!.action !== action;
  }
  /** Mark a death staged by this pose or walk if its `then` ends the game; returns the mark to clear when `then` has
   *  run without ending it (a conditional card that didn't come), or null. A load, an undo or another room drops it. */
  private stageDeath(then: Effect[] | undefined): { epoch: number; view: string; action: number } | null {
    if (!then?.length || !JSON.stringify(then).includes('"game_over"')) return null;
    this._deathStaged = { epoch: this.epoch, view: this._currentViewId, action: this.currentAction() };
    return this._deathStaged;
  }
  private unstageDeath(mark: { epoch: number; view: string; action: number } | null): void {
    if (mark && this._deathStaged === mark && !this._gameOver) this._deathStaged = null;
  }
  /** The play_pose step objects shown right now (the harness's film rows name them: the hero's set reads "idle" while
   *  a pose object stands in for him). */
  getPosingObjects(): string[] { return [...this._posing]; }
  /** Every object the adventure shows in the hero's place (play_pose steps that hide him, start_hiding poses): the
   *  hover name keeps off whichever of them is drawn, its fade out included (GameView; Tilly's polish lead, round 8:
   *  "Toy Shelf" across her face as the shelf reach faded out on the chest). */
  getHeroPoseObjects(): string[] { return [...this.heroPoses]; }
  /** How many times faster the player draws a pose (1: as authored): a pose object's sprite, or with no id the set
   *  played on the hero. More than 1 only for a pose seen before (setting.pose_replay_speed). */
  getPoseSpeed(object?: string): number {
    if (object !== undefined) return this._posing.has(object) ? this.poseSpeeds.get(object) ?? 1 : 1;
    return this._heroPose && this._heroPose.frame === undefined ? this._heroPose.speed ?? 1 : 1;
  }
  /** The speed to replay this pose at: 1 unless it was watched to the end before, this is a single-player game on
   *  real timers, and nothing else is timed against it (a timed effect beside it, a sequence, timed work under way). */
  private replaySpeed(key: string, own: number | undefined): number {
    const raw = own ?? this.adventure.setting.pose_replay_speed ?? 2;
    const speed = Number.isFinite(raw) ? Math.min(4, Math.max(1, raw)) : 1;
    if (speed <= 1 || !this.seenPoses.has(key)) return 1;
    if (this.timing !== 'none' || this.immediateDelays) return 1;
    if (this.stagedDepth > 0 || this.pendingWork > 0 || this._traverse || this._walkIn || this.getObjectMoves().length > 0) return 1;
    return speed;
  }
  /** Once a faster pose's last step is over, it ends when the line being said has finished, or at the latest when
   *  the pose would have ended at full length (`left` seconds): a death card never cuts in on the hero's line sooner. */
  private afterLine(left: number, fn: () => void, until = Date.now() + left * 1000): void {
    const ms = until - Date.now();
    if (ms <= 0 || !this.isTalking()) { fn(); return; }
    this.later(Math.min(0.1, ms / 1000), () => this.afterLine(0, fn, until));
  }

  /** A hero-set pose ends (a walk, a physical action, a room change, a hiding): he is back in his own look. */
  private endHeroPose(): void {
    if (this._heroPose) { this._heroPose = null; this._heroPoseRun++; }
  }

  // ── Walking (docs/WALKABLE_AREAS.md) ──────────────────────────────────────

  /** The current view's walk area, or null if this view doesn't walk (no floor, or no character shown). */
  /** The floor of the current view, or of `viewId`. */
  getWalkArea(viewId?: string): WalkArea | null {
    const view = viewId ? this.adventure.views.find((v) => v.id === viewId) : this.getCurrentView();
    if (!view) return null;
    if (!view.walk_area || !view.character || !this.adventure.character) return null;
    const area = view.walk_area_variants?.find((v) => this.evaluateConditions(v.when))?.walk_area ?? view.walk_area;
    if (!Array.isArray(area.floor) || area.floor.length < 3) return null;
    return area;
  }

  /** Record where the character now stands in the current view (called when a walk ends). A walk that changes a
   *  zone flag (walk_area.zones) is a move like a click: the events run, so one triggered by where he stands (the
   *  crocodile's bank) happens as he arrives, not on his next click. */
  setCharacterPosition(pos: StandPoint | null): void {
    this._characterPos = pos ? { x: pos.x, y: pos.y, ...(pos.facing ? { facing: pos.facing } : {}) } : null;
    if (this.syncZones() && !this._gameOver) this.runEvents();
  }

  /**
   * walk_area.zones (ADVENTURE_SCHEMA → Size and perspective): each flag the current floor's zones name becomes the
   * value of the first of its zones holding his feet, else "false". Run wherever he comes to rest: a walk's end, a
   * room's arrival spot, a traverse, set_character, and the stand spot a Hand or a use walks him to first.
   * Returns whether a zone flag changed.
   */
  private syncZones(): boolean {
    const view = this.adventure.views?.find((v) => v.id === this._currentViewId);
    if (!view?.walk_area?.zones?.length && !view?.walk_area_variants?.some((w) => w.walk_area?.zones?.length)) return false;
    const zones = this.getWalkArea()?.zones;
    if (!zones?.length) return false;
    const at = this._characterPos ?? this.getCharacterPlacement();
    if (!at) return false;
    let changed = false;
    const done = new Set<string>();
    for (const z of zones) {
      if (!z?.flag || done.has(z.flag)) continue;
      done.add(z.flag);
      const hit = zones.find((q) => q?.flag === z.flag && Array.isArray(q.region) && q.region.length >= 3 && inRegion(q.region, at.x, at.y));
      const v = hit ? (hit.value ?? 'true') : 'false';
      if (this.flags[z.flag] !== v) { this.flags[z.flag] = v; changed = true; }
    }
    return changed;
  }

  /**
   * One spot to stand on for each value the current floor's zones can give their flags (and one outside them all,
   * where the floor has room): what a player can reach by clicking the floor. The soft-lock search and route tools
   * walk him there (setCharacterPosition); empty without zones.
   */
  zoneSpots(): { label: string; x: number; y: number }[] {
    const area = this.getWalkArea();
    const zones = area?.zones;
    if (!area || !zones?.length) return [];
    const xs = area.floor.map((p) => p[0]), ys = area.floor.map((p) => p[1]);
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    const onFloor: { x: number; y: number }[] = [];
    for (let y = y0; y <= y1; y += 8) for (let x = x0; x <= x1; x += 8) {
      const p = nearestFloorPoint(area, { x, y });
      if (Math.abs(p.x - x) < 0.5 && Math.abs(p.y - y) < 0.5) onFloor.push(p);
    }
    const flags = [...new Set(zones.map((z) => z?.flag).filter(Boolean))];
    const key = (p: { x: number; y: number }) => flags.map((f) => {
      const hit = zones.find((q) => q?.flag === f && Array.isArray(q.region) && q.region.length >= 3 && inRegion(q.region, p.x, p.y));
      return `${f}=${hit ? (hit.value ?? 'true') : 'false'}`;
    }).join(',');
    // the floor point of each combination nearest the middle of that combination's points (a spot well inside it)
    const groups = new Map<string, { x: number; y: number }[]>();
    for (const p of onFloor) { const k = key(p); if (!groups.has(k)) groups.set(k, []); groups.get(k)!.push(p); }
    return [...groups].map(([label, pts]) => {
      const cx = pts.reduce((a, p) => a + p.x, 0) / pts.length, cy = pts.reduce((a, p) => a + p.y, 0) / pts.length;
      const best = pts.reduce((a, p) => ((p.x - cx) ** 2 + (p.y - cy) ** 2 < (a.x - cx) ** 2 + (a.y - cy) ** 2 ? p : a));
      return { label, x: Math.round(best.x), y: Math.round(best.y) };
    });
  }

  getCharacterPosition(): StandPoint | null {
    return this._characterPos ? { ...this._characterPos } : null;
  }

  /**
   * Is this object a way out (a door, a vent)? True if any of its Move interactions can change the
   * view or end the game. In walking views, Move on an exit walks to it and runs the interaction; Move on anything
   * else walks to its stand spot and runs its own Move if one holds now (`interactionNow`), or else just walks to the
   * clicked spot (client/src/clickAction.ts `moveOnThing`).
   */
  isExit(objectId: string): boolean {
    const obj = this.adventure.objects.find((o) => o.id === objectId);
    if (!obj) return false;
    // Look inside conditional_effect (then/else) and delay_then (effects): a door that walks her
    // through and then ends the game after a beat is still an exit.
    const leads = (effects: Effect[] | undefined): boolean =>
      (effects ?? []).some((e) => e.type === 'set_view' || e.type === 'game_over' || leads(e.then) || leads(e.else) || leads(e.effects)
        || (e.beats ?? []).some((b) => leads(b.effects)));
    return (obj.interactions ?? []).some((i) => i.verb === 'move' && leads(i.then));
  }

  /**
   * A way out that is open now: `isExit`, and the first Move interaction whose `when` holds leads out (changes the view or
   * ends the game; a shut door whose Move only says why not is not open). A touch screen grows an open way out's tap
   * area and lets a tap under Look or Talk leave by it (client/src/touchExits.ts); a shut one keeps the tapped verb, so
   * its Look still explains.
   */
  exitOpen(objectId: string): boolean {
    if (!this.isExit(objectId)) return false;
    const obj = this.objectIndex.get(objectId);
    const mv = (obj?.interactions ?? []).find((i) => i.verb === 'move' && this.conditionsHold(i.when));
    const leads = (effects: Effect[] | undefined): boolean =>
      (effects ?? []).some((e) => e.type === 'set_view' || e.type === 'game_over' || leads(e.then) || leads(e.else) || leads(e.effects)
        || (e.beats ?? []).some((b) => leads(b.effects)));
    return !!mv && leads(mv.then);
  }

  /** The interaction a verb (no item) on this object runs now: the first whose `when` holds (`take` stands in for Hand). */
  interactionNow(objectId: string, verb: string): Interaction | null {
    const ins = this.objectIndex.get(objectId)?.interactions ?? [];
    return ins.find((i) => (i.verb === verb || (verb === 'hand' && i.verb === 'take')) && !i.item && this.conditionsHold(i.when)) ?? null;
  }

  /**
   * A Move that carries him along a route inside the room (a `traverse` among the effects of the first Move whose
   * `when` holds now: up a ladder onto a ledge, down a rope). The player runs it like a way out instead of walking to
   * the clicked spot, so the walk cursor climbs the ladder as Hand does.
   */
  movesAlong(objectId: string): boolean {
    const obj = this.objectIndex.get(objectId);
    const mv = (obj?.interactions ?? []).find((i) => i.verb === 'move' && this.evaluateConditions(i.when));
    return !!mv && (mv.then ?? []).some((e) => e.type === 'traverse');
  }

  /**
   * setting.exit_hints: the name of the room a Move on this object would take the player to right now (the first Move
   * interaction whose `when` holds, and a `set_view` among its effects, including inside delay_then,
   * conditional_effect and a show_dialogue's choices), or null when it isn't a way out at the moment. A way out that
   * is shut for now (boots on, a locked hour) names its room only if the player has been there (`viewHistory`): a
   * known door keeps its name, and a way out not yet open never names a room still to come (Blackmarsh's bolted grille
   * said "→ The Pipe Chase" on day one: the independent panel's round 25), unless the object says the player can see
   * where it goes (`exit_known`: Follow the Water's lane, blocked by the Cub's fallen tops, daylight at its end).
   */
  exitHint(objectId: string): string | null {
    const obj = this.objectIndex.get(objectId);
    if (!obj) return null;
    const moves = (obj.interactions ?? []).filter((i) => i.verb === 'move');
    if (!moves.length) return null;
    const dest = (effects: Effect[] | undefined): string | null => {
      for (const e of effects ?? []) {
        if (e.type === 'set_view' && e.view) return e.view;
        if (e.type === 'conditional_effect') {
          const d = this.evaluateConditions(e.when) ? dest(e.then) : dest(e.else);
          if (d) return d;
        }
        if (e.type === 'show_dialogue') {   // a door that asks first ("Yard, Mulvaney?"): the first choice that leads out
          for (const c of e.choices ?? []) {
            const d = this.evaluateConditions(c.when) ? dest(c.then) : null;
            if (d) return d;
          }
        }
        const d = dest(e.effects) ?? (e.type === 'play_pose' || e.type === 'start_hiding' || e.type === 'traverse'
          ? dest(e.then) : null);   // delay_then, or after a pose, a way into hiding or a carried walk (a climb, a float)
        if (d) return d;
        for (const b of e.beats ?? []) { const db = dest(b.effects); if (db) return db; }   // a sequence's beats
      }
      return null;
    };
    // The Move that runs now names the room; a way out that is shut for now names the room its later Moves lead to
    // only when the player has already been there, so the hint never gives away a room the game hasn't opened yet.
    const now = moves.find((i) => this.evaluateConditions(i.when));
    let viewId = now ? dest(now.then) : null;
    const seen = (id: string | null) => !!id && (obj.exit_known === true || this.viewHistory.includes(id));
    for (const m of moves) {
      if (viewId) break;
      const d = dest(m.then);
      if (seen(d)) viewId = d;
    }
    if (!viewId || viewId === this._currentViewId) return null;
    const view = this.adventure.views.find((v) => v.id === viewId);
    return view?.name ?? viewId;
  }

  /** The verb one smart click means (setting.simple_verbs): Hand if the thing answers to Hand, Move if it is an exit,
   *  otherwise Look. */
  smartVerb(objectId: string): 'hand' | 'move' | 'look' {
    if (this.hasInteraction(objectId, 'hand') || this.hasInteraction(objectId, 'take')) return 'hand';
    if (this.isExit(objectId)) return 'move';
    return 'look';
  }

  /** Does using `itemId` on this object do something now: run one of its own interactions with an effect beyond words
   *  and sound (a flag, an item, a state, a room, a pose...)? A try that only gets a line (a fallback, or an
   *  answer-only "that won't fit") keeps the item in hand for the next try (ADVENTURE_SCHEMA → Interaction Verbs). */
  itemUseActs(objectId: string, itemId: string): boolean {
    const obj = this.objectIndex.get(objectId);
    const m = obj ? this.findMatchingInteraction(obj.interactions, 'use_item', itemId) : null;
    return !!m && !AdventureEngine.wordsOnly(m.then ?? []);
  }

  private static readonly WORD_EFFECTS = new Set(['message', 'random_message', 'play_sound', 'visual_cue']);

  /** True when these effects only say, play or flash something (nested conditional, delayed and sequenced ones too). */
  private static wordsOnly(effects: unknown): boolean {
    if (!Array.isArray(effects)) return true;
    return effects.every((e) => {
      const x = e as Record<string, unknown>;
      if (!x || typeof x !== 'object') return true;
      if (AdventureEngine.WORD_EFFECTS.has(x.type as string)) return true;
      if (x.type === 'conditional_effect') return AdventureEngine.wordsOnly(x.then) && AdventureEngine.wordsOnly(x.else);
      if (x.type === 'delay_then') return AdventureEngine.wordsOnly(x.effects);
      if (x.type === 'sequence') return Array.isArray(x.beats) && x.beats.every((bt) => AdventureEngine.wordsOnly((bt as Record<string, unknown>)?.effects));
      return false;
    });
  }

  /** Does this object have any interaction for `verb`? */
  hasInteraction(objectId: string, verb: string): boolean {
    const obj = this.adventure.objects.find((o) => o.id === objectId);
    return !!obj && (obj.interactions ?? []).some((i) => i.verb === verb);
  }

  /** The point to face when looking at or using an object: the centre of its sprite or hotspot. */
  getObjectFocus(objectId: string): { x: number; y: number } | null {
    const obj = this.placed(this.objectIndex.get(objectId));
    if (!obj) return null;
    if (obj.sprite) {
      const h = (obj.sprite.frame_height * (obj.sprite.scale ?? 1)) / 0.75; // screen px -> 720-space
      return { x: obj.position.x, y: obj.position.y - h / 2 };
    }
    return { x: obj.position.x + obj.size.width / 2, y: obj.position.y + obj.size.height / 2 };
  }

  /**
   * Where the character should stand to Hand/Use/Move an object in the current walking view,
   * or null if he should interact from where he is (no walk area, or walk_to: false).
   */
  getApproach(objectId: string): StandPoint | null {
    const area = this.getWalkArea();
    const obj = this.placed(this.objectIndex.get(objectId));
    if (!area || !obj || obj.walk_to === false) return null;
    let stand: { x: number; y: number };
    let facing: Facing | undefined;
    // walk_to_variants: the first whose `when` holds stands in for walk_to (afloat high, booted at the foot)
    const walkTo = obj.walk_to_variants?.find((v) => this.evaluateConditions(v.when))?.walk_to ?? obj.walk_to;
    if (walkTo) {
      stand = nearestFloorPoint(area, walkTo);
      facing = walkTo.facing;
    } else {
      const anchor = obj.sprite
        ? { x: obj.position.x, y: obj.position.y }
        : { x: obj.position.x + obj.size.width / 2, y: obj.position.y + obj.size.height };
      stand = nearestFloorPoint(area, anchor);
    }
    if (!facing) {
      const f = this.getObjectFocus(objectId)!;
      facing = facingFromDelta(f.x - stand.x, f.y - stand.y);
    }
    return { x: stand.x, y: stand.y, facing };
  }

  /**
   * The look range that applies to this object in the current view (ADVENTURE_SCHEMA → Look range): its own
   * `look_range`, else the view's, else setting.look_range. Null when there is none: off by default, `false`, a
   * non-walking view (close-ups never walk), an exit, or `walk_to: false` (he never walks to it for any verb).
   */
  getLookRange(objectId: string, verb: 'look' | 'talk' = 'look'): number | null {
    const obj = this.objectIndex.get(objectId);
    if (!obj || !this.getWalkArea() || obj.walk_to === false || this.isExit(objectId)) return null;
    const key = verb === 'talk' ? 'talk_range' : 'look_range';
    const r = obj[key] ?? this.getCurrentView()[key] ?? this.adventure.setting[key];
    return typeof r === 'number' && r > 0 ? r : null;
  }

  /** The talk range for this object (ADVENTURE_SCHEMA → Talk range): `talk_range` found like `look_range`. */
  getTalkRange(objectId: string): number | null { return this.getLookRange(objectId, 'talk'); }

  /**
   * A Look on this object: null when it can run from where he stands (`from`, default his placement), or the floor
   * point where he comes within range on his way to the object's stand point (getApproach), facing it. The player
   * walks him there and runs the look on arrival; any click on the way replaces it, like every walk. A hero in
   * hiding looks from his hiding place (walking would bring him out, and a patrol may be near). A Talk out of range
   * gets him up first (the player shows the hiding pose's exit_steps, then the walk), unless the person answers that
   * talk `in_place`: nobody talks to a face at the door from across the cell.
   */
  getLookApproach(objectId: string, from?: { x: number; y: number }, verb: 'look' | 'talk' = 'look'): StandPoint | null {
    const range = this.getLookRange(objectId, verb);
    const area = this.getWalkArea();
    if (range === null || !area) return null;
    if (this._isHiding && (verb === 'look' || this.actsInPlace(objectId, verb))) return null;
    const stand = this.getApproach(objectId);
    const here = from ?? this.getCharacterPlacement();
    if (!stand || !here) return null;
    if (lookDistance(area, here, stand) <= range) return null;
    const stop = lookStop(area, findPath(area, here, stand), stand, range);
    const f = this.getObjectFocus(objectId)!;
    return { x: stop.x, y: stop.y, facing: facingFromDelta(f.x - stop.x, f.y - stop.y) };
  }

  /** A Talk on this object: like getLookApproach, with its talk range (he walks up to a person to talk). */
  getTalkApproach(objectId: string, from?: { x: number; y: number }): StandPoint | null {
    return this.getLookApproach(objectId, from, 'talk');
  }

  setCharacterOverride(overrides: Partial<CharacterPlacement> | null): void {
    this._characterOverride = overrides;
  }

  getObjectState(objectId: string): string {
    return this.objectStates[objectId] ?? '';
  }

  getInventory(): Item[] {
    return this.inventory
      .map(id => this.itemIndex.get(id))
      .filter((item): item is Item => item !== undefined);
  }

  getInventoryIds(): string[] {
    return [...this.inventory];
  }

  getEquippedItems(): Map<string, string> {
    return new Map(this.equippedItems);
  }

  /** traverse.along: the line object he is on right now (it sinks under him), or null. */
  getLineRider(): string | null { return this._lineRider; }

  /** sprite.glow: whether this object's glow is on now (its `when` holds). */
  isGlowing(obj: AdventureObject): boolean {
    return !!obj.sprite?.glow && this.conditionsHold(obj.sprite.glow.when);
  }

  /** view.foreground: the masks drawn in front right now (their `when` holds). */
  getForeground(view: View = this.getCurrentView()): ForegroundMask[] {
    return (view.foreground ?? []).filter((m) => m.polygon?.length >= 3 && this.conditionsHold(m.when));
  }

  /** view.particles: for each emitter, whether it shows now (its `when` holds). */
  particlesActive(view: View = this.getCurrentView()): boolean[] {
    return (view.particles ?? []).map((e) => this.conditionsHold(e?.when));
  }

  /** view.particles: the emitters showing now. */
  getParticles(view: View = this.getCurrentView()): ParticleEmitter[] {
    const on = this.particlesActive(view);
    return (view.particles ?? []).filter((_, i) => on[i]);
  }

  getEquippedOverlays(): { itemId: string; overlay: import('./types').WearableOverlay }[] {
    const overlays: { itemId: string; overlay: import('./types').WearableOverlay }[] = [];
    for (const [, itemId] of this.equippedItems) {
      const item = this.itemIndex.get(itemId);
      if (item?.wearable) {
        overlays.push({ itemId, overlay: item.wearable });
      }
    }
    return overlays;
  }

  /** Register a callback for state changes that happen outside an action (delayed effects). */
  /** This game is over for good (Main menu, Restart): nothing timed fires any more, and nobody is told of changes. */
  dispose(): void {
    this.epoch++;
    this.held.clear();
    this.lineTurns.clear();
    this.clearLineQueue();
    this.changeListener = null;
  }

  setChangeListener(fn: (() => void) | null): void {
    this.changeListener = fn;
  }

  getFlags(): Readonly<Record<string, string>> {
    return this.flags;
  }

  getNoiseLevel(): number {
    return this._noiseLevel;
  }

  /** The cutscene play_cutscene asked for, waiting for the UI to play it. */
  getCutscene(): { id: string; wake: boolean } | null {
    return this._pendingCutscene ? { id: this._pendingCutscene.id, wake: this._pendingCutscene.wake } : null;
  }

  /** The UI finished (or skipped) the cutscene: apply its `then` effects. Returns whether the wake-up should follow. */
  finishCutscene(): { wake: boolean } {
    const c = this._pendingCutscene;
    this._pendingCutscene = null;
    if (!c) return { wake: false };
    this.epoch++;   // nothing timed before the cutscene carries on after it
    this._messages = [];
    this.runEffects(c.then);
    return { wake: c.wake };
  }

  /** Hold the game clock for a reason (the player: a voiced line is playing) or let it run again. While any hold is on,
   *  or a dialogue or widget is open (or a close-up, with setting.clock.hold_in_closeups), isClockHeld() is true and the
   *  player's clock loop doesn't advance the clock: patrols, cycles and time_after triggers wait. (Tools and tests that
   *  call advanceClock() directly still move it.) */
  holdClock(reason: string, on: boolean): void {
    if (on) this.clockHolds.add(reason); else this.clockHolds.delete(reason);
  }

  isClockHeld(): boolean {
    if (this.clockHolds.size > 0 || this._dialoguePrompt || this._activeWidgetId) return true;
    const v = this.adventure.setting.clock?.hold_in_closeups ? this.adventure.views.find((x) => x.id === this._currentViewId) : undefined;
    return !!v?.back_label && !v.cctv;
  }

  /** Does any event trigger read the game clock (time_after / time_before)? */
  private hasTimeEvents(): boolean {
    if (this.timeEvents == null) {
      this.timeEvents = (this.adventure.events ?? []).some((ev) => /"time_(after|before)"/.test(JSON.stringify(ev.trigger ?? null)));
    }
    return this.timeEvents;
  }

  /** Cancel every delay_then still waiting (leaving a prologue, skipping a scene). */
  /** Counts restarts, undos and cutscenes (everything cancelDelays() and finishCutscene() cut off): the player's own
   *  timed presentation (a hiding pose's exit steps) stops when it changes. */
  getEpoch(): number { return this.epoch; }

  cancelDelays(): void {
    this.epoch++;
  }

  /** Evaluate conditions against the current state (for the UI: tutorial tips that wait for a view). */
  checkConditions(conditions: Condition[] | undefined): boolean {
    return this.evaluateConditions(conditions);
  }

  /** How a message line or voice clip is delivered ("radio", "comms", "telepathic"), if the message effect said. */
  /** The talking-head portrait a line was shown with (message.portrait), or null. */
  getPortrait(text: string): Portrait | null {
    return this.linePortraits.get(text) ?? null;
  }

  /** Who says a line (message.speaker, else its portrait's name), or null. */
  getSpeaker(text: string): string | null {
    return this.lineSpeakers.get(text) ?? this.linePortraits.get(text)?.name ?? null;
  }

  /** Where a line's subtitle sits (message.position): "top" or "bottom" (default). */
  getLinePosition(text: string): 'top' | 'bottom' {
    return this.topLines.has(text) ? 'top' : 'bottom';
  }

  /** A line written with `position: "bottom"` (not just left at the default): its subtitle stays at the foot of the
   *  picture even while setting.subtitle_avoid would lift it off the hero, as a view's subtitle_position "bottom" does. */
  isLineHeldLow(text: string): boolean {
    return this.bottomLines.has(text);
  }

  /** The objects a line is about (message.about), by id: the full-screen subtitle keeps off them. */
  getLineAbout(text: string): string[] {
    return this.lineAbout.get(text) ?? [];
  }

  getLineStyle(textOrVoice: string): { style: 'radio' | 'comms' | 'telepathic'; static?: number } | null {
    return this.lineStyles.get(textOrVoice) ?? null;
  }

  getMessages(): string[] {
    return [...this._messages];
  }

  /** The lines on screen. Setting them logs every line that wasn't already showing in the journal. */
  private get _messages(): string[] { return this._lines; }
  private set _messages(lines: string[]) {
    const old = [...(this._lines ?? [])];
    const fresh: string[] = [];
    for (const line of lines) {
      const i = old.indexOf(line);
      if (i >= 0) old.splice(i, 1);   // already on screen (carried over): logged when it first appeared
      else { this.logLine(line); fresh.push(line); }
    }
    const carried = lines.length - fresh.length > 0;
    this._lines = lines;
    if (fresh.length) this.noteNewLines(fresh, carried);
    else if (!lines.length) { this.talkUntil = 0; this.talkVoice = null; if (this.lineQueue.length) this.scheduleLineFlush(); }   // put away: nothing left to read
  }

  /** Show one more line (and log it; `pin` marks a key line). */
  private say(line: string, pin?: boolean): void {
    this._lines.push(line);
    this.logLine(line, pin);
    this.noteNewLines([line], this._lines.length > 1);
  }

  /** New lines are on screen: they are being said for their reading time (or their voice, see voiceEnded). Lines
   *  added after ones still showing take their turn after them; lines that replace the screen start now. */
  private noteNewLines(lines: string[], after: boolean): void {
    const now = Date.now();
    const read = lineReadingSeconds(lines.join(' ')) * 1000;
    const start = after ? Math.max(this.talkUntil, now) : now;
    this.talkUntil = start + read;
    this.talkFloorMs = lineFloorSeconds(lines.join(' ')) * 1000;
    this.talkVoice = null;   // a message effect sets its voice right after
    this.lineChain = this.talkChain;
    this.skippedLineChains.delete(this.lineChain);
  }

  /** Is a line being said right now: its voice playing, or its words still within their reading time? */
  isTalking(): boolean {
    const now = Date.now();
    if (this.voicePlaying && now - this.voicePlaying.at < MAX_VOICE_MS) return true;
    return this._lines.length > 0 && now < this.talkUntil;
  }

  /** How many timed lines are waiting for the line being said (for tests and the dev panel). */
  getQueuedLines(): string[] {
    return this.lineQueue.map((q) => q.effect.text ?? '');
  }

  // ── Skipping talk ──────────────────────────────────────────────────────────

  /** Run `fn` with `chain` as the chain whose effects are running (its lines belong to it). */
  private inChain<T>(chain: number, fn: () => T): T {
    const outer = this.talkChain;
    this.talkChain = chain;
    try { return fn(); } finally { this.talkChain = outer; }
  }

  /** A player action starts a new chain: its lines, and those its sequences and chained delays say later. */
  private asAction<T>(fn: () => T): T {
    this._dialogueReturn = null;   // a new action: a conversation waiting to come back stays closed
    this._turnAfterPose = null;    // and a turn held for the last action's line is the last action's
    const c = ++this.chainSeq;
    this.playerChain = c;
    return this.inChain(c, fn);
  }

  /** Are the effects running now from a chain whose words the player cut off? */
  private isHushed(): boolean {
    return this.talkChain !== 0 && this.hushedChains.has(this.talkChain);
  }

  /** `staged`: a sequence's beat. Outside any action (a room's on_enter, an event) it still counts, under key -1, so
   *  isAtRest() waits for a staged opening's pause before its first line; a plain delay outside an action doesn't. */
  private addChainWork(chain: number, d: number, staged = false): void {
    const key = chain || (staged ? -1 : 0);
    if (!key) return;
    const n = (this.chainWork.get(key) ?? 0) + d;
    if (n > 0) this.chainWork.set(key, n); else this.chainWork.delete(key);
  }

  /** Has the player's latest action more lines to come (a sequence beat or chained delay still waiting, or a line of
   *  it waiting its turn)? The UI treats the same click again as "next line", never as a restart. */
  isChainBusy(): boolean {
    const c = this.playerChain;
    if (!c || this.hushedChains.has(c)) return false;
    return (this.chainWork.get(c) ?? 0) > 0 || this.lineQueue.some((q) => q.chain === c);
  }

  /** Is the line being said one the player's latest action said? */
  isSayingLastAction(): boolean {
    return this.playerChain !== 0 && this.lineChain === this.playerChain && this.isTalking();
  }

  /** Is the line being said (or about to be) part of a staged moment: a chain with a `lock_input` line? */
  isStagedTalk(): boolean {
    return this.lineChain !== 0 && this.stagedChains.has(this.lineChain);
  }

  /**
   * The player skipped the line being said (a click, Esc, Space or Enter): its words go now (the UI stops its voice),
   * and whatever waited for it carries on: a sequence beat waiting for its voice (`after_voice`, `at_voice`), a timed
   * line waiting its turn. A beat of the player's latest action waiting out a pause (`wait`) comes at once too, unless
   * that action is a staged moment (`lock_input`), whose pauses keep their timing. Nothing is dropped: every effect
   * still applies. `voice`: the clip the UI just stopped.
   */
  skipLine(voice?: string): void {
    const voices = new Set([voice, this.talkVoice, this.voicePlaying?.file].filter((v): v is string => !!v));
    const c = this.playerChain;
    const hurry = c && !this.stagedChains.has(c) ? this.hurries.filter((h) => h.chain === c) : [];
    const shown = new Set(this._messages);
    // an unvoiced line on screen: a beat waiting out its reading time goes on, as a voiced one does when its clip ends
    const read = this.readingWaiters.filter((w) => w.lines.some((l) => shown.has(l)));
    const ties = this.tiesOn(shown, voices);
    if (shown.size || voices.size) this.skippedLineChains.add(this.lineChain);
    this._messages = [];
    this.skipping = true;
    try { for (const v of voices) this.voiceEnded(v); } finally { this.skipping = false; }
    for (const w of read) w.run();
    for (const h of hurry) h.run();
    for (const t of ties) t.skip();
  }

  /** The ends_with_line poses held for one of these lines (on screen, or the voice being said); not a staged
   *  moment's, whose poses keep their own time. */
  private tiesOn(shown: Set<string>, voices: Set<string>): AdventureEngine['poseTies'] {
    return this.poseTies.filter((t) => !t.staged && ([...shown].some((l) => t.texts.has(l)) || [...voices].some((v) => t.voices.has(v))));
  }

  /**
   * The player started something new (a click on a thing or the floor): what his latest action was still to say is
   * dropped. The UI stops the voice being said; the lines its sequences and chained delays would say later go to the
   * journal unsaid, and a beat waiting for one of its voices carries on now. Only the words go: every flag, item,
   * state, score and room change in those beats still applies (on its own timing), so skipping never loses state. A
   * staged moment (a chain with a `lock_input` line) keeps its lines: they can only be skipped one at a time.
   */
  cutTalk(): void {
    const c = this.playerChain;
    // a pose held for a line on screen (an event's as well as an action's) ends with it, as it would on a skip
    const ties = c && this.stagedChains.has(c) ? [] : this.tiesOn(new Set(this._messages), new Set([this.talkVoice].filter((v): v is string => !!v)));
    this._messages = [];
    for (const t of ties) t.cut();
    if (!c || this.stagedChains.has(c) || this.hushedChains.has(c)) return;
    this.hushedChains.add(c);
    for (const q of this.lineQueue) if (q.chain === c) { if (q.effect.text) this.logLine(q.effect.text, q.effect.journal); q.g?.skip(); }
    this.lineQueue = this.lineQueue.filter((q) => q.chain !== c);
    const due = this.voiceWaiters.filter((w) => w.chain === c);
    this.voiceWaiters = this.voiceWaiters.filter((w) => w.chain !== c);
    // a new action decides the same way on every machine: these carry on now everywhere (`now`, not the host's word)
    for (const w of due) (w.now ?? w.run)();
    for (const w of this.readingWaiters.filter((r) => r.chain === c)) (w.now ?? w.run)();
    for (const w of this.poseCuts.filter((r) => r.chain === c)) w.run();
  }

  /** Run effects that a timer (not the player's click) fired: their lines wait for the line being said (deliverLine).
   *  `stale` says when a line queued now no longer makes sense (the room it belongs to was left); nested calls add up. */
  private asTimed<T>(stale: (() => boolean) | null, fn: () => T): T {
    const outer = this.timedStale;
    this.timedDepth++;
    if (stale) this.timedStale = () => outer() || stale();
    try { return fn(); } finally { this.timedDepth--; this.timedStale = outer; }
  }

  /** A line from a timer that isn't a message effect (a patrol warning, a cycle's or pursuer's line). */
  private timedLine(text: string, voice: string | undefined, room: boolean): void {
    const here = this._currentViewId;
    this.asTimed(room ? () => this._currentViewId !== here : null, () =>
      this.applyEffects([{ type: 'message', text, ...(voice ? { voice } : {}) } as Effect]));
  }

  /** A timed line waits its turn: behind the line being said and any lines already waiting. The same words already
   *  waiting are not queued twice (a repeating warning), and the queue keeps only the newest few. */
  private queueLine(e: Effect, g: ReturnType<AdventureEngine['gate']> | null, holder: { q?: AdventureEngine['lineQueue'][number] }): void {
    if (this.lineQueue.some((q) => q.effect.text === e.text)) { g?.skip(); return; }
    const epoch = this.epoch;
    const stale = this.timedStale;
    const chain = this.talkChain;
    const act = this.currentAction();
    const q: (typeof this.lineQueue)[number] = { effect: e, chain, stale: () => epoch !== this.epoch || !!this._gameOver || stale() || this.hushedChains.has(chain) || this.overDeath(act) };
    if (g) { q.g = g; holder.q = q; }
    this.lineQueue.push(q);
    while (this.lineQueue.length > MAX_QUEUED_LINES) this.lineQueue.shift()!.g?.skip();
    this.scheduleLineFlush();
  }

  /** Check the queue again when the line being said is due to end (or, while a voice plays, every second: voiceEnded
   *  calls back as soon as it ends). */
  private scheduleLineFlush(): void {
    if (this.lineTimer) { clearTimeout(this.lineTimer); this.lineTimer = null; }
    if (!this.lineQueue.length) return;
    const wait = this.voicePlaying ? 1000 : Math.max(0, this.talkUntil - Date.now());
    this.lineTimer = setTimeout(() => { this.lineTimer = null; this.flushLines(); }, wait + LINE_GAP_MS);
  }

  /** Say the next waiting line, if nothing is being said; lines that went stale are dropped. */
  private flushLines(): void {
    this.lineQueue = this.lineQueue.filter((q) => { if (!q.stale()) return true; q.g?.skip(); return false; });
    if (!this.lineQueue.length) return;
    if (this.isTalking()) { this.scheduleLineFlush(); return; }
    const next = this.lineQueue[0];
    // following the host: its word says the line now (hostRan), wherever this screen's own voice has got to
    if (next.g) next.g.trigger(); else this.sayQueued(next);
  }

  /** A waiting line's turn has come: it goes on screen, and the next one waits for it. */
  private sayQueued(q: (typeof this.lineQueue)[number]): void {
    const i = this.lineQueue.indexOf(q);
    if (i < 0) return;
    this.lineQueue.splice(i, 1);
    if (q.g) this.lineTurns.delete(q.g.id);   // said at the host's word (or alone): he turns as it is said
    this.inChain(q.chain, () => this.deliverLine(q.effect, true));
    this.changeListener?.();
    this.scheduleLineFlush();
  }

  /** Put a message effect's line on screen and queue its voice. A timed voiced line replaces the lines still on screen
   *  (they have been read: it only comes once nothing is being said), so an opening told in delayed lines never stacks. */
  private deliverLine(e: Effect, timed: boolean, turn = true): void {
    if (!e.text) return;
    if (timed && e.voice && !this.immediateDelays) this._lines = [];
    if (e.lock_input && this.talkChain) this.stagedChains.add(this.talkChain);
    if (e.lock_input) this.lockedTexts.add(e.text);
    // a line with a speaker and no portrait of its own gets the speaker's (setting.speakers), and is named by it
    const own = e.portrait ? (typeof e.portrait === 'string' ? { image: e.portrait } : e.portrait) : null;
    const theirs = own ? null : this.speakerPortrait(e.speaker);
    if (own ?? theirs) this.linePortraits.set(e.text, (own ?? theirs)!); else this.linePortraits.delete(e.text);
    const named = theirs ? theirs.name ?? this.speakerName(e.speaker) : this.speakerName(e.speaker);
    if (named) this.lineSpeakers.set(e.text, named); else this.lineSpeakers.delete(e.text);
    if (turn) this.turnToTalk(e);
    if (e.position === 'top') this.topLines.add(e.text); else this.topLines.delete(e.text);
    if (e.position === 'bottom') this.bottomLines.add(e.text); else this.bottomLines.delete(e.text);
    const about = e.about === undefined ? [] : ([] as string[]).concat(e.about).filter((id) => typeof id === 'string' && id);
    if (about.length) this.lineAbout.set(e.text, about); else this.lineAbout.delete(e.text);
    if (e.style) {
      this.lineStyles.set(e.text, { style: e.style, static: e.static });
      if (e.voice) this.lineStyles.set(e.voice, { style: e.style, static: e.static });
    }
    this.say(e.text, e.journal);
    if (e.voice) { this._pendingSounds.push(e.voice); this.talkVoice = e.voice; }
  }

  /** setting.speakers: a speaker's portrait now (the first variant whose `when` holds, else the default), captioned
   *  with the portrait's own name, else the speaker's `name`, else the speaker id. Null for no speaker, or one with
   *  no portrait. */
  speakerPortrait(speaker?: string | null): Portrait | null {
    const def = speaker ? this.adventure.setting.speakers?.[speaker] : undefined;
    if (!def) return null;
    const p = def.variants?.find((v) => this.evaluateConditions(v.when))?.portrait ?? def.portrait;
    if (!p) return null;
    const pic = typeof p === 'string' ? { image: p } : p;
    return { ...pic, name: pic.name ?? this.speakerName(speaker)! };
  }

  /** The name a speaker is shown by: setting.speakers.<id>.name, else the id itself; undefined for no speaker. */
  speakerName(speaker?: string | null): string | undefined {
    if (!speaker) return undefined;
    const n = this.adventure.setting.speakers?.[speaker]?.name;
    return typeof n === 'string' && n.trim() ? n : speaker;
  }

  /** character.talk_facing: he says his own line facing the camera or side-on instead of with his back to us.
   *  "camera" also turns him from a side his sprite set has no talking frames for, so his mouth always moves. */
  private turnToTalk(e: Effect): void {
    const how = this.adventure.character?.talk_facing;
    if (!how || how === 'as_is' || !this._characterPos) return;
    const placed = this.getCharacterPlacement();
    const now = this._characterPos.facing ?? placed?.facing ?? 'down';
    const set = placed?.frame === undefined ? placed?.sprite_set : undefined;
    const mute = how === 'camera' && now !== 'up' && now !== 'down' && !this.mouthMoves(set, now) && this.mouthMoves(set, 'down');
    if (e.style === 'radio' || e.style === 'telepathic') return;
    const hero = this.adventure.character?.name?.trim().toLowerCase();
    const who = e.speaker ?? (e.portrait === undefined ? undefined : typeof e.portrait === 'string' ? '' : e.portrait.name ?? '');
    if (who !== undefined && (!hero || who.trim().toLowerCase() !== hero)) return;
    // mid-action he is not turned to tell it: a pose object in his place, or one of his own sets playing on him
    // (a slip on the stair, a hand to his mouth) keeps its facing while the line describing it is said over it.
    // "camera": once that pose has played to its end he turns to us for the rest of it (afterPoseTurn), never left
    // telling it side-on or from behind once the deed is done (Follow the Water round 17: the fire heap, the boil)
    // only a pose of his own holds the turn: someone else's reaction (a play_pose with hide_player false, the snake
    // lifting its head, the old man's nod) plays while he turns to tell us about it (Follow the Water round 17)
    if (this._isHiding || this.posingAsHero() || (this._heroPose && this._heroPose.frame === undefined)) {
      if (how === 'camera') this._turnAfterPose = e;
      return;
    }
    // placed now: the decision is made for the side he faces once the pose is over (below)
    if (now !== 'up' && !mute) return;
    const facing = how === 'camera' ? 'down' : this._characterPos.x < 480 ? 'right' : 'left';
    this._characterPos = { ...this._characterPos, facing };
    // said as he walks in through a door (character.walk_in, not yet drawn): the walk ends facing the way the line
    // turned him. The player ends a walk-in on its route's own facing, so a line begun at the door used to leave him
    // side-on for the rest of it, mouth still (Follow the Water polish round 5: 8 s at the Old Reservoir)
    if (this._walkIn) this._walkIn = { ...this._walkIn, end: { ...this._walkIn.end, facing } };
  }

  /** Is a pose of his own showing (a pose object in his place: hide_player not false)? */
  private posingAsHero(): boolean {
    for (const o of this._posing) if (this.heroPoses.has(o)) return true;
    return false;
  }

  /** A line of his was said while a pose played (turnToTalk held its turn): once the pose has played to its end, he
   *  turns now as he would have, unless the game is over (he stays down under the card) or another pose has begun. */
  private afterPoseTurn(): void {
    const e = this._turnAfterPose;
    this._turnAfterPose = null;
    if (!e || this._gameOver || this._isHiding || this.posingAsHero() || this._heroPose) return;
    // only for the rest of the line: a pose held past its line (pose_outlasts_line) ends with the line said, and a
    // turn to us then is a frontal frame popping in before his next deed (Halfmoon's round 24: between the pour and
    // the strike)
    if (typeof e.text === 'string' && !(this.isTalking() && this._lines.includes(e.text))) return;
    this.turnToTalk(e);
  }

  /** Can the hero's sprite set move his mouth facing this way (a talk_overlay, a talk set or mouth points drawn for
   *  it)? The same rules CharacterSprite draws by: a left facing uses the right-facing art, mirrored. */
  private mouthMoves(setName: string | undefined, facing: Facing): boolean {
    const sets = this.adventure.character?.sprite_sets;
    const set = setName ? sets?.[setName] : undefined;
    if (!set) return false;
    const f = facing === 'left' ? 'right' : facing;
    const covers = (dirs: Facing[] | undefined, dflt: Facing[]) => (dirs ?? dflt).includes(f) || (facing === 'left' && (dirs ?? dflt).includes('left'));
    if (set.talk_overlay) return covers(set.talk_overlay.directions, ['down', 'left', 'right']);
    if (set.talk) { const t = sets?.[set.talk]; return !!t && covers(t.directions, ['down', 'left', 'right', 'up']); }
    return !!set.mouth && f !== 'up';
  }

  private logLine(text: string, pin?: boolean): void {
    if (!text || !this.journalLog) return;
    const ls = this.lineStyles?.get(text);
    const view = this._currentViewId;
    const last = this.journalLog[this.journalLog.length - 1];
    if (last && last.text === text && last.view === view && !pin) { last.clock = this._clock; return; }   // the same line again: no repeats
    const entry: JournalEntry = { id: ++this.journalSeq, text, view, clock: this._clock, ...(ls ? { style: ls.style } : {}), ...(pin ? { pinned: true } : {}) };
    this.journalLog.push(entry);
    if (this.journalLog.length > JOURNAL_MAX) this.journalLog.splice(0, this.journalLog.length - JOURNAL_MAX);
    if (pin && !this.journalPinned.some((p) => p.text === text)) {
      this.journalPinned.push({ ...entry });
      if (this.journalPinned.length > JOURNAL_PINNED_MAX) this.journalPinned.splice(0, this.journalPinned.length - JOURNAL_PINNED_MAX);
    }
  }

  /** Whether the adventure has a journal (setting.journal, default on). */
  hasJournal(): boolean {
    return this.adventure.setting.journal !== false;
  }

  /** The journal: key lines (oldest first) and every line shown this game, newest first, with view names. */
  getJournal(): { pinned: (JournalEntry & { viewName: string })[]; recent: (JournalEntry & { viewName: string })[] } {
    const named = (e: JournalEntry) => ({ ...e, viewName: this.viewIndexName(e.view) });
    return { pinned: this.journalPinned.map(named), recent: [...this.journalLog].reverse().map(named) };
  }

  private viewIndexName(id: string): string {
    return this.adventure.views.find((v) => v.id === id)?.name ?? id;
  }

  isGameOver(): boolean {
    return this._gameOver !== null;
  }

  getGameOverResult(): GameOverResult | null {
    return this._gameOver;
  }

  getCurrentPhaseId(): string | null {
    return this._currentPhaseId;
  }

  getAmbientText(): string {
    if (this._currentPhaseId && this.adventure.phases) {
      const phase = this.adventure.phases.find(p => p.id === this._currentPhaseId);
      if (phase?.ambient_text) {
        return phase.ambient_text;
      }
    }
    return this.adventure.setting.ambient_text;
  }

  getViewStack(): string[] {
    return [...this.viewHistory];
  }

  canGoBack(): boolean {
    return this.viewHistory.length > 0;
  }

  getBackLabel(): string | undefined {
    return this.getCurrentView().back_label;
  }

  getAvailableVerbs(objectId: string): string[] {
    const obj = this.objectIndex.get(objectId);
    if (!obj) return ['look'];

    const verbs = new Set<string>();
    verbs.add('look');

    for (const interaction of obj.interactions) {
      if (this.evaluateConditions(interaction.when)) {
        if (interaction.verb === 'use_item') {
          verbs.add('use');
        } else if (interaction.verb) {
          verbs.add(interaction.verb);
        }
      }
    }

    return Array.from(verbs);
  }

  getUsableItems(objectId: string): string[] {
    const obj = this.objectIndex.get(objectId);
    if (!obj) return [];

    const items: string[] = [];
    for (const interaction of obj.interactions) {
      if (
        interaction.verb === 'use_item' &&
        interaction.item &&
        this.inventory.includes(interaction.item) &&
        this.evaluateConditions(interaction.when)
      ) {
        items.push(interaction.item);
      }
    }
    return items;
  }

  /** True when the interaction this click would run is done where he is (`in_place`): the player then neither walks
   *  him over nor, while he hides, shows him getting up, and the engine keeps him hiding. */
  actsInPlace(objectId: string, verb: string, itemId?: string): boolean {
    const obj = this.objectIndex.get(objectId);
    if (!obj) return false;
    const v = verb === 'use' && itemId ? 'use_item' : verb;
    const m = this.findMatchingInteraction(obj.interactions, v, itemId)
      ?? (v === 'hand' ? this.findMatchingInteraction(obj.interactions, 'take', itemId) : null);
    return !!m?.in_place;
  }

  interact(objectId: string, verb: string, itemId?: string): InteractionResult {
    if (this._gameOver) {
      return { success: false, messages: ['The game is over.'], noiseGenerated: 0 };
    }
    return this.asAction(() => this.interactNow(objectId, verb, itemId));
  }

  private interactNow(objectId: string, verb: string, itemId?: string): InteractionResult {

    this._messages = [];
    this._pendingSounds = [];

    const obj = this.objectIndex.get(objectId);
    if (!obj) {
      return { success: false, messages: [this.narrate(`You don't see that here.`)], noiseGenerated: 0 };
    }

    const actualVerb = verb === 'use' && itemId ? 'use_item' : verb;
    // A floor with zones: a Hand or a use is done from its stand spot, so the zone flags are the ones he has there
    // (the player walks him there first; the engine places him itself, so the soft-lock search sees the same)
    if ((actualVerb === 'hand' || actualVerb === 'take' || actualVerb === 'use_item') && this.getWalkArea()?.zones?.length
        && !this.actsInPlace(objectId, verb, itemId)) {
      const ap = this.getApproach(objectId);
      if (ap) { this._characterPos = ap; this.syncZones(); }
    }
    // Doing anything physical brings you out of hiding (looking and talking don't), unless the interaction is done in
    // place (`in_place`: clicking the blanket he lies under asks its question with him still lying there).
    if (actualVerb !== 'look' && actualVerb !== 'talk' && !this.actsInPlace(objectId, verb, itemId)) this.endHiding();

    let matched = this.findMatchingInteraction(obj.interactions, actualVerb, itemId);

    if (!matched && verb === 'hand') {
      matched = this.findMatchingInteraction(obj.interactions, 'take', itemId);
    }

    if (!matched) {
      if (verb === 'look') {
        this._messages = [obj.description];
        this.turnToTalk({ type: 'message', text: obj.description } as Effect);   // his own words: said to us
        return { success: true, messages: [obj.description], noiseGenerated: 0 };
      }
      const item = itemId ? this.itemIndex.get(itemId) : undefined;
      const own = this.fallbackEntry(verb === 'use' ? 'use_item' : verb, undefined, obj.name, item?.name, obj.fallbacks,
        { objectInLine: obj.name_in_line, itemInLine: item?.name_in_line, itemFallback: item?.fallback });
      const msg = own?.text ?? this.narrate(this.defaultFailLine(verb, obj.name));
      // a catch-all is the hero's own line (setting, view and item fallbacks are written in his voice): he turns to
      // say it as he turns for a message effect's (character.talk_facing). An object's own `fallbacks` may be that
      // person answering in his own voice, so those leave him as he stands. Run by the click's command on every
      // screen, so co-op games turn him alike. (The Marguerite's first room: a knife on Odile was said side-on, a
      // Hand on the island with her back to us.)
      if (own?.from !== 'object') this.turnToTalk({ type: 'message', text: msg } as Effect);
      // the line's own reaction (presentation only): the person who answers plays those frames of his sheet once
      if (own?.react?.frames?.length) {
        this.applyEffects([{ type: 'play_animation', object: own.react.object ?? obj.id, frames: own.react.frames,
          ...(own.react.fps ? { fps: own.react.fps } : {}) } as Effect]);
      }
      this.showMessage(msg, own?.voice);
      return {
        success: false,
        messages: [msg],
        noiseGenerated: 0,
      };
    }

    const response = matched.response;
    if (response && (!matched.then || matched.then.length === 0)) {
      this._messages = [response];
      this.goOff(obj, actualVerb);
      return { success: true, messages: [response], noiseGenerated: 0 };
    }

    const messages = this.applyEffects(matched.then);
    this.goOff(obj, actualVerb);
    const noise = matched.noise ?? 0;
    if (noise > 0) {
      this._noiseLevel = Math.min(100, this._noiseLevel + noise);
    }

    this.checkGameEndConditions();

    return { success: true, messages, noiseGenerated: noise };
  }

  navigateToView(viewId: string): void {
    const view = this.adventure.views.find(v => v.id === viewId);
    if (!view) return;

    this.viewHistory.push(this._currentViewId);
    this.posHistory.push(this._characterPos);
    this._currentViewId = viewId;
    this.dropWakePose();
    this._characterPos = null;
    this.syncZones();
    this._messages = [];
  }

  /** The wake-up pose (sprite set "standup": lying in his pod, getting up) belongs to the room he woke in: in any other
   *  room he stands (a jump, an undo or a checkpoint taken mid-wake once left him lying face-down by a door). */
  private dropWakePose(): void {
    if (this._characterOverride?.sprite_set === 'standup') {
      const { sprite_set: _s, frame: _f, ...rest } = this._characterOverride;
      this._characterOverride = Object.keys(rest).length ? rest : null;
    }
  }

  navigateBack(): void {
    const previous = this.viewHistory.pop();
    const prevPos = this.posHistory.pop() ?? null;
    if (previous) {
      this._currentViewId = previous;
      this._characterPos = prevPos;
      this.syncZones();
      this._messages = [];
      this.runEvents();   // stepping back out of a close-up is an action too (an event can notice what was missed)
    }
  }

  getScore(): number { return this._score; }
  /** Bonus points (add_score with `bonus: true`): extras off the main path, never part of setting.max_score. */
  getBonus(): number { return this._bonus; }

  /** setting.secrets: the ids found this game, in the order found. */
  getSecretsFound(): string[] { return [...this._secrets]; }

  /** The points the secrets found this game are worth (their own tally, never the score). */
  getSecretPoints(): number {
    const found = new Set(this._secrets);
    return (this.adventure.setting.secrets ?? []).reduce((n, s) => n + (found.has(s.id) ? s.points ?? 0 : 0), 0);
  }

  /** Secrets found since the last call (for the toast and chime), oldest first; emptied by the call. */
  takeFoundSecrets(): Secret[] {
    if (!this._secretsNew.length) return [];
    const all = this.adventure.setting.secrets ?? [];
    const out = this._secretsNew.map((id) => all.find((s) => s.id === id)).filter((s): s is Secret => !!s);
    this._secretsNew = [];
    return out;
  }

  /** setting.secrets: find every secret whose conditions all hold now (once each). Run with the events, after every
   *  action and clock step. Its line waits its turn like an event's; its chime is the player's (takeFoundSecrets). */
  private checkSecrets(): void {
    const list = this.adventure.setting.secrets;
    if (!list?.length) return;
    for (const sec of list) {
      if (!sec?.id || this._secrets.includes(sec.id)) continue;
      if (!Array.isArray(sec.when) || !sec.when.length || !this.evaluateConditions(sec.when)) continue;
      this._secrets = [...this._secrets, sec.id];
      this._secretsNew = [...this._secretsNew, sec.id];
      if (sec.line?.text && !this._gameOver) {
        this.timedLine(sec.line.text, sec.line.voice, false);
      }
    }
  }


  // ── Meters, cycles, pursuers, checkpoints, sensing, actions ─────────────

  private meterDef(id: string | undefined): Meter | undefined {
    return id ? this.adventure.meters?.find((m) => m.id === id) : undefined;
  }

  /** Change a meter by `delta` (clamped to 0..max), giving any warning it drops past. */
  private changeMeter(id: string, delta: number, messages: string[]): void {
    const m = this.meterDef(id);
    if (!m || !delta) return;
    const before = this.meterValues[id] ?? 0;
    const after = Math.max(0, Math.min(m.max, before + delta));
    this.meterValues[id] = after;
    if (after > 0) this.meterEmptied.delete(id);
    if (after < before && this.evaluateConditions(m.active_when)) {
      for (const w of m.warnings ?? []) {
        if (before > w.at && after <= w.at && after > 0) {
          if (w.message) { messages.push(w.message); this.say(w.message); }
          if (w.sound) this._pendingSounds.push(this.adventure.setting.sounds?.[w.sound] ?? w.sound);
        }
      }
    }
  }

  /** A meter that has run out while active runs its on_empty (once, until refilled). */
  private checkMeters(): void {
    for (const m of this.adventure.meters ?? []) {
      if ((this.meterValues[m.id] ?? 0) > 0 || this.meterEmptied.has(m.id) || !m.on_empty?.length) continue;
      if (!this.evaluateConditions(m.active_when)) continue;
      this.meterEmptied.add(m.id);
      const msgs = this.applyEffects(m.on_empty);
      if (msgs.length) this._messages = [...this._messages.filter((x) => !msgs.includes(x)), ...msgs];
      if (this._gameOver) return;
    }
  }

  /** The meters to draw on the HUD now. */
  getMeters(): MeterView[] {
    return (this.adventure.meters ?? [])
      .filter((m) => this.evaluateConditions(m.visible_when ?? m.active_when))
      .map((m) => ({ id: m.id, label: m.label ?? m.id, value: this.meterValues[m.id] ?? 0, max: m.max, style: m.style ?? 'pips', color: m.color,
        tip: m.tip, perMove: m.cost_per_move, ...(m.pip_value && m.pip_value > 1 ? { pipValue: m.pip_value } : {}),
        // "low" from the meter's own first warning, else a third of its range
        lowAt: m.warnings?.length ? Math.max(...m.warnings.map((w) => w.at)) : Math.ceil(m.max / 3),
        // meter.alert_when: drawn like a low meter while it holds (something is draining it)
        ...(m.alert_when?.length && this.evaluateConditions(m.alert_when) ? { alert: true } : {}) }));
  }

  getMeterValue(id: string): number { return this.meterValues[id] ?? 0; }

  /** After set_view: meter costs, the view's on_enter effects, and pursuers moving a step. */
  private enterView(): string[] {
    const out: string[] = [];
    const view = this.getCurrentView();
    if (!view.back_label) {
      for (const m of this.adventure.meters ?? []) {
        if (m.cost_per_move && this.evaluateConditions(m.active_when)) this.changeMeter(m.id, -m.cost_per_move, out);
      }
    }
    if (view.on_enter?.length) out.push(...this.applyEffects(view.on_enter));
    for (const p of this.adventure.pursuers ?? []) out.push(...this.pursuerStep(p));
    this.comeIn(view);
    return out;
  }

  /** object.enter and object.leave (ADVENTURE_SCHEMA → Coming and going), on coming into `view`: what went off on an
   *  earlier visit is back, and what comes in (`enter`, its `when` holding, shown) runs in to its spot. Presentation
   *  only: the runs are drawn by the player from getObjectMoves(); state is untouched (its spot is where it already is). */
  private comeIn(view: View): void {
    for (const [id, room] of this._away) if (room === view.id) this._away.delete(id);
    if (this.immediateDelays) return;
    for (const id of view.objects) {
      const obj = this.objectIndex.get(id);
      if (!obj?.enter || !obj.sprite || !this.isObjectShown(id)) continue;
      if (obj.enter.when && !this.evaluateConditions(obj.enter.when)) continue;
      const here = this.placed(obj)!;
      const path = enterPath(obj.enter, here.position);
      if (!path) continue;
      const secs = runSeconds(obj.enter, path, this.adventure.character?.walk_speed);
      if (secs <= 0) continue;
      this.startRun(here, obj.enter.sprite, obj.enter.facing, view.id, path, secs, 0, false);
    }
  }

  /** object.leave: after an interaction of `obj` answered `verb`, it goes off if its leave answers that verb, and
   *  the objects its `with` names go off too, each along its own leave path. */
  private goOff(obj: AdventureObject, verb: string): void {
    if (!obj.leave || !sendsOff(obj.leave, verb) || this.immediateDelays) return;
    const view = this.adventure.views.find((v) => v.objects.includes(obj.id));
    if (!view || !this.sendOff(obj, view.id)) return;
    for (const id of leaveWith(obj.leave, obj.id)) {
      const other = view.objects.includes(id) ? this.objectIndex.get(id) : undefined;
      if (other) this.sendOff(other, view.id);
    }
  }

  /** One object's leave run in `room`: false when it can't go (no leave or sprite, hidden, already away). */
  private sendOff(obj: AdventureObject, room: string): boolean {
    const leave = obj.leave;
    if (!leave || !obj.sprite || this._away.has(obj.id) || !this.isObjectShown(obj.id)) return false;
    const here = this.placed(obj)!;
    const path = leavePath(leave, here.position);
    if (!path) return false;
    this._away.set(obj.id, room);
    const secs = runSeconds(leave, path, this.adventure.character?.walk_speed);
    if (secs > 0) this.startRun(here, leave.sprite, leave.facing, room, path, secs, runFade(leave.fade_out, secs), true);
    return true;
  }

  /** A presentation run for the player to draw (like a move_object run), its sprite and facing swapped in. */
  private startRun(obj: AdventureObject, sprite: unknown, facing: unknown, view: string, path: { x: number; y: number }[],
    seconds: number, fadeOut: number, hidden: boolean): void {
    const own = runSprite(sprite, obj.sprite)!;
    const flip = runFlip(facing);
    const shown = { ...obj, sprite: flip === undefined ? own : { ...own, flip } };
    this._objectMoves = [...this._objectMoves.filter((m) => m.object.id !== obj.id),
      { object: shown, view, path, seconds, fadeOut, hidden, startedAt: Date.now() }];
  }

  /** object.leave: has this object gone off this visit (not drawn, takes no clicks)? */
  isAway(objectId: string): boolean { return this._away.has(objectId); }

  /** A pursuer hears the move: it comes a step closer (unless the player moved silently), and hums at a grate when close. */
  private pursuerStep(p: Pursuer): string[] {
    const st = this.pursuerState[p.id] ?? (this.pursuerState[p.id] = { distance: p.start_distance, humming: false, hum: 0 });
    const here = this._currentViewId;
    if (!this.evaluateConditions(p.when) || !p.zone.includes(here)) {
      this.pursuerState[p.id] = { distance: p.start_distance, humming: false, hum: 0 };
      return [];
    }
    const out: string[] = [];
    if (st.humming) {
      // You left the grate before it reached in: it gropes an empty duct and loses you.
      st.humming = false; st.hum = 0; st.distance = p.reset_distance ?? p.start_distance;
      if (p.lost_message) out.push(p.lost_message);
    }
    const silent = !!p.silent_flag && this.flags[p.silent_flag] === 'true';
    if (silent) delete this.flags[p.silent_flag!];
    else st.distance = Math.max(0, st.distance - 1);
    if (p.strike_views.includes(here) && st.distance <= 1) {
      st.humming = true; st.hum = 0;
      if (p.hum_message) out.push(p.hum_message);
      if (p.hum_sound) this._pendingSounds.push(this.adventure.setting.sounds?.[p.hum_sound] ?? p.hum_sound);
    }
    for (const m of out) this.say(m);
    return out;
  }

  /** Pursuers humming at the player's grate: after strike_seconds they reach in, unless he is holding his breath. */
  private advancePursuers(seconds: number): boolean {
    let changed = false;
    for (const p of this.adventure.pursuers ?? []) {
      const st = this.pursuerState[p.id];
      if (!st?.humming) continue;
      if (!p.zone.includes(this._currentViewId) || !this.evaluateConditions(p.when)) { st.humming = false; continue; }
      st.hum += seconds;
      if (p.silent_flag && this.flags[p.silent_flag] === 'true') {
        delete this.flags[p.silent_flag];
        st.humming = false; st.hum = 0; st.distance = p.reset_distance ?? p.start_distance;
        if (p.lost_message) this.timedLine(p.lost_message, undefined, true);
        changed = true;
        continue;
      }
      if (st.hum >= (p.strike_seconds ?? 4)) {
        st.humming = false; st.hum = 0; st.distance = p.reset_distance ?? p.start_distance;
        const here = this._currentViewId;
        const msgs = this.asTimed(() => this._currentViewId !== here, () => this.applyEffects(p.on_strike));
        if (msgs.length) this._messages = msgs;
        this.checkGameEndConditions();
        return true;
      }
    }
    return changed;
  }

  /** Moves a pursuer needs to reach the player, and whether it is humming at his grate. */
  getPursuer(id: string): { distance: number; humming: boolean } | null {
    const st = this.pursuerState[id];
    return st ? { distance: st.distance, humming: st.humming } : null;
  }

  /** The phase a cycle is in now ('' while its `when` doesn't hold). */
  getCyclePhase(id: string, t: number = this._clock): string {
    const c = this.adventure.cycles?.find((x) => x.id === id);
    if (!c || !c.phases.length || !this.evaluateConditions(c.when)) return '';
    const period = c.phases.reduce((a, ph) => a + ph.seconds, 0);
    if (period <= 0) return c.phases[0].id;
    let u = (((t + (c.offset ?? 0)) % period) + period) % period;
    for (const ph of c.phases) { if (u < ph.seconds) return ph.id; u -= ph.seconds; }
    return c.phases[c.phases.length - 1].id;
  }

  /** How far through its period a cycle is now, 0..1. */
  getCycleProgress(id: string, t: number = this._clock): number {
    const c = this.adventure.cycles?.find((x) => x.id === id);
    if (!c) return 0;
    const period = c.phases.reduce((a, ph) => a + ph.seconds, 0);
    if (period <= 0) return 0;
    return ((((t + (c.offset ?? 0)) % period) + period) % period) / period;
  }

  /** Cycle phase changes heard in the player's view (sound and message). */
  private advanceCycles(): boolean {
    let changed = false;
    for (const c of this.adventure.cycles ?? []) {
      const ph = this.getCyclePhase(c.id);
      if (this.cyclePhaseSeen[c.id] === ph) continue;
      const first = this.cyclePhaseSeen[c.id] === undefined;
      this.cyclePhaseSeen[c.id] = ph;
      if (first || !ph || !c.views?.includes(this._currentViewId)) continue;
      const def = c.phases.find((x) => x.id === ph);
      if (def?.sound) { this._pendingSounds.push(this.adventure.setting.sounds?.[def.sound] ?? def.sound); changed = true; }
      // after whatever line is being said, never in its place (it used to wipe the hero's line mid-read)
      if (def?.message) { this.timedLine(def.message, undefined, true); changed = true; }
    }
    return changed;
  }

  /** The frame a sprite object shows now when its frames are chosen by state or a cycle (undefined = animate as usual). */
  getSpriteFrame(obj: AdventureObject): number | undefined {
    const sp = obj.sprite;
    if (!sp) return undefined;
    const f = sp.frame_when?.find((x) => this.evaluateConditions(x.when));
    if (f) return f.frame;
    if (sp.sync_cycle) return Math.min(sp.columns - 1, Math.floor(this.getCycleProgress(sp.sync_cycle) * sp.columns));
    return undefined;
  }

  /** True when the current view has sprites driven by a cycle (the UI then redraws every frame). */
  hasCycleSprites(): boolean {
    return this.getVisibleObjects().some((o) => !!o.sprite?.sync_cycle);
  }

  /** The UI reports where the character is drawn and whether he is walking (sensing patrols use it). */
  setLivePosition(pos: { x: number; y: number } | null, moving: boolean): void {
    this.livePos = pos; this.liveMoving = moving;
  }

  private inShadow(pt: { x: number; y: number }): boolean {
    const area = this.getWalkArea();
    return (area?.shadows ?? []).some((poly) => {
      let inside = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const [xi, yi] = poly[i], [xj, yj] = poly[j];
        if ((yi > pt.y) !== (yj > pt.y) && pt.x < ((xj - xi) * (pt.y - yi)) / (yj - yi) + xi) inside = !inside;
      }
      return inside;
    });
  }

  /** The saved zone start, if any. */
  getCheckpoint(): { id: string; label: string; noUndo: boolean } | null {
    const c = this._checkpoint;
    return c ? { id: c.id, label: c.label, noUndo: c.noUndo } : null;
  }

  /** Back to the start of the zone (after a death). */
  restoreCheckpoint(): boolean {
    const cp = this._checkpoint;
    if (!cp) return false;
    this.restore(cp.snap);
    this._checkpoint = cp;
    return true;
  }

  /** Words for the direction from one map square to another. */
  private static direction(dx: number, dy: number): string {
    const ns = dy < 0 ? 'north' : dy > 0 ? 'south' : '';
    const ew = dx > 0 ? 'east' : dx < 0 ? 'west' : '';
    if (ns && ew) return Math.abs(dy) >= 2 * Math.abs(dx) ? ns : Math.abs(dx) >= 2 * Math.abs(dy) ? ew : ns + ew;
    return ns || ew || 'right here';
  }

  /** The sense effect: what is within reach (screens through exits), with directions from map_xy. */
  private sense(e: Effect): string {
    const radius = e.radius ?? 2;
    const reach = typeof e.bonus === 'object' && this.evaluateConditions(e.bonus.when) ? Math.max(radius, e.bonus.radius) : radius;
    // breadth-first over the exits
    const start = this._currentViewId;
    const dist = new Map<string, number>([[start, 0]]);
    let frontier = [start];
    for (let d = 1; d <= reach; d++) {
      const next: string[] = [];
      for (const v of frontier) {
        this.isNeighbour(v, v); // builds the index
        for (const n of this.neighbourIndex?.get(v) ?? []) if (!dist.has(n)) { dist.set(n, d); next.push(n); }
      }
      frontier = next;
    }
    const here = this.adventure.views.find((v) => v.id === start)?.map_xy;
    const parts: string[] = [];
    for (const k of e.kinds ?? []) {
      let views = k.views ?? [];
      if (k.patrol) {
        const p = this.adventure.patrols?.find((x) => x.id === k.patrol);
        const leg = p && this.patrolLeg(p);
        views = leg ? p!.stops[leg.stop].views : [];
      }
      let best: { v: string; d: number } | null = null;
      for (const v of views) {
        const d = dist.get(v);
        if (d !== undefined && (!best || d < best.d)) best = { v, d };
      }
      if (!best) continue;
      const at = this.adventure.views.find((v) => v.id === best!.v)?.map_xy;
      const dir = here && at ? AdventureEngine.direction(at[0] - here[0], at[1] - here[1]) : '';
      const away = best.d === 0 ? 'right here' : best.d === 1 ? 'one screen away' : `${best.d} screens away`;
      parts.push(`${k.label}${dir && best.d > 0 ? ` to the ${dir}` : ''}, ${away}.`);
    }
    return parts.length ? parts.join(' ') : (e.text ?? this.narrate('You hold your breath and listen. Nothing but the ship.'));
  }

  /** setting.actions that can be used now. */
  getActions(): PlayerAction[] {
    return (this.adventure.setting.actions ?? []).filter((a) => this.evaluateConditions(a.when));
  }

  /** Run a setting.actions button. */
  runAction(id: string): InteractionResult {
    const a = this.getActions().find((x) => x.id === id);
    if (!a || this._gameOver) return { success: false, messages: [], noiseGenerated: 0 };
    this._messages = [];
    this._pendingSounds = [];
    const messages = this.applyEffects(a.effects);
    this.checkGameEndConditions();
    return { success: true, messages, noiseGenerated: 0 };
  }

  /** The open rhythm widget's phrases and timing. */
  /** A keypad's prompt as it reads now: the first of `prompt_variants` whose conditions hold, else `prompt`. */
  widgetPrompt(w: PuzzleWidget): string | undefined {
    const cfg = w.config;
    return (cfg.prompt_variants ?? []).find((v) => this.evaluateConditions(v.when ?? []))?.prompt ?? cfg.prompt;
  }

  getRhythmSetup(): RhythmSetup | null {
    const w = this.getActiveWidget();
    if (!w || w.widget_type !== 'rhythm') return null;
    const cfg = w.config as unknown as RhythmConfig;
    const phrases = [...(cfg.phrases ?? [])];
    for (const x of cfg.extra_phrases ?? []) if (this.evaluateConditions(x.when)) phrases.push(x.pattern);
    const fails = this.widgetAttempts[w.id] ?? 0;
    const slow = cfg.slow_after !== undefined && fails >= cfg.slow_after ? (cfg.slow_factor ?? 1.5) : 1;
    return {
      phrases, beatMs: (cfg.beat_ms ?? 700) * slow, longMs: cfg.long_ms ?? 300, maxErrors: cfg.max_errors ?? 3,
      hint: !!cfg.hint_when?.length && this.evaluateConditions(cfg.hint_when), config: cfg,
      reference: cfg.reference?.image && this.evaluateConditions(cfg.reference.when ?? []) ? cfg.reference.image : undefined,
    };
  }

  /** The rhythm widget finished: run on_solve, or count a failed attempt and run on_fail. Closes the widget. */
  finishRhythm(solved: boolean): string[] {
    const w = this.getActiveWidget();
    if (!w) return [];
    this._activeWidgetId = null;
    this._messages = [];
    let msgs: string[];
    if (solved) {
      this.solvedWidgets[w.id] = true;
      msgs = this.applyEffects(w.on_solve ?? []);
    } else {
      this.widgetAttempts[w.id] = (this.widgetAttempts[w.id] ?? 0) + 1;
      msgs = this.applyEffects(w.on_fail ?? []);
    }
    this.checkGameEndConditions();
    return msgs;
  }

  // ── Game clock and patrols ──────────────────────────────────────────────

  /** Seconds of play so far. */
  getClock(): number { return this._clock; }
  /** follow: the host's clock, which this game's clock is set to before it takes the host's next steps. A clock
   *  step names the timed work it schedules from the clock (advanceClock), so the two must agree to the bit: a
   *  guest whose clock had come apart by a hair named an event's delay differently and waited for it forever. */
  followClock(t: number): void {
    if (this.timing === 'follow' && Number.isFinite(t) && t >= 0) this._clock = t;
  }

  isHiding(): boolean { return this._isHiding; }

  /** Come out of hiding (the player starts walking). */
  stopHiding(): void { this.endHiding(); }

  /** Walks the player has started (noteWalk): a pose or scripted walk begun before one finds, when it ends, that
   *  the player walked off, and its `then` keeps its deeds without walking him back (dropHeroMoves). */
  private walkSeq = 0;
  /** The player starts a walk of his own (a click on the floor or on a thing he walks to): the player calls it,
   *  in every co-op screen alike, since each replays the same command. Presentation and timing only, never state. */
  noteWalk(): void { this.walkSeq++; }

  /** The hiding pose's way out (object.exit_steps) for the player to show before a walk: its steps whose sprite
   *  objects are in this room, or null (not hiding, no pose, no steps). Read it before stopHiding(); it changes
   *  nothing, the steps are presentation only (the hiding still ends at once). */
  getHidingExit(): { steps: { object: AdventureObject; seconds: number; sound?: string }[] } | null {
    if (!this._isHiding || !this._hidePose) return null;
    const here = new Set(this.getCurrentView().objects ?? []);
    const steps = (this.objectIndex.get(this._hidePose)?.exit_steps ?? []).flatMap((st) => {
      const o = here.has(st.object) ? this.placed(this.objectIndex.get(st.object)) : undefined;
      return o?.sprite && st.seconds > 0 ? [{ object: o, seconds: st.seconds, ...(st.sound ? { sound: this.adventure.setting.sounds?.[st.sound] ?? st.sound } : {}) }] : [];
    });
    return steps.length ? { steps } : null;
  }

  /** Hiding ends (walking, a physical action, stop_hiding): put away the pose shown in his place. */
  private endHiding(): void {
    this.endHeroPose();
    this._isHiding = false;
    this._poseOnly = false;
    if (this._hidePose) { this.objectVisibility[this._hidePose] = false; this._hidePose = null; }
  }

  /** Show one of the hero's poses (a start_hiding object, a play_pose step, or a show_object/play_animation of
   *  either): every other hero pose still showing is put away first, so the hero is never drawn twice (lying on the
   *  bunk and kneeling at the bowl at once). While he hides, the new pose becomes the one shown in his place; if he
   *  isn't hiding (a bare show_object of a pose), the pose takes his place until it is hidden again, so the character
   *  and the pose are never both drawn. */
  private showHeroPose(o: string): void {
    for (const p of this.heroPoses) if (p !== o && this.objectVisibility[p]) { this.objectVisibility[p] = false; this._posing.delete(p); }
    if (this._hidePose && this._hidePose !== o) this.objectVisibility[this._hidePose] = false;
    if (!this._isHiding) { this._isHiding = true; this._poseOnly = true; }
    this._hidePose = o;
    this.objectVisibility[o] = true;
  }

  /** The hero's poses being shown right now (at most one: showHeroPose). */
  /** The `also` objects of a hero pose under way that are showing (Tilly's Pepper-less floor under the ride): the
   *  player fades them in with the pose's own figure, after the hero has faded out (poseFade.ts). */
  getPoseAlsoShown(): string[] {
    return [...this._poseAlso.keys()].filter((o) => this.objectVisibility[o]);
  }

  getHeroPosesShown(): string[] {
    return [...this.heroPoses].filter((p) => this.objectVisibility[p]);
  }

  /** Run `fn` after `seconds`, like delay_then: at once under immediateDelays (the soft-lock search), otherwise on a
   *  timer that a restart, undo or cutscene (the epoch) cancels; then redraw. */
  private later(seconds: number, fn: () => void): void {
    if (this.immediateDelays) { fn(); return; }
    const epoch = this.epoch;
    this.timer(() => {
      if (epoch !== this.epoch) return;
      fn();
      this.checkGameEndConditions();
      this.changeListener?.();
    }, seconds * 1000);
  }

  /** Timed work the engine has scheduled and not yet run (delays, sequence beats, traverse ends): isBusy() counts it. */
  private pendingWork = 0;
  /** Sequence beats still to come of a staged moment (a sequence that says a `lock_input` line): isLockedMoment(). */
  private lockedWork = 0;
  /** play_poses begun in a staged moment's beat, still playing (their `then` not run yet): part of the moment. Kept
   *  per epoch, so a pose a restore or a room's cutscene dropped can't hold clicks for ever. */
  private lockedPoses = { epoch: -1, n: 0 };
  /** Depth of a staged moment's beat being applied (runSequence, a sequence that says a lock_input line). */
  private lockedDepth = 0;
  /** The words of every `lock_input` line said so far: one of them on screen and still being said is part of the
   *  moment (isLockedMoment), even once the beat that said it was the last. */
  private lockedTexts = new Set<string>();

  /**
   * Is a staged moment still playing out: a sequence that says a `lock_input` line (an opening's first lines, a
   * climax) with beats still to come, in any chain, an on_enter's or an event's included? The UI holds a click that
   * would move the hero until it is over (heldClick.ts), so a click in a pause between locked lines can't walk him off
   * mid-scene and leave the scene's own pose to play out where he went (Follow the Water's panel round 21).
   * Also part of the moment (the Marguerite's round 16: two short gaps let a click walk her off the stern mid-climax):
   * a play_pose begun in one of its beats, until its `then` has run (a `then` that starts the next locked sequence
   * carries the moment on with no gap), and a `lock_input` line still waiting its turn behind the line being said.
   */
  isLockedMoment(): boolean {
    if (this.lockedWork > 0 || (this.lockedPoses.epoch === this.epoch && this.lockedPoses.n > 0)) return true;
    if (this._pendingCutscene?.locked) return true;   // a cutscene a staged moment started, still playing
    // a lock_input line still waiting its turn behind the line being said (a staged moment's last beat ran, its line
    // queued behind Teo's): the moment isn't over until it has been said (the Marguerite's round 16)
    if (this.lineQueue.some((q) => q.effect.lock_input === true && !q.stale())) return true;
    // a lock_input line still being said, the moment's last beat already run ("His name. Teo, I'm coming up.": a Look
    // on the hull cut it; the Marguerite's round 17): the moment ends when its last locked line has been said
    if (this.isTalking() && this._lines.some((l) => this.lockedTexts.has(l))) return true;
    // the moment is over: forget its words, so the same words said later without `lock_input` (a Look that repeats
    // a line of the climax) are never taken for part of a moment (the Marguerite's round 18)
    this.lockedTexts.clear();
    return false;
  }
  /** setTimeout that isBusy() knows about (unless `ambient`: a delay_then marked ambient, a nudge that may come
   *  later, which keeps nothing busy: saves, the code banner and automated tests don't wait for it). */
  private timer(fn: () => void, ms: number, ambient = false): ReturnType<typeof setTimeout> {
    if (!ambient) this.pendingWork++;
    const act = this.currentAction();
    const g = this.gate('later', () => {
      if (!ambient) this.pendingWork--;
      const was = this.timerAction;
      this.timerAction = act;
      try { fn(); } finally { this.timerAction = was; }
    });
    return setTimeout(() => g.trigger(), ms);
  }

  /**
   * Is the game still playing out something the player didn't just click: a line being said or waiting its turn, a
   * delay, a sequence beat, a cutscene or traverse the UI hasn't started, a hero on a line? Automated playtests wait
   * for false (with the UI's own window.__uiBusy) instead of sleeping a fixed time. Clock-driven things (patrols,
   * cycles, clock events) don't count: they never end. `lines: false` leaves out the words (a line being said, lines
   * waiting their turn, beats waiting for a voice), so a test can read a line while it is still on screen.
   */
  isBusy(opts: { lines?: boolean } = {}): boolean {
    const words = opts.lines !== false && (this.isTalking() || this.lineQueue.length > 0 || this.voiceWaiters.length > 0);
    return words || this.pendingWork > 0 || !!this._pendingCutscene || !!this._traverse || !!this._walkIn || this._lineRider !== null
      || this.getObjectMoves().length > 0;
  }

  /**
   * Is the game at rest: nothing said or waiting its turn, no sequence beat or chained delay still to come, no pose,
   * traverse, walk-in, cutscene or object run playing, no conversation or puzzle open, not over? Unlike isBusy() it
   * ignores plain timers (a kettle due in a minute, an idea held back for 45 s), which can run for a long time. The UI
   * shows a reached password (setting.passwords) only at rest, so a code never pops up in the middle of a moment.
   */
  isAtRest(): boolean {
    if (this.isTalking() || this.lineQueue.length > 0 || this.voiceWaiters.length > 0 || this.voiceStarters.length > 0) return false;
    if (this.chainWork.size > 0 || this._posing.size > 0) return false;
    for (const h of this.held.values()) if (h.due) return false;   // follow: its time has come here, not the host's word yet
    if (this._pendingCutscene || this._traverse || this._walkIn || this._lineRider !== null || this.getObjectMoves().length > 0) return false;
    return !this._dialoguePrompt && !this._activeWidgetId && !this._gameOver;
  }

  /**
   * May a saved game be taken now (setting.saves: the autosave and ☰ Save game)? A snapshot holds the state, never the
   * timed work still to come: a delay's effects, a sequence's next beats, a pose's or walk's `then`, a cutscene's.
   * restore() drops that work, so a save taken mid-moment comes back with the moment half played and nothing left to
   * finish it (a climax with nothing to click, an item that was to land a beat later lost for good; the Tinker's
   * build, Dec 28 2026). So a save waits until the game is at rest (isAtRest), no staged moment holds clicks
   * (isLockedMoment), no pose plays and no timer the engine set is still to run (isBusy: delays, beats, walk ends,
   * object runs), no conversation is waiting to come back (show_dialogue.return), and the game isn't over.
   */
  canSave(): boolean {
    if (this._posing.size > 0 || (this._heroPose && this._heroPose.frame === undefined)) return false;   // a held last frame is state
    return !this._gameOver && !this._dialogueReturn && this.isAtRest() && !this.isLockedMoment() && !this.isBusy();
  }

  /** Is something staged being shown now: a pose in someone's place, one of the hero's own sets played on him, a
   *  traverse or walk-in the UI has still to take, a ride along a line, an object's run? Words and timers don't count.
   *  (Skip intro waits for it before it skips a locked line, so a line said under a pose is skipped where the pose
   *  ends, as it would have ended.) */
  isStaging(): boolean {
    return this._posing.size > 0 || (!!this._heroPose && this._heroPose.frame === undefined) || !!this._traverse || !!this._walkIn
      || this._lineRider !== null || this.getObjectMoves().length > 0;
  }

  /** The UI tells the engine a voice clip has started playing: timed lines wait until it ends (voiceEnded/voiceStopped). */
  voiceStarted(voice: string): void {
    this.voicePlaying = { file: voice, at: Date.now() };
    this.voiceHeardAt.set(voice, Date.now());
    if (this.voiceHeardAt.size > 32) this.voiceHeardAt.delete(this.voiceHeardAt.keys().next().value!);
    const due = this.voiceStarters.filter((w) => w.voice === voice);
    if (!due.length) return;
    this.voiceStarters = this.voiceStarters.filter((w) => !due.includes(w));
    for (const w of due) w.run();
  }

  /** The UI cut a voice clip off (the player's click started another): nothing is being said by it any more, but a
   *  sequence beat waiting for it (`after_voice`) still waits (for its reading time). The line it belongs to is done. */
  voiceStopped(voice?: string): void {
    if (this.voicePlaying && (!voice || voice === this.voicePlaying.file)) this.voicePlaying = null;
    // the line's turn ends with its voice, but not before its words could be read (lineFloorSeconds); lines put away
    // (a skip, a new action) have no turn left (talkUntil is 0)
    if (this.talkVoice && (!voice || voice === this.talkVoice)) {
      const heard = this.voiceHeardAt.get(this.talkVoice);
      this.talkUntil = Math.min(this.talkUntil, Math.max(Date.now(), heard === undefined ? 0 : heard + this.talkFloorMs));
      this.talkVoice = null;
    }
    this.scheduleLineFlush();
  }

  /** The UI tells the engine a voice clip has finished (or failed, or was cut off): a sequence beat waiting for it
   *  (`after_voice`) carries on. Without a file, every waiting beat carries on. */
  voiceEnded(voice?: string): void {
    this.voiceStopped(voice);
    const due = this.voiceWaiters.filter((w) => !voice || w.voice === voice);
    if (!due.length) return;
    // following the host: the waiting beats are its to run (each takes itself off the list when it does)
    if (this.timing !== 'follow') this.voiceWaiters = this.voiceWaiters.filter((w) => !due.includes(w));
    for (const w of due) w.run();
  }

  /** sequence: run the beats from `i` on. Beats due at once run now (their lines are returned); the first one that
   *  must wait is scheduled, and it schedules the rest when it runs. `view` stops the remaining beats when the player
   *  has left it. `voice` is the clip of the previous beat's voiced line (for `after_voice`), `said` its text. */
  private runSequence(beats: SequenceStep[], i: number, view: string | null, voice: string | null, said: string): string[] {
    const out: string[] = [];
    // the action whose talk this is: later beats run in it (a skip hurries them, a new action hushes their words)
    const chain = this.talkChain;
    const hushed = () => chain !== 0 && this.hushedChains.has(chain);
    // a staged moment (a sequence that says a `lock_input` line, the opening's included): its beats still to come
    // count in lockedWork, so the UI holds a click that would move the hero until the moment is over
    const locked = AdventureEngine.saysLockedLine(beats) || AdventureEngine.lockedSequences.has(beats);
    const work = (d: number) => { this.addChainWork(chain, d, true); if (locked) this.lockedWork += d; };
    for (; i < beats.length; i++) {
      const b = beats[i];
      const wait = Math.max(0, b.wait ?? 0);
      // a hushed chain's lines were never said: its beats don't wait for their voices
      const forVoice = !!b.after_voice && !!voice && !this.immediateDelays && !hushed();
      // after an unvoiced line, `after_voice` waits its reading time (the same time the line is shown for)
      const forReading = !!b.after_voice && !voice && !!said && !this.immediateDelays && !hushed();
      if (!this.immediateDelays && b.at_voice != null && i > 0 && !hushed()) {
        // a mark inside the previous beat's voiced line: that many seconds after its clip starts (from now, when the
        // line was said, re-timed when the clip reports it has started), and at the latest when the clip ends
        const epoch = this.epoch;
        // the mark's beat has waited; a later `after_voice` beat still waits for the same line (its clip goes on)
        const rest = beats.map((x, j) => (j === i ? { ...x, at_voice: undefined, keep_voice: true } : x));
        if (locked) AdventureEngine.lockedSequences.add(rest);
        let done = false, ended = false, timer: ReturnType<typeof setTimeout> | null = null;
        this.pendingWork++;
        work(1);
        // v 1: the clip ended first (a later after_voice beat need not wait); 0: the mark's time came
        const g = this.gate('mark', (v) => { if (v === 1) ended = true; goNow(); });
        const go = () => g.trigger(0);
        const goNow = () => {
          if (done) return;
          done = true;
          this.pendingWork--;
          work(-1);
          if (timer) clearTimeout(timer);
          this.voiceWaiters = this.voiceWaiters.filter((w) => w.run !== end);
          this.voiceStarters = this.voiceStarters.filter((w) => w.run !== restart);
          if (epoch !== this.epoch) return;
          if (view && this._currentViewId !== view) return;
          this.inChain(chain, () => this.asTimed(view ? () => this._currentViewId !== view : null, () => this.runSequence(rest, i, view, ended ? null : voice, ended ? '' : said)));
          this.checkGameEndConditions();
          this.changeListener?.();
        };
        const mark = Math.max(0, b.at_voice) * 1000;
        const startAt = this.voicePlaying && voice && this.voicePlaying.file === voice ? this.voicePlaying.at : Date.now();
        const arm = (from: number) => { if (timer) clearTimeout(timer); timer = setTimeout(go, Math.max(0, from + mark - Date.now())); };
        const restart = () => arm(Date.now());
        const end = () => g.trigger(1);   // the clip ended first: a later after_voice beat need not wait
        arm(startAt);
        if (voice) {
          this.voiceWaiters.push({ voice, run: end, chain, now: () => g.now(1) });
          if (!(this.voicePlaying && this.voicePlaying.file === voice)) this.voiceStarters.push({ voice, run: restart });
        }
        return out;
      }
      if (!this.immediateDelays && (wait > 0 || forVoice || forReading)) {
        const epoch = this.epoch;
        const rest = beats.map((x, j) => (j === i ? { ...x, wait: 0, after_voice: false } : x));   // beat i has waited
        if (locked) AdventureEngine.lockedSequences.add(rest);
        const go = () => {
          if (epoch !== this.epoch) return;
          if (view && this._currentViewId !== view) return;
          // a line in a timed beat waits for the line being said (a voiced one then replaces the lines on screen)
          this.inChain(chain, () => this.asTimed(view ? () => this._currentViewId !== view : null, () => this.runSequence(rest, i, view, null, '')));
          this.checkGameEndConditions();
          this.changeListener?.();
        };
        const afterWait = () => {
          if (wait <= 0) { go(); return; }
          // a pause skipLine can cut short (the player asked for the next line)
          let fired = false;
          const g = this.gate('wait', () => fireNow());
          const fire = () => g.trigger();
          const entry = { chain, run: () => fire() };
          const fireNow = () => {
            if (fired) return;
            fired = true;
            clearTimeout(t);
            this.pendingWork--;
            work(-1);
            this.hurries = this.hurries.filter((h) => h !== entry);
            go();
          };
          this.pendingWork++;
          work(1);
          const t = setTimeout(fire, wait * 1000);
          if (chain) this.hurries.push(entry);
        };
        if (forVoice) {
          // never stuck: if the clip never reports back (muted, blocked, missing), carry on after its reading time
          let done = false;
          this.pendingWork++;
          work(1);
          const g = this.gate('voice', () => {
            if (done) return;
            done = true;
            // following: the host's voice has ended, so the line has here too, whatever this screen's clip is doing
            // (it started a moment later); else the next beat's lines would wait for it here and not on the host's
            if (this.timing === 'follow') this.voiceStopped(voice!);
            this.voiceWaiters = this.voiceWaiters.filter((w) => w.run !== ended);
            this.pendingWork--; work(-1); afterWait();
          });
          const once = () => g.trigger();
          // the clip ended: the next beat still waits until the words could be read (lineFloorSeconds: a quick voice
          // never takes its caption away before then; a playtester, Dec 27 2026, found replies gone too soon). A skip,
          // a new action (cutTalk's `now`) and a game following the host's word don't wait.
          // from when its clip was heard starting (voiceStarted); a clip never heard to start doesn't hold anything
          const ended = () => {
            const heard = this.voiceHeardAt.get(voice!);
            const left = heard === undefined ? 0 : heard + lineFloorSeconds(said) * 1000 - Date.now();
            if (left > 20 && !this.skipping && this.timing !== 'follow' && !hushed() && !this.immediateDelays) setTimeout(once, left);
            else once();
          };
          this.voiceWaiters.push({ voice: voice!, run: ended, chain, now: () => g.now() });
          const readSeconds = lineReadingSeconds(said);
          setTimeout(once, readSeconds * 1000);
        } else if (forReading) {
          // the previous beat's line has no voice: wait as long as it takes to read (skippable like a voiced wait)
          let done = false;
          const lines = said.split('\n');
          const g = this.gate('read', () => onceNow());
          const once = () => g.trigger();
          const entry = { chain, lines, run: () => once(), now: () => g.now() };
          const onceNow = () => {
            if (done) return;
            done = true;
            clearTimeout(t);
            this.pendingWork--;
            work(-1);
            this.readingWaiters = this.readingWaiters.filter((w) => w !== entry);
            afterWait();
          };
          this.pendingWork++;
          work(1);
          this.readingWaiters.push(entry);
          const t = setTimeout(once, lineReadingSeconds(lines.join(' ')) * 1000);
        } else afterWait();
        return out;
      }
      if (view && this._currentViewId !== view) return out;
      this.beatSaid = null;
      this.beatUnvoiced = [];
      this.stagedDepth++;
      if (locked) this.lockedDepth++;
      try { out.push(...this.applyEffects(b.effects ?? [])); } finally { this.stagedDepth--; if (locked) this.lockedDepth--; }
      // the voiced line this beat said: a top-level message, or one inside a conditional_effect's branch
      const line = this.beatSaid ?? (b.effects ?? []).find((d) => d.type === 'message' && d.voice);
      if (line || !(b as SequenceStep & { keep_voice?: boolean }).keep_voice) {
        voice = hushed() ? null : line?.voice ?? null;
        // no voice: the unvoiced lines it said, whose reading time a later `after_voice` beat waits
        said = line?.text ?? (hushed() ? '' : this.beatUnvoiced.join('\n'));
      }
    }
    return out;
  }

  /** start_hiding with `steps`: the way into a hiding pose. Each step's sprite object is shown in his place in turn
   *  (a hiding pose itself while it shows, so a click to walk gets him up from it with its own exit_steps), then the
   *  hiding pose (`object`; none: he is out of sight) and `then`. It goes on only while he is still hiding in the
   *  step it showed and no newer start_hiding has begun (`run`): a walk, a physical action, stop_hiding, a play_pose
   *  or another hiding ends it, and `then` never runs. On later() like play_pose, so at once in the soft-lock search. */
  private enterHiding(run: number, steps: PoseStep[], pose: string | null, then: Effect[], ownSpeed?: number): string[] {
    const out: string[] = [];
    const key = `hide:${this._currentViewId}:${steps.map((st) => st.object).join('>')}`;
    const fast = this.replaySpeed(key, ownSpeed);
    const full = steps.reduce((n, st) => n + st.seconds, 0);
    const still = (o: string) => run === this._hideRun && this._isHiding && this._hidePose === o;
    const show = (st: PoseStep) => {
      this.showHeroPose(st.object!);
      this._posing.add(st.object!);
      this.poseSpeeds.set(st.object!, fast);
      if (st.sound) this._pendingSounds.push(this.adventure.setting.sounds?.[st.sound] ?? st.sound);
    };
    const settle = (last: string) => {
      this.seenPoses.add(key);
      this._posing.delete(last);
      if (pose) this.showHeroPose(pose);
      else { this.objectVisibility[last] = false; this._hidePose = null; }
      // a line after the way in waits for the line being said, like play_pose's `then`
      if (then.length) out.push(...this.asTimed(null, () => this.applyEffects(then)));
    };
    const step = (i: number) => {
      const cur = steps[i].object!;
      this.later(steps[i].seconds / fast, () => {
        if (!still(cur)) { this._posing.delete(cur); return; }
        if (i + 1 < steps.length) {
          this._posing.delete(cur);
          show(steps[i + 1]);
          step(i + 1);
        } else if (fast > 1) this.afterLine(full - full / fast, () => { if (still(cur)) settle(cur); else this._posing.delete(cur); });
        else settle(cur);
      });
    };
    show(steps[0]);
    step(0);
    return out;
  }

  /** play_pose: show each step's sprite object in turn (in the hero's place while he hides, unless hide_player is
   *  false), the `also` objects for the whole pose, then put everything away, bring him back and run `then`. If he
   *  came out of hiding meanwhile (he walked off), the remaining steps are skipped; `then` still runs.
   *  A step with `sprite_set` plays one of his own sets on him where he stands (getCharacterPlacement draws him in it):
   *  it ends as the pose does, or when he walks, acts, hides or changes room. If the game has ended by then, or ends
   *  in `then`, he stays on the set's last frame under the end card. */
  private playPose(run: { steps: PoseStep[]; also: string[]; hero: boolean; then: Effect[]; insteadOf?: string[]; speed?: number; endsWithLine?: boolean; lines?: { texts: string[]; voices: string[] } }): string[] {
    const key = `pose:${this._currentViewId}:${run.steps.map((st) => st.object ?? `set ${st.sprite_set}`).join('>')}`;
    const fast = this.replaySpeed(key, run.speed);
    // begun in a staged moment's beat (Marguerite's MARCHAND struck on the plates, its `then` the rest of the scene):
    // the pose is part of the moment, so a click that would walk her off is held until its `then` has run (and the
    // sequence it starts, if that says a locked line, holds on from there with no gap)
    const holdsMoment = this.lockedDepth > 0 && !this.immediateDelays;
    if (holdsMoment) {
      if (this.lockedPoses.epoch !== this.epoch) this.lockedPoses = { epoch: this.epoch, n: 0 };
      this.lockedPoses.n++;
    }
    const holdEpoch = this.epoch;
    const releaseMoment = () => { if (holdsMoment && this.lockedPoses.epoch === holdEpoch) this.lockedPoses.n = Math.max(0, this.lockedPoses.n - 1); };
    const full = run.steps.reduce((n, st) => n + st.seconds, 0);
    const death = this.stageDeath(run.then);
    const walkAt = this.walkSeq;   // a walk of the player's since: `then` keeps its deeds, never walks him back
    for (const o of run.also) { this.objectVisibility[o] = true; if (run.hero) this._poseAlso.set(o, (this._poseAlso.get(o) ?? 0) + 1); }
    // what the pose stands in for (the sleeping cat while her peek plays): put away now, back when it ends
    const stoodIn = (run.insteadOf ?? []).filter((o) => this.objectVisibility[o]);
    for (const o of stoodIn) this.objectVisibility[o] = false;
    const sets = this.adventure.character?.sprite_sets ?? {};
    let heroRun = -1;   // the _heroPoseRun of the set this pose put on him
    let inPlace: string | null = null;   // the object step this pose showed in his place last
    const show = (st: PoseStep) => {
      if (st.sprite_set) {
        // on the hero himself: an object pose of this play_pose in his place is put away first, so he is drawn
        if (inPlace && this._hidePose === inPlace) this.endHiding();
        inPlace = null;
        this._heroPose = fast > 1 ? { set: st.sprite_set, speed: fast } : { set: st.sprite_set };
        heroRun = ++this._heroPoseRun;
      } else if (st.object) {
        const o = st.object;
        if (run.hero) { this.endHeroPose(); this._isHiding = true; this.showHeroPose(o); this._hidePose = o; inPlace = o; }
        this.objectVisibility[o] = true;
        this._posing.add(o);
        this.poseSpeeds.set(o, fast);
      }
      if (st.sound) this._pendingSounds.push(this.adventure.setting.sounds?.[st.sound] ?? st.sound);
    };
    const still = (st: PoseStep) => st.sprite_set
      ? heroRun === this._heroPoseRun && this._heroPose?.set === st.sprite_set
      : !run.hero || (this._isHiding && this._hidePose === st.object);
    const putAway = (st: PoseStep) => {
      if (!st.object) return;   // a hero set: the next step (or the end) replaces it
      this.objectVisibility[st.object] = false;
      this._posing.delete(st.object);
    };
    /** Hold the hero on the set's last frame (the game ended under the pose). */
    const hold = (set: string) => {
      const ss = sets[set];
      this._heroPose = { set, frame: Math.max(0, (ss?.columns ?? 1) - 1) };
      heroRun = this._heroPoseRun;
    };
    const out: string[] = [];
    // steps[].effects: run as the step shows (or at_frame frames in), once; a pose cut short runs the rest at its end
    const ran = new Set<number>();
    const cue = (i: number, timed: boolean) => {
      const st = run.steps[i];
      if (ran.has(i) || !st?.effects?.length) return;
      ran.add(i);
      const msgs = timed ? this.asTimed(null, () => this.applyEffects(st.effects!)) : this.applyEffects(st.effects!);
      if (!timed) out.push(...msgs);
    };
    const cueStep = (i: number, timed: boolean) => {
      const st = run.steps[i];
      if (!st?.effects?.length) return;
      const fps = st.sprite_set ? sets[st.sprite_set]?.frame_rate ?? 6 : this.objectIndex.get(st.object ?? '')?.sprite?.frame_rate ?? 0;
      const at = st.at_frame && fps > 0 ? Math.min(st.at_frame / fps, st.seconds) : 0;
      if (at > 0) this.later(at / fast, () => cue(i, true)); else cue(i, timed);
    };
    let ended = false;
    let cutEntry: { chain: number; run: () => void } | null = null;
    let actionCut: { chain: number; run: () => void } | null = null;
    let cutGate: { drop: () => void } | null = null;
    let tie: AdventureEngine['poseTies'][number] | null = null;
    // cut short by a new action (cutTalk), not a skip: the player has just clicked somewhere else, so its `then` keeps
    // its deeds without walking him back (Tilly's round 7: the kneel at Biscuit, cut by a click on the shelf, walked
    // her back to the pouf over the walk to the shelf)
    let cutByAction = false;
    const finish = (last: PoseStep, skipped = false) => {
      if (ended) return;
      ended = true;
      if (cutEntry) { const e = cutEntry, a = actionCut; this.hurries = this.hurries.filter((h) => h !== e); this.poseCuts = this.poseCuts.filter((h) => h !== a); }
      if (tie) { const t = tie; this.poseTies = this.poseTies.filter((x) => x !== t); }
      if (!skipped) cutGate?.drop();
      // watched to the end (not cut short by a walk, a room change or a skipped line): next time it may play faster
      if (still(last) && !skipped) this.seenPoses.add(key);
      for (let i = 0; i < run.steps.length; i++) cue(i, true);
      let held: string | null = null;
      const ranOut = still(last);   // played to its end, not cut short by a walk, a room change or another pose
      if (last.sprite_set) {
        if (still(last)) {
          // the game ended while he fell: he stays down under the card
          if (this._gameOver) hold(last.sprite_set);
          else { held = last.sprite_set; this.endHeroPose(); }
        }
      } else if (last.object) {
        this.objectVisibility[last.object] = false;
        this._posing.delete(last.object);
        if (run.hero && this._hidePose === last.object) this.endHiding();
      }
      // a `then` that goes straight on into another pose of his (directly or at the end of a traverse: knocked back a
      // stride, then spun round) keeps the turn for the last pose's end, so he isn't turned to us between deeds and
      // then left side-on by the next one (the Marguerite's polish round 8: Sully's knock)
      if (ranOut && !chainsHeroPose(run.then)) this.afterPoseTurn(); else if (!ranOut) this._turnAfterPose = null;
      for (const o of run.also) {
        this.objectVisibility[o] = false;
        if (run.hero) { const n = (this._poseAlso.get(o) ?? 1) - 1; if (n > 0) this._poseAlso.set(o, n); else this._poseAlso.delete(o); }
      }
      for (const o of stoodIn) this.objectVisibility[o] = true;
      const room = this._currentViewId;
      // a line after the pose waits for the line being said (a voiced one then replaces the lines on screen)
      out.push(...this.asTimed(null, () => {
        const before = this._gameOver;
        const msgs = this.applyEffects(this.walkSeq !== walkAt || cutByAction ? dropHeroMoves(run.then) : run.then);
        // `then` ended the game in the same room: the death card shows him on the set's last frame
        if (held && !before && this._gameOver && this._currentViewId === room && !this._isHiding) hold(held);
        this.unstageDeath(death);
        return msgs;
      }));
      releaseMoment();
    };
    let shown = 0;   // the step being shown (ends_with_line cuts the pose short there)
    const step = (i: number) => {
      const cur = run.steps[i];
      this.later(cur.seconds / fast, () => {
        if (ended) return;
        if (i + 1 < run.steps.length && still(cur)) {
          shown = i + 1;
          putAway(cur);
          show(run.steps[i + 1]);
          cueStep(i + 1, true);
          step(i + 1);
        } else if (fast > 1 && still(cur)) this.afterLine(full - full / fast, () => finish(cur));
        else finish(cur);
      });
    };
    // ends_with_line: the pose follows the line it is held for, whatever started it. A skip of that line (or of any
    // line of the action that started it), or a new action, ends the pose now; the host's word decides. Begun after
    // its line was already skipped (or its action's words cut off), with no line of its own still to come, it has
    // nothing left to hold for and ends as it begins: deeds and `then` in order, as at its end (Tilly's kneel at
    // Biscuit, begun as her walk to the pouf ends, after the purr line was skipped)
    const chain = this.talkChain;
    if (run.endsWithLine && !this.immediateDelays) {
      const own = run.lines ?? { texts: [], voices: [] };
      if (!own.texts.length && (this.hushedChains.has(chain) || this.skippedLineChains.has(chain))) {
        cutByAction = this.hushedChains.has(chain);
        finish(run.steps[0], true);
        return out;
      }
      let fired = false;
      const g = this.gate('wait', () => finish(run.steps[shown], true));
      const fire = (byAction: boolean) => { if (fired) return; fired = true; if (byAction) cutByAction = true; g.trigger(); };
      cutGate = g;
      if (chain) {
        cutEntry = { chain, run: () => fire(false) };
        this.hurries.push(cutEntry);
        actionCut = { chain, run: () => fire(true) };
        this.poseCuts.push(actionCut);
      }
      // the lines it is held for: its own (after it in its list, or said by its steps), and the line of the same
      // chain on screen as it begins (said just before it: "I take it down…", then the pose)
      const texts = new Set(own.texts), voices = new Set(own.voices);
      if (this.lineChain === chain) {
        for (const l of this._lines) texts.add(l);
        if (this.talkVoice) voices.add(this.talkVoice);
      }
      tie = { texts, voices, staged: chain !== 0 && this.stagedChains.has(chain), skip: () => fire(false), cut: () => fire(true) };
      this.poseTies.push(tie);
    }
    show(run.steps[0]);
    cueStep(0, false);
    step(0);
    return out;
  }

  /** Where the play_pose figures being shown in this room stand: each step sprite's anchor (its feet, bottom
   *  centre) in 960x720 units. The full-screen subtitles move to the top while one stands under them. */
  getPoseFeet(): { x: number; y: number }[] {
    const here = new Set(this.getCurrentView().objects ?? []);
    const out: { x: number; y: number }[] = [];
    for (const id of this._posing) {
      const o = this.objectIndex.get(id);
      if (!o || !here.has(id) || !this.objectVisibility[id]) continue;
      out.push({ x: o.position.x, y: o.position.y });
    }
    return out;
  }

  /** Where the pose he hides in (start_hiding.object: kneeling at a bowl, lying in a bunk) stands in this room: its
   *  sprite's anchor (feet, bottom centre) in 960x720 units, or null when he isn't hiding or it isn't shown here.
   *  setting.subtitle_avoid reads it while he hides, since his own spot is not where he is drawn then. */
  getHidePoseFeet(): { x: number; y: number } | null {
    const id = this._isHiding ? this._hidePose : null;
    if (!id || !this.objectVisibility[id] || !(this.getCurrentView().objects ?? []).includes(id)) return null;
    const o = this.objectIndex.get(id);
    return o ? { x: o.position.x, y: o.position.y } : null;
  }

  /** Game-clock time of a patrol's first sweep, or null if it hasn't started (first_after, `when` never held yet). */
  private patrolFirst(p: Patrol): number | null {
    const shift = this.patrolShift[p.id] ?? 0;
    if (p.first_after == null) return (p.first_at ?? p.period) + shift;
    const start = this.patrolStarted[p.id];
    return start == null ? null : start + p.first_after + shift;
  }

  /** Where a patrol is in its cycle at time t, relative to a room (default: the one the player is in). */
  private patrolStatus(p: Patrol, t: number = this._clock, view: string = this._currentViewId): {
    sweep: number; u: number; here: boolean; approaching: boolean; stop: number;
  } | null {
    if (!this.patrolsEnabled || !p.period || !p.stops?.length) return null;
    if (!this.evaluateConditions(p.when)) return null;
    const first = this.patrolFirst(p);
    if (first == null || t < first - (p.warn_seconds ?? 5)) return null;
    const warn = p.warn_seconds ?? 5;
    // The sweep under way, and the next one (whose warning may already have started).
    for (const sweep of [Math.floor((t - first) / p.period), Math.floor((t - first) / p.period) + 1]) {
      if (sweep < 0) continue;
      const u = t - (first + sweep * p.period);
      for (let i = 0; i < p.stops.length; i++) {
        const s = p.stops[i];
        if (!s.views.includes(view)) continue;
        if (u >= s.enter && u < s.leave) return { sweep, u, here: true, approaching: false, stop: i };
        if (u >= s.enter - warn && u < s.enter) return { sweep, u, here: false, approaching: true, stop: i };
      }
    }
    return null;
  }

  /** Is `a` next door to `b` (a room with an exit into the other)? */
  private isNeighbour(a: string, b: string): boolean {
    if (!this.neighbourIndex) {
      const idx = new Map<string, Set<string>>();
      const link = (x: string, y: string) => { if (x === y) return; if (!idx.has(x)) idx.set(x, new Set()); idx.get(x)!.add(y); };
      const targets = (effects: Effect[] | undefined, out: string[]) => {
        for (const e of effects ?? []) {
          if (e.type === 'set_view' && e.view) out.push(e.view);
          targets(e.then, out); targets(e.else, out); targets(e.effects, out);
          for (const b of e.beats ?? []) targets(b.effects, out);
        }
        return out;
      };
      for (const v of this.adventure.views) {
        for (const id of v.objects ?? []) {
          const o = this.objectIndex.get(id);
          for (const it of o?.interactions ?? []) {
            if (it.verb !== 'move') continue;
            for (const to of targets(it.then, [])) { link(v.id, to); link(to, v.id); }
          }
        }
      }
      this.neighbourIndex = idx;
    }
    return !!this.neighbourIndex.get(a)?.has(b);
  }

  /** The room the player is in: a close-up sub-view (one with a back_label) counts as the room it was opened from. */
  private playerRoom(): string {
    let id = this._currentViewId;
    for (let i = this.viewHistory.length - 1; i >= 0; i--) {
      const v = this.adventure.views.find((x) => x.id === id);
      if (!v?.back_label) break;
      id = this.viewHistory[i];
    }
    return id;
  }

  /** The leg of the sweep under way, if a patrol is walking through some room right now. */
  private patrolLeg(p: Patrol, t: number = this._clock): { sweep: number; stop: number } | null {
    if (!this.patrolsEnabled || !p.period || !p.stops?.length || !this.evaluateConditions(p.when)) return null;
    const first = this.patrolFirst(p);
    if (first == null || t < first) return null;
    const sweep = Math.floor((t - first) / p.period);
    const u = t - (first + sweep * p.period);
    const stop = p.stops.findIndex((s) => u >= s.enter && u < s.leave);
    return stop < 0 ? null : { sweep, stop };
  }

  /**
   * Move the game clock on by `seconds` and run the patrols: a warning (sound + message) when one is
   * about to come into the player's room, its enter sound when it does, and on_caught when it has had
   * him in plain sight for notice_seconds. Returns true when something changed that needs a redraw.
   */
  advanceClock(seconds: number): boolean {
    if (this._gameOver || seconds <= 0) return false;   // the player's loop checks isClockHeld() before calling this
    this._clock += seconds;
    // timed work a clock step schedules (an event's delay) is named from the clock, the same on every machine
    return this.timing === 'none' ? this.clockStep(seconds) : this.withGateScope(`k${this._clock}`, () => this.clockStep(seconds));
  }

  private clockStep(seconds: number): boolean {
    let changed = this.advanceCycles();
    if (this.hasTimeEvents()) {
      const before = this._messages.length;
      this.runEvents();
      if (this._gameOver) return true;
      if (this._messages.length !== before || this._pendingSounds.length) changed = true;
    }
    if (this.advancePursuers(seconds)) { if (this._gameOver) return true; changed = true; }
    for (const p of this.adventure.patrols ?? []) {
      if (p.first_after != null && this.patrolStarted[p.id] == null && this.evaluateConditions(p.when)) this.patrolStarted[p.id] = this._clock;
      const st = this.patrolStatus(p);
      // Heard through the wall: it comes into a room next door to the player's.
      if (p.nearby_sound && !st) {
        const leg = this.patrolLeg(p);
        const key = leg && `${p.id}:${leg.sweep}:${leg.stop}`;
        if (leg && key && !this.patrolHeard.has(key)) {
          this.patrolHeard.add(key);
          const room = this.playerRoom();
          const stop = p.stops[leg.stop];
          if (!stop.views.includes(room) && stop.views.some((v) => this.isNeighbour(v, room))) {
            this._pendingSounds.push(this.adventure.setting.sounds?.[p.nearby_sound] ?? p.nearby_sound);
            const nv = stop.nearby_voice ? this.adventure.setting.sounds?.[stop.nearby_voice] ?? stop.nearby_voice : undefined;
            if (stop.nearby_message) this.timedLine(stop.nearby_message, nv, true);   // waits for the line being said
            else if (nv) this._pendingSounds.push(nv);
            changed = true;
          }
        }
      }
      if (!st) { this.patrolSeen[p.id] = 0; continue; }
      const key = `${p.id}:${st.sweep}:${st.stop}`;
      const stop = p.stops[st.stop];
      if (st.approaching && !this.patrolWarned.has(key)) {
        this.patrolWarned.add(key);
        const text = stop.warn_message ?? p.warn_message;
        // the warning sound and cue come at once; its words wait for the line being said (in this room only)
        if (p.warn_sound) this._pendingSounds.push(this.adventure.setting.sounds?.[p.warn_sound] ?? p.warn_sound);
        const voice = stop.warn_message ? stop.warn_voice : (stop.warn_voice ?? p.warn_voice);
        if (text) this.timedLine(text, voice ? this.adventure.setting.sounds?.[voice] ?? voice : undefined, true);
        if (p.warn_cue) this._screenCue = { shake: p.warn_cue.shake ?? 2, color: p.warn_cue.color ?? [255, 30, 20],
          seconds: p.warn_cue.seconds ?? p.warn_seconds ?? 5, seq: ++this._screenCueSeq };
        changed = true;
      }
      if (st.here) {
        if (!this.patrolEntered.has(key)) {
          this.patrolEntered.add(key);
          this.patrolWarned.add(key);
          if (p.enter_sound) this._pendingSounds.push(this.adventure.setting.sounds?.[p.enter_sound] ?? p.enter_sound);
          changed = true;
        }
        let safe = this._isHiding || (stop.safe_when?.length ? this.evaluateConditions(stop.safe_when) : false);
        if (!safe && stop.sense) {
          // A sensing patrol only notices you close by, while you move (if so), when not masked, and out of the shadows.
          const me = this.livePos ?? this.getCharacterPlacement();
          const it = this.getPatrolSightings().find((x) => x.id === p.id);
          const near = !!me && !!it && Math.hypot(me.x - it.x, me.y - it.y) <= stop.sense.radius;
          const masked = !!stop.sense.masked_when?.length && this.evaluateConditions(stop.sense.masked_when);
          const still = stop.sense.only_while_moving && !this.liveMoving;
          safe = !near || masked || !!still || (!!me && this.inShadow(me));
        }
        this.patrolSeen[p.id] = safe ? 0 : (this.patrolSeen[p.id] ?? 0) + Math.min(seconds, 0.25); // a jump in the clock never counts as being seen for long
        if (this.patrolSeen[p.id] >= (p.notice_seconds ?? 1.5) && !this.patrolSpared.has(key)) {
          this.patrolSeen[p.id] = 0;
          const room = this._currentViewId;
          const msgs = this.asTimed(() => this._currentViewId !== room, () => this.applyEffects(p.on_caught ?? []));
          if (msgs.length) this._messages = msgs;
          this.checkGameEndConditions();
          // A catch that doesn't end the game (a grace, a bribe) lets him go for the rest of this visit.
          if (!this._gameOver) this.patrolSpared.add(key);
          return true;
        }
      } else {
        this.patrolSeen[p.id] = 0;
      }
    }
    return changed;
  }

  /** Patrol units walking through the player's room right now (or through `viewId`, seen on a security feed),
   *  with where to draw them. */
  getPatrolSightings(viewId?: string): PatrolSighting[] {
    const out: PatrolSighting[] = [];
    for (const p of this.adventure.patrols ?? []) {
      const st = this.patrolStatus(p, this._clock, viewId ?? this._currentViewId);
      if (!st?.here) continue;
      const s = p.stops[st.stop];
      const path = s.path?.length ? s.path : [[480, 600] as [number, number]];
      const f = Math.max(0, Math.min(1, (st.u - s.enter) / Math.max(0.001, s.leave - s.enter)));
      // even pace along the whole route
      const lens = path.slice(1).map((q, i) => Math.hypot(q[0] - path[i][0], q[1] - path[i][1]));
      const total = lens.reduce((a, b) => a + b, 0);
      let d = f * total, x = path[0][0], y = path[0][1];
      for (let i = 0; i < lens.length; i++) {
        if (d <= lens[i] || i === lens.length - 1) {
          const k = lens[i] ? Math.min(1, d / lens[i]) : 1;
          x = path[i][0] + (path[i + 1][0] - path[i][0]) * k;
          y = path[i][1] + (path[i + 1][1] - path[i][1]) * k;
          break;
        }
        d -= lens[i];
      }
      const left = s.leave - st.u;
      const opacity = s.fade_out ? Math.max(0, Math.min(1, left)) : 1;
      out.push({ id: p.id, sprite: p.sprite, shadow: p.shadow, x, y, flip: !!s.flip, opacity });
    }
    return out;
  }

  /** The transition sound the last set_view asked for, once (undefined = use the view's default). */
  /** The route of the last traverse effect (for the UI to animate), once. The engine has already moved him to its end. */
  /** The walk-in route after going through a door (character.walk_in), once. The engine already has him at its end. */
  takeWalkIn(): { path: StandPoint[]; end: StandPoint } | null {
    const t = this._walkIn; this._walkIn = null; return t;
  }

  /** He came in at `at`: walk a few steps toward the middle of the floor (character.walk_in). Sets _walkIn. */
  private planWalkIn(at: StandPoint): void {
    const cfg = this.adventure.character?.walk_in;
    const area = this.getWalkArea();
    if (!cfg || !area) return;
    // into the room = toward the middle of the floor (its area centroid; findPath snaps it onto the floor)
    let cx = 0, cy = 0, a2 = 0;
    const f = area.floor;
    for (let i = 0; i < f.length; i++) {
      const [x0, y0] = f[i], [x1, y1] = f[(i + 1) % f.length];
      const c = x0 * y1 - x1 * y0;
      a2 += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c;
    }
    if (Math.abs(a2) < 1) return;
    const centre = { x: cx / (3 * a2), y: cy / (3 * a2) };
    const want = (typeof cfg === 'number' ? cfg : 140) * depthScaleAt(area, at.y, at.x);
    const route = findPath(area, at, centre);
    const len = pathLength(route);
    if (len < 12) return;                              // he's already at the room's resting spot
    const d = Math.max(Math.min(want, len), Math.min(len, 30));
    const { pt, leg } = pointAlong(route, d);
    const path = [...route.slice(0, leg), pt].map((p) => ({ x: Math.round(p.x), y: Math.round(p.y) }));
    if (path.length < 2) return;
    const a = path[path.length - 2], b = path[path.length - 1];
    const end: StandPoint = { x: b.x, y: b.y, facing: facingFromDelta(b.x - a.x, b.y - a.y) };
    this._characterPos = end;
    this._walkIn = { path, end };
  }

  takeTraverse(): { path: StandPoint[]; seconds?: number; sprite_set?: string; end: StandPoint; along?: string; route_facing?: Facing; fade_out?: number } | null {
    const t = this._traverse; this._traverse = null; return t;
  }

  /** A camera_zoom effect waiting for the player to animate (once). */
  takeCameraZoom(): { focus: [number, number]; zoom: number; seconds: number } | null {
    const c = this._cameraZoom; this._cameraZoom = null; return c;
  }

  takeTransitionSound(): string | null | undefined {
    const s = this._transitionSound; this._transitionSound = undefined; return s;
  }

  /** Changes each time play_animation restarts this object's sprite. */
  getAnimationRun(objectId: string): number { return this.animationRuns[objectId] ?? 0; }
  /** play_animation `frames`: the one-shot this object's current run plays before its own loop, while it is still
   *  playing (`fallbackFps`: the sprite's own frame rate, used when the effect gave no `fps`); once it has played out,
   *  undefined, so coming back to the room shows the loop, not the reaction again. */
  getAnimationOnce(objectId: string, fallbackFps = 6): { frames: number[]; fps: number } | undefined {
    const o = this.animationOnce[objectId];
    if (!o) return undefined;
    const fps = o.fps ?? (fallbackFps > 0 ? fallbackFps : 6);
    return Date.now() - o.at <= (o.frames.length / fps) * 1000 + 250 ? { frames: o.frames, fps } : undefined;
  }

  /** The view's lighting now: the first lighting_variants entry whose conditions hold, else ambient_lighting. */
  getLighting(view: { ambient_lighting?: unknown; lighting_variants?: { when: Condition[]; lighting: unknown }[] } = this.getCurrentView()) {
    const v = (view.lighting_variants ?? []).find((x) => this.evaluateConditions(x.when));
    return (v ? v.lighting : view.ambient_lighting) as View['ambient_lighting'];
  }

  /** The view's sprite filter now: the first lighting_variants entry whose conditions hold, if it has a sprite_filter of
   *  its own, else the view's sprite_filter (a lamp lit warms the hero and the sprites with the room). */
  getSpriteFilter(view: { sprite_filter?: string; lighting_variants?: { when: Condition[]; sprite_filter?: string }[] } = this.getCurrentView()): string | undefined {
    const v = (view.lighting_variants ?? []).find((x) => this.evaluateConditions(x.when));
    return v?.sprite_filter ?? view.sprite_filter;
  }

  combineItems(itemA: string, itemB: string): InteractionResult {
    if (this._gameOver) {
      return { success: false, messages: ['The game is over.'], noiseGenerated: 0 };
    }
    return this.asAction(() => this.combineNow(itemA, itemB));
  }

  private combineNow(itemA: string, itemB: string): InteractionResult {

    this._messages = [];

    if (!this.inventory.includes(itemA) || !this.inventory.includes(itemB)) {
      return { success: false, messages: [this.narrate("You don't have those items.")], noiseGenerated: 0 };
    }

    const combo = this.adventure.combinations?.find(c => {
      const ids = c.items;
      return (
        (ids[0] === itemA && ids[1] === itemB) ||
        (ids[0] === itemB && ids[1] === itemA)
      );
    });

    if (!combo) {
      const own = this.adventure.views.find((v) => v.id === this._currentViewId)?.fallbacks?.combine;
      const pool = own?.length ? own : this.adventure.setting.fallbacks?.combine;
      const named = (id: string) => this.itemIndex.get(id)?.name ?? id;
      const name = (id: string) => AdventureEngine.inLine(named(id), this.itemIndex.get(id)?.name_in_line);
      const got = pool?.length ? AdventureEngine.fallbackText(this.pick(pool)) : null;
      const line = got?.text
        ? got.text.replace(/\{a\}/g, name(itemA)).replace(/\{b\}/g, name(itemB)).replace(/\{A\}/g, named(itemA)).replace(/\{B\}/g, named(itemB))
        : "Those items can't be combined.";
      this.showMessage(line, got?.text ? got.voice : undefined);
      return { success: false, messages: [line], noiseGenerated: 0 };
    }

    if (combo.conditions && !this.evaluateConditions(combo.conditions)) {
      return { success: false, messages: [this.narrate("You can't do that yet.")], noiseGenerated: 0 };
    }

    if (combo.consumes) {
      this.inventory = this.inventory.filter(id => id !== itemA && id !== itemB);
    }

    if (!this.inventory.includes(combo.result)) {
      this.inventory.push(combo.result);
    }

    const noise = combo.noise ?? 0;
    if (noise > 0) {
      this._noiseLevel = Math.min(100, this._noiseLevel + noise);
    }

    const messages = combo.message ? [combo.message] : [];
    this._messages = [...messages];
    if (combo.voice) this._pendingSounds.push(combo.voice);
    if (combo.then?.length) messages.push(...this.applyEffects(combo.then));

    this.checkGameEndConditions();

    return { success: true, messages, noiseGenerated: noise };
  }

  examineItem(itemId: string, verb: string = 'look'): InteractionResult {
    if (this._gameOver) {
      return { success: false, messages: ['The game is over.'], noiseGenerated: 0 };
    }
    return this.asAction(() => this.examineNow(itemId, verb));
  }

  private examineNow(itemId: string, verb: string): InteractionResult {

    this._messages = [];

    const item = this.itemIndex.get(itemId);
    if (!item) {
      return { success: false, messages: [this.narrate('You examine nothing.')], noiseGenerated: 0 };
    }

    if (!this.inventory.includes(itemId)) {
      return { success: false, messages: [this.narrate("You don't have that.")], noiseGenerated: 0 };
    }

    const matched = this.findMatchingInteraction(item.examine, verb);

    if (!matched) {
      return { success: true, messages: [item.description], noiseGenerated: 0 };
    }

    const messages = this.applyEffects(matched.then);

    this.checkGameEndConditions();

    return { success: true, messages, noiseGenerated: 0 };
  }

  /** Put one line on screen in place of what is there; `voice` (a recorded take) is queued like a message effect's. */
  showMessage(text: string, voice?: string): void {
    this._messages = [text];
    if (voice) { this._pendingSounds.push(voice); this.talkVoice = voice; }
  }

  dismissMessages(): void {
    this._messages = [];
  }

  getCloseupImage(): string | null {
    return this._closeupImage;
  }

  /** Images drawn over the open close-up, bottom first. */
  getCloseupLayers(): string[] { return this._closeupLayers; }

  dismissCloseup(): void {
    this._closeupImage = null;
  }

  /** The open dialogue: its prompt, the choices that show, and its way out: `escape`, the index Esc picks (an author's
   *  own `leave` choice in any dialogue; in a returning conversation (show_dialogue.return) with none, one past the last
   *  choice), and `leave`, a returning conversation's generic way out's label when the author gave none. */
  getDialogue(): { prompt: string; choices: DialogueChoice[]; portrait?: Portrait; voice?: string; leave?: string; escape?: number; asked?: boolean[] } | null {
    if (!this._dialoguePrompt) return null;
    const available = this._dialogueChoices.filter(
      c => !c.when || this.evaluateConditions(c.when)
    );
    const ret = !!this._dialogueSpec?.return;
    // an author's own way out (`leave`) is what Esc picks in any dialogue, a one-time menu too (Blackmarsh's first-room
    // panel, round 2: Esc did nothing in Shoes's menu, whose only way out was "See you, Shoes.")
    const own = available.findIndex((c) => c.leave);
    const leave = ret && own < 0 ? this.leaveLabel(this._dialogueSpec!) : null;
    const escape = own >= 0 ? own : ret ? available.length : undefined;
    // a returning conversation marks the choices already picked (a playtester, Dec 27 2026: Don Tito's nine questions
    // looked the same after they were asked), unless setting.dialogue_mark_asked is false; never its way out
    const marks = ret && this.adventure.setting.dialogue_mark_asked !== false
      ? available.map((c) => !c.leave && this._dialogueAsked.has(AdventureEngine.dialogueAskedKey(this._dialogueSpec!, c))) : null;
    return { prompt: this._dialoguePrompt, choices: available, ...(this._dialoguePortrait ? { portrait: this._dialoguePortrait } : {}),
      ...(this._dialogueVoice ? { voice: this._dialogueVoice } : {}), ...(leave ? { leave } : {}), ...(escape !== undefined ? { escape } : {}),
      ...(marks?.some(Boolean) ? { asked: marks } : {}) };
  }

  /** A returning conversation's choice, as remembered once picked: who asks (the speaker, else the prompt) and its label. */
  private static dialogueAskedKey(spec: Effect, choice: DialogueChoice): string {
    return `${spec.speaker ?? spec.prompt ?? ''}\u0001${choice.label}`;
  }

  /** A returning conversation's way out (show_dialogue.leave_label, else setting.dialogue_leave_label, else "Goodbye."). */
  private leaveLabel(spec: Effect): string {
    return spec.leave_label || this.adventure.setting.dialogue_leave_label || 'Goodbye.';
  }

  /** Is a returning conversation (show_dialogue.return) waiting to come back once the words are said? */
  hasDialogueReturn(): boolean { return this._dialogueReturn !== null; }

  /**
   * Bring back a returning conversation (show_dialogue.return) after its last answer's words: the player calls it once
   * the game is at rest. It comes back only in the room it was asked in, with nothing else open and the game not over,
   * and only while one of its choices still shows; its prompt's voice isn't said again. Returns whether it opened.
   */
  reopenDialogue(): boolean {
    const r = this._dialogueReturn;
    this._dialogueReturn = null;
    if (!r || this._gameOver || this._dialoguePrompt || this._activeWidgetId || this._closeupImage || r.view !== this._currentViewId) return false;
    const e = r.spec;
    if (!e.prompt || !e.choices?.some((c) => !c.when || this.evaluateConditions(c.when))) return false;
    this._dialoguePrompt = e.prompt;
    this._dialogueChoices = e.choices;
    this._dialogueSpec = e;
    this._dialoguePortrait = e.portrait ? (typeof e.portrait === 'string' ? { image: e.portrait } : e.portrait) : this.speakerPortrait(e.speaker);
    this._dialogueVoice = null;
    return true;
  }

  selectDialogueChoice(index: number): string[] {
    // an answer to a returning conversation that hasn't come back on this screen yet (co-op: a guest's game got to rest
    // first): bring it back, then answer it
    if (!this._dialoguePrompt && this._dialogueReturn) this.reopenDialogue();
    const dialogue = this.getDialogue();
    if (!dialogue || index < 0) return [];
    // the way out, one past the last choice (show_dialogue.return): close it and say nothing
    if (dialogue.leave && index === dialogue.choices.length) { this.dismissDialogue(); return []; }
    if (index >= dialogue.choices.length) return [];
    const choice = dialogue.choices[index];
    const spec = this._dialogueSpec;
    if (spec?.return && !choice.leave) this._dialogueAsked.add(AdventureEngine.dialogueAskedKey(spec, choice));
    const view = this._currentViewId;
    this._dialoguePrompt = null;
    this._dialogueChoices = [];
    this._dialogueVoice = null;
    this._dialogueSpec = null;
    this._dialogueReturn = null;
    this._messages = [];
    const messages = this.asAction(() => this.applyEffects(choice.then));
    this.checkGameEndConditions();
    // show_dialogue.return: the conversation comes back after these words, unless this answer ends it, opened something
    // else, left the room or ended the game
    if (spec?.return && !choice.ends && !choice.leave && !this._gameOver && !this._dialoguePrompt && !this._activeWidgetId && !this._closeupImage
        && this._currentViewId === view) this._dialogueReturn = { spec, view };
    return messages;
  }

  dismissDialogue(): void {
    this._dialoguePrompt = null;
    this._dialogueChoices = [];
    this._dialogueVoice = null;
    this._dialogueSpec = null;
    this._dialogueReturn = null;
  }

  getActiveWidget(): PuzzleWidget | null {
    if (!this._activeWidgetId) return null;
    return this.adventure.puzzle_widgets?.find(w => w.id === this._activeWidgetId) ?? null;
  }

  isWidgetSolved(widgetId: string): boolean {
    return !!this.solvedWidgets[widgetId];
  }

  closeWidget(): void {
    this._activeWidgetId = null;
  }

  /** One key press on the active widget: only adds the widget's noise_per_interaction. */
  pressWidgetKey(): void {
    const w = this.getActiveWidget();
    if (w?.noise_per_interaction) this._noiseLevel = Math.min(100, this._noiseLevel + w.noise_per_interaction);
  }

  /** What submitWidget(entry) would answer, without doing it (a co-op player's keypad shows its answer at once while
   *  the host plays the real submit for everyone). */
  previewWidgetSubmit(entry: string[]): { solved: boolean; feedback: string | null } {
    const w = this.getActiveWidget();
    if (!w || this._gameOver) return { solved: false, feedback: null };
    const sol = w.config.solution;
    const expected = typeof sol === 'string' ? sol.split('') : (sol ?? []).map(String);
    if (entry.length === expected.length && entry.every((v, i) => v === expected[i])) return { solved: true, feedback: null };
    const n = (this.widgetAttempts[w.id] ?? 0) + 1;
    const texts = w.config.fail_text ?? [];
    return { solved: false, feedback: texts.length ? texts[(n - 1) % texts.length] : null };
  }

  /**
   * Submit an entry (key values in order) to the active keypad widget.
   * Correct: closes the widget, marks it solved, runs on_solve (messages go to the message panel).
   * Wrong: widget stays open, runs on_fail, returns in-widget feedback; every max_attempts wrong
   * entries runs on_max_fail and resets the counter (never a permanent lock).
   */
  submitWidget(entry: string[]): WidgetSubmitResult {
    const w = this.getActiveWidget();
    if (!w || this._gameOver) return { solved: false, feedback: null, messages: [] };
    const sol = w.config.solution;
    const expected = typeof sol === 'string' ? sol.split('') : (sol ?? []).map(String);
    this._messages = [];
    if (entry.length === expected.length && entry.every((v, i) => v === expected[i])) {
      this._activeWidgetId = null;
      this.solvedWidgets[w.id] = true;
      const messages = this.applyEffects(w.on_solve ?? []);
      this._messages = messages;
      this.checkGameEndConditions();
      return { solved: true, feedback: null, messages };
    }
    const n = (this.widgetAttempts[w.id] ?? 0) + 1;
    const texts = w.config.fail_text ?? [];
    const feedback = texts.length ? texts[(n - 1) % texts.length] : null;
    const messages = this.applyEffects(w.on_fail ?? []);
    if (w.max_attempts && n >= w.max_attempts) {
      messages.push(...this.applyEffects(w.on_max_fail ?? []));
      this.widgetAttempts[w.id] = 0;
    } else {
      this.widgetAttempts[w.id] = n;
    }
    this._messages = messages;
    this.checkGameEndConditions();
    return { solved: false, feedback, messages };
  }

  /** The patrol warning's screen cue, once (null when there is none new). */
  takeScreenCue(): { shake: number; color: [number, number, number]; seconds: number; seq: number; fade?: { down: number; hold: number; up: number } } | null {
    const c = this._screenCue; this._screenCue = null; return c;
  }

  getPendingSounds(): string[] {
    return this._pendingSounds;
  }

  clearPendingSounds(): void {
    this._pendingSounds = [];
  }

  getHint(): string | null {
    const view = this.getCurrentView();
    if (!view.hints || view.hints.length === 0) return null;

    let best: number = -1;
    view.hints.forEach((hint, i) => { if (this.evaluateConditions(hint.when)) best = i; });
    if (best < 0) return null;
    const hint = view.hints[best];
    const key = `${view.id}#${best}`;
    if (hint.nudge && !this.hintsNudged.has(key)) {   // a gentle push first; asking again gives the answer
      this.hintsNudged.add(key);
      this.hintVoice = hint.nudge_voice;
      return hint.nudge;
    }
    this.hintVoice = hint.voice;
    return hint.text;
  }

  private hintVoice: string | undefined;
  /** The player asks for a hint: getHint(), plus the hint's recorded voice (ViewHint.voice / nudge_voice) queued
   *  with the pending sounds. */
  askHint(): string | null {
    this.hintVoice = undefined;
    const text = this.getHint();
    if (text && this.hintVoice) this._pendingSounds.push(this.hintVoice);
    return text;
  }

  /** The status chip (setting.status_line): the first entry whose conditions hold, with {flag:name} filled in, and
   *  {secrets} / {secrets_total}: how many setting.secrets are found this game, and how many there are (a chip that
   *  counts them during play with no counter flag of its own). */
  getStatusLine(): string | null {
    for (const entry of this.adventure.setting.status_line ?? []) {
      if (this.evaluateConditions(entry.when)) {
        return entry.text.replace(/\{flag:([A-Za-z0-9_]+)\}/g, (_, f) => this.flags[f] ?? '')
          .replace(/\{secrets\}/g, String(this._secrets.length))
          .replace(/\{secrets_total\}/g, String((this.adventure.setting.secrets ?? []).length));
      }
    }
    return null;
  }

  decayNoise(amount: number): void {
    this._noiseLevel = Math.max(0, this._noiseLevel - amount);
  }

  private findMatchingInteraction(
    interactions: Interaction[] | undefined,
    verb: string,
    itemId?: string,
  ): Interaction | null {
    // an object with no `interactions` (a scenery sprite, a pose object clicked through) answers nothing, never throws
    if (!Array.isArray(interactions)) return null;
    for (const interaction of interactions) {
      if (interaction.verb !== verb) continue;
      if (verb === 'use_item' && interaction.item !== itemId) continue;
      if (this.evaluateConditions(interaction.when)) {
        return interaction;
      }
    }
    return null;
  }

  /** Whether a list of conditions holds right now (for the UI: screen feeds and the like). */
  conditionsHold(conditions: Condition[] | undefined): boolean {
    return this.evaluateConditions(conditions);
  }

  private evaluateConditions(conditions: Condition[] | undefined): boolean {
    if (!conditions || conditions.length === 0) return true;

    for (const c of conditions) {
      if (!this.evaluateCondition(c)) return false;
    }
    return true;
  }

  private evaluateCondition(c: Condition): boolean {
    switch (c.type) {
      case 'flag_is':
        return this.flags[c.flag!] === (c.value ?? 'true');
      case 'flag_not':
        return this.flags[c.flag!] !== (c.value ?? 'true');
      case 'object_state':
        return this.objectStates[c.object!] === c.state;
      case 'has_item':
        return this.inventory.includes(c.item!);
      case 'not_has_item':
        return !this.inventory.includes(c.item!);
      case 'view_is':
        return this._currentViewId === c.view;
      case 'not_in_view':
        return this._currentViewId !== c.view;
      case 'object_visible':   // shown now: not hidden by hide_object, and its visible_with / visible_when hold
        return !!c.object && this.isObjectShown(c.object);
      case 'object_hidden':
        return !!c.object && !this.isObjectShown(c.object);
      case 'phase_is':
        return this._currentPhaseId === c.phase;
      case 'is_hiding':   // with `object`: hiding in that pose (lying in the bunk, not kneeling at the bowl)
        return this._isHiding && (!c.object || this._hidePose === c.object);
      case 'not_hiding':
        return !this._isHiding;
      case 'all_of':
        return (c.conditions ?? []).every(sub => this.evaluateCondition(sub));
      case 'any_of':
        return (c.conditions ?? []).some(sub => this.evaluateCondition(sub));
      case 'noise_above':
        return this._noiseLevel > (c.threshold ?? 0);
      case 'noise_below':
        return this._noiseLevel < (c.threshold ?? 0);
      case 'item_count':
        return this.inventory.length >= (c.count ?? 0);
      case 'killer_is':
        return false;
      case 'time_after':
        return this._clock >= (c.seconds ?? 0);
      case 'time_before':
        return this._clock < (c.seconds ?? 0);
      case 'widget_solved':
        return !!(c.widget && this.solvedWidgets[c.widget]);
      case 'meter_below':
        return (this.meterValues[c.meter ?? ''] ?? 0) < (c.threshold ?? 0);
      case 'meter_above':
        return (this.meterValues[c.meter ?? ''] ?? 0) > (c.threshold ?? 0);
      case 'cycle_is':
        return !!c.cycle && this.getCyclePhase(c.cycle) === c.phase;
      case 'patrol_active': {
        const p = this.adventure.patrols?.find((x) => x.id === c.patrol);
        return !!p && !!this.patrolLeg(p);
      }
      case 'pursuer_near': {
        const p = this.adventure.pursuers?.find((x) => x.id === c.pursuer);
        const st = p && this.pursuerState[p.id];
        return !!p && !!st && this.evaluateConditions(p.when) && p.zone.includes(this._currentViewId) && st.distance <= (c.threshold ?? 1);
      }
      case 'checkpoint_is':
        return this._checkpoint?.id === c.value;
      case 'patrol_near': {
        const p = this.adventure.patrols?.find((x) => x.id === c.patrol);
        const st = p ? this.patrolStatus(p) : null;
        return !!st && (st.approaching || st.here);
      }
      default:
        return true;
    }
  }

  /** Passwords whose reveal_when has just come true: shown once each, pinned in the journal. */
  private checkPasswords(): void {
    for (const p of passwordList(this.adventure)) {
      if (!p.reveal_when?.length || this.passwordsRevealed.has(p.id)) continue;
      if (!this.evaluateConditions(p.reveal_when)) continue;
      this.passwordsRevealed.add(p.id);
      this.passwordReveals.push(p);
      this.logLine(`Password for "${p.title}": ${p.code}`, true);
    }
  }

  /** The passwords revealed since the last call (the player shows each one: "Password: …, write it down"). */
  takePasswordReveals(): Password[] {
    const r = this.passwordReveals;
    this.passwordReveals = [];
    return r;
  }

  /** The ids of every password shown this game. */
  getRevealedPasswords(): string[] {
    return [...this.passwordsRevealed];
  }

  /**
   * Start a fresh engine (made with `begin: false`) from a password: the game begins without its opening (no first
   * phase's on_enter, no prologue), then the password's effects run exactly as a setting.dev_skip shortcut's do
   * (runEffects). The codes already reached count as shown, without the reveal (he typed one of them): this one,
   * every password listed before it in setting.passwords (the earlier milestones, whose reveal flags a later state
   * need not set: their banners used to pop up mid-game), and every one whose reveal_when already holds. The
   * soft-lock search's --from-password starts the same way, so what it proves is what the player gets.
   */
  startFromPassword(p: Password): string[] {
    this.gameBegun = true;   // the opening (the first phase's on_enter) is not played: he is past it
    const messages = this.runEffects(passwordEffects(this.adventure, p));
    this.seedSeenViews(passwordSeenViews(this.adventure, p));
    const list = passwordList(this.adventure);
    const at = list.findIndex((q) => q.id === p.id);
    for (const [i, q] of list.entries()) {
      if (i < at || (q.reveal_when?.length && this.evaluateConditions(q.reveal_when))) this.passwordsRevealed.add(q.id);
    }
    this.passwordsRevealed.add(p.id);
    this.passwordReveals = [];
    return messages;
  }

  /**
   * Rooms a player has been in by a milestone (a password's or dev_skip's `seen_views`), counted as visited: put at
   * the bottom of the view history (never on top, where a close-up's Back reads), each once, so the exit hints after a
   * code start name the rooms a player who got there has seen (the independent panel's Blackmarsh round 26: after a
   * code every shut door read as somewhere new).
   */
  seedSeenViews(ids: string[] | undefined): void {
    const known = new Set(this.adventure.views.map((v) => v.id));
    const add = [...new Set(ids ?? [])].filter((id) => known.has(id) && !this.viewHistory.includes(id) && id !== this._currentViewId);
    if (!add.length) return;
    this.viewHistory.unshift(...add);
    this.posHistory.unshift(...add.map(() => null));
  }

  /** Run a list of effects outside any interaction (setting.dev_skip, tools). Returns the messages they produced. */
  runEffects(effects: Effect[]): string[] {
    this._messages = [];
    this._pendingSounds = [];
    const messages = this.applyEffects(effects);
    if (messages.length) this._messages = messages;
    this.checkGameEndConditions();
    return messages;
  }

  /** A message effect said now, or queued behind the line being said when a timer brought it (random_message too). */
  private sayMessage(e: Effect, ending: boolean, messages: string[]): void {
    if (!e.text) return;
    // cut off by a new action (cutTalk): the words go to the journal unsaid; a line that ends the game is said
    if (!ending && this.isHushed()) { this.logLine(e.text, e.journal); return; }
    // a timer's line from an earlier action than a death being staged: not said over the death (overDeath)
    if (!ending && this.timedDepth > 0 && this.overDeath(this.currentAction())) { this.logLine(e.text, e.journal); return; }
    if (e.voice) this.beatSaid = { voice: e.voice, text: e.text };
    else this.beatUnvoiced.push(e.text);
    // A line a timer fired waits for the line being said (and any already waiting), unless it must interrupt
    // (message.interrupt, or a line that comes with the game's end). The player's own clicks always interrupt.
    const mayWait = this.timedDepth > 0 && !this.immediateDelays && !e.interrupt && !ending;
    // co-op: whether it waits hangs on this screen's own voice, so its turn is timed work either way (named alike in
    // every game): said now on the host, its word lets a guest that is still talking say it too
    const holder: { q?: AdventureEngine['lineQueue'][number] } = {};
    const g = mayWait && this.timing !== 'none' ? this.gate('line', () => { if (holder.q) this.sayQueued(holder.q); }) : null;
    // following: said here now or let go by this screen's own timing, his talk_facing turn waits for the host's word
    const follow = !!g && this.timing === 'follow';
    if (follow) {
      this.lineTurns.set(g!.id, e);
      if (this.lineTurns.size > 64) this.lineTurns.delete(this.lineTurns.keys().next().value!);
    }
    if (mayWait && (this.lineQueue.length > 0 || this.isTalking())) { this.queueLine(e, g, holder); return; }
    g?.now();
    messages.push(e.text);
    this.deliverLine(e, this.timedDepth > 0, !follow);
  }

  private applyEffects(effects: Effect[], counted = false): string[] {
    // a pose beside timed effects is staged against them: it never plays faster (replaySpeed)
    if (!counted && effects.some((e) => e.type === 'delay_then' || e.type === 'sequence' || e.type === 'traverse' || e.type === 'move_object')) {
      this.stagedDepth++;
      try { return this.applyEffects(effects, true); } finally { this.stagedDepth--; }
    }
    const messages: string[] = [];
    // a line that comes with the game's end is said now: queued, it would be dropped by the end screen
    const ending = effects.some((x) => x.type === 'game_over');

    for (const e of effects) {
      switch (e.type) {
        case 'message':
          this.sayMessage(e, ending, messages);
          break;

        case 'random_message':
          // one of `messages`, said exactly as a message is (its voice from `voices` at the same index, its speaker,
          // waiting its turn when a timer brings it)
          if (e.messages && e.messages.length > 0) {
            const i = Math.floor(this.random() * e.messages.length);
            const { messages: _m, voices: _v, ...rest } = e;
            const voice = e.voices?.[i];
            this.sayMessage({ ...rest, type: 'message', text: e.messages[i], ...(voice ? { voice } : {}) }, ending, messages);
          }
          break;

        case 'set_flag':
          if (e.flag) {
            // `add`: a counter (the day number): the flag's number plus `add`, written back as a string
            if (typeof e.add === 'number') this.flags[e.flag] = String((Number(this.flags[e.flag]) || 0) + e.add);
            else this.flags[e.flag] = e.value ?? 'true';
          }
          break;

        case 'set_state':
          if (e.object && e.state) {
            this.objectStates[e.object] = e.state;
          }
          break;

        case 'add_item':
          if (e.item && !this.inventory.includes(e.item)) {
            this.inventory.push(e.item);
            const itemDef = this.itemIndex.get(e.item);
            if (itemDef?.wearable?.auto_equip) {
              this.equippedItems.set(itemDef.wearable.slot, e.item);
            }
          }
          break;

        case 'remove_item':
          if (e.item) {
            this.inventory = this.inventory.filter(id => id !== e.item);
            for (const [slot, itemId] of this.equippedItems) {
              if (itemId === e.item) {
                this.equippedItems.delete(slot);
                break;
              }
            }
          }
          break;

        case 'equip_item':
          if (e.item && this.inventory.includes(e.item)) {
            const eqItem = this.itemIndex.get(e.item);
            if (eqItem?.wearable) {
              this.equippedItems.set(eqItem.wearable.slot, e.item);
            }
          }
          break;

        case 'unequip_item':
          if (e.item) {
            for (const [slot, itemId] of this.equippedItems) {
              if (itemId === e.item) {
                this.equippedItems.delete(slot);
                break;
              }
            }
          }
          break;

        case 'set_view':
          this.chainEpoch++;   // lines still waiting in a chained delay_then stay in the room they were said in
          this._activeWidgetId = null; // moving to another view closes any open puzzle widget
          if (e.view) {
            const changed = e.view !== this._currentViewId;
            this.viewHistory.push(this._currentViewId);
    this.posHistory.push(this._characterPos);
            this._currentViewId = e.view;
            this.dropWakePose();
            this.endHeroPose();
            // a new room shows him again: he went out through a door (traverse hide_at_end) or a pose stood in his
            // place in the last room. The hiding mechanic (start_hiding) is left alone.
            if (changed && this._isHiding && this._poseOnly) this.endHiding();
            this._characterPos = e.at ? { x: e.at.x, y: e.at.y, ...(e.at.facing ? { facing: e.at.facing } : {}) } : null;
            this._walkIn = null;
            if (e.at && e.walk_in !== false) this.planWalkIn(e.at);
            this.syncZones();
            this._transitionSound = 'sound' in e ? (e.sound ?? null) : undefined;
            const decay = this.adventure.setting.noise_decay ?? 0;
            if (decay > 0) this._noiseLevel = Math.max(0, this._noiseLevel - decay);
            messages.push(...this.enterView());
          }
          break;

        case 'add_score':
          if (e.id && this.scoredIds.has(e.id)) break;
          if (e.id) this.scoredIds.add(e.id);
          if (e.bonus === true) this._bonus += e.points ?? 0;
          else this._score += e.points ?? 0;
          break;

        case 'traverse': {
          // Carry the character along a fixed route (a rope, a ladder, a ledge), ignoring the floor.
          // State moves to the end at once; the UI animates the route from takeTraverse().
          // `along`: the route is a line object's curve (object.line), from its nearer end, sinking under him.
          const alongLine = e.along ? this.adventure.objects.find((o) => o.id === e.along)?.line : undefined;
          let routePts = alongLine
            ? [...(e.get_on ?? []), ...lineRoute(alongLine, this.getCharacterPlacement() ?? null, e.grip ?? 0), ...(e.get_off ?? [])]
            : e.path;
          // `from_here`: he walks there from wherever he stands, by the floor's own shortest path to the route's last
          // point (at the walk speed unless `seconds` is given), so a scripted walk-out looks right from any spot
          // `to_floor`: straight up or down from where he stands onto the floor in force now
          if (e.to_floor && !alongLine) {
            const here = this.getCharacterPlacement();
            const area = this.getWalkArea();
            if (here) {
              const t = area ? floorPointAbove(area, { x: here.x, y: here.y }) : { x: here.x, y: here.y };
              routePts = [[here.x, here.y], [t.x, t.y]];
            }
          } else if (e.from_here && !alongLine && routePts?.length) {
            const here = this.getCharacterPlacement();
            const [tx, ty] = routePts[routePts.length - 1];
            if (here) {
              const area = this.getWalkArea();
              const walked = area ? findPath(area, { x: here.x, y: here.y }, { x: tx, y: ty }) : [{ x: here.x, y: here.y }];
              const pts: PointXY[] = [[here.x, here.y], ...walked.map((p) => [p.x, p.y] as PointXY), [tx, ty]];
              routePts = pts.filter((p, i) => i === 0 || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 0.5);
            }
          }
          if (routePts && routePts.length) {
            let path = routePts.map(([x, y]) => ({ x, y }));
            // `at` is where his feet end up when the route is drawn from another point (hands on a rope)
            const last = path[path.length - 1];
            // his facing there is decided now, with the rest of his end: the route's, else the one he is drawn with
            // when he stands with none of his own (set_character's, else the room's). Left open, the player filled it
            // in when its animation ended, on its own clock: in co-op one screen did and another (the game over by
            // then) didn't, and the two never agreed again (Follow the Water's finale, Dec 2026)
            const endFacing = e.at?.facing ?? e.facing ?? this._characterOverride?.facing ?? this.getCurrentView().character?.facing;
            const end = { x: e.at?.x ?? last.x, y: e.at?.y ?? last.y, ...(endFacing ? { facing: endFacing } : {}) };
            this._characterPos = end;
            // a route with (next to) no length is no walk at all: he turns to its facing where he stands, no walk
            // frames, and its `then` comes at once (a walk to the spot he is already on never runs on in place)
            const still = path.length < 2 || pathLength(path) < TRAVERSE_MIN_LENGTH;
            if (still) path = [path[path.length - 1]];
            this._traverse = { path, seconds: e.seconds, sprite_set: e.sprite_set, end, ...(alongLine ? { along: e.along } : {}), ...(e.route_facing ? { route_facing: e.route_facing } : {}), ...(e.fade_out && e.fade_out > 0 ? { fade_out: e.fade_out } : {}) };
            this.syncZones();
            // the route's own timing (it is drawn at a steady speed): `front` shows an occluder once his feet first
            // pass from_y, `hide_at_end` and `then` come when it ends
            const lens = path.slice(1).map((p, i) => Math.hypot(p.x - path[i].x, p.y - path[i].y));
            const total = lens.reduce((a, b) => a + b, 0);
            const secs = still ? 0 : e.seconds ?? total / (this.adventure.character?.walk_speed ?? 150);
            if (alongLine) {
              const rider = e.along!;
              this._lineRider = rider;
              this.later(secs, () => { if (this._lineRider === rider) this._lineRider = null; });
            }
            if (e.front?.object) {
              const { object, from_y } = e.front;
              let run = 0, at = total;
              for (let i = 0; i < lens.length; i++) {
                const a = path[i], b = path[i + 1];
                if ((a.y - from_y) * (b.y - from_y) <= 0 && a.y !== b.y) { at = run + lens[i] * (a.y - from_y) / (a.y - b.y); break; }
                run += lens[i];
              }
              this.later(total ? secs * at / total : 0, () => { this.objectVisibility[object] = true; });
            }
            if (e.hide_at_end || e.then?.length) {
              const then = e.then ?? [], hide = !!e.hide_at_end, room = this._currentViewId;
              const death = this.stageDeath(then);
              const walkAt = this.walkSeq;
              // `then` is still the action's own (its chain): a pose there held for the line (ends_with_line) is put
              // away by a skip or a new action, as one played at once is (Tilly's kneel at Biscuit after her step
              // up to the pouf, the panel's round 7), and its words go with the action's when a new one cuts them
              const talk = this.talkChain;
              this.later(secs, () => {
                // gone out through the door: hidden as a pose hides him (the next room shows him again), never by
                // the hiding mechanic, and not at all if the room has already changed under the route
                if (hide && this._currentViewId === room && !this._isHiding) { this._isHiding = true; this._poseOnly = true; }
                // the player walked off meanwhile (a co-op guest's walk, a click the route let through): keep the
                // deeds, never walk him back or pose him where he no longer is
                const left = this.walkSeq !== walkAt ? dropHeroMoves(then) : then;
                this.inChain(talk, () => this.asTimed(null, () => { const msgs = this.applyEffects(left); this.unstageDeath(death); return msgs; }));
              });
            }
          }
          break;
        }
        case 'move_object': {
          // Run a sprite object (an animal, a figure) along a path. State moves to the end at once (its feet, its
          // facing, hidden with hide_at_end), so undo and the soft-lock search stay exact; the UI animates the run
          // from getObjectMoves(). `then` comes when it arrives, on later() (at once under immediateDelays).
          const obj = e.object ? this.objectIndex.get(e.object) : undefined;
          if (!obj || !e.path?.length) break;
          const start = this.placed(obj)!.position;
          const path = [{ x: start.x, y: start.y }, ...e.path.map(([x, y]) => ({ x, y }))];
          const total = path.slice(1).reduce((a, p, i) => a + Math.hypot(p.x - path[i].x, p.y - path[i].y), 0);
          const speed = e.speed && e.speed > 0 ? e.speed : (this.adventure.character?.walk_speed ?? 150);
          const secs = Math.max(0, e.seconds ?? total / speed);
          const shown = this.objectVisibility[obj.id] !== false;
          const end = path[path.length - 1];
          this.objectPositions[obj.id] = { x: end.x, y: end.y };
          if (e.facing === 'left' || e.facing === 'right') this.objectFlips[obj.id] = e.facing === 'left';
          if (e.hide_at_end) this.objectVisibility[obj.id] = false;
          if (shown && obj.sprite && secs > 0 && !this.immediateDelays) {
            const view = this.adventure.views.find((v) => v.objects.includes(obj.id))?.id ?? this._currentViewId;
            const fadeOut = e.fade_out ?? (e.hide_at_end ? obj.sprite.fade_out ?? 0 : 0);
            this._objectMoves = [...this._objectMoves.filter((m) => m.object.id !== obj.id), {
              object: this.placed(obj)!, view, path, seconds: secs, fadeOut: Math.min(fadeOut, secs), hidden: !!e.hide_at_end, startedAt: Date.now(),
              ...(Array.isArray(e.size) && e.size.length === 2 && e.size.every((v) => v > 0) ? { size: [e.size[0], e.size[1]] as [number, number] } : {}),
            }];
          }
          if (e.then?.length) {
            const then = e.then;
            this.later(secs, () => this.asTimed(null, () => this.applyEffects(then)));
          }
          break;
        }
        case 'play_animation':
          if (e.object) {
            if (this.heroPoses.has(e.object)) this.showHeroPose(e.object);
            this.objectVisibility[e.object] = true;
            this.animationRuns[e.object] = (this.animationRuns[e.object] ?? 0) + 1;
            const frames = Array.isArray(e.frames) ? e.frames.filter((f) => Number.isInteger(f) && f >= 0) : [];
            if (frames.length) this.animationOnce[e.object] = { frames, fps: typeof e.fps === 'number' && e.fps > 0 ? e.fps : undefined, at: Date.now() };
            else delete this.animationOnce[e.object];
          }
          break;

        case 'add_noise':
          this._noiseLevel = Math.min(100, this._noiseLevel + (e.amount ?? 0));
          break;

        case 'set_noise':
          this._noiseLevel = Math.max(0, Math.min(100, e.amount ?? 0));
          break;

        case 'show_object':
          if (e.object) {
            if (e.at_hero) this.placeAtHero(e.object, e.hero_offset);
            if (this.heroPoses.has(e.object)) this.showHeroPose(e.object);
            this.objectVisibility[e.object] = true;
          }
          break;

        case 'hide_object':
          if (e.object) {
            this.objectVisibility[e.object] = false;
            // a pose that stood in for him without hiding (showHeroPose): put away, he is drawn again
            if (this._poseOnly && this._hidePose === e.object) this.endHiding();
          }
          break;

        case 'set_animation':
          if (e.object) {
            this.objectAnimations[e.object] = e.value ?? '';
          }
          break;

        case 'show_closeup':
          if (e.image) {
            this._closeupImage = e.image;
            this._closeupLayers = (e.layers ?? []).filter((l) => this.evaluateConditions(l.when)).map((l) => l.image);
          }
          break;

        case 'game_over': {
          const held = (e.epilogue ?? []).filter((p) => p.text && this.evaluateConditions(p.when));
          // a narrator part is the closing line: its own line on the card, its voice said last
          const shown = held.filter((p) => !p.narrator);
          const closing = held.filter((p) => p.narrator);
          // the card's voice: the game_over's own, else the first shown part's (a take that reads the reason with
          // that part: one ending, a take per variant, e.g. a name the player learned or never did)
          // voice_parts: the reason's own take, then each shown part's take in turn (no joined recordings)
          const said0 = e.voice_parts ? [e.voice, ...shown.map((p) => p.voice)].filter((v): v is string => !!v) : [];
          const voice0 = e.voice_parts ? said0[0] : e.voice ?? shown.find((p) => p.voice)?.voice;
          const said = [...(voice0 ? [voice0] : []), ...said0.slice(1), ...closing.map((p) => p.voice).filter((v): v is string => !!v)];
          const cardVoice = said[0];
          this._gameOver = {
            won: e.result === 'win',
            conditionId: 'effect_triggered',
            // epilogue: the parts whose conditions hold, after the reason (an ending that remembers what he did)
            text: [e.reason ?? (e.result === 'win' ? 'You win!' : 'Game over.'),
              ...shown.map((p) => p.text)].join(' '),
            ...(closing.length ? { closing: closing.map((p) => p.text).join(' ') } : {}),
            ...(e.title ? { title: e.title } : {}),
            ...(e.sound ? { sound: this.adventure.setting.sounds?.[e.sound] ?? e.sound } : {}),
            // the end screen's line, said out loud: the player plays it when the end screen appears, so it never
            // cuts off the last line's voice while that line is still on screen
            ...(cardVoice ? { voice: cardVoice } : {}),
            ...(said.length > 1 ? { voicesAfter: said.slice(1) } : {}),
            // the end screen's own picture, drawn behind the title and text instead of the dimmed room
            ...(e.image ? { image: e.image, ...(e.image_fit ? { imageFit: e.image_fit } : {}) } : {}),
            // confetti on the end screen: unset means wins yes, losses no
            ...(typeof e.celebrate === 'boolean' ? { celebrate: e.celebrate } : {}),
          };
          break;
        }

        case 'advance_phase':
          if (e.phase && this.adventure.phases) {
            this._currentPhaseId = e.phase;
            const phase = this.adventure.phases.find(p => p.id === e.phase);
            if (phase?.on_enter) {
              const phaseMessages = this.applyEffects(phase.on_enter);
              messages.push(...phaseMessages);
            }
          }
          break;

        case 'start_hiding': {
          this.endHeroPose();
          this._isHiding = true;
          this._poseOnly = false;
          const run = ++this._hideRun;
          if (e.object) this.heroPoses.add(e.object);
          if (e.at) this._characterPos = { x: e.at.x, y: e.at.y, ...(e.at.facing ? { facing: e.at.facing } : {}) };
          const steps = (e.steps ?? []).filter((st) => st?.object);
          for (const st of steps) this.heroPoses.add(st.object!);
          if (steps.length) {
            // the way in (sit on the edge, swing the legs up): each step's pose in his place in turn, then the
            // hiding pose itself and `then` (ADVENTURE_SCHEMA → Getting into and out of a hiding pose)
            messages.push(...this.enterHiding(run, steps, e.object ?? null, e.then ?? [], e.replay_speed));
            break;
          }
          // a new hiding replaces the last one: its pose, or (no object: he is out of sight) the pose he was in
          if (e.object) this.showHeroPose(e.object);
          else if (this._hidePose) { this.objectVisibility[this._hidePose] = false; this._posing.delete(this._hidePose); this._hidePose = null; }
          if (e.then?.length) messages.push(...this.applyEffects(e.then));
          break;
        }

        case 'stop_hiding':
          this.endHiding();
          break;

        case 'delay_then':
          if (e.effects && this.immediateDelays) {
            messages.push(...this.applyEffects(e.effects));
          } else if (e.effects) {
            const delayMs = (e.seconds ?? 0) * 1000;
            const delayedEffects = e.effects;
            const epoch = this.epoch;
            const chain = e.chain ? ++this.chainEpoch : null;   // a newer chain supersedes this one's later lines
            // a chained delay is talk: it belongs to the action that said it (skipping and cutting talk, cutTalk)
            const talk = e.chain ? this.talkChain : 0;
            this.addChainWork(talk, 1);
            const due = () => {
              if (epoch !== this.epoch) return;
              if (chain !== null && chain !== this.chainEpoch) return;
              // Its lines wait for the line being said (a chained one is dropped if a newer chain or room supersedes
              // it meanwhile); the rest applies now. A voiced line then replaces the lines on screen (deliverLine).
              this.inChain(talk, () => this.asTimed(chain !== null ? () => chain !== this.chainEpoch : null, () => this.applyEffects(delayedEffects)));
              this.checkGameEndConditions();
              this.changeListener?.();
            };
            // `at_rest` (an ambient nudge): once due it waits until the game is at rest (no line, pose, puzzle or
            // conversation open: isAtRest), so a hint never talks over the colour lock (Tilly, the panel's round 7).
            // Single player only: in co-op the host's timing decides, as ever.
            const waitRest = () => {
              if (epoch !== this.epoch) return;
              if (this.timing === 'none' && !this._gameOver && !this.isAtRest()) { setTimeout(waitRest, AT_REST_POLL_MS); return; }
              due();
            };
            this.timer(() => {
              this.addChainWork(talk, -1);
              if (e.at_rest && !e.chain) waitRest(); else due();
            }, delayMs, e.ambient === true && !e.chain);
          }
          break;

        case 'sequence': {
          // `lock_input: true` on the sequence: a staged moment with or without a locked line (a climax played in
          // pictures alone: the strike, the lamp catching, the cutscene; Halfmoon's round 24)
          if (e.lock_input && e.beats) AdventureEngine.lockedSequences.add(e.beats);
          if (this.talkChain && (AdventureEngine.saysLockedLine(e.beats) || (e.beats && AdventureEngine.lockedSequences.has(e.beats)))) this.stagedChains.add(this.talkChain);
          const view = e.in_view === true ? this._currentViewId : typeof e.in_view === 'string' ? e.in_view : null;
          messages.push(...this.runSequence(e.beats ?? [], 0, view, null, ''));
          break;
        }

        case 'play_pose': {
          const steps: PoseStep[] = (e.steps?.length ? e.steps
            : e.object ? [{ object: e.object, seconds: e.seconds ?? 0 }]
            : e.sprite_set ? [{ sprite_set: e.sprite_set, seconds: e.seconds ?? 0 }] : [])
            .filter((st) => st && (st.object || (st.sprite_set && this.adventure.character?.sprite_sets?.[st.sprite_set])));
          if (e.hide_player !== false) for (const st of steps) if (st.object) this.heroPoses.add(st.object);   // one run from outside the adventure (a test, a tour)
          // on the hero where he stands: he turns first (`facing`), as set_character turns him
          if (e.facing && steps.some((st) => st.sprite_set)) {
            if (this._characterPos) this._characterPos = { ...this._characterPos, facing: e.facing };
            else this._characterOverride = { ...this._characterOverride, facing: e.facing };
          }
          if (steps.length) messages.push(...this.playPose({ steps, also: e.also ?? [], hero: e.hide_player !== false, then: e.then ?? [], insteadOf: e.instead_of ?? [], speed: e.replay_speed, endsWithLine: e.ends_with_line === true, lines: e.ends_with_line === true ? AdventureEngine.poseLines(e, effects.slice(effects.indexOf(e) + 1)) : undefined }));
          break;
        }

        case 'conditional_effect':
          if (e.when && this.evaluateConditions(e.when)) {
            if (e.then) {
              const thenMessages = this.applyEffects(e.then);
              messages.push(...thenMessages);
            }
          } else if (e.else) {
            const elseMessages = this.applyEffects(e.else);
            messages.push(...elseMessages);
          }
          break;

        case 'transform_item':
          if (e.item && e.into) {
            const idx = this.inventory.indexOf(e.item);
            if (idx !== -1) {
              this.inventory[idx] = e.into;
            }
          }
          break;

        case 'camera_zoom':
          this._cameraZoom = { focus: e.focus ?? [480, 360], zoom: e.zoom ?? 1, seconds: e.seconds ?? 1.2 };
          break;

        case 'set_character': {
          const overrides: Partial<CharacterPlacement> = {};
          if (e.sprite_set) overrides.sprite_set = e.sprite_set;
          if (e.facing) overrides.facing = e.facing;
          if (e.x !== undefined) overrides.x = e.x;
          if (e.y !== undefined) overrides.y = e.y;
          if (e.frame !== undefined) overrides.frame = e.frame;
          if (e.flip_h !== undefined) overrides.flip_h = e.flip_h;
          this._characterOverride = { ...this._characterOverride, ...overrides };
          // where he stands (a walk's end) wins over the override in getCharacterPlacement, so a facing (or a spot)
          // goes there too: he turns at once where he stands, until his next walk sets it again
          if (this._characterPos && (e.facing || e.x !== undefined || e.y !== undefined)) {
            this._characterPos = {
              x: e.x ?? this._characterPos.x, y: e.y ?? this._characterPos.y,
              ...((e.facing ?? this._characterPos.facing) ? { facing: e.facing ?? this._characterPos.facing } : {}),
            };
            if (e.x !== undefined || e.y !== undefined) this.syncZones();
          }
          break;
        }

        case 'play_sound':
          if (e.sound) {
            const resolved = this.adventure.setting.sounds?.[e.sound] ?? e.sound;
            this._pendingSounds.push(resolved);
          }
          break;

        case 'show_dialogue':
          if (e.prompt && e.choices) {
            this._dialoguePrompt = e.prompt;
            this._dialogueChoices = e.choices;
            this._dialogueSpec = e;
            this._dialogueReturn = null;
            this._dialoguePortrait = e.portrait ? (typeof e.portrait === 'string' ? { image: e.portrait } : e.portrait) : this.speakerPortrait(e.speaker);
            // one portrait at a time: a line of the dialogue's own speaker still on screen goes as his questions open
            // (Follow the Water round 11: Don Tito's name line and his question list showed his face twice)
            if (e.speaker) {
              const name = (this.adventure.setting.speakers as Record<string, { name?: string }> | undefined)?.[e.speaker]?.name;
              const own = (t: string) => { const sp = this.getSpeaker(t); return !!sp && (sp === e.speaker || sp === name); };
              if (this._messages.some(own)) this._messages = this._messages.filter((t) => !own(t));
              for (let i = messages.length - 1; i >= 0; i--) if (own(messages[i])) messages.splice(i, 1);
            }
            // the prompt said aloud as it shows (the player stops it when a choice is clicked)
            this._dialogueVoice = e.voice && !this.isHushed() ? e.voice : null;
            if (this._dialogueVoice) this._pendingSounds.push(this._dialogueVoice);
          }
          break;

        case 'open_widget':
          // a puzzle the player's last action would open after its words, once he has moved on (a new action hushed
          // that action's talk), is dropped with the words: it would cover the room and swallow his next click.
          // Never state (ADVENTURE_SCHEMA → Skipping talk)
          if (this.isHushed()) break;
          if (e.widget && this.adventure.puzzle_widgets?.some(w => w.id === e.widget)) {
            this._activeWidgetId = e.widget;
          }
          break;

        case 'meter_add':
          if (e.meter) this.changeMeter(e.meter, e.amount ?? 0, messages);
          break;

        case 'meter_set': {
          const m = this.meterDef(e.meter);
          if (m) this.changeMeter(m.id, (e.value === 'max' || e.amount === undefined ? m.max : e.amount) - (this.meterValues[m.id] ?? 0), messages);
          break;
        }

        case 'meter_transfer': {
          // Pour from one meter into another: as much as fits (or `amount`).
          const from = this.meterDef(e.meter), to = this.meterDef(e.to);
          if (!from || !to) break;
          const room = to.max - (this.meterValues[to.id] ?? 0);
          const n = Math.max(0, Math.min(this.meterValues[from.id] ?? 0, room, e.amount ?? Infinity));
          this.changeMeter(from.id, -n, messages);
          this.changeMeter(to.id, n, messages);
          break;
        }

        case 'play_cutscene': {
          if (!e.cutscene) break;
          if (this.autoCutscenes) { messages.push(...this.applyEffects(e.then ?? [])); break; }
          // started inside a staged moment (a climax's pose's `then`: Halfmoon's lamp_lit, round 24): the cutscene is
          // part of the moment until it is over, so a click under it is never answered in the room behind it
          this._pendingCutscene = { id: e.cutscene, wake: !!e.wake, then: e.then ?? [], locked: this.isLockedMoment() };
          break;
        }

        case 'set_checkpoint': {
          if (!e.id) break;
          // The saved state carries no checkpoint of its own (restoreCheckpoint puts this one back), so they never nest.
          this._checkpoint = null;
          const snap = this.snapshot();
          this._checkpoint = { id: e.id, label: e.text ?? e.id, noUndo: !!e.no_undo, snap };
          break;
        }

        case 'clear_checkpoint':
          this._checkpoint = null;
          break;

        case 'pursuer_divert': {
          const st = e.pursuer ? this.pursuerState[e.pursuer] : undefined;
          if (st) { st.distance += e.amount ?? 3; st.humming = false; st.hum = 0; }
          break;
        }

        case 'pursuer_reset': {
          const p = this.adventure.pursuers?.find((x) => x.id === e.pursuer);
          if (p) this.pursuerState[p.id] = { distance: p.start_distance, humming: false, hum: 0 };
          break;
        }

        case 'sense': {
          const text = this.sense(e);
          if (text) { messages.push(text); this.say(text); }
          break;
        }

        case 'visual_cue': {
          // Drawn by the player like a patrol's warn_cue: a jiggle and/or a coloured pulse at the picture's edges.
          const kind = e.cue ?? 'shake';
          const shake = e.shake ?? (kind === 'shake' ? 2.5 : 0);
          const color = (Array.isArray(e.color) ? e.color : kind === 'red_pulse' || kind === 'shake' ? [255, 30, 20]
            : kind === 'dim' ? [0, 0, 0] : [255, 240, 200]) as [number, number, number];
          if (kind === 'fade_to_black') {
            const fade = { down: e.seconds ?? 1.5, hold: e.hold ?? 0.8, up: e.fade_back ?? 1.2 };
            this._screenCue = { shake: 0, color: [0, 0, 0], seconds: fade.down + fade.hold + fade.up, seq: ++this._screenCueSeq, fade };
            break;
          }
          this._screenCue = { shake, color, seconds: e.seconds ?? (kind === 'red_pulse' ? 2.4 : 1.2), seq: ++this._screenCueSeq };
          break;
        }
        case 'trigger_event':
          break;
      }
    }

    return messages;
  }

  /**
   * Condition-triggered events (adventure.events): after every player action, an event whose trigger
   * has just become true runs its effects. one_shot events run at most once; others run again each
   * time their trigger becomes true after having been false. time_after / time_before compare the game
   * clock, so events are also checked as the clock runs (advanceClock).
   */
  private runEvents(): void {
    this.runEventList();
    this.checkSecrets();   // a secret found by this action (or by what its events did)
  }

  private runEventList(): void {
    for (const ev of this.adventure.events ?? []) {
      const t = ev.trigger as Condition | undefined;
      if (!t || typeof t.type !== 'string') continue;
      if (ev.one_shot && this.eventsFired.has(ev.id)) continue;
      const on = this.evaluateConditions([t]);
      if (on && !this.eventsActive.has(ev.id)) {
        this.eventsActive.add(ev.id);
        this.eventsFired.add(ev.id);
        this.asTimed(null, () => this.applyEffects(ev.effects ?? []));   // its lines wait for the line being said
        if (this._gameOver) return;
      } else if (!on) {
        this.eventsActive.delete(ev.id);
      }
    }
  }

  /**
   * Everything a player action can change, as plain data (for "undo last move" after a death).
   * Messages, dialogue, close-ups and open widgets are transient and not included.
   */
  snapshot(): EngineSnapshot {
    return structuredClone({
      view: this._currentViewId, flags: this.flags, objectStates: this.objectStates, objectVisibility: this.objectVisibility,
      objectAnimations: this.objectAnimations, inventory: this.inventory, noise: this._noiseLevel, viewHistory: this.viewHistory,
      objectPositions: this.objectPositions, objectFlips: this.objectFlips,
      gameOver: this._gameOver, phase: this._currentPhaseId, hiding: this._isHiding, hidePose: this._hidePose, poseOnly: this._poseOnly, characterOverride: this._characterOverride,
      heroPose: this._heroPose?.frame !== undefined ? this._heroPose : undefined,
      characterPos: this._characterPos, posHistory: this.posHistory, eventsFired: [...this.eventsFired], eventsActive: [...this.eventsActive],
      widgetAttempts: this.widgetAttempts, solvedWidgets: this.solvedWidgets, equipped: [...this.equippedItems],
      score: this._score, bonus: this._bonus, scoredIds: [...this.scoredIds], secrets: [...this._secrets], clock: this._clock, patrolStarted: { ...this.patrolStarted }, patrolShift: { ...this.patrolShift },
      meters: this.meterValues, meterEmptied: [...this.meterEmptied], pursuers: this.pursuerState, checkpoint: this._checkpoint,
      hintsNudged: [...this.hintsNudged], dialogueAsked: [...this._dialogueAsked],
      journal: this.journalLog, journalPinned: this.journalPinned, journalSeq: this.journalSeq,
    });
  }

  /**
   * What is open on screen now and not in snapshot(): a puzzle widget, a dialogue, a close-up. Co-op sends it with the
   * game's state, so a player who joins or resyncs while one is open sees the same thing (and the next key or choice
   * means the same on every screen). Plain ids and texts only: openState() never carries effects.
   */
  openState(): { widget: string | null; dialogue: string | null; closeup: string | null; choices?: string[] } {
    return { widget: this._activeWidgetId, dialogue: this._dialoguePrompt, closeup: this._closeupImage,
      // the question's every answer (shown or not): two questions can share a prompt (Blackmarsh's bunk at night,
      // lying in it or standing), and only the answers tell them apart
      ...(this._dialoguePrompt ? { choices: this._dialogueChoices.map((c) => c.label) } : {}) };
  }

  /**
   * Open what another game's openState() names, after restore(). It comes from another computer, so each is only taken
   * when the adventure itself has it: a widget by its id, a dialogue and a close-up by a show_dialogue or show_closeup
   * effect somewhere in this adventure with that prompt or picture (their choices and layers are this file's own).
   */
  restoreOpen(o: unknown): void {
    if (!o || typeof o !== 'object') return;
    const { widget, dialogue, closeup, choices } = o as Record<string, unknown>;
    const labels = Array.isArray(choices) && choices.every((c) => typeof c === 'string') ? (choices as string[]).join('\n') : null;
    if (typeof widget === 'string' && this.adventure.puzzle_widgets?.some((w) => w.id === widget)) this._activeWidgetId = widget;
    if (typeof dialogue === 'string' || typeof closeup === 'string') {
      const found = this.findEffects((e) => (e.type === 'show_dialogue' && e.prompt === dialogue && !!e.choices) || (e.type === 'show_closeup' && e.image === closeup));
      // the question with this prompt and these answers (a prompt alone can name two questions: the first otherwise)
      const asks = found.filter((e) => e.type === 'show_dialogue');
      const d = asks.find((e) => labels !== null && e.choices!.map((c) => c.label).join('\n') === labels) ?? asks[0];
      if (typeof dialogue === 'string' && d) {
        this._dialoguePrompt = d.prompt!;
        this._dialogueChoices = d.choices!;
        this._dialogueSpec = d;
        this._dialoguePortrait = d.portrait ? (typeof d.portrait === 'string' ? { image: d.portrait } : d.portrait) : this.speakerPortrait(d.speaker);
        this._dialogueVoice = null;   // joined mid-prompt: the prompt shows without its voice starting over
      }
      const c = found.find((e) => e.type === 'show_closeup');
      if (typeof closeup === 'string' && c) {
        this._closeupImage = c.image!;
        this._closeupLayers = (c.layers ?? []).filter((l) => this.evaluateConditions(l.when)).map((l) => l.image);
      }
    }
  }

  /** Every effect anywhere in the adventure (nested ones too) that `match` accepts. */
  private findEffects(match: (e: Effect) => boolean): Effect[] {
    const out: Effect[] = [];
    const seen = new Set<unknown>();
    const walk = (v: unknown) => {
      if (!v || typeof v !== 'object' || seen.has(v)) return;
      seen.add(v);
      if (Array.isArray(v)) { for (const x of v) walk(x); return; }
      const r = v as Record<string, unknown>;
      if (typeof r.type === 'string' && match(r as unknown as Effect)) out.push(r as unknown as Effect);
      for (const k in r) walk(r[k]);
    };
    walk(this.adventure);
    return out;
  }

  /** Put the game back exactly as it was when `snapshot()` was taken. With `patrolGrace` (seconds; the player's Undo),
   *  any patrol due to come into the player's room sooner than that has its timetable pushed back, so an Undo after a
   *  catch never drops him straight back into the same sweep: he gets the whole warning and time to act. */
  restore(snap: EngineSnapshot, opts: { patrolGrace?: number } = {}): void {
    this._dialogueReturn = null;   // a conversation waiting to come back belongs to the moment restored away from
    const s = structuredClone(snap);
    if (s.view !== this._currentViewId) this._away.clear();   // object.leave is this visit's: a jump to another room ends it
    this._currentViewId = s.view; this.flags = s.flags; this.objectStates = s.objectStates; this.objectVisibility = s.objectVisibility;
    this.objectAnimations = s.objectAnimations; this.inventory = s.inventory; this._noiseLevel = s.noise; this.viewHistory = s.viewHistory;
    this.objectPositions = s.objectPositions ?? {}; this.objectFlips = s.objectFlips ?? {}; this._objectMoves = [];
    this._gameOver = s.gameOver; this._currentPhaseId = s.phase; this._isHiding = s.hiding; this._hidePose = s.hidePose ?? null; this._poseOnly = !!s.poseOnly; this._characterOverride = s.characterOverride;
    this._heroPose = s.heroPose ?? null; this._heroPoseRun++;
    this._characterPos = s.characterPos; this.posHistory = s.posHistory; this.eventsFired = new Set(s.eventsFired); this.eventsActive = new Set(s.eventsActive);
    this.widgetAttempts = s.widgetAttempts; this.solvedWidgets = s.solvedWidgets; this.equippedItems = new Map(s.equipped);
    this._score = s.score; this._bonus = s.bonus ?? 0; this.scoredIds = new Set(s.scoredIds);
    this._secrets = Array.isArray(s.secrets) ? s.secrets.filter((x) => typeof x === 'string') : []; this._secretsNew = []; this._transitionSound = undefined;
    this._clock = s.clock ?? 0; this.patrolSeen = {}; this.patrolSpared.clear(); this.patrolStarted = { ...(s.patrolStarted ?? {}) };
    if (s.meters) this.meterValues = s.meters;
    this.meterEmptied = new Set(s.meterEmptied ?? []);
    if (s.pursuers) this.pursuerState = s.pursuers;
    this._checkpoint = s.checkpoint ?? null;
    this.hintsNudged = new Set(s.hintsNudged ?? []);
    this._dialogueAsked = new Set(Array.isArray(s.dialogueAsked) ? s.dialogueAsked.filter((x: unknown) => typeof x === 'string') : []);
    if (s.journal) { this.journalLog = s.journal; this.journalPinned = s.journalPinned ?? []; this.journalSeq = s.journalSeq ?? this.journalSeq; }
    this.cyclePhaseSeen = {};
    this._messages = []; this._pendingSounds = []; this._dialoguePrompt = null; this._dialogueChoices = []; this._dialogueVoice = null; this._dialogueSpec = null; this._dialogueReturn = null;
    this._activeWidgetId = null; this._closeupImage = null;
    this.patrolShift = { ...(s.patrolShift ?? {}) };
    if (opts.patrolGrace) this.giveRoomFromPatrols(opts.patrolGrace);
    this.epoch++;
    this.clearLineQueue();
  }

  /** Nothing waits to be said and nothing is being said (an undo, a restart: every sound has been cut). */
  private clearLineQueue(): void {
    for (const q of this.lineQueue) q.g?.skip();
    this.lineQueue = [];
    this.hurries = [];
    this.poseCuts = [];
    this.poseTies = [];
    this.skippedLineChains.clear();
    if (this.lineTimer) { clearTimeout(this.lineTimer); this.lineTimer = null; }
    this.voicePlaying = null; this.talkUntil = 0; this.talkVoice = null;
    this.lockedTexts.clear();
  }

  /** Push back any patrol that would warn or arrive in the player's room within `seconds`, so it is that far off. */
  private giveRoomFromPatrols(seconds: number): void {
    for (const p of this.adventure.patrols ?? []) {
      if (!p.period) continue;
      for (let dt = 0; dt < seconds; dt += 0.25) {
        const st = this.patrolStatus(p, this._clock + dt);
        if (st && (st.approaching || st.here)) {
          // how far into this warning/visit the room is at clock+dt, plus the time still to wait
          const s = p.stops[st.stop];
          const warnStart = s.enter - (p.warn_seconds ?? 5);
          const into = Math.max(0, st.u - warnStart);
          this.patrolShift[p.id] = (this.patrolShift[p.id] ?? 0) + (seconds - dt) + into;
          break;
        }
      }
    }
  }

  private checkGameEndConditions(): void {
    if (this._gameOver) return;
    this.checkMeters();
    if (this._gameOver) return;
    this.runEvents();
    this.checkPasswords();
    if (this._gameOver) return;

    for (const wc of this.adventure.win_conditions ?? []) {
      if (wc.conditions && this.evaluateConditions(wc.conditions)) {
        this._gameOver = {
          won: true,
          conditionId: wc.id,
          text: wc.description,
        };
        return;
      }
    }

    for (const lc of this.adventure.lose_conditions ?? []) {
      if (lc.conditions && this.evaluateConditions(lc.conditions)) {
        this._gameOver = {
          won: false,
          conditionId: lc.id,
          text: lc.description,
        };
        return;
      }
    }
  }

  private pick<T>(pool: T[]): T {
    return pool[Math.floor(this.random() * pool.length)];
  }

  /** The lines of each catch-all pool said since it last ran through (keyed by the pool's words), and the last one. */
  private fallbackSaid = new Map<string, { said: Set<string>; last?: string }>();
  /** A catch-all from its pool without repeats: a line comes back only once every other line of that pool has been
   *  said, and never twice running (a three-line pool on nine things came round within the minute: Halfmoon's
   *  first-room panel). One roll of the dice either way, so co-op's seeded engines stay in step; presentation only:
   *  not in snapshot(), so a save, Undo or the soft-lock search never sees it. */
  private pickFresh<T extends { text: string }>(pool: T[]): T {
    const key = pool.map((l) => l.text).join('\u0001');
    const rec = this.fallbackSaid.get(key) ?? { said: new Set<string>() };
    let fresh = pool.filter((l) => !rec.said.has(l.text));
    if (!fresh.length) {
      rec.said.clear();
      fresh = pool.filter((l) => l.text !== rec.last);
      if (!fresh.length) fresh = pool;
    }
    const got = this.pick(fresh);
    rec.said.add(got.text);
    rec.last = got.text;
    this.fallbackSaid.set(key, rec);
    return got;
  }

  /** An engine line in the adventure's voice: setting.narration "first_person" turns "You can't..." into "I can't...". */
  private static lockedLineCache = new WeakMap<object, boolean>();
  /** Sequences marked `lock_input: true` (and the remainders runSequence makes of them): staged moments even when no
   *  line in them is locked. */
  private static lockedSequences = new WeakSet<object>();
  /** Does a sequence say a `lock_input` line anywhere (a staged moment)? */
  /** The lines an ends_with_line pose is held for, written beside it: the messages its own steps say, and those after
   *  it in its effect list (in a conditional_effect's branches or a sequence's beats there too). */
  private static poseLines(pose: Effect, after: Effect[]): { texts: string[]; voices: string[] } {
    const texts: string[] = [], voices: string[] = [];
    const scan = (list: Effect[] | undefined) => {
      for (const e of list ?? []) {
        if (!e) continue;
        if (e.type === 'message' && e.text) { texts.push(e.text); if (e.voice) voices.push(e.voice); }
        if (e.type === 'conditional_effect') { scan(e.then); scan(e.else); }
        if (e.type === 'sequence') for (const b of e.beats ?? []) scan(b.effects);
      }
    };
    for (const st of pose.steps ?? []) scan(st?.effects);
    scan(after);
    return { texts, voices };
  }

  private static saysLockedLine(beats: SequenceStep[] | undefined): boolean {
    if (!beats) return false;
    let v = AdventureEngine.lockedLineCache.get(beats);
    if (v === undefined) { v = /"lock_input":\s*true/.test(JSON.stringify(beats)); AdventureEngine.lockedLineCache.set(beats, v); }
    return v;
  }

  narrate(line: string): string {
    if (this.adventure.setting.narration !== 'first_person') return line;
    return line.replace(/\bYour\b/g, 'My').replace(/\byour\b/g, 'my').replace(/\bYou\b/g, 'I').replace(/\byou\b/g, 'me');
  }

  /** A line from the adventure's own `setting.fallbacks` (in its hero's voice), or null to use the engine's.
   *  `where`: undefined = an object, "empty" = a click on nothing, "self" = a click on the player character.
   *  `objectFallbacks`: the clicked object's own `fallbacks` (verb pools), which win over the view's and the adventure's.
   *  `{object}` and `{item}` are filled in at every level (mid-sentence case, `inLine`; `{Object}`/`{Item}` as named);
   *  an `{item}` line needs an item in hand. */
  fallbackLine(verb: string, where?: 'empty' | 'self', objectName = '', itemName = '', objectFallbacks?: FallbackPools): string | null {
    return this.fallbackEntry(verb, where, objectName, itemName, objectFallbacks)?.text ?? null;
  }

  /** How a name reads mid-sentence: its own `name_in_line`, else the name in lower case, keeping a possessive
   *  ("Dunleavy's marker", "the Queen's egg") or an all-capitals word ("PVC pipe") as written. */
  static inLine(name: string, own?: string): string {
    if (own) return own;
    return name.split(/(\s+)/).map((w) => (/['\u2019]s$/.test(w) || /^[A-Z0-9-]{2,}$/.test(w) ? w : w.toLowerCase())).join('');
  }

  /** A pool entry as words and an optional voice: a plain string, or `{text, voice}`. */
  static fallbackText(l: FallbackLine): { text: string; voice?: string; react?: FallbackReact } {
    return typeof l === 'string' ? { text: l } : { text: l?.text ?? '', voice: l?.voice, ...(l?.react ? { react: l.react } : {}) };
  }

  /** fallbackLine with the entry's recorded take: `{text, voice}` (voice only on a `{text, voice}` entry). Show it
   *  with `showMessage(text, voice)`. */
  fallbackEntry(verb: string, where?: 'empty' | 'self', objectName = '', itemName = '', objectFallbacks?: FallbackPools,
    extra: { objectInLine?: string; itemInLine?: string; itemFallback?: FallbackLine[]; itemSelf?: FallbackLine[] } = {}): { text: string; voice?: string; react?: FallbackReact; from: 'object' | 'item' | 'view' | 'setting' } | null {
    // Pool by pool: the object's own `fallbacks`, then the held item's own `fallback` (use_item on an object), then
    // the current view's, then the adventure's `setting.fallbacks`.
    // On the hero with an item in hand, the item's own `on_self` lines come first (in the object's slot, which a
    // click on him never uses)
    const fbs: (Fallbacks | FallbackPools | undefined)[] = [
      where === 'self' && verb === 'use_item' && extra.itemSelf?.length ? { self: { use_item: extra.itemSelf } } : where ? undefined : objectFallbacks,
      !where && verb === 'use_item' && extra.itemFallback?.length ? { use_item: extra.itemFallback } : undefined,
      this.adventure.views.find((v) => v.id === this._currentViewId)?.fallbacks,
      this.adventure.setting.fallbacks,
    ];
    // On empty ground or the hero (`where`) with an item in hand: the view's and the adventure's `empty`/`self`
    // `use_item` pools, then the held item's own `fallback` (its lines are written for "things it doesn't fit"), before
    // the player's stock lines (the first-room panel: the stock "You can't use that here." spoke unvoiced, in the
    // second person, in a game whose every other line is the hero's recorded voice)
    // (a line that names the thing, `{object}`, has no thing to name here and is left out)
    if (where && verb === 'use_item' && extra.itemFallback?.length) {
      fbs.push({ use_item: extra.itemFallback.filter((l) => !/\{object\}/i.test(AdventureEngine.fallbackText(l).text)) });
    }
    let pool: { text: string; voice?: string; react?: FallbackReact }[] | undefined;
    let from: 'object' | 'item' | 'view' | 'setting' = 'setting';
    const levels = ['object', 'item', 'view', 'setting', 'item'] as const;
    for (const [i, fb] of fbs.entries()) {
      const pools: FallbackPools | undefined = fb ? (where && i < 4 ? (fb as Fallbacks)[where] : fb) : undefined;
      const p = (pools?.[verb as keyof typeof pools] as FallbackLine[] | undefined)?.map(AdventureEngine.fallbackText).filter((l) => l.text);
      const usable = itemName ? p : p?.filter((l) => !/\{item\}/i.test(l.text));
      if (usable?.length) { pool = usable; from = i === 0 && where ? 'item' : levels[i]; break; }
    }
    if (!pool?.length) return null;   // ({item} lines are left out above unless an item is in hand)
    const got = this.pickFresh(pool);
    const text = got.text
      .replace(/\{object\}/g, AdventureEngine.inLine(objectName, extra.objectInLine)).replace(/\{Object\}/g, objectName)
      .replace(/\{item\}/g, AdventureEngine.inLine(itemName, extra.itemInLine)).replace(/\{Item\}/g, itemName);
    return { text, from, ...(got.voice ? { voice: got.voice } : {}), ...(got.react ? { react: got.react } : {}) };
  }

  private defaultFailLine(verb: string, name: string): string {
    // At the start of a sentence the name is as written ("Broken Pod doesn't budge."); mid-sentence it is lower case
    // ("You reach for the broken pod"), so a name like "My Broken Pod" never shouts from the middle of a line.
    const objectName = name;
    const lower = name ? (/^(my|your|his|her|its|our|their|the|a|an) /i.test(name) ? name.toLowerCase() : `the ${name.toLowerCase()}`) : 'it';
    switch (verb) {
      case 'move':
        return this.pick([
          `You can't go that way.`,
          `That doesn't lead anywhere.`,
          `There's no passage through ${lower}.`,
          `${objectName} isn't an exit.`,
        ]);
      case 'hand':
        return this.pick([
          `You can't do anything useful with ${lower} right now.`,
          `${objectName} doesn't budge.`,
          `You reach for ${lower}, but nothing happens.`,
          `Touching ${lower} accomplishes nothing.`,
          `You prod ${lower}. Nothing useful comes of it.`,
        ]);
      case 'take':
        return this.pick([
          `You can't take ${lower}.`,
          `${objectName} won't come loose.`,
          `You tug at ${lower}, but it's firmly in place.`,
        ]);
      case 'talk':
        return this.pick([
          `Talking to ${lower} doesn't accomplish anything.`,
          `${objectName} has nothing to say.`,
          `You mutter at ${lower}. Unsurprisingly, no response.`,
          `${objectName} remains silent.`,
        ]);
      case 'use':
      case 'use_item':
        return this.pick([
          `That doesn't seem to work.`,
          `You try it on ${lower}, but nothing happens.`,
          `You try, but nothing happens.`,
          `Nothing useful comes of that.`,
        ]);
      default:
        return this.pick([
          `Nothing happens.`,
          `That doesn't do anything.`,
          `Nothing useful comes of that.`,
        ]);
    }
  }
}

/** A short, stable id for a piece of co-op timed work (cyrb53 of where it was scheduled, base 36). */
function gateId(s: string): string {
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    h1 = Math.imul(h1 ^ c, 2654435761);
    h2 = Math.imul(h2 ^ c, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(36);
}
