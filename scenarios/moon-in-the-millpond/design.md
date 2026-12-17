# The Moon Fell in the Millpond: design

**Premise.** Midnight at Hob's watermill, in a storybook English village. Tamsin Reed, the miller's ten-year-old
apprentice (dark brown skin, a big cloud of black curls tied up with a red ribbon, a striped nightshirt under a
mustard cardigan three sizes too big, wooden clogs: redrawn Dec 17 2026 so she no longer looks like Wren), goes out for kettle water and finds the Moon sitting in the millpond up to her chins: she leaned down for a
sip, slipped, and now she has the hiccups and can't get up. Sir Gideon, the heron on the post, claims her as salvage
until his toll is paid. Mister Hob sleeps through all of it, holding his nightcap on with both hands.

**The opening** (about 11 s, `setting.intro_scenes`): the camera looks up at the Moon hiccupping in the sky over the
mill, settles on the pond as she tumbles in with a splash, and lands on the first room as play begins ("Midnight at
Hob's watermill. The Moon leans down for a sip from the millpond... and in she goes.").

**Two rooms**, both walking views in 480x270 pixel art (redrawn from 320x180 on Dec 16 2026): the millpond (the bank, the Moon, the heron on his post, a frog
on a lily pad, the signpost, the jetty, the wheel and the mill door) and inside the mill (the hearth, the armchair with
Mister Hob, the millstones, the flour sacks, the shelf, the mirror and the table).

## What the Moon needs, and how Tamsin gets it

| Need | Chain |
| --- | --- |
| The heron's toll: one fish | the stale loaf + the nutmeg grater = breadcrumbs; crumbs in the shallows bring the minnows up; the bucket filled at the shallows; the flour sieve through the shallows (crumbs in, a bucket of water to put it in) = a minnow in the bucket; the minnow to Sir Gideon, who writes his receipt: a feather |
| A dreamer to sing | the heron's feather under Mister Hob's nose: he sneezes his nightcap off; the nightcap on at the mirror (a wearable, drawn on her head as she walks) |
| No hiccups | the honey set hard on the shelf, warmed by the embers (the jar changes in her pocket); poured into the ladle from the bank; the spoonful to the Moon |
| The Rising Song | with all three, the Moon hums the Rising Song and Tamsin answers it, long and short notes in time (the rhythm widget). The frog on the lily pad hums its first phrase; once heard, the widget shows the next note. Lose the tune or step away and nothing is lost: try again, or ask the frogs to carry it |

Then the Moon rises out of the pond on screen: the sunk Moon swaps for the whole one, she moves up into the sky, the
camera follows her, a flash, the stars come back (particles), the finale cue, her goodnight, and the card (the ending
painting; the epilogue says who sang).

**Danger** (owner, Dec 17 2026: King's Quest V tone and danger for grown-up players; only Tilly is a kids' game). Five ways to come to grief, each warned by a Look and by a first careless try, the second try the card (Undo, Restore): wading into the pond ("Deeper Than It Looks"), walking out on the rotten jetty ("Safe as Houses"), climbing the balanced mill wheel ("Round and Round"), crossing Sir Gideon twice, by hand or by telling him you're taking the Moon ("Contempt of Court"), and shaking or tugging Mister Hob awake ("Woken at Midnight": the Moon stays down). Mister Hob's sleep-talk no longer hands out the answers (the sneeze, the hearth); the hint ladder still does.

**Points.** 22, each step once; 5 bonus "small wonders" (singing it yourself, the frog's tune, the notice, the mirror).

## Engine features no shipped showcase used before (the card's tags)

- `puzzle_widgets` rhythm, with `hint_when` and `on_fail` (The Harvest has one; no showcase is built around it): "feature: rhythm puzzle".
- `wearable` items with `equip_item` / `unequip_item` and head anchors on every sprite set: "feature: wearable items".
- `transform_item`: the bucket (empty, water, minnow, empty again) and the honey (set, runny): "feature: items that change".
- `widget_solved` in the end card's epilogue (no game used the condition).
- `camera_zoom` and `move_object` together for the climax.

## Voices

Five payoff lines, Eleven v4, one take each (scripts/voice_takes.json): Tamsin's two opening lines and the win
("Emmaline - young British girl"), Sir Gideon's receipt ("Daniel - Steady Broadcaster"), the Moon's cure ("Imogen").
Everything else is a subtitle (the runbook's optional steps).
