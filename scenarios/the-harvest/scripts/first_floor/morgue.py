"""Morgue: The carcass hook (the line's second half), the drawers, the ring.

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_morgue ─────────────────────────────────────────────────────────────────────────────────────────
act1_morgue = {
    "id": "act1_morgue",
    "name": "Morgue",
    "objects": [
        "morgue_drawers",
        "autopsy_slab",
        "recycling_vats",
        "morgue_chemical_cabinet",
        "morgue_drain_channel",
        "dead_goblin",
        "morgue_carcass_hook",
        "nav_act1_morgue_to_act1_feeding_station",
        "alarm_hunter_morgue",
    ],
    "background_key": "act1_morgue",
    "background_file": "backgrounds/act1_morgue.webp",
    "room_animation": "breathe",
    "hints": [
        {
            "text": "A grim place where the crew dispose of failed specimens. Search it: there may be something useful.",
            "when": [],
        },
        {"text": "You've found what's useful here.", "when": [ANY(F("carcass_hook_taken"), F("gap_crossed"))]},
        {
            "text": "A barbed carcass hook hangs on the rail over the drawers. It's made to catch and hold: handy where there's a gap to cross.",
            "when": [NF("carcass_hook_taken"), NF("gap_crossed")],
        },
    ],
    "character": {"x": 726, "y": 604, "facing": "right", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.5,
                "y": 0.1,
                "radius": 0.35,
                "color": [80, 120, 180],
                "pulse_speed": 0.2,
                "pulse_amount": 0.15,
                "alpha": 0.22,
                "phase": 0,
            },
            {
                "x": 0.55,
                "y": 0.25,
                "radius": 0.2,
                "color": [50, 180, 100],
                "pulse_speed": 0.45,
                "pulse_amount": 0.3,
                "alpha": 0.25,
                "phase": 1,
            },
            {
                "x": 0.15,
                "y": 0.4,
                "radius": 0.18,
                "color": [180, 140, 50],
                "pulse_speed": 0.3,
                "pulse_amount": 0.2,
                "alpha": 0.15,
                "phase": 2,
            },
        ],
    },
    "ambient_audio": "audio/ambient_morgue.mp3",
    "walk_area": {"floor": [[836, 601], [759, 574], [759, 419], [696, 419], [696, 575], [474, 578], [474, 720], [836, 720]]},
    "lighting_variants": [
        {
            "when": [F("curator_glimpsed"), NF("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.5,
                        "y": 0.1,
                        "radius": 0.35,
                        "color": [80, 120, 180],
                        "pulse_speed": 0.2,
                        "pulse_amount": 0.15,
                        "alpha": 0.22,
                        "phase": 0,
                    },
                    {
                        "x": 0.55,
                        "y": 0.25,
                        "radius": 0.2,
                        "color": [50, 180, 100],
                        "pulse_speed": 0.45,
                        "pulse_amount": 0.3,
                        "alpha": 0.25,
                        "phase": 1,
                    },
                    {
                        "x": 0.15,
                        "y": 0.4,
                        "radius": 0.18,
                        "color": [180, 140, 50],
                        "pulse_speed": 0.3,
                        "pulse_amount": 0.2,
                        "alpha": 0.15,
                        "phase": 2,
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
            },
        },
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

morgue_drawers = {
    "id": "morgue_drawers",
    "name": "Specimen Drawers",
    "description": "Walls of drawers holding failed specimens. Most are sealed. One is partly open.",
    "position": {"x": 187, "y": 153},
    "size": {"width": 139, "height": 176},
    "visual": {"color": "#2a2a2a", "label": "Drawers"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Drawers floor to ceiling, each big enough for a body. Most are sealed and frosted. One hangs open, and I'm trying not to look at who's in it."),
        ]),
        I("hand", [
            M("The sealed ones are cold. Through one frosted window, something scaled and grey-green, built much like me. Different species. Same drawer."),
        ]),
        I("talk", [M("\"How many have they processed?\" The drawers just go on and on.")]),
        I("move", [M("Drawers are for opening, not carrying off. Even on an alien ship, I'm fairly sure of that.")]),
        I("use_item", [M("I scrape the frost off one window with the shard. Scales, grey-green, eyes shut. I wish I hadn't.")], item="pod_glass_shard"),
    ],
    "hiding_spot": True,
}

autopsy_slab = {
    "id": "autopsy_slab",
    "name": "Autopsy Slab",
    "description": "A central examination slab with drainage channels and overhead lights.",
    "position": {"x": 475, "y": 336},
    "size": {"width": 187, "height": 118},
    "visual": {"color": "#3a3a3a", "label": "Slab"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A dissection slab, draining to the recycling vats, its lights aimed at a torso that isn't there. Freshly cleaned. Whoever runs this place is tidy."),
        ]),
        I("hand", [M("A thin film coats the slab. I wipe my fingers on my suit and think about something else.")]),
        I("talk", [M("\"I don't want to know what happened here.\" The drainage grooves tell me anyway.")]),
        I("move", [M("The slab is cabled to the floor. I'm not getting any closer than I have to.")]),
        I("use_item", [M("Somebody's already done enough cutting on that slab. I'm not adding to it.")], item="surgical_probe"),
    ],
    "hiding_spot": False,
}

recycling_vats = {
    "id": "recycling_vats",
    "name": "Recycling Vats",
    "description": "Large vats where failed specimens are dissolved and reclaimed.",
    "position": {"x": 519, "y": 89},
    "size": {"width": 230, "height": 248},
    "visual": {"color": "#2a3a1a", "label": "Vats"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Three vats of bubbling green. Failed specimens become hull, gardens and instruments. Nothing is wasted, and nobody leaves."),
        ]),
        I("hand", [M("The heat off the rim warns me away. I listen to it.")]),
        I("talk", [M("The vats gurgle, almost like a stomach. They really don't waste anything.")]),
        I("move", [M("I consider shoving a vat. Then I consider what's in it. I leave it exactly where it is.")]),
        I("use_item", [M("I'm not bottling that. Whatever it was, it should be allowed to rest.")], item="empty_sample_jar"),
    ],
    "hiding_spot": False,
}

morgue_chemical_cabinet = {
    "id": "morgue_chemical_cabinet",
    "name": "Chemical Storage Cabinet",
    "description": "A wall cabinet with bio-organic seals and alien hazard symbols.",
    "position": {"x": 482, "y": 182},
    "size": {"width": 38, "height": 150},
    "visual": {"color": "#2a3a2a", "label": "Cabinet"},
    "initial_state": "sealed",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A cabinet sealed with bio-locks. The triangle-and-circle hazard marks read the same in Choir notation. Whatever's inside bites."),
        ]),
        I("hand", [
            M("The seals are made for broad Choir appendages, not fingers. I'd need something sharp and thin to pry them open."),
        ], when=[ST("morgue_chemical_cabinet", "sealed")]),
        {
            "verb": "look",
            "when": [ST("morgue_chemical_cabinet", "open")],
            "response": "The cabinet is open. Color-coded racks of bio-capsules, and I don't know Choir chemistry well enough to touch any of them.",
            "then": [],
        },
        {
            "verb": "talk",
            "response": "\"Pretty please?\" The cabinet stays shut. Choir security is tactile, not polite.",
            "then": [],
        },
        I("use_item", [M("The card pulses against it and nothing answers. This lock isn't the card kind.")], item="containment_key_card"),
        I("use_item", [
            M("I work the tip into the bio-lock. It clenches shut around the scalpel and I yank it back. Whatever's in there can stay in there."),
        ], item="surgical_probe"),
    ],
}

morgue_drain_channel = {
    "id": "morgue_drain_channel",
    "name": "Drainage Channel",
    "description": "A wide floor channel catching runoff from the vats and the slab.",
    "position": {"x": 428, "y": 548},
    "size": {"width": 134, "height": 167},
    "visual": {"color": "#1a2a1a", "label": "Drain"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A green channel of runoff flows back into the ship's recycling. Small things glint in the murk. I decide they're pebbles."),
        ]),
        I("hand", [M("Warm, thick, and the hard thing I find is a bit of bone. I drop it back. Nothing useful here.")]),
        {
            "verb": "talk",
            "response": "The channel gurgles as it drains. It sounds uncomfortably like digestion.",
            "then": [],
        },
        I("use_item", [M("It's mostly runoff from the vats. I'll find something cleaner to bottle.")], item="empty_sample_jar"),
    ],
}

dead_goblin = {
    "id": "dead_goblin",
    "name": "Open Drawer",
    "description": "A drawer pulled open at floor level, right in front of me. Somebody is lying in it.",
    "position": {"x": 150, "y": 495},
    "size": {"width": 262, "height": 225},
    "visual": {"color": "#2a2a3a", "label": "Open Drawer", "animation": "glimmer"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A human, like me, not long dead. His eyes are open; neat surgical marks cross his chest. I wasn't the first specimen to wake up."),
            SOUND("discovery"),
            SF("dead_goblin_seen"),
            {"type": "add_score", "points": 1, "id": "dead_goblin_seen"},
        ], when=[NF("dead_goblin_seen")]),
        I("look", [
            M("The dead man lies still. The marks on his chest are neat and unhurried, which is the worst part. It won't happen to me."),
        ], when=[F("dead_goblin_seen")]),
        I("hand", [
            M("A human, like me. I close his eyes. Cold but not stiff: not dead long. I wasn't the first to wake up, and the first didn't make it."),
            SOUND("discovery"),
            SF("dead_goblin_seen"),
            {"type": "add_score", "points": 1, "id": "dead_goblin_seen"},
        ], when=[NF("dead_goblin_seen")]),
        I("hand", [
            M("His left hand is curled shut. I open it gently: a plain gold ring. I take it. Someone should carry it home."),
            ADD("wedding_ring"),
            SF("ring_taken"),
            {"type": "add_score", "points": 2, "id": "ring_taken"},
        ], when=[F("dead_goblin_seen"), {"type": "flag_not", "flag": "ring_taken"}]),
        I("hand", [M("I've closed his eyes. All that's left to do for him is get out and tell someone.")], when=[F("dead_goblin_seen")]),
        I("talk", [M("\"I'll tell someone you were here.\" It's the one promise on this ship I can keep.")]),
    ],
}

morgue_carcass_hook = {
    "id": "morgue_carcass_hook",
    "name": "Carcass Hook",
    "description": "A barbed bio-metal hook hanging from a rail over the drawers.",
    "position": {"x": 373, "y": 237},
    "size": {"width": 33, "height": 60},
    "visual": {"color": "#5a5a4a", "label": "Hook", "animation": "glimmer"},
    "sprite": {
        "file": "sprites/carcass_hook.png",
        "frame_width": 416,
        "frame_height": 748,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.08,
        "filter": "saturate(0.6) hue-rotate(-12deg) brightness(0.9)",
    },
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [M("A heavy carcass hook on a rail over the drawers, for dragging bodies out. Barbed, and nasty with it.")]),
        I("hand", [
            M("I work the hook free with a wet creak. Heavy, curved like a talon, with a thick eyelet at the top."),
            ADD("carcass_hook"),
            SF("carcass_hook_taken"),
            {"type": "add_score", "points": 1, "id": "carcass_hook_taken"},
            HIDE("morgue_carcass_hook"),
        ], when=[NF("carcass_hook_taken")]),
        I("talk", [M("I eye the hook and its rail. \"Not me,\" I mutter. \"Not today.\"")]),
        I("move", [M("It's hung fast on its rail. I'd have to work it free by hand.")]),
    ],
}

nav_act1_morgue_to_act1_feeding_station = {
    "id": "nav_act1_morgue_to_act1_feeding_station",
    "name": "Back to Feeding Station",
    "description": "A passage leading back to the Feeding Station.",
    "position": {"x": 563, "y": 633},
    "size": {"width": 359, "height": 87},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Back"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        {
            "verb": "look",
            "response": "Back to the feeding station. I can hear the energy barriers humming.",
            "then": [],
        },
        I("move", [
            VIEW("act1_feeding_station", at={"x": 134, "y": 640, "facing": "right"}),
            SF("feeding_station_visited"),
            M("I head back to the feeding station."),
        ]),
        I("hand", [M("The membrane gives under my hand, then draws back to let me through.")]),
        I("talk", [M("A mechanical hum from the next chamber. Something's running in there.")]),
    ],
}

alarm_hunter_morgue = {
    "id": "alarm_hunter_morgue",
    "name": "Hunter Drone",
    "description": "A hunter drone, answering the alarm.",
    "position": {"x": 780, "y": 560},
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

VIEWS = [act1_morgue]
OBJECTS = [
    morgue_drawers,
    autopsy_slab,
    recycling_vats,
    morgue_chemical_cabinet,
    morgue_drain_channel,
    dead_goblin,
    morgue_carcass_hook,
    nav_act1_morgue_to_act1_feeding_station,
    alarm_hunter_morgue,
]
