# Blackmarsh Supermax: build scripts

Everything in this adventure is made by these scripts from the raw material in `backgrounds/raw/`, `backgrounds/edits/`,
`sprites/raw/` and `audio/source/` (the owner's Gemini pictures and the CC0 recordings, kept exactly as they arrived).
Re-run them after any change; they always produce the same files. To find which function writes a given moment, see [`FEATURES.md`](../FEATURES.md). `adventure.json` is generated too: **edit
the generator (`build_adventure.py` runs the parts in `parts/`, one file per room plus the shared moments, items,
art wiring, setting and sound), never the JSON.**

## One command

```bash
python3 adventures/blackmarsh/scripts/make.py all     # everything below except play, in order
python3 adventures/blackmarsh/scripts/make.py check   # quick: validator, floors, puzzle graph (after any script change)
python3 adventures/blackmarsh/scripts/make.py check --strict   # before committing: did anyone hand-edit a generated file?
```

`check --strict` writes nothing. It runs the validator (and fails on any warning not accepted by class and count in
`metadata.lint.accept`, which `parts/sound.py` writes with each one's reason), rebuilds `adventure.json`, `puzzle-graph.md` and
`walkthrough.md` into a temp dir, and compares them with the committed files. On drift it prints a short diff of each
file and exits 1. The fix is to change the script and rebuild (`make.py adventure check`, or `make.py play` for the
walkthrough), never to hand-edit the generated file. Without a play log the walkthrough is compared step by step
(the quoted lines come from a playthrough); with `PLAY_LOG=<play>/log.md` it is compared exactly.

Steps (run in this order whatever order you name them): `art`, `audio`, `adventure`, `check`, `prove`, `pack`, `play [dir]`.
Install first: `pip install -r adventures/blackmarsh/requirements.txt`, plus ffmpeg, Node 20+ and (for `play`)
Playwright with Chromium.

## What each script does

| Step | Script | Reads | Writes |
| --- | --- | --- | --- |
| art | `build_backgrounds.py` | `backgrounds/raw/*_raw.webp`, `backgrounds/edits/` | `backgrounds/<room>.webp`: 480x270 game pixels read on the painting's own grid (`advkit.pixgrid`), drawn 4x; `MERGES` takes a box from a mask edit (none today), `ERASE` paints out what a sprite replaces. The chow hall was redrawn by the agent on Dec 19 2026 in the house style on exactly the owner's layout (`scripts/prompts/chow_hall.txt`, its own painting and Follow the Water's crash clearing attached; aligned to a fraction of a cell), with a bare table: the owner's painting (`chow_hall_original.webp`) stays as the room's layout, read for its floor by `build_floors.py` (`layout`) and `build_props.py` (`chow_floor()`), and with `edits/spoon_gone_edit.webp` as the spoon's source (`build_state_sprites.py` `spoon_before()`). The yard was redrawn the same way the same day (`scripts/prompts/yard.txt`; the old painting `yard_original.webp` stays as its floor's `layout`), then the cell by day and at night and the showers (`cell_day.txt`, `cell_night.txt`: the new day first, so the night keeps its layout; `showers.txt`), with their state edits redrawn on them (`slot_open_edit.txt`, `grille_open_edit.txt`, `dummy_edit.txt`, `mirror_gone_edit.txt`, each with the owner's edit attached for the change only); the owner's paintings stay beside them as `<name>_original.webp` (the cell's and the showers' floor `layout`, and the bunk poses' base); `ERASE` paints out a keyhole the cell's redraw put on the closed food slot. Every raw picture must be painted at the rooms' pixel size (`advkit.pixgrid.same_grid` against `cell_day_raw.webp`, 3%): one that isn't stops the build with the re-prompt to send, never a grid override. The marsh ending (`ending_marsh_raw.webp`, redrawn by the agent on Dec 19 2026 at the rooms' pixel size in the house style: `scripts/prompts/ending_marsh.txt`, the yard and Follow the Water's river attached; the owner's coarser 384x214-cell first painting is in git history) → `backgrounds/ending_marsh.webp`, which the generator uses for the opening's first scene, the `marsh` ending view and the win card. `KNOWN_REPROMPT` (a picture kept on its own grid, as a warning) is empty. The slit window's close-up (`window_{day,night}_raw.webp`, 2.69 px cells, `PERIOD`) and the door window's (`door_window_{day,night}_raw.webp`, when they come) are a little finer than the rooms (`FINER_CLOSEUPS`, accepted) and are cut to the middle 480x270 cells → `backgrounds/window_*.webp`, `door_window_*.webp`: the generator shows them on Look |
| art | `build_floors.py` | `backgrounds/<room>.webp` (each walking room, on its 4x grid) | `backgrounds/floor_masks/<view>.png` (the open floor in magenta, flood-filled from seeds by `advkit.floors.floor_mask_from_painting`; furniture cut out by box; the night cell and the dark chase reuse the lit rooms' masks) and `scripts/floors.json` (each view's `walk_area` floor, 40 units in sideways and 14 front and back, for the generator). `--check`: exit 1 on drift or a stand point off a floor; `--compare`: against the floors in adventure.json. Run after `build_backgrounds.py` |
| art | `build_state_sprites.py` | the rooms' raw pictures and `backgrounds/edits/` | `sprites/<state>.png`: the after-state of each mask edit (an open grille, the dummy, the open gate) |
| art | `build_gus.py` | `sprites/raw/gus_*` | Gus's sheets: idle, walk and every pose. No talk sheet: his mouth never moves (the owner's call, Dec 8 2026); `gus_talk_raw.webp` is still read, only so his standing frames share one frame size |
| art | `build_lie_bunk.py` | `backgrounds/raw/cell_day_original.webp` (the painting the owner's pose edits were made on), `sprites/raw/gus_lie_bunk_raw.webp`, `gus_lie_bunk_closed_raw.webp` | `sprites/gus_lie_back.png` (lying along the bunk; frame 1 eyes shut). Run after `build_gus.py` |
| art | `build_bunk_sit.py` | `backgrounds/raw/cell_day_original.webp` (the painting the owner's pose edits were made on), `sprites/raw/gus_bunk_getup_raw.webp` (the owner's get-up edit; only its bottom-left panel is used) | `sprites/gus_sit_edge.png`: Gus sitting on the bunk's edge, lined up on the painting by SIFT (scale + shift), read on the room's grid; the pose between lying and standing |
| art | `build_bed_poses.py` | `backgrounds/raw/cell_day_original.webp` (the painting the owner's pose edits were made on), `sprites/raw/gus_bunk_{elbow,swing,push,lift,rise}_raw.webp` (the owner's edits; the set is closed, no runbook) | `sprites/gus_bunk_*.png` (each in-between pose, lined up by SIFT, read on the room's grid and cut out by `cut()`: changed cells grown up to 30 cells above and 12 beside the change so the top and back of his head come too, never green unless it is his outline, then `head_back()` takes back every outline, grey hair and skin cell round his face; the build fails if a cell of his head is still left off (`STRICT_HEAD`); `build_bunk_sit.py` uses the same cut) and `sprites/bed_poses.json` (their frame sizes and anchors; the generator's BED_UP/BED_DOWN skip a pose not listed). `test`: the extractor against the lying edit |
| art | `build_people.py` | `sprites/raw/preacher_raw`, `faces_raw`, `portraits/raw/ruiz_raw.webp` | Preacher in the yard, the faces at the door window, Ruiz's portrait (`portraits/ruiz.png`, read on its own grid) |
| art | `build_props.py` | `sprites/raw/*` (props, people, icons) | Dunleavy behind the gate, Dunleavy and Kroll behind the shower bars (`shower_guards`: Kroll from his own sheet `shower_kroll_raw.webp`, keyed with `advkit.keying`, read on its own 5.375 px grid, 133 game px, feet anchored), the camera, drone, sock, tray (its styrofoam cup redrawn by hand on the game grid, `crisp_cup`), shower fan, shelf items, the chow hall people (Tank sitting and standing from his own sheet `chow_tank_v3_raw.png`, `tank()`: one whole figure per frame set into the room, the bust above the table edge and his own legs under the table top, shown only over the painting's floor and far stool, and his portrait `portraits/tank.png`, `tank_portrait()`; Ruiz from `chow_people_v2_raw.webp`; Shoes cut at the pans behind the counter), Ruiz's shins under his table (`seated_legs`: Gus's own lower legs, shown only over the painting's floor and far stool), Shoes's, Kroll's (his own sheet) and Dunleavy's uniforms in the open food slot (`*_in_slot.png`), `items/*.png` icons |
| art | `build_mouths.py` | the people's sheets from `build_people.py` and `build_props.py` | `sprites/<sheet>_mouth.png`: a talking mouth drawn by code on each person's own grid (`advkit.sprites.drawn_mouth_overlay`, one point per distinct drawing of the loop, none where a hand, the cigarette or the cornbread covers it) for the door window's faces (not Kroll's night sliver), the shower guards, Dunleavy at the gate, Shoes at the counter, Preacher, Tank and Ruiz; `scripts/mouths.json`: their `talk_overlay` blocks, which `parts/_kit.py` `mouth()` puts on each sprite with its `speaker` (Ground Rule 26) |
| art | `build_marsh.py` | `sprites/raw/gus_king_raw.webp`, `sprites/source/drone.png`, `backgrounds/ending_marsh.webp` | Gus raising his arms in the marsh (`gus_king.png`, 4 frames), the drone over it (`marsh_drone.png`), and the win card's pictures with both pasted in (`backgrounds/ending_marsh_card.webp`, arms down; `ending_marsh_card_king.webp`, the king held high, when he carried it out) |
| art | `build_sunbar.py` | the cell painting | `sprites/sunbar.png` (the slit window's sun on the floor: morning, evening) |
| art | `build_idle_life.py` | `backgrounds/cell_night.webp` (the door gap's own pixels) | idle life drawn by code (`advkit.sprites.idle_loop`) from the rooms' colours, one sprite pixel per game pixel: `sprites/cell_dust.png` (dust in the window light), `torch_spot.png` (the pool of Kroll's torch in the night near miss: a see-through yellow oval the generator walks across the bunk with `move_object`), `door_waiting.png` (the light under the door with a guard's boots in it, shown while a knock gets an answer), `cell_moth.png` (a moth at the bulb, by day), `door_gap.png` (the line under the door at night, darkened by boots going past), `shower_drip.png` (a drop from the shower head to the tiles), `chase_steam.png`, `chase_drip.png`, `chase_glow.png` (the tunnel's steam, a drip, the boiler glow in the dark); the first pickups made visible (Dec 19 2026): `cup_glint.png` (a slow twinkle on the breakfast cup), `chess_pawn.png` (the white bread pawn at the board's front, until `pawn_taken`), `blanket_thread.png` (the loose thread off the blanket's hem, until `thread_taken`); prints each anchor |
| art | `build_intro.py` | nothing (drawn by code) | the opening cinematic's sprites, one sprite pixel per game pixel: `sprites/intro_bus.png` (the prison bus on the causeway at night, two frames, its headlight's beam ahead of it) and `sprites/intro_searchlight.png` (the tower's searchlight cone, pivot at the sheet's centre so `spin` turns it about the lamp); `parts/intro.py` places them on the marsh painting darkened to night |
| art | `build_cover.py` | `adventure.json` and its pictures | `covers/cover_collage.webp` (the card's cover: the cell as the game starts, Gus on his spot, `tools/advkit/cover.py` `layout: "card"`) |
| (refs) | `make_art_refs.py` | the rooms, `sprites/gus_idle.png`, `drone.png`, Dunleavy's raw sheet | `art_refs/ref_p*.png`: true-size reference pictures for the runbook's "Pictures still needed" steps (not used by the game) |
| (refs) | `build_bunk_refs.py` | `backgrounds/raw/cell_{day,night}_raw.webp`, `sprites/gus_lie_back.png`, `sprites/gus_idle.png` | `sprites/raw/ref_bunk_getup_{day,night}.png`: the true-size 2x2 references the owner's get-up edits were made from (kept for the record; the set is closed) |
| (runbook) | `make.py runbook` | `scripts/runbooks/*.json` | `scripts/runbooks/<name>.md` through `tools/advkit/runbook.py` (finished steps drop out) |
| audio | `make_audio.py` | `audio/source/`, `audio/songs/*.json` | room beds (the marsh ending's included), effects, music, the opening cinematic's sounds (`intro`: `audio/intro_rain.mp3`, `intro_bus.mp3`, `intro_gate.mp3`, `intro_walkaway.mp3`) and the win jingle (`audio/win_jingle.mp3` from `audio/songs/win_jingle.json`) (no bunk creaks: the owner cut them, Dec 5 2026) (recipes in `tools/sfx.py`, music by `tools/chiptune.py`) |
| voices | `install_voice.py` | `voice_cues.json`, `audio/voice/source/*.mp3` (Eleven v4 takes, one per line part) | `audio/voice/<id>.mp3` (trimmed, -16 LUFS within ±0.5 LU via `advkit.voice.level`, Preacher's pipe treatment) and `audio/voice/voices.json` (line text -> clip, read by `build_adventure.py`) |
| adventure | `build_adventure.py` (runs `parts/_kit.py`, `shared.py`, the five rooms, `items.py`, `art.py`, `setting.py`, `sound.py` in that order; `sound.py` adds the opening cinematic from `parts/intro.py`, its last scene the cell drawn from the built objects as the game starts) | the frame sizes the art scripts print, `floors.json`, `audio/voice/voices.json` | `adventure.json` (its talks become sequences that wait for each voice with `advkit.voice.chain_all`; every Gus pose names its sprite as the hiding pose with advkit's `pose(one_hero=True)`/`hero_pose()`, checked by `bare_poses()`) |
| adventure | `passwords.py` (called last by `parts/sound.py`) | the finished adventure, `scripts/playthrough/route.json` | `setting.passwords`: one code per proven milestone (TIN CUP, PIPE TALK, LIGHTS OUT, COLD SOAP, YARD BIRD), each the route's state where its code is shown (`advkit.adventure.password_from_route`) |
| check | `tools/validate-adventure.mjs` (plain, then `--showcase --no-media`), `tools/check-pixel-art.py`, `build_floors.py --check`, `tools/puzzle-graph.mjs` | `adventure.json` | 0 errors: any error fails the step. The showcase bar (the Showcase Recipe checklist, item coverage, the voice and stand-spot lints) runs as `--showcase`; its pixel-art pass (`tools/check-pixel-art.py`) runs on its own and fails the check on any picture off the rooms' grid. The warnings accepted today are listed by class and count, each with its reason, in `metadata.lint.accept` (written by `build_adventure.py`): five voiced lines that spell 'aluminium', 'jewellery' and 'maths' the British way (the owner's next voice batch). `check --strict` runs the validator with `--strict`: it fails on a warning of any other class, on a class whose count rose, and on a stale entry that matches no warning (remove it); a count that fell is a note to lower it. The floors still match their masks; `puzzle-graph.md` (the main chain as a Mermaid chart); the proof's status in one line (`softlock-search.mjs --cache-status`: each segment proven, with its date, or stale and what changed; no search). Under `--strict` a stale segment is a warning, not a failure (`make.py prove` re-proves only the stale ones) |
| check | `playthrough/chow_paths.py` (route-check under it) | `playthrough/route.json` (its opening, to the pencil) | 13 route variants, every way through the first chow's day (the request written in the morning, the evening or the night; the day slept away, refused at the door, spent in the yard or dawdled), each replayed to a `reach` of the chow hall; exit 1 if one doesn't get there (`--keep DIR` keeps the routes) |
| prove | `tools/softlock-search.mjs` | `adventure.json` | the six milestones below, every one exhaustive, 0 soft-locked (see `design.md` → Proof) |
| pack | `tools/pack-adventure.mjs --compact-audio --voice-kbps 48 --budget 32.8 --fail-over-budget` (`VOICE_KBPS`, `PACK_BUDGET_MB` in `make.py`) | the adventure folder | `packages/blackmarsh.zip` (31.8 MB on Dec 10 2026: voices re-encoded mono 48 kbps, music 128 kbps, PNGs shrunk pixel-identically; the `dev_skip` shortcuts left out); fails over the budget, which is the measured size + 1 so the package can only shrink |
| play | the shared harness `tools/playthrough/` (`play.cjs`, `tour.cjs`, `audio_facts.py`, `script_dump.py`), then `playthrough/walkthrough.py` | `playthrough/route.json`, `tour.json` | a playthrough log with screenshots, a tour of every room and state, the audio facts, every line, `walkthrough.md` |
| cover | `tools/cover-video.mjs` (dev server running, like play) | `build_cover.py --spec` (the panels, their views, hero spots and state), the running game | `covers/cover_live.webm` and `covers/cover_live.mp4`: the card's hover loop (`metadata.cover_video`), the still's room filmed live and looped |
| play | `playthrough/bunk_frames.cjs`, then `playthrough/bunk_frames.py` (dev server running) | the running game | every frame Gus is drawn getting in and out of the bunk (the opening, lying down and getting up by day and night, sleep through, a click while lying down), recorded at real speed by screencast with what the engine drew logged per frame (`raw/<sequence>/`); the checker matches each frame's Gus against the sprite the engine drew, head (top quarter) and figure separately, and writes `<sequence>_frames.png` (a flagged frame framed red) and exits 1 on any frame with his head or body missing, no Gus, or two. `--self-test` cuts the top fifth off every bunk pose to prove the check catches it. Black frames (the wake's hold, a fade) and frames with a dialogue up are skipped |

## Proving it can be finished

The whole game is too big for one search (time, not memory, is the limit now), so it is proven in milestones from the
`setting.dev_skip` shortcuts, in one command (`make.py prove`):

```bash
node --max-old-space-size=6000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --milestones --order start,4,2,1,5,0 --max 8000000 --jobs 2
```

The segments run in play order (the start → 4: met Preacher → 2: kite read → 1: plan sent → 5: shower-day night → 0: drop
day, Dunleavy paid → the win), each from one shortcut to the state the next one sets (`--goal skip:N`), the last to the
win; each prints a row: states, soft-locked, exhaustive, shortest route. Shortcuts are route-neutral: drop day starts
after the bribe, which the stamps (Shoes's radio) and Ruiz's marker both end in. Latest run (Dec 11 2026, after the round 15 engine changes): every segment exhaustive, 0 soft-locked: the start → met Preacher 5.90 M states, → kite read 5.91 M, → plan sent 6.03 M (94-113 min each), → shower-day night 2.73 M, → drop day 219 k, → the win 84 k; 20.9 M states, about 3.4 hours with two at a time. The newest numbers are always in CLAUDE.md's Blackmarsh section (Proof) and `design.md` → Proof. `make.py prove` gives each segment a 6 GB heap and an 8 M cap, two at a time, and `--cache scripts/proof-cache.json` skips a segment whose logic (not its words, voices or art) is unchanged; the cap only catches a change that blows the search up. The search's exact reductions (folded first-time flags and first lines, inlined dialogues, retired variables) keep the day loop's free branches from multiplying.

If a change of flags breaks a shortcut, the segment before it fails: fix the shortcut in `parts/setting.py`
(`dev_skip`). `pack-adventure.mjs` leaves `dev_skip` out of the package.

## The playthrough (what the review panel reads)

With the dev server running (`cd client && npm run dev`): `make.py play <dir>` plays `playthrough/route.json` through
the real game (every action, line and a screenshot), takes the tour in `playthrough/tour.json`, lists the audio and
every line, and regenerates `walkthrough.md` from the run. The route must end in the win with 0 route errors (the
step exits non-zero otherwise).

The harness is the shared one in [`tools/playthrough/`](../../../tools/playthrough/README.md), which documents the
`route.json` and `tour.json` formats; only the route, the tour and the walkthrough's wording
(`playthrough/walkthrough.py`) belong to Blackmarsh. The other files in `playthrough/` are thin wrappers, so the old
commands still work:

```bash
node tools/playthrough/play.cjs blackmarsh /tmp/blackmarsh/play        # = node adventures/blackmarsh/scripts/playthrough/play.cjs /tmp/blackmarsh/play
node tools/playthrough/tour.cjs blackmarsh /tmp/blackmarsh/tour
python3 tools/playthrough/audio_facts.py blackmarsh /tmp/blackmarsh/audio.md
python3 tools/playthrough/script_dump.py blackmarsh /tmp/blackmarsh/script.md
python3 adventures/blackmarsh/scripts/playthrough/walkthrough.py /tmp/blackmarsh/play/log.md
```

## Layout edits

The visual editor's Floor tab can't save into this adventure (its JSON is generated): draw the floor in the editor, the floors come
from the painted floor masks instead (`backgrounds/floor_masks/<view>.png` → `build_floors.py` → `floors.json`, read
by `parts/sound.py`): change the mask and rebuild. (Save is refused for adventures with a generator, because the next
build would wipe the edit.)
