# advkit: shared build helpers for Adventure Engine adventures

A builder's agent writes an adventure's `scripts/build_adventure.py` and its art scripts (`build_backgrounds.py`,
`build_<hero>.py`, `build_props.py`...) with these instead of copying helpers from another adventure. Everything here
was lifted from Blackmarsh's and Tilly's build scripts, made general, documented and tested.

Needs Python 3.10+, NumPy, SciPy and Pillow (`floors` also needs OpenCV; `voice`, `sfx` and `chiptune` need ffmpeg).

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))   # from adventures/<id>/scripts/
from advkit.adventure import *          # the JSON helpers
from advkit import sprites as S        # the sprite pipeline (painterly sprites)
from advkit import pixgrid as P        # pixel-art games: read every picture on its own grid
from advkit import floors, voice       # floors from a floor mask (made by script or painted); voice takes, attach, talk, report
from advkit import refs                # true-size reference pictures for pose and object prompts
from advkit import keying, edits, wiring   # soft chroma keys; mask edits merged back; death sounds and footsteps
from advkit import walk                # a walking hero's numbers, pace first; feet measured on the sheet
from advkit import sfx, chiptune       # tools/sfx.py and tools/chiptune.py, re-exported
```

| Module | What it is |
| --- | --- |
| `advkit/adventure.py` | Effect, condition, interaction, object, item and hint builders; `same_as`; `sprite_file` (a sprite block whose frame size is read from the picture); `sheet` (a sprite block, and with `at=True` the position, from the sheet's sidecar); the cue pass (`Cues`); `patch`; `write_json`; the showcase conventions (`LINE`, `THEN`, `pocket`, `check_score` (and `max_bonus` for `SCORE(..., bonus=True)`), `check_views`, `check_painted_keypad`, `check_painted_hotspots`); a password's state from a route replayed in the engine (`password_from_route`); a day loop (`DayLoop`, `day_loop`) |
| `advkit/sprites.py` | Keying, cleaning, splitting, scaling, aligning, palettes, compositing behind scenery, mask-edit merges, talking mouths (`blend_mouths`, `mouths_onto`, `talk_overlay`), idle life for still rooms (`idle_loop(kind, ...)`: `pulse`, `flicker`, `drip`, `motes`, `orbit`, `steam`, `glow`, `passing_shadow`; `idle_sheet`); sheets saved with their sidecar (`save_sheet(cells, out, frame_rate=, scale=, anchor=)`: the PNG plus `<name>.json`, which `adventure.sheet()` reads); run sheets (`run_sheet(raw, like, measure='head', order=, anchor='nose', out=, sidecar=)`: a generated run keyed, sized to the still sprite by its head, nose-aligned, feet on one row, sheet + sidecar JSON; `nose_xy`); a stand-in hero drawn by code (`standin_hero(height=240, out_dir=, columns=6)`: idle, walk on the standard cycle, talk, plus a sidecar) |
| `advkit/mouth_audit.py` | The mouth audit: every talking sprite's mouth composited open where the engine draws it, contact sheets at 300%/800% and checks (off figure, drift, far, talk jump); `python3 tools/advkit/mouth_audit.py <adventure.json> [--strict]` |
| `advkit/pixfont.py` | A hard pixel font for words in pixel-art pictures (close-ups, notes, plates): a proportional 5x7 face with lowercase descenders, drawn as data; `draw(img_or_draw, xy, text, fill, scale, anchor)` at whole game pixels (PIL-style anchors), `size()`, `lines()`; an unknown character draws as a hollow box |
| `advkit/pixgrid.py` | Pixel-art games: find a picture's own pixel grid and read one value per cell (never averaged); `fit`, `upscale` by whole numbers, `flat_share` crispness; `same_grid(raw, reference_raw, tol=0.03)` -> `(ok, period, ref_period)`, the install gate (a picture painted at another pixel size gets a re-prompt, never a grid override) |
| `advkit/floors.py` | Floor masks made by script (`floor_mask_from_painting`: a flood fill from seed points, on the pixel grid for pixel art) or painted by the owner, `walk_area` floors traced from them, and `check_floor` to prove a floor stays on the painted floor |
| `advkit/runbook.py` | The owner's art and voice runbook from one declaration (`scripts/runbook.json`): makes every magenta mask and true-size reference it attaches, drops done steps, gathers unvoiced lines (and the lines `voice.py --report` calls reworded) into one batch of takes with cues, writes `RUNBOOK.md`, a self-contained HTML page (pictures inline in attach order, Copy buttons) and dashboard cards; in a pixel-art game every picture prompt ends with the grid ("<W> x <H> game pixels, each a clean square block; match the attached room's pixel size exactly"). `coverage(adventure, runbook)` / `--coverage scripts/runbook.json [adventure.json] [--strict]`: every item icon, `play_pose` sprite, speaker with silent lines and room painting still on a stand-in (a path with "standin" or "placeholder") or missing that no step owns (by its text, a voice step's `speaker`, or a step's `covers`: `item:<id>`, `pose:<object>`, `voice:<speaker>`, `painting:<view>`); an `unvoiced` step with `speaker` gathers only that character's lines (`"hero"`: lines with none), and one with no line left drops out |
| `advkit/refs.py` | True-size reference pictures: the room as the game draws it with the hero pasted at his in-game size (frame x `character.scale` x `depth_scale`, read from adventure.json), cropped and enlarged for a prompt; `walk_guide(height_px)`, the guide attached to a walk ask (head, chin and sole lines, one cell per frame with the feet of the standard cycle from `gait()`) |
| `advkit/voicegen.py` | Record voice takes through the ElevenLabs text-to-speech API from the same takes file `voice.py` installs from: only takes with no raw file, one call each, never retried, credits logged per folder, `--budget`, `--estimate` at `RATE` (0.44 credits a character, measured), `--spent` (Voices below) |
| `advkit/voice.py` | Install voice takes (trim, -16 LUFS; `start`/`end` cut a take), attach them by exact text, `stamp_speakers()` (`message.speaker` from who each clip is recorded in, so `setting.speakers` frames it), `talk()` lines that wait for each other (skippable by default; `lock=True` for a staged moment, `beat()` a silence with a sound before a line, `hold_pose_until_end`), `report()` what lost its voice (combination messages and catch-alls counted; a catch-all with `{item}` or `{object}` in it is a caption by design, listed apart), clip `seconds()` |
| `advkit/audio.py` | Master any sound to an exact loudness (`master`, `master_array`: measure, gain, limiter, measure again; never one-pass loudnorm; `relevel` re-masters a saved clip in place when it is over 1 dB off), `lufs` (short clips measured looped), `mp3_seconds` (a clip's length from its own frames, the same on every machine: what a generator times poses by, never `ffprobe`; Dec 24 2026), and the loudness table (`TARGETS`) with `--check adventure.json`: every sound the game plays, measured as heard; `seamless_loop` cuts a recorded piece into a loop with no jump (`loop_point` on the beat, `make_loop` crossfades, `seam_steps` reads the seam); `small_speaker(path)` reads music through a 200 Hz high-pass (the check warns when a piece loses over 10 dB there) and `eq(x, sr, low_shelf, bell)` is the zero-phase tone curve that lifts a tune out of the bass before its loop is cut; for room beds `joined`, `steady`, `wrap_report`/`wraps_cleanly`, and `master`'s limiter latency-compensated since Dec 22 2026 (no 5 ms gap at a loop's wrap); `regrained(..., jitter, seed, avoid=calls(x, sr))` and `self_correlation(x, sr)` (the check warns at 0.5 or more) since Dec 23 2026 |
| `advkit/cover.py` | Community-card covers: `room_as_played()` draws a view the way the game does (every visible sprite at its place, scale, frame and layer, shadows, filters, lighting, the hero on his spot; `state` from a dev_skip, effects or overrides; pixel grid for pixel art), `collage()` cuts the card cover (`layout: "card"`: one room fading into the card's dark; also rooms on a slant, `"stack"`/`"row"`), `cover_main(SPEC)` is an adventure's whole `build_cover.py` (`--spec` feeds `tools/cover-video.mjs`), `compose_loop()`/`loop_frames()` make the seamless hover loop; `hero()` and `fit_height()` for figures and paintings outside the views |
| `advkit/progress.py` | The status file behind an adventure's one-page progress dashboard (the agent guide's "Progress Dashboard"): counted from `adventure.json` (rooms, items, points, voiced lines, the cost to finish: unvoiced payoff lines, hints and nudges, the rest, in characters and credits) plus the agent's notes (`scripts/progress.json`: phase, steps, checks, issues, spend, room pictures); `python3 tools/advkit/progress.py adventures/<id> [--out status.json]`; the page is `.claude/skills/adventure-builder/progress/index.html` |
| `advkit/keying.py` | Soft chroma keys for painterly sheets on a flat blue or green screen: `screen_key(rgb, screen=, soft=(lo, width) or hard=, despill=, despill_where="all"/"edge", despill_lead=)` returns despilled colour and a 0..1 alpha; `rgba()`, `key_file(path)`, `drop_specks(img, min_px)` (`sprites.key_blue` stays the hard mask for pixel art) |
| `advkit/edits.py` | A generated edit merged back into its painting, only where it was meant to change: `magenta(mask)`, `align()` (ORB + RANSAC on the parts that did not change, crop placement), `warp()`, `changed_near()` (what the model drew past the patch), `weight()`, `blend()`, and `merge()` in one call (grow, feather, sharpen, residual check); `region_from_mask()`; and `patch_fill(img, hole, source)`: something taken out of a pixel-art picture in code, each hole pixel a whole pixel copied from a known patch of the same picture (exemplar inpainting, border first, `row_window`/`same_row` keep a sky's height and a horizon; Halfmoon Ledge's dark opening frame); and `seam_report(img, hole, ignore=)`: the check on any hole filled in code (straight seams on its rim, a lighter, darker or smoother box, `residue`: a blob of the old object or a stray colour left in an otherwise flat fill), empty when clean (Halfmoon's `make.py check` runs it on every code-filled picture) |
| `advkit/imagegen.py` | A picture from a Gemini image model: `generate(prompt, out, refs=(), aspect=None, model=None, dry_run=False)` saves the first picture in the reply (PNG, WebP or JPEG by extension) and logs model, prompt, refs and its cost (`PRICE`, per 1K picture) to `imagegen-log.jsonl` beside it; `budget=` (or `ADVKIT_IMAGE_BUDGET_USD`) refuses a call that would take the adventure over it, and `spent(root)` totals an adventure's logs; a reply with no picture raises `ImageGenError` with the model's words; `image_models()` lists the image models the key can call (free). Default model `gemini-3.1-flash-image`, the house-style model (`ADVKIT_IMAGE_MODEL`; the cheaper 2.5 drew a Blackmarsh room at 1344x768 with its layout moved) |
| `advkit/walk.py` | A walking hero's numbers, pace first (about 9 s across 960 units, changed 10% at a time): `numbers(drawn_footfall_units, columns=4, seconds_across=9.0, width=960)` -> `{walk_speed, frame_rate, slide_pct, footfall, steps_per_second, seconds_across}` (frame rate capped at `MAX_STEPS_PER_SECOND` 3.35 steps a second; `numbers(19.8)` is The Harvest's pilot, 107 at 6.7 fps), `measure(frames)` per frame of a keyed row (planted sole x, its move, its lift, the swinging foot's lift), `footfall(measures, plants=(0, 2), scale=)` the drawn footfall in game units |
| `advkit/wiring.py` | Sounds declared at the moment that plays them: `with_death_sound(game_over, {title: clip})` (only a recorded clip, else the generic sting), `wire_deaths(adventure, rules)` over a whole file, `step_set()` and `set_footsteps(adventure, view_ids, steps)` for a floor that sounds different |
| `sfx`, `chiptune` | Not copies: `tools/sfx.py` (effect and room-bed recipes) and `tools/chiptune.py` (music from a song file), imported on first use |

Tests: `python3 -m pytest tools/advkit` (or `cd tools/advkit/tests && python3 -m unittest`).

## Writing the adventure: `advkit.adventure`

Effects are UPPER CASE, conditions too, an interaction is `I(verb, effects, conditions, item=)`. Every helper
returns a plain dict in the shape `docs/ADVENTURE_SCHEMA.md` describes; extra schema fields pass through as keywords.

| Effects | Conditions | Building blocks |
| --- | --- | --- |
| `M(text, sfx=, voice=, **kw)` message | `F(flag, value="true")` flag_is | `I(verb, then, when=, item=)` |
| `RANDOM(*lines)` | `NF(flag, value)` flag_not | `same_as(interaction, *verbs)` |
| `SF(flag, value)` `SS(obj, state)` | `ST(obj, state)` object_state | `obj(id, name, desc, x, y, w, h, interactions, walk_to=, sprite=, ...)` |
| `ADD(item)` `REM(item)` | `HAS(item)` `NHAS(item)` | `item(id, name, desc, look, icon=, icon_file=)` |
| `SHOW(obj)` `HIDE(obj)` | `INV(view)` view_is, `NOT_IN(view)` | `combo(a, b, result, message, consumes=True, then=)` |
| `VIEW(view, at=(x, y))` | `ANY(*c)` `ALL(*c)` | `H(text, when=, nudge=, voice=, nudge_voice=)` hint (voices may reuse a clip whose words match) |
| `SCORE(id, pts)` `DELAY(s, effects)` | | `sprite(file, fw, fh, columns, rows, fps, scale, **kw)`; `sprite_file(path, columns, rows, fps, scale, root=, **kw)` reads fw, fh from the PNG; `sheet(path, root=, at=False, **kw)` reads everything from its sidecar |
| `IF(when, then, else)` `DLG(prompt, choices)` `CH(label, then, when=, say=, words=)` | | `pose(obj, seconds, after)` `play_pose(obj, seconds, steps=, also=, then=, instead_of=, sound=, effects=, at_frame=)` `pose_step(obj, seconds, sound=, effects=, at_frame=)` |
| `DIE(title, reason)` `WIN(title, reason)` `SOUND(key)` `ANIM(obj, anim)` | | `START_HIDING` `STOP_HIDING` |
| `U(item, then, when=)` use_item shorthand | | `prop(id, name, x, y, sprite, visible=)` a sprite-only scenery object |
| `BEAT(*effects, after_voice=, wait=, at_voice=)` a `sequence` beat | | `depth_at(area, y, x=)` the floor's `depth_scale` at a spot (walk_area, view, or (adventure, view_id)) |

```python
door = obj("cell_door", "Cell Door", "Riveted steel.", 788, 70, 95, 592, [
    I("look", M("Half an inch of riveted steel.", voice="door_look")),          # voice tag -> audio/voice/door_look.mp3
    *same_as(I("hand", DLG("\"Yard, Mulvaney?\"", [                               # one dialogue on Hand AND Talk
        CH("Yard.", [M("Cuffs, stairs, then: sky."), VIEW("yard", at=(480, 640))]),
        CH("Not today.", [M("\"Suit yourself.\"")]),
    ]), [F("time", "morning")]), "talk"),
    I("use_item", [M("I slide the stamps through the slot.", sfx="slot_clank"), REM("stamp_book"), SF("bribed"),
                   SCORE("bribe", 3)], [F("knows_debt")], item="stamp_book"),
], walk_to=(760, 640, "right"))
```

- `obj()` refuses a hotspot off the 960x720 canvas. Plain hotspots are placed by their top-left corner; with
  `sprite=`, `x, y` is the sprite's bottom-centre anchor.
- `I()` refuses a `use_item` without `item=`. The engine runs the first interaction whose conditions hold, so put
  the specific ones first. Hints are the other way round: the last match wins.
- `play_pose("tilly_ride", 6.2, also=["pepper_gone"], then=[...])` is the `play_pose` effect: a hidden
  `pass_through` pose sprite in the player's place for 6.2 s, then it is put away, he is back and `then` runs.
  `steps=[("tilly_climb", 0.75), ("tilly_sit", 5.4), ("tilly_climb_down", 0.8)]` plays poses in turn;
  `hide_player=False` plays someone else's sheets in sequence (Biscuit's three-sheet trot); `instead_of=["biscuit_loaf"]`
  hides what the pose stands in for and brings it back after; a step `(obj, seconds, sound)` (or `sound=`) plays a
  sound as it shows, and `pose_step(obj, seconds, effects=[HIDE("magnet")], at_frame=3)` (or a 4th/5th tuple element)
  runs its deeds as it shows or that many frames in. Prefer it for new work; a sound on a looping sheet's frame is the
  sprite's `frame_sounds`.
- `CH(label, then, say=clip)` is a choice the hero says aloud: a `SEQ` whose first beat is his line (the label without
  quotes, or `words=` for an action label like "[Just nod]") with the choice's state effects, and whose second beat
  (`after_voice`) holds the answer, sounds and staging. `words=` without `say=` is a line not recorded yet. Without
  either, `CH` is the plain choice it always was. The validator's choice-voice lint warns on a voiced game's silent choices.
- `BEAT(..., at_voice=voice.marks()("floor_crack_4", "CLINK"))` fires a beat at a mark inside the previous beat's
  clip (or when it ends, if sooner): a clink on the word CLINK, a purr on Purr. `voice.marks()` reads
  `audio/voice/marks.json` (`{"clip": {"WORD": seconds}}`) and refuses a missing mark or one past the clip's end.
- `depth_at((adventure, "attic"), y)` gives a pose sheet the same size the engine draws the hero at, so a
  `play_pose` sprite fits his spot without a hand-tuned scale.
- `pose("gus_kneel", 3.2, after=[...])` is the older recipe (start_hiding, show_object, delay_then): the same on
  screen, kept because Blackmarsh's generator uses it. `one_hero=True` names the pose sprite as the hiding pose
  (`start_hiding.object`), so the engine puts away a pose shown before it (lying on the bunk, then kneeling at the
  bowl) and the hero is never on screen twice; `hero_pose(obj)` is the same start for a pose held by hand (its own
  `stop_hiding` later). `bare_poses(adventure, "gus_")` lists the hero's poses still shown after a bare `start_hiding`:
  assert it is empty in the generator (Blackmarsh does), instead of patching the built file.

### Creatures that answer

**`creature(id, name, desc, at, look, hand, talk, spr, *, on_enter=None, room=None, flee=None, fly=None, size=(30, 30),
hide=True, fx=(), stateless=False, enter=None)`**: a small animal that answers Look, Hand and Talk where the hero stands (every interaction
`in_place`, `look_range` and `walk_to` off), from Follow the Water's living world (Ground Rule 25). `look`/`hand`/`talk`
are a line or effects. `spr` is its resting sheet (`sheet(..., pass_through=False, hit_min=26)`; give a resting animal
idle frames and a slow `sequence`, mostly frame 0, so it is never a statue). `flee=(path, seconds, facing)` sends it off
on a Hand (`move_object`, hidden at its end unless `hide=False`, the runner sheet `fly=` shown instead of sliding the
resting one) and adds the effects that put it back to `on_enter[room]` (a dict the caller merges into each view's
`on_enter`; `room` defaults to the id up to its first underscore). With no `flee` it never leaves: give its Hand a
sound (`fx=`) so the click is heard, and it adds no state to the soft-lock search at all. Returns the creature and its
`<id>_run` prop when it has one.

`stateless=True` (Follow the Water since round 15) writes the engine's object `leave` and `enter` instead
(ADVENTURE_SCHEMA → Coming and going): the flee is its `leave` (drawn with `fly`), `enter=(path, seconds, facing[,
sprite])` walks it in to `at` each time she enters the room, and there is no hide, show, move, `on_enter` or `_run`
prop at all, so nothing for the proof. Keep the state mode (with `on_enter`) for a creature something else sends off.

    ON_ENTER = {}
    ruin_objs += creature("ruin_coati", "Coati", "A coati.", (520, 482), "Tail up like a flagpole.",
                          "It trots off up the stair.", "It keeps rooting.",
                          sheet("sprites/coati.png", root=SCN, pass_through=False, hit_min=26, flip=True,
                                sequence=[0] * 16 + [1, 1, 0, 2]),
                          on_enter=ON_ENTER, flee=([(500, 400), (490, 150)], 2.4, "left"),
                          fly=sheet("sprites/coati_walk.png", root=SCN, pass_through=True, flip=True))

### Warned deaths and played room changes

**`WARNED(flag, warn, die, when=(), verb=None, item=None)`**: King's Quest fair danger on one verb. The first careless
try only warns (its effects `warn` and `SF(flag)`), the second runs `die`. Returns the deadly interaction first (first
match wins): as `(effects, conditions)` pairs, or with `verb=` (and `item=` for `use_item`) as two `I()` interactions.

**`FADE(then, seconds=0.45, hold=0.5, back=0.7)`**: a short dip to black with `then` (a `VIEW`, a room change) run
inside the hold: `CUE("fade_to_black", ...)` plus a `DELAY` just past the fade, so the new room comes up out of the
black instead of cutting.

```python
brook_moves = WARNED("brook_warned", [M("Too quick and too wide for me.")], [DIE("Swept Away", "...")], verb="move")
FADE([VIEW("village", at=(118, 676))])
```

### Lying down, walk-outs, copied answers and fallbacks

**`lie_down(pose_id=None, steps=(), then=(), at=None)`** → a `start_hiding` effect with its way in (ADVENTURE_SCHEMA →
Getting into and out of a hiding pose): he hides at once, each step shows in his place in turn, then the hiding pose
`pose_id`, then `then` runs, only if he is still lying there. `at` is where he stands when he gets up ((x, y),
(x, y, facing) or a dict). Use it instead of `start_hiding` + `delay_then` + `IF(is_hiding)` timed by hand: change a
step's seconds and `then` stays in step (`steps_seconds(effect)` reads the total if you need it).

```python
lie_down("gus_lie_back", [("gus_sit_edge", 0.6, "bunk_creak"), ("gus_bunk_swing", 0.4)], then=[SF("eyes_shut")], at=(300, 610, "down"))
# → {"type": "start_hiding", "object": "gus_lie_back", "at": {"x": 300, "y": 610, "facing": "down"},
#    "steps": [{"object": "gus_sit_edge", "seconds": 0.6, "sound": "bunk_creak"}, {"object": "gus_bunk_swing", "seconds": 0.4}],
#    "then": [{"type": "set_flag", "flag": "eyes_shut", "value": "true"}]}
```

**A walk-out: `TRAVERSE(path, seconds=None, sprite_set=None, from_here=True, facing=, then=)`** → a `traverse` with
`from_here: true` (keywords pass through). He walks from wherever he stands to
the path's last point by the floor's own shortest path, at his walk pace, the walk frames stopping as he arrives; if he
is already there (under 4 units) there is no walk, he turns to `facing` and `then` runs at once. The room change goes in
`then`, so it waits for him to reach the door. Keep its arrival spot (the `set_view` `at` in `then`) clear of every
person and prop in the next room: the validator's stand-spot lint checks every arrival.

```python
AT_DOOR = (812, 640, "right")
walk = TRAVERSE([AT_DOOR[:2]], sprite_set="walk", from_here=True, facing=AT_DOOR[2], then=[VIEW("yard", at=(480, 640), sound="door_clunk")])
# → {"type": "traverse", "path": [[812, 640]], "sprite_set": "walk", "from_here": true, "facing": "right",
#    "then": [{"type": "set_view", "view": "yard", "at": {"x": 480, "y": 640}, "sound": "door_clunk"}]}
```

(If he may be lying down, get him up first: Blackmarsh's `walk_out()` wraps it in `IF([{"type": "is_hiding"}], ...)`
with his get-up steps.)

**`answers_like(own, copied)`** → a list of interactions: the object's `own`, then deep copies of `copied` (another
thing's interactions), leaving out every copy that the object's own or an earlier copy always beats (first match
wins). For a person standing at the bars who answers Hand and Talk like the bars: the copies the validator's
`shadowed` lint would flag never get written.

```python
obj("shower_kroll", "Kroll", "Kroll, tapping his baton.", 600, 640, 60, 200,
    answers_like([I("look", M("Kroll, tapping his baton."), [F("knows_debt")])], byid["shower_bars"]["interactions"]),
    sprite=sheet("sprites/kroll_shower.png", root=SCN))
