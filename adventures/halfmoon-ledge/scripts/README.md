# The Light at Halfmoon Ledge: build scripts

`adventure.json` is generated: **edit `build_adventure.py`, never the JSON.** It is written with tools/advkit
(`tools/advkit/README.md`). Blackmarsh's `adventures/blackmarsh/scripts/README.md` is the full-size example.

Every picture in this game was made by the agent through the Gemini API (`tools/advkit/imagegen.py`): the prompts
are in `prompts/`, the raw pictures are kept untouched in the `raw/` (and `edits/`) folders, each beside an
`imagegen-log.jsonl` that records every call and its cost. The scripts below turn the raws into game art on the
rooms' own 480x270 pixel grid (the house style, redrawn Dec 17 2026: the keeper's room drawn first from text as the
anchor, every other picture with it attached); nothing is resampled or averaged (`advkit.pixgrid`). Four screens up
the tower: the keeper's room, the watch room halfway up, the lamp room at the top and the gallery outside it.

| Command | What it does |
| --- | --- |
| `python3 scripts/make.py art` | runs the `ART` scripts in `make.py`, in order: the four rooms, the sprites and icons, the things that move, the opening's pictures, the floor masks |
| `python3 scripts/make.py audio` | installs Amos's recorded takes (`voice_takes.json`, `tools/advkit/voice.py`), then the sounds and music from `make_audio.py` |
| `python3 scripts/make.py adventure` | rebuilds `adventure.json` from `build_adventure.py`, then the cover |
| `python3 scripts/make.py check` | the validator (0 errors expected) |
| `python3 scripts/make.py check --strict` | also: this README names every script, `adventure.json` rebuilt in a temp dir matches the committed one, and `RUNBOOK.md` matches `runbook.json` (`tools/advkit/runbook.py --check`) |
| `python3 scripts/make.py showcase` | the validator's showcase bar and the Showcase Recipe checklist |
| `python3 scripts/make.py prove` | the soft-lock search to the win (exhaustive in well under a second) |
| `python3 scripts/make.py runbook` | `RUNBOOK.md` from `runbook.json` (only an optional step is left: the rest of Amos's lines) |
| `python3 scripts/make.py play [dir]` | with the dev server running: checks the opening cinematic (`playthrough/intro.cjs`), plays `playthrough/route.json`, takes `playthrough/tour.json`, checks the footsteps, lists the audio and every line, writes the walkthrough (`tools/playthrough/README.md`) |
| `python3 scripts/make.py pack` | `packages/halfmoon-ledge.zip` (`tools/pack-adventure.mjs`, options in `pack.json`) |
| `python3 scripts/make.py all` | art, audio, adventure, check, prove, runbook |

Every script, what it reads and what it writes:

| Script | Reads | Writes |
| --- | --- | --- |
| `prompts/*.txt` | | the Gemini prompts, one per picture: the 480x270 set (`room_480.txt` the anchor room, `lamp_room.txt`, `watch_room.txt`, `gallery.txt`, `ending_480.txt`, `keeper_model.txt`, `keeper_side_walk_480.txt`, `keeper_front_back_480.txt`, `keeper_poses.txt`, `cat_480.txt`, `items_480.txt`) and the 320x180 version's, kept for the record; `prompts/pictures.json` lists every picture with its prompt, references in order, model, aspect, cost and use; `python3 tools/advkit/imagegen.py make @scripts/prompts/<p>.txt <out> --ref ...` |
| `build_room.py` | `backgrounds/raw/room_480.png`, `lamp_room.png`, `watch_room.png`, `gallery.png`, `ending_480.png` | each room read on its own grid at 480x270 and drawn back 4x (`backgrounds/room.webp`, `lamp_room.webp`, `watch_room.webp`, `gallery.webp`, `ending.webp`), and its game pixels in `backgrounds/source/<room>_low.png` for the other scripts; Haskell's notice and the Regulation Fifteen stencil printed in code on the keeper's room; the lamp's Gemini flame painted out and a burnt stub stamped on its burner; the card's schooner turned to sail away and set into the sea, the bottom third of her hull under water |
| `build_sprites.py` | `sprites/raw/keeper_model.png`, `keeper_side_walk_480.png`, `keeper_front_back_480.png`, `keeper_poses.png`, `cat_480.png`, `items/raw/items_480.png` | the keeper's idle, walk, talk, kneel and pose sheets (`sprites/keeper_*.png`: the four kneels at the dish, tap (twice: the key, then the can under it), wick box and watch-room can, each a stoop, a kneel and his hands down on the thing with what he holds (frame 2, where the deed lands); the strike, pour and gale frames, the blast that throws him down; a sidecar `.json` beside each, `sprites/keeper.json` with the stride, mouth and each kneel's hand offset on the hands-down frame), Commodore's loaf, eating and leap, the props (`sprites/prop_*.png`: the scissors lying flat on the table and the matchbox drawn pixel by pixel, the kipper, the oil can on its side and Haskell's padlock from the icons, the empty plate), and the item icons (`items/*.png`) |
| `make_walk_pose_guide.py` | nothing | `sprites/raw/refs/ref_walk_pose_guide.png`: four mannequins (near limbs orange, far limbs purple) attached with `ref_identity_no_stride.png` to the side walk's prompt, so Gemini draws a near-leg stride and a pass; `build_sprites.py` makes the far-leg half by swapping the legs' tones |
| `build_idle_life.py` | `backgrounds/source/*_low.png` | `sprites/idle/` and `idle_life.json`, which `build_adventure.py` lays over the rooms: the stove's fire and the reading lamp downstairs; the schooner at each of her three distances in all four rooms' glass (night silhouettes; in the lamp room going about once the lamp is lit, `up_ship_away_*`); the stairwell's and the hatch's glow; the watch room's barometer needle shivering on the gusts and a moth at the spare chimneys; two gulls hanging on the gale over the ledge (they answer a Look); the lamp's states (the burner trimmed, the new wick, the flame), the lens lit and turning and the beam on the sea; the surf on the ledge outside |
| `build_intro.py` | `backgrounds/raw/ending_480.png` | the opening's and the payoff's pictures, no new Gemini call: `backgrounds/intro_sea.webp` (the win card's raw turned back an hour: the beam (found by its warmth, from the lantern's outline on) and the schooner taken out with `advkit.edits.patch_fill`, whole pixels copied from clear sky and sea at the same height, the rail kept in front; the lantern's glass dark inside its frame, sea fog dithered over the horizon), `sprites/intro_schooner.png` (her night silhouette at half size, her stern lantern lit, two frames), `backgrounds/intro_sea_lit.webp` (the same filled shot with the lamp lit and its beam drawn back from the lantern's outline as a wedge: the opening's first scene, the payoff and the card's cover), `sprites/intro_schooner_lit.png` (her full size, gold in the beam), `sprites/intro_sea_band.png` and `intro_sea_band_lit.png` (each shot's own sea from her waterline down, drawn in front of her so the bottom third of her hull is under water) and `sprites/intro.json` (their sizes and spots). The opening's landing scene uses the room's own objects (`build_adventure.py` `_landing`) |
| `build_floors.py` | `backgrounds/room.webp`, `watch_room.webp`, `lamp_room.webp`, `gallery.webp` | `backgrounds/floor_masks/<view>.png` (each floor in magenta, flood-filled from seeds with the furniture, the stair, the hatch, the stairwell and the gallery rail boxed out from top to base), proved against the traced floor |
| `lines.py` | | Amos's voiced lines by clip (the opening, the key, the cat, the win), read by `build_adventure.py` and `make_audio.py` |
| `build_adventure.py` | `lines.py`, the sprites' sidecars, `idle_life.json`, the floor mask, `audio/voice/voices.json` | `adventure.json` (built on `tools/advkit`) |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp` (the card's cover: the opening's first shot, the tower lit over the storm, a painting panel, `advkit.cover` `layout: "card"`); `--spec` for `tools/cover-video.mjs`, which films its hover loop (`covers/cover_live.mp4`/`.webm`) in that opening scene played alone |
| `make_audio.py` | `lines.py` | `audio/*.mp3`: the effects (pour, padlock, cat, the matchbox's hiss, stairs, the snip, the gallery door, the lamp, the blast), chimes, footsteps on boards (`audio/steps/`), each room's own storm bed (`ambient_room`, `ambient_watch`, `ambient_lamp`, `ambient_gallery`; no thunder), the theme and the D-major finale; a murmur stand-in in `audio/voice/standin/` for any voiced line not yet recorded |
| `voice_takes.json` (read by `tools/advkit/voice.py`) | the raw takes in `audio/voice/source/` | `audio/voice/<clip>.mp3` (trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip), which `build_adventure.py` attaches by text |
| `runbook.json` (read by `tools/advkit/runbook.py`) | the adventure | `RUNBOOK.md`: what is left for a person (nothing required) |
| `make.py` | | runs the steps above |
| `sprites/raw/refs/` | | the try-out picture `keeper_side.png` was drawn against, with its log row |
| `playthrough/` | `route.json`, `tour.json` | the winning route and the tour of every state, for the shared `tools/playthrough/` harness; `intro.cjs` plays the opening cinematic in the browser (`node scripts/playthrough/intro.cjs [shots-dir] --base <dev server>`: screenshots of its beats and the narrator's lines, its sounds, nothing of the game under it, 20-30 s, Escape skips) |

Install: `pip install -r requirements.txt`, plus ffmpeg, Node 20+ and (for `play`) Playwright with Chromium.
