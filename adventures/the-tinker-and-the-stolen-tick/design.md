# The Tinker and the Stolen Tick: design

Approved concept: `concepts/the-tinker-and-the-stolen-tick/concept.md` (Dec 27 2026, "go for it"). This page is that concept turned into build decisions; where the two differ, the concept wins and this page is wrong.

- **Audience:** all (King's Quest V danger, no adult themes). **Art:** 480x270 VGA pixel art, the house style. **Spelling:** en-GB. **Hero:** Jory Kettle, he/him.
- **Size:** 8 screens, 35-50 minutes for a first play. **Difficulty** 6 of 10.
- **Caps:** pictures $3.00 (up to $4.00 if re-prompts need it); ElevenLabs 26,100 credits (voices, music, sound). The agent casts.

## Story

Brindlemarch, Midsummer evening, one minute to seven. Mother Nettlebone, out on Nettle Fen, turns three hundred, decides that's enough birthdays, and hooks the Tick out of the Great Clock. Everything that knew what time it was stops: people, the sun, the river in mid-tumble. Animals never kept the hours, so they carry on. Jory Kettle, a travelling tinker asleep under his cart with his head in an iron skillet (iron turns aside a witch's work), wakes to a very polite kingdom. He must cross the Wending Wood, get past a wolf, a troll and the witch, bring the Tick home and wind the clock.

## Opening

About 27 s, 3 scenes, 5 narrator lines (David).

1. The kingdom at Midsummer: a new picture (`intro_kingdom`), the valley at sunset, green smoke on the fen; swallows cross, the camera drifts toward the smoke. "Brindlemarch, Midsummer evening. The Great Clock was a minute from striking seven." / "Out on the fen, Mother Nettlebone turned three hundred, and decided that would do."
2. The theft: the back of the Great Clock's glass face (the Bell Loft painting). A green thread slips in, hooks a bright spark out and whips it away; the music winds down. "So she took the Tick out of the clock." / "And everything that knew what time it was stopped."
3. The landing: a dissolve to the Fair Green exactly as play finds it, the camera pushing in on the cart. "Except one tinker, asleep with his head in an iron skillet. Iron turns aside a witch's work." Cut to play.

Then Jory sits up from under the cart (his wake pose) and turns to us: "Is it me, or has the fair gone very polite?" One locked line, then free hands. The rest waits for a Look.

## The first ten minutes

- The first foothold is visible in the first shot: one juggler's ball hangs lower than the rest, glinting, in plain reach, a sprite, with a hover name.
- Jory's second (unlocked) line points on: "Nobody's moving. Nobody but the goose, and she's no conversationalist. The clock's stopped, too. Now that I could take a look at." It names the goal (the clock), not the method.
- The goose, the clock tower door and the ball all answer at once. No danger in the first three rooms a player can reach (Green, Tower floor, Churchyard); the first danger is the Bell Loft beam, with a warning.

## Rooms

| Id | Room | Job | Life | Steps | Ways out |
| --- | --- | --- | --- | --- | --- |
| `green` | The Fair Green (start, hub, anchor) | foothold, jokes, payoff | Honoria the goose, Parsnip the donkey, sparrows | grass | tower door (up), lych-gate (left), east road (right) |
| `tower` | The Clock Tower | the quest, two warnings, the payoff deed | Tock swinging her legs, a mouse on the stopped gears | wood | door (down/left), ladder up |
| `loft` | The Bell Loft | vista, a trade, a danger | Glint hopping, pigeons on the yoke | wood | ladder down |
| `church` | The Churchyard | the clue room (witch-lore) | Absalom bobbing, crows, a hedgehog | gravel | lych-gate (right) |
| `cross` | The Crossroads | danger, a lock, a joke | Grisle, rabbits, a squirrel | leaf | west road (left), bridge road (right), bramble shortcut (danger) |
| `bridge` | The Troll Bridge | a lock, a trade, a danger, a vista | Mossback breathing, dragonflies | gravel, stone on the span | near bank (left), far bank (right, over the span) |
| `garden` | The Witch's Garden | dangers, clues, the lure, the climax | frogs, green chimney smoke; later the witch counting | gravel | bridge (left), cottage door |
| `parlour` | The Witch's Parlour | dangers, the goal | Sootkin's tail, the fire, the cauldron | wood | door (left) |

