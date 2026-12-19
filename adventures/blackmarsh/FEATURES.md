# Blackmarsh: how it's built

A learner's map. Each row is something you see or hear in Blackmarsh, with the id to search for in `adventure.json`,
the section of [`docs/ADVENTURE_SCHEMA.md`](../../docs/ADVENTURE_SCHEMA.md) that explains the field, and where it comes
from. `adventure.json` is generated: every row is written by `scripts/build_adventure.py`, which runs the parts in `scripts/parts/` in order (the
file and function named is where to change it), and the art and sound come from the scripts listed in [`scripts/README.md`](scripts/README.md). Never
hand-edit the JSON; `make.py check --strict` fails if you do.

How to look one up: open the game with `?dev` (the framed layout: jump to any view, see every hotspot, the
**Skip** buttons), then search `adventure.json` for the id.

## 1. The look

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| An 11-second opening before the cell: the prison bus on the marsh causeway at four in the morning, in the rain, the tower's searchlight sweeping onto it, a gate clanging far off; the cell door slamming; then the cell itself, Gus on the bunk, cut straight into play | `setting.intro_scenes` (three scenes), `setting.intro_title: false` | Intro Cinematic | `parts/sound.py` with `scenes()` and `start_sprites()` from `parts/intro.py` (the last scene is the cell drawn from the built objects); sprites by `build_intro.py`, sounds by `make_audio.py intro` |
| Hard 1990 VGA pixels at any window size | `setting.pixel_art` (`480 x 270`) | Setting & Views → Pixel Art | `parts/sound.py` (`setting.pixel_art`); rooms read on their own grid by `build_backgrounds.py` + `pixgrid.py` |
| Seven rooms: cell by day and night, yard, showers, chow hall, the pipe chase lit and dark | `views.cell`, `cell_night`, `yard`, `showers`, `chow_hall`, `chase_dark`, `chase` | Setting & Views → Views | `view()` in `parts/shared.py`; paintings by `build_backgrounds.py` |
| Gus walks every room and turns to face us to say his own lines; his mouth never moves (no talk set: the owner's call, Dec 8 2026) | `character.sprite_sets` (`idle`, `walk`), `character.talk_facing: "camera"`; poses are objects (below) | Character Sprite (`talk_facing`) | `build_gus.py`; `talk_facing` in `parts/sound.py`; poses wired by advkit's `pose()` |
| Poses for physical actions (kneeling at the slot, sawing, the mirror signal, fishing the sock, crawling in) | objects `gus_kneel_bail`, `gus_saw`, `gus_slot`, `gus_mirror`, `gus_hook`, `gus_crouch`, `gus_crawl` | Object Sprites (`loop: false`, `layer`) | `build_gus.py`; `pose()` |
| Talking heads beside a line (Shoes, Dunleavy, Kroll, Preacher, Ruiz) | `speaker` on messages and dialogues; `setting.speakers` (Kroll's night face as a `variants` entry) | Portraits | `setting.speakers` + `voicekit.stamp_speakers()` in `parts/sound.py`; `build_people.py` |
| Faces in the door's slit window | objects `shoes_face`, `dunleavy_face`, `kroll_face`, `kroll_day_face` | Object Sprites | `build_people.py` (slivers in the room's colours) |
| Preacher in the next yard cage, behind the wire | object `preacher_yard` | Object Sprites | `build_people.py` `fence_over()` copies the yard's wire over him |
| Dunleavy smoking behind the gate (once bribed) | object `dunleavy_smoke` | Object Sprites | `build_props.py` |
| The yard camera sweeping on a clock | `cycles.camera_sweep`; object `camera_head` (`sync_cycle`) | Cycles | `parts/setting.py` (`cycles`); `build_props.py` |
| State changes painted by mask edits (open grille, dummy in the bunk, open gate, the mirror gone) | objects `grille_hole`, `dummy_in_bunk`, `gate_open`, `mirror_gone` | Objects → `show_object` / `hide_object` | `build_state_sprites.py` |
| Breathing light (the night cell's window, the boiler, the dawn on the ending) | views' `ambient_lighting`, `chase.lighting_variants` | Ambient Lighting | `L()` in `parts/art.py` |
| The night cell's light pools: floodlight on the shelf, the sink and the grille, the line under the door, Kroll's torch on his round | `cell_night.ambient_lighting`, its `lighting_variants` (`patrol_near`) | Ambient Lighting (`lighting_variants`) | `LIGHT["cell_night"]` in `parts/art.py` |
| His fishing line drawn from his raised hand up through the mesh to the sock while he works it | object `hook_thread` (`line`, hidden until the hook) | Objects (`line`) | `_THREAD` and `hook_the_sock()` in the yard section |

## 2. The day loop

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| Morning, evening, night; yard and shower days alternate | flags `time`, `sched` | Flags | `stand_up()` in `parts/cell.py`, the bunk in `parts/shared.py` |
| The top-left line says the day, the hour and the next goal ("Day 3 · Evening · Tomorrow: showers · Write what you need"; finer in the middle, the mirror and Dunleavy's debt in either order; "Who's coughing next door?" at the start; no day plan on the escape night) | `setting.status_line` | Setting & Views (`status_line`) | `TIMES`, `GOALS` and `STATUS_LINE` before the adventure dict: advkit `status_line()` (times × goals, the day counter in front) |
| The door says when it opens; Dunleavy calls yard hour if you wait (never during, or within 20 s of, Preacher's first pipe talk) | object `cell_door` (`DOOR_LOOK` lines); `events.yard_call`, flag `on_the_pipe` | Events (`time_after`) | `parts/cell.py` (the door), `parts/setting.py` (`yard_call`) |
| Kroll's shakedown at breakfast; the night count (warns first, the bunk must look slept in) | `_morning_lines()`, `SHAKEDOWN_DEATH`; `patrols` (`kroll_round` warning, `safe_when` bunk `dummy`) | Patrols and the game clock | `parts/shared.py` (`_morning_lines()`), `parts/setting.py` (`patrols`) |
| Every new line in his own voice when nothing answers | `setting.fallbacks` | Setting & Views (`fallbacks`) | `parts/setting.py` (`setting.fallbacks`) |
| People answer any item held up to them in their own voice (Kroll, Dunleavy, Shoes, Preacher, Tank, Ruiz, the CO) | `fallbacks` on objects (`shower_kroll`, `dunleavy_smoke`, `tank`, ...) | Objects (`fallbacks`) | `PEOPLE_FALLBACKS` in `parts/sound.py` (advkit `fallback_pools`) |
| A failed item use answers in the room's own words (the cell's furniture, the yard's camera, the showers' guards at the bars, the CO in the chow hall, the dark pipe), with a general pool behind them | `fallbacks.use_item` on the seven playable views; `setting.fallbacks.use_item` | Setting & Views (`fallbacks`) | `ROOM_USE` and `_GENERAL_USE` in `parts/art.py` |

## 3. Puzzles

| What you see | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| Talking to Preacher through the pipe | object `toilet` dialogues | Effects → `show_dialogue` | `parts/cell.py` |
| The kite and its reply, decoded with the Bible (pinned in the Journal): every word up to the ninth a choice, a wrong count free | items `kite`, `reply_kite`, `order_kite`; `journal: true` | Journal | `decode_kite()`, `decode_reply()`, `count_reply()` |
| The fishing line, the hook, fishing the sock off the roof | combinations `fishing_line`, `hook_line`; object `sock_on_roof` | Combinations | `parts/items.py`; `hook_the_sock()` in `parts/yard.py` |
| The request form (its menu comes back after each thing written, "Nothing more." ends it) and the chow hall's three evening trips | object `request_form`; flag `chow_left` | Effects → `show_dialogue`, `sequence` | `form_menu()`, `order_choice()`, `after_said()` |
| Ruiz the bookie, the radio, Dunleavy's marker | objects `ruiz`, `tank`; items `cleaned_radio`, `fixed_radio` | Combinations | `ruiz_choices()`, `ruiz_takes_radio()` |
| Tank: a near miss first, then a fair death | object `tank` (flag `tank_warned`) | Effects → `game_over` | chow hall section |
| The bribe, the drone drop | `bribe()`; object `drone_flyin` | Effects | `bribe()` in `parts/shared.py`; the drop in `parts/yard.py`, the drone sprite in `parts/art.py` |
| Birdie's drone crosses far over the pines on the first yard visit (the drop, foreshadowed) | object `yard_drone`; the yard's `on_enter` (`move_object`, flag `drone_glimpsed`) | Effects → `move_object` | the yard view's `on_enter` (`DRONE_GLIMPSE`) |
| The dummy, the wrapped blade, the vent grille, the night saw | combinations `dummy_head`, `wrapped_blade`; objects `vent_grille`, `dummy_in_bunk` | Combinations, Objects | `kroll_torch()` in `parts/shared.py`, the dummy in `parts/cell.py` |
| Kroll's torch between the saws: its pool of light walks across the floor and up the bunk to the dummy's hair, then slides away | `kroll_torch()` (between the two saw stages); object `torch_spot` | Effects → `sequence`, `move_object` (`fade_out`, `hide_at_end`) | `kroll_torch()`, `TORCH_IN`/`TORCH_OUT`; the sprite from `build_idle_life.py` `torch_spot()` |
| Goodbye to Preacher (two answers), and Tank's thanks passed on ("That boy. Ate my cornbread for twelve months.") | the "Grille's off" dialogue; Tank's cornbread choice in the chow hall | Effects → `show_dialogue` | `goodbye_choices()`; `tank` |
| Preacher's plan, one answer per stage (what Dunleavy's short of, what pays it, where to put it) | the toilet's "What's the plan?" choices, each with its own `when` | Effects → `show_dialogue` (choice `when`) | the `What's the plan?` list in the toilet's talk |
| Kroll's "Sleep tight, Mulvaney.": the first lights out, the torch on the dummy, and Gus picturing it at the gate | `SLEEP_TIGHT` lines (one clip) | Effects → `message` | `LIGHTS_OUT`, `kroll_torch()`, the gate's wrapped-blade answer |
| The tunnel's racket: the valve wheel roars so the padlock can be sawn (one warning stroke without it) | object `valve_wheel`; flags `chase_cover`, `padlock_warned` | Effects → `set_flag`, `game_over` | `valve_wheel`, `left_gate` |
| Preacher felt to the end: Kroll on his old cell (the first shower walk), his tiring flushing as the tunnel lights, gone under the valve's roar | `views.showers.on_enter`, `views.chase.on_enter` (first-time flags `heard_old_cell`, `heard_flushing`); `valve_wheel` | Effects → `sequence` | `parts/showers.py`, `parts/chase.py` |
| The dark pipe chase, the penlight, the way out | views `chase_dark`, `chase`; objects `chase_hole`, `left_gate` | Effects → `traverse` | `enter_chase()`, `light_up()`, `ESCAPE` |

## 4. Sound and voices

| What you hear | Where in adventure.json | Schema section | Built by |
| --- | --- | --- | --- |
| A bed in every room, chiptune music cues | views' `ambient_audio`, `setting.music` | Audio | `make_audio.py` (`tools/sfx.py`, `tools/chiptune.py`, songs in `audio/songs/`) |
| Beds that don't loop audibly: coughs down the night tier, shower drips and the pipe chase's distant flushes at scattered times; silence under the night count and in the dark pipe | views' `ambient_audio`; `setting.music_variants` (`music: null`) | Audio (`music_variants`) | `make_audio.py` `beds()` (`scattered()`, seeded); `music_variants` after `music_volume` in the generator |
| Effects on the lines that need them (a flush, keys, a clank) | `play_sound` added by the cue table (`sfx=` tags and word matches) | Effects → `play_sound` | `cues` (advkit `Cues`) in `parts/sound.py` |
| Voiced lines (Gus: Jerry B., Preacher: Brother Wayne Hudson, and Shoes, Dunleavy, Kroll, Ruiz, Tank, the CO and the death cards' narrator) | `voice` on messages; `lock_input` on every line of a talk but the last | Effects → `message` (`voice`, `lock_input`) | `install_voice.py` → `audio/voice/voices.json`; `_voice()` |
| A talk of several voiced lines (Preacher on the pipe, the morning, the opening) | one `sequence`: each later line in a beat with `after_voice` (no clip lengths anywhere), `in_view: true`, every deed in the first beat; a pause with a cough down the pipe is a sound beat then a `wait` | Effects → `sequence` | advkit `voice.chain_all()` (every list with two voiced lines), `BEAT()` (a pause before a line), the opening's `SEQ`; the marsh's `in_turn()` (beats with `after_voice`, which waits an unvoiced line's reading time) |
| Footsteps (softer on wet tile and in the pipes) | `character.footsteps`; `walk_area.footsteps` in `showers`, `chase_dark`, `chase` | Walkable Areas, Character Sprite | `steps()` |

## 5. Proof

| What | Where | Built by |
| --- | --- | --- |
| Six soft-lock segments (the start and five `dev_skip` milestones to the win), each exhaustive, 0 soft-locked (Dec 11 2026: 5.90 M, 5.91 M, 6.03 M, 2.73 M, 219 k and 84 k states) | `setting.dev_skip` | `make.py prove` (`prove()`: `softlock-search.mjs --milestones`); see [`design.md`](design.md) → Proof |
| The whole route plays to a win in the browser | `scripts/playthrough/route.json` | `make.py play` → `walkthrough.md` |
| Every room, pose, death and the win as screenshots | `scripts/playthrough/tour.json` | `tools/playthrough/tour.cjs` |

## 6. Newer schema features

Things a scripted post-pass used to do, now declared in the schema. Search `adventure.json` for the id, read the schema
section, and change it in `scripts/parts/` where the last column says (`grep -n <name> scripts/parts/*.py` finds it).

| Feature | Search adventure.json for | Schema section | In scripts/parts/ |
| --- | --- | --- | --- |
| Who says each line, and their portrait | `setting.speakers`; `"speaker"` on messages | Portraits | the `setting.speakers` block and `voicekit.stamp_speakers()` (advkit `voice.stamp_speakers`: the speaker read from the voice each clip was recorded in) |
| A part shown exactly while another is: Shoes's belt through the slot, Tank's and Ruiz's shins under the tables | `visible_with` (objects `shoes_body`, `kroll_body`, `dunleavy_body`, `tank_legs`, `ruiz_legs`) | Objects (`visible_with`, `visible_when`) | `add(obj("shoes_body", ...))` and the loop under "Their shins and sandals" (sprites from `build_props.py` `seated_legs`) |
| One win card that remembers what you did (Abel Tate, Danny's letter, Shoes's radio) | `epilogue` in the win's `game_over` | Effects → `game_over` (`epilogue`) | `win_card()` |
| Codes that start a fresh game at a milestone | `setting.passwords` | Events → Passwords | `scripts/passwords.py` (`PASSWORDS`), read into `setting` |
| He walks up to a person before talking to them | `"talk_range": 60` | Walkable Areas → Talk range | `TALK_RANGE` and the loop after it |
| Lying in the bunk at night, the bunk and blanket ask their question without getting him up | `"in_place": true` (objects `bunk`, `blanket` in `cell_night`) | Interaction Verbs (`in_place`) | `BUNK_IN_PLACE` |
| Shoes behind the counter, the sneeze guard's rail in front of him | `foreground` in view `chow_hall` | Setting & Views → Views (`foreground`) | `V["chow_hall"]["foreground"]` |
| The walk-outs (shower call, yard, chow hall) start from wherever he stands and stop at the door | `"from_here": true` | Effects → `traverse` (`from_here`) | `walk_out()` |
| He comes into a room just inside the way he came, clear of the people there | `"at"` on the walk-outs' `set_view` | Effects → `set_view` (`at`) | `ARRIVE()`, `IN_YARD`, `IN_SHOWERS`, `IN_CHOW` |
| Into and out of the bunk pose by pose: down onto it, then eyes shut and the fade once he is lying; up again, or a click gets him up from wherever he is | `start_hiding` `steps` and `then`; `exit_steps` on `gus_lie_back` and the bunk poses | Objects → Getting into and out of a hiding pose | `BED_UP`, `BED_DOWN`, `bunk_moves()` (advkit `lie_down`), `fall_asleep()`, `_exit_steps()` |
| Every hint has a vague first press, then the answer | `nudge` on hints | Hints | `nudge=` on each `H()`; an assert in `parts/sound.py` |
| He turns to the camera for his own lines; his mouth never moves | `character.talk_facing` (`"camera"`) | Character Sprite (`talk_facing`) | `adventure["character"]["talk_facing"]` |
| The day loop: morning, evening, night, yard and shower days, the day number on the chip | flags `time`, `sched`, `day`; `setting.status_line` | Flags; Setting & Views (`status_line`) | `DAY = DayLoop(...)` (`advkit.adventure.DayLoop`; tools/advkit/README.md → A day loop) |
