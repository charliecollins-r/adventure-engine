"""The first floor's items, combinations, events (the atmosphere beats, the Curator sighting, the alarm escape),
patrols (the hunter sweep, the alarm's corridor drone) and the lab terminal's keypad.

Written into scenario.json by scripts/build_first_floor.py. Item ids are not object ids: use_item, has_item and
combinations take the ITEM id. Consumption is always explicit (remove_item, consumes).
"""
from ._kit import *

# ── items ────────────────────────────────────────────────────────────────────────────────────────────────────

ITEMS = [
    {
        "id": "empty_sample_jar",
        "name": "Empty Sample Jar",
        "description": "A small bio-organic jar from the processing lab, now empty. Good for liquid samples.",
        "icon": "jar",
        "examine": [
            I("look", [M("A little jar of ship-stuff, seal broken but intact. It could hold a few ounces of liquid.")]),
            I("hand", [M("Lighter than glass and slightly warm. It still smells of formaldehyde, or the alien equivalent.")]),
        ],
    },
    {
        "id": "stasis_fluid_vial",
        "name": "Stasis Fluid Vial",
        "description": "A vial of amber stasis fluid from my broken pod, still faintly shimmering.",
        "icon": "vial",
        "examine": [
            I("look", [
                M("Warm, thick, faintly glowing amber. It kept me and hundreds of others under. Alien, but built to keep things alive."),
            ]),
            I("hand", [M("I swirl it. It moves like honey and clings to the glass.")]),
        ],
        "icon_file": "items/stasis_fluid_vial.png",
    },
    {
        "id": "pod_glass_shard",
        "name": "Pod Glass Shard",
        "description": "A curved shard from my broken stasis pod. Sharp enough to cut.",
        "icon": "shard",
        "examine": [
            I("look", [M("Translucent, curved, stained amber, razor-edged. Some composite stronger and lighter than glass.")]),
            I("hand", [M("I test the edge on my thumb. Blood, immediately. Careful with this.")]),
        ],
        "icon_file": "items/pod_glass_shard.png",
    },
    {
        "id": "surgical_probe",
        "name": "Surgical Scalpel",
        "description": "An alien surgical instrument: bone-like, with a needle tip and a scalpel edge.",
        "icon": "probe",
        "examine": [
            I("look", [
                M("Grown, not made: a needle point on one end, an edge on the other sharp enough to shave with. The grip's made for longer fingers, but it'll do."),
            ]),
        ],
        "icon_file": "items/surgical_probe.png",
    },
    {
        "id": "containment_key_card",
        "name": "Containment Key Card",
        "description": "A bio-organic access card from the security hub. Pulses faintly.",
        "icon": "card",
        "examine": [
            I("look", [
                M("Something like compressed cartilage laced with glowing circuits, pulsing like a heartbeat. Keyed to containment deck security."),
            ]),
        ],
        "icon_file": "items/containment_key_card.png",
    },
    {
        "id": "data_crystal_personal_log",
        "name": "Data Crystal — Personal Log",
        "description": "A small data crystal from the specimen archive: a Choir officer's personal records.",
        "icon": "crystal",
        "examine": [
            I("look", [
                M("Thumb-sized and faceted, its light shifting as I tilt it. A Choir personal log, holding a fragment of a translation cipher. Piece one of four."),
                SF("cipher_fragment_1_found"),
            ]),
        ],
        "icon_file": "items/data_crystal_personal_log.png",
    },
    {
        "id": "nutrient_paste_tube",
        "name": "Nutrient Paste Tube",
        "description": "A tube of grey nutrient slurry from the feeding station. Smells like wet cardboard and pennies.",
        "icon": "tube",
        "examine": [
            I("look", [
                M("Specimen feed, nutritionally complete for a dozen species and appetising to none. It could be bait: the drones are programmed to retrieve spilled feed."),
            ]),
        ],
        "icon_file": "items/nutrient_paste_tube.png",
    },
    {
        "id": "specimen_tag",
        "name": "Specimen Tag",
        "description": "My own specimen tag from the stasis pod. Proof of what I am to them.",
        "icon": "tag",
        "examine": [
            I("look", [
                M("Four characters, scratched in order on the back: the cataloguer's code. The seventh mark is pulsing now, fast, like it's angry. Whatever it's counting down to, the alarm moved it up."),
                {"type": "show_closeup", "image": "closeups/tag_code.webp"},
            ], when=[F("tag_code_scratched"), F("security_locks_overridden")]),
            I("look", [
                M("Four characters, scratched in order on the back: the cataloguer's code. The last of the seven marks has started to glow. Low priority, I thought. Not any more."),
                {"type": "show_closeup", "image": "closeups/tag_code.webp"},
            ], when=[F("tag_code_scratched"), F("curator_glimpsed")]),
            I("look", [
                M("Four characters, scratched in order on the back: the cataloguer's code. On the front, a ring of seven marks, six of them dark."),
                {"type": "show_closeup", "image": "closeups/tag_code.webp"},
            ], when=[F("tag_code_scratched")]),
            I("look", [
                M("A ring of seven marks on the back. The seventh mark is pulsing now, fast, like it's angry. Whatever it's counting down to, the alarm moved it up."),
            ], when=[F("security_locks_overridden")]),
            I("look", [
                M("A ring of seven marks on the back. The last of the seven marks has started to glow. Low priority, I thought. Not any more."),
            ], when=[F("curator_glimpsed")]),
            I("look", [
                M("On the back, a ring of seven marks, six of them dark. A countdown, and I'm the last mark. I'd rather not see it go out."),
            ]),
        ],
        "icon_file": "items/specimen_tag.png",
    },
    {
        "id": "emergency_suit_helmet",
        "name": "Emergency Suit Helmet",
        "description": "An alien emergency helmet. Too big for me, but it works.",
        "icon": "helmet",
        "examine": [
            I("look", [
                M("Made for a Choir skull, so it sits on me like a fishbowl, but the visor seals and the air system works. Good against vacuum and toxic air."),
            ]),
        ],
        "icon_file": "items/emergency_suit_helmet.png",
    },
    {
        "id": "ventilation_map",
        "name": "Ventilation Map",
        "description": "The escapee's map of the vents, scratched on a metal plate, north at the top. The Gut's east half is torn off. Look at it to read it.",
        "icon": "map",
        "examine": [
            I("look", [
                {
                    "type": "show_closeup",
                    "image": "closeups/vent_map_v6.webp",
                    "layers": [
                        {"image": "closeups/vent_map_v6_camp.png", "when": [F("camp_map_piece")]},
                        {"image": "closeups/vent_map_v6_keth.png", "when": [F("keth_marks")]},
                        {"image": "closeups/vent_map_v6_false.png", "when": [F("keth_false_marks"), NF("keth_marks")]},
                        {"image": "closeups/vent_map_v6_tunnels.png", "when": [F("vesk_allied")]},
                    ],
                },
                M("North at the top: the Outer Ducts along the bottom, the Gut in the middle (east half torn off), the Purge Core on top. Circles are cold folds, rings breathing ducts, skulls purge ducts, bars grates. Nothing marks where I am."),
            ]),
        ],
        "icon_file": "items/ventilation_map.png",
    },
    {
        "id": "restraint_strap",
        "name": "Restraint Strap",
        "description": "A long restraint strap cut from a processing-lab table. Tougher than any rope.",
        "icon": "strap",
        "icon_file": "items/restraint_strap.png",
        "examine": [
            I("look", [
                M("Thick, leathery and warm, strong enough to hold many times my weight. On its own, there's nothing to anchor it with."),
            ]),
        ],
    },
    {
        "id": "carcass_hook",
        "name": "Carcass Hook",
        "description": "A barbed bio-metal hook from the morgue, for dragging bodies out of drawers.",
        "icon": "hook",
        "icon_file": "items/carcass_hook.png",
        "examine": [
            I("look", [
                M("Curved like a talon, with a backward barb and a thick eyelet. It would bite into any edge. Shame there's nothing tied to it."),
            ]),
        ],
    },
    {
        "id": "grappling_line",
        "name": "Grappling Line",
        "description": "A carcass hook knotted to a length of restraint strap. Crude, but it will hold.",
        "icon": "hook",
        "icon_file": "items/grappling_line.png",
        "examine": [
            I("look", [
                M("The strap cinched through the hook's eyelet with the best knot I know. Throw it, let the barb bite, and it'll take my weight."),
            ]),
        ],
    },
    {
        "id": "wedding_ring",
        "name": "Wedding Ring",
        "description": "A plain gold band from the dead man in the morgue.",
        "icon": "ring",
        "icon_file": "items/wedding_ring.png",
        "examine": [
            I("look", [
                M("Engraved inside, worn almost smooth: 'M & J. Always.' No use to me at all, and the most human thing on this ship."),
            ]),
        ],
    },
]

