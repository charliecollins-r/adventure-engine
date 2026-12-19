"""Containment Corridor: The hub: five ways out, the cat, the breach panel, and the floor grate that opens after the override.

Part of The Harvest's first floor, declared here and written into adventure.json by scripts/build_first_floor.py
(`python3 scripts/make.py first_floor`). Edit this file, never adventure.json's copy: the next build puts this back.
Helpers are tools/advkit's: obj() an object (hotspot box top-left x, y, w, h; a sprite's x, y is its feet), I() an
interaction, M() a line, F/NF a flag is/isn't set, HAS an item held, SF set a flag, SCORE points once, H() a hint (its
nudge comes on the first ask), light() an ambient light. Interactions are first-match: the specific ones come first.
Hints are last-match: the general ones come first.
"""
from ._kit import *

# ── the view act1_containment_corridor ──────────────────────────────────────────────────────────────────────────────────
CONTAINMENT_CORRIDOR_LIGHTS = {
    "lights": [
        light(0.25, 0.08, 0.3, [220, 170, 60], 0.3, 0.2, 0.3, 0),
        light(0.55, 0.06, 0.25, [200, 150, 50], 0.35, 0.25, 0.25, 1),
        light(0.85, 0.08, 0.25, [210, 160, 55], 0.28, 0.2, 0.22, 2),
        light(0.5, 0.85, 0.35, [60, 180, 120], 0.4, 0.3, 0.22, 0.5),
    ],
    "flicker": True,
}