```

**`fallback_pools(pools, where="fallbacks")`** → an object's `fallbacks` dict, checked: verb → list of lines (a string
is one line), verbs `look`, `move`, `hand`, `talk`, `use_item` only (an object has no `empty`, `self` or `combine`);
`{object}` and `{item}` are filled in, lower case, and a line with `{item}` is used only with an item in hand. `obj(...,
fallbacks=)` calls it for you. A person who answers any item in his own voice raises the item-coverage lint's count.

```python
obj("kroll_face", "Kroll", "Kroll at the window.", 720, 180, 60, 70, [...],
    fallbacks={"use_item": ["Kroll eyes the {item}. \"Put that away before I make it evidence.\""], "hand": "\"Touch me again, Gus.\""})
# → "fallbacks": {"use_item": ["Kroll eyes the {item}. ..."], "hand": ["\"Touch me again, Gus.\""]}
```

### Showcase conventions (Tilly's, shared)

```python
SAY = lambda text, clip=None, lock=False: LINE(text, clip, lock)    # a line by clip name: audio/voice/<clip>.mp3
THEN(SAY("I did it!", "lock_open", lock=True), SS("door", "open"), voices=VOICES)   # the deed once the line is said
SEQ(BEAT(hi), after_line(hi, GRANDPA("Warmer!"), voices=VOICES))    # a middle beat: after the line before it (its take, else its reading time)
pocket("magnet", "Horseshoe Magnet", "It sticks to anything iron. Even Grandpa's spoons.", "gear", SAY("It sticks to metal!"))   # icon_file items/magnet.png
fill_made_stats(adventure, {"VOICED_LABEL": "lines voiced"})         # the About numbers counted: DEATHS, VOICED, LINES, MAX_SCORE, PAINTINGS placeholders (card_counts, deaths)
check_score(adventure); check_views(adventure)                        # max_score == the points; every object in a view
setting["passwords"] = [password_from_route(adventure, ROUTE, "key", "Got the key!", "PEPPER", reveal_when=[F("key_caught")])]   # its state from the route
check_painted_keypad(design_prompt("design.md", "### 1."), lock)    # the room's prompt paints the keypad as built
check_painted_hotspots(["lantern", ("toy chest", "chest"), "round window"], adventure, "attic")   # every painted thing has a hotspot
```

`THEN` waits for the recording (`after_voice`) when the line is voiced (its own `voice`, or its text in `voices`,
the voices.json map `voice.attach` will apply), else for its reading time: never a delay timed to a clip.
`check_painted_keypad` raises unless the prompt names the key count (word or digit) and every key's colour: run it in
`make.py check --strict` so a painting's facts are written back into its prompt (ART_GUIDE -> Painted Facts).
`check_painted_hotspots` raises unless every thing the painting shows (a name, or a tuple of names for one thing) has an
object in the view whose id or name equals it or holds it as whole words: a painted teddy the player clicks must answer.

### A day loop: `DayLoop`

A game that runs on days (Blackmarsh's morning, evening and night, yard days and shower days) declared once:

```python
day = DayLoop(slots=("morning", "evening", "night"), schedule=("yard", "showers"),
              daily={"went_out": "false"},                           # put back at every wake
              on_enter={"night": [VIEW("cell_night")]}, on_wake=[VIEW("cell"), SS("tray", "full")],
              labels={"morning": "Morning", "evening": "Evening", "night": "Night"},
              day_labels={"yard": "Yard day", "showers": "Shower day"})
