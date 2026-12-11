# Overnight report, 3 December 2026

The review panel ran on the three showcase adventures and the fixes after each round are in. The Harvest had rounds 2 and 3 (the opening and the first floor). Tilly and Blackmarsh each had round 3. The scores below are from the latest round. They were all given before that round's fixes, so the next round should score higher.

- 🔴 **The Harvest** (round 3): Critic **7.6** (ready). Veteran 7.9 (ready), Casual 7.8 (ready), Builder 7.0 (**not ready**), Art and Sound 7.6 (ready).
- 🟡 **Tilly and the Attic Door** (round 3): Critic **7.6** (ready). Veteran 7.9 (ready), Casual 8.1 (ready), Builder 8.1 (ready), Art and Sound 7.8 (**not ready**).
- 🔴 **Blackmarsh** (round 3): Critic **7.4** (ready). Veteran 7.6 (ready), Casual 7.4 (ready), Builder 7.6 (**not ready**), Art and Sound 7.1 (**not ready**).

Green needs all five to say ready and the Critic to give 8 or more. None is green yet.

- **The Harvest** is red because of agent work: the Builder wants a generator for the first floor and the Act 2-5 drafts out of the shipping file.
- **Tilly** is yellow because she is waiting on you: the pictures and voices below.
- **Blackmarsh** is red because of agent work (the proof, the generator) plus your ending picture.

The reviews are saved in `reviews/<id>/latest.json`, and the dashboard is up to date: https://claude.ai/artifact/FcnzYmZbEUNZL5xKTbiyAR

**What I need from you:** 8 pictures, 9 voice batches and 6 choices. They are all in "What the owner needs to do" below.

---

## What got fixed tonight

### The Harvest (rounds 2 and 3)

- **A fair alarm escape.** Going through a guarded side door now warns you first; only a second try kills you. If you helped the Keth-Vari, it calls you back to its cage.
- **Clearer clues.** The probe is described as a cutting tool. The Security console's map is split in two (the deck, then the shaft's "shopping list"). The corridor hints are now a chain that follows your progress, and the Stasis Hold hints nudge before they answer.
- **The Curator.** The pilot now names it himself, inside the sighting cutscene. It stands on the ledge floor at the right size and tint. It stays in the wide shot, then walks off. The camera pushes are softer (1.6x), so the painting no longer smears.
- **The Keth-Vari.** It says goodbye after the override, in two versions: kept your promise, or didn't. Its second dialogue offers the questions you never asked.
- **The spacewalk.** Clicking empty stars now gets an answer (five new lines). Clicking the pilot gets his own lines.
- **Writing fixes.** First-person slips fixed, 17 new item-on-thing replies, and the countdown tag "ticks" as the story moves on. Lines no longer contradict the paintings: the drawers, the jars, the open shaft, the tag in the queue.
- **Sound.**
  - The lab bed is a 1.9 MB loop (it was 9.6 MB and too loud).
  - New beds for the Stasis Hold, the morgue (it was silent) and the archive.
  - The corridor and shaft bed is a 0.5 MB MP3 instead of a 7.8 MB WAV.
  - The footsteps, score and death sting are levelled.
- **Honest metadata.** `design.md` now describes the game as built, with a one-screen map of Act 1.
- **Engine, for every adventure:**
  - At most two subtitle lines in full screen, and the band moves to the top when someone stands under it.
  - The selected item ("Using X") shows at the top centre.
  - The verb label no longer covers Skip intro.
  - The Items tab sits higher.
  - Subtitles show over close-ups.
  - Views can have their own fallback lines (`view.fallbacks`), and a hidden sprite can fade out (`sprite.fade_out`).
  - `dev_skip` is left out of packages.
- **Proof.** Two first-floor legs are proven exhaustively with no soft-locks: across the gap to the override (3.3 M states), and the override to the shaft. The browser suites pass, except one check in `features.cjs` and six in `vents.cjs`, which are all in the maze and were failing before tonight's changes.

### Tilly (round 3)

