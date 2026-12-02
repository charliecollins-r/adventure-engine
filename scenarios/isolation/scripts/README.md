# Isolation: build scripts

Everything in this scenario is made by these scripts from the raw material in `backgrounds/raw/`, `backgrounds/edits/`,
`sprites/raw/` and `audio/source/` (the owner's Gemini pictures and the CC0 recordings, kept exactly as they arrived).
Re-run them after any change; they always produce the same files. `scenario.json` is generated too: **edit
`build_scenario.py`, never the JSON.**

## One command

```bash
python3 scenarios/isolation/scripts/make.py all     # everything below except play, in order
python3 scenarios/isolation/scripts/make.py check   # quick: validator, puzzle graph (after any script change)
```

Steps (run in this order whatever order you name them): `art`, `audio`, `scenario`, `check`, `prove`, `play [dir]`.
Install first: `pip install -r scenarios/isolation/requirements.txt`, plus ffmpeg, Node 20+ and (for `play`)
Playwright with Chromium.

## What each script does

| Step | Script | Reads | Writes |
| --- | --- | --- | --- |
| art | `build_backgrounds.py` | `backgrounds/raw/*_raw.webp`, `backgrounds/edits/` | `backgrounds/<room>.webp`: 384x216 game pixels, 48 colours, drawn 5x; `MERGES` takes a box from a mask edit, `ERASE` paints out what a sprite replaces |
| art | `build_state_sprites.py` | the rooms' raw pictures and `backgrounds/edits/` | `sprites/<state>.png`: the after-state of each mask edit (an open grille, the dummy, the open gate) |
| art | `build_gus.py` | `sprites/raw/gus_*` | Gus's sheets: idle, walk, talk and every pose |
| art | `build_people.py` | `sprites/raw/preacher_raw`, `faces_raw` | Preacher in the yard, the faces at the door window |
| art | `build_props.py` | `sprites/raw/*` (props, people, icons) | Dunleavy behind the gate, the camera, drone, sock, tray, shower fan and drips, shelf items, the chow hall people, `items/*.png` icons |
| audio | `make_audio.py` | `audio/source/`, `audio/songs/*.json` | room beds, effects and music (recipes in `tools/sfx.py`, music by `tools/chiptune.py`) |
| scenario | `build_scenario.py` | the frame sizes the art scripts print | `scenario.json` |
| check | `tools/validate-scenario.mjs`, `tools/puzzle-graph.mjs` | `scenario.json` | 0 errors and 0 warnings expected; `puzzle-graph.md` (the main chain as a Mermaid chart) |
| prove | `tools/softlock-search.mjs` | `scenario.json` | the four milestones below, each exhaustive, 0 soft-locked |
| play | `playthrough/play.cjs`, `tour.cjs`, `audio_facts.py`, `walkthrough.py` | `playthrough/route.json`, `tour.json` | a playthrough log with screenshots, a tour of every room and state, the audio facts, `walkthrough.md` |

## Proving it can be finished

The whole game is too big for one exhaustive search (it passes 13 GB), so it is proven in four milestones, three of
them starting from a `setting.dev_skip` shortcut. A goal needs a value (`flag:bribed=true`, not `flag:bribed`).

```bash
N="node --max-old-space-size=13000 tools/softlock-search.mjs scenarios/isolation/scenario.json --max 7000000"
$N --exclude chow --goal flag:kite_read=true                    # the start to the kite read
$N --from-dev-skip --dev-skip 2 --goal flag:order_sent=true     # "Skip: kite read" to the order sent
$N --from-dev-skip --dev-skip 1 --goal flag:bribed=true         # "Skip: plan sent" to Dunleavy bribed
$N --from-dev-skip --dev-skip 0 --goal win                      # "Skip: drop day" to the win
```

If a change of flags breaks a shortcut, fix the shortcut in `build_scenario.py` (`dev_skip`). Remove `dev_skip`
before release.

## The playthrough (what the review panel reads)

With the dev server running (`cd client && npm run dev`): `make.py play <dir>` plays `playthrough/route.json` through
the real game (every action, line and a screenshot), takes the tour in `playthrough/tour.json`, lists the audio, and
regenerates `walkthrough.md` from the run. The route must end in the win with 0 route errors.

## Layout edits

The visual editor's Floor tab can't save into this scenario (its JSON is generated): draw the floor in the editor, press
**Copy JSON**, and put the points in the view's `walk_area` in `build_scenario.py`. (Save is refused for scenarios with a
generator, because the next build would wipe the edit.)