setting["flags"] = {**day.flags(), "other": "false"}                 # morning of a yard day
I("hand", DLG("Yard?", [CH("Yard.", [*day.to("evening", SF("went_out")), VIEW("yard")])]), day.when("morning", "yard"))
I("hand", day.sleep(M("Six a.m. The count.")), day.when("night"))   # the bunk: tomorrow, schedule turned
I("hand", day.next(), day.when(("morning", "evening")))               # a clock that only goes on
setting["status_line"] = day.status_line(extra=[([F("went_out", "false")], "knock to go out")],
                                         tomorrow_from="evening", goals=[([F("bribed")], "Signal the pines")])
```

`when(slot, day)` is the gate (a name or a tuple of names, None = any), `to(slot)` moves the clock within the day,
`sleep()` ends it (daily flags back, the schedule turned, the first slot's `on_enter` after `on_wake`), `next()`
does whichever comes next, `cycle()` lists every (slot, day) the loop visits. The soft-lock property it keeps (and its
test proves): from any point, every slot-and-day gate opens again within one cycle, provided every slot has a way on
and nothing else writes the two flags.

The pieces a generator wires, each tested: `bunk(verb="hand", lines={slot: effects}, stage=fn)` gives the
clock-moving interactions, one per slot (the last sleeps; `stage` wraps the move: lie down, fade to black);
`gates({room: (slot, day)})` gives each room's conditions; `status_entries(slots, extra=, tomorrow=, fallback=)` gives
one block of status-chip entries in an order you can splice between your own (Blackmarsh puts its chow entries between
the morning and the evening ones); `wake_order=("time", "daily", "rotate")` orders the wake's first effects. Or all
in one call:

```python
day = day_loop(schedule=("yard", "showers"), daily={"went_out": "false"},
               gates={"yard": ("morning", "yard"), "showers": ("morning", "showers"), "chow_hall": "evening"},
               bunk={"stage": fall_asleep}, hud={"tomorrow_from": "evening"})