- **A hint ladder.** Each ? press nudges first and gives the answer on the next press. The crack is pointed out first, and the close-up's hints work the same way.
- **Subtitles.** They are 1.3x bigger. During fishing and the raisin they sit at the top, so the crack stays visible.
- **The Items tab** glows on her first pickup, and the item tip says where the items are.
- **"Break's over" is gone** from the armchair line (the clip was trimmed; the old take is kept in `audio/voice/source/break_backup/`).
- **Smaller fixes.** New paw-pat and stair-creak sounds, and a tidier chest-lift sheet. The drawing item and close-up were recut. `design.md` is rewritten as built, and the scripts' README matches. A magenta mask for the lid repaint (`backgrounds/edit_masks/chest_closeup_drawing_masked.png`) is ready for your edit.

### Blackmarsh (round 3)

- **The cell door reads as the way out.**
  - Its Look line says when it opens.
  - On the first yard morning Dunleavy comes to the window and says "Knock if you want your hour of sky."
  - The status chip says "knock to go out".
  - Hovering a way out names the room it leads to (new engine setting `exit_hints`).
- **Every new item flashes on the Items tab** (`item_tab_pulse: "every"`).
- **A staged ending.** Gus walks through the gate into the arch, dawn light fills the passage, and only then do the closing lines play. The win card no longer covers the subtitles.
- **Preacher** now stands behind the next cage's fence (the painted chain-link is drawn over him), clear of the frame edge. He has a real goodbye dialogue ("Abel. Name's Abel.").
- **More drama.**
  - Kroll's torch comes round between the two saw nights.
  - Tank gives a warning before the fight death.
  - Shoes slips Gus extra butter as a goodbye.
  - The kite and its reply are pinned in the journal.
- **Lines that match the art:** Dunleavy no longer "turns his back", since the sprite faces us.
- **Honest proof numbers** in `design.md`. Two milestones are exhaustive with no soft-locks. The first two now stop at their state cap, still with no soft-locks found.
- **Engine:** a conversation's later lines are dropped if you leave the room (`delay_then.chain`).
- `FEATURES.md` added: a learner's map of the game.

---

## What the owner needs to do

### Pictures (8)

For each picture, attach the files in the order shown, paste the prompt and drop the result in the chat.

#### 1. The Harvest: the open corridor vent (Nano Banana edit)

Attach in this order:

1. ![Corridor with the vent masked](../scenarios/the-harvest/backgrounds/edit_masks/act1_containment_corridor_vent_masked.png)
2. ![Corridor painting](../scenarios/the-harvest/backgrounds/act1_containment_corridor.webp)

```
Edit the first picture. Repaint ONLY the solid magenta area; keep every other pixel exactly as it is. In the magenta area, paint the floor hatch standing OPEN: the square grate lifted off and lying askew on the grating to its left, with a soft dark contact shadow under it, and where it was, a dark square shaft dropping straight down, with a thick riveted metal lip in the same worn bronze-and-green metal as the floor plates. Same low camera angle and perspective as the floor: the far edge narrower, the near lip thicker. Two or three ribbed rungs on the far inner wall fade into a deep red emergency glow rising from far below, which tints the lip and the grating just around it. The opening must look big enough for a man to climb down. 2D gouache, 1990s Sierra King's Quest V/VI style, visible brushstrokes, matching the painting's palette and lighting exactly. No people, no creatures, no text, no labels, no numbers, no UI, no magenta left anywhere.
```

**Then:** save the result as `backgrounds/edit_raw/act1_containment_corridor_vent_open.webp` and drop it in the chat. The agent merges only the masked area (`merge_bg_edit.py`), rebuilds `sprites/vent_cover_open.png` and checks the alarm state.

#### 2. The Harvest: alien glyphs on the lab screens (Nano Banana edit)

Attach:

1. ![Processing Lab with text masked](../scenarios/the-harvest/backgrounds/edit_masks/act1_processing_lab_text_masked.png)

```
Edit this picture. Repaint ONLY the solid magenta patches and keep every other pixel exactly as it is. Each magenta patch sits on a glowing green alien laboratory screen: continue that screen inside each patch in the same glowing green on dark glass, with thin alien diagrams (anatomical line drawings, concentric rings, small dotted graphs) and rows of small curling alien glyphs, matching the strokes already on the screens. The glyphs must be clearly NOT Latin letters and NOT numbers. Same painterly 1990s Sierra adventure-game style, same light, glow and brushwork as the rest of the room. No English letters, no numbers, no readable text, no labels, no UI.
```

