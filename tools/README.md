# tools/

Command-line tools for builders. Run them from the repository root. Node tools need Node 20+ (`npm install` in
`client/` first: the validator and the soft-lock search bundle the real engine from there); the browser checks also
need the dev server (`cd client && npm run dev`) and Playwright with Chromium. Python tools need Python 3.10+, NumPy,
Pillow (SciPy for advkit, OpenCV for `advkit.floors`), and ffmpeg for anything that makes or measures sound.

## Check and prove a scenario

| Tool | What it does | Usual command |
| --- | --- | --- |
| `validate-scenario.mjs` | Lints a scenario for mistakes that parse fine but break play: duplicate keys, unknown ids, `use_item` without an item, missing or git-ignored files, off-screen pickups, masked hints, unused files; voices recorded for other words (`audio/voice/voices.json`), voiced lines cut off by the next one, state changes inside chained delays, pixel-art games off their grid, deaths in a `metadata.audience: "young"` game; and the lint checks in `lint/` (one module each, tests `node --test tools/test/lint.test.mjs`): keys and effect/condition types the engine doesn't read (from `schema-keys.json`, built from types.ts by `node lint/schema-keys.mjs`), exits that answer different verbs, a fair hunt (a hiding spot or way out in every patrolled room, 6 s of warning, a danger hint, a first-catch grace), names used before the hero can know them (`metadata.lint.reveals`), poses off the hero's size or spot, speakers with no portrait in a game that shows portraits (`metadata.lint.no_portrait` for the hero), sprites not lit like their room (brighter than the painting behind them or the opposite colour cast, through the view's `sprite_filter`; `lint/sprite_light.py` reads the pictures). `--showcase` adds the showcase bar as warnings (fallbacks, sounds, music, moving things and lights per room, the card, a voiced win, voiced payoffs) and runs `check-pixel-art.py` and `advkit/audio.py --check`, whose failures are errors (`--no-media` skips them), and prints the Showcase Recipe as a checklist (pass, fail, or to check by eye: `lint/showcase-checklist.mjs`) | `node tools/validate-scenario.mjs scenarios/<id>/scenario.json [--showcase]` |
| `softlock-search.mjs` | Explores every reachable game state with the real engine; reports soft-locks, deaths and the shortest win (`--from-dev-skip` to start from a `setting.dev_skip` shortcut). `--milestones` proves the game segment by segment from the shortcuts in one command (one table, exit 1 on a soft-lock or an unreachable goal; `--order`, `--jobs`); `--goal skip:N` is a shortcut's state; `--hint-trail [file]` prints the hint the engine shows before each step of the shortest win and warns on off-route, stale and missing hints. Three exact reductions are on by default: first-time flags (warnings, first lines) are folded, open dialogues and keypads are inlined, not kept as states, and retired variables (a flag, object state or item whose every read that counts sits behind a guard that can't come back, or that comes back only after a move sets it again) are fixed to one value (`--no-fold`, `--no-inline`, `--no-retire` switch them off; same answers and shortest win, fewer states). A cycling clock (`time`, `sched`) is never merged: no reduction that keeps the shortest win exact can. Tests: `node --test tools/test/softlock-search*.test.mjs` | `node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win` |
| `puzzle-graph.mjs` | The main puzzle chain, back from the win, as a Mermaid chart (`--all` for every step) | `node tools/puzzle-graph.mjs scenarios/<id>/scenario.json --out puzzle-graph.md` |
| `preview-hotspots.mjs` | Draws a view (or a raw new painting, `--image`) at 960x540 with every hotspot, sprite anchor, floor and character footprint on it (`--grid`, `--floor`, `--ghosts`, `--clean`). `--mask <floor mask>` tints the mask; `--floors <floors.json>` draws a sidecar floor instead of the view's. `--check` proves the floor by numbers and exits 1, listing every failing spot: with `--mask` where the floor is not 10 units (`--inset`) inside the painted floor; always, a start spot, `walk_to` or `set_view` "at" off the floor; it also notes where the floor reaches under a big object's base. `--pose id[,id]` draws each pose sprite's first frame beside a ghost of the hero at the spot he plays it from, and prints both heights | `node tools/preview-hotspots.mjs scenarios/<id>/scenario.json <view_id> --check --mask <png> --clean --ghosts --out /tmp/view.png` |
| `check-pixel-art.py` | Pixel-art games: proves every background and sprite sheet is drawn in whole, flat game pixels with an on-grid scale and no soft edges (exit 1 if not); headless screenshots hide GPU blur, this doesn't | `python3 tools/check-pixel-art.py scenarios/<id>/scenario.json` |
| `check-docs.mjs` | Docs drift lint: retired facts (the old pixel-art room size and scale, the old panel size, the old bed loudness, delays timed from clip lengths...) must not come back into the guides; whoever retires a fact adds a row. It also keeps the schema docs in step with `schema-keys.json` (types.ts): every effect has a row in SCENARIO_SCHEMA and ADVENTURE_BUILDER, the builder's row names every field the schema's row does, and every view, object and sprite key is described. Test: `node --test tools/test/check-docs.test.mjs` | `node tools/check-docs.mjs` |
| `arrival-spots.mjs` | Fills `set_view.at` for every door into a walking view, so the hero arrives by the door that leads back | `node tools/arrival-spots.mjs scenarios/<id>/scenario.json --write` |

