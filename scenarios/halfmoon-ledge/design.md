# The Light at Halfmoon Ledge: design

**Audience:** grown-up adventure players, King's Quest V level (owner, Dec 17 2026): four fair, warned deaths, no gore. **Art:** 1990 VGA pixel art, `setting.pixel_art` 320x180, sprites at `scale: 3.0`. **Length:** 8-12 minutes, one room.

## Pitch

November 1891, Halfmoon Ledge Light on the Maine coast. Keeper Amos Pell dozed off over a letter of complaint to the Lighthouse Board, and the lamp at the top of the tower has burned out. A schooner is steering for a light that isn't there. He needs a new wick, a full can of oil and a dry match, then the ninety-one steps. The trouble is that the Board's inspector, Haskell, has padlocked the oil, and the cat is asleep on the wick box.

The point of view is Amos's: dry, unhurried, and fed up with the Board. Haskell never appears. He is in the notice, the uncut rulebook and the padlock, and the joke pays off on the last line ("I left out the part about the key").

## The opening cinematic

About 10 s before play (`setting.intro_scenes`, `intro_scenes()` in the generator): the tower stands dark in the sea fog while the schooner, a silhouette with her stern lantern lit, comes on toward the ledge sounding her fog horn; two lines ("The coast of Maine, November 1891." / "Halfmoon Ledge Light, dark for the first time in nineteen years."); a thunderclap and a white flash; then a cut to the keeper's room as play begins (his idle figure and every sprite the room shows at the start, so the cut changes nothing), and Amos's first voiced line. No new picture: the sea is the win card's own raw turned back an hour in code (`scripts/build_intro.py`), the schooner is cut from it, and the sounds come from `tools/sfx.py` recipes (`make_audio.py`).

The ending answers it (`setting.cutscenes.lamp_lit`, played 1.4 s after the lamp catches): the same shot with the lamp lit and its beam on the water, the schooner full size and gold in it, going about and running off to the right while her bell rings across the water and the finale plays, then the card.

## The room

| View | What's there | Exits |
| --- | --- | --- |
| `room` (The Keeper's Room) | the stove and its stovepipe, Commodore's dish, the arched window (a storm, and the schooner's lantern bobbing out past the ledge), the shelf of books with the green *Instructions to Light-Keepers*, Haskell's notice, the table (the reading lamp, the letter to the Board, the wick scissors, the supper plate with a kipper), the wick box with Commodore asleep on it, the oil butt and its padlocked tap, the empty oil can, the spiral stair | the stair, once he holds all three things (the win) |

## Puzzle chain

1. **The matches.** He starts with **wet matches** (the roof leaks onto his coat). Use them on the hot **stove**: they sit on the stove top and dry in about 14 s (steam rises); the opening's last, unvoiced line sends him there. Then Hand them: **dry matches**.
2. **The notice.** Look at **Haskell's notice**: the oil key is kept "per Regulation 14, Instructions to Light-Keepers".
3. **The book.** The green *Instructions* on the shelf came from the Board uncut, so nobody has read it; Hand it and he finds one fold near the front slit and pasted shut again over something flat and hard. Use the **wick scissors** from the table on it: the **brass key** Haskell sealed inside page fourteen.
4. **The oil.** The **brass key** opens the padlock on the oil butt's tap. Use the empty **oil can** (by the table) on the open tap: the **full oil can**.
5. **The wick.** **Commodore**, the ship's cat off the *Mary Pell*, sleeps on the wick box and takes nothing from a hand, and nothing cold either (his Look: the *Mary Pell*'s cook warmed his kippers). Take the **kipper** from the supper plate, warm it on the **stove** (it spits, and two yellow eyes open on the box; a cold one in the dish gets one eye and a sniff), and put it in his **dish** by the stove: Amos steps back and the cat leaps off the box (a sprite run with a thump) to eat. Hand the **wick box**: the **lamp wick**.
6. **The stair.** With the wick, the full can and dry matches, Move on the stair: the music drops away and he climbs the spiral's treads behind its near rail (the rail's pixels cut from the painting and drawn in front of him while he climbs) and out of sight. The lamp catches with a flash, the D-major finale swells in, a narrow pale wedge of light sweeps the sea in the window (crests lit as it passes), and the schooner, lit gold, goes about and runs off to the left, fading. About 3 s later, the win card (no confetti) shows her sailing clear. If she was at her last stage, his first line on the stair counts the steps against her.