act1_containment_corridor = {
    "id": "act1_containment_corridor",
    "name": "Containment Corridor",
    "objects": [
        "idle_corridor_tube",
        "corridor_pipes",
        "floor_grating",
        "breach_panel_alarm",
        "breach_panel_green",
        "breach_panel_override",
        "corridor_emergency_panel",
        "black_cat",
        "black_cat_run",
        "nav_act1_containment_corridor_to_act1_stasis_hold",
        "nav_act1_containment_corridor_to_act1_processing_lab",
        "nav_act1_containment_corridor_to_act1_feeding_station",
        "nav_act1_containment_corridor_to_act1_security_hub",
        "vent_cover",
        "vent_cover_open",
    ],
    "background_key": "act1_containment_corridor",
    "background_file": "backgrounds/act1_containment_corridor.webp",
    "sprite_filter": "brightness(0.88) sepia(0.12) saturate(0.9)",   # the hero and the pixel sprites lit like the room (cut-outs: LIT_BY_ITSELF)
    "hints": [
        H("This corridor joins everything: the lab on the left, Security on the right, the cages ahead and the Stasis Hold behind me.",
          nudge="Doors left, right and ahead. Somebody built this place to be walked.", nudge_voice=VO("cc_nudge_doors")),
        H("To reach the cataloguer across the gap I need a line with something on the end that catches, and the rooms off this corridor should have both.", when=[
            NF("gap_crossed"),
            NF("security_locks_overridden"),
        ], nudge="Whatever the cataloguer guards is across that gap. The rooms off this corridor are full of things for holding and hanging.", nudge_voice=VO("cc_nudge_gap")),
        H("For the other half, the lab's restraint straps make a strong line, and past the cages something hangs on a hook.", when=[NF("gap_crossed"), NHAS("grappling_line"), ANY(HAS("restraint_strap"), HAS("carcass_hook"))],
          nudge="Half a grappling line. The other half's out here somewhere.", nudge_voice=VO("cc_nudge_half_line")),
        H("Strap and hook: I open my items, pick one, then click the other to tie them together.", when=[NF("gap_crossed"), HAS("restraint_strap"), HAS("carcass_hook")],
          nudge="A strap and a hook. I've seen worse plans. I've flown worse plans.", nudge_voice=VO("cc_nudge_strap_hook")),
        H("My grappling line is ready for the torn railing across the gap in the Stasis Hold.", when=[NF("gap_crossed"), HAS("grappling_line")],
          nudge="Line's ready. The gap's waiting.", nudge_voice=VO("cc_nudge_line_ready")),
        H("I'm across the gap, so a close Look at the cataloguer's jars is next.", when=[F("gap_crossed"), NF("lab_code_known")],
          nudge="I'm across. Now to see what the cataloguer was keeping.", nudge_voice=VO("cc_nudge_across")),
        H("Four characters in order is exactly what the lab terminal through the left door wants.", when=[F("lab_code_known"), NF("terminal_unlocked"), NF("security_locks_overridden")],
          nudge="Four characters in my head, and a lab down here with a keypad.", nudge_voice=VO("cc_nudge_four_chars")),
        H("The button in Security is armed, and before I press it I want the key card and the scalpel on me, because there's no coming back.", when=[F("terminal_unlocked"), NF("security_locks_overridden")],
          nudge="The override's armed. Once I press it, I don't think this deck stays quiet. Better pack first.", nudge_voice=VO("cc_nudge_armed")),
        H("The override released the vent grate in the corridor floor, and that's my way out.", when=[F("security_locks_overridden"), NF("alarm_hunters_out")],
          nudge="Something clanked in the floor when the locks let go.", nudge_voice=VO("cc_nudge_clank")),
        H("With the hunters out behind the side doors, I check the Keth-Vari's cage if it owes me, then go down the vent.", when=[F("alarm_hunters_out")],
          nudge="Time to go. Down. But I might owe somebody a look first.", nudge_voice=VO("cc_nudge_go_down")),
        H("The drone is coming through here: into a side room, the lab or Security, until it passes.", when=[NEAR("hunter_patrol")]),
        H("Since the alarm a drone ticks down this corridor every half minute, so down the open vent, now.", when=[NEAR("alarm_corridor_drone")]),
    ],
    "character": {"x": 330, "y": 563, "facing": "right", "sprite_set": "idle"},
    "ambient_lighting": CONTAINMENT_CORRIDOR_LIGHTS,
    "ambient_audio": "audio/ambient_industrial.mp3",
    "walk_area": {
        **FLOOR("act1_containment_corridor"),   # traced from its floor mask (scripts/build_floor_masks.py)
        "depth_scale": {"far_y": 383, "far": 0.3, "near_y": 546, "near": 1},
    },
    "lighting_variants": deck_lighting(CONTAINMENT_CORRIDOR_LIGHTS, alarm_extra=[light(0.46, 0.8, 0.16, [230, 40, 30], 0.8, 0.35, 0.55), light(0.46, 0.62, 0.22, [200, 30, 25], 0.6, 0.25, 0.22)]),
    # dust turning under the two near lamps, and warm air rising faintly through the floor grating (behind him)
    "particles": [
        {"kind": "drift", "region": [[190, 70], [300, 70], [320, 260], [170, 260]], "count": 6, "angle": 100,
         "spread": 30, "speed": 4, "sway": 3, "size": [1, 2], "period": [8, 14], "color": [255, 220, 170], "opacity": 0.22},
        {"kind": "drift", "region": [[650, 60], [760, 60], [780, 250], [630, 250]], "count": 5, "angle": 100,
         "spread": 30, "speed": 4, "sway": 3, "size": [1, 2], "period": [8, 14], "color": [255, 220, 170], "opacity": 0.2},
        {"kind": "drift", "region": [[340, 470], [610, 470], [640, 560], [320, 560]], "count": 6, "angle": -90,
         "spread": 15, "speed": 5, "sway": 5, "size": [3, 6], "period": [6, 10], "color": [190, 235, 200], "opacity": 0.09},
    ],
}

# ── objects (their ids are listed in the views above, in that order) ────────────────────────────────────────────────────

corridor_pipes = {
    "id": "corridor_pipes",
    "name": "Ceiling Conduits",
    "position": {"x": 0, "y": 0},
    "size": {"width": 960, "height": 126},
    "visual": {"color": "rgba(192, 160, 48, 0.15)", "label": "Conduits"},
    "initial_state": "default",
    "initially_visible": True,
    "interactions": [
        I("look", M("Overhead conduits pulse with green fluid. The ship's veins, more or less.")),
        I("hand", M("Warm, pulsing, and far too much like skin. I take my hand back and don't touch it again.")),
        I("move", M("I hug the pipes and heave. They pulse warmly back. I let go before this turns into a relationship.")),
        I("talk", M("Ear to the pipe: a wet, steady gurgle, about sixty to the minute. Close enough to a resting pulse.")),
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
        I("look", M("Metal grating over green-glowing tubes. Warm air comes up through it, smelling of stasis fluid.")),
        I("hand", M("I heave at the grating. It doesn't give at all.")),
        I("move", M("The rivets have grown into the floor. It won't budge.")),
        I("talk", M("I whisper into the grate. The dark below swallows it without an echo.")),
    ],
}

