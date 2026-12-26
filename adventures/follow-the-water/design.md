# Follow the Water — design

**Audience:** grown-up adventure players, King's Quest V level (owner, Dec 17 2026): thirteen fair Sierra deaths, each
warned or seen first, never on the way to winning; no gore. **Art:** low-resolution 1990 VGA
pixel art at the 1993 density, `setting.pixel_art` 480x270, sprites at `scale: 2.0` (the owner raised it from 320x180
on Dec 16 2026: "a bit too janky"), every picture made by the agent through the Gemini API
(`tools/advkit/imagegen.py`, budget US$5.00 for the whole game). **Spelling:** en-US. **Length:** 40-60 minutes on a first play (the direct route replayed with its voices is 18.7 min),
difficulty about 5 of 10: the jungle can kill you, fairly.

## The owner's brief (condensed)

Start in one area and choose to go left, right or up; it works like a maze with people and items along the way, but it
must not look like a maze: open-world travel like the desert in a classic 1990 adventure, but lively, in a jungle. Survival-based:
items used the way real survival uses them, creatively but conventionally, nothing made up. A river, or something to
escape the jungle. An elaborate visual showcase of a several-screen adventure, items used in the right ways, no pixel
hunting, not a thousand items. Realistic and solvable, with a survival mechanism.

## Story

