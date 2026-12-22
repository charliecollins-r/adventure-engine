# The Moon Fell in the Millpond: design

**Premise.** Midnight at Hob's watermill, in a storybook English village. Tamsin Reed, the miller's ten-year-old
apprentice (dark brown skin, a big cloud of black curls tied up with a red ribbon, a cream linen nightgown floured at the hem
under a hand-knitted plum shawl, wooden clogs: redrawn twice on Dec 17 2026, so she no longer looks like Wren and then so
she belongs in a moonlit fairy-tale village), goes out for kettle water and finds the Moon sitting in the millpond up to her chins: she leaned down for a
sip, slipped, and now she has the hiccups and can't get up. Sir Gideon, the heron on the post, claims her as salvage
until his toll is paid. Mister Hob sleeps through all of it, holding his nightcap on with both hands.

**The opening** (about 24 s, `setting.intro_scenes`, two scenes; lengthened Dec 19 2026 to the platform's 20-30 s
narrated standard, no new picture): inside the mill at midnight, Mister Hob snoring in his chair by the fire and Tamsin
crossing to the door for kettle water, the camera drifting up to the window; a dissolve onto the pond tilted up at the
sky, where the Moon (landing on the very spot the window was) hiccups, leans down for a sip on the narrator's fourth
line and tumbles in with a splash; Tamsin comes out of the mill door and down the bank to where play starts, and it cuts
into the game on the same picture. The platform narrator's five lines (captions wired to `audio/voice/intro_narr_01`-`05`
until recorded): "Hob's watermill, at midnight." / "Mister Hob was asleep by the fire. Tamsin, his apprentice, went out
for kettle water." / "Up over the mill, the Moon had the hiccups." / "She leaned down for a sip from the millpond..." /
"...and in she went. Which is where Tamsin comes in." He closes the win card after Tamsin's own words (`win_narr`):
"And that is how Tamsin Reed sang the Moon back over Hob's watermill. Goodnight, little dreamer."

**Four rooms**, all walking views in 480x270 pixel art (redrawn from 320x180 on Dec 16 2026): the millpond (the bank, the Moon, the heron on his post, a frog
on a lily pad, the signpost, the jetty, the wheel and the mill door) and inside the mill (the hearth, the armchair with
Mister Hob, the millstones, the flour sacks, the shelf, the mirror and the table). Two more were added on Dec 17 2026
(the owner: "2 is just a little too small"; Ground Rule 24), mostly for the view, each holding one thing the chain needs
and one small wonder:

- **Mister Hob's bee garden**, left of the pond along the bank path: an old apple tree with a little owl on its low
  branch, three straw skeps on a bench, the gate to the lane and the sleeping village on the hill, the Moon's glow
  coming up over the hedge from the pond, foxgloves and a moth in the near corner. The honey ladle has fallen off its
  hook under the bench (it used to lie in the pond's grass). Telling the bees the news is a small wonder (an old
  village custom): they hum their bit of the Rising Song back, long, long, short.
- **The mill race**, round the back of the mill to the right of the pond: the mill's back door (bolted), the flour
  sieve hung on a nail to dry (it used to sit on the sacks), the sluice gate chained shut, the race running hard toward
  the mill, a slimy plank footbridge, the weir, glow-worms in the far bank's grass (a small wonder) and a hedgehog by
  the ferns.

Every way between rooms arrives at the edge she came through and walks her in (Ground Rule 22; `exit_hints` show where
each edge leads).

## What the Moon needs, and how Tamsin gets it

| Need | Chain |
| --- | --- |
| The heron's toll: one fish | the stale loaf + the nutmeg grater = breadcrumbs; crumbs in the shallows bring the minnows up; the bucket filled at the shallows; the flour sieve (drying by the mill's back door, at the race) through the shallows (crumbs in, a bucket of water to put it in) = a minnow in the bucket; the minnow to Sir Gideon, who writes his receipt: a feather |
| A dreamer to sing | the heron's feather under Mister Hob's nose: he sneezes his nightcap off; the nightcap on at the mirror (a wearable, drawn on her head as she walks) |
| No hiccups | the honey set hard on Mister Hob's table, warmed by the embers (the jar changes in her pocket); poured into the honey ladle from the bee garden; the spoonful to the Moon |
| The Rising Song | a clued sequence, no timing (owner, Dec 22 2026: "more of like a memorization or like a clued sequence instead of like a physical skill based timing thing"): nine hums on a keypad of two picture keys, a long hum and a short one (`ui/hum_long.png`, `ui/hum_short.png`, drawn in code by `build_song_keys.py`). The night teaches it a phrase at a time, each pinned in the journal and repeated on every Talk: the frog on the lily pad (long, short, short), the owl in the bee garden (short, short, long), the bees once told the news (long, long, short). The Moon says the order when asked who taught her ("the frogs begin it, the owl takes it up, and the bees hum it home"), again as she opens the song, and the keypad's prompt prints it. A wrong note clears the hums with a kind word from the Moon; the keypad never locks. `knows_song` (all three heard) is the keypad's clue for the proof (`metadata.lint.clues`) |

Once she sings it, a hundred frogs in the reeds take it up with her. Then the Moon rises out of the pond on screen: the sunk Moon swaps for the whole one, she moves up into the sky, the
camera follows her, a flash, the stars come back (particles), the finale cue, her goodnight, and the card (the ending
painting; the epilogue says whether she got the song right first time).

**Danger** (owner, Dec 17 2026: King's Quest V tone and danger for grown-up players; only Tilly is a kids' game). Six ways to come to grief, each warned by a Look and by a first careless try, the second try the card (Undo, Restore): wading into the pond ("Deeper Than It Looks"), walking out on the rotten jetty ("Safe as Houses"), climbing the balanced mill wheel ("Round and Round"), crossing Sir Gideon twice, by hand or by telling him you're taking the Moon ("Contempt of Court"), and shaking or tugging Mister Hob awake ("Woken at Midnight": the Moon stays down), and crossing the slimy footbridge over the race ("Put Through the Mill": she slips, pitches over and the race takes her). Mister Hob's sleep-talk no longer hands out the answers (the sneeze, the hearth); the hint ladder still does.

**Points.** 22, each step once; 7 bonus "small wonders" (the Rising Song right the first time, the frog's tune, the notice, the mirror, telling the bees, the glow-worms).

## Engine features no shipped showcase used before (the card's tags)

- A `keypad` of picture keys whose code the world teaches in pieces (the frog, the owl, the bees) with the order said by the Moon, `on_fail` setting a flag the first-time bonus reads: "feature: clued song". (It was a rhythm widget until Dec 22 2026: the owner wants no timing puzzles.)
- `wearable` items with `equip_item` / `unequip_item` and head anchors on every sprite set: "feature: wearable items".
- `transform_item`: the bucket (empty, water, minnow, empty again) and the honey (set, runny): "feature: items that change".
- `widget_solved` in the end card's epilogue (no game used the condition).
- `camera_zoom` and `move_object` together for the climax.

## Voices

Five payoff lines, Eleven v4, one take each (scripts/voice_takes.json): Tamsin's two opening lines and the win
("Emmaline - young British girl"), Sir Gideon's receipt ("Daniel - Steady Broadcaster"), the Moon's cure ("Imogen").
Everything else is a subtitle (the runbook's optional steps).
