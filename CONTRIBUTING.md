# Contributing

This page covers how to run the project, how changes get into `main`, and how to write a commit. Most of the code and content here is written by AI coding agents, with a person playing the results and sending back what feels off, round after round; the full project guide they follow (the rules, the current state, every command) is [`CLAUDE.md`](CLAUDE.md); it applies to people too. To make an adventure rather than change the engine, start with [`ADVENTURE_BUILDER.md`](ADVENTURE_BUILDER.md).

## Run it

You need Git and Node 20 or newer to play; for the tools' tests and build scripts, Python 3 with Pillow, NumPy, OpenCV and SciPy (and ffmpeg for sound).

```bash
git clone https://github.com/charliecollins-r/adventure-engine.git
cd adventure-engine/client && npm install
npm run dev          # then open http://localhost:5173
```

The repository is about 1 GB (pictures and sound), so the clone takes a few minutes. On Windows, `client/public/adventures` is a symbolic link: clone with `git clone -c core.symlinks=true` after turning on Developer Mode, or clone inside WSL. If that path turns out to be a small text file, the games won't load.

<details>
<summary>Or hand the setup to your coding agent</summary>

```text
Please set up the Adventure Engine on this computer so I can play it in my browser. Work through these steps, fix what's missing as you go, and only ask me before installing system software or if something needs my password.

1. Check the tools. I need Git and Node.js 20 or newer (npm comes with Node). Run `git --version` and `node --version`. If Node is missing or older than 20, install the current LTS: on macOS with Homebrew (`brew install node`) or nvm, on Windows with `winget install OpenJS.NodeJS.LTS`, on Linux with nvm or the distro's NodeSource package. Python and ffmpeg are NOT needed just to play.

2. Get the code. Clone https://github.com/charliecollins-r/adventure-engine (the default branch, `main`, has the latest games). The repository is large (about 1 GB, mostly pictures and sound), so the clone takes a few minutes. If GitHub asks for access, the repository may be private: tell me, and I'll get access from its owner.
   - Windows only: the project uses symbolic links (client/public/adventures points to ../../adventures). Clone with `git clone -c core.symlinks=true ...` after turning on Developer Mode (Settings → System → For developers), or clone inside WSL. If client/public/adventures turns out to be a small text file instead of a folder link, the games won't load: fix the link.

3. Install and start. In the `client` folder run `npm install`, then `npm run dev`. Leave the server running.

4. Check it works. Open http://localhost:5173 in a browser. I should see a splash screen with a painted gallery; a click opens "Play an adventure" and "Build your own", and the Play page shows a row of adventure cards. If the cards are missing or a game won't load, look at the terminal and the browser console and fix the cause (the usual one is the adventures link in step 2).

5. Tell me how to start it again next time: open a terminal in the project's client folder and run `npm run dev`, then open http://localhost:5173.
```

</details>

The app opens on a title screen over a painted gallery. Click once, then pick **Play an adventure** (the adventures in one row of cards, on your own or with up to three friends) or **Build your own** (two ways to build, what the engine can do with clips from the games, and the guides). **Load an adventure file** on the Play page opens a package someone sent you, or drop the `.zip` on the page.

<p align="center">
  <img src="docs/images/readme-splash.webp" width="32%" alt="The title screen: Adventure Engine over the painted gallery" />
  <img src="docs/images/readme-doors.webp" width="32%" alt="The main menu: Play an adventure and Build your own" />
  <img src="docs/images/readme-build.webp" width="32%" alt="The Build page: start with an agent and a one-line idea, or write it yourself" />
</p>

<p align="center">
  <img src="docs/images/readme-play-page.webp" width="760" alt="The Play an adventure page: the Supporter Pack banner and the seats along the top, Choose an adventure, then a row of cards (Follow the Water, The Wreck of the Marguerite, The Light at Halfmoon Ledge, and Blackmarsh Supermax coming into view) and the Steam Workshop tile" />
</p>

For a working copy you'll commit from, `npm ci` installs exactly what the lockfile pins: `cd client && npm ci && npm run dev`.

Before you push, run what CI runs ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

