# Blackmarsh Supermax: Design

A four-room prison break in the style of a 1990 VGA adventure: about four in-game days in segregation, a neighbour who
talks through the toilet, a guard with debts, a drone in the pines, and a steam tunnel to the river. This file is the
whole design; nothing here lives only somewhere else.

| In this package | What it is |
| --- | --- |
| `adventure.json` | The game. Generated: edit `scripts/parts/` (run by `scripts/build_adventure.py`), never the JSON |
| `walkthrough.md` | The whole escape, step by step and day by day (spoilers), generated from the playthrough route |
| `puzzle-graph.md` | The main puzzle chain as a Mermaid chart: what each step needs, does and gives |
| `FEATURES.md` | A learner's map: each thing you see or hear, its id in `adventure.json`, its schema section and the generator function that writes it |
| `scripts/README.md` | How every file is built, the one-command rebuild (`scripts/make.py`) and the proof commands |
| `audio/CREDITS.md` | Who made each recording |

## Story

Gus Mulvaney, forty, an elevator mechanic, is doing twelve years for a robbery his kid brother Danny pulled at
nineteen; Gus was the one with no record to lose. Danny writes every month to say sorry, and Gus never writes back.
Now Gus starts sixty days in segregation ("the Hole") at Blackmarsh Supermax, a 1911 asylum on the marsh turned prison, in cell
D-14.

Next door, in D-13, is Abel "Preacher" Tate: thirty-one years inside for being quicker than the law when a man hurt
his sister. He spent his first six years in D-14 loosening the mortar round its floor grille, and once stoked the
boiler house as a trusty, so he knows what's under D-Block: the asylum's old steam tunnels, left to the river outfall
beyond the wall, right to a live boiler. His sister's boy, Birdie, flies a drone for his uncle.

Over about four days Gus:
1. bails his toilet bowl and talks to Preacher through the pipe;
2. fishes coded kites under the door and reads them against the Bible (chapter, verse, word);
3. fixes the trusty Shoes's radio for a book of stamps, or trades it to Ruiz the bookie in the chow hall;
4. overhears in the showers that Officer Dunleavy owes Ruiz $300, and pays him off to "take a smoke" in the yard;
5. flashes a mirror at the pines while the yard camera looks at the wall, so Birdie's drone drops a sock of hacksaw
   blades, a penlight and a map onto the cage roof;
6. on the last night puts a dummy in his bunk (soap, wet toilet paper and drain hair), cuts the grille while Preacher
   flushes to cover the noise, survives Sergeant Kroll's torch, and crawls into the tunnel;
