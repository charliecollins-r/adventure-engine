# Tilly and the Attic Door: build scripts

`scenario.json` is generated: **edit `build_scenario.py`, never the JSON.** The art and sounds are made by the other
scripts here from the raw material in `sprites/raw/`, `backgrounds/edit_raw/`, `backgrounds/source/` and
`audio/source/` (the owner's Gemini pictures and the free recordings, kept exactly as they arrived).

## One command

```bash
python3 scenarios/tilly-and-the-attic-door/scripts/make.py scenario         # write scenario.json
python3 scenarios/tilly-and-the-attic-door/scripts/make.py check            # the validator: 0 errors, 0 warnings
python3 scenarios/tilly-and-the-attic-door/scripts/make.py check --strict   # before committing: was the JSON hand-edited?
python3 scenarios/tilly-and-the-attic-door/scripts/make.py prove            # soft-lock search: the win and the clue
python3 scenarios/tilly-and-the-attic-door/scripts/make.py play [dir]       # the playthrough the review panel reads
python3 scenarios/tilly-and-the-attic-door/scripts/make.py all              # scenario, check, prove
```

`check --strict` writes nothing. It runs the validator, rebuilds `scenario.json` into a temp dir and compares it with
the committed file byte for byte; on drift it prints a short diff and exits 1. The fix is to move the change into
`build_scenario.py` and run `make.py scenario`.

The visual editor refuses to save into this scenario (`metadata.generated_by`), because the next build would wipe the
edit: draw the floor or move a hotspot in the editor, press **Copy JSON**, and paste the numbers into
`build_scenario.py`.

## What each script does

Run the art and sound scripts from the scenario folder (`cd scenarios/tilly-and-the-attic-door`), in this order when
their raw material changes, then `make.py scenario check` if a frame size or position they print changed.

| Script | Reads | Writes |
| --- | --- | --- |
| `build_paint_edits.py` | `backgrounds/source/attic_original.webp`, `backgrounds/edit_raw/` | `backgrounds/attic.webp` (yo-yo, magnet and glint painted out) and the state sprites cut from the owner's edits: `yoyo_on_horse`, `door_open`, `magnet_on_shelf`, `key_glint`, `chest_open`, `pepper_gone` |
| `build_chest_lift.py` | `backgrounds/attic.webp`, `sprites/chest_open.png` | `sprites/chest_lift.png`: the lid lifting, 4 frames |
| `build_drawing_item.py` | `backgrounds/chest_closeup.webp` | `items/grandpas_drawing.png` and `closeups/grandpas_drawing.webp` |
| `build_sprites.py` | `sprites/raw/*` | Tilly's idle, walk and talk sheets, and her poses (tug, sit, ride, fish, climb), Biscuit's loaf, each with its talking rows where she speaks |
| `draw_window_rain.py` | nothing | `sprites/window_rain.png` (8 frames, drawn in code) |
| `make_ambience.py` | nothing | `audio/attic_rain.mp3` (synthesised rain, a 60 s loop) |
| `make_sfx.py` | nothing | `audio/sfx/*.mp3`: the rocker creak, clink, sparkle, purr, the button boops and the rest |
| `build_scenario.py` | the numbers the art scripts print | `scenario.json` (built on `tools/advkit`) |
| `make.py` | | runs the steps above: `scenario`, `check`, `prove`, `play` |
| `playthrough/` | `route.json`, `tour.json` | thin wrappers over the shared `tools/playthrough/` harness (see its README) |

## Inside build_scenario.py

Each object is declared once, in the order the file lists them: the attic's six things to click (with every line,
sound, pose and walk spot), the art layered over the painting (`prop()`: pass-through sprites anchored at their
bottom centre), the chest close-up, then the items, the combination, the colour lock, the two views (hints, lights,
floor), and the metadata, setting, Tilly's sprite sets, the spoken opening and the one event.

The helpers come from `tools/advkit/scenario.py` (`M`, `SF`, `SHOW`, `DELAY`, `IF`, `ST`, `HAS`, `H`, `sprite`,
`write_json`...); a few thin local ones (`on`, `use`, `thing`, `prop`, `SAY`, `PTS`) keep the key order the file had
when it was still edited by hand, so the switch to a generator changed nothing in the game. The script checks that
`max_score` equals the points on offer and that every object is in a view.

Keep the Community card honest when the scripts grow: `made_stats` counts the build-script lines (`wc -l scripts/*.py`).
