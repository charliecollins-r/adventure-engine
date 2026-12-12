"""The parts of scenario.json that belong to the whole game rather than one room: the starting view and the
game-wide setting (room sound, music, clock, wake-up staging, catch-all lines), the first floor's sound names and
the Curator sighting cutscene, the dev skips, the player character, the declared flags and the story phases.

build_first_floor.py merges these into scenario.json, with the opening's own parts (opening.py: tutorial, prologue,
narration, wake, the abduction cutscene, the eva sprite sets; its wake-up line and flag are used here). The maze's
generators own the rest of setting (build_vent_maze_v6.py / vent_story_v6.py: actions, max_score, the audio/vents/
sound names).
"""
from ._kit import *  # noqa: F401,F403
from . import opening

# the first floor's rooms and close-ups (not the opening, the shaft or the maze): where the alarm cue plays
FIRST_FLOOR_ROOMS = ["act1_stasis_hold", "act1_cataloguer_closeup", "act1_processing_lab", "act1_lab_terminal_closeup",
                     "act1_containment_corridor", "act1_morgue", "act1_feeding_station", "act1_security_hub",
                     "act1_security_cctv", "act1_specimen_archive"]

SETTING = {
    "initial_view": "act1_stasis_hold",
    "ambient_text": "A subsonic hum vibrates through my bones. Amber fluid drains from my cracked pod, pooling on the organic-metallic floor. Bioluminescent veins pulse in the walls. Somewhere, something clicks. Precise, mechanical, patient.",
    "room_style": {"background_color": "#050a0f", "wall_color": "#0a1a15", "floor_color": "#0c0e12"},
    "ambient_audio": "audio/ambient_ship_drone.mp3",
    # the owner's score (ElevenLabs Music, scripts/install_music.py): "Corridors" under every first-floor room that has
    # no music of its own (the Stasis Hold and its close-up play "The Hold"); the vents keep theirs
    "music": "audio/music/corridors.mp3",
    "music_volume": 0.28,
    # "Alarm" while the hunters are out, in the first-floor rooms only (the shaft plays it as its own music; the maze keeps its own)
    "music_variants": [{"when": [F("alarm_hunters_out"), ANY(*[INV(v) for v in FIRST_FLOOR_ROOMS])],
                        "music": "audio/music/alarm.mp3"}],
    "clock": {"show": False, "hold_for_voice": True, "hold_in_closeups": True},
    "fallbacks": {
        "look": [
            "Alien. Organic. Not helping.",
            "I look at the {object} for a while. It doesn't look back. Good.",
            "Nothing about the {object} tells me how to get home.",
        ],
        "hand": [
            "Better not. Everything here is either alive, sharp or both.",
            "It doesn't want to move, and frankly neither do I.",
            "I'd rather not put my hand on the {object}.",
            "I prod the {object}. Nothing. My heart rate disagrees.",
        ],
        "talk": [
            "I talk. The ship hums back, in a key I don't like.",
            "\"Hello?\" ...No. Just me and the hum.",
            "I say something reassuring to the {object}. It's for my benefit, really.",
        ],
        "move": ["I can't get there from here.", "I'm not squeezing through that.", "That's not a way out. I've checked."],
        "use_item": [
            "I wave it at the {object}. The {object} is unimpressed.",
            "I try it on the {object}. Nothing. Worth a go.",
            "That's not what either of them is for.",
            "I hold the {item} up to the {object}. Neither of us gets anything out of it.",
        ],
        "empty": {
            "look": [
                "Nothing there but ship.",
                "Walls that breathe. I'm trying not to think about it.",
                "Just more of the ship, humming to itself.",
            ],
            "hand": ["I grab a handful of nothing.", "Nothing there to take hold of.", "My hand finds warm, damp air."],
            "talk": [
                "\"Anyone?\" The ship swallows it.",
                "I mutter to myself. Still the best company on board.",
                "\"Hello?\" Just the hum.",
            ],
            "use_item": ["I need to use it on something.", "There's nothing there to use it on."],
        },
        "self": {
            "look": [
                "Still in one piece. Damp, but in one piece.",
                "A pilot in a wet flight suit. I've looked better.",
                "Me. Cold, sticky, alive. I'll take it.",
            ],
            "hand": [
                "I pat myself down. Everything's where I left it.",
                "I wring a little more goo out of my sleeve.",
                "Pinch. Ow. Not a dream, then.",
            ],
            "talk": [
                "\"Keep it together.\" Good advice. I'll try to take it.",
                "\"You're fine.\" I don't sound convinced.",
                "I give myself a pep talk. It's short.",
            ],
            "use_item": ["I'd rather use it on something that isn't me.", "Not on me. I'm the one thing here I want to keep."],
        },
        "combine": ["The {a} and the {b} don't go together.", "I hold the {a} against the {b}. Nothing comes of it."],
    },
    "subtitle_max_lines": 1,
    "subtitle_avoid": True,   # the band goes to the top while he or a drone stands under it (round 12: lines sat on him at the rope and the hook)
}

