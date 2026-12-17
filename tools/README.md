# tools/

Command-line tools for builders: start a scenario, check it, prove it can be won, preview it, make sound for it and package it. Run them from the repository root. Node tools need Node 20+ (`npm install` in
`client/` first: the validator and the soft-lock search bundle the real engine from there); the browser checks also
need the dev server (`cd client && npm run dev`) and Playwright with Chromium. Python tools need Python 3.10+, NumPy,
Pillow (SciPy for advkit, OpenCV for `advkit.floors`), and ffmpeg for anything that makes or measures sound.

## The five you'll use most

```bash
node tools/new-scenario.mjs my-adventure --title "My Adventure"            # start a winnable one-room adventure
node tools/validate-scenario.mjs scenarios/my-adventure/scenario.json      # mistakes that parse but break play
node tools/softlock-search.mjs scenarios/my-adventure/scenario.json --goal win   # can it always still be won?
node tools/preview-hotspots.mjs scenarios/my-adventure/scenario.json <view> --out /tmp/view.png   # see the hotspots
node tools/pack-scenario.mjs scenarios/my-adventure                         # one .zip to share
```

## Check and prove a scenario

### `validate-scenario.mjs`

```bash
node tools/validate-scenario.mjs scenarios/<id>/scenario.json [--views p] [--exclude p[,p]] [--showcase] [--strict]
```

Lints a scenario for mistakes that parse fine but break play.

