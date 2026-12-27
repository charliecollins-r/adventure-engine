# Adventure Engine desktop app

Milestone 1 of [the Steam plan](../docs/STEAM.md): the browser game as an Electron window, with no change to the game.

`main.cjs` loads the client build (`client/dist`) from a privileged `app://game` origin and answers
`/adventures/...` itself:

| Request | Served from |
| --- | --- |
| `app://game/<file>` | `client/dist/<file>` |
| `app://game/adventures/manifest.json` | made on the spot: the showcases' `adventures/manifest.json`, then every local adventure folder |
| `app://game/adventures/<id>/<path>` | the showcase `adventures/<id>/`, else the local adventure folder `<id>/` |

A local adventure is a folder holding an `adventure.json` (a package zip, unzipped). They live in `ADVENTURE_DIR`, else
the app's user-data folder under `adventures/`. Paths that climb out of a folder are refused, and a local or Workshop
adventure's files are served only with a picture, sound, video, font or text type, from inside the folder's real
path, under a sandboxing CSP. Subscribed Steam Workshop items are listed as `ws-<item id>` once their folder passes
`workshop.cjs`'s check (below).

```bash
cd client && npm run build
```

```bash
cd desktop && npm install && npm start
```

```bash
cd desktop && xvfb-run -a npm run smoke
```

`npm test` runs the plain-Node suites (CI runs them): `test/steam-*.cjs` (steam.cjs against a fake Steam: who may
open a session, whose packets reach the game, where sends go, which lobbies may be joined), `test/preload-unit.cjs`
(the bridge's argument checks and answers), `test/workshop-unit.cjs` (workshop.cjs against a fake Workshop and
real folders: download states, unsubscribe, every way a stranger's folder could try to get out, and hostile words
cleaned) and `test/workshop-browse-unit.cjs` (the browse panel's bridge: arguments, text, preview hosts, redirects,
sizes and types, pacing, subscribing only to a listed item). `npm run smoke`
adds `test/smoke.cjs` and `test/bridge.cjs` in real Electron (the menu, a showcase, a local folder, a stand-in
Workshop item listed, carded and played and one with a script refused, the browse panel listing, previewing and
subscribing; the bridge with Steam off, the CSP,
permissions and navigation locked down).

The smoke test launches the real app and checks the menu, a showcase (Tilly) and a local adventure folder, with no
failed requests and localStorage kept across a restart. Environment: `ADVENTURE_DIR`, `ADVENTURE_QUERY` (e.g.
`play=tilly-and-the-attic-door`), `ADVENTURE_CLIENT_DIST`, `ADVENTURE_SHOWCASES`, `ADVENTURE_USER_DATA` (another profile folder), `ADVENTURE_STEAM=0`
(no Steam), `ADVENTURE_WORKSHOP_FAKE` (a stand-in Workshop folder). A packaged app reads the client and showcases from its `resources/` folder.

## Steam co-op

`steam.cjs` starts Steam (steamworks.js 0.4.0, pinned) with app id 480, Valve's free test app Spacewar, until the game
has its own. Each player needs the Steam client running and signed in, with Spacewar in their library (free:
`steam://install/480`). If Steam can't start (not running, not installed, Linux CI, `ADVENTURE_STEAM=0`) the app runs
as before and `window.adventureSteam.available()` answers `{ ok: false }`.

- **Host**: makes a friends-only lobby (4 players) before any adventure is chosen (lobby data `protocol` `2` and
  `host`), invites friends with Steam's invite window, then picks the adventure in the lobby screen. The choice goes
  to the guests over P2P; `setLobbyAdventure` also writes its id and content hash into the lobby data for late joiners.
  One lobby lasts across several games: only `leaveLobby()` (or quitting the app) leaves it, never a reload.
- **Guest**: accepting the invite in Steam (overlay or friends list) joins the lobby; if the app wasn't running, Steam
  starts it with `+connect_lobby <id>`, handed to the game once it listens (a second launch hands it to the running app).
- **Messages**: Steam's peer-to-peer packets (reliable up to 1 MB; cursors unreliable when they fit in 1,200 bytes),
  each game message at most 900,000 bytes, so no chunking. Steam relays when a direct connection fails.

### Security model