# day["loop"], day["flags"], day["bunk"], day["gates"]["yard"], day["hud"]
```

Blackmarsh declares its loop this way (`DAY` in `scripts/build_adventure.py`: the conditions, `WAKE`, `TO_EVENING`,
`LIGHTS_OUT`, the initial flags and the status chip's day plan), with a byte-identical `adventure.json`. Its bunk stays
its own (a dialogue with a choice, the forced shower day, the dummy), so it uses `when()`, `to()` and `sleep()` rather
than `bunk()`.

### The cue pass: sounds in one table

Write each sound once, against the moment that makes it, instead of on every line. A reworded line that loses its
sound is an error, not silence.

```python
cues = Cues()
cues.add(says("door bangs shut", "walks me back"), "door_slam")     # a message containing any of these
cues.add(shows("tray"), "slot_clank")                               # an object appearing
cues.add(effect_is("set_view", view="yard"), "gate_buzz")            # any effect with these fields
report = cues.apply(adventure, voice_dir="audio/voice")              # raises ValueError if a cue matched nothing
print(report["hits"])
```

`apply()` walks every effect list in the adventure (interactions, dialogue choices, branches, delays, `on_enter`,
combinations, events, dev skips...), never condition lists. It adds a `play_sound` after each match, turns
`M(..., sfx=)` tags into `play_sound` effects and `M(..., voice="key")` tags into `voice` paths. With
`strict=False` it reports unmatched cues in `report["unmatched"]` instead of raising.

### Patching (when you must)

Declare everything at the object. When a later pass has to change interactions found by search, use `patch()`, which
fails if the search matched nothing:

```python
patch(door["interactions"], lambda it: it.get("item") == "stamp_book", lambda it: it.update(then=pose("gus_slot", 3) + it["then"]))
```

### Writing the file

```python
write_json(adventure, "adventures/<id>/adventure.json")
```

The canonical format: indent 2, real UTF-8 (`ensure_ascii=False`), every `[x, y]` pair on one line, a final newline.
It refuses to write while an `sfx=`/`voice=` tag is untranslated (run the cue pass first). `dumps()` returns the text.

## Making the sprites: `advkit.sprites`

Raw pictures stay untouched under `raw/`; a script turns them into game art the same way every time. Images are
NumPy arrays (RGB `(h, w, 3)`, RGBA `(h, w, 4)` uint8).

**1. Key the blue.** `rgb, fg = S.keyed("sprites/raw/hero_raw.webp")` (screen when `b > 140`, `b - r > 90`,
`b - g > 90`; tune with `b_min=`, `margin=`). For smooth painterly sprites, `rgb, alpha = S.soft_key(rgb)` gives a
soft edge and despill, and `S.warm_edges(rgb, alpha)` recolours the navy outline.

**2. Clean the mask.**
```python
fg = S.drop_ground_line(fg, bottom_rows=30)       # a drawn ground line, checked only in the bottom rows
fg = S.strip_thin(fg, iterations=6)               # drop a fence wire or mesh square, keep the solid figure
fg = S.split_touching(fg, count=4)                # four figures whose hands touch
```

**3. Split into frames,** in reading order: `fs = S.frames(rgb, fg, min_px=3000, row_height=200, fill_holes=True)`.
`group=12` keeps a smoke puff or a loose blade with its frame; `count=N` splits touching figures first.
`S.components(fg, ...)` gives `(slice, mask)` pairs if you need the positions.

**4. Scale to the game.** *Painterly sprites:* average colour over the figure's own pixels (never the blue screen,
which darkens thin or dithered art): `fs = S.scale_to(fs, 96)` (median height to 96 px; `measure="w"`/`"max"`), or
`S.shrink(f, k)`. *Pixel-art games:* never average. A "VGA pixel art" picture is already drawn on a grid of big
pixels; read it on that grid, one value per cell (`advkit.pixgrid`, below). Averaging is what made Blackmarsh's first
version blurry.

**5. Line them up.**
```python
cells, W, H = S.cells(fs, anchor="head")          # head still, feet on the bottom row; "pole", "feet", "left", "right"
cells, W, H, at = S.align(fs, anchors)            # any points: a hand on a grab bar
sheet, W, H, pos = S.place_at(fs, anchors, targets, scale=0.27)   # each frame where it happens in the room (a climb)
```
Anchors: `S.head_x(f)`, `S.feet_xy(f)`, `S.top_xy(f)`, `S.pole_x(f)`.

**6. Sheets.** Loops are columns: `S.loop(cells, [0, 0, 0, 1, 0, 2, 2, 0])` at 1.5 to 2 fps. Directions are rows:
`S.grid([right_cells, down_cells, up_cells])`. `S.steps(fs, 6)` spreads 5 frames over 6 columns. `S.mirror(f)` turns
a figure round; `S.outline(f)` adds a dark one-pixel outline.

**7. Colours.** One palette per painterly character: `apply = S.palette(all_frames, 32)`, then `apply(sheet)`.
Pixel-art pictures keep the colours they were drawn with (no palette cut). `S.snap_to_grid(box, 4)` cuts on whole
game pixels and `S.upscale(f, 4)` pastes a game-pixel prop onto a screen-pixel sprite. `S.pixelate()` (average a
smooth painting down to blocks) refuses to run unless you pass `allow_average=True`: it is not for pixel art.

**8. Make it belong.**
```python
cell = S.behind(cell, room_region, gate_mask, mesh=S.lattice(cell.shape[:2], 7))  # behind a painted gate and fence
room = S.merge_edit("backgrounds/raw/hall.webp", "backgrounds/edits/hall_edit.webp", (300, 548, 390, 592))
after = S.changed_only(before_rgb, edit_rgb, threshold=60, ignore=[(180, 640, 440, 740)])
rug, (left, top) = S.decal(flat_rug, [(410, 600), (530, 600), (560, 660), (380, 660)])  # lies flat in the floor's perspective
S.save(sheet, "sprites/hero_walk.png")
```
`S.paste(cell, f, x, y)` alpha-pastes in place.

**9. Talking.** Generated talking frames never line up with the idle frame (the head moves, the size drifts), so
blend only their mouths onto it after lining the faces up (template matching on the eyes and nose):
```python
talk, matches = S.blend_mouths(idle_frame, talk_frames, mouth=(150, 150), order=[None, 3, 1, 2])  # closed, oo, oh, ah
rows, score, scale = S.mouths_onto("sprites/hero_sit.png", 11, idle_frame, talk[1:], (150, 150))  # a pose sheet's rows
```
`mouth` is the mouth's centre in the idle frame; `radius=(42, 24)` the ellipse that is copied (feathered), `box` the
face template (default: the band above the mouth). A match score under about 0.6 means a face wasn't found. Then cut a
full talking sheet (the sheet again per mouth shape) down to the mouth patches for a sprite's
`talk_overlay`: `sheet, spec = S.talk_overlay(base_png, talk_png, fw, fh, columns, shapes, out="sprites/x_mouth.png")`;
`spec` is the JSON (`file`, `frame_width`, `frame_height`, `shapes`, `columns`, `anchor`). One column when every patch
is the same picture; `threshold=` and `pad=` tune what counts as the mouth.

**10. Light.** A generated figure is lit like the hero; one that sits in a shady corner glows on top of the painting.
Grade it toward the shade it sits in: `shade = S.room_colour("backgrounds/attic.webp", (900, 640, 940, 690))` (the mean
colour of a box beside it, 960x720 units), then `S.shade_to(frame, shade, amount=0.18, darken=0.06)` on every frame
(the hue moves, alpha is kept). Grade every sheet of the creature the same, easing `amount` to 0 where it walks into
the light (Tilly's Biscuit: `build_sprites.py`, `build_walkout_poses.py`).

**11. Idle life.** A room with nothing moving reads as a picture. Make the usual fixes from the painting itself, in
its own pixels (a pixel-art room on its game grid, `advkit.pixgrid`):
```python
glow = S.pulse(room, (276, 150, 376, 230), frames=8, amount=0.25)       # a painted light breathing (frame 0 = painting)
tube = S.flicker(room, (224, 4, 258, 30), pattern=S.FLICKER)            # a stuttering tube: one frame per letter
drop = S.drip(146, colour=S.room_colour(painting, (250, 210, 262, 218)))  # swell, fall, splash: one-pixel art
dust = S.motes((44, 60), count=7, seed=1)                                # specks turning in a shaft of light
moth = S.idle_loop("moth", (50, 34), centre=(25, 17), radius=(21, 13))  # a moth round a lamp, wings beating
puff = S.idle_loop("steam", (104, 130), [(28, 0.0), (62, 0.33)])          # dithered puffs rising and thinning
warm = S.idle_loop("glow", (100, 80), colour=(255, 120, 40))              # a light breathing on the floor
boots = S.idle_loop("footsteps_past", crop, lit, frames=24, walk=6)       # a lit door gap, boots going past
spr, (x, y) = S.idle_sheet(glow, "sprites/chase_glow.png", (276, 150), room_size, frame_rate=6, pass_through=True)
```
`idle_sheet` saves the row and returns the object `sprite` block (scale = 960 / painting width) and its position
(the box's bottom-centre, 960x720); give the object `prop(id, name, x, y, spr)`. `idle_loop(kind, ...)` calls any of
them by name (`IDLE_KINDS`: pulse, flicker, drip, motes/dust, orbit/moth, steam/smoke, glow,
passing_shadow/footsteps_past). Blackmarsh's `scripts/build_idle_life.py` makes all six of its loops this way.

**Then print what the JSON needs** (frame size, columns, scale, position) and put those numbers in
`build_adventure.py`.

## Pixel-art games: `advkit.pixgrid`

The method for every picture in a `setting.pixel_art` game (ART_GUIDE → Pixel-Art Games). Gemini draws "VGA pixel
art" on a grid of big pixels (about 2.87 raw pixels a cell for Blackmarsh's rooms, about 5.3 for its people sheets)
with soft edges between cells. Find the grid, read each cell at its centre, and draw the result with whole-number
pixels. Never average, never resample by a fraction, never cut the palette.

```python
from advkit import pixgrid as P
low, grid = P.read(P.load("backgrounds/raw/cell.webp"))      # one pixel per cell; grid = (step_x, step_y, ox, oy)
room = P.fit(low, (480, 270))                                # crop or pad to the game size (never resample)
P.save(P.upscale(room, 4), "backgrounds/cell.webp")          # 1920x1080, hard 4x4 pixels (lossless WebP)

