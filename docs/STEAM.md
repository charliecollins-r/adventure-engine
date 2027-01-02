# Steam: the full plan

It is the plan for Adventure Engine as a Steam app, and the record of what is built (December 2026: the desktop app,
co-op over Steam lobbies, and the Workshop's play and publish sides; see Milestones). The plan covers the desktop
app, Steam Workshop (players subscribe to adventures, builders publish them), online co-op for up to four players with
a cursor each, and the rest of Steam (cloud saves, achievements, presence, the store). It replaces the Workshop-only
plan that was here before.

## Where it stands, in short

The desktop app (`desktop/`, Windows build: `desktop/scripts/package-win.cjs`) plays the adventures, any adventure folder dropped beside it and the ones you subscribe to on Steam Workshop. Builders publish with `node tools/publish-workshop.mjs adventures/<id>` (validated, proven finishable and packed first). In a co-op lobby the host can choose a Workshop adventure too: each friend's app fetches it and Begin waits until everyone has the same version. The Workshop side is built and tested against stand-ins, and waits for its first run against Steam's servers; meanwhile the Workshop preview shows our first Workshop adventure, The Tinker and the Stolen Tick, and nine more of ours marked "Coming soon" in our own Workshop UI on the website, the dev server and in the desktop app without Steam (The Workshop preview, below); the store page and the game's own Steam ID are still to come (the rest of this page). Everything you play is free; the one thing for sale is the **Supporter Pack**, a small Steam DLC that gives your pointer a pixel-art cursor set for every verb (Moonsilver), on your screen and on your friends' in co-op. It changes the look, never the play; choose it under **Cursors** on the menu or in the game's ☰ menu.

## The shape of it

- **One free app on Steam.** It ships the five adventures in `adventures/manifest.json` (owner, Dec 27 2026: Follow the Water, the Marguerite, Halfmoon Ledge, Blackmarsh, Tilly). Everything else comes from the Workshop.
- **100% client.** No server of ours anywhere. Steam supplies what a server would: Workshop storage, lobbies,
  friend invites, peer-to-peer messages through Valve's relays, cloud saves. The engine keeps running in the player's
  app, as it does in the browser today.
- **Adventures stay data.** A Workshop item is an adventure package (an `adventure.json` and its pictures and sounds),
  never code. The app runs nothing a builder wrote.
- **Co-op is the engine's, not each adventure's.** Any adventure plays with up to four people, each with their own
  cursor, verb and held item, all sharing one hero. An adventure can opt out; it never has to opt in or add anything.
- **Everything is tested without Steam first.** Each part has a stand-in that runs here (a local folder for the
  Workshop, a same-machine connection for co-op), so the agent proves it before a Steam account is involved.

## What steamworks.js gives us

The app is Electron with [steamworks.js](https://github.com/ceifa/steamworks.js) (0.4.0, checked December 2026 against
its `client.d.ts`). What each part of this plan needs from it:

| Need | steamworks.js | Notes |
|---|---|---|
| Start, app id | `init(appId)`, `restartAppIfNecessary` | |
| Overlay in Electron | `electronEnableSteamOverlay()` | The overlay needs the window repainted each frame; test it early, it is the usual Electron trouble spot. |
| Workshop: subscribed items | `workshop.getSubscribedItems`, `installInfo` (folder), `state`, `download`, `downloadInfo` | |
| Workshop: subscribe from the app | `workshop.subscribe` / `unsubscribe` | |
| Workshop: browse | `workshop.getAllItems` (paged queries by type), `getItem(s)` | |
| Workshop: publish | `workshop.createItem`, `updateItem(WithCallback)` (title, description, change note, preview, content folder, tags, visibility; upload progress) | `needsToAcceptAgreement` comes back on a builder's first upload. **No metadata string, no extra previews, no key-value tags**: see "Gaps" below. |
| Lobbies | `matchmaking.createLobby(type, max)`, `joinLobby`, `Lobby` (members, owner, `getData`/`setData`, `setJoinable`, `openInviteDialog`) | Lobby data is a small string map, enough for the session's facts. |
| Joining from the friends list | callback `GameLobbyJoinRequested`; `+connect_lobby <id>` on the command line when the app wasn't running | |
| Who joined or left | callbacks `LobbyChatUpdate`, `LobbyDataUpdate` | |
| Messages between players | `networking.sendP2PPacket(steamId, type, Buffer)`, `readP2PPacket`, `acceptP2PSession`; callbacks `P2PSessionRequest`, `P2PSessionConnectFail` | Steam's older peer-to-peer API: `Reliable` up to 1 MB a packet, `Unreliable` up to 1,200 bytes. It falls back to Valve's relays when a direct connection fails. Valve recommends the newer `ISteamNetworkingMessages`, which steamworks.js doesn't wrap. |
| Presence | `localplayer.setRichPresence(key, value)`, `localplayer.getName`, `getSteamId` | No avatars: players are shown by name and colour. |
| Cloud saves | `cloud.readFile/writeFile/listFiles/deleteFile` | |
| Achievements and stats | `achievement.activate`, `stats.getInt/setInt/store` | Defined once for the app in Steamworks; adventures can't add their own. |
| Steam Deck | `utils.isSteamRunningOnSteamDeck`, `showGamepadTextInput`, `showFloatingGamepadTextInput` | The on-screen keyboard for typing a password code. |

**Gaps, and what we do about them.**

1. **No Workshop metadata string.** The old plan put a proof summary there. Instead it travels inside the content
   folder as `proof.json` (written by the publish gate), which the app reads after download like `adventure.json`. A
   card can only show "proven finishable" once the item is downloaded, which is when it matters anyway.
2. **The older networking API.** Fine for four players sending small JSON messages. If it ever isn't (it is
   deprecated, though still working), the transport is one module behind an interface; a small native addon or a fork
   of steamworks.js could wrap `ISteamNetworkingMessages` instead.
3. **No Steam lobby chat messages.** Not needed: the lobby's own text chat goes over the same peer-to-peer messages
   as everything else (below), and players talk on Discord or Steam's own voice chat.

## Part 1: The desktop app

**Electron, with steamworks.js, wrapping the existing Vite build unchanged.** Electron over Tauri because one Chromium
everywhere means the browser suites (`menu.cjs`, `play.cjs`, `tour.cjs`) test exactly what ships: pixel-art `zoom`,
audio autoplay and video codecs behave the same on every machine. Tauri stays a later size optimisation (~10 MB
against ~100 MB).

The main process does five things; the renderer is today's client:

1. **Steam.** `init`, the overlay, callbacks pumped on a timer, a narrow bridge to the renderer.
2. **Adventure folders.** The Workshop's subscribed items, a local `adventures/` folder (for builders and for testing
   without Steam), and the shipped showcases, listed as `{ source, id, version, folder }`.
3. **Serving them.** The window loads the client build from a privileged `app://game` origin (built, milestone 1:
   `desktop/main.cjs`). `app://game/adventures/<id>/<path>` is answered from the adventure folder `<id>`, with paths
   refused if they climb out of it, and `app://game/adventures/manifest.json` is made on the spot from the showcases'
   manifest plus every folder found. The page reads its adventures exactly as on the dev server, so neither
   `resolveAsset()` nor the menu changes, and localStorage (saves, codes) persists on the fixed origin. A Workshop
   folder joins the list the same way (milestone 4). Dropped zips still play through `registerPackage()` as today
   (proven Dec 13 2026: packed, hand-zipped flat and hand-zipped nested packages, `tools/check-package-in-browser.cjs`).
4. **Co-op transport.** Lobby and peer-to-peer calls, with messages passed to and from the renderer (Part 3).
5. **Saves.** Steam Cloud files behind the same `saves.ts` functions (Part 4).

**Security.** `contextIsolation` on, `nodeIntegration` off, a preload that exposes only a small `window.steam` API
(list adventures, Workshop actions, lobby, send, on message, cloud, presence), a strict Content Security Policy, and no
remote content loaded into the window. Workshop items are data the engine reads, never scripts.

**Platforms.** Windows first. Linux native next, which is also the Steam Deck build (or the Windows build under
Proton; test both). macOS later (signing and notarisation).

**Steam Deck.** 1280x800: the game is already a scaled 16:9 picture, so the work is the menus, Build page and guide
reader at that size, a default controller layout (trackpad as the mouse, triggers as left and right click, a button
for the item tab), and the on-screen keyboard for password codes. Aim for "Verified".

## Part 2: The Workshop

### A package as a Workshop item

| Workshop item field | Comes from |
|---|---|
| Content folder | The unzipped package, `adventure.json` at its root, plus `proof.json` from the publish gate. Steam stores folders, not our zip; the app serves the folder at `app://game/adventures/<id>/`. |
| Title | `metadata.title` |
| Description | `metadata.description`, then `tagline`, `made_note`, `credits`, and a last line with the engine version it needs |
| Preview image | `metadata.cover` (16:9), re-encoded to a JPEG under Steam's 1 MB preview limit |
| Tags | `metadata.tags` (below) |
| Visibility | Private on first upload; the builder makes it public from Steam or the app |
| Change note | `metadata.version` plus a line the builder types |

**Tags.** Items can carry any tag, but the Workshop browses only by the tags the app declares in Steamworks, so they
come from one shared list:

1. The app declares the tag families (ADVENTURE_SCHEMA → Tags) as categories: **Theme**, **Feature**, **Style**, each
   with a curated list, plus **Difficulty** (from `difficulty_rating`), **Length** (from `play_time`) and **Co-op**
   (every adventure that doesn't opt out).
2. The publish tool maps each `metadata.tags` entry to a declared tag by its words, case-insensitively ("theme:
   prison break" → Theme / Prison break). A tag with no match stays on the card but isn't sent, and the tool lists it.
   Up to 10 go up.
3. The validator's tags lint (`tools/lint/tags.mjs`: at most 10, 24 characters each) already keeps them in bounds.

### The publish gate (built, Dec 17 2026)

`tools/publish-workshop.mjs` (tests: `tools/test/publish-workshop.test.mjs`) refuses to upload unless, in order:

1. `validate-adventure.mjs --strict` passes.
2. `softlock-search.mjs` proves it winnable with no soft-lock: `--goal win` for a game without `setting.dev_skip`,
   else `--milestones --goal win` with the adventure's `scripts/proof_cache.json` (segments already proven are read
   from it). A capped search, one out of time, a soft-lock or an unreachable goal blocks the upload. Its summary
   (states per segment, date, the engine version) goes into the package as `proof.json`. `--max-states` and
   `--proof-args '<JSON array>'` (e.g. `["--views","act1"]`) pass through to the search.
3. `pack-adventure.mjs` packs it (with its `pack.json`), and the zip is unzipped into a fresh staging folder (an entry
   that would land outside it refuses the package). Only the packed files and `proof.json` are in that folder: nothing
   else from the builder's disk can go up.
4. The staging folder passes `checkFolder()` from `desktop/workshop.cjs`, the very check every player's app runs on
   a subscribed item (below), so a builder finds out first.

Then it uploads with steamworks.js from `desktop/node_modules` (Steam running and signed in): `createItem` the first
time (the id is kept in `<adventure>/workshop.json`, so later runs update the same item; `--item <id>` names one),
then `updateItemWithCallback` with the title, description, change note, preview, tags, the staging folder as the
content, and visibility **private** for a new item (`--visibility private|unlisted|friends|public`; an update keeps
the item's visibility unless given). Upload progress prints as it goes. When Steam answers `needsToAcceptAgreement`,
the tool prints the Workshop legal agreement link: the item stays hidden until the uploader accepts it.
`--dry-run` runs every gate and prints everything it would send, without Steam; `--keep` keeps the staging folder.

- **Preview**: `metadata.cover` as it is when it is a PNG, JPEG or GIF under 1 MB, else re-encoded to a JPEG under
  1 MB with Python's Pillow (the showcases' covers are WebP). Without Pillow the item goes up without a preview.
- **Tags**: `metadata.tags` without the family prefix ("theme: prison break" → "Prison break"), commas dropped, at
  most 10 of at most 24 characters. Spacewar declares no tags, so they show on the item but aren't browsable until
  our own app declares its list (milestone 5).
- **Description**: `metadata.description`, `tagline`, `made_note`, `credits` (repeats dropped) and a last line with
  the engine version it needs; title at most 128 characters, description and change note at most 8,000.
- **Not built yet**: step 4 of the old plan (a headless launch of the package; `check-package-in-browser.cjs` needs
  the dev server, so it stays a builder's own check), and the desktop Build page's **Publish** button. The plan for
  the button: the gate is the point, so the app must run the same gate, not a lighter one. The validator and the
  soft-lock search are plain Node over the engine; ship them in the desktop app as a bundled script run by Electron's
  own Node (`utilityProcess`, its own process, a heap cap and a time budget, killed when the window closes), never in
  the page. The button picks a folder, runs validate → prove (with the folder's proof cache) → pack → `checkFolder()`
  with live progress, shows the first failure in plain words with a link to the guide's section, and only then asks
  for the title, tags (our list) and visibility (private first) and uploads with the same code as
  `publish-workshop.mjs` (moved into a shared module the tool and the app both use). A proof bigger than the budget
  says so and points to the command line; it never uploads unproven.

### Subscribe to play (built, Dec 17 2026)

1. The player subscribes in our own browse panel (below): the Play page's **Steam Workshop** tile opens it (Browse
   the Workshop). Steam's own Workshop page is still there for ratings, comments, collections and reports: **Open in
   Steam** in the panel's header (and in an item's About) opens it in the Steam overlay; the tile's **In Steam** opens
   it in Steam's own window (`steam://openurl/…`, for when the overlay doesn't show over the game).
2. Steam downloads the folder (the app asks with `download()` for a subscribed item not on disk); while it downloads,
   the item has a card with a progress bar. Once installed, the app checks the folder (below) and lists it in the
   manifest as `ws-<item id>`; the Play page adds it after the shipped adventures with the same `AdventureCard`, a
   small **Workshop** badge in the card's badge corner, and in About its Workshop page and **Unsubscribe** (asked
   twice). An item that fails the check gets a card saying why it can't be played. A lobby with friends leaves
   Workshop items out until milestone 8 (a guest may not have the item).
3. Unsubscribing removes it from the grid at once (Steam deletes the folder when the app quits); its saves stay.

**The app's check on every subscribed item** (`desktop/workshop.cjs`, tests `desktop/test/workshop-unit.cjs` and the
Workshop part of `test/smoke.cjs`). An item is a stranger's data, never code:

- The folder is walked without following links: a symlink or junction anywhere, or a folder that is one, refuses the
  item (it could point outside). So does any script, page or program file (the `REFUSED` list: `.js .mjs .html
  .htm .xhtml .xml .wasm .exe .dll .bat .ps1 .sh .py .lnk …`; an SVG picture is allowed). OS clutter (`.DS_Store`,
  `Thumbs.db`) is ignored. Limits: 5,000 files, 1,000 folders, 12 deep, 256 MB a file, 1 GB in all, adventure.json
  32 MB, paths 240 characters. Steam's folder must be named by the item's own id.
- `adventure.json` must parse as an adventure (an object, a `metadata` object with a title, at least one view). The
  game gets a checked copy: `metadata.id` set to `ws-<item>` (an item can't pose as a showcase or another item, and its
  saves and codes are its own), `showcase`, `highlight`, `menu_audio(_volume)` and `setting.dev_skip` removed, and a
  cover path that isn't a plain relative path dropped. The menu also keeps every card fact to its type, so a title
  that is an object can't crash it.
- Files are served only from inside the folder's real path, resolved again on every request (a file swapped for a
  link after the check is not served), only with a picture, sound, video, font or text type set by the app
  (`SERVE_TYPES`: never sniffed), and with `Content-Security-Policy: default-src 'none'; …; sandbox`, so nothing in
  it could ever run as a page. The page's own CSP (no remote origins, no inline scripts) is unchanged. Local
  adventure folders (`ADVENTURE_DIR`) are served by the same rules now.
- The page reaches the Workshop through checked calls on `window.adventureSteam`: `workshopList()`,
  `workshopUnsubscribe(item)` (only an item Steam lists as subscribed), `workshopOpen(item | null, 'overlay' |
  'steam')` (URLs built by the app from a numeric id, never by the page; an item only if subscribed or listed by the
  browse panel), `workshopFetch(item)` (a lobby host's pick, milestone 8) and the browse panel's three
  (`workshopBrowse`, `workshopSubscribe`, `workshopPreview`, below). Main answers only the game's top frame on
  `app://game/`; every answer is a plain value, none ever rejects.
- `ADVENTURE_WORKSHOP_FAKE=<folder>` stands in for Steam's Workshop: each sub-folder named by digits is a subscribed,
  installed item, and each under `available/` is on the Workshop but not subscribed (the smoke test uses it; so can a
  builder testing without Steam). The browse panel's catalog is made from both: titles, taglines and tags from each
  adventure.json, the cover as the preview, and `<folder>/catalog.json` (keyed by item id) to override any field (a
  title, `banned`, another app's `creatorAppId`, a `previewUrl`) for testing.

### The browse panel (built, Dec 27 2026)

Our own UI over Steam's backend: browsing, sorting, tags and subscribing happen in the app, in the menu's look, with
every item shown as the same `AdventureCard`; ratings, comments, collections and reports stay on Steam's page, one
click away (**Open in Steam**).

- **What the player sees** (`client/src/components/WorkshopBrowser.tsx`, opened from the Workshop tile): sort tabs
  (Most popular, Newest, Trending: the last week's, Subscribed), tag chips (all of them must match; at most five; not on
  Subscribed), pages of 50, and a card per item with its Workshop badge, its preview, its tagline and tags, and one
  button: **Subscribe**, then Subscribing…, Downloading n%, and **▶ Play** once it is checked and installed (with
  friends in the lobby it says Subscribed ✓, and the item is chosen from the Play page). About shows its subscribers,
  how liked it is and when it was updated, and **Open in Steam** for its page. Keyboard: the arrow keys move between
  tabs, Tab stays inside the panel, Esc closes About first, then the panel, and focus goes back to the tile. It fits a
  landscape phone (844x390: one scrolling line of controls), and is still under reduced motion. In a plain browser the
  tile says the Workshop is in the desktop app, as before (on the dev server and the website the Workshop preview stands in, below).
- **The bridge** (`desktop/workshop-browse.cjs`, wired in `desktop/workshop.cjs`, exposed by `desktop/preload.cjs`):
  `workshopBrowse({ sort, tags?, page })` asks Steam's `getAllItems` for **this app's items only** (creator and consumer
  both our App ID; anything else Steam returns, or a banned item, is dropped), `workshopSubscribe(item)` subscribes and
  starts the download, `workshopPreview(item)` gives the item's preview picture. Every argument is checked in the
  preload and again in main (a sort from the list, at most five tags from our list of names, a page 1-200, an item id
  of digits); every Steam call is bounded (20 s); every answer is a plain value (`{ ok: false, reason }` with a reason
  from a fixed list: no-steam, busy, bad-request, not-listed, failed), never a rejection.
- **Pacing**: one query at a time, 250 ms apart, at most 30 a minute, the same answer kept 30 s (not for Subscribed);
  at most 10 subscribes a minute; four previews at a time, 200 waiting at most, the last 150 (48 MB) kept.
- **Subscribing is narrow**: only an item a browse answer listed in this run (so a page can't subscribe the player to
  an arbitrary id), and `workshopOpen` opens only an item that is subscribed or was listed.
- **Each item is reduced** to checked fields before the page sees it: the id (digits), title (128), short description
  (300), tags (10 of 24), subscriber count, votes and update time as whole numbers in range, and whether it has a
  preview. Owner names and file sizes aren't given (steamworks.js 0.4.0 doesn't return them). Its words are cleaned
  as builders' words always are (Untrusted builders, below), plus BBCode and links taken out.
- **Previews never widen the page's CSP**: the page never gets a URL. Main fetches the preview itself (Node's
  `fetch`, no cookies, redirects followed by hand, at most two) only from Steam's own picture hosts
  (`images.steamusercontent.com`, `steamuserimages-a.akamaihd.net`; https, exact names, every redirect checked again),
  at most 1 MB in 15 s, keeps it only if its first bytes are a PNG, JPEG, GIF or WebP (never SVG, never what the
  server says it is), and hands the page a `data:image/…;base64` URL, which `img-src data:` already allows. The page
  asks by item id only, and the card takes a cover only if it is such a `data:` URL (`safeCoverSrc`).
