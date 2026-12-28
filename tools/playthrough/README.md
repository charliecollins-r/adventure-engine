# tools/playthrough: play an adventure like a player, and record it

A route file and a tour file are all an adventure needs to get a full record of itself: a playthrough log with a
screenshot after every step, a picture of every room in every state, every sound with its measured loudness, and every
line a player can read. The review panel judges an adventure from these, and `walkthrough.py` turns the route into a
human walkthrough. Blackmarsh and Tilly and the Attic Door use it; `tools/new-adventure.mjs --generated` sets it up for a
new adventure.

Needs the dev server (`cd client && npm run dev`, http://localhost:5173) and Playwright with Chromium
(`npm i -g playwright && npx playwright install chromium`) for the browser tools; Python 3 with NumPy and ffmpeg for
`audio_facts.py`. Run from anywhere: adventure ids are looked up in `adventures/<id>/`. The Python tools
(`audio_facts.py`, `script_dump.py`, `walkthrough.py`) also take a path to an adventure.json or its folder, as the
validator does (`_scn.locate`).

| Tool | Command | Writes |
| --- | --- | --- |
| `play.cjs` | `node tools/playthrough/play.cjs <id> <out-dir> [route.json] [--settle ms] [--base url] [--engine\|--mouse] [--film 041,043] [--early-click obj[:verb[:line]]]` | `<out-dir>/log.md` and `shots/NNN.png`; exits 1 unless the route wins with 0 route errors (a step that leaves two heroes on screen, the character and a pose of his or two poses, is one). Each step goes through the player's own click handlers, so he walks to his stand spot and into look and talk range first; A step on an object that isn't on screen (a timed event took it away while the route waited for its lines) is a ROUTE WARNING, acted through the engine so the route plays on, and listed at the end; `--engine` acts through the engine directly (faster, no walking); `--mouse` clicks each interact step with the real mouse where a player would (the point of the object's box nearest its middle that a click really reaches, after right-clicks that turn the cursor to the step's verb; item uses are hit-tested, then clicked by id), so a hotspot another box covers (a letterbox listed before its door) fails the step: "a real click can't reach `letterbox`: `door` takes the clicks on it" (a ROUTE ERROR); one only the hero stands over is a ROUTE WARNING (a player walks aside first). Run it once before a review: it catches what clicking by id can't. `--early-click <obj>[:verb[:line]]` (no route: a test of the opening) clicks `<obj>` with the real mouse (default Hand; `auto` presses no verb key and reads the verb the game's `simple_verbs` would pick) in a pause of the opening's staged moment, the first moment a real click reaches it, or with `:line` while one of the opening's `lock_input` lines is said (the click lands on the line's input lock, which must hold it and play it once the moment is over: Tilly round 3, Dec 28 2026), films every few samples as `shots/early-NNN.png` and writes `early-click.md`; it exits 1 if the hero is drawn twice (his element and the poses standing in for him that the page has drawn, so a pose the engine has shown a render ahead of the page is not a second hero), moves while the opening's moment is locked (a locked moment the held click itself starts after the opening, Tilly's chest saying "Locked!", is not the opening's), takes the opening's first pose again after moving (a seated or lying pose: a hero who opens in his standing set, the Marguerite's `idle`, is back in it wherever he walked), never moves, or ends more than 40 units from the thing's stand spot (Follow the Water round 21: the seated pose came back at the tin). A Look or Talk on the hero herself (the view's `character.object_id`) is an empty click in a moment (`heroClickIsEmpty`): it passes when it is skipped and never answered, and fails if it is answered after the moment (round 29). A keypad step with `walk_away: {exit, until, every?, max?}` (not with `--engine`) plays an impatient player: from the solve it clicks in turn the `exit`, an empty spot on the floor or water (`__playerEmptyClick`) and the hero and a thing (`also`, default `['empty', 'self', 'hero', 'thing']`; `hero` is the real mouse on the hero's click box, `thing` the real mouse on the first visible object that is no way out and not the hero, at a point a click really reaches: round 19) every `every` ms (default 1500) and reads the game every 100 ms until the line `until` is said; a ROUTE ERROR if the hero leaves the room before it, while the moment still holds, or if any line other than the moment's own `lock_input` lines is said before the moment is over (a click answered mid-climax), or if in the 3 s after it a new line in that room is not one of them (a click held through the moment and answered after it: `strayAfterMoment`, round 18) (`walkAwayVerdict`, `tools/test/play-walk-away.test.mjs`; the Marguerite's climax, STOP to "I'm coming up"); the route's next step on that exit is skipped as already taken. `--click-during <a>[:verb],<b>[:verb]` (no route) plays a player who doesn't wait: from rest after the opening it clicks `<a>` with the real mouse (default `auto`), and while `<a>`'s answer is said (and its pose plays) clicks `<b>`; it exits 1 if the hero walks back to `<a>`'s spot or `<b>`'s first line is never said (or, with none, he never reaches `<b>`'s stand spot): a newer action must win over an older one's pending walk (Tilly: `biscuit_cat:hand,toy_shelf`; `click-during.md`, `shots/during-NNN.png`). Verb keys are chosen by name from the game's own verb order (`simple_verbs` adds `auto` first, so `3` is Move there, not Hand). `--film <sids>` films the listed steps (their shot numbers: the `NNN` of `log.md` and `shots/`, counted from 1 over every step but `start` and `answers`, not route.json's 0-based indices) from the click until the game rests, a frame every 0.4 s (at most 60), as `shots/<sid>-film-NN.png`, and writes `film.md`: each frame's hero set (or `pose <object>` while a play_pose object stands in for him or a creature: his own set reads idle under it), facing, frame, spot and the line on screen; it shows whether a told deed is seen and which way the hero faces through a line, where one shot after the step can't |
| `tour.cjs` | `node tools/playthrough/tour.cjs <id> <out-dir> [tour.json] [--settle ms] [--viewport WxH] [--lenient] [--hero-match regex] [--base url]` (`--viewport` default 1920x1080; try 1440x900 for a laptop; a death, pose or win stop with no `expect` fails, `--lenient` makes it a warning; `--strict` is still accepted and is the default) | `<out-dir>/<stop>.png` and `index.md`; exits 1 on a page error or a step that failed. A stop with a Hand or item step and no `"clicks"` key is a warning (the Marguerite's round 15: a Hand run on the engine shot the hero across the room): say `"clicks": true`, or `false` where a click can't reach it |
| `intro.cjs` | `node tools/playthrough/intro.cjs <id> [out-dir] [--every s] [--viewport WxH] [--base url]` (round 8; `--viewport` the window, default 1280x720, e.g. 844x390 for a landscape phone; any adventure with `setting.intro_scenes`; the dev server running) | `<out-dir>/intro_line_NN.png` as each caption first shows, `intro_film_NN.png` every `--every` s (default 2; 0 for none), `intro_game.png` and `index.md` with the captions' times; exits 1 unless every narrator line shows once in the scenes' order, every scene sound plays (a `loop` or `music` carried across scenes in a row once), every narrator take once, nothing of the game (its music, the opening's voiced lines) under it, it lasts 20-30 s (or the `metadata.lint.opening` `max_seconds`; 40 for `opening_legacy`) plus 2 s, it lands in `setting.initial_view`, and Escape skips it into the same room. Read from the scenes, so it never goes stale; Follow the Water's and Halfmoon's own `scripts/playthrough/intro.cjs` also check their landing staging |
| `items-cover.cjs` | `node tools/playthrough/items-cover.cjs [ids\|all] [--sizes 1016x900,…] [--items 3,9] [--out dir] [--base url]` (default: every adventure in the manifest, six window sizes, 3 and 9 items) | each room shown in full screen with the items given; exits 1 if the open tray covers a hotspot, sprite or hit pad, or the closed tab blocks a way out, with a screenshot of each in `--out` (default `playthrough-out/items-cover`); the tab over another thing is a note (`itemsCover()` in common.cjs; play.cjs and tour.cjs fail a shot on it too) |
| `footsteps.cjs` | `node tools/playthrough/footsteps.cjs <id> [view] [out-dir] [--from x,y] [--to x,y] [--crossings N] [--viewport WxH] [--base url]` (default: the start view, the clear floor points furthest left and right, 3 crossings, 1920x1080 full screen; picks the Move verb in games without `simple_verbs`) | `<out-dir>/footsteps.md` (every step sound: time, the walk frame painted with it, units since the last step; the footfall against the drawn height) and `plant-<frame>-<n>.png`, default out-dir `playthrough-out/<id>/footsteps`; exits 1 if a step lands off frame 0 or `columns/2`, or none plays |
| `room-fade.cjs` | `node tools/playthrough/room-fade.cjs <id> <view>:<exit>[:<verb>][,...] [out-dir] [--after ms] [--keep] [--base url]` (each hop a fresh load in `<view>`, `<exit>` clicked with Move (or `<verb>`) through `__playerClick`; every compositor frame filmed by the DevTools screencast) | a line per room change; with `--keep` its frames in `<out-dir>/<n>_<exit>/` (default `playthrough-out/<id>/room-fade`); exits 1 on the room he left showing after the dark, the black coming back once the new room is up, or a room change that never happened |
| `route-check.mjs` | `node tools/playthrough/route-check.mjs <id> [route.json] [--verbose]` (no dev server, no browser) | nothing: replays `route.json` through the engine in Node and exits 1 at the first step a player couldn't take (an object not shown in the room, an item not held, a verb nothing answers but the fallback, a dialogue left open, a choice not offered) or if the route doesn't win, or (with `metadata.lint.secrets_off_route`) when the route finds a `setting.secrets` entry (a warning without it), and when a password's state has a different counter (a flag a `set_flag` `add` changes: the day on a status chip) than the route has at the step its `reveal_when` first holds (the code would start on the wrong day). It is the engine-only check, for CI; `play.cjs` is the same route through the player's clicks, in a browser. `--state [--reveal '<conditions>']`: the route may end anywhere; prints the effects that build the state it ends in (a password's state: `advkit.adventure.password_from_route`). `--states <file>`: the engine's snapshot where the route first enters each room, before its last click and at its win (`tools/test-starts.mjs`, the ☰ menu's testing list) |
| `restores.mjs` | `node tools/playthrough/restores.mjs <id> [route.json] [--immediate]` (no dev server, no browser) | nothing: plays `route.json` through the engine in time, takes each autosave as the player does (at rest: `AdventureEngine.canSave()`), restores it and plays the rest of the route; exits 1 if one can't be won from (`--immediate`: the saves taken the moment they fall due, as before Dec 28 2026) |
| `audio_facts.py` | `python3 tools/playthrough/audio_facts.py <id\|adventure.json> <out.md>` | every sound: where it plays (each room's own footsteps too, its variant floors' named; `setting.music_variants`), seconds, LUFS, peak (a clip under 1.2 s is also measured looped, as the validator's loudness pass does, and the louder reading counts, marked "(looped)"); a Footsteps as heard table (each set's mean file LUFS plus its playback volume); every voice clip with its line (`setting.item_tip`'s voice included); every unvoiced line |
| `script_dump.py` | `python3 tools/playthrough/script_dump.py <id\|adventure.json> <out.md>` | every player-facing line with where it lives and when it shows, counted by kind; a Facts section (per item, every sentence in a line about it with a side, a colour or a number, side by side for the script audit); then the item × object matrix per room (Y = a `use_item` line of its own, . = the generic fallback only; from `tools/lint/item-coverage.mjs`) |
| `walkthrough.py` | `python3 tools/playthrough/walkthrough.py <id> [log.md] [--out f] [--intro text] [--people-like obj] [--wait-text text]` | `adventures/<id>/walkthrough.md` from the route, quoting each step's first line when given a play log |

`route.json` and `tour.json` default to `adventures/<id>/scripts/playthrough/`. `--base` (or `PLAYTHROUGH_BASE`) points
at another server. `--settle` is how long the game runs after loading before the first step or a tour stop's state
(play 3000 ms, tour 2500 ms): a spoken opening on timers needs longer, or its lines land on every picture.
The game loads with `?play=<id>&noPatrols` (a tour stop can turn patrols on) and the right-click badge is hidden.

`common.cjs` exports `idle(page, {maxMs, lines, still, onPoll})`: it waits until the game is at rest (`window.__engine.isBusy()`:
no pending delay, sequence beat, traverse, cutscene or line; and `window.__uiBusy()`: no walk, no locked input, no
cinematic) for `still` ms, instead of a fixed sleep. `lines: false` ignores lines being said; `lines: 'last'` waits for
lines still waiting their turn but not the one being said (so a screenshot keeps it). `busyReasons(page, {lines})` says what
keeps the game busy, only what `idle()` waits on with the same `lines` (the voice and how long it has played, a queued
line, pending timers, a cutscene, traverse or walk-in, object runs, a locked moment, the UI); `play.cjs` logs it under
the step that left the game busy (a step's own `maxWait` for a long locked finale). `play.cjs` waits with it before and after every step, and a tour stop with `"wait_for": "idle"`;
`overlaps(page)` lists the on-screen boxes that
cover each other (the subtitle, the password banner, a keypad and the HUD's controls: items, hint, ☰, score, status
line, room name); every screenshot `play.cjs` and `tour.cjs` take is read with it, and an overlap is a route or step
error (exit 1). Give each new piece of UI a tour stop at the moment it appears, so its shot is read.

## route.json: the winning route

A JSON list of steps, played in order through the real game: `play.cjs` sends each one through the player's own click
handlers (`window.__playerClick`, `__playerChoose`, `__playerExamine`, `__playerBack` in `AdventurePlayer.tsx`: a click
on the object's middle with the step's verb and item, so the walk, the stand spot, look and talk ranges and traverses
all run), `route-check.mjs` through the engine (`--engine` makes `play.cjs` do the same). Each step's lines go in the log; a screenshot is taken after it. Write it in the order a person plays, with
`note` headings: `walkthrough.py` turns the same file into the walkthrough.

| Step | Fields | What it does |
| --- | --- | --- |
| `start` | `password` (an id), `dev_skip` (N) or `opening: "skip"` | first, before any action: where the route starts. `password` loads the game as a player who typed that code (`?password=<id>`; `AdventureEngine.startFromPassword`), `dev_skip` from that milestone's state the same way (`?devSkip=N`, a password with `from_dev_skip` N), `opening: "skip"` at the game's start with the intro and prologue skipped by the skip button (the wake-up still plays). Without it a route starts from a fresh game, opening and all. A later leg plays on its own |
| `interact` | `obj`, `verb` (`look`, `hand`, `talk`, `move`, or `use_item` with `item`) | an action on a world object |
| `choose` | `label` | picks the open dialogue's choice by exact label, then choice id, then label prefix, then the one label that contains the words; a miss prints the closest labels |
| `combine` | `a`, `b` | combines two items |
| `examine` | `item`, optional `verb` | looks at (or uses a verb on) an item in the inventory |
| `back` | | the close-up's back button |
| `walk` | `to` | walk across the floor to `[x, y]` (960x720), as a click on the floor; where he stands matters in a room with `walk_area.zones` (route-check puts him there) |
| `keypad` | `keys` | clicks the open keypad's real buttons (`data-key`), then waits until the game is at rest (a solve can start a staged moment: the Marguerite's climax) and logs what the keypad shows and every line said |
| `closewidget` | `within` (ms, default 5000) | waits for a puzzle widget to open (one may open a few seconds after a line), then closes it as a player does: its Step away button, else Escape. Nothing open is fine; one that stays open is a route error |
| `rhythm` | `within` (ms, default 5000) | waits for a rhythm widget to open, shows it, then plays it right through the engine (`finishRhythm(true)`: its `on_solve`), logged as solved through the engine, since a route can't clap in time; route-check.mjs solves it the same way. None opening is a route error |
| `wait` | `ms` (default 3000), optional `text` | stands still (the opening's lines, a pose finishing); logs only new lines |
| `waitcycle` | `cycle`, `phase`, optional `timeout` (default 20000) | waits for a cycle's phase, as a player watching would |
| `note` | `text` | a heading in the log and the walkthrough (not a step) |
| `reach` | optional `view`, `when` (conditions) | the last step of a route that proves a part of the game rather than the win (one leg of a long game, to a milestone): `route-check.mjs` passes when the room and conditions hold there |

On any step: `"wait"` (ms at least after it, default 300; then the route waits until the game is at rest, `idle()` with
`lines: 'last'`, so poses, delays and sequences need no longer wait), `"maxWait"` (the cap on that rest, default 45000),
`"shot": false` (no screenshot), and for the walkthrough only `"say"` (its wording there; `""` leaves it out).
A step that leaves the room while a staged moment (a sequence with a `lock_input` line) is still playing there is a route error too, and one that leaves while the last action still has beats or delays to play a route warning (`leftMidMoment`; a player's click is held, so a route that walks off mid-climax is not what a player sees). `common.idle()` counts a staged moment as busy, so every step waits for one to end.

A step that can't be taken (no such choice, no dialogue open, no keypad button) is a **route error**, logged and
counted; a death stops the run. If the page reloads mid-run (the dev server hot-reloads when another file in
`client/` changes), the game restarts under the route: `play.cjs` says so and fails the run, so run it again. Before and after every step (the first one too) `play.cjs` waits until the game is at rest (`idle()`): nothing timed still to run (a delay, a sequence beat, a pose, a cutscene or traverse), no line holding the picture with `lock_input`, no timed line waiting its turn, no walk or cinematic (an opening's locked sequence can start a moment after load). If the cap passes first (a looping delay), the log says what kept it busy and the route carries on.

```json
[
  { "do": "note", "text": "Day 1, morning: the cell" },
  { "do": "interact", "obj": "tray", "verb": "hand" },
  { "do": "interact", "obj": "cell_door", "verb": "talk" },
  { "do": "choose", "label": "Yard" },
  { "do": "combine", "a": "fishing_line", "b": "bent_spork" },
  { "do": "waitcycle", "cycle": "camera_sweep", "phase": "away" },
  { "do": "interact", "obj": "treeline", "verb": "use_item", "item": "steel_mirror", "wait": 2500 }
]
```

## tour.json: every room in every state

A JSON list of stops. Each starts from a fresh load, sets up a state with engine effects, optionally takes a few
steps, and takes one screenshot named after the stop.

| Field | What it does |
| --- | --- |
| `name` | the screenshot's file name (`<name>.png`) |
| `effects` | engine effects run first (`set_view`, `set_flag`, `add_item`, `show_object`...: any effect from ADVENTURE_SCHEMA) |
| `steps` | `interact`, `combine`, `choose`, `examine` or `back` steps run after (an action that kills, a pose); their sounds and voices start at once, as after a click (`window.__playPending`), so a line timed after a voice (`after_voice`, a queued line) lands when it does in the game |
| `phase_on_enter` | `true`: an `advance_phase` in `effects` runs as in the game, its `on_enter` lines and all. By default the stop's phase is set first and silently: a state's phase is where the game is, not a change the player sees now (what `on_enter` shows or hides is in the state already), so the room is drawn as a player arrives in it |
| `code_banner` | `true`: show the banner of a password the stop's `effects` reach. By default it counts as shown when the player got there (like the phase), so no stop's picture carries a code banner its state only implies; a code the stop's `steps` reach still shows |
| `until` | `[cycle, phase]`: advance the game clock until that cycle is in that phase |
| `advance` | seconds to run the game clock first |
| `patrols` | `true` loads with patrols on |
| `tips` | `true` keeps the first-play tips (the items tip) on; off by default, since every stop is handed its items at once and the one-time tip would cover every picture |
| `settle` | ms after load before the state is set (overrides `--settle`; `0` catches the opening itself) |
| `opening` | `true`: the stop shoots the opening while it plays. By default every stop waits, after the settle, until the opening's lines, poses and walks are done (its lines skipped as a player's Space does, 25 s at most), so no stop acts or is shot mid-wake |
| `film` | `true` (a frame every 2 s), a number of seconds, or `{"every": s, "max": s}`: after the steps, frames `<stop>_film_01.png`… of a moment that plays out (a climax, a finale), each with the subtitles on screen logged in `index.md`, until the game is at rest (no line said or waiting, no timed work, no voice) or `max` (default 90 s); then the stop's own wait, expect and shot. Not with `capture: "on_expect"` |
| `until_end_card` | `true` waits for voices and timed lines to finish, then (up to 90 s in all, or the stop's own number of seconds) for the end card before the shot; full screen holds it back until the last line has been read |
| `score_ok` | `true`: the win card may read a score of 0. Otherwise a scored game's win card at 0 is a step error (a staged ending: start the stop from a password or `dev_skip` with the real score) |
| `expect` | what the shot must show: `{ "line": "substring of the subtitle on screen", "pose": "object id", "visible": [ids], "hidden": [ids], "game_over": "win" \| "lose" \| true, "reason": "substring of the end line", "heroes": 1, "hero_match": "^gus_" }`. Checked at the moment of the shot; a miss is a step error (exit 1), so a stop can never claim a moment its picture missed (an agent can't look at every picture). A `line` must be said by the stop: one already on screen from the load is a miss. `heroes` counts the character (unless he hides) plus every pose of his that shows (`start_hiding` objects, `play_pose` steps, and visible objects whose id matches `hero_match` or `--hero-match`): `1` catches a double hero. Every `pose` and `visible` id that has a sprite must also be drawn in the shot (in the page, inside the window, not see-through): an object the engine shows but the screen doesn't is a miss. `"in_front": [["cat_eating", "chair"]]`: where the two sprites overlap, the first is drawn on top (a miss if it isn't, or if either isn't drawn); `"hero_near": [x, y, within]`: the hero stands within `within` units (default 24) of (x, y) at the shot (a stop that judges where she stands must click: an `on_expect` stop runs its steps without walking her); `"hero_sheet": "tumble_over"`: her figure is drawn from a sheet whose name holds that (a carry drawn with a pose set, which the placement's `sprite_set` doesn't name); `"foreground_over_hero": false`: no `view.foreground` mask drawn at the shot meets her box (Follow the Water's falls fern cut her in two as she went over the lip); `"hover_name": "Amos"` (with the stop's `"hover": "hero"` or an object id: the mouse rests on the middle of his body or the thing first): the name shown beside the cursor (`null`: none), so the hero's hover can't name the table behind him (Halfmoon's first-room panel round 2); `"exit_hint": "The Swath"` (with `"hover"` on an exit): the pill a hovered way out shows, which is not a hover name; `"frames"` is also checked while an `on_expect` stop waits, so a pose's shot lands on the frame named, not the first frame of the pose |
| `kind` | `"death"`, `"pose"` or `"win"` (or a name starting `death-`, `pose-`, `win-`): such a stop needs an `expect` (`game_over`/`reason` for a death or the win, `pose` and `heroes` for a pose). Without one it is a step error (the tour exits 1); `--lenient` makes it a warning |
| `dev_skip` | `N`: stage the state `setting.dev_skip` N sets up first, then the stop's own `effects` (any milestone, without copying its effects) |
| `wait_for` | `"sprite:<object>"`, `"widget"` (a keypad or rhythm widget), `"dialogue"`, `"closeup"`, `"game_over"` (the end card) or `"idle"` (the game has come to rest: `idle()` with the words left on screen), or a list: wait, up to `wait_for_ms` (default 10000), until it is drawn before the `wait` and the shot; never drawn is a step error (a keypad stop that shot an empty room, a death stop shot behind its card) |
| `clicks` | `true`: the stop's `steps` go through the player's own clicks (as `play.cjs`): he walks to his stand spot and into look or talk range first, so the shot shows him where a player sees him instead of acting from across the room; each step waits for rest. Not with `capture: "on_expect"`. With it a step can also be `{"do": "walk", "to": [x, y]}`: a click on the floor there (a floor zone that sets a flag, the Marguerite's moray doorstep) |
| `dark` | `true`: the frame is meant to be near black (a dark room before the light). Without it, a shot under 3% mean brightness is a step error |
| `fade` | `true`: keep the room's fade up from black (`view.enter_fade`) and wait it out before the shot. By default the tour hides it: a stop's state jumps rooms at once, which is not an arrival, and with the clock paused the fade never ends |
| `capture` | `"on_expect"`: shoot as soon as `expect` holds instead of after the whole `wait` (a line or pose that comes and goes): the game is paused from before the stop's steps and stepped 100 ms of game time at a time, checked after each step, up to `wait`, so no moment of 100 ms or more is missed however slow the machine (`wait_for` steps it too; not with `until_end_card`) |
| `wait` | ms before the screenshot (default 1500: let a pose or a fade play) |

```json
[
  { "name": "cell-day", "effects": [{ "type": "set_view", "view": "cell" }] },
  { "name": "cell-night-dummy", "effects": [{ "type": "set_view", "view": "cell_night" },
      { "type": "show_object", "object": "dummy_in_bunk" }], "wait": 2500 },
  { "name": "death-gate", "effects": [{ "type": "set_view", "view": "yard" }],
    "steps": [{ "do": "interact", "obj": "yard_gate", "verb": "hand" }] }
]
```

The tour runs the game on Playwright's clock (`page.clock`, at real speed) and pauses it for each shot: `expect`, the
screenshot and the drawn-sprite check all see the same frozen moment. A screenshot takes half a second or more on a
busy machine, longer than a short pose step (Tilly's climb into the armchair lasts 0.75 s), so a check made after a
running-game shot used to fail on a pose the picture did show. Sounds and voices play in real time whatever the clock
does, so a line timed after a voice can land a little early in game time on an `on_expect` stop.

Cover every view, every state sprite and pose, every death and the win: the tour is what the Art and Sound Director
judges, and anything not on it goes unseen.

## An adventure's own copy

Keep `route.json` and `tour.json` in `adventures/<id>/scripts/playthrough/`. An adventure may keep thin wrappers there
so `node adventures/<id>/scripts/playthrough/play.cjs <out-dir>` keeps working (Blackmarsh and Tilly do): a wrapper only
names the adventure and its own settings, for example Tilly's tour waits out her spoken opening:

```js
const path = require('path');
const { main } = require('../../../../tools/playthrough/tour.cjs');
main(['tilly-and-the-attic-door', process.argv[2] || 'tour-out', process.argv[3] || path.join(__dirname, 'tour.json'), '--settle', '20000'])
  .then((r) => { process.exitCode = r.pageErrors || r.stepErrors ? 1 : 0; });
```
