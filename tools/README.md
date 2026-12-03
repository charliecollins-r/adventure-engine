# tools/

Command-line tools for builders. Run them from the repository root. Node tools need Node 20+ (`npm install` in
`client/` first: the validator and the soft-lock search bundle the real engine from there); the browser checks also
need the dev server (`cd client && npm run dev`) and Playwright with Chromium. Python tools need Python 3.10+, NumPy,
Pillow (and SciPy for advkit), and ffmpeg for anything that makes sound.

## Check and prove a scenario

| Tool | What it does | Usual command |
| --- | --- | --- |
| `validate-scenario.mjs` | Lints a scenario for mistakes that parse fine but break play: duplicate keys, unknown ids, `use_item` without an item, missing or git-ignored files, off-screen pickups, masked hints, unused files | `node tools/validate-scenario.mjs scenarios/<id>/scenario.json` |
| `softlock-search.mjs` | Explores every reachable game state with the real engine; reports soft-locks, deaths and the shortest win (`--from-dev-skip` to start a milestone from a `setting.dev_skip` shortcut). Tests: `node --test tools/test/softlock-search.test.mjs` | `node tools/softlock-search.mjs scenarios/<id>/scenario.json --goal win` |
| `puzzle-graph.mjs` | The main puzzle chain, back from the win, as a Mermaid chart (`--all` for every step) | `node tools/puzzle-graph.mjs scenarios/<id>/scenario.json --out puzzle-graph.md` |
| `preview-hotspots.mjs` | Draws a view (or a raw new painting, `--image`) at 960x540 with every hotspot, sprite anchor, floor and character footprint on it (`--grid`, `--floor`, `--ghosts`, `--clean`) | `node tools/preview-hotspots.mjs scenarios/<id>/scenario.json <view_id> --out /tmp/view.png` |
| `arrival-spots.mjs` | Fills `set_view.at` for every door into a walking view, so the hero arrives by the door that leads back | `node tools/arrival-spots.mjs scenarios/<id>/scenario.json --write` |

## Start, build and package

| Tool | What it does | Usual command |
| --- | --- | --- |
| `new-scenario.mjs` | Scaffolds `scenarios/<id>/` with a winnable one-room adventure, `design.md` and the manifest entry; `--generated` adds a script-built package on advkit | `node tools/new-scenario.mjs <id> --title "My Adventure" [--generated]` |
| `advkit/` | The shared, tested Python build kit for scenario scripts: JSON helpers, the sprite pipeline, cover collages; see `advkit/README.md`. Tests: `python3 -m pytest tools/advkit` | `from advkit.scenario import *` in `scenarios/<id>/scripts/build_scenario.py` |
| `pack-scenario.mjs` | Packs a scenario into an adventure package (`packages/<id>.zip`): scenario.json, every file it uses, design.md and credits; validator-gated, PNG copies shrunk without changing a pixel, size budget | `node tools/pack-scenario.mjs scenarios/<id>` |
| `optimize-png.py` | The PNG shrinker `pack-scenario.mjs` runs on the packed copies (never on the repo's files) | run by `pack-scenario.mjs` |
| `scenario-files.mjs` | Library: which files a scenario references or leaves unused (shared by the packer and the validator) | imported, not run |
| `check-package-in-browser.cjs` | Opens a package in the running app like a player and checks it plays from the package alone | `node tools/check-package-in-browser.cjs packages/<id>.zip [--drop]` |
| `check-talk-overlay-in-browser.cjs` | Opens a package and checks a `talk_overlay` mouth patch follows a voiced line | `node tools/check-talk-overlay-in-browser.cjs packages/<id>.zip` |
| `playthrough/` | The shared review harness: plays a scenario's winning route with a screenshot per step, photographs every room in every state, lists every sound and line, writes the walkthrough; see `playthrough/README.md` | `node tools/playthrough/play.cjs <id> /tmp/play` |

## Art

| Tool | What it does | Usual command |
| --- | --- | --- |
| `process-chromakey-sprite.mjs` | Keys a pure-blue (#0000FF) sprite strip, despills the edges and trims each frame | `node tools/process-chromakey-sprite.mjs in.png --cols N --padding 0 --threshold 110` |
| `splice-sprites.mjs` | Splits a sprite sheet into frames, or prints a `character` config for it | `node tools/splice-sprites.mjs sheet.png --cols N --rows N --fw W --fh H [--config]` |

See [docs/ART_GUIDE.md](../docs/ART_GUIDE.md) for prompts, sizing and placement.

## Sound and voices

| Tool | What it does | Usual command |
| --- | --- | --- |
| `chiptune.py` | Renders a song written as JSON with AdLib-style FM voices to a seamlessly looping MP3 at an exact loudness | `python3 tools/chiptune.py song.json out.mp3` |
| `sfx.py` | Stand-in effects and room beds from code (clanks, slams, drips, wind, stings, footsteps), placing real recordings and mastering | `from advkit import sfx` (or import `tools/sfx.py`) |
| `generate-voiceover.mjs` | Batch text-to-speech for a scenario's lines through the ElevenLabs API (`ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`) | `node tools/generate-voiceover.mjs scenarios/<id> --dry-run` |
| `generate-intro-speech.mjs` | Voices unvoiced `setting.intro_scenes` lines with ElevenLabs and writes the paths back | `node tools/generate-intro-speech.mjs scenarios/<id> --voice <voice_id> --dry-run` |

The showcase scenarios record their voices one take per line through the ElevenLabs connector and install them with
their own scripts (for example `scenarios/isolation/scripts/install_voice.py`); the agent guide,
`.claude/skills/scenario-builder/SKILL.md` → Sound and Voices, describes the method.
