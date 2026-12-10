# Steam Workshop: the plan

A plan, not built yet (Dec 2026). It says how an adventure package becomes a Steam Workshop item, what the engine
already has for it, what is missing, and the order to build it in. CLAUDE.md → North Star point 3.

## What already works

- **The package.** `node tools/pack-scenario.mjs scenarios/<id>` writes `packages/<id>.zip`: `scenario.json`, every
  file it uses, `design.md` and credits, inside one top folder named after the id. The validator runs first and nothing
  is written on an error. Testing shortcuts (`setting.dev_skip`) are left out; passwords ship.
- **Loading from anywhere.** Every asset URL goes through `resolveAsset()` (`client/src/engine/assetResolver.ts`). A
  `.zip` opened in the browser is unzipped into blob: URLs and registered with `registerPackage()`
  (`client/src/packageLoader.ts`); `setAssetBase(url)` serves every scenario from another origin. The same scenario
  plays from `/scenarios/<id>/`, a CDN or a dropped file, with no change to it.
- **One card.** Every adventure is shown with `AdventureCard` (cover, title, tagline, tags, difficulty, play time,
  points, About). The Play an adventure page already holds a "Steam Workshop: coming soon" side card.
- **The quality gate.** `tools/validate-scenario.mjs` (errors, `--strict` warnings, `--showcase` bar) and
  `tools/softlock-search.mjs` (exhaustive soft-lock proof, `--milestones` for big games).

## A package as a Workshop item

