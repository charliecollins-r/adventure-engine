# The Harvest: how the first 20 minutes are built

A learner's map. Each row is something you see or hear in the opening and on the first floor (the upper deck, before
the vent), with the id to search for in `adventure.json`, the section of [`docs/ADVENTURE_SCHEMA.md`](../../docs/ADVENTURE_SCHEMA.md)
that explains the field, and the script that writes it, if any. Where the script column names `first_floor/<module>.py`, the entry is
declared in `scripts/first_floor/<room>.py` (the game-wide `setting`, character, flags and phases in
`scripts/first_floor/game.py`; search there or in adventure.json for the id) and written by
`scripts/build_first_floor.py`; edit it there, never in adventure.json. Every id here was checked against `adventure.json`.

How to look one up: open the game with `?dev` (the framed layout with the dev panel: jump to any view, see every
hotspot), then search `adventure.json` for the id. Scripts are in `scripts/` (what each reads and writes:
[`scripts/README.md`](scripts/README.md)).

## 1. The opening (about two minutes, playable)

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| The game starts playable in space, no menu cinematic; **Skip intro** in the corner | `setting.prologue` (`{"view": "intro_spacewalk"}`) | Cutscenes and a playable prologue → A playable prologue | `first_floor/opening.py` |
| Black, then a 12 s fade up close on his helmet, easing out to the whole picture | view `intro_spacewalk` → `enter_camera` (`focus`, `zoom`, `seconds`, `fade_in`, `hold`) | Setting & Views → Views (`enter_camera`) | `first_floor/opening.py` |
| The picture never sits quite still | view `intro_spacewalk` → `camera_drift` | Setting & Views → Views (`camera_drift`) | `first_floor/opening.py` |
| He floats anywhere and shrinks toward the satellite (depth along a line, not up the screen) | view `intro_spacewalk` → `walk_area.depth_scale` (`far_at`/`near_at`), `walk_area.motion` | Walkable Areas | `first_floor/opening.py` |
| A safety tether from LUMEN-7 to his belt | view `intro_spacewalk` → `character.tether`; sprite `tether` on `pn_pilot_open` | Character Sprite | `first_floor/opening.py` |
| Relay Control on the radio (filtered), him answering on his helmet mic | view `intro_spacewalk` → `on_enter` messages with `style: "radio"` / `"comms"`; objects `sw_lumen_body`, `pn_boards` | Effects → Effect Types (`message`) | `first_floor/opening.py` |
| Clicks wait until the briefing is heard | `lock_input: true` on those messages (e.g. in `pn_boards`) | Effects → Effect Types (`message`) | `first_floor/opening.py` |
| The right-click badge teaching the verbs (no tip boxes) | `setting.tutorial.style: "nudge"` | Setting & Views (`tutorial`, `verb_nudge`) | `first_floor/opening.py` |
| His mouth moves while he talks | sprite sets `eva`, `eva_drift`, `eva_tune` → `mouth`; objects `pn_pilot_open`, `pn_pilot_turn` → `sprite.mouth` | Character Sprite (`mouth`, `lip_sync`) | `first_floor/opening.py` (points in `MOUTH_*`) |
| Hand on LUMEN-7 opens the panel; the boards are gone | view `intro_panel_closeup`, objects `pn_door_swing`, `pn_boards` | Objects, Object Sprites | `first_floor/opening.py`; art `build_intro_v2_sprites.py`, `gut_panel.py` |
| The stars go out, the harvester, the beam, the pods (full-screen cutscene) | `play_cutscene` in `pn_boards` → `setting.cutscenes.abduction` (with `wake: true`) | Cutscenes and a playable prologue | `first_floor/opening.py`; sound `make_radio_rock.py`, `make_intro_placeholders.py` |
| Eyes open with a blink in the Stasis Hold, the wake line, he stands | `setting.wake` (`hold_seconds`, `fade_seconds`, `blink`, `stand_from`, `stand_by`), sprite set `standup` | Setting & Views (`wake`) | `first_floor/opening.py` |

