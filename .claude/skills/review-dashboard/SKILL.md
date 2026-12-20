---
name: review-dashboard
description: Run the nine-persona review panel on every game component (the showcase adventures The Harvest, Tilly and the Attic Door, Blackmarsh, and the menu and splash screen), save each review as data under reviews/, and refresh the owner's progress dashboard (one column per game component, each persona's score, the improvements that would raise it, and what stands between it and a green light). Use when the owner asks for the review dashboard, a progress report across adventures, or "where are we".
---

# Review dashboard

The owner wants to see, at a glance, how close each showcase adventure is to their completion bar, and what to work on
next. This skill runs the review panel on each adventure, saves the results as data, and refreshes one dashboard.

**The completion bar (green):** every one of the nine personas says "ready for a human" **and every persona scores 9
or more** out of 10 (owner, Dec 10 2026: "9+ before I show anyone beyond my wife"; the showcases will be judged
harshly by anti-AI players, so the bar is high and the AI Skeptic is on the panel). Yellow: playable, but every persona
below 9 or not ready is held back only by something the owner must supply (a picture, a recording). Red: anything
else (an agent fix still open, or a persona not ready for a reason the agent can fix).

**Two gates before people play it (owner, Dec 16 2026).** Every adventure that goes into the menu, new or
community, gets panel rounds (fixing between them) until it clears the first gate; no one tells the owner it is
ready before then.
1. **First look: the panel's average is 8.0 or more** (the mean of the nine scores). Only then does the owner play it
   for the first time. Report the average at the top of every round.
2. **Release beyond the owner's circle: as close to 9 as the work allows,** on the green bar above. Until then the
   adventure is shown only to the owner, their partner and friends.

## 1. Which game components

The dashboard calls each reviewed thing a **game component** (the owner's name; the data collections keep their old
`adventures` names, so nothing breaks). The set, in this order: `the-harvest`, `tilly-and-the-attic-door`, `blackmarsh`,
then `menu` ("Menu and splash screen", `kind: "component"`, order 4): the splash, the main menu's two doors and Exit
with their UI sounds, the Play an adventure grid (`AdventureCard`, `cover_video` on hover), the Build page
(`BuildMatrix`, guides, `DocsViewer`) and the under-construction notice; code in `client/src/components/AdventureLoader.tsx`,
`AdventureCard.tsx`, `BuildMatrix.tsx`, `DocsViewer.tsx`, `FitBox.tsx`, `client/src/uiSound.ts` and `client/public/menu/`.
It has no rooms, no win and no `act`; its reviews live in `reviews/menu/` like an adventure's, reviewed in addition to
the adventures, never instead of them. Its "last commit" is the last commit touching those paths. **The Harvest's scope is the playable opening and the first floor only** (the owner's call): its reviews and fixes stop at the vent; the maze and beyond are out of scope until the owner says otherwise. An adventure whose
`reviews/<id>/latest.json` is newer than its last commit under `adventures/<id>/` doesn't need a new run (nothing
changed since); say so and reuse it, unless the owner asked for a fresh run.

## 2. Gather what a player sees (per adventure)

The panel reviews what a player sees, never the agent's opinion. For each adventure, with the dev server running
(`cd client && npm run dev`):

- **A playthrough log with screenshots** of the winning route: `adventures/<id>/scripts/playthrough/play.cjs` if the
  adventure has one (Blackmarsh), else the adventure's own harness (The Harvest: `scripts/playthrough/run-all.cjs` and
  `walkthrough.md`). An adventure with no harness gets one first: copy Blackmarsh's `play.cjs`, `tour.cjs` and
  `audio_facts.py` and write its `route.json` and `tour.json`.
- **A tour**: every room in every state, every person and pose, every death and the win.
- **The script dump**: every line with its location and conditions, and the adventure's `design.md`.
- **The audio facts**: every file, where it plays, length, measured loudness.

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

Twelve sub-agents in parallel, each with fresh eyes and only the material above (method: the agent guide,
`.claude/skills/adventure-builder/SKILL.md`, "The Review Panel"):

