# Adventure Builder Skill

> Build a complete, plug-and-play adventure package for the Adventure Engine.
> This skill teaches you everything needed to create background images, sprite sheets, JSON adventure definitions, and all supporting assets from scratch.

**Your first ten minutes:** handed a theme to build on your own, start with the [Dark Factory](#dark-factory-from-one-line-to-a-94-game-with-no-human) (the bars, the phases and their gates, the review loop and its copy-ready templates). Then read the [First-Try Checklist](#first-try-checklist-what-every-panel-has-caught) (its [At a glance](#at-a-glance-the-classes-every-panel-finds) list first: every class of mistake the panels have found), [Ground Rules](#ground-rules-read-these-first), the [Fast path](#fast-path-a-playable-one-room-adventure-in-minutes) and [The Showcase Recipe](#the-showcase-recipe-from-one-prompt-to-a-finished-charming-room); scaffold with `node tools/new-adventure.mjs <id> --title "…" --template showcase` and run `python3 adventures/<id>/scripts/make.py check showcase` ([Build order for a showcase](#build-order-for-a-showcase-each-step-its-section-and-the-check-that-proves-it)); then [Writing the Words](#writing-the-words), [The Art List](#the-art-list-ask-for-everything-up-front) and [The Review Panel](#the-review-panel-six-reviewers-three-panels).

---

## Dark Factory: from one line to a 9.4+ game with no human

The job: a builder hands you a one-line theme ("a haunted lighthouse in 1890s Maine") and says "run it on your own". You write a concept doc and wait for their approval (Phase 0, the one stop); then you build the adventure **and iterate it in isolation** until independent reviewers rate it like our best games, before any person plays it. The first time a person plays it, it must be remarkably functional and beautiful: the bar is **Follow the Water** and **The Light at Halfmoon Ledge**. That is the foundation arriving ready for the builder's taste, not a replacement for it: their rounds of play still follow, and they go on taste, not on bugs.

Everything here is what the shipped games learnt on their way to where they stand (December 2026, `docs/HISTORY.md`, `reviews/<id>/`; the honest numbers are under [Calibration](#calibration-what-the-bars-mean-from-the-saved-reviews)). Follow it in order; don't skip a gate.

**Required reading, in this order, before Phase 1:** this section to the hand-off; the [First-Try Checklist](#first-try-checklist-what-every-panel-has-caught)'s [At a glance](#at-a-glance-the-classes-every-panel-finds); [Ground Rules](#ground-rules-read-these-first); [The Showcase Recipe](#the-showcase-recipe-from-one-prompt-to-a-finished-charming-room) (its Opening Cinematic and card); `docs/ART_GUIDE.md` → The House Style; [Sound and Voices](#sound-and-voices); then Halfmoon Ledge's `design.md`, `scripts/build_adventure.py` and `scripts/README.md`. The rest of this guide (the finds, the build-script lessons, the reference sections) is for looking things up when a step names it.

**Builder or maintainer?** A builder (you, making one adventure) owns `adventures/<id>/` and nothing else: the game's record of rounds goes in its `design.md` → Rounds, its lessons in the hand-off report, its narrator lines in its own `scripts/lines.py` and runbook. The engine's maintainers own the rest: `docs/HISTORY.md`, `docs/voice/narrator_batch.json`, `adventures/manifest.json` (the Play page's built-in five), this guide and its checklist. Where a step below says to write to one of those, a builder puts it in the hand-off instead.

### The bars (all on one commit, all from reviewers who did none of the work)

| Gate | Who | Bar |
| --- | --- | --- |
| Whole game | six reviewers: Critic, Player, Designer, Director and Builder on shared material, plus the Polish Lead's own whole-game pass | average **≥ 9.4**, nobody under 9.0, all six ready |
| Polish | the Polish Lead alone, every frame of every room at 100% and 200% | **≥ 9.5**, ready |
| First room | the six again, judging only the opening and the first room as a new player meets them | average **≥ 9.0**, nobody under 9.0 |
| Machines | the tools | `make.py check showcase prove --strict` clean (validator 0 errors, every checklist row passing, the soft-lock proof exhaustive with 0 soft-locked), `route-check.mjs` and `play.cjs --mouse` win, `tour.cjs` 0 page errors, `intro.cjs` passes, `items-cover.cjs` 0 errors, `audio.py --check` 0 clips off the table, `check-pixel-art.py` clean |

### Calibration: what the bars mean, from the saved reviews

Every number here is in a file you can open; none is rounded up. The newest polish pass and first-room round for each of the four models are saved in `reviews/<id>/polish/round-<N>.json` and `reviews/<id>/first-room/round-<N>.json`; the whole-game rounds are `reviews/<id>/round-<N>.json` (`latest.json` the newest).

| Game | Whole game (latest) | Polish (newest pass) | First room (newest round) |
| --- | --- | --- | --- |
| Follow the Water | round 29: 9.47, five reviewers, red (Director 9.4 and Builder 9.45 not ready) | round 10: **9.6**, ready | round 2: **9.12**, all six ready (Polish 9.0) |
| The Light at Halfmoon Ledge | round 25: 9.42, red (its polish pass held apart at 9.3) | round 9: **9.6**, ready | round 2: 9.15, red (Polish 8.9) |
| The Wreck of the Marguerite | round 20: 9.49, red | round 13: **9.6**, ready | round 8: 8.93, red (Director 8.8, Polish 8.7) |
| Blackmarsh | round 31: 9.45, red (Builder 9.35) | round 12: **9.62**, ready | round 4 (the confirmation after round 3): **9.18**, all six ready |

So: every model has cleared the polish bar (≥ 9.5); two have cleared the first-room bar (≥ 9.0, all ready); all four average 9.42-9.49 on the whole game, but none has had all six reviewers ready at once on one commit. **The full three-bar green has not been reached by any shipped game yet**: a factory game that reaches it is better than our best, which is the point. Expect to need more rounds than the models' newest ones show; they took 9 to 31.

Reference moments for each band, quoted from those files (judge your game against these, not against a feeling):

- **9.5-9.6 (polish, ready)**: "every one is fixed. The lightning is now a stepped wash over the sky and the window glass, not a disc ... play.cjs --mouse wins (53 steps, 0 errors), the 67-stop tour has 0 page or step errors, intro.cjs passes everything (26.0 s)" (Halfmoon, polish round 9, 9.6). "The saw is drawn into his fist and runs up into the grille's lower-left bolt with a visible stroke ... the 120 s cell loop's seam is level" (Blackmarsh, polish round 12, 9.62). "Afloat hoses now bow from the helmet and turn on the boards with rounded corners ... play.cjs --mouse wins in 103 steps with 0 route and 0 page errors" (the Marguerite, polish round 13, 9.6). A 9.6 still lists small items; it means nothing a player would screenshot and mock.
- **9.1-9.3 (ready)**: "Clear first foothold (wet matches + hot stove, hinted twice in a nudge-then-answer pair), every verb on every thing answers in character" (Halfmoon first room, Player, 9.3). "Every object earns its place: the tin's hand prints set up the capuchin, the ring sets up the tinder hunt" (Follow the Water first room, Designer, 9.2). "Lovely first screen, real voice everywhere ...; the one recycled lighter line and a contradicting hint are what a skeptic would clip" (Follow the Water first room, Critic, 9.1).
- **9.0 (ready, at the line)**: "Clean pixels at 200% ..., no page errors at three sizes; small UI overlaps and touch wording hold it at 9" (Follow the Water first room, Polish, 9.0).
- **8.7-8.9 (not ready)**: "the very first hover on the hero names the wrong thing, a visible miss in every session" (Halfmoon first room, Polish, 8.9: one bug everyone meets costs the round). "Day deck and reef are strong compositions; the dusk deck and the opening's first shot let it down" (the Marguerite first room, Director, 8.8). "Clean pixels and good captions at all three sizes; a handful of 200% blemishes remain" (the Marguerite first room, Polish, 8.7).
- **Below 8**: a first build before the house style and the checklist: Wren and the Frozen Flame's first round averaged 7.32 (`reviews/wren-and-the-frozen-flame/latest.json`).

### The models: open them before you design

| Model | Why you open it |
| --- | --- |
| `adventures/halfmoon-ledge/` | Four screens, one voice, a tight chain on screen, five warned deaths, a 24 s opening: the size to aim for on a first factory run |
| `adventures/follow-the-water/` | Fifteen screens, meters, people, creatures in every room, food, thirteen staged deaths: the living world at its richest |
| `adventures/wreck-of-the-marguerite/` | Nineteen rooms, two ways of moving (walking and afloat), a tether, a cast of five |
| `adventures/blackmarsh/` | A day loop, a forced schedule, a milestone proof |
| `adventures/tilly-and-the-attic-door/` | Only for a game for young children (no deaths, simple verbs) |

For each: `design.md`, `scripts/build_adventure.py` (or `parts/`), `scripts/playthrough/route.json` and `tour.json`, `reviews/<id>/latest.json`, and its newest `docs/HISTORY.md` entries. Every fix in the history is a mistake a first build made; the [First-Try Checklist](#first-try-checklist-what-every-panel-has-caught) has them as rules. Other folders (As Big as It Looks, the Millpond, Wren, and The Harvest, abandoned Dec 27 2026 and kept only as a record) are not models.

### Phase 0: the concept doc, then the human's approval (a hard gate)

**Owner, Dec 27 2026: "before we introduce ANY new adventures, i want a full doc explaining the idea/art/etc behind it and approve first".** Before any build work and before any paid generation, write the concept doc (template below) and stop. Nothing else starts (no scaffold, no picture, no voice, no menu entry) until the human has said, in their own words, that it is approved. Their changes go into the doc and it goes back for approval again. Once it is approved, the rest is autonomous until the hand-off.

Ask what you need for the doc in one message first (accept "you pick" for any of it), and write the answers into the doc:
- the theme in one line, the audience (`all`, the default: real danger; or `young`), the size (default: four to six screens, 20-40 minutes), the hero and their pronouns, the spelling (`en-US`/`en-GB`);
- **the caps**: picture dollars (Gemini), voice credits and music credits (ElevenLabs). The concept doc's cost estimate is what you ask for; once it is approved it is the budget, the full voicing and the score included, and you spend within it without asking again (`scripts/caps.json`; `make.py pictures` and `make.py voices` stop at it). The one case where you still ask: any spend that would go over a cap;
- **casting**: may you pick the voices from the doc's candidates (clear diction, a casting page left for them to overrule), or do they want to pick before the batch?

Show the doc as a readable page (an artifact or a doc where your tools have one; else `adventures/<id>/CONCEPT.md` on a branch, nothing registered in the menu) with the reference pictures embedded: pictures from the shipped games, not new ones (no paid generation before approval). After approval, copy its decisions to the top of `design.md` and `scripts/progress.json`, and work without the human until the hand-off: anything only they can give later goes in the hand-off report, batched.

### Template: the concept doc

```markdown
# <Title>: concept for approval

**One line:** <the theme as a player would hear it>
**Audience and length:** <all (real, warned danger) | young>; <N> screens; about <M> minutes for a first play (our in-house Workshop adventures: 45-60 minutes, owner, Dec 28 2026: "the adventures we do should be 45+ minute adventures with good complexity, clever jokes and good items usages and such. similar to tinker. loved it but could even be a tad longer but not much more"; so plan the Tinker's complexity, clever jokes and many good item uses, a tad longer than the Tinker, not much more)
**Why it's worth making:** <two sentences: the hook, and what it shows of the engine that the shipped games don't>

## The story
- **Pitch:** <one paragraph: who, where, when, what they want, what stands in the way>
- **Back story:** <what happened before the opening; what the hero learnt and from whom>
- **The ending:** <the payoff on screen, the win card's moment, the narrator's closing line>

## The opening (20-30 s, two or three scenes that blend)
1. <scene: picture reused or new, what moves, the narrator's line>
2. <the inciting event>
3. <the landing in the first room, the hero's first spoken line to camera>

## The hero and the cast
| Who | Look (one line) | Want / one purpose | How they talk | Voice candidates (2-3, with why) |
| --- | --- | --- | --- | --- |
| <hero> | | | | |
| narrator | | | dry, warm, wry | David (`ppLqTilh7rH7fbUVlXsf`), the platform narrator: no casting |

**The hero's look and size:** <every garment and colour, as the model-sheet prompt will say it; height in game pixels (Halfmoon's keeper 118, Follow the Water's Nell about 87, a third of the 270-pixel picture is a good start)>

**Voice candidates:** for each speaker but the narrator, 2-3 library voices named with their ids, found without spending anything: list the library with a free `GET https://api.elevenlabs.io/v1/shared-voices?page_size=30&search=<words>` (or `/v1/voices` for the account's own; the key is the environment's network secret) and read each one's description and preview link. Pick for clear, neutral diction unless the character calls for a quirk; the casting page with real lines comes after approval.

## The rooms
| Room | Its job (clue, joke, danger, vista, payoff) | What the player does | Life in it (two movers, a creature) | Footsteps / bed |
| --- | --- | --- | --- | --- |
<the start room first>

**The map** (a Mermaid graph or ASCII, every exit both ways, and how each crossing is played on screen):

    study --door (locked: brass key)--> hall --doorway--> garden --path--> gate --(iron key)--> the lane (win)
                                         \--cellar hatch (warned death)

## The puzzle chain
1. <step: the clue, where it is found, the idea the player has, the payoff>
<the first foothold: the first must-have item, visible as a pickup>

## The dangers (4-8 warned deaths)
| Danger | Where | The warning | The death scene | Card title |
| --- | --- | --- | --- | --- |

## The secrets (3-5; 1-2 for young players)
| Secret (named by the deed) | How a curious player finds it |
| --- | --- |

## Art direction
- **House style:** 480x270 VGA pixel art on one grid (ART_GUIDE → The House Style), unless painted art is asked for.
- **Palette and light:** <the room's colours, time of day, where the light comes from>
- **References:** <the shipped rooms it should sit beside, embedded as pictures; they are in the repository, free to show: `adventures/follow-the-water/backgrounds/crash.webp`, `adventures/halfmoon-ledge/backgrounds/room.webp` (and the other rooms in each `backgrounds/`), `adventures/wreck-of-the-marguerite/backgrounds/`, `adventures/blackmarsh/backgrounds/cell_day.webp`; a hero beside them from `sprites/`>
- **The anchor room:** <which room is drawn first, from text, and why it sets the look>
- **The picture list:** <rooms, close-ups, hero sheets (idle, walk, talk, a pose per deed, a fall per death), people, creatures, icons, the opening's new picture if any>

## The card
- **Tagline:** <one spoiler-free line; no puzzle, solution or ending>
- **Tags:** <up to 10: "theme: …", "feature: …", "style: pixel art">
- **Cover idea:** <one room drawn as played, its own subject and framing (a creature, a prop, the place, the hero mid-action); never a late room or a solution>
- **Play time and difficulty:** <"20-30 min", 1-10>

## Milestones and passwords
<the 2-4 milestones a returning player can jump to with a code (setting.passwords), each named by where it starts>

## Music and sound
- **Music:** <per area: mood, instruments, tempo; the climax and win cues>
- **Room beds and effects:** <per room; the deeds that need a sound>
- **Voices:** <who is voiced; lines estimated; payoffs first>

## Cost estimate
| Item | Count | Rate | Estimate |
| --- | --- | --- | --- |
| Pictures (Gemini): rooms and the hero's sheets on `gemini-3.1-flash-image` | <n> | $0.067 each | $<x> |
| Pictures (Gemini): other people, creatures, icons on `gemini-2.5-flash-image` | <n> | $0.039 each | $<x> |
| Re-prompts (about one picture in five) | <n> | | $<x> |
| Voices (ElevenLabs Eleven v4, every line but the `{item}`/`{object}` catch-alls) | <lines>, <characters> | 0.44 credits a character | <credits> |
| Music (ElevenLabs Music: a piece per area, a climax cue, a win sting) | <pieces>, <seconds> | about 15 credits a second | <credits> |
| **Total: the caps you are asking for** (`scripts/caps.json` once approved) | | | |

The approved estimate is the budget: within it you make every picture, voice and piece of music without asking again (the full voicing and the score included); you ask only to go over it.

## Open questions for you
- <each choice you want the human to make, with your recommendation>
```

**Budget guidance.** Spend where a player sees and hears it most: the anchor room, the hero's sheets, the opening, the payoffs and the hero's voice. A picture is $0.067 on the house-style model and $0.039 on the cheaper one (`imagegen.py --budget`, `spent`); a four-screen game in the house style takes about 25-40 pictures with retries (Halfmoon's two versions: 25 calls, about $1.65), a fifteen-screen one twice that. Voices are 0.44 credits a character on Eleven v4 (measured: Blackmarsh's batches 11-13 and the scaffold's own test takes logged 0.44 every time, the narrator David included): a four-screen game with every line voiced is about 400 lines and 10,000-12,000 credits (Halfmoon: 414 lines, 11,070 credits); `voicegen.py --estimate` prices the takes file. Music is about 15 credits a second (Music sends no cost header; the Marguerite's dusk cue logged 540 for 36 s): five 40 s pieces and a 10 s sting about 3,150. No test or exploratory pictures; one picture at a time, evaluated before the next; many things per sheet; the cheapest model that does the job, except the house style's model for rooms and sheets (ART_GUIDE → The House Style). Small flaws in a good picture are fixed in code; a wrong picture is re-prompted.

**Estimate lines from the answers, not the story (the Tinker, Dec 2026).** The Tinker's concept counted about 650 lines and 20,700 credits; the finished game voices 2,049 (catch-alls, combination lines, every person's refusals, item answers and hints), 38,270 credits, and its pictures ran $5.09 against a $2.49 estimate. Count the matrix: people × items tried on them, things × verbs, item × item misses, three hints a room, plus the story lines; a 35-50 minute, eight-screen game is about 250 lines a screen. Before a batch, check the key's quota and the picture project's monthly cap (the Tinker's first batch stopped at 163 takes, three pictures waited on the cap), and make sure you are the only one spending: on Jan 2 2027 two sessions recorded the Tinker's last 647 lines at once and the account billed both (1,294 requests, 34,422 credits against 17,211 logged; CLAUDE.md → "The owner talks to one session; only it spends"). Check that no other session or agent is generating for the game, read the account's credit counter before the batch and after its first 20 takes, and stop and report if it moved more than your log.

### The phases and their exit gates

| # | Phase | What | Exit gate |
| --- | --- | --- | --- |
| 0 | Concept | The concept doc (template above), shown with reference pictures from the shipped games; no build work, no paid generation | **The human's explicit approval** of the doc (a hard gate; changes go back for approval) |
| 1 | Plan | `design.md` from the approved concept (with `## Rounds` at the end for the game's own record): the pitch, a room map (every room's job: clue, joke, danger, vista or payoff; four screens at least), the puzzle chain (each step an idea), 4-8 warned deaths, 3-5 secrets, one creature or mover per room, the opening (two or three scenes, 3-6 narrator lines), the staged ending, a `## Rulings` list (the builder's calls, which no later fix may undo). Read the First-Try Checklist's [At a glance](#at-a-glance-the-classes-every-panel-finds) against it. | One independent Designer sub-agent reviews `design.md` alone ([the design review](#template-the-design-review)): ≥ 9 on setup and payoff, fairness, room jobs, the first foothold |
| 2 | Foundation | `new-adventure.mjs <id> --template showcase …`; the generator, stand-in art and sound, route and tour that win | `make.py check showcase` with 0 errors; `softlock-search --goal win` 0 soft-locked; `route-check.mjs` wins |
| 3 | Art | The whole art list at once; the anchor room from text, every other picture with it attached; the hero's sheets (idle, walk, talk, a pose for every deed, a fall per death); creatures; floor masks; hotspots refit to each painting | `check-pixel-art.py`; for every walking room `preview-hotspots.mjs … --check --mask <mask> --clean --ghosts --walks`; `check-edge-copies.py`; `seam_report` on every filled hole; each room screenshotted in the game and looked at at 200% |
| 4 | Sound and voice | Stand-in music from day one (a room bed is a recorded take or nothing); the three-way script audit, then freeze the words; record the opening, the deaths and the payoffs now and the bulk of the lines once the whole-game panel first holds 9.4, in one batch (the Tinker voiced 571 lines before round 1 and then rewrote and added through nine rounds: 620 lines waited, and every reviewer heard a hero whose voice came and went); casting (a casting page with 2-3 candidates per speaker reading real lines; the builder overrules it if they said they would pick); `make.py voices` within the approved cap, payoffs first, then every line; recorded music per area (`advkit/musicgen.py`); footsteps by floor. No separate go for any of it: the approved concept's cap covers it | `audio.py --check` (small-speaker reading included); `voice.py --report`: every line voiced but the `{item}`/`{object}` catch-alls, 0 reworded |
| 5 | Staging | Every deed on the hero's body, every death a scene, the climax in the room, creatures `enter`/`leave`, the 20-30 s opening, secrets, passwords, the card and its hover loop | `validate-adventure.mjs --showcase --strict` (death staging, told deeds, words vs picture, stand spots, end cards…); `intro.cjs`; tour stops with `expect` for every pose, death and the win; `footsteps.cjs` |
| 6 | Self-audit | The [At a glance](#at-a-glance-the-classes-every-panel-finds) list read line by line against the running game; `items-cover.cjs`; `play.cjs --mouse`; every tour shot at 200%; and the class sweeps the Tinker's polish rounds 13-19 found one sample at a time: `restores.mjs` (every autosave, and a Restore from every death card), `mouth_audit.py --strict`, every staged action played by script with each frame checked (a jump over 30 units, a facing held under 0.17 s, a figure or held prop gone for a frame), every action played again skipping every line (nothing locked, held or posed once nobody talks), every big moment filmed from the route as a player comes to it, never only from a code, hints read along the route and three wandering orders, a contact sheet of every deed's landing frame with its target's box, every `move_object`/`leave` run's direction against its sheet; `canvas` installed so `--strict` measures drawn pixels as CI does | A pass/fail per line written in the round folder, nothing failing |
| 7 | Whole-game loop | The loop below with the six | ≥ 9.4 average, all ≥ 9.0 |
| 8 | Polish loop | The loop below with the Polish Lead alone | ≥ 9.5 |
| 9 | First-room loop | The loop below with the six, scoped to the opening and the first room | ≥ 9.0, all ≥ 9.0 |
| 10 | Confirm and hand off | One fresh round of all three on the final commit, with no fixes between them (the Tinker's round 9 ran the whole-game and first-room panels, twelve reviewers, on one commit: do that every full round, so the confirm is never the first time the bars meet; the Tinker's never did); the proof re-run if the logic changed; the hand-off report | All three bars and the machine gates at once |

Loops 7-9 may overlap (different reviewers, one fixer per game), but the confirm round is one commit. A fix after the confirm reopens every gate whose area it touches.

### The loop

1. **Capture** (one agent, nothing else running in the browser; a scaffolded game's `python3 scripts/make.py capture N` does it): a folder `playthrough-out/<id>/round-N/` with `play.cjs --mouse` (log and a shot per step), `tour.cjs` (every room in every state, every person, pose, death and the win), `intro.cjs`, `script_dump.py`, `audio_facts.py`, `voice.py --report`, the validator's `--showcase` output, `items-cover.cjs`, `route-check.mjs`, and the previous round's review JSONs. Never the fixer's notes, the commit messages or your own opinion of the game.
2. **Review**: independent, review-only sub-agents in parallel (templates below), each writing only its JSON.
3. **Merge**: one list, duplicates joined, biggest `gain` first; owner-only items set aside for the hand-off.
4. **Fix**: one fixer per game (the fixer brief below). A reviewer never fixes; a fixer never scores.
5. **Verify the push**: the fixer's checks, then a fresh capture, with every previous item marked fixed, partly, not fixed or regressed against the running game.
6. **Fresh panel**: new sub-agents every round (never one that reviewed or fixed this game before), told the round number and handed last round's items to check, not what the fixer did. Re-review only reviewers under the bar or whose area changed (carry the others, `"carried": true`), a full panel at least every third round and always for the confirm.

**Independence rules.** Reviewers judge only what a player sees, hears and clicks (the Builder alone also reads the package and the docs). Scores are calibrated against the models: a 9 is "as good as Halfmoon or Follow the Water at their latest round", a 9.5 polish means a full pass at 200% found nothing a player would screenshot and mock. No grade inflation, and no score raised because the fixer worked hard. A first-room reviewer judges only the opening and the first room (about the first 10-15 minutes): later rooms are out of scope even when broken.

**The stall rule.** If two rounds in a row move the average by less than 0.1 (a single persona's pass counts: the Polish Lead's alone), or the same item comes back "partly" twice, stop grinding and change approach: re-prompt the picture instead of patching it, restage or redesign the beat, cut the thing, or (on the project, not as a builder) build the check or engine feature that removes the class. Six rounds of one loop without the bar: stop and put the blocker at the top of the hand-off. **A reviewer's list is a sample** (the Tinker's polish rounds 13-19 sat at 9.45-9.47 for seven passes: each fresh Polish Lead found four to nine new small things, the fixer fixed those, and three of the rounds ended by naming a class that had been there since the first build). At a plateau, don't run another sample round: run the phase 6 sweeps, write one sweep script for the new class, ask the next Polish Lead for every finding by class (with counts, not its top few), fix the classes, then confirm.

**The busy-machine rules.** One browser suite at a time per dev server; parallel games each get their own dev server port and `--base http://localhost:<port>`. A single timing miss in a tour on a loaded machine is load: re-run that stop alone before calling it a bug (`capture: "on_expect"` for short poses). Never two long proofs at once (`free -g`, `pgrep -f softlock-search`); run them detached, only when the logic changed (`--cache-status`), and always before the confirm. Stop only the servers you started.

### Template: the design review

Phase 1's gate, before any build work: one Designer sub-agent that has seen nothing but `design.md` (and the approved concept).

```text
You are the Designer on an independent review of the design for "[TITLE]" (adventures/[ID]/design.md), before it is
built. Review only; change nothing. Read the Designer's lenses in .claude/skills/review-dashboard/SKILL.md, section 3,
and the agent guide's First-Try Checklist → At a glance. Judge the paper: does every clue come before its use and every
setup pay off; is each puzzle step an idea a player can have (no pixel hunt, no moon logic); does every room have a job
(clue, joke, danger, vista, payoff) and life in it; is the first foothold visible in the first minute; is every death
warned or set up, staged, and fair; do the opening's 3-6 narrator lines hand the story to the player; are the secrets
off the route; is anything a soft-lock waiting to happen (an item consumed that is needed later). Calibrate against
adventures/halfmoon-ledge/design.md and adventures/follow-the-water/design.md: 9.0 is as good as those.
Write ONLY the JSON (the review JSON's shape, "scope": "design", "persona": "designer") to
playthrough-out/[ID]/design-review.json.
```

Below 9: fix `design.md` and run a fresh Designer on it; the scores go in `design.md` → Rounds.

### Template: a whole-game reviewer

Hand one to each of the five (Critic, Player, Designer, Director, Builder), filling the brackets; the lenses are in `.claude/skills/review-dashboard/SKILL.md`.

```text
You are the [PERSONA] on an independent review panel for the adventure "[TITLE]" (adventures/[ID]/), round [N].
You review only; you change nothing in the repository. You did none of the work and owe the builder nothing.
Read your persona and its lenses in .claude/skills/review-dashboard/SKILL.md, section 3.
Material (read all of it; take one more look in the running game, http://localhost:[PORT]/?play=[ID], only for what it lacks):
  [ROUND FOLDER]: the playthrough log and shots, the tour, the opening check, the script dump, the audio facts,
  the voice report, the validator's --showcase output, items-cover, route-check; last round's JSON: [PATHS].
Judge only what a player sees, hears and clicks [Builder: and the package and docs a builder would get].
Calibrate: 9.0 = as good as Follow the Water or Halfmoon Ledge at their latest rounds (reviews/<id>/latest.json); 9.5 = nothing left a
picky player would notice. The band quotes are in the agent guide, Dark Factory → Calibration. For each item in last round's list say fixed, partly, not fixed or regressed, with a screenshot path.
List every improvement you would want before you sign, biggest gain first, each with where, the exact fix and a screenshot.
One browser at a time on this machine; a single timing miss under load is load, re-run that stop alone before reporting it.
Write ONLY the JSON (schema: the agent guide, "Template: the review JSON") to [OUT PATH].
```

### Template: the Polish Lead's whole-game pass

```text
You are the Polish Lead, reviewing "[TITLE]" (adventures/[ID]/) alone, round [N]. Review only; change nothing.
Open every tour and playthrough shot at full size and every sprite at 200%; film every staged beat (tour `film` stops) you
can't judge from stills; play a stretch at 1016x900 and at 844x390 clicking the ways out, things behind the hero and every
question. Check, room by room: feet on the painted floor and contact shadows; size against depth and against every other
character; draw order and occlusion at every spot he can reach; light and palette like the room (sprite_filter), keying
fringes, the pixel grid; each pose's first frame against the frame before it, every deed's hands on the thing, props
carried through turns; every room change played; mouths moving on every speaker's lines; tethers and lines at both ends;
the HUD, captions, tips and portraits never over what matters, at every window size; typos; every filled hole's rim.
Material: [ROUND FOLDER]; last round's polish JSON: [PATH]. Mark each of its items fixed, partly, not fixed or regressed.
Score 9.5 only if a full 200% pass found nothing a player would screenshot and mock. Write ONLY the JSON to [OUT PATH].
```

### Template: the first-room panel

```text
You are the [PERSONA] on a first-impression panel for "[TITLE]" (adventures/[ID]/), round [N]. Review only.
Scope: the card, the opening cinematic, and the first room as a new player meets them (about the first 10-15 minutes:
everything reachable before the first way out of that room is taken). Later rooms are OUT of scope, even if broken.
Play it fresh in the browser at 1920x1080, 1366x768 and 844x390 (touch), off the route as a curious stranger would:
every verb on every thing, every item on every thing, clicks on nothing and on the hero, Esc in every prompt, the first
death's warning. Ask: do I know what to do next within a minute; does every click answer in this world's words; is
anything ugly, silent, repeated, covered or slow; would I keep playing?
Material: [ROUND FOLDER] (the opening check, the first room's tour stops, the script dump for that room); last round: [PATH].
Write ONLY the JSON to [OUT PATH], with "scope": "first room".
```

### Template: the review JSON

The same shape as `reviews/<id>/round-N.json`'s persona objects, so the rounds can be saved and charted as they are:

```json
{
  "persona": "polish",
  "scope": "whole game",
  "round": 3,
  "commit": "abc1234",
  "score": 9.3,
  "potential": 9.6,
  "ready": false,
  "verdict": "One line: would I put my name to it today, and why not.",
  "to_9_5": "What stands between this and 9.5, in a sentence or two (empty when it is there).",
  "previous_items": [ { "item": "…", "status": "fixed|partly|not fixed|regressed", "note": "…", "screenshot": "…" } ],
  "improvements": [ { "title": "…", "summary": "What is wrong, as a player sees it.", "where": "room, object, frame or file",
                      "fix": "The exact change.", "gain": 0.1, "effort": "S|M|L", "needs_owner": false, "screenshot": "…" } ],
  "gathered": { "play": "…", "tour": "…", "intro": "…", "validator": "…" }
}
```

An item only a person can supply (`needs_owner: true`) carries `prompt`, `attach` (the pictures, in order) and `result`, as the review-dashboard skill's card format says.

### Template: the fixer

```text
You are the fixer for "[TITLE]" (adventures/[ID]/) after review round [N]. You never score the game.
The merged list: [PATH] (biggest gain first). Work every item: fixed, skipped with a reason, or an owner ask with its full prompt.
You own adventures/[ID]/ only [project maintainers: plus the shared files named here: …]. Edit the generator, never adventure.json.
Rules:
- Never undo a ruling: CLAUDE.md → User Preferences and design.md → Rulings. If a finding asks for one, skip it and say why.
- Fix the class, not the instance: search the generator for the same pattern in every room and fix them all.
- Look at every frame you changed at 200% in the running game; re-run the ghosts and tour stops of every room you touched.
- A fix can add a slip: re-run the validator (--showcase --strict), route-check, the tour stops for the change, intro.cjs if
  the opening changed, and the soft-lock search if any logic changed (or say why not).
- Shared engine change (maintainers only): call it out, and run route-check and the affected tour stops of every shipped game.
- Write each lesson a future game could repeat into the agent guide's First-Try Checklist; log the round in docs/HISTORY.md
  (a builder working alone: in design.md → Rounds).
- No paid generation beyond [CAPS]; one picture at a time, looked at before the next.
- One browser suite at a time; commit small, with the project's commit format.
Report: commits, each item's status, the checks you ran with their results, and owner asks in full.
```

### The hand-off report

One page for the builder; the first line is the verdict.
1. 🟢 **Ready for your first play** (all three bars and the machine gates on commit `abc1234`), or 🔴 with the blocker.
2. The scores: each panel's reviewers by round, the last column the confirm round.
3. The machine gates, one line each with its result.
4. The spend against the caps (pictures, voice credits) and what's still a stand-in.
5. What only they can give: each ask complete and inline (CLAUDE.md: the pictures to attach embedded in order, one copy-ready prompt, what to do with the result), plus the taste questions you could not settle (a voice, a joke, the music).
6. How to play it (the link, how long, the codes for a jump ahead) and, folded at the bottom, a spoiler walkthrough.
7. For the project's own adventures: two or three short scenes chosen for the trailers (room, moment, seconds), so the coordinating session can cut them in once the adventure is green (owner, Dec 28 2026: "whenever we get a new adventure to green/done, please incorporate a couple scenes of it into our trailers"). Pick moments that read without words and give nothing away: a vista, a deed on screen, a creature, a warned danger, never a solution or the ending.

---

## Overview

An adventure is a self-contained folder that the engine auto-discovers. No code changes needed. You produce:

1. **Background images** — one per view: VGA pixel art on a 480x270 grid in the house style by default (painted gouache only if the builder asks)
2. **An `adventure.json`** — the entire game: views, objects, items, puzzles, interactions
3. **Sprite sheets** (optional) — animated characters/objects
4. **Audio** (optional) — ambient tracks, sound effects
5. **Item icons** (optional) — inventory art
6. **A `design.md`** — story/puzzle design doc with ready-to-paste image generation prompts
7. **Play and share it** — at `/?play=<id>` on the dev server (no menu entry: the Play page lists the built-in five, the owner's call), then as a package (`tools/pack-adventure.mjs`) and a Steam Workshop item (`tools/publish-workshop.mjs`)

**Before you write anything, read "Ground Rules" (right below), "The Showcase Recipe" (after the Fast path) and "Writing the Words" (section 4).** They are the lessons that cost the flagship adventure the most rework.

### Build order for a showcase (each step, its section, and the check that proves it)

This guide is long; this is the path through it. Do the steps in order and don't move on until the check passes.

| # | Step | Where | The check |
| --- | --- | --- | --- |
| 1 | Pick the audience and the art style (low-resolution pixel art unless the builder asks for painted art); write them at the top of `design.md` | Ground Rules → Audience; 3. Style: Match the Room | — |
| 2 | Design on paper, then a playable JSON from a generator committed on day one (`new-adventure.mjs <id> --template showcase --audience young\|all --prompt "<theme>" --hero "<description>" --pronouns he\|she\|they`: a house-style generator on advkit: four rooms at 480x270, a narrated three-scene opening, a warned death staged on the hero, a creature, secrets, a password, `make.py` art → pictures → voices → pack, a house-style runbook, a route and tour that win; it walks, talks and passes the showcase bar (all but the hover loop) on code-drawn stand-ins before any art exists; it does not touch the menu's manifest) | Fast path; ADVENTURE_BUILDER → Building a Big Adventure From Scripts | validator 0 errors; `softlock-search --goal win` 0 soft-locked |
| 3 | The whole art list at once, with true-size reference pictures and masks you made | 2. The Art List; ART_GUIDE → Reference Pictures at True Size | — |
| 4 | Install each picture by script; reconcile its *painted facts* with the script; make each walking room's floor mask (`floors.floor_mask_from_painting`, or an owner-painted one) and trace the floor with `floors.walk_area_from_mask` | Checking a Painting; ART_GUIDE → Painted Facts, Floor Masks; Walkable Floors | `preview-hotspots --check --mask --clean --ghosts` exits 0 for every walking room; `check-pixel-art.py` (pixel-art games) |
| 5 | Poses for every physical action, placed where the hero stands | The Showcase Recipe → Placing a pose | a screenshot of each pose in the game |
| 6 | Room sound, music, effects (stand-ins first: never a silent game), and the opening cinematic: 20-30 s of `setting.intro_scenes` in two or three blended scenes, a few lines of back story for the platform narrator and the inciting event, from those stand-in sounds and pictures you already have | Music and Effects From Code; The Showcase Recipe → The Opening Cinematic | `make.py check` audio facts; `validate-adventure --showcase`: the opening row passes |
| 7 | The three-way script audit, then freeze the words | The Human's Part Is Taste, Not Testing | script dump read by three auditors |
| 8 | Voices, payoffs first; install and attach with `advkit.voice`; lines that follow lines with `voice.talk` | Sound and Voices | `voice.py --report`: 0 reworded (`--payoff`: the unvoiced payoff lines to record first); validator: no voice cut off |
| 9 | The card and the cover | The Showcase Recipe → The card | `validate-adventure --showcase` |
| 10 | Prove it, play it, tour it | 10. Validate and Prove Solvable | validator, soft-lock search, `route-check.mjs`, `play.cjs`, `tour.cjs` |
| 11 | The First-Try Checklist's At a glance list read line by line against the game, then the review loop: the whole game, polish and the first room | First-Try Checklist; Dark Factory; The Review Panel | 🟢: whole game ≥ 9.4 (nobody under 9), polish ≥ 9.5, first room ≥ 9, all on one commit |

From the first step to the last, keep the builder's **one-page progress dashboard** current (Progress Dashboard, below): it is how the person follows the build without asking.

More than one room, a day loop, people seen through slits, or a soft-lock search that runs for hours? Add The Big-Game Recipe (after The Showcase Recipe) to these steps.

### First-Try Checklist: what every panel has caught

Every line below is a mistake a review panel found in a shipped adventure (Tilly, Blackmarsh, The Harvest, Halfmoon Ledge, As Big as It Looks; Dec 2026), written as the rule that avoids it and the feature or tool that does the work. Design to it before step 2, check it again before step 11, and you skip the rounds that only rediscover these. The longer reasons are in the sections linked; the build log is `docs/HISTORY.md`.

#### At a glance: the classes every panel finds

Every finding of every panel round on the shipped games (December 2026) falls into one of these. Read them before the design, check each against the running game before every review round (Dark Factory, phase 6), and when a reviewer finds one, fix the whole class, not the one instance. The finds themselves, newest first, follow this list.

**1. Words and picture agree**
- Every line that describes the picture is true in it (counts, colours, what is open, lit, held or gone), in every state and after every change; a line about something changing shows it change as it is said. Check: `--showcase` `words-picture`, `reactions`, `cctv-count`; read the script dump against the tour.
- Every reaction a line names (nods, flinches, steams, creaks) is drawn or played on its words (`play_animation`, a pose, a sound). Check: `reactions`, `told deed`, `body deed told`.
- Answers gated on state: a line that says what the hero holds or what is true now is gated on it; after a climax, the room says what is true now.
- No contradictions between lines, or between a line and the card, the hint or the end card (`end cards` reads every end card whole).
- A line that names what a thing is made of, how it is fixed or how big it is is read against the picture at 200% (the Tinker, round 6: "nailed" mirrors hanging on wire, a saint in a window of coloured flecks). Death cards agree with their own death and with the room as it is then: make each card's picture from the live state (the Tinker, rounds 3 and 14).
- Knowledge is gated like names: a line that knows the quest, a person or a fact is gated on the flag of somebody having told him (the Tinker, rounds 4, 5 and 9: Tock explaining herself to a tinker who never asked), nobody names the climax's answer before the player finds it (round 3), and people, hints and catch-alls are tested in three orders players wander into, not only the route's (round 6: Tock refused the key once her brother was home). What somebody calls after him a moment after he comes in belongs to that room: not said if he has walked on (round 9).

**2. Every deed is shown on the body**
- Every deed the words tell (takes, pours, winds, strikes, drinks, climbs, hands over) is a pose on the hero, hands on the thing on the frame where it lands, the line starting with the reach and the deed on its word; the thing answers. Check: `told deed`, `deed-before-pose`, `deed-before-words`, tour `expect`.
- A pose is the hero's size and starts on the frame he shows; props go with the hand through turns and falls, never blink out, and a taken thing leaves the painting. One prop is one size on its stall, in every pose and in its icon (the Tinker's jam jar doubled in his hands); when a prop comes out from under a figure, the figure comes down to the ground (the Tinker, round 17: his seat in the air once the skillet went).
- Whatever the words say is tied, held or joined to something has the join drawn, in the open and clickable (the Tinker, round 7: all six first-room reviewers named the goose first, tied to nothing anyone could see); a find is held up on the empty side, never from behind somebody or across a face (rounds 8, 11, 13); the reach holds to the end of the line that tells it, and talk about the deed comes after, from the talk spot (round 8). After every new pose sheet, make a contact sheet of every deed's landing frame with its target's box drawn on it, and look at all of them: hands that missed their thing came back in eight of the Tinker's rounds.
- A prop or tether the hero needs in a scene (an air hose, a rope, a lantern) is on from that scene's first frame, the opening's last shot included (an intro scene draws no tether: lay the game's own line in as a sprite read from the running game, as the Marguerite's `hose_landing.png`), never popped on mid-shot or at the cut to play; and keep it plain: a simple line reads, a "realistic" one laid along floors and up the back sticks out (the Marguerite's hose, owner, Dec 29 2026).
- A held pose lasts its line (`play_pose.ends_with_line`); beats hang off a pose's `then`, never a `delay_then` or a timed `sequence` wait matched to it (`delay-after-pose`; the Tinker's timed beats ran together on a slow machine and played the tooth out three times). A long pose is never a way to keep something up: it holds the lock after the words end (the Tinker, round 16: a 26 s pose held the climax's garden for 6 s); use a standing set. Showing somebody again after a staged moment shows him as he was before it (round 6).
- Every room change and crossing is played both ways (a stair, a rope, a boat), never cut; one walk to a staged spot along the floor's own path.

**3. The hero on the floor**
- Floors are open floor only: nothing painted in the foreground is walkable, the strip behind people is not floor, a seen danger keeps the floor short of it. Check: `preview-hotspots … --check --mask --clean --ghosts --walks`.
- Stand spots are chosen, mid-room, facing the thing, clear of every sprite and of the person who answers (for every verb, every movement mode, after Undo). Check: `--stands`, `stand-spot`.
- Arrivals from the side he came in, facing into the room, walking in; scripted walks stay on the floor (`traverse off the floor`). People who stand on open ground have their feet blocked out of the floor, so no floor path walks through them (the Tinker, round 18). The hero's side walk swings both arms on both strides (the far stride traded with its legs' and hands' colours, the Tinker's `far_stride`; round 18), judged frame by frame beside another game's hero; a ladder's rails reach his fists and he leans as the ladder leans (rounds 13-15). `walk_area_variants` takes the first that holds: a floor that pins him for a scene goes first in the list (round 2: the standoff's pinned floor was second, so he strolled out).
- Ways out: the box covers the whole painted way out generously, reads as a direction, and its arrow matches (`exit_arrow`); small things listed after the big thing they sit on (`covered hotspot`).

**4. Sprites in their space**
- Lit like the room (`sprite_filter`, lighting variants' own filter), one palette per character, contact shadows, feet on the painted floor, size against depth and against every other character.
- Draw order: what is in front is in front at every spot (`view.foreground`, the floor layer for furniture nobody walks behind); a body never falls over the foreground or into the captions.
- Pixel art on one grid, whole steps only (`check-pixel-art.py`); fills leave no box, ghost or scrap (`seam_report`, its rim and `residue`); no room shares a copied edge strip (`check-edge-copies.py`).
- Creatures read as themselves at 1x, at real size, in the room's colours; a swap that changes under 2% reads as nothing (`invisible swap`). A `move_object` or `leave` run travels the way its sheet faces: list every run's direction beside its picture after each new sheet (the Tinker, round 10: the cuckoo flew tail first). A sprite that stands in for part of the painting (wheels that will turn, a door that will open) has the room's `sprite_filter` off and is there from the start (round 15: the filter browned the clock's gold as it started). A run's last spot can go undrawn for half a second on a busy machine: end a `move_object` over a still of the thing at that spot (the Tinker's freed goose). A figure that walks from one light into another is one set of frames darkening in steps, never two sets with a walk between (round 5).

**5. Talking and voice**
- The hero turns to camera and moves their mouth on every line (`lip_sync: "always"`, `talk_facing: "camera"`), every pose they speak from included; every person seen speaking moves theirs (`npc-mouth`). Every mouth sits on its face on every frame, open: `tools/advkit/mouth_audit.py` (contact sheets, and `--strict`).
- A pose with no face for a mouth (a climb, side-on in mid-air) carries no line: start the line on the step whose sprite has a mouth (a `play_pose` step's `effects`) or in the pose's `then`, once the deed is seen, and `metadata.lint.pose_mouth.allow` the silent steps with why; a painted sheet with a face gets an open mouth painted by code at each frame's own mouth (Tilly's `build_pose_talk.py`: three soft openings in the sheet's colours, cut to a `talk_overlay` with `advkit.sprites.talk_overlay`). Check: `pose mouth`.
- Every line voiced except the `{item}`/`{object}` catch-alls; a reworded line is re-recorded (`voice.py --report`); a narrator's words never come from the hero's mouth. A mouth painted open must also shut (the Tinker, round 15: `scripts/mouths.py` flags a face the same open and shut). Every new take is heard before it ships: by its length against its text, or by a listener model's transcript (the Tinker's `scripts/hear.py`); one take installed holding only half its line (Jan 2 2027). Write for the voice: no spelling a voice can't read (the Tinker's numbed troll).
- A speaker seen on screen has no portrait over them (`metadata.lint.no_portrait`), and a speaker's side carries through the room: a character who changes form (the witch as a cuckoo) is a speaker of their own, or their line lands where the old form stood (the Tinker, rounds 2, 11 and 19).
- Lines wait for their voice (`sequence`, `after_voice`); never time a beat to a clip's length; the end card follows the last word by a beat.

**6. Every click answers, in this world's words**
- Every verb on every near thing and far scenery answers where the hero stands; Move on the hero and on things says something; clicks on nothing and on the hero have their own lines (`fallbacks.empty`, `self`, the showcase "Clicks on nothing" row).
- Catch-all pools of three or four lines, said through before one repeats, never naming a state they can't know or a deed the empty hands don't do (the Tinker, round 16), fitting everything they land on; every item has its own `fallback`; every person answers a Hand and an item their own way (`item-coverage`).
- No tics: a reflex joke once per object, a motif three times at most (`repetition`, `repeated sentence`, `said twice`).

**7. Danger and fairness**
- Several fair deaths for grown-up games: warned where met, the first careless try warns, the second kills (unless the story set it up), each a staged scene before a card with a punchline title (`death staging`); Undo or a checkpoint back.
- Clues before the need, a Look carries every fact a step needs, hints nudge then answer in the hero's voice and are checked on the route (`--hint-trail`); no timing or reflex puzzles; a button offered is safe to press.
- No soft-locks: the proof exhaustive after every logic change; secrets off the winning route and never read by a condition.
- A restored save can always be finished: the player saves only at rest (`AdventureEngine.canSave()`), so put every deed a moment owes (an item, a flag, the next locked beat) inside the moment's own chain, never in a free `delay_then` or event outside it that a restore could drop; and keep a long staged moment short of a minute, since its autosave waits for it. Check: `node tools/playthrough/restores.mjs <id>` (every autosave along the route restored and played on to the win; the Tinker's build, Dec 28 2026, lost the Tick and froze its standoff on a restore). Points and room changes land in the beat where the room is at rest, and every death card's Restore is tried as well as its Undo (the Tinker, round 4; its `playthrough/black_pan.mjs`). Every password start is played to the win by `route-check.mjs` (the Tinker's codes lacked the pliers its opening phase hands out).
- Staging never reads a puzzle flag: which film plays, where a figure stands or which aside is said keys on flags the game sets anyway, or the proof carries it (the Tinker's finale read `goose_free` and doubled a proof segment; the cider stall read where the goose stood and pulled her whole evening into the state).

**8. The first fifteen minutes**
- One clear first foothold: the first must-have item a sprite that reads as a pickup; pressure systems start generous.
- A locked opening is one locked line, then free hands; back story waits for a Talk; an early click of any verb waits for the opening, never dropped silently.
- Tips (item tip, verb badge) come when they become useful, name no side of the screen, and never over a line; hover names on.
- A tip names no input either (write new hints the same way): "pick one, then pick something", not "click" (a phone taps); in a voiced game the item tip is `{text, voice}` and every catch-all `{text, voice}` too.
- The first room's life answers (creatures, movers), its catch-alls are its own, and nothing in it is ugly at 200%: it is what every first-room panel scores.

**9. Opening, climax and ending**
- A 20-30 s narrated opening in two or three scenes that blend (a dissolve on a matching shape), its last shot drawing everything play draws at its first frame (`intro.cjs`, `design opening`).
- The climax plays in the room, locked, beat by beat, tested the impatient way; a threat on a clock is seen coming stage by stage. What the concept promises as the payoff is shown shot by shot, one beat each (the Tinker, round 1: seven o'clock told with one stroke and a cut back to an empty tower). A close-up inside the climax is a picture in the room, not a `cutscene` (a cutscene opens on black; round 4).
- Any film that lands in a room (the ending as well as the opening) is dressed as that room: its objects, spots and state in the same draw order, one version per state a player can bring (the goose tied or loose), its last frame compared with the room's first pixel for pixel (the Tinker, round 11). Hand a film to the room with a 0.08 s `dissolve`, not a `cut`, which flashes the old scene's first frame. Film every big moment the way a player comes to it, everything before it played, never only from a code (round 19: the cuckoo's line went up over her, because the room remembered her side from the bell).
- The win card is the last shot, follows the last word by a beat, and its words name nothing more than twice (`end cards`); the narrator closes it.
- One tally of hidden things on the card: bonus points and `setting.secrets` side by side read as a bug to a parent (Tilly's "Secret giggles: none found" over "Attic secrets: 1 of 2"); fold them into one `secrets` list, each named by the deed, with a `{flag:…}` counter on the chip if it counts them during play.

**10. A living world**
- Two moving things in every walking room; no creature a statue (where stillness is the joke, as in a frozen kingdom, whoever the spell missed moves whenever nobody is speaking: the Tinker, round 12); creatures come and go with `object.enter`/`leave` and go somewhere you can see; every addition is a clue, joke, danger, vista or payoff.

**11. The player's frame**
- Every window size you ship, a phone held sideways too: the HUD, item tray, captions, portraits and tips never cover a way out, a danger, a death hold or the thing a line is about. Check: `items-cover.cjs <id>`, `play.cjs` and `tour.cjs` overlap failures, a stretch played at 1016x900 and 844x390. Death cards are composed round their words, so a narrow window's buttons never touch the joke (the Tinker, rounds 2 and 5); a held `camera_zoom` hides the verb and the hover names for as long as it holds, so ease back before the player must act (round 5).

**12. Sound**
- Never silent: a bed and music in every room from the first build, a sound for every deed, footsteps by floor at their level, recorded music read through a small-speaker filter (`audio.py --check`); a line that says a sound happens plays it.

**13. Fix rounds**
- What the owner or builder ruled stays ruled (CLAUDE.md User Preferences, `design.md` → Rulings): a later fix never brings a cut thing back in another form.
- A fix can add a slip: look at every changed frame at 200%, re-run the ghosts and tour stops of every room touched, and the proof if logic changed; a fix to one class is checked against the others (plants, props, hazards, zones).
- Fix the class across every room, then write the rule here. A reviewer's list is a sample: when it names one instance, write the sweep that finds every instance (the Tinker's staged-action scan found the facing flick at every left-hand way out) and commit the sweep, so the next game runs it before its first panel.

#### The finds, newest first

**The Tinker and the Stolen Tick, the first dark-factory game (Dec 27 2026 to Jan 2 2027)**
- **Every finding of its 19 rounds is one ledger: `adventures/the-tinker-and-the-stolen-tick/LESSONS.md`** (74 lessons, each marked as already in this guide, sharpened or added). The rules it added are in At a glance above, each cited "(the Tinker, round N)", and the process ones are in the Dark Factory's phases 4, 6 and 10, the loop's stall rule and the budget guidance. The five that would have saved the most rounds: hands measured onto their thing on a contact sheet of every deed's landing frame (the same find came back in eight rounds); the class sweeps run before any panel (round 14's staged-action scan, round 16's skip-every-line timing, round 19's big moments filmed from the route), so the Polish Lead doesn't spend seven passes at 9.45 each sampling four to nine of them; voices recorded once, after the words freeze, by one session only; staging that never reads a puzzle flag (the proof doubled); and the whole-game and first-room panels on one commit every full round.

**Mouths on the face, every frame (the owner's mouth audit, Dec 29 2026)**
- **A mouth follows the head it belongs to: measure it on every drawing, mirror the patch whole, and look at it open.** The owner: "some of them are disjointed and break the great effect." An audit of every talking sprite in the five games (`python3 tools/advkit/mouth_audit.py adventures/<id>/adventure.json`: each frame with its mouth wide open, composited as the engine draws it, at 300% with the face at 800%; checks for a mouth off the figure, one that drifts while the head moves, a lone frame far from the set's own spot, and a talk frame that changes more than the mouth) found: a head turned by mirroring that mirrored the patch's top-left corner instead of the patch (the Marguerite's Teo and Odile: the mouth two pixels out on the cheek; `turned_mouth` mirrors the whole patch and nudges it onto the face the opening hangs into), a reaction frame that lifts only the crown given a mouth point two pixels up as if the whole head rose (Blackmarsh's Ruiz: diff the frames and move the point only with the pixels that moved), and a profile mouth one pixel past the outline (Follow the Water's half crouch). Run the audit after any new pose, reaction frame or mouth point, and open its `faces_*.png` sheets: the checks point, your eyes decide (a turned head confuses the drift check). Two more classes from the Tinker's own audit: a profile mouth guessed from skin pixels lands on the ear, cheek or eye (use one hand-measured table applied last), and a drawn talk sheet whose open rows differ below the neck flicks an arm on every syllable (the audit's `talk jump`).

**The hero under the cursor (Halfmoon's first room, round 2, Dec 27 2026)**
- **Hovering the hero names the hero, and an item tried on him is answered by him.** With no `object_id` on him, the mouse over his coat named the table behind him and a match on him went to the table. Give every walking view `fallbacks.self` with a `use_item` pool in his own voice (recorded), and check with a tour stop: `"hover": "hero"`, `expect.hover_name` his name. The engine's `selfAnswers()` makes the click and the hover agree. (first-room panels round 3, Dec 27 2026) **A shared fix to the hero's click is re-checked against every puzzle target near him.** Round 2's self-click used a box around his figure; in round 3 hovering the cat's dish beside Amos's legs said "Amos" and the warm kipper on it answered as him, and in Follow the Water the label over Nell said "The Cub" while the click answered as her. Now only his drawn pixels are him, a thing drawn in front of him or a puzzle target for the held item keeps the click, and the hover names whoever the click reaches. After any change to how clicks on the hero are routed, add tour stops beside him: `"hover": [x, y]` on each thing he stands next to (`expect.hover_name` the thing), `"hold": "<item>"` with `"hover": "hero"` for an item he answers, and the puzzle's own item used on its target from where he stands. Give each item its own `on_self` line in his voice when the shared `self.use_item` line would be wrong for it ("The lamp's the one that wants it" said of the key).
- **A low caption on a phone slides off the hero, whichever edge the items tray is on.** At 844x390 the window's Look covered Amos from the chest down; test every long first-room Look on a phone with `expect.clear_of {hero}`.
- **A told reaction is shown where its word is said.** "An interested rumble" from the wick box over a still cat: play the cat's frames at the word (`BEAT(..., at_voice=MARK(clip, phrase))`, the time in `audio/voice/marks.json`).
- **A dark shot is dark everywhere the light was.** The light-out shot kept the old beam's amber dashes in the lantern panes; recolour what's left inside the lantern from the shot's own cold pane pixels, in whole game pixels.

**Builders' words are hostile (owner, Dec 27 2026)**
- (the Workshop browse panel, Dec 27 2026) **Never trust text from a builder: assume it is malicious, even in a title.** Everything a Workshop builder or a package controls (Steam's title, description, tags and preview URL; every string in a package's adventure.json; every file name and path) is shown only as React text: never `innerHTML`, `dangerouslySetInnerHTML`, markdown, an HTML or SVG string, a link, or an `href`, `src`, `style` or `url()` built from it; "Open in Steam" is built from a numeric id. Packages are cleaned before the page sees them (`cleanPackage` in `desktop/workshop.cjs` and `client/src/untrustedText.ts`: control, bidi and zero-width characters out, lengths capped) and asset paths go through `resolveAsset()`. A new place that shows a package's words gets a hostile fixture in `tools/playthrough/workshop-browse.cjs` (`<img src=x onerror=…>`, `<script>`, `javascript:`, `"><svg onload=…>`, `{{constructor.constructor(…)()}}`, an RTL override, a 1 MB title). Full rule: docs/STEAM.md → Untrusted builders. For your own adventure this means: write words, not markup; it shows as typed.

**A first human playtest (Dec 27 2026)**
- (a playtester outside the family, Follow the Water, Dec 27 2026) **What a stranger trips on is the player's frame, not the puzzles: test the UI at odd window sizes.** In a 1016x900 window the pinned item column lay over the right-hand ways out of three rooms, so a click on the exit picked up the bananas; Nell standing in front of the fruit took its clicks; Don Tito's nine questions showed no sign of being asked; quick voiced replies left before they could be read. All four are engine fixes now (the tray goes in the bar outside the picture or folds itself off any hotspot, a click on the hero reaches the thing behind, a returning conversation ticks its asked choices, a voiced line's words stay their reading time). What stays a builder's job: run `node tools/playthrough/items-cover.cjs <id>` (every room at six window sizes, a few and many items) after placing hotspots, put ways out where the tab can find a free spot on one edge or the other, and never time a beat to a clip's length.

**Staging and payoff**
- (the Marguerite's first-room panel round 8, Dec 27 2026) **A night shot is graded in code, never darkened; a thing seen through glass is lit like the room behind it; a twinkle anchored on bright paint finds white walls; every clear plank a player clicks is floor.** The opening's night sea was the day sea under an 80% shade: about 3 s of near-black, dither rows banding the sky, a 200 px liner. Grade the night from the day picture in whole game pixels instead (`build_intro_night.py`: a smooth per-row sky, the island and the sea mapped by luminance onto night ramps, a moon drawn in code), frame the subject large from the first frame (an intro camera at 1.6x-1.85x on the ship, the ship entering already in shot), and check the first frame is readable (`intro.cjs --every 1`). A prop inside a window is graded toward the room behind the glass, carries the pane's sheen and a shadow on the back wall, and rests on the inner sill inside the frame (`build_tin.py` `behind_glass()`), or it reads as a sticker on the glass. Twinkles with `anchor: 'bright'` land on any bright paint, a white wheelhouse included: give the emitter regions that hold only the sea. Open floor in front of a bench a player can click must be in the floor polygon down to the bench's feet (prove it with `preview-hotspots … --check --mask … --clean --ghosts --walks`), or the click answers with the room's Look. Every big thing answers Move in the hero's own words (no stock line on an island or a wheelhouse). A climbing frame's raised hand is redrawn in whole pixels with knuckle creases and a rounded top (`build_climb.py` `drop_top_fist()`), never a skin-coloured square, and a VerbNudge badge finds its spot off clickable boxes, so a hotspot taller than its thing pushes it onto the art: fit the box to the thing.
- (Blackmarsh's first-room confirmation panel, Dec 27 2026) **An item a clock event hands over is taken on screen; a face at night needs more than a 5-pixel slit; the first items answer for themselves; the opening is cut with a margin.** The breakfast's cup, spork and foil landed in Items on the yard call with only a line about them, so nobody saw Gus take them: an event that gives items walks the hero to them and puts the `add_item` on the reach's closed-hand frame (`REACH`/`TAKE`), with the next person's line in the pose's `then`, never beside it. Kroll's night face was the window's dark 5-pixel sliver, so the Extended Stay catch showed a torch pool held by nobody: a guard who must be seen at night shows at a bigger opening (the food slot, the camera pushed in on it), as the game's other catches already did. The first items a player carries (breakfast, a pocket's worth) each get an own `items[].fallback` pool, name-free so it fits any room, so the first minute of wrong-item tries doesn't cycle the room's shared catch-alls. An opening measured 30.9 s on a quiet machine read 32.5-34 s on a loaded one (`intro.cjs` allows 30 + 2): aim for about 28 s, and take the time out of the narrator's long pauses and a slightly faster read in a script (Blackmarsh's `tighten_intro_narr.py`: pauses held to 0.15 s, 5% faster, loudness kept), never out of the words.
- (the Marguerite's first-room panel round 7, Dec 27 2026) **A locked opening is one locked line and then free hands; back story waits for a Talk; every filled hole is checked; the cut from the opening shows what play shows.** A sequence that says one `lock_input` line holds clicks through every beat still to come (`isLockedMoment`), so Teo's locked line with Odile's back story chained after it held clicks for about 21.6 s: keep the opening to the locked line and one plain beat after it (`after_voice`), and say a person's back story the first time they are talked to (a first `talk` gated on a `*_told` flag). A box an edit merged into sand left a lighter straight-edged patch: put the room's own sand back and add every hole filled in code to `make.py check` with `advkit.edits.seam_report` (the Marguerite's `SEAMS`, Halfmoon's model). A climb whose hands are on a ladder casts no ground shadow (sprite set `shadow: false`); a dusk lighting variant gives the people its light too (`lighting_variants[].sprite_filter`). Far scenery answers an item in the hero's words (`fallbacks.use_item`), never the item's "Hitting that…". And the opening's last shot draws everything play draws at its first frame, the hose included: an intro scene has no tether, so read the game's own and lay it in as a sprite (`build_hose_landing.py`).
- (Follow the Water's first-room panel, confirm round, Dec 27 2026) **A worn thing never vanishes when the hero turns; an item on bare ground answers in the hero's voice.** The buckled machete's side picture was empty (her left hip is the far one side-on), so it popped off her hip every time she faced left or right. Draw the far-side picture anyway and give it `side.behind: true`: it is drawn under the figure, so only what pokes out past the body shows, frame by frame (her sheath's tip behind the seat). And give every item a `fallback` with at least one line that doesn't name `{object}` (or write `fallbacks.empty.use_item`): the engine reads the held item's own line on empty ground after the `empty` pools, and without one the player prints its stock, unvoiced "You can't use that here." (the showcase checklist's "Clicks on nothing" row lists the gaps). Put `talk` in `fallbacks.empty` too: Talk on the sky or the canopy otherwise gets the stock second-person line.
- (the Millpond, Dec 27 2026) **An idle sheet's side row is a planted stance, never a walk frame.** Tamsin's side idle was her walk's pass frame as drawn, the back clog lifted, so she stood frozen mid-step whenever she stopped facing right, and after every walk left once left mirrored the right row. Stand the side row on both feet: if no drawn frame has them, set the lifted leg down in whole game pixels from her own (the Millpond's `planted()` in `build_sprites.py`: the leg on the baseline copied a few pixels behind, a shade darker, the lifted one cleared), and look at every idle row at 4x before the walk sheet.
- (Blackmarsh's polish round 12 and first-room round 3, Dec 27 2026) **A person you talk to every morning is a returning conversation, and no clock event takes them away mid-talk; a body deed in words is a body deed on screen; a jump is drawn as an arc.** Shoes answered one question and left, and the day-one yard call carried him off at about 70 s while the player was still asking: give such a talk `return: true` with a plain goodbye (`CH(..., leave=True)`, Esc's choice), set a flag as it opens and hold the clock event on it (with a time cap, since a click in the room can leave the flag set). "I hang off it for a pull-up" and "I splash my face" were a line and nothing: stage them with his own reach (`TAKE`) or cut them; the told-deed lint now names body deeds (`body deed told`). A leap drawn as two frames held at the top reads as a man hanging up the wall: draw the rise and the fall between them. A line in the hero's voice said with his back to us is said on a pose that faces us, or after it (`play_pose` then a held `sprite_set`), and every prompt has a way out Esc can pick that changes nothing.
- (Halfmoon Ledge's first-room panel round 3, Dec 27 2026) **The hero's stand spot is clear of the creature he stands beside, for every verb and after Undo; the item tip names no side; a detail the words name reads at 100%; secrets are in from the first room.** Every use of the wick box and the oil butt (and the oil death's Undo) left Amos at a spot over Commodore, so each line about the cat played to a hidden cat: give the things around a creature a shared spot beside it (`BARREL_SPOT`), walk on to the deed's own spot only for the deed (`TRAVERSE` with `from_here` and `in_place=True`) and step back after a reach at the creature (`CAT_REACHED`); read a notice from beside it, not under it (a small `look_range` on a spot to its side). "My pockets are on the right" was said while the Items tab sat top-left: say what to do with an item, never where the tray is (the `hud words advisory` lint). A 3-unit grey-blue drip on grey-blue stone was invisible: a pale 4-unit drop on a fixed beat with a splash on the same beat. And `setting.secrets` from the first build (owner, Dec 21 2026), read from order-of-deeds flags the game already sets (up the tower before the cat is fed, the key before the notice, lit before wound, every warning lived through), checked off the route with `metadata.lint.secrets_off_route`.
- (the Marguerite's first-room panel round 2, Dec 27 2026) **In a conversation, Esc means "close this", never "do the big thing". Every person answers a Hand and an item in their own way.** "I'm going down." was the way out, so Esc sent her over the side. Make the way out a plain goodbye, and make the deed a listed choice. A catch-all that names the room ("Teo's boat, Teo's things") will be said to the people in it, so keep catch-alls name-free and give each person their own Hand line and an item line with a `react`. A gate that waits on one question names that question. A talk range larger than the gap to a person's stand spot stops the hero on top of them: check talks from every side (`hero_near` tour stops). A HUD label over a clickable thing moves (`view.name_corner`). A tip never names the tray's side: the tray moves.
- (the Marguerite's first-room panel round 6, Dec 27 2026) **Check a foreground cut-out in every light, and stage a way down off the thing it hangs from.** A `view.foreground` mask is a copy of the painting drawn over the hero; it used to skip the room's ambient light, so at dusk the launch's sill showed as a box of daylight (the engine now draws the room's light over every mask, so check the mask at dusk anyway). Coming down a shot line, Ida was drawn across the launch's hull, the line painted down its face: put the hull in `view.foreground` and fill the painted line's run over the hull from its own planks (`advkit.edits.patch_fill`, row by row), so she comes down the far side onto the line under the keel. A tether laid to the hero's feet goes off the frame when she is behind a sill and below the picture: give it a `via` point with a `when` that holds only while she goes over (set by the pose's step, cleared as the next room opens, never true at rest). An open floor in front of a seated person is fine if it starts more than her own depth in front of their feet; only beside them is wrong. A Move on a thing that moves (a gull, a boat under way) gets its own line, never "That's staying put".
- (the Marguerite's first-room panel round 5, Dec 27 2026) **A conversation is two people facing each other; a way over a ship's side goes out of sight behind it; a narrator's words never come out of the hero's mouth.** Ida talked to Teo from about 130 units off and faced the camera through his whole answer; give each person a talk spot at the floor's edge at their own depth (a `talk_range` under a step, so she walks all the way) and turn the hero toward them once her own line is said (`set_character` facing in the answer's beat, after her words: the Marguerite's `ASK(face=)`), keeping her own lines to camera. Her climb drew her hanging on the inside of the bulwark: find where the painting's way down actually is (here a gap in the bulwark), step into it and go down behind a `view.foreground` cut of what stands in front of it, placed where no floor reaches, so on deck she is never behind it; write the climb's poses and walks flat with `advkit.adventure.CHAIN`. "Teo glances at it, and back to his pump" in the hero's voice was a stage direction: write an aside in the hero's own register ("Both his hands are on the wheel. It'll keep."), and give the two tools a player tries on people first their own lines. A tip read as a UI string ("Talk to me to talk to Teo") goes into the hero's words ("I only have to talk to myself. The line's in my hose."). Lock only the first line of an arrival; the rest is the player's to cut.
- (the Marguerite's first-room panel round 4, Dec 27 2026) **Move on the hero, and on every near thing, says something; the floor's back strip behind people is not floor.** Move on Ida herself walked her to the floor point under her own helmet: behind Teo, the pump's wheel across her. A Move on the hero gets an in-place line, and a Move that walks to a thing's stand spot ends with a short arrival line, never a silent walk. Trim the floor behind seated or standing people (and their props) from its mask and prove it with the whole figure along every walk (`preview-hotspots.mjs … --check --ghosts --walks`), plus tour stops that click the floor behind each person (`hero_near`). A hint names where the thing is ("on Teo's bench"), not who to ask, when it lies in plain sight. In an opening, start a creature's crossing after a grave line ends (`cue: "line:N"`), never through it. And the climb into a dip shows one frame of the deed (a leg over the rail, made in code from frames the hero has) held until the black; the HUD, the item tray and the hover names go down with the black.
- (the Marguerite's first-room panel round 3, Dec 27 2026) **Every verb on far scenery answers where the hero stands.** Move on a thing with no Move answer walks to the clicked spot, clamped to the floor's nearest edge, so a click on the island or a ship on the horizon parks the hero in a back corner, in the props. Give far things a Move answer with `in_place: true` (the room's own Move line), near ones a Move that walks to their stand spot, and film the descent too: a cut from the rail to the splash reads as a jump; two frames the hero already has (a reach, a climb) make it a climb.
- (the Marguerite's polish round 13, Dec 27 2026) **A hose turns where it goes out of the room, never short of it; no line runs plumb; a tour stop's expect is checked when the thing shows.** The wireless room's line hairpinned on the boards a few cells short of the bridge door: carry its turn up into the doorway's dark, so both strands meet at the door. A drop from a porthole rim and a riser up a ladder read as rods: give the drop a bow and run the riser beside the rail, never over the rungs. A float spot in front of a picture the line describes hides it: float lower, under the frame. And a film stop ends when the game rests, so its closing `expect.line` lands after the line has gone on a busy machine: check the line in its own stop with `capture: "on_expect"`.
- (the Marguerite's polish round 12, Dec 27 2026) **Check a line where it starts and ends, in every way in.** A hose clipped where the hero lands (her helmet on the porthole's rim) has no length and vanishes; a hose with a fixed end in open view shows a cut tip; a room with a via set per way in draws them all at once. Land the hero clear of the line's source, start it in the dark it leaves (`tether.from_dark`), give each way in one via with a `when`, and film every arrival, not only the tour's state jumps (`play.cjs --mouse --film N`). A move the words name ("spins me round") lasts long enough to read: five frames at 8 fps is gone before the eye finds it.
- (the Marguerite's polish round 11, Dec 27 2026) **A tether is a drawn thing: its colour and its shape come from the painting around it.** Topside, the hose was the deep rooms' near-black beside Teo's grey coil, and it stood up in open air beside her helmet. Sample a line's colour from the painted coil in each area (`HOSE_TOPSIDE`). Hang it from behind the figure, never standing up beside it (`rest_side`/`rest_behind`). Give every room where it falls a lean or slack, so no rise is ruled vertical and no turn is square. In pixel-art games the engine draws it on the grid with an outline and a lit edge (`engine/pixelTether.ts`). Check every hose room afloat and booted, from every door.
- (Follow the Water's first-room panel round 2, Dec 27 2026) **Every catch-all pool a first room falls through to more than twice has three or four lines, and the things tried first answer in their own words; a shut way the player can see where it goes says so.** One Talk line on five things and one machete line on four of eight tries read as filler on stream: give `setting.fallbacks` and each tool item's `fallback` a pool, and give the room's big things (the tin, the big tree) their own Talk and tool answers, name-free so they can be voiced. A shut way out names its room only once visited (no spoiler for a bolted grille); a lane with daylight at its end sets `exit_known: true` so its pill names the room before it opens.
- (Follow the Water's first-room panel round 3, Dec 27 2026) **What a thing's words ask for, it takes; what lies on a thing, a click on it answers as; a deed the line counts is shown as counted.** The lane strip said "I'd have to cut my way through" and the machete on it said "Save the edge for something in my way"; a Hand on the tin, with the machete lying across its lid, said "Nothing left in it"; "Low strokes" played one swing under a 9 s line. Give every thing whose Look, Hand or Move asks for an item a `use_item` for it (the validator's `item promise advisory` lists them: `tools/lint/item-promise.mjs`); let the thing under a pickup answer as the pickup (an `in_place` copy of its interaction that opens with a `traverse` `from_here` to its spot, so the pose plays where it was drawn); time a counted deed's strokes to the take's own pauses, the deed on the word that says it (Follow the Water's `STROKE_PLAN`); and give each item tried everywhere a pool of three or four catch-alls with its own lines where a line can set something up (`advkit.adventure.item(fallback=[...])`, `thin_pools()`). Say "tap" on a touch screen (`setting.item_tip.touch_text`), keep a one-time tip one time, and never let a hover label cover the pickup it names (both shared now).
- (Blackmarsh's first-room panel round 2 and polish round 11, Dec 27 2026) **A name reveals through the caption too, and a catch-all must fit everything it can land on.** A voice heard through a wall before it introduces itself is its own speaker with no portrait ("Voice next door"), never the character's speaker with his face and name; the reveals lint now reads captions (`metadata.lint.reveals`). A room's item catch-all lands on a cockroach and a mirror as often as on a broken pipe: "On the {object}? This cell has enough broken stuff in it." misfired on both, so write name-free lines true of anything in the room (they can be voiced, too) and give a creature its own `fallbacks.use_item`. A portrait that covers a person standing in the room names its own `side`. A one-off menu's goodbye is `leave: true`, so Esc takes it. In a staged tool use, the tool is rooted in the fist and moves with the arm each stroke (drawn in code from the hand point), or it reads as floating.
- (Follow the Water's first-room panel, Dec 27 2026) **A catch-all never names a state; a way out's arrow and box follow what the player sees.** The fire ring's second Hand, "It's laid. Now a spark.", had no condition, so the bare ring, one of the first things anyone touches, said it was laid; gate a line that says "laid", "lit" or "open" on that state and give the first state its own line (the validator's `state line with no state`, `tools/lint/state-line.mjs`, warns on a catch-all that names a state and can be reached in the object's initial state). Fit a hotspot to its painted thing (`preview-hotspots.mjs --image`; the ring's sat 20 units left). The exit pill's arrow comes from its box (`client/src/exitHint.ts`): a box on two edges takes the one it runs along, a path climbing the middle reads ↑; where that still reads wrong give the object `exit_arrow`. A way out that opens up (the lane once the tops are cut) gets a box over all of what opened (two exits, one `visible_when` each), and a deed that hides one sprite and shows another does both on the strike frame, the new one with `sprite.fade_in` as the old one's `fade_out` runs, so they cross-fade instead of popping. A voiced tip never names a side of the screen (the item tray sits right of the picture or under it). And About carries no maker line; credits say who did what, the agent's foundation once.
- (Halfmoon Ledge's first-room panel round 2, Dec 27 2026) **What a warning says happens, the room shows as it is said; what the hero blames, drips.** "I get the sash up an inch… Spray comes across the floor… I slam it shut" played over a reach with nothing moving: give `WARNED`-style warnings their own deeds at marks in the take (`audio/voice/marks.json`, `SEQ` beats with `at_voice`), here a lifted sash drawn in code shown from the start, spray particles from "Spray comes", the sash dropped with a slam on "shut"; the flags they set are cleared in the last beat (a skip runs the beats at once, so nothing stays up). A Look or a letter that blames a leak, a draught or a smell gets its particle (a drip off the ceiling onto the coat hook). An opening that frames the same shot twice gets a camera move on the second; a beam or glow drawn in code falls off from its source (dithered steps on the game grid), never one flat band to the frame's edge. Keep the card's credits to three or four plain sentences: the story of the owner's fixes belongs in docs/HISTORY.md.
- (Halfmoon Ledge's first-room confirmation panel, Dec 27 2026) **On a phone a talk box lifted off the hero's boots lands on the top of the room, so a line about something up there holds its box low; the hero is where he says the thing is; and a pool is no excuse for a repeat.** On an 844x390 screen the text has a 16 px floor, so a three-line box covers the top third of the picture: the window's Look hid the window and the schooner it described. Give a line about something high in the room (a window, a shelf, a notice) `position: "bottom"` (it then slides aside of the hero instead of jumping over his head), and check every first-room Look in a tour stop with `"viewport": "844x390"`. The first frame after the opening hides nothing the first puzzle needs (his coat covered Commodore's dish: check the start spot against every prop the room's puzzles name, at 200%). An item offered to someone is shown: walk him to them and hold it out on one of his own frames for the whole line (`play_pose` with `ends_with_line`, the person's reaction in `also`), never words alone from mid-room. Catch-all pools are said through before any line comes round again (the engine does it now), but a pool of two still repeats in a minute: give each item two lines of its own before the shared ones and every thing in the first room its own Talk. A drawn state over an arched window is cut to the arch's own opening read from the painting, never a rectangle. A tour stop polled with `capture: "on_expect"` runs the game only 100 ms a check, so a long wait covers little game time: wait out a long timer with `wait_for` first.
- (Halfmoon Ledge's first-room panel, Dec 27 2026) **Every line the player can trigger is reachable, and the first minute's HUD never doubles up.** Move lines on things that aren't ways out used to be dead (the player now walks him over and says them: write one only where Move on that thing means something, "Forty gallons of kerosene doesn't shift for anyone"); give Talk a pool of three or four catch-alls and own Talk lines on the room's big things (one catch-all on nine things comes round three times a minute on stream); a narrator line about the hero is said over the hero, not over the building outside; a long voiced Look is cut into two lines at a pause in its take (`start`/`end` in the takes file) rather than one box over a third of a phone; a tall card cover names its subject's height (`metadata.cover_focus`) so a phone's wide card keeps it; credits name people and services in plain words, never file paths or voice-library names.
- (the Marguerite's first room, Dec 27 2026) **Every view a player stands in has catch-alls in its own world's words; the first room says what the bag is as the first thing lands in it; a goodbye that reads as the way out goes there; scenery on the horizon is answered where she stands; people are talked to from their side.** With no `view.fallbacks` the sunny launch answered in the seabed's lines ("I'll leave that to the fish."), two gulls said only "Gull.", "I'm going down." only got a line, a Hand on the island marched her behind the pump, and Talk to Teo was said to the back of his head; the inquiry's blame was said three times in the first minute (narrator, landing line, first answer: each voice should bring what only it can). Give each view `fallbacks` (look, hand, talk, move, use_item, empty) in name-free words so they can be voiced; a creature with a name answers like the reef's (`advkit.adventure.creature`, stateless); far scenery `walk_to: false`; people a `talk_range`; a goodbye choice gated on readiness walks there (`traverse` `from_here` with the exit's effects in `then`). Engine: catch-alls and plain descriptions now turn the hero to camera like any line of his (`talk_facing`), and the tour can `expect` `facing`.
- (Blackmarsh first-impression panel, Dec 27 2026) **A dissolve blends only when the shapes match: open the next scene pushed in on the same shape.** The door shot's narrow window dissolved onto the whole cell and read as a pale bar over the shelf. Now the cell scene's `camera` starts 3.8x on the cell door's own window and pulls back, so the strip dissolves onto a strip. A fade through black fails the opening row. Also: a sound under the first caption gets the small-speaker check like the music (the bus was 15.6 dB down, nearly silent on a laptop); a named decoration nothing can reach is cut or given an answer; and the hero ends a long payoff turned to us, not standing with his back to us where he knelt.
- (Follow the Water, a playtester, Dec 27 2026) **An answer that says what she holds is gated on holding it; the last, unconditional answer is the deed.** The creek's bananas answered a Hand with "I have some already" as the fallback after the no-machete line, so a player with the machete and no bananas was told she had some. Order a thing's answers as: missing tool, already held (`has_item`), then the take; a Hand that the tool on her makes possible does the take (Follow the Water's `bananas_plant`, staged like the machete use by `pose_props`).
- (Follow the Water, the owner, Dec 27 2026) **What the owner cut stays cut: a polish round never brings it back in another form.** The owner had the crash's grinding engine taken out (Dec 26: light and a bit comic, a putt-putt); two hours later a polish round blended the mountain shot's recorded engine drone into the crash sound's first 1.6 s for a smoother dissolve, and the grind was back ("did you add the sound back to the crash now that sounds like the engine grinding? Wtf"). Before changing anything the owner has ruled on (a sound, a line, a pose, a picture), read its script's comments and docs/HISTORY.md for the owner's words on it; if the panel's fix would undo or soften that ruling, leave it and say so in the round's notes instead. A reviewer's taste never outranks the owner's.
- (Follow the Water, the owner, Dec 27 2026) **A seen danger keeps the hero at a distance: the floor stops short of it while it is there.** The river's fer-de-lance lay coiled on gravel the floor still covered, so a click beside it walked her right up to a snake she had been warned about ("shouldnt be able to walk so close to the snake"). Cut a no-go region round a deadly thing out of a floor variant held while it is there (`walk_area_variants` keyed on the flag that sends it off; Follow the Water's `river_snake` mask in `build_floors.py`, no gravel right of the heap's middle): her whole figure, every walk frame, stays 1.5-2 of her own widths from it (one width still read as close: measure it on the tour's shot), a click by it stops at the edge, and only the scripted warning and death take her closer. Give a never-clicked pass-through prop `walk_to: false`, or the validator measures its stand point on the variant floor and can't reach it on the base one.
- (Follow the Water, the owner, Dec 27 2026) **A room change shows the room he left, then black, then the room he arrived in; never the old room again.** On a first visit the fade up played over the last room's painting (an img keeps its old picture until the new one decodes), with the hero already at his new spot in it, and a `fade_to_black` around a stair or a wall walk came back up onto the last room while the new one was still being drawn. The engine now holds the black until the new painting is decoded, loads the rooms one door away ahead, and drives `fade_to_black` from the main thread's frames (`client/src/roomFade.ts`), so a builder needs nothing; check a game's doors on a busy machine with `node tools/playthrough/room-fade.cjs <id> <view>:<exit>,…` (exit 1 on a flicker), and stage a scripted room change as the fade's black hiding the `set_view`, never a cut timed to a clip.
- (Blackmarsh polish round 10, Dec 27 2026) **A talk spot sends his eyeline to the one he talks to; a stand spot never hides the person who answers; a body that falls clears the furniture.** Clearing a guard's baton put Gus nose to chest with the CO, 170 units from Ruiz, so the talk read as Gus at the guard: stand him in front of whoever stands between (the floor opened between the stools, `build_floors.py`), facing the speaker. The floor point nearest the counter's middle parked Gus square in front of Shoes, hiding the ladle that answered him: a person behind a counter gets a `walk_to` beside him, side-on. A death's flat frame is placed against the room like any stand spot: his boots lay over the bunk's leg, so the Lights Out fall is its own set moved 28 game pixels (`flat_spork`), the other deaths unchanged. A small prop drawn on the floor is the same drawing as the one in his hand, turned (a spork without tines reads as a key); a hand holding something up shows a fist under it. And a tour stop that judges a deed at the thing says `clicks` with `capture: "on_expect"` and a `hero_near`: tour.cjs now plays the clicks, lets him walk, and freezes and checks every 100 ms, so the shot is never the deed played across the room.
- (Follow the Water, the owner, Dec 27 2026) **An exit's box covers the whole painted way out, top to bottom, generously.** The fig's and the crash's left exits started level with the floor and stopped at the frame's foot, so a click on the path's far end, the trail where it bends into the trees or the light gap above it did nothing ("not tall enough"). Draw an edge exit from above the painted opening's top (the sky or light gap a trail disappears into) to the frame's foot, and as wide as the painted path or stair, keeping it off the floor (a click on open floor walks) and off other hotspots (`covered hotspot`). An exit on the right edge also runs low, below where the item column hangs (it starts at about 14% down). Check every exit with `node tools/preview-hotspots.mjs <adventure.json> <view>` against the painting, not only that the box exists.
- (the Marguerite polish round 9, Dec 27 2026) **What the placement test assumes is what the screen draws; a reach for a thing goes past the person beside it; a stand-up has a frame between kneeling and standing.** A top line with a portrait was drawn level with the face's foot while the edge test placed it at the face's top, so on a phone it hung over the hero's helmet (now the words hug the picture's edge at both ends). A pixel card drawn up to 8% over its box spilled onto the button under it, and its "Tap to read" badge covered two rows of letters: the box holds the picture, the badge sits beside it. "I reach for the firing wire" put her glove on Sully's shoulder: aim the reach (`grab_at`) at a point toward the thing, clear of the person. Sully popped from kneeling to standing: a half-rise frame each way, drawn from his own frames in code. A prone hose trail leaves under the hip, not past the feet; a long steep rise from the floor leans (`riseShift`); a glove-tip recolour must leave a sleeve to the cuff, or the arm reads bare.
- (Follow the Water, the owner, Dec 27 2026) **A body never ends a moment cut in two by the scenery.** Polish round 9 dropped her behind the falls' lip plants (`view.foreground`) so she wouldn't fall over them; on the tumble's last frames the fern then cut her body in half, an arm out one side and her hair the other ("the plant is on top of the main character"). A foreground cut is for something she passes behind whole, never for a figure half behind it at the end of a moment: give the mask a `when` her going-over flag turns off (Follow the Water's `falls_going_over`, set as the carry starts) and let her fade into the spray (`traverse` `fade_out`), or route her clear of it. Film the last second at 0.2 s a frame, and give the stop `"foreground_over_hero": false` with `"hero_sheet"` and `capture: "on_expect"`.
- (Follow the Water, the owner, Dec 27 2026) **A held tool drawn in code is one rigid piece on one axis through the hand.** The lane's machete read as hinged at the handle: the code redrew the blade at each angle from the fist's front edge but left the painted pose's own grip end on the body at the old angle, so grip and blade met at a bend. Take the painted tool off whole first (blade, grip and the pommel showing behind the hand, with its outline: `bare_grip()`), then draw pommel, grip and blade along one axis through the fist's middle (`fist_centre()`, `draw_machete()`), the fist over the grip; end the swing on a drawn frame too, never a painted one whose tool has another shape; and check every frame of the swing at 400% for a kink where blade meets grip. A motion smear never touches the tool: thin streaks behind its path with a clear gap, or a solid smear joined to the tip reads as the blade bent there.
- (Follow the Water, the owner, Dec 27 2026) **A swing moves the body and ends where the blow lands; the thing struck answers.** The lane's chop turned only the blade about a still fist, a stretched stick up and a hook down, its tip in the air over the tops, which did nothing and then vanished. Film a deed with real clicks at about 0.08 s a frame and look at each frame at 200%. A stroke is a wind-up on a drawn frame, one short smear frame, a strike with the body leant into it and the blade's tip on the thing, then a follow-through; draw a rotated blade or tool in code from its own colours (Follow the Water's `draw_machete()`), never nearest-neighbour rotated pixels; keep every frame of a swing on one frame size so the feet never shift; when the stand spot is held back by the floor, the body reaches (`lean_body()`), never the stand spot onto the foreground; give the struck thing a shake (frames on its sheet, a `play_animation` with `frames`) and something thrown off it, and the sound and deed on the strike step.
- (Blackmarsh polish round 9, Dec 27 2026) **A prop never blinks out between drawings: carry it through the turn and the fall, then show where it landed (and hear it); one head for a loop; a sleeve on every arm; a box beside the hero ends short of him; nothing of the HUD over a panel; no earlier line over a death.** The spork left Gus's fist on the new turn frame and was never seen again: `build_reactions.py` now draws it in his fist on the turn and the collapse's first frame (a Lights Out-only `collapse_spork` set, drawn only on empty pixels so the hand and leg stay in front), and on the collapse's second frame (`at_frame` 1) a code-drawn `dropped_spork` lies on the floor with a tink (`audio/spork_tink.mp3`, made in code). Dunleavy's three drawings each had their own head, so the 2 fps loop popped and the arms-crossed watch put the cigarette at his jaw: the watch now wears the profile drawing's head above the collar (`one_head`), the hand-to-mouth drawing is pasted 2 columns over so its crown lands on the same pixels (measured on the crown rows), and every cigarette is placed from a lip point measured per drawing, its last paper pixel on the lip's edge pixel (`STICK`), the mouth overlay's points moved with it. The king's raised arm was a bare tube: `build_marsh.py sleeve()` carries the jumpsuit's own sleeve 8 rows up the arm with a hem and adds an elbow crease. Engine and player: a conversation panel moved aside is held short of the hero's figure (`roomBeside`), the status chip fades under a panel, line or portrait as the room name does (tour `clear_of: {"chip": 0}` on a phone stop), and a timed line from an earlier action (Dunleavy's aside after the yard door) is not said over a death staged since. A tour stop that shows a talk spot plays with `"clicks": true`, and a stop's state matches the moment it shows (chow is in the evening; a win card's stop gives the route's score).
- (the Marguerite polish round 8, Dec 26 2026) **A pixel picture is drawn at a whole step of its pixels; a phone shows no HUD under a widget or a line; an afloat touch keeps her body clear of the furniture; the words' blow is shown blow by blow; a long hose run lies slack.** A 2x-nearest Morse card shown at any other size broke its letters: in a pixel-art game the keypad's `reference` now draws at 1x, 1/2, 1/3 or 1/4 of its file on the device with "Tap to read" below 1x, so export clue cards at the size they are read and look at them at 1280x720 and 844x390. On a phone held sideways the items column and the HUD lay over Teo's radio line and the Morse widget: check every widget and every radio line at 844x390 (a tour stop's `viewport` and `clear_of: {"items": 0}`). Placing an afloat spot from the float hand isn't enough: look at where her body lies (a forearm angled down, `dip_float`, lifts her off a bunk's blanket; from the thing's other side her body runs along the keyboard instead of over the case). "Knocks my glove away hard enough to spin me round" needs the other person still where the glove goes, his swat on the word, her recoil carried back a stride and a quick turn (8 fps), then the talk turn; a pose's `then` that goes on into another pose keeps that turn for the last one. A side-on pose prop needs `sprite.side_on` so its hose comes from behind it. A long hose run over the floor gets `tether.slack`; outside, `rest_floor` puts its corner on the seabed. Two fixtures at one depth are drawn one way: keep her clear of the one that isn't foreground.
- (Follow the Water polish round 10, Dec 26 2026) **A long conversation shows that it scrolls; every HUD piece keeps off a death hold; a deed's hands meet what they work on; a tumble never shows an upright frame where it can read as standing.** The player now fades a long choice list's foot with a ▾ while more lies below and pins a returning conversation's way out under it (a phone tour stop can expect `in_view: ["[data-choice-leave]", "[data-dialogue-more-cue]"]`), and the right-click badge and tutorial coach go off with the verb chip in a death hold (`inDeathHold`). A kneel at something the floor can't reach (a fire ring cut out of the mask) still has to put her hands on it: draw the pose prop forward of her stand spot, its crouch on the way down half as far so it reads as a lunge, and put the thing she says she uses in her fist (a code-drawn lighter, sparks on the deed frame). A fall's tumble that passes in front of plants starts on an inverted or sideways frame and never shows its upright, arms-up frame (a reordered sheet, `nell_tumble_over`).
- (Blackmarsh polish round 8, Dec 26 2026) **A held prop goes with the hand or the lips on every frame, and a person wears one jacket through a loop; nothing of the HUD sits under a portrait; a jump from behind shows soles, a gap and a smaller shadow; a turn has a frame between its back and its front; a talk spot reaches the table.** Dunleavy's cigarette hung alone at chest height on the drag drawing (his hand hidden behind the gate's post), and his hand-to-mouth drawing wore a different jacket: drop a drawing whose hand a fixed occluder hides, and build an odd drawing's body from the loop's own (`one_jacket`, the seam under a rail); flip through every column of a loop at 400%, not one. The room name sat clipped under Kroll's portrait in the corner: the player fades it under any `[data-portrait]` now. Lights Out's tucked shins read as short legs standing on the vent: in the air, draw the soles turned up over the backs of the thighs, leave wall under him, and draw his shadow into the sheet, small, dithered (no see-through pixels in pixel art), with the set's engine `shadow: false`; land, then one three-quarter frame before a front-facing fall. A talk spot 200 units off because the floor ends at a stool: cut furniture by polygon and open a notch of tile beside it (re-prove the floor with `--check --mask`). A recorded loop that is mostly bass gets `advkit.audio.eq` before the cut; measure every cue each round, not only the one flagged last time.
- (Follow the Water polish round 9, Dec 26 2026) **Nothing of the HUD over a conversation or a staged death; a worn thing shows on a kneel too; a body never falls over the foreground or into the captions; "the next ten come down" shows more than two.** On a phone the items column lay over Don Tito's question list (the player now hides it while a conversation is open; a tour stop on the open list takes `clear_of: {"items": 0}`), and the verb chip and items came back while she lay still after a death's last line (the player hides both while a death is staged: a `play_pose` or `traverse` whose `then` holds the `game_over`). The side-on kneel's empty side picture dropped her scabbard: give the wearable a `poses.kneel` picture and the kneel sets `wear_pose: "kneel"`, and bake it into any pose prop that stands in for her (played only after she has the thing). The falls tumble ran over the ledge's ferns and head first into the band: route a death fall over open ground or water, its end above the captions, and put the ledge's plants in `view.foreground` so she goes behind them. A line that says a stair collapses needs three or four blocks and a dust puff in the stair's colours, and a "dazed" rest frame needs its eyes shut (a whole-pixel edit of her own frame).
- (Blackmarsh polish round 7, Dec 26 2026) **The frame where he turns holds what the words say he holds; a hop leaves the floor with bent legs; a talk range can stop a walk-up short; a deed's line starts with the reach and lands on its word; a writing line shows the pencil.** The marsh's turn to camera lost the king he was holding up: when a held thing is shown from behind, draw it in the hand on the front and three-quarter frames too, by pasting the raised arm from the drawing that has it (`build_marsh.py` `raise_near_arm()`), and play the turn through the three-quarter frame. A jab with straight legs lifted off the floor reads as floating: a hop is crouch, air with the shins tucked, crouch. A Talk with a person's `talk_range` 60 stopped Gus about 150 units from Ruiz: give a seated person a short range so the walk-up ends at the stand spot. A stand spot asked for "left of the stool" may be the stool itself once the floor mask cuts it out, so stand on the floor's edge beside it. "The mirror drops into my hand" needs the hand to come down holding it on "drops": time the steps from the take's marks (`audio/voice/marks.json`, measured from its silences), not by eye, and start the line with the reach. A letter written over an idle pose needs a writing frame (the pencil on the sheet, the lines growing) and a read-over frame with the writing on it, not a blank sheet. Two palms "meeting" a couple of game px apart read as a gap on film: measure on screen, then move the hero, not the painted person.
- (Follow the Water polish round 8, Dec 26 2026) **Check every screen size you ship, a phone held sideways too; a worn thing stays on through the poses; a one-point walk is a jump; a falling block is the stair's own stone.** Round 7's subtitle code passed at 1920x1080 and broke at 844x390: a pixel-art portrait drawn at whole multiples is never under 1x, so a 198-pixel portrait filled 60% of a 390-pixel stage, and a band tested where it starts, not where the HUD pushes it, sat on the meters (the player now caps a line's portrait at 37% of the picture and scores the band where it ends up; a tour stop takes `viewport: "844x390"` and `clear_of` to prove it). Her scabbard blinked out for every gesture because a side-on pose set read the empty side picture: give each three-quarter pose its own `hip` point and the set `wear_facing: "down"`. `TRAVERSE([(x, y)], …)` with one point stands her there at once, turned to us for her line: use `from_here=True` to walk the step. Pale cubes tumbling down a mossy stair read as dice: draw the block from the painting's own stair colours (a lit top, a face, a crack, moss), the size of a tread, and rest one askew.
- (the Marguerite polish round 7, Dec 26 2026) **An afloat touch has its own stand spot from her float hand; a fixed point beside her is a short sag; no curve handle outruns its stretch.** A tenant touched afloat used its booted `walk_to`, so she floated into the bunk under the blanket's hem and under the piano's keyboard with her glove 170 px short: give every thing she can touch afloat an afloat spot placed from the float set's measured hand (`float_at()`, `advkit.anchors.reach_spot`, the same as `grab_at` on her feet), check it is inside the float column (widen the float polygon, re-prove), and film it with a real click. Any hose via that sits on a lid's or a desk's top edge shows the line coming over it: keep afloat vias low, on the floor at the hole's lip or round under the desk. A resting line whose fixed point is right beside her clip now goes straight to her (`directIndex`); a corner never runs past the point it rises to (`restPastTarget`); Catmull-Rom handles are capped at half their stretch, so a 22-unit lift beside a 300-unit run can't loop into a J; the last stretch never rises above its higher end (no hook over her back). A creature at floor level is touched by a kneel (`TENANT(touch='kneel')`), not by a reach from standing. A reach held through a voiced line holds to the caption's end plus half a second. An arrival into a side door faces the way she came in.
- (the Marguerite polish round 6, Dec 26 2026) **Look at every rest spot with the whole figure drawn; a trailing line never runs past where it goes next; a booted touch shows the glove on the thing; a held reach lasts its line.** Two afloat rest spots fixed in round 5 had their own faults: in the wireless room she lay across the top of both sets, in the music salon she was framed under the gramophone table. A spot chosen from a mask is not a spot looked at: draw her whole prone figure at every `FLOAT_AT` (`preview-hotspots.mjs --ghosts`, then a real click into each room) and keep her lowest pixel clear of every top she floats over. A swimmer's `tether_trail` that reached past the line's next fixed point drew U-turns and hairpins (across a life ring, a steel door, a porthole's glass, a safe dial): the engine now keeps only the trail points short of it and turns the line down under the last one; keep the trail low (never above the clip) so it reads as the hose falling away. A fixed point on the far side of a counter or deck lip pulls the curve under it: put ledge via points on the boards' top, not their front face. A furniture column she floats behind on the way to a thing (the bridge's telegraph) goes in front of her with `view.foreground` under her afloat flag. "I touch it" on a booted Hand needs her glove out to the creature (`TENANT(touch=True)`: a `grab_high` pose, the reaction as the glove lands, `replay_speed: 1` so a second try still reads). A reach whose take is said in a 7 s line holds the reach through the line (the ledger's `LEDGER_HOLD`): drifting back at once rested her glove on the desk's corner.
- (Halfmoon polish round 8, Dec 26 2026) **Lightning lights the sky or the glass, never a disc; a deed ends on the frame where it lands; a pour shows the can over the thing; the line comes where the deed is; a walk ends at the facing the next beat holds.** The rooms' `flash` particles drew a hard pale disc in the middle of the sky and over the window's stonework: give a lightning flash `shape: "fill"` and a `region` traced round the sky or the glass (`_arch()` for an arched window), its `size` the fade in from the inner edges; one polygon over glass a sprite or the lens stands in front of, never two panes split beside it (their inner edges read as seams). Reshelving a book ended on the chest-high reach with the gap still open: end a put-back on a low frame at the shelf's height, the thing shown, then gone as its gap closes on that step (`HIDE` in the step's `effects`). Topped Up played the empty-handed reach and Flash Point held a level can at the stove's front corner: a deadly pour is the tipped can with its lip over the thing (`pour_in(spot, fill, …)`, a stream for the death, none for the warning), the stand spot shared with the sheet's (`clockwork.json`, asserted in the generator), the drip where the lip is. He walked 135 units after filling the can before "A full can": a line about the deed is said where it happens (put the walk away, or after the line). The wake's step-out ended facing right, then popped to camera for the next line: end the `traverse` on `facing='down'` when the next beat faces us. His winding fists sat 3-4 game pixels right of the crank's handle: measure the fists against the handle in a 200% crop of the running game, not the sheet alone. Check a lightning flash with its `every`/`period`/`opacity` boosted through `page.route` (a natural flash is gone before a screenshot lands), and a dropped click right after `?view=` against a real arrival first: the jump runs the opening's locked beats in the room it lands in.
- (Blackmarsh polish round 6, Dec 26 2026) **A deed lands on the wall the words name; one frame per deed; two palms meet on both sprites; a pose's prop leaves with the pose; a drift's region is its whole path.** The left-wall knock was played on the back wall because the side wall was out of reach from the floor: when the words name a wall he can't stand at, play the deed from where he can be (a Gemini edit of the lying picture, the knock from the bunk) rather than on the wrong wall. One chin-stroke frame stood in for eating, reading and tucking a pencil: draw one frame per deed (six figures on one sheet is one call). A palm "to the other side" needs the other person's palm drawn up too (`play_pose` `also`/`instead_of`) and the two figures a step apart. The tray vanished while his arms were still out at the slot: hide a held thing with the step that shows it gone. A reach lifted 100 px off the floor reads as floating: move the painted target to his reach (whole rows, re-tiled) rather than the hero to the target. A `view.particles` drift fades out at its region's edges, so a box round a cigarette's tip shows nothing: draw the region as the wisp's whole path (a wedge from the tip upward) and put it on the `front` layer when it rises in front of a face. A sprite cut 10% small beside the hero on one foot row reads as another scale: read people at their real heights. A turned-away close is fine for the last image; his spoken lines still turn to camera (a frame facing us with its mouth, while a flag holds).
- (the Marguerite polish round 5, Dec 26 2026) **An afloat arrival rests in open water; a line trails behind a swimmer; a reach is the side idle with an arm out; a creature's reaction is never under the hand that causes it.** A swimmer arriving at the room's floor spot lay under a desk, flat on the boards and on the bottom stairs: give each room a mid-water rest spot clear of the furniture (the Marguerite's `build_floors.FLOAT_AT`, read by the arrivals and by the tour's afloat stops, so a state-jumped stop is not a fake bug). A hose drawn in front of a prone swimmer rose ruler-straight from her crown: `tether_trail` lays it back over her shoulders and past her boots behind her, and a floor corner is rounded (`roundTurn`). A standing reach drawn three-quarter popped between her side idle frames: lay the drawing's arm on her own side idle in code (`side_reach()` in `build_sprites.py`; the raised glove the same way), keep the reach out until the basket leaves it, and turn her back to profile after her own line so she isn't square to camera through someone else's. Stand a reacher off so the glove stops short of the creature (the crab's claws-up frame was under it), lift the reach over furniture or come from the side with open water, and draw a "twice its size, prickly" puff in code at that size with spines. A pose object's copy of the hero's tether resolves its conditional `via` points like his (`engine.resolveTether`).
- (Halfmoon polish round 7, Dec 26 2026) **A death beat hangs off the pose's `then`, never a delay timed to it; the deed lands on the word; a thing taken down goes back up on screen.** Four deaths ran the line's pose and a `delay_then` of the same length beside it, so the pose ended a frame early and he stood idle before the card (put the boom, the flash and the `game_over` in the pose's `then`, with `ends_with_line`). "The oil runs down and finds the iron" was said over a pour that showed nothing: mark the words in `audio/voice/marks.json` (from the take's pauses) and fire each deed's sprite or particles there (`BEAT(at_voice=MARK(...))`: a drip, then a flare at the stove; the sash thrown up and the sea coming in; a flare at the reading lamp). A fall anywhere is his own sets in a `play_pose` (Over the Rail: leaning out waving, the cap blown off by `move_object` on "takes my cap", toppling, held under the card; one Gemini sheet). A book taken off a shelf ends its pose shutting it and reaching it back, the shelf's gap hidden on that step (`at_frame`), never the spine popping back as the pose ends. A two-line caption is balanced (`textWrap: 'balance'`), never two words alone on its last row. A HUD pill hides the room-name label it would run into (`exitHintOverName`).
- (Follow the Water polish round 7, Dec 26 2026) **A drink is a pose; a falling stone falls; a moment starts on its words; a crash is light; a portrait keeps its side.** Drinking the boiled water was a line over her standing: a deed on an item needs a `play_pose` on her own `drink` set with the meter and milestone changes on the drinking step (`DRINK_POSE`). "The next ten come down with me" needs two or three blocks drawn in code falling with her (`move_object` with `hide_at_end` and a resting copy shown in its `then`), each resting where she won't cover it once she's down (film it: one block hid behind her head). The falls' edge-out walked for 2.2 s and then stood: play the step on "edge out" and start the crouch in a `sequence` beat at the word (`at_voice`), never at the end of a timed walk. A soft or comic crash is a 5 px shake for 0.3 s, a flash at 0.2 at most, no sparks: leaves and birds carry it. When an engine sound changes takes across a dissolve, lay the outgoing drone's tail under the incoming one (a cos² fade, matched by RMS). A boat in a river needs a waterline: three rows of the hull's foot recoloured in the water's own shades with a broken ripple past its ends. A stand spot for a bank job is on the painted bank, not in the stream: check the boots on the film. Portrait lines (shared player): a speaker's portrait keeps its side for the scene (`stickyPortraitSide`), the band is 72% wide with a portrait (`PORTRAIT_BAND_W`), the words and the face are tested against the hero as two boxes (`portraitBandBoxes`), and the line slides aside only when the words keep a third of the picture; otherwise it stays put (no narrow column). The HUD goes dark with a `fade_to_black` and comes back with it.
- (Follow the Water polish round 6, Dec 26 2026) **A climb goes up the painting; `from_here` walks to the route's last point by the floor; a cut is cut from the thing's own pixels; a portrait leaves the words room; the card follows the voice, not the reading time.** Both ruin stair tries used `TRAVERSE(STAIR_UP, from_here=True)`: `from_here` replaces the route with the floor's shortest path to its last point, so she stopped at the stair's foot while the lines said "three/four steps up"; let the interaction's `walk_to` bring her to the foot and carry her up with a plain multi-point traverse along the painted treads (measured on the painting), and give the walk back down its own route (a one-point route snapped her from the slip to the foot). A stair tumble needs about a second over the whole flight to read. The termite nest's bite drew its rim on the dilated ring round the nest, which lay on the pale roots: take the thing's one big blob and only its painted ink outline as its edge. A kneel's held prop must land in what the words name: measure the hand on the sheet and find a stand spot whose hand point is in the painted water, even if that means another part of the floor (accept the hotspot-centre facing lints with a reason). "I pitch a stone" is a crouch, a wind-up and a throw (`crouch`, `reach_half`, `hand_out`), the stone a sprite that leaves the hand on the throw step and the splash on its landing. The end card now follows a voiced last line by about 0.7 s after its voice (shared player, `captionTime.ts` `endCardDue`), so end a death on her last frame and let the quick deaths' moment end just before the voice (`DEATH(quick=True)`, 0.3 s). A portrait line slid aside keeps at least a quarter of the picture for its words (`slideAsidePortrait`). A climb into a dip to black keeps her last frame (no `hide_at_end`) until the room changes.
- (Blackmarsh polish round 5, Dec 26 2026) **Two hands that meet are on screen together; a tool reaches its target; a held line holds to the end; nobody pops up off the floor; a camera never crops what the line is about.** Gus's waist-high reach ended before Preacher's hand came up (and that hand went to his beard): hold the hero's open palm for the whole beat at the other's hands, both standing still. The mirror's reach stopped short of its screw and the valve's fist grabbed bare brick: measure the hand point against the target and move the spot or lengthen the thing (a hop, a longer chain), and give the tool (the spork) to the frame. The sock's line vanished mid-drag: keep the line until the thing is in his hand, then lower the arm with it. Every kneel and crouch now gets up through a half-rise frame (one drawn in-between, `play_pose` after the pose). A push-in cropped a drone hovering at the frame's edge: ease back for it and move the caption off it. Generic poses for specific deeds (a hair clump from a drain, a form under a door) read as nothing: one sheet of floor-level deed frames with the thing in hand.
- (Halfmoon polish round 6, Dec 25 2026) **A thing painted into the room leaves a gap when he holds it; a prop laid on a surface lies flat on it; a look-range stop is a stand spot too; a line about a finished deed waits for the deed.** The green book painted on the shelf stayed there while he read the copy in his hands: cut a patch of the shelf's own back from the painting and show it with the pose's `also` (back as the pose ends). The dish's slanted kipper reused on the stove stood on its tail at the top's back edge: draw the flat one, on the plate, wholly on the iron. A Look with a big `look_range` stops him that far short on the way, wherever that is (under the reading lamp, over a hatch's glow), and the next Looks without a range are played from there: give small things a short range, or check the stop with `getLookApproach`. "Ninety turns" said on the first turn: put the line in the pose's `then`. A pour shows the can tipped and the stream.
- (Follow the Water polish round 5, Dec 25 2026) **A pose is the hero's size; a line said over a move ends on her face; a held thing is in the hand; the end of a moment meets the end of its line.** Her kneel was read at the standing poses' step, so it drew her head 40% bigger than her idle: read a pose at the step that matches the idle's head (`KNEEL_STEP`) and re-measure every hand point and mouth from the new frame, never carry the old numbers. Lines said over a pose or a walk-in ended side-on with the mouth still: end such a chain on a `set_character` facing the camera, and a line said as she walks in through a door now turns the walk's end (engine). The vine drink reused the bamboo cup's frame: give each deed its own prop in hand. A Hand on a creature reached from 300 px: give it a `walk_to` beside it. A death that ends with her gone (the mud, the river) played at once and left the bank empty for 4-5 s while her line finished: play it late in the line (`DEATH(quick=True)`: `at_voice` from the clip's length), so she goes under as she finishes. A dip to black that starts as the climb ends shows her vanish first: start the fade before the climb's end. A creek line that names the riffle is said at the riffle. A pair of creatures face different ways. The win card's picture is saved at one pixel per game pixel, so the card scales it up hard (a browser keeps `pixelated` for scaling up only).
- (the Marguerite polish round 4, Dec 25 2026) **A shadow belongs to the floor it falls on; a line lies on the floor, never strung across the room; a gesture is the gesture the words say.** A swimmer's shadow offset down to the seabed hangs on the wall indoors: give the view `character.set_shadows` (`{"float": false}`). A hose from the door to a floating diver ran taut over the banister, the tables and the piano keys: `tether.rest` with `rest_floor` (the floor line while she is above it, `when` afloat) and `via` points round the furniture, clipped at the back of the helmet and drawn in front of a side-on swimmer (`tether_front`); a resting line laid sideways past its last fixed point doubles back in a hairpin (the player now stops it there). "I lift my glove" is one raised glove, not a two-armed reach (a surrender); a tap on a teacup is her hand at the cup's rim from beside the table, not at its foot; a pose read bigger than the idle (its helmet 23 px against 18) is re-read at the idle's helmet size. A pin left after a card is taken sits where the card hung, and the hover stops naming the card. A breath said to camera starts facing us, so the figure never pops round.
- (Halfmoon polish round 5, Dec 25 2026) **A one-point `traverse` is no walk; a held pose lasts its line; nothing fades in over what should be behind it; save sheets free of the key's blue.** `TRAVERSE([spot], 1.0, 'walk')` with no `from_here` is a route of one point: the engine puts him there at once (he popped 250 px after the fill's kneel, and to the watch room's arrival in the black, so his first look round played over the dip): a walk from where he stands needs `from_here: true`, and after a room change it should end after the room has faded up. A reach played for a deed and then idle under the deed's line reads as his hands dropping away: hold it for the line (`seconds` from the clip, `ends_with_line`). A cutscene sprite with `fade` shows the painting through it while it fades (the beam through the schooner's sails): draw her solid (`fade: 0`) and let the scene's own fade from black dim everything alike. A keyed sheet keeps the key's navy on its edges unless it is recoloured as it is saved (`advkit.sprites.no_key_blue`; the validator's `key blue in the hero` lint counts it). Measure a raised-hands pose's hand height in a real click against the painted target (the sash's foot), not from the sheet alone.
- (Follow the Water polish round 4, Dec 25 2026) **A drawn mouth takes its own colours; a deed shows its tool in hand and the thing it makes; strike from the thing's foot; a throw is played; one prop, never two.** `drawn_mouth_overlay` takes the darkest pixel near its point, which is the outline, so it drew a black block on her cheek. Pass `colours=` (a dark red inside and a lip) and measure each point on the lips at 10-20x. Lighting the ocote showed empty hands and then a lit torch: draw the stick in her fist on the kneel and swap in the lit one on the deed's beat, with smoke (a small sprite on `move_object`). A chop swung from a `walk_to` 130 units off the clump: walk her to the thing's foot with a `traverse` and back again (Follow the Water's `STRIKE_FROM`). "I throw the coil" with the line simply there: show what she tied first, then throw (the arm up, a `move_object` arc), and show the rest as it lands. A torch planted while she still held one was two torches: plant it on its own beat, where the held one goes. A croc bursting at a statue: her recoil on the burst frame, the jaws behind her.
- (Blackmarsh polish round 4, Dec 25 2026) **A pose's last frame is what the player reads; a helper's default never beats the spot's facing; a drawn pose beats code limbs.** Every caught death ended on the cuffed frame, which reads as him standing idle, so the card looked like nothing happened: end on the frame that says it (hands up, `surrender`). `TAKE_SAID` kept its default facing over the stand spot's, so the spork bend faced away from the bunk. Fists and forearms drawn by code over an idle frame read as flat blocks: one drawn sheet with the hands where the work is, and code only adds the thing held, laid under the fingers. A lift that cuts from before to after is shown in a middle step with the thing in his hands; a loop's frames all wear one head (Tank's glare was another man); a hand-drawn line on a sheet comes off when the engine draws the line, and a pose of two facings holds one.
- (Halfmoon polish round 9, Dec 26 2026) **Lightning lights the glass, not the iron; flames are solid stepped colours; a rise is a frame, not a pop; a line about a prop shows the prop.** A `flash` `shape: "fill"` over a whole window band greyed the lens and lamp inside it and every mullion: trace each pane between the mullions and join them into one comb-shaped polygon (panes hanging from a spine with no width: Halfmoon's `LAMP_PANES`), so one emitter lights them together (separate emitters on one `seed` drift apart: the random point is drawn by rejection, so a different polygon eats a different count of numbers); run a sky's region down to the painted horizon. See-through puffs at opacity 1 still fade over their life and at their rim, so a fire reads as bokeh: give the drift `solid: true` and stack a rim, a body and a core emitter (`FLAME`). Up from a chair is a 0.3 s step on a stoop frame he already has (a kneel's first frame), the chair shown again on that step. A line that names something in his hands ("A full can") is said holding it (`TOLD` with the held frame).
- (Halfmoon polish round 4, Dec 25 2026) **Film every moving thing against what it passes; a walk faces the way it goes; a held tool touches its target; a puff reads against the wall it rises past.** Commodore's `move_object` arc ran through the lit reading lamp's chimney (plot the path against every sprite and hotspot in the room, and arc clear above it); a step back drawn with the walk set facing the other way read as a moonwalk (walk facing the direction of travel, then `set_character` to turn and watch); the fill was a can held at his belt (paste the can on a reach's hands, its spout's lip at the target's measured point); a forearm carried out by code was a flat navy slab (copy a real sleeve column, shading and outline, not the coat's edge); steam in the wall's own blue-grey was invisible (pick a colour away from the measured mean behind it); props drawn `filter: none` stay in the dark room's colours when a lighting variant warms everything else (give them a lit twin shown on the same flag).
- (the Marguerite polish round 3, Dec 25 2026) **A delivery is played, a prone swimmer clears the furniture, a crystal stays in front of what roosts in it, and a helper reads the list it means.** A basket line said "on its way" while the basket popped in at her feet: lower it on screen (`move_object` to the glove's height), step her up to it (`traverse`), reach (`play_pose` with the grab set, the `add_item` in a step's `effects`), step back onto the floor (`traverse` `to_floor: true`), and send the basket up; a sequence's first beat ignores its `wait`, so anything that must wait for the basket goes in a second beat. Afloat she hangs about 80 units over her feet's point, so a way in "along the desk's front, below it" swam her through the wastebasket and the drawers: route a prone swim clear over the furniture, and set `walk_in: false` on an afloat arrival you placed by hand (the walk-in swims toward the floor's middle, up across a table). A creature roosting in a painted chandelier sat over every crystal: cut the hanging drops from the room's own pixels (their glass colour and outline only, never the wall between them) into a `layer: "front"` patch. A frame helper that re-bound its source list (`sully = widened`) then read the widened frame for the crate's pixels and pasted a kneeling shin onto every standing frame: keep the original frame in its own name before re-binding. A hose that rises straight beside the figure meets her at the hanging glove and reads as a leash: rest it further out (`rest_side`, `rest_behind`) so it slants in at the shoulder. A tour stop's own `expect` wins over the drawn set the tour adds for afloat stops (a reach afloat is `grab_float`, not `float`).
- (Blackmarsh polish round 3, Dec 25 2026) **A told deed is held on him for its whole line; a craft shows what it makes; the words and banners keep off his whole figure; one spot per thing.** Ten deeds were said over an idle hero or one short reach: repeat the reach for the line's length with the deed on the middle reach's contact frame (Blackmarsh's `TAKE_SAID`), walk him to the thing first, and turn him to us after. One white cord between claw hands stood in for every craft: draw the fists and the thing each craft makes between them (`build_work.py` `PROPS`). A line or a portrait at the top hid a standing hero's head, and the yard's low lines his feet: with `setting.subtitle_avoid: true` the player now tests both edges against his drawn figure through any camera push and slides the panel aside when neither is clear; the code banner too. A thing's Look and Use must stand him in the same place: give it a `walk_to` and a small `look_range`. A knock lands on the wall, not on the pillow below it: mirror a raised-fist frame in code (copy any lettering back unmirrored). After installing voice takes, diff `voices.json`: an installer that rewrites it silently strips every other line's voice.
- (Follow the Water polish round 3, Dec 25 2026) **A held thing never blinks out; a reach goes where the deed is; a pose ends where the hero then stands; a boat rests in water; the card follows the last word by a beat.** Her kneel and bitten sets draw no torch, so the lit torch vanished as she knelt at the snake: when a pose set can't carry a held thing, put it down on screen (a prop shown in the pose's first step, there to the end). The ceiba tie reached overhead for turns tied at chest height and ended with a `traverse` to a single point, which jumps her there: reach at the deed's height (`hand_out` for chest-high work), and walk there first (`in_place` plus a `from_here` traverse) instead of stepping off after. A launch run in to "the beach" left its hull on the gravel: end a boat's run with its foot in the water and the hero beside it, never across it. Time the dip to a card from the last voice (`max(clip + 0.3, the picture's own time)`), not a fixed wait sized for the worst case.
- (Halfmoon polish round 3, Dec 25 2026) **The deed's tool meets the thing on screen, and what is found is shown before it is pocketed.** The lamp lit from a strike held 30 game pixels short of the burner: a `play_pose` step on a frame leant into the lens door with the lit match at the wick, the flame's show in that step's `effects`. The brass key named in "a brass key" went straight to Items: the book opened, the scissors' snip, the key lying in the slit fold on the word, then the book shut (`add_item` on that step). A crank in his fists must turn: an arm that sweeps round the boss, the handle into his grip, not a stub sliding up and down. A one-point `traverse` path teleports instead of walking (he stood front-on through a cat's leap): give it two points and a `route_facing`. Steam and spit in the room's own wall colour are invisible: a warm pale grey and bright sparks. A CSS `drop-shadow` rim on a hero sprite is mirrored with him and lands on the far side from the light: warm him with `sepia`/`brightness` instead. An odd-width frame padded symmetrically shifts half a pixel when centred: keep the `hands` point on the drawn knob, not near it.
- (Follow the Water polish round 2, Dec 24 2026) **A prop set down stays until the line about it ends; a second try starts where the warning left the hero; a hand-drawn rope wraps what it is tied to; the win card is the last shot.** The bamboo pot vanished from the coals mid-line because it was the pose's `also`: show it with a step's effects, lock the line, and lift it out with a second kneel in a later `sequence` beat (`after_voice`) that carries the deeds. The snake's second try walked her back across the heap to the object's stand spot and then forward again: a death that walks the hero itself is `in_place` (`WARNED(..., death_kw=...)`), so one `from_here` walk starts where she is. A danger cue (`shake` paints a red edge too) goes on the strike step, not the line's start. Rope turns round a trunk sit on the trunk (measured outline), bow at least four game pixels, darken where they go round. The win card's picture is drawn from the finale's last state with `room_as_played` (hero included), particles drawn in code, never a separate painting. Intro mist is a room emitter with `shape: "puff"`, not `motion` squares. A far-off walk (the hero crossing a far bank) is a `move_object` on a small sprite read afresh from the raw sheet at that size, after the hero hides into cover.
- (Halfmoon polish round 2, Dec 24 2026) **Each hand deed its own reach, with the thing in his hands, and over in about 1.4 s.** One chest-high `reach` stood in for ten deeds at the stove, the lens and the shelves: empty hands stopping short of the target, held 3-6 s through the line. Where the floor won't let him nearer (the lamp room's floor ends a stride from the lens), lean him in code from his own sheet: shear the body from the hip in whole cells, carry the forearm out and up (or down to a stove top), fill the sleeve gap with his coat's colours and outline its top (Halfmoon `build_clockwork.py` `lean_reach()`), then paste the held thing at the fingertips (`holding()`: a few-cell glyph or the prop's own sheet). Give each deed two steps (the reach, then the reach with the deed and the thing changed) at about 1.4 s in all (`DEED_HOLD`), the deed on its step, and let the line run on after the pose rather than `with_line`; a pose meant to show reading thumbs a book (shut, open, a leaf lifted) for the line's length. Re-run the mouth-overlay builder for every new set (Halfmoon `build_pose_talk.py`), and look at the stove leg, the table edge and the hand at 200% after moving a stand spot. Props cut out of a painting (an empty plate, an open box) take `filter: 'none'` or the room's sprite filter draws them as a grey box over the very painting they came from.
- (Blackmarsh polish round 2, Dec 24 2026) **A returning conversation needs its leave step in the route; nobody stands over a fixture; a craft faces us with the work in his hands; a deed lands on its word.** Preacher's talk is `return: true`, so the browser route stalled on the reopened talk: give every return conversation a "That's all for now." `choose` step in `route.json` (and in any route a script builds, like `chow_paths.py`); `route-check.mjs` now closes a close-up left from the last step, as `play.cjs` does, so the two agree. Stand spots and the room's start that put his figure over the toilet bowl were moved off it (check every Hand, arrival and pose's end with `preview-hotspots.mjs --stands`), and getting up from a kneel steps him off the bowl. Crafting is a front-facing work-in-hands set (`build_work.py`, drawn from his own front frame) held for the line's length (`voicekit.say_seconds`), never an empty side-on reach. A thing a line says moves ("flops into my hands") moves on that word: a `sequence` beat with `at_voice` from a mark in `audio/voice/marks.json` and a `move_object` with `hide_at_end`. A face at a window leaves after the last line it speaks (a beat `after_voice`), never on a fixed delay. A small part animated in code (a valve wheel) needs a part the eye can follow (a knob going round), not the painting's own cells rotated. A patch stencil must cover every sheet that shows his back (the crawl, the hook, the marsh frames and the win card drawn from them). In a room whose top holds what must be watched (a camera), `view.subtitle_position: "bottom"` keeps lines and portraits off it; while he hides in a pose, `subtitle_avoid` reads the pose's feet (`AdventureEngine.getHidePoseFeet`). A build script that changes folder on import must never be imported by the generator's modules (Blackmarsh's `build_back_patch.py` made `make.py adventure` write the JSON into a nested folder and silently keep the old file: import it inside `__main__`).
- (Follow the Water, Dec 24 2026, the owner) **A pose that changes her height never pops: ease into it and out of it.** Her kneel (61 game pixels against her 89 standing) and her arm-up reach were drawn straight from the stand and back: the owner saw her pop. Ask for the in-betweens on one sheet (a half crouch with both feet flat and no knee down, an arm half raised with the hand no higher than her head; say "NOT kneeling: no knee touches the ground", or Gemini draws a second kneel), with her side stand on the same sheet to read the scale from, and play each as its own short step (about 0.15 s) before and after the pose, never as an extra frame in the pose's sheet, so no `at_frame` shifts and every deed keeps its step. Follow the Water's `ease_poses()` in `build_adventure.py` does it for every `play_pose` from one table (her sets get the `crouch`/`reach_half` set, a pose of props a prop of the in-between at the same spot and facing; nothing next to a fall or a death, nothing after a kneel the game ends on); one pose dict shared by several interactions is eased once. A thing in her fist for the kneel is shown with the kneel step, not the whole pose (`also` floated it at the kneel's hand while she was still coming down). To film a 0.15 s step, drive the clock (`page.clock.runFor(33)` between shots) and click through `window.__playerClick`: an `engine.interact()` from a test never redraws the first step.
- (Follow the Water polish round 1, Dec 24 2026) **Every way between two places is walked, every worn thing is worn, and every line's mouth moves.** A climb into a tree and a hill's steps cut to the next room: play them as a `traverse` on the climb or walk set with `hide_at_end` into the fade, and the way back as an event on arriving with the flag (the player draws an event's walk on Back since this round). "I buckle it on" with nothing on her: a worn thing is a `wearable` on body points measured per frame by the script that draws it (`build_machete.py`; an empty `side` picture for a far hip). A death's line comes first and the fall lands on its word (`sequence` with `at_voice`), never a slip and then an empty room. A pose a line is said over gets a mouth drawn by code (`build_pose_talk.py`; `metadata.lint.pose_mouth.allow` only where the face is hidden). Clean key spill in the save step, never by hand: teal on the shirt (`no_spill`), outline-coloured patches in arm gaps (`no_key_holes`). A thing she kneels to pick up lands under her hands and stays until she has it; move scenery off that spot.
- (Blackmarsh polish round 1, Dec 24 2026) **One walk to the deed; a pose holds until its line is said; the deed is on screen; the open thing is behind him.** Gus walked to a thing's stand spot and then stepped on to where his hand met it (the tray's payment, the basketball, the bribe at the door, the bunk's spork): give each object the reach spot as its `walk_to` (a `walk_to_variants` entry for the state that needs another spot, and `in_place` on an interaction that walks there itself), and the validator's `walk then shuffle` check (opt in with `metadata.lint.walk_shuffle`) names the rest. A crouch, hook or kneel that stood him up after one line while the next was still said now stands until its last line ends (Blackmarsh's `held_pose()`: a `sequence` whose last beat hides the pose `after_voice`), and a talk at a toilet or a slot keeps him kneeling between choices (`start_hiding` the kneel for the whole conversation, `return: true`, `leave` on the way out). A deed the words tell ("a quarter turn", every craft, a spork bent) plays a pose and the thing moving (a three-frame wheel drawn in code, steam particles on the flag). A state sprite cut from a Gemini edit keeps only the cells that changed (above a diff threshold, grown and filled), never a whole box: Gemini re-tones every pixel, so a box kept whole drew the open grille's surround over his legs; and a hole in the floor is `layer: "floor"`. Set `setting.subtitle_avoid` so a line never covers his boots.
- (the Marguerite polish round 1, Dec 24 2026) **A thing worn on the front is on the front; the HUD never covers a danger; the card follows the last word.** A chest lamp measured as the figure's middle sat on her back on every walk away and on her shoulder blade side-on: give the rows facing away no point (an empty row draws nothing) and put the side-on point on the front edge (the `wearable anchor` lint checks both). A thing the player must see at a room's right edge (a warned death's hole, a creature) under the item strip: move it, or `view.items_tray: "folded"`. Once a thing is ready to take, its stand spot is the reach spot (`walk_to_variants` by state), never a walk and then a shuffle. The win card comes 0.6-0.8 s after the last voice, with no no-op beat between. A touch is a touch: a strike, shove or push stands her where the measured hand or hammer face lands on the thing (`grab_at`, the frame's own point), and a reach afloat that the floor stops short glides in and back (`traverse` with the swim set). A pickup shown in the hand plays at full length every time (`replay_speed: 1`). A creature that a line says looks at her faces her on those words (`MOVE_OBJ` `facing` at a `marks.json` mark), and a line that says she saws, cuts or opens shows her doing it, at the spot the pose was drawn for.
- (the Marguerite polish round 2, Dec 25 2026) **A taken thing leaves the picture; a blow lands on painted iron; a prop reads at its real size; a stop that doesn't click doesn't walk.** A pickup painted into a state picture (the open safe's pouch) is cut out into its own sprite, gone once taken. A strike, tap or knock stands her facing the thing it hits from a spot where the hammer meets it (a sheet seen from behind for a wall in front of her), never side-on at open water. A line that names three motions ("knocks my glove away... spins me round... jabs at the charge, then at me") plays three, each on its word; a thing lifted is seen in the hands before it rises. A small prop drawn from its item icon can read as a creature: draw it in code at its size. A pose sheet made from another (a standing reach from the float sheet) keeps the standing sheet's boots. Something put down where she stands is `show_object` with `at_hero`. A tour stop with `capture: 'on_expect'` and no `clicks` runs its steps without a click, so the hero never walks: a stop that judges where she stands clicks and checks it (`hero_near`; with `clicks`, `on_expect` is polled while he walks, Blackmarsh polish round 10).
- (Halfmoon Ledge polish round 1, Dec 24 2026) **Every item deed lands on his hands, on the thing, and the thing answers.** The trim and the fit, the kipper off the plate and onto the stove were said over him standing still: hold a reach (or a kneel) for the whole line with the deed on its second step, from a spot that puts the measured hand on the thing (`reach_spot`), and show what the words put there (the kipper on the stove top, steam off it). A box he takes from opens while he kneels at it (a code-drawn open-lid prop in `also`); a kneel reused for another reach drops the frame that holds the item (`sequence` without it), so he never holds a wick he hasn't got; a stoop held a third of a second reads as a stumble (one frame at 6 fps); a step aside clears the path of whatever leaps past him; lines said at a thing with a painted leg or post beside his hand are said on the reach, not turned to us; a room arrival's first line waits for the fade-up, at the door or stair he came by; and a win's held pose and payoff cutscene end with their last motion (the card within about 9 s of the click).
- (Blackmarsh round 30, Dec 24 2026) **A menu waits for any line still being said; a reach meets what it reaches; a light from above stands behind its subject; a shadow keeps the face's colours; a prop answers the deed; a face pushed in sits on the room's grid.** Two dialogue menus came up over another speaker's caption (two portraits at once): the player now holds every menu while any caption is up (`client/src/dialogueHold.ts`). A ceiling light is out of a standing man's reach: give the death's reach what it needs (the spork in his fist, a hop at the back of the floor), never an arm that stops a head short of the thing. A drone's light drawn in front of the hero greyed his face: draw it behind him (`layer: floor`), widening and dithering out into the ground, and grade a win card's sprites as the view grades them. A crouch "in the dark" keeps the room's grade and drops only its value to the painted shadow's, and stands in that shadow. When a person eats from a tray, the tray empties. A face read at twice the density looked pasted at a 3x push: draw it by hand on the game's own grid.
- (Blackmarsh round 29, Dec 24 2026) **Break a long forced chain with a question; say a warning where its subject is in view; a death replays its warning's staging; a line's words and light agree.** A forced walk to a meal ran 45 s with no click: the guard's call became a choice the player answers (the hero's recorded "Coming." / "Not yet."), the state counted in the answer so nothing is lost if it is left open, and the tip about the man at the table moved into the hall, said over the walk toward him. A face in a small opening read as a smudge at the game's density: read it at twice the density (`metadata.lint.fine_sprites`) and push in far enough that the camera's clamp leaves it mid-frame. A death after a staged warning walks to the same spot and plays the same reach before its flash. "I flatten myself into the dark" needs him low and darker than the room, with the torch seen crossing. A thing the words put on a table is drawn there, and a prop slid to someone stays. A light that seems to come from a moving thing (a drone at the end of a painted searchlight) is aimed where the words say: draw the thing's own light onto its subject.
- (Blackmarsh round 28, Dec 24 2026) **A pose a line is said over needs a mouth, or the line waits for its `then`; a prop is big enough to read; a pixel-art push ends on a whole number.** 22 of Gus's lines played over poses with no mouth art: draw a mouth on every pose that faces us (`advkit.sprites.drawn_mouth_overlay`, the pose-mouth advisory lists what is left) and move a line said with his back to us into the pose's `then`. A 16x6 tray read as a sliver: 30x9 with the thing on it drawn. A deflated ball squashes under the hands where it lies, never lifts. A night face is graded to the light it is seen by (the torch), and a `camera_zoom` of 2.4 in a pixel-art game blurred the game pixels: the player now draws 2 or more at a whole number. A locked stretch of a minute is trimmed at the takes' own word gaps before it costs a credit.
- (Blackmarsh round 27, Dec 24 2026) **A blow is drawn from the body that throws it and lands on the one it hits; a face at a door is read where it shows wide; and a scripted walk is a staged moment.** Tank's swing was a pasted block of forearm thrown from a table away, and Kroll's night face a 5-pixel sliver that a camera push only made a bigger slit: build the arm from the figure's own sleeve and forearm (turned, in its own tones) and walk the thrower to the target before the hit frame; show a face through the widest opening it has (the food slot, not the wired-glass slit). A pickup's or deal's reach lands on the thing's own table, with the thing moving (a tray slid in code, shown and hidden in one move so no state is left). A hover name riding beside the cursor while a `traverse` walks him reads as a bug: the player counts a scripted walk as staged (`stagedMoment(engine, scriptedWalk)`). After a code start, give the password `seen_views` (`password_from_route(..., seen=True)`) so the exit hints know the rooms its milestone has seen.
- (Halfmoon Ledge round 24, Dec 24 2026) **A climax told in pictures is still a locked moment, cutscene and all; a warning or a deadly try is played on the body; and the mouth moves in every pose.** The strike, the lamp catching and the `lamp_lit` cutscene said no `lock_input` line, so a Hand on the log walked the keeper off the lit lamp mid-payoff; the sash, the pour, the reading lamp and the lean were said over him standing to camera, Regulation Fifteen cut to its card with no strike, and every line said kneeling or reaching kept his face shut. Mark a wordless climax `SEQ(..., locked=True)` (a `sequence` with `lock_input: true`: its poses and the cutscene their `then` starts are part of the moment); give every warning and every deadly line `TOLD(set, line, facing)` (a `play_pose` of his own set held for the line, `with_line`) at a stand spot where the set's hands land on the thing, with the fire or the sea the words name as `view.particles` on a flag the death sets; draw a mouth on every face-showing pose set by code (`advkit.sprites.drawn_mouth_overlay`; Halfmoon's `build_pose_talk.py`). Film it with an impatient player: a thing, a way out, the floor and the hero clicked every 0.7 s from the trigger to the card, and no line but the moment's own. The validator's `climax hold` (a win after staging no locked sequence holds) and `pose mouth` (a voiced hero line over a pose with no mouth art) say where, advisory until `metadata.lint.climax_hold` / `pose_mouth` turn them on; `told_deed` on lists every told deed.
- (Blackmarsh round 26, Dec 23 2026) **The pose first, then the line, and the hero turned to us for the last word.** "I slide it over", "I reach up toward the cage", "Two steps in … I back out" and the toothpaste were all said over Gus standing still or with his back to us: walk him there, play the deed (`play_pose` or `traverse`), then the line in its `then`; a closing scene played from behind (the marsh) turns him to camera for its lines with a front frame and a mouth. A death shows its killer (push the camera in on the face at the window, walk the torch onto him). And an exit hint never names a room the player can't reach or hasn't seen yet (the engine now holds it).
- (Follow the Water round 30, Dec 24 2026) **Skipping a line skips words, never the picture; and a thing you can't reach safely is refused, not staged.** The finale's dip waited on the boatman's voice (`after_voice`), and a click that cut the line cut the walk to the launch too: she went into the black mid-stride. Time a closing fade by the clock from the line before it (a `wait` as long as the wave, the walk and a rest, never under the launch's run; the `--showcase` win row accepts it when the waits cover that line's measured clip) and film it with no clicks, clicks on the hero and mixed clicks. When every stand spot clear of a danger is reached by a walk over it (the cane beside the coiled snake), answer the try in place with a line that says why ("The snake first, then the leaves."); a refusal is better than a chop that reads as hacking at the snake. Save every hero sheet through a key-colour sweep (`no_key_blue()` in Follow the Water's `build_sprites.py`: the key's navy left a cap on her crown; the validator's advisory `key-blue` lint), give a reminder that names a far-off pickup a line that fits where it is said (the croc's retreat said "First things first: the machete in the survival tin" at the reservoir), and when a bed's take repeats one call, lay another fitting room's take under it (`under` in `make_recorded_sfx.py`) and measure the finished file.
- (Follow the Water round 29, Dec 24 2026) **A finale, a death and every staged scene is a locked moment, and a danger is met where it is.** A Look on the hero at "Here! Over here!" was answered with her own Look, the boatman's line never came and the card came early: the closing sequence said no `lock_input` line, so it wasn't a moment the player holds clicks for. Mark the lines of every closing, death and staged sequence `lock_input` (`SAY(..., lock=True)`), so a click on the hero or the floor only skips the line and a click on a thing waits (the validator's `--showcase` checklist row for the win). Meet every warning where the danger is: a first Hand on the snake walked her 310 units off to the heap's far stand spot to say "I don't" (stage it in place like the deadly try; the `walk-through` lint's far-danger check). A stand spot never covers a live danger (`walk_to_variants` while it is there), a line about the water is said facing the water (a pose of her own set at that facing, which the line never turns), and a frame built by shifting another never wraps round (`np.roll` put her boot soles over her hair on the torch walk; the `stray-row` lint).
- (the Marguerite round 20, Dec 24 2026) **An after-state line plays what it says, and its stand spots are new too.** "I lift my glove, and he points up the line again" over a still picture, "two loose lashings" over bare plating and Ida standing inside Sully were all left by giving the after-state its words but not its picture: a line that says someone moves gets a `play_animation` `frames` reaction (two frames drawn in code from his own pose are enough: the arm lowered, then thrust up) and the hero's own gesture (`play_pose` `sprite_set`), a named remnant gets a `visible_when` sprite on the flag, and every new hotspot gets its own `walk_to` clear of the people already standing there (run `--stands`). A recorded sound effect is judged by its envelope, not only its loudness: the opening's ship strike swelled two seconds before its peak, sang a held tone and stopped dead; pick the take that hits at once and decays naturally, and cut a held tonal band with an EQ in its `af`.
- (the Marguerite round 19, Dec 24 2026) **After a climax, the room says what is true now.** Every thing in the climax room (the hull, the person, the spot the danger sat) needs a line gated on the climax's flag: the hull's "You could play it, if you had something to say" was still said after the charge was lifted, and the man pointing up the line was a pass-through picture that let clicks fall to it. Give the after-state picture its own interactions (an object, not a prop) and a hotspot where the removed thing was (`visible_when` on the flag and `object_hidden` of the thing: no new state). Test a moment with real-mouse clicks on things, not only on the floor and the hero (`walk_away` clicks `thing`); a short screen (1280x720) for every end card; and a two-line caption in every push-in (a box takes a quarter of the frame, not the 18% one line takes). A small held prop needs its own read at 200%: a 7x7 page with a black outline and dark ink dots reads as a die; draw it in its icon's colours with a soft edge and one line.
- (the Marguerite round 18, Dec 23 2026) **A boat in the sea is set in the sea, and a held thing is in the hand.** The launch at sunset read as a cut-out on top of the water: give a moored boat a sea band coloured from the water behind each column, a few glints on the sun side and a broken, darker reflection under the hull (a stateless sprite shown as she moors), and shade the hull's planks. A page "taken" that never shows in the glove reads as told: show a small held sprite on the deed's frame and hide it in the pose's `then`. Raised arms are drawn as upper arm, elbow and forearm, never a rod, and the other glove leaves the knee. A password's state is the route's own where its code is shown (`advkit.adventure.password_from_route`), never a milestone plus a hand list (POMME held a point and a lamp the route didn't have yet).
- (Follow the Water round 24, Dec 23 2026) **The finale ends on the move, and the card comes in the black.** A dip to black that faded back up on the same shot before the win card read as a bug, and the launch barely moved: run the ride in to her in full view (a `move_object` that reaches the shore), walk her to it (a short `traverse`), then fade and show the card while it is still black. Give the fade's `sequence` beat `after_voice`: a fade timed by the clock after a voiced line ends before the line, and the card waits for the line (timed lines wait their turn), so it comes after the fade is back up. The showcase checklist's walk-out row now fails both (`winFinale()` in `tools/lint/showcase-checklist.mjs`). On the win card's picture, the people do what the last shot showed (the boatman waving, not shading his eyes).
- (Follow the Water round 28, Dec 23 2026) **A walk to a staged spot is one walk on the floor's own path, never a waypoint, and a rope is in her hand on every beat it's talked about.** The snake's walk went `from_here` to a waypoint under the heap, then on to the kneel: right from the left, but from the cane, or where the warning left her, she walked 150 units away and back (a V). Make it one `from_here` walk to where the deed happens and shape the floor so its shortest path goes where you want (cut the mask down in front of what she must pass); `walk-through.mjs` now flags an `in_place` walk whose path takes her more than 1.5 figure widths farther from its end than she started. Standing up again by a heap leaves her legs over its logs: step her back off them (a short `traverse` with `route_facing`) after the recoil. And wading the gully under "Hand over hand" with her arms spread and the line behind her: give every set played on the line a `hands` anchor (the trailing hand while wading), so the tether stays in her grip.
- (Follow the Water round 26, Dec 23 2026) **Every try of a staged danger is `in_place`, the deadly one too, and the reach lands on the thing.** The snake's first try was answered in place but its second (the one that kills) was not, so she walked 210 units off to the heap's far stand spot, back to us, then back round to the snake under the death line: a try that runs its own `from_here` walk gets `in_place: true` on every interaction that plays it (`walk-through.mjs`'s detour check catches the rest). And "I reach for the heap and stop with my hand an inch away" played with her hand on empty gravel and the snake far behind: put her kneel where the sheet's hand point lands on the thing named, and bring the danger to that same end (a slide in to rear at her hand, then home) so the warning, the bite and the words share one spot.
- (Follow the Water round 25) **An `in_place` walk starts anywhere.** The snake's first try was fixed for one start and still walked her over the snake from the river's arrival: a `traverse` with `from_here` in an `in_place` interaction starts wherever she stands, and the engine's path goes only to its last point. Give it a waypoint as its own `from_here` leg (a waypoint inside one traverse is dropped), then the walk on from there, and check it from every arrival and stand spot (`walk-through.mjs` does).
- (Follow the Water round 24) **A scripted walk goes round what stands in the room, a walk to a death too.** The snake's second try walked her through the driftwood heap and stopped her on the snake: route the path in front of the thing's feet (the floor cut round it, so a `from_here` walk's own path goes round), stop short of the danger with it still drawn, and play the strike from her side. Opt in to `metadata.lint.walk_through: true` (`tools/lint/walk-through.mjs`): it reads every `traverse` drawn with the walk set, deaths not exempt, on the engine's own path.
- (Follow the Water round 24) **A recoil is a recoil.** A flinch with a hand to the face read as drinking at the heap: a start back is the upper body leaning away a pixel or two, then a step back, hands empty and down (`recoil_back()` in `build_reactions.py`). Kneel at the danger's own end, facing it, before it rears.
- (Follow the Water round 24) **Kneel on the bank, not in the water; step off what you tied.** Where she kneels to fill, her knees go on the dry edge and only her hand reaches the water; after the knot she steps back off the trunk so the drawn wrap shows. A thing left on the ground glints now and then (a two-frame star in a slow `sprite.sequence`) so a small pickup reads, and two cut logs are never one sprite twice (thicker, slanted, turned end for end).
- (Follow the Water round 24) **A creature's warning moves.** Eyes that only come round read as two dots: let it glide a few cells toward her and back as the warning plays (a sheet per side of the bank), its V of ripples and eyes going with it.
- (Follow the Water round 23, Dec 23 2026) **A deed faces the thing it acts on, from under it.** She stood beside the termite nest facing away and chopped the roots; the liana's rope pose faced the other side of its chop. Put the stand spot under or beside the thing on its near side, pick the sheet for that side, and let the tools catch the rest: the `deed facing` lint (a chop, reach or kneel facing away from its object, from `walk_to`) and `advkit.sprites.check_sheet_facing` (a `_l`/`_r` pose sheet whose head looks the other way; assert it in the sprite build). Show the deed's mark after: crumbs falling, a bite out of the nest (a sprite drawn on the painting's own pixels).
- (Follow the Water round 23) **A hand-over is handed.** "Here, take a tortilla" with nobody moving read as told: the giver holds it out (a reaction frame drawn in code), she steps over and puts her hand out, and the thing crosses between them (a `move_object` as the giver's hand empties). Put her own `play_pose` before another character's reaction pose in the same effects (the order the reactions use).
- (Follow the Water round 23) **A warned danger shows itself on the warning.** The snake's first try only warned, but in words: the panel read it as a first-try death. Make the warning visible (the creature rears, a tongue flicks: a one-shot `play_animation` of extra columns) and her flinch back (`flinch` set), so the second try's death was seen coming.
- (Follow the Water round 23) **A warning is played facing us or the danger, never her back.** At the croc's bank she faced up the screen for about 4 s under the caption; turn her side-on to the danger and back to camera once she steps off.
- (Marguerite round 17, Dec 23 2026) **A locked moment holds every click, not only exits.** Mid-climax a click on the water answered "Teo's rule…" and a click on Ida her own catch-all: only clicks that would walk her were held. The engine now holds every click path during `isLockedMoment()` (floor, water and the hero skip the line; items only go in hand; examine, hints, ☰ and the double-click exit wait), and `play.cjs` `walk_away` clicks the exit, the empty floor and the hero in turn, failing on any line that isn't the moment's own.
- (Marguerite round 17) **A held reach reads; a snatch doesn't.** A grab whose deed lands on the first frame reads as the page vanishing: hold the reach about 0.8 s (`at_frame`), then the deed. A Talk on a small creature is said from the Hand spot, facing it (the crab: she lay across the pedestal from the Talk range's spot), and a sprite in the sea at sunset is drawn behind the sea band (list the band after it) with an uneven waterline.
- (Marguerite round 16, Dec 23 2026) **Test a climax the way an impatient player plays it.** Every line `lock_input` was not enough: a pose between the locked sequences (MARCHAND tapped out, its `then` starting the next) and a locked line waiting behind the line being said were two gaps a click walked her off in. The engine now counts both as part of the moment; give the route's keypad (or the step that starts the climax) a `walk_away` `{exit, until}` so `play.cjs` clicks the way out every 1.5 s to the last line and fails if the hero leaves.
- (Marguerite round 16) **Payoff frames carry what the hero wears.** A pose object stands in for her and draws no wearables, so the breastplate lamp vanished on every payoff frame: draw it on the sheet. An arm drawn in code is shaded and ends in a glove, never a flat plank, and the thing a line says she looks at ("He spoke it here") is held up where she can see it on that word.
- (Marguerite round 16) **A dark sprite on a sunset is lit from the sun behind it**: a warm rim on the edges facing the light and the blacks lifted toward the sky's hue, with a waterline where it sits in the sea; and a push-in leaves every face it frames whole (Ida's head was cut at 1.7). Every open-water room takes the dusk light at dusk, not just the ones on the route.
- (Marguerite round 16) **Passwords start where the route is**: a code's state is its milestone plus whatever the route holds there (items, the flags of tips heard), or the player starts short (POMME without the lard, SEALED without the Morse card).
- (Marguerite round 15, Dec 23 2026) **A climax holds the room until it is over.** After the Morse solve she could walk off, and W-H-O, MARCHAND and the lift played at the funnel. Make every line of a staged climax `lock_input`: the sequence becomes a staged moment (`engine.isLockedMoment()`) and a click that would walk her off is held until it ends. play.cjs now waits for a keypad's moment to finish and fails a step that leaves a room mid-moment (`leftMidMoment`).
- (Marguerite round 15) **A secret is off the winning route.** "A breath from 1901" was on the route (every first play found it), "Played fetch" was the only way to a counted keepsake and "A full net bag" repeated the keepsake count. Read secrets from off-route, inconsequential flags and set `metadata.lint.secrets_off_route: true`: route-check fails on a secret the route finds.
- (Marguerite round 15) **A payoff the hero narrates is played on her body, beat by beat.** "I run the knife round the wax and lift the lid … I fold the silk … and tie it" over a still figure read as told. Draw the handful of frames in code from her own kneel or idle sheet (`build_payoff.py`: a canvas widened for a reaching arm, the hand point measured, the hose anchor kept), play them as `play_pose` steps, and time each to a mark measured in the take (ffmpeg's silencedetect gives the pauses), with the score and the item on the frame that shows the deed. A line that says another character does something ("Odile unties", "Sully takes off his cap") shows it too, and a small deed far off gets the camera.
- (Marguerite round 15) **A tour stop that Hands or uses an item plays through her clicks** (`"clicks": true`): run on the engine she stays where the state left her and the shot shows a reach a body length short (the grouper, the crab, the puffer). tour.cjs now warns on such a stop without a `clicks` key. And a reference picture drawn smaller than its file loses whole columns of its letters under a pixel-art stage's `pixelated`: the widgets draw it smooth.
- (Marguerite round 14, Dec 23 2026) **A milestone's goal holds only what every route has.** The proof's first segment never stopped: its shortcut gave the photograph, which one route skips, so a player who came in without it never met the goal and the search ran the whole ship. Check every `dev_skip` with `--emit-skip` (its "route-specific" list) and give optional things through the password's own `effects`, never the shortcut; then `--profile` shows the segment stopping at its milestone.
- (Marguerite round 14) **Afloat is off the floor.** A prone swim drawn with its belly at floor height reads as crawling: lift the body 20-30 units over the floor and leave its shadow on the floor (`shadow.offset_y`), so the gap shows.
- (Marguerite round 14) **Nothing you click twice lies under the hero.** The boiler tin couldn't be clicked again while she stood over it at its own spot (play.cjs --mouse found it); a tenant's reaction played under her body. Put the stand spot beside the thing and turn on `metadata.lint.stand_over` (`stand over`, `reaction hidden`).
- (Marguerite round 14) **A hose facing us comes down at the side.** Facing toward or away from us, a line dropped straight under the clip comes out between the legs: `tether.rest_side` lays it down at the side it comes from.
- (Marguerite round 14) **A told deed is held for its words.** A reach that drops after 1.4 s of a 13.7 s line, a "brace my boots and lean" while she stands still: time each step to a mark in the recorded line (`audio/voice/marks.json`, `voicekit.marks`) and put the deed in the last step. Loops under 40 s come round too soon: play on and jump back inside one take (`recorded_loop(jump=)`).
- (Marguerite round 13, Dec 23 2026) **Words in a pixel-art close-up are pixel words, shown at a whole multiple.** A close-up's labels drawn in a smooth TrueType font and shown at 720 px (a non-integer step of the 480 grid) read as smudged type: draw them with `advkit.pixfont` on the game grid, and the player shows a pixel-art close-up at a whole multiple of its grid (`closeupPixelWidth`).
- (Marguerite round 13) **A reach is played, from where the hand meets the thing.** "I reach for the top crate… I snatch my glove back" said a body length away, facing the camera, read as told: put the stand spot where her grab set's hand lands (`advkit.anchors.reach_spot`) and play the reach, the thing's reaction on the reach step. The `told deed` lint's `reach out of range` rule finds the rest.
- (Marguerite round 13) **A path never crosses the furniture, afloat or scripted.** The purser's afloat way out swam her over the desk: list a room's solid furniture once (`metadata.lint.solid`, also the float masks' exclusions) and the `path through solid` lint checks every floor and scripted walk against it.
- (Marguerite round 13) **A collection the player can't see isn't one.** The keepsakes were found only by a player who asked Odile: a character names them unprompted on the way in, and each pickup says the count in the journal ("Four more down here."), read from the items held, never a counter flag (`set_flag` `add` is for showing only: the soft-lock search refuses a counter a condition reads). Secrets (`setting.secrets`) read the flags the game already sets, named by the deed.
- (Marguerite round 12, Dec 23 2026) **A line that says the light, shows the light.** "My lamp makes a white room in the dark" over an evenly lit hold read as a lie: grade the room dark and give her a light that goes where she goes (`ambient_lighting` light `follow: "hero"`, `blend: "screen"`).
- (Marguerite round 12) **A hose ends at the body, from whichever side.** Swimming toward its source, a line clipped to the back of her helmet ran behind her outstretched arm and seemed to end at her glove: give the prone sets a point under the waist and name it `tether.front_anchor`.
- (Marguerite round 12) **A button offered must be safe to press.** A Boots off button on every open-water screen whose second press killed read as a trap; offer a dangerous act only as a deliberate act on the thing (a Hand on herself), warned first.
- (Marguerite round 12) **A trip made six times is quick after the first.** Once a crossing has been played both ways, later ones are one click and a dip to black that ends in the same state.
- (Marguerite round 12) **A blow on a thing is not damage to her.** A shake's default red edge on the bell's ring read as her being hurt; give a struck object's shake a pale `color`. And check stand spots with the opt-in `metadata.lint.stand_spot_over`: a reaction played behind her back, an arrival off every floor (she came back lying across a table).
- (Marguerite round 11, Dec 22 2026) **A hero who moves two ways needs a stand spot for each.** Afloat Ida took the galley crock's booted spot and lay with her helmet in it; booted she covered it. Give such a thing `walk_to_variants` (`[{when: [booted], walk_to}]`), the afloat spot placed from the prone sprite's measured glove tip, and shoot both.
- (Marguerite round 11) **A bell rung by a line is struck on screen.** "I swing the hammer" over Ida standing still read as a sound effect; play her strike sets with the bell on the blow's step and a shake or particles on that step.
- (Marguerite round 11) **Keep a build input out of the game's folder.** A sheet only another script reads (a reaction sheet's source frames) goes in `sprites/source/`, never under an `unused-files` accept.
- (Halfmoon, Dec 22 2026, panel round 23) **Hands on the thing, measured, on every frame.** The crank turned in a circle beside his fists and his fists rested on a rail he said he gripped: draw the pose's hands where the thing is (the crank's handle in his fist, the rail's bar through both fists), write the hand point per frame into the sheet's `anchors` (`save_sheet(..., anchors={"hands": pts})`) and give `metadata.lint.pose_hands` the thing's point, so the validator places each frame where the pose is played and warns on a miss (`pose hands`). A turn the line counts ("Ninety turns") loops for the whole line (`max(turns, clip_seconds(line))` with `with_line=True`).
- (Halfmoon, Dec 22 2026, panel round 23) **A one-shot sheet holds its last frame: end it on a picture.** The schooner going about ran off to a lantern speck on her last frame, and the speck stayed in the glass; end a `loop: false` sheet on the thing itself (her held going about) and hide the object when it should go. A beam on the water is one clean flat ellipse, not speckled rings; a lit or fixed lens is filled solid inside its shape (a `glow` round a speckled mask draws speckled rings).
- (The Tinker, Dec 28 2026, the owner) **A room's bed is a recorded take or nothing, never filtered noise.** Seven beds made in code from band-passed noise and a hum played as static under the Tinker's rooms ("sounds like shit"); they were cut, and the music carries those rooms. Hear any bed on a small speaker before it goes in; where the music carries a room, accept `--showcase`'s room-sound warning with that reason rather than fill the room with noise.
- (Halfmoon, Dec 22 2026, panel round 23) **A bed has no hole and sits where it is heard.** The gallery's take died away at its end and the mirror doubled the gap: a 17 dB, 3 s hole every loop. Trim to the steady part, run every bed through `advkit.audio.steady` and `make_loop`, and read the finished file back with `wrap_report`/`wraps_cleanly` (the build stops on a click or hole at the wrap); room beds land about -34 heard (inside `TARGETS`), not at the floor of the range under music.
- (Follow the Water round 20, Dec 23 2026) **The hero acts through her own call, to the card.** On "Here! Over here!" Nell stood idle with her arms down while the launch ran in: repeat her wave (or held pose) as `play_pose` steps long enough to cover the line, the run and the dip to black, and leave the return to idle in the pose's `then` under the card. A boat that comes in stops in the water with a band of it under the hull, never on the shore.
- (Follow the Water round 20) **An impact is seen, not only heard.** The Cub went into the canopy with a small shake: give the hit a full-frame flash (an intro `shade` from 0.7 to 0 over a third of a second), a stronger shake, a burst of particles in colours that stand out from the ground they fly over (pale lime leaves and pale splinters over a green canopy; canopy green on canopy green is invisible), and a camera push-in ending on the impact so the thing that hits reads larger.
- (Follow the Water round 20) **What the words call a pile reads as that pile, and leaves something when cut.** Two crossed sticks read as an X, not fallen treetops: one sprite of three or four uneven crowns, mostly leaves, at angles; once chopped, two short log sections pushed to the lane's sides. A chop the line calls "low strokes" is drawn low (the overhead chop sheared down about the fist in code).
- (Follow the Water round 22, Dec 23 2026) **The pose is still up when the deed lands.** Nell raised the signal mirror for 2.6 s and the flash came after her 7.4 s line, with the mirror down: fire the cue at a mark in the take (`at_voice`, `audio/voice/marks.json`) and hold the pose from the same mark (`MIRROR_HOLD`); the validator's `pose before cue` reports it.
- (Follow the Water round 22, Dec 23 2026) **Walk the route hungry.** A meter that only drops (Energy for each climb and crossing) can run out on the direct route of a player who eats nothing, and the proof holds the meters full, so it never sees it. Count the route's drains against the start, and put a plain food or a one-shot refill (a person who feeds her once) before the step that would empty it; every food a sprite that reads as food.
- (Follow the Water round 22, Dec 23 2026) **A deed with a thing shows the thing.** Cutting a vine: reach where it hangs, show the cut length fall, then show it carried (coiled over her shoulder) before the item lands in Items. A finishing pose per beat, the item on the last.
- (Tilly round 3, Dec 28 2026) **A click on a thing during the opening's locked line is held too.** It landed on the line's input lock, which only skipped the line, so a child's click on the shelf during "Okay, Tilly. Think!" was lost; the player now holds a click on a thing (not the hero) under a locked line of the opening and plays it once the moment is over (`lockedLineHoldsClick`). Check with `play.cjs --early-click <thing>:auto:line` (or `:hand:line`).
- (Follow the Water round 22, Dec 23 2026) **An early click of any verb waits for the opening.** A Look answered in place used to be said before the opening's own first line; every click in a staged moment is held now. `play.cjs --early-click <thing>:look` checks it.
- (Follow the Water round 21) **A staged opening holds a click that would walk the hero.** A Hand in a pause of the opening's locked lines used to walk her off and bring the seated pose back where she stood; the player now holds it until the moment is over (`isLockedMoment`). Check any opening with a pose or walk with `node tools/playthrough/play.cjs <id> <out> --early-click <first pickup>`: the hero is drawn once, never moves while the moment is locked, and ends at the thing.
- (Follow the Water round 20) **A click is never dropped without a word.** A click on a thing during a scripted walk (a `traverse`) is held and played as the walk ends (`client/src/heldClick.ts`); a line that tells the player to do that very thing is then guarded on it not being done (`conditional_effect` on `not_has_item`).
- (Follow the Water round 19, Dec 22 2026) **A thing that comes to the hero stops clear of her, and she faces it.** The launch's run ended over Nell's own feet and she signalled it facing us: walk her to a mark first (`traverse` `from_here` in the scene's `sequence`), end the `move_object` path in front of her, and play the gesture (`play_pose` facing) toward it. The opt-in `move_near` lint (`metadata.lint.move_near: true`) flags a run ending on the stand spot and a pose facing away from the thing.
- (Follow the Water round 19) **A prop sits in the painting's light and is used from where it hangs.** Fallen tops lit brighter than the lane read as pasted on, and a bunch chopped from the ground read as nothing: grade a prop to its spot (seat it in shadow, `sprite-light`), stand the hero under a high thing and play the reach up, and leave what the deed leaves (cut debris shown by `visible_when` on its flag, the bunch with a hand gone).
- (Follow the Water round 19) **A held thing is held out, not drawn up the arm.** Side-on, a torch drawn on the hanging arm read as a stick on a sleeve: give the worn item carry sets (`wearable.sprite_sets`, an arm raised ahead) and clean a flame's fringe only in its own columns, never the figure's skin.
- (Halfmoon, Dec 22 2026, panel round 22) **One thing, one sprite on screen: stage sprites hide each other.** The schooner's stage-3 sprite stayed in the lamp room's glass under the turned ship once the lamp was lit, two ships in one window; give each stage a `visible_when` that forbids the later stage's flag and the payoff's flag, and show the payoff's sprite after the flag that hides the stages (`validate-adventure.mjs` warns: `stage sprites together`, `tools/lint/stage-sprites.mjs`). And grow what the words grow: a ship "in the white water now" is drawn in it, a step bigger each stage, until her sails and hull read.
- (Halfmoon, Dec 22 2026, panel round 22) **A light that comes on lights the hero too.** The lit lamp room kept the dark room's sprite filter, so the keeper stood navy beside a gold lens; a lighting variant takes its own `sprite_filter` (`view.lighting_variants[].sprite_filter`), warm and brighter while it holds.
- (Halfmoon, Dec 22 2026, panel round 22) **"Both hands on the rail" puts both hands on the rail, and a deed's thing is seen arriving.** Walk him to the thing and hold a reach on it for the line (`ends_with_line`), never a line said standing off; turning a crank is a looped cycle round its knob, not one lifted frame; a catch fished up is drawn on the hook as it comes out, and the line it hangs on is lighter than the dark it runs into.
- (Blackmarsh round 24, Dec 22 2026, an independent panel) **Every deed the hero's words tell plays on him, the climax's first.** The valve turned and the padlock sawn were lines over Gus standing idle, and so were eight route deeds (a tray, a drain, a soak, a stash): make the missing poses in code from his own frames (a reach's closed fist with the tool drawn across it, a kneel's arm moved), place each from its sheet's hand point, the deed on the step where the hand closes (`at_frame`), the sound on each stroke, and turn on `metadata.lint.told_deed` and `told_pickups`.
- (Blackmarsh round 24) **A death shows the person who causes it, beside the hero.** The detector death cut to its card with Gus mid-floor and the CO at his post; walk him into the danger first (`traverse` `from_here`, the `CAUGHT` pose in its `then`) and bring the person to him (`move_object`), or light him from where the person is (a guard's torch through the window).
- (Blackmarsh round 24) **Test with the real mouse after a dialogue choice.** A second Talk on the same person, clicked while the answer was still said, was read as "next line" and did nothing; the engine-driven route never saw it. `play.cjs --mouse` before every panel round.
- (Follow the Water round 18, Dec 22 2026, the owner) **A pickup lies in its container, and her hand closes on it.** The machete said to be "in the survival tin" lay level on the tin's far rim, outside it: lay the thing inside the painted opening (a whole-pixel shear to tilt a code-drawn sprite, never a resample), its handle over the rim toward where she kneels, and place it from her kneel's measured hand point at the spot the engine really stands her on (`getApproach`: a `walk_to` on the floor's edge can snap inward), then film the take at 300%.
- (Follow the Water round 18, the owner) **Her mouth moves on every pose she talks from, the first one most of all.** The opening's first lines were said from a seated pose with no mouth: give each pose set she speaks from a `talk_overlay` (`advkit.sprites.drawn_mouth_overlay`, measured on the face at 24x, colours from her own lips) and reuse that pose where she comes round after a collapse.
- (Follow the Water round 18, the owner) **Held things sit in the hand on every facing, and arrivals come from where the world says.** The torch, one picture for every facing, floated over her chest: draw a held picture per facing (wearable `back`, `side`; the `wearable anchor` lint flags one drawn over the body), and the launch, which came in from the left edge, comes from the river's bend in the picture's middle, growing through drawn sizes (`move_object.size`).
- (Follow the Water round 18, the owner) **A blocker you clear is a proper picture, a step apart from the scenery.** The code-drawn fallen tops read as a smudge: one Gemini sprite (on #0000FF, the room and her sheet attached for grid and scale), read at its game size and graded to the room's light so it stands out only a little, placed where her stroke lands.
- (Halfmoon, Dec 22 2026, panel round 21) **A deed told in a line is shown for the whole line, and nobody announces what they can't see.** The keeper lifted his hands for 2.4 s and stood idle through 6 s of "Down the tube, a feel for it, and up she comes, slow. The winding crank."; hold a pose drawn for the deed (the twine running into the tube) for the line, `ends_with_line`, with the item given on its last step (the opt-in `pose short of line` lint finds the rest). And a timed event that reports a sight (the matches stopped steaming) says it only in the room it is seen from (`view_is`); elsewhere the hero wonders and goes to look, while the state changes either way.
- (Tilly, Dec 22 2026, the owner) **A figure leaving through a door is drawn whole and fades; nothing in the room cuts it.** Tilly's walk-out drew the door's rim in front of her feet (`traverse.front`), so she lost her shins at the rim and popped out of sight, and Biscuit trotted under the same rim as a ghost and blinked out in three frames. Give the hero's exit `traverse` a `fade_out` (seconds, with `hide_at_end`: drawn on top of the room, no flash after) and fade a pet's or person's own sheet smoothly into the doorway over at least half a second; film it at 10 fps and look at every frame at 200%.
- (Halfmoon, Dec 22 2026, panel round 20) **A pose held only to cover a line ends with that line: `play_pose.ends_with_line`.** The keeper's book pose ran 17.7 s for his voiced line; a player who skipped the line watched him hold the book in silence for 11 s more. Any pose whose `seconds` is the length of the line beside it takes `ends_with_line: true` (its step deeds and `then` still run); turn on `metadata.lint.pose_outlasts_line` to find the rest.
- (Follow the Water round 17, Dec 22 2026, an independent panel) **A stand spot is chosen, never left to the floor snap.** Don Tito's talk spot fell inside the cut of his smudge fire, so the snap stood her on the stones over him; floors are cut from a thing's top to the frame's foot (rule 16), and the generator now fails when a snap moves a spot more than 40 units (`snap_to_floors`): give the spot by hand, on its floor.
- (Follow the Water round 17) **Every told deed shows its thing, and the panel's shots prove nothing about a pose that ended.** "I stand the green bamboo in the coals" knelt at an empty fire (a steaming cane drawn in code, shown for the kneel with `play_pose` `also`); "the flame leans into the dark, hard" held a flame standing straight up (a leaning flame sheared in whole pixels). Film the step (`play.cjs --film <sid>`) before fixing or dismissing a told-not-seen report: the vine drink and the termite heap were staged, but over before the panel's shot.
- (Follow the Water round 17) **She talks to camera through other people's reactions.** A Look whose thing reacts (`play_pose`, `hide_player: false`: the snake lifting its head) left her in profile, because any pose held the turn; now only her own pose holds it, and she turns once it has played out (the engine). A scripted walk that ends beside a line names its `facing` (the ruin stair's back-down ended facing up: `route_facing` for the walk, `facing: "down"` at its end).
- (Follow the Water round 17) **Food in plain view on the main route's hardest stretch.** Energy reached one square at the gully on the shortest win with the only nearby food a dialogue choice; a visible sprite food on the way (Don Tito's tortillas) fixes it without a hint.
- (Follow the Water round 17) **A thing drawn in front of a speaker is not on his line.** The finale's boatman "shading his eyes" stood behind the smoke column, his launch's hull on the gravel: set what the line describes clear of particles, on the surface it is said to be on.
- (Halfmoon, Dec 22 2026, the owner) **Furniture stands on the floor: a base, a contact shadow and the floor's perspective, judged at 300% in the game.** A bookcase merged into a room from runs of a masked edit's columns had no plinth, a foot that stepped up over its right third and floated, broken shelf boards at each splice and no shadow; at 1x it passed, at 300% it was plainly wrong. Draw a piece of furniture whole, never spliced: redraw the whole room in one call with the built room attached as the example ("keep everything identical, change only …", its place as frame fractions by a feature already in the picture, such as "under the right edge of the window's arch", since Gemini draws furniture wider than asked), asking for a plinth or feet resting on the boards in one line, a contact shadow along it and the room's perspective. Read it on its grid and compare every other feature with the old room (a whole-cell offset is moved back, never resampled). Then cut it from the floor to its foot and shadow, and move any reach spot so he stands a step in front of it. Check its top too: a top lit the colour of the window above it reads as the window running into the furniture (give it the wood's own browns with a lit lip), and every shelf front and the foot must be exactly level. When no re-prompt can be made, mend the drawn piece in place in whole game pixels taken from the painting itself (Halfmoon's `build_room.py` `fix_case()`: a wrong-coloured surface mapped by brightness rank onto the same material read elsewhere in the room, so its brushwork becomes grain; a proud edge pulled back with the floor beyond carried over it; a dithered contact shadow under the foot). Never redraw it flat in code: a case drawn straight on in clean flat colours with a crisp black outline read, at 300% beside the painted lectern, as an icon pasted on the painting. And a slope that follows the room's perspective (a near end, the top seen from above, lines rising toward eye level) is right; level only what the perspective doesn't explain.
- (Halfmoon, Dec 22 2026, the owner) **A prop drawn in code onto a painted machine is centred on the machine's own axis, measured, not placed by eye.** The lens clockwork sat 10 game pixels right of the pedestal's centre line, half off the bell: read the axis from the painting's outlines (the bell, the collar, the column) at 8x with a ruler, centre the prop on it inside the part's outline, and read every stand spot and hotspot that depends on it from the script's own output (`clockwork.json`), never a hand-typed copy.
- (Blackmarsh, Dec 22 2026) **A person's catch-all answers on screen too.** "Tank chews, swallows, and says nothing" was said for every item Tank had no line for, over a still bust: give each catch-all line its reaction (`fallbacks.use_item` entries as `{"text", "voice", "react": {"frames": [...], "fps": 3}}`, ADVENTURE_SCHEMA → Objects → fallbacks), so whatever the player offers, the person moves. Look for the reaction frames a sheet already has before drawing new ones (Tank's glare and laugh, Shoes's ladle, Preacher's hand to his beard were all on the idle sheets), keep them out of the idle `sequence`, and draw only what is missing as whole-pixel moves of the sheet's own frames (Ruiz's head lifted one and two pixels over his glasses, Tank's nod); a hero's beat (a chin scratch, a hand out to a fence) is a sprite set from frames he already has. Turn on `metadata.lint.reactions_strict` once they are in.
- (Blackmarsh, Dec 22 2026) **A caught hero is caught on screen.** Eleven deaths cut to the card over Gus standing on his idle frames: one sheet (hands up, cuffed, knees buckling, flat on his back) as `loop: false` sprite sets, played as the last `play_pose` step before the card, held under it.
- (Halfmoon, Dec 21 2026, the owner) **A character's reaction a line names is drawn, on its words.** Commodore's lines said "One ear moves", "He growls", "He becomes heavier" and, for the puzzle's clue, "He opens one eye, smells cold herring, and shuts it again" over a loaf that never moved. Draw each reaction as whole-pixel edits of the character's own frames (an ear back, an eye open, ears flat, a squash) on one sheet, give each a hidden prop with its own `sequence` timed to the line, and play it in the character's place for a pose (`play_pose` with `also: [reaction]`, `instead_of: [character]`; `hide_player: false` when the hero does nothing): presentation only, so the proof never sees it, and no hide/show pair for the `invisible swap` lint to flag. A creature told to go goes (object `leave` with `verbs`).
- (Halfmoon, Dec 21 2026) **A win that needs two things in either order gets a flag for each and a third for both.** The lamp lit (`flame_lit`) and the clock wound (`clock_wound`) each check the other: the second plays the payoff and sets the win's flag (`lamp_lit`), the first says what is still missing in words and pictures (a fixed light, no beam). Every condition that meant "the lamp burns" moves to the new flag; only the payoff, the music and the schooner's stop stay on the win's.
- (Marguerite, Dec 21 2026, the owner) **A wreck's rooms agree on one orientation and one water state, and a far ship reads as its kind.** She sank upright, yet the stair hall and engine lay on their sides, the ballroom had a water-surface ceiling and a pool, the bridge a puddle, the promenade was an upright deck where the player walks along her side, and the far liner read as a submarine: decide the wreck's attitude and water once in design.md, draw no surface ripples indoors unless it is an air pocket, and check every room and the far view against it (masked edits on the room as it stands).
- (Halfmoon round 18, Dec 20 2026) **Furniture nobody walks behind goes on the floor layer.** Sprites sort by their feet, so a chair whose foot is a few units below a cat's is drawn over the cat eating beside it. A prop the hero can never stand behind gets `layer: "floor"` (under every sorted sprite, no cut-outs needed), and the tour stop for the moment says `"expect": {"in_front": [["cat_eating", "chair"]]}` so it can't come back.
- (Halfmoon round 18) **An item a deed changes, changes in the pocket.** A kipper warmed on the stove that still reads "Kipper" looks like nothing happened: swap it with `transform_item` for a new item with its own name, description, Look line and icon (a tint and a detail drawn in code from the old icon), move every later `use_item`, try and catch-all to the new id, keep a line for the old item where the new one is wanted, and re-prove.
- (Marguerite round 10, Dec 22 2026) **A line that says a sound happens plays it.** "It rings faintly" over silence (the funnel) reads as a missing file. Play the sound beside the line, or a pose step's `sound` where the deed lands; turn on the `silent-sound` lint (`metadata.lint.sound_words: true`).
- (Marguerite round 8, Dec 20 2026) **A deed the hero says she does is shown on her, never told over a sound.** "I tap the only answer" played only a tap sound while she stood still: give the deed a pose (`play_pose` with a `sprite_set` step, the sound on the step), turn her to whoever she answers (`set_character` facing) and keep her there through the beat. Turn on `metadata.lint.told_deed` from the first build; it warns on a first-person deed line beside a sound with nothing drawn, and `{id: why}` accepts a deed the world shows instead.
- (Marguerite round 8) **An opening's particles stop with the thing that makes them.** The strike's spray kept blowing after the liner sank: give the intro emitter `until` (seconds into the scene) and `fade_out`. Cut a scene to its line (`hold` a little past it), so the next dissolve comes as the narration lands; measure with the generic `tools/playthrough/intro.cjs <id>`.
- (Marguerite round 8) **A creature reads as itself at game size.** The octopus was a brown blob and the hawksbill a grey stone: draw a small creature in code (a few rows of pixels with its own palette) or grade its sheet onto its real colours (a tortoiseshell ramp), and check it at 1x beside the hero.
- (Marguerite round 8) **List `setting.passwords` in milestone order.** A code start now counts every code listed before it as reached, so the ☰ Codes list fills in as a player who earned it would see it.
- (Blackmarsh round 23) **A "said once" line keys on state the game already has.** Ruiz's long greeting once, then a short one, was written with a `ruiz_greeted` flag of its own, and because both answers open a dialogue the search can't fold it: with Shoes's two first lines unfolded by a reaction (fixed in the tool), every proof segment grew about three times (5 → 0: 395 k states to 1.5 M). Key such a line on a flag the puzzle already tracks (Ruiz: the debt asked about, or a later meal), or make it a first line the search folds (a `flag_not` interaction or conditional whose only counting effect is setting the flag). After a change like this, run one small segment with `--max` before the long proof: a capped count against the cache's last `states` names it in minutes.
- (Marguerite round 8) **A tenant's job is stateless.** A crab or a lobster can point at the thing nearby (a Hand or Talk with its own `play_animation` and line, behind a `flag_not` of the pickup) without a flag of its own, so the proof doesn't grow.
- (Marguerite round 9, Dec 20 2026) **A swap must read.** Sully's "turn" was his charge frame mirrored: the helmet moved, nothing else did, and no one saw it. A turn, a lift or a reply has its own drawn change (a faceplate turned toward the sound, a hammer up then down on the words that say it, `sprite.sequence` with `frame_sounds` on the hits) placed at the line's mark (`at_voice` from `audio/voice/marks.json`). The `invisible swap` lint warns on a hide/show pair whose first frames differ by under 2% of their cells (alpha-weighted, at the game grid), and `told-deed` never counts a swap as showing a deed.
- (Marguerite round 9) **Strike toward the thing struck, from its stand spot, and let the tail follow the pose.** Ida tapped her answer facing away from the hull: draw the blow side-on (one sheet: raised, half-way, the hit), face her at the plating before the pose, and stage the tour's climax film from the object's `walk_to` (`stand`) with `walk_in: false`. Chained pose steps drift on a slow machine, so the beats after a long pose go in its `then`, never at a fixed wait beside it.
- (Marguerite round 8) **Name the optional keepsakes before the hunt.** Bonus finds read as clutter unless a person asks for them first: one dialogue choice where the quest is given.
- (Marguerite first room, round 9, Dec 27 2026) **A pickup a dialogue choice gives is taken on screen, where it lies.** Teo's "Give me the tools." added the hammer and knife while Ida stood by the pump, and the drawn tools vanished off the bench across the deck. A choice that hands over a thing drawn somewhere else ends the talk (`ends: true`), walks the hero there (`traverse` with `from_here` to the pickup's own stand spot) and plays the same reach as its Hand, the `add_item` on the pose's step and the giver's line in the pose's `then` (the Marguerite's `TOOLS_TAKE`); or the giver points at it and gives nothing. Add a tour stop for the reach with the thing still drawn, and one after.
- (Follow the Water round 13, Dec 20 2026) **No creature is a statue, and every walking room has two moving things.** Five of the round 12 creatures (coatis, peccaries, an agouti, a vulture) rested on one frame at `frame_rate` 0 until clicked, and three rooms failed Ground Rule 13's two movers. Draw idle frames from the resting cell in code, in whole pixels (a head dipped a row, a tail tip flicked, a head turned: Follow the Water's `nudge()`), and play them as a slow `sprite.sequence`, mostly the rest frame; add a second stateless creature where a room is short (a bat, ants on a log, a lizard: `advkit.adventure.creature` with no `flee`, a sound on its Hand). Lift a frame with `headroom()` before a bob, or the top row is cut (the toucan and the peccary). A wave is the arm swung from the shoulder, four pixels at the hand, at 6 fps, twice, not a lean of a pixel or two. A creature sits where the painting gives it ground (the peccaries stood on a moss rock) and a hummingbird hovers at a flower. Keep design.md's opening in step with `setting.intro_scenes`: opt in to the validator's check with `metadata.lint.design_opening: true`. [Ground Rules 13, 25]
- (Follow the Water round 14, Dec 20 2026) **A second mover must read at 1x, in one glance.** A bat that only twitched on its roost, ants a few dark pixels on a dark log and a brown anole on brown stone all counted as "moving" and none was seen: give each a moment with contrast (the bat drops and flies a figure-eight in the cave mouth, the ants carry pale leaf scraps, the anole is lime with a red dewlap that fans), drawn in code in whole game pixels and kept stateless (a `pass_through` canvas with a plain hotspot under it, a long `sprite.sequence` so the moment comes now and then). Put a resting animal on a floor colour it doesn't share, with a contact `shadow`, and outside every stand spot (`stand-spot` lint).
- (Jan 2 2027, the owner) **Recorded footsteps, never synthesised ones.** Take a surface from the shared library (`advkit.footsteps.use_surface`, fifteen surfaces in `tools/sounds/footsteps/`) or record your own and cut it (`advkit.footsteps.cut_steps`); code-made noise steps read as fake.
- (Follow the Water round 14) **Footsteps follow the floor, and short clips are levelled by measurement.** Leaf steps on river gravel, pool sand and ruin stone read wrong: give each view's floor its own set (`walk_area.footsteps`; Follow the Water's `scripts/make_steps.py`), master each clip at -24 LUFS, then measure it again (`advkit.audio.lufs`) and re-master any more than 1 dB off (`advkit.audio.master(..., short=True)`): a single synthesis pass left one leaf step 6 dB quiet. With floors that reach the frame's foot, turn on `setting.subtitle_avoid` so the talk box never covers her boots.
- (Follow the Water, Dec 22 2026, the owner) **A leaving creature goes somewhere you can see, and a person or creature never sits on painted scenery.** The ruin's coatis ran a few steps up and vanished on the stair wall ("they just like evaporate up on the wall"): a `leave` path ends where the thing can really go, read off the painting it runs over (into a doorway's dark, the water, the leaves its Hand line names, behind a trunk, off the frame), with a short `fade_out` only there; birds, bats and butterflies flying off the frame are fine. Film each leave after a room is redrawn: a path drawn for the old painting can end on a new wall (the cave's frog sat on the cave wall after the redraw). And place every seated or standing figure on clear painted ground: Don Tito sat over a palm trunk ("superimposed on top of a tree") until he moved along his platform and her start and stand spots moved clear of him.
- (Follow the Water round 15, Dec 20 2026) **A creature's coming and going is `object.enter`/`object.leave`, not effects.** Each creature used to be a flag-free hide, a hidden `_run` twin, a `move_object` and an `on_enter` to put it back: five effects and two objects, and its visibility was state the proof carried. Give it `leave` (`{path, seconds, facing, sprite}`, sent off by a Hand) and `enter` (it walks in to its spot as she arrives): presentation only, back next visit, nothing in the state (`advkit.adventure.creature(..., stateless=True, enter=...)`; ADVENTURE_SCHEMA → Coming and going). Keep the click that sends it off to words and sound (the validator warns otherwise), and use `move_object` with a flag only when its going matters to a puzzle or another thing sends it off.
- (Follow the Water round 15) **Animals at their real size, in the room's own colours.** Peccaries read at 12 game pixels were "piglets" beside her (a peccary stands about 30% of a woman): set each creature's `tall` from its real height against the hero's at its depth, re-read from the sheet at a coarser step (whole pixels, no new picture). A code-drawn bat needs a dark body, ears and a scalloped edge to read as a bat, not a tan V; leaf scraps take the painting's own greens (sample them, `leaf_greens()` in Follow the Water's `build_sprites.py`), never a hot lime.
- (Halfmoon round 15, Dec 20 2026) **Read every end card a player can get, whole, before calling a word fix done.** Round 14 cut a repeated 'schooner' from the quiet win card; the white-water card, the one a player gets for the most dramatic finish, kept three in one paragraph, and the closing "That letter I finished" contradicted the voiced line before it ("I finished my letter to the Board"). A card's parts are written one at a time; only the assembled card shows the echo. The validator's `end-cards` lint assembles each variant (the reason, then each set of epilogue parts whose `when` can hold together) and warns on a content word said three or more times; `--showcase` prints every variant as a by-eye row: read each one aloud after any change to a reason or a part.
- (Halfmoon round 14, Dec 20 2026) **A glow lights only the light, and a pixel game's glow is in pixels.** Under `setting.pixel_art` the engine draws `sprite.glow` as stepped rings around the sprite's opaque pixels on the game grid (no blur), so the glow sprite's alpha must be the light source alone: Halfmoon's lit lens sprite included the window glass and rain behind it, and its rings outlined the rain until the lens was cut to its own shape (`LENS_SHAPE` in `build_idle_life.py`). Keep a lit thing's halo tight (radius about 12-14, brightness about 1.1) and its flame the hottest point. **Show the first line's claim:** a hero who says he dozed off is seen asleep at the table and waking (a `play_pose` with `instead_of` the chair prop, then a `traverse` to his spot; the opening's last shot lands on the asleep frame). A sprite behind a painted floor prop (the cat's dish) can have that prop's pixels cut out of its frames, so the prop stays in front without a foreground layer. `imagegen.py --budget` is the adventure's running total, not one call's cap: pass spent + the call's cap.
- (Halfmoon round 13, Dec 20 2026) **The payoff room must read as changed in a thumbnail, and its tour shot must be taken with the clock running.** Halfmoon's lit lamp room kept its storm-green night look apart from the lens: the lit `lighting_variants` pool was at alpha 0.34. Make the moment the game builds to obvious with what the schema has: `sprite.glow` on the thing that gives light, a pool at about alpha 0.5, light on the frames and floor near it, and motion (a row of lights whose `phase` steps along it makes a band that travels, as a turning lens throws it). Then compare its tour stop beside the room before. The view's lighting canvas only redraws on an animation frame, so a tour stop with `capture: "on_expect"` (shot under a held clock) shows the old lights: give that stop a `wait` instead. And a start spot is a composition: keep the hero's head off the room's lamp, window or clue the opening cut lands on.
- (Round 12, Dec 20 2026) **Moving a stand spot or arrival? Re-run tour.cjs and the floor ghosts for every room you touched; a fix to one class (plants) must be checked against the others (props, hazards, zones).** Round 11 cut the frame plants from Follow the Water's floors and moved arrivals to suit, and two of them landed in what the cut didn't cover: the chicle grove's arrival in the chiclero's cooking fire (a prop) and the reservoir's own spot on the crocodile's bank (a zone that kills). The stand-spot lint now warns on an arrival, or a view's own spot, inside a `walk_area.zones` region an event reads to kill (always on), and check (e)'s reach is a fifth of the hero's drawn height there, not a fixed 24 units (`metadata.lint.stand_spot_cut`). [Ground Rule 21]
- (Owner, Dec 20 2026) **A narrator line that promises something says it.** Follow the Water's opening said Pruitt "taught her three rules" and dissolved to the next scene without saying them, so the hero's first line, "Pruitt's rules, then", paid off nothing: the narrator now says the rule itself ("find water, and follow it. Streams find rivers. Rivers find people."), in the same scene, before the dissolve. Read the opening's lines alone, as a stranger would: every name is explained and every "three things" is said. [The Opening Cinematic]
- (Owner, Dec 20 2026) **Something that blocks a way out sits in the gap, rooted, never on the ground above it.** Follow the Water's fallen tops lay on the clearing's floor at the head of the lane, so they read as a sticker over the painting ("looks jank"). Draw the blocker as wide as the opening it fills, run it off the frame's edge when the way out does, push its ends into the scenery either side, and give it a dark contact band where it meets the ground; the floor stops short of it. [Ground Rule 21]
- (Round 11, Dec 20 2026) **A scripted walk stays on the floor, and an arrival stands clear of what was cut from it.** Follow the Water's launch once carried her across the river on a `traverse` drawn with her walk set, and she arrived at Don Tito's camp with her boots on his fire stones (the exclusion box stopped at the ring's top edge). The validator now warns on a walk-set traverse whose path leaves the floor (`traverse off the floor`), and, with `metadata.lint.stand_spot_cut: true`, on an arrival within 24 units below the foot of something cut out of the floor: extend the exclude box past the thing's front plus the boots' depth. A particle emitter draws at most 200 (`particle count`): split a smoke column into a foot and a plume, and draw smoke as `shape: "puff"`. [Ground Rule 21]
- (Owner, Dec 20 2026) **A crossing is played in beats, never one pose slid along a path.** Follow the Water's gully was one rope frame carried down, across and up a sagging engine line that hung over the gully like a zip line ("looks like shit"). Stage each beat with its own frames and sound, chained by `traverse.then`: walk to the anchor, turn your back and lower yourself on the line (`route_facing` keeps the facing while the route runs the other way; `tether` with `only_with_anchor` draws the line from the anchor to the fists only while she is on it), wade (the painting's water over the boots: a `view.foreground` band), climb, haul over the lip, a breath, and walk out of the room the way the path goes, behind the plants it passes (more foreground cuts); give each beat a `facing` that matches the next one's, so no hand-off frame turns her round. Lay the line on the ground as art in the room. [Ground Rule 21]
- (Owner, Dec 20 2026) **Nothing painted in the foreground is walkable.** Follow the Water's heroine walked over the frame's flowers, ferns and a fallen log in eleven rooms, and stood in the orange heliconias at two arrivals: cut every foreground plant, rock, root and stump out of the floor mask from its top to the frame's foot, and look at ghosts along the walks (`preview-hotspots.mjs --walks`), not only at the stand spots. [Ground Rule 10]
- (Owner, Dec 24 2026, Blackmarsh) **No long pause before the win card, and an ending that is staged, not stood.** "such a long pause after gus stops speaking at the end and when we show win page": the card waited the last line's reading time (up to 9 s) after its voice had already ended; the player now shows it 0.7 s after a voice heard to its end (`END_AFTER_VOICE_MS`), and the closing beat's own wait stays short (Blackmarsh: 0.8 s). "his arm reaching up with the white king thing looks super weird": a front-facing figure with an arm pasted up from another frame read as a wave; the fix was a staged ending, the hero crawling out of the pipe (frames drawn in code from his own sheets, cut and darkened inside the pipe's mouth, hidden behind its iron), wading in and raising the king from behind, a clean straight arm and a closed fist on the game grid, the king against open sky (`build_marsh.py`).
- (Owner, Dec 21 2026, Blackmarsh) **The hero always talks on screen.** Gus said every line with a still face (an earlier call, Dec 8 2026, kept him mute because his talking art faced the camera only); now `talk_facing: "camera"` turns him to us and a mouth drawn by code opens on every line of his, his asides included (`lip_sync: "always"`), standing, walking and in the poses he speaks from (Ground Rule 27; `build_gus_talk.py`).
- (Owner, Dec 20 2026) **Every person seen speaking moves their mouth.** Follow the Water's Don Tito talked with a still face while the hero's mouth moved on her lines; give each on-screen speaker's sprite `speaker` and a `talk_overlay` (`advkit.sprites.drawn_mouth_overlay` draws a pixel-art one from a mouth point per column), and run the validator: its `npc-mouth` warning names every still mouth (Ground Rule 26); the Marguerite's Teo, Odile and Sully got theirs the same day, on the launch and at sunset, a 2-3 pixel mouth each, and even Sully's face on a distant launch reads at 2x.
- (Owner, Dec 20 2026, the Marguerite) **The hero's cue is checked in every set she speaks in, and a waiver is the owner's.** Ida's mouth never moved: the agent had waived her talk set itself (`metadata.lint.hero_talk`, "her face is behind a faceplate") on a sprite whose face is plainly drawn, and never set `lip_sync: "always"`, so her unquoted thoughts would not have moved a mouth anyway. Give every set the hero speaks in a cue: a mouth where a face shows (`advkit.sprites.drawn_mouth_overlay` on the rows that face us, `talk_facing: "camera"` for the rest), and where no face shows (a helmet side-on, a back) the honest equivalent for that figure, such as a diver's exhaust bubbles that grow with her voice (a `talk_overlay` whose shapes are none to three bubbles). Only the owner waives it. And a room's own start spot faces `down` if the hero speaks on arrival: the engine does not turn a hero who has not moved yet.
- (Owner, Dec 20 2026, the Marguerite: "what ship is being shown behind there?") **Screens round one big thing are drawn as one thing.** A ship, a house or a cliff seen from several adjoining screens gets a one-paragraph layout in design.md before any picture (which end is left, which side faces us, what lies between), and every one of those prompts attaches the same picture of it and names its palette and trim. No wall or hull ends inside a frame unless that is its real end; a screen that looks at it from far off shows it whole, lying the way the exits run; wreckage, outbuildings and props are named in the prompt as parts of it ("plates torn off her hull"), or the model draws another boat. Check by laying the screens side by side in exit order before any floor is traced.
- (Owner, Dec 20 2026, the Marguerite) **A scripted way in is drawn as the hero is.** A `traverse` that names a sprite set (`walk`) draws that set whatever mode he is in: a floating diver walked into a room and then began to swim. Name a set only where one mode alone can use the route; where two can, branch on the mode's flag or name none, and audit every door in every mode in the browser by the sheet drawn from the first frame.
- (Owner, Dec 20 2026, the Marguerite) **A how-to-play tip is said where the player first needs it, as its own beat.** Put it in the `then` of the walk that lands the hero there, guarded by its own flag, with input held; never as trailing beats of another room's event, where it waits behind other lines and a player who lingers never hears it.
- (Owner, Dec 20 2026, the Marguerite) **Life in the first rooms answers.** A creature drawn where the player first stands is a thing with a name and Look, Hand and Talk lines (advkit `creature(stateless=True)`), not pass-through scenery; list it after the big boxes it overlaps.
- (Owner, Dec 20 2026) **A tutorial tip comes when it becomes useful, not at the end of a speech.** The Marguerite told the player about the item bag and the Boots button as the last line of the descent; the owner moved it to her first landing on the seabed, where the bag and the boots first matter: put a tip in the event for the moment it applies (an `INV`-style "first arrival" trigger, `after_voice` beats behind the line already said), set `setting.item_tip: false` when the tip is spoken instead, and add one sentence that bridges into the next rule (the boots: "only under her iron, inside her, do I float").
- (Panel, Dec 20 2026) **A tether lies on the floor, never across the scenery.** The Marguerite's air hose ran from the room's edge straight through tables, boilers and the chart table in nine rooms: give each room's `tether.from` a point low on the edge she came in by and a `sag` deep enough (120 there) that the curve drops to the floor before it reaches her; screenshot every room it shows in.
- (Round 7, Dec 20 2026) **What a beat describes happens in that beat.** The Marguerite's stern climax hid the charge and stood Sully pointing the instant the Morse was solved, while Ida's first line still said "Sully's hand freezes on the charge": the picture ran a beat ahead of the words. A show, hide or move goes in the `sequence` beat whose line says it, at the word with `at_voice` (a mark in `audio/voice/marks.json`), never beside the sequence or in an earlier beat. The validator's `deed-before-words` lint warns on a thing shown or hidden beside a sequence whose first line still describes it and a later line says it again. And a line that names a wide shot's people needs them all in the frame (Sully cut off at the edge, Teo miming the pump while the line puts him at the Edison).
- (Owner, Dec 16 and 19 2026) **Open on what happened, never on black, and never cold.** Every game starts with 20-30 s of `setting.intro_scenes`: two or three scenes that blend like a film (`transition: "dissolve"`), 3-6 short lines of back story read by the platform narrator (who, where, when, why the hero is there), the inciting event shown (a plane going down, a sprite moving, particles) with stand-in sounds and an impact cue, ending on the first room's painting with `transition: "cut"`. Every scene before that landing is a new picture, never a room the game shows (owner, Dec 22 2026). The same narrator reads every death card and closes the win card (The Showcase Recipe → The Opening Cinematic; the `--showcase` checklist's opening row).
- (Owner, Dec 19 2026) **A room change by rope, ladder or shaft lands on the floor, never past it.** A `traverse` path is the feet of a feet-anchored set; a top-anchored set (`anchor: "top"`, for hanging under a line) reads the path as its hands, and the route's end snaps the feet to the last point, so a descent drawn that way runs past the floor and pops back up (the Marguerite's shot line). Come in from beyond the picture's edge (feet above the top), stop on the floor at the line's foot, take a pace off the line, and make the hand-over from the room above a dip to black (advkit `FADE`, the `set_view` and the `traverse` inside the hold). A one-point `traverse` path is no move at all: start it where the hero stands. Screenshot every frame of the route's last second before calling it done.
- The climax plays on screen, in the room: the deed (`traverse` or `play_pose`), a cue (`visual_cue` flash, the music cut by `music_when`), the world answering (`move_object` on the threat, a `lighting_variants` on the flag), a beat, then the card. Never a `fade_to_black` over it (Halfmoon round 1: every persona). [Land the ending](#ground-rules-read-these-first) (Ground Rule 15).
- A threat on a clock is seen coming: each stage's event sets a flag, one sprite per stage shows on it (`visible_when`), its Look follows the stages, and the last stage names what is still missing. `--showcase` warns on "nearer", "is coming on", "has turned" with nothing new to see. [Pressure and Timers](#pressure-and-timers).
- Show the stakes in the first shot: what the ending changes (a dark lamp, the ship's light, the locked door) is in frame from the start, so the end card rhymes with it.
- The win card shows the moment, never a summary; its picture agrees with its words (the ship sailing away, the same tower); a quiet ending takes `celebrate: false`; the last lines finish before the card (`sequence` beats, `after_voice`).
- Every physical action has a pose, and every reaction a line tells (it nods, creaks, jumps, steams) is shown or heard (`play_animation`, a state sprite, `move_object`, `play_sound`; the `reactions` and `words-picture` lints).
- (Blackmarsh round 20) **A pose the line describes is drawn.** A `start_hiding` that names a pose object but never shows it leaves the hero standing while the line says he kneels: use `advkit.adventure.hero_pose()` (start_hiding + show_object) and put the pose away with its stop_hiding. Stand him for a deed clear of anything it opens: the padlock spot sat inside the gate leaf's swing.
- (Blackmarsh round 20) **An arrival walks, then talks.** A `traverse` started in a room's `on_enter` is lost under the walk-in: start it in a later `sequence` beat, once the walk-in is over (Blackmarsh's `WALK_IN_S`). Open a dialogue in a beat after the line before it (`after_said`), never beside it, or its menu covers an unfinished line; give a slip, a call and a walk out their own beats, and a goodbye a held beat before he stands.
- (Blackmarsh round 21, Dec 20 2026) **Every death is a little scene before its card, even without a death sheet.** Nine of Blackmarsh's twelve deaths cut from a line to the card over a still room with Gus standing. Stage the catch with what the game has: a `play_pose` of the hero's own idle steps (he stays where he is; a hiding pose holds him crawling or lying) whose steps carry the sounds, a guard's face at the window, a torch spot walked across the bunk (`move_object`), a `camera_zoom`, a `visual_cue` (red pulse, shake, flicker to black), with the `game_over` in its `then` (Blackmarsh's `CAUGHT()` in `parts/shared.py`). `validate-adventure.mjs --showcase` warns on an unstaged death (`death staging`, `tools/lint/death-staging.mjs`; `metadata.lint.death_staging` accepts one by title with a reason).
- (Blackmarsh round 21) **A day loop's middle days each show one thing.** Days that only differ in a flag read as the same day: give each a beat from things the game has (a radio that plays on his first walk in after it is fixed, Kroll pausing at the window at lights out, the zoom on the door for the whisper), each behind a first-time flag the proof folds, and let the status chip say what tonight and tomorrow hold before the bunk choice.
- (Blackmarsh round 21) **A recorded opening is cut in its gaps, and the camera finds the inciting thing.** Blackmarsh's ran about 35 s on one static marsh shot with the bus a 20-pixel sliver: keep the takes, pull each line's `pause` to 0.1-0.4 s (the player already waits for the clip to end) and each scene's `tail` to 0.2-0.3, let the next scene carry a line, and push the scene's `camera` from 1 to about 1.6 on the moving thing. Five takes of 27 s fit in 30 s that way; measure it with `tools/playthrough/intro.cjs`.
- (Blackmarsh round 21) **A face at a door window reads at 1x.** Read small faces from their raw art at twice the game's density (`metadata.lint.fine_sprites`), or frame them larger; check the face at 200% in the tour.
- (Blackmarsh round 20) **Passwords are the route's state, not a shortcut's.** A code built from a route-neutral `dev_skip` holds other items than a player who got there (route-check notes it): build each with `advkit.adventure.password_from_route` from route.json up to the step its code shows. A stash the words describe is real state (the items leave the pockets and a flag holds them), and in box subtitles the hero's own lines carry no `speaker` tag, all or none.
- A boat's hull sits IN the water: cut the sprite at its waterline (about a third up the hull) on the painting's sea line, never above the horizon; a sinking ship goes down through that line, never slides in front of the sea; a hull seen from below touches the surface. Check every surface shot at its first, middle and last frame.
- Redraw a character's clothes as an EDIT of the old pure-blue sheet (the new model sheet as the second reference), but draw walk and pose sheets fresh with the model sheet and a walk guide attached: a walk sheet edited from the old one copies its poses too closely.
- A long gown merges the legs in the foot band, so the stride measures near zero: measure it lower (`foot_band=0.06`).
- A small figure in a masked edit of a big picture needs an explicit size clause ("she is SMALL, exactly the size of the magenta area").
- When a reach pose changes height its hand point moves: re-run the stand-spot preview.
- A death the card says happened to someone else ("he came up out of his chair roaring") is shown, not told: one frame of that person swapped in before the card.
- Talk on a thing the line says the hero leans close to needs a `talk_range`, or it is said from across the room.
- Foreground leaves are not floor: exclude them from the floor mask by box, and never put an arrival on the floor's
  front edge (`preview-hotspots.mjs --check` notes one). Follow the Water's grove, round 7: she arrived standing on a
  painted leaf in front of the camera.
- A creature that kills is staged, never told: a sprite big enough to read at a glance (the reservoir crocodile was two
  eyes and read as a stick), a second sheet for the attack (`move_object` head first, ending beside the hero, never
  over her figure), and the death played on screen before the card (it reaches her, a splash or a shake, she is gone,
  it turns away). The same for a warning a line describes ("a block bounces past me"): show the block (Follow the
  Water round 7: `stone_block`).
- A creature in the water strikes where the hero stops, not on a second click (owner, Dec 19 2026, Follow the Water's
  crocodile: "warn them once they enter the view itself with some kind of thought from the main player ... as soon as
  they get anywhere close to it, have a crocodile actually pop out as a sprite. And death."). The hero says one thought
  the first time through the door (a first-time flag on the exit, which the soft-lock search folds; not a one-shot
  event, whose fired bit doubles the state). The creature rests mostly hidden (eyes and a snout). The danger is a floor
  zone (`walk_area.zones`) with an event on its flag, and Hand/Move/use on the water or bank walk into it; the event
  plays the hero's own attack set where she stands (`play_pose` with `sprite_set`, `facing`, the splash on the step's
  `at_frame`), the creature drawn bursting out beside her and taking her, with the `game_over` in `then`. The path stays
  safe and the route never enters the zone. Give the zone flag its starting value in `flags` (`"false"`), or every
  state after the room is visited is counted twice.
- One room's framing foliage is not a house style: thirteen of Follow the Water's fourteen rooms were drawn with the
  anchor room attached and copied its red heliconia low left and orange flowers low right (panel round 8, "every room
  wears the same frame"). Ask each room for its own near foreground in its prompt, or repaint the corners afterwards
  with one masked edit per room (`<room>_corners_edit` in Follow the Water's `build_rooms.py`).
- A survival meter teaches once, then gets out of the way (owner, Dec 19 2026, Follow the Water: "once they figure out
  how to do it ... it doesn't become like a chore"). When the player has shown they know the method (the first drink of
  water she boiled herself), set a flag, say it once, and retire the meter with `active_when` and `visible_when`. A
  meter that stays (Energy) needs food on most screens, eaten where it lies and repeatable (no item, no flag: the meter
  is the only state), plus a few look-alikes named by a Look and warned on the first try.
- `meter_below`/`meter_above` read `threshold`, not `value`: a `value` reads as 0, so `meter_below` never fires and
  `meter_above` always does, and nothing warns (Follow the Water's too-tired gates and its thirst and hunger hints never fired until Dec 19 2026).
- A way out must read as a direction in the picture (owner, Dec 19 2026, Follow the Water: "create a path at the bottom
  of the plane crash view so that going to the swath makes sense"). A box over painted ferns is not an exit: draw a path
  to it (a strip of trodden earth in the floor's own palette, `layer: "floor"`, the floor run down it), and make the two
  sides agree: leave the crash by its bottom edge and she enters the next room at the far (top) end of its path, and the
  way back is at that same end, arriving at the bottom of the first room walking in.
- Who the hero learnt from is said in the opening, not left to the first line that quotes them (owner, Dec 19 2026:
  "I don't know who Pruitt is"): a mentor, a rulebook or a school the hero cites gets one narrator line first.
- A person is "the old man", "the guard", "the woman at the well" until they say their name (owner, Dec 19 2026,
  Follow the Water: "How does she know that it's Don Tito?"). Name the room for what it looks like ("Rough Camp"), the
  object and the speaker for what the hero sees (a speaker `variants` portrait with the name once a flag says they
  met), give the first Talk the introduction, and turn on `metadata.lint.reveals` (`{"Tito": "met_tito"}`) from the
  first build: it finds every line that names them too early. Lines with the name keep their takes behind the flag;
  the twin without it is the new line.
- Every death gets its own one-off animation before its card (owner, Dec 19 2026: "those little one-off animations are
  what kind of give these games their charm"): a few death sheets of the hero (sickening, slipping and tumbling,
  floundering) plus the creature that kills (a snake striking, a vulture), staged in code into one `loop: false` set per
  death, played where the hero stands (`play_pose` `sprite_set` steps, a `traverse` for a fall), the card in its
  `then`. One sheet serves several deaths; five pictures covered thirteen deaths.
- A game whose actions read a meter (Follow the Water: too tired to climb the fig or cut the ocote): meters on, the
  state grows with each meter's range times the rooms (Water 20 x Energy 5 x 15 views), and `dev_skip` milestones
  don't shrink it, because the space is free roaming, whatever the goal (from Follow the Water's safe-water shortcut
  a goal two moves away still capped at 2 M states). Prove it with `--ignore-meters`, which since Dec 20 2026 holds
  each meter at its starting value, so the too-tired gates pass (before, it read them as 0 and called every state
  soft-locked): Follow the Water, 2.81 M states, exhaustive, 0 soft-locked. That is sound when running low only ends
  in a recoverable collapse or a warned death and food is never far; keep the meters-on run as a lower bound.
- The opening's establishing shot must agree with the map. Never reuse a room's point-of-view painting (the view from the
  top of a tree, framed by its branches) as the opening's wide shot: the crash then lands wherever the plane sprite
  happens to dive, not where the rooms put it. Draw one plain establishing picture (no framing foreground) with the
  rooms' landmarks where the map puts them, and dive the sprite where the first room is (Follow the Water, Dec 18 2026:
  the Cub used to go down beyond the burnt ridge, three screens from the wreck).
- A crossing played on screen one way (a rope, a ladder, a passage) is played on screen the other way too: `set_view`
  with `at` on the arrival end and `walk_in: false`, then a `traverse` of the same path reversed. A fade and a line
  ("Back down my line…") alone is the move happening off screen.
- A "creature bounds out" line needs a `move_object` with `hide_at_end` and `fade_out` through the way out, not a
  `hide_object` where it lay (Wren's Cinder at the win).
- (Follow the Water round 12) A creature a Hand sends off with `hide_at_end` is proof state until the room's
  `on_enter` puts it back. In a room where every move counts (a crocodile's bank) that multiplied the soft-lock search
  (2.81 M states past 4.36 M): there, fly it out of the frame without hiding it, or let it stay put and answer with a
  sound. A Hand on any animated creature does something seen or heard, never only a line (the `--showcase` row).
- Turn on `character.walk_in` in every walking game and give each `set_view.at` the facing into the room; a hero who
  pops in at the jamb facing the wall reads as a teleport.
- Testing tip: `?view=<id>` skips the opening, so an adventure whose first room's placement is a sitting pose (Follow the
  Water's crash) shows the hero sliding in seated on a return; play the opening first when filming returns.
- A boat sits IN the water: its keel inside the painted water band (measure the band's rows in the low picture), never on the bank or the path; get in and out with a short walk to the water's edge.
- Floors that reach a river stop at its edge: subtract the water's colour from the floor mask (As Big's `build_floors.py` `water()`); an arrival spot on the bank is checked on the painting at 200%.
- A crawl or door into a room comes out of something painted for it (a tunnel mouth, a door) at the frame's edge, at a size that fits it: use `depth_scale` far_at/near_at so the hero is small at the opening and grows as she comes toward us; never crawl in over scenery.
- Size changes in a pixel-art game: draw sizes about 3% apart for walk and idle (a fine ladder read from the raw sheet), and set `character.size_change` so a jump in place eases.
- A tether (`view.character.tether`) attaches at one frame fraction for every sprite set and frame. When a set's figure sits elsewhere in its frame (a swim stroke drawn lying down, a wider frame), shift that set's frames so the attachment part (the helmet) lands on the attach point (`build_sprites.py` `helmet_on_hose`), and check it frame by frame on a sheet.
- A blocker must be drawn ON the way it blocks: the ghost net was painted beside the porthole, so "the net is in the way" read as arbitrary. Cut it as a sprite and hang it across the opening (`build_overlays.py` `cut(..., shift)`), with the hotspot over both.
- A swim-through is one passage seen from both sides: swim the hero into the opening (helmet in the hole), cut, and bring him out of the matching opening in the next room (the porthole and the stair hall's dome), both ways.
- A hole in the floor is the exit hotspot: put the box over the painted hole, not the furniture beside it.
- A `traverse` puts the hero on its first point at once: a one-point path is a jump, not a swim. Start each path at the stand spot she walked to (as snapped), e.g. `TRAVERSE([(482, 440), PORTHOLE_IN], 1.4, ...)`. A lint could warn on a one-point `traverse` that isn't `from_here`.
- Moving a sprite set's figure inside its frame (for the tether) moves every stand spot that set is used at: re-shoot the float spots (the Marguerite's tin spot moved down 100).
- A prone or crouched set declares its own `hitbox` and shadow (owner, Dec 20 2026): the Marguerite's prone swim is drawn in the top half of a 162x98 frame, so without a `hitbox` her click box and shadow sat a body length below her and clicks just behind her hit herself. Measure the body's box per row from the sheet (frame pixels), give the set `hitbox` and a `shadow` under the body (or `false` in open water), and check it under `?dev` with Debug on (the box is outlined green). A swimming hero is always prone: no upright floating sets. One movement mode, one look: every moment in it is drawn in that look too, or it pops (the Marguerite's boots-off lift now tips forward from standing into the glide, drawn on one sheet with the leak clamp's reach and the net and yank deaths prone, $0.067); write the box and shadow into the sheet's sidecar from the art script (`build_sprites.py` `body_box`, `body_shadow`), never as numbers in the generator; and anchor a prone hero's hose on the back of the helmet, not its middle (facing the hose's far end, the middle made the line look tied to her glove).
- A room change chosen in a dialogue: say the hero's line in the room he is leaving, then change the room in a later
  `sequence` beat (`after_voice`, a short `wait`), so the walk-in plays from the door; never put the `set_view` in the
  same beat as the choice's line (it pops in under the line). Blackmarsh `walk_back()`.
- Going DOWN through a floor grate or hole: play a crouch on the hero where he stands (`play_pose` `sprite_set`) and
  `fade_to_black`, with the `set_view` in a `delay_then` inside the hold not a cut.
- Arriving back through a way he came by: put `at` at the mouth of that way, facing INTO the room (down for a far
  tunnel, toward the room for a side arch), not the room's default spot facing back up the tunnel.
- **A hero's line clips onto a body point, not a frame fraction.** A tether (`view.character.tether`) on a hero who
  falls, sinks, swims or climbs gets `anchor: "hose"` (or "belt") and a point per frame in every sprite set it shows
  with: `save_sheet(..., anchors={"hose": [[[x, y], …], …]})`, read back by `advkit.adventure.sheet()`. Find the point
  in code (the Marguerite: the copper in a band one helmet tall from the topmost copper; the biggest copper piece is
  the breastplate on frames toward us). Check it on every set the line shows with: `scripts/build_sprites.py` and a
  sheet with the point marked at 4x.
- **A death pose starts on the frame he is showing.** A `play_pose` `sprite_set` death plays at his facing: give the
  set a row per facing (`directions` like his idle: right, down, up), each row's first frame the idle or float frame
  of that facing, in the same cell placement (the Marguerite's sink starts on the float sheet's own cell, so the
  helmet doesn't move on the first frame). One row of side frames makes a facing-down hero snap sideways.
- **Feet on the frame's bottom row.** `advkit.sprites.align()` pads below as well as above: a pose set built with it
  stands a pixel above his spot (Follow the Water's faint and get-up). Drop the bottom pad row (assert it is empty)
  so every frame of a pose touches the bottom, as idle and walk do.
- **A side walk's far-leg pass trades whole.** `walk_legs.swap_legs(D, 'pass', whole=True, …)`: traded only below
  the knee, the standing far leg is lit to the knee and shaded under it (Wren's frame 3).
- **Check a walk on every row, leg by leg, against a sheet the owner approved.** Follow the Water's Nell (Dec 20
  2026, the owner: "her legs are still not correct ... you did Marguerite correctly") had four faults Ida's sheet
  didn't: the far-leg stride's split ran from the middle of the hip (use `wedge=0.1`, from the front, so the near leg
  behind overlaps the far thigh); both drawn strides swung the far arm forward, an amble once the far leg leads
  (`walk_legs.swap_arms` trades the arms' skin); the second pass traded by colour into patches (`far_pass`: the
  standing shin's front and boot shaded below a knee-to-heel line, the lifted boot lit); and the toward/away rows
  stepped one foot twice (order them step, stance, other step, stance; a row with one step drawn gets the other from
  `mirror_legs`). For each frame write down which leg leads, which is lit, which arm is forward, which foot plants.
- **One fitting point for every frame a line rides.** Swim strokes, the upright float and every pose a tether shows
  with put the line's point on the same frame pixel, on the frame's middle column (so a turn, the frame mirrored,
  doesn't move it): shift each cell so its point lands there (`build_sprites.py` `helmet_on_hose`), the breath frame
  by its base frame's step so the breath still shows.
- **Floating sets share one bob period.** Every bob runs on the document clock (client/src/bobClock.ts), so the line
  and worn things stay on him; two sets with the same `period` hand over (float ↔ swim) without a jump, only the
  height differs.
- **Boots off and on are played, not swapped.** A float set hovers a few pixels over its floor point (the shadow stays
  on the floor), reached by a `play_pose` `sprite_set` lift from his standing frame (helmet climbing to the float's)
  and left by the same frames backwards; a pose's `seconds` is (columns + 1) / frame_rate so its last frame shows.
- **Prove a line in motion, not stills.** Film him swimming both ways in each kind of room, a sample every ~100 ms,
  and measure the line's end (`getPointAtLength` of the tether path) against the set's anchor on the frame shown
  (background-position → column and row, mirrored for scaleX(-1)): the worst gap, per room. Drive moves with the real
  mouse (right-click once for Move) and the hero's own Hand: applying effects from a script skips the player's
  traverse pickup and shows a pose that never plays in the game.
- **A stair between rooms.** He takes a step or two onto it, then the picture dips to black (advkit `FADE`), with the `set_view` in the hold. He comes up at the stair's end in the next room.
  - Never a whole climb against painted treads: no foreground stacking gets every tread right.
  - Never `hide_at_end` before a `set_view`.
- **A boat on the water is never a sprite on top of the sea.** Draw a band of the shot's own sea in front of it, from its waterline (about a third of the way up the hull) down past the keel. Put the waterline a few rows into the open sea, not on the horizon line: a waterline on the sea's very edge reads as a ship standing on the horizon. Keep any bob smaller than the hull's depth under the water.
- **A sprite cut out of a painting by colour picks up stray strokes** (clouds, rigging shadows). Keep only the largest connected part before saving it, or the strokes travel with it.
- A "lit" sprite at the climax must read lit at a glance: fill the glass with light, not a tint (Halfmoon round 8 found a beige lens).
- Never accept a stand-spot warning by calling a hole "light on the floor": move the spot.
- To make a pixel room richer without moving anything, edit the room itself (attached FIRST) with the richer reference second ("use it only for its richness and its little details, never for its style or its layout"), list every object to keep in place, and say the walkable floor stays flat and clear; Gemini 3.1 Flash Image kept the grid and every hotspot (Wren, Dec 17 2026). Then check every new detail against the words: an asked-for "warm glow from the hearth" lit a fire the script says is out.
- For masked pixel-art fixes the cheaper gemini-2.5-flash-image is a false saving: it left the magenta and redrew beside it, where 3.1 filled it cleanly first try. And grow masks with a non-wrapping shift (`np.roll` wraps a right-edge mask onto the left column).
- A sprite that swings or leans toward the camera (an open gate, a door leaf) is depth-sorted by its lowest pixel, so between its foot line and that lowest y the hero is drawn behind it even when he stands in front. Block that strip with a `walk_area_variants` floor while it is open, and keep start and stand spots below it (Blackmarsh's chase gate).
- A once-only line on a timer ("ten seconds after the opening") lands on whatever the player starts first, often a conversation. Tie it to a moment instead (the walk back into a room), where no dialogue can be open (Blackmarsh's neighbour's cough).
- A forced moment ("they come and get him") must close every way to end the period first, in real time: the soft-lock search and route-check run delays at once, so a player who clicks during a fade or a get-up can still reach the choice that skips it. Make each such way out run the forced moment itself, guarded so a click and a timer can't both start it (Blackmarsh's `chow_now()`), and prove every way through with route variants (`chow_paths.py`).
- A new room in a set: attach the anchor room first and a flat code-drawn blockout second (the features as plain shapes where the hotspots want them); every feature landed in place first try in both of the Millpond's new rooms (`build_refs.py`).
- Place a prop that hangs on a painted nail or hook from a screenshot of the room, not by eye from the raw (the Millpond's sieve first hung 60 units below its nail).
- Moving a found item to another room changes the shortest route: re-run `--hint-trail` (the Millpond's went from 7 to 16 warnings).
- Beats wait for their words even without voices: give every `sequence` beat after a line `after_voice: true` (advkit `BEAT(..., after_voice=True)`); without it the staging runs ahead of the story (As Big as It Looks: the giant came down the lane while he was still reading the letter). Leave it off only for a beat timed to a walk or a `move_object`.
- A `move_object` ends on painted ground at that depth, never on far fields or sky, and the moved sprite keeps its interactions while the hotspot it left is hidden or updated (As Big's sheep floated into the far fields while her old hotspot still blocked the path).
- Painted state must match game state: smoke, light or an open door a flag can take away is covered by a patch of the painting behind it (`visible_when`) until the flag says so. After keying, recolour any lone key-coloured pixel (fewer than 3 key neighbours): at 200% they read as a dirty cut-out.
- Measure a raw sheet's own block size (`advkit.pixgrid`) before doubling a sprite for a big size: Dot's sheets were drawn 190-240 blocks tall, so her size 2 reads straight from them; doubling her size-1 sheet gave 2x2 blocks three panelists caught. A small supporting character the grid can't hold (a mouse 40 game px tall with glasses and an apron) may be read at two sheet pixels a game pixel (`scale` halved), declared in `metadata.lint.fine_sprites`; never the hero or a room, and look at it at 100% beside the hero.
- A phase's `on_enter` line that the radio says anywhere needs a face-to-face variant for the room where the speaker stands (`IF view_is launch → TEO_HERE`), delayed a beat so a password or shortcut that sets the phase and then the room reads the room it lands in. Every room a player can stand in at a time of day needs that time's lighting (the Marguerite's launch was noon at dusk, round 5).
- A painted hole or broken board in a floor is furniture for the floor rule: exclude it like a table, and check the floor in every `walk_area_variants`, not just the view's `walk_area` (the Marguerite's galley arrival stood her on a dark gap in the planks).
- "Warn, then kill" hazards double the proof: a warning flag whose other branch ends the game can't be folded as a first-time flag. Seven of them made the Marguerite's segments up to 128 times bigger; its `make.py prove` proves a copy with every such flag set at the start (`proof_json()`): exact, since the warning only says a line and sets its flag, and the deaths stay reachable and reported.
- Never pop the hero into the first room standing mid-frame (owner, Dec 17 2026). Let the intro's last scene show him in a resting pose (sitting against the wreck, lying in the pod) as an intro sprite at the spot the view's `character` places him with that sprite set, say the opening lines there, then a `play_pose` with a get-up `sprite_set`, a `set_character` back to `idle`, a `traverse` `from_here` to the middle and `facing: "down"` before the last line (Follow the Water's `SIT_AT`, `nell_sit`/`nell_getup`).
- A walk cuts a hero pose short, and a cut pose runs its remaining step effects at once. A collapse fired by a meter's `on_empty` lands as she arrives in a room, while `walk_in` is still walking her: wrap that `play_pose` in a `delay_then` of about the walk-in's length (Follow the Water: 2.4 s), or the fade and the line arrive before she has fallen.
- A door's open state hangs from the hinge side, away from the knob painted on the shut door, and swings through a half-open frame played once (`loop: false`), never a cross-fade (Tilly round 21: the open door hung from its own knob side, over the lock panel). Mirror an edit about the doorway's centre rather than re-prompting it.
- A sprite cut from the room's own painting (an open lid, a door state, a spinning toy, an emptied spot) takes `grain: false`: `setting.sprite_grain` on top of painted texture shows as a stippled box with hard seams on any flat colour (Tilly round 22: the empty chest lid).
- A line that says the hero holds, drinks or uses a thing shows it in the hero's hands: a pose for the act (Follow the Water's drink at the water vine), and the thing as a wearable or a prop in `play_pose` `also`, centred on the sheet's own hand point (her torch from the fire to the signal fire; Tamsin's bucket, ladle and feather). Wire every cell you cut from a pose sheet: a cut frame nothing references is a pose the panel asks for and you already have.
- A timed wait has something to watch: matches drying steam on the stove (a sprite `frame_when` on the flag) and stop when they're done, not only a line that says so.
- Timed lines never land on a payoff: hold an event off during a staged moment (`flag_not` on the moment's flag, Halfmoon's `climbing`), and nothing timed before the opening plus about 60 s.

**Words vs picture**
- Every line that describes the picture is true in it: counts, colours, which way a ship sails, a stencil on a barrel, "hull" and "sails" over a single dot. Reconcile the painting's facts (ART_GUIDE → Painted Facts), list clue pictures in `metadata.lint.picture_facts` and read the crops before the panel does.
- Words the player must read are drawn in code (print on the painting, and a `show_closeup` of it), never hoped for from Gemini: a blank sheet or a smear where the notice should be is the first thing a skeptic posts.
- The opening sets the goal, never the method: don't solve the first puzzle in it, and don't spend the ending's punchline before the ending. [Writing the Words](#writing-the-words).
- No tics: a counted motif ("ninety-one steps") at most about three times, one reflex joke per object, no line that reads out a sound effect (`repetition`, `read-foley` lints).
- A Look carries every clue a puzzle step needs; Hand may add flavour, never the only fact (Halfmoon's uncut pages were only in Hand).

**Sprites in their space**
- (Blackmarsh, the owner, Dec 24 2026) **A gap in the figure is background, not a hole to fill.** Filling every hole in a keyed figure (`binary_fill_holes`) made the gaps between Gus's arm and side and between legs that touch below opaque, and the reader then darkened their blue to his outline colour: a dark slab behind him on 31 idle frames, two walk frames, the caught, scratch and hook poses. Fill holes with `advkit.keying.fill_holes_keep_screen(figure, screen)` (gaps that show the key stay clear), and for a figure cut out of an edit of the room, open the gaps the edit left as the room (Blackmarsh `build_bed_poses.py` `room_through`). Check every frame at 4x on magenta, not only the first.
- (Blackmarsh, Dec 22 2026, the owner: "Gus needs to be like a third bigger … 20% bigger") **Redraw a hero at a new size; never scale him.** Gemini keeps the cell count of an attached figure, so attach the old model sheet with a true-size reference of the new height and read the result one cell a game pixel (`adventures/blackmarsh/scripts/gus_v2.py`). Draw poses that touch a fixture (lying on the bunk, sawing the grille) as edits of the room painting itself, cut out on the room's grid, not as a sheet; and make each bunk pose an edit of the one before, so getting up reads as one motion. Then re-measure everything his size touches: pose anchors and frame sizes (build every sprite block from the sheet's sidecar), hand points (`take_spot` never below the floor's foot), the mouth points, the shadow, footsteps (`footsteps.cjs`), the stand spots and every floor with `--ghosts --walks`. Keep the first drawing's raws in `source/v1/`.
- (Blackmarsh, Dec 23 2026, the owner, a day after the 20% redraw: "Gus is way too big now … the other characters like tank/etc are smaller than him") **Measure the hero against every character before you resize him, not only against the room.** Tabulate each person's standing height in game pixels (Tank 139, Kroll 133, Dunleavy 125, Preacher and the CO 105) and set his height inside the cast: the big man stays the biggest. A drawing that came out too big needs no new pictures: read it at a coarser step (`gus_v2.SHRINK`: DRAWN / HEIGHT cells a game pixel, nothing averaged), and read room-edit cuts again with one cell held in place (`gus_v2.coarser`: his head on the pillow, his knees on the floor). Then re-fit what his size touches: coordinates measured on the old frames (eye cells, mouth points, a cup's box, a fist found "N rows under the crown"), a pose whose hand must land on something (move its spot, within 30 units of the walk-to), `walk_speed` with his stride, the shadow, and the card's cover.
- (the Marguerite, Dec 22 2026, the owner: "do one room at a time and evaluate before mass producing") **Redraw one picture at a time: one call, evaluate it yourself, get it reviewed, then the next. Never a batch pass.** Nine rooms redrawn at once twice in a day spent money on pictures that copied each other's faults; each redraw now is one call, compared with the room it replaces at 300% (clearly better on every listed fault, no new fault, or it is set aside), reviewed alone by a fresh reviewer given only the before, the after and the fault list, installed and pushed, and only then the next room. Two failed tries on one room: stop and say why.
- (the Marguerite, Dec 22 2026) **Never filter a layout reference.** Gemini copies an attached layout closely: one smoothed with a horizontal median came back with its smears (a smudged binnacle, outlines that stop dead on one row). Attach the room as it is, with only the faults masked flat grey, and describe in words what goes in each grey patch.
- (The Marguerite, Dec 21 2026, the owner) **A reaction plays once, on the verb; the idle loop only rests.** Keep a sprite's `sequence` to its rest frames and play its nod, snap or flinch with `play_animation` `frames` on the Talk, Hand or item that causes it, a different one for Talk than for Hand; a line that says someone shoves, snaps or flares shows it (the Marguerite's tenants replayed their reaction in the idle, and Sully's warning shove was only words).
- (Follow the Water, Dec 21-22 2026, the owner) **Rooms never share a copied edge strip: `python3 tools/check-edge-copies.py adventures/<id>/adventure.json` in `make.py check`, and fix a copy by redrawing the room whole, never by merging a strip.** Every jungle room drawn with the crash attached copied its frame: the dark path climbing up and left, and down the right the same pale trunk, vines, orange heliconia and big leaf (up to 59% of the right third identical between two rooms). The owner: "it's going to scream AI created", and of the first fix, masked strips merged on: "give it an example and then have it regenerate the entire background ... don't superimpose a bunch of weird shit on it." So: in every room prompt say what stands at each edge, not just the centre, and never attach a room whose frame you don't want copied as the style anchor for a room drawn from text. When the tool fails a pair (over 10% of a left or right third near-identical, near-black fill left out), redraw one room of the pair whole: one call with the room as built attached as the example of its layout, the prompt listing what stays where (by frame fractions, from its hotspots) and describing its two edges new, naming the shared motifs it must not paint; then read it on its grid, refit the floor's foreground cuts, exits and spots to the new painting and re-prove the floors (Follow the Water: twelve rooms redrawn first try, $0.80, worst pair 59% to 7%). Accept a pair by design only (one room seen twice, a shared stair, an open sky) in `metadata.lint.edge_copies`.
- The hero never stands on or in front of a sprite, or of the thing he is describing: a `walk_to` beside it, `preview-hotspots.mjs <view> --stands`, the `stand-spot` lint; for a window, screen or picture Look give a `walk_to` to one side or `look_range: false` (the lint can't see a far sprite inside the window).
- (Follow the Water round 17) **A stand spot inside a floor cut lands on someone.** Don Tito's talk spot (296, 540) lay inside the smudge fire's cut out of the floor, so the generator's snap-to-floor moved it 35 units to the nearest open floor, which was right in front of him, her figure over his ("stand spot moved far" printed on every build, read by nobody). Treat that print as an error: after a floor is cut, check every `walk_to` against it and choose a new spot by eye (`preview-hotspots.mjs <view> --stands`), never let a snap pick one beside a person. And stage each told deed with what the words name: "I rap the logs with the flat of the blade" was a kneel with a bare hand on them (a thing's one pose for every item used on it); stage a deed by the item, and only on the interaction that does it ("It needs a flame, not a blade" must not swing the machete).
- **A pickup is seen taken (owner, Dec 22 2026: Follow the Water's machete "looks like shit").** She stood a stride off the tin, held her arm out at the plane at chest height, and the blade vanished as the pose began. Every thing taken off a floor, shelf or hook: (1) a reach for a high thing, a kneel for a low one (never a standing hand held out, never no pose at all); (2) the stand spot worked back from the hand point measured on that sheet (`advkit.anchors.hand_point` → `grab_offset` → `reach_spot`), on the floor; where the floor stops short of the thing, lay the thing under her hand instead (the machete on the tin's back rim with its grip toward her, the mail sack on the bare dirt by the floor's tongue), never her on the furniture (a pickup cut as a patch of the painting carries its table along: cut its own pixels only, as Blackmarsh's spoon was, `build_state_sprites.py` `CHANGED_ONLY`, and lay it under the hand); one take sheet per hero covers a whole game (Blackmarsh: a hand up from behind for shelves, a hand out side-on for tables and bunks, fourteen pickups from one $0.067 sheet, `build_take.py`, `TAKE`/`take_spot` in `parts/shared.py`); (3) the item and the hide on the step where the hand closes: a step's `effects` land as it **shows**, so on a still sheet (frame_rate 0, where `at_frame` lands at once too) put them on a second step of the same set (`[kneel 0.54 s] → [kneel 0.66 s + add_item]`), on an animated one `at_frame`; (4) a contact sheet of the pickup filmed frame by frame (Playwright `recordVideo`, ffmpeg at 12.5 fps) before calling it done. Opt in to the `pickups` lint (`metadata.lint.pickups: true`): it warns on a thing that leaves the room as an item with nothing on the hero, or that vanishes as a pose's first step shows.
- Hands meet what they touch: a reach or kneel sheet made with a true-size reference, the hand point measured on its frame into the sidecar, the pose placed from the target point (Halfmoon's `spot()`), then a screenshot. The deed lands on the frame where the hands come down (`play_pose` step `effects` with `at_frame`), and that frame shows what he holds; measure the hand point on that frame, not the reach before it (Halfmoon round 10: a third frame drawn in code, the forearms stretched down onto the dish, tap, box or can, the kipper or can in his fist). [Placing a pose](#the-showcase-recipe-from-one-prompt-to-a-finished-charming-room).
- Lit like the room, one look per character: every sprite through the room's `sprite_filter`, darker in shadow; a character keeps one palette, size and filter across all its sheets (Halfmoon's eating cat came out brighter and bigger than his loaf).
- Behind what is in front: a rail, a counter or a hatch the hero passes behind is a `view.foreground` piece, so a climb reads as on the stair, not in front of it.
- Ghost the idle figure at every stand spot against every sprite in the room, not only the one clicked (the Millpond's hearth crouch covered the sleeping miller while `--stands` passed), and after a `play_pose` in a zoomed shot `set_character` the hero to the pose's spot, or he pops back to where he stood, cut off at the frame's edge.
- A speaker's portrait matches the face the room shows now: `setting.speakers` `variants` by condition (the Moon smiles once cured, the miller bare-headed once his cap is gone).
- Small pickups readable: big enough to see at play size, in contrast with what's behind them, and a Look line that says where they are. **Never a `sprite.glow` on a pickup or an item** (owner, Dec 16 2026: it hints too hard that it's an item); glow is for things that give light (a lamp, a fire, a lit button).
- Subtitles, dialogue and banners stay off the action: `position: "top"`, `subtitle_avoid`; `play.cjs` and `tour.cjs` fail on overlaps.
- (Halfmoon round 10, Dec 20 2026) **Taking a light or a sprite out of a picture in code leaves no ghost and no box.** Halfmoon's dark opening frame was made from the lit one: a rank fill (each beam pixel given the sky colour of the same brightness on its row) kept the beam's dither as a diagonal ghost, a copy from a fixed 140-pixel shift left a box where the ship stood, and the lantern's darkening box ran past its frame into the sky, and no check caught it. Fill the hole with whole pixels copied from clean sky, floor or sea of the same picture, border first, each patch matched on the known pixels around it (`advkit.edits.patch_fill`, at about the same height; `same_row` for a horizon), start the hole at the object's own outline, keep what stands in front (a rail) out of it, and look at the result at 200% beside the original, frame by frame through any dissolve between them.
- (Halfmoon round 11, Dec 20 2026) **Check every filled hole's rim, not only its inside.** Two fix passes declared Halfmoon's opening sky clean and the ship's box survived both: its hole was filled from a source that left out the dark cloud bands (right for the beam beside the lantern, wrong for the ship in a darker sky), so it came back a lighter, smoother box with a straight seam down its right edge and the cloud tops cut flat along its top. Fill each hole from a source that looks like the sky around *that* hole (one `patch_fill` call per hole when they need different sources), grow the hole a few pixels past the object's outline so its rim goes too, and run `advkit.edits.seam_report(img, hole, ignore=...)` on the result: it finds straight runs of the rim where the brightness steps (and not across the lines beside it) and a fill lighter, darker or smoother than the ring of picture round it. The art script exits on a finding and `make.py check` runs it again on the shipped pictures (Halfmoon's `SEAMS`). A beam drawn back over a filled sky keeps its slope to the frame's edge: clip it at the horizon and its edge runs flat.
- (Halfmoon round 12, Dec 20 2026) **Leave nothing of the old object in a fill's read.** The win card's turned schooner was filled with her old pixels still in the picture where she would be laid back in, so `patch_fill` matched against them and carried a dark scrap of her rigging into the plain sky (and a lavender cloud rim from far left into the navy). Fill every pixel of her old place and her new one, keep colours the sky round the hole doesn't have out of the source, then draw her over the fill. `seam_report` now flags it as `residue` (a blob beyond the ring's range in otherwise flat fill), and `make.py check` fails on one.

**Puzzles and fairness**
- (The Millpond, Dec 22 2026, the owner) **No puzzle tests timing or reflexes.** The Rising Song was a rhythm widget answered in time (hold for long, tap for short); the owner: "I hate that." It is now a clued sequence on a two-key keypad: each phrase taught by a creature that repeats it and pinned in the journal, the order said by the Moon and printed in the keypad's prompt, a wrong note a kind restart (Ground Rule 29). A bonus for getting it right first time (`on_fail` sets a flag the `on_solve` bonus reads) keeps the challenge without a fail state.
- (Halfmoon round 19, Dec 22 2026) **A hint shared by several rooms says nothing that is true in only one.** The wet matches' nudge, "I know what's hot in here", sat in a hint list every room shared, so in the lamp room it sent a player looking for heat that was two floors down. Build shared hints with a function that takes the room (`shared_hints(down=True)` in Halfmoon's generator) and give the other rooms the place by name ("The stove downstairs has plenty"); read every shared hint aloud in each room it is listed in.
- (Halfmoon round 19, the independent panel) **A hint that holds from the start goes first in the list.** Hints are last-match, so "Set the wet matches on the hot stove to dry" ([has wet_matches], true from the opening) listed late hid every other hint until the matches were dry. List it right after the room's opener, and turn on `metadata.lint.early_hint` (`tools/lint/early-hint.mjs`), which warns on a hint true for the starting kit listed after conditional ones.
- (Halfmoon round 19, the independent panel) **What the line says, his hands show.** "I hold it over his dish", "I take it down and thumb it" and a Look from a spot where his head covered the clockwork were said with empty hands or from the wrong place. Hold the kneel or a pose with the thing in his hands for the whole line (a `play_pose` beside the line, its seconds the clip's length), give a thing its own `look_range` small enough that he walks to its spot, step him clear of what he just used when he would stand over it, and give a windy room its own idle set (`view.character.sprite_set`, the set's `walk: "walk"`).
- (Halfmoon round 19) **The verb badge waits for the opening's lines.** The right-click badge sat over the caption box stepping through verbs while the wake lines held the clicks; the player now shows it only once input is free and no line is up (shared code: nothing to do in a game but keep `lock_input` on the opening's lines).
- Teach the verbs: leave the right-click badge on (`verb_nudge` is on by default: never turn it off without another way), `item_tab_pulse`, an opening line that points at the first action; `simple_verbs` for gentle games.
- Deaths warn first, where the player meets them: the first try at a deadly act only warns (it sets a flag), the second kills; never a one-click death on scenery (Ground Rule 7). The exception is a danger set up before the moment (owner, Dec 19 2026: "We don't have to be so forgiving... made for adults"): a wrong answer to someone the game has already said not to cross can kill on the first try (Blackmarsh's Tank and his cornbread), with Undo or a checkpoint right back at the choice.
- Answer the natural tries: each item on each big thing (`item-coverage` lint, 70%+ in a one-room game) and each pair a player will combine, as answer-only `combinations` (`consumes: false`, the result one of the two). [Combinations](#combinations).
- Hints nudge, then answer: one first-person sentence each, the always-true hint first (last match wins), checked along the route with `softlock-search --hint-trail`.
- Let the aha be the player's: no event that blurts the answer after a miss; the clue is something to notice.
- Reward the optional: `add_score` with `bonus: true`, `max_bonus` and a `bonus_format` in the story's words, and let the player know they exist before the card (a sound or a line on the first one found).
- A meter's collapse never moves the hero: no `set_view` in `meters[].on_empty` (she comes to where she fell, or drinks the water she carries), and a gate asked for once (boiled water before the cave) is not asked on every crossing. Follow the Water's collapse carried her from the river back to the crash on a second cave crossing, which the owner met as a bug; its winning route now crosses the cave twice more, so `route-check.mjs` fails if it comes back. Put the walks a player will repeat (back through a door, a second crossing) into `route.json`.
- A generator's pose table and an object's `walk_to` say the same spot: when a `play_pose` places the hero, the pose's spot wins, so a stand-spot fix made in `walk_to` alone changes nothing (Follow the Water's river kneel stayed under the idling launch for a round).

**Voice and sound on a budget**
- (Halfmoon round 18, Dec 20 2026) **Judge recorded music through a small-speaker filter, not LUFS alone.** The keeper's sea-song sat on the loudness table at -23 LUFS and was nearly silent on a phone: 93% of its energy at 60-125 Hz, -40 LUFS through a 200 Hz high-pass. Before installing a take, read it both ways (`advkit.audio.small_speaker(path)` against `lufs(path)`; `advkit/audio.py --check` prints both and warns over 10 dB apart). When the picked take is bass-heavy, check the other takes already paid for first; else lift the tune before cutting the loop (`advkit.audio.eq(x, sr, low_shelf=(200, -18), bell=(600, 6, 4))`, zero-phase, then master), aim for about 8 dB or less between the two readings, and read the seams again.
- (Halfmoon round 18) **A catch-all pool leads with the item's own lines.** Two shared lines in 10 of 16 slots made every wrong try sound like the same two answers: give each item two recorded lines about itself that hold in every room (no "up there", no thing she isn't pointing at) and at most one shared line.
- Never a silent room, and score the climax: music from the first beat, a sound for every deed, the music dropping out or swelling at the payoff (stand-ins from `tools/chiptune.py` and `tools/sfx.py`).
- Let the person choose the cast: a casting page with 2-3 candidate voices per speaker, each reading a few of that character's real lines, playable in the page beside the line and the character's picture; the person picks per speaker, and only then is the batch recorded (owner, Dec 19 2026).
- Cast for clear diction: one short s/sh/th/r test line per candidate voice, transcribed and compared word for word, before any batch; no breathy, whispery or lisping library voice unless the character calls for it. [Sound and Voices](#sound-and-voices).
- Voice what is heard most first: the opening, the payoffs, the timed warnings and the win (`voice.py --payoff`), after the words are frozen (a reworded voiced line loses its take); within the approved concept's cap no separate go is needed, and anything over the cap is asked first.
- Pictures cost money: no test pictures, many things per sheet, the cheapest model that does the job, `imagegen.py --budget`, every reference kept inside the adventure, and a wrong picture re-prompted once, not repaired. [Making the Pictures Yourself](#making-the-pictures-yourself-the-gemini-api).

**Tools and proof**
- `make.py check --strict` fails on any drift: adventure.json against its generator, the scripts README, and RUNBOOK.md against `scripts/runbook.json` (`runbook.py scripts/runbook.json --check`; the scaffold does all three).
- Tour stops show states a player can reach (reach them through the route's steps, never by setting flags he can't have together), every death, pose and win stop has an `expect`, a moment mid-run is shot with `capture: "on_expect"`; then look at every picture.
- A tour stop that adds one form of an item removes its other forms (a stop holding two "Bucket"s reads as a bug that isn't in the game).
- The proof's "deaths reachable" counts only deaths inside the goal's cone (a line under it counts the moves left out): `--all-deaths` lists every one, and a `death-` tour stop proves each warned death plays.
- List small hotspots after the big thing they sit on (a letterbox after its door): a later box is on top, so a covered one can't be clicked, and route tools that click by id never notice. The validator's `covered hotspot` warning catches it; `play.cjs --mouse` clicks with the real mouse (As Big as It Looks, the owner's first play).
- Validator 0 errors, `--showcase` checklist read row by row, the soft-lock search exhaustive, `route-check.mjs` in CI.
- (As Big as It Looks, Dec 2026) An item's `examine` runs only with Look: the player has no other way to examine an item (a click on it in Items), so a part that comes off on a Hand examine can never come off. Put the deed on the Look, and let the whole item work where the part is needed too. The harness and `route-check.mjs` can send any verb, so a route can pass where a player is stuck.
- (As Big as It Looks) An event's `trigger` is itself a condition (`{"type": "all_of", "conditions": [...]}` or `view_is`), never `{"type": "condition", ...}`: an unknown condition type evaluates true, and the climax fired on the first click.
- (As Big as It Looks) A tour stop's `set_view` takes `"at": {"x": …, "y": …}`, not an array (an array puts him nowhere, so floor zones never set); and a `move_object` with `hide_at_end` hides the object in the state at once (the player draws the run), so expect a line for a stop mid-run, not `visible`.
- (The Harvest revamp, Dec 2026) `dev_skip` shortcuts are route-neutral: a shortcut that hands over an item the real route doesn't carry (the Keth-Vari's helmet, a mission patch) proves a game no player plays, and the joined route then fails at the step that needs it. Give each zone's shortcut only what every way into the zone has, and let passwords add the points the route has earned there (The Harvest's `_zone_points` in `first_floor/game.py` collects each zone's non-bonus `add_score` ids).
- (The Harvest) Prove a zoned game as one `--milestones` run (`--order 0,1,2,8 --goal win --cache`): `--cache` only works with `--milestones`, and one run labels the segments as the order runs.
- (The Harvest) Run `--hint-trail` over the milestones after the hints are written: a danger hint that holds in several rooms (a pursuer's hum) wins last-match over the room's progress hint and tells the player to do something only one room allows. Scope a danger hint to the rooms where the danger strikes (`view_is`).
- (The Harvest) A `{"do":"rhythm"}` route step plays a rhythm widget in route-check and play.cjs; never stand in an empty keypad step for it (the browser can't play that).
- (The Harvest) Keep the source paintings an edit or a cut-out reads in `backgrounds/<area>/source/`, not beside the rooms: the unused-files sweep deletes what no view shows, and a build then fails on a missing source.
- (The Wreck of the Marguerite, Dec 2026) A close-up an item opens is a `show_closeup` picture, never a close-up sub-view: a sub-view opened from inside another close-up gave the proof states with no way back out, its first soft-lock (19 sub-views became pictures).
- (The Marguerite) The engine never reads `phases[].starts_when`: put `advance_phase` on the event that starts the phase.
- (The Marguerite) A prop shown by `visible_when` must also start visible (`initially_visible` true): the engine needs both, or it never shows (Odile never held Pomme).
- (The Marguerite) Check a Gemini edit's size before cutting it: an edit asked at 1376 wide came back 1344, so compare width and height with the room's and align before merging (`advkit.edits`).
- (The Marguerite) The ending goes inside the climb's `traverse.then` (with `hide_at_end`), not in the last view's `on_enter`, so the showcase checklist's walk-out row sees him leave.
- (The Marguerite) Warm things in a cool room keep their own drawn colours: a hue `sprite_filter` turned the copper helmet teal; accept the sprite-light warning with a reason instead.
- (The Millpond) A sleeping or mumbling NPC whose lines name the solution ("unless he sneezes...", "warm it by the fire") solves the puzzle before the player thinks; let him flavour the world and leave answers to the hint ladder (round 6).
- (The Millpond) A death needs its moment: the deed's own sound and a jolt (`visual_cue` shake), then the card a beat later, not a card on the click (round 6). The soft-lock search won't list a death whose move changes nothing relevant; prove each with a tour stop (`expect.game_over: "lose"`).
- (As Big as It Looks) `traverse` `hide_at_end: true` keeps the hero hidden across a following `set_view`: leave it off a traverse that ends in a room change (the row across the brook hid Dot in the valley).
- (As Big as It Looks) A floor mark the player must find (a chalk cross) can't sit under the bottom subtitle box: put that room's lines at the top (`message.position: 'top'`, `setting.subtitle_avoid`).
- (As Big as It Looks) When a puzzle needs one spot, show the spot in the world (a mark on the floor), walk the hero there after one missed try, and name the place in the second hint.
- (As Big as It Looks) Every room change is played, never a cut: crawl through the hedge, row the boat, climb the stair (the owner on As Big as It Looks: "some of the transitions just seem not thought out all the way").
- (Follow the Water, Halfmoon) Deaths are warned once, then kill (a WARNED(flag, warn, death) helper in the generator); each gets a tour stop with `wait_for: "game_over"` and an expect, never a fixed wait. A death line must not say a painted thing changes (a lamp going over) when the room can't show it: describe what comes in, a sound, or the hero.
- (Follow the Water) A pose shorter than about 1.5 s gets `capture: "on_expect"` in its tour stop, or a busy machine misses it.

**Honest card**
- Numbers counted from the adventure and the logs (rooms, voiced lines, pictures and their cost from `imagegen.py spent`), never typed; the design doc, the card and CLAUDE.md say the same.
- Tags say what a player gets: `feature: voiced` only when most lines are (otherwise `feature: voiced moments`), no studio or series names, and how the pictures were made in plain words.

### Ground Rules (read these first)

1. **Schema first, no code, never the engine.** Everything is JSON. If you think you need engine code, search `docs/ADVENTURE_SCHEMA.md` first: it almost always exists. As a builder you never change the engine or the shared tools (`client/`, `desktop/`, `tools/`): everything you write lives in `adventures/<id>/`, and a package carries only that folder, so an engine change would not travel with your game anyway (and the project takes no outside engine changes). When the schema truly can't do something, find another way with what it has, or write it under "Engine requests" in `design.md` (what you wanted, why, and what you did instead) and tell the human.
2. **Item IDs are not object IDs.** `has_item`, `use_item`'s `item`, `remove_item` and `combinations` take the **item** ID (`brass_key`), never the world object you picked it up from (`key_on_hook`).
3. **Consumption is explicit.** Items stay in the inventory until `remove_item` or `consumes: true` removes them.
4. **No soft-locks.** Before any `remove_item`, `consumes: true`, irreversible `set_state`/`hide_object`, one-shot dialogue choice or meter drain, check every later place that needs it. The soft-lock search (section 10) is the proof; run it after every puzzle change.
5. **First match wins for interactions, last match wins for hints.** Put the most specific interaction first. Put a view's unconditional hint *first* in its `hints` list, the specific ones after it.
6. **Never leave a click silent.** Every object has a `look`; give `hand` and `talk` a line wherever a player will try them. The engine has a fallback, but your own line is always better.
7. **A death is fair only with a warning.** LOOK at the danger warns first; the `game_over` has a `title`, a `reason` that says what went wrong and hints what to do instead, and Undo brings the player back. A warning on an optional Look is not enough: the first try at the deadly act itself only warns (it sets a flag such as `fire_warned`), and the second try kills. Halfmoon's match struck at the oil butt (`FIRE_WARNING`, then `FIRE_DEATH` in its `scripts/build_adventure.py`); round 1's Veteran and Casual Player both marked the instant death down. A danger the story has already set up (a person the player was told not to cross, a choice whose stakes were spelled out) needs no second try: it may kill at once, as the old adventure games did (owner, Dec 19 2026: these are for grown-ups); the setup is the warning, and Undo or a checkpoint returns to the choice.
8. **One file, no duplicate keys.** A key written twice in the same object parses fine and the *last* one silently wins. Edit existing blocks; never append a second `sprite` or `shadow`.
9. **Hotspots are top-left, sprites are bottom-centre.** Object `position` is the hotspot's top-left corner; a `sprite` and a character placement are anchored at the feet (bottom centre). Everything is in the 960x720 space (section 5).
10. **Floors are open floor only, and conservative.** A `walk_area` never reaches behind furniture, or the character looks like he is standing on it (Walkable Floors, section 3). When in doubt, make the floor smaller: he never walks between tables, over a desk, against a railing or near a ledge's lip if any frame of him would overlap the painted thing or stand where no floor is painted. If a spot would put him in front of something that should be in front of him, he doesn't walk there at all (owner, Dec 17 2026, on The Harvest's later floors: "walking on top of the security desk", "overlapping the railing", "between the tables": "we just have to be more conservative"). Check every floor with ghosts at the near and far edges (`preview-hotspots.mjs --check --mask … --ghosts`) and look at the hero's whole figure, not only his feet. **Nothing painted in the foreground is walkable** (owner, Dec 20 2026, Follow the Water: "she's able to walk over some flowers that are in the foreground … anywhere she's walking, the things that are more in the foreground layer of the background image, she can't be walking on top of that"): the frame plants every jungle room has in its lower corners, fern lines along the foot, roots, rocks, logs, stumps, the fire ring, crates and wreckage are cut out of the mask from their top to the frame's foot (Follow the Water's `F(x0, x1, top)` boxes in `build_floors.py`), and the check is her figure along every walk, not only where she stops: `preview-hotspots.mjs <adventure> <view> --walks` draws ghosts along the real paths between the start, every arrival and every stand spot. A cut can split a floor (the tracer keeps the largest piece): leave a corridor about 33 units tall and 49 wide, and move a stand spot or arrival a cut has left in the plants.
11. **Voice needs effects, not `response`.** The `response` shorthand is a plain message. Any line you may voice later should be a `message` effect so it can carry `voice`.
12. **Validate before you call it done**: 0 validator errors, and the search says the start can win with 0 soft-locked states.
13. **Never ship a silent, still room**, even a one-room escape. Every room needs (a) sound: music or a recorded room bed (a bed is a recorded take or nothing, never filtered noise or a hum made in code: owner, Dec 28 2026, on the Tinker's hiss), plus `sounds.item_pickup`, `combine` and `win`; (b) a little light that breathes: `ambient_lighting` on the lamp, the window, the clue; and (c) at least two things that move: animated `sprite` objects (a pet that peeks, a flame, rain on glass, a ticking clock hand). Procedural ones need no art: `advkit.sprites` makes the usual ones in one call each from the painting itself (`pulse` a painted light breathing, `flicker` a stuttering tube, `drip`, `motes` dust in a light shaft, `orbit` a moth at a lamp, `steam`, `glow` a light breathing on the floor, `passing_shadow` boots past a lit door gap; `idle_loop(kind, ...)` calls any of them by name, as Blackmarsh's `scripts/build_idle_life.py` does; `idle_sheet` saves the sheet and gives the sprite block and position), or a short script draws frames (Tilly's `scripts/draw_window_rain.py`); purely decorative ones take `pass_through: true` and no interactions. Open sky, air and weather move with `view.particles` and no art at all: a shooting star every 6-12 s across a `region` drawn around open sky only (never over a planet, a ship or a figure), the painting's own stars or city lights twinkling (`anchor: "bright"`; preview the anchor points before trusting them), dust, snow or embers (`drift`), sparks, a flash in a storm cloud; give the first one a `first` a few seconds after the room fades in, keep it faint, and look at it in the running game at 1920x1080 (ADVENTURE_SCHEMA → Particles; The Harvest's spacewalk in `first_floor/opening.py`). Ask the human for character sprites (a pet, the player) with Gemini prompts in the design doc. Stand-in effects made in code are fine until real audio exists; a room bed is not (see the First-Try Checklist).
14. **Teach right-click with the badge, not a tutorial.** The engine shows a small right-click badge at the top of the picture by default (the verb icon turning through look, move, hand, talk) until the player has used two different verbs or changed verbs three times (players can also press 1-4, turn the mouse wheel or click the verb chip; the ☰ menu's Controls entry lists it all). Leave it on: no `setting.tutorial` is needed, and never set `setting.verb_nudge: false` unless your own adventure teaches the verbs another way. A tip-box `tutorial` replaces the badge, so use one only for something the badge can't teach. **For a gentle game, turn on `setting.simple_verbs`** (one smart click: Hand when a thing answers to Hand, through it when it is an exit, otherwise Look; right-click still cycles the verbs) and set `verb_nudge: false`: a five-year-old shouldn't have to learn verbs, and a review panel's casual player marked Tilly down for it.
15. **Land the ending and reward the player.** Don't end on a bare `game_over`: walk the hero out: one `traverse` into the doorway with `front: {object, from_y}` (the doorway's rim drawn in front of him once his feet pass it), `hide_at_end: true`, and the `game_over` win in its `then` (or in a following pet's `play_pose` `then`), with a `title` and a first-person `reason` and its `voice`. Give points for each step (`add_score` with an `id`, `setting.max_score` about 20, `sounds.score`). Voice the payoffs first: the opening lines (spoken dialogue, see The Showcase Recipe), the combination (`voice` on the combination), the puzzle solve and the win line. A game for older players (the default) has real danger: several fair Sierra deaths (the Audience table below), each warned or seen first, Undo bringing it straight back. **Never in a gentle game**: a red end screen punishes curiosity, and a first-time player may not know Undo. Keep the joke as a gag with a sound and play on (Tilly's raisin: she makes a face, puts it back, a sad trombone plays). Tilly and the Attic Door does all of this. **The climax happens on screen, in the room**, before any card: the deed (a `traverse` up the stair, a `play_pose`), a cue (`visual_cue` `flash`, the music dropping out through `music_when`), the world answering (`move_object` runs the threat off, a `lighting_variants` on the payoff's flag lights the window), a beat of the room as it is now, then the card. A `fade_to_black` over the moment the whole game builds to, with the card reading out what happened, was every persona's first complaint on Halfmoon Ledge (round 1, 7.76); its `CLIMAX` sequence in `scripts/build_adventure.py` is the fix.
16. **One way to leave a room, everywhere.** Pick a single rule for ways out and keep it in every room, or players get lost. For a guarded door (a cell, a gate, a counter with a guard), Hand (knock), Talk (ask the guard) and Move (walk up) all do the same thing: the guard asks a yes-or-no question, and yes takes you through. Write it once with `same_as(I("hand", DLG(...)), "talk", "move")`. A door that opens only at some hours says when, through its Look, its guard and a hint. Blackmarsh's owner found knock-to-leave in one room and walk-to-leave in the next confusing.
17. **Let the room tell the time** when the time of day matters to the puzzles. Use a visible cue that changes with it, not a clock: Blackmarsh's stripe of sun moves across the cell floor from morning to evening (a sprite with `frame_when` on the time flag, plus a `lighting_variants` tint). Point it out once in a Look line.
18. **A hunter is fair.** Anything that patrols is heard 6 to 9 s before it arrives (`warn_seconds`, a `warn_sound` and a `warn_cue` for players who can't hear), every room it sweeps has a hiding spot (`hiding_spot`) or a way out, the first catch lets the player go (`on_caught` with a grace), the danger is the first thing a hint says, and no timed interruption comes before the opening lines end plus about 60 s of free play (Blackmarsh's first yard call moved from 45 s to 70 s). The validator warns about a swept room with nowhere to go; `--showcase` about short warnings.
19. **Lines wait for their voice.** One clip plays at a time and a new voice stops the last, so never time the next line from a clip's length by hand. The engine already makes every timed line (a `delay_then`, an event, a patrol warning, a pose's `then`) wait until the line being said has finished, so a short delay never talks over a long clip; only a click, or `"interrupt": true`, cuts a line off. Lines that follow lines still read best in one `sequence` whose beats wait for the voice before them (`after_voice`), built with `advkit.voice.talk()`. `after_voice` after an unvoiced line waits that line's reading time, so a first build before any voices is paced the same way: never copy the engine's reading-time formula into a generator. A moment *inside* a line (the CLINK as the key comes up, a purr under "Purrrr") is a beat with `at_voice: N`, N a mark kept beside the recording in `audio/voice/marks.json` (`mark = advkit.voice.marks()`, then `BEAT(..., at_voice=mark("floor_crack_4", "CLINK"))`); never a `delay_then` guessed from the clip. Only words belong in anything that can be cut short by leaving the room; flags, items and states run first. The validator warns when a voiced line is cut off by the next one, and when a chained delay holds a state change.
20. **A hotspot is only the painted thing; stand him where a person would.** Draw the box round the thing itself, not its surroundings; the wall, floor or cupboard around it is a separate `pass_through` object (or nothing), so a click beside it doesn't use it. Give anything he uses or talks at a `walk_to` beside it, on the side a person would use, facing it (a door's handle side, a slot side-on, never up on a toilet or through a bed). After the deed, turn him to the camera if he speaks (`set_character` `facing`): never his back to us while he talks (the owner, Dec 2026, on Blackmarsh's tray and Tilly's shelf).
21. **Use things from a spot near them, mid-room, facing them.** He walks to where a person would stand to use the thing: the keypad, the console, the shelf, the item on the floor. Never to a far corner, never with the close-up opening while he is still across the room (owner, Dec 17 2026: The Harvest's specimen-room keypad walked him to the bottom left before its close-up opened: "really jarring"). Set `walk_to` beside the thing and check every Hand and use with `preview-hotspots.mjs <adventure> <view> --stands`.
22. **Arrive from the side you came in.** In a game of rooms joined left, right, up and down, the hero enters each room from the edge or door he came through: leave by the right edge, arrive at the left edge facing right, walking in; go up a stair, arrive at its top; come back down, arrive at its foot. Every `set_view` carries an `at` on the matching side (`tools/arrival-spots.mjs --write` fills them from the exits) and `walk_in` stays on, so he walks in from that edge instead of appearing mid-room (owner, Dec 17 2026, from the partner's play of Wren: "render the character as if he's coming from that direction").
23. **Every sprite is finished art in its place.** A seated person has legs and a chair under them (or a table hides where they'd be); a figure behind a counter is cut where the counter is (`view.foreground`); nothing is a floating torso, a half-keyed edge or a sprite missing the part of the body the room should show (owner, Dec 17 2026, on the Millpond's miller in his chair with no legs). Look at every sprite in every room at 200% before calling it done.
24. **Four screens at least, and some just for the view.** Every adventure has at least four screens a player walks through (owner, Dec 17 2026: two felt too small). Not every room needs a puzzle: a room can hold one item or one clue, or nothing but the place itself, a beautiful painting with its life (`view.particles`, an idle sprite, its own bed) and a Look or two that tell you where you are. Those rooms give the player a sense of place and the art room to breathe. Draw every one with Follow the Water's care (the house style, ART_GUIDE → The House Style): the same anchor attached, the same pixel grid, its own life. A gentle one-room demo like Tilly is the exception.
25. **A living world, never bloat (owner, Dec 19 2026, the lessons of the old King's Quest games).** Make the world feel bigger and lived in, but every addition must earn its place by doing at least one of five jobs: **a clue** (or a second route to one, which rescues a stuck player), **a joke**, **a danger** (set up, warned, fair), **a vista** worth stopping for, or **a payoff** of something set up earlier. If it does none, cut it. What to borrow:
    - **Scenic screens with one thing in each**: a view between puzzle rooms with one detail worth a Look, life on it (particles, an idle animal, its own bed) and a small reward for looking (a bonus point, a lesson, a line that deepens the story). Never an empty walk-through.
    - **Life nobody has to click**: animals and passers-by that cross, peek, flee or call (a toucan over the canopy, a turtle past a porthole, an octopus that slips away as the hero comes close). Cheap: drawn in code or one sheet for several; a quiet answer if clicked. Build each with `advkit.adventure.creature` (Look, Hand and Talk in place, a Hand that sends it off and the room's `on_enter` that puts it back), and give a resting one idle frames played as a slow `sprite.sequence`.
    - **Small characters with one purpose each**: a minor person or creature gives one thing (a clue told their way, a trade, a laugh) and is done; a portrait and a few voiced lines, never a dialogue tree for its own sake.
    - **Optional trades for points**: side chains that reward exploring and never gate the win (Follow the Water's mail sack), or whose item can always be got again. Never a dead end: the no-soft-lock rule (13) stands and the proof covers every addition.
    - **Threats on the clock, not random**: a creature seen at a set time and warned (a patrol with `warn_seconds`, a hiding spot), so co-op stays in step and the proof can see it.
    Leave behind: dead ends, random deaths, mazes of empty screens, pixel hunts, long walks with nothing in them. Budget it like everything else: a scenic screen is one picture (about $0.07) and a few voiced lines; a small character a sheet, a portrait and 300-800 credits. Add a batch after the panel settles (new content resets the review), then re-prove and run a round on it.
27. **The hero always talks on screen (owner, Dec 21 2026: "whenever Gus is thinking out loud, especially in the cell, ... he's using his mouth ... maybe that could just be our theme: they just always talk. And they can break the fourth wall").** Every hero turns to the camera and moves their mouth on each line of their own, thinking aloud included: the player is spoken to directly, fourth wall and all. Set `character.lip_sync: "always"` and `character.talk_facing: "camera"`, and give the hero mouth art on the row that faces us of every set they speak from (a `talk` set, `talk_overlay` patches, a mouth drawn by code with `advkit.sprites.drawn_mouth_overlay`, or `mouth` points) and on each pose they speak from with their face showing. Follow the Water's Nell, the Marguerite's Ida and Blackmarsh's Gus are the models. Only a pose with the back to us stays still: Blackmarsh's marsh ending, where on the owner's word (Dec 24 2026) Gus crawls out of the pipe and says his closing lines facing away, the king raised against the sky, is the one scene that turns its back on the rule; ask the owner before staging another. The `--showcase` checklist's "The hero walks, idles and talks" row checks for the mouth.

26. **Everyone who speaks on screen has a moving mouth (owner, Dec 20 2026: "an immersion thing").** The hero's mouth moves on his lines, and every other person drawn in the room moves theirs on their own voiced lines: the object sprite that draws them names them in `sprite.speaker` (the same name as their lines' `speaker`, or any name their `setting.speakers` entry shows) and carries mouth art, a `talk_overlay` (a painted face: cut from a talking sheet with `advkit.sprites.talk_overlay`; a pixel-art face: drawn by code with `advkit.sprites.drawn_mouth_overlay`, no new pictures), a `talk` sheet or `mouth` points. That covers the opening, cutscene and win staging too wherever a person stands in the picture while they speak. Only people heard and not seen (a radio, a voice through a door) or a face too small for a mouth go without, accepted with a reason in `metadata.lint.npc_mouth`. The validator's `npc-mouth` check warns on every still mouth, and the `--showcase` checklist has it as a row (ADVENTURE_SCHEMA → Lip movement for other people).
28. **Secrets for replay: the mystery is the point (owner, Dec 21 2026).** Every showcase has 3-5 `setting.secrets` (a gentle game 1-2): small combinations a curious player can find (eat every food she can eat, hear every story, live through three close shaves), each `{id, title, when, points?}`. Read their `when` from flags, states and items the game already sets: a secret adds no logic, nothing can read it, and the soft-lock proof leaves secrets out, so it stays as it was. The title names the deed, never the recipe; the win card shows "Secrets: 2 of 5" with the found titles and the rest `???`, never what they need. Never needed to win, never a pixel hunt; one the direct route finds is a fine first taste, the rest belong off it (`route-check.mjs` prints how many the route finds). The validator's `secrets` lint flags a secret nothing can ever satisfy (ADVENTURE_SCHEMA → Secrets).
29. **No timing or dexterity puzzles (owner, Dec 22 2026: "It should be more of like a memorization or like a clued sequence instead of like a physical skill based timing thing. I hate that.").** Puzzles are solved by noticing, remembering and reasoning, never by rhythm or reflexes. A tune, a knock or a signal the story asks for is a clued sequence: the world teaches it in pieces the player can find again (a creature that repeats its phrase on every Talk, a line pinned in the journal with `message.journal`, a `reference` picture), the order is said plainly, and it is entered on a `keypad` with picture keys (`keys[].image`, drawn in code on the game's grid) that never locks: a wrong entry starts over with a kind line and costs nothing. Set `metadata.lint.clues` to the flag that means the player has the whole sequence, so the soft-lock search and `--hint-trail` enter it only after the clue. A `rhythm` widget is allowed only where it can't fail a player. The Millpond's Rising Song is the model (frogs, owl and bees each hum a phrase; the Moon says the order; nine hums on two keys).

**Audience.** Pick it first; it changes several settings at once. Set `metadata.audience` so the validator holds you to it.

| Setting | `"young"` (a gentle game: Tilly) | `"all"` (the default) |
| --- | --- | --- |
| Deaths | None: a gag with a sound, then play on (the validator errors on a death) | Real danger, King's Quest V style (owner, Dec 17 2026): several fair deaths spread through the rooms (about 4-8 in a short game, more in a long one), so the player is a little wary of every step and every stranger: a drop, a current, an animal or a person provoked, the wrong thing touched, a bad answer to someone, waiting too long. Each is warned or seen first, has a punchline `title` and a `reason` that hints, and Undo or a checkpoint brings the player back. Not a gentle no-danger game unless the builder asks for one; themes stay appropriate (no gore) |
| Verbs | `setting.simple_verbs: true`, `verb_nudge: false` | The four verbs; the right-click badge teaches them |
| Hints | Voiced, with a `nudge` first press on every conditional hint (`H(text, nudge=, voice=, nudge_voice=)`) | A nudge first, then the answer |
| Words | Short lines, `setting.subtitle_scale` 1.3, the item tip says where the items are | Free |
| Keypads | Colour keys (`keys[].color`), the clue a picture to notice | Any |
| Card | `difficulty_rating` 1 to 3 | Honest |

**The human's part is taste, not testing.** Before any "first look", prove it, audit the script, play it through and check the sound yourself (The Human's Part Is Taste, Not Testing). Then run the review loop (Dark Factory; The Review Panel) until its three bars hold: the whole game at a 9.4 average with nobody under 9, polish at 9.5, the first room at 9 for every reviewer; report with a 🟢/🔴 verdict at the top. The older gates (an 8.0 average before the owner's first play, near 9 before release) are floors, not targets.

**Art goes through scripts.** Keep every raw picture untouched and turn it into game art with a script you can re-run; when a picture itself is wrong, re-prompt instead of repairing it. See Build Scripts: Let Code Line Up the Art (section 3).

### The Human's Part Is Taste, Not Testing

You lay the foundation fast, and you make it solid: the human brings an idea, the pictures and sounds the runbook asks for, and their taste. **Everything else is the agent's job, and that includes finding every problem before the human does.** Then expect many rounds: the human plays it, says what feels off (a pose, a joke, a pause, a picture), and you fix it and hand it back. Those rounds are what make an adventure human, readable, playable and lovable, and no adventure here shipped without them (owner, Dec 19 2026). Never hand over an adventure for a "first look" that a human has to debug. Blackmarsh was built this way: the owner only followed the runbook and dropped in pictures, and every check below was the agent's.

**Before saying "ready for your first look", the agent has done all of this:**
1. **Proven it can be finished.** The validator shows 0 errors, and the soft-lock search finishes with 0 soft-locked states, whole or in milestones (Validate and Prove Solvable, section 10).
2. **Audited the script with fresh eyes**, three ways at once (three sub-agents if you can start them, each handed the script dump and nothing of your conclusions):
   - **The story:** does it hold together, is it rich? Each character needs a want and a moment, and the hero needs a past that pays off at the end. Do names, numbers and times agree everywhere?
   - **Every line as it will be read aloud:** voice, repetition, typos, numbers and abbreviations a voice will misread, lines that mix speakers.
   - **Text against the logic:** lines no player can reach, lines that lie about the game state, a character who knows things they haven't been told, hints that don't match the real solution, deaths that come without a warning.

   Fix what they find, then search for soft-locks again.
3. **Played it through in the browser** from the title screen to the win, the way a player would, through real clicks (a Playwright script that follows the winning route). Take a screenshot of every room in every state it can be in: day and night, before and after each change, each pose, each person. Look at them all. Also check that every death plays and that Undo comes back from it.
4. **Checked the sound:** every room has a bed and music, every effect fires at its moment, and the loudness is measured, not guessed.
5. **Written down what's still a stand-in** (placeholder art, synthesised sound, unvoiced lines), so the human knows what a first look will and won't show.

**Ask the human only for what only a human can give:** pictures and recordings from the tools they have access to, choices of taste (a voice, a tone, an ending), and their reaction. Never ask them to find a bug, check a layout, or test whether a puzzle works. If you are unsure, test it yourself. When something only a human can judge is still open (does the music feel right, is the joke funny), say so plainly, and say what you checked instead.

### The Review Panel: Six Reviewers, Three Panels

The panel takes your foundation as far as it can go before a person spends any time on it: a loose idea goes in, and a winnable, checked, already polished adventure comes out. It doesn't replace the person's play: it makes sure their rounds go on taste, not on bugs. **The method, the bars and the copy-ready reviewer, polish, first-room and fixer prompts are in the [Dark Factory](#dark-factory-from-one-line-to-a-94-game-with-no-human); the personas' full checklists (their lenses) are in `.claude/skills/review-dashboard/SKILL.md`.** This section says who the six are and what each is given.

| Reviewer | Folds in | What they judge |
| --- | --- | --- |
| **The Critic** | Critic, AI Skeptic, Streamer | Is it actually good (story, characters, writing, humour, pacing, the ending; no grade inflation), and would a player who distrusts AI-made games, or a streamer's chat that just read "made by an AI agent", find reasons to dismiss it: art, writing and voice tells, padding, sloppiness, no point of view, every clip-able flaw, and what feels hand-made. |
| **The Player** | Casual Player, Adventure Veteran | The first ten to fifteen minutes (knowing what to do next, hints, frustration, would they come back tomorrow) and puzzle logic and fairness (clues before the need, deaths warned first, no pixel hunts or moon logic, every obvious action answered). Drives the game off the main route. |
| **The Designer** | Game Designer, World Builder | Setup and payoff, the engagement curve (something new every few minutes, no dead stretch), onboarding and the difficulty ramp, the core loop, agency and feedback, and the living world (Ground Rule 25): each room's job and life, creatures that answer; it proposes costed new rooms and creature interactions. |
| **The Director** | Film Director, Art and Sound Director | Composition and staging of every shot, the setting before the action, rhythm and transitions, voice performance and timing, the emotional arc; one consistent look, animation, sound in every room, loudness, music, and whether every sprite looks natural in its space. |
| **The Polish Lead** | Polish Lead | Every frame at 100% and 200%: feet on the painted floor, contact shadows, scale against depth, draw order, light and palette, keying fringes, the pixel grid, poses against the walk, props in hand, every room change played, mouths, tethers, the HUD at every window size, typos. Runs alone over the whole game (it catches what the others don't), and its score is the panel's sixth. |
| **The Builder** | Builder, AI Agent | Does it showcase the engine, is the package clean (generator, scripts, docs, runbooks), could a builder make something like it, and how close an agent with the docs would get first try: missing or ambiguous docs, mistakes the tools don't catch, and the changes that would make the next adventure easier. |

**Three panels, three bars** (Dark Factory → The bars): the **whole game** (the six: average 9.4 or more, nobody under 9), the **polish** pass (the Polish Lead alone: 9.5 or more) and the **first room** (the six, scoped to the card, the opening and the first room as a new player meets them: 9 or more each). Add a reviewer when a game needs one (a family player for a gentle game), but never drop the Critic, which carries the AI Skeptic.

**What each reviewer gets** (gathered once per round by one capture agent, the same folder for all): the playthrough (`play.cjs --mouse`: every action, its line and a screenshot), the tour (every room in every state, every pose, person, death and the win; `film` stops for staged beats), the opening check (`intro.cjs`), the script dump and `design.md`, the audio facts and the voice report, the validator's `--showcase` output, `items-cover.cjs`, and the previous round's JSON to check item by item. They may drive the running game for what the material lacks. **The Builder** also gets the package as a builder would (the generator and `scripts/`, the runbooks, the assets), the docs it would read cold (this guide, `docs/ADVENTURE_SCHEMA.md`, `ADVENTURE_BUILDER.md`, `docs/ART_GUIDE.md`, `tools/README.md`, `tools/advkit/README.md`) and the build log: every fix needed while building is a place the docs or tools let an agent down. Never your own opinion of the game, the fixer's notes or the commit messages.

**Rounds.** Review, merge into one list, fix (one fixer, never a reviewer), verify, then a fresh panel of new sub-agents told the round number but not what changed. After a fix round re-review only reviewers under the bar or whose area changed and carry the others; a full panel at least every third round. If two rounds move the average by less than 0.1, change approach (the stall rule). Three rounds is the least, not the most: loop until the bars hold on one commit.

**Write each round's lessons down before the next round.** A fix that lives only in the adventure teaches the next agent nothing. Add each fix a future game could repeat to the [First-Try Checklist](#first-try-checklist-what-every-panel-has-caught) (one line: the rule and the feature or tool that keeps it; a new class goes in its At a glance list), and log the round at the top of `docs/HISTORY.md`. `node tools/review-check.mjs reviews/<id>/round-N.json` says which of a round's quoted word fixes (`Cut 'X'`, `'old' → "new"`) are kept in adventure.json and which are still open (a rewrite of a voiced line stays open until its take is re-recorded).

**The report** is the Dark Factory's hand-off report: the verdict first (🟢 ready for a first play, 🔴 not yet, 🟡 playable but held back by something only a person can supply), each panel's scores by round, the machine gates, the spend, what is still a stand-in, and every ask complete and inline. Green only when every reviewer says ready and the three bars hold (owner, Dec 10 2026: "9+ before I show anyone beyond my wife"; anti-AI players judge the showcases harshly). The bar is that a hostile stranger plays it and is impressed, not that it works.

**Pixel-art check without eyes.** Headless browsers draw in software and hide GPU smoothing: a pixel-art game that looks crisp in your screenshots can look blurry on a player's Windows/Chrome machine. Use `setting.pixel_art` (the engine then scales with CSS `zoom`, not a transform), read every picture on its own grid (`advkit.pixgrid`), and prove it with `python3 tools/check-pixel-art.py <adventure.json>`: every background and sheet drawn in whole, flat game pixels, every sprite scale on the grid. That catches the common causes (averaging, fractional scales, soft edits); a screenshot from the human's own screen is the last check for the rest.

### Progress Dashboard: one page the builder can follow

Start it before the design, and keep it current: the builder follows the whole build on one page that fits a screen
with no scrolling (owner, Dec 16 2026: "a visual representation, one page, no scrolling, so I can see the progress and
follow along"; Follow the Water's was the model). It shows, at a glance:

- the game's name, what you are doing **now** (one line) and how many of the runbook's steps are done;
- every room as a small picture, the start room marked;
- the runbook: each step with a done / doing / to do / blocked dot and a short note (the Build order above is the list);
- the spend against its caps (picture dollars, voice credits) and the counts (rooms, items, points, voiced lines);
- **the cost to finish**: the voices still to record, in the order to record them (the payoff lines, then hints and
  nudges, then the rest), with lines, characters and credits for each, and what is left of the picture budget;
- the latest result of each check (validator, proof, route, tour, footsteps) and the open issues;
- after each panel round, its scores.

Half of it is counted from the adventure, so it never drifts: `python3 tools/advkit/progress.py adventures/<id>` writes
`status.json` from `adventure.json` (rooms, items, points, voiced lines, the cost to finish at the game's own
credits per character), `reviews/<id>/` (the latest panel's scores and the averages by round) and your notes,
`adventures/<id>/scripts/progress.json`: the phase, the steps and their states, the checks, the issues, the spend,
each room's uploaded picture (`images`), the voice rate (`voice_rate`: 0.44 credits a character on Eleven v4, measured,
unless this game's own `credits.log` says otherwise), voice work beyond the silent lines (`finish_extra`:
re-records) and the pictures, music and sounds still to make (`other_cost`); the shape is in `progress.py`'s
docstring. Pass `--route-voice` with route-check's `--voice-json` output and the page also prices the route-only
batch (the silent lines on the winning path). Update the notes as each step starts and ends, and re-run it.

The page is a template, `.claude/skills/adventure-builder/progress/index.html`. Where your tools can publish a Claude
**Data** artifact (a dashboard): start one from the Data type, add a dataset `status` (a JSON file), publish this
page as its `files/index.html`, upload each room's picture (copied down to about 480 px wide) and put its `/_blob/`
url in the notes' `images`, then after each update upload the new `status.json` and point the dataset at it (its
`source.url` and `updated.at`, written with the version you last read). Give the builder the link once, at the start.
Without artifacts, put the same facts at the top of the adventure's `design.md` under "Progress" and keep them current.

Update it before and after every panel round, whenever a step starts or finishes, and whenever money is spent.
Never claim a check passed that the status doesn't show.

### Work in Parallel: Sub-agents Make It Fast

If your environment lets you start sub-agents, use them from the start, without waiting to be asked. An adventure has many independent jobs: the script, the art pipeline, the sound, docs, the review panel and the proofs. Done one after another they take a day; in parallel, an afternoon. You coordinate: you split the work, brief each agent, route findings, commit, and keep the human informed. Every so often, check whether something else has become unblocked and start it.

**What is safe to run in parallel.** The rule is **one owner per file**. Two agents writing the same file is how work gets lost.

| Lane | Owns | Runs in parallel with |
| --- | --- | --- |
| Content | The adventure's generator (`scripts/build_adventure.py`) and therefore `adventure.json`. One agent only. | Everything else |
| Art | Sprite and background build scripts and their outputs. It edits `adventure.json` only through small load-patch-write scripts, or hands the values to the content agent. | Content, audio, engine, docs |
| Audio | Sound recipes, songs, beds, voice clips, `audio/CREDITS.md` | Content, art, engine, docs |
| Engine (the engine's own maintainers only; a builder never edits `client/`, Ground Rule 1) | One feature per agent, in `client/src/`: schema doc, types, engine, component, tests | Content, art, audio |
| Docs and tools | The guides, `tools/` | Everything, unless it touches the same doc |
| Read-only | Reviews, audits, playthrough and tour capture, plans | Always safe |

- **Read-only work is always safe**: run the six reviewers at once, and let an auditor or a material-capture agent run alongside the fixers.
- **Shared files** that several lanes need, such as `AdventurePlayer.tsx` or `CLAUDE.md`: brief each agent to check `git diff` first, re-read right before each edit, keep edits small and local, and stage only its own lines.
- **Generated JSON**: only the generator writes it. If two agents must patch it, each loads, patches only its own keys, writes it straight back and validates. Neither ever writes from a copy it read earlier.
- Never give two agents the same task. When a later finding belongs to a running agent, send it to that agent instead of starting another.

**A pipeline, not batches.**
1. Start the six reviewers together (the Polish Lead on its own whole-game pass). Each returns the review JSON (Dark Factory → Template: the review JSON).
2. As soon as two or three reviews agree on something, start a fix agent on it. Forward each later review to that fix agent as it lands.
3. When the fixes land, a capture agent re-records the playthrough, the tour, the script dump and the audio facts for the next round. It also writes a list of each earlier finding as fixed, not fixed, or needs the human, checked against the running game.
4. Meanwhile, start the jobs nobody is waiting on: a soft-lock proof, a tool the reviews asked for, a docs chapter, the human's runbook with its pictures inline.

**Brief every agent like a colleague who has never seen the project.** The brief is all it knows. Give it:
- the goal;
- the files to read first;
- exactly what it owns and what it must not touch;
- the other agents working nearby, and how to share with them;
- the proof to run before it commits: type check, tests, validator, soft-lock search, the playthrough, and screenshots it must look at;
- the commit rules: only its own files, wait and retry if `.git/index.lock` exists, never commit screenshots or scratch files, and the commit message footer;
- what to report: commits, what it skipped and why, proof numbers, and asks for the human with complete prompts.

Tell agents not to spend money: credits, paid APIs. They list what needs it, with an estimate, and you ask the human.

**Your job while they work.**
- Commit agents' in-progress files as checkpoints only when the type check passes and the adventure validates, so nothing is lost if a session ends. Leave scratch files out.
- Keep a progress page current if the human wants one: what each agent is doing, scores per round, and the improvements and their status.
- Schedule a check-in every 40 minutes or so to look for newly unblocked work.
- Pass the human only what needs them, as one batched report or runbook with every picture to attach embedded, in order.

**Traps we hit.**
- **Hot reload:** browser runs break when another agent edits the client mid-run. The dev server reloads and the game restarts. Make the harness detect a page reload and fail loudly, then re-run.
- **Memory:** heavy jobs together exhaust it. Big soft-lock searches plus several browsers ran out at 13 GB. Run proofs one at a time, or use milestone proofs.
- **Mixed commits:** one agent's files get swept into another's checkpoint commit. That's harmless; have each agent confirm its final version is in HEAD rather than re-committing.
- **Inconsistent ids:** dashboard rows written under two names (`tilly` vs the adventure's real id) split the data. Use the adventure's real id everywhere.
- **Generator drift:** a generator rebuild can silently undo hand edits made elsewhere. Put every edit in the generator, and check with `make.py check --strict`.

### Fast path: a playable one-room adventure in minutes

A one-room escape needs only sections 4, 7 and 10. Art and audio can come later; the room plays without them.

1. **Design on paper first** (5 to 8 objects): the goal (a door), the puzzle chain that opens it (an item, a combination, a code you read somewhere), a few fair deaths with warnings (none in a gentle game: a harmless gag with a sound instead, Ground Rule 15), and a hint per step. Write it as a short `design.md`.
   - **Each puzzle step is an idea, not a copy.** The player works out what to do: reads a clue in one place and applies it in another, or sees a use the object wasn't made for (a magnet and a yo-yo string become a fishing rod). A step that only repeats what is in front of them is a chore, not a puzzle, except for the youngest players. Fit the step to the age: for ages 5-7, copying a found clue is the puzzle (Tilly keeps it: the drawing shows beside the keys once she holds it, and finding the drawing is the idea); from about eight, make it a decode (the balloons' colours in the order of a rhyme on the back, balloons tied to the toys they match; Blackmarsh's Psalms count), so the solve is a small "aha".
   - **The character the story is about is heard.** Give them at least one voiced line: a note read aloud in their voice, a memory, a call from off-screen. Tilly's story is about Grandpa: he calls up from the kitchen (six voiced lines, over the kettle, at the clues and at the win), and the game turned warm the day he spoke.
2. **Start from the showcase template**: `node tools/new-adventure.mjs <id> --title "..." --template showcase --audience young|all --prompt "<theme>" --hero "<description>" --pronouns he|she|they` writes a four-room house-style generator on advkit with a hero, `make.py`, a runbook, a route and a tour that win (the same start as the Build order above). It walks, talks and passes the showcase bar on stand-ins drawn by code before any art exists; replace them file by file as the runbook steps land (`make.py pictures`, `make.py voices`). `--hero` and `--pronouns` go into every art and voice prompt it writes. Replace its stand-in story with yours in `scripts/lines.py` and `scripts/build_adventure.py`: your rooms, objects, items, `combinations`, a keypad if a code is read somewhere (Keypads and Close-ups below), your deaths and the winning `game_over`. To read the JSON a generator writes, `.claude/skills/adventure-builder/examples/snowbound-observatory/adventure.json` is the minimal no-hero JSON (no character on screen, so its opening is a paged `intro_text`): one room in house style with a combination, a code read in the room and entered on a keypad, a warned death, a meter with a refill, ordered hints, and the door's locked/unlocked interactions in the right order. The Complete Minimal Example (section 11) is smaller still.
3. **Leave the art out for now**: no `background_file`, so nothing is missing (No Art Yet below). Put the Gemini prompts in `design.md`.
4. **Check it**: `node tools/validate-adventure.mjs <path>/adventure.json`, then `node tools/softlock-search.mjs <path>/adventure.json --goal win`. Fix what they report until the validator shows 0 errors and the search says the start can win with 0 soft-locked states.
5. **Register and play** (section 10). Then add the paintings, re-run the validator, and fit the hotspots to the art (section 5).

Cold-start agents following this path have built validated, provably winnable one-room escapes in about 90 seconds to two minutes. That is a foundation, not a finished game: the Showcase Recipe below, and a person's rounds of play and notes, are what make it one.

### The Showcase Recipe: from one prompt to a finished, charming room

Every item below that a machine can check is checked by `node tools/validate-adventure.mjs <adventure.json> --showcase` (pass, fail or by eye, with how; `tools/lint/showcase-checklist.mjs`): run it after each pass.

The quality to aim for is Follow the Water and Halfmoon Ledge (Dark Factory → The models); this recipe's story is the first showcase's. Tilly and the Attic Door (`adventures/tilly-and-the-attic-door/`) went from one sentence to a polished showcase with **about 2 to 4 hours of a person's time** (an estimate from the git history: 23 free Gemini pictures and about 8 rounds of feedback) and **under a free month of ElevenLabs credits** (about 4,200 of the 10,000, logged per batch; the voices were made on a paid plan for the licence), with free music and sounds. The agent built the playable foundation in under 2 minutes; everything below is what it took to make it *charming*, learned the hard way over those rounds of a person playing it. Follow it and the human's time goes where only a human can help: answering a few questions, making the pictures, and playing it and saying what feels off.

**The shape of the work (plan it with the human in this order):**
1. **Build it playable first** (the Fast path above): JSON, no art, validated and provably winnable. Show them it running.
2. **Write the whole art list at once** (The Art List, section 2, plus the poses in step 3 here) as numbered steps, each with the picture to attach and the exact prompt. Put it in one doc or the design file, never scattered through chat. Make every mask and every reference picture yourself and hand them to the human as files to attach.
3. **Give the hero a pose for every physical interaction** that would otherwise do nothing visible: Tilly rides the rocking horse, sits in the armchair, tugs at the locked chest, and walks out through the door at the end. These little moments are what players remember. Each pose is a 4-frame blue-screen sheet of the hero alone (or the hero with the object, when the object moves with them, like a rocking horse).
4. **Voices** for every line the player hears often, in one chosen voice, one take each (Sound and Voices, section 4). **Record only after the three-way script audit and the first panel round have changed the words**: a reworded line loses its clip. Record the payoffs first (opening, combination, solve, win), then the rest in one batch.
5. **Room sound, music, footsteps** (free, credited), then **polish passes**: play it, fix what looks pasted on, re-record lines the pictures contradict.

**Reference pictures at true size (the most important trick).** Gemini draws a figure at whatever size the reference shows. Before asking for any pose, composite the hero's real game sprite beside the object at the size the hero is *in the game at that spot* (frame height × `character.scale` × the floor's `depth_scale` there), standing on the same floor line, and attach that picture. Tilly's first ride came back with her as tall as the horse because the reference showed her that size; the true-size reference fixed it (`sprites/raw/ref_pepper_and_tilly_v2.png`, `ref_chest_and_tilly.png`). Also say the ratio in words ("the lid's front edge is at about her shoulder height"). Make it with `advkit.refs.true_size(...)` (reads the size from the JSON), and when the pose is installed, check it with `node tools/preview-hotspots.mjs adventure.json <view> --pose <object id>`: the pose's first frame beside a ghost of the hero where he plays it, heights printed; the two must match.

**What Gemini gets wrong with pose sheets, and the fix in code** (all in Tilly's `scripts/build_sprites.py`):
- **Facing**: it often draws the other way even when told. Mirror in code (`Image.FLIP_LEFT_RIGHT`) so the hero faces what they're using.
- **Missing frames**: some frames come back without the hero (two of four horses were empty) or drawn from another angle (the first cat frame). Use the good frames and make extra ones in code (Tilly's "rocked forward" frame is the level frame rotated 9° about the rocker).
- **Frames as separate figures**: cut them with connected components, not fixed columns (`advkit.sprites.components()` / `frames()`), and match their sizes by area when one comes back bigger.
- **Line the frames up on the part that must not move**: the feet for standing and walking, the **head** for sitting with swinging legs (`advkit.sprites.cells(frames, anchor="head")`; `align()` for any other anchor), the **hands** for gripping something (so they stay on the lid), the rocker's contact point for a rocking horse. Then bake a loop with an order list (`advkit.sprites.loop(cells, [0, 0, 1, 2, 2, 1, ...])`) about as long as the line spoken over it.

**Placing a pose in the room** (pose sprites are `pass_through` sprite objects, hidden until used):
- **Stand the hero where a person would really stand to do it**: beside the thing, on the floor next to it, never in front of furniture she would have to lean over; facing the thing. Check the spot (`preview-hotspots --pose`, or a ghost at the `walk_to`) before asking for the pose, because the true-size reference is drawn there. The owner moved Tilly's shelf reach to the back floor, right of the chest (commit 30b6608), after she had been reaching over it.
- The interaction walks the hero to a spot first (`walk_to`, on the floor), then plays the voiced line with `lock_input: true` and one `play_pose` effect: `{"type": "play_pose", "object": "<pose>", "seconds": <the line's length plus a little>, "then": [...]}`. Never hand-stitch `start_hiding` + `show_object` + `delay_then` [`hide_object`, `stop_hiding`]: that chain gets the timing wrong or forgets `stop_hiding` and loses the hero. Several poses in a row are `steps` (`[{object, seconds}]`); someone else's sheets (a pet following her out) are `steps` with `hide_player: false`; a follow-up line or the win card goes in `then`, not in a separate delay. Put the pose's feet where the hero stands, at the same depth scale, so nothing jumps: size anything that stands on the floor (a pose, a pet's trot) with `advkit.adventure.depth_at((adventure, view_id), y)`, read from the adventure, never a copied formula.
- Package under 10 MB: `pack-adventure.mjs --compact-audio` and `--lossy-match` on the character sheets only (sprites laid over the painting stay lossless so no seam shows); put the flags in the adventure's `make.py pack`. Make `check --strict` fail when the scripts README leaves out a script.
- **Place a kneel or reach from the hand point, not by eye.** `advkit.anchors.hand_point(sheet)` measures it (the farthest pixel toward the reach in the frame's lower half for a kneel, the highest for a raised arm), `grab_offset` turns it into 960x720 units from the feet, and `reach_spot(target, offset, facing)` gives the spot (Follow the Water's `KNEEL_SPOT`/`GRAB`). Ask for a reach pose (arm out to the object, low or high) with a true-size reference of the hero beside the very thing, measure where the hands are on the frame in the script that keys the sheet (the outermost opaque column at hand height, from the sprite's bottom centre), and write it into the sheet's sidecar; the generator then works out the stand spot from the point the hands must land on: `spot = (target_x ∓ hand_dx, target_y + hand_dy)` by facing (Halfmoon's `spot()` with `DISH_HANDS`, `TAP_HANDS`, `BOX_HANDS`; `build_sprites.py` writes `hand_dx`/`hand_dy` into `sprites/keeper.json`). One kneel sheet reused for a dish, a tap and a box left his hands 50 to 70 units short of all three (Halfmoon round 1).
- Check contact in a screenshot, not in numbers: hands **on** what they grab (Tilly's hands first floated beside the chest's lid), bottom **on** the seat (she first sat square-on and looked pasted onto the chair; sitting sideways on the blanket fixed it), feet **on** the floor.
- A move made of several poses that the owner is still drawing (getting out of a bed: lie, elbow, legs off, sit, push up, stand) is a declared list of (pose, seconds, sound) in the generator, and the build skips a pose whose picture hasn't landed (moving its sound on to the next pose), so each picture goes in on its own and the move plays well from the first one. Put every pose's feet, and the spot he stands up on, where the sitting pose's feet are, or every cut jumps; hold the sit and the stand a beat before walking off, never cut from sitting into a stride. Poses on furniture are best asked for as edits of the empty room crop with the hero painted in (true-size pictures of the neighbouring poses attached), cut out against the painting: Blackmarsh's `scripts/build_bed_poses.py`. When the set is good enough, close it: a missing in-between is better left out than waited on (Blackmarsh dropped its sit-up pose, Dec 7 2026).
- A pose that replaces something painted (a horse that rocks) needs the painting edited to remove it, shown together with the pose (`pepper_gone`).
- **Sounds and swaps ride on the pose, never on a delay timed beside it.** A prop moment (the cat peeks, the lid lifts) is a `play_pose` too, with `hide_player: false`: `instead_of` hides what it stands in for (the sleeping loaf) and brings it back after, and a step's `sound` plays and its `effects` run as that step shows (`at_frame: 3` for the frame the hand closes on). A sound inside a looping or one-shot sheet goes on the frame it belongs to (`sprite.frame_sounds: {"3": "mrrp"}`), so it stays in step whatever the frame rate. The validator warns on a `delay_then` beside a pose that shows, hides, gives or scores (`deed timed beside a pose`) or only plays a sound (`sound timed by hand`): such offsets drift and a builder can't see it.
- A pose that travels (climbing up into a chair) goes in **one shared box**: draw each frame where it happens (feet on the floor, then knees on the seat, then sitting) in one canvas the size of the whole move. The sprite object then never moves. Play it once with `sprite.loop: false`, and play the reversed sheet to come back down (`advkit.sprites.place_at(frames, anchors, targets, scale)` draws each frame where it happens).
- A pose where the hero talks: ask Gemini for the same pose four times with four mouths (closed, ah, oh, oo). Keep one frame as the base and blend only the other mouths onto it after lining up the faces by template matching. The result is a `sprite.talk` sheet (Tilly on Pepper: `tilly_ride_talk.png`). When Gemini repeats a figure and the copies overlap, piece one clean copy together from the parts that don't overlap.
- A creature: let it **lie on** its cushion in a loaf (4 frames: calm, eyes closed, an ear flick, the tail lifting) rather than peek from behind something. A peeking head needs an occluder cut from the painting and still looks pasted on.

**Talking.** A voiced hero's mouth must move: `character.lip_sync: "always"` and a `talk` sprite set. Never use the drawn oval mouth on a painted face (it reads as a smudge). Ask for a 4-frame talking sheet of the hero's idle pose (mouth closed, slightly open, wide "ah", round "oo"), then blend just the mouths onto the idle frame after lining the faces up by template matching, so only the mouth moves: `advkit.sprites.blend_mouths(idle, talk_frames, mouth=(x, y), order=[None, ...])` (it prints nothing and returns each frame's match score: under about 0.6, that frame's face wasn't found). For a pose that replaces the hero (sitting), give its sprite a `talk` sheet the same way (`sprite.talk`, one row per mouth shape) with `advkit.sprites.mouths_onto(pose_sheet, columns, idle, mouths, mouth)`: `tilly_sit_talk.png`. Then **ship mouth patches, not whole sheets**: cut the blended talk sheet down with `advkit.sprites.talk_overlay(sheet, ...)` and set `talk_overlay` on the sprite set or `sprite` (rows are mouth shapes, closed to wide; one `anchor` per column, where the patch's top-left sits in the frame). Tilly's sit sheet went from 3.3 MB to 0.11 MB; keep the full sheet in `sprites/source/`. Check it with `node tools/check-talk-overlay-in-browser.cjs <package.zip>`. Tilly's sit (from `scripts/talk_overlays.json`):

```json
"talk_overlay": { "file": "sprites/tilly_sit_mouth.png", "frame_width": 89, "frame_height": 51, "shapes": 4, "columns": 11,
                  "anchor": [[132, 111], [132, 111], [132, 111], [131, 111], [128, 111], [131, 111], [128, 111], [132, 111], [132, 111], [131, 110], [131, 110]] }
```

**Subtitles that stay out of the way.** When the action happens in the bottom third of the picture (kneeling at a crack, a pickup on the floor), give that line `"position": "top"` so its subtitle sits at the top. For bigger text set `setting.subtitle_scale` (Tilly: 1.3). For a classic Sierra look, `setting.subtitle_style: "box"` puts each line in a translucent talk box with a double rule, naming the speaker from `message.speaker`. Subtitles show one line at a time by default (`setting.subtitle_max_lines` is 1: each new line replaces the last; the journal keeps them all), because stacked lines covered the drone that caught The Harvest's pilot in review. Lines said during a `play_pose` near the floor move to the top on their own (the engine keeps the band clear of every pose figure by default; Tilly's fishing line once covered the magnet going down the crack). In a game with patrols, `setting.subtitle_avoid: true` also moves the subtitles to the top whenever he or a patrol stands under them. The Items tab pulses on the first pickup (`setting.item_tab_pulse`, default on; `"every"` for a game with many small pickups); in `item_tip` say what to do with an item, never which side the tray is on (it moves: left when a way out fills the right edge, under the picture in a tall window). A door that only opens at some hours is invisible as a way out: set `setting.exit_hints: true` so hovering it names where it leads while it would open (Blackmarsh's round-3 reviewers kept knocking on the wrong thing). Chain a conversation's voiced lines with one `sequence` whose beats wait for the voice before them (`after_voice`) and `in_view: true`, so walking out mid-talk drops the rest instead of playing it in the next room: `advkit.voice.talk(*lines)` builds it, with every flag, item and state change in the first beat (only words may be dropped: Blackmarsh once lost the step-down slip, a soft-lock, to a cancelled chain). Never delay a line by the clip lengths before it.

**The opening.** After the opening cinematic (below), drop the player straight into the fully drawn room (`setting.wake` with a short `fade_seconds`) and play the intro as the hero speaking: voiced `message` effects with `lock_input: true` in one `sequence` from the first phase's `on_enter`, each line a beat with `after_voice: true` (`advkit.voice.talk`). Only artistic pauses are numbers (`wait`); never compute a delay from a clip's length. No intro text box, no blur, no "click to continue" (the owner's call on Tilly; the paged `intro_text` is for adventures with no hero on screen).

**A playable prologue, if a game wants one** (none of the five on the Play page has one; this is what the retired Harvest's log settled, `adventures/the-harvest/FEATURES.md` section 1):
- Start playable from the first frame: `setting.prologue` with its own view, the view's `enter_camera` fade-in and pull-out and a slow `camera_drift`. No menu cinematic before it.
- One physical action ends the prologue (Hand on a panel), not an item puzzle (a bolt driver was added and then removed).
- Use the message styles to separate voices: `radio` for a far voice, `comms` for a near one, `telepathic` for one in the head. `lock_input` only on the briefing lines the player must hear. Seed one payoff a player can recall later (the star count).
- End it with `play_cutscene` and `wake: true`: the title card at full strength on the impact, held about 5 s, then `setting.wake` (a blink and `stand_from`).
- Teach with tutorial tips marked `prologue: "only"` and repeat the basics as `prologue: "if_skipped"`; prefer the nudge badge to tip boxes.
- A cutscene sprite of the hero must be drawn at the size play left him in (frame height × scale × the floor's depth there); work it out from the JSON, never a copied formula.

**The Opening Cinematic (every adventure; owner, Dec 16 2026, lengthened Dec 19 2026).** Every adventure opens with 20-30 seconds of animation that sets the story up and shows what happened, then lands the player in the first room: "a little text maybe and a little animation… to reflect what happened as a setup. And then you land them into the adventure." Since Dec 19 2026 it is never cold: "a kind of back story/lead in with a few lines so that it's not going in cold for the user … a couple scenes in the intro that blend together like a movie." Never a fade in from black onto a room nobody has explained. Follow the Water is the model: Flores at dawn as the Cub takes off with the mail, a dissolve to the valley where the engine quits and she goes into the trees, the smoke dissolving into the smoke off the cowling in the crash room, five narrator lines over it.

`validate-adventure.mjs --showcase` measures it (the opening row) and, since round 11, a FAIL there fails `--strict`: build it before the panel. Only the owner's ask for a longer one moves the bounds: `metadata.lint.opening: {reason, max_seconds, max_lines}`; `metadata.lint.opening_legacy: "<why>"` is for games recorded before the rule.

- **Shape**: `setting.intro_scenes`, two or three scenes, 20-30 s in all (the checklist estimates it and fails under 19 or over 31). The first scene is the lead-in (who, where, when, why the hero is there: the airstrip, the dock, the bus), the next shows the *inciting event* (the plane goes down, the Moon falls in the pond, the cell door slams), the last is the first room. Not a summary of the game. The player can always skip it (the engine's "skip intro", Esc).
- **Blend the scenes like a film**: join them with `"transition": "dissolve"` (the next scene cross-fades over the last frame of this one, never through black; `transition_seconds`, default 1.6), or a `cut` where the second scene's camera `from` is the first's `to`. A *match dissolve* is the best join: put something on the same spot of both frames (the smoke out of the trees becoming the smoke off the cowling, a lamp becoming the moon). Keep `fade` (through black) for a deliberate time jump, `flash` for an impact.
- **The narrator** (one voice for the whole platform, a nod to the old adventure narrators: David, `ppLqTilh7rH7fbUVlXsf`, Sound and Voices → One narrator for every game): 3-6 short lines of back story, second or third person, dry, warm and a little wry, never the hero's own thoughts (those are hers, after the cut). Place and year plain in the first line ("Flores, in the Petén. March, 1953."), a joke on the beat if one fits ("Two hundred miles of trees. One engine."), and the last line handing the story to the player ("She walked away from it. Mostly. The rest is up to you."). Each line is a caption until it is recorded: wire it in the generator to a clip name (`audio/voice/intro_narr_0N.mp3`, or a take by exact text in `voices.json`) so the take attaches on the next build, and list it in the runbook's narrator step (the scaffold's `scripts/lines.py` NARRATION and `narrator_voice`; the project's own games also list theirs in `docs/voice/narrator_batch.json`). Time the moving things in seconds and the lines to land on them (a line on the engine's cough); a recorded take sets the line's length, so leave a second of slack around the impact.
- **The bookend**: the same narrator reads every death card (to the player, "you", or about the hero, never as the hero) and closes the win card with one short line after the hero's own: an epilogue part with `"narrator": true` (shown on its own line under her words, in italics, its voice said last; ADVENTURE_SCHEMA → game_over), e.g. "And that is how Nell Ferris followed the water out of the Maya Mountains. Thank you for flying with her."
- **Movement**: a sprite moving along a path (`move` `{to, seconds, delay}`, `spin` for a tumble, `bob` for floating), `particles` (rain, smoke, sparks, falling leaves, stars) and a `shake` on the impact. One moving thing is enough.
- **Sound**: 2-4 stand-in sounds from `tools/sfx.py` (`throb`/`hum` for an engine drone, `wind`, `slam` for the crash, `distant()` for far off), placed on the timeline with `sounds` `{file, delay}`, and **an impact cue** at the climax (a `slam` with a `shake`, or `transition: "flash"`). The game's theme may start under it (`music`).
- **Text**: the narrator's 3-5 lines above, narration over the picture (`style: "card"` only for a title on black). Captions first, on stand-in murmurs; the narrator's takes come with the game's voices (`make.py voices`, the narrator step's `voice_id` is David's).
- **The landing**: the last beat's `background` is the first room's own painting and its `transition` is `"cut"`, so the intro ends on the picture play starts on; the engine then starts the wake-up from the room itself, with no black hold or fade, so the cut is seamless. Set `setting.intro_title: false` and put the title in a beat (`title_card`, `hold` 5) if you want it; otherwise the 5 s title card plays before the intro.
- **New pictures, not the game's rooms (owner, Dec 22 2026: "the intro should try not to reuse images from the actual adventure and needs to introduce new ones. That gives it like an intro feel, and then you can land them into one of the existing scenes to start the game.")**: every scene before the landing is a picture the game itself never shows (the hero's world before the trouble, the journey there, the inciting event from outside), drawn in the house style with the anchor room attached; only the last shot lands on an existing room, with `transition: "cut"` or a dissolve into it, so the player steps out of the film into play. A room's painting pushed in or relit is not a new scene. Budget one to three Gemini pictures for it, one at a time with evaluation and review before the next (owner, Dec 22 2026). Openings built before this rule reuse rooms; they move to new pictures as each game's rounds allow.
- **Costs little in Gemini**: one to three new pictures, never the game's own rooms before the landing (Follow the Water's Flores airstrip: one call, $0.067, drawn with the valley attached, first try on the house grid). Sprites and effects can still come from what exists: a crop or plain copy of a room painting for the sky, the first room itself, a sprite drawn in code on the game's pixel grid (a small plane is a few dozen cells) or a frame of an existing sheet. Pixel-art games keep sprites at the game's whole-number `scale` and leave `camera` zoom alone (a fractional zoom resamples the pixels).
- **Bookends from the card's picture** (Halfmoon Ledge, `scripts/build_intro.py`): turn the ending's raw picture back an hour for the opening (beam out, lamp dark, fog), cut the ship out as its own sprite and sail it in, and light the same shot again for a payoff cutscene played from the climax, so the opening's question is answered on its own frame. Build the opening's landing scene from the room's own objects so the cut matches the first game frame exactly. No new picture: it is all made in code from art you have. When an opening line changes, change the intro test's text checks in the same commit, and let a browser intro test allow about 400 ms of overlap (the game starts just before the intro unmounts).
- **Hand-offs** (Tilly, Follow the Water): the landing shot may push over the first room's own painting (the rainy window, then the door) as the hero walks in on her walk sheet, but the scenes before it are new pictures (rule above); Tilly's opening, built before the rule, is all room painting. Draw the room's starting sprites in every shot on that painting, so the cut to play adds only the HUD. A walk-in moves at the hero's `walk_speed` (distance ÷ seconds) with steps every 3 / `frame_rate` seconds, or the feet skate. Two scenes on one painting join with `transition: "cut"` when the second's camera `from` is the first's `to`, and a sprite handed from one move to the next (level flight to a dive) keeps its speed if the second move starts partway into its ease (a negative `move.delay`). Screenshot densely around a cut before judging it: headless timing jitters. In a room full of props, draw the landing shot from the built objects at their start visibility (`initially_visible`, `visible_with`, `visible_when`, `frame_when` against the starting flags), plus the hero as the opening first shows him (Blackmarsh's `start_sprites()` in `parts/intro.py`); a bare painting makes every prop pop in at the cut. Night from a day painting: a full-screen `shade` plus a second `shade` with `direction: "down"` over the sky, with the sprites given night colours of their own (they draw above the shade). A beam turned about a lamp: draw the cone in the right half of a sheet twice its length, put the sheet's centre on the lamp, then `rotate` and `spin`. A reused in-game sound gets a `sounds[]` entry with a `volume`, since the intro plays one-shots louder than the room does.
- **Generated**: the generator writes it (an `intro_scenes()` function beside the rooms), so it is rebuilt with the game; the validator checks every file it names, and `--showcase` prints the row "A short animated opening…" (pass or FAIL, not yet a `--strict` warning).

```json
"setting": {
  "intro_title": false,
  "intro_scenes": [
    { "background": "backgrounds/sky.webp", "loop": "audio/sfx/engine_drone.mp3",
      "sprites": [{ "file": "sprites/intro_plane.png", "frame_width": 24, "frame_height": 12, "columns": 2, "frame_rate": 8,
                    "scale": 2, "at": [1010, 150], "move": { "to": [600, 420], "seconds": 4.5, "delay": 0.5 } }],
      "effects": [{ "type": "particles", "motion": "drift", "area": [560, 140, 420, 300], "count": 18, "color": [60, 60, 60], "alpha": 0.5 }],
      "sounds": [{ "file": "audio/sfx/engine_cough.mp3", "delay": 2.0 }],
      "lines": [{ "text": "Maya Mountains, British Honduras. 1953.", "style": "card", "pause": 0.6 }],
      "hold": 5, "tail": 0.3, "transition": "flash" },
    { "background": "backgrounds/crash_site.webp", "sound": "audio/sfx/crash.mp3",
      "effects": [{ "type": "shake", "amount": 8, "until": 0.7 },
                  { "type": "particles", "motion": "rise", "area": [380, 300, 220, 260], "count": 30, "color": [120, 115, 110], "alpha": 0.6 }],
      "hold": 3.5, "tail": 0, "transition": "cut" }
  ]
}
```

**Sound** (credit everything): room ambience (synthesised rain is fine), real music under it from the first beat (`setting.music`, quiet: `music_volume` about 0.2-0.35, under the opening and her voice; gate it with `music_when` only to end it, e.g. as the hero walks out so the win music plays alone: Tilly's theme once waited for the chest, and the owner said to play it from the very beginning; the `--showcase` checklist fails a `music_when` that is false at the start), footsteps (`character.footsteps`: a surface from the shared library, `advkit.footsteps.use_surface`, or 5 or 6 single steps cut out of your own recording with `advkit.footsteps.cut_steps`), chimes for pickup, combine, score and win, a silly sting for the joke, and a sound for every physical action (a creak, a clink, a purr, a note per keypad button with `keys[].sound`, a `fail_sound`; Tilly's `scripts/make_sfx.py` synthesises them all). CC BY sounds need a credit: put it in `metadata.credits` (shown on its adventure card), in the adventure's `audio/CREDITS.md` and in the README's Attribution section. Never let `.gitignore` swallow audio (the validator now errors on ignored files: 82 clips were once "done" but never committed).

**Voices.** One voice for the hero (ElevenLabs Eleven v4 with short acting cues in brackets, one take per line, a small test batch before a big one). Install the takes with `advkit.voice` (a takes file: trim, -16 LUFS, `audio/voice/voices.json`) and attach them in the generator by exact text (`voice.attach`), so a reworded line goes unvoiced rather than saying the old words; `python3 tools/advkit/voice.py --report adventure.json` lists what lost its voice (tools/advkit/README.md → Voices). Re-record a line whenever the pictures change what it describes (Biscuit "peeking" became Biscuit "curled up like a loaf"). Budget about 100 credits per short line.

**Words.** Write `setting.fallbacks` in the hero's voice (empty clicks, clicks on the hero). A clue is something to notice, not the answer printed (the drawing's balloons, not "the code is red, yellow…"). A keypad shows the same buttons, colours and count as the painted panel. Every line describes exactly what is on screen. Add one harmless joke (a gag with a sound in a gentle game, a fair Sierra death for older players), points out of about 20, the voiced payoffs and the walk-out ending (Ground Rule 15).

**The card.** Fill `metadata`: `tagline` (the card's one-line brief description), `difficulty_rating` (1–10), `play_time` (a short range), `rooms` (a number), `credits`, and `setting.max_score` (the card shows it as the points to earn), `tags` (up to 10: `"theme: …"`, `"feature: …"`, `"style: …"`, each 24 characters at most), and `setting.secrets` (the About panel counts the ones a player has ever found). No maker line and no "how it was made" on the card (owner, Dec 20 2026: it is friction for players; the Build page says how the shipped games were made): leave `made_by`, `made_prompt`, `made_note` and `made_stats` out, and credit the voices, music and tools in `credits`. The `tagline` gives nothing away: no puzzle, solution or ending. Give it a `cover`: one room, with the hook (the dragon, the Moon, the plane) as its subject, never a later room, a solved puzzle or anything that gives the game away. One room per card (owner, Dec 16 2026: slanted collages of several rooms were too busy side by side), but not the same shot as every other card: the hero standing front and centre on nine cards "just looks like the same template over and over" (owner, Dec 17 2026). Show the hero only when the hero is the hook, and then mid-action or another way than standing facing us; otherwise the creature, the prop or the place, close (`zoom` + `middle`) or wide. Look at the Play page's whole row before calling it done. It is made by a `scripts/build_cover.py` that is only a `SPEC` (`"layout": "card"`, one panel: view, slice centre, optional `zoom`/`middle`, hero or `False`) and `cover_main(SPEC)` from `tools/advkit/cover.py` (ART_GUIDE → Cover Pictures). Draw it **as played** (`room_as_played()`: every sprite that shows, at its in-game place, size, frame and layer, with the room's lighting), never the bare painting: a cover without the magnet and the yo-yo tells the player they are pickups (owner, on Tilly's card). Look at the result: nothing pickup-like missing, nothing floating. Then give it life: `node tools/cover-video.mjs adventures/<id>` (dev server on) films the same room in the game and writes a seamless 6 s loop, and `"cover_video": ["covers/cover_live.webm", "covers/cover_live.mp4"]` makes the card play it on hover. An empty room sells the game far less well. While it is unfinished, set `status: "under_construction"` and a `status_note`. Every card has the same layout, so don't try to make yours look different. Tags are a promise a Workshop filter will hold you to: `feature: voiced` only when most lines are voiced (`voice.py --report`), `feature: voiced moments` for a game that voices its payoffs; Halfmoon's 7 voiced lines of about 150 under `feature: voiced` was a round 2 finding. Leave `showcase` alone: it marks the engine creator's own flagship.

**Verify like a player.** After every picture, install it and take a screenshot in the game at the moment that matters (mid-ride, seated, mid-tug, the opening line). Drive the real UI with clicks (right-click to change verb, click the hotspot) as well as engine shortcuts, because Undo, input locks and walking only happen through the UI. Read the screenshot before trusting a log: a too-narrow filter once hid voices that were playing fine. **A tour stop is a state a player can reach**: reach it through the route's own steps from a real start, never by setting a flag or two he could never have together (Halfmoon's first `lamp-lit` stop showed the kipper back on the plate and the cat on the box, and its win card read 3 of 20). Every stop that starts a pose, a run or a death needs an `expect`, and a moment mid-run is shot as soon as it holds (`capture: "on_expect"`), never after a guessed `wait` (Halfmoon's `cat-midair` shot the cat already eating).

**Traps that cost the most time on Tilly:**
- Pictures pasted into a chat sometimes arrive only as a preview, not a file you can read. Ask the human to resend the file; don't guess at it.
- Placeholder art left in place reads as broken. Track what is still a stand-in and replace it.
- A Gemini edit repaints outside its mask (it once painted over a screen it was never asked to touch). Merge only the masked area, plus what clearly belongs to the change, into the original; never install the edit itself (ART_GUIDE → Editing an Approved Painting).
- A painting rarely matches the prompt's counts and colours (eight buttons, not six). Reconcile its painted facts with the script before recording (ART_GUIDE → Painted Facts). Then rewrite the room's prompt in `design.md` to what was painted, and lay a keypad's keys out as the panel is painted (Tilly's lock, round 11: two players noticed the mismatch). Check it in `make.py check --strict`: `advkit.adventure.check_painted_keypad(design_prompt("design.md", "### 1."), lock)` fails when the prompt no longer names the keypad's key count and colours.
- A painted thing the player can take (a magnet, a yo-yo) must be painted out of the background and become a sprite, or it stays on the shelf after pickup.
- (Round 10) **The win card shows the moment, it doesn't report it.** "Grandpa says I'm the best puzzle-solver" summed up a scene the player never saw; "Grandpa hands me the very first cocoa, with marshmallows on top. Biscuit gets her own chair." describes the painting. A voice may read only the card's opening sentence: cut the take in a pause with the takes file's `end` (advkit.voice), and the validator accepts a `game_over` reason that starts with its clip's words.
- (Round 10) **An item's Look shows and says the same thing.** The drawing's Look showed the front but read the back; the hint "look at the drawing again" then led to the wrong words. Say the front first (its recorded clue line), then turn it over in a second beat.
- (Round 10) **Show a keypad's reference as soon as the hero holds it** (`reference.when: [has_item]`). Making a player miss once from memory first was a needless failure. Twin buttons (two yellows) confuse a player even when the prompt says either works (Tilly round 12): give every button its own colour, recolouring a painted dot with `advkit.edits.recolour_dot` when the painting came back with twins.
- (Round 10) **Let the aha be the player's.** An event that says the combination right after the second failed try gave the one real idea away; wait (20 s, or the hint ladder) first.
- (Round 10) **Every line on the winning route of a voiced gentle game is voiced.** A silent line between spoken ones reads as a bug to a player who can't read. The validator now warns (audience `young`: the soft-lock search's shortest win replayed, `metadata.lint.clues` naming the keypad's clue flag); cut or reword a line to a recorded one until it is recorded.
- (Round 10) **Footsteps match the floor**: rug steps on bare boards read wrong (`sfx.footstep(surface="wood")` now exists). **Levels are checked as heard**: `python3 tools/advkit/audio.py --check adventure.json` (the loudness table in Sound and Voices).
- (Halfmoon round 1) **The hero stands beside, never on.** Amos was drawn standing on the cat at the dish and in front of the cat on the wick box; at the window his cap covered the schooner he was describing. The `stand-spot` lint compares him with sprites at his depth only, so for a Look at a window, screen or picture on the wall, give it a `walk_to` to one side, or `look_range: false`, and look at the screenshot.
- (Halfmoon round 2) **One character, one look.** A second sheet of the same creature (the cat eating, beside the cat as a loaf) must match the first in size (scale it by head width), palette and lighting (`sprite.filter` the same as the loaf's); and a pet the size of a dot can't carry a gag: draw it big enough to read at play size.
- (Blackmarsh round 14) **Never voice the foley.** "The door bangs." over the slot clank and "A pause down the pipe." over a cough are a narrator reading the sound effects, the first voice tell an anti-AI player quotes. Let the sound carry it (a beat's `wait`, or `advkit.voice.beat(line, seconds, sound)` for a real pause); the validator's `read-foley` lint warns. And say plainly how the pictures were made: "a person drew (Gemini)" reads as a lie; "made in Gemini from the agents' prompts, and picked" doesn't.

### The Big-Game Recipe (Blackmarsh)

A showcase room grows into a big game (Blackmarsh: four rooms, a day loop, 34 items, 11 deaths, six proof segments) by the same steps, each with its helper and its check. Do the Showcase Recipe first; this adds what a big game needs.

| Step | Helper | The check |
| --- | --- | --- |
| A day loop: the time of day and the schedule as flags, doors that open at some hours, a bunk that ends the day | `advkit.adventure.DayLoop` / `day_loop()` | `tools/advkit/tests/test_dayloop.py`; the soft-lock search over the loop |
| One module per room, one generator the source of truth | a driver plus a parts folder: `scripts/build_adventure.py` only runs `scripts/parts/` in order (Blackmarsh: `_kit`, `shared`, then one file per room, then `items`, `art`, `setting`, `sound`; each part starts `from .<previous part> import *`), each room's view, objects and hints declared with advkit | `make.py check --strict` (no drift), `make.py idempotence` |
| One rule for leaving a room, everywhere (Ground Rule 16) | `same_as(I("hand", DLG(...)), "talk", "move")` | the validator's exit-verbs lint |
| Pixel art end to end | `setting.pixel_art`, `advkit.pixgrid` (read every picture on its own grid) | `python3 tools/check-pixel-art.py adventure.json` |
| Floors from masks | `advkit.floors.floor_mask_from_painting`, `walk_area_from_mask` | `preview-hotspots --check --mask --clean --ghosts` per walking room |
| Portraits for people seen through slits and hatches | `setting.speakers` (each speaker's face, with `variants` by condition; a line names its `speaker`), stamped from the recordings with `advkit.voice.stamp_speakers` | the face-size and speaker-portraits lints |
| Proved per segment, from `setting.dev_skip` milestones | `make.py prove`: `softlock-search.mjs --milestones` with `--cache` (a segment whose logic is unchanged is skipped), `--time-budget` (each segment stops cleanly) and `--profile --summary-json` (which variable grew); shortcuts written with `--emit-skip` (route-neutral) and the route seeded with `--emit-route` | 10. Validate and Prove Solvable (the milestones command and the shortcut rules) and A proof bigger than one run |
| A tour that expects every death and every pose | `tools/playthrough/tour.cjs` stops with `expect` | `tour.cjs` exits 0, `play.cjs` wins |
| Talk is skippable; `lock_input` only for staged moments (the wake, a pose, a catch) | `advkit.voice.talk()` (`beat()` for a silence with a sound in it, `hold_pose_until_end`; it refuses a deed that would turn a later line's branch), never a post-pass over the built file | a playthrough that clicks through every conversation |

**Budget for the proof.** A day loop multiplies states: Blackmarsh's first three segments are about 5.7 million states each, about an hour each with a 6 GB heap (peak 4.0-4.35 GB), run two at a time; the whole proof is about 2.5 hours. Plan the milestones before the puzzles grow (shortcuts after every eight to ten free pickups), and give each segment heap room above its measured peak.

---

## 1. Package Structure

```
adventures/<adventure-id>/
├── adventure.json          # Game definition (REQUIRED)
├── design.md              # Story doc + Gemini prompts (recommended)
├── backgrounds/           # One image per view
│   ├── main_room.webp     #   1920x1080 recommended, any resolution works
│   └── closeup_desk.webp
├── sprites/               # Character/object sprite sheets
│   ├── character_idle.png
│   └── character_walk.png
├── closeups/              # Detail images for show_closeup effect
│   └── safe_interior.webp
├── audio/                 # Ambient audio + sound effects
│   ├── ambient_rain.mp3   #   MP3/WAV/OGG, loops automatically
│   └── door_open.wav
├── items/                 # Inventory item icons
│   └── rusty_key.png
└── ui/                    # Puzzle widget art (e.g. keypad key images)
```

The folder name IS the adventure ID. Use kebab-case: `the-haunted-manor`, `escape-from-mars`.

---

## 2. Background Image Generation

### The Art List: ask for everything up front

Before you send the human a single image prompt, write the adventure's **whole art list** from the puzzle chain, show it to them as numbered steps, and then walk them through it in this order. A room that only gets its paintings and nothing else feels flat. The things that change, and the things that move, are what make it feel alive. Asking for them late means re-doing work.

1. **Room paintings**, one per view (the prompt formula below).
2. **Close-ups** (a drawer, a note, a keypad, a map).
3. **State art: everything that visibly changes.** Go through every interaction and list each object the player will see change. For each one, pick a method:
   - **Something taken from a painted spot** (a yo-yo on a horse's ear, a key on a hook). Ask for the room painting *with* it, then for a mask edit that paints it *out*. The edited painting becomes the background, and the item, cut from the original, becomes a sprite that `hide_object` removes on pickup. This is the best choice when the item touches or overlaps other painted things.
   - **A loose item** (a cup on a table). Ask for the room *without* it, plus a blue-screen sprite of the item.
   - **Something that opens, breaks or moves** (a door, a lid, a curtain, a smashed vase). Ask for a mask edit showing the *after* state. Cut the changed area out as a sprite, hidden at first and shown with `show_object` when it happens.
   - You make the masks yourself: a copy of the painting with the area to repaint filled solid magenta (#FF00FF). Send each mask to the human as a file with its prompt: "Repaint ONLY the solid magenta area of this painting, and keep every other pixel exactly as it is. [what to paint]. Match the painting's brushwork, outline and light. No magenta left anywhere."
4. **Characters and anything alive**: the player character, a pet, an NPC (Ground Rule 13: at least two things that move). Per character, ask for:
   - an **idle** sheet: 4 frames facing the camera, small changes only (toes, a lean, a head tilt, a blink);
   - a **walk** sheet: 6 frames, side view facing right (the engine mirrors it for left). Every walk ask attaches `advkit.refs.walk_guide(<frame height>)` next to the true-size reference, and the frames are drawn as the guide shows: the strides on frame 0 and `columns/2`, the planted foot moving back evenly (Walking: the standard method);
   - for a creature: 4 frames of it lying or sitting on something in the room (a cat in a loaf on its cushion: calm, eyes closed, an ear flick, the tail lifting), not peeking from behind it;
   - **a pose for every physical interaction** of the hero (riding, sitting, tugging, climbing): see The Showcase Recipe, and always attach a true-size reference.
5. **Item icons**, one per inventory item, including crafted ones.

**Runbooks are complete and inline.** Put the art list in one doc as numbered steps, and make every step stand on its own:
- **The pictures to attach are embedded right in the step**, in the order to attach them: masks, true-size references, the approved room painting, model sheets. Upload them into the doc.
- **One complete, copy-ready prompt per step**: never an opening, middle and closing for the human to stitch together.
- **What to do with the result**, at the end of the step.

Never write "the file I sent you", "the picture from Step N" or "attach what it says". When a step needs a picture that doesn't exist yet (an earlier step's result), embed it into that step as soon as it arrives. Remove steps once they are done, so the runbook only shows what's left.

**Declare the runbook; don't hand-make it.** List every ask in `scripts/runbook.json` and build it with `tools/advkit/runbook.py` (a showcase's `make.py runbook`; `new-adventure.mjs --template showcase` starts one in the house style: the anchor room, the other rooms, the hero's sheets, the creature, the icons and the voice steps): an attachment with `mask` (magenta boxes on a painting) or `ref` (`advkit.refs.true_size` arguments) is made fresh every run, so no ask goes out without its mask or reference; a step drops out once its `done_when` file exists; a `kind: "unvoiced"` step gathers every line with no recording, and every line `voice.py --report` calls reworded (its clip says old words), into one batch of takes with cues. It writes `RUNBOOK.md` (pictures by path), a self-contained HTML page (pictures embedded in attach order, a Copy button on each prompt: publish or send it) and dashboard cards. Tilly's is the example.

**Never number the features in a picture prompt.** Gemini paints the numbers onto the picture. Write each feature as its own sentence instead.

**How to ask.** Send one prompt at a time, numbered and copy-ready. Say exactly what to attach ("attach `backgrounds/attic.webp` as the style reference", "attach the mask I just sent") and what to do with the result ("download it and drop it in this chat"). After each picture arrives, install it, fit or refit the hotspots, and show a screenshot from the game before moving on.

**Every sprite prompt** (characters, creatures, items) attaches an approved room as the style reference. In a pixel-art game (the default) use the house style's sprite template (Gemini Prompt Formula, below). In a painted game it ends like this:

> Use the attached painting ONLY as a style reference: match its brushwork, outline and light. Do NOT draw the room. NOT vector art, NOT a sticker, NOT a thick even outline. Background: one solid, flat, pure blue (#0000FF) from edge to edge, like a blue screen, with no gradient, no floor, no ground shadow and no blue anywhere on the subject. Exactly N frames in ONE row, evenly spaced with clear blue gaps between them; the subject is the same size and in the same place in every frame (only the described part changes). 16:9.

**What went wrong before, so you can head it off:**
- Without the word "blue screen" and the hex code, Gemini often returns cream or white. That can't be keyed cleanly: white socks and pale fur vanish along with it.
- Without the room attached, sprites come back as clean vector "sticker" art, which looks pasted on.
- Sheets come back as two rows that repeat each other, figures drift in size between frames, a ground line or cast shadow is painted under the feet, or a frame has a glitch (an extra bun of hair). Drop or fix the bad frame, line the rest up on the feet, and erase the ground line.
- A creature that "peeks from behind something" comes with its own something (a cushion that doesn't match the room's), and even cut out it looks pasted on. Ask for it lying on the room's object instead.
- An edit re-renders the **whole** picture, slightly softer and shifted. Never install it as is: align it to the original and blend in only the edited area.
- An edit can reach past its mask (an opened door's leaf swinging over the keypad beside it). Decide whether that's fine (here it was: the door only opens once the code is solved), or ask again.

Worked example, all of it in the repo: `adventures/tilly-and-the-attic-door/`. Its `design.md` has the prompts; `scripts/build_sprites.py` keys and lines up the character sheets and cuts the peeking cat along its cushion; `scripts/build_paint_edits.py` aligns the two edits, merges only their areas, and cuts out the yo-yo and the open-door sprites.


### Making the Pictures Yourself (the Gemini API)

An agent with a Gemini API key makes every picture itself, so the human only judges the finished game. `tools/advkit/imagegen.py` sends one complete prompt with the reference pictures in order and saves the result where the build scripts expect it (`backgrounds/raw/`, `sprites/raw/`, `items/raw/`). Halfmoon Ledge was the first adventure made this way.

**Setting it up (the builder, once).**
1. In Google AI Studio, click **Get API key**, then turn on billing for its Google Cloud project and set a budget cap there. The Gemini app plans (Plus, Pro, Ultra) don't include API access.
2. Give the key to the agent without putting it in chat or code:
   - in a Claude Code cloud environment, add a **network secret** for host `generativelanguage.googleapis.com`, header `x-goog-api-key`, no prefix (the proxy adds it to every request, and the agent never sees it);
   - elsewhere, set the environment variable `GEMINI_API_KEY`.
3. Check it works with `python3 tools/advkit/imagegen.py models`, which is free and lists the image models the key can use.

**Every picture costs money, so spend little.** At Dec 2026 prices a 1K picture costs about $0.039 on `gemini-2.5-flash-image`, $0.067 on `gemini-3.1-flash-image` and $0.134 on `gemini-3-pro-image`. Video, animation, keying, covers and clips are made from these pictures in code and cost nothing. The rules:
- **Only for something that ships.** Make no test or exploratory pictures, and no picture just to show the human an idea. If the tool or a prompt needs testing, test it with a picture you already have.
- **Many things to one picture.** Put every item icon on one sheet, every prop on one sheet, and all of a character's poses and directions on one or two sheets; code cuts them apart. A one-room game needs about 6 to 12 pictures in all: the room, maybe one close-up, a mask edit or two for state changes, the hero's sheets, one prop sheet, one item sheet and the ending.
- **Use the cheapest model that does the job.** Use `gemini-3.1-flash-image` for rooms and the hero, where the style is set. Try `gemini-2.5-flash-image` first for icons and props. Use the Pro model only for an edit that the flash models got wrong once.
- **Write the prompt once, carefully.** Use the formulas below and the true-size and room references, and read the prompt through before you send it. Never loop, and never retry the same prompt: a refusal or a bad picture gets a rewritten prompt, once.
- **Fix small flaws in code.** Cropping, keying, aligning, trimming or dropping a stray speck is code's job. Re-prompt only when the picture itself is wrong (the wrong object, the wrong grid, a cropped figure, painted text).
- **Set a budget and keep to it.** Pass `--budget <US$>` or set `ADVKIT_IMAGE_BUDGET_USD`: the tool refuses a call that would take the adventure over it, counting every `imagegen-log.jsonl` under the adventure folder. `python3 tools/advkit/imagegen.py spent adventures/<id>` prints the total. A scaffolded game's `make.py pictures` runs each open runbook step through it within `scripts/caps.json` (one at a time, so you look at each before the next). Put the total in `design.md` → Rounds and the hand-off report (never on the card).
- **Text the player must read is drawn by code.** A notice, a page, a label: ask Gemini for the blank paper and print the words onto the picture in a script, in a pixel font on the game grid for a pixel-art game, and give the clue a `show_closeup` of the same print. Gemini's lettering comes back as a smear or a blank sheet (Halfmoon's notice, both rounds; The Harvest's glyph screens), and it costs a picture to try.
- **Keep every reference inside the adventure.** The log records the output and each reference relative to the adventure folder; a reference from outside it (a scratch file) is copied to `refs/` beside the output first, so every picture can be made again from the repository alone. Keep the prompts in `scripts/prompts/`.

### Art Style

**Every new adventure is VGA pixel art on a 480x270 grid in the house style, unless the builder asks for painted art** (owner, Dec 15 2026; the grid raised from 320x180 on Dec 16 2026: "a little too jank looking", go to the '93 look). The house style is **Follow the Water's** (`adventures/follow-the-water/`), which the owner called "absolutely perfect": a 1993 VGA adventure screen with flat colour areas, dithered shading and crisp dark outlines, saturated colour even in the shade (teal and blue-violet shadows, one warm light, one or two small accents), a dark framing foreground, a lit middle stage and a clear floor. The hero, every sprite, portrait and icon are drawn in the same pixels and lit by the same light, so they sit in the room like part of the painting. **The full recipe, the templates with their slots, the build scripts and the mistakes to avoid are in `docs/ART_GUIDE.md` → "The House Style (Follow the Water)"**: read it before the first picture. In short:

- **`setting.pixel_art: {"width": 480, "height": 270}`**, sprites at **`scale: 2.0`** (one sprite pixel per game pixel). Use 320x180 at `scale: 3.0` only when the builder asks for a chunkier, earlier look (the first versions of Halfmoon Ledge and the Millpond were drawn that way and redrawn at 480).
- **Make the pictures in this order, each attaching the one before:**
  1. **The anchor room** (the hub) from text, with **only** a pixel-size reference attached: a 480x270 room of another game (`adventures/blackmarsh/backgrounds/cell_day.webp`).
  2. **Every other room** with the anchor attached.
  3. **The hero's model sheet** with the anchor attached.
  4. **Walk and pose sheets** with the model sheet attached (plus a pose guide or a true-size reference).
  5. **NPCs, creatures and props**, and **every item icon on one sheet**, with the anchor attached, on the cheap model.
  6. **The win picture** with the room it shows.
  A room drawn with another room of the same game attached copies its pixel grid, so **a grid is set (or changed) only by a fresh anchor from text**, never by an edit.
- **The hero is 87-120 game pixels tall**: about a third of the picture outdoors with deep floors (Follow the Water's Nell, 87), 44% indoors (Blackmarsh's Gus, 120). A face the player must recognise gets a portrait beside its lines (ART_GUIDE → Pixel-Art Games).
- **The scripts read every picture on its own grid** (`advkit.pixgrid`; never averaged, resampled or palette-cut): rooms (Gemini 3.1 Flash Image returns 1376x768, a 2.865-pixel grid) down to 480x270 and back up 4x with nearest-neighbour; each sprite at the step that makes it its game height (`grid_of(sheet, drawn_height / hero_height)`).
- **No resampled sizes**: a `depth_scale` or `walk_area.scale` changes the hero's size only through drawn `sizes` on his sprite sets (ADVENTURE_SCHEMA → Size and perspective: whole sizes from the same sheet, fractions as their own sheets read from the raw at a coarser step), and **no `sprite_grain`**.
- **Prove it by numbers**: `python3 tools/check-pixel-art.py adventure.json`, and `advkit.pixgrid.same_grid(new_room, anchor)` before installing each room.

The painted styles stay available when the builder asks for them: Sierra gouache rooms with pixel-art sprites (The Harvest) and a storybook painted in gouache throughout (Tilly). Their templates are in `docs/ART_GUIDE.md`.

### Gemini Prompt Formula

Every prompt is a style paragraph, the scene, and a closing. Copy them as they are and fill each `{{SLOT}}`: the slots are the only words that change between themes (ART_GUIDE → The House Style has Follow the Water's words for each slot and a second theme filled in).

**The anchor room** opens with this (attach only the pixel-size reference):
```
Pixel art game background in the style of a 1993 VGA point-and-click adventure game, drawn at a resolution of 480x270 pixels and scaled up 4 times with hard square pixels to 1920x1080: every pixel is a clearly visible 4x4 block, exactly the size of the pixel blocks in the attached picture (use the attached picture ONLY for that pixel size: do NOT copy its room, objects or colours). A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT a smooth digital painting, NOT 3D rendered, NOT photorealistic. 16:9, 1920x1080.
```

**Every other room** opens with this (attach the anchor room):
```
Pixel art game background in the style of a 1993 VGA point-and-click adventure game, the same game as the attached picture: drawn at a resolution of 480x270 pixels and scaled up with hard square pixels, every pixel a clearly visible square block exactly as fine as the blocks in the attached picture (480 blocks across the width). Finer, more detailed pixel art, like a 1993 VGA adventure. Match the attached picture's palette, outlines, dithering, light and level of detail exactly, so the two pictures sit side by side as rooms of one game: {{SETTING}}, {{PALETTE}}. Do NOT copy the attached picture's {{ANCHOR LANDMARKS}} or layout: it is a different place in the same {{WORLD}}. A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT 3D rendered, NOT photorealistic. 16:9.
```

**The scene** (your own words):
- Be EXTREMELY specific about what's visible: doors, passages, exits, objects; every exit clearly a way out.
- Place every feature by its hotspot as frame fractions ("from about 20% to 45% across, its top about 63% down"), one sentence each, never numbered.
- Name the light's source and direction ("a shaft of hazy sunlight falls through the hole in the canopy").
- End on the open floor: "open, flat {{ground}} from about 66% down to the bottom, across most of the width, clear where a person would stand".

**Closing** (every room; the anchor also repeats "Saturated colours even in the shadows: {{PALETTE}}." before "No people"):
```
Seen straight on from a little above eye height, with the floor clear and open where a person would stand. No people, no living creatures. No text, no letters, numbers or labels anywhere, no UI. Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture.
```

**Sprites, poses, portraits and item icons** open with this (attach the anchor room; a hero sheet after the model sheet attaches the model sheet and says "exactly the same {{person}} as in the attached model sheet, drawn identically and at the same size"):
```
Pixel art {{character model sheet | character sprite sheet | sprite sheet | inventory items}} for a 1993 VGA point-and-click adventure game, drawn with the same large, hard square pixels as the attached {{SETTING WORD}} room: visible blocky pixels, a limited palette, flat colour with dithered shading, crisp dark outlines, no anti-aliasing, no blur. NOT painterly, NOT smooth, NOT 3D rendered.
```
then **Subject:** (every colour and garment named), **Layout:** ("one horizontal row of N frames, evenly spaced, the same size and height in every frame, feet on the same baseline, each figure about 85% of the image height with clear blue space between figures", each frame in its own sentence), and this closing:
```
{{He | She | It}} is lit like the attached room: {{LIGHT}}. The background is a flat, pure blue (#0000FF) everywhere around the figures, from edge to edge, with no blue anywhere on {{him | her | it}}, no shadow on the ground, no floor, no scenery. No text, no letters, numbers or labels.
```

### Prompt Tips That Actually Work

- **Never number the features in a room prompt** ("1) a bunk 2) a shelf"): Gemini paints the numbers onto the wall as labels. Write each feature as its own sentence, and say: "Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture." Sprite sheets that list their frames need the same sentence.
- **If it comes back smooth or painterly, re-prompt** ("hard square pixels, every pixel a clearly visible square block exactly as fine as the blocks in the attached picture (480 blocks across the width)"); never pixelate a smooth picture in code: averaging makes mush, not pixel art.
- **A picture on a different pixel grid from the rooms is a re-prompt** (ART_GUIDE → Pixel-Art Games): its pixels would be a different size from everything around it.
- If results are too bright or friendly, add: "dark atmosphere, muted colours, unsettling"
- If the aspect ratio is wrong, repeat "16:9, 1920x1080"
- **Painted words are the AI tell skeptics find first.** Gemini fills signs, screens and labels with readable English ("CONTAINMENT BREACH - LEVEL RED" on an alien ship) or near-letters. Every prompt says "no letters, words, numbers or symbols that look like writing anywhere: screens show abstract shapes and light", and every installed picture is checked by eye at 2x on every screen, sign and label before it goes in (OCR and edge heuristics were tried on The Harvest's paintings and flagged clean rooms as often as lettered ones). A screen that must say something gets a glyph sheet attached to the prompt.
- Describe ALL doors, passages and exits explicitly: the player needs visual navigation cues
- Name one palette across all prompts for the same adventure, word for word in every prompt: one warm light, coloured shadows (teal, blue-violet), one or two small saturated accents

### Example Prompt (complete, ready to paste)

A second room of a haunted-lighthouse game, the anchor (the lamp room) attached:

```
Pixel art game background in the style of a 1993 VGA point-and-click adventure game, the same game as the attached picture: drawn at a resolution of 480x270 pixels and scaled up with hard square pixels, every pixel a clearly visible square block exactly as fine as the blocks in the attached picture (480 blocks across the width). Finer, more detailed pixel art, like a 1993 VGA adventure. Match the attached picture's palette, outlines, dithering, light and level of detail exactly, so the two pictures sit side by side as rooms of one game: a weathered granite lighthouse on the 1890s Maine coast, slate blues and sea greens, blue-violet shadows, warm amber lamplight, the red of the keeper's door as an accent. Do NOT copy the attached picture's lantern, lens or layout: it is a different place in the same lighthouse. A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT 3D rendered, NOT photorealistic. 16:9.

The keeper's quarters: a round stone room in the tower, at night in a storm. A brass telescope on a tripod points at a rain-streaked window, from about 60% to 80% across, the window from about 15% to 50% down. A roll-top desk with charts and logbooks stands against the left wall, its top about 60% down, from about 10% to 35% across, an oil lamp burning on it and lighting the room from the left. A spiral staircase goes down through a round hole in the floor at the lower right, from about 70% to 90% across and 75% to 95% down, clearly the way down. A locked medicine cabinet hangs on the wall between the desk and the window. The floor is open, worn wooden planks from about 66% down to the bottom, across the middle of the width, clear where a person would stand.

Seen straight on from a little above eye height, with the floor clear and open where a person would stand. No people, no living creatures. No text, no letters, numbers or labels anywhere, no UI. Positions are instructions for you only: do NOT write any numbers, digits, labels, arrows or captions anywhere in the picture.
```

Follow the Water's own prompts (`adventures/follow-the-water/scripts/prompts/`) are the jungle version of every template, with `pictures.json` saying what each attached.

### Rooms That Belong Together (the vent-maze recipe)

When several screens must read as one place (a maze, corridor runs, decks of a ship), follow **`docs/ART_GUIDE.md` → "Case Study: The Vent Maze"**. Every vent screen in The Harvest worked first try with it:

1. **Anchor to one approved background.** Attach it as a reference image to every prompt, and describe it literally in a style paragraph (geometry, materials, named colors, light sources, signature details).
2. **Place features by their hotspots, as frame fractions.** `x/960`, `y/720` become "from about 20% to 70% down". Do this for every object, every exit, and the clear floor where the character stands.
3. **Replace "no characters"** with "no people, no living creatures (the remains described above are part of the scenery)". Otherwise skeletons and corpses vanish.
4. **Preview the raw image against the hotspots** with `node tools/preview-hotspots.mjs <adventure.json> <view> --image new.webp`. Refit the boxes, move the character off holes and focal points, and move the lights onto painted light sources.
5. **Make interchangeable screens as numbered EDITS of one hero frame:** "Keep EVERYTHING identical … change ONLY: 1) 2) 3)", plus "anonymous, no landmarks". Never fresh prompts.
6. **Mirror right-handed variants** (`ImageOps.mirror`), and mirror their hotspots: `x → 960−x−w`.
7. **Reuse one hotspot geometry** in every generic screen.
8. **Design the layout around the frame classes you have art for**, and generate cells, maps and hints from data. Reference scripts: Follow the Water's `scripts/build_rooms.py` (every room from data, the redraws listed) and The Harvest's maze modules in `adventures/the-harvest/scripts/maze/` (one module per zone; The Harvest is paused, read it as a record).
9. **Verify** with `tools/validate-adventure.mjs`, `tools/softlock-search.mjs`, and a browser walk with screenshots.

### Image Format

- Save as `.webp` (preferred, smaller files) or `.png`
- Place in `backgrounds/` subfolder
- File name should match the `background_file` path in JSON (e.g., `backgrounds/main_room.webp`)
- Any resolution works — the engine scales to fit with `object-fit: cover`

### Editing a Painting (never install the edit itself)

To remove or add one thing in an approved background (a railing, a pod, a hatch), make a copy with that area filled solid magenta and ask the image tool to "repaint ONLY the magenta area". Image tools re-render every pixel of what they return, a little softer each time, so never install the returned picture whole: merge only the edited area back into the original with `advkit.edits` (`merge(orig, edit, magenta(mask))`: it aligns the edit on the parts that did not change, then blends in only the magenta area; `changed_near()` adds what the model drew just past it). The Harvest's `scripts/merge_bg_edit.py` is its command line, and `build_hub_screens.py`/`build_hub_cover.py` show the steps one by one. Then re-check the hotspots with `tools/preview-hotspots.mjs`.

### Checking a Painting Against Its Hotspots

Before installing a new background, draw your hotspots on it:

```bash
node tools/preview-hotspots.mjs adventures/<id>/adventure.json <view> --image path/to/new.webp --out /tmp/check.png
```

Gold boxes are objects, blue boxes are exits, green marks sprite anchors, red the character's feet. Move the boxes to what was actually painted (things never land exactly where the prompt asked), then install the image and run `--clean --ghosts` to see the character standing at sample spots on the floor.

Then **reconcile the painted facts**: list every countable or coloured thing the script, a widget or a clue relies on (buttons and their colours, balloons and their order, what sits on each shelf) as it was *painted*, and change the JSON and the lines to match, or re-prompt (ART_GUIDE → Painted Facts). Keep the list in `design.md`.

---

## 3. Sprite Sheet Creation

### When You Need Sprites

- **Player character** on backgrounds (optional — many adventures work without one)
- **Animated objects** in the world (NPCs, machines, creatures)
- Characters need: idle pose (1-2 frames), walk cycle (4 frames), and any special animations

### Style: Match the Room

Sprites must look like they belong in the room, and **every sprite matches the hero's fidelity**. Which fidelity depends on the game's art style, picked once and written at the top of `design.md` (ART_GUIDE's opening table). **The default is a pixel-art game** (Blackmarsh): the hero, every sprite, pose, portrait and icon is pixel art with the **same pixel size as the rooms**, read on the rooms' own grid (ART_GUIDE → Pixel-Art Games). Make them in the house style's order (section 2, Art Style): the hero's model sheet with the anchor room attached, then every other sheet of the hero with the model sheet attached (and a true-size reference for a pose), each sheet lit like the room ("lit like the attached room: {{LIGHT}}"); the build script reads each figure at the step that makes it its game height (ART_GUIDE → The House Style → How the build scripts read the pictures). The most common reason a sprite gets rejected is a mismatch: too painterly, or pixels finer or coarser than the room's. Only when the builder asks for painted art: a **Sierra-painted** game (The Harvest) uses VGA pixel-art sprites and icons against gouache rooms; a **storybook** game (Tilly) paints the hero, creatures, poses and icons **in the room's own gouache** (attach the room painting as the style reference, see "The Art List" in section 2). The full prompt templates, the exact prompts that shipped, and the fix-up recipes are in **`docs/ART_GUIDE.md`**. Read it before generating any sprite.

### Blue Chroma-Key Workflow

(For a painted game. In a pixel-art game the build script keys the sheet and reads each figure on its grid instead: ART_GUIDE → The House Style.)

**Step 1 — Generate on pure blue.** End every sprite/item prompt with:
```
One isolated object centered in a square frame with a generous empty margin. Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text, no other objects. Absolutely no blue tones anywhere on the object itself.
```
(The engine draws its own shadows, so painted shadows double up and break the key. If the object itself must be blue, generate on green #00FF00 and pass `--color 0,255,0`.)

**Step 2 — Key, despill, trim** with the repo tool:
```bash
convert input.webp input.png      # node-canvas may not decode WebP
node tools/process-chromakey-sprite.mjs input.png --cols 1 --padding 0 --threshold 110 --out sprites/thing.png
# --cols N for an N-frame horizontal strip. Despill is on by default: it neutralises the
# blue cast on anti-aliased edge pixels (otherwise you get a purple fringe).
```

**Step 3 — Verify on dark AND light backdrops:**
```bash
convert sprites/thing.png -background black -flatten /tmp/dark.png
convert sprites/thing.png -background white -flatten /tmp/light.png
```
Look for fringe, holes keyed through the object, stray specks, and enclosed gaps (an eyelet, between rope loops) that stayed blue.

**Step 4 — Size and place** (details in `docs/ART_GUIDE.md`):
- `scale = desired_screen_height / frame_height`. The viewport is 960×540; the player figure is about 97px tall on screen. Hand-held pickups are 15–35px.
- Sprite `position` is the **bottom-center** in 960×720 space (plain hotspots use top-left). Rest it on a surface that matches the object's description.
- Inventory icon: 326×273 transparent PNG, object fitted into 240×230 and centered. Crafted items get their own combined icon.
- Screenshot it in the running game (`?dev`) next to the character before you call it done.

### Build Scripts: Let Code Line Up the Art

Gemini never hands back a sprite that drops straight into a room: every sheet is a different size, frames drift, and things you didn't ask for come along. Don't fix pictures by hand. **Write a small Python script per kind of art that turns the raw picture into the game's sprite, every time, the same way.** Blackmarsh (`adventures/blackmarsh/scripts/`) is the full worked example of the scripts; build yours on the shared kit below instead of copying its helpers.

**Line up a Gemini edit with a scale per axis.** An edit of a painting crop can come back a few percent wider than tall (three of Blackmarsh's four bunk poses, Dec 2026: one scale for both axes left a 5-6 px error and the cut failed); fit x and y scales separately (still no rotation or shear) and the error drops under 1 px (`adventures/blackmarsh/scripts/build_bed_poses.py` `fit()`).

**Cutting a figure out of an edit: grow to the end, and say what he is not made of.** Taking a pose out of a painting edit by "what changed" starts from a strong core (the jumpsuit) and grows out; a fixed number of growth steps stops short of the head (Blackmarsh's bunk poses lost the top of Gus's head in a V, Dec 2026), so grow geodesically to the end (`scipy.ndimage.binary_propagation` over the changed cells). Then rule out what can't be him: a scenery edge the edit moved by one cell (compare against the 3x3 room cells around), colours he doesn't have (green wall and floor light), and mid grey below his hair. Use one cut for every pose of a move, or each pose brings different scraps and they flicker.

**A cut that leaves his head off is caught only by checking the head, in the frames the player sees.** Blackmarsh's bunk poses (Dec 7 2026) shipped with the top and back of Gus's head shaved off: the cut was limited to a box 16 cells above and 4 beside the changed cells, so hair outside it never came; its "no green" test removed his dark outline wherever the green wall tinted it; and his grey hair was as bright as the wall behind, so the "what changed" test missed it. Every frozen-pose screenshot looked fine at a glance, because a missing hair line reads as a flat haircut at 1x. The fix: grow far (30 cells up, 12 beside), keep green only when it is his outline, then take back every outline, grey hair and skin cell in a box round the topmost skin piece (his face) and fail the build if one is still left off (`head_back()`, `STRICT_HEAD`). The check that catches it: record the real sequence in the browser at real speed (CDP screencast, about 60 frames a second) while logging, every animation frame, which sprite the engine drew, where and with what filter; then compare each frame's figure to that sprite, the top quarter (his head) on its own (`adventures/blackmarsh/scripts/playthrough/bunk_frames.cjs` + `bunk_frames.py`: a contact sheet per sequence, flagged frames framed red, exit 1; `--self-test` cuts the top fifth off every pose and must be flagged). Look at the pose PNGs at 4x on a dark and a light backdrop too: a shaved head is obvious there. The same recording found a second fault no still could: one frame with no Gus at all as he stood up out of the last pose while talking, because his talk sheet hadn't been painted in 19 seconds and came back undecoded; the engine now keeps his sheets painted while a pose stands in for him (`client/src/heroSheets.ts`).

**A hiding pose says how he gets out of it.** Lying, crouching or sitting poses (`start_hiding` `object`) get `exit_steps` (ADVENTURE_SCHEMA → Getting into and out of a hiding pose), or a click to walk pops him straight into a stride. Derive them from the same declared list as the scripted get-up, so a click mid-way goes on from where he is. The way in is `start_hiding`'s `steps` and `then` (`advkit.adventure.lie_down`), not a nest of `start_hiding` + `delay_then` + `is_hiding` checks timed in hand-counted seconds.

**The generator never holds a number an art script measured.** Every sheet a script builds is saved with `advkit.sprites.save_sheet(cells, out, frame_rate=, scale=, anchor=)`, which writes the PNG and its sidecar (`sprites/<name>.json`: frame size, columns, rows, frame rate, scale, the anchor in game units), and the generator builds the sprite block from that sidecar with `advkit.adventure.sheet("sprites/<name>.png")` (`at=True` also returns the object's position from the anchor). Never copy a size, column count or anchor off a script's printout: Tilly's older sheets were literals (`art("tilly_tug", 340, 561, 18, ...)`), and a sheet rebuilt with one more frame plays every frame sliced while the game looks almost right. The validator errors when a sheet's picture isn't its declared frames (object sprites, sprite sets, talking sheets, cutscene sprites) and warns when a sprite block disagrees with its sidecar.

**For a big adventure, read ADVENTURE_BUILDER.md → "Building a Big Adventure From Scripts" first.** It covers when to switch from hand-written JSON to a generator, declaring each object once with advkit, tagging sounds where the line is written, the art scripts, `make.py` (`all`, `art`, `audio`, `adventure`, `check --strict`, `prove`, `play`), the playthrough route and tour, proving the game in milestones from `setting.dev_skip`, the puzzle graph, packaging with `--with-sources`, a half-generated adventure as the road not to take, and a checklist.

**Growing an adventure that started as hand-written JSON: one module per room** (the retired Harvest's first floor went this way, `adventures/the-harvest/scripts/first_floor/`; start generated instead): each room is a Python module that declares its view, objects and hints with advkit (`stasis_hold.py`, `morgue.py` ...), `game.py` declares the whole-game parts (setting, character, flags, phases), `shared.py` the things several rooms share (patrols, events, widgets) and `_kit.py` the deck's constants (`PAINTED` scale for cut-outs, `LIT_BY_ITSELF`, `SOFT_STEPS`, lighting). `scripts/build_first_floor.py` merges them into adventure.json **by id** (`place()`: replace an entry with the same id in place, append new ones, leave everything else alone), so the hand-owned rest of the file keeps working while rooms move over one by one; `--check` exits 1 when adventure.json differs from the declarations, and `make.py idempotence` proves a rebuild changes nothing. Move a room by declaring it, running `--check` until it reports no difference, then deleting the hand edits.

**Use `tools/advkit`, don't re-invent the helpers.** It is a small, tested Python package (`tools/advkit/README.md`) made from Blackmarsh's and Tilly's scripts:
- `advkit.adventure`: the JSON helpers (`M`, `SF`, `SHOW`, `DELAY`, `IF`, `DIE`, `DLG`, `CH`, `F`, `HAS`, `I`, `obj`, `item`, `combo`, `H`, `pose`, `sprite`), `same_as` (one dialogue on Hand and Talk), `M(text, sfx=, voice=)` cue tags, `Cues` (sounds on the moments that make them, in one table; it fails when a cue matches nothing), `patch` (a search-and-change that fails when it stops matching) and `write_json` (the canonical format: indent 2, real UTF-8, `[x, y]` on one line).
- `advkit.keying` (soft chroma keys with despill for painterly sheets: `screen_key`, `key_file`, `drop_specks`), `advkit.edits` (mask edits merged back, above) and `advkit.wiring` (a death's own sound and a floor's footsteps, declared by the generator): lifted from The Harvest's art and sound scripts, which now call them.
- `advkit.sprites`: the pipeline below as functions with parameters (`keyed`, `soft_key`, `drop_ground_line`, `strip_thin`, `split_touching`, `frames`, `shrink`, `scale_to`, `cells`, `align`, `place_at`, `loop`, `grid`, `palette`, `pixelate`, `snap_to_grid`, `behind`, `lattice`, `merge_edit`, `changed_only`, `decal`: a flat thing (scratches, a rug, a puddle) laid on the floor in the room's perspective from four floor points, so it lies flat the first time).
- `advkit.pixgrid`: pixel-art games read every picture on its own grid (`grid_of`, `sample`, `cells`, `read`, `fit`, `upscale`), never averaged; `tools/check-pixel-art.py` proves the result.
- `advkit.floors`: floor masks made by script (`floor_mask_from_painting`) or painted, `walk_area` floors traced from them (`walk_area_from_mask`), and `check_floor`.
- `advkit.voice`: install takes, attach by exact text, `talk()` lines that wait for each other (`chain_all(adventure)`: the same over a whole generated file whose talks are plain lists, Blackmarsh's way), `report()`; `stamp_speakers(adventure, cues, names)` names every recorded line's speaker from the voice it was recorded in.
- Say it in the schema, not in a post-pass (Blackmarsh, Dec 2026: ~400 lines of guessing passes went): who speaks and their face is `message.speaker` + `setting.speakers` (a night face is a `variants` entry), never a portrait copied onto each line or guessed from quotation marks; an ending that remembers choices is one `game_over` with `epilogue` parts, not a tree of cards (voice it piece by piece with `voice_parts: true`: a take for the reason and one per part, never a joined take per variant); a part that goes with another (a body with a face, an open slot with its tray) is `visible_with`/`visible_when`, not show/hide pairs inserted everywhere; and `character.talk_facing: "side"` keeps his back from the player when he talks after walking up to something.
- `advkit.sfx`, `advkit.chiptune`: `tools/sfx.py` and `tools/chiptune.py`.

```python
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))   # in adventures/<id>/scripts/
from advkit.adventure import *
from advkit import sprites as S
rgb, fg = S.keyed("sprites/raw/hero_walk_raw.webp")
walk = S.scale_to(S.frames(rgb, S.drop_ground_line(fg), row_height=200, fill_holes=True), 96)
cells, W, H = S.cells(walk, anchor="head")
apply = S.palette(cells, 32)                      # one palette for the whole hero
S.save(S.loop([apply(c) for c in cells], range(len(cells))), "sprites/hero_walk.png")
```
If the kit lacks something you need, add it there with a test (`python3 -m pytest tools/advkit`) rather than in your adventure.

**The ground rules for these scripts**
- **Raw in, game art out.** Save each picture exactly as it arrived under `raw/` (`backgrounds/raw/`, `sprites/raw/`, `backgrounds/edits/`, `audio/source/`) and never write to it. The script writes the finished files. Re-running it is always safe, so you can change a number and rebuild everything.
- **One script per kind**, each printing the fields the JSON needs (frame size, columns, position, scale):
  - `build_backgrounds.py` turns the rooms into the game's look. It applies `MERGES` (take only a box from a mask edit) and `ERASE` (paint out something an animated sprite will replace).
  - `build_state_sprites.py` cuts the after-state of each mask edit into a sprite. With `CHANGED_ONLY` it keeps only the pixels that changed.
  - `build_<hero>.py` builds the hero's sheets and poses.
  - `build_people.py` and `build_props.py` handle the other characters and the things that move.
  - `make_audio.py` builds the room beds and effects.
- **The adventure's JSON is generated too.** For anything bigger than one room, write `scripts/build_adventure.py` with the `advkit.adventure` helpers (`M(text)`, `SF(flag)`, `SHOW(obj)`, `DELAY(s, effects)`, `write_json`), and treat that script as the source of truth. Keep it in the repo from day one, never in a scratch folder.
  - **Declare at the object; don't patch by search.** Give `obj()` and `I()` parameters (`pose=`, `walk_to=`, `sprite=`, `same_as=`), so each object's whole definition lives in one place. The trap: Blackmarsh's later art rounds changed interactions written earlier by searching for them (`it["when"][0] == ST("toilet", "dry")`, "the first message effect"). Reword a line or reorder a condition and the patch silently stops applying, and nothing fails. If you must patch, assert that every patch matched at least once.
  - **Layout edits flow back into the generator.** The visual editor refuses to save into an adventure that has `scripts/build_adventure.py` (or `metadata.generated_by`), because the next build would wipe the edit. Draw the floor or move a hotspot in the editor, press **Copy JSON**, and paste the points into the generator.
- **One command rebuilds and proves it all.** Add `scripts/make.py` (steps `art`, `audio`, `adventure`, `check`, `prove`, `play`), `scripts/README.md` (what each script reads and writes, in order) and `requirements.txt`. Blackmarsh's are the model: `python3 adventures/blackmarsh/scripts/make.py all`.
- **Ship the design in the package.** `design.md` is the whole design (story, characters, rooms, the chain, items, deaths, proof, status), never only a link to a doc. Add `puzzle-graph.md` (`node tools/puzzle-graph.mjs adventure.json --out puzzle-graph.md`: the main chain as a Mermaid chart) and `walkthrough.md` (generated from the playthrough route).

**What every sheet goes through** (`advkit.sprites`: `keyed()`, `frames()`, `shrink()`, `cells()`, `palette()`)
1. **Key the blue.** A pixel is background when `b > 140 and b - r > 90 and b - g > 90`.
2. **Split the frames** by connected pieces, sorted into rows, then left to right.
   - Figures that touch: cut at the emptiest column near each even split.
   - Loose bits that belong to a frame (a smoke puff, a thread, a second hacksaw blade): group them with a dilated mask, or add the small pieces that sit inside a frame's width.
3. **Drop what Gemini added.**
   - A ground line: only full-width rows near the bottom. Checking the whole height also catches the fence bar behind the man and cuts him in half.
   - A prop he leans on: the first run of columns at leg height.
   - The thin boxes it draws round icons: big, mostly empty pieces.
   - Something you said not to draw that touches the top edge (a shower head).
   - A mesh square under an object: a morphological opening removes thin wires and keeps the solid object.
4. **Scale to one size measured in the game, on the sheet's own pixel grid.** Gemini draws every sheet at its own scale, so measure each sheet: the median frame height maps to a target height (the hero 120 game pixels, a man sitting behind a table 40 to 42 from crown to table edge, a pole 7 pixels wide). Gemini's pixel art is already pixel art on its own grid, so never average it down (BOX, LANCZOS): find the grid, fitting its phase on the whole sheet at the step you need, and read each game pixel at a cell's centre (Blackmarsh's `scripts/pixgrid.py`: `grid_of(sheet, 1 / k)`, then `cells(frame, grid, offset_in_sheet)`). Averaging onto a grid that doesn't line up is exactly what made Blackmarsh blurry the first time.
5. **Line the frames up** on what must stay still:
   - a standing figure on its head (top fifth), with its feet on the bottom row;
   - a camera on its pole;
   - a sheet where Gemini kept everything in place: fixed equal cells.
   - Size the cell from the line-up point out to the widest pose on **each** side (`half = max(left, right)`, the cell `2 * half` wide), never `left + right` centred on the point: Blackmarsh's guard raising his baton and the cook lifting his ladle lost an arm that way, and the owner saw it. `tools/check-pixel-art.py` warns about any frame whose figure runs off a top, left or right edge in fill colours; a sprite that touches on purpose (a patch of the painting, a bust, something at the screen's edge) lists those edges in `sprite.edge_ok`.
6. **Keep the sheet's own colours** (no palette cut: the cells are already flat pixel-art colours), and repaint any blue-tinted fringe dark. Only a sprite that must melt into painted scenery (a face in a door slit) takes the room's colours.
7. **Loops are columns.** Bake an idle or a smoking loop as a sequence of columns (`[0, 0, 0, 1, 1, 2, 2, 0, 3]`) at 1.5 to 2 fps, so held frames cost nothing.

**Pixel-art adventures: one grid for everything.** Blackmarsh's rooms are 480×270 game pixels (read on the paintings' own grid) drawn 4× at 1920×1080. Every sprite is built in game pixels and drawn at `scale: 2.0`, so one sprite pixel is one room pixel. Cut state sprites on whole game pixels, read on the room's own grid, and paste props onto them on the same grid. No `depth_scale` in a pixel-art room.

**Making a sprite belong in the painting**
- **Behind painted scenery:** a man outside a chain-link gate. Paste him in, then copy the painting's own frame and rail pixels back over him and draw the chain-link lattice across him (`gate_structure()` in `build_props.py`). No mask edit needed.
- **Behind a table or counter:** cut the sprite where the painted edge is. A diner keeps only what is above the table Gemini drew. A cook at the serving line is drawn full height, then cut at the painted counter top so the room hides his legs.
- **An animated version of something painted** (a camera that turns): paint the original out on the game grid (`ERASE`: refill each row from the flat sky beside it), then put the sprite on the painted pole.
  - Make it follow a cycle with `sync_cycle`: one column per second of the cycle, so it faces you exactly while the cycle says "watching".
- **A face-on sprite in a painted opening seen at an angle** (a fan on a side wall): squash it into the opening's box and mask it with an ellipse.
- **A prop on an existing state sprite** (a tray on the open food slot): composite it into that sprite instead of adding an object.
- **Poses** (kneeling, crawling, hooking the sock): use a hidden `pass_through` sprite object, `walk_to` first so he walks there, and play it with one `play_pose` effect (`{"type": "play_pose", "object": "<pose>", "seconds": 3, "then": [...]}`; see The Showcase Recipe). Blackmarsh's older `pose()` helper writes the same thing as `start_hiding` + `show_object` + `delay_then`; new code uses `play_pose` (advkit: `play_pose(obj, seconds, then=[...])`). A pose the player leaves when they choose (lying in bed, sitting): `{"type": "start_hiding", "object": "<pose>", "at": {x, y, facing}}` shows it until he walks or does something physical, then he stands up at `at`. Never script your own get-up for that. If another sprite anchors lower and covers the pose, give the pose `layer: "front"`. **One hero at a time:** when the hero has several poses, every pose names its sprite as the hiding pose (`start_hiding.object`), so the engine puts away the pose shown before it (Blackmarsh showed Gus twice, lying on the bunk and kneeling at the bowl, until it did): `pose(obj, s, one_hero=True)` or `hero_pose(obj)` in advkit, and `assert not bare_poses(adventure, "<hero>_")` in the generator.

**Re-prompt, don't repair.** When the picture itself is wrong, ask Gemini again with a fixed prompt and keep the code for alignment and keying. Examples of a wrong picture: a painted background instead of blue, the figure cut off at the thighs, its own doorway or counter, numbers painted on the wall, the wrong object. What happened on Blackmarsh, and the answer each time:

| What came back | What to do |
| --- | --- |
| Gemini wrote the prompt's "1) 2) 3)" on the wall | Re-prompt with features as plain sentences, plus: do NOT draw any numbers, digits, labels or captions |
| A figure on a blue-grey kitchen background | Re-prompt: "Background: one solid, flat, pure blue (#0000FF) from edge to edge behind both rows and every frame" |
| A guard cut off at the thighs, leaning on a doorway it drew | Re-prompt: "each drawn as a full figure from the top of the head to the feet… Draw ONLY the people: no counter, no doorway, no table, no wall, no floor" |
| Facing the wrong way | Mirror it in the script |
| An extra frame (a third radio) | Use it if it fits (the cleaned radio) or skip it (`None` in the names list) |
| A side-view walk whose near leg is always in front (it never swings back behind him) | Asked for a whole sheet, Gemini repeats one stride, even with a stick-leg guide; recolouring the far leg does not hide it. Keep its good frames and ask for the missing ones as EDITS: a picture with the good frames drawn and empty slots holding stick legs (light = near leg, dark = far leg), then small follow-up edits for anything it drops (feet). Blackmarsh's `ref_walk_swap.png`, `ref_walk_fix_feet.png`, `ref_walk_pass2.png` |
| A side walk where one leg always leads (the near, lit leg in front on both strides, or the same pass after both) | Gemini draws only the near-leg half of a side walk. Draw that half once and make the far-leg half in code with `walk_legs.swap_legs` (copy `adventures/<any>/scripts/walk_legs.py`): stride 2 is stride 1 (drawn with the near arm forward) with the legs' colours traded, pass 2 is pass 1 with the shins traded. Check it on a contact sheet of the side row at 4x: on frame 0 the lit leg is in front, on frame 2 the lit leg is behind; in the passes the standing shin alternates lit, shaded. Watch for the trade touching anything but legs (a hand, boots taking cloth colours: give `cloth` a tight colour test and `legs_from` the crotch), a made frame lighter or darker than the row (`donor=` the drawn frame of the same pose), and a sheet whose legs are lit alike (`paint_leg` from the one frame that shows the far leg's colours). For a game with drawn sizes, run the swap on each size's read. |
| A figure with the right pose but the wrong proportions (a big head, short legs: he looks short in game) | Re-prompt with a true-size guide: the model figure at full height, with lines at the top of the head, the chin and the soles, and "every figure touches these lines" (`sprites/raw/ref_walk_true_size.png`) |
| Gus lying flat across a slanted bunk | Ask for an edit of a true-size crop of the painted bunk ("add ONLY him… keep everything else identical"), then cut out only what changed (`build_lie_bunk.py`) |
| The wrong object (a spoon for a bent spork) | Use it as a stand-in, and list a redo as optional in the runbook |

**Check every piece in the running game**, in the state where it appears. Set the flags and the view with `window.__engine.runEffects([...])` in Playwright. Then screenshot the room:
- hide the verb badge (`[data-nudge-calls]{display:none}`) when it covers the top of the picture;
- zoom into crops;
- look at the frames enlarged on a red backdrop, where fringes and stray pixels show.

Pictures can come back fine and still fail in the room. Seen on Blackmarsh: a pose hidden behind another sprite, a camera that never turned, drops that read as dirt on the wall.

**Running the runbook.** Keep one doc with the whole art list as numbered steps:
- **Each step is complete and inline**: the pictures to attach are uploaded and embedded in order, one copy-ready prompt, and what to do with the result.
- **The human sends results in batches.** For each batch: read every picture, check it against its step's prompt, build, place, screenshot, commit.
- **Then edit the doc:** delete the finished steps, embed any new result into the later steps that attach it, and update the intro line and the checklist. If a picture failed, rewrite that step's prompt in place (Step 37 became 37b) and keep its attachments.
- **Report per batch** what went in, what was fixed in code, and what needs re-prompting.

### Sprite Sheet Layout

Frames are laid out in a grid: columns = frames per animation, rows = directions.

```
┌─────┬─────┬─────┬─────┐
│ F0  │ F1  │ F2  │ F3  │  Row 0: direction[0] (e.g., "right")
├─────┼─────┼─────┼─────┤
│ F0  │ F1  │ F2  │ F3  │  Row 1: direction[1] (e.g., "down")
└─────┴─────┴─────┴─────┘
  columns: 4, rows: 2
```

**Rules:**
- Every frame in the sheet must be the SAME pixel dimensions (`frame_width` × `frame_height`)
- All sprite_sets for one character must share the same frame_width/frame_height
- Left-facing is handled via CSS `scaleX(-1)` flip — only generate right-facing frames
- Static sprites (idle poses) use `frame_rate: 0`
- For subtle idle animation, use a few frames at a low rate (The Harvest's idle is 12 frames at 2fps, mostly the base pose with a breath and a glance; see `docs/ART_GUIDE.md` → "Idle animations for the player character")

### Idle Breathing Animation Trick

Create a 2-frame breathing animation from a single static frame without generating new art:

```bash
# Frame 1: original
cp character_frame.png frame1.png

# Frame 2: shift character up by 3px (subtle breathing rise)
convert character_frame.png -gravity south -chop 0x3 -gravity north -splice 0x3 frame2.png

# Combine into sprite sheet (2 columns × N rows)
node tools/splice-sprites.mjs frame1.png frame2.png --cols 2 --output character_idle.png
```

This creates barely perceptible vertical oscillation at 1fps — enough to feel alive without looking twitchy. For a better result (head and shoulders lift, torso stretches, original pixels kept), see `adventures/the-harvest/scripts/build_player_idle.py`.

### Splicing Separate Frames Into a Sheet

```bash
# Combine frames into a single sprite sheet PNG
node tools/splice-sprites.mjs frame1.png frame2.png frame3.png frame4.png \
  --cols 4 --output walk_cycle.png

# For multi-row sheets (multiple directions), generate each row separately
# then stack with ImageMagick:
convert right_row.png down_row.png -append full_sheet.png
```

### Character Config in JSON

```json
"character": {
  "sprite_sets": {
    "idle": {
      "file": "sprites/character_idle.png",
      "columns": 12,
      "rows": 2,
      "frame_rate": 2,
      "directions": ["right", "down"]
    },
    "walk": {
      "file": "sprites/character_walk.png",
      "columns": 4,
      "rows": 2,
      "frame_rate": 6,
      "directions": ["right", "down"]
    },
    "standup": {
      "file": "sprites/character_standup.png",
      "columns": 4,
      "rows": 1,
      "frame_rate": 3,
      "directions": ["right"],
      "loop": false
    }
  },
  "frame_width": 300,
  "frame_height": 410,
  "scale": 0.35,
  "shadow": {
    "width": 60,
    "height": 12,
    "opacity": 0.85,
    "offset_y": 2
  }
}
```

(These were the retired Harvest's values. Something worn is not another set: it is a `wearable` on the item that follows a point in each set's `anchors` (the Marguerite's lamp on her `chest`), so one picture covers idle, walk and talk.)

**A set drawn another way in its frame** (a prone swim, a crouch, a crawl) gives its own `hitbox` (`{x, y, width, height}` in its frame pixels, or one per direction) and `shadow` (or `false`): the self-click, a clickable hero, the portrait's keep-off box and the stand-spot lint then use the body, not a standing figure's box, and a click beside the body reaches what is behind him (ADVENTURE_SCHEMA → A click box and shadow per movement mode).

**Sprite set names that mean something:** if a set is named exactly `standup`, the game plays it once (`"loop": false` holds the last frame) during the opening fade-in and then switches to the set named `idle`. Name them that way if you want the intro stand-up; any other names are free.

**Character shadow** renders as a radial-gradient ellipse beneath the sprite's feet. All fields optional — defaults: width = 60% of render width, height = 6px, opacity = 0.6, color = `rgba(0,0,0,0.5)`.

### Per-View Character Placement

Each view that shows the character needs a `character` block:

```json
{
  "id": "main_room",
  "background_file": "backgrounds/main_room.webp",
  "objects": ["door", "desk"],
  "character": {
    "x": 480,
    "y": 550,
    "facing": "right",
    "sprite_set": "idle",
    "frame": 0
  }
}
```

- Position is in **960×720 coordinate space** (see Coordinate System below)
- `x, y` = character's **bottom-center anchor point** (feet position)
- `facing`: `"down"`, `"left"`, `"right"`, or `"up"`
- Views without a `character` block (like closeup sub-views) show no sprite

---

### Walkable Floors (optional, recommended for main rooms)

To let the player walk in a view, add `"walk_area": { "floor": [[x, y], ...] }` (960x720 space, points in order around the floor; `blocked` outlines for furniture; optional `depth_scale`). The floor is **only open, painted floor**: the character is always drawn over the background, so any spot behind furniture, pipes, pods or a hatch lip makes him look like he is standing on it. Leave furniture out entirely (walk him around it), let doors sit off the floor (a click walks him to the nearest floor point).

**Make floors from a mask; never eyeball one** (Blackmarsh's first floors were too generous and the owner had to draw the cell's himself). Every walking room gets a floor mask, `backgrounds/floor_masks/<view>.png`: the painting with its open floor pure magenta. You make it, with no owner step, in a `scripts/build_floors.py` (Blackmarsh's is the worked example; ART_GUIDE → Floor Masks has the method):

1. **Mask:** `advkit.floors.floor_mask_from_painting(painting, seeds, grid=..., exclude=[...], include=[...], out=mask_png)` flood-fills the floor from a seed on every differently lit patch of it (pixel art: `grid=` reads it on its own pixel grid, so dithering reads as one colour and outlines stop it). Look at the mask once (`preview-hotspots --clean --mask <png>`), and `exclude` what colour can't tell: furniture of the floor's colour **from its top down to its base** (that cuts the floor behind it too), walls of the floor's colour along their foot; `include` floor-level things he may stand on (a drain, a puddle). A night or dark copy of a room reuses the day mask (`save_floor_mask`). Only if the fill can't find the floor at all (a floor painted in the walls' colours with no edge between them), add a runbook step for the owner: the room painting attached, "Paint every bit of open floor where a person could stand pure magenta (#FF00FF). Change nothing else." The file is the same.
2. **Floor:** `advkit.floors.walk_area_from_mask(mask, inset=(x, 14))` gives `floor` and `blocked` islands, at least `inset` units inside the mask everywhere: 14 front and back, and sideways about half the hero's stance at his scale (Gus at 2x: 40, so his sandals never stand on a wall). Write the floors into a sidecar (`scripts/floors.json`) that the generator reads; add `depth_scale` in the generator for a painterly game, never in a pixel-art one.
3. **Prove it** (required for every walking room before a first look):

```bash
node tools/preview-hotspots.mjs adventure.json <view> --check --mask backgrounds/floor_masks/<view>.png --clean --ghosts --out /tmp/<view>_floor.png
```

It exits 1 and lists every spot where the floor is not 10 units inside the mask, and every stand point the game needs (the start spot, each `walk_to`, each `set_view` "at" into the view) that is off the floor. A floor that loses a `walk_to` means the mask or the exclude list is too strict: fix those, never the polygon. It prints LOOK notes where the floor reaches under a big object's base, and draws his sprite at sample spots: open the picture and check every figure stands on open floor, never behind furniture. `--floors scripts/floors.json` checks a sidecar floor before the generator has read it. Then run `node tools/arrival-spots.mjs adventure.json --write` so he arrives by the door he came through, and `node tools/validate-adventure.mjs` (it warns about any object he can't reach). Without a mask (a quick test room), pick the points from `node tools/preview-hotspots.mjs adventure.json <view> --grid` or draw them in the editor's **Floor** tab, which shows the player under the mouse, red when off the floor. Close-ups stay without a character and without a floor. Reference: `docs/ADVENTURE_SCHEMA.md` → Walkable Areas.

**Small details get a look range** (owner, Dec 2026: "occasionally I'll find one that doesn't really make sense to look at from a distance"). In a walking room, a Look on small print, a label, a code, a tiny item on a shelf or a face behind glass should not read it out from across the room. Give each such object `"look_range": 140` (about 100–160; game units from his feet to its stand point, depth taken into account): a Look from farther away walks him in until he can see it, then the line plays. Big and far things (a window, the sky, a whole machine, a far wall) stay lookable from anywhere: leave them unranged, or write `"look_range": false` when a view or the setting gives a default. Don't fake it with a flag and a "too far to read" line: that's what The Harvest's cataloguer did before the engine could, and it only makes sense there because the readable spot is across a pit. Write the look line for close up ("The tag's etched with..."), since he'll be close when it plays. The validator's look-range lint lists what's left once you start.

**People are talked to face to face, and a lying hero answers where he lies.** `talk_range` (object, view or `setting`, like `look_range`: Blackmarsh uses 60) walks him up to a person before a Talk. While he is hiding in a pose (lying in a bunk), an interaction marked `"in_place": true` (first, with `is_hiding` in its `when`) runs where he lies instead of getting him up: the blanket's or the bunk's own prompt. A walk-out that starts from wherever he stands (a guard's call, a door) is a `traverse` with `from_here: true`: he walks to the route's start, and not at all if he is already there.

### Walking: the standard method (Gus, Blackmarsh)

The owner's verdict on Blackmarsh's Gus: each footstep lands with a foot, and the pace suits the room. Use this method for every walking hero. Gus's builder is `adventures/blackmarsh/scripts/build_gus.py`; his wiring is `build_adventure.py`'s `character` block and `steps()`; his sounds come from `make_audio.py`'s `steps()`.

This is the one reference for walking heroes; Blackmarsh's Gus is the model. Tilly was moved onto it in Dec 2026 (below, "A painted hero on the same method"), and so was The Harvest's pilot (below, "A second painted hero").

**1. Decide the size first.** He stands **120 game pixels tall in a 270-pixel-high picture (about 44%)**. In 960x540 screen pixels that is about 240 px. Every frame of every sheet is scaled to that one height (`TARGET`), measured on the standing figure, never per frame. Pixel art is drawn at a whole-number scale (`scale: 2.0`, one sheet pixel per game pixel). Painted art may use any scale. Rooms without perspective have no `depth_scale`.

**2. Draw a real six-frame side cycle.** Six frames for one full cycle, two foot plants, on frame 0 and frame 3 (`columns/2`, where the footsteps play):

| Frame | Pose |
|---|---|
| 0 | Stride, near leg in front (a foot plant) |
| 1 | Settle onto the near leg |
| 2 | Pass: on the near leg, the far leg swinging forward |
| 3 | Stride, far leg in front, near leg behind (a foot plant) |
| 4 | Settle onto the far leg |
| 5 | Pass: on the far leg, the near leg swinging forward |

**Why, and the cheaper fix (Halfmoon Ledge, Dec 16 2026):** in a side view Gemini always draws the leg in front as the near, lit leg on top, whatever the prompt says. Naming legs "left" and "right" never helps, and an edit asking for the far leg forward comes back the same. So stop asking for it. Make **one** sheet call for the half it can draw (near-leg stride, pass, the same stride with the near arm forward, pass), name the legs by depth and shade, never left or right, and attach two pictures: an identity sheet of the hero standing (no strides) and a pose guide of four mannequins, near limbs orange and far limbs purple (`adventures/halfmoon-ledge/scripts/make_walk_pose_guide.py`). Make the far-leg-forward frames **in code**: `swap_legs()` in Halfmoon's `build_sprites.py` finds the line between the legs and trades their tone levels, so the back leg turns lit and the front one shaded. One picture, $0.067, and both legs swing (`tools/playthrough/footsteps.cjs`: 45 of 45 steps on a plant frame). Four columns (stride, pass, stride, pass) are enough in pixel art; the six-frame cycle below is the step up.

The method is now one module, `walk_legs.py`, in each game's `scripts/` (Dec 18 2026; the Marguerite, As Big as It Looks, the Millpond, Follow the Water, Wren and The Harvest use it): `swap_legs(cell, 'contact' | 'pass', cloth=..., near=None | fn | 'auto', donor=None, by_colour=False | 'above_gap', legs_from, boots_from, feet_cloth)` and `paint_leg()`; its docstring lists the options. Follow the Water's copy (Dec 20 2026) adds `swap_arms(cell, skin)` (the made far-leg stride swings the near arm forward, opposite the leading leg), `far_pass(cell, donor, cloth)` (the second pass stands on the far leg) and `mirror_legs(cell)` (the other foot's step toward or away from us); copy them when a hero's drawn strides share one arm swing or a front/back row draws one step. Suggested follow-up (not done: shared tools were out of scope here): move it into `tools/advkit/walk.py` with tests and import it, so the six copies become one.

Gemini will not draw a whole sheet with the far leg in front: it took four tries. So make the cycle from **edits**. Take a sheet of the frames that came out right, add empty slots that hold stick-figure legs in the missing poses (`sprites/raw/ref_walk_swap.png`, `ref_walk_pass2.png`), and ask it to draw the figure over the sticks. Then add the missing feet with a second small edit (`ref_walk_fix_feet.png`). Always attach a true-size guide (`ref_walk_true_size.png`: head, chin and sole lines at the model's proportions). Without it the walk came back with a head 25% of his height (the model's is 21%).

Pick each frame with `one(path, index)`, read it on its own pixel grid, and scale it to `TARGET`. `tone_like()` matches a stray frame's colours to the others. `place()` puts each frame in one W x H cell with the **feet on the bottom row and the head still**. The front and back rows can have five frames, spread over six steps by `steps(frames, 6)`. Layout: `gus_walk.png`, 6 columns x 3 rows (right, down, up; left is mirrored), frame 80 x 124.

**3. Set the numbers.**

```json
"character": {
  "sprite_sets": {
    "walk": { "file": "sprites/gus_walk.png", "columns": 6, "rows": 3, "frame_rate": 6.5, "directions": ["right", "down", "up"] }
  },
  "frame_width": 80, "frame_height": 124, "scale": 2.0, "walk_speed": 130,
  "footsteps": { "sounds": ["audio/steps/sandal_1.mp3", "audio/steps/sandal_2.mp3", "audio/steps/sandal_3.mp3", "audio/steps/sandal_4.mp3"], "volume": 0.5 }
}
```

- **`walk_motion`** stays at its default, `"paced"`. The frames, the movement and the footsteps then run on one clock. He slows a little as each foot plants and speeds up mid-stride (`walk_pulse` 0.6, also the default).
- **Footsteps play when a foot lands.** A step plays on frame 0 and frame `columns/2`, so twice per cycle, on the two strides. The sound is tied to the frames: lower `frame_rate` and the steps slow with the legs. Never set a separate step `interval`.
- **Distance per footfall** = `walk_speed × (columns / 2) / frame_rate`. For Gus that is 130 × 3 / 6.5 = **60 units, about a quarter of his on-screen height**. That is what looks right: at `frame_rate` 8 (49 units a step) his feet moved too much for the ground covered (owner).
- **Tuning order:** set `walk_speed` for the room first, then lower `frame_rate` until the feet stop looking busy. Gus at 130 crosses the cell's floor (about 400 units wide) in about 3 seconds.

**4. Footstep sounds.** First take a surface from the shared library: `advkit.footsteps.use_surface(SCN, surface)` (recorded steps on fifteen surfaces, `tools/sounds/footsteps/index.json`; Sound and Voices). The rest of this step is how the older games made theirs. Make four clips per surface, slightly different, with `sfx.footstep(surface, i, weight=1.25)` (heavier for a big man). Surfaces (`sfx.SURFACES`): `concrete`, `tile`, `brick`, `wood`, `grating`, `plate`, and a booted walker's outdoor `leaf`, `gravel`, `sand`, `stone` (`sfx.BOOT_SURFACES`, Follow the Water's); `sfx.recorded_steps(path)` cuts a recording into single steps. Re-level each short clip by measurement after saving (`advkit.audio.relevel(path, -24)`: a one-pass loudnorm misses short clips by several dB). Master them at -24 LUFS (`sfx.save_short`) and play them at `volume: 0.5`, so they sit under the voices and the music. The player varies each step's pitch and volume a little and never repeats the same clip twice in a row. Set the adventure-wide steps in `character.footsteps`, and per-floor sounds in `walk_area.footsteps` (Blackmarsh: tile in the showers, brick in the tunnel, sandals on concrete everywhere else). Real recordings, such as Tilly's rug steps, need cutting into single steps by onset detection first.

**5. Check it.** Two checks, one on the sheet and one in the running game.

- **On the sheet, before you set the numbers**: for each frame, find the feet (the shoe pixels in the bottom fifth of the figure, as blobs) and write down each foot's x from the head line and how high it is off the ground row. The frames with both feet down and the widest spread are the strides: they go on frame 0 and `columns/2`. Then follow the front foot of a stride through the half cycle to the next stride, where it is the back foot: that distance in sheet pixels × the set's `scale` is the art's own stride, and the footfall (`walk_speed × (columns/2) / frame_rate`) should match it, or the planted foot slides (footfall too small: it skates backwards; too big: it skids forwards). Aim the art at about a quarter of the hero's height; if the drawn stride is longer, the drawn stride wins. `advkit.walk.measure(frames)` does this on a keyed row (per frame: the planted sole's x, its move since the frame before, how high the swinging foot is lifted) and `walk.footfall(measures, plants=(0, columns // 2), scale=)` gives the drawn footfall in game units for `walk.numbers()`. Tilly's `build_sprites.py` keeps its measurements beside `WALK_ORDER`.
- **In the game**: `node tools/playthrough/footsteps.cjs <adventure-id> [view]` (dev server running) walks the hero across the room at full screen three times, logs every footstep sound against the walk frame painted with it, writes `playthrough-out/<id>/footsteps/footsteps.md` (each step's time, frame and distance since the last) and pictures of the hero on the plant frames, and exits 1 if any step lands off frame 0 or `columns/2`. It also prints the footfall in game units against the drawn frame's height (Gus in the yard: 36 of 36 steps on a plant frame, about 57 units a step, 0.23 of his drawn frame). Then watch and listen yourself once: one step per planted foot, no sliding or moonwalking. Every corner of the floor must stay clear of doors and furniture (`preview-hotspots --ghosts`).

The trap Tilly fell into: a **five-column** walk. The engine plays a step every `round(columns/2)` = 3 frames counted from the start of the walk, so with 5 columns the steps landed on frames 0, 3, 1, 4, 2, ...: two in five on a settle or pass frame. Use an even number of columns, six by default.

**A painted hero on the same method (Tilly, Dec 2026).** Her Gemini sheet has six side frames: three strides, a settle (front foot down, back heel up), a pass (standing on one leg, the other knee up) and a second pass with a stray bun of hair. `build_sprites.py` keeps four (stride, settle, pass, stride) and plays them as `WALK_ORDER = [0, 1, 2, 3, 1, 2]`: stride, settle, pass, stride, settle, pass. In profile her two legs look alike (same socks, same shoes), so both halves can share the settle and pass. Measured on the raw sheet: the planted foot moves back about 132 px per half cycle; at `scale` 0.39 that is about 51 units, a third of her 153-unit height (a child's long stride as drawn), so `walk_speed` 130 and `frame_rate` 7.5 give 130 × 3 / 7.5 = 52 units a step, 2.5 steps a second. `footsteps.cjs`: 48 of 48 steps on a plant frame, 0.32 of her drawn frame (the five-column sheet before it: 18 of 42). When a sheet can't make a clean cycle (one stride only, no passing frame), don't fake it in code: ask for the missing poses as edits with stick-leg guides, as Gus's were.

**A second painted hero (The Harvest's pilot, Dec 2026).** `adventures/the-harvest/scripts/build_walk_v3.py` builds his walk from three of the owner's Gemini sheets (3 x 2 on blue, `sprites/raw/walk_v3/`, references from `build_walk_refs_v3.py`). Lessons:
- **Check the legs alternate before anything else.** Tell the legs apart by something drawn on one of them (his near trouser leg is lighter, with a knee patch) and follow it through the six frames. His first whole sheet and the stick-leg swap edit both led with the near leg in every frame; a second whole-sheet run alternated them.
- **Then check every frame is the pose the guide asked for.** That run drew frames 2 and 5 as a second stride with both feet down, where the guide drew a reach (swing foot in the air in front). In six-frame order the planted boot moved back 15, 11, 0, 16, -3 and 6 units a frame, so at any steady speed it skated about 9 units every frame, and the owner said the walk "still isn't making sense ... it looks the worst of all of them". The legs alternating is not enough: **follow the planted boot frame by frame** (the sheet check above) and compare with Gus's, which moves 21-24 units every frame against his 20.
- **Check which leg carries his weight in every frame, not only at the strides.** Strides that alternate can hide in-betweens that don't: on his side sheet every frame but the far-leg stride stands on the near (lighter) leg, though the stick guide put the far leg under frames 4 and 5. Gemini favours the near leg as the standing one. The owner's edit of the two reach frames (`side_try5.png`) came back with one right (top-right: on the near leg, the far boot swinging forward low) and one on the wrong leg again (bottom-right: on the near leg, the far leg lifting behind, a toe-off that belongs in the other half). Per frame, write down the standing leg (the straight one whose boot is on the ground row, by its colour) next to the boot measurements; a six-frame cycle needs two frames on each leg between the strides, and a frame on the wrong leg can't be reordered into place (mirroring flips the direction, not the legs' colours). Ask for one figure per edit, naming the standing leg by its colour and attaching the stick guide.
- **When Gemini keeps standing him on the same leg, ask for a copy with the legs swapped, not a new pose.** Two more one-figure edits naming the darker far leg as the standing one (`side_try6.png`, `side_try7.png`) came back on the lighter near leg again: one drew two more far-leg reaches, the other changed nothing (align it and diff the cells before judging: under 4 levels is untouched). It draws a pose it has already drawn well, so ask it to copy that figure exactly and change one attribute: which trouser leg is light with the knee patch and which is dark, with the light leg drawn in front where they overlap.
- **When the pose is right and only the legs' colours are wrong, ask for a colour-only edit, then merge only the legs.** The swapped-leg reach (frame 5') came back in the right pose with the light leg standing (`side_try9.png`); a Nano Banana edit asking only to swap the trouser colours (`side_try10.png`) got the legs right but re-rendered everything softer and the legs off the sheet's colours (the swinging leg grey-green). `build_walk_v3.py`'s `frame5()` merges only the legs below the hem into the original (`advkit.edits`: align on the unchanged pixels, blend the leg area), then grades each leg by channel gains to the same legs measured on the sheet (interior pixels, outline and patch left out), so the head stays crisp and the trousers match the other frames' mean within 1 level.
- **Four frames: stride, pass, stride, pass.** The side row is [near-leg stride, pass, far-leg stride, the same pass]: footsteps on columns 0 and 2 (the strides). Measure the planted boot at the sole (its lowest rows) and shift each frame a few pixels (`SIDE_SHIFT`) so it moves back an even 10.0 units a frame. For a while the row was stride, reach, stride, reach (so the standing leg alternated by colour), but both reaches kicked the swinging boot high and far in front (sole 22 px off the floor, shin nearly level), and the owner saw it at once: "that leg sweeps out way too in front of him to look natural". **A natural outline beats the right trouser colour**: the pass (swinging boot tucked beside the standing one, knee bent) reads as walking at game size even when the wrong leg carries him for a frame; a kick never does. When you ask for a reach, ask for the boot low, just off the floor, no further forward than the front of the standing boot's toe.
- **Choose the pace first, from the screen, then let the legs follow.** Start at **about 9 s across the 960-unit screen for a painted hero about 100 units tall** (`walk_speed` about 107), and change it **10% at a time**. The owner's verdicts on the pilot: 19 s across (`walk_speed` 50) "wayyy too slow", 8 s (120 at 9 fps) "little too slow", 6 s (160 at 12 fps) and then 145 at 10 "a little too fast" (Dec 5 2026), 97 too slow; 107 at 6.7 fps, 9 s across, right. Then set `frame_rate` so the footfall (`walk_speed × (columns/2) / frame_rate`) is near the drawn stride, but with no more than about 3.4 steps a second: quick legs under a crawling body look wrong, and so do legs that run. When the drawn stride is short the planted foot slides, and **pace wins over planted feet**: the pilot's drawn footfall is 19.8 units, so at 107 and 6.7 fps (3.35 steps a second, 32 units a footfall) the boot slides about 12 units a step, which the owner accepted at his size. `advkit.walk.numbers(drawn_footfall_units, columns=4, seconds_across=9.0)` gives `walk_speed`, `frame_rate` and the slide in one call (`numbers(19.8)` is the pilot's 107 and 6.7). Check every speed multiplier the adventure's walk areas carry (`walk_area.speed`, tuned against the old `walk_speed`) and the front and back rows, which share the rate. If the art's stride is far shorter than a quarter of the height, ask for longer strides rather than living with a slide.
- **Measure the head and torso, not only the height.** Gemini drew each sheet's bottom row with legs about 4% longer than the top row's (head width and head-to-belt the same in all six). One scale per sheet made his head sink and rise once a cycle; scaling each frame to the one height (276 px, the idle's) keeps the head still. Scale per frame only when the body above the hips is the same size in every frame.
- **Re-run what is built from the sheet**: `clean_player_sprites.py` (it reads the column count from the sheet), `build_talk_sheet.py`, `build_helmet_anchors.py` (the helmet wearable's head point per frame), then the first-floor generator (`first_floor/game.py` declares the walk set).

## 4. JSON Adventure Structure

The complete JSON reference is in `docs/ADVENTURE_SCHEMA.md`. Here is the practical guide to building one.

### Root Structure

```json
{
  "schema_version": "1.0",
  "metadata": { ... },
  "setting": { ... },
  "character": { ... },
  "views": [ ... ],
  "flags": { ... },
  "items": [ ... ],
  "combinations": [ ... ],
  "objects": [ ... ],
  "puzzle_widgets": [ ... ],
  "phases": [ ... ],
  "events": [ ... ],
  "killer": { ... },
  "win_conditions": [ ... ],
  "lose_conditions": [ ... ],
  "hints": [ ... ],
  "solution_paths": [ ... ]
}
```

Only `schema_version`, `metadata`, `setting`, `views`, `flags`, `items`, and `objects` are required. Everything else is optional. (The top-level `hints` array is the timed form from the schema and isn't read by the engine; put hints on views.)

### Metadata

```json
"metadata": {
  "id": "my-adventure",
  "title": "My Adventure",
  "description": "A short blurb shown in the adventure picker.",
  "author": "your-name",
  "difficulty": "easy|medium|hard|nightmare",
  "estimated_minutes": 30,
  "difficulty_rating": 4,
  "play_time": "20–40 min",
  "tags": ["horror", "escape", "puzzle"],
  "version": "1.0"
}
```

The `id` MUST match the folder name. Always set `difficulty_rating` (1 to 10, shown as stars on the menu card: 1-2 anyone alone, 3-4 a casual player, 5-6 a seasoned adventurer, 7-8 Sierra-hard, 9-10 cruel) and `play_time` (a first play, as a range). Rate honestly from the puzzle chain: steps on the shortest win, how hidden the clues are, deaths.

### Setting

```json
"setting": {
  "initial_view": "first_room",
  "ambient_text": "Text shown when the player is idle.",
  "room_style": {
    "background_color": "#1a1a2e",
    "wall_color": "#16213e",
    "floor_color": "#0f3460"
  },
  "ambient_audio": "audio/ambient.mp3",
  "intro_text": [
    "First screen of intro...",
    "Second screen...",
    "Third screen — player clicks through these."
  ],
  "sounds": {
    "room_transition": "audio/door.wav",
    "item_pickup": "audio/pickup.wav",
    "intro_voice": "audio/narration.mp3"
  }
}
```

- `ambient_audio` can be a string (single track) or array (layered tracks that play simultaneously)
- `intro_text` array = multi-screen intro the player clicks through before gameplay starts
- `intro_scenes` = an animated intro cinematic instead (painted scenes, sprites, glows, particles, camera, narration with voice clips, radio lines, music). **Every adventure has one** (owner, Dec 16 and 19 2026): 20-30 s in two or three blended scenes, the platform narrator's back story and what happened, then the first room (The Showcase Recipe → The Opening Cinematic). Full reference: ADVENTURE_SCHEMA → "Intro Cinematic"
- `sounds` paths are relative to the adventure folder. `room_transition`, `item_pickup`, `intro_voice`, `noise` (any noise jump of 3+) and `combine` (a successful combination; defaults to `item_pickup`) play automatically; any other key (e.g. `"discovery"`) can be played with `{ "type": "play_sound", "sound": "discovery" }`

### Views

Views are screens/locations. Each one has a background and a list of which objects appear in it.

```json
"views": [
  {
    "id": "main_room",
    "name": "Living Room",
    "background_key": "main_room",
    "background_file": "backgrounds/main_room.webp",
    "objects": ["door", "desk", "window", "nav_to_kitchen"],
    "character": { "x": 480, "y": 550, "facing": "down", "sprite_set": "idle", "frame": 0 },
    "hints": [
      { "text": "Try looking at the desk.", "when": [{ "type": "not_has_item", "item": "key" }] }
    ]
  },
  {
    "id": "desk_closeup",
    "name": "Desk",
    "background_key": "desk_closeup",
    "background_file": "backgrounds/desk_closeup.webp",
    "objects": ["drawer", "papers"],
    "back_label": "Step back"
  }
]
```

- `name`: displayed as a subtle room label at bottom-right of viewport
- `back_label`: shows a "◀ {back_label}" button at top-left that returns to the previous view (use for closeup sub-views)
- `hints`: per-view progressive hints — engine shows the LAST matching hint (most specific first = least helpful, most specific last = most helpful)
- An object can appear in multiple views (e.g., the same door seen from both sides)

### Objects

Objects are clickable hotspots. They have a position, size, visual, state, and interactions.

```json
"objects": [
  {
    "id": "wooden_door",
    "name": "Wooden Door",
    "description": "A heavy oak door with iron hinges.",
    "position": { "x": 100, "y": 200 },
    "size": { "width": 120, "height": 300 },
    "visual": { "color": "rgba(139, 90, 43, 0.3)", "label": "Door", "animation": "glimmer" },
    "initial_state": "locked",
    "initially_visible": true,
    "interactions": [ ... ]
  }
]
```

- `position`: top-left corner in 960×720 coordinate space
- `visual.color`: fill color in prototyping mode (no background image); over painted art hotspots are invisible
- `visual.animation`: `"glimmer"` or `"pulse"` — CSS animation to draw player attention (plain hotspots only; not drawn on objects with a `sprite`)
- `initially_visible: false` = hidden until a `show_object` effect reveals it
- Objects referenced by a view's `objects` array are rendered; unreferenced objects exist but are invisible

### The Four Verbs

| Verb | Purpose | JSON verb string |
|------|---------|------------------|
| Look | Examine visually. Always safe. | `"look"` |
| Move | Navigate between rooms. | `"move"` |
| Hand | Touch, push, pull, open, take. All physical interaction. | `"hand"` |
| Talk | Speak, listen, read aloud. | `"talk"` |
| Use Item | Implicit — player selects inventory item, clicks object. | `"use_item"` (with `"item"` field) |

There are no verb buttons: the player right-clicks to cycle look → move → hand → talk (or presses 1-4, turns the wheel, clicks the verb chip). A click on open floor walks under every verb, so write `fallbacks.empty` lines for what lies off the floor (sky, walls, water): bare floor no longer says them. The mouse over a thing shows its `name` (`setting.hover_names`): every object's name must be one the player may read at that moment (never "Hidden lever", never a person's name before the hero learns it; `hover: false` for a deliberate secret). Leave it on in every game you build: the owner likes the glowing cursor and the name (Dec 20 2026), and it is the house standard; turn it off (`setting.hover_names: false`) only for a reason the design names, such as a game built around finding hidden things. A double-click on an exit skips the walk to it (`setting.quick_exit`): put `quick_exit: false` on a view where crossing the room is the danger, and never time a `delay_then` to the 1.8 s room fade (it is 0.9 s now; `enter_fade` sets it). A pose watched once replays at twice the speed (`setting.pose_replay_speed`), unless a `delay_then`, `sequence`, `traverse` or `move_object` is timed against it: one more reason to put a pose's deeds in its steps' `effects` and its `then`, never in a delay beside it; give a climax `replay_speed: 1`. Skip intro also skips the landing's `lock_input` lines: a clue or a rule the player needs must also be reachable by a Look, never only in the opening's words. `hand` also falls back to legacy `"take"` interactions.

### Interactions

Interactions follow the pattern: **verb + optional item + conditions → effects**.

```json
"interactions": [
  {
    "verb": "look",
    "when": [],
    "then": [
      { "type": "message", "text": "A rusty iron door. Locked." }
    ]
  },
  {
    "verb": "hand",
    "when": [{ "type": "object_state", "object": "door", "state": "locked" }],
    "then": [
      { "type": "message", "text": "You rattle the handle. Won't budge." }
    ]
  },
  {
    "verb": "use_item",
    "item": "iron_key",
    "when": [{ "type": "object_state", "object": "door", "state": "locked" }],
    "then": [
      { "type": "message", "text": "The key turns with a click." },
      { "type": "set_state", "object": "door", "state": "unlocked" },
      { "type": "remove_item", "item": "iron_key" }
    ]
  }
]
```

**Shorthand** for simple message responses:
```json
{ "verb": "look", "response": "A rusty door. Nothing special about it." }
```

This is equivalent to `"when": [], "then": [{ "type": "message", "text": "..." }]`.

**Interaction matching rules:**
1. Engine tries verb + conditions in order, returns the FIRST match
2. Put more specific conditions BEFORE less specific ones
3. Every object should have at least a `look` interaction (fallback shows `description`)
4. Every click produces KQ5-style feedback — never leave the player with silence

### Navigation Objects

Navigation between rooms uses `move` verb + `set_view` effect:

```json
{
  "id": "nav_to_kitchen",
  "name": "Kitchen Doorway",
  "description": "An arched doorway leading to the kitchen.",
  "position": { "x": 800, "y": 250 },
  "size": { "width": 100, "height": 300 },
  "visual": { "color": "rgba(100, 150, 255, 0.15)", "label": "→ Kitchen" },
  "initial_state": "open",
  "initially_visible": true,
  "interactions": [
    {
      "verb": "move",
      "when": [],
      "then": [{ "type": "set_view", "view": "kitchen" }]
    },
    {
      "verb": "look",
      "response": "A doorway to the kitchen. You can see tiles on the floor."
    }
  ]
}
```

Navigation objects (IDs starting `nav_`) sit above regular objects so they stay clickable. Hotspots are invisible in play; in debug mode nav objects are outlined red (blue on hover) and regular objects gold. `visual.label` is the debug hover label, so `"→ Kitchen"` is a handy convention.

### Conditions Reference

| Type | Fields | What it checks |
|------|--------|----------------|
| `flag_is` | `flag`, `value` | Flag equals value (defaults to `"true"`) |
| `flag_not` | `flag`, `value` | Flag does NOT equal value (defaults to `"true"`) |
| `object_state` | `object`, `state` | Object's current state matches |
| `has_item` | `item` | Player has this item in inventory |
| `not_has_item` | `item` | Player does NOT have this item |
| `view_is` | `view` | Player is in this view |
| `phase_is` | `phase` | Game is in this phase |
| `noise_above` | `threshold` | Noise meter > threshold |
| `noise_below` | `threshold` | Noise meter < threshold |
| `is_hiding` | — | Player is currently hiding |
| `not_hiding` | — | Player is NOT hiding |
| `item_count` | `count` | Player has >= this many items |
| `not_in_view` | `view` | Player is NOT in this view |
| `object_visible` / `object_hidden` | `object` | That object is / is not shown now (`hide_object`, `visible_with`, `visible_when`). Gate a line about who is at a window on the face being there, never on the time alone |
| `widget_solved` | `widget` | A puzzle widget has been solved |
| `meter_below` / `meter_above` | `meter`, `threshold` | A meter's value is < / > the threshold |
| `cycle_is` | `cycle`, `phase` | A `cycles` rhythm is in this phase |
| `patrol_near` | `patrol` | That patrol is about to come into, or is in, the player's room |
| `patrol_active` | `patrol` | That patrol is mid-sweep anywhere |
| `pursuer_near` | `pursuer`, `threshold` | A pursuer is within `threshold` steps |
| `checkpoint_is` | `value` | The last checkpoint set has this id |
| `any_of` | `conditions[]` | At least ONE sub-condition is true (OR) |
| `time_after`, `time_before` | `seconds` | the game clock (seconds of play) is past / still under `seconds`; event triggers with them fire as the clock runs. Gate them with a view or phase |
| (not implemented) | | `killer_is` (always false): don't use it |
| `all_of` | `conditions[]` | ALL sub-conditions are true (AND) |

### Effects Reference

| Type | Key Fields | What it does |
|------|-----------|--------------|
| `message` | `text`; `voice`, `style`, `lock_input`, `journal`, `portrait`, `position` | Show a line (voiced, radio/comms/telepathic, must-hear, pinned in the journal, with a talking head, subtitle at the top) |
| `random_message` | `messages[]` | Show one random message from list |
| `set_flag` | `flag`, `value` | Set a game flag |
| `set_state` | `object`, `state` | Change an object's state |
| `add_item` | `item` | Add item to player inventory |
| `remove_item` | `item` | Remove item from inventory |
| `set_view` | `view`; `at`, `sound`, `walk_in` | Navigate to a view (`at`: where he arrives; `sound`: this move's transition sound; `walk_in: false`: no walk-in) |
| `add_noise` | `amount` | Add to noise meter |
| `set_noise` | `amount` | Set noise to exact value |
| `show_object` | `object` | Make a hidden object visible |
| `hide_object` | `object` | Hide a visible object |
| `set_animation` | `object`, `value` | Set/clear animation on object. Pass `"value": ""` to clear. |
| `show_closeup` | `image` | Show detail image in overlay |
| `show_dialogue` | `prompt`, `choices[]` | Show branching dialogue UI |
| `open_widget` | `widget` | Open a puzzle widget overlay (keypad; see `docs/ADVENTURE_SCHEMA.md` → Puzzle Widgets) |
| `meter_add` | `meter`, `amount` | Add to a meter (negative drains it) |
| `meter_set` | `meter`, `value` | Set a meter (a number, or `"max"` to refill) |
| `meter_transfer` | `meter`, `to`, `amount` | Pour one meter into another (as much as fits, or `amount`) |
| `set_checkpoint` / `clear_checkpoint` | `id`, `text`, `no_undo` / — | Save or forget a zone start: the death screen offers **Restart from `text`** |
| `pursuer_divert` / `pursuer_reset` | `pursuer`, `amount` / `pursuer` | Send a pursuer further away / back to its start distance |
| `sense` | `radius`, `kinds`, `bonus`, `text` | Name what is within `radius` screens, with directions ("Cold air to the north, 2 screens away.") |
| `game_over` | `result` ("win"/"lose"), `reason`; `title`, `sound`, `voice`, `image`, `celebrate` | End the game. Give a win an `image` (framed on the card, with confetti) and each death its own `sound` |
| `advance_phase` | `phase` | Move to a new game phase |
| `start_hiding` | `object`, `at` (optional) | Player starts hiding; `object` shows a lying/sitting pose in his place until he gets up (walking ends it), `at` is where he stands up |
| `stop_hiding` | — | Player stops hiding |
| `play_pose` | `object` + `seconds`, or `steps`; `also`, `hide_player`, `then` | Play a pose in the hero's place (riding, sitting, kneeling), then bring him back and run `then`. `steps` plays several in turn (climb up, sit, climb down) |
| `traverse` | `path` or `along`, `seconds`, `sprite_set`, `facing`, `at`; `from_here`, `front`, `hide_at_end`, `then` | Carry the hero along a fixed route, ignoring the floor (a rope, a leap, out through a door). `from_here` walks him to the route's start from wherever he stands first (not at all if he is there); `along` rides an `object.line` |
| `move_object` | `object`, `path`, `seconds` or `speed`; `facing`, `hide_at_end`, `fade_out`, `then` | Run a sprite object (a cat, a guard) along a path instead of popping it out of existence |
| `play_animation` | `object` | Show the object and restart its sprite from the first frame (a one-shot set piece with `sprite.loop: false`) |
| `sequence` | `beats[]`, `in_view` | A staged moment beat by beat: each beat `{wait, after_voice, at_voice, effects}` waits for the one before (or its voice) |
| `transform_item` | `item`, `into` | Replace one inventory item with another |
| `equip_item` / `unequip_item` | `item` | Put on / take off a held item with a `wearable` overlay (drawn on the hero) |
| `set_character` | `sprite_set`, `facing`, `x`, `y`, `frame`, `flip_h` | Change character appearance/position |
| `conditional_effect` | `when[]`, `then[]`, `else[]` | If conditions met → then effects, else → else effects |
| `delay_then` | `seconds`, `effects[]`, `chain` | Wait N seconds then apply effects; `chain: true` drops it if the room changes first |
| `visual_cue` | `cue` | A screen cue: `shake`, `red_pulse`, `flash`, `flicker`, `dim`, or `fade_to_black` (`seconds` down, `hold`, `fade_back` up: going to sleep; change the room in a `delay_then` timed inside the hold) |
| `add_score` | `points`, `id` | Award points once per `id` (set `setting.max_score`) |
| `play_cutscene` | `cutscene`, `then` | Play a `setting.cutscenes` cinematic |
| `play_sound` | `sound` | Play a sound effect: a `setting.sounds` key, or a path relative to the adventure folder |
| `camera_zoom` | `focus` [x, y], `zoom`, `seconds` | Push the room's camera in on a point (and hold) to lead the eye before a cutscene or reveal; it springs back when the room changes or the cutscene ends |
| `trigger_event` | `event` | A no-op today: don't use it (condition-triggered events run on their own) |

### Items

```json
"items": [
  {
    "id": "rusty_key",
    "name": "Rusty Key",
    "description": "An old iron key with teeth worn smooth.",
    "icon": "key",
    "icon_file": "items/rusty_key.png",
    "examine": [
      {
        "verb": "look",
        "when": [],
        "then": [{ "type": "message", "text": "Stamped on the bow: 'MASTER'." }]
      }
    ]
  }
]
```

- `icon`: fallback emoji/text label if no `icon_file`
- `icon_file`: path to inventory icon image (relative to adventure folder)
- `examine`: interactions triggered when the player examines the item in inventory


**Icons.** `icon` is a built-in icon name: vial, shard, probe, card, crystal, tube, tag, helmet, map, tendril, box, cell, disruptor, chip, flask, beacon, blueprint, weapon, antenna, key, book, badge, rope, knife, wrench, bottle, matches, mirror, compass, gear, coin, lens, scroll, potion, gem, document, note, photo, fire, flashlight. Anything else (an emoji included) shows a plain ◆. For your own art use `icon_file` (a PNG in `items/`; see `docs/ART_GUIDE.md`).
### Combinations

Craft two items into a new one:

```json
"combinations": [
  {
    "items": ["broken_wire", "battery"],
    "result": "charged_probe",
    "consumes": true,
    "message": "You connect the wire to the battery — it sparks to life."
  }
]
```

**Answer the pairs a player will try** with answer-only combinations: nothing made and nothing used up (`"consumes": false`, the result one of the two items, `advkit.adventure.combo(a, b, a, line, consumes=False)`). A veteran holding a wick, a full can and dry matches will try to put the lamp together in his pockets; without an entry every pair gets the one `setting.fallbacks.combine` line (Halfmoon's `COMBOS`, round 1). Answer every pair that shares a use, a place or a danger, in the hero's voice, with the reason it waits ("It goes in dry.").

### Flags

Key/value string pairs that track progress:

```json
"flags": {
  "door_unlocked": "false",
  "code_discovered": "false",
  "guard_distracted": "false"
}
```

All flag values are strings. Check with `flag_is`/`flag_not`, set with `set_flag`.

### Dialogue Choices

The `show_dialogue` effect pauses the game and shows a conversation box. **A choice is something the hero says.** In a voiced game he says it aloud, first person and voiced, before anyone answers: a choice clicked in silence and answered out loud sounds like half a phone call (The Harvest's Keth-Vari, fixed Dec 2026). So each choice's `then` is one `sequence`: the first beat is the hero saying the label (with every state effect of the choice, so leaving mid-answer never undoes the deed), the second beat is the answer, waiting for his voice (`after_voice`):

```json
{
  "type": "show_dialogue",
  "prompt": "The old man squints at me. \"What do you want?\"",
  "choices": [
    { "label": "\"Who made this key?\"",
      "when": [{ "type": "has_item", "item": "broken_key" }],
      "then": [ { "type": "sequence", "in_view": true, "beats": [
        { "effects": [ { "type": "message", "text": "Who made this key?", "voice": "audio/voice/hero_ask_key.mp3" },
                       { "type": "set_flag", "flag": "knows_locksmith", "value": "true" } ] },
        { "after_voice": true, "effects": [
          { "type": "message", "text": "\"Ah, that old thing. The locksmith on Pine Street made it.\"", "speaker": "Old Man", "voice": "audio/voice/oldman_key.mp3" } ] }
      ] } ] },
    { "label": "\"Storm coming?\"",
      "then": [ { "type": "sequence", "in_view": true, "beats": [
        { "effects": [ { "type": "message", "text": "Storm coming?", "voice": "audio/voice/hero_ask_storm.mp3" } ] },
        { "after_voice": true, "effects": [
          { "type": "message", "text": "\"Storm's coming. Best get inside.\"", "speaker": "Old Man", "voice": "audio/voice/oldman_storm.mp3" } ] }
      ] } ] },
    { "label": "[Leave]",
      "then": [ { "type": "message", "text": "I leave him to his squinting.", "voice": "audio/voice/hero_leave.mp3" } ] }
  ]
}
```

In a generator, `advkit.adventure.CH(label, then, say=clip)` builds that sequence: the hero's line (the label without its quotes, or `words=` for an action label such as "[Just nod]" → "I just nod."), the state effects in the first beat, the answer, sounds and staging after his voice. `words=` with no `say=` is a line whose clip isn't recorded yet. Follow the Water's questions for Don Tito (a `return: true` conversation in its `scripts/build_adventure.py`) are the model. Every line stays first person: "I leave him to it", never "You step away." The validator warns (`tools/lint/choice-voice.mjs`) when, in a game with more than half its lines voiced, a choice has another character answer aloud with no voiced hero line before it.

Choices with `when` conditions are hidden if conditions aren't met — the player only sees available options.

### Keypads and Close-ups

A **code puzzle** is a `puzzle_widgets` entry opened by an `open_widget` effect. The code is usually something the player reads elsewhere in the room:

```json
"puzzle_widgets": [
  { "id": "door_lock", "widget_type": "keypad", "presentation": "overlay",
    "config": { "title": "Planet lock", "prompt": "Four brass dials, each engraved with a planet.",
                "keys": ["Saturn", "Luna", "Mars", "Sol", "Venus", "Jupiter"], "solution": ["Saturn", "Luna", "Mars", "Sol"],
                "fail_text": ["The dials grind back to the start.", "Nothing. The lock stays cold."] },
    "on_solve": [ { "type": "set_state", "object": "iron_door", "state": "unlocked" }, { "type": "message", "text": "The bolts slide back." } ],
    "on_fail": [ { "type": "set_flag", "flag": "tried_lock", "value": "true" } ],
    "max_attempts": 3,
    "on_max_fail": [ { "type": "message", "text": "Guessing isn't working. Somewhere in this room, someone wrote the order down." } ] }
],
```

…and on the door: `{ "verb": "hand", "when": [ { "type": "object_state", "object": "iron_door", "state": "locked" } ], "then": [ { "type": "open_widget", "widget": "door_lock" } ] }`. The code submits itself once `code_length` keys (default: the solution's length) are pressed. `on_fail` runs after every wrong entry (the in-widget `fail_text` lines cycle as well), `on_max_fail` after every `max_attempts` wrong tries; the keypad never locks the player out. Keep both harmless or recoverable: the soft-lock search does try a wrong entry, so a penalty there that can't be undone is a soft-lock. Keys can be plain strings or `{value, label, image, color}`. Match the keypad to the room: a painted panel of coloured buttons gets colour keys (`"color": "#d8474a"`, one per painted button, same count and order; two keys may share a value, like two yellows) and `"look": "wood"` for a storybook room, so a child can use it without reading. Never let the widget show a different number of buttons than the painting. Swap the door's interaction once it is unlocked (`object_state` or `widget_solved`) so the keypad doesn't reopen. Full reference: ADVENTURE_SCHEMA → Puzzle Widgets.

A **close-up** is just another view with `back_label` (the "◀ Desk" button returns to where you came from). Enter it from an object in the room:

```json
{ "verb": "look", "then": [ { "type": "set_view", "view": "desk_closeup" } ] }
```

Close-ups have no character placement and cost nothing on meters.

**Code clues and "No text".** Image prompts end with "No text" because generators garble letters. For a code painted in the world (a stencil reading 4173, glyphs on a wall), either ask for the marks explicitly in that one prompt and check them in the result, or paint the area plain and draw the code on top as a small sprite or a close-up you compose yourself. Never let a puzzle depend on text you haven't read in the final image.

### No Art Yet

An adventure plays without any images. Leave `background_file` out of every view (the view shows `setting.room_style` and each object's `visual.color` box), and leave out sprites and `icon_file`s (items show their `icon` text or emoji). The validator only errors on files you name that don't exist. Put a ready-to-paste Gemini prompt for each view in `design.md` (section 9), then add `background_file` once the painting exists and fit the hotspots to it (section 5).

### Pressure and Timers

What works today:
- **A countdown you spend**: a `meters` entry (`"candle"`, `max` 6, `"style": "bar"`, `warnings`, and `on_empty` with a losing `game_over`), drained by `{ "type": "meter_add", "meter": "candle", "amount": -1 }` on slow or risky actions. `cost_per_move` drains it on every room change instead (it does nothing in a one-room game). ADVENTURE_SCHEMA → Meters.
- **Something on a timer**: `delay_then` (`seconds`, `effects`) for a beat after an action, e.g. a guard arriving 8 s after a noise. Its line waits for any line still being said, so you never need to hand-time it to a clip. Patrols (ADVENTURE_SCHEMA → Patrols and the game clock) sweep rooms on a real clock; they need more than one room to be fair.
- **Escalation by state**: `events` with a `trigger` condition run their `effects` once when it becomes true (ADVENTURE_SCHEMA → Events).

A meter with warnings, a death and a refill (from the reference escape):

```json
"meters": [
  { "id": "warmth", "label": "Warmth", "max": 6, "style": "bar",
    "warnings": [ { "at": 3, "message": "My fingers have stopped arguing with me. That's not a good sign." },
                  { "at": 1, "message": "I can't feel my feet. I need that stove. Now." } ],
    "on_empty": [ { "type": "game_over", "result": "lose", "title": "Another Fixed Star",
                    "reason": "You froze stiff beside a perfectly good stove. Warm your hands at it whenever the cold starts talking." } ] }
],
```

Drain it with `{ "type": "meter_add", "meter": "warmth", "amount": -1 }` on a one-time step; refill it with `{ "type": "meter_set", "meter": "warmth", "value": "max" }` (HAND the stove).

**Time pressure without soft-locks.** A meter that can run out leaves states where the player is alive but can no longer win, and the search counts those as soft-locked. Pick one of these, on purpose:
- **Drain only on one-time progress steps** (the first time each puzzle step happens) and keep the total below `max`. The pressure is felt through `warnings`, and the death never actually fires on the winning route.
- **Give a refill** on a repeatable action (a vent to breathe at, a candle stub to light) so no state is doomed.
- **Make running out a death, not a doom**: `on_empty` ends the game with a fair `reason`, and Undo or a checkpoint brings the player back. Then search with `--ignore-meters` (sound only when running out can only kill).

Never drain from a keypad's `on_fail`/`on_max_fail`, a `talk`, a `look`, or any action the player can repeat freely, unless a refill covers it.

**A threat the player can see coming.** A timed threat (a ship steering for the rocks, a storm, a rising tide, a guard on his way) must be seen getting nearer, or a veteran either panics about an unseen death or learns the clock is empty. Give each stage an event that sets a flag (`schooner_1`, `schooner_2`, …), draw one sprite per stage and show each on its flag with `visible_when` (Halfmoon's `STAGE_WHEN`: the lantern lower and larger in the window each time), let the threat's Look follow the same stages, and make the last stage's line name what the hero still lacks (one `conditional_effect` per missing thing), so the clock nudges instead of nagging. Hold the events off during a staged moment (`flag_not` on its flag), so a stage never lands on the climax. When the threat is beaten, run the stage on screen off (`move_object` with `hide_at_end` and `fade_out`, Halfmoon's `RUN_OFF`). The `--showcase` words-picture check warns on an approach line ("nearer", "is coming on", "getting bigger", "has turned") in a Look gated on a flag or an event when no picture reads a flag it sets.

**Pace the first minutes and keep the scene tidy.** No timed interruption (an event, a guard calling, a patrol) before the opening lines have ended plus about 60 s of free play (Blackmarsh's first yard call moved from 45 s to 70 s); `tools/playthrough/audio_facts.py` and the script dump show when each timed thing fires. And props a scene leaves behind (a tray, a face at the window) are put away when the next person arrives or the scene ends: add it to the "text against the logic" audit.

`time_after`/`time_before` work on the game clock (seconds of play; it stops for dialogue, widgets, death screens and, with `setting.clock.hold_in_closeups`/`hold_for_voice`, close-ups and voiced lines). What does **not** work yet: phase `starts_when` and `lose_conditions[].time_limit`. Don't build on them.

### Set Pieces Without Code

The moments reviewers remember (a rope across a pit, a hook hanging behind a rail, a helmet that bobs as he walks, a button that pulses, a voice line with a CLINK in it, a cutscene on the monitors) are schema features. Never fake them with baked frames, pasted sheets or pixels cut out of a sprite: that is what The Harvest did first and then retired (ENGINE_PURITY_PLAN, T2-T5). Each recipe below is the JSON a generator writes (`advkit.adventure` helpers in brackets), the moment that uses it, and its reference in ADVENTURE_SCHEMA. Scripts only write pictures and a small sidecar JSON (where a cut-out sits, a line's ends, the head point per frame) that the generator reads, so no number is copied by hand.

**A glowing control** (`sprite.glow`; Halfmoon's lit lens and flame, `lamp_fire` in its `scripts/build_adventure.py`). The engine pulses a drop-shadow and brightness while `when` holds; the sprite is the plain picture. ADVENTURE_SCHEMA → Object Sprites.
```json
"sprite": { "file": "sprites/hub_override_cap.png", "frame_width": 140, "frame_height": 110, "columns": 2, "scale": 0.6977,
  "filter": "none", "frame_when": [ { "when": [ { "type": "flag_is", "flag": "hub_cover_open" } ], "frame": 1 }, { "when": [], "frame": 0 } ],
  "glow": { "color": [255, 40, 30], "radius": 16, "period": 1.0, "brightness": 1.8, "low": 0.3,
            "when": [ { "type": "flag_is", "flag": "terminal_unlocked" }, { "type": "flag_not", "flag": "security_locks_overridden" } ] } }
```

**A rope he climbs** (`object.line` + `traverse.along`; the grappling line across the Stasis Hold's gap, `first_floor/stasis_hold.py`). The engine draws the strap between `from` and `to` with a `sag`, and it dips under him (`dip`) as he goes. One traverse effect each way: `get_on`/`get_off` are the steps onto and off the line, `grip` lifts the line to his fists on a sprite set anchored at its top (`rope`). The sprite holds only the knot and the hook (`draw_line_ends.py` writes them and `grappling_line.json`). ADVENTURE_SCHEMA → Objects (`line`), Effect Types (`traverse`).
```json
{ "id": "gap_grappling_line", "initially_visible": false, "position": { "x": 664, "y": 592 }, "size": { "width": 256, "height": 171 },
  "line": { "from": [553, 550.7], "to": [755, 486], "sag": 13.3, "width": 2, "color": [152, 113, 76], "twist": [86, 63, 45], "outline": [26, 30, 21], "dip": 29 },
  "interactions": [ { "verb": "hand", "when": [ { "type": "flag_not", "flag": "on_far_ledge" } ], "then": [
    { "type": "message", "text": "Legs over the line, hand over hand above the pit.", "voice": "audio/voice/line_climb_across.mp3" },
    { "type": "traverse", "along": "gap_grappling_line", "seconds": 4.2, "sprite_set": "rope", "grip": 24,
      "get_on": [[500, 525]], "get_off": [[761, 436]], "at": { "x": 742, "y": 486, "facing": "right" } },
    { "type": "set_flag", "flag": "on_far_ledge" } ] } ] }
```
(`TRAVERSE_ALONG("gap_grappling_line", get_on=[(500, 525)], get_off=[(761, 436)], seconds=4.2, sprite_set="rope", grip=24)`.) A plain path (`traverse` with `path`) is for a leap or a fall with no line to follow (the same gap's jump).

**Scenery in front of a sprite** (`view.foreground`; the morgue's rail in front of the carcass hook, `first_floor/morgue.py`). The painting's own pixels inside the polygon are drawn again over sprites and the hero whose feet are above `baseline`, the classic Sierra priority band. Nothing is cut out of the sprite, and moving it never means re-running a script. Trace the polygon on the painting with `tools/preview-hotspots.mjs --image`. ADVENTURE_SCHEMA → Views (`foreground`).
```json
"foreground": [ { "polygon": [[353.7, 163.1], [362.1, 161.2], [371.9, 166.9], [372.6, 178.1], [354.4, 176.2]], "baseline": 300 } ]
```

**Something he wears** (`wearable` on a sprite set's `anchors`; the Keth-Vari's helmet, `build_helmet_anchors.py` → `helmet_wearable.json` → `first_floor/shared.py`). One picture (and one for his back) drawn at the head point of whatever frame he shows, so it bobs with the walk and turns with him. `advkit.anchors.head_points(sheet, cols, rows)` measures the points; `equip_item` puts it on. No helmeted copies of the walk and idle sheets. ADVENTURE_SCHEMA → Character Sprite (`anchors`), Items (`wearable`).
```json
"character": { "sprite_sets": { "walk": { "file": "sprites/character_walk.png", "anchors": { "head": [ [[171.0, 134], [171.0, 137], "… one [x, y] per frame"], "… one row per direction" ] } } } },
"items": [ { "id": "emergency_suit_helmet", "wearable": { "slot": "head", "anchor": "head", "sprite_file": "sprites/helmet_worn.png", "frame_width": 90, "frame_height": 102,
  "pivot": [42.3, 13.3], "back": { "sprite_file": "sprites/helmet_worn_back.png", "frame_width": 86, "frame_height": 76, "pivot": [43, 4.2] } } } ]
```
Then `{ "type": "equip_item", "item": "emergency_suit_helmet" }` when it is given.

**A staged beat** (`sequence`; the leap across the gap, the Curator sighting). Each beat waits for the one before it: `after_voice` for the voiced line to end, `wait` for a pause, `at_voice: N` for a mark N seconds into the line (keep marks in `audio/voice/marks.json`, never a guess at a clip's length). State changes go in the first beat; `in_view: true` drops the rest if he leaves. Never chain `delay_then` timed to clip lengths. ADVENTURE_SCHEMA → Effect Types (`sequence`).
```json
{ "type": "sequence", "beats": [
  { "effects": [ { "type": "message", "text": "I back up, take a run at it and leap.", "voice": "audio/voice/gap_jump.mp3", "lock_input": true } ] },
  { "after_voice": true, "effects": [ { "type": "traverse", "path": [[500, 714], [575, 626], [660, 616]], "seconds": 0.8, "sprite_set": "walk" } ] },
  { "wait": 0.8, "effects": [ { "type": "message", "text": "Then I'm not.", "voice": "audio/voice/gap_jump_fall.mp3" } ] } ] }
```
(`SEQ(BEAT(M(...)), BEAT(TRAVERSE(...), after_voice=True), BEAT(M(...), wait=0.8))`.) The CLINK at the exact word: Tilly's floor crack, `{ "at_voice": 4.7, "effects": [ { "type": "play_sound", "sound": "audio/sfx/clink.mp3" }, { "type": "add_item", "item": "little_key" } ] }`.

**A pose in his place** (`play_pose`; Tilly fishing at the crack and riding the rocking horse; The Harvest stages its hero with `traverse` and sprite sets instead). An object holding the pose sprite is shown where he stands and he is hidden for `seconds`, or `steps` play several in a row; `also` shows props with it; `then` runs at the end. Pose sprites must match his size and spot (the validator's pose-fit lint). ADVENTURE_SCHEMA → Effect Types (`play_pose`).
```json
{ "type": "play_pose", "object": "tilly_ride", "seconds": 6.2, "also": ["pepper_gone"] }
```

**A cutscene, a playable prologue, the wake** (`setting.cutscenes` + `play_cutscene`, `setting.prologue`, `setting.wake`; Halfmoon's `lamp_lit` cutscene, the schooner turning away, in its `scripts/build_adventure.py`). A cutscene is scenes of a background (or a `feed`: a room of the game live through the CCTV look, so no graded still to bake), timed sprites (`at`, `move`, `cue: "line:2"`; give them the feed's `filter` so they look filmed with the room), sounds and spoken lines; `play_cutscene` plays one and runs `then` after it. A prologue is a playable view before the story proper; `"wake": true` on the cutscene that ends it hands over to the wake-up (`setting.wake`: fade, blink, stand). ADVENTURE_SCHEMA → Cutscenes and a playable prologue.
```json
"setting": { "prologue": { "view": "intro_spacewalk" },
  "wake": { "hold_seconds": 0.4, "fade_seconds": 4.2, "voice_delay": 0.5, "stand_from": 2.5, "stand_by": 6.8, "blink": true },
  "cutscenes": { "curator_glimpse": [ { "feed": { "view": "act1_stasis_hold", "label": "CAM 1 · STASIS HOLD" }, "hold": 13, "transition": "fade",
    "sprites": [ { "file": "sprites/curator.png", "frame_width": 214, "frame_height": 568, "columns": 13, "frame_rate": 2, "scale": 0.44,
                   "at": [480, 655], "move": { "to": [300, 660], "seconds": 3.2 }, "cue": "line:2", "fade": 0.8,
                   "filter": "grayscale(1) sepia(1) hue-rotate(75deg) saturate(2.4) brightness(0.8) contrast(1.25)" } ],
    "lines": [ { "text": "Huh? The monitors just woke up...", "voice": "audio/voice/glimpse_1.mp3", "pause": 0.5, "spoken": true } ] } ] } }
```
And at the moment: `{ "type": "play_cutscene", "cutscene": "abduction", "wake": true, "then": [ { "type": "set_view", "view": "act1_stasis_hold" } ] }`. A live room on a monitor in play (not in a cutscene) is `object.screen_feed` (the Security Hub's three screens).

**Living things leave, they don't vanish** (`move_object`; Blackmarsh's crow on the yard wire, the owner's call Dec 2026). A cat, a guard or a rat that leaves while the player watches gets a run sheet and runs off along the floor: hide the sitting sprite, show a hidden `pass_through` run sprite at the same feet and scale, and `MOVE_OBJ(id, path, seconds, facing=, hide_at_end=True, fade_out=)` carries it out (a door, a gap, the edge of the screen). The state jumps to the end at once (Undo and the soft-lock search see it gone); the player draws the run. Fade a figure out with `hide_object` and `sprite.fade_out` only when fading is what it does: a ghost, a hologram, a dream. ADVENTURE_SCHEMA → Effect Types (`move_object`).
```python
CAT_RUNS_OFF = [HIDE("black_cat"), SHOW("black_cat_run"),
                MOVE_OBJ("black_cat_run", [(745, 566), (792, 547)], 1.1, facing="right", hide_at_end=True, fade_out=0.35)]
```

**Face the player after a walk** (`set_character` `facing`; Blackmarsh's breakfast tray, `build_adventure.py`). A walk ends facing the way he walked, often with his back to us. When he talks after using something, turn him: a beat after the deed, `{"type": "set_character", "facing": "down"}` (Blackmarsh's `FACE_US`). Never his back to us while he speaks.

**A screen that warms up** (`object.screen_feed.power_on`; the Security Hub's monitors, `first_floor/security_hub.py`). A monitor whose feed starts when a flag is set comes on like a real tube: a thin bright line, static (`static`: a sheet, frames in one row), then the room fades in, over `seconds` (1.4 by default). Play the power-on sound in the same beat that sets the flag. A screen already on when he walks in just shows. ADVENTURE_SCHEMA → Monitors on the wall.

**A fair hunt** (the hunter drone, `first_floor/shared.py`): `warn_seconds` 6 to 9 with a `warn_message`, a hiding spot whose Hand answers while it is near, the first catch forgiven through a flag, and a last-placed hint on `patrol_near`. The validator's fair-hunt lint checks all four.
```json
{ "id": "hunter_patrol", "period": 45, "warn_seconds": 9, "warn_message": "A low hum and the tick of jointed legs. Something is coming this way.",
  "on_caught": [ { "type": "conditional_effect", "when": [ { "type": "flag_not", "flag": "drone_grace" } ],
    "then": [ { "type": "set_flag", "flag": "drone_grace" }, { "type": "message", "text": "It reads me as a leaking specimen and moves on. That won't work twice." } ],
    "else": [ { "type": "game_over", "result": "lose", "title": "Caught", "reason": "When the ticking starts, leave the room or hide (your old pod, the archive benches)." } ] } ] }
```

Sound belongs at the moment too: a death's own clip is declared where the death is written (`advkit.wiring.with_death_sound`, only once the clip exists), and a floor that sounds different gets its `walk_area.footsteps` from the generator (`wiring.set_footsteps`), never from a pass that patches the built file.

### Object Sprites (Animated World Objects)

```json
{
  "id": "spinning_globe",
  "name": "Holographic Globe",
  "description": "A slowly spinning hologram.",
  "position": { "x": 400, "y": 300 },
  "size": { "width": 100, "height": 120 },
  "visual": { "color": "rgba(100, 200, 255, 0.2)", "label": "Globe" },
  "initial_state": "active",
  "initially_visible": true,
  "sprite": {
    "file": "sprites/globe.png",
    "frame_width": 128,
    "frame_height": 128,
    "columns": 8,
    "rows": 1,
    "frame_rate": 4,
    "scale": 1.5
  },
  "interactions": [ ... ]
}
```

Object sprites are bottom-center anchored at the object's position, and the rendered sprite itself is the click target. `size` is only used by the editor for sprite objects (see `docs/ART_GUIDE.md` → Anchoring).

### Writing the Words

Text is most of what the player experiences. The house style (King's Quest V/VI, with lessons from playtesting):

- **The character thinks out loud, in first person.** "Locked. Of course it's locked." not "You see a locked door." Short, wry, a little lighter than the situation. Death screens and tutorial tips are the exception: they talk to the player. Hints stay in the hero's first person (below), one voice for every hint in the game.
- **He only names what he knows.** No room names, device names or creature names before he has seen or learned them. A strange machine is "a cabinet humming like a fridge", until something tells him what it is. Use flags (`lab_visited`, `cat_seen`) to change a line once he knows.
- **No English on alien or ancient things.** A screen on an alien ship shows glyphs and pictures; describe what they look like. A code he can read must be written in something he can read.
- **Never name the verbs in a spoken line.** Not "HAND it to climb across": "I could climb across."
- **Every clue survives the joke.** Lines can be funny, but the fact the player needs (the order of the dials, which pipe is hot) must still be plainly in the text.
- **Every click answers.** LOOK, HAND and TALK on anything a player will try get their own line, even if it is "It's bolted down. Everything here is bolted down." So do the natural wrong-item tries: each early item on each big thing (Tilly's magnet and yo-yo on the door, the window and the chair got their own jokes in round 10; before that they fell to "My magnet isn't for that").
- **The catch-alls speak in the hero's voice too.** Always write `setting.fallbacks`: a few lines each for hand, talk, move and use_item on things, for clicks on empty space (`empty`), and for clicking the hero (`self`: "That's me! Tilly."). Without them the engine's generic narrator answers ("You grasp at nothing."), which breaks the voice in every adventure. A place where the hero would answer differently (a spacewalk, a dream) gets its own `view.fallbacks`, which wins list by list; its `self` lines also answer clicks on the hero in a prologue, where empty clicks are otherwise silent.
- **A clue is something to notice, not an answer to read.** The look line on a code clue says where to look ("four balloons in a row, like the buttons on his lock"), not the code itself; the explicit answer belongs in the last hint.
- **Deaths have bite and a hint.** Sierra-style: a punchline title, then a `reason` that tells the player, kindly, what they should have done ("Maybe find out where that hum is coming from before grabbing it.").
- **Don't repeat a joke's shape.** Two "Even SHE…" punchlines about the cat within a minute flatten both: vary the second ("Biscuit opens her eyes, looks at me, and closes them again. Very slowly.").
- **No formulas.** A generator makes it cheap to answer eight objects with one sentence ("It folds double … A screwdriver, if you squint.") or to end forty lines on the same punchline shape ("Nobody …"); a player reads that as machine-made (Blackmarsh's round 12 skeptic, 6.6). Answer each object in its own terms, one specific detail per joke, and let the validator's `repetition` lint (6+ words in 3+ lines of one speaker, a non-name sentence opener in 2%+ of them, and a whole sentence two different things say word for word: `repeated sentence`) catch what slips through. **No reactions the picture can't show:** "She sniffs it and closes her eyes" on a cat whose sprite never moves, "It flickers. I think that's a yes." over a still lamp, "It creaks" with no creak (Tilly's round 14 rewrote a dozen by hand): play it (`play_animation`, a state sprite, a pose, `play_sound`) or say it without the reaction; the `reactions` lint flags them. Fix tics before recording: a voiced line reworded loses its take.
- **The opening sets the goal, never the method or the punchline.** "New wick, full can, dry match. Then ninety-one steps." is a goal; telling the player to put the matches on the stove solves the first puzzle for him, and a line that says how the ending turns out spends the ending before it comes (Halfmoon round 2, Veteran and Critic). Say each of the game's best lines once, where it lands.
- **Counted motifs, three times at most.** A number or a name that makes the hero's world specific ("ninety-one steps", "Regulation Fourteen", "thirty-one years") is charm the first time and a tic by the fifth; the skeptic counts them. Keep the best three uses and give the rest other words.
- **Look carries the clue.** A player who only Looks must still learn every fact a puzzle needs: Halfmoon's rulebook said "where" the key was on Look but kept "the pages were never cut" (why the scissors) for Hand, and Look-first players went to the hints. Hand can add flavour, never the only fact.
- **Don't contradict the senses.** If a line says he can't hear something any more, a later line can't have him hear it stop: make it what he pictures ("I can't hear it. I know it.").
- **Keep the story consistent.** One backstory, one name per thing, and nothing that contradicts what an earlier room said. Re-read the whole script once at the end.
- **A deed needs a picture.** "I close his eyes", "I scrape the frost off" or "I set the chair upright" promise a change the room must then show (a state sprite, a `set_state` with art); with no art for it, write what he does without changing the thing ("I tilt the shard to catch the light through the frost"). The validator's `words-picture` check reads these deeds in Hand, use and Move lines. And the change comes when the deed does: an `add_item` or `hide_object` beside a `play_pose` or `traverse` runs at once, so the hook is in Items while he still climbs; put it in the pose's `then` (the `deed-before-pose` lint warns).
- **One reflex joke per object.** A wry quip on the first Hand is charm; the same shape on every Talk and Move of every object reads as filler. Keep the best few in the game, and give the rest one plain, specific line about the thing.
- **Look and Talk answer in words; they never open a puzzle.** An `open_widget` on Look or Talk puts the lock panel over the very line the player asked for (Tilly's round 16 bug); open it from Hand or an item. The `widget verb` lint warns.
- **A sound the words name must play.** "It echoes", "he snores", "a giggle from the chest": the line says a sound, so the interaction plays one (the `reactions` lint checks told motion; sounds are on you).
- **An end card is said part by part and ends on its strongest line.** With `game_over.voice_parts` the reason and each shown epilogue part are separate takes, said in turn; order the parts so the last thing heard is the one that matters.
- **A young game's codes stay quiet.** A code banner twice in a ten-minute gentle game interrupts it: set `setting.passwords_banner: false` (codes go to the journal and ☰ → Codes).
- **A line that sees someone needs them on screen.** "Kroll, tapping his baton by the door" in a Look while Kroll's sprite is hidden is a slip players catch at once: gate such a line on `object_visible` (or give it a version for when he's away), and declare `metadata.lint.presence` so the validator checks every line that sees a person.
- **An item's description is a line, read every time the item is selected.** Write it in the hero's voice: a use, a state or a person ("Still warm from the drawer. Something in here has a lock this small."), never the name again ("Brass Key: a brass key.") and never a four-word tag; the validator's `item blurbs` lint warns on both.
- **Hints are one first-person sentence.** The hero's own thought, in the style of his other lines, naming the thing and what to do with it ("The scalpel from the lab cuts the strap; then the hook and the strap make a grapple."), never an ALL-CAPS verb or the player's "you".
- **One spelling for the whole game, the one the setting speaks.** Pick British or American for where the story happens (an American prison speaks en-US, whatever the agent's habit) and declare it (`metadata.lint.locale`, a Showcase checklist row under `--showcase`); the validator lists every word spelt the other way. Respell only unvoiced lines: a voiced line reworded loses its take.
- **Put every clue picture beside its words.** List what the script says each clue picture shows (a drawing, a code on a wall, a count of balloons) in `metadata.lint.picture_facts`; `validate-adventure.mjs --showcase` crops each one beside its facts into `playthrough-out/picture-facts/<id>/index.md`. Read it before the panel does: Tilly's "round door" was an arch in Grandpa's drawing for three rounds, and no check could have said so.
- **Facts agree across rooms.** The tag's front and back, a count of marks, a name: `tools/playthrough/script_dump.py` ends with a Facts section that puts every line about each item side by side, so a contradiction shows before a reviewer finds it.
- **Count the card's numbers from the adventure.** Rooms, paintings, voiced lines, ways to die and points on the card are computed by the generator (The Harvest's `game.card_stats`), never typed: a stale "about 200 screens" is the kind of sloppiness a skeptic quotes.
- **Prove a part of the game in CI.** A game still under construction keeps a `route.json` that ends with a `reach` step (the first floor to the vent) so `route-check.mjs` replays it on every push.

### Sound and Voices

- **Room sound**: `setting.ambient_audio` (a default) and view `ambient_audio` (per room; `[]` is silence). Tracks fade between rooms by themselves. `setting.music` carries across rooms; view `enter_sound` plays on arrival.
- **Effects**: `setting.sounds` keys (`item_pickup`, `combine`, `death`, `win`, `room_transition`, plus your own) played by `play_sound`; a `game_over` takes its own `sound`.
- **Voiced lines**: a `message` with `voice` (a clip path). `style: "radio"`, `"comms"` or `"telepathic"` adds a radio, helmet-mic or voice-in-the-head treatment; `spoken` moves the character's mouth (default: lines with a quotation mark); `lock_input: true` makes clicks wait until a line the player must hear has played.
- **Spend voice credits like money** (they are): price the batch before it is sent (`voicegen.py --estimate`: Eleven v4 bills 0.44 credits a character through the API on the standard library voices, the narrator included: Blackmarsh's batches 11-13 logged 190 for 431 characters, 532 for 1,210, 47 for 107; the connector's older batches billed 0.65 and more, one reason the API is the route) and record what matters most first: the opening, the payoffs, the win, then every line within the approved cap. One generation per take, never a retry or a variant (`voicegen.py` records only takes with no raw file). A take per line is the simplest; several lines of one voice as one take cut at its word timings saves the per-call overhead but needs speech-to-text the environment's key may not have.
- **Cast for clear speech** (owner, Dec 16 2026, on Halfmoon's keeper: the library voice "McGrodes - Gentle" has a lisp-like quirk; "Try to prevent that going forward in character voices, unless it plays into the character"). Pick voices with clear, neutral diction unless the character calls for a quirk, and pass over library voices described as breathy, whispery, lisping, mumbling or with heavy sibilance. Before casting, read the voice's own description and preview sample, then spend a few credits on **one short test line per candidate**, dense in s, sh, th and r sounds ("She sees the ship's lantern; the storm's thick tonight, so strike the match."), transcribe it with the ElevenLabs transcription tool (`creative_transcribe_audio`) and compare it word for word with the script: a lisp shows as th/s and s/sh confusions, mumbling as dropped words. Prefer a voice already proven in another adventure when it fits the character. Never record a full batch on an untested voice.
- **One narrator for every game** (owner, Dec 18 and 19 2026: the voice chosen from a narrator casting on Dec 19): all intro narration (3-6 lines of back story), every death card and the closing line on the win card (an epilogue part with `narrator: true`) in every adventure is read by the same voice: ElevenLabs library voice "David" (`ppLqTilh7rH7fbUVlXsf`), Eleven v4, one take each, in the dry, second-person epitaph style of the classic adventure narrators. It gives the games one recognisable voice and a nod to the genre's old death screens. Characters keep their own voices; only the narration and the death cards use it. No casting for it: put his id on the narrator's voice step. (An earlier plan named "Older Joe"; David replaced him, and The Harvest's old death cards are the only ones left in that voice.)
- **Making voices** (ElevenLabs through its text-to-speech API with the environment's key, a network secret: never the connector, and never a key in chat, code or a file): give each line an acting cue ("deadpan, under his breath"), make one take per line, and try a small set before a big batch. **Record with `advkit.voicegen`**: the takes file below with `voice_id` and `tag` (the cue) on each take, then `python3 tools/advkit/voicegen.py scripts/voice_takes.json --budget <the cap>` (a scaffolded game's `make.py voices` writes the takes from the runbook's voice steps and runs it within `scripts/caps.json`). **Install with `advkit.voice`**: list the takes in a takes file (`take`, `clip`, exact `text`) and run `python3 tools/advkit/voice.py scripts/voice_takes.json`; it trims the silence, masters to -16 LUFS (measure, gain, limiter, then re-measure and re-gain until within ±0.5 LU: `voice.level`; one pass left Blackmarsh's short takes up to 2 LU under the table's floor) and writes `audio/voice/voices.json`. **Attach by exact text** in the generator (`voice.attach(adventure, voices)`), so a reworded line goes unvoiced, never mis-voiced; the validator errors on a line whose clip was recorded for other words. **Lines that follow lines** go through `voice.talk(...)` (a `sequence` that waits for each clip). `voice.py --report adventure.json` prints what is voiced and what lost its voice (tools/advkit/README.md → Voices). Credit the voice service and any CC-licensed sound in `metadata.credits` and a `CREDITS.md`.
- (Blackmarsh batch 11, Dec 27 2026) **A big batch: a dozen lines a take, cut at the take's own timings.** A tag on every line costs as much as a short line (a short tag on each of Blackmarsh's 232 lines would have added about a quarter). Put one tag at the head of a take, the lines one to a line (about 1,200 characters a take), and call the API's `/v1/text-to-speech/<voice>/with-timestamps`: its character timings give each line's span, and a cut at the middle of the quietest stretch between two lines (every boundary had 110 ms or more of pause) lands cleanly; write the cuts as `start`/`end` on the parts. Then check every word's aligned length: a word aligned in under 60 ms that isn't a short function word was not said (a parenthesis, "(talk into the dry toilet)", was skipped and had to be re-recorded as a sentence). Write parentheses as sentences before recording. Eleven v4 billed 0.44 credits a character this way. A line where another character's words are quoted inside the hero's narration ("Shoes squints at it. \"Keep it, D-14.\"") can be a line in parts, each in its speaker's voice. And `voice.py --report` doesn't see a hint with neither `nudge` nor `voice`: read every view's `hints` before you call a game fully voiced.
- **Footsteps come from the shared library or your own recording, never from code-made noise** (the owner, Jan 2 2027: "maybe just have the engine include a variation that we record now and agents can use any of them"). `tools/sounds/footsteps/` holds recorded steps on fifteen surfaces (grass, dirt, gravel, cobbles, stone_flags, wood_boards, creaky_boards, carpet, tile, sand, snow, mud, leaves, shallow_water, metal_grating; 6-8 each, mastered to -24 LUFS, listed in its `index.json`). In the generator, `advkit.footsteps.use_surface(SCN, "wood_boards")` copies a surface's steps into `audio/steps/` (the package stays self-contained) and returns the block for `character.footsteps`; give each floor that sounds different its own surface in `walk_area.footsteps` (`use_surface(SCN, "carpet", volume=0.35)`). A floor the library lacks (straw, ice, a ship's deck): record one 5 s take of someone walking with `advkit/soundgen.py` (about 17 credits: "Footsteps on … : one person walking at an even, unhurried pace in soft-soled leather boots, close-mic, dry, each step distinct with a short gap, no music, no voices, no ambience") and cut it with `advkit.footsteps.cut_steps()`, then master each step at -24 (`advkit.audio.master(..., short=True)`). `sfx.footstep()` is a stand-in only.
- **Room beds from free recordings**: keep the original in `audio/source/` under its creator's name and number (`cough_owlstorm_151217.wav`) and build the bed in `scripts/make_audio.py` with ffmpeg. A one-shot such as a cough becomes "down the tier" with `highpass` and `lowpass` (duller, thinner), `aecho` (a concrete corridor) and `adelay` to place it in a 30 to 60 s loop. Pitch-shift a second copy so it doesn't repeat exactly, lay it over quiet room tone, fade the loop's ends and master the bed by measuring, applying the gain and limiting (`advkit.audio.master(src, dst, -20)`, or `tools/sfx.py`'s mastering): ffmpeg's one-pass `loudnorm` misses by up to 9 dB on short clips. Levels: the loudness table below. Credit the recording in `metadata.credits` and `audio/CREDITS.md`, even CC0.
- (Follow the Water and the Marguerite, Dec 22 2026) **Read a loop's wrap from the finished file, and make beds long.** A panel heard a click at every wrap of the Marguerite's beds and music though each loop was seamless as an array: the mastering limiter delayed every file by 5 ms (fixed in `advkit.audio.master`). Check every bed and music loop with `advkit.audio.wrap_report(path)`/`wraps_cleanly`. A room bed heard for minutes should run 40 s or more: a sound generation is at most 30 s, so lay a second take after the first (`advkit.audio.joined`), and hold down a groan that comes round once a loop (`advkit.audio.steady`). Measure every take before installing it and reject what measures wrong (one Follow the Water bed came back as a single 7 kHz cicada whine flat to 0.4 dB; a crackle went silent after a second). ElevenLabs Music takes: `tools/advkit/musicgen.py` with a spec JSON, like `soundgen.py`.
- (Follow the Water round 22, Dec 23 2026) **A long bed must not bring its calls back.** A take re-cut in big pieces (2.5 s) still plays each bird, drip or crackle twice a loop, and the panel heard it (0.5-0.6). Re-cut with small jittered pieces drawn from anywhere in the take, never one holding a call: `advkit.audio.regrained(take, sr, grain=0.8, crossfade=0.15, jitter=0.4, seed=…, avoid=advkit.audio.calls(take, sr))`. `audio.py --check` warns on a room bed whose `self_correlation` (each call's 1.5 s of bands matched against the rest of the loop, the median best) is 0.5 or more; a take that repeats its own call (a frog croaking one croak) reads high on its own and wants a new take. Cut a music loop as long as its take allows (`loop_point` at more beats, the wrap read clean).
- **Recorded music that loops without a jump**: a generated piece plays on past its last bar and often fades out, so `<audio loop>` restarts it with a hiccup. Cut it with `advkit.audio.seamless_loop(src, dst, bpm=70, beats=64, crossfade=1.0, lufs_target=-23)`: it finds the beat near the end that sounds most like the opening, blends the opening with what followed the cut, and masters it (The Harvest's score, `scripts/install_music.py`); `audio.seam_steps(loop, sr)` reads the seam for a click or a gap. Give it the piece's real tempo and a whole number of bars.
- **No audio yet** is fine: leave the fields out. Name a clip only once it exists (the validator errors on missing files).

**The loudness table** (the one source; every other doc points here; `tools/advkit/audio.py` `TARGETS`). "Heard" is
the file's loudness plus the gain the player plays it at (20 x log10 of the volume). A level is right when it is right
as heard: Tilly's rain bed was mastered "right" at -30 and nobody could hear it under music played at 0.2.

| Role | Master the file to | The player plays it at | Heard (checked) |
| --- | --- | --- | --- |
| Voice | -16 LUFS | 0.9 | -18 to -15.5 |
| Radio or comms line | -25.5 | 0.9 | -28 to -24 |
| Effect (`play_sound`, `setting.sounds`, keypad keys) | about -18 (-23 to -15) | 0.5 | -29 to -21 |
| Room bed | about -20 alone, about -30 under music | 0.35 | -40 to -28 |
| Music | -20 to -26 | `music_volume` (default 0.3; about 0.2 to 0.35) | -38 to -28 |
| Footsteps | -24 (`sfx.save_short`) | their `volume` (0.2 to 0.5) | -42 to -27 (keep steps under everything; the owner halved The Harvest's as too loud) |

Check it: `python3 tools/advkit/audio.py --check adventure.json` measures every sound the game plays and exits 1 when
one is off the table (put it in `make.py check`, as Tilly does).

**A bed under music starts at the table's under-music level** (about -30), and when the owner judges it, offer two levels in one ask (an A and a B clip, say -25 and -22), not one level per round. Tilly's rain went -30 (unheard), -22, -19 and back to -25 LUFS (heard -34, the owner's call) over four rounds that one A/B ask would have settled.

**A voiced hero moves her mouth.** Which way depends on the hero:
- **A painted hero, or any face big enough to read** (Tilly): a 4-shape talking sheet blended onto the idle frame and cut down to `talk_overlay` mouth patches (The Showcase Recipe → Talking; `advkit.sprites.talk_overlay`). Never the drawn oval mouth on a painted face: it reads as a smudge.
- **A small pixel-art hero** (a face a few game pixels across: Blackmarsh's Gus, the Marguerite's Ida): a mouth drawn by code, `advkit.sprites.drawn_mouth_overlay`, on the `idle` and `walk` sets' row that faces us (`talk_overlay` with `directions: ["down"]`, one point per column at the middle of the closed mouth, measured on the sheet at 14-24x), and on every pose he speaks from with his face showing (lying on a bunk, kneeling, bent at a slot; the pose object's `sprite.talk_overlay`, no `speaker`, so it follows his own lines). Find the walking row's points by matching the standing head into each walking frame (Blackmarsh's `build_gus_talk.py`), so a redrawn walk keeps its mouth. Composite the open shapes on a copy of each frame and look at 10x before you ship them; a point on a pixel already dark (a profile's lip line) opens nothing. (Plain `mouth` points also work, with no art at all.)

Set `character.lip_sync: "always"` (the house standard: the hero always talks on screen, Ground Rule 27) so the asides to the player move it too; the default moves it only for lines in quotation marks. Pair it with `character.talk_facing: "camera"` and draw the talk art facing us: he turns to the camera from his side or his back for each line of his. A voice no line names (a death card's, a patrol warning's) never moves it; only the opening's `setting.sounds.intro_voice` does.

**Everyone else who speaks on screen moves their mouth too** (Ground Rule 26). Give the object sprite that draws a person `speaker` (their lines' `speaker`; a list, or any name their `setting.speakers` entry shows, for someone with two names) and mouth art. A person's lines are said out loud by default, so their mouth moves on every voiced line of theirs unless the line has `lip_sync: false`; the hero's stays still on them. In a pixel-art game draw the mouth by code, no new picture: measure the middle of the closed mouth on each column of the sheet (crop the face at 8x with a grid; the row just under a moustache or the lip line), then

```python
from advkit.sprites import drawn_mouth_overlay
_, spec = drawn_mouth_overlay("sprites/tito.png", 57, 61, 4, [(28, 17), (28, 17), (28, 17), (23, 17)],
                              width=3, shapes=3, out="sprites/tito_mouth.png")
spec["file"] = "sprites/tito_mouth.png"
tito_sprite["sprite"].update(speaker="tito", talk_overlay=spec)
```

(width 3 and two open shapes on a face about 8 pixels wide; 4 shapes add a three-pixel opening with a lip for a bigger face). Screenshot one open mid-line at 200% next to the hero: it must read as a mouth, on the grid, in the face's own colours.


### Music and Effects From Code

A builder rarely has a composer or a sound library on day one. Don't ship a silent game: **write the stand-ins as code**. Real recordings can replace them later, file by file, at the same paths. Two repo tools do the work. Both need Python 3 with NumPy, and ffmpeg.

**Music: `tools/chiptune.py` renders a song written as JSON.** Its voices are AdLib-style two-operator FM: `bass`, `pluck`, `harmonica`, `lead`, `brass`, `organ`, `pad` and `bell`, plus the drums `kick`, `snare`, `brush` and `hihat`. Keep one file per cue in `audio/songs/`:

```json
{
  "_about": "Cell by day: a slow, lonely bass line under a tired harmonica. A minor: Am Am F E | Am Dm E Am.",
  "tempo": 80, "loop": true, "loudness": -22,
  "tracks": [
    { "voice": "bass", "volume": 0.9, "repeat": 2,
      "notes": "A1:1 E2:1 A2:1 E2:1 | A1:1 E2:1 A2:1 G2:1 | F1:1 C2:1 F2:1 C2:1 | E1:1 B1:1 E2:1 G#1:1 | A1:1 E2:1 A2:1 E2:1 | D2:1 A2:1 D2:1 F2:1 | E1:1 B1:1 E2:1 B1:1 | A1:2 E1:2" },
    { "voice": "pad", "volume": 0.22, "repeat": 2,
      "notes": "A3+C4+E4:4 A3+C4+E4:4 F3+A3+C4:4 E3+G#3+B3:4 A3+C4+E4:4 D3+F3+A3:4 E3+G#3+B3:4 A3+C4+E4:4" },
    { "voice": "harmonica", "volume": 0.5, "pan": 0.2,
      "notes": "r:32 | r:2 E4:1 A4:1 | C5:2 B4:1 A4:1 | A4:3 r:1 | G#4:2 E4:2 | r:1 E4:1 A4:1 B4:1 | C5:1 D5:1 C5:1 A4:1 | B4:2 G#4:2 | A4:3 r:1" }
  ]
}
```

```bash
python3 tools/chiptune.py adventures/<id>/audio/songs/music_cell.json adventures/<id>/audio/music_cell.mp3
```

Notes are written `pitch:beats`. `r` is a rest, `x` is a drum hit, `A3+C4+E4` is a chord, and `|` only marks bars for reading. The tool wraps ringing notes round the loop's seam, and sets the loudness exactly (measured, then a gain and a limiter).

How to write a cue that works:
- **Start from a chord progression of eight bars**, one chord per bar: `Am Am F E | Am Dm E Am` (lonely), `C Am F G` (hopeful), `Am F Dm E` sped up (danger). Every track adds up to the same number of beats.
- **Bass:** the chord's root on the beat, with the fifth and the octave between.
- **Pad:** the chord itself as a held note, quietly (volume 0.15 to 0.25).
- **Melody:** use chord tones on the strong beats and leave rests, so a melody has room to breathe. Bring it in on the second pass (`r:32` first), so the loop doesn't wear out.
- **Moods:**

  | Mood | Tempo | Instruments |
  | --- | --- | --- |
  | Lonely | 70 to 85 | bass, pad, harmonica or lead |
  | At night | half tempo | bass and one high held note |
  | Hope | 90 to 100, major key | a `brush` snare on beats 2 and 4 |
  | Chase | 130 to 150 | bass in eighth notes, `hihat` eighths, `kick` and `snare` |
  | Win jingle | | 4 to 8 beats with `"loop": false`: a brass arpeggio up to a held tonic, a `bell` on top |

- **One theme for the whole game.** Write it once, then vary it per room (speed, key, instruments), so the score holds together.
- **Loudness:** music under room sound sits at -22 to -26 LUFS, the win jingle at -16. Set `setting.music` (the default) and view `music` (per room; the same file carries on between rooms without restarting), with `music_volume` about 0.35.
- **You can't hear it, so check it.** Look at a spectrogram (`ffmpeg -i x.mp3 -lavfi showspectrumpic=s=1200x400:fscale=log:stop=2000 spec.png`) to see the notes. Measure the loudness with `chiptune.loudness(path)`. Then ask the human to listen, and change notes rather than adding layers.

**Effects and room beds: `tools/sfx.py` is a library of recipes.**
- **Effects:**
  - `clank()`: slot, latch, tray.
  - `slam()`: heavy door.
  - `knock()`: pipes, a wall.
  - `flush()`, `rasp()` (a saw), `buzz()` (a drone or motor going over), `servo()` (a camera or machine turning), `snap()` (a lock giving) and `drip()`.
  - `chime()`: pickup.
  - `brass(notes)`: a score sting going up, a death sting going down, with `vib=`.
- **Beds:** `hum()`, `wind()`, `hiss()`, `throb()`, `fan()` and `running_water()`.
- **Putting a bed together:**
  - `at(sound, start, loop_secs, gain, far=True)` places a one-shot in a loop and wraps it round the seam. `far=True` puts it down a corridor.
  - `bed()` sums the layers.
  - `load(path, start, end, pitch)` brings in part of a real recording.
  - `save(x, path, lufs, loop)` masters it: effects at about -18 LUFS, beds at -30 under music (about -20 in a room with no music; Sound and Voices has the targets).

An adventure's `scripts/make_audio.py` is a short list of these calls. Blackmarsh's (`adventures/blackmarsh/scripts/make_audio.py`) builds six room beds, eleven effects and five music cues in 25 seconds:

```python
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..', 'tools'))
import sfx
L = 45
rattle = sfx.load('audio/source/fence_rattle_fartmuffin_571421.mp3', 0.1, 3.2)    # a real CC0 recording, first 3 s
sfx.save(sfx.bed(L, [sfx.wind(L), sfx.at(rattle, 6, L, gain=0.9)]), 'audio/ambient_yard.mp3', lufs=-30, loop=True)
sfx.save(sfx.clank(), 'audio/slot_clank.mp3', lufs=-18)
```

**Wire effects to their moments from the generator, not by hand.** Tag the moment where you write it, `M("I flush. It roars…", sfx="flush")` or `SHOW("drone", sfx="drone_buzz")`, and let the helper add the `play_sound` effect. Blackmarsh started with a cue table that matched words in the text (`says("I flush.")`); it works, but rewording a line silently drops its sound. If you use a table, print every cue that matched nothing on each build. A cycle's phases take a `sound` too (a camera's motor on every turn).

**What a game needs**, room by room: a bed for every view, so no room is silent. Then the moments the player causes (doors, the thing that changes), pickup, score, death and win (`setting.sounds`: `item_pickup`, `score`, `death`, `win`), and one music cue per mood. Write the list into the runbook doc with what is real and what is still a stand-in.

---

## 5. Coordinate System

### The 960×720 Space

All positions in the JSON use a **960×720 coordinate space**. Origin is top-left (0,0).

- Object `position` = **top-left corner** of the clickable hotspot box
- Character `x, y` = **bottom-center** of the sprite (feet position)
- The viewport renders at **960×540** pixels
- Scaling: `SCALE_X = 1.0`, `SCALE_Y = 0.75`

### Converting From Image Pixels to JSON Coordinates

If your background image is 1920×1080:

```
json_x = image_pixel_x × (960 / 1920) = image_pixel_x × 0.5
json_y = image_pixel_y × (720 / 1080) = image_pixel_y × 0.667
```

General formula:
```
json_x = image_pixel_x × (960 / IMAGE_WIDTH)
json_y = image_pixel_y × (720 / IMAGE_HEIGHT)
```

### Bounds Rule

Every hotspot must fit inside the coordinate space:
```
position.x + size.width  ≤ 960
position.y + size.height ≤ 720
```

### Positioning Workflow

1. Open the background image in a viewer and note pixel coordinates of each interactive element
2. Apply the conversion formula
3. Run the dev server (`cd client && npm run dev`)
4. Enable debug mode (the **Debug** button in the title bar, or open `http://localhost:5173/?debug`; `?dev` adds the dev panel) — shows colored hotspot outlines. `node tools/preview-hotspots.mjs <adventure.json> <view_id>` draws the same boxes on a PNG without running the game
5. Adjust positions until hotspots align with the painted art
6. Navigation hotspots should cover the visible doorway/passage in the art

---

## 6. Ambient Lighting (Optional)

Add dynamic glow effects per view:

```json
{
  "id": "lab",
  "background_file": "backgrounds/lab.webp",
  "objects": ["..."],
  "ambient_lighting": {
    "lights": [
      {
        "x": 0.5, "y": 0.3,
        "radius": 0.2,
        "color": [0, 255, 100],
        "pulse_speed": 1.5,
        "pulse_amount": 0.3,
        "alpha": 0.15
      }
    ],
    "flicker": true
  }
}
```

- `x, y` are normalized (0-1), NOT 960×720 coordinates
- `radius` is a fraction of the viewport's larger side (0.1–0.3 is typical)
- `color` is [R, G, B] (0-255)
- `pulse_speed`: oscillation frequency (cycles per second)
- `pulse_amount`: how deep the brightness pulse is (0-1)
- `alpha`: base opacity of the light overlay
- `phase` (optional): offset so lights don't pulse in sync
- `pulse_speed` and `pulse_amount` are required on every light: a missing one turns into NaN and breaks the lighting canvas (`tools/validate-adventure.mjs` flags it)

---

## 7. Win and Lose Conditions

```json
"win_conditions": [
  {
    "id": "escaped",
    "description": "You escaped the building!",
    "conditions": [{ "type": "flag_is", "flag": "escaped", "value": "true" }]
  }
],
"lose_conditions": [
  {
    "id": "caught",
    "description": "The guard found you.",
    "conditions": [{ "type": "flag_is", "flag": "caught", "value": "true" }]
  }
]
```

The engine checks these after every interaction (and after each `delay_then` batch). When one is met, the game shows a win/lose screen with the `description`. Win conditions are checked first. An entry without `conditions` is only documentation.

The other way to end the game is a `game_over` effect on the action itself, which is usually clearer: `{ "type": "game_over", "result": "win", "title": "Free!", "reason": "You step out into the dawn." }`. `title` is the heading, `reason` the text under it, and an optional `sound` replaces `setting.sounds.death`. Every death should have a fair warning first (a LOOK that says it's dangerous) and its `reason` should hint at what to do instead.

---

## 8. Phases (Optional)

Phases divide the game into stages that change world behavior:

```json
"phases": [
  {
    "id": "exploration",
    "name": "Exploration",
    "starts_when": [],
    "on_enter": [
      { "type": "message", "text": "You begin exploring the house." }
    ]
  },
  {
    "id": "escape",
    "name": "Escape",
    "starts_when": [{ "type": "flag_is", "flag": "alarm_triggered" }],
    "on_enter": [
      { "type": "message", "text": "Alarms blare! You need to get out NOW!" }
    ],
    "killer_overrides": {
      "check_interval_seconds": 15,
      "noise_threshold_investigate": 3
    }
  }
]
```

The engine starts in the first phase and shows each phase's `ambient_text` while it is active. It does **not** evaluate `starts_when` yet, so move between phases explicitly with `{ "type": "advance_phase", "phase": "escape" }`. `killer_overrides` are for the planned killer AI.

### The `set_character` Effect

Dynamically change the character during gameplay:

```json
{ "type": "set_character", "sprite_set": "scared", "facing": "left" }
```

Useful for: changing pose after a scare, switching to a crawling animation in vents, showing a disguise.

---

## 9. Design Doc Format

Create a `design.md` alongside your adventure.json. Structure it like this:

```markdown
# Adventure Title — Design Documentation

## Story Synopsis
[2-3 paragraphs: who is the player, where are they, what happened, what's at stake]

## Act Structure (if multi-act)
| Act | Name | Setting | Views | Duration |
|-----|------|---------|-------|----------|

## Image Descriptions & Generation Prompts

### How to Use These Prompts
[Brief tips for the AI image tool you're targeting]

### View 1: `backgrounds/filename.webp` — [Description]
> **Gemini Prompt**: `[complete ready-to-paste prompt following the formula]`

### View 2: `backgrounds/filename.webp` — [Description]
> **Gemini Prompt**: `[complete ready-to-paste prompt]`

[... one entry per background]
```

The key is that every background image has a **ready-to-paste prompt** in the design doc. This makes regenerating or improving images trivial — just copy the prompt and paste into Gemini.

---

## 10. Registration & Testing

### Play it (no registration)

The Play page lists the built-in adventures (`adventures/manifest.json`, the owner's call); a new one is not added to
it. Put the folder in `adventures/` and open it by its id on the dev server:

```text
http://localhost:5173/?play=my-new-adventure          # add &dev for the dev panel, &skipIntro to skip the opening
```

Share it as a package: `node tools/pack-adventure.mjs adventures/my-new-adventure` writes `packages/my-new-adventure.zip`
(players drop it on the Play page), and `node tools/publish-workshop.mjs adventures/my-new-adventure --dry-run` runs the
Steam Workshop gates (the validator, the soft-lock proof, the pack) before a real publish (docs/STEAM.md).

### Run and Test

```bash
cd client
npm install      # First time only
npm run dev      # Start dev server at http://localhost:5173
```

Open `http://localhost:5173/?play=<id>` and play through. Hot-reload is active: rebuild, save, refresh.

### Debug Mode

Click **Debug** in the title bar (or add `?debug` to the URL; `?dev` also opens the dev panel and skips the intro) to toggle debug mode:
- Shows colored outlines on all hotspot boxes
- Gold borders = regular objects
- Red borders = navigation objects (blue on hover)
- Essential for verifying hotspot alignment with background art

`?view=<view_id>` starts the game in that view.

### Type Check

```bash
cd client && npx tsc -b
```

### Validate and Prove Solvable

```bash
node tools/validate-adventure.mjs adventures/my-adventure/adventure.json
node tools/softlock-search.mjs adventures/my-adventure/adventure.json --goal win
```

Both take any path, so you can check a package before it is registered or while it lives outside `adventures/`.

The validator catches duplicate keys, `use_item` without `item`, object IDs used as item IDs, dangling references, missing assets, malformed lights, off-screen pickups and mis-ordered hints. It also catches the first-try mistakes reviews keep finding: a line whose voice was recorded for other words, a voiced line cut off by the next one, state changes inside a chained delay, a pixel-art game off its grid, and deaths in a gentle game (`metadata.audience: "young"`). The soft-lock search explores every reachable state with the real engine and reports any state from which the goal can't be reached.

**The lint checks** (warnings, one module each in `tools/lint/`; each was a first-try mistake a build made by hand):

- **Unknown keys and types.** A key the engine doesn't read (`"walkarea"`, `walk_to` on a view, The Harvest's `room_animation`) or an effect or condition `type` it has no case for does nothing, silently: the warning names the node, says "did you mean …" and groups repeats. The known keys come from `client/src/engine/types.ts` (`tools/schema-keys.json`; after changing types.ts run `node tools/lint/schema-keys.mjs`, and the test fails until you do). Keys only a tool reads (`edge_ok`, `metadata.audience`) are listed in `tools/lint/schema-keys.mjs`.
- **Exits answer the same verbs.** Players learn doors in the first room. A door that walks through on Hand only, or answers Move only under some conditions (no unconditional Move with a line of its own, "It's locked.") while the others always do, is flagged. A Hand that asks first or changes the story (sleeping in a bunk) is an action, not a door.
- **A fair hunt** (Ground Rule 18). For every room a patrol sweeps: a hiding spot that answers it (a Hand whose `when` has `patrol_near` on this patrol, first on the object, running `start_hiding`) or a Move out to a room it isn't in by then (its timing is checked), a stop's `safe_when` or a sensing stop; `warn_seconds` of 6 or more; a view hint whose `when` has `patrol_near` (the danger first); and no `game_over` straight in `on_caught` (let the first catch go, like The Harvest's `drone_grace`).
- **Names the hero can't know yet** (opt-in). `"metadata": {"lint": {"reveals": {"Curator": "curator_glimpsed"}}}`: every line that names the Curator must sit on a path that makes `curator_glimpsed` certain (its `when`, a `conditional_effect`, a choice's `when`, a `set_flag` before it, or every way into its room). The line that introduces the name sets the flag first.
- **A pose fits where it plays.** A `play_pose` sprite more than 20% off the hero's height where he stands (frame_height × scale against his, times the floor's depth at the `walk_to`), or anchored more than 30 units from the `walk_to` (first and last steps), makes him grow or jump. Check it by eye with `preview-hotspots.mjs --pose`.
- **Look ranges, across the board** (`tools/lint/look-range.mjs`, quiet until the adventure uses `look_range`). A small detail (60 units or less on both sides) that answers Look in a walking room with no range, a big thing (320 on a side, or a quarter of the picture) that inherits a default, and a range the engine ignores (an exit, `walk_to: false`, only in close-ups).
- **Lines no one can get** (`tools/lint/shadowed.mjs`). Interactions are first-match, hints last-match, so a copied Look [bribed] after the object's own Look [bribed] never plays, and a generic hint after a specific one hides it (Blackmarsh, rounds 9-10: voiced lines the validator counted as used). It warns on an interaction whose conditions are a superset of an earlier one's with the same verb (and item), and on a hint whose conditions are a superset of a later one's; `all_of` is opened, `any_of` and negations are compared whole, so it never cries wolf. When a person answers like the thing he stands at, build the list with `advkit.adventure.answers_like(own, copied)`: it leaves out the copies his own interactions already beat (`drop_shadowed` cleans any list).
- **A reworded line that lost its voice.** Voices attach by exact text, so adding a phrase to a recorded line silences it and leaves its clip unused. The validator (and `voice.py --report`) pairs each unused clip with the silent line it was recorded for (difflib ratio 0.75 or more) and says `reworded: "<old>" (clip X) is now "<new>"`: put the recorded words back and say the new words as their own line (voiced again at once), or re-record.

**The checks to run before a first look** (none needs eyes except the last; put them in the adventure's `make.py check`):

```bash
node tools/validate-adventure.mjs <adventure.json> --showcase     # + the showcase bar: fallbacks, sounds, music, moving things, lights, card, voiced win and payoffs; runs check-pixel-art.py and audio.py --check (errors)
node tools/softlock-search.mjs <adventure.json> --goal win      # or in milestones (below)
python3 tools/advkit/voice.py --report <adventure.json>          # what is voiced; 0 reworded since recording
node tools/playthrough/route-check.mjs <adventure.json>          # the winning route replayed in Node: fails at a step a player couldn't take, or with no win
python3 tools/check-pixel-art.py <adventure.json>               # pixel-art games: every picture in whole, hard game pixels
node tools/preview-hotspots.mjs <adventure.json> <view> --check --mask <floor mask> --clean --ghosts   # every walking room
node tools/check-docs.mjs                                       # when you changed a guide: no retired facts left
```

**When to run the proof (owner, Dec 22 2026).** A big game's proof takes hours and slows a shared machine, and most changes can't affect solvability. So:
- **Run it only when a segment is stale.** `make.py check` (or `softlock-search.mjs … --milestones --cache <file> --cache-status`, a second) says per segment proven or STALE. Stale means the puzzle logic changed. The fingerprint (`tools/softlock-fingerprint.mjs`) reads only what the search reads: conditions, effects that change state, items, combinations, exits, events, dialogue choices and the shortcuts. Art, words, voices, positions, hotspot boxes, `walk_to`, staging, a look-only thing and an interaction that only speaks, plays a sound, animates, zooms or poses never need a proof (positions count in a view with floor zones). A one-room game with no shortcuts proves in seconds: run it whenever the logic changes.
- **Estimate first** (owner, Dec 22 2026: "only do those really long-running proofs when you absolutely need to"). Before a full proof, estimate its cost from the game's last recorded state count and time (docs/HISTORY.md, the proof log) and decide whether it is needed now.
- **Quick proofs can run.** A proof that takes minutes (Halfmoon, Tilly, As Big, the Millpond) may run whenever the logic changed.
- **Long proofs wait for 9.5.** A proof of an hour or more (Blackmarsh, Follow the Water, the Marguerite) runs only when the game reaches a 9.5 panel average, or before a release or a Workshop publish, detached (`nohup … &`); that round's fixes then cover anything it finds.
- **Between those, `route-check.mjs <id>` is the guard.** It replays the winning route in seconds and runs after every change. A panel round never waits for a long proof and is not marked unfinished for lacking one.
- **New functionality in a long game gets a partial proof (owner, Dec 22 2026: "we're just polishing and verifying animations … anytime we introduce full-on functionality, we can do a partial proof")**: polish (art, staging, animation, words, voices, positions) needs none. A new puzzle, item chain or gate gets a proof of just its part: the one `--milestones` segment that holds it (`--order a,b`), or a `--goal flag:<its flag>=true` search from the nearest shortcut (`--from-dev-skip --dev-skip N`), capped with `--max` and `--time-budget`; the whole-game proof still waits for 9.5.
- **A change to the soft-lock tool itself is different:** it is still checked with its own cross-checks (`--no-fold`, `--check-por`) and its tests.
- **One heavy proof at a time.** Check `free -g` and `pgrep -f softlock-search` before you start one.

`--showcase` warnings are the Ground Rules as checks (6, 13, 15, 18): every one is a thing a reviewer marked down. Fix them or say in the design doc why they don't apply. It also runs the two media checks a screenshot can't make, and their failures are **errors**, so a green showcase gate means they pass: `tools/check-pixel-art.py` in a pixel-art game (Blackmarsh's ending marsh once shipped at 64% flat blocks past a green validator) and `tools/advkit/audio.py --check` (every sound on the loudness table as heard; about a minute). `--no-media` skips them for a quick run. It also prints **the Showcase Recipe as a checklist** (`tools/lint/showcase-checklist.mjs`): pass or fail for every recipe item a machine can check (the opening, poses, idle, an even-cycle walk and talk sets, a look range on small details, a floor mask for every walking view, a Hand on a person or creature that answers with a line plus a sound or pose, mouths for `lip_sync`, a keypad's `reference.when`, the points, the voiced walk-out win (a `traverse` that leaves into the win), music, footsteps, chimes, CC BY credits, the card, the cover and its hover loop; each fail is also a warning), and the items only eyes and ears can judge (contact, the win card against its painting, painted facts, footsteps against the floor, the combination left to the player, the voiced winning route) with how to check each, which become the tour's `expect` stops.

**Accept a warning by class and count, then check with `--strict`.** A showcase's `make.py check --strict` must fail on any new warning (Blackmarsh, round 10: a reworded line lost its voice while the check said "All steps passed"), yet some stand for a reason only the owner can remove (a portrait, a take not recorded yet). Accept those by **class and count**, each with why, in `metadata.lint.accept` (declared in the generator): `{"choice-voice": {"count": 16, "why": "owner ask: Gus's \"Not yet.\" takes"}, "portraits": {"count": 1, "why": "owner ask: Tank's portrait"}}`, or pass the same JSON as `--accept '<json>'` (it wins over the file's). `node tools/validate-adventure.mjs <adventure.json> --showcase --strict` then exits 1 on a warning of an unaccepted class, on a class whose count rose (one more silent choice is a new problem, not the old one), and on a **stale** entry that matches no warning (remove it the day its reason goes; a list of regexes once kept "the hover loop" accepted long after it was filmed). A count that fell prints a note to lower it, so the list only ratchets down. Every warning's class and count are printed with `accepted`/`STRICT` lines; `tools/lint/accept.mjs` says how a warning gets them (its leading label, `choice voice: 16 …` → `choice-voice` 16; a few named ones such as `payoff-voice`, `unused-files`, `flags-never-set`; `other` as the last resort). A `--showcase` class isn't stale in a run without `--showcase`.

**Arrival spots and range approaches are stand spots too.** The stand-spot lint (`tools/lint/stand-spot.mjs`) checks where he ends up, not only for a Hand or a use: every `set_view` into a walking room (its `at`, or the room's own character spot when it has none; from a Move, a dialogue choice, a delay, a pose's or `traverse`'s `then`, an event) and every Look or Talk with a `look_range`/`talk_range` that walks him up (from the room's start spot and every arrival spot, on the engine's own path) warn when his figure covers over a quarter of a person or prop at his depth. Blackmarsh, round 10: the walk-outs to the yard, showers and chow hall had no `at`, so Gus walked in on top of people; give every walk-out an `at` on open floor. Move the spot onto open floor clear of every person, give the thing a `walk_to` beside it (a range walk heads for it), or accept one with why in `metadata.lint.stand_spot`: `"arrive:<view>:<x>,<y>"`, `"look:<id>"`, `"talk:<id>"` (or the object id for all of its spots). It checks every sprite that can show in the room, not only the one clicked: one shown later (`show_object`, `visible_when`, `visible_with`: Halfmoon's dry matches were taken standing on the eating cat) and one where a `move_object` leaves it. Set `metadata.lint.stand_spot_hides: true` in a new game: it also warns when a Hand/use spot puts him in front of a person or a changing sprite farther back (Halfmoon's schooner in the window, hidden behind the keeper's head at the clock's payoff); accept one with `"hide:<id>"`.

**Dialogue is only what people say (owner, Dec 2026).** A line someone speaks holds only their words, with `message.speaker` set (and their portrait where one exists): never `"Suit yourself." His keys jingle off down the tier.` but `"Suit yourself."` and a sound (keys, a lock, a lighter, a slot clank). What the narration carried goes into the sound, the speaker's own words, or (rarely) a separate short line from the hero. Gus's first-person narration and reported speech in his own voice ("From next door," he said) are fine; so are notes read out. Record each speaker's part as its own take (`voice_cues.json` parts), so a line can later lose its narration by rebuilding the clip from the speaker's takes alone, with no new recording (Blackmarsh's install_voice.py; `start`/`end` trim a take, found with `ffmpeg -af silencedetect`). It also keeps the hero's mouth still on other people's lines (`heroMouthMoves`: a `speaker` or portrait that isn't `character.name`).

**Portraits say who is talking.** In a game that shows portraits, the validator warns on a speaker (a line's `speaker`, else its portrait's `name`) who has a portrait on some lines and not others, or none while the others have one (Ruiz talked bare while Preacher, Kroll and Dunleavy had faces). The hero, a tannoy or a narrator may speak unseen by design: list them in `metadata.lint.no_portrait` (`["Gus"]`).

**Faces big enough to read; one character, one description.** A sprite that is a character's face (its id or name has the word "face") under about 24 units tall or wide warns unless every line that character speaks has a portrait (ART_GUIDE → Pixel-Art Games). And once a character's look is settled by its sprite and its first lines, declare what no line may say about it: `metadata.lint.characters: {"keth": {"names": ["Keth-Vari"], "objects": ["caged_prisoner"], "forbid": ["four-armed", "four hands"]}}` (The Harvest's Keth-Vari is drawn with two long hands upstairs and was "four-armed" in the Warren). Declare it in the generator that writes `metadata`.

**Sprites are lit like their room.** A figure painted in daylight and dropped into a moonlit cell or a dark vent looks pasted on (The Harvest, round 7: only the Art Director's eye caught it). The validator compares every sprite, and the hero over each floor, with the painting around it through the room's `sprite_filter` (or the sprite's `filter`), and warns when it is more than half again as bright or carries the opposite colour cast, one warning per picture with the rooms it happens in. Fix it with the view's `sprite_filter` (`"brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)"` for moonlight), or `filter: "none"` on something that gives off its own light. Clean, flat sprite art with an even outline on a brushy gouache room reads as a sticker even when it is lit right (Tilly, round 15: the AI Skeptic's first screenshot): `setting.sprite_grain` (about 0.35) lays a paper grain over every sprite; judge it in the game, since 0.6 already looks dirty on a face.

**Tour stops prove their moment.** In `tour.json`, a stop named `death-*`, `pose-*` or `win-*` (or with `"kind"`) carries an `expect`: `"game_over": "lose"` and a `"reason"` substring for a death, `"game_over": "win"` for the win, `"pose"` and `"heroes": 1` for a pose (`heroes` counts the character unless he hides plus every pose of his that shows; `"hero_match": "^gus_"` names poses the engine can't know, shown with `show_object`). Without one the tour fails (`--lenient` only warns). A `line` must be said by the stop itself: one left on screen from the load doesn't count. Blackmarsh's round 8 tour passed with a refusal line where a death should be and a double Gus; these catch both. **Stage any state and wait until it shows**: `"dev_skip": N` starts the stop from a milestone, and `"wait_for": "sprite:<object>"` (or `"widget"`, `"dialogue"`, `"closeup"`, `"game_over"`) waits until it is drawn before the shot; every `visible` or `pose` id with a sprite must be drawn in the picture, not only shown by the engine (The Harvest's round 9 shots missed the cat, the drone, the keypad and a death card while the tour reported nothing). The tour is your eyes: a stop that can't prove its picture doesn't count. **Every new piece of UI gets a tour stop at the moment it appears** (a password banner, a keypad, a speaker box, a counter on the card): stage the exact beat it shows up in, not a quiet room, and read the shot for overlap. `play.cjs` and `tour.cjs` fail a shot where the subtitle, the password banner, a keypad or a HUD control cover each other (`overlaps()` in `tools/playthrough/common.cjs`), but only for the moments you shot: Tilly's round 13 banner sat over the fishing subtitle in a moment no stop had staged.

**Goals.** `--goal win` (any winning `game_over` effect, or a `win_conditions` entry whose conditions hold) is the one to use. For part of a game: `state:<object>=<state>`, `state:<object>!=<state>`, `flag:<flag>=<value>`, `item:<item>`, `view:<view id prefix>`. Every `game_over` ends a path, so a flag set in the same effects as a win can never be the goal: use `win`. Read the output as: `start state can win: YES`, `SOFT-LOCKED states: 0`, and the shortest win (the action list) as a sanity check of your puzzle chain.

**Big games.** The search stores each state in a few dozen bytes and goes layer by layer: a one-way flag, state, visibility or item (only ever set one way) can never be undone, so once every state with N of them done has been expanded, none can be reached again and that layer's visited set is freed. The result is exactly that of a plain search (every move is checked; a variable caught going back is dropped and the search restarts without it). Progress goes to stderr every million states, and the last line gives the time and peak memory. It stops at 2,000,000 states by default and then says `CAPPED` (only a lower bound: "start state can win: NO" may just mean it ran out of room), so raise the cap for a bigger game: `node --max-old-space-size=12000 tools/softlock-search.mjs … --goal win --max 400000000`. Memory is rarely the limit now (about 100 bytes per state); time is (a few thousand states a second). About two dozen independent pickups multiply the orders a player can do things in, so a four-room game can run to tens of millions of states.

**Prove a big game in milestones, with one command,** when the whole search takes too long:
1. **Pick milestones at one-way flags** that the rest of the game depends on: the kite read, the order sent, drop day.
2. **Add a `setting.dev_skip` shortcut for each milestone** that sets exactly what a player would have by then (items, flags, states, the day, the room). It is also a testing shortcut in the game (only under `?dev`); `pack-adventure.mjs` leaves it out of the package, so it can stay. A shortcut with no effects stands for the start.
   **Ship a player password at each milestone too** (`setting.passwords`, ADVENTURE_SCHEMA → Passwords): the owner asked for SNES-style codes in every adventure, so a player can start again from any milestone he has reached. One entry per milestone: `id`, a `title` in the game's voice, a themed `code` (4-12 of A-Z and 2-9, no 0 or 1: Blackmarsh `TIN CUP`, Tilly `PEPPER`, The Harvest `KHAR 24`), `from_dev_skip: N` (or the shortcut's effects copied without its "(testing only)" messages), the points earned by then as `add_score` with their ids, and a `reveal_when` (the flag that marks the milestone) so the game shows the code when he gets there. A one-room game with no shortcuts gets codes too: replay the shortest win in the engine and read the state back (flags, object states, shown and hidden objects, glints off, scores by id). Prove each code's state: `--from-password <id> --goal win` (or the milestone segment it copies), and put the cheap ones in `make.py prove`. The validator warns when a game has milestones but no passwords (not for a `metadata.audience: "young"` game or one under 20 `estimated_minutes`), and when a `reveal_when` turns true beside a `play_pose`, `traverse` or `sequence` (the banner would wait out a moment that is still playing: set the flag in the last beat's `then` or an `AFTER`). With advkit, build each code's state with `advkit.adventure.password_from_route(adventure, route_steps, id, title, code, reveal_when)` so it never drifts from the game. **Reveal a code at a calm beat** (Blackmarsh, round 10: the first code's banner sat over the scenes that followed): a `reveal_when` that turns true on a room entry that starts a set piece (a chase, a guard's line, a cutscene) shows the banner over the action, where nobody reads it; tie it to the flag set once the moment is over and he is standing still (back in the cell, the line said), and add a `tour.json` stop there whose screenshot shows the banner readable.
3. **Run `--milestones`.** It puts the shortcuts in play order (a shortcut whose state already holds more of the others' flags comes later; say the order with `--order start,2,1,0` when the guess is wrong, as for The Harvest, whose shortcuts cover the first floor and the maze separately), then searches each segment on its own: from one shortcut to **the state of the next** (`--goal skip:N`: every flag, object state and item that shortcut sets, in its room), and from the last one to `--goal` (default `win`). It prints one table (states, soft-locked, exhaustive, shortest route, seconds, MB per million states) and exits 1 if any segment soft-locks or can't reach its goal, naming the goal facts no explored state ever reached. Each segment runs in its own process with the same heap and options (`--views`, `--exclude`, `--max`, `--ignore-meters`), `--jobs 2` runs two at once.

```bash
node --max-old-space-size=6000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --milestones --order start,4,2,1,5,0 --max 8000000 --jobs 2
node --max-old-space-size=7000 tools/softlock-search.mjs adventures/the-harvest/adventure.json --views act1 --exclude act1_v6 --ignore-meters \
  --milestones --order 3,4,5 --goal view:act1_ventilation_shaft
```

**Design the shortcuts so each segment stays under about 2 million states.** A state costs about 300 MB per million in memory in a small segment, but up to about 750 MB per million at the peak of a big day-loop segment (Blackmarsh's 5.7 million-state segments peaked at 4.35 GB; the table prints it per segment), and the search runs one to a few thousand states a second, so 2 million is ten to thirty minutes and a couple of GB. Give every segment a heap with room above its measured peak: one that ends within 5% of `--max-old-space-size` is one game change away from running out. What makes a segment big is the number of independent things a player can do in any order in it: every free pickup or one-way flag doubles it. So put a shortcut after each cluster of about eight to ten free pickups or flags, and right after a choke point (a door that opens once, a trade, a new day). The shortcut's state is the next segment's goal, so set only what a player must have by then: an extra flag or item you add "to be safe" becomes something the previous segment has to prove a player can reach (and a flag only the shortcut ever sets is left out with a note). If a change of flags breaks a shortcut, the segment before it fails: fix the shortcut, then re-run. Put the command in `scripts/make.py prove`, so re-proving after a puzzle change is one command. `--no-layers` turns the layering off (same answer, more memory; useful only to cross-check).

**A day loop needs more than shortcuts.** In a game where the clock or a schedule flag cycles (Blackmarsh's `time` and `sched`: morning, yard, chow, night), every free pickup and one-way flag combines with every hour of every day, and a segment keeps every state in which its goal is not yet met: whatever the player may still put off stays open. Blackmarsh shows the limit. Splitting the start → the kite read at "met Preacher" (a goal three actions in) left both halves over 15 million states, because Preacher can be met on day five after everything else; a first-night split does nothing there, since the kite can be read on the first morning. What did work: (1) gate the makings on knowing the plan (the soap, hair and mirror wait for Preacher's answer: "I've got no use for one. Yet."), which is fair play and cuts whole branches; (2) put shortcuts after a forced turn of the clock that closes the earlier rooms' work (the night after the shower day: 2.5 million, exhaustive); (3) make every shortcut **route-neutral**: a milestone holding the stamps (the radio back to Shoes) made every state on the Ruiz route (the radio to Ruiz) count as soft-locked, 1.6 million false alarms; the shortcut after the bribe ("bribed", which both routes reach) proves clean. Report a capped segment as "bounded, not proved", never as proved, and say what keeps it open. (4) let the search's exact reductions do the rest: a warning or first line the player may or may not have heard yet, and a conversation in progress, are not kept as states (folded first-time flags, inlined dialogues), and a flag, state or item nothing can ask about any more (Preacher's cover once the grille is cut, a per-day flag until the night sets it again) is fixed to one value (retired variables; `--no-fold`, `--no-inline`, `--no-retire` cross-check them). The clock itself is never merged: two days are never equivalent move for move, so no exact reduction can drop them; keep the per-day flags few and reset them all in the move that turns the day, and gate work on the plan, which is what shrinks a day loop. With them every one of Blackmarsh's six segments is exhaustive (Dec 5 2026, the biggest 5.75 million states, about an hour each: the game grew from 1.8 million since Dec 4, so its cap went to 8 million with a 6 GB heap): the whole game proved with 0 soft-locked states. (5) The search also skips running a move again where it commutes with the move that reached the state (partial-order reduction, on by default; the engine's reads and writes are recorded as each move runs): taking the spoon and reading the kite in either order is run once. It keeps every state (so it is exact, and the state count is the same), but about half the moves aren't run: Blackmarsh's segments run 22-35% faster. It doesn't make a day loop smaller, so shortcuts and the design rules above still decide whether a segment fits; `--check-por` runs the skipped moves too and stops on any mismatch, if you ever doubt it.

**A proof bigger than one run.** Blackmarsh's proof takes about 2.5 hours, longer than an agent's turn. Four options keep a big proof inside a run, and keep it honest:

1. **Cache what is already proven: `--milestones --cache <file>`.** Each segment is keyed by a logic fingerprint: the adventure without what no move can depend on (sprites' pictures, positions, floors, lighting, music, cards; words, voices, names and sound ids kept only as "the same as / different from" each other), plus the engine as the search runs it (its minified bundle: a comment, a type or a field only the player reads re-proves nothing), the search tool itself, the segment's two shortcuts and the options that change what is proved. A segment that matches a past exhaustive, soft-lock-free pass prints `cached (proved <date>)` instead of running; a miss says what changed (`logic`, `engine`, `tool`, `start`, `goal`, `options`). So rewording lines, recording voices or repainting a room re-proves nothing; touching a condition or an effect re-proves every segment (the fingerprint can't tell which segments a change reaches, so it doesn't guess). Keep the file next to the adventure and commit it (`adventures/blackmarsh/scripts/proof-cache.json`, which `make.py prove` passes). Each segment is written to the file the moment it passes (an atomic rewrite), so a run killed part way (a container restart) keeps every segment it finished and the rerun starts with them cached. `--hint-trail` doesn't use the cache (every trail needs its search). **`--cache-status`** (with `--milestones --cache`) only fingerprints each segment and prints `proven (<date>, N states)` or `STALE (<what changed>)` per segment and one line, `proof status: 5 of 6 segments proven`, in about a second: put it in `make.py check` so every check says whether the proof still holds (Blackmarsh's prints it; under `check --strict` a stale segment is a warning, never a failure, since the proof takes hours). The search tool's own source is in the fingerprint, so an edit to `softlock-search.mjs` makes every segment stale.
2. **Stop cleanly: `--time-budget <seconds>`** (per segment). A segment out of time reports like a capped one (`OUT OF TIME`, a lower bound, `ok so far (out of time)` in the table) and writes its stats to `--summary-json` (states, expanded, frontier, layers, states per second); `--milestones` exits 3 when a segment ran out of time and none failed. Run the long segments in the background (`run_in_background`), each with a budget that ends before your run does. **It can't resume**: the graph isn't saved, so a stopped segment starts over next time (`--resume` says so). If one segment never fits, split it with a shortcut (point 4).
3. **Profile before raising `--max`: `--profile`** prints the ten variables with the most distinct values among the stored states (`flag:chow_left 4 values`, `view 7 values`) and the pairs that multiply most (`flag:chow_left × state:vent_grille: 16 combinations of 4 × 4`), and saves all of them in `--summary-json`. **`--compare <older summary.json>`** says which variables grew since then (a whole `--milestones` summary compares segment by segment). **Never raise a cap without naming the variable that grew** and why the game needs it: Blackmarsh's segments went from 1.8 to 5.7 million states between Dec 4 and Dec 5 and the cap was raised, but nobody named what grew. A new free pickup or a per-day flag that isn't reset with the clock is usually the answer, and a design fix (gate it on the plan, reset it with the day) is better than a bigger cap.
4. **Write the next shortcut from the search: `--goal <g> --emit-skip "<label>"`.** It prints a `setting.dev_skip` entry (one effect a line) setting every tracked variable that holds the same value in every reachable state where the goal is first met, so it is route-neutral by construction. It lists what it left out: route-specific variables (with the values seen: those are the choices a later segment must still allow), retired ones, folded first-time flags, and flags and items outside the search (the goal doesn't depend on them, so only the shortest route's values are known: add the ones the next segment needs). Declare the result in the generator, never by hand in the built JSON. `--emit-route <file>` writes the shortest route to the goal as `tools/playthrough` route.json steps (a starting point for `play.cjs`; with `--from-dev-skip` it starts mid-game, and `--fair-keypads` makes it read the clue first).

```bash
node --max-old-space-size=6000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --milestones --order start,4,2,1,5,0 \
  --max 8000000 --jobs 2 --cache adventures/blackmarsh/scripts/proof-cache.json --time-budget 3000 --profile --summary-json /tmp/blackmarsh-proof.json
node --max-old-space-size=6000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --milestones … --compare /tmp/blackmarsh-proof-old.json
node tools/softlock-search.mjs adventures/blackmarsh/adventure.json --from-dev-skip --dev-skip 0 --goal view:chase --emit-skip "Skip: the chase"
```

**Check the hint trail.** `--hint-trail [file]` replays the shortest win in a fresh engine and writes a markdown table: for each step, the room, the hint the engine shows at that moment (`getHint`: the last hint whose `when` holds, its nudge first) and the action taken. It warns where the hint is **off-route** (it names none of the objects, items or next room the route uses next), **stale** (the step changed the state, but the same hint still points at the work just done), or missing (**no hint** in a room on the route). With `--milestones` it writes one trail per segment. Each warning is a place a stuck player gets no help: reorder or add a conditional hint (last match wins), then re-run. The route is the shortest one, so a hint that names a different but valid next step can be flagged; read the table before changing a hint. With `--hint-trail` the search enters a keypad code only after its clue (`--fair-keypads`, found from the flags set where the code is shown, or `--clue pad=code_read=true`; `--guess-codes` turns it off), so the trail reads the clue the way a player must.

```bash
node tools/softlock-search.mjs adventures/tilly-and-the-attic-door/adventure.json --goal win --hint-trail
node --max-old-space-size=6000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --milestones --order start,4,2,1,5,0 --max 8000000 --jobs 2 --hint-trail /tmp/blackmarsh-hints.md
```

**A day loop keeps a multi-room game soft-lock free.** If rooms open only at certain times (a yard hour, shower day), make time a flag the player moves on (a bunk: lights out, then sleep to the next morning) and repeat the schedule, so every room and every pickup comes round again. Blackmarsh does it with two flags, `time` and `sched`. Declare it with `advkit.adventure.DayLoop` (slots, a rotating schedule, flags put back each day, the status chip; tested to bring every slot-and-day gate round within one cycle): `when()` gates, `to()`/`sleep()`/`next()` move the clock, `bunk()` gives the clock-moving interactions, `gates()` each room's conditions and `status_entries()` the status chip's day plan; `day_loop()` returns all of them in one call (tools/advkit/README.md → A day loop). Blackmarsh's generator declares its loop this way.

**Keypads shortcut the shortest win.** The search already knows every code, so with a keypad its shortest win can go straight to the lock and skip the clue. To prove the clue is reachable, run it again with the clue's flag as the goal (`--goal flag:code_read=true`), or search with `--fair-keypads` (a code only after its clue). Don't gate the keypad on that flag just for the proof: a player who guesses the code should still get in.

**What it does not see.** It tracks only what can affect the goal, so "deaths reachable" lists only deaths that touch the goal's flags, states and items: `deaths reachable (0) on the way to the goal` next to a perfectly reachable death off the winning path is normal (a warned death's "warned" flag gates nothing the goal needs). A line under the list counts the moves that can end the game left outside the search; `--all-deaths` searches them too (more states, the same soft-lock and win answers), for the card's count of deaths or a review. Keypads: it tries the correct code, one wrong entry and walking away, so `on_fail` effects are explored (repeated wrong entries count too). Meters are part of its state (`--ignore-meters` leaves them out). Events run after every move as in the game, and whether each has fired is part of the state; an event that ends the game (an alarm) makes what its trigger reads count. Each event costs the state one bit, the one the engine reads: whether a `one_shot` event has fired, whether a repeatable one's trigger held after the last move. Patrols and pursuers are off, and cycles stay on their first phase, so playtest those in the browser. It cannot see screen positions: the validator warns on off-screen pickups and on a hotspot covered by a box drawn above it (`covered hotspot`), and `play.cjs --mouse` clicks the route with the real mouse.

### Common Mistakes

| Mistake | Symptom | Fix |
|---------|---------|-----|
| Object ID not in view's `objects` array | Object doesn't appear | Add ID to the view |
| `position.x + size.width > 960` | Object clipped or off-screen | Reduce position or size |
| `set_view` references non-existent view ID | "View not found" error | Check view ID spelling |
| `background_file` names a file that doesn't exist yet | Validator error, blank room | Leave `background_file` out until the painting exists (No Art Yet) |
| `use_item` interaction without `"item"` field | Item use has no effect | Add `"item": "item_id"` |
| Flag checked before it's set | Condition never true | Initialize in `flags` object |
| Interaction order wrong | Wrong message shown | Most specific conditions first |
| Closeup view missing `back_label` | Player stuck | Add `"back_label": "Step back"` |
| Object ID used where an item ID belongs | `has_item` never true; validator error | Use the item's ID |
| Unconditional hint listed after specific ones | Specific hints never show | Put the always-true hint first |
| Meter drained by a repeatable action | Search reports soft-locked states | See Pressure and Timers: one-time drains, a refill, or a fair death |
| `game_over` with `message` instead of `reason` | Death screen says only "Game over." | Use `title` and `reason` |
| Second `sprite`/`shadow` key in one object | Your edit is ignored | Edit the existing block |

---

## 11. Complete Minimal Example

This example shows the *structure* (two rooms, an item gate, a win). For tone and the patterns a one-room escape needs, copy the reference escape instead: this one uses the `response` shorthand and second-person lines, which Ground Rule 11 and Writing the Words replace with first-person `message` effects in a real adventure.

A 3-room adventure with 1 puzzle, ready to extend. It validates and plays as written, without any art: add `"background_file": "backgrounds/room_a.webp"` (etc.) to each view once its painting exists.

```json
{
  "schema_version": "1.0",
  "metadata": {
    "id": "template-adventure",
    "title": "Template Adventure",
    "description": "A starting template with 3 rooms and 1 puzzle.",
    "author": "builder",
    "difficulty": "easy",
    "estimated_minutes": 5,
    "tags": ["template"],
    "version": "1.0"
  },
  "setting": {
    "initial_view": "room_a",
    "ambient_text": "A quiet house. Something feels wrong.",
    "room_style": {
      "background_color": "#1a1a2e",
      "wall_color": "#16213e",
      "floor_color": "#0f3460"
    }
  },
  "views": [
    {
      "id": "room_a",
      "name": "Entrance Hall",
      "background_key": "room_a",
      "objects": ["cabinet", "nav_to_room_b"]
    },
    {
      "id": "room_b",
      "name": "Study",
      "background_key": "room_b",
      "objects": ["desk", "locked_door", "nav_back_to_a"]
    },
    {
      "id": "room_c",
      "name": "Garden",
      "background_key": "room_c",
      "objects": ["gate"]
    }
  ],
  "flags": {
    "has_read_note": "false"
  },
  "items": [
    {
      "id": "brass_key",
      "name": "Brass Key",
      "description": "A small brass key with ornate teeth.",
      "icon": "key",
      "examine": [
        { "verb": "look", "when": [], "then": [{ "type": "message", "text": "Engraved: 'Study'." }] }
      ]
    }
  ],
  "combinations": [],
  "objects": [
    {
      "id": "cabinet",
      "name": "Cabinet",
      "description": "A tall wooden cabinet.",
      "position": { "x": 150, "y": 200 },
      "size": { "width": 120, "height": 250 },
      "visual": { "color": "rgba(139, 90, 43, 0.3)", "label": "Cabinet" },
      "initial_state": "closed",
      "initially_visible": true,
      "interactions": [
        { "verb": "look", "response": "A tall cabinet with a brass handle." },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "cabinet", "state": "closed" }],
          "then": [
            { "type": "message", "text": "You open the cabinet. A brass key falls out." },
            { "type": "set_state", "object": "cabinet", "state": "open" },
            { "type": "add_item", "item": "brass_key" }
          ]
        },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "cabinet", "state": "open" }],
          "then": [{ "type": "message", "text": "The cabinet is empty." }]
        }
      ]
    },
    {
      "id": "nav_to_room_b",
      "name": "Study Door",
      "description": "A door to the study.",
      "position": { "x": 700, "y": 200 },
      "size": { "width": 100, "height": 300 },
      "visual": { "color": "rgba(100, 150, 255, 0.15)", "label": "→ Study" },
      "initial_state": "default",
      "initially_visible": true,
      "interactions": [
        { "verb": "move", "when": [], "then": [{ "type": "set_view", "view": "room_b" }] },
        { "verb": "look", "response": "A door leading to the study." }
      ]
    },
    {
      "id": "nav_back_to_a",
      "name": "Back to Hall",
      "description": "The entrance hall.",
      "position": { "x": 50, "y": 200 },
      "size": { "width": 80, "height": 300 },
      "visual": { "color": "rgba(100, 150, 255, 0.15)", "label": "← Hall" },
      "initial_state": "default",
      "initially_visible": true,
      "interactions": [
        { "verb": "move", "when": [], "then": [{ "type": "set_view", "view": "room_a" }] },
        { "verb": "look", "response": "The way back to the entrance hall." }
      ]
    },
    {
      "id": "desk",
      "name": "Writing Desk",
      "description": "A desk with scattered papers.",
      "position": { "x": 400, "y": 350 },
      "size": { "width": 180, "height": 120 },
      "visual": { "color": "rgba(101, 67, 33, 0.3)", "label": "Desk" },
      "initial_state": "default",
      "initially_visible": true,
      "interactions": [
        { "verb": "look", "response": "Scattered papers. Nothing interesting." },
        { "verb": "hand", "response": "You rifle through the papers. Just old bills." }
      ]
    },
    {
      "id": "locked_door",
      "name": "Locked Door",
      "description": "A door to the garden. Locked.",
      "position": { "x": 750, "y": 200 },
      "size": { "width": 100, "height": 300 },
      "visual": { "color": "rgba(100, 150, 255, 0.15)", "label": "Garden?" },
      "initial_state": "locked",
      "initially_visible": true,
      "interactions": [
        {
          "verb": "move",
          "when": [{ "type": "object_state", "object": "locked_door", "state": "unlocked" }],
          "then": [{ "type": "set_view", "view": "room_c" }]
        },
        {
          "verb": "move",
          "when": [{ "type": "object_state", "object": "locked_door", "state": "locked" }],
          "then": [{ "type": "message", "text": "The door won't budge. It's locked." }]
        },
        { "verb": "look", "response": "A door with a brass keyhole. Leads to the garden." },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "locked_door", "state": "locked" }],
          "then": [{ "type": "message", "text": "Locked tight." }]
        },
        {
          "verb": "use_item",
          "item": "brass_key",
          "when": [{ "type": "object_state", "object": "locked_door", "state": "locked" }],
          "then": [
            { "type": "message", "text": "Click! The key fits perfectly." },
            { "type": "set_state", "object": "locked_door", "state": "unlocked" },
            { "type": "remove_item", "item": "brass_key" }
          ]
        }
      ]
    },
    {
      "id": "gate",
      "name": "Garden Gate",
      "description": "The gate to freedom.",
      "position": { "x": 400, "y": 300 },
      "size": { "width": 160, "height": 250 },
      "visual": { "color": "rgba(100, 200, 100, 0.3)", "label": "Gate" },
      "initial_state": "default",
      "initially_visible": true,
      "interactions": [
        { "verb": "look", "response": "The garden gate. Sunlight beyond." },
        {
          "verb": "hand",
          "when": [],
          "then": [
            { "type": "game_over", "result": "win", "reason": "You push open the gate and step into the sunlight. You're free." }
          ]
        }
      ]
    }
  ]
}
```

---

## 12. Checklist — Adventure Package Completeness

Before registering, verify (and read the [First-Try Checklist](#first-try-checklist-what-every-panel-has-caught) once more before a review panel):

- [ ] The art list covers every object that visibly changes (taken, opened, broken) and at least two things that move (a character, a pet, a flame), not just the room paintings
- [ ] Folder name matches `metadata.id`
- [ ] Every `background_file` you name exists (leaving it out is fine while there's no art yet)
- [ ] Every object referenced in a view's `objects[]` exists in the `objects` array
- [ ] Every `set_view` target exists as a view ID
- [ ] Every `add_item`/`remove_item`/`has_item` references an item in the `items` array
- [ ] Every `use_item` interaction has a matching `"item"` field
- [ ] All hotspots fit within bounds: `x + width ≤ 960`, `y + height ≤ 720`
- [ ] All flags used in conditions are initialized in the `flags` object
- [ ] Closeup sub-views have `back_label` so the player can return
- [ ] Navigation is bidirectional — every room has a way back (unless intentionally one-way)
- [ ] At least one `game_over` with `"result": "win"` exists (or `win_conditions`)
- [ ] An opening cinematic (`setting.intro_scenes`, 20-30 s): two or three scenes joined by dissolves, 3-6 lines of back story for the platform narrator (captions wired to clip names), the inciting event moving on screen, a sound and an impact cue, ending on the first room (The Showcase Recipe → The Opening Cinematic)
- [ ] The narrator closes the win card: one short line after the hero's own, an epilogue part with `narrator: true` and its own clip
- [ ] Every object has at least a `look` interaction
- [ ] It plays at `/?play=<id>` on the dev server, and `node tools/pack-adventure.mjs adventures/<id>` packs it (no manifest entry: the Play page's list is the owner's)
- [ ] `tools/validate-adventure.mjs` reports 0 errors and `tools/softlock-search.mjs` reports 0 soft-locked states
- [ ] Design doc with image prompts exists at `design.md`
- [ ] Every death has a warning first and a `reason` that hints at the way out
- [ ] Every line is in the character's voice and names only what he has seen (Writing the Words)
- [ ] With art: hotspots refitted to each painting (`preview-hotspots.mjs --image`), floors made from masks (`floors.floor_mask_from_painting` → `walk_area_from_mask`) and proved with `--check --mask --clean --ghosts`, and one walk through in the browser

---

## Beyond the Basics

Everything below is plain JSON too; each line names the ADVENTURE_SCHEMA.md section with the full fields and an example.

| You want | Use | Schema section |
|---|---|---|
| A voiced line | `message` with `voice` (a clip path); `style: "radio"`/`"comms"`/`"telepathic"` adds a radio, helmet-mic or voice-in-the-head treatment; `spoken: true` moves the player's mouth (default: a quotation mark in the text) | Effect Types |
| A line the player must hear | `message` with a `voice` and `lock_input: true`: clicks wait until it has played | Effect Types |
| An opening cinematic or a mid-game cutscene | `setting.intro_scenes`, `setting.cutscenes` + `play_cutscene` (a playable prologue: `setting.prologue`) | Intro Cinematic; Cutscenes and a playable prologue |
| Walking around the room | `walk_area` (the floor outline), `walk_to` on objects, arrival spots on `set_view.at`, `look_range` on small details, `talk_range` for people, `interaction.in_place` while lying down, `traverse.from_here` for walk-outs | Walkable Areas, Look range, Talk range |
| A part that goes with another (a body through the slot with the face at the window) | `object.visible_with`, `visible_when` | Objects |
| An end card that tells what the player did | `game_over.epilogue` (card parts by condition) | Effect Types |
| Who is talking, with a portrait | `message.speaker` + `setting.speakers` (`variants` by condition) | Portraits |
| Music and room sound | `setting.ambient_audio`, view `ambient_audio` (`[]` = silence), `setting.music`, view `enter_sound`, `setting.sounds` + `play_sound` | Setting & Views |
| A hunter on a schedule, a place to hide | `patrols` (with `setting.clock`), objects with `hiding_spot`, the `patrol_near` condition | Patrols and the game clock |
| Breath, a candle, a countdown | `meters`, `meter_add`/`meter_set` | Meters |
| A danger you can't see, behind the walls | `pursuers` | Pursuers |
| Save points inside a hard section | `set_checkpoint` | Checkpoints |
| Security cameras | view `cctv` | Security feeds |
| A score | `add_score`, `setting.max_score` | Effect Types |
| Testing shortcuts while you build | `setting.dev_skip` (left out of packages) | Testing shortcut |
| Codes a player types to start at a milestone (SNES-style passwords) | `setting.passwords` (shipped; `from_dev_skip`, `reveal_when`) | Passwords |

## References

- **Full JSON Schema**: `docs/ADVENTURE_SCHEMA.md` (every field documented)
- **Architecture**: `docs/ARCHITECTURE.md` (engine internals, data flow diagrams)
- **Builder Guide**: `ADVENTURE_BUILDER.md` (the builder's reference)
- **Example Adventure**: `adventures/the-harvest/` (the flagship: a playable prologue, voiced lines, patrols, meters, a keypad and a rhythm widget, a 180-screen vent maze)
- **Reference one-room escape**: `.claude/skills/adventure-builder/examples/snowbound-observatory/` (adventure.json + design.md; built cold from this guide in 105 s, validated and proven winnable)
- **Small examples**: `adventures/tilly-and-the-attic-door/` (one gentle room, generated by `scripts/build_adventure.py`) and `adventures/blackmarsh/` (a four-room pixel-art prison break; `FEATURES.md` maps each feature to its object and script)
- **Sprite Splicing Tool**: `node tools/splice-sprites.mjs` (combine frames into sheets)
