# Adventure Engine

**A JSON-driven point-and-click adventure game engine — no code required.**

Drop a scenario JSON, background art, and audio into a folder. The engine renders a fully playable Sierra-style adventure game in the browser. Every interaction, puzzle, item, and narrative beat is defined in JSON. The engine has zero scenario-specific code.

<p align="center">
  <img src="docs/images/screenshot-harvest-gameplay.png" width="800" alt="Gameplay — The Harvest, Act 1: Stasis Hold" />
  <br />
  <em>The Harvest — waking beside a shattered stasis pod aboard an alien harvester ship. Character sprites with directional shadows, animated cataloguer robot, minimal HUD.</em>
</p>

---

## Quick Start

```bash
cd client
npm install
npm run dev
```

Open `http://localhost:5173` and play. The Harvest loads automatically — you wake in a stasis pod and start exploring. Right-click cycles the verb (look → move → hand → talk); click an inventory item, then a world object, to use it.

---

## What Is Adventure Engine?

Adventure Engine is a **no-code adventure game builder** inspired by the golden age of Sierra On-Line and LucasArts. You author a single JSON file describing rooms, objects, puzzles, items, and story — pair it with painted background art — and the engine turns it into a playable point-and-click adventure.

The engine is completely generic. It reads your JSON, builds the game state, renders backgrounds with interactive hotspots, and resolves every player action through a condition-and-effect system. There is no scenario-specific code anywhere in the engine. All game logic lives in the JSON.

---

## Gameplay Showcase

<p align="center">
  <img src="docs/images/screenshot-corridor.png" width="800" alt="Containment Corridor" />
  <br />
  <em>Containment Corridor — the central hub with five branching passages, vent grate sprite, and a lurking shadow cat</em>
</p>

<p align="center">
  <img src="docs/images/screenshot-feeding-station.png" width="800" alt="Feeding Station with prisoner NPC" />
  <br />
  <em>Feeding Station — animated alien prisoner NPC behind an energy barrier with branching dialogue</em>
</p>

<p align="center">
  <img src="docs/images/screenshot-morgue.png" width="800" alt="Morgue — cold storage" />
  <br />
  <em>Morgue — dead silence contrasts the ship's ambient hum. Specimen drawers and a neural tendril to collect.</em>
</p>

<p align="center">
  <img src="docs/images/screenshot-security-hub.png" width="400" alt="Security Hub" />
  <img src="docs/images/screenshot-processing-lab.png" width="400" alt="Processing Lab" />
  <br />
  <em>Security Hub and Processing Lab — interconnected puzzle rooms with distinct ambient audio</em>
</p>

<p align="center">
  <img src="docs/images/screenshot-specimen-archive.png" width="400" alt="Specimen Archive" />
  <img src="docs/images/screenshot-airlock.png" width="400" alt="Airlock Bay" />
  <br />
  <em>Specimen Archive (holographic display sprite) and Airlock Bay — the Act 1 finale</em>
</p>

---

## The Builder Ecosystem

Adventure Engine is designed as a **platform for scenario authors**. Builders (anyone making an adventure) create self-contained **scenario packages** — a folder containing a JSON definition, background images, audio files, and item icons — and the engine plays them without modification.

The vision: a community of creators building adventures across every genre — horror, mystery, sci-fi, fantasy, kids, comedy — all sharing the same engine, the same schema, and the same tooling. One format, infinite stories.

**Want to build a scenario?** See [**ADVENTURE_BUILDER.md**](ADVENTURE_BUILDER.md) for the complete guide to creating scenario packages.

---

## How a Scenario Package Works

Every scenario is a self-contained folder:

```
my-scenario/
  scenario.json              # All game logic — views, objects, puzzles, narrative
  backgrounds/               # Painted background art for each view
    main_room.webp
    closet.webp
  closeups/                  # Detail images for zoom-in interactions (optional)
    mechanism_detail.webp
  sprites/                   # Character and object sprite sheets (optional)
    walk.png
    npc_idle.png
  items/                     # Inventory icons (optional)
    rusty_key.png
  ui/                        # Puzzle widget art, e.g. keypad keys (optional)
  audio/                     # Ambient audio tracks and sound effects (optional)
    ambient_music.mp3
  design.md                  # Story notes, puzzle flow, image prompts (optional)
```

The `scenario.json` is the entire game. It defines:
- **Views** — rooms/locations, each with a background image and list of interactive objects
- **Objects** — clickable hotspots with position, size, appearance, state, and interactions
- **Interactions** — verb + conditions &rarr; effects ("if player uses key on door AND door is locked, THEN unlock door and show message")
- **Items** — inventory objects that can be used on the world or combined with each other
- **Flags** — key-value pairs tracking game progress
- **Dialogue choices** — branching conversation trees with conditional branches
- **Puzzle widgets** — keypads that open as an overlay, with their own solve/fail effects
- **Character** — the player's sprite sets and where they stand in each view
- **Win/Lose Conditions** — state checks that end the game
- **Hints** — progressive per-view hints that guide stuck players

