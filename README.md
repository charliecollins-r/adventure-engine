# Adventure Engine [![CI](https://github.com/charliecollins-r/adventure-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/charliecollins-r/adventure-engine/actions/workflows/ci.yml)

Point-and-click adventures in the spirit of the early-90s classics, **played alone or with up to three friends**, a cursor each. It is also **a platform for building them**: a whole adventure is one JSON file plus its pictures and sounds, with no code.

<p align="center"><b><a href="https://adventureengine.charliecollins.me/">▶ Play in your browser</a></b> · eight adventures, free, nothing to install<br><sub>Co-op and the Steam Workshop run in the <a href="docs/STEAM.md">desktop app</a>, now in testing on Steam</sub></p>

https://github.com/user-attachments/assets/cee9dcc1-9611-431c-939b-292015982ec2

<p align="center"><sub><b>The trailer</b> · 60 s · Building your own has <a href="#build-your-own">its own trailer</a>.</sub></p>

<p align="center">
  <img src="docs/images/readme-hero.webp" width="860" alt="Five of the adventures side by side: Nell under the wing of her crashed plane in Follow the Water, Ida swimming over the Marguerite's bow, Dot towering over the mouse village in As Big as It Looks, Gus in the Blackmarsh chow hall, the keeper on Halfmoon Ledge's gallery in a gale" />
</p>

## Free, forever

**Playing, creating, publishing and sharing adventures will always be free. We will never sell gameplay advantages or put adventures behind a paywall.**

