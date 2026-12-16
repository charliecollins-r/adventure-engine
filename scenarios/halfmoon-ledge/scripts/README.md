# The Light at Halfmoon Ledge: build scripts

`scenario.json` is generated: **edit `build_scenario.py`, never the JSON.** It is written with tools/advkit
(`tools/advkit/README.md`). Blackmarsh's `scenarios/blackmarsh/scripts/README.md` is the full-size example.

Every picture in this game was made by the agent through the Gemini API (`tools/advkit/imagegen.py`): the prompts
are in `prompts/`, the raw pictures are kept untouched in the `raw/` (and `edits/`) folders, each beside an
`imagegen-log.jsonl` that records every call and its cost. The scripts below turn the raws into game art on the
room's own 320x180 pixel grid; nothing is resampled or averaged (`advkit.pixgrid`).

| Command | What it does |
| --- | --- |
| `python3 scripts/make.py art` | runs the `ART` scripts in `make.py`, in order: the room, the sprites and icons, the things that move, the floor mask |
| `python3 scripts/make.py audio` | installs Amos's recorded takes (`voice_takes.json`, `tools/advkit/voice.py`), then the sounds and music from `make_audio.py` |
| `python3 scripts/make.py scenario` | rebuilds `scenario.json` from `build_scenario.py`, then the cover |
| `python3 scripts/make.py check` | the validator (0 errors expected) |
| `python3 scripts/make.py check --strict` | also: this README names every script, `scenario.json` rebuilt in a temp dir matches the committed one, and `RUNBOOK.md` matches `runbook.json` (`tools/advkit/runbook.py --check`) |
| `python3 scripts/make.py showcase` | the validator's showcase bar and the Showcase Recipe checklist |
| `python3 scripts/make.py prove` | the soft-lock search to the win (exhaustive in well under a second) |
| `python3 scripts/make.py runbook` | `RUNBOOK.md` from `runbook.json` (only an optional step is left: the rest of Amos's lines) |
| `python3 scripts/make.py play [dir]` | with the dev server running: checks the opening cinematic (`playthrough/intro.cjs`), plays `playthrough/route.json`, takes `playthrough/tour.json`, checks the footsteps, lists the audio and every line, writes the walkthrough (`tools/playthrough/README.md`) |
| `python3 scripts/make.py pack` | `packages/halfmoon-ledge.zip` (`tools/pack-scenario.mjs`, options in `pack.json`) |
| `python3 scripts/make.py all` | art, audio, scenario, check, prove, runbook |

Every script, what it reads and what it writes:

| Script | Reads | Writes |
| --- | --- | --- |
| `prompts/*.txt` | | the Gemini prompts, one per picture (`room_320.txt` the room, `window_sky_edit.txt` its one mask edit, `keeper_*.txt` the keeper's sheets, `cat_b.txt`, `items.txt`, `ending_b.txt`; `tryout_room.txt` and the superseded `room.txt`, `ending.txt`, `keeper_kneel.txt`, `cat.txt` kept for the record); `prompts/pictures.json` lists every picture with its prompt, references in order, model, aspect and cost; `python3 tools/advkit/imagegen.py make @scripts/prompts/<p>.txt <out> --ref ...` |
| `build_room.py` | `backgrounds/raw/room_b.png`, `backgrounds/edits/window_sky_edit.png` + `window_sky_mask.png`, `backgrounds/raw/ending_b.png` | `backgrounds/room.webp` (only the masked sky merged from the edit, read on the room's own grid at 320x180, drawn back 6x), `backgrounds/source/room_low.png` (the 320x180 game pixels the other scripts read), `backgrounds/ending.webp` (the win card's picture, the schooner inpainted and turned away from the tower); Haskell's notice and the oil butt's Regulation Fifteen stencil (REG over 15) printed in code on `room_low` |
| `build_sprites.py` | `sprites/raw/keeper_side.png`, `keeper_side_walk.png`, `keeper_front_back.png`, `keeper_reach.png`, `cat_b.png`, `items/raw/items.png` | the keeper's idle, walk, talk and reach sheets (`sprites/keeper_*.png`, a sidecar `.json` beside each, `sprites/keeper.json` with the stride, mouth and each reach's hand offset), Commodore's loaf, eating and leap (the floor ones read at the step that makes him 34 pixels long, the loaf's size), the props laid in the room (`sprites/prop_*.png`: the scissors, the kipper and the oil can, on its side, from the icons; the matchbox and Haskell's padlock drawn pixel by pixel), and the item icons (`items/*.png`) |
| `make_walk_pose_guide.py` | nothing | `sprites/raw/refs/ref_walk_pose_guide.png`: four mannequins (near limbs orange, far limbs purple) attached with `ref_identity_no_stride.png` to the side walk's prompt, so Gemini draws a near-leg stride and a pass; `build_sprites.py` makes the far-leg half by swapping the legs' tones |
| `build_idle_life.py` | `backgrounds/source/room_low.png` | `sprites/idle/` (the stove's fire, the reading lamp's flicker, the schooner on the swell at each of its three distances, drawn as night silhouettes, and going about once the lamp is lit (`ship_away_*`), the beam's wedge sweeping the sea in the window, and the spiral's near rail, cut from the painting, in front of him while he climbs) and `idle_life.json`, which `build_scenario.py` lays over the room |
| `build_intro.py` | `backgrounds/raw/ending_b.png` | the opening's and the payoff's pictures, no new Gemini call: `backgrounds/intro_sea.webp` (the win card's raw turned back an hour: the beam taken out of the sky by matching each beam pixel to the sky on its row, the lantern's glass dark, sea fog dithered over the horizon, the schooner cut out), `sprites/intro_schooner.png` (her night silhouette at half size, her stern lantern lit, two frames), `backgrounds/intro_sea_lit.webp` (the same shot with the lamp lit and the beam drawn back along the raw's own edges, for the `lamp_lit` cutscene), `sprites/intro_schooner_lit.png` (her full size, gold in the beam, mirrored to sail away) and `sprites/intro.json` (their frame sizes). The opening's landing scene uses the room's own objects (`build_scenario.py` `_landing`) |
| `build_floors.py` | `backgrounds/room.webp` | `backgrounds/floor_masks/room.png` (the floor in magenta, flood-filled from seeds with the furniture boxed out), proved against the traced floor |
| `lines.py` | | Amos's voiced lines by clip (the opening, the key, the cat, the win), read by `build_scenario.py` and `make_audio.py` |
| `build_scenario.py` | `lines.py`, the sprites' sidecars, `idle_life.json`, the floor mask, `audio/voice/voices.json` | `scenario.json` (built on `tools/advkit`) |
| `build_cover.py` | `scenario.json` and its pictures | `covers/cover.webp` (the card's cover: the first room as the game starts, `advkit.cover` `layout: "card"`); `--spec` for `tools/cover-video.mjs` |
| `make_audio.py` | `lines.py` | `audio/*.mp3`: the effects (pour, padlock, cat, the matchbox's hiss, stairs, the lamp, the blast), chimes, footsteps on boards (`audio/steps/`), the storm bed (no thunder), the theme and the D-major finale; a murmur stand-in in `audio/voice/standin/` for any voiced line not yet recorded |
| `voice_takes.json` (read by `tools/advkit/voice.py`) | the raw takes in `audio/voice/source/` | `audio/voice/<clip>.mp3` (trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip), which `build_scenario.py` attaches by text |
| `runbook.json` (read by `tools/advkit/runbook.py`) | the scenario | `RUNBOOK.md`: what is left for a person (nothing required) |
| `make.py` | | runs the steps above |
| `sprites/raw/refs/` | | the try-out picture `keeper_side.png` was drawn against, with its log row |
| `playthrough/` | `route.json`, `tour.json` | the winning route and the tour of every state, for the shared `tools/playthrough/` harness; `intro.cjs` plays the opening cinematic in the browser (`node scripts/playthrough/intro.cjs [shots-dir] --base <dev server>`: screenshots of its beats, its sounds, nothing of the game under it, under 12.5 s, Escape skips) |

Install: `pip install -r requirements.txt`, plus ffmpeg, Node 20+ and (for `play`) Playwright with Chromium.
