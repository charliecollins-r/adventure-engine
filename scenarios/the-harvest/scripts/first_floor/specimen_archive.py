"""Specimen Archive: The crystal reader, the misplaced log, the hologram, and the benches to hide behind.

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_specimen_archive ───────────────────────────────────────────────────────────────────────────────
act1_specimen_archive = {
    "id": "act1_specimen_archive",
    "name": "Specimen Archive",
    "objects": [
        "crystal_rack",
        "personal_log_crystal",
        "reading_device",
        "holographic_display",
        "right_crystal_wall",
        "archive_benches",
        "nav_act1_specimen_archive_to_act1_feeding_station",
        "alarm_hunter_specimen_archive",
    ],
    "background_key": "act1_specimen_archive",
    "background_file": "backgrounds/act1_specimen_archive.webp",
    "room_animation": "breathe",
    "hints": [
        {
            "text": "The archive holds the Choir's records of every species they've collected. The data crystals and reading device are worth a look.",
            "when": [],
        },
        {
            "text": "One data crystal is out of place, a personal log perhaps. Take it and use it on the reading device.",
            "when": [NHAS("data_crystal_personal_log")],
        },
        {
            "text": "You have the data crystal. Insert it into the reading device to decrypt it.",
            "when": [HAS("data_crystal_personal_log"), NF("archive_accessed")],
        },
        {
            "text": "The holographic display shows the Convergence's path of destruction. Examine it to see what you're up against.",
            "when": [F("archive_accessed"), NF("convergence_history_known")],
        },
        {
            "text": "You've uncovered the Choir's records and the Convergence's history. It will matter deeper in.",
            "when": [F("archive_accessed"), F("convergence_history_known")],
        },
        {
            "text": "When the drone comes, drop behind the stone benches.",
            "when": [F("curator_glimpsed"), {"type": "flag_not", "flag": "alarm_hunters_out"}],
        },
        {
            "text": "The drone is coming! Drop behind the stone benches (Hand on them), now.",
            "when": [{"type": "patrol_near", "patrol": "hunter_patrol"}],
        },
    ],
    "character": {"x": 432, "y": 601, "facing": "left", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.12,
                "y": 0.4,
                "radius": 0.25,
                "color": [140, 80, 200],
                "pulse_speed": 0.35,
                "pulse_amount": 0.25,
                "alpha": 0.3,
                "phase": 0,
            },
            {
                "x": 0.88,
                "y": 0.4,
                "radius": 0.25,
                "color": [120, 60, 180],
                "pulse_speed": 0.4,
                "pulse_amount": 0.2,
                "alpha": 0.25,
                "phase": 1.5,
            },
            {
                "x": 0.5,
                "y": 0.3,
                "radius": 0.25,
                "color": [60, 200, 180],
                "pulse_speed": 0.5,
                "pulse_amount": 0.3,
                "alpha": 0.22,
                "phase": 0.8,
            },
        ],
    },
    "ambient_audio": "audio/ambient_archive.mp3",
    "walk_area": {"floor": [[58, 639], [299, 603], [434, 603], [434, 559], [314, 559], [314, 488], [72, 556]]},
    "lighting_variants": [
        {
            "when": [F("curator_glimpsed"), NF("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.12,
                        "y": 0.4,
                        "radius": 0.25,
                        "color": [140, 80, 200],
                        "pulse_speed": 0.35,
                        "pulse_amount": 0.25,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.88,
                        "y": 0.4,
                        "radius": 0.25,
                        "color": [120, 60, 180],
                        "pulse_speed": 0.4,
                        "pulse_amount": 0.2,
                        "alpha": 0.25,
                        "phase": 1.5,
                    },
                    {
                        "x": 0.5,
                        "y": 0.3,
                        "radius": 0.25,
                        "color": [60, 200, 180],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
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
            },
        },
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

crystal_rack = {
    "id": "crystal_rack",
    "name": "Data Crystal Archive",
    "description": "Floor-to-ceiling racks of glowing data crystals, each one a species' complete record.",
    "position": {"x": 0, "y": 0},
    "size": {"width": 318, "height": 503},
    "visual": {"color": "#3a4a5a", "label": "Crystals"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Thousands of crystals, some ancient and faded, some bright and new. Each one an entire species, catalogued and filed."),
        ]),
        I("hand", [
            M("I slot a random crystal into the reader. A six-legged, furry, clever-eyed species, a lush green world, and the red symbol: consumed. I put it back."),
        ]),
        I("talk", [M("\"A library of the dead,\" I whisper.")]),
        I("move", [M("It's fused to the wall. Taking a whole library home is frowned on everywhere, apparently.")]),
    ],
    "hiding_spot": False,
}

personal_log_crystal = {
    "id": "personal_log_crystal",
    "name": "Misplaced Data Crystal",
    "description": "A crystal unlike the others: personal records, not specimen data.",
    "position": {"x": 103, "y": 346},
    "size": {"width": 26, "height": 68},
    "sprite": {
        "file": "sprites/personal_log_crystal.png",
        "frame_width": 32,
        "frame_height": 64,
        "columns": 4,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.8,
    },
    "visual": {"color": "#5a6a7a", "label": "Crystal", "animation": "glimmer"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Smaller than the rest, a different hue, misfiled among the specimens. Its pulse is more complex. Personal data: a Choir officer's private log, maybe."),
        ]),
        I("hand", [
            M("I pocket it. Alien script and maths I can't read yet, but it looks like part of a translation key. Find more fragments and I might read Choir writing."),
            ADD("data_crystal_personal_log"),
            HIDE("personal_log_crystal"),
            SF("data_crystal_taken"),
            SOUND("discovery"),
            SF("cipher_fragment_1_found"),
        ], when=[NHAS("data_crystal_personal_log")]),
        I("talk", [M("\"Someone was here before me.\" The crystal pulses faintly, as if eager to talk.")]),
        I("move", [M("It's small enough to carry, if I can get it out of its slot.")]),
    ],
    "hiding_spot": False,
}

reading_device = {
    "id": "reading_device",
    "name": "Crystal Reading Device",
    "description": "A pedestal reader for data crystals that projects them as holograms.",
    "position": {"x": 458, "y": 394},
    "size": {"width": 141, "height": 183},
    "visual": {"color": "#4a5a6a", "label": "Reader"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A crystal reader on an ornate pedestal. Slot a crystal in and it projects the contents above. Efficient and deeply impersonal."),
        ]),
        I("use_item", [
            M("I slot in the personal log. Dense alien text fills the air, threaded with star maps and sketches. Buried in it, partial translation keys. I'd need more fragments to finish the cipher, but it's a start."),
            SF("archive_accessed"),
            {"type": "add_score", "points": 2, "id": "archive_accessed"},
        ], when=[HAS("data_crystal_personal_log")], item="data_crystal_personal_log"),
        I("hand", [M("It flickers alien text at my touch and goes dark. It needs a crystal.")]),
        I("talk", [M("\"Find a crystal that fits and I might learn something.\" The empty slot seems to agree.")]),
        I("move", [M("It's plumbed in with cables thicker than my arm. It stays.")]),
        I("use_item", [
            M("I pour stasis fluid into the reader's reservoir. It whirs up brighter; the fluid powers it. Now it can decode deeper layers of any crystal I insert."),
            SOUND("discovery"),
            SF("reader_enhanced"),
            REM("stasis_fluid_vial"),
        ], when=[HAS("stasis_fluid_vial"), {"type": "flag_not", "flag": "reader_enhanced"}], item="stasis_fluid_vial"),
        I("use_item", [
            M("I slot in my tag. Up come my vitals, a small primate from the third planet of a yellow star, and a queue of seven marks with mine at the very back. Low priority. For once in my life, I'm glad to be at the bottom of a list."),
            SOUND("discovery"),
            SF("specimen_classification_known"),
            {"type": "add_score", "points": 2, "id": "specimen_classification_known"},
        ], when=[HAS("specimen_tag")], item="specimen_tag"),
    ],
    "hiding_spot": False,
}

holographic_display = {
    "id": "holographic_display",
    "name": "Holographic Planet Display",
    "description": "Holograms of catalogued worlds drift above the archive, most marked in red.",
    "position": {"x": 521, "y": 335},
    "size": {"width": 383, "height": 511},
    "visual": {"color": "#2a1a3a", "label": "Holograms", "animation": "pulse"},
    "sprite": {
        "file": "sprites/holographic_planets.png",
        "frame_width": 322,
        "frame_height": 322,
        "columns": 4,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.4,
    },
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Planets drift overhead: lush worlds, ice worlds, gas giants with inhabited moons. Nearly all marked with the red consumption symbol. Not dozens. Thousands, going back billions of years."),
            SOUND("discovery"),
            SF("convergence_history_known"),
            {"type": "add_score", "points": 1, "id": "convergence_history_known"},
            {"type": "set_animation", "object": "holographic_display", "value": ""},
        ]),
        I("talk", [M("\"Some kind of catalogue,\" I say. Glyphs scroll in answer to my voice. I can't read any of them.")]),
        I("move", [M("I try to grab a planet. My hand goes straight through. Six-year-old me is thrilled anyway.")]),
        I("hand", [
            M("I flick the hologram. A thousand red-marked worlds spin past like a slot machine and click to a stop on a small blue one. I don't like that at all."),
            SF("hologram_spun"),
            {"type": "add_score", "points": 1, "id": "hologram_spun"},
        ]),
        I("use_item", [
            M("I hold my tag up to the hologram. It spins, clicks, and stops on the small blue one again. It knows where I'm from."),
        ], item="specimen_tag"),
    ],
    "hiding_spot": False,
}

right_crystal_wall = {
    "id": "right_crystal_wall",
    "name": "Dark Crystal Rack",
    "description": "The right wall holds darker crystals, almost black.",
    "position": {"x": 763, "y": 0},
    "size": {"width": 197, "height": 481},
    "visual": {"color": "#2a1a3a", "label": "Dark Crystals"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Almost black, with violet cores, and labelled differently. Personal logs, mission reports? Not specimen data, anyway."),
        ]),
        I("hand", [M("Unlike the left rack, these are locked in. The Choir wanted these kept safe.")]),
    ],
}

archive_benches = {
    "id": "archive_benches",
    "name": "Stone Benches",
    "description": "Two worn benches flanking the central pedestal.",
    "position": {"x": 650, "y": 496},
    "size": {"width": 68, "height": 97},
    "visual": {"color": "#3a3a4a", "label": "Benches"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("hand", [M("I drop flat behind the benches, cheek to the cold floor. Don't breathe."), {"type": "start_hiding"}], when=[{"type": "patrol_near", "patrol": "hunter_patrol"}]),
        I("look", [
            M("Two seats worn smooth. The Choir sat here to admire the worlds they'd stripped. A chapel to their own appetite."),
        ]),
        I("hand", [
            M("A bench grown out of the floor, shaped for something with more legs than me. Front-row seat to the end of worlds."),
        ]),
    ],
    "hiding_spot": True,
}

nav_act1_specimen_archive_to_act1_feeding_station = {
    "id": "nav_act1_specimen_archive_to_act1_feeding_station",
    "name": "Back to Feeding Station",
    "description": "A passage leading back to the Feeding Station.",
    "position": {"x": 280, "y": 640},
    "size": {"width": 440, "height": 80},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Exit"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        {"verb": "look", "response": "The heavy door back to the feeding station.", "then": []},
        I("move", [
            VIEW("act1_feeding_station", at={"x": 675, "y": 647, "facing": "left"}),
            SF("feeding_station_visited"),
            M("I push back through into the warm, humid feeding station."),
        ]),
        I("hand", [M("The passage walls are polished smooth by countless things passing through.")]),
        I("talk", [M("A low rhythmic pulsing comes from beyond the passage, like a heartbeat.")]),
    ],
}

alarm_hunter_specimen_archive = {
    "id": "alarm_hunter_specimen_archive",
    "name": "Hunter Drone",
    "description": "A hunter drone, answering the alarm.",
    "position": {"x": 250, "y": 625},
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

VIEWS = [act1_specimen_archive]
OBJECTS = [
    crystal_rack,
    personal_log_crystal,
    reading_device,
    holographic_display,
    right_crystal_wall,
    archive_benches,
    nav_act1_specimen_archive_to_act1_feeding_station,
    alarm_hunter_specimen_archive,
]