sheet = P.load_rgba("sprites/raw/gus_walk.png")              # a keyed sheet (S.keyed / S.soft_key first)
frame = P.cells(sheet[y0:y1, x0:x1], P.grid_of(sheet[..., :3]), off=(y0, x0))  # read on the SHEET's grid
```

- `grid_of(rgb, step=None)` measures the cell size; pass `step=` when a picture is too plain to measure (a bare wall)
  and the phase is still fitted. A state edit (the same room with one change) is read on the ROOM's grid, so its
  cells line up with the room's: `P.sample(edit, *room_grid)`.
- Sprites go in at `scale` = (960 / game width) / k for a sheet drawn with k sheet pixels per game pixel: 2.0 for a
  one-pixel-per-game-pixel sheet in a 480-wide game, 0.5 for a 4x sheet. Never 2.3 or 2.5: the validator warns.
- **Prove it without eyes:** `python3 tools/check-pixel-art.py adventures/<id>/adventure.json` checks every background
  and sheet is drawn in whole, flat game pixels (`P.flat_share`) with no soft edges, and exits 1 if not. Headless
  screenshots hide GPU blur, so this, not a screenshot, is the proof.

Blackmarsh's `scripts/pixgrid.py` is the original; the functions have the same names and signatures.

## Floors: `advkit.floors`

Don't eyeball a floor. Every walking room gets a **floor mask**: the room painting with every bit of open floor pure
magenta (#FF00FF), kept as `backgrounds/floor_masks/<view>.png` (a working folder the packer leaves out). The agent
makes it; the owner only paints one if the script can't:

```python
from advkit import floors
m = floors.floor_mask_from_painting(
    "backgrounds/cell_day.webp",                     # the installed painting
    seeds=[(480, 640), (400, 690), (700, 640)],      # 960x720 units: one on every differently lit patch of floor
    grid=4,                                          # pixel art: read on its own grid ("auto", a cell size, or pixgrid's tuple)
    exclude=[[0, 400, 348, 320]],                    # furniture of the floor's colour, top to base (so the floor behind it goes too)
    include=[[440, 606, 87, 52]],                    # floor-level things he may stand on: a drain, a puddle
    out="backgrounds/floor_masks/cell.png")          # the magenta mask file, the painting's size
