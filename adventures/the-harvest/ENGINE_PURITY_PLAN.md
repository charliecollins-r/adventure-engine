# The Harvest, built purely on the engine: migration plan

> **Status (3 Dec 2026):** the first floor and every whole-game part of adventure.json are generated
> (`scripts/first_floor/`, game.py included): nothing in adventure.json is hand-owned except the seven maze-era views
> (act1_vent_junction ... act1_earth_closeup, patched by vent_story_v6.py). Staged moments use the engine's `sequence`
> effect instead of hand-timed `delay_then` chains with `view_is` guards. From across the gap to the shaft the first floor is
> proven exhaustively by `make.py prove`; the start-to-gap leg still does not finish (3.3M states after 30 min). The sections below are the original audit.
>
> **4 Dec 2026: E5-E8 are built (T2-T5 gone).** `sprite.glow` (the override button), `object.line` + `traverse.along`
> (the grappling line: no baked sag frames, no copied `CROSS_PATH`), `view.foreground` (the morgue rail in front of the
> hook; `build_hook_on_rail.py` retired) and wearables that follow `anchors.head` (the helmet: `idle_helmet`,
> `walk_helmet` and `build_helmet_sheets.py` gone; advkit `anchors.head_points`, K9). The scripts that remain write only
> pictures and a sidecar JSON the generator reads (`hub_override_cap.json`, `grappling_line.json`, `helmet_wearable.json`).
>
> **4 Dec 2026, later: G3, G4, G5 done; K3 and a keying helper in advkit.** No pass runs after the generators any more.
> The voice pass (T13) changed only maze lines by then (1,508 values, 195 distinct lines; the first floor and the
> opening already carried their final words, and none of its 87 `voice_relink` entries still fired): each of those lines
> is now written in its final words in `vent_story_v6.py` / `build_vent_maze_v6.py`, and `apply_voice_pass.py`,
> `voice_pass.json` (its guide is `scripts/voice_guide.md`), `wire_death_sounds.py` and `wire_footsteps.py` are in
> `scripts/retired/`. The maze declares each death's sound (`DEATH_SOUNDS`) and the Gut's steps (`GUT_STEPS`) through
> the new `advkit.wiring` (T11, T12). `make.py adventure` writes a byte-identical adventure.json. New advkit modules,
> lifted from the art scripts with every output compared byte for byte: `advkit.edits` (K3: magenta-mask merge,
> alignment, `changed_near`; `merge_bg_edit.py`, `build_hub_screens.py`, `build_hub_cover.py` call it) and
> `advkit.keying` (the soft blue/green-screen key with despill that six art scripts each had a copy of). Still open
> here: K1 (the Harvest's own loudness code, which would change the mastered clips), K4/K5/K7, `build_curator_sheet`'s
> background-distance key and `build_eva_tune`'s despill (each a one-off).
>
> **10 Dec 2026 (round 9 fixes): the seven maze-era views are still the one hand-owned part.** act1_vent_junction ...
> act1_earth_closeup are patched in place by `vent_story_v6.py` and `build_vent_maze_v6.py`; the round 9 panel's
> leftovers there (the stand spot at the gas source, four shadowed lines, the collapsed skeleton's words-picture line,
> "vapor" spelt the American way three times, the win card with no title or voice) are theirs and wait for the
> maze-era rooms to move into a generator of their own (§5.1 `story.py`). The first floor's leftovers from that round
> are fixed in `scripts/first_floor/`. Script inputs the validator listed as unreferenced (the helmet drawings, the
> panel paintings, the grate frame, two audio beds) now live in `source/` folders.

Read-only audit, 2 Dec 2026. Nothing in the repo was edited. Generators were run only on copies under
`scratchpad/purity/` (`the-harvest/` = one full rebuild, `probe/` = an ownership probe, explained in §2).

**Goal (CLAUDE.md, "Next after Blackmarsh"):** everything the player sees is a documented schema feature, one generator
is the source of truth (like `adventures/blackmarsh/scripts/build_adventure.py` on `tools/advkit`), reusable pipeline steps
live in `tools/advkit` with tests, and a builder can rebuild any moment from the docs.

## 0. Where it stands (measured)

| Measure | Value |
| --- | --- |
| `adventure.json` | 2.40 MB, 240 views, 897 objects, 84 items, 36 events, 8 patrols, 11 widgets, 19 combinations, 10 phases |
| Owned by a generator (regenerated on rebuild) | 182 views, 572 objects, 7 items, 9 events, 6 patrols, 1 widget, all meters/cycles/pursuers, `setting.tutorial`/`prologue`, sprite sets `eva*` |
| Hand-owned (no script reproduces it) | **58 views, 325 objects, 77 items, 27 events, 2 patrols, 10 widgets, all 19 combinations, all 10 phases, all win/lose conditions, `killer`, `solution_paths`**, `setting.sounds/wake/clock/room_style/fallbacks/cutscenes.curator_glimpse/dev_skip`, sprite sets `idle, walk, standup, idle_helmet, walk_helmet, rope, talk` |
| Of the hand-owned: the first floor | 12 views, 92 objects (+ 25 objects in the 6 hand-written vent special rooms, which the maze script then patches in place) |
| Of the hand-owned: Acts 2-5 drafts | 40 views, 207 objects (250 KB), ~70 items, 9 widgets, 9 phases, most events; they use unimplemented-era `visual_cue`/`time_after`, 540 of the 591 `response` shorthands |
| Rebuild idempotent? | Yes (rebuild twice on the copy: byte-identical) |
| Drift (committed vs one rebuild) | 10 values, all vents (see §2.1) |
| Scripts in `scripts/` (not `retired/`) | 47 `.py` + 3 data JSON + 3 voice JSON; **none imports `tools/advkit`** (only `make_room_beds.py` imports `tools/sfx.py`) |
| Validator | 0 errors, 1 warning (`dev_skip` present) |

The honest headline: the drift report looks small (10) only because **no script covers the first floor at all**. A
rebuild can't undo a hand edit there because nothing rebuilds it. The real gap is "the first floor, the special vent
rooms, the setting and the later-act drafts are hand-written JSON".

---

## 1. Script inventory and classification

Classes: **(a)** writes/patches adventure.json, **(b)** builds art from raw pictures, **(c)** builds/masters audio,
**(d)** analysis / one-off / data. "→ JSON by hand" marks scripts that print or write numbers a human then copies into
adventure.json (a hidden dependency).

### 1a. Scripts that write adventure.json (run order: `make.py adventure`)

| # | Script | Exactly what it writes | Depends on (must run before it) | What it undoes / overwrites |
| --- | --- | --- | --- | --- |
| 1 | `build_intro_v2.py` (G2 done: now `first_floor/opening.py`, assembled by `build_first_floor.py`) | views `intro_spacewalk`, `intro_panel_closeup`; 12 objects (`sw_*`, `pn_*`); `setting.cutscenes.abduction`; `setting.prologue`, `setting.intro_title=false`, `setting.narration='first_person'`, `setting.tutorial` (style nudge, 10 steps); `setting.intro_scenes` (the narrated lead-in, Dec 19 2026); `metadata.cover`, `metadata.description`, `metadata.difficulty`; `character.sprite_sets.eva/eva_tune/eva_drift`; `flags.sw_panel_open`; **`phases[0].on_enter[0].text`** and `setting.sounds.intro_voice` (if `w01.mp3` exists) | art: `build_eva_v3` (reads `eva_rail_v3.json`, sheet sizes), `build_eva_tune`, `build_intro_v2_sprites`; audio: **mastered clip lengths via ffprobe** (`master_intro_audio.py`, which trims clips) | Any hand edit to those keys, including `metadata.description/difficulty` and the first phase's opening line. **Order bug:** `make.py opening` runs this *before* `master_intro_audio.py`, so a new or re-trimmed take is timed from the stale mastered file until the next run. |
| 2 | `build_vent_maze_v6.py` (+ `vent_story_v6.py`) | deletes and regenerates views `act1_v6_*` (180), objects `v6_*`/`nav_v6_*` (560), `v6_*` patrols/events/widgets/items; **wipes all `meters`, `cycles`, `pursuers`, `setting.actions`** and regenerates them; adds `setting.sounds` keys; patches in place the hand-written special rooms: `act1_vent_junction` (map_xy, objects, hints), `act1_vent_gas_chamber`, `act1_vent_collapsed` (map_xy), `act1_vent_fan_room` and objects `vent_fan` (name, position, size, interactions), `fan_mechanism` (position, size, interactions), `exit_hatch`, navs `nav_act1_vent_entry_to_act1_vent_junction`, `nav_act1_vent_collapsed_to_act1_vent_junction`, `nav_act1_vent_fan_to_act1_vent_gas_chamber`; sets **`setting.max_score`** (sum over the whole file); inserts views after the junction. Side effects (art): mirrored maze frames, `sprites/core_grate*.png`, `maze_back_sealed_*.png` | `vent_maze_v6_grid.json` (from `design_vent_maze_v6.py` + `augment_vent_maze_v6.py`); maze art; first-floor scores (for `max_score`) | the voice pass on vent text, death sounds, Gut footsteps, arrival spots on regenerated exits; any meter/cycle/action that is not the maze's; any hand edit in the six patched special rooms |
| 3 | `tools/arrival-spots.mjs --views act1 --write` | `set_view.at` on every door into a walking view that has none (373 written on a rebuild) | floors (`walk_area`), every script above | nothing (fills only missing; `--overwrite` not used) |
| 4 | `apply_voice_pass.py` | exact-match text replacement (998 old→new lines) in `text/response/description/reason/prompt/*message/ambient_text/messages` across objects, items, events, patrols, pursuers, meters, widgets, combinations, views, phases, `setting.actions`; removes `voice` from changed lines and **re-attaches by file mtime** (`voice_relink`, 56 entries, vs `_recorded_before`); also **writes `voice_pass.json`** | every text generator above; audio files present | maze/intro wording. Skips `phases[0].on_enter[0]` (owned by #1). Latent hazard: output depends on file mtimes, which git does not preserve (0 mismatches today) |
| 5 | `wire_death_sounds.py` | `sound` on every losing `game_over` by title (16 rules), or removes it when the clip is missing | `audio/deaths/*.mp3` existence | maze deaths (rewritten by #2) |
| 6 | `wire_footsteps.py` | `walk_area.footsteps` on the 98 Gut views (zone 2 rows of the grid) | #2 | maze footsteps; uses its own `[x, y]` regex (format differs from the others; harmless at the data level) |

Scripts that **read** adventure.json to build art (a reverse dependency, art ← JSON):
`build_hook_on_rail.py` (reads `morgue_carcass_hook`'s placement), `build_tag_code.py` (reads `lab_terminal_lock`'s
solution).

### 1b. Art from raw pictures

| Script | Output | Notes / hidden JSON coupling |
| --- | --- | --- |
| `build_walk_v3.py` (was `build_walk_v2.py`) | `sprites/source/character_walk.png` | key (`advkit.keying`), cut 6 figures, scale, align, tone-match |
| `clean_player_sprites.py` | `sprites/character_{walk,idle,standup,rope}.png` | hard alpha, halo, specks, one ground row: generic |
| `build_helmet_back.py` | `sprites/source/emergency_helmet_back.png` | |
| `build_helmet_sheets.py` | `character_idle_helmet.png`, `character_walk_helmet.png` | **fakes a wearable**: pastes the helmet on every frame (engine has `wearable` overlays, fixed offset only) |
| `build_talk_sheet.py` | `sprites/character_talk.png` | stand-in mouth shapes, generic |
| `build_player_idle.py <frame>` | `character_idle.png` | by hand (argument) |
| `build_rope_sheet.py` | `sprites/character_rope.png` | by hand, then copy to `source/` (manual step) |
| `build_eva_v3.py` | `intro/sprites/eva_{float,rail,turn,cutscene}_v3.png`, `eva_rail_v3.json` | aligns on a pure-red placeholder bar (generic trick); json read by #1 |
| `build_eva_tune.py` | `intro/sprites/eva_tune.png` | |
| `build_intro_v2_sprites.py` | `eva_drift.png`, `eva_panel_*.png`, `harvester_edge.png`, `panel_door.png` | door cut by difference from the empty painting (= advkit `changed_only`) |
| `build_intro_sprites.py` | `specimen_limp.png`, `pod_float.png` | prints frame sizes → JSON by hand |
| `gut_panel.py` | `intro/backgrounds/intro_panel_gutted.webp` | **repairs a painting in code** (against the owner's "re-prompt, don't repair" rule) |
| `extract_glyphs.py` | `ui/glyph_*.png` | traces the code glyphs from the painting; decoys procedural |
| `build_tag_code.py` | `closeups/tag_code.webp`, `ui/code_reference.webp` | reads the solution from adventure.json; **missing from `make.py` and `scripts/README.md`** |
| `build_breach_panel.py` | `sprites/breach_panel_{green,alarm,override}.png` | prints scale + anchor → JSON by hand; the green state covers painted English (should be a repainted background) |
| `build_vent_open.py` | `sprites/vent_cover_open.png` | prints scale + anchor → JSON by hand |
| `build_glimpse_feed.py` | `closeups/feed_stasis_hold.webp`, `sprites/feed_overlay.png`, `feed_static.png` | **done (Dec 2026)**: the cutscene's `feed` shows the room live; the script is in `scripts/retired/` and the still is deleted |
| `build_hub_screens.py` | `backgrounds/act1_security_hub.webp`, `scripts/hub_screens.json` | the json is **not read by anything**: its boxes were copied into `hub_screen_*` positions by hand, inset 2 px |
| `build_hub_cover.py` | hub painting (cover shut), `sprites/hub_cover_open.png` | mask merge (copy of merge logic) |
| `build_hub_button_glow.py` | `sprites/hub_button_glow{,_closed}.png`, `scripts/hub_button_glow*.json` | **fakes a pulse** with a 4-frame sheet; json copied into `hub_override_lit*` by hand |
| `build_hook_on_rail.py` | `sprites/carcass_hook.png` | **fakes depth**: cuts the rail's painted pixels out of the ring so the rail looks in front (a priority-mask trick) |
| `draw_rigged_line.py <args>` | `grappling_line_rigged.png`, `grappling_line_bounce{,_back}.png` | **fakes a rope**: 16 baked sag frames; `CROSS_PATH` must be copied by hand into `gap_grappling_line`'s `traverse.path` ("keep in step") |
| `build_hunter_drone.py`, `build_curator_sheet.py` | `hunter_drone.png`, `curator.png` | print frame sizes → JSON by hand |
| `build_vent_sprites_v6.py` | maze sheets and icons | prints sizes; the maze build hard-codes them in `SPR` |
| `draw_player_map_v6.py` | `closeups/vent_map_v6.webp` + 4 layers | data-driven, fine |
| `merge_bg_edit.py` (args) | one merged painting | ORB + RANSAC; overlaps advkit `merge_edit` (box only, no alignment) |

### 1c. Audio

| Script | Output | Notes |
| --- | --- | --- |
| `master_intro_audio.py` | every mastered clip (intro, voices -16, deaths -18, menu beds, trims `V2_TRIM`) | its own LUFS `match()` |
| `make_radio_rock.py` | `radio_rock.mp3`, `radio_rock_out.mp3`, `radio_squelch.mp3` | its own `master()`; **bakes a small-speaker filter** into the music |
| `make_placeholder_assets.py` | stand-in music, stings, two icons | its own `write_mp3`/`loopable` (duplicates `tools/sfx.py`) |
| `make_intro_placeholders.py` | opening stand-ins | own synth |
| `make_vent_audio_v6.py` | `audio/vents/*.mp3` | imports `make_placeholder_assets` helpers |
| `make_room_beds.py` | door, alarm, stasis music re-level, two beds | uses `tools/sfx.py`; **missing from `make.py` and `scripts/README.md`** |
| `install_voice_takes.py` | `audio/voice/<name>.mp3` | own `lufs()`; same job as Blackmarsh's `install_voice.py` |
| `tts_intro_lines.py` | the opening's pilot lines | own `master()`; ElevenLabs API |

Four independent loudness implementations in this folder (plus Blackmarsh's fifth).

### 1d. Analysis, one-off, data

`make.py` (orchestrator), `design_vent_maze_v6.py` + `augment_vent_maze_v6.py` (layout search → grid; run once),
`draw_vent_map_v6.py` (designer map), `sim_breath.py` (experiment, done), data: `vent_maze_v6_grid.json`, `voice_pass.json`, `voice_cues_intro.json`,
`voice_cues_upstairs.json`, `hub_screens.json`, `hub_button_glow*.json`; `playthrough/*.cjs` (11 browser suites).

---

## 2. Hand edits no script reproduces

### 2.1 Drift a rebuild would undo (vents; rebuild on a copy vs committed)

```
.items[ventilation_map].examine[0].then[1].text   committed first-person "North at the top: …" → rebuild "The escapee's map, north at the top …"
.items[lung_sac].examine[1].then[1].text          "I squeeze the lung-sac …" → "You squeeze …"
.items[call_stone].examine[0].then[0].text        reworded
.items[hollowed_tag].description                   "My specimen tag …" → "Your specimen tag …"
.items[hollowed_tag].examine[0].then[0].text      "Riddled with …" → "Your specimen tag, riddled …"
.items[claw_ring].examine[0].then[0].text         "wired into a loop" → "bent into a loop"
.objects[nav_v6_9_10_north].interactions[3].then[0].then   3 effects committed, 2 rebuilt
.objects[v6_keth].interactions[0..2].then          2/7/2 effects committed, 1/3/1 rebuilt (the telepathic lines + plain observations)
```
Fix: move these into `vent_story_v6.py` (items, `tele()` lines) or `voice_pass.json`. The `ventilation_map` item is
hand-owned upstairs but its examine text is rewritten by the maze story: an ownership clash to resolve (one owner).

### 2.2 Everything with no generator (found by an ownership probe)

Method: on a copy, a marker key was added to every view, object, item, event, patrol, widget, combination, phase,
condition, setting block and sprite set; the whole `make.py adventure` chain was run; whatever still carried the
marker is owned by no script. Results (full lists in the probe output; the important ones):

- **First floor, 12 views** (`act1_stasis_hold`, `act1_cataloguer_closeup`, `act1_lab_terminal_closeup`,
  `act1_processing_lab`, `act1_containment_corridor`, `act1_morgue`, `act1_feeding_station`, `act1_security_hub`,
  `act1_security_cctv`, `act1_specimen_archive`, `act1_airlock_bay`, `act1_earth_closeup`) and their **92 objects**:
  floors, `walk_area_variants`, `lighting_variants` (the red hunt pulse), `walk_to`, hints, every line, the gap jump,
  the rope traverse (with the copied `CROSS_PATH`), `screen_feed` boxes (copied from `hub_screens.json` + 2 px),
  glow positions (copied from `hub_button_glow*.json`).
- **Vent special rooms**: `act1_ventilation_shaft`, `act1_vent_junction`, `act1_vent_gas_chamber`,
  `act1_vent_fan_room`, `act1_vent_collapsed`, `act1_vent_exit` (25 objects): hand-written, then patched in place by
  the maze story (hybrid ownership; the worst kind).
- **Events (27)**: `curator_glimpse` (timed `delay_then` chain with `conditional_effect view_is` guards),
  `curator_in_hold`, `alarm_vent_opens`, `alarm_*` (5), `breach_panel_red/override`, the four atmosphere events
  (`pod_fluid_drains`, `distant_curator_patrol`, `specimen_stirs`, `ship_pulse`), plus the Act 2-5 ones.
- **Patrols**: `hunter_patrol`, `alarm_corridor_drone`.
- **Widgets**: `lab_terminal_lock` (+ 9 Act 2-5 widgets).
- **Items**: all 77 non-maze items (incl. 16 Act 1 items, ~60 Act 2-5 items, the removed tendril).
- **All 19 combinations, 10 phases** (incl. `phases[0].on_enter`, whose first text #1 overwrites), win/lose
  conditions, `killer`, `solution_paths`.
- **Setting**: `sounds`, `wake` (timings tuned by hand against the cutscene's timeline in #1: a cross-file
  dependency), `clock`, `room_style`, `fallbacks`, `cutscenes.curator_glimpse`, `dev_skip` (6), `music`,
  `ambient_audio`, `ambient_text`, `initial_view`, `intro_text`.
- **Character**: sprite sets `idle, walk, standup, idle_helmet, walk_helmet, rope, talk`, shadow, `walk_speed`,
  `walk_in`, `draw_order`, footsteps.
- **Metadata**: the card's stats (`made_stats`, counted by hand), credits.
- **One orphan object**: `neural_tendril_sample` (in no view; the tendril was removed but its object and item stay).

### 2.3 Dead or undocumented content in the shipped file

- `room_animation` on 9 first-floor rooms: typed in `types.ts`, **rendered nowhere**, undocumented.
- `pass_through` (10 sprites): rendered by `GameView`, **undocumented** in ADVENTURE_SCHEMA.
- `act_title` (10, later-act phases), `point_of_no_return` (phases), `metadata.patterns_used`: undocumented, unread.
- Acts 2-5: 40 views / 207 objects / ~60 items / 9 widgets / 9 phases / `killer` / `solution_paths`, unplayable,
  carrying 540 `response` shorthands, `visual_cue` and `time_after` events. They inflate the file by about 10%
  and confuse anyone learning from it.

---

## 3. Visible effects that rely on a scripted trick, a workaround, or a hand-copied number

| # | What the player sees | How it is done today | Why it isn't "pure engine" |
| --- | --- | --- | --- |
| T1 | The opening's timing (radio exchange, P4 → C2, the star count) and the sighting's beats (1.3/2.2/2.9/4.6 s) | `delay_then` seconds computed from **ffprobe'd clip lengths** (`later()`, `LEN`) and hand-tuned delays | a builder can't derive them; every re-recording forces a re-time (the "9.17 s instead of 7.19" note) |
| T2 (done, E5) | The armed override pulses red | 2 baked 4-frame halo sheets + json position copied by hand | a pulse is a rendering property, not art |
| T3 (done, E6) | The grappling line sags and bounces as he climbs | 16 baked frames + `CROSS_PATH` copied into `traverse.path` | the engine already draws sagging lines (`tether`, cutscene `rope`) |
| T4 (done, E7) | The carcass hook hangs behind the rail | pixels of the rail cut out of the hook sprite (re-run when the hook moves) | a priority/foreground mask; Tilly (`pouf_rim_front.png`) and Blackmarsh (`S.behind`) repeat the same trick |
| T5 (done, E8) | The helmet on his head while he walks and idles | 2 duplicated sheets with the helmet pasted per frame; `set_character` swaps to `idle_helmet`; `walk: walk_helmet` | the engine's `wearable` overlay exists but can't follow the head per frame |
| T6 | The Curator on the CCTV feed (cutscene) | a baked green-graded still + overlay and static sprites + a CSS filter string copied from the cctv look | `view.cctv` / `screen_feed` already render a room live with a filter |
| T7 (done for the cut-outs, Dec 12 2026) | Sprites cut from paintings (breach panels, open vent, hub cover, glow, door, hook) placed exactly | the art scripts write a sidecar next to each cut-out (`vent_cover_open.json`, `hub_cover_open.json`, `okafor_eyes_closed.json`, `override_glyph.json`, `hub_override_cap.json`, `grappling_line.json`, `black_cat_run.json`) and the first floor reads it with `_kit.sidecar()`; the scale is the shared `PAINTED`. Left: the three hub screens' feed boxes are tuned by hand inside `hub_screens.json`'s frames, and `sidecar()` lives in `_kit.py`, not advkit (E4 would make both engine work) | coordinate conversion a builder would have to redo by hand (rule 9) |
| T8 (first floor done) | Frame sizes for ~10 sheets | printed, copied by hand (`SPR` in the maze build; first-floor objects). Dec 2026: every first-floor sheet uses `advkit.adventure.sprite_file` (reads the PNG, width // columns, height // rows; 29 calls, the rebuilt adventure.json byte-identical); the maze build's `SPR` is left | same |
| T9 | Arrival spots by the right door (373 values) | precomputed by `tools/arrival-spots.mjs` | the tool bundles the engine's own walk code; it could be the engine default |
| T10 | Score "of 123" | summed by `build_vent_maze_v6.py` | derivable at load |
| T11 (done, G4) | Each death's own sound | applied after the fact by title match, only if the clip exists | belongs at the death; "pending recording" needs a declared notion |
| T12 (done, G5) | Soft steps in the Gut | post-pass by grid row | a per-zone declaration in the maze generator |
| T13 (done, G3) | First-person lines | 998-line exact-match search-and-replace after generation; voice relinked by file mtime | the words should be in the source; voices by a text→clip index (Blackmarsh's `voices.json`) |
| T14 | The pilot drawn the same size in the cutscene as in play | `PANEL_SCALE` computed by a copy of the engine's depth formula | the cutscene could ask for "the player as he is" |
| T15 | The helmet radio sounds like a tiny speaker | filter baked into the music file | the engine has radio/comms filters for voices only |
| T16 | Delayed beats that only happen if he's still in the room | each `delay_then` wraps a `conditional_effect view_is` | boilerplate a builder must know to write |

Feature coverage check (every field FEATURES.md names, against ADVENTURE_SCHEMA.md): all documented
(`enter_camera`, `camera_drift`, `depth_scale.far_at`, `tether`, `lock_input`, tutorial `nudge`, `mouth`, `lip_sync`,
`enter_fade`, cutscene `stars_out`/`backdrop`/`rope`/`title_card`/`black`, `wake.stand_from/stand_by`, `walk_in`,
`traverse`/`anchor: top`, `walk_area_variants`, `lighting_variants`, `screen_feed`, `cctv.camera_flag`, `warn_cue`,
`warn_voice`, `nearby_voice`, `hiding_spot`, `telepathic`, `journal`, `play_animation`, `camera_zoom`, `reference`,
`fallbacks`, `dev_skip`) **except `pass_through`**. Every effect and condition type in the file is documented. The
engine has no Harvest-specific code paths (`standup`/`idle` naming is a documented convention).

---

## 4. Recommendations (each: engine feature, advkit helper, or generator declaration)

Effort: S ≈ half a day, M ≈ 1-3 days, L ≈ a week (agent-days, including tests and docs).

### 4.1 Engine features (schema first: ADVENTURE_SCHEMA → types.ts → engine → tests → validator)

**E1. Sequence after a voice line ends (M).** Fixes T1, T16 partly.
`delay_then` gains `after: "voice"`: the delay counts from the moment the most recent message's voice (or its reading
time, if unvoiced) finishes, instead of from now. `message` gains `then: [...]`, effects run when that line has been
heard. Snapshots keep pending sequences; Undo cancels them. With it, the opening's radio exchange is written as a
chain of lines ("R1, then P0, then R2 …") with only the artistic pauses as numbers, and re-recording a line never
re-times anything. Validator: warns on a `delay_then` whose seconds equal a clip length (a hint to use `after`).

**E2. Arrival spots by default (M).** Fixes T9. If a `set_view` into a walking view has no `at`, the engine finds the
target view's exit that leads back and stands him at its stand point, facing in (the algorithm in
`tools/arrival-spots.mjs`, which already bundles `walkable.ts`, moves into the engine). `at` still overrides. The tool
stays as `--check` (prints where he'd land) for the editor.

**E3. `max_score` by default (S).** Fixes T10. Omitted `max_score` = the sum of distinct `add_score` ids (each id
counted once at its highest points). The validator warns if a declared value differs from the computed one.

**E4. Place sprites in painting pixels (S-M).** Fixes T7. Object `sprite.painted`: `{ "anchor": [px, py], "scale":
"painting" }`, where the anchor is in the view background's own pixels and `"painting"` means `960 / background
width` (so a piece cut from the painting lines up exactly at any background resolution). The engine converts to the
960x720 `position` and `scale`. The validator checks the anchor is inside the image. Retires every "print scale and
anchor" line.

**E5. Sprite glow (S).** Fixes T2. `sprite.glow`: `{ "color": [r,g,b], "radius": 18, "period": 1.0, "brightness":
1.35, "when": [conditions]? }`, a CSS drop-shadow and brightness that swell and fade on a period. Replaces
`hub_button_glow*.png`, its json and the hidden/shown glow objects (the button itself glows when armed).

**E6. Lines and ropes as objects (M).** Fixes T3. Object `line`: `{ "from": [x,y], "to": [x,y], "sag": 40, "color",
"width", "texture"?: "sprites/strap_tile.png", "bounce"?: true }` drawn by the existing `TetherLine` renderer (a tiled
texture keeps the VGA strap look). `traverse.along: "<line object id>"` takes its route from the curve (with
`anchor: "top"` the hands follow it), and while he is on it the line dips under him. Replaces
`draw_rigged_line.py`'s 16 frames and the copied `CROSS_PATH`.

**E7. Foreground masks: scenery that stands in front (M).** Fixes T4 (and Tilly's pouf rim, Blackmarsh's gate). View
`foreground`: `[{ "polygon": [[x,y],…], "baseline": y? }]`. The background's own pixels inside each polygon are redrawn
over sprites and the character (or only over those whose feet are above `baseline`, the classic Sierra priority
band). No cut art, no re-run when a sprite moves. Editor: draw polygons on the Floor tab. Validator: polygon in
bounds.

**E8. Wearables that follow the body (M, the largest art saving).** Fixes T5. Sprite sets gain `anchors`, one point
per column and row like `mouth.points`: `"anchors": { "head": [[x,y], …] }`. A `wearable` gains `"anchor": "head"`,
`"width_of"`, and `"file_back"` for rows facing away. Equipped, the overlay is drawn at the anchor of the current
frame. The helmet becomes `equip_item` plus one picture. `idle_helmet`, `walk_helmet`, `build_helmet_sheets.py` and
the `set_character` swaps go. advkit `S.head_points(sheet, cols, rows)` (K9) measures the anchors.

**E9. Live feeds in cutscenes, engine-drawn feed look (M).** Fixes T6. Cutscene scene `feed`: `{ "view": "<id>",
"focus"?, "zoom"?, "filter"?: "green"|"<css>", "overlay"?: "scanlines"|"<file>", "static"?: { "in": 0.9, "out": 0.3
} }` draws the room live through `CctvFeed`'s `FeedPicture` (painting plus its visible sprites), and the scene's
sprites go on top with the feed's filter. Built-in `scanlines` and `static` mean `view.cctv` and `screen_feed` need
no art either. Retires `build_glimpse_feed.py` and the copied filter string.

**E10. `delay_then.in_view: true` (S).** Fixes T16. The delayed effects run only if he is still in the view where
the delay started. This replaces the `conditional_effect view_is` wrapper, used 4 times in `curator_glimpse` alone.

**E11. Filters on music and ambience (S).** Fixes T15. A music or `ambient_audio` entry may be `{ "file", "filter":
"radio"|"comms", "static"? }`, the same Web Audio chains as the voice styles. The radio song keeps a clean source.

**E12. Pending assets (S).** Fixes T11's existence checks. `setting.pending` lists globs (for example
`"audio/deaths/*"`). A referenced file under them that doesn't exist yet is reported by the validator as
"pending (n)" instead of an error. At runtime a missing `game_over.sound` falls back to `sounds.death`, and a missing
`voice` plays the line as text. Generators then declare the final sound at every death and line, with no
`os.path.exists` branches.

**E13. Cutscene sprites as the player (S).** Fixes T14. A cutscene sprite with `"as_player": true` takes the player's
position, `depth_scale` size and facing where play left off. `PANEL_SCALE` and `depth_at()` leave
`build_intro_v2.py`.

**E14. Docs and dead fields (S).** Document `pass_through` (Object Sprites). Implement `room_animation` (document it)
or remove it from `types.ts` and the 9 rooms. Drop `act_title`, `point_of_no_return` and `patterns_used`, or
document them. The validator warns on unknown keys (a schema key list, so new hand edits can't add silent fields).

### 4.2 advkit helpers (`tools/advkit`, each with tests in `tools/advkit/tests`)

| Id | Helper | Signature | Replaces |
| --- | --- | --- | --- |
| K1 | `advkit.audio` (M) | `lufs(path) -> float`; `master(src, dst, lufs, peak=-1.0, trim_silence=False, trim_to=None, fade_out=None, filter=None) -> float`; `make_loop(samples, crossfade_s) -> ndarray`; `master_tree(pairs: list[(src_glob, dst_dir, lufs)], originals="source/")` | `master_intro_audio.match`, `make_radio_rock.master`, `tts_intro_lines.master`, `install_voice_takes.lufs`, Blackmarsh's `install_voice.lufs`, `make_placeholder_assets.write_mp3/loopable` |
| K2 | `advkit.voice` (M) | `install_takes(takes: dict[str, str], voice_dir="audio/voice", lufs=-16, backup=None, filter=None)`; `index(voice_dir) -> dict[text, clip]` (writes/reads `voices.json`); `tts(lines: dict[id, text], voice_id, cues: dict, model="eleven_v4", out_dir)` | `install_voice_takes.py`, `tts_intro_lines.py`, the mtime-based `voice_relink` |
| K3 (done: `advkit.edits`) | `S.merge_edit_aligned` (S-M) | `merge_edit_aligned(original, edit, mask, feather=24, align=True) -> rgb`; `magenta_mask(path) -> bool[h,w]`; `boxes(mask) -> list[(x0,y0,x1,y1)]` | `merge_bg_edit.py`, the copies in `build_hub_screens.py` and `build_hub_cover.py` |
| K4 | `S.clean` (S) | `clean(frame, hard_alpha=True, halo=True, min_speck=40) -> rgba`; `S.ground(cells, row)` | `clean_player_sprites.py`'s logic (the script keeps only its file list) |
| K5 | `S.marker_anchor` (S) | `marker_anchor(rgb, color=(255,0,0), tol=60) -> (x, y)`; `remove_marker(rgba, color)` | `build_eva_v3.py`'s red-bar alignment |
| K6 | `S.to_scene` (S) | `to_scene(box_px, image_size) -> {"position", "size"}` (960x720) | hand conversion of `hub_screens.json` (until E4) |
| K7 (done: `advkit.sprites.save_sheet` + `advkit.adventure.sheet`) | sprite sidecars (S) | `S.save(img, path, meta: dict)` also writes `path + ".json"` (frame size, columns, rows, anchor, scale); `adventure.sprite_from(path, **overrides) -> dict` reads it | every "print the frame size" line (T8) |
| K8 | `adventure.to_source` (M) | `to_source(node, kind="object") -> str`: JSON → advkit calls (`obj(...)`, `I(...)`, `M(...)`, `DLG(...)`), unknown fields as keywords; round-trip tested (`eval(to_source(x)) == x`) | the means of migrating 92 + 25 hand-written objects (and any builder's hand JSON) into a generator |
| K9 | `S.head_points` / `S.talk_frames` (S) | `head_points(sheet, cols, rows, frac=0.2) -> list[list[[x,y]]]`; `talk_frames(rest_frame, mouth_box, drops=(0,2,4,5)) -> list[rgba]` | `build_helmet_sheets.py` head finding (feeds E8), `build_talk_sheet.py` |
| K10 | `adventure.stats` (S) | `stats(adventure, views=("act1", "intro"), voice_root=".") -> dict` (hand-built vs generated screens, paintings, voiced/total lines, deaths, items, points) | hand-counted `metadata.made_stats` |

### 4.3 Generator declarations (in the new `build_adventure.py`)

| Id | Declaration | Effort |
| --- | --- | --- |
| G1 | **The first floor in code**: each room a module of `obj()`/`I()`/`M(voice=)` calls, plus `hunt.py` (hunter patrol, alarm events, `lighting_variants`, the sighting), items, combinations, the keypad widget, phases. Migrated with K8 and the golden check (§5) | L |
| G2 (done) | **The opening**: `build_intro_v2.py` becomes `opening.py`, which also owns `setting.wake` (derived from the cutscene's end) and the first phase's opening line, ending the overwrite of hand-owned keys. Run the audio mastering first. Done Dec 5 2026: `scripts/first_floor/opening.py`, assembled by `build_first_floor.py` (never reads adventure.json; `metadata.description/difficulty` hand-owned, `metadata.lint.characters` moved to `game.py`; the panel's `later(1.2)` is a `sequence` beat; `make.py adventure` = first floor then maze, `--check` covers the opening) | S |
| G3 (done) | **The words in the source**: apply `voice_pass.json` once to the generator's source text (vent story, first floor), then retire `apply_voice_pass.py`. Voices come from K2's `voices.json` (text → clip), as in Blackmarsh | M |
| G4 (done) | **Death sounds at the death**: `DIE(title, reason, sound="audio/deaths/gas.mp3")`, with E12 `pending` for unrecorded clips. Retires `wire_death_sounds.py` | S |
| G5 (done) | **Gut footsteps per zone**: in the maze view builder (`walk_area.footsteps` when `zone == 2`). Retires `wire_footsteps.py` | S |
| G6 (done but the hub screens, Dec 12 2026) | **Painted-piece positions from sidecars**: `hub_screen_*` from `hub_screens.json`, glow and cut sprites from K7 sidecars (or E4) | S |
| G7 | **The 10 vent drift values into `vent_story_v6.py`**, and one owner for `ventilation_map` | S |
| G8 | **Acts 2-5 out of the shipped file**: `drafts/acts2-5.json` (or a `later_acts.py` that writes only to drafts). Also remove the tendril object and item, or gate them. This shrinks the file about 10% and removes most `response` shorthands and old-style events | S-M |
| G9 | `max_score`, arrival spots: computed in the generator (call the tool) until E2/E3 land | S |
| G10 | `make.py prove`: add the first-floor milestones (`--dev-skip 3/4/5`); `make.py art/audio`: add `build_tag_code.py` and `make_room_beds.py`; README rows for both | S |
| G11 | ~~`build_walkthrough_images.py` reads the v6 grid~~ done Dec 7 2026: the stale v3 walkthrough, its images and the script are deleted | - |
| G12 | `gut_panel.py` → a mask edit request (owner) + K3 merge; `build_breach_panel` green state → a repainted background | S (+ owner art) |

---

## 5. Proposed structure and safe migration

### 5.1 Target layout

```
adventures/the-harvest/scripts/
  build_adventure.py          # the ONLY writer of adventure.json: assembles modules, runs derived passes, write_json()
  harvest/
    common.py                # advkit imports + Harvest helpers (radio(), tele(), later(), DIE with sound, hide-spot pattern)
    setting.py               # metadata (stats via K10), setting (sounds, clock, fallbacks, room_style, dev_skip), character + sprite sets
    opening.py               # from build_intro_v2.py: intro views/objects, abduction cutscene, prologue, tutorial, wake, phase 0 line
    first_floor/
      stasis_hold.py  cataloguer.py  lab.py  corridor.py  security_hub.py  feeding_station.py
      morgue.py  archive.py  airlock.py
      hunt.py                # hunter_patrol, alarm_corridor_drone, alarm_* events, the sighting, lighting_variants
      items.py               # first-floor items + combinations + lab_terminal_lock widget
    vents/
      grid.py                # loads vent_maze_v6_grid.json (layout scripts stay as one-time tools)
      maze.py                # from build_vent_maze_v6.py: cells, cycles, meters, wardens, surge, pursuer (no in-place patching)
      story.py               # from vent_story_v6.py: people, the Audience, items, events, maze map
      special_rooms.py       # shaft, junction, gas chamber, collapsed, fan room/Purge Heart, exit: declared whole, not patched
    sound.py                 # Cues table (advkit.adventure.Cues), footsteps per zone, death sounds (until G4 inlines them)
    later_acts.py            # writes drafts/acts2-5.json only
  art/  audio/               # the (b)/(c) scripts, thinned to advkit calls; make.py runs them
  make.py                    # art → audio → adventure → check → golden → prove → play
```

Rules: modules return lists of dicts and never read adventure.json. One assembly order: setting → opening → first
floor → vents → sound → derived (`max_score`, arrival spots until E2/E3) → `write_json` (advkit canonical format).
`patch()` only inside a module, never across them.

### 5.2 Migration without breaking anything (strangler pattern)

1. **Freeze a golden file.** `make.py golden` builds into a temp copy and compares it as data (make.py's `_paths`,
   1 == 1.0) with the committed `adventure.json`. It fails on any difference except an allow-list file. Run it after
   every step.
2. **Scaffold first, move second.** `build_adventure.py` v0 loads hand-owned slices from `scripts/frozen/*.json`.
   These are exact extracts of today's file, by id: first floor, special rooms, setting, later acts. It then calls
   the existing intro and maze code as functions and runs the passes in today's order. The golden diff must be zero.
   From then on, `adventure.json` is only written by this script.
3. **Move one slice at a time** from `frozen/` to Python with K8 (`to_source`), then tidy by hand. After each room:
   golden (zero diff), the validator, `make.py idempotence`.
4. **Fold the passes in.** Put the voice pass texts into the source (G3), death sounds at deaths (G4), footsteps per
   zone (G5). Each step's golden diff must be zero. Then delete the pass scripts.
5. **Swap tricks for engine features** (E1-E13), one per PR. This is the only stage where the golden file changes on
   purpose. Each PR updates the golden with a reviewed diff and runs:
   - the engine unit tests (`npm test`);
   - the affected browser suites (`intro`, `rope`, `features`, `patrol`, `alarm`; `run-all` before merging);
   - the soft-lock milestones: maze zones plus first-floor dev skips 3-5 (G10);
   - before/after screenshots of the moment (`preview-hotspots`, Playwright shots), so a builder-visible change
     looks the same.
6. **Docs last per feature:** ADVENTURE_SCHEMA, FEATURES.md (the "Built by" column becomes a module path),
   `scripts/README.md`, and the agent guide's lessons.

---

## 6. Order, effort, summary

| Order | Item | Kind | Effort |
| --- | --- | --- | --- |
| 1 | G7 drift into vent story; G10 milestones and missing scripts in make.py; `make.py golden` | generator | S |
| 2 | Scaffold `build_adventure.py` on frozen slices (golden = 0); G2 opening module (fixes the master-before-build order bug) | generator | M |
| 3 | G8 Acts 2-5 out, tendril gone; E14 docs/dead fields | generator + engine docs | S-M |
| 4 | K8 `to_source`, then G1 first floor room by room | advkit + generator | M + L |
| 5 | K1 audio, K2 voice; G3 voice pass into source; G4, G5 | advkit + generator | M + M + S |
| 6 | E3 max_score, E2 arrival spots, E10 `in_view`, E12 pending | engine | S + M + S + S |
| 7 | E1 sequence after voice (re-express the opening and the sighting without measured lengths) | engine | M |
| 8 | E4 painted-pixel placement + K7 sidecars + K6; G6 | engine + advkit | S-M |
| 9 | E5 glow, E6 lines/ropes, E7 foreground masks, E9 live cutscene feeds | engine | S + M + M + M |
| 10 | E8 wearables + K9; retire helmet sheets | engine + advkit | M |
| 11 | K3, K4, K5 art helpers; thin the art scripts; G11, G12, E11, E13, K10 | advkit + misc | about 3 days |

**Total: about 40 agent-days.** Engine is about 17 (E1-E14), advkit about 10 (K1-K10), the generator and migration
about 14 (G1-G12). That's roughly 8 calendar weeks at the current pace, with the browser suites and milestones as the
gate at every step. Owner input is needed only for G12, two repainted backgrounds.

Done means:
- `make.py adventure` is one script.
- `scripts/` has no patch passes.
- No number is copied by hand from a script's output.
- Every row of FEATURES.md names a schema field and a generator module.
- The validator knows every key in the file.
