# The Harvest: build scripts

`scenario.json` is part hand-written and part generated: the scripts marked **writes scenario.json** patch it in place,
and their order matters (the maze build brings back the old wording, the generic death sting and the metal footsteps,
so the passes that fix those always run after it). Paths below are relative to `scenarios/the-harvest/`; run the
scripts from there unless the line says otherwise.

## One command

```bash
python3 scenarios/the-harvest/scripts/make.py scenario      # every step that writes scenario.json, in the right order
python3 scenarios/the-harvest/scripts/make.py check         # the validator
python3 scenarios/the-harvest/scripts/make.py idempotence   # the scenario steps twice on a COPY: the 2nd run must change nothing
python3 scenarios/the-harvest/scripts/make.py prove         # the soft-lock milestones (the vent maze zone by zone, two first-floor legs)
python3 scenarios/the-harvest/scripts/make.py play          # every browser suite (dev server on :5173)
python3 scenarios/the-harvest/scripts/make.py first_floor   # scripts/first_floor/ (every upstairs room) into scenario.json
python3 scenarios/the-harvest/scripts/make.py all           # art, audio, first_floor, opening, maze, check, prove
```

Steps: `art`, `audio`, `opening` (master_intro_audio, then build_intro_v2, which measures the mastered clips), `maze` (build_vent_maze_v6 → arrival-spots →
apply_voice_pass → wire_death_sounds → wire_footsteps), `scenario` (both, without mastering), `check`, `idempotence`,
`prove`, `play`. `idempotence` copies the whole folder to a temp dir, never touches the real file, and also lists
**drift**: values in the committed scenario.json that a rebuild would change (a hand edit the scripts will undo).
Needs Python 3 with Pillow, NumPy and OpenCV, ffmpeg, Node 20+, and Playwright for `play`.

## scenario.json (in `make.py scenario` order)

