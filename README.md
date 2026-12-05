# Adventure Engine

**Point-and-click adventures from one JSON file. No code.**

Write a `scenario.json`, drop in your paintings and sounds, and the engine plays it in the browser as a Sierra-style adventure: rooms to walk through, things to look at and pick up, puzzles, voices, cutscenes, danger and a landed ending. Every room, item, puzzle and line of dialogue lives in the JSON. The engine has no scenario-specific code.

<p align="center">
  <img src="docs/images/readme-menu-title.webp" width="860" alt="The Adventure Engine title screen: Play an adventure, or Build your own" />
</p>

```
scenario.json  +  images/  +  audio/   =   a whole adventure
```

---

## Play the showcase adventures

Three adventures ship with the engine. Each one shows a different side of what a builder can make.

<table>
  <tr>
    <td width="33%" valign="top">
      <a href="scenarios/the-harvest/"><img src="scenarios/the-harvest/covers/cover_collage.webp" alt="The Harvest cover" /></a>
      <h3>The Harvest</h3>
      <em>Snatched off a spacewalk by a living ship. Wake up, get out, get home.</em>
      <p>The showcase: a painted science-fiction adventure in the King's Quest V/VI style. A playable spacewalk opening and the ship's first floor (20 hand-built screens), then a 180-screen vent maze with a breath meter, hunters behind the walls and a rhythm puzzle. Voiced, scored, full of deaths with punchlines.</p>
      <p><b>Difficulty</b> 8/10 · <b>Play time</b> 2–4 hours (Act 1) · <b>Points</b> 123<br/><b>Status</b> under construction: much of Act 1 is playable, more acts are planned.</p>
    </td>
    <td width="33%" valign="top">
      <a href="scenarios/tilly-and-the-attic-door/"><img src="scenarios/tilly-and-the-attic-door/covers/cover.webp" alt="Tilly and the Attic Door cover" /></a>
      <h3>Tilly and the Attic Door</h3>
      <em>Grandpa's cocoa is ready, but the attic door is one of his puzzles.</em>
      <p>A one-room escape for kids. An AI agent built the playable game from a single sentence in about two minutes; a person then added Gemini paintings and feedback. Tilly talks, rides the rocking horse, climbs the armchair and fishes a key out of the floor.</p>
      <p><b>Difficulty</b> 2/10 · <b>Play time</b> 5–15 min · <b>Stars</b> 20</p>
    </td>
    <td width="33%" valign="top">
      <a href="scenarios/isolation/"><img src="scenarios/isolation/covers/cover_collage.webp" alt="Isolation cover" /></a>
      <h3>Isolation</h3>
      <em>A classic old-school prison break. Sixty days. One way out.</em>
      <p>A 1990 VGA pixel-art prison break, built by an AI agent from one prompt: a cell, a yard, the showers and the chow hall, kites through the pipes, a guard with debts and a drone in the pines. Crisp pixels at any window size.</p>
      <p><b>Difficulty</b> 6/10 · <b>Play time</b> 45–90 min · <b>Points</b> 34</p>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/readme-play-the-harvest.webp" width="32%" alt="The Harvest: the Stasis Hold" />
  <img src="docs/images/readme-play-tilly.webp" width="32%" alt="Tilly and the Attic Door: Grandpa's attic" />
  <img src="docs/images/readme-play-isolation.webp" width="32%" alt="Isolation: cell D-14" />
</p>

Each scenario folder holds its design doc, and The Harvest and Isolation add a feature map for learners (`FEATURES.md`: each moment, the schema section and the script behind it) and a walkthrough.

---

## Quick start

You need Node 20+.

```bash
git clone <this repository>
cd client
npm install
npm run dev          # http://localhost:5173
```

The game opens on a splash (the title in a talk box over a painted gallery of adventures, with its own title theme, "Invitation to Adventure"; click to begin), then the title screen has two doors and an Exit. Every control answers with a sound: a soft tick on hover or keyboard focus, a harp pluck when you choose, a whoosh as a door opens:

- **Play an adventure** opens the Play an adventure page: one card per adventure (cover, difficulty, play time, points, **Play** and **About**); hover a card and its cover comes alive, filmed from live play. You can also open an adventure package someone sent you (`.zip` or `scenario.json`) with **Load an adventure file**, or drop it on the page.
- **Build your own** shows what the engine can make, the two ways to build (with your AI agent, or by hand), and the guides.

Playing: **right-click** cycles the verb (Look, Move, Hand, Talk) and the cursor shows which one is active. Click an item in the Items strip, then something in the room, to use it; click it on another item to combine them. **?** gives a hint (a nudge first, the answer if you ask again), hold **Tab** to see everything you can click, **J** opens the journal, **F** toggles full screen.

<p align="center">
  <img src="docs/images/readme-menu-community.webp" width="860" alt="The Community page: one card per adventure" />
</p>

Useful URL parameters: `?play=<id>` starts an adventure straight away, `?dev` shows the framed layout with the developer panel (jump to any view, inspect objects and sprites, test shortcuts), `?docs=builder` (or `schema`, `art`, `hotspots`) opens a guide in the app's own reader.

---

## Build your own

There are two routes, and both end in the same kind of folder.

**1. Generate it with your AI agent.** Point a coding agent (Claude Code or similar) at this repository and the agent guide, [`.claude/skills/scenario-builder/SKILL.md`](.claude/skills/scenario-builder/SKILL.md). It interviews you about the idea, plans the rooms and puzzles, builds a playable scenario with stand-in art and sound, proves it can be finished, then walks you through each picture prompt (Gemini or any image tool) and the voices. The Build page has a ready-made brief with a Copy button. Tilly and Isolation were made this way.

**2. Build it by hand.** Start from a scaffold and edit the JSON:

```bash
node tools/new-scenario.mjs my-adventure --title "My Adventure"   # a one-room adventure that validates and can be won
node tools/validate-scenario.mjs scenarios/my-adventure/scenario.json
node tools/softlock-search.mjs scenarios/my-adventure/scenario.json --goal win
```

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

### Guides

| Guide | For | What it covers |
|---|---|---|
| [**ADVENTURE_BUILDER.md**](ADVENTURE_BUILDER.md) | Builders | The builder's guide: package structure, coordinates, every feature with examples, packaging and sharing, building a big scenario from scripts |
| [**docs/SCENARIO_SCHEMA.md**](docs/SCENARIO_SCHEMA.md) | Builders and agents | The complete JSON reference: every field, condition and effect, and 30 puzzle design patterns |
| [**docs/ART_GUIDE.md**](docs/ART_GUIDE.md) | Builders and agents | Making matching art: prompt templates, chroma key, sizing, placing sprites, editing a painting with masks, pixel-art games |
| [**docs/HOTSPOT_POSITIONING_GUIDE.md**](docs/HOTSPOT_POSITIONING_GUIDE.md) | Builders | Converting image pixels to hotspot coordinates, with worked examples |
| [**docs/WALKABLE_AREAS.md**](docs/WALKABLE_AREAS.md) | Builders | Click-to-walk: floor outlines, routing, stand points, arrival spots, depth scaling |
| [**.claude/skills/scenario-builder/SKILL.md**](.claude/skills/scenario-builder/SKILL.md) | AI agents | The agent guide: ground rules, a fast path to a one-room adventure, the showcase recipe, writing, sound and voices, the review panel. A reference package ships with it: [`examples/snowbound-observatory/`](.claude/skills/scenario-builder/examples/snowbound-observatory/) |
| [**TECHNICAL_DEEP_DIVE.md**](TECHNICAL_DEEP_DIVE.md) | Engine developers | Engine internals: the ScenarioEngine, components, rendering pipeline |
| [**docs/ARCHITECTURE.md**](docs/ARCHITECTURE.md) | Engine developers | Architecture and data flow |
| [**CLAUDE.md**](CLAUDE.md) | AI agents working on the engine | Project context, conventions and the full change history |

---

## What the engine can do

Everything below is a documented schema feature: a builder turns it on in JSON.

**Walking and rooms.** Click-to-walk on painted floor outlines with exact shortest paths around obstacles, perspective scaling, arrival by the door you came through, paced walk cycles with footsteps per floor. Close-ups the player can click into, live security-camera feeds of other rooms, ambient lighting that pulses and flickers, lighting that changes with the story, a camera that can push in on a moment.

