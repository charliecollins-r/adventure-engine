# Adventure Engine

[![CI](https://github.com/charliecollins-r/adventure-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/charliecollins-r/adventure-engine/actions/workflows/ci.yml)

Point-and-click adventures in the spirit of the early-90s classics, **played alone or together with up to three friends**, a cursor each, online over Steam. It is also **a platform for building them**: a whole adventure is one JSON file plus its pictures and sounds, with no code. Nine adventures ship with it, and every one is co-op out of the box.

**For builders:** **30 puzzle patterns**, **42 effects** and **24 conditions**, all documented, cover walking, dialogue, items and combinations, deaths with undo, timed danger, patrols, hiding, meters, cutscenes, keypads and rhythm puzzles. A validator checks every reference. A soft-lock search plays every reachable state of the game and proves it can always still be finished. Hand an AI agent the guides and a one-line theme, and it lays the foundation fast: rooms, puzzles, the JSON and a first version that can be won. Making it feel right is still people's work: playing it, judging the art and staging, and fixing what feels off, round after round. Finished adventures pack into one `.zip` and publish to the Steam Workshop behind those same checks.

<p align="center">
  <img src="docs/images/readme-hero.webp" width="860" alt="Five of the adventures side by side: Nell under the wing of her crashed plane in Follow the Water, Ida swimming over the Marguerite's bow, Dot towering over the mouse village in As Big as It Looks, Gus in the Blackmarsh chow hall, the keeper on Halfmoon Ledge's gallery in a gale" />
</p>

An adventure is a folder: an `adventure.json`, the room paintings, the sprite sheets and the sounds. The JSON holds every room, hotspot, item, puzzle, line of dialogue, death and ending. The engine reads it and plays it: click to walk, right-click to change the verb, pick things up, combine them, talk, hide, die, undo. The engine has no code for any particular game; the nine adventures below use nothing a new builder can't write in JSON.

```
adventure.json  +  backgrounds/  +  sprites/  +  audio/   =   an adventure
```

## Play together

Up to four people play the same adventure at once, each with their own cursor on the same screen. You see where your friends are pointing and what they would do there ("Cy · Look at big tree", "Bo · Look at the cub"). Every adventure works this way, including ones from the Workshop, and a builder writes nothing extra for it.

<p align="center">
  <img src="docs/images/readme-coop-game.webp" width="860" alt="Four players in Follow the Water's crash site, seen from the host's screen: three friends' cursors labelled Bo, Cy and Di, each showing the verb and the thing it points at, a chat line from Bo at the bottom left and the player list with the host's controls" />
</p>

- **Two ways to play.** *One driver*: one player clicks and the others point and suggest; the wheel can be passed, or asked for. *Everyone drives*: anyone can click. The host chooses in the lobby and can switch during the game.
- **A lobby on the Play page.** Invite Steam friends to the seats, suggest an adventure (the host sees "Cy likes this"), chat, and press **Begin for everyone**. A friend who joins late is taken straight into the game, and when the host leaves the game, everyone is back in the lobby together.
- **Chat in the game.** Press **T**, type, and press Enter. While you type, no key reaches the game.
- **Everyone sees the same game.** The host's game makes every decision: each move and each timed event. The other games replay it in the same order and check a fingerprint of the game state after each step. Puzzles, keypads, deaths and endings all happen for everyone at the same moment.
- **Over Steam, with no server of ours.** Messages go peer to peer through Steam lobbies. It runs today in the desktop app on Valve's test app, until the game has its own Steam ID. On one machine, `?lobby=host` and `?lobby=join&room=<name>` play it across browser tabs, for testing.

<p align="center">
  <img src="docs/images/readme-coop-lobby.webp" width="860" alt="The Play page as a four-player lobby: Ann (host), Bo, Cy and Di in the seat bar, Follow the Water chosen with Cy's suggestion tag, the One driver / Everyone drives switch, Begin for everyone, and the lobby chat" />
</p>

<p align="center">
  <img src="docs/images/readme-coop-four.webp" width="860" alt="The same moment on all four players' screens, side by side: the same room, the same line of dialogue and the same hero, each screen showing the other three players' cursors" />
  <br><sub>From a four-player test: the same moment on all four screens. Each player sees the other three cursors, each at half strength so their own stands out.</sub>
</p>

## Steam and the desktop app

The desktop app (`desktop/`, Windows build: `desktop/scripts/package-win.cjs`) plays the adventures, any adventure folder dropped beside it and the ones you subscribe to on Steam Workshop. Builders publish with `node tools/publish-workshop.mjs adventures/<id>` (validated, proven finishable and packed first). In a co-op lobby the host can choose a Workshop adventure too: each friend's app fetches it and Begin waits until everyone has the same version. The Workshop side is built and tested against stand-ins, and waits for its first run against Steam's servers; the store page and the game's own Steam ID are still to come ([the plan and what's built](docs/STEAM.md)). Everything you play is free; the one thing for sale is the **Supporter Pack**, a small Steam DLC that gives your pointer a pixel-art cursor set for every verb (Moonsilver), on your screen and on your friends' in co-op. It changes the look, never the play; choose it under **Cursors** on the menu or in the game's ☰ menu.

## How this was made

This is one person's project, built with AI coding agents and more than 80 hours of that person's own time: directing the work, playing every build, and sending it back until it was right. It was not typed into a prompt and shipped. AI got us most of the way there: the agents wrote the engine, the tools, these docs and the build scripts, and built the first version of each adventure. Then came the human part, and it took many rounds: the person chose the stories, made and picked the first games' pictures with Google Gemini from the agents' prompts (in the later games the agents made the pictures themselves through the Gemini API, and the person judged every one), chose the voices (ElevenLabs), supplied some of the music, and played every game through again and again, sending back what felt wrong: a hero standing on the furniture, a joke that landed flat, a scene that cut too soon, a death that came without warning. Each game's card in the app says how it was made.