breach_panel_alarm = obj("breach_panel_alarm", "Status Panel",
    "A status panel pulsing red, one symbol repeating.",
    889, 442, 93, 91, color="transparent",
    sprite=sprite_file(
        "sprites/breach_panel_alarm.png",
        columns=2,
        frame_rate=1.4,
        scale=PAINTED, filter=LIT_BY_ITSELF,
        pass_through=True,
    ),
    interactions=[])

breach_panel_green = obj("breach_panel_green", "Status Panel",
    "A status panel glowing a calm green, rows of alien symbols ticking over.",
    889, 442, 93, 91, color="transparent",
    sprite=sprite_file("sprites/breach_panel_green.png", scale=PAINTED, filter=LIT_BY_ITSELF, pass_through=True),
    interactions=[])

breach_panel_override = obj("breach_panel_override", "Status Panel",
    "A status panel strobing orange, its repeating symbol crossed out.",
    889, 442, 93, 91, visible=False, color="transparent",
    sprite=sprite_file(
        "sprites/breach_panel_override.png",
        columns=2,
        frame_rate=4,
        scale=PAINTED, filter=LIT_BY_ITSELF,
        pass_through=True,
    ),
    interactions=[])

corridor_emergency_panel = obj("corridor_emergency_panel", "Emergency Status Panel",
    "A wall panel showing the containment deck's emergency state.",
    846, 325, 96, 111, visual={"color": "#2a1a1a", "label": "Panel", "animation": "pulse"},
    interactions=[
        I("look", M("A status panel glows a calm green: rows of flowing glyphs, ship status, not any four-character code. As far as this ship knows, everything is under control. Nobody's noticed I'm awake.", voice=VO("cc_panel_look_green")), when=[NF("curator_glimpsed"), NF("security_locks_overridden")]),
        I("hand", [SOUND("panel_chirp"), M("It chirps and cycles through calm green screens of alien text. As far as the ship knows, nothing on this deck is wrong.")], when=[NF("curator_glimpsed"), NF("security_locks_overridden")]),
        I("talk", [SOUND("panel_chirp"), M("\"Status report?\" It answers with two bright notes, the same two it gave the drone.")], when=[NF("curator_glimpsed"), NF("security_locks_overridden")]),
        I("look", M("The panel strobes orange now, the repeating symbol crossed out: containment breach. Somewhere a very organized alien is having a very bad day.", voice=VO("cc_panel_look_breach")), when=[F("security_locks_overridden")]),
        I("look", M("A status panel pulses red, one symbol repeating, probably about me. Red means danger in any language. The room to the right is wall-to-wall screens; maybe that's where all this is run.", voice=VO("cc_panel_look_red")), when=[NF("security_hub_accessed")]),
        I("look", M("The same deck map as the security console: a red marker crawling room to room on a loop. The drone keeps a timetable."), when=[F("security_hub_accessed")]),
        I("hand", [SOUND("panel_chirp"), M("It chirps and cycles screens of alien text. Without the security systems I can't read it, but the flashing sections show which parts of the deck are breached.")]),
        I("talk", [SOUND("panel_chirp"), M("\"Status report?\" The panel chirps once, which I decide means \"bad\".")]),
        I("use_item", M("No slot. The panel only tells me things. It doesn't take things."), item="containment_key_card"),
    ], look_range=160)

# The cat running off when petted: the owner's gallop sheet (scripts/build_cat_run.py), at the sitting cat's feet and
# scale, along the floor into the foot of the Security Hub door (nav box x 720-829, its threshold at about y 548), where
# it fades as if it slipped through. move_object puts it there hidden at once (undo and the soft-lock search see that).
_RUN = sidecar("black_cat_run.json")
black_cat_run = prop("black_cat_run", "Shadow Cat", 692, 578,
    sprite(_RUN["file"], _RUN["frame_width"], _RUN["frame_height"], columns=_RUN["columns"],
           frame_rate=_RUN["frame_rate"], scale=0.19, pass_through=True),
    visible=False, desc="The black cat, running off.",
    shadow={"offset_x": 0, "offset_y": -2, "opacity": 0.85, "width": 44, "height": 7})