```bash
cd client && npx tsc -b && npm test && cd ..     # type check (plain `tsc --noEmit` checks nothing) and unit tests
npm install --no-save canvas@3.2.3               # once: node-canvas at the repo root, for the tools
node --test tools/test/*.test.mjs                # soft-lock search, validator and docs lints
python3 -m pytest tools/advkit -q                # the Python build kit
node tools/check-docs.mjs                        # the docs haven't drifted from the schema
(cd desktop && npm test)                         # the desktop app's Steam, Workshop and store bridges, against stand-ins
node tools/validate-adventure.mjs adventures/blackmarsh/adventure.json
node tools/validate-adventure.mjs adventures/tilly-and-the-attic-door/adventure.json
node tools/playthrough/route-check.mjs tilly-and-the-attic-door   # the winning route, replayed in Node
node tools/playthrough/route-check.mjs blackmarsh
python3 adventures/blackmarsh/scripts/make.py check --strict       # the generated JSON hasn't drifted; loudness, floors
python3 adventures/tilly-and-the-attic-door/scripts/make.py check --strict
cd client && npm run build
```

### Telemetry while you work

The site sends anonymous play events (TECHNICAL_DEEP_DIVE → Telemetry), but the dev server and any localhost page send
nothing unless the address has `?telemetry=dev` (then they are tagged `source: "dev"`). The browser checks in
`tools/playthrough/` and the other Playwright tools tag their pages `telemetry=harness&tool=<name>`
(`harnessTag()` in `tools/playthrough/common.cjs`), so a run against the public site is kept apart from players;
against localhost they still send nothing unless you pass `--telemetry` or set `PLAYTHROUGH_TELEMETRY=1`. To play the
public site without counting as a player, open it once with `?telemetry=owner`, or switch it off under Privacy.

## The web build (GitHub Pages)

Every push to `main` deploys the playable site to GitHub Pages, https://adventureengine.charliecollins.me/ ([`.github/workflows/pages.yml`](.github/workflows/pages.yml); it can also be run by hand from the Actions tab). One-time setup, by the repository's owner: Settings → Pages → Build and deployment → Source: **GitHub Actions**, and Custom domain `adventureengine.charliecollins.me` (its DNS: a `CNAME` record to `charliecollins-r.github.io`), then Enforce HTTPS. Pages is free for a public repository (no bill; a site over the 1 GB limit or 100 GB a month of traffic is throttled, never charged). Pull requests don't deploy; `ci.yml` checks them as before. The workflow:

1. builds the player with `npm run build:pages` (`vite build --mode pages`): served under a base path, and `client/public` is not copied, because its `adventures` link is the whole 1.5 GB adventures folder;
2. stages the site with `node tools/stage-pages.mjs --out _site`: the build, `client/public` minus that link and the menu's source paintings, and each adventure in `adventures/manifest.json` exactly as its package has it (`tools/pack-adventure.mjs`: validator-gated, `setting.dev_skip` left out, PNGs shrunk, sounds compacted, no `design.md`, scripts, source art or `test-starts.json`); claude.ai links in the guides are replaced (they are private pages); it prints the size (about 170 MB; Pages allows 1 GB) and fails if an adventure won't pack;
3. uploads and deploys it (`actions/upload-pages-artifact`, `actions/deploy-pages`). The pack caches (`packages/.png-cache`, `packages/.audio-cache`) are kept between runs, so a deploy re-encodes only what changed.

