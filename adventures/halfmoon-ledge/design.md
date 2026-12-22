# The Light at Halfmoon Ledge: design

**Audience:** grown-up adventure players, King's Quest V level (owner, Dec 17 2026): five fair, warned deaths, no gore. **Art:** VGA pixel art in the house style, `setting.pixel_art` 480x270, sprites at `scale: 2.0` (redrawn Dec 17 2026 from 320x180: "a little too pixelated"). **Length:** 10-20 minutes, four screens up one tower.

## Pitch

November 1891, Halfmoon Ledge Light on the Maine coast. Keeper Amos Pell dozed off over a letter of complaint to the Lighthouse Board, and the lamp at the top of the tower has burned out. A schooner is steering for a light that isn't there. The lamp wants its burnt stub trimmed out, a new wick, a full font and a dry match. The trouble is that the Board's inspector, Haskell, has padlocked the oil, and the cat is asleep on the wick box.

The point of view is Amos's: dry, unhurried, and fed up with the Board. Haskell never appears. He is in the notice, the uncut rulebook and the padlock, and the joke pays off on the last line ("I left out the part about the key").

## The opening cinematic

About 24 s before play (`setting.intro_scenes`, `intro_scenes()` in the generator; owner, Dec 19 2026: a 20-30 s narrated intro in scenes that blend), three scenes and no new picture:

1. **The lead-in** (about 12 s): the win card's own shot with the lamp lit (`backgrounds/intro_sea_lit.webp`, no schooner), rain, spray off the ledge, the camera easing back off the lantern. The narrator: "The coast of Maine, November 1891." / "For nineteen years Amos Pell has kept the light on Halfmoon Ledge, and complained to the Board about it."
2. **The light goes out** (about 9.5 s): a 2.2 s dissolve onto the same frame dark (`backgrounds/intro_sea.webp`), so the dissolve itself is the lamp dying. Sea fog; the schooner, a silhouette with her stern lantern lit, comes on toward the ledge sounding her fog horn. The narrator: "Tonight he dozed off halfway through a complaint." / "The lamp did not wait up for him." A thunderclap shakes the shot, and its white flash
3. **cuts to the keeper's room** as play begins (1.6 s, his idle figure and every sprite the room shows at the start), then Amos's three voiced opening lines. The last, unvoiced, sends him up the stair to see the lamp.

The narrator's lines are read by David, the platform narrator (`audio/voice/intro_narr_01`-`04`, recorded Dec 19 2026; he reads every death card too, and the card's credits name him); he also closes the win card ("And the light on Halfmoon Ledge burned till morning, as it was meant to. The Board never heard a thing.", `win_narr`, an epilogue part with `narrator: true`). The dark sea is the win card's own raw turned back an hour in code (`scripts/build_intro.py`). The schooner sails in the water, not on it (owner, Dec 17 2026): a band of the shot's own sea is drawn in front of her from her waterline, a third of the way up her hull, so her keel stays under through every bob; the payoff and the win card's ship sit in the sea the same way.

The ending answers it (`setting.cutscenes.lamp_lit`): the same shot with the lamp lit and its beam on the water, the schooner full size and gold in it, going about and running off while her bell rings and the finale plays, then the card.

## The rooms