view["walk_area"] = floors.walk_area_from_mask(m, inset=(40, 14))   # floor + `blocked` islands (+ depth_scale if painterly)
```

- `floor_mask_from_painting(img, seeds, tolerance=28, grid=None, exclude=(), include=(), palette=(), smooth=3,
  raw_tolerance=40, max_hole=2500, open_cells=1, out=None) -> (720, 960) bool`. Colours are compared after a
  `smooth` x `smooth` blur, so a dithered (Bayer, checker) floor reads as one colour, and each game pixel must itself
  be a floor colour (`raw_tolerance`), so outlines, rails and fence wire stop the fill. Holes under `max_hole` square
  units (stains, specks) are filled; bridges `open_cells` wide are cut. `palette` adds floor colours.
- **Look at the mask once** (`node tools/preview-hotspots.mjs <adventure> <view> --clean --mask <png>` tints it) and fix
  what a colour can't know, in `exclude`/`include`: furniture of the floor's colour, the floor behind furniture
  (he is always drawn over the painting: cover a thing from its top to its base), walls of the floor's colour (a
  concrete yard's back wall: cut along its foot), and a night or dark variant of a room (reuse the day mask:
  `save_floor_mask(day_mask, night_painting, path)`).
- `save_floor_mask(mask, painting, path)` writes any mask the owner's way. `floor_mask(path)` reads either kind back
  (magenta on the painting, or white on black, any size).
- `walk_area_from_mask(mask, inset=14, simplify=4)` traces the largest floor at least `inset` units inside the mask
  everywhere (the trace allows for its own simplifying), in 960x720 units; unpainted islands become `blocked`.
  `inset=(x, y)`: sideways about half the hero's stance at his scale (Gus at 2x: 40), 14 front and back.
  `floor_from_mask` is the outline alone.
- Prove it: `node tools/preview-hotspots.mjs <adventure> <view> --check --mask <png> --clean --ghosts` exits 1 and lists
  every spot where the floor leaves the mask and every stand point the game needs (start, `walk_to`, `set_view` "at")
  that is off it; then look once at the ghosts picture. `--floors floors.json` checks a sidecar floor before the
  generator reads it. In Python: `check_floor(floor, mask, inset=10)` returns the bad points.

The worked example is `adventures/blackmarsh/scripts/build_floors.py`: every room's seeds and excludes, masks into
`backgrounds/floor_masks/`, floors into `scripts/floors.json` (the generator reads it), `--check` for drift and
stand points, `--compare` against the floors in adventure.json.

## Voices: `advkit.voice`

One route for every adventure: record through the ElevenLabs text-to-speech API with `advkit.voicegen` (one take per
line, never retried; the key is the environment's network secret, never the connector and never a key in code or
chat), then install with this module. Both read the same takes file.

**0. Record.** `python3 tools/advkit/voicegen.py scripts/voice_takes.json --budget <credits>` records every take whose
raw file is missing: it sends `"{tag} {text}"` (the tag is an acting cue in square brackets, read as direction) to the
take's `voice_id` (or the file's) with Eleven v4, saves it at `take`, and logs characters and credits (the
`character-cost` header) to `credits.log` in the take's folder. Eleven v4 bills about 0.44 credits a character on the
standard library voices (`RATE`; measured from Blackmarsh's and Halfmoon's logs, the narrator David included), so
`--estimate` prices a batch before it is sent and `--budget` stops before a take that would pass the cap (credits
logged under `audio/voice/source/`). A showcase's `make.py voices` writes the takes from its runbook's voice steps
and runs this within `scripts/caps.json`.

**1. Install.** A takes file lists each raw take (kept untouched in `audio/voice/source/`), its clip name and the
line's exact text as the game shows it (no acting cues):

```json
{"target_lufs": -16,
 "takes": [{"take": "audio/voice/source/r6/lock_no_clue.mp3", "clip": "lock_no_clue",
            "text": "Hmm. I don't know the colors yet. Grandpa hid a clue somewhere!"}]}
