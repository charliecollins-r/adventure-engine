# Wren and the Frozen Flame: design

**Audience:** everyone (`metadata.audience: "all"`): the four verbs, one harmless, warned Sierra death off the
winning route, Undo brings it back. **Tone:** cozy and funny, gentle-to-medium puzzles. **Spelling:** American.
**Art style:** cozy storybook gouache-and-ink paintings (made in Gemini) with painted sprites to match. **Voices:** none
(text only, the owner's choice); room sound and music are synthesised.

## Pitch

Wren, a young apprentice dragon breeder, is minding the barn while her mentor Master Oda is away. Her favorite
dragon, Cinder, has gone cold: her flame is out, she shivers, and she sneezes puffs of gray smoke. With no fire
anywhere in the barn (Cinder *is* the barn's fire), Wren has to work out what's wrong and brew a cure.

## Rooms

| View | What's there | Exits |
| --- | --- | --- |
| `den` | Cinder in her nest, Cinder's hoard, the milk crock (warm: its frost-stone is gone), the cold hearth, the stall plaques (the hatching clue), Oda's note, the barn doors | left: the workshop; the barn doors (the ending, once Cinder is cured and the frost-stone is home) |
| `workshop` | the Breeder's Almanac on its lectern, the locked herb cabinet (a four-egg color lock, Oda's note "eldest first"), the cold cauldron, the workbench with the mortar and pestle, an empty jar, a jar of fireflies | right: the den; the glass door: the warm house |
| `warmhouse` | fire-pepper plants, the beehive, Oda's bee smoker (no fire to light it), the hot spring | left: the workshop |

## Puzzle chain

1. LOOK at the **milk crock**: the milk is warm and its **frost-stone** is missing (`stone_missing`).
2. LOOK at **Cinder's hoard**, after step 1: a frost-rimed, stone-shaped dent. She swallowed it (`knows_swallowed`, +2).
   (LOOK at Cinder shows the symptoms: frost on her whiskers, smoke sneezes.)
3. LOOK at the **Almanac**, after step 2: the Frostbelly page (`read_almanac`, +2). The cure: a fire-pepper, ground
   with honeycomb so a dragon will take it, warmed through. Fire-peppers only with mitts. Before step 2 it is
   "hundreds of ailments: I need to know what's wrong first."
4. LOOK at the **stall plaques** in the den: four dragons, each with a painted egg (green Bramble, blue Thistle,
   gold Pudding, red Cinder) and when they hatched, told relative to each other (`plaques_read`).
5. HAND the **herb cabinet**: a color lock of four eggs and Oda's pinned note "Eggs in the order they hatched,
   eldest first." The answer is green, blue, gold, red. Inside: **oven mitts** (+3).
6. Take the **mortar and pestle** from the workbench and the **empty jar** from its shelf (any time).
7. HAND the **fire-pepper plant** with the mitts: a **fire-pepper** (+2). Without them: "Ow!" and no pepper.
8. USE the **jar** on **Cinder**: she sneezes, and the jar fills with gray smoke: **jar of smoke** (+2).
   (The bee smoker is right there, but there's no fire to light it. The beehive's Look says Oda calms the bees
   with smoke.)
9. USE the **jar of smoke** on the **beehive**: the bees go drowsy; a **honeycomb** (+2).
10. Combine the **mortar** with the **fire-pepper** (a peppered mortar), then with the **honeycomb**: the **cold
    tonic** (+2).
11. USE the **cold tonic** on the **hot spring**: the **warm tonic** (+2). (The cauldron can't be lit: no fire.)
12. USE the **warm tonic** on **Cinder**: she gulps it, hiccups, the frost-stone pops out, her flame roars back,
    she lights the hearth (+2). Wren catches the **frost-stone** in her apron.
13. USE the **frost-stone** on the **milk crock** (or Hand the crock): it goes back in its dip, the milk goes cold,
    and Cinder noses the barn doors open (+1). Wren and Cinder walk out through the barn doors into the yard: the win.

Total: 20 points (`setting.max_score`).

## Items

| Item | Where | Used on |
| --- | --- | --- |
| `oven_mitts` | the herb cabinet (color lock) | the fire-pepper plant |
| `mortar` | the workbench | combined with the pepper |
| `empty_jar` | the shelf over the workbench | Cinder (catches a sneeze) |
| `smoke_jar` | from the jar and Cinder | the beehive |
| `fire_pepper` | the plant, with the mitts | the mortar |
| `honeycomb` | the beehive, after the smoke | the peppered mortar |
| `pepper_mortar` | mortar + pepper | + honeycomb |
| `cold_tonic` | pepper mortar + honeycomb | the hot spring |
| `warm_tonic` | the hot spring | Cinder (the cure) |

Nothing is consumed while still needed: each item is used exactly once, on the step after it.

## Deaths

One, off the winning route: TALK to the **fire-pepper plant** while holding a pepper (taste it). Warned first by its
Look ("Oda says one bite could light a candle across the room") and by the Talk without a pepper. Wren breathes
fire, singes her own braid and keels over: a `game_over` that says what went wrong; Undo brings her back.

## Hero

Wren, a young apprentice dragon breeder in a leather apron and rolled sleeves, freckled, with a messy auburn braid;
enthusiastic and slightly out of her depth. She talks to herself in short, wry first-person lines. Master Oda is
heard through her notes (the pinned note, the cabinet note, the Almanac's margin).

## Art

Redrawn on Dec 16 2026 as VGA pixel art on a 480x270 grid (`setting.pixel_art`), in the house style: the den drawn
first from text with only a pixel-size reference, every other room and sheet drawn with it attached, 13 Gemini calls
(about $0.87, listed in `scripts/prompts/pictures.json`). The partner's first, painted set is kept in the
`source/v1/` folders. On Dec 17 2026 the three rooms were made richer (the owner: the painted originals were
prettier): each pixel room edited with its painted original attached for its little details only (pots, herbs, rugs,
quilts, copper, ivy, straw, warmer light), the layout and every hotspot kept, the open doors made again on the new
rooms, the workshop's hearth repainted cold where the edit had lit it and a dark teal strip of the warm house's end
wall repainted as planks; 8 more calls (one discarded), about $0.51
(`backgrounds/raw/v2/`), drifting motes in the sunbeams of the warm house and the workshop. The hearth fire and the room life (Cinder's frost breath, dust, frost glints, the fireflies, the
steam, a bee) are drawn by code. `scripts/make.py art` rebuilds everything from the raw pictures and lays it into
`adventure.json` (`scripts/README.md` lists each script); the story, words and puzzles are the partner's, unchanged.

## Opening

Since Dec 19 2026 (the owner: "a good 20 to 30 second narrated intro, multi-scene for each of the adventures"), about
28 s of `setting.intro_scenes`, built by `scripts/build_intro.py` (after `apply_art.py` in `make.py art`). Its back
story is told only from the game's own words, and it never shows why Cinder's flame went out (that is the first
puzzle):

1. The yard at dusk (`backgrounds/yard_dusk.webp`: the win card's barn the evening before, doors shut, firelight in
   the window; one Gemini call with the ending attached, $0.067). Oda's three grown dragons (Bramble, Thistle and
   Pudding, in their plaques' green, blue and gold, drawn in code) fly off over the hills to the high meadow.
2. A dissolve into the den that night (its own game pixels graded to firelight): the hearth burning by warm Cinder.
   On the fourth line the fire puffs out, the room cross-fades to cold moonlight, she turns cold and frost glints
   round the nest.
3. A dissolve (night into morning, the same frame) onto the den as the game opens it, Wren by the doors; it cuts into
   play.

The platform narrator's five lines (captions wired to `audio/voice/intro_narr_01`-`05.mp3` until recorded):
"Master Oda's dragon farm. A cold night in spring." / "Oda took the grown dragons up to the high meadow, and left
her apprentice, Wren, in charge." / "One dragon stayed home: Cinder, the baby. Cinder is the barn's fire." /
"Sometime before dawn, the fire went out." / "Wren didn't know yet. She was busy burning the oats. The rest is up to
you." He closes the win card after Wren's own words (an epilogue part with `narrator: true`, `win_narr`): "And that
is how Wren thawed a dragon before Thursday. Thank you for minding the barn." Stand-in sounds (night wind and
crickets, wings, the hearth, the flame going out) are made by the same script with `tools/sfx.py`.
`node scripts/playthrough/intro.cjs [shots]` checks it in the browser.

## Sound

Synthesised by `scripts/make_audio.py`: a room bed, music, footsteps, chimes, and effects for the sneeze, the bee
buzz, the cabinet, the hiccup and the flame. No voices (text only).

## Proof

`python3 scripts/make.py check showcase prove`, then `node tools/playthrough/route-check.mjs wren-and-the-frozen-flame`.
The soft-lock search reports "deaths reachable (0)": it leaves out the pepper death's warning flag as outside the
win's cone, so the death is proved by the tour instead (`playthrough/tour.json`, stop pepper-death, expect lose).