CAT_THEN = 5.8        # seconds into his line (cc_cat_hand) where he says "Then it trots off": the cat runs on the words
CAT_RUNS_OFF = [
    HIDE("black_cat"),
    SHOW("black_cat_run"),
    # down the floor's right arm and off the bottom-right of the screen (owner, Dec 5 2026)
    MOVE_OBJ("black_cat_run", [(752, 632), (812, 690), (870, 760)], 1.1, facing="right", hide_at_end=True, fade_out=0.2),
]

black_cat = obj("black_cat", "Shadow Cat",
    "A small black cat with glowing purple-amber eyes. Nothing like it belongs on an alien harvester.",
    692, 578, 27, 46, visible=False, color="transparent", label="Cat",
    shadow={"offset_x": 0, "offset_y": -2, "opacity": 1, "width": 60, "height": 8},
    sprite=sprite_file("sprites/black-cat.png", columns=10, frame_rate=2, scale=0.19),
    walk_to=(668, 584, "right"),   # beside it, not on it: the cat stays in sight under his hand, then runs off past him
    interactions=[
        I("look", M("A black cat watches me with purple-amber eyes, its fur faintly shimmering like starlight. How did it get here?", voice=VO("cc_cat_look"))),
        I("talk", M("I whisper to the cat. Its eyes hold mine without a blink, deciding whether I'm worth its time.")),
        I("hand", [SEQ(
            BEAT(M("The cat pushes into my palm and leans on my shin, purring like a small engine. Then it trots off, tail up, and looks back once, as if to make sure I'll remember it.", voice=VO("cc_cat_hand")),
                 SF("cat_petted"),
                 SCORE("cat_petted", 1),
                 SHOW("security_black_cat")),
            # purring under his hand, then it bolts for the Security Hub door on "Then it trots off" (a mark in his clip)
            BEAT(CAT_RUNS_OFF, at_voice=CAT_THEN),
            in_view=False)], when=[NF("cat_petted")]),   # the run is a state change: it must finish wherever he is
        I("hand", M("The cat is gone. A few black hairs on the grating say it was here."), when=[F("cat_petted")]),
        I("move", M("I grab for the cat. Better men have tried. It's gone before my hand arrives.")),
        I("use_item", M("I hold out the paste. The cat's whole face says contempt. Fair."), item="nutrient_paste_tube"),
    ], look_range=160)

nav_act1_containment_corridor_to_act1_stasis_hold = obj("nav_act1_containment_corridor_to_act1_stasis_hold", "Stasis Hold",
    "A passage leading to Stasis Hold.",
    293, 658, 347, 62, color="rgba(70, 130, 180, 0.25)", label="Back",
    interactions=[
        I("move", [
            M("I lean into the archway and stop. Down among the pods, legs are ticking. Dozens of them. Not that way."),
            SF("door_warned_stasis"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), NF("door_warned_stasis")]),
        I("look", M("The archway back to the Stasis Hold, where I woke up. Amber pod-light spills out.")),
        I("move", [
            VIEW("act1_stasis_hold", at={"x": 240, "y": 490, "facing": "down"}),
            M("I head back into the Stasis Hold."),
        ]),
        I("hand", M("The archway is warm and damp, like the inside of a throat.")),
        I("talk", M("A hundred occupied pods hum back there. I'd rather not go back, but I might have to.")),
        I("use_item", M("The doors here open for anyone. This card is for something with a slot."), item="containment_key_card"),
    ])

