# The Tinker and the Stolen Tick: hand-off

🟡 **Playable start to finish and voiced throughout. Stopped on the owner's word (Jan 2 2027: "polish is already enough. no more panel"), a hair under two of the three bars.** No reviewer has seen the last three changes (round 19's fixes, the new voices, the recorded footsteps); the machine checks below have.

## Scores, as they stand

| Panel | Bar | Last score | Build |
| --- | --- | --- | --- |
| Whole game, six reviewers | 9.4, nobody under 9 | **9.44** (critic 9.5, player 9.5, designer 9.45, director 9.4, builder 9.4, polish 9.4) | `e0972a36`, round 9 |
| Polish Lead, alone | 9.5 | **9.45** (rounds 13-19: 9.45, 9.45, 9.45, 9.45, 9.47, 9.46, 9.45) | `273053c3`, round 19 |
| First room, six reviewers | 9 each | **9.22**; the polish lead's own score was 8.9, then 8.95, 9.1 and 9.2 after its fixes; the other five not asked again | `e0972a36`, then `40d3e9a6` |

The three bars were never shown to hold on one commit, which is what green asks for. Polish stalled at 9.45-9.47 over seven rounds, each finding a few new small things.

## Machine gates

Results for this build are in `progress/status.json` under `checks`.

- **The soft-lock proof has not been run on this build.** The last complete one, on `b1d668ed`, was exhaustive: 15,006,861 states, 0 soft-locked. The puzzles have only changed in staging since, but the tool calls all four segments stale (the engine moved too). Run `make.py prove` (about two hours) before a Workshop publish.

## Spend

- Pictures: $5.09 of $6.00.
- Voices, music and sound: 38,270 credits by our logs (21,059 before, 17,211 for this last batch of 647 lines, under its 17,500 cap).
- **The account was charged twice for that batch.** ElevenLabs counts 1,294 requests for 647 lines, and its counter rose by 34,422, exactly double the log. Each line was sent once as far as this side can see, and the other recordings made the same day were not doubled. The cause isn't known; worth finding before another large batch, and worth a support ticket.

## Still open

- 33 catch-all lines that fill in a thing's name (`{item}`, `{object}`) stay captions: a take can't say them.
- Seven of the eight rooms have no room sound, on purpose: the kingdom has stopped, and only its music plays. The small chimes and clicks are still made in code.
- Engine wishes, none blocking: `design.md`, Engine requests.

## How to play it

On the dev server, `?play=the-tinker-and-the-stolen-tick`, or Subscribe in the Workshop preview. 35-50 minutes. Codes: `OVERBRIDGE`, `COUNTING`, `HOMEWARD`.

## For the trailers

1. The opening, 4 s: the fair stops, everybody caught mid-step under the sunset.
2. The bridge, 4 s: Jory comes down the path to the green water, and the shape under the arch turns out to be a troll nursing his jaw.
3. The bell loft, 3 s: Jory out along the beam beside the great bell, the boards sagging under him.

<details><summary>Walkthrough (spoilers)</summary>

Every step, in order: [`walkthrough.md`](walkthrough.md).

</details>