Steps 1, 2-4 and 5 can be done in any order. 20 points: notice 2, key 4, oil 4, cat 2, wick 2, matches 3, lamp 3. Five bonus "keeper's asides" (`setting.max_bonus`, left out of the 20): the table's history, the letter, the whale book, talking to Commodore and an off-path try at the notice. The first one heard adds a line saying there are five, so a player can go looking; the card counts them (with none, a kind line: Amos had five more things to say).

**The schooner comes on.** Three timed events (`schooner_1`-`_3`) bring her nearer the ledge in three stages (`schooner_light_1`-`_3`): a brighter lantern, then her hull and two bare masts under it, then the whole ship with her sails, each drawn in code as a night silhouette (a black hull, her deck rim caught in her own lantern, grey sails). The window's Look follows her distance, and at the last stage Amos names what he is still missing. He looks at the window from beside it, and starts the game there, so he never covers the glass. The epilogue says whether she came close enough to hear the bell, and pays off the *Mary Pell* (his brother's ship).

## Items

| Item | Where | Used on |
| --- | --- | --- |
| `wet_matches` | his pocket at the start | the stove |
| `dry_matches` | the stove top, once dry | the stair (and, fatally, the oil butt) |
| `wick_scissors` | the table | the green book |
| `oil_key` (Brass Key) | inside page fourteen | the oil tap's padlock |
| `oil_can` | the floor by the table | the open oil tap |
| `oil_can_full` | filled at the tap | the stair |
| `kipper` | the supper plate | Commodore's dish |
| `lamp_wick` | the wick box, once the cat is off it | the stair |

About 45 extra item-on-thing answers (`TRIES` in the generator) and an `item.fallback` for each item, so wrong tries are answered in his voice.

## Deaths

The owner's direction (Dec 17 2026): King's Quest V danger, every death fair. Each is said or seen first, the first careless try only warns (a flag), the second is the card (`WARNED()`/`BLAST()` in the generator):

| Death | The try | The warning |
| --- | --- | --- |
| Regulation Fifteen | a dry match at the oil butt or its tap | the stencil, and the first match stopped |
| Flash Point | the full oil can on the hot stove | "Kerosene on hot iron" |
| Topped Up | the full oil can on the lit reading lamp | "that's how keepers' widows get their pensions" |
| Nor'easter | Hand the window (open it to hail her) | the gale nearly takes the sash and throws spray across the floor |

**Regulation Fifteen.** Strike a dry match at the oil butt (or its open tap). He is warned twice: Regulation Fifteen is stenciled on the butt (its Look reads it out), and the first try with a dry match there only stops his hand (`fire_warned`). The second try kills him: an orange flash and the room shaking with the boom on it, then the card a second later, reading Regulation Fifteen back at him; Undo brings him straight back. The stencil (REG over 15) is painted on the butt's head in code, on the room's grid (`build_room.py` `stencil()`). It is never on the way to winning.

## Hero

Amos Pell is a stocky lighthouse keeper in his sixties: a short white beard, a navy wool peacoat, a knitted grey cap, brown trousers and black boots. His voice is ElevenLabs library voice "McGrodes - Gentle", on Eleven v4.

## Art (all made by the agent through the Gemini API)

This is the first scenario whose pictures were all generated by the agent itself, through `tools/advkit/imagegen.py`. Each call is logged in an `imagegen-log.jsonl` beside its output, with no human in the picture loop. There are 13 calls, about $0.84 in total (the try-out picture is counted; three pictures were superseded). `scripts/prompts/pictures.json` lists every one with its prompt, references, model, aspect and cost:

