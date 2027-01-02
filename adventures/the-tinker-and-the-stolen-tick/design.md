# The Tinker and the Stolen Tick: design

Approved concept: `concepts/the-tinker-and-the-stolen-tick/concept.md` (Dec 27 2026, "go for it"). This page is that concept turned into build decisions; where the two differ, the concept wins and this page is wrong.

- **Audience:** all (King's Quest V danger, no adult themes). **Art:** 480x270 VGA pixel art, the house style. **Spelling:** en-GB. **Hero:** Jory Kettle, he/him.
- **Size:** 8 screens, 35-50 minutes for a first play. **Difficulty** 5 of 10.
- **Caps:** pictures $6.00 (the owner raised it from $3-4 on Dec 27 2026: "dont skimp on the polish and visuals"): every deed and death has its own drawn pose, and a weak picture is redrawn, not patched; ElevenLabs 26,100 credits (voices, music, sound). The agent casts.

## Story

Brindlemarch, Midsummer evening, one minute to seven. Mother Nettlebone, out on Nettle Fen, turns three hundred, decides that's enough birthdays, and hooks the Tick out of the Great Clock. Everything that knew what time it was stops: people, the sun, the river in mid-tumble. Animals never kept the hours, so they carry on. Jory Kettle, a travelling tinker asleep under his cart with his head in an iron skillet (iron turns aside a witch's work), wakes to a very polite kingdom. He must cross the Wending Wood, get past a wolf, a troll and the witch, bring the Tick home and wind the clock.

## Opening

About 30 s, 3 scenes, 5 narrator lines (David).

1. The kingdom at Midsummer: a new picture (`intro_kingdom`), the valley at sunset, green smoke on the fen; swallows cross, the camera drifts toward the smoke. "Brindlemarch, Midsummer evening. The Great Clock was a minute from striking seven." / "Out on the fen, Mother Nettlebone turned three hundred, and decided that was quite enough birthdays."
2. The theft: the back of the Great Clock's glass face (the Bell Loft painting). A green thread slips in, hooks a bright spark out and whips it away; the minute hand shudders and stops one notch short of seven on the word "stopped", as the music winds down. "So she took the Tick out of the clock." / "And everything that kept the hours stopped.", over a cut down to the fair as it stopped: the juggler laughing up at six balls under the clock (`stopped_fair`, the card's cover).
3. The landing: a dissolve to the Fair Green exactly as play finds it, close on Jory asleep with the skillet round his head, easing back to the whole fair; one last green wisp comes down on him and pings off the iron. No music here: the stopped fair's thin tune comes in with the room. "Except one tinker, asleep with his head in an iron skillet. Iron turns aside a witch's work." Cut to play.

Then Jory sits up from under the cart (his wake pose) and turns to us: "Is it me, or has the fair gone very polite?" Then the goal line. Both are locked, so an early click is answered after them and never costs the goal.

## The first ten minutes

- The first foothold is visible in the first shot: one juggler's ball hangs lower than the rest, glinting, in plain reach, a sprite, with a hover name.
- Jory's second line points on: "The clock's stopped, too. Now that I could take a look at." It names the goal (the clock), not the method.
- The goose, the clock tower door and the ball all answer at once. The first step up the east road before he has met Tock turns him round once, with a reason ("The clock first. That's the one thing here I might mend."); a second step goes. No danger in the first three rooms a player can reach (Green, Tower floor, Churchyard); the first danger is the Bell Loft beam, with a warning.

## Rooms

| Id | Room | Job | Life | Steps | Ways out |
| --- | --- | --- | --- | --- | --- |
| `green` | The Fair Green (start, hub, anchor) | foothold, jokes, payoff | Honoria the goose, Parsnip the donkey, sparrows | grass | tower door (up), lych-gate (left), east road (right) |
| `tower` | The Clock Tower | the quest, two warnings, the payoff deed | Tock swinging her legs, a mouse on the stopped gears | wooden boards | door (down/left), ladder up |
| `loft` | The Bell Loft | vista, a trade, a danger | Glint hopping, pigeons on the yoke | creaky boards | ladder down |
| `church` | The Churchyard | the clue room (witch-lore) | Absalom bobbing, crows, a hedgehog | gravel | lych-gate (right) |
| `cross` | The Crossroads | danger, a lock, a joke | Grisle, rabbits, a squirrel | dirt | west road (left), bridge road (right), bramble shortcut (danger) |
| `bridge` | The Troll Bridge | a lock, a trade, a danger, a vista | Mossback breathing, dragonflies | gravel | near bank (left), far bank (right, over the span) |
| `garden` | The Witch's Garden | dangers, clues, the lure, the climax | frogs, green chimney smoke; later the witch counting | dirt | bridge (left), cottage door |
| `parlour` | The Witch's Parlour | dangers, the goal | Sootkin's tail, the fire, the cauldron | wooden boards | door (left) |