March 1953. Nell Ferris, 34, flies the mail in a Piper Super Cub from Flores, in the Petén, to the Caribbean coast. Over
the Maya Mountains the engine coughs and quits, and she puts the Cub into the canopy of a valley nobody has a name for.
She wakes under the wing, alive, thirsty, with an empty lighter in her pocket and a survival course in her head (the
Air Force's tropic survival school at Albrook Field, Panama, 1951: "Sergeant Pruitt's rules": water, fire, get found).
Nobody knows where she came down, and the mail isn't missed till Thursday.

Her one plan is the oldest one in the jungle: **follow the water downhill**. Creeks find rivers, rivers find people.
The creek beside the crash goes over a cliff; the way down is over the ridge and through the cave the hill's stream runs
into. On the way she meets Don Tito, an old chiclero (a chicle tapper) camped on the trail, who has spent forty
seasons in this forest; and a white-faced capuchin that raided her survival tin before she woke and sits in the fig tree
flashing her signal mirror. At the river, a mission launch runs up to the sawmill in the mornings. She has to make it
see her.

The climax plays in the room: a driftwood fire on the gravel bar, green leaves heaped on it for white smoke, the launch
rounding the bend, the mirror's flash aimed through her fingers, the horn, the launch turning in.

## The map (9 screens on the way: left, right or up from the crash; five side views below)

```
                               [canopy] (close-up lookout, up the fig's hollow)
                                   |
  [falls] -- [creek] -- [CRASH] -- [fig]
                           |
                        [trail]  Tito's camp ("Rough Camp": he is the old man until he says his name); the gully (rope)
                           |      (far bank)
                        [ridge]  burnt pines, the ocote stump, the red berries
                           |
                        [cave]   dark without a torch; two passages, the draft picks one
                           |
                        [river]  the gravel bar: fire, smoke, mirror, the launch
```

| View | What it is | Why it's there | Gate in |
| --- | --- | --- | --- |
| `crash` | The Cub nosed into a clearing it tore in the canopy; the pried-open survival tin; a dry nook under a huge buttress root (the fire) | The hub: machete, fire, boiling water | — |
| `creek` | A clear rocky creek, green bamboo, wild bananas, leeches in the shallows | Water (to boil), the bamboo pot, food | — |
| `falls` | The creek pours off a cliff; far below, through spray, the river's sheen | Her first instinct (follow the water) ends here; she sees the river, the goal | — |
| `fig` | A giant strangler fig with a hollow lattice core; a termite nest on its trunk; lianas; the water vine; the capuchin with her mirror | Tinder, rope, water on the go, the trade | — |
| `canopy` | Close-up from the top of the fig: the sea of treetops, the ridge, the river beyond it, smoke from Tito's camp | Navigation: the sun says which way north is; the creek sinks into the hill under the burnt ridge | costs 1 Energy to climb |
| `trail` | The game trail to Tito's raised palm-thatch shelter; a steep muddy gully with a stream cuts across it; a ceiba at its lip | Tito's knowledge; the rope crossing (`walk_area_variants`, `object.line` + `traverse.along`) | — |
| `ridge` | A sunny clearing on the ridge where lightning burned the old pines; a charred stump fat with resin; a bush of red berries | Ocote (fatwood) for the torch; the warned death | the gully hand line |
| `cave` | Limestone mouth; the stream runs in; daylight at the front, black at the back; two passages | Light, water with you, and reading the draft | a lit torch and boiled water in the bamboo |
| `river` | The stream comes out onto a sunny gravel bar of a wide brown river; bleached driftwood; green wild cane | The signal and the rescue | through the cave |

No dead-end mazes and no wandering: every exit is a named path the hero describes, every screen has a job. The only dead
end, the falls, is the point: it shows the river and why she can't go that way.

## The five side views (owner, Dec 18 2026: "more vast", open from the start)

The owner asked for five more views, open almost from the first minute, two of them dangerous, the rest for the beauty
of the place, so the first adventure most people try feels bigger. None is on the main path; each hangs off a room of
the first minutes and is reached on screen (she walks off toward it and arrives from the matching side):

```
                                            [aguada_hill]  (optional: across the reservoir)
                                                 :
       [pool]                          [ruin] -- [aguada]
         |                               |
      [creek] -- [CRASH] -- [fig] -------+
  [chicle] -- [trail]   |
                     [swath]
```

| View | Reached from | What it is | Danger or gift |
| --- | --- | --- | --- |
| `pool` The Spring Pool | the creek's side stream, behind the bamboo | where a stream rises out of limestone: jade water over white sand, dripping fern ledges, orchids | beauty; Pruitt's lesson on spring water (bonus); she can fill the bamboo here too |
| `swath` The Swath | south of the crash (the bottom of the screen) | the lane of snapped trees the Cub cut coming in, a strip of her wing's yellow fabric in a branch, the valley open to the south | beauty; a lesson on staying with the aircraft (bonus); since Dec 19 2026 the lane from the crash is fallen tops until she cuts it with the machete, and a mail sack thrown out of the Cub lies in the swath (1 point; the win card's "All of it." only if she brought it) |
| `chicle` The Chicle Grove | behind Tito's shelter (the trail's left edge) | his tapped sapodilla trees, the sap running down zigzag cuts into bags, his cauldron | beauty; fallen sapodilla fruit she can eat for Energy (a second food, real: chicozapote) and a lesson (bonus) |
| `ruin` The Ruin | east of the fig | a small Maya temple mound swallowed by the forest, a carved stela, a broken stair | danger: the loose stair (she climbs three steps and a block bounces past her: a drawn stone and a stone sound); a lesson on the stela (old settlements mean water nearby, bonus) |
| `aguada` The Old Reservoir | east of the ruin | a Maya reservoir gone to lilies, a crocodile far out in the open water (only its eyes and snout above the surface, drawn in code) | danger: the crocodile at the water's edge (owner, Dec 19 2026: a thought on entering, then death the moment she gets close): her first step in she says she'll keep to the clay path, well back from the edge; the path is safe; the grass bank above it by the open water (not the path's ends by the ruin door and the reeds) is a floor zone: the first time she comes to rest on it the knobs turn her way and she steps back onto the clay (round 16, the owner: a walk to the left kept getting her caught), and the second time the crocodile bursts out of the water beside her (her own sprite set `croc_attack`, from one Gemini sheet); a Look at the bank is Pruitt's lesson (two body lengths back from still water, bonus); a hotspot names the old steps behind the pond (they go south, the wrong way); going for them without the safe way walks her onto the bank, and the croc takes her |
| `aguada_hill` The Old Steps | across the reservoir, up the old steps (optional, Dec 19 2026, the owner's side quest) | a terrace of Maya paving at the top of the old stair, a carved drum altar, and the valley north to the brown river | the crossing: the pebbles' Look gives Pruitt's rule (a crocodile turns to any splash: give it something to go and look at); a stone pitched to the far west end sends the croc after it (`croc_lured`), the bank is safe while it noses there, and the old wall or the steps take her along the reeds and the wall blocks (a dip to black) to the terrace; two bonus lessons (the view north: climb and look; the altar: old stones mean old water); back at the ruin the croc settles back and the next visit needs another stone; never on the way to the win |

No item moved: the main chain stays as short as it was. The fruit is a second way to Energy, not a gate.

## Items (10 to carry, 12 ids): each one a real piece of survival practice

| Item | Where | Used for (real technique) |
| --- | --- | --- |
| `lighter` Zippo, out of fuel | her pocket at the start | The flint wheel still throws sparks. Tiny sparks only catch tinder as fine as dust: the termite-nest crumbs. (Several uses: the fire; tried on everything else with honest answers.) |
| `machete` | strapped behind the Cub's seat (bush pilots in Central America carried one) | Cuts the bamboo pot, the bananas, the liana, the termite nest, the water vine, splits the ocote, cuts green leaves. Used seven ways. |
| `tinder` termite-nest crumbs | the arboreal termite nest on the fig | Arboreal termite nests are built of chewed wood; the inside stays dry in rain and is classic tropical tinder (and a mosquito smudge, Tito says). |
| `bamboo_tube` / `tube_creek` / `tube_boiled` | cut from the green bamboo at the creek: one joint, cut below the node so the node is its bottom | A green bamboo joint is a pot: water inside keeps it under 100 °C so it doesn't burn through while the water boils (a long-standing jungle technique). Fill at the creek, boil at the fire (a rolling boil kills the bugs that make creek water dangerous), carry it, drink it. Used again and again. |
| `bananas` | the wild banana plants at the creek | Known safe food (never eat what you can't name). Eaten for Energy, and traded to the capuchin. |
| `mirror` | the capuchin has it; trade a banana | Capuchins are notorious for snatching shiny things and will swap them for food. A signal mirror is the best daytime signal there is; you aim it through a V of your fingers at the target. |
| `liana` | the lianas hanging from the fig | Lianas (the chicleros' *bejuco*) are used as rope as they are. Tied round the ceiba at the lip of the gully it is a hand line down a mud bank you could not walk. |
| `ocote` fatwood | the lightning-burned pine stump on the ridge | Resin-soaked pine heartwood (*ocote*, sold in every Central American market as kindling) burns bright and long even damp: a torch. It wants a flame, not a spark. |
| `torch` lit ocote | ocote held in the camp fire | Light in the cave; later it lights the signal fire. Two uses. |
| `green_leaves` | the green wild cane on the gravel bar | Green leaves on a hot fire make thick white smoke: a smoke signal by day. |

Water vine (fig) is drunk where it grows: cut high first, then low (or the water runs back up the vine), and drink only
if it runs clear; milky sap is poison (both real). Raw creek water is refused: "Giardia, leptospirosis, and whatever
lives upstream."

## The chain (main path)

1. Wreck → **machete**. (The survival tin is open and empty: the mirror's gone, small hand prints in the mud.)
2. Fig → machete on the termite nest → **tinder**. Machete on the lianas → **liana**.
3. Crash → tinder on the dry nook under the buttress (spruce splinters from the Cub's broken wing spar laid over it),
   then the lighter: sparks → **fire** (lit for good).
4. Creek → machete on the green bamboo → **bamboo tube**; tube on the creek → **creek water**; back at the fire → **boiled
   water** (drink: use it on herself; refill and boil again any time).
5. Creek → machete on the bananas → **bananas**. Fig → bananas on the capuchin → it drops the **mirror** and comes down
   for the banana; take the mirror.
6. Trail → liana on the ceiba → the **hand line**; Hand the line → down the mud bank, across the stream, up the roots on
   the far side (`traverse.along` the line, then a path). Up to the ridge.
7. Ridge → machete on the stump → **ocote**. Back to the fire (the line takes her back across) → ocote in the fire →
   **torch**.
8. Cave → with the torch and boiled water in the bamboo she goes in (the water is asked for the first time only;
   after that she knows the way); the torch flame leans toward the left passage (air
   moving out), the stream runs that way: left → **river**. (Right: a dead end, she comes back.)
9. River → a fer-de-lance sleeps at the foot of the driftwood (its Look, Tito's warning; the first reach only
   warns, the second is a bite): machete on the driftwood raps the heap from the near end and it slides off to the river
   (`move_object`). Then torch on the driftwood → **fire**; machete on the cane → **green leaves**; leaves on the fire → **white
   smoke**. The launch rounds the bend and idles mid-river, looking. Mirror on the launch → the flash, the horn, it
   turns in. Card.

Puzzle graph: `puzzle-graph.md` once built (`node tools/puzzle-graph.mjs`).

## The survival mechanism: Water and Energy meters (schema only, no engine code)

- **Water** (max 20, shown as five squares of four (`pip_value` 4), starts full since Dec 19 2026). `cost_per_move` 1
  for every walk to another screen (the canopy close-up is free). Warnings at 6 and 2. Refills: drink boiled water (to
  full, repeatable), the water vine (+7, repeatable). On empty: with boiled water on her she drinks it where she
  stands; without, **she collapses and comes to where she fell** (Water 7) with a line saying what to do; the second time she runs dry without water on her, it kills
  her (Dry Season). **A lesson, then a milestone (owner, Dec 19 2026: "once they figure out how to do it ... it doesn't
  become like a chore")**: the first drink of water she boiled herself sets `water_solved`, said once ("I can make safe
  water now, wherever I am"), and the meter stops draining and leaves the screen (`active_when`/`visible_when`). The
  cave still wants boiled water carried in: that is a puzzle, not upkeep.
- **Energy** (max 5, starts full). −1 for the hard deeds: the climb up the fig, each crossing of the gully, splitting the
  ocote; under 2 she is too tired for the climb and the ocote. Warning at 1. On empty: she sits down in the leaves till
  her legs come back (Energy 2). Never a death, and never retired. **The jungle is a larder (owner, Dec 19 2026)**:
  twelve of the fifteen places have food she can name, eaten where it lies, as often as she likes (to full; "Later, I'm
  not hungry" when full): bananas at the creek, figs under the fig and on its top branch, nance at the falls, jobo plums
  at the spring, Tito's tortillas (on his shelter table in plain view since round 17, when the panel found Energy at
  one square at the gully on the main route; a Hand, or "What is there to eat out here?", is his own offer, which
  also names the foods and the two look-alikes; since round 23 he holds one out across the fire and hands it to her),
  nance in the ridge's grass across from the berries (round 21, when the panel found Energy at two squares at the
  ridge's chop on the main route: the pine ridge's own fruit, so the berries' lesson has its answer in the room),
  ramón fruit at the ruin, cacao pods by the hill's altar, palm heart cut from a snapped cohune in the swath, sapodillas
  in the grove, anona on the river's gravel bar. Two look-alikes join the ridge's berries, each named by its Look and by
  Tito and warned on the first try: jumbie beads in the swath ("Pretty as Beads") and white mushrooms on the ruin's
  blocks ("Mycology 101"). Fruit drawn in code (`build_sprites.py`).
- Neither meter can doom the game short of death (every refill is repeatable and the first collapse recovers), so the soft-lock search
  runs **with the meters in its state**, exactly.

## People

- **Don Tito** (trail): an old chiclero who taps chicle in this valley every rainy season. Sits on the edge of his
  champa, a palm-thatch shelter on stilts ("off the ground: snakes, ants, the creek in a flood"). Dry, kind, unhurried.
  He can't walk her out: his mules come Thursday and the chicle won't bleed itself. He tells her, if asked: the cave
  route and the ocote; termite nest tinder; boil in green bamboo; the bejuco hand line round the ceiba; the launch that
  looks for smoke on the bar; capuchins trade. Everything he says is something she will need, said before she needs it;
  but nothing is gated on talking to him (the hero's Albrook course covers the basics; Looks carry every clue).
- **The capuchin** ("cara blanca") (fig): sits on a low branch flashing her mirror in a shaft of sun. Swaps it for a
  banana. Out of reach, and it bites.
- **The boatman** (river): one shouted line from the launch.

## The deaths (warned, King's Quest V style)

The owner's direction (Dec 17 2026): the jungle should make the player a little hesitant, with fair deaths. Each
hazard is said or seen first, the first careless try only warns (a flag), the second is the card, and the card says
what to do instead (`WARNED()`/`DEATH()` in the generator). Undo or Restore brings her straight back.

| Death | Where | The warning | The second try |
| --- | --- | --- | --- |
| Pretty Berries | ridge, the red berries | "never eat what you can't name" | she eats them |
| Clear as Gin | creek (Hand), or the creek water used on herself | she stops with it at her lips | she drinks it raw |
| Follow the Water | falls, Hand the lip | her boot slides on the moss | over the falls |
| Mud Season | trail, the gully without the line | she grabs a root and hauls back | the mud takes her |
| Dead Air | cave, Move into the crack with the torch | the flame shrinks, her head goes light | she goes in further |
| Brown Water | river, Hand or Move on the river | the current leans on her shins | she wades in to wave |
| Yellow Chin | river, a hand or a flame into the driftwood, or Hand on the snake (the snake's own first Hand staged the same since round 29; it walked her off to the heap's far end) | she walks round the heap's front (from wherever she stands, by the floor's own shortest path: round below the heap from the left, straight in from the right; round 28, the old waypoint `SNAKE_WAY` made a V from the right) and kneels flush to its foot at its right-hand end facing right, her hand under its tips; the coil pours down off its spot to the heap's end at her hand and rears into its S with its tongue going, she recoils, leaning back, backs a step down off the logs (round 28) and it slides home (rounds 24-28) | answered in place too (round 26: it used to walk her off to the heap's left stand spot first): the same walk round the front to the same kneel; the snake pours down to the heap's end and on to her hand and strikes, and she curls up (rounds 25-26) |
| Ancient History | ruin, Hand or Move on the stair | she climbs three steps; a block rocks under her boot and bounces down past her (shown), she backs down facing the stair and turns to us at its foot | the same climb, the stair goes, she slides to its foot and collapses there |
| Water Lily | old reservoir, coming to rest anywhere on the grass bank at the water's edge (a walk there, or Move, Hand or the bamboo on the bank or the pond) | her thought on entering ("one of the logs out in the lilies has eyes"), Tito ("a lagarto as long as my canoe"), the eyes in plain sight, the bank's Look, and her first step onto the bank, which only warns (round 16; since round 29 she says it side-on to the water) | played on screen where she stands: a bow wave comes for the bank, the crocodile bursts out with its jaws open, snaps her up, crashes back in a fountain of spray, rings on the water under the card |
| Pretty as Beads | swath, the split pod of red seeds | the Look names them ("chew one and you're dead"), Tito too; the first try she puts them down | she cracks one |
| Mycology 101 | ruin, the white mushrooms on a mossy block | the Look ("the white ones twice over"), Tito; the first try she drops it | she eats one |
| Dry Season | anywhere, Water runs out a second time (only before she has boiled water and drunk it) | two meter warnings, then a collapse she wakes from ("next time I won't get up") | she doesn't |

Don Tito warns about the snake, raw water and the river ("What should I watch out for?"), and since round 7 the ruin's
loose steps and the crocodile in the old pond, and points her to the fallen fruit in his grove (unvoiced, voice pending).

## Score

22 points (the snake 1, machete 1, fire 3, boiled water 2, mirror back 3, hand line 2, torch 2, through the cave 2, signal fire 2,
white smoke 1, the flash 2, the mail sack 1) and twelve bonus **Albrook lessons** (asides that teach a real trick: leeches, the shelter,
the sun, the falls, the vine; since Dec 18 2026 the spring, the wing fabric, the sapodilla fruit; since round 7, Dec 19
2026, the stela and the reservoir's bank; the view north and the altar on the terrace across the reservoir, Dec 19
2026) as `bonus: true` points.

Four **Bush lore** secrets for replay (`setting.secrets`, panel round 17, the owner's rule of Dec 21 2026), each read
from flags the game already sets, so the proof never sees them: every food she can eat (`ate_*`, set by
`food_flags()`), every question to Don Tito (`asked_*`), the three poison warnings lived through (berries, jumbie beads,
white mushrooms), and the Old Steps behind the crocodile. The win card counts them and names only the ones found.

## The intro (about 40 s, `setting.intro_scenes`)

The owner's ask (Dec 16 2026): a short animated opening that shows what happened, never a fade in from black. Since
Dec 19 2026 (the owner: "a kind of back story/lead in with a few lines so that it's not going in cold … a couple scenes
in the intro that blend together like a movie", a homage to Sierra) it is the platform's model opening, and since round
11 (Dec 20 2026) it runs longer than the 20-30 s bar on the owner's word, so Pruitt's rule is said in the narrator's
voice (`metadata.lint.opening`: up to 42 s and 6 lines). Four scenes joined by dissolves and six lines read by the
platform narrator, David (`audio/voice/intro_narr_*.mp3`, every one recorded):

1. **Flores at dawn** (`backgrounds/strip.webp`, one Gemini call, $0.067, drawn with the valley attached): the island
   town across Lake Petén Itzá, the shed and the cart of mail sacks. The Cub runs up, rolls east along the strip and
   climbs out over the lake (`audio/intro_takeoff.mp3`). *"Flores, in the Petén. March, 1953."* *"Twice a week, Nell
   Ferris flew the mail over the Maya Mountains."* Dissolve (1.4 s).
2. **The mountains** (`backgrounds/mountains.webp`): the Cub small over the ridges, the camera pushing in so it stays
   in frame to the dissolve. *"Two years before, at the jungle school in Panama, a sergeant named Pruitt had drilled
   one rule into her."* *"If you come down in the trees, find water, and follow it. Streams find rivers. Rivers find
   people."* Dissolve (1.4 s).
3. **The valley** from high above its south end, the fig as landmark: the Cub crosses with its engine putt-putting, sputters
   (the sheet's stopped-propeller frame flickers in), dies; a nose-down copy dives into the trees just west of the fig;
   the crash (round 20: the camera pushes in on the dive to 1.3x and lands on the impact; since round 21 it holds near
   1.06 and makes the whole push in the last 1.5 s into the flash, the intro camera's `delay`; the dive grows as it comes,
   then a white flash, a hard shake and a burst of torn leaves and pale splinters thrown up out of the canopy), egrets
   flushed out of the trees, and the smoke: the rooms' own particle system, round puffs
   that grow as they rise, born one by one after the crash. *"Two hundred miles of trees. One engine."* (the joke lands
   on the cough) *"It picked a poor place to quit."* The smoke dissolves (1.3 s) into the smoke off the cowling on the
   same spot of the frame: a match dissolve.
4. **The crash room** itself, the engine ticking as it cools, Nell sitting under the wing, no words (the owner
   cut "The rest is up to you.", Dec 20 2026). It cuts (`transition: "cut"`) onto the same room as play begins, and her first voiced line follows.

Sounds by code (`scripts/make_intro_audio.py`); timed in the browser by `scripts/playthrough/intro.cjs` (it reads the
scenes from the adventure). The same narrator reads the thirteen death cards and closes the win card after Nell's own
line: *"And that is how Nell Ferris followed the water out of the Maya Mountains. Thank you for flying with her."* (an
epilogue part with `narrator: true`, clip `audio/voice/win_narr.mp3`). Every narrator line is in
`docs/voice/narrator_batch.json`. This section is checked against `setting.intro_scenes` by the validator
(`metadata.lint.design_opening`, `tools/lint/design-opening.mjs`: the scene count, the numbered list, the line count
and the length): rewrite it from the game when the opening changes.

## Engine features shown

meters (two, with warnings and a recovery), `object.line` (the liana hand line, drawn by the engine) + `traverse` with
the rope pose (the gully), `view.particles` (motes in the light shafts, spray, drips, smudge smoke, the white signal
smoke, river glitter), `lighting_variants` (the camp fire, the torch in the cave, the signal fire) and a breathing light
in every room, `music_variants` (cave, finale), `move_object` (the falling mirror, the
launch), `sprite.glow` (the two fires only: never on items or pickups), `play_pose` with steps (the deed lands on the
blade's down stroke), `sequence` (the climax), `show_dialogue` with choices, `character.object_id` (eating and drinking:
use the item on her), a traverse out at the end (she walks to the launch), `play_pose` with `sprite_set` steps (every
death's own one-off animation where she stands, her wave at the finale: her arm swung four pixels either side at the
hand, at 6 fps, twice), intro emitters (the opening's smoke is the rooms' particle system), `traverse.route_facing`
and `tether.only_with_anchor` (the gully crossing in beats), `sprite.sequence` (every resting creature's idle: mostly
its rest frame, now and then a head dipped, a tail flicked, a wing let out), and `advkit.adventure.creature` (below).
Small life drawn by code on the game grid: morpho and sulphur butterflies resting on flowers, a red-eyed tree frog that
blinks, a hummingbird darting between two heliconias, a bat, leafcutter ants and an anole; at least two moving things in
every walking room (Ground Rule 13).

## The creatures (round 12, the World Builder: "one creature with a job in each quiet room"; round 13: none a statue)

Each answers Look, Hand and Talk where Nell stands (`in_place`, no walk up a tree), built with
`advkit.adventure.creature`. Those that leave on a Hand go along a `move_object` path, hidden at its end, and the room's
`on_enter` puts them back the next time she comes in; the rest stay and answer with a sound. Nothing on the way to the
win reads them, so they add no state to the proof (the reservoir's two change none at all: there every move counts).
Their words are captions until a voice batch.

| Room | Creature | Job | Its idle (`sprite.sequence`) | A Hand |
| --- | --- | --- | --- | --- |
| crash | hummingbird | a joke | hovers at the right-hand pair of heliconias, darting from one flower to the other | darts off left |
| creek | blue morpho, tree frog | a clue (frogs mean water) | flaps; blinks | flies up; hops off |
| falls | kingfisher, sulphur | a clue (where the water goes) | dives down the falls and back | (the kingfisher: no); flies off |
| fig | sulphur | a joke | flaps | flies up the trunk |
| canopy | keel-billed toucan | a clue (it looks west, to the river) | shifts its weight | hops and flies west |
| trail | sulphur | a clue (salt where people live) | flaps | flies round the shelter |
| ridge | two howler monkeys | a clue (big trees grow by water) | roar now and then | roar back (a sound) |
| cave | tree frog, bat | a warning (nothing goes further in without a light; the bat sleeps where the air moves) | blinks; lets out a wing, turns its head | hops off; squeaks (a sound) |
| river | tree frog, two egrets | a vista | blinks; fish | hops in; one croaks (a sound); they fly when the fire catches |
| pool | blue morpho, tree frog, two peccaries | a joke (the pigs that eat the jobos) | flaps; blinks; the peccaries root on the sand bank, snouts down a row | flies; hops; trot off into the roots |
| swath | vulture, leafcutter ants | a warning (keep the bamboo full); a vista | turns its head, hunches a wing; the ants walk the fallen log | flies off, back next visit; leaf scraps tick (a sound) |
| chicle | agouti, sulphur | a joke (the same line of work) | nibbles; opens and shuts its wings on the red flowers | bolts with a zapote; wings whir (a sound) |
| ruin | two coatis | life | walk in from the east each visit, then root and flick their tails | trot off up the stair |
| aguada | blue morpho, tree frog | a warning (the crocodile) | flaps; blinks | flies out of the frame, still shown; peeps (a sound) |
| aguada_hill (the Old Steps) | sulphur, anole | a joke (the altar's new king) | flaps; push-ups with its red dewlap out | flies off; claws scratch (a sound) |

## Reactions (owner, Dec 21 2026: every character interaction shows one; what the words say, the screen shows)

Every Look, Hand, Talk and item answer to a person or creature plays something on screen as the line is said (121 of 127; the snake refusals and the launch's and ants' Looks, already moving, are the rest). `scripts/build_reactions.py` draws each from the creature's existing frames in whole pixels (a head turned toward her, a hop, a blink, a flap, the howler's roar, the egret's foot lifted, Don Tito's nod with his mouth moving); `build_adventure.py` `REACTIONS` names which sheet plays on which verb and `react_pass()` plays it as a `play_pose` in the creature's place (`instead_of`), so no state changes and the proof is the same. The capuchin's Talk is the showpiece: he tilts the mirror, it flashes, and she flinches with a hand to her eyes on that frame (`nell_flinch`, `at_frame` 2).

Her own deeds play on her, facing the thing, the deed landing as the pose ends (`NELL_DEEDS`): the machete off the tin (a hand out), the lianas (a reach), the termite nest and the fallen tops (chops), filling the bamboo (a kneel), eating (kneel, hand to mouth; up to the branch for the canopy's figs), a hand-off to Don Tito, the lighter at the wet ring, the white mushroom picked and dropped. The ruin stair's fumble is played: up the stair, her slip with the block tumbling and the line said inside the pose, then back down; a line said during one of her own sets keeps the pose's facing (the engine's `turnToTalk`). `metadata.lint.told_deed` and `reactions_strict` are on.

## Engine requests

None so far. Eating and drinking use `character.object_id` (a click on the hero runs her object's interactions).

## Art list (Gemini API, as made; every call is in `scripts/prompts/pictures.json`)

**What the game shows now (Dec 22 2026):** every picture on the 480x270 grid (`setting.pixel_art`, sprites at
`scale: 2.0`): fifteen rooms (the ten first rooms redrawn at 480 from text with only a pixel-size reference, the five
side views and The Old Steps drawn with the crash attached, each room's left edge its own since Dec 21 2026), the
opening's three pictures (Flores, the mountains, the valley), the win card, Nell's sheets read again at the finer step,
Don Tito, the capuchin, the launch, the creatures and the death sheets; the rest (the fires, the tinder, the boiling
bamboo, the tortillas, the leaning torch, the wrap of the hand line round the ceiba, the creatures' idle frames) is
drawn in code in whole game pixels. 79 calls in `scripts/prompts/pictures.json`, about US$5.42 in all
(`total_usd_est`). The table below is the build log of the first 36 calls, kept as made: rows 1-20 are the retired
320x180 pass, none of which is in the game.

| # | Picture | Model | US$ |
| --- | --- | --- | --- |
| 1-10 | the ten rooms at 320x180 (first pass: crash with Halfmoon's room attached, the rest with crash) | 3.1 flash | 0.670 |
| 11-14 | Nell: model sheet, side walk (with `pose_guide.py`'s mannequins), toward and away, nine poses | 3.1 flash | 0.268 |
| 15-18 | Don Tito + portrait, the capuchin, twelve item icons, the launch | 2.5 flash | 0.156 |
| | (one failed call, no picture, no charge) | | 0 |
| 19-20 | two tries at redrawing the 320 crash room on a 480 grid (as edits of it): both came back on the 320 grid; discarded | 3.1 flash | 0.134 |
| 21 | the crash room again, fresh from text alone, Blackmarsh's cell attached for its pixel size only: a true 480 grid | 3.1 flash | 0.067 |
| 22-30 | the other eight rooms and the win card at 480x270, each with the new crash attached (the win card with the river) | 3.1 flash | 0.603 |

Since round 23 the win card's beached boat is the game's own launch with the boatman: the painting's other boat filled from the bar and the river, the launch read from its raw sheet at that size and set where it lay (`build_sprites.py` `win_card_launch()`, no new picture).
| 31 | the opening's valley (Dec 18 2026) | 3.1 flash | 0.067 |
| 32-36 | the five side views (Dec 18 2026), each with the crash attached, each first try on the 2.865 grid | 3.1 flash | 0.335 |
| | **Spent** | | **about 2.47** of the 5.00 cap (the side views: 0.34 of their 1.00 cap) |

Since then (Dec 19-20 2026): the opening's Flores strip and mountains, the deaths' five sheets, the vulture, the
crocodile's strike and the round 12 creature sheet: in all 55 pictures, about US$3.74 (`total_usd_est` in
`scripts/prompts/pictures.json`). Round 13 made none: the creatures' idle frames, the hummingbird's loop, the bat, the
ants, the anole and the wave are drawn in code from the sheets already made (`build_sprites.py` `nudge()`,
`hummer_loop()`, `ant_file()`, `wave_arm()`).

The sprite sheets were not re-made for 480x270: they were drawn far finer than the game reads them (Nell is 125-170
drawn blocks tall; the game reads her 87), so `build_sprites.py` reads the same sheets again at the finer step.

What we learned about the grid (exact numbers, for the agent guide): Gemini 3.1 Flash Image returns 1376x768 for 16:9.
A room drawn with a 320x180 room of the same game attached comes back on a 4.3-pixel grid (1376 / 4.3 = 320 cells),
and it stays there even when asked for 480x270 and given a 480 reference: two edits, one with Blackmarsh's 1920x1080
room (a 2.0-pixel grid) attached for pixel size, one with that reference first and our room scaled to 1376x774
nearest-neighbour, both came back at 4.3 (pixgrid also finds a 3.28-3.30 harmonic if limited to 2.5-3.3; it isn't
the drawing's grid). The model copies the block size of an attached room of its own game. A fresh room from text,
with the 480x270 opening ("drawn at a resolution of 480x270 pixels and scaled up 4 times with hard square pixels
to 1920x1080: every pixel is a clearly visible 4x4 block, exactly the size of the pixel blocks in the attached picture") and only a 480 room of
another game attached, came back on a 2.865-pixel grid: 1376 / 2.865 = 480.3 cells, a true 480 grid. Every later room
drawn with that new room attached landed on 2.865 too (ten of ten). To change a game's grid, start a fresh anchor room
from text with a pixel-size reference at the target grid, never an edit of a room on the old one.

Fires, smoke, flames, drips, glints, the butterflies, the frog and the mouth are drawn by code on the game grid.

## Sound

Stand-ins by code (`tools/chiptune.py`, `tools/sfx.py`): a jungle theme (marimba-like pluck and bell over bass, 90 bpm),
a cave variant, a river finale; beds: jungle (insects, synthesised bird calls), creek, falls, cave drips, river; effects
for every deed (chop, fire catch, boil, splash, monkey chatter, horn, mirror flash; the launch comes in with no motor sound since Dec 26 2026).

The music is recorded now (ElevenLabs Music, `scripts/make_music.py`, `audio/CREDITS.md`). The jungle theme that plays from the crash on was re-recorded hushed on Dec 21 2026 (the owner: too upbeat for a woman who just crashed): sparse marimba and a far ocarina over a low pad, no beat or swell, warm but unresolved.

## Voices (ElevenLabs, Eleven v4)

The first pass (Dec 16 2026, 1,238 credits) was a placeholder cast; on Dec 19 2026 the owner cast the game from a
casting page (2-3 candidates per speaker, each reading that character's real lines) and every line it had then was
recorded (lines written since are captions until their takes: 686 of 774 lines voiced on Dec 20 2026):
**Nell** "Jessica Anne Bogart", **Don Tito** "Paul Urbina", **the boatman** "Pedro", and the platform narrator
**David** (the opening, every death card and the win card's close). One generation per take, never retried, cut at
the take's word timings and installed by `tools/advkit/voice.py` at -16 LUFS (attached by exact text from
`audio/voice/voices.json`).

Every line is voiced: 922 of 922, 601 of 601 different lines (`python3 tools/advkit/voice.py --report adventure.json`,
Dec 24 2026; the last batch, v6, the 26 item answers written since: 21 in Nell's voice and 5 in Don Tito's, 729
credits). Only the five catch-alls with `{item}` or `{object}` in them stay captions, by design.

## Painted facts (480x270 rooms, what the script relies on)

- `crash`: the yellow Cub nose-down at the left, its prop in the dirt; a ring of stones under the big tree's buttress
  roots (right of centre); the open survival tin in the front ferns; the game trail climbs in stone steps behind the
  Cub's tail; a shaft of light through the canopy hole.
- `creek`: the creek running left over stones; a thick clump of green bamboo at the centre; wild bananas (a yellow-green
  bunch) at the right.
- `falls`: a mossy ledge where the creek pours over; the brown river winding far below at the left, a rainbow in the
  spray.
- `fig`: a strangler fig's lattice of roots; a round brown termite nest on the trunk; a low branch reaching left (the
  capuchin's perch); lianas hanging right; a twisted water vine on a small tree at the left.
- `canopy`: the burnt ridge's black pines at the left, the falls' spray in the middle distance, a thread of smoke
  (Tito's camp), the sun low on the right (east).
- `trail`: Tito's palm-thatch shelter on stilts with a hammock and a pot; his smudge ring of stones; a pale ceiba at the
  lip of a red-mud gully with a stream at the bottom; the trail climbing on beyond it.
- `ridge`: black lightning-killed pines, a charred stump with an amber resin heart; a bush of shiny red berries; a cliff
  edge at the left where the path drops.
- `cave`: a limestone arch with stone teeth; a low passage where the stream goes in, a tall narrow crack at the right.
- `pool`: a round jade pool with white sand boiling at its centre, gray fern-hung ledges behind with a trickle at the
  left, a big tree with pink orchids at the right, the outflow over rocks at the bottom left; pale sand in front.
- `swath`: a lane of snapped trunks leading away to a blue valley, a yellow fabric strip in a broken tree at top left, a
  fallen trunk at the right.
- `chicle`: two sapodilla trunks slashed in zigzags (three until the Dec 22 2026 redraw) with sap bags at their feet, a notched pole on the left one, a
  black cauldron steaming on stones at the right, fallen fruit by the middle tree.
- `ruin`: a stepped mound with a broken stair to a doorway, fig roots down its right side, a carved stela on the left,
  fallen blocks on the plaza.
- `aguada`: a dark lily pond across the middle, old stone blocks on the far bank at the right, a gap of blue sky above.
- `river`: the stream comes out under rock at the left; a gravel bar with a heap of bleached driftwood; green cane at
  the right; the brown river beyond.
- Every room's edges are its own (Dec 21-22 2026, the owner: "the left side in a lot of the jungle paintings is
  identical … literally duplicated", then the right: "make sure that the left and the right side are never copied like
  that … it's going to scream AI created"): the rooms drawn with the crash attached had copied its frame, the dark path
  climbing up and left and, down the right, a pale trunk with vines, an orange heliconia and a big glossy leaf. The
  crash keeps them (it is the room they came from) and so does the ridge; the twelve others were redrawn whole (no
  strip merged on), each with its own two edges:
  - creek: the creek running on out of the left over its stones past mossy boulders in a muddy fern bank (downstream to
    the falls); a
    red-brown clay bank cut by the creek, roots in its face, the path back to the crash under it;
  - falls: a living tree leaning out over the drop, moss and ferns on its rock; a wet black rock wall with ferns, the stone path
    upstream low on the right;
  - fig: a wide trodden path out of the left through a sunlit gap (back to the crash, walked on both ways), the coiling
    vine beside it; two pacaya palms, bromeliads
    and a mossy log, the faint trail to the ruin;
  - trail: cohune palms with a footpath between them (to the chicle grove); a gumbo-limbo's copper-red trunk and mossy
    rocks by the gully;
  - cave: a wet limestone wall with a stone track climbing out (up to the ridge); a pale limestone buttress hung with
    roots, wild taro by the stream;
  - river: river-smoothed boulders and grass under the overhang; a stilt-rooted river tree and a stranded driftwood log;
  - pool: a tree fern and a mossy boulder by the outflow; hanging roots and horsetail reeds behind the orchid tree;
  - swath: a tree with its crown sheared off by the Cub; a tree knocked half over, its root plate torn up on end;
  - chicle grove: an old mahogany in philodendron and bromeliads; rattan palm and a chiclero's rain cape on a stick,
    the path to the camp (two tapped trees now, at 22% and 50%);
  - ruin: the corner of a lower platform gripped by fig roots; a thorny ceiba and a fallen lintel, the paved path on to
    the reservoir;
  - reservoir: thatch palms over reeds; a gnarled logwood leaning over the water, cattails;
  - the terrace: a gumbo-limbo and a fallen stela broken in two; a ruined corner of the terrace wall with a young tree.
  Every exit's box sits over its way out; the falls' way upstream moved down to the stone path.

## Status

See `scripts/README.md` and the timeline in the build report.

**Round 19's fixes (Dec 22 2026):** the finale stages in the open: after the smoke line she walks to her mark on the bar (195, 562), turns right, and the launch snakes in round the bend over 4.6 s to (400, 430), clear of her and in front of her; the mirror and the V of her fingers are played facing it, the wave too. The fallen tops sit in the lane's shadow as a broken X with ochre cut ends, and the chop leaves cut tops lying on the lane. She stands under the banana bunch, chops upward, and the bunch shows a hand gone. The torch is carried out ahead side-on (its own idle and walk sets while worn) with a clean flame, and at the cave mouth it leans into the passage before she walks in. The capuchin's tail hangs down and round the branch on every frame. Don Tito's mouth is two cells, dark with a lip colour, and Talk walks her to his boards' edge. The machete lies inside the open tin, its grip over the rim. The launch's horn is a recorded take, two honks (21 credits); the stone tumble is longer, spliced from its own take.

**Round 20's fixes (Dec 23 2026):** the fallen tops at the crash room's foot are four uneven treetops lying at angles (one new Gemini sprite, `sprites/raw/fallen_tops.png`, `prompts/fallen_tops_v2.txt`), chopped from their back-left edge (544, 600) in low strokes, and two cut log sections lie at the lane's sides after; the machete lies wholly inside the tin; on "Here! Over here!" she waves until the card covers her (five waves, about 7.5 s) and the launch stops about 20 game pixels out with brown water under its hull; the opening's crash has a flash, a hard shake, a leaf and splinter burst and a push-in; a click on the machete during the walk out from under the wing is held and played as the walk ends, and "First things first: the machete" is said only if she hasn't got it; the fig theme's wrap blended over 2 ms, the jungle theme 35 s, the creek's, the river's and the falls' beds twice as long, every bed 3 dB up and the cave's, chicle's and ruin's peaks held near -12 dBFS; Don Tito's pupils.

**Round 21's fixes (Dec 23 2026):** a click on the machete in a pause of the opening (between her locked lines under the wing) waits until the opening is over and then plays, so the seated pose never comes back at the tin (every game: `engine.isLockedMoment()`, `client/src/heldClick.ts`; `play.cjs --early-click machete_tin`). The lane chop: she stands up-left of the heap (548, 636) facing right and the stroke's blade turns down into it (`turn_blade()`), and after the chop she walks down the cut lane past the logs and out of the frame's foot before the room changes (`LANE_WALK`). The cut tops lie in leafy brush piles at the lane's sides under the two logs (`brush_clump()`). Each ocote stump shows its split once cut (a notch in the resin heart, the heart turned to amber pitch: `stump_split`, `stump_east_split`, shown by flags the split sets). Don Tito has the coil of rope over his shoulder his Look names, drawn on his sheet. The launch idles further out (466, 400) and runs in about 58 game pixels along the near water in 3.4 s, a bow wave and wake under its hull (`launch_foam`). The crash's push-in is held to its last 1.5 s. The cave, chicle grove, reservoir, ruin and creek beds are about 38 s, the take re-cut after itself (`regrain`), the swath's wind played backwards after its take; every bed at 48 kbps, inside the 32.8 MB budget. Nance lies in the ridge's grass across from the berries she mustn't eat (round 21's panel found Energy at two of five at the ridge's chop on the main route); its two lines are captions until a take. The falls' rainbow box stops short of the river below (`far_river` clickable).

**Round 22's fixes (Dec 23 2026):** the signal flash fires on "him", the last word of her aiming line, while she still holds the mirror up (a mark in `audio/voice/marks.json`); Don Tito feeds her once if she comes back to his camp at two Energy or less (his tortilla line, Energy full), so a player who eats nothing doesn't collapse on the second gully crossing; the ridge's nance is a bunch of yellow cherries that reads as food, its Look and eat lines voiced; the liana is cut overhead, falls, and she coils it over her shoulder; a first step onto the reservoir's bank turns the croc's eyes toward her before she backs off; once the tops are cut a strip of sunlit trodden earth opens at the crash's foot and she walks out of the frame down it; the ocote stumps are weathered grey wood with a resin streak, the cut notch the bright amber; an early Look during the opening is said after the opening's lines.

**Round 24's fixes (Dec 23 2026):** the launch runs in and she walks to meet it before the card comes in the black; the boatman waves on the win card; the snake is knelt at, faced and recoiled from, and its bite walked round in front of the heap; a step back off the ceiba, the creek's kneel on the bank, the lane's rim, a second log unlike the first, the croc gliding in, the mirror glinting (docs/HISTORY.md).

**Round 25's fixes (Dec 23 2026):** both snake tries walk her round the heap's front from any spot and kneel her at its near end facing it (the first rears, the second slides out and bites); the anona goes in the mirror's flash, so it never sits on the launch's hull; the finale's black holds under the card; the croc swims 34 units in at her with a V of wake as it warns; the second cut log forked and slanted and the lane's sunlit bands in fine steps; the mountain mist fine motes (docs/HISTORY.md).

**Round 26's fixes (Dec 23 2026):** the snake's second try answered in place, so she walks straight round from wherever she stands; the first reach kneels flush to the heap's foot with her hand under its tips, the coil pouring down to the heap's end to rear at her hand and sliding home after; the anona left of the river's way in, clear of her; the croc's glide with two eye knobs and an unbroken V of wake; the lane's right-hand log bleached and shorter (docs/HISTORY.md).

**Round 28's fixes (Dec 23 2026):** the snake's walk is one walk on the floor's own path (no V from the right; the floor under the heap stops well in front of the logs' feet), and after the warning she backs a step down off the logs; wading the gully she keeps the line in her trailing hand (the tether runs on to it); the croc's glide eyes a step bigger; the lane's bleached log clear of the fern (docs/HISTORY.md).

**Round 29's fixes (Dec 24 2026):** the finale is a locked moment (the flash, "Here! Over here!" and the boatman's line are `lock_input`), so a click on her or the floor only skips the line, a click on a thing waits for the card, and the boatman's line always plays (filmed with real clicks on her, the floor, the cane and an item); the smoke and the launch's arrival, and every death's line, are locked the same way; the torch walk's dark bar over her head is gone (`build_sprites.py` `shift()`: the carry frames moved without wrapping the idle's boots round to the top); a first Hand on the snake is staged as the heap's first reach (round to the near side, kneel, the coil rears, she recoils) instead of a walk 310 units off to the heap's far end; while the snake lies there the cane is cut from where the warning leaves her (604, 613), clear of the coil (`walk_to_variants`), the two strokes on her own sets where she stands; the croc's warning is said side-on to the water (a pose of her idle facing it, about 5.2 s, through "the two knobs turn my way"), and she backs off on "Back onto the clay".

**Round 30's fixes (Dec 24 2026):** the finale's dip to black waits for the picture, not the words: its beat is a clock wait (`DIP_WAIT`, 6.2 s from the boatman's line: the wave twice, her walk down to the bow, a 0.8 s rest; never shorter than the launch's run in), so clicks that skip the lines skip words only (filmed with no clicks, clicks on her, mixed clicks and floor clicks: she stands at the bow at (262, 500) before the dip every time); the green cane is refused while the snake lies beside it ("Not with a fer-de-lance coiled a few feet from the cane. The snake first, then the leaves.", in place, voiced), since every stand spot clear of the coil was reached by a walk over it; the key's navy (`#000047`) is gone from every Nell sheet (`build_sprites.py` `no_key_blue()`, each pixel taken from its darkest neighbour); the reservoir's bed no longer comes round (0.5 s pieces and the ruin's take laid under it: self-correlation 0.57 to 0.43); without the machete the croc's retreat says "Bare hands against that. My machete's still lying in the survival tin by the Cub." (voiced); a test start that hands over items no longer brings the first-item tip.
