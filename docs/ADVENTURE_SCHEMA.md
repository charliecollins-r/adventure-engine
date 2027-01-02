# Adventure Engine: Adventure Schema Specification

> Version: 1.0-draft
> The reference for every field of an Adventure Engine adventure. An adventure is one JSON file plus the pictures and sounds it names; nothing in the engine changes for a new one.
> New here? [ADVENTURE_BUILDER.md](../ADVENTURE_BUILDER.md) walks you through a first adventure; come back to this page to look things up.

---

## Table of Contents

1. [Overview](#overview)
2. [File Structure](#file-structure)
3. [Schema Root](#schema-root)
4. [Metadata](#metadata)
5. [Setting & Views](#setting--views)
6. [Flags](#flags)
7. [Items](#items)
8. [Combinations](#combinations) · [Item Consumption](#item-consumption-tools-vs-ingredients)
9. [Objects](#objects)
10. [Interaction Verbs](#interaction-verbs)
11. [Conditions](#conditions)
12. [Effects](#effects)
13. [Puzzle Widgets](#puzzle-widgets)
14. [Phases](#phases)
15. [Events](#events)
16. [Killer AI](#killer-ai)
17. [Win & Lose Conditions](#win--lose-conditions) · [Secrets](#secrets)
18. [Hints](#hints) · [Journal](#journal) · [Portraits](#portraits) · [Pixel Art](#pixel-art) · [Size and perspective](#size-and-perspective) · [Particles](#particles)
19. [Solution Paths](#solution-paths)
20. [Validation Rules](#validation-rules)
21. [Design Patterns](#design-patterns)
22. [Complete Example](#complete-example)
23. [Intro Cinematic](#intro-cinematic) · [Cutscenes and a playable prologue](#cutscenes-and-a-playable-prologue)

Also under [Events](#events): [Patrols and the game clock](#patrols-and-the-game-clock), [Meters](#meters), [Cycles](#cycles), [Checkpoints](#checkpoints), [Pursuers](#pursuers-behind-walls), [Security feeds](#security-feeds-viewcctv), [Player actions](#player-actions), [Rhythm widget](#rhythm-widget).

---

## Overview

An Adventure Engine adventure is a single-player escape room. The player is the captive — trapped in a room, solving puzzles to escape before an AI-controlled killer catches them.

Every adventure is defined entirely as:
- **One JSON file** — all game logic, objects, puzzles, killer behavior, narrative
- **Background images** — visual art for the room and any closeup views

The JSON file is the complete game. The engine reads it and runs the adventure without any adventure-specific code.

### Design Lineage

This schema captures mechanics from the greatest point-and-click adventure games ever made:

| Source | Mechanic We Took |
|--------|-----------------|
| Early-90s painted adventures | Verb icons (Look, Hand, Talk), inventory items, use-item-on-object, multi-step puzzle chains, dual-purpose items |
| Monkey Island 1-3 | Item combinations, dialogue puzzles, no-dead-ends philosophy, red herrings, alternate solutions |
| Myst | Environmental manipulation (switches, dials, machinery), code/pattern input, observation puzzles, sequence puzzles, power routing |
| Grim Fandango | Multi-state machinery, story-integrated puzzles, environment changes over time |
| Day of the Tentacle | Transformation chains, cross-system cause-and-effect |
| The Room series | Nested examination layers — object within object within object |
| The Witness | Perspective alignment — visual patterns only visible from specific viewpoints |
| Return of the Obra Dinn / Outer Wilds | Cross-reference deduction, knowledge-as-key progression |
| Resident Evil / Silent Hill | Bait-and-punish traps, point of no return commitments, irreversible consequences |
| Deus Ex / Dishonored / Prey | Emergent combinations, multi-path solutions with meaningful cost tradeoffs |
| Hitman / Metal Gear / Thief | Trap setting, sound masking, environmental manipulation against AI opponents |
| Telltale / Undertale | Moral forks, meaningful exclusive choices, multiple endings |
| Baba Is You | Rule subversion — change the constraint instead of satisfying it |
| Real escape rooms | Revelation tools (UV/blacklight), overlay puzzles, physical assembly, cross-reference clues |
| Adventure Engine (original) | AI killer antagonist, noise as risk/reward mechanic, hiding under pressure, evidence awareness, phase-based escalation |

---

## File Structure

An adventure is packaged as a directory:

```
my-adventure/
  adventure.json          # The adventure definition (this spec)
  backgrounds/
    main_room.png        # Primary room background (960x720 coordinate space)
    desk_closeup.png     # Optional closeup view
    safe_closeup.png     # Optional closeup view
  closeups/              # Optional: images for the show_closeup effect
  sprites/               # Optional: character and object sprite sheets (transparent PNG)
  items/                 # Optional: inventory icons (item icon_file)
  ui/                    # Optional: widget art such as keypad key images
  audio/                 # Optional: ambient tracks and sound effects
  thumbnail.png          # 320x240 preview for adventure browser (planned; not read yet)
```

To make the adventure appear in the game, add its folder name to `adventures/manifest.json`.

Background images can be any resolution (1376x768 and 1920x1080 are common). The engine renders them with `object-fit: cover` inside a 960x540 pixel viewport. **Object positions use a 960x720 coordinate space** (origin at top-left). Position is the **top-left corner** of the hotspot box, not the center. The engine maps to the viewport with `SCALE_X = 1.0` (no horizontal change) and `SCALE_Y = 0.75` (vertical compression). To convert image pixel coordinates to JSON: `json_x = img_x × (960 / IMG_W)`, `json_y = img_y × (720 / IMG_H)`. Bounds: `x + width ≤ 960`, `y + height ≤ 720`. See `docs/HOTSPOT_POSITIONING_GUIDE.md` for the full conversion workflow and `ADVENTURE_BUILDER.md` for the builder guide. Closeup views use the same coordinate space.

---

## Schema Root

```json
{
  "schema_version": "1.0",
  "metadata": { ... },
  "setting": { ... },
  "flags": { ... },
  "items": [ ... ],
  "combinations": [ ... ],
  "objects": [ ... ],
  "puzzle_widgets": [ ... ],
  "views": [ ... ],
  "phases": [ ... ],
  "events": [ ... ],
  "killer": { ... },
  "win_conditions": [ ... ],
  "lose_conditions": [ ... ],
  "hints": [ ... ],
  "solution_paths": [ ... ],
  "character": { ... }
}
```

**Required**: `schema_version`, `metadata`, `setting`, `views`, `objects`, `items`, `flags`.

**Ignored by the engine**: `$schema` (a JSON Schema URL for editors) and `_comment` (a note for people reading the file).

**Optional**: `combinations`, `puzzle_widgets`, `phases`, `events`, `patrols` (see [Patrols and the game clock](#patrols-and-the-game-clock)), `meters`, `cycles`, `pursuers` (see [Meters](#meters), [Cycles](#cycles), [Pursuers](#pursuers-behind-walls)), `killer`, `win_conditions`, `lose_conditions`, `hints` (the timed top-level form, not yet read by the engine; per-view `hints` are what the "?" button shows), `solution_paths`, `character` (see [Character Sprite](#character-sprite)).

---

## Metadata

```json
"metadata": {
  "id": "surgeons-attic",
  "title": "The Surgeon's Attic",
  "description": "You awaken in a dim attic, wrists bound. Below, a disgraced surgeon hums along to classical music.",
  "author": "adventure-creator-name",
  "difficulty": "medium",
  "estimated_minutes": 10,
  "tags": ["theme: gothic horror", "feature: hiding", "style: painterly", "suspense"],
  "version": "1.0"
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique identifier. Lowercase, hyphens. |
| `title` | string | yes | Display name. |
| `description` | string | yes | 1-3 sentence premise shown to player before starting. |
| `author` | string | no | Creator name or "ai-generated". |
| `difficulty` | `"easy"` `"medium"` `"hard"` `"nightmare"` | yes | Affects expectations, not engine behavior. |
| `estimated_minutes` | number | yes | Approximate play time. |
| `difficulty_rating` | number | no | How hard it is from 1 (anyone can do it alone) to 10 (the cruellest classic adventure), shown as stars out of 10 on its adventure card. Rate a first play, hints used. |
| `audience` | string | no | `"young"` for a gentle game with no danger, `"all"` (the default) otherwise. The player keeps a reached password's banner up a little longer; the validator errors on any death and on a meter that kills, and warns when `setting.simple_verbs` is off or a conditional hint has no `nudge` (agent guide → Ground Rules → Audience). |
| `play_time` | string | no | How long a first play takes, as a short range, shown on its adventure card ("10-20 min", "1-2 hours": a plain hyphen). Without it the card shows "about `estimated_minutes` min". |
| `rooms` | number or string | no | How many rooms (`1`, `4`, `"20 + a vent maze"`). Kept for listings; the adventure card's **At a glance** row shows the points to earn (`setting.max_score`) instead. |
| `made_by` | string | no | Who made it, kept for the record. Not shown on the card since Dec 20 2026 (no maker line on the Play page; credit people in `credits`); a new adventure leaves it out. |
| `made_note` | string | no | A line on how this adventure was made, kept for the record; not shown on the card since Dec 20 2026 (the Build page says how the shipped ones were made). Never claim a finished game from one prompt. |
| `made_stats` | array | no | Honest numbers about how it was made (`[{"n": "< 30 min", "label": "of human time"}, …]`), kept for the record; not shown on the card since Dec 20 2026. |
| `made_stats_title` | string | no | That block's old heading (default "How it was made"); kept for the record. |
| `showcase` | boolean | no | One of the **Showcase adventures** that ship with the engine (Tilly and the Attic Door, Blackmarsh Supermax): the first one in `adventures/manifest.json` leads the Play an adventure page. No card shows a Showcase badge (every adventure is a showcase), and every card is the same size and layout. |
| `highlight` | string | no | A short badge on its adventure card, in its top corner ("First community adventure"; 32 characters at most, shown with a ★). Read only for the adventures that ship in `adventures/manifest.json` (Wren and the Frozen Flame, the first adventure built outside the project, wears one); a package or Workshop item can't claim one. |
| `made_prompt` | string | no | The prompt its foundation started from. Not on the card since Dec 20 2026; the Build page quotes one shipped adventure's as a real starting prompt. A new adventure keeps its builder's ask in `design.md`. |
| `credits` | string | no | A short credits line, shown in its adventure card's **About** panel and, for the first Showcase adventure, under the menu's doors ("Voices by ElevenLabs (elevenlabs.io)"). |
| `tagline` | string | no | A one-line, spoiler-free teaser: the card's two-line brief description (the description can give away too much there). Default: `description`. |
| `cover` | string | no | The adventure's picture (path in the adventure folder): the cover filling its upright card (about 1:2; narrower on a phone, so keep what matters near the middle) and its small chip on the menu's **Play an adventure** door. One room, the first screen as the game starts, the hero and the hook in the top half, fading into the card's dark under its title (`tools/advkit/cover.py` `layout: "card"`, 686x1384; ART_GUIDE → Cover Pictures). Draw it as the player first sees it, with every sprite that shows (`room_as_played()`): a cover without the pickups gives away which things can be picked up. Default: the first view's background. |
| `cover_video` | string or string[] | no | The cover come alive: a short, muted, seamless loop with exactly the cover's framing, played over it while the pointer is on the card (or the card has keyboard focus): the sprites animate and the lights flicker as in live play, and the card's slow push-in drifts the camera. A list gives the files in the order to try (`["covers/cover_live.webm", "covers/cover_live.mp4"]`: VP9 first, H.264 for browsers without it). Nothing is downloaded until the first hover; players who prefer reduced motion see the still. Make it with `node tools/cover-video.mjs adventures/<id>` (it films the cover's own panels in the running game), 4–6 s, 960 px wide, under about 1.5 MB per file. |
| `cover_focus` | number | no | Where the card holds a cover it has to crop: the cover's subject as a percentage of its height from the top (0-100, default 50, the middle). A tall card cover shown on a wide phone card keeps only a band of it; this keeps the subject in that band (Halfmoon Ledge's lit lantern, 18). The cover video is cropped the same way. |
| `menu_audio` | string | no | A looping ambience (path in the adventure folder) for the menu. The menu plays its own title theme; the first Showcase adventure's `menu_audio` plays only if that theme can't load. Faded in, starts on the first click or key if the browser blocks autoplay, stops when the game starts. Make it a seamless loop. |
| `menu_audio_volume` | number | no | Its volume, 0..1. Default 0.7. |
| `status` | `"under_construction"` | no | Marks an adventure that is still being built. Its card (every place cards appear) gets a gold **Still being built** ribbon across the cover's top-right corner, with the painting dimmed under it (owner, Dec 22 2026: much more pronounced), its About panel says the same, and **Play** from the menu first shows a short notice ("Still being built", **Play anyway** / **Back**; Enter plays, Escape goes back). Players are told nothing more (owner, Dec 21 2026). Direct links (`?play=<id>`) and opened package files start at once. Omit it once the adventure is finished. |
| `status_note` | string | no | A builder's note on what is playable so far. Not shown to players. |
| `lint` | object | no | Settings for the validator's lint checks; the engine ignores them. `reveals`: `{"Curator": "curator_glimpsed"}`, a name the hero can't know yet → the flag that must be true before any line uses it. The validator walks every message, random line, death, dialogue prompt and choice, hint, patrol warning, status line, combination line and cutscene line (and the caption each line is framed with: its portrait's name, else its speaker's from `setting.speakers`, each variant on its own `when`) with the conditions on its path (interaction `when`, `conditional_effect`, dialogue choice `when`, event trigger, hint `when`, a `set_flag` earlier on the same path, and the flags every way into the line's room guarantees) and warns on a line that names it where the flag isn't certain. `pose_fit`: `{"tilly_raisin": "kneels at the crack: shorter, anchored on its edge"}`, a `play_pose` sprite the pose-fit check should accept as it is (a kneeling or climbing pose, an anchor where the action is), each with the reason. `clues`: `{"color_lock": "drawing_seen=true"}`, a keypad widget → the flag (and value) that means its clue has been seen: the soft-lock search's fair keypads and `--hint-trail` enter the code only after it, so the replayed winning route finds the clue the way a player must (and the validator's young-audience check of unvoiced lines on that route reads the real route). `voice_pending`: `{"Grandpa": "his voice is the owner's runbook step"}`, speakers whose voice is still to be recorded: in a `metadata.audience: "young"` game their unvoiced lines on the winning route are listed, not warned about (ship the subtitles now; the takes attach by exact text when they land). `no_portrait`: `["Gus"]`, speakers who may talk with no portrait in a game that shows portraits (the hero, a tannoy, a narrator). `characters`: `{"keth": {"names": ["Keth-Vari"], "objects": ["caged_prisoner"], "forbid": ["four-armed", "four hands"]}}`, one character described the same in every room: the validator warns on any line about it (one that names it: a word starting with the key or one of `names`; one on its object: an object whose id or name names it, or one listed in `objects`; one it speaks) that uses a forbidden phrase, and on its objects' names and descriptions. Declare only what the game itself shows (its sprite, its upstairs lines). `stand_spot`: `{"tray": "he eats at the slot, back to us on purpose"}`, objects whose Hand/use stand spot is right as it is (the stand-spot check warns when he stands on a sprite, reaches from more than 2 figure widths away, or says his first line facing up; also when a `set_view` arrival (its `at`, or the room's own spot) or a look/talk range walk stops him on a sprite: accept one of those with `"arrive:<view>:<x>,<y>"`, `"look:<id>"` or `"talk:<id>"`; the sprites it checks are every one that can show in the room: from the start, by `show_object`, by `visible_when`/`visible_with`, and where a `move_object` leaves one). `stand_spot_hides`: `true` turns on one more stand-spot check: a Hand/use spot that puts his figure in front of over a quarter of a sprite farther back that the player watches (a person who answers Talk, or a sprite that appears later or was run there: the far schooner in the window); never the thing clicked or what the click hides; accept one with `"hide:<id>"` in `stand_spot`. `stand_over`: `true` (or `{id: why}` to accept one) turns on `tools/lint/stand-over.mjs`: `stand over`, a thing used twice or more (a Hand or item use that changes state, gives, takes or scores) that his figure at its own stand spot covers 90% or more of, so a second click lands on him (the Marguerite's tin on the boiler ledge: play.cjs --mouse couldn't click it); and `reaction hidden`, a sprite whose own Hand/Talk/item reaction plays while his standing figure at its stand spot covers a quarter of it or more (the bridge crab under her body); `stand_spot_over`: `true` turns on two more: a Hand/use spot that puts his figure in front of the sprite the click itself plays on (a `play_animation`, `set_animation` or `move_object` of another object: the Marguerite's scorpionfish flared behind her helmet), accepted with `"over:<id>"`; and an arrival off every floor the view can have (more than 8 units outside each `walk_area` and variant). `accept`: `{"choice-voice": {"count": 16, "why": "owner ask: the \"Not yet.\" takes"}}`, validator warnings accepted by class and count, each with its reason: `validate-adventure.mjs --strict` fails on a warning of any other class, on a class whose count rose above the accepted one, and on an entry that matches no warning (stale: remove it); a count that fell is a note to lower it (a warning's class is its leading label, `choice voice: 16 …` → `choice-voice` 16, or a named one such as `payoff-voice`: `tools/lint/accept.mjs`; `--accept '<json>'` passes the same list and wins). `vanish`: `{"ghost": "it fades into the wall"}`, animated sprites a click may hide with nothing to carry them off. `change_words`: the change phrases the `--showcase` words-vs-picture check looks for, in Look and entry lines gated on a flag and in an action's own lines (default: phrases such as "goes dark", "lights up", "swings open", "glows brighter", "is now empty", "has opened", "switched off", not bare words, so "dark hair" and "an open hand" pass; a list of plain phrases replaces them; `false` turns it off), `deed_words`: the hero's own deeds on a thing it also looks for in Hand, use and Move lines that draw nothing (default: "I close his eyes", "I scrape the frost off", "I set it upright" and the like; a list replaces them, `false` turns the deeds off), `locale`: `"en-GB"` (colour, grey, centre, metres; -ize is fine, Oxford style) or `"en-US"` (color, gray, tire, and -ize: "synthesised" and "organisation" are warned), the spelling `tools/lint/locale.mjs` holds every line to, every form of a word included ("coffee-flavoured", "stencilled"), and `words_picture`: `{"lights_off": "why"}`, flags, objects or events whose lines may say a change with nothing in the room's picture showing it. `presence`: `{"Kroll": ["shower_kroll", "kroll_body"]}`, a person's name and the objects that draw them: a line that sees them there ("Kroll, tapping his baton") where none is in the room or all may be hidden warns (`presence_ok`: `{object: why}` accepts one). `widget_verb`: `{"queen": "why"}`, objects whose Look or Talk may open a puzzle widget (the `widget verb` lint). `item_blurbs`: `{"penlight": "why"}`, items whose description may open with the item's name or be under four words (the `item blurbs` lint). `picture_facts`: `{"balloon_drawing": ["a round door", "balloons red, yellow, blue, green, left to right"], "item:grandpas_drawing": ["a round door"], "closeups/grandpas_drawing.webp": ["a round door"]}`, what the words say each clue picture shows (an object: its hotspot box in its room, or its sprite's first frame; `item:<id>`: its `icon_file`; a picture file: all of it): `--showcase` crops each picture and writes it beside its facts as a checklist to `playthrough-out/picture-facts/<id>/index.md`, and the Showcase checklist lists that sheet as a row to check by eye (the review panel reads it); an entry naming nothing is a warning (`picture facts: …`). No machine reads the painting: this puts the words and the picture side by side so nobody trusts the script alone (Tilly's drawing showed an arched door for three rounds while every line said round). `wearable_anchor`: `{"leak": "the bubbles rise from the helmet"}`, worn items whose anchor point may sit on the head (the `wearable anchor` lint otherwise warns on a point within 6 pixels of the sprite set's `head` point, as well as on one off the figure or listed for a sheet of another shape). |
| `size` | string | no | How big it is in words ("One room", "Act 1 of 5 · 200 screens"), kept for listings. |
| `generated_by` | string | no | The script that writes this `adventure.json` (`"scripts/build_adventure.py"`). The visual editor's floor save refuses a generated adventure (the next build would wipe the edit), and `tools/new-adventure.mjs --generated` sets it. |
| `patterns_used` | string[] | no | The [Design Patterns](#design-patterns) the adventure uses, by name; for the record, not read by the engine. |
| `tags` | string[] | no | What makes this adventure distinct, as short tags: small chips on its adventure card and, later, its Steam Workshop tags. See [Tags](#tags) below. |
| `version` | string | no | Adventure version for updates. |

### Tags

`metadata.tags` says, in a few words each, what makes this adventure different from the others: its theme, the engine features it shows off, its look. The adventure card shows the first four as small chips under the tagline (one line, the card keeps its size; the rest show in its **About** panel and in the chip row's tooltip), and they become its Steam Workshop tags ([docs/STEAM.md](STEAM.md)). Put the most telling ones first.

A tag is a plain string with an optional **family** prefix, which picks the chip's colour (the prefix itself is not shown on the chip):

| Family | Says | Examples |
|--------|------|----------|
| `theme:` | What it is about: genre, setting, audience | `"theme: prison break"`, `"theme: sci-fi horror"`, `"theme: cozy"` |
| `feature:` | Engine features it shows off | `"feature: day loop"`, `"feature: patrols"`, `"feature: playable prologue"` |
| `style:` | How it looks and sounds | `"style: VGA pixel art"`, `"style: painterly"`, `"style: fully voiced"` |
| (none) | Anything else | `"cozy"`, `"retro"` |

```json
"tags": ["theme: prison break", "style: VGA pixel art", "feature: day loop", "feature: hiding", "theme: bribery and kites"]
```

Keep each tag's words to 24 characters or fewer (the family prefix doesn't count) and the list to 10 or fewer, and name a feature only if the player really meets it. The validator warns on a longer tag, more tags, a tag given twice and an unknown family (`tools/lint/tags.mjs`).

---

## Setting & Views

The setting defines the visual environment. Every adventure has a main view (the room) and optionally additional closeup views.

```json
"setting": {
  "initial_view": "main",
  "ambient_text": "Dim light filters through a cracked window. Classical music plays below.",
  "room_style": {
    "background_color": "#12121a",
    "wall_color": "#22222a",
    "floor_color": "#2a2218"
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `initial_view` | string | yes | Which view to start on. The engine has no default; the ID must exist in `views`. |
| `ambient_text` | string | yes | Atmospheric text shown when no message is on screen. |
| `room_style` | object | no | Fallback colors when no background image exists. |
| `intro_text` | string[] | no | Pages of opening narration shown before play, one page per entry. |
| `intro_voices` | (string\|null)[] | no | A voice clip per `intro_text` page, in the same order (`null` for a silent page); each plays as its page appears. |
| `intro_backdrop` | string \| false | no | What shows behind `intro_text`: a painting's path, or `false` for black. Default: the starting view's painting, dimmed and slowly drifting. |
| `intro_figure` | boolean | no | With a painting behind `intro_text` and a `character` placement in the starting view, the player character stands sharp at that spot over the blurred room, talking through the pages (with `character.lip_sync: "always"` and a `talk` set); at the end the room comes into focus and play starts on that same frame, with no fade from black. Default true; false shows the painting alone. |
| `intro_scenes` | IntroScene[] | no | An animated intro cinematic, used instead of `intro_text`. See "Intro Cinematic" below. |
| `intro_title` | boolean | no | Show the title card before the intro. Default `true`; `false` when a scene's `title_card` places it later. |
| `wake` | object | no | How play begins after the intro: `hold_seconds` of black (default 0.2), the eyes opening over `fade_seconds` (default: the length of `sounds.intro_voice`), `blink` (open halfway, flutter shut, then open fully), and `voice_delay` seconds before `sounds.intro_voice` describes the room. A `standup` sprite set gets up as that voice ends (or by `stand_by` seconds after the eyes start opening, whichever is sooner: a long wake line plays on while he gets up; `stand_from` is the earliest he starts getting up, in seconds from the wake-up's start, so a short line doesn't get him up before his eyes are open), and the tutorial waits until then. **The black hold is the game's first beat: only sound.** The room's music and bed play, but nothing else shows: no status line, ☰ menu, items tab, verb nudge, tutorial tip or subtitle, and clicks in the picture do nothing (a click there once queued a room description ahead of the opening). They all come in as the room starts to fade up. For a music-only opening, make `hold_seconds` long (Blackmarsh: 2.8) and start the first phase's opening line at the same moment (a `sequence` beat `wait` equal to `hold_seconds`), since `on_enter` starts at the wake's first moment. Make the first phase's `on_enter` message the same words the voice speaks (check by speaking rate: about 12–13 characters per second for a calm narrator). |
| `ambient_audio` | string or string[] | no | Looping ambient track(s) for every view that doesn't set its own. |
| `music` | string | no | Background music on its own channel (a path). It keeps playing across rooms and only changes when a view names a different track (view `music`; `null` there = no music). |
| `music_volume` | number | no | Music volume 0..1. Default `0.3`. |
| `music_when` | array | no | Conditions (like any `when`) for `music`: the track plays only while they hold, fading in over 2 s when they first hold and fading out when they stop (`[{"type": "flag_not", "flag": "walking_out"}]`: Tilly's attic theme plays from the first beat and fades as she walks out, so the win music plays alone). Absent = always. Start the music with the room, under the opening (the owner: "play it from the very beginning, to set the mood"); gate it to end it, not to hold it back until a puzzle is solved. A view's own `music` still overrides it. |
| `music_variants` | array | no | Music that follows the game's state rather than the room: `[{"when": [conditions], "music": "audio/music/alarm.mp3"}]`. The first entry whose `when` holds plays instead of any other track, a view's own `music` included (`"music": null` is silence), and the player fades between tracks as usual. When none holds: the view's `music`, then `music`/`music_when`. Halfmoon's keeper's song turns to its fiddle's climb once the lamp is lit; an alarm cue can play while a patrol is out, in some rooms only (`any_of` `view_is`), so others keep their own. |
| `noise_decay` | number | no | Noise points that fade every time the player goes to another view (`set_view`), so exploring isn't punished forever. Default `0`. |
| `noise_sound_min` | number | no | Smallest rise in noise that plays `sounds.noise`. Default `3`. |
| `max_score` | number | no | Total points available. Shows "Score: x of max" in the title bar and on the end screen. Points come from the `add_score` effect. |
| `score_format` | string | no | The end screen's score line in the adventure's own words: `{score}` and `{max}` are filled in, e.g. `"{score} of {max} stars!"` for a gentle game. Default `"Score: {score} of {max}"`. A win shows it large and bright. |
| `max_bonus` | number | no | The bonus points on offer (`add_score` with `bonus: true`), never part of `max_score`. `advkit.adventure.check_score` fails when it differs from the bonus points in the file. |
| `bonus_format` | string | no | The win card's bonus line, under the score (never on a death or lose card): `{bonus}` and `{max_bonus}` are filled in, e.g. Tilly's `"Secret giggles found: {bonus} of {max_bonus}"`. Default `"Bonus: {bonus} of {max_bonus}"`. Shown when a bonus point was earned; with none, `bonus_none` is shown instead. |
| `bonus_none` | string | no | The win card's bonus line when none was found (`{max_bonus}` filled in), e.g. Tilly's `"Secret giggles: none yet. There are six hiding up here."`. Unset: no bonus line then, so a card never reads "0 of 6". |
| `secrets` | array | no | Secrets for replay: named combinations a player can stumble on, each found once, never needed to win, never read by anything else. See [Secrets](#secrets). |
| `secrets_reveal` | `"count"` \| `"titles"` \| `"none"` | no | What the win card tells about secrets. `"count"` (default): "Secrets: 2 of 5", the found ones by title, the rest `???`; `"titles"`: the unfound titles too, as hints; `"none"`: no tally (pure mystery). |
| `secrets_label` | string | no | The adventure's word for its secrets on the toast and the card, e.g. `"Bush lore"`. Default `"Secrets"`. |
| `allow_undo` | boolean | no | Death screens offer **Undo last move**, which puts the game back to just before the fatal action. Default `true`; set `false` for a hardcore adventure. |
| `sounds` | object | no | Sound effect paths. `room_transition`, `item_pickup` and `intro_voice` are played by the engine on those events, `noise` whenever the noise level jumps by 3 or more, `combine` when two items are combined successfully (falls back to `item_pickup`), `death` when the game ends in a death (the music fades out under it) and `win` when it ends in a win; any other key (e.g. `discovery`) can be played by name with the `play_sound` effect. |
| `tutorial` | object | no | First-play tips: `{ "steps": [{ "text": "...", "done_when": "verb_changed" }] }`. Shown one at a time in the top-left of the picture after the intro; each moves on when the player does what `done_when` names: `verb_changed`, `walked`, `looked`, `handled`, `talked`, `item_taken`, `items_opened`, `item_selected`, `hint_used`, or `next` (shows a button). The box is click-through, has **Skip tutorial**, and is remembered per adventure in the browser. Hidden in `?dev`/`?skipIntro` mode unless the URL has `?tutorial`. A step can also take `when` (conditions: the tip waits, hidden, until they hold, e.g. a `view_is`; a tip left behind in another room is passed over when a later one fits where the player is) and `prologue`: `"only"` (a prologue tip, dropped when the prologue ends) or `"if_skipped"` (shown only to a player who skipped the prologue, to repeat what it taught). Tips are numbered along the player's own route. `"style": "nudge"` shows no boxes at all: one quiet badge at the top of the picture (a mouse with its right button glowing, next to the verb icon turning through the four verbs) once the player has control, fading after three verb changes. If the player hasn't right-clicked for 8 s while it shows, it swells and glows once (and again every 8 s); the ☰ menu's Tips switch still turns it off. Use it when the icons explain themselves. |
| `journal` | boolean | no | The player's journal (default **on**; `false` hides it): every line shown this game, newest first, with key lines (message `journal: true`) pinned on top. Opened with ☰ → Journal or the J key. See [Journal](#journal). |
| `verb_nudge` | boolean | no | The right-click badge (the `nudge` style above) is **on by default** in every adventure that has no tip-box tutorial, so every player learns right-click without a formal tutorial. It first shows 2.5 s after the player has the controls and nothing is being said (never over the opening's lines or a `lock_input` line, where it would sit on the caption box), goes once the verbs are plainly learnt (two different verbs used on things, or three verb changes), and a click on it steps the verb. It sits at the top of the picture where it covers no clickable thing (the middle, else a spot out from it, `client/src/nudgePlace.ts`); if every spot covers one, it lets every click through to the room. `false` turns it off: only for an adventure that teaches the verbs some other way. |
| `hover_names` | boolean | no | **On by default.** With a mouse over a thing, the cursor is lit (the same verb cursor with a light halo) and the thing's `name` shows beside it. Mouse only: nothing on touch. `false` turns it off for the adventure. See [Hover names](#hover-names). |
| `pose_replay_speed` | number | no | **Default 2.** How fast a pose the player has already watched once plays again (`play_pose`, `start_hiding`'s `steps`); `1` turns it off, at most 4. See [Poses seen before play faster](#poses-seen-before-play-faster). |
| `quick_exit` | boolean | no | **On by default.** A double-click on a way out leaves at once: the walk to it is skipped. `false` turns it off; a view's own `quick_exit: false` turns it off in that room. See [Quick exits](#quick-exits). |
| `floor_click` | string | no | What a click on open floor does. `"walk"` (the default): he walks there whichever verb is up; a click on a thing still does the verb, and a click off the floor (sky, a wall, water) still gets the verb's `empty` line. `"verb"`: the older rule, only Move walks and every other verb says its `empty` line. Not with an item in hand (the item's own "nothing to use it on" line), not while a line is being said (that click skips the line), not on the hero himself (`fallbacks.self`). The walk is the walk Move makes, floor `zones` included. |
| `hotspot_reveal` | boolean | no | **On by default.** Holding Tab (or Space, while no close-up, conversation, puzzle or cinematic is open) marks everything the player can click in the room: a gold dot on each thing, a blue circle with an arrow on each exit. The ☰ menu has the same as "Show what I can click (Tab)" (shown for 2.6 s). It skips pass-through sprites, boxes larger than half the picture and objects with `reveal: false`. `false` turns it off for the whole game (a pixel-hunt on purpose). |
| `narration` | string | no | Who speaks in the engine's own lines (generic refusals, empty clicks, "nothing here"): `"second_person"` (default: "You can't go that way.") or `"first_person"` (the hero's thoughts: "I can't go that way."). Match it to how your text is written. Follow the Water and Blackmarsh are first person. |
| `item_tip` | boolean or string | no | The first time the player gets an item, a one-time tip in the style of the right-click badge: "Click an item to use it on something, or on another item to combine. Right-click it to look." (with `simple_verbs`, the right-click clause is left out). **On by default**; `false` hides it; a string is the adventure's own wording, best in the hero's voice ("Ooh, my Items! I click one, then click something in the room to try it."), never naming a side of the screen: the Items tab moves (left when a way out fills the right edge, under the picture in a tall window), so "on the right" can point the wrong way (the validator's `hud words advisory` note; `metadata.lint.hud_words: true` makes it a warning); `{"text": …, "voice": "audio/voice/item_tip.mp3"}` also says it out loud as it shows, for a game where every other line is voiced. On a touch screen there is no mouse: `"touch_text"` (with its own `"touch_voice"`) is shown there instead, best shorter, so it sits on one line ("Tap an item, then the thing to use it on. Tap it on me to eat or drink."); without one, an unvoiced tip's "click" words read as "tap" ("right-click" as "press and hold"), and a voiced one keeps its recorded words (`client/src/itemTip.ts`). It waits until the game is at rest (no line being said or waiting, no pose, walk or close-up, about a second), so it never sits beside the line that gave the item; it never shows over a puzzle widget, and a widget opening ends it. A line said while it shows (a Look straight after it) hides it until the line has gone, so the tip and a subtitle never share the screen; its 9 s count only while it is up. It is a one-time tip: once it has been up 3 s (or its voice has played to the end), anything that hides it retires it, and opening the Items retires it at once. In full screen it is drawn as a subtitle (the game's `subtitle_style`, size and backing, up to two balanced lines) in the top band, so a phone reads it at subtitle size, under or beside the meters like a top line; the right-click badge steps out of the way while it shows. Its voice is said only while its words are up and is heard whole: a line that hides the tip (a hint asked at once) stops it, and it starts again from the top when the tip comes back. Taking an item in hand says nothing: "Using X" names it once (a Look on the item still says its description). |
| `sprite_grain` | number or `{amount, scale}` | no | Paper grain on the hero and every object sprite, so clean, flat sprite art sits in a textured painted room instead of reading as a sticker on it: a number from 0 to 1 (how strong; 0.3 to 0.4 suits a gouache room) or `{"amount": 0.35, "scale": 1.5}` (`scale`: the grain's size in screen px, default 1.5). One SVG filter (fractal noise, soft-light over the sprite, kept inside its outline), added after the room's `sprite_filter` so the grain is lit too. A view's own `sprite_grain` overrides it (`0`: none in that room); a sprite's `grain: false` or `filter: "none"` opts out (a glowing screen). Ignored in a pixel-art game (it would blur the pixel grid). Default off. |
| `saves` | boolean | no | Saved games: ☰ → Save game / Restore game, an autosave on each room change and score, Restore on a death screen and Continue on the card. **On by default**; `false` turns them off. See Saved games. |
| `item_tab_pulse` | boolean or `"every"` | no | Full screen: the first time the player gets an item, the Items tab on the right edge glows and pulses for about 3 s, so the player sees where items go. **On by default**; `false` turns it off; `"every"` pulses it briefly for every new item and shows that item's icon on the tab for about 1.5 s (Blackmarsh). |
| `exit_hints` | boolean | no | Hovering a way out shows a small pill with the room it leads to ("→ Yard Cage"), only while its Move would take the player there now: the first Move interaction whose `when` holds, with a `set_view` in its effects (also inside `delay_then`, `conditional_effect` and a `show_dialogue`'s choices). A way out that is shut now names its room only once the player has been there (a later Move's room in the game's view history): a bolted grille never gives away the room behind it (Blackmarsh's pipe chase on day one, the independent panel's round 25), while a door the player knows keeps its hint while it is barred. A way out whose destination the player can plainly see (a lane with daylight at its end) sets the object's `exit_known: true` to name it while shut from the start. Not while an item is selected, and never during a staged moment (a pose, a locked line, a death card, a scripted walk) or while there is nothing to click (input locked, a widget open, a `visual_cue` `fade_to_black` showing). After a code start, the rooms in the password's `seen_views` count as visited. Default `false`. Its arrow points to the edge of the picture the way out lies on (↓ for a way out along the bottom, ← → ↑ for the sides and top); a box on two edges (a path off the left edge running down to the foot) takes the one it runs furthest along, so the path reads ←; a box on no edge is a doorway in a side wall (taller than wide, in the outer quarter: ← or →) or a way on through the picture (↑ when its middle is in the upper two thirds, a trail climbing the middle or a door in the back wall; ↓ below, a hatch in the floor). Where its place would point it wrong, the object's own `exit_arrow` (`"left"`, `"right"`, `"up"`, `"down"`) says which way (Follow the Water's ridge path dropping off the cliff to the left). The pill moves beside the hero, or under the hotspot, rather than cover him. Good for a door that only opens at certain hours (Blackmarsh's cell door). |
| `subtitle_scale` | number | no | Full screen: multiplies the subtitle text size (default 1, clamped to 0.7–2). 1.3 suits beginner readers (Tilly). |
| `speakers` | object | no | Who speaks → their portrait: `{"Kroll": {"portrait": {...}, "variants": [{"when": [...], "portrait": ...}]}}`. A `message` or `show_dialogue` with a `speaker` and no `portrait` is framed with it. See [Portraits](#portraits). |
| `subtitle_style` | `"soft"` \| `"band"` \| `"box"` | no | Full-screen subtitles. `"soft"` (default): outlined words centred at the bottom of the picture, no box, so the scene shows through. `"band"`: light text on a dark box. `"box"`: a Sierra (King's Quest) talk box: a mostly opaque dark panel (about 88%, the room barely shows through) with a thin light double rule and even padding, sized to the words and centred at the bottom; the speaker (`message.speaker`, else the line's portrait `name` when no portrait frame already shows it) is named in small gold letters at its top left. In a `pixel_art` game its corners are square and its rules whole screen pixels. All three follow `subtitle_max_lines`, `subtitle_scale`, `subtitle_avoid` and `message.position`. |
| `dialogue_mark_asked` | boolean | no | A returning conversation (`show_dialogue.return`) shows the choices the player has already picked dimmed, with a ✓ in place of the marker, so a list of questions shows which are asked (a playtester, Dec 27 2026: Don Tito's nine questions looked the same after they were asked). Default true; `false` shows every choice alike. Never the way out. Presentation only: kept in saves and Undo, read by no condition, left out of co-op's state check and the soft-lock search. |
| `subtitle_max_lines` | number | no | Full screen: at most this many lines show in the subtitle band at once; the newest win and older ones drop out early (the journal keeps every line). Default: 1 (each new line replaces the last); 0 shows every line still on screen. |
| `subtitle_avoid` | boolean | no | Full screen: the bottom subtitle band moves to the top of the picture while a figure stands under it. Unset (the default): `play_pose` figures only (a pose whose anchor is in the bottom quarter of the picture), so a line never covers a pose near the floor (kneeling at a crack, riding, fishing). `true`: also the player character's feet and patrol units, so a line never covers what is about to catch him, or what he is doing (Halfmoon: the talk box off his boots); the band's height counts a long line as the lines it wraps to. With `true` the player also tests both places against the hero's whole figure as drawn (his frame at that depth, through a `camera_zoom`'s push), a line's portrait included: a line whose edge would hide his head, torso or feet goes to the other edge if that one is clear, and when neither is (or the other edge isn't allowed: a view's `subtitle_position`, a line's `position`) the panel slides to the side away from him; each line keeps the place it was given. A reached code's banner is placed by the same test. `false`: the band never moves (a line's `position` still can). |
| `status_line` | object[] | no | A small chip at the top left of the picture that says where the player is in the adventure's own time: `[{ "when": [conditions], "text": "Morning · Yard day" }, …]`. The first entry whose conditions hold is shown (nothing when none do); `{flag:name}` in the text becomes that flag's value (`"Chow trips left: {flag:chow_left}"`); `{secrets}` and `{secrets_total}` become how many of [`setting.secrets`](#secrets) are found this game and how many there are (`"Secrets: {secrets} of {secrets_total}"`, Tilly's, with a `when` that one of them holds: a chip that counts them during play, no counter flag needed). It fades with the other top controls, and full screen its type grows with the picture (13 px on a 960-wide stage, about 15 at 1080p). Use it whenever an adventure runs on a day loop or a schedule the player must track. |
| `fallbacks` | object | no | The adventure's own catch-all lines, in its hero's voice, used instead of the engine's generic ones ("You grasp at nothing.", "Teddy Bear isn't an exit."). One is picked at random, but a pool is said through before any line comes round again, and never the same line twice running (every pool: the object's, the item's, the view's and these). Keys `look`, `move`, `hand`, `talk`, `use_item` (lists of lines) cover an object with no matching interaction (`{object}` = its name mid-sentence, the object's `name_in_line` or its name in lower case keeping possessives and all-capitals words; in `use_item` lines `{item}` = the held item's name the same way; `{Object}`/`{Item}` as written: "Silly me. The {item} isn't for the {object}."); `empty` (the same keys) covers a click on nothing (with an item in hand and no `empty.use_item`, the held item's own `fallback` answers, its lines that name `{object}` left out, before the engine's stock "You can't use that here."); `self` (the same keys) covers a click on the player character; `combine` (a list of lines) answers two items that don't combine, with `{a}` and `{b}` for their names mid-sentence (`{A}`/`{B}` as written) (default: "Those items can't be combined."). A verb left out keeps the engine's line (adjusted by `narration`). An object's own `fallbacks` and a view's `fallbacks` win over these, list by list (object > view > setting). Any line in any list may be `{"text": "...", "voice": "audio/voice/x.mp3"}` instead of a string: it is said with its recorded take, like a `message` with a `voice` (write a voiced line's words out: its take can't say a filled-in `{object}` or `{item}`, and the validator warns). `voice.py --report` counts every catch-all line, voiced or not. Example: `"fallbacks": {"hand": ["I poke the {object}. Boop. Nothing."], "empty": {"look": ["Just the attic wall."]}, "self": {"look": ["That's me! Tilly."]}}`. |
| `simple_verbs` | boolean | no | One smart click, for gentle games (default `false`). The starting verb is "auto" (the pointing-hand cursor): a left-click on a thing runs its Hand interaction when it has one, walks through it when it is an exit, and otherwise Looks at it; a click on the floor walks there. Right-click still cycles look, move, hand and talk, then back to auto, for players who want to Look at or Talk to something that also answers to Hand. A gentle adventure should turn it on (and usually `verb_nudge: false`, since there is nothing to teach). |
| `look_range` | number \| false | no | Walking views: the default [look range](#look-range) for every object, in game units at the hero's full size. A Look on a thing farther than this from his feet walks him toward it until he is in range, then the look runs. Absent or `false` = off (look from anywhere; existing adventures are unchanged). A view's and an object's own `look_range` win over it. |
| `talk_range` | number \| false | no | Walking views: the default [talk range](#talk-range): a Talk on a thing farther than this walks the hero up to it first, then the talk runs. Absent or `false` = off. A view's and an object's own `talk_range` win over it. |
| `cutscenes` | object | no | Named cinematics, `{ "id": [IntroScene, ...] }` in the intro's format, played mid-game by the `play_cutscene` effect. See [Cutscenes and a playable prologue](#cutscenes-and-a-playable-prologue). |
| `passwords` | array | no | Codes a player types to start a fresh game at a later milestone, each shown to him when he reaches it: `{ id, title, code, effects?, from_dev_skip?, reveal_when? }`. Shipped in packages. See [Passwords](#passwords-settingpasswords). |
| `passwords_banner` | boolean | no | `false`: a reached code shows no banner, only the journal pin and ☰ → Codes (a young or short game, where a card mid-play interrupts). Default `true`. |
| `prologue` | object | no | `{ "view": "...", "skip_label"? }`: a playable opening. After the intro cinematic the game starts in `view` instead of `initial_view`, with no wake-up; a `play_cutscene` with `wake: true` ends it. See [Cutscenes and a playable prologue](#cutscenes-and-a-playable-prologue). |

### Views

Views define what the player sees. The main view is always the room. Closeup views zoom into specific areas.

```json
"views": [
  {
    "id": "main",
    "background_key": "main_room",
    "background_file": "backgrounds/main_room.png",
    "objects": ["chair", "radiator", "painting", "bed", "door", "window", "bookshelf", "floorboard", "wardrobe"]
  },
  {
    "id": "desk_closeup",
    "background_key": "desk_closeup",
    "background_file": "backgrounds/desk_closeup.png",
    "objects": ["desk_drawer", "desk_lamp", "notebook", "pen_holder"],
    "back_label": "Step back"
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique view identifier. |
| `name` | string | no | Display name, shown in the viewport's bottom-right corner. |
| `background_key` | string | yes | Key for the background image asset. (The renderer only reads `background_file`.) |
| `background_file` | string | yes | Relative path to the background image file. Without it, objects render as colored rectangles. |
| `background_fit` | `"cover"` or `"contain"` | no | How the image fills the 960x540 viewport. Default `cover`. |
| `objects` | string[] | yes | IDs of objects visible in this view. |
| `back_label` | string | no | Label for the "go back" action. Only on non-main views. |
| `room_animation` | string | no | Reserved: a whole-room motion such as `"breathe"` (a living, organic room). Typed, but not drawn yet; the engine ignores it. |
| `fallbacks` | object | no | This view's own catch-all lines, the same shape as `setting.fallbacks` (verb lists, `empty`, `self`, `combine`). Each list here wins over the adventure's for clicks in this view; a list left out uses the adventure's. A view with `self` lines also answers a click on the player character when a hotspot sits behind him, and during a prologue (where empty clicks are otherwise silent): for a verb or held item that has a `self` list (here or in `setting.fallbacks.self`), never Move, and an item only when the thing behind him has no `use_item` for that item (then the click is meant for it), or, for an item with its own `on_self` lines, when that `use_item` does no more than speak (only a puzzle use behind him wins over him). A click counts as on him only where his drawn pixels are (any frame of the row he is drawn in, opaque at that point of his current set's sheet; inside the set's `hitbox` too, if it has one; his old body box only until the sheet has been read), and never where the thing clicked is drawn in front of him there (a sprite on the `front` layer or nearer the camera than his feet, or a `view.foreground` mask over him): the cat's dish beside his legs is the dish, his coat over the table is him (Halfmoon's first-room panel round 3). The hover name follows the same test: with the mouse on him for such a verb, the name beside the cursor is the hero's (`character.name`), not the table behind him. A hero whose `character.object_id` names an object (Follow the Water's `nell`) takes clicks himself by the same rule: on his drawn pixels the click is his object's, unless a thing of the room is behind him and he doesn't take the held item himself (a `use_item` on his object, or the item's `on_self`), or that thing is a puzzle target for it (a `use_item` for the item that does more than speak); off his pixels it is the thing behind or the floor. The name beside the cursor is always whoever the click would reach, his name included over open floor whenever a click there answers as him. A hero with no `object_id` passes every other click through to the thing behind. Give `self.use_item` lines in his own voice so an item tried on him is answered by him, and an item its own `on_self` line where a shared one wouldn't fit (Halfmoon's `"self": {"use_item": ["Me? I'm sixty-three. Nothing in my pockets is going to fix that."]}`, and the matches' `"on_self": ["Not on me. A match is for the lamp, not the keeper."]`, each voiced). A spacewalk, say: `{"self": {"look": ["Suit's green across the board. Tether's clipped. Beard's regrettable."]}}`. |
| `look_range` | number \| false | no | This view's default [look range](#look-range), over `setting.look_range`; `false` = everything here is lookable from anywhere (unless an object sets its own). |
| `talk_range` | number \| false | no | This view's default [talk range](#talk-range), over `setting.talk_range`; `false` = talk from anywhere here. |
| `quick_exit` | boolean | no | `false`: no double-click exits in this view (`setting.quick_exit`): a patrol corridor where the walk is the tension. |
| `name_corner` | string | no | Full screen: the corner the room's name sits in, `"right"` (default, beside the hint button) or `"left"` (bottom left). For a room whose bottom-right corner holds a thing to click (the Marguerite's launch: the name sat on the line sack; Tilly's attic: Biscuit's pouf). Either corner's name also steps aside while the hero, or a pose standing in for him, has his feet under it (a phone's crop). Presentation only. |
| `items_tray` | `"folded"` | no | Full screen: the item tray folds to its tab while the player is in this view (hover or click the tab to open it), and is pinned open again on the way out if it was pinned, as a staged moment folds it. For a room whose right edge holds what must be seen: the Marguerite's stern, where the moray's hole (a warned death) and the hawksbill sit under the strip. Presentation only. The tray never needs this to keep off a room's clickable things: it goes in the bar under (or beside) the picture when the window leaves room for every item there, and in the picture it folds itself while it would cover a hotspot, its tab moving to a clear spot on either edge (see [The item tray keeps off the room](#the-item-tray-keeps-off-the-room)). |
| `hover_clear` | array of `[x, y, w, h]` | no | Boxes (960x720) the mouse's hover name keeps off where it can, as it keeps off another thing's sprite: a painted detail inside a bigger thing's hotspot that is what the player reads (Tilly's colour buttons beside the round door: the "Round Door" name sat on their bottom row). Presentation only. See [Hover names](#hover-names). |
| `enter_fade` | number | no | Seconds this view takes to fade up from black on arrival (default 0.9, it was 1.8 until Dec 20 2026; 0 cuts in). Set it longer for a dramatic arrival. Keep it short where an animation starts on arrival, like a door swinging open. |
| `subtitle_position` | `"top"` \| `"bottom"` | no | Full screen: `"top"` keeps this view's subtitle band (and a line's portrait) at the top of the picture, for a room whose foot holds what the player reads, such as a pickup on the floor (Follow the Water's crash room and its survival tin). `"bottom"` keeps it at the foot even while `setting.subtitle_avoid` would lift it for the hero, a line's portrait too, for a room whose top holds what the player watches (Blackmarsh's yard camera on its pole); only a line's own `message.position` moves it. Unset: as usual (`setting.subtitle_avoid` and `message.position` move it). |
| `camera_drift` | object | no | The whole picture breathes: a slow zoom to `zoom` (default 1.04) and back over `seconds` (default 18), panning by `pan` ([x, y] picture px, clamped so no edge shows) at the peak. Starts after any `enter_camera` move, at rest, so nothing jumps; clicks and walking work throughout. For places that should never sit still (floating in orbit). A spacewalk, say: `{ "zoom": 1.045, "seconds": 16, "pan": [-12, 6] }`. |
| `enter_camera` | object | no | A camera move the first time the player enters (or every time, with `every_time: true`): the picture starts zoomed `zoom`× on `focus` ([x, y], 960x720) and eases out to the whole room over `seconds`. The room is playable during the move, and any click finishes it at once. `fade_in`: seconds of fade up from black when this is a prologue's first view. Use it for an opening shot instead of a separate cinematic, so the player is the game's own sprite from the first frame. `quiet_seconds`: seconds from arrival during which the view's ambience and music stay silent, so the player takes in the place before hearing anything (a click that finishes the move ends the quiet; start timed `on_enter` lines after it). `hold`: seconds of black before the fade and the move begin, with the room's sound already playing. A spacewalk, say: `{ "focus": [334, 332], "zoom": 2.3, "seconds": 12, "fade_in": 12, "hold": 3.5 }` (3.5 s of black with only his radio playing, then the fade lasts the whole move; the first voice line 5 s into the fade). The fade eases in and out, so the first seconds stay dark and the picture arrives gently. |
| `ambient_text` | string | no | The idle line under the picture in this view, instead of `setting.ambient_text` (`""` for none). |
| `hints` | ViewHint[] | no | Progressive hints for this view (see below). |
| `sprite_filter` | string | no | A CSS filter applied to the player character and every object sprite in this view (people, props), so they are lit like the room: `"brightness(0.62) saturate(0.7) sepia(0.2) hue-rotate(185deg)"` for a moonlit cell, `"brightness(0.25)"` for a pitch-dark tunnel. An object sprite's own `sprite.filter` overrides it; `"none"` draws that sprite as painted (a lamp, a glowing screen). Security feeds of this view use it too. |
| `sprite_grain` | number or `{amount, scale}` | no | This room's paper grain on sprites, overriding `setting.sprite_grain` (`0`: none here). |
| `character` | object | no | Character sprite placement for this view: `{x, y, facing, sprite_set, frame, shadow}`. Position is bottom-center anchor in 960x720 space. Optional `shadow` overrides the global character shadow for this view only. Optional `tether`: a safety line from a fixed point to him that follows him as he walks or drifts (a spacewalk): `{from: [x, y] (960x720), attach: [fx, fy] (where it clips on, fractions of his frame; default [0.5, 0.55], the waist), anchor (a point name from the sprite sets' `anchors`, the shape a wearable's `anchor` reads: on every frame of a set that gives the point, the line clips on there instead, so it stays on a helmet through a fall or a sink while the body stays where it lies; other sets use `attach`; the validator warns when no set gives the point), only_with_anchor (true: drawn only on frames of a set that gives `anchor`'s point and hidden otherwise: Follow the Water's hand line runs from the ceiba's knot to her fists while she lowers herself down the gully's bank and hauls herself back up, and is not there while she walks, `{"from": [484, 402], "anchor": "hands", "only_with_anchor": true, "sag": 4}`), front_anchor (a second point name: used on a side-on frame while he faces toward where the line comes from, its last fixed `via` point or else `from`; a set without the point keeps `anchor`. A line clipped to the back of a prone diver's helmet, swum toward, ran behind her outstretched arm and seemed to end at her glove; the Marguerite gives her swim and float sets a `hose_front` point under her waist), sag (how loosely it curves, default 30; with `via` or `rest`, the first stretch's), via (points the line runs through on its way, in 960x720, `[[x, y], …]`; a point may be `{at: [x, y], when: [conditions]}`, kept only while its conditions hold: the Marguerite's air hose lies along the hold's, engine room's, boiler room's and stokehold's floor from the hatch, and in the boiler room climbs the ladder with her while she is up on the ledge), rest (true: after the `via` points the line drops to the floor below her feet and rises to the clip point, so it lies on the deck instead of hanging in the air; after its first stretch the line bends smoothly through every point, a curve with no corners (`engine/tetherPath.ts`, since Dec 22 2026: a hose laid round the floor read as right angles)), rest_behind (with `rest`, on a side-on frame: how far behind him, in 960x720 units, the line comes down to the floor, so it rises up his back instead of behind his legs; default 0, straight under the clip; the Marguerite's hose uses 14), rest_side (with `rest`, on a frame facing toward or away from us: how far to his side, in 960x720 units, the line comes down, on the side its last `via` point (or `from`) lies, so it rises up his flank instead of coming out between his legs; never nearer than half his drawn frame and 4 units (a line drawn behind him that comes down under him shows only where it meets the floor at a boot, as if plugged into his heel: the Marguerite's launch, Dec 27 2026), and when it comes down that close beside him (within three quarters of his frame's width) it rises straight up beside him to his shoulder and tucks in behind it there, so it reads as running up his back to the clip; default 0; the Marguerite's hose uses 36; `rest_behind` and `rest_side` never lay the line beyond its last fixed point on the far side from him: then it comes down halfway between, so it never doubles back in a hairpin), rest_floor (with `rest`: a floor line y in 960x720, or `{y, when: [conditions]}` used only while they hold; when he is above it (swimming up off the floor) the line comes down to it, not to just under his feet: the Marguerite's hose drops from her helmet to the deck and lies along it while she floats high indoors), slack (with `via` or `rest`: every run between the line's points 160 units or more across, not the first stretch, which has `sag`, bows down through its middle by this fraction of its width, so a hose laid a long way over the floor lies slack instead of ruled straight; a steep run hangs as it is, except the rise from a resting line's floor corner up to the next point, 160 or more tall and steeper than wide: its corner moves toward where the line comes from and it leans into the rise, so it never stands as a rod; default 0; the Marguerite uses 0.05; on a prone figure with a `tether_trail`, a rise to her at least 50 units tall and steeper than 2:1 bows out the way the floor run before it was going, and every corner sharper than 60 degrees is rounded, since polish round 12: a plumb rod off the boards and a square bracket at the helmet), from_dark (under `setting.pixel_art`: the line's first this many units from `from` drawn in its outline colour alone, so a line out of a dark doorway shows no cut end; default 0; cabin 14 uses 40), from_dark_color ([r,g,b], the colour that stretch is drawn in, no outline round it: the doorway's own dark; default the outline's near-black), color [r,g,b], width (default 2; it thins with the floor's `depth_scale`, at 60% of the rate he shrinks), dashed}`. It rises and falls with a sprite set's `bob`. Under `setting.pixel_art` it is drawn on the game grid (since polish round 11 on the Marguerite, Dec 27 2026: a smooth vector line read as drawn on top of the pixel art): whole game pixels with a dark one-pixel outline and a lit top edge in the line's colour toward white, its `bob` in whole-pixel steps; `dashed` is ignored there (`engine/pixelTether.ts`). A pose object's `sprite.tether` (a copy of his, so the line stays on him while a pose stands in) resolves its conditional `via` points and `rest_floor` the same way (since polish round 5: they were dropped, and the boiler room's hose cut straight across the water during the air-pocket pose). |
| `ambient_audio` | string or string[] | no | Ambient audio track(s) for this view, overriding the adventure-level `setting.ambient_audio`. Loops continuously while the player is in this view. Falls back to `setting.ambient_audio` when not specified. |
| `lighting_variants` | array | no | Lighting that replaces `ambient_lighting` while its conditions hold: `[{ "when": [conditions], "lighting": { "lights": [...] } }]`, the first match wins. Example: red alarm strobes after an override (`flag_is security_locks_overridden`). A variant may carry its own `sprite_filter`, which replaces the view's while it holds, so the hero and the sprites are lit like the room as it now is (Halfmoon Ledge's lamp room: cold navy until the lamp is lit, then warm); without one the view's `sprite_filter` stays. |
| `enter_sound` | string or null | no | Sound played on entering this view (a `setting.sounds` key or a path). `null` or `""` = silent (close-ups). Default: `setting.sounds.room_transition`. A `set_view` with its own `sound` wins. |
| `music` | string or null | no | Music for this view, overriding `setting.music`; `null` = silence. The same track carries on uninterrupted between rooms. |
| `on_enter` | Effect[] | no | Effects run each time the player enters this view with `set_view`, after any meter cost: refill a meter, say a line ("A cold draught from the north"). |
| `map_xy` | [col, row] | no | The view's square on a grid map (row 0 = north). The `sense` effect uses it to name directions. |
| `ambient_lighting` | object | no | Per-view ambient lighting: `{ "lights": [...], "flicker": bool }`. Each light is `{ x, y, radius, color, pulse_speed, pulse_amount, alpha, phase? }`: `x`/`y` are 0-1 fractions of the viewport, `radius` is a fraction of its larger side, `color` is `[r, g, b]`, `pulse_speed`/`pulse_amount` (both required numbers) shape a slow breathing glow. A light with `"follow": "hero"` goes where the hero goes (a lamp she carries): its `x`/`y` are then an offset from his feet, in fractions of the viewport (`y: -0.12` centres it on his chest). `"blend": "screen"` on the lighting makes its lights lighten the painting as light does instead of laying a coloured haze over it (a lamp pool in a dark room). Drawn on a canvas over the background. |
| `foreground` | `[{polygon, baseline?, when?}]` | no | Painted scenery that stands in front of sprites: each entry cuts `polygon` ([[x, y], …], 960x720) out of the background painting and draws it over the character and object sprites, so a rail, a pipe or a table edge in the painting covers whatever passes behind it. With `baseline` (a 960x720 y) it sorts like a sprite standing there: in front of anything whose feet are above it, behind anything nearer the camera; without one it is in front of everything. `when`: only while those conditions hold. No art needed: the painting is its own mask. The room's ambient light (`ambient_lighting`, a `lighting_variants` light) is drawn over each mask too, so in a lit or dusk room the copy matches the painting under it instead of showing as a box of the unlit painting (only over the mask's own box and only the lights that reach it, so a small mask costs little). For example, a rail in front of a hook's ring: `{"polygon": [[353, 163], …], "baseline": 300}`. |
| `particles` | ParticleEmitter[] | no | Ambient particles over the painting: shooting stars, twinkling stars, drifting dust or snow, sparks, a flash in a cloud. Several emitters per view, each with its own region, timing and `when`. See [Particles](#particles). |

### View Hints

Each view can have a `hints` array that provides progressive guidance to the player. When the player requests a hint, the engine evaluates each hint's `when` conditions in order and returns the **last** matching hint — so hints should be ordered from general to specific. As the player progresses (sets flags, collects items), more specific hints become active.

```json
"hints": [
  { "text": "Look around carefully. There might be something useful here.", "when": [] },
  { "text": "The desk drawer looks like it could be opened.", "when": [{"type": "flag_is", "flag": "room_searched", "value": "true"}] },
  { "text": "Try using the key on the desk drawer.", "when": [{"type": "has_item", "item": "brass_key"}] }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `text` | string | yes | The hint text shown to the player. |
| `when` | Condition[] | yes | Conditions that must ALL be true for this hint to be active. Empty array `[]` means always active. |
| `nudge` | string | no | A gentler first answer. The first time this hint is the one asked for, the player gets the nudge ("Preacher asked for something long and something heavy. You're sitting on one of them."); asking again while the same hint still matches gives `text`, the full answer. Players who only need a push never see the spoiler. Undo and checkpoints keep which nudges were seen. |
| `voice` | string | no | A recorded clip of `text`, played when the hint is shown (asked for with the hint button), so a player who can't read yet hears the help. The validator checks the file. |
| `nudge_voice` | string | no | A recorded clip of `nudge`. |

When the player transitions to a closeup view (via a `set_view` effect), the viewport switches to that view's background and shows only that view's objects. On views with a `back_label`, a back button at the top-left returns to the previous view.

**How backgrounds and objects relate:** When a background image is present, objects are invisible clickable hotspot regions positioned over the art. The player clicks on what they see in the painting; the hotspot region determines which object they clicked. When no background image is present, objects render as colored rectangles with labels (prototyping mode).

---

## Flags

Global state variables that track progress. Flags are key-value string pairs.

```json
"flags": {
  "bound_to_chair": "true",
  "chair_empty": "false",
  "found_escape_route": "false",
  "safe_code_known": "false"
}
```

All flags must be initialized here. Conditions can check flag values; effects can set them.

Use flags for abstract state that doesn't belong on a specific object: "has the player learned the code?", "has the killer been alerted?", "is phase 2 triggered?"

---

## Items

Inventory items the player can collect, examine, use, and combine.

```json
"items": [
  {
    "id": "rusty_nail",
    "name": "Bent Nail",
    "description": "A rusty nail, slightly bent. Could scratch or pry small things.",
    "icon": "nail",
    "examine": [
      {
        "verb": "look",
        "when": [],
        "then": [
          { "type": "message", "text": "About 3 inches long. The tip is still sharp." }
        ]
      },
      {
        "verb": "hand",
        "when": [],
        "then": [
          { "type": "message", "text": "You bend it back and forth. It's sturdy enough." }
        ]
      }
    ]
  },
  {
    "id": "torn_note_a",
    "name": "Torn Note (left half)",
    "description": "A torn piece of paper with neat handwriting.",
    "icon": "paper",
    "examine": [
      {
        "verb": "look",
        "when": [],
        "then": [
          { "type": "message", "text": "Numbers in careful handwriting: '7-4...' The rest is torn away." },
          { "type": "set_flag", "flag": "seen_partial_code", "value": "true" }
        ]
      }
    ]
  },
  {
    "id": "old_key",
    "name": "Tarnished Key",
    "description": "A brass key, green with age.",
    "icon": "key",
    "examine": [
      {
        "verb": "look",
        "when": [{ "type": "flag_not", "flag": "key_examined", "value": "true" }],
        "then": [
          { "type": "message", "text": "Stamped into the bow: '302'. A room number?" },
          { "type": "set_flag", "flag": "key_examined", "value": "true" },
          { "type": "set_flag", "flag": "knows_room_number", "value": "true" }
        ]
      },
      {
        "verb": "look",
        "when": [{ "type": "flag_is", "flag": "key_examined", "value": "true" }],
        "then": [
          { "type": "message", "text": "A brass key stamped '302'." }
        ]
      }
    ]
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique item identifier. Referenced everywhere. |
| `name` | string | yes | Display name in inventory. |
| `name_in_line` | string | no | How the name reads mid-sentence in a templated catch-all line: "the letter to Danny" for `Letter to Danny`. Default: the name in lower case, keeping a possessive ("Dunleavy's marker", "the Queen's egg") or an all-capitals word ("PVC pipe") as written. `{Item}` in a line is the name as written. |
| `fallback` | line[] | no | This item's own catch-all lines when it is used on a thing with no answer for it: `["The scalpel's too fine for the {object}."]` (`{object}` = the thing; strings or `{text, voice}`). Checked after the thing's own `fallbacks.use_item` and before the view's and `setting.fallbacks.use_item`, so twenty items don't share one generic line. |
| `on_self` | line[] | no | This item's own lines when it is tried on the hero himself (a click on his figure with it in hand, in a view with `fallbacks.self`): said before the view's and `setting.fallbacks.self.use_item` pools, so each item answers in his voice for what it is (`["Not on me. A match is for the lamp, not the keeper."]`; strings or `{text, voice}`). An item with `on_self` is answered on him even where no `self.use_item` pool is written, and it is his to take: on his drawn pixels a thing behind him wins the click only with a real puzzle use for the item (a `use_item` that does more than speak, sound or react), never a words-only answer (Halfmoon's first-room panel round 4: with the matches in hand his coat read "Table", whose "Not near my letter" took the click). The hover name follows. |
| `description` | string | yes | Short description shown on hover. |
| `icon` | string | no | Built-in SVG icon keyword (`ItemIcon.tsx`: `vial`, `shard`, `probe`, `card`, `crystal`, `key`, `map`, `helmet`, `note`, …). Unknown keys render a ◆ glyph. |
| `icon_file` | string | no | Path to an inventory icon image, relative to the adventure folder (e.g. `"items/carcass_hook.png"`). Overrides `icon`. Convention: 326×273 transparent PNG, object centered; rendered 28px tall. See [ART_GUIDE.md](ART_GUIDE.md#inventory-icons). |
| `examine` | interaction[] | no | Interactions when examining this item in inventory. Same format as object interactions, but only `verb: "look"` is ever run: the player examines an item with Look alone (the validator warns on any other verb). |

An item ID is **not** an object ID. When a world object yields an item, they are separate records: `neural_tendril_sample` (the thing lying in the morgue) gives `severed_neural_tendril` (the thing in your pocket). `use_item` interactions, `has_item` conditions, and `combinations` must always reference the **item** ID. Mixing them up fails silently (the interaction just never matches).

### Key Design Point: Dual-Purpose Items

Items should carry hidden information revealed through examination. This is how the classic adventures created "aha!" moments — you pick up a key for one reason, examine it later, and discover it has a room number stamped on it that solves a completely different puzzle.

The `examine` interactions support full condition/effect chains, so examining an item can:
- Reveal clues (set flags)
- Change the item (transform_item effect)
- Unlock new interactions elsewhere

---

## Combinations

Define how inventory items can be merged together.

```json
"combinations": [
  {
    "items": ["torn_note_a", "torn_note_b"],
    "result": "complete_note",
    "consumes": true,
    "message": "You hold the torn halves together. A combination: 7-4-1-9.",
    "noise": 0,
    "conditions": []
  },
  {
    "items": ["cloth_strip", "glass_shard"],
    "result": "makeshift_knife",
    "consumes": true,
    "message": "You wrap the cloth around the glass. Crude, but it'll cut.",
    "noise": 5,
    "conditions": []
  },
  {
    "items": ["empty_bottle", "cleaning_fluid"],
    "result": "acid_bottle",
    "consumes": true,
    "message": "You pour the fluid into the bottle. Handle with care.",
    "noise": 3,
    "conditions": [
      { "type": "flag_is", "flag": "knows_acid_recipe", "value": "true" }
    ]
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `items` | string[2] | yes | Exactly two item IDs. Order doesn't matter. |
| `result` | string | yes | ID of the item produced. Must exist in `items[]`. |
| `consumes` | boolean | yes | If true, both source items are removed. If false, they stay (tool use). |
| `message` | string | yes | Text shown to the player on successful combination. |
| `voice` | string | no | A voice clip for `message`. |
| `then` | effect[] | no | Effects run after a successful combination (points with `add_score`, flags, more lines). |
| `noise` | number | no | Noise generated. Default 0. |
| `conditions` | condition[] | no | Additional conditions that must be met. Default: none. |

Order of `items` doesn't matter — combining A+B is the same as B+A.

The `conditions` field lets you gate combinations: maybe you can only combine items after reading instructions, or only while at a specific view (workbench closeup).

---

## Item Consumption (Tools vs. Ingredients)

The engine **never removes an item on its own**. Whether an item survives a use is always the author's explicit choice:

| Situation | How the item is consumed | How it is kept |
|-----------|--------------------------|----------------|
| Using an item on a world object (`use_item`) | Add `{ "type": "remove_item", "item": "..." }` to that interaction's `then` | Omit `remove_item`; the item stays in inventory |
| Combining two items | `"consumes": true` removes **both** inputs | `"consumes": false` keeps both (tool-style crafting) |
| Turning one item into another | `{ "type": "transform_item", "item": "old", "into": "new" }` | — |

Because consumption is per-interaction, **the same item can be a reusable tool in one place and a spent ingredient in another.** For example (an alien probe, kept and then spent):

```json
// Processing Lab — the probe cuts a restraint strap free. The probe is KEPT.
{ "verb": "use_item", "item": "surgical_probe",
  "when": [{ "type": "object_state", "object": "restraint_straps", "state": "default" }],
  "then": [
    { "type": "message", "text": "Choir tools for Choir flesh: the strap parts like wet paper..." },
    { "type": "add_item", "item": "restraint_strap" },
    { "type": "set_state", "object": "restraint_straps", "state": "cut" }
  ] }

// Fan Chamber — the probe is jammed into the fan's gears. The probe is CONSUMED.
{ "verb": "use_item", "item": "surgical_probe", "when": [...],
  "then": [
    { "type": "message", "text": "You jam the probe into the gears..." },
    { "type": "remove_item", "item": "surgical_probe" },
    { "type": "set_state", "object": "vent_fan", "state": "jammed" }
  ] }
```

And a consuming combination feeding a consuming use: `restraint_strap` + `carcass_hook` → `grappling_line` (`"consumes": true`), then `use_item grappling_line` on the gap removes the line because it stays rigged across the gap (a hidden world object is shown to depict it).

**Tooling.** `node tools/validate-adventure.mjs <adventure.json>` catches bad item/object IDs and `use_item` interactions missing their `item`. `node tools/softlock-search.mjs <adventure.json> --goal <expr>` exhaustively checks that no reachable state is unwinnable.

**Soft-lock rule.** Every `remove_item` (and every `"consumes": true`) is a promise that the item is not needed again on any path. Before adding one, search the adventure for every `has_item`, `use_item`, and combination that references the item, and confirm none of them is required after this point. If it might be, keep the item, or give the player a second source. See Validation Rules → Reachability.

---

## Objects

World objects are everything the player can see and interact with in the game world. Furniture, doors, windows, containers, switches, decorations, hiding spots.

```json
"objects": [
  {
    "id": "painting",
    "name": "Oil Painting",
    "description": "An unsettling portrait in a heavy frame.",
    "position": { "x": 300, "y": 220 },
    "size": { "width": 100, "height": 80 },
    "visual": {
      "color": "#3a3020",
      "stroke_color": "#4a4030",
      "label": "Painting",
      "shape": "rect"
    },
    "initial_state": "hanging",
    "initially_visible": true,
    "hiding_spot": false,
    "interactions": [ ... ]
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique object identifier. |
| `name` | string | yes | Display name on hover/interaction. |
| `name_in_line` | string | no | How the name reads mid-sentence in a templated catch-all line: "the letter to Danny" for `Letter to Danny`. Default: the name in lower case, keeping a possessive ("Dunleavy's marker", "the Queen's egg") or an all-capitals word ("PVC pipe") as written. `{Object}` in a line is the name as written. |
| `description` | string | no | Brief description for accessibility/tooltips. |
| `position` | `{x, y}` | yes | **Top-left corner** of the hotspot box in the 960x720 coordinate space. Convert from image pixels: `json_x = img_x × (960/IMG_W)`, `json_y = img_y × (720/IMG_H)`. Must satisfy `x + size.width ≤ 960`, `y + size.height ≤ 720`. |
| `size` | `{width, height}` | yes | Clickable region dimensions in the 960x720 space. Minimum ~25×20 recommended for usability. |
| `visual` | object | no | Fallback rendering when no background image. |
| `visual.color` | string | no | Fill color (hex). |
| `visual.stroke_color` | string | no | Border color (hex). |
| `visual.label` | string | no | Text label below object. |
| `visual.shape` | `"rect"` `"circle"` `"ellipse"` | no | Shape. Default `"rect"`. |
| `initial_state` | string | yes | Starting state. |
| `initially_visible` | boolean | no | Whether visible at game start. Default `true`. |
| `visible_with` | string | no | Derived visibility: the object is shown exactly while the object with this id is shown (and `visible_when` holds); `show_object`/`hide_object` on it do nothing. For a part that goes with another: a body through the slot that goes with the face at the window, the open slot that goes with the tray. The soft-lock search needs nothing for it (it reads the engine's visible objects). |
| `visible_when` | Condition[] | no | Shown only while these hold too: with `visible_with`, on top of the leader's visibility; alone, on top of its own `show_object`/`hide_object` state (`"visible_with": "shoes_face", "visible_when": [{"type": "object_state", "object": "tray", "state": "full"}]`). |
| `hiding_spot` | boolean | no | Whether the player can hide here. Default `false`. |
| `hover` | boolean | no | `false` keeps this object's name and the lit cursor off when the mouse is over it (`setting.hover_names`): a deliberate secret, or a name that would give something away. Default true; `reveal: false` implies it. |
| `reveal` | boolean | no | `false` keeps this object out of the hold-Tab markers (`setting.hotspot_reveal`): a secret the player should find by looking. Default shown. |
| `sprite` | object | no | Animated sprite sheet for this object. See **Object Sprites** below. |
| `line` | object | no | A rope, cable or strap the engine draws between two points (no art): `{from: [x, y], to: [x, y]` (960x720), `sag` (how far its middle hangs below the straight line, default 20), `width` (default 3), `color` ([r,g,b], default a brown rope), `twist` (a second colour in bands along it, a braided rope), `twist_length` (band length, default 6), `outline` ([r,g,b] or `null`, default dark), `dip` (how far it sinks under the hero at its middle while he travels it, default 18)`}`. Drawn crisp, just behind the object's sprite (the knots and hooks at its ends). A `traverse` with `along` carries the hero over it and it sinks under him where he hangs. Shown and hidden with the object. A grappling line over a gap, say. |
| `fallbacks` | object | no | This object's own catch-all lines, for a verb or item it has no interaction for, in the voice of whoever answers: verb lists only (`look`, `move`, `hand`, `talk`, `use_item`; no `empty`, `self` or `combine`). Each list wins over the view's and the adventure's `fallbacks` (object > the held item's own `fallback` > view > `setting`), and a list left out falls through to them. `{object}` = this object's name and `{item}` = the held item's name, both mid-sentence (`name_in_line`; `{Object}`/`{Item}` as written); a line with `{item}` is used only with an item in hand. A Look with no interaction still says the `description`. A guard who answers any item offered in his own voice: `"fallbacks": {"use_item": ["Kroll eyes the {item}. \"Put that away before I make it evidence.\""], "hand": ["\"Touch me again, Gus. Go on.\""]}`. A line that describes the person reacting can show it: `{"text": "Tank chews, swallows, and says nothing.", "voice": "...", "react": {"frames": [2, 3, 4, 3, 2], "fps": 3}}` plays those frames of the object's sprite once as the line is said, exactly as `play_animation` with `frames` (presentation only; `react.object` names another object's sprite, such as the bust behind a legs hotspot), so a person answers every item on screen without an interaction per item. The validator's item coverage (`--showcase`) counts an object's own `use_item` line (naming `{item}` or not: it is in that person's voice) as half an answer to every item, and warns on a person (Talk opens a dialogue or says a line with a `speaker` other than the hero; `metadata.lint.people: [ids]` adds more) who answers under half the items tried on him. |
| `exit_arrow` | `"left"`, `"right"`, `"up"` or `"down"` | no | Which way a way out's arrow points, where the box's own place would point it wrong: the pill with `setting.exit_hints`, and the chevron a touch screen draws at a plain way out (a stair on the right edge that goes up: Halfmoon's keeper's room). Unset: from the box, see `exit_hints` under Setting and "On a touch screen, ways out are easy to tap". |
| `exit_known` | boolean | no | With `setting.exit_hints`: a way out the player can already see leads somewhere names its room while it is shut, before the player has been there (Follow the Water's lane, blocked by the Cub's fallen tops with daylight at its end: "↓ The Swath" before the chop). Unset, a shut way out names its room only once visited, so a bolted grille never gives away what is behind it. The room comes from a later Move's `set_view`, also inside a `traverse`'s or pose's `then`, a `delay_then` or a dialogue choice. |
| `walk_to` | `{x, y, facing}` or `false` | no | Walking views: where the character stands to Hand, Use or Move this object (default: the nearest floor point). `false` = he acts from where he stands. See [Walkable Areas](#walkable-areas-click-to-walk). |
| `walk_to_variants` | array | no | Other stand spots chosen by state: `[{ when, walk_to }]`; the first whose `when` holds replaces `walk_to` (each `walk_to` a `{x, y, facing}`, pulled onto the floor in force like `walk_to`). Use it with `walk_area_variants` when the hero reaches a thing from two floors: the Marguerite's diver floats up beside the galley's crock with her boots off and stands at its foot in them (`"walk_to_variants": [{"when": [{"type": "flag_not", "flag": "afloat"}], "walk_to": {"x": 340, "y": 600, "facing": "right"}}]`). |
| `look_range` | number \| false | no | Walking views: how close (game units, from his feet to this object's stand point) the hero must be to Look at it; farther away, a Look walks him into range first. `false` = lookable from anywhere (a window, the sky, a big machine). Wins over the view's and the setting's. See [Look range](#look-range). |
| `talk_range` | number \| false | no | Walking views: how close the hero must be to Talk to it, measured like `look_range`; farther away, a Talk walks him up first. `false` = talk from anywhere (a voice through a wall, a radio). Wins over the view's and the setting's. See [Talk range](#talk-range). |
| `exit_steps` | `[{object, seconds, sound?}, ...]` | no | A hiding pose (a `start_hiding` `object`): how he gets out of it when the player clicks to walk away (sit up, stand), shown before the walk. Presentation only. See [Getting into and out of a hiding pose](#getting-into-and-out-of-a-hiding-pose). |
| `layer` | `"floor"` \| `"sorted"` \| `"front"` | no | Walking views, sprite objects: `"floor"` always draws under the character (a rug, a grate), `"front"` always over him (a door rim he steps behind), `"sorted"` (default) by the sprite's base line. |
| `screen_feed` | object | no | A live picture of another room inside this hotspot box (a painted monitor that works). See [Security feeds](#security-feeds-viewcctv). |
| `shadow` | object | no | Shadow ellipse rendered beneath the sprite. See **Sprite Shadows** below. |
| `enter` | object | no | Sprite objects: it comes in to its spot along a path each time the player enters its room (two coatis walking in across a plaza). Presentation only. See [Coming and going](#coming-and-going-objectenter-and-objectleave). |
| `leave` | object | no | Sprite objects: it goes off along a path when the player reaches for it (a Hand by default), gone for the rest of the visit and back next time (a bird flying off). Presentation only: no state. See [Coming and going](#coming-and-going-objectenter-and-objectleave). |
| `interactions` | interaction[] | yes | What happens when the player interacts. |

### Object Sprites

Objects can optionally render as animated sprite sheets instead of (or in addition to) their hotspot box. When an object has a `sprite`, the sprite is rendered at the object's `position` using **bottom-center anchoring**: `position.x` is the horizontal center, `position.y` is the bottom edge.

```json
"sprite": {
  "file": "sprites/holographic_planets.png",
  "frame_width": 128,
  "frame_height": 96,
  "columns": 4,
  "rows": 1,
  "frame_rate": 2,
  "scale": 3
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | string | yes | Path to sprite sheet image, relative to adventure folder. |
| `frame_width` | number | yes | Width of a single frame in pixels. |
| `frame_height` | number | yes | Height of a single frame in pixels. |
| `columns` | number | yes | Number of columns in the sprite sheet grid. |
| `rows` | number | yes | Number of rows in the sprite sheet grid. |
| `frame_rate` | number | yes | Animation frames per second. `0` = static (shows first frame). |
| `loop` | boolean | no | `false` plays the frames once and holds the last one; the `play_animation` effect restarts it. Default `true`. The held frame stays on screen until the object is hidden, so a one-shot's last frame is a finished picture: never end a sheet on an empty or nearly empty frame (Halfmoon Ledge's round 23: the turned schooner ran off to a lone lantern speck that hung in the glass; end on her, held going about, and hide the object when she should be gone). |
| `flip` | boolean | no | `true` draws the sheet mirrored left-to-right, so a figure painted facing right faces left. Default `false`. |
| `side_on` | boolean | no | `true`: the sheet is a figure seen side-on, drawn facing right (`flip` faces it left). Its `tether`'s `rest_behind` then lays the line down behind it, on its back's side, as the hero's side-on frames do; without it an object's resting line comes down by `rest_side`, toward where the line comes from. A pose prop standing in for a hero with a hose wants it: the Marguerite's kneel to the conger faces left, toward the hose's source, and the line ran into her faceplate (polish round 8). Default `false`. |
| `scale_with_depth` | boolean | no | `true`: a figure standing on the floor (a cat, a guard) is drawn smaller farther back, like the hero, in a room whose `walk_area` has a `depth_scale`. `scale` is its size at its own `position`; on a `move_object` run, or after one, it is multiplied by the floor's depth where it stands over the depth at that position, so a cat that trots to the far door shrinks as it goes. Default `false`: a fixed size (a `play_pose` stand-in is sized for its one spot, and the hero's own traverse is always scaled by the floor). |
| `sizes` | array | no | Other drawn sizes of this sheet, picked by the size the floor would draw it at (`scale_with_depth`, a `move_object` run, a run's own `size`): `[{ size, file?, frame_width?, frame_height?, scale? }]`. See [Size and perspective](#size-and-perspective). |
| `filter` | string | no | A CSS filter for this sprite, overriding its view's `sprite_filter`. `"none"` draws it as painted (something that gives off its own light). |
| `grain` | boolean | no | `false`: no `setting.sprite_grain` paper grain on this sprite. |
| `glow` | object | no | The sprite pulses with light while `when` holds: `{color: [r,g,b], radius (px of halo at peak, default 12), period (seconds per pulse, default 1.2), brightness (at peak, default 1.5), low (how much of the halo stays at the dimmest, default 0.35), when: [conditions]}` (no `when`: always). One picture and a condition instead of a baked pulse sheet and objects shown and hidden around it. Halfmoon's lit lens and flame (`lamp_fire`, glowing once the lamp is lit), or an armed button glowing while a terminal is unlocked. For things that give light (a lamp, a fire, a lit button), never to mark a pickup as an item. In a pixel-art game (`setting.pixel_art`) the halo is drawn in game pixels instead of a blur: up to three rings round the sprite's own pixels, each a whole number of game pixels thick (`radius` shared out between them, inner to outer about 0.55, 0.32 and 0.15 strong, corners cut by one game pixel), on the game grid, pulsing between `low` and full in steps; the sprite itself only brightens. Keep the sprite's alpha to the thing that gives light (a lens, not the window behind it): every opaque pixel gets a ring. Halfmoon Ledge's lit lens (`radius` 13, `brightness` 1.1) and its flame (`brightness` 1.5, the hottest point). |
| `tether` | object | no | A safety line from a fixed point to this figure, drawn behind it: the same fields as a character placement's `tether`. |
| `scale` | number | yes | Render scale multiplier. Rendered size = `frame_width × scale` by `frame_height × scale`. |
| `hit_min` | number | no | A small pickup's click pad: at least this many 960x720 units wide and tall, centred on the sprite (Halfmoon's gulls use a 40-unit pad). An object sprite's click area is otherwise the drawn sprite, whatever its `size`. With `visual.animation: "glimmer"` the sprite also gets the room's glint. |
| `pass_through` | boolean | no | `true`: clicks go through the picture to whatever is behind it. Use it for poses that stand in for the hero (`start_hiding` `object`, `play_pose`) and for foreground figures in a close-up. |
| `edge_ok` | string[] | no | Pixel-art games: the frame edges (`"top"`, `"left"`, `"right"`, `"bottom"`) this sheet may touch on purpose, for `tools/check-pixel-art.py` (a figure cut off by its cell is otherwise an error). The engine ignores it. |
| `sync_cycle` | string | no | A `cycles` id: the first row's frames are spread over that cycle's period instead of `frame_rate` (a throat opening and closing with a breath). See [Cycles](#cycles). |
| `frame_when` | `[{when, frame}]` | no | A still frame chosen by state: the first entry whose conditions hold wins and stops the animation (Blackmarsh's sun stripe on the cell floor, picked by the `time` flag). |
| `sequence` | number[] | no | The frames the animation plays, in this order, instead of every column: `[0, 1, 2]` loops the first three and keeps frame 3 for a `frame_when` (a creature that paces on 0-2 and turns to face the hero on 3 while he talks to it); `[0, 1, 2, 1]` ping-pongs. Indices count along the row from 0. |
| `frame_sounds` | object | no | Sounds on frames: `{"3": "mrrp"}` plays that sound (a `setting.sounds` key or a file) each time frame 3 (counted along the row from 0) shows, in step with the sheet whatever its `frame_rate`: a purr on the cat's peek frame, a clunk as a lid lands. Presentation only: nothing in the game state waits for it. Use it instead of a `delay_then` timed beside the sprite (`delay_then` 0.3 s, `play_sound`), which drifts the moment the sheet changes. The validator checks the frame exists and the sound resolves. |
| `fade_in` / `fade_out` | number | no | Seconds to fade in on `show_object` / out on `hide_object`, only while the player is in the room. Default 0 (pops). A door easing open; a figure slipping away. |
| `mouth` | object | no | Where the player's mouth is on this sprite (a pose that shows him): `{points: [[x, y], …], width, open?}` in frame pixels, one point per column. A dark oval opens there with his spoken lines. See [Character Sprite](#character-sprite). |
| `talk` | `{file, rows}` | no | Talking frames for a pose that shows the player: a sheet with the same columns and frame size, one row per mouth shape (closed to wide open). |
| `talk_overlay` | object | no | Mouth patches drawn over the current frame while a spoken line plays; wins over `talk` and `mouth`, and is far smaller. See **Talking overlays** below. |
| `speaker` | string or list | no | Who this sprite is, for lip movement: the speaker name(s) whose voiced lines move its `talk_overlay`, `talk` or `mouth` (as `message.speaker`, `show_dialogue.speaker`, a portrait's `name` or a `setting.speakers` id; every name a `setting.speakers` entry shows counts as that entry). Without it those follow the hero's own lines (a sprite that shows him). See **Lip movement for other people** below. |

### Sprite Shadows

Both object sprites and character sprites can have shadows — dark ellipses rendered beneath the sprite to ground it visually. Object shadows are configured on the object itself. Character shadows can be set globally on the character config, and optionally overridden per-view in the character placement.

```json
"shadow": {
  "offset_x": 0,
  "offset_y": 2,
  "width": 60,
  "height": 12,
  "opacity": 0.85,
  "color": "rgba(0,0,0,0.7)"
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `offset_x` | number | `0` | Horizontal offset from anchor point (positive = right). |
| `offset_y` | number | `0` | Vertical offset from anchor point (positive = down, toward feet). |
| `width` | number | 60% of sprite width | Ellipse width in pixels. |
| `height` | number | `6` | Ellipse height in pixels. |
| `opacity` | number | `0.6` | Shadow opacity (0–1). |
| `color` | string | `"rgba(0,0,0,0.5)"` | Shadow color as CSS color string. |
| `skew_x` | number | `0` | Skew in degrees for a directional shadow (positive = light from the left, negative = from the right). |

**Object shadows**: Add `shadow` alongside `sprite` on the object definition.

**Character shadows**: Set `shadow` on the top-level `character` config for global defaults. Override per-view by adding `shadow` to the view's `character` placement — the per-view shadow completely replaces the global one for that view. A sprite set's own `shadow` (or `false`) wins over both while that set is drawn: a prone swimmer's shadow under her body, not under her feet point ([A click box and shadow per movement mode](#a-click-box-and-shadow-per-movement-mode)). Offsets and sizes are in screen pixels at his depth (scaled by the floor's `depth_scale`, not by the set's `scale`).

### Character Sprite

An optional root-level `character` block defines the player sprite. Each view that should show the player gives a `character` placement (see [Views](#views)); views without one (close-ups) show no character.

```json
"character": {
  "sprite_sets": {
    "idle":        { "file": "sprites/character_idle.png",        "columns": 12, "rows": 2, "frame_rate": 2, "directions": ["right", "down"] },
    "walk":        { "file": "sprites/character_walk.png",        "columns": 8,  "rows": 3, "frame_rate": 6, "directions": ["right", "down", "up"] },
    "standup":     { "file": "sprites/character_standup.png",     "columns": 4,  "rows": 1, "frame_rate": 3, "directions": ["right"], "loop": false }
  },
  "frame_width": 300,
  "frame_height": 410,
  "scale": 0.35,
  "shadow": { "width": 60, "height": 12, "opacity": 0.85, "offset_y": 2 }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `sprite_sets` | object | yes | Named sheets. Each: `file`, `columns` (frames per row), `rows`, `frame_rate` (fps, `0` = static), `directions` (one row per direction, in order; default `["down","left","right","up"]`; a set with no `"left"` row draws left as its `"right"` row mirrored, wherever that row sits), `loop` (default `true`; `false` plays once and holds the last frame). | A set can also take its own `frame_width`, `frame_height` and `scale` (a sheet drawn at another size, like a spacesuit), `bob: {amount, period}` (a gentle float up and down, in pixels and seconds: drifting in orbit; every bob runs on one clock, so a tether's end and worn things stay on him, and two sets with the same `period` (floating and swimming) hand over without a jump), and `anchor: "top"`: the character's point is the top-centre of the frame (his hands on a rope he hangs from) instead of his feet, with no shadow; use it for hanging and climbing poses on a `traverse`. `anchors`: named points on the body per frame, `{"head": [[[x, y], …one per column], …one list per row]}` in frame pixels, that a worn item's `wearable.anchor` follows (see Wearables below) and a placement tether's `anchor` clips onto (the line from a diver's helmet: `"hose"`); a sheet's sidecar can carry them (`advkit.sprites.save_sheet(..., anchors={"hose": pts})`, read back by `advkit.adventure.sheet()`); `tools/advkit/anchors.py` → `head_points()` finds the head in every frame of a sheet. A `hands` point per frame on a pose set lets the validator check that its hands land on the thing it works, where it is played (opt-in `metadata.lint.pose_hands`: `{"<set>": {"target": [x, y], "within": <screen px, default 4>, "point"?, "at"?, "facing"?}}`; `at`/`facing` default to the `walk_to` of every object whose interactions play the set; `pose hands`, `tools/lint/pose-hands.mjs`; Halfmoon Ledge's crank and rail). `walk_stride` (tools only, game units): the stride the walk set's art draws, the distance the planted foot travels per footstep (`advkit.walk.footfall`); the validator's walk-slide check warns when the footfall `walk_speed × (columns/2) / frame_rate` is more than 25% off it and names the `frame_rate` that fits (without it, the stride comes from `stride_px` in `sprites/hero.json` or the stand-in's `sprites/standin/hero.json`, × the set's scale). The check also warns on a walk set with an odd number of columns.
| `frame_width`, `frame_height` | number | yes | Frame size in pixels, shared by every set unless a set gives its own. |
| `sprite_sets.<name>.sizes` | array | no | The set drawn at other sizes, for a floor that makes him bigger or smaller (`depth_scale`, `walk_area.scale`): `[{ size, file?, frame_width?, frame_height?, scale? }]`. Needed for any size change in a pixel-art game. See [Size and perspective](#size-and-perspective). |
| `sprite_sets.<name>.hitbox` | object | no | His click box while this set is drawn, in this set's frame pixels: `{x, y, width, height}` for every row, or one per drawn row's direction, `{"right": {…}, "down": {…}}` (a row with no entry keeps the default). See [A click box and shadow per movement mode](#a-click-box-and-shadow-per-movement-mode). |
| `sprite_sets.<name>.shadow` | object \| `false` | no | His shadow while this set is drawn (the same fields as `shadow`), or `false` for none. Wins over the placement's and the character's shadow; a view's `character.set_shadows` wins over it. |
| `sprite_sets.<name>.tether_trail` | array | no | Where his tether runs on this set's side-on frames before it clips on: `[[dx, dy], …]` in 960x720 units from the clip point, dx toward his back (mirrored with the frame), dy down, nearest first; the line is drawn just behind him along them. With the tether's `rest` it comes down to the floor under the farthest point, unless its last fixed point (last `via`, or `from`) is itself behind him: then it runs straight from there to the trail. The clip is always `anchor`; front and back frames ignore it. The trail keeps only the points short of the line's next fixed point (no further than half the way there and 24 units short of it): a far point past it would make the line run out past him and double back (a U or hairpin); when points are dropped the line turns down under the last one kept, and with none left one short point stays. When the trail leads away from a fixed point that lies on his front side, the line swings out round a 40-unit bend instead of folding back on itself; an L at the floor corner (along the floor, then up) is rounded with a 25-unit turn and leaves the corner along the rise, never sagging under the floor line first. The Marguerite's prone float, swim and reach sets lay the hose back off the helmet and down past her boots, `[[32, 4], [130, 66]]` (polish round 5: drawn in front of her, `tether_front`, it rose ruler-straight from the crown of her helmet across her body; round 6: `[[40, -6], [150, 20]]` lifted it over her and overshot into hairpins). A floor corner is rounded (`roundTurn` in `engine/tetherPath.ts`), never a V. |
| `sprite_sets.<name>.tether_front` | boolean | no | While this set is drawn, his placement tether is drawn in front of him and always clips on at its `anchor` point (never `front_anchor`): a prone swimmer seen from the side, whose hose leaves the back of the helmet toward us. Default: the line is drawn just behind him. |
| `scale` | number | no | Render scale. On screen the sprite is `frame_width × scale` wide. |
| `shadow` | object | no | Default shadow (see [Sprite Shadows](#sprite-shadows)). |

**Placement** (`view.character`): `x`, `y` (the sprite's **bottom-center**, i.e. the feet, in 960x720 space), `sprite_set`, optional `facing` (`"down"`, `"left"`, `"right"`, `"up"`), `frame` (show one fixed frame), `flip_h`, `shadow`, `set_shadows` (this view's own shadow per sprite set name, `{"float": false}` or a shadow object: wins over the set's `shadow`; the Marguerite's float and swim shadows, offset down to the seabed, hung on the walls indoors, so every interior gives its afloat sets `false`), `scale` (draw him bigger or smaller in this view, e.g. close to the camera in a close-up; multiplies the set's scale). If a sheet has no `left` row, `facing: "left"` mirrors the `right` row.

#### A click box and shadow per movement mode

A click on a thing counts as on him (a view's `fallbacks.self` line, "Ida Varga, twenty-three…") only on his drawn pixels (see `view.fallbacks`); a click on no thing, and his figure until his sheet has been read, use his body box: without a `hitbox`, the middle 64% of his frame's width from his feet to 95% of its height, and his shadow sits on his feet point: right for a standing figure. A set drawn another way in its frame (a prone swim in the top half of a wide frame, a crouch, a crawl) declares where the body really is, so that box takes the self-clicks and a click beside the body reaches the thing behind him:

```json
"swim": { "file": "sprites/ida_swim.png", "frame_width": 162, "frame_height": 98, "columns": 6, "rows": 1, "directions": ["right"],
  "hitbox": { "x": 2, "y": 3, "width": 106, "height": 49 },
  "shadow": { "width": 150, "height": 10, "offset_x": -52, "offset_y": -86, "opacity": 0.35 } }
```

- `hitbox` is in the set's own frame pixels, top-left plus size, placed the way the frame is drawn (bottom-centre on his feet; top-centre for `anchor: "top"`) and scaled with him (set scale, placement scale, depth, `sizes`). It is mirrored with the frame (facing left drawn from the right row, `flip_h`). One box serves every row; a per-direction map (`{"right": {…}, "down": {…}}`) is keyed by the row actually drawn (a facing the set doesn't draw shows its first row and takes that row's box).
- The same box is used by everything that asks where his body is: the self-click, a clickable hero (placement `object_id`: only the box takes the click, and only where no thing of the room is behind him: see below), the speaker portrait that keeps off him, and the validator's stand-spot check. The box follows the set at once: `set_character`, a walk's `walk` set, a pose's set.
- `shadow` on the set wins over the placement's and the character's shadow, since it describes the pose; `false` draws none (open water with no seabed under her). Its offsets are screen pixels from his feet point (frame pixels × the set's `scale`; the example's body is centred 26 frame pixels left of the frame's middle and ends 46 above its bottom, so −52 and −86 tuck a faint shadow just under it). Its `offset_x` is mirrored with the frame, so a shadow under a body drawn off-centre stays under it.
- Under `?dev` with Debug on, the box is outlined green on him.
- Unset: exactly the old figure and shadow, so nothing changes for a set that doesn't declare them.

**A click on the hero reaches what is behind him.** When the placement names an object (`object_id`, so he answers Look, Talk and items himself) and he stands in front of a thing of the room (a hotspot, a sprite, a hit pad), a click on him there goes to that thing, and the hover name shows the thing's name: he is what the player clicks only where nothing else is under the cursor (a playtester, Dec 27 2026: at the Falls Nell stood in front of the fruit and had to be walked aside first). One exception: with an item in hand that his object answers itself (a `use_item` interaction for that item: the water she drinks, the clamp on her own hose), the click is his. Presentation only (`client/src/heroClick.ts`, GameView's `thingBehindHero`); co-op sends the click as the thing's.

**Changing it at runtime**: the `set_character` effect overrides any of `x`, `y`, `facing`, `sprite_set`, `frame`, `flip_h` for the rest of the session (a `rope` set for a climb over a gap, say).

**Intro stand-up convention**: if a set is named exactly `standup`, the player plays it once during the opening fade-in, then the engine switches to the set named `idle`. An adventure that wants this needs both names.

**Walking fields** (only used in views with a `walk_area`, see below): `walk_speed` on the `character` block (pixels per second in 960x720 space, default 150), and `walk` on any sprite set: the set to use while walking when this one is current (default: a set named `walk`; without one he glides in his idle pose).

**Lip movement**: his mouth moves only for lines he says out loud: a `message` (or cutscene line) whose `spoken` is true, which by default means its text holds a quotation mark (`“That's not noise, Relay.”`); his unspoken thoughts and `"radio"`-style lines never move it. Two ways to show it. `mouth` on any sprite (a character sprite set, an object's `sprite`, a cutscene sprite) needs no extra art: `{"points": [[x, y], …], "width": 24, "open": 12}` gives the middle of the closed mouth on each column of the sheet in frame pixels, and a small dark oval opens there with his voice (the Marguerite's Ida through her open faceplate and Blackmarsh's Gus draw theirs by code instead: `advkit.sprites.drawn_mouth_overlay`). `talk` on a sprite set names the set to show while he speaks. Its columns go from the mouth closed (column 0) to wide open (the last column), one row per direction like the set it belongs to, and the player picks a column every frame from how loud the voice is, so the mouth opens on syllables and closes in the pauses. Walking, scripted poses (`set_character` with a `frame`) and sets without `talk` stay as they are. For example `"idle": { …, "talk": "talk" }` with `sprites/character_talk.png` (4 columns × 2 rows).

An object sprite can fade in when it appears (`show_object`) instead of popping: `"fade_in": 1.2` (seconds) on its `sprite`. Use it for state changes painted as sprites: a door easing open, a lid lifting (Tilly's `door_open` and `chest_open`). It fades only when the object appears while the player is in the room; entering a room where it is already showing (back from a close-up, say) shows it at once. On a sprite a `play_pose` shows in the hero's place, `fade_in` is also how long the hero takes to fade out before it, and the last step's `fade_out` how long he takes to fade back after it has gone: one figure at a time, never a cross-dissolve with two of him on screen (Tilly up onto the toy chest to reach the shelf and back down; the independent panel's round 7 saw her on the floor and, as a ghost, on the lid at once). A `play_pose`'s `also` objects that have `fade_in` wait for the hero to fade out too and fade in with the pose's figure (and fade out with it, by their own `fade_out`), so a painting with the thing the pose replaces taken out never blinks it away before the pose's own copy is there: Tilly's ride, a sprite of the whole horse with her on it, comes in over `pepper_gone` (the floor without the painted Pepper) as one. Between two steps the same: the step leaving fades out (a one-shot, `loop: false`, on its last frame), then the next fades in. Presentation only, a cut under reduced motion. Its pair, `"fade_out": 1.0`, fades the sprite out when the object is hidden (`hide_object`) while the player is in the room, instead of popping out; it takes no clicks while it fades.

A sprite object that shows the player (sitting, riding, any pose that takes their place) can talk too: give its `sprite` a `talk` sheet, `{"file": "sprites/tilly_sit_talk.png", "rows": 4}`, with the same columns and frame size as the sprite, one row per mouth shape from closed to wide open. While a spoken line plays, the sprite keeps its current column and shows the row that matches how loud the voice is (Tilly and the Attic Door's armchair; `build_sprites.py` blends her mouths onto every sitting frame).

**Talking overlays** (`talk_overlay`, on a character sprite set or an object's `sprite`): the same lip movement for a fraction of the file size. Instead of the whole sheet again per mouth shape, a small sheet of mouth patches is drawn over the sprite's current frame while the voice plays; the sprite keeps animating underneath, and silent, nothing is drawn (the base frame already has the closed mouth). It wins over `talk` and `mouth` on the same sprite; a full `talk` sheet still works where there is no overlay.

| Field | Type | Required | Description |
|---|---|---|---|
| `file` | string | yes | The overlay sheet: one row per mouth shape, closed (row 0) to wide open. |
| `frame_width`, `frame_height` | number | yes | One patch's size, in the sprite's frame pixels. |
| `shapes` | number | yes | Rows of the sheet. The voice's openness (0 to 1) picks row `round(openness × (shapes − 1))`, the same as `talk` sheets. |
| `anchor` | `[[x, y], …]` | yes | Top-left of the patch inside the base frame: one for every frame, one per column of the sprite, or one per frame (columns × rows, row-major, for a character set with direction rows). |
| `columns` | number | no | Columns of the sheet: 1 (one patch for every frame, the default), the sprite's columns (the face turns or rocks), or columns × rows. |
| `directions` | list | no | Character sets only: the facings it is drawn for. Default every facing but `"up"`; `"left"` follows `"right"` when the set mirrors. |

It follows the sprite's flip, scale and filter, and the same `lip_sync` rules. `tools/advkit/sprites.py` → `talk_overlay()` cuts one from a full talk sheet (ART_GUIDE → "Talking: draw only the mouth"); the validator checks the file, its size against `shapes` × `columns` patches, the number of anchors and that each patch fits in the frame.

```json
"sprite": { "file": "sprites/tilly_sit.png", "frame_width": 366, "frame_height": 592, "columns": 11, "rows": 1, "frame_rate": 2, "scale": 0.215,
  "talk_overlay": { "file": "sprites/tilly_sit_mouth.png", "frame_width": 89, "frame_height": 51, "shapes": 4, "columns": 11,
    "anchor": [[132, 111], [132, 111], [132, 111], [131, 111], [128, 111], [131, 111], [128, 111], [132, 111], [132, 111], [131, 110], [131, 110]] } }
```

`lip_sync`: `"spoken"` (default: the mouth moves only for lines said out loud, a message's `spoken` or a quotation mark in its text) or `"always"` (every voiced line moves it, thoughts and the intro voice too: for a hero who narrates out loud, like Tilly; the house standard since Dec 21 2026, with `talk_facing: "camera"`). A voice no line names, other than `setting.sounds.intro_voice` (a death card's or end card's `voice`, a patrol's `warn_voice`), never moves it. Either way **only his own lines move it**: a line with a `speaker`, or else a `portrait`, that isn't the character's `name` (`"character": {"name": "Gus", …}`) is someone else's, and his mouth stays still while it plays (so give every other person's line its `speaker` or portrait, and give the hero a `name` if his own lines carry a `speaker`). A message's `lip_sync: true/false` overrides the rule for that line: `false` for a clip where he narrates and someone else speaks in the same take. Radio and telepathic lines never move it. `talk_facing`: which way he turns to say his own line when he stands with his back to us (facing up, after walking to a thing): `"side"` (toward the middle of the room), `"camera"` (down), or `"as_is"` (default). `"camera"` also turns him to the camera from a side his talking art doesn't cover (a `talk` set, `talk_overlay` or `mouth` drawn facing down only), so his mouth moves on every line of his; give the talk art a side row and he keeps his side. A pose, hiding, or a `set_character` facing in the same click win (a line said while one of his own sets plays on him, a `play_pose` `sprite_set` step, never turns him: he keeps the pose's facing and the deed plays on him with the voice over it). With `"camera"`, once that pose has played to its end (not cut short by a click) he turns to us for the rest of the line he said over it, as the line would have turned him with no pose. A line said as he walks in through a door (`character.walk_in`, an arrival's `on_enter` line) turns the walk's end instead: he arrives facing the way the line turned him, not side-on with his mouth still for the rest of it. A catch-all is his own line too: a click answered by `setting.fallbacks`, a view's `fallbacks`, an item's own `fallback` or the engine's default line, or a Look answered by the object's `description`, turns him just as a message effect's line does (an object's own `fallbacks` don't: that may be the person answering in his own voice). Someone else's pose (a `play_pose` with `hide_player: false`: the snake lifting its head, the old man's nod) never holds him: he turns to us while it plays; the validator's stand-spot check stops warning about his back. The mouth itself comes from a sprite set's `mouth` points (no art needed), a `talk_overlay` (mouth patches) or a `talk` set. `walk_motion`: `"paced"` (default) moves him continuously, slowing as each foot plants and speeding up mid-stride, with the walk frame, the movement and the footsteps on one clock, so it reads as steps without ever jumping; `walk_pulse` (0–0.95, default 0.6) sets how much the speed swells and dips (0 = constant). `"stepped"` is classic Sierra: the position jumps one stride each time the walk frame changes. `"smooth"` moves at constant speed with frames and footsteps on their own timers. `footsteps`: `{ "sounds": ["audio/steps/step_1.mp3", ...], "volume": 0.45, "interval": 0.33 }` plays a step (random, never the same twice in a row, slight pitch variation) on each half of the walk cycle (`paced`, `stepped`) or every `interval` seconds (`smooth`); a view's `walk_area.footsteps` overrides it for that room (another sound set, or `false` for silence). The sounds are the adventure's own files; recorded steps for fifteen surfaces (grass, packed dirt, gravel, cobbles, stone flags, wooden boards, creaky boards, carpet, tile, sand, snow, mud, dry leaves, shallow water, metal grating) come with the engine in `tools/sounds/footsteps/`, and `advkit.footsteps.use_surface(adventure_dir, surface)` copies one into the adventure and returns this block. `draw_order`: see Draw order below. `size_change`: `{ "seconds": 0.4 }` eases a size that jumps where he stands through his drawn sizes ([Size and perspective](#size-and-perspective)).

**Wearables** (something he puts on: a helmet, a hat, a backpack): give the item a `wearable` and equip it (`equip_item`, or `auto_equip` on `add_item`); it is drawn over his current frame with no extra sheets. `{slot, sprite_file, frame_width, frame_height, scale?, auto_equip?}` plus either a fixed `offset_x`/`offset_y` (from the frame's top-left, in frame pixels) or `anchor` (a point name from the sprite set's `anchors`, e.g. `"head"`) with `pivot` ([x, y] in the overlay's own pixels, the spot that sits on the point; default its centre): then it follows the point frame by frame, so it bobs with the walk and the breath, and is mirrored with him. `back: {sprite_file, frame_width, frame_height, pivot?, scale?}` is the picture used while he faces up (away from the camera), and `side` (the same fields, plus `behind`) the one used side-on, drawn for facing right and mirrored for left (`side.behind: true` draws it under him instead of over him, so a thing on the far side of the body shows only where it pokes out past his figure, frame by frame: Follow the Water's scabbard on her far hip, its tip behind her seat and between her swinging arm and thigh, where an empty side picture had it vanish whenever she turned side-on, Dec 27 2026): a thing held in the hand reads differently from the front and from the side (Follow the Water's torch leans out from her side facing us and forward side-on, its grip on the fist with the shaft cut where her fingers close, so her own fist shows round it). A set with no such point (a hanging or crawling pose) draws no overlay, unless a fixed offset is given. A helmet, say: one picture, `{"slot": "head", "anchor": "head", "pivot": [42.3, 13.3], "back": {…}}`, on the idle, walk and talk sets' head points (the Marguerite's lamp rides her `chest` point the same way). Measure the points from the frames in the script that draws the sheet, every time it draws it: a redrawn sheet with old points puts the thing in the wrong place (the Marguerite's chest lamp, measured on the upright figure, sat on her faceplate on every prone swim frame). The validator's `wearable anchor` lint warns on a point off the figure, on one within 6 pixels of the set's `head` point (give the set a `head` point to turn this on; `metadata.lint.wearable_anchor` accepts an item worn on the head on purpose), on a point list whose shape isn't the sheet's (an empty row is fine: nothing is drawn on it, a chest lamp facing away), for a thing worn on the front (`slot` or `anchor` `"chest"`) on a point on a row facing up with no `back` picture or in the back half of the figure side-on (the Marguerite's lamp on her back), and, for a thing held in the hand (`slot` or `anchor` `"hand"`), on a frame facing us or away where more than a third of the held picture (away from its grip) lies over the figure: a torch drawn up the forearm instead of out from the fist. `sprite_sets: {"idle": "idle_torch", "walk": "walk_torch"}`: while it is worn the hero is drawn from these sets instead, a body that holds the thing (Follow the Water's torch, round 19: side-on her near forearm comes up level and forward with the torch out ahead in her fist, where the idle and walk arms hung at her side). Each carry set has the same columns and timing as the set it stands in for and its own `anchors` (the `hand` point on the raised fist), and is drawn only for the facings in its `directions` (left from right, mirrored): facing another way he is drawn from the set itself, so a carry sheet holds only the rows that change (Follow the Water's are the side row alone); presentation only, nothing reads it (`engine/wearables.ts` `carrySet`). A sprite set's `wear_facing` (`"down"`, `"right"` or `"up"`) is the facing a worn thing reads its rows as, whatever facing they are drawn for: a pose drawn three-quarter on to us in a side-on set takes the front picture on its own `anchors` point (Follow the Water's drink, eat, reach and hand-out poses give `"down"` and a `hip` point per frame, so the scabbard no longer blinks out for every gesture; polish round 8). A pose no facing's picture fits takes one of its own: the wearable's `poses` (`{"kneel": {sprite_file, frame_width, frame_height, pivot?, scale?}}`) and a sprite set's `wear_pose` naming it (`"kneel"`): that picture is drawn on the set's `anchors` point whatever the facing, drawn for facing right and mirrored for left; a wearable with no picture of that name falls back as usual (Follow the Water's scabbard at the back of her belt on the side-on kneel and half crouch, where the side-on picture is empty; polish round 9).

`walk_in` (default off): walk in through doors. When a `set_view` with `at` (an arrival spot, see below) puts him in a walking view, he appears at `at`, by the door he came through, and walks a few steps toward the middle of the floor (its area centroid) instead of popping in standing still. `true` walks 140 px, a number sets the distance in 960x720 px; it is multiplied by the floor's `depth_scale` at `at`, so a far door gives short steps and he grows as he comes toward the camera. Any click takes over the walk. A `set_view` can opt out with `"walk_in": false` (a ladder, a fall, a scripted entrance).

### Walkable Areas (click-to-walk)

Optional, per view. A view with a `walk_area` lets the player walk; a view without one works as before (the character stands still at his placement). Close-ups and other views with no `character` placement never walk. (The original design notes, [WALKABLE_AREAS.md](WALKABLE_AREAS.md), are historical; this section is the reference.)

```json
{
  "id": "act1_containment_corridor",
  "character": { "x": 330, "y": 563, "facing": "right", "sprite_set": "idle" },
  "walk_area": {
    "floor":   [[150, 520], [810, 520], [960, 700], [960, 720], [0, 720], [0, 700]],
    "blocked": [ [[440, 590], [580, 590], [580, 650], [440, 650]] ],
    "depth_scale": { "far_y": 520, "far": 0.8, "near_y": 720, "near": 1.15 }
  }
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `walk_area.floor` | `[x, y][]` | yes | The outline of the floor, in 960x720 space, points in order around the edge (either direction). At least 3 points; must not cross itself. Points on the outline count as floor. |
| `walk_area.blocked` | `[x, y][][]` | no | Areas inside the floor the character walks around (a table, a pit). Each is an outline like `floor`. |
| `walk_area.depth_scale` | object | no | `{ far_y, far, near_y, near }`: the character is drawn at `far` × his normal scale when his feet are at `far_y`, and `near` × at `near_y`, blended in between and held beyond. Or `{ far_at, far, near_at, near }` with two `[x, y]` points instead: depth runs along the line between them (his position is projected onto it), so "far" can be any direction. A spacewalk, say: `{ "far_at": [520, 380], "near_at": [80, 560], "far": 0.75, "near": 1.337 }`, smaller as he drifts toward the satellite (right and up), bigger toward the camera (down-left), normal size at his start. Walking speed and patrol sprites follow it too. Omit for constant size. |
| `walk_area.zones` | array | no | Regions of the floor that set a flag by where he stands: `[{ flag, value?, region: [[x, y], …] }]`. When he comes to rest (a walk's end, an arrival, a traverse, a `set_character` with `x`/`y`, the stand spot a Hand or a use walks him to) each zone flag becomes the `value` (default `"true"`) of the first of its zones holding his feet, else `"false"`. A walk that changes a zone flag is a move: the events run as he arrives, so an event on the flag is a danger where he stops (Follow the Water's crocodile bank). See [Size and perspective](#size-and-perspective). |
| `walk_area_variants` | array | no | Other floors for the same view, chosen by state: `[{ when, walk_area }]`; the first whose `when` matches replaces `walk_area`. Use it for a second place to stand that is reached a special way (a ledge across a pit, the top of a ladder): set a flag as you get there, and that flag's floor becomes the one he walks on. Block the room's exits while he's there (a Move interaction on the exit, `when` the flag, with a message). |

The view's `character.x`/`y` is where he appears on entering and must be on the floor.

**The floor must be painted floor, and only open floor.** The background is one flat image and the character is drawn over it, so the painting can never hide any part of him. If his feet are anywhere that something painted should be in front of him (behind a table, between a cabinet and the wall, inside a pit, up a curved duct wall), he looks like he is standing on that thing. So the outline covers only open floor where nothing painted overlaps his whole body (feet up to head, about 26 px either side of his feet in 960-wide space, and his sprite height above them):

1. Find each piece of furniture's **base**: where its nearest leg or edge meets the floor. His feet must never be behind that base while his body would overlap it sideways. Behind a table means he can't stand there at all; walk him around it.
2. Leave out everything that sits on the floor: pipes, crates, bodies, pods, the lip of a hatch. Floor-level things (grates, puddles, drain channels, the far rim of a hole) are fine to stand on or in front of.
3. Keep the edges about 14 px (on the 960x540 screen) inside the painted floor, more along walls. His feet are exactly on the point you click, and his body is about 37 px wide, so a floor that runs right up to a wall or an object puts his shoulder on it.
4. Doors and exits do not have to be on the floor: a click on an exit walks him to the nearest floor point, then the interaction runs. Don't stretch the floor up a back wall to reach a door.
5. Check it: in the visual editor's **Floor** tab the player stands under the mouse (red when off the floor) and **Save to adventure.json** writes the result; from the command line, `node tools/preview-hotspots.mjs adventure.json <view> --clean --ghosts` draws his real sprite at sample spots all over the floor. Every figure must look like it stands on the floor. If one seems to stand on, in or behind something, pull the outline in there and look again.

**Make floors from a mask, not by eye.** Every walking room has a floor mask, the painting with its open floor pure magenta (`backgrounds/floor_masks/<view>.png`, a working file never packed). The builder's agent makes it from the painting with `advkit.floors.floor_mask_from_painting` (a flood fill from seed points, on the pixel grid for pixel art, with `exclude` boxes for furniture and the floor behind it), or the owner paints one; `advkit.floors.walk_area_from_mask(mask, inset=...)` traces `floor` and `blocked` at least `inset` units inside it; and `node tools/preview-hotspots.mjs adventure.json <view> --check --mask <mask> --clean --ghosts` proves it (exit 1, listing every spot off the mask and every start spot, `walk_to` or `at` off the floor). Method: ART_GUIDE → Floor Masks; tools: `tools/advkit/README.md` → Floors; worked example: Blackmarsh's `scripts/build_floors.py`.


**What the player can do in a walking view**

| Action | Result |
|---|---|
| **Move** on the floor, or on any object that isn't an exit | Walk to the clicked spot (or the nearest reachable floor point if it's off the floor or blocked). Flavour-only Move text on such objects is not shown in walking views. |
| **Move** on an exit (an object with a Move interaction that can `set_view` or `game_over`, even behind a condition, e.g. a locked vent, or inside a `conditional_effect` or a `delay_then`, e.g. a door she walks through before the win screen) | Walk to it, then the interaction runs. |
| **Hand**, or use an inventory item, on an object | Walk to it and face it, then the interaction runs. |
| **Look** or **Talk** | He stops, turns toward it, and the interaction runs at once. With a [look range](#look-range), a Look on something too far away first walks him until he is within range. |
| Click while walking | The new click replaces the destination and any pending action. |
| Click on a thing during a scripted walk (a `traverse`) | His hands are full until the route ends: the last such click is held and played as the walk ends, with the verb and item it was made with, once the input is free (a `lock_input` line waits it out; another room, the end, a dialogue or puzzle, a walk of the player's own or 8 s let it go). Single player only: in co-op the host orders every click. A line the walk's `then` says about that very thing should be guarded on it not being done yet. |

The interaction runs when he arrives, with the game state at that moment; if the view changes first, it is dropped.

**Draw order.** By default sprite objects and the character are drawn in order of their bottom edge, so he can pass in front of or behind them. Two fields change that: `character.draw_order: "front"` always draws him on top of every sprite object, and an object's `"layer": "floor"` keeps it under him (rugs, floor grates, puddles) while `"layer": "front"` keeps it over him (a pillar in the foreground). Clicks pass through the character unless his placement's `object_id` names a real object.

**`walk_to` on an object** (optional): `{ "x": 525, "y": 640, "facing": "down" }` is where he stands to Hand, Use or Move it, and which way he faces on arrival. Without it he goes to the floor point nearest the object's bottom-center and faces the object. `"walk_to": false` means he interacts from wherever he stands.

#### Look range

Some things can't be made out from across the room: small print, a label, a code, a face behind glass, a tiny item. A **look range** makes a Look on such a thing walk the hero toward it until he is close enough, then the look runs, so "It's too small to read from here" never has to be written by hand with flags.

```json
"setting": { "look_range": 220 },
"objects": [
  { "id": "shipping_label", "look_range": 120, ... },
  { "id": "night_sky", "look_range": false, ... }
]
```

- **Where it comes from**: the object's `look_range`, else its view's, else `setting.look_range`. A number is a range; `false` means lookable from anywhere. **Off by default**: with none of the three set, every Look runs at once, as before.
- **Measured from his feet to the object's stand point**: its `walk_to`, or the floor point nearest its bottom-center (where Hand would take him). Both ends are on the floor, so it is a true floor distance: a label high on a wall is not "farther" than one on a crate, and walking toward the stand point always brings him into range. In game units (960x720).
- **Depth**: the distance is divided by the `depth_scale` factor (averaged over its two ends), so the range is at the hero's full size and a far part of a deep room isn't penalised: 100 units at the back of a room where he is drawn at 0.5 count as 200.
- **Where he stops**: at the first point along his path to the stand point where he is within range, facing the object; not all the way to `walk_to`. If the stand point can't be reached he walks as near as he can and looks from there (a look is never refused).
- **Exempt**: non-walking views and close-ups (no `walk_area`), exits (a Move that changes the view: they never require it), objects with `walk_to: false` (he never walks to them for any verb), and a hero in hiding (walking would bring him out; he looks from his hiding place).
- **Only Look**: Hand and items are unchanged (they already walk to `walk_to`); Talk has its own [talk range](#talk-range). A smart click (`setting.simple_verbs`) that means Look honours it.
- **A walk like any other**: a click on the way replaces it (the look is dropped), and if the view changes first it is dropped.

What to give a range: small detail objects (a label, a sign's small print, a keypad's code, a photo, a face behind glass, a tiny item on a shelf) get about 100–160; a whole room's default, if you set one, about 200–260 in a 960-wide room, with `look_range: false` on the big and far things (windows, the sky, a whole machine, a mural, a far door). The validator's look-range lint (tools/lint/look-range.mjs) warns on a small detail with no range once an adventure opts in, and on a big thing that inherits one.

#### Talk range

People are talked to face to face: without a range a Talk runs from wherever the hero stands, so he chats with a man across the hall. A **talk range** makes a Talk walk him up to the person first, then the talk runs.

```json
"objects": [
  { "id": "tank", "talk_range": 60, ... },
  { "id": "voice_in_the_vent", "talk_range": false, ... }
]
```

It works exactly like the look range: the object's `talk_range`, else its view's, else `setting.talk_range` (off by default); measured from his feet to the object's stand point (its `walk_to`, or the floor nearest it), at the hero's full size; he stops at the first point on the way where he is in range, facing the person; exits, `walk_to: false` and non-walking views are exempt; a hero in hiding (in the bunk, at the bowl) talks from there when the person is in range, and otherwise gets up first (the hiding pose's `exit_steps`, then the walk), unless the talk is `in_place` (answered where he lies); a Look from hiding is always said where he lies; a click on the way replaces it. Give people about 60 (right up to them) to 120 (a few steps off); Blackmarsh gives every person 60.

**`at` on `set_view`** (optional): `{ "type": "set_view", "view": "act1_containment_corridor", "at": { "x": 120, "y": 640, "facing": "right" } }` places him in the new view (for example by the door he came through). Without it he appears at the view's `character` placement. Re-entering a room never remembers where he last stood.

Validation: `tools/validate-adventure.mjs` checks outlines (3+ points, no self-crossing, inside 960x720, blocked areas strictly inside the floor, not touching its outline), that start spots, `walk_to` points and `at` points are on the floor, that `walk` sprite sets exist, and warns when an object's stand point can't be reached from the start spot.

### Getting into and out of a hiding pose

A hiding pose (`start_hiding` with an `object`: lying in a bunk, crouched behind crates) is data both ways: `steps` on the `start_hiding` effect says how he gets into it, `exit_steps` on the pose object how he gets out.

#### The way in: `start_hiding.steps` and `then`

Without steps he pops from standing straight into the pose. With them he passes through each one first:

```json
{ "type": "start_hiding", "object": "gus_lie_back", "at": { "x": 300, "y": 610, "facing": "down" },
  "steps": [
    { "object": "gus_sit_edge",   "seconds": 0.6, "sound": "bunk_creak" },
    { "object": "gus_bunk_swing", "seconds": 0.4 } ],
  "then": [ { "type": "set_flag", "flag": "eyes_shut", "value": "true" } ] }
```

- **`steps`**: the same shape as `play_pose` steps, `[{object, seconds, sound?}, ...]`: hidden `pass_through` sprite objects in the same room, each shown in his place for its `seconds` (its `sound`, a `setting.sounds` key or a file, plays as it shows), then the pose `object` (with no `object`, he is out of sight once the steps end).
- **At once**: the hiding (`is_hiding`, patrols pass him by) and `at` start the moment the effect runs, as without steps. While a step shows it is the pose he hides in (`is_hiding` with `object` names it), so it is a hiding pose in its own right: a click to walk gets him up from it with its own `exit_steps` (sitting on the edge: just stand), never from the pose he hasn't reached yet.
- **`then`**: effects once he is in the pose: after the steps, or at once without them. Only while he is still in the hiding this effect began: a walk, a physical action, `stop_hiding`, a `play_pose`, a `show_object` of another of his poses or a newer `start_hiding` stops the steps and drops `then`. Lines in `then` wait for the line being said, like a `play_pose`'s. Use it for what comes "once he is lying" (eyes shut, the fade to sleep) instead of a `delay_then` timed to the steps' seconds and an `is_hiding` check inside it: change a step's length and `then` stays in step (the validator's delay-after-pose lint flags a `delay_then` exactly as long as the steps beside it).
- **Tools**: the soft-lock search applies `then` at once (as it does delays, `play_pose` and `traverse` `then`), and a Move whose `set_view`/`game_over` is in `then` still counts as an exit (sleeping through to the yard). The validator checks step objects (unknown: error; no sprite: warning), `seconds` above 0 and sounds; pose-fit checks the steps with the pose, the first at the `walk_to`, the pose at `at`.
- Pick the way in on the effect, not the pose: he always gets in from standing, while different scripts (lie down, sit up to read, fall asleep) may end in the same pose. The way out is on the pose because a walk click, not an effect, ends it.

#### The way out: `exit_steps`

A hiding pose ends the moment the player clicks to walk. Without more, he pops straight from the pose into a stride. `exit_steps` on the pose object says how he gets out of it:

```json
{ "id": "gus_lie_back", "initially_visible": false, "sprite": { "file": "sprites/gus_lie_back.png", "pass_through": true, ... },
  "exit_steps": [
    { "object": "gus_bunk_elbow", "seconds": 0.5, "sound": "bunk_creak" },
    { "object": "gus_sit_edge",   "seconds": 0.6 },
    { "object": "gus_bunk_rise",  "seconds": 0.3, "sound": "bunk_rise" } ] }
```

- **When**: a click that walks him (on the floor, or on a thing he walks to) while he hides in that pose. Each step's sprite object is shown in his place for its `seconds` (`sound`, a `setting.sounds` key or a file, plays as it shows), then he walks from `start_hiding`'s `at` to the click. Look and Talk don't walk him, so they don't get him up.
- **Clicks on the way are kept**: a click during the steps changes where he walks (and what he does there); it never drops the walk or restarts the steps. Skipping talk doesn't touch them.
- **Presentation only, like `traverse`**: in the engine the hiding ends at once, exactly as without `exit_steps` (`is_hiding` is false, the pose is put away, patrols no longer pass him by), so undo, saves and the soft-lock search see nothing new. The steps are drawn by the player alone.
- **Skipped** under reduced motion (he walks off at once), mid-walk, and for a step whose object is missing from the room or has no sprite (the validator warns). Something else taking over (a new hiding, a room change, a restart or undo, the end) stops them and drops the walk.
- **Each pose its own way out**: a scripted get-up that shows its in-between poses as hiding poses (`start_hiding` on each in turn), and a way in (`start_hiding.steps`), give each of them the rest of the way, so a click mid-way goes on from where he is. Blackmarsh's bunk poses get theirs from one declared list, `BED_UP` in `scripts/build_adventure.py`.
- The steps are pose sprites like `play_pose` steps: hidden `pass_through` sprite objects in the same room, drawn at the hero's size where he is.

### Poses seen before play faster

The first time a player watches a pose (a kneel, a climb, getting into the bunk, a fall) it plays at full length. Once he has watched it to its end, the same pose in the same room plays **faster**: its steps and `at_frame` cues take half their time and its sprites animate twice as fast, so a deed he repeats, or a death he walks into again after an Undo, doesn't make him sit through the same animation.

- **Presentation only.** Every step's `sound` and `effects`, every `at_frame` deed and the pose's `then` still land, in the same order; only the time between them shrinks. The state at the end is the state the full pose leaves.
- `setting.pose_replay_speed` sets the factor for the adventure (default 2, at most 4; `1` turns it off). `replay_speed` on one `play_pose` or `start_hiding` sets it for that pose: `1` for a climax worth watching every time.
- **A line being said is never cut short**: a faster pose whose steps are over while a line is still being said waits for the line (or for the player to skip it), and never longer than the pose's full length. A death card arrives no sooner than the line that goes with it.
- **Never faster when something is timed against it**: a `delay_then`, `sequence`, `traverse` or `move_object` in the same effect list, a pose inside a `sequence` beat, or timed work already under way. A pose staged against marks in a recorded line keeps its timing.
- **Never in a shared game** (every screen plays the host's timing), and the first showing after the game is opened is always full: which poses have been watched is kept in memory only, never in a save or the state.
- A pose cut short (he walked off, the room changed) doesn't count as watched.

### A pose on the hero where he stands

A `play_pose` step with `sprite_set` instead of `object` plays one of the hero's own sprite sets (`character.sprite_sets`) **on him, wherever he stands**: no pose object at a fixed spot, so it works anywhere on the floor. Use it for whatever can happen to him at any spot: a stumble and a fall at a cliff edge, a collapse from thirst, a shiver, being swept off his feet, a death.

```json
{ "type": "play_pose", "facing": "right",
  "steps": [
    { "sprite_set": "stumble", "seconds": 0.5, "sound": "gasp" },
    { "sprite_set": "collapse", "seconds": 1.2, "at_frame": 3,
      "effects": [ { "type": "play_sound", "sound": "thud" } ] } ],
  "then": [ { "type": "game_over", "result": "lose", "title": "Gone Down", "reason": "The heat wins. I never see the river." } ] }
```

One step can be written short: `{ "type": "play_pose", "sprite_set": "shiver", "seconds": 1.5 }`.

It is also how a deed the hero says she does is shown: the Marguerite's "I tap the only answer" plays her `hammer_tap` set with the tap's sound on the step, instead of the sound alone. The validator's opt-in `told deed` lint (`metadata.lint.told_deed`: `true`, or `{"<object or event id>": "why"}` to accept one the world shows instead) warns on a first-person deed line ("I tap", "I lever", "I wind", "I fold", "I crack", "I untie", "I run the knife round") beside a sound with no pose, animation or walk; an animation counts only on a sprite drawn at least 30 units tall or wide (a lid or a latch moving is no pair of hands). The same opt-in also warns on a reach said out of reach (`reach out of range`): a hero line where the hand goes to a thing ("I reach for", "I snatch", "I grab") in a Hand or item use, from a stand spot (`walk_to`) more than 80 units from the thing's box, with no pose on the hero on that way through (a pose only in the branch not taken doesn't count). Put the stand spot where the grab set's hand lands (`advkit.anchors.reach_spot`) and play the reach. A room's furniture can be listed once in `metadata.lint.solid` (`{"<view>": [[x, y, w, h], ...]}`): the `path through solid` lint warns on a floor that holds a solid box's centre and on a scripted walk (`traverse` with the walk set) that crosses one. With no list at all, the opt-in `walk through a sprite` lint (`metadata.lint.walk_through: true`, `tools/lint/walk-through.mjs`) warns on a scripted walk drawn with the walk set whose feet pass through or stop on the foot of a sprite standing in the room (a walk to a death too: route it round in front of the thing's feet, or stop short).

- **Drawn as he is**: at his feet, in his facing's row (a set with only `["right"]` is mirrored for left), at the floor's `depth_scale` and the set's own `sizes` (crisp size steps in a pixel-art game), with his shadow and the room's `sprite_filter`. The set's sheet decides how it plays: `frame_rate`, and `loop: false` to play once and hold the last frame (a fall; a looping set loops for `seconds`: shivering). Draw each frame with his feet at the bottom centre where he stood (a body lying down spreads both ways from it), on the set's own `frame_width`/`frame_height`.
- **`facing`** on the effect: he turns this way as it starts (a fall off the edge he faces). Without it he keeps the way he faces.
- **Then he is himself again**: after the last step he is back in his own look where he stands, and `then` runs (its lines wait for the line being said, as for any pose).
- **A death stays down**: if the game is over when the last step ends, or `then` ends it (a `game_over` in the same room), he stays on that set's last frame under the death card. Undo and Restart bring him back up (the held frame is part of the saved state, a pose still playing is not).
- **Cut short** like any pose: a walk, a physical action (Hand, Move, an item), a hiding or a room change puts him back in his own look; the remaining steps are skipped, every step's `effects` and `then` still run. Hold the input (`lock_input` on the line said with it) when the moment must play out.
- **Mixed with object steps**: a step with `object` is still a pose object shown in his place (he is hidden); the next `sprite_set` step puts it away and draws him again.
- **While he hides** (`start_hiding`) he isn't drawn, so a set step isn't seen: play it after `stop_hiding`.
- **Co-op and tools**: the steps are timed work like every pose (the host's beats order them; every screen draws the same frames). The soft-lock search runs the pose and its `then` at once. The validator errors on a step with both `object` and `sprite_set`, a step with neither, and a set that isn't in `character.sprite_sets`.
- **Instead of** `set_character` `sprite_set` + a `delay_then` back to `idle` (which a walk in between leaves him stuck in, and which no death card holds).

### Coming and going (object.enter and object.leave)

A living thing that walks in as the player arrives, or runs off when she reaches for it, without a flag, a hidden twin or an `on_enter` to put it back (round 15, Follow the Water: each creature used to be five effects and a runner object). Both are **presentation only**: the engine draws the run like a `move_object` run, and nothing about it is game state. The object is where it always is (its `position`), shown or hidden as it always is; a leave only stops drawing it, and stops it taking clicks, for the rest of the player's visit.

```json
{ "id": "ruin_coati", "position": {"x": 520, "y": 482}, "sprite": { "file": "sprites/coati.png", "...": "..." },
  "enter": { "path": [[1010, 476]], "seconds": 4.0, "facing": "left", "sprite": { "file": "sprites/coati_walk.png", "...": "..." } },
  "leave": { "path": [[500, 400], [490, 250], [510, 150]], "seconds": 2.4, "facing": "left",
             "sprite": { "file": "sprites/coati_walk.png", "...": "..." } },
  "interactions": [ { "verb": "hand", "in_place": true, "then": [ { "type": "message", "text": "They trot off up the stair, offended." } ] } ] }
```

| Field | Type | Description |
|-------|------|-------------|
| `path` | `[[x, y], ...]` | Feet points (960x720, bottom-centre like the sprite's `position`). An enter's points come **before** its spot (it ends at `position`); a leave's come **after** it (it starts at `position`). An enter's first point and a leave's last may lie past the frame's edge (it comes in from, or runs off, screen; the validator allows 160 x 120 units past the edge and warns farther, the engine pulls any point in to 480 x 360 past it). At most 32 points. |
| `seconds` | number | How long the run takes (above 0; at most 30). Or `speed`: units a second (default `character.walk_speed`). |
| `facing` | `"left"` \| `"right"` | Mirrors the sprite for the run (`"left"` = mirrored). Default: the sprite's own `flip`. |
| `sprite` | object | Another sheet drawn on the way (its walking, running or flying frames); default the object's own `sprite`. |
| `when` | Condition[] | Enter only: it walks in only while these hold (else it is simply there). |
| `verbs` | string[] | Leave only: the verbs that send it off, of `look`, `hand`, `talk`, `move`, `use_item` (default `["hand"]`; `take` counts as Hand). It goes off after the interaction's own effects run, and only if an interaction answered (a fallback line doesn't send it). |
| `fade_out` | number | Leave only: seconds it fades over at the end of its run (a bird gone into the haze). |
| `with` | string[] | Leave only: other objects in the same room that go off with it (a pair or a herd), each along its own `leave` path and back together next visit; one without a `leave` (or a sprite) stays put. At most 8 ids; the validator errors on an unknown id and warns on itself, one in another room or one with nothing to run. |

- **When**: an enter runs each time the player comes into its room, if the object is shown then (and `when` holds); a leave runs once a visit, and the object is back in its place the next time she comes in. A restore into another room ends the visit; an Undo in the same room keeps it gone.
- **No state, so no soft-lock cost**: a game's save, its co-op fingerprint and the soft-lock search never see a leave. The search therefore sees the thing there on every visit, which is why the click that sends it off should be words and sound only; the validator warns when that click also sets a flag, gives an item or changes a state (use `move_object` with a flag for a creature whose going matters). It also checks the path is numbers on the canvas, the times, the facing, the verbs and the run's sheet.
- **Co-op**: each screen draws its own runs as timed work (like `move_object`); the shared state is untouched, so nothing can drift.
- **Builders**: `advkit.adventure.creature(..., stateless=True, enter=...)` writes both from a creature's `flee` and `enter`; `group=[ids]` writes `leave.with` (the others in the group, so a Hand on one coati sends both off under "They trot off").
- **Not for**: a thing whose going is part of the puzzle (the cat that must be gone before the vent opens): use `move_object` with `hide_at_end` and a flag a condition reads.

### Object States

Objects track their current state as a string. States are implicit — they exist by being referenced in conditions and effects. Common state patterns:

- Door: `"locked"` → `"unlocked"` → `"open"`
- Container: `"closed"` → `"open"` → `"empty"`
- Switch: `"off"` → `"on"`
- Destructible: `"intact"` → `"broken"`
- Searchable: `"default"` → `"searched"`

States can be anything the adventure needs. The engine doesn't interpret state names — it just stores and compares strings.

---

## Interaction Verbs

Every interaction on an object (or item examination) has this structure:

```json
{
  "verb": "hand",
  "item": null,
  "when": [ ...conditions... ],
  "then": [ ...effects... ],
  "noise": 15,
  "fail_message": "That doesn't work."
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `verb` | string | yes | One of: `"look"`, `"move"`, `"hand"`, `"talk"`, `"use_item"` (`"take"` is still accepted as a legacy fallback for `hand`). |
| `item` | string | only for `use_item` | The inventory item ID being used. |
| `when` | condition[] | no | Conditions that must ALL be true. Empty = always matches. |
| `then` | effect[] | yes, unless `response` | Effects to apply when this interaction fires. |
| `response` | string | no | Shorthand: with no (or an empty) `then`, this text is shown as the message. |
| `noise` | number | no | Noise generated by this interaction. Default 0. |
| `in_place` | boolean | no | Done where he is: the interaction neither walks him to the thing nor moves him; it is answered where he stands (a letterbox he can only reach because he stands close to the camera, `walk_area.zones`). While he hides (`is_hiding`: lying in a bunk), this interaction neither walks him to the thing nor gets him out of his pose; he stays in it while its effects run (put it first, with `is_hiding` in its `when`). A choice that should get him up does so with its own effects. Blackmarsh: at night, a Hand on the blanket he lies under asks the bunk's question with him still lying there. With a `traverse` `from_here` as its first effect it walks him to another spot first, for a thing that answers as the thing it lies on or under does: Follow the Water's survival tin takes the machete lying across it (walked to the machete's spot, its own kneel and line) and the lane's strip at the frame's foot is cut like the fallen tops above it, so each pose plays where it was drawn (the `pose-fit` lint holds such a pose to the walk's end). |
| `fail_message` | string | no | Reserved; not read by the engine yet. Write a specific fallback interaction instead. |

### Verb Descriptions

Verbs are for things. A click on open floor walks him there under every verb (`setting.floor_click`, default `"walk"`), so a player never has to switch to Move just to cross the room; Move is for exits, and for walking to a spot that isn't floor (the click is snapped onto it).

**On a touch screen, ways out are easy to tap.** A finger has no hover to show a way out, and the default verb is Look, so on a tablet or phone a *plain way out* (open now: the first Move whose `when` holds leads out; no Move of it can end the game; not a sprite, not `hover`/`reveal: false`, and a `nav_` box, a box within 80 units of the left, right or bottom edge, or a thing with no `use_item` answers) gets a bigger tap area (it reaches to the edge it lies near and grows 60 units along it, is at least 96 units square, and is cut back wherever it would overlap another clickable thing), a faint gold chevron at its edge (pointing the object's own `exit_arrow` when set, else toward the edge it lies on), and a tap on it leaves under Look or Talk too (Look unless the Look it would run does more than speak, such as setting a flag; Talk unless it answers Talk itself). A shut way out (its Move only says why not) keeps its own box and verb. Nothing changes with a mouse. Builders: keep ways out near the edges of the picture, and put anything a player must learn from a way out's Look in an effect (a flag, a close-up), not only in words (`client/src/touchExits.ts`).

**`look`** — Examine visually. The player's eyes. Safe, quiet, informational.
- "You see a heavy wooden chest with a brass lock."
- "The painting is crooked. There's a gap behind the frame."
- "Scratches on the wall. Tally marks — someone was counting days."

**`hand`** — Physical interaction with bare hands. Push, pull, open, close, flip, grab, squeeze, twist.
- "You push the bookshelf. It scrapes across the floor." (noise: 25)
- "You pry up the floorboard with your fingers." (noise: 20)
- "You flip the light switch." (noise: 2)

**`move`** — Walk somewhere: doorways, passages, exits. Navigation hotspots (`nav_*` objects) answer `move` with a `set_view` effect.
- "You squeeze through the gap in the wall."

**Move on a thing** (in a walking view; `moveOnThing` in `client/src/clickAction.ts`): a way out, or a Move that carries him along a route (a `traverse`), walks to it and runs its Move. A thing that is no way out but has its own `move` interaction whose `when` holds now walks him to its stand spot (`walk_to`, else the clicked spot) and then runs it, as Hand does: the oil butt's "Forty gallons of kerosene doesn't shift for anyone" (since Dec 27 2026; before, these lines were written and recorded but never played). Anything else (a rug, a floor grating, a thing with no Move of its own) only walks him to the clicked spot, silently: its `fallbacks.move` line is never said there. In a view with no floor every Move runs at once.

**`use_item`** — An item from the items panel used on a thing (`"item"` names the item). A try that only gets a line (a fallback, or an answer-only interaction whose `then` only says, plays or flashes something) keeps the item in hand for the next try; a use that does anything else (a flag, an item, a state, a room, a pose) puts it away (the engine's `itemUseActs`). A right-click, a click on empty floor or a click on the item again puts it away.

**`take`** *(legacy)* — Older adventures used a separate take verb. The player UI no longer offers it: picking things up is `hand`, and when no `hand` interaction matches, the engine retries the object's `take` interactions.
- "You grab the wire cutters and pocket them."

**`talk`** — Speak, read aloud, listen, whisper, shout. Rich even in single-player:
- Talk to door: "Hello?! Anyone there?" (noise: 30) → Killer responds through the door
- Talk to self (object: journal): "Dear God... he's been keeping records." (reads aloud, sets flag)
- Talk to vent: You press your ear to the vent. Footsteps below. (listen mode, noise: 0)
- Talk to window: "HELP! SOMEONE HELP ME!" (noise: 50, may trigger special event)

**`use_item`** — Apply inventory item to this object. The `item` field specifies which item.
- Use key on lock → door unlocks
- Use crowbar on floorboard → board pries open
- Use acid on chain → chain dissolves

### Interaction Resolution

When the player performs a verb on an object:

1. Filter to interactions matching the verb (and item, if `use_item`)
2. For each matching interaction, evaluate its `when` conditions
3. Take the **first** interaction whose conditions are ALL satisfied
4. Apply its `then` effects in order and generate its `noise`
5. If NO interaction matches (and, for `hand`, no `take` interaction either), the engine returns a generic fallback, picked at random from a few KQ5-style lines per verb:
   - `look` → the object's `description`
   - `move` → "You can't go that way."
   - `hand` → "You can't do anything useful with {name} right now."
   - `talk` → "Talking to {name} doesn't accomplish anything."
   - `use_item` → "That doesn't seem to work."

   The object's own `fallbacks`, then (for an item) the item's own `fallback`, then the view's, then `setting.fallbacks` replace these per verb (see the object's `fallbacks` field and `setting.fallbacks`); `{object}` and `{item}` are filled in at every level.

**Order matters.** Put the most specific interactions first (with the most conditions) and the most generic last. The engine takes the first match.

### Example: A Fully Interactive Object

```json
{
  "id": "window",
  "name": "Barred Window",
  "position": { "x": 750, "y": 200 },
  "size": { "width": 80, "height": 100 },
  "visual": { "color": "#1a2a3a", "label": "Window" },
  "initial_state": "barred",
  "initially_visible": true,
  "interactions": [
    {
      "verb": "look",
      "when": [{ "type": "object_state", "object": "window", "state": "barred" }],
      "then": [
        { "type": "message", "text": "A small window covered with wire mesh. Through it, you see trees and a drainpipe running down the outside wall." },
        { "type": "set_flag", "flag": "found_escape_route", "value": "true" }
      ]
    },
    {
      "verb": "look",
      "when": [{ "type": "object_state", "object": "window", "state": "cut" }],
      "then": [
        { "type": "message", "text": "The mesh is cut away. Cold air rushes in. The drainpipe is right there." }
      ]
    },
    {
      "verb": "hand",
      "when": [{ "type": "object_state", "object": "window", "state": "barred" }],
      "then": [
        { "type": "message", "text": "You pull at the wire mesh. It holds firm. You'd need a tool." }
      ],
      "noise": 8
    },
    {
      "verb": "talk",
      "when": [{ "type": "object_state", "object": "window", "state": "barred" }],
      "then": [
        { "type": "message", "text": "\"HELP! IS ANYONE OUT THERE?!\" Your voice echoes into the night. No response." }
      ],
      "noise": 40
    },
    {
      "verb": "talk",
      "when": [{ "type": "object_state", "object": "window", "state": "cut" }],
      "then": [
        { "type": "message", "text": "You whisper into the cold air: \"Almost there. Almost free.\"" }
      ],
      "noise": 0
    },
    {
      "verb": "use_item",
      "item": "scalpel",
      "when": [{ "type": "object_state", "object": "window", "state": "barred" }],
      "then": [
        { "type": "message", "text": "The scalpel blade snaps against the wire. Too delicate for this." },
        { "type": "remove_item", "item": "scalpel" }
      ],
      "noise": 15
    },
    {
      "verb": "use_item",
      "item": "wire_cutters",
      "when": [{ "type": "object_state", "object": "window", "state": "barred" }],
      "then": [
        { "type": "set_state", "object": "window", "state": "cut" },
        { "type": "set_flag", "flag": "escape_ready", "value": "true" },
        { "type": "message", "text": "Snip. Snip. Snip. The wire mesh falls away. Cold air floods in." }
      ],
      "noise": 25
    },
    {
      "verb": "hand",
      "when": [{ "type": "object_state", "object": "window", "state": "cut" }],
      "then": [
        { "type": "game_over", "result": "win", "reason": "You squeeze through the window, grab the drainpipe, and slide down into the darkness. You're free." }
      ],
      "noise": 10
    }
  ]
}
```

This single object supports: looking (reveals escape route), pulling (fails without tool), shouting for help (massive noise), using the wrong tool (scalpel breaks — red herring), using the right tool (wire cutters succeed), and the final escape action. Every verb (look, hand, talk and item use) does something on it.

---

## Conditions

Conditions gate when interactions, events, and phase transitions fire.

A `when` (and every `*_when` key, and a composite's `conditions`) is always a **list** of conditions, all of which must hold: `"when": [{"type": "flag_is", "flag": "lit"}]`, never the bare object. An event's `trigger` is the one place a single condition object belongs. The validator warns on a list written as one object (`when not a list`).

### Atomic Conditions

| Type | Fields | True When |
|------|--------|-----------|
| `object_state` | `object`, `state` | The named object is in the named state |
| `has_item` | `item` | Player has this item in inventory |
| `not_has_item` | `item` | Player does NOT have this item |
| `flag_is` | `flag`, `value` | Global flag equals value |
| `flag_not` | `flag`, `value` | Global flag does NOT equal value |
| `noise_above` | `threshold` | Current noise > threshold |
| `noise_below` | `threshold` | Current noise < threshold |
| `phase_is` | `phase` | Current game phase matches |
| `time_after` | `seconds` | The game clock (seconds of play, see Patrols and the game clock) is at least `seconds`. Events with it in their trigger are checked as the clock runs, so they fire on time without a player action. Gate it with a view or phase so it fires where it makes sense |
| `time_before` | `seconds` | The game clock is still under `seconds` |
| `item_count` | `count` | Player has >= count items in inventory |
| `is_hiding` | `object`? | Player is currently in a hiding spot (`start_hiding`; any HAND, MOVE or item use, or walking, ends it, except an interaction marked `in_place`). With `object`: hiding in that pose (`start_hiding`'s `object`: lying in the bunk, not kneeling at the bowl) |
| `patrol_near` | `patrol` | That patrol is about to come into, or is in, the room the player is in (see [Patrols](#patrols-and-the-game-clock)) |
| `not_hiding` | — | Player is NOT hiding |
| `killer_is` | `state` | Killer AI is in this state *(stub: always false until the killer AI exists)* |
| `widget_solved` | `widget` | The puzzle widget with this id has been solved |
| `view_is` | `view` | Player is on this view |
| `not_in_view` | `view` | Player is NOT on this view |
| `object_visible` | `object` | That object is shown now: not hidden by `hide_object` (or `initially_visible: false`), and its `visible_with` leader and `visible_when` hold (the object fields `visible_with` and `visible_when`). Use it for words about who or what is there: a Look at a window that names the face in it |
| `object_hidden` | `object` | That object is NOT shown now (the opposite of `object_visible`) |
| `meter_below` / `meter_above` | `meter`, `threshold` | That meter's value is below / above threshold (see [Meters](#meters)). The key is `threshold`, not `value` or `amount`: the engine reads a missing threshold as 0, and the validator warns (`meter condition without threshold`) |
| `cycle_is` | `cycle`, `phase` | That cycle is in that phase now (see [Cycles](#cycles)) |
| `patrol_active` | `patrol` | That patrol is mid-sweep anywhere (not just in the player's room): a surge is under way |
| `pursuer_near` | `pursuer`, `threshold` | The player is in that pursuer's zone and it is `threshold` moves or fewer from reaching him (see [Pursuers](#pursuers-behind-walls)) |
| `checkpoint_is` | `value` | The saved zone start is this checkpoint id |

### Composite Conditions

By default, a `when` array is AND — all conditions must be true.

For OR logic, use `any_of`:
```json
{ "type": "any_of", "conditions": [
  { "type": "object_state", "object": "window", "state": "cracked" },
  { "type": "object_state", "object": "window", "state": "broken" }
]}
```

For explicit AND (useful inside `any_of`):
```json
{ "type": "all_of", "conditions": [
  { "type": "has_item", "item": "key" },
  { "type": "object_state", "object": "door", "state": "locked" }
]}
```

Nesting is supported: `any_of` can contain `all_of` groups and vice versa. Keep it to 2 levels max for readability.

---

## Effects

Effects change the game world. They execute in order within an interaction's `then` array.

### Effect Types

| Type | Fields | What It Does |
|------|--------|-------------|
| `message` | `text`, `voice`?, `style`?, `static`?, `spoken`?, `about`? | Show text to the player. The primary narrative vehicle. `voice` plays a clip with it. `style: "radio"` delivers it as a transmission (a RADIO tag and cool italic text; the voice goes through a band-pass radio filter, grittier as `static` rises from 0 to 1, default 0.3); `style: "comms"` is the player talking over his suit radio (a light helmet-mic filter on the voice, plain text); `style: "telepathic"` is a voice inside his head (violet italic text with a soft glow; the voice is doubled with two slowly drifting copies and given a long, dark echo; no mouth moves). Write such lines without quotation marks, and keep the player's own words and observations in separate plain messages around them. `lock_input: true` makes a voiced line part of a staged moment: while its clip plays, and 1.2 s after (so a back-and-forth of locked lines stays locked between them), a click in the picture never starts another action (the cursor stays the verb cursor); a click, Esc, Space or Enter only skips the line itself, and the staged sequence carries on with its next beat (see [Skipping talk](#skipping-talk)); in the first room's opening, a click on a thing (not the hero) is also held and played once the moment is over, as a click in a pause of it is, and also waits out the opening's lines said after it that hold no clicks (Tilly's third line, "Okay, Tilly. Think!": a click held from the first two used to cut it off); **skip intro** and the menu still work. A locked line with no `voice` yet (a line waiting to be recorded) holds the picture for its subtitle's reading time instead. Use it sparingly, for the story beats a player can't miss (an opening's radio briefing, the line that says what went wrong). `journal: true` marks a key line (a plan, a code, a clue said once): it is pinned at the top of the player's journal (see [Journal](#journal)). `portrait` frames the speaker's talking head beside the subtitle (see [Portraits](#portraits)). `position: "top"` puts the line's full-screen subtitle at the top of the picture instead of the bottom (default `"bottom"`), for a moment whose action is in the bottom third (kneeling at a crack, a pickup on the floor); `position: "bottom"` written out holds the line at the foot even while `setting.subtitle_avoid` would lift it off the hero, for a line about something high in the room that a top box would cover on a phone (Halfmoon's window, notice and shelf; the panel still slides aside of him); beside an open puzzle widget the line still moves to the left of the panel. `about` names the object the line describes (an id, or a list): full screen, its subtitle keeps off that thing as it keeps off the hero (unless `setting.subtitle_avoid` is `false`): if the edge it was given covers the thing it goes to the other edge when that one hides neither the thing nor the hero (and isn't ruled out by a view's `subtitle_position` or the line's `position`), else it slides aside of the thing; a secret's toast found by the same click goes to the foot of the picture rather than cover it. Give it to a line about something small that a box at its usual edge would cover on a phone (the Marguerite's second look at the wheelhouse, `"about": "teo_tin_sprite"`: at 844x390 the caption went up over the window and the tin it described). Presentation only. `speaker` names who says it (shown by the `"box"` subtitle style; the `"soft"` and `"band"` styles name a speaker who isn't the hero, `character.name`, in small gold letters above the words, so a voice from off-screen reads as someone else's; with no `portrait`, the line gets the speaker's [`setting.speakers`](#portraits) face); a line whose `speaker` (or portrait) isn't the hero (`character.name`) never moves his mouth (it moves the mouth of a sprite naming that speaker in its `sprite.speaker`: [Lip movement for other people](#portraits)), and `lip_sync: true/false` overrides that for one line (see [Character Sprite](#character-sprite)). A line a timer brings waits for the line being said (see [Timed lines wait their turn](#timed-lines-wait-their-turn)); `interrupt: true` says it at once instead, cutting off the line being said: keep it for an urgent warning. |
| `add_item` | `item` | Add item to player's inventory. |
| `remove_item` | `item` | Remove item from inventory. |
| `set_state` | `object`, `state` | Change an object's state. |
| `show_object` | `object`, `at_hero`?, `hero_offset`? | Make a hidden object visible. `at_hero: true` puts it down at the hero's feet as it shows (a sprite's bottom-centre feet there; a plain hotspot's box centred on them, its foot there), `hero_offset: [dx, dy]` added in 960x720: something left where he stood, such as the Marguerite's weighted boots on the sand where she unclips them. Where he stands is presentation, as `move_object`'s end is: the soft-lock search and co-op's state check never read object positions, so it changes nothing a player can do; saves and undo keep it. Before he has walked it is the view's own character spot. |
| `hide_object` | `object` | Make a visible object disappear. |
| `move_object` | `object`, `path`, `seconds` or `speed`, `facing`?, `hide_at_end`?, `fade_out`?, `size`?, `then`? | Run a sprite object (an animal, a guard, a cart; not the hero) along a path instead of popping it out of existence. `path`: `[[x, y], …]` in 960x720, the sprite's bottom-centre feet, starting from where it stands now (points may lie off the canvas: it runs off screen). `seconds` for the whole run, or `speed` in units a second (default `character.walk_speed`, else 150); it goes at a steady speed over the whole route. `facing: "left"` or `"right"`: the way the figure faces while it runs and afterwards (the sheet is drawn facing right, as `sprite.flip` assumes; `"left"` mirrors it). `hide_at_end: true`: it is gone when it arrives (as `hide_object`). `fade_out`: seconds it fades over at the end of the run (default: its sprite's `fade_out` when `hide_at_end` is set). `then`: effects when it arrives (after its `seconds`). The engine puts the object at the end at once (its position, facing and, with `hide_at_end`, hidden), so undo, saves and the soft-lock search see the end state, and `then` applies at once there; the player draws the run with its shadow, sorted by depth as it goes, taking no clicks on the way. Reduced motion: it jumps. Without `hide_at_end` it stays where it ran to, and a click walks the hero there (unless it has a fixed `walk_to`). Object sprites are not scaled by `depth_scale`, so keep a run's depth change small, or give the run a `size`: `[start, end]`, the size it is drawn at as it sets off and as it arrives, going evenly by ratio along the run, each frame drawn with the nearest of the sprite's `sizes` (in a pixel-art game exactly as drawn: a boat coming up a river from far off grows through its drawn sizes; Follow the Water's launch); presentation only, after the run it is drawn at its own size. A pet that runs off through a doorway: `[{"type": "hide_object", "object": "cat_sitting"}, {"type": "show_object", "object": "cat_running"}, {"type": "move_object", "object": "cat_running", "path": [[740, 610], [775, 585]], "seconds": 1.2, "facing": "right", "hide_at_end": true, "fade_out": 0.3}]`. |
| `set_animation` | `object`, `value` | Change or clear an object's `visual.animation`. Empty string `""` clears the animation (stops glimmer/pulse). |
| `set_flag` | `flag`, `value` or `add` | Set a global flag. `add` (a number) instead of `value` counts: the flag's number plus `add` (a flag that is unset or not a number counts as 0), so `{"type": "set_flag", "flag": "day", "add": 1}` at each wake and `"Day {flag:day}"` in `setting.status_line` show a day counter. Keep a counter out of every condition: a flag nothing reads never enters the soft-lock search's state, so it costs the proof nothing. |
| `add_noise` | `amount` | Add to noise level (clamped 0-100). |
| `set_noise` | `amount` | Set noise to exact value (clamped 0-100). |
| `advance_phase` | `phase` | Jump to a specific game phase. |
| `game_over` | `result` (`"win"`/`"lose"`), `reason` (the text shown), optional `title` (the heading; default "Game Over" / "You Escaped"), optional `sound` (this ending's own sound, a `setting.sounds` key or a path; default `sounds.death` / `sounds.win`), optional `voice` (a clip that says `reason` out loud on the end screen; in full screen the card comes once the last line is read: an unvoiced line's reading time, a voiced line's voice plus about 0.7 s, so end a death's staging on her last frame or her last words, not on an empty room), optional `image` (an adventure-relative picture of the ending, e.g. `"closeups/cocoa_kitchen.webp"`: on a win it is framed at the top of the card as an illustration; on a death it is the backdrop instead of the dimmed room, with a pool of shade behind the text) and `image_fit` (`"cover"`, the default, crops to fill: a 16:9 frame on a win card, the whole screen on a death; `"contain"` shows the whole picture), optional `epilogue` (a list of `{when?, text, voice?, narrator?}` parts added after `reason` on the card, each where its conditions hold, joined with a space; a part with `narrator: true` is the narrator's closing line instead: never joined, shown on its own line under the rest in italics, its `voice` said last after every other voice on the card, so the platform narrator can close a win the way he reads the deaths; an ending that remembers what the player did in one `game_over` instead of a tree of them; the card's voice is the `game_over`'s own `voice`, else the first shown part's `voice`: a take that reads the reason with that part, so each variant of an ending (a name the player learned, or never did) has its own recording; the validator accepts a clip that reads the reason and one part), optional `voice_parts` (`true`: the card is said in turn instead of as one take: the `game_over`'s own `voice` reads `reason` alone, then each shown part's `voice` reads that part alone, a beat after the last ends; a part with no voice is read on screen only, so an ending with several variants needs no joined recordings; with no `voice` of its own the reason may instead be read by the first shown part's take together with that part, one joined take per variant, as Blackmarsh's win card reads its sentence with "Preacher won …" or "Abel Tate won …"), optional `celebrate` (a burst of warm confetti and gold stars, about 2.5 s, as the end screen appears; default `true` for a win and `false` for a loss; `false` turns it off, `true` gives a joke death one; never shown to players who prefer reduced motion) | End the game. A win is a celebration: the room stays bright under a light warm wash and the result is a bright cream-and-gold card with dark text, a big score line, **Play again** and **Main menu**. A death keeps the dark curtain and a red heading. Give an ending its own picture (the hero home with cocoa, the death itself) to make it land. Give each kind of death its own sound: the fan, the gas, the fall. |
| `start_hiding` | `object`, `at`, `steps`, `then` (all optional) | Player enters hiding. Optional `object`: a hidden `pass_through` sprite object (a pose, e.g. lying in a bunk) shown in his place while he hides and put away by itself whenever hiding ends (walking, any Hand/Move/item use, `stop_hiding`). Optional `at` `{x, y, facing}`: where he stands while hidden, so walking gets him up from there (beside the bunk); the pose object's [`exit_steps`](#getting-into-and-out-of-a-hiding-pose) show how he gets up before he walks. `steps` `[{object, seconds, sound?}, ...]` (as `play_pose`'s): the way in, each pose shown in his place in turn before `object` (sit on the edge, swing the legs up); `then`: effects once he is in the pose (after the steps, at once without them), only if he is still hiding in it; the hiding and `at` start at once (see [Getting into and out of a hiding pose](#getting-into-and-out-of-a-hiding-pose)). A new `start_hiding` replaces the last one: its `object` takes the place of the pose he was in, and one with no `object` (he is out of sight, or a `show_object` shows his next pose) puts that pose away. **One hero at a time:** the engine never shows two of his poses at once (every `start_hiding` object and every `play_pose` step, however it is shown, `show_object` included, puts the others away), and never draws him beside one: a `show_object` (or `play_animation`) of one of his poses while he isn't hiding takes his place as if hiding in it, until a `hide_object` of that pose (or walking, `stop_hiding`) brings him back. A dialogue opened over a pose keeps it (he kneels at the bowl while he talks). Blackmarsh: lights out finds Gus lying in his bunk, safe from the count. |
| `stop_hiding` | — | Player leaves hiding. |
| `play_pose` | `replay_speed` (optional: [poses seen before play faster](#poses-seen-before-play-faster)); `ends_with_line` (optional); `object` + `seconds`, `sprite_set` + `seconds`, or `steps`; `also`, `instead_of`, `hide_player`, `facing`, `then` (all optional) | Play a pose in the hero's place: a hidden `pass_through` sprite object (sitting in a chair, riding a horse, kneeling at a crack) is shown while he hides, and after `seconds` it is put away, he is back and `then` runs. `steps` `[{object, seconds}, ...]` plays several poses one after another, each put away as the next shows (climb up, sit, climb down). A step's `effects` run as that step shows, or with `at_frame` that many frames of its sprite in (its `frame_rate`, at the latest as the step ends): the magnet leaves the shelf as her hand closes, on the step instead of a `delay_then` tuned to the sheet. They are deeds as well as words, so a pose cut short (he walked off) still runs the effects of the steps it never reached, before `then`; the soft-lock search runs them at once (only `play_pose` steps run `effects`: on a `start_hiding` step they are an error). `also`: objects shown for the whole pose and hidden at its end (the empty floor under the rocking horse). `instead_of`: objects the pose stands in for, hidden as it starts and shown again as it ends (before `then`; only those showing at the start): the sleeping cat while her peek plays, instead of a `hide_object`/`show_object` pair timed around it. A step's `sound` (`{object, seconds, sound}`: a `setting.sounds` key or a file) plays as that step shows: the creak as the lid lifts, on the step instead of a `delay_then` beside the pose. `hide_player: false` keeps the hero drawn, for a sequence of sheets played by someone else (the cat trotting after her in three sheets). If he walks off or acts mid-pose, the pose goes away with the hiding, the remaining steps are skipped and `then` still runs, but without its walks: a `traverse` in it (or a pose on him) that would carry him back to where the pose left him is dropped (its own `then` still runs), so a click made while a pose or its line plays walks him to the new thing and is answered there, never undone by the old action's walk back (Tilly: pet Biscuit, then click the shelf during the purr; Dec 28 2026, `dropHeroMoves`). The same holds for a `traverse`'s own `then` when the player walks off before it ends. Replaces the hand-stitched `start_hiding` + `show_object` + `delay_then` [`hide_object`, `stop_hiding`] recipe. A Move whose `set_view`/`game_over` is in `then` still counts as an exit. Tilly: the ride, the tug, the chair, fishing, the raisin and Biscuit's trot. **On the hero where he stands**: a step (or the short form) with `sprite_set` instead of `object` plays one of his own sprite sets on him at his spot, facing, depth and size, then he is himself again; if the game is over by then (a `game_over` in `then`), he stays on its last frame under the death card: a fall, a collapse, a death anywhere on the floor (see [A pose on the hero where he stands](#a-pose-on-the-hero-where-he-stands)). **Held for a line** (`ends_with_line: true`): a pose whose `seconds` only pads it to cover the line said beside it (he holds the book for the whole of "I take it down and thumb it…", the length of its clip plus a second) ends early when the player skips the line it is held for or any line of the same action (a click, Esc, Space or Enter), or starts a new one: the step showing is put away, the deeds of every step not yet run run in order, then `then`, as at its natural end. The line it is held for is the message after it in its list (or in its own steps' effects), else the line on screen as it begins, whatever started it: an event, a clock or a `delay_then` as well as a click. A pose that begins after its line was already skipped (or its action's words cut off by a new action), with no line of its own still to come, has nothing to hold for and ends as it begins, its deeds and `then` in order (a kneel in a walk's `then`, after the line said as the walk began was skipped). A staged moment's (`lock_input`) poses keep their own time. Without it a skip ends the words and he goes on holding the pose silently. In co-op the host's skip decides, like a hurried sequence pause; the soft-lock search runs poses at once, so it changes nothing there. The validator warns on a pose padded far past its line's voice without it (`pose outlasts line`). |
| `transform_item` | `item`, `into` | Replace one inventory item with another, in the same inventory slot. |
| `trigger_event` | `event` | Manually fire a named event. *(Not implemented yet: no-op.)* |
| `visual_cue` | `cue`, `shake`?, `color`?, `seconds`? | A screen cue, drawn like a patrol's `warn_cue`: `"shake"` jiggles the picture (2.5 px, with a faint red pulse), `"red_pulse"` pulses red at the edges (2.4 s); `"flash"`, `"flicker"` and `"dim"` give a short pulse (pale, pale, black). `shake` (px), `color` ([r, g, b]) and `seconds` tune it. `"fade_to_black"` fades the whole picture to black over `seconds` (default 1.5), holds it for `hold` (default 0.8) and fades back up over `fade_back` (default 1.2): falling asleep, time passing. While it plays, the picture takes no clicks (the player can't see what he would click; in co-op the host refuses them too). Change the room (`set_view`) in a `delay_then` timed inside the hold, so the new room comes up out of the black (Blackmarsh: going to bed). A fade still playing when the game ends goes on under the end card: a card that comes while the picture is going down or held black keeps the black under it (`fadeCue.ts` `holdsBlack`, since Dec 23 2026: the room no longer fades back up behind the card), and a card that comes during the fade back shows the room coming up; every other cue stops at game over. |
| `show_closeup` | `image`, `layers`? | Show a framed close-up image overlay. `layers: [{image, when?}]` are drawn over it while their conditions hold (map layers: the routes the colony scratched onto your map). Path relative to adventure folder (e.g. `"closeups/vent_map_v6.webp"`). Player clicks to dismiss. For a close-up the player can interact with, use a sub-view with `back_label` instead. |
| `show_dialogue` | `prompt`, `choices`, `portrait`?, `speaker`?, `voice`? | Show a dialogue choice overlay. `portrait` frames the speaker's talking head beside the box (see [Portraits](#portraits)); `speaker` with no `portrait` gets that speaker's `setting.speakers` face, and a line of that same speaker still on screen goes as the box opens (one portrait at a time: his name line, then his questions). `prompt` is the situation text. `voice`: the prompt said aloud as the box opens (a clip path; lip-sync as for a `message` with the same `speaker`), stopped when a choice is clicked. `return`? (a conversation: the menu comes back after each answer, with a way out, `leave_label`?; a choice's `ends` closes it; see Dialogue Choices) `choices` is an array of `{label, when?, then, ends?, leave?}` objects — each choice has display text, optional conditions (hidden if not met), and effects to apply when selected. See Dialogue Choices section. |
| `open_widget` | `widget` | Open an overlay puzzle widget (e.g. a `keypad`) by id. See Puzzle Widgets → Overlay Widgets. |
| `set_view` | `view`, `at`?, `sound`?, `walk_in`? | Switch to a different view (closeup or back to main). `sound` names the transition sound for this move (`null` = silent), overriding the view's `enter_sound`. `walk_in: false`: he appears standing at `at` even when `character.walk_in` is on (a ladder, a fall, a scripted entrance). |
| `add_score` | `points`, `id`?, `bonus`? | Add points to the score. With `id`, awarded only once per id (safe to put on repeatable interactions). `bonus: true`: bonus points, an extra off the main path (a secret giggle, a hidden joke): counted apart from the score, never part of `setting.max_score`, and shown on the end card as their own line under it (`setting.max_bonus`, `setting.bonus_format`), so a player who wins without them still reads "20 of 20 stars!". |
| `traverse` | `path` or `along` (+ `grip`, `get_on`, `get_off`), `from_here`, `seconds`, `sprite_set`, `facing`, `at` | Carry the character along a fixed route (960x720; feet positions, or hand positions with a sprite set anchored at the top), ignoring the floor: a rope, a ladder, a ledge. The engine puts him at the end at once, facing `facing` (else the way he stands with none of his own: `set_character`'s, else the room's); the player animates the route over `seconds` (clicks are ignored until he arrives) using `sprite_set` (default his walk set). `at` is where his feet stand when the route ends (needed when the route is drawn by his hands). Pair it with a `set_flag` that switches `walk_area_variants`. `then`: effects when the route ends (after its `seconds`). `along: "<object>"` instead of `path`: the route is that object's `line`, from the end nearer him to the other, `grip` units above it (his hands on it, with a top-anchored set), with `get_on` and `get_off` points before and after ([[x, y], …]); the line sinks under him while he travels it, so no baked sag frames and no copied path. A rope over a gap, say: `{"type": "traverse", "along": "gap_grappling_line", "grip": 24, "sprite_set": "rope", "seconds": 4.2, "get_on": [[500, 525]], "get_off": [[761, 436]], "at": {…}}`; the crossing back is the same effect from the other side. `hide_at_end: true`: he is gone when it ends (out through a door; the next walk or `set_view` brings him back). `fade_out` (seconds): he fades out over the last seconds of the route, drawn whole on top of the room the whole way, and stays unseen at the end (with `hide_at_end`, until the engine hides him): the clean way out through a doorway; presentation only (the player draws it), nothing in the state changes. `front: {object, from_y}`: show `object` (a pass-through sprite with `layer: "front"`, the lower rim of a doorway) once his feet first pass `from_y` on the route, so he steps through the door, not over it; it cuts him off part-way (his legs vanish behind the rim before he pops out), so for a way out prefer `fade_out` (owner, Dec 22 2026: "always be on top of the background image"). Walking out of a room through a round door, with a pet following: Tilly's `WALK_OUT` (`traverse` with `fade_out` 0.9, `hide_at_end` and `then`, plus a `play_pose` of the cat's sheets with `hide_player: false`, her fade drawn into the sheets' last frames). `from_here: true`: he walks from wherever he stands to the route's last point by the floor's own shortest path (the rest of `path` is not used), at the walk speed unless `seconds` is given, and the walk frames stop the moment he arrives; a scripted walk to a door that looks right from any spot (Blackmarsh's `walk_out`: the shower call, the yard and the chow hall). A route under 4 units long (he is already there, or a fixed route from the spot he stands on) is no walk at all: he turns to `facing` where he stands and `then` comes at once. `to_floor: true` (instead of `path`): he goes straight up or down from where he stands onto the floor in force now (the floor point on the vertical line through him, else the nearest floor point), at `seconds` or the walk speed; already on it, no move and `then` at once. Put it after the `set_flag` that switches `walk_area_variants`, so a switch between two floors happens anywhere in the room: the Marguerite's diver settles straight down when her boots go back on, `{"type": "traverse", "to_floor": true, "sprite_set": "float", "then": [...]}`. `route_facing` (`"left"`, `"right"`, …): he faces that way for the whole route, whatever way each leg runs, while `facing` is still his facing at the end: backing down a bank on a rope, facing it, while the route goes down the other way (Follow the Water's gully: `{"type": "traverse", "path": [[505, 442], [552, 488], [598, 540]], "sprite_set": "descend", "route_facing": "left", "seconds": 3}`); default, each leg faces the way it runs. A Move whose effects (the first Move whose `when` holds) include a `traverse` is played when clicked with the walk cursor, as a way out is, not taken as a walk to the clicked spot: a ladder up onto a ledge in the same room (the Marguerite's boiler room: `set_flag` the ledge's `walk_area_variants` first, then the climb). |
| `play_animation` | `object`, `frames`?, `fps`? | Show the object and restart its sprite from the first frame (pair with `sprite.loop: false` for one-shot set pieces: a fan grinding to a halt, a hatch dropping open). With `frames` (column indexes of its sheet), play those frames once at `fps` (default the sprite's `frame_rate`), then go back to its own loop (`sprite.sequence`, or every column) from its first step: a reaction drawn on the idle sheet, a different one per verb (the Marguerite's red crab throws both claws up for a Hand and raises one for a Talk: `{"type": "play_animation", "object": "tenant_crab", "frames": [6, 7, 7, 6], "fps": 6}`). Presentation only: no state, nothing a save or the soft-lock search keeps; coming back to the room shows the loop, not the reaction again. Keep the reaction out of `sprite.sequence`, so the idle never replays it on its own. |
| `set_character` | `x`, `y`, `facing`, `sprite_set`, `frame`, `flip_h` (all optional) | Override the player sprite placement for the rest of the session. It takes effect at once where he stands: a `facing` alone turns him without moving him (even after a walk has left him side-on: he faces the camera to eat, `{"type": "set_character", "facing": "down"}`), and holds until his next walk sets a facing again; `x`/`y` move him there. See [Character Sprite](#character-sprite). |
| `equip_item` / `unequip_item` | `item` | Equip or unequip a held item that has a `wearable` overlay (`{slot, sprite_file, frame_width, frame_height, offset_x?, offset_y?, anchor?, pivot?, back?, scale?, auto_equip?}`, see Wearables under Character Sprite), drawn on top of the character. `add_item` auto-equips when `auto_equip` is true; `remove_item` unequips. |
| `play_sound` | `sound` | Play a sound: a key of `setting.sounds` (e.g. `"discovery"`), or a file path relative to the adventure folder. Keys with no match are tried as paths. |
| `delay_then` | `seconds`, `effects`, `chain`?, `ambient`?, `at_rest`? | Wait N seconds, then apply nested effects (a death after a fall, a sound after a door swings). Its lines never talk over a line still being said: they wait their turn (see [Timed lines wait their turn](#timed-lines-wait-their-turn)), so you never need to delay a line by the clip lengths before it. For a staged back-and-forth, `sequence` with `after_voice` still reads best: its later beats (state changes too) wait for the voice, not just the words. Only words belong in a chained delay: put flags, items and states before it (the validator warns). With `chain: true` the delay is dropped if the room changes (any `set_view`) or another chained delay is scheduled before it is due, so a conversation's later lines never turn up in another room; nest each line's delay inside the one before (two chained delays side by side cancel the first). A delayed voiced `message` replaces the lines still on screen once it is said (so a spoken opening never stacks two lines); an unvoiced one is added under them. `ambient: true` (not with `chain`): a wait that is no part of any action, a nudge or a sound that comes along later (an event's "say the idea if she is still holding both in 45 s"), keeps nothing busy while it waits: an autosave, ☰ Save game, a reached code's banner and the automated tests (`isBusy`, `canSave`) don't wait out its seconds. A save taken meanwhile doesn't hold it, so a restore drops it: only words or sounds the game can do without (Tilly's combine idea, Dec 28 2026, kept her magnet's autosave waiting 49 s). `at_rest: true` (not with `chain`): once its seconds are up it waits until the game is at rest (no line said or queued, no pose, walk or cutscene, no puzzle widget or conversation open) before its effects run, so a nudge never talks over a puzzle (Tilly's sparkle nudge over the colour lock, Dec 28 2026); in co-op the host's timing decides as ever. Pair it with `ambient: true`. |
| `sequence` | `beats`, `in_view`?, `lock_input`? | A staged moment, beat by beat. `lock_input: true` on the sequence makes it a locked moment even when none of its lines is locked (a climax told in pictures alone: Halfmoon's strike, the lamp catching and the cutscene): clicks are held exactly as for a sequence that says a `lock_input` line (see [Skipping talk](#skipping-talk)), and a pose begun in one of its beats is part of it until its `then` has run (a `play_cutscene` that `then` starts too, until the cutscene is over: no click under it is answered in the room behind). Each beat is `{wait?, after_voice?, at_voice?, effects}`: the first runs at once; each later beat runs after the one before it, first (with `after_voice: true`) once the previous beat's line has finished, then after `wait` more seconds. `after_voice` waits for the previous line: its clip, or its reading time if it has none (1.2 s plus 0.07 s a character, at most 14 s: the time the line is shown for; also when a clip can't play), so an unvoiced first build is paced like the voiced one and never needs a hand copy of the formula; a skip of the line ends the wait either way, and a beat that said no line at all is not waited for. A line said inside a `conditional_effect` branch counts. `at_voice: N` puts a beat at a mark inside the previous beat's voiced line: N seconds after its clip starts (and at the latest when the clip ends), for the CLINK in "wiggle, wiggle... CLINK!" or a purr under "Purrrr". Keep the mark next to the recording (`audio/voice/marks.json`, read with `advkit.voice.marks()`), never a guess at the clip's length; a beat after it with `after_voice` still waits for the same clip to end. `in_view: true` (or a view id) drops the remaining beats if the player has left that room, so put state changes in the first beat and only words, sounds and staging in later ones. Use it for every line that follows a voiced line: a re-recorded take re-times itself. A pose that stages the beat must still be up when it fires: a 2.6 s aim under a beat that waits for a 7.4 s line flashes after the mirror is down (Follow the Water round 22; hold the pose from the same mark, the validator's `pose before cue`). `advkit.adventure` `SEQ(BEAT(...), ...)`; `advkit.voice.talk(*lines)` builds one from a list of lines. |
| `play_cutscene` | `cutscene`, `wake`?, `then`? | Play a `setting.cutscenes` entry full screen (skippable), then apply `then` (usually a `set_view`). With `wake: true` the wake-up staging (`setting.wake`) follows in the view `then` leads to, and the prologue ends. Anything still waiting in a `delay_then` is cancelled. |
| `camera_zoom` | `focus` ([x, y], 960x720), `zoom`, `seconds`? (default 1.2) | Push the room's camera in on a point and hold there, so the player looks where you want before something happens (Blackmarsh: Gus flicks the sun off his mirror at the pines and the camera leans in on the treeline for the answering flash). It springs back when the room changes or a cutscene ends; `zoom: 1` eases back out. The room stays playable. In a pixel-art game (`setting.pixel_art`) a push of 2 or more is held at a whole number (2.2 is drawn at 2, 2.6 at 3) with the picture moved by whole screen pixels, so every game pixel stays square at the push's end; a gentler push (1.25, 1.6) is drawn as asked. A face at a door reads at 2: Blackmarsh's Kroll at the night food slot. |
| `random_message` | `messages`, `voices`?, `speaker`? | Say one line of `messages`, picked at random, exactly as a `message` is (its `speaker`, `portrait`, `lock_input`; a timed one waits its turn). `voices`: one clip per line, same order (`null` for a silent one). Good for variety. |
| `conditional_effect` | `when`, `then`, `else` | If condition is met, do `then` effects; otherwise do `else` effects. |
| `meter_add` | `meter`, `amount` | Add to a meter (negative to spend), clamped to 0..max. |
| `meter_set` | `meter`, `amount` or `value: "max"` | Set a meter (refill it). |
| `meter_transfer` | `meter`, `to`, `amount`? | Pour from one meter into another: as much as fits, or `amount` (squeeze the lung-sac into your breath). |
| `set_checkpoint` | `id`, `text`, `no_undo`? | Save this moment as the zone start: the death screen offers **Restart from `text`**. With `no_undo`, it offers no Undo while the checkpoint is set. Put it last in its effect list. See [Checkpoints](#checkpoints). |
| `clear_checkpoint` | — | Forget the zone start (back upstairs, where Undo rules). |
| `pursuer_divert` | `pursuer`, `amount` | Send a pursuer `amount` moves further away (a knock on the walls far off). |
| `pursuer_reset` | `pursuer` | Put a pursuer back to its start distance. |
| `sense` | `radius`, `bonus`?, `kinds`, `text`? | Name what is within `radius` screens (through exits), with directions from the views' `map_xy`: "Cold air to the north, 2 screens away." `kinds` are `{label, views}` (things in views) or `{label, patrol}` (where a patrol is now). `bonus: {when, radius}` reaches further while it holds; `text` is said when nothing is in reach. |

### Notable Effects

**`delay_then`** enables timed sequences:
```json
{ "type": "delay_then", "seconds": 5, "effects": [
  { "type": "message", "text": "You hear footsteps on the stairs..." },
  { "type": "visual_cue", "cue": "red_pulse" }
]}
```

**`conditional_effect`** enables branching within a single interaction:
```json
{ "type": "conditional_effect",
  "when": [{ "type": "flag_is", "flag": "killer_distracted", "value": "true" }],
  "then": [{ "type": "message", "text": "The killer is distracted. You pry the board without worry." }],
  "else": [
    { "type": "message", "text": "You pry the board, wincing at every creak." },
    { "type": "add_noise", "amount": 20 }
  ]
}
```

**`random_message`** adds replay variety:
```json
{ "type": "random_message", "messages": [
  "Nothing interesting here.",
  "You've already searched this.",
  "Just dust and cobwebs."
]}
```
Each line can have its own recorded clip, and the lines a speaker: `"speaker": "Shoes", "voices": ["audio/voice/news_1.mp3", "audio/voice/news_2.mp3", null]` (the third is read, not heard). The picked line is said as a `message` with that voice, so in a talk it waits for the line before it like any other (`advkit.voice.chain` keeps it in its beat; `advkit.voice.attach` fills `voices` by exact text).

**A voiced prompt:** `show_dialogue` takes `voice`, the prompt said aloud as the box opens: `{"type": "show_dialogue", "speaker": "Dunleavy", "prompt": "\"Yard, Mulvaney. You want your hour or not?\"", "voice": "audio/voice/yard_call.mp3", "choices": [...]}`. Clicking a choice stops it (his spoken answer then plays). The validator checks the file and, with `audio/voice/voices.json`, that it was recorded for these words; `advkit.voice.attach` sets it by exact text.

**`show_dialogue`** presents branching conversation choices:
```json
{
  "type": "show_dialogue",
  "prompt": "The creature watches you expectantly. What do you say?",
  "choices": [
    {
      "label": "\"We're both prisoners here.\"",
      "then": [
        { "type": "message", "text": "The creature nods slowly..." },
        { "type": "set_flag", "flag": "prisoner_bond", "value": "empathy" }
      ]
    },
    {
      "label": "\"Do you know a way out?\"",
      "when": [{ "type": "flag_not", "flag": "already_asked_escape", "value": "true" }],
      "then": [
        { "type": "message", "text": "It points toward the airlock..." },
        { "type": "set_flag", "flag": "already_asked_escape", "value": "true" }
      ]
    },
    {
      "label": "[Say nothing]",
      "then": [
        { "type": "message", "text": "Silence says enough." }
      ]
    }
  ]
}
```

Each choice has a `label` (the text shown to the player), optional `when` conditions (choice is hidden if conditions aren't met), and `then` effects that fire when selected. Different choices can set different flags, enabling branching storylines where your dialogue choices affect the game world. Choices appear in a modal overlay that pauses gameplay until the player selects one.

**A conversation that comes back: `"return": true`.** Talking to someone is usually a menu of questions, not one question. With `return`, after an answer's words are said (the game at rest: no line, voice or pose) the same menu comes back, so the player asks the next question, until they leave. A returning conversation always has a way out, listed last: `leave_label` (default `setting.dialogue_leave_label`, else "Goodbye."), which Esc also picks; it closes the menu and says nothing. When the author writes their own goodbye ("Goodbye for now." with a parting line), mark that choice `"leave": true`: it is the way out (Esc picks it, it closes the conversation after its words) and no generic one is added. A choice with `"ends": true` closes it instead of bringing it back ("I'm going down."), and so does any answer that leaves the room, opens another dialogue, a close-up or a puzzle, or ends the game. Each time it comes back its choices' `when`s are read again (a question asked once with a `flag_not` guard drops out), its prompt's `voice` isn't said again, and when no choice is left it stays closed. A new action (the player clicks the room while the answer is said) keeps it closed. Leave `return` off a one-off question (a door that asks "Yard, Mulvaney?", a forced answer): it has no way out and closes after its answer as before. A one-off menu can still name its way out: a choice marked `"leave": true` is what Esc picks there too (Blackmarsh's "See you, Shoes."); a one-off menu without one ignores Esc. A choice already picked shows dimmed with a ✓ when the menu comes back (still pickable: Don Tito answers again), so the player sees which questions are asked; `setting.dialogue_mark_asked: false` turns that off.

```json
{ "type": "show_dialogue", "speaker": "tito", "prompt": "¿Qué tal, señora? Sit, sit.", "return": true, "leave_label": "\"Gracias, Don Tito.\"",
  "choices": [
    { "label": "\"Which way to the river?\"", "then": [ { "type": "message", "speaker": "tito", "text": "..." } ] },
    { "label": "\"I'd best be going.\"", "ends": true, "then": [ { "type": "message", "speaker": "tito", "text": "Vaya con Dios." } ] } ] }
```

In a route (`scripts/playthrough/route.json`) the menu that comes back is open: a step that does something else first picks the way out (`{"choose": "Goodbye."}`, by its label). The soft-lock search reads a returning conversation like any other (coming back is the same as talking again).

### Timed lines wait their turn

A line a timer brings never talks over a line still being said. When a `message` comes from a **`delay_then`**, an **event** (clock- or condition-triggered), a **`sequence`** beat that waited, a **`play_pose`** `then`, a **patrol** warning or next-door line, a **cycle** phase, or a **pursuer**, and another line is being said (its voice clip still playing, or its words still within their reading time: 1.2 s plus 70 ms a character, at most 14 s), the new line waits until that one has finished, takes a breath (0.35 s), and then is said. Only the words wait: the flags, states, items, sounds and room changes that fired with it apply on time.

- **The player's clicks interrupt**, as players expect: a line their click brings is said at once, cutting off the line being said. A timed line already waiting comes after it. A click can also skip a line, or drop the rest of what his last action was saying (see [Skipping talk](#skipping-talk)).
- **Waiting lines keep their order**, and the same words already waiting are not queued twice (a repeating warning). At most four wait; the oldest drops out.
- **Stale lines are dropped**: on an Undo, a restart or a cutscene; when the game ends; a chained `delay_then` line (`chain: true`) when the room changes or a newer chain starts; a `sequence` with `in_view` when its room is left; a patrol, cycle or pursuer line when the player leaves the room it was said in. Other delayed lines and events still come in the next room.
- **A line from an earlier action is not said over a staged death**: while a `play_pose` or `traverse` whose `then` ends the game plays, a timed line scheduled by an earlier click or room entry (a guard's aside 1.6 s after the door) goes to the journal unsaid; the death's own lines (its steps' `effects`, its `then`) and lines from the same action are said as usual (Blackmarsh's polish round 9).
- **A quick voice doesn't take its words away** (a playtester, Dec 27 2026: replies gone before they could be read): a voiced line's turn, and its caption, last until its clip has ended and at least as long as its words take to read from when the clip was heard starting: about 2.8 words a second plus 0.6 s, 1.8 s at the least (`lineFloorSeconds` in AdventureEngine.ts; the caption also never stays past its unvoiced reading time, `client/src/captionTime.ts`). A timed line waiting its turn and a `sequence` beat waiting for that voice (`after_voice`) wait for it too. A skip (click, Esc, Space, Enter) and a new action still cut it at once, and a co-op guest follows the host's word, so the host's game keeps the time.
- **A line that comes with the game's end** (a `game_over` in the same effect list) is said at once.
- **`message.interrupt: true`** says a timed line at once, cutting off the line being said: an urgent warning.

**Captions follow the voice too.** A voiced line's subtitle stays while its clip plays and leaves half a second after it ends (never sooner than about 1.8 s); an unvoiced line stays for its reading time on screen (4.5 s, or 70 ms a character if longer). Nothing to set: a long take is never cut off by a timer, and a short one doesn't hold its box.

So you never need to hand-time a delay to the length of the clip before it: `delay_then` 1 s after a 6 s voiced line plays it when the clip ends. (The soft-lock search applies every delay at once and never queues.)

### Quick exits

A **double-click on a way out** (any object whose Move leads to another room) leaves at once: the walk to it is skipped (`setting.quick_exit`, on by default). Only the approach is skipped. The exit's own Move interaction runs, once, from the spot the walk would have ended on, so everything beside the `set_view` still happens: a gated exit still refuses, a warned hazard still warns, a staged walk out (`traverse`, a pose, a dip to black) still plays, and he arrives at the far room's arrival spot and walks in as usual. The game ends up in the very state the walk would have left it in (his spot, the floor zone under it, then the interaction).

- It works whichever verb is up (with Look up the first click looks, the double-click leaves). With Move up it only cuts short a walk still under way: if he has already arrived, the first click went through and nothing runs twice.
- Not with an item in hand, not while he hides, not while a patrol is near or in the room (danger keeps its walk), not mid-crossing, and not in a shared game (the walk's end is the host's to time).
- `quick_exit: false` on a view keeps the walk in that room; on `setting`, everywhere.

A room fades up from black in 0.9 s unless its view sets `enter_fade`. The black waits for the new room's picture: the fade starts once the painting is decoded (at most 2.5 s), so the room he left never shows through it, and the pictures of the rooms one door away are loaded ahead. A `visual_cue` `fade_to_black` around a `set_view` comes back up onto the new room, never the last one.

### Hover names

With a mouse over a thing the player can click, the cursor is lit and the thing's `name` shows in a small label beside it (`setting.hover_names`, on by default), so a detailed painting is not a pixel hunt. The label keeps off a line on screen: over a subtitle it goes to the other side of the cursor, and hides while both sides would cover it (`client/src/hoverLabel.ts`). It keeps off another thing's sprite where it can (over or under the cursor, then its other side, inside the room): the survival tin's name no longer covers the machete lying on it (Follow the Water's first-room panel, round 3); when every spot would cover a sprite it takes its usual place. A view's `hover_clear` boxes count as sprites here: a painted detail the name should leave clear (Tilly's colour buttons, part of the round door's hotspot). The hero's face is kept clear like a line, never covered: the top 45% of his drawn frame, and of a pose drawn in his place (a `play_pose` step or a hiding pose, its `fade_out` included); when every spot would cover it, the name hides (Tilly's polish round 8: "Toy Shelf" across her face as the shelf reach faded out on the chest). It tells nothing holding Tab doesn't:

- Only a thing **shown now**: a hidden object, one behind `visible_when`/`visible_with`, or one not yet shown has no hotspot and no name.
- Not a pass-through sprite (a pose, a patrol), not a backdrop over half the picture (a close-up's click-to-close area), not an object with `hover: false` or `reveal: false`.
- The label is the object's own `name`, the one its lines and `{object}` templates already use: name a stranger "the old man" until the hero knows better (a second object, swapped by flag), as for any line.
- A way out in a game with `exit_hints` shows where it leads instead.
- Nothing on touch, no label (and no exit pill) while input is locked, the screen dips to black (`visual_cue` `fade_to_black`), a conversation or puzzle is open, or the game is over; no animation, so reduced motion sees the same.

It is presentation only: no state, nothing in a save, nothing sent in co-op.

### Skipping talk

The player can always skip talk, as in the classic adventures. Every action he takes (a click on a thing, an item used or combined or examined, a dialogue choice) starts a **chain**: the lines it says now, and the lines its `sequence` beats and chained `delay_then` (`chain: true`) say later.

- **Skip intro skips the landing too**: after the player presses Skip intro (or Esc) on the opening cinematic, the first room's lines that lock input (`lock_input`) are skipped for him, each as his own click would skip it, so nobody who asked to skip sits through 15-25 s of locked talk. Only words are skipped: every effect, beat and delayed deed still lands, in order, and the lines go to the journal. A locked line said under a pose, a traverse or a walk is skipped when that staging ends (so he ends up facing as the played opening leaves him); it stops at the first line that doesn't lock input, at a click or a key, or when nothing is staged any more. Never in a shared game (its opening has no Skip), and not when Skip intro lands in a playable prologue.
- **Skip a line**: a click on empty space, on the subtitle or on an open close-up, or **Esc**, **Space** or **Enter**, while a line is being said, skips it: its voice stops, its subtitle clears, and the next line of the chain comes (a beat waiting for the voice, `after_voice` or `at_voice`, goes on as if the clip had ended; a beat waiting out a plain `wait` comes at once; a timed line waiting its turn comes next). A close-up closes on the click after the talk is over. A click within 0.3 s of a line starting skips nothing (a double-click never skips the line it has just started).
- **The same click again** (the same thing, verb and item) while its lines are still being said is "next line", never the whole thing again from the top. Once all is said, it runs the interaction again.
- **A new action** (a click on another thing, or on the floor to walk) stops the line being said and **drops the lines still to come from the last action**, then runs at once. Only the words go: every flag, state, item, score, sound and room change in those beats still applies, on its own timing, as if the lines had been heard, so skipping can never soft-lock a game. The dropped lines are written to the journal (a `journal: true` line is pinned there as usual), so a skipped clue can be read again. A beat that waited for a dropped voice carries on at once. One thing goes with the words: an `open_widget` in those later beats (a Look whose line ends by opening the lock) is dropped too, so a puzzle the player has walked away from never pops up over the room and swallows his next click. A widget is presentation, never state: he opens it again by clicking the thing.
- **A staged moment** (a chain whose `sequence` says a `lock_input` line, or a `sequence` marked `lock_input: true`) is skipped **one line at a time**: a click or key during a locked line skips only that line (never starting the clicked action), its plain pauses keep their timing, and a new action never drops its later lines: they wait their turn and are said. So an opening or a story beat can be hurried but never cut short. Keep `lock_input` for real story beats: a Look marked with it can't be walked away from. **A click on a thing in a pause of a staged moment** (between its locked lines, or while its pose or walk plays: the hero's opening getting up from under the wing) is held, not run: a Look or a Talk he can answer where he stands is answered at once, but anything that would walk him (a Hand, an item, a Move) waits until the staged moment is over and then plays, so the staging can never come back on him somewhere else (Follow the Water round 21: a Hand on the tin in a pause walked her there, and the opening's seated pose came back at the tin). A pose begun in one of the moment's beats is part of it until its `then` has run (and a cutscene started in the moment, until it ends), so a `then` that starts the next locked lines carries the moment on with no gap, and so is a locked line still waiting its turn behind the line being said (the Marguerite's round 16: a click in either gap walked her off the stern mid-climax). A click on open floor in such a pause skips the line instead of walking. **A locked moment holds every click, not only those that would walk the hero** (the Marguerite's round 17: a click on the water or on Ida mid-climax answered with an unrelated line): open floor, water and the hero only skip the line on screen; an item picked from the strip is only held in hand (no description, no combine); an item's examine, a hint and the ☰ actions wait; a double-click on a way out doesn't leave. The moment also counts its last locked line while it is still being said. Single player only; a held click is dropped after 30 s, on a room change, or when another click replaces it. **A click on the hero himself** (the view's `character.object_id`) during a locked moment or a scripted walk is an empty click: it skips the line and is never held, so his own Look ("Canvas, rubber, brass…") can't come after the climax (the Marguerite's round 18). **A click on a thing that is no way out** during a locked moment (a Look, a Hand, a Talk or an item on the hull, a person, a prop) only skips the line too and is never held or answered after the moment, so no line gone stale with the moment's outcome is said over its end (the Marguerite's round 19: the stern hull's "You could play it, if you had something to say" 0.5 s after the charge was lifted). A way out (a Move that leads out, clicked with any verb but Look or Talk) is still held and taken once the moment ends. The opening is the exception: until the player's first own action has run, or while a playable prologue plays, a click on a thing is held and answered after its locked lines, as above (Follow the Water's round 22: an early Look on the tin). When the moment ends its last line's words are forgotten, so a later line with the same words is a plain line again. **An item tray left open folds as a locked moment begins** and is pinned again after it if the player had pinned it, so the strip never sits over a finale.
- **Unchanged**: a dialogue's choices (the conversation is modal), puzzle widgets, cutscenes and the intro (their own click and **skip intro**), a death's or ending's words (a line in an effect list with a `game_over` is always said), and timed lines from events, patrols, cycles and pursuers (they belong to no action: a new action only cuts the one being said, as before).

Builders need do nothing for this. Write a long look as a `sequence` of short voiced beats (`after_voice`), not one long clip: each beat is one skip. Put the state a look grants in its first beat when the player should have it before he could walk away; the later beats' state still applies if he does.

---

### The item tray keeps off the room

In full-screen play the item tray never sits over a room's clickable things (a playtester, Dec 27 2026: in a 1016x900 window Follow the Water's right-hand ways out lay under the items, and a click on the way out picked up the bananas). Nothing in the JSON is needed; the player decides by the window (`client/src/itemTray.ts`):

- **In the bar outside the picture** when the window is not 16:9 and the bar has room for every item: a row under the picture (a window taller than 16:9: 1016x900, a tablet held upright), or a column to its right (an ultrawide screen). Icons shrink to 32 px before it gives up. There it is always open and covers nothing.
- **In the picture's right edge** otherwise (a 16:9 window, thin bars, a phone held sideways). Pinned open, it folds itself to its tab in a room where any of its buttons would cover a hotspot, sprite or hit pad that takes clicks; hovering or clicking the tab still opens it for the moment (it folds again when the mouse leaves). The tab moves down the edge to the first spot clear of the room's things, else one that touches no way out, else one that blocks none (covers less than half a way out's width); when the right edge has no clear spot and the left edge has a better one (a way out running down the whole right side: Halfmoon's stair, Wren's doors), it goes on the left, below the meters.

`node tools/playthrough/items-cover.cjs all` checks every room of every shipped adventure at six window sizes with a few and with many items (dev server running); play.cjs and tour.cjs fail a shot where the open tray covers a hotspot or the tab blocks a way out (`itemsCover()` in `tools/playthrough/common.cjs`). A view's `items_tray: "folded"` still holds it folded in that room.

## Puzzle Widgets

For interactions more complex than "click → result" — things with their own UI like combination locks, keypads, toggle panels.

Puzzle widgets are pre-built client components. The JSON configures them.

> **Implementation status.** `keypad` is implemented as an **overlay** widget, opened with the `open_widget` effect. The other widget types below are specified but not yet rendered by the engine.

### Overlay Widgets (implemented: `keypad`)

An overlay widget is a modal panel the player opens by interacting with a world object, like a closeup but with its own controls. It doesn't need a position. The object's interaction opens it:

```json
"puzzle_widgets": [
  {
    "id": "lab_terminal_lock",
    "widget_type": "keypad",
    "presentation": "overlay",
    "config": {
      "title": "Terminal Access",
      "prompt": "Four characters. The keys are warm under your fingers.",
      "columns": 4,
      "keys": [
        { "value": "fern",   "image": "ui/glyph_fern.png",   "label": "Fern" },
        { "value": "spiral", "image": "ui/glyph_spiral.png", "label": "Spiral" },
        { "value": "curl",   "image": "ui/glyph_curl.png",   "label": "Double curl" }
      ],
      "code_length": 4,
      "solution": ["fern", "curl", "sprout", "sprout"],
      "fail_text": ["The keys flash red.", "A harsh buzz. Wrong."]
    },
    "on_solve": [
      { "type": "set_flag", "flag": "terminal_unlocked", "value": "true" },
      { "type": "message", "text": "The keypad flashes green. ACCESS GRANTED." }
    ],
    "on_fail": [ { "type": "add_noise", "amount": 2 } ],
    "max_attempts": 5,
    "on_max_fail": [ { "type": "add_noise", "amount": 10 }, { "type": "message", "text": "A security tone sounds down the corridor." } ]
  }
]
```

```json
// On the world object:
{ "verb": "hand", "when": [ { "type": "flag_not", "flag": "terminal_unlocked" } ],
  "then": [ { "type": "open_widget", "widget": "lab_terminal_lock" } ] }
```

**How it plays:**
- The player presses keys and the display fills slot by slot (showing each key's image, or its label if there is no image).
- When `code_length` keys are entered, the code is submitted automatically.
- **Correct:** the widget closes, the engine marks it solved (see the `widget_solved` condition), and `on_solve` runs. Its messages show in the normal message panel.
- **Wrong:** the entry clears, one `fail_text` line is shown inside the widget (they cycle in order), and `on_fail` runs. The widget stays open so the player can try again.
- **Too many wrong tries:** every `max_attempts` wrong entries, `on_max_fail` runs and the counter resets. **The widget never locks permanently**, because a permanent lock would be a soft-lock.
- **Each key press** adds `noise_per_interaction`, if it's set.
- **Closing:** the player can close the widget at any time (Close button or Escape) without consequence.

The solution lives in the player's head, not in a flag. Anyone who knows the code can enter it, and brute force is possible but costly: 8 keys and 4 positions is 4,096 codes. Gate *access* to the code (the clue) behind your puzzle, not the keypad itself.

#### `keypad` config (overlay)

| Config Field | Type | Required | Description |
|-------------|------|----------|-------------|
| `keys` | `(string \| {value, label?, image?, color?, sound?})[]` | yes | Keys in display order. A plain string is both value and label. `image` is a path relative to the adventure folder (transparent PNG; rendered about 56px). `color` (any CSS colour) makes a colour key: a round glossy button in that colour with no text (the label is its tooltip), and entered keys show as dots of that colour, so a player who can't read can use it. Two keys may share a `value` when each has its own `color` or `image` (two yellows that both count as yellow), so the widget can match a painted panel exactly. `sound` (a `setting.sounds` key or a file path) plays when that key is pressed, e.g. a different note per colour. |
| `solution` | `string[]` or `string` | yes | Key **values** in order. A string is split into characters (for digit keypads like `"7319"`). |
| `code_length` | number | no | Keys per attempt. Default: length of `solution`. |
| `columns` | number | no | Key grid columns. Default 4. |
| `title` | string | no | Panel heading. |
| `prompt` | string | no | Line of flavour text under the title. |
| `prompt_variants` | array | no | `[{ when, prompt }]`: the first whose conditions hold replaces `prompt`, so the lock doesn't name its clue before the player has found it (Tilly's: "Four colours, in the right order." until she has seen Grandpa's drawing, then "Copy Grandpa's balloons!"). Presentation only. |
| `fail_text` | string[] | no | In-widget feedback for wrong entries, cycled in order. |
| `look` | string | no | The panel: `"console"` (default, a dark machine panel) or `"wood"` (a warm wooden panel with a cream face, for storybook rooms). Pick the one that fits the room. |
| `press_sound` | string | no | A sound for every key press that has no `sound` of its own. |
| `fail_sound` | string | no | A sound when a wrong code is entered (the buttons blink and start over). |
| `reference` | object | no | `{ image, when? }`: a picture shown above the keys while the conditions hold, e.g. the clue once the player carries it (`has_item`), so the code is read off the picture instead of remembered from another screen. Tilly shows Grandpa's balloon drawing once she has taken it. `marks` (optional): `[{at: [fx, fy], radius?, when?}]`, a softly pulsing gold ring over a spot of the picture while its own `when` holds (`at` in fractions of the picture's width and height, `radius` a fraction of its width, default 0.08; still under reduced motion): presentation only, for a line that points at part of the clue. Tilly rings the drawing's first, leftmost balloon as she says "Grandpa's balloons, left to right. The first one is..." on the first miss, until the second miss names it red (`{"at": [0.235, 0.35], "radius": 0.1, "when": [{"type": "flag_is", "flag": "lock_pointed"}, {"type": "flag_not", "flag": "lock_missed2"}]}`). |

#### Overlay widget fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `presentation` | `"overlay"` | yes | Modal panel opened by `open_widget`. |
| `on_solve` | effect[] | yes | Runs once, when the correct code is entered. |
| `on_fail` | effect[] | no | Runs on every wrong entry. |
| `max_attempts` | number | no | Run `on_max_fail` every N wrong entries (the counter then resets). |
| `on_max_fail` | effect[] | no | See above. |
| `noise_per_interaction` | number | no | Noise per key press. |

**Related effect and condition:**
- `{ "type": "open_widget", "widget": "<id>" }` opens the widget.
- `{ "type": "widget_solved", "widget": "<id>" }` is true once the widget has been solved.

Use the condition (or a flag set in `on_solve`) to swap the object's interaction to a "already unlocked" message, so a solved widget isn't reopened.

### Inline Widgets (specified, not yet implemented)

```json
"puzzle_widgets": [
  {
    "id": "safe_lock",
    "widget_type": "combination_lock",
    "position": { "x": 300, "y": 230 },
    "size": { "width": 80, "height": 60 },
    "view": "main",
    "initially_visible": false,
    "config": {
      "num_dials": 4,
      "values_per_dial": 10,
      "solution": [7, 4, 1, 9],
      "dial_labels": ["I", "II", "III", "IV"]
    },
    "on_solve": [
      { "type": "show_object", "object": "scalpel_tray" },
      { "type": "set_flag", "flag": "safe_opened", "value": "true" },
      { "type": "message", "text": "Click. The safe door swings open." }
    ],
    "on_fail": [
      { "type": "add_noise", "amount": 3 },
      { "type": "message", "text": "Wrong combination." }
    ],
    "noise_per_interaction": 1
  }
]
```

### Available Widget Types

#### `combination_lock`
A row of rotatable dials. Player sets each dial to the correct value.

| Config Field | Type | Description |
|-------------|------|-------------|
| `num_dials` | number | How many dials (typically 3-5) |
| `values_per_dial` | number | Values each dial cycles through (10 for digits 0-9) |
| `solution` | number[] | The correct combination |
| `dial_labels` | string[] | Optional labels under each dial |

#### `keypad`
A numeric keypad. Player types a code.

| Config Field | Type | Description |
|-------------|------|-------------|
| `code_length` | number | How many digits |
| `solution` | string | The correct code (string to support leading zeros) |
| `display_chars` | number | How many characters the display shows |

#### `toggle_panel`
A row of switches with on/off states. Player flips switches to match a pattern.

| Config Field | Type | Description |
|-------------|------|-------------|
| `num_switches` | number | How many switches |
| `solution` | boolean[] | The correct pattern (true=on, false=off) |
| `labels` | string[] | Optional switch labels |
| `linked` | number[][] | Optional: toggling switch N also toggles these others (lights-out mechanic) |

#### `sequence_puzzle`
Steps that must be performed in the correct order. Each step is a clickable element.

| Config Field | Type | Description |
|-------------|------|-------------|
| `steps` | `{id, label, position}[]` | The elements in order |
| `solution_order` | string[] | Correct sequence of step IDs |
| `reset_on_error` | boolean | Whether wrong order resets progress |
| `correct_step_message` | string | Shown on each correct step |
| `wrong_step_message` | string | Shown on wrong step |
| `wrong_step_noise` | number | Noise on wrong step |

#### `dial`
A single rotatable dial with labeled positions. Think: a valve, a radio tuner, a combination on a briefcase.

| Config Field | Type | Description |
|-------------|------|-------------|
| `positions` | string[] | The labels around the dial |
| `solution` | string | The correct position |
| `initial_position` | string | Starting position |

#### `wire_connect` (future)
Match colored wires to correct terminals.

#### `slider_puzzle` (future)
Arrange tiles in correct order by sliding.

### Common Widget Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique identifier |
| `widget_type` | string | yes | One of the types above |
| `position` | `{x, y}` | inline only | Position in 960x720 coordinate space |
| `size` | `{width, height}` | inline only | Clickable/display region |
| `view` | string | no | Which view this widget appears on. Default `"main"`. |
| `initially_visible` | boolean | no | Default `true`. |
| `config` | object | yes | Type-specific configuration. |
| `on_solve` | effect[] | yes | Effects when puzzle is solved. |
| `on_fail` | effect[] | no | Effects on wrong answer. |
| `noise_per_interaction` | number | no | Noise per dial turn / button press / toggle. |
| `max_attempts` | number | no | Every N wrong attempts, `on_max_fail` runs and the counter resets (never a permanent lock). |
| `on_max_fail` | effect[] | no | Effects when max attempts exceeded. |

---

## Phases

Phases are story chapters that change the game's tone and the killer's behavior.

```json
"phases": [
  {
    "id": "bound",
    "name": "Bound",
    "starts_when": [],
    "on_enter": [
      { "type": "message", "text": "Your eyes adjust. An attic room. You're tied to a chair." }
    ],
    "ambient_text": "Faint classical music from below.",
    "killer_overrides": {
      "check_interval_seconds": 90,
      "noise_threshold_investigate": 70
    }
  },
  {
    "id": "free",
    "name": "Free",
    "starts_when": [{ "type": "flag_is", "flag": "freed_from_chair", "value": "true" }],
    "on_enter": [
      { "type": "message", "text": "You stand on shaking legs. Be quiet." }
    ],
    "ambient_text": "Footsteps pace below.",
    "killer_overrides": {
      "check_interval_seconds": 50,
      "noise_threshold_investigate": 50
    }
  },
  {
    "id": "hunted",
    "name": "Hunted",
    "starts_when": [{ "type": "flag_is", "flag": "killer_alerted", "value": "true" }],
    "on_enter": [
      { "type": "message", "text": "\"WHERE ARE YOU?!\" The killer is enraged." },
      { "type": "visual_cue", "cue": "red_pulse" }
    ],
    "ambient_text": "Frantic footsteps. Doors slamming.",
    "killer_overrides": {
      "check_interval_seconds": 20,
      "noise_threshold_investigate": 15
    }
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Phase identifier. |
| `name` | string | yes | Display name (for HUD). |
| `starts_when` | condition[] | yes | Empty = initial phase. Otherwise, checked after every interaction. |
| `on_enter` | effect[] | no | Effects that fire once when this phase begins. |
| `ambient_text` | string | no | Atmosphere text displayed during this phase. |
| `killer_overrides` | object | no | Override killer behavior fields for this phase. |

The first phase with empty `starts_when` is the initial phase. Phase transitions are checked after every interaction and every game tick. Only the first qualifying phase transition fires per check. Phases always advance forward — revisiting an earlier phase requires explicit `advance_phase` effects.

---

## Events

Named events triggered by conditions. For narrative beats and timed occurrences.

```json
"events": [
  {
    "id": "phone_rings",
    "trigger": { "type": "time_after", "seconds": 90 },
    "one_shot": true,
    "effects": [
      { "type": "set_flag", "flag": "killer_distracted", "value": "true" },
      { "type": "play_sound", "sound": "phone_ring" },
      { "type": "message", "text": "A phone rings below. The killer answers." },
      { "type": "delay_then", "seconds": 25, "effects": [
        { "type": "set_flag", "flag": "killer_distracted", "value": "false" },
        { "type": "message", "text": "The call ends. Footsteps resume." }
      ]}
    ]
  },
  {
    "id": "killer_finds_empty_chair",
    "trigger": {
      "type": "all_of",
      "conditions": [
        { "type": "flag_is", "flag": "chair_empty", "value": "true" },
        { "type": "killer_is", "state": "checking" }
      ]
    },
    "one_shot": true,
    "effects": [
      { "type": "message", "text": "\"THE CHAIR IS EMPTY!\" The scream shakes the walls." },
      { "type": "set_flag", "flag": "killer_alerted", "value": "true" },
      { "type": "visual_cue", "cue": "shake" }
    ]
  },
  {
    "id": "lights_flicker",
    "trigger": { "type": "time_after", "seconds": 300 },
    "one_shot": true,
    "effects": [
      { "type": "visual_cue", "cue": "flicker" },
      { "type": "message", "text": "The lights flicker. This old wiring won't last forever." }
    ]
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Event identifier. |
| `trigger` | condition (single) or composite | yes | When this event fires. |
| `one_shot` | boolean | yes | If true, fires only once. If false, fires every time conditions are met. |
| `effects` | effect[] | yes | What happens when the event fires. |

Events are evaluated after every player action (interaction, item use, combination, dialogue choice, widget entry, and the back button out of a close-up, so an event can notice the player leaving a close-up without the clue: Tilly's `drawing_missed`). An event fires when its `trigger` **becomes** true: a `one_shot: false` event fires again only after its trigger has been false in between, so "noise above 49" warns once per crossing, not on every click. `one_shot: true` events fire at most once per game. Any condition type works as a trigger, including `all_of`/`any_of`.

Triggers that read the game clock (`time_after`, `time_before`, alone or inside `all_of`) are checked as the clock runs as well as after actions. *Not implemented yet:* `trigger_event` is still a no-op.

### Pattern: the alarm escape (a one-way door with guards)

A point of no return made physical. For example: pressing a security override sounds the alarm; back in the corridor an event opens the floor grate (hide the closed grate, show the open one), and from then on every room the player came from holds a hunter: entering one shows the guard, then `delay_then` (about 1.5 s, so the player sees what got them) ends the game with a death that names the way out. Undo puts them back in the corridor.

Make it fair:
1. **Gate the point of no return on what lies beyond it.** The override button only works while the player carries everything the rest of the act needs (`has_item` for each); otherwise it refuses with a warning ("there will be no coming back up here"), and the close-up's hints name what's missing one at a time.
2. **Leave any room that pays off the moment open.** The Feeding Station stays unguarded because the escaped prisoner's scratched route waits there.
3. **Make the way out unmistakable**: the open grate glows (a light in the alarm `lighting_variants`), the corridor message ends "The vent. Now.", and the corridor hint says so.
4. **Check it**: the soft-lock search can't see deaths that come through `delay_then`, so test the guarded rooms in the browser (`scripts/playthrough/alarm.cjs`) and run the search on a copy where they kill instantly.

### Pattern: noise, guards and hiding (tension without a clock)

Everything below is plain JSON (none of the five games on the Play page uses noise today; it was cut from the retired Harvest, whose `scripts/playthrough/guard.cjs` tested it).

1. **Noise costs something.** Loud actions use `add_noise` (a heavy door: `add_noise` 2-3 on its Move interaction; a wrong keypad code: `on_fail: [{ "type": "add_noise", "amount": 1 }]`). Set `setting.sounds.noise` and the player hears it every time the level jumps by 3 or more.
2. **Thresholds escalate through events.** Condition-triggered events with `noise_above` fire on the action that crosses the line (not every action while it stays above), and again after the level has dropped back under it:

```json
"events": [
  { "id": "noise_listening", "trigger": { "type": "noise_above", "threshold": 49 }, "one_shot": false,
    "effects": [ { "type": "message", "text": "Somewhere above you, the footsteps stop. Something is listening." },
                 { "type": "play_sound", "sound": "curator" } ] },
  { "id": "noise_hunting", "trigger": { "type": "noise_above", "threshold": 79 }, "one_shot": false,
    "effects": [ { "type": "message", "text": "Closer now. Find somewhere to hide." }, { "type": "play_sound", "sound": "curator" } ] },
  { "id": "noise_caught", "trigger": { "type": "noise_above", "threshold": 99 }, "one_shot": true,
    "effects": [ { "type": "game_over", "result": "lose", "title": "Caught", "reason": "The clicking stops right behind you." } ] }
]
```

3. **Hiding resets it.** Put a noise-gated interaction *first* on a few objects (the first matching interaction wins), and mark them `hiding_spot: true`:

```json
{ "verb": "hand", "when": [ { "type": "noise_above", "threshold": 29 } ],
  "then": [ { "type": "message", "text": "You squeeze into an empty drawer and lie still..." }, { "type": "set_noise", "amount": 10 } ] }
```

4. **Brute force summons a guard.** A widget's `on_max_fail` can raise the alarm instead of just scolding: `play_sound`, a big `add_noise`, `set_flag guard_here`, `show_object` a hidden guard sprite and `set_view` the player out of the close-up (which also closes the widget). While the flag is set, the guarded object's interactions say "not with that thing watching" (LOOK) or end the game (HAND); the guard itself is LOOK-safe and HAND-deadly. Leaving the room clears it: a `conditional_effect` on the exit's Move interaction resets the flag and hides the guard. Never make a guard permanent unless an alternative route exists (rule: no soft-locks).
5. **The same guard blocks rooms.** Show a guard object on a nav hotspot's view and give the nav's Move interaction a `when: [flag_is guard_here]` variant that refuses ("The drone's lens sweeps the doorway. Not now.") before the normal one. Clear the flag from an event, a distraction item, or another room.

The soft-lock search resets noise to 0 between states, so noise-based deaths never show up as soft-locks; keep noise logic out of goal-critical interactions so the search stays small.

### Testing shortcut: `setting.dev_skip` (temporary)

```json
"dev_skip": { "label": "Skip to the maze", "effects": [ { "type": "add_item", "item": "surgical_probe" }, { "type": "set_view", "view": "act1_ventilation_shaft" } ] }
```

Under `?dev` only (the framed developer layout), puts a button in the title bar that runs `effects` (any effect types) at once, so a tester can jump past earlier content with the items and flags it would have earned. Undo goes back to before it. It can also be a list of shortcuts, one button each (Blackmarsh has six, one per proved milestone; end one with a `set_checkpoint` so dying there restarts in place). `softlock-search.mjs --from-dev-skip --dev-skip N` searches from shortcut N (default 0). Players never see the buttons (full-screen play and `?framed` without `?dev` leave them out), except a shortcut marked `"menu": true`, which also shows in the ☰ menu for a tester playing without `?dev` (temporary: take the key out before release; never in co-op). A testing aid only, and it can stay in the repo: `pack-adventure.mjs` leaves it out of the packed `adventure.json`, so a published package never carries it (the repo's copy keeps it for `?dev` and the soft-lock search's milestones).

### Saved games: `setting.saves`

On by default. The ☰ menu has **Save game** (five slots, each showing the room, the score and when; saving over a slot asks first) and **Restore game** (the slots and an **Autosave**, kept each time the player enters a room or scores); a death screen offers **Restore** beside Undo and Restart; an adventure's card offers **Continue** (the newest save). Once the player wins, the autosave is dropped and the card says **Play again** (a fresh game) until a new save is made; its About shows the best score (`ae.done.<id>`). A save is the engine's own snapshot (the state Undo uses: flags, states, items, room, clock, score, checkpoint, journal) in the player's browser (`localStorage`, `ae.save.<id>`): nothing to declare, nothing in the package. A save whose room or items an updated adventure no longer has is listed but can't be loaded. `"saves": false` turns it all off (a five-minute demo). Codes a restored game reaches again show no banner.

A save is only ever taken **at rest** (Dec 28 2026). A snapshot holds the state, never the timed work still to come (a `delay_then`'s effects, a `sequence`'s next beats, a `play_pose`'s or `traverse`'s `then`, a cutscene), and a restore drops that work; an autosave taken mid-moment came back with the climax half played and nothing to click, or without the item a beat was still to give. So an autosave that falls due (a room change, a score) and a **Save game** pressed during a moment wait until the engine's `canSave()` holds (nothing said or waiting its turn, no locked moment, pose, delay, beat, walk or cutscene still to run, no conversation waiting to come back, not over) and the screen is idle; a manual save then says "Saving to slot N once this moment is over". Nothing to do in the JSON, but a long moment delays its save: `node tools/playthrough/restores.mjs <id>` restores every autosave along the winning route and plays on to the win (CI runs it on the shipped games).

### Passwords: `setting.passwords`

Like the codes in an old console game: a short code the player types to start a **fresh game in a fully realized later state**, and that the game shows him when he gets there. Unlike `dev_skip`, passwords are for players: they show in the game, and `pack-adventure.mjs` ships them.

```json
"passwords": [
  { "id": "kite_read", "title": "Preacher's kite, read and understood", "code": "PIPE TALK",
    "from_dev_skip": 2, "effects": [ { "type": "add_score", "id": "kite_read", "points": 2 } ],
    "reveal_when": [ { "type": "flag_is", "flag": "kite_read" } ] },
  { "id": "key", "title": "I fished the little key out of the crack!", "code": "PEPPER",
    "effects": [ { "type": "set_state", "object": "floor_crack", "state": "empty" }, { "type": "add_item", "item": "little_key" }, { "type": "set_view", "view": "attic" } ],
    "reveal_when": [ { "type": "flag_is", "flag": "key_caught" } ] }
]
```

| Field | Meaning |
|-------|---------|
| `id` | Unique. The reached list and `softlock-search.mjs --from-password <id>` use it. |
| `title` | What the player sees, in the game's voice: where the code takes him. |
| `code` | What he types: 4 to 12 letters (A-Z) and digits (2-9) once spaces and hyphens are dropped. No 0 or 1 (they read as O and I). Matched without case, spaces or hyphens: `kite 47`, `KITE-47` and `Kite47` are one code. Theme them (Blackmarsh: `TIN CUP`, `YARD BIRD`; Tilly: `PEPPER`, `BISCUIT`). |
| `effects` | The state, built from a fresh game: the shape of a `dev_skip` entry's effects (items, flags, object states, shown and hidden objects, the points with their `add_score` ids so none is earned twice, a checkpoint, and a `set_view` last). |
| `from_dev_skip` | Start from `setting.dev_skip` entry N's effects, then run `effects`. A milestone the soft-lock search proves becomes a code with one line. Packing copies the shortcut's effects in (the package has no `dev_skip`). |
| `reveal_when` | Conditions (all must hold), checked after every move. The first time they hold, the game pins the code in the journal, adds it to the ☰ menu's **Codes**, and shows it ("Password · PIPE TALK · write it down") once the game is at rest. Left out, the code is never shown (one the builder hands out). |
| `seen_views` | The rooms a player has been in by this milestone. A code start puts them in the game's view history, so the exit hints (`setting.exit_hints`) name a shut door's room as they would after playing there. `advkit.adventure.password_from_route(..., seen=True)` reads them from the route; a `dev_skip` entry can carry them too, and a code with `from_dev_skip` takes that entry's. Optional. |

**When the banner shows.** A reached code waits until the game is at rest (`AdventureEngine.isAtRest()`: no line said or waiting its turn, no sequence beat or chained delay to come, no pose, traverse, walk, cutscene, conversation, puzzle or close-up open) for about a second, then shows at the edge of the picture the subtitles are not using, in the win card's cream and gold. It never shows over a conversation, a puzzle widget (the keypad), a close-up or the end card, and it goes at the first of: the player's next click or key, a new line that isn't the moment that earned it, something opening over the picture, or about 6 seconds (`client/src/codeBanner.ts`). The code stays in the journal and in ☰ → Codes. `setting.passwords_banner: false` never shows it: the journal and ☰ → Codes only. In a `metadata.audience: "young"` game it is worded for the grown-up ("Grown-ups: the code PEPPER starts the game here next time"). **Reveal on a flag set after the payoff's last line, never on the state the action changes first**: put the `set_flag` in the last beat of the moment's `sequence` (or a pose's `then`), not beside its `play_pose`, `traverse` or `sequence` (a single line beside it is fine: the banner waits for the line). The validator warns when the effect that makes `reveal_when` true sits in the same effect list as one of those (`tools/lint/passwords.mjs`). Passwords are for games longer than a sitting: the "`dev_skip` milestones but no passwords" warning is off for a `metadata.audience: "young"` game and one whose `estimated_minutes` is under 20.

**Entering a code.** Each adventure card on the Play page has a **Code** button, and the in-game ☰ menu has **Enter a code**: a password screen with big letter tiles (type, Enter, Esc; a tap brings up a phone's keyboard). A known code starts a new game in its state: the engine is made unbegun, the opening (the first phase's `on_enter`, the intro, a prologue and the wake-up) is skipped, and the effects run exactly as a `dev_skip` shortcut's do (`AdventureEngine.startFromPassword`, then `runEffects`). The codes already reached count as reached, without the banner: every code listed before it in `setting.passwords` (list them in the order the game reaches them) and every code whose `reveal_when` already holds there, so an earlier milestone's banner never pops up later in that game. A wrong code says so kindly. The codes a player has reached are kept per adventure in the browser (a convenience: a private window forgets them).

**Make one from each milestone.** An adventure proved in milestones has its states already: one password per `dev_skip` milestone, with `from_dev_skip`, or with the shortcut's effects copied in a generator when the shortcut says tester lines ("Skipped to … (testing only)") that players must not hear. Add the points earned by then. Prove each code's own state: `node tools/softlock-search.mjs adventure.json --from-password <id> --goal win` (a small game; a big one's milestone proof covers it when the code's effects are the shortcut's plus points). The validator checks every password (errors: a code outside the alphabet or length, two codes the same, an id used twice, a `from_dev_skip` that names no shortcut, no state, and unknown items, objects, views or flags in its effects and `reveal_when`; warnings: `dev_skip` milestones but no passwords (not in a young-audience or under-20-minute game), a password never shown, a reveal in the middle of a staged moment, one that starts from a shortcut with tester lines, one with no `set_view`).

### Patrols and the game clock

A **patrol** is a unit that sweeps a fixed route of rooms on a fixed cycle, on the game clock. The player can learn its rhythm (turn on the clock display), hear it coming, and get out of its way or hide. It is a cheap, readable source of urgency that needs no AI.

**The game clock** counts seconds of play. It runs only while the player is in control: it stops during the intro and the wake-up, for dialogue, puzzle widgets and close-up overlays, on death screens and while the browser tab is hidden. `"setting": { "clock": { "show": true } }` shows it in the title bar as `Time m:ss`. Two options make a patrol fair to a player who reads and listens: `"hold_for_voice": true` holds the clock while a voiced line plays (or a `lock_input` line holds the picture), and `"hold_in_closeups": true` holds it in close-up sub-views (views with `back_label`, except `cctv` feeds, which exist to watch things move). Undo puts the clock back with everything else, and **an Undo on the death screen also pushes back any patrol due in the player's room within 15 s**, so a catch is never followed by the same sweep: the whole warning plays again.

```json
"patrols": [{
  "id": "hunter_patrol",
  "when": [ { "type": "flag_not", "flag": "alarm_hunters_out" } ],
  "period": 60, "first_at": 60, "warn_seconds": 5,
  "warn_sound": "patrol", "enter_sound": "patrol", "nearby_sound": "patrol_far", "notice_seconds": 0.5,
  "warn_cue": { "shake": 1.5, "color": [255, 30, 20] },
  "warn_message": "Metal legs, clicking closer. Something is coming this way.",
  "sprite": { "file": "sprites/hunter_drone.png", "frame_width": 237, "frame_height": 600, "columns": 4, "rows": 1, "frame_rate": 4, "scale": 0.3 },
  "shadow": { "width": 56, "height": 10, "opacity": 0.5, "offset_y": 22 },
  "stops": [
    { "views": ["act1_stasis_hold", "act1_cataloguer_closeup"], "enter": 0, "leave": 5, "path": [[985, 712], [560, 650], [285, 448]],
      "warn_message": "...Get out of its way, or get back in your pod.", "safe_when": [ { "type": "flag_is", "flag": "on_far_ledge" } ] },
    { "views": ["act1_containment_corridor"], "enter": 5, "leave": 10, "path": [[465, 745], [470, 600], [585, 392]] },
    { "views": ["act1_feeding_station"], "enter": 10, "leave": 15, "path": [[515, 745], [745, 700], [790, 440]] },
    { "views": ["act1_specimen_archive"], "enter": 15, "leave": 20, "path": [[500, 745], [420, 650], [300, 612]], "fade_out": true }
  ],
  "on_caught": [ { "type": "game_over", "result": "lose", "title": "Caught", "reason": "..." } ]
}]
```

| Field | Meaning |
|-------|---------|
| `period` | Seconds between the starts of two sweeps |
| `first_at` | Clock time of the first sweep (default: one `period` in) |
| `first_after` | Instead of `first_at`: the first sweep starts this many seconds after `when` first holds, then every `period`. For a search the story starts (the Marguerite: the rival diver's rounds start 25 s after the afternoon begins). Remembered once started, and carried through Undo. |
| `when` | It patrols only while these conditions hold (switch it off for a chase, an alarm, an act change) |
| `stops[]` | One leg per room: `views` (the room plus any close-ups that belong to it), `enter`/`leave` (seconds into the sweep), `path` (its route across the room, 960x720 feet positions, walked at an even pace), `flip` (draw it mirrored), `fade_out` (it ends its sweep here), `warn_message` (overrides the patrol's) and `warn_voice` (its voice clip), `nearby_message` (shown, with `nearby_sound`, to a player next door while it walks through this room: "Out in the corridor, metal legs tick past the door...") and `nearby_voice` (its voice clip, played after the sound), `safe_when` (conditions that keep the player safe in this room besides hiding, e.g. up on a ledge it passes under) |
| `warn_seconds` | Warning before it comes into the player's room (default 5): `warn_sound` plays and the room's `warn_message` shows, read aloud when a `warn_voice` (the stop's, else the patrol's) gives its clip |
| `warn_cue` | A visual cue with the warning, for players who can't hear it: `{shake, color, seconds}`. The picture jiggles by `shake` screen px (default 2) and pulses faintly in `color` (default red) for `seconds` (default `warn_seconds`) |
| `enter_sound` | Plays when it comes into the player's room |
| `nearby_sound` | Plays when it comes into a room next door to the player's (any room with a Move exit into it, either way): the player hears it pass through the wall, and the leg's `nearby_message` names where it is. A close-up sub-view (one with `back_label`) counts as the room it was opened from. Use a clip a little softer than `enter_sound`, but clearly audible |
| `notice_seconds` | How long it takes to notice a player who is in its room and not hiding (default 1.5), then `on_caught` runs. Keep it short (Blackmarsh uses 1.5, the Marguerite 1.0): the warning is the mercy, not the time in the room |
| `on_caught` | Effects when it notices him (usually a `game_over`). If they don't end the game (a first-catch grace in a `conditional_effect`, a bribe), it lets him go for the rest of that visit and catches only on a later one. Blackmarsh's Kroll lets him go once (flag `kroll_grace`), the Marguerite's Sully too (`sully_grace`) |
| `sprite`, `shadow` | How it is drawn while it walks through the player's room (scaled by the floor's `depth_scale`; it never takes clicks) |

Rules that keep it fair (and soft-lock free):

- **Every room on the route needs a way out of it or a hiding spot.** Check the timing: a room whose only exit leads into the room the patrol is in *now* is a trap unless it has a hiding spot (a dead-end room behind the patrol's beat needs its own hiding place).
- **Hiding spots answer to `patrol_near`.** Put the hiding interaction first on the object, so it wins while the patrol is close and the ordinary interaction runs the rest of the time:

```json
{ "verb": "hand", "when": [ { "type": "patrol_near", "patrol": "hunter_patrol" } ],
  "then": [ { "type": "message", "text": "You climb back into your pod... Hold still." }, { "type": "start_hiding" } ] }
```

  While hiding, the player is not drawn and the patrol walks past. Any HAND, MOVE or item use, or walking, ends hiding; LOOK and TALK do not.
- **Teach it in the death text.** "They pass every minute, and you can hear them coming. Watch the clock, leave the room, or hide." With Undo, a death costs a few seconds.
- **The validator checks these rules** (fair hunt, `tools/lint/fair-hunt.mjs`): every room a patrol sweeps needs a hiding spot whose Hand has `patrol_near` on it (and runs `start_hiding`), a Move out to a room it isn't in by then, a `safe_when` or a sensing stop; `warn_seconds` of 6 or more; a view hint gated on `patrol_near` ("Something's coming. Hide, or get out."), placed last so it wins; and a first catch that lets him go (`on_caught` with its `game_over` inside a `conditional_effect`). `hiding_spot: true` alone does nothing in the engine: the hiding is the `start_hiding` effect.
- Patrols run on real time, which the soft-lock search does not model; keep them out of goal-critical logic (they only kill, and death has Undo).

Tests: `client/src/engine/AdventureEngine.patrol.test.ts`; browser suites can load with `?noPatrols`.

### Meters

A **meter** is a counter on the HUD with a maximum: breath, a lung-sac, a countdown. It can cost one per move, warn as it runs low, and do something when it runs out.

```json
"meters": [
  { "id": "breath", "label": "Breath", "max": 9, "cost_per_move": 1,
    "active_when": [ { "type": "flag_is", "flag": "in_thin_air" } ],
    "tip": "Every move in thin air costs a breath. Breathe at the vents.",
    "warnings": [ { "at": 3, "message": "Your chest burns.", "sound": "cough" }, { "at": 1, "sound": "heartbeat" } ],
    "on_empty": [ { "type": "game_over", "result": "lose", "title": "Out of air", "reason": "..." } ] },
  { "id": "sac", "label": "Lung-sac", "max": 4, "initial": 0, "visible_when": [ { "type": "has_item", "item": "lung_sac" } ] }
]
```

| Field | Meaning |
|-------|---------|
| `max`, `initial` | Range and start (default `max`) |
| `cost_per_move` | Taken after each `set_view` while `active_when` holds. Close-up sub-views (with `back_label`) are free |
| `active_when` | When it costs and can run out (default always) |
| `visible_when` | When the HUD shows it (default: while active) |
| `style`, `color` | `"pips"` (a dot per point, default) or `"bar"` |
| `pip_value` | With pips, the points each pip holds (default 1): a pip fills from the bottom as its points go, so `max` 20 with `pip_value` 4 is five squares that empty a quarter at a time. A long meter (generous for a first-time player) still reads at a glance |
| `tip` | The hover popover on the HUD gauge: what the meter tracks and how to keep it up, a sentence or two. Without it the popover gives the value and, for a meter with `cost_per_move`, that travel uses it up. In full screen the meters are a panel of their own at the top left that never fades with the HUD; a meter pulses as its value changes and glows red while low (at or under its highest warning, else a third of `max`) |
| `alert_when` | Conditions: while they hold, the HUD gauge glows red and pulses as it does when low, so the player sees at once that something is draining it (a leaking hose, a spreading fire). It changes only the gauge; drain it with `meter_add` (on a timer: a repeatable event on a `cycle_is` phase, below) |
| `warnings[]` | `{at, message?, sound?}`: given once each time the value drops to `at` or below |
| `on_empty` | Runs once when the value reaches 0 while active (again only after a refill). Recover him where he stands (a fade, a line, `meter_set`) or end with `game_over`; a `set_view` here carries him to another room wherever he runs out (the validator warns; `metadata.lint.meter_set_view: {"<meter>": "why"}` accepts one) |

Refill with a view's **`on_enter`** effects (run after every `set_view` into it, after the move's cost): `"on_enter": [ { "type": "meter_set", "meter": "breath", "value": "max" } ]`. The same hook carries any line a view should say on arrival ("A cold draught from the north").

**A meter that drains while something holds** (a leak, a fire): a cycle that runs only while it holds and a repeatable event on its short phase, each firing a `meter_add`; `alert_when` on the meter shows the drain. The Wreck of the Marguerite's leaking hose takes a breath every 20 s:

```json
"cycles": [ { "id": "leak_tick", "when": [ { "type": "flag_is", "flag": "leak" } ],
              "phases": [ { "id": "hold", "seconds": 19 }, { "id": "drip", "seconds": 1 } ] } ],
"events": [ { "id": "leak_drain", "one_shot": false,
              "trigger": { "type": "all_of", "conditions": [ { "type": "cycle_is", "cycle": "leak_tick", "phase": "drip" },
                                                            { "type": "time_after", "seconds": 0 } ] },
              "effects": [ { "type": "meter_add", "meter": "air", "amount": -1 } ] } ]
```

The `time_after` makes the engine check events as the clock runs (it does only when some event reads the clock). The soft-lock search holds cycles on their first phase, so it never sees the drain: give the meter a refill or a recovery the player can always reach.

### Cycles

A **cycle** is a rhythm on the game clock with named phases: a lung breathing in and out, a vent firing.

```json
"cycles": [ { "id": "gut_breath", "phases": [ { "id": "in", "seconds": 4, "sound": "lung_in" }, { "id": "out", "seconds": 3, "sound": "lung_out" } ],
              "offset": 0, "views": ["warren_1", "warren_2"] } ]
```

`cycle_is` reads it. `offset` puts cycles out of step; `when` switches it off; a phase's `sound` and `message` are given only to a player in one of `views` (the message is added after any line already showing, never in its place). A sprite can follow a cycle: `"sprite": { ..., "sync_cycle": "gut_breath" }` spreads its frames over the period (a throat opening and closing), and `"frame_when": [ { "when": [...], "frame": 1 } ]` picks a still frame by state (a membrane shut during a surge).

Gate an exit on a cycle with ordinary interactions: put the `cycle_is` one first.

### Checkpoints

`set_checkpoint` saves the whole game at a zone's start. On a death the end screen offers **Restart from (text)**, which puts everything back to that moment (items, flags, meters, the clock), keeping the checkpoint. `no_undo: true` hides **Undo last move** while it is set, so dying inside a zone sends you to its start (no soft-locks from a one-move undo into a doomed state). `clear_checkpoint` forgets it. Undo itself restores whichever checkpoint was set at the time.

### Pursuers (behind walls)

A **pursuer** hunts the player from the other side of the walls, one step per move, and can only reach him at marked views (grates). It is readable: it hums one move before it can strike.

```json
"pursuers": [ {
  "id": "curator", "when": [ { "type": "flag_is", "flag": "in_core" } ],
  "zone": ["core_1", "core_2", "..."], "strike_views": ["core_7", "core_12"],
  "start_distance": 6, "reset_distance": 4, "strike_seconds": 4,
  "silent_flag": "held_breath", "hum_sound": "curator_hum", "hum_message": "A low hum, right behind the grate.",
  "lost_message": "The hum moves off down the wall.",
  "on_strike": [ { "type": "game_over", "result": "lose", "title": "Recovered", "reason": "..." } ]
} ]
```

Each `set_view` inside its `zone` brings it one move closer (to 0). Entering a strike view with it 1 move away or less starts the **hum**; after `strike_seconds` it reaches in (`on_strike`). Leave the screen in time, or set `silent_flag` (hold your breath) during the hum, and it loses you: it falls back to `reset_distance`. A move made with `silent_flag` set doesn't bring it closer (the flag is used up). `pursuer_divert` sends it away; leaving the zone resets it. `pursuer_near` reads it. For a race against it (it heading to a control room), use a meter that costs one per move.

### Security feeds (view.cctv)

A view with `cctv` shows other rooms live, as their cameras see them: each camera's painting, the sprite objects visible in that room right now, and any patrol walking through it on the game clock. Players can watch a patrol's sweep and learn its timing before they risk the route. Open the view like any close-up, for example a `set_view` from a monitor's Look or Hand, with a `back_label` to return. The clock keeps running while the feed is up, and nothing can catch the player in a feed view unless it is on a patrol's route.

```json
{
  "id": "act1_security_cctv", "name": "Security Feeds", "objects": [], "background_color": "#020806",
  "back_label": "Security Console",
  "cctv": {
    "cameras": [ { "view": "act1_containment_corridor", "label": "1" }, { "view": "act1_feeding_station", "label": "2" } ],
    "overlay": "sprites/feed_overlay.png",
    "static": { "file": "sprites/feed_static.png", "columns": 4 }
  }
}
```

| Field | Meaning |
| --- | --- |
| `cameras` | The rooms, in switching order: a view id each, and an optional short `label` on the feed. With two or more, arrows on the picture (and the arrow keys) switch cameras. |
| `filter` | CSS filter for the camera picture. Default: a green monochrome CCTV grade. |
| `overlay` | An image drawn over the whole feed, ungraded: scanlines, a screen edge, a recording dot (16:9). |
| `static` | A sprite sheet of static (frames across one row), shown for a moment when the camera switches. |
| `camera_flag` | A flag holding the view id of the camera to open on. Set it just before the `set_view` (a monitor's Look sets `cctv_camera` to its room), so each monitor opens its own camera. Default: the first camera. |

**Monitors on the wall (`object.screen_feed`).** An object with `screen_feed` shows its room live inside its own hotspot box, like a painted monitor that really works: the room's picture covers the box, centred on `focus`, with soft scanlines, a glass sheen and the corners rounded by `radius`. A patrol walking through that room crosses the little screen too. Give the object a Look that sets the `camera_flag` and opens the feed view, and the player can lean in on any monitor:

```json
{
  "id": "hub_screen_center", "name": "Center Monitor", "position": { "x": 390, "y": 180 }, "size": { "width": 127, "height": 114 },
  "screen_feed": { "view": "act1_stasis_hold", "focus": { "x": 0.42, "y": 0.55 }, "radius": "18%", "opacity": 1,
    "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
    "when": [ { "type": "flag_is", "flag": "hub_screens_on", "value": "true" } ],
    "power_on": { "seconds": 1.4, "static": { "file": "sprites/feed_static.png", "columns": 4 } } },
  "interactions": [ { "verb": "look", "then": [
    { "type": "set_flag", "flag": "cctv_camera", "value": "act1_stasis_hold" }, { "type": "set_view", "view": "act1_security_cctv" } ] } ]
}
```

| `screen_feed` field | Meaning |
| --- | --- |
| `view` | The room the camera watches. |
| `focus` | The part of the room to centre on, as fractions of the picture (default 0.5, 0.5). |
| `filter` | CSS filter (default: the `cctv` green grade). Match the painting's screens (a teal grade for a cold alien monitor, say). |
| `radius` | CSS border-radius of the glass (default `14%`). |
| `opacity` | How strongly the feed covers the painted screen (default 0.92). |
| `when` | Only while these conditions hold (for example once the cameras wake); until then the painted screen shows. |
| `power_on` | How the screen comes on when `when` starts to hold while the player is in the room: `{seconds, static}`. A thin bright line opens across the dark glass, turns to static (`static`: a sprite sheet, frames across one row, `{file, columns}`; default a plain grey snow), and the picture fades in over it, all in `seconds` (default 1.4). A screen already on when he walks in just shows, so only the first time reads as a warm-up. Play the power-on sound in the same beat that sets the flag. |

Paint the monitor's glass blank (dark, faintly glowing, no picture) so the feed sits inside it cleanly: a picture painted on the glass shows around the feed's rounded corners.

The validator checks that every camera and every `screen_feed` is a view, the overlay and static files exist, and the `camera_flag` is in `flags`.

### Sensing patrols

A patrol stop with **`sense`** notices the player only within `radius` (960x720 units) of where it is drawn, only while he walks (`only_while_moving`), never while `masked_when` holds (a wind that covers you), and never while he stands inside one of the floor's `walk_area.shadows` polygons. Make it loop on one wide screen with one stop covering its whole period (`first_at: 0`, `warn_seconds: 0`, `enter: 0`, `leave: period`). Walk it in a loop by making its `path` end where it starts.

### Floor scale and speed

`walk_area.motion` (`"paced"`, `"stepped"` or `"smooth"`) overrides `character.walk_motion` on this floor: `"smooth"` for drifting in space, with `footsteps: false`.

`walk_area.scale` draws the character (and patrols) at that size on this floor, on top of `depth_scale`: a speck crossing a city. Walking slows with size, so add `walk_area.speed` (a multiplier) to keep wide screens quick to cross.

### Player actions

`setting.actions` are buttons on the HUD for things the player does to himself, shown while `when` holds:

```json
"actions": [ { "id": "listen", "label": "Listen", "title": "Hold your breath and listen (costs a breath)",
  "when": [ { "type": "flag_is", "flag": "in_thin_air" } ],
  "effects": [ { "type": "meter_add", "meter": "breath", "amount": -1 }, { "type": "set_flag", "flag": "held_breath" },
               { "type": "sense", "radius": 2, "kinds": [ { "label": "Cold air", "views": ["fold_3", "fold_8"] } ] } ] } ]
```

A game's **main action** (a diver letting air into her suit to float and out of it to stand, a lantern she lights and douses) should be impossible to miss: `"prominent": true` draws it as a large button in the bottom-left corner of the picture that never fades with the HUD, instead of a small one in the top row. `"key": "A"` (one letter or digit; not J, I, F or T, which the player already uses) runs it from the keyboard and is shown on the button; the key works only while the button is on screen. Two actions whose `when`s never hold together can share a key and a spot, like the Marguerite's "Air in" and "Air out":

```json
{ "id": "air_in", "label": "Air in", "prominent": true, "key": "A", "when": [ { "type": "flag_not", "flag": "afloat" } ], "effects": [ ... ] }
```

### Rhythm widget

`widget_type: "rhythm"` is call and response: she breathes a phrase of long and short beats, you answer it, holding the mouse button (or Space) for long and tapping for short, in time.

> **Use it sparingly (owner, Dec 22 2026: no timing or dexterity puzzles).** Our adventures are solved by noticing, remembering and reasoning, never by reflexes: use a rhythm widget only where it can't fail a player. A tune or signal the story needs is better as a clued sequence on a `keypad` with picture keys that never locks (The Moon Fell in the Millpond's Rising Song: two keys, a long hum and a short one, nine notes taught a phrase at a time by the frog, the owl and the bees).

```json
{ "id": "queen_audience", "widget_type": "rhythm", "presentation": "overlay",
  "config": { "title": "She Who Breathes For Us", "phrases": ["LSL", "SLSS", "LSSLS"],
              "extra_phrases": [ { "when": [ { "type": "flag_is", "flag": "keth_enemy" } ], "pattern": "LLSSLS" } ],
              "beat_ms": 650, "long_ms": 300, "max_errors": 3, "slow_after": 3, "slow_factor": 1.5,
              "hint_when": [ { "type": "flag_is", "flag": "keth_ally" } ], "long_sound": "breath_long", "short_sound": "breath_short" },
  "on_solve": [ ... ], "on_fail": [ ... ] }
```

A mistake (wrong length, or off the beat) makes her repeat the phrase; `max_errors` in one phrase fails the attempt (`on_fail`). After `slow_after` failed attempts she breathes `slow_factor` slower; while `hint_when` holds the next beat is lit during your answer. `reference` (`{ "image": "closeups/morse_ref.png", "when": [ ... ] }`, like the keypad's) shows a picture above the beats while its conditions hold: the clue held up as the player taps (The Wreck of the Marguerite's Morse card, in a second, slower widget the card opens on the hull).

Every word the overlay shows is the adventure's: `title`, `prompt`, and `lines`, each optional, over neutral defaults (no story of their own):

| `lines` key | When | Default |
|---|---|---|
| `start` | the button that starts the first phrase | "Listen" |
| `call` | while the phrase plays | "Listen..." |
| `your_turn` | the player's turn | "Your turn." |
| `good` | between phrases | "Good." |
| `wanted_long` / `wanted_short` | a press of the wrong length | "That wanted a long beat." / "That wanted a short beat." |
| `off_beat` | the right length, off the beat | "Off the beat." |
| `solved` | the last phrase answered, before `on_solve` | "That's it." |
| `failed` | the attempt failed, before `on_fail` | "Not this time." |

```json
"lines": { "call": "She breathes...", "off_beat": "Off the beat. The brood hiss.", "solved": "She is quiet. She heard you.", "failed": "The guard shoulders you back." }
```

Defaults: `title` "Answer the rhythm", `prompt` "Listen to the phrase, then answer it: hold for a long beat, tap for a short one (mouse or Space)." In full screen the overlay grows with the stage (twice its size on a 1080p screen, like the keypad's room around it) and shrinks to fit a small window.

Tests for meters, cycles, checkpoints, pursuers, sensing patrols, sense, actions, the rhythm widget and map layers: `client/src/engine/AdventureEngine.vents.test.ts`.



---

## Killer AI

The AI killer is the adventure's antagonist. Fully configurable per adventure.

```json
"killer": {
  "name": "Dr. Harlan Webb",
  "description": "A disgraced surgeon. Methodical. Patient. Keeps a schedule.",

  "base_behavior": {
    "check_interval_seconds": 50,
    "interval_variance_seconds": 10,
    "noise_threshold_curious": 25,
    "noise_threshold_investigate": 55,
    "noise_threshold_immediate": 85,
    "noise_decay_per_second": 1.5,
    "warning_duration_seconds": 8,
    "search_duration_seconds": 12
  },

  "search_behavior": {
    "thoroughness": 0.4,
    "evidence_flags": ["chair_empty", "safe_opened", "window_tampered"],
    "thoroughness_on_evidence": 0.7,
    "search_order": "random"
  },

  "personality": {
    "on_approach": [
      "Time for a check-up...",
      "Let's see how our patient is doing.",
      "Hold still now."
    ],
    "on_search": [
      "I know you're here...",
      "Come now, don't make this harder than it needs to be."
    ],
    "on_clear": [
      "Hmm. Behaving yourself.",
      "Everything in order."
    ],
    "on_evidence": [
      "What's this? Someone's been busy...",
      "You think I wouldn't notice?"
    ],
    "on_catch": [
      "There you are. The procedure begins now."
    ]
  },

  "on_visit_effects": [
    {
      "conditions": [{ "type": "object_state", "object": "desk_drawer", "state": "open" }],
      "effects": [
        { "type": "set_state", "object": "desk_drawer", "state": "locked" },
        { "type": "message", "text": "You hear the killer slam a drawer shut as he leaves." }
      ]
    }
  ],

  "special_behaviors": [
    {
      "id": "phone_distraction",
      "trigger": { "type": "flag_is", "flag": "killer_distracted", "value": "true" },
      "effect": "distracted",
      "duration_seconds": 25,
      "description": "Killer answers a phone call."
    },
    {
      "id": "enraged",
      "trigger": { "type": "flag_is", "flag": "killer_alerted", "value": "true" },
      "effect": "enraged",
      "overrides": {
        "check_interval_seconds": 15,
        "thoroughness": 0.8
      }
    }
  ]
}
```

### Behavior Parameters

| Field | Type | Description |
|-------|------|-------------|
| `check_interval_seconds` | number | Base time between routine checks. |
| `interval_variance_seconds` | number | Random +/- added to interval. Prevents gaming the timer. |
| `noise_threshold_curious` | number | Noise level that makes the killer pay attention (shorter next check). |
| `noise_threshold_investigate` | number | Noise level that triggers investigation (check within 15s). |
| `noise_threshold_immediate` | number | Noise level that causes immediate check. |
| `noise_decay_per_second` | number | How fast noise fades. Higher = more forgiving. |
| `warning_duration_seconds` | number | How long the player gets warned before the killer arrives. |
| `search_duration_seconds` | number | How long the killer searches before leaving. |

### Search Behavior

| Field | Type | Description |
|-------|------|-------------|
| `thoroughness` | float (0-1) | Chance of checking each hiding spot. 0.4 = 40% chance per spot. |
| `evidence_flags` | string[] | Flags the killer checks for. If found, `thoroughness_on_evidence` applies. |
| `thoroughness_on_evidence` | float | Higher search thoroughness when evidence is found. |
| `search_order` | `"random"` `"nearest"` `"sequential"` | How the killer checks hiding spots. |

### Killer States (for conditions)

The killer cycles through these states. Use `killer_is` conditions to react to them.

| State | Description |
|-------|-------------|
| `idle` | Downstairs, routine timer counting. |
| `curious` | Heard something. Timer shortened. |
| `approaching` | Coming upstairs. Warning shown to player. |
| `checking` | In the room, searching. Player must be hidden. |
| `returning` | Going back downstairs. Brief safe window. |
| `distracted` | Special behavior — not checking. |
| `enraged` | Special behavior — aggressive mode. |

### On-Visit Effects

After each killer visit, `on_visit_effects` fire. This is how the killer changes the environment:

```json
"on_visit_effects": [
  {
    "conditions": [{ "type": "object_state", "object": "window", "state": "cut" }],
    "effects": [
      { "type": "set_state", "object": "window", "state": "boarded" },
      { "type": "set_flag", "flag": "window_boarded", "value": "true" },
      { "type": "message", "text": "The killer notices the cut window. He boards it up. Your escape route is gone." }
    ]
  }
]
```

This is terrifying game design. The killer is an active opponent who responds to your progress. Leave evidence, and the killer adapts.

---

## Win & Lose Conditions

```json
"win_conditions": [
  {
    "id": "window_escape",
    "description": "Escape through the window"
  },
  {
    "id": "front_door_escape",
    "description": "Sneak out the front door while killer is upstairs"
  }
],

"lose_conditions": [
  {
    "id": "caught",
    "description": "Caught by the killer while not hiding"
  },
  {
    "id": "time_limit",
    "seconds": 600,
    "message": "Dawn breaks. The killer's accomplice arrives. It's too late.",
    "description": "Ran out of time"
  }
]
```

An entry with `conditions` ends the game when they hold: the engine checks win conditions, then lose conditions, after every interaction and every `delay_then` batch, and shows its `description` on the end screen. An entry without `conditions` (like the two above) is documentation only; the win then comes from a `game_over` effect on the winning action, which is the more common and clearer route.

`time_limit` is **not implemented** (a meter with `on_empty` is the working countdown: see Meters), and `caught` belongs to the planned killer AI.

---

**Lip movement for other people** (`sprite.speaker`): a person in the room moves their mouth on their own lines, as the hero does on his. Give the object sprite that draws them `speaker` (one name, or a list) and mouth art (a `talk_overlay`, a `talk` sheet or `mouth` points). While a voiced line whose `speaker` (else its portrait's `name`) is one of those names plays, that sprite's mouth follows the voice's loudness; the hero's stays still, and so does every sprite naming someone else. A line someone else says is said out loud by default, quotation marks or not; `lip_sync: false` or `spoken: false` keeps their mouth still for that line, and radio and telepathic lines never move a mouth in the room. A `show_dialogue` prompt's `voice` with a `speaker` moves that speaker's mouth too. Names match through [`setting.speakers`](#portraits): a sprite naming `"tito"` also moves on lines said by `"The old man"` or `"Don Tito"` when one entry shows those names (Follow the Water's Don Tito is "the old man" until he says his name); a list covers a person named two ways without an entry. A sprite with mouth art and no `speaker` follows the hero's lines, as before (a pose or close-up that shows him).

```json
"sprite": { "file": "sprites/tito.png", "frame_width": 57, "frame_height": 61, "columns": 4, "rows": 1, "frame_rate": 1, "scale": 2.0,
  "speaker": "tito",
  "talk_overlay": { "file": "sprites/tito_mouth.png", "frame_width": 3, "frame_height": 2, "shapes": 3, "columns": 4,
    "anchor": [[27, 17], [27, 17], [27, 17], [22, 17]] } }
```

In a pixel-art game a person needs no new picture for a mouth: `advkit.sprites.drawn_mouth_overlay(sheet, frame_w, frame_h, columns, mouths, width=3, shapes=3)` draws the overlay on the sheet's own pixel grid from one mouth point per column (the middle of the closed mouth, `None` for a face turned away): closed, then a dark opening one and two pixels tall (a third shape adds a lip), in colours picked from the sprite's own pixels. Prefer it to `mouth`, whose oval is not on the grid. The validator's `npc-mouth` check warns when a speaker says voiced lines in a room where a sprite draws them (its id or name holds their name, or its `speaker` names them) and no sprite there names them with mouth art; `metadata.lint.npc_mouth: {"<speaker>": "why"}` accepts one (a face too small for a mouth, a figure seen from behind). The `--showcase` checklist has it as a row.

## Portraits

The classic adventures showed who was talking as a framed **talking head** beside the words. A `message` or a `show_dialogue` takes `portrait`: the picture's path, or an object.

```json
{ "type": "message", "text": "\"Still dead, man. Them contacts are green as a frog.\"", "portrait": { "image": "portraits/shoes.png", "name": "Shoes" } }
{ "type": "show_dialogue", "prompt": "Keys at the door. \"Chow, Mulvaney?\"", "portrait": "portraits/dunleavy.png", "choices": [ ... ] }
```

| Field | Meaning |
|---|---|
| `image` | The picture, relative to the adventure folder. A head and shoulders, about as wide as tall, with its own backdrop. |
| `side` | `"left"` (default) or `"right"`: which side of the subtitle or dialogue box it sits on. In full screen the portrait keeps off the hero: it goes to the side away from him when he stands off the middle, and when he is low and would be under it on either side the line goes up with it (`subtitleBand.portraitPlace`); beside a conversation it sits on the box's outer side once the box moves away from him. `side` is the choice when he is clear of both; a portrait that names its own `side` keeps to it whenever that side is clear of him, even when he stands off the middle (Blackmarsh's Tank, `"side": "left"`: on the right, away from Gus at Tank's table, it covered the guard standing there). |
| `name` | Optional, shown under the picture. |

**One portrait per speaker: `setting.speakers`.** Rather than putting the same `portrait` on every line, name who speaks (`message.speaker`, `show_dialogue.speaker`) and give each speaker their face once. A line with a `speaker` and no `portrait` of its own is framed with the speaker's: the first `variants` entry whose `when` holds, else `portrait`. The frame's caption and the talk box name them by the portrait's own `name`, else the speaker's `name`, else the key, so the box and the frame never disagree; a speaker with a `name` and no portrait (`"boatman": { "name": "The boatman" }`) is named by it in the box and the soft and band subtitles. A `portrait` on the line itself always wins.

```json
"setting": { "speakers": {
  "Kroll": { "portrait": { "image": "portraits/kroll.png", "name": "Sgt. Kroll" },
             "variants": [{ "when": [{ "type": "flag_is", "flag": "time", "value": "night" }], "portrait": "portraits/kroll_night.png" }] },
  "Shoes": { "name": "Shoes Malone", "portrait": "portraits/shoes.png" } } }
{ "type": "message", "text": "\"Didn't think so.\"", "speaker": "Kroll" }
```

A generator names the speaker of every recorded line from the voice it was recorded in: `advkit.voice.stamp_speakers(adventure, cues, names={"kroll": "Kroll", "gus": None})` reads the voice cues' parts (a clip in one voice gets that voice's name; the hero narrating, `None`, stays unnamed; a clip with several voices gets `lip_sync: false`). Name the unrecorded lines in the source. The validator's portraits check counts a speaker's `setting.speakers` face.

The subtitle's portrait is about 30% of the picture's height; the dialogue's about 36%. In a [pixel-art](#pixel-art) adventure it is drawn at a whole number of screen pixels per picture pixel, so make it at game resolution (Blackmarsh's are about 96 x 89, read on their source picture's own pixel grid). Use it when the speaker is hard to see in the room: a face at a narrow door window, a voice on the far side of a wall. The validator checks the file exists.

---

## Pixel Art

`setting.pixel_art` says the game is low-resolution pixel art drawn big (a VGA-style 320 x 200, 384 x 216 or 480 x 270 picture), so it is drawn with hard, square pixels at every window size instead of being smoothed.

```json
"setting": { "pixel_art": { "width": 480, "height": 270 } }
```

| Field | Meaning |
|---|---|
| `width`, `height` | The picture in game pixels. One game pixel is `960 / width` CSS px in the 960x540 picture (Blackmarsh, 480 x 270: 2). |
| `integer_scale` | Full-screen sizing. `"never"` (default): always fill the window, nearest-neighbour. `"auto"`: a whole number of screen pixels per game pixel when that keeps the picture at least 85% as big as the window allows, else it fills the window. `"always"`: always whole (smaller, with black bars). |

What it does: backgrounds, close-ups, object and character sprites, item icons and portraits render nearest-neighbour (`image-rendering: pixelated`); sprites snap to the game-pixel grid (their left and bottom edges land on whole game pixels), so they line up with the painting. At 1920x1080 a 480x270 game gets exactly 4 screen pixels per game pixel; at 1440x900 it fills the window at 3 (a 384x216 game would get 5 and 3.75: columns of 3 and 4 pixels, still hard-edged). A close-up (`show_closeup`) is framed at a whole number of device pixels per game pixel, as big as fits in about 75% of the window's width, 80% of its height and 1100 CSS px (`closeupPixelWidth` in `client/src/pixelArt.ts`), so words drawn on the grid never lose a pixel; set those words in a pixel font on the game grid, never a TrueType face (`tools/advkit/pixfont.py`; the Marguerite's close-ups).

Make the art for it: backgrounds a whole multiple of the game size (Blackmarsh's are 480 x 270 drawn 4x into 1920 x 1080), and every sprite at one sprite pixel per game pixel with `scale` = `960 / width` (2 for 480), or at the backgrounds' density with `scale` = `960 / background width` (0.5 for a 1920-wide picture). Generated pixel art already sits on its own grid: read each cell at its centre on that grid, never average it onto a new one (Blackmarsh's `scripts/pixgrid.py`). Any other scale draws pixels of a different size from the room's. See ART_GUIDE → Pixel-Art Games.

One exception: a small character the game grid can't hold (a mouse 40 game pixels tall with glasses and an apron) may be drawn at 2 sheet pixels a game pixel (`scale` halved: 1 in a 480-wide game) and declared in `metadata.lint.fine_sprites` (`{"sprites/quill.png": 2}`), so `tools/check-pixel-art.py` judges its blocks on its own pixel. Use it for one or two supporting characters, never the hero or a room.

---

## Size and perspective

A floor can make the hero bigger or smaller (`walk_area.depth_scale`, `walk_area.scale`, a placement's `scale`), and things on it can follow (`sprite.scale_with_depth`). Two fields make size something to play with.

**Drawn sizes (`sizes`)**, on a character sprite set or an object's `sprite`. Each entry is the same sheet at another size:

| Field | Meaning |
|---|---|
| `size` | The size it stands for, as a multiple of the sheet as drawn (`1` is the set itself, always a candidate). |
| `file` | Its own sheet, the same columns, rows and frame order. Without a file the set's own sheet is drawn at `scale × size`. |
| `frame_width`, `frame_height` | Its frame size (default the set's). |
| `scale` | Its render scale (default the set's; in a pixel-art game `960 / width`, one sheet pixel per game pixel). |

The engine works out the size the floor asks for (the placement's scale × `depth_scale` × `walk_area.scale`) and picks the entry nearest to it (by ratio: 0.7 picks 0.5 over 1, 0.72 picks 1). In a pixel-art game the picked sheet is drawn **exactly** as drawn, never in between, so the hero stays on the room's pixel grid and changes size in steps, like an old game swapping sprites; a pixel-art game with no `sizes` draws him at one size whatever the floor says (the validator warns). In a painted game the picked sheet is scaled by what is left over (the size asked ÷ the entry's `size`), so a small drawn version stays sharp far away. Talking sheets, mouth overlays and wearables are drawn on the set's own size only.

```json
"walk": { "file": "sprites/dot_walk.png", "columns": 4, "rows": 3, "frame_rate": 7, "directions": ["right", "down", "up"],
  "sizes": [
    { "size": 2 },
    { "size": 0.5,  "file": "sprites/dot_walk_half.png",  "frame_width": 23, "frame_height": 45 },
    { "size": 0.25, "file": "sprites/dot_walk_small.png", "frame_width": 12, "frame_height": 23 }
  ] }
```

A whole `size` without a file (2, 3) is the sheet's own pixels doubled, still crisp; a fraction needs its own drawn file (the validator errors on a fractional size without one in pixel art).

**How many sizes.** In pixel art the figure changes size only from one drawn size to the next, so the steps between the sizes are the jumps the player sees as he walks a deep floor. A quarter-octave ladder (19% apart: a figure 190 pixels tall jumps 35 at a time) reads as popping (the owner on As Big as It Looks, Dec 17 2026: "it needs to be a smooth progression of big and small"). Draw the walk and idle sets about 3% apart, never less than a game pixel (a figure 96 pixels tall: 192, 190, 185 … 99, 96, 93 … 13, 12, about 80 sheets; each a fresh read of the raw drawing at another step, `advkit.pixgrid`, so no new pictures). Poses, shown where he stands, can step coarser (eighth-octave, 9%). As Big as It Looks' `build_sprites.py` (`fine_ladder`) is the model; it costs about 5 MB of sheets for a 96-pixel heroine.

**Easing a jump in place (`character.size_change`).** Walking, the size follows the floor at once. When the size asked for jumps while he stands still (a placement `scale`, a `walk_area_variants` floor with another `depth_scale`), `"size_change": { "seconds": 0.4 }` on the `character` block eases it: the drawn size travels evenly (by ratio) from the old size to the new over `seconds`, through every drawn size in between, so he visibly grows or shrinks instead of popping. A change of more than 8% between two frames is a jump; walking never makes one. A new room, a move of more than 40 units (a `set_view` `at`) and reduced motion snap at once. Default: no easing (as before).

**In a cinematic**, an intro or cutscene sprite takes `sizes` too, with `size` (the figure's size, default 1) and `move.size` (the size it glides to, evenly by ratio). Each frame is drawn with the entry of `sizes` nearest its size, exactly as drawn in pixel art, so a figure walking up a lane toward the camera is one sprite growing through its drawn sizes (As Big as It Looks' opening), not a chain of sprites at one size each. Without `sizes`, `size` multiplies `scale`.

```json
{ "file": "sprites/dot_walk.png", "frame_width": 59, "frame_height": 97, "columns": 4, "row": 1, "frame_rate": 7, "scale": 2,
  "sizes": [ { "size": 1.3854, "file": "sprites/dot_walk_h133.png", "frame_width": 79, "frame_height": 134 }, "…" ],
  "at": [470, 411], "size": 0.3542, "move": { "to": [470, 600], "size": 1.3769, "seconds": 5.44 } }
```

**Floor zones (`walk_area.zones`)** let where he stands decide a puzzle. Each zone is a region of the floor and a flag: `{ "flag": "dot_size", "value": "big", "region": [[0, 560], [960, 560], [960, 720], [0, 720]] }`. Whenever he comes to rest, each zone flag is set to the `value` of the first of its zones under his feet, else `"false"`; conditions read it like any flag. Pair it with `interaction.in_place` for forced perspective: a letterbox far up a door answers a Hand only while he stands close to the camera (and so is drawn big enough to reach it), and he does it from where he stands, without walking up to the door and shrinking again:

```json
{ "verb": "use_item", "item": "letter", "in_place": true, "when": [{ "type": "flag_is", "flag": "dot_size", "value": "big" }],
  "then": [{ "type": "message", "text": "From down here it's right by my hand. In it goes." }] }
```

For a Hand or a use without `in_place` in a room with zones, the zone flags are those of the spot he walks to first (the thing's stand point), as a player would see.

**A danger where he stops.** A walk that changes a zone flag runs the events as he arrives, like a click, so an event whose trigger reads the flag fires the moment he comes to rest there, not on his next click. Follow the Water's reservoir: the grass bank above the clay path is a zone (`croc_edge`, split `west`/`east` at the pond's middle), and an event on each value plays the hero's own `croc_attack` sprite set where he stands (`play_pose` with `sprite_set` and `facing`, the crocodile bursting out beside her) with the `game_over` in its `then`. A walk that only passes through a zone sets nothing; a walk stopped mid-way (a new click) stops him where he is, and that spot counts.

The soft-lock search treats each zone combination a floor can give as a place to stand (`STAND <flag=value> AT x,y`), so proofs cover it; a route moves him with a `walk` step (`{ "do": "walk", "to": [x, y] }`, tools/playthrough/README.md).

---

## Particles

`view.particles` brings a still painting to life with code, no art: a shooting star now and then, the painted stars twinkling, dust in a sunbeam, snow, embers, a storm flickering in a cloud. It is a list of emitters, so one view can have several. They are drawn on one canvas per layer inside the picture, so they follow every camera move (`enter_camera`, `camera_drift`, `camera_zoom`) and never slide against the painting.

```json
"particles": [
  { "kind": "shooting_star", "region": [[20, 20], [470, 20], [470, 250], [300, 270], [20, 380]], "first": 15, "every": [6, 12], "angle": 158 },
  { "kind": "twinkle", "region": { "x": 0, "y": 0, "width": 800, "height": 300 }, "anchor": "bright", "threshold": 105, "count": 14 },
  { "kind": "drift", "layer": "front", "count": 6, "speed": 7, "opacity": 0.2 }
]
```

| Kind | What it does | Defaults |
|---|---|---|
| `shooting_star` | A streak with a fading tail, at a random spot and a random interval. It starts and ends inside `region`, so it never crosses what the region leaves out (a planet, a ship, a roof). | `every` [6, 12], `angle` 155, `spread` 12, `speed` 620, `length` 110, `size` 2, `opacity` 0.9, warm white |
| `twinkle` | `count` stars brightening and dimming in place; each moves to a new spot while it is dark. With `anchor: "bright"` they sit only on the painting's own bright pixels (its painted stars, city lights, lit windows), so the painting itself seems to twinkle. | `count` 12, `period` [2.5, 6] s a cycle, `size` [1.2, 2.4], `opacity` 0.85, cool white |
| `drift` | `count` motes drifting in `angle` with a little `sway`, each fading in and out over its lifetime (`period`) and at the region's edges: dust, motes, embers (angle -90), snow (90), bubbles (-90 with sway). | `count` 20, `angle` 90, `spread` 25, `speed` 14, `sway` 5, `period` [7, 13], `size` [1, 2.5], `opacity` 0.35 |
| `sparks` | Bursts of `count` sparks from one spot in the region, flying out along `angle` and falling under `gravity`, every `every` seconds: a shorting cable, a grinder, a fire. | `count` 8, `every` [1.5, 4], `angle` -90, `spread` 45, `speed` 150, `gravity` 320, `period` [0.5, 1.1], orange |
| `flash` | A soft round glow that flickers up twice and dies away, every `every` seconds: lightning inside a cloud, a distant blast, a faulty lamp. `size` is its radius. Takes `anchor` too. With `shape: "fill"` it lights the whole `region` instead (lightning over a sky or in a window's glass): `size` is then how far the light fades in from the region's edges. | `count` 1, `every` [8, 16], `period` [0.3, 0.6] s, `size` [18, 34], `opacity` 0.22, pale blue |

| Field | Type | Meaning |
|---|---|---|
| `kind` | string | `shooting_star`, `twinkle`, `drift`, `sparks` or `flash` (required). |
| `region` | box or polygon | Where they live, in 960x720: `{x, y, width, height}` (top-left, like a hotspot) or `[[x, y], …]`. Default: the whole picture. Draw it around open sky or air, leaving out anything a particle must not cross. |
| `count` | number | How many at once (`twinkle`, `drift`), per burst (`sparks`) or per flash. At most 200: more is drawn as 200 (the validator's `particle count` warning); split a bigger effect into two emitters. |
| `every` | [min, max] | Seconds between one shooting star, burst or flash and the next. |
| `first` | number | Seconds after the view appears (or the emitter's `when` turns true) for the first one, so the player sees one early. Default: one `every` gap. On a `drift` it means the region starts empty and the motes are born one by one from `first` seconds on, over one lifetime (smoke building up as the fire catches); unset, a drift is already full. |
| `angle`, `spread` | degrees | Direction of travel (0 = right, 90 = down, 180 = left, -90 = up) and its random ± variation. |
| `speed` | number | 960x720 units a second. |
| `length` | number | A shooting star's tail. |
| `size` | number or [min, max] | A dot's diameter, a streak's width, a flash's radius (960x720 units). |
| `color`, `opacity` | [r, g, b], 0-1 | The colour and the peak opacity. |
| `period` | [min, max] | Seconds: a twinkle's cycle, a mote's or spark's lifetime, a flash's length. |
| `sway`, `gravity` | number | A drifting mote's side-to-side sway; a spark's fall (units/s²). |
| `grow` | number | `drift` only: the size multiple a mote reaches at the end of its life (default 1, no growth; 0.1-10). A growing mote is born at its source, the region's edge it drifts away from, so a smoke column is small and dense at its foot and wide at its top (Follow the Water's fires: `size` [7, 10], `grow` 2.0). Pixel-art puffs keep whole game pixels as they grow: the centre and radius snap to the grid. |
| `solid` | boolean | `drift` only: each particle drawn at its full `opacity` for its whole life and out to its rim (a pixel-art puff's half see-through ring included), with no fade in or out and none at the region's edges: it is there or it isn't (default false). For flames: stack two or three solid puff emitters, a deep rim colour, a body and a pale core, each smaller and drawn over the last, so the fire is stepped flame colours in whole game pixels instead of see-through puffs blurring into bokeh (Halfmoon Ledge's blazes and flares). |
| `shape` | `"dot"`, `"puff"` or `"fill"` | `flash`: `"fill"` lights the whole `region` (a box or a polygon traced round the sky or a window's glass) as one wash instead of a round glow, its light fading in over `size` units from the region's edges inside the frame (an edge on the frame's border stays lit to the border). In a pixel-art game it is whole game pixels, its alpha in 64ths and its edge stepped down in eighths, never a disc with a hard rim (Halfmoon Ledge's lightning: the gallery's sky to the horizon, `size` 60; the arched window glass in two rooms, `size` 8; the lamp room's panes between its mullions, one comb-shaped polygon whose panes hang from a spine with no width, so the lens, the iron and the door stay dark and the panes light together, `size` 12). Drift and the other kinds ignore it. `drift`: `dot` (default): a small square or dot. `puff`: a soft round cloud, `size` its diameter: smoke and steam. In a pixel-art game it is a disc of whole game pixels, solid in its middle and half see-through at its rim; in a painted game, a radial gradient. Smoke that rises from behind something and in front of something else is two emitters: its foot on the `front` layer, its plume on the `back` (Follow the Water's river smoke). |
| `anchor`, `threshold` | `"bright"`, 0-255 | `twinkle` and `flash` only: place them on the painting's bright pixels inside the region (local peaks brighter than `threshold` luminance, default 150). Preview the points first: they must land on stars or lights, not on a lit hull or a planet's rim; shape the region to leave those out. |
| `layer` | `"back"` or `"front"` | `back` (default): over the painting, behind sprites and the hero. `front`: in front of everything, like `view.foreground` (dust near the camera). |
| `when` | Condition[] | Only while these hold (snow after a flag, sparks while a cable is cut). It starts afresh, from `first`, each time it turns on. |
| `seed` | number | Fixes this emitter's randomness. Default: from the view id and its place in the list, so a view plays the same each time. |

Restraint makes it beautiful: a shooting star every 6-12 seconds, a dozen twinkles, a handful of faint motes. More reads as a screensaver and pulls the eye from the hotspots. Pixel-art games (`setting.pixel_art`) draw particles in whole game pixels on the game's own grid, hard-edged, with opacity in four steps; painted games draw soft glows at twice the picture's size, sharp at 1920x1080. Players who ask for reduced motion (`prefers-reduced-motion`) get no shooting stars, sparks or flashes, and half the twinkles and motes, held still. The canvas runs on `requestAnimationFrame` and stops while the tab is hidden.

An open sky, for example: a shooting star across the open sky at the upper left, the first 15 s in (after the opening fade), then every 6-12 s; the painted stars twinkle (`anchor: "bright"`); the night side's city lights shimmer warm and very faintly; a cloud at the terminator lights up now and then; six faint ice specks drift past in front.

---

## Secrets

`setting.secrets` (owner, Dec 21 2026: "the mystery is the point"): small combinations a player can find by playing curiously, named for the end card, so a replay is worth it. Eat every food in the jungle, hear every one of a neighbour's stories, live through three close shaves. The card says how many there are and which were found, never what the rest need: finding them is what people replay for (and compare notes on, in co-op and after).

```json
"secrets_label": "Bush lore",
"secrets": [
  { "id": "ate_everything", "title": "Ate everything she could",
    "when": [{ "type": "flag_is", "flag": "ate_zapote" }, { "type": "flag_is", "flag": "ate_palm_heart" }],
    "points": 2, "line": { "text": "That's the whole jungle menu.", "voice": "audio/voice/ate_all.mp3" } }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Unique among the secrets. The ids ever found are remembered in the browser across plays (`ae.secrets.<adventure id>`), so the card's About can say "Secrets found (best): 3 of 5". |
| `title` | string | yes | Its name on the toast and on the win card once found. Name the deed, never the recipe ("Ate everything she could", not "Eat the zapote, the palm heart and the fig"). |
| `when` | Condition[] | yes | Found the first time all of these hold, checked where events are (after every action, clock step and zone change). An empty list is never found. Read them from what the game already sets (flags, states, items): a secret needs no logic of its own. |
| `points` | number | no | Points on the secrets' own tally ("+3 points" on the card), never the score, `max_score` or the bonus line. |
| `line` | `{text, voice?}` | no | A line said as it is found, queued like an event's line. |
| `sound` | string | no | The chime (a file or a `setting.sounds` name). Default `setting.sounds.secret`, else a soft harp run. |

**Keep them off the winning route.** A secret the shortest win finds is found on every first play, so it is no secret. `route-check.mjs` replays `route.json` and prints the secrets it finds; with `metadata.lint.secrets_off_route: true` a secret found there fails the check (give a list of ids instead of `true` to let those stay on the route). Nor should a secret be the only way to something the card already counts (a keepsake), or repeat a count the card shows.

**What a player sees.** A `setting.status_line` text can count them during play with `{secrets}` and `{secrets_total}` (Tilly's chip). A quiet toast at the top ("✦ A secret: Ate everything she could", or "✦ Bush lore: …" with `secrets_label`, "(+2)" with points) and the chime. On the win card, under the score and bonus lines: "Secrets: 2 of 5 · +3 points", then a chip per secret: the found ones by title, the rest `???` (with `secrets_reveal: "titles"`, the unfound titles in dashed chips; with `"none"`, nothing at all). Never on a death card.

**Rules.**
- **Inconsequential.** No condition type reads a secret, so a secret never changes what can happen. The soft-lock search leaves `setting.secrets` out entirely (its state, its reads and its logic fingerprint), so adding or rewording secrets re-proves nothing.
- **Fair, never required.** Every secret is reachable by curious play, and never needed to win. The validator warns on a secret whose `flag_is` reads a flag nothing sets to that value (`secrets: … can never be found`), on duplicate ids, a missing title or an empty `when`, and on unknown keys in a secret.
- **State.** The found ids are part of the engine's snapshot: saved games, Undo, checkpoints and co-op carry them (the co-op state hash includes them, so every screen shows the same toast and tally). An Undo back past the find un-finds it; finding it again counts once.
- `route-check.mjs` notes which secrets the route happens to find ("secrets found on the route: 1 of 3"), never a failure. A secret the direct route finds is fine as the player's first taste; most should be off the route.

## Journal

Subtitles fade by themselves, so a line can be gone before it is read. The journal keeps every line shown this game (text, delivery style, the room and the game clock) so the player can read it again: ☰ → **Journal** in full-screen play, a **Journal** button under the message line in the framed layout, or the **J** key. Key lines come first, then everything else, newest first. Escape, J or a click outside closes it; the game clock (and so every patrol) waits while it is open.

```json
{ "type": "message", "text": "\"One: the spoon. Two: the tray at six. Three: the guard looks left. Four: you go.\"", "journal": true }
```

- `journal: true` on a `message` pins it (once per text; at most 50 pinned). Pin what the player needs later and can't get again: a plan, a code, directions, a one-time clue. Not every line.
- The log keeps the last 200 lines; a line repeated straight after itself in the same room is logged once.
- Undo and **Restart from checkpoint** roll the journal back with everything else, so it never remembers a future the player undid.
- `setting.journal: false` turns the feature off (no menu entry, no J key). Lines are still logged, harmlessly.

---

## Hints

> **Engine status:** the "?" button reads the per-view `hints` array ([View Hints](#view-hints)). The timed top-level `hints` form below is specified for a future timer-driven system and is not read by the engine yet.

Progressive help system. Hints unlock over time or by request.

```json
"hints": [
  {
    "id": "hint_1",
    "after_seconds": 60,
    "text": "Look carefully at the radiator...",
    "relates_to": "rusty_nail"
  },
  {
    "id": "hint_2",
    "after_seconds": 180,
    "conditions": [{ "type": "not_has_item", "item": "wire_cutters" }],
    "text": "That floorboard seems unsteady.",
    "relates_to": "floorboard"
  },
  {
    "id": "hint_3",
    "after_seconds": 300,
    "conditions": [{ "type": "has_item", "item": "torn_note_a" }, { "type": "has_item", "item": "torn_note_b" }],
    "text": "Those torn notes might fit together...",
    "relates_to": "combination"
  }
]
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | yes | Hint identifier. |
| `after_seconds` | number | yes | Available after this many seconds. |
| `conditions` | condition[] | no | Only show if these are true (avoids hinting at solved puzzles). |
| `text` | string | yes | The hint text. Suggestive, not explicit. |
| `relates_to` | string | no | Object/item/combination this hint relates to. |

---

## Solution Paths

Documented paths through the adventure. Used for validation and to guide AI generation.

```json
"solution_paths": [
  {
    "id": "main_path",
    "name": "The Quiet Escape",
    "description": "Patient, methodical path through the window.",
    "difficulty": "medium",
    "steps": [
      { "action": "hand chair (struggle free)", "noise": 45, "note": "Loud but necessary" },
      { "action": "hand radiator (get nail)", "noise": 5 },
      { "action": "hand bookshelf (get torn note A)", "noise": 5 },
      { "action": "hand painting (reveal safe)", "noise": 10 },
      { "action": "hand floorboard (reveal box)", "noise": 25 },
      { "action": "hand hidden box (get torn note B + wire cutters)", "noise": 8 },
      { "action": "combine torn notes (get code)", "noise": 0 },
      { "action": "solve safe lock (7-4-1-9)", "noise": 4 },
      { "action": "take scalpel", "noise": 2 },
      { "action": "use wire cutters on window", "noise": 25 },
      { "action": "hand window (escape!)", "noise": 10 }
    ],
    "total_noise_estimate": 139,
    "estimated_time_seconds": 480
  },
  {
    "id": "alternate_path",
    "name": "The Desperate Smash",
    "description": "Louder, faster, riskier — break through the wall.",
    "difficulty": "hard",
    "steps": [
      { "action": "hand chair (struggle free)", "noise": 45 },
      { "action": "hand radiator (detach pipe)", "noise": 35 },
      { "action": "use pipe on weak wall", "noise": 60 },
      { "action": "hand wall opening (escape!)", "noise": 15 }
    ],
    "total_noise_estimate": 155,
    "estimated_time_seconds": 180
  }
]
```

Solution paths serve three purposes:
1. **Validation**: The engine can verify that these paths are actually completable
2. **AI guidance**: An LLM generating an adventure should design at least one solution path
3. **Documentation**: Playtesters and players (after completion) can see intended solutions

---

## Validation Rules

A valid adventure must satisfy all of these. Two tools check a subset automatically: `node tools/validate-adventure.mjs <adventure.json>` (referential integrity, missing assets, duplicate keys, off-canvas anchors, hint order) and `node tools/softlock-search.mjs <adventure.json> --goal <expr>` (reachability and no dead ends, by exhaustive search with the real engine). The rest are not machine-checked yet.

### Referential Integrity
1. Every `item` referenced in any condition or effect exists in `items[]`
2. Every `object` referenced in any condition or effect exists in `objects[]`
3. Every `flag` referenced in any condition exists in `flags{}`
4. Every `view` referenced in `set_view` effects or widget `view` fields exists in `views[]`
5. Every `event` referenced in `trigger_event` effects exists in `events[]`
6. Combination `result` items exist in `items[]`
7. Combination source items exist in `items[]`

### Reachability
8. At least one `game_over` effect with `result: "win"` exists
9. At least one documented `solution_path` is completable from initial state
10. Every item referenced in conditions is obtainable (reachable through some interaction chain)
11. No dead ends: if an item is consumed (`remove_item`), it must not be required downstream

### Structural
12. At least one hiding spot exists (`hiding_spot: true`)
13. At least one phase has empty `starts_when` (initial phase)
14. Phase transitions don't create cycles
15. Puzzle widget solutions are valid for their type
16. All noise values are in range 0-100
17. Killer behavior parameters are positive numbers
18. `thoroughness` values are between 0.0 and 1.0

### Best Practices (warnings, not errors)
19. Every object should have at least a `look` interaction
20. Items should have at least one `examine` interaction
21. Total noise of the quietest solution path should be survivable given killer thresholds
22. Hints should cover the main puzzle chain
23. There should be at least 2 distinct solution approaches

---

## Design Patterns

30 proven patterns for creating great adventures. Drawn from classic point-and-click adventures AND adapted from horror, immersive sims, puzzle games, stealth games, real escape rooms, and narrative games. Every pattern is representable in the existing schema — no code changes needed.

A typical adventure uses 8-12 patterns from the 30. That's **over 30 million unique pattern combinations** (C(30,10) = 30,045,015) before accounting for theme, narrative, items, and killer personality. The design space is effectively infinite.

Organized into six categories: Structure, Item & Knowledge, Risk & Reward, Solution Design, Story & Choice, and Environment & Adaptation.

---

### Structure Patterns
*How puzzles connect to each other.*

#### Pattern 1: The Gateway Puzzle
The first puzzle should have no prerequisites. Let the player succeed immediately to build confidence. Zero conditions in `when`, simple reward in `then`.

> "Look at the radiator. There's a nail. Take the nail." — No items needed, no conditions, immediate reward.

#### Pattern 2: The Dependency Chain
A → B → C → D. Each step unlocks the next. The backbone of every good escape room. Each interaction's `when` conditions gate on the previous step's output (a flag, an item, an object state).

> Pry floorboard → find box → open box → get wire cutters → cut window mesh → escape.

#### Pattern 3: The Fork
Two independent puzzle branches that converge. Prevents the player from getting stuck on a single bottleneck. The convergence point has `all_of` conditions requiring both branches.

> Branch A: bookshelf → torn note A
> Branch B: floorboard → box → torn note B
> Converge: combine notes → safe code

#### Pattern 4: The Progressive Reveal
Each puzzle solved reveals more of the room or story, building momentum. Use `show_object` and `set_view` effects to open up the environment as the player progresses.

> Move painting → see safe. Open safe → get scalpel. Use scalpel on mattress → find journal. Read journal → learn the truth.

#### Pattern 5: The False Summit
Player thinks they can escape, then discovers one more obstacle. Use `advance_phase` to shift the game's tone at the moment of false hope.

> Cut the window mesh! Almost free! → Try to climb out → "The window frame is painted shut. You need something to pry it." → One more puzzle.

---

### Item & Knowledge Patterns
*What the player works with — objects, inventory, and information.*

#### Pattern 6: The Dual-Purpose Item
An item solves one puzzle AND carries a clue for another. Discovered through examination. The item's `examine` interactions set flags that unlock conditions elsewhere.

> Pick up key (to unlock a drawer). Examine key in inventory → "Stamped: 302." That number is the safe code.

#### Pattern 7: The Nested Secret
*Inspired by: The Room series*

A single object or item unfolds through layers of examination. Each layer is a separate `look` or `hand` interaction gated by a flag from the previous discovery. One object tells an entire story through progressive revelation.

> Examine the coat → find a pocket → reach inside → find a locket → open the locket → find a photograph → flip the photograph → read tiny text on the back.

**Schema implementation:** Sequential interactions on one item, each with `when` conditions checking flags set by the previous step. Or use `transform_item` to create progressively revealed versions of the item.

```json
{
  "verb": "hand",
  "when": [{ "type": "flag_is", "flag": "locket_found", "value": "true" },
           { "type": "flag_not", "flag": "locket_opened", "value": "true" }],
  "then": [
    { "type": "message", "text": "You pry the locket open. Inside: a tiny photograph." },
    { "type": "set_flag", "flag": "locket_opened", "value": "true" }
  ]
}
```

#### Pattern 8: The Knowledge Gate
*Inspired by: Myst, Outer Wilds*

Nothing physical blocks progress — only knowing the answer. You read a date on a calendar. You hear a name whispered through a vent. You find numbers scratched under a drawer. The combination lock was always interactable. The player carries knowledge, not keys.

This forces `look` and `talk` verbs to be as important as `use_item`. Clue interactions set flags purely for the player's benefit (showing messages). Puzzle widgets accept the solution directly without checking prerequisite flags — the gate is in the player's head.

> Three separate objects each reveal one digit of a combination when examined. The combination lock accepts the code immediately — no "has_item" or "flag_is" gating the puzzle widget.

#### Pattern 9: The Revelation Tool
*Inspired by: Real escape rooms (UV/blacklight)*

An item that when used on surfaces reveals hidden information. One item transforms the entire room into a second layer of puzzles. The player re-examines everything they've already seen. Doubles the interaction density of the whole adventure.

Every object that has hidden content gets an additional `use_item` interaction requiring the tool, with messages and flags revealing the hidden layer.

```json
{
  "verb": "use_item",
  "item": "uv_flashlight",
  "when": [{ "type": "object_state", "object": "poster", "state": "hanging" }],
  "then": [
    { "type": "message", "text": "Under the UV light, invisible ink glows on the poster: '7-4-1-9'" },
    { "type": "set_flag", "flag": "found_uv_code", "value": "true" }
  ]
}
```

**Design tip:** Don't overuse this. 3-5 objects with hidden content is ideal. If everything has a UV secret, the tool becomes tedious instead of exciting.

#### Pattern 10: The Cross-Reference Deduction
*Inspired by: Return of the Obra Dinn*

Three clues that individually mean nothing. The player synthesizes them mentally to derive the answer. No flag or condition connects them — the connection lives in the player's reasoning. This is the highest form of adventure game puzzle because it trusts the player's intelligence.

> A torn note reads "the third one." A row of seven colored switches on a panel. A faded photograph shows a hand pointing at the third switch from the left. The player synthesizes: flip the third switch. The puzzle widget just accepts the right answer.

**Schema implementation:** Clue objects have `look` interactions with descriptive messages. The puzzle widget (toggle_panel, combination_lock, keypad) has a fixed `solution`. No conditions connect the clues to the widget.

---

### Risk & Reward Patterns
*Tension with the killer — noise, evidence, time pressure.*

#### Pattern 11: The Noise Tradeoff
A loud solution vs. a quiet solution to the same puzzle. Risk vs. reward. Two interactions on the same object, gated by different conditions, with different `noise` values.

> Loud: Smash the glass case (noise: 40, instant, no items needed).
> Quiet: Pick the lock with the nail (noise: 5, requires the nail).

#### Pattern 12: The Evidence Gamble
Solving a puzzle leaves visible evidence. The killer notices on the next visit and adapts. The puzzle's effects set flags that appear in the killer's `evidence_flags` list.

> Open the safe → killer sees it on next visit → killer becomes more thorough.
> Alternative: close the safe after taking the item (extra interaction, but hides evidence).

**Design tip:** Give the player a way to hide evidence (close the safe, wipe fingerprints, move furniture back). This rewards careful play without punishing puzzle-solving.

#### Pattern 13: The Distraction Window
Intentionally trigger noise to create an opportunity. A high-noise interaction lures the killer, and a timed event (`delay_then`) fires during the killer's investigation, granting temporary access to something.

> Rattle the heating pipe (noise: 50) → killer comes to investigate → while they search, a `delay_then` event enables an interaction that's normally blocked by `killer_is: idle`.

#### Pattern 14: The Ticking Clock Decision
Two time-sensitive things happen at once. Player must choose which to pursue. Implemented with simultaneous events: one creating an opportunity (show_object, timed window) while another creates danger (killer approaching).

> The killer is coming AND a timed event is happening. Do you hide (safe) or rush to grab the item that just appeared (risky)?

#### Pattern 15: The Bait and Punish
*Inspired by: Resident Evil, survival horror*

Different from a Red Herring, which doesn't work. Bait and Punish **works** but costs dearly. The obvious solution is functional but punishing. The patient player who explores finds the better path.

Two interactions on the same object: one with no gating condition but high noise/consequences, and another gated by a preparation flag that achieves the same result quietly. List the gated one first: the engine takes the first match, so an unconditional interaction placed first would always win.

```json
{
  "verb": "hand",
  "when": [{ "type": "flag_is", "flag": "alarm_disabled", "value": "true" }],
  "then": [
    { "type": "add_item", "item": "key" },
    { "type": "message", "text": "You take the key. Silence." }
  ],
  "noise": 2
},
{
  "verb": "hand",
  "when": [],
  "then": [
    { "type": "add_item", "item": "key" },
    { "type": "add_noise", "amount": 45 },
    { "type": "message", "text": "You grab the key — and an alarm blares!" },
    { "type": "trigger_event", "event": "alarm_triggered" }
  ],
  "noise": 0
}
```

**Important:** Put the gated (quiet) interaction FIRST in the array so it matches before the ungated (loud) one. Interaction resolution takes the first match.

#### Pattern 16: The Sound Masking
*Inspired by: Hitman, Thief, stealth games*

Environmental noise covers the player's actions temporarily. Turn on the radio, start the washing machine, open the window during a thunderstorm. While the masking is active, noisy actions cost less.

Toggling a masking object sets a flag. Loud interactions have two entries: one gated by the masking flag with lower `add_noise`, one without. The masking device itself may add moderate noise when activated, and it may attract the killer's curiosity.

```json
{
  "verb": "hand",
  "when": [{ "type": "flag_is", "flag": "radio_playing", "value": "true" }],
  "then": [
    { "type": "message", "text": "You force the drawer open. The radio covers the sound." },
    { "type": "set_state", "object": "drawer", "state": "open" }
  ],
  "noise": 8
},
{
  "verb": "hand",
  "when": [],
  "then": [
    { "type": "message", "text": "You force the drawer open with a crack that echoes through the room." },
    { "type": "set_state", "object": "drawer", "state": "open" }
  ],
  "noise": 35
}
```

**Design tip:** Sound masking should be temporary (use a `delay_then` to clear the flag) and imperfect (the masking object itself adds some noise or triggers killer curiosity). A permanent noise nullifier removes tension.

#### Pattern 17: The Trap Setting
*Inspired by: Hitman, Home Alone, stealth games*

The player rigs the environment against the killer before a visit. `use_item` on environmental objects sets flags that the killer's `on_visit_effects` or `special_behaviors` check. When the killer arrives and triggers on-visit logic, the trap fires.

> Balance a bucket on the door. Scatter broken glass on the stairs. Rig the light switch to short-circuit. The killer is delayed, disoriented, or forced to retreat.

```json
{
  "verb": "use_item",
  "item": "bucket_of_water",
  "when": [{ "type": "object_state", "object": "door", "state": "closed" }],
  "then": [
    { "type": "remove_item", "item": "bucket_of_water" },
    { "type": "set_flag", "flag": "door_trap_set", "value": "true" },
    { "type": "message", "text": "You balance the bucket on top of the door. Crude, but effective." }
  ],
  "noise": 8
}
```

Then in `killer.special_behaviors`:
```json
{
  "id": "door_trap",
  "trigger": { "type": "flag_is", "flag": "door_trap_set", "value": "true" },
  "effect": "distracted",
  "duration_seconds": 15,
  "description": "The bucket crashes down. The killer stumbles, cursing.",
  "on_trigger_effects": [
    { "type": "set_flag", "flag": "door_trap_set", "value": "false" },
    { "type": "message", "text": "CRASH! The bucket dumps water on the killer. You hear swearing and stumbling." }
  ]
}
```

---

### Solution Design Patterns
*How individual puzzles are structured and solved.*

#### Pattern 18: The Red Herring
An item or approach that seems right but fails with an informative message. The failure teaches the player something about what they actually need. A `use_item` interaction that doesn't solve the puzzle but gives a clue.

> Use scalpel on wire mesh → "The blade snaps against the wire. Too delicate for this." Player learns they need a heavier cutting tool.

#### Pattern 19: The Emergent Combination
*Inspired by: Deus Ex, Dishonored, Prey (immersive sims)*

Two individually simple mechanics combine for a solution the player feels like they discovered. Each item has an obvious intended use, but a clever player notices they can interact in an unexpected way that the adventure designer actually planned for.

Multiple `use_item` entries on the same object, gated by different items. The "emergent" path is quieter, faster, or more elegant.

> Oil can has an obvious use (lubricate a hinge). Lighter has an obvious use (read in a dark vent). But use oil can on the boarded window, then use lighter on the oiled boards — they burn away silently, creating an escape route the crowbar couldn't open.

**Design tip:** Make both items have obvious "primary" uses so the combination feels discovered, not prescribed.

#### Pattern 20: The Multi-Path Solution
*Inspired by: Deus Ex, Dishonored, Prey (immersive sims)*

Same locked cabinet. Path A: find the key (quiet, requires exploration). Path B: pry it open with the crowbar (loud, fast). Path C: dissolve the hinges with acid (medium noise, consumes the acid you might need later). Not just "alternate solutions" vaguely — a deliberate design where each path has meaningfully different costs.

Multiple interaction entries on one object, each gated by different items, each with different `noise` values, `remove_item` effects, and downstream consequences.

**Design tip:** At least one path should be achievable with items from the Gateway Puzzle, so no player is permanently stuck.

#### Pattern 21: The Rule Subversion
*Inspired by: Baba Is You*

The player attacks the constraint itself instead of satisfying it. The sign says "Door opens at midnight" — the clever path isn't waiting for midnight but *changing the clock to read midnight*. The lock says "Requires 4-digit code" — the clever path is unscrewing the lock's housing.

The constraining object (clock, lock housing, sign) has its own `hand` or `use_item` interactions that modify conditions other objects check.

> A timed door mechanism reads the clock on the wall. The player manipulates the clock's state → the door's `object_state` condition is now met.

```json
{
  "verb": "hand",
  "when": [{ "type": "object_state", "object": "wall_clock", "state": "default" }],
  "then": [
    { "type": "set_state", "object": "wall_clock", "state": "midnight" },
    { "type": "message", "text": "You spin the clock hands to midnight. Something clicks in the walls." }
  ],
  "noise": 5
}
```

#### Pattern 22: The Machine World
*Inspired by: Myst*

An environmental puzzle with multiple interacting controls. A panel with dials, switches, and a lever. Set the controls based on clues found elsewhere, then activate. Wrong settings generate noise.

Implemented as a combination of puzzle widgets (dials, toggle panels) with a master activation object that checks their states.

> A ventilation control panel with 3 dials and a master switch. Each dial must match a number found elsewhere. Wrong combination = loud buzzer (noise: 20). Right combination = vent opens, revealing a hidden passage.

#### Pattern 23: The Power Routing
*Inspired by: Myst*

The room has limited power. A fuse box with three slots and five devices. The computer needs power to display the code. The UV light needs power to reveal hidden writing. The ventilation fan needs power to clear smoke from a blocked view. You can't run them all.

A toggle_panel puzzle widget or multi-state object represents the fuse box. Each configuration sets flags that device objects check. Different puzzles require different devices powered.

```json
{
  "id": "fuse_box",
  "widget_type": "toggle_panel",
  "config": {
    "num_switches": 5,
    "labels": ["Computer", "UV Lamp", "Vent Fan", "Camera", "Radio"],
    "max_active": 3,
    "solution": null
  },
  "on_change": [
    { "type": "conditional_effect",
      "when": [{ "type": "flag_is", "flag": "fuse_computer", "value": "on" }],
      "then": [{ "type": "set_state", "object": "computer", "state": "powered" }],
      "else": [{ "type": "set_state", "object": "computer", "state": "dead" }]
    }
  ]
}
```

**Note:** Power Routing uses toggle_panel without a single "solution" — the puzzle is figuring out which *combination* of powered devices you need at each stage of the escape.

#### Pattern 24: The Perspective Alignment
*Inspired by: The Witness*

Scattered marks on a wall look random from the main room view. But from a specific closeup view (look through a keyhole, peer through a grate, stand at a window), they align into a readable symbol, number, or map.

The marks exist as decorative objects in the main view (look → "Random scratches on the wall"). A specific view has a `look` interaction on an "aligned_marks" object that reveals the pattern and sets a flag.

> Scratches visible in the main view. Switch to `keyhole_view` → look at `aligned_scratches` → "From this angle, the scratches form a clear number: 47." → `set_flag: keyhole_code = 47`.

**Design tip:** This makes the views system a puzzle mechanic, not just navigation. The answer was always visible — the player just needed the right vantage point.

---

### Story & Choice Patterns
*Narrative structure and meaningful decisions.*

#### Pattern 25: The Moral Fork
*Inspired by: Telltale, Undertale*

A genuine branching choice with mutually exclusive outcomes. The choice interaction sets an exclusive flag. Downstream puzzles have entirely different interaction chains gated by which flag was set. Multiple `win_conditions` with different `flags_required` provide different endings.

> You find another captive chained in the closet. Free them — they help with a puzzle but take a tool you need, forcing a harder path. Or leave them — you keep all your items but miss their knowledge, and the ending reflects your choice.

**Design tip:** Both branches should lead to viable solutions. The fork is about *how* you escape and *who you are when you do*, not about one path being "correct."

#### Pattern 26: The Accomplice
*Inspired by: Adventure games, real escape rooms*

An NPC the player can't see but can interact with through a barrier: a voice through the wall, a hand under the door, someone on a phone that crackles to life. `talk` exchanges information, `use_item` passes objects through gaps.

An object represents the NPC/barrier. `talk` interactions give conditional dialogue based on trust/relationship flags. `use_item` passes items (`remove_item` + `set_flag` + `add_item` of what they return). Progressive trust unlocks better help.

```json
{
  "verb": "talk",
  "when": [{ "type": "flag_is", "flag": "ally_trust", "value": "high" }],
  "then": [
    { "type": "message", "text": "\"Listen — there's a loose brick behind the painting. That's where he hides the spare key.\"" },
    { "type": "set_flag", "flag": "knows_brick_secret", "value": "true" }
  ],
  "noise": 5
},
{
  "verb": "use_item",
  "item": "water_bottle",
  "when": [],
  "then": [
    { "type": "remove_item", "item": "water_bottle" },
    { "type": "set_flag", "flag": "ally_trust", "value": "high" },
    { "type": "message", "text": "You slide the water bottle under the door. \"Thank you... thank you. I'll tell you what I know.\"" }
  ],
  "noise": 3
}
```

#### Pattern 27: The Point of No Return
*Inspired by: Resident Evil, survival horror*

An irreversible action the player knows is permanent and must commit to. The tension isn't the puzzle but the decision to commit. Rewards players who prepare (extract information before destroying the source).

> Break the glass case to get the fire extinguisher — but cold air rushes in and a temperature timer starts. Burn the letter to create smoke that triggers sprinklers — but the letter had a code you might need. Pour acid on the lock — it dissolves, but so does the acid.

**Schema implementation:** An interaction that `remove_item` consumes a key resource, `set_state` changes something permanently (no reverse interaction exists), or `advance_phase` shifts the game irreversibly. The "preparation" step is examining the source object first (`look` to memorize the code before burning the letter).

**Design tip:** Always telegraph irreversibility. The `look` interaction should hint: "The acid would dissolve the lock... and everything else it touches." The player should feel informed, not ambushed.

---

### Environment & Adaptation Patterns
*The room changes around you. The killer fights back.*

#### Pattern 28: The Camouflage
*Adventure Engine-unique*

Actively hide evidence of your escape progress. After opening the safe, close it again. After cutting the wire mesh, hang a towel over the window. After prying up the floorboard, push the rug back over it. Extra interactions that produce zero puzzle progress but clear evidence flags so the killer doesn't escalate on the next visit.

Speed-runners skip it and gamble. Cautious players spend the extra clicks and stay safer. This rewards methodical, careful play.

*Schema: Additional `hand` interactions on solved objects that `set_state` to a "looks normal" variant and `set_flag` to clear flags from the killer's `evidence_flags` list.*

```json
{
  "verb": "hand",
  "when": [{ "type": "object_state", "object": "safe", "state": "open_empty" }],
  "then": [
    { "type": "set_state", "object": "safe", "state": "closed" },
    { "type": "set_flag", "flag": "safe_opened", "value": "false" },
    { "type": "message", "text": "You swing the safe door closed. From outside, it looks untouched." }
  ],
  "noise": 3
}
```

**Design tip:** Not every puzzle should be concealable. Let the player choose which evidence to hide and which to gamble on. The strategic choice is the fun part.

#### Pattern 29: The Echo
*Inspired by: Myst, Day of the Tentacle*

An action in one view produces an observable effect in another. Bang on the pipes in the main room → water pressure gauge changes in the bathroom closeup. Flip a breaker in the fuse box view → a device powers on in the main room. The player must explore multiple views to understand spatial cause-and-effect.

Different from the Machine World (a single panel with co-located controls). The Echo is about understanding how physically separated spaces connect through hidden systems.

*Schema: An interaction in one view's object sets flags or states on objects in another view. The player must `set_view` to observe results and map the connections.*

```json
{
  "verb": "hand",
  "when": [{ "type": "object_state", "object": "pipe_valve", "state": "closed" },
           { "type": "view_is", "view": "main" }],
  "then": [
    { "type": "set_state", "object": "pipe_valve", "state": "open" },
    { "type": "set_state", "object": "bathroom_faucet", "state": "running" },
    { "type": "set_flag", "flag": "water_flowing", "value": "true" },
    { "type": "message", "text": "You wrench the valve open. Water gurgles through the pipes behind the wall." }
  ],
  "noise": 12
}
```

The player only sees the faucet running when they visit the bathroom view — and only then do they understand the connection.

#### Pattern 30: The Decay Clock
*Adventure Engine-unique*

Puzzles get harder over time because the killer actively interferes via `on_visit_effects`. Early in the game, the window has thin wire mesh — one tool cuts it. But if the killer visits and notices, they board it up. Now you need a crowbar AND the wire cutters. Wait longer and the killer adds a padlock. Same escape route, three steps instead of one.

This creates urgency without an explicit timer. The player who explores early and acts decisively faces easier puzzles. The player who hesitates faces the killer's escalating countermeasures.

*Schema: `on_visit_effects` conditionally escalate obstacles. The same object has different interaction chains depending on which state the killer has pushed it to.*

```json
"on_visit_effects": [
  {
    "conditions": [{ "type": "object_state", "object": "window", "state": "cut" }],
    "effects": [
      { "type": "set_state", "object": "window", "state": "boarded" },
      { "type": "message", "text": "You hear hammering. The killer is boarding up the window." }
    ]
  },
  {
    "conditions": [{ "type": "object_state", "object": "window", "state": "boarded" }],
    "effects": [
      { "type": "set_state", "object": "window", "state": "boarded_and_padlocked" },
      { "type": "show_object", "object": "window_padlock" },
      { "type": "message", "text": "Metal clicking. The killer has padlocked the boards over the window." }
    ]
  }
]
```

**Design tip:** The hardest version of the puzzle should still be solvable — just require more steps or items. Never make a puzzle impossible through decay. The Decay Clock punishes delay, not failure.

---

## Complete Example

Three complete, playable adventures show these features in use. Each has a `scripts/build_adventure.py` (or build scripts) that writes its `adventure.json`:

- **Tilly and the Attic Door** (`adventures/tilly-and-the-attic-door/`): one gentle room, no deaths. `simple_verbs`, a colour keypad with a `reference` picture, `play_pose` for every physical action, `talk_overlay` mouths, `fallbacks`, a voiced spoken opening and a win with an `image`.
- **Blackmarsh Supermax** (`adventures/blackmarsh/`): a pixel-art prison break in four rooms. `pixel_art`, a day loop on flags with `status_line`, `exit_hints`, portraits, a camera `cycles` sweep, `start_hiding` with a pose, `fade_to_black`, deep item combinations, milestone soft-lock proofs. Learner's map: `FEATURES.md`.
- **Follow the Water** (`adventures/follow-the-water/`): fifteen screens of jungle in 480x270 pixel art. Water and Energy `meters`, `traverse` crossings with a `tether`, wearables carried in her hand, creatures that come and go (object `enter`/`leave`), `walk_area.footsteps` by floor, particles, a three-scene narrated opening and thirteen warned deaths each staged on her own sets. Learner's map: `FEATURES.md`.

For a small one to read end to end, see the agent guide's reference one-room escape: `.claude/skills/adventure-builder/examples/snowbound-observatory/adventure.json`.

---

## Intro Cinematic

`setting.intro_scenes` plays an animated opening before the game: painted scenes with sprites, glowing lights, particles, a slow camera, narration lines (with optional voice clips), music and sound. It replaces `intro_text` when both exist. The game proper waits for it: the first phase's `on_enter` (its lines, voices and music cues) begins when the intro ends or is skipped, never underneath it (with a `setting.prologue`, when the prologue ends). The opening's music is handed to the game as it ends: the first room's music comes in under it while it fades out over about 4 s, and when the room plays the same piece it simply carries on, so the hand-off to the hero's first lines has no gap and no cut (unclaimed, with no music in the first room, it fades out on its own). The player clicks (or presses Space/Enter) to move to the next line and can skip the whole intro at any time. Coordinates are the usual 960x720 space; sprites are anchored by their feet (bottom-centre). In a pixel-art game (`setting.pixel_art`) the intro and cutscenes draw every picture and sprite nearest-neighbour (never smoothed), and their particles in whole game pixels on the game's grid, as the rooms are.

```json
"intro_scenes": [
  {
    "background": "intro/backgrounds/intro_taken.webp",
    "music": "intro/audio/music_dread.mp3",
    "sound": "intro/audio/rumble.mp3",
    "camera": { "from": { "zoom": 1.0 }, "to": { "zoom": 1.14, "y": -60 }, "seconds": 11 },
    "sprites": [
      { "file": "intro/sprites/eva_float_v3.png", "frame_width": 300, "frame_height": 300, "columns": 2, "frame_rate": 2,
        "scale": 0.3, "at": [560, 720], "move": { "to": [575, 170], "scale": 0.08, "seconds": 9 }, "spin": 150 }
    ],
    "ambient_lighting": { "lights": [ { "x": 0.5, "y": 0.13, "radius": 0.3, "color": [230, 255, 170], "alpha": 0.35, "pulse_speed": 0.8, "pulse_amount": 0.25 } ] },
    "effects": [ { "type": "particles", "motion": "rise", "area": [360, 130, 260, 590], "count": 60, "color": [240, 255, 200] } ],
    "lines": [
      { "text": "It did not attack. It harvested.", "voice": "intro/audio/v2/harvest.mp3" },
      { "text": "Outrider, respond. Outrider—", "style": "radio", "static": 0.85 }
    ],
    "hold": 10,
    "transition": "flash"
  }
]
```

**Scene fields**

| Field | Type | Meaning |
|-------|------|---------|
| `background` | string | Painting (any 16:9 size, cover-fitted). Omit for a black card: lines are then shown large and centred. |
| `feed` | `{view, filter?, label?, sprites?}` | Cutscenes: instead of a painting, a room of the game **live** through the CCTV look (see A cutscene on the monitors, under Cutscenes). |
| `camera` | `{from, to, seconds, delay?}` | `zoom` (1 = whole picture) and `x`/`y` offsets in 960x720 units, eased from `from` to `to`. `delay` holds it at `from` that many seconds first, so a push-in can be kept for the last moment of a scene (Follow the Water's crash: held near 1.06, then 1.06 to 1.3 in the last 1.5 s into the flash). The player never shows past the painting: zoom stays at 1 or more and a pan is clamped to `480*(1-1/zoom)` across and `360*(1-1/zoom)` up or down (less while a `shake` runs, which also zooms in by `amount/360` to hide it). Keep moves inside those limits so what you write is what plays. |
| `sprites` | IntroSprite[] | Animated figures (below). Drawn pixel-crisp. |
| `ambient_lighting` | AmbientLighting | Same format as views: pulsing glows (veins, beams, lamps). |
| `effects` | IntroEffect[] | Procedural effects (below). |
| `lines` | IntroLine[] | Shown one after another at the bottom of the screen. |
| `sound` / `loop` | string | A one-shot sound when the scene starts; a sound looped while it lasts (a loop the next scene also uses carries on without a restart). When the scene ends its sounds fade out instead of bleeding into the next one. |
| `loop_volume` | number | The `loop` sound's volume, 0..1, default 0.7 (ducked a little under voices). Give a room bed mastered for the rooms a lower one (about 0.35) so it sits as it does in play; `advkit/audio.py --check` measures it at this gain. A loop carried on into the next scene takes that scene's `loop_volume`. |
| `sounds` | IntroSound[] | More sounds on cues: `{ file, cue?, delay?, volume?, loop? }`. |
| `music` | string \| null | A file crossfades to that track (the same file keeps playing across scenes), `null` fades the music out, omitted keeps what is playing. |
| `music_loop` | boolean | `false` plays the track once: a scored cue that builds to an ending. Default true. |
| `music_volume` | number | 0..1, default 0.5. |
| `hold` | number | Minimum seconds on screen; the scene also lasts until its lines are done. |
| `tail` | number | Seconds to stay after the last line is done, before the transition. Default 1. |
| `black` | boolean | A deliberate pause: the scene is `hold` seconds of black and silence (no background, no lines). The validator otherwise warns about a black scene with no lines and no sound. |
| `title_card` | string | The adventure's title, large and gold, fading up, holding and fading down over 5 s (give the scene `hold` 5 or more). Use it to place the title after a dramatic opening beat, with `setting.intro_title: false` so it doesn't also play before the intro. |
| `fade_in` | number | Seconds the scene takes to fade in. Default 0.7 (1 after a flash); the first scene fades in slowly out of black (3.5 s). Give its first line a `pause` of about 3 s so the picture is established before anyone speaks. |
| `transition` | `fade` \| `cut` \| `flash` \| `dissolve` | How it hands over to the next scene. Default `fade` (through black). `dissolve` cross-fades the next scene in over this one's last frame, never through black, as a film dissolves (best on a match: smoke out of the trees into the smoke off the cowling); the next scene starts at once, so its sprites and lines begin under the dissolve. On the last scene, `cut` lands straight on the first room (draw the scene on that room's picture): the wake-up then starts from the room, with no black hold or fade, unless a `setting.prologue` comes between. |
| `transition_seconds` | number | How long a `dissolve` takes. Default 1.6. |

**IntroLine**: `text` (use `\n` for line breaks), `voice` (an audio clip; the line lasts as long as the clip, otherwise 0.06 s per character, at least 3 s), `style` (`narration` gold serif, the default; `radio`, a transmission in italic monospace marked RADIO whose voice gets a band-pass filter, crackle and, above 0.45, dropouts; `card`, large and centred), `static` (radio only, 0 clean to 1 barely there, default 0.3), `pause` (seconds of silence before the line, default 0.4; the dark caption band under the words stays up through a pause of 2.5 s or less, so only the words fade between a scene's lines, and fades through a longer one), `volume` (how loud the voice plays, 0 to 1, default 1: bring a narrator down under the opening's music without re-mastering the clip).

**IntroSprite**: `file`, `frame_width`, `frame_height`, `columns`, `row` (default 0), `frames` (column order, e.g. `[0,0,0,1,0,0,2]` for an idle made of edits), `frame_rate`, `loop` (default true), `scale` (same meaning as object sprites), `at` (feet, `[x, y]`), `move` (`{to, scale?, size?, seconds, delay?}`, eased), `size` and `sizes` (the figure drawn with its nearest drawn size, as a sprite set's: [Size and perspective](#size-and-perspective)), `bob` (`{amount, period}`: floating), `rotate` (fixed degrees, e.g. -90 to lay a figure down), `spin` (degrees per second, about the sprite's centre), `flip`, `cue` (when its clock starts: `"start"`, `"line:N"` when line N appears, 1-based, or `"end"` when the last line is done; `delay`, `until`, `move` and `spin` count from it), `until_cue` (fade it out once that cue is reached), `delay`/`until` (seconds after its cue), `fade` (in/out seconds, default 0.4), `opacity`, `filter` (a CSS filter such as `"sepia(0.8) brightness(0.8)"` to sit a figure inside coloured fluid).

**IntroEffect** (areas are `[x, y, width, height]`):

| `type` | Fields | Use |
|--------|--------|-----|
| `particles` (an emitter) | `kind` and every field of a room's `view.particles` emitter (Ambient Particles), plus `delay` and `cue` | The rooms' particle system in a scene: the same drawer, so smoke, motes and sparks look in the opening as they do in the room it cuts to (`shape: "puff"`, `grow`, `first`, `sway`, `layer`: `back` behind the scene's sprites, `front` in front). A scene has no state, so `when` and `anchor`/`threshold` are not read: the validator calls them unknown keys on an intro emitter. An effect with `kind` is this form; one with `motion` is the older one below. Follow the Water's valley crash smoke: `{"type": "particles", "kind": "drift", "region": {…}, "angle": -90, "shape": "puff", "grow": 2.0, "first": 0, "delay": 30.0}`. |
| `particles` (older) | `motion` (`rise`, `fall`, `drift`, `twinkle`), `area`, `count`, `color`, `size`, `alpha`, `speed`, `delay`, `fade_in`, `grow`, `until`, `fade_out` | Bubbles, motes in a beam, floating debris, twinkling stars. They are at full spread the moment their delay comes unless they ramp in: `fade_in` (seconds) fades the whole effect up from nothing; `grow` (seconds) bears the particles one by one over that time, each starting from the emitter (a `rise` from the area's bottom, a `fall` from its top), so smoke builds after a crash instead of appearing at once. `until` (seconds into the scene, or after its `cue`, like `sparks`) stops the effect, and `fade_out` (seconds) eases it down before then: the spray dies with the ship (the Marguerite's strike: `"until": 8.4, "fade_out": 0.8`) |
| `shade` | `color`, `from`, `to`, `seconds`, `direction` (`down`, `up`, `none`), `area`, `delay` | Darken part of the picture over time (stars going out) |
| `backdrop` | `image`, `from`, `to`, `seconds`, `delay` | Cross-fade a second painting over the background, under the camera (the same view with the stars gone). |
| `stars_out` | `area`, `count`, `seconds`, `from` (`right`, `left`, `top`), `size`, `color`, `delay` | Stars that wink out one by one in a front crossing the area, each flaring briefly before it dies: something vast sliding between you and them. Drawn behind the sprites; pair it with a `shade`. |
| `sweep` | `area`, `color`, `period`, `alpha`, `delay` | A scanning line moving up and down |
| `sparks` | `at`, `color`, `every`, `delay`, `until` | Bursts of sparks from a point (a tool at work) |
| `shake` | `amount`, `delay`, `until` | Camera shake |
| `rope` | `from`, `to` or `to_sprite` (+ `offset` in sprite pixels), `sag`, `color`, `width` | A sagging tether or cable; with `to_sprite` it follows that sprite as it bobs |

Every effect also takes `cue`.

**Cue everything to the voices.** Lines last as long as their clips, so a pose change or an effect timed in fixed seconds drifts out of step as soon as a clip is re-recorded. Put it on a cue instead: a hero can keep working while a radio says all is well (`until_cue: "line:2"`), the stars die during that line (`cue: "line:2"`), and he looks up in alarm when it ends (`cue: "end"`).

**The mix.** Voices play at full volume; music and loops duck under them (music to 40%, loops to 70%) and recover slowly between lines; one-shot sounds play as authored. Master the files so voices are clearly the loudest: `advkit.audio.master` gains every clip to a loudness target (voices -16 LUFS, events -20 to -26, beds -27 to -30). Nothing from the rooms (ambient audio, music) plays during the intro.

**The platform standard** (owner, Dec 19 2026; agent guide → The Opening Cinematic): 20-30 s, two or three scenes joined by `dissolve` (or a matching `cut`), 3-6 short lines of back story read by the platform's one narrator (narration lines with a `voice` once recorded), ending on the first room. `validate-adventure.mjs --showcase` prints it as the opening row.

**Making one**: paint the establishing shot first, then make later shots as edits of it (the same recipe as rooms that belong together, ART_GUIDE → "Case Study: The Vent Maze"); paint the space where a figure goes empty and add the figure as a sprite; animate sprites as one base frame plus edits (ART_GUIDE → "Idle animations"). The validator checks every intro file and sprite field. Follow the Water's opening (three scenes) is the worked example; `tools/playthrough/intro.cjs` tests any opening against its `setting.intro_scenes` in the browser.

### Credits

`metadata.credits` (string, optional) is a short credits line shown on the adventure's main-menu card, e.g. `"Voices and sound effects by ElevenLabs (elevenlabs.io)"`. Use it for any third-party service or asset whose terms require visible attribution.

## Cutscenes and a playable prologue

A cutscene is a cinematic in the intro's format (scenes with backgrounds, sprites, lights, effects, lines, voices, sounds and music) that plays in the middle of the game. Name it under `setting.cutscenes` and start it with the `play_cutscene` effect from any interaction, event or `delay_then`. It plays full screen (the rooms' ambience, music and clock wait), the player can click through lines or skip it, and when it ends its `then` effects apply.

```json
"cutscenes": {
  "abduction": [
    { "background": "intro/backgrounds/intro_shadow.webp", "sound": "intro/audio/v2/stars_out.mp3",
      "lines": [ { "text": "\u201cControl. The stars.\u201d", "voice": "intro/audio/v2/p5.mp3" },
                 { "text": "Outrider, long-range is showing something...", "voice": "intro/audio/v2/c3.mp3", "style": "radio", "static": 0.6 } ] }
  ]
}
...
{ "type": "play_cutscene", "cutscene": "abduction", "wake": true,
  "then": [ { "type": "set_view", "view": "act1_stasis_hold", "sound": null } ] }
```

A cutscene has no title card (that is only for the intro). Without `wake`, play returns to the game where `then` leaves it.

### A cutscene on the monitors (`feed`)

A scene with `feed` instead of `background` shows a room of the game live, as a security camera sees it: that room's painting, its sprite objects that show now and any patrol walking through it, under the CCTV grade (the same picture as `view.cctv` and `object.screen_feed`). The scene's own `sprites` (someone walking through the room), effects, lights, lines, voices and sounds are drawn and played over it as in any scene, and its lines show as subtitles, not a black card. Because it is the room itself, it stays in step when the room's painting or sprites change: no graded still to keep up to date.

| Field | Type | Meaning |
|-------|------|---------|
| `view` | string | The room the camera watches (a view id; the validator checks it). |
| `filter` | string | The grade, a CSS filter. Default the CCTV green: `grayscale(1) sepia(1) hue-rotate(75deg) saturate(2.4) brightness(0.8) contrast(1.25)`. |
| `label` | string | A camera caption in the top-left corner (`"CAM 2 · STASIS HOLD"`). |
| `sprites` | boolean | `false` shows the painting only, without the room's own sprites and patrols. Default `true`. |

```json
"cutscenes": { "curator_glimpse": [
  { "feed": { "view": "act1_stasis_hold", "label": "CAM 2 · STASIS HOLD" }, "hold": 13, "sound": "intro/audio/radio_squelch.mp3",
    "sprites": [ { "file": "sprites/curator.png", "frame_width": 214, "frame_height": 568, "columns": 13, "frame_rate": 2, "scale": 0.44,
                   "at": [480, 655], "move": { "to": [300, 660], "seconds": 3.2 }, "flip": true, "cue": "line:2",
                   "filter": "grayscale(1) sepia(1) hue-rotate(75deg) saturate(2.4) brightness(0.8) contrast(1.25)" } ],
    "lines": [ { "text": "Huh? The monitors just woke up... That's the room I woke up in.", "voice": "audio/voice/glimpse_1.mp3" } ] }
] }
```
Give the scene's own sprites the grade too (their `filter`), so a figure walking through the feed looks filmed with the room. Meant for cutscenes: in the intro the game has not started yet.

### A playable prologue

`setting.prologue: { "view": "..." }` makes the opening playable. The flow is:

1. The intro cinematic (`intro_scenes`). End it on the same picture as the prologue's first view, so the cut into play feels seamless.
2. The game starts in `prologue.view`, not `initial_view`, with a short fade up and no wake-up. The clock is stopped (patrols wait), and a **Skip intro** button in the title bar (label: `skip_label`) jumps straight to `initial_view` and the wake-up.
3. The prologue is ordinary views, objects and interactions. Use `on_enter` with a flag guard for the opening radio call, and voiced `message` effects with `style` for dialogue.
4. A `play_cutscene` with `wake: true` ends it. The cutscene plays, its `then` effects move the player into the game, and the wake-up staging (`setting.wake`: black, the eyes opening, `sounds.intro_voice`, standing up) follows.
5. The first phase's `on_enter` (its opening message) runs when the game proper begins: at the wake-up, not at load.

Skipping the intro cinematic (its skip button or Escape) lands in the prologue, as if the cinematic had ended (a fade up from the skip's black); the prologue's own **Skip intro** skips the prologue. `?skipIntro`, `?view` and `?dev` skip both.

**Teaching in the prologue.** Give tutorial tips `prologue: "only"` and a `when` naming the prologue's views, so they teach the verbs where they are needed (right-click on the spacewalk, Move to drift, Hand on the panel, Look inside). Repeat the basics as `prologue: "if_skipped"` tips for players who skip. Give the in-game tips a `when` that keeps them out of the prologue's views (`not_in_view`).

**Follow the Water's opening** (about 40 seconds; its `scripts/build_adventure.py` writes it): Flores at dawn as the Cub takes off with the mail, the valley where it goes down, then the smoke dissolving into the crash room, six narrator lines over them; she wakes under the wing and the first room is playable.

