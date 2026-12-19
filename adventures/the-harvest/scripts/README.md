# The Harvest: build scripts

`adventure.json` is generated: the scripts marked **writes adventure.json** each own their part of it (by id) and patch
it in place, in `make.py adventure` order. Each generator holds its lines in their final words (how the pilot talks:
`voice_guide.md`) and declares its death sounds and footsteps (`tools/advkit/wiring.py`), so nothing runs after them to
fix their output. Paths below are relative to `adventures/the-harvest/`; run the scripts from there unless the line
says otherwise. Reusable steps live in `tools/advkit` (keying: `keying.py`, mask edits: `edits.py`, sounds wired to
moments: `wiring.py`, wearable anchors: `anchors.py`); these scripts call them.

## One command

```bash
python3 adventures/the-harvest/scripts/make.py adventure      # every step that writes adventure.json, in the right order
python3 adventures/the-harvest/scripts/make.py check         # the validator, and no hand edits, the floors, the showcase bar on the whole game (fails on its errors)
python3 adventures/the-harvest/scripts/make.py idempotence   # the adventure steps twice on a COPY: the 2nd run must change nothing
python3 adventures/the-harvest/scripts/make.py prove         # the soft-lock milestones (the maze zone by zone, the ending, three first-floor legs; `--cache`)
python3 adventures/the-harvest/scripts/make.py play          # every browser suite (dev server on :5173)
python3 adventures/the-harvest/scripts/make.py first_floor   # scripts/first_floor/ (every upstairs room) into adventure.json
python3 adventures/the-harvest/scripts/make.py all           # art, audio, first_floor, opening, maze, check, prove
```

Steps: `art`, `audio`, `first_floor` (with the opening), `maze` (build_maze),
`adventure` (first_floor → maze), `check`, `idempotence`, `prove`, `play`. `idempotence` copies the whole folder to a temp dir, never touches the real file, and also lists
**drift**: values in the committed adventure.json that a rebuild would change (a hand edit the scripts will undo).
Needs Python 3 with Pillow, NumPy and OpenCV, ffmpeg, Node 20+, and Playwright for `play`.

## adventure.json (in `make.py adventure` order)