# ── combinations ────────────────────────────────────────────────────────────────────────────────────────────────────

COMBINATIONS = [
    {
        "items": ["restraint_strap", "carcass_hook"],
        "result": "grappling_line",
        "consumes": True,
        "message": "I thread the strap through the hook's eyelet, cinch it and haul with all my weight. It holds: a grappling line.",
    },
]

# ── events ────────────────────────────────────────────────────────────────────────────────────────────────────

EVENTS = [
    {
        "id": "pod_fluid_drains",
        "trigger": ALL({"type": "time_after", "seconds": 10}, INV("act1_stasis_hold"), {"type": "time_before", "seconds": 60}),
        "one_shot": True,
        "effects": [
            M("The last of the fluid drains from my pod, and I shiver. Around me, other pods glow. A few of their occupants are moving."),
        ],
    },
    {
        "id": "distant_curator_patrol",
        "trigger": ALL({"type": "time_after", "seconds": 45}, {"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "in_vents"}, {"type": "phase_is", "phase": "awakening"}),
        "one_shot": True,
        "effects": [
            M("Click. Click. Click. Far below, precise footsteps on grating. Somebody down there walks like they own the place."),
            SOUND("audio/curator_steps.mp3"),
        ],
    },
    {
        "id": "specimen_stirs",
        "trigger": ALL({"type": "time_after", "seconds": 120}, INV("act1_stasis_hold"), {"type": "time_before", "seconds": 360}, {"type": "flag_not", "flag": "curator_glimpsed"}, {"type": "flag_not", "flag": "alarm_hunters_out"}),
        "one_shot": True,
        "effects": [
            M("A nearby pod rattles. The thing inside opens its eyes, unfocused, and closes them. Not all the specimens are dead."),
            {"type": "visual_cue", "cue": "shake"},
        ],
    },
    {
        "id": "ship_pulse",
        "trigger": ALL({"type": "time_after", "seconds": 240}, {"type": "flag_not", "flag": "in_vents"}, {"type": "phase_is", "phase": "awakening"}, {"type": "flag_not", "flag": "alarm_hunters_out"}, {"type": "flag_not", "flag": "curator_seen_in_hold"}),
        "one_shot": True,
        "effects": [
            M("The veins in the walls brighten, then fade, like a heartbeat. I get the feeling the ship just noticed something."),
            {"type": "visual_cue", "cue": "flicker"},
        ],
    },
    {
        "id": "curator_glimpse",
        "one_shot": True,
        "trigger": ALL(INV("act1_security_hub"), {"type": "flag_not", "flag": "curator_glimpsed"}, NF("security_locks_overridden")),
        "effects": [
            DELAY(1.3, [
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_security_hub")],
                    "then": [{"type": "set_character", "facing": "down"}],
                },
            ]),
            DELAY(2.2, [
                SF("curator_glimpsed"),
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_security_hub")],
                    "then": [{"type": "set_character", "facing": "left"}],
                },
            ]),
            DELAY(2.9, [
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_security_hub")],
                    "then": [{"type": "camera_zoom", "focus": [454, 238], "zoom": 1.6, "seconds": 1.6}],
                },
            ]),
            DELAY(4.6, [
                {
                    "type": "play_cutscene",
                    "cutscene": "curator_glimpse",
                    "then": [
                        SF("curator_named"),
                        SOUND("audio/alarm_hunt.mp3"),
                        M("And now something's skittering around out there. Looking for me. Fantastic.", voice="audio/voice/glimpse_5.mp3"),
                    ],
                },
            ]),
        ],
    },
    {
        "id": "curator_in_hold",
        "one_shot": True,
        "trigger": ALL(INV("act1_stasis_hold"), F("curator_glimpsed"), {"type": "flag_not", "flag": "alarm_hunters_out"}, {"type": "flag_not", "flag": "curator_seen_in_hold"}),
        "effects": [
            SF("curator_seen_in_hold"),
            SHOW("stasis_curator"),
            DELAY(0.8, [
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_stasis_hold")],
                    "then": [
                        {"type": "camera_zoom", "focus": [742, 430], "zoom": 1.6, "seconds": 2.5},
                        SOUND("intro/audio/sting_dread.mp3"),
                    ],
                },
            ]),
            DELAY(2.6, [
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_stasis_hold")],
                    "then": [M("\"Nope. Nope. I was never here.\"")],
                },
            ]),
            DELAY(4.6, [
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_stasis_hold")],
                    "then": [{"type": "camera_zoom", "focus": [480, 360], "zoom": 1, "seconds": 1.6}],
                },
            ]),
            DELAY(8.2, [
                HIDE("stasis_curator"),
                {
                    "type": "conditional_effect",
                    "when": [INV("act1_stasis_hold")],
                    "then": [SOUND("audio/curator_steps.mp3")],
                },
            ]),
        ],
    },
    {
        "id": "alarm_vent_opens",
        "one_shot": True,
        "trigger": ALL(INV("act1_containment_corridor"), F("security_locks_overridden"), NF("alarm_hunters_out")),
        "effects": [
            SF("alarm_hunters_out"),
            HIDE("vent_cover"),
            SHOW("vent_cover_open"),
            SOUND("audio/noise_clang.mp3"),
            M("The alarm is everywhere. With a hiss and a clang, the floor grate lurches off its bolts and red light pours up from the shaft. Behind the side doors, something fast is clicking. Lots of somethings. The vent, now."),
            DELAY(5, [
                {
                    "type": "conditional_effect",
                    "when": [ANY(F("promised_freedom"), F("prisoner_fed")), {"type": "flag_not", "flag": "vent_route_known"}],
                    "then": [M("Small one. Before the dark. Come to my cage, and look down.", style="telepathic")],
                },
            ]),
        ],
    },
    {
        "id": "alarm_stasis_hold",
        "one_shot": False,
        "trigger": ALL(INV("act1_stasis_hold"), F("alarm_hunters_out")),
        "effects": [
            SHOW("alarm_hunter_stasis_hold"),
            SOUND("alarm"),
            M("A hunter drone drifts between the pods, lens sweeping. It finds me before the door has finished opening.", voice="audio/voice/drone_alarm.mp3"),
            DELAY(1.6, [
                DIE("Caught", "A hunter drone was waiting by your old pod, and it is delighted to see you. You are filed as 'recovered' before the door has finished opening.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3"),
            ]),
        ],
    },
    {
        "id": "alarm_processing_lab",
        "one_shot": False,
        "trigger": ALL(INV("act1_processing_lab"), F("alarm_hunters_out")),
        "effects": [
            SHOW("alarm_hunter_processing_lab"),
            SOUND("alarm"),
            M("Two lenses turn to the doorway at once. The lab is full of hunters, and they were waiting for this."),
            DELAY(1.6, [
                DIE("Caught", "The lab was full of hunters, waiting for exactly this. Back on the table you go, strapped in with your own strap.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3"),
            ]),
        ],
    },
    {
        "id": "alarm_security_hub",
        "one_shot": False,
        "trigger": ALL(INV("act1_security_hub"), F("alarm_hunters_out")),
        "effects": [
            SHOW("alarm_hunter_security_hub"),
            SOUND("alarm"),
            M("I go back for one last look. So does the hunter drone already hovering over the console."),
            DELAY(1.6, [
                DIE("Caught", "You went back for one last look, and so did the hunter drone. The big red button has made its last decision for you.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3"),
            ]),
        ],
    },
    {
        "id": "alarm_morgue",
        "one_shot": False,
        "trigger": ALL(INV("act1_morgue"), F("alarm_hunters_out")),
        "effects": [
            SHOW("alarm_hunter_morgue"),
            SOUND("alarm"),
            M("Something is bent over the open drawers, sorting. A hunter drone lifts from the slab and turns its lens on me."),
            DELAY(1.6, [
                DIE("Caught", "A hunter drone was sorting the morgue drawers. It sorted you.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3"),
            ]),
        ],
    },
    {
        "id": "alarm_specimen_archive",
        "one_shot": False,
        "trigger": ALL(INV("act1_specimen_archive"), F("alarm_hunters_out")),
        "effects": [
            SHOW("alarm_hunter_specimen_archive"),
            SOUND("alarm"),
            M("In the spinning hologram's light, a hunter drone drifts between the shelves. It's already seen me."),
            DELAY(1.6, [
                DIE("Caught", "In the hologram's light, a hunter drone saw you first. You are archived, cross-referenced and very, very still.\n\nAfter the alarm the hunters were waiting behind the side doors, and you could hear them there. Only the cages down the far end were quiet. The way on was the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3"),
            ]),
        ],
    },
    {
        "id": "breach_panel_red",
        "one_shot": True,
        "trigger": ANY(F("curator_glimpsed"), F("security_locks_overridden")),
        "effects": [HIDE("breach_panel_green")],
    },
    {
        "id": "breach_panel_override",
        "one_shot": True,
        "trigger": F("security_locks_overridden"),
        "effects": [HIDE("breach_panel_alarm"), SHOW("breach_panel_override")],
    },
]

