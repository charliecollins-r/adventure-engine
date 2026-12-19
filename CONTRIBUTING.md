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
