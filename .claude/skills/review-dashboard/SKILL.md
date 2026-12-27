---
name: review-dashboard
description: Run the six-reviewer review panel on every game component (the five adventures in adventures/manifest.json, and the menu and splash screen), save each review as data under reviews/, and refresh the owner's progress dashboard (one column per game component, each persona's score, the improvements that would raise it, and what stands between it and a green light). Use when the owner asks for the review dashboard, a progress report across adventures, or "where are we".
---

# Review dashboard

The owner wants to see, at a glance, how close each adventure is to their completion bar, and what to work on
next. This skill runs the review panel on each adventure, saves the results as data, and refreshes one dashboard.

**Five reviewers since Dec 22 2026 (owner: "consolidate it down to that 5-person panel")**: Critic, Player, Designer, Director and Builder. The Polish Lead is folded into the Director, who now also runs its checklist (every frame at 100% and 200%: feet on the floor, contact shadows, scale, draw order, light, palette). Where this file says six reviewers, read five; a round's average is over the five. The four targets (Blackmarsh, the Marguerite, Follow the Water, Halfmoon Ledge) go to a 9.5 average one game at a time, lowest score first: fix, check, panel, repeat (a long proof only at 9.5, below).

**Long proofs only at 9.5 (owner, Dec 22 2026: "only do those really long-running proofs when you absolutely need to … we can always just do a proof once we hit 9.5").** Before a full proof, estimate its cost from the game's last recorded state count and time (docs/HISTORY.md, the proof log) and decide whether it is needed; `make.py check`'s proof status (`softlock-search.mjs --cache-status`) says whether the logic changed at all. A quick proof (minutes: Halfmoon, Tilly, As Big, the Millpond) may run whenever the logic changed. A long one (an hour or more: Blackmarsh, Follow the Water, the Marguerite) runs only when the game reaches a 9.5 panel average, or before a release or a Workshop publish, detached (`nohup … &`), never beside another heavy proof (`free -g`, `pgrep -f softlock-search`); the round's fixes then cover anything it finds. Between those, `route-check.mjs <id>` (seconds) is the guard after every change. A panel round never waits for a long proof and is not marked unfinished for lacking one. A change to the soft-lock tool itself is still checked with its own cross-checks (`--no-fold`, `--check-por`) and tests.

**The completion bar (green):** every one of the six reviewers says "ready for a human" **and every reviewer scores 9
or more** out of 10 (owner, Dec 10 2026: "9+ before I show anyone beyond my wife"; the showcases will be judged
harshly by anti-AI players, so the bar is high and the AI Skeptic is on the panel). Yellow: playable, but every persona
below 9 or not ready is held back only by something the owner must supply (a picture, a recording). Red: anything
else (an agent fix still open, or a persona not ready for a reason the agent can fix).

**Two gates before people play it (owner, Dec 16 2026).** Every adventure that goes into the menu, new or
community, gets panel rounds (fixing between them) until it clears the first gate; no one tells the owner it is
ready before then.
1. **First look: the panel's average is 8.0 or more** (the mean of the six scores). Only then does the owner play it
   for the first time. Report the average at the top of every round.
2. **Release beyond the owner's circle: as close to 9 as the work allows,** on the green bar above. Until then the
   adventure is shown only to the owner, their partner and friends.

## 1. Which game components