nav_act1_containment_corridor_to_act1_processing_lab = obj("nav_act1_containment_corridor_to_act1_processing_lab", "Left Door",
    "A passage leading to Processing Lab.",
    130, 139, 111, 388, color="rgba(70, 130, 180, 0.25)",
    interactions=[
        I("move", [
            M("I put a hand on the lab door and freeze. Behind it, something hums and ticks, right on the other side. Not that way."),
            SF("door_warned_lab"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), NF("door_warned_lab")]),
        I("look", M("The left door: the Processing Lab, with its straps and its terminal."), when=[F("lab_visited")]),
        I("look", M("A heavy armoured door on the left wall. Through its viewport: examination tables and specimen jars.")),
        I("move", [
            VIEW("act1_processing_lab", at={"x": 445, "y": 612, "facing": "down"}),   # the floor's back edge, toward the far door (the aisle between the tables is not floor)
            M("The heavy door grinds open. The chemical stink hits me at once."),
            IF([F("lab_visited"), NF("lab_drag_marks_revealed")], [
                SHOW("corridor_drag_marks"),
                SF("lab_drag_marks_revealed"),
                M("Fresh drag marks score the lab floor toward the examination tables. They weren't there before. The lab had a visitor while I was out."),
            ]),
            IF([F("lab_drag_marks_revealed"), NF("lab_growth_revealed")], [
                SHOW("corridor_organic_growth"),
                SF("lab_growth_revealed"),
            ]),
            IF([NF("lab_visited")], [SF("lab_visited")]),
        ]),
        I("hand", M("The membrane door yields with a wet suck.")),
        I("talk", M("An acid, organic smell drifts out of the doorway, like a school biology room in August.")),
        I("use_item", M("The lab door opened for me the first time without asking. It doesn't want a card now either."), item="containment_key_card"),
    ])

nav_act1_containment_corridor_to_act1_feeding_station = obj("nav_act1_containment_corridor_to_act1_feeding_station", "Far End",
    "A passage leading to Feeding Station.",
    495, 201, 175, 216, color="rgba(70, 130, 180, 0.25)",
    interactions=[
        I("look", M("The far end: the Feeding Station and its cages, with the morgue and the archive beyond."), when=[F("feeding_station_visited")]),
        I("look", M("The corridor runs on into darkness. A purple glow pulses at the far end.")),
        I("move", [
            VIEW("act1_feeding_station", at={"x": 517, "y": 719, "facing": "down"}),
            SF("feeding_station_visited"),
            M("I walk on down the corridor, into the purple glow."),
            IF([F("prisoner_freed"), NF("prisoner_absence_seen")], [
                M("The feeding station is quieter. The nearest cage stands open behind its barrier. The Keth-Vari is gone."),
                SF("prisoner_absence_seen"),
            ]),
        ]),
        I("hand", M("Warmer that way. The walls are slick with condensation, I hope.")),
        I("talk", M("A distant mechanical churning, like machinery built to keep something alive.")),
        I("use_item", M("The far end isn't even a door. Nothing here to swipe it on."), item="containment_key_card"),
    ])

nav_act1_containment_corridor_to_act1_security_hub = obj("nav_act1_containment_corridor_to_act1_security_hub", "Right Door",
    "A passage leading to Security Hub.",
    720, 128, 109, 432, color="rgba(70, 130, 180, 0.25)",
    interactions=[
        I("move", [
            M("The Security panels twitch. Something in there is tapping at them from the inside. I take my hand off the panel."),
            SF("door_warned_hub"),
            SOUND("patrol_far"),
        ], when=[F("alarm_hunters_out"), NF("door_warned_hub")]),
        I("look", M("The right door: the Security Hub, with the console and the big red button."), when=[F("hub_visited")]),
        I("look", M("A door with translucent panels on the right wall. Screens glow faintly beyond it.")),
        I("move", [
            VIEW("act1_security_hub", at={"x": 497, "y": 612, "facing": "down"}),
            # the first time, the three big screens are dark: the Curator sighting wakes them (shared.py curator_glimpse)
            IF([NF("hub_screens_on")], [M("The panels part with a wet hiss. A small control room: a few side monitors glowing, three big screens dark over the console.")],
               [M("The panels part with a wet hiss. The control room, its three big screens still watching.")]),
            SF("hub_visited"),
        ]),
        I("hand", M("Faint grooves beside the door. Alien signage, maybe, worn smooth.")),
        I("talk", M("An electronic hum from the right. Screens are still running in there.")),
        I("use_item", M("This door's been opening for me all along. The card's for something fussier."), item="containment_key_card"),
    ])