# setting.sounds names a file once so effects can say play_sound "alarm"; merged (the maze adds its own).
SOUNDS = {
    "room_transition": "audio/door_open_close.mp3",
    "item_pickup": "audio/item_pickup.wav",
    "discovery": "audio/discovery.wav",
    "alarm": "audio/alarm.mp3",
    "curator": "audio/curator_steps.mp3",
    "crawl": "audio/crawl.mp3",
    "drop": "audio/drop_thud.mp3",
    "score": "audio/score.mp3",
    "sting_earth": "audio/sting_earth.mp3",
    "combine": "audio/combine.mp3",   # two items made one (make_placeholder_assets.py)
    "win": "audio/sting_earth.mp3",   # the window over Earth
    "death": "audio/death_sting.mp3",
    "patrol": "audio/patrol_skitter.mp3",
    "patrol_far": "audio/patrol_skitter_far.mp3",
    "panel_chirp": "audio/panel_chirp.mp3",   # the corridor status panel answering (make_panel_chirp.py)
}

# The Curator on the hub monitors (curator_glimpse in shared.py plays it).
CUTSCENES = {"curator_glimpse": [
        {
            # the Stasis Hold live through the CCTV look (cutscene feed): its painting and sprites as they are now
            "feed": {"view": "act1_stasis_hold", "label": "CAM 1 · STASIS HOLD"},
            "fade_in": 0.25,
            "hold": 13,
            "tail": 1.1,
            "transition": "fade",
            "loop": "audio/vents/heartbeat.mp3",
            "sound": "intro/audio/radio_squelch.mp3",
            "sounds": [
                {"file": "audio/curator_steps.mp3", "cue": "line:2", "volume": 0.55},
                {"file": "intro/audio/sting_dread.mp3", "cue": "line:4", "volume": 0.75},
                {"file": "intro/audio/radio_squelch.mp3", "cue": "end", "delay": 0.3, "volume": 0.8},
            ],
            "music": "audio/music/the_hold.mp3",   # the glimpse shows the Stasis Hold: its own theme
            "sprites": [
                {
                    "file": "sprites/curator.png",
                    "frame_width": 214,
                    "frame_height": 568,
                    "columns": 13,
                    "frame_rate": 2,
                    "scale": 0.44,
                    "at": [480, 655],
                    "move": {"to": [300, 660], "seconds": 3.2},
                    "flip": True,
                    "cue": "line:2",
                    "fade": 0.8,
                    # the feed's own CCTV grade, so he looks filmed with the room
                    "filter": "grayscale(1) sepia(1) hue-rotate(75deg) saturate(2.4) brightness(0.8) contrast(1.25)",
                },
            ],
            "lines": [
                {
                    "text": "Huh? The monitors just woke up... Wait. That's the room I woke up in.",
                    "pause": 0.5,
                    "voice": "audio/voice/glimpse_1.mp3",
                    "spoken": True,
                },
                {
                    "text": "Hold on. Something's in there.",
                    "pause": 0.4,
                    "voice": "audio/voice/glimpse_2.mp3",
                    "spoken": True,
                },
                {
                    "text": "It's at my pod. It's... tasting what I left behind.",
                    "pause": 0.6,
                    **({"voice": VO("glimpse_pod")} if VO("glimpse_pod") else {}),
                    "spoken": True,
                },
                {
                    "text": "Oh no. Oh no no no. It knows I'm gone.",
                    "pause": 1,
                    "voice": "audio/voice/glimpse_4.mp3",
                    "spoken": True,
                },
            ],
        },
    ]}

