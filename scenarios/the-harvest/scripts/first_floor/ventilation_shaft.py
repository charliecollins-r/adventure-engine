"""Ventilation Shaft: Where the first floor ends: the drop into the shaft (the vent maze takes over from here).

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_ventilation_shaft ──────────────────────────────────────────────────────────────────────────────
act1_ventilation_shaft = {
    "id": "act1_ventilation_shaft",
    "name": "Ventilation Shaft",
    "objects": [
        "wall_scratches",
        "vent_old_remains",
        "vent_maintenance_hatch",
        "nav_act1_ventilation_shaft_to_act1_containment_corridor",
        "nav_act1_vent_entry_to_act1_vent_junction",
    ],
    "background_key": "act1_ventilation_shaft",
    "background_file": "backgrounds/act1_ventilation_shaft.webp",
    "room_animation": "flicker",
    "hints": [
        {"when": [], "text": "The ventilation shaft branches ahead. Someone escaped this way before you."},
        {
            "when": [NHAS("ventilation_map")],
            "text": "The scratches on the walls look deliberate. Examine them more closely.",
        },
        {
            "when": [HAS("ventilation_map")],
            "text": "LOOK at your map in your inventory. From the junction it's EAST, then the long way round to the north-west. The left tunnel is a dead end.",
        },
    ],
    "character": {"x": 542, "y": 598, "facing": "up", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.3,
                "y": 0.3,
                "radius": 0.2,
                "color": [200, 60, 40],
                "pulse_speed": 0.8,
                "pulse_amount": 0.4,
                "alpha": 0.25,
                "phase": 0,
            },
            {
                "x": 0.7,
                "y": 0.35,
                "radius": 0.18,
                "color": [180, 50, 30],
                "pulse_speed": 0.9,
                "pulse_amount": 0.35,
                "alpha": 0.2,
                "phase": 1.5,
            },
            {
                "x": 0.5,
                "y": 0.4,
                "radius": 0.3,
                "color": [60, 180, 140],
                "pulse_speed": 0.4,
                "pulse_amount": 0.25,
                "alpha": 0.25,
                "phase": 0.5,
            },
        ],
        "flicker": True,
    },
    "ambient_audio": "audio/ambient_industrial.mp3",
    "walk_area": {"floor": [[297, 720], [724, 720], [703, 646], [579, 646], [579, 521], [644, 521], [583, 399], [428, 399]]},
    "music": "audio/music_ducts.mp3",
    "enter_sound": "crawl",
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

wall_scratches = {
    "id": "wall_scratches",
    "name": "Scratch Marks",
    "description": "Deep scratches gouged into the shaft walls. Someone escaped this way before.",
    "position": {"x": 128, "y": 281},
    "size": {"width": 169, "height": 292},
    "visual": {"color": "#4a3a2a", "label": "Scratches", "animation": "glimmer"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Gouges in the walls: arrows and a crude map of the ducts. A junction ahead splits left and right. The right way is marked with arrows; the left ends in a deep, angry X."),
        ]),
        I("hand", [
            M("I memorize the scratch-map, drawn north-up: from the junction an arrow runs EAST to a little lever, then all the way back WEST past here to a skull (bad air) and on, deeper. Little skulls mark ducts that breathe fire."),
            ADD("ventilation_map"),
            {"type": "set_animation", "object": "wall_scratches", "value": ""},
            SOUND("discovery"),
            SF("ventilation_map_found"),
            {"type": "add_score", "points": 3, "id": "ventilation_map_found"},
        ], when=[NHAS("ventilation_map")]),
        I("talk", [M("\"Thanks,\" I tell whoever made these. They're too deep for fingernails, which raises questions.")]),
        I("move", [M("The scratches are cut into the wall itself. Whoever made them is long gone.")]),
    ],
    "hiding_spot": False,
}

vent_old_remains = {
    "id": "vent_old_remains",
    "name": "Old Bones",
    "description": "The scattered bones of someone who didn't make it through the shaft.",
    "position": {"x": 672, "y": 629},
    "size": {"width": 110, "height": 90},
    "visual": {"color": "#4a4a3a", "label": "Bones"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Bones against the shaft wall: two legs, a skull, about my size. Another escapee. The claw marks nearby might be theirs."),
        ]),
        I("look", [
            M("Old, dry bones, with scraps of the same stuff my pod was made of. They broke out too. They just didn't get far."),
        ]),
        {
            "verb": "talk",
            "response": "\"I'll make it,\" I tell the bones. They're polite enough not to mention how many have said that.",
            "then": [],
        },
    ],
    "sprite": {
        "file": "sprites/vent_old_remains.png",
        "frame_width": 690,
        "frame_height": 423,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.16,
    },
    "shadow": {"offset_x": 0, "offset_y": 2, "opacity": 0.7, "width": 60, "height": 10},
}

vent_maintenance_hatch = {
    "id": "vent_maintenance_hatch",
    "name": "Maintenance Hatch",
    "description": "A sealed maintenance panel in the shaft wall.",
    "position": {"x": 778, "y": 456},
    "size": {"width": 137, "height": 206},
    "visual": {"color": "#3a3a4a", "label": "Hatch"},
    "sprite": {
        "file": "sprites/maintenance_hatch.png",
        "frame_width": 621,
        "frame_height": 703,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.22,
    },
    "initial_state": "sealed",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A maintenance hatch, its organic rivets calcified shut. Through its little window: a tangle of pumping veins and nerve-like fibres."),
        ], when=[ST("vent_maintenance_hatch", "sealed")]),
        I("hand", [M("The rivets flex but hold; they've fused over time. I'd need something sharp to pry them loose.")], when=[ST("vent_maintenance_hatch", "sealed")]),
        {"verb": "talk", "response": "I knock. A hollow echo: there's space behind it.", "then": []},
    ],
}

nav_act1_ventilation_shaft_to_act1_containment_corridor = {
    "id": "nav_act1_ventilation_shaft_to_act1_containment_corridor",
    "name": "Back to Corridor",
    "description": "The shaft opening leads back up to the containment corridor.",
    "position": {"x": 300, "y": 657},
    "size": {"width": 387, "height": 63},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Back"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        {"verb": "look", "response": "The opening behind me leads back up to the containment corridor.", "then": []},
        I("move", [
            VIEW("act1_containment_corridor", at={"x": 480, "y": 592, "facing": "down"}),
            M("I haul myself back up into the containment corridor."),
        ]),
        I("hand", [M("I brace against the walls and pull myself back toward the corridor.")]),
        I("talk", [M("My voice bounces up the shaft toward the corridor.")]),
    ],
}

nav_act1_vent_entry_to_act1_vent_junction = {
    "id": "nav_act1_vent_entry_to_act1_vent_junction",
    "name": "Shaft Ahead",
    "description": "The shaft continues forward into branching darkness.",
    "position": {"x": 416, "y": 163},
    "size": {"width": 259, "height": 312},
    "visual": {"color": "rgba(100, 130, 200, 0.2)", "label": "Forward", "nav": True},
    "interactions": [
        I("look", [M("The shaft ahead splits several ways. Red emergency lights flicker in the distance.")]),
        I("move", [
            VIEW("act1_vent_junction", at={"x": 480, "y": 685, "facing": "down"}),
            M("I crawl forward. The walls pulse faintly. Ahead, the tunnel opens into a junction."),
            SF("in_vents"),
            {
                "type": "conditional_effect",
                "when": [ANY(F("promised_freedom"), F("prisoner_fed"))],
                "then": [SF("keth_path", "ally")],
                "else": [
                    {
                        "type": "conditional_effect",
                        "when": [
                            ALL(NF("promised_freedom"), NF("prisoner_fed"), ANY(F("prisoner_bond", "pragmatic"), F("prisoner_bond", "silent"))),
                        ],
                        "then": [SF("keth_path", "enemy")],
                        "else": [SF("keth_path", "none")],
                    },
                ],
            },
            {
                "type": "conditional_effect",
                "when": [ANY(F("promised_freedom"), F("prisoner_fed")), NF("keth_gave_helmet"), NHAS("emergency_suit_helmet")],
                "then": [
                    M("Something clatters down a side duct and rolls to my feet: a Choir breathing helmet, far too big, tied up in a strip of shed grey skin."),
                    M("For the bad air, small one. Your kind breathes so much.", style="telepathic"),
                    ADD("emergency_suit_helmet"),
                    SF("keth_gave_helmet"),
                    SF("emergency_helmet_taken"),
                    {"type": "add_score", "points": 2, "id": "emergency_helmet_taken"},
                    {"type": "set_character", "sprite_set": "idle_helmet"},
                ],
            },
            {"type": "set_checkpoint", "id": "outer", "text": "the vent junction", "no_undo": True},
        ]),
        I("hand", [M("Warm air flows from ahead. Onward, then.")]),
        I("talk", [M("My voice echoes down the shaft and comes back wrong.")]),
    ],
}

VIEWS = [act1_ventilation_shaft]
OBJECTS = [
    wall_scratches,
    vent_old_remains,
    vent_maintenance_hatch,
    nav_act1_ventilation_shaft_to_act1_containment_corridor,
    nav_act1_vent_entry_to_act1_vent_junction,
]