- **Wiring:** duplicate keys, unknown ids, `use_item` without an item, missing or git-ignored files, sprite sheets whose picture isn't their declared frames (and blocks that disagree with the sheet's sidecar), off-screen pickups, masked hints, unused files.
- **Voices:** voices recorded for other words (`audio/voice/voices.json`), voiced lines cut off by the next one. An unused voice clip whose words are 75% like a line that is now silent is reported as that line reworded: revert the words, split the new words into their own line, or re-record.
- **Timing and style:** state changes inside chained delays, pixel-art games off their grid, deaths in a `metadata.audience: "young"` game.
- **The lint modules** in `lint/`, one check each (listed under [The validator's lint modules](#the-validators-lint-modules); tests `node --test tools/test/lint.test.mjs`). Among them: keys and effect/condition types the engine doesn't read (from `schema-keys.json`, built from types.ts by `node lint/schema-keys.mjs`), exits that answer different verbs, a fair hunt (a hiding spot or way out in every patrolled room, 6 s of warning, a danger hint, a first-catch grace), names used before the hero can know them (`metadata.lint.reveals`), poses off the hero's size or spot, speakers with no portrait in a game that shows portraits (`metadata.lint.no_portrait` for the hero), sprites not lit like their room (brighter than the painting behind them or the opposite colour cast, through the view's `sprite_filter`; `lint/sprite_light.py` reads the pictures), dialogue choices answered aloud before the hero says them in a voiced game (`lint/choice-voice.mjs`), stand spots that put the hero on a sprite, reaching from afar or with his back to us as he speaks (`lint/stand-spot.mjs`, the engine's `getApproach` ported from `walkable.ts`; `metadata.lint.stand_spot`; draw them with `preview-hotspots.mjs <scenario> <view> --stands`), an animated sprite a click hides with nothing to carry it off (`lint/vanish.mjs`; `metadata.lint.vanish`), a `delay_then` exactly as long as a `traverse` or `play_pose` beside it, which belongs in the pose's own `then` (`lint/delay-after-pose.mjs`), shadowed lines: an interaction an earlier one always beats (first match) or a hint a later one always beats (last match) (`lint/shadowed.mjs`), and walk slide (`lint/walk-slide.mjs`: a walk set whose footfall `walk_speed × (columns/2) / frame_rate` is more than 25% off the drawn stride, from the set's `walk_stride` or `stride_px` in `sprites/hero.json` / `sprites/standin/hero.json`, naming the `frame_rate` that fits; and a walk set with an odd number of columns).
- **Scope:** `--exclude` leaves views starting with a prefix out of every scoped check (the lints, the showcase bar, the loudness pass, the checklist, the item coverage). Items granted and flags set anywhere in the file still count for the scoped "never granted" and "never set" checks, so `--exclude` never makes a grant in a left-out view look missing.
- **`--showcase`** adds the showcase bar as warnings: fallbacks, sounds, music, moving things and lights per room, the card, a voiced win, voiced payoffs, and a line that says the room changed with nothing in the picture to show it (`lint/words-picture.mjs`: change phrases such as "goes dark", "swings open", "glows brighter", "is now empty", not bare words; a Look or entry line gated on a flag nothing in the room's picture reads, or an action whose own line says the thing changes while it draws nothing). It runs `check-pixel-art.py` and `advkit/audio.py --check`, whose failures are errors (`--no-media` skips them). It prints the Showcase Recipe as a checklist (pass, fail, or to check by eye: `lint/showcase-checklist.mjs`) and the item coverage (`lint/item-coverage.mjs`: per item, the things in the rooms where it can be held that answer it only with the generic fallback; coverage %, the least-covered items; a warning under 70% in a one-room game, and for every pair in `metadata.lint.item_affinity` with no `use_item`; pairs no player can try are left out, proved conservatively: an item spent before a room opens is never held there, `--all-rooms` keeps them). The coverage runs on its own too: `node tools/lint/item-coverage.mjs <scenario.json> [--views p] [--exclude p] [--all] [--json]`.

### `softlock-search.mjs`

```bash
node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win
```

Explores every reachable game state with the real engine and reports soft-locks (states the game can no longer be won from, with the move that caused them), deaths and the shortest win. Tests: `node --test tools/test/softlock-search*.test.mjs`.

- **Where to start and stop:** `--from-dev-skip` starts from a `setting.dev_skip` shortcut; `--goal skip:N` is a shortcut's state.
- **Big games:** `--milestones` proves the game segment by segment from the shortcuts in one command (one table, exit 1 on a soft-lock or an unreachable goal; `--order`, `--jobs`).
- **Hints:** `--hint-trail [file]` prints the hint the engine shows before each step of the shortest win and warns on off-route, stale and missing hints.
- **Exact reductions, on by default** (each gives the same answers and shortest win with fewer states or less time):
  - First-time flags (warnings, first lines) are folded (`--no-fold`).
  - Open dialogues and keypads are inlined, not kept as states (`--no-inline`).
  - Retired variables are fixed to one value: a flag, object state or item whose every read that counts sits behind a guard that can't come back, or that comes back only after a move sets it again (`--no-retire`).
  - Partial-order reduction: a move that commutes with the move that reached the state is not run again (the engine's reads and writes are recorded). The output is the same line for line, with about half the moves skipped and a quarter less time (`--no-por` turns it off, `--check-por` runs the skipped moves too as a self-test).
  - Events are part of the state, but only the bit the engine reads: "fired" for a one_shot event, "trigger held" for a repeatable one (`--keep-event-bits` keeps both, to cross-check).
  - A cycling clock (`time`, `sched`) is never merged: no reduction that keeps the shortest win exact can.
- **A proof bigger than one run** (agent guide → A proof bigger than one run):
  - `--milestones --cache <file>` skips a segment whose logic fingerprint (the scenario without words, voices, art, positions and sounds, plus the engine as it runs, a minified bundle, so comments and types don't count, and the tool's source), start and goal match a past exhaustive pass (`cached (proved <date>)`; a miss says what changed). Each segment is saved to the file as soon as it passes (an atomic rewrite), so a run killed part way (a container restart) keeps the segments it finished.
  - `--time-budget <s>` stops a search cleanly with a partial report and its stats in `--summary-json` (`--milestones` exits 3 when a segment ran out of time; resuming is not supported).
  - `--profile` lists the variables with the most distinct values and the pairs that multiply most; `--compare <old summary.json>` says which grew. Name it before raising `--max`.
- **Deaths:** "deaths reachable" lists the deaths on the way to the goal; a death whose moves change nothing the goal needs (the second try at a warned danger, its "warned" flag read by nothing else) is outside the search, and a line under the list counts those moves. `--all-deaths` searches them too (every interaction that can end the game counts as relevant: more states, the same soft-lock and win answers). Use it to list a game's deaths for its card or review.
- **Writing helpers:** `--goal <g> --emit-skip <label>` prints a `setting.dev_skip` entry from the values every route holds when the goal is first met (route-specific ones left out, listed); `--emit-route <file>` writes the shortest route as `tools/playthrough` route.json steps.

### `preview-hotspots.mjs`

```bash
node tools/preview-hotspots.mjs scenarios/<id>/scenario.json <view_id> --check --mask <png> --clean --ghosts --out /tmp/view.png
```

Draws a view (or a raw new painting, `--image`) at 960x540 with every hotspot, sprite anchor, floor and character footprint on it (`--grid`, `--floor`, `--ghosts`, `--clean`).

- `--mask <floor mask>` tints the mask; `--floors <floors.json>` draws a sidecar floor instead of the view's.
- `--check` proves the floor by numbers and exits 1, listing every failing spot: with `--mask`, where the floor is not 10 units (`--inset`) inside the painted floor; always, a start spot, `walk_to` or `set_view` "at" off the floor. It also notes where the floor reaches under a big object's base.
- `--pose id[,id]` draws each pose sprite's first frame beside a ghost of the hero at the spot he plays it from, and prints both heights.
- `--stands` draws a ghost of the hero at every Hand/use stand spot, facing the way he will, with a line to the thing, red where the stand-spot lint flags it, and prints a STAND line per spot.

### The smaller checks

| Tool | What it does | Usual command |
| --- | --- | --- |
| `puzzle-graph.mjs` | The main puzzle chain, back from the win, as a Mermaid chart (`--all` for every step) | `node tools/puzzle-graph.mjs scenarios/<id>/scenario.json --out puzzle-graph.md` |
| `check-pixel-art.py` | Pixel-art games: proves every background and sprite sheet is drawn in whole, flat game pixels with an on-grid scale and no soft edges (exit 1 if not); headless screenshots hide GPU blur, this doesn't | `python3 tools/check-pixel-art.py scenarios/<id>/scenario.json` |
| `review-check.mjs` | Did a panel round's promised word fixes reach the build? Every agent row's quoted cut (`Cut 'X'`) must be gone from scenario.json and every quoted rewrite target (`'old' → "new"`, four words or more) must be in it; prose fixes are not guessed at. Test: `node --test tools/test/review-check.test.mjs` | `node tools/review-check.mjs reviews/<id>/round-N.json [scenario.json] [--strict]` |
| `check-docs.mjs` | Docs drift lint: retired facts (the old pixel-art room size and scale, the old panel size, the old bed loudness, delays timed from clip lengths...) must not come back into the guides; whoever retires a fact adds a row. It also keeps the schema docs in step with `schema-keys.json` (types.ts): every effect has a row in SCENARIO_SCHEMA and ADVENTURE_BUILDER, the builder's row names every field the schema's row does, and every view, object and sprite key is described; the Build page's numbers are counted from its capability map; and every github.com repository the Build page, README and CONTRIBUTING send people to is the one `client/package.json`'s `repository` names; and every agent-guide section the Build page's agent prompt names (Ground Rules, Fast path, The Showcase Recipe, …) is still a heading in SKILL.md; and every view or object id a scenario's FEATURES.md row names is in the module its "Built by" column names (or the generator, read with the parts folder a driver like Blackmarsh's runs), by id or picture file name; and no studio, game series or console (Sierra, LucasArts, King's Quest, SNES…) is named in the README or any scenario's card words (`metadata`). Test: `node --test tools/test/check-docs.test.mjs` | `node tools/check-docs.mjs` |
| `arrival-spots.mjs` | Fills `set_view.at` for every door into a walking view, so the hero arrives by the door that leads back | `node tools/arrival-spots.mjs scenarios/<id>/scenario.json --write` |

## The validator's lint modules

`tools/lint/index.mjs` runs them; each exports `check(scenario, ctx)` → warnings (helpers in `util.mjs`). Tests: `node --test tools/test/lint.test.mjs` (and `item-coverage`, `showcase-checklist`, `walk-slide` have their own suites in `tools/test/`).

| Module | Warns on |
| --- | --- |
| `unknown-keys.mjs` | Keys, effect types and condition types the engine doesn't read (from `schema-keys.json`, rebuilt by `schema-keys.mjs` after `types.ts` changes) |
| `exit-verbs.mjs` | Exits that answer different verbs from most exits |
| `fair-hunt.mjs` | A patrol without a hiding spot or way out in a room it sweeps, under 6 s of warning, no danger hint, no first-catch grace |
| `reveals.mjs` | Names used before the hero can know them (opt-in `metadata.lint.reveals`) |
| `pose-fit.mjs` | `play_pose` sprites off the hero's size or spot, and the legacy pose chain too (a `start_hiding` whose `object` is a sprite, or a `start_hiding` then the `show_object` of a sprite; its last pose held to the `start_hiding`'s `at`) (`metadata.lint.pose_fit` accepts one) |
| `speaker-portraits.mjs` | Speakers with no portrait in a game that shows portraits (`metadata.lint.no_portrait`) |
| `face-size.mjs` | A face sprite under about 24 units whose character speaks without a portrait |
| `characters.mjs` | A character described against what the game shows (opt-in `metadata.lint.characters`) |
| `picture-facts.mjs` | Opt-in `metadata.lint.picture_facts`: each clue picture (an object's box in its room, an item's icon, a file) cropped beside what the words say it shows, under `--showcase`, to `playthrough-out/picture-facts/<id>/index.md`; a by-eye row in the Showcase checklist |
| `sprite-light.mjs` + `sprite_light.py` | Sprites brighter than the painting behind them or in the opposite colour cast (`sprite_filter`) |
| `choice-voice.mjs` | Dialogue choices answered aloud while the hero's own words stay silent, in a voiced game |
| `roaming-talk.mjs` | A `sequence` whose later beats hold talk but that has no `in_view`, so it follows him into the next room |
| `look-range.mjs` | Once a scenario uses `look_range`: small details with none, big things that inherit one |
| `stand-spot.mjs` | Hand/use stand spots on any sprite that can show in the room (also one shown later or where a `move_object` leaves it), too far away, or facing up for his first line; opt-in `metadata.lint.stand_spot_hides`: in front of a person or changing sprite farther back (`metadata.lint.stand_spot`) |
| `vanish.mjs` | An animated sprite a click hides with nothing to carry it off (`metadata.lint.vanish`) |
| `delay-after-pose.mjs` | A `delay_then` as long as a pose beside it (a `traverse`, `play_pose`, `start_hiding` steps, a legacy pose's sheet, a one-shot `play_animation`'s frames), one beside a `play_pose`/`traverse` that shows, hides, gives or scores (`deed timed beside a pose`), and a sound timed by hand into a sheet |
| `read-foley.mjs` | Read-out foley: a voiced narration line (no speaker, no quote, at most six words, no first person) beside a `play_sound` that only names that sound ("The door bangs." over the slot clank); drop the line and its clip and let the sound, or a beat's wait, carry it |
| `shadowed.mjs` | A line no player can get: an interaction an earlier one with the same verb (and item) always beats, its conditions a superset of the earlier one's (first match wins), or a hint a later one always beats (last match wins); `all_of` opened, `any_of` and negations compared whole, so it never warns on a line that can play. `advkit.scenario.answers_like(own, copied)` leaves such copies out |
| `reworded.mjs` | Not a check of its own: pairs each unused `audio/voice/` clip with the unvoiced line it was recorded for (difflib ratio ≥ 0.75, ported exactly) so the validator says "reworded: … is now …" instead of two unrelated warnings; `advkit/voice.py --report` does the same |
| `walk-slide.mjs` | A walk set whose footfall is more than 25% off the drawn stride, or with an odd number of columns |
| `repetition.mjs` | Narration tics: a run of 6+ words in 3+ different lines of one speaker (the hero, each other speaker, the end cards; a line reused word for word counts once; a template's pieces reported once), and a sentence-opening word, not a pronoun, contraction or name, that opens sentences in 2%+ (10+) of a speaker's lines ("Nobody …"). A third pass, its own class (`repeated sentence`): a whole sentence of 5+ words said word for word by two different things (objects, items, events) of one speaker ("I need it for the door." answering two clicks); one thing's own variants, and two lines where one is the other with more said or that share three quarters of their words (a room's day and night versions), count once. Settings and kept-on-purpose phrases in `metadata.lint.repetition` (`words`, `min_lines`, `opener_share`, `opener_min`, `sentence_words`, `sentence_lines`, `allow`) |
| `reactions.mjs` | Reactions the picture never shows: a Talk, Hand or use line that says the thing reacts, moves or makes a sound ("She nods", "It flickers", "It creaks", "closes her eyes"; not negated, conditional, quoted or the hero's own), when nothing in that interaction draws or plays anything (no pose, animation, state, show/hide, move, sound, visual cue or cut away). Show it or say it without the reaction; `metadata.lint.reactions` accepts an object (`{ "<object id>": "why" }`) |
| `tags.mjs` | `metadata.tags`: more than 10, one over 24 characters (not counting a `theme:`/`feature:`/`style:` prefix), a duplicate, an unknown family, a non-string |
| `item-icon-path.mjs` | An item whose `icon` is a file path (a picture belongs in `icon_file`) |
| `passwords.mjs` | `setting.passwords`: errors for codes that can't be typed or matched, duplicates, a `from_dev_skip` naming no shortcut; warnings for milestones with no passwords (not in a young-audience or under-20-minute game), a password never revealed, tester lines shown to players, a reveal in the middle of a staged moment (the effect that makes `reveal_when` true beside a `play_pose`, `traverse` or `sequence`) |
| `words-picture.mjs` | `--showcase`: a line that says the room changed with nothing in the picture showing it, or the hero's own deed on a thing ("I close his eyes", "I set it upright") in a Hand, use or Move that draws nothing (`metadata.lint.change_words`, `deed_words`, `words_picture`) |
| `presence.mjs` | Opt-in `metadata.lint.presence` (`{"Kroll": ["kroll_body"]}`): a line that sees a person there now ("Kroll, tapping his baton", "Kroll stands …") in a room where none of their objects is, or where all can be hidden and the line doesn't ask `object_visible`; `presence_ok` accepts an object |
| `widget-verb.mjs` | A Look or Talk answer that opens a puzzle widget (the panel covers the words just asked for); `metadata.lint.widget_verb` accepts one |
| `deed-before-pose.mjs` | An item given or a thing hidden in the same list as the pose that shows it happening (it lands before the pose plays); `metadata.lint.deed_before_pose` accepts one |
| `cctv-count.mjs` | A line that counts cameras or feeds against a `view.cctv` that shows another number |
| `day-words.mjs` | Opt-in (`metadata.lint.day_words`): in a day-loop game, a line with "today", "tonight", "Day one" … reachable with no condition (a catch-all, an ungated line) |
| `said-twice.mjs` | The same line twice on one way through an action (a beat, a pose's `then` or a branch repeating a line already said) |
| `near-miss.mjs` | Opt-in (`metadata.lint.near_miss`): two items a recipe invites the player to try together (chain siblings, look-alikes) with no `combinations` entry; runs alone too |
| `covered-hotspot.mjs` | A thing the player can't click: 80% or more of a plain hotspot's box under the box of an object drawn above it in the same view (a later plain box, a `nav_` box over a plain one, or a sprite that takes clicks), the one on top always there (never hidden, no `visible_when`/`visible_with`), the covered one able to show and with interactions of its own; a cover with the very same interactions is left alone. The owner couldn't post the letter in As Big as It Looks: the door was listed after the letterbox. Fix: list the small thing last. `metadata.lint.covered_hotspot` accepts one |
| `meter-empty-view.mjs` | A `set_view` anywhere in a meter's `on_empty` (it moves him to another room wherever he runs out, undoing his way; `metadata.lint.meter_set_view` accepts one) |
| `item-blurbs.mjs` | Item descriptions (shown on every select) that open with their own name or are under four words; `metadata.lint.item_blurbs` accepts one |
| `locale.mjs` | One spelling (opt-in, `metadata.lint.locale` `"en-GB"` or `"en-US"`): a word spelt the other side's way (colour/color, grey/gray, centre/center, about 85 one-meaning pairs in every form, -ed, -ing, -er, -ful, -less, in hyphenated compounds; doubled-l verbs, travelled/traveled; -ise verbs warned in en-US, -ize fine in en-GB) in any line, hint, name or description in scope |
| `item-coverage.mjs` | `--showcase`: things that answer an item only with the generic fallback; runs alone too |
| `showcase-checklist.mjs` | `--showcase`: the Showcase Recipe as a pass, fail or by-eye checklist (the hero's talk row passes, with the reason shown, on the builder's recorded decision: `metadata.lint.hero_talk` a string and `character.talk_facing: "camera"`) |

## Start, build and package

### `new-scenario.mjs`

```bash
node tools/new-scenario.mjs <id> --title "My Adventure" [--template showcase] [--audience all] [--prompt "…"] [--hero "…"] [--pronouns they]
```

Scaffolds `scenarios/<id>/` with a winnable one-room adventure, `design.md` and the manifest entry. The id is 2-48 lower-case letters, digits and single hyphens (the dev server's `POST /__editor/new-scenario` uses the same rule and takes `template: "showcase"` too). The plain template also writes a placeholder painting, `backgrounds/room.png` (the room's colours, a faint grid and "Replace me", made with ImageMagick), as the room and the card's cover. `--author` sets `metadata.author` (none by default: the card then says it was made with Adventure Engine); `--locale en-US|en-GB` (default en-US) sets `metadata.lint.locale`, the spelling the validator holds every line to. Both templates mark the game `metadata.status: "under_construction"` with a `status_note` ("Just started: one room, stand-in art."), so the Play grid lists it last with the badge; delete both when it is ready.

- `--template showcase` (or `--generated`) scaffolds a showcase generator, starting where Tilly ended rather than from scratch:
  - `build_scenario.py` on advkit (`LINE`, `THEN`, a score `check_score` proves, `check_views`, voices attached by text, stand-in sounds wired in);
  - `make.py` (art, audio, scenario, check, check --strict with the scripts-README check, prove, runbook, play, pack; `make.py showcase` runs the showcase bar and says how to film the one row that fails, `play` the footstep check);
  - `runbook.json` (the first ask: the room's painting), `voice_takes.json`, `pack.json`, and a route and tour (with expects) that validate and win `play.cjs`.
- Before any art exists, the showcase template passes every machine-checked row of `validate-scenario.mjs --showcase` except the cover video. It comes with a stand-in hero that walks, idles and talks and a stand-in room (`build_standins.py`, `advkit.sprites.standin_hero`), a floor from a mask (`build_floors.py`), idle life and lights (`build_idle_life.py`), a cover SPEC (`build_cover.py`), a voiced opening on `setting.wake`, voiced payoffs and win (`lines.py`, stand-in murmurs until the takes land), sounds, music and footsteps, a look range, the door walk-out and credits.
- Its runbook asks for the painting, the hero's idle, walk (with `advkit.refs.walk_guide`), talk and a pose (with `refs.true_size`), the item icon and the voice.
- `--audience young|all` (young: bigger subtitles, simple verbs), `--prompt` (the theme prompt, kept as `made_prompt`), `--hero` (the hero's description in every prompt), `--pronouns he|she|they` (the hero's pronouns in every prompt, stage note and comment the template writes; default they).

### The rest

| Tool | What it does | Usual command |
| --- | --- | --- |
| `advkit/` | The shared, tested Python build kit for scenario scripts: JSON helpers (with Tilly's showcase conventions and a day loop, `DayLoop`/`day_loop`), the sprite pipeline (talking mouths `blend_mouths`/`mouths_onto`, idle life `idle_loop(kind)`: `pulse`/`flicker`/`drip`/`motes`/`orbit`/`steam`/`glow`/`passing_shadow`), pixel-art grid reading (`pixgrid`; `same_grid` refuses a picture painted at another pixel size), run sheets (`sprites.run_sheet`), a stand-in hero drawn by code (`sprites.standin_hero`: idle, walk on the standard cycle, talk), the walk-cycle guide for a walk ask (`refs.walk_guide`, from `refs.gait`), sprite blocks sized from the picture (`scenario.sprite_file`) or read from the sheet's sidecar (`sprites.save_sheet` → `scenario.sheet`), floor masks from a painting and floors from a mask (`floors`), a password's state from a route replayed in the engine (`scenario.password_from_route`), voices (`voice`), covers drawn as played (`cover.room_as_played`, `collage`), the art and voice runbook (`runbook`); see `advkit/README.md`. Tests: `python3 -m pytest tools/advkit` | `from advkit.scenario import *` in `scenarios/<id>/scripts/build_scenario.py` |
| `advkit/runbook.py` | The art and voice runbook (the pictures and recordings a person has to make) from one declaration: every mask and true-size reference made fresh, done steps dropped, unvoiced and reworded lines (`voice.py --report`) gathered into one batch of takes with cues (a step's `speaker` narrows it to one character's lines); `--coverage` lists every item icon, `play_pose` sprite, speaker with silent lines and room painting still on a stand-in that no step asks for (`--strict`: exit 1; run by a showcase's `make.py check`); `RUNBOOK.md`, a self-contained HTML page (pictures inline in attach order, one Copy-ready prompt per step) and dashboard cards | `python3 tools/advkit/runbook.py scripts/runbook.json --md RUNBOOK.md --html out.html --cards cards.json` (a showcase's `make.py runbook`) |
| `advkit/imagegen.py` | Make or edit a picture with a Gemini image model (Nano Banana) from one prompt and the reference pictures in order; the key is a network secret the session's proxy adds (header `x-goog-api-key`), or `GEMINI_API_KEY` outside a cloud session; every call logged with its cost to `imagegen-log.jsonl` beside the output; `--budget` (or `ADVKIT_IMAGE_BUDGET_USD`) refuses a call that would take the scenario over it, `spent` totals it; never retries (each call is billed; agent guide → Making the Pictures Yourself) | `python3 tools/advkit/imagegen.py models`, `python3 tools/advkit/imagegen.py make "prompt" out.png --ref a.png --aspect 16:9 [--dry-run]` |
| `pack-scenario.mjs` | Packs a scenario into an adventure package (`packages/<id>.zip`): scenario.json, every file it uses, design.md and credits; validator-gated, PNG copies shrunk without changing a pixel, size budget; `--compact-audio` re-encodes voice clips (`audio/voice/`) to mono 48 kbps (`--voice-kbps N` sets the rate) and music above 128 kbps to 128 kbps, effects left alone. A scenario keeps its packing options in `<scenario>/pack.json` (`{"args": ["--compact-audio", ...]}`, added after the command line's, which win; never packed); `--no-pack-json` ignores it | `node tools/pack-scenario.mjs scenarios/<id>` |
| `publish-workshop.mjs` | Publishes an adventure to the Steam Workshop, refusing unless the validator passes `--strict`, the soft-lock search proves the win (`--milestones` with `scripts/proof_cache.json` for a game with `dev_skip`), it packs, and the staged folder passes the desktop app's check on subscribed items (`desktop/workshop.cjs` `checkFolder`). Uploads only the unzipped package plus `proof.json` through steamworks.js (Steam running); a new item is private; `<scenario>/workshop.json` keeps its id for updates; `--dry-run` prints everything without Steam; `--visibility`, `--change-note`, `--item`, `--app-id` | `node tools/publish-workshop.mjs scenarios/<id> --dry-run` |
| `optimize-png.py` | The PNG shrinker `pack-scenario.mjs` runs on the packed copies (never on the repo's files) | run by `pack-scenario.mjs` |
| `scenario-files.mjs` | Library: which files a scenario references or leaves unused (shared by the packer and the validator) | imported, not run |
| `check-package-in-browser.cjs` | Opens a package in the running app like a player and checks it plays from the package alone | `node tools/check-package-in-browser.cjs packages/<id>.zip [--drop]` |
| `check-talk-overlay-in-browser.cjs` | Opens a package and checks a `talk_overlay` mouth patch follows a voiced line | `node tools/check-talk-overlay-in-browser.cjs packages/<id>.zip` |
| `playthrough/` | The shared review harness: plays a scenario's winning route with a screenshot per step, photographs every room in every state, lists every sound and line, writes the walkthrough; see `playthrough/README.md` | `node tools/playthrough/play.cjs <id> /tmp/play` |
| `playthrough/route-check.mjs` | The winning route without a browser: replays `scripts/playthrough/route.json` through the real engine in Node (bundled as the soft-lock search bundles it; delays at once, patrols off), in about a second. Fails at the first step a player couldn't take (the object not shown in the room, the item not held, no interaction answering a verb other than Look, a dialogue left open, a choice not offered: matched like `play.cjs`, exact label, id, prefix, the one label containing it) and when the route doesn't end in a win (or, for a route that proves a part of a game, at its closing `reach` step: the room and conditions hold; The Harvest's first floor, wake-up to the vent); prints the room, what is shown, what he holds and the open dialogue's choices. Warns on a win short of `setting.max_score`; `--voice-json <file>` writes every line said on the route with its voice (the showcase checklist's route row). Run in CI and a showcase's `make.py check`. Tests: `node --test tools/test/route-check.test.mjs` | `node tools/playthrough/route-check.mjs <id \| folder \| scenario.json> [route.json] [--verbose] [--voice-json <file>]` |
| `playthrough/menu.cjs` | The menu and splash in a browser: the reveal in order (the prompt invisible until the line has typed), doors, keyboard focus (never behind an open page), Build tabs, prompt copy and full view, numbers in step, the guide reader on desktop and phone, the title theme, no console errors, no sideways scroll at 390 and 360 wide; exit 1 on a failure | `node tools/playthrough/menu.cjs [out-dir]` |
| `playthrough/footsteps.cjs` | Do the footsteps land with the feet? Walks the hero across a room at full screen, logs every step sound against the walk frame painted with it, and fails if one lands off frame 0 or `columns/2`; reports the footfall against the hero's drawn height and saves pictures of the plant frames (agent guide, "Walking: the standard method") | `node tools/playthrough/footsteps.cjs <id> [view] [out-dir]` |

## Art

| Tool | What it does | Usual command |
| --- | --- | --- |
| `process-chromakey-sprite.mjs` | Keys a pure-blue (#0000FF) sprite strip, despills the edges and trims each frame | `node tools/process-chromakey-sprite.mjs in.png --cols N --padding 0 --threshold 110` |
| `splice-sprites.mjs` | Splits a sprite sheet into frames, or prints a `character` config for it | `node tools/splice-sprites.mjs sheet.png --cols N --rows N --fw W --fh H [--config]` |
| `cover-video.mjs` | The card's hover loop (`metadata.cover_video`): films the room of a scenario's cover (its `scripts/build_cover.py` SPEC) live in the running game under a fake clock, cuts each frame like the still, loops it seamlessly and writes `covers/cover_live.mp4` + `.webm`, muted (a card cover at its own width, else 960 px). Needs the dev server, Playwright, ffmpeg | `node tools/cover-video.mjs scenarios/<id> [--seconds 6]` |
| `make-build-clips.mjs` | The Build page's "See it in action" gallery: one tile per capability a builder can use, from all the adventures in `scenarios/manifest.json`. A tile is a clip filmed live (the moment's state set through the engine's effects, clicked as a player does, a fake clock stepped frame by frame; `.webm`/`.mp4` and a `.webp` poster), a still (`.webp`), or a diagram the menu draws (`BuildDemos.tsx`) from data the tool reads from the scenario. Every tile carries its one line, game and room, the JSON that makes it (read from that scenario.json now) and its SCENARIO_SCHEMA heading; all go into `client/public/menu/clips/index.json`, which `BuildClips.tsx` and `BuildMatrix.tsx` read. `--index` rewrites the index without a browser; `--check` exits 1 on a snippet gone from its scenario, a heading the reader doesn't anchor (h1-h3), a missing or unused file, a stale index or more than 12 MB. Needs the dev server, Playwright and ffmpeg (filming only) | `node tools/make-build-clips.mjs [--only key[,key]] [--fps 15] [--width 480] [--base http://localhost:5173] [--keep <dir>] \| --index \| --check` |

See [docs/ART_GUIDE.md](../docs/ART_GUIDE.md) for prompts, sizing and placement.

## Sound and voices

| Tool | What it does | Usual command |
| --- | --- | --- |
| `chiptune.py` | Renders a song written as JSON with AdLib-style FM voices to a seamlessly looping MP3 at an exact loudness | `python3 tools/chiptune.py song.json out.mp3` |
| `sfx.py` | Stand-in effects and room beds from code (clanks, slams, drips, wind, stings, footsteps), placing real recordings and mastering | `from advkit import sfx` (or import `tools/sfx.py`) |
| `make-menu-music.py` | The menu's title theme from the project owner's recording (`client/public/menu/source/invitation_to_adventure.mp3`): its own fade-out (a 2 s tail fade) and 2.5 s of silence so `<audio loop>` restarts cleanly; the first take is kept as `invitation_to_adventure_v1.mp3`, mastered to -20 LUFS stereo (played at 0.28: heard about -31, under the UI sounds) into `client/public/menu/music/` | `python3 tools/make-menu-music.py` |
| `make-menu-sfx.py` | The menu's UI sounds from code (hover tick, select, door open, back, the splash's begin), mastered like effects (-18 LUFS, the hover -24), into `client/public/menu/sfx/` for `client/src/uiSound.ts` | `python3 tools/make-menu-sfx.py` |
| `make-readme-hero.py` | README.md's first picture: one scene from each showcase (The Harvest's Specimen Archive, Tilly's attic, Blackmarsh's chow hall) drawn from the games with `advkit.cover.room_as_played` and cut on a slant with `advkit.cover.collage`, like the card covers, into `docs/images/readme-hero.webp`; re-run when one of those rooms changes | `python3 tools/make-readme-hero.py` |
| `make-readme-panel.py` | README.md's review-panel chart: each showcase's average score by round, the spread from the lowest persona to the highest and the bar of 9, read from `reviews/<id>/round-*.json`, with the seven panelists, into `docs/images/readme-panel.svg` (follows GitHub's light or dark theme); re-run after a panel round | `python3 tools/make-readme-panel.py` |
| `advkit/audio.py` | Mastering to an exact loudness (measure, gain, limiter, measure again until it lands) and the project's loudness table: `--check` measures every sound a scenario plays, as heard, against it (exit 1 when one is off). Roles: a `radio`-style line is a radio line, `comms` is the hero on his own radio (a voice) unless another `speaker` says it, cutscene lines by their style; clips under 1.2 s are also measured looped (a 0.4 s squelch is not -70). `--views`/`--exclude` keep it to the rooms in scope (their objects, the patrols and events tied to them, the meters, cycles, widgets and pursuers they name, and only the `setting.sounds` the player plays itself or they name); the validator passes its scope on | `python3 tools/advkit/audio.py --check scenarios/<id>/scenario.json [--views p] [--exclude p[,p]]` |
| `advkit/walk.py` | A walking hero's numbers, pace first: `numbers(drawn_footfall_units, columns=4, seconds_across=9.0)` gives `walk_speed`, `frame_rate` (at most about 3.35 steps a second) and the planted foot's slide; `measure(frames)` reads a keyed side row (per frame: the planted sole's x and move, the swinging foot's lift) and `footfall()` the drawn footfall in game units | `from advkit import walk; walk.numbers(19.8)` (agent guide → Walking: the standard method) |
| `advkit/voice.py` | **The voice route the showcases use.** Record one take per line through the ElevenLabs connector, list the takes in a takes file, and install them: trimmed, mastered to -16 LUFS, `audio/voice/voices.json` (exact text → clip). In the generator: `voice.attach` (by exact text, so a reworded line goes unvoiced), `voice.talk` (lines that wait for each other; `voice.chain_all` the same over a whole generated file, Blackmarsh's talks), `voice.report` (what lost its voice; an unused clip paired with the line reworded since, `rewordings`), `voice.coverage` (voiced/total per room, from the lines' own `voice` fields, so it works without a `voices.json`: The Harvest attaches clips with `VO()`). See `advkit/README.md` → Voices | `python3 tools/advkit/voice.py scripts/voice_takes.json`; `python3 tools/advkit/voice.py --report scenario.json [--views p] [--exclude p[,p]] [--payoff]` (scoped: the summary and the per-room table cover the views in scope, their objects, hints, entry lines and the events said in them; `--payoff` lists the unvoiced lines said as the player scores, dies, wins or opens a phase, the batch to hand the owner first) |
| `generate-voiceover.mjs` | The older route: batch text-to-speech through the ElevenLabs API with an API key (`ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`). Prefer the connector and `advkit.voice` | `node tools/generate-voiceover.mjs scenarios/<id> --dry-run` |
| `generate-intro-speech.mjs` | Voices unvoiced `setting.intro_scenes` lines with ElevenLabs (API key) and writes the paths back | `node tools/generate-intro-speech.mjs scenarios/<id> --voice <voice_id> --dry-run` |

The agent guide, `.claude/skills/scenario-builder/SKILL.md` → Sound and Voices, describes the method. Blackmarsh's
`scripts/install_voice.py` (multi-part lines and the pipe effect) and The Harvest's installers predate
`advkit.voice`; Blackmarsh's masters through `advkit.voice.level` (re-measured until within ±0.5 LU).

## Examples in the showcases

Blackmarsh's day loop is declared once on `advkit.scenario.DayLoop` (`DAY` in `scenarios/blackmarsh/scripts/build_scenario.py`): the
`MORNING`…`SHOWER_DAY` conditions are `DAY.when(...)`, `WAKE` is `DAY.sleep(...)` (`wake_order=("time", "daily",
"rotate")` keeps its effect order), `TO_EVENING` and `LIGHTS_OUT` start with `DAY.to(...)`, the initial flags come from
`DAY.flags()` and the status chip's day plan from `DAY.status_entries(...)`, and `scenario.json` is byte-identical
(`make.py check --strict`). The bunk stays Blackmarsh's own (a dialogue with a choice, the forced shower day, the
dummy); a simpler game takes `DayLoop.bunk()` or all of it from `day_loop()` (advkit/README.md → A day loop).