# Testing shortcuts under ?dev (the soft-lock search starts from them: make.py prove).
DEV_SKIP = [
    {
        "label": "Skip: maze",
        "effects": [
            {"type": "add_item", "item": "surgical_probe"},
            {"type": "add_item", "item": "containment_key_card"},
            {"type": "add_item", "item": "stasis_fluid_vial"},
            {"type": "add_item", "item": "grappling_line"},
            {"type": "add_item", "item": "nutrient_paste_tube"},
            {"type": "add_item", "item": "pod_glass_shard"},
            {"type": "add_item", "item": "specimen_tag"},
            {"type": "add_item", "item": "data_crystal_personal_log"},
            {"type": "add_item", "item": "ventilation_map"},
            {"type": "add_item", "item": "wedding_ring"},
            {"type": "set_flag", "flag": "security_locks_overridden", "value": "true"},
            {"type": "set_flag", "flag": "terminal_unlocked", "value": "true"},
            {"type": "set_flag", "flag": "alarm_hunters_out", "value": "true"},
            {"type": "set_flag", "flag": "prisoner_freed", "value": "true"},
            {"type": "set_flag", "flag": "lab_code_known", "value": "true"},
            {"type": "set_flag", "flag": "gap_crossed", "value": "true"},
            {"type": "set_flag", "flag": "cat_petted", "value": "true"},
            {"type": "set_flag", "flag": "promised_freedom", "value": "true"},
            {"type": "hide_object", "object": "vent_cover"},
            {"type": "show_object", "object": "vent_cover_open"},
            {"type": "set_view", "view": "act1_ventilation_shaft", "at": {"x": 494, "y": 718, "facing": "down"}},
            {
                "type": "message",
                "text": "Skipped to the maze (testing only): you carry the items so far, and the Keth-Vari was promised its freedom (its helmet waits at the junction).",
            },
        ],
    },
    {
        "label": "Skip: Gut",
        "effects": [
            {"type": "add_item", "item": "surgical_probe"},
            {"type": "add_item", "item": "containment_key_card"},
            {"type": "add_item", "item": "stasis_fluid_vial"},
            {"type": "add_item", "item": "grappling_line"},
            {"type": "add_item", "item": "nutrient_paste_tube"},
            {"type": "add_item", "item": "pod_glass_shard"},
            {"type": "add_item", "item": "specimen_tag"},
            {"type": "add_item", "item": "data_crystal_personal_log"},
            {"type": "add_item", "item": "ventilation_map"},
            {"type": "add_item", "item": "wedding_ring"},
            {"type": "set_flag", "flag": "security_locks_overridden", "value": "true"},
            {"type": "set_flag", "flag": "terminal_unlocked", "value": "true"},
            {"type": "set_flag", "flag": "alarm_hunters_out", "value": "true"},
            {"type": "set_flag", "flag": "prisoner_freed", "value": "true"},
            {"type": "set_flag", "flag": "lab_code_known", "value": "true"},
            {"type": "set_flag", "flag": "gap_crossed", "value": "true"},
            {"type": "set_flag", "flag": "cat_petted", "value": "true"},
            {"type": "hide_object", "object": "vent_cover"},
            {"type": "show_object", "object": "vent_cover_open"},
            {"type": "set_flag", "flag": "in_vents", "value": "true"},
            {"type": "set_flag", "flag": "lever_pulled", "value": "true"},
            {"type": "set_flag", "flag": "keth_marks", "value": "true"},
            {"type": "add_item", "item": "crew_datapad"},
            {"type": "set_view", "view": "act1_v6_warren_ledge", "at": {"x": 160, "y": 660, "facing": "right"}},
            {"type": "set_character", "sprite_set": "idle"},
            {"type": "set_flag", "flag": "keth_gave_helmet", "value": "true"},
            {"type": "set_flag", "flag": "helmet_torn", "value": "true"},
            {"type": "set_flag", "flag": "in_thin_air", "value": "true"},
            {"type": "meter_set", "meter": "breath", "value": "max"},
            {"type": "set_checkpoint", "id": "gut", "text": "the Warren ledge", "no_undo": True},
            {
                "type": "message",
                "text": "Skipped to the Gut (testing only): the items so far, the lever pulled, helmet torn off at the Warren ledge, full breath.",
            },
        ],
    },
    {
        "label": "Skip: Core",
        "effects": [
            {"type": "add_item", "item": "surgical_probe"},
            {"type": "add_item", "item": "containment_key_card"},
            {"type": "add_item", "item": "stasis_fluid_vial"},
            {"type": "add_item", "item": "grappling_line"},
            {"type": "add_item", "item": "nutrient_paste_tube"},
            {"type": "add_item", "item": "pod_glass_shard"},
            {"type": "add_item", "item": "specimen_tag"},
            {"type": "add_item", "item": "data_crystal_personal_log"},
            {"type": "add_item", "item": "ventilation_map"},
            {"type": "add_item", "item": "wedding_ring"},
            {"type": "set_flag", "flag": "security_locks_overridden", "value": "true"},
            {"type": "set_flag", "flag": "terminal_unlocked", "value": "true"},
            {"type": "set_flag", "flag": "alarm_hunters_out", "value": "true"},
            {"type": "set_flag", "flag": "prisoner_freed", "value": "true"},
            {"type": "set_flag", "flag": "lab_code_known", "value": "true"},
            {"type": "set_flag", "flag": "gap_crossed", "value": "true"},
            {"type": "set_flag", "flag": "cat_petted", "value": "true"},
            {"type": "hide_object", "object": "vent_cover"},
            {"type": "show_object", "object": "vent_cover_open"},
            {"type": "set_flag", "flag": "in_vents", "value": "true"},
            {"type": "set_flag", "flag": "lever_pulled", "value": "true"},
            {"type": "set_flag", "flag": "keth_marks", "value": "true"},
            {"type": "set_flag", "flag": "keth_gave_helmet", "value": "true"},
            {"type": "set_flag", "flag": "helmet_torn", "value": "true"},
            {"type": "set_flag", "flag": "in_thin_air", "value": "true"},
            {"type": "set_flag", "flag": "vesk_greeting_known", "value": "true"},
            {"type": "set_flag", "flag": "guard_greeted", "value": "true"},
            {"type": "set_flag", "flag": "vera_fate", "value": "name"},
            {"type": "set_flag", "flag": "tag_hollowed", "value": "true"},
            {"type": "set_flag", "flag": "vesk_allied", "value": "true"},
            {"type": "set_flag", "flag": "vesk_vow", "value": "swore"},
            {"type": "add_item", "item": "crew_datapad"},
            {"type": "add_item", "item": "mission_patch"},
            {"type": "transform_item", "item": "specimen_tag", "into": "hollowed_tag"},
            {"type": "add_item", "item": "lung_sac"},
            {"type": "add_item", "item": "call_stone"},
            {"type": "add_item", "item": "queen_egg"},
            {"type": "add_item", "item": "claw_ring"},
            {"type": "meter_set", "meter": "lungsac", "value": "max"},
            {"type": "meter_set", "meter": "callstone", "value": "max"},
            {"type": "set_character", "sprite_set": "idle"},
            {"type": "set_view", "view": "act1_v6_9_11", "at": {"x": 480, "y": 688, "facing": "down"}},
            {"type": "set_flag", "flag": "in_core", "value": "true"},
            {"type": "meter_set", "meter": "breath", "value": "max"},
            {"type": "pursuer_reset", "pursuer": "v6_curator"},
            {"type": "set_checkpoint", "id": "core", "text": "where you entered the Purge Core", "no_undo": True},
            {
                "type": "message",
                "text": "Skipped to the Purge Core (testing only): allied with the Vesk (sworn), the Queen's gifts (lung-sac, call-stone, egg), the claw ring, Vera's patch, full breath.",
            },
        ],
    },
    {
        "label": "Skip: after the wake-up",
        "effects": [
            {"type": "set_view", "view": "act1_stasis_hold"},
            {"type": "message", "text": "Skipped to after the wake-up (testing only)."},
        ],
    },
    {
        "label": "Skip: across the gap",
        "effects": [
            {"type": "add_item", "item": "pod_glass_shard"},
            {"type": "set_flag", "flag": "pod_glass_taken", "value": "true"},
            ANIM("broken_pod"),
            {"type": "add_item", "item": "specimen_tag"},
            {"type": "hide_object", "object": "specimen_tag_hook"},
            {"type": "set_flag", "flag": "specimen_tag_taken", "value": "true"},
            {"type": "add_item", "item": "surgical_probe"},
            {"type": "set_flag", "flag": "surgical_probe_taken", "value": "true"},
            {"type": "set_flag", "flag": "lab_visited", "value": "true"},
            {"type": "set_flag", "flag": "morgue_visited", "value": "true"},
            {"type": "set_flag", "flag": "feeding_station_visited", "value": "true"},
            {"type": "add_item", "item": "restraint_strap"},
            {"type": "set_state", "object": "restraint_straps", "state": "cut"},
            {"type": "set_flag", "flag": "restraint_strap_cut", "value": "true"},
            {"type": "add_score", "points": 2, "id": "restraint_strap_cut"},
            {"type": "add_item", "item": "carcass_hook"},
            {"type": "set_flag", "flag": "carcass_hook_taken", "value": "true"},
            {"type": "add_score", "points": 1, "id": "carcass_hook_taken"},
            {"type": "hide_object", "object": "morgue_carcass_hook"},
            {"type": "remove_item", "item": "restraint_strap"},
            {"type": "remove_item", "item": "carcass_hook"},
            {"type": "add_item", "item": "grappling_line"},
            {"type": "remove_item", "item": "grappling_line"},
            {"type": "set_flag", "flag": "gap_crossed", "value": "true"},
            {"type": "add_score", "points": 5, "id": "gap_crossed"},
            {"type": "show_object", "object": "gap_grappling_line"},
            {"type": "set_view", "view": "act1_stasis_hold"},
            {
                "type": "message",
                "text": "Skipped to across the gap (testing only): the line is rigged; the code is still to read.",
            },
        ],
    },
    {
        "label": "Skip: after the override",
        "effects": [
            {"type": "add_item", "item": "pod_glass_shard"},
            {"type": "set_flag", "flag": "pod_glass_taken", "value": "true"},
            ANIM("broken_pod"),
            {"type": "add_item", "item": "specimen_tag"},
            {"type": "hide_object", "object": "specimen_tag_hook"},
            {"type": "set_flag", "flag": "specimen_tag_taken", "value": "true"},
            {"type": "add_item", "item": "surgical_probe"},
            {"type": "set_flag", "flag": "surgical_probe_taken", "value": "true"},
            {"type": "set_flag", "flag": "lab_visited", "value": "true"},
            {"type": "set_flag", "flag": "morgue_visited", "value": "true"},
            {"type": "set_flag", "flag": "feeding_station_visited", "value": "true"},
            {"type": "add_item", "item": "restraint_strap"},
            {"type": "set_state", "object": "restraint_straps", "state": "cut"},
            {"type": "set_flag", "flag": "restraint_strap_cut", "value": "true"},
            {"type": "add_score", "points": 2, "id": "restraint_strap_cut"},
            {"type": "add_item", "item": "carcass_hook"},
            {"type": "set_flag", "flag": "carcass_hook_taken", "value": "true"},
            {"type": "add_score", "points": 1, "id": "carcass_hook_taken"},
            {"type": "hide_object", "object": "morgue_carcass_hook"},
            {"type": "remove_item", "item": "restraint_strap"},
            {"type": "remove_item", "item": "carcass_hook"},
            {"type": "add_item", "item": "grappling_line"},
            {"type": "remove_item", "item": "grappling_line"},
            {"type": "set_flag", "flag": "gap_crossed", "value": "true"},
            {"type": "add_score", "points": 5, "id": "gap_crossed"},
            {"type": "show_object", "object": "gap_grappling_line"},
            {"type": "set_flag", "flag": "lab_code_known", "value": "true"},
            {"type": "add_score", "points": 3, "id": "lab_code_known"},
            {
                "type": "conditional_effect",
                "when": [{"type": "has_item", "item": "specimen_tag"}, {"type": "flag_not", "flag": "tag_code_scratched"}],
                "then": [{"type": "set_flag", "flag": "tag_code_scratched", "value": "true"}],
                "else": [],
            },
            {"type": "set_flag", "flag": "terminal_unlocked", "value": "true"},
            {"type": "add_score", "points": 5, "id": "terminal_unlocked"},
            ANIM("lab_terminal_keypad"),
            {"type": "add_item", "item": "containment_key_card"},
            {"type": "set_flag", "flag": "containment_key_obtained", "value": "true"},
            {"type": "add_score", "points": 2, "id": "containment_key_obtained"},
            ANIM("key_card_drawer"),
            {"type": "set_flag", "flag": "curator_glimpsed", "value": "true"},
            {"type": "set_flag", "flag": "hub_screens_on", "value": "true"},
            {"type": "set_flag", "flag": "security_hub_accessed", "value": "true"},
            {"type": "set_flag", "flag": "hub_cover_open", "value": "true"},
            {"type": "show_object", "object": "hub_cover_open"},
            {
                "type": "conditional_effect",
                "when": [{"type": "flag_is", "flag": "feeding_station_visited", "value": "true"}],
                "then": [],
                "else": [],
            },
            {"type": "set_flag", "flag": "security_locks_overridden", "value": "true"},
            {"type": "add_score", "points": 5, "id": "security_locks_overridden"},
            {"type": "set_flag", "flag": "prisoner_freed", "value": "true"},
            {"type": "hide_object", "object": "caged_prisoner"},
            {"type": "show_object", "object": "prisoner_cage_scratches"},
            {"type": "set_view", "view": "act1_security_hub"},
            {
                "type": "message",
                "text": "Skipped to after the override (testing only): the alarm is on; the vent opens when you go out to the corridor.",
            },
        ],
    },
]