## Start, build and package

| Tool | What it does | Usual command |
| --- | --- | --- |
| `new-scenario.mjs` | Scaffolds `scenarios/<id>/` with a winnable one-room adventure, `design.md` and the manifest entry; `--generated` scaffolds a showcase generator where Tilly ended: `build_scenario.py` on advkit (`LINE`, `THEN`, a score `check_score` proves, `check_views`, voices attached by text, stand-in sounds wired in), `make.py` (art, audio, scenario, check, check --strict with the scripts-README check, prove, runbook, play, pack), `runbook.json` (the first ask: the room's painting), `voice_takes.json`, `pack.json`, and a route and tour (with expects) that validate and win `play.cjs` | `node tools/new-scenario.mjs <id> --title "My Adventure" [--generated]` |
| `advkit/` | The shared, tested Python build kit for scenario scripts: JSON helpers (with Tilly's showcase conventions and a `DayLoop`), the sprite pipeline (talking mouths `blend_mouths`/`mouths_onto`, idle life `pulse`/`flicker`/`drip`/`motes`), pixel-art grid reading (`pixgrid`), floor masks from a painting and floors from a mask (`floors`), voices (`voice`), covers drawn as played (`cover.room_as_played`, `collage`), the owner's runbook (`runbook`); see `advkit/README.md`. Tests: `python3 -m pytest tools/advkit` | `from advkit.scenario import *` in `scenarios/<id>/scripts/build_scenario.py` |
| `advkit/runbook.py` | The owner's art and voice runbook from one declaration: every mask and true-size reference made fresh, done steps dropped, unvoiced lines gathered into one batch of takes; `RUNBOOK.md`, a self-contained HTML page (pictures inline in attach order, one Copy-ready prompt per step) and dashboard cards | `python3 tools/advkit/runbook.py scripts/runbook.json --md RUNBOOK.md --html out.html --cards cards.json` (a showcase's `make.py runbook`) |
| `pack-scenario.mjs` | Packs a scenario into an adventure package (`packages/<id>.zip`): scenario.json, every file it uses, design.md and credits; validator-gated, PNG copies shrunk without changing a pixel, size budget. A scenario keeps its packing options in `<scenario>/pack.json` (`{"args": ["--compact-audio", ...]}`, added after the command line's, which win; never packed); `--no-pack-json` ignores it | `node tools/pack-scenario.mjs scenarios/<id>` |
| `optimize-png.py` | The PNG shrinker `pack-scenario.mjs` runs on the packed copies (never on the repo's files) | run by `pack-scenario.mjs` |
| `scenario-files.mjs` | Library: which files a scenario references or leaves unused (shared by the packer and the validator) | imported, not run |
| `check-package-in-browser.cjs` | Opens a package in the running app like a player and checks it plays from the package alone | `node tools/check-package-in-browser.cjs packages/<id>.zip [--drop]` |
| `check-talk-overlay-in-browser.cjs` | Opens a package and checks a `talk_overlay` mouth patch follows a voiced line | `node tools/check-talk-overlay-in-browser.cjs packages/<id>.zip` |
| `playthrough/` | The shared review harness: plays a scenario's winning route with a screenshot per step, photographs every room in every state, lists every sound and line, writes the walkthrough; see `playthrough/README.md` | `node tools/playthrough/play.cjs <id> /tmp/play` |
| `playthrough/footsteps.cjs` | Do the footsteps land with the feet? Walks the hero across a room at full screen, logs every step sound against the walk frame painted with it, and fails if one lands off frame 0 or `columns/2`; reports the footfall against the hero's drawn height and saves pictures of the plant frames (agent guide, "Walking: the standard method") | `node tools/playthrough/footsteps.cjs <id> [view] [out-dir]` |

## Art

| Tool | What it does | Usual command |
| --- | --- | --- |
| `process-chromakey-sprite.mjs` | Keys a pure-blue (#0000FF) sprite strip, despills the edges and trims each frame | `node tools/process-chromakey-sprite.mjs in.png --cols N --padding 0 --threshold 110` |
| `splice-sprites.mjs` | Splits a sprite sheet into frames, or prints a `character` config for it | `node tools/splice-sprites.mjs sheet.png --cols N --rows N --fw W --fh H [--config]` |
| `cover-video.mjs` | The card's hover loop (`metadata.cover_video`): films each panel of a scenario's cover (its `scripts/build_cover.py` SPEC) live in the running game under a fake clock, cuts them on the cover's slant, loops them seamlessly and writes `covers/cover_live.mp4` + `.webm`, 960 px, muted. Needs the dev server, Playwright, ffmpeg | `node tools/cover-video.mjs scenarios/<id> [--seconds 6]` |

See [docs/ART_GUIDE.md](../docs/ART_GUIDE.md) for prompts, sizing and placement.

## Sound and voices

| Tool | What it does | Usual command |
| --- | --- | --- |
| `chiptune.py` | Renders a song written as JSON with AdLib-style FM voices to a seamlessly looping MP3 at an exact loudness | `python3 tools/chiptune.py song.json out.mp3` |
| `sfx.py` | Stand-in effects and room beds from code (clanks, slams, drips, wind, stings, footsteps), placing real recordings and mastering | `from advkit import sfx` (or import `tools/sfx.py`) |
| `make-menu-sfx.py` | The menu's UI sounds from code (hover tick, select, door open, back, the splash's begin), mastered like effects (-18 LUFS, the hover -24), into `client/public/menu/sfx/` for `client/src/uiSound.ts` | `python3 tools/make-menu-sfx.py` |
| `advkit/audio.py` | Mastering to an exact loudness (measure, gain, limiter) and the project's loudness table: `--check` measures every sound a scenario plays, as heard, against it (exit 1 when one is off) | `python3 tools/advkit/audio.py --check scenarios/<id>/scenario.json` |
| `advkit/voice.py` | **The voice route the showcases use.** Record one take per line through the ElevenLabs connector, list the takes in a takes file, and install them: trimmed, mastered to -16 LUFS, `audio/voice/voices.json` (exact text → clip). In the generator: `voice.attach` (by exact text, so a reworded line goes unvoiced), `voice.talk` (lines that wait for each other), `voice.report` (what lost its voice). See `advkit/README.md` → Voices | `python3 tools/advkit/voice.py scripts/voice_takes.json`; `python3 tools/advkit/voice.py --report scenario.json` |
| `generate-voiceover.mjs` | The older route: batch text-to-speech through the ElevenLabs API with an API key (`ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`). Prefer the connector and `advkit.voice` | `node tools/generate-voiceover.mjs scenarios/<id> --dry-run` |
| `generate-intro-speech.mjs` | Voices unvoiced `setting.intro_scenes` lines with ElevenLabs (API key) and writes the paths back | `node tools/generate-intro-speech.mjs scenarios/<id> --voice <voice_id> --dry-run` |

The agent guide, `.claude/skills/scenario-builder/SKILL.md` → Sound and Voices, describes the method. Isolation's
`scripts/install_voice.py` and The Harvest's installers predate `advkit.voice`.

## Migration note: Isolation onto `advkit.scenario.DayLoop`

`DayLoop` is Isolation's day loop (`scenarios/isolation/scripts/build_scenario.py`, section 1) declared once and
tested. Isolation still wires it by hand; to adopt it, without changing what the game does:

1. Declare `day = DayLoop(slots=("morning", "evening", "night"), schedule=("yard", "showers"), daily={"went_out":
   "false", "cover": "false", "ate_chow": "false"}, on_wake=[...], labels=..., day_labels={"yard": "Yard day",
   "showers": "Shower day"})`. The flag names (`time`, `sched`) are the defaults, so saves and the soft-lock
   milestones keep working.
2. Replace the conditions `MORNING`, `EVENING`, `NIGHT`, `YARD_DAY`, `SHOWER_DAY` with `day.when("morning")`,
   `day.when("morning", "yard")` and so on (each returns a list: splice it into `when`).
3. `WAKE`'s first lines (`SF("time", "morning")`, the daily flags, the `sched` flip) become `day.sleep(...)`, with
   the rest of `WAKE` (the grille, the tray, `VIEW("cell")`, the shakedown and the morning lines) as its `on_wake`
   effects and extra lines, in the same order. `TO_EVENING` and `LIGHTS_OUT` start with `day.to("evening")` and
   `day.to("night")`; their other effects stay as they are.
4. The status chip: `day.status_line(extra=[([NF("went_out")], "knock to go out")], tomorrow_from="evening",
   tomorrow_labels={"yard": "yard", "showers": "showers"}, goals=GOALS)` replaces the hand list and the GOALS expansion at the end; keep the chow entries and the
   `escaped` entry in front of it (`[*chow, *day.status_line(...)]`).
5. Prove it is the same game: `make.py scenario`, then diff the old and new `scenario.json` (only effect order inside
   the wake may move), `make.py check --strict`, the `play` route, and `make.py prove` (same verdicts per milestone).
