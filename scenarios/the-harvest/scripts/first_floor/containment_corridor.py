"""Containment Corridor: The hub: five ways out, the cat, the breach panel, and the floor grate that opens after the override.

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_containment_corridor ───────────────────────────────────────────────────────────────────────────
act1_containment_corridor = {
    "id": "act1_containment_corridor",
    "name": "Containment Corridor",
    "objects": [
        "corridor_pipes",
        "floor_grating",
        "breach_panel_alarm",
        "breach_panel_green",
        "breach_panel_override",
        "corridor_emergency_panel",
        "black_cat",
        "nav_act1_containment_corridor_to_act1_stasis_hold",
        "nav_act1_containment_corridor_to_act1_processing_lab",
        "nav_act1_containment_corridor_to_act1_feeding_station",
        "nav_act1_containment_corridor_to_act1_security_hub",
        "vent_cover",
        "vent_cover_open",
    ],
    "background_key": "act1_containment_corridor",
    "background_file": "backgrounds/act1_containment_corridor.webp",
    "room_animation": "flicker",
    "hints": [
        {
            "text": "This corridor joins everything: the lab through the left door, Security on the right, the cages down the far end, and the Stasis Hold behind you.",
            "when": [],
        },
        {
            "text": "The cataloguer across the gap in the Stasis Hold is guarding something. You'll need a line, and something on the end of it that catches. Search the rooms off this corridor.",
            "when": [{"type": "flag_not", "flag": "gap_crossed"}, {"type": "flag_not", "flag": "security_locks_overridden"}],
            "nudge": "Whatever the cataloguer guards is across that gap. The rooms off this corridor are full of things for holding and hanging.",
        },
        {
            "text": "Half a grappling line: the lab's restraint straps make a strong line, and somewhere past the cages, something hangs on a hook.",
            "when": [
                {"type": "flag_not", "flag": "gap_crossed"},
                NHAS("grappling_line"),
                ANY(HAS("restraint_strap"), HAS("carcass_hook")),
            ],
        },
        {
            "text": "Strap and hook: open your items, pick one, then click the other to tie them together.",
            "when": [{"type": "flag_not", "flag": "gap_crossed"}, HAS("restraint_strap"), HAS("carcass_hook")],
        },
        {
            "text": "Your grappling line is ready. Take it back to the gap in the Stasis Hold and use it on the torn railing.",
            "when": [{"type": "flag_not", "flag": "gap_crossed"}, HAS("grappling_line")],
        },
        {
            "text": "You're across the gap. Climb over and get a good look at the cataloguer's jars, up close.",
            "when": [F("gap_crossed"), {"type": "flag_not", "flag": "lab_code_known"}],
        },
        {
            "text": "Four characters, in order. The lab terminal through the left door wants exactly that.",
            "when": [
                F("lab_code_known"),
                {"type": "flag_not", "flag": "terminal_unlocked"},
                {"type": "flag_not", "flag": "security_locks_overridden"},
            ],
        },
        {
            "text": "The button in Security is armed. Before you press it, carry the key card and the scalpel. There's no coming back.",
            "when": [F("terminal_unlocked"), {"type": "flag_not", "flag": "security_locks_overridden"}],
        },
        {
            "text": "The override released the vent grate in the corridor floor. That's the way out.",
            "when": [F("security_locks_overridden"), {"type": "flag_not", "flag": "alarm_hunters_out"}],
        },
        {
            "text": "The grate is open and the hunters are out behind the side doors. If the Keth-Vari owed you, look in its cage first. Then go down the vent.",
            "when": [F("alarm_hunters_out")],
        },
        {
            "text": "The drone is coming through here! Duck into a side room, the lab or Security, until it has passed.",
            "when": [{"type": "patrol_near", "patrol": "hunter_patrol"}],
        },
    ],
    "character": {"x": 330, "y": 563, "facing": "right", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.25,
                "y": 0.08,
                "radius": 0.3,
                "color": [220, 170, 60],
                "pulse_speed": 0.3,
                "pulse_amount": 0.2,
                "alpha": 0.3,
                "phase": 0,
            },
            {
                "x": 0.55,
                "y": 0.06,
                "radius": 0.25,
                "color": [200, 150, 50],
                "pulse_speed": 0.35,
                "pulse_amount": 0.25,
                "alpha": 0.25,
                "phase": 1,
            },
            {
                "x": 0.85,
                "y": 0.08,
                "radius": 0.25,
                "color": [210, 160, 55],
                "pulse_speed": 0.28,
                "pulse_amount": 0.2,
                "alpha": 0.22,
                "phase": 2,
            },
            {
                "x": 0.5,
                "y": 0.85,
                "radius": 0.35,
                "color": [60, 180, 120],
                "pulse_speed": 0.4,
                "pulse_amount": 0.3,
                "alpha": 0.22,
                "phase": 0.5,
            },
        ],
        "flicker": True,
    },
    "ambient_audio": "audio/ambient_industrial.mp3",
    "walk_area": {
        "floor": [
            [217, 554],
            [309, 546],
            [435, 459],
            [587, 394],
            [641, 387],
            [634, 505],
            [780, 548],
            [698, 654],
            [819, 714],
            [701, 715],
            [639, 594],
            [295, 594],
            [223, 715],
            [145, 711],
            [229, 613],
            [203, 574],
        ],
        "depth_scale": {"far_y": 383, "far": 0.3, "near_y": 546, "near": 1},
    },
    "lighting_variants": [
        {
            "when": [F("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.25,
                        "y": 0.08,
                        "radius": 0.3,
                        "color": [220, 170, 60],
                        "pulse_speed": 0.3,
                        "pulse_amount": 0.2,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.55,
                        "y": 0.06,
                        "radius": 0.25,
                        "color": [200, 150, 50],
                        "pulse_speed": 0.35,
                        "pulse_amount": 0.25,
                        "alpha": 0.25,
                        "phase": 1,
                    },
                    {
                        "x": 0.85,
                        "y": 0.08,
                        "radius": 0.25,
                        "color": [210, 160, 55],
                        "pulse_speed": 0.28,
                        "pulse_amount": 0.2,
                        "alpha": 0.22,
                        "phase": 2,
                    },
                    {
                        "x": 0.5,
                        "y": 0.85,
                        "radius": 0.35,
                        "color": [60, 180, 120],
                        "pulse_speed": 0.4,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
                        "phase": 0.5,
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
                    {
                        "x": 0.49,
                        "y": 0.8,
                        "radius": 0.09,
                        "color": [255, 50, 30],
                        "alpha": 0.45,
                        "pulse_speed": 1,
                        "pulse_amount": 0.35,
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
                        "x": 0.25,
                        "y": 0.08,
                        "radius": 0.3,
                        "color": [220, 170, 60],
                        "pulse_speed": 0.3,
                        "pulse_amount": 0.2,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.55,
                        "y": 0.06,
                        "radius": 0.25,
                        "color": [200, 150, 50],
                        "pulse_speed": 0.35,
                        "pulse_amount": 0.25,
                        "alpha": 0.25,
                        "phase": 1,
                    },
                    {
                        "x": 0.85,
                        "y": 0.08,
                        "radius": 0.25,
                        "color": [210, 160, 55],
                        "pulse_speed": 0.28,
                        "pulse_amount": 0.2,
                        "alpha": 0.22,
                        "phase": 2,
                    },
                    {
                        "x": 0.5,
                        "y": 0.85,
                        "radius": 0.35,
                        "color": [60, 180, 120],
                        "pulse_speed": 0.4,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
                        "phase": 0.5,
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

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

corridor_pipes = {
    "id": "corridor_pipes",
    "name": "Ceiling Conduits",
    "position": {"x": 0, "y": 0},
    "size": {"width": 960, "height": 126},
    "visual": {"color": "rgba(192, 160, 48, 0.15)", "label": "Conduits"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        {
            "verb": "look",
            "response": "Overhead conduits pulse with green fluid. The ship's veins, more or less.",
            "then": [],
        },
        {"verb": "hand", "response": "Warm, pulsing, and far too much like skin. I take my hand back.", "then": []},
        I("move", [M("I hug the pipes and heave. They pulse warmly back. I let go before this turns into a relationship.")]),
        I("talk", [M("Ear to the pipe: a wet, steady gurgle. Something is being pumped through the ship.")]),
    ],
}

floor_grating = {
    "id": "floor_grating",
    "name": "Floor Grating",
    "position": {"x": 208, "y": 531},
    "size": {"width": 511, "height": 53},
    "visual": {"color": "rgba(192, 160, 48, 0.15)", "label": "Grating"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        {
            "verb": "look",
            "response": "Metal grating over green-glowing tubes. Something below hums like a slow heartbeat.",
            "then": [],
        },
        {"verb": "hand", "response": "I heave at the grating. It's bolted down, and it knows it.", "then": []},
        I("move", [M("The rivets have grown into the floor. It won't budge.")]),
        I("talk", [M("I whisper into the grate. The dark below swallows it without an echo.")]),
    ],
}

breach_panel_alarm = {
    "id": "breach_panel_alarm",
    "name": "Status Panel",
    "description": "A status panel pulsing red, one symbol repeating.",
    "position": {"x": 889, "y": 442},
    "size": {"width": 93, "height": 91},
    "visual": {"color": "transparent", "label": "Status Panel"},
    "sprite": {
        "file": "sprites/breach_panel_alarm.png",
        "frame_width": 134,
        "frame_height": 130,
        "columns": 2,
        "rows": 1,
        "frame_rate": 1.4,
        "scale": 0.6977,
        "pass_through": True,
    },
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [],
}

breach_panel_green = {
    "id": "breach_panel_green",
    "name": "Status Panel",
    "description": "A status panel glowing a calm green, rows of alien symbols ticking over.",
    "position": {"x": 889, "y": 442},
    "size": {"width": 93, "height": 91},
    "visual": {"color": "transparent", "label": "Status Panel"},
    "sprite": {
        "file": "sprites/breach_panel_green.png",
        "frame_width": 134,
        "frame_height": 130,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.6977,
        "pass_through": True,
    },
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [],
}

breach_panel_override = {
    "id": "breach_panel_override",
    "name": "Status Panel",
    "description": "A status panel strobing orange, its repeating symbol crossed out.",
    "position": {"x": 889, "y": 442},
    "size": {"width": 93, "height": 91},
    "visual": {"color": "transparent", "label": "Status Panel"},
    "sprite": {
        "file": "sprites/breach_panel_override.png",
        "frame_width": 134,
        "frame_height": 130,
        "columns": 2,
        "rows": 1,
        "frame_rate": 4,
        "scale": 0.6977,
        "pass_through": True,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [],
}

corridor_emergency_panel = {
    "id": "corridor_emergency_panel",
    "name": "Emergency Status Panel",
    "description": "A wall panel showing the containment deck's emergency state.",
    "position": {"x": 846, "y": 325},
    "size": {"width": 96, "height": 111},
    "visual": {"color": "#2a1a1a", "label": "Panel", "animation": "pulse"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A status panel glows a calm green. As far as this ship knows, everything is under control. Nobody's noticed I'm awake. Let's keep it that way."),
        ], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("hand", [
            M("It chirps and cycles through calm green screens of alien text. Everything's fine, apparently. I'd love to see it try to explain me."),
        ], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("talk", [M("\"Status report?\" It chirps cheerfully. That makes one of us.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("look", [
            M("The panel strobes orange now, the repeating symbol crossed out: containment breach. Somewhere a very organized alien is having a very bad day."),
        ], when=[F("security_locks_overridden")]),
        I("look", [
            M("A status panel pulses red, one symbol repeating, probably about me. Red means danger in any language. The room to the right is wall-to-wall screens; maybe that's where all this is run."),
        ], when=[{"type": "flag_not", "flag": "security_hub_accessed"}]),
        I("look", [
            M("The same deck map as the security console: a red marker crawling room to room on a loop. Something is patrolling the deck."),
        ], when=[F("security_hub_accessed")]),
        I("hand", [
            M("It chirps and cycles screens of alien text. Without the security systems I can't read it, but the flashing sections show which parts of the deck are breached."),
        ]),
        {
            "verb": "talk",
            "response": "\"Status report?\" The panel chirps once, which I decide means \"bad\".",
            "then": [],
        },
        I("use_item", [M("No slot. The panel only tells me things. It doesn't take things.")], item="containment_key_card"),
    ],
}

black_cat = {
    "id": "black_cat",
    "name": "Shadow Cat",
    "description": "A small black cat with glowing purple-amber eyes. Nothing like it belongs on an alien harvester.",
    "position": {"x": 692, "y": 578},
    "size": {"width": 27, "height": 46},
    "visual": {"color": "transparent", "label": "Cat"},
    "sprite": {
        "file": "sprites/black-cat.png",
        "frame_width": 119,
        "frame_height": 184,
        "columns": 10,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.19,
    },
    "shadow": {"offset_x": 0, "offset_y": -2, "opacity": 1, "width": 60, "height": 8},
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [
        {
            "verb": "look",
            "response": "A black cat watches me with purple-amber eyes, its fur faintly shimmering like starlight. How did it get here?",
            "then": [],
        },
        {
            "verb": "talk",
            "response": "I whisper to the cat. It blinks slowly, twice, deciding whether I'm worth its time.",
            "then": [],
        },
        I("hand", [
            M("The cat pushes into my palm and leans on my shin, purring like a small engine. Then it trots off, tail up, and looks back once, as if to make sure I'll remember it."),
            SF("cat_petted"),
            {"type": "add_score", "points": 1, "id": "cat_petted"},
            HIDE("black_cat"),
            SHOW("security_black_cat"),
        ], when=[NF("cat_petted")]),
        {"verb": "hand", "when": [F("cat_petted")], "response": "The cat is gone. Cats are like that.", "then": []},
        {
            "verb": "move",
            "response": "I grab for the cat. Better men have tried. It's gone before my hand arrives.",
            "then": [],
        },
        I("use_item", [M("It sniffs the paste and gives me a look of pure contempt. Fair.")], item="nutrient_paste_tube"),
    ],
}

nav_act1_containment_corridor_to_act1_stasis_hold = {
    "id": "nav_act1_containment_corridor_to_act1_stasis_hold",
    "name": "Stasis Hold",
    "description": "A passage leading to Stasis Hold.",
    "position": {"x": 293, "y": 658},
    "size": {"width": 347, "height": 62},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Back"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("move", [
            M("I lean into the archway and stop. Down among the pods, legs are ticking. Dozens of them. Not that way."),
            SF("door_warned_stasis"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), {"type": "flag_not", "flag": "door_warned_stasis"}]),
        I("look", [M("The archway back to the Stasis Hold, where I woke up.")]),
        {
            "verb": "look",
            "response": "Behind me, the corridor opens back into the stasis hold. Amber pod-light spills out.",
            "then": [],
        },
        I("move", [VIEW("act1_stasis_hold", at={"x": 231, "y": 451, "facing": "down"}), M("I head back into the stasis hold.")]),
        I("hand", [M("The archway is warm and damp, like the inside of a throat.")]),
        I("talk", [M("A hundred occupied pods hum back there. I'd rather not go back, but I might have to.")]),
        I("use_item", [M("The doors here open for anyone. This card is for something with a slot.")], item="containment_key_card"),
    ],
}

nav_act1_containment_corridor_to_act1_processing_lab = {
    "id": "nav_act1_containment_corridor_to_act1_processing_lab",
    "name": "Left Door",
    "description": "A passage leading to Processing Lab.",
    "position": {"x": 130, "y": 139},
    "size": {"width": 111, "height": 388},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Left Door"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("move", [
            M("I put a hand on the lab door and freeze. Behind it, something hums and ticks, right on the other side. Not that way."),
            SF("door_warned_lab"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), {"type": "flag_not", "flag": "door_warned_lab"}]),
        I("look", [M("The left door: the Processing Lab, with its straps and its terminal.")], when=[F("lab_visited")]),
        {
            "verb": "look",
            "response": "A heavy armored door on the left wall. Through its viewport: examination tables and specimen jars.",
            "then": [],
        },
        I("move", [
            VIEW("act1_processing_lab", at={"x": 618, "y": 373, "facing": "left"}),
            M("The heavy door grinds open. The chemical stink hits me at once."),
            {
                "type": "conditional_effect",
                "when": [F("lab_visited"), {"type": "flag_not", "flag": "lab_drag_marks_revealed"}],
                "then": [
                    SHOW("corridor_drag_marks"),
                    SF("lab_drag_marks_revealed"),
                    M("Something's changed. Fresh drag marks score the lab floor toward the examination tables. Something was processed while I was gone."),
                ],
            },
            {
                "type": "conditional_effect",
                "when": [F("lab_drag_marks_revealed"), {"type": "flag_not", "flag": "lab_growth_revealed"}],
                "then": [SHOW("corridor_organic_growth"), SF("lab_growth_revealed")],
            },
            {
                "type": "conditional_effect",
                "when": [{"type": "flag_not", "flag": "lab_visited"}],
                "then": [SF("lab_visited")],
            },
        ]),
        I("hand", [M("The membrane door yields with a wet suck.")]),
        I("talk", [M("An acid, organic smell drifts out of the doorway. Somebody's been cutting something up in there.")]),
        I("use_item", [M("The card pulses against it and nothing answers. This lock isn't the card kind.")], item="containment_key_card"),
    ],
}

nav_act1_containment_corridor_to_act1_feeding_station = {
    "id": "nav_act1_containment_corridor_to_act1_feeding_station",
    "name": "Far End",
    "description": "A passage leading to Feeding Station.",
    "position": {"x": 495, "y": 201},
    "size": {"width": 175, "height": 216},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Far End"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("look", [M("The far end: the Feeding Station and its cages, with the morgue and the archive beyond.")], when=[F("feeding_station_visited")]),
        {
            "verb": "look",
            "response": "The corridor runs on into darkness. A purple glow pulses at the far end.",
            "then": [],
        },
        I("move", [
            VIEW("act1_feeding_station", at={"x": 517, "y": 720, "facing": "down"}),
            SF("feeding_station_visited"),
            M("I walk on down the corridor, into the purple glow."),
            {
                "type": "conditional_effect",
                "when": [F("prisoner_freed"), {"type": "flag_not", "flag": "prisoner_absence_seen"}],
                "then": [
                    M("The feeding station is quieter. The barriers are dark and the middle cage stands open. The Keth-Vari is gone."),
                    SF("prisoner_absence_seen"),
                ],
            },
        ]),
        I("hand", [M("Warmer that way. The walls are slick with condensation, I hope.")]),
        I("talk", [M("A distant mechanical churning, like machinery built to keep something alive.")]),
        I("use_item", [M("The doors here open for anyone. This card is for something with a slot.")], item="containment_key_card"),
    ],
}

nav_act1_containment_corridor_to_act1_security_hub = {
    "id": "nav_act1_containment_corridor_to_act1_security_hub",
    "name": "Right Door",
    "description": "A passage leading to Security Hub.",
    "position": {"x": 720, "y": 128},
    "size": {"width": 109, "height": 432},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Right Door"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("move", [
            M("The Security panels twitch. Something in there is tapping at them from the inside. Not that way."),
            SF("door_warned_hub"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), {"type": "flag_not", "flag": "door_warned_hub"}]),
        I("look", [M("The right door: the Security Hub, with the console and the big red button.")], when=[F("hub_visited")]),
        {
            "verb": "look",
            "response": "A door with translucent panels on the right wall. Screens glow faintly beyond it.",
            "then": [],
        },
        I("move", [
            VIEW("act1_security_hub", at={"x": 495, "y": 633, "facing": "down"}),
            M("The panels part with a wet hiss. Monitors light a small control room."),
            SF("hub_visited"),
        ]),
        I("hand", [M("Faint grooves beside the door. Alien signage, maybe, worn smooth.")]),
        I("talk", [M("An electronic hum from the right. Screens are still running in there.")]),
        I("use_item", [M("The card pulses against it and nothing answers. This lock isn't the card kind.")], item="containment_key_card"),
    ],
}

vent_cover = {
    "id": "vent_cover",
    "name": "Ventilation Grate",
    "description": "A heavy metal grate bolted to the floor. Warm air pulses up through the slats.",
    "position": {"x": 422, "y": 517},
    "size": {"width": 115, "height": 61},
    "visual": {"color": "rgba(100, 80, 60, 0.3)", "label": "Vent"},
    "initial_state": "sealed",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("look", [
            M("A floor grate breathing warm air. Its bolts have the same bio-locks as every door on this deck. I'd need to override the containment locks to open it."),
        ], when=[NF("security_locks_overridden")]),
        I("look", [
            M("The grate's bio-locks have released. It can be lifted now. Warm air and red emergency light rise from the shaft."),
        ], when=[F("security_locks_overridden")]),
        I("move", [M("It won't budge. The bio-bolts are part of the lockdown. I'd need to override the security system first.")], when=[NF("security_locks_overridden")]),
        I("move", [
            VIEW("act1_ventilation_shaft", at={"x": 494, "y": 720, "facing": "down"}),
            M("I heave the grate aside and squeeze down into the shaft. Below, everything is red."),
        ], when=[F("security_locks_overridden")]),
        I("hand", [M("The bio-locks hold firm. Whatever seals the doors keeps this shut too.")], when=[NF("security_locks_overridden")]),
        I("hand", [M("The released grate lifts with a groan. The shaft drops away into red emergency light.")], when=[F("security_locks_overridden")]),
        I("talk", [M("Air moves through the grate in slow gusts. In, out. The ship breathes through these vents.")]),
        I("use_item", [M("I work the tip into a bio-bolt. The bolt flinches and clamps tighter. It's locked from somewhere else.")], when=[{"type": "flag_not", "flag": "security_locks_overridden"}], item="surgical_probe"),
        I("use_item", [M("The card pulses against it and nothing answers. This lock isn't the card kind.")], when=[{"type": "flag_not", "flag": "security_locks_overridden"}], item="containment_key_card"),
        I("use_item", [M("Nothing to hook. The grate's flush with the floor, and locked besides.")], when=[{"type": "flag_not", "flag": "security_locks_overridden"}], item="grappling_line"),
    ],
}

vent_cover_open = {
    "id": "vent_cover_open",
    "name": "Open Vent",
    "description": "The grate lies askew beside a square hole. Red light and warm air pour up from the shaft.",
    "position": {"x": 442, "y": 585},
    "size": {"width": 110, "height": 73},
    "visual": {"color": "rgba(160, 40, 30, 0.3)", "label": "Open vent"},
    "sprite": {
        "file": "sprites/vent_cover_open.png",
        "frame_width": 294,
        "frame_height": 86,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.6977,
    },
    "initial_state": "open",
    "initially_visible": False,
    "hiding_spot": False,
    "interactions": [
        I("look", [
            M("The grate is off. The shaft below glows red and the air is moving. Everything on this deck is coming for me. Down it is."),
        ]),
        I("move", [
            VIEW("act1_ventilation_shaft", at={"x": 494, "y": 720, "facing": "down"}),
            M("I drop to my knees at the open hole and squeeze down into the shaft. Below, everything is red."),
        ]),
        I("hand", [M("The released grate lifts with a groan. The shaft drops away into red emergency light.")]),
        I("talk", [M("Nothing answers from the shaft. Plenty is answering up here.")]),
    ],
}

VIEWS = [act1_containment_corridor]
OBJECTS = [
    corridor_pipes,
    floor_grating,
    breach_panel_alarm,
    breach_panel_green,
    breach_panel_override,
    corridor_emergency_panel,
    black_cat,
    nav_act1_containment_corridor_to_act1_stasis_hold,
    nav_act1_containment_corridor_to_act1_processing_lab,
    nav_act1_containment_corridor_to_act1_feeding_station,
    nav_act1_containment_corridor_to_act1_security_hub,
    vent_cover,
    vent_cover_open,
]