The dashboard calls each reviewed thing a **game component** (the owner's name; the data collections keep their old
`adventures` names, so nothing breaks). The set: every adventure in `adventures/manifest.json`, in its order (Follow
the Water, the Marguerite, Halfmoon Ledge, Blackmarsh, Tilly: the five that ship, owner, Dec 27 2026; The Harvest, As
Big as It Looks, the Millpond and Wren are off the menu and get no rounds unless the owner asks),
then `menu` ("Menu and splash screen", `kind: "component"`, order 4): the splash, the main menu's two doors and Exit
with their UI sounds, the Play an adventure grid (`AdventureCard`, `cover_video` on hover), the Build page
(`BuildMatrix`, guides, `DocsViewer`) and the under-construction notice; code in `client/src/components/AdventureLoader.tsx`,
`AdventureCard.tsx`, `BuildMatrix.tsx`, `DocsViewer.tsx`, `FitBox.tsx`, `client/src/uiSound.ts` and `client/public/menu/`.
The menu includes the Steam Workshop browse panel (`WorkshopBrowser.tsx`); the Polish Lead and the Builder check it against docs/STEAM.md → Untrusted builders (owner, Dec 27 2026: "never trust text from developers"): any builder text rendered as markup, a link or a style, or a new surface showing package words without a hostile fixture in `tools/playthrough/workshop-browse.cjs`, is a red finding. It has no rooms, no win and no `act`; its reviews live in `reviews/menu/` like an adventure's, reviewed in addition to
the adventures, never instead of them. Its "last commit" is the last commit touching those paths. **The hourly loop keeps three tracks going** (owner, Dec 20 2026): Follow the Water, the Marguerite and Halfmoon Ledge, each pushed to a 9.5 average; when one gets there Blackmarsh takes its slot, then the next in menu order. The Harvest is reviewed as one whole game since its maze revamp (rounds 15-16, Dec 2026). An adventure whose
`reviews/<id>/latest.json` is newer than its last commit under `adventures/<id>/` doesn't need a new run (nothing
changed since); say so and reuse it, unless the owner asked for a fresh run.

## 2. Gather what a player sees (per adventure)

The panel reviews what a player sees, never the agent's opinion. For each adventure, with the dev server running
(`cd client && npm run dev`):

- **A playthrough log with screenshots** of the winning route: the shared harness, `node tools/playthrough/play.cjs
  <id> <out-dir>`, playing the adventure's `scripts/playthrough/route.json` (The Harvest also has its own suites,
  `scripts/playthrough/run-all.cjs`). An adventure with no route gets one first (`softlock-search.mjs --emit-route`
  is a start) with a `tour.json` beside it.
- **A tour**: `node tools/playthrough/tour.cjs <id> <out-dir>`: every room in every state, every person and pose,
  every death and the win; `film` stops for staged beats.
- **The opening**: `node tools/playthrough/intro.cjs <id>` (every narrator line once and in order, timed; its length).
- **The script dump** (`tools/playthrough/script_dump.py`): every line with its location and conditions, and the
  adventure's `design.md`.
- **The audio facts** (`tools/playthrough/audio_facts.py`): every file, where it plays, length, loudness as heard.
- **The voice report** (`python3 tools/advkit/voice.py --report <adventure.json>`) and the validator's `--showcase`
  checklist.

**The menu component** has no playthrough. Its material is Playwright screenshots (deviceScaleFactor 1) at 1920x1080
and a phone width (390x844): the splash at several moments of its reveal (0.3, 0.9, 1.5, 2.1, 2.8, 4 s), just after the
first click (and whether it went full screen), the doors and each door hovered, the adventure grid with each card
hovered (does its `cover_video` play?), each Build tab and two guides in the reader; a reduced-motion pass; the
keyboard order (Tab, Enter, Escape) on the doors and on each page; console errors and horizontal overflow; and the UI
sounds' and the menu music's loudness as heard (file LUFS + 20 log10 of the volume they play at). The personas read it as
a front door: the Veteran asks whether it feels like a Sierra-era front end and gets you into a game fast, the Builder
whether the Build page sells and explains the platform, the AI Agent whether an agent could find what it needs from
it, the AI Skeptic whether it looks like a stock AI template (generic copy, mismatched paintings), and Art and Sound is extra strict on overlap, legibility, proportions, crispness and loudness.

## 3. Run the panel

**Six reviewers** (owner, Dec 20 2026: twelve overlapped and cost twice the time; consolidated "without sacrificing
quality"). Each is one sub-agent with fresh eyes and only the material above (method: the agent guide,
`.claude/skills/adventure-builder/SKILL.md`, "The Review Panel"). A reviewer that folds in older personas runs every
one of their checklists below as its lenses and says in its verdict which lens holds its score down; nothing those
personas caught is dropped.