The docs are written so an agent given a one-line theme can lay a solid foundation on its own: a winnable adventure with its rooms, puzzles and art prompts. That is the start, not the finish. Every adventure below began with an agent, and every one became a game people want to play only after people played it, iterated on it and gave it some love.

---

## Run it

You need Git and Node 20 or newer.

```bash
git clone https://github.com/charliecollins-r/adventure-engine.git
cd adventure-engine/client && npm install
npm run dev          # then open http://localhost:5173
```

The repository is about 1 GB (pictures and sound), so the clone takes a few minutes. On Windows, `client/public/adventures` is a symbolic link: clone with `git clone -c core.symlinks=true` after turning on Developer Mode, or clone inside WSL. If that path turns out to be a small text file, the games won't load.

<details>
<summary>Or hand the setup to your coding agent</summary>

```text
Please set up the Adventure Engine on this computer so I can play it in my browser. Work through these steps, fix what's missing as you go, and only ask me before installing system software or if something needs my password.

1. Check the tools. I need Git and Node.js 20 or newer (npm comes with Node). Run `git --version` and `node --version`. If Node is missing or older than 20, install the current LTS: on macOS with Homebrew (`brew install node`) or nvm, on Windows with `winget install OpenJS.NodeJS.LTS`, on Linux with nvm or the distro's NodeSource package. Python and ffmpeg are NOT needed just to play.

2. Get the code. Clone https://github.com/charliecollins-r/adventure-engine (the default branch, `main`, has the latest games). The repository is large (about 1 GB, mostly pictures and sound), so the clone takes a few minutes. If GitHub asks for access, the repository may be private: tell me, and I'll get access from its owner.
   - Windows only: the project uses symbolic links (client/public/adventures points to ../../adventures). Clone with `git clone -c core.symlinks=true ...` after turning on Developer Mode (Settings → System → For developers), or clone inside WSL. If client/public/adventures turns out to be a small text file instead of a folder link, the games won't load: fix the link.

3. Install and start. In the `client` folder run `npm install`, then `npm run dev`. Leave the server running.

4. Check it works. Open http://localhost:5173 in a browser. I should see a splash screen with a painted gallery; a click opens "Play an adventure" and "Build your own", and the Play page shows a row of adventure cards. If the cards are missing or a game won't load, look at the terminal and the browser console and fix the cause (the usual one is the adventures link in step 2).

5. Tell me how to start it again next time: open a terminal in the project's client folder and run `npm run dev`, then open http://localhost:5173.
```

</details>

The app opens on a title screen over a painted gallery. Click once, then pick **Play an adventure** (the adventures in one row of cards, on your own or with up to three friends) or **Build your own** (two ways to build, what the engine can do with clips from the games, and the guides). **Load an adventure file** on the Play page opens a package someone sent you, or drop the `.zip` on the page.

<p align="center">
  <img src="docs/images/readme-splash.webp" width="32%" alt="The title screen: Adventure Engine over the painted gallery" />
  <img src="docs/images/readme-doors.webp" width="32%" alt="The main menu: Play an adventure and Build your own" />
  <img src="docs/images/readme-build.webp" width="32%" alt="The Build page: start with an agent and a one-line idea, or write it yourself" />
</p>

<p align="center">
  <img src="docs/images/readme-play-page.webp" width="760" alt="The Play an adventure page: the Supporter Pack banner and the seats along the top, Choose an adventure, then a row of cards (Follow the Water, The Wreck of the Marguerite, The Light at Halfmoon Ledge, and Blackmarsh Supermax coming into view) and the Steam Workshop tile" />
</p>

---

## The adventures

Nine adventures ship with the engine, each a different kind of game, listed here in the order the Play page shows them. Every one is free. All but Tilly (a game for young children) are pitched at grown-up adventure players: real puzzles and fair deaths, each warned first, with Undo or a checkpoint back.

<p align="center">
  <img src="docs/images/readme-play-follow-the-water.webp" width="49%" alt="Follow the Water in play: Nell sitting under the wing of her crashed Cub in the jungle, with a subtitle along the bottom" />
  <img src="docs/images/readme-play-wreck-of-the-marguerite.webp" width="49%" alt="The Wreck of the Marguerite in play: Ida in her brass diving helmet in the sunken liner's stair hall, the skipper's portrait beside his radio line" />
  <img src="docs/images/readme-play-as-big-as-it-looks.webp" width="49%" alt="As Big as It Looks in play: Dot the postwoman towering over the mouse village under the hedge, a mouse at her boots" />
  <img src="docs/images/readme-play-halfmoon-ledge.webp" width="49%" alt="The Light at Halfmoon Ledge in play: the keeper in the lamp room, rain on the glass and the sea beyond" />
</p>

<a href="adventures/follow-the-water/"><img src="adventures/follow-the-water/covers/cover.webp" width="200" align="right" alt="Follow the Water cover" /></a>