| Workshop item field | Comes from |
|---------------------|------------|
| Content folder | The unzipped package (one top folder, `scenario.json` at its root). Steam stores folders, not our zip; the desktop app reads the folder directly. |
| Title | `metadata.title` |
| Description | `metadata.description`, then `metadata.tagline`, `made_note` and `credits` |
| Preview image | `metadata.cover` (16:9; re-encoded to a JPEG under Steam's 1 MB preview limit by the publish tool) |
| Extra previews | `metadata.cover_video` (as a preview video link where allowed) and a few room paintings |
| Tags | `metadata.tags` (below) |
| Visibility | Private on first upload; the builder makes it public from Steam |
| Change note | `metadata.version` plus a one-line note the builder types |
| Metadata string | `{ "id", "version", "engine": <engine version>, "proof": <proof summary> }` (JSON, under Steam's 5 KB) |

**Tags.** An item can carry any tag strings, but the Workshop page browses and filters only by the tags the app
declares in its Steamworks settings, so the tags must come from one shared list. So:

1. The app declares the three families as tag categories: **Theme**, **Feature**, **Style** (SCENARIO_SCHEMA → Tags),
   each with a curated list (Theme: sci-fi, horror, prison break, for kids, mystery, comedy, fantasy …; Feature: day
   loop, patrols, hiding, vent maze, cutscenes, passwords, voiced …; Style: VGA pixel art, painterly, fully voiced …),
   plus **Difficulty** (Easy, Medium, Hard from `difficulty_rating`) and **Length** (from `play_time`).
2. The publish tool maps each `metadata.tags` entry to a declared tag by its words, case-insensitively ("theme: prison
   break" → Theme / Prison break). A tag with no match stays on the card but is not sent; the tool lists it, so the
   builder can rename it or ask for it to be added to the list. Up to 10 tags go up (`metadata.tags` first).
3. The validator's tags lint (`tools/lint/tags.mjs`: at most 10, each 24 characters or fewer) keeps tags within Steam's
   limits already.

## The publish gate

`publish-workshop` (a new tool, `tools/publish-workshop.mjs`) refuses to upload unless:

1. `validate-scenario.mjs --strict` passes (0 errors; warnings only where `metadata.lint.accept` accepts them).
2. `softlock-search.mjs` proves the game winnable with no soft-lock: `--goal win` for a small game, `--milestones`
   (with its `--cache`) for a big one. A proof that ran out of states or time blocks the upload. The summary (states,
   date, exhaustive) goes in the item's metadata string, so the Play grid can show "proven finishable".
3. `pack-scenario.mjs` packs it within the package budget (`--budget`).
4. The package plays in the desktop app (a headless launch that loads it and reaches the first room, like
   `tools/check-package-in-browser.cjs`).

A Spring Boot tooling server (Roadmap 5) could later run this gate as a service: the builder uploads a package, the
server validates and proves it (soft-lock searches take minutes to hours, which suits a queue, not a laptop) and
returns a signed proof the publish tool attaches. The engine stays client-side.

## The desktop app

Steam needs a native program; the engine is a web app. Wrap it:

| | Electron + steamworks.js | Tauri + a Steamworks binding |
|---|---|---|
| Size | ~100 MB (ships Chromium) | ~10 MB (system webview) |
| Rendering | One Chromium everywhere: the browser suites test exactly what ships | WebView2 / WKWebView / WebKitGTK: three engines to test (pixel-art `zoom`, audio autoplay, video codecs) |
| Steamworks | `steamworks.js`: overlay, achievements, Workshop (UGC) subscribe, query, upload | Rust crates (`steamworks`), more glue to write |
| Fit | The safer first build | A later size optimisation |

**Choice: Electron + steamworks.js first.** The renderer is the existing Vite build unchanged; the main process adds
three small things:

1. **Workshop folders.** On start (and on Steam's item-installed callback) it asks Steam for the subscribed items and
   their install folders, and gives the renderer a list `{ id, version, folder }`.
2. **Serving them.** A custom protocol (`adventure://<workshop id>/<path>`) maps to each install folder, read-only.
   The renderer calls `setAssetBase()` per scenario, or `registerPackage()` with `adventure://` URLs instead of blob:
   URLs, so `resolveAsset()` needs no change.
3. **Saves and passwords.** `localStorage` keeps working inside Electron; Steam Cloud syncs the app's save folder later.

## Subscribe to play

1. The player subscribes on the Workshop page in Steam (or from a Browse panel in the app, through the UGC query API).
2. Steam downloads the item's folder; the app's main process sees it installed.
3. The Play an adventure page lists it after the Showcase adventures, with the same `AdventureCard` (no special
   size or layout; at most a small badge, as the owner's rule says). The card's metadata is read from the folder's
   `scenario.json`, exactly as the manifest's scenarios are.
4. Unsubscribing removes it from the grid; its saves stay until the player clears them.

## Versions and updates

- `metadata.version` is the builder's version; every upload also gets Steam's own update time.
- Steam updates subscribed items on its own; the app reloads the grid when an item changes.
- A save records the scenario's id and version. Loading a save made on an older version warns and offers a fresh
  start or a password (passwords are milestone states, so they survive most updates: the reason every showcase has one
  per proven milestone).
- The engine version a package needs goes in the metadata string; the app refuses a package that needs a newer engine
  and says to update.

## Milestones, in order

1. **Desktop shell.** Electron wraps the Vite build; the browser suites (`menu.cjs`, `play.cjs`) run against it. No
   Steam yet.
2. **Local folder adventures.** The app loads unzipped package folders from a local `adventures/` folder through the
   `adventure://` protocol, shown on the Play grid with the same card. (This is the Workshop path without Steam.)
3. **Steamworks in the shell.** `steamworks.js`, the overlay, an app id; the subscribed items' folders feed step 2.
4. **Publish tool.** `tools/publish-workshop.mjs`: the gate above, the tag mapping, the preview image, upload and update
   through the UGC API; a dry run that prints what it would send.
5. **Browse in the app.** A Workshop panel on the Play page (UGC query: by tag, most subscribed, newest), subscribe
   from there; the "coming soon" side card becomes it.
6. **Save versions.** Saves carry id and version; the older-version warning; Steam Cloud for saves.
7. **Release.** Steam store page with the three Showcase adventures shipped in the app; Workshop open to builders.
8. **Later: the tooling server.** Validation and soft-lock proofs as a service, signed proof summaries shown on cards.
