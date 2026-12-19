# The Wreck of the Marguerite: build scripts

`adventure.json` is generated: **edit `build_adventure.py`, never the JSON** (`make.py check --strict` fails on drift).
The route is generated too: **edit `make_route.py`, never `playthrough/route.json`**; and the tour: **edit `TOUR` in
`make.py`, then `make.py tourjson`**, never `playthrough/tour.json`. Everything is written with `tools/advkit`
(`tools/advkit/README.md`); Follow the Water's `scripts/README.md` is the closest example.

Every picture was made by the agent through the Gemini API (`tools/advkit/imagegen.py`; each call, its prompt, its
references and its cost are in `prompts/pictures.json`). The game is pixel art on a 480x270 grid, sprites at
`scale: 2.0`: every picture is read on its own pixel grid (`tools/advkit/pixgrid.py`), one value per cell, never
averaged or resampled. The bubbles, fish, gulls and the close-ups' words are drawn in code. The sound is stand-in
(`make_audio.py`); no line is voiced yet (`metadata.lint.voice_pending`); the narrator's lines (the opening, the death cards, the win's closing line) are in `docs/voice/narrator_batch.json`.

| Command | What it does |
| --- | --- |
| `python3 scripts/make.py art` | `build_rooms.py`, `build_gulls.py`, `build_sprites.py`, `build_sea_life.py`, `build_overlays.py`, `build_closeups.py`, `build_floors.py`, `log_pictures.py`, in that order |
| `python3 scripts/make.py audio` | the recorded takes once there are any (`voice_takes.json`, `tools/advkit/voice.py`), then the stand-in sounds and music from `make_audio.py` |
| `python3 scripts/make.py adventure` | `adventure.json` from `build_adventure.py`, the cover (`build_cover.py`), the route (`make_route.py`) |
| `python3 scripts/make.py cover` | `covers/cover.webp` alone |
| `python3 scripts/make.py check` | the validator with the showcase bar under `--strict` (warnings accepted by class and count in `metadata.lint.accept`, set in `build_adventure.py`; pixel art and loudness as errors); `route-check.mjs` (the route wins, through the engine in Node); every walking room's floor proved against its mask (the floating floor against `<room>_float.png`, the boots-on floor against `<room>.png`; pictures in `playthrough-out/wreck-of-the-marguerite/floors/`); `tools/check-pixel-art.py`; the proof's status (`--cache-status`) |
| `python3 scripts/make.py check --strict` | also: this README names every script, and `adventure.json` and `playthrough/route.json` rebuilt match the committed files |
| `python3 scripts/make.py prove` | the soft-lock search in milestones over `setting.dev_skip` (the start → inside the ship → the key from Pomme → the cylinder sealed → the win), two at a time, 6 GB heap, `--ignore-meters` (an empty Air meter gates nothing: Teo pumps her back once, the second time it kills, so running out only ends the game), cached in `proof_cache.json` (an unchanged segment is not searched again) |
| `python3 scripts/make.py tourjson` | `playthrough/tour.json` from `TOUR` in `make.py`: each stop starts from the winning route's state at an anchor (`route-check.mjs --state` on the route cut there, the phase entered first), then its own steps |
| `python3 scripts/make.py play [dir]` | with the dev server running: plays `playthrough/route.json` (`play.cjs`), takes the tour, checks the footsteps on the launch, lists the audio and every line, writes the walkthrough; `playthrough-out/wreck-of-the-marguerite/` by default |
| `python3 scripts/make.py tour [dir]` | with the dev server running: the tour alone (`tools/playthrough/tour.cjs`) |
| `python3 scripts/make.py pack` | `packages/wreck-of-the-marguerite.zip` (`tools/pack-adventure.mjs --compact-audio --budget 9`; a `pack.json` here would hold the options instead) |
| `python3 scripts/make.py all` | art, audio, adventure, check, prove |

Every script, what it reads and what it writes, in the order `make.py` runs them:

| Script | Reads | Writes |
| --- | --- | --- |
| `prompts/*.txt`, `prompts/pictures.json` | | every picture's prompt (`_style.txt` and `_end.txt` are the shared opening and closing), and the log of every Gemini call |
| `pose_guide.py` | | `sprites/raw/ref_pose_guide.png`: Ida's side-walk mannequins, attached to the side-walk prompt (run once, by hand, before that picture) |
| `build_rooms.py` | `backgrounds/raw/<room>.png` (Gemini's rooms, 1376x768 on a 2.865-pixel grid; `bow.png` the anchor room), the opening's sea and the win card; `backgrounds/edit_raw/staircase_porthole.png` inside `edit_masks/staircase_porthole.png` (the stair hall's dome repainted as one open porthole in the back wall onto the lit sea: only the masked cells, the porthole's rim and the cells its light changed are taken, on the room's own grid) | `backgrounds/source/<room>_low.png` (480x270 game pixels, read by the art scripts after it) and `backgrounds/<room>.webp` (drawn back 4x); a room on another grid stops the build |
| `build_gulls.py` | | `sprites/gull.png` and its sidecar: a gull over the launch, two frames drawn in code |
| `build_sprites.py` | `sprites/raw/ida_sheet3.png` (Ida: idle, walk three ways, swim strokes, lying), `poses_people3.png` (her poses; Sully, Teo, Odile and the portraits), `sea_life.png`, `boats.png`, `items/raw/items_a.png`, `items_b.png` | Ida's idle, walk, float, swim, lift and settle (boots off and on), collapse, sink and pose sheets, each with its hose point per frame, and `sprites/ida.json` (stride, chest points); Teo, Odile, the doll, their portraits; Sully, the grouper, turtle, ray; the liner and the launches; the worn lamp; props read small from the icons; bubbles and fish drawn in code; `items/<item>.png`; each sheet with its sidecar (`advkit.sprites.save_sheet`) |
| `build_sea_life.py` | `sprites/raw/sea_life2.png` (one Gemini sheet: a moray, a scorpionfish, an angelfish, a parrotfish, a barracuda, a jack, a lobster, a moon jellyfish, an octopus) | the swimmers as sheets that patrol a beat in place and turn at each end (`jacks`, `angelfish`, `parrotfish`, `barracuda`, `jelly`), the still `lobster`, `octopus`, `scorpionfish` (the hold's crate-top danger), and the stern's `moray` in a hole drawn in code (breathing) and `moray_lunge` (the warning and the death), each with its sidecar |
| `layout_guide.py` | (nothing) | `sprites/raw/ref_layout_ida.png`, `ref_layout_poses.png`: mannequin guides on the 480x270 grid, blown up to the picture size, attached to the Ida and pose prompts so each figure comes back where and how tall it stands in the game (Dec 18 2026 redraw) |
| `walk_legs.py` | (a module, imported by `build_sprites.py`) | `swap_legs()` / `paint_leg()`: the side walk's far-leg half made in code from the drawn near-leg half (the legs' colours traded by brightness rank, cloth and footwear apart; Halfmoon Ledge's method, made general, Dec 18 2026), so each leg leads in turn |
| `build_overlays.py` | `backgrounds/edit_raw/<edit>.png` (rooms repainted inside `backgrounds/edit_masks/`, prompts `prompts/edit_*.txt`), `backgrounds/raw/<room>.png` (its grid), `backgrounds/source/<room>_low.png`, `items/spanner.png` | the changed states as patch sprites standing where they were cut: `sprites/net_cleared.png`, `net_hung.png` and `net_drift.png` (the net cut from the room and hung across the porthole), `card_gone.png`, `store_open.png`, `store_empty.png`, `hatch_open.png`, `safe_open.png`, `prop_spanner.png`, `prop_tools.png` (the hammer and knife on the launch's bench, from their icons) |
| `build_closeups.py` | `backgrounds/source/<room>_low.png`, `sprites/odile_doll.png` | `closeups/<id>.webp`: the builder's plate, deck plan, tag, ledger, Morse card, spike, log, door plate and photograph, their words in a hard pixel font; `closeups/ledger_ref.png` (the note over the safe's dials) |
| `build_floors.py` | the room paintings | `backgrounds/floor_masks/<room>.png` (the floor in her boots) and `<room>_float.png` (where she floats, boots off), polygons minus what stands on the floor, proved with `advkit.floors.check_floor` |
| `log_pictures.py` | `imagegen-log.jsonl` in every raw folder | `prompts/pictures.json` (every picture: prompt file, references, model, aspect, cost, use) |
| `make_audio.py` | | `audio/*.mp3`: effects heard through the helmet, chimes, boot steps, the opening's sounds, room beds and the reef music (`tools/sfx.py`, `tools/chiptune.py`), mastered to `tools/advkit/audio.py` `TARGETS` |
| `build_adventure.py` | `sprites/*.json`, `backgrounds/floor_masks/*.png`, `audio/`, `audio/voice/voices.json` once there are takes | `adventure.json` (on `tools/advkit`): the opening (three shots that dissolve, about 18 s, the narrator's four lines as captions; `NARR()` attaches a take once `audio/voice/intro_narr_0N.mp3` exists, and the win card's narrator part once `win_narr.mp3` does), eighteen rooms and the sunset, objects, items, the Air meter, Sully's patrol, the phases (morning, noon, afternoon, dusk), hints, poses, the Morse and safe widgets, `setting.dev_skip` and the passwords, `metadata.lint` |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp` (the launch as the game starts, `advkit.cover` `layout: "card"`); `--spec` for `tools/cover-video.mjs` (`covers/cover_live.mp4`/`.webm`, filmed with the dev server running) |
| `make_route.py` | | `playthrough/route.json`: the winning route, in the order a person plays it |
| `make.py` | the above; `TOUR` (inside it) and `playthrough/route.json` | runs the steps; `playthrough/tour.json` (`tourjson`); `proof_cache.json` (`prove`) |
| `playthrough/` | `route.json`, `tour.json` | read by the shared `tools/playthrough/` harness (`play.cjs`, `tour.cjs`, `route-check.mjs`; its README has the formats) |

Install: Python 3 with Pillow and NumPy, ffmpeg, Node 20+, and (for `play` and `tour`) Playwright with Chromium.