| Reviewer | Folds in | Judges |
| --- | --- | --- |
| `critic` | Critic, AI Skeptic, Streamer | Is it actually good (story, characters, writing, humour, pacing, the ending; no grade inflation), and would a player who distrusts AI-made games, or a streamer's skeptical chat after "made by an AI agent", find reasons to dismiss it: art, writing and voice tells, padding, sloppiness, no point of view, every clip-able flaw, refund-equivalent moments, and what feels hand-made. Lenses: "The AI Skeptic persona", "The Streamer persona". |
| `player` | Casual, Adventure Veteran | The first ten to fifteen minutes (knowing what to do next, hints, frustration, would they come back) and puzzle logic and fairness (clues before the need, deaths warned first, every obvious action answered). |
| `designer` | Game Designer, World Builder | The player's journey as a designed experience (setup and payoff, the engagement curve, onboarding and difficulty, the core loop, agency and feedback, whether the end pays off the start) and the living world (agent guide, Ground Rule 25): each room's balance and purpose, life on every screen, creatures that answer, small characters with one purpose, threats on the clock. It drives the world's growth: its improvements include the costed batch of new rooms, creature interactions and life for static scenes. Lenses: "The Game Designer persona", "The World Builder persona". |
| `director` | Film Director, Art and Sound | Screen storytelling (composition and staging of every shot, the setting before the action, transitions and rhythm, voice performance and timing, the emotional arc) and the look and sound: one consistent style, animation, sound in every room, loudness, placeholders, music (where a recorded score would land hardest; chiptune stand-ins are placeholders), and whether every sprite looks natural in its space (scale, perspective, contact, light, occlusion, legibility against the painting, proportions to the hero). Sprites and music still needed are owner asks with complete prompts (a music prompt: mood, instruments, tempo, length, loop or not, where it plays). Lens: "The Film Director persona". |
| `polish` | Polish Lead | Every frame of every screen at 100% and 200%: feet on the painted floor, contact shadows, scale against depth, occlusion and draw order, light and palette match, keying fringes and stray pixels, grid crispness, poses lining up with the walk, every transition played, life on every screen, hotspots matching the painting, UI never covering what matters, typos. Kept on its own: it catches what the others don't. Lens: "The Polish Lead persona". |
| `builder` | Builder, AI Agent | Does it showcase the engine, is the package clean, could a builder build something like it, what tools are missing, and how close an AI agent with one prompt and a few pictures and sounds would get to a 9 first try: gaps in the docs, mistakes the tools don't catch, engine, schema, advkit or validator changes that would make the next adventure easier. Lens: "The AI Agent persona". |

**Keep it cheap without losing anything** (owner, Dec 20 2026):
- **Gather the material once per round** (section 2) into one folder, and hand every reviewer the same folder. No
  reviewer re-runs the playthrough, tour or dumps; a reviewer that needs one more look (a 200% crop, a filmed beat)
  takes just that.
- **Re-reviews only where needed.** After a fix round, re-review only the reviewers under the goal (9.5 for Follow the
  Water and the Marguerite, 9 elsewhere) or whose area the fixes touched; the others carry their last score and
  verdict forward, marked `"carried": true` with the round it came from. A full panel at least every third round.
- **Cards, not essays.** Every improvement is a card (below); verdicts stay one line; no reviewer restates the material.
- Rounds before Dec 20 2026 were scored by up to twelve personas; the first six-reviewer round is the new baseline
  (`reviews/<id>/round-N.json` keeps `"panel": 6`).

The detailed checklists the six run as lenses:

### The Polish Lead persona

