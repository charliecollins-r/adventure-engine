"""Processing Lab: The scalpel, the straps (the line's first half), the sample jar, and the terminal whose keypad takes the code and arms the override.

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_processing_lab ─────────────────────────────────────────────────────────────────────────────────
act1_processing_lab = {
    "id": "act1_processing_lab",
    "name": "Processing Lab",
    "objects": [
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
    "room_animation": "flicker",
    "hints": [
        {
            "text": "A specimen processing lab. The surgical instruments and data screens are worth investigating.",
            "when": [],
        },
        {
            "text": "The instrument rack holds alien surgical tools: take one as a makeshift tool. The sample jars on the shelf might be useful too.",
            "when": [NHAS("surgical_probe")],
        },
        {
            "text": "A sample jar on the lower shelf is empty and cracked open. You could collect liquids in it.",
            "when": [NHAS("empty_sample_jar"), {"type": "flag_not", "flag": "stasis_fluid_collected"}, HAS("surgical_probe")],
        },
        {
            "text": "The data screens on the wall lead to a terminal with an alien keypad. It wants four characters in the right order.",
            "when": [HAS("surgical_probe"), {"type": "flag_not", "flag": "terminal_unlocked"}],
        },
        {
            "text": "The restraint straps held creatures far bigger than you, so they'd hold your weight. Your hands can't tear them; something made to cut this ship's materials might.",
            "when": [HAS("surgical_probe"), ST("restraint_straps", "default"), NF("gap_crossed"), NHAS("grappling_line")],
        },
        {
            "text": "The terminal armed the emergency override at the security console. The Security Hub is off the corridor.",
            "when": [F("terminal_unlocked"), {"type": "flag_not", "flag": "security_locks_overridden"}],
        },
        {
            "text": "You've unlocked the lab terminal and opened the deck's locks. Keep exploring.",
            "when": [F("terminal_unlocked"), F("security_locks_overridden")],
        },
        {
            "text": "A hunter drone is guarding the terminal. Don't touch anything near it: leave the lab, and it will give up.",
            "when": [F("hunter_in_lab")],
        },
    ],
    "character": {"x": 440, "y": 650, "facing": "down", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.3,
                "y": 0.25,
                "radius": 0.25,
                "color": [60, 200, 140],
                "pulse_speed": 0.5,
                "pulse_amount": 0.3,
                "alpha": 0.3,
                "phase": 0,
            },
            {
                "x": 0.7,
                "y": 0.3,
                "radius": 0.2,
                "color": [50, 180, 120],
                "pulse_speed": 0.6,
                "pulse_amount": 0.25,
                "alpha": 0.22,
                "phase": 1.5,
            },
            {
                "x": 0.5,
                "y": 0.1,
                "radius": 0.3,
                "color": [200, 150, 50],
                "pulse_speed": 0.2,
                "pulse_amount": 0.15,
                "alpha": 0.18,
                "phase": 0.8,
            },
        ],
        "flicker": True,
    },
    "walk_area": {
        "floor": [
            [124, 663],
            [154, 720],
            [504, 720],
            [504, 703],
            [499, 680],
            [493, 662],
            [478, 633],
            [474, 561],
            [474, 511],
            [574, 506],
            [618, 373],
            [587, 405],
            [544, 418],
            [560, 453],
            [459, 458],
            [455, 554],
            [409, 567],
            [348, 606],
            [312, 602],
            [237, 570],
            [150, 559],
            [120, 564],
            [109, 596],
        ],
        "depth_scale": {"far_y": 367, "far": 0.3, "near_y": 544, "near": 1},
    },
    "lighting_variants": [
        {
            "when": [F("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.3,
                        "y": 0.25,
                        "radius": 0.25,
                        "color": [60, 200, 140],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.3,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.7,
                        "y": 0.3,
                        "radius": 0.2,
                        "color": [50, 180, 120],
                        "pulse_speed": 0.6,
                        "pulse_amount": 0.25,
                        "alpha": 0.22,
                        "phase": 1.5,
                    },
                    {
                        "x": 0.5,
                        "y": 0.1,
                        "radius": 0.3,
                        "color": [200, 150, 50],
                        "pulse_speed": 0.2,
                        "pulse_amount": 0.15,
                        "alpha": 0.18,
                        "phase": 0.8,
                    },
                    {
                        "x": 0.5,
                        "y": 0.3,
                        "radius": 0.75,
                        "color": [255, 30, 30],
                        "pulse_speed": 2.2,
                        "pulse_amount": 0.6,
                        "alpha": 0.2,
                    },
                ],
                "flicker": True,
            },
        },
        {
            "when": [F("curator_glimpsed"), NF("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.3,
                        "y": 0.25,
                        "radius": 0.25,
                        "color": [60, 200, 140],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.3,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.7,
                        "y": 0.3,
                        "radius": 0.2,
                        "color": [50, 180, 120],
                        "pulse_speed": 0.6,
                        "pulse_amount": 0.25,
                        "alpha": 0.22,
                        "phase": 1.5,
                    },
                    {
                        "x": 0.5,
                        "y": 0.1,
                        "radius": 0.3,
                        "color": [200, 150, 50],
                        "pulse_speed": 0.2,
                        "pulse_amount": 0.15,
                        "alpha": 0.18,
                        "phase": 0.8,
                    },
                    {
                        "x": 0.5,
                        "y": 0.35,
                        "radius": 0.8,
                        "color": [255, 30, 25],
                        "pulse_speed": 1.1,
                        "pulse_amount": 0.65,
                        "alpha": 0.13,
                    },
                ],
                "flicker": True,
            },
        },
    ],
}

# ── the view act1_lab_terminal_closeup ───────────────────────────────────────────────────────────────────────────
act1_lab_terminal_closeup = {
    "id": "act1_lab_terminal_closeup",
    "name": "Lab Terminal — Close-up",
    "objects": ["lab_terminal_screen", "lab_terminal_keypad", "lab_terminal_data_left", "lab_terminal_data_right"],
    "background_key": "act1_lab_terminal_closeup",
    "background_file": "closeups/lab_terminal.webp",
    "back_label": "Processing Lab",
    "hints": [
        {
            "text": "The keypad wants four alien characters in order. Guessing would take forever: look for somewhere those characters appear in a fixed order.",
            "when": [{"type": "flag_not", "flag": "lab_code_known"}],
        },
        {
            "text": "You've memorized the four characters on the specimen displays, in order. The ship's keypads use the same script.",
            "when": [ALL(F("lab_code_known"), {"type": "flag_not", "flag": "terminal_unlocked"})],
        },
        {
            "text": "You've unlocked the terminal, and it armed the emergency override at the security console.",
            "when": [F("terminal_unlocked")],
        },
    ],
    "ambient_audio": "audio/ambient_lab.mp3",
    "enter_sound": None,
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

examination_tables = {
    "id": "examination_tables",
    "name": "Examination Tables",
    "description": "Long tables with organic restraints, made for specimens much bigger than me.",
    "position": {"x": 179, "y": 382},
    "size": {"width": 237, "height": 120},
    "visual": {"color": "#2a2a3a", "label": "Tables"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Two examination tables, their organic clamps sized for things far larger than a man. They've seen a lot of use."),
        ]),
        I("hand", [M("I touch the restraints and they twitch, sensing a meal of biomass. I step back quickly.")]),
        I("move", [M("I put my shoulder to the table. The table, which weighs about as much as a car, does not notice.")]),
        I("talk", [M("\"Whatever they did here, they did it to a lot of us.\"")]),
        I("use_item", [M("I tap the table with the scalpel. It flinches. So do I.")], item="surgical_probe"),
        I("use_item", [M("I put my tag down on the table. It looks far too at home there. I take it back.")], item="specimen_tag"),
    ],
    "hiding_spot": False,
}

instrument_rack = {
    "id": "instrument_rack",
    "name": "Surgical Instrument Rack",
    "description": "A rack of alien surgical tools: curved bone-like instruments, probes and extractors.",
    "position": {"x": 714, "y": 448},
    "size": {"width": 37, "height": 22},
    "visual": {"color": "#3a3a4a", "label": "Tools", "animation": "glimmer"},
    "sprite": {
        "file": "sprites/instrument_rack.png",
        "frame_width": 1239,
        "frame_height": 541,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.03,
        "hit_min": 44,
    },
    "shadow": {"offset_x": 0, "offset_y": -2, "opacity": 0.7, "width": 60, "height": 10},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Grown surgical tools, laid out with obsessive care. Most are made for bigger hands than mine, but a small scalpel near the bottom looks manageable: a needle tip on one end, a wicked little blade along the other."),
        ]),
        I("hand", [
            M("I take the smallest scalpel: needle point, razor edge, all one piece of polished bone. Made for cutting Choir things. Stiff enough to jam a gear, too."),
            ADD("surgical_probe"),
            HIDE("instrument_rack"),
            {"type": "set_animation", "object": "instrument_rack", "value": ""},
            SF("surgical_probe_taken"),
        ], when=[NHAS("surgical_probe")]),
        I("move", [M("I give the rack a tug. It tugs back. I stop.")]),
        I("talk", [M("None of these tools match any surgery I know, which is not reassuring.")]),
    ],
    "hiding_spot": False,
}

sample_jars = {
    "id": "sample_jars",
    "name": "Sample Jars",
    "description": "Shelves of preserved biological samples in sealed jars.",
    "position": {"x": 23, "y": 116},
    "size": {"width": 155, "height": 330},
    "visual": {"color": "#3a4a3a", "label": "Jars", "animation": "glimmer"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Sealed jars of tissue and organs. I spot a heart and an eye and stop looking. One jar on the lower shelf is empty, its seal cracked open."),
        ], when=[NHAS("empty_sample_jar"), {"type": "flag_not", "flag": "stasis_fluid_collected"}]),
        I("look", [M("Sealed jars of tissue and organs. I spot a heart and an eye and stop looking.")]),
        I("hand", [
            M("One jar on the lower shelf is cracked open, its contents dried to a crust. I pry it free. The jar itself is intact: good for collecting samples."),
            ADD("empty_sample_jar"),
            {"type": "set_animation", "object": "sample_jars", "value": ""},
        ], when=[NHAS("empty_sample_jar"), {"type": "flag_not", "flag": "stasis_fluid_collected"}]),
        I("hand", [M("I reach toward the jars and pull back. Their contents shift when my shadow falls on them.")]),
        I("move", [M("The jars are grown into their recesses. Also, I'd really rather not hold one.")]),
        I("talk", [M("I whisper to the nearest jar. The pale thing inside twitches. I stop whispering.")]),
        I("use_item", [M("One more jar of amber goo on a shelf full of them. Mine stays with me.")], item="stasis_fluid_vial"),
    ],
    "hiding_spot": False,
}

lab_startup_display = {
    "id": "lab_startup_display",
    "name": "Lab Data Screens",
    "description": "Screens cycling through biological data and procedures.",
    "position": {"x": 222, "y": 173},
    "size": {"width": 124, "height": 209},
    "visual": {"color": "#1a3a4a", "label": "Screens", "animation": "pulse"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        {
            "verb": "look",
            "when": [F("hunter_in_lab")],
            "response": "Not with the hunter drone hanging right beside it. I'll leave the lab and come back when it's gone.",
            "then": [],
        },
        I("hand", [
            M("I reach for the terminal. The drone's lens snaps onto me."),
            DIE("Caught", "The drone was waiting for exactly that. It pins you to the terminal until whatever owns it arrives. Next time, leave the lab and let it lose interest.", sound="audio/deaths/caught_drone.mp3"),
        ], when=[F("hunter_in_lab")]),
        I("look", [
            M("The screens cycle through intake, classification, preservation, disposal. Below them, a terminal with an alien keypad. I lean in..."),
            {"type": "set_animation", "object": "lab_startup_display", "value": ""},
            VIEW("act1_lab_terminal_closeup"),
        ]),
        I("hand", [
            M("I step up to the screens and the terminal beneath them..."),
            {"type": "set_animation", "object": "lab_startup_display", "value": ""},
            VIEW("act1_lab_terminal_closeup"),
        ]),
        I("move", [M("I'd sooner try to move a patch of skin. Which, to be fair, is roughly what this is.")]),
        I("talk", [M("\"Hello?\" A symbol flickers politely. I feel like I've just tried French on a fax machine.")]),
    ],
    "hiding_spot": False,
}

anatomy_display = {
    "id": "anatomy_display",
    "name": "Anatomy Display",
    "description": "A large holographic screen showing anatomical cross-sections.",
    "position": {"x": 698, "y": 155},
    "size": {"width": 121, "height": 220},
    "visual": {"color": "#1a3a2a", "label": "Anatomy Screen", "animation": "pulse"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Cross-sections of... me. A human nervous system in green lines, the pain receptors picked out in red. Thorough."),
        ]),
        I("look", [
            M("Dozens more species, each mapped in detail. My entry carries the same symbol as the pod labels. Catalogued."),
        ]),
        I("talk", [
            M("\"I'm not just a number.\" The hologram flips to a little drawing of a man talking to a box, filed under something with a lot of red ticks. Noted."),
        ]),
    ],
}

restraint_straps = {
    "id": "restraint_straps",
    "name": "Restraint Straps",
    "description": "Leather-like straps on the examination table, worn smooth by struggling.",
    "position": {"x": 587, "y": 508},
    "size": {"width": 137, "height": 193},
    "visual": {"color": "#4a3a2a", "label": "Restraints"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [M("Thick straps, worn smooth. The buckles fit something far bigger, but new holes are punched in my size.")], when=[ST("restraint_straps", "default")]),
        I("look", [M("One strap hangs severed where I cut it free. The rest can stay for the next guest.")], when=[ST("restraint_straps", "cut")]),
        I("hand", [M("Impossibly strong. I won't tear one loose by hand. I need something that cuts this stuff.")], when=[ST("restraint_straps", "default")]),
        {
            "verb": "hand",
            "when": [ST("restraint_straps", "cut")],
            "response": "I've already cut a strap free. One is all I need.",
            "then": [],
        },
        I("use_item", [
            M("I slip the scalpel's edge under a strap at the bolt. Choir tool, Choir material: it parts like wet paper. A long strap comes free, buckle and all, strong enough to hold me."),
            ADD("restraint_strap"),
            SS("restraint_straps", "cut"),
            SF("restraint_strap_cut"),
            {"type": "add_score", "points": 2, "id": "restraint_strap_cut"},
            SOUND("discovery"),
        ], when=[ST("restraint_straps", "default")], item="surgical_probe"),
        {
            "verb": "use_item",
            "item": "surgical_probe",
            "when": [ST("restraint_straps", "cut")],
            "response": "I've already cut a strap free. One is all I need.",
            "then": [],
        },
        I("use_item", [
            M("The glass shard skates across the strap without a mark. I need a proper cutting tool, one made for this ship's materials."),
        ], when=[ST("restraint_straps", "default")], item="pod_glass_shard"),
        {
            "verb": "use_item",
            "item": "pod_glass_shard",
            "when": [ST("restraint_straps", "cut")],
            "response": "I've already cut a strap free.",
            "then": [],
        },
        I("talk", [M("\"Who did they keep here?\" The straps don't say. The holes punched in my size say plenty.")]),
        {
            "verb": "move",
            "when": [],
            "response": "The straps are bolted to the table. I'd have to cut one free.",
            "then": [],
        },
    ],
}

corridor_drag_marks = {
    "id": "corridor_drag_marks",
    "name": "Drag Marks",
    "description": "Deep scratches and dark stains on the lab floor. Something was dragged across here recently.",
    "position": {"x": 520, "y": 544},
    "size": {"width": 170, "height": 116},
    "visual": {"color": "#3a1a1a", "label": "Marks"},
    "sprite": {
        "file": "sprites/drag_marks.png",
        "frame_width": 1214,
        "frame_height": 624,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.14,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [
        I("look", [
            M("Claw gouges leading to the examination tables, dark stains beside them. They weren't here before. Something was processed while I was out."),
        ]),
        I("hand", [M("Five parallel grooves under my fingers. Claws, or fingers, and whoever made them didn't want to go.")]),
        {
            "verb": "talk",
            "response": "Claw marks don't make conversation. Their message is clear enough anyway: don't get caught.",
            "then": [],
        },
    ],
}

corridor_organic_growth = {
    "id": "corridor_organic_growth",
    "name": "Organic Wall Growth",
    "description": "A patch of glowing growth that has spread across the lab wall since I was last here.",
    "position": {"x": 377, "y": 542},
    "size": {"width": 75, "height": 161},
    "visual": {"color": "#1a3a1a", "label": "Growth"},
    "sprite": {
        "file": "sprites/organic_growth.png",
        "frame_width": 339,
        "frame_height": 548,
        "columns": 4,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.22,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [
        I("look", [
            M("Glowing growth spreads where the wall was damaged. The ship is healing itself. I'm not in a ship so much as inside something."),
        ]),
        I("hand", [
            M("Warm and damp. It flinches at my touch, glows brighter, then settles. Disgusting, and I can't stop poking it."),
        ], when=[NHAS("pod_glass_shard")]),
        I("hand", [
            M("It flinches and glows. I could cut it with the glass shard, but that might rouse the ship's immune system, and whatever patrols the deck."),
        ], when=[HAS("pod_glass_shard")]),
        {
            "verb": "talk",
            "response": "I murmur to the growth. It pulses back, or it was going to pulse anyway. Hard to tell with a living ship.",
            "then": [],
        },
        I("use_item", [
            M("I slice the growth with the shard. Beneath, scratched in a shaking human hand: \"HARVEST. THEY TAKE EVERYTHING. FIND THE VENTS.\" The growth closes over it again."),
            SF("growth_cut_open"),
            {"type": "add_score", "points": 3, "id": "growth_cut_open"},
            SOUND("discovery"),
            SF("previous_escape_known"),
        ], when=[HAS("pod_glass_shard"), {"type": "flag_not", "flag": "growth_cut_open"}], item="pod_glass_shard"),
    ],
}

nav_act1_processing_lab_to_act1_containment_corridor = {
    "id": "nav_act1_processing_lab_to_act1_containment_corridor",
    "name": "Back Archway",
    "description": "A passage leading to the Containment Corridor.",
    "position": {"x": 559, "y": 45},
    "size": {"width": 139, "height": 323},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Archway"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        {
            "verb": "look",
            "response": "A wide archway at the back of the lab leads to the containment corridor. Orange light flickers beyond.",
            "then": [],
        },
        I("move", [
            {
                "type": "conditional_effect",
                "when": [F("hunter_in_lab")],
                "then": [
                    SF("hunter_in_lab", "false"),
                    HIDE("lab_hunter_drone"),
                    M("Behind me, the hunter drone gives up on the empty room and folds itself back into the ceiling."),
                ],
            },
            {
                "type": "conditional_effect",
                "when": [F("corridor_visited"), NF("cat_petted")],
                "then": [SHOW("black_cat"), SF("cat_seen")],
            },
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 217, "y": 554, "facing": "right"}),
            M("I pass under the archway into the containment corridor."),
        ]),
        I("hand", [M("The doorframe contracts slightly under my palm. The ship knows I'm here.")]),
        I("talk", [M("Out in the corridor I at least have choices about where to go.")]),
    ],
}

lab_hunter_drone = {
    "id": "lab_hunter_drone",
    "name": "Hunter Drone",
    "description": "A hunter drone guarding the lab terminal.",
    "position": {"x": 300, "y": 610},
    "size": {"width": 80, "height": 120},
    "visual": {"color": "rgba(200, 60, 60, 0.2)", "label": "Hunter drone"},
    "initial_state": "default",
    "initially_visible": False,
    "sprite": {
        "file": "sprites/hunter_drone.png",
        "frame_width": 237,
        "frame_height": 600,
        "columns": 4,
        "rows": 1,
        "frame_rate": 4,
        "scale": 0.25,
    },
    "walk_to": False,
    "interactions": [
        I("look", [
            M("A hunter drone hangs by the terminal, lens sweeping, waiting for whoever tripped the alarm. Touch nothing near it. Leave the lab and let it lose interest."),
        ]),
        I("hand", [
            M("I reach for the drone. It is much faster than I am."),
            DIE("Caught", "The hunter drone pins you to the floor in a blink and hums until whatever owns it arrives. Next time, leave the lab and let it lose interest.", sound="audio/deaths/caught_drone.mp3"),
        ]),
        {"verb": "talk", "when": [], "response": "Its lens snaps toward my voice. I stop talking.", "then": []},
    ],
    "shadow": {"width": 46, "height": 10, "opacity": 0.4, "offset_y": 18, "color": "rgba(4,22,20,0.95)"},
}

alarm_hunter_processing_lab = {
    "id": "alarm_hunter_processing_lab",
    "name": "Hunter Drone",
    "description": "A hunter drone, answering the alarm.",
    "position": {"x": 440, "y": 625},
    "size": {"width": 80, "height": 120},
    "visual": {"color": "rgba(200, 60, 60, 0.2)", "label": "Hunter drone"},
    "initial_state": "default",
    "initially_visible": False,
    "sprite": {
        "file": "sprites/hunter_drone.png",
        "frame_width": 237,
        "frame_height": 600,
        "columns": 4,
        "rows": 1,
        "frame_rate": 4,
        "scale": 0.25,
    },
    "walk_to": False,
    "interactions": [I("look", [M("It's already looking at me.", voice="audio/voice/drone_look.mp3")])],
    "shadow": {"width": 46, "height": 10, "opacity": 0.42, "offset_y": 18, "color": "rgba(34,4,4,0.95)"},
}

lab_terminal_screen = {
    "id": "lab_terminal_screen",
    "name": "Main Display",
    "description": "A large green screen showing an alien organism diagram with alien annotations.",
    "position": {"x": 173, "y": 29},
    "size": {"width": 607, "height": 444},
    "visual": {"color": "rgba(60, 200, 140, 0.1)", "label": "Screen"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A spiny, many-limbed organism drawn in green lines, framed by curling alien script. The screen is locked to this display."),
        ], when=[{"type": "flag_not", "flag": "terminal_unlocked"}]),
        I("look", [
            M("The screen cycles processing schedules. The current harvest: one yellow star, eight planets, the third from the sun. Earth. The ship is already in orbit. A red symbol pulses at the bottom of the screen, and somewhere across the deck something clunks, like a safety catch coming off."),
            SOUND("discovery"),
            SF("terminal_data_read"),
            {"type": "add_score", "points": 2, "id": "terminal_data_read"},
        ], when=[F("terminal_unlocked"), {"type": "flag_not", "flag": "terminal_data_read"}]),
        I("look", [
            M("Earth is still on the harvesting schedule. I have to stop this ship, or warn someone. A red symbol pulses at the bottom of the screen, and somewhere across the deck something clunks, like a safety catch coming off."),
        ], when=[F("terminal_data_read")]),
        I("hand", [M("The screen ripples like warm, wet skin. Living tissue, not a monitor.")]),
        {"verb": "talk", "response": "I ask the screen nicely. It continues not to speak English.", "then": []},
    ],
    "hiding_spot": False,
}

lab_terminal_keypad = {
    "id": "lab_terminal_keypad",
    "name": "Alien Keypad",
    "description": "A small keypad with alien characters etched into bio-organic keys.",
    "position": {"x": 300, "y": 471},
    "size": {"width": 125, "height": 83},
    "visual": {"color": "rgba(60, 200, 140, 0.15)", "label": "Keypad", "animation": "pulse"},
    "initial_state": "locked",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Eight bio-organic keys, each etched with an alien character like those around the ship. It wants four, in the right order."),
        ], when=[{"type": "flag_not", "flag": "terminal_unlocked"}]),
        I("look", [M("The keypad glows a steady green. The terminal is unlocked.")], when=[F("terminal_unlocked")]),
        I("hand", [{"type": "open_widget", "widget": "lab_terminal_lock"}], when=[NF("terminal_unlocked")]),
        {
            "verb": "hand",
            "when": [F("terminal_unlocked")],
            "response": "The keypad is already green and the terminal unlocked. No need to enter the code again.",
            "then": [],
        },
        {
            "verb": "talk",
            "response": "\"Open sesame.\" The keypad, which has never heard of Ali Baba, stays shut.",
            "then": [],
        },
        I("use_item", [M("Picking an organic lock with a scalpel. It squeals. Let's not.")], item="surgical_probe"),
        I("use_item", [M("Picking an organic lock with a shard of glass. It squeals. Let's not.")], item="pod_glass_shard"),
        I("use_item", [M("I wave my tag at the keys. They don't care who I am. They want four characters.")], item="specimen_tag"),
    ],
    "hiding_spot": False,
}

lab_terminal_data_left = {
    "id": "lab_terminal_data_left",
    "name": "Processing Status",
    "description": "A small monitor showing processing status and system diagnostics.",
    "position": {"x": 425, "y": 469},
    "size": {"width": 93, "height": 90},
    "visual": {"color": "rgba(60, 200, 140, 0.1)", "label": "Status"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [M("A green schematic of pathways and nodes, locked to this diagnostic view.")], when=[{"type": "flag_not", "flag": "terminal_unlocked"}]),
        I("look", [
            M("A processing queue now, in pictures: a row of tags, mine among them, marching toward a drawing of a head full of wires. No thank you."),
            SOUND("discovery"),
            SF("integration_schedule_known"),
            {"type": "add_score", "points": 2, "id": "integration_schedule_known"},
        ], when=[F("terminal_unlocked")]),
        {
            "verb": "hand",
            "response": "The same warm, damp membrane as the main screen. The keypad controls it.",
            "then": [],
        },
        {
            "verb": "talk",
            "response": "I glare at the processing queue. The queue, being a list, glares back without blinking.",
            "then": [],
        },
    ],
    "hiding_spot": False,
}

lab_terminal_data_right = {
    "id": "lab_terminal_data_right",
    "name": "Specimen Registry",
    "description": "A small monitor showing specimen classification records.",
    "position": {"x": 517, "y": 471},
    "size": {"width": 125, "height": 77},
    "visual": {"color": "rgba(60, 200, 140, 0.1)", "label": "Registry"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Rows of alien characters and numbers: a specimen registry, locked behind the same code as the main terminal."),
        ], when=[{"type": "flag_not", "flag": "terminal_unlocked"}]),
        I("look", [
            M("Under a picture of a yellow star and its blue third planet: seventeen little portraits. A cat. A dog. A cow. A man. Us. They've been sampling Earth for years."),
            {
                "type": "conditional_effect",
                "when": [F("corridor_visited"), ANY(F("cat_petted"), F("cat_seen"))],
                "then": [M("So that's where the black cat came from. It got out, like me.")],
            },
        ], when=[F("terminal_unlocked")]),
        {
            "verb": "hand",
            "response": "I can't work this display directly. The keypad controls all the terminal's screens.",
            "then": [],
        },
        {
            "verb": "talk",
            "response": "\"Show me what you've got.\" What it's got is a lock symbol. Fair enough.",
            "then": [],
        },
        I("use_item", [
            M("The registry knows my tag. Up comes a little primate, a blue planet, and a brain drawn in angry red, circled twice. They've noticed I'm stubborn. I'm flattered, and terrified."),
            SOUND("discovery"),
            SF("full_record_known"),
            {"type": "add_score", "points": 2, "id": "full_record_known"},
        ], when=[F("terminal_unlocked")], item="specimen_tag"),
    ],
    "hiding_spot": False,
}

VIEWS = [act1_processing_lab, act1_lab_terminal_closeup]
OBJECTS = [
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
    lab_terminal_keypad,
    lab_terminal_data_left,
    lab_terminal_data_right,
]