The steps are recorded ones from the shared footstep library (`tools/sounds/footsteps`, `advkit.footsteps.use_surface`; `STEPSETS` in `scripts/build_adventure.py`), copied into `audio/steps/`: grass, wooden boards, creaky boards in the loft, gravel, the dirt of the crossroads and the witch's path (Jan 2 2027; the code-made steps are gone).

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
| 7 | Scoop sand from the beach (`bridge`) | - | `sand` (kept) | it sparkles; the pickup and the item both say "Gritty. It'd take the skin off a turnip." and "Good for scouring", the word the stone and the pan ask for |
| 8 | Tooth to Glint (`loft`) | `gold_tooth` | `winding_key` | Tock: "Up. In a beak."; Glint: "Gold. Only gold. I have standards." and "I come to you. You do not come to me." (she hops along to a near post to trade, so nobody walks the beam) |
| 9 | Scrub Absalom's stone (`church`) | `sand` | the three pieces of lore, asked one by one | "My fingers won't shift that. I'd want something gritty." |
| 10 | Jar the dandelion clock (`green`) | `jar` from the jam stall | `jar_seeds` | Absalom: "Seed, mind. Something that'd grow. Sand she'd only sweep."; the seeds "slip through my fingers"; the narrator's pun |
| 11 | Scour the skillet (anywhere) | `skillet` + `sand` | `skillet_bright` | the skillet's own Look, from the start: "Gran could see her face in this once. Mostly soot, now."; Absalom: a witch's own face; the mirror face-down on the heap; the parlour mirrors nailed back to front; the sooty skillet tried on the cottage door: "Iron let her spell slide off me when she wasn't aiming. This time she'll aim. I don't want it sliding off. I want it going home." |
| 12 | Snip the catmint (`garden`) | `snips` | `catmint` | Absalom; the bed's own label |
| 13 | Spill the seeds on the gate path | `jar_seeds` | `seeds_down`, the jar empty again | Absalom |
| 14 | Ring the bell (one locked deed: he rings and ducks behind the woodpile, seeds or not) | `seeds_down` | the witch counting; the cottage door open | the lit window shows the need: she sits knitting by the bell jar ("There he is. And there she is. She'd have to come out, and stay out."); a ring with no seeds ends "She wants something to keep her."; the woodpile's Look: "Room behind there for one tinker, folded." |
| 15 | Catmint to Sootkin (`parlour`) | `catmint` | the way to the jar | Absalom; the cat hisses |
| 16 | Wax in the ears, lift the jar | `wax` from the chandler | the Tick loose on the mantel | Tock: "Don't open her jar with your ears open." |
| 17 | Catch the Tick | `jar` | `jar_tick` | Tock: "something with a lid; he's quick" |
| 18 | Face the witch | `skillet_bright` | the cuckoo flown | all of 11, and Jory's line at the door |
| 19 | Set the Tick by Tock, wind the clock (`tower`) | `jar_tick`, `winding_key` | the ending | Tock |

Two tracks braid at the troll: the key (5, 6, 8) and the lore (7, 9). Past the wolf they go in any order.

### Good ideas that aren't the answer (each gets its own line)

| The try | The answer |
| --- | --- |
| The hand mirror on the heap | "More crack than mirror. I'd want one that's all in one piece. And a decent size." |
| The parlour's mirrors, by hand or with the pliers | "She's painted the glass black, then nailed it up for good measure. Three hundred years of not looking." With the lore heard and the pan unscoured: "Anything'll do for a mirror, if it takes a shine." |
| Bright skillet on the counting witch | "She'd have to look up. And there's no curse in it to send home yet." |
| Wax on the Tick in his jar | "Wax keeps him out of my ears. Nothing keeps him out of hers." |
| Seeds on the cottage step | "She'd sit and count in the doorway, and I'd be no further in. Out by the gate." |
| Sand on the gate path | "Not seed. She'd have a broom to that." |
| The jar at the Stillwater | "One jar, and I've better plans for it." |

Awake although the world has stopped: Mossback ("Time? Never had the use of it. There's toll, and there's not toll.") and Absalom ("Stopped? My dear boy, I stopped in the year of the wet harvest. One hardly notices a second go."). The Tick alone is harmless; Tock: "It's what she's stored that will hurt you. On his own he is only a tick." The roar pours out as the bell jar lifts, then dies to one small tick: "Is that all you are?" He may leave the parlour without the Tick and come back.

### Items

| Item | Found | Used on | Kept? |
| --- | --- | --- | --- |
| `pliers`, `snips`, `skillet` | the starting pack | tooth; ribbon, catmint; scoured | kept (the skillet becomes `skillet_bright`) |
| `ball` | green, in the air | wolf; the ring (secret) | kept; leaves only into the ring, and can be plucked again |
| `jar` > `jar_seeds` > `jar` > `jar_tick` | green, jam stall | seeds; gate path; the Tick; the clock | one jar, changing |
| `wax` | green, chandler | the bell jar; the mandrake (secret) | kept |
| `cloves` | green, cider stall | the troll | used up (more in the bowl until then) |
| `sand` | bridge | the headstone; the skillet | kept |
| `gold_tooth` | bridge | the magpie | traded |
| `winding_key` | loft | the clock | kept to the end |
| `catmint` | garden | Sootkin | used up (the bed has more) |
| `mandrake` | garden | nothing (secret) | kept |

### Points (40) and hints

ball 1, Tock 2, goose 2, wolf 3, cloves 1, tooth 4, sand 1, key 4, headstone 3, seeds 2, skillet 3, catmint 1, seeds spilled 2, witch out 3, cat 2, jar lifted 2, the Tick caught 1, the curse turned 2, home 1. Every step has a nudge, then an answer, in Jory's words.

### The middle walk, beat by beat

0-3 the green, the ball, the tower. 3-6 Tock, the goose. 6-9 the wolf. 9-13 the bridge, back to the green for cloves if he hasn't any, the tooth, the sand. 13-20 the walk home with a tooth and sand, one new beat a screen (Grisle: "We needn't mention it."; Honoria, after the lore: "You've been talking to the dead. It shows."), the loft, the churchyard, the green's jar of seeds. 20-23 out again (Mossback: "Go on over. Mind the step."). 23-31 the garden: the window, the gnomes, the lure. 31-36 the parlour. 36-39 the standoff. 39-43 the walk home, the clock.