# ── patrols ────────────────────────────────────────────────────────────────────────────────────────────────────

PATROLS = [
    {
        "id": "hunter_patrol",
        "name": "Hunter drone searching for the missing specimen",
        "when": [F("curator_glimpsed"), {"type": "flag_not", "flag": "alarm_hunters_out"}],
        "period": 45,
        "warn_seconds": 9,
        "warn_sound": "patrol",
        "enter_sound": "patrol",
        "notice_seconds": 0.5,
        "warn_message": "A low hum and the tick of jointed legs. Something is coming this way.",
        "sprite": {
            "file": "sprites/hunter_drone.png",
            "frame_width": 237,
            "frame_height": 600,
            "columns": 4,
            "rows": 1,
            "frame_rate": 4,
            "scale": 0.3,
        },
        "shadow": {"width": 64, "height": 13, "opacity": 0.55, "offset_y": 22, "color": "rgba(4,22,20,0.95)"},
        "stops": [
            {
                "views": ["act1_stasis_hold", "act1_cataloguer_closeup"],
                "enter": 0,
                "leave": 5,
                "path": [[470, 745], [400, 672], [300, 600], [255, 482]],
                "warn_message": "A hum and fast-ticking legs from the far side of the hold: a hunter drone searching for me, coming this way. Get out of its way, or back into your pod.",
                "safe_when": [{"type": "flag_is", "flag": "on_far_ledge"}],
                "nearby_message": "From the Stasis Hold, a hunter drone's hum and the tick of its legs along the walkway.",
                "warn_voice": "audio/voice/patrol_warn_stasis.mp3",
                "nearby_voice": "audio/voice/patrol_near_stasis.mp3",
            },
            {
                "views": ["act1_containment_corridor"],
                "enter": 5,
                "leave": 10,
                "path": [[560, 745], [640, 580], [610, 470], [585, 392]],
                "warn_message": "The hunter drone's legs, ticking up from the Stasis Hold. I need to be out of this corridor.",
                "nearby_message": "Out in the corridor, metal legs tick past the door: a hunter drone searching for me. Stay put until it's gone.",
            },
            {
                "views": ["act1_feeding_station"],
                "enter": 10,
                "leave": 15,
                "path": [[515, 745], [745, 700], [790, 440]],
                "warn_message": "The hunter drone is ticking along the corridor toward me. Out of its path.",
                "nearby_message": "Through the wall, a hunter drone ticks across the Feeding Station. Stay put.",
            },
            {
                "views": ["act1_specimen_archive"],
                "enter": 15,
                "leave": 20,
                "path": [[500, 745], [420, 650], [300, 612]],
                "fade_out": True,
                "warn_message": "The hunter drone is at the archive door. Nowhere to run in here. Behind those stone benches, now.",
                "nearby_message": "The drone's legs tick away into the Specimen Archive, and fade.",
            },
        ],
        "on_caught": [
            {
                "type": "conditional_effect",
                "when": [{"type": "flag_not", "flag": "drone_grace"}],
                "then": [
                    SF("drone_grace"),
                    SOUND("patrol"),
                    {"type": "visual_cue", "cue": "red_pulse"},
                    M("The lens snaps onto me... and it hums, uncertain, at the goo still on my clothes. It reads me as a leaking specimen and moves on. That won't work twice."),
                ],
                "else": [
                    DIE("Caught", "The drone's eye goes from amber to red. It hums the same three notes it hums for every runaway, and it is very proud of itself.\n\nYou can hear it coming. When the ticking starts, leave the room or hide (your old pod, the archive benches). The Security Hub's feeds show its rounds.", sound="audio/deaths/caught_drone.mp3"),
                ],
            },
        ],
        "nearby_sound": "patrol_far",
        "warn_cue": {"shake": 1.5, "color": [255, 30, 20]},
        "first_after": 20,
    },
    {
        "id": "alarm_corridor_drone",
        "name": "Hunter drone coming down the corridor after the alarm",
        "when": [F("alarm_hunters_out")],
        "first_after": 8,
        "period": 30,
        "warn_seconds": 6,
        "notice_seconds": 4,
        "warn_sound": "patrol",
        "enter_sound": "patrol",
        "nearby_sound": "patrol_far",
        "warn_message": "It's coming down the corridor. Vent. NOW.",
        "warn_cue": {"shake": 2.5, "color": [255, 30, 20]},
        "sprite": {
            "file": "sprites/hunter_drone.png",
            "frame_width": 237,
            "frame_height": 600,
            "columns": 4,
            "rows": 1,
            "frame_rate": 4,
            "scale": 0.3,
        },
        "shadow": {"width": 70, "height": 14, "opacity": 0.6, "offset_y": 22, "color": "rgba(28,2,0,0.95)"},
        "stops": [
            {
                "views": ["act1_containment_corridor"],
                "enter": 0,
                "leave": 7,
                "path": [[585, 392], [610, 470], [650, 560], [690, 700]],
                "nearby_message": "Out in the corridor, a hunter drone ticks past the door. The vent's out there too.",
            },
        ],
        "on_caught": [
            DIE("Caught", "The drone hums happily. Something tall files you under 'returned, slightly damp'.\n\nAfter the alarm a drone comes down the corridor every thirty seconds, and you hear it coming. The way out is the open vent in the corridor floor.", sound="audio/deaths/caught_drone.mp3"),
        ],
    },
]