- Tests: `desktop/test/workshop-browse-unit.cjs` (arguments, text, hosts, redirects, sizes, types, pacing, the
  narrow subscribe, the IPC never rejecting), the browse part of `preload-unit.cjs` and `test/smoke.cjs` (the real
  Electron app with the stand-in Workshop: listed, previewed, subscribed, the panel opened and closed), Vitest
  (`client/src/workshop.test.ts`, `WorkshopBrowser.test.ts`: each state and button), and
  `tools/playthrough/workshop-browse.cjs` (the dev server and a stand-in bridge: sorts, tags, pages, subscribe to
  play, keyboard, desktop and phone screenshots, a plain browser, and every hostile fixture shown as text).

### The Workshop preview (built, Dec 28 2026)

The owner's ask (Dec 28 2026): "since we are using tinker as the first high quality steam workshop contribution and
because we're going to be doing our own UI for it, lets just place tinker in there as if it was coming from steam
workshop (i dont have the app ID to set this up for real yet) - mock data almost for it but use the real adventure."
Then: "I want 10 (including tinker) beautiful options in workshop ... mark them with a banner saying coming soon ... as
our dark factory is able to complete these 9 more over the next month or so we will unmark them as coming soon and
simply treat them similar to tinker."

- **What it is** (`client/src/workshopPreview.ts`): a stand-in Workshop of ten items read from our own catalog,
  `client/public/workshop-preview/catalog.json`, with the same shape as the desktop app's bridge (`WorkshopBridge` in `client/src/workshop.ts`: list, unsubscribe,
  open, fetch, browse, subscribe, preview). So nothing is special-cased: the Workshop tile opens the same browse panel,
  the item is the same `AdventureCard` with the Workshop badge, Subscribe → Downloading n% → **▶ Play**, and once
  subscribed it joins the Play page's row like any subscribed item (Unsubscribe in About). The Tinker is never in
  `adventures/manifest.json`.
- **The catalog: the Tinker, then nine coming soon.** Each entry has an `item` (a fixed, made-up published file id:
  `9000000001` the Tinker, `9000000002`-`9000000010` the rest), a `slug` and a `status`. The Tinker is `available`
  with its `folder`; the nine in-house adventures still to be built by the dark factory are `coming_soon` with a
  `title`, a spoiler-free `tagline` and `tags` (the panel's chips and `theme: …` tags), and no picture yet (an
  optional `thumbnail`, `thumbnails/<slug>.webp`, is still read): The Weather Keeper of Skerra, The Last Ferry to Ostend, The Understudy, Frost on the
  Glass, The Cartographer's Apprentice, Silver Bell Gulch, The Halcyon Above the Clouds, The Lantern Inn at Kurayami
  Pass and The Tomb Builder's Daughter. A coming-soon item is the same card with the gold ribbon reading **Coming
  soon**, on a plain backdrop in its own muted hue (`NoCover` in `AdventureCard.tsx`: one of eight dark hues picked
  from the id by `plainHue`, in hard bands with a faint CSS dither; any card without a cover gets it), and a button that reads Coming soon and can't be pressed (its tooltip says it isn't
  out yet); it can't be subscribed, fetched or played and never joins the Play page's row. Every tab lists the
  playable items first, then the coming-soon ones, each in the catalog's order (no made-up popularity); Subscribed
  lists only what is subscribed; the tag chips filter across all ten. The catalog is ours, but it is read the careful
  way (`parseCatalog`): ids digits, statuses known, folders plain names, thumbnails plain paths under `thumbnails/`,
  every word cleaned and shown only as text; the Tinker is kept if the file is missing or broken.
- **Releasing one** (as each passes the dark factory's bars): give it its folder under `adventures/` (never on the
  manifest), then in its catalog entry set `"status": "available"` and `"folder": "<id>"` (its title, tagline, tags
  and thumbnail then come from its adventure.json and cover; the extra fields are ignored). `tools/stage-pages.mjs`
  and the desktop app (`PREVIEW_FOLDERS`, read from the built catalog) pick up every available folder by themselves.
- **The Workshop tile's thumbnails**: the first Most popular items' previews (`useWorkshopThumbs` in
  `WorkshopCard.tsx`, through the bridge's `workshopPreview`, so the same sniffed `data:` URLs and `safeCoverSrc`):
  items without a picture are skipped, so today the Tinker's alone; nine make a wall of three by three, a coming-soon
  one dimmed with the ribbon's gold across its corner; three or fewer make one row of tall frames; with Steam
  answering, Steam's own previews. Playing alone, the tile is split (owner, Dec 29 2026): the Workshop in its top two
  thirds, **Load an adventure file** in its lower third (it replaced the bar under the row of cards).
- **The thumbnails' pictures, removed** (Dec 29 2026, the owner: "they all look too AI to me so we'll wait until we
  have actual intros for each of them before extracting thumbnails (similar to how we did tinker)"): each gets its
  picture from its own opening once built. They were (Dec 28 2026) nine Gemini pictures (`gemini-3.1-flash-image`, 1376x768, house-style
  pixel art with a hero in the middle third so a tall centre crop works, "no text, no numbers or labels"), ten calls,
  $0.67 in all: Silver Bell Gulch was drawn twice, its first take having a lettered sign. Each prompt named the scene,
  the hero at its centre and the light (Frost on the Glass: "a fifteen-year-old housemaid in a grey dress, white apron
  and cap stands holding a brass oil lamp up to a tall sash window whose frosted glass glows faintly blue"). Saved as
  WebP, 123-206 KB each, under `client/public/workshop-preview/thumbnails/` (deleted).
- **Only the Workshop's side is mock.** The item (`ws-9000000001`, a fixed, made-up published file id) plays the real
  adventure, served from its own folder (`/adventures/the-tinker-and-the-stolen-tick/`, through
  `aliasAdventureFolder` in `assetResolver.ts`). Its title, tagline and tags are read from its adventure.json; it
  shows **no numbers**: no subscribers, ratings or dates (a preview, not social proof). The browse panel's header says
  it is a preview and has no Open in Steam; a card's Open in Steam says the Steam pages come with the release.
  Subscribing is kept in localStorage (`ae.workshopPreview`) with a 2.5 s stand-in download; Unsubscribe forgets it.
- **The stranger's path, for real.** Every Workshop adventure.json the page reads goes through
  `fetchAdventureJson()` (`client/src/adventureJson.ts`): cleaned as desktop/workshop.cjs cleans a Workshop item
  (`cleanPackage`, metadata.id pinned to `ws-<item>`, `showcase`, `highlight`, `menu_audio` and `setting.dev_skip`
  dropped, an unsafe cover path dropped), so the preview's words take the same road a stranger's would, and are only
  ever shown as React text. Its preview picture is fetched by the page from the folder, kept only if its first bytes
  are a PNG, JPEG, GIF or WebP of at most 1 MB, and handed to the card as a `data:` URL (`safeCoverSrc`).
- **Where it shows**: the dev server, and the desktop app while no real Workshop answers (no Steam running; the app
  serves the Tinker's folder from beside the showcases, `PREVIEW_FOLDERS` in `desktop/main.cjs`, as untrusted as a
  local folder; a packaged build without the folder shows nothing). **On the public site too** (the GitHub Pages
  build) since Dec 28 2026, the owner's call: the Tinker on the website as fast as possible, shown as if it came from
  the Workshop; `tools/stage-pages.mjs` stages its folder (`PREVIEW_ADVENTURES`) without adding it to the menu's
  manifest. `WORKSHOP_PREVIEW_ON` is the one switch. A lobby in two tabs
  can choose it: each guest's tab gets it through the same preview (`activeWorkshopBridge()`), and Begin opens it on
  both.
- **It steps aside by itself.** `useWorkshop` asks the desktop app's bridge first on every poll; whenever it answers
  (Steam running), its list is used and the preview is not. Today that includes Steam on the test app 480, whose
  Workshop is empty for us.
- **Retiring it**, once our App ID is live: publish the Tinker for real (`node tools/publish-workshop.mjs
  adventures/the-tinker-and-the-stolen-tick --app-id <ours>`), then delete `workshopPreview.ts` and its test, the
  `previewBridge()` fallbacks in `workshop.ts`, `client/public/workshop-preview/`, the `preview` prop of `WorkshopBrowser.tsx` and the `preview` mode of
  `WorkshopCard.tsx`, and `PREVIEW_FOLDERS` in `desktop/main.cjs`.
- Tests: `client/src/workshopPreview.test.ts` (the catalog file: ten, the Tinker first, nine coming soon with a
  no picture yet; `parseCatalog` dropping bad ids, folders and thumbnail paths; one order on every tab and the tags
  across ten; a coming-soon item not subscribable, fetchable or playable; the ribbon and the disabled button in the
  panel; a thumbnail added later handed over sniffed; the tile's covers through the checked path (the Tinker's alone
  today, nine once all have pictures); the item from the adventure's own words, cleaned, with no numbers; the
  card state machine from Subscribe to ▶ Play; Unsubscribe; a lobby fetch; a missing folder; only a sniffed picture;
  hostile words as text in the panel; off when `MODE` is `pages`), `client/src/adventureJson.test.ts`,
  `tools/playthrough/workshop-browse.cjs` (a plain browser on the dev server: the tile's one thumbnail (the Tinker's) and Load an adventure file under it, ten in the panel with the nine marked Coming soon
  and unpressable, the Tinker's Subscribe →
  ▶ Play into its first room; `--built` for the public site, which shows the preview too), `tools/playthrough/lobby-workshop.cjs` (the
  preview pick in a two-tab lobby; `--no-preview` skips it) and `tools/playthrough/menu.cjs`.