Every room is entered from the side it was left by. The ladder is climbed on screen both ways. The span is walked on screen both ways.

## The chain, with where each step is clued

| # | Deed | Needs | Gives | Clued by (before the need) |
| --- | --- | --- | --- | --- |
| 1 | Pluck the low ball out of the air (`green`) | - | `ball` | it glints; hint |
| 2 | Talk to Tock (`tower`) | - | the quest: `met_tock` | the stopped clock; Jory's second line; hint |
| 3 | Snip Honoria's ribbon (`green`) | `snips` | her gossip: the wolf chases anything round | she tugs at it; "Untie me, boy." |
| 4 | Throw the ball for Grisle (`cross`) | `ball` | the bridge road; the ball comes back | Honoria; his ear follows an acorn rolling (Look: "His eyes went after that acorn. All of him very nearly did."), a second route to the clue |
| 5 | Cloves to Mossback (`bridge`) | `cloves` from the cider-wife's bowl | numb troll | her painted sign: "CLOVES FOR THE TOOTHACHE" (close-up); he pokes the tooth and winces |
| 6 | Pull the tooth | `pliers`, numb | `gold_tooth`, the toll paid | "You come at me with those pliers, I'll bite 'em." |
| 7 | Scoop sand from the beach (`bridge`) | - | `sand` (kept) | it sparkles |
| 8 | Tooth to Glint (`loft`) | `gold_tooth` | `winding_key` | Tock: "Up. In a beak."; Glint: "Gold. Only gold. I have standards." |
| 9 | Scrub Absalom's stone (`church`) | `sand` | the three pieces of lore, asked one by one | "My fingers won't shift that. I'd want something gritty." |
| 10 | Jar the dandelion clock (`green`) | `jar` from the jam stall | `jar_seeds` | Absalom: seeds; the seeds "slip through my fingers"; the narrator's pun |
| 11 | Scour the skillet (anywhere) | `skillet` + `sand` | `skillet_bright` | Absalom: a witch's own face; the mirror face-down on the heap; the parlour mirrors nailed back to front |
| 12 | Snip the catmint (`garden`) | `snips` | `catmint` | Absalom; the bed's own label |
| 13 | Spill the seeds on the gate path | `jar_seeds` | `seeds_down`, the jar empty again | Absalom |
| 14 | Ring the bell; hide behind the woodpile | `seeds_down` | the witch counting; the cottage door open | the gate bell; the woodpile |
| 15 | Catmint to Sootkin (`parlour`) | `catmint` | the way to the jar | Absalom; the cat hisses |
| 16 | Wax in the ears, lift the jar | `wax` from the chandler | the Tick loose on the mantel | Tock: "Don't open her jar with your ears open." |
| 17 | Catch the Tick | `jar` | `jar_tick` | Tock: "something with a lid; he's quick" |
| 18 | Face the witch | `skillet_bright` | the cuckoo flown | all of 11, and Jory's line at the door |
| 19 | Set the Tick by Tock, wind the clock (`tower`) | `jar_tick`, `winding_key` | the ending | Tock |

Two tracks braid at the troll: the key (5, 6, 8) and the lore (7, 9). Past the wolf they go in any order.

### No soft-locks