### No soft-locks

- Nothing needed twice is consumed: `sand`, `snips`, `pliers`, `wax` and the ball stay. `cloves` and `catmint` are consumed on their one use. The jam stall has one jar; `jar`/`jar_seeds`/`jar_tick` are one thing changing (`transform_item`).
- The seed clock never runs out. If the seeds are spilled before the bell, they stay down. If the jar is full in the parlour, Jory tips it on the fire (fizz, "She'll never miss that one") and it is empty.
- The witch, once counting, never finishes, so the garden can be left and come back to for anything forgotten (wax, the skillet's scour, the catmint).
- Leaving the parlour with the Tick is the climax. Without the bright skillet Jory stops at the door once ("If she sees me, I'll want something better than a sooty pan between us.") and may turn back into the room: with `sand` and `skillet` he can scour there and then. If the sand was never taken, the hearth's pail of ash does the same job (`skillet` + the pail gives `skillet_bright`). The pail is a plain "Ash. Every hearth has one." until that line has been said with the pan unscoured and no sand in the pack; then its Look adds "Gritty, too." A second step out without the bright skillet is death 8, and Undo returns to the parlour.
- The two ball secrets never close each other: the ball put back in the ring can be plucked out again (that clears `ball_returned`), and the finale reads the flag as the clock is wound.
- A right idea is never refused for being early. Seeds, wax, cloves and the jar can all be taken on the first screen, each with a line that says why he'd bother ("No earthly use to me. Pretty, though."), and Absalom answers what is already in the pack.
- `winding_key` may be missing when the Tick comes home: Glint still trades then, and the troll is always reachable.

## The dangers (eight, each warned once first, each played on Jory)

| # | Title | Where, the act | The warning | The scene |
| --- | --- | --- | --- | --- |
| 1 | A Shortcut, He Said | `cross`, the bramble path (retired once Grisle has fetched: "I shouldn't. Nothing down there but my larder.") | "That's a lot of boots." He backs out | He walks in, the wolf tucks in a napkin and strolls after; a gulp; a boot is tossed back |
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

- At the parlour door Jory turns to us: "She'd not look up for me. She'll look up for that ticking." Then the concept's line about the pan.
- The climax is two locked moments with one free beat between them, and no clock on it. **Locked:** she looks up ("Nine thousand and... THAT'S MINE."), rises, draws a needle and holds it on him: "Hold still, dear." **Free, for as long as the player likes:** no way out answers ("Not with my back to her."), and the player must use the bright skillet, on her or on Jory. Free, however often: Look, Talk, looking at items, clicks on the floor and the ways out. A Hand on her, or a wrong item on her or on Jory, warns once ("That's not going to stop a curse."); a second is death 8, with Undo to the standoff (the warning cleared). After three free acts Jory mutters "Something with a shine to it, Jory." **Locked:** he raises the pan (his own pose); the green bolt strikes it and turns; she sees herself ("Oh. Oh, I've let myself go."); a puff of green feathers; a cuckoo flaps off over the fen, shouting. Without a bright skillet there is no standoff: death 8 plays as she casts.
- The walk home is alive, one unlocked beat a screen, never in the way: the cuckoo shouts somewhere overhead at the bridge and Mossback lifts one finger in salute; at the crossroads Grisle eyes the round jar and makes himself look away; on the green Honoria: "Well? Wind it, boy."
- The jar set down (a pose), Tick and Tock side by side. The key turned (a pose from the far side of the lock, so the works, Tock and the Tick stay in sight), "Ready? After you.", and the wheels turn. Then the film: the stopped fair, a clock heard to tick, and the seven strokes of the bell, one to a shot and one joke to a stroke: the cuckoo out of her door, the mayor, the cider-wife, the chandler and the jam-seller, the girl, the juggler, and everyone, as the light goes down to dusk and the lanterns come up. It lands back on the living green, Jory at the tower door, and the card opens over the fair.
- The win card is the clock's face with the cuckoo out of her door. Jory: "Seven o'clock. Right on time." The narrator closes.

### The frozen fair: each joke planted, then finished

| Who | Frozen as | His Look says | Finishes |
| --- | --- | --- | --- |
| The juggler | arms up, a ring of balls in the air | "Six balls, and he hasn't dropped one. Mind you, he hasn't caught one either." (after the pluck: the gap) | catches five and gropes for the sixth; with `ball_returned`, all six, and a bow |
| The mayor | on a crate, one finger up, mouth on a syllable | "'And in con-,' by the look of it. He's been about to finish for some time." | "-clusion!" |
| The dandelion girl | cheeks full, blowing | "One breath, and a whole clock of seeds." | blows at a bare stalk, and frowns |
| The cider-wife | mid-pour, the cider hanging in a rope of gold | "It's stopped just short of the mug. I know people who'd weep." | the mug fills; she looks into her clove bowl |
| The chandler | holding a candle to the light | "She's looking at that wick as if it owes her money." | looks at the gap in her wax |
| The jam-seller | his hand out for the money, over an empty jar | "He's got his hand out for the money, and the jar's still empty. I call that confidence." | closes his hand on nothing |
| The crowd | hands an inch apart | "Clapping, very nearly." | applaud the wrong thing |

## Passwords

`OVERBRIDGE` (far side, toll paid, tooth in pocket), `COUNTING` (behind the woodpile, the witch counting), `HOMEWARD` (the garden, the Tick in the jar, the cuckoo flown). Each state is replayed from the route.

## Rulings (no later fix undoes these)

- Exactly the approved concept: eight rooms, this cast, this chain, these deaths, these secrets.
- While she counts, the witch looks up for nothing but the Tick. Jory may walk past her, talk to her, try items on her and ring the bell; she brushes him off ("Four thousand and six, shoo, four thousand and seven") and never kills him. A clear strip of floor runs round her.
- Honoria's thank-you for the snip is the approved concept's own line, word for word ("That wolf at the crossroads? Chases anything round. Can't help himself. A disgrace to the waistcoat."). It stays; three Designers have asked for a vaguer one.
- No timing or dexterity puzzles. Nothing on a clock: the kingdom has none.
- Frozen people never move until the finale. Not a blink. Their stillness is the joke.
- Scene 2 of the opening shows the back of the clock face, as the concept says, though play visits that room later.
- Not in `adventures/manifest.json`. No engine changes.

## How it is staged (decided in round 1's fixes)

- **The bridge** runs behind its near parapet (`bridge.WALL`, a `view.foreground` cut), so the wall hides him to the shins. Mossback's own arm does the grabbing (`troll_reach`), and he shuffles up to the bank to have the tooth out.
- **The loft ladder** is climbed on screen both ways, behind the hatch's front rim (`loft.RIM`, only while the flag `climbing` holds).
- **The mantel** is higher than Jory: he stands on a three-legged stool drawn into the `mantel`, `jar_up_stool` and `jar_on_stool` sets.
- **The standoff** keeps him to a few inches of path by the step (a `walk_area_variants` floor), and every way out, prop and wrong item is answered in place, so the pan always comes up facing her.
- **The green at seven** is a second painting (`green_dusk`) and second figures, shown by one flag (`seven`) that nothing else reads.
- **Hints** follow the evening: the last one whose conditions hold is said, so each list runs in the order of play.

## Engine requests

- On a touch screen nothing says how to change the verb: the right-click badge is hidden and no badge about the chip or a long press takes its place (`VerbNudge.tsx`).
- The Items tab hops from edge to edge while a `camera_zoom` or a locked moment runs (`itemTray.ts` picks a free spot again at each step); it could keep its place, or fade, until the moment ends.
- A line with a speaker's portrait is laid out at full width, then twice more as the portrait comes in: three line breaks in 0.4 s. The box could keep the portrait's room from its first paint.
- An item that nothing answers still walks him the whole way for the refusal; an `in_place` for catch-alls beyond some distance would answer it from where he stands.
- A portrait line slid to the right of the hero (`subtitleBand.ts`, `right()`: x1 at most 0.965) ends 5 px over the hint button at 1920x1080, which `play.cjs` counts as a route error (the green's goose lines, with `subtitle_position: "bottom"`). 0.955 would clear it.
- `make.py check` reads sprites without node-canvas unless it is installed at the repository root; CI has it and measures drawn pixels, so a stand spot can pass here and fail there. Install `canvas` before trusting `--strict`.
- A `move_object` run's end leaves its object undrawn until the view's next render (a timer 20 ms after the end); on a loaded machine that was up to half a second (the freed goose). Worked round with a still under it; `ObjectRunner` could draw the end point until the object is back.
- A cinematic scene that hands over by `cut` is drawn once more at its own time 0 before the next one shows (`IntroCinematic.tsx`: `sceneStart` is reset before React swaps the scene), so a figure snaps back to its first frame for an instant. The ending here uses a 0.08 s `dissolve` instead, whose held frame hides it.
- The item tray, opened by a click on its tab, stayed over a staged moment for two reviewers in round 5 (the curse and Glint's trade, 1366x768 and 1280x720), though `trayFold.ts` folds it there. Not reproduced by script on the newer shared player.
- A click on the Items tab after hovering it falls through to the room, because the open tray's header is shorter than the tab it replaces; on the left edge the tray's name tip runs off the screen.
- `hideVerbLabel` hides the verb and the hover names for as long as a `camera_zoom` is held, not only while it moves. The standoff eases back to 1x because of it.
- A `shake` can open a dark strip at the picture's edge, and a phone's scroll arrow can cover a dialogue choice.
- `check-package-in-browser.cjs` listens for the room sound before a 30 s opening is over.

## Rounds

- Design review 1 (independent Designer, on paper): 8.7, not ready. All 14 improvements adopted: the skillet's missing clue, the witch at her window, one rule for what she notices, the standoff, the frozen fair table and the smaller lines.
- Design review 2 (a fresh Designer): 9.1, ready to build. All eight items adopted.
- Script pass (an independent script editor, before any batch was recorded): 8.0 as written; all of its roughly 80 fixes taken (lines that contradicted the picture or the state, numb-mouth spellings a voice can't read, "not X, it's Y", repeats).
- First self-pass in the running game (no score): every death, the grab, the standoff, the lure and the ending filmed and restaged; the troll's arm drawn for the grab; Jory wakes on open grass clear of the captions; a password start lacked his pliers and snips (found by route-check, fixed); the numb troll stayed under the happy one (fixed).
- Soft-lock proof (Dec 27 2026): `make.py prove`, four segments, 2,269,729 states, every one exhaustive, 0 soft-locked, about 16 minutes with two at a time. An earlier run flagged one segment: its milestone forbade beating the witch before fetching the clock key, which is a fair order of play; the milestone was corrected, not the game.
- Round 1 (six independent reviewers, commit a99e36ef): whole game 8.64 (Critic 8.7, Designer 8.7, Player 8.6, Director 8.6, Builder 8.6), the Polish Lead's own pass 8.1; nobody ready. What they agreed on: the ending told seven o'clock with one stroke and cut back to an empty tower; running from the standoff broke its staging; hints and the walk home went quiet after the bridge; deeds whose hand and thing don't meet (the bell jar, the key, the tooth, the Tick into his jar); the troll's arm; portraits that don't follow the story; one joke rhythm in Jory's looks. 341 unrecorded lines were listed as pending, not marked down.
- Round 1's fixes: the ending rebuilt as eight shots on the bell's seven strokes, landing on the living green; the standoff staged from one spot with the camera in, a bolt that travels from her needle to his pan and home, and one click from the parlour door; the lift, the catch, the key, the tooth, the grab, the mandrake and the ladder redrawn and restaged so the hand meets the thing; hints for every stage of the middle and the walk home, and a beat a screen on that walk; faces that follow the story; a contact shadow under everybody who stands on the ground; a picture on every death card; a new cover; new ground in three rooms; the unrecorded lines rewritten for rhythm; thinner music for the stopped kingdom, a slow piece for the churchyard and the tune with the Tick in it on the way home. 21 more pictures, $1.41; no ElevenLabs credits.
- Soft-lock proof (Dec 28 2026, after round 1's fixes): `make.py prove`, all four segments exhaustive, 3,884,849 states, 0 soft-locked, about 24 minutes of search. The route, start to win, plays by mouse with no errors, and the tour's 47 stops pass.
- Round 2 (six fresh reviewers, commit 83101c73): whole game 9.03 (Critic 9.1, Designer 9.15, Player 8.9, Director 8.9, Builder 9.1), the Polish Lead's own pass 8.6; nobody ready. What they agreed on: deeds told or done at arm's length (the dome, the key, the cloves, the magpie's trade, the Tick set home behind Jory's head); the curse's bolt never joining needle to pan; her portrait over her own face in the standoff and her exit played behind it; "SEEDS" with no reaction; a standoff he could still stroll out of (its floor was listed second, and the engine takes the first that holds); the red ball answering as the juggler; death cards over their own jokes; five fairgoers still frozen after seven. 442 unrecorded lines were listed as pending, not marked down.
- Round 2's fixes: a stool set down, climbed and put away for everything on the mantel; the jar held up and the Tick into its mouth; the key turned in the hole itself; cloves over the troll's own palm; whatever he has taken held up to us while he talks about it; the curse drawn whole from needle to pan to her face, its burst going out as it leaves; the standoff with no portrait on her and a floor he can't leave; her appalled face on the word itself; the cuckoo shouting from the bell post before she goes; all eight death pictures recomposed round the words; everybody busy after seven, and Jory's cap in the air; the Tick seen stolen in the opening, with the birds still flying; the ball in front of the juggler; hints that wait for the clue behind them; stand spots clear of people. 6 more pictures, $0.40; no ElevenLabs credits.
- Round 3 (six fresh reviewers, commit c4faa00c): whole game 9.22 (Critic 9.3, Designer 9.3, Player 9.2, Builder 9.2, Director 9.1), the Polish Lead's own pass 9.0; nobody ready. What they agreed on: Mossback waving him over before the tooth joke when the seeds are already in the jar; Jory standing on the name he has just uncovered; the magpie's trade never passing beak to hand; the pan silver from the first shot and never shown bright; the finale going to black and back to the same picture; death cards that contradict their deaths; the tooth coming out three times. 435 unrecorded lines were listed as pending, not marked down.
- Round 3's fixes: a full-frame shot of what the witch sees in the pan; the cloves, the tooth, the fetch and the trade each played hand to hand and held to their end; one sooty pan until he scours it, then the bright one held up; the film ending on the room it was all along; a mayor's balloon for "...clusion!"; Tock's second face; the grab, the topple, the gnome's curse and the snip redrawn; five death pictures remade from the live state; hints, Tock, Absalom and the goose keeping up with every order of play; nobody naming the climax's answer before the player finds it; no small talk under the needle. 1 more picture, $0.07; no ElevenLabs credits.
- Round 4 (six fresh reviewers, commit 06e44c34): whole game 9.28 (Player 9.4 and ready, Critic 9.35, Designer 9.3, Director 9.25, Builder 9.1), the Polish Lead's own pass 9.1. The worst find was the Builder's: the game saves itself on every room change and point, wherever the staging has got to, and two of those saves couldn't be finished (at the standoff before her needle was up, and at the lift before the Tick was out). The proof can't see it, because it applies every beat at once.
- Round 4's fixes: she answers from the moment she rises, points land where the room is at rest, and `playthrough/restores.mjs` (in `make.py check`) takes every autosave on the route and has to win from it; the wax and the bright pan work on Jory himself; hints name only what he has seen, and `hints.mjs` fails when two rooms' hints point at each other; the last two things go in wherever on the clock he puts them. Pictures (three, about $0.20): the poster redrawn clean with its balls put in by code (five of them in the last film if he kept the sixth), the pan seen from her side with Jory peering over it, and Glint on the wing with three places about the fair for Honoria. In code: the great bell cut from the loft and swung for the first stroke, the balls going round before they stop, one ball in the wolf's fetch, the tooth in its pliers from the pull to the end of the line, no fade in the brambles, the lost boots, the label.
- Rule from round 4: points and room changes go in the beat where the room is at rest, and every death card's Restore is tried as well as its Undo.
- Round 5 (six fresh reviewers, commit e9e4843e): whole game 9.37 (Player 9.45, Critic 9.4 and Designer 9.4, all three ready; Director 9.3 and Builder 9.3 not), the Polish Lead's own pass 9.25. What they agreed on: her front door shut in the pan shot and open either side of it, a pan shot that could shrink off the edges of the screen, the kingdom's evening reading as sparks and not one stream, a tray open over the staged moments (shared player), and a hand-made save in the middle of a staged moment (fixed in the shared player: no save until the room is at rest). About 490 unrecorded lines were listed as pending, not marked down.
- Round 5's fixes: one stream from the dome over the shelf and into the fire; the door open in the pan shot and no second push; the witch's smoke and windows from the first line of the film; the jar in his hands at the three homeward lines; the window showing what has been taken; the bramble tunnel darkening in one set of drawings, with no flash back into the light; the bell pulled by a rope that stays in his fist; the Tick in the jar before its lid; four death cards that keep their joke in a narrow window; Honoria, Mossback, Parsnip, the crow and the loft's view answering the evening the player has actually had; every thing in the garden answering Move while her needle is up, with the camera eased back so the names are there to read; the ribbon worth clicking. One picture edit, $0.07; no ElevenLabs credits.
- Rule from round 5: a thing drawn in one light and then another is one set of frames, never two sets with a walk between them; and a line that knows about the quest is gated on somebody having told him.
- Round 6 (six fresh reviewers, commit 231c321c): whole game 9.41 (Critic 9.45 and Designer 9.45, Director 9.4, all ready; Player 9.4 and Builder 9.35 not, over one bug each), the Polish Lead's own pass 9.3. The two bugs: trying the bridge once with Mossback numb brought the aching Mossback back beside him, and Tock refused the winding key once her brother was home. What else they agreed on: words the picture didn't bear out (nailed mirrors hung on wire, a saint and a donkey in a window of coloured flecks, "up the chimney" over a stream pouring down), the Tick's jar leaving his arms on the way down, a stool from nowhere, and lines and hints lagging behind odd orders of play.
- Round 6's fixes: a close-up of the church window; mirrors nailed twelve to a frame; the knitting on the chair from both sides of the glass; the evening leaping up the flue with the hours in it; one real stool, climbed, carried round and left standing; a walk with the jar in both arms; Grisle on a real stride; Mossback leaning to the pliers with his seat where it was, and one gold tooth, one side; the witch's change in nine frames with the feathers left on the path; the opening's thread crossing the kingdom and going in at the dial, and coming in from the fen's side in the next shot; the camera in on Tock for what was taken; Parsnip's own evening; the Tick let out of his jar; Tock taking the key; every room's hint knowing he is home; each fairgoer's own refusal. Seven pictures, $0.47; no ElevenLabs credits.
- Rule from round 6: an effect that shows somebody again after a staged moment shows him as he was before it, whatever state that is; and a line that names what a thing is made of, how it is fixed or how big it is gets checked against the picture at 200%.
- Round 7 (commit 2c41ac53, fresh reviewers): the first room's panel 8.95 (Builder 9.2 and Critic 9.1 ready; Player, Designer and Director 8.9 and the Polish Lead 8.7 not), the Polish Lead's own pass on the whole game 9.4. All six named the same thing first: the goose the room is about was tied to nothing you could see, and her ribbon could not be clicked. Then: a jar in his hand he hadn't taken yet, Hands that were told and not shown, eight people sharing three refusals, the clock's own caption over the clock, and staged beats timed so close to the pose before them that a slow machine played both at once.
- Round 7's fixes: the lead drawn from her rosette to a double bow on the stall (cut, it hangs there), and she shakes herself and walks off from it; a bare hand in the seeds; the wave, the handshakes, the chain, the wool and the gnomes shown on him; three refusals each, nobody's shared, and some forty answers for what he starts with; the clock's lines at the foot of the picture; the stallholders' light the same in the opening and in play; he gets up by way of one knee, the blanket round his shins; the farmers face the mayor; the juggler's ball clear of the cloves and in his hand when he takes it; a drip of cider that stops short; the sign close-up redrawn from the room's own; the curse held on the pan's rim before it goes; the smoke growing from the chimney; the card's pigeon crossing; Honoria one goose when she speaks, and named once she has said so; the evening's flames burning off the logs and up to the arch; the jam jar one size; one walk to the clock with something in his hand; the jar held up for as long as they talk about it; arms and hips in his walk toward us and away. `parts/shared.py` SEQ now starts a beat from the end of the pose before it, not from a clock.
- Rule from round 7: whatever the words say is tied, held or joined to something needs that join drawn, in the open, and clickable; and a beat that follows a pose hangs off the pose.
- Round 8, the first room (commit b7846a24, six fresh reviewers): Builder 9.3, Critic, Player, Designer and Director 9.2, all five ready; the Polish Lead 8.8, not.
- Round 8's fixes: at the cider stall he goes up to the counter for the deed and steps out onto the grass to talk about it; he says what he is doing while his hand is still on it (REACH in `parts/shared.py`); the view keeps its captions at the foot, off the clock; the item tip waits for his first pickup; the jar one jar in every pose, and in sight all the way into his hand; the freed goose clear of the bow, with her rosette on the grass; Hand and Talk on himself said to us; Move on a person ends in front of them; what iron does and doesn't do, said when the skillet is tried on the frozen; the scenery's own refusals; the sign's line breaks; two contradicted facts (the ball is leather; he had only just lain down).
- Rule from round 8: a deed's line is said while the hand is still out, and nobody shows off a find from behind somebody else.
- Round 9 (commit e0972a36, twelve fresh reviewers, proved start to win: 9.9 M states, none stuck): whole game Critic and Player 9.5, Designer 9.45, Director and Builder 9.4, all five ready; the Polish Lead 9.4, not. First room: Builder 9.35, Critic, Player and Designer 9.3, Director 9.2, all five ready; the Polish Lead 8.9, not.
- Round 9's fixes: hands land on what they take (the clove bowl's rim, the goose's bow and not the goose, the loose goose's neck, the clock's hand, the big wheel, the signpost's board, which wags; the old stone, the gnomes, the catmint, the sunbeam, the ghost); the loose goose is lit and shadowed like the tied one, talks with her captions over the roofs, and stands clear of her own portrait when he comes home; getting up from under the cart keeps the pack, the blanket and the pan in sight from frame to frame; the juggler is stopped with the grin he had in the film; the cider stops short of the mug; the jam-seller has his hand out for money, which is what is drawn; the band that never was is cut from the goose's take; Jory puts the iron down to his gran, not to knowledge he hasn't got; the cuckoo, once a witch, has a shawl, a bun and needles; what somebody calls after him is for the room he is in; codes no longer start with the beginner's tip; hints name nobody he hasn't met.
- Rule from round 9: aim every reach from the hand's measured point at the thing itself, and look at the frame; and after a line about a thing, look at the thing: a joke about a picture has to be true of the picture.
- Round 10 (commit 7417d105, the two Polish Leads only, since the other ten were already over the bar): whole game 9.3 (the redrawn cuckoo flew tail-first three times; he came out of the churchyard on top of the goose), first room 8.95 (the snips closed on air; the rosette looked like an eye; getting up jumped).
- Round 10's fixes: he cuts the lead on its own side of the goose; the rosette as in her portrait; getting up in six steps, pack, blanket and pan accounted for in each; the jam-seller lower, under his awning, his hand on the counter; the cider ends clean above the mug and the pourer has her sleeve; the jar comes up full of seeds; crow and sparrows fly on wings; the cuckoo, the frog and every other scripted run checked for facing; hands on the catmint's leaves and the red gnome; Honoria's portrait off the clock she is talking about; the old edge of the cauldron's light papered over.
- Rule from round 10: `move_object` and `leave` take a sheet drawn facing right. After any new sheet, list every run with its direction and look at the picture beside it.
- Round 11 (commit 38ff1e63, the two Polish Leads): first room 9.1, ready, over its bar. Whole game 9.35, not: in the seven-o'clock film the mayor's crate was drawn over the goose's head, the cut from the film to the room jumped, the poured evening hid the stool, her line still covered the clock.
- Round 11's fixes: the film is dressed as the room it lands in (goose, ribbon, rosette, Parsnip's bunting, the cuckoo already on her ledge; a version each for a goose cut loose and one still tied); the evening pours behind the stool; Honoria flaps with no portrait on "Wind it, boy", so the clock shows; she waddles off instead of sliding; he shows the cloves, wax and jar on whichever side is empty; a wave is one arm waving; the pack stays on the grass until he kneels, and the pan goes on its hook; the jar fills in three steps; no sparrow under his boot; the landing's light; the flapping goose clear of the cider stall, as CI's drawn-pixel check wants.
- Rule from round 11: a film that lands in a room uses that room's own objects, spots and state, drawn in the same order; compare its last frame with the room's first, pixel for pixel.
- Round 12 (commit 40d3e9a6, the two Polish Leads): first room 9.2, ready. Whole game 9.4, not: Absalom and Tock as still as the frozen people, the cuckoo flying through his hat on the span, the gray in his hair coming twice, two poses broken by a beat on a fixed wait, a still mouth on Absalom's happiest line. Proved the same night: 15,006,861 states, 0 soft-locked.
- Round 12's fixes: Absalom hangs in the air and drifts, his rags after him, and his mouth moves on his happiest line; Tock swings her heels; the cuckoo waits till he is over the bridge; the gray comes once, after the stool is away; he steps down off the clock's stool on the near side with the jar in one arm; the goose shakes out her wings when she is cut loose; his hand stops short of her beak; the jar goes up before the post, the handshake meets the hand; the skillet keeps its handle all the way to its hook; the open mouth is two rows, not three; the theft's thread is one green over the dial; a far thing, a wall or a way out refuses an item from where he stands.
- Rule from round 12: what follows a pose or a walk goes in its `then`, never on a beat timed to match it; and anyone not stopped by the clock moves when nobody is speaking.
- Round 13 (commit e0ff6cba, the Polish Lead, whole game): 9.45, not ready: five small ones (the bell death's jump over the woodpile, his fists above the ladder's rails, the jar shown in front of the wax, a hand put in no sunbeam, a frog that leapt the wrong way). Proved: 15,006,861 states, 0 soft-locked.
- Round 13's fixes: he comes over the woodpile the way he went; the loft ladder's rails reach his fists; the jar shown before the post, clear of the wax; a hand up into the sunbeam; the frog makes for the river and turns; his wave clear of the cider-wife's face.
- Round 14 (commit 74eda41a, the Polish Lead, whole game): 9.45, not ready. Every mouth in place. Nine small ones: a spin as he climbs to the bell jar, a wolf whose head changed with each syllable, wheels that changed their look as they started, the cloves held over a goose, a door with no opening, two cards out of step with the room. Proved: 0 soft-locked.
- Round 14's fixes: the climb to the bell jar goes straight up; Grisle keeps one head and only his jaw moves, in three shapes; the clock's wheels start as the painting has them and turn in the same browns at the same angles; the cloves are shown clear of the goose; the witch's door opens before she is in it; his hat stays up till the card and he is still falling when his comes; the loft ladder's rails are longer. Then every staged action in every room, 358 of them, was played by a script that watched his feet and his facing on every frame: he had been flicking the wrong way for a frame at each left-hand way out.
- Rule from round 14: a list from a reviewer is a sample. Look for the class: play every action by script and flag a jump over 30 units, a facing held for under 0.17 s, a figure gone for a frame.
- Round 15 (commit c481f003, the Polish Lead, whole game): 9.45, not ready, down to six: a mouth painted open that could not shut (the bright pan), wheels that still changed, his last line said by his chin, fists beside the loft ladder's rails, two deeds told and not done.
- Round 15's fixes: the room's dimming of its figures (`sprite_filter`) had been turning the gold wheels brown: they are drawn unfiltered, and the same drawing stands there before they turn, so there is nothing to swap; the pan's face and his grin redrawn; he leans as the loft's ladder leans (`climb_lean`); the two lines say only what is seen. `mouths.py` names any mouth that is the same open and shut.
- Rule from round 15: a sprite that stands in for a piece of the painting has the room's filter off, and is there from the start.
- Round 16 (commit b1d668ed, the Polish Lead, whole game): 9.45, not ready, down to four: a garden that answered nothing for six seconds after the climax (a 26-second pose, long replaced on the screen, still holding the lock), a slab of the old skillet's drawing under him where the troll sets him down, catch-alls that told deeds his empty hands didn't do, a hand on the hour hand as he says "minute hand". Proved: 15,006,861 states, 0 soft-locked.
- Round 16's fixes: the pan stays up as his standing set, and the garden answers as he lowers it; the seat of his breeches drawn; the catch-alls say only what he thinks; his fist is round the end of the minute hand's tail. "Got you!" is two lines from the one take, and the walk home's held jar comes down with a skipped line (`WHILE_SAID`).
- Rule from round 16: play every action once more skipping every line, and time what is left: nothing locked, nothing held, once nobody is talking. A long pose is never a way to keep something up; a standing set is.
- Round 17 (commit b74002ef, the Polish Lead, whole game): 9.47, not ready, down to three: the fence drawn over him behind the woodpile (the logs' cut-out ran straight across above them), his seat in the air once the skillet was gone from under it, a woodpile line that forgot he had hidden there.
- Round 17's fixes: the logs' top traced along their own outline, column by column (`LOGS`), and the ducked cap down on them; his boots and his propping hand brought up to his seat (`sat_down`), one shadow under all of him; the line gated. The shared player now ends a held pose with its skipped line wherever the pose came from.
- Rule from round 17: whatever stands in front of him is cut along its own painted outline; and when a prop comes out from under a figure, the figure comes down to the ground.
- Round 18 (commit 83bda79c, the Polish Lead, whole game): 9.46, not ready, six small ones: his arms swung on one step and hung on the next (every sideways walk), he walked through Grisle's waistcoat, the Tick's jar gone for a third of a second, the ducked cap laid on the fence, Glint stepped through on the boards; and the Items tab hopping (the player's).
- Round 18's fixes: the far stride is the drawn one with the legs' and the hands' colours traded (`far_stride`), so both arms swing on both steps, in the carrying walks too; whoever stands on open ground has his feet blocked out of the floor (`STANDING`, `past_grisle`); the cork comes out as the empty jar is in his hands; the cap down behind the logs; Glint is off to her nest as he comes along the boards; the mouse clear of his boots.
- Rule from round 18: look at the hero's own walk beside the other games' heroes, frame by frame; and nobody stands on a line he can walk along.
- Round 19 (commit 273053c3, the Polish Lead, whole game): 9.45, not ready, one finding on the route: the cuckoo's big line lay over the cuckoo. The player keeps a speaker on the side of the picture where the room last had them, and Mother Nettlebone's was the right, over Jory, so the line went up to the top, over the post. Every tour of it began from a code, after the bell, and looked right.
- Round 19's fixes: the cuckoo is a speaker of her own with her line at the foot (tried with the bell answered first: the old build fails it, this one passes); Tock's hand and his finger meet; the minute hand's line is only its last two sentences, true of any hand of the clock.
- Rule from round 19: film a big moment the way a player comes to it, with everything before it played, not only from a code; what the player remembers (sides, visits, said lines) is part of the picture.
- The owner, Dec 28: "make sure that any of their transition/animation/etc sprites have a PROPERLY located mouth when speaking". Every head checked at seven times its size (`scripts/mouths.py`): half of Jory's poses had the mouth on an ear, a cheek or his collar, and Grisle, Mossback, Glint and Tock changed their whole body between a shut mouth and an open one. All are measured by hand now (`MOUTH_AT` in `build_sprites.py`), and only a mouth moves.
- Rule: a mouth is placed by eye on each drawing, never guessed from its colours, and looked at on every pose; a talking sheet is one body with its mouth redrawn.
- The owner, Dec 28: the fair green's background was "static". It was a bed made in code from filtered noise, and so were six others. All seven are gone; the stopped kingdom has its music and nothing under it.
- Rule: a room's bed is a recorded take or nothing, never filtered noise, and somebody hears it on a small speaker before it goes in.
- Voices, Jan 2 2027 (the owner's go, 20,000-credit cap): the last 680 lines recorded through the ElevenLabs API in the cast's voices, one generation each and none retried (647 that were waiting in `voice_takes.json`, then the rooms' own 33 catch-alls, which `voice_batch.py` now collects too), 39,144 + 1,502 characters for 17,860 credits. Every line is voiced, 2,049 of 2,049 by `voice.py --report`; catch-alls and combination lines with a take are attached as `{text, voice}` (`voice_catch_alls` in `build_adventure.py`).