| Picture | Prompt | Used for |
| --- | --- | --- |
| `backgrounds/raw/room_a.png` | `scripts/prompts/room.txt` | the room's layout (first pass) |
| `backgrounds/raw/room_b.png` | `scripts/prompts/room_320.txt` | the room on a true 320x180 grid (re-prompted: the first pass was finer than the grid) |
| `backgrounds/edits/window_sky_edit.png` | `scripts/prompts/window_sky_edit.txt` | the window's storm sky, merged inside a mask only (`build_room.py`) |
| `backgrounds/raw/ending.png` | `scripts/prompts/ending.txt` | superseded: the schooner sailed toward the ledge |
| `backgrounds/raw/ending_b.png` | `scripts/prompts/ending_b.txt` | the win card's picture; `build_room.py` inpaints the ship and turns it (and its wake) away from the tower |
| `sprites/raw/refs/lighthouse-d4fd75bfb5.png` | `scripts/prompts/tryout_room.txt` | the try-out picture, the reference `keeper_side.png` was drawn against |
| `sprites/raw/keeper_side.png`, `keeper_front_back.png` | `keeper_side.txt`, `keeper_front_back.txt` | Amos's idle, walk and talk |
| `sprites/raw/keeper_kneel.png` | `keeper_kneel.txt` | superseded: the kneel's hands never met the dish, tap or box |
| `sprites/raw/keeper_reach.png` (`gemini-3.1-flash-image`) | `keeper_reach.txt` | the low and high kneeling reach at the dish, the tap and the wick box; each stand spot is worked out from the hands (`spot()`) |
| `sprites/raw/cat.png` | `cat.txt` | superseded: too small to read |
| `sprites/raw/cat_b.png` (`gemini-2.5-flash-image`) | `cat_b.txt` | Commodore's loaf (eyes open and shut), eating, and the leap |
| `items/raw/items.png` | `items.txt` | every item icon and the props on one sheet |

What happens in code:
- Everything is read on each picture's own grid. Nothing is averaged or resampled (`check-pixel-art.py`: all crisp).
- Painted things he takes are cut out as props.
- Idle life is drawn from the painting itself (`build_idle_life.py`: the stove fire, the lamp flame, the schooner at each of its three distances and going about, the beam's wedge on the sea, the stair's near rail).
- Drawn pixel by pixel in code: the matchbox (a red-and-yellow Lucifer box, white heads, a soaked version), Haskell's padlock shut and open, the Regulation Fifteen stencil. The oil can lies on its side (a quarter turn, exact for pixels). Commodore on the floor is read at the step that makes him 34 pixels long, the loaf's size, and lit like the loaf.
- Haskell's notice has its print drawn in code on the painting (`build_room.py` `notice()`).
- The floor is flood-filled from a mask (`build_floors.py`).

## Sound and voices

All sound is synthesised in `scripts/make_audio.py` with `tools/sfx.py` and `tools/chiptune.py`, and mastered to the loudness table:
- a 48 s storm bed (no thunder: the window's lightning comes at random);
- a D-minor chiptune theme, and a D-major finale from the lamp catching into the card;
- wood footsteps;
- the pour, the padlock, the cat's thump and grumble, the matchbox's last hiss, the stair climb, the lamp catching and the boom.

Seven voiced lines (of about 160) cover the payoffs: the four opening lines, the key found, the cat jumping down and the win. They come from ElevenLabs on Eleven v4, one generation per take, about 383 credits, and are installed by `tools/advkit/voice.py` from `scripts/voice_takes.json`. The key's take had a clause cut out in its pauses with ffmpeg (round 2: it gave the itch's answer away twice), no new recording. The other lines are subtitles (`metadata.lint.voice_pending` names Amos's and the catch-alls); `scripts/runbook.json` is the optional ask to voice them.

## Proof

- `node tools/validate-scenario.mjs scenarios/halfmoon-ledge/scenario.json --showcase`: 0 errors, 0 warnings; checklist 19 pass, 0 fail.
- `python3 scenarios/halfmoon-ledge/scripts/make.py prove`: exhaustive, 109 states, 0 soft-locked, an 11-action shortest win. `--hint-trail`: 0 hint warnings.
- `node tools/playthrough/route-check.mjs halfmoon-ledge`: wins, 20 of 20.
- `play.cjs`, `tour.cjs` (23 stops) and `footsteps.cjs` (42 of 42 steps on a plant frame) pass.
- `preview-hotspots --check --mask`: the floor is ok.
