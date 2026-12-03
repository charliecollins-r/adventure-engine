"""Security Hub: The key card, the console map, the live monitors and camera feeds, and the Emergency Override. The Curator sighting plays the first time he walks in (see EVENTS in shared.py).

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_security_hub ───────────────────────────────────────────────────────────────────────────────────
act1_security_hub = {
    "id": "act1_security_hub",
    "name": "Security Hub",
    "objects": [
        "security_console",
        "hub_screen_right",
        "hub_screen_center",
        "hub_screen_middle",
        "hub_cover_open",
        "hub_override_lit",
        "hub_override_lit_closed",
        "hub_override_button",
        "key_card_drawer",
        "overturned_chair",
        "nav_act1_security_hub_to_act1_containment_corridor",
        "security_black_cat",
        "alarm_hunter_security_hub",
    ],
    "background_key": "act1_security_hub",
    "background_file": "backgrounds/act1_security_hub.webp",
    "room_animation": "scan",
    "hints": [
        {
            "text": "The deck's security station. The console, the big red button and the drawer unit on the wall are worth a closer look.",
            "when": [],
        },
        {
            "text": "The console's feeds show the corridor and the cages live. Watch the drone go by to learn its timing.",
            "when": [F("curator_glimpsed")],
        },
        {
            "text": "The emergency override is dead. Something else must arm it, maybe the Processing Lab terminal.",
            "when": [
                {"type": "flag_not", "flag": "terminal_unlocked"},
                {"type": "flag_not", "flag": "security_locks_overridden"},
            ],
        },
        {
            "text": "The drawer unit on the wall is jammed half-open, and there are key cards inside.",
            "when": [NHAS("containment_key_card")],
        },
        {
            "text": "You have the key card and the locks are open. The vent in the corridor floor leads to the airlock bay.",
            "when": [HAS("containment_key_card"), F("security_locks_overridden")],
        },
        {
            "text": "The override is armed. Press the red button.",
            "when": [F("terminal_unlocked"), {"type": "flag_not", "flag": "security_locks_overridden"}],
        },
        {
            "text": "The drawer on the wall has something worth taking. The red button is dead until something else on this deck arms it, maybe the Processing Lab terminal.",
            "when": [{"type": "flag_not", "flag": "terminal_unlocked"}, NHAS("containment_key_card")],
        },
        {
            "when": [NF("security_locks_overridden"), NHAS("surgical_probe"), F("terminal_unlocked")],
            "text": "Once the alarm goes, you can't come back for things. Something in the ducts spins very fast; a thin, strong tool from the lab might stop it.",
        },
        {
            "when": [NF("security_locks_overridden"), NHAS("containment_key_card"), F("terminal_unlocked")],
            "text": "Once the alarm goes, you can't come back for things. Doors beyond the ducts will want a key card, and there's one on this deck.",
        },
    ],
    "character": {"x": 231, "y": 697, "facing": "left", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.35,
                "y": 0.3,
                "radius": 0.2,
                "color": [60, 180, 200],
                "pulse_speed": 0.7,
                "pulse_amount": 0.35,
                "alpha": 0.28,
                "phase": 0,
            },
            {
                "x": 0.65,
                "y": 0.25,
                "radius": 0.18,
                "color": [50, 160, 180],
                "pulse_speed": 0.8,
                "pulse_amount": 0.3,
                "alpha": 0.22,
                "phase": 1,
            },
            {
                "x": 0.5,
                "y": 0.4,
                "radius": 0.25,
                "color": [40, 200, 160],
                "pulse_speed": 0.5,
                "pulse_amount": 0.25,
                "alpha": 0.22,
                "phase": 2,
            },
            {
                "x": 0.2,
                "y": 0.35,
                "radius": 0.15,
                "color": [200, 50, 40],
                "pulse_speed": 1.2,
                "pulse_amount": 0.5,
                "alpha": 0.2,
                "phase": 0,
            },
        ],
    },
    "ambient_audio": "audio/ambient_ship_drone.mp3",
    "walk_area": {
        "floor": [
            [155, 717],
            [284, 720],
            [333, 633],
            [622, 633],
            [703, 671],
            [707, 713],
            [775, 717],
            [837, 643],
            [858, 527],
            [801, 661],
            [735, 669],
            [617, 613],
            [509, 601],
            [370, 627],
            [278, 621],
            [185, 631],
            [129, 662],
        ],
    },
    "lighting_variants": [
        {
            "when": [F("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.35,
                        "y": 0.3,
                        "radius": 0.2,
                        "color": [60, 180, 200],
                        "pulse_speed": 0.7,
                        "pulse_amount": 0.35,
                        "alpha": 0.28,
                        "phase": 0,
                    },
                    {
                        "x": 0.65,
                        "y": 0.25,
                        "radius": 0.18,
                        "color": [50, 160, 180],
                        "pulse_speed": 0.8,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
                        "phase": 1,
                    },
                    {
                        "x": 0.5,
                        "y": 0.4,
                        "radius": 0.25,
                        "color": [40, 200, 160],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.25,
                        "alpha": 0.22,
                        "phase": 2,
                    },
                    {
                        "x": 0.2,
                        "y": 0.35,
                        "radius": 0.15,
                        "color": [200, 50, 40],
                        "pulse_speed": 1.2,
                        "pulse_amount": 0.5,
                        "alpha": 0.2,
                        "phase": 0,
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
            },
        },
        {
            "when": [F("curator_glimpsed"), NF("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.35,
                        "y": 0.3,
                        "radius": 0.2,
                        "color": [60, 180, 200],
                        "pulse_speed": 0.7,
                        "pulse_amount": 0.35,
                        "alpha": 0.28,
                        "phase": 0,
                    },
                    {
                        "x": 0.65,
                        "y": 0.25,
                        "radius": 0.18,
                        "color": [50, 160, 180],
                        "pulse_speed": 0.8,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
                        "phase": 1,
                    },
                    {
                        "x": 0.5,
                        "y": 0.4,
                        "radius": 0.25,
                        "color": [40, 200, 160],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.25,
                        "alpha": 0.22,
                        "phase": 2,
                    },
                    {
                        "x": 0.2,
                        "y": 0.35,
                        "radius": 0.15,
                        "color": [200, 50, 40],
                        "pulse_speed": 1.2,
                        "pulse_amount": 0.5,
                        "alpha": 0.2,
                        "phase": 0,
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

# ── the view act1_security_cctv ──────────────────────────────────────────────────────────────────────────────────
act1_security_cctv = {
    "id": "act1_security_cctv",
    "name": "Security Feeds",
    "objects": [],
    "background_key": "act1_security_cctv",
    "background_color": "#020806",
    "back_label": "Step back",
    "enter_sound": None,
    "cctv": {
        "cameras": [
            {"view": "act1_stasis_hold", "label": "1"},
            {"view": "act1_containment_corridor", "label": "2"},
            {"view": "act1_feeding_station", "label": "3"},
        ],
        "overlay": "sprites/feed_overlay.png",
        "static": {"file": "sprites/feed_static.png", "columns": 4},
        "camera_flag": "cctv_camera",
    },
    "hints": [
        {
            "text": "Switch cameras with the arrows. Anything that sweeps the corridor and the cages shows up here first.",
            "when": [],
        },
        {
            "text": "The drone crosses the corridor, then the cages, every 45 seconds by the clock. Note when it passes, then move between sweeps.",
            "when": [F("curator_glimpsed")],
        },
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

security_console = {
    "id": "security_console",
    "name": "Security Console",
    "description": "The security console: a status screen with a deck map, and controls for the three big feeds.",
    "position": {"x": 406, "y": 343},
    "size": {"width": 406, "height": 172},
    "visual": {"color": "#2a2a4a", "label": "Console"},
    "initial_state": "locked",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A deck map. Every door's a red padlock, and so is the grate in the corridor floor. Behind it, a shaft winds out to a hatch on the hull. One big symbol sits dark under a red cross: whatever it does, it isn't ready."),
            SF("security_hub_accessed"),
            SF("console_map_read"),
        ], when=[{"type": "flag_not", "flag": "security_locks_overridden"}, {"type": "flag_not", "flag": "console_map_read"}]),
        I("look", [
            M("Along the shaft behind that grate: a skull in a cloud, then a spinning fan, then a hatch with the same card-slot symbol as the cards in that drawer. Somebody drew me a shopping list."),
            SF("security_hub_accessed"),
        ], when=[{"type": "flag_not", "flag": "security_locks_overridden"}, F("console_map_read")]),
        I("look", [
            M("Every containment lock on the map is open now, and red warnings pulse across it. I did that."),
            SF("security_hub_accessed"),
        ], when=[F("security_locks_overridden")]),
        I("hand", [
            SF("security_hub_accessed"),
            {
                "type": "conditional_effect",
                "when": [F("curator_glimpsed")],
                "then": [
                    M("Three live feeds: the hall I woke up in, the corridor outside, and a room of glowing cages. A hunter drone sweeps through on the same loop every forty-five seconds, since my pod turned up empty. Watch it go by, and I can time my moves around it."),
                ],
                "else": [
                    M("Three live feeds: the hall I woke up in, the corridor outside, and a room of glowing cages. Nothing moving. Somewhere a hunter drone hangs folded in its cradle, waiting for a reason."),
                ],
            },
            SOUND("discovery"),
            SF("curator_location_known"),
            {"type": "add_score", "points": 2, "id": "curator_location_known"},
            VIEW("act1_security_cctv"),
        ], when=[{"type": "flag_not", "flag": "curator_location_known"}]),
        I("hand", [
            SF("security_hub_accessed"),
            M("Back to the feeds: the hall, the corridor, the cages. The drone's loop runs every forty-five seconds."),
            VIEW("act1_security_cctv"),
        ], when=[F("curator_location_known")]),
        I("move", [M("It's cabled into the floor, and it's the only thing on this ship that's helped me. It stays.")]),
        I("talk", [M("I mutter the symbols on the display. A few keep recurring. Status codes, maybe. Or countdowns.")]),
        I("use_item", [M("No slot for it. The console wants a hand, not a card.")], item="containment_key_card"),
    ],
    "hiding_spot": False,
}

hub_screen_right = {
    "id": "hub_screen_right",
    "name": "Right Monitor",
    "description": "A monitor watching the corridor outside.",
    "position": {"x": 726.2, "y": 171.1},
    "size": {"width": 132.0, "height": 122.7},
    "visual": {"color": "rgba(120,255,200,0.15)", "label": "Right Monitor"},
    "initial_state": "default",
    "initially_visible": True,
    "walk_to": False,
    "screen_feed": {
        "view": "act1_containment_corridor",
        "focus": {"x": 0.5, "y": 0.5},
        "radius": "22%",
        "opacity": 1,
        "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
        "when": [F("curator_glimpsed")],
    },
    "interactions": [
        I("look", [M("Dark glass, for now. Something in the console behind it is clicking awake.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("hand", [M("Dark glass, for now. Something in the console behind it is clicking awake.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("look", [
            SF("cctv_camera", "act1_containment_corridor"),
            M("The corridor outside, from a camera up near the ceiling. Every patrol has to come through there."),
            SF("curator_location_known"),
            {"type": "add_score", "points": 2, "id": "curator_location_known"},
            VIEW("act1_security_cctv"),
        ]),
        I("hand", [SF("cctv_camera", "act1_containment_corridor"), VIEW("act1_security_cctv")]),
        I("talk", [M("\"Hello?\" Nobody on the screen looks up. Good.")]),
    ],
}

hub_screen_center = {
    "id": "hub_screen_center",
    "name": "Center Monitor",
    "description": "The big monitor in the middle, watching the hall I woke up in.",
    "position": {"x": 393.1, "y": 181.2},
    "size": {"width": 121.5, "height": 112.8},
    "visual": {"color": "rgba(120,255,200,0.15)", "label": "Center Monitor"},
    "initial_state": "default",
    "initially_visible": True,
    "walk_to": False,
    "screen_feed": {
        "view": "act1_stasis_hold",
        "focus": {"x": 0.42, "y": 0.55},
        "radius": "22%",
        "opacity": 1,
        "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
        "when": [F("curator_glimpsed")],
    },
    "interactions": [
        I("look", [M("Dark glass, for now. Something in the console behind it is clicking awake.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("hand", [M("Dark glass, for now. Something in the console behind it is clicking awake.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("look", [
            SF("cctv_camera", "act1_stasis_hold"),
            M("The hall I woke up in, live. My pod's still hanging open. From up here it looks even less like home."),
            SF("curator_location_known"),
            {"type": "add_score", "points": 2, "id": "curator_location_known"},
            VIEW("act1_security_cctv"),
        ]),
        I("hand", [SF("cctv_camera", "act1_stasis_hold"), VIEW("act1_security_cctv")]),
        I("talk", [M("\"Hello?\" Nobody on the screen looks up. Good.")]),
    ],
}

hub_screen_middle = {
    "id": "hub_screen_middle",
    "name": "Middle Monitor",
    "description": "A monitor showing a room of glowing cages.",
    "position": {"x": 556.5, "y": 174.9},
    "size": {"width": 126.8, "height": 122.7},
    "visual": {"color": "rgba(120,255,200,0.15)", "label": "Middle Monitor"},
    "initial_state": "default",
    "initially_visible": True,
    "walk_to": False,
    "screen_feed": {
        "view": "act1_feeding_station",
        "focus": {"x": 0.5, "y": 0.55},
        "radius": "22%",
        "opacity": 1,
        "filter": "grayscale(1) sepia(1) hue-rotate(130deg) saturate(2.2) brightness(1.05) contrast(1.1)",
        "when": [F("curator_glimpsed")],
    },
    "interactions": [
        I("look", [M("Dark glass, for now. Something in the console behind it is clicking awake.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("hand", [M("Dark glass, for now. Something in the console behind it is clicking awake.")], when=[{"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "security_locks_overridden"}]),
        I("look", [
            SF("cctv_camera", "act1_feeding_station"),
            M("The feeding room, live. The thing in the cage is still pacing."),
            SF("curator_location_known"),
            {"type": "add_score", "points": 2, "id": "curator_location_known"},
            VIEW("act1_security_cctv"),
        ], when=[F("feeding_station_visited")]),
        I("look", [
            SF("cctv_camera", "act1_feeding_station"),
            M("A room of glowing cages. Something in one of them is pacing."),
            SF("curator_location_known"),
            {"type": "add_score", "points": 2, "id": "curator_location_known"},
            VIEW("act1_security_cctv"),
        ]),
        I("hand", [SF("cctv_camera", "act1_feeding_station"), VIEW("act1_security_cctv")]),
        I("talk", [M("\"Hello?\" Nobody on the screen looks up. Good.")]),
    ],
}

hub_cover_open = {
    "id": "hub_cover_open",
    "name": "The override cover, open",
    "description": "The override's clear cover, flipped up.",
    "position": {"x": 454.9, "y": 453.8},
    "size": {"width": 10, "height": 10},
    "visual": {"color": "transparent", "label": ""},
    "sprite": {
        "file": "sprites/hub_cover_open.png",
        "frame_width": 160,
        "frame_height": 161,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.6977,
        "pass_through": True,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [],
}

hub_override_lit = {
    "id": "hub_override_lit",
    "name": "Emergency Override",
    "description": "The emergency override on the security console.",
    "position": {"x": 460.5, "y": 496.9},
    "size": {"width": 52, "height": 76},
    "visual": {"color": "transparent", "label": "Override"},
    "sprite": {
        "file": "sprites/hub_button_glow.png",
        "frame_width": 220,
        "frame_height": 190,
        "columns": 4,
        "rows": 1,
        "frame_rate": 4,
        "scale": 0.6977,
        "pass_through": True,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [],
}

hub_override_lit_closed = {
    "id": "hub_override_lit_closed",
    "name": "Emergency Override",
    "description": "The emergency override glowing under its closed cover.",
    "position": {"x": 460.5, "y": 496.9},
    "size": {"width": 52, "height": 76},
    "visual": {"color": "transparent", "label": "Override"},
    "sprite": {
        "file": "sprites/hub_button_glow_closed.png",
        "frame_width": 220,
        "frame_height": 190,
        "columns": 4,
        "rows": 1,
        "frame_rate": 4,
        "scale": 0.6977,
        "pass_through": True,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [],
}

hub_override_button = {
    "id": "hub_override_button",
    "name": "Emergency Override",
    "description": "A big red button in a hazard-striped box on the security console.",
    "position": {"x": 414, "y": 318},
    "size": {"width": 92, "height": 112},
    "visual": {"color": "transparent", "label": "Override"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A big red button in a hazard-striped box, under a clear cover: a containment override. Not broken, just unarmed. Something elsewhere on the ship's network has to wake it."),
        ], when=[{"type": "flag_not", "flag": "terminal_unlocked"}]),
        I("look", [
            {
                "type": "conditional_effect",
                "when": [F("hub_cover_open")],
                "then": [
                    M("It's glowing now. Whatever I did at that lab terminal woke it up. One push and every lock on this deck lets go: the grate in the corridor floor, the cages, and whatever's been waiting behind the doors."),
                ],
                "else": [
                    M("Glowing under its little clear lid now, like it's been expecting me. One push and every lock on this deck lets go, the grate in the corridor floor included. And whatever's been waiting behind the doors."),
                ],
            },
        ], when=[F("terminal_unlocked"), NF("security_locks_overridden")]),
        I("look", [M("The override's dark again. Every lock on the deck is open, thanks to me.")], when=[F("security_locks_overridden")]),
        I("hand", [
            M("I flip up the clear cover. Click. Nothing between me and the big red button now. That's never good."),
            SF("hub_cover_open"),
            SHOW("hub_cover_open"),
            {
                "type": "conditional_effect",
                "when": [F("terminal_unlocked"), NF("security_locks_overridden")],
                "then": [HIDE("hub_override_lit_closed"), SHOW("hub_override_lit")],
            },
        ], when=[NF("hub_cover_open")]),
        I("hand", [M("I press it. It sinks limply and springs back. It has to be armed from some other system on this deck.")], when=[{"type": "flag_not", "flag": "terminal_unlocked"}]),
        I("hand", [
            {
                "type": "conditional_effect",
                "when": [F("feeding_station_visited")],
                "then": [
                    M("I press it. A wet click, then heavy thunks across the deck: every lock on this level lets go. Whatever patrols here will notice. On the feed, the middle barrier in the feeding station goes dark. Four arms. A blur. Gone."),
                ],
                "else": [
                    M("I press it. A wet click, then heavy thunks across the deck: every lock on this level lets go. Whatever patrols here will notice. On one feed, an energy barrier in a purple-lit room goes dark. Four arms. A blur. Gone."),
                ],
            },
            DELAY(6.5, [
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_security_hub")],
                    "then": [
                        {
                            "type": "conditional_effect",
                            "when": [ANY(F("promised_freedom"), F("prisoner_fed"))],
                            "then": [
                                M("Kept. Your word, kept. Few ever have. I will not forget the wet one.", style="telepathic", journal=True),
                            ],
                            "else": [
                                M("The door opens. I do not know why you did this, small one. ...Thank you anyway.", style="telepathic", journal=True),
                            ],
                        },
                    ],
                },
            ]),
            SOUND("alarm"),
            SF("security_locks_overridden"),
            {"type": "add_score", "points": 5, "id": "security_locks_overridden"},
            SF("prisoner_freed"),
            HIDE("caged_prisoner"),
            SHOW("prisoner_cage_scratches"),
            HIDE("hub_override_lit"),
            HIDE("hub_override_lit_closed"),
        ], when=[F("terminal_unlocked"), NF("security_locks_overridden"), HAS("surgical_probe"), HAS("containment_key_card")]),
        I("hand", [
            {
                "type": "conditional_effect",
                "when": [NHAS("containment_key_card")],
                "then": [
                    M("My hand hovers. That hatch at the end of the shaft wants a card, and the drawer behind me is full of them."),
                ],
                "else": [M("My hand hovers. That fan on the map. I want something thin and strong to jam it with first.")],
            },
            M("Once I press this, every hunter on the deck comes running, and I won't get back up here for anything I forgot."),
        ], when=[
            F("terminal_unlocked"),
            NF("security_locks_overridden"),
            ANY(NHAS("surgical_probe"), NHAS("containment_key_card")),
        ]),
        I("hand", [M("The button is dark. Every lock is already open.")], when=[F("security_locks_overridden")]),
        {"verb": "talk", "then": [M("\"Big red button,\" I tell it, respectfully.")], "when": []},
        I("use_item", [M("No slot, no screw. It wants arming, not picking.")], item="containment_key_card"),
        I("use_item", [M("No slot, no screw. It wants arming, not picking.")], item="surgical_probe"),
    ],
}

key_card_drawer = {
    "id": "key_card_drawer",
    "name": "Security Drawer",
    "description": "A drawer grown into the wall beside the console, jammed half-open.",
    "position": {"x": 793, "y": 376},
    "size": {"width": 61, "height": 79},
    "visual": {"color": "#3a3a3a", "label": "Drawer", "animation": ""},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A drawer grown into the wall, jammed half-open. Inside, bio-organic key cards pulse faintly, each stamped with the same little card-slot symbol."),
        ], when=[NHAS("containment_key_card")]),
        {
            "verb": "look",
            "when": [HAS("containment_key_card")],
            "response": "The cards left in the drawer are a higher clearance. Too high for me.",
            "then": [],
        },
        I("hand", [
            M("I work a key card out of the jammed drawer. It pulses like a heartbeat: circuitry in compressed cartilage. Somewhere on this ship there's a slot with this symbol on it."),
            ADD("containment_key_card"),
            SF("containment_key_obtained"),
            {"type": "add_score", "points": 2, "id": "containment_key_obtained"},
            {"type": "set_animation", "object": "key_card_drawer", "value": ""},
        ], when=[NHAS("containment_key_card")]),
        {
            "verb": "hand",
            "when": [HAS("containment_key_card")],
            "response": "I already have a key card. The rest are too high a clearance for me.",
            "then": [],
        },
        {
            "verb": "talk",
            "when": [],
            "response": "A faint label over the slot: three glyphs and a clearance level. The lowest tier, if I'm reading it right.",
            "then": [],
        },
        {
            "verb": "move",
            "when": [],
            "response": "It slides on organic rails but won't come out. It's grown into the wall.",
            "then": [],
        },
    ],
    "hiding_spot": False,
}

overturned_chair = {
    "id": "overturned_chair",
    "name": "Overturned Chair",
    "description": "An overturned chair with a snapped leg.",
    "position": {"x": 219, "y": 388},
    "size": {"width": 189, "height": 164},
    "visual": {"color": "#3a3a2a", "label": "Chair"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [M("One leg snapped clean off, and deep scratches in the floor beneath. Someone was dragged out of here.")]),
        I("hand", [M("Beside the chair, five parallel gouges in the floor. Claws, or fingers holding on.")]),
    ],
    "hiding_spot": True,
}

nav_act1_security_hub_to_act1_containment_corridor = {
    "id": "nav_act1_security_hub_to_act1_containment_corridor",
    "name": "Back to Corridor",
    "description": "A passage leading to the Containment Corridor.",
    "position": {"x": 284, "y": 640},
    "size": {"width": 422, "height": 80},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Back"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        {"verb": "look", "response": "The way back to the containment corridor, behind me.", "then": []},
        I("move", [
            {
                "type": "conditional_effect",
                "when": [F("corridor_visited"), NF("cat_petted")],
                "then": [SHOW("black_cat"), SF("cat_seen")],
            },
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 772, "y": 558, "facing": "left"}),
            M("I step back through the translucent panels into the corridor."),
        ]),
        I("hand", [M("I push aside a curtain of dangling neural fibres and step into the corridor.")]),
        I("talk", [M("The corridor hums beyond the doorway.")]),
    ],
}

security_black_cat = {
    "id": "security_black_cat",
    "name": "Black Cat",
    "description": "The black cat, sitting on the security console like it owns the place.",
    "position": {"x": 660, "y": 412},
    "size": {"width": 60, "height": 70},
    "visual": {"color": "rgba(0,0,0,0)", "label": "Black Cat"},
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [
        I("look", [
            M("The black cat has followed me and taken the console like it owns the place. Maybe it does. Nothing here bothers it."),
        ]),
        I("hand", [
            M("It allows exactly one scratch behind the ear. Then, holding my gaze, it pushes a stylus off the console. On purpose."),
            {"type": "add_score", "points": 2, "id": "cat_followed"},
        ]),
        I("talk", [M("\"Who's a good alien-ship cat?\" It blinks slowly. I've been judged and found adequate.")]),
        I("move", [M("I try to shoo it off the console. It stays exactly where it is. Cats.")]),
    ],
    "walk_to": False,
    "sprite": {
        "file": "sprites/black-cat.png",
        "frame_width": 119,
        "frame_height": 184,
        "columns": 10,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.23,
    },
    "shadow": {"offset_x": 0, "offset_y": -1, "opacity": 0.55, "width": 30, "height": 6, "color": "rgba(20,6,6,0.9)"},
    "layer": "front",
}

alarm_hunter_security_hub = {
    "id": "alarm_hunter_security_hub",
    "name": "Hunter Drone",
    "description": "A hunter drone, answering the alarm.",
    "position": {"x": 560, "y": 645},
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

VIEWS = [act1_security_hub, act1_security_cctv]
OBJECTS = [
    security_console,
    hub_screen_right,
    hub_screen_center,
    hub_screen_middle,
    hub_cover_open,
    hub_override_lit,
    hub_override_lit_closed,
    hub_override_button,
    key_card_drawer,
    overturned_chair,
    nav_act1_security_hub_to_act1_containment_corridor,
    security_black_cat,
    alarm_hunter_security_hub,
]
