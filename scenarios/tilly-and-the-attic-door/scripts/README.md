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
python3 scenarios/tilly-and-the-attic-door/scripts/make.py art              # every picture the scripts make, in order
python3 scenarios/tilly-and-the-attic-door/scripts/make.py audio            # synthesised sounds, then voice/step levels
python3 scenarios/tilly-and-the-attic-door/scripts/make.py repro            # do art + audio rebuild to the committed bytes?
python3 scenarios/tilly-and-the-attic-door/scripts/make.py all              # art, audio, scenario, check, prove
```

`check --strict` writes nothing. It runs the validator, rebuilds `scenario.json` into a temp dir and compares it with
the committed file byte for byte; on drift it prints a short diff and exits 1. The fix is to move the change into
`build_scenario.py` and run `make.py scenario`.

The visual editor refuses to save into this scenario (`metadata.generated_by`), because the next build would wipe the
edit: draw the floor or move a hotspot in the editor, press **Copy JSON**, and paste the numbers into
`build_scenario.py`.

## What each script does

`make.py art` and `make.py audio` run these in this order (each reads what the ones before it write); run them by hand
from the scenario folder (`cd scenarios/tilly-and-the-attic-door`) to rebuild one, then `make.py scenario check` if a
frame size or position they print changed.

| Script | Reads | Writes |
| --- | --- | --- |
| `build_paint_edits.py` | `backgrounds/source/attic_original.webp`, `backgrounds/edit_raw/` | `backgrounds/attic.webp` (yo-yo, magnet and glint painted out) and the state sprites cut from the owner's edits: `yoyo_on_horse`, `door_open`, `magnet_on_shelf`, `key_glint`, `chest_open`, `pepper_gone` |
| `build_chest_lift.py` | `sprites/chest_open.png` | `sprites/chest_lift.png`: the open chest with a glow, then without (2 frames; the sprite fades in over the closed chest) |
| `build_door_rim.py` | `sprites/door_open.png` | `sprites/door_rim_front.png`: the open door's lower rim, drawn in front of Tilly as she steps through |
| `build_lid_lining.py` | `backgrounds/chest_closeup.webp` | `sprites/lid_lining.png`: the chest lid with the drawing taken (prints its anchor and scale) |
| `build_drawing_item.py` | `backgrounds/chest_closeup.webp` | `items/grandpas_drawing.png` and `closeups/grandpas_drawing.webp`, cut to the paper's own outline |
| `build_sprites.py` | `sprites/raw/*` | Tilly's idle, walk and talk sheets, and her poses (tug, sit, ride, fish, climb), Biscuit's loaf; the ride's and chair's full talk sheets go to `sprites/source/` and are cut down to mouth patches (`*_mouth.png`, spec in `talk_overlays.json`) |
| `build_poses_r2.py` | `sprites/raw/r2/*`, `sprites/tilly_walk.png`, `sprites/tilly_fish.png` | `sprites/tilly_walk_away.png` (her back, for the walk-out), `sprites/biscuit_trot_a/b/c.png` and `scripts/biscuit_trot.json` (Biscuit following her out: where and when each sheet shows), `sprites/tilly_raisin.png` (the raisin kneel) |
| `draw_window_rain.py` | nothing | `sprites/window_rain.png` (8 frames, drawn in code) |
| `build_win_cocoa.py` | `closeups/raw/win_cocoa_raw.webp` (the owner's painting) | `closeups/win_cocoa.webp`: the win card's picture |
| `make_ambience.py` | nothing | `audio/attic_rain.mp3` (synthesised rain, a 60 s loop) |
| `make_sfx.py` | nothing | `audio/sfx/*.mp3`: the rocker creak, clink, sparkle, purr, the button boops, the walk-out's paw pats and stair creak, and the rest |
| `master_audio.py` | `audio/voice/*.mp3`, `audio/steps/*.mp3` | the same files, levelled in place: voices to -16 LUFS, footsteps within 2 dB of each other (re-run safely) |
| `build_scenario.py` | the numbers the art scripts print | `scenario.json` (built on `tools/advkit`) |
| `make.py` | | runs the steps above: `scenario`, `check`, `prove`, `play` |
| `build_references_r2.py` (by hand, not in `make.py`) | `backgrounds/attic.webp`, Tilly's and Biscuit's sheets | `sprites/raw/ref_*.png`: true-size reference pictures to attach to the owner's Gemini prompts |
| `retired/build_win_standin.py` | | the old stand-in win picture (no longer used; kept for reference) |
| `playthrough/` | `route.json`, `tour.json` | thin wrappers over the shared `tools/playthrough/` harness (see its README) |

## Inside build_scenario.py

Each object is declared once, in the order the file lists them: the attic's six things to click (with every line,
sound, pose and walk spot), the art layered over the painting (`prop()`: pass-through sprites anchored at their
bottom centre), the chest close-up, then the items, the combination, the colour lock, the two views (hints, lights,
floor), and the metadata, setting, Tilly's sprite sets, the spoken opening and the two events.

The helpers come from `tools/advkit/scenario.py` (`M`, `SF`, `SHOW`, `DELAY`, `IF`, `ST`, `HAS`, `H`, `sprite`,
`write_json`...); a few thin local ones (`on`, `use`, `thing`, `prop`, `SAY`, `PTS`) keep the key order the file had
when it was still edited by hand, so the switch to a generator changed nothing in the game. The script checks that
`max_score` equals the points on offer and that every object is in a view.

The Community card's build-script line count is counted by `build_scenario.py` itself (every `.py` line under
`scripts/`, rounded to the hundred), so `check --strict` fails if a script changes and `scenario.json` isn't rebuilt.

The Python packages are in `requirements.txt` (Pillow, NumPy, OpenCV, SciPy); the sound scripts also need ffmpeg.
