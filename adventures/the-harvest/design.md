# The Harvest — Adventure Documentation

> **One game, no acts (owner, Dec 10 2026).** The Harvest is one self-contained game: the spacewalk, the first floor, the vent maze and the Airlock Bay, where it ends. There is no Act 2 or 3. The maze story is to be finished later (likely January 2027), and the Airlock Bay ending will be reframed as the way off the ship (an idea: an old human ship the harvester swallowed long ago, docked inside it). "Act 1" below and the `act1_*` ids are history and internal names.

## Story Synopsis (as built)

You are the pilot of the *Outrider*, out on a routine spacewalk at relay satellite LUMEN-7, high above Earth, with a deadpan android dispatcher in your ear and easy-listening rock on your helmet radio. The satellite's boards have vanished from their sockets: not pulled, not burnt, just gone. Then the stars go out. A living harvester ship, kilometres long, slides over you, and the beam takes you.

You wake wet and cold in a cracked stasis pod among thousands of stolen specimens. The ship belongs to **the Choir**, who are not on the ship so much as they *are* the ship: every wall listens, every vein sings. They catalogue a world before **the Convergence** drains it, and the world on the list is Earth. The tag hanging by your pod is a countdown: seven marks, six already dark.

Act 1 is the way out. Steal a scalpel-edged probe, cut a strap, unhook a carcass hook and make a grappling line to reach the cataloguer's ledge and read its code. Wake the Security Hub (and watch the thing you come to call the Curator find your empty pod on its monitors), dodge the hunter drone it sends, befriend or ignore a caged, telepathic Keth-Vari, arm and press the Emergency Override, and drop into the vents as the alarm goes off. Below lies the Colony: a 180-screen living maze of breathing ducts, Wardens, a Queen and the Purge Core, ending at the airlock window with Earth beneath you.

**Round 6 changes (Dec 2026):** a named human thread runs through the first floor: the dead man in the morgue is M. Okafor of the relay crew, whose scratched note in the lab ("THE TALL ONE WATCHES THE MONITORS") names him; Relay Control breaks through on the hub console once, still counting stars, one short; and the pilot has someone at home, Dana. The key-card drawer is jammed and has to be levered open with the scalpel or a pod shard. The override shows the Keth-Vari's escape on the hub's middle monitor, and its scratched route waits on its own cage floor. The two Curator beats play straight. Every hint is a ladder: a nudge in his voice, then the answer.

## Act 1 as built, on one screen

| Part | Where | What happens | Read more |
|---|---|---|---|
| The opening | `intro_spacewalk`, `intro_panel_closeup`, cutscene `abduction` | A playable spacewalk and radio banter, the empty panel, the stars going out, the beam, the wake-up | [`FEATURES.md`](FEATURES.md) |
| The first floor | Stasis Hold, corridor, lab, Security Hub (+ CCTV), Feeding Station, morgue, archive | Probe, strap and hook, the gap, the glyph code, the sighting and the hunt, the Keth-Vari, the override, the alarm escape | [`act1-level-design.md`](act1-level-design.md) |
| The maze, "Into the Choir" | `act1_vent_*`, `act1_gut_*`, `act1_core_*` (20 screens) | The Outer Ducts' scald and gas, the Gut's colony and its Queen, the Purge Heart and the Siphon Root, then the Airlock Bay and the drop pod home | [`REVAMP.md`](REVAMP.md) |

**Difficulty**: Hard | **Play time**: Act 1, a few hours (not timed yet) | **Built**: Act 1 only; Acts 2-5 below are a draft.

## The original pitch (draft for Acts 2-5)

> The rest of this document is the original five-act design, written before Act 1 was built. Its hero (a knee-high salvage operator above an uncharted planet) is not the game's hero any more; read it as a draft for the acts still to come.

Five acts. Fifty views. Thirty patterns. Multiple endings — from selfish escape to galactic sacrifice. Items found in the first hour are the key to survival in the tenth. Every choice matters. Some close doors forever.

---

## Act Structure

| Act | Name | Setting | Views | Killer | Duration |
|-----|------|---------|-------|--------|----------|
| 1 | **Specimen** | Ship — Containment decks | 10 | The Curator | ~90 min |
| 2 | **The Hive** | Ship — Operational/living decks | 10 | The Curator + Drones | ~120 min |
| 3 | **Descent** | Planet surface — Wasteland/ruins exterior | 10 | Echoes | ~90 min |
| 4 | **The Dead City** | Planet — Civilization ruins interior | 10 | Echoes + The Watcher | ~120 min |
| 5 | **The Nexus** | Planet core — Convergence harvesting heart | 10 | All + The Convergence | ~120 min |

> **As built** (`adventure.json`): Acts 2–5 have 10 views each as designed. Act 1 grew to 30 views: 9 rooms, 3 interactive close-ups (cataloguer specimens, lab terminal, security console), and an 18-screen vent maze. Only Act 1 is playable and has art. The JSON has 6 win conditions; the hidden 7th ending (Resonance, in `deep-design.md`) is not in it yet. This document is the original design; for Act 1 as it actually plays, see [`act1-level-design.md`](act1-level-design.md) and [`vent-maze-design.md`](vent-maze-design.md).

---

## Image Descriptions & Generation Prompts

### How to Use These Prompts

> **Historical (Dec 2026).** These prompts use the original formula ("Hand-painted game background art in the style of 1990s Sierra On-Line…", Imagen 3 via Gemini). Act 1's backgrounds were made from them and then reworked with magenta-mask edits, so the Act 1 entries no longer describe what is in the game; the Act 2-5 entries are first drafts for rooms not yet built. For any new picture, use the current method in [`docs/ART_GUIDE.md`](../../docs/ART_GUIDE.md) (one complete, copy-ready prompt per step with the reference pictures attached), and the room-by-room state of Act 1 in [`act1-level-design.md`](act1-level-design.md).

Each entry below includes the filename and a ready-to-paste prompt for **Google Gemini (free tier)**. Tips for best results:
- Use Gemini's image generation (Imagen 3 via Gemini)
- Specify "game background art" and "16:9 aspect ratio" in every prompt
- Request "no text, no UI elements, no characters" to keep backgrounds clean
- If a result is too bright or friendly, add "dark atmosphere, muted colors, unsettling"
- Generate at **1920x1080** or the closest available resolution

---

### Act 1: Specimen (Ship — Containment Decks)

**1. `backgrounds/act1_stasis_hold.png`** — The specimen hold. A vast vertical chamber lined floor to ceiling with hundreds of translucent stasis pods, most containing dead alien creatures preserved in amber fluid. Your pod is cracked open, fluid pooling on the organic-metallic floor. Bioluminescent veins in the walls provide sickly green light. Catwalks connect pod clusters. Everything curves — no right angles.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Interior of a massive alien spaceship specimen hold. Hundreds of translucent stasis pods stacked vertically on organic-metallic walls, most containing preserved alien creatures in amber fluid. One pod in the foreground is cracked open with fluid pooling on the floor. Bioluminescent green veins in the dark walls provide dim light. Metal catwalks between pod clusters. Curved architecture with no right angles. Dark sci-fi horror atmosphere, HR Giger inspired organic-mechanical aesthetic. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**2. `backgrounds/act1_pod_cluster.png`** — Closeup of a pod cluster. Six pods arranged in a hexagonal pattern. Labels in alien script. One pod holds a creature similar to a large insect, perfectly preserved. Control panels with bio-organic buttons between pods. Tubes connecting pods to a central processing unit.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Closeup of six alien stasis pods arranged in a hexagonal cluster on a spaceship wall. Alien script labels on each pod. One pod contains a large preserved insect-like creature in amber fluid. Bio-organic control panels between pods with fleshy buttons. Tubes and cables connecting pods to a central node. Dark green bioluminescent lighting. Sci-fi horror, biomechanical aesthetic. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**3. `backgrounds/act1_processing_lab.png`** — A specimen processing laboratory. Examination tables with restraints. Surgical tools that look grown rather than manufactured — curved bone-like instruments. Sample jars on shelves. A drainage system in the floor. Screens displaying alien biological data. Cold, clinical, deeply unsettling.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship laboratory for specimen processing. Examination tables with organic restraints. Surgical tools that look grown from bone rather than manufactured. Sample jars with alien specimens on shelves. Drainage grates in the floor. Screens showing alien biological diagrams. Cold clinical lighting mixed with bioluminescent green. Biomechanical sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**4. `backgrounds/act1_containment_corridor.png`** — A curving corridor connecting containment sections. The walls are ribbed like the inside of a throat. Floor grates reveal pulsing machinery beneath. Emergency lighting strips in amber. Sealed blast doors at intervals. Ambient condensation on surfaces.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Curving corridor inside an alien spaceship. Walls ribbed like the inside of a living throat, organic-mechanical texture. Floor grates showing pulsing machinery beneath. Amber emergency lighting strips along the ceiling. Sealed blast doors visible at intervals. Condensation on surfaces. Dark, claustrophobic, sci-fi horror atmosphere. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**5. `backgrounds/act1_morgue.png`** — A specimen morgue. Failed specimens stored in drawers built into the walls. A central autopsy slab with drainage channels. Recycling vats where dead specimens are broken down. The air would smell of chemicals and decay. One drawer is partially open, revealing something human-shaped.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship morgue for failed specimens. Walls of drawers containing dead alien creatures, some partially open. Central autopsy slab with drainage channels. Large recycling vats in the background. One drawer in the foreground is partially open, showing a shadowy human-shaped silhouette inside. Cold blue-green lighting. Disturbing clinical sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**6. `backgrounds/act1_feeding_station.png`** — Where living specimens are fed. Troughs of nutrient paste. Automated dispensers connected to a central tank. Small enclosures behind energy barriers where living creatures pace. The food looks like grey slurry. Monitor screens track specimen vitals.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship feeding station for living specimens. Troughs containing grey nutrient slurry. Automated dispensers connected to a large central tank via tubes. Small enclosures behind glowing energy barriers in the background. Monitor screens showing alien vital sign readouts. Industrial, grim, biomechanical. Dim overhead lighting. Sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**7. `backgrounds/act1_ventilation_shaft.png`** — Inside a ventilation shaft. Circular cross-section, walls are smooth organic material with periodic ridges. Dim red maintenance lighting. The shaft branches in multiple directions. Something has scratched marks into the walls — previous escape attempts.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Inside a circular ventilation shaft of an alien spaceship. Smooth organic walls with periodic ridges, like being inside a giant worm. Dim red maintenance lighting. The shaft branches in multiple directions ahead. Scratch marks gouged into the walls from previous escape attempts. Claustrophobic, dark, sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**8. `backgrounds/act1_security_hub.png`** — A security monitoring station. Multiple screens showing feeds from throughout the containment deck. A console with bio-organic controls. Evidence of a struggle — a screen is cracked, a chair knocked over. The Choir's version of a guard station.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship security monitoring station. Multiple organic screens showing surveillance feeds of containment areas. A central console with bio-organic controls, fleshy buttons and tendon-like cables. Signs of a struggle: one screen cracked, an alien chair knocked over, scorch marks. Dim ambient lighting from the screens. Biomechanical sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**9. `backgrounds/act1_specimen_archive.png`** — A records room. Walls lined with data crystals — the Choir's record of every species they've collected. A reading device on a pedestal. Holographic displays showing cataloged worlds, most marked with symbols that likely mean "consumed." The scope of The Convergence's destruction visible at a glance.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship archive room. Walls lined floor to ceiling with glowing data crystals in organic slots. A reading device on a central pedestal. Holographic displays floating in the air showing alien planets, most marked with red symbols. The room conveys vast scale of cataloging. Blue-purple crystal glow mixed with hologram light. Sci-fi, ominous, grand. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**10. `backgrounds/act1_airlock_bay.png`** — A secondary airlock. Heavy blast doors (sealed). Your *Outrider* was docked here — the docking clamps are visible but your ship is gone (jettisoned). Emergency suits in a locker. A manual override panel, heavily locked. Through a viewport: the planet below, beautiful from orbit, unaware it's dying.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship airlock bay. Heavy organic-metallic blast doors sealed shut. Empty docking clamps where a human ship was once attached. A locker with alien emergency space suits. A manual override panel with heavy locks. Through a large viewport: a beautiful Earth-like planet seen from orbit, sunlit oceans and green continents. Contrast between the dark grim interior and the beautiful planet. Sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

