# The Tinker and the Stolen Tick: build scripts

`adventure.json` is generated: **edit `build_adventure.py` and `parts/`, never the JSON.** `python3 scripts/make.py --help` lists every step; `make.py all` rebuilds everything from the raw pictures and takes and spends nothing.

| Script | Reads | Writes |
| --- | --- | --- |
| `build_adventure.py` | `parts/`, `sprites/*.json`, `backgrounds/floor_masks/`, `audio/`, `tools/sounds/footsteps/`, `audio/voice/voices.json`, `playthrough/route.json` | `adventure.json`: views, items, hints, passwords (states replayed from the route), secrets. `--no-passwords` builds without the route, `--help` says the rest |
| `parts/shared.py` | `sprites/jory.json` | what every room uses: the game grid (`G`, `BOX`), Jory's sets and poses, staged moments, sounds |
| `parts/green.py`, `parts/tower.py`, `parts/loft.py`, `parts/church.py`, `parts/cross.py`, `parts/bridge.py`, `parts/garden.py`, `parts/parlour.py` | | one room each: its things, people, dangers and hints |
| `parts/opening.py` | the sheets' sidecars | the narrated opening, the wake, seven o'clock, the win card |
| `build_blockouts.py` | | `backgrounds/raw/ref_<room>_layout.png`: colour blocks attached to a room's prompt for its layout |
| `make_pictures.py` | `prompts/*.txt` | the raw pictures (Gemini, one named picture a run, inside `caps.json`); never fetches one that exists |
| `build_rooms.py` | `backgrounds/raw/<view>.png` | `backgrounds/<view>.webp` and `backgrounds/source/<view>_low.png`, on the 480x270 grid; both clock faces set to 6:59 |
| `build_sprites.py` (with `walk_legs.py`) | `sprites/raw/`, `items/raw/` | every sprite with its sidecar, `sprites/jory.json`, `portraits/`, `items/` |
| `build_props.py` | the rooms and raw sheets | the props, the sign and label close-ups, `backgrounds/loft_theft.webp` |
| `build_floors.py` | | `backgrounds/floor_masks/<view>.png`, each proved against its traced floor |
| `make_audio.py` | `recorded_sfx.json`, `music.json`, `audio/source/` | every effect, bed, chime and music loop, mastered (the footsteps come from the shared library, copied by `build_adventure.py`) |
| `voice_batch.py` | `adventure.json`, `voice_tags.json` | `voice_takes.json`: each line's take, voice and tag, in the order to record |
| `hear.py` | clips | what a listener model hears in each (words, age, faults): the check for takes nobody has heard. `casting.json` holds the auditions |
| `mouths.py` | Jory's and the cast's sheets, `adventure.json` | every head shut and wide open at seven times its size, its mouth where the player draws it: look at it after any new pose |
| `fair_balls.py` | | where the juggler's six hang over the stopped fair, for `build_rooms.py`, `build_props.py` and `parts/opening.py` |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp`; `--spec` for `tools/cover-video.mjs` |
| `status.py` | the spend logs | `progress/status.json` |
| `make.py` | | runs them in order, checks, proves, plays, captures and packs |
| `playthrough/make_route.py` | | `playthrough/route.json`, the winning route (its `PASSWORD` notes mark where each code's state is taken) |
| `playthrough/hints.mjs` | `adventure.json`, `route.json` | nothing: prints the hint the game gives before every step of the route and of three orders players wander into |
| `playthrough/black_pan.mjs` | `adventure.json`, `route.json` | nothing: checks the game can be won from the Restore after walking out to the witch with a black pan (the route's own autosaves are the shared `tools/playthrough/restores.mjs`) |
| `playthrough/make_tour.py` | `adventure.json` (the passwords' states) | `playthrough/tour.json`: a shot of every room, deed, death and the win |