Four screens up the tower (Ground Rule 24). The stairs are short on screen (owner, Dec 17 2026: a whole climb never layered right against the spiral's treads): he walks up the spiral's two lowest treads, or to the stairwell's or the hatch's edge, the picture dips to black, and it comes up on him at the stair's end in the next room.

| View | What's there | Exits |
| --- | --- | --- |
| `room` (The Keeper's Room) | the stove, Commodore's dish, the arched window (the schooner coming on), the bookshelf (tide tables, the Coast Pilot, the whale book: scenery, and its Look sends him upstairs for the *Instructions*), Haskell's notice, the table (the reading lamp, the letter, the wick scissors lying by the lamp, the supper plate with a kipper), the wick box with Commodore asleep on it, the oil butt and its padlocked tap, the spiral stair | up the stair to the watch room |
| `watch_room` (The Watch Room) | halfway up: the fog watch's standing desk, the barometer, a crate of spare lamp chimneys in straw (a moth at them, shooed by a Hand), the watch shelf, a waist-high oak bookcase standing on the boards under the window, with the green *Instructions to Light-Keepers* at the right end of its upper shelf, the clock's weight tube down the wall with its little inspection door, a hank of tarred twine on a nail over the crate, the arched window on the sea, and the empty oil can he set down at noon | down the stairwell, up the stair to the lamp room |
| `lamp_room` (The Lamp Room) | the lamp inside its great lens (the burnt stub, the dry font, its states drawn over it), the clockwork that turns the lens on the pedestal under it (run down, its crank gone), his iron lantern hook on the post by the lamp, the station log on its shelf (the Board's order of duties), the scissors' empty hook, the glass with the sea and the schooner, the gallery door | down the hatch, out to the gallery |
| `gallery` (The Gallery) | an atmosphere screen outside: the iron walkway round the lantern in the full gale, the waist-high rail, Halfmoon Ledge white from end to end, the schooner on the sea | back in through the door |

What the player learns upstairs instead of from Amos: the lamp's Look reads what it needs from its own state (stub, wick, oil, match), the log gives the order (trim, wick, fill, light), and the gallery shows the ledge right across the schooner's course.

**Layers and click boxes (round 18).** The ladder-back chair is on the floor layer (`layer: "floor"`): Amos never walks behind it (the floor starts below its foot), and sorted by its foot it drew over Commodore eating at the dish beside it; the tour's `cat-eating` stop expects the cat and the kipper in front (`in_front`). In the lamp room the hook is listed after the window it hangs on and the hatch's box is its rail and opening, so each is its own under the pointer.

**Characters react on screen (Dec 21 2026, the owner: "what the words say, the screen shows").** Every way the player touches Commodore is staged on his own frames (`scripts/build_reactions.py`, whole-pixel edits of his loaf, played in his place for a pose, presentation only): Talk flicks an ear on "One ear moves"; Hand lays his ears flat and opens an eye as Amos kneels at the box ("He growls before my hand gets there"); Move squashes him a pixel flatter and wider under Amos's hands ("He becomes heavier"); the cold kipper held over his dish opens one eye, twitches his nose and shuts it again on the line, so the clue is seen; a kipper held out to him gets a snub, any other item a glare (ears flat for the scissors and the matches). The gulls go home when told (Talk) or waved off (Hand), and the moth at the chimneys spirals off up the stairwell on a Hand (object `leave`, back next visit).

## Puzzle chain

1. **The matches.** He starts with **wet matches**. Use them on the hot **stove**: they dry in about 14 s (steam rises). Hand them: **dry matches**.
2. **The notice.** Haskell's notice: the oil key is kept "per Regulation 14, Instructions to Light-Keepers".
3. **The book.** The green *Instructions* are on the watch shelf halfway up (owner, Dec 21 2026: the meaningful book up the tower, so the chain climbs it: scissors downstairs, book in the watch room, key and oil downstairs, can in the watch room, lamp at the top). They came uncut; Hand it and one fold is slit and pasted shut over something flat and hard. Use the **wick scissors** from the table on it: the **brass key** inside page fourteen.
4. **The oil.** The key opens the padlock on the oil butt's tap. The empty **oil can** is in the watch room halfway up (he left it there at noon); fill it at the open tap: the **full oil can**.
5. **The wick.** **Commodore** takes nothing from a hand and nothing cold. Take the **kipper** and warm it on the stove: it becomes the **warm kipper** in his pocket (`transform_item`, its own icon with steam drawn in code, its own description and Look line), and only the warm one goes in his **dish**: he leaps down to eat. Hand the **wick box**: the **lamp wick**.
6. **The lamp.** Up two flights. At the lamp: the **wick scissors** trim the stub, the **lamp wick** goes in, the **full can** fills the font (his pour pose), and a **dry match** lights it (his strike pose): the flame, the lens gold and turning, the beam on the sea, the schooner going about in the pane; then the payoff cutscene and the card. Wrong order is answered from the lamp ("It wants trimming out first", "Oil first").
7. **The clockwork (Dec 21 2026: one puzzle across the lamp room and the watch room).** The lens turns on a clockwork under the lamp, run down, and its winding crank "rattled down the weight tube at noon" (its Look). The weight tube runs down the watch room's wall; Hand its little inspection door and he sees the crank on the weight, four feet past his arm. Take his iron **S-hook** off its post by the lamp and the **twine** off its nail over the chimney crate, and tie them (a combination that uses both, its own icon): the **hook and line**. Lower it into the tube: the **winding crank**. Fit it on the clockwork and wind (his `wind` pose; the crank turns on the clock as he winds). The lamp and the clock go in either order: wound first, "It'll turn the lens the minute there's a flame"; lit first, the flame burns and the lens stands still, a fixed light ("that's not our mark", the light's in the room and its glow on the glass, but no beam and the schooner still coming on), and the payoff waits for the winding. The second of the two plays the payoff.

Steps 1, 2-4, 5 and 7 can be done in any order. 26 points: notice 2, key 4, oil 4, cat 2, wick 2, matches 3, trim 1, fit 1, fill 1, lit 3, the hook and line 1, the crank 1, wound 1. Ten bonus "keeper's asides" (`setting.max_bonus`) in all four rooms: the wet matches, the letter, the whale book, Commodore, the notice try, the log, the hook, the fog book, the barometer and the sky. The first one heard says there are ten.

**The schooner comes on.** Four timed events (`schooner_1`-`_4`) bring her nearer in four stages, drawn in code in every room's glass (and over the gallery's sea): a lantern, then her silhouette a step bigger each stage until her two masts, sails and hull read, and at stage 4 the white water breaking round her (at the ledge's surf in the gallery), her bell heard in every room. Only one stage shows at a time, and none once the lamp is lit: the lamp room's glass then shows her going about at the size she was (round 22: the stage sprite once stayed under the turned ship, two ships in one window; the `stage sprites together` lint guards it). Each room's window Look follows her distance; at the last stage Amos names what the lamp still lacks.

## Items

| Item | Where | Used on |
| --- | --- | --- |
| `wet_matches` | his pocket at the start | the stove |
| `dry_matches` | the stove top, once dry | the lamp (and, fatally, the oil butt) |
| `wick_scissors` | the table, by the reading lamp | the green book, the lamp |
| `oil_key` (Brass Key) | inside page fourteen | the oil tap's padlock |
| `oil_can` | the watch room's boards, by the chimney crate | the open oil tap |
| `oil_can_full` | filled at the tap | the lamp |
| `kipper` | the supper plate | the stove, where it becomes the warm kipper |
| `warm_kipper` | the kipper warmed on the stove (`transform_item`; every answer the kipper had, it has: the dish, Commodore, the tries and the catch-alls) | Commodore's dish |
| `lamp_wick` | the wick box, once the cat is off it | the lamp |
| `iron_hook` (S-Hook) | his lantern hook's post by the lamp | the twine |
| `twine` | a nail over the watch room's chimney crate | the S-hook |
| `hook_line` (Hook and Line) | the hook and twine tied together (both used) | the weight tube's door |
| `winding_crank` | fished up the weight tube | the clockwork |

About 50 extra item-on-thing answers (`TRIES` in the generator) and an `item.fallback` for each item.

## Deaths

King's Quest V danger, every death fair: each is said or seen first, the first careless try only warns (a flag), the second is the card, played on him where he stands (`play_pose` with his own `blast` or `gale` set, held under the card):

| Death | Room | The try | The warning |
| --- | --- | --- | --- |
| Regulation Fifteen | keeper's room | a dry match at the oil butt or its tap | the stencil, and the first match stopped |
| Flash Point | keeper's room | the full can on the hot stove | "Kerosene on hot iron" |
| Topped Up | keeper's room | the full can on the lit reading lamp | "that's how keepers' widows get their pensions" |
| Nor'easter | keeper's room | Hand the window to hail her | the gale nearly takes the sash |
| Over the Rail | gallery | Hand or Move the rail to wave her off | "the wind leans on me like a drunk. Waist-high, wet iron" |

## Hero

Amos Pell is a stocky lighthouse keeper in his sixties: a short white beard, a navy wool peacoat, a knitted grey cap, brown trousers and black boots. His voice is ElevenLabs library voice "Grampa Werthers - Old & Cranky", on Eleven v4 (recast Dec 20 2026, the owner's pick from a casting page; the first voice, "McGrodes - Gentle", lisped).

## Art (all made by the agent through the Gemini API)

Every picture was made by the agent through `tools/advkit/imagegen.py`, each call logged in an `imagegen-log.jsonl` beside its output. The 480x270 redraw (Dec 17 2026) is eleven calls, about $0.74, in the house style: the keeper's room drawn first from text with only a pixel-size reference (the anchor), and every other picture with it attached: the lamp room, the watch room, the gallery (with the ending too), the ending, Amos's model sheet, side walk, front and back, poses, Commodore and the item sheet. The whole game, both versions and the later edits: 28 calls, about $1.92 (the card counts them from `pictures.json`). On Dec 21 2026 one masked edit of the watch room ($0.067) drew the bookcase under its window (the owner: the plank shelf drawn in code made no sense on the curved wall), merged in whole game pixels by `build_room.py`. On Dec 22 2026 the owner found its foot wrong (spliced from three runs of the edit's columns, it had no plinth, its base stepped up a few rows on the right and the right end floated over the boards): the whole watch room was redrawn in one call with the built room attached as the example ($0.067, plus one try that drew the case across the weight tube, $0.067): the case whole on a full-width plinth with a contact shadow, ending under the window arch's right edge. Everything else stands where it stood (it came back one cell high and is moved down a whole game pixel); the tube's little door sits 10 rows lower so he reaches it standing a step clear of the plinth, and the floor stops at the plinth's foot. A harsh review at 300% then still found flaws in that case (a pale blue top, the plinth proud of the right side, a hairline shadow, floating flat books); with no picture credits left, a case redrawn in code straight on read as an icon pasted on the painting, so Gemini's is kept and mended in place in whole game pixels from the painting itself (`build_room.py` `fix_case()`): its top recoloured to oak read from the lectern and its own side, the plinth flush with the side post, a contact row under the flat books, a dithered contact shadow with a wedge off its right end. Its shelves and foot rise to the right with the room's perspective, as drawn. The same day the lens clockwork was centred on the pedestal's axis (the owner: it wasn't centred), on the bell under the lens, a brass bearing cap on its left balancing its winding shaft. `scripts/prompts/pictures.json` lists every one with its prompt, references in order, model, aspect, cost and use.

What happens in code:
- Everything is read on each picture's own grid (2.865 picture pixels a game pixel, 480 across). Nothing is averaged or resampled (`check-pixel-art.py`).
- Drawn pixel by pixel: the matchbox (lying flat on the stove top), the scissors lying flat on the table, the lamp's burnt stub, new wick and flame, Haskell's notice and the Regulation Fifteen stencil.
- Idle life from the paintings: the stove fire, the reading lamp, the schooner's stages in every room's glass, the stair rails, the stairwell's and the hatch's glow, the lit lens and the beam, the surf on the ledge (`build_idle_life.py`).
- Each floor is flood-filled from a mask with the furniture boxed out top to base (`build_floors.py`) and proved with `preview-hotspots --check --mask`.

## Sound and voices

**Recorded effects (Dec 22 2026, round 21, the owner's go).** Fifteen of the code-made sounds are ElevenLabs sound-generation takes, one each from the prompts in `scripts/recorded_sfx.json` (866 credits): the watch room's, the lamp room's and the gallery's storm beds (each cut to its steady part, evened out and played forward then backward into a 19-27 s loop since round 22, crossfaded seamless), the stair climb, the pour, Commodore's growl, the gallery door, the padlock, the crank hauled up the tube, the clockwork winding, the tube's tin door, the matchbox's hiss, the lamp catching, the blast and the schooner's bell. `scripts/make_recorded_sfx.py` masters each over the stand-in at the same path; the keeper's room's take was not a steady bed (near silence and two bursts), so that room keeps its bed in code, with the snip, the cat's thump, the opening's fog horn and thunder, the chimes and the footsteps. What follows describes the code-made set they replace.

The effects and room sound are synthesised in `scripts/make_audio.py` with `tools/sfx.py`: a storm bed for each room (rain and the stove below; louder rain halfway up; all glass at the top; the full gale and the surf outside), footsteps on boards, grating and plate, and the effects (pour, padlock, cat, hiss, stairs, snip, the gallery door, the lamp, the blast).

**The score is recorded (Dec 20 2026).** The owner chose the direction on a casting page ("a keeper sea-song, just to keep it low key", with a second piece to break it up); two 36 s takes were made for the game with ElevenLabs Music, a small band in D minor in three (concertina, plucked upright bass, a quiet fiddle, a cello drone). The raws are kept untouched in `audio/music/source/`; `make_audio.py` cuts each on its own phrase line into a seamless loop and masters them to one level (`tools/advkit/audio.py`: `loop_point`, `make_loop`, `seam_steps`). The tempos are measured from the takes, not taken from the prompt.

| Piece | File | Where it plays, and why |
| --- | --- | --- |
| The keeper's sea-song (the theme) | `audio/music/keeper_song.mp3`, 31.5 s: 14 bars at 80 BPM (the take's bars 14-15 are its bars 0-1 again) | From the opening's first frame, under David; the same file is the keeper's room's music, so the player hands it over still playing (no restart, no hole). The keeper's room, the watch room, the lamp room. |
| The gale | `audio/music/gale.mp3`, 28.8 s: the take's first 12 bars at 75 BPM | Where the storm is: out on the gallery (short visits), and in every room once the schooner is in the broken water (`schooner_4`, twelve minutes in). Most players never hear it indoors, and nobody hears it for long, so the score stays low-key and the last stage of her approach is felt. |
| The lamp lit (the finale) | `audio/music/lamp_lit.mp3`, 31.5 s: the sea-song's loop turned to start at its bar 8, a low held bar and then the fiddle's climb, a decibel fuller | When the lamp catches (`setting.music_variants` on `lamp_lit`, first in the list so it wins over the gale), through the payoff cutscene (the same file, so it carries on) and under the win card. After the gale it is the song coming home; after the theme it is the tune opening up. |

**The tune is lifted out of the bass (round 18).** The sea-song's take is nearly all bass: 93% of its energy at 60-125 Hz, so the first loops read -23 LUFS whole and -40 through a 200 Hz high-pass, about what a phone or a laptop plays (under the storm bed there). No other take on disk had the tune in the mids, so `recorded_loop(tone=LIFT_TUNE)` turns everything under about 200 Hz down 18 dB on a smooth knee and lifts a broad band round 600 Hz by 6 dB, zero-phase over the whole take before the loop is cut (`advkit.audio.eq`: nothing pumps, the low-key feel stays), and mastering brings it back to level. Now: `keeper_song` -23.4 whole, -31.4 through the high-pass (8.0 dB apart, was 16.3); `lamp_lit` -22.4 and -30.3 (7.9); the gale -23.0 and -27.7 (4.7, untouched). `recorded_loop()` exits if a loop loses more than 10 dB there, and `advkit/audio.py --check` prints the reading for every game.

Levels as heard: the loops are mastered to -23 LUFS and played at `music_volume` 0.22 (about -36, Follow the Water's level, under the voices' -17, level with the storm beds); 0.3 in the opening and the payoff, whose mixer ducks music under a voice. `advkit.audio --check`: 0 off the table. Read back as shipped (the MP3s decoded and played three times round): no sample step at a wrap larger than the steps inside the piece, the 100 ms round each wrap within 6 dB of the 4 s round it (the finale wraps in the breath before a downbeat), 0 ms of silence at either end, and the two pieces within half a decibel of each other. No chiptune is left: the code-made theme and D-major finale were the stand-ins these replace. Still code: the win's brass chime (`win.mp3`), the score and pickup chimes; the death sting is the platform's shared recording. A purpose-made major-key finale cue would still be a step up from the song's return, if the owner wants one.

Every line Amos says is voiced (Dec 20 2026; the clockwork and the watch shelf's 29 lines on Dec 21 2026, 987 credits; seven more on Dec 22 2026, 194 credits, then six for the round 19 fixes, 210 credits: the opening's second line re-said, the clockwork's and the emptied tube's own Hands, the three two-item answers; then the weight tube's hint pointing up to the clockwork and its nudge, round 20, 80 credits; 349 takes in all): 308 takes in "Grampa Werthers - Old & Cranky" (Eleven v4, one generation per line, never retried, each with a short acting tag such as `[dry]`, `[worried, low]` or `[alarmed]` sent before the words; 11,070 credits, through the ElevenLabs API). That is every message, hint answer and nudge, item look, the item tip, the win card's line and its five epilogue parts (said each with its own take, `voice_parts`), and the catch-alls (`{text, voice}`); the six payoff lines first recorded on Dec 16 2026 in "McGrodes - Gentle" (about 383 credits) were re-recorded so the game has one voice (their raw takes stay in `audio/voice/source/`, the new ones are in `audio/voice/source/werthers/`). David the narrator reads the opening, the death cards and the win's last word.

**No silent wrong-item try (round 17, nothing recorded).** The eight items' own catch-alls and the two setting ones had `{object}` or `{item}` in them, which no take can say, so a stuck player trying items was where Amos went mute. Each item now answers from a small pool of lines he has already recorded that name nothing and hold in any of the four rooms: since round 18 two of the item's own ("Dry, and warm from the stove. Not near the oil, mind."; "Commodore doesn't move for words. He moves for supper."; "The padlock's on the tap, down at the front."; the wet matches have one), then one shared line ("Not tonight. I've a lamp to light." or "That can stay where it is."): the shared lines are 8 of 23 slots (they were 10 of 16). Of the six two-item answers, one already had a take by its words, two say a recorded line that means the same until their own is recorded, and three are still captions. `python3 scripts/build_adventure.py --takes-wanted` lists what a batch would add (13 lines, 729 characters, about 320 credits: the three captions, the two stand-ins' own words, and a name-free line of each item's own); a line is used by itself as soon as `voices.json` has its words. `voice.py --report`: every line voiced but the three combination lines (the six captions written on Dec 21 2026 after the batch, Commodore's answers to the oil can, the S-hook, the twine, the hook and line and the crank, and the moth's Hand, were recorded on Dec 22 2026: 6 takes, 167 credits); `metadata.lint.route_voiced` makes a silent line on the winning route fail the showcase row.

## Proof

- `node tools/validate-adventure.mjs adventures/halfmoon-ledge/adventure.json --showcase --strict`: 0 errors, 0 warnings; checklist 20 pass, 0 fail.
- `python3 adventures/halfmoon-ledge/scripts/make.py prove`: exhaustive, 8,257 states, 0 soft-locked, a 26-action shortest win (Dec 21 2026, with the clockwork and the book upstairs).
- `node tools/playthrough/route-check.mjs halfmoon-ledge`: wins, 26 of 26.
- `play.cjs` (and `--mouse`), `tour.cjs` (54 stops: the dip to black on the stair, every room, the lamp's states, the clockwork (the tube open, the hook and line, the fishing, the winding, the fixed light), Commodore's reactions, the gulls and the moth, the climax, the win and all five deaths) and `footsteps.cjs`.

**The lamp room by its light (round 22).** Unlit, a dark wash and a darker sprite filter keep it "black as a boot" round the hatch's orange; once the lamp burns, the lighting variant's own `sprite_filter` warms Amos to the lamp (a fixed light a step less). The beam lies on the water as a flat oval of the sea's own pixels lifted toward the gold, never a shape that could read as a sail.