Object positions use a **960&times;720 coordinate space** (origin at top-left). Background images can be any resolution (1920&times;1080 recommended); the engine scales to fit.

For the full authoring guide, see [**ADVENTURE_BUILDER.md**](ADVENTURE_BUILDER.md). For the complete JSON schema reference, see [`docs/SCENARIO_SCHEMA.md`](docs/SCENARIO_SCHEMA.md).

---

## The Four Verbs

Every interaction uses one of four verbs — inherited from the Sierra and LucasArts classics. There are no verb buttons: right-click cycles through them, and the cursor shows which one is active.

| Verb | What It Does |
|------|-------------|
| **Look** | Examine visually. Always safe. The discovery verb. |
| **Move** | Navigate between rooms and views. The exploration verb. |
| **Hand** | Touch, push, pull, open, close, take. All physical manipulation. |
| **Talk** | Speak, listen, read aloud. The dialogue verb. |

**Using inventory items**: Select an item from the inventory panel, then click a world object. The engine calls `use_item` internally — no separate "use" verb button needed. This matches the King's Quest V/VI flow where items are dragged onto the world. Select one item and click another to combine them.

Every click produces feedback, even when nothing happens — KQ5-style messages like *"You can't do anything useful with that right now"* or *"Talking to the door doesn't accomplish anything."* The player always knows their click registered.

Interactions are gated by **conditions** (what must be true) and produce **effects** (what changes):

```json
{
  "verb": "use_item",
  "item": "wire_cutters",
  "when": [
    { "type": "object_state", "object": "window", "state": "mesh_intact" }
  ],
  "then": [
    { "type": "message", "text": "You cut through the wire mesh. Cold air rushes in." },
    { "type": "set_state", "object": "window", "state": "mesh_cut" },
    { "type": "add_noise", "amount": 25 }
  ]
}
```

---

## What You Can Build

The schema supports **30+ proven design patterns** drawn from classic adventures, horror, immersive sims, puzzle games, stealth, escape rooms, and narrative games:

**Puzzle Mechanics** — Lock-and-key, combination locks, keypads, toggle panels, dials, sliders, sequence memory, multi-step item crafting, transformation chains, state-dependent puzzles, environmental puzzles (noise, timing).

**Narrative Systems** — Branching dialogue with conditional choices, multiple solution paths, progressive per-room hints, win/lose conditions with custom endings, phase-based story progression, ambient text and audio, closeup detail images.

**Character & NPC Systems** — Sierra-style sprite sheet characters with animated walk cycles and static poses, object sprites for animated world entities (pacing prisoners, spinning holograms, scanning robots), per-view character placement, dynamic sprite changes via effects, configurable directional shadows with per-view overrides.

**Audio & Atmosphere** — Per-room ambient audio with automatic crossfading on navigation, layered ambient tracks, sound effects on item pickup and room transitions (plus named sounds via `play_sound`), JSON-driven ambient lighting with pulsing light sources.

**Advanced Features** — Hiding spots and a noise meter, patrols on a game clock (a unit sweeps a route of rooms every few minutes, you hear it coming, and you leave or hide), security feeds that show other rooms live with the patrol crossing them, hotspot animations (glimmer, pulse), 16 working condition types (`killer_is` is a stub until the killer AI exists) plus the `any_of` / `all_of` composites, 25+ effect types. Specified in the schema but not built yet: the AI antagonist (patrol timers, noise thresholds, evidence awareness, personality), timed events, and the non-keypad puzzle widgets.

---

## Included Scenarios

15 scenario designs spanning genres from cozy kids adventures to psychological horror. 13 have complete JSON definitions. The game currently ships with only The Harvest in `scenarios/manifest.json`; add a folder name there to put another scenario in the picker (or load its JSON with the upload button):

