# The Harvest: the revamp (Dec 16 2026)

The owner asked for The Harvest to be evaluated against the latest conventions and then revamped. That means a more fun, more hand-made first floor, and the vent maze rebuilt "the way I had imagined it": the Outer Ducts, the complicated middle of the Gut, and the Purge Core, with our own spin. It keeps the spirit of a parasite living on the living ship, a parasite we end up helping, and it uses the methods of Follow the Water and the Marguerite. The budget is $5 of Gemini pictures and no ElevenLabs credits.

This page holds the evaluation (panel round 15), the proposals, the new maze's design and the build plan. Whoever builds a part reads its section here; the section is the contract.

---

## 1. Evaluation: panel round 15 (the whole game), red, 6.89

The full review is in `reviews/the-harvest/round-15.json`. One agent played the nine personas in turn.

| Persona | Score | In one line |
|---|---|---|
| Critic | 7.4 | The first floor is confident; the second half is filler and an ending that apologises for not existing |
| Adventure Veteran | 7.2 | A fixed-compass grid with a scratched map is a museum piece; the painted rooms are where the game is |
| Casual Player | 6.6 | Lost in five minutes, killed by a Warden before I knew what one was |
| Builder | 6.8 | The first floor is a clean generator; the maze is a grid search plus a story patch nobody could rebuild from the docs |
| Art and Sound | 7.2 | Lovely maze paintings drowned in identical duct frames; the hero changes suit, size and light between screens |
| AI Agent | 7.0 | The maze is the thing an agent couldn't redo; the new one should be the guide's model for a section in zones |
| AI Skeptic | 6.8 | 160 near-identical screens with templated lines: exactly what an anti-AI reviewer screenshots |
| Game Designer | 6.4 | The engagement curve collapses after the vent; the colony's asks pay off in nothing the player sees |
| Film Director | 6.6 | The eye in the grate is the last composed shot; the climax and the ending are captions over stills |

What the checks say (validator `--showcase`, act1, Dec 16): 0 errors and 33 warnings. Four showcase checklist rows fail, all in the maze or the ending:

- a Hand on a sick Vesk that only says a line;
- the win has no title or voiced first-person line;
- he never walks out;
- 176 walking views have no floor mask.

The warnings, all in the maze:

- six patrols kill on the first catch;
- two of them warn under 6 s;
- 45 rooms a patrol sweeps have no hint for when it is near;
- the hero is lit wrong in 17 views;
- 13 stand spots are too far from what he uses;
- 7 phrases are repeated as tics;
- 4 lines are shadowed.

The tour (`playthrough-out` screenshots in the round file) shows the hero at three sizes and in two suits across the Junction, the Warren and the Purge Heart.

**What holds:** the opening (a playable spacewalk and the abduction), the first floor (round 14: 8.41, Veteran and Casual ready), the painted maze rooms one by one, and the Keth-Vari.

**What has to change:** the 180-screen generated maze, the ending, and the first floor's lack of a living face besides the Keth-Vari.

---

## 2. The first floor: more fun, more hand-made

Three ideas were weighed (an NPC, variation, a set piece). We build two of them, because both use art we already own and neither touches the puzzle chain the proof rests on:

1. **Tally, the Cataloguer (an NPC with a running gag).** The cataloguer robot already stands in the Stasis Hold (`sprites/cataloguer_robot.png`, four frames). It becomes a character: a little Choir drone whose only job is counting. It counts specimens, the cat's legs, the pilot's fingers ("Ten. Acceptable."), and it is the floor's only other voice that answers back.
   - It turns up in three rooms as the floor goes on, one sprite per room on `visible_when`:
     - the Stasis Hold, at the start;
     - the Specimen Archive, after the lab;
     - the Security Hub, after the Curator glimpse.
   - Each appearance has its own Talk and its own joke.
   - A small optional payoff: count something wrong in front of it ("Eleven", for the fingers) and it re-counts, stalls and plays a stutter animation. That earns 1 bonus point, `bonus: true`, so it stays out of `max_score`.
   - Why: the floor is beautiful and lonely. Sierra rooms were remembered for their one odd local, and Tally ties the floor's counting motif together: the specimen count, Relay's star count, the seven marks.
   - Rule: Tally's flags are read only by Tally's own lines (first-time flags fold in the proof); it gates nothing.
