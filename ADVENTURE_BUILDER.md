# Adventure Builder Guide

> How to make a point-and-click adventure for this engine: one JSON file, your pictures and sounds, no programming.

<p align="center">
  <img src="docs/images/builder-spring-pool.webp" width="800" alt="Follow the Water: Nell at the spring pool in the jungle, the water and energy meters at the top left, her lighter in the item strip" />
  <br />
  <em>The room, the hero, the floor she walks on, the meters, the items, the dialogue and the puzzles are all declared in one JSON file. The showcases also use build scripts to line up their art and write that file; a game of your own needs neither.</em>
</p>

This guide takes you from an empty folder to a finished, shareable adventure. You never touch the engine's source: everything is in the JSON. Start with the [Quick Start](#quick-start--your-first-adventure), which builds a complete game (a room and a close-up of its desk) you can win in four moves; the rest of the guide is reference you dip into. The complete field-by-field spec is [docs/ADVENTURE_SCHEMA.md](docs/ADVENTURE_SCHEMA.md).

> **Building with an AI agent?** Hand a coding agent the [agent guide](.claude/skills/adventure-builder/SKILL.md) and a one-line theme, and it gets the foundation working fast: the rooms, the puzzle chain, this JSON, stand-in art and sound, and a version the soft-lock search proves can be won. That is the start, not the finish. Every adventure that ships with the engine began that way and then took many rounds of people playing it, judging the pictures and the staging, fixing what felt off and choosing the voices and music before it felt human, readable and lovable. Plan on that part: it is yours, and it is what players notice. Before you play it, an agent can review and polish it on its own against an independent review panel (the guide's "Dark Factory": every room, frame and click checked until the panel's bars hold), so your rounds go on taste, not on bugs.

---

## Table of Contents