# Two more shortcuts that split the start-to-gap leg for the soft-lock search (make.py prove): the wake-up (shortcut 3)
# to the scalpel, the scalpel to the grappling line made, the line to across the gap (shortcut 4). Appended, so the
# indexes above (the maze zones, the play suites) never move.
_ACROSS = DEV_SKIP[4]["effects"]
_upto = lambda flag: next(i for i, e in enumerate(_ACROSS) if e.get("flag") == flag or e.get("item") == flag)
DEV_SKIP += [
    {
        "label": "Skip: the scalpel in hand",
        "effects": [*_ACROSS[:_upto("feeding_station_visited") + 1],
                    {"type": "set_view", "view": "act1_processing_lab"},
                    {"type": "message", "text": "Skipped to the scalpel in hand (testing only): shard, tag and scalpel; strap and hook still to get."}],
    },
    {
        "label": "Skip: the line made",
        "effects": [*_ACROSS[:_upto("grappling_line") + 1],
                    {"type": "set_view", "view": "act1_stasis_hold"},
                    {"type": "message", "text": "Skipped to the line made (testing only): the grappling line in hand, the gap still to cross."}],
    },
]

# Passwords (SCENARIO_SCHEMA → Passwords): a code at each proven milestone, for players. Each state is its shortcut's
# effects above without the tester's lines ("Skipped to … (testing only)"), so make.py prove's legs and maze zones
# prove it; softlock-search --from-password <id> checks one on its own. Codes read like the ship's glyphs.
def _state(i):
    return [e for e in DEV_SKIP[i]["effects"] if e.get("type") != "message"]


