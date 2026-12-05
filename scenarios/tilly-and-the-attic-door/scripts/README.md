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
python3 scenarios/tilly-and-the-attic-door/scripts/make.py pack             # packages/tilly-and-the-attic-door.zip
python3 scenarios/tilly-and-the-attic-door/scripts/make.py runbook          # the owner's runbook (RUNBOOK.md + an HTML page)
python3 scenarios/tilly-and-the-attic-door/scripts/make.py all              # art, audio, scenario, check, prove, runbook
```

`pack` makes the adventure package (`tools/pack-scenario.mjs`): about 9.9 MB (with the 800 px hover loop), under the 10 MB budget, from about 17 MB as
the files are. The options are in the scenario's `pack.json`, which the tool reads on every pack, so running
`node tools/pack-scenario.mjs scenarios/tilly-and-the-attic-door` by hand makes the same package. Only the packed copies change: her character sheets are quantized to 256 colours (`--lossy-match
'^sprites/(tilly|biscuit)_'`: they are drawn at about a quarter of their size, where it doesn't show), the sprites
laid over the painting stay pixel-identical (no seam), voices become mono 64 kbps and the music 128 kbps
(`--compact-audio`). Check it with `node tools/check-package-in-browser.cjs packages/tilly-and-the-attic-door.zip`.

`check --strict` writes nothing. It checks that every script in this folder is in the table below (and every step
`make.py` runs), that the attic's prompt in `design.md` still paints the colour lock as built (its eight keys and
every colour: `advkit.scenario.check_painted_keypad`, the painted facts written back into the prompt), runs the
validator, rebuilds `scenario.json` into a temp dir and compares it with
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
| `build_cover.py` | `backgrounds/attic.webp`, `sprites/tilly_idle.png` | `covers/cover.webp` (the Community card's cover: the attic with Tilly at her start spot; `tools/advkit/cover.py`) |
| `build_paint_edits.py` | `backgrounds/source/attic_original.webp`, `backgrounds/edit_raw/` | `backgrounds/attic.webp` (yo-yo, magnet and glint painted out) and the state sprites cut from the owner's edits: `yoyo_on_horse`, `door_open`, `magnet_on_shelf`, `key_glint`, `chest_open`, `pepper_gone` (all advkit: `merge_edit(align=True)` lines each edit up, `state_sprite` cuts what changed) |
| `build_floor.py` | `backgrounds/attic.webp` | `backgrounds/floor_masks/attic.png` (the open floor in magenta, flood-filled from seed points with `advkit.floors.floor_mask_from_painting`; walls, the crack and the furniture cut out top to base). `build_scenario.py` traces the `walk_area` from it (`walk_area_from_mask`, 14 units in); `make.py check` proves it with `preview-hotspots.mjs --check --mask` |
| `build_chest_lift.py` | `sprites/chest_open.png` | `sprites/chest_lift.png`: the lid pops open in a puff of light (3 frames, played once: a bright puff, a fading glow, the open chest), so the shut and open lids are never seen through each other |
| `build_door_rim.py` | `sprites/door_open.png` | `sprites/door_rim_front.png`: the open door's lower rim, drawn in front of Tilly as she steps through |
| `build_lid_lining.py` | `backgrounds/chest_closeup.webp`, `backgrounds/edit_raw/chest_closeup_empty_lid.webp` (the owner's repaint) | `sprites/lid_lining.png`: the chest lid with the drawing taken, only the masked area of the repaint, lined up and light-matched (prints its anchor and scale) |
| `build_drawing_item.py` | `backgrounds/chest_closeup.webp` | `items/grandpas_drawing.png` and `closeups/grandpas_drawing.webp`, cut to the paper's own outline (pins whole, the lid's stars cut away) with 6 px of transparent margin |
| `build_sprites.py` | `sprites/raw/*`, `backgrounds/attic.webp` (the pouf's shade) | Tilly's idle, walk (six frames from four raw ones, `WALK_ORDER`: stride, settle, pass, stride, settle, pass, so her feet plant on frames 0 and 3 where the steps play) and talk sheets, and her poses (tug, sit, ride, fish, climb), Biscuit's loaf (graded toward the pouf's shade, `advkit.sprites.shade_to`); the ride's and chair's full talk sheets go to `sprites/source/` and are cut down to mouth patches (`*_mouth.png`, spec in `talk_overlays.json`) |
| `build_walkout_poses.py` | `sprites/raw/tilly_walk_away_raw.webp`, `biscuit_trot_raw.webp`, `tilly_raisin_raw.webp`, `tilly_pet_raw.webp`, `tilly_reach_shelf_raw.webp`, `sprites/tilly_idle.png`, `sprites/tilly_walk.png`, `sprites/tilly_fish.png`, the attic's `depth_scale` from `scenario.json` (`advkit.scenario.depth_at`) | `sprites/tilly_walk_away.png` (her back, for the walk-out), `sprites/biscuit_trot_a/b/c.png` and `scripts/biscuit_trot.json` (Biscuit following her out: where and when each sheet shows, and her size, `loaf_scale`, which `build_scenario.py` also gives her loaf), `sprites/biscuit_peek.png` (her head up at the key's CLINK; its frame and place under `peek` in the same JSON), `sprites/tilly_raisin.png` (the raisin kneel), `sprites/tilly_pet.png` (kneeling against the pouf, her fingers behind Biscuit's ear: a smile, eyes shut at the purr, a laugh; under `pet`) and `sprites/tilly_reach_shelf.png` (on the toy chest, reaching up, the magnet in her hand, held to her chest; at her standing size in front of the chest; under `reach_shelf`). Every Biscuit frame is graded toward the pouf's shade (`advkit.sprites.shade_to`), easing off as she trots away |
| `draw_window_rain.py` | nothing | `sprites/window_rain.png` (8 frames, drawn in code) |
| `build_win_cocoa.py` | `closeups/raw/win_cocoa_raw.webp` (the owner's painting) | `closeups/win_cocoa.webp`: the win card's picture |
| `make_ambience.py` | nothing | `audio/attic_rain.mp3` (synthesised rain, a 60 s loop), the chimes (`pickup`, `combine`, `win`, `score`), `wah_wah`, `door_creak`, `chest_open`; each mastered by `advkit.audio` (measure, gain, limiter) |
| `make_sfx.py` | nothing | `audio/sfx/*.mp3`: the rocker creak, clink, sparkle, purr, the button boops, the walk-out's paw pats and stair creak, the kettle downstairs (round 12), and the rest; `audio/steps/wood_step_1..6.mp3`, her shoes on the floorboards |
| `voice_takes.json` (read by `tools/advkit/voice.py`, the first step of `make.py audio`) | the raw takes in `audio/voice/source/` | `audio/voice/<clip>.mp3` (silence trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip); `build_scenario.py` puts `voice` (and a hint's `nudge_voice`) on every line whose text matches, so a reworded line simply goes silent. An installed clip is left alone. |
| `master_audio.py` | `audio/voice/*.mp3`, `audio/steps/*.mp3` | the same files, levelled in place: voices to -16 LUFS, footsteps within 2 dB of each other (re-run safely) |
| `make_music.py` | `audio/source/attic_door_adventure.mp3` and `secret_round_door.mp3` (the owner's tracks, as they arrived), `audio/source/applause_jppi_stu.flac` (CC BY 4.0) | `audio/music_attic.mp3`: the attic theme as a seamless loop (its last 2 s before the fade cross-faded into the opening), -20 LUFS; `audio/win_applause.mp3`: the win music cut to 40 s with a fade, applause under its first 7 s, -22 LUFS. Moves make_ambience's bare sting `audio/win.mp3` to `audio/source/` |
| `build_scenario.py` | the numbers the art scripts print, `audio/voice/voices.json` (text -> clip) and `audio/voice/marks.json` (marks inside a clip: the CLINK, the purr) | `scenario.json` (built on `tools/advkit`) |
| `make.py` | | runs the steps above: `scenario`, `check`, `prove`, `play` |
| `runbook.json` (read by `tools/advkit/runbook.py`, `make.py runbook`) | the paintings, sheets and `scenario.json` it names; `audio/voice/voices.json` | every open owner ask in one declaration: makes its magenta masks (`backgrounds/edit_masks/chest_closeup_drawing_masked.png`) and true-size references (`sprites/raw/ref_pet_biscuit.png`, `ref_shelf_reach.png`: Tilly on the chest under the shelf, sized as on the floor in front of it with `scale_at`), gathers her unvoiced lines into one batch of takes, and writes `RUNBOOK.md` (pictures by path) and `playthrough-out/<id>/runbook.html` (pictures embedded, Copy buttons) + `runbook_cards.json` (dashboard cards). A step drops out once its `done_when` file exists. |
| `build_references.py` (by hand, not in `make.py`) | `backgrounds/attic.webp`, Tilly's and Biscuit's sheets | `sprites/raw/ref_*.png`: true-size reference pictures for asks already done (the door walk-out, Biscuit's trot, and with `advkit.refs`: `ref_reach_pepper.png`); open asks declare theirs in `runbook.json` |
| `playthrough/` | `route.json`, `tour.json` | thin wrappers over the shared `tools/playthrough/` harness (see its README): `play.cjs`, `tour.cjs` (passes `--settle 20000` for the spoken opening), `audio_facts.py`, `script_dump.py`; `check_poses.cjs` screenshots each pose in the real game at 1440x900 for a review (`node scripts/playthrough/check_poses.cjs <out-dir>`) |

## Inside build_scenario.py

Each object is declared once, in the order the file lists them: the attic's six things to click (with every line,
sound, pose and walk spot), the art layered over the painting (`prop()`: pass-through sprites anchored at their
bottom centre), the chest close-up, then the items, the combination, the colour lock, the two views (hints, lights,
floor), and the metadata, setting, Tilly's sprite sets, the spoken opening and the two events.

Every helper comes from `tools/advkit` (`obj`, `prop`, `I`, `U`, `item`, `M`, `SF`, `SHOW`, `SEQ`/`BEAT`, `TRAVERSE`,
`play_pose`, `H`, `sprite`, `voice.attach`, `voice.marks`...), so a builder copying this file copies calls to the
tested kit, not private helpers. The only local ones are this game's conventions: `SAY` (a line by clip name), `art`
(a sprite at the painting's scale), `THEN`/`OPEN_LOCK_AFTER` (her line, then something once it is said) and `pocket`
(an item with its art in `items/`). The script checks that `max_score` equals the points on offer and that every
object is in a view.

Every pose is one `play_pose` effect (SCENARIO_SCHEMA → Effect Types): the ride (with the empty floor under Pepper as
`also`), the tug, fishing (its `then` is Biscuit's "Even SHE is impressed!"), the raisin, the chair (three `steps`:
climb up, sit and talk, climb down) and Biscuit's trot after her at the end (three sheets as `steps` with
`hide_player: false`; its `then` is the win card). The walk-out is one `traverse` with `front` (the door's rim drawn in
front of her once her feet pass it), `hide_at_end` and `then`.

No delay is timed to a recording. A beat that follows a line is a `sequence` beat with `after_voice` (the lock opens,
the close-up comes, the sad trombone plays once her line is said); a beat inside a line uses `at_voice`, a mark kept
in `audio/voice/marks.json` (the key comes up at the CLINK, the purr under "Purrrr"); an event's line simply waits its
turn. The `delay_then`s left time sounds to the art (the lid's puff, the cushion, the paws under the trot) and the
opening's fade.

The Community card's build-script line count is counted by `build_scenario.py` itself (every `.py` line under
`scripts/`, rounded to the hundred), so `check --strict` fails if a script changes and `scenario.json` isn't rebuilt.

The Python packages are in `requirements.txt` (Pillow, NumPy, OpenCV, SciPy); the sound scripts also need ffmpeg.
