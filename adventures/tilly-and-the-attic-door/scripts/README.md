# Tilly and the Attic Door: build scripts

`adventure.json` is generated: **edit `build_adventure.py`, never the JSON.** The art and sounds are made by the other
scripts here from the raw material in `sprites/raw/`, `backgrounds/edit_raw/`, `backgrounds/source/` and
`audio/source/` (the owner's Gemini pictures and the free recordings, kept exactly as they arrived).

## One command

```bash
python3 adventures/tilly-and-the-attic-door/scripts/make.py adventure         # write adventure.json
python3 adventures/tilly-and-the-attic-door/scripts/make.py check            # the validator: 0 errors, 0 warnings
python3 adventures/tilly-and-the-attic-door/scripts/make.py check --strict   # before committing: was the JSON hand-edited?
python3 adventures/tilly-and-the-attic-door/scripts/make.py prove            # soft-lock search: the win and the clue
python3 adventures/tilly-and-the-attic-door/scripts/make.py play [dir]       # the playthrough the review panel reads
python3 adventures/tilly-and-the-attic-door/scripts/make.py art              # every picture the scripts make, in order
python3 adventures/tilly-and-the-attic-door/scripts/make.py audio            # synthesised and recorded sounds, then voice/step levels
python3 adventures/tilly-and-the-attic-door/scripts/make.py repro            # do art + audio rebuild to the committed bytes?
python3 adventures/tilly-and-the-attic-door/scripts/make.py pack             # packages/tilly-and-the-attic-door.zip
python3 adventures/tilly-and-the-attic-door/scripts/make.py runbook          # the owner's runbook (RUNBOOK.md + an HTML page)
python3 adventures/tilly-and-the-attic-door/scripts/make.py all              # art, audio, adventure, check, prove, runbook
```

`pack` makes the adventure package (`tools/pack-adventure.mjs`): under the 12 MB budget (11.4 MB at the last pack, with the 800 px hover loop and every line voiced), from about 19 MB as
the files are. The options are in the adventure's `pack.json`, which the tool reads on every pack, so running
`node tools/pack-adventure.mjs adventures/tilly-and-the-attic-door` by hand makes the same package. Only the packed copies change: her character sheets are quantized to 256 colours (`--lossy-match
'^sprites/(tilly|biscuit)_'`: they are drawn at about a quarter of their size, where it doesn't show), the sprites
laid over the painting stay pixel-identical (no seam), voices become mono 64 kbps and the music 128 kbps
(`--compact-audio`). Check it with `node tools/check-package-in-browser.cjs packages/tilly-and-the-attic-door.zip`.

`check --strict` writes nothing. It checks that every script in this folder is in the table below (and every step
`make.py` runs), that the attic's prompt in `design.md` still paints the colour lock as built (its eight keys and
every colour: `advkit.adventure.check_painted_keypad`, the painted facts written back into the prompt), runs the
validator, checks that `RUNBOOK.md` is what `runbook.json` makes now (`tools/advkit/runbook.py --check`), rebuilds `adventure.json` into a temp dir and compares it with
the committed file byte for byte; on drift it prints a short diff and exits 1. The fix is to move the change into
`build_adventure.py` and run `make.py adventure`.

The visual editor refuses to save into this adventure (`metadata.generated_by`), because the next build would wipe the
edit: draw the floor or move a hotspot in the editor, press **Copy JSON**, and paste the numbers into
`build_adventure.py`.

## What each script does

`make.py art` and `make.py audio` run these in this order (each reads what the ones before it write); run them by hand
from the adventure folder (`cd adventures/tilly-and-the-attic-door`) to rebuild one, then `make.py adventure check` if a
frame size or position they print changed.

| Script | Reads | Writes |
| --- | --- | --- |
| `build_intro_picture.py` | `backgrounds/raw/intro_grandpa_lock.png` (the agent's Gemini picture, Dec 28 2026: `scripts/prompts/pictures.json`, prompt `scripts/prompts/intro_grandpa_lock.txt`) | `backgrounds/intro_grandpa_lock.webp`: the opening's second scene, Grandpa setting the colour lock (format only, no edit) Dec 28 2026: graded toward `backgrounds/attic.webp` in code (each LAB channel's mean and spread 85% of the way to the attic's, then the least blur that meets its edge energy), so the dissolve joins one painter's pictures. Round 3 (Dec 28 2026): the button Grandpa presses recoloured pink to red and the top-left red to pink first (`advkit.edits.recolour_dot`), so he presses a colour in the code. |
| `build_lantern_sway.py` | `backgrounds/attic.webp` | `sprites/lantern_sway.png` and `scripts/lantern_sway.json`: the hanging lantern cut from the painting and swung about its hook in code, 21 frames out to about 5 degrees and settling, the wall behind it inpainted, each frame only what differs from the painting (frame 0 draws nothing); the lantern's Hand and Talk play it (round 3, Dec 28 2026) |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp` (the card's cover: Biscuit asleep on her pouf with Tilly smiling beside her at her pet spot, the armchair behind; `tools/advkit/cover.py` `layout: "card"`, zoom 1.5); `node tools/cover-video.mjs adventures/tilly-and-the-attic-door --seconds 8` films the hover loop (8 s: her idle's own cycle, so the loop's cross-fade joins the same frame; no talking mouth in it) |
| `build_paint_edits.py` | `backgrounds/source/attic_original.webp`, `backgrounds/edit_raw/` | `backgrounds/attic.webp` (yo-yo, magnet and glint painted out; the lock panel's second yellow and blue recoloured pink and teal with `advkit.edits.recolour_dot`, so each colour is on the wall once, as on the keypad) and the state sprites cut from the owner's edits: `yoyo_on_horse`, `door_swing` (the open door mirrored so its leaf hangs from the ring's left edge, away from the knob, and a half-open frame made from the room's own closed disc squeezed toward the hinge; the open frame alone in `sprites/raw/door_open.png`), `magnet_on_shelf`, `key_glint`, `chest_open`, `pepper_gone` (all advkit: `merge_edit(align=True)` lines each edit up, `state_sprite` cuts what changed) |
| `build_floor.py` | `backgrounds/attic.webp` | `backgrounds/floor_masks/attic.png` (the open floor in magenta, flood-filled from seed points with `advkit.floors.floor_mask_from_painting`; walls, the crack and the furniture cut out top to base). `build_adventure.py` traces the `walk_area` from it (`walk_area_from_mask`, 14 units in); `make.py check` proves it with `preview-hotspots.mjs --check --mask` |
| `build_chest_lift.py` | `sprites/chest_open.png` | `sprites/chest_lift.png`: the lid pops open in a puff of light (3 frames, played once: a bright puff, a fading glow, the open chest), so the shut and open lids are never seen through each other |
| `build_top_spin.py` | `backgrounds/attic.webp` | `sprites/top_spin.png`: the shelf's top spinning (its rings smeared, a glint, settling back to the painting), shown on her Hand on the shelf |
| `build_closeup_edits.py` | `backgrounds/source/chest_closeup_original.webp`, `backgrounds/edit_raw/chest_closeup_round_door_no_lantern.webp` (the agent's Gemini API edit, round 21), `backgrounds/edit_masks/chest_closeup_door_lantern_masked.png` | `backgrounds/chest_closeup.webp`: only the two masked boxes taken from the edit (the drawing's little door round like the attic's; no lantern over the chest), lined up and sharpened (`advkit.edits.merge`) |
| `build_lid_lining.py` | `backgrounds/chest_closeup.webp`, `backgrounds/edit_raw/chest_closeup_empty_lid.webp` (the owner's repaint) | `sprites/lid_lining.png`: the chest lid with the drawing taken, only the masked area of the repaint, lined up and light-matched (prints its anchor and scale) |
| `build_lid_drawing.py` | `sprites/chest_open.png`, `backgrounds/chest_closeup.webp` | `sprites/lid_drawing_room.png`: chest_open's frame, clear but for a small copy of the close-up's paper on the open lid's dark lining left of the sail (only over the lining's own pixels), shaded and softened to the cut; shown in the room while the chest is open and the drawing still pinned (round 8, Dec 28 2026) |
| `build_drawing_item.py` | `backgrounds/chest_closeup.webp` | `items/grandpas_drawing.png` and `closeups/grandpas_drawing.webp`, cut to the paper's own outline (pins whole, the lid's stars cut away) with 6 px of transparent margin |
| `build_sprites.py` | `sprites/raw/*`, `backgrounds/attic.webp` (the pouf's shade) | Tilly's idle, walk (six frames from four raw ones, `WALK_ORDER`: stride, settle, pass, stride, settle, pass, so her feet plant on frames 0 and 3 where the steps play) and talk sheets (the talk sheet to `sprites/source/tilly_talk.png` since Dec 28 2026: only `build_pose_talk.py` reads it now, for her standing mouths), and her poses (tug, sit, ride: seated back in the saddle's dip with the handle carried on through her fists, `SEAT_SHIFT`, `peg_run`; fish, climb), Biscuit's loaf (graded toward the pouf's shade, `advkit.sprites.shade_to`; eyes shut but for one slow blink: she is napping; since Dec 28 2026 a breath and an ear flick drawn in code from her resting frame, `loaf_life()`) and `biscuit_peek.png` (the loaf's own frames, eyes opening and closing, in the loaf's cells: her peek at the CLINK and the raisin); the ride's and chair's full talk sheets go to `sprites/source/` and are cut down to mouth patches (`*_mouth.png`, spec in `talk_overlays.json`) Dec 28 2026: the fishing wiggle drawn from frame 0 (the magnet swaying a few pixels in the gap over the key, the string re-ruled), the ride's Tilly warmed in code (the room's sprite filter baked into her alone, the cut-out Pepper as painted), and `sprites/old_raisins.png` (three raisins drawn in code for the emptied crack; round 6: a lumpy clump of dull brown wrinkled raisins with a contact shadow, two below and one heaped on top, no bright speck, so they no longer read as three red eyes). |
| `build_pose_talk.py` | `sprites/tilly_tug.png`, `sprites/source/tilly_reach_shelf_full.png`, `sprites/tilly_idle.png`, `sprites/source/tilly_talk.png`, `scripts/talk_overlays.json` | Her talking mouth on the tug sheet (Dec 27 2026, Ground Rule 27): an open mouth painted by code at each frame's own mouth in the sheet's colours, three openings; the full talk sheet `sprites/source/tilly_tug_talk.png`, cut to `sprites/tilly_tug_mouth.png`, its spec merged into `talk_overlays.json` (run after `build_sprites.py`, which rewrites that file, and `build_walkout_poses.py`, which writes the reach sheet); used by `tilly_tug` and `tilly_unhook`. Dec 28 2026: the reach's grin frames as `sprites/tilly_reach_hold.png` with mouths under the teeth (`tilly_reach_hold_mouth.png`, the line said holding the magnet), and its first four frames as `sprites/tilly_tiptoe.png` (her `tiptoe` sprite set, under the lantern). Round 6 (Dec 28 2026): `sprites/tilly_reach_shelf.png`, the grab: six frames, the reach up held, then her fist closing on the magnet on the shelf (the "oh!" frame with its fist and magnet grafted from the hold, `DX`/`DY`), then the fist coming down; 14 rows of headroom; the magnet leaves the shelf on frame 2; and her standing mouths as a `talk_overlay` on the idle (`sprites/tilly_idle_mouth.png`, spec `tilly_idle`; full sheet `sprites/source/tilly_idle_talk.png`): the drawn talk mouths laid on each idle frame, turned and scaled to the lean and the tilt by a template match of her face (`face_turn`), so only her mouth moves as she talks, never a swapped head |
| `build_yawn.py` | `sprites/biscuit_peek.png` (its first, eyes-shut cell) | `sprites/biscuit_yawn.png`: Biscuit's yawn, three cells (shut, opening, wide), the mouth, tongue and fangs painted by code in the sheet's colours (Dec 28 2026) |
| `build_walkout_poses.py` | `sprites/raw/tilly_walk_away_raw.webp`, `biscuit_trot_raw.webp`, `tilly_raisin_raw.webp`, `tilly_pet_raw.webp`, `tilly_reach_shelf_raw.webp`, `sprites/tilly_idle.png`, `sprites/tilly_walk.png`, `sprites/tilly_fish.png`, the attic's `depth_scale` from `adventure.json` (`advkit.adventure.depth_at`) | `sprites/tilly_walk_away.png` (her back, for the walk-out), `sprites/biscuit_trot_a/b/c.png` and `scripts/biscuit_trot.json` (Biscuit following her out: where and when each sheet shows, and her size, `loaf_scale`, which `build_adventure.py` also gives her loaf), the peek's frame, size and place under `peek` (the loaf's: `build_sprites.py` makes the sheet), `sprites/tilly_raisin.png` (the raisin kneel), `sprites/tilly_pet.png` (kneeling on the boards against the pouf's left side, clear of its rim, with Biscuit's loaf on the
cushion's left so her fingers reach the ear (Dec 27 2026: `LOAF_AT` and `PET_NUDGE`): a smile, eyes shut at the purr, a laugh; graded to the corner's shade; under `pet`) and `sprites/source/tilly_reach_shelf_full.png` (on the toy chest, reaching up, the magnet in her hand, held to her chest; at her standing size in front of the chest; under `reach_shelf`; `build_pose_talk.py` cuts the grab and the hold from it). Every Biscuit frame is graded toward the pouf's shade (`advkit.sprites.shade_to`), easing off as she trots away |
| `draw_window_rain.py` | nothing | `sprites/window_rain.png` (8 frames, drawn in code) |
| `build_win_cocoa.py` | `closeups/raw/win_cocoa_raw.webp` (the owner's painting), `closeups/edit_raw/win_cocoa_fridge.webp` (the agent's Gemini API edit, Dec 27 2026) | `closeups/win_cocoa.webp`: the win card's picture, scaled to 1600 wide, with only the fridge's two boxes taken from the edit (a crayon Biscuit asleep on the upper door, the lower drawing painted out; `advkit.edits.merge`); the edit's chair under Tilly failed and is not merged (runbook `win_chair`) |
| `make_ambience.py` | `audio/source/attic_rain_real.mp3` (the owner's recorded rain; synthesised rain without it) | `audio/attic_rain.mp3` (a seamless 17.9 s loop at -20 LUFS), the chimes (`pickup`, `combine`, `win`, `score`), `wah_wah`, `door_creak`, `chest_open`; each mastered by `advkit.audio` (measure, gain, limiter) |
| `make_sfx.py` | `audio/voice/floor_crack_3.mp3` (the echo's source) | `audio/sfx/*.mp3` (stand-ins: every sound with an ElevenLabs take is skipped, `make_recorded_sfx.py`; what it still writes is the sparkle, the button boops, the door chime, the crack's echo, the giggle and her footsteps): the rocker creak (and `rocker_nod`, one rock as she says "she rocks"), clink, sparkle, purr, the button boops (eight colours; pink and teal last, on their own seed), the walk-out's paw pats and stair creak, the kettle downstairs (round 12), the crack's echo of her shout, Biscuit's snore and a secret giggle's twinkle (round 17), the opening's lock click, and the rest; `audio/steps/wood_step_1..6.mp3`, her shoes on the floorboards |
| `make_recorded_sfx.py` | `recorded_sfx.json`, the raw ElevenLabs takes in `audio/source/sfx/` | the recorded one-shots (Dec 20 2026, the owner: "actual sounds from 11 Labs"): the stairs near (`stair_creak`, her walk-out and Grandpa's first steps) and far (`stair_creak_far`, Grandpa further down in the opening), the lock click, the kettle, clink, chest rattle, rocker creak and nod, purr, cushion, squeak, paw pats, top spin, mrrp, Biscuit's snore, and `audio/door_creak.mp3`, `audio/chest_open.mp3`: each with its silence trimmed, edges faded and mastered to its `lufs` by `advkit.audio.master`. `make_sfx.py` and `make_ambience.py` skip every sound that has a take, so a recording is never overwritten by its stand-in |
| `fetch_recorded_sfx.py` (by hand, not in `make.py`: it spends credits) | `recorded_sfx.json` (each sound's prompt and length) | `audio/source/sfx/<name>.mp3`, one ElevenLabs sound-generation take each (`tools/advkit/soundgen.py`; a sound with a take is never fetched again, `--redo` for a plainly wrong one) and `audio/source/sfx/credits.log` (466 credits: 389 for the 18 effects, one redone; 77 for the applause) |
| `narrator_takes.json` (read by `tools/advkit/voice.py`) | `audio/voice/source/narrator/win_narr.mp3` (David) | `audio/voice/win_narr.mp3`: the narrator's closing line on the win card, after hers |
| `voice_takes.json` (read by `tools/advkit/voice.py`, the first step of `make.py audio`) | the raw takes in `audio/voice/source/` | `audio/voice/<clip>.mp3` (silence trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip); `build_adventure.py` puts `voice` (and a hint's `nudge_voice`) on every line whose text matches, so a reworded line simply goes silent. An installed clip is left alone. |
| `master_audio.py` | `audio/voice/*.mp3`, `audio/steps/*.mp3` | the same files, levelled in place: voices to -16 LUFS, footsteps within 2 dB of each other (re-run safely). Grandpa's note in her voice (`audio/voice/win_note.mp3`, said on the win card after her win line, `game_over.voice_parts`) is a cut in `voice_takes.json` like every other clip |
| `make_music.py` | `audio/source/attic_door_adventure.mp3` and `secret_round_door.mp3` (the owner's tracks, as they arrived), `audio/source/sfx/applause.mp3` (an ElevenLabs take, `recorded_sfx.json`) | `audio/music_attic.mp3`: the attic theme as a seamless loop (its last 2 s before the fade cross-faded into the opening), -20 LUFS; `audio/win_applause.mp3`: the win music cut to 40 s with a fade, applause under its first 7 s, -22 LUFS. Moves make_ambience's bare sting `audio/win.mp3` to `audio/source/` |
| `build_adventure.py` | the numbers the art scripts print, `audio/voice/voices.json` (text -> clip) and `audio/voice/marks.json` (marks inside a clip: the CLINK, the purr) | `adventure.json` (built on `tools/advkit`) |
| `make.py` | | runs the steps above: `adventure`, `check`, `prove`, `play` |
| `runbook.json` (read by `tools/advkit/runbook.py`, `make.py runbook`) | the paintings, sheets and `adventure.json` it names; `audio/voice/voices.json` | every open owner ask in one declaration: makes its magenta masks (`backgrounds/edit_masks/chest_closeup_drawing_masked.png`) and true-size references (`sprites/raw/ref_pet_biscuit.png`, `ref_shelf_reach.png`: Tilly on the chest under the shelf, sized as on the floor in front of it with `scale_at`), gathers her unvoiced lines into one batch of takes, and writes `RUNBOOK.md` (pictures by path) and `playthrough-out/<id>/runbook.html` (pictures embedded, Copy buttons) + `runbook_cards.json` (dashboard cards). A step drops out once its `done_when` file exists. |
| `build_references.py` (by hand, not in `make.py`) | `backgrounds/attic.webp`, Tilly's and Biscuit's sheets | `sprites/raw/ref_*.png`: true-size reference pictures for asks already done (the door walk-out, Biscuit's trot, and with `advkit.refs`: `ref_reach_pepper.png`); open asks declare theirs in `runbook.json` |
| `playthrough/` | `route.json`, `tour.json` | thin wrappers over the shared `tools/playthrough/` harness (see its README): `play.cjs`, `tour.cjs` (passes `--settle 20000` for the spoken opening), `audio_facts.py`, `script_dump.py`; `check_poses.cjs` screenshots each pose in the real game at 1440x900 for a review (`node scripts/playthrough/check_poses.cjs <out-dir>`) |

## Inside build_adventure.py

Each object is declared once, in the order the file lists them: the attic's six things to click (with every line,
sound, pose and walk spot), the art layered over the painting (`prop()`: pass-through sprites anchored at their
bottom centre), the chest close-up, then the items, the combination, the colour lock, the two views (hints, lights,
floor), and the metadata, setting, Tilly's sprite sets, the spoken opening and the events (the fishing-rod idea, a
late one, the kettle downstairs, the sparkle nudge (`sparkle_nudge` makes it due at 40 s, `sparkle_say` says it once
nothing holds it back, so it waits out Grandpa's answer instead of being dropped), the drawing she walked past).

Every helper comes from `tools/advkit` (`obj`, `prop`, `I`, `U`, `item`, `M`, `SF`, `SHOW`, `SEQ`/`BEAT`, `TRAVERSE`,
`play_pose`, `H`, `sprite`, `voice.attach`, `voice.marks`...), so a builder copying this file copies calls to the
tested kit, not private helpers (`pocket`, an item with its art in `items/`, is advkit's too). The only local ones
are this game's conventions: `SAY` (a line by clip name), `art` (a sprite at the painting's scale),
`THEN`/`OPEN_LOCK_AFTER` (her line, then something once it is said), `AFTER` (a sequence beat once the line before it
is said: after its voice, or its reading time), `GRANDPA` (his line, `speaker: "Grandpa"`), `GIGGLE` (a giggle's
flag, read by its `setting.secrets` entry (the chip counts them: `{secrets}`); `SECRETS`: the two secrets
a kids' game has, named by the deed) and `TAKE_MAGNET` (the shelf pickup, shared by Hand and the
yo-yo). The script checks that `max_score` equals the points on offer and that every
object is in a view. The two passwords' states are not typed: `PASSWORDS` names a route to each milestone and
`advkit.adventure.password_from_route` replays it through the engine at build time (`make.py check --strict` fails if
the committed states drift; the build fails if a route can't be taken or its `reveal_when` doesn't hold).

Every pose is one `play_pose` effect (ADVENTURE_SCHEMA → Effect Types): the ride (with the empty floor under Pepper as
`also`), the tug, fishing (a sequence: the key comes up at the CLINK, `at_voice`, Biscuit peeks, and Grandpa calls
up once her line is said), the raisin, the chair (three `steps`:
climb up, sit and talk, climb down) and Biscuit's trot after her at the end (three sheets as `steps` with
`hide_player: false`; its `then` is the win card). The walk-out is one `traverse` into the doorway, drawn whole and fading out (`fade_out`, no rim occluder), with
`hide_at_end` and `then`.

No delay is timed to a recording. A beat that follows a line is a `sequence` beat with `after_voice` (the lock opens,
the close-up comes, the sad trombone plays once her line is said); a beat inside a line uses `at_voice`, a mark kept
in `audio/voice/marks.json` (the key comes up at the CLINK, the purr under "Purrrr"); an event's line simply waits its
turn. Sounds timed to the art sit on the sheet's own frame (`sprite.frame_sounds`: the lid's puff on `chest_lift`,
the cushion on `tilly_climb`, the paws on `biscuit_trot_a`, the mrrp on `biscuit_peek`), and Biscuit's peek is a
`play_pose` with `instead_of: ["biscuit_loaf"]`; the `delay_then`s left time the opening's fade and the lid's swap.

## Moments and how they're built

From a screenshot in the tour (`make.py play` writes `playthrough-out/tilly-and-the-attic-door/tour/NN-*.png`, one per
stop in `playthrough/tour.json`) to the schema feature and the place in `build_adventure.py` that makes it, and the
art script behind its sprite. Search `build_adventure.py` for the name in the third column.

| Tour stop | What you see | In `build_adventure.py` | Schema feature (ADVENTURE_SCHEMA) | Art from |
| --- | --- | --- | --- | --- |
| `01-attic-start`, `02-attic-after-intro` | the attic fading in, her three opening lines | `phases` (`on_enter` SEQ), `setting.wake`, `setting.music` | Phases; `sequence` (after_voice); Cutscenes and a playable prologue (wake) | `build_paint_edits.py` (the painting), `draw_window_rain.py` |
| `03-attic-yoyo-taken` | the yo-yo gone from Pepper's nose strap | `rocking_horse` Hand | `hide_object`, `set_state`, `add_item` | `build_paint_edits.py` (`yoyo_on_horse`) |
| `04-attic-magnet-taken`, `25-`, `26-pose-reach-shelf*`, `27-reach-shelf-said` | dissolving up onto the chest, reaching the magnet down, then her line said up there with the magnet at her chest | `TAKE_MAGNET`, `TOOK_MAGNET`, `toy_shelf` Hand and `U("yoyo")` | `play_pose` of two steps (the first's `effects` `at_frame`: the magnet leaves the shelf; the hold's `effects`: her line; `ends_with_line`); the pose sprites' `fade_in`/`fade_out` cross-fade with her | `build_walkout_poses.py` (`reach_shelf`), `build_pose_talk.py` (the grab and the hold) |
| `05-attic-rod-made` | magnet + yo-yo = fishing rod | `combinations` | Combinations | `items/` |
| `06-`, `07-pose-ride*` | riding Pepper, her mouth moving | `rocking_horse` Hand (`play_pose(..., also=["pepper_gone"])`) | `play_pose`; `talk_overlay` | `build_sprites.py` (`tilly_ride`, `pepper_gone`) |
| `08-`, `09-`, `10-pose-*` | climbing into the armchair, sitting (her line starts here, her mouth moving), climbing down | `armchair` Hand (`play_pose(steps=...)`) | `play_pose` steps (the sit step's `effects`); `talk_overlay` | `build_sprites.py` (`tilly_climb`, `tilly_sit`) |
| `11-pose-tug` | tugging the locked lid, talking | `toy_chest` Hand | `play_pose`; `talk_overlay` | `build_sprites.py` (`tilly_tug`), `build_pose_talk.py` (its mouths) |
| `11b-pose-unhook` | unhooking the yo-yo from Pepper's nose | `rocking_horse` Hand | `traverse` `from_here`, then `play_pose` (`at_frame` 1) | `build_adventure.py` (`tilly_unhook`: the tug sheet's frames 0 and 3, flipped, `UNHOOK_AT`) |
| `12-`, `13-pose-fish*`, `14-attic-key-in-hand` | fishing; the clink at the CLINK; Biscuit peeks; the key in her Items as she stands; Grandpa calls up; then the PEPPER code | `floor_crack` `U("magnet_on_string")`, `BISCUIT_PEEKS`, `WARMER`, `PASSWORDS` | `sequence` (`at_voice` from `audio/voice/marks.json`); `play_pose.then`; `message.speaker`; Passwords (`reveal_when` on `key_caught`, set in the last beat) | `build_sprites.py` (`tilly_fish`, `biscuit_peek`) |
| `15-chest-closeup` | the drawing pinned in the lid (and on the open lid in the room until it is taken, `lid_drawing_room`) | `chest_closeup`, `balloon_drawing` | Views (`back_label`); `lid_lining` state sprite; `visible_when` | `build_lid_lining.py`, `build_lid_drawing.py`, `build_drawing_item.py` |
| `16-attic-chest-open` | the lid pops open | `toy_chest` `U("little_key")` | `sequence`; sprite `loop: false` (`chest_lift`) | `build_chest_lift.py` |
| `17-keypad-open` | the colour lock, the drawing beside the keys | `color_lock` (`reference`, `on_fail` ladder) | Puzzle Widgets → keypad | `build_drawing_item.py` (the reference) |
| `18-attic-door-open`, `19-walking-out` | the door open; she walks into the doorway, Biscuit trots after, each drawn whole and fading out | `color_lock.on_solve`, `WALK_OUT` | `traverse` (`fade_out`, `hide_at_end`); `play_pose` steps (`hide_player: false`) | `build_walkout_poses.py` (`tilly_walk_away`, `biscuit_trot_*`) |
| `20-win` | the cocoa card: her voiced sentence, 20 of 20 stars, one line for the two secrets (the found one by title, the rest ???), Grandpa's note if the drawing wasn't turned over, the narrator's close | `WIN_CARD`, `SECRETS` | `game_over` (`image`, `voice_parts`, `epilogue`); `setting.secrets` | `build_win_cocoa.py` |
| `21-`, `22-raisin-*` | the raisin gag, Biscuit's verdict | `floor_crack` Hand (SEQ) | `sequence` (after_voice), `play_pose` | `build_walkout_poses.py` (`tilly_raisin`) |
| `23-`, `24-pose-pet*` | kneeling at the pouf, scratching Biscuit | `biscuit_cat` Hand | `play_pose`; object `shadow`; the purr at a mark (`at_voice`) | `build_walkout_poses.py` (`pet`) |

The Community card's build-script line count is counted by `build_adventure.py` itself (every `.py` line under
`scripts/`, rounded to the hundred), so `check --strict` fails if a script changes and `adventure.json` isn't rebuilt.

The Python packages are in `requirements.txt` (Pillow, NumPy, OpenCV, SciPy); the sound scripts also need ffmpeg.
