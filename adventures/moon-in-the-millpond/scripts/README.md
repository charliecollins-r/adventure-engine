# The Moon Fell in the Millpond: build scripts

`adventure.json` is generated: **edit `build_adventure.py`, never the JSON.** It is written with tools/advkit
(`tools/advkit/README.md`). Blackmarsh's `adventures/blackmarsh/scripts/README.md` is the full-size example.

Every picture in this game was made by the agent through the Gemini API (`tools/advkit/imagegen.py`): the prompts
are in `prompts/`, the raw pictures are kept untouched in the `raw/` folders, each beside an `imagegen-log.jsonl`
that records every call and its cost. The game was first drawn on a 320x180 grid (ten calls, $0.61) and redrawn on
Dec 16 2026 at Follow the Water's 480x270 density (ten calls, $0.67, listed in `prompts/pictures.json`): the pond was
drawn first, from text with only a true 480x270 room attached for its pixel size, and every other picture with the pond
(or a Tamsin drawn from it) attached, so all of them came back on the same 2.865-pixel grid. Two more screens, Mister
Hob's bee garden and the mill race, were drawn on Dec 17 2026 the same way, the pond attached (three calls with the owl
and hedgehog's sheet, $0.20). The scripts below turn the raws into game art on that 480x270 grid; nothing is resampled
or averaged (`advkit.pixgrid`).