7. goes left, opens the boiler-return valve so its roar covers the saw (the cell's lesson: noise needs cover), saws
   the padlock under the roar, pictures (he can't hear it) an old man's arm giving out far above and Kroll's two a.m.
   count finding the dummy
   asleep ("Sleep tight, Mulvaney"), and walks out into the marsh at dawn, where he holds up Preacher's bread king for the
   drone's camera: the white side won.

"Sleep tight, Mulvaney" is a motif: Kroll says it at the door on the first lights out, to the dummy under his torch
the night of the cut, and once more as the padlock drops, in Gus's head: under the valve's roar he can't hear a thing
from a hundred feet up, but he knows what the torch is finding right about now ("Sleep tight yourself, Sergeant."). Birdie is foreshadowed too: on the first yard visit, about 20 s in, a drone crosses far over the pines
(`yard_drone`, the marsh ending's sheet run by `move_object`), and Preacher in the next cage: "Hear that, son?
Patient boy." Asked "What's the plan?" through the pipe, Preacher always points at the next real step, Dunleavy's
debt included (what he's short of, what pays it, where to put it: the door window, on a yard morning). Asked what
he's in for, he answers, then asks back, and Gus tells him about Danny: two men doing time for family ("Same
sentence, son. Just a different judge."), so Danny's letter pays off something said aloud.

## Characters

| Character | Who | Their moment |
| --- | --- | --- |
| Gus Mulvaney | The hero. Wry, tired, decent | The letter to Danny he can't finish; "find my brother and tell him we're even" |
| Preacher (Abel Tate) | The man next door, through the pipe and in the next yard cage | Why he helps; the white king carried out |
| Shoes (Darnell Pruitt) | The trusty with the food cart | His radio, and his reaction if it goes to Ruiz; a goodbye butter pat |
| Officer Dunleavy | Tired, in debt to Ruiz | The bribe, and Kroll's jab in the showers afterwards |
| Sergeant Kroll | The night shift | His torch on the dummy, the night of the cut |
| Ruiz | The bookie in the chow hall | Dunleavy's marker, for a radio that plays |
| Tank | The biggest man in the chow hall | His cornbread, and a word about Preacher: brought up in the goodbye once Gus has been to the chow hall ("Tank, in the chow hall. Big man. Says you looked after him."), and on the win card |

## Rooms

| View | Role |
| --- | --- |
| `cell` | Cell D-14 by day (with `cell_night`, about 75% of play). Morning: the tray and Shoes at the slot, then out to the yard or the showers. Evening after |
| `cell_night` | The same cell after lights out: Preacher's cover, the dummy, the cut, the way in |
| `yard` | A rooftop cage, on yard days (day 1 and every other day). The camera sweeps on a `cycles` loop (8 s at the wall, 6 s watching) |
| `showers` | A shower stall, on shower days: the debt overheard, the soap, the drain hair, the loose mirror |
| `chow_hall` | Three evenings once the step-down request is approved (the same evening if it was written that morning). The first is not optional: Dunleavy comes for him (`forced_chow()`, the `chow_call` event) and warns him on the way that Tank gets whatever he wants off a new man's tray, the one free seat is across from Tank, and Tank opens with the cornbread question (the right answer: who Ruiz is and what his marker is worth to a guard; the wrong one: Tank stands, and the Food Fight death, with no near miss since Dec 19 2026 (the owner: not a kids' game)). The other two are a knock: Ruiz (a second way to pay Dunleavy) and kitchen steel the metal detector catches |
| `chase_dark`, `chase` | The pipe chase behind the cell: pitch black until the penlight; left to the river, right to the boiler; a valve wheel whose roar covers the saw on the padlock |

Time is two flags: `time` (morning, evening, night) and `sched` (yard or showers, alternating from yard on day 1). The
bunk moves time on, so every room comes round again and nothing can be missed for good. The chow hall is a second route
(the marker) and a source of trouble, never the only way. Showers aren't optional: on a shower morning, knocking or heading for the bunk brings Kroll
to the door (`forced_shower()`), staged so it reads as his doing: the slot bangs, his face fills the window with "Shower,
Mulvaney. Hands through the slot.", the door clunks and Gus walks to it, and the picture fades while Kroll marches him
off. The first step-down evening is staged the same way (`forced_chow()`, owner, Dec 15 2026: players who never
knocked never met Ruiz, so the debt and the marker made no sense): the slot bangs, Dunleavy's face fills the window
("That's not a question, first night."), and he walks Gus down. Every path reaches it (owner, Dec 17 2026: "it's
letting me just not go to chow"): a request written in the morning is approved by that evening (the slip comes with
Dunleavy), one written later at the next wake; that morning the bunk offers only "Sleep till chow", which wakes him for
it; on that evening the bunk, the blanket and the door are the forced walk itself (`chow_now()`), so nothing can end the
evening first. The yard and the second and third chow evenings are the player's choice (Dunleavy asks, and "Not today"
is an answer). The neighbour's cough comes once, on his first walk back into the cell, never over Shoes at the slot.

Context for the plan's makings (Dec 15 2026): Preacher's answer, once read, is followed by Gus working out the night
he will need ("Kroll's light finds every bunk on the count, so somebody had better be asleep in mine. Hair, soap, a roll
of paper: a head"), which is what opens the shower block's makings; and a player who has overheard the debt but never
been to chow hears from Shoes who Ruiz is (his chow-hall line, voiced).

## The puzzle chain

`puzzle-graph.md` draws it. In words, with the items each step makes:

| Step | Needs | Gives |
| --- | --- | --- |
| Bail the bowl | the styrofoam cup from the breakfast tray | a phone to Preacher |
| A fishing line | blanket thread + a bread pawn from the chess set | the kite from Preacher |
| Read the kite | the Bible | the plan: write what you need |
| Read the reply | the Bible again: pick the book (no book is named; a preacher starts at Genesis), Look at the verse, count to the seventh word | light with light: a mirror on a yard day |
| Write the order | Shoes's pencil, the request form | the order kite, sent on the line (with the spork bent on a bunk edge as a hook) |
| Fix the radio | Shoes's dead radio + toothpaste (clean the contacts) + butter foil (the snapped tab) | the stamps from Shoes, or Dunleavy's marker from Ruiz |
| Learn the debt | a shower day: listen at the bars | why Dunleavy can be bought |
| The bribe | stamps or the marker, through the door on a yard morning | Dunleavy turns his back in the yard |
| The mirror | the loose shower mirror, unscrewed with the bent spork | the signal |
| The drop | the mirror at the pines while the camera faces the wall | the sock on the roof |
| The sock | the hook line through the roof mesh | two hacksaw blades, a penlight, the map |
| The dummy | wet toilet paper + soap, then drain hair | a head for the bunk |
| The cut | a blade wrapped in a strip of sheet, Preacher's flushing as cover, the dummy in the bunk | the grille off |
| The tunnel | the penlight, the map (left), the valve wheel opened for cover, the wrapped blade on the padlock | the marsh at dawn |

## Items, deaths, score

34 items and 7 real combinations: thread + pawn, line + bent spork, radio + toothpaste, cleaned radio + foil, wet paper +
soap, blank head + hair, blades + sheet strip (four more pairings only answer with a line, such as toilet paper + soap:
"wet it first").

11 deaths, each warned first and each undone with Undo: Bed Check (on your feet when Kroll's night light comes round), Count Off (an empty bunk at
the 2 a.m. count), Beep Beep (kitchen steel through the detector), Extended Stay (telling Kroll what you think of him, the second time: the first, Gus thinks better of it),
Food Fight (Tank's cornbread), Lights Out, Permanently (a spork near the live light), Lights, Camera, Lockdown (flashing
the mirror while the camera watches), Ring of Steel (sawing with nobody covering the noise), Shakedown (the shower
mirror down your jumpsuit the morning after it goes missing), Steam Bath (the right-hand tunnel), Echo Chamber (sawing the padlock with no racket to cover it). The win is "Free".

Score: 34 points for the main steps and a few extra kindnesses. The shortest honest route scores 31: giving Shoes's radio
to Ruiz instead of back to Shoes costs the stamps' three points, and Gus says so before he hands it over. The win card
is about people, not points: Preacher is "Abel Tate" there if Gus thanked him by name, Danny's letter if it went, Tank
if Gus passed his thanks on, and Shoes either playing his saxophone through the night shift or pushing his cart in
silence ("I still owe that man a band").

People answer what is held up to them: the likely items have their own lines (the kite and the reply on Preacher, the
stamps on Ruiz, the radio on Tank and Preacher, the king on Preacher), and every person has an object `fallbacks.use_item`
line in his own voice for the rest (`PEOPLE_FALLBACKS`). The radio offered to Ruiz by hand asks first, as the talk does.
If the first morning's yard call comes before the tray is taken, Shoes leaves the cup, spork and foil ("Keep 'em,
D-14. Nobody counts plastic."), so the first puzzle is never a day away. The call never cuts into Preacher's first
pipe conversation: it waits until 20 s after its last line (`on_the_pipe`, always false in the proof, which runs
delays at once).

The book codes are counted, not guessed (round 11): each offers every word of its verse well past the answer (Psalms to "snare", Genesis to "was", the repeats
labelled "(again)", round 12: the list never ends on the answer), a wrong count is free, and the reply's count prompt quotes Genesis 1:3 itself. The pencil on the request form brings its menu back
after each thing written (the order, the step-down request, the letter) with "Nothing more." to end it. Preacher is
felt to the end: Kroll names his old cell on the first shower walk, the lit tunnel carries his tiring flushing, and
the valve's roar swallows it; at the gate Gus only pictures his arm giving out (round 12: he can't hear it). The "thirty-one years" refrain is kept for his name and the win; elsewhere, "a lifetime".

## Look and sound

Real 1990 VGA pixel art: every room is 480x270 game pixels, read on the Gemini picture's own pixel grid (never
averaged), drawn 4x at 1920x1080. Gus and every sprite are read on their sheets' own grids and drawn at `scale: 2.0`. The owner made the pictures in Gemini from a 39-step runbook;
the scripts key, align, pixelate and place them (`scripts/README.md`).