### Act 2: The Hive (Ship — Operational Decks)

**11. `backgrounds/act2_navigation_bridge.png`** — The ship's bridge. A massive curved chamber dominated by a holographic star map showing the Convergence's path across galaxies — hundreds of consumed systems marked in red. Control stations grown into the floor like mushrooms. A command throne with neural interface tendrils. The viewport shows the planet below with visible energy siphons descending from orbit.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship bridge/navigation center. Massive curved chamber with a huge holographic star map in the center showing hundreds of star systems, many marked in red. Control stations that look grown from the floor like organic mushrooms. A command throne with neural interface tendrils hanging from it. Through the viewport: a planet below with visible beam-like energy siphons descending from orbit to the surface. Grand, ominous, biomechanical. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**12. `backgrounds/act2_engineering.png`** — The engine room. A cathedral-sized space dominated by a pulsing organic reactor — it looks like a beating heart wrapped in cables. Coolant flows through transparent tubes. Maintenance drones (small, spider-like) crawl over surfaces. The floor vibrates with power. Steam vents periodically.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship engine room, cathedral-sized. A massive organic reactor in the center that looks like a giant beating heart wrapped in mechanical cables and tubes. Transparent coolant tubes carrying glowing fluid. Small spider-like maintenance drones on the walls. Steam venting from pipes. The floor has a metallic grate over pulsing organic machinery. Industrial sci-fi horror, grand scale. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**13. `backgrounds/act2_comm_array.png`** — Communications center. A dish-like apparatus suspended in the center of the room, surrounded by crystalline amplifiers. Consoles along the walls for targeting transmissions. A recording station where the Choir logs its reports to The Convergence. Faint, rhythmic subsonic humming.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship communications center. A large dish-like apparatus suspended from the ceiling, surrounded by glowing crystalline amplifiers. Consoles along curved walls with alien interfaces. A recording station with a strange microphone-like device. The room hums with energy, visible as faint ripples in the air. Blue-purple lighting from the crystals. Biomechanical sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**14. `backgrounds/act2_armory.png`** — Weapons storage. Racks of Choir weapons — resonance staffs, energy projectors, containment nets. Most are biometrically locked to Choir physiology. A workbench for weapon maintenance. Damaged weapons in a recycling bin. One rack has a gap where something was removed recently.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship armory. Racks along the walls holding alien weapons: long staff-like devices, compact energy projectors, folded net-like devices. A workbench with tools for weapon maintenance. A recycling bin with damaged weapons. One rack has an empty slot. The weapons have an organic-mechanical look, part grown and part manufactured. Dim amber lighting. Military sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**15. `backgrounds/act2_hive_quarters.png`** — The Choir's living quarters. Deeply alien — no beds, no chairs. Alcoves in the walls where they stand dormant, connected to the ship via neural tendrils. A communal resonance chamber in the center (how they "speak"). The walls are covered in geometric patterns that might be art or might be language. Unsettling in its alienness.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien living quarters, deeply inhuman. Wall alcoves where tall beings stand dormant, connected to the walls by tendrils from their backs. A central circular depression in the floor that glows with subsonic resonance energy. Walls covered in intricate geometric patterns, alien art or language. No furniture recognizable to humans. Organic-mechanical surfaces. Eerie purple-blue ambient glow. Unsettling, alien, sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**16. `backgrounds/act2_shuttle_bay.png`** — Shuttle bay. Three Choir shuttles docked in cradles — small, beetle-shaped craft. One is damaged (missing a power cell). Launch mechanisms and fueling lines. A bay door that opens to space. A control booth overlooking the bay. Emergency decompression warnings in alien script.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship shuttle bay. Three small beetle-shaped alien shuttles in docking cradles. One shuttle has visible damage with panels removed. Fueling lines and launch mechanisms on the floor. A massive bay door at the far end showing stars. A control booth with windows overlooking the bay from above. Industrial alien architecture. Amber and white lighting. Sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**17. `backgrounds/act2_hydroponics.png`** — A bio-garden where the Choir grows its materials. Rows of alien plants in nutrient baths — some glow, some move, some look carnivorous. Growth vats producing biological components used throughout the ship. A harvest station with cutting tools. The closest thing to beauty on this ship, but still wrong.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship bio-garden and hydroponics bay. Rows of strange alien plants in glowing nutrient baths. Some plants bioluminesce in blue and green, some have tendrils that sway, some look carnivorous with open maw-like flowers. Growth vats producing biological material. A harvest station with curved cutting tools. Beautiful but unsettling, like a garden designed by something inhuman. Warm bio-light mixed with cool grow-lights. Sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**18. `backgrounds/act2_data_core.png`** — The ship's central computer. Not silicon — a massive organic brain suspended in fluid, connected to the ship by thousands of neural cables. Interface terminals around the perimeter. Data flows visually through transparent conduits. The brain pulses with thought. It's alive.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship central computer: a massive organic brain suspended in translucent fluid inside a cylindrical tank in the center of the room. Thousands of neural cables connect it to the walls, ceiling, and floor. Interface terminals around the perimeter glow with data. Transparent conduits carry glowing data-fluid through the room. The brain visibly pulses. Green and blue bioluminescent lighting. Disturbing, awe-inspiring, sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**19. `backgrounds/act2_waste_processing.png`** — Where the ship recycles everything. Massive grinders, acid baths, and reprocessing vats. Catwalks over the machinery. The remains of consumed specimens and broken equipment feed the ship's biological processes. Humid, hot, acrid. A dangerous but useful shortcut between decks.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship waste processing facility. Massive industrial grinders and acid baths below metal catwalks. Reprocessing vats converting waste into biological raw material. Steam and vapor rising from the machinery. Humid, industrial atmosphere with amber warning lights. Catwalks crossing over the dangerous machinery below. Dark, industrial, sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**20. `backgrounds/act2_observation_deck.png`** — An observation platform with a panoramic viewport. The planet fills the view, and from here the Convergence's harvesting operation is visible: massive energy beams descending from orbital platforms to the surface. The planet's atmosphere is developing a sickly yellow tinge. Beautiful and horrifying simultaneously.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien spaceship observation deck with a massive panoramic viewport. An Earth-like planet fills the view, but massive energy beams are visible descending from orbital platforms to the planet's surface. The planet's atmosphere has a sickly yellow-orange tinge developing around the beam impact points. The interior is dark with ambient lighting from the viewport. A few alien observation instruments. Simultaneously beautiful and horrifying. Sci-fi, grand scale. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

### Act 3: Descent (Planet Surface — Wasteland)