**Follow the Water** (`follow-the-water`): *Water, fire, get found: a crash in the jungle, solved the way survival schools teach it.* A fifteen-screen pixel-art adventure, 40-60 minutes: a 1953 mail pilot down in the Maya Mountains, an old chicle tapper, a capuchin with her signal mirror, a spring pool, a Maya ruin and its old reservoir (with a crocodile, and a way across for the patient), and a river somewhere downhill. Every trick is real jungle practice (termite-nest tinder, a green-bamboo pot, a liana hand line, fatwood torches, white smoke and a signal mirror); thirst is a lesson (once she has boiled water and drunk it, it's solved) and tiredness a meter for good, with food she can name in most clearings and a few look-alikes she can't; the jungle has its own ways to kill her. Its pictures were all generated by an AI agent through the Gemini API, and most lines are voiced (686 of 808; the newest lines and the answers to a wrong item are captions until their takes). The jungle, the water and the old stones each have a recorded theme, made with ElevenLabs Music from a direction a person chose.

<br clear="right"/>

<a href="adventures/wreck-of-the-marguerite/"><img src="adventures/wreck-of-the-marguerite/covers/cover.webp" width="200" align="right" alt="The Wreck of the Marguerite cover" /></a>

**The Wreck of the Marguerite** (`wreck-of-the-marguerite`): *Fifteen fathoms down, a drowned liner holds the truth about the night she sank.* A nineteen-room pixel-art adventure, 45-60 minutes: in 1922 a salvage diver's apprentice in a brass helmet goes down to a liner sunk on a reef in 1901, for the daughter of the engineer who was blamed for it, before a rival crew blasts the hull at dusk. She walks the bottom in weighted boots and floats with them off, keeps an eye on her air, hides from the rival diver on the decks, opens the purser's safe and taps S-T-O-P in Morse on the hull. Its pictures were all generated by an AI agent through the Gemini API, and nearly every line is voiced (974 of 1,075), by a cast a person chose. Its music is still a stand-in made by code.

<br clear="right"/>

<a href="adventures/halfmoon-ledge/"><img src="adventures/halfmoon-ledge/covers/cover.webp" width="200" align="right" alt="The Light at Halfmoon Ledge cover" /></a>

**The Light at Halfmoon Ledge** (`halfmoon-ledge`): *The lamp is dark, a gale is rising, and a schooner is making for the ledge.* A four-screen pixel-art puzzle, 15-25 minutes: an old keeper on the 1890s Maine coast climbs from his room past the watch room to the lamp room and the gallery outside, and has to trim, fit, fill and light the lamp before the schooner hits the ledge. Its pictures were all generated by an AI agent through the Gemini API, with no person in the picture loop; every line is voiced but three answers to two items tried together (435 of 438), and its music is a keeper's sea-song made for it with ElevenLabs Music, from a direction a person chose.

<br clear="right"/>

<a href="adventures/blackmarsh/"><img src="adventures/blackmarsh/covers/cover_collage.webp" width="200" align="right" alt="Blackmarsh Supermax cover" /></a>

**Blackmarsh Supermax** (`blackmarsh`): *Sixty days in the Hole, a guard with debts, and an old man down the toilet pipe.* A prison break in 1990-style VGA pixel art, 1.5-2 hours: a cell, the yard, the showers and the chow hall. Notes passed through the pipes, a guard with debts, a day-and-night loop and a drone drop in the pines; 34 points and eleven ways to die. Agents built its foundation from one prompt, and many rounds of play and polish with a person made it the game it is; most lines are voiced (1,595 of 1,986; the hints and many answers to a wrong item are captions). Its music is still a stand-in made by code.

<br clear="right"/>

<a href="adventures/tilly-and-the-attic-door/"><img src="adventures/tilly-and-the-attic-door/covers/cover.webp" width="200" align="right" alt="Tilly and the Attic Door cover" /></a>

**Tilly and the Attic Door** (`tilly-and-the-attic-door`): *Grandpa's cocoa is ready, but the attic door is one of his puzzles.* A one-room escape for young children, 10-20 minutes, with no deaths. A magnet and a yo-yo fish a key out of a crack in the floor; Grandpa's drawing holds the colour code for the round door; six secret giggles hide in the room. An agent built the first playable draft from one sentence; the pictures, the staging and the polish took many rounds with a person. Nearly every line is voiced, Grandpa's too (182 of 217; the answers to a wrong item are captions).

<br clear="right"/>

<a href="adventures/as-big-as-it-looks/"><img src="adventures/as-big-as-it-looks/covers/cover.webp" width="200" align="right" alt="As Big as It Looks cover" /></a>

**As Big as It Looks** (`as-big-as-it-looks`): *A postwoman, a shy giant, and a valley where everything is exactly as big as it looks.* A four-screen pixel-art storybook, 10-20 minutes: Dot has one letter, for a shy giant on the farthest hill, and every puzzle is her size. Too small to reach an apple until she steps back and pinches it off the tree between finger and thumb; a giant among the mice, who pulls the acorn out of their chimney; small enough to row a walnut shell; and, from the right spot on the path, just big enough to post a letter in a giant's door. The engine draws each size as fresh pixel art (sprite-set `sizes`) and lets the floor say how big she is where she stands (`walk_area.zones`). An AI agent made all of it, the pictures through the Gemini API; a narrator reads the opening, the death cards and the last word of the win; everyone else speaks in subtitles.

<br clear="right"/>

<a href="adventures/moon-in-the-millpond/"><img src="adventures/moon-in-the-millpond/covers/cover.webp" width="200" align="right" alt="The Moon Fell in the Millpond cover" /></a>

**The Moon Fell in the Millpond** (`moon-in-the-millpond`): *The Moon has fallen into the millpond with the hiccups, and a heron says she's his.* A four-room pixel-art fairy tale, 20-30 minutes: a millpond at midnight, a bee garden and a mill race, a sleeping miller and his nightcap, and a song to hum back to the Moon. An AI agent laid the foundation in under an hour, timed: the story, puzzles and code, the pictures through the Gemini API, five voiced payoff lines through ElevenLabs, and the music and sounds in code. Rounds of play and feedback since then redressed its heroine, added two rooms and real danger, and tuned it until it felt right.

<br clear="right"/>

<a href="adventures/the-harvest/"><img src="adventures/the-harvest/covers/cover_collage.webp" width="200" align="right" alt="The Harvest cover" /></a>

**The Harvest** (`the-harvest`): *A repair pilot is taken off a spacewalk by a living ship and wakes up in its specimen hold.* Painted science-fiction horror, 1-2 hours, and the hardest of the nine: a playable spacewalk, then the ship: the first floor, then the vents in three zones (the Outer Ducts, the Gut, where a colony lives off the ship, and the Purge Core), and a drop pod home. 39 rooms and close-ups, 141 points. Playable from the spacewalk to the end; the first floor is partly voiced, and past it there are subtitles until the maze and the ending get their voices.

<br clear="right"/>

<a href="adventures/wren-and-the-frozen-flame/"><img src="adventures/wren-and-the-frozen-flame/covers/cover.webp" width="200" align="right" alt="Wren and the Frozen Flame cover" /></a>

**Wren and the Frozen Flame** (`wren-and-the-frozen-flame`): *A young dragon's flame has gone out, and nobody can say why.* A cozy three-room puzzle, 15-20 minutes, and the first community adventure: it was built outside the project. A player gave the Build page's agent prompt to an AI agent, barely steered it, and sent back the package: a solid foundation that passed the validator and the soft-lock proof as received. The love came after: its pictures were redrawn as pixel art to match the others, its rooms made richer and warmer, and its card given a cover of its own.

<br clear="right"/>

**How they are reviewed.** Each build is played start to finish by a panel of six AI-played reviewers (critic, player, designer, director, polish lead, builder; until Dec 20 2026 twelve personas, consolidated so each round costs about half as much and checks as much), who score it out of 10 and list what would raise it. The agents fix what they can between rounds; the owner supplies the pictures and voices only a person can. A game is finished when every reviewer scores it 9 or more. On Dec 20 2026 three were there and pushing on toward a 9.5 average: The Light at Halfmoon Ledge (9.47 after 18 rounds), Follow the Water (9.46 after 16) and The Wreck of the Marguerite (9.18 after 9). Blackmarsh stood at 8.52 after 21 rounds. The other five were last scored by the older, larger panel: Tilly 8.91, the Millpond 8.68, As Big as It Looks 8.63, The Harvest 7.80 and Wren 7.32. Every round's scores and findings are saved in [`reviews/`](reviews/), and [`tools/make-readme-panel.py`](tools/make-readme-panel.py) draws this chart of the first four from them.

<p align="center">
  <img src="docs/images/readme-panel.svg" width="860" alt="The review panel round by round for Follow the Water, The Wreck of the Marguerite, The Light at Halfmoon Ledge and Blackmarsh Supermax: each average score rising toward the bar of 9 (now 9.46, 9.18, 9.47 and 8.52), with the spread from the lowest reviewer to the highest; and the six reviewers: critic, player, designer, director, polish lead, builder" />
</p>

Each adventure folder holds its design doc and the scripts that generate its `adventure.json`; `scripts/make.py` rebuilds, checks and proves it, and `scripts/playthrough/route.json` is its winning route, replayed in CI. The Harvest and Blackmarsh have a `FEATURES.md` that maps each moment to the schema section and script behind it; Blackmarsh and As Big as It Looks have a `walkthrough.md` generated from their winning routes.

### Playing

| Input | Does |
|---|---|
| Left-click | On a thing: act with the current verb (look, take, talk, go through). On open floor: walk there, whichever verb is up |
| Right-click | Cycle the verb: Look, Move, Hand, Talk (the cursor shows which); with an item in hand it only puts the item away |
| **1**-**4**, the mouse wheel, or a click on the verb chip | Pick a verb another way: 1 Look, 2 Move, 3 Hand, 4 Talk; the wheel steps both ways |
| Double-click a way out | Leave at once, without the walk to it |
| An item, then a thing | Use the item on it, or on another item to combine them |
| The **?** button | A hint: a nudge first, the answer if you ask again |
| Move the mouse over a thing | The cursor lights up and the thing's name shows |
| Hold **Tab** or Space | Show everything you can click |
| **I** | Keep the item strip open |
| **J** | The journal: every line shown, key lines pinned |
| **F** | Full screen |
| Click, Esc, Space or Enter | Skip the line being said |
| **Skip intro** | Skip the opening, and the hero's first words in the room it lands in |
| ☰ | Score, tips, the journal, **Controls** (this list), **Save game** and **Restore game**, **Enter a code**, the codes you've reached, **Cursors**, and **Menu**; Esc or a click outside closes it, and the game waits while it is open |
| After a death | **Undo** the last move, **Restore** a save, restart from the last checkpoint, or start again |
| **T** (playing together) | Chat with the other players |

Games save themselves as you go (an autosave on every room change, plus five slots of your own), so a card says **Continue**; once you've won it says **Play again** and keeps your best score.

Each game shows you a password at its milestones. Type it under **Code** on the game's card, or **Enter a code** in the ☰ menu, to start a fresh game from there.

### URL parameters

| Parameter | Does |
|---|---|
| `?play=<id>` | Start an adventure straight away (`follow-the-water`, `wreck-of-the-marguerite`, `halfmoon-ledge`, `blackmarsh`, `tilly-and-the-attic-door`, `as-big-as-it-looks`, `moon-in-the-millpond`, `the-harvest`, `wren-and-the-frozen-flame`) |
| `?view=<view-id>` | With `?play`, start in that view |
| `?skipIntro` | Skip the intro cinematic |
| `?password=<id>` | With `?play`, start from that `setting.passwords` state, as a player who typed its code |
| `?devSkip=<N>` | With `?play`, start from `setting.dev_skip` N's state, past the opening (route `start` steps use it) |
| `?dev` | Framed layout with the developer panel: jump to any view, inspect objects and sprites, run `setting.dev_skip` shortcuts |
| `?framed` | The framed layout without the panel (no full screen) |
| `?noPatrols` | Turn patrols off (used by the browser test suites) |
| `?debug` | Outline every hotspot without the developer panel |
| `?menu` | Open the menu without the splash |
| `?lobby=host` / `?lobby=join&room=<name>` | A co-op lobby between browser tabs on one machine (open the second tab with `join` and the same `room`) |
| `?docs=<guide>` | Read a guide in the app: `builder`, `schema`, `art`, `hotspots`, `agent`, `tools` |
| `/editor.html` | The visual editor (a separate page, not a parameter) |

---

## Build your own

There are two ways in, and both end in the same kind of folder. The in-app **Build your own** page shows both, with a map of every building block, effect and condition, and **See it in action**: a gallery of every puzzle pattern, effect and condition with a clip, still or diagram from the games and the JSON behind it.

**With your AI agent.** Point a coding agent at this repository and the agent guide, [`.claude/skills/adventure-builder/SKILL.md`](.claude/skills/adventure-builder/SKILL.md). It asks about your idea, plans the rooms and puzzles, builds a playable adventure with stand-in art and sound, proves it can be finished, then gives you a runbook: the picture prompts to run in an image tool and the voice lines to record. That is a great way to get the foundation working fast. Then the game needs you: play it, judge the pictures and the staging, say what feels off, and go round again until it feels hand-made. Every adventure here began with an agent and was finished that way; Wren and the Frozen Flame's foundation was built by a player's own agent from the Build page's prompt.

**By hand.** Start from a scaffold and edit the JSON. [ADVENTURE_BUILDER.md](ADVENTURE_BUILDER.md) walks you through it.

```bash
node tools/new-adventure.mjs my-adventure --title "My Adventure"   # a one-room adventure that validates and can be won
node tools/validate-adventure.mjs adventures/my-adventure/adventure.json
node tools/softlock-search.mjs adventures/my-adventure/adventure.json --goal win
```

`--template showcase` scaffolds a Python generator instead (`build_adventure.py` on the shared build kit), with stand-in art, sound and a runbook: the way the showcases are built.

An adventure is a folder:

```
adventures/my-adventure/
  adventure.json      the whole game: views, objects, items, puzzles, dialogue, sounds, endings
  backgrounds/       painted rooms (any resolution; 16:9 recommended)
  sprites/           sprite sheets for the hero, other characters and animated props
  items/             inventory icons
  closeups/          detail pictures
  audio/             room sound, music, effects, voice clips
  design.md          story, puzzle chain, art prompts (optional)
```

Add its id to [`adventures/manifest.json`](adventures/manifest.json) and it appears on the Play page. An adventure with no art yet still plays: each object is drawn as a labelled box until its picture arrives.

One interaction from Tilly's attic, a verb with its conditions and effects:

```json
{
  "verb": "hand",
  "when": [{ "type": "object_state", "object": "rocking_horse", "state": "has_yoyo" }],
  "then": [
    { "type": "message", "text": "I unhook my yo-yo from Pepper's ear. Sorry, Pepper.",
      "voice": "audio/voice/rocking_horse_2.mp3" },
    { "type": "add_item", "item": "yoyo" },
    { "type": "set_state", "object": "rocking_horse", "state": "no_yoyo" },
    { "type": "hide_object", "object": "yoyo_on_horse" },
    { "type": "add_score", "points": 2, "id": "yoyo" }
  ]
}
```

### Packaging and sharing

A package is one `.zip`: the adventure, every file it uses, its design doc and credits. The game opens it in the browser and plays it from memory. A Steam Workshop item is the same package, unzipped (`tools/publish-workshop.mjs`).

```bash
node tools/pack-adventure.mjs adventures/my-adventure                # → packages/my-adventure.zip (refuses if the validator finds an error)
node tools/check-package-in-browser.cjs packages/my-adventure.zip  # plays it from the package alone (dev server running)
```

Options such as `--compact-audio` and `--budget <MB>` can live in the adventure's `pack.json`. Details: [ADVENTURE_BUILDER.md → Packaging and Sharing](ADVENTURE_BUILDER.md#packaging-and-sharing).

### Guides

Every guide below can also be read inside the app with `?docs=builder`, `schema`, `art`, `hotspots`, `agent` or `tools`.

| Guide | For | What it covers |
|---|---|---|
| [ADVENTURE_BUILDER.md](ADVENTURE_BUILDER.md) | Builders | Start here: a first adventure step by step, then every feature with examples, packaging, and building a big adventure from scripts |
| [docs/ADVENTURE_SCHEMA.md](docs/ADVENTURE_SCHEMA.md) | Builders and agents | The JSON reference: every field, condition and effect, and 30 puzzle design patterns |
| [docs/ART_GUIDE.md](docs/ART_GUIDE.md) | Builders and agents | Art that matches: prompt templates, blue-screen keying, sizing and placing sprites, editing a painting with masks, floor masks, pixel-art games |
| [docs/HOTSPOT_POSITIONING_GUIDE.md](docs/HOTSPOT_POSITIONING_GUIDE.md) | Builders | Image pixels to hotspot coordinates, with worked numbers |
| [docs/WALKABLE_AREAS.md](docs/WALKABLE_AREAS.md) | Anyone curious | The original click-to-walk design and its reasoning (historical: [ADVENTURE_SCHEMA → Walkable Areas](docs/ADVENTURE_SCHEMA.md#walkable-areas-click-to-walk) is the reference) |
| [Agent guide](.claude/skills/adventure-builder/SKILL.md) | AI agents | How an agent builds an adventure, from a one-room game to a showcase, and proves it. A small reference game ships with it: [`snowbound-observatory`](.claude/skills/adventure-builder/examples/snowbound-observatory/) |
| [tools/README.md](tools/README.md) | Builders and agents | Every tool and its usual command |
| [TECHNICAL_DEEP_DIVE.md](TECHNICAL_DEEP_DIVE.md) | Engine contributors | The engine's internals: `AdventureEngine`, the components, rendering |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Engine contributors | A one-page map of the system |
| [docs/STEAM.md](docs/STEAM.md) | Anyone | Steam: the desktop app, Workshop, four-player co-op and the Supporter Pack, what's built and what's left |
| [CLAUDE.md](CLAUDE.md) | AI agents working on the engine | The project's rules, current state and hard-won gotchas |
| [docs/HISTORY.md](docs/HISTORY.md) | Anyone curious | The build log, newest first |

---

## What the engine can do

Each item is a schema feature a builder switches on in JSON: 42 working effects and 24 working conditions (the in-app Build page counts them from the code). [What isn't built](#not-built-yet) is listed below.

- **Rooms and walking.** Click-to-walk on floors traced from masks, with exact shortest paths around furniture; perspective scaling; the hero arrives by the door he came through; walk cycles with footsteps per floor type; a Look at a small detail walks him close first; a double-click on a way out leaves at once. Close-ups, live camera feeds and monitors, a painted foreground that passes in front of him, pulsing and flickering light, particles (dust, sparks, shooting stars), a camera that pushes in.
- **Characters and voices.** Sprite sheets for everyone, with shadows, idle loops, poses and hiding poses, and small creatures that walk in as you arrive and run off when you reach for them. Any line can carry a voice clip, and its caption stays up as long as the voice does; the hero's mouth moves while he speaks, and so does everyone else's on their own lines; speakers get portraits; radio and telepathic lines look different; talk can be skipped line by line; a journal keeps every line.
- **Story.** Branching dialogue with conditional choices, mid-game cutscenes, a playable prologue, an intro cinematic, beats that wait for each other's voices (`sequence`), events on conditions or on the game clock, scores, and end cards whose parts depend on what the player did.
- **Puzzles.** Items, combinations, object states and flags; keypads with text, glyph or colour keys; a rhythm puzzle; hints that get more specific each time you ask; a one-click mode for young players.
- **Danger.** Patrols on a game clock that you hear coming and hide from, pursuers behind the walls, meters such as breath, cycles such as a camera's sweep, deaths with **Undo**, and checkpoints.
- **Passwords.** Console-style password codes for each milestone (`setting.passwords`).
- **Size and perspective.** A hero drawn at many sizes grows and shrinks smoothly as he walks toward or away from you, and the floor can say how big he is where he stands, for forced-perspective puzzles (As Big as It Looks).
- **Pixel art.** `setting.pixel_art` keeps hard pixels at any window size.
- **Playing together.** Co-op for up to four on every adventure, with no extra JSON: driver mode or everyone clicks, chat, and each player's cursor showing their verb or item.
- **Saves.** Autosave, five slots, Continue and Play again on the card.
- **Packages.** One `.zip` that plays from the repository, a web server or a file dropped on the page.

### Not built yet

- More puzzle widgets: dial, combination lock, toggle panel, sequence (specified in the schema, not drawn).
- The "killer AI" antagonist: specified, and its `killer_is` condition always returns false. Patrols and pursuers cover the danger the games need so far.
- `trigger_event` does nothing; condition-triggered events run on their own.
- On Steam: the game's own Steam ID and store page, the Workshop's first run against Steam's servers, a Workshop browser inside the app, a Publish button on the Build page, cloud saves and achievements.
- A tooling server (validation as a service, an editor API, save sync).

---

## Tools

All in [`tools/`](tools/README.md). The ones that matter most:

- **Validator** (`validate-adventure.mjs`): catches what parses but breaks play: unknown ids, missing files, off-screen pickups, a voice clip recorded for different words, a sprite lit brighter than its room. `--showcase` holds a game to the showcase bar.
- **Soft-lock search** (`softlock-search.mjs`): runs the real engine over every reachable game state and proves the game can always still be won, or names the move that made it unwinnable. Blackmarsh's last full proof covered about 21 million states in six segments.
- **Visual editor** (`/editor.html`): drag hotspots, place sprites, tune shadows, draw walkable floors and save them back.
- **Hotspot preview** (`preview-hotspots.mjs`): draws a room, or a new painting not yet installed, with every hotspot, sprite and floor on it; `--check` proves a floor.
- **Playthrough harness** (`tools/playthrough/`): plays the winning route in a real browser with a screenshot per step, photographs every room in every state, checks footsteps against the walk frames.
- **Puzzle graph**, **packager**, **pixel-art check**, **docs check**.
- **Sound from code**: `chiptune.py` renders music written as JSON with early sound-card FM voices; `sfx.py` makes stand-in effects and room sound.
- **advkit** (`tools/advkit/`): a tested Python kit for adventure build scripts: JSON helpers, sprite keying and edits, pixel grids, floor masks, voices and loudness, card covers.

<p align="center">
  <img src="docs/images/editor-floor.webp" width="760" alt="The visual editor: hotspots, sprites and the Floor tab over Follow the Water's spring pool, the hero previewed under the mouse" />
</p>

### Checks and tests

```bash
cd client && npx tsc -b              # type check (plain `tsc --noEmit` checks nothing here: project references)
cd client && npm test                # engine and client unit tests (Vitest)
node --test tools/test/*.test.mjs    # soft-lock search, validator lints, docs checks
python3 -m pytest tools/advkit       # advkit tests
cd desktop && npm test               # the desktop app's Steam, Workshop and store bridges, against stand-ins
node tools/check-docs.mjs            # the docs still match the schema
```

CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs these, the validator and the route checks on the adventures and the production build on every push and pull request. To contribute, see [CONTRIBUTING.md](CONTRIBUTING.md).

---

## How it works

Everything runs in the browser. A TypeScript state machine, `AdventureEngine`, loads the JSON, holds the game state, evaluates conditions and applies effects; it has no rendering and runs the same in Node, which is how the soft-lock search uses it. React components draw the rooms, sprites and overlays. Every asset URL goes through one resolver, so an adventure plays the same from `/adventures/<id>/`, another web server or a dropped package. No server is needed to play.

| Layer | Technology |
|---|---|
| Engine | TypeScript `AdventureEngine` (`client/src/engine/`) |
| Rendering | React 19 and CSS over the paintings; canvases for lighting and particles |
| Build | Vite 6, TypeScript 5.7, Vitest |
| Packages | `fflate` unzips packages in the browser |
| In-app guides | `marked` |
| Build scripts | Node 20+, and Python 3 with Pillow, NumPy, OpenCV and ffmpeg for art and sound; Playwright for the browser suites |

The pictures were made with Google Gemini, in the first games by a person from the agents' prompts and in the later ones by the agents themselves through the Gemini API, then keyed, scaled and placed by scripts. Voices and some sound effects come from ElevenLabs. The music is recorded in four of the games (Follow the Water, Halfmoon Ledge, Tilly and The Harvest) and made by code in the others, as most sounds are.

Playing together uses the same engine: the host's game decides every move and sends it to the others, whose engines replay it, with a fingerprint of the game state checked after each step so every screen stays in step. Over Steam the messages go peer to peer through Steam lobbies; no server of ours is involved.

## Repository layout

```
client/                 the game: React + TypeScript (Vite)
  src/coop/             playing together: the lobby, the host-decides protocol, chat, cursors
  src/engine/           AdventureEngine, the schema's types, walking geometry, passwords, tests
  src/components/       the player, game view, sprites, overlays, menus, journal, dev panel
  public/editor.html    the visual editor
  public/menu/          menu paintings, title theme and UI sounds
desktop/                the desktop app (Electron): Steam lobbies and peer-to-peer, the Workshop, the Supporter Pack
adventures/              the adventures (listed in manifest.json)
tools/                  validator, soft-lock search, packager, previews, playthrough harness, advkit, sound tools
docs/                   schema reference, art guide, hotspot and walking guides, architecture, build log
.claude/skills/         the agent guide (adventure-builder) and the review panel (review-dashboard)
reviews/                the review panel's scores, as data
```

---

## Roadmap

- [x] One JSON schema for a whole adventure: 42 working effects, 24 working conditions, 30 puzzle patterns
- [x] Walking, voices, cutscenes, dialogue, keypads, patrols, pursuers, meters, checkpoints, the journal, passwords
- [x] The validator, the exhaustive soft-lock search, the playthrough harness
- [x] An agent guide a fresh agent can build a winnable first version from, ready for people to play and polish
- [x] Packages that play from a single `.zip`
- [x] Saved games, passwords, and nine adventures on one Play page
- [x] Online co-op for up to four over Steam (on Valve's test app), driver mode, chat
- [x] The desktop app: Steam Workshop subscribe and publish behind the validator and the soft-lock proof (tested against stand-ins), the Supporter Pack's cursor set
- [ ] Every adventure to 9 out of 10 with every reviewer; The Harvest built only from engine features ([ENGINE_PURITY_PLAN.md](adventures/the-harvest/ENGINE_PURITY_PLAN.md)), its maze and ending voiced (one game, no acts)
- [ ] More puzzle widgets (dials, combination locks, toggles, sequences)
- [ ] The antagonist AI (`killer_is`), or retire it in favour of patrols and pursuers
- [ ] Steam release: the game's own Steam ID and store page, the Workshop's first real upload, cloud saves, achievements ([the plan](docs/STEAM.md))
- [ ] A tooling server (validation, editor API, save sync)

---

## Attribution

### Voices and AI-generated sound

[![Voices by ElevenLabs](https://img.shields.io/badge/voices%20by-ElevenLabs-black)](https://elevenlabs.io)

Voices and several sound effects were generated with **[ElevenLabs](https://elevenlabs.io)**.

- **The Harvest**: the pilot in "Brian – Deep, Resonant and Comforting", the Mission Control radio voice "Emily E. – Operator", the Keth-Vari in a voice designed for the game, the death cards in "Older Joe", the ten tutorial tips in "Silas – Weathered Villain", and several intro and death sound effects. Some of its early takes (the tutorial tips among them) were made on ElevenLabs' free plan, which requires attribution and allows non-commercial use only; they will be re-recorded on a paid plan before the release. The game shows "Voices and sound effects by ElevenLabs (elevenlabs.io)" on The Harvest's card (`metadata.credits`). File-by-file lists: `adventures/the-harvest/intro/audio/CREDITS.md` and `adventures/the-harvest/audio/CREDITS.md`.
- **Tilly and the Attic Door**: Tilly's voice "Aspyn" and Grandpa's "Frank Sullivan - Warm & Authentic", recorded on a paid plan.
- **Follow the Water**: Nell in "Jessica Anne Bogart", Don Tito in "Paul Urbina", the boatman in "Pedro" and the narrator in "David", from the ElevenLabs library, on a paid plan (the owner's casting, Dec 19 2026). Its area themes and its opening piece were made with ElevenLabs Music, the direction chosen by a person (Dec 19 2026); the cave and the finale keep music made by code.
- **The Wreck of the Marguerite**: Ida in "Emese", Teo in "Géza", Odile in "Nathalie", Anton in "Cyril", Sully in "Steve" and the narrator in "David", from the ElevenLabs library, on a paid plan (the owner's casting, Dec 19 2026).
- **The Light at Halfmoon Ledge**: the keeper, Amos, in "Grampa Werthers - Old & Cranky" (all his lines but three, the owner's casting, Dec 20 2026) and the narrator in "David", from the ElevenLabs library, on a paid plan. Its music (a sea-song and a gale piece for a small band) was made with ElevenLabs Music on a paid plan, the direction chosen by a person (Dec 20 2026); `adventures/halfmoon-ledge/audio/CREDITS.md` lists every file.
- **The Moon Fell in the Millpond**: Tamsin in "Emmaline - young British girl", the Moon in "Imogen - Warm & Professional British Storyteller", Sir Gideon in "Daniel - Steady Broadcaster" and the narrator in "David", on a paid plan.
- **As Big as It Looks**, **Tilly and the Attic Door** and **Wren and the Frozen Flame**: the narrator "David" reads their openings (and As Big as It Looks' death cards and the last word of its win), on a paid plan. One narrator reads every game's opening but The Harvest's.
- **Every death card** plays one shared sting, made with ElevenLabs sound generation on a paid plan (`tools/sounds/death_sting.mp3`).
- **Blackmarsh Supermax** (`blackmarsh`): Gus in "Jerry B.", Preacher in "Brother Wayne Hudson", and from the ElevenLabs library Dunleavy in "Rory", Kroll in "Admiral Action", Shoes in "Nate", Ruiz in "Virgo - Calm", Tank in "Coby", the CO in "Jim Coppertree" and the narrator (the opening, the death cards and the win's last word) in "David", recorded on a paid plan.

### Audio

- **Item pickup chime** (`item_pickup.wav`): [Synth glockenspiel bell item money gold coin pick up.wav](https://freesound.org/s/531175/) by ryusa — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pilot's helmet radio** (`intro/audio/radio_rock.mp3`, `radio_rock_out.mp3`): [rock music loop](https://freesound.org/s/470766/) by Prime45 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **The helmet radio tuning in and scrambling** (in `radio_rock.mp3` and `radio_rock_out.mp3`): [FM radio tuning](https://freesound.org/s/269702/) by MrAuralization — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The pod crash before the wake-up** (`intro/audio/v2/crash.mp3`): [custom_metal_crash_with_glass_debris_03022026](https://freesound.org/s/847085/) by Artninja — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Industrial ventilation** (`ambient_industrial.wav`, and the loop `ambient_industrial.mp3` made from it): Large ventilation system by kevp888 — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The Harvest's metal footsteps** (`audio/steps/metal_step_1..4.mp3`; also the source of `noise_clang.mp3`, `alarm.mp3` and `curator_steps.mp3`): [Metal Steps](https://freesound.org/s/208101/) by Phil25 — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **The Harvest's room-change door and its ship drone, Feeding Station and lab beds** (`door_open_close.mp3`, `ambient_ship_drone.mp3`, `ambient_feeding.mp3`, `ambient_lab.mp3`): synthesised for this project (`adventures/the-harvest/scripts/make_room_beds.py`) — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/). They replace recordings a commercial release can't ship (a CC BY-NC door, a lab bed and an earlier ship bed whose licences couldn't be shown), which have been deleted, as has the CC BY-NC "Stargazer" bed the menu and intro once played.
- **The win applause in Tilly and Blackmarsh Supermax** (`audio/win_applause.mp3` in each: under Blackmarsh's win sting by its `scripts/make_win_applause.py`, under Tilly's win music, the owner's "The Secret Round Door", by its `scripts/make_music.py`): [SW_DHBP_Applause_3](https://freesound.org/s/33564/) by jppi_Stu — License: [Attribution 4.0](https://creativecommons.org/licenses/by/4.0/)
- **The Harvest's footsteps in the Gut** (`adventures/the-harvest/audio/steps/soft_step_1..6.mp3`): [Rug Doll Footsteps](https://freesound.org/s/757485/) by IENBA — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Blackmarsh Supermax's night coughs** (`adventures/blackmarsh/audio/ambient_cell_night.mp3`): [Cough (3)](https://freesound.org/s/151217/) by OwlStorm — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)
- **Blackmarsh Supermax's yard fence** (`adventures/blackmarsh/audio/ambient_yard.mp3`): [shaking chain link fence vibration](https://freesound.org/s/571421/) by FartMuffin — License: [Creative Commons 0](https://creativecommons.org/publicdomain/zero/1.0/)

Synthesised stand-ins (music from `tools/chiptune.py`, effects and room sound from `tools/sfx.py` and the adventures' own scripts) were made for this project. Blackmarsh, Halfmoon Ledge, The Harvest, Tilly and the Marguerite each list every file in an `audio/CREDITS.md`.

---

## License

No license. Copyright © 2026 Charlie Collins, all rights reserved.

The source is public so people can read it, learn from it and get ideas for their own projects. That doesn't grant permission to copy, modify, redistribute or reuse the code, art, voices or music. The third-party sounds listed under Attribution keep their own licenses.
