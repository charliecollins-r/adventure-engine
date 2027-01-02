# Technical Deep Dive — Adventure Engine Internals

> For engine contributors, not adventure authors. How the engine works from JSON to pixels.
>
> For the JSON authoring specification, see [`docs/ADVENTURE_SCHEMA.md`](docs/ADVENTURE_SCHEMA.md).
> For how to build an adventure package, see [`ADVENTURE_BUILDER.md`](ADVENTURE_BUILDER.md).
> For the project overview, see the [`README`](README.md).

<p align="center">
  <img src="docs/images/dev-panel-objects.webp" width="800" alt="The ?dev layout: hotspot outlines over Follow the Water's spring pool and the Objects inspector" />
  <br />
  <em>Engine internals exposed under <code>?dev</code>: hotspot outlines, the meters and score, and the object state inspector with interaction counts (and a game's <code>dev_skip</code> shortcuts when it has them), all driven by the adventure JSON.</em>
</p>

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [The AdventureEngine Class](#the-adventureengine-class)
- [Condition System](#condition-system)
- [Effect System](#effect-system)
- [Interaction Resolution](#interaction-resolution)
- [The React Layer](#the-react-layer)
- [Coordinate System](#coordinate-system)
- [Audio System](#audio-system)
- [Hotspot Animation System](#hotspot-animation-system)
- [Ambient Lighting System](#ambient-lighting-system)
- [Vite Configuration and Asset Serving](#vite-configuration-and-asset-serving)
- [Adventure Loading Pipeline](#adventure-loading-pipeline)
- [Implementation Status](#implementation-status)
- [Tech Stack](#tech-stack)
- [Development Guide](#development-guide)
- [Extending the Engine](#extending-the-engine)
- [Events and Small Systems](#events-and-small-systems)
- [Co-op and the Lobby](#co-op-and-the-lobby)
- [Telemetry](#telemetry)
- [Future Systems](#future-systems)

---

## Architecture Overview

The Adventure Engine is a **pure client-side state machine**. No server is required for gameplay. The entire pipeline is:

```
adventure.json + assets  →  AdventureEngine (TypeScript)  →  React components  →  playable game
```

### Three-Layer Model

| Layer | Responsibility | Side Effects |
|-------|---------------|--------------|
| **Adventure JSON + Assets** | Define the entire game — views, objects, puzzles, narrative, backgrounds, audio, item icons | Static data |
| **AdventureEngine** | State management, condition evaluation, effect application | None (pure state machine, except `setTimeout` for `delay_then`) |
| **React Components** | Render engine state as interactive UI | DOM updates only |

This separation is strict and intentional:

- **The engine never calls React.** React polls the engine through getter methods after each interaction.
- **React never mutates engine state directly.** All mutations go through engine methods like `interact()`, `navigateBack()`, `combineItems()`.
- **The engine has no DOM access.** It can be tested in Node.js without a browser.
- **Adventures can be validated without rendering.** Load JSON, construct engine, call methods, assert state.
- **The renderer can be swapped.** React → Phaser → terminal — without touching game logic.

### Re-render Pattern

The React layer uses a "bump" pattern to avoid converting engine state into React state objects:

```typescript
// AdventurePlayer.tsx
const engineRef = useRef<AdventureEngine>(new AdventureEngine(adventure));
const [, setVersion] = useState(0);
const bump = useCallback(() => setVersion(v => v + 1), []);

// After every engine call:
engine.interact(objectId, verb);
bump(); // forces re-render, components read fresh state from engine getters
```

This keeps the engine as the single source of truth. Components call `engine.getMessages()`, `engine.getVisibleObjects()`, etc. on every render.

---

## The AdventureEngine Class

**File:** `client/src/engine/AdventureEngine.ts` (about 3,000 lines)

The heart of the system: a single TypeScript class with no rendering logic and no DOM access. Its only side effects outside its own state are timers (`delay_then`, `sequence` beats, timed lines).

### Constructor and Initialization

`new AdventureEngine(adventure, { begin? })`:

1. **Sets the initial view** from `adventure.setting.initial_view` and the first phase (`adventure.phases[0]`), if any
2. **Copies the initial flags** as a shallow copy (so mutations don't affect the source JSON)
3. **Builds O(1) lookup indexes**: `objectIndex` (`Map<string, AdventureObject>`) and `itemIndex` (`Map<string, Item>`)
4. **Records each object's** `initial_state` and `initially_visible`
5. **Finds the hero's poses** (every `start_hiding` object and `play_pose` sprite that hides the player), so only one hero is ever on screen
6. **Fills the meters** (`initial`, else `max`) and **places the pursuers** (`start_distance`)
7. **Begins the game**: `beginGame()` runs the first phase's `on_enter` once. With a `setting.prologue` (or `begin: false`) the UI calls it when the prologue ends or is skipped

### State Fields

The class keeps about seventy private fields. The ones that define a game state:

| Group | Fields |
|-------|--------|
| World | `_currentViewId`, `viewHistory`, `flags`, `objectStates`, `objectVisibility`, `objectAnimations`, `objectPositions`/`objectFlips` (`move_object`), `inventory`, `equippedItems`, `_currentPhaseId` |
| Hero | `_characterPos` and `posHistory` (his spot per view, restored by Back), `_isHiding`/`_hidePose`, `_characterOverride` (`set_character`), `_traverse`, `_walkIn`, `_lineRider` |
| Words | `_lines`/`lineQueue` (the line being said and the ones waiting), `voiceWaiters`/`voiceStarters` (`sequence` beats), `journalLog`/`journalPinned`, `_dialoguePrompt`/`_dialogueChoices`/`_dialoguePortrait` |
| Time and danger | the game clock, `patrolStarted`/`patrolShift`/`patrolSeen`, `meterValues`, `pursuerState`, `cyclePhaseSeen`, `_checkpoint`, the events fired and held, `_noiseLevel` |
| Puzzles and score | `_activeWidgetId`, `widgetAttempts`, `solvedWidgets`, the score and scored ids, `passwordReveals` |
| Presentation | `_closeupImage`/`_closeupLayers`, `_pendingSounds`, `_screenCue`, `_cameraZoom`, `_pendingCutscene`, `_transitionSound` |

All state is read through getter methods; arrays come back as copies. `snapshot()` returns everything a player action can change as plain data and `restore()` puts it back (Undo, checkpoints and the soft-lock search all use it).

### Key Public Methods

| Method | Signature | Purpose |
|--------|-----------|---------|
| `interact` | `(objectId, verb, itemId?) → InteractionResult` | Primary game action — resolve verb + object + conditions → effects |
| `navigateToView` | `(viewId) → void` | Push current view to stack and move to new view |
| `getWalkArea` / `getApproach` / `isExit` | `() → WalkArea \| null`, `(objectId) → StandPoint \| null`, `(objectId) → boolean` | Click-to-walk queries (see Walking) |
| `setCharacterPosition` | `(pos \| null) → void` | Where the character stands in the current view after a walk |
| `navigateBack` | `() → void` | Pop view stack and return to previous view |
| `combineItems` | `(itemA, itemB) → InteractionResult` | Attempt to combine two inventory items |
| `examineItem` | `(itemId, verb?) → InteractionResult` | Use a verb on an inventory item |
| `getVisibleObjects` | `() → AdventureObject[]` | Return objects in the current view that `isObjectShown()`: their own visibility (show/hide), or with `visible_with` their leader's (recursively), and `visible_when`. Derived objects are never written to `objectVisibility`, so the soft-lock search keeps no bit for them and needs no change |
| `speakerPortrait` | `(speaker) → Portrait \| null` | `setting.speakers[speaker]`: the first `variants` entry whose `when` holds, else `portrait`, named by the key unless it has a `name`. `deliverLine()` frames a line with a `speaker` and no `portrait` with it (and records the portrait's name as the line's speaker, so the talk box doesn't repeat the frame); `show_dialogue` with a `speaker` likewise. `deliverLine()` also calls `turnToTalk()`: with `character.talk_facing` "side"/"camera", a hero line said while `_characterPos.facing` is "up" (not hiding or posing) turns him toward the room's middle or down. `interact()` calls it too for a click with no matching interaction: the object's `description` on a Look, and a catch-all from `fallbackEntry()` unless it came from the object's own `fallbacks` (`from: 'object'`, a person's own voice); it runs from the click's command, so co-op screens turn alike (the Marguerite's first room, Dec 27 2026: a knife on Odile was said side-on, a Hand on the island from behind). A line said while a pose of his own plays (`posingAsHero()`: a pose object in `heroPoses`, hiding, or a `sprite_set` step) is kept in `_turnAfterPose`, and `afterPoseTurn()` turns him for it when that pose plays to its end (`playPose`'s finish; a click, `asAction`, drops it; a pose whose `then` goes straight on into another pose, directly or at the end of a `traverse`, keeps it for the last pose's end, `chainsHeroPose()`: the Marguerite's knock, reach, knocked back, spun round, then told to us); a `hide_player: false` pose doesn't hold him. A line said while a `character.walk_in` is planned but not yet drawn (`_walkIn` set) also writes the turned facing into `_walkIn.end`, which the player gives him as the walk ends (an arrival line no longer ended side-on; `AdventureEngine.walkinturn.test.ts`). It runs wherever `turnToTalk` runs, so a co-op guest gets it at the host's moment with the line's turn. In co-op a guest (`timing` 'follow') turns him for a timed line only at the host's moment: whether such a line waits its turn hangs on each screen's own voice, so `sayMessage` keeps the line under its gate's id in `lineTurns`, `deliverLine` skips the turn when the guest says (or `skip`s) it by its own timing, and `hostRan` makes the turn when the host's word for that id comes; a line said at the host's word (`sayQueued`) turns him as it is said. His facing is in the fingerprint, so a turn on one screen's timing left him facing "down" on one and "right" on the other after a line over a pose (Dec 23 2026). Tests: `AdventureEngine.speakers.test.ts`, `AdventureEngine.coopfacing.test.ts` |
| `getAvailableVerbs` | `(objectId) → string[]` | Scan interactions to find which verbs have satisfied conditions |
| `getUsableItems` | `(objectId) → string[]` | Find which inventory items have valid `use_item` interactions on this object |
| `showMessage` | `(text) → void` | Display an arbitrary message |
| `dismissMessages` | `() → void` | Clear the current message queue |
| `decayNoise` | `(amount) → void` | Reduce noise level (used by killer AI timing) |
| `getMessages` | `() → string[]` | Copy of current message queue |
| `getInventory` | `() → Item[]` | Full Item objects for items in inventory |
| `getNoiseLevel` | `() → number` | Current noise level 0-100 |
| `getGameOverResult` | `() → GameOverResult \| null` | Win/lose state if game is over |
| `getAmbientText` | `() → string` | Phase-aware ambient text (falls back to setting) |
| `canGoBack` | `() → boolean` | Whether the view history stack has entries |
| `getBackLabel` | `() → string \| undefined` | Custom back button text for close-up views |
| `getHint` | `() → string \| null` | Last matching entry of the current view's `hints` array; an entry with a `nudge` returns the nudge the first time (remembered in `hintsNudged`, kept by snapshots), then its text |
| `getStatusLine` | `() → string \| null` | The first `setting.status_line` entry whose conditions hold, with `{flag:name}` filled in, and `{secrets}`/`{secrets_total}` (the `setting.secrets` found this game, and how many there are) |
| `getCharacterPlacement` / `setCharacterOverride` | | Current view's character placement, merged with any `set_character` override |
| `getCloseupImage` / `dismissCloseup` | | Image set by `show_closeup` |
| `getDialogue` / `selectDialogueChoice` / `dismissDialogue` | | Branching dialogue opened by `show_dialogue` |
| `getActiveWidget` / `pressWidgetKey` / `submitWidget` / `closeWidget` / `isWidgetSolved` | | Puzzle widget overlay opened by `open_widget` (see [Puzzle Widgets](#puzzle-widgets-keypad-overlay)) |
| `getPendingSounds` / `clearPendingSounds` | | Sounds queued by `play_sound`, played by `AdventurePlayer` |
| `isGlowing` / `getForeground` / `getLineRider` | `(obj) → boolean`, `(viewId?) → ForegroundMask[]`, `() → string \| null` | Engine-drawn art: whether a sprite's `glow.when` holds; the view's `foreground` masks whose `when` holds; the `line` object the hero is travelling (`traverse.along`) until the route's `seconds` end |
| `isBusy` | `({lines?}) → boolean` | The game is not at rest: a pending `delay_then`/`later()` timer or `sequence` beat (`pendingWork`), a cutscene, a traverse or walk-in not yet taken, a hero on a line, and (unless `lines: false`) a line being said or queued. The browser harness's `idle()` waits on it plus `window.__uiBusy()` (a walk in progress, input locked, a cinematic up) instead of fixed sleeps; `play.cjs` waits on it before and after every step, a tour stop with `wait_for: "idle"`; `idle(page, {timers: false})` leaves out the pending timers (a tour stop's `"wait_timers": false` between its click steps: a delay meant to fire later, wherever the hero is by then, such as Halfmoon's matches drying while he goes upstairs, is not waited out before the next click). Beats waiting for a voice (`after_voice`, `at_voice`) count as `pendingWork`, so they hold it even with `lines: false` (tests: `AdventureEngine.engineart.test.ts`, isBusy) |
| `isLockedMoment` | `() → boolean` | A staged moment is under way: a `sequence` that says a `lock_input` line still has beats to come (`lockedWork`, counted beside `chainWork` in `runSequence`), its pauses included; since the Marguerite's round 16 also a `play_pose` begun in one of its beats until the pose's `then` has run (`lockedPoses`, per epoch, counted while `lockedDepth` > 0 as a beat is applied), and a `lock_input` line queued behind the line being said (`lineQueue`); since round 17 also a `lock_input` line still being said (`lockedTexts`, filled in `deliverLine`), so the moment holds to the end of its last line; since Halfmoon's round 24 also a `sequence` marked `lock_input: true` (`lockedSequences`, a WeakSet of its beats, its remaining beats added as `runSequence` re-queues them), which counts as a locked sequence with no locked line, and a `play_cutscene` started while the moment holds (`_pendingCutscene.locked`) until `finishCutscene`. Every other click path asks `momentHoldsClick` (`heldClick.ts`): `handleEmptyClick` (floor, water, the hero) only skips the line, `handleItemSelect` only takes the item in hand, `handleItemExamine`, `handleHint` and `handleAction` skip and return, and the double-click quick exit counts the moment as locked (the Marguerite's round 17: a click on the water mid-climax answered "Teo's rule…"). `AdventurePlayer.handleObjectClick` holds a click (`holdsForMoment` in `client/src/heldClick.ts`: every verb, a Look or Talk answered in place too since Follow the Water's round 22, never in co-op) as a `staged` `HeldClick` and plays it through `playHeld` once `isLockedMoment()` and `isStaging()` are both false (30 s at most, `STAGED_CLICK_MS`); `handleEmptyClick` skips the line instead of walking. Follow the Water round 21: a Hand on the tin in a pause of the opening walked her there and the seated pose (the crash placement's `sit` set) came back at the tin. Since the Marguerite's round 18: `isLockedMoment()` clears `lockedTexts` once it answers false (and `clearLineQueue()` clears it), so the same words said later are not a locked line; `findMatchingInteraction` returns null for an object with no `interactions`; `handleObjectClick` treats a click on the view's `character.object_id` while `isLockedMoment()` or the walk job is `locked` as an empty click (`heroClickIsEmpty` in `heldClick.ts`: skip the line, hold nothing; single player), since round 19 a click on any other object that is no way out (`engine.isExit` and not Look, Talk or an item) is empty too while `isLockedMoment()` (`thingClickIsEmpty`: skip the line, hold nothing), except in the opening (`playerActedRef`: no `runInteraction` yet this game, or `prologueRef.current.active`), where `holdsForMoment` still holds it, as an `opening` `HeldClick` that also waits while a line is said or queued (`heldClickTurn`'s `now.talking`; Tilly's round 4: a click held from the opening's locked lines cut off its unlocked third line); and a locked moment folds an open item tray (`trayFoldTurn` in `client/src/trayFold.ts`: fold as the moment starts, pin it again after if it was pinned). Tests: `AdventureEngine.lockedmoment.test.ts`, `heldClick.test.ts`, `trayFold.test.ts`; in the browser `play.cjs --early-click <obj>` and a `walk_away` step's `hero` and `thing` targets (a real mouse click on the hero, and on a visible object that is no way out, then 3 s watched for a stray line: `strayAfterMoment`) |
| `isAtRest` | `() → boolean` | Nothing said or waiting its turn (lines, voice waiters and starters), no chain still at work (`chainWork`: sequence beats, chained delays), no pose (`_posing`), traverse, walk-in, line ride, pending cutscene or object run, no dialogue or widget open, not over. Unlike `isBusy` it ignores plain timers (a kettle a minute off). `AdventurePlayer` shows a reached password only after about a second at rest (with `talkingNow()`, `window.__uiBusy()`, no close-up, journal, ☰ menu or code screen; 30 s at most), at the picture's other edge from the subtitle band (tests: `AdventureEngine.passwords.test.ts`) |

---

## Condition System

Conditions are the gating mechanism. Every interaction has a `when` array of conditions. **All must be true** (implicit AND) for the interaction to fire.

```typescript
private evaluateConditions(conditions: Condition[]): boolean {
  if (conditions.length === 0) return true;  // empty = always matches
  for (const c of conditions) {
    if (!this.evaluateCondition(c)) return false;
  }
  return true;
}
```

An empty `when` array always passes — unconditional interactions fire regardless of game state.

### All Condition Types

| Type | Tests | Fields | Status |
|------|-------|--------|--------|
| `flag_is` | A flag equals a specific value | `flag`, `value` | Implemented |
| `flag_not` | A flag does NOT equal a value | `flag`, `value` | Implemented |
| `object_state` | An object is in a specific state | `object`, `state` | Implemented |
| `has_item` | Player has an item in inventory | `item` | Implemented |
| `not_has_item` | Player does NOT have an item | `item` | Implemented |
| `view_is` | Player is in a specific view | `view` | Implemented |
| `not_in_view` | Player is NOT in a specific view | `view` | Implemented |
| `object_visible` | An object is shown now (`isObjectShown`: not hidden, its `visible_with` leader and `visible_when` hold) | `object` | Implemented |
| `object_hidden` | An object is NOT shown now | `object` | Implemented |
| `phase_is` | Game is in a specific phase | `phase` | Implemented |
| `is_hiding` | Player is currently hiding | *(none)* | Implemented |
| `not_hiding` | Player is NOT hiding | *(none)* | Implemented |
| `noise_above` | Noise level exceeds threshold | `threshold` | Implemented |
| `noise_below` | Noise level is below threshold | `threshold` | Implemented |
| `item_count` | Player has at least N items | `count` | Implemented |
| `all_of` | Logical AND — all sub-conditions must pass | `conditions[]` | Implemented |
| `any_of` | Logical OR — at least one sub-condition must pass | `conditions[]` | Implemented |
| `widget_solved` | A puzzle widget has been solved | `widget` | Implemented |
| `patrol_near` | A patrol is about to come into, or is in, the player's room | `patrol` | Implemented |
| `meter_below` / `meter_above` | A meter's value is below / above a threshold | `meter`, `threshold` | Implemented |
| `cycle_is` | A cycle is in a phase right now | `cycle`, `phase` | Implemented |
| `patrol_active` | A patrol is mid-sweep anywhere | `patrol` | Implemented |
| `pursuer_near` | A pursuer is within `threshold` moves | `pursuer`, `threshold` | Implemented |
| `checkpoint_is` | The saved zone start is this checkpoint | `value` | Implemented |
| `killer_is` | Killer AI is in a specific state | *(stub)* | **Stub — returns `false`** |
| `time_after` / `time_before` | Game clock past / before a time | `seconds` | Compares `_clock`; `advanceClock` runs `runEvents()` when any event trigger reads the clock |

### Composite Conditions

`all_of` and `any_of` nest arbitrarily deep:

```json
{
  "type": "all_of",
  "conditions": [
    { "type": "has_item", "item": "keycard" },
    {
      "type": "any_of",
      "conditions": [
        { "type": "flag_is", "flag": "hacked_terminal", "value": "true" },
        { "type": "object_state", "object": "door_panel", "state": "overridden" }
      ]
    }
  ]
}
```

*"Player has the keycard AND (has hacked the terminal OR overridden the door panel)."*

Since the top-level `when` array is an implicit AND, `all_of` is mainly useful inside `any_of` for nested logic.

### Default Behavior

Unknown condition types return `true` — the engine fails open, preventing undefined future condition types from breaking existing adventures.

---

## Effect System

Effects mutate game state. When an interaction matches, its `then[]` array executes in order. The `applyEffects` method returns an array of message strings for display.

### All Effect Types

**Narrative:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `message` | `text`; `voice`, `style`, `spoken`, `static`, `lock_input`, `journal`, `portrait`, `position` | Display a line (logged to the journal; `lineStyles`, `topLines` and the lock list are read by `AdventurePlayer`) | Implemented |
| `random_message` | `messages[]` | Pick and display a random message from the list | Implemented |

**State Mutation:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `set_flag` | `flag`, `value` or `add` | Set a progress flag (defaults to `"true"`); `add` adds a number to the flag's numeric value (a counter; the soft-lock search stops if a condition it needs reads one) | Implemented |
| `set_state` | `object`, `state` | Change an object's state string | Implemented |
| `add_item` | `item` | Add item to inventory (no duplicates) | Implemented |
| `remove_item` | `item` | Remove item from inventory | Implemented |
| `show_object` | `object`, `at_hero`?, `hero_offset`? | Make an object visible in its view. `at_hero`: `placeAtHero()` writes `objectPositions` (as `move_object`'s end does) from `_characterPos`, else the view's character spot, plus `hero_offset`; a sprite's feet there, a plain hotspot's box centred on them with its foot there. `objectPositions` is in snapshots (saves, undo) but not in the soft-lock search's state (reset per state) or co-op's `stateHash`, so it is presentation. Tests: `AdventureEngine.athero.test.ts` | Implemented |
| `hide_object` | `object` | Make an object invisible | Implemented |
| `move_object` | `object`, `path`, `seconds`/`speed`, `facing`, `hide_at_end`, `fade_out`, `size`, `then` | Put the object at the path's end at once: `objectPositions`/`objectFlips` (in `snapshot()`/`restore()`, applied by `placed()` in `getVisibleObjects`, `getApproach`, `getObjectFocus`), and `objectVisibility` false with `hide_at_end`; record an `ObjectMove` (the object as it looks at the end, its view, the path from where it stood, seconds, fade, `startedAt`) unless the object was hidden or `immediateDelays` is on; `then` on `later(seconds)`. `getObjectMoves(viewId?)` lists runs not yet over (and `isBusy()` counts them); `GameView` draws each with `ObjectRunner` (`pointAlong`, `runnerAt`: steady speed, the `size` eased by ratio along the run and drawn through the sprite's `sizes` by `depthSprite`/`pickSize`, fading over the last `fadeOut` seconds, pass-through, depth-sorted by its feet) in place of the object's sprite, and skips the sprite's own `fade_out` ghost; prefers-reduced-motion draws no runs. The soft-lock search counts `hide_at_end` as a visibility write. Tests: `AdventureEngine.moveobject.test.ts`, `tools/test/softlock-search.test.mjs` | Implemented |
| `object.enter` / `object.leave` (object keys, not effects) | `path`, `seconds`/`speed`, `facing`, `sprite`; enter `when`; leave `verbs`, `fade_out` | Presentation only, in `engine/comings.ts` (every number from the JSON checked: `runPoints` drops non-finite points and clamps to 480 x 360 past the canvas, at most 32; `runSeconds` caps at 30 s; `runSprite` takes a run sheet only with a file and finite positive frame sizes). `enterView()` → `comeIn(view)`: clears this room's `_away` entries, then (unless `immediateDelays`) records an `ObjectMove` for each shown sprite object whose `enter.when` holds, from its path to its spot. `interactNow()` → `goOff(obj, verb)` after an answered interaction's effects: if `sendsOff(leave, verb)`, the object goes into `_away` (id → room; `getVisibleObjects` skips it, so it is neither drawn nor clicked) and a hidden `ObjectMove` runs it off. `_away` is not in `snapshot()`, so saves, `stateHash` (co-op) and the soft-lock search never see it; `restore()` clears it on a change of room; with `immediateDelays` nothing runs or goes away. Validator: `tools/lint/comings.mjs` (`leavesOn()` also lets words-picture, reactions and the showcase checklist count a leave as drawn). Tests: `AdventureEngine.comings.test.ts`, `tools/test/comings.test.mjs` | Implemented |
| `transform_item` | `item`, `into` | Replace one inventory item with another in-place | Implemented |
| `equip_item` / `unequip_item` | `item` | Put a held item with a `wearable` definition into (or take it out of) its slot; `CharacterSprite` draws equipped overlays through `engine/wearables.ts` → `placeWearable()`: with `anchor` the overlay's `pivot` goes on the sprite set's `anchors[name][row][column]` point for the current frame (mirrored with him; `back` facing up, `side` facing left or right, by the direction of the row actually drawn; no point and no offset = not drawn; a set's `wear_pose` picks the wearable's `poses[name]` picture whatever the facing, mirrored for left, tested in `wearables.pose.test.ts`; a `side` picture with `behind: true` comes back as `WearableBox.behind` and `CharacterSprite` draws it before the hero, one z-index under him and over his shadow), otherwise the fixed offset. `add_item` auto-equips when `wearable.auto_equip` is set, and `remove_item` unequips. A worn item's `sprite_sets` (set → carry set) swap the body drawn under it: `CharacterSprite` draws `carrySet(placement.sprite_set, worn, sets)` (`engine/wearables.ts`; the first worn item that names the set and whose carry set exists and draws this facing, its `directions`, left read as right; tested in `wearables.carry.test.ts`), Follow the Water's torch held out ahead side-on, the Marguerite's lamp on her breastplate. Tests: `AdventureEngine.engineart.test.ts`, `AdventureEngine.wornLamp.test.ts` | Implemented |

**Navigation:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `set_view` | `view`, `at`?, `sound`? | Navigate to a different view (pushes current to history stack); applies `setting.noise_decay`; records `sound` for `takeTransitionSound()` | Implemented |
| `add_score` | `points`, `id`?, `bonus`? | Add to the score (`getScore()`); with `id` only once (`scoredIds`, in snapshots). `bonus: true` adds to `getBonus()` instead (`_bonus`, in snapshots), never part of `max_score`; the end card shows it as its own line (`scoreLines.bonusLine()`: `setting.bonus_format` with `max_bonus`, `setting.bonus_none` when none was found, else no line; `EndScreen` `bonusLine`, `[data-end-bonus]`) | Implemented |
| `play_animation` | `object`, `frames`?, `fps`? | Show the object and bump `getAnimationRun(id)`; GameView keys the sprite on it, so it restarts. With `frames`, `animationOnce[id]` keeps `{frames, fps, at}`; `getAnimationOnce(id, spriteFps)` offers it only while it can still be playing (its frames at its fps, plus 0.25 s), so a room re-entered later shows the loop; `SpriteObject` takes it at mount (`once`), steps it on a timer, then starts its own loop at step 0. Presentation only: not in snapshots, saves or the soft-lock search. Tests: `AdventureEngine.animonce.test.ts` | Implemented |
| `set_character` | `x`, `y`, `facing`, `sprite_set`, `frame`, `flip_h` | Override the character placement for the rest of the session (e.g. swap to a helmet sprite set). Where he stands (`_characterPos`, recorded at a walk's end) wins over the override in `getCharacterPlacement()`, so a `facing`, `x` or `y` is also written there: he turns at once without moving, until the next walk records a facing (tests: `AdventureEngine.setcharacter.test.ts`) | Implemented |

**Noise:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `add_noise` | `amount` | Increase noise level (clamped to 100) | Implemented |
| `set_noise` | `amount` | Set noise level to an exact value (clamped 0-100) | Implemented |

**Game Flow:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `game_over` | `result` (win/lose), `reason` | End the game with a message (`GameOverResult.text` is `reason` and then every `epilogue` part whose `when` holds, joined with a space); optional `title`, `sound`, `voice` (in full screen the end card waits for the last line (`captionTime.ts` `endCardDue`: an unvoiced line its reading time, a voiced one heard to its end or still sounding only until its voice ends plus `END_AFTER_VOICE_MS`, 0.7 s, so a death that carries the hero out of frame on her last words doesn't leave an empty room up for seconds; 25 s at most; a click or key brings it at once), then plays `voice`, kept on `GameOverResult.voice`: the `game_over`'s own, else the first shown `epilogue` part's `voice`; with `voice_parts` the reason's `voice` and then each shown part's, kept on `GameOverResult.voicesAfter` and played one after another as each clip ends; an `epilogue` part with `narrator: true` is never joined: its text is `GameOverResult.closing`, drawn under the card's text in italics (`data-end-closing`), and its voice goes last in `voicesAfter`, or is the card's `voice` when nothing else is voiced), `image`/`image_fit` (`GameOverResult.image`/`imageFit`, through `resolveAsset()`, `data-end-image`; the validator checks the file), `celebrate` (`GameOverResult.celebrate`, unset = wins only; `shouldCelebrate()`). The end screen is `components/EndScreen.tsx`: a win (`data-game-over="win"`) is a light warm wash over the room and a cream-and-gold card (`data-win-card`) with the picture framed at its top, the score as a pill and a canvas confetti burst (`Confetti`, `data-confetti="on"|"done"`, 2.6 s, skipped under prefers-reduced-motion); a death (`data-game-over="death"`) is the dark curtain with the picture as backdrop, **Restart from…**/**Undo**/**Restart**/**Main menu**. AdventurePlayer still decides when it appears (the full-screen card waits for the last line: its reading time, at most 9 s, unless that line's voice has already been heard to its end (`voiceDoneKey`, set by the voice element's `ended`), when it is `END_AFTER_VOICE_MS` (0.7 s), so a voiced closing line is not followed by a long silent pause; owner, Dec 24 2026) and plays `voice` then The `--showcase` checklist's walk-out row (`winFinale()` in `tools/lint/showcase-checklist.mjs`) wants something seen to move before a win (a walk out, or a `move_object` bringing something in) and fails a `fade_to_black` that fades back up before the card (its beat timed by the clock after a voiced line, or the card waiting past the black) | Implemented |
| `advance_phase` | `phase` | Move to a new phase, run its `on_enter` effects | Implemented |
| `start_hiding` | `object`, `at`, `steps`, `then` (optional) | Player enters hiding; shows the `object` pose until hiding ends (`endHiding()` puts it away), stands him at `at`. **Getting in** (`steps`, `then`): the hiding and `at` start at once; `enterHiding()` shows each step through `showHeroPose()` on `later()` (so at once under `immediateDelays`, as `playPose()`), each a hiding pose itself (`_hidePose`, so a walk click mid-way uses that step's own `exit_steps`), then the pose and `then` (through `asTimed`, a timed line). Each step goes on only while `_hideRun` (bumped by every `start_hiding`) is the run's and he still hides in the step it showed: a walk, `stop_hiding`, a `play_pose`, another hero pose or a newer hiding stops it and drops `then`. Without steps `then` runs at once. `isExit()` already reads every `then`; `exitHint()` reads a `start_hiding`'s. The soft-lock search folds a `start_hiding` as neutral only when its `then` is; the delay-after-pose lint counts the steps' seconds as a pose's; pose-fit checks the steps with the pose. Tests: `AdventureEngine.hidingenter.test.ts`. One hero at a time: the constructor collects `heroPoses` (every `start_hiding` object and `play_pose` step without `hide_player: false`), and `showHeroPose()` (used by `start_hiding`, `playPose()`, and `show_object`/`play_animation` of a hero pose) puts every other hero pose away first; a `start_hiding` with no `object` puts the current `_hidePose` away. A hero pose shown while he isn't hiding starts a pose-only hiding (`_poseOnly`, kept in snapshots) so the character isn't drawn beside it; a `hide_object` of that pose ends it. `play_pose` and `start_hiding` run from outside the adventure (a tour's effects) add their objects to `heroPoses` too. `getHeroPosesShown()` lists those showing (the tour's `heroes` expect). Tests: `AdventureEngine.pose.test.ts` (one hero on screen at a time). **Getting out** (`object.exit_steps`): `getHidingExit()` reads the hiding pose's steps (sprite objects in this room, sounds resolved) and changes nothing; the player's `startWalk()` reads it before `stopHiding()` (the hiding ends at once, so undo, saves and the soft-lock search see no new state), then shows each step's object in his place (`GameView` `heroStandIn`: drawn as a visible object, the character not drawn; while any pose stands in for him, `GameView` paints each of his sheets as one see-through pixel at his feet at the size he is drawn (`heroSheets.ts` `keptSheets()`, + test), so the frame he comes back in never draws him blank: an unpainted sheet could come back undecoded, and Blackmarsh's opening showed no one for a frame as he stood up, Dec 7 2026), plays its sound, and on the last one starts the walk to the latest click (`exitRef`: a click meanwhile replaces the target; a new hiding, another room, game over or `getEpoch()` changing drops it; `__uiBusy` counts it). Skipped mid-walk and under prefers-reduced-motion. Tests: `AdventureEngine.hidingexit.test.ts` | Implemented |
| `stop_hiding` | *(none)* | Player exits hiding | Implemented |
| `play_pose` | `object`+`seconds` or `steps`, `also`, `instead_of`, `hide_player`, `then` | `playPose()`: hides the `instead_of` objects that are showing (shown again at the end, before `then`), shows each step's object in turn (a step's `sound` goes to the pending sounds as it shows; its `effects` run then, or on a `later()` at `at_frame / frame_rate` seconds capped at the step's `seconds`, each step's once: `finish()` runs any not yet run, so cutting the pose short never drops a deed) (with `hide_player` on, as the hiding pose: `_isHiding`, `_hidePose`, so walking or a physical action puts it away through `endHiding()`), each step on `later()` (a timer cancelled by the epoch like `delay_then`; at once under `immediateDelays`). A step that finds the hero no longer hiding in that pose skips the rest; the end hides the last step and `also`, ends the hiding and runs `then` (a voiced line there replaces the lines on screen). `isExit()`/`exitHint()` look into `then`. **Hero-set poses** (`play_pose` steps with `sprite_set`): `playPose()` puts `_heroPose = {set}` on the engine instead of showing a pose object; `getCharacterPlacement()` returns that set (dropping any set_character `frame`), so `CharacterSprite` draws it at his own spot with his facing row, `depth_scale`, `sizes`, shadow and `sprite_filter`, restarting the sheet at frame 0 as the set changes. Each pose bumps `_heroPoseRun`; a step goes on only while its run is the current one. `endHeroPose()` (called by `endHiding()`, so by a walk's `stopHiding()` and a physical action, and by `start_hiding` and `set_view`) puts him back in his own look. At the pose's end, if the game is over (or its `then` ends it in the same room), the set is held on its last column (`_heroPose.frame`), which `snapshot()` carries as `heroPose` (only a held one: a pose under way is timed work, so undo and saves never freeze him mid-fall); `restore()` takes it back. Steps are timed on `later()` like every pose, so co-op guests replay them on the host's beats; the soft-lock search runs them at once. Tests: `client/src/engine/AdventureEngine.heropose.test.ts`. Tests: `AdventureEngine.pose.test.ts`. **One figure at a time** (presentation only, Tilly's rounds 4 and 7, `client/src/poseFade.ts`): `GameView` watches `getHeroPosesShown()[0]`; as a pose object whose sprite has `fade_in` takes his place, he is kept drawn and faded out over the same seconds (`poseFadeRef`, a requestAnimationFrame tick, `heroFadingOut` overriding `heroHidden`), and the pose's own fade-in waits until he has gone (`figureClearRef`, passed to `SpriteObject` as `fadeDelay`, an animation-delay read at mount); as one with `fade_out` goes he stays at 0 until it has faded, then fades back in (`heroPoseFade`'s `wait`). A pose step leaving (a fading copy in `fadingRef`) sets the same clear time, so the next step fades in after it, and a one-shot fades out on its last frame (`lastFrameOf`), never restarting at frame 0. A cut under reduced motion | Implemented |

**Presentation:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `set_animation` | `object`, `value` | Change or clear (`""`) an object's `visual.animation` | Implemented |
| `show_closeup` | `image`, `layers` | Show a detail image in a dismissable overlay (`getCloseupLayers()`) | Implemented |
| `camera_zoom` | `focus`, `zoom`, `seconds` | Push the room's camera in on a point (`takeCameraZoom()`; AdventurePlayer's `fxCam`, `data-camera-zoom`; under `setting.pixel_art` a zoom of 2 or more is rounded to a whole number by `pixelPushZoom()` in `pixelArt.ts` and its offset to whole pixels) | Implemented |
| `visual_cue` | `cue` (`shake`, `red_pulse`, `flash`, `flicker`, `dim`, `fade_to_black`), `shake`, `color`, `seconds`, `hold`, `fade_back` | Sets the same screen cue as a patrol's `warn_cue` (`takeScreenCue()`); `fade_to_black` carries a `fade` {down, hold, up} AdventurePlayer draws a fade through `client/src/fadeCue.ts` (`cueShows`, `fadeStops`, `holdsBlack`, `fadeOpacityAt`: the black's opacity set each animation frame on the main thread, never a compositor animation, so it can't lift over a room not yet redrawn; + test): a fade plays out over a game that has just ended, so a card timed inside its hold comes in the black, and the black is held under the card (a `data-fade-held` layer) instead of fading back up; other cues stop at game over; while a fade shows, the full-screen HUD (meters, the hint corner, the prominent actions: `data-hud-blackout`, and the `data-hud-fade`/`data-hud-dim` parts) runs the same keyframes (`kq-hud-black-<seq>`), down with the black and back up with the picture, so nothing of the HUD sits over a full black (Follow the Water polish round 7, the fig climb); the items tray (`data-items-tray`) runs them too whether or not it has been seen yet (the Marguerite's polish round 13: the item column stayed lit over the climb's black), and while the room that came in under the black is still held black for its picture (GameView's `data-room-fade="hold"`) the HUD stays at 0, so it never comes up over a room that is still black; and while the fade shows there is nothing to click, so GameView's `hideVerbLabel` holds and the hover name and exit hint stand back (the Marguerite's first-room panel round 4: "→ The Reef" rode the climb into the dip) | Implemented |
| `play_cutscene` | `cutscene`, `wake`, `then` | Queue a `setting.cutscenes` cinematic (`getCutscene()`, `finishCutscene()`) | Implemented |
| `traverse` | `path` or `along` (+ `grip`, `get_on`, `get_off`), `seconds`, `sprite_set`, `facing`, `route_facing`, `at`, `then`, `hide_at_end`, `front`, `fade_out` | Move the character to the route's end and queue the route (`takeTraverse()`). The end's facing is decided there too (`at.facing`, `facing`, else `_characterOverride`'s or the view's), and AdventurePlayer's `finishWalk` never writes the engine when the drawing reaches the end: a write on the animation's own clock was a state change at one screen's moment, not the host's, and in co-op it left the games' fingerprints apart for good when the game ended before the other screen's animation did (Follow the Water's finale, Dec 2026). With `along`, the route is built by `engine/lines.ts` → `lineRoute()` from the object's `line` (from the end nearer `getCharacterPlacement()`, `grip` above the loaded curve), wrapped in `get_on`/`get_off`; `getLineRider()` names the line until `seconds` pass, and `GameView` draws it sinking under him (`fractionAtX`, `linePath` with `load`). The route is drawn at a steady speed, so the engine times the rest itself on `later()`: `front.object` is shown at the fraction of the route's length where the feet first cross `front.from_y`, and `hide_at_end` + `then` run after `seconds` (or length / `walk_speed`). `from_here`: the route is rebuilt as `findPath()` from `getCharacterPlacement()` to the path's last point. A click on a thing while the route is drawn (the walk job is `locked`) is held on the job (`held`) and played as `finishWalk` lets him go, through `heldClickTurn()` in `client/src/heldClick.ts` (run, wait while the input is locked or another traverse follows, or drop: another room, the end, a dialogue or widget, co-op, a walk of the player's own, 8 s; tests `heldClick.test.ts`); it used to be dropped without a word (Follow the Water round 20). A route under `TRAVERSE_MIN_LENGTH` (4 units) is sent as one point with `secs` 0 (no walk frames; `then` at once), and `traverseRef` in AdventurePlayer draws nothing for a one-point or zero-length route: a zero-length route once ran the locked walk job at speed 0 forever (the walk cycle in place, clicks ignored). `route_facing`: passed through `takeTraverse()`, and AdventurePlayer's walk job (`routeFacing`) draws every frame of the route at that facing instead of `resolveFacing()` per leg (backing down a bank on a rope while the route runs the other way). `fade_out`: passed through `takeTraverse()`; the walk job (`fadeOut`) sets `opacity` on his pose over the route's last seconds (`engine/walkStep.ts` `fadeOutOpacity`, a straight ramp; `CharacterSprite` fades his sheet, shadow and worn things together), and `finishWalk` holds him at opacity 0 until the engine hides him (`hide_at_end` lands on the engine's clock, a frame either side), the room changes or 3 s pass, so he never flashes back. Tests: `AdventureEngine.cuepoints.test.ts`, `AdventureEngine.traversehere.test.ts`, `AdventureEngine.routefacing.test.ts`, `AdventureEngine.engineart.test.ts` (fade_out), `walkStep.test.ts` Validator: `traverse-floor.mjs` (off the floor), `path-solid.mjs` (through listed furniture), the opt-in `walk-through.mjs` (through or onto a sprite standing in the room, a walk to a death included; a `from_here` walk read on `walkable.ts` `findPath`). Its `then` runs in the action's own talk chain (`inChain(talk, …)`), so a pose there held for its line (`ends_with_line`) is put away by a skip or a new action, and its words go with the action's; cut by a new action (`cutTalk`'s `poseCuts`, not a skip's `hurries`), the pose's own `then` runs through `dropHeroMoves`, so it never walks him back over the walk the player just started (Tilly's kneel at Biscuit, round 7; `AdventureEngine.traversechain.test.ts`) | Implemented |
| `show_dialogue` | `prompt`, `choices[]` | Open a branching dialogue; with a `speaker`, drops that speaker's lines still on screen (matched by id or `setting.speakers` name), so his face is never shown twice | Implemented |
| `open_widget` | `widget` | Open a puzzle widget overlay (`keypad` and `rhythm` are rendered) | Implemented |
| `play_sound` | `sound` | Queue a sound: a key of `setting.sounds`, or a path in the adventure folder | Implemented |

**Temporal and Conditional:**

| Type | Fields | Action | Status |
|------|--------|--------|--------|
| `delay_then` | `seconds`, `effects[]`, `chain`, `ambient`, `at_rest` | Run nested effects after a delay via `setTimeout` (cancelled by the epoch; `chain` also by a room change or a newer chain), inside `asTimed()`, so its lines wait their turn (see Timed lines wait their turn, below). `at_rest`: once due, it looks again every `AT_REST_POLL_MS` (250 ms) until `isAtRest()` (no line, pose, walk, cutscene, widget or dialogue) before running; single player only (`timing === 'none'`), so co-op stays on the host's beat (tests `AdventureEngine.atrest.test.ts`) | Implemented |
| `sequence` | `beats[]` (`wait`, `after_voice`, `effects`), `in_view` | `runSequence()`: beat 0 at once; each later beat is scheduled on `later()` (epoch-cancelled; at once under `immediateDelays`). With `after_voice`, it first waits on `voiceWaiters` for the previous beat's clip: AdventurePlayer calls `engine.voiceEnded(file)` when a clip ends, errors or is refused, and a fallback timer (`min(14, 1.2 + 0.07 × characters)` s) carries on if no report comes. When the previous beat said only unvoiced lines (`beatUnvoiced`, collected in `applyEffects` like `beatSaid`), `after_voice` waits `lineReadingSeconds()` of their text instead (`readingWaiters`, `pendingWork`); a beat that said nothing is not waited for. `in_view` drops the remaining beats once the view differs. `at_voice: N`: the beat is armed N s after the line is said, re-armed from `engine.voiceStarted(file)` (`voiceStarters`), and run at once if `voiceEnded` comes first; a later `after_voice` beat keeps waiting on the same clip (`keep_voice`). `isExit()`/`exitHint()` and the neighbour index look into beats. Tests: `AdventureEngine.sequence.test.ts`, `AdventureEngine.cuepoints.test.ts` | Implemented |
| `meter_add` / `meter_set` / `meter_transfer` | `meter`, `amount`/`value`, `to` | Change meters (`changeMeter()`) | Implemented |
| `set_checkpoint` / `clear_checkpoint` | `id`, `text`, `no_undo` | Save or forget a zone start | Implemented |
| `pursuer_divert` / `pursuer_reset` | `pursuer`, `amount` | Move a pursuer | Implemented |
| `sense` | `radius`, `bonus`, `kinds`, `text` | Name what is within N screens (`sense()`) | Implemented |
| `conditional_effect` | `when[]`, `then[]`, `else[]` | If/else branching on runtime conditions | Implemented |

**Stub (no-op, pending implementation):**

| Type | Purpose | Status |
|------|---------|--------|
| `trigger_event` | Activate an adventure event | No-op (condition-triggered events run automatically) |

### Recursive Effects

Several effect types are recursive — they call `applyEffects` internally:

- **`advance_phase`** — after setting `_currentPhaseId`, runs the new phase's `on_enter` effects
- **`conditional_effect`** — evaluates `when` conditions, then runs either `then` or `else` effects
- **`delay_then`** — schedules nested effects via `setTimeout`, which calls `applyEffects` and then `checkGameEndConditions`

This recursion is safe because all three eventually reach leaf effects (`message`, `set_flag`, etc.). There is no cycle detection — adventure authors must ensure no infinite loops.

### The `delay_then` Caveat

`delay_then` is the engine's only side effect beyond internal state mutation. It uses `setTimeout`, which means:

- Delayed effects run **asynchronously** — the interaction that triggered them has already returned
- Delayed effects push messages directly to `_messages` — but React won't see them until the next `bump()`
- The engine re-checks win/lose conditions after each delayed batch
- Scheduled delays are cancelled through the epoch (Undo, restart, cutscene, `cancelDelays()`); `chain` delays also by `chainEpoch`

### Timed lines wait their turn

A `message` that a timer brings must not talk over a line still being said. Effects that run from a timer go through `asTimed(stale, fn)`, which raises `timedDepth` (and stacks a `stale()` test): `delay_then` callbacks, `runSequence` beats that waited, `playPose` `then`, `runEvents`, and the clock's patrol warnings and next-door lines, cycle lines and pursuer lines (`timedLine()`, room-bound), `on_caught` and `on_strike`. In `applyEffects`, a `message` under `timedDepth > 0` goes to `queueLine()` when `isTalking()` or the queue is not empty, unless it has `interrupt: true`, its effect list holds a `game_over`, or `immediateDelays` is on (the soft-lock search). Everything else in the list applies at once.

- **Talking**: every new line (the `_messages` setter or `say()`) sets `talkUntil` to now plus `lineReadingSeconds(text)` (1.2 s + 70 ms a character, at most 14 s; appended lines extend it). A voiced line remembers its clip (`talkVoice`). AdventurePlayer reports `voiceStarted(file)` when a clip starts, `voiceStopped(file)` when a click's voice cuts it off, and `voiceEnded(file)` when it ends, errors or is refused: the voice keeps `isTalking()` true while it plays (60 s cap), and its end ends the line's reading time at once. Putting the lines away (`dismissMessages`, a click's `_messages = []`) ends it too.
- **The queue** (`lineQueue`, at most 4, the same text never twice) is checked by `scheduleLineFlush()`: at `talkUntil` (or every second while a voice plays; `voiceEnded` reschedules at once) plus a 0.35 s gap. `flushLines()` drops stale entries (epoch changed, game over, or the `stale()` captured when queued: a newer chain, the room left for room-bound lines or `in_view` sequences), then `deliverLine()` says the next one (a timed voiced line first clears the lines on screen) and calls the change listener, so the player plays its voice.
- `restore()` and `dispose()` clear the queue and the talking state. Tests: `AdventureEngine.linequeue.test.ts`.


### Skipping talk

Every player action runs inside `asAction()`: `interact`, `combineItems`, `examineItem` and `selectDialogueChoice` take a new chain number (`chainSeq`), make it `playerChain` and set `talkChain` while their effects run (`inChain()`). `noteNewLines` records the line's chain (`lineChain`); `queueLine` stores it with the queued line and `flushLines` delivers it back inside it. `runSequence` captures `talkChain` and runs every later beat (`after_voice`, `at_voice` and `wait` paths) inside it; a chained `delay_then` captures it too (a plain `delay_then` does not: its lines belong to no action). Pending beats and chained delays count in `chainWork` per chain (`isChainBusy()`); `wait` beats register in `hurries`. A `sequence` whose beats say a `lock_input` line (`saysLockedLine`, cached per beats array), or a delivered `lock_input` line, marks its chain staged (`stagedChains`).

- `skipLine(voice?)`: clears the lines, calls `voiceEnded` for the clip the UI stopped (and `talkVoice`/`voicePlaying`), so `after_voice`/`at_voice` beats go on, runs the `readingWaiters` whose unvoiced line was on screen, then runs the player chain's `hurries` that were waiting before the skip (not for a staged chain).
- `cutTalk()`: hushes `playerChain` (`hushedChains`) unless staged: its queued lines leave the queue for the journal, its `voiceWaiters` and `readingWaiters` run now. In `applyEffects`, a `message`/`random_message` under a hushed chain is logged to the journal and not said (no line, no voice, no `beatSaid`), unless the list ends the game; `runSequence` no longer waits for voices in a hushed chain. Every other effect applies.

`AdventurePlayer`: `skipTalk(click)` (when `talkingNow()`: a voice playing, a line in its reading time, or `isChainBusy()`) pauses the voice, calls `skipLine(file)`, releases any lock (the next locked line locks again; the engine keeps a staged chain's lines), and plays the next beat's sounds; a click within 300 ms of `lastSayAt` (the last action or voice start) skips nothing. It runs for an empty click (no walk), a subtitle click, a close-up click, a click on the `data-input-locked` layer (falling back to the "listening" ping), and Esc/Space/Enter in a capture-phase key handler (not while a dialogue, widget, cinematic, the journal or the menu is open, nor after game over). `handleObjectClick` keeps `lastAction` (`object|verb|item`): the same action while `isChainBusy()` or its voiced line is still playing (`isSayingLastAction()`) calls `skipTalk`; anything else calls `cutTalk(action)` (`stopVoice()` + `engine.cutTalk()`) before acting, as do a floor walk, a combine and an examine. Tests: `AdventureEngine.skiptalk.test.ts`.
### Item Consumption Is Never Implicit

`interact(objectId, 'use_item', itemId)` only selects and runs an interaction; it never touches the inventory on its own. An item leaves the inventory only through a `remove_item` / `transform_item` effect, or through `combineItems()` when the combination has `consumes: true` (which filters *both* inputs out, then pushes `result` if it isn't already held). This is why one item can be a kept tool in one interaction and a spent ingredient in another. Schema-level guidance: [ADVENTURE_SCHEMA.md → Item Consumption](docs/ADVENTURE_SCHEMA.md#item-consumption-tools-vs-ingredients).

Two engine behaviours adventure tooling must mirror exactly:

- **Visibility defaults to visible.** The constructor copies `initially_visible` as-is, so an object without the field stores `undefined`, and `getVisibleObjects()` hides only objects whose visibility is strictly `false`.
- **First match wins.** `findMatchingInteraction` returns the first interaction whose verb (and item) match and whose `when` passes, so flags read by an earlier, purely cosmetic interaction still decide whether a later, substantive one fires.

### Puzzle Widgets (keypad overlay)

Engine state: `_activeWidgetId`, `widgetAttempts: Record<id, number>`, `solvedWidgets: Record<id, boolean>`.

- **`open_widget`** sets `_activeWidgetId`.
- **`getActiveWidget()`** returns the widget definition, and `AdventurePlayer` renders `KeypadWidget` for it.
- **The component** keeps the in-progress entry locally, and calls `pressWidgetKey()` per key, which applies `noise_per_interaction`.
- **`submitWidget(entry)`** runs when the entry reaches `code_length`:
  - **Correct:** clears `_activeWidgetId`, marks the widget solved, runs `on_solve`, and puts its messages in `_messages`.
  - **Wrong:** runs `on_fail`, increments the attempt count, runs `on_max_fail` every `max_attempts` and resets the count, and returns the next `fail_text` line for in-widget feedback.
- **`closeWidget()`** dismisses without side effects.
- **`widget_solved`** reads `solvedWidgets`.
- **A pixel-art reference** (`setting.pixel_art`, `KeypadWidget` `crispReference`; the Marguerite's polish round 8: its Morse card, 2x nearest of a 364 px card, broke letters at any other size): the card is drawn at a whole step of its file's pixels on the device (8 to 1, then 1/2, 1/3, 1/4: `crispStep()` in `client/src/crispScale.ts`, from the box it would take, the stage's fit and `devicePixelRatio`), pixelated at 1 or more and smoothed below 1. Its box is never smaller than the drawn picture (the step's 8% slack let it spill over the Clear row on a phone). Below 1 it carries "Tap to read", beside the card (left of it beside the keys, right of it above them), never on its letters: a click opens it alone over the widget at the biggest crisp step the window takes (Esc closes that first). Painted games keep the old reference sizing.
- **Reference marks** (`reference.marks`, `KeypadWidget` `referenceMarks`; Tilly's round 9): AdventurePlayer passes the marks whose `when` holds now, and the widget draws each as a gold ring (a radial glow and a border, pulsing at 1.6 s, still under reduced motion) placed in percentages of the picture's box, so it sits on the same spot at any size, crisp or smoothed. Presentation only: nothing in the engine reads a mark.
- **The HUD under an open widget**: the player marks its full-screen box `data-widget-open` and hides every fading, dimmed and blacked-out HUD piece (items tab and column, menu, hint, room name, score, status line) and the verb chip while a widget is open: on a phone the Morse widget lay over all of them.

The soft-lock search models an open widget with three actions: the correct entry, one wrong entry, and close.

### Adventure Validator (`tools/validate-adventure.mjs`)

Static checks for mistakes that parse fine but silently break play. It scans for duplicate keys with its own tokenizer, because `JSON.parse` keeps the last duplicate. It also flags `use_item` interactions with no `item` (because of the first-match rule above they can never fire), object IDs used where item IDs belong, unknown item/object/view references, ambient lights missing numeric fields, missing asset files, and off-canvas hotspots and sprite anchors. `--views <prefix>` scopes the object checks to one act.

### Game Clock and Patrols

`AdventureEngine` keeps `_clock` (seconds of play). The engine never reads real time: `AdventurePlayer` runs a `requestAnimationFrame` loop that calls `advanceClock(dt)` (dt capped at 0.25 s) while the player is in control, and stops it for the intro, the wake-up, dialogue, widgets, close-up overlays, game over and a hidden tab. The engine also refuses to advance while `isClockHeld()`: a dialogue or widget is open, a hold is on (`holdClock('voice', …)`, set by the player each frame when `setting.clock.hold_for_voice` and a voice or `lock_input` line is playing), or the view is a close-up and `hold_in_closeups` is set (not a `cctv` view). `restore(snap, { patrolGrace })` (the death screen's Undo passes 15) shifts any patrol due in the player's room within that many seconds (`patrolShift`, part of the snapshot). An `on_caught` that doesn't end the game adds the visit to `patrolSpared`, so it doesn't catch him again that visit. `advanceClock` runs `adventure.patrols`: `patrolStatus()` works out, for the room the player is in, whether a patrol is approaching (within `warn_seconds` of a leg's `enter`) or here (between `enter` and `leave`) in the current or next sweep. On approach it queues `warn_sound` (a `setting.sounds` key or a path) and sets the warning message, once per leg; when it comes in it queues `enter_sound`; when it comes into a room next door to the player's (rooms linked by a Move interaction's `set_view`, either way, indexed on first use) it queues `nearby_sound` once per leg and shows the leg's `nearby_message` (the player's room is `playerRoom()`: a close-up sub-view with `back_label` counts as the room it was opened from); while it is here and the player is neither hiding nor covered by the leg's `safe_when`, a per-patrol timer counts up (at most 0.25 s per call) and at `notice_seconds` runs `on_caught`. It returns true when the UI should redraw (and play pending sounds). `getPatrolSightings()` gives GameView each patrol in the player's room with its position along its `path` (even pace), mirroring and fade; GameView draws it with `SpriteObject` (`passThrough`, scaled by `depth_scale`) and hides the character while `isHiding()`. Hiding ends on any non-LOOK/TALK interaction and when a walk starts (`stopHiding()`). A patrol with `first_after` has no fixed start: the first `advanceClock` at which its `when` holds records the clock in `patrolStarted`, and `patrolFirst()` puts the first sweep `first_after` seconds later (null, so no patrol, until then). The clock and `patrolStarted` are part of `snapshot()`/`restore()`, so Undo after a patrol death rewinds time too. `patrolStatus()` and `getPatrolSightings()` take an optional view id: a security feed (`view.cctv`, drawn by `components/CctvFeed.tsx` inside GameView) asks where patrols are in the room its camera shows. `getVisibleObjects()` and `getWalkArea()` take one too. `CctvFeed` keeps its own camera index, redraws every animation frame (the player's redraw loop only ticks for patrols in his own room), draws the camera room's painting, its visible sprite objects and patrols under a CSS grade, then the overlay, the static on a switch and the camera arrows. `patrolsEnabled = false` (the `?noPatrols` URL parameter) switches patrols off for tools and long browser tests. `time_after`/`time_before` read the same clock, and `advanceClock` runs the events whose triggers read it.

Walk-in (`character.walk_in`): `set_view` with `at` calls `planWalkIn()`, which routes from `at` toward the floor's area centroid with `findPath`, cuts the route at 140 px × `depth_scale` (at least 30 px), puts the character at its end and stores the route; AdventurePlayer takes it (`takeWalkIn()`, with `takeTraverse()`, in its `takeMoves()`: after every player action that runs effects, a click, a dialogue choice, a keypad or rhythm result, a combination, an item Look or a HUD action, and in the engine change listener; a choice that changes the room used to show him at the walk-in's end until a later change listener took it) and runs it as an ordinary, interruptible walk job with footsteps. `set_view.walk_in: false` skips it.

Delayed effects (`delay_then`, a `sequence` beat) can carry a `traverse`: the engine's change listener in AdventurePlayer takes it (`takeTraverse()`) and animates it, plays pending sounds and redraws. Follow the Water's fall over the falls is a `sequence`: the line, then (at marks in its voice) the crouch, the slip and the tumble down the rocks, then the death screen.

### Meters, Cycles, Checkpoints, Pursuers and Sensing

All in `AdventureEngine.ts` (schema: `types.ts` `Meter`, `Cycle`, `Pursuer`, `RhythmConfig`, `PlayerAction`; tests: `AdventureEngine.vents.test.ts`).

- **Meters**: `meterValues` (initialised from `initial ?? max`) and `meterEmptied`. `changeMeter()` clamps, and gives any `warnings` the value drops past (only while `active_when` holds). The `set_view` effect calls `enterView()`: every meter with `cost_per_move` and `active_when` true is charged (not for views with `back_label`), then the view's `on_enter` effects run, then every pursuer takes a step. `checkMeters()` (start of `checkGameEndConditions()`) runs a meter's `on_empty` once when it is at 0 and active, again only after a refill. `getMeters()` is what the HUD draws.
- **Cycles** are pure functions of the clock: `getCyclePhase(id)` and `getCycleProgress(id)` (offset, period = sum of phases; `''` while `when` fails). `advanceCycles()` (in `advanceClock`) gives a phase's sound/message on a change, only in the cycle's `views`. `getSpriteFrame(obj)` picks `frame_when`'s first match, else a `sync_cycle` frame; GameView passes it to `SpriteObject` as `fixedFrame`, and the clock loop redraws every frame while `hasCycleSprites()`. Without a fixed frame, `SpriteObject` animates through `sprite.sequence` when it has one (those columns, in order) instead of every column, so a sheet can keep a frame for `frame_when` (a creature that paces on frames 0-2 and faces the hero on 3).
- **Checkpoints**: `set_checkpoint` stores `{id, label, noUndo, snap}` where `snap` is a `snapshot()` taken with no checkpoint set, so they never nest; snapshots carry the current checkpoint, so Undo restores whichever was set then. `restoreCheckpoint()` restores `snap` and re-sets the checkpoint. The death screen shows **Restart from** and hides Undo when `noUndo`.
- **Pursuers**: `pursuerState[id] = {distance, humming, hum}`. `pursuerStep()` (per move): outside the zone or `when`, reset to `start_distance`; if it was humming, you left in time (reset to `reset_distance`, `lost_message`); a move with `silent_flag` set costs it nothing (the flag is cleared), else distance - 1; on a strike view with distance ≤ 1 it starts humming. `advancePursuers(dt)` (in `advanceClock`): a humming pursuer loses you if `silent_flag` is set, else strikes after `strike_seconds`.
- **Sensing patrols**: in `advanceClock`, a stop with `sense` is safe unless the player (`livePos` from `setLivePosition()`, which AdventurePlayer calls on every pose change; else the placement) is within `radius` of the drawn patrol, moving (if `only_while_moving`), not masked, and outside `walk_area.shadows` (point-in-polygon). `depthScaleAt()` multiplies in `walk_area.scale`; the walk speed also multiplies `walk_area.speed`.
- **Sense, actions, rhythm, layers**: `sense()` breadth-first searches the exit graph (`isNeighbour`'s index) up to the radius and names the nearest view of each kind with a compass word from `map_xy`. `getActions()`/`runAction()` back the HUD buttons. `getRhythmSetup()` resolves phrases, tempo (slower after `slow_after` failures) and hint; `RhythmWidget.tsx` runs the call and response and calls `finishRhythm(solved)`; its words are `config.title`/`prompt`/`lines` over neutral defaults (`rhythmLines()`), and it is drawn with CSS `zoom` at the stage's scale in full screen, shrunk to fit the window (`rhythmZoom()`; tests `RhythmWidget.test.ts`). `show_closeup` resolves `layers` into `getCloseupLayers()`, drawn by `CloseupOverlay`.

### Soft-Lock Search (`tools/softlock-search.mjs`)

Bundles this engine with esbuild and runs a breadth-first search over every reachable game state, using the real `interact` / `combineItems` / `selectDialogueChoice` / `navigateBack` methods. To keep the state space tractable it tracks only the goal's **cone of influence**: starting from the goal variable, it repeatedly adds every flag, object state, item and visibility read by an interaction group that writes a cone variable or changes the view. Interactions that only touch out-of-cone variables (lore flags, flavour text) are skipped. That projection is sound for reachability, because dropped variables can't change which goal-relevant effects fire. It then computes reverse reachability from goal states and reports every reachable non-terminal state that can no longer win, plus the action that doomed it and a path to it.

```bash
node tools/softlock-search.mjs adventures/halfmoon-ledge/adventure.json --goal win
```

Meters are part of the state (every move can cost them), cycles always read their first phase (the player can wait for an in-breath), patrols and pursuers are off (they run on real time and only kill; checkpoints recover), and `setting.actions` are actions like any other. `--from-dev-skip` starts from the state `setting.dev_skip` sets up, to search one section on its own; `--from-password <id>` starts from a `setting.passwords` state built exactly as the player gets it (`AdventureEngine.startFromPassword`).

**Scaling.** Each state is a few dozen packed bytes (varint codes per variable, bit sets for items and visibilities) in byte arenas with their own hash index; the graph lives in typed arrays. The search goes layer by layer over **one-way variables** (a flag or state only ever set to one value, an object only shown or only hidden, an item only gained or only lost): a move never lowers the number of done one-way variables, so a finished layer can't be reached again and its visited set is freed. It is exact: a variable caught going back is dropped and the search restarts, and `--no-layers` cross-checks. `--goal win` stops on any winning `game_over`; `--max` raises the state cap (default 2,000,000); `--exclude` leaves views out. Tests: `node --test tools/test/softlock-search.test.mjs`.

---

## Interaction Resolution

This is the core game loop — what happens when the player clicks an object with a verb selected.

### The `interact()` Method

```typescript
interact(objectId: string, verb: string, itemId?: string): InteractionResult
```

**Step 1: Guard checks**
- If the game is over, return early with "The game is over."
- Clear the message queue
- Look up the object by ID from `objectIndex`

**Step 2: Verb translation**
- If `verb === 'use'` and an `itemId` is provided, translate to `'use_item'`

**Step 3: Find a matching interaction**
- Search the object's `interactions` array with `findMatchingInteraction`
- Interactions are checked **in order** — first match wins

**Step 4: Hand→take fallback**
- If no match was found and verb is `'hand'`, retry with `'take'`
- This provides backwards compatibility with older adventure JSONs that used `take` instead of `hand`

**Step 5: No match — default feedback**
- If verb is `'look'` and no look interaction matched: show the object's `description` field (always succeeds)
- For any other verb: show a KQ5-style default failure message

**Step 6: Response shorthand**
- If the matched interaction has a `response` string but no `then` effects array (or an empty one), display the response directly
- This supports a compact format for simple look interactions: `{ "verb": "look", "response": "A heavy wooden door." }`

**Step 7: Apply effects**
- Run `applyEffects(matched.then)` to mutate game state and collect messages
- Add any `noise` from the interaction
- Check win/lose conditions

### `findMatchingInteraction`

```typescript
private findMatchingInteraction(interactions, verb, itemId?): Interaction | null {
  for (const interaction of interactions) {
    if (interaction.verb !== verb) continue;
    if (verb === 'use_item' && interaction.item !== itemId) continue;
    if (this.evaluateConditions(interaction.when)) {
      return interaction;
    }
  }
  return null;
}
```

**Order matters** — adventure authors must list more specific interactions before general fallbacks. The first one whose verb matches, whose item matches (for `use_item`), and whose conditions all pass is selected.

### Default Failure Messages (KQ5-style)

Every verb produces feedback, even when nothing happens:

| Verb | Default Message |
|------|----------------|
| `look` | Returns the object's `description` field (always succeeds) |
| `move` | "You can't go that way." |
| `hand` | "You can't do anything useful with {name} right now." |
| `take` | "You can't take {name}." |
| `talk` | "Talking to {name} doesn't accomplish anything." |
| `use` / `use_item` | "That doesn't seem to work." |
| *(unknown)* | "Nothing happens." |

An adventure replaces these with its own lines through `setting.fallbacks`, a view through its own `fallbacks`, and an object through its own `fallbacks` (verb lists only): `AdventureEngine.fallbackLine(verb, where, objectName, itemName, objectFallbacks)` takes the clicked object's list for that verb first (object clicks only, never `empty`/`self`), then for `use_item` the held item's own `fallback` (`fallbackEntry`'s `extra.itemFallback`), then the current view's (and `empty`/`self`), then the adventure's, and for `use_item` on `empty`/`self` last the held item's own `fallback` (its `{object}` lines left out; `AdventurePlayer` passes the item's name and `fallback` for empty and self clicks, Dec 27 2026: Follow the Water's first-room panel heard the stock "You can't use that here." in a fully voiced game), then returns null so the engine's line is used. `{object}` and `{item}` are replaced at every level by `AdventureEngine.inLine(name, name_in_line)` (the name in lower case keeping possessives and all-capitals words, or the thing's own `name_in_line`), `{Object}`/`{Item}` (and a combine's `{A}`/`{B}`) by the name as written; a line with `{item}` is skipped when no item is in hand. A pool's line is chosen by `pickFresh()`: one `pick()` roll (the seeded rng, so co-op screens agree) over the lines this pool hasn't said yet, kept per pool in `fallbackSaid` (keyed by the pool's texts); when all are said the record clears and the last line is left out of the next draw, so a pool never repeats until it is said through and never says one line twice running (not in snapshots: a restore may repeat once; Dec 27 2026, the Halfmoon first-room panel; tests in `AdventureEngine.rng.test.ts`). A pool entry is a string or `{text, voice, react?}` (`FallbackLine`; `react` `{object?, frames, fps?}` is applied as a `play_animation` with `frames` on the clicked object, or `react.object`, as `interactNow()` shows the line): `fallbackEntry()` returns `{text, voice?, react?}` and `fallbackLine()` its text; `showMessage(text, voice)` puts it on screen and queues the take like a message effect's (the player calls `playPendingSounds()` after). `interactNow()` uses `fallbackEntry()` with `obj.fallbacks` and falls back to `defaultFailLine()`; a failed combination shows its line the same way (before Dec 11 2026 it was returned but never put on screen); a Look with no interaction still returns the `description`. Tests: `AdventureEngine.features.test.ts` (`object.fallbacks`, `view.fallbacks`). `AdventurePlayer` asks for `self` lines when a click lands on the player's figure (`onCharacter()`, the current set's `hitbox` when it has one: `engine/hitbox.ts`): for empty clicks always, and before an object click only in a view that has its own `fallbacks.self` (clicks otherwise pass through him to the hotspot behind), including during a prologue. Since Dec 27 2026 (Halfmoon's first-room panel round 2: over Amos the hover said "Table" and a match tried on him went to the table) the object-click case asks `selfAnswers(adventure, view, verb, objectId, itemId)` in `client/src/heroClick.ts` first: the view has `fallbacks.self`, the verb (or `use_item` with an item) has a pool in the view's or the adventure's `self`, the verb is not Move, and for an item the object behind has no `use_item` interaction for it. `GameView`'s hover asks the same function, so the name beside the cursor is `character.name` (`HERO_HOVER`) exactly where a click would answer as him. Since round 3 (the same day: the body box, the middle of his frame, named the cat's dish beside Amos's legs "Amos" and answered items on it as him) both ask `heroOwnsClick(engine, adventureId, verb, objectId, itemId, pt)` in `client/src/heroHit.ts`, which is `heroClaims` over three tests in `heroClick.ts`: `selfAnswers` as above (also true for an item with its own `on_self` lines), `drawnInFront(obj, heroY, pt, foreground, walking)` (a sprite on the `front` layer or with its base nearer the camera than his feet, or the point inside a `view.foreground` mask over him: the thing wins), and `heroPixelAt(character, placement, depth, pt, alphaOf)`, the point read through his current set's frame as `CharacterSprite` draws it (bottom-centre, `drawnRow`'s mirroring, inside the set's `hitbox` if any) and counted as him when any column of the drawn row is opaque there (alpha 128+: the same answer on every co-op screen whatever idle frame each shows, and from engine state, never the DOM). `alphaOf` reads `client/src/spriteAlpha.ts`, which reads a sheet's alpha once through a canvas (`preloadAlpha`, started by `GameView` for his current sheet every render, cached per URL); while a sheet isn't read, or can't be (no canvas in tests, a tainted image), it answers null and the old body box decides. An item tried on him says its `on_self` lines first (`fallbackEntry`'s `extra.itemSelf`, in the object's slot, which a self click never uses), then the view's and the adventure's `self.use_item`. A clickable hero (his placement's `object_id`) goes through `heroClickTarget(engine, adventureId, heroObject, behind, itemId, pt)` in `heroHit.ts`, for `GameView`'s `heroClick` and its hover alike: off his pixels (`onHeroPixels`) the thing behind him (`thingBehindHero`) or an empty click at the point, else the thing behind unless `heroWins(adventure, heroObject, item, behind)` (he takes the held item, and the thing behind is no puzzle target for it: `isPuzzleUse`, a `use_item` whose effects do more than `message`, `random_message`, `play_sound`, `play_animation` or `visual_cue`), else him; the hover sets his object's id, so its own `hoverName` shows (Follow the Water's first-room panel round 3: 'The Cub' over Nell with the lighter while the click said "Out of fuel"). Over bare floor a hero who is no object is named when `selfPoolFor` says an empty click there would answer him, and `AdventurePlayer.onCharacter` (the empty click's test) is `onHeroPixels` too. The full-screen item tip's text is shrunk to its widest balanced line after each layout (`client/src/fitLines.ts` `fitToLines`, a Range's line rects), so its `fit-content` box fits the words shown (the phone's shorter touch words sat in a box sized for two full lines). The tour's `hold` key puts an item in hand before a hover check (`window.__holdItem`). Tests: `heroClick.test.ts`, `AdventureEngine.features.test.ts`; in the browser Halfmoon's tour stops `hover-dish-beside-amos` and `warm-kipper-beside-amos` (tour.cjs `hover: [x, y]`, a 960x720 point), Follow the Water's `crash-hover-nell-lighter` and `crash-hover-nell-floor`. Also in that round: a subtitle sliding aside (`slideAside`) measured its side edge from the items tray even when the tray was off the left edge, which left no room to slide on a phone; `sideEdge` now counts the tray only while it is on screen.

**Room changes** (`client/src/roomFade.ts`, + test). The render that first shows a new view starts its fade (state adjusted during render, never an effect a frame later): a black layer (`data-room-fade`, z 20 inside `GameView`, over the room, its sprites, particles and the hero) held at full black (`"hold"`) until the new room's picture is decoded, then faded out over `roomFadeSeconds(view)` (`"up"`). The background is a new `<img>` per picture (keyed by its URL, `data-room-background`; `view.foreground`'s copies too): an img whose `src` changes keeps painting its old picture until the new one has loaded and decoded, so on a first visit the fade played over the room he had left, with him already standing at his new spot in it, and the new painting cut in after (Follow the Water, Dec 27 2026; every adventure: the Marguerite's descent, Halfmoon's stairs). `pictureReady(img)` waits for `img.decode()`, an error, or `PICTURE_WAIT_MS` (2.5 s) at most; `neighbourBackgrounds()` lists the pictures of the rooms one `set_view` away (doors, scripted walks, delays), which `preloadViewSprites` fetches and decodes ahead. A `visual_cue` `fade_to_black` (`FadeToBlack` in `AdventurePlayer.tsx`) sets its opacity every animation frame from `fadeOpacityAt()` (`fadeCue.ts`) instead of a CSS animation: a CSS opacity animation runs on the compositor, which went on lifting the black over the last room drawn while the main thread was still busy drawing the room a `set_view` in the black had changed. Checked in a browser by `tools/playthrough/room-fade.cjs` (every compositor frame filmed; fails on the room he left showing after the dark, or the black coming back).

**Sprites fading out.** `GameView` remembers which sprite objects it drew last render. When one with `sprite.fade_out` disappears while the view is unchanged, it keeps drawing it for `fade_out` seconds with the same React key (so its frame keeps animating), a `ae-sprite-out` CSS animation and no pointer events, then drops it; a view change clears the list.

**Full-screen HUD placement.** The subtitle band is raised above a `show_closeup` picture (z 510 over 500) while one is open. The verb label sits 16 px inside the picture's right edge and below Skip intro, and is hidden while an item is selected (the top-centre "Using X" says it). The closed Items tab sits high on the right edge (14% down, under ☰), and the open strip hangs from the same spot, wrapping into more columns before the bottom.

### Win/Lose Checking

After every interaction and delayed effect batch, the engine scans `win_conditions` then `lose_conditions`:

```typescript
private checkGameEndConditions(): void {
  if (this._gameOver) return;
  for (const wc of this.adventure.win_conditions ?? []) {
    if (wc.conditions && this.evaluateConditions(wc.conditions)) {
      this._gameOver = { won: true, conditionId: wc.id, text: wc.description };
      return;
    }
  }
  // same for lose_conditions with won: false
}
```

Win conditions are checked first — if both a win and lose condition are true simultaneously, the player wins.

---

## The React Layer

`AdventurePlayer` orchestrates a set of small components. There is no verb bar or message panel: verbs are chosen with the cursor and lines are drawn by `AdventurePlayer` itself.

### Component Tree

```
App
├── AdventureLoader (the splash with GalleryLife, then two doors and Exit: Play an adventure → the grid of AdventureCards, Build your own → Build page with BuildMatrix; loads packages via packageLoader)
│   └── DocsViewer (?docs=…, the guides rendered in the app)
└── AdventurePlayer (game orchestrator; full-screen layout for players, framed layout under ?dev / ?framed)
    ├── IntroCinematic (setting.intro_scenes and play_cutscene, drawn inside the picture: `embedded`; a scene's `feed` mounts CutsceneFeedEl, a live FeedPicture of a room under the canvas, which the frame clears instead of filling black)
    ├── IntroSequence (paged setting.intro_text, when there is no cinematic and no prologue)
    ├── Stage (16:9, scaled to the window; CSS `zoom` instead of a transform for setting.pixel_art)
    │   └── GameView (960x540 picture; enter_camera / camera_drift / camera_zoom transforms around it)
    │       ├── Background image (view.background_fit, default cover) or labelled boxes when a view has no art
    │       ├── AmbientCanvas (view.ambient_lighting; lighting_variants; a variant's sprite_filter through engine.getSpriteFilter())
    │       ├── ParticleCanvas (view.particles: a "back" canvas over the painting, a "front" one over the sprites)
    │       ├── SpriteObject (sprite objects: sync_cycle, frame_when, fade_in/out, Mouth / TalkOverlayPatch) and hotspot divs
    │       ├── CharacterSprite (placement + set_character override + walked position; TetherLine; talk frames from talkSignal)
│       ├── ObjectRunner (a move_object run: the sprite drawn along its path) and ObjectLineEl (object.line, the rope traverse.along follows)
    │       ├── CctvFeed (view.cctv) and ScreenFeedEl (object.screen_feed)
    │       ├── Exit hint pill (setting.exit_hints; `engine.exitHint()`: a shut way names its room once visited, or at once with `object.exit_known`; the pill, hover name and verb chip keep at least ~12.5 screen px on a short stage through GameView's `uiScale`), back button (view.back_label)
    │       └── EyeOpenTransition (setting.wake: black, eyes opening, the standup set)
    ├── HUD pop-overs: clock and meters (top left), status_line chip, actions and ☰ menu (top right), VerbNudge, TutorialCoach,
    │   Items tab and InventoryPanel strip (right edge), hint "?" and room name (bottom right)
    ├── Subtitles (soft or band; PortraitFrame beside a line with a portrait)
    ├── CloseupOverlay (show_closeup + layers), DialogueOverlay (show_dialogue, PortraitFrame), KeypadWidget, RhythmWidget
    ├── Journal (☰ → Journal, J)
    ├── PasswordScreen (☰ → Enter a code) and PasswordReveal (a code just reached), setting.passwords
    ├── EndScreen (game_over: win card with image and Confetti, or the death curtain with Undo / Restart from checkpoint)
    └── DevPanel (?dev, side by side; framed layout only)
```

### Walking (click-to-walk)

Views with a `walk_area` let the character walk (spec: `docs/ADVENTURE_SCHEMA.md` → Walkable Areas; the original design notes, now historical: `docs/WALKABLE_AREAS.md`). Three layers, each testable on its own:

- **`engine/sizes.ts`** (pure): `pickSize(base, multiplier, pixelArt)` picks a sheet's drawn size (`sizes`, ADVENTURE_SCHEMA → Size and perspective) nearest the size the floor asks for, by log ratio; pixel art draws it as drawn, a painted game scales by the rest. `CharacterSprite`, `GameView`'s object sprites and `IntroCinematic` (an intro sprite's `size`/`move.size` with `sizes`, the size eased by ratio in `introTimeline.spriteAt`) call it; `followSize()` is `character.size_change`: `CharacterSprite` keeps the size it drew last in a ref, and an asked-for size that jumps more than 8% between renders while he stands within 40 units (same `viewKey`, the room id from `GameView`) eases there by ratio over `seconds`, a rAF re-render per frame while it eases (snaps under `prefers-reduced-motion`); talk sheets, overlays and wearables draw only on the set's own size. `inRegion` is the even-odd test `AdventureEngine.syncZones()` uses for `walk_area.zones`: run wherever he comes to rest (`setCharacterPosition`, arrivals, traverses, `set_character` with x/y, and before a walking Hand or use, at the stand spot), each zone flag set to its first zone under his feet or `"false"`; it returns whether a flag changed, and `setCharacterPosition` then runs the events (a walk onto a zone is a move: an event on the flag fires as he arrives; the player draws what it started through `onEngineChange` after a walk with no click waiting). `zoneSpots()` gives one floor point per zone combination (the soft-lock search's `STAND` moves). `actsInPlace` no longer needs hiding: an `in_place` interaction is always answered where he stands.
- **`engine/walkable.ts`** (pure geometry): `isOnFloor`, `nearestFloorPoint`, `segmentOnFloor`, `findPath` (exact shortest path in a polygon with holes: a visibility graph over the outline corners, searched with Dijkstra; vertex-to-vertex visibility is cached per area), `pointAlong`, `depthScaleAt`, `facingFromDelta`, `resolveFacing` (maps a wanted facing onto the rows a sprite set has: `left` mirrors `right`, a missing `up` falls back to sideways), `outlineProblems`, and the look range's `lookDistance` (floor distance divided by the average `depth_scale` at its ends) and `lookStop` (the first point along a path within range, sampled every 2 units then bisected). Points on an outline count as floor. Tests: `walkable.test.ts` (hand-built cases with exact answers, 10,000 random routes checked to stay on the floor, 750 compared with a brute-force grid search).
- **Engine** (`AdventureEngine`): `getWalkArea()`, `setCharacterPosition()` / `getCharacterPosition()` (per view; reset on `set_view` unless it has `at`, reset by `navigateToView`, and restored by `navigateBack` from a position stack kept beside the view history, so leaving a close-up puts him back where he stood), `getApproach(objectId)` (stand point from the first `walk_to_variants` entry whose `when` holds, else `walk_to`, or the floor point nearest the object's bottom-centre, plus a facing toward it), `isExit(objectId)` (any Move interaction that can `set_view` or `game_over`), `getObjectFocus()`, `getLookRange(objectId)` (object, then view, then `setting.look_range`; null for exits, `walk_to: false` and non-walking views) and `getLookApproach(objectId, from?)` (null when the look can run from `from`, else the floor point where his path to `getApproach()` first comes within range, facing the object; `getTalkApproach()` does the same with `talk_range` for a Talk, and `actsInPlace(objectId, verb, item)` says a click while hiding runs where he lies (`interaction.in_place`); null while hiding). `getCharacterPlacement()` merges view placement, `set_character` override and the walked position. Tests: `AdventureEngine.walk.test.ts`, `AdventureEngine.lookrange.test.ts`.
- **`engine/walkStep.ts`** (pure, tested): `advanceWalk(progress, elapsed, speedAt, length)` moves a walk by the time that really passed, in sub-steps of at most `WALK_SUBSTEP` (0.05 s) so depth-scaled speed is read along the way; a frame longer than `WALK_MAX_FRAME` (0.25 s: a hidden tab, a stall) counts as that much. Since the path is an exact polyline on the floor and he is placed with `pointAlong`, a long frame can't carry him through a blocked edge. Before, each frame was capped at 0.05 s, so under 20 fps he walked in slow motion (12 fps: about 60% speed). `walkFrame(walkTime, frameRate, columns, lastFrame)` picks the walk frame from the walk's own time and says when a plant frame was reached or skipped over, so each step sounds once on a slow machine too.
- **UI** (`AdventurePlayer` + `GameView`): `GameView` reports every click's position in 960x720 space (`onClickPoint`, in the capture phase) and passes empty clicks with their point. `AdventurePlayer` routes clicks: Look/Talk turn in place and run (a Look with a look range, planned from where he is drawn, mid-walk too, first walks to `getLookApproach()` as an ordinary walk with the look pending, so any click replaces it); Move on a non-exit walks to the click, unless the thing has its own Move interaction that holds now (`clickAction.ts` `moveOnThing`, `engine.interactionNow`): then it walks to `getApproach()` (else the click) and runs it on arrival; Hand, items and Move on exits walk to `getApproach()` and run on arrival. The walk controller animates along `findPath()` with `requestAnimationFrame` (speed × depth scale, facing per leg, the sprite set's `walk` set), commits the end position to the engine, then runs the pending interaction; a view change cancels it. In walking views `GameView` draws sprite objects and the character in one layer (`z-index` 4) whose children are sorted by base y; the character only takes clicks when his placement's `object_id` names a real object.

Checks: `node tools/preview-hotspots.mjs <adventure.json> <view> --check --mask <floor mask> --walks` proves a floor with the whole figure along every walk, and `tools/playthrough/footsteps.cjs` checks every footstep against the walk frame on screen.

### AdventurePlayer — The Orchestrator

**File:** `client/src/components/AdventurePlayer.tsx`

Owns all game state coordination:

- `useRef<AdventureEngine>` — engine instance, stable across renders
- `activeVerb` — which verb is selected (`'look'` default)
- `selectedItem` — which inventory item is selected for use
- `muted` — audio mute state
- `audioRefs` — array of `HTMLAudioElement` references for ambient audio
- URL parameters: `?dev` (dev panel + debug + skip intro), `?debug`, `?skipIntro`, `?view=<id>` (start in a view, skipping the intro)

**Key event handlers:**

| Handler | What It Does |
|---------|-------------|
| `handleObjectClick` | If item selected → `use_item`. Otherwise → active verb. Plays pending sounds, then `bump()`. |
| `handleCycleVerb(dir)` | Right-click on the viewport, the wheel, the verb chip and the nudge badge step the verb (look → move → hand → talk; `dir` -1 for wheel up). With an item in hand it only puts the item away. Keys 1-4 pick a verb outright (`verbInput.ts`: `verbForKey`, `wheelVerbStep`, `isTypingTarget`); keys and wheel are ignored while a dialogue, widget, cinematic, journal, ☰ menu, code or save screen is open, or a text field has focus. The verb is local presentation: nothing new is sent in co-op (the cursor message carries it as before). |
| `handleNavigateBack` | `engine.navigateBack()`, then `bump()` |
| `handleObjectDoubleClick` | `setting.quick_exit`: a double-click on a way out (`GameView` `onDoubleClick`, by delegation) skips the approach. `quickExitAllowed()` in `quickExit.ts` decides (an exit, no item in hand, not hiding, no patrol near, not locked, not co-op; with Move up only while the first click's walk is still pending, so Move never runs twice); then `startWalk(approach, {move})` and the walk's own `arriveRef` at once, so his spot, the zone under it and the interaction land exactly as a walk's end does. `roomFadeSeconds(view)`: `enter_fade` or 0.9 s. |
| `handleEmptyClick` | A click on open floor walks him there under every verb (`emptyClickWalks()` in `clickAction.ts`: Move always, snapped onto the floor; Look, Hand and Talk only on the floor itself, not with an item in hand, while a line is said or on the hero; `setting.floor_click: "verb"` is the older rule; in co-op it is the same host-ordered `walk` command Move sends). Otherwise: dismisses messages and shows a verb-specific "nothing there" line. If an item is selected, says it can't be used there and deselects it. |
| `handleItemSelect` | If different item selected → `combineItems()`. Same item → deselect. No item → select it and show its `description`. |
| `handleItemExamine` | `engine.examineItem(itemId, 'look')` |
| `handleHint` | Shows `engine.getHint()` as a message. The "?" button glows (`data-hint-pulse`) after 60 s with no new line or item |
| `handleDismiss` | `engine.dismissMessages()` |
| `handleWidgetKey` / `handleWidgetSubmit` / `handleWidgetClose` | Forward keypad input to `pressWidgetKey()` / `submitWidget()` / `closeWidget()` |
| `handleRestart` | Constructs a new `AdventureEngine` from the same adventure |

**Intro stand-up convention:** if `character.sprite_sets` contains a set named exactly `standup`, the player is shown in that set (from frame 0) while the eye-open fade plays, and once it has run (`columns / frame_rate` seconds) the override switches to the set named `idle`. Without a `standup` set the character simply appears in its per-view placement.

### GameView — Background and Hotspots

**File:** `client/src/components/GameView.tsx`

Renders the 960x540 viewport:

1. **Background image** — loaded via `resolveAsset(adventureId, background_file)` with `object-fit: cover` (or `view.background_fit`). An `onError` handler hides broken images, falling back to the adventure's `room_style.background_color`.
2. **Ambient lighting** — `AmbientCanvas` draws the view's `ambient_lighting` lights on a canvas over the background.
3. **Object hotspots** — positioned `<div>` elements at scaled coordinates, fully transparent outside debug mode. Objects with a `sprite` are drawn by `SpriteObject` (bottom-center anchored) and are their own click target.
4. **Navigation vs. regular hotspots** — objects with IDs starting with `nav_` get a higher z-index (2 vs. 1). In debug mode they are outlined red (regular objects gold), with a blue (`#4a90d9`) or gold (`#c0a030`) border on hover.
5. **Animations** — objects with `visual.animation` get a glint or glow indicator (see [Hotspot Animation System](#hotspot-animation-system)).
6. **Cursor** — each verb has its own 16x16 pixel-art cursor (`client/src/cursors.ts`: an eye, a walking man, a pointing hand, a speech bubble, a sigil for using an item), drawn from the worn **cursor set**: `client/src/cursorSets.ts` is the catalog (each set's grids, palette and the product that unlocks it; `classic` gold is the default, `moonsilver` the Supporter Pack's), `cursorChoice.ts` keeps the player's choice in localStorage and wears it only while the desktop bridge's `storeOwned()` says its product is owned (asked at launch and on focus, never stored), and `useCursors()` (a `useSyncExternalStore` on that store) hands GameView, AdventurePlayer, VerbNudge and `itemCursor.ts` the worn set's CSS cursors and icons. Every set keeps the same hotspots (`CURSOR_HOT`). While an item is selected the cursor is that item's icon (`client/src/itemCursor.ts`). Under `setting.simple_verbs` the starting verb is "auto" (`smartVerb()`), with no cursor label.
7. **Back button** — top-left, shown when the view has a `back_label`.
8. **Room name** — the view's `name` as plain italic text beside the "?" button (`showRoomName`), outside the camera transforms.
9. **Empty click detection** — clicks that don't hit a hotspot or the back button go to `onEmptyClick`; right-clicks go to `onCycleVerb`.
10. **Ways out on touch** (`client/src/touchExits.ts`, only under `(hover: none) and (pointer: coarse)`) — every *plain way out* (`plainWayOut`: `engine.exitOpen()` (an exit whose first Move with a holding `when` leads out now), no `game_over` in any of its Moves, not a sprite, not `hover`/`reveal: false`, and `nav_`, within 80 units of the left, right or bottom edge, or with no `use_item` answers) gets an invisible pad (`data-touch-exit`, z-index 1, drawn before the hotspots so things at its depth win) from `touchExitBoxes`: snapped to a stage edge within 80 units, 60 units more along that edge, a 16-unit margin, at least 96x96, never smaller than its own box, then cut back on whichever side keeps the most area so it overlaps no other clickable thing's box (plain hotspots, sprite click boxes with `hit_min`, the other exits' own boxes and the pads grown before it, so the first listed wins a shared corner; a thing that already overlaps the exit's own box is left to the drawing order). A gold chevron (`data-touch-exit-marker`, `touchExitMarker`; an SVG stroke on a dark disc, at least 30 CSS px across however small the picture is drawn: `max(26, 30 / uiScale)` stage units, since Follow the Water's first-room panel found a faint 19 px ring on an 844x390 phone) sits at the pad's edge and points the object's own `exit_arrow` when set, else toward the stage edge the pad lies on (`data-touch-exit-dir`; a pad on no edge points up above two thirds of the stage and down below), as the desktop exit hint does: Halfmoon's spiral stair on the right edge showed "›" over its rail on a phone though it goes up (Dec 27 2026); it is hidden while the verb chip is (input locked, a camera push) or a staged moment plays. `GameView` notes each pointer's kind on pointer-down (`notePointer`); `AdventurePlayer.tapVerb()` turns a finger's Look (unless the Look it would run now, `engine.interactionNow()`, does more than `message`/`random_message`/`play_sound`) or Talk (unless it answers Talk itself) on a plain way out into Move (`touchExitVerb`), single player and co-op alike: the click command carries `move`, as a mouse player's Move does, so co-op stays deterministic. A double-tap reaches `onObjectDoubleClick` through the pad. A mouse or pen changes nothing. Tests: `touchExits.test.ts`. Why: on a Galaxy Tab, Follow the Water's path out of the fig answered ten taps under Look with "Back toward the Cub." and never left.

### InventoryPanel

**File:** `client/src/components/InventoryPanel.tsx`

In full-screen play the items are a strip on the right edge (`vertical`, `data-item-strip`): each icon with its name underneath, the full name flying out on hover. It starts open (pinned); **Items ›** folds it to a small tab (`data-items-tab`) that shows the count and the selected item's icon, opens on hover, click or the I key, and pulses on pickups (`setting.item_tab_pulse`). In the framed layout it is a tray below the picture. Each item shows its `icon_file` image or an `ItemIcon` SVG glyph chosen by its `icon` keyword.

A name under a strip icon wraps only at spaces: a word too long for the button gets a smaller font instead (`stripNamePx` in `client/src/itemTray.ts`, Georgia widths estimated on the safe side, down to 60% of the size; tested), never "Styrofoa / m Cup" (Blackmarsh's polish round 12). The closed tab's spot and edge (`tabSide`) and a pinned strip's fold are measured against the room's clickable things as drawn, so while the camera eases (a `camera_zoom` push in or out, an `enter_camera` move) or a staged moment plays (`engine.isLockedMoment()`) the tray keeps the place it had when the move began and is placed again once the camera is at rest and the moment is over (`trayPlaceHeld`, tested; in a `camera_drift` room it is placed once per room state): re-picked every frame, the tab hopped from one edge to the other and back during the Tinker's witch standoff push-in. Every name in the tray is set at one size, the one the name needing the most room takes (`trayNamePx`: Tilly's phone tray, panel Dec 27 2026, had "Yo-Yo" at full size beside a shrunken "Horseshoe Magnet").

- **Click** — selects the item for use (then click a world object); the cursor becomes the item
- **Click another item while one is selected** — combines them
- **Double-click / right-click** — examines the item (calls `onItemExamine`)

### Messages

In full-screen play `AdventurePlayer` draws lines as subtitles over the bottom of the picture: `setting.subtitle_style` `"soft"` (outlined words, no box, the default), `"band"`, or `"box"` (a Sierra talk box: `styles.fsBoxPanel`, a 70% dark panel with a 3 px double border sized to the text with `fit-content`, the speaker from `engine.getSpeaker()` in gold at its top left unless the portrait frame already names them; under `pixel_art` square corners and a border of 3 × round(stageScale) px); at most `setting.subtitle_max_lines` at once (default 1); and clicks pass through them. **How long a caption stays** (`captionTime.ts`, pure and tested): a voiced line stays while its clip sounds and leaves `VOICE_TAIL_MS` (0.5 s) after it ends, but never before its words can be read (`voicedFloorMs`: 2.8 words a second plus 0.6 s from when the clip started, at least 1.8 s or 30 ms a character, at most the reading time; the engine holds the line's turn as long, `lineFloorSeconds`, so a sequence beat waiting for the voice or a timed line doesn't wipe it), so a long take is never cut off by a timer and a short one doesn't hold its box; an unvoiced line (or one whose clip never starts: autoplay blocked, a missing file) keeps its reading time, `max(4.5 s, 70 ms × characters)`. The player polls every 100 ms: the clip that belongs to the line on screen is marked on its audio element (`dataset.lineKey`) and counts as sounding while it plays and `engine.isTalking()` holds, so a co-op guest's caption ends when the host's voice-end word ends the line in its engine. A skip (click, Esc, Space, Enter) clears it at once as before. Styled lines (`radio`, `comms`, `telepathic`) get their own look, and a line with a `portrait` gets a `PortraitFrame`. Every line also goes to the journal. In the framed layout the lines sit under the item tray, with the phase's ambient text when idle.

### Overlays

- **`CloseupOverlay`** — the framed image from `show_closeup` (with `layers`); a click anywhere dismisses it, the picture included, as its "click anywhere to close" says (it holds no hotspots: a close-up with things to click is a view with `back_label`; Blackmarsh's first-room panel round 3 found the picture swallowed the click). In a pixel-art game it is sized by `closeupPixelWidth()` (`pixelArt.ts`, tested): a whole number of device pixels per game pixel, drawn `pixelated`.
- **`DialogueOverlay`** — the prompt and visible choices from `show_dialogue` (number keys, arrows and Enter work); selecting one calls `selectDialogueChoice()`. In full-screen play the menu waits while any line's caption is on screen, whoever says it (`menuWaits()` in `client/src/dialogueHold.ts`, tests `dialogueHold.test.ts`), so a menu never sits over a caption, two portraits never share the screen, and the choices never come up before the line that leads to them (Follow the Water round 17: Don Tito's name line under his own question menu; Blackmarsh round 29: Tank's question over Dunleavy's tip, which the old own-speaker rule let through).
- **`KeypadWidget`** / **`RhythmWidget`** — puzzle widget overlays opened by `open_widget` (see [Puzzle Widgets](#puzzle-widgets-keypad-overlay)).
- **`Journal`** — every line shown this game, pinned key lines first.
- **`EndScreen`** — the game-over screen (`shouldCelebrate()` decides the confetti). The win card is zoomed to fit a short screen (`cardFitZoom(offsetHeight, innerHeight × 0.96)`, CSS `zoom`, floor 0.55, measured on mount, on resize and when its picture loads; `offsetHeight` is the layout height at zoom 1 and untouched by the pop-in transform), so at 1280x720 or 1366x657 its picture, words and buttons stay inside its border (the Marguerite's round 19); past the floor the overlay scrolls. End cards never hyphenate on their own (`hyphens: manual` on the overlay) and keep a hyphenated word whole (`Words`, `client/src/wholeWords.ts` `wholeWordPieces()`: a word with a hyphen between letters is a `nowrap` span; plain text nodes; tested): Tilly's win card broke "puzzle-/solver" at 1280 wide (panel Dec 27 2026). The status chip and the clock chip hide while an end card is up (`endCardUp`; Tilly's "Secrets: 2 of 2" sat over her win card). Tests: `EndScreen.test.ts`, `wholeWords.test.ts`. `IntroCinematic`'s caption band holds 74% dark to 58% of its height and its narration carries a dark outline (round 19: gold words over the reef's bright sand). The band fades in before its words (round 20: 0.3 s, the words from 0.3 s after; a scene's first line, mounted already visible, does the same with CSS animations `intro-band-in`/`intro-text-in`), and the words go before the band. Between two lines of one scene the band stays up and only the words fade (`bandHeld`, `bandHoldsTo()`: the next line's `pause` at most `BAND_HOLD_GAP`, 2.5 s, and not a card; Halfmoon's polish round 6: the band faded out and in on every line, so the sea under it dimmed and lifted four times in 25 s); it fades after a scene's last line or before a longer pause. Its narration is `clamp(13px, 1.9vw, 22px)` on a desktop and at least `min(7vh, 27px)` on a screen under 560 px tall (`max(…, min(7vh, 27px, calc((560px - 100vh) * 100)))`: the last term is negative on any taller screen; sizes are in the stage's own pixels, which the stage scales (0.72 at 844x390): Follow the Water's first-room round 3 found it 11.6px on screen on that phone, now about 19.5px). Tests: `IntroCinematic.test.ts`; `tools/playthrough/intro.cjs --viewport 844x390`.

### NoiseIndicator

**File:** `client/src/components/NoiseIndicator.tsx`

A color-coded progress bar showing noise level 0-100:

| Level | Color | Meaning |
|-------|-------|---------|
| 0-30 | Green `#44aa44` | Safe |
| 31-60 | Yellow `#ccaa22` | Caution |
| 61-80 | Orange `#cc6622` | Danger |
| 81-100 | Red `#cc2222` | Killer alerted |

### AdventureLoader

**File:** `client/src/components/AdventureLoader.tsx`

The main menu:

1. Fetches `adventures/manifest.json` (a list of adventure folder IDs), then each adventure's metadata.
2. **The splash**: the title in a King's Quest-style box over the gallery painting (`menu/splash.webp`, with `GalleryLife` over it), revealed in order (block dissolve, border, title, then "Click anywhere to begin"; no line under the title since Dec 27 2026); a click finishes the reveal, the next goes on. The title theme plays from `menu/music/`, UI sounds from `uiSound.ts`.
3. **Two doors**: **Play an adventure** (`data-door="community"`: the showcase's cover and `AdventureChip`s for the first adventures) and **Build your own** (`data-door="build"`), and Exit. Enter opens the adventures.
4. **Play an adventure page** (`openSection('community')` in the code): one top row, the heading "‹ Choose an adventure" (a guest: "<host>'s lobby") as the way back (a button inside the `h1`, `data-menu-back`, aria-label "Back to menu", or "Leave the lobby" with friends in; Escape does the same alone) and the seats (`LobbySeats`) at its right, wrapping under it on a phone; then a grid of `AdventureCard`s (`data-adventure-grid`), in `adventures/manifest.json`'s order (no Showcase badge since Dec 17 2026; more than three cards turn as a carousel, `AdventureCarousel.tsx`), then the Steam Workshop tile (in the desktop app it opens the browse panel, `WorkshopBrowser.tsx`: sort tabs, tag chips, pages of 50, each item as the same `AdventureCard` with Subscribe → Downloading n% → ▶ Play, previews as `data:` URLs fetched by the app; `docs/STEAM.md` → The browse panel; with no real Workshop answering (the dev server, the desktop app without Steam) the Workshop preview, `client/src/workshopPreview.ts`, stands in with its catalog (`client/public/workshop-preview/catalog.json`): The Tinker and the Stolen Tick, playable, then nine in-house adventures marked "Coming soon" (the ribbon, a button that can't be pressed), in the same bridge shape, the Pages site included; the tile shows the first items' covers as thumbnails, `useWorkshopThumbs` in `WorkshopCard.tsx` (items without a picture skipped: the coming-soon ones have none until their openings, and a card without a cover shows `NoCover`, a muted hue from its id); `docs/STEAM.md` → The Workshop preview). Playing alone, the tile is split: the Workshop in its top two thirds and **Load an adventure file** in its lower third (a package `.zip` or an `adventure.json`, through `openAdventureFile()`; a file can also be dropped anywhere on the page). The Supporter Pack's banner (`SupporterBanner`) would sit in the top row; it is off while `SUPPORTER_BANNER_ON` is false (Dec 29 2026). Play on a card with `metadata.status` shows `ConstructionNotice` first. Enter (not on a button) plays the first card.
5. **Build page**: three tabs (Two ways to build, What you can make (`BuildMatrix`), Guides and tools), each scaled to fit with `FitBox`; the agent brief (`AGENT_PROMPT`) shows its first lines with **Copy prompt** and **Show full prompt**. Its numbers (`BUILD_NUMBERS`) are counted from `TOOLBOX` in `BuildMatrix.tsx`.
6. On the first visit only, `?play=<id>` starts that adventure directly, and the developer parameters `?dev`, `?skipIntro` and `?view` start the first adventure (the test harness relies on this). Leaving a game always returns to the menu.

**The look: Lantern Glass (Dec 22 2026).** The splash is two layers of the same painting, cut by `tools/make-menu-layers.py`: `menu/splash_plate.webp` (the gallery with the telescope and books painted out; the original's pixels everywhere else, so `GalleryLife`'s anchors still hold on it) and `menu/splash_front.webp` (the telescope and books alone, with a soft alpha edge), both framed by the same cover crop inside `[data-splash-stage]`. `useSplashParallax` writes `--px`/`--py` (-1..1) on the splash from the mouse, eased, with a slow idle figure of eight after 4 s without a move; the back layer moves half a percent of the width, the front about 1.6% (one rAF loop, paused while the tab is hidden; off on touch or coarse pointers, a phone's width and reduced motion). `GalleryLife`'s `bloom` adds a wide breathing halo to every lantern and candle and warm motes rising through the lower room (a still halo under reduced motion). The title is a gold gradient with a slow light sweep (`kq-title-sweep`) between two gold hairlines with diamonds (`[data-splash-hair]`) and corner marks (`[data-splash-corner]`); "Click anywhere to begin" breathes with a glow, its opacity untouched so the reveal's order is still read from it. The doors are glass panels: an inset gold hairline (`::after`), a tilt toward the cursor (`tiltHandlers()` in `menuStyle.ts` writes `--rx`/`--ry`/`--mx` on the element, no React state; never on touch, coarse pointers or reduced motion) on a spring transition, a glare that follows the pointer and the old sheen. Behind them and the Play page, `menu/splash_blur.webp` and `menu/community_blur.webp` (blurred once by the same script) drift slowly instead of a live `filter: blur()`. The Play page's cards stand on a lit shelf (`.ae-lobby-cards::after`), lift and tilt with the same handlers on hover or focus (the carousel's view reaches 2 em above and 2.6 em below the row so the lift and the chosen card's gold ring are never clipped), seats glow in each player's colour, and the dock is one glass bar. On a touch screen the first tap on a card's cover plays its `cover_video` as a preview; the next tap plays the game. **The cheap path**: `lowFx()` (`?lowfx`, `localStorage ae.lowfx`, no `backdrop-filter`, two cores or fewer, or a software WebGL renderer; `?fullfx` forces the full look) sets `data-lowfx` on the menu, which swaps every live backdrop blur for a near-opaque fill and stops the backdrop's drift. A hidden tab sets `data-ae-hidden` on `<html>`, which pauses the menu's CSS animations; its canvases stop their own loops.

**The dither wipe** (`components/DitherWipe.tsx`): an ordered dither (Bayer 8x8) on a 480x270 canvas drawn pixelated over everything, sweeping left to right in 0.3 s to cover and 0.3 s to clear. `App.tsx` runs it (`withWipe`) only when a game is started alone from the menu and when a game played alone goes back to the menu: the screen is swapped under full cover. A lobby game (co-op) never starts through it (the lobby's `onStart` is untouched, so `CoopWaiting`'s start gate and every timing stay as they were); leaving a co-op game only plays the clearing half. `?play=<id>` on a first visit starts at once (the test harness relies on it), and reduced motion makes it a cut. Tests: `DitherWipe.test.ts`; `tools/playthrough/menu.cjs` checks a game opened and closed through it, and the cut under reduced motion.

**Undo last move.** `AdventureEngine.snapshot()` returns every piece of state a player action can change as plain data, and `restore(snap)` puts it back (delayed `delay_then` effects scheduled before the undo are dropped through an epoch counter). `AdventurePlayer` takes a snapshot before each interaction, combination, dialogue choice and keypad entry. A lose screen offers **Undo last move** (unless `setting.allow_undo` is false), **Restart** and **Main menu**; a win screen offers **Play again** and **Main menu**. After an Undo, a hero the death left facing away (a reach up into a light, say) is turned to face us unless he is hiding (`handleUndo`), and the first-pickup item tip counts as shown once a death has come with items in hand, so it never surfaces late over the restored room (Blackmarsh's first-room panel, round 2). Tests: `AdventureEngine.undo.test.ts`.

### Data Flow Summary

```
User clicks object
  → AdventurePlayer.handleObjectClick()
    → engine.interact(objectId, verb, itemId?)
      → findMatchingInteraction()
        → evaluateConditions() for each candidate
      → applyEffects(matched.then)
        → mutates flags, objectStates, inventory, noiseLevel, messages, etc.
      → checkGameEndConditions()
    ← InteractionResult { success, messages, noiseGenerated }
  → bump()  // force re-render
  → Components read fresh state from engine getters
```

---

## Coordinate System

Adventure authors place objects in a **960x720 coordinate space** (origin at top-left). The engine renders into a **960x540 pixel viewport**. Object positions are the **top-left corner** of the hotspot box, not the center.

### Scaling Constants

```typescript
// GameView.tsx
const VIEW_WIDTH = 960;
const VIEW_HEIGHT = 540;
const COORD_SPACE_W = 960;
const COORD_SPACE_H = 720;
const SCALE_X = VIEW_WIDTH / COORD_SPACE_W;   // = 1.0 (no horizontal scaling)
const SCALE_Y = VIEW_HEIGHT / COORD_SPACE_H;  // = 0.75 (vertical compression)
```

### Position Mapping

An object at JSON position `(480, 360)` renders at viewport pixel `(480, 270)`. Position is the **top-left corner** of the hotspot div:

```typescript
function objectHotspotStyle(x, y, w, h, ...): CSSProperties {
  return {
    left: `${x * SCALE_X}px`,   // x × 1.0 — no horizontal change
    top: `${y * SCALE_Y}px`,    // y × 0.75 — vertical compression
    width: `${w * SCALE_X}px`,  // w × 1.0
    height: `${h * SCALE_Y}px`, // h × 0.75
  };
}
```

### Background Image Rendering Pipeline

Background images are rendered as an `<img>` element inside the 960x540 viewport div:

```typescript
// GameView.tsx — background rendering
<img
  src={resolveAsset(adventureId, bgFile)}
  style={{
    position: 'absolute',
    top: 0, left: 0,
    width: '100%',          // fills viewport width (960px)
    height: '100%',         // fills viewport height (540px)
    objectFit: view.background_fit ?? 'cover',  // scale to fill, may crop edges
    pointerEvents: 'none',
    zIndex: 0,
  }}
/>
```

`object-fit: cover` means the image scales to completely fill the 960x540 viewport, potentially cropping edges if the aspect ratio doesn't match 16:9. For near-16:9 images (e.g., 1376x768 ≈ 1.79:1), cropping is negligible.

### Image-to-Coordinate Conversion

To convert a pixel position in the source background image to JSON coordinates:

```
json_x = img_pixel_x × (960 / image_width)
json_y = img_pixel_y × (720 / image_height)
json_w = img_pixel_w × (960 / image_width)
json_h = img_pixel_h × (720 / image_height)
```

**1376×768 images (what Gemini draws for 16:9)**:
- X factor: `960 / 1376 ≈ 0.698`
- Y factor: `720 / 768  ≈ 0.9375`

**1920×1080 images**:
- X factor: `960 / 1920 = 0.5`
- Y factor: `720 / 1080 ≈ 0.667`

### Why 960x720

- **Horizontal resolution matches the viewport** — no X scaling needed, positions are pixel-accurate horizontally
- **4:3 authoring ratio** is more natural for placing objects than 16:9
- **The 0.75 Y scale** compresses gracefully without distorting hit targets
- **Background images** use `object-fit: cover` so any resolution works (1376x768 and 1920x1080 most common)
- **Matches real adventure data** — coordinate ranges across the original 13 design adventures span x: 50-950, y: 30-720

### Hotspot Rendering and Debug Mode

Hotspots are absolutely-positioned `<div>` elements layered over the background:

**With a background image (normal gameplay)**:
- **Normal**: fully transparent — invisible overlay on the painted art. Only animation indicators (glimmer/pulse) are visible.
- **Hovered (debug off)**: no visual change (cursor icon is the only feedback)
- **Hovered (debug on)**: border and label tooltip appear

**Debug mode** (toggled via the Debug button in the title bar, or `?debug` / `?dev` in the URL):
- **Nav objects** (`id.startsWith('nav_')`) — red outline, red tint background, z-index 2
- **Regular objects** — gold outline, gold tint background, z-index 1
- **On hover** — label showing `visual.label` text below the hotspot

Debug mode is the primary tool for verifying hotspot alignment against background art. The rendering in `GameView.tsx` (`objectHotspotStyle` function) applies debug borders unconditionally when `debugMode` is true.

### Position Validation Checklist (for engine contributors and AI agents)

When reviewing or generating object positions:

1. **Position is top-left corner** — the hotspot box starts at `(x, y)`, it is not centered there
2. **Bounds check**: `position.x + size.width ≤ 960` and `position.y + size.height ≤ 720`
3. **Image resolution awareness** — check actual file dimensions before converting; don't assume 1920x1080
4. **Y-axis compression** — visual position in the viewport is `y × 0.75`, which catches people off guard
5. **Overlap detection** — objects in the same view shouldn't have hotspots that significantly overlap (z-index only distinguishes nav from non-nav)
6. **Nav sizing** — doorways and passages typically need generous hotspots (80-200px wide) since players need to find and click them easily
7. **Minimum clickable size** — hotspots smaller than ~25×20 in the coordinate space become frustrating to click in the compressed viewport

---

## Audio System

**One place to stop it all** (`client/src/audioBus.ts`): installed at startup, it wraps `HTMLMediaElement.prototype.play`, so every sound the game starts (room ambience, music, voices, one-shots, the cinematic's tracks) is tracked without components registering anything; Web Audio filter contexts register with `trackAudioContext()`. `stopAllAudio()` pauses them all and closes the contexts; `{oneShotsOnly: true}` leaves looping tracks playing. `AdventurePlayer` cuts everything and closes a gate (any later `play()` is refused) when it unmounts (Main menu; a tick later, so the menu's own sounds, marked `data-menu-audio`, pass the gate untracked and its title theme, already started, is never cut), disposes the old engine (`AdventureEngine.dispose()`: delayed effects stop firing) and cuts everything on Restart, then starts the ambience and music afresh, and cuts one-shots (the death sting) on Undo and Restart from checkpoint. Tests: `scripts/playthrough/regression.cjs` (§5 and §8; `window.__audioSources()` lists what is still playing).

A view's `enter_camera` is a CSS transform on a wrapper around `GameView` (`data-enter-camera`): `translate(tx, ty) scale(z)` with `transform-origin: 0 0`, clamped so the picture always covers the frame, then a transition to `none` over `seconds`; a pointer-down finishes it in 0.45 s. Clicks still map correctly, since `GameView` converts them through its bounding rectangle. With a prologue and no `intro_scenes`, `AdventurePlayer` enters the prologue's view on mount (`handleIntroComplete`) and holds the room audio (`roomAudioHeld`) until it has, so the start view's ambience never blips. The exit cut is deferred a tick (`pendingExit`) so React's development double-mount does not cut the game's sound.

Room ambience and music fade (`fadeAudio()`, a smoothstep volume ramp on a 40 ms timer): the old tracks fade out and are released, the new ones start at volume 0 and fade in, over 1.2 s normally and 4 s when `roomAudioHeld` has just cleared (after a cinematic, the wake-up). Music fades in over at least 2 s and out over 1.5 s.

**Lip movement.** Only spoken lines move his mouth (`isSpoken()` in `talkSignal.ts`: `spoken`, else a quotation mark in the text; AdventurePlayer maps each voice clip to its line once). `AdventurePlayer.playSound()` taps each spoken clip with a Web Audio `AnalyserNode` (`tapLevel()`; for `comms` lines inside `routeVoice()`, before the helmet filter), and `IntroCinematic` does the same for spoken cutscene lines; `startMouth()` every animation frame it turns the clip's RMS level into a mouth openness (fast attack, slower release, quantised to quarters) and writes it to `client/src/talkSignal.ts`, a tiny external store (null when he is silent). `CharacterSprite` reads it with `useSyncExternalStore`, so only the sprite re-renders: while it is set, the current set's `talk` set replaces it and the column is `round(openness × (columns − 1))`. Sprites with a `mouth` spec draw an oval instead (`Mouth.tsx` as a child of the sprite's box, so it follows flips; `IntroCinematic` draws it on the canvas inside the sprite's transform). Without Web Audio the mouth flaps on a timer. **Other people** have their own store beside the hero's: `npcTalkSignal` holds who is speaking (every name they go by, lower case, from `speakerAliases()`: a `setting.speakers` id, its `name` and its portraits' names) and the openness. `isSpokenVoice()` also maps each clip through `npcMouthNames()` (someone else's `speaker`, else portrait `name`, said aloud unless `lip_sync: false`/`spoken: false`; never radio or telepathic; never a line that moves the hero; a clip shared by lines of different people moves nobody), and `playSound()` hands those names to `startMouth(audio, read, who)`, which writes the openness to `npcTalkSignal` instead of `talkSignal`. `SpriteObject` and `Mouth` read through `useSpriteMouth(sprite.speaker)`: with a `speaker` only that person's openness (`npcTalkSignal.openFor`), without one the hero's, as before; the openness drives the sprite's `talk_overlay`, `talk` row or `mouth` the same way. Tests: `talkSignal.test.ts`.

**Switching sets without a flicker.** `CharacterSprite` keeps its animation frame tagged with the set and timing it was counted for. When the set changes (walk to idle), the new set starts at frame 0 in that same render, and the first frame is held for a whole interval. Before this, the idle showed the old count for one render (one of its glance frames), then jumped. Every character sheet is decoded up front (`preloadSheets`), so a switch never waits on a decode.

**Engine-drawn art (glow, lines, foreground).** `SpriteObject` takes a `glow` while `engine.isGlowing(obj)`: a keyframed CSS filter (brightness plus three stacked `drop-shadow`s of the glow colour, from `low` to full over `period`; `glowCss()`), combined with any fade animation. Under `setting.pixel_art` (the `PixelGrid` context holds one game pixel in stage px) the filter keeps only the brightening, and the halo is a layer drawn just under the sprite (`data-glow-rings`): a padded copy of the sprite's frame through an inline SVG filter (`PixelGlowFilter`) that dilates its alpha by each ring's reach (`feMorphology`, a whole number of game pixels; two dilations a ring with the corners cut by one game pixel), hardens and weights each (`feComponentTransfer` discrete), merges outer first and floods the glow colour; `pixelGlowRings()` shares `radius` out as up to three rings and works out each ring's alpha so the bands read about 0.55, 0.32 and 0.15. The layer's opacity pulses with the sprite's period in `steps(4)`. Every number and colour from the JSON is checked (`num()`, `channel()`) before it reaches CSS or the SVG. `GameView` draws each visible object's `line` (`ObjectLineEl`) one z step behind its sprite in layered views, and each `engine.getForeground()` mask as a copy of the background `<img>` clipped to the polygon (`clip-path: polygon(...)` in percent of 960x720), at `depthZ(baseline) + 1` when it has a baseline (sorted with the sprites) or `FOREGROUND_Z` (1550, over the character, under front objects) without one. Each mask also gets a copy of the room's `AmbientCanvas` right after it, clipped to the same polygon at the same z (`box`/`clipPath`/`zIndex` props): the room's light is drawn at z 1, under every sprite, so without it a foreground copy showed the unlit painting (a box of daylight in the Marguerite's launch at dusk). The copy is only as big as the mask: `engine/foregroundLight.ts` (pure, tested) gives the mask's whole-pixel box on the 960x540 canvas (`maskBox`), the clip-path in percent of that box (`boxClipPath`) and the room's lights that can land on it at their largest pulse (`lightingForBox`: radius × 1.08; a light that follows the hero always may); the canvas is placed over the box and draws in the room canvas's own pixels (`setTransform` by the box's corner), so its pixels are the room canvas's there, and with no light in reach there is no canvas at all. Every lighting canvas (the room's too) fills only each light's own square within it, skips a light whose circle misses it this frame, and takes its flicker from the clock (`flickerAt(t)`, once a frame count per canvas, so two canvases drifted apart). Before this (Dec 27 2026) each mask drew three full-screen gradient fills a frame: Follow the Water's trail fell from about 40 to 18 fps in headless Chromium; now about 57.

**A click box and shadow per movement mode.** `engine/hitbox.ts` (pure) answers where the hero's body is: `setHitbox(set, facing, flipH, fw)` reads a sprite set's `hitbox` (one box, or one per drawn row's direction, picked by `drawnRow()`, the same row and mirroring choice `CharacterSprite` makes) and mirrors it with the frame; `heroBodyBox(ch, placement, depth, feet?)` places it in 960x720 world units (bottom-centre of the frame on his feet, height at 0.75, scaled by set scale × placement scale × depth), or without a `hitbox` returns the old figure (the middle 64% of the frame width, feet + 4 up to 95% of its height); `heroFigureBox()` is the whole frame without one (the portrait's keep-off box). `AdventurePlayer.onCharacter()` (the `fallbacks.self` click, on empty and object clicks) and `heroBox()` (portraits) call them, and `tools/lint/stand-spot.mjs` reads the same box for the view's set, so they agree. `CharacterSprite` draws the box as a child of the frame (`data-character-box`, unmirrored with `mirror: false`, so the frame's own `scaleX(-1)` and bob carry it; scaled by the drawn sheet's size over the set's frame width, so `sizes` hold): with a placement `object_id` only that child takes pointer events and the frame passes clicks through; with Debug on (`showBox` from `GameView`) it is outlined. `heroShadow(ch, placement, set, setName?)` is the shadow: the view's `placement.set_shadows[setName]` if it names the set, else the set's own `shadow` (or `false`: none) over the placement's and the character's, its `offset_x` mirrored with the frame (`CharacterSprite` passes the base set's name, so an indoor view drops an afloat set's seabed shadow). Tests: `hitbox.test.ts`.

**Sprite scaling.** `CharacterSprite` draws the sheet (and wearable overlays) with `image-rendering: pixelated` only when its scale (set scale × placement scale × depth) is 1 or more. When the sheet is shrunk it uses `auto`, because nearest-neighbour downsampling drops source pixels unevenly, which gives ragged edges that shimmer between walk frames.

Ambient lights are drawn by `AmbientCanvas.tsx` (radial gradients on a canvas over the painting, under the sprites); a light with `follow: "hero"` is placed each frame from the hero's feet (`engine/lightCentre.ts`, `GameView` passes a ref to his placement; tested in `lightCentre.test.ts`), and `ambient_lighting.blend: "screen"` sets the canvas's CSS `mix-blend-mode`, so a lamp pool lightens the painting under it. A patrol's `warn_cue` is queued by the engine with its warning (`takeScreenCue()`, drained with the pending sounds): `AdventurePlayer` jiggles the picture's wrapper (`data-screen-cue`) and lays a pulsing coloured vignette over it for `seconds`. Tethers are drawn by `TetherLine.tsx`, an SVG quadratic from the fixed point to a fraction of the figure's frame (with `tether.via`, a quadratic to the first via point, then a Catmull-Rom curve (cubic Béziers, `engine/tetherPath.ts`, tested in `tetherPath.test.ts`) through the rest and, with `tether.rest`, down to the floor under the feet (or to `tether.rest_floor` when the feet are above it; `rest_behind`/`rest_side` laid no further than the last fixed point, `restClamp()`, so the line never doubles back; on a front or back frame never nearer than half the figure's drawn frame and 4 units, `restX()`'s `minSidePx`, so a line drawn behind him never comes down hidden under him and shows only at a boot (the Marguerite's launch, panel Dec 27 2026: it read as plugged into her heel), and a corner that close beside him (within 0.75 of the frame's width, `besideRise` in `TetherLine.tsx`) rises straight up to his shoulder (0.28 of the frame down) and tucks in behind it, with no `riseShift`) and up to the clip, with no corners; `getCharacterPlacement()` drops a via point whose `when` fails and resolves `rest_floor {y, when}` to a number or drops it, tested in `tether.test.ts`) (its width, and its outline, scale by `0.4 + 0.6 × depth` with the figure's `depth_scale`, so it thins as he drifts away), used by `CharacterSprite` (placement `tether`; with `tether.anchor`, the clip point is the shown set's named point for this row and column, `tetherAttach()` in `engine/wearables.ts`, which shares `anchorPoint()` with the wearables, else `attach`; `tether.only_with_anchor` draws it only on frames with that point, `tetherShown()`, and `tether.front_anchor` is used instead while a side-on frame faces the line's source, `tetherFacesSource()`, tested in `wearables.tether.test.ts`; a set with `tether_front` draws the line one layer in front of him, clipped at `anchor`; a set with `tether_trail` lays it through points relative to the clip, mirrored to his back, `trailPoints()` (given the next fixed point's x it keeps only the points short of it, `TRAIL_MARGIN`/`TRAIL_SHORT`, and adds a point `TRAIL_DROP` under the last kept one when it cut any, so the line turns down instead of running past and back), with the floor corner turned through a rounded step, `roundTurn()` (an L also gets `liftPoint()`, so the curve leaves the corner along the rise instead of sagging under it), and, when the trail leads away from a fixed point on his front side, a swing-out point `bendPoint()` where `bendNeeded()` finds the turn sharper than about 105°; a resting line whose fixed point (`from` or a `via`) lies within 120 units of the clip at rest, and whose rest would only dip 60 or more below both to climb back, is drawn as one short sag from that point, `directIndex()`; the corner never runs on past the point the line rises to, `restPastTarget()`; every curve handle is capped at half its stretch and the last stretch's handles never rise above its higher end, so no J or hook forms; all in `engine/tetherPath.ts` and tested in `tetherPath.test.ts`) and `SpriteObject` (`sprite.tether`, `attach` only; `GameView` passes it through `engine.resolveTether()`, the same conditional `via`/`rest_floor` resolution as the hero's, tested in `tether.test.ts`); a bobbing figure's end follows the bob with an SVG `<animate>` of the same period. `tether.slack` bows every run of 160 units or more across (not the first stretch) down through its middle by that fraction of its width, `slackPoints()`, so a hose laid a long way over the floor isn't ruled straight; a rise of 160 or more from the rest's floor corner, steeper than wide, has its corner moved toward the source by `riseShift()` (twice the slack times the rise) and a lean point added, so it reads as a slack L, not a rod (the Marguerite's polish round 9). Since the Marguerite's polish round 12, a prone swimmer's trail (`tether_trail`) never rises plumb: a rise of 50 units or more that is at least twice as tall as wide, after a level run, gets a midpoint bowed toward the run it came from by `BOW` (0.18) of its height (`bowPlan()`/`bowPoints()`), and a corner sharper than about 60° (not a hairpin) is replaced by two points a short radius either side of it, up to 16 units and 0.4 of each leg (`filletPlan()`/`filletPoints()`), so the helmet's square bracket and the floor's right angle are drawn round; both are planned once at rest and replayed on the bob's two ends, so the smooth path keeps its point count. `tether.from_dark` (with `from_dark_color`) paints the cells within that radius of the fixed end in the dark colour of the opening the line comes out of, with no outline there, so a hose leaving a doorway or a toolbox has no visible cut end (`pixelTether()`'s `dark` layer; pixel-art games only). A pose object drawn side-on (`sprite.side_on`, a kneel copied into his place) lays its tether's rest behind it, `objectBehind()`: mirrored by `flip`, the line used to come up in front of a kneel facing left and run into her faceplate.

Ambient audio is entirely schema-driven. The system supports two levels of audio configuration:

**Adventure-level default** — applies to all views unless overridden:

```json
{
  "setting": {
    "ambient_audio": "audio/ambient_ship.mp3"
  }
}
```

Or multiple layered tracks:

```json
{
  "setting": {
    "ambient_audio": ["audio/ambient_ship.mp3", "audio/ambient_lab.mp3"]
  }
}
```

**Per-view overrides** — each view can specify its own `ambient_audio` that replaces the adventure default when the player enters that room:

```json
{
  "id": "morgue",
  "ambient_audio": [],
  "background_key": "morgue"
}
```

An empty array `[]` means dead silence. When navigating between views with different audio, the engine crossfades — stopping the old tracks and starting the new ones. Views without an `ambient_audio` field inherit the adventure-level default.

**Sound effects** — optional `setting.sounds` object with paths for `room_transition`, `item_pickup`, `intro_voice`, `noise` (any noise jump of 3+) and `combine` (a successful combination; defaults to `item_pickup`). The engine plays these on the corresponding events:

```json
{
  "setting": {
    "sounds": {
      "room_transition": "audio/door_open_close.wav",
      "item_pickup": "audio/item_pickup.wav"
    }
  }
}
```

### Implementation (AdventurePlayer.tsx)

Audio elements are created and managed in `useEffect` hooks. The ambient audio effect reacts to view changes, comparing the current view's track list against the previous one:

- **Per-view switching**: when the player navigates to a view with different `ambient_audio`, the old tracks are paused and new ones start
- **Looping**: all ambient tracks loop continuously
- **Volume**: 0.35 (35%) — ambient, not dominant
- **Mute toggle**: a Mute/Unmute button appears when any `ambient_audio` is defined
- **Cleanup**: on unmount, all audio elements are paused and their `src` is cleared
- **Autoplay**: `.play().catch(() => {})` silently handles browsers that block autoplay
- **Pickup chime**: `item_pickup` plays (and the item strip opens) when the item count rises, except on the render where `engine.isGameBegun()` first turns true: what the first phase's `on_enter` hands over as an opening ends is starting kit, not a pickup (test: `AdventureEngine.startkit.test.ts`)
- **Asset resolution**: all audio paths route through `resolveAsset()` for CDN portability

### Asset Serving

Audio files are served by the Vite middleware plugin from `adventures/{id}/audio/`. See [Vite Configuration](#vite-configuration-and-asset-serving).

---

## Hotspot Animation System

Objects can have a `visual.animation` property that draws a small animated indicator inside their hotspot div. This is fully schema-driven — any adventure author can add it to any object. (It applies to plain hotspots; objects drawn with a `sprite` don't show it.)

### Supported Animations

| Value | Effect | Duration | Use Case |
|-------|--------|----------|----------|
| `"glimmer"` | A four-point white star glint that flashes twice per cycle (`glint-flash` keyframes), placed 30% down / 40% across the hotspot | 8s | Items that glint (glass, metal, crystals) |
| `"pulse"` | A small green-white glow dot at the hotspot's center whose opacity oscillates 0.3 → 0.7 (`screen-glow` keyframes) | 4s | Electronic displays, holographic screens |

### Schema Usage

```json
{
  "visual": {
    "color": "#2a4a3a",
    "label": "Broken Pod",
    "animation": "glimmer"
  }
}
```

### Implementation (GameView.tsx)

CSS keyframes live in one module-level `ANIMATION_KEYFRAMES` string (`glint-flash`, `screen-glow`, plus `room-fade-in` and the dev-panel walkthrough highlight keyframes) and are injected once into `<head>`:

```typescript
let stylesInjected = false;
function injectAnimationStyles() {
  if (stylesInjected) return;
  stylesInjected = true;
  const el = document.createElement('style');
  el.textContent = ANIMATION_KEYFRAMES;
  document.head.appendChild(el);
}
```

Animations **pause on hover** — the indicator is only rendered when `!isHovered`. The `set_animation` effect changes or clears `visual.animation` at runtime, which is how solved objects stop drawing attention.

### Adding New Hotspot Animations

1. Add the `@keyframes` rule to `ANIMATION_KEYFRAMES` in `GameView.tsx`
2. Add the animation name to the conditional in the hotspot rendering loop
3. Update `docs/ADVENTURE_SCHEMA.md` and `ADVENTURE_BUILDER.md` with the new animation name
4. Adventure authors can now use it via `visual.animation`

## Ambient Lighting System

Views can have an `ambient_lighting` object that `AmbientCanvas.tsx` draws as soft, pulsing radial glows on a `<canvas>` between the background and the hotspots, giving static backgrounds life. (This replaced the earlier CSS `room_animation` overlays; `room_animation` is still in `types.ts` but is no longer rendered.)

### Schema Usage

```json
{
  "id": "act1_security_hub",
  "ambient_lighting": {
    "lights": [
      { "x": 0.35, "y": 0.3, "radius": 0.2, "color": [60, 180, 200], "pulse_speed": 0.7, "pulse_amount": 0.35, "alpha": 0.28, "phase": 0 }
    ]
  }
}
```

`x`/`y` are 0-1 fractions of the viewport, `radius` is a fraction of the viewport's larger side, `color` is `[r, g, b]`, `alpha` is the base opacity, `pulse_speed` (cycles per second) and `pulse_amount` (0-1) shape the breathing, and `phase` offsets lights from one another. `flicker: true` adds a slight shared flicker. Every light needs numeric `pulse_speed` and `pulse_amount`; a missing one produces NaN and breaks the canvas (the validator checks this).

### Implementation

`AmbientCanvas` runs a `requestAnimationFrame` loop whose first frame is drawn at once when the lighting changes (since the Marguerite's round 18: a phase's `lighting_variants` showed only on the next animation frame, so a held clock, the tour's paused shots, kept the last light up and the launch at dusk was shot at noon). For each light it sums two sine waves (`pulse_speed` and 1.7 × `pulse_speed`), scales `alpha` by `pulse_amount`, applies the flicker multiplier, and fills a radial gradient. The canvas has `pointerEvents: 'none'`. Views without `ambient_lighting` render no canvas.

### Particles (view.particles)

`engine/particles.ts` is the simulation, pure and seeded so it tests without a browser: `resolveEmitter()` fills each kind's defaults (`PARTICLE_DEFAULTS`), turns `region` into a polygon clamped to 960x720 and seeds the emitter from the view id and its index (FNV-1a + mulberry32) unless it sets `seed`. `ParticleSystem.step(dt, active)` advances every emitter (dt clamped to 0.25 s, so a stalled tab doesn't burst); an emitter whose `active[i]` is false (its `when` fails, from `engine.particlesActive(view)`) holds nothing and restarts from `first` when it turns on. A shooting star picks a start point and direction whose whole path, head and tail, stays inside the polygon (it marches along the ray until it leaves), runs `dist / speed` seconds, its tail growing to `length` and its alpha `sin(πp)^0.7`. Twinkles cycle `(0.5 − 0.5 cos)^2` and move while dark; drift motes fade in and out over their life and within 20 units of the region's edge; a drift emitter with `shape: "puff"` marks its particles `puff`, and the renderer draws each as a disc (pixel art: whole game pixels, full alpha inside 0.6 of the radius, half outside; painted: a radial gradient) instead of a dot; a drift's `grow` scales a mote from `size` to `size × grow` over its life, and a growing mote is spawned at its source (stepped back against its direction to the region's edge, then advanced by its age), so a column is narrow at its foot; a drift with `first` starts empty, each initial mote given a negative age (born over one lifetime from `first`), skipped by `particles()` and not moved until it is born; the pixel puff drawer `drawPuffCells()` rounds the centre and radius to whole game pixels, so a growing puff never smears; a drift with `solid` skips every fade (life, region edge): each mote is pushed at the emitter's `opacity` while it is 6 units inside the region and between 8% and 92% of its life, else not at all, marked `solid`, and drawn to its rim (pixel art: every cell of the disc at full alpha; painted: one hard disc), so stacked emitters give flames in stepped colours; sparks fall under `gravity`; a flash is two triangle pulses. A flash with `shape: "fill"` carries its region (`DrawParticle.fill`, the emitter's polygon) instead of a disc: `fillRuns(poly, edge, unit)` lists the canvas cells inside the polygon as runs along each row, each with a factor of 1 deeper than `edge` units from an inner edge, else stepped in eighths towards it (edges on the frame's border don't count), cached per polygon and grid; `drawPixel` fills those runs at the flash's alpha in 64ths (a wash: quarter steps would round a faint lightning to nothing, and sixteenths its stepped edge to one hard step), and `drawPainted` fills the polygon under a canvas `blur` of half `edge`, its frame-border edges pushed out first. Presentation only; a flash without it draws as before. `anchor: "bright"` emitters wait for `setAnchors(i, points)`: `brightPoints()` keeps a painting's local luminance peaks above `threshold`, and only those inside the region are used (at most 600). Reduced motion: no shooting stars, sparks or flashes; half the twinkles and motes, still (`animates` false, so the renderer draws one frame).

`components/ParticleCanvas.tsx` draws it inside `GameView`, right after `AmbientCanvas`, so the camera transforms carry it: a `back` canvas at z 1 (over the painting, under sprites and the layered depth div at z 4) and a `front` canvas at z 8 (over the sprites and `view.foreground`), each only if some emitter uses that layer. Painted games draw at 1920x1080 (gradients for streaks, halos and flashes, a cross glint on bright twinkles); `setting.pixel_art` games draw on a canvas of the game's own size (one canvas pixel per game pixel, scaled up pixelated by `PIXEL_ART_CSS`) in whole cells with alpha in quarter steps. It reads the painting once (drawn `cover` into 960x540 on an offscreen canvas) for anchored emitters, runs one `requestAnimationFrame` loop for both layers, and stops it on `visibilitychange` while the tab is hidden. Tests: `engine/particles.test.ts`.

---

## Vite Configuration and Asset Serving

**File:** `client/vite.config.ts`

### The `serveAdventures` Plugin

A custom Vite middleware plugin serves adventure assets (JSON, images, audio) from the `adventures/` directory at the repository root:

```typescript
function serveAdventures(): Plugin {
  const adventuresDir = path.resolve(__dirname, '../adventures');
  return {
    name: 'serve-adventures',
    configureServer(server) {
      server.middlewares.use('/adventures', (req, res, next) => {
        const filePath = path.join(adventuresDir, decodeURIComponent(req.url || ''));
        if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
          res.setHeader('Access-Control-Allow-Origin', '*');
          const ext = path.extname(filePath).toLowerCase();
          const types: Record<string, string> = {
            '.json': 'application/json',
            '.webp': 'image/webp',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.ogg': 'audio/ogg',
          };
          if (types[ext]) res.setHeader('Content-Type', types[ext]);
          fs.createReadStream(filePath).pipe(res);
        } else {
          next();
        }
      });
    },
  };
}
```

### Why a Plugin (Not Just a Symlink)

The adventure files live outside the `client/` directory (at `adventures/` in the repo root). The repo also has a symlink (`client/public/adventures → ../../adventures`), which works on macOS/Linux but breaks on Windows. The Vite plugin serves the files directly with proper MIME types, so the dev server works either way.

### Base path (the GitHub Pages build)

The dev server and the desktop app serve the build at `/`. The GitHub Pages build (`npm run build:pages`, `vite build --mode pages`, run by `.github/workflows/pages.yml`) is served at `/` on the custom domain adventureengine.charliecollins.me (the repository variable `PAGES_CNAME` picks another; `none` serves it under `/adventure-engine/`, which the environment variable `PAGES_BASE` overrides; vite's own default in pages mode is `/adventure-engine/`). Two things change in that mode, both in `vite.config.ts`: `base`, and `build.copyPublicDir: false`, because `client/public/adventures` is a link to the whole adventures folder; `tools/stage-pages.mjs` copies the rest of `client/public` and each shipped adventure as its package has it. In the code, every URL for a file under `client/public` goes through `publicUrl()` (`client/src/publicUrl.ts`: `import.meta.env.BASE_URL` + the root-relative path; a relative, `blob:` or full URL is returned as is): `resolveAsset()`'s default `/adventures/<id>/…`, the manifest and adventure fetches in `AdventureLoader`, `useLobby` and `hostMidGame`, the menu's paintings, music and UI sounds, the Build gallery's index and every path in it, the guide reader's files and images, and the links to `/editor.html`. `editor.html` itself loads `adventures/…` relative to its own address. `PUBLIC_SITE` (`import.meta.env.MODE === 'pages'`) turns the ☰ testing list off (`TEST_STARTS_ON` in `testStarts.ts`).

### URL Mapping

| URL Path | Filesystem Path |
|----------|----------------|
| `/adventures/halfmoon-ledge/adventure.json` | `adventures/halfmoon-ledge/adventure.json` |
| `/adventures/halfmoon-ledge/backgrounds/room.webp` | `adventures/halfmoon-ledge/backgrounds/room.webp` |
| `/adventures/halfmoon-ledge/audio/music/keeper_song.mp3` | `adventures/halfmoon-ledge/audio/music/keeper_song.mp3` |

### Production Builds

The plugin only serves the dev server. A production build has no adventure route of its own (only what `public/` carries, which includes the `adventures` symlink); adventures are meant to travel as packages (`tools/pack-adventure.mjs` → **Load an adventure file**), whose files `registerPackage()` serves as blob: URLs.

### The editor's save endpoint

A second dev-server plugin (`editorSave` in the same file) answers `POST /__editor/walk-area`: the visual editor's Floor tab saves a view's `walk_area` straight into `adventures/<id>/adventure.json` (indent 2, `[x, y]` pairs on one line), refreshes the arrival spots into that view and returns the validator's findings. It refuses a generated adventure (`metadata.generated_by`, or a `scripts/build_adventure.py`): the floor belongs in the generator.
It also answers `POST /__editor/new-adventure` with `{id, title}`: it runs `node tools/new-adventure.mjs <id> --title <title>` (a winnable one-room adventure; no manifest entry, it plays at `?play=<id>`) and replies `{ok, id, play: "/?play=<id>", editor: "/editor.html?adventure=<id>"}`; it refuses an id that isn't lowercase letters, digits and hyphens, or a folder that already exists (409). The editor opens the adventure named by `?adventure=`. Both routes exist only on the dev server; a production build has neither.

---

## Adventure Loading Pipeline

### 1. AdventureLoader Reads the Manifest

On mount, `AdventureLoader` fetches `adventures/manifest.json`, then each listed adventure's `adventure.json` to read its metadata for the cards. Failures are caught and shown as error cards.

### 2. User Selects an Adventure

**Play** on a card fetches the full JSON and calls `onLoad(adventure)`. **Load an adventure file** (or a drop) opens a package with `openAdventureFile()`, which registers its files with `assetResolver` before `onLoad`.

### 3. App Switches to AdventurePlayer

`App.tsx` holds a `selectedAdventure` state. When non-null, it renders `AdventurePlayer` instead of `AdventureLoader`.

### 4. AdventurePlayer Constructs the Engine

The `AdventureEngine` constructor receives the full adventure JSON object and initializes all state. The engine instance is stored in a `useRef` so it survives re-renders.

### 5. Gameplay Begins

After the intro, `setting.wake` stages the opening: `EyeOpenTransition` holds black for `hold_seconds`, then fades (with an optional blink keyframe) over `fade_seconds`; `sounds.intro_voice` starts after `voice_delay`, the `standup` set plays as it ends (or by `wake.stand_by`), and the tutorial starts once the player is standing. While the black hold lasts (`wakeBlack`: the wake is armed, not skipped, and `hold_seconds` since the eyes started opening have not passed), the player hides the HUD (status line, ☰, actions), the items tray, tips and the verb nudge (whose 2.5 s timer starts only after the hold), and a transparent `data-wake-hold` layer swallows clicks; subtitles already wait for `wakeTextReady`. Lip movement: `isSpokenVoice(file)` maps every voiced `{text, voice}` line in the adventure through `heroMouthMoves()` (`talkSignal.ts`, unit-tested in `talkSignal.test.ts`): a line's `lip_sync` boolean wins; radio and telepathic lines never move the mouth; a `speaker` (else a `portrait`) other than `character.name` is someone else's; otherwise `character.lip_sync: "always"` or `isSpoken()`. A clip shared by several lines moves it only if every line is his; a clip no line names follows `lip_sync: "always"` only when it is `sounds.intro_voice` (`unnamedClipMoves()`): a death card's or end card's `voice` and a patrol's `warn_voice` never move it (Blackmarsh's guard warning once moved Gus's mouth). If `setting.intro_scenes` is set, `IntroCinematic` plays it first: one 1920x1080 canvas draws the cover-fitted background under an eased camera transform, the sprites (frame, position, scale, rotation and opacity come from the pure `engine/introTimeline.ts`, unit-tested), the lights and the effects every animation frame, with the line text as DOM on top. With `setting.pixel_art` (the `pixelArt` prop) it draws pictures and sprites with `imageSmoothingEnabled` off, the canvas with `image-rendering: pixelated`, and particles snapped to the game's grid (`W / pixel_art.width` canvas pixels per game pixel); the canvas is sized by CSS, never `transform: scale()`. A particles effect's `fade_in`/`grow` ramp-in is `particleRamp()` (tests `IntroCinematic.test.ts`). A particles effect with `kind` is an emitter (`IntroEmitter`, the rooms' `ParticleEmitter` plus `delay`/`cue`): `emitterParticles()` keeps one `ParticleSystem` per effect (a `WeakMap`, seeded from `hashSeed('intro')` and the effect's index, rebuilt when the clock goes back), steps it in 1/15 s slices up to the effect's local time, and draws it with ParticleCanvas's own `drawPixel`/`drawPainted`, back-layer emitters behind the scene's sprites and front-layer ones after them, so an opening's smoke matches the room's. Scenes hand over by `fade` (through black, `FADE_S` 0.7), `flash`, `cut` or `dissolve`: a dissolve copies the canvas's last frame into an offscreen canvas (`ghost`), starts the next scene at once and draws the copy over it each frame at `dissolveAlpha(t, seconds)` (`introTimeline.ts`, eased 1 → 0 over the outgoing scene's `transition_seconds`, default `DISSOLVE_S` 1.6), so nothing goes to black. Lines are sequenced by their voice clip's length (or text length); radio voices go through a Web Audio band-pass, a waveshaper and a crackle noise source. Each line has a token, so a line's safety timer can never end (and restart) the line after it. A small mixer runs in the render loop: music and loops duck under a speaking voice, music crossfades on a track change, a scene's sounds fade out when it ends (a loop shared with the next scene carries on), and cue-placed sounds fire when their cue is reached. Sprites and effects resolve their `cue` against the times each line appeared and the lines finished. `AdventurePlayer` plays no room ambience while the intro is showing. As the intro finishes, `onMusicHandoff` passes its playing music element (at the volume it was heard at) to `AdventurePlayer`'s `handOffMusic`; the music effect claims it: the same file as the room's music carries on and eases to `music_volume`, any other is faded out over `HANDOFF_MS` (4 s) while the room's track fades in over the same 4 s (if the room's track had already started under the intro, it keeps going). Unclaimed after 1.5 s, it fades out. On a room change the player stops the voice being said, except one started within 250 ms of the change: a line said by the very action that changed the room (a door's first-time line) keeps playing in the new room (`dataset.startedAt` on the voice element).

**Cutscenes and the prologue.** `play_cutscene` sets `_pendingCutscene` in the engine (or, with `autoCutscenes`, applies its `then` at once: tests and the soft-lock search). `AdventurePlayer` sees `getCutscene()`, renders `IntroCinematic` with that `setting.cutscenes` entry (no title card), stops room ambience, music and the clock (`cinematicUp`), and on completion calls `finishCutscene()`, which cancels pending `delay_then`s (the epoch) and applies `then`. With `setting.prologue`, the player keeps `prologueActive`/`wakeArmed`/`prologuePlayed`: the intro's natural end runs a `set_view` to the prologue view with a 0.9 s fade, and so does the intro's own skip (`skipIntro` → `handleIntroComplete(true)`, always with the fade; `introSkipLands` in `introTimeline.ts`); the prologue's title-bar **Skip intro** (`skipPrologue`) jumps to `initial_view`; the wake-up's click-swallowing black hold (`data-wake-hold`) is not drawn while the opening cinematic is up, so the cinematic keeps its clicks and skip button; a cutscene with `wake: true` (or a skip) calls `startWake()`, which calls `engine.beginGame()` (the first phase's `on_enter`, deferred by the constructor when a prologue exists) and re-arms the `setting.wake` staging. The clock does not run during the prologue. Tutorial tips carry `when` (checked with `engine.checkConditions`) and `prologue: "only"|"if_skipped"`; `nextTip()` skips tips that don't apply, a tip left in another room is passed over when a later one fits, and the coach numbers tips along the player's own route.

**Full-screen play.** `AdventurePlayer` builds its layout from shared parts (`titleLeft`, `titleRight`, `viewport`, `inventoryPanel`, `messageBlock`, `overlays`). Players get `fullscreen`: a fixed black container, a 16:9 stage of `min(100vw, 100vh·16/9)`, the 960x540 `viewport` scaled into it with a CSS transform (`stageScale`, recomputed on resize; clicks still map correctly because `GameView` converts them as a fraction of its bounding box), and translucent pop-overs over the stage (top cluster, ☰ menu panel, Items tab and tray, a subtitle band for messages). The ☰ menu scrolls inside itself; on a short window (under 560 px tall: a phone held sideways) it is compact (`fsMenuShort`, `fsMenuButtonShort`), and while anything lies below its fold a sticky **More ▾** at its foot shows it (`data-hud-menu-more`, a tap scrolls on 70% of a page; measured on open, scroll and resize: `checkHudMenuMore`), gone once scrolled to the end (Tilly at 844x390, panel Dec 27 2026: it ran off at "Save game" with no sign of more). `?dev`/`?framed` render the framed layout around the same parts. Cinematics render inside `viewport` (`IntroCinematic embedded`).

**Voice delivery.** A `message` with `style` records it by text and by voice file (`getLineStyle`). `playSound` treats such a clip as a voice and routes it through Web Audio: `radio` = high-pass 450 Hz, low-pass 3.3 kHz, +6 dB at 1.8 kHz and a waveshaper that grows with `static`; `comms` (the player's helmet mic) = high-pass 170 Hz, low-pass 7 kHz, +3 dB at 2.6 kHz. The message line shows radio lines with a RADIO tag.

**A newer walk wins over an older action's walk back** (Dec 28 2026, Tilly's polish round 5). `startWalk()` calls `engine.noteWalk()`, which bumps `walkSeq`. `playPose()` and a `traverse` note `walkSeq` as they start; at their end, if it moved, their `then` runs through `dropHeroMoves()` (exported): a `traverse` in it is replaced by its own `then`, and a hero pose (`hide_player` on or a `sprite_set` step) by its steps' effects and `then`, recursively, so every deed and line still happens but nothing carries him away from the walk the player asked for (pet Biscuit, click the shelf during the purr: the pet pose's walk back to its stand spot used to override the locked walk and lose the shelf's click). Presentation and timing only: every co-op screen replays the same walk command, so `walkSeq` agrees. Tests: `AdventureEngine.walkoff.test.ts`; in the browser `play.cjs --click-during`.

A keypad's `prompt_variants` (`[{when, prompt}]`) are read by `engine.widgetPrompt(w)` (the first whose conditions hold, else `prompt`) and passed to `KeypadWidget` as `prompt`.

**A pose held for a line** (`play_pose.ends_with_line`, Dec 22 2026). `playPose` registers a cut for the pose's chain (`talkChain` as it starts) in `hurries` (what `skipLine` hurries for the player's latest, unstaged action) and in `poseCuts` (what `cutTalk` runs when a new action begins). The cut is a `gate('wait')`, so in co-op the host's skip decides, like a hurried sequence pause. In co-op Esc, Space and Enter are a `skip` request to the host, as a click is (`coop/keySkip.ts`), so every screen ends the line and the pose together and a player who isn't driving can't skip (a key used to skip on the presser's screen alone: a guest's subtitle cleared while the pose went on). It calls `finish(step showing, skipped)`: the step is put away, every step's `effects` not yet run run in order, then `then` (timed, so it waits for any line being said); a skipped pose is not marked seen. `finish` runs once (`ended`), the step timers that still fire are no-ops, and a pose that plays to its end drops the gate unrun. `immediateDelays` (the soft-lock search) never registers one. Since Dec 29 2026 the pose follows its line whatever started it: `hurries`/`poseCuts` only reach the player's latest action's chain, so a pose begun by a clock event or a timer (chain 0) was never cut; now every such pose is also in `poseTies`, by the lines it is held for (`poseLines()`: the messages after it in its effect list and in its own steps' effects, plus the line of its chain on screen as it begins), and `skipLine` (and `cutTalk`, as an action cut) fires the ties whose line it takes off the screen (not a staged chain's). Each cut goes through one `fire()`, so a hurry and a tie never trigger the gate twice. A pose begun with no line of its own in a chain whose latest line was skipped (`skippedLineChains`, cleared by the chain's next line) or whose words were cut (`hushedChains`) calls `finish` before it shows: deeds and `then` in order, no walk back after a cut. Both decisions read state the host's commands set in order, so co-op stays in step. Tests: `AdventureEngine.poselineskip.test.ts`, `AdventureEngine.poselinetie.test.ts`.

**Poses seen before play faster.** `playPose` and `enterHiding` key each pose by room and step list (`seenPoses`, in memory only: not in `snapshot()`, a save or the co-op fingerprint) and mark it when it is watched to its end. `replaySpeed()` then gives `setting.pose_replay_speed` (default 2, clamped 1-4; a pose's own `replay_speed`) and the pose's `later()` waits (steps, `at_frame` cues) are divided by it; it gives 1 when `timing !== 'none'` (co-op), under `immediateDelays` (the soft-lock search), when `stagedDepth > 0` (an effect list that also holds a `delay_then`, `sequence`, `traverse` or `move_object`, or a sequence beat) or when timed work, a traverse, a walk-in or an object run is under way. The end of a faster pose goes through `afterLine()`: it waits while a line is being said, at most the time the full pose would have had left. The player reads `engine.getPoseSpeed(object?)` and multiplies the pose sprite's `frame_rate` (`GameView` `paced()`, `CharacterSprite` `rate`), so the frames keep step.

**Skip intro and the landing.** `skipIntro` (the cinematic's Skip or Esc, when it doesn't land in a playable prologue) starts an opening skip (`openingSkip.ts`, pure and tested): every 60 ms `openingSkipStep` says `skip` (a locked line is being said and nothing is staged: `skipTalk(false)`, the click-skip path, so `engine.skipLine` never drops an effect), `wait` (a pose, traverse or walk is showing, `engine.isStaging()`; or a beat is still to come) or `done` (a line that doesn't lock input, a click or key, 0.6 s of nothing, 45 s). A lock voice that starts with nothing staged is muted, since it is skipped within a tick. Checked in the browser on the four main games: the snapshot after Skip intro equals the snapshot after the played opening.

**Lines the player must hear.** A voiced `message` with `lock_input: true` is collected once from the adventure (`isLockVoice`, by voice file). When `playSound` starts one, `AdventurePlayer` sets `inputLocked` and draws a transparent `data-input-locked` layer over the picture (z-index 2500, wait cursor) that swallows mouse-down, click and right-click, so nothing reaches `GameView`. The clip's end releases it 1.2 s later (a following locked line re-locks before that), `stopVoice` releases it at once, and a 30 s guard lets go of a clip that never ends. A click on the layer (after 300 ms) or Esc/Space/Enter skips the locked line (`skipTalk`, which releases the lock as `stopVoice` does); the click never reaches the room (see Skipping talk). **Skip intro** sits above the layer (z-index 2600); the full-screen HUD is outside the picture and stays live.

**Subtitle placement and size.** `message.position: "top"` is remembered per line text (`AdventureEngine.topLines`, `getLinePosition(text)`); when any shown line is a top line and no widget is open, AdventurePlayer adds `fsLinesTop` to the full-screen band (`data-lines-top`). `setting.subtitle_scale` multiplies `fsLine` (the subtitle font size, 3% of the stage height), clamped to 0.7–2. `setting.subtitle_max_lines` caps the band to the newest lines (default 1, so a new line replaces the last; `capLines()` in `client/src/subtitleBand.ts`); the band lifts to the top when a figure is under it (`bandAvoids()`; `data-lines-avoid`): by default a play_pose step object being shown (`AdventureEngine.getPoseFeet()`, its anchor) in the bottom quarter of the picture within the band's width; with `setting.subtitle_avoid: true` also the character's feet (the walk pose, else his position or placement; while he hides, the hiding pose's anchor, `AdventureEngine.getHidePoseFeet()`) or a patrol sighting below the band's estimated top edge (`bandCovers()` against `bandTopFraction()` for the lines shown, counted as wrapped: `wrappedLineCount()` estimates each line's wraps from its length in the 60%-wide panel, so a long line that wraps to three is three lines high, not one); never with `false`, nor in a view with `subtitle_position: "bottom"` (the band and a line's portrait stay at the foot; only `message.position` moves them), nor while a shown line was written with `position: "bottom"` (`AdventureEngine.bottomLines`, `isLineHeldLow(text)`: AdventurePlayer's `keepLow`, so `slideAside()` still moves it clear of him; Halfmoon's first-room confirmation panel, Dec 27 2026: on a phone a three-line Look at the window, lifted off his boots, covered the window and the schooner). With `subtitle_avoid: true` the edge found so far is then tested against the hero's drawn figure (`heroBox()`, mapped through the `camera_zoom` push by `zoomBox()`): `bandBoxes()` gives the band's two boxes (its wrapped height, its width from the longest line, a portrait making it the panel's full width and at least 0.34 of the picture tall), `chooseEdge()` moves the line to the other edge when its own covers more than `HIDES_HERO` (3%) of his figure and the other doesn't (an edge a view's `subtitle_position` or a line's `position` rules out is never chosen), and `slideAside()` narrows the panel to the side away from him when it still covers him (`data-lines-aside`), kept 10% in from the picture's sides for the HUD's corners (a line with a portrait: the band is `PORTRAIT_BAND_W` (72%) wide, the words with 14% margins; whether it hides him is tested on its two parts, the words' wrapped height beside the portrait's column and the portrait's 0.34 at its side (`portraitBandBoxes()`, `portraitBandHides()`), and only then `slideAsidePortrait()`: the words keep at least a third of the picture beside the portrait's `PORTRAIT_W`, the panel up to 3.5% from the sides, else the line stays where it is (no narrow column; Follow the Water polish round 7); the words are drawn level with the portrait's foot at the bottom and with its top at the top (the `data-line-portrait` row's `alignItems`), as `portraitBandBoxes()` places them (the Marguerite's polish round 9: drawn at the face's foot, a top line hung over the hero the test had seen clear); the portrait's side is kept for a speaker in a view, `stickyPortraitSide()`, so Don Tito's face never hops from side to side between his lines); both are chosen once per line (`stickySide`, `lineAsideRef`). Since Follow the Water polish round 8 (a phone held sideways, 844x390): the edges are scored on where the band ends up, not where it would start. Its top is `topBandAt()`'s: under the meters' panel (measured, `[data-meters]`), or beside it to the right, up to the items tray, when the words fit there (no portrait: at least 45% of the picture wide); `chooseEdge()` takes a list of other figures (`others`: each visible object sprite whose `sprite.speaker` speaks one of the shown lines, at half weight), and when both edges hide the hero it keeps the one that hides less of him and the speaker together, switching only for a clear gain (2% of a figure), so a five-line answer stays at the foot instead of jumping over everyone's heads; `slideAside()` keeps clear of the items tray. A line naming what it is about (`message.about`, `AdventureEngine.lineAbout`, `getLineAbout(text)`) keeps off that thing too: its box (the sprite's frame, else the hotspot) goes to `keepOffThings()` after `chooseEdge()`, which moves the line to the other edge if that one hides neither the thing nor the hero (and is allowed), else slides it aside of the thing with `slideAside()` unless that would cover the hero; the secret toast, drawn after the line's place is known (`secretToastEl`), goes to the foot of the window while the line is at the top and the toast's own box would cover the thing (`data-low`; the Marguerite's tin, panel Dec 27 2026). A line's portrait is drawn at most `PORTRAIT_MAX_H` (37%) of the picture tall (`PortraitFrame` `maxHeight`, `portraitDraw()`): a pixel-art portrait is drawn at whole multiples, never under 1x, so Don Tito's 198-pixel portrait at 1x filled 60% of a 390-pixel stage; above the cap it scales to fit, smooth. The conversation panel stays inside 88% of the screen's height, its portrait capped at 42%: the prompt stays put and the choices scroll under it; a returning conversation's way out (a `leave` choice, the author's or the generic one, when it is the last) is pinned under the scroll area, and while choices lie below the fold the list's bottom edge fades and a ▾ shows (`data-dialogue-more-cue`; a click scrolls on), gone once scrolled to the end (`choicesBelow()`, `DialogueOverlay.test.ts`; Follow the Water polish round 10: a phone showed seven of Don Tito's nine questions with no sign the list scrolled, and the way out was one of the hidden two; a tour stop's `expect.in_view` lists selectors that must be wholly in the window), and the meters hide while it is open (they lay over its prompt on a phone); so does the items column since Follow the Water polish round 9 (no choice takes an item, and on a phone it lay over the panel's right edge; `DialogueOverlay`'s panel carries `data-dialogue-panel`, and a tour stop's `clear_of: {"items": 0}` measures the column against the line and the panel). On a short stage (full screen with the stage under 0.85 of its 960x540 size: a phone held sideways) the items column a pickup pinned open folds back to its tab unless the player opened it (`shortStage`, `playerPinned`; the Marguerite's polish round 8: Teo's radio lines and her own words lay under it), and the tab opens it pinned there. Picking an item from that column on a short stage folds it back to its tab (`onTrayItemSelect`: the item stays in hand, "Using X" says so; the Marguerite's first-room panel round 3: the open column lay over the ladder and the bench while she held the hammer), and a tap on the tab opens it again for a combine. No tray is drawn at all while a widget is open (polish round 12: the tab not yet seen had no `data-hud-dim`, so the widget-open rule missed it and it lay over the Morse row's last slot). Tested in `subtitleBand.test.ts` ("a phone, 844x390"); on a picture drawn under 760 CSS px wide the meters' panel is compact (`MeterGauge` `compact`: 12 px words, smaller pips, no "20/20", which the pips, the aria label and the tooltip keep), about 55% of its width (Follow the Water's first-room panel, Dec 27 2026: a third of an 844x390 phone's picture over the Cub's tail); a tour stop can set its own `viewport` and expect `clear_of` (`tools/playthrough/tour.cjs`). The code banner (`PasswordReveal` `at`, `x0`) takes the edge away from a line, else `chooseEdge()` on its own box (about 120 px tall, min(560 px, 62%) wide), and `slideAside()` it if he is still under it. Full screen shows the selected item as a "Using X" chip at the top centre (`data-using-label`; at the bottom while the lines sit at the top), and the item strip's flyout only on hover; the selection is announced only there (GameView's verb chip never says "Use X on...": `hideItemLabel` in both layouts, and `handleItemSelect` no longer shows the item's description as a line; Halfmoon's first-room panel round 2 counted three announcements at once). The first-item tip (`setting.item_tip`, `data-item-tip`) is drawn in full screen outside the zoomed picture as a subtitle panel in the top band (`topAt`: under the meters, or beside them, as `topBandAt()` places a top line; the subtitle style's panel and `fsLine` size, `text-wrap: balance`), not inside `viewport`, where a pixel-art game's CSS zoom drew it at about 10 px on a phone, over Follow the Water's meters. Its voice (`item_tip.voice`) plays only while the tip is up and not held (`itemTipHeld`), and until it has played to its end (`itemTipVoiceDone`): a voiced line that cuts it off, or an unvoiced one that hides the tip (the effect's cleanup stops it), means it is said again from the top when the tip returns (Follow the Water's first-room panel: a hint cut it 0.3 s in). Its words come from `itemTipFor(setting, touch)` (`client/src/itemTip.ts`, tested): on a touch screen (`TOUCH_SCREEN`, `(hover: none) and (pointer: coarse)`) the tip's `touch_text`/`touch_voice`, else an unvoiced tip's mouse words turned to touch ones (`tapWords()`: click → tap, right-click → press and hold); a voiced tip with no `touch_text` keeps its recorded words. It is one-time (Follow the Water's first-room panel round 3: on a phone it said "click" and came back over the top third after every line): `itemTipRead` is set once it has been up 3 s or its voice has ended, and from then any hide (`itemTipHeld`) retires it; opening the Items (`itemsOpenRaw`, `inventoryOpen`) retires it at once. While a line is in the top band (`[data-lines-top]`) or the tip shows, a `:has()` rule takes the right-click badge (`[data-verb-nudge]`) to opacity 0 at once, no fade (it overlapped a phone's top box by 3 px during its 0.9 s fade); `tools/playthrough/common.cjs` `overlaps()` checks the shown badge too, flagging any overlap over 1 px. During a prologue the current-verb label sits below the Skip intro button. `setting.item_tab_pulse` (default on): the first time the inventory is non-empty outside a cinematic, the full-screen Items tab gets a 3-cycle `ae-items-pulse` glow (`data-items-pulse`) for 3.2 s, once per game; with `"every"` each new item id (keyed on the joined ids, so re-renders don't restart it) gets a one-cycle pulse and its icon on the tab for 1.5 s (`data-item-arrived`). **Exit hints** (`setting.exit_hints`): GameView shows `data-exit-hint` over the hovered plain hotspot when `AdventureEngine.exitHint(id)` names a room (the first Move whose `when` holds, else the first Move whose room is already in `viewHistory`, so a shut way out never names a room the player hasn't seen; a code start seeds the password's `seen_views` (with its dev_skip entry's: `passwordSeenViews`) at the bottom of `viewHistory` with `seedSeenViews()`, never on top where a close-up's Back reads, and the dev_skip buttons do the same; a `set_view` found through `delay_then`, the true branch of `conditional_effect` and the first `show_dialogue` choice whose `when` holds; never the current view); `client/src/exitHint.ts` gives its arrow (`exitArrow`: the object's `exit_arrow` first; else the nearest stage edge within 40 px the hotspot lies on, two edges within 8 px of each other going to the one the box runs further along as a share of that edge; else a doorway, taller than wide in the outer quarter, points to its side, and anything else ↑ above two thirds of the stage, ↓ below; Follow the Water's first-room panel, Dec 27 2026) and its place (`exitHintPlace`: above the hotspot, under it near the top, inside it at its middle when it runs from the top to the foot (never off the picture), beside the hero's figure box (AdventurePlayer's `heroBox()`, passed as GameView's `heroBox`) when it would cover him, else under the hotspot). While the pill sits over the room name's corner (`exitHintOverName(at, label)`: its right edge past 60% of the stage and its foot in the bottom 14%; tested in `exitHint.test.ts`), GameView reports it (`onExitHintOverName`) and AdventurePlayer hides the room name until the pill goes, so the two never stack (Halfmoon polish round 7: "↑ The Watch Room" over "The Keeper's Room"). **Staged moments** (`client/src/staged.ts` `stagedMoment(engine, scriptedWalk)`: a pose, a locked line, game over, or a scripted walk (a `traverse`: AdventurePlayer's locked walk job, passed to GameView as `scriptedWalk`); tested): no exit hint, hover name or first-item tip shows during one (nor while GameView's `hideVerbLabel` holds: a lock_input line, a dip to black, a widget, a death's hold; the exit hint followed only `stagedMoment` until the Marguerite's first-room panel round 4), and the password banner waits (`codeBanner.ts` `codeBannerMayShow`'s `staged`), so a death card or a locked closing line is never covered (the independent panel's round 25 on Blackmarsh). A death staged before its card (`AdventureEngine.isDeathStaged()`: a `play_pose` or `traverse` whose `then` holds a `game_over` is playing or its `then` waits its turn; dropped by a room change, a load or the card) also hides the verb chip, the items column and (since polish round 10) the right-click badge and the tutorial coach, all through one test, `inDeathHold(engine)` in `client/src/verbInput.ts`, so none comes back while the hero lies still after the last line (Follow the Water polish rounds 9-10: the badge alone ignored the hold and cycled its icons through the crocodile death; tested in `AdventureEngine.heropose.test.ts` and `verbInput.test.ts`). **Chained delays**: `delay_then.chain` captures `++chainEpoch`; every `set_view` and every newer chained delay bumps it, and a stale chained timer does nothing. Full screen clears the subtitle band once the end card is up. The room name (bottom right) fades at once while the band or a speaker's portrait runs into it (`nameUnderLine`: the name's box measured against every `[data-subtitle-style]` and `[data-portrait]` after every render and on a 300 ms tick; opacity only, so the measure stays stable; the portrait since Blackmarsh polish round 8, where Kroll's face at the door sat over "Cell D-14, Night") and fades back in 0.3 s after; on a short stage it never reads under 13.5 screen px and sits on a dark backing (70%), in full-strength cream, lifted a few px off the picture's foot (`roomNameFit`; the Marguerite's first-room panel round 3: about 7 px tall over the launch's rope coil on a phone; polish round 13: 12.5 px of cream on the light planks, on the frame's edge); at every size in full screen, not only a short stage, it sits on a dark plate (62%) in cream, so it reads over pale planks on a desktop (the Marguerite's first-room panel round 5). The right-click badge (`VerbNudge`) is never shown on a touch screen (`(hover: none) and (pointer: coarse)`, or the last pointer was a touch: `lastPointerWasTouch()`), and is drawn opaque. A scripted walk begun under a dip to black, or while one such walk is still going (`WalkJob.cine`, the `cineWalk` state, cleared half a second after the last one ends), hides the HUD (fading, dimmed and blacked-out pieces and the items tray) and the verb chip until it ends, so the items column never comes up over a climb that runs on after the fade (the Marguerite's first-room panel round 5: the tray came back while she slid down the line). A sprite set with no left row draws left as its right row mirrored (`CharacterSprite`'s row, `engine/hitbox.ts` `drawnRow()`), wherever the right row sits; it used to mirror row 0, so an idle set listed down first drew "left" as her front view (the same round: Ida turned to Teo and stayed facing us); the status line and clock chip use the HUD's serif with even-width figures. The status chip (`[data-status-line]`) fades the same way under the band, a portrait or an open conversation panel (`chipUnderLine`, measured in the same callback against `[data-dialogue-panel]` too; Blackmarsh polish round 9: at 844x390 it drew over the top-left corner of Ruiz's panel; a tour stop's `clear_of: {"chip": 0}` proves it, passing while the chip is faded). A conversation panel moved aside from the hero (`sideOf`: he stands left or right of the middle) is held short of his figure (`roomBeside()` in `DialogueOverlay.tsx`: the box and its portrait at most up to `HERO_HALF` (7%) of the picture before his feet, less the backdrop's 3vw padding, never under `ROOM_MIN` (45%) of the picture; the panel shrinks as a flex item; `dialogueSide.test.ts`), so a hero at the side never talks headless under it (Blackmarsh polish round 9: Gus at Ruiz's table, x 0.76). The full-screen buttons' styles (`chromeButton`, `fsMenuButton`, `fsButton`, `fsItemsTab`) use border longhands, never the `border` shorthand, because the ☰ menu's buttons set `borderColor` over them and React warns on the mix when the style changes (the menu suite failed on it now and then). **Timed lines over a staged death**: `timer()` records the player action (`asAction`'s chain number, `playerChain`) it was scheduled under and runs its callback with it as `timerAction` (inherited by the timers it schedules); `stageDeath()` records the action that staged the death, and `sayMessage()` sends a timed line from another action to the journal while `isDeathStaged()` (a queued one goes stale: `overDeath()`), so a guard's aside from the door never comes up over the death's pose (Blackmarsh polish round 9, Lights, Camera, Lockdown; `AdventureEngine.heropose.test.ts`).

**Journal.** The lines on screen live in `_lines`, reached through a private `_messages` accessor: its setter logs every line that wasn't already showing (a multiset difference, so a list rebuilt with carried-over lines doesn't log them twice), and `say()` appends and logs one line. Each `JournalEntry` holds `id`, `text`, `style` (from `lineStyles`), `view` and the game clock; a line identical to the newest entry in the same view only updates its clock. The log is capped at `JOURNAL_MAX` (200, oldest dropped); `message` effects with `journal: true` also go to `journalPinned` (deduped by text, `JOURNAL_PINNED_MAX` 50). Both and the id counter are part of `snapshot()`/`restore()`, so undo and checkpoints (which store a snapshot) roll them back. `getJournal()` returns pinned lines and recent lines newest first, with view names; `hasJournal()` reads `setting.journal`. `AdventurePlayer` opens `Journal.tsx` (a full-window overlay at z-index 600) from the ☰ menu, the framed layout's button under the message line, or the J key; while it is open the clock loop counts as paused. Tests: `AdventureEngine.journal.test.ts`.

**Passwords.** `setting.passwords` (ADVENTURE_SCHEMA → Passwords). `new AdventureEngine(adventure, { begin: false })` leaves the game unbegun; `startFromPassword(p)` marks it begun without the first phase's `on_enter` (the opening), runs `passwordEffects()` (the `from_dev_skip` shortcut's effects, then the password's own) through `runEffects()`, the same path as a `dev_skip` button, and counts as revealed, without queueing them, every password listed before it in `setting.passwords` and every one whose `reveal_when` already holds (an earlier milestone's reveal flag need not be set by a later state). After every move `checkGameEndConditions()` calls `checkPasswords()` after the events: a password whose `reveal_when` first holds is added to `passwordsRevealed`, queued for `takePasswordReveals()` and pinned in the journal (`Password for "<title>": <code>`). The revealed set is not in `snapshot()`, so an Undo never takes a code back. `AdventurePlayer` takes the queue after each render, shows `PasswordReveal` for each once the game is at rest (`isAtRest()`, about a second; at the top while the subtitles are at the bottom and the other way round; in the win card's cream and gold; worded for the grown-up when `metadata.audience` is `"young"`), and saves `getRevealedPasswords()` to localStorage (`saveReachedCodes`); its `startPassword` prop (from App, set by the card's code screen, or on the first visit by `?password=<id>` or `?devSkip=<N>`, a synthetic password with `from_dev_skip` N from `startingPassword()`: tools/playthrough's route `start` step) builds the first engine with `freshEngine()` and skips the intro, prologue and wake-up like `?skipIntro`; ☰ → Enter a code calls `restartFrom(password)` (Restart is `restartFrom(null)`). `pack-adventure.mjs` ships passwords with each `from_dev_skip` copied in. The soft-lock search's `--from-password <id>` builds its start with `startFromPassword`, and treats `passwords` like `dev_skip` (not a move; its `reveal_when` reads count as shown-only). Tests: `AdventureEngine.passwords.test.ts`, `tools/test/lint.test.mjs`, `tools/test/softlock-search-milestones.test.mjs`.

**Traverse.** The `traverse` effect moves the stored character position to the end of its route and queues the route (`takeTraverse()`); `AdventurePlayer` animates it as a locked walk job at `path length / seconds` (no footsteps, clicks ignored until arrival). `getWalkArea()` returns the first `walk_area_variants` entry whose `when` matches, so a flag can switch the floor. Sprite sets with `anchor: "top"` are drawn hanging from the point. The soft-lock search sets `immediateDelays` so `delay_then` effects apply in the same step.

**Delayed effects redraw the UI.** `delay_then` effects run on a timer, outside any action; when one fires, the engine calls the listener registered with `AdventureEngine.setChangeListener()` (`AdventurePlayer` registers its re-render), so a delayed message or game over appears immediately instead of on the next click. The end of a game plays `setting.sounds.death` or `win`, and the music fades out under a death. Otherwise, if `setting.intro_text` is set, `IntroSequence` pages through it first; then the viewport fades in from black (with the `standup` sprite set, if the adventure has one). The engine's initial view is rendered. If the first phase has `on_enter` effects, those fire immediately (e.g., opening narrative message).

---

## Implementation Status

Usage is counted across the nine shipped adventures (every `type` in each `adventure.json`, Dec 20 2026): **F**ollow the Water, the **M**arguerite, Halfmoon **L**edge, **B**lackmarsh, **T**illy, **A**s Big as It Looks, the Mill**p**ond (P), The **H**arvest, **W**ren.

### Conditions

| Condition | Implemented | Used by |
|-----------|-------------|---------|
| `flag_is`, `flag_not`, `has_item` | Yes | all nine |
| `not_has_item` | Yes | F M L B T A P H |
| `all_of` | Yes | F M L B T A H |
| `object_state` | Yes | F M L B T H W |
| `view_is` | Yes | F M B T A H |
| `any_of` | Yes | F M L B H |
| `object_visible` | Yes | F M B A |
| `time_after` | Yes | M L B H |
| `meter_below` | Yes | F M H |
| `cycle_is`, `patrol_near` | Yes | M B H |
| `time_before` | Yes | B H |
| `meter_above` | Yes | F H |
| `checkpoint_is`, `not_in_view`, `phase_is` | Yes | M H |
| `object_hidden` | Yes | M T |
| `is_hiding`, `not_hiding` | Yes | B |
| `pursuer_near` | Yes | H |
| `item_count` | Yes | M |
| `widget_solved` | Yes | P |
| `noise_above`, `noise_below`, `patrol_active` | Yes | none yet |
| `killer_is` | **Stub (returns false)** | none |

### Effects

Every effect type in [ADVENTURE_SCHEMA → Effect Types](docs/ADVENTURE_SCHEMA.md#effect-types) is implemented except `trigger_event`, which is a no-op (condition-triggered events run on their own). `play_pose`, `traverse` and `sequence` are used by all nine; `move_object` by eight; `visual_cue` and `set_character` by seven; `camera_zoom`, `start_hiding` and the meter effects by three or four; the pursuer effects, `meter_transfer` and `clear_checkpoint` by none on the Play page (only the retired Harvest's maze used them). Used by none: `add_noise`, `set_noise`, `sense` and `trigger_event`. The per-adventure table is in CLAUDE.md → Engine Implementation Status.

### Major Unimplemented Systems

| System | Notes |
|--------|-------|
| Puzzle widgets | `keypad` and `rhythm` overlays implemented; dials, combination locks, toggles and sequence puzzles are specified but not rendered |
| Killer AI | The `killer` block is specified; patrols, pursuers and sensing patrols cover hunting today |

---

## Tech Stack

| Layer | Technology | Version | Notes |
|-------|-----------|---------|-------|
| Frontend | React + TypeScript + Vite | 19 / 5.7 / 6 | React DOM rendering; canvases for ambient lighting, particles and feeds |
| Engine | TypeScript `AdventureEngine` | — | Pure state machine, about 3,900 lines; Vitest suites |
| Rendering | React components + CSS | — | Objects as positioned divs and CSS sprite sheets on painted backgrounds |
| Packages | fflate | 0.8.2 | Unzips adventure packages in the browser |
| In-app guides | marked | — | Renders the guides in `DocsViewer` |
| Tooling | Node 20+, Python 3 (Pillow, NumPy, OpenCV), ffmpeg, Playwright | — | Validator, soft-lock search, build scripts, browser suites |
| Pictures and voices | Google Gemini (incl. Nano Banana edits); ElevenLabs (Eleven v4) | — | Made from the agent's runbook prompts; see docs/ART_GUIDE.md and the agent guide's Sound and Voices |

---

## Development Guide

### Commands

```bash
# Frontend dev server
cd client && npm install && npm run dev    # http://localhost:5173

# Type check
cd client && npx tsc -b

# Unit tests (Vitest: engine, geometry, package loader)
cd client && npm test

# Tool tests (soft-lock search, docs and validator lints) and the Python build kit
node --test tools/test/*.test.mjs
python3 -m pytest tools/advkit
```

CI (`.github/workflows/ci.yml`) runs these, the docs drift lint, the validator and the route check on every shipped adventure but Wren, each generated game's `make.py check --strict` (its proof too where it is short), the desktop bridge tests and `npm run build` on every push and pull request. Branches, pull requests and the commit format: [`CONTRIBUTING.md`](CONTRIBUTING.md).

### File Map

| File | Purpose |
|------|---------|
| `client/src/engine/types.ts` | All TypeScript interfaces matching the JSON schema |
| `client/src/engine/AdventureEngine.ts` | Core game engine — state machine |
| `client/src/components/AdventurePlayer.tsx` | Top-level game orchestrator |
| `client/src/components/AdventureLoader.tsx` | The menu: the splash, two doors (Play an adventure, Build your own) and Exit, the adventure grid (called "community" in the code) with the Steam Workshop tile (the browse panel, `WorkshopBrowser.tsx`, in the desktop app), whose lower third is **Load an adventure file** (a package `.zip` or an `adventure.json`, from the file picker or dropped on the page), the Build page |
| `client/src/components/GalleryLife.tsx` | The splash painting's quiet life (beam, lightning, twinkles, glints, smoke, flicker; with `bloom`, lantern halos and rising motes), drawn through the cover crop |
| `client/src/components/DitherWipe.tsx` | The dither wipe a game played alone opens and closes through (Bayer 8x8 on a 480x270 grid; never in co-op) |
| `client/src/uiSound.ts` | The menu's UI sounds (hover tick, select pluck, door whoosh, back notes) |
| `client/src/engine/assetResolver.ts` | `resolveAsset()` / `setAssetBase()` — every adventure asset URL. A loaded package (`registerPackage(id, path → blob URL)`) wins for its adventure id; a path it lacks resolves to `/__package-missing/<path>` with a console warning; `unloadPackage()` revokes the URLs (App calls it once the game has unmounted); a builder's path is percent-encoded where it could close a CSS `url(…)` (`cssSafePath`: quotes, parentheses, backslashes, whitespace) and always stays under `/adventures/<id>/`, so no scheme can lead |
| `client/src/untrustedText.ts` | A stranger's words: `cleanPackageText`/`cleanPackage` (the browser's copy of `desktop/workshop.cjs`'s cleaning for a dropped .zip). Builders' text is only ever rendered as React text, never HTML, a link, a style or a URL. Tests: `untrustedText.test.ts` |
| `client/src/components/WorkshopBrowser.tsx` | The Steam Workshop browse panel (desktop app): sort tabs, tag chips, pages, the same `AdventureCard` per item with its action button (`browseCardState`/`browseButton` in `workshop.ts`), previews asked by item id and shown only as `data:image` URLs (`safeCoverSrc`). Tests: `WorkshopBrowser.test.ts`, `tools/playthrough/workshop-browse.cjs` |
| `client/src/workshopPreview.ts` | The Workshop preview: a stand-in bridge (`WorkshopBridge` shape) over its catalog (`client/public/workshop-preview/catalog.json`, read by `parseCatalog`: ids, folders and thumbnail paths checked, words cleaned): The Tinker and the Stolen Tick as `ws-9000000001`, played from its real folder (`aliasAdventureFolder`), words from its adventure.json, then nine `coming_soon` items (`ws-9000000002`-`10`: title, tagline and tags, no thumbnail until each has its own opening; not subscribable, fetchable or playable; `browseCardState` `soon` → a disabled "Coming soon" button, the card's ribbon reading "Coming soon", `comingSoon()` in AdventureCard.tsx); one order on every tab, no numbers; Subscribe in localStorage with a short stand-in download; `WORKSHOP_PREVIEW_ON` (on everywhere, the Pages site included since Dec 28 2026); `useWorkshop` uses it only while no real bridge answers, `activeWorkshopBridge()` for a lobby's pick. Tests: `workshopPreview.test.ts`, `tools/playthrough/workshop-browse.cjs`, `lobby-workshop.cjs` |
| `client/src/adventureJson.ts` | `fetchAdventureJson(id)`: the menu's, the lobby's and Play together's one read of an adventure.json (via `adventureFolder`); a Workshop item's cleaned as desktop/workshop.cjs does (`workshopAdventure`: cleanPackage, id pinned, shipped-only fields dropped). Test: `adventureJson.test.ts` |
| `client/src/packageLoader.ts` | `openAdventureFile(file)`: unzips an adventure package with `fflate` (pinned 0.8.2), finds `adventure.json` at the root or in one top folder, checks it parses and has metadata and views, cleans every string as a stranger's (`untrustedText.ts` `cleanPackage`: control, bidi and zero-width characters out, lengths capped, `__proto__` keys dropped; docs/STEAM.md → Untrusted builders), makes a typed `blob:` URL per file and registers them; a bare `adventure.json` opens with no package. Throws `PackageError` with a player-facing message. Tests: `packageLoader.test.ts` |
| `client/src/components/GameView.tsx` | Viewport rendering, hotspots, animations, verb cursors |
| `client/src/components/CharacterSprite.tsx` | Player sprite sheet renderer + shadow + wearable overlays + the set's click box (`engine/hitbox.ts`) |
| `client/src/components/SpriteObject.tsx` | Animated sprite sheets on world objects. `roomFilter` (the view's `sprite_filter`) or the sprite's own `filter` is applied as a CSS filter; `CharacterSprite` takes the same `roomFilter`. `setting`/`view.sprite_grain` adds `url(#ae-sprite-grain)` to that chain (`client/src/spriteGrain.tsx`: `grainOf`, `withGrain`, and `SpriteGrainDefs`, the one SVG filter GameView draws: feTurbulence, soft-light, composited inside the sprite's alpha) |
| `client/src/components/AmbientCanvas.tsx` | Canvas ambient lighting (`ambient_lighting`) |
| `client/src/components/ParticleCanvas.tsx`, `client/src/engine/particles.ts` | Ambient particles (`view.particles`): the renderer and the seeded simulation |
| `client/src/components/InventoryPanel.tsx` | Inventory item display |
| `client/src/components/ItemIcon.tsx` | Built-in SVG item icons (by `icon` keyword) |
| `client/src/components/CloseupOverlay.tsx` | `show_closeup` image overlay |
| `client/src/components/DialogueOverlay.tsx` | `show_dialogue` choice modal (the choices scroll under the prompt with a fade and a ▾ cue while more lie below; a returning conversation's way out pinned under them) |
| `client/src/components/KeypadWidget.tsx` | Keypad puzzle widget overlay |
| `client/src/components/TutorialCoach.tsx` | First-play tips from `setting.tutorial`; `AdventurePlayer` advances them via `tutorialEvent(trigger)` from its verb, walk, interaction, inventory and hint handlers |
| `client/src/components/IntroCinematic.tsx` | Animated intro cinematic (`setting.intro_scenes`) |
| `client/src/engine/introTimeline.ts` | Pure intro timing: line length, camera, sprite state (+ tests) |
| `client/src/components/IntroSequence.tsx` | Paged intro text |
| `client/src/components/EyeOpenTransition.tsx` | Fade-from-black on game start |
| `client/src/components/NoiseIndicator.tsx` | Noise level meter |
| `client/src/components/DevPanel.tsx` | In-game developer tools (`?dev`) |
| `client/src/components/AdventureCard.tsx` | The one card every adventure is shown with (cover, badge, title, maker line, tagline, one line of `metadata.tags` chips coloured by family (`parseTag`, `TAGS_SHOWN`), at-a-glance row, Play, About panel with every tag); `AdventureChip` is its miniature; `ConstructionNotice` for `metadata.status` |
| `client/src/components/EndScreen.tsx` | The end screen: a bright win card with the ending's `image` and `Confetti` (`shouldCelebrate()`), or the dark death curtain |
| `client/src/components/Journal.tsx` | The player's journal overlay (☰ → Journal, J) |
| `client/src/saves.ts`, `client/src/components/SaveScreen.tsx` | Saved games (`setting.saves`): slots and an autosave per adventure in `localStorage` (`ae.save.<id>`: `listSaves`, `writeSave`, `latestSave`, `hasSave`, `saveFits`); each holds `engine.snapshot()` plus room, score and time. AdventurePlayer's `restoredEngine()` begins a fresh engine and `restore()`s the snapshot; the autosave falls due on a view change and a score, and it (and a ☰ Save pressed mid-moment) is written only once `saveReady()` holds: `AdventureEngine.canSave()` (at rest, no locked moment, pose, pending timer, cutscene or returning conversation, not over; a snapshot can't hold timed work and `restore()` drops it) and no walk, room fade, cinematic or voice on screen, polled every 250 ms (`tools/playthrough/restores.mjs` restores every autosave along a route and plays on to the win); `startSave` (App, from the card's Continue or `?continue`) starts from the newest save |
| `client/src/components/PasswordScreen.tsx` | `setting.passwords`: the password screen (letter tiles, Go, a kind wrong-code line, the codes reached; from a card's **Code** button and ☰ → Enter a code) and `PasswordReveal`, the banner when a code is reached (when it may show and when it goes: `client/src/codeBanner.ts`) |
| `client/src/engine/passwords.ts` | Pure password helpers: `normalizeCode`, `codeProblem`, `findPassword`, `passwordEffects` (a `from_dev_skip` shortcut's effects, then its own), `inlinePasswords`, `startingPassword` (a password id or `dev_skip:N`), and the per-adventure reached list in localStorage (`loadReachedCodes`/`saveReachedCodes`, behind try/catch) |
| `client/src/components/PortraitFrame.tsx` | Talking-head portrait beside a subtitle or a dialogue box (`portrait`) |
| `client/src/components/CctvFeed.tsx` | `view.cctv` security feeds and `object.screen_feed` monitors (`ScreenFeedEl`, sharing `FeedPicture`; GameView keeps a `power_on` screen mounted while its `when` is false, so it sees the moment it comes on and plays `screenPower.ts`'s warm-up; one already on when the room is entered just shows) |
| `client/src/screenPower.ts` | `powerOnLook(elapsed, seconds)`: the CRT warm-up of a `screen_feed.power_on` (a line across the glass, static, the picture fading in), pure and tested |
| `client/src/components/RhythmWidget.tsx` | The rhythm widget overlay (long/short presses) |
| `client/src/components/TetherLine.tsx` | A safety tether from a fixed point to the hero or a sprite |
| `client/src/engine/pixelTether.ts` | A tether's path laid on the game grid in pixel-art games (outline, body, lit edge as cell rectangles; `TetherLine` draws them crisp, its bob in whole-pixel steps) |
| `client/src/components/ObjectRunner.tsx` | `move_object` runs: a sprite object drawn along its path |
| `client/src/clickAction.ts` | What counts as the same click (skipping talk line by line) |
| `client/src/engine/hotspotReveal.ts`, `music.ts` | Hotspot reveal markers; which music plays (see [Events and Small Systems](#events-and-small-systems)) |
| `client/src/components/ObjectLineEl.tsx` | `object.line`: an engine-drawn rope (SVG, crisp edges; outline, colour, twist bands), loaded while he travels it |
| `client/src/engine/lines.ts`, `wearables.ts` | Line geometry (rest curve, loaded dip, routes) and wearable placement on a sprite set's anchors; pure, tested in `AdventureEngine.engineart.test.ts` |
| `client/src/components/Mouth.tsx`, `TalkOverlayPatch.tsx` | Lip movement: the drawn oval mouth (`mouth`) and mouth patches (`talk_overlay`) |
| `client/src/components/VerbNudge.tsx` | The right-click badge (`setting.verb_nudge`, tutorial style `"nudge"`); shown 2.5 s after the controls are free and no line is up (`nudgeReady` in AdventurePlayer waits out `inputLocked` and the opening's lines); placed by `nudgePlace.ts` (`nudgeSpot` over the view's click boxes, `clickableBoxes`: the middle of the top edge, else out from it, first spot covering no clickable thing; covering one wherever it goes, it takes no clicks); a click or right-click on it steps the verb; gone once `verbsLearnt()` (two different verbs used, or three verb changes) |
| `client/src/itemTray.ts`, `client/src/heroClick.ts` | Where the full-screen item tray goes (the bar outside the picture when every item fits there, else the right edge, folding itself while a button would cover a clickable thing; the closed tab's spot and edge clear of the room's things, `tabSide`) and whether a click on a clickable hero stays his (`heroWins`: only with an item his object answers or one with its own `on_self` lines; else GameView's `thingBehindHero` sends it to the thing under him); whether a click on a thing answers as him (`selfAnswers`: for an item with `on_self`, only a puzzle use behind him (`isPuzzleUse`) wins over him, a words-only `use_item` never, since Halfmoon's first-room panel round 4; `drawnInFront`, `heroPixelAt`, `heroClaims`; wired to the live game by `client/src/heroHit.ts` over `client/src/spriteAlpha.ts`, the sheets' alpha) |
| `client/src/verbInput.ts`, `client/src/captionTime.ts` | Verb keys, wheel and typing-target tests; how long a caption stays (voice end + tail, or reading time) and when the end card follows the last line (`endCardDue`) |
| `client/src/engine/walkStep.ts` | Walking by elapsed time in sub-steps; the walk frame and its footsteps |
| `client/src/components/DocsViewer.tsx` | The guides read in the app (`?docs=builder\|schema\|art\|hotspots\|agent\|tools`), rendered with `marked` |
| `client/src/components/BuildMatrix.tsx` | The Build page's capability map ("What you can make") |
| `client/src/components/FitBox.tsx` | Scales menu pages to fit the window without scrolling |
| `client/src/engine/walkable.ts` | Click-to-walk geometry: floor tests, exact shortest paths, `depthScaleAt()` |
| `client/src/cursors.ts` | The pixel-art verb cursors of the worn set (`useCursors()`; `VERB_ICONS` is the classic set's) |
| `client/src/cursorSets.ts`, `cursorChoice.ts` | The cursor-set catalog (data) and the worn-set store (choice kept, ownership asked of the desktop bridge) |
| `client/src/itemCursor.ts` | The selected item's icon as the cursor |
| `client/src/pixelArt.ts` | `setting.pixel_art`: game-pixel size, grid snapping, whole-pixel stage scale |
| `client/src/talkSignal.ts`, `talkOverlay.ts` | How open the hero's mouth is while his voice plays, and another speaker's (`npcTalkSignal`, `sprite.speaker`); which `talk_overlay` row to draw |
| `client/src/subtitleBand.ts` | `capLines()` (`subtitle_max_lines`), `bandCovers()`, `bandAvoids()`, `wrappedLineCount()`, and the figure tests `coverage()`, `zoomBox()`, `bandBoxes()`, `chooseEdge()`, `keepOffThings()` (`message.about`), `slideAside()` and `slideAsidePortrait()` (`subtitle_avoid`; the code banner too), `portraitBandBoxes()`/`portraitBandHides()`, `stickyPortraitSide()` and `PORTRAIT_BAND_W` (portrait lines), `topBandAt()` (a top band under or beside the meters) and `covers()` |
| `client/src/audioBus.ts` | Tracks every sound the game starts; `stopAllAudio()` for Main menu and Restart |
| `client/src/fullscreen.ts` | Browser full screen (Play enters it; ☰ and the F key toggle it) |
| `client/public/editor.html` | Standalone visual editor (`/editor.html`) |
| `client/src/App.tsx` | Entry point: AdventureLoader → AdventurePlayer |
| `client/src/App.css` | Dark theme base styles |
| `client/vite.config.ts` | Vite config: the adventure serving plugin and the editor's floor save endpoint |
| `docs/ADVENTURE_SCHEMA.md` | Complete JSON schema specification |
| `tools/validate-adventure.mjs` | Static adventure lint |
| `tools/softlock-search.mjs` | Exhaustive soft-lock search over the real engine |
| `tools/preview-hotspots.mjs` | Render a view with its hotspots, sprite anchors and character drawn on |
| `tools/pack-adventure.mjs` | Packs an adventure folder into an adventure package (`.zip`), validator-gated |
| `tools/puzzle-graph.mjs` | The main puzzle chain as a Mermaid chart |
| `tools/new-adventure.mjs` | Scaffolds an adventure: a one-room JSON, or (`--template showcase`) a generator in the house style; `--register` adds it to the manifest |
| `tools/advkit/` | Shared, tested Python build kit (`adventure.py`, `sprites.py`, `keying.py`, `edits.py`, `pixgrid.py`, `floors.py`, `voice.py`, `audio.py`, `wiring.py`, `refs.py`, `cover.py`, `anchors.py`, `runbook.py`, `walk.py`); index in [tools/README.md](tools/README.md) |

---

## Extending the Engine

### Adding a New Condition Type

1. **Add the type string** to `evaluateCondition()` in `AdventureEngine.ts`:
   ```typescript
   case 'my_condition':
     return /* your boolean check using this.flags, this.inventory, etc. */;
   ```

2. **Add optional fields** to the `Condition` interface in `types.ts` if your condition needs new parameters.

3. **Document it** in `docs/ADVENTURE_SCHEMA.md` under the Conditions section and in ADVENTURE_BUILDER's Conditions Reference; add it to `CONDITIONS` in `client/src/components/BuildMatrix.tsx` and run `node tools/lint/schema-keys.mjs`, then `node tools/check-docs.mjs`.

4. **Test it** — construct an `AdventureEngine` with a test adventure that uses the condition, call `interact()`, and assert the result.

### Adding a New Effect Type

1. **Add the case** to the effect switch in `applyEffects()` in `AdventureEngine.ts`:
   ```typescript
   case 'my_effect':
     // mutate state
     break;
   ```

2. **Add optional fields** to the `Effect` interface in `types.ts` if your effect needs new parameters.

3. **Document it** in `docs/ADVENTURE_SCHEMA.md` (Effect Types) and ADVENTURE_BUILDER's Effects Reference, with every field; add it to `EFFECTS` in `client/src/components/BuildMatrix.tsx` and run `node tools/lint/schema-keys.mjs`, then `node tools/check-docs.mjs` (it fails until all of them agree with `types.ts`).

4. **Test it** in an `AdventureEngine.<feature>.test.ts` suite, and teach the soft-lock search about any new state it keeps (`tools/softlock-search.mjs`).

### Adding a New UI Component

1. Create the component in `client/src/components/`
2. Wire it into `AdventurePlayer.tsx` — read state from engine getters, call engine methods, then `bump()`
3. If it needs new engine state, add getters to `AdventureEngine`

### Adding a New Hotspot Animation

1. Add the `@keyframes` CSS to `ANIMATION_KEYFRAMES` in `GameView.tsx`
2. Add the animation name check in the hotspot rendering loop
3. Document the animation name in `docs/ADVENTURE_SCHEMA.md` under the Visual section

### Adding a New Audio Feature

1. Extend the `Setting` interface in `types.ts` (e.g., `ambient_audio` already supports `string | string[]`)
2. Handle it in `AdventurePlayer.tsx`'s audio `useEffect`
3. Ensure the Vite plugin serves the file type (add MIME mapping if needed)

---

## Events and Small Systems

### Events

`AdventureEngine.runEvents()` runs at the start of `checkGameEndConditions()`, i.e. after every player action. It evaluates each event's trigger with `evaluateConditions`, fires on a false→true edge (`eventsActive` remembers which triggers were true last time) and records `one_shot` events in `eventsFired`. Effects run through the normal `applyEffect` path, so an event can message, play sounds, set flags, show objects or end the game. Triggers that read the game clock (`time_after`, `time_before`) are also checked from `advanceClock()`, so they fire on time without a player action. `trigger_event` is still a no-op. Tests: `AdventureEngine.events.test.ts`.

### Secrets

`setting.secrets` (ADVENTURE_SCHEMA → Secrets): `runEvents()` runs the event list, then `checkSecrets()`, so a secret is found wherever events are checked (every action, clock step, zone change, close-up exit), the first time all its `when` conditions hold. The found ids are `_secrets` (in `snapshot()` as `secrets`, so saves, Undo, checkpoints and co-op carry them and `stateHash` covers them); the array is replaced, never pushed to, because the soft-lock search builds engines on a shared prototype. A find queues its `line` through `timedLine` and adds the id to `_secretsNew`, which AdventurePlayer drains with `takeFoundSecrets()` for the toast (`secretToast`, `scoreLines.ts`), the chime (the secret's `sound`, `setting.sounds.secret`, else the menu's harp run at 0.35) and `saves.recordSecrets` (`ae.secrets.<id>`: every secret ever found, read by the card's About through `secretsEverFound`). `getSecretPoints()` is the secrets' own tally; `EndScreen` shows `secretsTally()` on the win card only. No condition type reads a secret, and `softlock-search.mjs` deletes `setting.secrets` as it loads the file, so its states, reads and logic fingerprint are the same with or without them. Lint: `tools/lint/secrets.mjs` (+ the `secret` kind in `schema-keys.json`). Tests: `AdventureEngine.secrets.test.ts`, `scoreLines.test.ts`, `saves.test.ts`, `tools/test/softlock-search-secrets.test.mjs`, `tools/test/secrets-lint.test.mjs`.

### Hotspot reveal, the verb chip and conditional music

- **Hover names** (`setting.hover_names`, default on): `hotspotReveal.ts` `hoverable(engine, obj)` and `hoverName(engine, id)` (pure, tested: only a shown object, never `hover: false`, `reveal: false`, a pass-through sprite or a backdrop). `GameView` finds the thing under the mouse by delegation (`onPointerMove` on the viewport, `pointerType === 'mouse'` only), gives hoverable hotspots and sprites the lit cursor (`cursors.ts`: `svgOf(grid, art, true)` adds a one-pixel halo, `CursorSet.lit`; an item in hand keeps its picture) and moves one `[data-hover-name]` label with the pointer through a ref, without a render. Its place (`placeHoverLabel`): the usual spot beside the cursor, then flipped over or under it, then (with a sprite near, the cursor between 160 and 800) on the cursor's other side, inside the room; `chooseLabelSpot()` in `client/src/hoverLabel.ts` (tested) takes the first clear of both the subtitles and every other drawn sprite (`[data-frame][data-object-id]` in the view, not the hovered one, and the view's `hover_clear` boxes, mapped from 960x720 onto the viewport), else the first clear of the subtitles, else hides it (Follow the Water's first-room panel round 3: the tin's name lay over the machete's blade). No state, nothing in co-op.
- **Hotspot reveal** (`setting.hotspot_reveal`, default on): `engine/hotspotReveal.ts` `revealMarkers(engine)` lists one marker per visible, clickable object in the view ({id, x, y, exit, name}); it skips `pass_through` sprites, `reveal: false` objects and boxes over half the canvas, and puts a sprite's marker at its visual centre (`y - frame_height × scale / 0.75 / 2`). AdventurePlayer shows them while Tab is held (Space too, unless a close-up, dialogue, widget or cinematic is open) and for 2.6 s from the ☰ menu; GameView draws gold dots and blue exit circles. Tests: `hotspotReveal.test.ts`.
- **Verb chip**: GameView's verb label is a gold-on-dark chip keyed by the verb, so it pulses (`ae-verb-chip`) on every change.
- **Music**: `engine/music.ts` `currentMusic(engine)` returns the first `setting.music_variants` entry whose `when` holds (the game's state over the room: Halfmoon's lamp-lit cue), else the view's `music`, else `setting.music` while `setting.music_when` holds (all conditions, via `engine.conditionsHold`), else nothing; AdventurePlayer re-evaluates it on every engine change and fades between tracks. Tests: `music.test.ts`.
- **Wake pose**: the `standup` sprite-set override is dropped on any room change (`dropWakePose()`), and the stand-up only plays in the wake room, so a jump to another view never shows him lying down.

---

## Co-op and the Lobby

Up to four players share one game (plan and rules: `docs/STEAM.md` → Part 3). The code is `client/src/coop/`.

- **Host decides, guests follow.** A guest's click becomes a request (`req`) to the host. The host checks it
  (`validate.ts`: a known kind, ids that exist in the adventure, nothing a guest may not do) and sends everyone a
  numbered command (`cmd`); every game, the host's included, applies it through AdventurePlayer's own click handlers,
  so walking, voices and poses look the same everywhere. Commands are applied in order; a gap waits.
- **Same dice everywhere.** `AdventureEngine` draws every random choice from its own seeded generator (mulberry32,
  `getRandomState`/`setRandomState`), so followers pick the same `random_message` line.
- **A timed line's turn is the host's.** When a timed line is said is local (each screen's own voice), but the hero's
  `talk_facing` turn for it changes his facing, which is shared state: a guest makes that turn when the host's word for
  the line's gate comes (`lineTurns`, `hostRan`), never when it shows the line itself (the `turnToTalk` row above).
- **Drift heals itself.** Each side hashes its state (`stateHash.ts`) at rest and the guest compares hashes with the
  host's (`hash`); a mismatch asks for a snapshot (`needsync` → `sync`: the engine snapshot plus the dice state).
- **Untrusted peers.** Every message is parsed and checked (`protocol.ts`: sizes, ids, names stripped of control
  and direction characters); a guest takes commands only from its host; rates are capped; silence drops a player.
- **Who has the pick.** The host's pick carries its version (`LobbyState.pickInfo`: adventure hash, Steam's update
  time for a Workshop item, title). Each guest runs `checkHave()` (useLobby.ts): a version check for a shipped
  adventure, or for a Workshop item `workshopFetch` through the bridge (main subscribes and downloads only what the
  joined Steam lobby's host named: `steam.cjs lobbyNames`), polling until it is installed, then the version check. It
  reports `lhave` (ready, getting with a progress, failed with a code); the host keeps reports about its current pick
  only, stamped with the sender's seat, and shares them as `have`. `everyoneHasPick()` gates Begin; a guest re-sends a
  report the host's state doesn't show.
- **Cursor sets travel, cosmetically.** A `cursor` message may carry `cs`, the sender's worn cursor set; `parse()`
  keeps it only if it is a catalog id other than the default, and `CoopLayer` draws it from the receiver's own art
  at half strength. Nobody proves the sender owns it (accepted: `docs/STEAM.md` → Untrusted peers).
- **Transports.** `LoopbackTransport` (BroadcastChannel, tabs of one browser, with simulated lag) and
  `SteamTransport` (the desktop app's `window.adventureSteam`: Steam peer-to-peer messages, only between lobby
  members).
- **The lobby.** `LobbySession` (`lobby.ts`) runs on the same transport before and during games: seats, the host's
  pick, the guests' suggestions and the game on (adventure id, content hash, game number). `useLobby.ts` turns that
  into the Play page's lobby (`components/lobbyView.ts`) and starts a `CoopSession` for each game, after checking
  the adventure's hash on the guest's own copy. An accepted invite goes through `offerInvite`: with nothing to
  leave it joins at once, else `InviteCard` asks; `joinFriend` ends the game (`endGame`, App's exit), closes the
  lobby session (`lbye` while still a member), waits 400 ms for the goodbyes, then connects and seats the player.
- **Play together mid-game.** A game played alone gets `startCoop` from App.tsx when `useLobby.canHostGame` (a lobby
  this player hosts with no game on, or Steam to open one) and `coop/hostMidGame.ts` `servedCopyMatches` (the
  adventure at `/adventures/<id>/` hashes the same, as a guest would load it: no dropped package). ☰ Play together
  waits until the game is at rest (`whenSettled`: up to 2 s for no timed work at all, else at rest), then
  `useLobby.hostGame` opens a Steam lobby if needed, `choose`s and `startGame`s the adventure (`started` set to that
  game's number, so the lobby's game effect never loads it again here), and returns a host `CoopSetup` with no
  `expect`; AdventurePlayer's `setCoop` starts the `CoopSession` over the running engine (gate `off`, timing `lead`).
  App marks it a lobby game without remounting the player. Friends join as late joiners (the welcome's snapshot).
  Timed work started under `'none'` that runs once the engine leads is announced by `gate()` under an `alone/<n>`
  id no guest holds, so a guest who joined before it ran asks for the host's state (the usual heal). End co-op on
  the chip (`onEnd('left')`) ends the lobby's game and leaves the host playing alone; ☰'s exit is `leaveGame`.
- **The start gate.** A co-op game's engine is created with `{begin: false}` and nothing of the adventure runs (not
  its opening, music or clock) until the session starts it: a host given `expect` (the lobby's players, by transport
  id) sends `start` once all of them have joined, or on `startNow()`; with no one to wait for it starts at once.
  Before the start the welcome carries the untouched beginning, so a guest takes only its dice. On the start every
  game runs what its mount effects held back (`openCoopGate`: `beginGame()`, or into the prologue's view), so the
  opening plays everywhere together; cinematics are `locked` (no skip, no click-to-advance) and end by the host's
  `introdone`/`cutend` commands (host-only, `HOST_ONLY` in `protocol.ts`), a paged intro turns by `intronext`. A
  welcome with `started: true` is a late join: that player skips the opening and takes the host's state. While the
  opening plays the game isn't at rest (`openingBusyRef`), so no state check interrupts it. `PROTOCOL_VERSION` 2.
- **Shared keypad.** In co-op every key press is a command (`wkey` with the key's index; `wclear` for Clear), so the
  host orders presses from every player and every screen applies them in that order: one entry, each glyph ringed in
  its presser's colour (`KeypadWidget` `shared`). The entry lives in `AdventurePlayer` (`padRef`, UI state, not engine
  state); the last key submits on every screen at the same command (`coopKeypadPress` → `handleWidgetSubmit`), and a
  wrong entry clears at once everywhere, only its red flash being timed; the host drops a key pressed during that
  flash (four players pressing at once used to spill the extra keys into the next try). `PROTOCOL_VERSION` 3. Step away closes the
  keypad for everyone (the room waits behind an open widget, as for one player) but keeps the entry: whoever reopens
  it carries on from the same keys. Key clicks play on every screen at full volume, as if one player pressed them all
  (the owner's call: the group plays as one player at the controls).
- **What a joining player sees.** `snapshot()` leaves out what is only on screen (an open widget, dialogue or close-up)
  so Undo never reopens one; co-op sends it beside the state instead. The host's `welcome` and `sync` carry `open`
  (`AdventureEngine.openState()`: a widget's id, a dialogue's prompt, a close-up's picture) and `pad` (the shared
  keypad's entry). The joining game opens only what its own adventure has (`restoreOpen()` finds the
  `show_dialogue`/`show_closeup` effect by prompt or picture and uses this file's choices and layers; never effects
  from the wire). Before this a player who joined mid-puzzle saw no lock, and their next key meant nothing.
- **Whose action a line answers.** A command's slot and the lines it produced (`lineBy` in `AdventurePlayer`) give
  the line a small name chip in that player's colour (`data-line-by`) on the other screens; skips, Clear and the
  opening's steps leave the chip where it is.
- **Cursors that show the action.** A cursor message carries the verb, the held item and the object under the pointer
  (`obj`, from the hotspot's `data-object-id`). `RemoteCursors` draws the cursor that player sees (the verb's
  pixel-art icon or the held item's picture, ringed in their colour) and a tag in words (`cursorAction`: "Sam · Look
  at Toy chest", "Use Magnet on Floor crack"), naming only things visible on this screen. In the right third of the
  picture the tag reads to the left of the cursor, so it never runs off the screen. The words for a thing or an item
  come from `coop/labels.ts` (`displayName`), on each screen: its `name_in_line` if the author gave one, else its
  `name` as the hover name shows it (never lower-cased, so "Bartholomew" stays a name), else its id made readable
  ("toy_chest" → "Toy chest"); the wire still carries ids only. While a player's suggestion pill is up, their cursor
  tag shows only their name (`cursorTagText`), so one label says what they mean.
- **The invited seat.** Steam's invite window reports nothing back (no close, no choice), so `coop/inviteSeat.ts`
  spins the seat only while the window is likely open: until the player's first click or key back in the page (after
  800 ms), at most 60 s; then a still "Invited · waiting" seat with ✕ for up to 3 minutes. A refused window clears it
  and says so.
- **Seats freed for a player coming back.** A tab or app closed without a goodbye (a crash, a pulled cable) keeps its
  lobby seat until 15 s of silence; a full lobby first frees any seat that has missed 5 s of pings
  (`STALE_SEAT_MS`), so the same player opening a new tab takes their place instead of being told it is full.
- **Driver mode (the default) and free mode.** `PROTOCOL_VERSION` 4: the `welcome` carries `ctl {mode, driver}`
  and the host sends `control` whenever it changes. In driver mode one player's commands play (the driver, slot 0 at
  the start); the host turns another player's command into a `suggestion {id, by, cmd, x, y}` sent to everyone when it
  is one a person could suggest (`SUGGESTABLE`: click, walk, combine, examine, choose, a keypad key, an action),
  passes `validate`, and that player's last suggestion was at least 2 s ago (`SUGGEST_MS`); everything else from a
  non-driver is dropped, except the opening's steps (`OPENING`). The suggestion's point is the click's own, else the
  walk's, else the host's record of that player's last cursor. `SuggestionMarks` (CoopLayer) draws a pulsing ring in
  the suggester's colour with "Sam suggests: Look at toy chest"; the driver's screen adds Do it (it plays the command
  as the driver's own), ✕ dismisses, a newer suggestion from the same player replaces it, it fades after 8 s, and a
  room change or the same command playing clears it. A suggested keypad key glows on the key (`shared.suggested`) and
  a suggested dialogue choice carries a name tag (`DialogueOverlay suggested`). A non-driver's screen holds back a
  second click inside the 2 s itself ("One suggestion every 2 seconds") and says who drives for a click that can't be
  a suggestion. The wheel: `pass {to}` from the driver or the host (slot 0) to a seated slot; `askdrive` is relayed
  to the driver as `asks {by}` (at most every 5 s per player), shown on the chip with Give; a driver who leaves or goes
  silent gives the wheel back to the host; only the host switches the mode (switching to driver mode gives the host
  the wheel). Whenever control changes every screen says it on the chip ("You're driving", "Charlie is driving: your
  clicks are suggestions", "Everyone drives now"). Free mode: everyone's commands play, but the same intent from
  another player within 1.5 s (`ECHO_MS`), or within 6 s while the game isn't at rest, is dropped as an echo (two
  players grabbing the yo-yo at once take it once); walks and keypad keys never count as echoes. `coop.cjs --mode
  driver|free` plays a route in either mode (driver: the host passes the wheel to whoever plays the next step or key).
- **The game is named `adventure` on the wire.** `PROTOCOL_VERSION` 6 (Dec 19 2026): `hello` carries `adventure`
  (was `scenario`), and the Steam lobby data's `protocol` is `'3'` with the pick under `adventure`, so a build from
  before the rename is refused ("different versions") instead of reading no pick.
- **How the group plays (the mode picker).** The host's dock has a two-option toggle beside Begin: "One driver" (the
  default: one player at the controls, the others suggest, the wheel passes around) or "Everyone drives" (free mode).
  It is `LobbyState.mode`, sent in every `lstate` (absent reads as `'driver'`; any other value refuses the whole
  message) and set with `LobbySession.setMode()` (host only); guests see the choice read only. `useLobby` hands it to
  the game as `CoopSetup.mode`. `LOBBY_VERSION` is 2 (the mode and chat), so an older app is told it differs.
- **Lobby chat.** A guest sends `lchat {text}`; the host relays `lchatmsg {slot, name, text, at}` to everyone, its own
  lines too (`coop/chat.ts`). The host is the authority: the sender's slot comes from the transport id (a claimed slot
  is never read), the text is cleaned (line breaks to spaces; control, bidi-override and zero-width characters out, the
  same class as `cleanName`), capped at 200 characters (by code points; over 1,000 on the wire is refused), empty text
  dropped, and each player held to 5 lines per 10 s (`ChatLimiter`; the excess is dropped, and a guest's own
  `sendChat` refuses it first). A guest takes `lchatmsg` from its host only. The last 50 lines are kept in the session,
  in memory only. On the Play page, once a friend is in, `LobbyChat.tsx` shows the recent lines (each name in its seat
  colour) with an input and Send; every line is plain React text (never HTML or markdown, links not clickable).
- **In-game chat.** Over a lobby game, App.tsx mounts `coop/ChatOverlay.tsx`, fed by the same session. A new line shows
  bottom left above the co-op players chip for about 6 s and fades (shown and hidden without a fade under reduced
  motion); it never takes a click. **T** opens it (not with a modifier, nor while another field has the focus): the
  last 8 lines and an input; Enter sends and closes it, Esc or an empty Enter closes, and so does a click elsewhere. While the input
  has the focus a capture listener on window stops every key before the game's (Space and Enter skip lines, J, F, Esc,
  digits); it is registered before the AdventurePlayer's own window listeners because App.tsx renders the overlay
  first, in the same commit, and never re-adds it. With the chat closed, Enter still skips lines. A "T chat" hint
  shows for the first 6 s of a lobby game.
- **A second welcome.** A guest takes the seat from every welcome, not only the first: a session remounted (React's
  development double mount, a reconnect) sends hello, bye, hello, and when another player's hello lands in between
  the host seats it again elsewhere. Its state is taken only when the welcome is ahead of the game (`seq`). Before
  this two screens could both say "· you" for the same player.
- **When the host goes.** A lobby that ends under a player (the host closed it or their tab, or went silent) opens
  the Play page with the reason in its toast, not the bare menu, so a player dropped from a game sees why.
- **The line beside a widget** is as wide as the room left of the panel as drawn (measured; a keypad with its
  reference beside the keys is wider), so it never runs over the panel.
- **Testing.** Vitest suites per module; `tools/playthrough/coop.cjs <id> [--lag ms] [--guests N]` plays a route
  across tabs and compares hashes after every step; `tools/playthrough/lobby.cjs <id>` plays the lobby flow and
  the invites (`__lobby.inviteTo(room, name)`: alone, mid-game, hosting friends, in another lobby).

---

## Telemetry

Anonymous, cookie-free play telemetry (Jan 2027: the owner needs to see how real players play once the site is shared) goes to PostHog Cloud (US, project 860321) with no SDK. It is all in `client/src/telemetry.ts` (+ `telemetry.test.ts`):

- **Sending.** A `Telemetry` client queues whitelisted events and POSTs them to `https://us.i.posthog.com/batch/` as `{api_key, batch: [{event, properties, timestamp}]}`: every 10 s (`FLUSH_MS`) while something is queued, at once at 50 events, and with `navigator.sendBeacon` when the tab hides or the page goes (`visibilitychange`, `pagehide`). The body is JSON sent as `text/plain`, a CORS-safelisted type, so there is no preflight and `fetch` runs `no-cors` from any origin, `app://game` included; the answer is opaque (a request that went out counts as sent). The key is the project's public ingestion token (write-only). The queue holds at most 200 events (`QUEUE_MAX`), a visit sends at most 120 a minute (`RATE_PER_MIN`), and some events have a per-visit cap; a failed send is dropped, never retried, and after three failures in a row (`FAIL_LIMIT`) the client stops for the visit. Nothing in it throws into the game.
- **No identifier outlives the visit.** `distinct_id` and `$session_id` are one `crypto.randomUUID()` kept in a module variable: never a cookie, localStorage or sessionStorage, so a reload is a new visit. Every event carries `$process_person_profile: false` (no person profile) and `$geoip_disable: true` (no place looked up from the address); the project discards client IPs. Besides the event's own properties, each carries `source`, `build` (the commit's first 9 hex characters, `__AE_BUILD__` from `vite.config.ts`), `app` (`web` or `desktop`), `screen` (`phone`/`tablet`/`laptop`/`desktop` from the viewport) and `lang` (the primary language subtag); never a user agent string.
- **Who sends (`decide()`).** `telemetry=off` in the address, Do Not Track or Global Privacy Control, or the Privacy toggle (localStorage `ae.telemetry` = `off`, a preference, not an identifier) send nothing. The dev server and localhost send nothing unless the address has `telemetry=dev`. `telemetry=owner` tags the owner's own play (`source: "owner"`), `?dev` on the site `dev`. `telemetry=harness&tool=<name>` is our automation: it alone overrides Do Not Track and the toggle (a test browser of ours, not a person). Everything else is `player`.
- **Never a stranger's words.** `EVENTS` is the whitelist: each event's allowed properties and their kinds (an id matching `/^[a-z0-9_-]{1,64}$/i`, an enum, a boolean, a whole number up to 24 h in ms); anything else is dropped. An adventure is named by its id only when it is one of ours (`SHIPPED_IDS`, checked against `adventures/` by the test) and was read from where we serve it (`markServed` in `adventureJson.ts fetchAdventureJson`); a dropped package is `package` and a Workshop item `workshop`, and neither ever sends a room, death title or secret id (builders' text). Codes typed, chat, file names and titles are never sent. The one free text is the end card's optional feedback (`EndScreen.tsx FeedbackBox`): sent only on its Send click, put through `cleanPackageText` (control, bidi and zero-width characters out) and cut to 500 characters, and never shown back as HTML anywhere.
- **Events.** The menu: `visit`, `splash_done`, `menu_door {door}`, `menu_pill {pill}`, `build_tab {tab}`, `guide_open {guide}`, `workshop_browse`, `file_loaded {kind: zip|json}`, `code_entered {ok, adventure}`. A game (`GameTracker`, one per `AdventurePlayer`, observed on every render): `adventure_start {adventure, how: fresh|code|continue, coop}`, `room {adventure, room, from, ms_since_last_room, ms_since_start}`, `hint {adventure, room}`, `death {adventure, room, title_id, ms_since_start}` (`title_id`: a slug of the card's title), `undo`, `restore`, `checkpoint_restart`, `secret {adventure, secret_id}`, `score {adventure, points_total}`, `win {adventure, ms_since_start, score, max_score, secrets_found, coop}`, `quit {adventure, room, ms_since_start, how: menu|tab_hidden|closed}` (to the menu once; the tab hidden after 30 s of play, once a game; never after a win), `skip_intro`, `feedback {adventure, where, rating?, feedback_text?}`. After Undo, a restore, a checkpoint or a co-op guest taking the host's state the tracker reseeds, so the state put back is not a move. In co-op each screen sends its own (`coop: true`), never a peer's id.
- **Volume.** A visit that only looks at the menu sends about 5-10 events; a full play of a long adventure about 100-250 (most of them `room` and `score`). Check PostHog's pricing page for the current free allowance before a big campaign.
- **Reading it.** `node tools/telemetry-report.mjs` (tools/README.md) queries PostHog's HogQL API and prints the funnel, room times, deaths, hints, wins and feedback, ignoring anything that isn't from our client.

## Future Systems

### Puzzle Widgets

The `keypad` (`KeypadWidget.tsx`) and `rhythm` (`RhythmWidget.tsx`) overlays are done, opened by `open_widget`. Combination locks, toggle panels, dials and sequence puzzles are specified in ADVENTURE_SCHEMA but need their own components.

### Killer AI

An optional AI antagonist with patrol timers, noise-based detection, search behaviours and personality-driven dialogue, specified in ADVENTURE_SCHEMA → Killer AI. The `killer_is` condition returns `false`. Patrols, pursuers and sensing patrols cover the danger the live adventures need; the alternative on the roadmap is to retire the killer block from the schema in their favour.

### Older movement designs

Click-to-walk is built (see [Walking](#walking-click-to-walk)). `docs/WALKABLE_AREAS.md` (the original walking design) and `docs/SPATIAL_MOVEMENT_DESIGN.md` (a larger design: hazard zones, NPC paths, edge exits) are kept as historical notes; neither describes the engine today.

### Multiplayer

There is no multiplayer code today (an early Spring Boot WebSocket prototype was removed in the v0.1.0 tidy-up; it is in git history). The ideas it was meant for:
- **Competitive**: separate players, shared danger, racing to escape
- **Cooperative**: shared world, complementary inventory
- **Asymmetric**: one player controls the antagonist

The engine's serializable state (`snapshot()`) is what a server would synchronize.

---

*For the JSON authoring specification, see [`docs/ADVENTURE_SCHEMA.md`](docs/ADVENTURE_SCHEMA.md).*
*For how to build an adventure package, see [`ADVENTURE_BUILDER.md`](ADVENTURE_BUILDER.md).*
*For the project overview, see the [`README`](README.md).*