## 2. The Stasis Hold

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| Click to walk; he shrinks up the walkway | view `act1_stasis_hold` → `walk_area` with `depth_scale` (`far_y`/`near_y`) | Walkable Areas | `first_floor/stasis_hold.py` (check with `tools/preview-hotspots.mjs --clean --ghosts`) |
| He shrinks with distance in every walking room (the hold, hub, feeding station, morgue, archive, shaft) | each view's `walk_area.depth_scale` (`far_y`, `far`, `near_y`, `near`); the morgue's hook poses scale with it (`HOOK_K`) | Walkable Areas (`depth_scale`) | each room's module in `first_floor/` |
| Pieces cut from a painting sit exactly where they were cut (the open vent, Okafor's closed eyes) | `position` and `scale` read from the art script's sidecar (`scripts/vent_cover_open.json`, `scripts/okafor_eyes_closed.json`) | Object Sprites | `build_vent_open.py`, `build_okafor_eyes.py` write the sidecars; `first_floor/_kit.py` `sidecar()` reads them |
| He steps into the fluid to take the tag | object `specimen_tag_hook` → `walk_to` | Walkable Areas | `first_floor/stasis_hold.py` |
| Hand on the gap: he crouches, leaps and falls (a Sierra death with Undo) | object `platform_gap` → `sequence`: the line with a `traverse` in sprite set `crouch`, whose `then` starts the leap `traverse` (set `leap`, `anchor: "top"`), whose `then` starts the fall (set `fall`, `hide_at_end`), whose `then` plays the thud and the `game_over` | Effects → Effect Types (`sequence`, `traverse`), Character Sprite (sprite sets), Win & Lose Conditions | `first_floor/stasis_hold.py`; sheets `build_pilot_poses.py` |
| Strap + hook = grappling line (items combined in the tray) | `combinations[]`: `restraint_strap` + `carcass_hook` → `grappling_line` (`consumes: true`); straps are `restraint_straps` (lab), hook `morgue_carcass_hook` | Combinations, Item Consumption | `first_floor/shared.py` (the combination); straps `first_floor/processing_lab.py`, hook `first_floor/morgue.py` |
| He climbs across hand over hand, the line sinking under him | object `gap_grappling_line` with a `line` (the engine draws the rope; its sprite is only the knot and the hook) → `traverse` with `along: "gap_grappling_line"`, `grip`, `get_on`/`get_off` (sprite set `rope`, `anchor: "top"`); the same effect brings him back | Objects (`line`), Effects (`traverse`), Character Sprite | `first_floor/stasis_hold.py`; line ends and the line's numbers `draw_line_ends.py` (→ `grappling_line.json`), rope sheet `build_rope_sheet.py` |
| A second floor on the far ledge | view `act1_stasis_hold` → `walk_area_variants` (`when` flag `on_far_ledge`) | Walkable Areas (`walk_area_variants`) | `first_floor/stasis_hold.py` |
| The cataloguer's close-up shows the glyph code | view `act1_cataloguer_closeup`, object `specimen_data_plates` (sets `lab_code_known`) | Setting & Views (sub-views, `back_label`) | `first_floor/stasis_hold.py`; keypad glyphs traced by `extract_glyphs.py` |

## 3. The corridor, the lab and the keypad

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| He walks in a few steps through each door | `character.walk_in: true`; arrival spots `set_view.at` | Character Sprite (`walk_in`), Walkable Areas | `tools/arrival-spots.mjs` fills `at` |
| The corridor's alien status panel changes with the story | objects `breach_panel_green`, `breach_panel_alarm`, `breach_panel_override`; events `breach_panel_red`, `breach_panel_override` | Events, Objects | `first_floor/containment_corridor.py` (the objects), `first_floor/shared.py` (the events); art `build_breach_panel.py` |
| The glyph keypad on the lab terminal | object `lab_terminal_keypad` → `open_widget` → `puzzle_widgets` `lab_terminal_lock` (`on_solve`, `on_fail`, `max_attempts`, `on_max_fail`) | Puzzle Widgets → Overlay Widgets → `keypad` config | `first_floor/shared.py`; keys `extract_glyphs.py` |
| Brute force summons a drone | `on_max_fail` of `lab_terminal_lock`, object `lab_hunter_drone` | Pattern: noise, guards and hiding | `first_floor/shared.py`; art `build_hunter_drone.py` |
| Unlocked, the terminal shows the red symbol, pulsing, the same one stamped on the Security Hub's override cap | object `lab_override_glyph` (`visible_when` `terminal_unlocked`, `sprite.glow`); hub props `hub_override_mark_shut`, `hub_override_mark` (`layer: "front"`) | Object Sprites (`glow`), Objects (`visible_when`, `layer`) | `first_floor/processing_lab.py`, `first_floor/security_hub.py`; glyphs `build_override_glyph.py` (→ `override_glyph.json`) |
| Taking the scalpel leaves a gap in the instrument tray | object `instrument_rack` sprite, two frames, `frame_when` `surgical_probe_taken` | Object Sprites (`frame_when`) | `first_floor/processing_lab.py`; frames and edge clean-up `defringe_props.py` (originals in `sprites/source/`) |

## 4. The Security Hub: the sighting, the monitors, the hunt

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| On the first visit he turns, the monitors wake, the camera pushes in | event `curator_glimpse` (`set_flag curator_glimpsed`, then a `sequence` with `in_view`: `set_character facing`, `camera_zoom`, `play_cutscene`) | Events; Effects → Effect Types (`sequence`, `camera_zoom`) | `first_floor/shared.py` |
| Back from the feeds, Relay Control breaks through, still counting stars, one short | event `relay_payoff` (`sequence`: the squelch, a `radio` line, his reply) | Events; Effects → Effect Types (`message` `style`) | `first_floor/shared.py` |
| The CCTV cutscene of the Curator at his empty pod | `setting.cutscenes.curator_glimpse` (played by the same event) | Cutscenes and a playable prologue | `first_floor/game.py`: the scene's `feed` shows `act1_stasis_hold` live through the CCTV look (no baked still), the Curator sprite walks over it in the same grade; Curator `build_curator_sheet.py` |
| The three wall screens show their rooms live | objects `hub_screen_right`, `hub_screen_center`, `hub_screen_middle` → `screen_feed` (`view`, `focus`, `radius`, `filter`, `when`) | Security feeds (view.cctv) → `object.screen_feed` | `first_floor/security_hub.py`; glass boxes `build_hub_screens.py` (`hub_screens.json`) |
| Hand on the console opens three live cameras with the drone crossing | view `act1_security_cctv` → `cctv` (`cameras`, `overlay`, `static`, `camera_flag`) | Security feeds (view.cctv) | `first_floor/security_hub.py` |
| Every upstairs room pulses red while the hunt is on | `lighting_variants` on the first-floor views (`when` `curator_glimpsed` and not overridden; the override's strobe after) | Setting & Views → Views (`lighting_variants`) | `first_floor/_kit.py` (`deck_lighting`, `HUNT_PULSE`), used by every room module |
| A drone sweeps four rooms every 45 s; a warning, the picture jiggles red, then it catches you | `patrols[]` `hunter_patrol` (`period`, `first_after`, `warn_seconds`, `warn_cue`, `stops[].views`, `safe_when`, `warn_voice`) | Patrols and the game clock | `first_floor/shared.py` |
| Hide in your old pod or behind the archive benches | objects `broken_pod`, `archive_benches` (`hiding_spot`, `start_hiding`, `patrol_near`) | Objects (`hiding_spot`); Pattern: noise, guards and hiding | `first_floor/stasis_hold.py` (the pod), `first_floor/specimen_archive.py` (the benches) |
| The armed override glows; the cover flips up, then the button | object `hub_override_lit`: the cover cap as a sprite (`frame_when` `hub_cover_open`) with `glow` while `terminal_unlocked` and not `security_locks_overridden`; `hub_cover_open`, `hub_override_button` | Object Sprites (`glow`, `frame_when`) | `first_floor/security_hub.py`; art `build_hub_cover.py`, `build_hub_override_cap.py` (→ `hub_override_cap.json`) |
| No clock on screen: the drone runs on a hidden game clock | `setting.clock` with `show: false` | Patrols and the game clock | `first_floor/game.py` |

## 5. The Feeding Station and the morgue

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| The Keth-Vari speaks into his head (violet, doubled voice, no mouth) | object `caged_prisoner` → messages with `style: "telepathic"` | Effects → Effect Types (`message` `style`) | `first_floor/feeding_station.py` (its farewell in the Airlock Bay: `maze/airlock.py`) |
| Its branching conversation | object `caged_prisoner` → `show_dialogue` (choices with `when`) | Effects (`show_dialogue`) | `first_floor/feeding_station.py` |
| Scratches with the safe duct route, if you promised or fed it | object `prisoner_cage_scratches` | Objects | `first_floor/feeding_station.py` |
| If you promised or fed it, it drops a breathing helmet to you at the vent junction (without one, the Gas Chamber is crossed in a lull of the gas's pulse, and the Airlock Bay's suit locker has one) | object `nav_act1_vent_entry_to_act1_vent_junction` (gift, flag `keth_gave_helmet`) | Effects (`conditional_effect`) | `first_floor/ventilation_shaft.py` |
| He wears the helmet: it rides on his head as he breathes, walks and talks | item `emergency_suit_helmet` → `wearable` (`anchor: "head"`, `pivot`, `back` for facing away); sprite sets `idle`, `walk`, `talk` → `anchors.head`; `equip_item` when he puts it on | Character Sprite (Wearables), Effects (`equip_item`) | `first_floor/shared.py` (the item), `first_floor/ventilation_shaft.py` (`equip_item`), `first_floor/game.py`; points and pictures `build_helmet_anchors.py` (→ `helmet_wearable.json`) |
| The carcass hook behind its rail | object `morgue_carcass_hook` (the whole hook); view `act1_morgue` → `foreground` (the painted rail redrawn in front, `baseline`) | Views (`foreground`), Object Sprites | `first_floor/morgue.py` |
| He climbs the drawer wall to the hook and comes down with it | object `morgue_carcass_hook` (Hand) → `play_pose` `steps` (the pose objects `pilot_hook_step`, `pilot_hook_grip`, `pilot_hook_reach`, one frame each by `sprite.sequence`), its `then` hides the hook and plays the way down to `pilot_hook_holding`, whose `then` gives the item | Effects (`play_pose`), Object Sprites (`sequence`) | `first_floor/morgue.py`; sheet `build_pilot_poses.py` |
| The Keth-Vari stands in its cage, and turns to him when he talks | object `caged_prisoner` sprite: `sequence: [0]`, `frame_when` frame 3 on `keth_talking` | Object Sprites (`sequence`, `frame_when`) | `first_floor/feeding_station.py`; sheet `build_keth_sheet.py` |
| The music turns to the alarm while the hunters are out | `setting.music_variants` (`alarm_hunters_out` and a first-floor room), `music` per view (the Stasis Hold), `setting.music` | Setting (`music_variants`) | `first_floor/game.py`; loops `install_music.py` |
| Hiding in a morgue drawer or behind the chair | objects `morgue_drawers`, `overturned_chair` (`hiding_spot`) | Pattern: noise, guards and hiding | `first_floor/morgue.py`, `first_floor/security_hub.py` (the chair) |

## Everywhere

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| His mouth follows his voice on the first floor | sprite set `idle` → `"talk": "talk"` (sheet `sprites/character_talk.png`) | Character Sprite | `build_talk_sheet.py` |
| First-person lines, voiced | `message` effects with `voice` | Effects (`message`) | written in their final words by the generator that owns the line (`first_floor/`, `first_floor/opening.py`, `maze/`; tone: `scripts/voice_guide.md`); clips `install_voice_takes.py`, attached by `VO(clip)` once installed |
| Each death has its own sound | `game_over.sound` | Win & Lose Conditions | declared at the death: `DIE(..., sound=)` in `first_floor/` and `maze/` (only a recorded clip, else the generic sting) |
| Soft steps on living floors (the Gut, the Stasis Hold, the Feeding Station), metal ones elsewhere | `walk_area.footsteps`; `character.footsteps` | Walkable Areas (footsteps) | `SOFT_STEPS` in `first_floor/_kit.py` (the Gut's floors: `maze/gut.py`) |
| Every line kept in a journal (☰ → Journal, J) | `setting.journal` (default on) | Journal | engine |

The maze and the ending ("Into the Choir": the Outer Ducts, the Gut, the Purge Core, the Airlock Bay) are designed in
`REVAMP.md` and built by `scripts/build_maze.py` from `scripts/maze/` (one module per zone: `outer_ducts.py`,
`gut.py`, `purge_core.py`, `airlock.py`); their rows are below.

## Everywhere upstairs

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| **?** gives a nudge in his voice first, the full answer if you ask again | every first-floor view's `hints[]` (`nudge`, `text`, `when`; the last match wins) | Hints | `first_floor/game.py` |
| Hold Tab to see everything you can click | `setting.hotspot_reveal` (on by default) | Setting & Views → Setting (`hotspot_reveal`); Objects (`reveal`) | engine default |
| The override frees the Keth-Vari on the hub's middle monitor, then its scratches wait on its cage floor | object `hub_override_button` (Hand, armed) → `sequence` (`camera_zoom` on `hub_screen_middle`, `hide_object caged_prisoner`, `show_object prisoner_cage_scratches`) | Effects → Effect Types (`sequence`); `object.screen_feed` | `first_floor/security_hub.py`; scratches `build_cage_scratches.py` |


## 6. The maze and the ending ("Into the Choir")

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| Scalding gas breathes through the Scald Duct on a clock you can read (cool, hiss, scald) | cycle `od_scald`; its sounds and particles with `cycle_is` | Cycles | `maze/outer_ducts.py` |
| The Gas Chamber pulses, a lull and a surge: crossed in the lull, or with a helmet | cycle `od_gas` | Cycles | `maze/outer_ducts.py` |
| A Warden patrols the Gut's bridge; the folds in the wall hide you; it forgives the first catch | patrol `gut_warden` | Patrols and the game clock | `maze/gut.py` |
| The colony's greeting is a breathing rhythm you learn and answer | puzzle widget `gut_greeting` (its own `lines`) | Rhythm widget | `maze/gut.py` |
| Breath runs short in the Core; squeeze the lung sac for more; running out never kills, he blacks out and comes to | meter `core_breath`, meters `core_lungsac`, `core_callstone`, action `core_squeeze` | Meters | `maze/purge_core.py` |
| The Curator hums through the Core and reaches for you at the office grate | pursuer `core_curator` | Pursuers | `maze/purge_core.py` |
| The ventilation map shows where you are | item `ventilation_map` → `show_closeup` with `layers` (one per screen, `view_is`) | Close-ups (`layers`) | `first_floor/shared.py`, pictures by `draw_maze_map.py` |
| The key card opens the window and the doors on a pod the colony chewed loose | object `airlock_override_panel` (use `containment_key_card`) → `sequence` | Effects (`sequence`) | `maze/airlock.py` |
| Through the window the beams over Earth go dark | view `act1_earth_closeup` → object `earth_beams_dark` (`fade_in`) | Object Sprites (`fade_in`) | `maze/airlock.py` |
| He walks into the pod, it falls toward home, then the card | object `drop_pod` → `traverse` (`hide_at_end`, `then`: `move_object` `launch_pod`, `game_over`) | Effects (`traverse`, `move_object`) | `maze/airlock.py` |