**21. `backgrounds/act3_crash_site.png`** — Your stolen shuttle has crash-landed in a barren wasteland. The beetle-shaped craft is half-buried in grey soil, one wing sheared off. The sky is a wrong shade of yellow-green. In the distance: the silhouette of a ruined city. Energy siphon beams visible descending from orbit. The air shimmers with harvested energy.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Crashed alien beetle-shaped shuttle half-buried in grey barren soil on an alien planet surface. One wing is sheared off, smoke rising. The sky is an unsettling yellow-green color. On the distant horizon: silhouettes of ruined alien city buildings. Massive energy beams descend from the sky to the ground in the far distance. The air shimmers with strange energy. Desolate, alien wasteland. Sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**22. `backgrounds/act3_wasteland_path.png`** — A path through the barren surface. The ground is cracked and grey, drained of nutrients. Dead alien vegetation — petrified tree-like structures, desiccated root systems exposed. Crystalline growths where the Convergence's energy has mineralized the soil. The ruined city is closer.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Path through an alien wasteland. Cracked grey drained soil. Dead petrified alien trees and exposed desiccated root systems. Strange crystalline mineral growths jutting from the ground where energy has transformed the soil. A ruined alien city visible in the mid-distance, getting closer. Yellow-green sky with energy beams in the far background. Desolate, post-apocalyptic alien landscape. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**23. `backgrounds/act3_siphon_tower.png`** — One of the Convergence's energy siphon towers up close. A massive crystalline spire, hundreds of meters tall, driving deep into the ground. Energy crackles up its surface toward an orbital relay. The ground around it is scorched and glassed. Smaller relay nodes nearby. The tower hums with terrifying power.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Massive alien crystalline energy siphon tower on a planet surface, hundreds of meters tall. Energy crackles and flows up its crystalline surface toward the sky. The ground around its base is scorched black and glassed smooth. Smaller crystalline relay nodes nearby. The tower glows with intense blue-white energy. The scale is dwarfing, oppressive. Yellow-green alien sky. Sci-fi horror, grand scale. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**24. `backgrounds/act3_refugee_camp.png`** — Remains of a refugee camp from the planet's former inhabitants. Collapsed shelters made from alien materials. Abandoned possessions scattered. A makeshift barricade facing the direction of the city. Skeletons of the planet's former species — tall, thin, four-armed. They tried to flee. They didn't make it.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Abandoned alien refugee camp on a barren planet surface. Collapsed alien shelters and tents made from unknown materials. Scattered alien possessions and equipment. A makeshift barricade of debris facing toward a distant ruined city. Alien skeletons on the ground, tall and thin with four arms. Desolate, tragic, post-apocalyptic. Grey soil, yellow-green sky. Sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**25. `backgrounds/act3_fungal_grove.png`** — A grove of massive alien fungi that survived the harvesting, growing in the shadow of a rock formation. Bioluminescent caps in purple and blue. Spore clouds drift lazily. Some fungi have been hollowed out and used as shelter by someone. A relatively safe haven in the wasteland.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Grove of massive alien mushroom-like fungi growing in the shadow of a rock formation on an alien planet. Bioluminescent caps glowing purple and blue. Lazy clouds of luminescent spores drifting in the air. Some large fungi have been hollowed out and used as crude shelters with makeshift doors. A relatively peaceful haven compared to the barren wasteland visible beyond. Alien but beautiful. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**26. `backgrounds/act3_echo_field.png`** — A flat area where reality is unstable. Objects from the former civilization flicker in and out — ghostly buildings, vehicles, people going about their lives, all translucent and wrong. The Echoes manifest here: warped remnants of the consumed civilization, replaying their final moments on loop. Time stutters.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Flat alien wasteland where reality is unstable. Ghostly translucent images of alien buildings, vehicles, and tall four-armed alien figures flicker in and out of existence, overlapping with the barren landscape. The ghost images are distorted and glitching like corrupted holograms. The ground shimmers with residual energy. Deeply unsettling liminal space where past and present overlap. Yellow-green sky. Surreal sci-fi horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**27. `backgrounds/act3_buried_bunker.png`** — Entrance to an underground bunker, half-buried in debris. The door bears the symbol of the planet's former military. Emergency lighting still works inside — the bunker has its own power source. A last stand was made here. Blast marks on the walls. Inside: supplies, weapons, and records of the final days.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Entrance to an alien underground military bunker, half-buried in grey rubble on an alien planet. A heavy blast door with alien military insignia is partially open. Emergency amber lighting glows from inside. Blast marks and scoring on the exterior walls from a battle. Steps leading down into the bunker. Debris and alien equipment scattered around the entrance. Post-apocalyptic alien military. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**28. `backgrounds/act3_city_gates.png`** — The outer wall of the ruined city. Massive gates, partially collapsed. The architecture is elegant but alien — sweeping curves, four-armed figure reliefs, crystalline inlays now dark. Beyond the gates: the empty city, towers silhouetted against the sick sky. Something moved in there. You're sure of it.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Massive alien city gates, partially collapsed in ruins. The architecture is elegant with sweeping curves and reliefs of tall four-armed alien figures. Crystalline inlays in the walls are dark and dead. Beyond the gates: an empty alien city with alien towers and spires silhouetted against a yellow-green sky. Rubble and debris at the base of the gates. A sense of something watching from within the city. Grand, ruined, ominous. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**29. `backgrounds/act3_overlook.png`** — A cliff overlook giving a panoramic view of the planet's surface. The dead wasteland behind, the ruined city ahead, and in the far distance, the Convergence's primary nexus — a massive structure like a crystal mountain, pulsing with stolen energy. Energy beams from all over the planet converge on it. The scale of the threat made visible.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Cliff overlook on an alien planet giving a panoramic vista. Behind: barren grey wasteland. Ahead: a large ruined alien city. In the far distance: a massive crystal mountain structure pulsing with blue-white energy, with dozens of energy beams converging on it from all directions across the planet. The scale is enormous and oppressive. Yellow-green alien sky. The full scope of planetary destruction visible. Epic, terrifying, sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**30. `backgrounds/act3_shuttle_wreck_interior.png`** — Inside the crashed shuttle. Cockpit instruments flickering. Emergency supplies scattered. The navigation system is damaged but partially functional. Through the cracked windshield: the wasteland. Your last connection to space, now broken. Personal items from the *Outrider* that somehow ended up here.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Interior of a crashed alien beetle-shaped shuttle cockpit. Instruments flickering with some screens cracked. Emergency supplies scattered on the floor. A damaged but partially glowing navigation console. Through the cracked windshield: grey alien wasteland and yellow-green sky. Personal human items (a photo, a coffee mug) mixed with alien tech. The contrast of human and alien. Intimate, sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

### Act 4: The Dead City (Civilization Ruins Interior)