2. **The Keth-Vari's escape, shown.** Round 14's Film Director asked for this. When the override drops the barriers, the Security Hub's middle monitor plays the escape: the barrier fades, the Keth-Vari's sprite runs off frame (`move_object` on a `screen_feed` overlay or a small sprite in the monitor's box), then the alarm. It replaces the caption "Long limbs. A blur. Gone."
3. Not built: a second human prisoner, which would need new pictures and a new thread for the proof.

The Keth-Vari's escape (2) may change the override's staging only, never its flags.

---

## 3. The new maze: "Into the Choir"

### The spin

The Choir are the ship (the Keth-Vari says so upstairs). Living in its guts is a **parasite: the Vesk**. The Vesk are a colony of burrowers whose world the Choir harvested three hundred cycles ago, and they survived inside the harvester ever since, eating its nerves. The ship fights them with its immune system: the **Wardens**, pale crawlers that hunt by smell, and the **Purge Core**, a furnace heart that scalds the border ducts on a rhythm.

The pilot's own countdown, his specimen tag with seven marks, is the Choir's plan for Earth. **Our spin: the parasite can save Earth.** The siphon beams that drink Earth (the first floor's reveal) are fed by one nerve trunk in the Core, **the Siphon Root**. The Vesk can't reach it past the Purge Heart. The pilot jams the Heart and carries the Queen's egg to the Root. At the Airlock Bay window he sees the beams go dark over Earth one by one. The colony pays him back in its own coin: it has chewed a harvest drop pod loose from its clamps, and he rides it home.

So helping the parasite is the way home and the way Earth is saved, and every zone of the maze moves toward it.

### Design rules (Follow the Water's and the Marguerite's)

- **Every screen earns its place**: a person, a puzzle, a danger taught, or a view of the story. No filler cells.
- **Never lost**:
  - every exit's label names where it goes ("To the Junction", "Down to the colony");
  - the map in his items (`ventilation_map`) shows the zone he is in with a **you-are-here** mark (one closeup layer per room);
  - each zone's hint ladder names the next goal in the first person.
- **One new pressure per zone, taught before it can kill**:
  - the Outer Ducts: a scald **cycle** you can watch and hear;
  - the Gut: a Warden **patrol** with hiding places and a first-catch grace;
  - the Purge Core: a **breath meter** and the Curator as a **pursuer** behind the grates, diverted by the call-stone.
  - The first try at anything deadly only warns.
- **Every item has one clear purpose** that the game names before the player needs it. Nothing is a red herring.
- **Staging on screen**: the lever drops, the seal opens, the Heart grinds to a stop, the brood swarms the Root, the beams die, the pod launches. Each is a sprite, a pose, a light or a sound, never a caption alone.
- **A checkpoint per zone** (`set_checkpoint` with `no_undo`), **a `dev_skip` per milestone and a password per proven milestone**.
- **Proof-friendly**:
  - every cycle-gated exit is open in the cycle's **first** phase (the soft-lock search holds cycles on phase 0);
  - patrols never block progress (the search runs with them off);
  - the breath meter only ever kills (the search runs with `--ignore-meters`);
  - and on_empty recovers the player where he stands, never with a `set_view`.

### The map of screens (19 screens and 3 sub-views)

```
first floor: Ventilation Shaft
                 │ (S)
OUTER DUCTS ─────┼──────────────────────────────────────────────
   Gas Chamber ──W── The Junction ──E── Scald Duct (T) ──E── Collapsed Duct
        │ N (seal: lever)                     │ W
        │                               Lever Room (dead end)
THE GUT ┼───────────────────────────────────────────────────────
   The Warren (ledge) ── Vera's Alcove
        │ N
   The Sinew Bridge ──E── Escapee's Camp ─ Her Last Hide (sub-view)
        │ N        └─W── Archivist's Hollow ─ The Archivist (sub-view)
   The Egg Sacs ── The Brood Chamber ── The Queen
        │ (the colony opens it once you are kin)
   The Heart Valve
PURGE CORE ┼────────────────────────────────────────────────────
   The Core Duct (+) ──W── Over the Curator's Office (grate)
        │ N        └─E── The Cache ─ The Cache's Vault (sub-view)
   The Purge Heart ──N (once jammed)── The Siphon Root ── The Exit Passage
                                                              │ hatch
ENDING ───────────────────────────────────────────────────────── 
   The Airlock Bay ── Earth (close-up)
```

### The Outer Ducts (zone 1): `scripts/maze/outer_ducts.py`

The ship's red duct skin. **Teaches: the ship breathes fire on a rhythm, and the scratches are the colony's.**

| View id | Name | Painting | Purpose |
|---|---|---|---|
| `act1_vent_junction` | The Junction | `backgrounds/act1_vent_junction.webp` | The hub. The colony's scratch-sign on the centre wall. W: the gas, E: the scald duct, S: back up the shaft. The Choir eye event at the shaft stays as it is (re-declared here). |
| `act1_vent_scald` | The Scald Duct | `backgrounds/maze/maze_z1_t.webp` | The cycle `od_scald` runs cool (first, 9 s), then hiss (the warning, 4 s, `purge_warning`), then scald (3 s, `purge_roar`). Crossing W or E during the scald kills, and the first time only warns. A Vesk scout darts across in the cool phase (`move_object`): watch the colony and go when it goes. |
| `act1_vent_lever` | The Lever Room | `backgrounds/maze/maze_z1_deadend.webp` | The quarantine lever (sprite `lever.png`, two frames) behind a Choir lock-plate. Its words name the seal "GAS DOOR - WEST". |
| `act1_vent_collapsed` | The Collapsed Duct | `backgrounds/act1_vent_collapsed.webp` | A Choir engineer's skeleton; its hand holds the **Choir access chip** (opens the lever's plate). Its last scratches teach the colony's sign. |
| `act1_vent_gas_chamber` | The Gas Chamber | `backgrounds/maze/maze_gas_chamber.webp` | Yellow gas on the cycle `od_gas`: a lull first (8 s), then a surge (5 s). With the helmet (the Keth-Vari's gift, if he was kind upstairs) he can cross any time; without it, in a lull, and a surge only warns the first time. North past the quarantine seal: the Gut, once the lever is pulled. |

- **Receives**:
  - the first floor's items: `ventilation_map`, `specimen_tag`, `surgical_probe`, `containment_key_card`, `data_crystal_personal_log`, `wedding_ring`, `stasis_fluid_vial`, `grappling_line`, `nutrient_paste_tube`, `pod_glass_shard`;
  - maybe `emergency_suit_helmet` (`keth_gave_helmet`);
  - the flags `in_vents`, `keth_path` (ally, enemy or none), `alarm_hunters_out`, `prisoner_freed`.
- **Items in the zone**: `choir_access_chip` (from the skeleton; consumed at the lever plate, used nowhere else).
- **Hands on**:
  - `od_lever_pulled` (the seal opens);
  - `od_done` (set on the move north into the Gut, with the checkpoint `gut`);
  - entry `act1_gut_ledge` at the Warren ledge.
- **Points**: chip 2, plate 1, lever 2, the gas crossed 2.

### The Gut (zone 2): `scripts/maze/gut.py`

The ship's green insides, where the colony lives. This is the complicated middle: a small loop of rooms where three asks can be met in any order. **Teaches: the Wardens hunt by smell; hide in the folds, and become kin.**

| View id | Name | Painting | Purpose |
|---|---|---|---|
| `act1_gut_ledge` | The Warren | `backgrounds/maze/maze_warren_1.webp` | The arrival: the colony's city below, scouts scattering (`move_object`). Exits: E to Vera, N across the bridge, and the Heart Valve (S, shut until kin). |
| `act1_gut_vera` | Vera's Alcove | `backgrounds/maze/maze_vera.webp` | **Vera Halloran**, life-support tech on a 1990s mission, grown into the wall thirty years ago; her lungs clean the colony's air. The Gut's guide. She explains the Queen's three asks and gives her mission patch (`mission_patch`: "take my name home"; it pays off on the win card). |
| `act1_gut_bridge` | The Sinew Bridge | `backgrounds/maze/maze_warren_2.webp` | The Warden patrol `gut_warden` crosses here: warn 7 s, `warn_voice` none, hide in the fold shadow (`start_hiding`), first catch is a grace (it sniffs and passes, and the specimen tag's smell is named), second kills. Exits: N to the Egg Sacs, E to the camp, W to the Archivist. |
| `act1_gut_camp` + `act1_gut_last_hide` | The Escapee's Camp / Her Last Hide | `maze_camp.webp` / `maze_last_hide.webp` | A woman who got this far. Her journal teaches **the greeting: long, short, long**, and says the Queen turned her away because the Choir's mark (her tag) was still on her. |
| `act1_gut_hollow` + `act1_gut_archivist` | The Archivist's Hollow / The Archivist | `maze_archivist_1.webp` / `maze_archivist_2.webp` | A vast pale grub that eats memories and remembers everything the ship has eaten. Feed it the **odd data crystal** (`data_crystal_personal_log`, the first floor's mystery item, finally used) and it tells him about the **Siphon Root**, the nerve that feeds the beams, and why the Vesk can't reach it: the Purge Heart (`gut_root_known`). |
| `act1_gut_eggs` | The Egg Sacs | `maze_nursery.webp` | The nursery: the brood's soft light; the way to the Queen. |
| `act1_gut_brood` | The Brood Chamber | `maze_court_2.webp` | Guards (Vesk workers) bar the way until he greets them the colony's way. |
| `act1_gut_queen` | The Queen | `maze_court_3.webp` | The three asks (below), then the gifts. |
| `act1_gut_valve` | The Heart Valve | `maze_valve_closed.webp` (shut) / `maze_valve_open.webp` via `foreground` or a sprite | Into the Core. Shut until `gut_kin`; then the colony pries it open on screen. |

The Queen's three asks, in any order:

1. **Speak her way**: the greeting, long, short, long, knocked on her shell. This is a rhythm widget (`gut_greeting`) reached by Hand on the shell; the widget never locks.
2. **Give up the Choir's mark**: use the `specimen_tag` on her and the brood eat it hollow. You get `hollowed_tag` in exchange (it is removed and replaced). The Wardens lose his smell, so the patrol is off once `gut_tag_hollowed`.
3. **A promise**: a dialogue in which he promises to carry her egg to the Root.

**Then she gives** the `lung_sac` (four breaths for the Core), the `call_stone` (knock on a grate and the colony knocks far off) and the `queen_egg` (for the Root), and sets `gut_kin`.

- **Receives**: `od_done`, every item above.
- **Hands on**:
  - flags `gut_kin`, `gut_root_known` (optional: the Archivist), `gut_valve_open`;
  - items `lung_sac`, `call_stone`, `queen_egg`, `hollowed_tag` (with `specimen_tag` gone) and maybe `mission_patch`;
  - the checkpoint `core` as he goes through the valve; entry `act1_core_duct`.

### The Purge Core (zone 3): `scripts/maze/purge_core.py`

The orange furnace at the heart of the ship. **Teaches: thin, hot air (count your breaths), and the Curator is under the grates.**

| View id | Name | Painting | Purpose |
|---|---|---|---|
| `act1_core_duct` | The Core Duct | `maze_z3_cross.webp` | The hub (+): W to the office grate, E to the Cache, N to the Heart. Breath starts here: the meter `core_breath` (max 6, minus 1 a move between Core screens; refilled by the lung-sac and at the Root's cold leak; it fills when he comes through the valve). Low at 2 is a spoken warning. On empty he blacks out and comes to where he fell with 3 breaths (a fade, a line, `meter_set`); it never kills and never moves him. |
| `act1_core_office` | Over the Curator's Office | `maze_grate_office.webp` | The grate over the Curator. The pursuer `core_curator`'s strike view: its hum is the warning. Look down: the harvest chart, with Earth's seven marks (pays off the tag). Tap the **call-stone** on the grate and the colony knocks far off (`pursuer_divert`), which lets him cross to the Cache. |
| `act1_core_cache` + `act1_core_vault` | The Cache / The Cache's Vault | `maze_cache.webp` / `maze_cache_vault.webp` | The Curator's trophies: the **Choir multitool** (long and strong: it jams the Heart). A human trophy on the shelf (the Outrider's nose-art panel, a look). |
| `act1_core_heart` | The Purge Heart | `maze_purge_heart.webp` | The set piece. A Hand on the drive throws him back; the scalpel bends. The **multitool** in the drive and the blades grind down, the light goes from strobing red to a dull ember, and the purges stop everywhere (`core_heart_jammed`). The gap behind the blades opens north. |
| `act1_core_root` | The Siphon Root | **new**: `backgrounds/maze/maze_siphon_root.webp` | A nerve trunk thick as a house, pulsing light out through a crack in the hull toward the beams. Place the **Queen's egg** on it and it hatches; the brood swarm the nerve (an animated sprite), and the pulses stutter (`core_root_seeded`). A cold leak here refills his breath. |
| `act1_vent_exit` | The Exit Passage | `backgrounds/act1_vent_exit.webp` | The hatch down to the Airlock Bay; the crack's starlight. |

- **Receives**: `gut_kin` and the Queen's gifts.
- **Items in the zone**: `choir_multitool` (Cache → the Heart, consumed).
- **Hands on**: `core_heart_jammed`, `core_root_seeded` (the `queen_egg` gone), and the checkpoint cleared at the hatch; entry `act1_airlock_bay`.

### The ending: `scripts/maze/airlock.py` (the wiring owner's)

| View id | Name | Painting | Purpose |
|---|---|---|---|
| `act1_airlock_bay` | The Airlock Bay | `act1_airlock_bay.webp` edited: **a harvest drop pod** in the docking clamps (new, mask-merged) | The suit locker gives the helmet if he has none. The key card opens the override panel, and the shutters fold back. The Vesk have chewed the pod's clamps; a Hand opens its hatch. |
| `act1_earth_closeup` | Earth | `closeups/earth_siphon.webp`, then **new** `closeups/earth_siphon_dark.webp` | Seen through the window: the beams go dark one by one (layers on `core_root_seeded`). |

The win:

1. He climbs into the pod (a pose with `hide_player`).
2. The hatch closes and the clamps release (`pod_clamps`).
3. The view cuts to Earth.
4. The pod sprite falls across the planet (`move_object`, `pod_launch`).
5. The win card: title **"Home Is Down There"**, reason in his first-person words, an epilogue part for Vera's patch and one for the Keth-Vari's farewell.

The Keth-Vari, if freed and kind (`keth_path` ally), speaks one telepathic farewell in the bay: it stays to teach the colony doors.

### Items, at a glance

| Item | From | Purpose | Consumed |
|---|---|---|---|
| `ventilation_map` | the shaft (first floor) | Look: the zone map with you-are-here | no |
| `emergency_suit_helmet` | the Keth-Vari's gift, or the Airlock locker | Cross the gas any time; seal for the launch | no |
| `choir_access_chip` | the Collapsed Duct's skeleton | Opens the lever's lock-plate | yes |
| `data_crystal_personal_log` | first floor | Fed to the Archivist: tells of the Root | yes |
| `specimen_tag` → `hollowed_tag` | first floor → the Queen | The Choir's mark given up; the Wardens lose his smell | swapped |
| `mission_patch` | Vera | Her name home: the win card's epilogue part | no |
| `lung_sac` | the Queen | Four breaths in the Core | no (a meter) |
| `call_stone` | the Queen | Diverts the Curator at the grate | no (two uses, a meter) |
| `queen_egg` | the Queen | Seeds the Siphon Root | yes |
| `choir_multitool` | the Cache | Jams the Purge Heart | yes |
| `containment_key_card` | first floor | Opens the Airlock's override panel | no |

### The puzzle graph (the main chain)

```mermaid
graph TD
  A[Junction] --> S[Scald Duct: watch the cycle]
  S --> C[Collapsed: access chip]
  C --> L[Lever: plate + lever]
  L --> G[Gas Chamber: seal open]
  G --> W[The Warren]
  W --> V[Vera: the three asks]
  W --> B[Sinew Bridge: hide from the Warden]
  B --> K[Camp: the greeting]
  B --> R[Archivist: crystal → the Root]
  K --> Q1[Queen: greeting]
  W --> Q2[Queen: tag → hollowed tag]
  V --> Q3[Queen: the promise]
  Q1 & Q2 & Q3 --> KIN[Kin: lung-sac, call-stone, egg]
  KIN --> HV[Heart Valve opens]
  HV --> O[Office grate: call-stone diverts the Curator]
  O --> CA[Cache: multitool]
  CA --> H[Purge Heart jammed]
  H --> RT[Siphon Root: egg placed]
  RT --> X[Exit Passage]
  X --> AB[Airlock: key card, shutters]
  AB --> E[Earth: the beams die]
  E --> P[The drop pod: launch, win]
```

### Engine features used (all in the schema, none new)

- `cycles` with phase sounds, and `cycle_is` gates in their first phase;
- `patrols` with `warn_seconds`, hiding (`start_hiding`) and a grace flag;
- `meters` (`on_empty` recovers him where he stands) and `meter_transfer` (the lung-sac);
- `pursuers` with `pursuer_divert` (the call-stone);
- a `rhythm` widget (the greeting);
- `show_dialogue`, `sequence`, `move_object` (scouts, the pod), `play_pose`, `visible_when`, `lighting_variants`, `particles`;
- closeup `layers` (the map's you-are-here), `set_checkpoint`, `dev_skip`, `passwords`;
- `game_over` with `title`, `epilogue` and `celebrate`.

### Pictures and their cost (Gemini; job cap $5.00, this plan about $1.20)

| # | Picture | How | Est. |
|---|---|---|---|
| 1 | `backgrounds/maze/maze_siphon_root.webp`: the Siphon Root | Edit of `maze_seam.webp` (crack with Earth), with a mask: a nerve trunk through the crack | $0.13 |
| 2 | `backgrounds/act1_airlock_bay.webp` with the drop pod in the clamps | Mask-merged edit (rule: never install an edit whole) | $0.13 |
| 3 | `closeups/earth_siphon_dark.webp`: the beams dark | Mask-merged edit of `closeups/earth_siphon.webp` | $0.13 |
| 4 | One blue-key sheet: the drop pod (shut, hatch open, small for the launch), the brood swarm (4 frames), the multitool jammed in the drive | One picture, keyed and cut by script | $0.13 |
| 5 | One blue-key item sheet: `choir_access_chip`, `choir_multitool` (other icons exist) | One picture | $0.13 |
| 6 | Re-prompts and the panel's asks | | ≤ $1.00 |

The map closeups (one per zone, a you-are-here dot per room) are drawn by a script (`scripts/draw_maze_map.py`), not Gemini.

### Sound

Stand-ins are in `audio/maze/` (commit cd4c564, `scripts/make_maze_audio.py`):

- beds: `maze_duct_bed`, `maze_gut_bed`, `maze_core_bed`;
- the purge: `maze_purge_warning`, `maze_purge_roar`;
- the colony and the valve: `maze_valve_squelch`, `maze_vesk_chitter_1-3`;
- the ending: `maze_pod_clamps`, `maze_pod_launch`, `maze_siphon_die`.

Music: the owner's "Corridors" in the Outer Ducts, a quiet bed-led Gut, "Alarm" in the Core.

### Voice (no credits spent now)

Existing voiced lines keep their clips only where their words stay exact. Every new line is a subtitle. The cost to finish is a maze and ending batch after the panel signs off on the words: about 120 pilot lines, about 30 of Vera, about 15 of the Queen, about 10 of the Archivist and 3 telepathic lines. That is roughly 14,000 characters, so about 14,000-16,000 credits at one take each; the payoff lines first (about 3,000).

### Milestones, passwords, proof

| dev_skip | State | Proven goal | Password |
|---|---|---|---|
| Skip: into the vents | at the shaft, the first floor's items and flags (as today) | `flag:od_done=true` | yes |
| Skip: the Gut | at `act1_gut_ledge`, `od_done` | `flag:gut_kin=true` then `view:act1_core_duct` | yes |
| Skip: the Purge Core | at `act1_core_duct`, the Queen's gifts | `view:act1_airlock_bay` | yes |
| Skip: the Airlock Bay | at the bay, `core_root_seeded` | `win` | no (one screen) |

Proofs run one at a time with `--cache`, detached with `nohup`. The first floor's legs are unchanged unless the first-floor work touches their state.

### Build order and owners

The scaffolding is `scripts/maze/__init__.py`, `_kit.py`, the zone stubs and `scripts/build_maze.py`; the wiring owner writes it first.

Then in parallel, one owner per file:

- `scripts/maze/outer_ducts.py`
- `scripts/maze/gut.py`
- `scripts/maze/purge_core.py`
- the pictures (`scripts/build_maze_art.py`, `scripts/draw_maze_map.py`, the new files)
- the first floor's Tally and the escape (`scripts/first_floor/` rooms named above)

Then the wiring owner does the following:

- `airlock.py`;
- the dev_skips and passwords in `first_floor/game.py`;
- the map item in `first_floor/shared.py`;
- `make.py` (adventure, check, prove);
- the CI route through to the win;
- the proof;
- retiring the v6 files.

After that come the panel rounds.
