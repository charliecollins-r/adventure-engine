# Wren and the Frozen Flame: build scripts

The game came as a package without its generator: its story, words, puzzles and flags are the partner's and live
only in `adventure.json`. These scripts redraw its pictures as 480x270 VGA pixel art (Dec 16 2026) and lay the art's
numbers into `adventure.json`; nothing else in it is touched. `make.py` runs them in order:

```bash
python3 adventures/wren-and-the-frozen-flame/scripts/make.py art     # the art scripts below, in order
python3 adventures/wren-and-the-frozen-flame/scripts/make.py check   # validator (--showcase), pixel art, floors, the route
python3 adventures/wren-and-the-frozen-flame/scripts/make.py prove   # soft-lock search to the win
python3 adventures/wren-and-the-frozen-flame/scripts/make.py cover   # covers/cover.webp
python3 adventures/wren-and-the-frozen-flame/scripts/make.py steps   # the Warm House's stone footsteps, from a recorded take
node tools/cover-video.mjs adventures/wren-and-the-frozen-flame      # the card's hover loop (dev server running)
```

| Script | Reads | Writes |
|---|---|---|
| `build_refs.py` | `backgrounds/raw/v2/den.png`, `workshop.png` (for the edit masks), `scripts/layout.py` | `backgrounds/raw/refs/` (blockouts, the 480 grid reference, the masked edit pictures), `sprites/raw/refs/walk_guide.png` |
| `build_rooms.py` | `backgrounds/raw/v2/{den,workshop,warmhouse}.png` (the richer rooms, Dec 17 2026), `raw/ending.png`, `raw/yard_dusk.png` (the opening's yard), the fixes in `layout.py` (`v2/workshop_cold_hearth.png`) | `backgrounds/<room>.webp` (1920x1080, hard pixels), `backgrounds/source/<room>_low.png` (the game pixels) |
| `build_sprites.py` | `sprites/raw/wren_*.png`, `cinder.png`, `items/raw/items.png` | Wren's idle, walk and talk sheets, the five pose sets, Cinder cold and warm, the ten item icons, the mortar, jar and mitts props, `sprites/wren.json` (sizes, stride, hand points); every sheet with its sidecar |
| `walk_legs.py` | (a module, imported by `build_sprites.py`) | `swap_legs()` / `paint_leg()`: the side walk's far-leg half made in code from the drawn near-leg half (the legs' colours traded by brightness rank, cloth and footwear apart; Halfmoon Ledge's method, made general, Dec 18 2026), so each leg leads in turn |
| `build_states.py` | `backgrounds/raw/v2/barn_open.png`, `cabinet_open.png`, the rooms' `_low.png` | `sprites/barn_open.png`, `cabinet_open.png` (only the changed area of each edit), `sprites/hearth_fire.png` (drawn by code), `scripts/states.json` |
| `build_idle_life.py` | — | `sprites/idle/*.png` (frost breath, dust, frost glints, firefly glow, a loose firefly, steam, a bee), `scripts/idle_life.json` |
| `build_floors.py` | `backgrounds/<room>.webp` | `backgrounds/floor_masks/<room>.png` (the floor painted magenta), `scripts/floors.json` (the floors traced from them) |
| `apply_art.py` | the sidecars, `wren.json`, `states.json`, `idle_life.json`, `floors.json` | `adventure.json`: `setting.pixel_art`, the hero's sets and pace, floors, start spots, lights, hotspots and stand spots, sprites, arrivals, the credits' art line (idempotent) |
| `build_intro.py` | `backgrounds/source/den_low.png`, `adventure.json` (the den's sprites and start spot) | `backgrounds/intro_den_fire.webp`, `intro_den_cold.webp` (the den at night, graded per game pixel), `sprites/intro_dragons.png`, `intro_wren_shadow.png`, `audio/intro_*.mp3` (stand-ins, `tools/sfx.py`), and in `adventure.json` `setting.intro_scenes` (the narrated opening, design.md → Opening) and the narrator's line on the win card (idempotent; runs after `apply_art.py`) |
| `make_steps.py` | `audio/steps/source/stone_steps.mp3` (one ElevenLabs sound-generation take of leather boots on bare stone, Dec 27 2026; the same take as Follow the Water's stone steps, prompt `stone_steps` in its `scripts/recorded_sfx.json`) | `audio/steps/stone_step_1..6.mp3` (the Warm House's `walk_area.footsteps`): cut at the heel strikes by `tools/sfx.py` `recorded_steps`, mastered to -24 LUFS and re-levelled (`advkit.audio.relevel`); the wood steps came with the package |
| `build_cover.py` | `adventure.json`, the Warm House | `covers/cover.webp` |
| `layout.py` | — | the edit masks' polygons, the fixes, and which raw picture each room is read from (shared numbers) |

Every Gemini call is in `prompts/pictures.json` (prompt file, references in order, model, cost, use) and in the
`imagegen-log.jsonl` beside each raw picture. `playthrough/route.json` is the review panel's winning route
(`node tools/playthrough/route-check.mjs wren-and-the-frozen-flame`); `playthrough/intro.cjs` plays the opening in the
browser (dev server running).
