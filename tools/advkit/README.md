# advkit: shared build helpers for Adventure Engine scenarios

A builder's agent writes a scenario's `scripts/build_scenario.py` and its art scripts (`build_backgrounds.py`,
`build_<hero>.py`, `build_props.py`...) with these instead of copying helpers from another scenario. Everything here
was lifted from Isolation's and Tilly's build scripts, made general, documented and tested.

Needs Python 3.10+, NumPy, SciPy and Pillow (`sfx`/`chiptune` also need ffmpeg).

```python
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../tools"))   # from scenarios/<id>/scripts/
from advkit.scenario import *          # the JSON helpers
from advkit import sprites as S        # the sprite pipeline
from advkit import sfx, chiptune       # tools/sfx.py and tools/chiptune.py, re-exported
```

| Module | What it is |
| --- | --- |
| `advkit/scenario.py` | Effect, condition, interaction, object, item and hint builders; `same_as`; the cue pass (`Cues`); `patch`; `write_json` |
| `advkit/sprites.py` | Keying, cleaning, splitting, scaling, aligning, palettes, pixel grids, compositing behind scenery, mask-edit merges |
| `sfx`, `chiptune` | Not copies: `tools/sfx.py` (effect and room-bed recipes) and `tools/chiptune.py` (music from a song file), imported on first use |

Tests: `python3 -m pytest tools/advkit` (or `cd tools/advkit/tests && python3 -m unittest`).

## Writing the scenario: `advkit.scenario`

Effects are UPPER CASE, conditions too, an interaction is `I(verb, effects, conditions, item=)`. Every helper
returns a plain dict in the shape `docs/SCENARIO_SCHEMA.md` describes; extra schema fields pass through as keywords.

| Effects | Conditions | Building blocks |
| --- | --- | --- |
| `M(text, sfx=, voice=, **kw)` message | `F(flag, value="true")` flag_is | `I(verb, then, when=, item=)` |
| `RANDOM(*lines)` | `NF(flag, value)` flag_not | `same_as(interaction, *verbs)` |
| `SF(flag, value)` `SS(obj, state)` | `ST(obj, state)` object_state | `obj(id, name, desc, x, y, w, h, interactions, walk_to=, sprite=, ...)` |
| `ADD(item)` `REM(item)` | `HAS(item)` `NHAS(item)` | `item(id, name, desc, look, icon=, icon_file=)` |
| `SHOW(obj)` `HIDE(obj)` | `INV(view)` view_is, `NOT_IN(view)` | `combo(a, b, result, message, consumes=True, then=)` |
| `VIEW(view, at=(x, y))` | `ANY(*c)` `ALL(*c)` | `H(text, when=, nudge=, voice=, nudge_voice=)` hint (voices may reuse a clip whose words match) |
| `SCORE(id, pts)` `DELAY(s, effects)` | | `sprite(file, fw, fh, columns, rows, fps, scale, **kw)` |
| `IF(when, then, else)` `DLG(prompt, choices)` `CH(label, then, when=)` | | `pose(obj, seconds, after)` `play_pose(obj, seconds, steps=, also=, then=)` |
| `DIE(title, reason)` `WIN(title, reason)` `SOUND(key)` `ANIM(obj, anim)` | | `START_HIDING` `STOP_HIDING` |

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
  `hide_player=False` plays someone else's sheets in sequence (Biscuit's three-sheet trot). Prefer it for new work.
- `pose("gus_kneel", 3.2, after=[...])` is the older recipe (start_hiding, show_object, delay_then): the same on
  screen, kept because Isolation's generator uses it.

### The cue pass: sounds in one table

Write each sound once, against the moment that makes it, instead of on every line. A reworded line that loses its
sound is an error, not silence.

```python
cues = Cues()
cues.add(says("door bangs shut", "walks me back"), "door_slam")     # a message containing any of these
cues.add(shows("tray"), "slot_clank")                               # an object appearing
cues.add(effect_is("set_view", view="yard"), "gate_buzz")            # any effect with these fields
report = cues.apply(scenario, voice_dir="audio/voice")              # raises ValueError if a cue matched nothing
print(report["hits"])
```

`apply()` walks every effect list in the scenario (interactions, dialogue choices, branches, delays, `on_enter`,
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
write_json(scenario, "scenarios/<id>/scenario.json")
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

**4. Scale to the game,** averaging colour over the figure's own pixels (never the blue screen, which darkens thin
or dithered art): `fs = S.scale_to(fs, 96)` (median height to 96 px; `measure="w"`/`"max"`), or `S.shrink(f, k)`.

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

**7. Colours.** One palette per character: `apply = S.palette(all_frames, 32)`, then `apply(sheet)`.
Pixel-art games put everything on one grid: `S.pixelate(rgb, low=(384, 216), out=(1920, 1080), colours=48)` for a
room, `S.snap_to_grid(box, 5)` to cut on whole game pixels, `S.upscale(f, 5)` to paste a game-pixel prop onto a
screen-pixel sprite.

**8. Make it belong.**
```python
cell = S.behind(cell, room_region, gate_mask, mesh=S.lattice(cell.shape[:2], 7))  # behind a painted gate and fence
room = S.merge_edit("backgrounds/raw/hall.webp", "backgrounds/edits/hall_edit.webp", (300, 548, 390, 592))
after = S.changed_only(before_rgb, edit_rgb, threshold=60, ignore=[(180, 640, 440, 740)])
S.save(sheet, "sprites/hero_walk.png")
```
`S.paste(cell, f, x, y)` alpha-pastes in place.

**9. Talking.** Cut a full talking sheet (the sheet again per mouth shape) down to the mouth patches for a sprite's
`talk_overlay`: `sheet, spec = S.talk_overlay(base_png, talk_png, fw, fh, columns, shapes, out="sprites/x_mouth.png")`;
`spec` is the JSON (`file`, `frame_width`, `frame_height`, `shapes`, `columns`, `anchor`). One column when every patch
is the same picture; `threshold=` and `pad=` tune what counts as the mouth.

**Then print what the JSON needs** (frame size, columns, scale, position) and put those numbers in
`build_scenario.py`.

## Sound and music

`advkit.sfx` is `tools/sfx.py` and `advkit.chiptune` is `tools/chiptune.py`. See their docstrings and the
scenario-builder skill's "Music and Effects From Code".