| Script | Reads | Writes |
| --- | --- | --- |
| `build_tag_code.py` | `ui/glyph_*.png`, the specimen tag icon | `closeups/tag_code.webp` (the code scratched on the tag) and `ui/code_reference.webp` (the keypad's reference) |
| `test_merge_bg_edit.py` | a synthetic painting and edit | nothing: tests `merge_bg_edit.py` (`python3 scripts/test_merge_bg_edit.py`) |
| `build_cover.py` | `intro/backgrounds/intro_orbit.webp`, `backgrounds/act1_stasis_hold.webp`, `backgrounds/act1_specimen_archive.webp`, `sprites/character_idle.png` | `covers/cover_collage.webp` (the Community card's cover; `tools/advkit/cover.py`) |
| `build_cage_scratches.py` | nothing | `sprites/cage_scratches.png`: the Keth-Vari's scratched route on its cage floor (shown when the override opens the cage) |
| `build_first_floor.py` (+ `first_floor/`, imported) | `first_floor/<room>.py` (each room's views and objects) `first_floor/shared.py` (the first floor's items, the grappling-line combination, its events, the hunter and alarm patrols, the lab keypad) and `first_floor/game.py` (the whole-game parts: setting's room sound, music, clock, wake, fallbacks, first-floor sound names, the sighting cutscene and dev skips; the character; the declared flags; the phases), all on `tools/advkit` | **writes scenario.json**: each declared entry replaces the one with the same id where it sits (new ones are added at the end); game.py's setting keys are merged in place, the character keeps the opening's eva sprite sets, and retired ids and keys (`RETIRED`, `intro_text`, the killer stub, empty lists) are removed; `--check` exits 1 if scenario.json differs (a hand edit). Edit the first floor here, never in scenario.json |
| `build_intro_v2.py` | its own line table, `intro/audio/**` clip lengths (ffprobe), `intro/sprites/eva_rail_v3.json` and sprite sizes | **writes scenario.json**: the opening (views `intro_*`, `setting.prologue`, `setting.cutscenes`, tutorial, wake timing) |
| `build_vent_maze_v6.py` (+ `vent_story_v6.py`, imported) | `vent_maze_v6_grid.json`, maze backgrounds | **writes scenario.json** (path as argument; run from the repo root): every `act1_v6_*` view, `v6_*` object, the maze's patrols, cycles, meters, pursuers, events and items; also mirrored maze frames and `sprites/core_grate*.png`, `maze_back_sealed_*.png` |
| `tools/arrival-spots.mjs` (repo tool) | scenario.json | **writes scenario.json**: `set_view.at` for every door into a walking view |
| `apply_voice_pass.py` | `voice_pass.json` (old line → new line, `voice_relink`), `audio/voice/` | **writes scenario.json** (the first-person Act 1 lines) and `voice_pass.json` (`voice_relink`) |
| `wire_death_sounds.py` | `audio/deaths/*.mp3` | **writes scenario.json**: `sound` on every losing `game_over`, by death title |
| `wire_footsteps.py` | `vent_maze_v6_grid.json` (zone 2) | **writes scenario.json**: soft `walk_area.footsteps` on the Gut's views |

Run once before `build_vent_maze_v6.py`, only after a new layout: `design_vent_maze_v6.py` (seeded layout search →
`vent_maze_v6_grid.json`), then `augment_vent_maze_v6.py` (adds breath 9, the surge, membranes and tunnels to that grid,
in place).

## Art (in `make.py art` order)

| Script | Reads | Writes |
| --- | --- | --- |
| `build_walk_v2.py` | `sprites/raw/walk_v2/{side,front,back}.webp` | `sprites/source/character_walk.png` (8 frames x 3 directions) |
| `clean_player_sprites.py` | `sprites/source/character_{walk,idle,standup,rope}.png` (never written) | `sprites/character_{walk,idle,standup,rope}.png`: hard edges, no halo, one ground row |
| `build_helmet_back.py` | `sprites/emergency_helmet.png` | `sprites/emergency_helmet_back.png` |
| `build_talk_sheet.py` | `sprites/character_idle.png` | `sprites/character_talk.png` (4 mouth shapes x 2 directions) |
| `build_helmet_anchors.py` | the cleaned idle, walk and talk sheets, both helmets | `sprites/helmet_worn.png`, `helmet_worn_back.png`, `scripts/helmet_wearable.json` (the head point per frame and the helmet's `wearable`, read by `first_floor/`) |
| `build_eva_v3.py` | `intro/sprites/raw/v3/*.webp` | `intro/sprites/eva_{float,rail,turn,cutscene}_v3.png`, `eva_rail_v3.json` |
| `build_eva_tune.py` | `intro/sprites/raw/eva_tune_raw.webp` | `intro/sprites/eva_tune.png` |
| `build_intro_v2_sprites.py` | `intro/sprites/raw/*.webp`, `intro/backgrounds/intro_panel{,_empty}.webp` | `intro/sprites/eva_drift.png`, `eva_panel_*.png`, `harvester_edge.png`, `panel_door.png` |
| `build_intro_sprites.py` | `intro/sprites/raw/<sprite>_<frame>.*` | `intro/sprites/specimen_limp.png`, `pod_float.png` (the abduction cutscene) |
| `gut_panel.py` | `intro/backgrounds/intro_panel_empty.webp` | `intro/backgrounds/intro_panel_gutted.webp` |
| `extract_glyphs.py` | `closeups/cataloguer_specimens.webp` | `ui/glyph_*.png` (keypad keys: the code traced from the painting, decoys drawn) |
| `build_breach_panel.py` | the corridor painting, `ui/glyph_*.png` (decoys only) | `sprites/breach_panel_{green,alarm,override}.png` |
| `build_vent_open.py` | the corridor painting | `sprites/vent_cover_open.png` |
| `build_glimpse_feed.py` | the Stasis Hold painting | `closeups/feed_stasis_hold.webp`, `sprites/feed_overlay.png`, `feed_static.png` |
| `build_hub_screens.py` | `backgrounds/edit_raw/act1_security_hub_before_screens.webp`, the edit and its mask | `backgrounds/act1_security_hub.webp`, `hub_screens.json` (the glass boxes) |
| `build_hub_cover.py` | `backgrounds/edit_raw/act1_security_hub_cover_*`, its mask | `backgrounds/act1_security_hub.webp` (cover shut), `sprites/hub_cover_open.png` |
| `build_hub_override_cap.py` | the hub painting, the open-cover painting | `sprites/hub_override_cap.png` (the button's cap, cover shut and open), `scripts/hub_override_cap.json` (its place); the engine adds the glow |
| `draw_line_ends.py` | `sprites/source/carcass_hook.png`, the Stasis Hold painting | `sprites/grappling_line_ends.png` (the knot and the hook), `scripts/grappling_line.json` (the line's ends, sag and colours); the engine draws the line |
| `build_hunter_drone.py` | `sprites/raw/hunter_drone_strip.webp` | `sprites/hunter_drone.png` |
| `build_curator_sheet.py` | `sprites/raw/curator_*.webp` | `sprites/curator.png` |
| `build_vent_sprites_v6.py` | the vents runbook's raw pictures (`sprites/raw/`, `items/raw/`) | the maze's sprite sheets and item icons |
| `draw_player_map_v6.py` | `vent_maze_v6_grid.json` | `closeups/vent_map_v6.webp` and its four layers |

By hand (they take arguments or a manual step, so `make.py art` leaves them out):

| Script | What it does |
| --- | --- |
| `build_player_idle.py <gemini look frame>` | the idle loop (breathing plus a glance) from the base frame and a Gemini edit |
| `build_rope_sheet.py` | `sprites/raw/rope_hang_*.png` → `sprites/character_rope.png`; copy it to `sprites/source/` before `clean_player_sprites.py` |
| `merge_bg_edit.py` | merges one Nano Banana edit into its original painting, only the edited area (aligned by ORB + RANSAC) |
| `build_walkthrough_images.py <shots> walkthrough` | the walkthrough's screenshots, deck map and (v3) maze diagram from `vent_maze_grid.json` |

## Audio and voices

| Script | Reads | Writes |
| --- | --- | --- |
| `make_placeholder_assets.py` | nothing | stand-in music, sounds and two icons where no real file exists (`--force` overwrites) |
| `make_intro_placeholders.py` | nothing | the opening's stand-in effects (`intro/audio/*`) where no real clip exists |
| `make_radio_rock.py` | `intro/audio/source/radio_rock.mp3`, `fm_tuning.wav` | `intro/audio/radio_rock.mp3`, `radio_rock_out.mp3` |
| `make_vent_audio_v6.py` | nothing (imports `make_placeholder_assets.py`) | `audio/vents/*.mp3` stand-ins (never overwrites; `--force`) |
| `make_room_beds.py` | `audio/source/` (originals, copied there once) | the first floor's room beds (ship drone, Feeding Station, Stasis Hold, morgue, archive, the lab's 90 s loop) and levels (door, alarm, Stasis music, Curator steps, score, death sting) |
| `master_intro_audio.py` | the untouched originals in `**/source/` | every mastered clip: intro, voices (-16 LUFS), deaths, menu beds |
| `install_voice_takes.py name=take.mp3 ...` | new raw takes | `audio/voice/<name>.mp3` (old take backed up, silence trimmed, mastered) |
| `tts_intro_lines.py` | `build_intro_v2.py`'s texts, `voice_cues_intro.json`, `ELEVENLABS_API_KEY` | the opening's pilot lines (or `--install <dir>` for takes made elsewhere) |

## Data files

`vent_maze_v6_grid.json` (the maze layout; read by the maze build, the map and the footsteps), `vent_maze_grid.json`
(the retired v3 layout; still read by `build_walkthrough_images.py`), `voice_pass.json`, `voice_cues_intro.json`,
`voice_cues_upstairs.json` (ElevenLabs acting cues), `hub_screens.json`, `hub_override_cap.json`, `grappling_line.json`, `helmet_wearable.json`.

## Experiments and tests

`sim_breath.py`: Monte Carlo players crossing the Gut (chose 9 breaths over 8; done, kept for the record).
`draw_vent_map_v6.py`: the designer's map of the v6 layout (`design/vent_maze_v6_map.png`).
`playthrough/`: the browser suites (`run-all.cjs` runs them all; see its README).

## Retired (`retired/`)

Kept for history; nothing current imports or calls them, and their paths assume they still sit in `scripts/`.

| Script | Why |
| --- | --- |
| `build_vent_maze.py`, `design_vent_maze.py`, `draw_vent_map.py` | the v3 maze (replaced by v6) |
| `design_vent_maze_v4.py`, `draw_vent_map_v4.py`, `vent_maze_v4_grid.json` | the v4 proposal, never built |
| `design_vent_maze_v5.py`, `draw_vent_map_v5.py`, `vent_maze_v5_grid.json` | the v5 proposal, superseded by v6 |
| `compose_security_closeup.py` | the security close-up, retired (everything happens in the Security Hub) |
| `build_hub_override_button.py`, `build_override_glow.py` | the pasted override button and its glow (the button is painted now; the engine's `sprite.glow` on `hub_override_lit`) |
| `build_hook_on_rail.py` | cut the rail's pixels out of the carcass hook so the rail looked in front; the morgue's `view.foreground` does it now |
