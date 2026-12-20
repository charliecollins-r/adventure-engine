# Follow the Water: build scripts

`adventure.json` is generated: **edit `build_adventure.py`, never the JSON.** It is written with tools/advkit
(`tools/advkit/README.md`). Blackmarsh's `adventures/blackmarsh/scripts/README.md` is the full-size example.

Every picture was made by the agent through the Gemini API (`tools/advkit/imagegen.py`; each call, its prompt, its
references and its cost are in `prompts/pictures.json`). The game is pixel art on a 480x270 grid, sprites at
`scale: 2.0`: every picture is read on its own pixel grid (`tools/advkit/pixgrid.py`), one value per cell, never
averaged or resampled. Only voice is left for the owner, and only if they want to spend more credits (`runbook.json`).

| Command | What it does |
| --- | --- |
| `python3 scripts/make.py art` | `build_rooms.py`, `build_sprites.py`, `build_gully.py`, `build_floors.py`, in that order |
| `python3 scripts/make.py audio` | installs the recorded takes (`voice_takes.json`, `tools/advkit/voice.py`), then the sounds and music from `make_audio.py` and the intro's from `make_intro_audio.py` |
| `python3 scripts/make.py adventure` | rebuilds `adventure.json` from `build_adventure.py`, then the cover |
| `python3 scripts/make.py check` | the validator (0 errors expected) |
| `python3 scripts/make.py check --strict` | also: this README names every script, and `adventure.json` rebuilt in a temp dir matches the committed one |
| `python3 scripts/make.py showcase` | the validator's showcase bar and the Showcase Recipe checklist (the cover video fails until it is filmed) |
| `python3 scripts/make.py prove` | the soft-lock search to the win with the meters held full (`--ignore-meters`: 2.81 M states, exhaustive, 0 soft-locked, about 22 min; sound here because running low ends only in a collapse she gets up from or a warned death, and food lies on eleven screens) |
| `python3 scripts/make.py prove_meters` | the same with the meters on, in two segments at the one milestone (`setting.dev_skip` 0, safe water: `--milestones --order start,0`, two at a time, 3 GB heaps each): each caps at 6 M states (a lower bound), and more milestones don't help: the space is free roaming times the meters, whatever the goal |
| `python3 scripts/make.py runbook` | the owner's runbook from `runbook.json` (the remaining silent lines, on a credit go-ahead) |
| `python3 scripts/make.py play [dir]` | with the dev server running: checks the intro cinematic and its hand-off (`playthrough/intro.cjs`), plays `playthrough/route.json`, takes `playthrough/tour.json`, checks the footsteps land on the planted frames, lists the audio and every line |
| `python3 scripts/make.py pack` | `packages/follow-the-water.zip` (`tools/pack-adventure.mjs`, options in `pack.json`) |
| `python3 scripts/make.py all` | art, audio, adventure, check, prove, runbook |

Every script, what it reads and what it writes:

