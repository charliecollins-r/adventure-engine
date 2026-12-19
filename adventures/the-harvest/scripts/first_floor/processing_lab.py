"""Processing Lab: The scalpel, the straps (the line's first half), the sample jar, and the terminal whose keypad takes the code and arms the override.

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_processing_lab ────────────────────────────────────────────────────────────────────────────────────────
PROCESSING_LAB_LIGHTS = {
    "lights": [
        light(0.3, 0.25, 0.25, [60, 200, 140], 0.5, 0.3, 0.3, 0),
        light(0.7, 0.3, 0.2, [50, 180, 120], 0.6, 0.25, 0.22, 1.5),
        light(0.5, 0.1, 0.3, [200, 150, 50], 0.2, 0.15, 0.18, 0.8),
    ],
    "flicker": True,
}

act1_processing_lab = {
    "id": "act1_processing_lab",
    "name": "Processing Lab",
    "objects": [
        "idle_lab_tube",
        "idle_lab_eye",
        "examination_tables",
        "instrument_rack",
        "sample_jars",
        "lab_startup_display",
        "anatomy_display",
        "restraint_straps",
        "corridor_drag_marks",
        "corridor_organic_growth",
        "nav_act1_processing_lab_to_act1_containment_corridor",
        "lab_hunter_drone",
        "alarm_hunter_processing_lab",
    ],
    "ambient_audio": "audio/ambient_lab.mp3",
    "background_key": "act1_processing_lab",
    "background_file": "backgrounds/act1_processing_lab.webp",
    "sprite_filter": "brightness(0.86) saturate(0.85)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF)
    "hints": [
        H("The surgical instruments and the data screens in this lab are worth a closer Look.",
          nudge="A lab. Tools, screens, jars. Somebody's workshop.", nudge_voice=VO("pl_nudge_lab")),
        H("A tool from the instrument rack would do me.", when=[NHAS("surgical_probe")],
          nudge="Those instruments on the rack look sharp. Sharp is useful.", nudge_voice=VO("pl_nudge_sharp")),
        H("The wall screens lead to a terminal whose keypad wants four characters in the right order.", when=[HAS("surgical_probe"), NF("terminal_unlocked")],
          nudge="That terminal wants a code. I've seen alien writing on this deck somewhere.", nudge_voice=VO("pl_nudge_code")),
        H("One sample jar on the lower shelf is empty and cracked open, good for carrying a liquid.", when=[NHAS("empty_sample_jar"), NF("stasis_fluid_collected"), HAS("surgical_probe"), F("keth_sleep_water_told")],
          nudge="One of those jars on the shelf isn't like the others.", nudge_voice=VO("pl_nudge_jar")),
        H("The straps held creatures far bigger than me, so they'd hold my weight, and the scalpel can cut one where my hands can't.", when=[
            HAS("surgical_probe"),
            ST("restraint_straps", "default"),
            NF("gap_crossed"),
            NHAS("grappling_line"),
        ], nudge="Those straps held something big. They'd hold me.", nudge_voice=VO("pl_nudge_straps")),
        H("The terminal armed the emergency override in the Security Hub, across the corridor.", when=[F("terminal_unlocked"), NF("security_locks_overridden")],
          nudge="The terminal woke something up across the corridor.", nudge_voice=VO("pl_nudge_woke")),
        H("The lab terminal is unlocked and the deck's locks are open, so the rest is out there.", when=[F("terminal_unlocked"), F("security_locks_overridden")]),
        H("A hunter drone is guarding the terminal, so I touch nothing near it and leave the lab until it gives up.", when=[F("hunter_in_lab")]),
    ],
    "character": {"x": 440, "y": 650, "facing": "down", "sprite_set": "idle"},
    "ambient_lighting": PROCESSING_LAB_LIGHTS,
    "walk_area": {
        **FLOOR("act1_processing_lab"),   # traced from its floor mask (scripts/build_floor_masks.py)
        "depth_scale": {"far_y": 367, "far": 0.3, "near_y": 719, "near": 1.4},   # round 13: he grows to the front edge (a stretcher top at his hip)
    },
    "lighting_variants": deck_lighting(PROCESSING_LAB_LIGHTS),
    # dust turning in the cold light under the two big ceiling lamps (behind him; still under reduced motion)
    "particles": [
        {"kind": "drift", "region": [[85, 125], [200, 125], [240, 390], [60, 390]], "count": 9, "angle": 100,
         "spread": 30, "speed": 4, "sway": 3, "size": [1, 2], "period": [8, 14], "color": [205, 240, 255], "opacity": 0.24},
        {"kind": "drift", "region": [[815, 130], [895, 130], [930, 380], [790, 380]], "count": 6, "angle": 100,
         "spread": 30, "speed": 4, "sway": 3, "size": [1, 2], "period": [8, 14], "color": [205, 240, 255], "opacity": 0.2},
    ],
}

# ── the view act1_lab_terminal_closeup ──────────────────────────────────────────────────────────────────────────────────
act1_lab_terminal_closeup = {
    "id": "act1_lab_terminal_closeup",
    "name": "Lab Terminal — Close-up",
    "objects": ["lab_terminal_screen", "lab_override_glyph", "lab_terminal_keypad", "lab_terminal_data_left", "lab_terminal_data_right"],
    "background_key": "act1_lab_terminal_closeup",
    "background_file": "closeups/lab_terminal.webp",
    "back_label": "Processing Lab",
    "hints": [
        H("The four characters are on the cataloguer's specimen screens, across the gap in the Stasis Hold.", when=[NF("lab_code_known")],
          nudge="Four symbols, in order. I've seen this script somewhere on this deck. Guessing would take all week.", nudge_voice=VO("lt_nudge_symbols")),
        H("I've memorised the four characters in order, and the ship's keypads use the same script.", when=[ALL(F("lab_code_known"), NF("terminal_unlocked"))]),
        H("The terminal is unlocked, and it armed the emergency override at the security console.", when=[F("terminal_unlocked")]),
    ],
    "ambient_audio": "audio/ambient_lab.mp3",
    "enter_sound": None,
    # once it's unlocked the picture answers the lines: the keys glow green (a light) and the red symbol the lines speak
    # of pulses at the foot of the big screen (lab_override_glyph: the ship's own glyph, the same mark as on the button)
    "lighting_variants": [{"when": [F("terminal_unlocked")], "lighting": {"lights": [
        light(0.375, 0.705, 0.09, [90, 255, 160], 0.5, 0.25, 0.55, 0),
    ]}}],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

# the red symbol on the unlocked terminal: one glyph of the ship's script (scripts/build_override_glyph.py), the mark on
# the Security Hub's override cap, pulsing red under the bottom text rows (the voiced line: "A red symbol pulses")
_GLYPH = sidecar("override_glyph.json")["override_glyph_screen"]
lab_override_glyph = prop("lab_override_glyph", "Red Symbol", 500, 428,
    sprite_file("sprites/override_glyph_screen.png", scale=round(40 / _GLYPH["frame_height"], 4), filter=LIT_BY_ITSELF,
                pass_through=True, glow={"color": [255, 40, 30], "radius": 14, "period": 1.1, "brightness": 1.7, "low": 0.3}),
    visible_when=[F("terminal_unlocked")])

examination_tables = obj("examination_tables", "Examination Tables",
    "Long tables with organic restraints, made for specimens much bigger than me.",
    179, 382, 237, 120, color="#2a2a3a", label="Tables",
    interactions=[
        I("look", M("Two examination tables, their organic clamps sized for things far larger than a man. They've seen a lot of use.", voice=VO("pl_tables_look"))),
        I("hand", M("I touch the restraints and they twitch, sensing a meal of biomass. I step back quickly.")),
        I("move", M("I put my shoulder to the table. The table, which weighs about as much as a car, does not notice.")),
        I("talk", M("\"How many went through here before me?\" The straps are worn shiny where the buckles bite.")),
        I("use_item", M("I tap the table with the scalpel. The surface gives like a bruise. I stop."), item="surgical_probe"),
        I("use_item", M("I put my tag down on the table. It looks far too at home there. I take it back."), item="specimen_tag"),
    ])

instrument_rack = obj("instrument_rack", "Surgical Instrument Rack",
    "A rack of alien surgical tools: curved bone-like instruments, probes and extractors.",
    # on the near table, among its painted tools, where he can reach it from the open floor (owner, Dec 17 2026: no
    # walking between the tables, so the tray left the far table)
    575, 556, 54, 24, walk_to=(452, 608, "right"), visual={"color": "#3a3a4a", "label": "Tools", "animation": "glimmer"},
    shadow={"offset_x": 0, "offset_y": -2, "opacity": 0.7, "width": 60, "height": 10},
    # frame 1: the tray without the small scalpel (scripts/defringe_props.py), so the tray stays once it's taken
    sprite=sprite_file("sprites/instrument_rack.png", columns=2, scale=0.044, hit_min=44,
                       frame_when=[{"when": [F("surgical_probe_taken")], "frame": 1}, {"when": [], "frame": 0}]),
    interactions=[
        I("look", M("Grown surgical tools in their tray, and a gap at the end of the row where the small scalpel was. It looks like a missing tooth."), when=[F("surgical_probe_taken")]),
        I("look", M("Grown surgical tools, laid out with obsessive care. Most are made for bigger hands than mine, but a small scalpel near the bottom looks manageable: a needle tip on one end, a wicked little blade along the other.", voice=VO("pl_rack_look"))),
        I("hand", [
            M("I take the smallest scalpel: needle point, razor edge, all one piece of polished bone. Made for cutting Choir things. Stiff enough to jam a gear, too.", voice=VO("pl_scalpel_take")),
            ADD("surgical_probe"),
            SF("surgical_probe_taken"),
        ], when=[NF("surgical_probe_taken")]),
        I("hand", M("Everything left in the tray is sized for a surgeon twice my height. One scalpel will do."), when=[F("surgical_probe_taken")]),
        I("move", M("I give the tray a tug. It is grown into the table, and the tools on it clink like teeth.")),
        I("talk", M("None of these tools match any surgery I know, which is not reassuring.")),
    ], look_range=100)

sample_jars = obj("sample_jars", "Sample Jars",
    "Shelves of preserved biological samples in sealed jars.",
    23, 116, 155, 330, visual={"color": "#3a4a3a", "label": "Jars", "animation": "glimmer"},
    interactions=[
        I("look", M("Sealed jars of tissue and organs. I spot a heart and an eye and stop looking. One jar on the lower shelf has a cracked seal, its contents dried to a crust.", voice=VO("pl_jars_look_cracked")), when=[NHAS("empty_sample_jar"), NF("stasis_fluid_collected")]),
        I("look", M("Sealed jars of tissue and organs. I spot a heart and an eye and stop looking.")),
        I("hand", [
            M("One jar on the lower shelf is cracked open, its contents dried to a crust. I pry it free. The jar itself is intact: good for collecting samples.", voice=VO("pl_jar_take")),
            ADD("empty_sample_jar"),
            ANIM("sample_jars"),
        ], when=[NHAS("empty_sample_jar"), NF("stasis_fluid_collected")]),
        I("hand", M("I reach toward the jars and pull back. Their contents shift when my shadow falls on them.")),
        I("move", M("The jars are grown into their recesses. Also, I'd really rather not hold one.")),
        I("talk", M("I whisper to the nearest jar. The pale thing inside turns toward the sound.")),
        I("use_item", M("One more jar of amber goo on a shelf full of them. Mine stays with me."), item="stasis_fluid_vial"),
    ], look_range=180)

lab_startup_display = obj("lab_startup_display", "Lab Data Screens",
    "Screens cycling through biological data and procedures.",
    222, 173, 124, 209, walk_to=(330, 606, "left"), visual={"color": "#1a3a4a", "label": "Screens", "animation": "pulse"},
    interactions=[
        I("look", M("Not with the hunter drone hanging right beside it. I'll leave the lab and come back when it's gone."), when=[F("hunter_in_lab")]),
        I("hand", [
            M("I reach for the terminal. The drone's lens snaps onto me."),
            DIE("Caught", "You reached past a hunter drone to touch its terminal. It pins your hand to the keys and hums until its owner comes to look. Next time, leave the lab and let it lose interest.", sound="audio/deaths/caught_drone.mp3"),
        ], when=[F("hunter_in_lab")]),
        I("look", [
            M("The screens cycle through intake, classification, preservation, disposal. Below them, a terminal with an alien keypad. I lean in...", voice=VO("pl_screens_look")),
            ANIM("lab_startup_display"),
            VIEW("act1_lab_terminal_closeup"),
        ]),
        I("hand", [
            M("I step up to the screens and the terminal beneath them..."),
            ANIM("lab_startup_display"),
            VIEW("act1_lab_terminal_closeup"),
        ]),
        I("move", M("It's grown into the wall, wired in like a nerve.")),
        I("talk", M("\"Hello?\" The symbols scroll on without me. I feel like I've just tried French on a fax machine.")),
    ], look_range=160)

anatomy_display = obj("anatomy_display", "Anatomy Display",
    "A large holographic screen showing anatomical cross-sections.",
    838, 95, 122, 300, visual={"color": "#1a3a2a", "label": "Anatomy Screen", "animation": "pulse"},
    interactions=[
        I("look", M("Cross-sections of... me. A human nervous system in green lines, the pain receptors picked out in red, filed beside dozens more species mapped just as thoroughly. Catalogued.")),
        I("talk", M("\"I'm not just a number.\" The hologram flips to a little drawing of a man talking to a box, filed under something with a lot of red ticks. Noted.")),
    ], look_range=160)

restraint_straps = obj("restraint_straps", "Restraint Straps",
    "Leather-like straps on the examination table, worn smooth by struggling.",
    587, 508, 137, 193, color="#4a3a2a", label="Restraints", walk_to=(458, 660, "right"),
    interactions=[
        I("look", M("Thick straps, worn smooth. The buckles fit something far bigger, but new holes are punched in my size.", voice=VO("pl_straps_look")), when=[ST("restraint_straps", "default")]),
        I("look", M("One strap hangs severed where I cut it free. The rest can stay for the next guest."), when=[ST("restraint_straps", "cut")]),
        I("hand", M("Impossibly strong. I won't tear one loose by hand. I need something that cuts this stuff."), when=[ST("restraint_straps", "default")]),
        I("hand", M("I've already cut a strap free. One is all I need."), when=[ST("restraint_straps", "cut")]),
        I("use_item", [
            M("I slip the scalpel's edge under a strap at the bolt. Choir tool, Choir material: it parts like wet paper. A long strap comes free, buckle and all, strong enough to hold me.", voice=VO("pl_strap_cut")),
            ADD("restraint_strap"),
            SS("restraint_straps", "cut"),
            SF("restraint_strap_cut"),
            SCORE("restraint_strap_cut", 2),
            SOUND("discovery"),
        ], when=[ST("restraint_straps", "default")], item="surgical_probe"),
        I("use_item", M("I've already cut a strap free. One is all I need."), when=[ST("restraint_straps", "cut")], item="surgical_probe"),
        I("use_item", M("The glass shard skates across the strap without a mark. I need a proper cutting tool, one made for this ship's materials."), when=[ST("restraint_straps", "default")], item="pod_glass_shard"),
        I(
            "use_item",
            M("I've already cut a strap free."),
            when=[ST("restraint_straps", "cut")],
            item="pod_glass_shard",
        ),
        I("talk", M("\"Who did they keep here?\" The straps don't say. The holes punched in my size say enough.")),
        I("move", M("The straps are bolted to the table. I'd have to cut one free.")),
    ], look_range=170)

corridor_drag_marks = obj("corridor_drag_marks", "Drag Marks",
    "Deep scratches and dark stains on the lab floor. Something was dragged across here recently.",
    520, 544, 170, 116, visible=False, color="#3a1a1a", label="Marks",
    sprite=sprite_file("sprites/drag_marks.png", scale=0.14, filter=LIT_BY_ITSELF),
    interactions=[
        I("look", M("Claw gouges leading to the examination tables, dark stains beside them. They weren't here the first time I came in, and whatever made them didn't walk out.")),
        I("hand", M("Five parallel grooves under my fingers. Claws, or fingers, and whoever made them didn't want to go.")),
        I("talk", M("Claw marks don't make conversation. Their message is clear enough anyway: don't get caught.")),
    ])

def FLINCH(line):
    """The growth's flinch: it flares (sprite.glow on growth_flinching) with the line, and settles 2 s later. The beats
    follow him out of the room (in_view False), so the flag never stays set."""
    return [SEQ(BEAT(SF("growth_flinching"), line), BEAT(SF("growth_flinching", "false"), wait=2), in_view=False)]


corridor_organic_growth = obj("corridor_organic_growth", "Organic Wall Growth",
    "A patch of glowing growth that has spread across the lab wall since I was last here.",
    377, 542, 75, 161, visible=False, color="#1a3a1a", label="Growth",
    sprite=sprite_file("sprites/organic_growth.png", columns=4, frame_rate=2, scale=0.22, filter=LIT_BY_ITSELF,
                       # it flares for a moment when he touches it (the Hand below): one quick pulse, then it settles
                       glow={"color": [150, 255, 170], "radius": 14, "period": 0.9, "brightness": 1.8,
                             "when": [F("growth_flinching")]}),
    interactions=[
        I("look", M("Glowing growth spreads where the wall was damaged. The ship is healing itself. I'm not in a ship so much as inside something.")),
        I("hand", FLINCH(M("Warm and damp. It flinches at my touch, glows brighter, then settles. Disgusting, and I can't stop poking it.")), when=[NHAS("pod_glass_shard")]),
        I("hand", FLINCH(M("It flinches and glows. I could cut it with the glass shard, but that might rouse the ship's immune system, and whatever patrols the deck.")), when=[HAS("pod_glass_shard")]),
        I("talk", M("I murmur to the growth. It pulses back, or it was going to pulse anyway. Hard to tell with a living ship.")),
        I("use_item", [
            M("I slice the growth with the shard. Beneath, scratched in a shaking human hand: \"M. OKAFOR. RELAY CREW. DAY 3. THE TALL ONE WATCHES THE MONITORS.\" The growth closes over it again. Somebody else was here. Somebody with a name.", journal=True, voice=VO("okafor_scrawl")),
            SF("scrawl_read"),
            SF("growth_cut_open"),
            SCORE("growth_cut_open", 3),
            SOUND("discovery"),
            SF("previous_escape_known"),
        ], when=[HAS("pod_glass_shard"), NF("growth_cut_open")], item="pod_glass_shard"),
    ])

nav_act1_processing_lab_to_act1_containment_corridor = obj("nav_act1_processing_lab_to_act1_containment_corridor", "Back Archway",
    "A passage leading to the Containment Corridor.",
    559, 45, 139, 323, color="rgba(70, 130, 180, 0.25)", label="Archway",
    interactions=[
        I("look", M("A wide archway at the back of the lab leads to the Containment Corridor. Orange light flickers beyond.")),
        I("move", [
            IF([F("hunter_in_lab")], [
                SF("hunter_in_lab", "false"),
                HIDE("lab_hunter_drone"),
                M("Behind me, the hunter drone gives up on the empty room and folds itself back into the ceiling."),
            ]),
            IF([F("corridor_visited"), NF("cat_petted")], [SHOW("black_cat"), SF("cat_seen")]),
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 230, "y": 554, "facing": "right"}),
            M("I pass under the archway into the Containment Corridor."),
        ]),
        I("hand", M("The doorframe contracts slightly under my palm. The ship knows I'm here.")),
        I("talk", M("Out in the corridor I at least have choices about where to go.")),
    ])

lab_hunter_drone = obj("lab_hunter_drone", "Hunter Drone",
    "A hunter drone guarding the lab terminal.",
    300, 610, 80, 120, visible=False, color="rgba(200, 60, 60, 0.2)", label="Hunter drone", walk_to=False,
    shadow={"width": 46, "height": 10, "opacity": 0.4, "offset_y": 18, "color": "rgba(4,22,20,0.95)"},
    sprite=sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.25),
    interactions=[
        I("look", M("A hunter drone hangs by the terminal, lens sweeping, humming the same three notes over and over like a song it is proud of. Waiting for whoever tripped the alarm. Touch nothing near it. Leave the lab and let it lose interest.", voice=VO("pl_drone_look"))),
        I("hand", [
            M("I reach for the drone. It is much faster than I am."),
            DIE("Caught", "You reached for a hunter drone. It was faster, and it had been waiting all day for someone to try. Next time, get out of its room and let it fold back into the ceiling.", sound="audio/deaths/caught_drone.mp3"),
        ]),
        I("talk", M("Its lens snaps toward my voice. I stop talking.")),
    ])

alarm_hunter_processing_lab = obj("alarm_hunter_processing_lab", "Hunter Drone",
    "A hunter drone, answering the alarm.",
    # over the aisle between the tables, off the open floor he walks (the floor stops in front of the tables)
    515, 572, 80, 120, visible=False, color="rgba(200, 60, 60, 0.2)", label="Hunter drone", walk_to=False,
    shadow={"width": 46, "height": 10, "opacity": 0.42, "offset_y": 18, "color": "rgba(34,4,4,0.95)"},
    sprite=sprite_file("sprites/hunter_drone.png", columns=4, frame_rate=4, scale=0.25),
    interactions=[
        I("look", M("It hangs over the tables, its lens going from strap to strap. Counting.")),
    ])

lab_terminal_screen = obj("lab_terminal_screen", "Main Display",
    "A large green screen showing an alien organism diagram with alien annotations.",
    173, 29, 607, 444, color="rgba(60, 200, 140, 0.1)", label="Screen",
    interactions=[
        I("look", M("A spiny, many-limbed organism drawn in green lines, framed by curling alien script. The screen is locked to this display."), when=[NF("terminal_unlocked")]),
        I("look", [
            M("The screen cycles processing schedules. The current harvest: the third planet, and beside it a ring of seven marks, six already dark. The same seven as my tag. It isn't counting down to me. It's counting down to everyone. A red symbol pulses at the bottom of the screen, and somewhere across the deck something clunks, like a safety catch coming off.", voice=VO("lt_screen_schedule"), journal=True),
            SOUND("discovery"),
            SF("terminal_data_read"),
            SCORE("terminal_data_read", 2),
        ], when=[F("terminal_unlocked"), NF("terminal_data_read")]),
        # he knows the button only once he has been in Security (curator_glimpsed: set on his first entry there)
        I("look", M("Earth is still on the harvesting schedule. I have to stop this ship, or warn someone. The red symbol at the foot of the screen keeps pulsing: the button in Security is waiting for me."), when=[F("terminal_data_read"), F("curator_glimpsed")]),
        I("look", M("Earth is still on the harvesting schedule. I have to stop this ship, or warn someone. The red symbol keeps pulsing. Whatever it armed is somewhere on this deck."), when=[F("terminal_data_read")]),
        I("hand", M("The screen ripples like warm, wet skin. Living tissue, not a monitor.")),
        I("talk", M("I say a word to the screen. The script along its edge rearranges itself, then settles.")),
    ])

lab_terminal_keypad = obj("lab_terminal_keypad", "Alien Keypad",
    "A small keypad with alien characters etched into bio-organic keys.",
    300, 471, 125, 83, state="locked",
    visual={"color": "rgba(60, 200, 140, 0.15)", "label": "Keypad", "animation": "pulse"},
    interactions=[
        I("look", M("Eight bio-organic keys, each etched with an alien character like those around the ship. It wants four, in the right order.", voice=VO("lt_keypad_look")), when=[NF("terminal_unlocked")]),
        I("look", M("The keypad glows a steady green. The terminal is unlocked."), when=[F("terminal_unlocked")]),
        I("hand", WIDGET("lab_terminal_lock"), when=[NF("terminal_unlocked")]),
        I("hand", M("The keypad is already green and the terminal unlocked. No need to enter the code again."), when=[F("terminal_unlocked")]),
        I("talk", M("\"Open sesame.\" The keypad, which has never heard of Ali Baba, stays shut.")),
        I("use_item", M("Picking an organic lock with a scalpel. The keys clench around the tip like gums. Let's not."), item="surgical_probe"),
        I("use_item", M("Picking an organic lock with a shard of glass. The keys clench around it like gums. Let's not."), item="pod_glass_shard"),
        I("use_item", M("I wave my tag at the keys. They don't care who I am. They want four characters."), item="specimen_tag"),
    ])

lab_terminal_data_left = obj("lab_terminal_data_left", "Processing Status",
    "A small monitor showing processing status and system diagnostics.",
    425, 469, 93, 90, color="rgba(60, 200, 140, 0.1)", label="Status",
    interactions=[
        I("look", M("A green schematic of pathways and nodes, locked to this diagnostic view."), when=[NF("terminal_unlocked")]),
        I("look", [
            M("A processing queue now, in pictures: a row of tags, mine among them, marching toward a drawing of a head full of wires. No thank you."),
            SOUND("discovery"),
            SF("integration_schedule_known"),
            SCORE("integration_schedule_known", 2),
        ], when=[F("terminal_unlocked")]),
        I("hand", M("The same warm, damp membrane as the main screen. The keypad controls it.")),
        I("talk", M("The processing queue scrolls on. Every entry ends in the same red mark.")),
    ])

lab_terminal_data_right = obj("lab_terminal_data_right", "Specimen Registry",
    "A small monitor showing specimen classification records.",
    517, 471, 125, 77, color="rgba(60, 200, 140, 0.1)", label="Registry",
    interactions=[
        I("look", M("Rows of alien characters and numbers: a specimen registry, locked behind the same code as the main terminal."), when=[NF("terminal_unlocked")]),
        I("look", [
            M("Under a picture of a yellow star and its blue third planet: seventeen little portraits. A cat. A dog. A cow. A man. Us. They've been sampling Earth for years.", voice=VO("lt_registry_earth")),
            IF([F("corridor_visited"), ANY(F("cat_petted"), F("cat_seen"))], [M("So that's where the black cat came from. It got out, like me.")]),
        ], when=[F("terminal_unlocked")]),
        I("hand", M("I can't work this display directly. The keypad controls all the terminal's screens.")),
        I("talk", M("A lock symbol, and under it something like a clock, counting.")),
        I("use_item", [
            M("The registry knows my tag. Up comes a little primate, a blue planet, and a brain drawn in angry red, circled twice. They've noticed I'm stubborn. I'm flattered, and terrified."),
            SOUND("discovery"),
            SF("full_record_known"),
            SCORE("full_record_known", 2),
        ], when=[F("terminal_unlocked")], item="specimen_tag"),
    ])

VIEWS = [act1_processing_lab, act1_lab_terminal_closeup]
lab_idle = [IDLE("lab_tube", "Ceiling tube"), IDLE("lab_eye", "Green eye-light")]

OBJECTS = [
    *lab_idle,
    examination_tables,
    instrument_rack,
    sample_jars,
    lab_startup_display,
    anatomy_display,
    restraint_straps,
    corridor_drag_marks,
    corridor_organic_growth,
    nav_act1_processing_lab_to_act1_containment_corridor,
    lab_hunter_drone,
    alarm_hunter_processing_lab,
    lab_terminal_screen,
    lab_override_glyph,
    lab_terminal_keypad,
    lab_terminal_data_left,
    lab_terminal_data_right,
]