PASSWORDS = [
    {"id": "across_gap", "title": "Across the gap in the Stasis Hold", "code": "KHAR 24", "effects": _state(4),
     "reveal_when": [{"type": "flag_is", "flag": "gap_crossed", "value": "true"}]},
    {"id": "override", "title": "The security locks are overridden", "code": "ZOTH 37", "effects": _state(5),
     "reveal_when": [{"type": "flag_is", "flag": "override_settled", "value": "true"}]},
    # the maze shortcut's state, with the points the override's state already holds (the score is no part of the
    # proof's state, so the maze zone that proves shortcut 0 proves this code too); round 13: it used to start on 0
    {"id": "vents", "title": "Into the vents: the Ventilation Shaft", "code": "OSSK 59",
     "effects": [e for e in _state(5) if e.get("type") == "add_score"] + _state(0),
     "reveal_when": [{"type": "view_is", "view": "act1_ventilation_shaft"}]},
    {"id": "gut", "title": "The Gut: the Warren ledge, no helmet", "code": "THRAX 68", "effects": _state(1),
     "reveal_when": [{"type": "checkpoint_is", "value": "gut"}]},
    {"id": "core", "title": "The Purge Core, the Vesk at my side", "code": "VREN 93", "effects": _state(2),
     "reveal_when": [{"type": "flag_is", "flag": "in_core", "value": "true"}]},
]