```

`python3 tools/advkit/voice.py scripts/voice_takes.json` (from the adventure folder) trims the silence, masters each
take to -16 LUFS under a limiter (measure, gain, limit, then measure the result and re-gain until it is within
±0.5 LU: `voice.level`, which says so if a peaky take never gets there; never one-pass loudnorm), writes `audio/voice/<clip>.mp3` and
merges `audio/voice/voices.json` (exact text → clip). Installed clips are left alone unless `--force`; optional
`start` cuts a spoken cue off the head, `fx` adds ffmpeg filters (a voice through a door). In Python:
`voice.install(takes)`, `voice.master(src, dst, target=-16)`, `voice.level(wav, dst, target, tol=0.5)`,
`voice.lufs(path)`, `voice.stale(adventure, voices)` (the reworded lines' texts).

**2. Attach by exact text** in the generator, after the JSON is built:

```python
voices = json.load(open("audio/voice/voices.json"))
voice.attach(adventure, voices, keys=(("text", "voice"), ("nudge", "nudge_voice"), ("reason", "voice")))
```

A reworded line simply goes unvoiced: never mis-voiced. The validator errors on a line whose `voice` was recorded for
other words, and warns about takes that exist but aren't attached.

**3. Lines that follow lines.** One clip plays at a time and a new voice stops the last. Never hand-time the next line
from a clip's length:

```python
then = voice.talk(M("Psst. Pipe's open.", voice="audio/voice/p1.mp3"),
                  M("Who's there?", voice="audio/voice/g1.mp3"), SF("met_preacher"),
                  M("A friend.", voice="audio/voice/p2.mp3"))
