# Adventure Engine — CLAUDE.md

> **ALWAYS keep this file current.** After every structural change, new scenario, architecture decision, tech stack update, or design decision — update this file AND README.md. A new agent should be able to read this and contribute immediately. If you are an AI agent contributing to this project, you MUST update this file when your work changes anything documented here.

---

## What This Project Is

A **JSON-driven point-and-click adventure game engine** — "no-code adventure game builder." Authors write a single JSON file describing views, objects, items, puzzles, and an optional AI antagonist. The engine renders it as a playable Sierra-style adventure game (King's Quest V/VI aesthetic) in the browser.

**The pitch**: Drop a JSON file + background art into a folder, get a fully playable point-and-click adventure. No code required. The JSON format is the product.

---

## North Star (the mission — never lose sight of this)

This is becoming a **development platform for point-and-click adventures**, distributed through **Steam with deep Steam Workshop integration**:

1. **A scenario is a package**: one `scenario.json` plus a folder (or zip/tar) of images and audio. Nothing else. No code, ever, for a new scenario.
2. **Agent-generatable from scratch**: the docs must be complete enough that an AI agent handed a single file from this repo plus a human's theme prompt ("a haunted lighthouse in 1890s Maine") can produce an entire playable, soft-lock-free scenario on its own: story, rooms, puzzles, JSON, art prompts, audio prompts. Image and audio generation use third-party tools; everything else is the agent.
3. **Steam Workshop**: players browse, subscribe to and play community scenario packages; authors publish them.

Every change should move toward this: schema-driven features (rule 8), documentation an agent can follow cold, validation tools as the quality gate (`validate-scenario.mjs`, `softlock-search.mjs`), and a package format the engine can load from anywhere (`resolveAsset()`/`setAssetBase()`).

---

## Repository Layout

```
/
├── CLAUDE.md                     ← YOU ARE HERE: the project bible for AI agents
├── README.md                     ← Public-facing overview (KEEP IN SYNC)
├── ADVENTURE_BUILDER.md          ← The builder's guide (KEEP IN SYNC)
├── TECHNICAL_DEEP_DIVE.md        ← Engine internals, deep reference (KEEP IN SYNC)
├── CONTRIBUTING.md               ← How to run the checks, branches and PRs, the commit format
├── .gitmessage                   ← Commit message template (git config commit.template .gitmessage)
├── .github/workflows/ci.yml      ← CI on every push and PR: tsc, Vitest, tool and advkit tests, the desktop Steam bridge tests, docs lint, the validators, the route checks, the showcases' and Halfmoon Ledge's make.py checks (Halfmoon's proof too), build
├── client/                       ← React 19 + TypeScript + Vite 6: the engine and the player
│   ├── src/
│   │   ├── engine/               ← Pure TS, no rendering
│   │   │   ├── types.ts          ←   Types matching docs/SCENARIO_SCHEMA.md
│   │   │   ├── ScenarioEngine.ts ←   State machine: load JSON, conditions, effects, clock, patrols, meters, undo
│   │   │   ├── walkable.ts       ←   Click-to-walk geometry (exact shortest paths)
│   │   │   ├── introTimeline.ts  ←   Intro cinematic timing
│   │   │   ├── assetResolver.ts  ←   resolveAsset()/setAssetBase()/registerPackage(): every asset URL goes through here
│   │   │   ├── lines.ts, wearables.ts ← object.line geometry (traverse.along) and wearables on a sprite set's anchors
│   │   │   ├── particles.ts      ←   view.particles simulation (seeded, pure; ParticleCanvas.tsx draws it)
│   │   │   ├── passwords.ts      ←   setting.passwords helpers (code matching, a password's effects, the reached list in localStorage)
│   │   │   └── *.test.ts         ←   Vitest suites (walk, patrol, vents, v6route, cutscene, clock, pose, hiding, journal, exits, …)
│   │   ├── components/           ← React UI
│   │   │   ├── ScenarioPlayer.tsx   ← Game orchestrator: verbs, items, subtitles, HUD, sound, end screen timing
│   │   │   ├── ScenarioLoader.tsx   ← Splash (the title glowing on the painting, click to begin), then the main menu: two doors (Play an adventure → the lobby; Build your own → Build page), Sound / Credits / Exit pills; the Play page is the lobby (LobbySeats: the seat bar and Invite; LobbyDock: the pick and Begin for everyone, or Waiting / Rejoin; a card's Choose or Suggest with friends in, Play alone), the adventures in one row, then a Steam Workshop placeholder tile (WorkshopCard) at the far right; `?lobbyDemo=host|guest|rejoin` shows a sample lobby on the dev server; styles in menuStyle.ts (glass, gold, Fraunces and Inter from @fontsource); the Play door's painting is cut from the splash by tools/make-menu-door.py
│   │   │   ├── GalleryLife.tsx      ← The splash painting's quiet life (lighthouse beam and rare lightning, galaxy twinkle, glints, bubbles, fireflies, smoke, candle and lantern flicker; on our three games the attic lamp, the satellite's blink and the cell's bulb), anchored to each painting through the cover crop
│   │   │   ├── AdventureCard.tsx    ← The one card every adventure is shown with (+ AdventureChip, ConstructionNotice; the lobby's action button, pick and suggestion tags; cover_video plays on hover; `metadata.tags` as one line of family-coloured chips, all of them in About; a small ★ Showcase badge on the Showcase adventures, shown only when the grid also holds another; a shipped adventure's `metadata.highlight` in the same spot (Wren: "★ First community adventure"; never read from a package); the maker line is `made_by`, else "By <author>", else "Made with Adventure Engine"; Continue from a save: `saves.hasSave`)
│   │   │   ├── AdventureCarousel.tsx ← The Play page's row when there are more than three adventures: three in view, the next faded at the right edge, turning on its own every 6.5 s (held while hovered or focused, still under reduced motion), arrows, dots, arrow keys; the lobby's pick kept in view; three or fewer and phones get the plain row
│   │   │   ├── BuildMatrix.tsx      ← Build page capability map (genres × building blocks × effects/conditions/patterns; a chip or block with a clip plays it)
│   │   │   ├── BuildClips.tsx       ← The Build page's "See it in action" gallery (a tile per capability, by family, with a filter and a search; a tile opens large with its JSON and its schema link) and the map's clip previews (client/public/menu/clips/index.json)
│   │   │   ├── BuildDemos.tsx       ← The gallery's animated diagrams (SVG + CSS): meters, cycles, first match vs last match, combinations, co-op cursors…, drawn from each tile's data
│   │   │   ├── GameView.tsx         ← Background, hotspots, sprites, character, camera
│   │   │   ├── ObjectRunner.tsx     ← move_object runs (a sprite object drawn along its path)
│   │   │   ├── CharacterSprite.tsx, SpriteObject.tsx (+ glow), TalkOverlayPatch.tsx, Mouth.tsx, TetherLine.tsx, ObjectLineEl.tsx
│   │   │   ├── CctvFeed.tsx         ← view.cctv feeds and object.screen_feed monitors
│   │   │   ├── ParticleCanvas.tsx   ← view.particles (back and front canvases inside the camera)
│   │   │   ├── DialogueOverlay.tsx, PortraitFrame.tsx, CloseupOverlay.tsx, Journal.tsx, EndScreen.tsx
│   │   │   ├── KeypadWidget.tsx, RhythmWidget.tsx   ← Puzzle widget overlays
│   │   │   ├── PasswordScreen.tsx   ← setting.passwords: the password screen (card Code button, ☰ Enter a code; tiles sized to the longest code) and the reveal banner
│   │   │   ├── SaveScreen.tsx       ← setting.saves: ☰ Save game / Restore game (five slots and an autosave; saves.ts keeps them in localStorage)
│   │   │   ├── IntroCinematic.tsx, IntroSequence.tsx, EyeOpenTransition.tsx, TutorialCoach.tsx, VerbNudge.tsx
│   │   │   ├── InventoryPanel.tsx, ItemIcon.tsx, AmbientCanvas.tsx, NoiseIndicator.tsx, FitBox.tsx
│   │   │   ├── DocsViewer.tsx       ← In-app guide reader (?docs=builder|schema|art|hotspots|agent|tools, `#heading-slug` opens at a heading (GitHub's slugs); an "On this page" list; the menu's look over build.webp; a top bar under 760 px) (+ test)
│   │   │   └── DevPanel.tsx         ← ?dev tools panel
│   │   ├── App.tsx               ← ScenarioLoader → ScenarioPlayer (unloads a package when the game closes); the lobby (useLobby) starts shared games; ?coop=host|join&room= plays together in browser tabs
│   │   ├── coop/                 ← Co-op for up to four (host decides, followers replay; the host's game keeps time: its clock steps (`tick`) and timed work (`beat`: delays, sequence beats, a walk's end; ScenarioEngine.setTiming/hostRan) reach the others in order with its commands, each tick with the host's clock to the bit; a timed line's turn too (a line waiting for a voice is said when the host's voice ends, not this screen's), and work every game runs at once is no news when the host's word for it comes; the host's fingerprint goes out at rest whenever its state changes, after the clock steps so far, and a guest compares it as it arrives (exact: nothing of the host's after it is played yet); a state a guest asks for waits until the host's timed work is done (a state can't carry a delay under way), and a guest given a beat it doesn't have asks for one; a guest still busy after the host has twice said it is at rest, with nothing of the host's since, takes the host's state; no clicks in the room while it is faded to black or a close-up covers it; other players' cursors at half strength): protocol (checked messages), session, validate, stateHash, transport (tabs or Steam), lobby (seats, the host's pick, guests' suggestions, the mode: one driver or everyone drives, the game on), chat (the lobby's text chat: the host stamps, cleans, caps and rate-limits each line; LobbyChat.tsx on the Play page, ChatOverlay over a lobby game, T to talk) and useLobby (the Play page is a lobby: Invite, Begin together, back after a game; ?lobby=host|join&room= in tabs), CoopLayer (cursors that show the verb or held item and what a click would do; players chip with the wheel: pass, ask to drive, the host's mode switch; driver mode's suggestion marks), inviteSeat (the invited seat: spins only while Steam's invite window is open), the shared keypad (every key a host-ordered command), InviteCard (an invite while in a game or another lobby: asks, then leaves it cleanly and joins), CoopWaiting (the start gate: nothing starts, the opening included, until every lobby player has joined; co-op never skips an opening); tools/playthrough/coop-drift.cjs hunts desyncs (the guest driving, fast, patrols on, comparing what each screen shows); coop.cjs plays a route across two tabs (keypad keys go round the players; `--mode driver|free`, driver passing the wheel to each step's player; each step waits until no screen has timed work left, then every screen must show the same room, hero spot, sprites, subtitle, dialogue, items and chip, screenshots in `--out` on a mismatch, a guest taking the host's state counted as a mismatch (with why it asked), a close-up still up closed by a click first, a waitcycle from the phase's start, and the end card's voice clips in the same order on each), lobby.cjs the lobby flow
│   │   ├── packageLoader.ts      ← Opens a .zip adventure package (fflate) or a bare scenario.json (+ test)
│   │   ├── saves.ts (+ test), spriteGrain.tsx (+ test) ← saved games (Save/Restore/Continue); setting.sprite_grain's paper-grain SVG filter
│   │   ├── audioBus.ts, fullscreen.ts, itemCursor.ts, cursors.ts, pixelArt.ts
│   │   ├── talkSignal.ts, talkOverlay.ts (+ test), subtitleBand.ts (+ test), clickAction.ts (+ test: what counts as the same click), screenPower.ts (+ test: a screen_feed's power-on warm-up), heroSheets.ts (+ test: the hero's sheets kept painted while a pose stands in for him)
│   │   └── App.css
│   ├── public/
│   │   ├── scenarios → ../../scenarios   ← Symlink: Vite serves scenario folders
│   │   ├── guide/                ← Symlinks for the in-app reader: ADVENTURE_BUILDER.md, docs/*.md, AGENT_GUIDE.md (the scenario-builder SKILL.md), TOOLS.md (tools/README.md)
│   │   ├── menu/                 ← Menu paintings (splash.webp, community.webp, build.webp), the Build page's clips (clips/, from tools/make-build-clips.mjs), the title theme (music/, from tools/make-menu-music.py), UI sounds (sfx/, from tools/make-menu-sfx.py), the owner's originals (source/)
│   │   └── editor.html           ← Standalone visual editor (/editor.html: hotspots, sprites, shadows, Floor tab with save)
│   ├── vite.config.ts            ← Also the dev server's /__editor/walk-area save and /__editor/new-scenario endpoints
│   └── package.json
├── desktop/                      ← The desktop app (docs/STEAM.md): Electron; main.cjs serves client/dist at app://game, the showcases and local adventure folders (a virtual /scenarios/manifest.json), with a strict CSP and every permission denied; steam.cjs + preload.cjs: Steam lobbies and P2P (steamworks.js 0.4.0, test app 480) as window.adventureSteam, members only, a guest trusting only the host it joined, every Steam call bounded (20 s) and no IPC answer ever rejecting; tests: `npm test` (plain Node, fakes for Electron and steamworks.js: steam-unit, steam-lifecycle, steam-lobby, steam-p2p, preload-unit; shared steam-harness.cjs; CI runs it) and `xvfb-run -a npm run smoke` (those plus smoke and bridge in real Electron); scripts/package-win.cjs builds dist-desktop/AdventureEngine-win32-x64.zip (Windows x64, from any OS)
├── scenarios/
│   ├── manifest.json             ← The scenario ids the menu lists (the three showcases, Wren, Halfmoon Ledge, the Millpond and Follow the Water)
│   ├── the-harvest/              ← Flagship sci-fi horror (see Current State)
│   ├── tilly-and-the-attic-door/ ← Kids' one-room escape
│   └── blackmarsh/               ← Pixel-art prison break (generator: scripts/build_scenario.py runs scripts/parts/, one file per room; floors from masks: scripts/build_floors.py → backgrounds/floor_masks/, scripts/floors.json)
│   ├── follow-the-water/         ← Nine-screen jungle survival in 480x270 pixel art (generator: scripts/build_scenario.py; art: build_rooms.py, build_sprites.py, build_floors.py)
│       (each: scenario.json, design.md, backgrounds/, sprites/, items/, audio/, covers/, scripts/ with make.py + README.md)
├── docs/
│   ├── SCENARIO_SCHEMA.md        ← THE schema spec: full JSON reference, patterns
│   ├── ARCHITECTURE.md           ← Engine architecture (diagrams in docs/images/)
│   ├── ART_GUIDE.md              ← How to make art: prompts, keying, sizing, placement, pixel-art games
│   ├── HOTSPOT_POSITIONING_GUIDE.md ← Image pixels → 960x720 hotspots
│   ├── WALKABLE_AREAS.md         ← Click-to-walk design notes
│   ├── SPATIAL_MOVEMENT_DESIGN.md ← Deferred spatial-movement design
│   ├── STEAM.md                  ← The Steam plan: the Electron app, Workshop (package → item, tags, the publish gate), co-op for up to four cursors (host decides, followers replay), cloud saves, achievements, the store, milestones
│   ├── HISTORY.md                ← The project's build log (everything that used to be "Current State")
│   └── images/
├── tools/                        ← Node and Python tools (index: tools/README.md)
│   ├── validate-scenario.mjs     ← Referential/schema lint (run before every commit that touches a scenario)
│   ├── softlock-search.mjs       ← Exhaustive soft-lock search over the real engine; --milestones, --hint-trail, --cache (--cache-status), --profile, --emit-skip (+ tools/test/)
│   ├── pack-scenario.mjs         ← Scenario folder → packages/<id>.zip (validator-gated, PNG/audio compaction)
│   ├── scenario-files.mjs        ← Which files a scenario references (shared by pack and validator)
│   ├── new-scenario.mjs          ← Scaffold a winnable one-room scenario (--generated: a script-built package)
│   ├── puzzle-graph.mjs          ← Main puzzle chain as a Mermaid chart
│   ├── preview-hotspots.mjs      ← Render a view with hotspots/sprites/floor drawn on (--image, --grid, --floor, --ghosts, --clean; --check [--mask] proves a floor)
│   ├── check-pixel-art.py        ← Pixel-art games: every picture in whole, flat game pixels (exit 1 if not)
│   ├── review-check.mjs          ← A panel round's quoted word fixes (cuts, rewrites) checked against scenario.json (+ tools/test/)
│   ├── check-docs.mjs            ← Docs drift lint: retired facts must not come back; schema docs in step with types.ts; the Build page's numbers counted from BuildMatrix's lists, in step with schema-keys.json; one repository name everywhere (client/package.json's `repository`); the agent-guide sections the Build page's prompt names still exist; each FEATURES.md row's ids are in its "Built by" module (a driver generator read with its parts folder); no studio, series or console names in the README or a card's words (+ tools/test/)
│   ├── make-menu-music.py, make-menu-sfx.py ← The menu's title theme (mastered from the owner's recording) and UI sounds
│   ├── make-readme-hero.py       ← README.md's first picture: a scene from each showcase cut on a slant like the card covers
│   ├── make-readme-panel.py      ← README.md's review-panel chart (scores by round from reviews/, the seven panelists)
│   ├── lint/, schema-keys.json   ← The validator's lint modules (unknown keys, exit verbs, fair hunt, reveals, pose fit, stand spots; accept.mjs: warnings accepted by class and count for --strict; + tools/test/lint.test.mjs) and the key map built from types.ts
│   ├── arrival-spots.mjs         ← Fill set_view "at" for doors into walking views
│   ├── cover-video.mjs           ← A card's hover loop: films the cover's panels live in the game (metadata.cover_video)
│   ├── make-build-clips.mjs      ← The Build page's gallery: one tile per capability from all five games (clips filmed live, stills, diagrams), each tile's JSON read from its scenario.json; --index (no browser), --check (snippets, doc headings, files, the 12 MB budget)
│   ├── check-package-in-browser.cjs, check-talk-overlay-in-browser.cjs ← Playwright package checks
│   ├── playthrough/              ← Shared review harness: play.cjs, route-check.mjs (the route in Node, no browser; CI), tour.cjs, footsteps.cjs (steps vs walk frames), menu.cjs (the menu and splash suite), audio_facts.py, script_dump.py, walkthrough.py
│   ├── advkit/                   ← Shared, tested Python build kit (scenario.py, sprites.py, keying.py, edits.py, imagegen.py, pixgrid.py, floors.py, voice.py, wiring.py, refs.py, cover.py, anchors.py, runbook.py, walk.py, progress.py: the progress dashboard's status file; tests/)
│   ├── chiptune.py, sfx.py       ← Music from JSON songs; stand-in effects and room beds
│   ├── optimize-png.py           ← Pixel-identical PNG shrinker used by pack-scenario
│   ├── process-chromakey-sprite.mjs, splice-sprites.mjs ← Sprite keying and splicing
│   └── generate-voiceover.mjs, generate-intro-speech.mjs ← ElevenLabs TTS batch tools (API key)
├── reviews/                      ← Review panel results per game component (the three scenarios and `menu`; round-N.json, latest.json) for the dashboard
├── .claude/skills/
│   ├── scenario-builder/SKILL.md ← The agent guide to building a scenario (+ examples/snowbound-observatory/; progress/index.html: the one-page progress dashboard every build keeps)
│   └── review-dashboard/SKILL.md ← Runs the nine-persona panel and refreshes the dashboard
├── packages/, playthrough-out/   ← Build output (git-ignored)
└── .gitignore
```

Each showcase's `scripts/README.md` lists every build script with what it reads and writes; its `make.py` runs them in order.

---

## Self-Maintenance Rules for AI Agents

When you contribute to this project, follow these rules:

1. **Update CLAUDE.md** when you change the repo structure, add/remove files or folders, change the tech stack, make architecture decisions, add scenarios, or change the coordinate system / schema
2. **Update README.md** when you change anything user-facing: repo structure, getting started instructions, scenario list, roadmap items, tech stack
3. **Update ADVENTURE_BUILDER.md** when you change anything a scenario author needs to know: schema fields, supported features, verbs, coordinate system, asset formats, registration process
4. **Update TECHNICAL_DEEP_DIVE.md** when you change engine internals: ScenarioEngine behavior, new condition/effect types, component architecture, rendering pipeline, build config
5. **Keep the scenario list current** in both CLAUDE.md and README.md when adding or removing scenarios
6. **Update "Current State"** section below when completing work
7. **Never let docs drift from reality** — if you see something outdated, fix it
8. **Everything must be schema-driven** — never hardcode scenario-specific behavior in the engine. All game logic comes from the JSON. A third-party dev must be able to create a complete scenario package without writing code.
9. **Maintain hotspot positioning accuracy** — when adding or modifying object positions in any scenario JSON: (a) check the actual background image dimensions, (b) apply the correct conversion formula (`json_x = img_x × (960/IMG_W)`, `json_y = img_y × (720/IMG_H)`), (c) validate bounds (`x+w ≤ 960`, `y+h ≤ 720`), (d) verify with debug mode when possible. Position is **top-left corner** of the hotspot box. See ADVENTURE_BUILDER.md "Coordinate System" for the full guide.
10. **Always trim processed sprite PNGs** — when processing chroma-key sprites: (a) convert webp→png with ImageMagick (`convert in.webp in.png`; node-canvas may not read WebP), (b) run through `tools/process-chromakey-sprite.mjs` with `--padding 0 --threshold 110` (despill is on by default and removes blue/purple edge fringe), (c) for single-frame sprites, additionally run `convert sprite.png -trim +repage sprite.png` to remove any remaining transparent border, (d) update frame_width/frame_height in the JSON to match the trimmed dimensions, (e) check the result composited on both a dark and a light backdrop. Tight bounds ensure proper shadow rendering. Never use padding > 0 unless there's a specific reason.
11. **Art follows `docs/ART_GUIDE.md`** — backgrounds are painterly gouache; sprites and item icons are **VGA pixel art matching the player character's fidelity** (the most common rejection is "too painterly"). Use the guide's prompt template (pure #0000FF background, no blue in the object, no cast shadow), size with `scale = desired_screen_px / frame_height`, remember sprite `position` is **bottom-center** (plain hotspots are top-left), give crafted items their own combined icon, and screenshot the result in the running game next to the character before calling it done.
12. **Schema first** — every new capability starts in `docs/SCENARIO_SCHEMA.md` and `client/src/engine/types.ts`, then the engine, then scenario JSON. If something can already be expressed in the schema (it usually can), use it instead of adding engine code. Item IDs are not object IDs: `use_item`/`has_item`/`combinations` take the **item** ID (`severed_neural_tendril`), never the world object that yields it (`neural_tendril_sample`). Item consumption is always explicit (`remove_item`, `consumes: true`); see "Item Consumption" in the schema doc.
13. **No soft-locks** — before adding any `remove_item`, `consumes: true`, irreversible `set_state`, or one-shot dialogue choice, check every place that item/flag/state is required later. Re-run the validator and the state-space soft-lock search (see "Key Commands") after puzzle changes. The search can't see screen positions, so also keep every required pickup on-screen (the validator warns on off-canvas anchors).
14. **Rooms that belong together follow the vent-maze recipe** — `docs/ART_GUIDE.md` → "Case Study: The Vent Maze". In short: (1) attach one approved background as a reference image to every prompt AND describe it literally in a style paragraph; (2) place every feature by its hotspot as frame fractions ("from about 20% to 70% down"), including clear floor where the character stands; (3) say "no people, no living creatures (the remains are scenery)" instead of "no characters"; (4) review the raw image with `tools/preview-hotspots.mjs --image` and refit boxes, character spot and light positions to the painting; (5) make interchangeable screens as numbered EDITS of one hero frame ("Keep EVERYTHING identical … change ONLY: 1) 2) 3)") plus an anonymity clause; (6) mirror for right-handed variants (and mirror their hotspots); (7) reuse one hotspot geometry across generic screens; (8) design the layout around the frame classes you have; (9) generate cells/maps/hints from data with scripts; (10) verify with the validator, soft-lock search and a browser walk.
15. **Never hand-edit duplicate keys into JSON** — when applying editor exports, replace an existing `shadow`/`sprite` block instead of adding a second one. Duplicate keys parse without error and the *last* one silently wins.
16. **Floors are open floor only** — the player is always drawn over the background, so a `walk_area` that reaches behind a table, pipe, pod or hatch lip makes him look like he is standing on it. Make every floor from a floor mask (`backgrounds/floor_masks/<view>.png`: `advkit.floors.floor_mask_from_painting` flood-fills it from seed points, with `exclude` boxes for furniture top to base; or the owner paints one) and trace it with `walk_area_from_mask` (edges about 14 screen px inside the painted floor, more sideways for a wide stance), leave exits off the floor, and prove every floor with `node tools/preview-hotspots.mjs scenario.json <view> --check --mask <mask> --clean --ghosts` (exit 1 lists every bad spot; every ghost must stand on the floor). Full rule: SCENARIO_SCHEMA → Walkable Areas; method: ART_GUIDE → Floor Masks.

### Commits and branches

- `main` is the default branch. Work on a short-lived branch and merge into `main` by pull request once CI (`.github/workflows/ci.yml`) is green. Never rewrite `main`'s history.
- Commit messages follow Conventional Commits (`CONTRIBUTING.md`, template `.gitmessage`): `type(scope): imperative summary`, at most 72 characters, and a body wrapped at 72 that says why. Types: `feat fix refactor perf test docs build ci chore`. Scopes: `engine player menu editor tools advkit validator softlock harvest tilly blackmarsh docs repo ci`.
- Small logical commits. Before pushing, run what CI runs (CONTRIBUTING → Run it); a scenario change also needs the validator and, after a puzzle change, the soft-lock search (rule 13, Key Commands).

---

## Tech Stack

| Layer | Technology | Notes |
|-------|-----------|-------|
| Frontend | React 19 + TypeScript 5.7 + Vite 6 | DOM rendering (positioned divs on painted backgrounds); a canvas only for ambient lighting |
| Game engine | TypeScript `ScenarioEngine` | Pure state machine, no rendering; Vitest unit tests (`npm test`) |
| Packages | fflate 0.8.2 | Unzips adventure packages in the browser |
| Docs in app | marked | Renders the guides in `DocsViewer` |
| Tooling | Node 20+, Python 3 (Pillow, NumPy, OpenCV), ffmpeg, Playwright | Validator, soft-lock search, build scripts, browser suites |
| Pictures | Google Gemini (incl. Nano Banana edits) | Made by the owner from the agent's runbook prompts, or by the agent through the Gemini API (`tools/advkit/imagegen.py`, the owner's key as a network secret; billed per picture, kept small: agent guide → Making the Pictures Yourself) |
| Voices and sound effects | ElevenLabs (Eleven v4) | Through the ElevenLabs connector; one take per line |

---

## Architecture

**Today**: a thick client. `ScenarioEngine` runs entirely in the browser: it loads the scenario JSON, keeps all game state (flags, object states, items, view, game clock, meters, patrols, checkpoints, journal), evaluates conditions and applies effects. React renders it. No server is needed to play. Every asset URL is built by `resolveAsset()`, so a scenario plays the same from `/scenarios/<id>/`, a CDN, or a dropped `.zip` package (blob: URLs via `registerPackage()`).

**Later (planned, no code yet)**: a tooling server, likely Spring Boot (validation, playtesting, editor API, save sync); the engine stays client-side. An early multiplayer WebSocket prototype in `server/` was removed in the v0.1.0 tidy-up (it is in git history). Details: `docs/ARCHITECTURE.md`, `TECHNICAL_DEEP_DIVE.md`.

---

## The Scenario JSON Format

The complete spec is `docs/SCENARIO_SCHEMA.md`. Key concepts:

### Coordinate System
- **960x720 coordinate space**; an object's `position` is the **top-left corner** of its hotspot box. Sprite `position` is **bottom-center** (the feet).
- Backgrounds can be any resolution (1376x768, 1920x1080 are common), drawn with `object-fit: cover` into a 960x540 viewport (`SCALE_X = 1.0`, `SCALE_Y = 0.75`).
- **Image → JSON**: `json_x = img_x × (960 / IMG_W)`, `json_y = img_y × (720 / IMG_H)`. **Bounds**: `x + width ≤ 960`, `y + height ≤ 720`.

### Building blocks
- **Views**: screens (rooms or close-up sub-views with `back_label`), each with a background, objects, optional `walk_area` floor, character placement, sound, lighting, hints.
- **Objects**: hotspots with interactions; optional `sprite` (animated sheet, shadow, `talk_overlay`, `fade_in`/`fade_out`, `frame_sounds`: a sound as a frame shows), `walk_to`, `layer`.
- **Interactions**: verb + `when` conditions → `then` effects. The **first** matching interaction wins (hints are the opposite: the **last** matching hint wins).
- **Items** and **combinations** (two items → a new one; `consumes`, `voice`, `then`).
- **Flags**, **object states**, **phases**, **events** (condition- or clock-triggered, edge-triggered, `one_shot`), **win/lose conditions**.

### Verbs
No verb buttons. Right-click cycles **look → move → hand → talk** (default look), each with its own pixel-art cursor (`client/src/cursors.ts`). `setting.simple_verbs` adds a smart "auto" verb (Hand if the thing answers to it, an exit if it is one, else Look). Selecting an item and clicking a thing runs `use_item` (item id, never the object id); a try that only gets a line keeps the item in hand for the next try (`itemUseActs`). `hand` falls back to legacy `take`. Every click gets feedback; `setting.fallbacks` (and `view.fallbacks`) give the catch-all lines in the hero's voice.

### Conditions (28 types in the engine)
`flag_is` (no `value` = `"true"`), `flag_not`, `object_state`, `object_visible`/`object_hidden` (shown now: `hide_object`, `visible_with`, `visible_when`), `has_item`, `not_has_item`, `item_count`, `view_is`, `not_in_view`, `phase_is`, `is_hiding`, `not_hiding`, `noise_above`, `noise_below`, `time_after`, `time_before` (game clock), `widget_solved`, `meter_below`, `meter_above`, `cycle_is`, `patrol_near`, `patrol_active`, `pursuer_near`, `checkpoint_is`, `killer_is` (**stub: always false**), and the composites `all_of`, `any_of`. SCENARIO_SCHEMA → Conditions has 25 table rows (meter_below/above share one) plus the two composites; 24 of them work.

### Effects (44 types in the engine)
- **Words and story**: `message` (`style`: radio, comms, telepathic; `voice`, `spoken`, `lock_input`, `journal`, `portrait`, `position`), `random_message`, `show_dialogue`, `show_closeup`, `play_cutscene` (a named `setting.cutscenes` cinematic; `wake: true` ends a prologue).
- **State**: `set_flag` (`add`: a counter, e.g. the day number on the status chip), `set_state`, `add_item`, `remove_item`, `transform_item`, `equip_item`, `unequip_item`, `advance_phase`, `add_score`, `conditional_effect`, `delay_then` (`chain`), `sequence` (beats that wait for each other's voices, or fire `at_voice` seconds into one), `trigger_event` (**no-op**).
- **World and staging**: `set_view` (`at`, `walk_in`, `sound`), `show_object`, `hide_object`, `move_object` (run a sprite object along a path: `seconds`/`speed`, `facing`, `hide_at_end`, `fade_out`, `then`; state jumps to the end, the player draws the run), `set_animation`, `play_animation`, `set_character`, `traverse` (carry the hero along a path; `from_here` walks him there from wherever he stands, not at all if he is there; `front` occluder, `hide_at_end`, `then`), `play_pose` (poses in the hero's place: `object`+`seconds` or `steps` (a step's `sound` and `effects` as it shows, `at_frame` for a frame in), `also`, `instead_of` (hidden for the pose, back after), `hide_player`, `then`), `start_hiding` (`object`, `at`; `steps` show him getting in, `then` runs once he is in, only if still hiding; the pose object's `exit_steps` show him getting out before a walk, presentation only), `stop_hiding`, `camera_zoom` (push the camera in on a point), `visual_cue` (`cue`: shake, red_pulse, flash, flicker, dim, and `fade_to_black` with `seconds`/`hold`/`fade_back`), `play_sound`, `open_widget`, `game_over` (`reason`, `title`, `sound`, `voice`, `image`, `celebrate`).
- **Pressure**: `add_noise`, `set_noise`, `meter_add`, `meter_set`, `meter_transfer`, `set_checkpoint`, `clear_checkpoint`, `pursuer_divert`, `pursuer_reset`, `sense`.

SCENARIO_SCHEMA → Effect Types has 43 rows (`equip_item`/`unequip_item` share one); 42 work. The Build page's numbers (`BUILD_NUMBERS` in `ScenarioLoader.tsx`) are counted from `TOOLBOX` in `BuildMatrix.tsx`; `node tools/check-docs.mjs` fails if its lists miss a type in `tools/schema-keys.json` or these two counts drift.

### Other systems (each one line; full spec in SCENARIO_SCHEMA)
- **Puzzle widgets**: `keypad` (glyph, text or colour keys, `reference` picture, never locks) and `rhythm` overlays; other widget types are specified but not rendered.
- **Walking**: `walk_area` floors, `blocked`, `depth_scale` (vertical or `far_at`/`near_at`), `walk_area_variants`, arrival spots, `walk_in`, footsteps, paced motion, `look_range` (a Look on a small detail from too far walks him into range first; object, view or `setting` default, off unless set, `false` = anywhere), `talk_range` (the same for Talk: he walks up to a person first), `interaction.in_place` (a click answered where he lies, without getting him up) (→ Walkable Areas, Look range, Talk range).
- **Characters**: sprite sets with per-set frame size, `standup`/`idle`/`walk`/`talk` conventions, `talk_overlay` mouth patches, `mouth` points, `lip_sync`, `talk_facing` (side-on or to camera for his own lines instead of his back; `"camera"` also from a side with no talk frames), shadows, tether (→ Character Sprite).
- **Game clock and patrols**: `setting.clock`, `patrols` with warnings, `warn_cue`, hiding, `on_caught` grace (→ Patrols and the game clock).
- **Vent systems**: meters, cycles (`sync_cycle`, `frame_when`), checkpoints (Restart from…), pursuers, sensing patrols, player actions (→ Meters … Rhythm widget).
- **Cinematics**: `setting.intro_scenes`, `setting.cutscenes`, `setting.prologue`, `setting.wake`, `enter_camera`, `camera_drift` (→ Intro Cinematic, Cutscenes and a playable prologue).
- **Who speaks**: `message.speaker`/`show_dialogue.speaker` + `setting.speakers` (each speaker's portrait once, `variants` by condition); `advkit.voice.stamp_speakers` names recorded lines from the voice cues (→ Portraits).
- **Derived visibility and endings**: `object.visible_with`/`visible_when` (a part that goes with another), `game_over.epilogue` (card parts by condition; `voice_parts: true` says the reason and then each shown part with its own take).
- **Saved games**: `setting.saves` (default on): ☰ Save game / Restore game (five slots, an autosave on each room change and score), Restore on a death screen, Continue on the card (`client/src/saves.ts`, localStorage).
- **Fallbacks**: `setting.fallbacks`, `view.fallbacks`, `object.fallbacks` (a person answers any item in his own voice) and `items[].fallback` (an item's own line for things it doesn't fit); object, then item, then view, then setting; `{item}`/`{object}` read mid-sentence (lower case keeping possessives, or `name_in_line`), `{Item}`/`{Object}` as named; `advkit.scenario.obj(fallbacks=)`; the item-coverage lint warns on people under 50%).
- **Presentation**: ambient lighting and `lighting_variants`, `view.particles` (shooting stars, twinkles on the painting's own stars, drifting motes, sparks, flashes; regions, `when`, back/front layer, pixel-grid in pixel-art games, still under reduced motion), `view.cctv` and `object.screen_feed` (`power_on`: a dark screen warms up, line, static, picture), portraits, `setting.pixel_art`, subtitles (`subtitle_style` soft/band/box, `message.speaker`, `subtitle_max_lines` default 1, `subtitle_scale`, `subtitle_avoid`), journal, score (`max_score`, `score_format`), end-screen pictures, `exit_hints`, `item_tab_pulse`, tutorial (`style: "nudge"`) and `verb_nudge`, sounds and music (`setting.sounds`, `music`, `music_variants`: another piece while a condition holds, `ambient_audio`), `sprite.sequence` (the frames an object sprite loops, in order), `setting.sprite_grain` (paper grain on flat sprite art in a painted room; a view overrides, `sprite.grain: false` opts out; never in pixel art), `item_tip` `{text, voice}` (a voiced item tip).
- **Hints**: per-view `hints`, progressive, optionally voiced (the top-level timed `hints` array is not read).
- **Testing**: `setting.dev_skip` buttons under `?dev` only (left out of packages); the soft-lock search can start from them.
- **Passwords**: `setting.passwords` (`id`, `title`, `code`, `effects` and/or `from_dev_skip`, `reveal_when`): SNES-style codes a player types on an adventure's card (**Code**) or in the ☰ menu (**Enter a code**) to start a fresh game at a milestone, shown to him when he reaches it (banner unless `setting.passwords_banner: false`, pinned in the journal, ☰ → Codes; remembered per adventure in localStorage). Packed (a `from_dev_skip` copied in). The opening is skipped; the effects run as a `dev_skip`'s do (`startFromPassword`). Codes: 4-12 of A-Z and 2-9, matched without case, spaces or hyphens. Every showcase has one per proven milestone (→ Passwords).
- **Metadata for cards**: `cover` (one room per card, the first screen as the game starts, fading into the card's dark: `advkit.cover` `layout: "card"`, drawn as played by `room_as_played`), `cover_video` (the hover loop), `tagline`, `difficulty_rating`, `play_time`, `made_*`, `credits`, `status: "under_construction"` + `status_note`, `generated_by`, `showcase` (the three Showcase adventures: a small ★ Showcase badge), `tags` (`"theme: …"`, `"feature: …"`, `"style: …"` or plain: chips on the card, later the Workshop tags; at most 10, 24 characters each, `tools/lint/tags.mjs`).

---

## Engine Implementation Status

Usage counted across the three live scenarios (H = The Harvest, T = Tilly, B = Blackmarsh), Dec 2026.

### Conditions

| Condition | Engine | Used by |
|-----------|--------|---------|
| `flag_is`, `flag_not`, `object_state`, `has_item`, `not_has_item`, `view_is`, `all_of`, `any_of` | Yes | H T B |
| `time_after`, `time_before`, `cycle_is`, `patrol_near` | Yes | H B |
| `not_in_view`, `phase_is`, `meter_above`, `patrol_active`, `pursuer_near` | Yes | H |
| `is_hiding`, `not_hiding`, `object_visible` | Yes | B |
| `meter_below`, `checkpoint_is`, `widget_solved`, `item_count`, `noise_above`, `noise_below`, `object_hidden` | Yes | none |
| `killer_is` | Stub (false) | none |

### Effects

| Effect | Engine | Used by |
|--------|--------|---------|
| `message`, `set_flag`, `set_state`, `add_item`, `remove_item`, `show_object`, `hide_object`, `set_view`, `add_score`, `conditional_effect`, `delay_then`, `play_sound`, `start_hiding`, `traverse`, `game_over` | Yes | H T B |
| `set_animation`, `show_closeup`, `open_widget` | Yes | H T |
| `visual_cue`, `show_dialogue`, `camera_zoom` | Yes | H B |
| `set_character`, `transform_item`, `play_animation`, `play_cutscene`, meters (`meter_add/set/transfer`), checkpoints (`set/clear_checkpoint`), `pursuer_divert`, `pursuer_reset`, `sense`, `move_object` (the corridor cat runs off) | Yes | H |
| `play_pose` | Yes | T |
| `sequence` | Yes | H |
| `stop_hiding`, `random_message` | Yes | B |
| `add_noise`, `set_noise` (noise was cut from The Harvest), `advance_phase`, `equip_item`, `unequip_item` | Yes | none |
| `trigger_event` | No-op | none |

### Not built yet
- **Killer AI** (the `killer` block and `killer_is`): specified in SCENARIO_SCHEMA → Killer AI; patrols, pursuers and events cover the danger the live scenarios need.
- **Inline puzzle widgets** (dial, combination lock, toggle panel, sequence): specified, not rendered.
- **`trigger_event`**: no-op (condition events run on their own).
- **Steam / Workshop integration**: the package format works end to end (`pack-scenario.mjs` → Load an adventure file) and the desktop app plays the showcases and local adventure folders (`desktop/`); Steam itself (Workshop, lobbies, co-op) is not wired in yet.

---

## Scenarios

`scenarios/manifest.json` lists the three showcases, Wren and the Frozen Flame, The Light at Halfmoon Ledge, The Moon Fell in the Millpond and Follow the Water; the menu shows them on the Play an adventure page with one `AdventureCard` each.

| Scenario | Folder | What it is | Built by |
|----------|--------|-----------|----------|
| The Harvest | `scenarios/the-harvest/` | Flagship sci-fi horror (playable to the airlock; maze and escape being finished) | Hand-written JSON patched by ordered scripts (`scripts/make.py`) |
| Tilly and the Attic Door | `scenarios/tilly-and-the-attic-door/` | Kids' one-room escape, complete | Generator `scripts/build_scenario.py` |
| Blackmarsh Supermax | `scenarios/blackmarsh/` | Pixel-art prison break, art in, voices in progress | Generator `scripts/build_scenario.py` |
| Wren and the Frozen Flame | `scenarios/wren-and-the-frozen-flame/` | Cozy three-room dragon puzzle (15-25 min), the first scenario built outside the project: the owner's partner gave the menu's agent prompt to an agent and barely steered it (Dec 15 2026) | Package as received (its generator, named in `generated_by`, was not included; its card's one-room cover is ours, `scripts/build_cover.py`); its card wears "★ First community adventure" (`metadata.highlight`) |
| The Light at Halfmoon Ledge | `scenarios/halfmoon-ledge/` | Tiny one-room pixel-art puzzle (5-10 min): a lighthouse keeper on the 1890s Maine coast relights the lamp before a schooner hits the ledge; the first scenario whose pictures were all made by the agent itself through the Gemini API (`tools/advkit/imagegen.py`: 13 calls with a try-out and three replaced after round 1, about $0.84, listed in `scripts/prompts/pictures.json`), with 7 voiced payoff lines (383 ElevenLabs credits) (Dec 16 2026) | Generator `scripts/build_scenario.py` |
| The Moon Fell in the Millpond | `scenarios/moon-in-the-millpond/` | Two-room pixel-art fairy tale (10-20 min): the Moon has fallen into a millpond with the hiccups, a heron claims her as salvage, and Tamsin, the miller's girl, cures her with warm honey, pays his toll in minnows, sneezes the sleeping miller's nightcap off with a heron feather to become a "dreamer", and sings her up (a rhythm widget; the frogs can carry it). Built one-shot and timed by the agent (Dec 16 2026, 50 minutes): 10 Gemini pictures ($0.61), five voiced payoff lines (292 ElevenLabs credits), shows a rhythm puzzle, a wearable nightcap with capped pose twins, items that change, and a moon that rises on screen (`move_object` + `camera_zoom`) | Generator `scripts/build_scenario.py` |
| Follow the Water | `scenarios/follow-the-water/` | Nine-screen jungle survival (20-30 min), pixel art at 480x270: a 1953 mail pilot crashes in the Maya Mountains and follows the water to a river with real survival methods (termite-nest tinder, a green-bamboo pot, a liana hand line, ocote torches, white smoke and a signal mirror); Water and Energy meters that end in a collapse she recovers from, never a death; two people (Don Tito, a boatman) and a thieving capuchin. Every picture made by the agent through the Gemini API (about $1.90 of a $5 cap, `scripts/prompts/pictures.json`), 18 voiced lines (1,238 ElevenLabs credits) (Dec 16 2026) | Generator `scripts/build_scenario.py` |

**Retired**: the fourteen older design-era scenarios (no art, old verb mappings, never in the menu) were removed in the v0.1.0 tidy-up; they remain in git history before that release. A reference one-room escape for agents lives in `.claude/skills/scenario-builder/examples/snowbound-observatory/`.

---

## Visual Style

- **New scenarios are VGA pixel art on a 480x270 grid by default (owner, Dec 15 2026; raised from 320x180 on Dec 16 2026, "a little too jank", the '93 look)**: rooms, hero, sprites, portraits and icons on one grid, `setting.pixel_art` 480x270 (sprites at `scale: 2.0`), unless the builder asks for painted art. Halfmoon Ledge and the Millpond stay on the older 320x180; Follow the Water is on the 480x270 density (Dec 16 2026). Every picture is made in **the house style** (Follow the Water's, "absolutely perfect", owner, Dec 16 2026): an anchor room drawn from text with only a pixel-size reference, every other room and sheet drawn with it attached, the templates' slots filled per theme (ART_GUIDE → The House Style (Follow the Water); the agent guide's Art Style).
- **Backgrounds** in painterly games (The Harvest, Tilly) are 2D gouache in the style of 1990s Sierra King's Quest V/VI: visible brushstrokes, not photorealistic, 16:9 at 1920x1080, saturated colour even in dark scenes (shadows with blue/purple), one palette per scenario.
- **Sprites and item icons** are VGA pixel art matching the player character, NOT painterly.
- **Pixel-art games** (Blackmarsh) are real 1990 VGA pixel art end to end: `setting.pixel_art`, every picture read on its own pixel grid, never averaged or resampled (ART_GUIDE → Pixel-Art Games).
- Prompt templates, keying, sizing and placement: **`docs/ART_GUIDE.md`**. Every picture prompt ends with "no text, no numbers or labels"; for rooms say "no people, no living creatures" rather than "no characters" (rule 14).

---

## User Preferences

- **Java backend person** with Angular/React frontend experience — stick to this stack
- Pragmatic about security for POC — client-side state inspection is fine
- Wants Gemini prompts that work **first try** — be extremely specific about style, palette, lighting
- **Runbooks are complete and inline, every time** (the owner has had to repeat this): every step of an art or voice runbook stands on its own in the doc. The pictures to attach are embedded right in the step, in the order to attach them: masks, true-size references, room paintings and model sheets are uploaded into the doc. There is one complete, copy-ready prompt, never an opening, middle and closing to stitch together. The step ends with what to do with the result. Never write "the file I sent you", "the picture from Step N" or "attach what it says". When a step needs a picture that doesn't exist yet (an earlier step's result), embed it into that step as soon as it arrives. Keep a runbook to what's left: remove finished steps.
- Repository should be BEAUTIFUL, POLISHED, ACCURATE, CONSISTENT, ROBUST
- **Every ask of the owner carries its pictures inline, everywhere** (runbooks, reports, the dashboard, chat replies, review JSON): whenever something needs the owner (a picture, a recording, a choice), the pictures to attach are embedded right there, in the order to attach them, with one complete copy-ready prompt and what to do with the result. Never a bare file path, never "attach the room painting" without the painting. Only ask for what truly needs a human; do everything else first.
- **Work in parallel by default (owner, Dec 2026)**: keep sub-agents running on everything that is safe in parallel (one owner per file: content/generator, art, audio, each engine feature, docs, read-only reviews and audits), check in about every 40 minutes for newly unblocked work, and route later findings to the agent that owns them. The method is written for every builder's agent in the agent guide, "Work in Parallel: Sub-agents Make It Fast", and the Build page's agent brief points to it.
- **Next after Blackmarsh (owner, Dec 2026): The Harvest must be built purely on the engine.** It is the showcase, and the Builder persona marked it low (5.8) because so much of it is custom: a 2.4 MB scenario.json part hand-edited and part patched in place by a dozen one-off scripts that must run in order (build_vent_maze_v6, apply_voice_pass, wire_death_sounds, wire_footsteps...), bespoke Python pipelines that live only in its scripts/ folder, and effects no other builder could reproduce from the docs. The goal: every feature the player sees is a documented schema feature (grow the engine where a scripted trick stands in for a missing feature), one generator is the source of truth (like Blackmarsh's build_scenario.py on tools/advkit), reusable pipeline steps move into tools/advkit with tests, and a builder can read FEATURES.md and rebuild any moment from the docs alone. Start by listing every scripted patch and post-processing step and deciding for each: engine feature, advkit helper, or generator declaration. The full migration plan (script inventory, 14 engine proposals, advkit signatures, module layout, ~40 agent-days, first three steps) is `scenarios/the-harvest/ENGINE_PURITY_PLAN.md`. Known trap (fixed Dec 2026): a maze rebuild used to undo about 10 hand edits (vent items, the Keth-Vari's vent lines); they now live in vent_story_v6.py. Done so far (Dec 2026): the first floor and every whole-game part generated (`scripts/first_floor/`); E5-E8 (glow, line, foreground, wearables); no passes after the generators (the voice pass, death sounds and footsteps folded in, G3-G5); `advkit.edits`, `advkit.keying`, `advkit.wiring`.
- **The dashboard's improvements are cards a human can act on (owner, Dec 2026)**: every "how to raise the score" row on the Adventure Progress dashboard expands into a structured card: what and where, why it raises the score (gain, effort), who does it (agent or owner), its status, and for owner asks the pictures to attach shown inline in order, one complete prompt with a one-click Copy button, and what to do with the result. Never a wall of text, never a bare file path. The review-dashboard skill writes rows in that shape.
- **One adventure card, everywhere (owner, Dec 2026)**: every adventure (The Harvest, Tilly, Blackmarsh, community ones, packages) is shown with the same reusable card component, the same size and layout, a rich picture, and no special-casing: the showcase is not bigger and has at most a small badge. No separate list view. Any new place that shows adventures reuses that component.
- **Priority (Dec 2026): Blackmarsh first.** Drive Blackmarsh to completion and the highest rating it can reach: do every panel improvement that's worth doing without the owner, then hand the owner only what needs them, as an inline runbook.
- **The Adventure Progress dashboard is the single source of truth for asks and ideas (owner, Dec 2026)**: every art or voice ask, and every idea the owner raises that isn't built right away, goes on the dashboard as an improvement card (owner asks with their pictures uploaded and one copy-ready prompt; ideas titled "Big idea: …"), for every scenario, besides any chat reply.
- **Spend little on paid generation (owner, Dec 16 2026).** Gemini API pictures cost about $0.04-0.13 each and ElevenLabs credits are scarce: make no test or exploratory pictures, put many things on one sheet, use the cheapest model that does the job, fix small flaws in code, set a budget (`imagegen.py --budget`, `spent`), and voice only what matters most. Ask before a voice batch over about 1,000 credits, and leave the owner's reserve.
- **Every build keeps a one-page progress dashboard (owner, Dec 16 2026)**: rooms, runbook steps, spend against caps, counts, checks, issues and the cost to finish, on one screen with no scrolling, updated as each step starts and ends and around every panel round (agent guide → Progress Dashboard; `tools/advkit/progress.py` + `.claude/skills/scenario-builder/progress/index.html`). Follow the Water's is the model.
- **Every scenario opens with a short animated intro (owner, Dec 16 2026)**: about 10 seconds of `setting.intro_scenes` that show what happened (the plane flying over and crashing, The Harvest's harvester crossing the stars) with a sprite moving along a path or particles, a couple of stand-in sounds and an impact, at most a line of place and year; then land the player in the first room (the last beat ends on its painting), let them play, and finish. Never a fade in from black onto an unexplained room. Reuse existing pictures, generate it from the scenario's generator, keep it skippable. Agent guide → The Showcase Recipe → The Opening Cinematic; `validate-scenario.mjs --showcase` prints the opening row (a FAIL there is not yet a `--strict` warning, so the older showcases stay green until they get theirs).
- **Call the people who make adventures "builders"**, never "developers" (developer means engine work: the `?dev` panel, ARCHITECTURE.md).
- **Never ship a silent game.** Stand-in music (`tools/chiptune.py`) and effects and beds (`tools/sfx.py`) go in as soon as the rooms exist; real recordings replace them file by file.
- **When a generated picture is wrong, re-prompt; don't repair it in code.** Scripts are for keying, scaling, aligning and placing art. A wrong picture (painted background, cropped figure, extra scenery, numbers painted on, the wrong object) gets a rewritten prompt in its runbook step.
- **Building should feel like magic; the human's part is taste, not testing.** The owner supplies pictures, sounds and choices. The agent finds every problem first: it proves the scenario can be finished, audits the script three ways, plays it through in the browser with screenshots of every state, and checks the sound, all before calling it "ready for a first look". Never hand the owner something to debug.
- **The agent is a black box; the panel decides when it's done.** After building, run the nine-persona review panel (Critic, Adventure Veteran, Casual Player, Builder, Art and Sound Director, AI Agent, AI Skeptic, Game Designer, Film Director) on a real playthrough for three rounds, fixing between rounds, without the owner. Report with 🟢/🔴 at the top. The panel's work shows live on the Adventure Progress dashboard (https://claude.ai/artifact/FcnzYmZbEUNZL5xKTbiyAR): update its rows as each step starts and ends. The Art and Sound Director judges above all whether every sprite looks natural in its space, and lists any sprites the space still needs as owner asks with prompts. The AI Agent (added Dec 2026, owner's request) reviews each scenario as its own next job: how close an agent with one prompt and a few pictures and sounds would get to an 8 first try, where the docs and tools would let it down, and what engine, schema, advkit or validator change would make the next scenario easier (review-dashboard skill, "The AI Agent persona"). The AI Skeptic (added Dec 10 2026, owner's request) plays it as an anti-AI critic looking for reasons to dismiss it: art, writing and voice tells, padding, sloppiness, no point of view, and what feels hand-made (review-dashboard skill, "The AI Skeptic persona"). The Game Designer and the Film Director (added Dec 15 2026, owner's request: "a professional take on composition, setting up the player for things making sense with context, plenty of engagement along the way") judge setup and payoff, the engagement curve and structure, and composition, staging, rhythm and the emotional arc (review-dashboard skill, "The Game Designer persona", "The Film Director persona"). Green means every persona says ready and every persona scores 9 or more (until Dec 10 2026: the Critic 8 or more; the round results below were judged on that older bar). Ask the owner only for pictures or recordings the agent can't make, batched into the report. Full method: the agent guide, "The Review Panel".
- **9+ before anyone sees it (owner, Dec 10 2026):** showcases are judged harshly by anti-AI players; the panel has an AI Skeptic and green needs every persona at 9 or more.
- **Two gates (owner, Dec 16 2026): an 8 average before the owner plays it, near 9 before release.** Every scenario added to the menu (new or community) gets panel rounds, fixing between them, until the nine personas' average score is 8.0 or more; only then is it handed to the owner for a first play. Before anyone outside the owner, their partner and friends plays it, push it as close to 9 as the work allows (the green bar). review-dashboard skill → "Two gates".
- **Write the lessons down as you go.** Whatever the owner corrects, and every mistake made while building a scenario, goes into the agent guide (`.claude/skills/scenario-builder/SKILL.md`), so the next scenario doesn't repeat it; each panel round's fixes go into its First-Try Checklist (the goal: a scenario built one-shot from the guide). "Build Scripts: Let Code Line Up the Art" holds the art pipeline lessons from Blackmarsh.
- **Generators live in the repo.** A scenario's `scripts/build_scenario.py` (or similar) is its JSON's source of truth, committed from day one, never only in a scratch folder.
- **The Harvest is one game, no acts (owner, Dec 10 2026).** What was called "Act 1" is the whole game: the spacewalk, the first floor, the vent maze and the Airlock Bay, where it ends. There will be no Act 2 or 3; future games are self-contained at Blackmarsh's level of complexity. The maze and its story are finished later (likely next month), and the Airlock Bay ending will be reframed as the way off the ship (the owner's idea: an old human ship the harvester swallowed long ago, docked inside it; a dashboard "Big idea" card, not built). Player-facing words never say "Act 1" or "more acts"; code ids such as `act1_*` views, `--views act1` and the `act1` package scope are internal and stay as they are.
- **Adventure Engine and its showcase adventures are free, forever.** When rating or reviewing (critic, player and fan reports), judge them as free games and a free tool: weigh polish, fun and how far a few minutes of effort go, not the content volume expected of a paid release.

---

## Current State (keep updated)

Keep this section to the current truth, a page or two. Record what you did, blow by blow, at the top of **[docs/HISTORY.md](docs/HISTORY.md)** (the build log, newest first), and change this section only when the picture changes.

### The showcases (Dec 2026)

Each is reviewed by the seven-persona panel (the AI Skeptic joined Dec 10 2026; green now needs every persona at 9+, so the greens below are on the older Critic-8 bar) (results in `reviews/<id>/latest.json`, shown on the Adventure Progress dashboard).

**The Harvest** (`scenarios/the-harvest/`, `metadata.status: "under_construction"`): the flagship sci-fi horror.
- **One game, no acts** (owner, Dec 10 2026): the *Outrider*'s pilot, taken from orbit over Earth, escaping a living alien ship, from the spacewalk through the first floor and the vent maze to the Airlock Bay, where it ends (for now: the way off the ship comes later).
  - **The opening** is a playable spacewalk prologue (`intro_spacewalk`, `intro_panel_closeup`), the `abduction` cutscene and the wake-up.
  - **The first floor** is the Stasis Hold, the corridor hub, Processing Lab, Security Hub, Feeding Station, Morgue, Specimen Archive and Ventilation Shaft.
  - **The v6 vent maze** "The Colony" has 180 generated screens in three zones: Outer Ducts, the Gut, the Purge Core.
  - **The Airlock Bay** ends the act at the window over Earth.
- About 198 Act 1 views and 123 points. The 2 non-`act1` views are drafts of later acts.
- **Characters:** the hunter-drone patrol and the Curator; the Keth-Vari is telepathic, and its kindness gives the helmet.
- **Voice:** the pilot is ElevenLabs "Brian", partly voiced. The Stasis Hold, the first room, is fully voiced (Dec 10 2026: 86 of 86 lines, every action, item answer, event, hint answer and nudge; `st_*` clips); its death cards are read by a narrator, library voice "Older Joe" (`death_*` clips, `NARRATED()` in `first_floor/_kit.py`; a library voice costs about 2.2 credits a character). Still silent next door: the cataloguer close-up (0/20). The first floor's main path is voiced (Dec 5 2026, owner's go: 71 takes, one each, Eleven v4, flow `GDohdAZOCU4LhSroxYuP`, cues in `scripts/voice_cues_upstairs.json` under the `cc_`/`pl_`/`lt_`/`sh_`/`mo_`/`sa_`/`vs_`/`combo_` ids): each room's key Looks, the puzzle payoffs, the strap-and-hook combination and the hint nudges (`H(nudge_voice=VO(...))`); Act 1 without the maze went from 87 to 158 of 687 lines voiced. The Keth-Vari conversation is fully voiced (Dec 5 2026): the pilot says each choice aloud (`pilot_keth_*`, `ASK()` in `first_floor/feeding_station.py`) and the Keth-Vari's answer waits for his line (`SEQ`/`BEAT(after_voice=True)`); still silent on it: its two looks and the shard/scalpel lines (480 characters).
- **Panel round 9 (Dec 10 2026):** red, 7.83 (AI Skeptic 6.8). Its agent fixes (docs/HISTORY.md): first-person one-sentence hints, one reflex joke per object, `en-GB` spelling (`metadata.lint.locale`), particles and lamp life in the lab, morgue and shaft, stand spots, the Keth-Vari's item answers, card numbers counted from the file, the hover loop, and `scripts/playthrough/route.json` (wake-up to the vent, a closing `reach` step) in CI.
- **Panel round 8:** red, average 7.90 (round 6: 7.42). Critic 8.0, Veteran 8.3 and Casual 7.9 (both ready), Builder 7.9, Art and Sound 7.7, AI Agent 7.6 (re-reviewed; was 7.1). What holds it back is mostly the owner's: voices after the Stasis Hold, the open-vent painting, a leap-and-fall sheet.
- **Panel round 10 (Dec 10 2026, opening and first floor to the vent, seven personas, bar 9+):** red, 8.03, then 8.21 after the agent fixes (Critic 8.5, Veteran 8.6 and Casual 8.4 ready, Builder 8.6, Art and Sound 7.9, AI Agent 8.1, AI Skeptic 7.4). Fixed: ~40 filler lines and the death cards rewritten (unvoiced only, 0 reworded), the hub's dead monitors and console seat answer, the hub lamp and ceiling light live (`build_idle_life.py`), the override code revealed once it settles (`override_settled`), `make.py check` runs the first floor under `--showcase --strict`. Left for the owner: the glyph screens, the open vent, voice batch 2 (the rest of the floor, the death cards, Relay's count), a hook climb pose, the gap leap, Okafor's eyes, the Keth-Vari sheet, a recorded score.
- **Panel round 11 (Dec 10 2026, same scope):** yellow, 8.36 (Critic 8.6, Veteran 8.7 and Casual 8.5 ready, Builder 8.7, Art and Sound 8.1, AI Agent 8.3, AI Skeptic 7.6): every open item is the owner's. Fixed: 15 unvoiced lines that claimed a reaction the picture didn't show (the `reactions` lint), the corridor panel's chirp (`make_panel_chirp.py`), the Keth-Vari's gulp on 'wolfs', particles in the archive, feeding station, corridor and hold, no time chip (`clock.show` false), the About words and the card's voiced count from `advkit.voice.coverage_total` (188 of 696, the report's own count), the CI route's start step.
- **Open work:**
  - the first floor and the whole-game parts are generated (`scripts/first_floor/`, incl. `game.py`); staged moments use `sequence`; hints are nudge-then-answer ladders; after the wake-up → the shaft is soft-lock-proven in three legs under the corrected event model (`make.py prove`, Dec 5 2026: the wake-up → across the gap 1.68 M states in 41 min, the gap → the override 93 k (357 k on Dec 10 2026, re-proved after the Keth-Vari turns to him on every talk), the override → the shaft 36; all exhaustive, 0 soft-locked; no shortcut stands in for a state the player reaches); the Curator glimpse's cutscene shows the Stasis Hold live (`feed`), no baked still; the override glow, the grappling line, the hook behind the rail and the helmet are engine features (`sprite.glow`, `object.line` + `traverse.along`, `view.foreground`, wearable `anchor`), not baked art; no pass patches the built file (the voice pass's lines, the death sounds and the Gut's steps are in the generators); the art scripts key and merge edits with `advkit.keying`/`advkit.edits`; sprites lit per room (`sprite_filter`), soft steps on the living floors; the pilot walks on the standard method (`build_walk_v3.py`: four frames a direction; the side row stride, pass, stride, pass from side_try2, the reach frames dropped because they kicked the boot high in front; front and back as they were, "looks great"; `walk_speed` 118 at 7.4 fps, 8.1 s across the screen (Dec 11 2026: 10% faster than 107 at 6.7, both raised so the step looks the same; Dec 5 2026: 160 at 12, then 145 at 10, were "a little too fast"; the owner asked for 2/3 of both, then the movement 10% faster), the planted boot sliding about 9 units a step: the owner put pace first; the light-leg stride is the owner's short-step redraw (`side_stride_a`); a pass on the far leg is an owner ask, `ref_pass_pose.png`); the package is 46.3 MB (sprites quantized to 256 colours; budget 47 since the owner's score, Dec 10 2026) (rounds 7-8, docs/HISTORY.md);
  - voices for new and reworded lines: the Okafor thread (lab scrawl, both morgue looks, the shaft's bones) and the Stasis patrol warning are voiced (`VO()`/`warn_voice` in `scripts/first_floor/`); still silent: Relay's star count (needs the Relay Control voice id: "Emily" matches many library voices), the hint answers outside the Stasis Hold, the remaining flavour lines (Hand/Talk/Move on side things), the cataloguer close-up, the maze-era rooms and the Airlock Bay; Dana (s03b, s12b), the glimpse's pod line and the Curator whisper were installed Dec 5 2026;
  - the owner's pictures in (Dec 10 2026): the glyph screens (lab, lab terminal, archive labels, cataloguer keys, merged by `build_glyph_screens.py`), the open corridor vent (`build_vent_open.py`), the recorded score ("The Hold", "Corridors", "Alarm": `install_music.py` loops; `setting.music_variants` plays Alarm while the hunters are out), the gap death's crouch, leap and fall (sprite sets `crouch`/`leap`/`fall`, chained by `traverse.then`), the Keth-Vari's sheet (stands still on frame 0, `sprite.sequence` [0]: the owner found its walking in place odd, Dec 11 2026; faces him on frame 3 while `keth_talking`), the hook climb up the morgue's drawer wall (`play_pose` steps, `build_pilot_poses.py`); Okafor's eyes close when the pilot closes them (Dec 11 2026: the owner's eyes-only edit, cut by `build_okafor_eyes.py` into `sprites/okafor_eyes_closed.png`, shown on `okafor_eyes_closed`); still the owner's: glyphs without digit shapes, the feeding station's side monitors;
  - the side walk is four honest frames (Dec 5 2026: frame 5', the reach on the far leg, from side_try9 + side_try10); a six-frame cycle (a settle on each leg) is the next step up, not a blocker; the front row's frames 2 and 5 lack the knee patch (Gemini's drawing);
  - floors (Dec 5 2026): every Act 1 walking room outside the v6 grid walks on a floor traced from its floor mask (`scripts/build_floor_masks.py` → `backgrounds/floor_masks/`, `scripts/floors.json`; painterly rooms declare `bounds` where the floor meets wall, pit or furniture base, since colour alone floods up the walls), proved in `make.py check`;
  - look ranges (Dec 4 2026): 23 first-floor details walk him closer before a Look (`look_range=` in `scripts/first_floor/`, tuned so no usual spot gives a shuffle), the spacewalk and three Warren creatures are `false`;
  - unreferenced files: done (Dec 7 2026, the owner's call: unused is trash). Old images, alternates, backups, retired takes and the stale v3 walkthrough (`walkthrough.md`, `walkthrough/`, `build_walkthrough_images.py`, `vent_maze_grid.json`) are deleted; what is left is used by `scenario.json`, read by a script, or an owner source.

**Tilly and the Attic Door** (`scenarios/tilly-and-the-attic-door/`): a complete kids' one-room escape.
- **The puzzle:** a magnet and yo-yo fish a key out of a floor crack, the key opens the toy chest, and Grandpa's drawing gives the colour code for the round door.
- **Built by** an agent from one prompt, then polished with the owner.
- **Presentation:** spoken opening, poses with `play_pose`, `talk_overlay` mouths, music and footsteps with credits, an honest card.
- **Walking (Dec 2026):** on Gus's method: a six-frame cycle from four raw frames, feet planting on frames 0 and 3, `walk_speed` 130, `frame_rate` 7.5 (52 units a step, her art's own stride); `tools/playthrough/footsteps.cjs`: 48 of 48 steps on a plant frame.
- **Source of truth:** the generator `scripts/build_scenario.py`.
- **Panel round 11 (Dec 2026):** red, average 7.78 (Critic 7.8, Veteran 8.1, Casual 8.3, Builder 7.9, Art and Sound 7.8, AI Agent 6.8); its fixes are in docs/HISTORY.md.
- **Panel round 12 (Dec 2026): green**, average 8.22 (Critic 8.1, Veteran 8.3, Casual 8.4, Builder 8.3, Art and Sound 8.2 on its re-review of 3211caf, AI Agent 8.0; all ready). Its agent fixes:
  - Art and sound: Biscuit's peek is the loaf's own sheet (same scale, eyes open), the loaf keeps her eyes shut with one slow half-blink; `tilly_pet` kneels at the pouf's foot, graded to its shade, with a shadow, and the room name hides while a pose stands in its corner (`cornerCovers`); a kettle whistles downstairs once, a minute in (`make_sfx.py`, a stand-in); the lock with its reference fits 1280x720 and 1366x657 (the slots over both columns, the drawing beside the keys, scaled to fit).
  - After the re-review: one button per colour (the panel's second yellow and blue recoloured pink and teal on the wall with `advkit.edits.recolour_dot` in `build_paint_edits.py`, and on the keypad); her petting fingers on Biscuit's ear (`tilly_pet` nudge, the loaf 8 units left).
  - Still the owner's: the shelf reach re-prompted so the magnet shows, real foley, Grandpa's voice, the clue-line voices.
  - Engine: an `open_widget` in a hushed chain is dropped, so a Look at the door the player has clicked past no longer opens the lock.
  - Story: Grandpa answers (the CLINK, the door's clue, the win: subtitles until his voice is recorded, `metadata.lint.voice_pending`); the yo-yo on the shelf takes the magnet; six secret giggles (bonus stars, `max_score` 26, counted on the win card).
  - Tools: `make.py check --strict` fails when RUNBOOK.md drifts (`advkit.runbook --check`); the validator errors on a sprite sheet whose size isn't its frames; `scripts/README.md` maps each moment to its code.
- **Panel round 13 (Dec 10 2026):** red, average 7.73 (AI Agent 6.6; the owner wants every persona at 9). Its agent fixes:
  - The password banner shows only at rest (`engine.isAtRest()`: no line, pose, chain or overlay for a second), under the subtitle band when the band is at the top, in the win card's cream and gold, and in a young game says "For grown-ups"; Tilly's codes are revealed by flags set as the last beat ends (`key_caught` after Grandpa's "Getting warmer!", `drawing_taken`), and their states are replayed from the route (`advkit.scenario.password_from_route`, so they can't drift).
  - Bonus points: `add_score` `bonus: true` is left out of `max_score` (`setting.max_bonus`, `bonus_format`): the card reads "20 of 20 stars!" and "Secret giggles: 2 of 6" on its own line (none found: `setting.bonus_none`, "Secret giggles: none yet. There are six hiding up here.", never "0 of 6"; unset, no line); the win card keeps the voiced sentence, Grandpa's note only if the drawing wasn't turned.
  - Words: the templated item answers rewritten (unvoiced only; 0 reworded), stage-direction openers cut, the wall lamp has its own answers, the first wrong code points at the balloons; the key reaches Items as she stands up (the fish pose's `then`), the item tab pulses and the first pickup line names it.
  - Art: the open chest and door edits are sharpened to the room's edge energy (`advkit.edits.match_sharpness`).
  - Tools: the passwords lint warns on a reveal set beside a `play_pose`, `traverse` or `sequence`, and not on missing passwords in a young or under-20-minute game; `play.cjs` and `tour.cjs` fail a shot where the subtitle, banner, keypad or HUD overlap (`overlaps()`); a tour stop shows the banner after the fishing.
  - Credit: "an AI agent, with some human love" (owner, Dec 10), as on all three showcases.
  - Skipped: `metadata.lint.picture_facts` (a words-vs-picture crop print) is not cheap to build well; left for a later round.
- **Panel round 14 (Dec 10 2026):** red, average 8.21 (Critic 8.4, Veteran 8.7 ready, Casual 8.4, Builder 8.5 ready, Art and Sound 7.9, AI Agent 8.1, AI Skeptic 7.5). A skeptic's line-by-line audit first (unvoiced lines only; 0 voiced reworded):
  - Words: three "No way!", three Biscuit sniffs (one "closes her eyes" on a cat whose eyes never open), two "I think that's a yes" jokes, "way up high" four times, a door "Clink!" that stole the key's CLINK, "cosy" beside "colors", the lamp "on the wall" (it sits on the beam), all rewritten with specifics (Grandpa's grandma's lantern, "a whole Grandpa too high", the yellow balloon vanishing in lamplight).
  - Lines that say something moves now show it: the door creaks when thanked, Biscuit's peek plays when she is talked to or teased with the yo-yo.
  - Grandpa follows the game: his answer at the door is the treasure chest, then "Look up, Tilly, not down!", then "Read my balloons like a book"; he calls up over the kettle a minute in (his runbook step asks for six takes).
  - The win card is her voiced sentence plus one short epilogue part (the raisin callback for a child who ate it, else Biscuit's chair) and Grandpa's note only if the drawing wasn't turned.
  - New runbook step: the drawing's little door repainted round (a magenta mask over it, `drawing_round_door`).
  - Left for other owners: the reached-code banner staying into the next moment (ScenarioPlayer), a zero-giggles line, `play.cjs` never walking the hero (its shots read as telekinesis), lints for reaction words and two-line repeats.
- **Panel round 15 (Dec 10 2026, words frozen: every line voiced):** red, average 8.6 (Critic 8.8, Veteran 8.9, Casual 8.9 and Builder 8.8 ready (three of seven), Art and Sound 8.3, AI Agent 8.5, AI Skeptic 8.0). Agent fixes, staging and sound only (0 reworded):
  - The b5 takes cut without word timings (takes 4 and 6) measured: every cut sits in a silence between lines; no fix needed.
  - The win card is voiced through its parts: Grandpa's note read in her voice after her sentence (`win_cocoa_note`, joined by `master_audio.py` from her b5 take), else her sentence alone; the raisin and chair captions stay silent (owner ask).
  - Told reactions staged: Pepper's nod creaks (`rocker_nod`, `make_sfx.py`), Biscuit peeks at the magnet.
  - The About panel says what the game is and how it was made; its numbers are counted (voiced lines from the report, pictures from the raw folders).
  - Left for the owner: the drawing's round door, real foley, the climb onto the chest, the half-open lid, three short takes (the item tip, the two captions). Shared: the item tip shown over a voiced line (filed).
- **Panel rounds 16-19 (Dec 11-12 2026, re-reviews):** red, 8.49, 8.6, 8.69, then 8.76 (Critic 8.8, Veteran 9.0 ready, Casual 8.9, Builder 8.9, Art and Sound 8.5, AI Agent 8.7, AI Skeptic 8.5). Two re-reviews in a row gained under 0.1, so the loop stopped: what is left is the owner's. Agent fixes (0 reworded voiced lines):
  - Staging: the "so proud" beat after the DING cut (her clip deleted), the round door cuts in (`fade_in` 0.25), the key glint's light goes out at the CLINK (`lighting_variants` on `object_hidden`), the magnet and chest-lid deeds land on the pose's own frames (`play_pose` step `effects` + `at_frame`), the rocker's nod and the floor-crack echo land on their words (`MARK`, `after_voice`), Biscuit's loaf keeps her eyes shut (no half-blink, `sprite.sequence`), a spoken sparkle nudge 40 s in for a player who hasn't found the crack.
  - Words: catch-all answers that name nothing (ready for takes; a templated `{object}` line can't be voiced), the drawing's pickup is one voiced line, the win note declared in `voice_takes.json` like every clip (`master_audio.py` no longer joins it), the bonus line "none found", no studio names in the card's prompt; card order, quiet codes (`passwords_banner` false), sound for the echo, snore and giggles, motes.
  - Runbook (`scripts/runbook.json`): new steps for the chest close-up without its lantern, payoff foley, the door's knob on the left and then half open, the win chair, and the catch-all takes (`kind: "voice"`); all on the dashboard with their pictures.
- **The owner's poses and music (Dec 5 2026):** she stands on the toy chest and takes the magnet off the shelf (no climb-up frame yet: she appears on it) (`tilly_reach_shelf`), kneels against the pouf to scratch Biscuit's ear (`tilly_pet`), both from his sheets via `build_walkout_poses.py`; the attic theme "Attic Door Adventure" (a seamless loop) and the win music "The Secret Round Door" (40 s with the applause, under the end card; the attic theme fades as she walks out) via `scripts/make_music.py`.
- **Voices (Dec 10 2026): every line voiced**, 175 of 175 (138 of 138 unique; `voice.py --report`). Tilly is Aspyn, Grandpa "Frank Sullivan - Warm & Authentic" (warm, a little raspy, calling up the stairs: a touch of distance added at install). Batch b5: his six lines and her last 77 silent ones (off-path looks, item answers, hints and nudges, the drawing's back note), Eleven v4, one generation per take, never retried, Tilly's in nine takes cut at the word timings (`scripts/voice_takes.json`), about 4,040 credits. The two Pepper lines now say the yo-yo hangs on her nose strap (as painted), re-recorded (`rocking_horse_1n`/`_2n`). The package grew to 11.4 MB (budget 12, `pack.json`).
- **Dec 5 2026:** the owner's empty-lid repaint is in (`backgrounds/edit_raw/chest_closeup_empty_lid.webp`, merged into `sprites/lid_lining.png` by `build_lid_lining.py`); the attic music plays from the very start (owner), fading as she walks out.
- **With the owner:** the round door in the drawing first, the close-up's lantern, the knob side and half-open door, the win chair, a half-open lid, real rain and foley, the item tip, catch-all and caption takes, and the runbook's other picture asks. All but the foley are one declared runbook: `scripts/runbook.json` → `make.py runbook` (`RUNBOOK.md`, masks and true-size references made fresh).

**Blackmarsh Supermax** (`scenarios/blackmarsh/`, "Blackmarsh" for short): a four-room high-max prison break in real VGA pixel art.
- **Built** cold from the agent guide.
- **Rooms:** `cell`/`cell_night`, `yard`, `showers` and `chow_hall`, plus the `chase`/`chase_dark` finale.
- **Gameplay:** a day loop on the `time` and `sched` flags, kites, a bribed guard, a drone drop and a valve-covered padlock; 34 items, 34 points, 11 deaths.
- **Art and sound:** `setting.pixel_art` 480x270; chiptune music and `sfx.py` beds.
- **Voices:** Gus ("Jerry B."), Preacher, Dunleavy, Kroll, Shoes, Ruiz ("Virgo - Calm"), Tank ("Coby"), the CO ("Jim Coppertree") and a dry narrator for the death cards ("Robert - Measured Thriller Narrator"); 1,407 of 1,540 lines voiced (1,000 of 1,132 unique, 88%, `voice.py --report`, Dec 10 2026; the report counts dialogue prompts, random lines and, since batch 5, patrol warnings too). Every message, prompt, random line, death card and the night count's warning has a take. Voice batch 5 (Dec 10 2026, 342 credits, takes `b5_*`): the yard's first drone glimpse with Preacher's "Hear that? Patient boy.", Kroll's warning (`patrols[].warn_voice`), and two main-path rewrites re-recorded (the gate's breath, the grille at night); left from the batch-5 ask: the two death-card rewrites and the Kroll and Dunleavy shower looks, and the three door-window faces (7d8e9e3); the win card is said in full since Dec 15 2026 (`voice_parts`: the Abel variant `r_win_abel` and the four epilogue parts `r_win_danny`/`_tank`/`_sax`/`_shoes`, 343 credits; it was silent in the owner's two-player playthrough); still silent: the 68 hints and 63 nudges, 11 item-combination misses (left out for budget), and 43 choices that are menu labels (the Bible words, the form, the bunk). Dialogue lines hold only the speaker's words (with `speaker` and portrait; the narration became sounds); one take to re-record (Gus's whisper to Dunleavy).
- **Source of truth:** the generator `scripts/build_scenario.py`.
- **The first chow is forced (Dec 15 2026, owner):** the first step-down evening Dunleavy takes him (`forced_chow()`, the `chow_call` event); Tank opens with the cornbread question, and the right answer teaches who Ruiz is (the wrong one: near miss, then Food Fight). The other two meals are a knock. That day the morning bunk offers only "Sleep till chow" (sleeping can't skip the evening: it used to, so a player who slept never went). Thirteen new lines (about 1,200 characters) wait for a voice batch.
- **Proof:** `make.py prove` runs six `dev_skip` milestones (`--milestones` in two queues side by side: the three big segments with an 11 GB heap and a 12 M cap, the three small ones with 3.5 GB and a 4 M cap; Dec 15 2026, since the forced chow grew the first segments past 7.4 M states); every segment exhaustive, 0 soft-locked states (Dec 11 2026, re-proved after the round 15 engine changes): the start → met Preacher 5.90 M states, → kite read 5.91 M, → plan sent 6.03 M (94-113 min each), then 2.73 M, 219 k, 84 k; 20.9 M states, 3.4 hours with two at a time. The game grew since Dec 4 (the first three were 1.7-1.8 M), so the cap went from 3 M to 8 M; no new shortcuts.
- **Panel round 11 (Dec 9 2026): green**, average 8.05 (Critic 8.1, Veteran 8.4, Casual 7.9, Builder 8.1, Art and Sound 7.8, AI Agent 8.0; all ready).
- **Rounds 9-11:** 7.82 and 7.78 (red), then 8.05 (green). Fixed between them: the day-1 tray and wrong-way hints (9); the password banner that never closed, walk-outs landing Gus on people, reworded lines that lost their voices, the hand-timed bunk (10); the generator's post-passes moved into advkit (docs/HISTORY.md).
- **Panel round 12 (Dec 10 2026): red**, average 7.73 (the new AI Skeptic 6.6; the owner wants every persona at 9). Its agent fixes, in unvoiced lines only (0 reworded, 0 unused clips): the gate pictures Preacher's arm giving out instead of hearing the flushing stop; the Genesis count runs to "was" (repeats "(again)") and the Psalms list gains "the", so no list ends on its answer; the dark tunnel lights after "I can't see my own hand"; the yard call's take cut at its pauses ("but only if you go now" gone, still voiced); the shower spork answers in its own words; fewer unvoiced "Nobody"/"son"; the win take sits on the "Preacher won" epilogue part (engine: `epilogue[].voice`), so the Abel card is silent until its own take; a second win card with the king held up (`ending_marsh_card_king.webp`); a 63 s yard loop. Tools: the `repetition` lint, `review-check.mjs`, `audio_facts.py` walks every nested effect, tour.cjs waits out the opening's wake, hides a state jump's room fade and fails a frame under 3% brightness (`"dark": true` exempts), the dialogue box keeps clear of the hero's pose. The remaining tics (the spork fold, "Nobody …", the recount, the chess look, the dummy's "from the door") are voiced: rewritten with the next voice batch (`metadata.lint.accept` repetition 4).
- **Panel round 13 (Dec 10 2026): red**, average 7.90 (Critic 8.1, Veteran 8.4 and Casual 8.1 ready, Builder 7.9, Art and Sound 7.8, AI Agent 8.0, AI Skeptic 7.0; the last two on a re-review). Under the text freeze (a voice batch re-records the voiced tics) its agent fixes are non-text (896c720): the shower's drip is drawn by code (`build_idle_life.py` `shower_drip`; the keyed sheet of four mismatched puffs and Step 31 of `build_props.py` removed), and the plan-sent, shower-night and drop-day milestones set the day counter, so a password's chip shows its own day. Left: the next text batch (three church similes in the death cards, the count misses' unquoted words, the padlock line vs the open-gate sprite), the password banner lingering and a portrait over Gus (shared player code), the stale proof, and the owner's asks.
- **Panel round 14 (Dec 10 2026): red**, average 8.16 as reviewed, 8.29 after its fixes (Critic 8.5, Veteran 8.6 and Casual 8.6 ready, Builder 8.1, Art and Sound 8.1, AI Agent 8.3, AI Skeptic 7.8). Fixed: the card says the pictures were made in Gemini (not "a person drew"), a specific tagline, Gus no longer reads out the foley ("The door bangs.", "A pause down the pipe.", "I pocket it."; the validator's new `read-foley` lint), Shoes's lines lose their "Shoes:" label, `script_dump.py` reads every voice field. Left: voice batch 5 (nine lines, about 900 credits), the theme, the marsh, Tank's portrait, the stale proof, and `play.cjs`'s click mode skipping the combines (route-check still wins).
- **Voices (Dec 10 2026, batch 4):** 133 clips from 20 takes (`b4_*`, one generation per voice and room, Eleven v4, cut at the takes' word timings, 13,555 credits): Ruiz, Tank and the CO cast from the owner's two samples each, the twelve death cards, the three dialogue prompts that waited for `show_dialogue.voice`, Gus's spoken choices (`ch_*`: "Not yet.", "Coming.", the Ruiz and Tank choices), and every line the round 12 and 13 panels reworded (the spork folds, the "Nobody" punchlines, the Psalms recount with the counted word quoted, the gate's open lock, two death similes). The choice-voice, payoff-voice and repetition accepts are gone. Batch 3 (Dec 5, 237 clips) did the cast's other lines and the item descriptions. The package is 31.8 MB (voices mono 48 kbps, `make.py pack`) against `PACK_BUDGET_MB` 32.8 in `make.py` (the measured size + 1, so it can only shrink).
- **Post-passes into the schema (Dec 5 2026):** speakers and portraits (`setting.speakers`, `stamp_speakers`), Shoes's body and the open slot (`visible_with`), the win card (`epilogue`), his back to us (`talk_facing: "camera"`; his mouth never moves: no talk set, the owner's call, Dec 8 2026); talk sequences (`advkit.voice.chain_all`; was `_chain`) and one hero at a time (`advkit.scenario.pose(one_hero=True)`/`hero_pose`, checked by `bare_poses`; was `_one_hero`) moved into advkit in 4053eea (Dec 9 2026), tested, with scenario.json byte-identical. Then (3c2e87a, Dec 9) the bunk became `advkit.scenario.lie_down` (`start_hiding.steps`/`then`; `_bed_chain` and `IN_BED_SECONDS` gone), every hint's nudge is `nudge=` on its `H()` (no NUDGES table), the status chip is `advkit.scenario.status_line()`, and the marsh's closing lines wait with `after_voice` (an unvoiced line's reading time; `read_s()` gone). No ad hoc post-pass is left in the generator.
- **Open work (all the owner's):** the empty marsh repainted at the rooms' pixel size (the Dec 5 picture is on its own coarser grid, so `check-pixel-art.py` fails it), Tank's portrait, a recorded main theme and dawn cue, and whether the hints get a voice (second person: the narrator, or rewritten for Gus). `make.py check --strict` accepts exactly these warnings by class and count (`metadata.lint.accept` in `build_scenario.py`) and prints the proof's status.
- **The owner's Dec 5 pictures and calls:** Ruiz (portrait `portraits/ruiz.png`, writing at Tank's size), Tank standing after the near miss (`tank_stand`, until Gus leaves the hall), Gus raising his arms in the marsh (`gus_king`, `build_marsh.py`; the ending's lines now play in turn before the card); no bunk creaks when he sits or gets up (sounds removed); lying in the bunk at night the blanket and bunk give their prompt without getting him up (`interaction.in_place`); Kroll and Dunleavy have a uniform in the open slot (`kroll_body`, `dunleavy_body`, like `shoes_body`); people are talked to face to face (`talk_range` 60); Tank and Ruiz have shins under the tables (`seated_legs`); Shoes stands behind the counter (cut at the pans, the sneeze guard's rail in front: `view.foreground`). Later the same day: the shower guards are two people (`shower_dunleavy`, `shower_kroll`: own loop and hotspot; Kroll's own sheet is in since Dec 7 2026, also through the food slot); the chip counts the days ("Day 3 · Evening · …", `DayLoop(counter="day")`, never read, so the proof never sees it); the day bunk offers "Sleep, and wake up in the night." or "Sleep right through to morning." (not with the mirror on him before the shakedown); the light under the door with a guard's boots in it shows whenever a knock gets an answer (`door_waiting`); on a yard morning with something to pay him, Dunleavy's own face is at the door window instead of Shoes's (`dunleavy_waiting`, `PAY_DUE`), and the door, window, slot and tray all take the payment; the shower call, yard and chow walk-outs walk him to the door from wherever he is and stop on arrival (`traverse.from_here`; a zero-length traverse used to walk in place forever).

**Menu and splash screen** (game component `menu`, reviewed in addition to the scenarios; `reviews/menu/`): the splash, the two doors and Exit, the adventure grid, the Build page and the guide reader.
- **Panel round 1 (Dec 5 2026, one reviewer playing the six personas):** red, average 7.62 (Critic 7.6, Veteran 8.1, Casual 7.8, all three ready; Builder 7.4, Art and Sound 7.9 on its re-review, was 7.2; AI Agent 6.9).
- **Agent work:** The Harvest's name cut to "T" on the phone menu, the door words over the paintings, keyboard focus behind open pages, the Build page's 42 vs 43 numbers and START HERE tab, the guide reader on phones, the agent guide in the reader, a cover hover loop for Tilly (The Harvest and Blackmarsh have none yet), a menu browser suite. Done (Dec 5 2026, owner's ask): the Build page fills the screen and the agent prompt collapses (below).
- **Owner:** done: the 16:9 gallery splash painting and the title theme "Invitation to Adventure" are the owner's (Major engine systems → Menu).
- **Panel rounds 2-4 (Dec 10 2026, seven personas, one reviewer playing each in turn):** round 2 red, 7.39 (AI Skeptic 6.0: landing-page copy, the maker line six times on two screens, a see-through About, clipped tag counts, doubled guide links). Fixed: plain copy in the genre's voice, the owner's maker line once per card (the door chips give kind and play time), no ElevenLabs line on the menu foot, an opaque About, tag rows that show what fits then "+N", one link per guide (the reader), a real game made from one sentence on the Build page, an honest two-minute story, "1 JSON file per game" instead of "0 lines of code", a centred reader with a Menu button, the gallery's paintings on a portrait phone's splash, one harp-run click everywhere at -3 dB (owner). Round 3 re-review red, 8.26 (Critic 8.3, Veteran 8.6, Casual 8.5 ready; Builder 8.4, Art and Sound 8.2, AI Agent 8.2, Skeptic 7.6). Round 4 (the map shows one kind of game in two columns of blocks with the chips behind Show all, the card's Code screen in the menu's gold and wood (`PasswordScreen tone="menu"`, blue kept in the game), a first step in the agent prompt for chat-only agents): red, 8.41, six of seven ready (Critic 8.3, Veteran 8.7, Casual 8.7, Builder 8.6, Art and Sound 8.5, AI Agent 8.4; Skeptic 7.6 → 7.7). The About copy went into the scenarios' generators in rounds 5-6.
- **The gallery hangs our three games (Dec 10 2026, the owner's repaint):** Tilly's attic (left wall, top), The Harvest's satellite over Earth (right wall, the tall arch) and the Blackmarsh cell (right wall, low) replace the oasis, the floating tower and the mushroom cottage, the AI Skeptic's main complaint (the front door showed generic fantasy). Only the three masked canvases were merged from the Nano Banana edit (`advkit.edits`: aligned on the unchanged painting, every pixel outside the canvases kept); originals in `menu/source/` (`splash_before_three_games.webp`, `splash_edit_three_games.webp`). `GalleryLife.tsx` lost the three old paintings' effects and gained one each: the attic lamp breathes, the satellite blinks a navigation light, the cell bulb stutters now and then. Left: The Harvest canvas re-prompted (its shuttle came back as a white figure, with a ghost of it on Earth; the dashboard card has a mask of that canvas alone), and the 2x splash.
- **Panel rounds 5-6 (Dec 10 2026, round 15 pass, one reviewer playing the seven personas):** round 5 red, 8.53; round 6 re-review red, 8.67, six of seven ready (Critic 8.6, Veteran 8.7, Casual 8.8, Builder 8.9, Art and Sound 8.5, AI Agent 8.8; AI Skeptic 8.4, not ready). Fixed: the three About panels in one honest voice, written by the menu panel and applied by each scenario's agent ("By the numbers", what the person did, no "~2 min"/"1 prompt"/"free" boasts, Tilly fully voiced); the phone menu fits one screen with Exit clear of the Build door; the Build page's Tools column says what each tool does; the one-sentence game links its scenario.json and folder; the gallery mask traced to the three canvases (the old one left paint showing and covered two frames). Left: the owner's gallery repaint (dashboard card with its five pictures and one prompt), then a 2x upscale; a big idea filed with the shared agent (start a new adventure from the Build page).

### Waiting on the owner's go (Dec 2026)
- **Every recorded voice take is installed** (Dec 5 2026). The Harvest's: glimpse_pod, curator_hold_whisper, Dana's s03b and s12b (flow `GJ71TfreIanOtAvEUos7`). Blackmarsh's six (the win line and five payoff lines: `r_win_line`, `r_chase_*`, `r_mirror_*`), on the owner's go to fill in the voices.

### Major engine systems (one line each; details in SCENARIO_SCHEMA unless noted)
- **Scenario loading and packages**: manifest discovery, `.zip` packages (`packageLoader.ts`, `registerPackage()`), `pack-scenario.mjs` (ADVENTURE_BUILDER → Packaging and Sharing).
- **Menu**: a splash (the title in a King's Quest-style box over the owner's 16:9 gallery painting `menu/splash.webp` (three of its canvases are our games: Tilly's attic, The Harvest's orbit, the Blackmarsh cell), full-bleed and sharp, a soft vignette behind the box; a quiet life layer over its paintings (`GalleryLife.tsx`: effects as data in picture pixels, clipped to each frame, drawn through the same cover crop; ~30 fps, paused when hidden, a still glow under reduced motion; `?galleryDemo` brings the lightning every few seconds and exposes `__galleryAt(sec)` for recording); revealed old-title-screen style, strictly in order: block dissolve and palette fade, a self-drawing border, the title within a second, the typed line, and only when the line has finished typing (its own completion, not a timer) "Click anywhere to begin" fades in from nothing; a click finishes the reveal, the next goes on; reduced motion shows it all at once; the first click or key also takes the browser full screen, except under `?dev`/`?framed`), then two doors and Exit (the doors and foot are `inert` under the splash, a page or a notice; focus goes to the Play door after the splash, to a page's first control when it opens, back to its door when it closes); the title theme "Invitation to Adventure" (the owner's, `menu/music/`, fading back in over about 1 s whenever the menu returns from a game: menu audio is never tracked by `audioBus`, whose exit cut runs a tick after the menu mounts; mastered by `tools/make-menu-music.py` to -20 LUFS with a fade-out and 2.5 s gap so `<audio loop>` restarts cleanly, played at 0.28: heard about -31 LUFS, under the UI sounds; a showcase's `metadata.menu_audio` only if it can't load); the Build page's numbers come from `TOOLBOX` in `BuildMatrix.tsx` (`check-docs.mjs` fails if they drift from `schema-keys.json`); UI sounds on every control (`client/src/uiSound.ts`: a quiet hover tick, and every click, the splash's first included, plays the same harp run at 0.7 of its old gain (owner, Dec 10 2026), the guide reader's too; made by `tools/make-menu-sfx.py` into `client/public/menu/sfx/`); the Play an adventure page, a grid of `AdventureCard`s that fills the screen (`FitBox`); Build page (two ways to build, capability map, guides; a "See it in action" gallery (owner, Dec 16 2026: "a huge gallery of functionality and examples from all of our different scenarios"): 54 tiles in seven families (Rooms and staging, Characters, Words and story, Puzzles, Danger and time, Light, sound and pictures, Help and play) from all five games, each a short muted loop filmed live (25), a still (10) or an animated diagram drawn by the menu (19, `BuildDemos.tsx`: a meter draining, a cycle's phases, first match against last match, two items making a third with the game's own icons, four co-op cursors…), with its one line, the game and room, the few JSON lines that make it (read from that scenario.json by `tools/make-build-clips.mjs`, so they never drift) and a link to its SCENARIO_SCHEMA heading in the reader (`?docs=schema#slug`); a filter by family and a search; a tile opens large (keyboard: Enter, ← →, Esc back to the tile, focus kept in the dialog); clips play only on screen or hovered, posters only under reduced motion; the tab scrolls inside itself at full size (no FitBox), one column on a phone; `client/public/menu/clips/` (index.json; ~4.5 MB, budget 12 MB, `make-build-clips.mjs --check`); and the map's chips with a clip preview it on hover or focus, naming the game and room (`BuildClips.tsx`); on the dev server only, "Start a new adventure" under Build it by hand: a title and id → `POST /__editor/new-scenario` (vite.config.ts runs `tools/new-scenario.mjs`), answered with Play and Editor links, 409 for an id that exists; each tab but the gallery scales to fill the screen with `FitBox`, three columns side by side on a desktop, the header grows with CSS `zoom`, a phone scrolls at full size; the agent prompt shows its first lines with Copy prompt and Show full prompt, which opens the whole prompt on one screen in a dialog: columns scaled to fit, its own Copy, Esc or ✕ to close); in-app guide reader; under-construction notice.
- **Full-screen play**: scaled 16:9 picture, fading HUD, item strip/tab, soft subtitles, journal (J), ☰ menu, F for full screen; `?dev`/`?framed` keep the framed layout.
- **Click-to-walk**: floors, exact paths, depth scaling, arrival spots, walk-in (→ Walkable Areas; `docs/WALKABLE_AREAS.md`).
- **Characters**: sprite sets, paced walking, footsteps, lip movement (`talk_overlay`, `talk`, `mouth`; only on his own lines: another `speaker` or a portrait keeps it still, `character.name`, `message.lip_sync`), poses (`play_pose`, `traverse`, hiding poses with `exit_steps`), shadows, tether (→ Character Sprite).
- **Dialogue and words**: `show_dialogue` with conditional choices, message styles (radio, comms, telepathic), portraits, voice clips, `lock_input`, journal, fallbacks. Timed lines (delays, events, patrol warnings, pose `then`) wait until the line being said has finished; clicks and `message.interrupt` cut in (SCENARIO_SCHEMA → Timed lines wait their turn). Talk is skippable: a click, Esc, Space or Enter skips a line, the same click again is next line, a new action drops the rest of the last action's words but never its effects; `lock_input` chains skip line by line (SCENARIO_SCHEMA → Skipping talk).
- **Passwords**: `setting.passwords`, a code per milestone: entered from the card or ☰, revealed when reached (`engine/passwords.ts`, `PasswordScreen.tsx`; SCENARIO_SCHEMA → Passwords).
- **Time and danger**: game clock, timed events, patrols with warnings and grace, hiding, deaths with Undo and Restart from checkpoint, meters, cycles, pursuers, sensing (→ Patrols and the game clock; Meters … Rhythm widget).
- **Cinematics**: intro scenes, cutscenes, playable prologue, wake staging (its black hold is sound only: no HUD, tips or clicks), camera moves (`enter_camera`, `camera_drift`, `camera_zoom`), `visual_cue` (→ Intro Cinematic; Cutscenes and a playable prologue).
- **Puzzles**: items, combinations, keypad and rhythm widgets, close-ups, hints (→ Puzzle Widgets; Hints).
- **Presentation**: ambient lighting and variants, ambient particles (`view.particles`), CCTV feeds and live screens, pixel-art mode, score, end screens with pictures and confetti, music and room sound with fades, autoplay-safe audio (`audioBus.ts`).
- **Quality tools**: validator, soft-lock search (layered, exact), puzzle graph, hotspot preview, visual editor (Floor tab save), shared playthrough harness, `new-scenario.mjs`, advkit (tools/README.md).

---

## Gotchas and procedures

Know-how gathered while building. Each line was learnt the hard way (details in docs/HISTORY.md). Everything the review panels have caught in a scenario is one list in the agent guide, **"First-Try Checklist: what every panel has caught"** (`.claude/skills/scenario-builder/SKILL.md`): read it before building and before each panel round, and add each round's lessons to it.

**Staging (the panels' most repeated finds)**
- The climax plays on screen in the room (deed, cue, the world answering, then the card), never under a `fade_to_black`; a threat on a clock is seen coming, one `visible_when` sprite per stage flag (Halfmoon round 1).
- The first try at a deadly act only warns; the second kills. Kneel and reach poses are placed from the hand point measured on the sheet, not by eye; the hero never stands on, or in front of, a sprite or the thing he describes.
- Tour stops are reached through the route's steps, never by setting flags a player can't have together, and each pose, death and win stop has an `expect`.

**Engine and JSON**
- `game_over` reads `reason` (and `title`), not `message`; the validator flags a `game_over` without `reason`.
- `flag_is`/`flag_not` with no `value` compare against `"true"`.
- Interactions are first-match; hints are last-match: put unconditional hints FIRST (the validator warns).
- A Move whose `set_view`/`game_over` sits in `delay_then` or `play_pose.then` still counts as an exit (`isExit()`).
- Duplicate JSON keys parse silently and the last wins (rule 15); scripts write canonical `json.dumps(indent=2)`.
- `response` shorthand can't carry a voice: use `message` effects for anything voiced.
- A timed line waits for the line being said (its voice or reading time), so never time a `delay_then` to a clip's length; engine tests that check a timed line right after another line must read `getQueuedLines()` or advance fake timers.
- Item use matches the **item** id; a `use_item` with no `item` field never fires (it once made Act 1 unwinnable).
- Off-canvas sprite anchors (an editor export once put one at y=-23) make pickups invisible: watch the validator's off-canvas warnings.
- Ambient lights need numeric `pulse_speed`/`pulse_amount`, or the lighting canvas gets NaN.
- A walk sheet needs an even number of columns (six by default) with the strides on 0 and `columns/2`: a step plays every `round(columns/2)` frames from the walk's start, so Tilly's old five-column walk put 24 of 42 steps on a settle or pass frame. Check with `tools/playthrough/footsteps.cjs`.

**Scenario JSON from scripts**
- **Blackmarsh and Tilly**: `scenario.json` is generated by `scripts/build_scenario.py` (Blackmarsh: the parts in `scripts/parts/`, one file per room). Edit the script, never the JSON. `make.py check --strict` fails on drift, and the editor's floor save refuses generated scenarios (`metadata.generated_by`).
- **The Harvest**: generated in two parts, in `make.py scenario` order: `scripts/first_floor/` (`build_first_floor.py`; the opening is its `opening.py`), then `build_vent_maze_v6.py` + `vent_story_v6.py` (which also patch the seven maze-era views act1_vent_junction … act1_earth_closeup). Use `scripts/make.py`.
  - Every line is in its final words in the generator that writes it (the pilot's tone: `scripts/voice_guide.md`); deaths declare their own sound and floors their footsteps (`advkit.wiring`). Nothing patches the built file afterwards: the voice pass, `wire_death_sounds.py` and `wire_footsteps.py` are retired.
  - After any exits change, run `node tools/arrival-spots.mjs … --write` (`make.py maze` does).
  - `make.py idempotence` proves a rebuild changes nothing on a temp copy and lists drift (a hand edit a rebuild would undo).
- **The Harvest's opening**: `scripts/first_floor/opening.py` (a module like the rooms; it never reads scenario.json, and `metadata`'s words are hand-owned): its lines wait for each voice (`sequence`), never for a measured clip length, so re-mastering or re-recording a clip re-times nothing.
- **Voice and changed lines**: a voiced line whose text changes loses its clip.
  - The Harvest: the first floor's `VO(clip)` (`first_floor/_kit.py`) attaches a clip once it is installed; re-record a reworded line under a new clip name.
  - Blackmarsh: `build_scenario.py` attaches voices by exact text from `audio/voice/voices.json`.
- The Harvest's card numbers (screens, paintings, voiced lines, deaths, points) are counted from scenario.json. Recount them when Act 1 changes.

**Art**
- Never install a Nano Banana edit as is: it re-renders every pixel softer (the Stasis Hold lost ~70% of its sharpness). Make a magenta mask ("repaint ONLY the magenta area") and merge only the edited area into the original with `advkit.edits` (`merge()`; The Harvest's `scripts/merge_bg_edit.py` is its command line). Edits that come back as screenshots, crops or rescaled are aligned by it.
- Gemini paints prompt numbering ("1) 2) 3)") onto walls as labels: write room prompts as plain sentences and say no numbers or labels.
- A wrong picture gets a re-prompt in its runbook step, not a code repair (User Preferences).
- `clean_player_sprites.py` reads `sprites/source/` (never written); re-run `build_talk_sheet.py` and `build_helmet_anchors.py` after it. Keep originals in `source/` whenever a script edits a sheet.
- Depth, glows, ropes and worn things are engine features, not baked art: `view.foreground` (the painting in front of sprites), `sprite.glow`, `object.line` + `traverse.along`, `wearable.anchor` (SCENARIO_SCHEMA). The Harvest's morgue rail, override button, grappling line and helmet use them.
- Pixel art (Blackmarsh): find the picture's own grid with `tools/advkit/pixgrid.py` (Blackmarsh keeps its own `scripts/pixgrid.py`, same functions) and read cell centres. Never average or resample, never use non-integer scaling (no `depth_scale`), and crop edits rather than resizing them.
- A game's pixel grid follows its anchor room: Gemini 3.1 Flash Image (1376x768 for 16:9) copies the block size of an attached room of its own game, so a room drawn with a 320x180 room attached lands on a 4.3-pixel grid (1376/4.3 = 320) even when asked for 480x270 with a 480 reference beside it (two edits tried, both 4.3). To change the grid, draw a fresh anchor room from text with only a pixel-size reference at the target grid (Blackmarsh's 1920x1080 cell for 480): it came back on 2.865 (1376/2.865 = 480.3 cells), and every room drawn with it attached landed on 2.865 too (ten of ten). Sprite sheets drawn finer than the game reads them (Nell 125-170 drawn blocks tall, read at 87) need no new pictures: read them again at the finer step (Follow the Water, Dec 16 2026).
- Pixel-art games scale with CSS `zoom`, not `transform: scale()`: real GPUs blur a transformed stage, but headless test browsers render in software and look crisp, so screenshots hide the bug.
- True-size reference pictures attached to pose prompts are the single biggest fix for sprites that don't fit (agent guide, The Showcase Recipe).

**Sound and voice**
- ElevenLabs: use the connector, not the API key. One take per line. Test a small set before a big batch. Use Eleven v4 with acting cues.
  - Cast voices with clear, neutral diction unless the character calls for a quirk (owner, Dec 16 2026: Halfmoon's keeper voice lisps): one short s/sh/th/r test line per candidate, transcribed and compared word for word, before any batch (agent guide → Sound and Voices).
  - Keep the cues in the scenario's `voice_cues*.json`.
  - Install takes with `tools/advkit/voice.py` (a takes file → trimmed, -16 LUFS clips and `audio/voice/voices.json`; attach by exact text, `voice.talk` for lines that follow lines, `--report` for what lost its voice), or a scenario's older installer, which backs up, trims and masters: `install_voice_takes.py`, `tts_intro_lines.py --install`, or Blackmarsh's `install_voice.py`.
- Loudness: one table, `tools/advkit/audio.py` `TARGETS` (the agent guide, Sound and Voices): voices -16 LUFS, effects about -18, room beds about -20 alone (about -30 under music, so the music leads), footsteps -24, radio Control lines -25.5, each checked as heard (file LUFS + the player's playback volume) by `python3 tools/advkit/audio.py --check scenario.json`. Master with `advkit.audio.master` (measure → gain → limiter). ffmpeg's one-pass loudnorm misses by up to 9 dB on short clips.
- Placeholder generators (`make_intro_placeholders.py`, `make_placeholder_assets.py`) never overwrite a real clip.
- Never ship a silent game: stand-in music and beds go in with the rooms.
- `.gitignore` once hid `audio/voice/*.mp3`, so finished clips never reached GitHub. The validator now errors on any used file that git ignores.

**Proving and testing**
- Run the validator before every commit that touches a scenario, and the soft-lock search after any puzzle change (rule 13).
- What the soft-lock search assumes:
  - Patrols and pursuers are off.
  - Cycles sit on their first phase.
  - Meters are part of the state; `--ignore-meters` is sound only when running out only kills.
  - Delays apply at once.
  - Events run after every move, as in the game; whether each has fired is part of the state.
  - It knows every keypad code, so prove the clue separately with `--goal flag:<clue>=true`.
- Goals need a value (`flag:x=true`), or they are met at once. `--goal win` takes any win.
- Big games are proved in milestones from `setting.dev_skip`: `--milestones` runs every segment with one command (agent guide → Validate and Prove Solvable). Blackmarsh's six segments are exhaustive under `--max 8000000` with a 6 GB heap and `--jobs 2` (Dec 6 2026: the first three 5.85-5.98 M states each, peak 5.37 GB; `make.py prove`). Shortcuts must be route-neutral (a milestone holding one route's payment makes the other route look soft-locked; `--emit-skip` writes route-neutral ones).
- Two queues beat `--jobs 2` when segments differ in size: one `--milestones` run ending in `--goal skip:N` (the next milestone, so labels and cache keys match the full order) and one starting there, each with its own heap (Blackmarsh's `make.py prove`). Run a proof longer than two hours detached (`nohup … &`): a harness's background limit kills it otherwise. Since Dec 15 2026 the one-way layer tests read the packed state codes directly (no engine reads): the same answers, 18-28% faster.
- A proof longer than one run: `--cache` skips segments whose logic is unchanged (rewording, voices and art re-prove nothing), `--time-budget` stops cleanly (no resume), and `--profile`/`--compare` name the variable that grew. Never raise a cap without naming it (agent guide → A proof bigger than one run).
- `--hint-trail` checks the hints along the shortest win (off-route, stale, missing); it enters keypad codes only after their clue.
- Type-check with `cd client && npx tsc -b`. Plain `tsc --noEmit` checks nothing (project references).
- The Harvest's browser suites built on its `scripts/playthrough/lib.cjs` load with `?noPatrols` and the framed layout; `intro.cjs` and `regression.cjs` test full screen.
- When the schema grows, add the new effect or condition to `EFFECTS`/`CONDITIONS` in `BuildMatrix.tsx` (and `PLANNED` if it doesn't work yet); the menu's numbers follow, and `check-docs.mjs` says what is missing.
- The menu has its own browser suite: `node tools/playthrough/menu.cjs [out-dir]` (splash order, doors, keyboard focus, Build tabs, the prompt, the guide reader, phone widths, the theme; exit 1 on a failure).

---

## Links

The claude.ai artifact links below are private to the owner's account; they don't open for anyone else, so never put them in public-facing docs such as README.md.

- **Adventure Progress dashboard** (live; the single source of truth for asks and ideas; one tile per **game component**: the three scenarios and the menu and splash screen): https://claude.ai/artifact/FcnzYmZbEUNZL5xKTbiyAR
- Agent guide: `.claude/skills/scenario-builder/SKILL.md`; review panel: `.claude/skills/review-dashboard/SKILL.md`.
- The Harvest:
  - Demo Review and Road to Steam: https://claude.ai/artifact/82KynswwCry6H9nfqSfLPa
  - Intro and Upstairs Review: https://claude.ai/artifact/7D6RzhtWMWtqgVZLxULgMw
  - Voice Line Coverage: https://claude.ai/artifact/JqKYh73BYHBCpGNrPkce6K
  - Item compendium: https://claude.ai/artifact/9Zw5Tx8D9GitG6uGVvZ9Tt
  - Danger, NPCs and cohesion runbook (planned, not built): https://claude.ai/artifact/Rkhqx4PUmVAJ62ea9GHPd1
  - Keth-Vari Conversation Audit: https://claude.ai/artifact/Bg4rm4PVMmLYX1xbA5mdpS
  - Vent maze v6 design: https://claude.ai/artifact/TXbhA8E6UQGPiDsts5uGkS
  - Vent experiments: https://claude.ai/artifact/YJivYneXFMMHZ27GnUvmtk
  - Interactive maze map: https://claude.ai/artifact/GQf44LikYYCK5Knym4wD5Y
  - Vent art runbook (done): https://claude.ai/artifact/JQe264zrFkqZt9GrvpFzgz
  - Main floor art audit: https://claude.ai/artifact/EjySHGL6gksKUqwvBgYwop
  - Immersion Audit: https://claude.ai/artifact/8JSJXC4gkyL7wdMTZT9PCJ
  - Opening evaluations and beat sheet: https://claude.ai/artifact/2XATpinTPuh4rFEWwD5hmh
  - Opening audit and lines: https://claude.ai/artifact/SiEA3DpzQVEwJeC2DDuUkP
  - Pilot walk runbook (Blackmarsh method, current): https://claude.ai/artifact/NPyztc3jJ9auecQ44Q2ufp
  - Walk-cycle prompts (old): https://claude.ai/artifact/Kef2CWvJ1L8t5NwdNqTrfe
- Blackmarsh design doc and runbook: https://claude.ai/artifact/43tV129GLFTVWupb7QnzpN
- Blackmarsh art runbook (the bunk poses and Kroll's full body, both done): https://claude.ai/artifact/Tf5GLPdW8aG5qNwWQ6ajuK
- Menus and Tilly four-reviewer review: https://claude.ai/artifact/8FT87WBuBvrSASkkXF1rUd
- Superseded docs are kept in docs/HISTORY.md: the v5 maze, the old intro brief.

---

## Key Commands

```bash
# Dev server (menu, games, /editor.html, /?docs=builder); scenarios served at /scenarios/<id>/scenario.json
cd client && npm run dev            # http://localhost:5173  (?play=<id>, ?dev, ?skipIntro, ?view=<id>, ?password=<id>, ?devSkip=<N>, ?framed, ?noPatrols)

# Type check (client/tsconfig.json only has project references, so plain `tsc --noEmit` checks nothing)
cd client && npx tsc -b

# Unit tests (engine, walking, package loader, subtitles, talk overlays)
cd client && npm test
python3 -m pytest tools/advkit                 # advkit build kit
node --test tools/test/*.test.mjs              # soft-lock search (milestones, hint trail), docs and validator lints
```

### Validate a scenario (run before every commit that touches scenario.json)
```bash
node tools/validate-scenario.mjs scenarios/blackmarsh/scenario.json
node tools/validate-scenario.mjs scenarios/tilly-and-the-attic-door/scenario.json
node tools/validate-scenario.mjs scenarios/the-harvest/scenario.json --views act1
node tools/validate-scenario.mjs scenarios/the-harvest/scenario.json --views act1 --exclude act1_v6 --showcase   # the gate `make.py check` fails on: 0 errors
```
Errors: duplicate JSON keys, files the scenario uses that git ignores, `use_item` without `item`, object ids used as item ids, unknown item/object/view references, ambient lights missing numeric fields, missing asset files, a sprite sheet whose picture isn't its declared frames (object sprites, sprite sets, `sprite.talk` sheets, cutscene sprites), a line whose voice was recorded for other words (`audio/voice/voices.json`), a `depth_scale` in a pixel-art game, deaths in a `metadata.audience: "young"` game, a bad password (`tools/lint/passwords.mjs`: a code outside 4-12 of A-Z and 2-9, two codes the same, an id twice, a `from_dev_skip` naming no shortcut, no state; its effects and `reveal_when` are checked like any others). Warnings: a sprite block that disagrees with its sheet's sidecar (`sprites/<name>.json`, written by `advkit.sprites.save_sheet`; build the block with `advkit.scenario.sheet`), `dev_skip` milestones but no `setting.passwords` (not in a young or under-20-minute game), a password never revealed, revealed beside a staged moment (a `play_pose`, `traverse` or `sequence`) or starting from a shortcut's tester lines, off-canvas hotspots/sprite anchors, items required but never granted, flags read but never set, unconditional hints after conditional ones, unreferenced files and unused `audio/voice/` clips (one whose recorded words are 75% like a line now silent, or like an end card's reason with one of its epilogue parts, is reported as that line reworded, `tools/lint/reworded.mjs`; `voice.py --report` too), an end card's voice that reads an epilogue part shown only sometimes (put it on the part: `epilogue[].voice`), voiced lines cut off by the next line, state changes in chained delays, off-grid pixel-art sprites; and the lint modules in `tools/lint/` (tests `node --test tools/test/lint.test.mjs`): unknown keys and effect/condition types (`tools/schema-keys.json`, built from types.ts: run `node tools/lint/schema-keys.mjs` after changing types.ts), exits that answer different verbs, a fair hunt (a hiding spot that answers the patrol or a way out of every room it sweeps, `warn_seconds` ≥ 6, a `patrol_near` hint, a first-catch grace), names used before the hero can know them (opt-in `metadata.lint.reveals`), `play_pose` sprites off the hero's size (20%) or spot (30 units) (the legacy `start_hiding` pose chain too), speakers with no portrait in a game that shows portraits (`metadata.lint.no_portrait` exempts the hero), a face sprite under about 24 units tall or wide whose character speaks a line with no portrait (`face-size`), a character described against what the game shows (opt-in `metadata.lint.characters`: `{keth: {names, objects, forbid: ['four-armed']}}`), sprites not lit like their room (brighter than the painting behind them, or the opposite colour cast, through `sprite_filter`; or cut as an opaque box of the painting, which the filter shows as a rectangle), look ranges once a scenario uses them (small details with none, big things that inherit one), stand spots (`stand-spot`: where he ends up for every Hand/use in a walking view, the engine's own `getApproach`, and every `set_view` arrival and look/talk range walk (on a sprite only): his figure over a quarter of a sprite at his depth (on the cat), more than 2 figure widths from the hotspot, or facing up as he says his first line with no `set_character` facing before it; summarised per view, `metadata.lint.stand_spot` accepts one; see them with `preview-hotspots.mjs <scenario> <view> --stands`), an animated sprite a click hides with nothing to carry it off (`vanish`: no `move_object`, `play_animation`, sprite `fade_out` or swap; pickups and poses skipped; `metadata.lint.vanish`), a `delay_then` exactly as long as a `traverse`/`play_pose` beside it (`delay-after-pose`: put the effects in the pose's `then`; a legacy `start_hiding` pose counts its animated sheet's length, a one-shot `play_animation` its frames), and any `delay_then` beside a `play_pose` or `traverse` that shows, hides, gives or scores (`deed timed beside a pose`: a step's `effects`/`at_frame` or the pose's `then`), an `add_item` or `hide_object` beside a `play_pose`/`traverse`, shown while the pose still plays (`deed-before-pose`; `metadata.lint.deed_before_pose` accepts one), a line naming a number of cameras the `view.cctv` feed doesn't show (`cctv-count`), a voiced narration line that only names the sound playing beside it (`read-foley`: "The door bangs." over the slot clank; drop the line, keep the sound), narration tics (`repetition`: a run of 6+ words in 3+ lines of one speaker, or a non-name word opening sentences in 2%+ of them, "Nobody …"; `repeated sentence`: a 5+ word sentence two different things say word for word; `metadata.lint.repetition` sets the thresholds and `allow`), a Talk/Hand/use line where the thing reacts (nods, flickers, creaks) and the interaction shows and plays nothing (`reactions`; `metadata.lint.reactions` accepts an object), a line with a day word ("today", "tonight", "Day one") reachable with no condition at all in a day-loop game (opt-in `metadata.lint.day_words`: `true` or `{flags, strict, allow}`; `day words`), the same line twice on one way through an action (`said twice`), two items a recipe invites the player to try together with no `combinations` entry (opt-in `metadata.lint.near_miss`: chain siblings and look-alikes; alone: `node tools/lint/near-miss.mjs <scenario.json>`), a line no one can get (`shadowed`: an interaction whose conditions are a superset of an earlier one's with the same verb and item, first match; a hint whose conditions are a superset of a later one's, last match; `advkit.scenario.answers_like(own, copied)` leaves such copies out). Grants and flag sets are read from the whole file, so `--exclude` never turns an item granted in a left-out view into "never granted". `--showcase` adds the showcase bar (agent guide → Validate and Prove Solvable), a line that says the room changed when nothing in the room's picture shows it (`words-picture`: change phrases, "goes dark", "swings open", "glows brighter", "is now empty", "has opened", and approach phrases, "is nearer", "is coming on", "getting bigger", "has turned", not bare words; an event bound to no room is read too, fine when a flag it sets is read by a picture; a Look or entry line gated on a flag nothing in the picture reads, or an action whose own line says the thing changes while it draws nothing; `metadata.lint.change_words` replaces the phrases, `words_picture` accepts a flag, object or event), and runs `check-pixel-art.py` and `advkit/audio.py --check` as errors (`--no-media` skips them; the loudness pass reads `comms` as the hero's own voice and `radio` as a radio line, and measures clips under 1.2 s looped too), and prints the Showcase Recipe as a pass/fail/by-eye checklist (`tools/lint/showcase-checklist.mjs`; the winning route's lines (route.json replayed by `route-check.mjs --voice-json`) and the catch-alls voiced: how far by eye, pass/fail with `metadata.lint.route_voiced: true`, a `voice_pending` speaker (or `"catch-alls"`) excused; in a scope with no win the ending rows say "out of scope"; the hero's talk row passes on an owner's `metadata.lint.hero_talk` reason with `talk_facing: "camera"`; a `music_when` that holds the theme back at the start fails) and, with opt-in `metadata.lint.picture_facts` (what the words say each clue picture shows), each picture cropped beside its facts into `playthrough-out/picture-facts/<id>/index.md` as a by-eye row (`tools/lint/picture-facts.mjs`), and the item coverage (`tools/lint/item-coverage.mjs`: per item, the things in rooms where it can be held that answer it only with the generic fallback; coverage %, the least-covered items; warns under 70% in a one-room game and on any opt-in `metadata.lint.item_affinity` pair (`{magnet: ['lantern']}`) with no `use_item`; alone: `node tools/lint/item-coverage.mjs <scenario.json> [--views p] [--exclude p] [--all]`; `script_dump.py` ends with the matrix). `--strict` exits 1 on a warning not accepted by class and count in `metadata.lint.accept` (or `--accept '<json>'`), a count above the accepted one, or a stale entry (`tools/lint/accept.mjs`). `--exclude p[,p]` leaves views starting with a prefix out of every scoped check (lints, showcase bar, loudness pass, checklist, item coverage). Also: `python3 tools/check-pixel-art.py <scenario.json>` (pixel-art crispness), `python3 tools/advkit/voice.py --report <scenario.json> [--views p] [--exclude p[,p]] [--payoff]` (voiced/total per room; no `voices.json` needed; `--payoff` lists the unvoiced lines said as the player scores, dies, wins or opens a phase: the batch to record first), `node tools/preview-hotspots.mjs <scenario.json> <view> --check --mask <floor mask>`, `node tools/check-docs.mjs`.

### Rebuild, check and prove a showcase (one command each)
```bash
python3 scenarios/blackmarsh/scripts/make.py all                 # art, audio, scenario, check (with the showcase bar, --no-media; pixel art a warning while ending_marsh waits on the owner), prove; also: play, cover, pack, check --strict (CI runs it: warnings accepted by class and count, the proof status)
python3 scenarios/tilly-and-the-attic-door/scripts/make.py all  # art, audio, scenario, check, prove; also: repro, pack, play, check --strict (CI runs it)
python3 scenarios/the-harvest/scripts/make.py all               # art, audio, first floor (with the opening), maze, check (fails on a showcase error in Act 1 without the v6 maze; CI runs check), prove (not play)
python3 scenarios/the-harvest/scripts/make.py scenario          # build_first_floor (with the opening) → build_vent_maze_v6 → arrival-spots
python3 scenarios/the-harvest/scripts/make.py first_floor       # scripts/first_floor/ incl. opening.py (its lines wait for each voice; `audio` masters the clips)
python3 scenarios/the-harvest/scripts/make.py idempotence       # scenario steps twice on a temp COPY: the 2nd run must change nothing; lists drift
```
Each `scripts/README.md` says what every script reads and writes.

### Browser checks (dev server running)
```bash
node scenarios/the-harvest/scripts/playthrough/run-all.cjs      # every Harvest suite (regression, intro, alarm, rope, prisoner, features, guard, patrol, walk, vents, full); --package plays the packed zip
node tools/playthrough/route-check.mjs <scenario-id>            # no dev server: route.json replayed through the engine in Node; exits 1 at a step a player couldn't take or without a win, or a closing `reach` step not met, or a password whose day counter differs from the route's where its code is shown (fewer points than the route there: a warning; so is a win short of `max_score`; `--voice-json <file>` writes the lines said on the route and their voices); a first `start` step starts from a password, a dev_skip or the skipped opening (CI runs it for Tilly, Blackmarsh and The Harvest's first floor)
node tools/playthrough/play.cjs <scenario-id> <out-dir>         # shared harness: plays scripts/playthrough/route.json, exits 1 unless it wins (closes a close-up after each step's shot; a choice by exact label, id, then prefix)
node tools/playthrough/tour.cjs <scenario-id> <out-dir>         # screenshots of every stop in tour.json (until_end_card waits out the voices, then the card, 90 s cap)
node tools/playthrough/footsteps.cjs <scenario-id> [view]       # every footstep against the walk frame on screen; exits 1 if one lands off a plant frame
node tools/check-package-in-browser.cjs packages/<id>.zip       # a package plays from blob: URLs
node tools/playthrough/menu.cjs [out-dir]                       # the menu and splash: order of the reveal, doors, keyboard, Build page, guide reader, phones
```

### Art and floors
```bash
node tools/preview-hotspots.mjs scenarios/the-harvest/scenario.json act1_vent_junction --out /tmp/junction.png
node tools/preview-hotspots.mjs scenarios/the-harvest/scenario.json act1_vent_junction --image ~/Downloads/new.webp   # a raw picture before installing it
node tools/preview-hotspots.mjs scenarios/<id>/scenario.json <view> --clean --ghosts                                 # check a floor (rule 16)
node tools/arrival-spots.mjs scenarios/the-harvest/scenario.json --views act1 --write                                # after adding or moving doors/floors
```
Preview colours: gold = object, blue = nav, green = sprite anchor and box (dashed if hidden), red = character footprint.

### The vent maze (v6) by hand
`make.py maze` runs these; by hand the order is:
```bash
python3 scenarios/the-harvest/scripts/augment_vent_maze_v6.py                                   # only after re-running design_vent_maze_v6.py
python3 scenarios/the-harvest/scripts/build_vent_maze_v6.py scenarios/the-harvest/scenario.json # regenerates every act1_v6_* view and v6_* object
node tools/arrival-spots.mjs scenarios/the-harvest/scenario.json --views act1 --write
cd scenarios/the-harvest && python3 scripts/draw_player_map_v6.py; python3 scripts/build_vent_sprites_v6.py; python3 scripts/make_vent_audio_v6.py   # map, art, stand-in audio when they change
```

### New scenario, package, puzzle graph
```bash
node tools/new-scenario.mjs <id> --title "My Adventure" [--generated]   # scaffold (+ manifest entry)
node tools/pack-scenario.mjs scenarios/tilly-and-the-attic-door         # packages/<id>.zip; --lossy, --compact-audio (voices mono 48 kbps; --voice-kbps N), --report --list, --budget N
node tools/pack-scenario.mjs scenarios/the-harvest --views act1 --budget 100
node tools/puzzle-graph.mjs scenarios/<id>/scenario.json --out puzzle-graph.md   # --all for every step
```

### Soft-lock analysis
```bash
# Exhaustive search with the real engine: soft-locked states, the action that doomed them, shortest win, reachable deaths
node --max-old-space-size=6000 tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win
#   --goal flag:x=true | view:<id> | state:<obj>!=<state>   --views <prefix>  --exclude <prefix>  --max N
#   --from-dev-skip --dev-skip N (start from a setting.dev_skip entry)  --then '<effects JSON>'  --ignore-meters  --no-layers
#   --goal skip:N (the state dev_skip N sets up)  --fair-keypads (a code only after its clue)  --summary-json <file>
#   --from-password <id> (start from a setting.passwords state, built as the player gets it: prove a code)

# Prove in milestones, one command: every setting.dev_skip segment (shortcut → the next one's state → --goal), one table, exit 1 on a soft-lock
node --max-old-space-size=6000 tools/softlock-search.mjs scenarios/blackmarsh/scenario.json --milestones --order start,4,2,1,5,0 --max 8000000 --jobs 2
#   --cache <file>: skip a segment whose logic fingerprint matches a past exhaustive pass ("cached (proved <date>)"; make.py prove passes it); each segment is saved as soon as it passes, so a killed run keeps the finished ones
#   --cache-status: with --cache, no search: each segment proven (date) or STALE (what changed), one status line (Blackmarsh's make.py check prints it)
#   --time-budget <s>: stop each segment cleanly (partial report, stats in --summary-json; exit 3 if one ran out of time; no resume)
#   --profile / --compare <old summary.json>: the variables with the most values, and which grew (name it before raising --max)

# A big proof's helpers (agent guide → A proof bigger than one run)
node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal flag:x=true --emit-skip "Skip: x"   # a route-neutral dev_skip entry for the goal
node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win --emit-route route.json          # the shortest win as play.cjs route steps

# Hint trail: the hint the engine shows before each step of the shortest win; warns on off-route, stale and missing hints
node tools/softlock-search.mjs scenarios/tilly-and-the-attic-door/scenario.json --goal win --hint-trail [out.md]   # also with --milestones
```
The search runs layer by layer over one-way variables (exact, and about 10x less memory than a plain search; `--no-layers` cross-checks it), so time, not memory, is the limit. Three exact reductions are on by default: first-time flags (warnings, first lines, also those said on the way through a door, a choice offered until taken) are folded, open dialogues and keypads are inlined instead of kept as states, and retired variables (a flag, object state or item whose every read that counts is behind a guard that can't come back, or comes back only after a move sets it again) are fixed to one value (`--no-fold`, `--no-inline`, `--no-retire` cross-check them; Blackmarsh's drop day → win went from 1.88 M states to 37.5 k with the first two, 35.8 k with all three, the same answers and shortest win). A day loop's clock (`time`, `sched`) can't be merged exactly: no two states on different days were equivalent in a full bisimulation of an 818 k-state segment (docs/HISTORY.md, Dec 4 2026). Flags nothing reads never enter the state. Moves are also not run twice (partial-order reduction, on by default): a move that commutes with the move that reached a state (the engine's reads and writes are recorded as it runs; neither touches what the other reads or writes, nor the room, a dialogue, an event or a guard) is read off its sibling instead of run. Only the running is skipped, never an edge, so the output is the plain search's line for line; the state count doesn't drop, the time does (Blackmarsh: 52-57% of moves skipped per segment, 22-35% less search time; `--no-por` switches it off, `--check-por` runs the skipped moves too and stops on any mismatch). Events are part of the state, so a one_shot event fires in every branch that reaches it (before Dec 5 2026 every engine shared one record, so it fired in the first branch only); only the bit the engine reads is kept, "fired" for a one_shot event and "trigger held" for a repeatable one (exact; `--keep-event-bits` keeps both: The Harvest's gap → override 181,610 states against 93,322, the same answers). Run it after any change that adds `remove_item`, `consumes: true`, irreversible `set_state`/`hide_object`, gated navigation or dialogue choices.

The Harvest's milestones (`make.py prove` runs the maze zones):
```bash
N="node --max-old-space-size=7000 tools/softlock-search.mjs scenarios/the-harvest/scenario.json --views act1 --from-dev-skip --ignore-meters"
$N --then '[{"type":"set_flag","flag":"in_vents","value":"true"},{"type":"set_view","view":"act1_vent_junction"}]' --goal view:act1_v6_warren   # Outer Ducts
$N --dev-skip 1 --goal flag:in_core=true          # the Gut
$N --dev-skip 2 --goal view:act1_airlock_bay      # the Purge Core
F="node --max-old-space-size=7000 tools/softlock-search.mjs scenarios/the-harvest/scenario.json --views act1 --exclude act1_v6"
node --max-old-space-size=3500 tools/softlock-search.mjs scenarios/the-harvest/scenario.json --views act1 --exclude act1_v6 --ignore-meters \
  --from-dev-skip --dev-skip 3 --goal skip:4 --max 4000000                       # after the wake-up → across the gap, one leg (exhaustive: 1.68 M states, 0 soft-locked, a 15-action win, ~41 min)
$F --from-dev-skip --dev-skip 4 --goal flag:security_locks_overridden=true       # across the gap → override (exhaustive, 0 soft-locked)
$F --from-dev-skip --dev-skip 5 --goal view:act1_ventilation_shaft               # after the override → the shaft (exhaustive, 0 soft-locked)
```
Latest results per milestone are in docs/HISTORY.md and the review files.

---

## Roadmap

1. The showcases to green on the review panel (see the dashboard): The Harvest's first-floor generator and engine-purity migration (`scenarios/the-harvest/ENGINE_PURITY_PLAN.md`), then its maze story and escape (one game, no acts), Blackmarsh's remaining art and voices, Tilly's last two pictures.
2. Inline puzzle widgets (dial, combination lock, toggle panel, sequence).
3. Killer AI state machine (or retire it from the schema in favour of patrols and pursuers).
4. Steam release on top of the package format: the plan and its milestones are `docs/STEAM.md` (Electron + steamworks.js, subscribed Workshop folders on the Play grid with the same card, the validator and soft-lock proof as the publish gate, `metadata.tags` → Workshop tags, and online co-op for up to four cursors over Steam lobbies and peer-to-peer messages: the host's engine decides, the others follow its commands; no server of ours).
5. A tooling server, likely Spring Boot (validation, editor API, save sync): planned, not started.
6. Idea, not planned (owner, Dec 13 2026): opt-in play analytics for Workshop builders (where players get stuck or quit, per milestone and room): `docs/STEAM.md` → "Idea for later: play analytics for builders".
7. Idea, not planned (owner, Dec 13 2026): matchmaking with strangers by Workshop adventure, paid for by a cosmetic supporter flair on the cursor (supporter pack or DLC; play stays free); brainstorm with the owner first: `docs/STEAM.md` → "Idea for later: matchmaking and a supporter flair".