| Persona | Judges |
| --- | --- |
| `critic` | Is it actually good: story, characters, writing, humour, pacing, the ending. No grade inflation. |
| `veteran` | Puzzle logic and fairness, clues before the need, deaths warned first, every obvious action answered. |
| `casual` | The first five minutes, knowing what to do next, hints, frustration, would they come back. |
| `builder` | Does it showcase the engine, is the package clean, could they build something like it, what tools are missing. |
| `art_sound` | One consistent look, animation, sound in every room, loudness, placeholders, and above all whether every sprite looks natural in its space (scale, perspective, contact with the floor, light, occlusion). Be extra critical (owner, Dec 2026) about sprites overlapping each other or the hero, sprites hard to see against their painting, and proportions against the hero and the room. Music is an angle too (owner, Dec 2026): where a recorded score would make the most impact (a main theme, the finale, the win, an emotional scene, short stingers on discoveries), and where silence or a room bed serves better; chiptune stand-ins count as placeholders. Sprites and music the game still needs are listed as owner asks with their complete prompts (a music prompt: mood, instruments, tempo, length, loop or not, where it plays). |
| `agent` | An AI agent judging how easy this would be to build first try from one prompt and a few pictures and sounds: gaps in the docs, mistakes the tools don't catch, engine/schema/advkit changes that would make the next adventure easier. See "The AI Agent persona" below. |
| `skeptic` | An AI Skeptic: a player and critic who distrusts AI-made games and hunts for reasons to dismiss this one (art, writing and voice tells, padding, sloppiness, no point of view), and names what feels hand-made. See "The AI Skeptic persona" below. |
| `designer` | A professional video game designer: the player's journey as a designed experience. Setup and payoff (is every goal, item and action motivated before or as the player does it), the engagement curve (a new idea, reveal, laugh or reward every few minutes, no dead stretches), onboarding and difficulty ramp, the core loop, player agency and feedback, and whether the end pays off what the start promised. See "The Game Designer persona" below. |
| `director` | A film director: the game as a piece of screen storytelling. Composition and staging of every shot (framing, where the eye goes, the hero's size and place in frame, depth), the setting established before the action, scene transitions and rhythm, performances and timing of the voices, music and sound as score, and the emotional arc from the first shot to the last. See "The Film Director persona" below. |
| `polish` | A pixel-polish lead (a QA lead for art and motion) who checks every frame of every screen at 100% and 200%: each sprite's feet on the painted floor (no float, no sinking), contact shadows, scale against depth and the hero, occlusion and draw order (in front of / behind the right things), light and palette match, keying fringes and stray pixels, pixel grid crispness, poses lining up frame to frame with the walk, every transition and room change played, life on every screen (something moving or breathing in each room), hotspots matching the painting, UI and subtitles never covering what matters, typos. See "The Polish Lead persona" below. |
| `streamer` | A Steam reviewer and streamer playing it live in front of a skeptical chat after reading "made by an AI agent": the first ten minutes as a show, every clip-able flaw the chat would mock, whether they'd keep playing, refund-equivalent moments in a free game, and the one-line review they'd write. See "The Streamer persona" below. |
| `world` | The World Builder: the keeper of the living-world principles (agent guide, Ground Rule 25; owner, Dec 20 2026). Every room's balance and purpose (each one a clue, a joke, a danger, a vista or a payoff, and none empty or padded), life on every screen (animals and passers-by nobody has to click, idle creatures that react), small characters with one purpose, optional side trades for points, threats on the clock, and where the world should grow. It drives those features: its improvements are the batch of new rooms (mostly scenic with one clue or detail, preferably with something to do), new creature interactions in rooms that already exist, and more life in static scenes, each costed. See "The World Builder persona" below. |

### The Polish Lead persona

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

Write `reviews/<id>/latest.json`, and copy it to `reviews/<id>/<YYYY-MM-DD>.json` so progress shows over time:

```json
{
  "adventure": "blackmarsh",
  "title": "Blackmarsh Supermax",
  "date": "2026-12-02",
  "commit": "<short hash reviewed>",
  "round": 1,
  "status": "red",
  "why": "Two or three sentences: what holds it back from green.",
  "personas": [ ...the nine persona objects above, in the order critic, veteran, casual, builder, art_sound, agent, skeptic, designer, director... ],
  "next": [ "The three highest-value improvements across all personas, best first" ],
  "owner_asks": [ "Each thing only the owner can supply, as a complete runbook step" ]
}
```

`status` follows the completion bar: green when all nine are `ready` and every persona's `score` is 9 or more,
yellow when the only blockers (a persona not ready or under 9) have `needs_owner`, red otherwise. Commit the reviews with a one-line summary of the scores.
After a round's fixes land, write each fix a future game could repeat into the agent guide's First-Try Checklist (or
the section it belongs in) and log the round at the top of `docs/HISTORY.md`, so the next adventure starts from it.

## 5. Refresh the dashboard (it is live: update it as you go, not only at the end)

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
- a column per adventure: each of the nine personas' score against the bar (9 for every persona), its potential, its verdict;
- the improvements for the chosen adventure and round, biggest `gain` first, filterable by reviewer, by who does it
  and by status: each a one-line row (reviewer, title, gain, effort, Needs you or Agent, status) that expands into
  its card: summary, where, the fix, how it looks now, and for owner asks a numbered "Do this" (the pictures to
  attach shown inline in order, click to enlarge, the prompt with a one-click Copy, then what to do with the result),
  plus "Copy everything" for the whole card as plain text;
- the score history per adventure, so progress over time is visible;
- at the top: which adventure is closest to green, and the single highest-value next step for each.

Then tell the owner in two or three lines: each adventure's light and lowest persona score, and the one thing to do next.
