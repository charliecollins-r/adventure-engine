# The Tinker and the Stolen Tick: lessons ledger

The Tinker was the first adventure built by the dark factory (agent guide → Dark Factory): the concept was approved on Dec 27 2026, and the build ran without the owner to Dec 29, then voicing to Jan 2 2027. It took two design reviews, one script pass, nine whole-game rounds, twelve first-room passes and nineteen Polish Lead passes. It stopped on the owner's word ("polish is already enough. no more panel", Jan 2 2027) at whole game 9.44 (round 9), polish 9.45 (rounds 13-19 all 9.45-9.47) and first room 9.22. The owner's verdict on the result: "amazing honestly. dark factory worked so well". The three bars never held on one commit.

This page lists every distinct finding from all those rounds. Each entry gives the round it came up in, how it was fixed, whether the agent guide (`.claude/skills/adventure-builder/SKILL.md`) already covered it, and whether a check exists or could. Sources: `design.md` → Rounds (every round's agreed finds and its "Rule from round N"), the commit bodies on `claude/tinker-factory`, `progress/status.json`, `HANDOFF.md` and `PLAY_TOMORROW.md` (both on that branch), the `metadata.lint` accepts in `scripts/build_adventure.py`, and the Tinker session's last transcript page.

**Key.** **C**: the guide already had it (quoted). **S**: the guide had it, but it didn't prevent the find, so the line is now sharpened. **N**: the guide lacked it, so it is now added. "Check" names the tool that catches it, or a check that could. The rules folded into the guide cite "(the Tinker, round N)".

**Tally.** 74 distinct lessons: 24 C, 20 S, 30 N (the process bundle, lesson 74, counted as one N). All 50 S and N lessons are now in the guide (First-Try Checklist → At a glance, its finds, and the Dark Factory phases). The review-dashboard skill's Polish Lead and stall rule are updated too.

---

## 1. Hands on things and deeds shown

1. **The hand meets the thing on the frame where the deed lands.** Rounds 1, 2, 3, 9, 10, 12, 16 and 19: the bell jar, the key, the tooth, the clove bowl, the goose's bow, the minute hand's tail, Tock's finger. *Fixed:* poses redrawn from the measured hand point; `REACH` in `parts/shared.py`. *Guide:* S. It already said "Hands on the thing, measured, on every frame" (Halfmoon round 23), but the find still recurred in eight rounds. Now: after every new pose sheet, make a contact sheet with each deed's landing frame and the target's box drawn on it, and look at all of them. *Check could:* a `deed reach` lint that measures the distance from the hand anchor to the target box on each deed pose's landing frame (the `pickups` lint covers only pickups).
2. **Hands that were told, not shown.** Rounds 2, 7 and 15 ("lines that told a deed nobody saw"). *Fixed:* played on Jory, or the line cut to what is seen. *Guide:* C ("Every deed the words tell … is a pose on the hero"; `told deed`, on here).
3. **Whatever the words say is tied, held or joined has the join drawn, in the open and clickable.** Round 7 (first room): all six reviewers named it first. The goose the room is about was tied to nothing visible, and her ribbon couldn't be clicked. *Fixed:* a lead drawn from her rosette to a double bow on the stall, clickable, which hangs there once cut. *Guide:* N. *Check could:* none cheap; it is in the design review's lens now.
4. **A deed's line is said while the hand is still out.** Round 8. *Fixed:* `REACH` holds the pose for the line, and the hero steps out onto the grass to talk afterwards. *Guide:* S. It already said "the line starting with the reach and the deed on its word"; now it adds that the reach holds to the line's end, and that talking about the deed happens after, from the talk spot.
5. **A find is shown on the empty side, never from behind somebody.** Rounds 8, 11 and 13: the jar held up behind the goose, the jar in front of the wax, the wave across the cider-wife's face. *Fixed:* shown on whichever side is clear. *Guide:* N. *Check could:* a tour `expect` that the held prop's box overlaps no other sprite.
6. **The same deed plays twice.** Round 3 (the tooth out three times) and round 12 (the gray hair twice, a scare facing both ways). These were beats timed beside a pose. *Fixed:* `SEQ` starts each beat from the end of the pose before it (round 7); what follows a pose goes in its `then` (round 12). *Guide:* S. It already said "beats hang off a pose's `then`, never a `delay_then` timed to it" (`delay-after-pose`); the Tinker's timed `sequence` beats slipped past it, so the rule now names timed `sequence` waits too.
7. **A hand-over passes hand to hand.** Rounds 2 and 3 (the magpie's trade). *Guide:* C ("A hand-over is handed", Follow the Water round 23).
8. **One prop, one size.** `PLAY_TOMORROW.md`, round 7 and round 8: the jam jar was twice its stall size in his hands. *Fixed:* one jar in every pose. *Guide:* S. It already said "A prop reads at its real size"; now it adds the same size on the stall, in every pose and as the icon's subject.
9. **A held prop never vanishes.** Round 6 (the jar left his arms on the way down), round 12 (the skillet's handle) and round 18 (the jar gone for a third of a second). *Guide:* C ("A held thing never blinks out").
10. **When a prop comes out from under a figure, the figure comes down to the ground.** Round 17: his seat stayed in the air once the skillet was gone from under it. *Fixed:* `sat_down`, with seat, hand and heels on one ground and one shadow. *Guide:* N.
11. **Getting up keeps every prop in sight.** Rounds 7, 9 and 10: the pack, the blanket and the pan, frame to frame. *Guide:* C (props carried through turns and falls).

## 2. Mouths and who is speaking

12. **Mouths are measured on each drawing, never guessed from skin colour.** The owner, Dec 28: on half of Jory's poses the mouth sat on an ear, a cheek or his collar. *Fixed:* `MOUTH_AT` set by hand; `scripts/mouths.py` at seven times size. *Guide:* C since Dec 29, when the owner's mouth audit was written in ("A mouth follows the head it belongs to: measure it on every drawing"; `tools/advkit/mouth_audit.py`). The Tinker is why it exists.
13. **A talking sheet is one body with only the mouth redrawn.** Rounds 13 and 14: Grisle's head, Mossback, Glint and Tock changed whole poses on each syllable. *Guide:* C (`mouth_audit`: "a talk frame that changes more than the mouth").
14. **A mouth painted open can shut.** Round 15 (the bright pan's face). *Fixed:* redrawn; `mouths.py` names a mouth that is the same open and shut. *Guide:* N. *Check could:* fold `mouths.py`'s open-equals-shut test into `mouth_audit.py --strict` (small).
15. **Everyone seen speaking moves their mouth.** Round 12 (Absalom's happiest line). *Guide:* C (`npc-mouth`).
16. **A portrait never covers its speaker or the thing the line is about, and a speaker's side carries through the room.** Round 2: her portrait over her own face in the standoff. Rounds 10 and 11: Honoria's portrait over the clock she talks about. Round 19: Mother Nettlebone's side was remembered from the bell, so her cuckoo line went up over the cuckoo. *Fixed:* `no_portrait` for on-screen speakers, and the cuckoo as her own speaker. *Guide:* S. Class 11 already said "never cover … the thing a line is about"; now it adds that an on-screen speaker has no portrait, and the remembered side.

## 3. Walks, poses and joins

17. **No facing flick at a walk's start or a way out.** Round 14: he flicked round for a frame at every left-hand way out. *Fixed:* every route says its direction, plus the shared player fix (a scripted walk faces its first leg from frame one). *Guide:* N (as a scan). *Check could:* the staged-action scan (lesson 18).
18. **A reviewer's list is a sample; scan for the class.** Round 14: a script played all 358 staged actions, watching his feet and facing on every frame, and flagged any jump over 30 units, any facing held under 0.17 s and any figure gone for a frame. *Guide:* N. The script was never committed. *Check could:* `tools/playthrough/staged-scan.cjs` (medium; see Proposed checks).
19. **`move_object` and `leave` runs fly the way their sheet faces.** Round 10: the cuckoo flew tail first three times, and the frog and the crow also travelled backwards. *Fixed:* sheets drawn facing right; every run listed with its direction. *Guide:* S. It already said "a walk faces the way it goes" (Halfmoon round 4) for walks only. *Check could:* a lint that reads each run's dx against its sheet's drawn facing (small).
20. **The hero's side walk swings both arms.** Round 18: his arms swung on one step and hung on the next. *Fixed:* `far_stride`, with the legs' and the hands' colours traded. *Guide:* S. It already said "A side walk's far-leg pass trades whole" for legs; now the arms trade too, checked frame by frame beside another game's hero.
21. **A thing that moves from one light into another is one set of frames.** Round 5: Jory and Grisle flashed back into the light between two sets on the way into the bramble tunnel. *Fixed:* one set darkening in steps. *Guide:* N.
22. **A ladder's rails reach his fists, and he leans as the ladder leans.** Rounds 13, 14 and 15. *Fixed:* `climb_lean`, longer rails. *Guide:* S (it had "A climb goes up the painting").
23. **Nobody walks through a standing person.** Round 18: Grisle, the Mayor, the Juggler and the Dandelion Girl. *Fixed:* their feet blocked out of the floor (`STANDING`). *Guide:* S. It covered scripted walks ("A scripted walk goes round what stands in the room") but not floor paths.
24. **A cinematic `cut` redraws the old scene at time 0 for an instant.** The ending, round 11. *Fixed:* a 0.08 s `dissolve`. *Guide:* N (gotcha; an engine request).
25. **A film that lands in a room uses the room's own objects, spots and state, in every variant.** Round 11: the mayor's crate over the goose's head, and the cut jumped. *Fixed:* the film dressed as the room, one version for the goose tied and one for her loose. *Guide:* S. It already said "its last shot drawing everything play draws at its first frame", but only for the opening. Now it covers any cinematic that lands in a room, each state variant, compared pixel for pixel.
26. **A `cutscene` opens on black.** Round 4: the climax's shot in the pan was a cutscene, so it opened on a black frame. *Fixed:* a picture in the room, with what the cut lands on loaded before. *Guide:* N.
27. **A `move_object` run's last spot is undrawn for up to half a second** on a loaded machine (the freed goose). *Fixed:* a still under it. *Guide:* N (gotcha; an engine request).
28. **Staged beats on a clock run together on a slow machine.** Round 7. *Fixed:* `SEQ` beats start from the end of the pose before. *Guide:* S (with lesson 6).
29. **A long pose is no way to keep something up.** Round 16: a 26-second pose, long replaced on screen, held the climax's lock for six seconds after its last line. *Fixed:* the pan is a standing set. Round 16's rule: play every action once more, skipping every line, and time what is left. *Guide:* N.
30. **Showing somebody again after a staged moment shows him as he was before it.** Round 6: trying the bridge with Mossback numb brought the aching Mossback back. *Guide:* N.
31. **A sprite that stands in for part of the painting has the room's filter off and is there from the start.** Round 15: `sprite_filter` browned the clock's gold wheels as they started turning. *Guide:* N.
32. **Whatever stands in front is cut along its own painted outline.** Round 17 (the woodpile). *Guide:* C ("a cut is cut from the thing's own pixels", Follow the Water polish round 6).
33. **Anyone the spell didn't stop moves when nobody is speaking.** Round 12: Absalom and Tock stood as still as the frozen people. *Guide:* S (it had "no creature a statue"). In a world whose joke is stillness, the unfrozen must visibly move.
34. **Film a big moment the way a player comes to it, everything before it played.** Round 19: every tour of the cuckoo started from a code, after the bell, and looked right. *Guide:* N.
35. **One thing, one sprite.** The self-pass and round 6: the numb troll under the happy one. *Guide:* C (`stage sprites together`).

## 4. Pickups, saves and restores

36. **A restored autosave can always be finished.** Round 4: a restore at the standoff froze the witch half risen, and one after the lift lost the Tick. *Fixed:* `tools/playthrough/restores.mjs`. *Guide:* C (class 7 cites the Tinker).
37. **Points and room changes land where the room is at rest.** Round 4. *Guide:* S (added to that line).
38. **A death card's Restore is tried as well as its Undo.** Round 4 (`playthrough/black_pan.mjs`). *Guide:* N.
39. **A hand-made save in the middle of a staged moment.** Round 5. *Fixed:* shared player (`canSave()`). *Guide:* C.
40. **A password start holds what the phase's `on_enter` gives.** The self-pass: a code start lacked his pliers and snips. route-check caught it. *Guide:* S ("Passwords are the route's state"; now "route-check from every code").
41. **A tour stop from a code brings what a player holds by then** (commit a99e36ef). *Guide:* C ("A tour stop is a state a player can reach").

## 5. Audio and voice

42. **A room's bed is a recorded take or nothing.** The owner, Dec 28: the fair green's code-made bed was "static". *Guide:* C (cites the Tinker; Ground Rule 13).
43. **Recorded footsteps, never synthesised.** Jan 2. *Guide:* C ("Recorded footsteps, never synthesised ones").
44. **An installed clip can hold only half its line.** Commit a96bf38c: one take played only its first half. *Guide:* N. *Check could:* `voice.py --report` flagging a clip shorter than its words' reading time (small).
45. **Check takes nobody has heard with a listener model.** `scripts/hear.py`: Gemini transcribes each clip and judges age, accent and faults, because the ElevenLabs key has no speech-to-text. *Guide:* N (pointed to; worth moving into advkit).
46. **Voice once, late.** 571 lines were voiced on Dec 27, before round 1. Then 341, 442, 435, 490 and 620 lines waited across the rounds, and the Jory the reviewers heard was "the voice comes and goes" (`PLAY_TOMORROW.md`: "the thing you will notice most"). The last 647 went in on Jan 2. *Guide:* S. It already said "Record only after the three-way script audit and the first panel round have changed the words". Now: payoffs and the opening early; the bulk once the whole-game panel holds 9.4, the words frozen, in one batch.
47. **Only one session records.** Jan 2: the Tinker session (on a yes typed in its own window) and the coordinating session (on the owner's word there) both recorded the same 647 lines at the same time. ElevenLabs billed both: 1,294 requests, the counter up 34,422 against the 17,211 one session logged, about 17,000 credits wasted. *Fixed:* CLAUDE.md → User Preferences, "The owner talks to one session; only it spends". *Guide:* N: before a batch, check that no other session or agent is generating for this game, and read the account counter before the batch and after its first 20 takes; stop if it moved more than the log.
48. **Quotas stop a build mid-batch.** Dec 27: the ElevenLabs key's quota stopped recording at 163 takes, and the Gemini project's monthly cap held three pictures back. *Guide:* N: check both before a batch, and plan the batch around them.
49. **Words in a take that the picture contradicts** (round 9: "a band that never was", cut from the goose's take). *Guide:* C (`words-picture`, the script audit before recording).

## 6. Words told vs shown, and what people know

50. **A line that names what a thing is made of, how it is fixed or how big it is gets checked against the picture at 200%.** Round 6: nailed mirrors hung on wire, a saint in a window of coloured flecks, "up the chimney" over a stream pouring down. *Guide:* S (class 1; the three properties named now).
51. **A line that knows about the quest is gated on somebody having told him.** Round 4 (Tock says who she is to a tinker who never asked), round 5 (the rule) and round 9 (knowledge he hadn't got). *Guide:* N. The `reveals` lint covers names only. *Check could:* extend `reveals` to `metadata.lint.reveals.facts` keyed on flags (medium).
52. **Nobody names the climax's answer before the player finds it.** Round 3. *Guide:* N.
53. **People answer the evening the player has actually had, in odd orders too.** Rounds 5 and 6, and the two round 6 bugs (Tock refused the key once her brother was home). *Fixed:* `playthrough/hints.mjs` plays the route and three orders players wander into. *Guide:* S (class 1's "Answers gated on state"; now test odd orders).
54. **Catch-alls say only what he thinks, never a deed his empty hands don't do.** Round 16. *Guide:* S ("A catch-all never names a state", now "nor a deed").
55. **Death cards agree with their deaths and with the room.** Round 3 (cards contradicting the deaths) and round 14 (cards out of step with the room). *Fixed:* death pictures remade from the live state. *Guide:* N.
56. **One joke rhythm in the hero's Looks.** Round 1. *Guide:* C (`repetition`, "No tics").
57. **Write for a voice.** The script pass made about 80 fixes: numb-mouth spellings a voice can't read, "not X, it's Y", contradictions. *Guide:* S (the script audit; "no spelling a voice can't read" added).
58. **What somebody calls after him is for the room he is in.** Round 9. *Fixed:* a timed call-out is for that room only; the generator asserts it. *Guide:* N.

## 7. The first room

59. **Every frozen neighbour has refusals of their own, and the starting tools some forty answers.** Rounds 6 and 7: eight people had shared three refusals. *Guide:* C (class 6: "every person answers a Hand and an item their own way"; `item-coverage`).
60. **The item tip waits for the first pickup.** Round 8. *Guide:* C (tips "come when they become useful").
61. **Captions keep off the clock the room is about.** Rounds 7 and 8. *Guide:* C (class 11).
62. **Move on a person ends in front of them; Hand and Talk on himself are said to us.** Round 8. *Guide:* C (class 6: "Move on the hero and on things says something").
63. **The first room's Polish Lead is the slowest bar.** 8.7, 8.8, 8.9, 8.95, 9.1, 9.2, while the other five were ready from round 8. *Guide:* N (process: the first room's 200% pass is in the self-audit).

## 8. Opening, climax and ending

64. **The promised payoff is shown beat by beat.** Round 1: the ending told seven o'clock with one stroke and cut back to an empty tower. *Fixed:* eight shots on the bell's seven strokes, one joke each, landing on the living green. *Guide:* S (class 9's "beat by beat"; now "what the concept promises as the payoff").
65. **The great bell rings on screen.** Round 4. *Guide:* C ("A bell rung by a line is struck on screen", Marguerite round 11).
66. **The finale goes to black and back to the same picture.** Round 3. *Guide:* C (the room-change rules; "the card comes in the black").

## 9. Hover, tray, captions and layout

67. **A held `camera_zoom` hides the verb and the hover names for as long as it is held.** Round 5. *Fixed:* the standoff eases back to 1x so the names can be read. *Guide:* N (gotcha).
68. **Death cards keep their joke clear of the buttons in a narrow window.** Rounds 2 and 5: on a phone the buttons touched the joke. *Fixed:* each death picture composed round its words. *Guide:* N.
69. **The Items tab hopped edge to edge during camera moves,** and a portrait ran 5 px over the hint button at 1920x1080. *Fixed:* both in the shared player. *Guide:* C (no builder action).

## 10. Puzzles and fairness

70. **`walk_area_variants`: the first that holds wins.** Round 2: the standoff's pinned floor was listed second, so he could stroll out. *Guide:* N (gotcha).
71. **Hints name only what he has seen, and no two rooms' hints point at each other.** Round 4 (`playthrough/hints.mjs` fails on it). *Guide:* N. *Check could:* make `hints.mjs` shared (small).
72. **A milestone forbade a legal order** (the witch before the clock key). *Guide:* C ("A milestone's goal holds only what every route has", Marguerite round 14). The Tinker repeated it, and the proof caught it.

## 11. Proof and state size

73. **Staging never reads a puzzle flag.** The finale read `goose_free` to choose its film, which doubled a proof segment. The stall read where the goose stood, which pulled her whole evening into the state. Her name was spread over several talks until it went into one conversation. Asides that changed only words had entered the logic (commit e9e4843e). *Fixed:* set unconditionally at seven; words-only asides keyed on flags the game sets anyway. *Guide:* N. *Check could:* `softlock-search --profile` already names the grown variable; a lint for flags read only by presentation and visibility (medium).

## 12. Secrets

Four secrets, none read by a condition, off the route (`secrets_off_route` on): nothing found in any round. *Guide:* C.

## 13. Cost and process

74. **The process lessons** (each folded into the Dark Factory section; counted as one N):
    - **The estimate missed by three times on lines.** The concept estimated about 650 lines and 20,700 credits. The game has 2,049 voiced entries, counting catch-alls, combination lines, refusals per person and hints; 38,270 credits logged (about 55,000 billed, because two sessions recorded the last batch at once: lesson 47). Pictures were estimated at $2.49 against a $3 cap and came to $5.09 (the owner raised the cap to $6). A 35-50 minute, eight-screen game runs about 250 lines a screen. Estimate from the refusal matrix (people × items, things × verbs), not from the story lines.
    - **Rounds wasted at the polish plateau (rounds 13-19: 9.45, 9.45, 9.45, 9.45, 9.47, 9.46, 9.45).** Each fresh Polish Lead found a new handful of four to nine small things, and the fixer fixed that handful. Three of those rounds ended with a *class* rule (14: scan every staged action; 16: skip every line and time what is left; 19: film as the player arrives), and each class had been sitting there since the first build. The stall rule ("two rounds that move the average by less than 0.1") was never applied, because each polish pass was counted as its own bar. The cure: run the class scans in phase 6, before any panel; apply the stall rule to single-persona passes; and at a plateau, spend one round on an exhaustive sweep (the Polish Lead asked for every finding per class, not a sample), then confirm.
    - **The three bars were never on one commit.** The last full whole-game panel was round 9 (twelve reviewers, whole game and first room on the same commit, the most efficient round). After that only the Polish Leads reviewed. Plan the confirm round as one commit with all three panels.
    - **What worked, keep it:** two design reviews on paper before building (8.7, then 9.1); an independent script pass before any batch; a soft-lock proof after every logic change (2.3 M to 15.0 M states, always 0 soft-locked); `restores.mjs`; twelve reviewers on one commit.
    - **CI vs local:** `make.py check` measured sprites without node-canvas locally, and CI, which has it, failed stand spots. CI's `--strict` was turned off and on three times. Install `canvas` before trusting `--strict`.
    - **Keep the scans.** The round 14 scan script was never committed; a class scan becomes a shared tool the same day.
    - **Recording:** through the ElevenLabs API at 0.44 credits a character, never the connector (C); one generation a line (the Tinker) costs more in tags than a dozen lines a take cut at its timings (Blackmarsh batch 11, C).
    - **The owner's taste calls:** the Workshop thumbnails redrawn "in the Tinker's look" were "much worse" and reverted (C: "Redraw one picture at a time … evaluate"). The code-made beds and the guessed mouths were the owner's two finds the panels missed: an ear on a small speaker, and every pose's mouth looked at open.

## Proposed checks (not built)

| Check | Catches | Effort |
| --- | --- | --- |
| `tools/playthrough/staged-scan.cjs`: play every staged action (pose, traverse, move_object, sequence) in the browser, sample each frame, flag a figure jump over 30 units, a facing held under 0.17 s, a figure or held prop missing for a frame | lessons 9, 17, 19, 21, 27; round 14's class | M (the Tinker's scratch script is the start) |
| `--skip-lines` mode for that scan: skip every line and time what stays locked, held or posed after the last word | 29 | S on top of the scan |
| `restores.mjs --deaths`: restore from every death card as well as every autosave | 38 | S |
| `deed reach` lint: the hand anchor on each deed pose's landing frame within N px of the target's box | 1 | M (the anchors exist for the `pose hands` lint) |
| `move facing` lint: each `move_object`/`leave` run's dx against its sheet's drawn facing (a sidecar field) | 19 | S |
| `mouth_audit.py` open-equals-shut test (from `scripts/mouths.py`) | 14 | S |
| `hints.mjs` shared: the hint before each step of the route and of three wander orders; fail on two rooms' hints pointing at each other or naming the unseen | 53, 71 | S (move it from the Tinker) |
| `voice.py --report`: flag a clip shorter than its words' reading time | 44 | S |
| `hear.py` in advkit: a listener model's transcript of each new take against its text | 45 | S (move it) |
| Presentation-reads-logic lint: a flag or object state read only by visibility, films or spots, yet listed in the proof's state | 73 | M |
| `reveals.facts`: knowledge lines gated on the flag that teaches them | 51 | M |
| Cinematic landing check: the last frame of any `intro_scenes` or cutscene that ends in a view, diffed against the view's first drawn frame in each state variant | 25 | M |