| Script | Reads | Writes |
| --- | --- | --- |
| `prompts/*.txt`, `prompts/pictures.json` | | every picture's prompt, and the log of every Gemini call (model, references in order, cost, what it is for); re-make one with the command at the top of `pictures.json` |
| `pose_guide.py` | | `sprites/raw/ref_pose_guide.png`: four mannequins (near limbs orange, far limbs purple) attached to the side-walk prompt |
| `build_rooms.py` | `backgrounds/raw/<room>.png` (Gemini's rooms, 1376x768 on a 2.865-pixel grid: the nine on the way, the win card, the opening's valley and its first scene `strip` (Flores at dawn, Dec 19 2026) and, since Dec 18 2026, the five side views `pool`, `swath`, `chicle`, `ruin`, `aguada`); the canopy's smoke edit (`backgrounds/edit_raw/canopy_smoke_mask.png` + `canopy_smoke_edit.png`, merged by `advkit.edits` before the grid is read) | `backgrounds/source/<room>_low.png` (480x270 game pixels) and `backgrounds/<room>.webp` (drawn back 4x) |
| `build_sprites.py` | `sprites/raw/*.png`, `items/raw/items.png` | Nell's idle, walk, talk and pose sheets (kneel, chop, mirror, torch, drink), the torch she carries (`sprites/torch_held.png`, cut from the torch pose, worn on her hand points: `nell.json` `hands`) (the far-leg walk frames made by trading the legs' colours, `walk_legs.py`), Don Tito and his portrait, the capuchin, the launch, the Cub in flight (the intro), the falling mirror, the item icons, the fires, butterflies, frog, fer-de-lance, the creatures read from one Gemini sheet (`sprites/raw/creatures.png`, `prompts/creatures.txt`: the canopy's toucan and its flight, the ridge's howlers (sit, roar), the falls' kingfisher on one tall pass-through sheet that dives and comes back (`kingfisher_dive.png`), the river's egrets and their flight (drawn in code), the crash's hummingbird, the swath's vulture perched and flying, the chicle grove's agouti and its run, the ruin's coatis walking, the pool's peccaries trotting), the reservoir crocodile at rest, lunging and its splash (`sprites/croc.png`, `croc_lunge.png`, `croc_splash.png`) the ruin stair's tumbling block (`sprites/stone_block.png`), the trodden lane at the foot of the crash and the fallen tops across it (`crash_path.png`, `lane_brush.png`) and the swath's mail sack (`sprites/mail_sack.png`, `items/mail_sack.png`) drawn pixel by pixel, one animation per death (`sprites/nell_<death>.png`: poisoned, sicken, slip, tumbling, slide, landed, swept, mired, bitten, dead_air, dry_out, staged from the death sheets `nell_sick`, `nell_slip`, `nell_flounder`, `snake_strike`, `vulture`), each with its sidecar (`advkit.sprites.save_sheet`), and `sprites/nell.json` (frame size, stride, mouth, poses) |
| `walk_legs.py` | (a module, imported by `build_sprites.py`) | `swap_legs()` / `paint_leg()`: the side walk's far-leg half made in code from the drawn near-leg half (the legs' colours traded by brightness rank, cloth and footwear apart; Halfmoon Ledge's method, made general, Dec 18 2026), so each leg leads in turn |
| `build_gully.py` | `sprites/raw/nell_gully.png` (one Gemini sheet, `prompts/nell_gully.txt`) | The gully crossing's sets, read on the sheet's own grid at her size: `nell_descend` (backing down the near bank on the line, `hands` anchors for the trail's tether), `nell_ford` (the wade, the stones Gemini drew under her boots dropped), `nell_climb` (the far bank's roots) and `nell_climb_line` (the same frames with `hands`: back up the near bank on the line), `nell_haul` (over the lip on one knee), `nell_brow`; and the hand line on the ground (`sprites/liana_laid.png`: two turns round the ceiba, the knot, down the bank, across the stream to a stake, drawn on the game grid) with `sprites/gully.json` (the knot, the tether's fixed end) |
| `build_floors.py` | the room paintings | `backgrounds/floor_masks/<room>.png` (each walking room's open ground in magenta, the five side views too, and `crash_uncut`, the crash room before the lane is cut, drawn as polygons minus what stands on it), proved against the traced floor |
| `lines.py` | | the hero's and the boatman's key lines by clip (the opening, the climax, the win), the narrator's close on the win card (`WIN_NARRATOR`; his opening lines are `INTRO_LINES` in `build_adventure.py`), the cast notes and the ranked voice plan, read by `build_adventure.py` and `make_audio.py` (Tito's lines are written where he says them, in `build_adventure.py`) |
| `build_adventure.py` | `lines.py`, `sprites/*.json`, the floor masks, `audio/voice/voices.json` | `adventure.json` (built on `tools/advkit`): the intro cinematic (`setting.intro_scenes`: the Cub over the valley, the crash, the crash room), rooms, objects, items, the meters, hints, poses on the hero's spot, stand spots snapped onto the floors |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp` (the card's cover: the crash as the game starts, `advkit.cover` `layout: "card"`); `--spec` for `tools/cover-video.mjs` |
| `make_audio.py` | `lines.py` | `audio/*.mp3`: effects, chimes, footsteps (`audio/steps/`), room beds (the side views' own since round 7: `ambient_swath`, `_chicle`, `_aguada`, `_ruin`), the stair's `stone_tumble.mp3`, the jungle, cave and finale music, and stand-in murmurs for lines with no recording |
| `make_intro_audio.py` | | `audio/intro_takeoff.mp3`, `intro_flight.mp3`, `intro_crash.mp3`, `intro_birds.mp3`, `intro_tick.mp3`: the intro cinematic's stand-in sounds (the Cub's run-up and climb out of Flores, then coming over the valley, coughing and dying, the crash, the birds, the cooling engine), timed to its scenes |
| `voice_takes.json` (read by `tools/advkit/voice.py`) | the raw takes in `audio/voice/source/` | `audio/voice/<clip>.mp3` (cut at the word timings, trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip), which `build_adventure.py` attaches by text |
| `runbook.json` (read by `tools/advkit/runbook.py`) | `adventure.json` | `RUNBOOK.md`: Nell's and Tito's silent lines, for a later voice budget |
| `make.py` | | runs the steps above |
| `playthrough/` | `route.json`, `tour.json` | thin wrappers over the shared `tools/playthrough/` harness (see its README); `intro.cjs` plays the intro cinematic in the browser (screenshots of its beats, its sounds, nothing of the game under it, about 11.5 s, Escape skips) |

Install: `pip install -r requirements.txt`, plus ffmpeg, Node 20+ and (for `play`) Playwright with Chromium.