### Versions and updates

- `metadata.version` is the builder's version; Steam adds its own update time. Steam updates subscribed items on its
  own; the app refreshes the grid.
- A save records the adventure's id, version and content hash. A save from an older version warns and offers a fresh
  start or a password (passwords are milestone states, so they survive most updates).
- The engine version a package needs is in its description and `proof.json`; the app refuses a package that needs a
  newer engine and says to update.

### Testing the Workshop (the owner's steps, Windows with Steam)

**Can app 480 (Spacewar) take Workshop uploads?** Probably yes, but it couldn't be verified from here. What is
certain: steamworks.js 0.4.0 puts no limit on it (`workshop.createItem(appId)` and `updateItem` pass the app id
straight to Steam's `ISteamUGC`), so it is Valve's settings for app 480 that decide. Valve's Steamworks docs say an
app needs two settings before items can be uploaded (Steam Cloud quotas and `ISteamUGC` enabled); developer
community pages report Spacewar has them and is used to test Workshop code, and the app has a public Workshop page
(`steamcommunity.com/app/480/workshop/`). Valve's partner site wasn't reachable from this session to quote it. The
first upload below settles it: if `createItem` fails with an access or "not allowed" error, Spacewar doesn't allow
it, and the Workshop needs our own App ID (milestone 5: the Steam Direct fee, then in Steamworks enable the Workshop
(`ISteamUGC`) and set a Steam Cloud quota for user-generated files; pass `--app-id <ours>` to the tool and put the
id in `desktop/steam.cjs` `APP_ID`). Spacewar's Workshop is shared by every developer who tests with it, so upload
**private** (the default) or **unlisted**, never public.

1. **Set up** (once): pull the branch, then `cd client && npm install && npm run build`, and `cd desktop && npm
   install`. Steam running and signed in; Spacewar in the library (free: open `steam://install/480` in a browser).
   Python with Pillow on the PATH makes the preview picture (the cover is WebP); without it the item has no preview.
2. **The app before anything is subscribed**: `cd desktop && npm start`. Steam shows you as playing Spacewar. Play an
   adventure → the row ends with the **Steam Workshop** tile reading "Subscribe, then play here". Its **Browse the
   Workshop** opens our browse panel: on Spacewar it lists Spacewar's own items only if they were made for app 480
   (others' test uploads; many have no adventure in them and are refused when subscribed). **Open in Steam** in its
   header opens Spacewar's Workshop in the overlay (Shift+Tab); if no overlay shows over the game, the tile's **In
   Steam** opens it in Steam. Quit the app.
3. **Publish Tilly** from the repository root (the app closed, Steam running):
   `node tools/publish-workshop.mjs adventures/tilly-and-the-attic-door --dry-run` → four gates "ok" and what would
   go up (title, the seven tags, private, about 237 files). Then the same without `--dry-run`: it creates the item,
   uploads (progress lines), prints `Published: https://steamcommunity.com/sharedfiles/filedetails/?id=<id>` and
   writes `adventures/tilly-and-the-attic-door/workshop.json` (the item id; commit it or not, it only decides which item
   later runs update). If it says to accept the Workshop legal agreement, open the printed link signed in as the same
   account and accept, or the item stays hidden.
4. **Subscribe** with the same account: in the app, Browse the Workshop → **Subscribed**/**Newest** (a private item is
   listed only to its uploader) → **Subscribe** on its card; or open the printed item link (in Steam, or a browser
   signed in) and press **Subscribe** there. A private item is visible only to its uploader; to try a second account, publish again with
   `--visibility unlisted` (anyone with the link) and subscribe from that account on the other PC.
5. **Play it**: `cd desktop && npm start` → Play an adventure. The Tilly item shows a card with a progress bar while
   Steam downloads it (often too quick to see), then the normal Tilly card with a small blue **Workshop** badge (the
   shipped Tilly is beside it: the item is its own adventure, `ws-<id>`, with its own saves). Play it: it should play
   exactly as the shipped one. In its "i" (About): **Open in Steam** opens the item's page; **Unsubscribe** (press it
   twice) takes the card away at once, and Steam deletes the files when the app quits.
6. **Update it**: change something small (e.g. `--change-note "test update"`) and run step 3 again without
   `--dry-run`: the same item is updated (no new item), and the app picks up the new version after Steam downloads it.

What the agent tested without Steam: every gate and the upload's arguments (fake steamworks.js), the app's check
against links, scripts, pages, programs, huge or too many files, deep folders, bad JSON and climbing paths, the
download states, unsubscribe and the IPC (fakes, `desktop/test/workshop-unit.cjs`), and in the real Electron app a
stand-in Workshop folder (`ADVENTURE_WORKSHOP_FAKE`): an item listed, served, carded and played, one with a script
refused; and Tilly as staged by the publish tool, played from it as `ws-<id>` with no failed request. Not tested:
anything that needs Valve's servers (createItem, the upload, a real subscription and download, the overlay page).

### Idea for later: play analytics for builders (owner, Dec 13 2026; not planned yet)

Workshop builders need to see how players move through their adventure so they can improve it: where people get
stuck, which puzzle they give up on, where they quit, which hints they open, how long each room takes, which deaths
come up most. The engine already records most of this as it plays (the journal, milestones and passwords reached,
hints shown, deaths, score), so a later version could:

- send an anonymous, opt-in summary of each play (milestones reached, time between them, hints opened, deaths, where
  the player stopped), tied to the adventure's id and version and never to the player;
- show the builder a funnel per milestone and a "stuck here" list per room on the Build page or a Workshop panel;
- compare it with the route the soft-lock search proves (`--hint-trail`), so a builder sees where real players leave it.

Open: where the numbers live (Steam gives Workshop authors no per-item play data; this needs a small service of our
own, against "no server of ours"), consent and privacy (opt-in, aggregate only, nothing personal), and whether it's
worth it before the Workshop has many items. It only reads what the engine already does; the play loop stays as is.

## Part 3: Co-op, up to four cursors

### What it feels like

Sam opens the app and goes to **Play an adventure**: that page is a lobby, with Sam in the first seat. Sam clicks
**Invite** and the Steam overlay's invite dialog opens; Sam invites Jo and Alex. They click **Join game** in their friends lists (the app starts if it isn't running) and take the next seats; Jo
suggests Tilly, Sam chooses it and clicks **Begin**. Each sees the attic, three
cursors in three colours with a name under each, and the hero standing in the middle. Jo right-clicks to Hand and
clicks the toy chest; the hero walks there and the line plays on all three screens, with Jo's colour on a small tag
beside it. Alex picks up the magnet from the shared item strip; it rides Alex's cursor only. Sam middle-clicks the
floor crack, and a ring pulses there on everyone's screen: "look here". They talk on Discord. Sam saves; Jo and Alex
keep a copy too, so either can carry on alone later.

### What's built, for players

Every adventure plays this way, Workshop ones included, and a builder writes nothing extra for it.

- **Two ways to play.** *One driver*: one player clicks and the others point and suggest; the wheel can be passed, or asked for. *Everyone drives*: anyone can click. The host chooses in the lobby and can switch during the game.
- **A lobby on the Play page.** Invite Steam friends to the seats, suggest an adventure (the host sees "Sam likes this"), chat, and press **Begin for everyone**. A friend who joins late is taken straight into the game, and when the host leaves the game, everyone is back in the lobby together. Playing alone, **Play together** in the game's ☰ menu opens your game to friends as it stands: Steam's invite window opens, and a friend who accepts joins you where you are, with nothing restarted.
- **Chat in the game.** Press **T**, type, and press Enter. While you type, no key reaches the game.
- **Everyone sees the same game.** The host's game makes every decision: each move and each timed event. The other games replay it in the same order and check a fingerprint of the game state after each step. Puzzles, keypads, deaths and endings all happen for everyone at the same moment.
- **Over Steam, with no server of ours.** Messages go peer to peer through Steam lobbies. It runs today in the desktop app on Valve's test app, until the game has its own Steam ID. On one machine, `?lobby=host` and `?lobby=join&room=<name>` play it across browser tabs, for testing.

<p align="center">
  <img src="images/readme-coop-four.webp" width="860" alt="The same moment on all four players' screens, side by side: the same room, the same line of dialogue and the same hero, each screen showing the other three players' cursors" />
  <br><sub>From a four-player test: the same moment on all four screens. Each player sees the other three cursors, each at half strength so their own stands out.</sub>
</p>

<p align="center">
  <img src="images/readme-coop-lobby.webp" width="860" alt="The Play page as a lobby: Charlie hosting, Sam joined and a third seat being invited from Steam, Tilly and the Attic Door chosen with Sam's suggestion tag, the One driver / Everyone drives switch, Begin for everyone, and the lobby chat" />
</p>

### Who decides: the host

The lobby's owner (the **host**) runs the real game. Every other player (a **guest**) runs a **follower** copy of the
engine that changes only when the host says so. The guests' clicks go to the host as requests; the host applies them
in the order they arrive and sends every change to everyone as a numbered command.

Why not let four engines run side by side from the same clicks (lockstep)? The engine isn't deterministic across
machines today, and shouldn't need to be for single play:

- timed lines wait on wall-clock time (`Date.now()` in the talk timing, 10 `setTimeout`s in `AdventureEngine.ts`), so
  when a delayed effect fires depends on how long a voice clip took to start on that machine;
- `random_message` and fallback pools use `Math.random()`;
- the hero arrives and acts when his walk ends, which depends on frame timing.

So one machine's clock and dice decide, and the others replay its decisions. Bandwidth stays tiny (clicks and short
commands), and every screen runs the same presentation code it runs today.

### The engine changes

1. **One gate for every change.** Every way the player changes the engine (`interact`, `combineItems`,
   `examineItem`, `runAction`, `selectDialogueChoice`, `dismissDialogue`, `pressWidgetKey`, `submitWidget`,
   `closeWidget`, `restoreCheckpoint`, undo, `advanceClock`) goes through one `Commands` object that can record it.
   Single play is unchanged: the host records, nobody listens.
2. **A follower mode.** `engine.setRole('host' | 'follower')`. A follower's own timers never change state: every
   engine timer that changes state is scheduled through one scheduler with a deterministic key; on the host, its firing
   is also a command (`timer <key>`); on a follower, it fires only when that command arrives. Timers that only pace
   presentation (when a subtitle clears) stay local.
3. **Seeded dice.** `random_message` and fallback pools draw from a seeded generator whose state is in the snapshot
   (also gives the soft-lock search and route checks repeatable runs).
4. **A state hash.** A stable hash of `snapshot()`. The host sends it every few commands; a follower whose hash
   differs asks for a resync (`restore()` from the host's snapshot) and logs the command it diverged on, so a desync
   is a bug report, not a broken session.
5. **The clock.** Only the host advances it, sending `clock <seconds>` in small batches (about four a second);
   patrols, cycles, clock events and meters follow on every screen a few tens of milliseconds late.

### The player changes

- **The hero's walk** is decided on the host: a walk sends `walk <path>` so every screen animates the same route.
  When the host's action fires at the end of the walk, a guest still finishing the walk snaps to the end, as a
  single-player state jump already does.
- **Cursors.** Each machine sends its cursor in game coordinates (960x720, so screen sizes don't matter), its verb and
  its held item, about 15 times a second as `Unreliable` packets directly to every other player; others draw it
  smoothed, in the player's colour, with their name, their verb's cursor (`cursors.ts`) and their item.
- **Each player owns their verb and held item.** Right-click cycles your own verb. The item strip is shared; picking
  an item puts it on your cursor only. If someone else uses up that item, it drops from your cursor.
- **Credit.** A small tag in the acting player's colour beside the line it caused.
- **Pings.** Middle-click (long-press on the Deck) puts a pulsing ring at that spot on every screen.
- **The ☰ menu.** Save, Restore and restart-from-checkpoint are the host's; everyone has Leave, Sound and Full screen.

### The rules of shared play

| Situation | Rule |
|---|---|
| Two players act at once | The host takes them in arrival order. A new action drops the rest of the previous action's words but never its effects, the same rule as single play (ADVENTURE_SCHEMA → Skipping talk). |
| A pose, traverse or `lock_input` moment | Everyone waits, as in single play; every cursor shows the busy cursor. |
| Skipping a line | Anyone can skip. (Later, an option: a line skips when everyone has clicked.) |
| A conversation | Anyone picks a choice; everyone's cursors show where they are pointing. |
| A keypad | One shared overlay; anyone presses keys; every press shows on every screen. |
| A rhythm puzzle | The player who opened it plays it; the others watch (timing under network delay isn't fair). |
| Hints | Shared; whoever asks, everyone sees. |
| Score, journal, passwords | Shared; a reached password is revealed to everyone. |
| A death | One death screen for all; the host chooses Undo or Restart from checkpoint. |
| Saves | The host's save slots. Each guest also keeps an autosave of the shared game (the latest snapshot), so they can carry on alone. |

### The lobby (built, Dec 13 2026)

Every player goes through one lobby: the Play an adventure page. Alone, a card's Play starts the game as it always
did. Once friends are in the seats, the host chooses the adventure (guests suggest one), and **Begin** starts it for
everyone. When the host leaves the game, everyone is back in the lobby; a guest who leaves the game can **Rejoin**
while it is on, and a friend who joins during a game is taken straight into it.

- `client/src/coop/lobby.ts` (`LobbySession`): seats, the host's pick, the guests' suggestions and the game on, over
  the same transport as the game's session (messages `lhello`, `lstate`, `lrefuse`, `lping`, `lbye`, `lsuggest`; each
  session ignores the other's). The host decides; a guest hears only its host. Four seats, 10 messages a second at
  most, 15 s of silence drops a player, 20 s to join.
- `client/src/coop/useLobby.ts`: the lobby behind the page. Invite makes a friends-only Steam lobby with no adventure
  yet and opens Steam's invite window; an accepted invite joins the friend's lobby. Before a game loads, the adventure
  id is checked and its content hash must match the host's, or the guest is told and nothing loads.
- **An invite reaches a player wherever they are.** Alone on the Play page, they take the seat at once. Anything
  else they would leave behind (a game, solo or co-op; their own lobby with friends in it; a seat in someone else's
  lobby) brings up one card first (`coop/InviteCard.tsx`: "Join their lobby" or "Stay here", Esc stays). Join leaves
  cleanly in order: the game ends (its co-op session says goodbye as it unmounts), the lobby session says goodbye
  while still a member of the old Steam lobby (its guests hear "The host closed the lobby" at once, not after 15 s),
  then the friend's lobby is joined, and the bridge leaves the old Steam lobby only after the new one is joined and
  checked. A failed join leaves the player alone on the Play page with the reason.
- **Puzzles together.** A keypad is shared: every key press is a host-ordered command, so friends talking on voice
  chat can punch a code in together, one entry on every screen, each glyph ringed in its presser's colour; a friend's
  pointer resting on a key rings that key in their colour with their name. Each player's cursor shows the others what
  they are about to do: the verb's icon or the held item, and a tag ("Sam · Use magnet on floor crack").
- **Nothing starts until everyone is here** (the owner's rule: the openings are the showcase). On Begin, each
  player's game loads and waits on a "Waiting for everyone" screen; the host's session starts the game only when
  every player from the lobby has joined it (`CoopSession` `expect`, the `start` message). Then the whole opening
  plays on every screen at once: the wake-up, a playable prologue, every cutscene, a paged intro. There is no skip in
  co-op; the host's game says when a cinematic has ended (`introdone`, `cutend`, which only the host may send) and a
  paged intro turns for everyone (`intronext`). After 20 s the host may **Start without them**. A player who joins
  once the game has started skips the opening and lands where the host is.
- **One driver, or everyone drives** (owner, Dec 13 2026). The host picks before Begin, and can switch during the
  game from the players chip. **One driver** is the default: one player's clicks play; anyone else's click becomes a
  suggestion, a pulsing ring in their colour at that spot with "Sam suggests: Look at toy chest", which the driver
  plays with **Do it** (one suggestion per player every 2 s; it fades after 8 s). The driver passes the wheel from the
  chip, a player asks for it (**Ask to drive** → **Give** on the driver's chip), the host can always take it back, and
  a driver who leaves gives it back to the host. **Everyone drives** lets every click play, and drops the same click
  from two players at once (two players grabbing the yo-yo take it once). TECHNICAL_DEEP_DIVE → Driver mode.
- **Play together mid-game** (owner, Dec 20 2026: "pull someone in the middle of your game"). A game played alone
  shows **Play together** in ☰ wherever co-op can run (the desktop app with Steam; a tabs lobby,
  `?lobby=host&room=…`): pressed, the game becomes this player's lobby game, already on. `useLobby.hostGame` opens a
  Steam lobby if there is none (as Invite does), chooses and starts the adventure in it without loading anything (the
  game on screen is it: no restart, no opening), and opens Steam's invite window; the game's co-op session starts as
  host with no one to wait for. A friend who joins is a late joiner like any other: their app loads its own copy (the
  hash checked), and the host's session welcomes them with its state (room, items, flags, clock, score, a dialogue,
  lock or close-up open) and the command number. It is offered only past the opening and any prologue, never at a
  game-over, as a guest in someone else's lobby, or for a game a friend couldn't load: the adventure must be served
  at `/adventures/<id>/` at the same version (`coop/hostMidGame.ts` `servedCopyMatches`), so a dropped .zip package
  never offers it, and a Workshop item does (the lobby names it, and each guest's app fetches it as milestone 8 does).
  The switch waits until the game is at rest, best with no timed work left (2 s); a plain timer started alone and
  still due (Tilly's kettle, a minute in) is announced by the engine when it runs under an id no guest holds, so a
  friend who joined before then takes the host's state once. **End co-op** on the chip ends the friends' game (back to
  their lobby) and the host plays on alone; **Back to the lobby** ends it for everyone, as a lobby game does. Saves
  are the host's; the Test go-to-room list and codes are off while it is co-op. Tested in two tabs by
  `node tools/playthrough/midgame-join.cjs tilly-and-the-attic-door`; untested against Steam's servers, as all co-op.
- **Text chat.** The lobby has a chat panel once a friend is in; over a lobby game, **T** opens it, Enter sends, and a
  new line shows bottom left for a few seconds and fades. Plain text only, 200 characters, 5 lines per 10 s per player,
  kept in memory only. Voice is Steam's own (the Steam overlay's Friends chat or a group call) or Discord: see below.
- Browser tabs, for building and testing: `?lobby=host|join&room=<name>[&name=…][&lag=ms]`;
  `node tools/playthrough/lobby.cjs <id>` plays the whole flow in two (then three) tabs.

### Lobbies and joining

- **Create.** `matchmaking.createLobby(FriendsOnly, players)`. No public lobbies (strangers) until there is a reason
  and a way to moderate them.
- **Lobby data**: `protocol` (co-op message version), `engine` (app version), `adventure` (id), `source`
  (`showcase`, `workshop:<item id>` or `local`), `version`, `hash` (content hash), `title`, `state` (`lobby` or
  `playing`).
- **Invite**: `lobby.openInviteDialog()`. **Join**: `GameLobbyJoinRequested`, or `+connect_lobby <id>` in the app's
  command line when Steam started it to join.
- **Joining mid-game** is allowed: the host sends the newcomer a snapshot and the current command number. A game
  begun alone can be opened to friends the same way (☰ Play together, above).
- **Rich presence**: "Playing Tilly and the Attic Door, 3 players", and joinable from the friends list while the lobby
  is joinable. (The display strings are a localisation file uploaded in Steamworks.)

### The same adventure on every machine

Before the game starts, every player must have the adventure at the same content hash (a SHA-256 over its files'
sorted paths and bytes, computed by the app when it lists a folder):

- **Showcases** ship in the app; the app version is enough.
- **Workshop adventures** (built Dec 17 2026, milestone 8): the host's Workshop adventures are on the lobby's grid
  like any other. When the host chooses one, its page writes the pick into the Steam lobby's data (`setLobbyPick`)
  and sends it to the guests with its version (`pickInfo`: the adventure hash, Steam's update time for that copy and
  its title). Each guest's app asks for that item (`workshopFetch`): main subscribes and downloads it at high
  priority **only if the lobby this player joined names it** in data its host wrote (`steam.cjs` `lobbyNames`: the
  lobby's owner and its `host` key are still the host it joined, and its `pick` or `adventure` is `ws-<item>`), at most
  20 new subscriptions a run; then the folder is checked like every Workshop item (`checkFolder`) before anything
  loads. The guest tells the host where it is (`lhave`: getting with a progress, ready, or failed with a reason code;
  the host stamps the seat from the transport id and keeps only reports about its current pick). The seat bar shows
  each guest (Getting 42%, Ready, Can't play it), the dock says who is being waited for, and **Begin waits until
  every guest has it at the host's version**. A guest that can't get it says why on its own dock (Steam isn't
  running, its copy is refused and the check's reason, a newer or different version, Steam couldn't get it), never a
  spinner forever; a copy older than the host's waits up to 90 s for Steam's update first. A friend who joins during a
  Workshop game is taken in once their copy is ready. An item fetched for a lobby stays subscribed (Unsubscribe in
  About). Tests: `desktop/test/workshop-unit.cjs` and `steam-lobby.cjs` (the gate), `preload-unit.cjs`, the smoke run
  (no lobby: refused), `client/src/coop/lobbyHave.test.ts`, and `tools/playthrough/lobby-workshop.cjs` (two tabs with
  a stand-in Workshop bridge: a guest gets the host's pick, Begin waits, a refused copy says why).
- **Local adventures** (a builder's work in progress): later, the host can send the package to the lobby in 1 MB
  chunks over the reliable channel, so builders can playtest together before publishing. Not in the first version.

### Leaving

- A guest leaving: their cursor fades and the game goes on.
- **The host leaving ends the session.** Every guest gets "Sam left; the game is saved" and keeps the autosave of the
  shared game. No host migration in the first version: a follower has every state needed to become the host, so it can
  come later.
- A dropped connection: Steam's session fail callback; a guest rejoins with a fresh snapshot.

### Untrusted peers

Messages from other players are input, never instructions:

- The host checks every request: a known kind, ids that exist in the adventure, a sender who is a lobby member with a
  seat; anything else is dropped and counted.
- Guests accept commands only from the host they joined, in sequence (the bridge itself talks only to that host: if
  Steam hands the lobby's ownership to someone else when the host leaves, the guest trusts nobody, not the new owner).
- Every message has a size limit and a protocol version; a different `protocol` or `engine` refuses to join with a
  clear message.
- Nothing received is ever run as code or used as a file path.
- **A cursor set is cosmetic, and that is an accepted risk.** A cursor message may name the sender's cursor set
  (`cs`); the receiver keeps it only if it is an id in its own catalog (`client/src/cursorSets.ts`), else draws the
  default, and draws it from its own art at half strength. Nobody checks that the sender owns the set: a modified
  client could show the Supporter Pack's cursors on other screens without buying it. That is accepted on purpose:
  ownership is never proven peer to peer (Steam gives no ticket for it that a guest could check without a server),
  the set changes nothing a player can do, and the worst case is a free look at a pointer. What a player wears on
  their **own** screen is decided only by their own app asking Steam.

### Untrusted builders

The owner's rule (Dec 27 2026): "never trust text from developers. assume its malicious even in titles". Everything a
Workshop builder controls is hostile: every field Steam gives (title, description, tags, owner name, preview URL,
metadata) and every string inside a package (adventure.json's metadata, titles, taglines, credits, object and item
names, lines, dialogue choices, journal text, speaker names, password titles, secrets), and every file name and path.

- **Shown only as text**: React text nodes or `textContent`. Never `innerHTML`, `dangerouslySetInnerHTML`, markdown
  (`marked`), an HTML or SVG string, or an `href`, `src`, `style` or `url()` built from it. The one place the client
  renders HTML is the guide reader (`DocsViewer.tsx`), and it only fetches our own shipped guides by a fixed list
  (`GUIDES`); no package or Steam text can reach it.
- **No link or address from item text**: nothing a builder wrote is ever followed (no `javascript:`, `data:`, `file:` or
  `steam://` with arguments). **Open in Steam** builds its URL from a numeric item id and our App ID only.
- **Cleaned first**: before the page sees a package (`desktop/workshop.cjs` `cleanPackage`, for a Workshop item or a
  local folder; `client/src/untrustedText.ts` for a dropped .zip), every string, keys too, loses control characters
  but newline and tab, bidi overrides and isolates, zero-width and other format characters (the zero-width joiner
  stays, for emoji), lone surrogates, line and paragraph separators and combining marks past three, and is cut to
  4,000 characters (a title to 128, a tagline to 300); a `__proto__` key is dropped. Steam's fields get the same plus
  BBCode and links removed (`desktop/workshop-browse.cjs` `cleanText`). A lobby host's title for a pick is cleaned
  too (`coop/lobby.ts` `cleanTitle`).
- **Paths stay inside**: a package's asset paths only ever become URLs under `/adventures/<id>/` (the app serves them
  from inside the item's real folder, media types only, under a sandboxing CSP), and `resolveAsset()` percent-encodes
  quotes, parentheses, backslashes and whitespace, so a path can't close a CSS `url(…)` and load something else.
- **Tests with hostile fixtures** (`<img src=x onerror=…>`, `<script>`, `javascript:alert(1)`, `"><svg onload=…>`,
  `{{constructor.constructor('…')()}}`, an RTL override and zero-width text, a 1 MB title): `desktop/test/workshop-unit.cjs`
  and `test/smoke.cjs` (cleaned as served), `client/src/untrustedText.test.ts`, `engine/assetResolver.test.ts`,
  `components/WorkshopBrowser.test.ts`, and in the browser `tools/playthrough/workshop-browse.cjs` (a Workshop item and a
  package's adventure.json through the browse panel, the card, About, the hover name, a subtitle, a dialogue and the
  end card) and `lobby-workshop.cjs` (a hostile pick title in both tabs): any dialog, page error, `window.__pwned` or an
  element the markup would make fails them.

### The adventure's say

`setting.coop`: absent means co-op is on for up to four players. `false` turns it off (the card says single player).
`{ "max_players": 2 }` caps it. Nothing else: an adventure never has to add anything to be played together. The
validator warns on things that play poorly together (a rhythm puzzle on the main path: one player plays it).

### The messages

JSON in a `Buffer`; reliable unless marked.

| Message | From → to | Carries |
|---|---|---|
| `hello` | guest → host | protocol, engine version, adventure id, version, hash, name |
| `welcome` | host → guest | seat (1-4), colour, snapshot, command number |
| `request` | guest → host | kind (interact, combine, examine, choose, dismiss, key, submit, close, skip, walk), its ids, a request number |
| `cmd` | host → all | command number, the change (the same kinds, plus `timer`, `clock`, `walk`, `undo`, `restore`), who caused it |
| `hash` | host → all | command number, state hash |
| `resync` | host → guest | snapshot, command number |
| `cursor` | all → all, unreliable | x, y, verb, item |
| `ping` | all → all | x, y |
| `bye` | any | |

### Testing it

1. **In Node, no browser** (CI): `tools/playthrough/coop-check.mjs <id>` runs one host engine and three followers,
   plays the adventure's `route.json` through the host with requests taken in turn from seats 1-4, and checks every
   follower's state hash after every command. Every shipped adventure.
2. **Same machine** (CI): a loopback transport (`BroadcastChannel`) under `?coop=loopback&seat=N`, with adjustable
   delay, jitter and dropped cursor packets; a Playwright suite opens four pages, plays through clicking from all
   four, and screenshots four cursors, credits and pings.
3. **Over Steam**: Spacewar (app 480, Valve's public test app) for lobbies and peer-to-peer before we have our own app
   id; then our app. Two machines, two Steam accounts: the owner and a friend.

### Steam reliability checklist

**Covered by tests** (`cd desktop && npm test`: plain Node, a fake steamworks.js and a fake Electron, nothing native;
CI runs it on every push; `xvfb-run -a npm run smoke` adds the real Electron app with Steam off):

| Area | What is proved | Where |
|---|---|---|
| Start-up | Steam off (`ADVENTURE_STEAM=0`), not running, the overlay hook or the player's name failing: `available()` is `{ ok: false, reason }`, no pump left running, every IPC call answers softly; shutdown clears the pump and leaves the lobby, twice is harmless | `test/steam-lifecycle.cjs` |
| Who may call | Every channel (and `steam:send`) refuses another web contents, a subframe, a frame on any URL but `app://game/`, no frame, a destroyed window or web contents; a refused call never reaches Steam | `test/steam-lifecycle.cjs` |
| Hosting | createLobby rejecting, throwing, hanging (times out; a lobby that arrives late is left at once), lobby data or joinable refused (the half-made lobby is left), hosting again keeps one lobby, a guest who hosts leaves the old lobby only after the new one stands | `test/steam-lobby.cjs` |
| Joining | Only lobbies Steam offered; refused for protocol, host data, owner = self, five members, bad adventure id or hash, Steam throwing or hanging; the old lobby kept on every failure and left only after a success | `test/steam-lobby.cjs` |
| Order | Host, join and leave sent together run in order; a leave during a pending join wins; a failed or hung call doesn't block the queue | `test/steam-lobby.cjs` |
| Invites | `invite()` is false with no lobby, as a guest, when the overlay throws, and when main refuses (through the preload too: it never rejects) | `test/steam-lifecycle.cjs`, `test/preload-unit.cjs` |
| Hand-over | An invitation before the page listens is held and handed over once; after a reload held again; duplicates passed on; junk ids ignored; `+connect_lobby` parsing (20+ cases) | `test/steam-lobby.cjs` |
| Peers | Sessions and packets only from members (a guest: only the host it joined, also after Steam hands ownership to someone else); not from self or strangers; magic, UTF-8 (overlong, surrogates, cut off), empty, at and over the size limit; at most 256 packets and 8 MB a tick; members re-read at most every 250 ms; nothing after leave | `test/steam-p2p.cjs` |
| Sends | Bad ids, non-text, non-boolean `reliable`, over 900,000 bytes counted in UTF-8; unreliable up to 1200 bytes with the prefix, reliable above or when asked; never to a non-member; Steam throwing is caught | `test/steam-p2p.cjs` |
| The preload | Exactly the SteamBridge functions; arguments checked before IPC; answers reshaped to the interface; events with bad shapes dropped; a throwing listener doesn't stop the others; the pending invitation asked for once; the whole path preload ↔ steam.cjs | `test/preload-unit.cjs` |
| The game's side | `SteamTransport` sends and listens through the bridge; `close()` removes its listeners, leaves once, goes quiet, never rejects; a lobby meets over it | `client/src/coop/transport.test.ts` |

**Only two real Steam accounts can prove** (the owner's test, before each release that touches co-op). Two
machines, each signed in to its own Steam account, the two accounts friends, the Steam overlay on (Steam → Settings
→ In Game), the desktop app built from the same commit on both (`desktop/scripts/package-win.cjs`, or
`cd desktop && npm start`):

1. **Start**: open the app on both. Expect the Play page to offer Invite (the console prints "Steam: signed in as
   …"). With Steam quit, the app still starts and Invite says Steam isn't available.
2. **Invite**: on A, Play an adventure → Invite. Expect Steam's invite window over the game; pick B. On B, expect a
   Steam invitation; accept it. Expect B in A's seats within a few seconds, and A's seat for B to stop spinning.
3. **Invite with the app closed**: quit the app on B, invite again from A, accept on B. Expect Steam to start the
   app and B to land in A's lobby (the `+connect_lobby` launch).
4. **Invite while running elsewhere**: B alone in a game (solo). Accept a new invite from A. Expect the "Join their
   lobby / Stay here" card; Join ends B's game and seats B in A's lobby.
5. **Play**: A picks Tilly, Begin. Expect both to wait on "Waiting for everyone", then the opening on both at once;
   B's cursor visible on A's screen and the other way round; B's clicks act in A's game.
6. **Leave and rejoin**: B leaves the game (☰). Expect B on the lobby page with Rejoin; Rejoin lands B where A is.
7. **The host leaves**: A leaves the lobby. Expect B told the host closed the lobby within a few seconds, alone on
   the Play page; nothing from A reaches B afterwards.
8. **A dropped connection**: during a game pull B's network cable (or turn Wi-Fi off) for 30 s. Expect A to see B
   dropped after about 15 s and the game to go on; B, once back, to be able to accept a new invite.
9. **Overlay off**: turn the Steam overlay off on A, press Invite. Expect "Steam's invite window didn't open" and
   the seat to clear (no spinner left behind).
10. **Different versions**: run an older build on B (protocol `1`). Expect B to be refused with "your friend has a
    different version of the game", and A's lobby unaffected.

Report anything that differs with the step number and both machines' console output (`npm start` prints the
`Steam:` lines).

## Part 4: Saves, presence and achievements

- **Saves.** `saves.ts` gets a storage interface: `localStorage` in the browser, Steam Cloud files in the desktop app
  (one file per adventure, five slots and the autosave, as today), with a quota set in Steamworks. Saves record id,
  version and content hash.
- **Rich presence.** "Playing <title>", "Building an adventure", with player counts in co-op.
- **Achievements**, app-wide (Steam can't take an adventure's own): finish each showcase; finish a Workshop adventure;
  finish five; finish an adventure in co-op; finish one with four players; publish your first adventure; an adventure
  of yours reaches 10 subscribers. An adventure's own goals (score, secret giggles) stay on its card and end screen.

## Part 5: The store and the rules

- **Fee and price.** Steam Direct is $100 per app. Free to play; free forever (CLAUDE.md, owner's rule).
- **What is sold: cosmetics only, never play.** The one thing for sale on day one is the **Supporter Pack**, a DLC
  that unlocks the **Moonsilver** cursor set (built Dec 17 2026; below). Later cursor sets can be sold the same way,
  one DLC each. A purchase never changes what a player can do, see or reach in any adventure, alone or in co-op.

- **Anonymous play telemetry, disclosed (Jan 2027).** The desktop app sends the same anonymous play events as the web
  site (`client/src/telemetry.ts`; TECHNICAL_DEEP_DIVE → Telemetry) to PostHog (US), tagged `app: "desktop"`: no
  accounts, no cookies, no Steam id or name, no stored identifier, nothing a builder or player typed except the end
  card's optional feedback on its Send button, and a Workshop adventure is only ever `workshop` (no rooms, titles or
  secrets). The CSP's `connect-src` allows `https://us.i.posthog.com` and nothing else. Players turn it off from the
  menu's **Privacy** pill (the switch is kept in the app's own storage, `ae.telemetry`). **The store page must say so**:
  a line in the description and Steamworks' data-collection disclosure, e.g. "Sends anonymous gameplay statistics (no
  accounts or personal data); you can turn it off under Privacy in the menu."

### The Supporter Pack and cursor sets (built, Dec 17 2026)

- **The catalog** is data: `client/src/cursorSets.ts` lists each set (id, name, the product that unlocks it, `null`
  for free, and its art as pixel grids with a palette). `classic` is today's gold cursors; `moonsilver` (silver with a
  jewel per verb and a gold twinkle away from the hotspot) belongs to the `supporter-pack` product. Every set draws
  every verb (look, move, hand, talk, the item cursor) with the same hotspot and nearly the same silhouette, so a
  cursor is always plainly its verb. A second set is one more entry and, if sold, one more product.
- **Which product is which DLC** lives only in the desktop app's main process: `desktop/store.cjs` `PRODUCTS`
  (`{ 'supporter-pack': { appId: null } }`, a placeholder until the owner creates the DLC). The page asks by product
  name and never sees or names an App ID, so it can't probe other apps.
- **Ownership** is asked fresh at every launch (and when the window regains focus, and every 3 s for 3 minutes after
  Buy): `storeOwned()` over the preload bridge → `apps.isDlcInstalled(appId)` or `apps.isSubscribedApp(appId)` in
  main, each call bounded (5 s), a throw or a hang counting as not owned, and the answer never rejecting. Ownership is
  never stored; only the *choice* is (`localStorage` `ae.cursorSet`), and a choice the player doesn't own (a refund,
  a browser) is worn as the default. In a plain browser nothing is ever unlockable: the banner says the pack is in
  the desktop app.
- **Buy** (`storeBuy(product, 'overlay')`) opens the DLC's store page in the Steam overlay
  (`overlay.activateToStore(appId, 0)`); `'steam'` opens it in Steam's own window (`steam://store/<id>`, checked
  against that exact shape before `shell.openExternal`). Both IPC calls check the sender is the app's own page.
- **Where the player sees it**: a **Cursors** pill on the main menu and **Cursors** in the game's ☰ menu; both open
  the same panel, which lists the Supporter Pack's set, locked, with the way to get it. The banner at the top of the
  Play page (Get the Supporter Pack, a preview of the five cursors, hide for the session; a thank-you once owned) is
  built but hidden for early demos and first impressions (owner, Dec 29 2026: "its cluttering the menu too much ...
  we'll add it back eventually"; "you can keep cursors and keep the discovery of that within there"):
  `SUPPORTER_BANNER_ON` in `client/src/components/CursorPanel.tsx` is the one switch. In co-op each player's set travels with their cursor (Untrusted peers).
- **Testing without Steam**: `ADVENTURE_STEAM_FAKE_DLC=supporter-pack` (or `all`, or `none`) stands in for Steam's
  answer in the desktop app; `?cursorDemo=owned|locked` does the same on the dev server only. Tests:
  `client/src/cursorSets.test.ts`, `desktop/test/store-unit.cjs`, the smoke run (`npm run smoke`), `menu.cjs`
  (no banner on the Play page at four sizes, the panel from the menu's pill, the in-game cursor) and `lobby.cjs` (a guest's Moonsilver cursor on the host's
  screen).
- **AI-generated content.** Steam's content survey asks about AI-generated content and shows the disclosure on the
  store page. The showcases' pictures and voices are made with AI tools, so we disclose it plainly. Re-read Valve's
  rules when submitting; they have changed before. Say it the honest way round (owner, Dec 19 2026): AI agents got
  each game most of the way there, and then people spent many rounds playing it and making it human, readable,
  playable and lovable. Never "made from one prompt" or "one-shot": players won't believe it until they play, and
  many won't try.
- **Workshop content.** Players report items in Steam. Our own Workshop rules page (no real people impersonated, no
  others' characters or art, what the publish gate checks) goes on the store page and in the publish tool.
- **Store page.** Capsule art in Steam's sizes from the menu painting and the showcases' covers, the hover loops as
  the trailer's raw footage, the tagline in the house voice (no other studios' or games' names in any public copy). The builder pitch, the same
  way: an agent and a one-line theme get an adventure's foundation working fast; the people who play and polish it
  make it a game.

## Milestones

Each ends with something proven. **Agent** work is done and checked here; **owner** work needs a Steam account or a
choice.

| # | Milestone | Proven by | Who |
|---|---|---|---|
| 1 | **Desktop shell.** Electron wraps the Vite build; `app://game` serves it, the showcases and a local `adventures/` folder (built Dec 13 2026: `desktop/`, `npm run smoke`). Saves stay in localStorage until Steam Cloud (milestone 9). | The browser suites pass against the app; a package folder dropped in `adventures/` plays. | Agent |
| 2 | **Engine for co-op.** The `Commands` gate, follower mode, scheduler keys, seeded dice, state hash. | `coop-check.mjs` on every shipped adventure, in CI: every follower's hash matches after every command. Single play unchanged (all existing suites green). | Agent |
| 3 | **Co-op on one machine.** Loopback transport, four cursors, own verb and item, credit, pings, the shared-play rules, joining mid-game, leaving. | The four-page Playwright suite, with delay and jitter. | Agent |
| 4 | **Steamworks in the shell.** Init, overlay, presence; the Steam transport behind the same interface; lobby create, invite, join (both ways in). | On Spacewar: two accounts on two machines play Tilly together. | Agent builds; owner plays the test |
| 5 | **Our app id.** Steam Direct, the Steamworks settings (Workshop on, tag categories, presence strings, achievements, Cloud quota). | The app starts under its own id. | Owner (with a checklist from the agent) |
| 6 | **Workshop, play side.** Subscribed folders on the Play grid with the same card; the Workshop panel (browse, subscribe); updates and versions. Built Dec 17 2026 (`desktop/workshop.cjs`, `client/src/workshop.ts`): subscribed items listed, checked and served as `ws-<item>`, download progress, Unsubscribe, the Workshop page in the overlay or Steam; the browse panel built Dec 27 2026 (`desktop/workshop-browse.cjs`, `WorkshopBrowser.tsx`: sorts, tags, pages, Subscribe to Play, previews fetched by the app; tested with fakes, not yet against Valve's servers); not built: save versions. | An item published privately by the owner appears, plays, updates ("Testing the Workshop"). | Agent; owner publishes the first item |
| 7 | **Workshop, publish side.** `publish-workshop.mjs` with the gate, tags, preview, `proof.json`, dry run; the Build page's Publish button. Built Dec 17 2026 except the Build page's button; a dry run passes on Tilly. | A dry run on every shipped adventure; one real private upload. | Agent; owner's first upload |
| 8 | **Workshop in co-op.** Hash check, automatic subscribe and download in the lobby. Built Dec 17 2026 (the guest's app fetches only what the joined lobby's host names; Begin waits for everyone; honest failures), tested with fakes and two tabs. | Two machines, one without the item, start together. | Agent; owner tests |
| 8b | **Play together mid-game.** ☰ Play together turns a game played alone into a lobby game it hosts, already on; friends join it late. Built Dec 20 2026 (`useLobby.hostGame`, `coop/hostMidGame.ts`), tested in two tabs (`midgame-join.cjs`). | On Spacewar: one player alone in Tilly invites a friend partway through; both screens match. | Agent; owner tests |
| 9 | **Cloud saves, achievements, Deck.** | Saves follow the player between two machines; the Deck plays with its default layout. | Agent; owner tests on a Deck if there is one |
| 9b | **The Supporter Pack.** Cursor sets as data, the Moonsilver set, ownership through the bridge, the Play page's banner, the Cursors panel, sets in co-op. Built Dec 17 2026 (stand-in DLC answers). | The owner buys the DLC on a test account: the banner turns to thanks, Moonsilver can be worn, a friend sees it. | Agent; owner creates the DLC and tests |
| 10 | **Release.** Store page, AI disclosure, Workshop rules, review by Valve. | Live. | Owner |

Milestones 1-3 need nothing from Steam and can start now; 4 needs only Spacewar.

## What needs the owner

- The Steam Direct fee, and Valve's identity and tax forms for the app.
- The Steamworks settings, from a checklist the agent writes: Workshop enabled, tag categories and lists, the rich
  presence file, achievements, the Cloud quota, depots.
- Two Steam accounts on two machines for the co-op tests (the owner and a friend).
- The store page's art and words (the agent drafts; the owner chooses), the AI disclosure and the telemetry line (Part 5).
- The first Workshop upload under the owner's account.
- **The browse panel on our own App ID** (the code is ready; these are Steamworks steps once the App ID is approved):
  1. Put the App ID in `desktop/steam.cjs` → `APP_ID` (replacing 480);
     the lobbies, the browse panel, subscribe and Open in Steam all follow it (they list only items made for that app).
  2. In Steamworks → Workshop: enable the Workshop (`ISteamUGC`) and set a Steam Cloud quota for user-generated files.
  3. Declare the tag list, exactly as the panel's chips name them (`BROWSE_TAGS` in `desktop/workshop-browse.cjs`):
     Pixel art, Painterly, Cozy, Fairy tale, Mystery, Sci-fi horror, Survival, Prison break, One-room escape, Fair
     deaths, No deaths, Fully voiced. A tag Steamworks doesn't know matches nothing.
  4. Publish one item with `node tools/publish-workshop.mjs <adventure> --app-id <ours>` (private), then in the app:
     Browse the Workshop → Newest or Subscribed shows it with its preview → Subscribe → Downloading → ▶ Play; About →
     Open in Steam opens its page in the overlay. A second account sees it only once it is unlisted or public.
- The Workshop-in-a-lobby test (milestone 8): two machines, the host subscribed to a private item the guest is not;
  the host chooses it: the guest's seat counts up to Ready, Begin opens it on both. Then update the item on the host's
  side only (publish again): the guest's seat waits for Steam's update, then says Ready.
- **The Supporter Pack** (the code is ready; these are Steamworks steps):
  1. Our own App ID (milestone 5): the pack is a DLC of it, so it can't exist before.
  2. In Steamworks, create a DLC named "Supporter Pack" under the app; note its App ID.
  3. Put that number in `desktop/store.cjs` → `PRODUCTS['supporter-pack'].appId` (replacing `null`); nothing else
     changes.
  4. The DLC's store page: a capsule (the Moonsilver cursors over a room; the agent can render one from
     `cursorSets.ts`), a short description saying it is cosmetic only, and the price (the owner's choice; later single
     sets about $1 each, the owner's idea).
  5. A real-Steam test: on an account without it, the banner offers it and Get opens the overlay's store page; buy
     it (or grant it with a key), refocus the app: the banner says thanks and Moonsilver can be worn; refund or
     remove it: the next launch wears the default; in co-op a friend sees the Moonsilver cursor.

## Idea for later: matchmaking and a supporter flair (owner, Dec 13 2026; not planned yet)

(The cosmetic half is now built as the Supporter Pack's cursor set, Part 5. Matchmaking with strangers is still an
idea.)

A way the free engine and showcases could earn something without paywalling play: public matchmaking with strangers,
by Workshop adventure ("find three people to play The Lighthouse with"), and a small cosmetic flair on a supporter's
cursor (a glow, a trail, a badge on the name tag) for anyone who bought a supporter pack or other DLC. Cosmetic only:
it never changes what a player can do, and every adventure stays free. Steam supports both (lobby search by key, DLC
ownership checks); public lobbies need moderation (see Open questions). When it's time, the owner wants a brainstorm
first.

## Open questions

- **Skips in co-op**: anyone, or everyone? Start with anyone; watch real sessions.
- **Host migration**: worth building after the first version?
- **Local packages shared to a lobby**: how big a package before it's unreasonable over peer-to-peer (Blackmarsh is
  32 MB)?
- **Voice chat in the app** (evaluated Dec 13 2026): use Steam's own voice (Friends chat or a group call, through the
  overlay) and Discord for now, no code. steamworks.js 0.4.0 has no voice API and its overlay can't open a chat with a
  given friend, so "in the app" means building it: microphone capture and Opus encoding in the page, sent over the
  Steam peer-to-peer channel, plus push-to-talk with a key-binding setting and a microphone permission prompt (about
  8-10 agent-days, medium risk: echo cancellation, the overlay in Electron, testing on two machines). WebRTC is out (it
  needs a relay server and shows each player's IP address to the others). Cheapest step if wanted: a lobby line "Talk
  over Steam voice" with a button that opens the Friends overlay (half a day).
- **Public lobbies**: never, or with a report button and Steam's own moderation tools?

## Risks

- **The overlay in Electron** is the most common trouble with Electron on Steam. Milestone 4 tests it before anything
  depends on it.
- **Desyncs** from any engine state change that bypasses the `Commands` gate or the scheduler. The state hash catches
  them in play; `coop-check.mjs` catches them in CI, on every showcase, on every change.
- **The deprecated networking API** could be removed from the Steamworks SDK. The transport is one module; replace it
  with `ISteamNetworkingMessages` through a fork or a small addon if that happens.
- **steamworks.js** is a community project. Pin its version, and keep everything Steam behind the preload bridge so
  it could be swapped for another binding.
