# The Wreck of the Marguerite — design

**Audience:** grown-up adventure players, King's Quest V level (the owner, Dec 17 2026: tone, difficulty and danger,
never adult themes or gore). **Danger:** nine ways to die, each fair: the hazard is seen or said first, and the first
careless try only warns (Teo, Sully or the thing itself); the second kills, on a dry card the narrator reads to the
player ("you") that ends on what to do instead. The torn plates at the reef (Cut Line), boots off in open water (Up Like a Cork), swimming into the
ghost net (Fouled), the gilt rail hanging by one bracket in the stair hall (Gilt Edge), poking Bartholomew (Bartholomew
Keeps It), running out of air a second time (Out of Air: Teo pumps her back once), and the Corbetts' firing wire at dusk
(A Second Sinking), the moray under the stern's rudder (The Landlord: walk up to its door and it lunges, short of
her the first time, and she backs off; walk up again in the same visit and it bites the hose; every visit warns afresh), and the scorpionfish on a crate lid in
the hold (Not a Rock: a Look shows a lump that blinks; the first reach only warns); Sully finding her twice on the decks in the afternoon hauls her up (Hauled Up). Checkpoints: the
stair hall, the afternoon, every arrival in the hold, dusk; Undo and the autosave do the rest.
**Art:** the house style (docs/ART_GUIDE.md → The House Style (Follow the Water)): 1993 VGA pixel art on a 480x270
grid, `setting.pixel_art` 480x270, sprites at `scale: 2.0`, every picture made by the agent through the Gemini API
(`tools/advkit/imagegen.py`, cap US$9.50 for the whole game (raised from US$5.00 on Dec 22 2026, the owner's go, for the reef screens drawn afresh, then to US$5.60 and US$6.20 for the interiors' two passes, US$6.30 for her reach sheet, US$6.95 for the interiors' third pass, US$7.05 for three rooms' fourth, US$7.90 for the interiors' fifth and US$8.80 for their sixth), every call in `scripts/prompts/pictures.json`).
**Spelling:** en-GB (a Hungarian-born diver trained on English salvage boats, 1922). **Length:** 45-60 minutes.
**Voice:** cast on Dec 19 2026 (Ida "Emese", Teo "Géza", Odile "Nathalie", Anton "Cyril", Sully "Steve", the narrator
"David" on the opening, the death cards and the win's close; ElevenLabs Eleven v4). Every line is voiced:
1,326 of 1,326 (516 different lines; `python3 tools/advkit/voice.py --report adventure.json`, round 14), the last
re-take Teo's keepsake line naming all five (batch v11, one take, 74 credits).

## The owner's brief (condensed)

A beautiful underwater adventure with a shipwreck, "really beautiful, shockingly good and cohesive", with amazing
colours like the jungle one. Genuinely clever puzzles; every item with a real purpose and context, so the player is
never lost. 19 screens, about 24 items. A variety of positions for the hero: she starts on the ground (the launch's
deck), goes down; outside and inside; sometimes walking on the bottom in weighted boots, sometimes floating. Every
adventure opens with a ~10 s animated intro that shows what happened (since Dec 19 2026: 20-30 s, narrated, several
scenes; this one is about 28 s, below).

## Story

**1901.** The Bellweather Line's *Marguerite*, a small, smart liner on the island run, takes the Lantern Reef passage
at night at full speed: Captain Hale wants the Line's prize for the fastest crossing of the season. The chief engineer,
Anton Marchand, refuses the order on the speaking tube, is overruled, and the ship strikes. Thirty-one people drown.
The inquiry reads the bridge log ("half ahead, a sudden current") and blames the engineer, who went down with her.
Before he went back to run the pumps, Anton borrowed the purser's dictating machine, spoke what happened into a wax
cylinder, sealed it in a biscuit tin and wedged it where the sea couldn't reach: the bubble of air trapped in the
crown of the boiler room. He told his wife only "It's safe where the fire lives and the sea can't reach", and put his
wife and their daughter in a boat.

**1922.** Ida Varga, 23, a salvage diver's apprentice, works for her uncle Teo off the island of Saint Ilse. The
daughter, Odile Marchand, now a schoolteacher of 28, has paid for one day's diving with her savings. The rival crew,
the Corbetts, have a permit to blast the hull at slack water this evening to get at the purser's safe. One of them,
Sully Corbett, was the *Marguerite*'s cabin boy; Anton pulled him out of the flooding stokehold that night.

Ida dives in a brass hard-hat helmet and a canvas dress, on an air hose and a speaking line to Teo's hand pump. She
finds the doll Odile left in cabin 14 (Papa sewed the key to his store into it), the lamp, the tools, the purser's
safe and its oilskin pouch, and the tin. At dusk the Corbetts tap "all clear to fire" on the hull; Ida taps back
S-T-O-P, and a name. On the launch at sunset Odile plays the cylinder on Teo's old phonograph, and her father's voice
says what happened and asks someone to tell his girl he stayed on purpose. Sully, alongside in his boat, hears it.

## The two ways she moves (the owner's ask)

| Mode | Sprite sets | Floor | What it's for |
| --- | --- | --- | --- |
| **Boots on** (walking) | `idle`, `walk` (a heavy, deliberate diver's walk), `talk` | the room's `walk_area`: the sand, the deck, the wall that is now a floor | anything that needs purchase: prying, turning a spanner, hammering, standing in the deep |
| **Boots off** (floating) | `float` (her `walk` is `swim`: a slow side-on breaststroke), no footsteps | `walk_area_variants` on the flag `afloat`: the same floor plus the high places (the porthole, the bunk, the roost, the shaft, the air pocket's ledge), `motion: "smooth"` | reaching high things, going up a shaft |

Boots come off and on with one big button bottom left, key **B** (`setting.actions` with `prominent: true` and
`key: "B"`: **Boots off**, **Boots on**; Dec 19 2026, it used to hide in the top corner), which run
`unequip_item`/`equip_item` on the `boots` item, set the `afloat` flag and swap the sprite set (`set_character`).
Teo forbids boots off in open water (a diver who "blows up" rises like a cork): outside, the button only shows on the
promenade (Amidships), right up against her side under the open porthole; on the open-water screens (the descent, the
bow, the funnel, the stern) there is no button at all (round 12: a button offered there, whose second press killed,
read as a trap). Up Like a Cork is only for a diver who unclips her own boots there on purpose (a Hand on herself),
warned by Teo the first time. Exits that need one mode say so in the other: "I'd bob straight back up:
boots on to go down", "Boots off to rise up the shaft". The rule the player learns: **floating reaches, standing
pushes.** Inside the boiler room's air pocket she is out of the water and heavy again, so she can pry there afloat.

Her lamp is a wearable on a `chest` anchor (`wearable.anchor`, points per frame in every set), drawn on her
breastplate, lit (a glow light in the dark rooms' `lighting_variants`). In the hold (round 12) the lamp's light is
real: the room is graded dark and her lamp is a tight white pool that goes where she goes (a light with
`follow: "hero"`, `ambient_lighting.blend: "screen"`), so "My lamp makes a white room in the dark" is what the
screen shows. The hold's hose comes down from the galley's hatch, and she steps off
the ladder onto the plates in front of the motor car, clear of the scorpionfish's crates.

Her hose is one plain tan line (owner, Dec 29 2026: back to the simple hose it was, after the later floor runs,
slack bows and rises up her back stuck out everywhere): from where it comes into each room (`HOSE_FROM`) to the back
of her helmet, sagging a little, standing or swimming (`hose_tether` in the generator). On the launch it runs from
Teo's coil, and the opening's last shot draws the same line (`sprites/hose_landing.png`), so it is on her from the
first frame she is seen.

## The map (19 screens)

```
 SURFACE   [launch] ── [descent]
                           │ (down the shot line)
 OUTSIDE   [bow] ── [promenade] ── [funnel] ── [stern]
                        │ porthole (float)
 INSIDE    [ballroom] ── [staircase] ── [dining] ── [galley]
               │          │      │                     │ provisions hatch (boots, lamp)
           [cabin14]   [music]  shaft up (float)     [hold] ── [engine] ── [boiler] ── [stokehold]
                          │      │                              (hatch: spanner)   (scenic, round 7)
                       [purser] [wireless] ── [bridge]
```

**One ship, read left to right (owner, Dec 20 2026: "what ship is being shown behind there?").** The outside is the
liner's side seen from the sand, bow at the left and stern at the right, and every screen says so: from the reef
under the launch she is seen whole, far off to the right with her bow toward us; walking right arrives at the left edge
of the next screen (`bow` → `promenade` → `funnel` → `stern`) and left at the right edge; her hull is always behind the
sand, never in front of it, in one palette (black riveted plating, rust-orange patches, a white rail, brass ports).
The reef's wreckage is a few small scraps of her own plating on the sand left of the line (its Look and its death
always said plates; the picture used to show a small second boat). The promenade's teak deck sits in her iron: plating
with a brass port either side, a white frame edge where iron meets teak, the deck's white girder along the planks'
foot (all since replaced by her hull side, below). Five masked Gemini edits in two passes (`scripts/prompts/edit_*_one_ship.txt`, then `edit_descent_debris.txt`
and `edit_promenade_hull.txt` on the owner's second look), each with the bow attached as her look, merged by
`build_rooms.py` `EDITS`. A third pass (three more edits, each masked on the room as merged): her iron runs out of
the promenade's top and both sides with no water anywhere above the sand (its hull had rounded top corners, a box on
the sand), the hull behind the funnel runs on to the left edge instead of ending in a rounded stern mid-ship, and the
far liner from the reef is long, low and dark with a row of ports and only a stump where her funnel stood (it lies
fallen two screens on; the second pass drew her pale and short with a funnel standing, a small steamer).

**Every reef screen has its own edges (owner, Dec 22 2026: "make sure that the left and the right side are never
copied like that ... it's going to scream AI created").** Every room drawn with the bow attached had copied its frame:
the same orange branching coral, purple tube sponges and sea fan in the lower left, the same purple coral and kelp in
the lower right, the same clump at the hull's foot and the same pebbles in the sand (up to 32% of an outer third
identical between two screens). The bow, Amidships, the funnel and the stern are now whole new pictures, each drawn
with the room as it stood attached as its layout (its copied corners and sand left grey) and its own edges, fitting
where along her it lies: at the **bow** a shelf of reef rock with a green brain coral and yellow tube sponges, and
low pale-blue staghorn and a half-buried cargo barrel at the right foot, the sand above them left open as the way on;
**Amidships** a fallen plain white lifebuoy with a coil of rope and green sea grapes, and a dark-red sea fan on a
boulder over a giant clam; at the **funnel** spilled coal and a broken funnel stay with yellow sea whips, and brown
barrel sponges over pale green bubble coral; at the **stern** volcanic rock with sea lettuce and an orange
elephant-ear sponge, and the moray's black hollow under a rock ledge by the rudder's foot with red sea grass and coral
rubble. Hull, ports, porthole, davit, tear, funnel, propellers, rudder and both lines stand where they stood, so only
the floors, a few stand spots and the funnel's two boxes were refitted. Five calls, $0.34 (the bow re-prompted: its
first try stood a barrel across the way on). `tools/check-edge-copies.py` runs in `make.py check`; the boiler room
and stokehold (one room seen twice) and three pairs that share only plain open water or sand are accepted in
`metadata.lint.edge_copies`.

**Every interior has its own corners (owner, Dec 22 2026, the same ask).** Ten interiors drawn with the bow attached
had kept its orange branching coral at the lower left and its purple coral and kelp at the lower right. Each was drawn
again whole, one Gemini call, with the room as built attached as its layout and those corners painted flat grey, so it
fills them with what belongs in that room: the **stair hall** a gilt chair and a toppled blue-and-white jardiniere, the
fallen chandelier and an empty frame; the **dining saloon** a plate rack spilling plates and a rolled tablecloth, a
tipped wine cooler with bottles and a decanter; the **galley** a toppled copper stockpot and enamel mugs, tins, a
cleaver and a rolling pin; the **music salon** a music stand with loose sheets and a violin case, a cello and a
stool; the **purser's office** a drawer of tickets, a basket and an inkstand, a mail sack and a brass desk lamp;
**cabin 14** a hatbox and buttoned boots, a steamer trunk; the **bridge** the ship's bell and a red and green lantern,
rolled charts and a sextant in its box; the **hold** mail sacks spilling letters, a cargo net and crates; the
**engine room** a toolbox, a coil of line and an oil can, fallen pipes and a valve wheel; the **boiler room** a fire
rake and an ash bucket, a cracked gauge and a pipe. Everything the game uses stands where it stood (the porthole and
the collapsed stair, the safe, the store and its padlock, the hatch, the ledge and its ladder), so only the floors
(cut short of the new corner things, top to foot), the hose's floor points in the deep rooms and the purser's way
back were refitted. The open safe and the open store and hatch are masked edits of the new rooms. Twelve calls,
$0.81. A harsh review then found the same coral motifs recurring inside the rooms (a pink branching coral high in a ceiling corner, a coral-and-kelp rock shelf in the galley and the hold, coral mounds on three floors, a ripple band on the dining saloon's ceiling), so the same day seven of them (dining saloon, galley, hold, music salon, bridge, boiler room, stair hall) and the stokehold were drawn whole again with those motifs greyed in their layout and the prompt saying no coral, sponge or kelp up high, no reef-rock shelf, no coral mound on a floor and no ripples indoors: the growth inside is rust, a few streaks of weed and silt. The boiler room's catwalk stands on brackets and posts, the music salon's stool is a plain wooden one (no brass disc), the stair hall's lower flight turns at a half-landing toward the landing, and the stokehold, until then the boiler room re-dressed with two edits, is its own room (a wheelbarrow and a water can, a fire rake and ash in its corners). Nine calls (one a re-prompt for the boiler room's catwalk), $0.60; $6.14 of the $6.20 cap.

A second harsh review still found reef growing indoors and a few things that read wrong, so the same day the eight were drawn whole a third time, each prompt carrying its own must-fix list and every prompt now ruling out rust icicles under the cornices, sunbeams indoors (only a dim glow at the portholes), wavy or sandy floors and a soft streaky band at the foot: the boiler room's lamp dead and no green mound by the ladder, no weed on the music salon's ceiling or cornice, the stair hall's lower flight rising to the landing and turning up toward its collapsed end with clean panelling, no ripple band on the dining saloon's ceiling, no kelp on the galley's walls, crates and trunks against the hold's walls with its arch and the motor car bare, and no sand on the bridge's planks. The stokehold was drawn from text with only the bow attached for its pixel size, so it is no longer the boiler room's layout: square girders under a low ceiling, a coal bunker heaped behind its doorway, the chute above it, shovels in their rack, trimmers' barrows, the speaking tube and two furnaces in a brick wall. Every hotspot, floor, stand spot, arrival and the hold's and galley's ladders were refitted to the new paintings. Nine calls (one a re-prompt for the stair hall), $0.60; $6.81 of the $6.95 cap. A third review still failed four: the stair hall (a light beam, its centre flight running into the wall), the hold (weed on the motor car, drips under its beams), the dining saloon (rust drips, tablecloths and ceiling too white after 21 years under the sea) and the stokehold (portholes glowing in the deep, and a violet cast beside the teal boiler room). The first three were drawn a fourth time with their faults greyed (`edit_raw/refs/<room>_regen4_layout.png`): the stair is one buildable shape, a flight to a half-landing and a second flight up to the gallery, with no light cone; the car bare; the cloths and ceiling stained to the room's sea tones. The stokehold is graded in code (`build_rooms.py` `grade()`, each game pixel a smooth function of its own colour: its blues turned toward the boiler room's teal and a step darker, the portholes' bright glass graded dark and their rims dimmed). Three calls, $0.20; $7.01 of the $7.05 cap. The dining saloon's floor starts in front of the cloche and candlestick.

A fourth review found rust drips and streaks running down the walls in every interior, so ten rooms (the stair hall, ballroom, cabin 14, dining saloon, galley, music salon, wireless room, bridge, hold and boiler room) were drawn whole once more, one call each, the shared prompt ruling out drips, streaks and icicles under beams, cornices and portholes, and each room's own open items in the same call (`edit_raw/refs/<room>_regen5_layout.png`, the drips and faults greyed): the stair hall has one stair, a centre flight up to a half-landing against the wainscot that turns into the collapsed upper flight; the hold's motor car has a dull silted windscreen and its hatch is a dim deep-water blue with no daylight; the dining saloon's walls are carved oak with tarnished gilt, its chairs pushed in or lying flat on the floor; the ballroom (no sunbeams, no coral or kelp on its walls and chandeliers) and the wireless room (no skylight, no coral on the set) were drawn whole for the first time, and the Morse card's removal was made again as a masked edit of the new wireless room. Two re-prompts (the dining saloon's chairs still leaned, cabin 14 still had a cone of light, `raw/tries/<room>_try5.png`). The galley's hatch, crock, range, pans and arch, the ballroom's palm stand and the wireless room's stool were refitted in the floors and hotspots; the interiors' lights and motes are cool now. Thirteen calls, $0.87; $7.88 of the $7.90 cap; the pictures before are in `raw/v5/`.

A fifth review still found faint drips in every room, so on the owner's go nine were drawn whole a sixth time (the wireless room, hold, stokehold, music salon, bridge, cabin 14, boiler room, ballroom and dining saloon). Saying "no drips" had not worked, so each prompt now describes the walls positively (clean, uniformly silted metal, paint and wood, evenly coated in fine grey silt, soft even shading, no vertical marks of any kind) and attaches the galley, the cleanest room, as the example beside the room's own layout, whose walls were smoothed of streaks outside the hotspots (`edit_raw/refs/<room>_regen6_layout.png`). The ballroom has its own dark green planter and nothing growing; cabin 14's ceiling is flat stained boards and its deck light dark. The Morse card's edit was made again on the new wireless room, and the ballroom's watch moved clear of the palm stand. Three re-prompts (cabin 14's light band, the ballroom's light wedges, then a sprig of coral). Thirteen calls, $0.87; $8.75 of the $8.80 cap; the pictures before are in `raw/v6/`. That pass's layouts had been smoothed with a horizontal median, and the pictures copied its smears, so the hold, stokehold, music salon and bridge keep their fifth drawings (the sixth set aside in `raw/tries/<room>_pass6.png`).

From then on one room at a time, each judged and reviewed alone before the next (the owner). The ballroom was drawn a seventh time, its own picture attached unfiltered with the back wall left of the doorway and the floor greyed: the wall in soft shadow and the marble a deep grey-green (two calls, one set aside; the picture before in `raw/v7/`).

The bridge was drawn alone the same way (one call, $0.067). Its five windows are each different, its walls plain where rust ran, and its hatches closed planked covers. The telegraph's lever, which the redraw dropped, is put back from the drawing before (`raw/v7/`) in whole game pixels.

The wireless room was drawn alone too (one call): no shaft of light across its left wall, no light ovals on its ceiling, and the Morse card aged paper on its pins (its taken state cut again from a masked edit of the new room).

**Open: the hold.** It keeps its fifth drawing (rust runs on the back wall's bays and round the right doorway, a grey patch on the deck). Two single-room tries were set aside: with small patches greyed Gemini drew the rust and the patch back; with the whole bays, wall and deck greyed it drew the deck as one flat darker rectangle (`raw/tries/hold_try7*.png`).

**Open: the music salon.** It keeps its fifth drawing, with its faults: rust runs under the cornice, rust on the piano, one palm in two pots and a sofa lounge through the stair hall's opening. Its two single-room tries are set aside. The first fixed the piano (dulled black lacquer), the palm (loose sheet music) and the opening (dark, with the stair's first steps) but drew two new rust runs. The second, with the first attached and the runs greyed, cleared them, but came back with an olive moulding on the panel behind the dictating machine and an olive tongue beside the office door. A per-pixel tone grade left visible patches. `raw/tries/music_try7b.png` (prompt `prompts/tries/music_try7b.txt`) is the best start for a later masked fix of those two spots.

Every pickup is seen taken (Dec 22 2026). Four had no pose that fitted: the hammer and knife off the launch's bench and the spanner on the engine room's store were taken standing with nothing on her, and Pomme off the top bunk afloat; her old reach sheet has both arms overhead and her kneel is too low for any of them. One Gemini sheet (`sprites/raw/ida_grab.png`, $0.067, first try, laid out by `layout_guide.py grab` beside her model sheet) draws her near arm straight out: at shoulder height standing (`grab_high`) and forward and up from the glide afloat (`grab_float`, the glide, then the reach). Her hand is measured on each frame and her spot worked out from it (`advkit.anchors` `grab_offset`/`reach_spot` in the generator's `GRAB`), so the hand lands on the thing and it comes away as the hand closes: the bench from her left, the spanner (now hung on the open store door's mesh, where it reads against the dark shelves) booted or afloat, Pomme from the bunk's left end. The validator's `pickups` lint is on for the game. 96 pictures, $6.21 of a $6.30 cap.

**She sank upright, and every room agrees (owner, Dec 21 2026).** She sits upright on the sand, so nothing inside lies
on its side, and the sea fills every room to the ceiling: the only dry place is the boiler room's trapped air. The
upright pass (ten masked Gemini edits, `scripts/prompts/edit_*_{side,dry,liner,lamp,stair}.txt` and
`edit_promenade_upright.txt`, which the owner's next look replaced and which is kept unused as a record; masks from
`build_outside_masks.py`'s `UPRIGHT` table, drawn on the room as it stands):
- **Amidships** (view id `promenade`): the screen we walk along is her hull side, not a deck. Riveted black plating
  with rust runs off the top and both sides, a white rail band along the top and a row of brass portholes at the
  funnel screen's height; the planks and the hanging deck chairs are gone (the chairs were a Look only); the davit is a
  lifeboat davit at her rail; the one open porthole, fouled by the ghost net, is still the way in to the stair hall.
  `build_overlays.py` cuts the net's patches against the room before the hull edit (`NET_BASE`), so they still fit.
- **No half-flooded rooms:** the ballroom's water-surface ceiling and the pool on its floor, the music salon's surface
  ripples and the bridge's puddle are painted out (a coffered ceiling, a marble floor, a panelled ceiling, planks).
- **The far liner** from the reef reads as a liner (tiered white superstructure, a long hull), not a submarine.
- **Dead lamps** in the engine room, boiler room and stokehold: the wall lamps are unlit, and the rooms' warm lamp
  lights are faint cold light from above.
- **Dusk is one light:** the descent, bow and stern dusk take the funnel's warm tint with their painted rays toned
  down (`dusk_rays`), and the rooms whose portholes show outside dim and warm at dusk (`inside_dusk`).
- **The stair hall** is a readable grand staircase: the lower flight rises to the landing, the upper flight lies
  collapsed with its gilt rail hanging (the `balustrade` hotspot, now "Collapsed stair"; a `grand_stair` hotspot on
  the lower flight), so the shaft is plainly the only way up.
- Crossings: from the reef she arrives on the bow's sand walking in from the left, and the hose runs in from the left
  edge; the outside screens' edge exits are wide boxes at each edge, clear of the shot line and the basket.

**The reef's life answers (owner, Dec 20 2026).** The first water a player stands in: the sea turtle, the jacks, the
barracuda and the jellyfish each show a name under the cursor and answer Look, Hand and Talk where she stands
(`REEF_LIFE`, advkit `creature`, stateless); a Hand sends the turtle gliding off over the scraps, back on her next
visit. The far liner answers too (`far_liner`). Captions until a voice batch (15 lines).

**The bag and boots tip is said as she lands** (`LANDING_TIP`): the end of the walk off the shot line's foot, the
first time down, input held; it used to trail the leak's lines at the bow, a room later.

| View | What it is | Why it's there |
| --- | --- | --- |
| `launch` | Teo's launch at anchor over the wreck: the brass air pump, Teo, Odile, Teo's Edison phonograph on a crate, the diving ladder; the Corbetts' black launch across the water | The goal, the people; the ending plays here at sunset |
| `descent` | The reef under the launch: the shot line down to the sand, a few scraps of plating the reef tore off her hull, and the whole liner small and hazy far along the reef to the right, bow toward us; a sea turtle, jacks, a barracuda and a jellyfish that answer | The going down (and up); the first sight of her, and which way she lies |
| `bow` | The bow, upright in white sand, coral-grown; the brass builder's plate; the anchor; the shot line's weight and Teo's basket | The leak and the basket; the year of the Line |
| `promenade` | Amidships: her hull side, riveted black plating with rust, a white rail band, a row of brass portholes; a lifeboat davit at her rail; a tear in the plating; the one open porthole high up, fouled with a ghost net | Boots off for the first time; the way in |
| `funnel` | The fallen funnel on the sand, a coral tunnel, in front of her hull (the bow's black riveted plating, rust streaks, a white rail band, brass ports); fish | The noise that draws the grouper out; a hiding place |
| `stern` | The rudder and the two bronze screws; the Corbetts' line; their charge at dusk | Sully's work; the climax |
| `staircase` | The grand stair hall, the hub: the stair up to the landing, its upper flight collapsed and its gilt rail hanging; the deck plan, the shaft up, the hatch down is in the galley | Where everything inside starts |
| `ballroom` | Chandeliers standing out like coral trees; Bartholomew the grouper in the forward doorway, later on his roost with a glittering hoard | The grouper; the spoon and the watch |
| `dining` | Tables bolted to the floor; silver everywhere | The spoon; the way to the galley |
| `galley` | Copper pans, ranges, biscuit tins; the provisions hatch down | The lard; the way down |
| `music` | The grand piano, fallen off its legs; the purser's dictating machine on its stand, one cylinder slot empty | The clue: Anton spoke into it |
| `purser` | The safe, the ledger, the pigeonholes | The riddle and the safe |
| `cabin14` | Odile's cabin: the bunk high on the wall, Pomme in it; Anton's photograph | The doll |
| `wireless` | The Marconi set, the spike of last messages, the Morse card | The card |
| `bridge` | The wheel, the engine-order telegraph still at FULL AHEAD, the log, the Master's cabin door, "7" | The captain's number, the proof |
| `hold` | Crates, a motor car broken loose | The tyre lever (item `crowbar`) |
| `engine` | The triple-expansion engine, its wall lamps dead, the engineer's desk, the locked store, the bolted boiler hatch | The store, the hatch |
| `boiler` | The two Scotch boilers, the silver ceiling of trapped air, the ledge, the fallen grating, the tin | The cylinder |
| `stokehold` | The firemen's stokehold behind the boiler room: coal bunkers, the furnace doors, shovels, the speaking tube to the engine room (scenic, round 7) | A fireman's cap badge, "S. Corbett, 14", a keepsake that gives Sully one more line at sunset; never on the route |

Close-ups (views with `back_label`, no extra screens): the photograph, the deck plan, the ledger, the Morse card, the
builder's plate, the bridge door's plate, the message spike, the telegraph (`camera_zoom`).

## The main thread (each step motivated before the player needs it)

1. **Launch.** Teo and Odile are conversations: after each answer the questions come back, and the goodbye ("I'm going down.", "I'll be careful.") or Esc leaves. Odile tells why she came, gives her photograph (her at seven in the door of cabin 14 with Pomme, her
   doll) and the one thing her mother remembered: "safe where the fire lives and the sea can't reach". Teo gives the
   signal hammer (two taps all's well, three haul me up) and the knife (both lie in plain sight on the bench by the
   ladder: the first foothold, a sprite that reads as something to take; Dec 19 2026), and says he'll send anything she needs down
   the shot line in his basket. Down the ladder.
2. **Bow: the leak.** A hiss: the hose coupling weeps bubbles and Air falls each move (`meters` Air, `active_when`
   the leak). Talk to the shot line: Teo sends a clamp down in the basket; take it, use it on herself. This teaches the
   meter, the basket and the speaking line.
3. **Promenade: the way in.** The open porthole is high up and fouled with an old net. Boots off (the new button),
   float up, cut the net with the knife, float through. Teo has said where boots off is safe (his "What do I need to
   know?", and on her first arrival here: "Right up against her side there, you can unclip your boots and float up"). She comes into the stair
   hall through the one open brass porthole in its back wall (the same porthole seen from inside, open onto lit
   water, its light across the panelling), drifting down to the floor; going out, she floats up and through it. Her air hose
   runs out of that porthole, as in every room it runs from the opening she came in by. Once she has been through it
   both ways (`porthole_known`), each later crossing is one click and a quick dip to black that leaves her where the
   long one would (round 12: the route crosses six times).
4. **Staircase hub.** The deck plan (close-up) says where things are: cabins forward past the ballroom, the purser off
   the music salon, wireless and bridge up the shaft, the engine and boiler rooms below, reached from the galley's
   provisions hatch. "Where the fire lives" = the boiler room.
5. **Music salon.** The purser's dictating machine has one cylinder missing from its rack and a tag in the purser's
   hand: "Lent Mr Marchand, 11.40 p.m." So Anton recorded something.
6. **Ballroom: Bartholomew.** A grouper the size of a piano fills the forward doorway and won't move (he snaps at the
   knife, ignores everything). Teo on the line: "Groupers come to a knock, curious. Bang on something big that rings."
   The funnel outside rings like a bell: hammer on the funnel (boots on), a big noise (`add_noise`), and Bartholomew
   swims out through the funnel mouth to see. **Noon** (`advance_phase`): the sun stands straight over the wreck; when
   she comes back in he has settled on his roost up on the great chandelier, out of the doorway.
7. **Cabin 14.** Pomme is in the bunk, now high on the wall: float up. Anton's photograph on the wall.
8. **Pomme goes up.** In the basket at the bow. Teo on the line: Odile is crying; then: "Papa sewed a secret into her
   so I'd never be scared." She opens the seam and the basket comes back with a key on a brass tag, "ENG. STORE".
   **Afternoon**: Sully Corbett goes down, patrolling the outside decks. His helmet hisses before he comes; hide (the
   davits, the funnel, the anchor, the screws) or leave.
9. **The deep needs light.** The galley's provisions hatch is black; Teo sends the electric lamp down in the basket
   (its cable rides with the hose; its battery is the Lamp meter, Teo swaps it when asked). The deep costs Air each
   move (the pump can't keep up at that depth).
10. **Hold:** the motor car's tool roll has a tyre lever, as good as a crowbar. **Engine room:** the store key opens the engineer's store: a
    spanner. The boiler-room hatch is seized; lard from the galley's crock on the threads, then the spanner turns
    (boots on: "floating, every push pushes me").
11. **Boiler room.** The trapped air shines like a silver ceiling. Float up to the ledge in the pocket; crack the
    faceplate for two breaths of twenty-one-year-old air (Air +3). The tin is under a fallen grating: pry it off with
    the tyre lever (out of the water she is heavy again). In the dry she opens the tin: a wax cylinder in a cotton
    sleeve, and a note, "For my Odile". Wax that has been dry for 21 years cracks in seawater: she won't carry it out
    bare.
12. **The safe.** The purser's ledger: "Combination: the Master's own door, then the year the Line was born." The
    Master's cabin door on the bridge (up the shaft, floating, through the wireless room) says 7; the builder's plate
    on the bow says the Line was established in 1888. 71888. Inside: gold (she leaves it), the purser's oilskin
    pouch, and an envelope for cabin 14 with a locket in it (bonus).
13. **The cylinder, sealed.** Back in the air pocket: oilskin pouch on the tin, the cylinder wrapped dry. **Dusk**,
    slack water: Teo, urgent: the Corbetts have set their charge at the stern and are tapping "all clear to fire".
14. **The climax, at the stern.** With the Morse card from the wireless room, hammer on the hull beside the charge:
    S, T, O, P, entered dot by dash off the card with no beat to keep (a keypad of a dot, a dash and a letter break,
    the card beside it; since Dec 22 2026, the owner: no timing or dexterity puzzles; `widget_solved`). Sully, at the charge, freezes, taps back W-H-O; she taps
    M-A-R-C-H-A-N-D. A long pause. He lifts the charge off the plates and points up.
15. **The ending, on the launch at sunset.** Up the shot line. Odile winds Teo's phonograph. Her father's voice.
    Sully's boat drifts close with its engine off. The card: the inquiry reopened, the wreck a protected reef;
    keepsakes change the epilogue.

**Bonus keepsakes** (`add_score bonus`, `max_bonus` 5): Anton's pocket watch from Bartholomew's hoard (toss him the
dining-room spoon: he lunges for the brighter thing), the locket from the safe, the false log page from the bridge,
the brass button the hawksbill turns up on the funnel, and the fireman's cap badge in the stokehold. Odile names the
kind of thing before the dive (his jacket's brass buttons, the stokers' boys' cap badges), and Teo's first line
inside says there are five (round 14). Every keepsake she picks up pins how many are left in the journal ("One
keepsake for Odile. Four more down here.", `KEEP_LINES`, read from the keepsakes in her bag, never a counter; round
13, replacing round 12's one-off `keepsake_noted` note).

## Puzzle graph

```mermaid
graph TD
  L[Launch: photo, hammer, knife] --> B[Bow: leak]
  B -->|talk to shot line| CL[clamp in basket] --> FIX[clamp on hose]
  FIX --> P[Promenade] -->|Boots off, knife on net| S[Staircase]
  S --> M[Music: dictating machine clue]
  S --> BR[Ballroom: Bartholomew blocks]
  BR -->|hammer on funnel outside| NOON[Noon: doorway clear]
  NOON --> C14[Cabin 14: Pomme, float]
  C14 -->|basket at the bow| KEY[store key] --> AFT[Afternoon: Sully patrols]
  S --> G[Galley: lard] -->|dark| LAMP[lamp from the basket]
  LAMP --> H[Hold: tyre lever] --> E[Engine: store key -> spanner]
  E -->|lard + spanner, boots on| BO[Boiler: air pocket]
  BO -->|tyre lever on grating| TIN[tin: cylinder, needs a dry pouch]
  S -->|shaft, float| W[Wireless: Morse card] --> BRG[Bridge: door 7]
  B -->|plate| Y[1888]
  BRG & Y --> SAFE[Purser: safe 71888 -> oilskin]
  SAFE & TIN --> SEAL[sealed cylinder] --> DUSK[Dusk: charge set]
  DUSK -->|Morse card + hammer at stern| STOP[S-T-O-P] --> UP[up the line] --> WIN[sunset: the cylinder plays]
```

## Items (21, each with one job)

| Item | From | For |
| --- | --- | --- |
| Weighted boots (worn) | on her feet | walking; off to float (HUD buttons) |
| Signal hammer | Teo | the funnel (noise), the Morse taps |
| Diving knife | Teo | the ghost net on the porthole; the tin's wax seal |
| Odile's photograph | Odile | cabin 14 and Pomme (a close-up) |
| Hose clamp | the basket | the leak |
| Electric lamp | the basket | the deep (Lamp meter; worn on her chest) |
| Pomme | cabin 14 | sent up to Odile |
| Engine store key | the basket (from Pomme) | the engineer's store |
| Tyre lever (`crowbar`) | the hold's motor car | the grating over the tin |
| Spanner | the engineer's store | the boiler-room hatch |
| Crock of lard | the galley | the seized hatch bolts |
| Ledger page | the purser's office | the safe's riddle |
| Oilskin pouch | the safe | keeping the cylinder dry |
| Sealed cylinder | the air pocket | the ending |
| Morse card | the wireless room | tapping S-T-O-P |
| Silver spoon | the dining saloon | tossed to Bartholomew for the watch |
| Anton's pocket watch (bonus) | Bartholomew's hoard | the epilogue |
| The locket (bonus) | the safe | the epilogue |
| The false log page (bonus) | the bridge | the epilogue |
| Brass button (bonus) | the hawksbill on the funnel | the epilogue |
| Fireman's cap badge (bonus) | the stokehold | the epilogue; Sully's one more line at sunset |

Teo grumbles when her net bag gets heavy (`item_count`).

## Engine features this game shows (the first to use the ones in bold)

**`equip_item`/`unequip_item`** (boots, lamp), **`add_noise`/`set_noise`**, **`noise_above`/`noise_below`** (the
grouper, Sully), **`meter_below`** (Air, Lamp), **`advance_phase`** (morning, noon, afternoon, dusk),
**`checkpoint_is`** (each outside deck in the afternoon), **`widget_solved`** (the safe, the Morse), **`item_count`**
(the net bag), **`object_hidden`**; and `walk_area_variants`, sprite sets swapped with `set_character` (a set's
`walk`), `setting.actions`, a patrol with warnings, grace and hiding, two keypads (the safe, the Morse), a wearable on an
anchor, `object.line` (the shot line, the hose), `move_object` (turtles, the ray, the grouper, the basket), `camera_zoom`
(the telegraph), `view.foreground`, `view.particles` (bubbles, plankton, sunbeams), `sprite.glow` (the lamp only),
comms lines (`style: "comms"`), close-ups, `sequence` beats, bonus points, the journal, passwords, `intro_scenes`.

## The opening (intro_scenes, about 28 s; owner, Dec 19 2026; re-cut in round 8)

Three shots that dissolve into each other like a film (`transition: "dissolve"`), with the platform narrator "David"
(who reads every death card) telling four lines of back story (`intro_narr_01`..`04`, attached by `NARR()`).
`node tools/playthrough/intro.cjs wreck-of-the-marguerite` checks it against the scenes (round 8: 29.1 s with page
overhead; the dissolve to the bow at 8.8 s).

1. Night, 1901 (the reef painting under a dark `shade`, stars twinkling): the liner crosses at speed, every porthole
   lit, runs her bow onto the reef's humps (`LINER_X`, a crunch and a shake) and goes down by the bow in about 3.6 s
   (`SINK_FPS`); the spray where she struck dies with her (the particles' `until`/`fade_out`, `SINK_END`), and the
   shot dissolves half a second later (round 8: it held 6 s of empty sea). *"The Lantern Reef, 1901. The Marguerite
   took it at full speed, at night."*
2. Dissolve down through the water to her bow on the bottom as she lies now, the camera drifting along it for 11 s, a
   turtle going by. *"Thirty-one drowned. The inquiry blamed her engineer, who went down with her."* *"Twenty-one
   years on, she still keeps her secrets from the fish."*
3. Dissolve up to the launch at noon, the camera craning down from the sky to the deck, Teo, Odile and Ida where play
   starts (`landing_sprites()`), then a cut into play. *"Saint Ilse, 1922. Somebody is finally going down to ask her."*

The win card ends on his closing line, under Ida's words (an epilogue part with `narrator: true`, clip `win_narr`):
*"And so the sea gave back the one thing worth salvaging: a good man's name. Not a bad day's work, Ida Varga."*

## Round 8 (Dec 20 2026)

- The climax: she faces Sully from "STOP." on and taps M-A-R-C-H-A-N-D with the hammer raised (her own `hammer_tap`
  set, `ida_hammer_tap.png`: the pose cell mirrored to face right), the taps on the pose's step, booted at the stern.
- Three tenants have a job, stateless (they read flags the room has and set nothing): the bridge crab clacks at the log
  while its page is there, the purser's lobster points its feelers at the ledger (the safe's clue) until its page is
  taken, and the engine room's conger ducks at the padlock's rattle ("whoever kept that key kept it somewhere safer
  than a hook").
- The keepsakes are named before the dive: Odile's answer to "Is there anything of his you'd want?", and the win card
  without any says "5 keepsakes are still down there, waiting for the next dive."
- The octopus is drawn in code (`OCTO_ROWS`, build_tenants.py), the hawksbill graded onto a tortoiseshell ramp and moved
  onto the clear top of the funnel.
- The stokehold is its own room: one masked edit (`edit_stokehold_own`) turned the boiler room's porthole into a
  bulkhead doorway (the way back) and its grating into a coal chute (a Look of its own).


## Round 9 (Dec 20 2026)

- Sully's side is shown, not told: on "He turns his helmet toward the sound" his helmet turns toward her (`sully_turn`:
  the helmet mirrored and its faceplate set six pixels toward her and one up), and on "dot dash dash" he answers with
  his own hammer on the plates (`sully_tap`: lifted, then down, a frame a Morse unit, a tap on each struck frame).
- Ida strikes M-A-R-C-H-A-N-D side-on on the plating, facing it and Sully (`strike_up`, `strike_mid`, `strike_hit`,
  from one Gemini sheet, `ida_strike.png`): each mark the blow held for its length with its tap, the hammer half-way
  between the marks of a letter and raised between letters (`scripts/morse.py`, one table for her, Sully and the
  sound). The rest of the climax follows the strike (the pose's `then`), so a slow machine never runs it under
  Sully's next beat. The round 8 `hammer_tap` set (the kneeling pose mirrored) is gone.
## Music (Dec 20 2026)

The owner's picks from a music casting page, three ElevenLabs Music takes in A minor, each cut into a seamless loop
by `scripts/make_audio.py` (`recorded_loop()`), wired by `MUSIC_AREAS` in the generator:

- **Topside** (the launch, the sunset finale): *salvage folk*, musette accordion, nylon guitar, low clarinet and a
  ship's bell, 72 BPM in three ("that French one ... for the surface boat scene").
- **The passenger decks inside the wreck** (the stair hall, ballroom, cabin 14, dining room, galley, music salon,
  purser's office, wireless room and bridge): *ghost waltz*, a detuned grand piano, glass harmonica and cello, 66 BPM
  in three ("the piano for the piano room"): the rooms where people once danced and dined.
- **Open water and the lowest rooms** (the descent, the bow, promenade, funnel and stern; the hold, engine room,
  boiler room and stokehold): *deep and spacious*, bowed vibraphone, harp, a far-off horn and a heartbeat bass, 60 BPM
  in four ("deeper rooms in that"). The four rooms under the passenger decks are the ones where the air gauge shows
  (`DEEP`), so the heartbeat bass is the pressure she is under; the piano stays upstairs with the ghosts.

The first variant that holds plays: the leak's whistle (the music drops out under it), the folk band at the sunset
finale, the code-made dusk pulse once the rival crew sets the charge (the launch too), then topside, then the
passenger decks; the deep piece is `setting.music`. All at `music_volume` 0.26 (about -35 LUFS as heard, the dusk
pulse -34).

**The opening has music too**: the ghost waltz from its first frame through the sinking (scenes 1 and 2, intro
`music_volume` 0.3, ducked under the narrator), the folk band on the cut to the launch, handed to the room still
playing (the same file as the launch's variant, so it does not restart).

**Loops as measured** (`recorded_loop()` prints them and exits on a click, a hole, or a small-speaker reading more
than 8 dB under the whole; round 14: each plays on, jumps back where two bars sound most alike and plays to the wrap,
so none repeats inside 40 s): salvage_folk 42.5 s, -23.4 LUFS (-26.2 through a 200 Hz high-pass), peak -10.8 dB;
ghost_waltz 40.7 s, -23.4 (-27.0), peak -9.9 dB; deep_water 54.0 s, -23.0 (-26.0), peak -11.4 dB; dusk 50.0 s,
-23.4 (-28.1), peak -6.9 dB. The melodic two at 96 kbps, the deep water and the dusk at 80, so the score costs the
package what it did. Every wrap's
sample step is under the largest inside its piece. No EQ was needed: all three carry their tune above the bass.

## Going down and coming up (owner, Dec 19 2026)

The ladder is a played room change: she walks to it, the picture dips to black with the splash, and she comes down
the painted shot line from above the top of the reef picture (the `rope` set is feet-anchored, so a path point is her
boots), stops on the sand at the line's foot and takes a pace off the line toward the reef. The shot line back up is
the same in reverse: up the line and out of the top, the dip, and she stands on deck beside the ladder.
On the line she sways a little (`bob` on the `rope` set), so the climb reads as climbing, not sliding.

The boiler clamp is played: she reaches out where she stands (her own `reach` set, a `play_pose` step), and the leak
stops and the points land on that step. At the basket line she stands beside the sinker, never on it.

## Engine requests

- An `item_equipped` condition: the boots are equipped and unequipped with `equip_item`/`unequip_item`, but no
  condition reads it, so the game keeps a flag (`afloat`) beside it.
- A wearable's overlay is drawn only on sets with its anchor: the lamp has `chest` points on every set; a single
  picture can't light up, so the lit lamp is a room light in `lighting_variants`, not on her.
- `phases[].starts_when` is in the schema but the engine never reads it: a phase only changes with `advance_phase`.
  The game advances `afternoon` after the key and `dusk` after the cylinder is sealed, explicitly.
- `tools/playthrough/route-check.mjs` has no step for `setting.actions`, so the boots also toggle with a Hand on Ida,
  and the Morse card used on the hull is a second way to open STOP.
- The validator's "sequence beat waits for a voice, but the beat before has no voiced line" warning ignores that the
  engine waits an unvoiced line's reading time; the game accepts 40 of them (`metadata.lint.accept`) so the takes
  slot in when recorded.
- The soft-lock search could not leave a close-up sub-view opened (an item's examine) from inside another close-up:
  every close-up here is a `show_closeup` picture instead.

## Ida's voice on screen (Dec 20 2026)

The owner: "Ida's mouth doesn't move when she talks." She had no talk cue on any sprite set (a waiver said her face
was behind the faceplate), but her face is drawn in the open faceplate whenever she faces us. Now:

- **Standing or walking toward us**: a mouth drawn in code through the faceplate (`scripts/build_talk.py`,
  `advkit.sprites.drawn_mouth_overlay`: three shapes, closed to open, on the `idle` and `walk` sets' down rows).
- **Standing side-on or with her back to us**: `character.talk_facing: "camera"` turns her to face us for her line,
  so the mouth shows.
- **Afloat (always prone, side-on, the grille port, no face)**: the honest cue for a hard-hat diver, exhaust
  bubbles off the back of the helmet that grow with her voice (four shapes, none to three bubbles, on the `float`
  and `swim` sets, never over her own pixels).
- `character.lip_sync: "always"`: her lines are thoughts with no quote marks, and they are all voiced.

## Reactions (Dec 21 2026)

The owner's principle, "what the words say, the screen shows": every character a player can click answers on
screen, not only in words (the reaction audit had 45 of 144 answers with the character's own reaction).

- **The four warned deaths are staged.** Sully at the charge (standing, his crate beside him, `sully_stern`) turns
  his helmet to her on Talk and the hammer, and shoves on the warning grab (`sully_point`'s arm out); the grouper
  snaps with its gills flared red on the poke's warning and on the bite, gulps on Talk and turns away at the roost;
  the stern's moray lunges on a Hand, gapes on Talk and ducks into its hole at the hammer; the hold's scorpionfish
  raises its spines on the warning and before the sting.
- **Round 12: the warnings and blows read as what they are.** The gilt rail's warning tug drops the rail a foot on
  screen (afloat she rises to it first), the funnel's ring is a pale flash with bigger rust flakes (a red edge read
  as damage to her), and her stand spot at the hold's crates is a step right and forward, so the flared fish shows
  beside her helmet. In the boiler room the air above the silver line is warmer and lighter than the water below,
  with bigger drips, and her boots ring on the ledge's iron grating.
- **Sully is a character at the stern**, not scenery: Look, Talk, Hand and the hammer each have Ida's own line
  (batch v7, five takes), and every item gets his turn.
- **Teo and Odile react**: Teo nods on Talk and the photograph and looks round at the cylinder and Pomme; Odile
  nods on Talk, Pomme and the photograph and shakes her head at the watch, locket and cylinder (with Pomme or
  without), their mouths still moving on their lines (a mouth point per reaction frame).
- **The tenants answer every verb and every item**, a different reaction for Hand and for Talk (the hawksbill one
  for an item too), played once with `play_animation` `frames` and back to a loop that is only resting: the
  reaction no longer replays as they idle. The crab raises one claw to Talk, the lobster backs off, the octopus
  inks on a Hand.
- **The reef's fish scatter on a Hand**: the jacks dart off left, the jellyfish drifts up out of the frame; both
  are back next visit (stateless `leave`).

Everything is presentation (no flag reads one), drawn in code from frames the game had (`build_reactions.py`,
`build_tenants.py`); no new picture.

## Round 11 (Dec 22 2026)

Panel round 11 (five reviewers): 9.19, red only for the Director (8.90). Its fixes:

- **Bartholomew before the ring (the owner).** Ringing the funnel before she has met the grouper now strikes it all the
  same (a new take: "Somewhere deep inside the ship, something big turns over in the dark."), and `met_grouper` still
  gates the real ring. The hints point to the ballroom first: inside and at the funnel, until she has met him, "Something
  big lives in the ship. I'd look in the ballroom, forward of the stair hall." (voiced).
- **The ring is struck on screen**: side-on with her own strike sets (the stern's), the bell on the blow with a shake
  and rust shaken off the funnel (`FUNNEL_STRIKE`; the early ring and the second ring too).
- **Stand spots**: the bridge arrival afloat comes in low right of the telegraph, clear of the wheel; the galley's crock
  and the octopus have one spot on foot and one afloat (`walk_to_variants`, a new engine key); the grouper is touched
  by his flank; the hold's crate is used from its right, beside the scorpionfish, not in front of it.
- **The talk box** keeps the side it was first shown on for the whole line (the engine's `stickySide`).
- **The knife on the firing wire** has its own card, read by David ("You saw at the firing wire…"), instead of the
  hand's.
- **Gilt Edge**: "half the ceiling" is shown, plaster and silt pouring out of the gallery's ceiling with the rail.
- **The boiler room**: the dry air above the silver line is warmer and dim, with drips off the overhead; the hold's
  lamp pool is brighter and closer.
- **The credits** say what people did: the agent laid the foundation, people spent many rounds playing it and
  judging, sending back what felt off and choosing the voices and music.
- Not done this round: Boots off greyed outside with Teo's warning, a porthole shortcut, Bartholomew passing the
  stern, Odile's keepsake lines, the dining saloon and music salon graded, the grouper death picture.

## Round 15 (Dec 23 2026)

- **The climax holds the stern**: every line from STOP to "I'm coming up" locks input, so she can't walk off mid-moment.
- **Secrets off the route**: "Read the ship's last papers", "Wanting a crane", "Neighbourly"; none on the winning route
  (`metadata.lint.secrets_off_route`).
- **The boiler payoff on her body** (`build_payoff.py`, drawn in code): she kneels at the tin and runs the knife round
  the wax twice, lifts the lid, holds the cylinder up in its sleeve on "He spoke it here", folds the oilskin flat,
  folds it, ties it and stands with it pressed to her chest; at the air pocket her glove goes up to the faceplate's rim
  on "crack my faceplate" and comes down on "close it again". Each beat sits on a mark in the voiced line.
- **The finale**: Odile's oilskin tied in her lap, then open on "and Teo winds"; the camera in on the launch for the cap.
- **Dusk**: the reef's surface band shaded violet with a low gold, so the climb up the line reads as evening.
- **Small staging**: the crab reached from up beside the wheel's hub afloat; the hose along the sand on the outside
  rooms, rising at her side; the angelfish in the promenade's light shaft; the Morse card's letters whole.

## Round 20 (Dec 24 2026)

- **After the lift, what Sully's lines say plays on him**: Talk has Ida lift her glove toward him (her `grab_high`
  set, standing only) while he lowers his arm and points up the line again; Hand has him thrust it up firmer
  (`sully_point_react`, three frames drawn in code from his point, `build_reactions.py`). The words are unchanged.
- **The empty lashings are drawn**: two rusted eyebolts with the slack rope between them and the cut end hanging
  (`lashings_slack`, `build_overlays.py`), shown once the charge has gone up (`visible_when`, no new state); she
  works them from 60 units left of where she stood, so she no longer stands in Sully, and talks to him from there.
- **The Corbetts' shot line says the charge has gone** (a Look gated on `charge_lifted`, one new take in her voice,
  37 credits).
- **The ship going down sounds like a ship**: the opening's strike is re-taken (the old take swelled two seconds
  before its peak, sang a 216 Hz line and stopped dead): the new one strikes at once, groans and pours away, its
  held 118 Hz groan taken down 7 dB (two generations, 132 credits; `recorded_sfx.json`).
- **Small art**: the raised cylinder's forearm in the suit's three tones and two cells lower; the funnel band's
  faint checker flattened (rows 30-100, columns 0-160); Sully's navy hip strip, which read as a key fringe, in his
  coat's brown; the opening's caption band fades in before its words (shared `IntroCinematic`).

## Round 19 (Dec 24 2026)

- **The stern after the climax answers as it is now**: once `charge_lifted`, the hull's Look no longer says "You
  could play it, if you had something to say", the Morse card at the hull says it has been said and heard, Sully
  pointing up the line answers Look, Talk, Hand and any item (`sully_point` is an object now, not a pass-through
  picture), and the spot where the charge was lashed answers (`charge_lashings`, shown by `visible_when` once the
  charge has gone up: no new state). Eight new lines in Ida's words, recorded in her voice
  (`STERN_AFTER`, batch v13, 248 credits).
- **A click on a thing mid-moment only skips the line** (shared player, `thingClickIsEmpty`): real clicks on the hull
  through the climax were held and the hull's stale Look said after "Teo, I'm coming up." Ways out are still held
  and taken after; the opening still holds a click on a thing and answers it after its lines.
- **The win card fits a short screen** (shared player, `cardFitZoom`): at 1280x720 its picture's top was cut off and
  its buttons sat on its inner border.
- **The finale's cap push-in at 1.15** (`CAP_FOCUS` (576, 325)): a two-line caption box takes the frame's first
  quarter and covered the launch's funnel at 1.35 and still at 1.25; now the tip shows under it with Ida's boots still in frame.
- **Small art**: the log page in her glove a cream sheet with one ruled line (it read as a die), the raised cylinder
  wax-cream in its sleeve and held below the faceplate (it read as a mauve square over it), the crab's claws up two
  cells higher, the funnel's band and the hull under it without their checker, the pale glyph off the moored
  launch's hull; the opening's caption band darker under its words with an outlined narration (scene 2's gold read
  faintly over the bright sand).

## Round 18 (Dec 23 2026)

An independent panel of six: 9.38 (Critic 9.4, Player 9.4, Designer 9.4, Director 9.3, Builder 9.4, the polish lead
9.3). Its fixes (no pictures, no takes):

- **A click on Ida during the climax** was held and answered after it with her own Look ("first visitor"). A click on
  the hero during a locked moment or a scripted walk is now an empty click: it skips the line and is never held (the
  player, every game). The route's `walk_away` clicks her with the real mouse and watches 3 s after the moment for a
  stray line. Her "first visitor" Look is said only in the morning and at noon; after it, her line about the dress.
- **The item tray** left open folds as a locked moment starts and is pinned again after (the player, every game).
- **The finale's push-in** (`CAP_FOCUS` (604, 377), `CAP_ZOOM` 1.35): the caption ends above the launch's funnel,
  Ida's boots are in, and Sully stands clear of the Items tab, about a ninth in from the right edge. He can't go further
  in: the room ends just past him, and the launch can't move left onto the Edison's horn.
- **The cylinder held up**: the raised arm is an upper arm, an elbow and a forearm to the glove round the cylinder, and
  the near glove is gone from her knee (`held_up()` in `build_payoff.py`).
- **The launch at sunset** sits in the sea: a shade band under the gunwale and a lit plank seam on the hull
  (`hull_planks()`), and as she moors (the cap beat) a sea band coloured from the water behind each column, four gold
  glints at the bow and a broken, darker reflection under her (`sea_moored_sunset`, `moored()` in `build_win.py`); the
  win card rebuilt with it.
- **The log page** shows in her glove as she takes it (`log_page_held`, a sprite shown on the deed's frame and hidden
  by the pose's `then`), her line said at that frame, and the floating stand spot moved down so her helmet is clear of
  the log book.
- **The crab**: the glove's tip at the hub's edge (the floating stand spot 18 units left).
- **Polish**: the funnel's top band without its checker (`dedither()` in `build_rooms.py`: 2x2 means over a dither);
  POMME's state is the route's own where its code is shown (`password_from_route`): 14 points, no lamp yet. The tour's `launch-dusk` stop shows the dusk light (the player's lighting canvas now draws its first frame at once).

## Round 17 (Dec 23 2026)

An independent panel of six: 9.34 (Critic 9.4, Player 9.3, Designer 9.4, Director 9.3, Builder 9.3; the polish lead
9.2). Its fixes:

- **A locked moment holds every click** (the engine, every game): mid-climax a click on the water or on Ida answered
  with a line. Floor, water and the hero now only skip the line on screen; an item from the strip only goes in hand;
  examine, hints, the menu's actions and the double-click exit wait; the moment lasts to the end of its last locked
  line. The route's `walk_away` clicks the way out, the empty water and Ida in turn and fails on any answer.
- **The log page** is reached for and held about 0.8 s before it comes away (`GRAB` float: one step, the deed
  `at_frame` 3).
- **The crab**: Talk is said from the Hand spot, facing it (`TALK_AT_SPOT`), so she no longer lies across the pedestal.
- **The launch at sunset**: an uneven waterline of plum, rose and gold glints, warmer at the bow (`waterline()`,
  `bow_warmth()` in `build_sprites.py`), and the sea band drawn over its hull's foot (listed after it; an uneven wave
  edge in `build_win.py`); the win card rebuilt.
- **The cylinder held up**: the raised arm drawn as a shaded forearm from the elbow, and the pose stays raised into
  the oilskin step (no drop back to the open tin).
- **The finale**: the subtitles at the top at sunset (they covered her boots), and the cap push-in's focus moved left
  so Odile stays whole (`CAP_FOCUS`).
- **The win card**: Ida's line is one sentence of her own ("And Teo turns us for Saint Ilse, which is home, if a
  salvage launch has a home."), its own take (batch v12, 35 credits); the island keeps the old line.
- **Polish**: the funnel's open-water corner violet at dusk; the stair hall's angelfish on a short swim inside the
  porthole's glass (`angelfish_port`).

## Round 16 (Dec 23 2026)

An independent panel of six: 9.21 (9.24 on the five reviewers the dashboard counts, without the polish lead). Its fixes:

- **The climax can't be walked away from**: the MARCHAND pose and the lines queued behind Teo's were two short gaps a
  click could walk her off in. The engine now counts a pose begun in a staged moment's beat (until its `then` has run)
  and a locked line waiting its turn as part of the moment; the route's keypad step clicks the way out every 1.5 s from
  STOP to "I'm coming up" (`walk_away` in `make_route.py`, play.cjs) and fails if she leaves.
- **The funnel at dusk** takes the stern's dusk light (`dusk_rays`), no longer noon cyan.
- **The payoff frames**: the breastplate lamp drawn on every frame (`ida_tin`, `ida_press`, `ida_faceplate`: a pose
  object stands in for her and draws no wearables); the faceplate arm shaded with a glove; the cylinder held at her
  knee on "A wax cylinder" and raised to her faceplate on "He spoke it here" (`tin_raised`).
- **The finale**: the cap push-in at 1.5 left of the launch (`CAP_FOCUS`, `CAP_ZOOM` in `finale_spots.py`), Ida
  whole; the launch and Sully lit from the sunset behind them (a warm rim on the edges facing the sun, the blacks
  lifted toward the sky's plum, a waterline with a gold glint: `sunset_lit` in `build_sprites.py`).
- **Passwords on the route's state**: POMME also gives the lard, the lamp (the code shows between the basket's two
  trips) and the flags the route has by then (the clamp is spent), SEALED the Morse card and the stern's flags.
- **Small staging**: the stair hall's angelfish swims across the porthole's bright glass (it read dark on the rail); the crab reached
  from left of the wheel, her body clear of its rim; the log's loose page taken with her glove (`grab_float` afloat,
  `grab_high` booted, `LOG_TAKEN`); the launch's sea bed re-cut from its own take to 40 s (`regrain`).