Before the reference: [The Guides](#the-guides) · [What the Engine Can Do](#what-the-engine-can-do) · [Playing: Controls and URL Parameters](#playing-controls-and-url-parameters)

1. [Package Structure](#package-structure)
2. [Quick Start — Your First Adventure](#quick-start--your-first-adventure) (and the shipped adventures to learn from)
3. [The Four Verbs](#the-four-verbs)
4. [Coordinate System](#coordinate-system)
5. [Views](#views)
6. [Objects](#objects)
7. [Interactions](#interactions)
8. [Conditions Reference](#conditions-reference)
9. [Effects Reference](#effects-reference)
10. [Items & Inventory](#items--inventory)
11. [Item Combinations](#item-combinations)
12. [Navigation](#navigation)
13. [Visual Effects](#visual-effects)
14. [Audio](#audio)
15. [Phases](#phases)
16. [Win & Lose Conditions](#win--lose-conditions) · [Secrets for Replay](#secrets-for-replay)
17. [Advanced Features](#advanced-features): keypads, tutorial, dialogue, the character, walking, meters and hunters, [Words on Screen](#words-on-screen), [Poses and Staging](#poses-and-staging), [Endings](#endings), [Gentle Games and Pixel Art](#gentle-games-and-pixel-art), [Your Adventure's Card](#your-adventures-card), events, hints, status line, hiding
18. [Builder Tools](#builder-tools)
19. [Registration & Testing](#registration--testing)
20. [Packaging and Sharing](#packaging-and-sharing)
21. [Building a Big Adventure From Scripts](#building-a-big-adventure-from-scripts)
22. [Design Patterns](#design-patterns)
23. [Art Direction](#art-direction)
24. [Voiceover Narration](#voiceover-narration)
25. [Full Schema Reference](#full-schema-reference)

---

## The Guides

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

## What the Engine Can Do

Each item is a schema feature a builder switches on in JSON: 42 working effects and 24 working conditions (the in-app Build page counts them from the code). [What isn't built](#not-built-yet) is listed below.

- **Rooms and walking.** Click-to-walk on floors traced from masks, with exact shortest paths around furniture; perspective scaling; the hero arrives by the door he came through; walk cycles with footsteps per floor type; a Look at a small detail walks him close first; a double-click on a way out leaves at once. Close-ups, live camera feeds and monitors, a painted foreground that passes in front of him, pulsing and flickering light, particles (dust, sparks, shooting stars), a camera that pushes in.
- **Characters and voices.** Sprite sheets for everyone, with shadows, idle loops, poses and hiding poses, and small creatures that walk in as you arrive and run off when you reach for them. Any line can carry a voice clip, and its caption stays up as long as the voice does; the hero's mouth moves while he speaks, and so does everyone else's on their own lines; speakers get a talking-head portrait beside their line; radio and telepathic lines look different; talk can be skipped line by line; a journal keeps every line.
- **Story.** Branching dialogue with conditional choices, mid-game cutscenes, a playable prologue, an intro cinematic, beats that wait for each other's voices (`sequence`), events on conditions or on the game clock, scores, and end cards whose parts depend on what the player did.
- **Puzzles.** Items, combinations, object states and flags; keypads with text, glyph or colour keys; a rhythm puzzle; hints that get more specific each time you ask; a one-click mode for gentler games.
- **Danger.** Patrols on a game clock that you hear coming and hide from, pursuers behind the walls, meters such as breath, cycles such as a camera's sweep, deaths with **Undo**, and checkpoints.
- **Passwords and secrets.** Console-style password codes for each milestone (`setting.passwords`), and secrets for replay (`setting.secrets`): found when their conditions hold, counted on the win card, never needed to win.
- **Size and perspective.** A hero drawn at many sizes grows and shrinks smoothly as he walks toward or away from you, and the floor can say how big he is where he stands, for forced-perspective puzzles (As Big as It Looks).
- **Pixel art.** `setting.pixel_art` keeps hard pixels at any window size.
- **Playing together.** Co-op for up to four on every adventure, with no extra JSON: driver mode or everyone clicks, chat, and each player's cursor showing their verb or item.
- **Saves.** Autosave, five slots, Continue and Play again on the card.
- **Hover names.** With a mouse, anything clickable lights the cursor and shows its name (on by default; off for a whole game or one deliberate secret).
- **Packages.** One `.zip` that plays from the repository, a web server or a file dropped on the page.

### Not Built Yet

- More puzzle widgets: dial, combination lock, toggle panel, sequence (specified in the schema, not drawn).
- The "killer AI" antagonist: specified, and its `killer_is` condition always returns false. Patrols and pursuers cover the danger the games need so far.
- `trigger_event` does nothing; condition-triggered events run on their own.
- On Steam: the game's own Steam ID and store page, the Workshop's first run against Steam's servers (the in-app Workshop browser is built and waits for it; until then it previews our first Workshop adventure, The Tinker and the Stolen Tick, on the dev server), a Publish button on the Build page, cloud saves and achievements.
- A tooling server (validation as a service, an editor API, save sync).

---

## Package Structure

An adventure is a self-contained folder inside `adventures/`. Everything about your game lives in one place:

```
adventures/my-adventure/
├── adventure.json          # Game definition (required)
├── design.md              # Story/puzzle design doc (optional, but recommended)
├── backgrounds/           # Background images for each view
│   ├── main_room.webp     #   1920x1080 recommended, any resolution works
│   └── closet_closeup.webp
├── closeups/              # Detail images for show_closeup effect (optional)
│   └── safe_interior.webp #   Any resolution, shown in framed overlay
├── audio/                 # Ambient audio tracks (optional)
│   └── rain_loop.mp3      #   MP3/WAV/OGG supported, loops automatically
├── sprites/               # Character + object sprite sheets, transparent PNG (optional)
│   └── rusty_key.png      #   pixel-art world sprite, bottom-center anchored
└── items/                 # Item icons for inventory panel (optional)
    └── rusty_key.png      #   326x273 transparent PNG
```

Making the art (prompts, blue-screen keying, sizing, placement, icons, checking it in-game) is covered step by step in **[docs/ART_GUIDE.md](docs/ART_GUIDE.md)**. New adventures are VGA pixel art throughout, on a 480x270 grid like a 1993 adventure (rooms, characters, icons on one pixel grid), unless you choose painted rooms.

The engine discovers your adventure by its folder name and reads `adventure.json` from it. The engine itself needs no build step and no compilation: change `adventure.json`, refresh the browser, see the change.

> **Two ways to work**
>
> - **Hand-edited JSON** (small adventures: one to three rooms, a few dozen objects, little art to process). You edit `adventure.json` directly, as in the Quick Start below. Nothing to run but the validator and the soft-lock search.
> - **Generated** (showcase adventures such as Blackmarsh and Tilly). `scripts/build_adventure.py` writes `adventure.json`, scripts make every sprite and sound from raw pictures and recordings, and `scripts/make.py` rebuilds and re-proves everything in one command. Here nobody edits the JSON: edit the script, run it, refresh. Start one with `node tools/new-adventure.mjs <id> --generated`.
>
> Switch when you repeat yourself, when art comes from raw pictures that need keying and aligning, when the game has state you can't check by eye, or when several people or agents work on it. Switching costs little: a first `build_adventure.py` can load your hand-written JSON and write it back unchanged. See [Building a Big Adventure From Scripts](#building-a-big-adventure-from-scripts).

---

## Quick Start — Your First Adventure

Here is a complete adventure: a locked room and a close-up of its desk, with a key in the drawer. Find the key, unlock the door, get out.

Create `adventures/my-first-escape/adventure.json`:

```json
{
  "schema_version": "1.0",
  "metadata": {
    "id": "my-first-escape",
    "title": "My First Escape",
    "description": "You wake in a locked room. A desk sits in the corner. Find a way out.",
    "author": "your-name",
    "difficulty": "easy",
    "estimated_minutes": 2,
    "tags": ["tutorial", "escape"],
    "version": "1.0"
  },
  "setting": {
    "initial_view": "bedroom",
    "ambient_text": "A bare room. The door is locked from outside.",
    "room_style": {
      "background_color": "#1a1a2e",
      "wall_color": "#16213e",
      "floor_color": "#0f3460"
    }
  },
  "views": [
    {
      "id": "bedroom",
      "background_key": "bedroom",
      "background_file": "backgrounds/bedroom.webp",
      "objects": ["door", "desk", "window"]
    },
    {
      "id": "desk_closeup",
      "background_key": "desk_closeup",
      "background_file": "backgrounds/desk_closeup.webp",
      "objects": ["desk_drawer", "desk_lamp"],
      "back_label": "Step back from desk"
    }
  ],
  "flags": {
    "drawer_opened": "false"
  },
  "items": [
    {
      "id": "rusty_key",
      "name": "Rusty Key",
      "description": "An old iron key. It might fit a door.",
      "icon": "key",
      "examine": [
        {
          "verb": "look",
          "when": [],
          "then": [
            { "type": "message", "text": "Cold iron, slightly bent. Stamped on the bow: 'MASTER'." }
          ]
        }
      ]
    }
  ],
  "combinations": [],
  "objects": [
    {
      "id": "door",
      "name": "Wooden Door",
      "description": "A heavy wooden door. Locked from the outside.",
      "position": { "x": 100, "y": 200 },
      "size": { "width": 120, "height": 350 },
      "visual": { "color": "rgba(139, 90, 43, 0.3)", "label": "Door" },
      "initial_state": "locked",
      "initially_visible": true,
      "interactions": [
        {
          "verb": "look",
          "when": [{ "type": "object_state", "object": "door", "state": "locked" }],
          "then": [
            { "type": "message", "text": "A solid wooden door. The handle won't turn — locked from outside." }
          ]
        },
        {
          "verb": "look",
          "when": [{ "type": "object_state", "object": "door", "state": "unlocked" }],
          "then": [
            { "type": "message", "text": "The door is unlocked. Freedom awaits." }
          ]
        },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "door", "state": "locked" }],
          "then": [
            { "type": "message", "text": "You rattle the handle. Locked tight." }
          ]
        },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "door", "state": "unlocked" }],
          "then": [
            { "type": "game_over", "result": "win", "reason": "You pull the door open and step into the hallway. You're free." }
          ]
        },
        {
          "verb": "use_item",
          "item": "rusty_key",
          "when": [{ "type": "object_state", "object": "door", "state": "locked" }],
          "then": [
            { "type": "message", "text": "The key turns with a satisfying click. The door is unlocked." },
            { "type": "set_state", "object": "door", "state": "unlocked" },
            { "type": "remove_item", "item": "rusty_key" }
          ]
        }
      ]
    },
    {
      "id": "desk",
      "name": "Old Desk",
      "description": "A battered wooden desk against the wall.",
      "position": { "x": 600, "y": 400 },
      "size": { "width": 200, "height": 150 },
      "visual": { "color": "rgba(101, 67, 33, 0.3)", "label": "Desk" },
      "initial_state": "default",
      "initially_visible": true,
      "interactions": [
        {
          "verb": "look",
          "when": [],
          "then": [
            { "type": "message", "text": "A desk with a single drawer. There might be something inside." },
            { "type": "set_view", "view": "desk_closeup" }
          ]
        }
      ]
    },
    {
      "id": "window",
      "name": "Barred Window",
      "description": "A small window with iron bars.",
      "position": { "x": 400, "y": 150 },
      "size": { "width": 140, "height": 120 },
      "visual": { "color": "rgba(100, 140, 180, 0.2)", "label": "Window" },
      "initial_state": "barred",
      "initially_visible": true,
      "interactions": [
        {
          "verb": "look",
          "response": "Iron bars. No way through. You can see a garden outside — so close."
        },
        {
          "verb": "hand",
          "when": [],
          "then": [
            { "type": "message", "text": "You pull at the bars. They don't budge." }
          ]
        }
      ]
    },
    {
      "id": "desk_drawer",
      "name": "Desk Drawer",
      "description": "A wooden drawer.",
      "position": { "x": 400, "y": 450 },
      "size": { "width": 200, "height": 80 },
      "visual": { "color": "rgba(120, 80, 40, 0.3)", "label": "Drawer" },
      "initial_state": "closed",
      "initially_visible": true,
      "interactions": [
        {
          "verb": "look",
          "when": [{ "type": "object_state", "object": "desk_drawer", "state": "closed" }],
          "then": [
            { "type": "message", "text": "A drawer. Might be worth opening." }
          ]
        },
        {
          "verb": "look",
          "when": [{ "type": "flag_is", "flag": "drawer_opened" }],
          "then": [
            { "type": "message", "text": "The drawer is empty now." }
          ]
        },
        {
          "verb": "hand",
          "when": [
            { "type": "object_state", "object": "desk_drawer", "state": "closed" },
            { "type": "not_has_item", "item": "rusty_key" }
          ],
          "then": [
            { "type": "message", "text": "You slide the drawer open. Inside: an old iron key." },
            { "type": "set_state", "object": "desk_drawer", "state": "open" },
            { "type": "add_item", "item": "rusty_key" },
            { "type": "set_flag", "flag": "drawer_opened", "value": "true" }
          ]
        },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "desk_drawer", "state": "open" }],
          "then": [
            { "type": "message", "text": "The drawer is already open. Nothing else inside." }
          ]
        }
      ]
    },
    {
      "id": "desk_lamp",
      "name": "Desk Lamp",
      "description": "A dusty brass lamp.",
      "position": { "x": 700, "y": 200 },
      "size": { "width": 80, "height": 120 },
      "visual": { "color": "rgba(180, 160, 60, 0.2)", "label": "Lamp" },
      "initial_state": "off",
      "initially_visible": true,
      "interactions": [
        {
          "verb": "look",
          "response": "A brass desk lamp, coated in dust. The bulb looks intact."
        },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "desk_lamp", "state": "off" }],
          "then": [
            { "type": "message", "text": "Click. The lamp flickers on, casting warm light across the desk." },
            { "type": "set_state", "object": "desk_lamp", "state": "on" }
          ]
        },
        {
          "verb": "hand",
          "when": [{ "type": "object_state", "object": "desk_lamp", "state": "on" }],
          "then": [
            { "type": "message", "text": "Click. The lamp goes dark." },
            { "type": "set_state", "object": "desk_lamp", "state": "off" }
          ]
        }
      ]
    }
  ],
  "win_conditions": [
    {
      "id": "escaped",
      "description": "You escaped the room!",
      "conditions": [{ "type": "object_state", "object": "door", "state": "unlocked" }]
    }
  ]
}
```

### What just happened

- **`metadata`** — Who you are, what this game is. The title and description show on the adventure selection screen. Every adventure's card on the Play an adventure page is built the same way: the cover (and its hover loop), the title, `tagline` as a one-line, spoiler-free brief description, the tags, an **At a glance** row of `difficulty_rating` (1–10, shown as stars), `play_time` (a short range) and the points to earn (`setting.max_score`), and **Play**. Its **About** panel shows `description`, every tag, the secrets ever found and `credits`. No maker line and no "how it was made" (owner, Dec 20 2026). See ADVENTURE_SCHEMA → Metadata.
- **`setting`** — Which view the player starts in, atmospheric flavor text, fallback colors when no background image exists.
- **`views`** — Two screens: the bedroom and a desk close-up. Each lists which objects appear there.
- **`flags`** — Global state variables, as strings. Here `drawer_opened` is set when the drawer opens and read by the drawer's second Look. (An object state, like the drawer's `open`, would do the same job; a flag is for facts that belong to no one object.)
- **`items`** — Inventory objects the player can carry. The rusty key has an examine interaction for when the player inspects it from their inventory.
- **`objects`** — Everything clickable in the world. Each has a position, size, visual appearance, state, and a list of interactions.
- **`win_conditions`** — What triggers the victory screen. Here: unlocking the door.

**Check it.** Run `node tools/validate-adventure.mjs adventures/my-first-escape/adventure.json`. Until you add `backgrounds/bedroom.webp` and `backgrounds/desk_closeup.webp`, it reports them as missing files: either drop in two pictures, or delete the two `background_file` lines to play it with no art (each object is then drawn as a labelled box). Then `node tools/softlock-search.mjs adventures/my-first-escape/adventure.json --goal win` proves it can be won (5 states, 0 soft-locked, shortest win: LOOK desk, HAND desk_drawer, BACK, USE rusty_key ON door).

**Where to go next.** The adventures in `adventures/` (the five that ship are in `adventures/manifest.json`) are the worked examples for everything after this, and each one is built by scripts you can read. Five to start with:

| Adventure | What to learn from it | Start with |
|---|---|---|
| **Tilly and the Attic Door** (`adventures/tilly-and-the-attic-door/`) | One gentle room, no deaths: `simple_verbs`, a colour keypad, a pose (`play_pose`) for every physical action, talking mouths, a spoken opening, a celebrated win | `scripts/build_adventure.py` |
| **Blackmarsh Supermax** (`adventures/blackmarsh/`) | A four-room pixel-art prison break: a day loop on flags, `status_line`, `exit_hints`, portraits, hiding in a bunk, `fade_to_black`, deep item combinations, proof in milestones | `FEATURES.md`, `walkthrough.md`, `puzzle-graph.md` |
| **The Light at Halfmoon Ledge** (`adventures/halfmoon-ledge/`) | Four small screens done thoroughly: a threat you watch come closer (the schooner, stage by stage), a lamp with no manual, a hook and line made from two odd things, recorded music that turns with the story (`music_variants`), a cutscene, five warned deaths | `design.md`, `scripts/build_adventure.py` |
| **Follow the Water** (`adventures/follow-the-water/`) | The house style in 480x270 pixel art and the model opening: fifteen screens, Water and Energy meters, warned deaths staged on the hero where she stands, creatures that come and go (`enter`/`leave`), footsteps by floor | `design.md`, `scripts/build_adventure.py` |
| **The Wreck of the Marguerite** (`adventures/wreck-of-the-marguerite/`) | Two ways of moving with their own click box and shadow, a tether, a worn lamp, a rival on a patrol, checkpoints, a climax staged at marks in the recorded lines | `design.md`, `scripts/build_adventure.py` |

---

## Playing: Controls and URL Parameters

How a player plays every adventure (the ☰ menu's **Controls** entry lists the same keys in the game), and the URL parameters builders use to test.

| Input | Does |
|---|---|
| Left-click | On a thing: act with the current verb (look, take, talk, go through). On open floor: walk there, whichever verb is up |
| Right-click | Cycle the verb: Look, Move, Hand, Talk (the cursor shows which); with an item in hand it only puts the item away |
| Touch | A tap is a left-click; a tap on the verb chip (it always shows on a touch screen, Auto included) or a long press on the picture is the right-click |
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

The longer games show you a password at each milestone. Type it under **Code** on the game's card, or **Enter a code** in the ☰ menu, to start a fresh game from there. Four of the games also hide a few secrets, small curious deeds nobody needs to win; the win card says how many you found and leaves the rest as `???`.

### URL Parameters

| Parameter | Does |
|---|---|
| `?play=<id>` | Start an adventure straight away (`follow-the-water`, `wreck-of-the-marguerite`, `halfmoon-ledge`, `blackmarsh`, `tilly-and-the-attic-door`, `as-big-as-it-looks`, `moon-in-the-millpond`, `wren-and-the-frozen-flame`) |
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

## The Four Verbs

Players interact with the world through four verbs, as in the classic painted adventures of the early 90s:

| Verb | Cursor | What It Does | Default Fail Message |
|------|--------|-------------|---------------------|
| **Look** | eye | Examine visually. Always safe. No noise. | Shows the object's `description` field |
| **Move** | walking man | Navigate between rooms. Click nav hotspots. | "You can't go that way." |
| **Hand** | hand | Physical manipulation — push, pull, open, take, touch. | "You can't do anything useful with {name} right now." |
| **Talk** | speech bubble | Speak, listen, read aloud. | "Talking to {name} doesn't accomplish anything." |

There are no verb buttons. The player **right-clicks** the game view to cycle look → move → hand → talk (the default is look), and the cursor changes to show the active verb. The same choice has three more ways in, for trackpads and habits: the keys **1**-**4** (look, move, hand, talk; with `simple_verbs` 1 is the smart click and 2-5 the four), the **mouse wheel** (down is the next verb, up the one before; full-screen play), and a click on the verb chip. On a touch screen (a tablet, a phone) a tap is the click, the verb chip always shows (Auto included) so a tap on it changes the verb, and a long press on the picture is the right-click. **Ways out get a bigger touch area automatically**: on a touch screen a plain way out (one that can't kill, near the left, right or bottom edge, a `nav_` box, or a doorway with no item answers) reaches to its edge and is at least 96 units square, kept off every other clickable thing, shows a faint chevron, and one tap leaves by it under Look or Talk too while it is open (a Look that does more than speak, such as setting a flag, is kept). Keep exits near the edges of the picture ([ADVENTURE_SCHEMA → Verb Descriptions](docs/ADVENTURE_SCHEMA.md#verb-descriptions)). A right-click with an item in hand only puts the item away: the verb stays as it was. **Move on a thing that isn't a way out walks him over and says its own `move` line** if it has one that holds now (the oil butt that won't shift); with no Move of its own it only walks him to the spot. **A click on open floor walks him there whichever verb is up** (verbs are for things; a click off the floor still gets the verb's `empty` line; `setting.floor_click: "verb"` brings back the older rule where only Move walks). **A double-click on a way out leaves at once** (`setting.quick_exit`, on by default; `quick_exit: false` on a view keeps the walk where it is the tension): only the walk to the exit is skipped, so a gated exit still refuses and a staged walk out still plays. Rooms fade up in 0.9 s unless a view sets `enter_fade`. A pose the player has already watched once plays twice as fast the next time (`setting.pose_replay_speed`; `replay_speed: 1` on a `play_pose` keeps one at full length every time): nothing it does is skipped. Skip intro also skips the first room's `lock_input` lines (words only: every effect still lands), so keep nothing a player must know only in those lines. The fail messages above are one of several random variants per verb.

The verb in use also shows as a gold chip in the top-right corner that pulses when it changes (a click on it steps the verb). With a mouse, the cursor lights up over anything clickable and the thing's `name` shows beside it (`setting.hover_names`, on by default; an object's `hover: false` keeps one quiet, and `reveal: false` implies it), so give every object a name a player may read. The ☰ menu's **Controls** entry lists every key for the player; the menu closes on Esc or a click outside it (that click does nothing in the room), and a single player's game clock waits while it is open. Holding **Tab** (or Space) marks everything clickable in the room (gold dots; blue arrows on exits), and the ☰ menu has the same; it is on by default (`setting.hotspot_reveal: false` turns it off, an object's `reveal: false` keeps one secret).

### Using Inventory Items

There is no "Use" verb button. Instead:

1. Player clicks an item in their inventory panel (selects it)
2. Player clicks a world object
3. The engine automatically tries `use_item` with that item on that object
4. If no matching interaction exists, the player sees: "That doesn't seem to work."

In your JSON, define inventory-use interactions with `"verb": "use_item"` and `"item": "the_item_id"`.

While an item is selected, the cursor becomes that item: its `icon_file` picture (or its built-in `icon`), with a dark halo so it shows on any painting. Nothing to set up. A try that only gets a line (a fallback, or your own "that won't fit" answer) keeps the item in hand, so it can be tried on the next thing straight away, as in the classic games; a use that does something (sets a flag, gives or takes an item, changes a state or the room, plays a pose) puts it away. A right-click, a click on empty floor or a click on the item again puts it away.

### Verb Fallback

The engine tries `hand` first. If no interaction matches, it automatically retries with `take` — this ensures backwards compatibility with older adventure JSONs that used separate hand/take verbs.

### Every Click Gets Feedback

Even when an action does nothing, the player gets a line back, as in the classic adventures. You don't need to write fail interactions — the engine provides generic feedback for every verb. But you *can* override the generic message by writing a specific interaction for that verb+state combination.

---

## Coordinate System

All object positions use a **960x720 coordinate space** with origin at top-left. **Position** is the **top-left corner** of the hotspot rectangle, not its center.

```
(0,0) ─────────────────────── (960,0)
  │                               │
  │     960 x 720 design space    │
  │                               │
  │    Position = top-left corner │
  │    of the hotspot box          │
  │                               │
(0,720) ────────────────────── (960,720)
```

- **Background images** can be any resolution (1376x768 and 1920x1080 are common). The engine renders them with `object-fit: cover` to fill the 960x540 pixel viewport.
- **The viewport** renders at 960x540 pixels. The engine maps the 960x720 coordinate space to this viewport using `SCALE_X = 1.0` (no horizontal change) and `SCALE_Y = 0.75` (vertical compression).
- **Object positions** are the **top-left corner** of the hotspot box in the 960x720 space.
- **Object sizes** define the clickable area dimensions in the same 960x720 space.

### How Positions Actually Render

The engine positions hotspots as absolutely-positioned `<div>` elements inside the 960x540 viewport:

```
Rendered left  = position.x × 1.0     (no horizontal scaling)
Rendered top   = position.y × 0.75    (vertical compression)
Rendered width = size.width × 1.0
Rendered height= size.height × 0.75
```

**Example**: An object at `position: {x: 480, y: 360}` with `size: {width: 100, height: 80}` renders as a div at `left: 480px, top: 270px, width: 100px, height: 60px` inside the 960x540 viewport.

### Converting Background Image Coordinates to JSON Positions

This is the most common task: you have a background image and need to place a hotspot over a specific visual element. Here's the step-by-step process:

#### Step 1: Measure the pixel coordinates in your image

Open your background image in any image editor and find the **bounding box** of the area you want to make clickable. Record:
- The **top-left pixel** `(img_x, img_y)` of the region
- The **width and height** in pixels `(img_w, img_h)`

#### Step 2: Convert image pixels to the 960x720 coordinate space

The background image is rendered with `object-fit: cover`, which scales the image to fill the 960x540 viewport (may crop edges). The conversion depends on your image resolution:

**For 1376x768 images** (what Gemini draws for 16:9):
```
json_x = img_x × (960 / 1376)  ≈  img_x × 0.698
json_y = img_y × (720 / 768)   ≈  img_y × 0.9375
json_w = img_w × (960 / 1376)  ≈  img_w × 0.698
json_h = img_h × (720 / 768)   ≈  img_h × 0.9375
```

**For 1920x1080 images** (recommended resolution):
```
json_x = img_x × (960 / 1920)  =  img_x × 0.5
json_y = img_y × (720 / 1080)  ≈  img_y × 0.667
json_w = img_w × (960 / 1920)  =  img_w × 0.5
json_h = img_h × (720 / 1080)  ≈  img_h × 0.667
```

**General formula** for any image resolution `(IMG_W × IMG_H)`:
```
json_x = img_x × (960 / IMG_W)
json_y = img_y × (720 / IMG_H)
json_w = img_w × (960 / IMG_W)
json_h = img_h × (720 / IMG_H)
```

> **Important**: `object-fit: cover` may crop the image if its aspect ratio doesn't match 16:9. For 1376x768 (≈1.79:1) the match is nearly exact. For other ratios, the engine crops from edges — your measurements should account for any visible cropping.

#### Step 3: Round and validate

- Round all values to the nearest integer
- Verify `json_x + json_w ≤ 960` and `json_y + json_h ≤ 720`
- Be generous with size — a hotspot that's 10-20% larger than the visual element is better than one that's pixel-perfect but hard to click

#### Worked Example

Placing a hotspot over a broken pod in a 1376x768 background:

1. In the image editor, the broken pod occupies roughly pixels (265, 500) to (315, 540)
   - `img_x=265, img_y=500, img_w=50, img_h=40`

2. Convert using 1376x768 factors:
   - `json_x = 265 × 0.698 ≈ 185`
   - `json_y = 500 × 0.9375 ≈ 469`
   - `json_w = 50 × 0.698 ≈ 35`
   - `json_h = 40 × 0.9375 ≈ 38`

3. Final JSON:
   ```json
   "position": { "x": 185, "y": 469 },
   "size": { "width": 35, "height": 38 }
   ```

### Using Debug Mode to Verify Positions

The game has a **Debug Mode** button in the title bar that shows all hotspot boundaries:

- **Gold outlines**: Regular interactive objects
- **Red outlines**: Navigation hotspots (objects starting with `nav_`)
- **Labels**: Object names appear on hover in debug mode

**Workflow**: Set approximate positions → launch `npm run dev` → load the adventure → toggle Debug Mode → compare outlines to background art → adjust JSON values → refresh.

### Visual Editor

The engine includes a standalone **Visual Editor** at `/editor.html` (accessible when the dev server is running). It provides a more interactive workflow than Debug Mode:

- **Animated sprite rendering** — character and object sprites render with the same CSS technique as the game, so you see exactly how they'll look
- **Draggable hotspot boxes** — click and drag any hotspot box to reposition; use corner handles to resize
- **Draw new hotspots** — click and drag on empty background space to draw a new hotspot area
- **Character controls** — switch sprite sets (idle/walk/etc.), change facing direction, play/pause animation
- **Toggle overlays** — show/hide hotspot boxes and sprites independently
- **Live coordinate display** — mouse position shows both JSON coordinates (960×720) and screen coordinates
- **Export** — three export formats: human-readable change summary, JSON patch, and full view JSON with updated positions

**Editor workflow**: Load your adventure → navigate to a view → drag objects into position → switch to Character tab to preview sprite sets and facing → Export Changes → paste to Claude or apply manually.

### Positioning Tips and Common Mistakes

**Do:**
- Start with generous hotspot sizes (30-60 range), then shrink if overlapping
- Use debug mode early and often — don't guess positions blind
- For nav hotspots (doorways, passages), cover the entire visible opening plus a little margin
- For small objects (keyholes, switches), make the hotspot at least 25×25 so it's easy to click
- Keep notes on your image dimensions — the conversion factor changes with resolution

**Don't:**
- Don't assume positions are center-point — they are **top-left corner** of the hotspot box
- Don't forget the Y compression — an object at image Y=400 is NOT at JSON Y=400
- Don't place hotspots that extend beyond 960×720 — they'll render outside the viewport
- Don't mix up image pixel coordinates with JSON coordinates — always convert
- Don't make hotspots too small (under 20×15) — they become frustrating to click

### For AI Agents: Positioning Checklist

When generating or modifying object positions:

1. **Know the image resolution** — check the actual background file dimensions, don't assume 1920x1080
2. **Apply the correct conversion factor** — `960/IMG_W` for X, `720/IMG_H` for Y
3. **Position is top-left, not center** — the rendered div starts at `(x, y)`, not centered on it
4. **Validate bounds** — every `position.x + size.width ≤ 960` and `position.y + size.height ≤ 720`
5. **Check for overlap** — objects in the same view shouldn't have hotspots that significantly overlap
6. **Nav objects need generous sizing** — doorways should be easy click targets (80-200px wide typically)
7. **Test with debug mode** — if you can run the dev server, verify visually before finalizing

---

## Views

Views are the screens/locations in your game. A room, a close-up of a desk, a zoomed-in safe dial.

```json
{
  "id": "main_room",
  "background_key": "main_room",
  "background_file": "backgrounds/main_room.webp",
  "objects": ["door", "desk", "window", "painting"]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier. Referenced by `set_view` effects. |
| `name` | string | No | Display name, shown in gold at the bottom-right of the viewport. |
| `background_key` | string | Yes (schema) | Key for the background asset. The renderer only uses `background_file`. |
| `background_file` | string | No | Relative path to background image. Without this, objects render as colored rectangles (prototyping mode). |
| `background_fit` | `"cover"` \| `"contain"` | No | How the image fills the 960×540 viewport (default `cover`). |
| `objects` | string[] | Yes | IDs of objects visible in this view. An object can appear in multiple views. |
| `back_label` | string | No | If set, a "◀ label" button appears at the top-left and returns to the previous view. Used for close-up/detail views. |
| `character` | object | No | Where the player sprite stands in this view (see [Creating Sprite Sheets](#creating-sprite-sheets)). Omit it on close-ups. |
| `hints` | array | No | Progressive hints (see [View Hints](#view-hints)). |
| `ambient_audio` | string \| string[] | No | Overrides the adventure's ambient track(s) for this view; `[]` is silence (see [Audio](#audio)). |
| `ambient_lighting` | object | No | Pulsing light glows drawn over the background (see [Ambient Lighting](#ambient-lighting)). |
| `particles` | array | No | Shooting stars, twinkles, drifting motes, sparks, flashes (see [Particles](#particles)). |

### Close-up Views

Use close-up views to zoom into specific areas. The player navigates to a close-up via a `set_view` effect, and the `back_label` button returns them:

```json
{
  "id": "safe_closeup",
  "background_key": "safe_closeup",
  "background_file": "backgrounds/safe_closeup.webp",
  "objects": ["safe_dial", "safe_handle"],
  "back_label": "Step back from safe"
}
```

In the parent room, an object's `look` or `hand` interaction navigates to the close-up:

```json
{
  "verb": "look",
  "when": [],
  "then": [
    { "type": "message", "text": "You lean in for a closer look at the wall safe." },
    { "type": "set_view", "view": "safe_closeup" }
  ]
}
```

---

## Objects

Objects are everything the player can see and interact with — furniture, doors, switches, items on tables, environmental features.

```json
{
  "id": "painting",
  "name": "Oil Painting",
  "description": "An unsettling portrait in a heavy frame.",
  "position": { "x": 300, "y": 250 },
  "size": { "width": 120, "height": 100 },
  "visual": {
    "color": "rgba(60, 48, 32, 0.3)",
    "label": "Painting",
    "animation": "glimmer"
  },
  "initial_state": "hanging",
  "initially_visible": true,
  "hiding_spot": false,
  "interactions": [ ... ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier. Referenced in view `objects` arrays and by conditions/effects. |
| `name` | string | Yes | Display name shown on hover and in messages. |
| `description` | string | Yes | Fallback text when looking without a specific look interaction. |
| `position` | `{x, y}` | Yes | Top-left corner in 960x720 coordinate space. |
| `size` | `{width, height}` | Yes | Clickable region dimensions. |
| `visual.color` | string | Yes | Hotspot overlay color. Use `rgba()` with low alpha (0.2-0.35) for subtle tinting. |
| `visual.label` | string | Yes | Short label shown below the hotspot on hover. |
| `visual.animation` | string | No | `"glimmer"` for a subtle shimmer, `"pulse"` for gentle opacity pulsing. |
| `initial_state` | string | Yes | Starting state (e.g., `"locked"`, `"closed"`, `"default"`). |
| `initially_visible` | boolean | Yes | Whether visible at game start. Hidden objects can be revealed with `show_object` effects. |
| `visible_with`, `visible_when` | string, Condition[] | No | A part that goes with another: shown exactly while that object is shown (and `visible_when` holds), never by show/hide of its own. Blackmarsh's open slot follows the tray; Shoes's body follows his face while breakfast is in the slot. |
| `hiding_spot` | boolean | No | If `true`, the player can hide here (used with killer AI). Default `false`. |
| `fallbacks` | object | No | This thing's own catch-all lines per verb (`look`, `move`, `hand`, `talk`, `use_item`), `{object}` and `{item}` filled in; they win over the room's and the adventure's. See "Your hero's catch-all lines". |
| `interactions` | array | Yes | What happens when the player interacts. See [Interactions](#interactions). |

### Object States

Objects track state as a simple string. States are implicit — they exist by being referenced in conditions and effects. Common patterns:

- Door: `"locked"` → `"unlocked"` → `"open"`
- Container: `"closed"` → `"open"` → `"empty"`
- Switch: `"off"` → `"on"`
- Destructible: `"intact"` → `"broken"`

The engine doesn't interpret state names — it just stores and compares strings. Use whatever names make sense for your adventure.

---

## Interactions

Interactions define what happens when a player uses a verb on an object. They follow a simple pattern: **verb + conditions → effects**.

### Full Form

```json
{
  "verb": "hand",
  "when": [
    { "type": "object_state", "object": "door", "state": "locked" },
    { "type": "has_item", "item": "crowbar" }
  ],
  "then": [
    { "type": "message", "text": "You jam the crowbar into the frame and heave. The lock snaps." },
    { "type": "set_state", "object": "door", "state": "open" },
    { "type": "add_noise", "amount": 35 }
  ],
  "noise": 35
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `verb` | string | Yes | `"look"`, `"move"`, `"hand"`, `"talk"`, or `"use_item"` |
| `item` | string | Only for `use_item` | Which inventory item is being used |
| `when` | condition[] | No | All conditions must be true. Empty array or omitted = always matches |
| `then` | effect[] | Yes | Effects applied when this interaction fires |
| `response` | string | No | Shorthand: just show this text (alternative to `then` with a message effect) |
| `noise` | number | No | Noise generated (0-100). Default 0 |

### Response Shorthand

For simple look descriptions, use `response` instead of a full `then` array:

```json
{
  "verb": "look",
  "response": "A heavy wooden door. The handle is cold to the touch."
}
```

This is equivalent to:

```json
{
  "verb": "look",
  "when": [],
  "then": [
    { "type": "message", "text": "A heavy wooden door. The handle is cold to the touch." }
  ]
}
```

### Interaction Resolution Order

When the player uses a verb on an object, the engine evaluates interactions **in order** and takes the **first match**:

1. Filter to interactions matching the verb (and item, for `use_item`)
2. For each matching interaction, evaluate its `when` conditions
3. The **first** interaction whose conditions are ALL satisfied fires
4. If nothing matches, the engine shows a default fail message

**Put specific interactions before generic ones.** The engine takes the first match, so:

```json
[
  { "verb": "hand", "when": [{"type": "has_item", "item": "key"}], "then": [...] },
  { "verb": "hand", "when": [], "then": [{"type": "message", "text": "It won't budge."}] }
]
```

The specific "has key" interaction fires first when the player has the key. Otherwise, the generic "won't budge" catches everything else.

### Inventory Use Interactions

When a player selects an inventory item and clicks an object, the engine looks for a matching `use_item` interaction:

```json
{
  "verb": "use_item",
  "item": "wire_cutters",
  "when": [{ "type": "object_state", "object": "window", "state": "barred" }],
  "then": [
    { "type": "message", "text": "Snip. Snip. The wire mesh falls away." },
    { "type": "set_state", "object": "window", "state": "open" },
    { "type": "remove_item", "item": "wire_cutters" }
  ],
  "noise": 25
}
```

---

## Conditions Reference

Conditions gate when interactions, events, and phases fire. A `when` array is AND — all conditions must be true.

### Atomic Conditions

| Type | Fields | True When | Example |
|------|--------|-----------|---------|
| `flag_is` | `flag`, `value` | Flag equals value | `{"type": "flag_is", "flag": "door_unlocked", "value": "true"}` |
| `flag_not` | `flag`, `value` | Flag does NOT equal value | `{"type": "flag_not", "flag": "alarm_triggered", "value": "true"}` |
| `object_state` | `object`, `state` | Object is in named state | `{"type": "object_state", "object": "door", "state": "locked"}` |
| `has_item` | `item` | Player has item in inventory | `{"type": "has_item", "item": "rusty_key"}` |
| `not_has_item` | `item` | Player does NOT have item | `{"type": "not_has_item", "item": "rusty_key"}` |
| `view_is` | `view` | Player is on this view | `{"type": "view_is", "view": "main_room"}` |
| `not_in_view` | `view` | Player is NOT on this view | `{"type": "not_in_view", "view": "closet"}` |
| `object_visible` / `object_hidden` | `object` | That object is / is not shown now: `hide_object`, `visible_with` and `visible_when` all count. Gate words about who is there on it (a Look at a window names the face in it) | `{"type": "object_visible", "object": "shoes_face"}` |
| `phase_is` | `phase` | Current game phase matches | `{"type": "phase_is", "phase": "hunted"}` |
| `noise_above` | `threshold` | Noise level > threshold | `{"type": "noise_above", "threshold": 50}` |
| `noise_below` | `threshold` | Noise level < threshold | `{"type": "noise_below", "threshold": 20}` |
| `item_count` | `count` | Player has >= count items | `{"type": "item_count", "count": 3}` |
| `is_hiding` | — | Player is hiding | `{"type": "is_hiding"}` |
| `patrol_near` | `patrol` | That patrol is about to come into, or is in, the player's room | `{"type": "patrol_near", "patrol": "hunter_patrol"}` |
| `not_hiding` | — | Player is NOT hiding | `{"type": "not_hiding"}` |
| `widget_solved` | `widget` | A puzzle widget has been solved | `{"type": "widget_solved", "widget": "vault_lock"}` |
| `time_after` / `time_before` | `seconds` | The game clock (seconds of play) is at least / still under `seconds`. Events using it are checked as the clock runs | `{"type": "time_after", "seconds": 90}` |
| `meter_below` / `meter_above` | `meter`, `threshold` | A meter's value is below / above the threshold | `{"type": "meter_below", "meter": "breath", "threshold": 3}` |
| `cycle_is` | `cycle`, `phase` | A cycle is in that phase right now | `{"type": "cycle_is", "cycle": "camera_sweep", "phase": "away"}` |
| `patrol_active` | `patrol` | That patrol is mid-sweep anywhere | `{"type": "patrol_active", "patrol": "surge"}` |
| `pursuer_near` | `pursuer`, `threshold` | A pursuer is that many moves or fewer from reaching the player | `{"type": "pursuer_near", "pursuer": "curator", "threshold": 1}` |
| `checkpoint_is` | `value` | The saved zone start is this checkpoint | `{"type": "checkpoint_is", "value": "gut"}` |
| `killer_is` | `state` | Killer AI is in named state (planned: always false for now) | `{"type": "killer_is", "state": "searching"}` |

**Patrols (timed danger, no code).** A top-level `patrols` array makes a unit sweep a fixed route of rooms on the game clock: every `period` seconds it walks through each room in `stops` (its `enter`/`leave` seconds and a `path` to walk), warns the player `warn_seconds` before it comes into their room (a sound and a message), and runs `on_caught` if it finds them there and not hiding. Turn on `"setting": { "clock": { "show": true } }` so players can learn the rhythm. Every room on the route needs a way out or a hiding spot whose hiding interaction is gated by `patrol_near`. Full reference: ADVENTURE_SCHEMA → "Patrols and the game clock". To let players learn a sweep before they risk it, give them a **security feed**: a view with `cctv` shows the rooms on the route live, patrol included (ADVENTURE_SCHEMA → "Security feeds"); an object with `screen_feed` makes a painted monitor show its room live. A patrol's `warn_cue` (`{shake, color, seconds}`) jiggles the picture and pulses it faintly red with the warning sound; keep `notice_seconds` short (0.5–0.6), since the warning is the player's chance.

### Composite Conditions

For **OR** logic, use `any_of`:

```json
{
  "type": "any_of",
  "conditions": [
    { "type": "object_state", "object": "window", "state": "cracked" },
    { "type": "object_state", "object": "window", "state": "broken" }
  ]
}
```

For explicit **AND** (useful inside `any_of`):

```json
{
  "type": "all_of",
  "conditions": [
    { "type": "has_item", "item": "key" },
    { "type": "object_state", "object": "door", "state": "locked" }
  ]
}
```

Nesting is supported: `any_of` can contain `all_of` groups and vice versa. Keep nesting to 2 levels for readability.

---

## Effects Reference

Effects change the game world. They execute in order within a `then` array.

### Core Effects

| Type | Fields | What It Does |
|------|--------|-------------|
| `message` | `text`; `voice`?, `style`?, `static`?, `lock_input`?, `journal`?, `portrait`?, `position`?, `spoken`?, `about`? | Show a line. `about` names the object the line describes, so its full-screen subtitle keeps off it. `voice` plays a clip with it; `style` is `"radio"`, `"comms"` or `"telepathic"` (`static`, 0 to 1, degrades a radio line); `lock_input: true` ignores clicks while a must-hear line plays; `journal: true` pins it in the player's journal; `portrait` frames the speaker's face beside it; `position: "top"` puts the subtitle at the top of the picture. See [Words on Screen](#words-on-screen) |
| `random_message` | `messages` (string[]), `voices`?, `speaker`? | Say one random line from the array, as a `message` (`voices`: a clip per line, same order, `null` for a silent one) |
| `set_flag` | `flag`, `value` (or `add`) | Set a global flag; `add: 1` counts instead (a day number shown with `{flag:day}` in `setting.status_line`; never read a counter in a condition) |
| `set_state` | `object`, `state` | Change an object's state |
| `add_item` | `item` | Add item to inventory |
| `remove_item` | `item` | Remove item from inventory |
| `transform_item` | `item`, `into` | Replace one inventory item with another |
| `set_view` | `view`, `at`?, `sound`?, `walk_in`? | Navigate to a different view (`sound`: this move's transition sound, `null` = silent; `walk_in: false`: he appears standing at `at` instead of walking in) |
| `add_score` | `points`, `id`?, `bonus`? | Award points (once per `id`). Set `setting.max_score` to show "Score: x of max". `bonus: true`: an extra off the main path, counted apart from the score and `max_score` and shown on the end card as its own line (`setting.max_bonus`, `bonus_format`; none found: `bonus_none`, else no line). |
| `play_animation` | `object`, `frames`?, `fps`? | Show an object and replay its sprite from frame 1 (use `sprite.loop: false` for one-shot animations); with `frames`, play those frames of its sheet once, then back to its loop: a character's own reaction to each verb |
| `show_object` | `object`, `at_hero`?, `hero_offset`? | Make a hidden object visible. `at_hero: true` puts it down at the hero's feet as it shows (`hero_offset: [dx, dy]` nudges it): the boots she unclips, left on the sand where she stood. Presentation only: it changes nothing a player can do |
| `hide_object` | `object` | Make an object invisible |
| `move_object` | `object`, `path`, `seconds` or `speed`, `facing`?, `hide_at_end`?, `fade_out`?, `size`?, `then`? | Run a sprite object (a cat, a guard; not the hero) along a path of feet points (960x720, from where it stands; off the canvas is fine), facing `left` or `right`, gone at the end with `hide_at_end`, `size` `[start, end]` to grow or shrink it on the way (through its drawn `sizes`: a boat coming near), `then` when it arrives: a pet running off instead of vanishing. The state jumps to the end at once; the player draws the run. Give a figure that runs into the distance `sprite.scale_with_depth: true` so it shrinks with the floor's depth like the hero. |
| `add_noise` | `amount` | Increase noise level (clamped 0-100) |
| `set_noise` | `amount` | Set noise to exact value |
| `game_over` | `result` (`"win"`/`"lose"`), `reason`, `title`?, `sound`?, `voice`?, `image`?, `image_fit`?, `celebrate`?, `epilogue`? | End the game. `epilogue` (`[{when?, text, voice?}]`) adds parts after `reason` where their conditions hold: an ending that remembers what the player did (Danny's letter, Shoes's radio) in one effect. With no `voice` on the `game_over`, the first shown part's `voice` is the card's (a take reading the reason and that part: one per variant). Or set `voice_parts: true` and record each piece alone: the `game_over`'s `voice` reads the reason, then each shown part's `voice` its part, in turn. A win shows a bright cream-and-gold card over the still-bright room, with a big score line and a burst of confetti (`celebrate: false` turns the confetti off; `true` gives a joke death one). `image` (a picture in your package, e.g. `closeups/cocoa_kitchen.webp`) is the reward: on a win it is framed at the top of the card (`image_fit: "cover"`, the default, crops it to 16:9; `"contain"` keeps its shape); on a death it fills the screen behind the text instead of the dimmed room. A lose screen offers **Undo last move** (unless `setting.allow_undo` is `false`), **Restart** and **Main menu**, so deaths can be harsh without costing the player their progress. The card comes once the last line is read: an unvoiced line's reading time, a voiced one's voice and about 0.7 s more, so end a death's staging on the hero's last frame (a hand above the mud) or right as she goes out of frame, not on an empty room. |
| `advance_phase` | `phase` | Jump to a named game phase |
| `start_hiding` | `object`, `at`, `steps`, `then` (optional) | Player enters hiding; `object` is a pose shown in his place until he gets up (the pose object's `exit_steps` show him getting up before a walk), `at` where he gets up; `steps` (as `play_pose`'s) show him getting in, `then` runs once he is in the pose, only if he is still hiding |
| `stop_hiding` | — | Player leaves hiding |
| `play_pose` | `object` + `seconds`, `sprite_set` + `seconds`, or `steps`; `also`, `instead_of`, `hide_player`, `facing`, `then` | Play a pose in the hero's place: a hidden `pass_through` sprite (sitting, riding, kneeling) shows while he hides, then it goes, he is back and `then` runs. `steps: [{object, seconds}, ...]` plays several in turn (climb up, sit, climb down); `also` are shown for the whole pose (the empty floor under a horse); `instead_of` are hidden for it and come back after (the sleeping cat while her peek plays); a step's `sound` plays as that step shows, and its `effects` run then (or `at_frame` frames into it: the magnet leaves the shelf as her hand closes); `hide_player: false` plays someone else's sheets in turn (a cat trotting off). One effect instead of a `start_hiding`/`show_object`/`delay_then` chain. Tilly's ride, tug, chair, fishing, raisin and Biscuit's trot. A step with `sprite_set` instead of `object` plays one of the hero's own sprite sets on him wherever he stands (his spot, `facing`, depth and sizes): a stumble, a collapse, a fall; a `game_over` in `then` keeps him on its last frame under the death card (ADVENTURE_SCHEMA → A pose on the hero where he stands) |

### Visual & Animation Effects

| Type | Fields | What It Does |
|------|--------|-------------|
| `set_animation` | `object`, `value` | Change or clear an object's `visual.animation`. Empty string `""` stops glimmer/pulse effects. Use to suppress attention-drawing animations after an object has been fully interacted with. |
| `show_closeup` | `image`, `layers`? | Show a framed close-up image in a dismissable overlay. Path relative to adventure folder (e.g. `"closeups/vent_map_v6.webp"`). Player clicks anywhere or presses Escape to dismiss. For a close-up with clickable parts, make a sub-view with `back_label` instead (see [Close-up Views](#close-up-views)). |
| `set_character` | `sprite_set`, `facing`, `x`, `y`, `frame`, `flip_h` (all optional) | Change the player sprite for the rest of the session, e.g. `{"type": "set_character", "sprite_set": "rope"}`. A `facing` alone turns him where he stands until his next walk (`{"type": "set_character", "facing": "down"}`: he turns to the camera). To put something on him (a helmet), give the item a `wearable` and `equip_item` it instead: no extra sheets. |
| `show_dialogue` | `prompt`, `choices`, `portrait`?, `speaker`?, `voice`?, `return`?, `leave_label`? | Open a branching dialogue (`return: true` for a conversation: the menu comes back after each answer, with a way out, until a choice with `ends`; choices already asked come back dimmed with a ✓ unless `setting.dialogue_mark_asked` is false; `portrait` frames the speaker's talking head beside the box; `speaker` alone gets their `setting.speakers` face; `voice` says the prompt aloud as it opens, stopped when a choice is clicked). See [Dialogue Choices](#dialogue-choices). |
| `open_widget` | `widget` | Open a puzzle widget overlay. See [Puzzle Widgets](#puzzle-widgets-keypads). |
| `play_sound` | `sound` | Play a sound: a key of `setting.sounds` (e.g. `"discovery"`) or a path like `"audio/click.wav"`. |

**Atmosphere fields** (all optional, see ADVENTURE_SCHEMA): `setting.music` + view `music` (a music channel that carries on across rooms), view `enter_sound` (`null` for silent close-ups, `"crawl"` in ducts), view `lighting_variants` (lighting that changes with game state, with its own `sprite_filter` for the sprites if it wants one), `setting.noise_decay` (noise fades as the player moves on), `setting.noise_sound_min`, and `setting.max_score` with `add_score` for a KQ-style score.

### Advanced Effects

| Type | Fields | What It Does |
|------|--------|-------------|
| `delay_then` | `seconds`, `effects`, `chain`? | Wait N seconds, then apply nested effects. `chain: true` drops it if the room changes first, so a conversation's later lines never turn up in another room. **Timed lines wait their turn**: a line from a `delay_then`, an event, a patrol warning, a sequence beat or a pose's `then` that comes due while another line is still being said (its voice playing, or its words within their reading time) waits until that line has finished; the rest of the effects apply on time. The player's clicks still interrupt; `"interrupt": true` on a `message` says it at once anyway (an urgent warning). So never time a delay to a clip's length. Full rules: ADVENTURE_SCHEMA → Timed lines wait their turn. **Talk is always skippable**: a click, Esc, Space or Enter skips the line being said, the same click again is "next line", and a new action drops the rest of the last one's lines (never its flags, items or states; a `lock_input` staged moment skips only line by line): ADVENTURE_SCHEMA → Skipping talk |
| `sequence` | `beats`, `in_view`?, `lock_input`? | A staged moment, beat by beat, instead of hand-timed `delay_then` chains (`lock_input: true`: a locked moment with no locked line, clicks held as in Skipping talk: a climax told in pictures, its poses and the cutscene they start included): each beat `{wait?, after_voice?, at_voice?, effects}` runs after the one before, once its line has ended (`after_voice`: the clip, or the line's reading time if it has no voice) and then `wait` more seconds; `at_voice: N` runs it N seconds into the previous beat's clip (a mark in the recording: the CLINK as the key comes up). `in_view: true` drops the rest if the player leaves the room. Run state changes in the first beat. Halfmoon's lamp lit, Follow the Water's gully crossing, the Marguerite's climax at the stern |
| `play_cutscene` | `cutscene`, `wake`?, `then`? | Play a named cinematic from `setting.cutscenes` (same format as the intro), then apply `then`. `wake: true` ends a playable prologue with the wake-up (see ADVENTURE_SCHEMA → Cutscenes and a playable prologue) |
| `conditional_effect` | `when`, `then`, `else` | If conditions met, do `then`; otherwise do `else` |
| `trigger_event` | `event` | Fire a named event (not implemented yet; condition-triggered events work) |
| `visual_cue` | `cue` | Screen cue: `"shake"`, `"red_pulse"`, `"flash"`, `"flicker"`, `"dim"` (optional `shake`, `color`, `seconds`). `"fade_to_black"` fades the picture out over `seconds` (default 1.5), holds black for `hold` (0.8) and fades back over `fade_back` (1.2): going to sleep, time passing |
| `camera_zoom` | `focus` ([x, y]), `zoom`, `seconds`? | Push the room's camera in on a point and hold (`zoom: 1` eases back out). Leads the eye before a reveal |
| `traverse` | `path` or `along` (+ `grip`, `get_on`, `get_off`), `from_here`?, `seconds`, `sprite_set`?, `facing`?, `at`?, `then`?, `hide_at_end`?, `front`? | Carry the hero along a fixed route, ignoring the floor: a rope, a ladder, a jump, walking out through a door (`along: "<object>"` instead of `path` follows that object's `line`, a rope drawn by the engine, `grip` units under his hands, with `get_on`/`get_off` points before and after, and the line sinks under him as he goes; `front: {object, from_y}` shows the doorway's rim in front of him as he passes it, `hide_at_end` makes him gone, `then` runs when he arrives; `from_here: true` walks him there from wherever he stands by the floor's path, at his walk pace, and not at all if he is already there) |
| `meter_add` / `meter_set` / `meter_transfer` | `meter`, `amount` (or `value: "max"`), `to` | Spend, refill or pour a meter (breath, a lung-sac) |
| `set_checkpoint` / `clear_checkpoint` | `id`, `text`, `no_undo`? | Save a zone start: the death screen offers **Restart from…** |
| `pursuer_divert` / `pursuer_reset` | `pursuer`, `amount` | Send a pursuer away, or back to its start |
| `sense` | `radius`, `kinds`, `bonus`?, `text`? | Say what is within N screens and which way ("Cold air to the north, 2 screens away") |
| `equip_item` / `unequip_item` | `item` | Show or remove a held item's `wearable` overlay on the hero |

### Examples

**Delayed effect** (footsteps after 5 seconds):
```json
{
  "type": "delay_then",
  "seconds": 5,
  "effects": [
    { "type": "message", "text": "You hear footsteps on the stairs..." }
  ]
}
```

**Conditional branching** within a single interaction:
```json
{
  "type": "conditional_effect",
  "when": [{ "type": "flag_is", "flag": "guard_distracted", "value": "true" }],
  "then": [
    { "type": "message", "text": "The guard isn't looking. You slip through." }
  ],
  "else": [
    { "type": "message", "text": "You try to move but the guard turns — you freeze." },
    { "type": "add_noise", "amount": 10 }
  ]
}
```

**Random variety** for repeated looks:
```json
{
  "type": "random_message",
  "messages": [
    "Still locked.",
    "You've already tried that.",
    "The door isn't going anywhere."
  ]
}
```

---

## Items & Inventory

Items are objects the player carries. They appear in the inventory panel at the bottom of the screen.

```json
{
  "id": "pen_knife",
  "name": "Pen Knife",
  "description": "A small folding knife, well-worn.",
  "icon": "knife",
  "examine": [
    {
      "verb": "look",
      "when": [],
      "then": [
        { "type": "message", "text": "Bone handle, single blade. 'P.D.' scratched into it." }
      ]
    },
    {
      "verb": "hand",
      "when": [],
      "then": [
        { "type": "message", "text": "You fold it open and closed. Good steel." }
      ]
    }
  ]
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique identifier. Referenced in conditions, effects, and interactions. |
| `name` | string | Yes | Display name in the inventory panel. |
| `description` | string | Yes | Shown on hover. |
| `icon` | string | No | Icon key. Falls back to first 3 characters of name. |
| `icon_file` | string | No | Inventory icon image, e.g. `"items/pen_knife.png"`. 326×273 transparent PNG, object centered. See [docs/ART_GUIDE.md](docs/ART_GUIDE.md#inventory-icons). |
| `examine` | interaction[] | No | Interactions when examining this item from inventory. Same format as object interactions. |

> **Item ID ≠ object ID.** A world object that yields an item is a separate record from the item. `neural_tendril_sample` (lying in the morgue) gives `severed_neural_tendril` (in your inventory). `use_item`, `has_item`, and combinations take the **item** ID. Using the object ID fails silently: the interaction never matches.

### Tools vs. Ingredients (Item Consumption)

The engine never removes an item by itself. You decide, per interaction:

- **Keep it (a tool):** a `use_item` interaction without `remove_item`. The item stays in inventory and can be used again elsewhere.
- **Use it up (an ingredient):** add `{ "type": "remove_item", "item": "..." }` to that interaction's `then`.
- **Combinations:** `"consumes": true` removes both inputs; `false` keeps them.

The same item can be both. In Follow the Water, the torch lights the cave's dark opening and is **kept**, then goes into the driftwood to light the signal fire and is **consumed**. Before you write a `remove_item`, check that nothing later still needs the item. That's the most common way to soft-lock a player. Full reference: [ADVENTURE_SCHEMA.md → Item Consumption](docs/ADVENTURE_SCHEMA.md#item-consumption-tools-vs-ingredients).

### Dual-Purpose Items

Items can carry hidden information discovered through examination. This is a classic adventure game technique:

```json
{
  "verb": "look",
  "when": [{ "type": "flag_not", "flag": "key_examined", "value": "true" }],
  "then": [
    { "type": "message", "text": "Stamped on the bow: '302'. A room number?" },
    { "type": "set_flag", "flag": "key_examined", "value": "true" }
  ]
}
```

The player picks up a key to unlock a drawer. Later, examining it reveals a room number that solves a different puzzle.

---

## Item Combinations

Define how inventory items can be crafted together:

```json
{
  "items": ["torn_note_a", "torn_note_b"],
  "result": "complete_note",
  "consumes": true,
  "message": "You hold the halves together. A combination: 7-4-1-9.",
  "noise": 0,
  "conditions": []
}
```

A combination can also have a `voice` (a clip for its message) and `then` (effects run after it, such as `{ "type": "add_score", "points": 3, "id": "note" }`).

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `items` | string[2] | Yes | Exactly two item IDs. Order doesn't matter. |
| `result` | string | Yes | ID of the produced item (must exist in `items[]`). |
| `consumes` | boolean | Yes | If true, both source items are removed. |
| `message` | string | Yes | Text shown on success. |
| `noise` | number | No | Noise generated. Default 0. |
| `conditions` | condition[] | No | Extra conditions required (e.g., must be at a workbench). |

To combine items, the player clicks one item in inventory, then clicks the other. Order doesn't matter — A+B equals B+A.

Players often don't think to combine, so **teach it with a hint**. A view hint that fires when the player holds one part, e.g. *"A line alone won't catch, and a hook alone won't hold you. Try combining them: select one item in your inventory, then click the other."*, and specific failure messages when they try to use a single part on the target. Give the crafted result its own icon that shows both parts, so the change is visible in the inventory bar.

Worked example (The Light at Halfmoon Ledge): `iron_hook` + `twine` → `hook_line` (`consumes: true`), used to fish the lost crank up the weight tube.

---

## Navigation

Navigation between rooms uses **nav objects** — invisible hotspots placed over doorways, passages, and exits in your background art.

### Creating Nav Objects

By convention, nav object IDs start with `nav_`. They use the `move` verb to trigger `set_view` effects:

```json
{
  "id": "nav_bedroom_to_hallway",
  "name": "Doorway",
  "description": "A doorway leading to the hallway.",
  "position": { "x": 100, "y": 300 },
  "size": { "width": 120, "height": 250 },
  "visual": { "color": "rgba(70, 130, 180, 0.25)", "label": "Hallway" },
  "initial_state": "default",
  "initially_visible": true,
  "interactions": [
    {
      "verb": "look",
      "response": "A dark hallway stretches beyond the door."
    },
    {
      "verb": "move",
      "when": [],
      "then": [
        { "type": "set_view", "view": "hallway" },
        { "type": "message", "text": "You step into the hallway." }
      ]
    }
  ]
}
```

### Nav Object Styling

Nav objects render at a higher z-index so they're always clickable, even when overlapping with regular objects. Like all hotspots they are invisible in play; in debug mode they are outlined red (regular objects gold) and highlighted blue on hover.

### Bidirectional Navigation

Every room-to-room connection needs nav objects **in both directions**:

```
Room A → Room B:  nav object in Room A's view, set_view to Room B
Room B → Room A:  nav object in Room B's view, set_view to Room A
```

Forgetting the return nav creates a dead end with no way back.

### Hub-and-Spoke Layouts

Design your navigation around hubs (rooms with multiple exits) and spokes (dead ends with one exit back). This gives the player a sense of exploration without getting lost:

```
                    [Hub: Corridor]
                   /       |       \
           [Lab]    [Storage]    [Office]
         (dead end)  (dead end)    |
                              [Archives]
                              (dead end)
```

### Mazes (Classic Adventure Style)

A maze is just many views that **share background files**. Nothing in the engine is maze-specific. The method:

- **Fixed compass.** The camera always faces north. The left opening is west, the right is east, the tunnel straight ahead is north, and a strip along the bottom edge goes back south. Walking west lands you in the next cell still facing north, so the passage you came through is now on your right. Draw the in-game map north-up and it matches the screens one-to-one.
- **Few frames, many cells.** Classify each cell by which of N/W/E it shows: left + forward, right + forward, left turn, right turn, dead end, and so on. Generate one frame per class, mirror the left-handed ones for the right-handed classes, and point every cell's `background_file` at its class frame. South needs no art; it's behind the viewer.
- **Standard hotspots.** Use the same nav boxes in every cell (same left-opening box, same forward box) so the frames and hotspots always agree.
- **Keep cells anonymous.** Give every generic cell the same `name`, so the room label doesn't give the position away, and no unique decoration. Put the memorable things in a few hand-painted landmark rooms inside the grid.
- **Make the map the key.** Give the player a map item whose examine shows a `show_closeup` image of the grid, and add a per-cell hint that only fires `has_item` map and names the right direction from that cell.
- **Art.** Make the generic frames as edits of one "hero" frame, mirror for the right-handed variants, and preview each against the shared hotspot boxes with `tools/preview-hotspots.mjs --image`. The full step-by-step recipe, with prompts, is in [docs/ART_GUIDE.md → Case Study: The Vent Maze](docs/ART_GUIDE.md#case-study-the-vent-maze-rooms-that-belong-together).
- **Fairness.** Make every passage two-way, and have nothing in a generic cell consume or block. Getting lost should cost time, never progress. Then prove it with `tools/softlock-search.mjs`.
- **Bigger mazes.** Add zones with their own checkpoints, a breath meter, ducts on cycles, patrols you hide from and a pursuer behind the walls, one zone per generator module. See "Breath, rhythms, checkpoints and hunters" below. Keep a maze rare and short: a room that is only a passage is a room a player has to sit through.

### Locked Navigation

Gate nav with conditions to create locked doors:

```json
{
  "verb": "move",
  "when": [{ "type": "flag_is", "flag": "has_keycard", "value": "true" }],
  "then": [
    { "type": "set_view", "view": "restricted_area" },
    { "type": "message", "text": "Your keycard beeps. The door slides open." }
  ]
}
```

Add a second interaction for the locked case:

```json
{
  "verb": "move",
  "when": [{ "type": "flag_not", "flag": "has_keycard", "value": "true" }],
  "then": [
    { "type": "message", "text": "The door won't open. You need some kind of access card." }
  ]
}
```

---

## Visual Effects

### Hotspot Colors

Use `rgba()` with low alpha for subtle tinting over background art:

```json
"visual": {
  "color": "rgba(139, 90, 43, 0.3)",
  "label": "Chest"
}
```

When no background image is loaded (prototyping mode), the color renders as a solid rectangle. With a background, it renders as a semi-transparent overlay on hover.

### Hotspot Animations

Add subtle visual cues to draw the player's attention to important objects:

| Animation | Effect | Best For |
|-----------|--------|----------|
| `"glimmer"` | A small white star glint that flashes twice every 8 seconds | Items that glint, reflections, glass, metal |
| `"pulse"` | A soft green glow dot at the center that brightens and fades every 4 seconds | Screens, displays, lights, glowing objects |

```json
"visual": {
  "color": "rgba(200, 220, 255, 0.2)",
  "label": "Glass Shard",
  "animation": "glimmer"
}
```

Animations pause when the player hovers over the object. They only show on plain hotspots, not on objects drawn with a `sprite`. Use the `set_animation` effect with `"value": ""` to switch one off once the player has dealt with the object.

### Ambient Lighting

**Light the people too.** `sprite_filter` on a view (a CSS filter) is applied to the player character and every object sprite in it, so a hero painted in daylight doesn't glow in a moonlit cell: `"sprite_filter": "brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)"`. A sprite that gives off its own light keeps its colours with `"sprite": { ..., "filter": "none" }`. If your sprites are clean, flat art in a brushy painted room, `setting.sprite_grain: 0.35` lays a paper grain over them so they sit in the paint instead of on it.

Give a static background life with soft, pulsing light glows drawn over it. Add `ambient_lighting` to any view:

```json
{
  "id": "security_hub",
  "background_file": "backgrounds/security_hub.webp",
  "objects": ["console", "monitors"],
  "ambient_lighting": {
    "flicker": true,
    "lights": [
      { "x": 0.35, "y": 0.3, "radius": 0.2, "color": [60, 180, 200], "pulse_speed": 0.7, "pulse_amount": 0.35, "alpha": 0.28, "phase": 0 },
      { "x": 0.2, "y": 0.35, "radius": 0.15, "color": [200, 50, 40], "pulse_speed": 1.2, "pulse_amount": 0.5, "alpha": 0.2, "phase": 1.5 }
    ]
  }
}
```

| Light field | Meaning |
|-------------|---------|
| `x`, `y` | Center, as a 0–1 fraction of the viewport width/height |
| `radius` | Glow radius as a fraction of the viewport's larger side (0.1–0.3 is typical) |
| `color` | `[r, g, b]` |
| `alpha` | Base opacity (0.1–0.3 is subtle) |
| `pulse_speed`, `pulse_amount` | Breathing speed (cycles per second) and depth (0–1). **Both required** — a missing one breaks the lighting canvas (the validator catches it) |
| `phase` | Optional offset so lights don't pulse in sync |

`"flicker": true` adds a faint shared flicker, good for failing overhead lights. Put lights on the painted light sources (screens, lamps, glowing growths). The canvas is non-interactive and sits between the background and hotspots.

(Older adventures use a `room_animation` field on views. It is no longer rendered; use `ambient_lighting`.)

### Particles

Shooting stars, twinkling stars, drifting dust, snow or embers, sparks and a flicker of lightning in a cloud, all drawn by the engine with no art: add `particles` (a list of emitters) to a view. Draw each emitter's `region` around open sky or air, so nothing crosses a planet, a ship or a figure in the painting; `anchor: "bright"` makes twinkles sit on the painting's own stars and lights. Keep it restrained (a shooting star every 6-12 s, a dozen twinkles, a few faint motes) so it adds life without pulling the eye from the hotspots.

```json
"particles": [
  { "kind": "shooting_star", "region": { "x": 20, "y": 20, "width": 450, "height": 240 }, "first": 4, "every": [6, 12] },
  { "kind": "twinkle", "region": { "x": 0, "y": 0, "width": 960, "height": 300 }, "anchor": "bright", "count": 12 }
]
```

Fire is drift puffs with `solid: true` (no see-through fades), two or three emitters stacked rim, body, core, in stepped flame colours. Every field, kind and default: ADVENTURE_SCHEMA → Particles. Pixel-art games get hard-edged particles on their own pixel grid; players who prefer reduced motion get them still.

---

## Audio

Add ambient audio to set the mood. Tracks loop automatically at 35% volume with a player-accessible mute button.

### Single Track

```json
"setting": {
  "initial_view": "main",
  "ambient_text": "Rain patters against the window.",
  "ambient_audio": "audio/rain_loop.mp3"
}
```

### Layered Tracks

Use an array for multiple simultaneous tracks that create a rich soundscape:

```json
"ambient_audio": [
  "audio/ship_hum.mp3",
  "audio/lab_ambience.mp3"
]
```

All tracks play simultaneously, all loop, all respect the mute toggle.

### Supported Formats

MP3, WAV, and OGG are supported. Place audio files in an `audio/` subfolder inside your adventure directory.

---

## Phases

Phases are story chapters that change the game's tone, ambient text, and (optionally) killer AI behavior.

```json
"phases": [
  {
    "id": "exploration",
    "name": "Exploration",
    "starts_when": [],
    "on_enter": [
      { "type": "message", "text": "You find yourself in a dim corridor. Explore carefully." }
    ],
    "ambient_text": "Distant machinery hums."
  },
  {
    "id": "hunted",
    "name": "Hunted",
    "starts_when": [{ "type": "flag_is", "flag": "alarm_triggered", "value": "true" }],
    "on_enter": [
      { "type": "message", "text": "An alarm blares! Something is coming." }
    ],
    "ambient_text": "Alarms wail. Heavy footsteps approach."
  }
]
```

The engine starts in the **first** phase in the array and runs its `on_enter` effects. While a phase is active, its `ambient_text` replaces the adventure's.

Move between phases with the `advance_phase` effect. (`starts_when` is part of the schema for automatic transitions, but the engine doesn't evaluate it yet, so trigger every transition explicitly with `advance_phase`.)

---

## Win & Lose Conditions

End the game when conditions are met:

```json
"win_conditions": [
  {
    "id": "escaped",
    "description": "You escaped through the window!",
    "conditions": [
      { "type": "object_state", "object": "window", "state": "open" },
      { "type": "flag_is", "flag": "rope_tied", "value": "true" }
    ]
  },
  {
    "id": "negotiated",
    "description": "You talked your way out. A rare victory.",
    "conditions": [
      { "type": "flag_is", "flag": "peace_negotiated", "value": "true" }
    ]
  }
],
"lose_conditions": [
  {
    "id": "caught",
    "description": "The killer found you. Game over.",
    "conditions": [
      { "type": "flag_is", "flag": "player_caught", "value": "true" }
    ]
  },
  {
    "id": "noise_overload",
    "description": "Too much noise. They heard everything.",
    "conditions": [
      { "type": "noise_above", "threshold": 95 }
    ]
  }
]
```

Multiple win/lose conditions give players different endings. The engine checks these after every interaction. You can also trigger game over directly with the `game_over` effect inside any interaction.

### Secrets for Replay

A finished adventure is worth playing again when the end card says there was more: "Secrets: 2 of 5", with the two found by name and the rest as `???`. That's `setting.secrets` (ADVENTURE_SCHEMA → [Secrets](docs/ADVENTURE_SCHEMA.md#secrets)): each one a combination of things the game already tracks, found the first time its conditions all hold, with a soft chime and a quiet toast.

```json
"secrets": [
  { "id": "close_shaves", "title": "Three close shaves", "points": 1,
    "when": [{ "type": "flag_is", "flag": "light_warned" }, { "type": "flag_is", "flag": "steam_warned" }, { "type": "flag_is", "flag": "detector_warned" }] }
]
```

- **Keep them inconsequential.** Nothing can read a secret, so it never opens a door or saves a life; it's a pat on the back. That's also why the soft-lock proof ignores them.
- **Keep them fair.** Reachable by curious play (eat every food, hear every story, greet every creature), never a pixel hunt, never needed to win.
- **Keep the mystery.** The title names the deed, not the recipe. The card shows how many and which were found, never what the rest need (`secrets_reveal: "titles"` names the unfound ones as hints; `"none"` hides the tally).
- Three to five is plenty. One the direct route stumbles on teaches the player they exist; the rest belong off the beaten path.

---

## Advanced Features

### Puzzle Widgets: Keypads

A keypad is a modal panel the player opens from a world object. They press keys, the display fills, and the code submits itself. Keys can be text (`"7"`) or images (alien glyphs).

```json
"puzzle_widgets": [{
  "id": "vault_lock", "widget_type": "keypad", "presentation": "overlay",
  "config": {
    "title": "Vault", "prompt": "Four symbols.", "columns": 4,
    "keys": [ { "value": "sun", "image": "ui/glyph_sun.png" }, { "value": "moon", "image": "ui/glyph_moon.png" } ],
    "solution": ["sun", "moon", "moon", "sun"],
    "fail_text": ["Click. Nothing.", "The symbols dim. Wrong."]
  },
  "on_solve": [ { "type": "set_flag", "flag": "vault_open", "value": "true" }, { "type": "message", "text": "The vault sighs open." } ],
  "on_fail":  [ { "type": "add_noise", "amount": 2 } ],
  "max_attempts": 5, "on_max_fail": [ { "type": "add_noise", "amount": 10 } ]
}]
```

```json
// The object that opens it:
{ "verb": "hand", "when": [ { "type": "flag_not", "flag": "vault_open" } ],
  "then": [ { "type": "open_widget", "widget": "vault_lock" } ] }
```

Design notes:
- **The solution is knowledge, not a flag.** Anyone who knows the code can enter it. Hide the *clue* behind your puzzle (the Marguerite's safe combination is the purser's riddle on a ledger page, shown beside the dials once she has it), and let wrong guesses cost something (time, noise, or an alarm and a guard after a few wrong codes, `on_max_fail`) so brute force is possible but unattractive.
- **`max_attempts` never locks.** It just fires `on_max_fail` and resets the count, so a keypad can't soft-lock the game.
- **Make the right keys indistinguishable from the decoys.** If your code glyphs come from painted art, render every key through the same pipeline, so the answer's keys don't stand out by their look.
- **After solving**, switch the object's interaction with a flag set in `on_solve`, or with the `widget_solved` condition.

Full reference: [ADVENTURE_SCHEMA.md → Puzzle Widgets](docs/ADVENTURE_SCHEMA.md#puzzle-widgets). Dials, combination locks, toggle panels and sequence puzzles are specified there but not implemented yet.

### First-Play Tutorial

Teach new players the controls with a few tips that advance as they do things:

```json
"setting": {
  "tutorial": { "steps": [
    { "text": "Right-click to change what your cursor does: Look, Move, Hand and Talk.", "done_when": "verb_changed" },
    { "text": "With the Move cursor, click the floor to walk there.", "done_when": "walked" },
    { "text": "Hand picks things up. Try the tag on your pod.", "done_when": "item_taken" },
    { "text": "Stuck? The ? button gives a hint.", "done_when": "next" }
  ] }
}
```

Tips can also wait for a room (`when`, e.g. `[{"type": "view_is", "view": "intro_spacewalk"}]`), and with a playable prologue (`setting.prologue`) mark its tips `"prologue": "only"` and the ones that repeat them for skippers `"prologue": "if_skipped"`.

`done_when` is one of `verb_changed`, `walked`, `looked`, `handled`, `talked`, `item_taken`, `items_opened`, `item_selected`, `hint_used`, or `next` (a button). Veterans click **Skip tutorial**; the choice is remembered. Write each tip so it can be done in your starting room. Test it with `?skipIntro&tutorial` in the URL. For a quieter start, `"tutorial": { "style": "nudge", ... }` drops the boxes for a small right-click badge with the verb icons turning, gone after the player has changed verbs three times (it swells to catch the eye if they ignore it for 8 s). You get that badge without writing any tutorial: it is on by default in every adventure that has no tip-box tutorial (`"verb_nudge": false` in `setting` turns it off).

### Dialogue Choices

The `show_dialogue` effect pauses play and shows a list of choices. Each choice has a `label`, optional `when` conditions (the choice is hidden unless they pass), and its own `then` effects:

```json
{ "type": "show_dialogue",
  "prompt": "The creature watches you through the bars.",
  "choices": [
    { "label": "\"We're both prisoners here.\"",
      "then": [ { "type": "set_flag", "flag": "prisoner_bond", "value": "empathy" }, { "type": "message", "text": "It nods slowly." } ] },
    { "label": "\"Do you know a way out?\"",
      "when": [ { "type": "flag_not", "flag": "asked_escape" } ],
      "then": [ { "type": "set_flag", "flag": "asked_escape", "value": "true" }, { "type": "message", "text": "It points toward the vents." } ] },
    { "label": "[Say nothing]", "then": [ { "type": "message", "text": "Silence says enough." } ] }
  ] }
```

A choice can't be taken back, so check that every flag a choice sets (or fails to set) still leaves the game winnable. The soft-lock search explores every dialogue branch.

### Character Sprite

The player character is an optional root-level `character` block of named sprite sets, plus a `character` placement on each view where the player should appear:

```json
"character": {
  "sprite_sets": {
    "idle":    { "file": "sprites/hero_idle.png",    "columns": 12, "rows": 2, "frame_rate": 2, "directions": ["right", "down"] },
    "walk":    { "file": "sprites/hero_walk.png",    "columns": 4,  "rows": 2, "frame_rate": 6, "directions": ["right", "down"] },
    "standup": { "file": "sprites/hero_standup.png", "columns": 4,  "rows": 1, "frame_rate": 3, "directions": ["right"], "loop": false }
  },
  "frame_width": 300, "frame_height": 410, "scale": 0.35,
  "shadow": { "width": 60, "height": 12, "opacity": 0.85, "offset_y": 2 }
}
```

```json
// On a view: the sprite's feet (bottom-center) in 960x720 space
"character": { "x": 480, "y": 600, "facing": "right", "sprite_set": "idle" }
```

- Each row of a sheet is one direction, in the order of `directions`. With no `left` row, `"facing": "left"` mirrors the `right` row.
- `frame_rate: 0` shows a static frame (pick it with `"frame": n` in the placement); `"loop": false` plays once and holds the last frame.
- A set drawn another way in its frame (a prone swim drawn high in a wide frame, a crouch, a crawl) gives its own `hitbox` (the body's box in its frame pixels, `{x, y, width, height}`, or one per direction) and `shadow` (or `false` for none): clicks on him and his shadow follow the body, and a click beside it reaches what is behind him. Without them a set clicks and casts a shadow as a standing figure (ADVENTURE_SCHEMA → A click box and shadow per movement mode).
- Leave `character` off close-up views; they show no player.
- **Intro stand-up:** a set named exactly `standup` plays once during the opening fade-in, then the engine switches to the set named `idle`. Use those two names if you want this.
- Change the sprite during play with `set_character`. Something worn or carried is a `wearable` on the item instead, following a body point on every frame (Follow the Water's torch in her hand, the Marguerite's lamp on her breastplate: ADVENTURE_SCHEMA → Character Sprite → Wearables).

Making the frames (prompts, keying, sizing) is covered in [Creating Sprite Sheets](#creating-sprite-sheets) and [docs/ART_GUIDE.md](docs/ART_GUIDE.md).

### Walkable Areas (click-to-walk)

Give a view a floor and the player can walk around it, classic adventure style: **Move** on the floor walks there, **Hand** or an item walks over to the object and then acts, **Move** on a door walks to it and then goes through, and **Look**/**Talk** just turn him to face it. Views without a floor keep the character standing still, so walking is entirely optional and per view.

```json
"walk_area": {
  "floor":   [[200, 524], [300, 520], [700, 520], [780, 548], [780, 592], [200, 592], [160, 566]],
  "blocked": [ [[490, 470], [668, 470], [668, 622], [490, 622]] ]
}
```

- **`floor`**: the outline of the floor as `[x, y]` points (960x720 space), in order around the edge. **`blocked`** (optional): outlines inside the floor he walks around, such as a table. **`depth_scale`** (optional): `{ "far_y": 450, "far": 0.7, "near_y": 720, "near": 1 }` shrinks him as he walks away from the camera.
- **Draw it, don't type it**: open the visual editor (`/editor.html`, dev server running), pick the view, open the **Floor** tab, click points around the floor, drag to adjust, right-click to delete. The player stands under your mouse (and on the point you drag) and turns red off the floor; **Show sample figures** scatters him across the whole floor. **Save to adventure.json** writes the floor into the file, refreshes the arrival spots into that room and shows what the validator says about it (or use **Copy JSON** and paste it yourself). The **Export** tab includes floor edits too, alongside moved hotspots, sprites and shadows.
- **Only open floor**: the character is always drawn over the background, so the painting can never hide him. If the floor reaches behind a table, cabinet, pipe or pod, he looks like he is standing on it. Trace only open floor, with room for his whole body, and let exits sit off the floor (clicking one walks him to the nearest floor point). Full rule: ADVENTURE_SCHEMA → Walkable Areas.
- **Check it**: `node tools/preview-hotspots.mjs adventure.json <view> --grid` draws the floor on the painting, and `--clean --ghosts` draws his sprite at sample spots across it (every figure must look like it stands on the floor); `node tools/validate-adventure.mjs` checks outlines, start spots and that every object can be reached.
- **Where he stands for an object** is automatic (the floor point nearest the bottom of its hotspot or sprite). Override with `"walk_to": { "x": 525, "y": 640, "facing": "down" }`, or `"walk_to": false` to use it from anywhere.
- **Size and perspective**: a floor that draws him bigger near the camera and tiny far away can drive puzzles. Give his sprite sets `sizes` (the same sheet drawn at other sizes; required in pixel art, where he changes size in crisp steps, never resampled: draw the walk and idle about 3% apart so the steps read as a smooth progression, and `character.size_change` eases a size that jumps where he stands) and the floor `zones` (regions that set a flag by where he stands: `dot_size` = `big` at the front). With `"in_place": true` an interaction is answered where he stands, so a letterbox far up a door can take a letter only while he looks big enough to reach it. Full spec: ADVENTURE_SCHEMA → Size and perspective.
- **Look range** (off by default): small print, a label, a code or a face behind glass can't be made out from across the room. Give such a thing `"look_range": 140` (game units, from his feet to where he'd stand for it) and a Look from farther away walks him toward it until he's in range, then the look runs; he stops as soon as he's close enough, not at `walk_to`. `setting.look_range` or a view's `look_range` sets a default for every object; `"look_range": false` keeps a window, the sky or a whole machine lookable from anywhere. Exits, close-ups, `walk_to: false` objects and a hero in hiding never walk for a look, and `depth_scale` is taken into account so the back of a deep room isn't penalised. About 100–160 for small details; the validator warns on a small detail with no range (once you use it) and on a big thing that inherits one. Full rule: ADVENTURE_SCHEMA → Look range.
- **Talk range** (off by default): people are talked to face to face. Give a person `"talk_range": 60` (or set `setting.talk_range`) and a Talk from farther away walks him up to them first, exactly like a look range; `false` keeps a voice through a wall talkable from anywhere. Full rule: ADVENTURE_SCHEMA → Talk range.
- **Answered where he lies** (`"in_place": true` on an interaction): while he is hiding or lying in a pose, a click that matches runs without walking him or getting him up (Blackmarsh's bunk at night gives its prompt from the bed). Full rule: ADVENTURE_SCHEMA → Interactions.
- **Arriving by the right door**: `set_view` takes `"at": { "x": 120, "y": 640, "facing": "right" }`. `node tools/arrival-spots.mjs adventure.json --write` fills these in for every door automatically (it puts him by the exit that leads back).
- **Draw order**: he's drawn in front of or behind sprite objects by where his feet are. Set `"draw_order": "front"` on the `character` block to always draw him on top, or give a flat object (a floor grate) `"layer": "floor"` and a foreground object `"layer": "front"`.
- **Footsteps**: `"footsteps": { "sounds": ["audio/steps/step_1.mp3", "audio/steps/step_2.mp3"], "volume": 0.45 }` on the `character` block plays a step in time with the walk cycle; give a carpeted room `"walk_area": { ..., "footsteps": { "sounds": [...] } }` or `"footsteps": false`. Recorded steps for fifteen surfaces ship with the engine (`tools/sounds/footsteps/`: grass, dirt, gravel, cobbles, stone flags, wooden boards, creaky boards, carpet, tile, sand, snow, mud, leaves, shallow water, metal grating): copy a surface into your adventure with `advkit.footsteps.use_surface(adventure_dir, "wood_boards")`, which returns this block, or record your own (tools/README.md → `advkit/footsteps.py`).
- **Stepping, not gliding**: by default (`"walk_motion": "paced"`) he moves continuously but slows as each foot plants and speeds up mid-stride, in time with the walk frames and footsteps (`"walk_pulse"`, 0–0.95, default 0.6, sets how strong). `"stepped"` jumps one stride per walk frame like an old Sierra game; `"smooth"` glides at constant speed.
- **Walking in through doors**: `"walk_in": true` on `character` makes him enter each walking room by the door he came through and take a few steps toward the middle of the floor (shorter at the far end of a perspective floor), instead of appearing standing still. Needs arrival spots (`set_view.at`, filled by `tools/arrival-spots.mjs`). `"walk_in": false` on a `set_view` keeps him still for that entrance.
- **Walk cycle**: the character's `walk` sprite set is used while walking; a sprite set can name its own (`"idle_sitting": { ..., "walk": "walk_limp" }`). `character.walk_speed` sets the speed (default 150).
- **Talking, subtitles and the journal**: see [Words on Screen](#words-on-screen) and [Poses and Staging](#poses-and-staging).

Full reference: [ADVENTURE_SCHEMA.md → Walkable Areas](docs/ADVENTURE_SCHEMA.md#walkable-areas-click-to-walk). The original design notes ([docs/WALKABLE_AREAS.md](docs/WALKABLE_AREAS.md)) are historical: where they differ, the schema wins.

### Breath, rhythms, checkpoints and hunters

General features for pressure and danger (Follow the Water's Water and Energy and the Marguerite's air are meters, Blackmarsh's yard camera a cycle, the Marguerite's checkpoints save a long dive). Full fields: [ADVENTURE_SCHEMA.md → Meters … Rhythm widget](docs/ADVENTURE_SCHEMA.md#meters).

- **Meters** (`meters`): a HUD counter with a `max`, a `cost_per_move` (taken on every `set_view` while `active_when` holds; close-ups are free), `warnings` (a line and a sound at a value) and `on_empty` (usually a `game_over`). Refill with `meter_set` in a view's **`on_enter`** effects (a room with air). `meter_transfer` pours one meter into another (a lung-sac into your breath). Conditions: `meter_below`, `meter_above`.
- **Cycles** (`cycles`): a rhythm on the game clock with named phases (a lung breathing in and out). Gate an exit with `cycle_is`; make a sprite follow it with `sprite.sync_cycle`, or pick a still frame by state with `sprite.frame_when`. Give a timing-critical exit `walk_to: false` so it acts the moment the player clicks.
- **Checkpoints** (`set_checkpoint`, `clear_checkpoint`): save a zone's start; the death screen offers **Restart from …**. With `no_undo` it hides Undo, so a death always goes back to a winnable state.
- **Pursuers** (`pursuers`): hunt the player from behind walls, one step per move, and strike only at `strike_views` after a hum and `strike_seconds`. Leaving, or setting `silent_flag` (holding your breath), loses it; `pursuer_divert` sends it away.
- **Sensing patrols**: a patrol stop with `sense: {radius, only_while_moving, masked_when}` notices only a player who moves close to it, not while a cycle masks him, and not in the floor's `shadows`. With `walk_area.scale` (a tiny figure) and `speed`, that's a King's Quest city crossing.
- **Player actions** (`setting.actions`): HUD buttons that run effects (Listen, Squeeze the lung-sac). A game's main action gets `"prominent": true` (a big button bottom left that never fades) and a `"key"` (the Marguerite's boots: B). The **`sense`** effect names what is within N screens, with compass directions from each view's `map_xy`.
- **Rhythm widget** (`widget_type: "rhythm"`): call and response in long and short presses, with retries, a slower tempo after failures and an optional hint. Use it only where it can't fail a player: puzzles in our adventures test noticing and memory, never timing (a tune is better as a clued sequence on a picture keypad, like the Millpond's Rising Song).
- **Map layers**: `show_closeup` with `layers: [{image, when}]` draws images over a map while their conditions hold (a torn half filled in, routes scratched on).

### Words on Screen

Every line the player reads or hears is a `message` effect. A few fields shape how it lands:

```json
{ "type": "message", "text": "\"Still dead, man. Them contacts are green as a frog.\"",
  "voice": "audio/voice/shoes_1.mp3", "lock_input": true, "journal": true,
  "portrait": { "image": "portraits/shoes.png", "name": "Shoes" } }
```

- **`voice`**: a clip that says the line. Give a scene's lines a cast and record each line once (the agent guide, "Sound and Voices").
- **`style`**: `"radio"` (a transmission, with a radio filter on the voice), `"comms"` (the hero on his suit mic) or `"telepathic"` (a voice inside his head: violet text, a shimmering doubled voice). The Marguerite's Teo talks down the hose telephone in `radio`.
- **`lock_input: true`**: a line the player must hear. Clicks in the picture are ignored while it plays. Keep it for story beats.
- **`journal: true`**: pins a key line (a plan, a code) in the player's journal (☰ → Journal, or J), so it can be read again after the subtitle fades. Every line is logged there anyway; `setting.journal: false` turns the journal off.
- **`portrait`**: a framed talking head beside the subtitle, as the classics did it. Use it when the speaker is hard to see: a face at a door slit, a voice through a wall (Blackmarsh's guards and Preacher). `show_dialogue` takes it too. Easier: name the line's **`speaker`** and give each speaker their face once in `setting.speakers` (`{"Kroll": {"portrait": "portraits/kroll.png", "variants": [{"when": [night], "portrait": "portraits/kroll_night.png"}]}}`): every line of theirs is framed with it.
- **`position: "top"`**: the subtitle sits at the top of the picture, for a moment whose action is in the bottom third (Tilly kneeling at the crack).

Settings for the subtitles, all in `setting`:

| Field | Default | What it does |
|---|---|---|
| `subtitle_style` | `"soft"` | Outlined words over the picture with no box; `"band"` puts light text on a dark box; `"box"` is a classic adventure talk box: a translucent dark panel with a thin double rule, sized to the words, naming the speaker (`message.speaker`) at its top left |
| `subtitle_max_lines` | `1` | How many lines show at once; each new line replaces the last. `0` = no cap |
| `subtitle_scale` | `1` | Bigger text (Tilly: 1.3) |
| `subtitle_avoid` | unset | Unset: the subtitles move to the top while a `play_pose` figure stands under them. `true`: also while the hero or a patrol does (Follow the Water, Halfmoon); the band, its portrait and a code's banner are tested against his whole drawn figure (camera pushes included) at both edges, and slide to the side away from him when neither edge is clear (Blackmarsh's yard; with a portrait, the words keep at least a quarter of the picture beside it). `false`: never; a view's own `subtitle_position: "top"` keeps that room's band at the top (a pickup on its floor), `"bottom"` at the foot with its portrait (a camera to watch up high: Blackmarsh's yard); while the hero hides in a pose, the pose's feet count as his; a line about something small gets `"about": "<object id>"` on its `message`, and its subtitle keeps off that thing too (the Marguerite's tin in the wheelhouse window, on a phone) |
| `exit_hints` | `false` | Hovering a door shows the room it leads to, only while it would open now (Blackmarsh's cell door) |
| `item_tip` | on | A one-time tip on the first pickup; a string gives your own wording, `{text, voice}` says it out loud too, `false` turns it off |
| `sprite_grain` | off | Paper grain on the sprites (0-1, about 0.35), so flat sprite art sits in a painted room; a view's `sprite_grain` overrides it, a sprite's `grain: false` opts out |
| `saves` | on | Save game / Restore game in ☰, an autosave, Continue on the card; `false` turns them off |
| `item_tab_pulse` | on | The Items tab glows on the first pickup; `"every"` pulses it with each new item's icon |

**Your hero's catch-all lines.** When the player clicks something you wrote nothing for, the engine answers with a generic line ("You grasp at nothing."). Give your hero their own with `setting.fallbacks`: lists of lines per verb (`look`, `move`, `hand`, `talk`, `use_item`; `{object}` is the thing's name and `{item}` the held item's), plus `empty` (a click on nothing), `self` (a click on the hero) and `combine` (two items that don't go together, `{a}` and `{b}`). One line is picked at random.

```json
"fallbacks": {
  "hand": ["I poke the {object}. Boop. Nothing."],
  "use_item": ["Silly me. My {item} isn't for that."],
  "empty": { "look": ["Just the attic wall. And some dust bunnies."] },
  "self": { "look": ["That's me! Tilly. I have very good pigtails."] }
}
```

A thing can have its own too: an object's `fallbacks` (verb lists only) win over the room's and the adventure's, so a guard or a prisoner answers any item offered in his own voice instead of the hero's generic shrug:

```json
"fallbacks": {
  "use_item": ["Kroll eyes the {item}. \"Put that away before I make it evidence.\""],
  "hand": ["\"Touch me again, Gus. Go on.\""]
}
```

Names are filled in as they read mid-sentence: lower case, but a possessive ("Dunleavy's marker") and an all-capitals word stay as written; give a name with a proper noun inside its own `name_in_line` (`"Letter to Danny"` → `"name_in_line": "letter to Danny"`), and write `{Item}` or `{Object}` for the name exactly as written. An item can carry its own catch-all for things it doesn't fit, `"fallback": ["The scalpel's too fine for the {object}."]`, said before the room's and the adventure's. A line with `{item}` is used only when an item is in hand; a Look with nothing written still says the thing's `description`. Give every person in your game one: `validate-adventure.mjs --showcase` (its item coverage) warns on a person (a thing whose Talk opens a dialogue or speaks with someone else's `speaker`; `metadata.lint.people` adds more) who answers under half the items tried on him with anything but the generic line.

A catch-all line can be voiced: write `{"text": "Nope, that stays put.", "voice": "audio/voice/fb_hand_1.mp3"}` in place of the string. In a fully voiced game these are the clicks a player makes most, so record them too (with the words written out: a take can't say a filled-in `{object}`). `voice.py --report` counts them.

A view can have its own `fallbacks` (the same shape as the adventure's), which win over the adventure's in that room. Its `self` lines also answer a click on the hero during a playable prologue.

### Poses and Staging

A **pose** is the hero doing something physical: sitting in a chair, riding a rocking horse, kneeling at a crack. Draw the pose as its own sprite object (hidden, `"pass_through": true`, placed where the hero stands), then play it with one `play_pose` effect. The hero disappears, the pose plays in his place, then he is back and `then` runs.

```json
{ "verb": "hand", "then": [
  { "type": "message", "text": "\"Giddy-up, Pepper!\"", "voice": "audio/voice/ride_1.mp3", "lock_input": true },
  { "type": "play_pose", "object": "tilly_ride", "seconds": 6.2, "also": ["pepper_gone"] }
] }
```

- `seconds`: about the length of the line said over it.
- `also`: objects shown for the whole pose (here the painted floor without the horse, since the pose sprite carries the horse).
- `steps`: several poses in turn. Tilly's armchair is `"steps": [{"object": "tilly_climb", "seconds": 0.75}, {"object": "tilly_sit", "seconds": 5.4}, {"object": "tilly_climb_down", "seconds": 0.8}]`.
- `hide_player: false`: someone else's sheets in turn (Biscuit trotting after Tilly), with the win card in `then`.
- If the player walks off mid-pose, the pose ends and `then` still runs.

Other staging tools:

| Tool | What it's for | Example |
|---|---|---|
| `start_hiding` with `object` and `at` | A pose that lasts until the player moves (lying in a bunk). Walking gets him up at `at` | Blackmarsh: lights out finds Gus in his bunk |
| `traverse` | Carry the hero along a fixed route, ignoring the floor: a rope, a leap, out through a door | Follow the Water's gully crossing on her liana line; Tilly walking out |
| `move_object` | Run a sprite object (an animal, a guard) along a path instead of popping it away; `hide_at_end` when it has gone out of the room | A cat that runs off through a doorway when petted |
| `object.enter` / `object.leave` | A creature that walks in as she arrives, or runs off when she reaches for it, and is back next visit, with no flag or `on_enter` (presentation only; ADVENTURE_SCHEMA → Coming and going). Use `move_object` instead when its going matters to a puzzle | Follow the Water's coatis walking into the ruin, the toucan flying off west |
| `walk_area_variants` | A second floor in the same room, chosen by a flag (a ledge reached by a rope, a gate that opens) | Blackmarsh's chase gate; the Marguerite afloat |
| `camera_zoom` | Push the camera in on a point before a reveal; `zoom: 1` eases back | Blackmarsh's treeline, for the drone's answering flash |
| `visual_cue` `"fade_to_black"` | Fade out, hold, fade back: going to sleep. Change the room in a `delay_then` timed inside the hold | Blackmarsh: going to bed |
| view `enter_camera` | An opening shot: start close on a point and ease out while the room is already playable | (none of the five yet) |
| view `camera_drift` | The picture never quite sits still (floating in orbit, a marsh breathing) | Blackmarsh's marsh |
| sprite `fade_in` / `fade_out` | A door easing open; a figure slipping away | Tilly's door; Follow the Water's fallen tops cleared from the lane |
| sprite `hit_min` | A bigger click pad for a tiny pickup | Halfmoon's gulls |
| `character.tether` | A safety line from a fixed point to the hero; its `anchor` names a body point per frame (sprite set `anchors`), so the line stays on his helmet through a fall; `rest` lays it on the floor (`rest_floor`: the floor line while he swims above it), a sprite set's `tether_front` draws it in front of him, and `tether_trail` lays it back along his body on side-on frames (a prone swimmer's hose over her shoulders and past her boots) | The Marguerite's air hose |
| `character.set_shadows` | A view's own shadow per sprite set (`{"float": false}`): wins over the set's `shadow`, so a swimmer's seabed shadow isn't drawn on an indoor wall | The Marguerite's interiors |

**Every adventure opens with a narrated animated intro** (owner, Dec 16 and 19 2026): 20-30 seconds of `setting.intro_scenes` in two or three scenes that blend like a film (`"transition": "dissolve"`, best on a matching shape: smoke into smoke), 3-6 short lines of back story read by the platform's one narrator (who, where, when; captions until the takes are recorded), the inciting event shown with a sprite moving along a path or particles, a few sounds and an impact, ending on the first room's painting so play starts on the same picture. The same narrator reads the death cards and closes the win card (an epilogue part with `"narrator": true`). Reuse pictures you already have; the player can skip it. Full reference: [ADVENTURE_SCHEMA.md → Intro Cinematic](docs/ADVENTURE_SCHEMA.md#intro-cinematic); `validate-adventure.mjs --showcase` checks it (the opening row).

**Talking mouths.** Only lines the hero says out loud move his mouth (a quotation mark in the text, or `"spoken": true`); `character.lip_sync: "always"` moves it for every voiced line (Tilly narrates out loud). **The hero always talks on screen** (the house standard since Dec 21 2026): set `lip_sync: "always"` and `talk_facing: "camera"`, and draw the mouth facing us on every set and pose the hero speaks from, so every line of theirs, thinking aloud included, is said to the player's face (Follow the Water, the Marguerite and Blackmarsh do). The mouth comes from one of three places, cheapest first: `mouth` points on a sprite set (a dark oval opens there, no art), a `talk_overlay` (small mouth patches drawn over the current frame; Tilly's chair and ride use them), or a `talk` sprite set (a whole sheet per mouth shape). Poses talk too: give the pose's `sprite` a `talk_overlay`. **Everyone who speaks on screen moves their mouth**, not just the hero: give the object sprite that draws a person `speaker` (their lines' `speaker` name, or a list) and a `talk_overlay`, `talk` or `mouth`, and it moves on their voiced lines and only theirs (a pixel-art face needs no new picture: `advkit.sprites.drawn_mouth_overlay` draws the patches from a mouth point per column; the validator's `npc-mouth` check names every still mouth; ADVENTURE_SCHEMA → Lip movement for other people). `tools/advkit/sprites.py` → `talk_overlay()` cuts one from a full talk sheet. **Never his back to us while he talks.** `character.talk_facing: "side"` (or `"camera"`) turns him side-on (or to face us) when he says his own line standing with his back to the player after walking up to something; `"camera"` also turns him from a side his talking art has no frames for (Blackmarsh: a mouth drawn facing us only), so his mouth moves on every line; a pose or a `set_character` facing in the same click still wins, and with `"camera"` he turns to us once his pose has played out, for the rest of a line said over it, and a line said as he walks in through a door turns the end of that walk, so he arrives facing us. Full fields: [ADVENTURE_SCHEMA.md → Character Sprite](docs/ADVENTURE_SCHEMA.md#character-sprite).

### Endings

A `game_over` effect ends the game. Make a win a celebration and a death a punchline:

```json
{ "type": "game_over", "result": "win", "title": "Hooray, Tilly!",
  "reason": "Cocoa time! Down the twisty stairs I go, with Biscuit right behind me.",
  "voice": "audio/voice/win_1.mp3", "image": "closeups/win_cocoa.webp" }
```

- A win shows a bright card with the score, the ending's `image` framed at the top, and confetti (`celebrate: false` turns it off; `true` gives a joke death some).
- A death shows the dark curtain, with `image` as its backdrop if you give one, its own `sound`, and **Undo last move**, **Restart** and **Main menu**. Write the `reason` as a classic adventure punchline with a hint in it.
- `setting.score_format` words the score line ("{score} of {max} stars!"); extras off the main path are `add_score` with `bonus: true`, shown as their own line (`setting.max_bonus`, `bonus_format`: "Secret giggles found: 2 of 6"; with none found `bonus_none`: "Secret giggles: none yet. There are six hiding up here.", or no line when unset), so a player who wins without them reads "20 of 20 stars!".

### Gentle Games and Pixel Art

- **`setting.simple_verbs: true`**: one smart click. The starting cursor does Hand where a thing answers to it, goes through exits, and otherwise Looks. Right-click still cycles the verbs. Tilly uses it.
- **Colour keypads**: a key can be `{"value": "Red", "color": "#d8474a"}` (a round coloured button) and the panel `"look": "wood"`, so a keypad can match a painted panel. `config.reference` shows a picture above the keys while its conditions hold (Tilly's drawing).
- **`setting.pixel_art: {"width": 320, "height": 180}`** (a chunky early look; new adventures default to `{"width": 480, "height": 270}`, as four of the five built-in adventures use; Tilly is painted): the game is low-resolution pixel art. Everything is drawn with hard, square pixels at any window size, and sprites snap to the game-pixel grid. Make every sprite at one game pixel per sprite pixel (`scale` = `960 / width`). See [ART_GUIDE.md → Pixel-Art Games](docs/ART_GUIDE.md).
- **`setting.status_line`**: a small chip naming the hour or the schedule, for a game that runs on a day loop (see [Status Line](#status-line)).

### Your Adventure's Card

Every adventure is shown on the Play an adventure page with the same card. It reads these `metadata` fields:

```json
"metadata": {
  "title": "Tilly and the Attic Door",
  "tagline": "Grandpa's cocoa is ready, but the attic door is one of his puzzles.",
  "cover": "covers/cover.webp",
  "cover_video": ["covers/cover_live.webm", "covers/cover_live.mp4"],
  "difficulty_rating": 2,
  "play_time": "10-20 min",
  "tags": ["theme: family", "feature: colour keypad", "style: painted"],
  "credits": "Music: Nursery Rhyme by PMBROWNE (freesound.org/s/221674), CC BY 4.0."
}
```

- `cover`: the card's upright picture: one room, the game's first screen as it starts, with the hero on his spot and the hook in the top half, fading into the card's dark (every card the same way; never a later room or a solved puzzle). Draw it **as the player first sees it**, with every sprite that shows (the magnet on the shelf, the yo-yo on the horse, the cat on his cushion): a cover of bare paintings tells players which things are pickups. `tools/advkit/cover.py` does both: `room_as_played()` draws a view the way the game does (every visible sprite object at its place, scale, frame and layer, its shadow and filter, the room's lighting, the hero on his spot if you want him; pixel-art games on their pixel grid; `state=` picks the moment, e.g. `{"dev_skip": 0}`), and `collage(layout="card")` cuts the card's slice and fades it (ART_GUIDE → Cover Pictures). Each adventure's `scripts/build_cover.py` is just a `SPEC` (one panel: view, slice centre, hero, state) and `cover_main(SPEC)`.
- `cover_video` (optional): the cover come alive. While the pointer is on the card (or it has keyboard focus) a short muted loop fades in over the still: the sprites animate, the lights flicker, the card's slow push-in drifts the camera; it fades back out when the pointer leaves. `node tools/cover-video.mjs adventures/<id>` makes it from the same `SPEC`, filming each panel live in the running game (dev server on), so it lines up with the still: `"cover_video": ["covers/cover_live.webm", "covers/cover_live.mp4"]` (VP9 first, H.264 as the fallback; both get packed). Nothing downloads until the first hover, and players who prefer reduced motion keep the still.
- `cover_focus` (optional): the cover's subject as a percentage of its height from the top (default 50). A phone shows the card wide and short, so it crops a tall cover to a band; give the height of what the cover is of (a lantern near the top: about 20) and that band holds it.
- `tagline`: two lines, no spoilers. `difficulty_rating` (1 to 10) and `play_time` fill the at-a-glance row with the points to earn (`setting.max_score`).
- `credits` goes in the card's **About** panel: the voices, the music, any sound or tool you used and the people who played and polished it. The card carries no maker line and no "how it was made" (owner, Dec 20 2026: it is friction for players; the Build page says how the shipped adventures were made), so leave `made_by`, `made_note`, `made_stats` and `made_prompt` out of a new adventure. Never present a finished game as one prompt's work anywhere: an agent lays the foundation fast, and the playing, judging and polishing rounds after it are what make a game people want to play.
- `status: "under_construction"` puts a gold "Still being built" ribbon across the card's cover corner (the painting dimmed under it) and a short notice before play; players see no more detail than that (`status_note` is a note for builders only).
- `tags`: a few short tags that say what makes your adventure distinct, with an optional family prefix that colours the chip: `"theme: prison break"`, `"feature: day loop"`, `"style: VGA pixel art"`, or a plain `"cozy"`. The card shows the first four as small chips under the tagline (all of them in **About**); later they become its Steam Workshop tags. At most 10, each 24 characters or fewer (ADVENTURE_SCHEMA → Tags).

### Killer AI (not built yet)

The engine does not run this yet: `killer_is` always returns false. Use patrols and pursuers for danger today. The design: an AI antagonist that patrols, responds to noise, searches for the player, and has configurable personality dialogue. Define the killer in the `killer` object with base behavior (check intervals, noise thresholds), search behavior (thoroughness, evidence awareness), and personality (approach/search/catch dialogue). See [ADVENTURE_SCHEMA.md](docs/ADVENTURE_SCHEMA.md) for full configuration.

### Events

Named events triggered by conditions. Each has an `id`, a `trigger` (any condition, including `all_of`/`any_of`), `one_shot`, and `effects`. The engine checks them after every player action and fires an event when its trigger *becomes* true; a repeating (`one_shot: false`) event fires again only after the trigger was false in between. Timer triggers (`time_after`, `time_before`, seconds on the game clock) are checked as the clock runs too, so they fire on time; gate them with a view or phase so they fire where they make sense.

```json
{ "id": "noise_listening", "trigger": { "type": "noise_above", "threshold": 49 }, "one_shot": false,
  "effects": [ { "type": "message", "text": "Somewhere above you, the footsteps stop. Something is listening." },
               { "type": "play_sound", "sound": "curator" } ] }
```

**Noise, guards and hiding** is one recipe (none of the five uses noise today: their danger is patrols, clocks and warned deaths): loud actions `add_noise`, events at noise thresholds warn and finally end the game, `hiding_spot` objects with a noise-gated HAND interaction reset the level with `set_noise`, and a keypad's `on_max_fail` can summon a guard sprite that blocks an object until the player leaves the room. Set `setting.sounds.noise` to hear every noise jump. The full recipe with JSON is in `docs/ADVENTURE_SCHEMA.md` → "Pattern: noise, guards and hiding".

### View Hints

Progressive hint system. Each view has a `hints` array of context-sensitive guidance. When the player clicks the "?" button, the engine evaluates every hint's conditions and shows the **last** matching one — so order hints from general to specific.

```json
{
  "id": "act1_stasis_hold",
  "hints": [
    {
      "text": "You need to get out of this pod. Try pushing against it.",
      "when": [{ "type": "object_state", "object": "broken_pod", "state": "sealed" }]
    },
    {
      "text": "The broken pod has sharp glass edges. You could snap off a piece.",
      "when": [
        { "type": "flag_is", "flag": "pod_escaped", "value": "true" },
        { "type": "not_has_item", "item": "pod_glass_shard" }
      ]
    },
    {
      "text": "Stasis fluid is pooling in the drainage channel. It might be useful.",
      "when": [
        { "type": "has_item", "item": "pod_glass_shard" },
        { "type": "not_has_item", "item": "stasis_fluid_vial" }
      ]
    },
    {
      "text": "You've gathered what you can here. The corridor archway leads deeper into the ship.",
      "when": [
        { "type": "has_item", "item": "pod_glass_shard" },
        { "type": "has_item", "item": "stasis_fluid_vial" }
      ]
    }
  ]
}
```

**Design tips:**
- Empty `when: []` means the hint is always active. Put it **first**, as the fallback. Placed later, it matches every time and masks every hint before it, because the last match wins. `tools/validate-adventure.mjs` warns about this.
- Each hint's conditions should be a superset of the previous, so the last match is the most specific
- Guide the player toward the **next action** — what to look at, where to go, what to try
- Keep the tone atmospheric and in-character, not "game guide" voice
- Give a spoiler a `nudge`: the first ask shows the nudge ("Preacher asked for something long and something heavy. You're sitting on one of them."), the next ask the full answer. Players who only need a push never see the solution.
- The "?" button is a gold ring at the bottom right of the picture; after a minute without a new line or a new item it glows, so a stuck player finds it.

### Status Line

An adventure that runs on a day loop or a schedule shows where the player is in it with `setting.status_line`: the first entry whose conditions hold appears as a small chip at the top left of the picture.

```json
"status_line": [
  { "when": [{ "type": "flag_is", "flag": "time", "value": "night" }], "text": "Night · Lights out" },
  { "when": [{ "type": "flag_is", "flag": "sched", "value": "yard" }], "text": "{flag:time} · Yard day" }
]
```

`{flag:name}` is replaced with that flag's value; `{secrets}` and `{secrets_total}` with how many `setting.secrets` are found this game and how many there are (Tilly's "Secrets: {secrets} of {secrets_total}"). Players also get a one-time tip the first time they pick something up ("Click an item to use it on something, or on another item to combine. Right-click it to look."); `setting.item_tip: false` turns it off. The Items tab on the right edge also pulses for about 3 s on that first pickup (`setting.item_tab_pulse: false` turns it off; `"every"` pulses it for every new item, showing the item's icon). `setting.exit_hints: true` names the room a door leads to when the player hovers it, but only while it would open; and `delay_then` takes `chain: true` for a conversation's later lines, which then stay in the room they were said in.

### Hiding Spots

A hiding spot is an object the player can get into. While he hides, patrols pass him by (`is_hiding`, `not_hiding`); any Hand, Move, item use or walking ends it. `start_hiding` can show a pose in his place (`"object": "gus_in_bunk"`) and stand him at a spot when he gets up (`"at": {"x": 640, "y": 600, "facing": "left"}`). Give the pose object `exit_steps` to show how he gets out of it when the player clicks to walk away, instead of popping from lying into a stride: `"exit_steps": [{"object": "gus_sit_edge", "seconds": 0.4, "sound": "bunk_creak"}, {"object": "gus_bunk_rise", "seconds": 0.3}]`, each a hidden `pass_through` pose sprite in the same room, shown in his place in turn before he walks to the click. Clicks meanwhile only change where he walks; the hiding itself ends at once (presentation only, like `traverse`), and reduced motion skips the steps. A scripted get-up whose in-between poses are hiding poses gives each of them the rest of the way. The way in is data too: `start_hiding`'s `steps` (the same shape as `play_pose` steps) show each pose in his place before the hiding pose, and its `then` runs once he is in it, only if he is still hiding then: `{"type": "start_hiding", "object": "gus_lie_back", "at": {...}, "steps": [{"object": "gus_sit_edge", "seconds": 0.6, "sound": "bunk_creak"}, {"object": "gus_bunk_swing", "seconds": 0.4}], "then": [{"type": "set_flag", "flag": "eyes_shut", "value": "true"}]}`. The hiding and `at` start at once; a click to walk mid-way gets him up from the step he is in (its own `exit_steps`) and drops `then`. Use `then` for what follows "once he is lying" instead of a `delay_then` timed to the steps with an `is_hiding` check inside (the validator flags a `delay_then` exactly as long as the steps). Full rule: ADVENTURE_SCHEMA → Getting into and out of a hiding pose; Blackmarsh's bunk (`BED_UP` in its generator).

```json
{
  "id": "wardrobe",
  "hiding_spot": true,
  "interactions": [
    {
      "verb": "hand",
      "when": [{ "type": "not_hiding" }],
      "then": [
        { "type": "message", "text": "You climb inside and pull the door shut." },
        { "type": "start_hiding" }
      ]
    },
    {
      "verb": "hand",
      "when": [{ "type": "is_hiding" }],
      "then": [
        { "type": "message", "text": "You carefully push the door open and step out." },
        { "type": "stop_hiding" }
      ]
    }
  ]
}
```

### Noise System

Noise is a global value (0-100) that tracks how much sound the player makes. Use it as a resource/risk mechanic:

- `add_noise` effect increases it
- `set_noise` effect sets it to an exact value
- `noise_above` / `noise_below` conditions gate interactions
- The killer AI (when implemented) reacts to noise thresholds
- `setting.noise_decay` lets it fade a little every time the player changes room

---

## Builder Tools

Two tools help you visually verify and fine-tune your adventure during development, and two command-line checks prove it's playable:

```bash
# Lint: duplicate keys, use_item without item, wrong IDs, missing files, off-screen pickups
node tools/validate-adventure.mjs adventures/my-adventure/adventure.json

# Prove there is no soft-lock: explores every reachable state with the real engine
node tools/softlock-search.mjs adventures/my-adventure/adventure.json --goal "flag:escaped=true"
#   goal forms: win | state:<obj>=<v> | state:<obj>!=<v> | flag:<f>=<v> | item:<id> | view:<prefix>
#   more: --views <prefix>, --exclude <prefix>, --max <states>, --from-dev-skip --dev-skip <n>, --ignore-meters
```

Run both before you share an adventure. The validator takes a second. The search takes seconds for a one-room adventure. A big game is proved in milestones, each one starting from a `setting.dev_skip` shortcut (see [Prove it in milestones](#prove-it-in-milestones)); Blackmarsh's legs run to a few million states each.

Two more get an adventure started and reviewed:

```bash
# Start an adventure: a one-room adventure that validates and can be won, design.md and the manifest entry
node tools/new-adventure.mjs my-adventure --title "My Adventure"            # add --generated for a script-built package in the house style

# Play it like a player, with a screenshot per step; a picture tour of every state (dev server running)
node tools/playthrough/play.cjs my-adventure /tmp/my/play                # route: adventures/my-adventure/scripts/playthrough/route.json
node tools/playthrough/tour.cjs my-adventure /tmp/my/tour
```

See [Building a Big Adventure From Scripts](#building-a-big-adventure-from-scripts) and `tools/playthrough/README.md`.

**Checks you switch on in `metadata.lint`.** Some of the validator's checks need to know your game, so you turn them on:
`locale` (`"en-US"` or `"en-GB"`: every word spelt one way), `reveals` (a name the hero can't know before a flag),
`presence` (a person's name and the objects that draw them: a line that sees them while they're off screen warns),
`characters` (what a character is not: `forbid: ["four-armed"]`), `item_affinity` (an item and the things that should
answer it) and `picture_facts` (what the words say each clue picture shows: `{"balloon_drawing": ["a round door",
"balloons red, yellow, blue, green, left to right"]}`). With `--showcase`, `picture_facts` crops each picture beside
its facts into `playthrough-out/picture-facts/<id>/index.md`, a page you check by eye, so a clue line never promises
what the painting doesn't show. Full list: ADVENTURE_SCHEMA → metadata → `lint`.

### In-Game Dev Panel (`?dev`)

Add `?dev` to the game URL to activate a developer panel alongside the game viewport:

```
http://localhost:5173/?dev
```

This opens a 340px side panel with 5 tabs:

| Tab | What It Shows |
|-----|---------------|
| **Views** | All views with metadata badges (has background, character, hints, lighting). Click to jump to any view. |
| **Objects** | Position, size, visibility, and state for all objects in the current view. Hover highlights the hotspot in-game. |
| **Character** | Live animated sprite preview. Dropdown controls for sprite set and facing direction. |
| **Sprites** | Browse all sprite sheets (character + object) with animated previews. |
| **Export** | Paste-to-Claude text format and JSON patch for the current view. Copy-to-clipboard button. |

Dev mode auto-enables debug mode (visible hotspot outlines) and skips the intro sequence.

<p align="center">
  <img src="docs/images/dev-panel-views.webp" width="400" alt="Dev Panel: the Views tab" />
  <img src="docs/images/dev-panel-objects.webp" width="400" alt="Dev Panel: the Objects inspector" />
  <br />
  <em>Dev Panel: the Views tab with metadata badges (left) and the Objects inspector with hotspot positions, sizes and states (right); the title bar also holds the <code>setting.dev_skip</code> shortcuts when a game declares them</em>
</p>

<p align="center">
  <img src="docs/images/dev-panel-sprites.webp" width="800" alt="Dev Panel: the Sprites browser" />
  <br />
  <em>Sprites tab: browse all sprite sheets with live animated previews, frame counts, and scale info</em>
</p>

### Standalone Visual Editor (`/editor.html`)

A full visual editor for drawing hotspot boxes, positioning sprites, and previewing animations on top of your actual background images:

```
http://localhost:5173/editor.html
```

Features:
- **Load any adventure** — paste an adventure JSON or load from the server
- **See actual sprites** — character and object sprites render with animation on the background
- **Draw hotspot boxes** — click and drag to create/resize object hotspot rectangles
- **Drag sprites** — reposition character and object sprites by dragging them
- **Character controls** — dropdown for sprite set and facing direction, play/pause animation
- **Shadow controls** — real-time sliders for offset, opacity, width, height, and directional skew per sprite per view
- **Floor tab** — draw the walkable floor and blocked areas, preview the hero at the mouse or as sample figures, and **Save to adventure.json** (dev server; refused for generated adventures)
- **Narration tab** — batch-generate voice clips for the adventure's lines with your own ElevenLabs key and download them as a zip
- **Toggle overlays** — show/hide hotspot boxes and sprite overlays independently
- **Coordinate readout** — live 960x720 coordinates as you move the mouse
- **3-tab export** — human-readable changes, JSON patch, and full view JSON

The editor reads your adventure JSON and renders everything the game engine would render, but lets you visually adjust positions and export the changes.

<p align="center">
  <img src="docs/images/editor-overview.webp" width="800" alt="Visual Editor: Follow the Water's spring pool with hotspots, sprites and the floor outline" />
  <br />
  <em>Visual Editor showing Follow the Water's spring pool: labelled hotspot boxes, the sprites, the floor outline and the Objects list</em>
</p>

<p align="center">
  <img src="docs/images/editor-floor.webp" width="400" alt="Visual Editor: the Floor tab" />
  <img src="docs/images/editor-sprites.webp" width="400" alt="Visual Editor: the Sprites tab with shadow controls" />
  <br />
  <em>The Floor tab, drawing the walkable floor with the hero previewed under the mouse (left), and the Sprites tab with the shadow sliders (right)</em>
</p>

### Debug Mode (`?debug`)

Add `?debug` to the game URL to show hotspot outlines without the full dev panel:

```
http://localhost:5173/?debug
```

Hotspots render with colored borders: red for navigation objects (`nav_*`), gold for interactive objects, and a blue or gold highlight on hover. This is the quickest way to verify your hitbox positions match the background art. The title bar's **Debug** button toggles the same view.

---


### Music and sound from code

No composer or sound library yet? Write the stand-ins as code, and replace them file by file later:

```bash
# A song is a small JSON file: tempo, chords and notes, played by AdLib-style FM voices (bass, harmonica, pad, brass, drums...)
python3 tools/chiptune.py adventures/my-adventure/audio/songs/theme.json adventures/my-adventure/audio/theme.mp3
python3 tools/chiptune.py --voices
```

`tools/sfx.py` is a Python library of effect and room-bed recipes (`clank`, `slam`, `knock`, `flush`, `buzz`, `drip`, `chime`, brass stings, `wind`, `hum`, `hiss`, ...) with `at()` to place a sound in a loop (`far=True` for "down the corridor"), `load()` for real recordings and `save()` to master at an exact loudness. Blackmarsh's `adventures/blackmarsh/scripts/make_audio.py` builds its whole soundtrack this way; the agent guide (`.claude/skills/adventure-builder/SKILL.md`, "Music and Effects From Code") explains how to write a cue that works.

## Registration & Testing

### Register Your Adventure

Add your adventure's folder name to `adventures/manifest.json`:

```json
[
  "tilly-and-the-attic-door",
  "blackmarsh",
  "my-first-escape"
]
```

### Run and Test

```bash
cd client
npm install      # First time only
npm run dev      # Start dev server at http://localhost:5173
```

Click through the splash, open **Play an adventure** and press **Play** on your adventure's card (or go straight to it with `?play=<id>`). The dev server reads your JSON fresh on every load: edit, save, refresh the page. Add `?view=<view_id>` to the URL to start in a specific view, or `?skipIntro` to skip the opening narration.

### Type-Check

```bash
cd client
npx tsc -b
```

This checks the engine code, not your JSON. For the JSON, use `tools/validate-adventure.mjs` and `tools/softlock-search.mjs` (see [Builder Tools](#builder-tools)).

### Common Issues

| Problem | Cause | Fix |
|---------|-------|-----|
| Adventure doesn't appear in list | Not in `adventures/manifest.json` | Add folder name to `manifest.json` array |
| "View not found" error | A `set_view` effect references a view ID that doesn't exist | Check spelling of view IDs |
| Object not clickable | Object ID not in the view's `objects` array | Add the object ID to the correct view |
| Item use does nothing | No `use_item` interaction matches | Add an interaction with `"verb": "use_item"` and the correct `"item"` ID |
| Background not loading | Wrong path in `background_file` | Path is relative to adventure folder: `"backgrounds/room.webp"` |
| No way back from close-up | Missing `back_label` on view or missing nav object | Add `back_label` to the close-up view |

---

## Packaging and Sharing

To give your adventure to someone else, pack it into an **adventure package**: one `.zip` with `adventure.json` and every picture and sound it uses. This is the format Steam Workshop items will use.

Every word in a shared adventure is shown as plain text, exactly as written: HTML, Markdown and links are never formatted or followed (a `<b>` shows as `<b>`), invisible formatting characters (direction overrides, zero-width spaces, control characters) are removed, and each text is cut at 4,000 characters (a title at 128, a tagline at 300). Write words, not markup (docs/STEAM.md → Untrusted builders).

```bash
node tools/pack-adventure.mjs adventures/my-first-escape
# validator: 0 error(s), 0 warning(s)
# packed 42 files (6.10 MB unpacked): audio/ 3.90 MB, sprites/ 1.70 MB, backgrounds/ 0.42 MB, …
# packages/my-first-escape.zip: 5.80 MB
```

- **The validator is the gate.** The tool runs `tools/validate-adventure.mjs` first, and if it finds errors it writes nothing. Pass `--views <prefix>` through when your later acts are still stubs.
- **What goes in.** It packs `adventure.json`, every file it references (any string naming an image, sound, video or font that exists in the folder), `design.md`, any `README` or `LICENSE` at the top, and every `CREDITS` file (they carry the attributions your licences ask for). Raw art, `source/` folders and build scripts stay out. Use `--with-sources` to pack the whole folder instead, for someone who wants to edit it.
- **Layout.** The files sit inside one top folder named after `metadata.id`, so unzipping it gives a ready adventure folder. The engine also accepts `adventure.json` at the top of the zip, so zipping your folder by hand works too.
- **Options.** `--out file.zip` writes somewhere else (the default is `packages/<id>.zip`, which git ignores), and `--list` prints every packed file. The timestamps are fixed, so the same folder always packs to the same bytes. `--report` lists the asset files `adventure.json` references and the ones it doesn't (raw and source art apart from the rest), to find leftovers and backups worth deleting (the validator also warns, in one summarised line, about files nothing references, and lists unused `audio/voice/` clips). `setting.dev_skip` is left out of the packed `adventure.json` (its buttons only show under `?dev`, and the repo keeps it for testing); `setting.passwords` ship, with any `from_dev_skip` copied into the password's effects.
- **Smaller PNGs, same pixels.** The packed copies of PNGs (never your files) are re-encoded by `tools/optimize-png.py`: `oxipng` or `optipng` if installed, otherwise Pillow at zlib level 9 in the smallest exact pixel format. A copy is kept only if it is smaller and decodes to exactly the same pixels; results are cached in `packages/.png-cache/`. Painted sprite sheets barely shrink this way (Tilly: 11.1 → 11.0 MB); pixel art shrinks a lot (Blackmarsh: 0.42 → 0.16 MB). `--lossy` quantizes them to 256 colours (`pngquant` if installed, else Pillow, dithered), which took Tilly's PNGs from 11.1 to 2.5 MB: check the sprites in the game before you publish one. `--no-optimize` packs the files as they are.
- **Size budget.** Over 10 MB (`--budget <MB>` to change it, 0 to turn it off) the tool warns and names the five biggest files. The usual culprits are long room beds and music (encode them at a lower bitrate) and talk sheets that repeat the whole figure for every mouth shape.
- **Keep your options with the adventure.** Put the flags your package needs in `<adventure>/pack.json`: `{"args": ["--compact-audio", "--lossy-match", "character_"]}`. They are added after the command line's own (which win), so every way of packing it (by hand, `make.py pack`, a CI job) packs it the same way. `pack.json` itself is never packed; `--no-pack-json` ignores it.

**Playing a package.** In the game, open **Play an adventure → Load an adventure file** (under the Steam Workshop tile) and pick the `.zip`, or drag it onto the Play an adventure page. The browser unzips it, makes a `blob:` URL for every file and points the asset resolver at them (`registerPackage()` in `client/src/engine/assetResolver.ts`), then starts the game. Nothing is uploaded anywhere. Leaving the game frees the files. A plain `adventure.json` still opens the same way, but its pictures and sounds can only come from the server's `adventures/` folder.

A package made before Adventure Engine called its games adventures (Dec 2026) has `scenario.json` instead of `adventure.json`: it still opens (from a zip, as a bare file, as a local adventure folder in the desktop app, or as a Workshop item), with the same checks; when a zip has both, `adventure.json` is used.

If a package can't be opened, a message says why: no `adventure.json` (or one buried more than one folder deep), JSON that doesn't parse, or an adventure with no views. A file the package lacks shows as a failed load, with a `[package] <path> is not in the adventure package` warning in the browser console, never as a same-named file from the server.

**Check it like a player.** With the dev server running:

```bash
node tools/check-package-in-browser.cjs packages/my-first-escape.zip          # or --drop to drag it in
```

It loads the package through the Play an adventure page in a real browser (Playwright) and checks that the first room's painting, the sprites and the room sound all come from the package, that nothing is fetched from `/adventures/`, and that there are no failed requests or page errors. It saves a screenshot: look at it.

---

## Building a Big Adventure From Scripts

You can write a one-room escape by hand. An adventure with eighty objects, a day loop, a dozen poses and a soundtrack is
harder. A line gets fixed in one place and not in another. A renamed flag breaks a puzzle three rooms away. Nobody
remembers how a sprite sheet was cut. Blackmarsh (four rooms and a pipe chase, about 80 objects, 34 items, a four-day
prison break that is proven winnable) is built from scripts instead. Its
[`scripts/README.md`](adventures/blackmarsh/scripts/README.md) is the model to copy (and see
[A half-generated adventure](#a-half-generated-adventure) for the road not to take).

### When to switch from hand-written JSON

Stay with hand-written JSON while the adventure is small: one or two rooms, a few dozen objects, no art to process.
Switch to a generator when any of these is true:

- **You repeat yourself.** The same dialogue opens on Hand and on Talk. Five objects share a warning. Every pose is the
  same twelve fields with different numbers.
- **Art comes from raw pictures.** Keying, splitting, scaling and aligning give frame sizes and positions that the JSON
  must match. A script that prints those numbers is easier to rerun than a person copying them across.
- **The game has state you can't check by eye.** A day loop, several one-way flags, rooms that open at set times. You
  will want to rebuild and re-prove it after every change.
- **Several people or agents work on it.** A diff of a generator is easy to read. A diff of a 10,000-line JSON file is
  not.

Switching costs little. `adventure.json` is plain data, so a first `build_adventure.py` can load the hand-written file and
write it back out unchanged with `write_json()`. Then you move one room at a time into Python.

### The generator is the source of truth

`adventure.json` is generated by `scripts/build_adventure.py`, and **nobody edits the JSON**. Every art file is made by a
script from the untouched raw pictures (`backgrounds/raw/`, `sprites/raw/`). Every sound is made by a script from a
recipe or a recording (`audio/source/`). Running a build twice gives the same bytes, so a diff of `adventure.json` shows
exactly what a change did.

Commit the generator from the first day, never only in a scratch folder. Say so at the top of the script:

```python
"""Writes Blackmarsh's adventure.json. This script is the source of truth: edit it, never the JSON by hand.

Run from the repo root:  python3 adventures/blackmarsh/scripts/build_adventure.py adventures/blackmarsh/adventure.json
then:                    node tools/validate-adventure.mjs adventures/blackmarsh/adventure.json
"""
```

Set `metadata.generated_by` (`tools/new-adventure.mjs --generated` sets it to `scripts/build_adventure.py`). A
`scripts/build_adventure.py` in the folder also counts. The visual editor's **Save to adventure.json** then refuses to
write, because the next build would wipe the edit. Draw in the editor, press **Copy JSON**, and put the numbers into
the script (for a floor, into that view's `walk_area`).

### Declare each object once, with advkit

**advkit** (`tools/advkit/`, documented in [its README](tools/advkit/README.md)) is the tested library these scripts
are written with. It was lifted from Blackmarsh's and Tilly's scripts.

```python
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../tools"))
from advkit.adventure import *          # M, SF, ADD, VIEW, DIE, I, obj, item, H, sprite, pose, Cues, write_json ...
from advkit import sprites as S        # the sprite pipeline
```

- `advkit.adventure` has the effect and condition helpers: `M` (message), `SF` (set flag), `ADD`/`REM`, `SHOW`/`HIDE`,
  `VIEW`, `DIE`, `WIN`, `SCORE`, `F`/`NF`, `HAS`, `ST`, `ANY`/`ALL`. It also has `I(verb, then, when, item=)` for an
  interaction, `obj()`, `item()`, `combo()`, `H()` for hints, `same_as()`, `pose()`, the cue pass (`Cues`), `patch()`
  and `write_json()` (the canonical format: `[x, y]` pairs on one line, real UTF-8).
- `advkit.sprites` keys, cleans, splits, scales and aligns sprites. It also handles palettes and pixel grids, puts
  sprites behind painted scenery and merges masked edits.
- `advkit.sfx` and `advkit.chiptune` are `tools/sfx.py` and `tools/chiptune.py`: effects, room beds and music from code.

**Declare each object once, in its room**, with everything about it: its lines, the item uses, its sprite, the spot
where the player stands, its warnings. Here is Blackmarsh's loose mirror in the showers:

```python
add(obj("shower_mirror", "Loose Mirror", "A small steel mirror hanging by one screw.", 701, 159, 59, 164, [
    I("look", M("A little steel mirror, hanging crooked by its last screw. Somebody got three out with their fingernails. The fourth won the argument.")),
    I("hand", M("One screw holds it. My fingernails won't turn it. I need something flat and stiff.")),
    I("talk", M("\"Mirror, mirror, on the wall...\" It wobbles. That's as far as it gets.")),
    I("use_item", M("The spork's too flimsy straight. If it were folded double, it'd make a decent screwdriver."), item="spork"),
    *[I("use_item", [M(f"{opening} fits the screw slot. A quarter turn, a squeak, another, and the mirror drops into my hand."),
                     ...,
                     ADD("steel_mirror"), HIDE("shower_mirror"), SHOW("mirror_gone"), SF("mirror_taken"), SCORE("mirror", 2)], item=x)
      for x, opening in (("bent_spork", "The folded spork handle"), ("hook_line", "The spork on the end of my line"))],
], color=ITEMC))
```

Some things to notice:

- **The helpers check your work as you write.** `obj()` refuses a hotspot off the 960x720 canvas. `I()` refuses a
  `use_item` without `item=`. A mistake stops the build instead of reaching a player.
- **Loops replace copies.** The two ways to free the mirror are one comprehension, so the two lines can't drift apart.
  `same_as(I("hand", ...), "talk")` gives the same dialogue on Hand and Talk.
- **Shared moments are functions.** `bend_spork(how)`, `send_order()` and `enter_chase()` sit at the top of
  `build_adventure.py` and are called wherever the moment happens.
- **Order still matters.** The engine runs the *first* interaction whose conditions hold, so specific ones go first.
  Hints are the other way round: the *last* match wins.
- **Thin local variants are fine.** Blackmarsh wraps `obj()`, `item()` and a one-row `sp()` sprite helper for its own
  defaults (scale 2.0, `items/<id>.png` icons). Keep such wrappers short, at the top of the script.

When a later pass has to change interactions found by search, use `patch()`. It fails if the search matches nothing.
Don't use plain search-and-replace, which fails silently when a line is reworded. Declaring things at the object is
always better.

The structure of Blackmarsh's generator, as written in its docstring: (1) shared moments, (2) the rooms in play order,
each room's objects then its view and hints, (3) items, combinations, flags, (4) art wiring, (5) the adventure's
`setting`, character, cycles and patrols, (6) sound.

### Tag sounds where the line is written

A sound belongs to the moment that makes it. Write it on the line, with `sfx=`:

```python
M("Oatmeal again. I eat it. The tray goes back through the slot.", sfx="slot_clank")
```

Some sounds belong to a thing appearing rather than to a line. For those, write a short **cue table**. This is
Blackmarsh's, from the end of `build_adventure.py`:

```python
# Effects are sfx= tags on the lines that make them. These sounds belong to a thing appearing instead:
# breakfast clanks through the slot whenever the tray comes back; the padlock snaps as the gate swings open.
cues = Cues()
cues.add(shows("tray"), "slot_clank")
cues.add(shows("gate_open"), "padlock_snap")
cues.apply(adventure)            # raises if a cue matched nothing; turns every sfx= tag into a play_sound
```

`cues.apply()` walks every effect list in the adventure: interactions, dialogue choices, branches, delays, `on_enter`,
combinations, events and dev skips. It adds a `play_sound` after each match. A cue that matches nothing is an error,
so a reworded line can't silently lose its sound. The tests are `says("door bangs shut", ...)` (a message containing
any of these words), `shows(obj)` and `effect_is("set_view", view="yard")`. `M(..., voice="key")` works the same way
for voice clips (`audio/voice/key.mp3`). `write_json()` refuses to write while a tag is still untranslated.

The sound keys are defined once in `setting.sounds`. The files come from `scripts/make_audio.py`, which builds room
beds, effects and music with `tools/sfx.py` and `tools/chiptune.py` (see
[Music and sound from code](#music-and-sound-from-code)).

### Art pipeline scripts

Every picture in the game is made by a script from a raw picture that is never edited. When a generated picture is
wrong, write a new prompt and get a new picture. Don't fix it in code. Scripts are for keying, scaling, aligning and
placing. Blackmarsh's art scripts, in the order `make.py art` runs them:

| Script | Reads | Writes |
| --- | --- | --- |
| `build_backgrounds.py` | `backgrounds/raw/*_raw.webp`, `backgrounds/edits/` | each room read on the painting's own pixel grid (one cell per game pixel, never averaged, no palette cut) at 480x270 game pixels, drawn 4x; `MERGES` takes a box from a mask edit, `ERASE` paints out what a sprite replaces |
| `build_state_sprites.py` | the rebuilt rooms and `backgrounds/edits/` | the after-state of each mask edit (an open grille, the dummy, the open gate) |
| `build_gus.py` | `sprites/raw/gus_*` | the hero's idle, walk and talk sheets and every pose |
| `build_people.py` | `sprites/raw/preacher_raw`, `faces_raw` | Preacher in the yard, the faces at the door window |
| `build_props.py` | `sprites/raw/*` | Dunleavy behind the gate, the camera, drone, tray, shower fan and drips, the chow hall people, `items/*.png` |

Order matters. The state sprites read the rebuilt backgrounds, and the props are composited onto the state sprites.

**The scripts print the numbers the JSON needs**, and `build_adventure.py` holds them. `build_gus.py` ends with:

```python
print(f'standing frame {W}x{H}; kneel {KW}x{KH}; saw {SW}x{SH}; lie {LW}x{LH}; mirror {AW}x{AH}; slot {OW}x{OH}; crawl ... (all drawn at scale 2.0)')
```

and the generator's art wiring section uses them:

```python
# ── Gus's poses: shown in his place while they play (see pose()); hotspot = the sprite's screen size ──
for oid, x, y, w, h, cols, fps, scale, extra in [
        ("gus_kneel_bail", 598, 612, 65, 95, 2, 2, 2.0, {}),
        ("gus_crouch", 760, 640, ...),                 # every pose at scale 2.0: one sprite pixel = one game pixel
        ("gus_crawl", 486.5, 596, ...),
        ...]:
    o = add(obj(oid, "Gus", "Me.", x, y, int(w * scale), int(h * scale / 0.75), [], visible=False, color=PERSON,
                sprite=sp(oid, w, h, cols, fps, scale, pass_through=True, **extra)))
```

An interaction plays a pose with `pose("gus_crouch", 3) + send_order()`. `pose()` hides the player and shows the pose
sprite in his place. After three seconds it hides the sprite, brings him back and runs its `after=` effects. Effects
added with `+`, like `send_order()` here, run straight away, while the pose plays.

`pose()` writes that as three effects (start_hiding, show_object, delay_then). New adventures can use the `play_pose`
effect instead, through `play_pose("gus_crouch", 3, then=[...])`: one effect, and `steps=[(obj, seconds), ...]` plays
a climb, a sit and a climb down in turn. Tilly's `build_adventure.py` uses it for every pose.

For a new adventure, write the art scripts with `advkit.sprites` instead of copying Blackmarsh's local helpers. The
[advkit README](tools/advkit/README.md) walks through the eight steps: key the blue, clean the mask, split into frames,
scale, line up, make sheets, set the colours, and make the sprite belong in the room. **In a pixel-art game, every
picture is read on its own pixel grid with `advkit.pixgrid`** (never averaged, never resampled by a fraction, no
palette cut), sprites go in at scale 2.0 in a 480-wide game, and `python3 tools/check-pixel-art.py <adventure.json>`
proves it ([ART_GUIDE → Pixel-Art Games](docs/ART_GUIDE.md#pixel-art-games)). The agent guide's
"Build Scripts: Let Code Line Up the Art" lists what Gemini gets wrong and the new prompt that fixes each problem.

### Start one: `tools/new-adventure.mjs`

```bash
node tools/new-adventure.mjs the-haunted-lighthouse --title "The Haunted Lighthouse" --generated
```

With `--generated` (the same as `--template showcase`) this writes `adventures/the-haunted-lighthouse/` in the house
style: four rooms on 480x270 pixel-art stand-ins, a hero who talks to camera, a narrated opening, a warned death,
secrets, a password, and a route that wins; it validates, and the showcase checklist passes all but the card's hover
loop. You replace its rooms, puzzles, words, pictures and voices with your own. Without `--generated` you get a
one-room `adventure.json`, `design.md` and a placeholder painting (`backgrounds/room.png`, "Replace me") to paint
over, for editing by hand. Play it at `http://localhost:5173/?play=the-haunted-lighthouse` on the dev server: it is
not added to the Play page (that list is the shipped adventures; `--register` adds it if you maintain your own copy),
and you share it as a package (Packaging and Sharing below). `--author "Your Name"` puts your name in the credits;
`--locale en-GB` holds the lines to British spelling (en-US by default). `--out-dir <dir>` puts the adventure
somewhere else, so you can try it in a scratch folder first. `--force` writes into an existing folder, overwriting
its files.

| File | What it is |
| --- | --- |
| `scripts/build_adventure.py` | the generator, on advkit: grow the game here |
| `scripts/make.py` | one command per job: `art`, `pictures` (Gemini, within `caps.json`), `voices` (ElevenLabs, within `caps.json`), `audio`, `adventure`, `check`, `showcase`, `prove`, `play`, `capture`, `pack` |
| `scripts/runbook.json`, `caps.json`, `prompts/slots.json` | every picture and voice still a stand-in, each a complete prompt; the spending caps; the theme's words for the prompts |
| `scripts/make_audio.py` | stand-in effects, a room bed and a tune from `tools/sfx.py` and `tools/chiptune.py` |
| `scripts/playthrough/route.json`, `tour.json` | the winning route and the picture tour, for the shared harness |
| `scripts/README.md`, `requirements.txt` | what each script does; the Python packages |

Keep `scripts/README.md` up to date as the game grows: one table row per script, with what it reads and writes. Blackmarsh's
README is the model.

### `make.py`: one command per job

Blackmarsh's `make.py` runs its steps in a fixed order, whatever order you name them in:

```bash
python3 adventures/blackmarsh/scripts/make.py all             # art, audio, adventure, check, prove
python3 adventures/blackmarsh/scripts/make.py art             # backgrounds, state sprites, Gus, people, props and icons
python3 adventures/blackmarsh/scripts/make.py audio           # room beds, effects and music
python3 adventures/blackmarsh/scripts/make.py adventure check  # after any change to build_adventure.py
python3 adventures/blackmarsh/scripts/make.py check --strict  # before committing
python3 adventures/blackmarsh/scripts/make.py prove           # the soft-lock milestones
python3 adventures/blackmarsh/scripts/make.py play /tmp/blackmarsh   # the review harness (dev server running)
```

`check` runs the validator and writes the puzzle graph (`puzzle-graph.md`). `check --strict` writes nothing. It
rebuilds `adventure.json`, `puzzle-graph.md` and `walkthrough.md` in a temp folder, compares them with the committed
files, and exits 1 with a short diff if they differ. Drift means someone edited a generated file by hand, or changed a
script and didn't rebuild. Either way, fix the script and rebuild. A scaffolded `make.py` has the same
`check --strict` for its `adventure.json`.

### The playthrough harness: route and tour

The shared harness in `tools/playthrough/` ([README](tools/playthrough/README.md)) plays an adventure in a real browser
the way a player would. It records everything a reviewer needs. Two files in the adventure's `scripts/playthrough/`
drive it:

- **`route.json`** is the winning route, in the order a person plays it. Its `note` steps become the walkthrough's
  chapters:

  ```json
  [
    { "do": "note", "text": "Day 1, morning: the cell" },
    { "do": "interact", "obj": "tray", "verb": "hand" },
    { "do": "interact", "obj": "cell_door", "verb": "talk" },
    { "do": "choose", "label": "Yard" },
    { "do": "combine", "a": "fishing_line", "b": "bent_spork" },
    { "do": "waitcycle", "cycle": "camera_sweep", "phase": "away" },
    { "do": "interact", "obj": "treeline", "verb": "use_item", "item": "steel_mirror", "wait": 2500 }
  ]
  ```

- **`tour.json`** is a list of stops. Each one sets up a state with engine effects and takes one picture: every room in
  every state, every pose, every death and the win.

  ```json
  [
    { "name": "cell-morning", "effects": [] },
    { "name": "cell-evening", "effects": [{ "type": "set_flag", "flag": "time", "value": "evening" }, ...] }
  ]
  ```

```bash
node tools/playthrough/play.cjs blackmarsh /tmp/blackmarsh/play        # a log with a screenshot per step; exits 1 unless it wins cleanly
node tools/playthrough/tour.cjs blackmarsh /tmp/blackmarsh/tour        # a picture per tour stop, and index.md
python3 tools/playthrough/audio_facts.py blackmarsh /tmp/blackmarsh/audio.md     # every sound, its length and loudness; voiced and unvoiced lines
python3 tools/playthrough/script_dump.py blackmarsh /tmp/blackmarsh/script.md    # every line a player can read, where and when
python3 tools/playthrough/walkthrough.py blackmarsh /tmp/blackmarsh/play/log.md  # walkthrough.md from the route, quoting the game
```

`make.py play <dir>` runs all five. A step that can't be taken (no such choice, no dialogue open) counts as a **route
error**. The run must end with the win and 0 route errors. The walkthrough is generated from the route, so it can never
describe a route that doesn't win. The six-reviewer review panel (agent guide, "The Review Panel") reads these files and
judges what a player sees, hears and reads.

### Prove it in milestones

`tools/softlock-search.mjs` explores every state the real engine can reach. It works in layers and frees what can't be
reached again, so one search goes a long way. For a whole game, raise the cap:

```bash
node --max-old-space-size=12000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --max 400000000 --goal win
```

A big game can still run to tens of millions of states and take a long time. Re-proving after every puzzle change
should take minutes. So prove the game in stages, each one exhaustive, each starting where the last one ended:

1. **Pick milestones that every winning route passes through**, at one-way flags the rest of the game depends on. In
   Blackmarsh these are the kite read, the order sent, the guard bribed and drop day. Each goal needs a value:
   `--goal flag:bribed=true`. `flag:bribed` alone is never met, so every state looks soft-locked.
2. **Give each milestone a shortcut in `setting.dev_skip`**: a label and the effects that set what a player would have
   by then (items, flags, object states, the day). Write it in the generator next to the puzzles it skips:

   ```python
   "dev_skip": [{"label": "Skip: drop day", "effects": [
       *[ADD(i) for i in ("styrofoam_cup", "hook_line", "pencil_stub", "stamp_book", "steel_mirror", "dummy_head", "sheet_strip")],
       *[SF(f) for f in ("met_preacher", "kite_received", "kite_read", "order_sent", ...)],
       SF("time", "morning"), SF("sched", "yard"), SS("toilet", "dry"),
       VIEW("cell")]}, {"label": "Skip: plan sent", ...}, {"label": "Skip: kite read", ...}],
   ```

3. **Search each stage** from its shortcut to the next milestone. Leave out rooms that can't matter yet with
   `--exclude <view prefix>`:

   ```bash
   N="node --max-old-space-size=12000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --max 400000000"
   $N --exclude chow --goal flag:kite_read=true                  # the start to the kite read
   $N --from-dev-skip --dev-skip 2 --goal flag:order_sent=true   # "Skip: kite read" to the order sent
   $N --from-dev-skip --dev-skip 1 --goal flag:bribed=true       # "Skip: plan sent" to Dunleavy bribed
   $N --from-dev-skip --dev-skip 0 --goal win                    # "Skip: drop day" to the win
   ```

Every stage must say `exhaustive` and `SOFT-LOCKED states: 0`. Put the commands in `make.py prove`, so re-proving is
one command. `--then '<effects JSON>'` runs extra effects after the shortcut (to start a segment one step further on).

**Keep the shortcuts honest.** If a change of flags breaks a shortcut, the search starts from a state no player can
reach, and its proof means nothing. Fix the shortcut in the generator. The shortcuts are also testing buttons in the
game, but **only under `?dev`**: players never see them. Keep them: `pack-adventure.mjs` leaves `dev_skip` out of the
package, so a published adventure never carries them.

**Give players a password at each milestone.** Like an old console game's codes, `setting.passwords` lets a player type
a short code (on the adventure's card, or **Enter a code** in the ☰ menu) and start a fresh game at that milestone; the
game shows him each code when he gets there ("Password · YARD BIRD · write it down"), pins it in the journal and lists
it under **Codes** in the ☰ menu. One line per milestone, from the shortcut you already prove:

```python
"passwords": [{"id": "drop_day", "title": "Drop day, and Dunleavy's been paid", "code": "YARD BIRD", "from_dev_skip": 0,
               "effects": [{"type": "add_score", "id": "bribe", "points": 3}, ...],   # the points earned by then, with their ids
               "reveal_when": [F("bribed"), F("shakedown_done")]}],
```

Codes are 4 to 12 letters and digits 2-9 (no 0 or 1), matched without case, spaces or hyphens; theme them to the game.
Unlike `dev_skip`, passwords ship in the package (a `from_dev_skip` is copied in). If a shortcut says tester lines
("Skipped to … (testing only)"), copy its effects without the messages instead of `from_dev_skip` (the validator warns).
Prove a code's own state with `softlock-search.mjs --from-password <id> --goal win` (it builds the state exactly as the
game does). In a short or gentle game, `"passwords_banner": false` keeps reached codes out of play: they go to the
journal and ☰ → Codes without a banner. Full reference: ADVENTURE_SCHEMA → Passwords.

### See the puzzle chain: `tools/puzzle-graph.mjs`

```bash
node tools/puzzle-graph.mjs adventures/blackmarsh/adventure.json --out adventures/blackmarsh/puzzle-graph.md
```

This draws the main chain as a Mermaid flowchart. It works back from the win: what each step needs (items, flags,
object states), the action that takes it, and what it gives. Add `--all` for every step, not only those on the way to
the win. `--ignore time,sched,went_out` (the default) leaves out bookkeeping flags such as a day loop. `make.py check`
regenerates it, so the chart in the repo always matches the game. Read it after a puzzle change: a step that no longer
connects to the win is a dead branch, and a long single line is a chain with no choices in it.

### Package it with its sources

`node tools/pack-adventure.mjs adventures/<id>` zips what a player needs (see [Packaging and Sharing](#packaging-and-sharing)).
For a scripted adventure, two options matter:

```bash
node tools/pack-adventure.mjs adventures/blackmarsh --report         # asset files adventure.json uses and doesn't, raw/source art apart
node tools/pack-adventure.mjs adventures/blackmarsh --with-sources   # the whole folder: scripts, raw/ and source/ art, design notes
```

`--report` lists the files in the folder that `adventure.json` uses and those it doesn't, by folder. It counts the
`raw/` and `source/` folders separately as source art. Use it to find leftovers and backups worth deleting. A player's
package leaves the scripts and raw pictures out. `--with-sources` packs the whole folder (minus caches) for another
builder, who can then rebuild every file with `make.py all`. Blackmarsh is 4.6 MB to play and 18.2 MB with its sources.

### A half-generated adventure

An adventure that starts as hand-written JSON and grows scripts piece by piece shows the other road, and its costs.
Our first flagship went that way (it is retired now, and taught us the engine): its `adventure.json` was generated in
parts that each patched it in place, and for a while passes patched the built file afterwards (a 1,000-line
search-and-replace "voice pass", death sounds, footsteps). Each needed a fixed run order, and a rebuild could undo a hand
edit nobody remembered. Two checks follow from that:

- **Idempotence.** Copy the folder to a temp dir and run the adventure steps twice: the second run must change nothing,
  and the committed `adventure.json` must match a fresh rebuild. A difference is a hand edit a script will undo, or a
  script that wasn't re-run.
- **A list of what is hand-written.** Blackmarsh's **[`FEATURES.md`](adventures/blackmarsh/FEATURES.md)** is the
  shape: each row is something you see or hear, with the id to search for in `adventure.json`, the schema section that
  explains it, and the script that writes it, or **by hand**. For a big adventure that others will learn from, write
  one. It is the fastest way to answer "how did they do that?".

The lesson: an adventure that is all generated (Blackmarsh, Follow the Water, every game on the Play page) needs only
`check --strict`. Fold every after-pass into the generator that writes the thing, write each line in its final words
there, and start generated.

### Worked example: change one puzzle

In Blackmarsh, the shower's loose mirror comes free with the bent spork or the hook line. Say the spork should no
longer be enough: Gus must use the hook line.

1. **Change the generator.** In `adventures/blackmarsh/scripts/build_adventure.py`, find the `shower_mirror` object and
   take `bent_spork` out of the list of items that turn the screw. Give the spork a line of its own that points at the
   answer, so the click isn't silent:

   ```python
   I("use_item", M("The spork bends against the screw. I need more reach, and something to grip with."), item="bent_spork"),
   ```

   Update the hint that names the spork, and any `dev_skip` shortcut that hands out the mirror.
2. **Rebuild and validate.**

   ```bash
   python3 adventures/blackmarsh/scripts/make.py adventure check
   ```

   The validator must say `0 error(s), 0 warning(s)`.
   `git diff adventures/blackmarsh/adventure.json` shows just the mirror's interactions and the hint.
3. **Re-prove.** The mirror is in the stage that ends with the kite read, so re-run that stage. Re-run later stages
   too if the change affects what a later shortcut must hold:

   ```bash
   node --max-old-space-size=12000 tools/softlock-search.mjs adventures/blackmarsh/adventure.json --max 400000000 \
     --exclude chow --goal flag:kite_read=true
   ```

   The hook line now has to exist before the showers. If the search finds a state where the spork was the only way,
   it reports that state as soft-locked, with the action that caused it.
4. **Replay.** The route still uses the spork on the mirror, so the playthrough now logs a route error. Change that
   step in `scripts/playthrough/route.json` to the hook line, after the step that makes the line, then run:

   ```bash
   python3 adventures/blackmarsh/scripts/make.py play /tmp/blackmarsh
   ```

   It must end with the win and 0 route errors. It rewrites `walkthrough.md` with the new step and its line.
5. **Check and commit.** `make.py check --strict` must report no drift. Commit `build_adventure.py`, `adventure.json`,
   `puzzle-graph.md`, `walkthrough.md` and `route.json` together.

### Checklist for a scripted adventure

- [ ] `scripts/build_adventure.py` writes `adventure.json`; `metadata.generated_by` names it; nobody edits the JSON.
- [ ] Each object is declared once, in its room, with its lines, item uses, sprite, walk spot and warnings.
- [ ] Shared moments are functions, and repeated interactions use loops or `same_as()`, not copies.
- [ ] Every sound is an `sfx=` tag on its line or a row in the cue table; `cues.apply()` runs before `write_json()`.
- [ ] Raw pictures and recordings are kept untouched; every game file is rebuilt from them by a script.
- [ ] Art scripts print the frame sizes and positions, and `build_adventure.py` holds those numbers.
- [ ] `scripts/README.md` lists every script with what it reads and writes; `requirements.txt` lists the packages.
- [ ] `make.py all` rebuilds everything from scratch, in a fixed order.
- [ ] `make.py check --strict` reports no drift, and the validator shows 0 errors and 0 warnings.
- [ ] Each milestone has a `dev_skip` shortcut, and each stage of `make.py prove` says `exhaustive` with 0 soft-locked.
- [ ] Each milestone has a player password (`setting.passwords`, shown when he gets there), and each code's state is proved (`--from-password`, or the milestone proof it copies).
- [ ] `route.json` wins with 0 route errors; `tour.json` covers every room in every state, every pose, death and the win.
- [ ] `walkthrough.md` and `puzzle-graph.md` are regenerated and committed with the change.
- [ ] `pack-adventure.mjs --report` shows no leftovers worth deleting.
- [ ] Before release: the package is checked with `tools/check-package-in-browser.cjs` (packing leaves `setting.dev_skip` out).

---


## Design Patterns

The schema supports **30 proven design patterns** drawn from classic adventures, horror, immersive sims, puzzle games, stealth, escape rooms, and narrative games. Here are the most useful:

### Essential Patterns

| Pattern | Description | Example |
|---------|-------------|---------|
| **Gateway Puzzle** | First puzzle has zero prerequisites. Build confidence. | Look at desk → find key. No conditions. |
| **Dependency Chain** | A → B → C → D. Each step unlocks the next. | Get nail → pry board → find box → get cutters → cut mesh → escape |
| **Fork** | Two independent branches converge. Prevents bottlenecks. | Branch A gives note half, Branch B gives other half → combine → code |
| **Lock and Key** | Item/knowledge required to pass a gate. | Key unlocks door. Code opens safe. Keycard opens elevator. |
| **Knowledge Gate** | Nothing physical blocks progress — only knowing the answer. | Read date on calendar → enter it into keypad |
| **Dual-Purpose Item** | Item solves one puzzle AND carries a clue for another. | Key opens drawer. Examining key reveals room number. |
| **Noise Tradeoff** | Louder action = faster progress but higher risk. | Smash window (fast, loud) vs. pick lock (slow, quiet) |
| **Multi-Path Solution** | Same puzzle, multiple solutions with different costs. | Door: pick lock (quiet) / kick down (loud) / find key (slow) |

### Advanced Patterns

| Pattern | Description |
|---------|-------------|
| **Nested Secret** | Object unfolds through layers of examination |
| **Progressive Reveal** | Each puzzle reveals more of the environment |
| **False Summit** | Player thinks they can escape, then one more obstacle |
| **Bait and Punish** | Obvious action is a trap — punishment teaches caution |
| **Red Herring** | Fake puzzle that wastes time/noise |
| **Distraction Window** | Create a timed opportunity to act while enemy is occupied |
| **Trap Setting** | Player sets traps in advance for the killer |
| **Moral Fork** | Choice between two mutually exclusive outcomes |
| **Accomplice** | NPC that helps if you earn their trust |
| **Camouflage** | Hide evidence of your actions |

For complete documentation of all 30 patterns with JSON examples, see [`docs/ADVENTURE_SCHEMA.md`](docs/ADVENTURE_SCHEMA.md).

---

## Art Direction

The Adventure Engine's default look is **1990 VGA pixel art**: rooms, characters, portraits and item icons drawn with big, hard, visible pixels on one shared grid (Blackmarsh is built this way). Painted rooms (Tilly) are an option you choose; their prompts are in [docs/ART_GUIDE.md](docs/ART_GUIDE.md).

### Style Guidelines

- **VGA pixel art**: `setting.pixel_art: {"width": 480, "height": 270}`, each game pixel a 2x2 block on screen, sprites at `scale: 2.0` (320x180 at `scale: 3.0` for a deliberately chunkier, earlier look)
- A limited palette, flat colour with dithered shading, crisp dark outlines; NOT painterly, NOT 3D rendered
- **16:9 pictures, 1920x1080**, read on their own pixel grid down to the game size (`tools/advkit/pixgrid.py`) and drawn back up with hard pixels
- **Saturated colours** even in dark scenes: shadows have visible blue/purple
- One palette across every room; sprites with exactly the rooms' pixel size

### Gemini Prompt Formula

For generating backgrounds with Google Gemini (Nano Banana), every prompt should follow this pattern. Paste the prompts into Gemini yourself, or let your agent make the pictures through the Gemini API with `tools/advkit/imagegen.py` (your own API key, billed per picture: about 4 to 13 US cents each); the agent guide's "Making the Pictures Yourself" covers the setup and how to keep the bill small.

**Opening:**
```
Pixel art game background in the style of a 1993 VGA point-and-click adventure game, drawn at a resolution of 480x270 pixels and scaled up 4 times with hard square pixels to 1920x1080: every pixel is a clearly visible 4x4 block. A limited 256-colour palette, flat colour areas with dithered shading, crisp dark outlines, no anti-aliasing, no blur, no smooth gradients. NOT painterly, NOT a smooth digital painting, NOT 3D rendered, NOT photorealistic. 16:9, 1920x1080.
```

**Middle:**
*(Your specific scene description: be extremely detailed about what's in the frame, what's visible, what doors/passages exist, and where, as fractions of the frame)*

**Closing:**
```
Seen straight on from a little above eye height, with the floor clear and open where a person would stand. Saturated colours even in the shadows: [name the palette]. No people, no living creatures. No text, no letters, numbers or labels anywhere, no UI.
```

### Background Tips

- Be **extremely specific** about doors, passages, and exits in your prompts: the player needs to see where they can go
- Describe **lighting direction** and **color temperature** for consistency
- Name the **color palette** explicitly (e.g., "amber ceiling lights, teal organic walls, green floor glow")
- A picture that comes back smooth or finely pixelled gets a new prompt, never a code fix; `python3 tools/check-pixel-art.py adventure.json` proves every picture is in whole game pixels

### Creating Sprite Sheets

> **Talking poses, small files:** a pose that talks (a hero sitting, riding) doesn't need the whole sheet again per mouth shape. Blend the mouths as a full talk sheet, then cut it to mouth patches with `advkit.sprites.talk_overlay()` and set `talk_overlay` on the sprite (rows are mouth shapes, one `anchor` per column). Tilly's sit went from 3.3 MB to 0.11 MB. See ADVENTURE_SCHEMA → Talking overlays; check it with `tools/check-talk-overlay-in-browser.cjs`.

Character and object sprites use **sprite sheets** — a single PNG with animation frames laid out in a grid (columns = frames per direction, rows = directions).

#### AI Image Generation Workflow

When generating sprite frames with AI tools (Gemini, DALL-E, etc.), generate on a **flat pure blue (`#0000FF`) background** and key it out with the repo tool:

1. **Prompt** for pixel art with the rooms' own pixel size (attach the room; not painterly), ending with: *"Flat solid pure blue (#0000FF) background, no cast shadow, no floor, no text. Absolutely no blue tones anywhere on the object itself."*
2. **Key, despill and trim:**
   ```bash
   convert input.webp input.png   # if the generator gave you WebP
   node tools/process-chromakey-sprite.mjs input.png --cols 4 --padding 0 --threshold 110 --out sprites/walk.png
   ```
   `--cols` is the number of frames in the strip. The tool removes the background, neutralises blue fringe on edges, crops every frame to the same tight size, and prints the `sprite` JSON block to paste.
3. **Check** the result on dark and light backdrops (`convert out.png -background black -flatten check.png`).

**Why pure blue?** It barely overlaps skin, earth tones, rust, bone, or greens. Grey or checkerboard backgrounds are much harder to remove because grey overlaps shadows. If your object is blue, use green (`#00FF00`, `--color 0,255,0`).

The complete guide, with prompt templates, the prompts that shipped, sizing, placement, icons and in-game verification, is **[docs/ART_GUIDE.md](docs/ART_GUIDE.md)**.

#### Sprite Sheet Layout

```
┌─────┬─────┬─────┬─────┐
│ F0  │ F1  │ F2  │ F3  │  Row 0: direction[0] (e.g., "right")
├─────┼─────┼─────┼─────┤
│ F0  │ F1  │ F2  │ F3  │  Row 1: direction[1] (e.g., "down")
└─────┴─────┴─────┴─────┘
  columns: 4, rows: 2
```

- All frames must be the **same pixel dimensions** (`frame_width` × `frame_height`)
- All sprite sets for a character must share the same frame dimensions (the engine uses a single `frame_width`/`frame_height` for all sets)
- Left-facing is handled automatically via CSS horizontal flip — you only need right-facing frames
- Static sprites (idle poses) use `frame_rate: 0` and `"frame": 0` in the placement

#### Sprite Shadows

Any sprite (character or object) can have a shadow ellipse rendered beneath it to ground it visually. Shadows are configured with offset, size, and opacity controls.

**Object sprite shadow** — add `shadow` alongside `sprite` on the object:
```json
{
  "id": "cataloguer_robot",
  "sprite": { "file": "sprites/robot.png", ... },
  "shadow": {
    "offset_x": 0,
    "offset_y": 2,
    "width": 60,
    "height": 12,
    "opacity": 0.7
  }
}
```

**Character shadow** — set `shadow` on the top-level `character` config for global defaults. Override per-view by adding `shadow` to the view's character placement:
```json
"character": {
  "x": 480, "y": 550, "facing": "down", "sprite_set": "idle",
  "shadow": { "offset_y": 5, "opacity": 0.9, "width": 70, "height": 14 }
}
```

Shadow properties: `offset_x` (horizontal shift in screen pixels), `offset_y` (vertical shift, negative = closer to sprite feet), `width`, `height`, `opacity` (0–1), `color` (CSS color string), `skew_x` (degrees, directional shadow — positive = light from left, negative = light from right). All optional with sensible defaults. Use the visual editor's shadow sliders (including Skew X) to dial in values per view.

#### Splicing Tool

For combining separate frame images into a sprite sheet:

```bash
node tools/splice-sprites.mjs frame1.png frame2.png frame3.png --cols 3 --output sheet.png
```

---

## Voiceover Narration

### The route the showcases use: the connector and `advkit.voice`

1. **Freeze the words first.** Record after the script audit and the first review round: a line whose words change afterwards loses its clip. Record the payoffs first (the opening, the combination, the solve, the win).
2. **Record one take per line** through the ElevenLabs connector (Eleven v4, a short acting cue per line, a small test batch before a big one). Keep each raw take untouched under `audio/voice/source/`.
3. **List the takes in a takes file**, `scripts/voice_takes.json`, each with its file, the clip name and the line's **exact text as the game shows it** (no acting cues):

   ```json
   {"target_lufs": -16,
    "takes": [{"take": "audio/voice/source/r1/door_proud.mp3", "clip": "door_proud",
               "text": "Left to right, just like reading! Grandpa's going to be so proud."}]}
   ```

4. **Install them:** `python3 tools/advkit/voice.py scripts/voice_takes.json` (from the adventure folder) trims the silence, masters each take to -16 LUFS under a limiter, writes `audio/voice/<clip>.mp3` and merges `audio/voice/voices.json` (exact text → clip). Running it again changes nothing; `--force` re-installs.
5. **Attach them by exact text** in your generator: `voice.attach(adventure, json.load(open("audio/voice/voices.json")), keys=(("text", "voice"), ("nudge", "nudge_voice"), ("reason", "voice")))`. A reworded line simply goes unvoiced instead of saying the old words; the validator errors if a line's clip was recorded for other words and warns about takes that aren't attached.
6. **Lines that follow lines** wait for each other: `voice.talk(line1, line2, ...)` builds one `sequence` effect whose beats wait for the clip before them, so a re-recorded take re-times itself. Never delay a line by the clip lengths before it.
7. **Check:** `python3 tools/advkit/voice.py --report adventure.json` lists how many lines are voiced, which were reworded since recording and which clips nothing uses.

Full reference: [tools/advkit/README.md → Voices](tools/advkit/README.md#voices-advkitvoice).

### The older route: a batch tool with an API key

The engine supports voiced narration via the ElevenLabs TTS API. A batch generation tool extracts all player-facing text from your adventure JSON and produces MP3 files.

### Setup

1. Create a free ElevenLabs account at [elevenlabs.io](https://elevenlabs.io)
2. Get your API key from Profile → API Keys
3. Pick a voice ID (use `--list-voices` to browse)

```bash
export ELEVENLABS_API_KEY=your_key_here
export ELEVENLABS_VOICE_ID=your_voice_id
```

### Usage

```bash
# Preview what would be generated (no API calls)
node tools/generate-voiceover.mjs my-adventure --dry-run

# Generate only intro narration (smallest quota usage)
node tools/generate-voiceover.mjs my-adventure --filter intro

# Generate all voiceover
node tools/generate-voiceover.mjs my-adventure

# Re-generate existing files
node tools/generate-voiceover.mjs my-adventure --force
```

### Text Categories

The tool extracts text from these sources in your adventure JSON:

| Category | Source | Typical Use |
|----------|--------|-------------|
| `intro` | `setting.intro_text[]` | Opening narration |
| `intro` | `setting.intro_scenes[].lines[]` | Intro cinematic lines (the clip goes in each line's `voice`) |
| `ambient` | `setting.ambient_text`, phase ambient text | Room descriptions |
| `message` | Interaction `response` / `message` effects | All gameplay text |
| `dialogue` | Messages inside `show_dialogue` choices | Conversation responses |
| `gameover` | `game_over` effects, win/lose descriptions | Ending narration |
| `hint` | View hints, global hints | Help text |

### Output

Generated files go to `adventures/<id>/audio/voice/` with a `manifest.json` mapping each file to its source text and location in the JSON. Files are named by stable IDs (`intro_001.mp3`, `msg_042.mp3`, etc.).

### Quota Tips

ElevenLabs free tier gives ~10,000 characters/month (resets monthly). Prioritize by category:
- **Intro narration** first (`--filter intro`) — highest impact, fewest characters
- **Game over** next (`--filter gameover`) — dramatic moments
- **Key messages** last — use `--filter message` but expect many entries

---

## Full Schema Reference

For the complete specification — all condition types, effect types, puzzle widget configurations, killer AI parameters, event triggers, hints, solution paths, validation rules, and all 30 design patterns with JSON examples — see:

**[`docs/ADVENTURE_SCHEMA.md`](docs/ADVENTURE_SCHEMA.md)**: every field, with examples (about 2,600 lines).

---

*Adventure Engine — where every game is just a JSON file away.*