**Run on its own to 9.6 (owner, Dec 24 2026: "polish is ... the secret sauce for making this really work").** For each
showcase the Polish Lead also runs alone: one independent review-only agent per game, all four games at once (each on
its own dev-server port, `--base http://localhost:<port>`), writing a polish JSON (score, ready at 9.6, improvements
with the screenshot, object or frame and fix); then a fixer per game on those findings; then a fresh polish reviewer.
Repeat until 9.6. The owner's own finds from playing are the bar for what it must catch: the hero walking to a door
spot and then shuffling to the thing he takes (walk_to must be the reach spot), a talking mouth drawn off the lips,
dark background left between an arm and the body, a long dead pause after the last line before the win card, a raised
arm that reads wrong, footsteps too loud or slappy for the floor. And the player's frame at odd window sizes (a
playtester, Dec 27 2026: in a 1016x900 window the item column covered three ways out): run
`node tools/playthrough/items-cover.cjs <id>` (every room at 1016x900, 1280x720, 1366x768, 1920x1080, 844x390 and
900x1000) and play a stretch at one non-16:9 size, clicking the exits, things behind the hero and every question.

The owner (Dec 17 2026): "make sure that they're seriously considering every little aspect of making sure the sprites
are lined up perfectly on the background. We have lots of life on every screen... humans are going to be really
critical of this... as soon as we say made by an AI agent, they're going to be automatically skeptical... make it just
as good as a human or better." The `polish` persona is the last pair of eyes before a ship: it opens every tour and
playthrough screenshot at full size and zooms to 200% on every sprite, and lists each flaw as its own improvement with
the screenshot (`role: "now"`), the exact object or frame, and the fix:

- **Placement:** feet on the painted floor, never floating or sunk; contact shadows under everything that stands;
  scale right for its depth against the hero and the room's furniture; nothing standing on furniture by mistake.
- **Draw order and occlusion:** who is in front of whom at every spot the hero can reach; foreground pieces where the
  painting has depth; no sprite cut by the wrong edge.
- **Match:** light direction, colour cast and palette like the painting; keying fringes, halos, stray pixels; the
  pixel grid crisp and on the game's grid.
- **Motion:** walk cycles that plant, poses that line up with the walk frame they start from, no pops between frames
  or at the start and end of a pose, every room change played on screen.
- **Life:** something alive on every screen (idle sprites, particles, light flicker, sound); dead screens named.
- **Clicks and UI:** hotspots that match what is painted and are not covered by another; subtitles, banners and HUD
  never over the thing the line is about; typos and doubled words.
- **Lines and tethers:** a tether's or hose's end on every frame of every set it shows with (walk, idle, swim, the death
  poses, a rope climb), mirrored for left; the card's still and hover loop show the same line.
- **Pose starts:** a pose set's first frame against the frame before it (his idle or float at that facing): same spot,
  same size, same facing, feet on the ground row.