# The pilot. opening.py adds the eva sprite sets (the Gut's soft steps are per-floor, declared by the maze build).
# The helmet (the Keth-Vari's gift in the vents) is a wearable on the item that follows his head: each set he wears it
# in gives the head's point per frame (scripts/build_helmet_anchors.py → helmet_wearable.json).
HEAD = sidecar("helmet_wearable.json")["anchors"]
# The walk is on the standard method (the agent guide, "Walking: the standard method"): build_walk_v3.py's four-frame
# cycle (side: stride on the near leg, pass, stride on the far leg, the same pass; see ROWS there), a footstep on frame
# 0 and frame 2 (the two foot plants). The pace is set first, for the room: 118 units a second at 7.4 fps (Dec 11
# 2026, the owner: "speed main player up 10%", both raised together so the step looks the same, 36 units a footfall)
# crosses the 960-wide screen in 8.1 s at depth 1. Before that, 107 at 6.7 fps crossed it in 9 s (at 160 and 12 fps, 6 s, then 145 and 10 fps, 6.6 s, still "a little weirdly fast":
# the owner asked for 2/3 of both, 97 at 6.7 fps, then the movement 10% faster, Dec 5 2026), where he walks on every first-floor floor (at 50 it took 19 s, "wayyy too slow"; at 120,
# 8 s, "little too slow", owner). Then the legs: the boot moves back 10.0 units a frame as drawn, a short stride (19.8
# units a footfall, a fifth of his 97-unit height), so holding it still at 107 would take 10.7 fps. 6.7 fps (3.35 steps a
# second, 0.15 s a pose) gives 107 x 2 / 6.7 = 32 units a footfall: the planted boot slides forward about 9 units a
# step, the owner's call (an unhurried step before planted feet). The front and back rows share the rate.
# depth_scale shrinks his speed with his size, so the ratio holds across the floor. The walk areas' own `speed`
# multipliers (the Warren's 3-3.4, the spacewalk's 0.85) were tuned at walk_speed 125.
CHARACTER = {
    "walk_speed": 118,
    "sprite_sets": {
        "idle": {
            "file": "sprites/character_idle.png",
            "anchors": {"head": HEAD["idle"]},
            "columns": 12,
            "rows": 2,
            "frame_rate": 2,
            "directions": ["right", "down"],
            "talk": "talk",
        },
        "walk": {
            "file": "sprites/character_walk.png",
            "anchors": {"head": HEAD["walk"]},
            "columns": 4,
            "rows": 3,
            "frame_rate": 7.4,
            "directions": ["right", "down", "up"],
        },
        "standup": {
            "file": "sprites/character_standup.png",
            "columns": 4,
            "rows": 1,
            "frame_rate": 3,
            "directions": ["right"],
            "loop": False,
        },
        "rope": {
            "file": "sprites/character_rope.png",
            "columns": 4,
            "rows": 1,
            "frame_rate": 4,
            "directions": ["right"],
            "anchor": "top",
        },
        # The gap death (stasis_hold.py), one traverse each: crouched at the edge, the leap, the fall (build_pilot_poses).
        # The leap and the fall hang from the frame's top, so no shadow follows him into the air.
        "crouch": {"file": "sprites/character_crouch.png", "columns": 1, "rows": 1, "frame_rate": 0,
                   "directions": ["right"]},
        "leap": {"file": "sprites/character_leap.png", "columns": 1, "rows": 1, "frame_rate": 0,
                 "directions": ["right"], "anchor": "top"},
        "fall": {"file": "sprites/character_fall.png", "columns": 2, "rows": 1, "frame_rate": 2.5,
                 "directions": ["right"], "anchor": "top", "loop": False},
        "talk": {
            "file": "sprites/character_talk.png",
            "anchors": {"head": HEAD["talk"]},
            "columns": 4,
            "rows": 2,
            "frame_rate": 0,
            "directions": ["right", "down"],
        },
    },
    "frame_width": 300,
    "frame_height": 410,
    "scale": 0.35,
    "shadow": {"width": 56, "height": 12, "color": "rgba(0,0,0,0.8)", "opacity": 0.9, "offset_y": -5},
    "draw_order": "front",
    "footsteps": {
        "sounds": [
            "audio/steps/metal_step_1.mp3",
            "audio/steps/metal_step_2.mp3",
            "audio/steps/metal_step_3.mp3",
            "audio/steps/metal_step_4.mp3",
        ],
        "volume": 0.225,
    },
    "walk_in": True,
}