| Scenario | Genre | Views | Difficulty |
|----------|-------|-------|-----------|
| [The Wizard's Apprentice](scenarios/the-wizards-apprentice/) | Kids / Cozy | 8 | Easy |
| [The Lighthouse Keeper](scenarios/the-lighthouse-keeper/) | Atmospheric | 3 | Medium |
| [The Last Signal](scenarios/the-last-signal/) | Sci-Fi | 3 | Hard |
| [Pressure Point](scenarios/pressure-point/) | Thriller | 4 | Hard |
| [The Seance Room](scenarios/the-seance-room/) | Gothic | 3 | Hard |
| [The Memory Dealer](scenarios/the-memory-dealer/) | Sci-Fi Noir | 3 | Hard |
| [The Abandoned Ward](scenarios/the-abandoned-ward/) | Medical Horror | 5 | Hard |
| [The Defector's Gambit](scenarios/the-defectors-gambit/) | Cold War Espionage | 4 | Hard |
| [The Taxidermist](scenarios/the-taxidermist/) | Southern Gothic | 4 | Hard |
| [The Butcher's Debt](scenarios/the-butchers-debt/) | Horror | 4 | Hard |
| [The Dollmaker's Workshop](scenarios/the-dollmakers-workshop/) | Psychological Horror | 5 | Hard |
| [The Pharaoh's Architect](scenarios/the-pharaohs-architect/) | Historical | 24 | Hard |
| **[The Harvest](scenarios/the-harvest/)** | **Sci-Fi Epic** | **70** | **Nightmare** |
| [Tilly and the Attic Door](scenarios/tilly-and-the-attic-door/) | Kids' escape room (made by an AI agent from one prompt) | 2 | Easy |
| [Isolation](scenarios/isolation/) | Four-room prison break in 1990 VGA pixel art, built by an AI agent from one prompt with the owner's Gemini pictures (design, walkthrough and puzzle graph in its folder) | 7 | Medium |
| [Blackwood Manor](scenarios/blackwood-manor/) | Gothic Mystery | -- | *Design only* |
| [The Clockmaker's Secret](scenarios/the-clockmakers-secret/) | Steampunk | -- | *Design only* |

### The Harvest (Flagship)

A full-length adventure spanning **5 acts, 70 views, and 7 designed endings** (6 are in the JSON so far) including a hidden ending that rewards empathy across the entire game. The player wakes in a stasis pod aboard an alien harvester ship, escapes containment, navigates the ship, descends to a dying planet, explores a dead city, and confronts the parasitic Convergence in its nexus.

**Act 1 is fully playable** with:
- **A playable opening** — a short cold open, then you *play* the spacewalk at relay satellite LUMEN-7 (drift with Move, open the panel with Hand, look inside) while Relay Control talks to you on the radio; the tutorial teaches the verbs right there. Then the stars go out, a cutscene carries you off, and you wake in the Stasis Hold. Fully voiced (ElevenLabs), skippable at every step
- **199 views** — 9 rooms (Stasis Hold, Containment Corridor, Processing Lab, Security Hub, Feeding Station, Morgue, Specimen Archive, Ventilation Shaft, Airlock Bay), 3 interactive close-ups (cataloguer specimens, lab terminal, security console), and **The Colony**, a 180-screen vent maze in three zones: the Outer Ducts, the Gut (the Vesk colony's home, with the Warren, a city you cross as a speck) and the Purge Core
- **The Colony** — a breath meter (every screen costs a breath; cold folds and breathing ducts refill it; Listen spends one to hear what's near), Wardens that hunt you until you win over the colony's Queen, a stealth crossing of the Warren on the lung's wind, an Audience where you answer the Queen in breath (a rhythm puzzle), the purge surge, the Curator reaching in at the Purge Core's grates, a race to the Purge Heart, and zone checkpoints so a death costs a zone, never the game
- **23 items in Act 1** — the original 16 (15 to find (pod glass shard, stasis fluid vial, specimen tag, surgical probe, restraint strap, carcass hook, containment key card, emergency helmet, ventilation map, and more, including two optional finds in the maze) plus a grappling line you craft) and 7 from the vents (lung-sac, call-stone, hollowed tag, the Queen's egg, a claw ring, Vera's patch, the Choir multitool)
- **Animated NPCs** — caged alien prisoner (pacing animation), cataloguer robot, holographic display (spinning planets), shadow cat, vent cover grate
- **Branching dialogue** — 4-way conversation choices that set different bond values affecting future acts
- **Puzzle chains** — craft a grappling line → cross the walkway gap → read the glyph code → glyph keypad on the lab terminal → security override → the vents: the lever, the gas, the Warren, the Audience, the Purge Core → jam the Purge Heart → airlock
- **Hunter patrol** — once the Curator finds your empty pod, a hunter drone sweeps the rooms you start in every 45 seconds. The clock and the Security Hub's live camera feeds let you learn its rhythm. You hear it 5 seconds before it comes in, and you hear it pass from the rooms next door.
- **Glyph keypad** — an overlay puzzle widget with alien-glyph keys; wrong guesses make noise
- **Verified solvable** — the soft-lock search finds no unwinnable state in Act 1
- **Per-room ambient audio** — distinct soundscapes per room (lab ambience, industrial ventilation, eerie harmonics, dead silence in the morgue)
- **Directional character shadows** — skewed to match each room's lighting
- **Complete walkthrough** at [`scenarios/the-harvest/walkthrough.md`](scenarios/the-harvest/walkthrough.md): real screenshots of every room, a deck map, the vent maze route, all four deaths. Regenerate it with the Playwright playthrough harness in `scenarios/the-harvest/scripts/playthrough/`.

<p align="center">
  <img src="scenarios/the-harvest/backgrounds/act1_stasis_hold.webp" width="400" alt="Stasis Hold" />
  <img src="scenarios/the-harvest/backgrounds/act1_security_hub.webp" width="400" alt="Security Hub" />
  <br />
  <img src="scenarios/the-harvest/backgrounds/act1_morgue.webp" width="400" alt="Morgue" />
  <img src="scenarios/the-harvest/backgrounds/act1_ventilation_shaft.webp" width="400" alt="Ventilation Shaft" />
</p>

---

## Engine Features

### Full-Screen Play, Minimal HUD
The app opens on the Adventure Engine title screen, which asks what kind of player you are: two painted doors that come alive under the mouse lead to **Play an adventure** (the Community page: The Harvest first, as the showcase by the creator of Adventure Engine, then community adventures such as Tilly and the Attic Door, each card with a big Play button, its difficulty, play time and size at a glance and how it was made; Steam Workshop coming soon, or load an adventure file) and **Build your own** ("Infinite possibilities": the numbers, the two routes (generate it with your AI agent or build it by hand), and a capability map: pick a kind of 90s adventure and see which building blocks, effects, conditions and puzzle patterns it is made from). Play switches the browser to real full screen (F toggles it). The picture fills the screen from the title card to the end, the bars around it show a soft blur of the room, and the controls fade away while the mouse rests; the intro and cutscenes play in the same picture, so nothing jumps. No verb buttons: right-click cycles the verb and the cursor changes to match. Everything else is a small pop-over at the edges: an Items tab (it opens on pickup), lines as subtitles over the bottom of the picture, a ☰ menu for score, sound and the main menu, and the hint "?" in the corner. `?dev` shows the framed developer layout with the dev panel.

### Character Sprites
Sierra-style sprite sheet rendering on top of backgrounds. Walk cycles, static poses, per-view placement, dynamic state changes via effects. Characters are positioned in the 960&times;720 coordinate space and drawn pixel-exact when blown up and smoothly when shrunk, so large sheets drawn small don't shimmer. Configurable directional shadows with offset, opacity, size, and skew — global defaults with per-view overrides.

### Click-to-Walk
Give a view a floor outline and the player walks, King's Quest V style: Move walks to the spot, Hand and items walk over to the object first, doors walk you out, and he arrives by the door he came through. Exact shortest paths around obstacles, walk cycles per sprite set, optional perspective scaling, and a **Floor** tab in the visual editor to draw and fine-tune floors on the background, with the player previewed under the mouse and one-click save into scenario.json. Views without a floor keep a standing character, so it's opt-in per view. See [docs/WALKABLE_AREAS.md](docs/WALKABLE_AREAS.md).

### Object Sprites
Animated sprite sheets on world objects — pacing prisoners, spinning holograms, scanning robots. Defined via `sprite` field in object JSON with frame dimensions, animation rate, and scale. Bottom-center anchored with JSON-configurable shadows matching the character shadow system.

### Cutscenes and a Playable Prologue
Cinematics are not just for the intro: `setting.cutscenes` holds named scenes in the intro's format, and the `play_cutscene` effect plays one mid-game. `setting.prologue` makes the opening playable: the game starts in a prologue view with its own tutorial tips and a Skip intro button, and a cutscene with `wake: true` hands over to the real start. Voiced lines can be delivered over the radio or a helmet mic (`message.style`), each with its own audio filter.

### Closeup Overlays
Detail images displayed in a dismissable framed overlay for examining objects up close (The Harvest's ventilation map). For close-ups the player can click into, use a sub-view with a back button: the cataloguer robot in The Harvest opens a specimen close-up whose displays show the four-glyph code for the lab terminal keypad.

### Puzzle Widgets
Keypads that open as an overlay from any object: text or image keys (The Harvest uses alien glyphs), auto-submit, in-widget feedback for wrong entries, noise for guessing, and solve and fail effects. All of it is configured in JSON via `puzzle_widgets` and the `open_widget` effect.

### Dialogue Choices
Branching conversation system via `show_dialogue` effect. Each choice has a label, optional visibility conditions, and its own chain of effects. The prisoner in The Harvest's feeding station offers 4 dialogue paths that set different `prisoner_bond` values affecting all subsequent interactions.

### Ambient Audio
Per-room audio with automatic crossfading on view transitions. Each view can override the scenario-level ambient track — the Morgue uses dead silence for contrast, the Security Hub plays eerie harmonics, and the Processing Lab hums with gentle lab equipment. Sound effects fire on item pickup, room transitions, and intro narration. All audio paths defined in JSON.

### Sprite Shadows
All sprites (character and object) support JSON-configurable shadows with offset, opacity, size, and directional skew. Set a global default on the character config and override per-view to match each room's lighting angle. The visual editor provides real-time shadow sliders for fine-tuning.

### Progressive Hints
Per-view hint arrays in the scenario JSON. The engine evaluates conditions and returns the most specific matching hint. A floating "?" button shows hints as a message overlay. Players can never softlock — hints always point toward the next step.

### Builder Tools
Built-in tools for scenario authors:

- **Puzzle graph** (`node tools/puzzle-graph.mjs <scenario.json> --out puzzle-graph.md`): the main puzzle chain, from the start to the win, as a Mermaid chart of what each step needs and gives (`--all` for every step).
- **A scenario that builds itself**: Isolation's `scripts/make.py` rebuilds its art, audio and JSON from the raw pictures and sounds, validates it and proves it can be finished, in one command (`python3 scenarios/isolation/scripts/make.py all`); its `scripts/README.md` is the model for a scenario's build scripts.
- **In-game Dev Panel** (`?dev` URL param) — collapsible side panel with 5 tabs: Views (jump to any view with metadata badges), Objects (position/size/visibility/state inspector), Character (live sprite animation preview), Sprites (browse all sprite sheets), Export (copy-to-clipboard position data). Auto-enables debug hitbox overlays and skips intro.
- **Visual Editor** (`/editor.html`) — standalone visual editor with actual animated sprite rendering. Drag/resize hotspot boxes, position character and object sprites, adjust shadow properties with real-time sliders, toggle overlays, and export changes in 3 formats.
- **Scenario validator** (`node tools/validate-scenario.mjs <scenario.json>`) — catches what parses fine but silently breaks play: duplicate keys, `use_item` with no item, object IDs used as item IDs, dangling references, malformed lights, missing assets, off-screen pickups.
- **Hotspot preview** (`node tools/preview-hotspots.mjs <scenario.json> <view_id> [--image new.webp]`) — renders a background, or a raw image you're about to install, at game resolution with every hotspot, sprite anchor and the character's footprint drawn on, so art and clicks can be checked against each other.
- **Music from a text file** (`python3 tools/chiptune.py song.json out.mp3`): a song written as JSON (tempo, chords, notes) rendered with AdLib-style FM voices to a seamlessly looping, loudness-matched MP3. An agent can compose a whole score this way.
- **Stand-in effects and room beds** (`tools/sfx.py`): recipes for clanks, slams, knocks, drips, drones, stings, wind, hum and steam, plus placing real recordings in a loop and mastering to an exact loudness.
- **New scenario** (`node tools/new-scenario.mjs <id> [--title "..."] [--generated]`): scaffolds `scenarios/<id>/` with a one-room adventure that already validates and can be won, `design.md` and the manifest entry; `--generated` adds a script-built package (`scripts/build_scenario.py` on `tools/advkit`, `make.py` with `scenario`/`check`/`check --strict`/`play`, stand-in audio from `tools/sfx.py` and `tools/chiptune.py`, and a route and tour for the playthrough harness).
- **Playthrough harness** (`tools/playthrough/`): plays a scenario's winning route (`route.json`) in a real browser with a screenshot per step, photographs every room in every state (`tour.json`), and lists every sound with its loudness, every line, and the walkthrough; what the review panel judges from. See `tools/playthrough/README.md` and [ADVENTURE_BUILDER.md → Building a Big Scenario From Scripts](ADVENTURE_BUILDER.md#building-a-big-scenario-from-scripts).
- **Soft-lock search** (`node tools/softlock-search.mjs <scenario.json> --goal <expr>`) — explores every reachable game state with the real engine and reports any state from which the goal can no longer be reached, plus deaths and the shortest win.
- **Adventure packages** (`node tools/pack-scenario.mjs scenarios/<id>`): zips a scenario into one shareable file (`scenario.json` plus every picture and sound it references, `design.md` and credits; `--with-sources` for the whole folder), shrinks the packed copies of PNGs without changing a pixel (`--lossy` for 256 colours), prints its size, warns over a 10 MB budget (`--budget`), and refuses if the validator finds errors. Players open the `.zip` with **Load an adventure file** on the Community page, or drop it there: it is unzipped in the browser and played from memory. `node tools/check-package-in-browser.cjs <package.zip>` proves it loads, like a player would. This is the format Steam Workshop items will use. See [ADVENTURE_BUILDER.md → Packaging and Sharing](ADVENTURE_BUILDER.md#packaging-and-sharing).

<p align="center">
  <img src="docs/images/screenshot-dev-panel.png" width="400" alt="Dev Panel — Views tab" />
  <img src="docs/images/screenshot-dev-objects.png" width="400" alt="Dev Panel — Objects tab" />
  <br />
  <em>Dev Panel: Views tab (every view with metadata) and Objects tab (hotspot inspector with debug overlays)</em>
</p>

<p align="center">
  <img src="docs/images/screenshot-dev-sprites.png" width="400" alt="Dev Panel — Sprites browser" />
  <img src="docs/images/screenshot-editor-overview.png" width="400" alt="Visual Editor" />
  <br />
  <em>Sprites browser (animated previews of every sprite sheet) and Visual Editor (drag hotspots, position sprites, export JSON)</em>
</p>

---

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| Frontend | React 19 + TypeScript + Vite 6 | React DOM rendering (a canvas only for ambient lighting) |
| Engine | TypeScript `ScenarioEngine` | Pure state machine — no rendering, no side effects |
| Rendering | React components + CSS positioning | Objects as positioned divs on painted backgrounds |
| Backend | Spring Boot 3.3.5 + Java 21 + Maven | Future: validation, tooling, save sync |
| Future Rendering | Phaser 3.80 (in deps) | For animations, sprites, canvas effects |
| Image Generation | Google Gemini (Imagen 3) | Background art in Sierra KQ5/KQ6 style |

**Architecture**: Thick client. The TypeScript `ScenarioEngine` runs entirely in the browser — loads scenario JSON, manages all game state, evaluates conditions, applies effects. React renders the view. No server needed for gameplay.

---

## Art Direction

All background art follows the **Sierra King's Quest V/VI aesthetic** — 2D gouache illustration with visible brushstrokes, soft color gradients, dramatic lighting. NOT photorealistic, NOT 3D rendered.

The player character is a bearded human in a green tunic, rendered as a pixel-art sprite sheet. Backgrounds are painted from a low camera angle, looking UP at furniture and architecture.

**Two styles, on purpose.** Backgrounds are painted; everything layered on top of them (props, pickups, inventory icons) is **VGA pixel art** at the same fidelity as the character, so nothing looks pasted in. Art is generated with Google Gemini on a pure-blue (`#0000FF`) background, keyed out with `tools/process-chromakey-sprite.mjs` (with edge despill), then sized, anchored, and checked in the running game.

**One building, nine screens.** The vent maze in The Harvest is built from one approved background, so every room reads as the same place. Each new room was prompted with that image attached as a reference, with features placed exactly where the hotspots already were. The interchangeable duct screens are numbered *edits* of one hero frame, and the right-handed ones are mirror images. The maze cells and the in-game map are generated from the same grid data. Every one worked on the first Gemini attempt.

<p align="center">
  <img src="docs/images/vent-maze-rooms.webp" width="820" alt="The Harvest vent maze screens" />
</p>

**→ [docs/ART_GUIDE.md](docs/ART_GUIDE.md)** has everything an author or AI agent needs to produce matching art: the prompt template and the exact prompts that shipped, the processing pipeline, a sizing table measured from Act 1, anchoring and placement rules, the inventory icon spec, procedural composite sprites, a step-by-step case study of how the vent maze was made, and a Playwright verification recipe.

<p align="center">
  <img src="scenarios/the-harvest/backgrounds/act1_specimen_archive.webp" width="400" alt="Specimen Archive" />
  <img src="scenarios/the-harvest/backgrounds/act1_feeding_station.webp" width="400" alt="Feeding Station" />
  <br />
  <img src="scenarios/the-harvest/backgrounds/act1_processing_lab.webp" width="400" alt="Processing Lab" />
  <img src="scenarios/the-harvest/backgrounds/act1_containment_corridor.webp" width="400" alt="Containment Corridor" />
</p>

---

## Documentation

| Document | What It Covers |
|----------|---------------|
| [**ADVENTURE_BUILDER.md**](ADVENTURE_BUILDER.md) | How to create scenario packages — the builder's guide |
| [**ADVENTURE_BUILDER.md → Building a Big Scenario From Scripts**](ADVENTURE_BUILDER.md#building-a-big-scenario-from-scripts) | A scenario generated by scripts: advkit, `make.py`, the playthrough harness, milestone proofs, packaging with sources, a checklist |
| [**TECHNICAL_DEEP_DIVE.md**](TECHNICAL_DEEP_DIVE.md) | Engine internals and architecture — how the engine works under the hood |
| [**docs/SCENARIO_SCHEMA.md**](docs/SCENARIO_SCHEMA.md) | Complete JSON schema reference (1700+ lines, 30 design patterns) |
| [**docs/ARCHITECTURE.md**](docs/ARCHITECTURE.md) | ScenarioEngine class walkthrough, condition/effect system, rendering pipeline |
| [**docs/ART_GUIDE.md**](docs/ART_GUIDE.md) | Generating, processing, sizing and placing art: prompts, chroma key, icons, verification |
| [**docs/HOTSPOT_POSITIONING_GUIDE.md**](docs/HOTSPOT_POSITIONING_GUIDE.md) | Converting image pixels to hotspot coordinates, with worked examples |
| [**docs/WALKABLE_AREAS.md**](docs/WALKABLE_AREAS.md) | Click-to-walk: floor outlines, routing, stand points, arrival spots (implemented) |
| [**docs/SPATIAL_MOVEMENT_DESIGN.md**](docs/SPATIAL_MOVEMENT_DESIGN.md) | Older, larger spatial design (hazards, NPC paths, edge exits); its walking parts are superseded by WALKABLE_AREAS.md |
| [**CLAUDE.md**](CLAUDE.md) | Project context and conventions for AI agents contributing to this repo |

---

## Repository Structure

```
adventure-engine/
|
+-- client/                           React + TypeScript + Vite
|   +-- src/
|       +-- engine/                   ScenarioEngine — pure TypeScript state machine
|       |   +-- types.ts              TypeScript types matching the schema
|       |   +-- ScenarioEngine.ts     Core: load JSON, manage state, resolve interactions
|       |   +-- assetResolver.ts      One place that builds every asset URL
|       +-- components/               React UI components
|           +-- ScenarioLoader.tsx    Title screen: three doors (play the showcase, build your own, community adventures)
|           +-- DocsViewer.tsx        The creator guides, read in the app (?docs=builder)
|           +-- ScenarioPlayer.tsx    Main game orchestrator
|           +-- GameView.tsx          Background + hotspot rendering + verb cursors
|           +-- CharacterSprite.tsx   Sierra-style sprite sheet character renderer
|           +-- SpriteObject.tsx      Animated sprite sheets on world objects
|           +-- AmbientCanvas.tsx     Pulsing ambient lighting
|           +-- DialogueOverlay.tsx   Branching conversation choice modal
|           +-- KeypadWidget.tsx      Keypad puzzle widget overlay
|           +-- CloseupOverlay.tsx    Detail image overlay
|           +-- InventoryPanel.tsx    Item display and selection (+ ItemIcon.tsx)
|           +-- IntroCinematic.tsx    Animated intro cinematic (setting.intro_scenes)
|           +-- IntroSequence.tsx     Opening narration (+ EyeOpenTransition.tsx)
|           +-- DevPanel.tsx          In-game developer tools panel (?dev)
|           +-- NoiseIndicator.tsx    Noise level meter
|   +-- public/
|       +-- editor.html              Standalone visual hotspot editor
|
+-- server/                           Spring Boot 3 + Java 21 + Maven
|   +-- src/main/java/com/kq/        Future: validation, tooling, save sync
|
+-- scenarios/                        ALL scenario content (self-contained packages)
|   +-- manifest.json                 Scenario IDs shown in the game (currently the-harvest)
|   +-- the-lighthouse-keeper/        Each scenario is a self-contained folder
|   |   +-- scenario.json             The scenario definition
|   |   +-- design.md                 Design document (story, prompts, patterns)
|   +-- the-harvest/                  Flagship: 5 acts, 70 views, 7 designed endings
|   |   +-- backgrounds/ closeups/ sprites/ items/ ui/ audio/   Art and sound
|   |   +-- scripts/                  Build scripts (vent maze, map, glyphs, idle sheet, close-up, walkthrough images) + playthrough/ harness
|   |   +-- walkthrough.md            Act 1 walkthrough
|   |   +-- walkthrough/              Walkthrough screenshots + diagrams (generated)
|   +-- ... (17 scenarios total)
|
+-- docs/                             Engine-level documentation
|   +-- ARCHITECTURE.md               Engine internals deep dive
|   +-- ART_GUIDE.md                  Art prompts, chroma key, sizing, placement, verification
|   +-- HOTSPOT_POSITIONING_GUIDE.md  Image pixels → hotspot coordinates
|   +-- SCENARIO_SCHEMA.md            THE schema spec (1700+ lines, 30 design patterns)
|   +-- SPATIAL_MOVEMENT_DESIGN.md    Future: click-to-move system
|   +-- images/                       Screenshots and diagrams
|
+-- tools/                            Node scripts: validator, soft-lock search, hotspot preview,
|                                     new-scenario scaffolding, playthrough/ (the review harness),
|                                     adventure packages (pack-scenario, check-package-in-browser),
|                                     chroma-key sprite processing, sprite splicing, voiceover
|
+-- ADVENTURE_BUILDER.md              The builder's guide
+-- TECHNICAL_DEEP_DIVE.md            Engine architecture reference
+-- CLAUDE.md                         AI agent project context
+-- README.md                         You are here
```

---

## Roadmap

- [x] Scenario schema specification (30 design patterns, 4 verbs, condition/effect system)
- [x] 13 complete scenario JSONs across genres
- [x] Flagship scenario deep design (The Harvest — 5 acts, 7 endings)
- [x] Background art for Act 1 of The Harvest (19 painted backgrounds + 3 close-ups)
- [x] ScenarioEngine — pure TypeScript state machine with all condition/effect types
- [x] Scenario loader and player UI
- [x] Background image rendering with object hotspots
- [x] Ambient audio system (layered tracks per scenario)
- [x] Hotspot animations (glimmer, pulse via JSON visual config)
- [x] KQ5-style verb feedback on every click
- [x] Closeup overlay system for detail images
- [x] Character sprite system (Sierra-style sprite sheets)
- [x] Object sprite system (animated world entities)
- [x] Branching dialogue choice system
- [x] Progressive per-room hint system
- [x] Minimal HUD (cursor verbs, collapsible inventory, ambient text)
- [x] Room name labels in viewport
- [x] Back navigation for closeup views
- [x] Act 1 of The Harvest fully solvable (30 views, 16 items, walkthrough)
- [x] Per-room ambient audio with crossfading
- [x] Sprite shadow system (directional shadows with per-view overrides)
- [x] Visual editor with shadow sliders and sprite positioning
- [x] Voiceover narration tooling (ElevenLabs TTS batch generator)
- [x] Item icon images in inventory panel
- [x] Keypad puzzle widget (overlay, image keys)
- [x] Scenario validator and soft-lock search (Node tools)
- [x] Vent maze: KQ-style labyrinth with a generated map (v6 "The Colony": 180 screens, breath, stealth, a rhythm puzzle, a pursuer behind walls, zone checkpoints)
- [x] Engine: meters, cycles, checkpoints, pursuers, sensing patrols, player actions, rhythm widget, close-up layers
- [x] Events system: condition-triggered narrative beats (noise thresholds, flags)
- [ ] Timed events (game clock for `time_after`)
- [ ] Remaining puzzle widgets (dials, combination locks, toggles, sequences)
- [ ] Killer AI state machine
- [ ] Scenario validation tooling (Spring Boot)
- [ ] Spatial movement system (click-to-move, walkable areas)
- [ ] Multiplayer mode

---

## Attribution

### Voices and AI-generated sound

[![Voices by ElevenLabs](https://img.shields.io/badge/voices%20by-ElevenLabs-black)](https://elevenlabs.io)

The Harvest's narration (voice "Silas – Weathered Villain"; the pilot's lines in the opening are now "Brian – Deep, Resonant and Comforting"), Mission Control radio voice ("Emily E. – Operator") and several intro sound effects were generated with **[ElevenLabs](https://elevenlabs.io)**. They were made on ElevenLabs' free plan, which requires attribution and allows non-commercial use only; a paid plan is needed before any commercial release. The game also shows "Voices and sound effects by ElevenLabs (elevenlabs.io)" on The Harvest's main-menu card (`metadata.credits`). File-by-file list: `scenarios/the-harvest/intro/audio/CREDITS.md`.

### Audio

- **Item pickup chime** (`item_pickup.wav`): [Synth glockenspiel bell item money gold coin pick up.wav](https://freesound.org/s/531175/) by ryusa — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Door open/close** (`door_open_close.mp3`, trimmed and mastered from the original `.wav`): [door_open_close](https://freesound.org/s/156507/) by primeval_polypod — License: [Attribution NonCommercial 3.0](https://creativecommons.org/licenses/by-nc/3.0/)
- **Lab ambience** (`ambient_lab.mp3`): [Sci-fi Laboratory Ambience](https://freesound.org/s/212025/) by qubodup — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pilot's helmet radio** (`intro/audio/radio_rock.mp3`, `radio_rock_out.mp3`): [rock music loop](https://freesound.org/s/470766/) by Prime45 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **The helmet radio tuning in and scrambling** (in `radio_rock.mp3` and `radio_rock_out.mp3`): [FM radio tuning](https://freesound.org/s/269702/) by MrAuralization — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Ship ambience** (`ambient_ship.mp3`) — composed from:
  - [control_room.wav](https://freesound.org/s/211683/) by Diboz — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
  - [Kaiju Lab Interior Ambience #1.wav](https://freesound.org/s/191852/) by Vortex4 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
  - [Cinematic Deep Rumble](https://freesound.org/s/184313/) by swiftoid — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Cold fridge hum** (`ambient_cold.wav`): [Fridge 2](https://freesound.org/people/freekit/) by freekit — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Industrial ventilation** (`ambient_industrial.wav`): Large ventilation system by kevp888 — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Ship drone and Feeding Station beds** (`ambient_ship_drone.mp3`, `ambient_feeding.mp3`): synthesised for this project (`scenarios/the-harvest/scripts/make_room_beds.py`) — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/). They replace `haunted.wav` ("Haunted" by RCH, 2015, no licence found), retired to `audio/source/retired/`.
- **Stargazer ambient** (`ambient_vastness.wav`): Stargazer remix of Tim Kahn's freesound #702910 by Timbre — License: [Attribution NonCommercial 4.0](https://creativecommons.org/licenses/by-nc/4.0/); also the intro's ambient bed (`intro/audio/bed_stargazer.mp3`, looped and level-matched)
- **Tilly and the Attic Door's music** (`scenarios/tilly-and-the-attic-door/audio/music_nursery_rhyme.mp3`): [Nursery Rhyme](https://freesound.org/s/221674/) by PMBROWNE — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/); also credited on its Community card (`metadata.credits`) and in its `audio/CREDITS.md`
- **The win applause in Tilly and Isolation** (`audio/win_applause.mp3` in each, mixed under the win sting by `scripts/make_win_applause.py`): [SW_DHBP_Applause_3](https://freesound.org/s/33564/) by jppi_Stu — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Tilly's footsteps, and The Harvest's in the Gut** (`scenarios/tilly-and-the-attic-door/audio/steps/rug_step_1..6.mp3`, `scenarios/the-harvest/audio/steps/soft_step_1..6.mp3`): [Rug Doll Footsteps](https://freesound.org/s/757485/) by IENBA — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)

---

## License

TBD
