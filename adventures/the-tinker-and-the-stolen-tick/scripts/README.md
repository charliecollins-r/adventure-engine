# The Tinker and the Stolen Tick: build scripts

`adventure.json` is generated: **edit `build_adventure.py`, never the JSON.** It is written with tools/advkit
(`tools/advkit/README.md`). Halfmoon Ledge's `adventures/halfmoon-ledge/scripts/README.md` and Follow the Water's are
the full-size examples.

The house style is in from the first build on stand-ins drawn and synthesised by code on the 480x270 game grid (four
plain rooms, a plain hero, chimes, footsteps, music, murmured lines, a narrated opening), so the game walks, talks and
can be judged at once. `runbook.json` lists every real picture and voice still to make; the agent makes them itself
(`make.py pictures` through the Gemini API, `make.py voices` through the ElevenLabs API) within the caps the approved
concept doc set (`caps.json`), and each arrival replaces its stand-in.

| Command | What it does |
| --- | --- |
| `python3 scripts/make.py art` | runs the `ART` scripts in `make.py`, in order: the stand-ins, the rooms on the game grid, the floor masks, the idle life (add each art script there and here) |
| `python3 scripts/make.py pictures [id]` | the next open picture step of `runbook.json` (or the one named), its `{{SLOTS}}` filled from `prompts/slots.json`, drawn through `tools/advkit/imagegen.py` within `caps.json` `pictures_usd`; one at a time, so each is looked at before the next |
| `python3 scripts/make.py voices` | every voice step with a `voice_id` (the casting's pick; the narrator is David): its lines added to `voice_takes.json` and recorded through `tools/advkit/voicegen.py` within `caps.json` `voice_credits` |
| `python3 scripts/make.py audio` | installs recorded takes (`voice_takes.json`, `tools/advkit/voice.py`), then stand-in sounds, music and murmurs from `make_audio.py` |
| `python3 scripts/make.py adventure` | rebuilds `adventure.json` from `build_adventure.py`, then the cover |
| `python3 scripts/make.py check` | the validator (0 errors expected), pixel art, runbook coverage, edge copies once the rooms are real |
| `python3 scripts/make.py check --strict` | also: this README names every script, `adventure.json` rebuilt in a temp dir matches the committed one, `RUNBOOK.md` matches `runbook.json` |
| `python3 scripts/make.py showcase` | the validator's showcase bar and the Showcase Recipe checklist (only the cover video fails until it is filmed) |
| `python3 scripts/make.py prove` | the soft-lock search to the win (a win that types a keypad code gets a note: prove the clue's flag too) |
| `python3 scripts/make.py runbook` | `RUNBOOK.md` from `runbook.json` (`tools/advkit/runbook.py`): what is still a stand-in, each step complete |
| `python3 scripts/make.py play [dir]` | with the dev server running: plays `playthrough/route.json` with the real mouse, takes `playthrough/tour.json`, times the opening, checks the items bar, the footsteps, the audio and every line, writes the walkthrough (the shared harness, `tools/playthrough/README.md`) |
| `python3 scripts/make.py capture <N>` | a review round's material in `playthrough-out/the-tinker-and-the-stolen-tick/round-N/` (the agent guide's Dark Factory → The loop) |
| `python3 scripts/make.py pack` | `packages/the-tinker-and-the-stolen-tick.zip` (`tools/pack-adventure.mjs`, options in `pack.json`); a Steam Workshop item is published from it with `tools/publish-workshop.mjs` |
| `python3 scripts/make.py all` | art, audio, adventure, check, prove, runbook |

Every script, what it reads and what it writes (add a row for each art or sound script you write):

| Script | Reads | Writes |
| --- | --- | --- |
| `build_standins.py` | `sprites/raw/hero_idle_raw.png` and `backgrounds/raw/room.png` once drawn | `sprites/standin/` (the hero's idle, walk and talk sheets + `hero.json`, the open door and gate, the crow), `backgrounds/standin/` (four rooms on the game grid), `backgrounds/raw/pixel_size_ref.png`, `backgrounds/raw/anchor.png`, `sprites/raw/walk_guide.png` and `sprites/raw/hero_model.png` (attached by the runbook's steps) |
| `build_rooms.py` | `backgrounds/raw/<view>.png` (Gemini's pictures) | `backgrounds/source/<view>_low.png` (480x270 game pixels) and `backgrounds/<view>.webp` (4x, hard pixels); refuses a room off the anchor's grid |
| `build_floors.py` | each room's picture (`backgrounds/<view>.webp`, else the stand-in) | `backgrounds/floor_masks/<view>.png` (the floor in magenta), proved against the traced floor |
| `build_idle_life.py` | | `sprites/idle/` (dust, pollen) and `idle_life.json`, which `build_adventure.py` lays over the rooms |
| `lines.py` | | every voiced line by clip (the hero's opening, payoffs and win; the narrator's opening, death card and closing), read by `build_adventure.py` and `make_audio.py` |
| `build_adventure.py` | `lines.py`, `sprites/standin/hero.json` (and `sprites/hero.json` for real sheets), the floor masks, `audio/voice/voices.json`, `playthrough/route.json` (the password's state) | `adventure.json` (built on `tools/advkit`) |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp` (`advkit.cover.room_as_played`); `--spec` for `tools/cover-video.mjs` |
| `make_audio.py` | `lines.py` | `audio/*.mp3`: effects, chimes, footsteps (`audio/steps/`), room bed, music, and stand-in murmurs (`audio/voice/standin/`) |
| `voice_takes.json` (read by `tools/advkit/voicegen.py` and `tools/advkit/voice.py`) | raw takes in `audio/voice/source/` | the takes recorded, then `audio/voice/<clip>.mp3` (trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip), which `build_adventure.py` attaches by text |
| `runbook.json` (read by `tools/advkit/runbook.py` and `make.py pictures`/`voices`) | the pictures and the adventure it names | true-size references, `RUNBOOK.md`; a step drops out once its `done_when` file exists |
| `caps.json` | | the spending caps from the approved concept doc (`pictures_usd`, `voice_credits`, `music_credits`); 0 until it is approved, and nothing is spent while they are 0 |
| `prompts/slots.json` | | the theme's words for the house-style templates' `{{SLOTS}}` (ART_GUIDE → The House Style) |
| `make.py` | | runs the steps above |
| `playthrough/` | `route.json`, `tour.json` | thin wrappers over the shared `tools/playthrough/` harness (see its README) |

Install: `pip install -r requirements.txt`, plus ffmpeg, Node 20+ and (for `play` and `capture`) Playwright with Chromium.