# Flags some condition reads, with their starting values (a flag set but never read needs no declaration).
FLAGS = {
    "stasis_fluid_collected": "false",
    "gap_crossed": "false",
    "lab_code_known": "false",
    "security_hub_accessed": "false",
    "security_locks_overridden": "false",
    "override_settled": "false",   # the override's last beat has been said (its password's reveal)
    "archive_accessed": "false",
    "convergence_history_known": "false",
    "feeding_station_visited": "false",
    "morgue_visited": "false",
    "outrider_gone_known": "false",
    "security_hacked": "false",
    "corridor_visited": "false",
    "lab_visited": "false",
    "lab_drag_marks_revealed": "false",
    "lab_growth_revealed": "false",
    "growth_flinching": "false",
    "cat_petted": "false",
    "prisoner_spoken": "false",
    "prisoner_bond": "none",
    "keth_talking": "false",
    "keth_facing": "false",
    "glimpse_done": "false",
    "keth_missed": "false",
    "airlock_hinted": "false",
    "choir_nature_known": "false",
    "carcass_hook_taken": "false",
    "promised_freedom": "false",
    "prisoner_freed": "false",
    "vent_route_known": "false",
    "prisoner_absence_seen": "false",
    "hunter_in_lab": "false",
    "curator_glimpsed": "false",
    "hub_screens_on": "false",
    "earth_revealed": "false",
    "earth_seen": "false",
    "ring_taken": "false",
    "orchid_spore": "false",
    "orchid_stirring": "false",
    "orchid_open": "false",
    **opening.FLAGS,
    "cctv_camera": "act1_containment_corridor",
}

PHASES = [
    {
        "id": "awakening",
        "name": "Awakening",
        "act": 1,
        "act_title": "Specimen",
        "starts_when": [],
        "on_enter": [opening.WAKE_LINE],
        "ambient_text": "The specimen hold hums with the heartbeat of a living ship. Pods glow faintly around me. Something clicks in a distant corridor.",
        "killer_overrides": {
            "check_interval_seconds": 90,
            "interval_variance_seconds": 15,
            "noise_threshold_investigate": 70,
            "noise_threshold_curious": 45,
            "noise_threshold_immediate": 90,
        },
    },
    {
        "id": "containment_escape",
        "name": "Containment Escape",
        "act": 1,
        "act_title": "Specimen",
        "starts_when": [{"type": "flag_is", "flag": "security_hacked", "value": "true"}],
        "on_enter": [
            {
                "type": "message",
                "text": "Containment locks let go and new corridors open. Somewhere, the clicking changes rhythm. It knows something's wrong.",
            },
            {"type": "visual_cue", "cue": "flicker"},
        ],
        "ambient_text": "Distant clicking, closer than before. Whatever's in charge has changed its rounds.",
        "killer_overrides": {
            "check_interval_seconds": 70,
            "interval_variance_seconds": 12,
            "noise_threshold_investigate": 60,
            "noise_threshold_curious": 35,
            "noise_threshold_immediate": 85,
        },
    },
]

# Retired whole-game keys build_first_floor.py removes: the paged intro (the playable prologue replaced it), the
# planned killer AI stub (patrols and the Curator cover the danger) and empty lists.
RETIRED_SETTING = ['intro_text']
# the helmeted duplicate sheets: the helmet is the item's wearable now (it follows the head's anchors)
RETIRED_SPRITE_SETS = ['idle_helmet', 'walk_helmet']
# Hand/use stand spots that are right as they are, though the stand-spot lint (tools/lint/stand-spot.mjs) finds him more
# than two figure widths from the thing: the floor (rule 16: open floor only) stops short of it, so he stands at the
# nearest open floor beside it, facing it (each one's walk_to). Written to metadata.lint.stand_spot.
STAND_SPOT = {
    "instrument_rack": "the owner's place for the scalpel (714, 448) at the far end of the right-hand table; he takes it from the floor at the table's near end, the closest open floor (checked in the browser, Dec 4 2026)",
    "cataloguer_robot": "across the gap: his Hand lines say he can't reach it from this side, so he speaks to it from the near ledge",
    "morgue_drawers": "the drawers are in the left wall behind the human body's slab; the floor stops at the slab, so he reaches from its end",
    "fan_mechanism": "the drive is in the duct wall above the gas tanks; the floor is the duct's bottom, and he stands at its right edge",
    "collapse_scratches": "the scratches are high on the left wall beyond the rubble; he looks from the floor's left edge",
    "archive_benches": "the benches stand beyond the reading pedestal, off the painted floor; he hides from the floor's right end, where the pedestal screens him",
    "morgue_carcass_hook": "the hook hangs three of his heights up the drawer wall, past the floor's end at the slab: he stands at the floor's nearest point and climbs the drawer fronts to it (play_pose steps, the owner's hook-climb sheet)",
    "look:restraint_straps": "his walk toward the straps' spot crosses where the alarm's lab drone hovers, and that drone is only there after the override, when a Look at the straps is the last thing on his mind",
    "look:lab_startup_display": "the same alarm drone: his walk toward the display passes under it only after the override, when the lab is a place to leave",
}

# Poses that play away from the hero's stand spot on purpose (tools/lint/pose-fit.mjs). Written to metadata.lint.pose_fit.
POSE_FIT = {
    "pilot_hook_step": "the first step of his climb up the morgue's drawer wall to the hook: a boot up behind the slab's end",
    "pilot_hook_grip": "half way up the drawer wall to the hook, hands on a drawer front",
    "pilot_hook_reach": "at the top of his climb, hands on the hook under the rail three of his heights up the wall",
}

