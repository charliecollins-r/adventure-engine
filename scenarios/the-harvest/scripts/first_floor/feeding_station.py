"""Feeding Station: The Keth-Vari in its cell: the conversation, the paste, the promise, and after the override the scratched route.

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_feeding_station ────────────────────────────────────────────────────────────────────────────────
act1_feeding_station = {
    "id": "act1_feeding_station",
    "name": "Feeding Station",
    "objects": [
        "nutrient_dispenser",
        "feeding_troughs",
        "energy_barrier_enclosures",
        "caged_prisoner",
        "enclosure_monitors",
        "nav_act1_feeding_station_to_act1_morgue",
        "nav_act1_feeding_station_to_act1_containment_corridor",
        "nav_act1_feeding_station_to_act1_specimen_archive",
        "prisoner_cage_scratches",
    ],
    "background_key": "act1_feeding_station",
    "background_file": "backgrounds/act1_feeding_station.webp",
    "room_animation": "flicker",
    "hints": [
        {
            "text": "The feeding station joins the morgue, the specimen archive and the corridor. Explore left and right.",
            "when": [],
        },
        {
            "text": "The nutrient dispenser still works. The paste isn't appetizing, but it might have other uses.",
            "when": [NHAS("nutrient_paste_tube")],
        },
        {
            "text": "The morgue is through the left passage, and the specimen archive is to the right. Both may hold items you need.",
            "when": [HAS("nutrient_paste_tube"), NF("morgue_visited")],
        },
        {
            "text": "Search the morgue and the archive thoroughly. Your way off this deck is the airlock bay, beyond the ventilation shaft.",
            "when": [HAS("nutrient_paste_tube"), F("morgue_visited"), NF("airlock_visited")],
        },
        {
            "text": "The caged creature seems to want something from you. Talk to it again: it may have more to say now.",
            "when": [
                F("prisoner_spoken"),
                {"type": "flag_not", "flag": "promised_freedom"},
                {"type": "flag_not", "flag": "prisoner_freed"},
            ],
        },
        {
            "text": "You promised to open its cage. Whatever controls the locks on this deck might do it.",
            "when": [F("promised_freedom"), {"type": "flag_not", "flag": "prisoner_freed"}],
        },
        {
            "text": "The cage is open. Look at the floor of it: the creature left something for you.",
            "when": [
                F("prisoner_freed"),
                {"type": "flag_not", "flag": "vent_route_known"},
                ANY(F("promised_freedom"), F("prisoner_fed")),
            ],
        },
        {
            "text": "The drone is coming! Step out to the morgue or the archive until it has passed.",
            "when": [{"type": "patrol_near", "patrol": "hunter_patrol"}],
        },
    ],
    "character": {"x": 161, "y": 637, "facing": "right", "sprite_set": "idle", "object_id": "goblin_self"},
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.18,
                "y": 0.4,
                "radius": 0.2,
                "color": [140, 60, 200],
                "pulse_speed": 0.6,
                "pulse_amount": 0.35,
                "alpha": 0.3,
                "phase": 0,
            },
            {
                "x": 0.15,
                "y": 0.55,
                "radius": 0.15,
                "color": [160, 70, 220],
                "pulse_speed": 0.5,
                "pulse_amount": 0.3,
                "alpha": 0.22,
                "phase": 1.2,
            },
            {
                "x": 0.6,
                "y": 0.35,
                "radius": 0.2,
                "color": [60, 200, 140],
                "pulse_speed": 0.4,
                "pulse_amount": 0.25,
                "alpha": 0.22,
                "phase": 0.5,
            },
            {
                "x": 0.85,
                "y": 0.4,
                "radius": 0.2,
                "color": [50, 180, 120],
                "pulse_speed": 0.55,
                "pulse_amount": 0.3,
                "alpha": 0.18,
                "phase": 2,
            },
        ],
        "flicker": True,
    },
    "walk_area": {
        "floor": [
            [134, 720],
            [703, 720],
            [703, 666],
            [675, 666],
            [675, 647],
            [453, 647],
            [453, 584],
            [279, 584],
            [279, 474],
            [134, 486],
        ],
    },
    "lighting_variants": [
        {
            "when": [F("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.18,
                        "y": 0.4,
                        "radius": 0.2,
                        "color": [140, 60, 200],
                        "pulse_speed": 0.6,
                        "pulse_amount": 0.35,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.15,
                        "y": 0.55,
                        "radius": 0.15,
                        "color": [160, 70, 220],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
                        "phase": 1.2,
                    },
                    {
                        "x": 0.6,
                        "y": 0.35,
                        "radius": 0.2,
                        "color": [60, 200, 140],
                        "pulse_speed": 0.4,
                        "pulse_amount": 0.25,
                        "alpha": 0.22,
                        "phase": 0.5,
                    },
                    {
                        "x": 0.85,
                        "y": 0.4,
                        "radius": 0.2,
                        "color": [50, 180, 120],
                        "pulse_speed": 0.55,
                        "pulse_amount": 0.3,
                        "alpha": 0.18,
                        "phase": 2,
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
                        "x": 0.18,
                        "y": 0.4,
                        "radius": 0.2,
                        "color": [140, 60, 200],
                        "pulse_speed": 0.6,
                        "pulse_amount": 0.35,
                        "alpha": 0.3,
                        "phase": 0,
                    },
                    {
                        "x": 0.15,
                        "y": 0.55,
                        "radius": 0.15,
                        "color": [160, 70, 220],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.3,
                        "alpha": 0.22,
                        "phase": 1.2,
                    },
                    {
                        "x": 0.6,
                        "y": 0.35,
                        "radius": 0.2,
                        "color": [60, 200, 140],
                        "pulse_speed": 0.4,
                        "pulse_amount": 0.25,
                        "alpha": 0.22,
                        "phase": 0.5,
                    },
                    {
                        "x": 0.85,
                        "y": 0.4,
                        "radius": 0.2,
                        "color": [50, 180, 120],
                        "pulse_speed": 0.55,
                        "pulse_amount": 0.3,
                        "alpha": 0.18,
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
                "flicker": True,
            },
        },
    ],
    "ambient_audio": "audio/ambient_feeding.mp3",
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

nutrient_dispenser = {
    "id": "nutrient_dispenser",
    "name": "Nutrient Dispenser",
    "description": "A dispenser that drips grey nutrient paste into the troughs on a timer.",
    "position": {"x": 544, "y": 429},
    "size": {"width": 52, "height": 120},
    "visual": {"color": "#4a4a3a", "label": "Dispenser", "animation": "glimmer"},
    "sprite": {
        "file": "sprites/nutrient_dispenser.png",
        "frame_width": 444,
        "frame_height": 744,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.12,
    },
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("An arm squirts grey slurry into the troughs on a timer. It smells like wet cardboard and pennies. Sustenance, barely."),
        ]),
        I("hand", [
            M("I fill a tube with grey paste. Wet cardboard and pennies. On a ship this hungry, food is currency."),
            ADD("nutrient_paste_tube"),
            SF("nutrient_paste_taken"),
        ], when=[NHAS("nutrient_paste_tube")]),
        I("move", [M("I push the dispenser. It squelches. I stop pushing the dispenser.")]),
        I("talk", [M("Pale green fluid still cycles through the tubes. Something here is still being fed.")]),
        I("use_item", [M("I hold the jar under the spout. Nothing comes out. Probably for the best.")], item="empty_sample_jar"),
    ],
    "hiding_spot": False,
}

feeding_troughs = {
    "id": "feeding_troughs",
    "name": "Feeding Troughs",
    "description": "Long troughs of grey nutrient paste for living specimens.",
    "position": {"x": 483, "y": 451},
    "size": {"width": 190, "height": 194},
    "visual": {"color": "#3a3a2a", "label": "Troughs"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [M("Half-eaten paste, topped up automatically. Fresh scoop marks: something fed here recently.")]),
        I("hand", [M("Thick, lukewarm, faintly coppery. I wipe my finger on my suit.")]),
        I("move", [M("They're dips in the floor. I can't move a dip. I'd look silly trying.")]),
        I("talk", [
            M("\"What did they feed in here?\" Something bigger than me, and the scrape marks say it didn't come willingly."),
        ]),
        I("use_item", [M("Scoop up a sample of the trough? I'm not that hungry. Yet.")], item="empty_sample_jar"),
    ],
    "hiding_spot": False,
}

energy_barrier_enclosures = {
    "id": "energy_barrier_enclosures",
    "name": "Specimen Enclosures",
    "description": "Small enclosures behind shimmering energy barriers, holding living specimens.",
    "position": {"x": 210, "y": 208},
    "size": {"width": 243, "height": 203},
    "visual": {"color": "#2a3a4a", "label": "Enclosures"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("The barriers are down and the middle enclosure stands empty. The override opened these too, and the Keth-Vari didn't wait around."),
        ], when=[F("prisoner_freed")]),
        I("look", [
            M("Behind flickering barriers pace a dog-like thing with too many legs and something mostly tentacles. They watch me like another prisoner, which I am."),
        ]),
        I("talk", [
            M("I make a sound at the nearest creature. It answers with a low, mournful one. No shared language, but a shared situation."),
        ]),
        I("hand", [M("Inches away, the hair on my arm stands up. Invisible barrier, very real static. I'll pass.")]),
        I("move", [M("The emitters are buried in ceiling and floor. I'd have to move the room first.")]),
        I("use_item", [M("The shard sparks off the static and nearly takes my eyebrows with it.")], item="pod_glass_shard"),
    ],
    "hiding_spot": False,
}

caged_prisoner = {
    "id": "caged_prisoner",
    "name": "Caged Creature",
    "description": "A creature pacing behind the middle energy barrier, watching me with clever, sad eyes.",
    "position": {"x": 242, "y": 448},
    "size": {"width": 75, "height": 69},
    "visual": {"color": "#3a2a4a", "label": "Prisoner"},
    "initial_state": "pacing",
    "initially_visible": True,
    "sprite": {
        "file": "sprites/caged_prisoner.png",
        "frame_width": 248,
        "frame_height": 173,
        "columns": 4,
        "rows": 1,
        "frame_rate": 3,
        "scale": 0.275,
    },
    "interactions": [
        I("look", [
            M("A lean, grey-blue, four-armed creature, a head and a half taller than me, paces behind the middle barrier, dark eyes tracking me. Its monitor shows a little mouth and an open hand. Someone here thinks it talks. Maybe we can."),
        ], when=[NF("prisoner_spoken"), {"type": "flag_not", "flag": "prisoner_freed"}]),
        I("look", [M("The Keth-Vari watches me, four arms folded. Two prisoners, both a long way from home.")], when=[F("prisoner_spoken"), {"type": "flag_not", "flag": "prisoner_freed"}]),
        I("hand", [
            M("Static crackles as I reach out."),
            M("No. The light bites. I have counted its teeth.", style="telepathic", voice="audio/voice/keth_light.mp3"),
        ]),
        I("talk", [
            M("\"Hello? Can you... understand me?\""),
            M("Not with ears, small one. Here.", style="telepathic", voice="audio/voice/keth_ears.mp3"),
            M("Its voice isn't in the room. It's in my head, soft, like several people talking at once."),
            M("Keth-Vari. That is what I am. You are the new one. The wet one.", style="telepathic", voice="audio/voice/keth_name.mp3"),
            DLG("It waits, humming at the back of my skull. What do I say?", [
                CH("\"We're both prisoners here, aren't we?\"", [
                    M("Both caught. Both counted. But your cage has no door, small one. Run. Do what I cannot.", style="telepathic", voice="audio/voice/keth_run.mp3"),
                    SF("prisoner_spoken"),
                    {"type": "add_score", "points": 2, "id": "prisoner_spoken"},
                    SOUND("discovery"),
                    SF("prisoner_bond", "empathy"),
                ]),
                CH("\"Do you know a way out of here?\"", [
                    M("Right where the walls are scratched. Forward. Down. Where the ship breathes out into the dark, a door opens onto the stars. I know the way. I cannot walk it.", style="telepathic"),
                    SF("prisoner_spoken"),
                    {"type": "add_score", "points": 2, "id": "prisoner_spoken"},
                    SOUND("discovery"),
                    SF("prisoner_bond", "pragmatic"),
                    SF("airlock_hinted"),
                ]),
                CH("\"What are they? The ones who put us here?\"", [
                    M("The Choir. They are not on the ship. They are the ship. Every wall listens. Every vein sings.", style="telepathic", voice="audio/voice/keth_choir.mp3"),
                    SF("prisoner_spoken"),
                    {"type": "add_score", "points": 2, "id": "prisoner_spoken"},
                    SOUND("discovery"),
                    SF("prisoner_bond", "knowledge"),
                    SF("choir_nature_known"),
                ]),
                CH("[Say nothing. Just nod]", [
                    M("I just nod."),
                    M("Quiet. Good. The quiet ones last longest here. Remember me.", style="telepathic", voice="audio/voice/keth_quiet.mp3"),
                    SF("prisoner_spoken"),
                    {"type": "add_score", "points": 2, "id": "prisoner_spoken"},
                    SOUND("discovery"),
                    SF("prisoner_bond", "silent"),
                ]),
            ]),
        ], when=[NF("prisoner_spoken")]),
        I("talk", [
            DLG("The Keth-Vari comes to the barrier, four hands resting against the static.", [
                {
                    "label": "\"Do you know a way out of here?\"",
                    "when": [{"type": "flag_not", "flag": "airlock_hinted"}],
                    "then": [
                        M("Right where the walls are scratched. Forward. Down. Where the ship breathes out into the dark, a door opens onto the stars. I know the way. I cannot walk it.", style="telepathic"),
                        SF("airlock_hinted"),
                    ],
                },
                {
                    "label": "\"What are they? The ones who put us here?\"",
                    "when": [{"type": "flag_not", "flag": "choir_nature_known"}],
                    "then": [
                        M("The Choir. They are not on the ship. They are the ship. Every wall listens. Every vein sings.", style="telepathic", voice="audio/voice/keth_choir.mp3"),
                        SF("choir_nature_known"),
                    ],
                },
                {
                    "label": "\"Do you know the ducts? Is there a safe way through?\"",
                    "when": [
                        ANY(F("prisoner_bond", "empathy"), F("prisoner_bond", "pragmatic"), F("prisoner_bond", "knowledge")),
                    ],
                    "then": [
                        M("The walls breathe hot. Where a mouth is scorched black, do not crawl in: that breath cooks. I know the way through. Open my cage, and I will show you.", style="telepathic", voice="audio/voice/keth_purge.mp3"),
                        SF("purge_warned"),
                    ],
                },
                {
                    "label": "\"I'll find a way to open your cage. I promise.\"",
                    "when": [{"type": "flag_not", "flag": "promised_freedom"}],
                    "then": [
                        M("Many have said this. I will believe you. Do not make me sorry, small one.", style="telepathic", voice="audio/voice/keth_promise.mp3"),
                        SF("promised_freedom"),
                        {"type": "add_score", "points": 2, "id": "promised_freedom"},
                        SF("prisoner_bond", "empathy"),
                    ],
                },
                {
                    "label": "[Offer it the nutrient paste]",
                    "when": [HAS("nutrient_paste_tube"), {"type": "flag_not", "flag": "prisoner_fed"}],
                    "then": [
                        M("I push the paste through the gap at the barrier's base. It sniffs, then wolfs it down."),
                        M("Warm. Thank you. You have a friend in this place now.", style="telepathic", voice="audio/voice/keth_fed.mp3"),
                        SF("prisoner_fed"),
                        {"type": "add_score", "points": 3, "id": "prisoner_fed"},
                        REM("nutrient_paste_tube"),
                    ],
                },
                CH("\"I have to go.\"", [M("Go. I will be here. I am always here.", style="telepathic", voice="audio/voice/keth_go.mp3")]),
            ]),
        ], when=[F("prisoner_spoken"), {"type": "flag_not", "flag": "prisoner_freed"}]),
        I("use_item", [
            M("I push the paste through the gap at the barrier's base. It sniffs, then wolfs it down."),
            M("Warm. Thank you. You have a friend in this place now.", style="telepathic", voice="audio/voice/keth_fed.mp3"),
            SF("prisoner_fed"),
            {"type": "add_score", "points": 3, "id": "prisoner_fed"},
            REM("nutrient_paste_tube"),
        ], when=[HAS("nutrient_paste_tube"), {"type": "flag_not", "flag": "prisoner_fed"}], item="nutrient_paste_tube"),
        I("use_item", [M("The shard sparks off the static and nearly takes my eyebrows with it.")], item="pod_glass_shard"),
        I("use_item", [
            M("I poke the scalpel at the barrier. It spits sparks up my arm. The Keth-Vari watches me with something like pity."),
        ], item="surgical_probe"),
    ],
}

enclosure_monitors = {
    "id": "enclosure_monitors",
    "name": "Enclosure Monitors",
    "description": "Small screens above each enclosure showing specimen data.",
    "position": {"x": 119, "y": 207},
    "size": {"width": 86, "height": 329},
    "visual": {"color": "#1a2a3a", "label": "Monitors"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Alien script, but tally marks are tally marks: some of these creatures have been here for decades. The middle cage's screen has three times as many notes as the rest."),
        ]),
        I("hand", [
            M("Little pictures flick past: a heart, a scale, a bared tooth. Beside the middle cage, a mouth and an open hand. It talks, and it's tame. Or it fooled them."),
        ]),
    ],
}

nav_act1_feeding_station_to_act1_morgue = {
    "id": "nav_act1_feeding_station_to_act1_morgue",
    "name": "Left Passage",
    "description": "A dark passage on the left side of the feeding station, leading deeper into the ship.",
    "position": {"x": 0, "y": 60},
    "size": {"width": 120, "height": 580},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Morgue"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("move", [
            M("Cold air, and in it a busy clicking, like someone sorting cutlery. Something's in the morgue. Not that way."),
            SF("door_warned_morgue"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), {"type": "flag_not", "flag": "door_warned_morgue"}]),
        {"verb": "look", "response": "A passage at the far end. A faint chemical smell drifts out.", "then": []},
        I("move", [
            VIEW("act1_morgue", at={"x": 743, "y": 720, "facing": "down"}),
            SF("morgue_visited"),
            M("I duck through the low passage. Colder air, stronger chemicals."),
        ]),
        I("hand", [M("The membrane door peels apart reluctantly, like wet tissue.")]),
        I("talk", [M("Cold, sterile air rolls out of the doorway. Chemicals, and something older under them.")]),
    ],
}

nav_act1_feeding_station_to_act1_containment_corridor = {
    "id": "nav_act1_feeding_station_to_act1_containment_corridor",
    "name": "Corridor Entrance",
    "description": "A passage leading back to the containment corridor.",
    "position": {"x": 280, "y": 652},
    "size": {"width": 473, "height": 68},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Corridor"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        {
            "verb": "look",
            "response": "A dark passage on the far left leads back to the containment corridor. Its orange light bleeds through.",
            "then": [],
        },
        I("move", [
            {
                "type": "conditional_effect",
                "when": [F("corridor_visited"), NF("cat_petted")],
                "then": [SHOW("black_cat"), SF("cat_seen")],
            },
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 583, "y": 417, "facing": "down"}),
            M("I head back toward the containment corridor."),
        ]),
        I("hand", [M("I duck under an arch of fused bone and chitin, back toward the main corridor.")]),
        I("talk", [M("The corridor echoes back, wet and hollow. I've had cosier conversations.")]),
    ],
}

nav_act1_feeding_station_to_act1_specimen_archive = {
    "id": "nav_act1_feeding_station_to_act1_specimen_archive",
    "name": "Right Passage",
    "description": "A sealed doorway on the right wall of the feeding station, leading to the Specimen Archive.",
    "position": {"x": 743, "y": 237},
    "size": {"width": 89, "height": 200},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Archive"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("move", [
            M("The crystal hum in there has a new note in it: legs, tapping on stone. Not that way."),
            SF("door_warned_archive"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), {"type": "flag_not", "flag": "door_warned_archive"}]),
        {
            "verb": "look",
            "response": "A heavy door on the right wall. Through its viewport: rows of specimen containers and data crystals.",
            "then": [],
        },
        I("move", [
            VIEW("act1_specimen_archive", at={"x": 434, "y": 603, "facing": "left"}),
            M("I push through into cold, dry air and a soft crystal hum."),
        ]),
        I("hand", [M("The door slides smoothly, the only well-maintained thing I've seen aboard.")]),
        I("talk", [M("Faint crystal harmonics drift through the door, just at the edge of hearing.")]),
    ],
}

prisoner_cage_scratches = {
    "id": "prisoner_cage_scratches",
    "name": "Scratches in the Empty Cage",
    "description": "Fresh scratches on the floor of the open cage.",
    "position": {"x": 330, "y": 480},
    "size": {"width": 110, "height": 60},
    "visual": {"color": "rgba(200, 180, 120, 0.15)", "label": "Scratches", "animation": "glimmer"},
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [
        I("look", [
            M("Frantic gouges round and round the cage floor, four hands' worth. Whatever it scratched, it meant nothing to anyone but itself."),
        ], when=[ALL({"type": "flag_not", "flag": "promised_freedom"}, {"type": "flag_not", "flag": "prisoner_fed"})]),
        {
            "verb": "hand",
            "when": [ALL({"type": "flag_not", "flag": "promised_freedom"}, {"type": "flag_not", "flag": "prisoner_fed"})],
            "response": "Just marks. Whatever this was, it wasn't for me.",
            "then": [],
        },
        I("look", [
            M("Fresh gouges in the cage floor: a long winding line through a grid of little squares, three squares crossed out hard. The ducts. The Keth-Vari kept its promise."),
        ], when=[ANY(F("promised_freedom"), F("prisoner_fed")), {"type": "flag_not", "flag": "vent_route_known"}]),
        {
            "verb": "look",
            "when": [ANY(F("promised_freedom"), F("prisoner_fed")), F("vent_route_known")],
            "response": "The scratched route. It's copied onto my map now.",
            "then": [],
        },
        I("hand", [
            M("I copy every turn onto my map, and cross out the three squares it crossed out. Now I know the way through the ducts."),
            SF("vent_route_known"),
            {"type": "add_score", "points": 3, "id": "vent_route_known"},
            {"type": "set_animation", "object": "prisoner_cage_scratches", "value": ""},
            SOUND("discovery"),
        ], when=[ANY(F("promised_freedom"), F("prisoner_fed")), {"type": "flag_not", "flag": "vent_route_known"}]),
        {
            "verb": "hand",
            "when": [ANY(F("promised_freedom"), F("prisoner_fed")), F("vent_route_known")],
            "response": "I've already copied the route.",
            "then": [],
        },
        {
            "verb": "talk",
            "when": [],
            "response": "\"Thank you,\" I tell the empty cage. Somewhere above, something four-armed is moving fast.",
            "then": [],
        },
    ],
}

VIEWS = [act1_feeding_station]
OBJECTS = [
    nutrient_dispenser,
    feeding_troughs,
    energy_barrier_enclosures,
    caged_prisoner,
    enclosure_monitors,
    nav_act1_feeding_station_to_act1_morgue,
    nav_act1_feeding_station_to_act1_containment_corridor,
    nav_act1_feeding_station_to_act1_specimen_archive,
    prisoner_cage_scratches,
]