# Down the vent, seen (transitions audit, Dec 18 2026): he drops to a crouch at the grate where he stands, the picture
# fades, and the shaft comes up out of the black. It used to cut straight to the shaft, the drop off screen. The line is
# said first, so it plays over the crouch and carries into the shaft.
DROP_INTO_SHAFT = {"type": "play_pose", "sprite_set": "crouch", "seconds": 0.9, "then": [
    {"type": "visual_cue", "cue": "fade_to_black", "seconds": 0.5, "hold": 0.4, "fade_back": 0.6},
    {"type": "delay_then", "seconds": 0.6, "effects": [
        VIEW("act1_ventilation_shaft", at={"x": 494, "y": 718, "facing": "down"})]},
]}

vent_cover = obj("vent_cover", "Ventilation Grate",
    "A heavy metal grate bolted to the floor. Warm air pulses up through the slats.",
    422, 517, 115, 61, state="sealed", color="rgba(100, 80, 60, 0.3)", label="Vent",
    interactions=[
        I("look", M("A floor grate breathing warm air. Its bolts have the same bio-locks as every door on this deck. I'd need to override the containment locks to open it.", voice=VO("cc_vent_look_locked")), when=[NF("security_locks_overridden")]),
        I("look", M("The grate's bio-locks have released. It can be lifted now. Warm air and red emergency light rise from the shaft.", voice=VO("cc_vent_look_open")), when=[F("security_locks_overridden")]),
        I("move", M("It won't budge. The bio-bolts are part of the lockdown. I'd need to override the security system first."), when=[NF("security_locks_overridden")]),
        I("move", [
            M("I heave the grate aside and squeeze down into the shaft. Below, everything is red.", voice=VO("cc_vent_down")),
            DROP_INTO_SHAFT,
        ], when=[F("security_locks_overridden")]),
        I("hand", M("The bio-locks hold firm. The lockdown that holds the doors holds this too."), when=[NF("security_locks_overridden")]),
        I("hand", M("The released grate lifts with a groan. The shaft drops away into red emergency light."), when=[F("security_locks_overridden")]),
        I("talk", M("Air moves through the grate in slow gusts. In, out. The ship breathes through these vents.")),
        I("use_item", M("I work the tip into a bio-bolt. It's like trying to pick a knuckle. This lock is held from somewhere else."), when=[NF("security_locks_overridden")], item="surgical_probe"),
        I("use_item", M("Flush steel, no slot. Whatever holds this grate holds it from somewhere else."), when=[NF("security_locks_overridden")], item="containment_key_card"),
        I("use_item", M("No edge to hook. The grate's flush with the floor, and locked besides."), when=[NF("security_locks_overridden")], item="grappling_line"),
    ])

_VENT = sidecar("vent_cover_open.json")
vent_cover_open = obj("vent_cover_open", "Open Vent",
    "The grate lies askew beside a square hole. Red light and warm air pour up from the shaft.",
    # at the cut-out's bottom-centre anchor (scripts/vent_cover_open.json, written by build_vent_open.py)
    round(_VENT["x"]), round(_VENT["y"]), 110, 73, state="open", visible=False, color="rgba(160, 40, 30, 0.3)", label="Open vent",
    sprite=sprite_file("sprites/vent_cover_open.png", scale=PAINTED, filter=LIT_BY_ITSELF),
    interactions=[
        I("look", M("The grate is off. The shaft below glows red and the air is moving. Everything on this deck is coming for me. Down it is.", voice=VO("cc_vent_open_look"))),
        I("move", [
            M("I drop to my knees at the open hole and squeeze down into the shaft. Below, everything is red."),
            DROP_INTO_SHAFT,
        ]),
        I("hand", M("The grate's off its bolts and the shaft is wide open. Red light all the way down.")),
        I("talk", M("The shaft keeps quiet. Plenty is answering up here.")),
    ])

VIEWS = [act1_containment_corridor]
OBJECTS = [
    IDLE("corridor_tube", "Ceiling tube"),
    corridor_pipes,
    floor_grating,
    breach_panel_alarm,
    breach_panel_green,
    breach_panel_override,
    corridor_emergency_panel,
    black_cat,
    black_cat_run,
    nav_act1_containment_corridor_to_act1_stasis_hold,
    nav_act1_containment_corridor_to_act1_processing_lab,
    nav_act1_containment_corridor_to_act1_feeding_station,
    nav_act1_containment_corridor_to_act1_security_hub,
    vent_cover,
    vent_cover_open,
]