RETIRED_TOP = ['killer', 'win_conditions', 'lose_conditions', 'solution_paths']

# One character reads the same in every room (tools/lint/characters.mjs): the Keth-Vari is drawn with two arms
# (sprites/caged_prisoner.png) and described upstairs by its "long hands" and "long limbs", so no line may give it four.
# Its cage object is "Caged Creature", so it is named here; v6_keth names it by its id. Written to metadata.lint.characters.
LINT_CHARACTERS = {
    'keth': {'names': ['Keth-Vari'], 'objects': ['caged_prisoner'],
             'forbid': ['four-armed', 'four arms', 'four hands', 'four-handed', 'of its four']}}

# Words vs picture (tools/lint/words-picture.mjs): things whose words are right although the picture doesn't change yet.
# Written to metadata.lint.words_picture.
WORDS_PICTURE = {
    "human_body": "'I close his eyes' (a voiced line): the painting still shows them open until the owner's repaint of "
                  "Okafor with his eyes shut is in (an owner ask on the dashboard)",
}

# The spelling the game is written in (tools/lint/locale.mjs): British, with Oxford -ize (memorize, organized: the
# voiced lines say it that way), so colour, centre, grey, metres, armoured. Written to metadata.lint.locale.
LOCALE = "en-GB"

# The card's two short lines, written here so a rebuild keeps them (the menu panel, Dec 11 2026: the old tagline read as
# marketing copy, and the status note's first sentence was cut on the card)
TAGLINE = "A repair pilot is taken off a spacewalk by a living ship and wakes up in its specimen hold."
STATUS_NOTE = "Playable to the airlock. The vent maze and the way off the ship are not finished yet."
# the rest of the card's words (round 12: they were hand edits in the built file; now the drift check covers them)
CARD = {
    "description": "A repair pilot on a routine spacewalk is plucked out of orbit by a living harvester ship. He wakes in a cracked pod among a thousand stolen specimens. Earth is next on the list. Get out, and get home.",
    "tags": [
        "theme: sci-fi horror",
        "theme: alien abduction",
        "feature: playable prologue",
        "feature: telepathic alien",
        "feature: patrols",
        "feature: vent maze",
        "feature: breath meter",
        "feature: cutscenes",
        "style: painterly"
    ],
    "credits": "Voices and sound effects by ElevenLabs (elevenlabs.io). Music: \"The Hold\", \"Corridors\" and \"Alarm\", composed for this game by its maker with ElevenLabs Music.",
    "made_by": "an AI agent, with some human love"
}


def card_stats(s):
    """The adventure card's numbers, counted from the built scenario (never typed): the game's hand-built screens and maze
    screens, its paintings (distinct backgrounds), its voiced lines (distinct words with a clip), its ways to die
    (distinct death titles) and its points (setting.max_score). Returns (rooms, made_stats, made_note)."""
    def deep(n, out):
        if isinstance(n, dict):
            out.append(n)
            for x in n.values():
                deep(x, out)
        elif isinstance(n, list):
            for x in n:
                deep(x, out)
        return out
    views = [v for v in s['views'] if v['id'].startswith(('act1', 'intro'))]
    hand = [v for v in views if not v['id'].startswith('act1_v6')]
    objs = {o['id']: o for o in s['objects']}
    nodes = []
    for v in views:
        deep(v, nodes)
        for oid in v.get('objects', []):
            if oid in objs:
                deep(objs[oid], nodes)
    for key in ('events', 'phases', 'items', 'combinations', 'patrols'):
        deep(s.get(key, []), nodes)
    deep(s['setting'].get('cutscenes', {}), nodes)
    deaths = {n.get('title') for n in nodes if n.get('type') == 'game_over' and n.get('result') != 'win'}
    paintings = {v['background_file'] for v in views if v.get('background_file')}
    from advkit import voice as _voice
    rv, rt = _voice.coverage_total(s, "act1", ["act1_v6"])
    stats = [
        {"n": str(len(hand)), "label": "rooms and close-ups"},   # not "hand-built": agents built them (round 12, AI Skeptic)
        {"n": str(len(views) - len(hand)), "label": "screens in a generated maze"},
        {"n": str(len(paintings)), "label": "paintings"},
        # the same count as `voice.py --report scenario.json --views act1 --exclude act1_v6` (each line once)
        # each line counted once (the report also prints a bigger number that counts a repeated line each time it is said);
        # kept short: the About panel cut "so far" off the end
        {"n": str(rv), "label": f"of {rt} lines voiced"},
        {"n": str(len(deaths)), "label": "ways to die"},
        {"n": str(s['setting'].get('max_score', 0)), "label": "points to earn"},
    ]
    # the About panel's words, in the same hand as the other two showcases' ("a person"), with the counted screens
    note = (f"A point-and-click horror adventure: {len(hand)} screens on and around the ship, from a spacewalk to "
            f"the vent in the corridor floor; the maze beyond it is still being built. A person chose the story, made and picked every "
            "picture in Gemini, cast the voices and played it through; AI agents wrote, built and tested the rest.")
    return f"{len(hand)} + a vent maze", stats, note