Gus's second drawing (Dec 22 2026, the owner: "20% bigger", so he fits the rooms beside Shoes, Tank and the guards): drawn
146 game pixels (was 119) and, since Dec 23 2026 (the owner approved the size), read down to stand 126 beside the cast,
under Tank's 139 and Kroll's 133 (`gus_v2.HEIGHT`). The size change is done; none is planned. Every sheet of his redrawn in Gemini on his first drawing's model with the cell count
kept and read one cell a game pixel (`scripts/gus_v2.py`): idle, walk, the kneel, slot, mirror, hook, crawl, caught,
take and the marsh's king; the bunk's six in-between poses (lie, elbow, swing, sit, push, rise) as edits of the cell
painting itself, each made on the one before so getting up reads lie → standing in one motion; the grille's saw as an
edit of the cell (the bare wrapped blade, the item as it is). His eyes are drawn in code on the game grid: whites and
pupils, blinks at uneven gaps (one double), a glance each way, the lids shut while he sleeps. The owner's first drawing
stays in `sprites/raw/source/v1/` to compare or restore.

At 146 he stood over the whole cast (the owner, Dec 23 2026: "Gus is way too big now … the other characters like
tank/etc are smaller than him"), so every sheet is read at a coarser step, 146/126 cells a game pixel (`gus_v2.SHRINK`;
the bunk and grille cuts through `gus_v2.coarser`), nothing averaged: he stands 126, Tank (139 standing) a head taller
and broader, Kroll (133) a little taller, Dunleavy (125) his height, Preacher and the CO (105) shorter.