# ── puzzle_widgets ────────────────────────────────────────────────────────────────────────────────────────────────────

PUZZLE_WIDGETS = [
    {
        "id": "lab_terminal_lock",
        "widget_type": "keypad",
        "presentation": "overlay",
        "config": {
            "title": "Terminal Access",
            "prompt": "Eight keys etched with alien characters. The display wants four of them.",
            "columns": 4,
            "keys": [
                {"value": "zigzag", "image": "ui/glyph_zigzag.png"},
                {"value": "spiral", "image": "ui/glyph_spiral.png"},
                {"value": "fern", "image": "ui/glyph_fern.png"},
                {"value": "eyehook", "image": "ui/glyph_eyehook.png"},
                {"value": "curl", "image": "ui/glyph_curl.png"},
                {"value": "trident", "image": "ui/glyph_trident.png"},
                {"value": "sprout", "image": "ui/glyph_sprout.png"},
                {"value": "twinbranch", "image": "ui/glyph_twinbranch.png"},
            ],
            "code_length": 4,
            "solution": ["fern", "curl", "sprout", "sprout"],
            "fail_text": [
                "The display flashes red. A dry, disapproving buzz.",
                "Red again. The terminal hums, unimpressed.",
                "Wrong. These are the same flowing characters I've seen on labels all over the ship. Somewhere, four of them are written down in order.",
                "Nothing. Guessing could take me all day. Somebody on this deck must have written the right four down.",
            ],
            "reference": {"image": "ui/code_reference.webp", "when": [F("lab_code_known")]},
        },
        "on_solve": [
            M("I press the four characters from the specimen displays, in order. The keys flush green and the screens unlock. Red pictures crawl past, two I know: the big red button in Security, and a hand pressing down. The override is armed. It wants a hand on that button in Security."),
            SOUND("discovery"),
            SF("terminal_unlocked"),
            {"type": "add_score", "points": 5, "id": "terminal_unlocked"},
            {"type": "set_animation", "object": "lab_terminal_keypad", "value": ""},
            {
                "type": "conditional_effect",
                "when": [F("hub_cover_open")],
                "then": [SHOW("hub_override_lit")],
                "else": [SHOW("hub_override_lit_closed")],
            },
        ],
        "on_fail": [],
        "max_attempts": 6,
        "on_max_fail": [
            M("The keypad flushes crimson and shrieks. A ceiling hatch snaps open and a hunter drone unfolds, gliding toward the terminal. I back away fast."),
            SOUND("alarm"),
            SF("hunter_in_lab"),
            SHOW("lab_hunter_drone"),
            VIEW("act1_processing_lab"),
        ],
    },
]
