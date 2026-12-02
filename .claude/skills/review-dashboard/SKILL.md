---
name: review-dashboard
description: Run the five-persona review panel on every showcase scenario (The Harvest, Tilly and the Attic Door, Isolation), save each review as data under reviews/, and refresh the owner's progress dashboard (one column per scenario, each persona's score, the improvements that would raise it, and what stands between it and a green light). Use when the owner asks for the review dashboard, a progress report across scenarios, or "where are we".
---

# Review dashboard

The owner wants to see, at a glance, how close each showcase scenario is to their completion bar, and what to work on
next. This skill runs the review panel on each scenario, saves the results as data, and refreshes one dashboard.

**The completion bar (green):** every one of the five personas says "ready for a human", and the Critic scores it at
least 8 out of 10. Yellow: playable, but held back by something only the owner can supply (a picture, a recording).
Red: anything else.

## 1. Which scenarios

The showcase set, in this order: `the-harvest`, `tilly-and-the-attic-door`, `isolation`. **The Harvest's scope is the playable opening and the first floor only** (the owner's call): its reviews and fixes stop at the vent; the maze and beyond are out of scope until the owner says otherwise. A scenario whose
`reviews/<id>/latest.json` is newer than its last commit under `scenarios/<id>/` doesn't need a new run (nothing
changed since); say so and reuse it, unless the owner asked for a fresh run.

## 2. Gather what a player sees (per scenario)

The panel reviews what a player sees, never the agent's opinion. For each scenario, with the dev server running
(`cd client && npm run dev`):

- **A playthrough log with screenshots** of the winning route: `scenarios/<id>/scripts/playthrough/play.cjs` if the
  scenario has one (Isolation), else the scenario's own harness (The Harvest: `scripts/playthrough/run-all.cjs` and
  `walkthrough.md`). A scenario with no harness gets one first: copy Isolation's `play.cjs`, `tour.cjs` and
  `audio_facts.py` and write its `route.json` and `tour.json`.
- **A tour**: every room in every state, every person and pose, every death and the win.
- **The script dump**: every line with its location and conditions, and the scenario's `design.md`.
- **The audio facts**: every file, where it plays, length, measured loudness.

## 3. Run the panel

Five sub-agents in parallel, each with fresh eyes and only the material above (method: the agent guide,
`.claude/skills/scenario-builder/SKILL.md`, "The Review Panel"):

| Persona | Judges |
| --- | --- |
| `critic` | Is it actually good: story, characters, writing, humour, pacing, the ending. No grade inflation. |
| `veteran` | Puzzle logic and fairness, clues before the need, deaths warned first, every obvious action answered. |
| `casual` | The first five minutes, knowing what to do next, hints, frustration, would they come back. |
| `builder` | Does it showcase the engine, is the package clean, could they build something like it, what tools are missing. |
| `art_sound` | One consistent look, animation, sound in every room, loudness, placeholders, and above all whether every sprite looks natural in its space (scale, perspective, contact with the floor, light, occlusion). Sprites the space still needs are listed as owner asks with their complete prompts. |

Ask each for **exactly this JSON** (and nothing else), so the dashboard can read it:

```json
{
  "persona": "critic",
  "score": 6.5,
  "potential": 8.5,
  "ready": false,
  "verdict": "One line: would this persona recommend it to a human today, and why not.",
  "improvements": [
    { "title": "Give Preacher an ending", "detail": "Where, what to change, the draft line.", "gain": 0.8, "effort": "S", "needs_owner": false }
  ]
}
```

`score` and `potential` are out of 10. `potential` is what the scenario would score after the listed improvements.
`gain` is each improvement's own share of the difference. `effort` is S (an hour), M (a session) or L (several
sessions). `needs_owner` is true only when the owner must supply something (a re-generated picture, a recording):
then `detail` holds the complete runbook step.

## 4. Save the results

Write `reviews/<id>/latest.json`, and copy it to `reviews/<id>/<YYYY-MM-DD>.json` so progress shows over time:

```json
{
  "scenario": "isolation",
  "title": "Isolation",
  "date": "2026-12-02",
  "commit": "<short hash reviewed>",
  "round": 1,
  "status": "red",
  "why": "Two or three sentences: what holds it back from green.",
  "personas": [ ...the five persona objects above, in the order critic, veteran, casual, builder, art_sound... ],
  "next": [ "The three highest-value improvements across all personas, best first" ],
  "owner_asks": [ "Each thing only the owner can supply, as a complete runbook step" ]
}
```

`status` follows the completion bar: green when all five `ready` and the critic's `score` is 8 or more, yellow when
the only blockers have `needs_owner`, red otherwise. Commit the reviews with a one-line summary of the scores.

## 5. Refresh the dashboard (it is live: update it as you go, not only at the end)

The dashboard is the Data artifact **Adventure Progress**, https://claude.ai/artifact/FcnzYmZbEUNZL5xKTbiyAR. Its page
reads four collections of saved rows, written with the `ArtifactData` tool (`url` above), so the owner sees work as it
happens:

- `data/progress/scenarios/<id>`: `{order, title, light: green|yellow|red|none, state: processing|done|queued,
  step: 0-5 (Built, Script audit, Round 1, Round 2, Round 3, Report), stage, why, next}`. Set `state: processing` and
  the `stage` the moment a scenario's run starts, and update it at every step.
- `data/progress/scores/<id>-<round>-<persona>`: `{scenario, round, persona, score, potential, ready, verdict}`.
- `data/progress/improvements/<id>-<round>-<persona>-<n>`: `{scenario, round, persona, title, detail, gain, effort,
  owner, status: open|in progress|fixed}`. Mark them fixed as fixes land.
- `data/progress/activity/<timestamp-ish id>`: `{at (ISO time), scenario, text}`, one row per event worth knowing.

Writes to an existing row need its `version` (read it first). The page itself (`files/index.html`) only changes when
the owner asks for a different view. It shows:

- a status light per scenario (green, yellow, red) with its `why`;
- a column per scenario: each persona's score against the bar, its potential, its verdict;
- within each column, the improvements sorted by `gain` per effort, the owner asks marked;
- the score history per scenario, so progress over time is visible;
- at the top: which scenario is closest to green, and the single highest-value next step for each.

Then tell the owner in two or three lines: each scenario's light and Critic score, and the one thing to do next.