The public build leaves out the testing aids: ☰ → Test: go to a room… is off (`PUBLIC_SITE` in `client/src/publicUrl.ts`), and `?lobbyDemo` and the dev cursor override are dev-server only. Every URL the app builds for a file under `client/public` goes through `publicUrl()`, so the same code works at `/` (the dev server, the desktop app) and under the base path. Two optional repository variables (Settings → Secrets and variables → Actions → Variables) change where it is served (the workflow's "Pick the site's address" step):

| Variable | Effect |
|---|---|
| `PAGES_BASE` | The base path when no custom domain is used (default `/adventure-engine/`, the repository's Pages address). |
| `PAGES_CNAME` | The custom domain (default `adventureengine.charliecollins.me`; `none` for the repository's own Pages address under `PAGES_BASE`): the build is served at `/` and the staged site gets a `CNAME` file with it. Set the same domain under Settings → Pages → Custom domain and point the domain's DNS at GitHub Pages (a `CNAME` record to `charliecollins-r.github.io`); with Actions deploys, GitHub reads the domain from that setting. |

To try the site locally (Python with Pillow and NumPy, and ffmpeg, as for `pack-adventure`):

```bash
cd client && npm run build:pages && cd ..
node tools/stage-pages.mjs --out /tmp/site          # a few minutes the first time (the PNG and sound caches)
cd client && npx vite preview --mode pages --outDir /tmp/site --port 5179
# http://localhost:5179/adventure-engine/
```

## Branches and pull requests

- `main` is the default branch. Keep it green.
- Work on a short-lived branch (`fix/subtitle-wrap`, `feat/dial-widget`, `halfmoon/lamp-voices`), then open a pull request into `main`.
- A pull request merges when CI is green and it has been reviewed. Keep it to one logical change; several small commits are fine.
- Never rewrite `main`'s history.

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/):

```
type(scope): imperative summary, 72 characters at most

The body says why the change is needed (what was wrong or missing,
and why this is the fix), wrapped at 72 columns. The diff already
says what changed.
```

- **Subject**: imperative mood ("add", "fix", not "added", "fixes"), lower case after the colon, no full stop, at most 72 characters.
- **Types**: `feat` (a new capability), `fix` (a bug), `refactor`, `perf`, `test`, `docs`, `build` (dependencies, packaging), `ci`, `chore` (housekeeping).
- **Scopes**: `engine`, `player`, `menu`, `editor`, `tools`, `advkit`, `validator`, `softlock`, `harvest`, `tilly`, `blackmarsh`, `docs`, `repo`, `ci`. Leave the scope out when none fits.
- Breaking an adventure format or a tool's flags: add `!` after the scope (`feat(engine)!: …`) and a `BREAKING CHANGE:` line in the body.

To get the template in your editor: `git config commit.template .gitmessage`.

## Changing an adventure

- Showcase adventures are generated: edit their `scripts/` (the generator), never `adventure.json` by hand. `python3 adventures/<id>/scripts/make.py check --strict` fails on drift.
- Run the validator on every adventure you touch: 0 errors, and no new warnings.
- After any change that can strand the player (a `remove_item`, `consumes: true`, an irreversible `set_state`, gated navigation, a one-shot dialogue choice), run the soft-lock search: `node tools/softlock-search.mjs <adventure.json> --goal win`, or `--milestones` for a big game ([`CLAUDE.md`](CLAUDE.md) → Key Commands → Soft-lock analysis).
- The engine never knows about a particular game. A new capability is a schema field first: `docs/ADVENTURE_SCHEMA.md` and `client/src/engine/types.ts`, then the engine, then the JSON.
- Keep the docs in step: a change to anything they describe updates them in the same pull request. `node tools/check-docs.mjs` catches some drift (the schema docs against `types.ts`, retired facts), not all of it.

## Repository layout

The full map, file by file, is in [`CLAUDE.md`](CLAUDE.md) → Repository Layout.

```
client/                 the game: React + TypeScript (Vite)
  src/coop/             playing together: the lobby, the host-decides protocol, chat, cursors
  src/engine/           AdventureEngine, the schema's types, walking geometry, passwords, tests
  src/components/       the player, game view, sprites, overlays, menus, journal, dev panel
  public/editor.html    the visual editor
  public/menu/          menu paintings, title theme and UI sounds
desktop/                the desktop app (Electron): Steam lobbies and peer-to-peer, the Workshop, the Supporter Pack
adventures/              the adventures (listed in manifest.json)
tools/                  validator, soft-lock search, packager, previews, playthrough harness, advkit, sound tools
docs/                   schema reference, art guide, hotspot and walking guides, architecture, build log
.claude/skills/         the agent guide (adventure-builder) and the review panel (review-dashboard)
reviews/                the review panel's scores, as data
```

## Roadmap

- [x] One JSON schema for a whole adventure: 42 working effects, 24 working conditions, 30 puzzle patterns
- [x] Walking, voices, cutscenes, dialogue, keypads, patrols, pursuers, meters, checkpoints, the journal, passwords
- [x] The validator, the exhaustive soft-lock search, the playthrough harness
- [x] An agent guide a fresh agent can build a winnable first version from, ready for people to play and polish
- [x] Packages that play from a single `.zip`
- [x] Saved games, passwords, secrets, and five adventures on one Play page
- [x] Online co-op for up to four over Steam (on Valve's test app): one driver or everyone drives, chat, joining a game already under way
- [x] The desktop app: Steam Workshop subscribe and publish behind the validator and the soft-lock proof (tested against stand-ins), the Supporter Pack's cursor set
- [ ] Every adventure to 9 out of 10 with every reviewer
- [ ] More puzzle widgets (dials, combination locks, toggles, sequences)
- [ ] The antagonist AI (`killer_is`), or retire it in favour of patrols and pursuers
- [ ] Steam release: the game's own Steam ID and store page, the Workshop's first real upload, cloud saves, achievements ([the plan](docs/STEAM.md))
- [ ] A tooling server (validation, editor API, save sync)