**Characters and voices.** Sierra-style sprite sheets for the hero and everyone else, with shadows and idle loops. Every line can carry a voice clip; the hero's mouth moves with the voice (mouth points, talk sheets or small mouth patches over the frame), talking-head portraits beside a speaker's lines, radio, helmet-mic and telepathic voice filters, subtitles that keep out of the hero's way, and a **journal** of every line shown, with key lines pinned.

**Story.** Branching dialogue with conditional choices, cutscenes mid-game (`play_cutscene`), a playable prologue with its own tips, an animated intro cinematic, staged wake-ups, condition- and clock-triggered events, scores, and win screens with the ending's picture and confetti.

**Puzzles.** Item use and multi-step combinations, object states, flags, keypads with text, glyph or coloured keys (with a reference picture once the clue is known), a rhythm widget, hints that grow more specific with each press, a smart one-click mode for young players.

**Danger.** Patrols that sweep rooms on a game clock (you hear them coming and hide or leave), pursuers that hunt from behind walls, meters such as breath with costs, refills and warnings, cycles such as breathing ducts and camera sweeps, hiding spots, fair deaths with **Undo**, and checkpoints that restart a zone, not the game.

**Look and sound.** Painterly or crisp pixel art (`setting.pixel_art` keeps hard pixels at any window size), full-screen play with a minimal HUD, room beds and music that fade between rooms, sound cues on any effect.

**Sharing.** An adventure package is one `.zip` (`tools/pack-scenario.mjs`) that the game opens in the browser and plays from memory. This is the format Steam Workshop items will use.

---

## Tools

Builders' tools live in [`tools/`](tools/README.md) (every tool with its usual command), plus the visual editor in the app:

- **Visual editor** (`http://localhost:5173/editor.html`): drag and resize hotspots, place sprites, tune shadows, draw walkable floors with the player previewed under the mouse, and save floors back into `scenario.json`.
- **Validator** (`tools/validate-scenario.mjs`): catches what parses fine but breaks play, such as unknown ids, missing files and off-screen pickups.
- **Soft-lock search** (`tools/softlock-search.mjs`): explores every reachable game state with the real engine and proves the game can always still be won.
- **Puzzle graph** (`tools/puzzle-graph.mjs`): the puzzle chain back from the win, as a Mermaid chart.
- **Hotspot preview** (`tools/preview-hotspots.mjs`): a room or a raw new painting with every hotspot, sprite anchor and floor drawn on.
- **Playthrough harness** (`tools/playthrough/`): plays a scenario's winning route in a real browser with a screenshot per step, photographs every room in every state and writes the walkthrough.
- **Packager** (`tools/pack-scenario.mjs`) and **package check** (`tools/check-package-in-browser.cjs`).
- **Sound from code**: `tools/chiptune.py` renders music written as JSON with AdLib-style FM voices; `tools/sfx.py` makes stand-in effects and room beds.
- **advkit** (`tools/advkit/`): a tested Python kit for scenario build scripts (JSON helpers, sprite keying, aligning and pixel grids, covers drawn as played, with `tools/cover-video.mjs` for their hover loops).

<p align="center">
  <img src="docs/images/screenshot-editor-overview.png" width="760" alt="The visual editor: hotspots and sprites over a Harvest room" />
</p>

### Tests

```bash
cd client && npx tsc -b          # type check
cd client && npm test            # engine unit tests (Vitest)
node --test tools/test/softlock-search.test.mjs          # soft-lock search tests
python3 -m pytest tools/advkit   # advkit tests
```

The showcase scenarios rebuild and prove themselves with one command each, for example `python3 scenarios/isolation/scripts/make.py all` (see each `scripts/README.md`).

---

## How it works

The engine is a thick client. A pure TypeScript state machine, `ScenarioEngine`, loads the JSON, holds all game state, evaluates conditions and applies effects; React components draw the rooms, sprites and overlays. Gameplay needs no server.

