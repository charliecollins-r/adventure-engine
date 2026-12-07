# Architecture

> **How the Adventure Engine turns a JSON file into a playable game**: the map of the system, for engine developers.

This page is the overview. The deep reference (every method, condition, effect, component and pipeline) is [TECHNICAL_DEEP_DIVE.md](../TECHNICAL_DEEP_DIVE.md); the JSON format is [SCENARIO_SCHEMA.md](SCENARIO_SCHEMA.md); the project overview is the [README](../README.md). Builders making an adventure never need this page.

---

## Table of Contents

- [System Overview](#system-overview)
- [Where the Code Lives](#where-the-code-lives)
- [The Engine](#the-engine)
- [A Click, End to End](#a-click-end-to-end)
- [Views and Navigation](#views-and-navigation)
- [The React Layer](#the-react-layer)
- [Assets and Packages](#assets-and-packages)
- [The Quality Tools Use the Real Engine](#the-quality-tools-use-the-real-engine)
- [Adding a Capability](#adding-a-capability)
- [Not Built Yet](#not-built-yet)

---

## System Overview

The engine is a **thick client**: everything runs in the browser and no server is needed to play.

```
scenario.json + pictures + audio  →  ScenarioEngine (TypeScript)  →  React components  →  playable game
```

| Layer | Responsibility | Side effects |
|-------|---------------|--------------|
| **Scenario package** | The whole game: views, objects, items, puzzles, lines, sprites, sounds | Static data |
| **ScenarioEngine** | Game state, conditions, effects, the game clock, patrols, meters, undo | Timers only (`delay_then`, `sequence` beats, timed lines); no DOM |
| **React components** | Draw the engine's state and turn clicks into engine calls | DOM, canvas and audio |

The rules that keep it that way:

- **The engine never calls React.** It tells the UI that something changed through one listener (`setChangeListener`), and the UI reads fresh state from getters.
- **React never mutates engine state.** Every change goes through an engine method (`interact`, `combineItems`, `navigateBack`, `selectDialogueChoice`, `submitWidget`, …).
- **The engine has no DOM access**, so it runs in Node: the Vitest suites, the validator and the soft-lock search all load it directly.
- **Everything is schema-driven.** No scenario-specific behaviour lives in the engine; a new capability is a new schema field (see [Adding a Capability](#adding-a-capability)).

The Spring Boot `server/` is an early multiplayer WebSocket prototype and is not used by the game.

---

## Where the Code Lives

| Path | What it is |
|------|------------|
| `client/src/engine/types.ts` | The schema as TypeScript types. `tools/schema-keys.json` is generated from it (`node tools/lint/schema-keys.mjs`) |
| `client/src/engine/ScenarioEngine.ts` | The state machine: one class, about 3,000 lines |
| `client/src/engine/walkable.ts` | Click-to-walk geometry: exact shortest paths on a floor polygon with holes |
| `client/src/engine/assetResolver.ts` | `resolveAsset()`, `setAssetBase()`, `registerPackage()`: every asset URL goes through it |
| `client/src/engine/lines.ts`, `wearables.ts`, `particles.ts`, `passwords.ts`, `music.ts`, `introTimeline.ts`, `hotspotReveal.ts` | Pure helpers for object lines, worn items, particles, passwords, music, the intro's timing and hotspot reveals |
| `client/src/engine/*.test.ts` | The engine's Vitest suites (`cd client && npm test`) |
| `client/src/components/` | The React UI: `ScenarioLoader` (the menu), `ScenarioPlayer` (the game), `GameView` (the picture) and the overlays |
| `client/src/packageLoader.ts` | Opens a `.zip` adventure package or a bare `scenario.json` |
| `tools/` | Validator, soft-lock search, packer, previews and the Python build kit (index: [tools/README.md](../tools/README.md)) |

---

## The Engine

`new ScenarioEngine(scenario)` indexes the objects and items, sets each object's `initial_state` and `initially_visible`, copies the flags, fills the meters and pursuers, finds the hero's poses, and runs the first phase's `on_enter` (with a `setting.prologue`, the UI calls `beginGame()` when the prologue ends).

The state it keeps falls into a few groups:

| Group | Examples |
|-------|----------|
| World | current view and view stack, flags, object states, visibility, animations, moved objects, inventory, equipped items |
| Hero | position per view, hiding pose, `set_character` override, traverse and walk-in routes |
| Words | the line being said, the line queue, voice waiters for `sequence` beats, the journal, dialogue, the speaker's portrait |
| Time and danger | the game clock, patrols, meters, cycles, pursuers, checkpoints, events fired, noise |
| Puzzles and score | widget attempts and solutions, score, password reveals |
| Presentation | close-ups, pending sounds, screen cues, camera zoom, cutscenes |

`snapshot()` captures every piece of that a player action can change as plain data and `restore()` puts it back: that is **Undo last move**, **Restart from checkpoint**, and the soft-lock search's state.

**Conditions** (26 types) gate interactions, hints, events, dialogue choices and visibility; a `when` list is an implicit AND, and `all_of` / `any_of` nest. Unknown condition types evaluate to `true`. **Effects** (44 types) change state; most are applied at once, while `delay_then`, `sequence`, `play_pose.then`, `traverse.then` and `move_object.then` run later. The full tables, with what works and what is a stub, are in [TECHNICAL_DEEP_DIVE → Condition System](../TECHNICAL_DEEP_DIVE.md#condition-system) and [Effect System](../TECHNICAL_DEEP_DIVE.md#effect-system).

**Interactions are first-match** (the first interaction for the verb whose `when` holds wins); **hints are last-match**. After every action the engine runs the events (edge-triggered, `one_shot` or repeatable) and checks the win and lose conditions.

---

## A Click, End to End

```
Player clicks an object with the hand cursor
  → ScenarioPlayer works out the action (verb, or the selected item), and whether he walks first
      (walk_area floor: getApproach(), getLookApproach(), getTalkApproach(); in_place while hiding)
  → the walk controller animates him along findPath(), then commits his position (setCharacterPosition)
  → engine.interact(objectId, verb, itemId?)
      → first matching interaction (conditions evaluated)
      → its effects applied: flags, states, items, lines queued, sounds, view changes, timers
      → events run, win/lose checked
  → the change listener fires; ScenarioPlayer re-renders from the getters
      (lines → subtitles and voices, sounds → audioBus, game over → EndScreen)
```

Lines are queued, not overwritten: a timed line waits for the one being said, and a click skips talk line by line (SCENARIO_SCHEMA → [Timed lines wait their turn](SCENARIO_SCHEMA.md#timed-lines-wait-their-turn), [Skipping talk](SCENARIO_SCHEMA.md#skipping-talk)).

---

## Views and Navigation

![View stack and coordinate system](images/view-navigation.svg)

A view is one screen: a room, or a close-up with a `back_label`. `set_view` moves forward and pushes the current view (and the hero's position) onto a stack; **Back** pops it, so leaving a close-up puts him where he stood. Authoring coordinates are **960x720**; the picture is drawn into a 16:9 **960x540** stage (`SCALE_Y = 0.75`) with `object-fit: cover`. Hotspot `position` is the top-left corner; sprite `position` is bottom-centre (the feet). Details: [TECHNICAL_DEEP_DIVE → Coordinate System](../TECHNICAL_DEEP_DIVE.md#coordinate-system).

---

## The React Layer

`App` shows `ScenarioLoader` (the splash, the two doors, the adventure grid and the Build page) until an adventure is chosen, then `ScenarioPlayer`. `ScenarioPlayer` owns the engine instance, the verb cursor (right-click cycles look → move → hand → talk; there are no verb buttons), the selected item, the walk controller, audio, subtitles and the HUD, and draws `GameView` (background, ambient light, particles, sprites, the hero, feeds) plus the overlays (close-up, dialogue, keypad, rhythm, journal, passwords, end screen). Players get the full-screen layout; `?dev` and `?framed` keep a framed one with the `DevPanel`. The full component tree: [TECHNICAL_DEEP_DIVE → The React Layer](../TECHNICAL_DEEP_DIVE.md#the-react-layer).

---

## Assets and Packages

Every asset path in a scenario is relative to its folder and goes through `resolveAsset()`. On the dev server that is `/scenarios/<id>/…` (a Vite middleware serves the repo's `scenarios/` folder); an opened `.zip` package registers blob: URLs with `registerPackage()`; `setAssetBase()` points a scenario at any other base, such as a CDN. So the same scenario plays the same from all three. Packages are made by `tools/pack-scenario.mjs` (validator-gated) and opened with **Load an adventure file** on the Play an adventure page.

---

## The Quality Tools Use the Real Engine

The validator lints the JSON statically, but the soft-lock search (`tools/softlock-search.mjs`) imports `ScenarioEngine` itself and explores every reachable state through `snapshot()`/`restore()`, so what it proves is what the player gets. The browser harness (`tools/playthrough/`) drives the real UI with Playwright and waits on `engine.isBusy()` instead of sleeps.

---

## Adding a Capability

1. Specify it in [SCENARIO_SCHEMA.md](SCENARIO_SCHEMA.md) and `types.ts`.
2. Implement it in the engine (or the component that draws it), with a Vitest suite.
3. Run `node tools/lint/schema-keys.mjs` so the validator knows the new keys.
4. Add a new effect or condition type to `EFFECTS`/`CONDITIONS` in `client/src/components/BuildMatrix.tsx`, and document it in ADVENTURE_BUILDER's reference and TECHNICAL_DEEP_DIVE.
5. `node tools/check-docs.mjs` fails until the schema doc, the builder's guide and the Build page agree with `types.ts`.

---

## Not Built Yet

- **Killer AI**: the `killer` block and the `killer_is` condition are specified (SCENARIO_SCHEMA → [Killer AI](SCENARIO_SCHEMA.md#killer-ai)); `killer_is` always returns `false`. Patrols, pursuers and sensing patrols cover the danger the live scenarios need.

  ![Killer AI state machine (designed, not implemented)](images/killer-state-machine.svg)

- **Inline puzzle widgets** (dial, combination lock, toggle panel, sequence): specified, not rendered. The `keypad` and `rhythm` overlays work.
- **`trigger_event`**: a no-op; condition-triggered events run on their own.
- **Multiplayer**: the `server/` prototype only. The engine's serializable state (`snapshot()`) is what a server would synchronize.
- **Steam Workshop publishing**: the package format works end to end; publishing does not exist yet.
