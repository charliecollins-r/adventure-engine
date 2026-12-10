# Adventure Engine

[![CI](https://github.com/charliecollins-r/adventure-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/charliecollins-r/adventure-engine/actions/workflows/ci.yml)

**Point-and-click adventures from one JSON file. No code.**

Write a `scenario.json`, drop in your paintings and sounds, and the engine plays it in the browser as a Sierra-style adventure: rooms to walk through, things to look at and pick up, puzzles, voices, cutscenes, danger and a proper ending. Every room, item, puzzle and line of dialogue lives in the JSON. The engine has no scenario-specific code.

<p align="center">
  <img src="docs/images/readme-splash.webp" width="860" alt="The Adventure Engine splash: the title in a King's Quest-style box over a painted gallery of adventures" />
</p>

```
scenario.json  +  backgrounds/  +  sprites/  +  audio/   =   a whole adventure
```

The goal is a platform for point-and-click adventures on **Steam, with Steam Workshop**: an adventure is a package (one JSON file and a folder of pictures and sounds), players subscribe to the ones they like, and builders publish their own. The docs are written so that an AI agent, handed a theme, can build a complete, finishable adventure on its own.

---

## Play the Showcase adventures

Three **Showcase adventures** ship with the engine (each card wears a small ★ Showcase badge and its `metadata.tags` as chips), each showing a different side of what a builder can make. Every one is reviewed by a seven-persona panel (Critic, Adventure Veteran, Casual Player, Builder, Art and Sound Director, AI Agent, AI Skeptic); a game is **green** when every persona calls it ready and every persona scores 9 or more. The scores live in [`reviews/`](reviews/).

<table>
  <tr>
    <td width="33%" valign="top">
      <a href="scenarios/the-harvest/"><img src="scenarios/the-harvest/covers/cover_collage.webp" alt="The Harvest cover" /></a>
      <h3>The Harvest</h3>
      <em>Snatched off a spacewalk by a living ship. Wake up, get out, get home.</em>
      <p>The flagship: a painted science-fiction horror in the King's Quest V/VI style. A playable spacewalk opening, the ship's first floor (18 hand-built screens), then "The Colony", a 180-screen vent maze with a breath meter, hunters behind the walls and a rhythm puzzle, ending at the airlock over Earth. Partly voiced, scored, full of deaths with punchlines.</p>
      <p><b>Difficulty</b> 8/10 · <b>Play time</b> 2–4 hours (Act 1) · <b>Points</b> 123<br/>
      <b>Status</b> under construction: much of Act 1 is playable, later acts are drafts.<br/>
      <b>Panel</b> 🔴 round 8, average 7.9</p>
    </td>
    <td width="33%" valign="top">
      <a href="scenarios/tilly-and-the-attic-door/"><img src="scenarios/tilly-and-the-attic-door/covers/cover.webp" alt="Tilly and the Attic Door cover" /></a>
      <h3>Tilly and the Attic Door</h3>
      <em>Grandpa's cocoa is ready, but the attic door is one of his puzzles.</em>
      <p>A one-room escape for kids. An AI agent built the playable game from a single sentence in about two minutes; a person then added the paintings and feedback. Tilly talks, rides the rocking horse, stands on the toy chest to reach the shelf, pets the cat and fishes a key out of the floor.</p>
      <p><b>Difficulty</b> 2/10 · <b>Play time</b> 5–15 min · <b>Stars</b> 26<br/>
      <b>Status</b> complete.<br/>
      <b>Panel</b> 🟢 round 12, average 8.22</p>
    </td>
    <td width="33%" valign="top">
      <a href="scenarios/blackmarsh/"><img src="scenarios/blackmarsh/covers/cover_collage.webp" alt="Blackmarsh Supermax cover" /></a>
      <h3>Blackmarsh Supermax</h3>
      <em>A classic old-school prison break, with a few twists of its own.</em>
      <p>A 1990 VGA pixel-art prison break, built by AI agents from one prompt: a cell, a yard, the showers and the chow hall, kites through the pipes, a guard with debts, a day loop and a drone in the pines. Crisp pixels at any window size; most of its 900-odd lines are voiced.</p>
      <p><b>Difficulty</b> 6/10 · <b>Play time</b> 45–90 min · <b>Points</b> 34<br/>
      <b>Status</b> art in, the last voices and poses in progress.<br/>
      <b>Panel</b> 🔴 round 8, average 7.73</p>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/readme-play-the-harvest.webp" width="32%" alt="The Harvest in play: the pilot in the Stasis Hold" />
  <img src="docs/images/readme-play-tilly.webp" width="32%" alt="Tilly and the Attic Door in play: Tilly in Grandpa's attic" />
  <img src="docs/images/readme-play-blackmarsh.webp" width="32%" alt="Blackmarsh Supermax in play: Gus on his bunk in cell D-14" />
</p>

Each scenario folder holds its design doc and the build scripts that generate its `scenario.json` (`scripts/make.py` rebuilds, checks and proves it in one command). The Harvest and Blackmarsh Supermax add a feature map for learners (`FEATURES.md`: each moment, the schema section and the script behind it); Blackmarsh Supermax also has a `walkthrough.md` generated from its winning route.

---

## Quick start

### Let your AI agent set it up

Hand this to your coding agent (Claude Code, Cursor, Copilot and the like). The copy button sits at the top right of the box.

```text
Please set up the Adventure Engine on this computer so I can play it in my browser. Work through these steps, fix what's missing as you go, and only ask me before installing system software or if something needs my password.

1. Check the tools. I need Git and Node.js 20 or newer (npm comes with Node). Run `git --version` and `node --version`. If Node is missing or older than 20, install the current LTS: on macOS with Homebrew (`brew install node`) or nvm, on Windows with `winget install OpenJS.NodeJS.LTS`, on Linux with nvm or the distro's NodeSource package. Python and ffmpeg are NOT needed just to play.

2. Get the code. Clone https://github.com/charliecollins-r/adventure-engine (the default branch, `main`, has the latest games). The repository is large (about 1 GB, mostly pictures and sound), so the clone takes a few minutes. If GitHub asks for access, the repository may be private: tell me, and I'll get access from its owner.
   - Windows only: the project uses symbolic links (client/public/scenarios points to ../../scenarios). Clone with `git clone -c core.symlinks=true ...` after turning on Developer Mode (Settings → System → For developers), or clone inside WSL. If client/public/scenarios turns out to be a small text file instead of a folder link, the games won't load: fix the link.

3. Install and start. In the `client` folder run `npm install`, then `npm run dev`. Leave the server running.

4. Check it works. Open http://localhost:5173 in a browser. I should see a splash screen with a painted gallery; a click opens "Play an adventure" and "Build your own", and the Play page shows three adventure cards. If the cards are missing or a game won't load, look at the terminal and the browser console and fix the cause (the usual one is the scenarios link in step 2).

5. Tell me how to start it again next time: open a terminal in the project's client folder and run `npm run dev`, then open http://localhost:5173.
```

### Or set it up by hand

You need Git and Node 20+.

```bash
git clone https://github.com/charliecollins-r/adventure-engine.git
cd adventure-engine/client
npm install
npm run dev          # http://localhost:5173
```

The game opens on a splash: the title in a King's Quest-style box over a painted gallery of adventures that quietly comes alive (a lighthouse beam, fireflies, candle flicker), with its own title theme, "Invitation to Adventure". Click to begin, and the title screen offers two doors and an Exit; every control answers with a sound.

<p align="center">
  <img src="docs/images/readme-doors.webp" width="860" alt="The two doors: Play an adventure and Build your own, with Exit below" />
</p>

- **Play an adventure** opens a grid of cards, one per adventure (cover, difficulty, play time, points, **Play**, **Code** and **About**); a cover can come alive on hover with a loop filmed from live play (`metadata.cover_video`; Tilly's does). **Load an adventure file** opens a package someone sent you (`.zip` or `scenario.json`), or drop it on the page.
- **Build your own** shows what the engine can make, the two ways to build (with your AI agent, or by hand), and the guides.

<p align="center">
  <img src="docs/images/readme-play-page.webp" width="860" alt="The Play an adventure page: one card per adventure, with Play, Code and About" />
</p>

<p align="center">
  <img src="docs/images/readme-build.webp" width="49%" alt="The Build your own page: generate it with your AI agent, or build it by hand" />
  <img src="docs/images/readme-build-map.webp" width="49%" alt="The Build page's capability map: kinds of game, building blocks, effects, conditions and puzzle patterns" />
</p>

### Playing

| Input | Does |
|---|---|
| Left-click | Act with the current verb: walk there, look, take, talk (there are no verb buttons) |
| Right-click | Cycle the verb: Look, Move, Hand, Talk (the cursor shows which) |
| An item, then a thing | Use the item on it (or on another item, to combine them) |
| **?** | A hint: a nudge first, the answer if you ask again |
| Hold **Tab** (or Space) | Show everything you can click |
| **J** | The journal (every line shown, key lines pinned) |
| **F** | Full screen |
| Click, Esc, Space or Enter | Skip the line being said |
| ☰ | Your score, full screen, tips on or off, show what you can click, the journal, **Enter a code**, the codes you have reached, and **Menu** to leave |
| After a death | **Undo** the last move, restart from the last checkpoint, or start again |

Each game shows you a **password** at its milestones. Type it under **Code** on the adventure's card, or **Enter a code** in the ☰ menu, to start a fresh game from there.

### URL parameters

| Parameter | Does |
|---|---|
| `?play=<id>` | Start an adventure straight away (`the-harvest`, `tilly-and-the-attic-door`, `blackmarsh`) |
| `?view=<view-id>` | With `?play`, start in that view |
| `?skipIntro` | Skip the intro cinematic |
| `?dev` | Framed layout with the developer panel: jump to any view, inspect objects and sprites, run `setting.dev_skip` shortcuts |
| `?framed` | The framed layout without the panel (no full screen) |
| `?noPatrols` | Turn patrols off (used by the browser test suites) |
| `?debug` | Outline every hotspot without the developer panel |
| `?menu` | Open the menu without the splash |
| `?docs=<guide>` | Read a guide in the app: `builder`, `schema`, `art`, `hotspots`, `agent`, `tools` |
| `/editor.html` | The visual editor (a separate page, not a parameter) |

---

## Build your own

There are two routes, and both end in the same kind of folder. The in-app **Build your own** page shows both, with a capability map of every building block, effect and condition, and a ready-made agent brief with a Copy button.

**1. Generate it with your AI agent.** Point a coding agent at this repository and the agent guide, [`.claude/skills/scenario-builder/SKILL.md`](.claude/skills/scenario-builder/SKILL.md). It interviews you about the idea, plans the rooms and puzzles, builds a playable scenario with stand-in art and sound, proves it can be finished, then hands you a runbook of picture prompts (for Gemini or any image tool) and voice lines. Tilly and Blackmarsh Supermax were made this way.

**2. Build it by hand.** Start from a scaffold and edit the JSON (the builder's guide walks you through it):

```bash
node tools/new-scenario.mjs my-adventure --title "My Adventure"   # a one-room adventure that validates and can be won
node tools/validate-scenario.mjs scenarios/my-adventure/scenario.json
node tools/softlock-search.mjs scenarios/my-adventure/scenario.json --goal win
```

`--template showcase` scaffolds a generator script (`build_scenario.py` on the shared Python kit) with stand-in art, sound and a runbook, the way the showcases are built.

A scenario is a folder:

```
scenarios/my-adventure/
  scenario.json      the whole game: views, objects, items, puzzles, dialogue, sounds, endings
  backgrounds/       painted rooms (any resolution; 16:9 recommended)
  sprites/           the hero's and other characters' sprite sheets, animated props
  items/             inventory icons
  closeups/          detail pictures
  audio/             room beds, music, effects, voice clips
  design.md          story, puzzle chain, art prompts (optional)
```

Add its id to [`scenarios/manifest.json`](scenarios/manifest.json) and it appears on the Play an adventure page. A scenario with no art yet is still playable: each object is drawn as a labelled box until the painting arrives.

A taste of the JSON: one interaction from Tilly's attic (a verb, the conditions, the effects):

```json
{
  "verb": "hand",
  "when": [{ "type": "object_state", "object": "rocking_horse", "state": "has_yoyo" }],
  "then": [
    { "type": "message", "text": "I unhook my yo-yo from Pepper's ear. Sorry, Pepper.",
      "voice": "audio/voice/rocking_horse_2.mp3" },
    { "type": "add_item", "item": "yoyo" },
    { "type": "set_state", "object": "rocking_horse", "state": "no_yoyo" },
    { "type": "hide_object", "object": "yoyo_on_horse" },
    { "type": "add_score", "points": 2, "id": "yoyo" }
  ]
}
```

### Packaging and sharing

An adventure package is one `.zip`: the scenario, every file it uses, its design doc and credits. The game opens it in the browser and plays it from memory; this is the format Steam Workshop items will use.

```bash
node tools/pack-scenario.mjs scenarios/my-adventure          # → packages/my-adventure.zip (validator-gated, PNGs shrunk losslessly)
node tools/check-package-in-browser.cjs packages/my-adventure.zip   # plays it from the package alone (dev server running)
```

Options such as `--compact-audio` and `--budget <MB>` can live in the scenario's `pack.json`. Full details: [ADVENTURE_BUILDER.md](ADVENTURE_BUILDER.md) → Packaging and Sharing.

### Guides

The builder's and agents' guides can also be read inside the app: `?docs=builder`, `schema`, `art`, `hotspots`, `agent` and `tools`.

| Guide | For | What it covers |
|---|---|---|
| [**ADVENTURE_BUILDER.md**](ADVENTURE_BUILDER.md) | Builders | The builder's guide: package structure, coordinates, every feature with examples, packaging and sharing, building a big scenario from scripts |
| [**docs/SCENARIO_SCHEMA.md**](docs/SCENARIO_SCHEMA.md) | Builders and agents | The complete JSON reference: every field, condition and effect, and 30 puzzle design patterns |
| [**docs/ART_GUIDE.md**](docs/ART_GUIDE.md) | Builders and agents | Making matching art: prompt templates, chroma key, sizing, placing sprites, editing a painting with masks, floor masks, pixel-art games |
| [**docs/HOTSPOT_POSITIONING_GUIDE.md**](docs/HOTSPOT_POSITIONING_GUIDE.md) | Builders | Converting image pixels to hotspot coordinates, with worked examples |
| [**docs/WALKABLE_AREAS.md**](docs/WALKABLE_AREAS.md) | Builders | Click-to-walk: floor outlines, routing, stand points, arrival spots, depth scaling |
| [**.claude/skills/scenario-builder/SKILL.md**](.claude/skills/scenario-builder/SKILL.md) | AI agents | The agent guide: ground rules, a fast path to a one-room adventure, the showcase recipe, writing, sound and voices, proving it, the review panel. A reference package ships with it: [`examples/snowbound-observatory/`](.claude/skills/scenario-builder/examples/snowbound-observatory/) |
| [**tools/README.md**](tools/README.md) | Builders and agents | Every tool with its usual command |
| [**TECHNICAL_DEEP_DIVE.md**](TECHNICAL_DEEP_DIVE.md) | Engine developers | Engine internals: the ScenarioEngine, components, rendering pipeline |
| [**docs/ARCHITECTURE.md**](docs/ARCHITECTURE.md) | Engine developers | Architecture and data flow |
| [**CLAUDE.md**](CLAUDE.md) | AI agents working on the engine | Project context, conventions, current state and gotchas |
| [**docs/STEAM_WORKSHOP.md**](docs/STEAM_WORKSHOP.md) | Builders and engine developers | The Steam Workshop plan: a package as a Workshop item, tags, the publish gate, the desktop wrapper, milestones |
| [**docs/HISTORY.md**](docs/HISTORY.md) | Anyone curious | The build log, newest first |

---

## What the engine can do

Everything below is a documented schema feature: a builder turns it on in JSON. The schema has 43 effects (42 working) and 23 conditions (22 working), plus `all_of`/`any_of`.

**Walking and rooms.** Click-to-walk on floors traced from floor masks, with exact shortest paths around obstacles, perspective scaling, arrival by the door you came through, paced walk cycles with footsteps per floor, look and talk ranges that walk the hero up to a small detail or a person first, and `traverse` paths (with `from_here`, he walks there from wherever he stands). Close-ups the player can click into, live security-camera feeds and monitors that warm up (`view.cctv`, `object.screen_feed`), a painted foreground in front of the sprites, ambient lighting that pulses and flickers and changes with the story, a camera that pushes in on a moment.

**Characters and voices.** Sierra-style sprite sheets for the hero and everyone else, with shadows, idle loops, poses (`play_pose`), hiding poses, glows, ropes and things the hero wears. Every line can carry a voice clip; the hero's mouth moves while he speaks (talk sheets, mouth points or small mouth patches over the frame), speakers get portraits, radio, helmet-mic and telepathic lines get their own look, subtitles keep out of the hero's way, talk can be skipped line by line, and a **journal** keeps every line shown, with key lines pinned.

**Story.** Branching dialogue with conditional choices, cutscenes mid-game (`play_cutscene`), a playable prologue, an animated intro cinematic, staged wake-ups, beats that wait for each other's voices (`sequence`), condition- and clock-triggered events, scores, and end cards with the ending's picture, parts chosen by what the player did, and confetti.

**Puzzles.** Item use and multi-step combinations, object states, flags, keypads with text, glyph or coloured keys (with a reference picture once the clue is known), a rhythm widget, hints that grow more specific with each press, and a smart one-click mode for young players.

**Danger.** Patrols that sweep rooms on a game clock (you hear them coming and hide or leave), pursuers that hunt from behind walls, meters such as breath with costs, refills and warnings, cycles such as breathing ducts and camera sweeps, hiding spots, fair deaths with **Undo**, and checkpoints that restart a zone, not the game.

**Passwords.** SNES-style codes (`setting.passwords`) for each milestone: revealed when the player reaches it, typed on the card or in the ☰ menu to start a fresh game there.

**Look and sound.** Painterly or crisp pixel art (`setting.pixel_art` keeps hard pixels at any window size), ambient particles (`view.particles`: shooting stars, twinkles on a painting's own stars, drifting motes, sparks), full-screen play with a minimal HUD, room beds and music that fade between rooms, and sound cues on any effect.

**Sharing.** One `.zip` per adventure that plays anywhere the engine runs: from the repository, a CDN or a file dropped on the page.

---

## Tools

The builder's tools live in [`tools/`](tools/README.md), which lists every tool with its usual command. The main ones:

- **Visual editor** (`http://localhost:5173/editor.html`): drag and resize hotspots, place sprites, tune shadows, draw walkable floors with the hero previewed under the mouse, and save floors back into `scenario.json`.
- **Validator** (`tools/validate-scenario.mjs`): catches what parses fine but breaks play, such as unknown ids, missing files, off-screen pickups, voices recorded for other words and sprites lit unlike their room; `--showcase` adds the showcase bar.
- **Soft-lock search** (`tools/softlock-search.mjs`): explores every reachable game state with the real engine and proves the game can always still be won; `--milestones` proves a big game segment by segment, `--hint-trail` checks the hints along the shortest win.
- **Puzzle graph** (`tools/puzzle-graph.mjs`): the puzzle chain back from the win, as a Mermaid chart.
- **Hotspot preview** (`tools/preview-hotspots.mjs`): a room or a raw new painting with every hotspot, sprite anchor and floor drawn on; `--check` proves a floor.
- **Pixel-art and docs checks** (`tools/check-pixel-art.py`, `tools/check-docs.mjs`).
- **Playthrough harness** (`tools/playthrough/`): plays a scenario's winning route in a real browser with a screenshot per step, photographs every room in every state, checks footsteps against walk frames, and tests the menu.
- **Packager** (`tools/pack-scenario.mjs`) and **package check** (`tools/check-package-in-browser.cjs`).
- **Sound from code**: `tools/chiptune.py` renders music written as JSON with AdLib-style FM voices; `tools/sfx.py` makes stand-in effects and room beds.
- **advkit** (`tools/advkit/`): a tested Python kit for scenario build scripts: JSON helpers, sprite keying and edits, pixel grids, floor masks, voices and loudness, covers drawn as played (with `tools/cover-video.mjs` for their hover loops), and the owner's runbook.

<p align="center">
  <img src="docs/images/editor-floor.webp" width="760" alt="The visual editor: hotspots, sprites and the Floor tab over The Harvest's Feeding Station" />
</p>

### Checks and tests

```bash
cd client && npx tsc -b              # type check (plain `tsc --noEmit` checks nothing: project references)
cd client && npm test                # engine and client unit tests (Vitest)
node --test tools/test/*.test.mjs    # soft-lock search, validator lints, docs checks
python3 -m pytest tools/advkit       # advkit tests
node tools/check-docs.mjs            # the docs haven't drifted from the schema
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs these, the validator on all three showcases and the production build on every push and pull request. To contribute, see [`CONTRIBUTING.md`](CONTRIBUTING.md): branches, pull requests into `main` and the commit format.

Each showcase rebuilds, checks and proves itself with one command, for example `python3 scenarios/blackmarsh/scripts/make.py all` (each `scripts/README.md` lists what every script reads and writes).

---

## How it works

The engine is a thick client. A pure TypeScript state machine, `ScenarioEngine`, loads the JSON, holds all game state, evaluates conditions and applies effects; React components draw the rooms, sprites and overlays. Every asset URL goes through one resolver, so a scenario plays the same from `/scenarios/<id>/`, a CDN or a dropped package. Gameplay needs no server.

| Layer | Technology |
|---|---|
| Engine | TypeScript `ScenarioEngine` (`client/src/engine/`): no rendering, no side effects |
| Rendering | React 19 components and CSS over painted backgrounds; canvases for ambient lighting and particles |
| Build | Vite 6, TypeScript 5.7, Vitest |
| Packages | `fflate` unzips adventure packages in the browser |
| In-app guides | `marked` renders the Markdown guides |
| Build scripts | Node 20+ tools and Python 3 (Pillow, NumPy, OpenCV, ffmpeg) for art and sound pipelines; Playwright for the browser suites |

Art in the showcases is painted with Google Gemini (paintings, sprite sheets, icons; Nano Banana for edits) from the agents' prompts and processed by scripts; voices (Eleven v4) and some effects come from ElevenLabs.

---

## Repository layout

```
client/                 the game: React + TypeScript (Vite)
  src/engine/           ScenarioEngine, types matching the schema, walking geometry, passwords, tests
  src/components/       the player, game view, sprites, overlays, menus, journal, dev panel
  public/editor.html    the visual editor
  public/menu/          menu paintings, title theme and UI sounds
scenarios/              the playable adventures (listed in manifest.json)
  the-harvest/          the flagship
  tilly-and-the-attic-door/
  blackmarsh/           Blackmarsh Supermax
tools/                  validator, soft-lock search, packager, preview, playthrough harness, advkit, sound tools
docs/                   schema reference, art guide, hotspot and walking guides, architecture, build log
.claude/skills/         the agent guide (scenario-builder) and the review-dashboard skill
reviews/                the seven-persona review panel's scores, saved as data
ADVENTURE_BUILDER.md    the builder's guide
TECHNICAL_DEEP_DIVE.md  engine internals
CLAUDE.md               project bible for AI agents
CONTRIBUTING.md         how to run the checks, branches and pull requests, the commit format
```

---

## Roadmap

- [x] One JSON schema for a whole adventure: 42 working effects, 22 working conditions, 30 puzzle patterns
- [x] Walking, voices and lip movement, cutscenes, dialogue, keypads, patrols, pursuers, meters, checkpoints, the journal, passwords
- [x] Validator and exhaustive soft-lock search; the playthrough harness and review panel
- [x] An agent guide good enough for a fresh agent to build a winnable adventure from one sentence
- [x] Adventure packages that play from a single `.zip`
- [x] Three showcase adventures; Tilly is green on the review panel
- [ ] The Harvest and Blackmarsh Supermax to green; The Harvest built entirely on engine features ([`ENGINE_PURITY_PLAN.md`](scenarios/the-harvest/ENGINE_PURITY_PLAN.md)), then its later acts
- [ ] More puzzle widgets (dials, combination locks, toggles, sequences)
- [ ] An antagonist AI (`killer_is` is specified but not built), or retiring it in favour of patrols and pursuers
- [ ] Desktop build for Steam, and Steam Workshop publishing and subscribing (the plan: [docs/STEAM_WORKSHOP.md](docs/STEAM_WORKSHOP.md))
- [ ] A tooling server (validation, editor API, save sync)

---

## Attribution

### Voices and AI-generated sound

[![Voices by ElevenLabs](https://img.shields.io/badge/voices%20by-ElevenLabs-black)](https://elevenlabs.io)

Voices and several sound effects were generated with **[ElevenLabs](https://elevenlabs.io)**.

- **The Harvest**: narration in the voice "Silas – Weathered Villain", the pilot in "Brian – Deep, Resonant and Comforting", the Mission Control radio voice "Emily E. – Operator", the Keth-Vari in a voice designed for the game, and several intro and death sound effects. Some were made on ElevenLabs' free plan, which requires attribution and allows non-commercial use only; a paid plan is needed before any commercial release. The game shows "Voices and sound effects by ElevenLabs (elevenlabs.io)" on The Harvest's card (`metadata.credits`). File-by-file lists: `scenarios/the-harvest/intro/audio/CREDITS.md` and `scenarios/the-harvest/audio/CREDITS.md`.
- **Tilly and the Attic Door**: Tilly's voice "Aspyn", recorded on a paid plan.
- **Blackmarsh Supermax** (`blackmarsh`): Gus in "Jerry B.", Preacher in "Brother Wayne Hudson", and from the ElevenLabs library Dunleavy in "Rory", Kroll in "Admiral Action" and Shoes in "Nate", recorded on a paid plan.

### Audio

- **Item pickup chime** (`item_pickup.wav`): [Synth glockenspiel bell item money gold coin pick up.wav](https://freesound.org/s/531175/) by ryusa — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Door open/close** (`door_open_close.mp3`, trimmed and mastered from the original `.wav`): [door_open_close](https://freesound.org/s/156507/) by primeval_polypod — License: [Attribution NonCommercial 3.0](https://creativecommons.org/licenses/by-nc/3.0/)
- **Lab ambience** (`ambient_lab.mp3`): [Sci-fi Laboratory Ambience](https://freesound.org/s/212025/) by qubodup — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pilot's helmet radio** (`intro/audio/radio_rock.mp3`, `radio_rock_out.mp3`): [rock music loop](https://freesound.org/s/470766/) by Prime45 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **The helmet radio tuning in and scrambling** (in `radio_rock.mp3` and `radio_rock_out.mp3`): [FM radio tuning](https://freesound.org/s/269702/) by MrAuralization — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pod crash before the wake-up** (`intro/audio/v2/crash.mp3`): [custom_metal_crash_with_glass_debris_03022026](https://freesound.org/s/847085/) by Artninja — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Industrial ventilation** (`ambient_industrial.wav`, and the loop `ambient_industrial.mp3` made from it): Large ventilation system by kevp888 — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The Harvest's metal footsteps** (`audio/steps/metal_step_1..4.mp3`; also the source of `noise_clang.mp3`, `alarm.mp3` and `curator_steps.mp3`): [Metal Steps](https://freesound.org/s/208101/) by Phil25 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Ship drone and Feeding Station beds** (`ambient_ship_drone.mp3`, `ambient_feeding.mp3`): synthesised for this project (`scenarios/the-harvest/scripts/make_room_beds.py`) — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/). They replace an earlier bed with no licence found, which has been deleted.
- **Stargazer ambient** (`ambient_vastness.wav`): Stargazer remix of Tim Kahn's freesound #702910 by Timbre — License: [Attribution NonCommercial 4.0](https://creativecommons.org/licenses/by-nc/4.0/); also the intro's ambient bed (`intro/audio/bed_stargazer.mp3`, looped and level-matched)
- **The win applause in Tilly and Blackmarsh Supermax** (`audio/win_applause.mp3` in each: under Blackmarsh's win sting by its `scripts/make_win_applause.py`, under Tilly's win music, the owner's "The Secret Round Door", by its `scripts/make_music.py`): [SW_DHBP_Applause_3](https://freesound.org/s/33564/) by jppi_Stu — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The Harvest's footsteps in the Gut** (`scenarios/the-harvest/audio/steps/soft_step_1..6.mp3`): [Rug Doll Footsteps](https://freesound.org/s/757485/) by IENBA — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Blackmarsh Supermax's night coughs** (`scenarios/blackmarsh/audio/ambient_cell_night.mp3`): [Cough (3)](https://freesound.org/s/151217/) by OwlStorm — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Blackmarsh Supermax's yard fence** (`scenarios/blackmarsh/audio/ambient_yard.mp3`): [shaking chain link fence vibration](https://freesound.org/s/571421/) by FartMuffin — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)

Synthesised stand-ins (music from `tools/chiptune.py`, effects and beds from `tools/sfx.py` and the scenarios' own scripts) are made for this project. Each scenario's `audio/CREDITS.md` lists every file.

---

## License

No license. Copyright © 2026 Charlie Collins, all rights reserved.

The source is public so people can read it, learn from it and get ideas for their own projects. That doesn't grant permission to copy, modify, redistribute or reuse the code, art, voices or music. The third-party sounds listed under Attribution keep their own licenses.