Reactions (Dec 22 2026): every person answers on screen as well as in words, on his own frames (`parts/reactions.py`:
a glare, a laugh, a look up over the glasses, a ladle raised, a hand to a beard, a phone checked), his catch-all lines
included, and Ruiz looks up from his ledger for every line of his (`SPOKEN`); the deaths end on Gus caught (hands up,
cuffed) or down (`build_caught.py`). Every pickup is taken on screen (the pickup audit, Dec 22 2026): he stands where his
hand reaches the thing, measured from his take sheets (`build_take.py`: a hand up to the shelf, the sink or the soap
dish from behind; a hand out side-on to the blanket's thread, the dummy, the spoon), and the item comes as the hand
closes; the spoon lies further along the table, at the floor's end (`metadata.lint.pickups` on).

Deeds on screen (round 24, Dec 22 2026, the independent panel): every deed his words tell is shown on him, from his own
frames drawn in code (`build_deeds.py`, no new pictures): the breakfast tray and the dummy's tuck and the sheet strip
side-on, the paper soaked at the sink and the shower mirror unscrewed from behind, the hair crouched at the drain, the
grille lifted, the mirror stashed behind the bowl and fished out kneeling, the knocks on the door and the wall, the
valve's chain hauled hand over hand and the padlock sawn with his back to us, the lock off as the last stroke lands
(`metadata.lint.told_deed` and `told_pickups` on). The deaths show their people: he walks into the detector's arch and
the CO comes round from his post, he is at Tank's end of the table when Tank stands, and Kroll's torch finds him through
the window before the cuffs. The cockroach is drawn twice the size, the rat half again, and the king goes up on "hold it
up" (a mark in the take, `audio/voice/marks.json`).

Sound (round 24): every effect but the chimes and the radio's sax, Gus's footsteps on concrete, tile and brick, and the
cell's and chow hall's room sound are ElevenLabs sound generations, one take each (906 credits, the owner's go;
`audio/CREDITS.md`). Since the sound pass (Dec 27 2026, 904 credits) the rest is recorded too: the showers', tunnel's,
yard's, night's and marsh's beds, drips, the chimes, the radio's sax, the spork and the opening's rain and bus; only the
tubes' 120 Hz hum is made in code. The music: the cell's theme (by day, and the game's theme) and the marsh's dawn cue are recorded (ElevenLabs Music, Dec 23 2026: a minor-key blues on harmonica and tenor sax at 72 BPM, cut to a 40 s loop; the dawn's sax over organ and strings turning to A major); since Dec 24 2026 the rest are recorded too, in the theme's band and key, in four pieces: the cell at night (hushed, 72 BPM), the yard and showers (a dobro blues, 84 BPM), the chow hall (a boogie shuffle with sax honks, 92 BPM) and the pipe chase (a bass ostinato and muted tom, 100 BPM); since Dec 27 2026 the win jingle is a recorded sting too.

Looking: 22 small details carry a `look_range` (the `LOOK_RANGE` table in `scripts/parts/setting.py`, 100-220 units, no
default), so a Look on the Bible's verse, the shelf's things, the door's glass and slot, the soap or the valve's stencil
from across the room walks Gus up to it first. Only the two windows zoom (the slit window and the door's wired glass:
a close-up on every Look, Shoes at the glass in the morning excepted). Long looks (the door, the slit window, the
grille, the yard camera, the chase gate) play in full once, then a short line that keeps the clue.

Pictures still needed, from the review panel (steps with prompts and every reference picture inline in the doc at
https://claude.ai/artifact/43tV129GLFTVWupb7QnzpN, under "Pictures still needed"; the true-size references are in
`art_refs/`, made by `scripts/make_art_refs.py`):

- **P1. The ending:** done. The owner's marsh at dawn is the last room (`marsh`) and the win card's picture.
- **P2. Gus at the end:** crawling out, standing up, holding the bread king up for the drone (5 frames).
- **P3. Caught:** one death-screen picture, Kroll's flashlight on Gus in the night cell, for every capture death.
- **P4. The showers:** Dunleavy and Kroll seen from behind, talking money behind the bars (replaces `shower_dunleavy` and `shower_kroll`, today Dunleavy's yard sheet and Kroll's own idle sheet, `sprites/raw/shower_kroll_raw.webp`).
- **P5. The yard gate:** Dunleavy facing Gus and watching before the bribe, back turned and smoking after.
- **P6. The drone in flight:** tilted in, hovering, climbing away, with and without the sock (rebuilds `drone_flyin`).

Every room has a bed of room sound, each built from ElevenLabs sound-effect takes (`scripts/recorded_sources.json`, raw
takes in `audio/source/sfx/`) by `scripts/make_audio.py`: re-cut so nothing comes round, each bed's one event (a cough,
a gust, a bird, a slam) heard once a loop, the layers levelled against each other. Every effect is a take too, among
them the six o'clock count siren far across the water as the game ends (`siren_distant`), a hand on the yard's
chain-link (`fence_rattle`) and a tray on a steel table (`tray_clank`). Only the cell's and chow hall's tube hum is made
in code. The music is recorded (see Sound above), the win jingle included.

Voices (Eleven v4, cues in `scripts/voice_cues.json`; batches 4 and 5 are longer takes cut at their word timings by
`tools/advkit/voice.py`): Gus is "Jerry B.", Preacher speaks up the pipe with a pipe treatment, and Shoes, Dunleavy,
Kroll, Ruiz, Tank, the CO and the death cards' narrator each have their own voice (`audio/CREDITS.md`). The About
panel's count comes from the report (`voicekit.coverage_total`), so it can't drift; `python3 tools/advkit/voice.py
--report adventures/blackmarsh/adventure.json` lists what is still silent: the hints and nudges, a few item-combination
misses, the win card's epilogue parts and the choices that are menu labels.

The opening (owner, Dec 2026): the music and the cell's bed play alone on black for 2.8 s (`WAKE_HOLD`, the wake's
`hold_seconds`; the engine shows no HUD, items, tips or subtitles and takes no clicks while it lasts), then the cell
fades up over 4 s as Gus's first line starts. He gets off the bunk, walks toward the tray and turns to face us. Gus talks on
screen (owner, Dec 21 2026, reversing the Dec 8 call that kept his mouth still): he turns to the camera for every line of
his (`talk_facing: "camera"`) and a mouth drawn by code opens with his voice, his asides to us included
(`lip_sync: "always"`; `scripts/build_gus_talk.py`), standing, walking, lying on the bunk, sitting on its edge, kneeling
at the pipe and bent at the slot. The marsh is the one exception, on the owner's word (Dec 24 2026: "have him crawling out of the pipe in an animation and then face away with the dialog and hold up the king stuff"): he crawls out of the outfall pipe (`gus_emerge`), walks down the bank and wades in (`gus_marsh_walk`, `gus_wade_in`), and says his closing lines with his back to us, looking out at the drone, the king raised in a closed fist against the sky on "hold it up" (`gus_king`, frames on `king_up`/`king_high`); the win card follows about a second after his last word.

Dialogue is only what people say (owner, Dec 2026): every line Dunleavy, Kroll, Shoes, Preacher, Ruiz, Tank or the CO
speaks holds only their words, with `speaker` set and their portrait (Kroll, Dunleavy, Shoes, Preacher). What the
narration around it used to tell is a sound (keys and steps going off, `kroll_round`; the slot; `cuffs`, `lighter`,
`paper_tear` and Shoes's radio, `radio_sax`, all recorded), or a separate short Gus line where it was
a clue ("Kroll doesn't take stamps. Kroll takes names.", "He'll come for me when I knock.", "That snapped tab, then.").
Exchanges are two lines (Gus's own, `speaker: "Gus"`, then theirs). The voiced ones were rebuilt from the speakers'
own takes (`voice_cues.json` parts; four Gus takes trimmed with `start`/`end`), so nothing new was recorded except one
line still waiting: Gus's whisper to Dunleavy, "Twenty stamps, a down payment...", recorded as one take with its
narration (cue `c_cell_door_19`, take `c_cell_door_19_v2`, 90 characters). Gus's first-person quips, reported speech
in his voice and the decoded kites stay as they are.

## Proof

- `node tools/validate-adventure.mjs adventures/blackmarsh/adventure.json --showcase`: 0 errors. Its warnings are accepted
  by class and count in `metadata.lint.accept` (the seated legs under the chow tables, warm in the redrawn hall's cool
  light, and five voiced British spellings waiting for the next voice batch). The CO is a voice past the detector (`metadata.lint.no_portrait`).
- The whole game is too big for one soft-lock search, so it is proven in milestones from the `setting.dev_skip`
  shortcuts, in one command: `python3 scripts/make.py prove` (`softlock-search.mjs --milestones`). Each segment runs
  from one shortcut to the state of the next, the last one to the win. The latest table is in `scripts/README.md` →
  "Proving it can be finished". All six segments are exhaustive with 0 soft-locked (Dec 11 2026: 5.90 M, 5.91 M,
  6.03 M, 2.73 M, 219 k and 84 k states, 20.9 M in all, about 3.4 hours under an 8 M cap per segment, a 6 GB heap,
  `--jobs 2`): the game is proved finishable from every state the player can reach. Before Preacher's answer the shower block's makings stay put
  (the soap, the hair and the mirror: "no use for one. Yet."), which keeps those segments smaller and the plan clearer.
- The playthrough (`python3 scripts/make.py play`) plays the whole route from the first line to the win through the
  real game with no route errors, waiting through every line the player must hear.

## Status

All the art is in. On Dec 19 2026 the agent redrew the marsh ending at the rooms' pixel size and the chow hall,
the yard, the cell (day and night) and the showers in the house style (Follow the Water's detail, on their old layouts), gave Tank his own sheet (legs that match
his body, a taller bust, his portrait), sat the shelf's paper on the shelf, and put the first pickups on screen (the
cup's glint, the white pawn, the blanket's loose thread). The script has had a three-lens audit (story, every line, text against
logic) and sixteen rounds of the review panel (seven personas since round 12) (results in `reviews/blackmarsh/`, live on the Adventure Progress
dashboard). Open, all with the owner: a recorded theme and
dawn cue, the next voice batch (the silent route lines and catch-alls). Gus's size is settled (126 game px, Dec 23 2026; see Look and sound). Agent, next: re-run the six-segment proof before release (`make.py prove`; stale since the rounds 25-29 changes). `setting.dev_skip` holds the milestones: the proof and the passwords
start there, so it stays; `pack-adventure.mjs` leaves the buttons out of the package and copies each password's state in.

The art and sound runbook, with every Gemini prompt that made these pictures, is kept as a doc for the owner:
https://claude.ai/artifact/43tV129GLFTVWupb7QnzpN (history; this package doesn't need it).

## Round 26 (Dec 23 2026): the independent panel's round 25

Shown, not told: Gus walks to Tank's table and slides the tray over (his reach set) before "I slide it over"; his lines
come after the pose, turned to us (the toothpaste, the shower mirror), and he turns to us in the marsh; Kroll is seen in
Ring of Steel and Count Off (the camera pushes in on the window, his torch walks onto Gus or the bunk), Tank swings
before Food Fight's card; the Lights Out warning reaches, the Steam Bath warning steps in and backs out, the ball is
dribbled. "On the bus" is said over the bus. The abel secret is its own goodbye, "Thank you, Abel." (the name he gave at
the first knock), off the route. Ten route lines, the sock's payoff and the new goodbye are voiced (batch 7).

## Round 27 (Dec 24 2026): the independent panel's round 26

The blows land and the faces read: Tank comes along his table with his fist cocked and the punch meets Gus's head
(`chow_tank_swing`, `chow_tank_punch`: his own arm and fist from his standing frame); at night Kroll's face fills the food
slot, cap, mirrored lenses and moustache (`kroll_slot_night`), not the window's sliver. The cornbread is answered from
the end of Tank's table with a tray sliding down it to Tank, who nods. The Lights Out warning is a reach up on his toes
under the cage; the flat ball squashes under his hands (it never leaves the floor) and he steps back beside it. The first meal's walk is one locked
moment straight to Tank's question (the stools line is cut, the radio's sax plays under Dunleavy's walk on that
evening). "Thank you, Abel." gets Preacher's own moved answer. Food Fight and Extended Stay say no word three times
(re-recorded by David). The marsh and yard beds no longer come round. After a code, the exit hints know the rooms the
code's milestone has seen (`seen_views`).

## Round 28 (Dec 24 2026): the independent panel's round 27

Gus's mouth moves on every line said in a pose (mouths drawn by code for the take, the reach, the chin scratch, the
crouch at the drain and the kneeling reach; lines over a pose with his back to us come after it, turned to us). The
cornbread's tray is a real 30x9 tray starting under his hand. The flat ball squashes in place, no lift. Kroll at the
night slot is graded to the torch with his cap brim, and a pixel-art push-in of 2x or more is drawn at a whole number.
The Lights Out warning stands under the cage with a longer arm. The first meal's locked lines were cut at word gaps in
their own takes (about 10 s shorter). Early clicks during the opening are held, then played; the moth is off the fan.

