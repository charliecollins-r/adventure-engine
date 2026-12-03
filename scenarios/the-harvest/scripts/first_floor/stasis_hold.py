"""Stasis Hold: Where he wakes: the broken pod, the tag, the gap, the grappling line and the cataloguer across it (and its close-up, where the code is read and scratched onto the tag). The Curator stands on the far ledge once, after the sighting.

Part of The Harvest's first floor, declared here and written into scenario.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never scenario.json's copy: the next build puts this back.
Helpers are tools/advkit's (M = message, I = interaction, F/NF = flag is/isn't, HAS = has item, SF = set flag...).
Interactions are first-match: the specific ones come first. Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_stasis_hold ────────────────────────────────────────────────────────────────────────────────────
act1_stasis_hold = {
    "id": "act1_stasis_hold",
    "name": "Stasis Hold",
    "objects": [
        "broken_pod",
        "pod_drainage_channel",
        "occupied_pods",
        "platform_gap",
        "gap_grappling_line",
        "gap_line_bounce_back",
        "gap_line_bounce",
        "cataloguer_robot",
        "specimen_tag_hook",
        "walkway_railing",
        "nav_act1_stasis_hold_to_act1_containment_corridor",
        "alarm_hunter_stasis_hold",
        "stasis_curator",
    ],
    "background_key": "act1_stasis_hold",
    "background_file": "backgrounds/act1_stasis_hold.webp",
    "room_animation": "breathe",
    "character": {"x": 159, "y": 687, "facing": "right", "sprite_set": "idle", "object_id": "goblin_self"},
    "hints": [   # last match wins: the optional fluid errand sits first, so the way across the gap wins once it applies
        {
            "text": "Your pod is shattered. Search the wreckage: the broken glass and pooling fluid might be useful.",
            "when": [NHAS("pod_glass_shard")],
        },
        {
            "text": "The amber fluid in the drainage channel could be useful, but you need a container. Try the other rooms: sample jars, perhaps.",
            "when": [HAS("pod_glass_shard"), NHAS("empty_sample_jar"), {"type": "flag_not", "flag": "stasis_fluid_collected"}],
        },
        {
            "text": "You have a sample jar. Use it on the drainage channel to collect some amber stasis fluid.",
            "when": [HAS("empty_sample_jar"), {"type": "flag_not", "flag": "stasis_fluid_collected"}],
        },
        {
            "text": "The cataloguer is across a torn gap; jumping it would be suicide. The far railing looks solid: a hook on a long, strong line might catch it.",
            "when": [HAS("pod_glass_shard"), NF("gap_crossed")],
            "nudge": "Jumping is out. But that railing over there looks like it could take a lot of weight. What could reach it from here?",
        },
        {
            "text": "There's a specimen tag hanging by your pod, with your identification on it. Take it.",
            "when": [NHAS("specimen_tag")],
        },
        {
            "text": "You have part of a way across: a line won't catch and a hook won't hold. Combine them: select one item in your inventory, then click the other.",
            "when": [NF("gap_crossed"), NHAS("grappling_line"), ANY(HAS("restraint_strap"), HAS("carcass_hook"))],
        },
        {
            "text": "Your grappling line is ready. Select it in your inventory and use it on the gap.",
            "when": [NF("gap_crossed"), HAS("grappling_line")],
        },
        {
            "text": "You're across. Get a closer LOOK at the cataloguer robot and its specimen jars.",
            "when": [F("gap_crossed"), NF("lab_code_known"), F("on_far_ledge")],
        },
        {
            "when": [F("gap_crossed"), NF("on_far_ledge"), NF("lab_code_known")],
            "text": "Your line is rigged across the pit. Hand on the line climbs you over to the cataloguer.",
        },
        {
            "text": "You've gathered what you can here, and you have the cataloguer's code. The archway leads deeper into the ship.",
            "when": [HAS("pod_glass_shard"), HAS("specimen_tag"), F("lab_code_known")],
        },
        {
            "text": "The drone is coming! Climb back into your pod (Hand on it) or get out through the archway, now.",
            "when": [{"type": "patrol_near", "patrol": "hunter_patrol"}],
        },
    ],
    "ambient_lighting": {
        "lights": [
            {
                "x": 0.72,
                "y": 0.42,
                "radius": 0.45,
                "color": [40, 200, 120],
                "pulse_speed": 0.4,
                "pulse_amount": 0.35,
                "alpha": 0.45,
                "phase": 0,
            },
            {
                "x": 0.68,
                "y": 0.2,
                "radius": 0.25,
                "color": [60, 220, 140],
                "pulse_speed": 0.55,
                "pulse_amount": 0.3,
                "alpha": 0.3,
                "phase": 1.2,
            },
            {
                "x": 0.75,
                "y": 0.65,
                "radius": 0.2,
                "color": [50, 180, 100],
                "pulse_speed": 0.5,
                "pulse_amount": 0.25,
                "alpha": 0.25,
                "phase": 2.4,
            },
            {
                "x": 0.58,
                "y": 0.35,
                "radius": 0.18,
                "color": [30, 160, 90],
                "pulse_speed": 0.65,
                "pulse_amount": 0.4,
                "alpha": 0.22,
                "phase": 0.8,
            },
            {
                "x": 0.12,
                "y": 0.35,
                "radius": 0.2,
                "color": [200, 150, 50],
                "pulse_speed": 0.25,
                "pulse_amount": 0.15,
                "alpha": 0.18,
                "phase": 3,
            },
            {
                "x": 0.88,
                "y": 0.35,
                "radius": 0.18,
                "color": [180, 140, 40],
                "pulse_speed": 0.3,
                "pulse_amount": 0.12,
                "alpha": 0.15,
                "phase": 1.5,
            },
            {
                "x": 0.22,
                "y": 0.8,
                "radius": 0.15,
                "color": [200, 160, 60],
                "pulse_speed": 0.15,
                "pulse_amount": 0.1,
                "alpha": 0.15,
                "phase": 0.5,
            },
        ],
        "flicker": True,
    },
    "ambient_audio": "audio/ambient_stasis_hold.mp3",
    "walk_area": {
        "floor": [
            [133, 683],
            [141, 669],
            [201, 658],
            [247, 627],
            [223, 505],
            [222, 482],
            [231, 451],
            [239, 530],
            [282, 557],
            [320, 593],
            [350, 622],
            [364, 637],
            [395, 649],
            [461, 713],
            [557, 719],
            [475, 719],
            [161, 715],
        ],
        "depth_scale": {"far_y": 470, "far": 0.62, "near_y": 627, "near": 1},
    },
    "music": "audio/music_stasis.mp3",
    "walk_area_variants": [
        {
            "when": [F("on_far_ledge")],
            "walk_area": {
                "floor": [[728, 476], [760, 470], [790, 477], [788, 494], [752, 498], [729, 492]],
                "depth_scale": {"far_y": 470, "far": 0.62, "near_y": 627, "near": 1},
            },
        },
    ],
    "lighting_variants": [
        {
            "when": [F("curator_glimpsed"), NF("security_locks_overridden")],
            "lighting": {
                "lights": [
                    {
                        "x": 0.72,
                        "y": 0.42,
                        "radius": 0.45,
                        "color": [40, 200, 120],
                        "pulse_speed": 0.4,
                        "pulse_amount": 0.35,
                        "alpha": 0.45,
                        "phase": 0,
                    },
                    {
                        "x": 0.68,
                        "y": 0.2,
                        "radius": 0.25,
                        "color": [60, 220, 140],
                        "pulse_speed": 0.55,
                        "pulse_amount": 0.3,
                        "alpha": 0.3,
                        "phase": 1.2,
                    },
                    {
                        "x": 0.75,
                        "y": 0.65,
                        "radius": 0.2,
                        "color": [50, 180, 100],
                        "pulse_speed": 0.5,
                        "pulse_amount": 0.25,
                        "alpha": 0.25,
                        "phase": 2.4,
                    },
                    {
                        "x": 0.58,
                        "y": 0.35,
                        "radius": 0.18,
                        "color": [30, 160, 90],
                        "pulse_speed": 0.65,
                        "pulse_amount": 0.4,
                        "alpha": 0.22,
                        "phase": 0.8,
                    },
                    {
                        "x": 0.12,
                        "y": 0.35,
                        "radius": 0.2,
                        "color": [200, 150, 50],
                        "pulse_speed": 0.25,
                        "pulse_amount": 0.15,
                        "alpha": 0.18,
                        "phase": 3,
                    },
                    {
                        "x": 0.88,
                        "y": 0.35,
                        "radius": 0.18,
                        "color": [180, 140, 40],
                        "pulse_speed": 0.3,
                        "pulse_amount": 0.12,
                        "alpha": 0.15,
                        "phase": 1.5,
                    },
                    {
                        "x": 0.22,
                        "y": 0.8,
                        "radius": 0.15,
                        "color": [200, 160, 60],
                        "pulse_speed": 0.15,
                        "pulse_amount": 0.1,
                        "alpha": 0.15,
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

# ── the view act1_cataloguer_closeup ─────────────────────────────────────────────────────────────────────────────
act1_cataloguer_closeup = {
    "id": "act1_cataloguer_closeup",
    "name": "Specimen Jars — Close-up",
    "objects": ["specimen_tank_left", "specimen_tank_center", "specimen_tank_right", "specimen_data_plates"],
    "background_key": "act1_cataloguer_closeup",
    "background_file": "closeups/cataloguer_specimens.webp",
    "back_label": "Stasis Hold",
    "hints": [
        {
            "text": "Study the three specimens: the tentacled shell, the giant spider and the red orchid. The screens below each tank carry alien text.",
            "when": [{"type": "flag_not", "flag": "lab_code_known"}],
        },
        {
            "text": "You've memorized the four characters on the specimen displays, in order. The ship's keypads use the same script.",
            "when": [F("lab_code_known")],
        },
    ],
    "ambient_audio": "audio/ambient_stasis_hold.mp3",
    "music": "audio/music_stasis.mp3",
    "enter_sound": None,
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────

broken_pod = {
    "id": "broken_pod",
    "name": "Your Broken Pod",
    "description": "The pod I woke in. Cracked glass, amber fluid pooling beneath.",
    "position": {"x": 110, "y": 470},
    "size": {"width": 100, "height": 150},
    "visual": {"color": "#2a4a3a", "label": "Pod", "animation": "glimmer"},
    "initial_state": "open",
    "initially_visible": True,
    "interactions": [
        I("hand", [
            M("I climb back into my pod, knees up, and go limp: just another specimen. Hold still.", voice="audio/voice/pod_hide_hand.mp3"),
            {"type": "start_hiding"},
        ], when=[{"type": "patrol_near", "patrol": "hunter_patrol"}]),
        I("look", [
            M("The pod hangs open and drained, my outline pressed into the residue, arms crossed like a pharaoh. A specimen tag dangles from the frame.", voice="audio/voice/your_pod_look.mp3"),
        ], when=[ST("broken_pod", "open")]),
        I("hand", [
            M("I snap a curved shard off the broken edge: some alien composite, light and razor-sharp. A crude tool, but a tool.", voice="audio/voice/pod_shard_hand.mp3"),
            ADD("pod_glass_shard"),
            SF("pod_glass_taken"),
            {"type": "set_animation", "object": "broken_pod", "value": ""},
        ], when=[ST("broken_pod", "open"), NHAS("pod_glass_shard")]),
        I("talk", [M("\"How long was I in there?\" The pod answers with a drip.", voice="audio/voice/pod_talk.mp3")]),
        I("move", [
            M("I give the pod a shove. It's fused to the wall, which is more than can be said for my nerves.", voice="audio/voice/pod_move.mp3"),
        ]),
        I("use_item", [M("Pour it back? It took me long enough to get out of the stuff.")], item="stasis_fluid_vial"),
    ],
    "hiding_spot": True,
}

pod_drainage_channel = {
    "id": "pod_drainage_channel",
    "name": "Drainage Channel",
    "description": "A channel beneath the pods where spilled stasis fluid collects.",
    "position": {"x": 216, "y": 647},
    "size": {"width": 159, "height": 73},
    "visual": {"color": "#1a2a1a", "label": "Drain", "animation": "glimmer"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A shallow floor channel draining slowly to the ship's recyclers. Amber stasis fluid pools here.", voice="audio/voice/drainage_look.mp3"),
        ]),
        I("hand", [
            M("The fluid is too thick to scoop and slips through my fingers. I need something to carry it in.", voice="audio/voice/drainage_hand.mp3"),
            {
                "type": "conditional_effect",
                "when": [F("lab_visited")],
                "then": [M("Those sample jars in the lab would do.", voice="audio/voice/drainage_hand_jars.mp3")],
            },
        ], when=[{"type": "flag_not", "flag": "stasis_fluid_collected"}]),
        I("hand", [
            M("The channel is mostly drained now. Just an amber film, nothing worth collecting.", voice="audio/voice/drainage_hand_dry.mp3"),
        ]),
        I("use_item", [
            M("I dip the jar into the amber fluid. It fills fast and seals itself with a soft click.", voice="audio/voice/drainage_jar_use.mp3"),
            REM("empty_sample_jar"),
            ADD("stasis_fluid_vial"),
            SF("stasis_fluid_collected"),
            {"type": "set_animation", "object": "pod_drainage_channel", "value": ""},
        ], when=[HAS("empty_sample_jar"), {"type": "flag_not", "flag": "stasis_fluid_collected"}], item="empty_sample_jar"),
        I("talk", [
            M("The fluid gurgles into the drain in a slow pulse, like breathing.", voice="audio/voice/drainage_talk.mp3"),
        ]),
        I("move", [
            M("It's a channel in the floor. I can't pick up a channel. I checked.", voice="audio/voice/drainage_move.mp3"),
        ]),
    ],
    "hiding_spot": False,
}

occupied_pods = {
    "id": "occupied_pods",
    "name": "Occupied Stasis Pods",
    "description": "Rows of intact pods rising into the shadows. A few still glow.",
    "position": {"x": 1, "y": 0},
    "size": {"width": 203, "height": 513},
    "visual": {"color": "#1a3a2a", "label": "Pods"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        {
            "verb": "look",
            "then": [
                M("Pods climb into the dark, specimens from dozens of worlds in amber. A few still pulse with life. All too high to reach.", voice="audio/voice/pods_look.mp3"),
            ],
            "noise": 0,
        },
        {
            "verb": "hand",
            "response": "I tap the nearest pod. The fluid swirls; the creature inside doesn't stir.",
            "then": [
                M("I reach up for the nearest pod. Too high and too slick. Probably for the best.", voice="audio/voice/pods_hand.mp3"),
            ],
        },
        I("talk", [
            M("\"Can you hear me?\" The creature inside doesn't stir. Maybe that's a mercy.", voice="audio/voice/pods_talk.mp3"),
        ]),
        I("use_item", [M("Break another pod? I'd be letting out who-knows-what, and it might not be grateful.")], item="pod_glass_shard"),
    ],
    "hiding_spot": False,
}

platform_gap = {
    "id": "platform_gap",
    "name": "Torn Railing",
    "description": "A stretch of railing is torn away over the drainage pit. The cataloguer's platform has a solid railing on the far side.",
    "position": {"x": 528, "y": 460},
    "size": {"width": 253, "height": 260},
    "visual": {"color": "rgba(80, 30, 30, 0.2)", "label": "Gap"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("hand", [
            M("I grip the torn railing and look across. Four metres, maybe five, and nothing below but amber dark. A run-up wouldn't hurt... the landing would."),
            SF("gap_eyed"),
        ], when=[{"type": "flag_not", "flag": "gap_crossed"}, {"type": "flag_not", "flag": "gap_eyed"}]),
        I("look", [
            M("Twisted railing over a gap, the pit dark below. Too wide to jump. The far side's railing is still bolted on solid. Lucky railing."),
        ], when=[NF("gap_crossed")]),
        I("look", [
            M("My grappling line spans the gap, hook bitten into the far railing. I can cross whenever I like.", voice="audio/voice/gap_look_rigged.mp3"),
        ], when=[F("gap_crossed")]),
        I("hand", [
            M("I back up, take a run at it and leap. For one glorious moment I'm flying.", voice="audio/voice/gap_jump.mp3"),
            {
                "type": "traverse",
                "path": [[500, 714], [535, 662], [575, 626], [615, 610], [660, 616]],
                "seconds": 0.8,
                "sprite_set": "walk",
            },
            DELAY(0.8, [
                M("Then I'm not.", voice="audio/voice/gap_jump_fall.mp3"),
                {
                    "type": "traverse",
                    "path": [[660, 474], [664, 520], [668, 620], [672, 800], [674, 980]],
                    "seconds": 1.4,
                    "sprite_set": "rope",
                },
                DELAY(1.5, [
                    SOUND("drop"),
                    DELAY(0.5, [
                        M("I tumble into the pit. The last thing I see is amber fluid closing over my face.", voice="audio/voice/gap_jump_death.mp3"),
                        {
                            "type": "game_over",
                            "title": "Look Before You Leap",
                            "reason": "The Choir thank you for returning yourself to the recycling system. Next time, bring something to hold on to.",
                            "result": "lose",
                            "sound": "audio/deaths/fall_gap.mp3",
                        },
                    ]),
                ]),
            ]),
        ], when=[NF("gap_crossed")]),
        I("hand", [
            M("Hand over hand above the pit. No easier the second time, but I know it holds.", voice="audio/voice/gap_cross_again.mp3"),
        ], when=[F("gap_crossed")]),
        I("use_item", [
            M("I swing the hook and let it fly. It clangs, slides, and bites the far railing. I lash my end to the stump here. It sags in the middle. It'll hold. Probably.", voice="audio/voice/gap_rig.mp3"),
            REM("grappling_line"),
            SF("gap_crossed"),
            {"type": "add_score", "points": 5, "id": "gap_crossed"},
            SHOW("gap_grappling_line"),
            SOUND("discovery"),
        ], when=[NF("gap_crossed")], item="grappling_line"),
        I("use_item", [
            M("I could tie one end here, but the far end needs something to catch on. Thrown loose, the strap would just flop into the pit.", voice="audio/voice/gap_use_strap.mp3"),
        ], when=[NF("gap_crossed")], item="restraint_strap"),
        I("use_item", [
            M("I could throw the hook across, but with nothing tied to it I'd just be throwing away a good hook.", voice="audio/voice/gap_use_hook.mp3"),
        ], when=[NF("gap_crossed")], item="carcass_hook"),
        I("use_item", [
            M("Sharp won't get me across. I need something that reaches the far railing and holds on.", voice="audio/voice/gap_use_shard.mp3"),
        ], item="pod_glass_shard"),
        I("use_item", [M("The surgical scalpel is a delicate instrument, not a grappling hook.")], item="surgical_probe"),
        {
            "verb": "move",
            "then": [
                M("The gap is too wide to walk across. I need a safe way to the other side.", voice="audio/voice/gap_move.mp3"),
            ],
        },
        {
            "verb": "talk",
            "then": [M("\"Any tips?\" I ask the pit. It has none, which is honest of it.", voice="audio/voice/gap_talk.mp3")],
        },
    ],
    "hiding_spot": False,
    "walk_to": {"x": 500, "y": 717, "facing": "right"},
}

gap_grappling_line = {
    "id": "gap_grappling_line",
    "name": "Your Grappling Line",
    "description": "My grappling line, hooked onto the far railing and spanning the gap.",
    "position": {"x": 664, "y": 592},
    "size": {"width": 256, "height": 171},
    "visual": {"color": "#6a5a3a", "label": "Line"},
    "sprite": {
        "file": "sprites/grappling_line_rigged.png",
        "frame_width": 512,
        "frame_height": 256,
        "columns": 1,
        "rows": 1,
        "frame_rate": 0,
        "scale": 0.5,
    },
    "initial_state": "default",
    "initially_visible": False,
    "interactions": [
        I("look", [
            M("My line, hooked on the far railing and lashed on this side. Hand over hand, I could climb across.", voice="audio/voice/line_look.mp3"),
        ]),
        I("hand", [
            M("Legs over the line, hand over hand above the pit. It creaks and dips. Don't look down. I look down. Then there's metal under my boots.", voice="audio/voice/line_climb_across.mp3"),
            HIDE("gap_grappling_line"),
            {"type": "play_animation", "object": "gap_line_bounce"},
            {
                "type": "traverse",
                "path": [
                    [500, 549],
                    [553, 556],
                    [565, 579],
                    [590, 576],
                    [616, 571],
                    [641, 565],
                    [667, 557],
                    [692, 547],
                    [718, 535],
                    [743, 522],
                    [761, 460],
                ],
                "seconds": 4.2,
                "sprite_set": "rope",
                "at": {"x": 742, "y": 486, "facing": "right"},
            },
            SF("on_far_ledge"),
            DELAY(4.2, [HIDE("gap_line_bounce"), SHOW("gap_grappling_line")]),
            {"type": "add_score", "points": 2, "id": "rope_crossed"},
            DELAY(4.6, [
                {
                    "type": "conditional_effect",
                    "when": [F("curator_seen_in_hold"), {"type": "flag_not", "flag": "ledge_warm_seen"}],
                    "then": [
                        M("It was standing right here. The railing's still warm where its hand was. I'm not thinking about that. I'm reading jars."),
                        SF("ledge_warm_seen"),
                    ],
                },
            ]),
        ], when=[NF("on_far_ledge")]),
        I("hand", [
            M("Back over the pit, hand over hand. No easier, but at least I know the line holds.", voice="audio/voice/line_climb_back.mp3"),
            HIDE("gap_grappling_line"),
            {"type": "play_animation", "object": "gap_line_bounce_back"},
            {
                "type": "traverse",
                "path": [
                    [761, 460],
                    [743, 522],
                    [718, 535],
                    [692, 547],
                    [667, 557],
                    [641, 565],
                    [616, 571],
                    [590, 576],
                    [565, 579],
                    [553, 556],
                    [500, 549],
                ],
                "seconds": 4.2,
                "sprite_set": "rope",
                "at": {"x": 500, "y": 717, "facing": "left"},
            },
            SF("on_far_ledge", "false"),
            DELAY(4.2, [HIDE("gap_line_bounce_back"), SHOW("gap_grappling_line")]),
        ], when=[F("on_far_ledge")]),
        I("talk", [
            M("\"Good hook,\" I tell it. It's the nicest thing anyone's said on this ship.", voice="audio/voice/line_talk.mp3"),
        ]),
    ],
    "walk_to": {"x": 500, "y": 717, "facing": "right"},
}

gap_line_bounce_back = {
    "id": "gap_line_bounce_back",
    "name": "Grappling Line",
    "description": "My grappling line, taking my weight.",
    "position": {"x": 664, "y": 592},
    "size": {"width": 256, "height": 171},
    "visual": {"color": "rgba(0,0,0,0)", "label": "Grappling line"},
    "sprite": {
        "file": "sprites/grappling_line_bounce_back.png",
        "frame_width": 512,
        "frame_height": 256,
        "columns": 16,
        "rows": 1,
        "frame_rate": 3.81,
        "scale": 0.5,
        "loop": False,
    },
    "initial_state": "default",
    "initially_visible": False,
    "walk_to": False,
    "interactions": [],
}

gap_line_bounce = {
    "id": "gap_line_bounce",
    "name": "Grappling Line",
    "description": "My grappling line, taking my weight.",
    "position": {"x": 664, "y": 592},
    "size": {"width": 256, "height": 171},
    "visual": {"color": "rgba(0,0,0,0)", "label": "Grappling line"},
    "sprite": {
        "file": "sprites/grappling_line_bounce.png",
        "frame_width": 512,
        "frame_height": 256,
        "columns": 16,
        "rows": 1,
        "frame_rate": 3.81,
        "scale": 0.5,
        "loop": False,
    },
    "initial_state": "default",
    "initially_visible": False,
    "walk_to": False,
    "interactions": [],
}

cataloguer_robot = {
    "id": "cataloguer_robot",
    "name": "Cataloguer Robot",
    "description": "A spider-legged machine among the pods, cataloguing specimens.",
    "position": {"x": 795, "y": 480},
    "size": {"width": 68, "height": 150},
    "visual": {"color": "#4a6a3a", "label": "Cataloguer", "animation": "glimmer"},
    "initial_state": "scanning",
    "initially_visible": True,
    "sprite": {
        "file": "sprites/cataloguer_robot.png",
        "frame_width": 339,
        "frame_height": 562,
        "columns": 4,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.2,
        "filter": "saturate(0.6) sepia(0.3) hue-rotate(25deg) brightness(0.88) contrast(1.05)",
    },
    "interactions": [
        I("look", [
            M("The cataloguer is across the pit, too far to read its displays. My line is rigged: I can climb across to it.", voice="audio/voice/robot_look_rigged.mp3"),
        ], when=[ALL(F("gap_crossed"), NF("on_far_ledge"))]),
        I("hand", [
            M("I can't reach it from this side. The line is rigged, though. I can climb across.", voice="audio/voice/robot_hand_rigged.mp3"),
        ], when=[ALL(F("gap_crossed"), NF("on_far_ledge"))]),
        I("look", [
            M("A spider-drone on the far wall, scanning specimens. Its jars' data plates show alien script beside numbers, but it's across the gap, too far to read.", voice="audio/voice/robot_look_far.mp3"),
        ], when=[{"type": "flag_not", "flag": "gap_crossed"}]),
        I("look", [
            M("Up close, the displays under the jars all show the same four alien characters, always in the same order. I learn their shapes by heart. A section code, probably.", voice="audio/voice/robot_look_first.mp3"),
            SOUND("discovery"),
            SF("lab_code_known"),
            {"type": "add_score", "points": 3, "id": "lab_code_known"},
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), {"type": "flag_not", "flag": "lab_code_known"})]),
        I("look", [
            M("I've already memorized the four characters on the specimen displays. No harm in looking again.", voice="audio/voice/robot_look_again.mp3"),
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), F("lab_code_known"))]),
        I("hand", [
            M("The cataloguer is across the gap. Out of reach until I find a way over.", voice="audio/voice/robot_hand_far.mp3"),
        ], when=[{"type": "flag_not", "flag": "gap_crossed"}]),
        I("hand", [
            M("Up close, the displays under the jars all show the same four alien characters, always in the same order. I learn their shapes by heart. A section code, probably.", voice="audio/voice/robot_look_first.mp3"),
            SOUND("discovery"),
            SF("lab_code_known"),
            {"type": "add_score", "points": 3, "id": "lab_code_known"},
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), {"type": "flag_not", "flag": "lab_code_known"})]),
        I("hand", [
            M("I've already memorized the four characters on the specimen displays. No harm in looking again.", voice="audio/voice/robot_look_again.mp3"),
            VIEW("act1_cataloguer_closeup"),
        ], when=[ALL(F("gap_crossed"), F("lab_code_known"))]),
        I("talk", [
            M("\"Excuse me?\" The cataloguer files my voice under background noise and carries on sorting.", voice="audio/voice/robot_talk.mp3"),
        ]),
        I("use_item", [M("I hold up my tag. The cataloguer's lens flicks over it, files me, and goes back to its jars. Rude.")], item="specimen_tag"),
    ],
    "hiding_spot": False,
    "shadow": {"offset_x": 0, "offset_y": 4, "opacity": 1, "width": 86, "height": 23},
}

specimen_tag_hook = {
    "id": "specimen_tag_hook",
    "name": "Specimen Tag",
    "description": "A small tag hanging from my pod's frame, etched with alien notation.",
    "position": {"x": 206, "y": 563},
    "size": {"width": 11, "height": 36},
    "sprite": {
        "file": "sprites/specimen_tag.png",
        "frame_width": 191,
        "frame_height": 514,
        "columns": 4,
        "rows": 1,
        "frame_rate": 1.5,
        "scale": 0.05,
        "hit_min": 44,
    },
    "visual": {"color": "#8a6a2a", "label": "Tag", "animation": "glimmer"},
    "initial_state": "attached",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("A bio-organic tag like a leaf of cartilage, etched with alien notation. A serial number for a collected specimen. Me.", voice="audio/voice/specimen_tag_look.mp3"),
        ]),
        I("hand", [
            M("I snap the tag free. On the back, seven alien marks in a ring, six already dark. I don't need a translator to read a countdown. I pocket it anyway.", voice="audio/voice/specimen_tag_hand.mp3"),
            ADD("specimen_tag"),
            HIDE("specimen_tag_hook"),
            SF("specimen_tag_taken"),
        ], when=[NHAS("specimen_tag")]),
        I("talk", [
            M("I try mouthing the alien numerals on the tag. Human throats weren't built for this.", voice="audio/voice/tag_talk.mp3"),
        ]),
        I("move", [
            M("The hook bends a little, then springs back. It's had a lot of practice holding on to things.", voice="audio/voice/tag_move.mp3"),
        ]),
    ],
    "hiding_spot": False,
    "walk_to": {"x": 222, "y": 668, "facing": "left"},
}

walkway_railing = {
    "id": "walkway_railing",
    "name": "Metal Walkway",
    "description": "A walkway between the pod racks. The metal is warm and slightly flexible.",
    "position": {"x": 364, "y": 4},
    "size": {"width": 185, "height": 475},
    "visual": {"color": "#3a3a3a", "label": "Walkway"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("The walkway feels like warm tree bark: grown, not forged. Drainage channels on both sides catch the fluid from damaged pods.", voice="audio/voice/walkway_look.mp3"),
        ]),
        I("hand", [
            M("The railing flexes under my grip like a thick branch. Sturdy, and a little too warm.", voice="audio/voice/railing_hand.mp3"),
        ]),
    ],
}

nav_act1_stasis_hold_to_act1_containment_corridor = {
    "id": "nav_act1_stasis_hold_to_act1_containment_corridor",
    "name": "Dark Archway",
    "description": "A passage leading to the Containment Corridor.",
    "position": {"x": 205, "y": 106},
    "size": {"width": 139, "height": 334},
    "visual": {"color": "rgba(70, 130, 180, 0.25)", "label": "Archway"},
    "initial_state": "default",
    "initially_visible": True,
    "hiding_spot": False,
    "interactions": [
        I("move", [
            M("The doorway is on the other side of the pit. I'll have to climb back across the line first.", voice="audio/voice/door_from_ledge.mp3"),
        ], when=[F("on_far_ledge")]),
        {
            "verb": "look",
            "then": [
                M("A dark archway between the pod racks, faint orange light flickering beyond.", voice="audio/voice/door_look.mp3"),
            ],
        },
        I("move", [
            {
                "type": "conditional_effect",
                "when": [F("corridor_visited"), NF("cat_petted")],
                "then": [SHOW("black_cat"), SF("cat_seen")],
            },
            SF("corridor_visited"),
            VIEW("act1_containment_corridor", at={"x": 467, "y": 594, "facing": "down"}),
            {
                "type": "conditional_effect",
                "when": [NF("choir_named")],
                "then": [
                    M("I slip into the corridor. The whole ship hums in low, overlapping chords, like a choir that never stops for breath. Whoever runs this place, that's what I'm calling them. The Choir.", voice="audio/voice/door_first.mp3"),
                    SF("choir_named"),
                ],
                "else": [M("I slip through the archway into the humming corridor.", voice="audio/voice/door_again.mp3")],
            },
        ], when=[NF("on_far_ledge")]),
        I("hand", [
            M("The archway's edge is warm and damp, like the inside of a mouth. I wipe my hand on my tunic.", voice="audio/voice/door_hand.mp3"),
        ]),
        I("talk", [
            M("I call into the corridor. My voice comes back flat, as if something swallowed it.", voice="audio/voice/door_talk.mp3"),
        ]),
    ],
}

alarm_hunter_stasis_hold = {
    "id": "alarm_hunter_stasis_hold",
    "name": "Hunter Drone",
    "description": "A hunter drone, answering the alarm.",
    "position": {"x": 300, "y": 665},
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

stasis_curator = {
    "id": "stasis_curator",
    "name": "The Curator",
    "description": "Tall, thin and patient, across the gap. It hasn't seen me. I hope.",
    "position": {"x": 752, "y": 482},
    "size": {"width": 60, "height": 150},
    "visual": {"color": "#2a2a3a", "label": "Curator"},
    "initial_state": "default",
    "initially_visible": False,
    "walk_to": False,
    "sprite": {
        "file": "sprites/curator.png",
        "frame_width": 214,
        "frame_height": 568,
        "columns": 13,
        "rows": 1,
        "frame_rate": 2,
        "scale": 0.22,
        "flip": True,
        "filter": "brightness(0.82) sepia(0.25) hue-rotate(60deg) saturate(0.85)",
        "fade_out": 1.0,
    },
    "interactions": [
        I("look", [M("Don't look at it. Don't look at it. ...I looked at it.")]),
        I("talk", [M("Absolutely not.")]),
        I("hand", [M("It's across the gap, and I'd like to keep it that way.")]),
    ],
    "shadow": {"offset_x": 0, "offset_y": 2, "opacity": 0.6, "width": 40, "height": 8},
}

specimen_tank_left = {
    "id": "specimen_tank_left",
    "name": "Tentacled Shell-Thing",
    "description": "Specimen 7319-101: something with a coiled shell and dozens of tentacles, floating in fluid.",
    "position": {"x": 248, "y": 56},
    "size": {"width": 133, "height": 417},
    "visual": {"color": "rgba(180, 140, 60, 0.15)", "label": "Tentacled Shell-Thing"},
    "initial_state": "sealed",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Part octopus, part nautilus, its skin still shifting color. The green display below scrolls glyphs beside a specimen number."),
        ]),
        I("hand", [
            M("The glass is warm and hums. The shell turns a fraction in the fluid. I'd like to think that was the ship."),
        ]),
        I("talk", [M("I mutter at the shell. Its chambers glow one after another, like a sequence trying to answer.")]),
    ],
    "hiding_spot": False,
}

specimen_tank_center = {
    "id": "specimen_tank_center",
    "name": "Giant Weaver-Spider",
    "description": "Specimen 7319-102: eight legs, an armoured shell and mandibles bigger than my hands.",
    "position": {"x": 413, "y": 57},
    "size": {"width": 140, "height": 418},
    "visual": {"color": "rgba(180, 140, 60, 0.15)", "label": "Giant Weaver-Spider"},
    "initial_state": "sealed",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Something bigger than I am fills the centre tank, all legs and mandibles. The green display scrolls glyphs beside a specimen number. Wherever it came from, I'm glad it's in there."),
        ]),
        I("hand", [M("I press my palm to the glass. A leg twitches and the mandibles click once. I take my palm back.")]),
        I("talk", [M("\"What happened to you?\" Hundreds of dark facets stare back, each holding a tiny copy of my face.")]),
    ],
    "hiding_spot": False,
}

specimen_tank_right = {
    "id": "specimen_tank_right",
    "name": "Red Orchid",
    "description": "Specimen 7319-103: a plant with burgundy petals and thick root tendrils, in golden fluid.",
    "position": {"x": 576, "y": 57},
    "size": {"width": 146, "height": 418},
    "visual": {"color": "rgba(180, 140, 60, 0.15)", "label": "Red Orchid"},
    "initial_state": "sealed",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("Burgundy petals, and roots curling through the fluid like searching fingers. The green display scrolls a specimen number. The petals seem to open as I watch."),
        ]),
        I("hand", [
            M("I tap the glass. The roots drift toward my finger and the petals spread, almost hungrily. It would collect me back if it could."),
        ]),
        I("talk", [
            M("\"You're beautiful,\" I whisper. The outer petals open, very slightly, toward my voice."),
            SF("orchid_stirring"),
        ], when=[{"type": "flag_not", "flag": "orchid_stirring"}]),
        I("talk", [
            M("I keep talking, low and kind, like to a nervous dog. The petals unfurl further. Something golden glows in its throat."),
            SF("orchid_open"),
        ], when=[F("orchid_stirring"), {"type": "flag_not", "flag": "orchid_open"}]),
        I("talk", [
            M("\"Go on.\" It breathes out one glowing spore, which drifts through the glass and sinks into my hand, warm as a coal. I feel, absurdly, encouraged."),
            SF("orchid_spore"),
            {"type": "add_score", "points": 2, "id": "orchid_spore"},
        ], when=[F("orchid_open"), {"type": "flag_not", "flag": "orchid_spore"}]),
        I("talk", [M("The orchid has folded itself closed again. I could swear it looks pleased with itself.")], when=[F("orchid_spore")]),
    ],
    "hiding_spot": False,
}

specimen_data_plates = {
    "id": "specimen_data_plates",
    "name": "Specimen Displays",
    "description": "Three glowing teal screens below the tanks, scrolling alien glyphs and specimen numbers.",
    "position": {"x": 237, "y": 471},
    "size": {"width": 494, "height": 137},
    "visual": {"color": "rgba(200, 180, 80, 0.2)", "label": "Data Plates"},
    "initial_state": "unread",
    "initially_visible": True,
    "interactions": [
        I("look", [
            M("The names change from tank to tank, but these four characters never do, always in the same order. A code, probably. I commit the shapes to memory."),
            SF("lab_code_known"),
            {"type": "add_score", "points": 3, "id": "lab_code_known"},
            {
                "type": "conditional_effect",
                "when": [HAS("specimen_tag"), {"type": "flag_not", "flag": "tag_code_scratched"}],
                "then": [
                    M("I scratch the four characters onto the back of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                    SF("tag_code_scratched"),
                ],
            },
        ], when=[{"type": "flag_not", "flag": "lab_code_known"}]),
        I("look", [
            M("The same four characters, in the same order. I have them by heart."),
            {
                "type": "conditional_effect",
                "when": [HAS("specimen_tag"), {"type": "flag_not", "flag": "tag_code_scratched"}],
                "then": [
                    M("I scratch the four characters onto the back of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                    SF("tag_code_scratched"),
                ],
            },
        ], when=[F("lab_code_known")]),
        I("hand", [
            M("The same four characters on every tank, in the same order. They must unlock something on this ship."),
            SOUND("discovery"),
            SF("lab_code_known"),
            {"type": "add_score", "points": 3, "id": "lab_code_known"},
            {
                "type": "conditional_effect",
                "when": [HAS("specimen_tag"), {"type": "flag_not", "flag": "tag_code_scratched"}],
                "then": [
                    M("I scratch the four characters onto the back of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                    SF("tag_code_scratched"),
                ],
            },
        ], when=[{"type": "flag_not", "flag": "lab_code_known"}]),
        I("hand", [
            M("The same four characters, in the same order. I have them by heart now."),
            {
                "type": "conditional_effect",
                "when": [HAS("specimen_tag"), {"type": "flag_not", "flag": "tag_code_scratched"}],
                "then": [
                    M("I scratch the four characters onto the back of my tag with a fingernail, in order. Can't trust my memory on this ship."),
                    SF("tag_code_scratched"),
                ],
            },
        ], when=[F("lab_code_known")]),
        I("talk", [M("I try to sound out the four characters. My mouth doesn't make those shapes.")]),
    ],
    "hiding_spot": False,
}

VIEWS = [act1_stasis_hold, act1_cataloguer_closeup]
OBJECTS = [
    broken_pod,
    pod_drainage_channel,
    occupied_pods,
    platform_gap,
    gap_grappling_line,
    gap_line_bounce_back,
    gap_line_bounce,
    cataloguer_robot,
    specimen_tag_hook,
    walkway_railing,
    nav_act1_stasis_hold_to_act1_containment_corridor,
    alarm_hunter_stasis_hold,
    stasis_curator,
    specimen_tank_left,
    specimen_tank_center,
    specimen_tank_right,
    specimen_data_plates,
]