| Layer | Technology |
|---|---|
| Engine | TypeScript `ScenarioEngine` (`client/src/engine/`): no rendering, no side effects |
| Rendering | React 19 components and CSS over painted backgrounds; a canvas for ambient lighting |
| Build | Vite 6, TypeScript 5.7, Vitest |
| Packages | `fflate` unzips adventure packages in the browser |
| Build scripts | Node tools and Python 3 (Pillow, NumPy, ffmpeg) for art and sound pipelines |
| Server | `server/` is an early Spring Boot 3 / Java 21 stub (WebSocket game sessions from the project's multiplayer beginnings). The game does not use it; it is kept as the starting point for a future tooling server (validation, save sync) |

Art in the showcases is made with Google Gemini (paintings, sprite sheets, icons) and processed by scripts; voices and some effects with ElevenLabs. `phaser` is listed in the client's dependencies but not used.

---

## Repository layout

```
client/                 the game: React + TypeScript (Vite)
  src/engine/           ScenarioEngine, types matching the schema, walking geometry, tests
  src/components/       ScenarioPlayer, GameView, sprites, overlays, menus, the journal, the dev panel
  public/editor.html    the visual editor
scenarios/              the playable adventures (listed in manifest.json)
  the-harvest/          the showcase
  tilly-and-the-attic-door/
  isolation/
tools/                  validator, soft-lock search, packager, preview, playthrough harness, advkit, sound tools
docs/                   schema reference, art guide, hotspot and walking guides, architecture
.claude/skills/         the agent guide (scenario-builder) and the review-dashboard skill
reviews/                the six-persona review panel's scores, saved as data
archive/                early scenario designs, kept for reference (not maintained)
server/                 Spring Boot stub, unused by the game
ADVENTURE_BUILDER.md    the builder's guide
TECHNICAL_DEEP_DIVE.md  engine internals
CLAUDE.md               project bible for AI agents
```

Fourteen early scenario designs from the project's first weeks are in [`archive/scenarios/`](archive/README.md). They predate most of the engine and are not maintained.

---

## Roadmap

The goal: a development platform for point-and-click adventures, distributed through **Steam with Steam Workshop**, where players subscribe to community adventures and builders publish them.

- [x] One JSON schema for a whole adventure, with 40 effects, 22 working conditions and 30 puzzle patterns
- [x] Walking, voices and lip movement, cutscenes, dialogue, keypads, patrols, pursuers, meters, checkpoints, the journal
- [x] Validator and exhaustive soft-lock search; the playthrough harness and review panel
- [x] Agent guide good enough for a fresh agent to build a winnable adventure from one sentence
- [x] Adventure packages that play from a single `.zip`
- [x] Three showcase adventures
- [ ] The Harvest: finish Act 1, then Acts 2–5, built entirely on engine features ([`ENGINE_PURITY_PLAN.md`](scenarios/the-harvest/ENGINE_PURITY_PLAN.md))
- [ ] More puzzle widgets (dials, combination locks, toggles, sequences)
- [ ] An antagonist AI (`killer_is` is specified but not built)
- [ ] Desktop build for Steam, and Steam Workshop publishing and subscribing
- [ ] A tooling server (validation, save sync)

---

## Attribution

### Voices and AI-generated sound

[![Voices by ElevenLabs](https://img.shields.io/badge/voices%20by-ElevenLabs-black)](https://elevenlabs.io)

Voices and several sound effects were generated with **[ElevenLabs](https://elevenlabs.io)**.

- **The Harvest**: narration in the voice "Silas – Weathered Villain", the pilot in "Brian – Deep, Resonant and Comforting", the Mission Control radio voice "Emily E. – Operator", the Keth-Vari in a voice designed for the game, and several intro and death sound effects. Some were made on ElevenLabs' free plan, which requires attribution and allows non-commercial use only; a paid plan is needed before any commercial release. The game shows "Voices and sound effects by ElevenLabs (elevenlabs.io)" on The Harvest's card (`metadata.credits`). File-by-file lists: `scenarios/the-harvest/intro/audio/CREDITS.md` and `scenarios/the-harvest/audio/CREDITS.md`.
- **Tilly and the Attic Door**: Tilly's voice "Aspyn" (Eleven v4), recorded on a paid plan.
- **Isolation**: Gus in "Jerry B." and Preacher in "Brother Wayne Hudson" (Eleven v4), recorded on a paid plan.

### Audio

- **Item pickup chime** (`item_pickup.wav`): [Synth glockenspiel bell item money gold coin pick up.wav](https://freesound.org/s/531175/) by ryusa — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Door open/close** (`door_open_close.mp3`, trimmed and mastered from the original `.wav`): [door_open_close](https://freesound.org/s/156507/) by primeval_polypod — License: [Attribution NonCommercial 3.0](https://creativecommons.org/licenses/by-nc/3.0/)
- **Lab ambience** (`ambient_lab.mp3`): [Sci-fi Laboratory Ambience](https://freesound.org/s/212025/) by qubodup — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pilot's helmet radio** (`intro/audio/radio_rock.mp3`, `radio_rock_out.mp3`): [rock music loop](https://freesound.org/s/470766/) by Prime45 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **The helmet radio tuning in and scrambling** (in `radio_rock.mp3` and `radio_rock_out.mp3`): [FM radio tuning](https://freesound.org/s/269702/) by MrAuralization — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pod crash before the wake-up** (`intro/audio/v2/crash.mp3`): [custom_metal_crash_with_glass_debris_03022026](https://freesound.org/s/847085/) by Artninja — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Ship ambience** (`ambient_ship.mp3`) — composed from:
  - [control_room.wav](https://freesound.org/s/211683/) by Diboz — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
  - [Kaiju Lab Interior Ambience #1.wav](https://freesound.org/s/191852/) by Vortex4 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
  - [Cinematic Deep Rumble](https://freesound.org/s/184313/) by swiftoid — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Cold fridge hum** (`ambient_cold.wav`): [Fridge 2](https://freesound.org/people/freekit/) by freekit — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Industrial ventilation** (`ambient_industrial.wav`, and the loop `ambient_industrial.mp3` made from it): Large ventilation system by kevp888 — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The Harvest's metal footsteps** (`audio/steps/metal_step_1..4.mp3`; also the source of `noise_clang.mp3`, `alarm.mp3` and `curator_steps.mp3`): [Metal Steps](https://freesound.org/s/208101/) by Phil25 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Ship drone and Feeding Station beds** (`ambient_ship_drone.mp3`, `ambient_feeding.mp3`): synthesised for this project (`scenarios/the-harvest/scripts/make_room_beds.py`) — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/). They replace `haunted.wav` ("Haunted" by RCH, 2015, no licence found), retired to `audio/source/retired/`.
- **Stargazer ambient** (`ambient_vastness.wav`): Stargazer remix of Tim Kahn's freesound #702910 by Timbre — License: [Attribution NonCommercial 4.0](https://creativecommons.org/licenses/by-nc/4.0/); also the intro's ambient bed (`intro/audio/bed_stargazer.mp3`, looped and level-matched)
- **Tilly and the Attic Door's music** (`scenarios/tilly-and-the-attic-door/audio/music_nursery_rhyme.mp3`): [Nursery Rhyme](https://freesound.org/s/221674/) by PMBROWNE — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/); also credited on its Community card (`metadata.credits`) and in its `audio/CREDITS.md`
- **The win applause in Tilly and Isolation** (`audio/win_applause.mp3` in each, mixed under the win sting by `scripts/make_win_applause.py`): [SW_DHBP_Applause_3](https://freesound.org/s/33564/) by jppi_Stu — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The Harvest's footsteps in the Gut** (`scenarios/the-harvest/audio/steps/soft_step_1..6.mp3`): [Rug Doll Footsteps](https://freesound.org/s/757485/) by IENBA — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Isolation's night coughs** (`scenarios/isolation/audio/ambient_cell_night.mp3`): [Cough (3)](https://freesound.org/s/151217/) by OwlStorm — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Isolation's yard fence** (`scenarios/isolation/audio/ambient_yard.mp3`): [shaking chain link fence vibration](https://freesound.org/s/571421/) by FartMuffin — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)

Synthesised stand-ins (music from `tools/chiptune.py`, effects and beds from `tools/sfx.py` and the scenarios' own scripts) are made for this project. Each scenario's `audio/CREDITS.md` lists every file.

---

## License

TBD
