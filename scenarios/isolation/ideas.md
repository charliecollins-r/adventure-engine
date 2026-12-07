# Blackmarsh Supermax: big idea, a cellmate (not built)

A design note for the owner. Nothing here is in the game yet; it is the "Big idea: a cellmate" card on the dashboard.
It keeps today's route intact and adds a second man to the cell partway through, which is why the game is no longer
called "Isolation".

## Who he is

**Ozzie Reyes**, 24, a talker. Double-bunked into D-14 on the morning of Day 3 because the Hole is full after a riot
upstairs (Dunleavy's line: "Hole's overbooked, D-14. Congratulations, you're a hotel."). A fold-down second bunk drops
from the right wall. Ozzie is the opposite of Preacher: young, loud, useless with his hands, brilliant with people,
and in for forging cheques. He is a risk (he talks to guards) and a resource (guards talk to him).

- **The day he arrives** is a fixed beat: Kroll walks him in, the door shuts, and Ozzie's first question is about the
  hole behind the grille, which forces a dialogue choice: tell him (he's in; new lines open) or lie (he finds out on
  his own the next night and is hurt; still in, but Kroll hears about the "noise" once, which is the warning before
  death 4 below).
- **Schema only:** he is an object with a sprite, `show_dialogue` trees gated on flags, and two more interaction sets
  for night. No engine work; his talks are `sequence`s with `in_view`, so his lines never leak out of the cell.

## A different kind of exit: the second route

Today's way out is mechanical (cut the bolts, crawl the tunnel). Ozzie's is social: **walk out the front in a
laundry cart**.

1. Ozzie forges a transfer slip on the back of a request form (he needs the pencil stub and Dunleavy's signature,
   copied from the yard roster Gus brings back from the yard: a Look on the clipboard while Dunleavy smokes).
2. Shoes's food cart becomes a laundry cart on Thursdays (the cart object gets a `frame_when` on a `laundry_day` flag).
3. The slip goes out through the slot; Shoes, if his radio was fixed, "loses" a laundry bag and leaves the cart
   at D-14's door at 5 a.m.
4. Gus rides out under the sheets to the loading dock (one new room: **the laundry dock**, with the outfall pipe and
   the water tower in view, so it meets the same marsh ending).

The two routes share the opening days, so the cellmate adds about 20 minutes, not a second game. The win card names
which way you left, and finding both is worth the last points (score 34 → 40). The soft-lock proof gains one
milestone per route.

## The night count, with two men

Today's twist is "leave someone in bed" (the dummy: soap face, hair clump, blanket). With Ozzie:

- **The count now needs two shapes.** If Gus leaves, Ozzie is still in his bunk, so one real body and one dummy will
  do. If Ozzie goes into the wall with Gus (route 2 needs him at the dock), two dummies are needed, and there's only
  one blanket. The second dummy is Ozzie's idea: his own jumpsuit stuffed with the Bible, the chess set and the
  shelf's paper, propped facing the wall.
- **Ozzie as the count's distraction.** On the route where Gus goes alone, Ozzie can be asked to "be sick" at 2 a.m.
  (a dialogue choice). Kroll spends the count at the slot with Ozzie and never shines the flashlight on Gus's bunk,
  which is a second solution to the dummy, for players who never found the hair in the drain.
- **Snoring covers the saw.** A sleeping Ozzie snores; it covers one bolt (Preacher's flushing covers the others).
  The order matters: saw while he snores, not while he's awake and asking questions.

## New deaths (fair, funny, each warned first)

The ten that exist (11 game-over cards; the spork death has two wordings), so nothing repeats: **Extended Stay**
(insult Kroll), **Shakedown** (the mirror down your jumpsuit at the 6 a.m. toss), **Count Off** (an empty bunk at the
2 a.m. count), **Ring of Steel** (sawing without cover noise), **Lights Out, Permanently** (spork in the light
fitting), **Lights, Camera, Lockdown** (flashing the camera), **Steam Bath** (the right-hand tunnel), **Beep Beep**
(kitchen steel through the detector), **Food Fight** (refusing Tank his cornbread), **Bed Check** (on your feet at the
count).

New ones, each with its warning:

| Title | What kills you | The warning before it |
| --- | --- | --- |
| **Loose Lips** | Telling Ozzie the plan, then letting him go to the yard alone the day before the break: he brags to Tank, Tank trades it to Kroll. | Ozzie at the door that morning: "I'm gonna tell Tank one tiny thing, just how smart my celly is." Talk him out of it, or go to the yard with him. |
| **Two Men, One Hole** | Both men try to crawl into the vent at once. Ozzie is wider than the grille; he sticks, and the count finds his legs. | Ozzie, looking at the hole: "That's a Gus-sized hole. I'm more of a door guy." The dialogue offers "Squeeze in after me" with a beat before it. |
| **Forged and Found** | Sending out Ozzie's transfer slip before he's practised Dunleavy's signature. | Ozzie's first try, on a Look: "That's not his signature, that's a seismograph." Three tries at the shelf, then it's good. |
| **Wrong Bag** | Hiding in the laundry cart on the wrong day: it's the incinerator run. | Shoes, the day before: "Laundry's Thursday. Wednesday that cart goes to the burner, don't ask me why." The status line shows the day. |
| **Snore Interrupted** | Sawing after waking Ozzie (Hand on his bunk at night), so he sits up and asks, loudly, what you're doing. | Look at the sleeping Ozzie: "Out like a light. Let's keep it that way." Waking him gets one "WHAT?" warning line; a second action is the death. |
| **Celly Courtesy** | Using the toilet phone while Ozzie is awake: he answers Preacher himself, in a falsetto, and the tier laughs loud enough for Kroll. | Ozzie at the pipe once: "Who's your girlfriend in the plumbing?" Talk to Preacher only while Ozzie sleeps or is on the yard. |

All six are Undo-able like today's, each has its own death sound and card picture slot, and none can be reached
without the warning line playing first (the soft-lock search's death list checks the order).

## What it would need

**Pictures (the owner, from runbooks with the room paintings and true-size Gus attached):**
1. Ozzie: model sheet, idle, walk (side, up, down), talk, sitting on his bunk, lying asleep (with a snore frame), and
   the "be sick" pose at the slot. About 7 sheets.
2. The cell with the fold-down second bunk (day; night comes from the tint): an edit of today's cell painting with a
   magenta mask on the right wall.
3. The laundry cart (open, sheets piled, Gus-shaped lump) and the 5 a.m. tier glimpse through the slot.
4. The laundry dock room (day and dawn), painted from the same reference as the yard.
5. Ozzie's portrait (talk frames) for the dialogue.
6. Two death-card pictures: Ozzie stuck in the grille; Kroll holding the forged slip.

**Voices (ElevenLabs, Eleven v4, one take per line):** Ozzie needs a new voice (young, quick, Bronx-ish, nervous
laugh), about 90 lines; Gus about 40 new lines; Kroll, Shoes and Dunleavy about 15 between them. Roughly 150 lines,
about 12,000 credits at today's rate.

**Sound:** a snore loop, a laundry-cart rattle, the fold-down bunk clank, a dock bed (gulls, a truck idling). The
stand-ins come from `tools/sfx.py` on day one, as always.

**Engine:** none. Every piece is today's schema (dialogue trees, `frame_when`, flags, timed events, `traverse`,
hiding poses, `game_over`).