| Command | What it does |
| --- | --- |
| `python3 scripts/make.py art` | runs the `ART` scripts in `make.py`, in order: the rooms, the sprites and icons, the things that move, the floor masks |
| `python3 scripts/make.py audio` | installs the recorded takes (`voice_takes.json`, `tools/advkit/voice.py`), then the sounds and music from `make_audio.py` |
| `python3 scripts/make.py adventure` | rebuilds `adventure.json` from `build_adventure.py`, then the cover (every thing she takes, the honey, loaf, grater, ladle and sieve, is `TAKE()`: her reach or crouch from the spot that puts the hand point in `sprites/tamsin.json` on it, the item on the pose's second half) |
| `python3 scripts/make.py check` | the validator (0 errors expected) and the runbook's coverage |
| `python3 scripts/make.py check --strict` | also: this README names every script, and `adventure.json` rebuilt in a temp dir matches the committed one |
| `python3 scripts/make.py showcase` | the validator's showcase bar and the Showcase Recipe checklist |
| `python3 scripts/make.py prove` | the soft-lock search to the win (exhaustive in under a second) |
| `python3 scripts/make.py runbook` | `RUNBOOK.md` from `runbook.json` (only an optional step is left: the rest of the lines) |
| `python3 scripts/make.py play [dir]` | with the dev server running: plays `playthrough/route.json`, takes `playthrough/tour.json`, checks the footsteps, lists the audio and every line, writes the walkthrough (`tools/playthrough/README.md`) |
| `python3 scripts/make.py pack` | `packages/moon-in-the-millpond.zip` (`tools/pack-adventure.mjs`, options in `pack.json`) |
| `python3 scripts/make.py all` | art, audio, adventure, check, prove, runbook |

Every script, what it reads and what it writes:

| Script | Reads | Writes |
| --- | --- | --- |
| `build_refs.py` | | the reference pictures attached to the first prompts, drawn in code before any picture was made: `backgrounds/raw/refs/pond_blockout.png`, `mill_blockout.png`, `garden_blockout.png` and `race_blockout.png` (each room's layout as flat 480x270 blocks drawn 4x, so Gemini paints every hotspot where the generator expects it), `sprites/raw/refs/walk_guide.png` (a two-tone stick figure for the walk, 120 game pixels tall: the near leg light, the far leg dark); `backgrounds/raw/refs/grid_480.png` (Blackmarsh's cell, a true 480x270 grid, attached to the pond for its pixel size only) is copied, not drawn. Tamsin's sheets attach her model sheet, `sprites/raw/nell_style/tamsin_model.png` since Dec 22 2026 (drawn with Follow the Water's `nell_model.png` attached; the Dec 17 model, `sprites/raw/tamsin_model.png`, and her Dec 17 sheets stay in `sprites/raw/`; the first set of sheets and their identity frame are kept in `sprites/raw/source/v1/`) |
| `prompts/*.txt` | | the Gemini prompts, one per picture (`pond.txt`, `mill.txt`, `ending.txt`, `ending_tamsin.txt` (the win card's girl repainted in her new look, a magenta-mask edit), `garden.txt`, `race.txt` and `owl_hedgehog.txt` (the two screens added on Dec 17 2026 and their creatures), `tamsin_model.txt`, `tamsin_reach.txt`, `tamsin_side.txt`, `tamsin_front_back.txt`, `tamsin_poses.txt`, `moon_frog.txt`, `heron_miller.txt`, `items.txt`); `prompts/pictures.json` lists every picture with its prompt, references in order, model, aspect and cost |
| `build_room.py` | `backgrounds/raw/pond.png`, `mill.png`, `garden.png`, `race.png`, `ending.png` | `backgrounds/pond.webp`, `mill.webp`, `garden.webp`, `race.webp` (each read on its own grid at 480x270, drawn back 4x), `backgrounds/source/<room>_low.png` (the game pixels), `backgrounds/ending.webp` (the win card's picture); the heron's notice printed in code on the signpost |
| `build_sprites.py` | `sprites/raw/nell_style/tamsin_side.png`, `tamsin_front_back.png`, `tamsin_poses.png` (Tamsin in Follow the Water's style at a child's 80 game pixels since Dec 22 2026; her red headband painted out in code, `unband()`, and her toward and away rows walked in code from her standing frames, `walk_legs.straight_walk`), `moon_frog.png`, `heron_miller.png`, `items/raw/items.png` (the icons, props and buckets on one sheet) | Tamsin's idle, walk and talk sheets with head anchors for the nightcap, her crouch, reach and singing poses with and without the cap (`sprites/tamsin_*.png`, a sidecar `.json` beside each, `sprites/tamsin.json` with the stride, mouth, hand offsets and cap pivot), the Moon (whole, and sunk to her chins), the frog, the heron, Mister Hob (snoring, sneezing, bare-headed), the nightcap as she wears it (stretched over her hair) and at Mister Hob's size (`nightcap_hob.png`, its flight and her catch), the props laid in the rooms (`sprites/prop_*.png`), the item icons (`items/*.png`) and the speakers' portraits (`portraits/`) |
| `walk_legs.py` | (a module, imported by `build_sprites.py`; As Big as It Looks' copy) | `straight_walk()` (a walk toward or away made from a standing frame), `swap_legs()` / `paint_leg()`: the side walk's far-leg half made in code from the drawn near-leg half (the legs' colours traded by brightness rank, cloth and footwear apart; Halfmoon Ledge's method, made general, Dec 18 2026), so each leg leads in turn |
| `build_deaths.py` | `sprites/tamsin_idle.png` | The deaths' little pictures, drawn in code: Tamsin's `tumble` set (her own idle frame turned a quarter: thrown over, coming down at the water, gone) and a one-shot `splash` (spray, then a spreading ring), `sprites/tamsin_tumble.png`, `sprites/splash.png` and their sidecars |
| `build_night_life.py` | `sprites/raw/owl_hedgehog.png`, `backgrounds/source/race_low.png` | the life in the two rooms added on Dec 17 2026: the owl on the garden's apple branch (blinking, looking away) and the hedgehog by the race's ferns, read off one Gemini sheet (`prompts/owl_hedgehog.txt`, the garden attached) at their game sizes (`sprites/owl.png`, `sprites/hedgehog.png`); the weir's white water and the race's foam shimmering, read off the race's own pixels (`sprites/idle/weir_water.png`, `race_foam.png`); `night_life.json`, which `build_adventure.py` lays over the race |
| `build_idle_life.py` | `backgrounds/source/mill_low.png` | `sprites/idle/` (the hearth's flames flickering and its coals breathing, read off the painting's own pixels; Mister Hob's lap blanket and slipper toes, drawn pixel by pixel on the grid, so he sits in his chair with legs) and `idle_life.json`, which `build_adventure.py` lays over the mill |
| `build_floors.py` | the four rooms' paintings | `backgrounds/floor_masks/{pond,mill,garden,race}.png` (each floor painted as one polygon in magenta, clear of the water and of the space behind the furniture), proved against the traced floor |
| `build_song_keys.py` | nothing (drawn in code, no Gemini) | the Rising Song keypad's two keys, `ui/hum_long.png` (a held note: a long silver bar) and `ui/hum_short.png` (a short one: a silver dot), 24x24 game pixels at 4 screen pixels each (Dec 22 2026: the song became a clued sequence with no timing) |
| `lines.py` | | the voiced lines by clip (the opening, the heron's receipt, the Moon's cure, the win) and who says each, read by `build_adventure.py` and `make_audio.py` |
| `build_adventure.py` | `lines.py`, the sprites' sidecars, `idle_life.json`, the floor masks, `audio/voice/voices.json` | `adventure.json` (built on `tools/advkit`), including the narrated opening (`setting.intro_scenes`, `intro_scenes()`, about 24 s: Tamsin leaving the mill past the sleeping Mister Hob, a dissolve to the Moon hiccupping in the sky over the pond and tumbling in with a splash, landing where the game has her, and Tamsin walking down the bank to her start; the game's own paintings, sprites and stand-in sounds, five narrator captions wired to `audio/voice/intro_narr_0N.mp3`), the narrator's line on the win card, and `sprites/intro_tamsin_shadow.png` (her shadow for the intro) |
| `build_cover.py` | `adventure.json` and its pictures | `covers/cover.webp` (the card's cover: the first room as the game starts, `advkit.cover` `layout: "card"`); `--spec` for `tools/cover-video.mjs` |
| `make_audio.py` | `lines.py` | `audio/*.mp3`: the effects (the Moon's hiccup, the frog's croak, the heron's beak clack, splashes, the bucket filling, the heron's gulp, the honey slurp, the sneeze and snore, the owl's hoot, the hedgehog's huff, the bees' hum, the footbridge's slip, the grater, the frog's tune, the Moon's humming notes, the rise), chimes, footsteps on grass and boards (`audio/steps/`), the pond, mill, garden and race beds, the lullaby theme and the finale cue; a murmur stand-in in `audio/voice/standin/` for any voiced line not yet recorded |
| `voice_takes.json` (read by `tools/advkit/voice.py`) | the raw takes in `audio/voice/source/` | `audio/voice/<clip>.mp3` (trimmed, -16 LUFS) and `audio/voice/voices.json` (exact text -> clip), which `build_adventure.py` attaches by text |
| `runbook.json` (read by `tools/advkit/runbook.py`) | the adventure | `RUNBOOK.md`: what is left for a person (nothing required) |
| `make.py` | | runs the steps above |
| `playthrough/` | `route.json`, `tour.json` | the winning route and the tour of every state, for the shared `tools/playthrough/` harness |

Install: `pip install -r requirements.txt`, plus ffmpeg, Node 20+ and (for `play`) Playwright with Chromium.