**31. `backgrounds/act4_grand_plaza.png`** — The city's central plaza. A vast open space surrounded by alien architecture — tall spires, arched bridges between buildings, a dry fountain with a four-armed figure statue. Everything is intact but empty. Lights still work in some buildings. Personal items abandoned mid-activity: a meal on a table, a vehicle stopped in the road. The evacuation was sudden.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Grand plaza of a ruined but intact alien city. Vast open space surrounded by elegant alien architecture with tall spires and arched bridges between buildings. A dry ornamental fountain with a statue of a tall four-armed alien figure. Lights still glow in some building windows. Abandoned personal items visible: alien food on a table, a stopped alien vehicle. Everything frozen in the moment of sudden evacuation. Eerie, liminal, empty city. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**32. `backgrounds/act4_library.png`** — The city's knowledge repository. A soaring interior filled with data crystal stacks (similar format to the Choir's archive, suggesting the Choir learned from — or stole from — this civilization). Reading stations. Holographic indexes still operational. Sections on the Convergence — this civilization knew what was coming. They studied it. They planned.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Interior of a grand alien library or knowledge repository. Soaring ceiling with elegant architecture. Walls filled with racks of glowing data crystals. Reading stations with holographic display devices, some still operational with floating alien text. The architecture is elegant, clearly from an advanced civilization. Warm amber and blue crystal glow. Academic, grand, haunting. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**33. `backgrounds/act4_war_room.png`** — A military command center beneath the city. A massive holographic table showing the planet's defense grid (offline). Tactical displays. Communications equipment. The four-armed species' equivalent of generals planned their last stand here. Battle plans still displayed. They knew they were going to lose.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Underground alien military command center. A large holographic tactical table in the center showing a planet with defense grid overlays, all marked as offline in red. Tactical displays on walls showing battle plans and troop positions. Communication equipment and consoles. The room shows signs of desperate final planning. Alien military aesthetic, functional, grim. Amber emergency lighting. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**34. `backgrounds/act4_research_lab.png`** — The civilization's weapons research laboratory. This is where they developed their countermeasure against the Convergence. Equipment for manipulating energy at a fundamental level. A prototype weapon — incomplete, but the schematics are here. Notes showing the theory: the Convergence's energy can be turned back on itself.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Advanced alien research laboratory. Sophisticated equipment for energy manipulation: containment fields, particle accelerators, crystalline focusing arrays. A large incomplete prototype weapon device on a central platform, partially assembled. Holographic schematics floating above a workstation showing weapon design diagrams. The lab of scientists racing against extinction. Clean, advanced, but abandoned mid-work. Blue-white scientific lighting. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**35. `backgrounds/act4_residential_block.png`** — A residential area. Alien homes visible through open doorways — furniture designed for four-armed beings, artwork on walls, children's toys on floors. A neighborhood frozen in time. Some homes show signs of hasty packing. Others look like the occupants stepped out for a moment and never came back. Deeply liminal.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Residential street in an alien city. Open doorways showing alien home interiors: curved furniture designed for four-armed beings, alien artwork on walls, alien children's toys on the floor. Some homes show hasty packing with drawers open. Others look perfectly normal as if someone just stepped out. Empty street with ambient lighting from buildings. Deeply liminal, uncanny valley of domestic normalcy in an alien context. Eerie, sad, beautiful. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**36. `backgrounds/act4_power_station.png`** — The city's power plant. Still partially operational — the civilization built robust infrastructure. Reactor chambers, power distribution panels, backup systems. Some sections are damaged where the Convergence's siphon breached the facility. A key location: the city's power can be redirected.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Alien city power station interior, partially operational. Large reactor chambers with glowing energy cores. Power distribution panels along walls with some sections still lit, others dark. Backup systems with status indicators. One section of wall has been breached by crystalline Convergence growths pushing through from outside. Industrial alien infrastructure, functional and robust. Mixed lighting: warm reactor glow and cold damage areas. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**37. `backgrounds/act4_temple.png`** — A place of worship or meditation. Soaring crystalline architecture. A central resonance chamber — this species communed through vibration, similar to the Choir but natural, not engineered. Offerings left at an altar. Murals depicting the species' history: their rise, their golden age, and prophetic images of the Convergence's arrival.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Interior of an alien temple or place of worship. Soaring crystalline architecture with light filtering through crystal walls. A central circular resonance chamber sunken into the floor. An altar with alien offerings: flowers, crystals, small figurines. Murals on the walls depicting the history of a four-armed alien species: their civilization rising, a golden age, and ominous images of a dark crystalline force arriving. Sacred, beautiful, mournful. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**38. `backgrounds/act4_underground_railway.png`** — A transit tunnel beneath the city. Alien rail vehicles stopped on tracks. Emergency lighting. The tunnel connects distant parts of the city. Some sections are flooded. Graffiti-like markings from survivors who used the tunnels to hide. A route to the research district and beyond.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Underground alien transit tunnel. Sleek alien rail vehicles stopped on tracks, abandoned. Emergency amber lighting strips along the tunnel walls. The tunnel stretches into darkness in both directions. Some sections have standing water flooding the tracks. Alien markings scratched into the walls, desperate messages from survivors. Industrial but elegant alien infrastructure. Dark, atmospheric. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**39. `backgrounds/act4_echo_chamber.png`** — A room where an Echo is actively manifesting. The walls shift between the ruined present and a memory of the past — half the room is the decayed ruin, half is the living city as it was. A ghostly four-armed figure stands at a console, repeating its final actions. The boundary between the two realities shimmers and cracks. Time is breaking.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. A room split between two realities. The left half is a decayed alien ruin with crumbling walls and debris. The right half is the same room alive and pristine, with glowing screens and clean surfaces. A ghostly translucent four-armed alien figure stands at a console in the pristine half, frozen in action. The boundary between the two halves shimmers and cracks with energy. Deeply surreal, unsettling, liminal. Reality breaking apart. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**40. `backgrounds/act4_weapon_vault.png`** — A vault beneath the research lab. The civilization's completed countermeasure components are stored here — but scattered, hidden in separate containment units. They didn't trust any one person with the complete weapon. Biometric locks keyed to the species' physiology. Heavy security, some of it still active.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Underground vault beneath an alien research laboratory. Separate containment units along the walls, each behind energy barriers and biometric locks. Some containment units glow with energy from within. Heavy security doors, some still sealed, some forced open. A central pedestal with an empty weapon mount. Advanced alien security infrastructure, partially damaged. Cold blue lighting with amber security indicators. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

### Act 5: The Nexus (Planet Core — Convergence Heart)

**41. `backgrounds/act5_nexus_approach.png`** — The path to the Convergence nexus. The landscape becomes increasingly surreal — the ground is crystallized, trees are frozen mid-growth in crystal, the sky is dominated by the nexus structure. Energy flows visibly through the ground like glowing veins. The air vibrates. Reality warps near the nexus.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Path approaching a massive alien crystal nexus structure on an alien planet. The landscape is increasingly crystallized: ground turned to crystal, alien trees frozen mid-growth in transparent crystal. The nexus structure dominates the sky ahead like a crystal mountain. Glowing energy veins visible flowing through the crystallized ground. The air warps and distorts near the nexus. Surreal, overwhelming, sci-fi horror. Yellow-green sky turning to white near the nexus. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**42. `backgrounds/act5_nexus_entrance.png`** — The base of the nexus. A gargantuan crystalline structure rising into the clouds. An entrance carved or grown into its base — not built for humans, not built for the Choir. Something older. Inside: a tunnel that descends into the planet. The walls are pure energy made solid. The hum is deafening.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Base of a gargantuan alien crystal nexus structure rising into clouds above. A massive entrance at ground level, an organic opening into pure crystal, descending into the earth. The crystal walls glow with intense captured energy. Energy pulses visibly through the structure. The scale is utterly dwarfing, like standing at the base of a mountain. Overwhelming, terrifying, awe-inspiring. White-blue energy glow. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**43. `backgrounds/act5_energy_conduit.png`** — Inside the nexus, a chamber where harvested energy flows in from across the planet. Massive conduits of solid energy, rivers of stolen life force flowing toward the core. Platforms and walkways built by the former civilization (they got this far too). The heat is intense. The light is blinding.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Interior chamber of a massive crystal nexus. Rivers of pure energy flowing through enormous crystalline conduits converging toward a central point deeper inside. Narrow walkways and platforms built from alien metal spanning between the conduits, added by a previous civilization. Intense white-blue light from the energy flows. Heat shimmer visible. Overwhelming scale, like being inside a star. Sci-fi, grand, terrifying. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**44. `backgrounds/act5_convergence_chamber.png`** — The heart of the Convergence's local presence. A chamber where the harvested energy is compressed and transmitted off-world — feeding the greater Convergence entity somewhere in deep space. A massive apparatus of crystal and unknown matter. This is the machine that kills planets. To stop it is to save this world. To overload it might do much more.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. The heart chamber of an alien energy harvesting nexus. A massive apparatus of crystal and dark unknown matter in the center, compressing rivers of stolen planetary energy into a tight beam that fires upward through the structure into space. The machine is ancient, alien, and terrifying. Crystal formations surround it like a cathedral. The energy is almost too bright to look at. This is the machine that kills planets. Sci-fi horror, cosmic scale. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**45. `backgrounds/act5_control_spire.png`** — A control room grown into the nexus. Choir technology interfacing with something far older — the Convergence's original architecture. Consoles for managing the harvesting process. From here, the siphons can be redirected, shut down, or overloaded. But the controls are guarded and keyed to the Convergence itself.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Control room inside a crystal nexus, where alien Choir technology interfaces with something far more ancient. Organic-mechanical Choir consoles and screens alongside primordial crystalline controls of an older intelligence. Holographic displays showing the planet's energy harvesting grid. The room is a fusion of two alien technologies, neither designed for humans. Blue-purple lighting from screens, white-blue from crystal walls. Sci-fi, ominous, complex. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**46. `backgrounds/act5_stasis_gallery.png`** — Deep in the nexus: a hidden gallery of specimens the Convergence itself has kept — not the Choir's crude collection, but perfectly preserved specimens from the very first worlds it consumed, billions of years ago. Species beyond imagination. This is the Convergence's trophy room. Among them: one of the four-armed planet inhabitants, frozen in crystal, mouth open in a scream.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Hidden gallery deep inside a crystal nexus. Specimens of alien creatures from dozens of different species frozen perfectly in crystal pillars, each from a different consumed world. The specimens span billions of years of galactic history, from simple to extraordinarily complex beings. One prominent crystal pillar contains a tall four-armed alien frozen mid-scream. The gallery has a museum-like arrangement, deliberate and proud. Beautiful and deeply horrifying. Crystal glow illumination. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**47. `backgrounds/act5_weapon_assembly.png`** — A chamber the former civilization used as a staging ground for their assault on the nexus. Equipment left behind: weapon assembly stations, discarded armor, supplies. They got this close. This is where the player assembles the countermeasure weapon from components gathered across all five acts. A workbench surrounded by the ghosts of those who tried before.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Chamber inside a crystal nexus repurposed as a military staging ground by an alien civilization. Alien weapon assembly stations and workbenches. Discarded four-armed alien armor and equipment. Supply crates. Battle damage on the walls. A central workbench cleared and ready for assembly, surrounded by the detritus of a failed final assault. The crystal walls of the nexus contrast with the desperate military equipment. Grim, determined, sci-fi. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**48. `backgrounds/act5_transmission_array.png`** — The nexus's deep-space transmission array. From here, the Convergence communicates with its other harvesting operations across the galaxy. If repurposed, this array could broadcast a signal to every inhabited system within range — a warning, a weapon schematic, a call for help. The controls are alien beyond comprehension, but the Choir's interface layer makes them approachable.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. Deep space transmission array inside a crystal nexus. A massive antenna-like crystalline structure pointing upward through the nexus into space. Surrounding it: control consoles from two different alien civilizations layered on top of each other. Holographic displays showing a galaxy map with numerous marked star systems. The array crackles with potential energy. The scale is enormous. Blue-white crystal light, holographic display colors. Sci-fi, grand. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**49. `backgrounds/act5_core.png`** — The absolute center. The Convergence's core consciousness on this planet — not a machine, not a creature, but a crystalline intelligence. It thinks in energy patterns. It perceives you. It speaks, not in words but in visions: flashes of consumed worlds, of the Choir's creation, of the heat death it's trying to outrun by consuming everything. It's afraid, in its alien way. It's also merciless.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. The absolute center of an alien crystal nexus: a massive crystalline intelligence. Not a computer or a creature but a living pattern of energy and crystal, filling an enormous spherical chamber. Energy patterns flow across its surface like thoughts. The crystal formation is beautiful and terrifying, fractal and infinite. Faint ghostly images of consumed planets flicker across its surface. The chamber glows with pure white-blue light. Cosmic, incomprehensible, sublime horror. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

**50. `backgrounds/act5_escape_route.png`** — A vertical shaft leading up and out of the nexus, to the planet's surface. The former civilization carved it as an emergency exit from their assault staging ground. It's narrow, treacherous, and partially collapsed. But it's a way out — if you have a reason to leave, and if something isn't blocking the way.

> **Gemini Prompt**: `Hand-painted game background art in the style of 1990s Sierra On-Line adventure games like King's Quest V and King's Quest VI, 16:9 aspect ratio, 1920x1080. A narrow vertical shaft carved through crystal, looking upward. The shaft rises through layers of crystal nexus structure toward a distant point of natural sky light at the top. The shaft walls show tool marks from an alien civilization who carved it. Some sections are partially collapsed with rubble. Emergency handholds and a crude ladder carved into the wall. A desperate escape route through the heart of an alien structure. Claustrophobic, vertical, dramatic lighting from above. Low camera angle, as if viewed by a small creature at knee-height, emphasizing the towering scale of the environment. Painterly style, lush detailed backgrounds, rich colors, atmospheric. No text, no UI, no characters.`

---

## Game Flow

### Act 1: Specimen (~90 minutes)

**Phase**: `awakening` — Patrol interval 90s, threshold 70 (The Curator is distant, performing maintenance)

You wake in the stasis hold. Your pod malfunctioned. You're disoriented, weak, and alone among the dead and the dying.

**Immediate goals**:
1. **Search your broken pod** — find stasis fluid sample (key item for Act 5 combination)
2. **Study adjacent pods** — learn about the Choir's collection methods, find a shard of pod glass (improvised tool)
3. **Access the processing lab** — discover what happens to specimens, find surgical tools
4. **Navigate containment corridors** — avoid The Curator on its rounds
5. **Reach the security hub** — gain intel on ship layout, disable local containment locks
6. **Find the specimen archive** — learn about The Convergence and its history
7. **Reach the airlock bay** — discover your ship is gone; find emergency suit components

**Key items found**:
- Stasis fluid vial (Act 1 → used in Act 5 combination)
- Pod glass shard (improvised cutting tool)
- Surgical probe (alien tool, multiple uses)
- Containment key card (access card, functions on ship only)
- Data crystal — personal log (translation cipher fragment 1/4)
- Nutrient paste tube (consumable, used for distraction)
- Specimen tag (your own — identity proof for Act 5)

**Act 1 → Act 2 transition**: Escape through ventilation shaft to operational decks, or hack the security hub to unlock the inter-deck elevator.

---

### Act 2: The Hive (~120 minutes)

**Phase**: `infiltration` — Patrol interval 60s, threshold 50 (The Curator is actively searching; Maintenance Drones added)

The operational decks are the Choir's domain. The architecture shifts from clinical to lived-in alien. Everything is designed for beings that don't think like you.

**Immediate goals**:
1. **Navigate the bridge** — learn the ship's mission, see the harvesting operation, find star charts
2. **Access engineering** — obtain power cell for the damaged shuttle in the shuttle bay
3. **Reach the comm array** — find ship's black box recorder (key item for Act 5 ally path)
4. **Explore the armory** — find a resonance disruptor (weapon/tool against Choir tech)
5. **Enter the hive quarters** — find translation cipher fragment 2/4 in the resonance chamber
6. **Reach the shuttle bay** — repair a shuttle for planetfall
7. **Use the data core** — decrypt Convergence communications, learn about the planet below

**Key items found**:
- Ship's black box (Act 2 → used in Act 5 to prove sentience to Curator)
- Power cell (repair the shuttle)
- Resonance disruptor (weapon/tool, disrupts Choir locks and mechanisms)
- Navigation chip (required for shuttle launch; also Act 5 escape ending)
- Translation cipher fragment 2/4
- Choir resonance crystal (Act 2 → Act 5 countermeasure component)
- Bio-garden extract (combined with other ingredients for Act 5)
- Comm array schematics (needed for Act 5 signal ending)

**Combination crafting (Act 2)**:
- Pod glass shard + Bio-garden fiber = Reinforced blade
- Nutrient paste + Stasis fluid = Sedative compound (delay Choir drones)
- Containment key card + Resonance disruptor = Universal bypass (opens any ship lock)

**Act 2 → Act 3 transition**: Launch the repaired shuttle toward the planet. The Curator tries to stop you — this is the first true timed escape sequence. Success means planetfall. Failure means recapture and a harder second attempt.

---

### Act 3: Descent (~90 minutes)

**Phase**: `survival` — Patrol interval 45s, threshold 40 (Echoes — remnants of the consumed civilization, manifesting from the Convergence's energy. They don't patrol — they trigger from proximity to emotionally charged locations)

The planet's surface is a wasteland in slow-motion death. The Convergence is still actively draining it. The former civilization's ruins dot the landscape.

**Immediate goals**:
1. **Salvage the crashed shuttle** — retrieve supplies and navigation equipment
2. **Cross the wasteland** — find safe routes between landmarks
3. **Investigate the siphon tower** — understand the harvesting process up close
4. **Explore the refugee camp** — find records of the evacuation, translation cipher fragment 3/4
5. **Rest at the fungal grove** — safe haven, crafting location, resupply
6. **Navigate the echo field** — dangerous but contains key information
7. **Discover the military bunker** — find alien weapons and the planet's final battle records
8. **Reach the city gates** — enter the dead city

**Key items found**:
- Shuttle emergency beacon (can recall shuttle to a safe location for escape ending)
- Wasteland mineral sample (combined with stasis fluid for dampener in Act 5)
- Siphon crystal fragment (broken off the tower — raw Convergence energy)
- Refugee journal (translation cipher fragment 3/4)
- Fungal extract (healing/crafting ingredient)
- Echo stabilizer (alien tech from the bunker — lets you interact with Echoes safely)
- Alien sidearm (weapon from the bunker)
- Bunker defense schematics (partial weapon plans)

**Combination crafting (Act 3)**:
- Stasis fluid vial + Wasteland mineral = Energy dampener (Act 5 — suppresses Convergence energy locally)
- Siphon crystal + Resonance disruptor = Overcharge device (used to overload systems)
- Fungal extract + Sedative compound = Neural suppressant (makes you invisible to Echoes briefly)

**Act 3 → Act 4 transition**: Enter the dead city through the gates. The city's automated defenses activate when they detect non-native biology — you need the echo stabilizer to register as a "memory" of a former inhabitant.

---

### Act 4: The Dead City (~120 minutes)

**Phase**: `investigation` — Patrol interval 40s, threshold 35 (Echoes are more common in the city; **The Watcher** appears — a Convergence construct that monitors the ruins, the first sign the Convergence itself is aware of you)

The dead city is liminal horror at its peak. Everything is preserved, abandoned mid-moment. The Echoes here are more coherent — some can almost communicate. The city holds the key to fighting back.

**Immediate goals**:
1. **Explore the grand plaza** — orientation, find city map, encounter first coherent Echo
2. **Research the library** — find the civilization's studies on the Convergence, translation cipher fragment 4/4
3. **Infiltrate the war room** — learn the final battle plan, discover the weapon existed
4. **Access the research lab** — find weapon schematics, understand the countermeasure theory
5. **Search the residential block** — find personal items that unlock emotional Echoes with key information
6. **Restore the power station** — bring the city's systems back online (enables other actions)
7. **Visit the temple** — learn the civilization's prophecy about "the one who comes after"
8. **Navigate the underground railway** — fast travel between city districts
9. **Survive the echo chamber** — confront a time-fracture, learn a key revelation
10. **Open the weapon vault** — obtain countermeasure components

**Key items found**:
- City keystone (access to restricted areas)
- Translation cipher fragment 4/4 (complete the cipher → read all alien text)
- Weapon core (the countermeasure's heart — key Act 5 component)
- Defense grid controller (can reactivate the city's orbital defense satellites)
- Alien personal locket (emotional item, triggers key Echo interaction)
- Power cell adapter (bridges human/alien tech — needed to interface with multiple systems)
- Prophet's crystal (from the temple — prophetic visions of possible futures / endings)
- Railway pass token (enables underground rail travel)

**Combination crafting (Act 4)**:
- All 4 translation cipher fragments = Complete translation cipher (read all alien text in the game)
- Weapon core + Choir resonance crystal = Primed weapon core (partially assembled countermeasure)
- Power cell adapter + Navigation chip = Universal interface (interact with any alien tech)
- Overcharge device + Defense grid controller = Orbital weapon (one-shot, devastating — kamikaze ending path)

**Act 4 → Act 5 transition**: Use the underground railway's deepest tunnel, which leads beneath the city toward the nexus. Or follow the Echo of a scientist who shows you the path they took during the assault. The transition triggers the final phase and a point of no return.

---

### Act 5: The Nexus (~120 minutes)

**Phase**: `endgame` — Patrol interval 25s, threshold 20 (Everything is hunting you: Echoes, The Watcher, Convergence defense systems. The Curator has followed you from orbit — it crash-landed a shuttle to pursue you. Depending on your choices, it may be hostile or a reluctant ally.)

The Convergence nexus is overwhelming. Reality bends around it. The energy of an entire planet flows through these crystalline halls. This is the final test.

**Goals depend on chosen ending path** (multiple can be pursued simultaneously until the point of commitment):

1. **Navigate the energy conduits** — find safe paths through lethal energy flows
2. **Reach the convergence chamber** — the planet-killing machine at the heart
3. **Access the control spire** — where the harvesting can be redirected or stopped
4. **Discover the stasis gallery** — the Convergence's trophy room (optional horror/lore)
5. **Set up at the weapon assembly point** — where the former civilization staged their assault
6. **Reach the transmission array** — for the signal ending
7. **Confront the core** — face the Convergence intelligence itself
8. **Find the escape route** — the shaft to the surface for escape endings

**Key items found**:
- Convergence energy sample (pure, incredibly dangerous)
- Ancient access key (opens deeper nexus sections)
- Curator's signal device (taken from the Curator — calls the ship)
- Core interface module (allows direct communication with the Convergence)

**Final combination crafting (Act 5)**:
- Primed weapon core + Energy dampener + Siphon crystal fragment = **The Countermeasure** (fully assembled weapon that can destroy the nexus)
- Comm array schematics + Universal interface + Transmission array components = **Galactic Broadcast** (signal ending setup)
- Ship's black box + Specimen tag + Curator's signal device = **Proof of sentience** (convinces the Curator to stand down / assist)
- Bio-garden extract + Convergence energy sample + Core interface module = **Neural bridge** (interface with the Convergence directly — dark ending)

---

## Items Master List

### Base Items (50)

| # | Item | Found | Act | Key Use |
|---|------|-------|-----|---------|
| 1 | Stasis Fluid Vial | Broken pod | 1 | Combination: Energy Dampener (Act 5) |
| 2 | Pod Glass Shard | Broken pod | 1 | Improvised tool; Combination: Reinforced Blade |
| 3 | Surgical Probe | Processing lab | 1 | Fine manipulation, bypass mechanisms |
| 4 | Containment Key Card | Security hub | 1 | Ship doors; Combination: Universal Bypass |
| 5 | Data Crystal (Personal Log) | Specimen archive | 1 | Translation cipher fragment 1/4 |
| 6 | Nutrient Paste Tube | Feeding station | 1 | Distraction; Combination: Sedative Compound |
| 7 | Specimen Tag | Your stasis pod | 1 | Identity proof; Combination: Proof of Sentience |
| 8 | Emergency Suit Helmet | Airlock bay | 1 | Survive vacuum/toxic areas |
| 9 | Ventilation Map | Vent shaft scratches | 1 | Navigate vent system |
| 10 | Severed Neural Tendril | Hive quarters | 1 | Interface with Choir tech |
| 11 | Ship's Black Box | Comm array | 2 | Combination: Proof of Sentience (Act 5) |
| 12 | Power Cell | Engineering | 2 | Shuttle repair; general power |
| 13 | Resonance Disruptor | Armory | 2 | Weapon/tool; Combination: Overcharge Device |
| 14 | Navigation Chip | Bridge | 2 | Shuttle nav; Combination: Universal Interface |
| 15 | Translation Cipher Frag 2 | Hive quarters resonance chamber | 2 | Combination: Complete Cipher |
| 16 | Choir Resonance Crystal | Data core | 2 | Combination: Primed Weapon Core (Act 5) |
| 17 | Bio-Garden Extract | Hydroponics | 2 | Healing; Combination: Neural Bridge (Act 5) |
| 18 | Comm Array Schematics | Comm array | 2 | Combination: Galactic Broadcast (Act 5) |
| 19 | Shuttle Fuel Line | Shuttle bay | 2 | Shuttle repair |
| 20 | Drone Antenna | Defeated drone | 2 | Detect nearby Choir activity |
| 21 | Coolant Flask | Engineering | 2 | Cool overheated systems; emergency weapon |
| 22 | Bio-Garden Fiber | Hydroponics | 2 | Combination: Reinforced Blade |
| 23 | Shuttle Emergency Beacon | Crashed shuttle | 3 | Recall shuttle for escape ending |
| 24 | Wasteland Mineral Sample | Siphon tower base | 3 | Combination: Energy Dampener |
| 25 | Siphon Crystal Fragment | Siphon tower | 3 | Raw energy; Combination: Overcharge Device, Countermeasure |
| 26 | Refugee Journal | Refugee camp | 3 | Translation cipher fragment 3/4 |
| 27 | Fungal Extract | Fungal grove | 3 | Healing; Combination: Neural Suppressant |
| 28 | Echo Stabilizer | Military bunker | 3 | Interact safely with Echoes |
| 29 | Alien Sidearm | Military bunker | 3 | Ranged weapon, limited charges |
| 30 | Bunker Defense Schematics | Military bunker | 3 | Partial weapon plans, lore |
| 31 | Survival Rations | Refugee camp | 3 | Restore health/stamina |
| 32 | Signal Flare | Crashed shuttle | 3 | Distraction, signal |
| 33 | Climbing Pitons | Refugee camp supplies | 3 | Navigate vertical terrain |
| 34 | Radiation Badge | Bunker | 3 | Detect dangerous energy zones |
| 35 | City Keystone | Grand plaza statue | 4 | Access restricted city areas |
| 36 | Translation Cipher Frag 4 | Library | 4 | Combination: Complete Cipher |
| 37 | Weapon Core | Weapon vault | 4 | Combination: Primed Weapon Core |
| 38 | Defense Grid Controller | War room | 4 | Combination: Orbital Weapon |
| 39 | Alien Personal Locket | Residential block | 4 | Triggers key Echo interaction |
| 40 | Power Cell Adapter | Power station | 4 | Combination: Universal Interface |
| 41 | Prophet's Crystal | Temple | 4 | Prophetic visions; Act 5 guidance |
| 42 | Railway Pass Token | Underground railway | 4 | Fast travel within city |
| 43 | Resonance Tuning Fork | Temple | 4 | Communicate with coherent Echoes |
| 44 | Lab Safety Goggles | Research lab | 4 | Protect from energy flashes |
| 45 | Ancient Blueprint | Research lab | 4 | Weapon assembly instructions |
| 46 | Convergence Energy Sample | Energy conduit | 5 | Combination: Neural Bridge |
| 47 | Ancient Access Key | Stasis gallery | 5 | Opens deep nexus sections |
| 48 | Curator's Signal Device | The Curator (taken or given) | 5 | Combination: Proof of Sentience; calls ship |
| 49 | Core Interface Module | Control spire | 5 | Combination: Neural Bridge |
| 50 | Escape Shaft Key | Weapon assembly area | 5 | Opens the escape route shaft |

### Crafted Items (18 Combinations)

| # | Result | Ingredients | Act Available | Use |
|---|--------|-------------|---------------|-----|
| C1 | Reinforced Blade | Pod Glass Shard + Bio-Garden Fiber | 2 | Superior cutting tool |
| C2 | Sedative Compound | Nutrient Paste + Stasis Fluid Vial | 2 | Delay Choir drones |
| C3 | Universal Bypass | Containment Key + Resonance Disruptor | 2 | Opens any ship lock |
| C4 | Energy Dampener | Stasis Fluid Vial + Wasteland Mineral | 3 | Suppresses Convergence energy; Countermeasure component |
| C5 | Overcharge Device | Siphon Crystal Fragment + Resonance Disruptor | 3 | Overload alien systems; Combination: Orbital Weapon |
| C6 | Neural Suppressant | Fungal Extract + Sedative Compound | 3 | Brief invisibility to Echoes |
| C7 | Complete Translation Cipher | All 4 cipher fragments | 4 | Read all alien text in the game |
| C8 | Primed Weapon Core | Weapon Core + Choir Resonance Crystal | 4 | Partially assembled countermeasure |
| C9 | Universal Interface | Power Cell Adapter + Navigation Chip | 4 | Interact with any alien technology |
| C10 | Orbital Weapon | Overcharge Device + Defense Grid Controller | 4 | One-shot orbital strike (kamikaze path) |
| C11 | **The Countermeasure** | Primed Weapon Core + Energy Dampener + Siphon Crystal Fragment | 5 | Destroys the nexus (destroy ending) |
| C12 | **Galactic Broadcast** | Comm Array Schematics + Universal Interface + Transmission Array | 5 | Broadcast warning to galaxy (signal ending) |
| C13 | **Proof of Sentience** | Ship's Black Box + Specimen Tag + Curator's Signal Device | 5 | Convince the Curator to help (ally path) |
| C14 | **Neural Bridge** | Bio-Garden Extract + Convergence Energy Sample + Core Interface Module | 5 | Interface with the Convergence (dark ending) |
| C15 | Improvised Torch | Signal Flare + Bio-Garden Fiber | 3 | Light source, temporary weapon |
| C16 | Shielded Helmet | Emergency Suit Helmet + Energy Dampener | 5 | Survive high-energy nexus areas |
| C17 | Echo Communicator | Echo Stabilizer + Resonance Tuning Fork | 4 | Full two-way communication with Echoes |
| C18 | Charged Sidearm | Alien Sidearm + Power Cell | 3 | Fully powered alien weapon |

---

## Endings (6 Paths)

### Ending 1: Escape — "The Survivor" (Selfish)
**Requirements**: Navigation chip, shuttle emergency beacon, escape shaft key, and either a working shuttle OR the Curator's cooperation.

You flee. You recall your shuttle (or commandeer the Curator's), navigate out of the system, and jump to charted space. The planet dies behind you. The Convergence continues. You survive with the knowledge of what's out there — but you do nothing with it.

**Emotional tone**: Hollow victory. You lived, but at what cost? A cutscene shows the planet going dark as you fly away.

**Steps**: ~14 (moderate difficulty, requires items from Acts 1-3 and Act 5 escape route)

### Ending 2: Destroy — "The Sacrifice" (Heroic)
**Requirements**: The Countermeasure (assembled from items across Acts 1-5), ancient access key, ancient blueprint (to know where to place it).

You activate the countermeasure at the convergence chamber's heart. The nexus overloads and collapses, severing the Convergence's hold on this planet. The energy release is cataclysmic. You don't make it out. The planet begins to heal. The Choir ship, cut off from its master, goes dormant.

**Emotional tone**: Noble sacrifice. The hardest ending to achieve but the most complete victory. The planet lives.

**Steps**: ~20 (hardest — requires items from all 5 acts assembled in a specific order)

### Ending 3: Sabotage + Escape — "The Best of Both" (Golden)
**Requirements**: The Countermeasure + escape path items + a timer mechanism (Overcharge Device jury-rigged as a detonator).

You set the countermeasure on a timer, then race through the escape shaft to the surface and off-planet before it detonates. The nexus is destroyed AND you survive. This is the true "golden ending" — requires the most items, the most combinations, and a final timed escape sequence.

**Emotional tone**: Triumphant. Hard-earned. You beat the system.

**Steps**: ~24 (maximum difficulty — requires nearly every key item and combination in the game)

### Ending 4: Signal — "The Warning" (Legacy)
**Requirements**: Galactic Broadcast (assembled), transmission array access, the Complete Translation Cipher (to encode the message in universal formats).

You can't destroy the Convergence alone — it spans galaxies. But you can warn everyone. You hijack the nexus's own transmission array and broadcast everything: the Convergence's nature, the countermeasure schematics, a warning to every inhabited system in range. You may not survive the Convergence's retaliation, but you've armed the galaxy.

**Emotional tone**: Hopeful sacrifice. You might die, but you've given the galaxy a fighting chance.

**Steps**: ~18 (requires Acts 2 and 4 items primarily)

### Ending 5: Kamikaze — "The Hammer" (Destructive)
**Requirements**: Orbital Weapon (assembled), Curator's Signal Device (to recall the Choir ship), override access to the ship's navigation.

You recall the Choir vessel from orbit and use the planet's reactivated defense satellites to drive it straight into the nexus. The collision destroys both the ship and the nexus in a cataclysmic impact. You watch from the surface. The Convergence on this planet is obliterated. But the debris will make the surface uninhabitable for centuries.

**Emotional tone**: Pyrrhic victory. Maximum destruction. You survive but the planet doesn't — you've traded one death for another.

**Steps**: ~16 (requires specific Act 2 + Act 4 combination items)

### Ending 6: Transcendence — "The Bridge" (Dark/Ambiguous)
**Requirements**: Neural Bridge (assembled), Core Interface Module, prophet's crystal (for guidance through the merge).

You interface directly with the Convergence intelligence. You see what it sees: the universe winding down, entropy winning, the Convergence's desperate attempt to outlast heat death by consuming energy wherever it can find it. It's not evil — it's afraid. You merge with it, becoming a hybrid intelligence that can redirect its hunger. You are no longer human. But the harvesting stops — on this world, on every world. You've become something that transcends both species.

**Emotional tone**: Deeply ambiguous. Is this a win? You've saved every world the Convergence would have consumed. But you've ceased to exist as a person. The last scene is you/the Convergence looking out at the stars, feeling hunger, choosing restraint.

**Steps**: ~16 (requires Act 2, 4, and 5 items; the "easy" dark path, but emotionally the hardest)

---

## Killer Profiles

### The Curator (Acts 1-2, appears in Act 5)

**Background**: A specialized Choir unit responsible for the specimen collection. Taller than standard Choir drones, with additional manipulator limbs and optical sensors that glow amber. It catalogues, preserves, and maintains specimens with obsessive precision. You are its most recent acquisition — and its first escape.

**Personality**: Methodical, persistent, patient. It doesn't rush. It doesn't make mistakes. It follows patterns and routines, checking each section of its domain in sequence. When it finds evidence of your passage, it adapts its patrol route. It learns.

**Base Behavior**:
- Act 1: Check every 90s, threshold 70, thoroughness 0.2
- Act 2: Check every 60s, threshold 50, thoroughness 0.4
- Act 5 (hostile): Check every 30s, threshold 25, thoroughness 0.7
- Act 5 (ally): Does not patrol — follows you, helps with Convergence defenses

**Dialogue Samples**:
- Distant: *A subsonic hum vibrates through the walls. The Curator is somewhere on this deck, performing its rounds.*
- Approaching: *Click. Click. Click. Precise footsteps on metal grating. Amber light sweeps across the corridor ahead.*
- Searching: *The Curator's manipulator limbs unfold, probing surfaces, checking specimens. Its optical sensors pan slowly, missing nothing.*
- Evidence found: *The amber glow intensifies. The Curator pauses. Its head tilts — a mechanical gesture of recognition. It knows something is wrong.*
- Capture: *Four manipulator limbs close around you with clinical precision. No pain — it doesn't want to damage its specimen. You are carried, struggling uselessly, back to a containment cell.*

**On-Visit Effects**:
- Replaces items to their original positions
- Re-seals opened doors and vents
- Reactivates disabled security systems
- In Act 5 (hostile): Actively hunts, calls Choir drones

### Echoes (Acts 3-4, present in Act 5)

**Background**: Remnants of the planet's consumed civilization, preserved in the Convergence's energy field like images burned into a screen. They replay moments from their lives — final moments, usually. Some are coherent enough to almost communicate. Most are just loops: a figure walking through a wall, a child playing in a space that no longer exists, a soldier firing at nothing.

**Personality**: Varied. Incoherent Echoes are environmental hazards — they manifest suddenly and can be startling (raising noise). Coherent Echoes are tragic: aware enough to know they're dead, but unable to break their loop without help (Echo Stabilizer + Resonance Tuning Fork).

**Base Behavior**:
- Act 3: Check every 45s, threshold 40, thoroughness 0.3
- Act 4: Check every 40s, threshold 35, thoroughness 0.5
- Act 5: Check every 30s, threshold 25, thoroughness 0.6
- Echoes don't patrol — they trigger from proximity to emotionally significant locations

**Dialogue Samples**:
- Manifestation: *The air shimmers. A translucent figure materializes — tall, four-armed, wearing a lab coat. It doesn't see you. It's looking at something that isn't there anymore.*
- Incoherent: *The Echo stutters, its form glitching. It walks through the same three steps, turns, walks back. Again. Again. Its mouth moves but no sound comes out.*
- Coherent (with Echo Communicator): *"You... are not one of us. You are warm. Alive. How long has it been? The crystal... it took everything. We tried to stop it. Did we fail? We failed."*
- Hostile: *The Echo snaps toward you, its form distorting into something wrong — too many limbs, face stretched. A scream that sounds like static. It reaches for you.*
- Helpful: *The Echo points — deliberately, knowingly — toward a wall that looks solid. Then it walks through. On the other side: a hidden passage.*

**On-Visit Effects**:
- Manifestation raises ambient noise
- Hostile Echoes can trigger The Watcher's attention
- Coherent Echoes provide hints and directions if communicated with properly

### The Watcher (Act 4, present in Act 5)

**Background**: A Convergence defense construct. Unlike the biological Choir, The Watcher is pure crystalline energy given form. It manifests as a geometric shape — a shifting polyhedron of light that floats through the ruins, scanning for threats to the harvesting operation. It's the Convergence becoming aware that something is moving through its infrastructure.

**Personality**: Alien beyond comprehension. It doesn't think — it processes. It doesn't hunt — it optimizes. When it finds you, it doesn't capture you. It restructures reality around you: sealing exits, creating barriers, funneling you away from sensitive areas.

**Base Behavior**:
- Act 4: Check every 40s, threshold 35, thoroughness 0.5
- Act 5: Check every 25s, threshold 20, thoroughness 0.8

**Dialogue Samples**:
- Distant: *A faint geometric glow passes behind a wall. The air tastes of ozone.*
- Approaching: *Light refracts wrong. Shadows point the wrong direction. A crystalline hum builds in your teeth.*
- Scanning: *The polyhedron unfolds, faces rotating, each one a different sensor. Light beams sweep the area in mathematical patterns, covering every angle.*
- Detected: *The Watcher LOCKS. Every face orients toward you. The hum becomes a shriek. Crystal grows from the walls, sealing the doorway behind you.*
- Restructure: *The room shifts. Walls slide. A new passage opens where there wasn't one — leading away from the restricted area. The Watcher doesn't attack. It redirects.*

**On-Visit Effects**:
- Seals paths you've opened toward sensitive areas
- Creates crystal barriers that require the Energy Dampener to pass
- Alerts other Convergence defenses to your presence
- In Act 5: Directly attacks by crystallizing surfaces you touch

---

## Pattern Usage

| # | Pattern | How It's Used |
|---|---------|---------------|
| 1 | **Gateway Puzzle** | Act 1: Escape stasis pod (no prerequisites). Act 3: Enter the city (echo stabilizer required) |
| 2 | **Dependency Chain** | Cipher fragments (4 acts) → complete cipher → read weapon schematics → assemble countermeasure. Multiple 4-5 step chains |
| 3 | **The Fork** | Six endings branch from Act 5 choices. Within acts: multiple routes to objectives |
| 4 | **Progressive Reveal** | Each act reveals more about the Convergence, the Choir, and the former civilization. The full picture emerges only in Act 5 |
| 5 | **False Summit** | Act 2: Reaching the shuttle bay feels like escape — then you realize you need to go DOWN, not up. Act 5: Reaching the convergence chamber feels final, then you learn about the core |
| 6 | **Dual-Purpose Item** | Stasis fluid: health recovery AND combination ingredient. Resonance disruptor: weapon AND crafting component. Signal flare: distraction AND light source AND combination ingredient |
| 7 | **Nested Secret** | Weapon vault: biometric lock → bypass with adapted key → inner vault → weapon core behind energy barrier → disable barrier with power cell adapter |
| 8 | **Knowledge Gate** | Translation cipher gates ALL alien text. Weapon schematics gate weapon assembly. Star charts gate navigation. Each knowledge item unlocks new interactions across multiple locations |
| 9 | **Revelation Tool** | Echo Stabilizer reveals hidden Echo interactions. Echo Communicator unlocks full dialogue. Complete Cipher reveals all alien text. Prophet's Crystal shows possible futures |
| 10 | **Cross-Reference Deduction** | Bunker defense schematics + research lab notes + ancient blueprint = complete weapon assembly instructions |
| 11 | **Noise Tradeoff** | Breaking through doors (loud, fast) vs. finding keycards (quiet, slow). Using the alien sidearm (extremely loud) vs. sneaking. Interacting with Echoes (noise) vs. avoiding them |
| 12 | **Evidence Gamble** | Opening the specimen archive alerts the Curator to your intelligence level. Activating city power reveals your location to The Watcher. Each major discovery has a cost |
| 13 | **Distraction Window** | Nutrient paste draws Choir drones. Signal flare draws Echoes. Overloading a relay station draws The Watcher. Each distraction creates a timed window for other actions |
| 14 | **Ticking Clock Decision** | Shuttle launch sequence with the Curator approaching. Countermeasure timer in the golden ending. Nexus overload countdown. Multiple high-pressure timed decisions |
| 15 | **Bait and Punish** | The armory's best weapon is alarmed. The stasis gallery's ancient access key triggers Convergence defenses. Obvious high-value targets are trapped |
| 16 | **Sound Masking** | Engineering's reactor hum covers actions nearby. The siphon tower's crackle masks surface activity. The nexus's energy hum covers everything in Act 5 |
| 17 | **Trap Setting** | Sedative compound at choke points delays the Curator. Tripwire with drone antenna alerts you to approaching threats. Crystal barriers can be used defensively |
| 18 | **Red Herring** | The Choir armory's weapons are biometrically locked (useless to you, except the resonance disruptor which isn't a weapon). Golden treasures in the stasis gallery are valuable but useless for escape |
| 19 | **Emergent Combination** | 18 combinations, many requiring items from multiple acts. The deepest chain: Stasis Fluid (Act 1) → Energy Dampener (Act 3) → Countermeasure (Act 5) |
| 20 | **Multi-Path Solution** | 6 endings. Multiple routes through each act. Most objectives have 2-3 approaches. The game's core identity is player choice |
| 21 | **Rule Subversion** | The Curator follows specimen protocols — use them against it (play dead, mimick a docile specimen). The Watcher redirects you — follow its redirections to discover what it's protecting |
| 22 | **Machine World** | Power station toggle panel: route limited power to different city districts. Water valve system in the hydroponics bay controls bio-garden growth cycles |
| 23 | **Power Routing** | City power grid: limited energy, choose which systems to activate. Shuttle systems: limited power cell charge, prioritize navigation vs. weapons vs. shields |
| 24 | **Perspective Alignment** | Star chart alignment reveals hidden coordinates. Temple resonance patterns align to reveal hidden text. Observatory lens in the nexus focuses energy beams for puzzle solutions |
| 25 | **Moral Fork** | Every ending is a moral choice. Smaller forks: free other specimens (risky, noisy, compassionate) or leave them (safe, cold). Help Echoes find peace (time-consuming, rewarding) or ignore them |
| 26 | **Accomplice** | Coherent Echoes guide you through the city. The Curator becomes an ally in one Act 5 path. The former civilization's scientist Echo can explain the weapon assembly |
| 27 | **Point of No Return** | Launching the shuttle (can't return to ship). Entering the nexus (can't return to city). Activating the countermeasure timer (no going back). Each act transition is one-way |
| 28 | **Camouflage** | Replace items after searching to avoid Curator detection. Close doors behind you. The neural suppressant makes you invisible to Echoes. Hiding among stasis pods |
| 29 | **Echo** | Activating the siphon tower overcharge affects the nexus. Restoring city power alerts The Watcher. Broadcasting from the comm array draws the Choir. Distant consequences for local actions |
| 30 | **Decay Clock** | The Curator resets tampered mechanisms. The Watcher regrows crystal barriers. Echoes destabilize areas you've cleared. The planet's condition worsens over time — later acts have harsher environments |

---

## Cross-Act Item Dependency Chains

These are the items that must be found early and carried for hours before their purpose becomes clear:

### Chain 1: The Countermeasure (Destroy/Sabotage endings)
```
Act 1: Stasis Fluid Vial ──────────┐
Act 3: Wasteland Mineral ───────────┼─→ Energy Dampener (Act 3) ──────┐
Act 2: Choir Resonance Crystal ─────┤                                  │
Act 4: Weapon Core ─────────────────┼─→ Primed Weapon Core (Act 4) ───┼─→ THE COUNTERMEASURE (Act 5)
Act 3: Siphon Crystal Fragment ─────────────────────────────────────────┘
```
**Span**: Act 1 item → Act 5 final assembly. ~8 hours between finding stasis fluid and using it.

### Chain 2: The Galactic Broadcast (Signal ending)
```
Act 2: Comm Array Schematics ───────┐
Act 2: Navigation Chip ─────────────┼─→ Universal Interface (Act 4) ──┐
Act 4: Power Cell Adapter ──────────┘                                  │
Act 5: Transmission Array ─────────────────────────────────────────────┼─→ GALACTIC BROADCAST (Act 5)
```
**Span**: Act 2 items → Act 5 assembly.

### Chain 3: Proof of Sentience (Curator ally path)
```
Act 1: Specimen Tag ────────────────┐
Act 2: Ship's Black Box ───────────┼─→ PROOF OF SENTIENCE (Act 5)
Act 5: Curator's Signal Device ─────┘
```
**Span**: Act 1 item → Act 5 combination.

### Chain 4: The Translation Cipher
```
Act 1: Fragment 1 (Personal Log) ───┐
Act 2: Fragment 2 (Resonance Chamber)┼─→ COMPLETE CIPHER (Act 4)
Act 3: Fragment 3 (Refugee Journal) ─┤    ↓
Act 4: Fragment 4 (Library) ─────────┘    Gates ALL alien text in the game
```
**Span**: Fragments across Acts 1-4, assembled in Act 4, used through Act 5.

---

## Puzzle Breakdown

### Act 1 Puzzles

> **As designed.** The shipped Act 1 differs: the pod starts open (you scavenge the wreckage); there is no lab door keypad and no security sequence puzzle; the one keypad is the **glyph keypad on the lab terminal**, whose code is painted on the specimen displays across the Stasis Hold walkway gap (crossed with a grappling line crafted from a restraint strap and a carcass hook); solving it arms the Emergency Override in the security console close-up, which unlocks the floor vent grate in the Containment Corridor; and the vents are a maze with a gas passage (helmet) and a fan (jam it with the surgical probe). See `walkthrough.md`.

**1. Pod Escape (Gateway)**
- Break the cracked pod glass from inside using your elbow
- Simple interaction: look → hand → take (glass shard)

**2. Lab Access Code (Keypad)**
- Puzzle widget: keypad on the lab door
- Code learned from studying specimen log numbers on adjacent pods
- Pattern: Knowledge Gate

**3. Security Console Hack (Sequence Puzzle)**
- Puzzle widget: sequence of bio-organic buttons
- Sequence learned from the processing lab's startup routine display
- Reward: Ship layout map, containment lock override

**4. Ventilation Grate (Use Item)**
- Use surgical probe to remove ventilation grate screws
- Pattern: Dependency Chain (need probe from lab first)

### Act 2 Puzzles

**5. Bridge Access (Combination Lock)**
- Puzzle widget: Choir combination lock (resonance tones)
- Solution in data core records
- Pattern: Knowledge Gate + Cross-Reference

**6. Engineering Power Reroute (Toggle Panel)**
- Puzzle widget: toggle panel controlling power distribution
- Route power to shuttle bay without triggering alarms
- Pattern: Machine World

**7. Shuttle Repair (Multi-step)**
- Install power cell, reconnect fuel line, initialize navigation
- Each step requires a specific item
- Pattern: Dependency Chain

**8. Comm Array Override (Dial)**
- Puzzle widget: frequency dial to intercept Convergence comms
- Correct frequency from bridge star charts
- Reward: Ship's black box data, Convergence communications

### Act 3 Puzzles

**9. Siphon Tower Crystal Extraction (Noise Tradeoff)**
- Break crystal off tower (extremely loud, fast) OR carefully extract with precision tool (quiet, slow, requires reinforced blade)
- Pattern: Noise Tradeoff

**10. Bunker Door (Combination Lock)**
- Puzzle widget: alien military lock
- Code from refugee journal dates combined with bunker defense schematics
- Pattern: Cross-Reference Deduction

**11. Echo Field Navigation (Perspective Alignment)**
- Navigate by aligning your position with specific Echo manifestations
- Echoes point the safe path when viewed from the right angle
- Pattern: Perspective Alignment

**12. City Gate Authentication (Use Item)**
- Use echo stabilizer to register as a "memory" rather than a living intruder
- Pattern: Rule Subversion

### Act 4 Puzzles

**13. Library Data Access (Sequence Puzzle)**
- Puzzle widget: crystal data retrieval sequence
- Activate crystals in order shown by the library's index hologram
- Reward: Translation cipher fragment 4, Convergence research data

**14. Power Station Restoration (Toggle Panel)**
- Puzzle widget: city power grid toggles
- Limited total power — choose which districts to activate
- Pattern: Power Routing + Machine World

**15. Weapon Vault Biometric Bypass (Multi-step)**
- Alien biometric lock → use severed neural tendril + echo stabilizer + power cell adapter
- Three items from three different acts combined in sequence
- Pattern: Dependency Chain spanning acts

**16. Temple Resonance Puzzle (Dial)**
- Puzzle widget: resonance frequency dial
- Match the frequency shown in the temple murals
- Reward: Prophet's crystal, prophecy vision

**17. Echo Chamber Confrontation (Timed)**
- Survive a reality fracture — the room shifts between past and present
- Must interact with the correct objects in the correct timeline
- Pattern: Ticking Clock Decision

### Act 5 Puzzles

**18. Conduit Navigation (Sequence)**
- Cross energy conduits by timing your movement to energy pulse patterns
- Pattern: Ticking Clock

**19. Control Spire Access (Combination Lock)**
- Puzzle widget: Convergence-era lock
- Code from combining temple prophecy numbers + research lab equations
- Pattern: Cross-Reference Deduction spanning Acts 4-5

**20. Countermeasure Assembly (Multi-step)**
- Follow ancient blueprint to assemble the weapon from components
- Order matters — wrong sequence damages components
- Pattern: Dependency Chain (blueprint knowledge gates assembly)

**21. Transmission Array Calibration (Dial)**
- Puzzle widget: frequency alignment for galactic broadcast
- Use comm array schematics + star charts to target inhabited systems
- Pattern: Cross-Reference

**22. Core Confrontation (Choice)**
- Not a puzzle — a dialogue/choice tree with the Convergence intelligence
- Your choices throughout the game determine available dialogue options
- Pattern: Moral Fork + Multi-Path Solution

**23. The Final Timer (Ticking Clock)**
- Golden ending only: set the countermeasure timer and escape the nexus
- Navigate back through collapsing corridors under extreme time pressure
- Pattern: Ticking Clock + Point of No Return

---

## Solution Paths (Summary)

| Ending | Key Items | Key Combinations | Steps | Difficulty |
|--------|-----------|------------------|-------|------------|
| Escape | Nav chip, beacon, shaft key | None required | ~14 | Medium |
| Destroy | Stasis fluid, mineral, crystal, weapon core, siphon frag, blueprint | Countermeasure (3-part) | ~20 | Hard |
| Sabotage+Escape | All Destroy items + escape items + overcharge device | Countermeasure + timer setup | ~24 | Extreme |
| Signal | Comm schematics, nav chip, adapter, cipher frags, transmission array | Galactic Broadcast + Cipher | ~18 | Hard |
| Kamikaze | Overcharge device, grid controller, Curator's signal | Orbital Weapon | ~16 | Medium-Hard |
| Transcendence | Bio-garden extract, energy sample, core module, prophet's crystal | Neural Bridge | ~16 | Medium |

---

## Schema Considerations: Acts

The existing phase system supports act-based structure. Each act maps to a phase with `starts_when` conditions gating progression. Recommended schema additions for long-format adventures:

- **`act`** field on phases (integer) — groups phases into acts for UI display
- **`act_title`** field — display name for the act
- **`point_of_no_return`** boolean on phase transitions — warns player before committing
- **`available_views`** on phases — restricts which views are accessible per act (prevents backtracking to completed acts)

These are backward-compatible additions that don't affect simpler adventures.
