# Contributing

This page covers how to run the project, how changes get into `main`, and how to write a commit. Most of the code and content here is written by AI coding agents, with a person playing the results and sending back what feels off, round after round; the full project guide they follow (the rules, the current state, every command) is [`CLAUDE.md`](CLAUDE.md); it applies to people too. To make an adventure rather than change the engine, start with [`ADVENTURE_BUILDER.md`](ADVENTURE_BUILDER.md).

## Run it

You need Git, Node 20+ and, for the tools' tests and build scripts, Python 3 with Pillow, NumPy, OpenCV and SciPy (and ffmpeg for sound).

```bash
cd client && npm ci && npm run dev    # http://localhost:5173
```

Before you push, run what CI runs ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

```bash
cd client && npx tsc -b && npm test && cd ..     # type check (plain `tsc --noEmit` checks nothing) and unit tests
npm install --no-save canvas@3.2.3               # once: node-canvas at the repo root, for the tools
node --test tools/test/*.test.mjs                # soft-lock search, validator and docs lints
python3 -m pytest tools/advkit -q                # the Python build kit
node tools/check-docs.mjs                        # the docs haven't drifted from the schema
node tools/validate-adventure.mjs adventures/blackmarsh/adventure.json
node tools/validate-adventure.mjs adventures/tilly-and-the-attic-door/adventure.json
node tools/validate-adventure.mjs adventures/the-harvest/adventure.json --views act1
node tools/playthrough/route-check.mjs tilly-and-the-attic-door   # the winning route, replayed in Node
node tools/playthrough/route-check.mjs blackmarsh
node tools/playthrough/route-check.mjs the-harvest                # the first floor, to a closing reach step
python3 adventures/blackmarsh/scripts/make.py check --strict       # the generated JSON hasn't drifted; loudness, floors
python3 adventures/tilly-and-the-attic-door/scripts/make.py check --strict
python3 adventures/the-harvest/scripts/make.py check                 # the first floor under --strict, floors, no hand edits
cd client && npm run build
```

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
- Work on a short-lived branch (`fix/subtitle-wrap`, `feat/dial-widget`, `harvest/morgue-voices`), then open a pull request into `main`.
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