- **The page**: context isolation, the renderer sandbox, no Node; a Content-Security-Policy on every `app://game`
  response (scripts only from `app://game`, no inline or remote scripts, no `eval`, no remote origins at all; blob: and
  data: for pictures, sound, fonts, fetches and fflate's unzip worker; inline styles allowed); every permission denied;
  no `<webview>`, new windows, downloads or navigation off `app://game` (https links open in the system browser).
- **The bridge** (`preload.cjs`): exposes only the ten `SteamBridge` functions, the Workshop ones and the store's, never `ipcRenderer`, over named
  channels; every argument is checked there and again in main (Steam and lobby ids as decimal strings, a lobby id
  must be a Steam chat id, adventure ids and hashes by pattern, messages text of at most 900,000 UTF-8 bytes). Main
  answers only the main window's top frame on `app://game/`.
- **Peers are untrusted**: a P2P session is accepted only from a member of our lobby, and as a guest only from the
  lobby's owner (co-op is a star). Packets from anyone else, without our two-byte prefix, or not valid UTF-8 are
  dropped; sends go only to the same people. The game only joins a lobby Steam itself offered (an invite or
  `+connect_lobby`), never an id the page made up. The game then checks every message itself (`client/src/coop/`).

## Steam Workshop

`workshop.cjs` lists the subscribed Workshop items (steamworks.js `workshop.getSubscribedItems`, `state`,
`installInfo`, `downloadInfo`; it asks Steam to `download` one that isn't on disk), checks each installed folder as a
package from a stranger (`checkFolder`: no links, no scripts, pages or programs, bounded sizes, counts and depth, a
`adventure.json` that is an adventure) and serves it as the adventure `ws-<item id>`, with its adventure.json's
`metadata.id` pinned to that and the shipped-only fields removed. The game reaches it through
`window.adventureSteam.workshopList()`, `workshopUnsubscribe(item)` and `workshopOpen(item | null, 'overlay' | 'steam')`.
Every string in an item's adventure.json is cleaned before it is served (`cleanPackage`: no control, bidi or
zero-width characters, lengths capped), and the page shows it only as text (docs/STEAM.md → Untrusted builders).

The browse panel (`workshop-browse.cjs`): `workshopBrowse({ sort, tags?, page })` lists this app's items only
(steamworks.js `getAllItems`, creator and consumer our App ID), each reduced to checked fields; `workshopSubscribe(item)`
subscribes only to an item a browse answer listed; `workshopPreview(item)` fetches the preview in main, only from
Steam's picture hosts, at most 1 MB, sniffed as PNG, JPEG, GIF or WebP, and hands the page a `data:` URL (the page's
CSP is unchanged). Queries are paced (one at a time, 30 a minute, 30 s cache), every Steam call bounded, every answer
a plain value.
`ADVENTURE_WORKSHOP_FAKE=<folder>` stands in for Steam's Workshop (each sub-folder named by digits is a subscribed,
installed item; each under `available/` is on the Workshop but not subscribed; the browse catalog is made from both,
`catalog.json` overriding any field). Publishing is `tools/publish-workshop.mjs`; the owner's test steps and the whole security model are
in [docs/STEAM.md](../docs/STEAM.md) → "Testing the Workshop".

## Build for Windows

One zip for Windows 11 x64, made on any OS (Linux included): no installer and no code signing yet, so Windows
SmartScreen asks once ("More info", then "Run anyway").

```bash
node desktop/scripts/package-win.cjs                 # add --build-client to run the client build first
```

It writes `dist-desktop/AdventureEngine-win32-x64.zip` (about 220 MB; `dist-desktop/` is git-ignored). Unzip it and
run `AdventureEngine.exe`. Inside, next to the exe: `steam_appid.txt` (480, Valve's test app), and under `resources/`:

| Path | What |
| --- | --- |
| `app.asar` | the desktop modules and the production `node_modules`; steamworks.js's `.node` and `steam_api64.dll` sit unpacked in `app.asar.unpacked/` |
| `client/` | `client/dist` without its copy of `adventures/` |
| `adventures/` | `manifest.json` and each showcase it lists, packed by `tools/pack-adventure.mjs` (its `pack.json`; only the files the adventure uses, `dev_skip` left out) and unzipped |

`--reuse-packages` takes `packages/<id>.zip` as they are instead of packing again. The packager is
`@electron/packager` 18.3.6 through npx, at the Electron version in `package.json`. In the packaged app `resources/client`
and `resources/adventures` must be found through `process.resourcesPath` when `app.isPackaged` (`main.cjs`).