voice.queue_lines(adventure)        # or: every effect list in the adventure that says two or more voiced lines
```

A generator that writes each exchange as one plain list (Blackmarsh) runs `voice.chain_all(adventure, gap=0.5)` once
every line has its voice: `chain()` per list, with a conditional line counted as a line, a `beat()` silence (and its
sound) before a lone line too, a pose's ending `delay_then` always held to the last line, and an AssertionError on a
branch with two voiced lines or a deed that would turn a later line; `voice.unmarked(adventure)` lists `beat()` marks
left on unvoiced lines. New generators call `talk()` where they write the lines.

`talk()` returns one `sequence` effect: each voiced line is a beat that waits for the clip before it (`after_voice`,
plus `gap=0.4` s), unvoiced lines and sounds ride with the line before them, all state changes run in the first beat
(so walking out mid-talk, `in_view`, drops only words), and every line but the last locks input. It replaces the
hand-rolled chain (token flag, words/deeds split, clip lengths from ffprobe) Blackmarsh's generator carries. For staging
that must last as long as a line (a pose held while she speaks), `voice.seconds(clip, root)` reads a clip's length
and `voice.say_seconds(text, voices)` falls back to the engine's reading time for unrecorded lines.

**4. Check.** `python3 tools/advkit/voice.py --report adventure.json` (or `voice.report(adventure, voices)`) prints how
many lines are voiced, which were reworded since recording, which could be attached and which clips nothing uses
(on a `voice_parts` end card whose reason has no take, a part's take recorded as the reason and then that part is that
part's voice and voices the reason: one recording per name, Blackmarsh's win card);
put it in the adventure's `make.py check`. `--payoff` (or `voice.payoff(adventure)`) lists the unvoiced lines said as
the player scores, dies, wins or opens a phase: the batch to record first. `talk()` refuses a conditional line whose
condition a deed at or after it changes (the deed runs as the talk starts and would turn the line to its other branch). **Freeze the words before recording:** record after the script audit and the
first panel round, payoffs first (opening, combination, solve, win), the rest in one batch.

## Sound and music

`advkit.sfx` is `tools/sfx.py` and `advkit.chiptune` is `tools/chiptune.py`. See their docstrings and the
adventure-builder skill's "Music and Effects From Code".

`advkit.audio` masters a file or NumPy samples to a loudness the one right way (measure, gain, limiter, measure again):
`audio.master("raw/rain.wav", "audio/rain.mp3", -22)`, `audio.master_array(samples, 44100, "audio/pickup.mp3", -20)`.
`audio.relevel(path, -24)` measures a saved clip and re-masters it in place only when it is more than 1 dB off (short
footsteps: `sfx.save_short` scales by RMS, which misses a short clip by several dB; Follow the Water's `make_steps.py`).
Its `TARGETS` is the project's loudness table, as heard (the file's LUFS plus 20 log10 of the volume the player plays
it at: voices 0.9, effects 0.5, beds 0.35, music `music_volume`, footsteps their `volume`). Put
`python3 tools/advkit/audio.py --check adventure.json` in the adventure's `make.py check`: it measures every sound the
game plays and exits 1 when one is off the table (Tilly's does).

`advkit.footsteps` is the shared footstep library: recorded steps on fifteen surfaces in `tools/sounds/footsteps/`
(`footsteps.surfaces()`). `footsteps.use_surface(SCN, "wood_boards")` copies a surface's steps into the adventure's
`audio/steps/` as `wood_boards_step_N.mp3` and returns `{"sounds": [...], "volume": 0.4}` for `character.footsteps` or a
view's `walk_area.footsteps` (`dest`, `volume`, `count`, `prefix` to change it). For a floor the library lacks, record
a 5 s take of someone walking (`advkit/soundgen.py`) and cut it with `footsteps.cut_steps(path)`.

`advkit.sprites.merge_edit(original, edit, box, align=True, feather=6)` takes only the edited box from a Gemini edit,
lined up first on the unchanged parts (`align_edit`: ORB + RANSAC, for edits that come back shifted, rescaled or as
screenshots); `state_sprite(src, base, box)` cuts what the edit changed as a trimmed sprite with its box (Tilly's
`build_paint_edits.py` is the example).

## True-size references: `advkit.refs`

Gemini draws a figure at the size the reference shows, so every pose or object prompt the hero stands next to gets a
reference at his in-game size (docs/ART_GUIDE.md -> Reference Pictures at True Size). `refs` reads the size from the
JSON, so it never drifts when the floor or scale changes.

```python
from advkit import refs
img = refs.true_size("adventure.json", "attic", at=(392, 462),       # feet, 960x720 units
                     layers=["door_open"],                           # objects drawn as in that state
                     extras=[("biscuit_loaf", (858, 660))],          # a sprite object moved to a spot
                     crop=(380, 250, 840, 560), zoom=2, guides=True) # head and sole lines for a pose
img.save("sprites/raw/ref_door_walkout.png")
# a pose standing ON furniture: feet on its top, sized by the floor in front of it (not by the top's depth)
refs.true_size("adventure.json", "attic", at=(176, 404), scale_at=(176, 566), layers=["magnet_on_shelf"],
               crop=(0, 120, 340, 600)).save("sprites/raw/ref_shelf_reach.png")
refs.hero_height(adventure, "attic", (392, 462))                      # his drawn height there, viewport px
```

A walk ask attaches the walk guide too: the frames to draw, at the size to draw them, with the feet where the
engine's footsteps expect them (strides on 0 and columns / 2, the planted foot moving back evenly, the swing foot
lowest on the settle and highest on the pass). The scaffold's stand-in hero (`sprites.standin_hero`) walks the same
cycle, so a new adventure walks, idles and talks before any art exists.

```python
refs.walk_guide(480, head_frac=0.21, columns=6, out="sprites/raw/walk_guide.png")
sprites.standin_hero(240, out_dir="sprites/standin")    # hero_{idle,walk,talk}.png + hero.json (stride_px, plants)
```

Pixel-art games are pasted with nearest-neighbour at whole factors. To check a finished pose in place, use
`node tools/preview-hotspots.mjs adventure.json <view> --pose <object id>`.