Free to build with and publish doesn't mean open source: the engine itself isn't free to copy or redistribute (see the [License](#license)). That covers:

- **Playing** every adventure, the ones that ship with it and the ones players make.
- **Building** with the engine, the tools and the guides. What you build is yours.
- **Sharing** on the Steam Workshop, and subscribing to anything there.
- **Playing together.** Co-op is never behind a paywall.

Should anything ever be for sale, it will be cosmetic only. To help with what it costs to keep going, the desktop app may offer optional cosmetics: the first, a cursor set, is being built, and other looks for the interface may follow. They change how things look for you and nothing else. No adventure, puzzle, multiplayer advantage or engine feature will ever be for sale.

## The adventures

Eight ship with the engine, all free, each a different kind of game. All but Tilly are pitched at grown-up adventure players: real puzzles and fair deaths, each warned first, with Undo or a checkpoint back.

| Adventure | The hook | Play time |
|---|---|---|
| [**Follow the Water**](adventures/follow-the-water/) | Water, fire, get found: a crash in the jungle, solved the way survival schools teach it. | 40-60 min |
| [**The Wreck of the Marguerite**](adventures/wreck-of-the-marguerite/) | Fifteen fathoms down, a drowned liner holds the truth about the night she sank. | 45-60 min |
| [**The Light at Halfmoon Ledge**](adventures/halfmoon-ledge/) | The lamp is dark, a gale is rising, and a schooner is making for the ledge. | 15-25 min |
| [**Blackmarsh Supermax**](adventures/blackmarsh/) | Sixty days in the Hole, a guard with debts, and an old man down the toilet pipe. | 1.5-2 hours |
| [**Tilly and the Attic Door**](adventures/tilly-and-the-attic-door/) | Grandpa's cocoa is ready, but the attic door is one of his puzzles. | 10-20 min |
| [**As Big as It Looks**](adventures/as-big-as-it-looks/) | A postwoman, a shy giant, and a valley where everything is exactly as big as it looks. | 10-20 min |
| [**The Moon Fell in the Millpond**](adventures/moon-in-the-millpond/) | The Moon has fallen into the millpond with the hiccups, and a heron says she's his. | 20-30 min |
| [**Wren and the Frozen Flame**](adventures/wren-and-the-frozen-flame/) | A young dragon's flame has gone out, and nobody can say why. | 15-20 min |

Screenshots, styles and every round's review scores: [the adventures page](adventures/README.md).

## Play together

Up to four people play the same adventure at once, each with their own cursor on one shared screen. You see where your friends are pointing and what they would do there ("Cy · Look at big tree"). Invite Steam friends into the lobby and press **Begin for everyone**; one player drives while the others point and suggest, or everyone clicks, and **T** opens chat.

The host's game makes every decision; the others replay it and check a fingerprint of the game state at each step, so puzzles, deaths and endings land on every screen at the same moment. It goes peer to peer through Steam lobbies, with no server of ours, and works for every adventure, Workshop ones included, with nothing extra for a builder to write. [More on co-op](docs/STEAM.md#part-3-co-op-up-to-four-cursors).

<p align="center">
  <img src="docs/images/readme-coop-game.webp" width="860" alt="Four players in Follow the Water's crash site, seen from the host's screen: three friends' cursors labelled Bo, Cy and Di, each showing the verb and the thing it points at, a chat line from Bo at the bottom left and the player list with the host's controls" />
  <br><sub>Four players in Follow the Water's crash site, from the host's screen: each friend's cursor carries their name and what a click would do.</sub>
</p>

## How it was made

Built by Charlie Collins, a staff engineer (ex-Zoom) who grew up on point-and-click adventures. I direct the AI agents, make the design calls, and play everything before it ships. It took more than 80 hours of my own time; nothing here was typed into a prompt and shipped. Every adventure went through the same loop:

1. **An agent lays the foundation.** Following the [agent guide](.claude/skills/adventure-builder/SKILL.md), an AI agent writes the story, rooms, puzzles and JSON, and a first version that can be won. The [validator](tools/README.md) checks every reference, and the soft-lock search walks every state the game can reach under the engine's own rules and checks it can still be won from each. That is exhaustive within its [stated assumptions](TECHNICAL_DEEP_DIVE.md#soft-lock-search-toolssoftlock-searchmjs) (patrols and pursuers off, timed cycles held on their first phase, among others), not a proof of every conceivable playthrough.
2. **A panel of AI reviewers plays it.** Six AI agents, each briefed as a different reviewer (Critic, Player, Designer, Director, Polish Lead and Builder), play the real game with a real mouse, start to finish, score it out of 10 and list what would raise it. Another agent fixes what they find, and a fresh AI panel plays it again. A game is ready when every reviewer scores 9 or more.
3. **People make it lovable.** Between rounds a person plays every build, judges the art and staging, chooses the voices and music, and sends back what feels wrong: a hero standing on the furniture, a joke that lands flat, a death with no warning. The panel finds problems; taste makes a game worth playing.

<p align="center">
  <img src="docs/images/readme-panel.svg" width="860" alt="The review panel round by round for all eight adventures, each average score rising toward the bar of 9 (now 9.47, 9.49, 9.42, 9.45, 8.91, 8.63, 8.68 and 7.32), with the spread from the lowest reviewer to the highest; and the six reviewers: critic, player, designer, director, polish lead, builder" />
  <br><sub>Every round's scores and findings are saved in <a href="reviews/"><code>reviews/</code></a>; <a href="tools/make-readme-panel.py"><code>tools/make-readme-panel.py</code></a> draws this chart from them.</sub>
</p>

Each game's credits, under About on its card, say who did what; [ATTRIBUTION.md](ATTRIBUTION.md) lists the voices, music and sound.

## Why I'm building this

I grew up on these games, and I want there to be many more of them. I also want making one to be within reach of anyone with a story to tell, whether or not they write code. Adventure Engine is funded by me, independently. It's not a business plan; it's the thing I most want to build.

It's also a test of how far one engineer can go by pairing solid engineering with AI agents. Agents do a great deal of the work here: engine features, first drafts of adventures, pictures and sound to iterate on, the tests and proofs that check every build, and much of these docs. But the product is the engine and the community around it, not a game generator. An agent lays the foundation; people make each adventure worth playing.

Where I'd like it to go, with no dates promised:

- A large library of free adventures, hundreds in time, from me and from independent builders, each credited to the people who made it.
- The Steam Workshop at the centre of it, now in testing, with co-op for every adventure on it.
- Where I can, paying independent builders to make more.
- Building tools that keep getting easier to pick up.
- A project that pays its own way without ever charging for play.

## Build your own

The builder's trailer: an agent lays the foundation, everything is plain JSON, and your taste makes it human.

https://github.com/user-attachments/assets/31281681-eaee-4479-8179-4a8507fdbb14

```
adventure.json  +  backgrounds/  +  sprites/  +  audio/   =   an adventure
```

**30 puzzle patterns**, **42 effects** and **24 conditions**, all documented, cover walking, dialogue, items and combinations, deaths with undo, timed danger, patrols, hiding, meters, cutscenes, keypads and rhythm puzzles. The engine has no code for any particular game: the eight above use nothing a new builder can't write in JSON. Here is one interaction from Tilly's attic (trimmed):

```json
{
  "verb": "hand",
  "when": [{ "type": "object_state", "object": "rocking_horse", "state": "has_yoyo" }],
  "then": [
    { "type": "message", "text": "I unhook my yo-yo from Pepper's nose strap. Sorry, Pepper.",
      "voice": "audio/voice/rocking_horse_2n.mp3" },
    { "type": "add_item", "item": "yoyo" },
    { "type": "set_state", "object": "rocking_horse", "state": "no_yoyo" },
    { "type": "add_score", "points": 2, "id": "yoyo" }
  ]
}
```

- **With your AI agent (start here).** Copy the prompt on the app's **Build your own** page into a coding agent, or point one at the [agent guide](.claude/skills/adventure-builder/SKILL.md). It plans the rooms and puzzles, builds a winnable version with stand-in art and sound, and hands you a runbook of picture prompts and voice lines. That gets the foundation working fast; then play it, judge it and go round again until it feels hand-made.
- **By hand.** Scaffold a one-room adventure that validates and can be won, then edit the JSON with [ADVENTURE_BUILDER.md](ADVENTURE_BUILDER.md):

```bash
node tools/new-adventure.mjs my-adventure --title "My Adventure"
node tools/validate-adventure.mjs adventures/my-adventure/adventure.json
node tools/softlock-search.mjs adventures/my-adventure/adventure.json --goal win
```

A finished adventure packs into one `.zip` and publishes to the Steam Workshop behind the same checks; players browse and subscribe to it inside the desktop app.

**Guides:** [Builder's guide](ADVENTURE_BUILDER.md) · [JSON reference](docs/ADVENTURE_SCHEMA.md) · [Art guide](docs/ART_GUIDE.md) · [Agent guide](.claude/skills/adventure-builder/SKILL.md) · [Tools](tools/README.md) · [All guides](ADVENTURE_BUILDER.md#the-guides). Each also reads inside the app (`?docs=builder`).

## Run it

```bash
git clone https://github.com/charliecollins-r/adventure-engine.git
cd adventure-engine/client && npm install
npm run dev          # then open http://localhost:5173
```

You need Git and Node 20+. The clone is about 1 GB, and Windows needs symbolic links: [CONTRIBUTING.md](CONTRIBUTING.md#run-it) has the details, a setup prompt for your coding agent, the checks CI runs and the repository layout.

---

[Controls](ADVENTURE_BUILDER.md#playing-controls-and-url-parameters) · [What the engine can do](ADVENTURE_BUILDER.md#what-the-engine-can-do) · [Contributing](CONTRIBUTING.md) · [Roadmap](CONTRIBUTING.md#roadmap) · [Steam](docs/STEAM.md) · [Build log](docs/HISTORY.md) · [Attribution](ATTRIBUTION.md) · [License](#license)

## License

Copyright © 2026 Charlie Collins, all rights reserved, with one permission for builders.

- **What you make is yours.** You may clone this repository and run its engine, tools and guides to make your own adventures, and share or publish them, on Steam's Workshop or anywhere else. You own your adventure: its story, puzzles, JSON, art, sound and writing.
- **The engine stays mine.** That permission doesn't cover redistributing the engine, the tools or the app themselves (copied or modified), or reusing the art, voices, music or writing of the adventures that ship with them. For anything this doesn't cover, ask.

The third-party sounds listed in [ATTRIBUTION.md](ATTRIBUTION.md) keep their own licenses.