- **Talking mouths:** everyone seen speaking moves their mouth on their own voiced lines (the hero, and every person
  drawn in the room, the opening, cutscenes and win staging included: a sprite with `speaker` and a `talk_overlay`),
  and only theirs (no mouth moving on someone else's line); a mid-line frame at 200% reads as a mouth on the grid.
  The validator's `npc-mouth` warnings list the still ones (agent guide, Ground Rule 26).

`score` answers: "would a picky player find nothing to screenshot and mock?" A 9 means a full pass at 200% found
nothing a player would notice.

### The World Builder persona

The `world` persona (added Dec 20 2026, the owner's ask) holds the game to the living-world principles of the old King's Quest games, the agent guide's Ground Rule 25, and **drives the features that follow from them**: it is where new rooms, creatures and life are proposed, so the world grows on purpose instead of by accident. From the room map, the tour of every room in every state, the playthrough (minute by minute) and the script dump, it judges:

- **Balance and purpose, room by room.** A table with one row per room: what the room is for (clue, joke, danger, vista, payoff, a puzzle step), what can be done there, what lives in it, and how long a player spends in it. A room with no job is a finding (give it one or cut it); a room doing too many jobs, or a long run of puzzle rooms with no breather, is a finding too.
- **Life on every screen.** Something moving or reacting in each room, and creatures that answer when looked at, touched, talked to or offered something (a quiet answer is enough), never a still painting with hotspots on it.
- **Room to grow.** Where the world feels small or a stretch feels thin: a scenic screen between two puzzle rooms (mostly visual, with one clue or a detail worth a Look, preferably something to do), a small character with one purpose, an optional trade for points, an animal to meet, or a threat on the clock. Prefer new rooms with interaction over more lines in old ones; prefer giving existing static scenes life over adding nothing.
- **No bloat.** Every addition it proposes names its job (clue, joke, danger, vista, payoff), never gates the win, keeps the no-soft-lock proof whole, and carries its cost: pictures (about $0.07 each), a sprite sheet, voiced lines (credits), and the agent time.

`score` answers: "does this feel like a world worth wandering, where every screen earns its place?" Its improvements are ready-to-build cards: what and where (the room, or the new room between which two), its job, what the player does there, the sprites, lines and sounds it needs, its cost, and whether it needs the owner. They are added in a batch after the panel settles (new content resets the review), then proved and reviewed.

### The Streamer persona

The `streamer` persona plays the game live for a chat that has just read "made by an AI agent" on the card and is
looking for a reason to laugh. From the playthrough (minute by minute) and the tour it judges: the first ten minutes as
a show (is there a hook, a laugh, a moment worth clipping for the right reasons), every flaw chat would clip and mock
(a sprite in a wall, a line that says the wrong thing, a dead click, a soft-lock scare), whether the deaths are fun to
die on, whether they would finish it on stream, and the one-line Steam review they would post. `score` answers: "would
I recommend this to my viewers?" Each improvement names the clip-able moment and its fix.

### The Game Designer persona

The owner (Dec 15 2026): "a professional take on composition, setting up the player for things making sense with
context, plenty of engagement along the way to keep them interested". The `designer` persona is a senior game designer
(think the lead of a narrative adventure team) reviewing the adventure as a designed experience. From the playthrough,
tour, script dump, `design.md` and the puzzle graph (`tools/puzzle-graph.mjs`) it judges:

- **Setup and payoff:** for every goal, item and action on the winning route, was the player told why before (or as)
  they do it? Name each step where a player would ask "why am I doing this?", and each payoff with no setup.
- **The engagement curve:** walk the route minute by minute (the playthrough's timings) and mark where something new
  happens (a reveal, a new room, a character, a laugh, a reward, a twist) and every dead stretch over about three
  minutes. A beat chart is welcome in `detail`.
- **Onboarding and the difficulty ramp:** the first five minutes teach the verbs and the goal; puzzles get harder in
  steps; no wall early, no gimme late.
- **The core loop and agency:** what the player does over and over, whether it stays fresh, whether choices matter
  (routes, optional content, deaths with warnings), and whether every action gets clear feedback.
- **Structure:** acts or days, the midpoint turn, the climax and the ending's payoff against the opening's promise.

`score` answers: "would I sign this off as a designed experience?" Each improvement names the exact beat (room, line
or step) and the change: a setup line moved earlier, a beat added or cut, a puzzle reordered, a reward added.

### The Film Director persona

The `director` persona is a film director watching the game as screen storytelling. From the tour and playthrough
screenshots (every room in every state), the intro and cutscenes, the script dump and the audio facts it judges:

- **Composition:** each room as a shot: framing, where the eye goes first, whether the important thing reads, the
  hero's size and position in frame, foreground, middle and background depth, and the line of action.
- **Establishing the world:** is the setting (place, time, stakes) shown before the story needs it; does each new
  room open with a beat that tells us where we are and why we care.
- **Staging and blocking:** where characters stand and face while they talk, entrances and exits, poses that sell an
  action, and moments that are told in words but should be shown.
- **Rhythm and transitions:** cuts between rooms, fades, pauses, the pace of lines and reactions, and the build to
  the climax.
- **Performance and score:** voice performances and their timing, where music and silence carry emotion, and the
  arc from the first shot to the last.

`score` answers: "would I put my name on this as a piece of storytelling on screen?" Each improvement names the shot
(room and state, with the screenshot as a `role: "now"` attach) and the change: re-staging, a new establishing beat,
a reframed painting (an owner ask with its prompt), a cut tightened or a pause added.

### The AI Agent persona

The owner's North Star is that an agent handed one prompt and a few pictures and sounds builds an adventure that rates
8 or more, first try. The `agent` persona measures how far we are from that. It is an AI coding agent reviewing the
adventure as **its own next job**: "if I had to make this from scratch, with only this repo's docs, what would I get
wrong?"

Give it the play material (to know what "good" looks like) plus the package and the docs: the adventure's generator and
`scripts/`, `design.md` and runbooks, the asset folders, the agent guide (`.claude/skills/adventure-builder/SKILL.md`),
`docs/ADVENTURE_SCHEMA.md`, `ADVENTURE_BUILDER.md`, `docs/ART_GUIDE.md`, `tools/README.md`, `tools/advkit/README.md`,
the validator's output, and the build history (`docs/HISTORY.md`, `git log -- adventures/<id>`). It may run the
read-only tools (validator, soft-lock search, `make.py check`/`idempotence`, `puzzle-graph.mjs`) but edits nothing.

It judges:
- **First-try odds:** which parts of this adventure an agent would get right from the docs alone, and which it would
  get wrong (name the doc section that is missing, wrong, ambiguous or contradicts another).
- **The build log as evidence:** every fix in the history (a floor redrawn, a hint reordered, a voice re-linked, a
  sprite rescaled) is a mistake a first try made. Was the lesson written down where the next agent will read it, and
  is there a check that would catch it?
- **The First-Try Checklist:** the agent guide's "First-Try Checklist: what every panel has caught" is the list of
  every lesson so far. Name each line this adventure still breaks (that is a first-try miss the guide already warned
  about), and each new mistake the checklist doesn't have yet, as a proposed line in the same shape (the rule, then
  the feature or tool that keeps it).
- **Checks and tools:** mistakes the validator, soft-lock search, preview tools or advkit don't catch yet; steps an
  agent can't verify on its own (it can't see or hear, so what proves a sprite sits on the floor or a bed is quiet?).
- **Engine and schema leverage:** defaults, shorthands, helpers or effects that would remove a whole class of
  mistakes (hand-timed delays, hand-placed coordinates, repeated boilerplate), with the exact schema or engine change.
- **Owner round-trips:** how many times the human had to supply or redo something, and how the runbooks could get it
  right the first time.

Each improvement names the exact file and section and the concrete change (the doc text to add, the check to write,
the helper's signature). `score` answers: how close would an agent with a single prompt and the assets get to an
8-rated version of this adventure on the first try (10: it would nail it; 5: it would need the owner's help throughout).
`ready` means the docs and tools as they are would get a fresh agent there. Its improvements are almost always agent
work (docs, tools, engine), so they do not need the owner.

### The AI Skeptic persona

The owner (Dec 10 2026): the showcases "will be judged harshly by anti-AI people". The `skeptic` persona is that
audience: a player and critic who distrusts AI-made games, knows this one was built with AI, and is **looking for
reasons to dismiss it**. It plays the same material as the others (playthrough, tour screenshots, script dump, audio
facts, and listens to the clips) and hunts for the tells:

- **Art that doesn't match itself:** style drift between rooms, or between sprites and the paintings they stand in;
  Gemini artifacts (mangled hands, extra fingers, smeared or melted details, nonsense text or glyphs, objects that
  merge into each other); inconsistent pixel grids or palettes in a pixel-art game; objects and people that don't sit
  in their space (scale, light, perspective, floor contact).
- **Writing that reads generated:** stock phrasing ("a testament to", "little did he know", "a symphony of"), tidy
  triplets, over-explained jokes, every line the same length and rhythm, purple prose, names and details with no
  specificity, characters who all sound alike.
- **Voices that sound like TTS:** flat prosody, wrong emphasis, mispronounced names, the same delivery for every
  emotion, breaths or artifacts in odd places, loudness jumps between lines.
- **Padding and filler:** lines that say nothing, rooms with nothing to do, hotspots that exist only to be described.
- **Sloppiness a human author would have caught:** typos, contradictions, a line that says something changed when
  the picture doesn't, a name used before the hero could know it, a placeholder left in. When the adventure sets
  `metadata.lint.picture_facts`, read `playthrough-out/picture-facts/<id>/index.md` (written by `validate-adventure.mjs
  --showcase`): each clue picture beside what the words say it shows; tick or fail every fact.
- **No authored point of view:** nothing surprising, personal or opinionated; a game that could have been made from
  the genre's average.

It also lists what **does** feel hand-made (a joke that lands, a specific detail, a performance, a room with a real
sense of place) so fixes keep it. `score` answers: "would I, an AI skeptic, play this to the end and admit it's
good?" (10: yes, and I'd say so publicly; 5: I'd post it as an example of AI slop). `ready` means it would survive a
hostile skeptic's first session without a screenshot worth mocking. Each improvement names the exact line (quoted),
sprite, room or clip and the fix (the rewritten line, the re-cut take, the cropped or re-prompted picture). Art and
voice redos that need the owner are owner asks (`needs_owner: true`) with the full card: `prompt`, `attach` in order
and `result`, per the format below.

Ask each for **exactly this JSON** (and nothing else), so the dashboard can read it:

```json
{
  "persona": "critic",
  "score": 6.5,
  "potential": 8.5,
  "ready": false,
  "verdict": "One line: would this persona recommend it to a human today, and why not.",
  "improvements": [
    { "title": "Give Preacher an ending", "detail": "Where, what to change, the draft line.", "gain": 0.8, "effort": "S", "needs_owner": false,
      "summary": "One plain sentence: what is wrong, as a player sees it.",
      "where": "The screen, object or file (e.g. Yard, sprites/dunleavy_smoke.png).",
      "fix": "What to do, in a few sentences (line breaks and '- ' bullets are kept).",
      "prompt": "Owner asks only: the ONE complete, copy-ready picture or voice prompt, nothing to stitch together.",
      "prompt_label": "Prompt (Gemini)",
      "attach": [ { "label": "The yard painting", "path": "backgrounds/yard.webp", "role": "attach" },
                  { "label": "Now: the yard", "path": "<screenshot file>", "role": "now" } ],
      "result": "What to do with the result (e.g. Drop the sheet into this chat; the agent keys it and places it)." }
  ]
}
```

Every improvement is a card the owner can act on, never a wall of text: `summary`, `where` and `fix` always;
`prompt`, `attach` and `result` for every owner ask (and for any other row whose fix carries a prompt). `detail`
stays as the reviewer's full note. `attach` lists, in the order to attach them, every picture the prompt names, as
paths relative to the adventure folder (`backgrounds/attic.webp`, `sprites/tilly_idle.png`,
`backgrounds/edit_masks/...`), checked to exist; screenshots of how it looks now go in with `role: "now"`. When a
step needs a picture that doesn't exist yet (a magenta mask, a crop, a true-size reference with the hero pasted at
his in-game size), make it first and attach that. Never invent a prompt: restructure the reviewer's own words.

`score` and `potential` are out of 10. `potential` is what the adventure would score after the listed improvements.
`gain` is each improvement's own share of the difference. `effort` is S (an hour), M (a session) or L (several
sessions). `needs_owner` is true only when the owner must supply something (a re-generated picture, a recording):
then `detail` holds the complete runbook step.

## 4. Save the results

Write `reviews/<id>/round-<N>.json` and copy it to `reviews/<id>/latest.json` (every round is kept, so progress shows
over time; `tools/make-readme-panel.py` draws the README's chart from the round files and `tools/check-docs.mjs`
fails when the averages in README.md or adventures/README.md differ from `latest.json`):

```json
{
  "adventure": "blackmarsh",
  "title": "Blackmarsh Supermax",
  "date": "2026-12-02",
  "commit": "<short hash reviewed>",
  "round": 1,
  "panel": 6,
  "status": "red",
  "bar": "green = all six reviewers ready and every score 9 or more",
  "reviewers": "Who reviewed and who was carried from which round; what the material was (commit, tools run, their results).",
  "average": 8.52,
  "why": "Two or three sentences: what holds it back from green.",
  "personas": [ ...the six reviewer objects above, in the order critic, player, designer, director, polish, builder... ],
  "next": [ "The three highest-value improvements across all personas, best first" ],
  "owner_asks": [ "Each thing only the owner can supply, as a complete runbook step" ]
}
```

`status` follows the completion bar: green when all six are `ready` and every persona's `score` is 9 or more,
yellow when the only blockers (a persona not ready or under 9) have `needs_owner`, red otherwise. `"panel": 6` (the
number) marks a six-reviewer round; `average` is the mean of the six scores, carried ones included, to two decimals.
Commit the reviews with a one-line summary of the scores, and in the same commit bring the docs that quote them up
to date: README.md (the Panel column of its adventures table and the chart's alt text: `python3 tools/make-readme-panel.py`), adventures/README.md (the scores by round), CLAUDE.md's
adventure row, and the all-adventures board (`python3 tools/all-progress.py`).
After a round's fixes land, write each fix a future game could repeat into the agent guide's First-Try Checklist (or
the section it belongs in) and log the round at the top of `docs/HISTORY.md`, so the next adventure starts from it.

## 5. Refresh the dashboard (it is live: update it as you go, not only at the end)

> **Retired (owner, Dec 22 2026).** The dashboards in this step are no longer updated: skip this step. Save the review JSON (step 4) and report the scores to the coordinating session, which keeps the owner's one status page current (CLAUDE.md → Links).

The dashboard is the Data artifact **Adventure Progress**, https://claude.ai/artifact/FcnzYmZbEUNZL5xKTbiyAR. Its page
reads four collections of saved rows, written with the `ArtifactData` tool (`url` above), so the owner sees work as it
happens:

- `data/progress/adventures/<id>` (one per game component; the page heads them "Game components"): `{order, title, kind?, light: green|yellow|red|none, state: processing|done|queued,
  step: 0-5 (Built, Script audit, Round 1, Round 2, Round 3, Report), stage, why, next}`. Set `state: processing` and
  the `stage` the moment an adventure's run starts, and update it at every step.
- `data/progress/scores/<id>-<round>-<persona>`: `{adventure, round, persona, score, potential, ready, verdict}`.
- `data/progress/improvements/<id>-<round>-<persona>-<n>`: `{adventure, round, persona, title, detail, gain, effort,
  owner, status: open|in progress|fixed, summary, where, fix, prompt, prompt_label, result, attach}`. Mark them fixed
  as fixes land. `attach` entries are `{label, path, role: attach|now, url, w, h}`: before pushing, upload every
  picture to the artifact's asset store (`Artifact` publish with this `url`, `asset: true`, `file_paths`, up to 25 per
  call; copy paintings wider than 1600 px down to 1600 px WebP first, but upload masks, sprite sheets and true-size
  references untouched, since the owner attaches those files to Gemini as they are), then store each returned
  `/_blob/<id>` as the entry's `url`. The push helper (`panel/push.py <adventure> <round> <review.json>... [--blobs
  blobs.json]`, where `blobs.json` maps a local path to its `/_blob/` url) carries all of these fields through. To add
  fields to rows that already exist, `update` them in batches of at most 50, each pinned to the version just read.
- `data/progress/activity/<timestamp-ish id>`: `{at (ISO time), adventure, text}`, one row per event worth knowing.

Writes to an existing row need its `version` (read it first). The page itself (`files/index.html`) only changes when
the owner asks for a different view. It shows:

- a status light per adventure (green, yellow, red) with its `why`;
- a column per adventure: each of the six reviewers' score against the bar (9 for every persona), its potential, its verdict;
- the improvements for the chosen adventure and round, biggest `gain` first, filterable by reviewer, by who does it
  and by status: each a one-line row (reviewer, title, gain, effort, Needs you or Agent, status) that expands into
  its card: summary, where, the fix, how it looks now, and for owner asks a numbered "Do this" (the pictures to
  attach shown inline in order, click to enlarge, the prompt with a one-click Copy, then what to do with the result),
  plus "Copy everything" for the whole card as plain text;
- the score history per adventure, so progress over time is visible;
- at the top: which adventure is closest to green, and the single highest-value next step for each.

Then tell the owner in two or three lines: each adventure's light and lowest persona score, and the one thing to do next.
