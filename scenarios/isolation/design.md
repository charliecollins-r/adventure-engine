# Isolation: Design Documentation

The full design and the art runbook live in the doc **"Isolation: a Prison Escape (design and art runbook)"**: https://claude.ai/artifact/43tV129GLFTVWupb7QnzpN. It has the story, the three rooms, the puzzle chain with a diagram and a day-by-day walkthrough, the items and combinations, the deaths and score, the art direction, every Gemini prompt (rooms, state edits, sprites, poses, icons) and the sound and voice plan. This file is the short version that ships with the package.

## Story Synopsis

Gus Mulvaney, an elevator mechanic doing twelve years for a robbery his little brother pulled, starts sixty days in segregation ("the Hole") at Saltmarsh Correctional, a 1911 asylum turned prison. His cell, D-14, used to belong to his neighbour Abel "Preacher" Tate, who spent 1994 loosening the mortar round its floor grille and never got to finish. Under D-Block, the asylum's steam tunnels still run to a river outfall beyond the wall.

Over about four in-game days Gus talks to Preacher through the bailed toilet bowl, fishes coded kites under the door, reads them against the Bible, fixes the trusty Shoes's radio for a book of stamps, learns in the showers that CO Dunleavy owes a bookie $300, bribes him, and signals Preacher's nephew's drone from the yard's camera blind spot with a mirror stolen from the showers. On the last night: a dummy of soap, wet toilet paper and drain hair in the bunk, Preacher flushing to cover the hacksaw, the grille cut, the tunnel crawled (left, not right), the padlock sawn, and the marsh at dawn.

## Structure

| View | Role | Notes |
| --- | --- | --- |
| `cell` | Cell D-14 by day (about 75% of play with `cell_night`) | Morning: tray and Shoes at the slot, the hour out. Evening after it |
| `cell_night` | The same cell after lights out | Preacher's cover, the dummy, the cut, the way in |
| `yard` | Rooftop dog-run cage, on yard days (optional) | Camera on a `cycles` sweep (`camera_sweep`: away 8 s, watching 6 s) |
| `showers` | Shower stall, on shower days (forced) | Overhear the debt, soap, drain hair, the loose mirror |
| `chow_hall` | The chow hall, three evenings once step-down is approved (optional) | Ruiz the bookie (the debt, and Dunleavy's marker for a fixed radio), Tank and his cornbread, a steel spoon and pie tins that the metal detector catches |
| `chase_dark`, `chase` | The pipe chase behind the cell (finale) | Pitch black until the penlight (`chase_dark` is the lit painting darkened); left to the river, right to a live boiler |

Time is two flags: `time` (morning, evening, night) and `sched` (yard or showers today, alternating from yard on day 1). The bunk moves time on (lights out, then sleep to the next morning). Every room repeats, so nothing can be missed for good. The chow hall is the exception on purpose: the request form's step-down request (`chow_privilege` false, pending, true) gives three evening trips (`chow_left` 3 to 0), and everything there is a second route (the debt, Dunleavy's marker instead of the stamps) or trouble (the detector, Tank), never the only way.

## Proof

- `node tools/validate-scenario.mjs scenarios/isolation/scenario.json`: 0 errors, 0 warnings.
- The whole four-room game is too big for one exhaustive soft-lock search on a 15 GB machine (the day cycle, the chow hall and two dozen independent pickups multiply the states past 9 million), so it is proven in milestones, each exhaustive, from `setting.dev_skip` shortcuts (goals need a value: `flag:bribed=true`):
  - From the start to the kite read (chow hall excluded: nothing there matters yet): `--exclude chow --goal flag:kite_read=true`, 4,634,040 states, 0 soft-locked, 8 actions.
  - From "Skip: kite read" (`--dev-skip 2`) to the order kite sent: `--goal flag:order_sent=true`, chow hall included, 3,907,980 states, 0 soft-locked, 6 actions.
  - From "Skip: plan sent" (`--from-dev-skip --dev-skip 1`) to Dunleavy bribed, chow hall included: `--goal flag:bribed=true`, 492,736 states, 0 soft-locked, 9 actions.
  - From "Skip: drop day" (`--dev-skip 0`) to the win: `--goal win`, 9,313 states, 0 soft-locked, 17 actions.
- Before the chow hall, the whole three-room game searched exhaustively: 2,159,429 states, 0 soft-locked, shortest win 52 actions.

## Status

The owner's Gemini rooms are in for the cell (day and night), the yard, the showers and the pipe chase, pixelated by `scripts/build_backgrounds.py` (raw pictures in `backgrounds/raw/`), hotspots fitted to them. The chow hall painting is in (Step 5b), and the state edits for the grille, the dummy, the shower mirror, the tunnel gate and the food slot are cut from the owner's mask edits by `scripts/build_state_sprites.py`. Gus walks every room: `scripts/build_gus.py` keys his Gemini sheets, lines the frames up and puts him on the rooms' pixel grid (96 game pixels tall, drawn at scale 2.5). He walks in three directions (Steps 13 to 15), talks with his mouth moving (16), kneels at the toilet to bail it and to talk to Preacher with his head down to the bowl (17), and lies on the bunk for lights out and sleep (18): poses are hidden sprite objects shown with `start_hiding` and put back with a `delay_then`, wired in by the generator. Round three (Steps 10b, 20 to 24): the spoon on the chow hall table is a sprite cut from the spoon-gone edit, hidden when taken; Gus raises the mirror and fishes the sock in the yard, passes things through the door slot, crouches at the gap and crawls into the hole (drawn in front of the open grille); `scripts/build_people.py` keys Preacher (a 13-step idle in the next cage) and the faces at the door window (Shoes, Dunleavy, Kroll). Round four (Steps 25 to 29), built by `scripts/build_props.py`: Dunleavy smokes just outside the yard gate, drawn behind it (the painting's frame and rails copied back over him, a chain-link lattice across him); the camera head is painted out of the yard (`ERASE` in `build_backgrounds.py`) and replaced by a sprite that turns with the `camera_sweep` cycle (`sync_cycle`); the drone flickers above the roof; the sock lies on the mesh; the tray sits on the open food slot (`food_slot_open.png` is `food_slot_open_empty.png` plus the tray). Round five (Steps 30 to 34), also `build_props.py`: the shower fan's blades turn inside the painted housing, drips and steam hang under the shower head, the shelf's toilet paper, toothpaste and request form and the shower dish's soap are sprites, and 15 items have icons (`items/`, 28 icon pixels drawn 8x; the bent spork's is a plain spoon for now). Round six (Steps 35 to 38): every item has an icon, and Ruiz and Tank sit behind the chow hall tables (cut at the edge of the table Gemini drew). Step 37b (re-prompted on pure blue) put Shoes behind the serving counter (cut where the painted counter top hides his legs) and the CO beside the metal detector. The art runbook is finished; the only open art item is an optional better bent-spork icon. Next: sound. Remove `setting.dev_skip` before release.