## Round 29 (Dec 24 2026): the independent panel's round 28

The first meal is no longer one locked stretch: Dunleavy's "You coming or not?" is a question the player answers
(Gus's own "Coming." or "Not yet.", the second earning "That's not a question, first night"), and his tip about Tank is
said in the hall over Gus's walk in toward the man it names. Kroll's slot face is read at twice the density (36x38,
brim, lenses and moustache each their own pixels), graded deeper into the night with his torch warm from below, and the
push-in is 3x, so the camera's clamp leaves the slot near the middle of the frame. The Lights Out death is staged as the
warning is: the walk under the cage, the reach, the flash as the hand gets there. In the near miss he presses into the
bowl's shadow in his low crouch, darker than the room, while the torch crosses the floor and the bunk over the line.
Tank has his stack of cornbread, and the slid tray stays in front of him until Gus walks back. In the marsh the drone's
loop ends low over him, under the tower's painted searchlight, and its own light comes down onto him and the king.

## Round 30 (Dec 24 2026): the independent panel's round 29

No menu opens over a caption any more: a conversation's menu waits for whatever line is being said, whoever says it
(the player's own rule, every game), and the two questions in the first meal come 0.7 s after the line before them.
The first meal's two halves are shorter: the walk line is "Cuffs through the slot, two buzzing doors, and then: the
chow hall." (4.8 s, was 8.0) and the slip loses its cell number (9.95 s, was 11.0), both cut at the takes' own pauses.
At Lights Out he stands at the floor's back edge under the cage with the spork in his fist; the warning stops on his
toes, short of the cage ("before I even touch it"), and the death hops the last few inches so the spork goes into the
fitting as the flash fires. In the marsh the drone's light stands behind him, warm, thinning out into the water; the win
card draws it the same way, with the drone and Gus graded as the game grades them. In the near miss he crouches at the
night room's colours dropped only to the painted shadow's value, in that shadow right of the bowl, turned toward it, so
his grey hair still reads. As Tank chews, the slid tray is bare. Kroll's face at the slot is drawn by hand on the
game's own grid, so at the 3x push its pixels are the door's.