- Nothing needed twice is consumed: `sand`, `snips`, `pliers`, `wax` and the ball stay. `cloves` and `catmint` are consumed on their one use. The jam stall has one jar; `jar`/`jar_seeds`/`jar_tick` are one thing changing (`transform_item`).
- The seed clock never runs out. If the seeds are spilled before the bell, they stay down. If the jar is full in the parlour, Jory tips it on the fire (fizz, "She'll never miss that one") and it is empty.
- The witch, once counting, never finishes, so the garden can be left and come back to for anything forgotten (wax, the skillet's scour, the catmint).
- Leaving the parlour with the Tick is the climax. Without the bright skillet Jory stops at the door once ("If she sees me, I'll want something better than a sooty pan between us.") and may turn back into the room: with `sand` and `skillet` in the pack he can scour there and then; if the sand was never taken, the parlour's hearth has a pail of scouring ash marked for the witch's own pans, which does the same job. A second step out without it is death 8, and Undo returns to the parlour.
- `winding_key` may be missing when the Tick comes home: Glint still trades then, and the troll is always reachable.

## The dangers (eight, each warned once first, each played on Jory)

| # | Title | Where, the act | The warning | The scene |
| --- | --- | --- | --- | --- |
| 1 | A Shortcut, He Said | `cross`, the bramble path | "That's a lot of boots." He backs out | He walks in, the wolf tucks in a napkin and strolls after; a gulp; a boot is tossed back |
| 2 | Hard Water | `bridge`, onto the span unpaid | A hand sets him back down: "Toll." | Flicked off onto the stopped river, flat |
| 3 | Ding, Dong, Down | `loft`, out along the beam | It creaks and sags; dust; he steps back | The beam gives, he falls past the bell |
| 4 | Root Cause | `garden`, the mandrake | The label; the leaves shiver, a whine starts | The root comes up screaming; over he goes, stiff as a plank |
| 5 | Garden Variety | `garden`, the bell with no seeds down | The gnome row; she comes out, peers, goes in | She finds him; a tap of a needle; a gnome |
| 6 | Old Before His Time | `parlour`, the jar with ears open | Tock; his temples go grey, he snatches back | Beard, stoop, stick, dust, a cap |
| 7 | A Moment's Refreshment | `parlour`, the Stillwater | The label; one sniff and his eyelids stick | He sips and sets, mid-swallow |
| 8 | Cuckoo | `garden`, facing her with no mirror | Absalom, the mirrors, his line at the door | Green feathers; a small surprised cuckoo hops out of his boots |

## Secrets (four; no condition reads them)

- **The Quietest Scream**: `mandrake_waxed` (Use beeswax on the mandrake: he keeps a sulky root).
- **Every Ball Caught**: `ball_returned` (Use the ball on the gap in the ring after the wolf is done with it). The finale draws from the same flag.
- **Beg Your Pardon**: Talk to all four he borrowed from (chandler, cider-wife, jam-seller, dandelion girl) after borrowing.
- **Good Boy**: three throws for Grisle.

The direct route finds none of them.

## The climax and the ending

- The climax is one locked moment in the garden: she looks up from her counting ("Nine thousand and... THAT'S MINE."), rises, draws a needle, casts; Jory raises the skillet (his own pose); the green bolt strikes it and turns; she sees herself ("Oh. Oh, I've let myself go."); a puff of green feathers; a cuckoo flaps off over the fen, shouting. A beat of the garden as it is now. Then free play.
- The jar set down (a pose), Tick and Tock spin up together. The key turned (a pose, a ratchet). The Great Clock strikes. A cutscene on the green: every frozen person finishes what they were doing, the light warms, the crowd applauds the wrong thing.
- The win card is the clock's face with the cuckoo out of her door. Jory: "Seven o'clock. Right on time." The narrator closes.

## Passwords

`OVERBRIDGE` (far side, toll paid, tooth in pocket), `COUNTING` (behind the woodpile, the witch counting), `HOMEWARD` (the garden, the Tick in the jar, the cuckoo flown). Each state is replayed from the route.

## Rulings (no later fix undoes these)

- Exactly the approved concept: eight rooms, this cast, this chain, these deaths, these secrets.
- No timing or dexterity puzzles. Nothing on a clock: the kingdom has none.
- Frozen people never move until the finale. Not a blink. Their stillness is the joke.
- Scene 2 of the opening shows the back of the clock face, as the concept says, though play visits that room later.
- Not in `adventures/manifest.json`. No engine changes.

## Engine requests

None so far.

## Rounds