| Script | Reads | Writes |
| --- | --- | --- |
| `build_tag_code.py` | `ui/glyph_*.png`, the specimen tag icon | `closeups/tag_code.webp` (the code scratched on the tag) and `ui/code_reference.webp` (the keypad's reference) |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover_collage.webp` (the card's cover: the Stasis Hold as the game starts, the pilot on his spot, `tools/advkit/cover.py` `layout: "card"`) |
| `build_cage_scratches.py` | nothing | `sprites/cage_scratches.png`: the Keth-Vari's scratched route on its cage floor (shown when the override opens the cage) |
| `build_first_floor.py` (+ `first_floor/`, imported) | `floors.json` (every room's walk_area, through `FLOOR()` in `first_floor/_kit.py`), `first_floor/opening.py` (the opening: views `intro_spacewalk` and `intro_panel_closeup` with their `sw_*`/`pn_*` objects, the abduction cutscene, `setting.prologue`, tutorial, `wake`, `narration`, `intro_title`, the eva sprite sets, the wake-up line and `sw_panel_open`; it reads `intro/sprites/eva_rail_v3.json`, sprite sizes and which `intro/audio/v2/` clips exist, never adventure.json), `first_floor/<room>.py` (each room's views and objects) `first_floor/shared.py` (the first floor's items, the grappling-line combination, its events, the hunter and alarm patrols, the lab keypad) and `first_floor/game.py` (the whole-game parts: setting's room sound, music, clock, fallbacks, first-floor sound names, the sighting cutscene and dev skips; the character; the declared flags; the phases), all on `tools/advkit` | **writes adventure.json**: each declared entry replaces the one with the same id where it sits (new ones are added at the end); game.py's and opening.py's setting keys are merged in place, the character gets the opening's eva sprite sets, and retired ids and keys (`RETIRED`, `intro_text`, the killer stub, empty lists) are removed; `--check` exits 1 if adventure.json differs (a hand edit). Edit the first floor and the opening here, never in adventure.json; `metadata`'s words (description, difficulty, cover) are hand-owned |
| `build_maze.py` (+ `maze/`, imported) | `maze/outer_ducts.py`, `maze/gut.py`, `maze/purge_core.py`, `maze/airlock.py` (each zone's views, objects, items, events, patrols, cycles, meters, pursuers, widgets and sounds, on `maze/_kit.py`: `maze_view`, `EXIT`, `MAZE_FLOOR`, `ZONE_CHECKPOINT`), their floors (`maze/floors_*.json`, from `maze/floors_*.py`) and idle loops (`maze/idle_*.json`), the sidecars of the maze's sprites | **writes adventure.json**: removes the old maze (`act1_v6_*` views, `v6_*` objects, the maze-era rooms, old meters and items, as listed in `maze/__init__.py`), then places each declared entry by id; merges `setting.sounds`; `max_score` = the sum of the game's unique scores (bonus ones left out); errors on a view naming an undeclared object; `--check` exits 1 on a hand edit; `--out <name>` writes a copy for testing instead (never commit it). The maze's words are final here |

## Art (in `make.py art` order)

The blue- and green-screen keys (`build_walk_v3`, `build_rope_sheet`, `build_hunter_drone`, `build_intro_sprites`,
`build_intro_v2_sprites`) are `advkit.keying.screen_key` with each sheet's own settings, and the
hub's merged edits (`build_hub_screens`, `build_hub_cover`, `merge_bg_edit`) are `advkit.edits`: the same pixels as the
scripts' old copies (every output compared byte for byte, Dec 2026).

| Script | Reads | Writes |
| --- | --- | --- |
| `build_walk_refs_v3.py` (by hand, done) | `sprites/character_idle.png`, `sprites/character_walk.png` (a back frame: re-running it now takes the v3 back) | `sprites/raw/walk_v3/ref_*.png`: the model, true-size guides and six-pose stick-leg guides for the walk on the Blackmarsh method (runbook https://claude.ai/artifact/NPyztc3jJ9auecQ44Q2ufp) |
| `build_walk_v3.py` | `sprites/raw/walk_v3/{side_try2,side_try5,side_try9,side_try10,front_try2,back_try1}.png` (the owner's Gemini sheets, 3 x 2 on blue, and the one-figure frame 5') | `sprites/source/character_walk.png`: the walk on the standard method, 4 frames x 3 directions (right, down, up). Side: side_try2's two strides with its pass (frame 1) after each, the second with its legs' colours traded (`far_leg_pass()`: the darker far leg stands, the lighter near leg swings through) (the reach frames, side_try5's and frame 5', kicked the boot high in front and are out; `frame5()` stays for reference); front: front_try2's 0, 1, 2, 5 (2 and 5 tone-matched); back: back_try1's 0, 1, 3, 4. Columns 0 and 2 are the foot plants, every frame scaled to the idle's height, feet on the ground row, the side frames shifted so the planted boot holds still (`SIDE_SHIFT`). Then `clean_player_sprites.py`, `build_talk_sheet.py`, `build_helmet_anchors.py`, `make.py adventure` |
| `walk_legs.py` | (a module, imported by `build_walk_v3.py`) | `swap_legs()` / `paint_leg()`: the side walk's far-leg half made in code from the drawn near-leg half (the legs' colours traded by brightness rank, cloth and footwear apart; Halfmoon Ledge's method, made general, Dec 18 2026), so each leg leads in turn |
| `clean_player_sprites.py` | `sprites/source/character_{walk,idle,standup,rope}.png` (never written) | `sprites/character_{walk,idle,standup,rope}.png`: hard edges, no halo, one ground row |
| `build_keth_sheet.py` | `sprites/raw/keth_vari_raw.png` (the owner's picture, Dec 10 2026, never written) | `sprites/caged_prisoner.png`: the Keth-Vari's four frames (pacing on 0-2, facing the pilot on 3), keyed with `advkit.keying`, in common cells, feet on the bottom row |
| `build_pilot_poses.py` | `sprites/raw/leap_fall_raw.png`, `sprites/raw/hook_climb_raw.png` (the owner's pictures, Dec 10 2026, never written) | `sprites/character_crouch.png`, `character_leap.png`, `character_fall.png` (the gap death's sets) and `character_hook_climb.png` (the morgue hook's pose), keyed and cut to his walk sheet's 300x410 cells at his true size |
| `build_helmet_back.py` | `sprites/source/emergency_helmet.png` | `sprites/source/emergency_helmet_back.png` |
| `build_talk_sheet.py` | `sprites/character_idle.png` | `sprites/character_talk.png` (4 mouth shapes x 2 directions) |
| `build_helmet_anchors.py` | the cleaned idle, walk and talk sheets, both helmets | `sprites/helmet_worn.png`, `helmet_worn_back.png`, `scripts/helmet_wearable.json` (the head point per frame and the helmet's `wearable`, read by `first_floor/`) |
| `build_eva_v3.py` | `intro/sprites/raw/v3/*.webp` | `intro/sprites/eva_{float,rail,turn,cutscene}_v3.png`, `eva_rail_v3.json` |
| `build_eva_tune.py` | `intro/sprites/raw/eva_tune_raw.webp` | `intro/sprites/eva_tune.png` |
| `build_intro_v2_sprites.py` | `intro/sprites/raw/harvester_edge.webp`, `intro/backgrounds/source/intro_panel{,_empty}.webp` | `intro/sprites/harvester_edge.png`, `panel_door.png` |
| `build_intro_sprites.py` | `intro/sprites/raw/<sprite>_<frame>.*` | `intro/sprites/specimen_limp.png`, `pod_float.png` (the abduction cutscene) |
| `gut_panel.py` | `intro/backgrounds/source/intro_panel_empty.webp` | `backgrounds/edit_raw/intro_panel_gutted_original.webp` (the drawn backplane the owner's edit was made on; the game's `intro/backgrounds/intro_panel_gutted.webp` is that edit, `edit_raw/intro_panel_empty_edit.webp`, merged in by `merge_bg_edit.py`, a hand step) |
| `extract_glyphs.py` | `closeups/cataloguer_specimens.webp` | `ui/glyph_*.png` (keypad keys: the code traced from the centre data plate, its characters found in the picture by contrast, no stored coordinates; decoys drawn) |
| `build_breach_panel.py` | the corridor painting, `ui/glyph_*.png` (decoys only) | `sprites/breach_panel_{green,alarm,override}.png` |
| `build_glyph_screens.py` | `backgrounds/edit_raw/*_before_glyphs.webp`, the owner's glyph edits (`*_glyphs.webp`) and their masks | `closeups/lab_terminal.webp`, `backgrounds/act1_processing_lab.webp`, `backgrounds/act1_specimen_archive.webp`, `closeups/cataloguer_specimens.webp`: the ship's screens and labels in its own glyph script, the cataloguer's keyboard grown into glyph keys (only the masked areas, aligned and sharpened with `advkit.edits`) |
| `build_vent_open.py` | the corridor painting, the owner's open-vent edit (`backgrounds/edit_raw/act1_corridor_vent_open.webp`) and its mask | `sprites/vent_cover_open.png` (the painted open hatch and lifted grate: what the edit changed, cut as a sprite, colour-matched with a soft edge; the painting stays closed) and `scripts/vent_cover_open.json` (where it sits) |
| `build_okafor_eyes.py` | the morgue painting, the owner's closed-eyes edit (`backgrounds/edit_raw/act1_morgue_eyes_edit.webp`) and its eyes mask | `sprites/okafor_eyes_closed.png` (his eyes shut, cut to the mask; shown once the pilot closes them) and `scripts/okafor_eyes_closed.json` (where it sits) |
| `build_pod_shard.py` | the shard's item icon (`items/pod_glass_shard.png`) | `sprites/pod_shard.png` (the icon turned point-down, a four-frame glint: the shard hanging from his pod's rim in the Stasis Hold, the first pickup) |
| `build_override_glyph.py` | `ui/glyph_eyehook.png` (the keypad's eye-hook glyph) | `sprites/override_glyph_screen.png` (the lab terminal's red symbol once unlocked), `sprites/override_glyph_cap.png` (the same mark stamped on the hub's override cap), `scripts/override_glyph.json` |
| `defringe_props.py` | `sprites/source/` originals of `organic_growth`, `nutrient_dispenser`, `maintenance_hatch`, `instrument_rack` (copied there on first run) | the four sprites with the blue key fringe despilled at their edges; `instrument_rack.png` as two frames (full, then the tray without the scalpel) |
| `build_hub_screens.py` | `backgrounds/edit_raw/act1_security_hub_before_screens.webp`, the edit and its mask | `backgrounds/act1_security_hub.webp`, `hub_screens.json` (the glass boxes) |
| `build_hub_cover.py` | `backgrounds/edit_raw/act1_security_hub_cover_*`, its mask | `backgrounds/act1_security_hub.webp` (cover shut), `sprites/hub_cover_open.png` |
| `build_hub_override_cap.py` | the hub painting, the open-cover painting | `sprites/hub_override_cap.png` (the button's cap, cover shut and open), `scripts/hub_override_cap.json` (its place); the engine adds the glow |
| `draw_line_ends.py` | `sprites/source/carcass_hook.png`, the Stasis Hold painting | `sprites/grappling_line_ends.png` (the knot and the hook), `scripts/grappling_line.json` (the line's ends, sag and colours); the engine draws the line |
| `build_hunter_drone.py` | `sprites/raw/hunter_drone_strip.webp` | `sprites/hunter_drone.png` |
| `build_curator_sheet.py` | `sprites/raw/curator_*.webp` | `sprites/curator.png` |
| `build_cat_run.py` | `sprites/raw/black_cat_run_raw.png` (the owner's six gallop frames on blue) | a thin caller of `advkit.sprites.run_sheet`: `sprites/black_cat_run.png` (one row, stretch, land, bunch twice; matched to the sitting cat's head, drawn at its scale 0.19; noses at one x, feet on one row) and `scripts/black_cat_run.json` (its frame size, read by `first_floor/containment_corridor.py`): the corridor cat running off when petted (`move_object`) |
| `build_idle_life.py` | the lab, morgue, shaft, corridor and feeding-station paintings (`backgrounds/act1_*.webp`) | `advkit.sprites.idle_loop` pulse and flicker loops of the rooms' ceiling lights: `sprites/idle_*.png` and `scripts/idle_life.json` (each loop's sprite block and place, read by `first_floor/_kit.py` `IDLE()`): every first-floor walking room has two things moving (Ground Rule 13); re-run after a merged edit to one of those paintings |
| `build_maze_art.py` | the maze's raw Gemini pictures (`backgrounds/edit_raw/`, `sprites/raw/`, `items/raw/`; prompts in `prompts/maze_*.txt`, every call in `prompts/pictures.json`) | the maze's new painting (`backgrounds/maze/maze_siphon_root.webp`), the open airlock doors and drop pod (`sprites/airlock_doors_open.png`, `drop_pod*.png`, merged from the masked edit), the dark-beams Earth (`closeups/earth_siphon_dark.webp`, `sprites/earth_dark_overlay.png`), the brood swarm, the jammed multitool and two item icons, each with its sidecar |
| `draw_maze_map.py` | its own LINKS table (the maze's screens and doors) | `closeups/maze_map.png` (the ventilation map) and one "you are here" layer per screen (`closeups/maze_map_here_<view>.png`) |
| `build_feed_escape.py` | the hub painting | `sprites/feed_barrier_flicker.png`: the hub monitor's barrier flickering as the Keth-Vari runs (the override's payoff) |
| `build_floor_masks.py` | the walking rooms' paintings (`backgrounds/*.webp`, `backgrounds/maze/maze_gas_chamber.webp`) and its own table of seeds, `bounds` (the floor's outline where it meets wall, pit, rail or furniture base) and `exclude` cuts per room | `backgrounds/floor_masks/<view>.png` (the painting with its open floor magenta; the packer leaves the folder out) and `scripts/floors.json` (each first-floor walking room, its walk_area traced 18/16 units inside the mask with `advkit.floors`, plus the Stasis Hold's far-ledge variant). Run it before `make.py adventure`; `--check` (in `make.py check`, with `preview-hotspots --check --mask` per room) fails if a mask or floor is stale or a spot he is put on is off its floor; `--compare` against adventure.json |

By hand (they take arguments or a manual step, so `make.py art` leaves them out):

| Script | What it does |
| --- | --- |
| `build_player_idle.py <gemini look frame>` | the idle loop (breathing plus a glance) from the base frame and a Gemini edit |
| `build_rope_sheet.py` | `sprites/raw/rope_hang_*.png` → `sprites/character_rope.png`; copy it to `sprites/source/` before `clean_player_sprites.py` |
| `merge_bg_edit.py` | merges one Nano Banana edit into its original painting, only the edited area (aligned by ORB + RANSAC): the command line of `tools/advkit/edits.py` (tests in `tools/advkit/tests/test_edits.py`) |

## Audio and voices

| Script | Reads | Writes |
| --- | --- | --- |
| `make_placeholder_assets.py` | nothing | stand-in music, sounds and two icons where no real file exists (`--force` overwrites) |
| `make_intro_placeholders.py` | nothing | the opening's stand-in effects (`intro/audio/*`) where no real clip exists |
| `make_radio_rock.py` | `intro/audio/source/radio_rock.mp3`, `fm_tuning.wav` | `intro/audio/radio_rock.mp3`, `radio_rock_out.mp3` |
| `make_maze_audio.py` | nothing (`tools/sfx.py`) | `audio/maze/*.mp3`: the three zones' beds (-20 LUFS) and the maze's effects (-18: the purge warning and roar, the valve, Vesk chitters, the pod's clamps and launch, the beams dying); stand-ins, never overwrites; `--force` |
| `make_tally_sfx.py` | nothing (`tools/sfx.py`) | `audio/tally_chirp.mp3`, `audio/tally_stall.mp3`: Tally the cataloguer's chirp and its stall (stand-ins) |
| `make_crt_power_on.py` | nothing (`tools/sfx.py`) | `audio/crt_power_on.mp3`: the hub's monitors warming up (stand-in; never overwrites; `--force`) |
| `make_panel_chirp.py` | nothing (`tools/sfx.py`) | `audio/panel_chirp.mp3`: the corridor status panel's two bright notes when touched or spoken to (stand-in; never overwrites; `--force`) |
| `make_hold_beats.py` | nothing (`tools/sfx.py`) | `audio/pod_drain.mp3`, `audio/pod_rattle.mp3`: the Stasis Hold's two timed beats (stand-ins; never overwrites; `--force`) |
| `install_music.py` | `audio/music/source/` (the owner's three ElevenLabs Music pieces, 60 s each) | `audio/music/the_hold.mp3`, `corridors.mp3`, `alarm.mp3`: each cut at the beat where it sounds most like its own start, its first second crossfaded with what followed the cut (a seamless `<audio loop>`), mastered with `advkit.audio.master` (-23.5, -23 and -21 LUFS); `--report` checks the seams over three loops |
| `make_room_beds.py` | `audio/source/` (originals, copied there once) | the first floor's room beds (ship drone, Feeding Station, Stasis Hold, morgue, archive, the lab's 90 s loop) and levels (door, alarm, Curator steps, score, death sting, hunt alarm, clang, pickup), each measured again until it lands (`advkit.audio`) |
| `master_intro_audio.py` | the untouched originals in `**/source/` | every mastered clip, through `advkit.audio.master` (measured again until it lands): intro, voices (-16 LUFS), deaths, menu beds; leaves `make_radio_rock.py`'s song, outro and squelch alone |
| `install_voice_takes.py name=take.mp3 ...` | new raw takes | `audio/voice/<name>.mp3` (old take backed up, silence trimmed, mastered) |
| `tts_intro_lines.py` | `first_floor/opening.py`'s texts, `voice_cues_intro.json`, `ELEVENLABS_API_KEY` | the opening's pilot lines (or `--install <dir>` for takes made elsewhere) |

## Data files

`voice_guide.md` (how the pilot talks: length, tone, what to keep), `voice_cues_intro.json`,
`voice_cues_upstairs.json` (ElevenLabs acting cues), `hub_screens.json`, `hub_override_cap.json`, `grappling_line.json`, `helmet_wearable.json`, `floors.json` (the walking floors traced from `backgrounds/floor_masks/` by `build_floor_masks.py`).

## Experiments and tests

`playthrough/`: the browser suites (`run-all.cjs` runs them all; see its README).

## Retired (deleted Dec 7 2026)

Nothing current imported or called these. They were deleted from `scripts/retired/` on Dec 7 2026; to read one, `git show 650c745:adventures/the-harvest/scripts/retired/<name>`.

| Script | Why |
| --- | --- |
| `build_vent_maze_v6.py`, `vent_story_v6.py`, `design_vent_maze_v6.py`, `augment_vent_maze_v6.py`, `vent_maze_v6_grid.json`, `draw_vent_map_v6.py`, `draw_player_map_v6.py`, `build_vent_sprites_v6.py`, `make_vent_audio_v6.py`, `sim_breath.py` | the v6 maze "The Colony" (180 generated screens), replaced by the three-zone maze in `maze/` (Dec 17 2026; deleted with its unused paintings, sprites and map; in git history before the switch) |
| `build_vent_maze.py`, `design_vent_maze.py`, `draw_vent_map.py` | the v3 maze (replaced by v6) |
| `design_vent_maze_v4.py`, `draw_vent_map_v4.py`, `vent_maze_v4_grid.json` | the v4 proposal, never built |
| `design_vent_maze_v5.py`, `draw_vent_map_v5.py`, `vent_maze_v5_grid.json` | the v5 proposal, superseded by v6 |
| `compose_security_closeup.py` | the security close-up, retired (everything happens in the Security Hub) |
| `build_hub_override_button.py`, `build_override_glow.py` | the pasted override button and its glow (the button is painted now; the engine's `sprite.glow` on `hub_override_lit`) |
| `build_hook_on_rail.py` | cut the rail's pixels out of the carcass hook so the rail looked in front; the morgue's `view.foreground` does it now |
| `apply_voice_pass.py`, `voice_pass.json` | rewrote ~1,000 lines of the built file by exact match after the maze build; every line it still changed (195 maze lines) is now written in its final words in `vent_story_v6.py`/`build_vent_maze_v6.py` (Dec 2026; the guide part is `voice_guide.md`) |
| `build_glimpse_feed.py` | baked the Curator glimpse's graded still of the Stasis Hold (`closeups/feed_stasis_hold.webp`, deleted), the CRT overlay and the static; the cutscene's `feed` shows the room live now (Dec 2026). `sprites/feed_overlay.png` and `feed_static.png` stay, committed as made, for the Security Feeds view's `cctv` |
| `build_walk_v2.py` | the 8-frame walk (`sprites/raw/walk_v2/`), replaced by `build_walk_v3.py`'s six-frame walk on the standard method (Dec 2026) |
| `wire_death_sounds.py`, `wire_footsteps.py` | patched each death's sound and the Gut's soft steps in after the maze build; the maze generator declares both now (`advkit.wiring`) |
