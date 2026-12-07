# Contributing

Thanks for helping. This page is short on purpose: how to run the project, how changes get into `main`, and how to write a commit. The full project guide (rules, architecture, every command) is [`CLAUDE.md`](CLAUDE.md); builders start with [`ADVENTURE_BUILDER.md`](ADVENTURE_BUILDER.md).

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
node tools/validate-scenario.mjs scenarios/blackmarsh/scenario.json
node tools/validate-scenario.mjs scenarios/tilly-and-the-attic-door/scenario.json
node tools/validate-scenario.mjs scenarios/the-harvest/scenario.json --views act1
cd client && npm run build
```

## Branches and pull requests

- `main` is the default branch and always green.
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
- Breaking a scenario format or a tool's flags: add `!` after the scope (`feat(engine)!: …`) and a `BREAKING CHANGE:` line in the body.

To get the template in your editor: `git config commit.template .gitmessage`.

## Changing a scenario

- Showcase scenarios are generated: edit their `scripts/` (the generator), never `scenario.json` by hand. `python3 scenarios/<id>/scripts/make.py check --strict` fails on drift.
- Run the validator on every scenario you touch: 0 errors, and no new warnings.
- After any puzzle change (a `remove_item`, `consumes: true`, an irreversible `set_state`, gated navigation, a one-shot dialogue choice), run the soft-lock search: [`CLAUDE.md`](CLAUDE.md) rule 13 and **Key Commands → Soft-lock analysis**.
- Engine features are schema-first and never scenario-specific (CLAUDE.md rules 8 and 12): `docs/SCENARIO_SCHEMA.md` and `client/src/engine/types.ts`, then the engine, then the JSON.
- Keep the docs in step (CLAUDE.md rules 1-7): a change to anything they describe updates them in the same pull request.