**Then:** drop it in the chat. The agent merges only the patches into `backgrounds/act1_processing_lab.webp` and checks the room.

#### 3. Tilly: the empty lid lining (Nano Banana edit)

Attach in this order:

1. ![Chest close-up with the drawing masked](../scenarios/tilly-and-the-attic-door/backgrounds/edit_masks/chest_closeup_drawing_masked.png)
2. ![Chest close-up painting](../scenarios/tilly-and-the-attic-door/backgrounds/chest_closeup.webp)

```
Edit the second picture (the open toy chest). The first picture is the same painting with one area filled solid magenta: repaint ONLY the magenta area and keep every other pixel identical: the teddy bear, the striped sailboat, the sock, the marbles, the alphabet blocks, the knitted scarf, the lantern, the chest's blue sides, hinges and latch, the lighting and the gouache brushwork. In the magenta area there is no paper drawing and no pins any more: continue the inside of the lid exactly as it is around it, the same horizontal blue painted planks with their dark seams lined up across, the same soft warm lantern light falling from the top, and a few more of the same hand-painted yellow five-pointed stars at the same spacing and size as the stars beside it, every star whole. No paper, no pins, no pin holes, no text, no numbers, no labels, no magenta left anywhere.
```

**Then:** drop it in the chat. The agent merges only that area, replaces `sprites/lid_lining.png` and re-shoots the close-up after the drawing is taken.

#### 4. Tilly: the chest lid a third open (Nano Banana edit)

Attach in this order:

1. ![The attic, chest closed](../scenarios/tilly-and-the-attic-door/backgrounds/attic.webp)
2. ![The chest fully open](../scenarios/tilly-and-the-attic-door/sprites/chest_open.png)

```
Edit the first picture. Keep EVERYTHING identical: the attic, the girl's room, the shelf, the round door, the rocking horse, the armchair, the floor, the lighting and the gouache brushwork. Change ONLY the blue star-painted toy chest on the left: its domed lid is lifted about a third of the way open, hinged at the back, with the front edge of the lid raised so a dark gap shows between the lid and the chest body, and a soft warm golden glow spilling out of the gap. The lid keeps its exact shape, blue paint, yellow stars and the little star-shaped latch on its front, now hanging open. Use the second picture to match the chest's look when fully open; this one should be partway between closed and that. No people, no animals, no text, no numbers, no labels.
```

**Then:** drop it in the chat. The agent cuts out only the chest and builds a three-step lid lift (closed, this frame, open) with a longer creak.

#### 5. Blackmarsh: the marsh at dawn, the ending picture (Gemini)

Attach in this order:

1. ![Style: the yard and the pipe chase as they look in the game](../scenarios/blackmarsh/art_refs/ref_p1_marsh_style.png)
2. ![Gus at his true size](../scenarios/blackmarsh/art_refs/ref_p2_gus_true_size.png)

```
Pixel art game background in the exact style of the first attached picture: a 1990 VGA point-and-click adventure, hard square pixels, a limited palette with Bayer dithering, dark outlines, no anti-aliasing, the same pixel size as the attached rooms. 16:9, 1920x1080. A flat salt marsh at first light seen from low down at the water's edge: in the foreground a rusted round brick outfall pipe mouth half sunk in reeds on the left, a trickle of water running out of it into the marsh. A man in an orange prison jumpsuit (the man in the second attached picture: shaved head, dark beard, muscular, white sandals), seen from behind and a little to the side, stands knee-deep in grey water among the reeds, about one third of the frame height, holding one hand high with a tiny white chess king made of bread in his fingers. Above him, a small black quadcopter drone tilting toward him against the sky. Far behind on the horizon on the right, small and grey: the prison, a long concrete wall, razor wire, one guard tower with a dim searchlight still on, and a line of dark pines. The sky is pale grey turning peach and gold at the horizon, with mist lying low over the water; the water reflects it. Mood: quiet, cold, earned freedom. No text, no labels, no numbers, no UI, no other people.
```

**Then:** drop it in the chat. The agent crops it (never resamples), reads it on its own pixel grid into `closeups/win_marsh.webp`, sets it as the win's end-card picture and re-captures the ending.

#### 6. Blackmarsh: Preacher's talking-head portrait (Gemini)

Attach in this order:

1. ![Dunleavy's portrait: frame, size and style](../scenarios/blackmarsh/portraits/dunleavy.png)
2. ![Preacher's yard figure: who he is](../scenarios/blackmarsh/sprites/raw/preacher_raw.webp)

```
Pixel-art character portrait in the exact style, framing and pixel size of the first attached picture: a 1990 VGA adventure-game talking head, hard square pixels, limited palette, dithered shading, dark outlines, no smoothing. Head and shoulders, facing the viewer, slightly turned, on the same plain dark green-grey background. The man is the same person as in the second attached picture: an old Black prisoner in his seventies, thin face, short white beard, close-cropped white hair, round wire-rimmed glasses, an orange prison jumpsuit open at the collar over a white undershirt, deep lines around kind, tired, amused eyes and a slight knowing half-smile. He looks like a preacher who has been through a war and is still winning arguments. One portrait only. No hands, no text, no name, no numbers, no frame, no border.
```

**Then:** drop it in the chat. The agent reads it on its own grid, saves it as `portraits/preacher.png`, makes a darker "through the pipe" variant and adds both to every Preacher line.

#### 7. Blackmarsh: Dunleavy turns his back when he's bribed (Gemini)

Attach in this order:

1. ![Dunleavy at his true size in the yard](../scenarios/blackmarsh/art_refs/ref_p5_dunleavy_true_size.png)
2. ![His current sheet (front view)](../scenarios/blackmarsh/sprites/raw/dunleavy_smoke_raw.webp)

```
Pixel art sprite sheet in the exact style and pixel size of the attached pictures: a 1990 VGA adventure game character, hard square pixels, dark outline, limited palette, no anti-aliasing. A heavy-set prison guard in a grey uniform shirt and trousers, balding grey hair, the same man as the guard standing at the gate in the first attached picture and in the second attached picture, at exactly the same size. He stands with his BACK to us, turned toward the fence on the left, one hand at his mouth holding a cigarette, the other hand in his pocket, shoulders relaxed. Four frames side by side in one row, evenly spaced: 1) cigarette at his lips, 2) lowering it, a small puff of grey smoke above his head, 3) arm down, smoke drifting, 4) raising it again. Full figure from head to shoes in every frame, nothing cropped. Background: pure flat #0000FF blue everywhere, no blue anywhere in the man or the smoke, no cast shadow, no floor, no fence. No text, no labels, no numbers.
```

**Then:** drop it in the chat. The agent keys it on its own grid in `build_props.py`, draws the gate's rails and chain-link over him and shows it once the bribe is paid.

#### 8. Blackmarsh: the shower guards from behind (Gemini, lower priority)

Attach in this order:

1. ![The guards as they are now (since split into two sprites, `shower_dunleavy` and `shower_kroll`)](../scenarios/blackmarsh/scripts/runbooks/shower_guards/now_guards.png)
2. ![The showers room](../scenarios/blackmarsh/backgrounds/showers.webp)

```
Pixel-art game sprite in the exact style of the first attached picture: early-1990s VGA pixel art, hard visible pixels, limited palette, dark outlines, the same size and proportions. Two prison guards in grey uniforms standing side by side, seen from BEHIND and turned away from the viewer, heads tilted toward each other as if talking quietly. The left one is heavyset and balding with grey hair. The right one is taller and broad-shouldered with a dark crew cut and a flashlight on his belt. Upper bodies to just below the belt. Solid pure #0000FF blue background, with no blue anywhere on the figures. No cast shadow, no bars, no other objects, no text, no numbers, no labels.
```

**Then:** drop it in the chat. The agent keys it, reads it on its grid and draws it behind the showers' painted bars in place of the current guards.

### Voices (9 batches)

The same rules apply to every batch:

- One take per line, saved under the file name given.
- Try a 3-line test before any big batch.
- Drop the clips in the chat. The agent trims them, masters them to -16 LUFS and wires them up. For The Harvest, `voice_relink` is already set up, so installed clips attach by themselves.

#### V1. The Harvest: the pilot's critical path on the first floor

**Voice:** Brian – Deep, Resonant and Comforting. **Model:** Eleven v4. **Direction for every line:** [tired, low, a little hoarse, quietly wry]. About 2,900 characters.

| File | Cue | Line |
|---|---|---|
| probe_take | | I take the smallest probe: needle point, scalpel edge, all one piece of polished bone. Made for cutting Choir things. Stiff enough to jam a gear, too. |
| strap_cut | | I slip the probe's edge under a strap at the bolt. Choir tool, Choir material: it parts like wet paper. A long strap comes free, buckle and all, strong enough to hold me. |
| hook_take | | I work the hook free with a wet creak. Heavy, curved like a talon, with a thick eyelet at the top. |
| keycard_take | | I work a key card out of the jammed drawer. It pulses like a heartbeat: circuitry in compressed cartilage. Somewhere on this ship there's a slot with this symbol on it. |
| code_solved | | I press the four characters from the specimen displays, in order. The keys flush green and the screens unlock. Red pictures crawl past, two I know: the big red button in Security, and a hand pressing down. The override is armed. It wants a hand on that button in Security. |
| lab_earth | [slow, the floor dropping out] | The screen cycles processing schedules. The current harvest: one yellow star, eight planets, the third from the sun. Earth. The ship is already in orbit. A red symbol pulses at the bottom of the screen, and somewhere across the deck something clunks, like a safety catch coming off. |
| override_armed_open | [uneasy] | It's glowing now. Whatever I did at that lab terminal woke it up. One push and every lock on this deck lets go: the grate in the corridor floor, the cages, and whatever's been waiting behind the doors. |
| override_armed_shut | [uneasy] | Glowing under its little clear lid now, like it's been expecting me. One push and every lock on this deck lets go, the grate in the corridor floor included. And whatever's been waiting behind the doors. |
| override_pressed | [tense, quiet] | I press it. A wet click, then heavy thunks across the deck: every lock on this level lets go. Whatever patrols here will notice. On the feed, the middle barrier in the feeding station goes dark. Four arms. A blur. Gone. |
| override_pressed_unseen | [tense, quiet] | I press it. A wet click, then heavy thunks across the deck: every lock on this level lets go. Whatever patrols here will notice. On one feed, an energy barrier in a purple-lit room goes dark. Four arms. A blur. Gone. |
| alarm_corridor | [urgent but low] | The alarm is everywhere. With a hiss and a clang, the floor grate lurches off its bolts and red light pours up from the shaft. Behind the side doors, something fast is clicking. Lots of somethings. The vent, now. |
| scratches_route | [soft, moved] | Fresh gouges in the cage floor: a long winding line through a grid of little squares, three squares crossed out hard. The ducts. The Keth-Vari kept its promise. |
| scratches_copy | | I copy every turn onto my map, and cross out the three squares it crossed out. Now I know the way through the ducts. |
| shaft_entry | [effort, then hushed] | I drop to my knees at the open hole and squeeze down into the shaft. Below, everything is red. |
| line_made | [effort, then relief] | I thread the strap through the hook's eyelet, cinch it and haul with all my weight. It holds: a grappling line. |
| glimpse_name | [under his breath, chilled, then dry] | Tall. Patient. Checking its collection like a museum curator counting exhibits. ...Fine. You're the Curator. And I'm the exhibit that got out. |

**Then:** run `python3 scripts/install_voice_takes.py name=take.mp3 ...` and `python3 scripts/apply_voice_pass.py`, or just drop the clips in the chat. Two lines need a step by hand, which the agent does: `line_made` goes on the strap and hook combination, and `glimpse_name` goes on cutscene line 5.

#### V2. The Harvest: the Keth-Vari's goodbye and call

**Voice:** "Keth-Vari (The Harvest)" (`JraQF5PX33SoSstiQW2h`). **Model:** Eleven v4. **Cue:** [slow, warm, strange, very quiet]. Record it dry; the game adds the telepathic doubling.

| File | Line |
|---|---|
| keth_kept | Kept. Your word, kept. Few ever have. I will not forget the wet one. |
| keth_thanks | The door opens. I do not know why you did this, small one. ...Thank you anyway. |
| keth_cage | Small one. Before the dark. Come to my cage, and look down. |
| keth_way_out | Right where the walls are scratched. Forward. Down. Where the ship breathes out into the dark, a door opens onto the stars. I know the way. I cannot walk it. |

#### V3. The Harvest: re-take of the Stasis Hold patrol warning

**Voice:** Brian. **Model:** Eleven v4. **File:** `patrol_warn_stasis` (install it with `--backup second_person_backup`).

> [whispering, tense, low and fast] A hum and fast-ticking legs from the far side of the hold. [quieter, urgent] A hunter drone, coming this way. [hushed] Out of its way, or back into my pod. [sharp breath] Now.

**Then:** the agent changes the warning's text to match.

#### V4. The Harvest: the new spacewalk lines

**Voice:** Brian. **Model:** Eleven v4. **Delivery:** the same quiet spacewalk delivery as s01-s25. Save them to `intro/audio/v2/voice/source/`, then run `python3 scripts/make.py opening`.

| File | Line |
|---|---|
| s26 | Stars. Billions of them, and not one is going to fix this relay. |
| s27 | I grab a fistful of nothing. Space is generous like that. |
| s28 | [dry, deadpan] I hum along with the radio. Morale. |
| s29 | Panel, rivets, and my own breath on the visor. |
| s30 | Nothing out there but vacuum, and I'm keeping my glove out of it. |

#### V5. The Harvest: the pilot's lines when you click on him (spacewalk)

**Voice:** Brian. **Model:** Eleven v4. **Delivery:** quiet spacewalk delivery. These matter because the talk line has quotation marks, so his mouth moves; until it is recorded, it moves with no sound.

| File | Line |
|---|---|
| s31 | Suit's green across the board. Tether's clipped. Beard's regrettable. |
| s32 | I check my tether clip. Still there. Always still there. |
| s33 | [to himself] "Easy job," I tell myself. "In and out." |

**Then:** drop them in the chat. The agent wires them into `PILOT_SELF` in `build_intro_v2.py`.

#### V6. Tilly: the silent main-path lines and the hints

**Voice:** Aspyn (Tilly's other 34 clips). **Model:** Eleven v4. **Direction:** a cheerful, curious 7-year-old girl talking to herself in a cosy attic on a rainy evening; warm, bright, clear, never shouty. Small giggles are allowed.

Story lines:

| File | Cue | Line |
|---|---|---|
| intro_2 | [excited, confiding] | Grandpa turned the attic door into a puzzle! He says if I can open it, the first cocoa is mine. |
| intro_3 | [thoughtful, then determined] | He hid clues all over the attic. Okay, Tilly. Think! |
| drawing_take | [delighted discovery] | I unpin Grandpa's drawing. Four balloons in a row, just like the buttons on his lock! I'll take it with me. |
| drawing_on_door | [pleased] | I hold Grandpa's drawing up next to the buttons. Now I can copy the colors! |
| combine_idea | [sudden bright idea, a little gasp] | Ooh! What if I tie my magnet to my yo-yo? |
| drawing_missed | [remembering] | Wait! There was a drawing pinned inside the chest lid. I should look at it! |
| solved_reading | [proud, happy] | Left to right, just like reading! Grandpa's going to be so proud. |
| maxfail_drawing | [patient, encouraging herself] | Let me look at Grandpa's drawing again. The balloons go from left to right! |
| maxfail_chest_open | [thinking aloud] | Guessing is tricky. Grandpa's toy chest is open now. Maybe there's something inside it! |
| maxfail_chest_locked | [thinking aloud, then hopeful] | Guessing is tricky. Grandpa hides his secrets in his star chest... but it's locked. Maybe the shiny thing in the crack is a key! |
| drawing_examine | [fond, gentle] | Grandpa's drawing. Four balloons over our round door, from left to right. |
| door_thanks | [polite, then pleased] | "Thank you, door!" It creaks. I think that means you're welcome. |

Hints (the new ladder; nudges first). Cue for all of them: [thinking out loud, warm, unhurried].

| File | Line |
|---|---|
| hint_look_all | I should look at everything in the attic. Grandpa hid clues all over! |
| hint_crack | Something is twinkling in the crack in the floor! I should take a look. |
| hint_crack_nudge | Grandpa hid clues all over the attic. I should look at everything! |
| hint_tools | The shelf has a magnet, and Pepper has my yo-yo. I'll take them both! |
| hint_tools_nudge | That key is way down deep. I need something long... and something that grabs metal! |
| hint_combine | I'll click my magnet in my Items, then click my yo-yo. I can tie them together! |
| hint_combine_nudge | A magnet grabs metal, and my yo-yo has a really long string... |
| hint_fish | Now I click my magnet on a string, then the crack in the floor. Time to go fishing! |
| hint_fish_nudge | A fishing rod needs something to fish for! |
| hint_key | A little key with a star! I'll click it, then click the toy chest. It has a star too. |
| hint_key_nudge | A star key... where have I seen a star lock? |
| hint_wiggle | Wiggle, wiggle... wait for it! |
| hint_lid | The chest is open! I should look inside. Grandpa left something in the lid. |
| hint_lid_nudge | Grandpa always hides something special in his treasure chest... |
| hint_colors | The balloons go red, yellow, blue, green. I press the door's buttons in that order! |
| hint_colors_nudge | Grandpa's drawing has four balloons. I look at them from left to right, like reading! |
| hint_colors_again | Red, yellow, blue, green. That's the order! I press the door's buttons just like that. |
| hint_left_first | Which balloon comes first? The one on the left! |
| hint_door_open | The door is open! I click it to go down for cocoa. |
| hint_take_drawing | I should look at Grandpa's drawing. I can take it with me, too! |
| hint_take_drawing_nudge | Something is pinned inside the lid. I wonder what Grandpa drew? |
| hint_colors_door | The balloons go red, yellow, blue, green. Those are the colors for the door! |
| hint_colors_door_nudge | I look at the balloons from left to right. Those are the colors for the door! |

**Then:** drop the clips in the chat. The agent wires them by text in `build_scenario.py` (`voice`/`nudge_voice` on the hints), locks input on opening lines 2 and 3, and re-runs `make.py check --strict` and `play`.

#### V7. Tilly: the raisin re-take (the line said she ate it, the pose shows she didn't)

**Voice:** Aspyn. **Model:** Eleven v4. **File:** `raisin_2`.

> [excited] Ooh, a raisin! Finders keepers... [sniffs, then grossed out] ew! That is a VERY old raisin. [giggling] Back you go!

**Then:** the agent updates the text, retires `raisin_1` and lines up the "ew!" with the pose.

#### V8. Tilly: Grandpa's voice (design a voice, then 3 lines)

**Design** a new voice called "Grandpa (Tilly)": a kind, warm, slightly gravelly grandfather in his seventies, American, unhurried, with a twinkle of mischief, as if calling up the stairs from the kitchen to his granddaughter in the attic. Not frail, not spooky, not a cartoon. Save it, then record on Eleven v4:

| File | Cue | Line |
|---|---|---|
| grandpa_callup | [calling up the stairs, playful] | Tilly! The cocoa's on! But that door stays shut till you crack my puzzle! |
| grandpa_clue | [calling up, warm, a little sly] | Every good puzzle has a treasure chest, Tilly! |
| grandpa_cheer | [delighted, calling up from far off] | I heard that click! Cocoa's getting cold, puzzle-solver! |

**Then:** drop them in the chat. The agent muffles them as if heard through the floor and wires them into the opening, the door's Talk and the door opening.

#### V9. Tilly: the playful item replies (optional, lower priority)

**Voice:** Aspyn. **Model:** Eleven v4. **Cue for all:** [light, giggly, amused].

| File | Line |
|---|---|
| item_01 | I dangle the yo-yo in front of Biscuit. A paw bats it twice, then she goes back to her nap. Busy cat. |
| item_02 | Biscuit's pink nose sniffs the magnet. Not a fish. She's not impressed. |
| item_03 | Biscuit sniffs the magnet. It doesn't stick to cats. Good! |
| item_04 | "Is this your key, Biscuit?" She sniffs it and closes her eyes. Not hers. |
| item_05 | Pepper isn't metal, silly magnet. But my yo-yo up on her ear has a really long string! |
| item_06 | I dangle my fishing rod in front of Pepper. She's a horse, not a fish! |
| item_07 | Clack! The magnet sticks to the star lock. It holds on tight... but the lock stays shut. |
| item_08 | The door has buttons, not a keyhole. This key has a star, like the toy chest. |
| item_09 | "Open sesame!" Hmm. That only works in stories. |
| item_10 | A magnet fishing rod. I am a genius. A small, cocoa-wanting genius. |

### Choices only you can make (6)

1. **The Harvest: how loud the spacewalk breathing is.** It sits at -42.7 LUFS, about 15 dB under the space bed, because you pushed it back. Art and Sound would like about -30. Say "louder" and the agent re-masters it, or say "keep".
2. **The Harvest: the lab room bed's source.** `ambient_lab.mp3` has no recorded source or licence. Tell us where it came from, or approve replacing it with a synthesised lab bed before release.
3. **The Harvest: 67 unreferenced files** (retired takes, backups, menu clips). Keep them, or delete them from the folder (git keeps the history).
4. **Tilly: go-ahead and credits for V6 to V9.** It is roughly 3,500 to 4,500 credits if you do all of it. V6 is the one every reviewer names first.
5. **Blackmarsh: the next voice batch.** Gus and Preacher stop after the first ~4 minutes; 448 lines are unvoiced. The Critic names this. Say yes and the agent writes the next batch along the route (the pipe exchanges and the kites first), with credit estimates.
6. **Blackmarsh: give Preacher his own space ("pods")?**
   - **What the reviewers think:** four of the five advise against a separate screen for him. It costs a room, a floor, an exit and a new proof, it breaks the story's "four rooms", and talking to him through two fences is part of the charm. They would rather give him a portrait (picture 6 above).
   - **The middle option:** Art and Sound suggests painting him into the yard picture itself, behind the real painted mesh, so he sits better than a keyed sprite.
   - **The agent's suggestion:** do the portrait now. Choose the painted-in Preacher only if the round-4 yard still looks pasted.

   If you want the painted-in Preacher, attach in this order:

   1. ![The yard painting to edit](../scenarios/blackmarsh/backgrounds/yard.webp)
   2. ![Preacher's model](../scenarios/blackmarsh/sprites/raw/preacher_raw.webp)
   3. ![Portrait style (the guards' faces)](../scenarios/blackmarsh/sprites/raw/faces_raw.webp)

   ```
   Edit the FIRST picture (a pixel-art prison yard cage). Repaint ONLY inside the right-hand chain-link fence section, in the neighbouring cage seen through that fence: add one old Black man standing in that next cage, about 3/4 the height of the inmate in the middle of the picture, thin, white beard, wire glasses, orange prison jumpsuit, both hands raised with his fingers hooked through the chain-link, looking toward the viewer with a tired, kind half-smile. He must be clearly BEHIND the fence: the diamond chain-link mesh and the fence's metal posts and rails pass in front of his whole body. Match the SECOND picture for his face, beard, glasses and build. Keep EVERYTHING else identical: same camera, same fence, gate, camera pole, trees, razor wire, basketball, dandelion and drain, same colours, same pixel size, same hard-edged 1990 VGA pixel-art style with Bayer dithering and no anti-aliasing. Do not add any numbers, labels, text or UI. Also, as a separate image: a head-and-shoulders portrait of the same man, front-facing, on a plain dark green background, in the same pixel-art style as the THIRD picture (the guards' faces), square framing.
   ```

   **Then:** drop both pictures in the chat. The agent merges the yard edit on the room's own pixel grid, removes the Preacher sprite (keeping his hotspot) and wires the portrait into his lines.

---

## What's next

### The Harvest

- **Agent:**
  - A first-floor `build_scenario.py` generator on advkit (the Builder's main blocker).
  - Move the Act 2-5 drafts out of the shipping `scenario.json`.
  - An exhaustive start-to-gap proof, by splitting that leg at a new milestone.
  - Fix the maze-side failures: one check in `features.cjs` and six in `vents.cjs`, all predating tonight.
- **Owner:** pictures 1 and 2, voices V1 to V5, choices 1 to 3.
- **Then** round 4 on the opening and first floor.

### Tilly

- **Owner:** pictures 3 and 4, voices V6 to V8 (V9 optional), choice 4. This is what turns her green.
- **Agent:**
  - Make a magenta mask for the cocoa painting's fridge, so that only one balloon drawing stays on it. That is a Veteran ask; the prompt follows once the mask exists.
  - Fix any remaining drift between the card and the README.
  - Then round 4.

### Blackmarsh

- **Agent:**
  - Split the first two proof milestones so they are exhaustive again.
  - Stop the generator patching lines by text search (Builder).
  - Fix the state sprites that show flat rectangles (Art and Sound).
  - Check the new door cues on a fresh Day 1.
- **Owner:** pictures 5 to 8, choices 5 and 6.
- **Then** round 4.
