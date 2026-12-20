# As Big as It Looks: build scripts

`make.py` runs them in order (`python3 scripts/make.py all`: art, audio, adventure, check, prove). Each reads what the
ones before it write. Nothing patches `adventure.json` after `build_adventure.py` writes it.

| Script | Reads | Writes |
|---|---|---|
| `make_pictures.py` | `prompts/*.txt`, `prompts/pictures.json`, the references it names | `backgrounds/raw/*.png`, `sprites/raw/*.png` (incl. `dot_poses2.png`, Dec 17 2026: the crawl, rowing, tumbling, flat, running with arms up), `items/raw/items.png`, `backgrounds/raw/village_hedge_door.png` (Dec 18 2026: one masked edit, the hedge's tunnel mouth, $0.067; its mask `backgrounds/edit_masks/village_hedge_door_masked.png`) through `tools/advkit/imagegen.py` (Gemini, capped at $3.00; a picture that exists is never re-made; not part of `all`) |
| `pose_guide.py` | nothing | `sprites/raw/ref_pose_guide.png`, the mannequin guide attached to Dot's side-walk prompt |
| `build_rooms.py` | `backgrounds/raw/<room>.png`, `backgrounds/raw/village_hedge_door.png` | `backgrounds/<room>.webp` (480x270 read on its own grid, drawn back 4x) and `backgrounds/source/<room>_low.png` (game pixels); the village's left edge is the hedge's tunnel mouth from the masked edit, moved left and cut in row by row where the two pictures match (`hedge_door()`, Dec 18 2026) |
| `build_sprites.py` | `sprites/raw/*.png`, `items/raw/items.png`, `backgrounds/source/village_low.png` | every sprite sheet at every drawn size (`sprites/<name>[_<size>].png` + sidecar `.json`), the code-drawn butterfly, bee, chalk cross, letter, Home Guard mice (Mrs. Quill recoloured, a thimble and a pin) and chimney patch, `items/*.png` |
| `walk_legs.py` | (a module, imported by `build_sprites.py`, at every drawn size) | `swap_legs()` / `paint_leg()`: the side walk's far-leg half made in code from the drawn near-leg half (the legs' colours traded by brightness rank, cloth and footwear apart; Halfmoon Ledge's method, made general, Dec 18 2026), so each leg leads in turn; `straight_walk()`: her toward and away rows made from her front and back standing frames (the back shoe up as the other plants, the swing shoe up as it passes, the hips low on each stride, the hands swinging), Dec 20 2026 |
| `build_floors.py` | `backgrounds/<room>.webp`, `backgrounds/source/valley_low.png` | `backgrounds/floor_masks/<room>.png` (each floor as magenta polygons, furniture excluded; the valley's landing stops at the river's edge, `water()`); proves each traced floor against its mask |
| `make_audio.py` | `tools/sfx.py`, `tools/chiptune.py` | `audio/*.mp3`, `audio/steps/step_*.mp3`: stand-in music, effects and beds, mastered to the loudness table (the mishaps and passages last: splash, whoosh, thud, buzz, rustle, gate creak, snap) |
| `build_adventure.py` | the sprites' sidecars, the floor masks, `audio/`, `covers/` | `adventure.json` (the source of truth: edit here, never the JSON) |
| `build_cover.py` | `adventure.json`, the lane painting and sprites | `covers/cover.webp` (one room, the card layout); `--spec` gives `tools/cover-video.mjs` the panel for `covers/cover_live.mp4/.webm` |
| `make.py` | all of the above | runs them; `check --strict` fails on drift or an unlisted script; `play` runs the browser suites below |

`playthrough/route.json` is the winning route (`tools/playthrough/route-check.mjs`, `play.cjs`); `playthrough/tour.json`
the screenshot tour (`tour.cjs`): every pinch, the sheep, the letterbox at both sizes, the climax and the win card.

## Where each moment lives

| Moment | Code |
|---|---|
| Dot grows and shrinks as she walks | `build_sprites.py` (each size a fresh read of the raw sheet), `sizes` on her sets, each floor's `depth_scale` |
| "From up here it's easy": the pinches | `LINE_UP()` + the `pinch` pose in `build_adventure.py`; the lane's and doorstep's `walk_area.zones` set `dot_size` |
| The opening (the kite, Dot walking up the lane) | `intro_scenes` in `build_adventure.py` |
| The letterbox: the chalk cross, the first try's directions, the walk onto the cross | `CHALK_SPOT`, `LETTER_TRY`, the `letterbox` and `chalk` objects, `on_top()` (doorstep lines at the top, clear of the path) |
| Crawling under the hedge, rowing the brook, the gate and the giant's path | `CRAWL()`, `INTO_VILLAGE()`, `OUT_OF_VILLAGE()`, `ROW_ACROSS()`, `ROW_BACK()`, `THROUGH_GATE()`, `FADE()` |
| The seven deaths, each warned once | `WARNED()`, `DEATH()`, `FALL()`, `LAID_OUT()`; design.md → Danger |
| Mr. Little walking up the lane, bigger with every step | the `little_comes` event: `move_object` of `little_walk` through his drawn sizes |
